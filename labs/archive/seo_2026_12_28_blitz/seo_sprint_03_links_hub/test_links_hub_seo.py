"""Tests for seo_sprint_03_links_hub (`links_hub_seo.py` + `url_stamper_dropin.py`)."""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

import pytest

import benchmark_links_hub as B
import links_hub_seo as L
import url_stamper_dropin as D

STAGING = B.STAGING


@pytest.fixture(scope="module")
def compiled():
    return L.compile_links_hub(STAGING, pwa_root=B.WORKSPACE / "pwa_public",
                               extra_candidates=B.ADVERSARIAL_PRIVATE)


@pytest.fixture(scope="module")
def page(compiled):
    return compiled["html"]


# ---------------------------------------------------------------- classifier

@pytest.mark.parametrize("code", B.MISSION_SPOT_CHECKS)
def test_mission_spot_checks(compiled, code):
    got = {m.code: m.collection_key for m in compiled["models"]}
    assert got.get(code) == B.GROUND_TRUTH[code], f"{code}: {got.get(code)} != {B.GROUND_TRUTH[code]}"


def test_full_ground_truth_zero_misclassified(compiled):
    a = B.score_classification(compiled["models"], compiled["excluded"])
    assert a["misclassified"] == []
    assert a["unknown_extra_codes"] == []
    assert a["accuracy"] == 1.0


def test_public_count_covers_all_live_registry_models(compiled):
    assert len(compiled["models"]) == len(compiled["registry"]) >= 64


def test_collection_counts_match_shared_state_where_verified(compiled):
    from collections import Counter

    c = Counter(m.collection_key for m in compiled["models"])
    assert c["grimdad"] == 5 and c["embercore"] == 4 and c["masks"] == 7
    assert c["shelf"] == 17 and c["fidgets"] == 5
    assert c["armor"] + c["functional"] == 26  # 15 + 12 on MakerWorld minus the private pool plug


def test_known_bug_regressions():
    mw265 = L.classify_model_for_hub({"key": "MW_265_Stealth_Feline_Filigree_Coasters_And_Caddy",
                                      "mw_title": "Stealth Cat Butt Filigree Coasters & Fluted Caddy",
                                      "archetype": "cosplay_led"})
    mw93 = L.classify_model_for_hub({"key": "MW_93_Sleeping_Nine_Tailed_Kitsune_Waterfall",
                                     "mw_title": "Sleeping Nine-Tailed Kitsune - Bookshelf Sitter"})
    assert mw265.tag_line == "Functional & Home Decor" and mw265.collection_name == "Functional & Gifts"
    assert mw93.tag_line == "Bookshelf Edge Sitter" and mw93.collection_name == "Shelf Sitters & Book Nooks"


def test_embercore_folder_name_does_not_hijack_bracer():
    c = L.classify_model_for_hub({"key": "MW_52AL_EmberCore_Elven_Openwork_Gem_Filigree_Bracer",
                                  "mw_title": "Elven Openwork Gem Filigree Cosplay Bracer"})
    assert c.collection_key == "armor"


def test_future_grimdad_code_band():
    c = L.classify_model_for_hub({"key": "MW_503_Gothic_Ruins_Pack", "mw_title": "Gothic Ruin Walls 28mm | GrimDad"})
    assert c.collection_key == "grimdad" and c.tag_line == "GrimDad • 28–32mm Tabletop"


@pytest.mark.parametrize("rec", B.ADVERSARIAL_PRIVATE)
def test_private_and_firewalled_records_excluded(rec, compiled):
    assert L.classify_model_for_hub(rec).public is False
    assert rec["key"] not in {m.key for m in compiled["models"]}


def test_canonical_codes():
    assert L.canonical_code({"key": "01_Universal_Miniature_Bases", "short_id": "3713706"}) == "SCAD_01"
    assert L.canonical_code({"key": "MW_60_Flinns_Lantern_XL_19in", "short_id": "MW_60_XL"}) == "MW_60_XL"
    assert L.canonical_code({"key": "MW_304B_Jester_Mask_Only", "short_id": "3917749"}) == "MW_304B"
    assert L.canonical_code({"key": "MW_44AL_Void_Walker_Runic_Smoke_Bracer", "short_id": "11441032"}) == "MW_44AL"


