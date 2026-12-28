#!/usr/bin/env python3
"""
Regression test suite for `seo_sprint_04_catalog_rescue`.

Verifies:
- All 65 live models scanned (64 public + 1 private legacy pool plug, Drive 100% read-only)
- All proven winners & GrimDad retrofits protected (`PROTECTED_DO_NOT_CHURN`), SCAD_01..03 additive-only
- Private legacy pool plug strictly excluded from public rescue batches
- All 15 rescued titles <= 50 chars, searchable core noun in first 25 chars, 0 banned jargon leads
- All 15 rescued models have exact 10 distinct lowercase tags, 0 waste, 0 near-dupes, 0 banned IP, 0 Nora leaks
- Feature tags evidence-checked (never claims "no supports" on tree-support models)
- All 15 hooks natural 2-line voice (0 designer-speak, 0 personal names, 0 Exclusive/AI, 0 em/en dashes)
- All 15 URLs valid MakerWorld URLs matching live_makerworld_links.json
- Keyword bank covers all 5 lanes cleanly with 0 IP/Nora/waste leaks
- Lane classification accuracy on tricky models (MW_50AL bracers, MW_91/MW_93 sitters, MW_212 clamp, MW_70 stands)
- Staging write fence (`_safe_out`) blocks writes outside sprint staging
- `.docx` parses cleanly with `python-docx` and contains all 15 models, tables, tags, and hooks
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import docx
import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
STAGING = REPO / "_local_blitz_staging" / "seo_sprint_04_catalog_rescue"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import catalog_seo_rescuer as rescuer  # noqa: E402


@pytest.fixture(scope="module")
def audit_and_exports():
    res = rescuer.run_audit()
    paths = rescuer.export_all(res)
    return res, paths


# ---------------------------------------------------------------------------
# 1. 65-model audit & Drive read-only integrity
# ---------------------------------------------------------------------------
def test_all_65_live_models_scanned_readonly(audit_and_exports):
    res, _ = audit_and_exports
    s = res["summary"]
    assert s["audited_count"] == 65
    assert s["public_count"] == 64
    assert s["private_count"] == 1
    assert s["drive_unchanged"] is True
    assert s["drive_changed_files"] == []
    assert s["drive_files_read"] >= 100


def test_safe_out_fence_blocks_external_paths():
    with pytest.raises(PermissionError):
        rescuer._safe_out(REPO / "cosplaydad" / "oops.txt")
    with pytest.raises(PermissionError):
        rescuer._safe_out(Path(r"G:\My Drive\!cosplaydad3d\oops.txt"))


def test_unique_clean_display_codes(audit_and_exports):
    res, _ = audit_and_exports
    codes = [m["code"] for m in res["audit"]]
    assert len(codes) == len(set(codes)), f"Duplicate codes: {[c for c in codes if codes.count(c) > 1]}"
    assert all(len(c) <= 22 for c in codes), f"Overlong raw codes: {[c for c in codes if len(c) > 22]}"


@pytest.mark.parametrize(
    "folder_key,expected_lane",
    [
        ("MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack", "grimdad_tabletop"),
        ("01_Universal_Miniature_Bases", "grimdad_tabletop"),
        ("02_Parametric_Movement_Trays", "grimdad_tabletop"),
        ("03_Base_Size_Converters", "grimdad_tabletop"),
        ("04_Display_Plinths_And_Flight_Stands", "grimdad_tabletop"),
        ("MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer", "cosplay_armor_masks"),
        ("MW_51AL_Striking_Fanged_Cobra_Serpent_Bracer", "cosplay_armor_masks"),
        ("MW_52AL_EmberCore_Elven_Openwork_Gem_Filigree_Bracer", "cosplay_armor_masks"),
        ("MW_58AL_DeathKnight_Horned_Skull_Runic_Bracer", "cosplay_armor_masks"),
        ("MW_212_Topological_Truss_Clamp_Headphone_And_Cable_Dock", "bambu_functional_desk"),
        ("MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite", "bambu_functional_desk"),
        ("MW_91_Curled_Tentacle_Shelf_Octopus", "pip_fidgets_decor"),
        ("MW_93_Sleeping_Nine_Tailed_Kitsune_Waterfall", "pip_fidgets_decor"),
        ("MW_94_Kinetic_Blooming_Lotus_Tea_Lamp", "embercore_led_props"),
        ("MW_60_Flinns_Lantern_XL_19in", "embercore_led_props"),
    ],
)
def test_lane_classification_accuracy(audit_and_exports, folder_key, expected_lane):
    res, _ = audit_and_exports
    by_key = {m["key"]: m for m in res["audit"]}
    assert by_key[folder_key]["lane"] == expected_lane


# ---------------------------------------------------------------------------
# 2. Winner protection shield & private legacy exclusion
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "folder_key",
    [
        "MW_31_Octagonal_European_4in1_Chainmail_Full_Plate",
        "MW_64_Dragon_Shield_Door_Knocker",
        "MW_19_Cat_Butt_Christmas_Ornament_Bauble",
        "MW_304B_Jester_Mask_Only",
        "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack",
        "01_Universal_Miniature_Bases",
        "02_Parametric_Movement_Trays",
        "03_Base_Size_Converters",
        "04_Display_Plinths_And_Flight_Stands",
    ],
)
def test_winners_protected_and_absent_from_rescue_batch(audit_and_exports, folder_key):
    res, _ = audit_and_exports
    by_key = {m["key"]: m for m in res["audit"]}
    batch_keys = {b["key"] for b in res["batch"]}
    assert by_key[folder_key]["status"] == "PROTECTED_DO_NOT_CHURN"
    assert folder_key not in batch_keys


@pytest.mark.parametrize(
    "folder_key",
    [
        "01_Universal_Miniature_Bases",
        "02_Parametric_Movement_Trays",
        "03_Base_Size_Converters",
    ],
)
def test_scad_01_to_03_additive_only_note(audit_and_exports, folder_key):
    res, _ = audit_and_exports
    by_key = {m["key"]: m for m in res["audit"]}
    note = by_key[folder_key]["additive_only_note"].lower()
    assert "ready-plates" in note
    assert "never title churn" in note


def test_private_legacy_pool_plug_excluded(audit_and_exports):
    res, _ = audit_and_exports
    by_key = {m["key"]: m for m in res["audit"]}
    assert by_key[rescuer.PRIVATE_LEGACY_KEY]["status"] == "PRIVATE_LEGACY_EXCLUDED"
    assert rescuer.PRIVATE_LEGACY_KEY not in {b["key"] for b in res["batch"]}
    assert rescuer.PRIVATE_LEGACY_KEY not in {r["key"] for r in res["runners_up"]}


# ---------------------------------------------------------------------------
# 3. Top-15 strict SEO, tags, hooks, URLs, and evidence checks
# ---------------------------------------------------------------------------
def test_top15_count_and_batch_split(audit_and_exports):
    res, _ = audit_and_exports
    batch = res["batch"]
    assert len(batch) == 15
    assert [b["batch"] for b in batch] == [1] * 5 + [2] * 5 + [3] * 5
    upsides = [b["upside"] for b in batch]
    assert upsides == sorted(upsides, reverse=True)


def test_top15_titles_strict_rules(audit_and_exports):
    res, _ = audit_and_exports
    bank = rescuer.load_bank()
    jargon = rescuer.all_jargon_leads(bank)
    for b in res["batch"]:
        t = b["after_title"]
        assert len(t) <= 50, f"{b['code']} title over 50 chars: {t!r}"
        assert len(t) >= 20, f"{b['code']} title too short: {t!r}"
        assert not rescuer.coined_words(t), f"{b['code']} coined word in title: {t!r}"
        assert not rescuer.leading_jargon(t, jargon), f"{b['code']} jargon lead in title: {t!r}"
        assert not rescuer.ip_hits(t), f"{b['code']} IP token in title: {t!r}"
        assert not rescuer.nora_hits(t), f"{b['code']} Nora leak in title: {t!r}"
        assert b["violations"]["title"] == [], f"{b['code']} title violations: {b['violations']['title']}"


def test_top15_tags_exact_10_clean_and_evidence_verified(audit_and_exports):
    res, _ = audit_and_exports
    tree_models = {
        "MW_78_Laying_On_Back_Book_Baby_Dragon",
        "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest",
        "MW_28_Fantasy_War_Hammer",
    }
    for b in res["batch"]:
        tags = b["after_tags"]
        assert len(tags) == 10, f"{b['code']} tag count {len(tags)}: {tags}"
        assert len(set(tags)) == 10, f"{b['code']} duplicate tags: {tags}"
        for tg in tags:
            assert tg == tg.lower().strip(), f"{b['code']} unnormalized tag: {tg!r}"
            assert not rescuer.ip_hits(tg), f"{b['code']} IP tag: {tg!r}"
            assert not rescuer.nora_hits(tg), f"{b['code']} Nora tag: {tg!r}"
        if b["key"] in tree_models:
            assert "no supports" not in tags, f"{b['code']} falsely claims no supports!"
            assert "support free" not in tags, f"{b['code']} falsely claims support free!"
        assert b["violations"]["tags"] == [], f"{b['code']} tag violations: {b['violations']['tags']}"


def test_top15_hooks_voice_and_guardrails(audit_and_exports):
    res, _ = audit_and_exports
    for b in res["batch"]:
        assert len(b["hook_lines"]) == 2
        assert b["violations"]["hook"] == [], f"{b['code']} hook violations: {b['violations']['hook']}"
        assert b["compliant"] is True


def test_top15_urls_match_live_links(audit_and_exports):
    res, _ = audit_and_exports
    live = json.loads(
        (rescuer.find_drive_root() / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json")
        .read_text(encoding="utf-8")
    )["models"]
    for b in res["batch"]:
        assert rescuer.is_valid_mw_url(b["live_url"]), f"Invalid URL: {b['live_url']}"
        assert b["live_url"] == live[b["key"]]["url"], f"URL mismatch for {b['key']}"


def test_sprint01_independent_crosscheck_clean(audit_and_exports):
    res, _ = audit_and_exports
    for b in res["batch"]:
        s_after = b.get("sprint01_after")
        assert s_after and "score" in s_after
        assert s_after["hard_fails"] == [], f"{b['code']} Sprint01 hard fails: {s_after['hard_fails']}"
        assert s_after["score"] >= 93, f"{b['code']} Sprint01 score too low: {s_after['score']}"
        s_before = b.get("sprint01_before")
        if s_before and "score" in s_before:
            assert s_after["score"] >= s_before["score"], (
                f"{b['code']} regressed on Sprint01: {s_before['score']} -> {s_after['score']}"
            )


# ---------------------------------------------------------------------------
# 4. Keyword bank hygiene & exports (.json, .md, .docx)
# ---------------------------------------------------------------------------
def test_keyword_bank_5_lanes_ip_safe_and_clean():
    bank = rescuer.load_bank()
    lanes = bank["lanes"]
    expected = {
        "grimdad_tabletop",
        "cosplay_armor_masks",
        "embercore_led_props",
        "bambu_functional_desk",
        "pip_fidgets_decor",
    }
    assert set(lanes.keys()) == expected
    waste = {rescuer.norm_tag(w) for w in bank["global_waste_tags"]}
    for lname, ld in lanes.items():
        for field in ("high_volume_cores", "mid_tier_niche_tags", "feature_filter_tags", "buyer_intent_tags"):
            assert len(ld[field]) >= 8, f"{lname}.{field} too sparse ({len(ld[field])})"
        assert len(ld["banned_jargon_leads"]) >= 6
        assert "brand_tag" in ld
        pos = ld["high_volume_cores"] + ld["mid_tier_niche_tags"] + ld["feature_filter_tags"] + ld["buyer_intent_tags"]
        if ld["brand_tag"]:
            pos.append(ld["brand_tag"])
        normed = [rescuer.norm_tag(x) for x in pos]
        assert len(normed) == len(set(normed)), f"Duplicate tags inside {lname}: {normed}"
        for t in normed:
            assert not rescuer.ip_hits(t), f"IP hit in {lname}: {t}"
            assert not rescuer.nora_hits(t), f"Nora hit in {lname}: {t}"
            assert t not in waste, f"Waste tag in positive list {lname}: {t}"


def test_exports_and_docx_parse_cleanly(audit_and_exports):
    res, paths = audit_and_exports
    for p in paths.values():
        assert Path(p).is_file() and Path(p).stat().st_size > 1000

    audit_data = json.loads(Path(paths["audit_json"]).read_text(encoding="utf-8"))
    batch_data = json.loads(Path(paths["batch_json"]).read_text(encoding="utf-8"))
    md_text = Path(paths["batch_md"]).read_text(encoding="utf-8")
    assert len(audit_data["models"]) == 65
    assert len(batch_data["models"]) == 15

    doc = docx.Document(paths["batch_docx"])
    assert len(doc.tables) >= 18
    all_docx = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
    assert "Batch 1: Highest Impact 5" in all_docx
    assert "Batch 2: Next 5" in all_docx
    assert "Batch 3: Final 5" in all_docx
    assert "Exclusive stays OFF" in all_docx

    for b in res["batch"]:
        assert b["live_url"] in all_docx
        assert b["after_title"] in all_docx
        assert ", ".join(b["after_tags"]) in all_docx
        for ln in b["hook_lines"]:
            assert ln in all_docx

    combined = all_docx + "\n" + md_text + "\n" + json.dumps(batch_data)
    assert not rescuer.nora_hits(combined), f"Nora leak in exports: {rescuer.nora_hits(combined)}"
    for nm in rescuer.load_bank()["personal_name_tokens"]:
        assert not re.search(rf"\b{re.escape(nm)}\b", combined, re.I), f"Personal name {nm!r} leaked in exports!"
