"""Permanent integration & regression tests for the promoted `cosplaydad.seo` suite."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from cosplaydad.config import find_workspace_root
from cosplaydad.publishing.audit_rules_v2 import AuditReportV2
from cosplaydad.seo import (
    catalog_seo_rescuer,
    links_hub_seo,
    mw_seo_engine,
    pin_catalog,
    pwa_seo_compiler,
    pwa_seo_validator,
    seo_audit_plugin,
    seo_telemetry,
)


WS = find_workspace_root()
PWA = WS / "pwa_public"


def test_mw_seo_engine_flags_codenames_and_passes_winners():
    bad = mw_seo_engine.score_title("HelixLock 12-Fin Star Passthrough Fidget Spinner")
    assert any("codename" in f.rule_id for f in bad.findings)
    good = mw_seo_engine.score_title("Miniature Bases 15-170mm Maker | GrimDad", is_grimdad=True)
    assert good.hard_fails == []
    assert good.score >= 95


def test_seo_audit_plugin_zero_false_positive_fails_on_gold():
    rep = AuditReportV2(package_path="MW_31", package_name="MW_31", platform="makerworld")
    seo_audit_plugin.run_seo_checks_v2(
        rep,
        title="Print-in-Place European 4-in-1 Chainmail Sheet",
        tags=[
            "chainmail", "cosplay armor", "print in place", "no supports",
            "medieval", "larp", "ren faire", "flexible fabric", "a1 mini", "costume",
        ],
        description="Print-in-place European 4-in-1 chainmail sheet — prints flat with zero supports on Bambu P2S and A1 Mini.",
        is_grimdad=False,
        has_a1_mini_profile=True,
        is_ip_safe_line=True,
        package_name="MW_31",
    )
    assert len(rep.fails) == 0


def test_pwa_public_static_seo_validates_cleanly():
    rep = pwa_seo_validator.validate_compiled_pwa(PWA, PWA, "https://cosplaydad3d.web.app")
    assert rep.floor_pass, f"PWA SEO validation failed: {rep.to_dict()}"
    assert (PWA / "robots.txt").is_file()
    assert (PWA / "sitemap.xml").is_file()
    for rel in ("index.html", "links.html", "rei/index.html", "asuka/index.html", "rina/index.html", "caitlyn/index.html"):
        txt = (PWA / rel).read_text(encoding="utf-8")
        assert "Loading Model..." not in txt
        assert "Loading 3D models..." not in txt
        assert "Kevin McKinney" not in txt
        assert "velvetcaliper" not in txt.lower()


def test_links_hub_classifier_fixes_known_misclassifications():
    c_coasters = links_hub_seo.classify_model_for_hub(
        {
            "folder_key": "MW_265_Stealth_Feline_Filigree_Coasters_And_Caddy",
            "title": "Stealth Cat Butt Filigree Coasters & Fluted Caddy",
        }
    )
    assert c_coasters.collection_key == "functional"
    c_kitsune = links_hub_seo.classify_model_for_hub(
        {
            "folder_key": "MW_93_Sleeping_Nine_Tailed_Kitsune_Waterfall",
            "title": "Sleeping Nine-Tailed Kitsune - Bookshelf Sitter",
        }
    )
    assert c_kitsune.collection_key == "shelf"
    # Cooper verified live MakerWorld Dec 28, 2026: MW_70 (3792443) sits in Cosplay Armor & Bracers only.
    c_mw70 = links_hub_seo.classify_model_for_hub(
        {
            "key": "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite",
            "mw_title": "Studio Prop, Weapon & Ornament Cradle Suite",
        }
    )
    assert c_mw70.collection_key == "armor"


def test_dec28_kevin_rulings_mw99_genshin_tagcap_and_pin10():
    bank = catalog_seo_rescuer.load_bank()
    assert bank["tag_rules"]["exact_tag_count"] == 10
    assert bank["tag_rules"]["preserve_kevin_franchise_names_in_titles"] is True
    briefs = catalog_seo_rescuer.load_briefs()["briefs"]
    mw99_title = briefs["MW_99_Baroque_Diamond_Filigree_Ponytail_Crest"]["title_candidates"][0]
    assert mw99_title == "Filigree Ponytail Hair Crown - Genshin Cosplay Wig"
    assert len(mw99_title) == 50
    assert catalog_seo_rescuer.title_violations(
        mw99_title,
        core_noun="Hair Crown",
        before="Vodyanitsas Ponytail hair crest, filigree, Genshin",
        bank=bank,
        lane="cosplay_armor_masks",
    ) == []
    pin10 = next(s for s in pin_catalog.get_pin_specs() if s.pin_id == "PIN_10")
    assert pin10.headline_lines == ("Jester Mask", "The Freak Circus")
    assert "Horned" not in pin10.pin_title
    assert "p:domain_verify" in (PWA / "links.html").read_text(encoding="utf-8")


def test_keyword_bank_and_pin_catalog_ip_and_firewall_clean():
    bank = catalog_seo_rescuer.load_bank()
    assert len(bank["lanes"]) == 5
    specs = pin_catalog.get_pin_specs()
    assert len(specs) == 12
    for s in specs:
        assert pin_catalog.find_firewall_violations(s.pin_title + " " + s.pin_description) == []
        assert pin_catalog.find_privacy_violations(s.pin_title + " " + s.pin_description) == []


def test_seo_telemetry_classifier_and_utm_builder():
    assert seo_telemetry.classify_traffic_source("https://images.google.com/imgres?q=cosplay") == "google_images"
    assert seo_telemetry.classify_traffic_source("https://out.reddit.com/t3_abc") == "reddit"
    assert seo_telemetry.classify_traffic_source("https://pin.it/xyz") == "pinterest"
    assert seo_telemetry.classify_traffic_source("https://notgoogle.com/") == "other_referral"
    tracked = seo_telemetry.build_tracked_url(
        "https://cosplaydad3d.web.app/rina/",
        utm_source="pinterest",
        utm_medium="pin",
        utm_campaign="mw312_rina",
    )
    assert "utm_source=pinterest" in tracked and "utm_campaign=mw312_rina" in tracked


def test_analytics_js_node_verification():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    chk = subprocess.run([node, "--check", str(PWA / "analytics.js")], capture_output=True, text=True)
    assert chk.returncode == 0, chk.stderr
    verifier = WS / "tests" / "helpers" / "verify_analytics_js.js"
    if verifier.is_file():
        run = subprocess.run([node, str(verifier), "--merged-test", str(PWA / "analytics.js")], capture_output=True, text=True)
        assert run.returncode == 0, run.stdout + "\n" + run.stderr


def test_cd3d_seo_cli_help():
    from cosplaydad.cli import main as cd3d_main

    assert cd3d_main(["seo", "--help"]) == 0