# ---------------------------------------------------------------- HTML / SEO

def test_html5_valid(page):
    v = L.validate_html5(page)
    assert v["ok"], v["errors"]


def test_jsonld_itemlist_matches_registry(page, compiled):
    reg_urls = {e["url"] for e in compiled["registry"].values()}
    j = L.validate_jsonld(page, reg_urls)
    assert j["ok"], j["errors"]
    assert "CollectionPage" in j["graph_types"] and "ItemList" in j["graph_types"]


def test_meta_completeness_full(page, compiled):
    m = B.score_meta(page, compiled["models"])
    assert set(m["failed"]) <= B.SOFT_CHECKS, m["failed"]


def test_canonical_og_twitter_analytics(page):
    assert '<link rel="canonical" href="https://cosplaydad3d.web.app/links.html" />' in page
    for prop in ("og:title", "og:description", "og:url", "og:image", "og:type"):
        assert f'property="{prop}"' in page
    assert 'name="twitter:card" content="summary_large_image"' in page
    assert page.count('<script src="/analytics.js" defer></script>') == 1
    assert '<meta name="description"' in page


def test_link_graph_and_firewall(page, compiled):
    c = B.score_link_graph(page, compiled["models"], compiled["registry"])
    assert c["score"] == 1.0, c["failed"]


def test_zero_leaks(page):
    leaks = B.leak_report(page)
    assert leaks == {"firewall": [], "private": [], "personal_name": [], "ip": []}


def test_all_makerworld_urls_match_registry(page, compiled):
    reg_urls = {e["url"] for e in compiled["registry"].values()}
    hrefs = set(re.findall(r'href="(https://makerworld\.com/en/models/[^"]+)"', page))
    assert hrefs == reg_urls


def test_pill_bar_and_direct_web(page):
    nav = re.search(r'<nav class="pills".*?</nav>', page, re.S).group(0)
    labels = re.findall(r">([^<]+)</a>", nav)
    assert labels == ["All", "GrimDad Tabletop", "Cosplay Armor", "EmberCore LED", "Masks", "Shelf Sitters",
                      "Functional", "Fidgets"]
    for path in ("/rina/", "/caitlyn/", "/rei/", "/asuka/", "/"):
        assert f'href="{path}"' in page


def test_render_is_deterministic(compiled):
    a = L.render_links_hub_html(compiled["models"])
    b = L.render_links_hub_html(list(reversed(compiled["models"])))
    assert a == b


def test_gsc_token_slot(compiled):
    with_tok = L.render_links_hub_html(compiled["models"], gsc_verification_token="abc123")
    assert '<meta name="google-site-verification" content="abc123" />' in with_tok
    assert L.validate_html5(with_tok)["ok"]


def test_card_copy_unique_and_not_boilerplate(page, compiled):
    descs = [m.desc for m in compiled["models"]]
    assert len(descs) == len(set(descs))
    assert not any(L.GENERIC_DESC_RE.match(d) for d in descs)
    assert B._thin_desc_ok(page)
    mw265 = next(m for m in compiled["models"] if m.code == "MW_265")
    assert "Tree Supports" not in mw265.desc and "coaster" in mw265.desc.lower()


def test_future_generic_desc_gets_title_grounded_copy():
    d = L.card_desc_for("MW_999", "Sleeping Baby Fox - Bookshelf Edge Sitter",
                        "0.16 mm – 0.20 mm • Organic Tree Supports (buildplate only)", "shelf")
    assert d.startswith("Sleeping Baby Fox:") and "bookshelf edge sitter" in d


