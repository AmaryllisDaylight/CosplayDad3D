#!/usr/bin/env python3
"""
Unit & Integration Tests for `ferrari_release_packager.py` (`fb_s1_02_makerworld_ferrari_pack`)
==============================================================================================
100% isolated from Google Drive writes — tests both offline unit contracts and real
staged benchmark outputs inside `_local_blitz_staging/fb_s1_02_makerworld_ferrari_pack/`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import docx
import pytest
from PIL import Image

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
STAGING_ROOT = REPO_ROOT / "_local_blitz_staging" / "fb_s1_02_makerworld_ferrari_pack"

if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import ferrari_release_packager as frp  # noqa: E402
from cosplaydad.media import exploded_reel_studio as ers  # noqa: E402
from cosplaydad.publishing import audit_rules_v2 as av2  # noqa: E402


# ---------------------------------------------------------------------------
# 1. Standing Studio Guardrail Unit Tests
# ---------------------------------------------------------------------------

def test_drive_staging_fence_blocks_drive_and_repo():
    with pytest.raises(PermissionError):
        frp.assert_staging_safe_and_not_drive(Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_307"))
    with pytest.raises(PermissionError):
        frp.assert_staging_safe_and_not_drive(REPO_ROOT / "cosplaydad" / "publishing")
    with pytest.raises(PermissionError):
        frp.assert_staging_safe_and_not_drive(REPO_ROOT / "pwa_public")
    safe = frp.assert_staging_safe_and_not_drive(STAGING_ROOT / "unit_tmp")
    assert safe.is_absolute()


def test_velvetcaliper_firewall_blocks_nora_series_and_tokens():
    for blocked in ("MW_100", "MW_101", "MW_106", "MW_117"):
        with pytest.raises(PermissionError):
            frp.assert_velvetcaliper_firewall(blocked, f"{blocked}_Accessory_Kit")
    with pytest.raises(PermissionError):
        frp.assert_velvetcaliper_firewall("MW_307", "MW_307_Pistol", ["Check out VelvetCaliper on Cults3D!"])
    with pytest.raises(PermissionError):
        frp.assert_velvetcaliper_firewall("MW_307", "MW_307_Pistol", ["Pairs with VC_04 hair clip"])
    res = frp.assert_velvetcaliper_firewall("MW_307", "MW_307_Pistol", ["Free cosplay prop by @CosplayDad3D"])
    assert res["firewall_passed"] is True


def test_boost_me_standard_dec28_locked_title_and_line1_headline():
    bm = frp.normalize_boost_me(
        "Loved this cosplay mask? Toss a free Boost!",
        "Every Boost helps fund test filaments and new free cosplay kits.",
    )
    assert bm["boost_title"] == "Boost Me"
    assert bm["boost_message"].startswith("Loved this cosplay mask? Toss a free Boost!\n")
    assert len(bm["boost_message"]) <= 500

    # Long body truncated cleanly <= 500 chars
    bm_long = frp.normalize_boost_me("Great print?", "Word " * 140)
    assert bm_long["boost_title"] == "Boost Me"
    assert len(bm_long["boost_message"]) <= 500


def test_retired_makers_mark_sanitizer():
    s = frp.sanitize_retired_makers_mark("Embedded CD3D shield mark on base")
    assert "CD3D" not in s
    assert "COSPLAY / DAD 3D" in s


def test_wearable_and_grimdad_auto_detection():
    assert frp.detect_wearable_class("MW_304B_Jester_Mask_Only", "Horned Jester Cosplay Mask") == "mask"
    assert frp.detect_wearable_class("MW_312_Knight_Helmet", "Full Cosplay Helmet") == "mask"
    assert frp.detect_wearable_class("MW_49_Druid_Bracer", "Celtic Forearm Bracer") == "bracer"
    assert frp.detect_wearable_class("MW_52_Gothic_Pauldron", "Shoulder Armor Pauldron") == "pauldron"
    assert frp.detect_wearable_class("MW_307_Prestige_Pistol", "Gothic Flintlock Pistol") is None
    assert frp.detect_wearable_class("MW_501_Wilds_Scatter_Pack", "Tree Stump Scatter Terrain") is None

    assert frp.detect_grimdad_line("MW_501", "MW_501_Wilds_Scatter_Pack") is True
    assert frp.detect_grimdad_line("MW_599", "MW_599_Ruin_Wall") is True
    assert frp.detect_grimdad_line("MW_307", "MW_307_Pistol") is False
    assert frp.detect_grimdad_line("MW_999", "Custom_Terrain", "Trench Wall 28mm | GrimDad") is True


def test_honest_real_photo_filter_rejects_cad_renders(tmp_path: Path):
    pdir = tmp_path / "07_Real_Print_Photos"
    pdir.mkdir()
    for name in (
        "01_EmberStage_HERO_0deg.jpg",
        "02_iPhone_PEI_BuildPlate.jpg",
        "01_Complete_Catalog_Clay.jpg",
        "06_CAD_Preview_Render.png",
        "00_FLAGGED_sheet.jpg",
    ):
        Image.new("RGB", (320, 240), (40, 50, 60)).save(pdir / name)
    photos = frp.discover_real_photos_honest(tmp_path)
    names = [p.name for p in photos]
    assert "01_EmberStage_HERO_0deg.jpg" in names
    assert "02_iPhone_PEI_BuildPlate.jpg" in names
    assert len(names) == 2


def test_clean_word_title_never_chops_mid_word():
    t = frp._clean_word_title("Gothic Flintlock Cosplay Pistol - Keyed Kit", max_chars=36)
    assert t == "Gothic Flintlock Cosplay Pistol"
    assert not t.endswith("Keye")
    t2 = frp._clean_word_title("Wilds & Trench Scatter Pack 28mm | GrimDad", max_chars=40)
    assert "GrimDad" not in t2
    assert t2 == "Wilds & Trench Scatter Pack 28mm"


def test_bambu_2x_filament_slot_pruner_preserves_schema(tmp_path: Path):
    import zipfile

    src = tmp_path / "two_slot.3mf"
    dst = tmp_path / "one_slot.3mf"
    ps = {
        "printer_model": "Bambu Lab P2S",
        "print_settings_id": "0.20mm Standard @BBL P2S",
        "printer_extruder_variant": ["Std", "HF", "E3D"],
        "filament_type": ["PLA", "PLA"],
        "filament_settings_id": ["Bambu PLA Tough+ @BBL P2S", "Bambu PLA Basic @BBL P2S"],
        "filament_colour": ["#FFFFFF", "#C28730"],
        "nozzle_temperature": ["245", "245", "245", "220", "220", "220"],
        "filament_flow_ratio": ["0.98", "0.98", "0.98", "0.95", "0.95", "0.95"],
        "different_settings_to_system": ["", "", "", ""],
        "inherits_group": ["p", "m", "f1", "f2"],
        "flush_volumes_matrix": ["0", "200", "200", "0"],
        "flush_volumes_vector": ["140", "140", "140", "140"],
        "start_end_points": ["30x-3", "54x245"],
    }
    ms = '<config><object id="1"><metadata key="name" value="part1"/><metadata key="extruder" value="1"/></object></config>'
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(ps))
        z.writestr("Metadata/model_settings.config", ms)

    res = frp.prune_unused_3mf_filament_slots(src, dst)
    assert res["pruned"] is True
    assert res["defined_before"] == 2
    assert res["defined_after"] == 1
    assert res["unused_after"] == []
    with zipfile.ZipFile(dst) as z:
        out_ps = json.loads(z.read("Metadata/project_settings.config"))
    assert len(out_ps["filament_type"]) == 1
    assert len(out_ps["nozzle_temperature"]) == 3
    assert len(out_ps["inherits_group"]) == 3
    assert len(out_ps["different_settings_to_system"]) == 3
    assert out_ps["start_end_points"] == ["30x-3", "54x245"]


def test_docx_boost_repair_handles_tables_and_paragraphs(tmp_path: Path):
    # Table-style DOCX (like MW_304B)
    p_tbl = tmp_path / "tbl_src.docx"
    d1 = docx.Document()
    tbl = d1.add_table(rows=2, cols=2)
    tbl.rows[0].cells[0].text = "Boost Me Title (<= 60 chars)"
    tbl.rows[0].cells[1].text = "Loved This Mask? Toss a Boost!"
    tbl.rows[1].cells[0].text = "Boost Me Message"
    tbl.rows[1].cells[1].text = "Thanks for printing!"
    d1.save(str(p_tbl))

    dst_tbl = tmp_path / "tbl_dst.docx"
    r1 = frp.repair_existing_upload_docx_boost_me(p_tbl, dst_tbl)
    assert r1["repaired"] is True
    rd1 = av2.read_docx_full(dst_tbl)
    assert rd1["tables"][0][0][1] == "Boost Me"
    assert "Loved This Mask? Toss a Boost!" in rd1["tables"][0][1][1]

    # Paragraph-style DOCX (like MW_501)
    p_para = tmp_path / "para_src.docx"
    d2 = docx.Document()
    d2.add_paragraph("Boost Title [42/60 chars]: Upgraded Your Table? Boost Free!")
    d2.add_paragraph("Boost Message: Every piece prints flat without supports.")
    d2.save(str(p_para))

    dst_para = tmp_path / "para_dst.docx"
    r2 = frp.repair_existing_upload_docx_boost_me(p_para, dst_para)
    assert r2["repaired"] is True
    txt2 = av2.read_docx_full(dst_para)["text"]
    assert "Boost Title: Boost Me" in txt2
    assert "Upgraded Your Table? Boost Free!" in txt2


# ---------------------------------------------------------------------------
# 2. Real Staged Benchmark Verification Tests (populated by benchmark_ferrari_packager.py)
# ---------------------------------------------------------------------------

def _load_latest_manifests():
    lp = STAGING_ROOT / "latest_benchmark.json"
    if not lp.is_file():
        return None
    meta = json.loads(lp.read_text(encoding="utf-8"))
    manifests = {}
    for k, mp in meta.get("manifests", {}).items():
        p = Path(mp)
        if p.is_file():
            manifests[k] = json.loads(p.read_text(encoding="utf-8"))
    return meta, manifests


def test_sync_truthful_tags_scrubs_dishonest_support_free_and_caps_10():
    tags = [
        "tabletop terrain", "scatter terrain", "wargaming scenery", "tree stump",
        "28mm terrain", "32mm terrain", "support free", "grimdark",
        "tabletop gaming", "grimdad",
    ]
    synced = frp.sync_truthful_tags(
        tags,
        title="Hollow Tree Stump Scatter Terrain 28mm | GrimDad",
        has_supports=True,
        has_a1m=True,
        is_grimdad=True,
    )
    assert len(synced) == 10
    assert "support free" not in [t.lower() for t in synced]
    assert "a1 mini" in [t.lower() for t in synced]
    assert "grimdad" in [t.lower() for t in synced]


def test_bambu_2x_pruner_is_idempotent(tmp_path: Path):
    import zipfile

    src = tmp_path / "one_slot.3mf"
    dst = tmp_path / "one_slot_out.3mf"
    ps = {
        "printer_model": "Bambu Lab P2S",
        "print_settings_id": "0.20mm Standard @BBL P2S",
        "filament_type": ["PLA"],
        "filament_settings_id": ["Bambu PLA Tough+ @BBL P2S"],
        "filament_colour": ["#FFFFFF"],
    }
    ms = '<config><object id="1"><metadata key="name" value="part1"/><metadata key="extruder" value="1"/></object></config>'
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(ps))
        z.writestr("Metadata/model_settings.config", ms)

    r = frp.prune_unused_3mf_filament_slots(src, dst)
    assert r["pruned"] is False
    assert r["defined_before"] == 1 and r["defined_after"] == 1


def test_oversized_synthetic_monolith_triggers_a1m_skip_cleanly(tmp_path: Path):
    import trimesh

    big_stl = tmp_path / "MW_999_Giant_Mask.stl"
    trimesh.creation.box(extents=(210.0, 210.0, 220.0)).export(str(big_stl))
    fits, oversized = frp._check_parts_fit_a1m([big_stl])
    assert fits is False
    assert len(oversized) == 1 and oversized[0]["file"] == "MW_999_Giant_Mask.stl"

    small_stl = tmp_path / "MW_501_Small_Scatter.stl"
    trimesh.creation.box(extents=(50.0, 45.0, 38.0)).export(str(small_stl))
    fits2, oversized2 = frp._check_parts_fit_a1m([small_stl])
    assert fits2 is True and oversized2 == []


def test_discover_source_assets_accepts_single_stl_and_3mf(tmp_path: Path):
    import trimesh, zipfile

    stl_p = tmp_path / "MW_512_Ruined_Wall.stl"
    trimesh.creation.box(extents=(60.0, 25.0, 40.0)).export(str(stl_p))
    sp1 = frp.discover_source_assets(stl_p)
    assert sp1.model_id == "MW_512"
    assert len(sp1.stl_paths) == 1

    tmf_p = tmp_path / "MW_315_Prop.3mf"
    with zipfile.ZipFile(tmf_p, "w") as z:
        z.writestr("Metadata/project_settings.config", "{}")
    sp2 = frp.discover_source_assets(tmf_p)
    assert sp2.model_id == "MW_315"
    assert len(sp2.tmf_paths) == 1


def test_wave_b_cli_parser_and_promote_bridge_firewall(tmp_path: Path):
    ap = frp.build_ferrari_cli_parser()
    ns = ap.parse_args([str(tmp_path), "-o", str(tmp_path / "out"), "--no-reel", "--json"])
    assert ns.no_reel is True and ns.json is True

    # Promote bridge still enforces VelvetCaliper firewall!
    bad_dir = tmp_path / "MW_106_Velvet_Clip"
    bad_dir.mkdir()
    with pytest.raises(PermissionError):
        frp.enhance_promoted_package(bad_dir, STAGING_ROOT / "should_not_exist")


def test_run_ferrari_audit_bridge_reads_staged_manifest():
    loaded = _load_latest_manifests()
    if loaded is None:
        pytest.skip("No benchmark run yet.")
    _, manifests = loaded
    m304 = manifests["mw304b_mask"]
    bridged = frp.run_ferrari_audit_bridge(m304["staged_package_dir"])
    assert bridged["verdict"] == "READY"
    assert bridged["fail_count"] == 0
    assert bridged["warn_count"] == 0
    assert bridged["ferrari_manifest"]["model_id"] == "MW_304B"
    assert bridged["ferrari_manifest"]["cover_route"] == "wearable_cover_v2"
    assert bridged["ferrari_manifest"]["proof_sheet_exists"] is True


def test_staged_benchmarks_drive_untouched_and_exact_dimensions():
    loaded = _load_latest_manifests()
    if loaded is None:
        pytest.skip("No benchmark run yet; run benchmark_ferrari_packager.py first.")
    meta, manifests = loaded
    assert meta["drive_untouched"] is True
    assert set(manifests.keys()) >= {"mw307_pistol", "mw304b_mask", "mw501_s01_stump", "mw501_full_pack"}

    for key, m in manifests.items():
        web_p = Path(m["covers"]["web_cover_path"])
        app_p = Path(m["covers"]["app_cover_path"])
        assert web_p.is_file(), f"{key}: missing web cover"
        assert app_p.is_file(), f"{key}: missing app cover"
        with Image.open(web_p) as wim:
            assert wim.size == (2400, 1800), f"{key}: bad web cover dims {wim.size}"
        with Image.open(app_p) as aim:
            assert aim.size == (1800, 2400), f"{key}: bad app cover dims {aim.size}"

        proof_p = Path(m["proof_sheet_path"])
        assert proof_p.is_file()
        with Image.open(proof_p) as pim:
            assert pim.width <= 1600, f"{key}: proof sheet too wide ({pim.width}px)"

        # Standing guardrails on every manifest
        assert m["guardrails"]["exclusive_model_program"] == "OFF"
        assert m["guardrails"]["boost_title_locked"] == "Boost Me"
        assert m["guardrails"]["exact_10_tags"] is True
        assert m["guardrails"]["velvetcaliper_firewall"] is True
        assert m["guardrails"]["standard_bambu_presets_only"] is True
        assert m["seo"]["final_title_len"] <= 50
        assert m["seo"]["tag_count"] == 10


def test_staged_mw307_exploded_and_mp4_ffprobe_valid():
    loaded = _load_latest_manifests()
    if loaded is None:
        pytest.skip("No benchmark run yet.")
    _, manifests = loaded
    m = manifests["mw307_pistol"]
    ex = m["exploded_reel"]
    assert ex["ran"] is True
    assert ex["status"] == "EXPLODED_COMPLETE"
    assert ex["dimensions"]["makerworld_exploded_web_4x3"] == [2400, 1800]
    assert ex["dimensions"]["instagram_reel_poster_9x16"] == [1080, 1920]

    mp4_p = Path(ex["outputs"]["instagram_reel_mp4"])
    assert mp4_p.is_file()
    probe = ers.probe_mp4(mp4_p)
    assert probe["valid"] is True
    assert probe["codec"] == "h264"
    assert probe["width"] == 1080 and probe["height"] == 1920
    assert 5.5 <= probe["duration_s"] <= 9.0

    # Dual printer: P2S verified, A1M explicitly skipped (222mm grip > 180mm)
    assert m["dual_printer"]["has_p2s"] is True
    assert m["dual_printer"]["all_profiles_passed"] is True
    assert m["dual_printer"]["a1m_status"] == "A1M_SKIPPED_MONOLITH_TOO_LARGE"
    assert m["audit_v2"]["non_photo_fail_count"] == 0


def test_staged_mw304b_wearable_v2_and_audit_v2_ready():
    loaded = _load_latest_manifests()
    if loaded is None:
        pytest.skip("No benchmark run yet.")
    _, manifests = loaded
    m = manifests["mw304b_mask"]
    assert m["covers"]["route"] == "wearable_cover_v2"
    wr = m["covers"]["wearable_report"]
    assert wr["floor_pass"] is True
    assert 74.5 <= wr["web_hero_height_pct"] <= 85.5
    assert 74.5 <= wr["app_hero_height_pct"] <= 85.5
    assert wr["edge_clipping"] is False
    assert m["dual_printer"]["a1m_status"] == "A1M_SKIPPED_MONOLITH_TOO_LARGE"
    assert m["dual_printer"]["all_profiles_passed"] is True
    assert m["audit_v2"]["verdict"] == "READY"
    assert m["audit_v2"]["fail_count"] == 0


def test_staged_mw501_dual_printer_a1m_and_grimdad_lockup():
    loaded = _load_latest_manifests()
    if loaded is None:
        pytest.skip("No benchmark run yet.")
    _, manifests = loaded

    # Standalone scatter piece compiled BOTH native P2S & native A1M
    ms = manifests["mw501_s01_stump"]
    dp = ms["dual_printer"]
    assert dp["has_p2s"] is True
    assert dp["has_a1m"] is True
    assert dp["a1m_status"] == "A1M_GENERATED_NATIVE"
    assert dp["all_profiles_passed"] is True
    presets = [p["print_settings_id"] for p in dp["profiles"]]
    assert any("@BBL P2S" in ps for ps in presets)
    assert any("@BBL A1M" in ps for ps in presets)
    assert ms["covers"]["route"] == "grimdad_lockup"
    assert ms["covers"]["optical_web"]["bl_warm_pct"] <= 0.8
    assert ms["covers"]["optical_web"]["bl_blue_pct"] >= 5.0
    assert ms["audit_v2"]["non_photo_fail_count"] == 0
    assert "grimdad" in [t.lower() for t in ms["seo"]["final_tags"]]

    # Full 10pc GrimDad scatter pack reaches full Stage-2 READY with 0 fails!
    mf = manifests["mw501_full_pack"]
    assert mf["covers"]["route"] == "grimdad_lockup"
    assert mf["audit_v2"]["verdict"] == "READY"
    assert mf["audit_v2"]["fail_count"] == 0