def test_sanitize_strips_char_count_junk_and_names():
    assert L.sanitize_public_text("0.16mm 2-Plate [43/50 chars]") == "0.16mm 2-Plate"
    assert L.sanitize_public_text("Made by Kevin McKinney", fallback="X") == "X"


# ---------------------------------------------------------------- drop-in

def test_upgrade_real_legacy_links_html(compiled):
    legacy = B.PWA_LINKS.read_text(encoding="utf-8")
    up = L.upgrade_existing_links_html(legacy, registry_models=compiled["registry"])
    assert L.validate_html5(up)["ok"]
    assert L.validate_jsonld(up)["ok"]
    legacy_keys = {c["key"] for c in L.parse_hub_cards(legacy) if c["key"]}
    assert legacy_keys <= {c["key"] for c in L.parse_hub_cards(up)}
    assert L.upgrade_existing_links_html(up, registry_models=compiled["registry"]) == up


def test_dropin_score_full(compiled):
    d = B.score_dropin_gsc(compiled["registry"], compiled["models"])
    assert d["score"] == 1.0, (d["failed"], d.get("e2e_error"))


def test_patch_is_idempotent_and_anchored():
    src = D.URL_STAMPER_PATH.read_text(encoding="utf-8")
    once = D.build_patched_url_stamper(src)
    assert D.build_patched_url_stamper(once) == once
    with pytest.raises(D.PatchAnchorError):
        D.build_patched_url_stamper(src.replace("def _mirror_hub_html_to_pwa(", "def _renamed("))


def test_card_meta_from_specs_drop_in():
    class S:
        short_id, mw_title, archetype = "MW_265", "Stealth Cat Butt Filigree Coasters & Fluted Caddy", "cosplay_led"
        file_note, profile_summary, layer_height, supports = "", "", "0.16 mm", "Tree"

    emoji, tag, desc = L.card_meta_from_specs(S(), "CATBUTT", folder_name="MW_265_Stealth_Feline_Filigree_Coasters_And_Caddy")
    assert (emoji, tag) == ("🎁", "Functional & Home Decor") and len(desc) <= 92


# ---------------------------------------------------------------- GSC kit

def test_gsc_checklist_contents():
    p = L.generate_gsc_checklist(STAGING, public_model_count=64)
    txt = p.read_text(encoding="utf-8")
    for u in L.GSC_DAY1_URLS:
        assert f"`https://cosplaydad3d.web.app{u}`" in txt
    assert "https://cosplaydad3d.web.app/sitemap.xml" in txt and "URL prefix" in txt
    assert "HTML file" in txt and "google-site-verification" in txt
    assert not re.search(r"mc\s*kinney", txt, re.I)


def test_gsc_verification_file_and_meta():
    fname, body = L.gsc_html_verification_file("google1a2b3c4d5e6f7a8b")
    assert fname == "google1a2b3c4d5e6f7a8b.html" and body == f"google-site-verification: {fname}\n"
    with pytest.raises(ValueError):
        L.gsc_html_verification_file("../../evil.html")
    with tempfile.TemporaryDirectory() as td:
        out = L.write_gsc_html_verification_file("google1a2b3c4d5e6f7a8b.html", Path(td))
        assert out.read_text(encoding="utf-8").startswith("google-site-verification:")
    html_in = "<!DOCTYPE html><html lang=\"en\"><head><title>x</title></head><body></body></html>"
    once = L.inject_gsc_verification_meta(html_in, "TOK")
    assert L.inject_gsc_verification_meta(once, "TOK") == once
    assert L.inject_gsc_verification_meta(once, "NEW").count("google-site-verification") == 1


def test_snapshot_fallback_is_hermetic(tmp_path):
    if not L.FIXTURE_SNAPSHOT.is_file():
        pytest.skip("no snapshot")
    src = L.load_hub_sources(drive_root=tmp_path)  # empty dir -> snapshot fallback
    assert src["source"] == "snapshot" and len(src["registry"]) >= 64
    models, _ = L.build_public_models(src["registry"], src["catalog"])
    assert B.score_classification(models, [])["misclassified"] == []
