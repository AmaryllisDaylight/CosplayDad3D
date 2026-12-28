#!/usr/bin/env python3
"""
Objective benchmark for `seo_sprint_03_links_hub`.

    python benchmark_links_hub.py                # compile + score (no ledger write)
    python benchmark_links_hub.py --round R0 --hypothesis "..."   # + pytest + circuit_breaker.record_round

S = 35*A + 25*B + 20*C + 20*D
  A = catalog classification accuracy (ground-truth audit table, incl. adversarial private/VC rows)
  B = html meta / canonical / OG / Twitter / JSON-LD completeness
  C = internal link graph & firewall score
  D = url_stamper drop-in + GSC kit score
floor_pass = pytest 100% green AND 0 misclassified AND 0 leaks AND valid HTML + JSON-LD.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
STAGING = WORKSPACE / "_local_blitz_staging" / "seo_sprint_03_links_hub"
PWA_LINKS = WORKSPACE / "pwa_public" / "links.html"
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(WORKSPACE) not in sys.path:
    sys.path.insert(0, str(WORKSPACE))

import links_hub_seo as L  # noqa: E402
import url_stamper_dropin as D  # noqa: E402

# ---------------------------------------------------------------------------
# Ground-truth audit table (hand-audited against titles, SHARED_STATE.md collections, Dec 27 2026)
# ---------------------------------------------------------------------------
GROUND_TRUTH: Dict[str, str] = {
    # GrimDad Tabletop (5)
    "SCAD_01": "grimdad", "SCAD_02": "grimdad", "SCAD_03": "grimdad", "SCAD_04": "grimdad", "MW_502": "grimdad",
    # Cosplay Armor & Bracers
    "MW_37AL": "armor", "MW_39AL": "armor", "MW_43AL": "armor", "MW_44AL": "armor", "MW_46AL": "armor",
    "MW_48AL": "armor", "MW_49AL": "armor", "MW_50AL": "armor", "MW_51AL": "armor", "MW_52AL": "armor",
    "MW_58AL": "armor", "MW_61": "armor", "MW_31": "armor", "MW_28": "armor",
    # EmberCore & Lanterns (4)
    "MW_35": "embercore", "MW_60_XL": "embercore", "MW_60_HOOK": "embercore", "MW_94": "embercore",
    # Masks & Headsets (7)
    "MW_225": "masks", "MW_304B": "masks", "MW_311A": "masks", "MW_311B": "masks", "MW_302": "masks",
    "MW_66": "masks", "MW_99": "masks",
    # Shelf Sitters & Book Nooks (17)
    "MW_71": "shelf", "MW_74": "shelf", "MW_78": "shelf", "MW_82": "shelf", "MW_83": "shelf", "MW_84": "shelf",
    "MW_85": "shelf", "MW_86": "shelf", "MW_87": "shelf", "MW_88": "shelf", "MW_89": "shelf", "MW_90": "shelf",
    "MW_91": "shelf", "MW_92": "shelf", "MW_93": "shelf", "MW_226": "shelf", "MW_228": "shelf",
    # Functional & Gifts
    "SUITE_01": "functional", "MW_18": "functional", "MW_19": "functional", "MW_30": "functional",
    "MW_64": "functional", "MW_69": "functional", "MW_70": "functional", "MW_212": "functional",
    "MW_258": "functional", "MW_262": "functional", "MW_263": "functional", "MW_265": "functional",
    # Fidgets (5)
    "MW_201": "fidgets", "MW_202": "fidgets", "MW_209": "fidgets", "MW_250": "fidgets", "MW_259": "fidgets",
}
MISSION_SPOT_CHECKS = ("MW_265", "MW_93", "MW_502", "SCAD_01", "SCAD_02", "SCAD_03", "SCAD_04", "MW_304B",
                       "MW_60_XL", "MW_31", "MW_64", "MW_201", "MW_259", "MW_48AL", "MW_61", "MW_311A", "MW_311B")

# Adversarial candidates that MUST be excluded from the public hub.
ADVERSARIAL_PRIVATE: Tuple[Dict[str, Any], ...] = (
    {"key": "LEGACY_POOL_PLUG", "short_id": "LEGACY", "publish_status": "LEGACY",
     "mw_title": "Doughboy Pool Winterizing Return Plug & Cap w/ Tab",
     "url": "https://makerworld.com/en/models/3565617-doughboy-pool-winterizing-return-plug-cap-w-tab"},
    {"key": "VC_101_Velvet_Ear_Cuffs", "short_id": "VC_101", "mw_title": "VelvetCaliper Ear Cuff Pack",
     "url": "https://makerworld.com/en/models/3999001-ear-cuffs"},
    {"key": "MW_71_99_PRIVATE_Friend_Gift_10_Boutique_Bookshelves_DO_NOT_UPLOAD", "short_id": "MW_71P",
     "mw_title": "Boutique Bookshelf Gift", "url": "https://makerworld.com/en/models/3999002-boutique"},
)


def heartbeat(stage: str, msg: str) -> None:
    try:
        sys.path.insert(0, str(WORKSPACE / "labs" / "active" / "sprint_supervisor"))
        import circuit_breaker as cb  # type: ignore

        cb.heartbeat(STAGING, stage, msg)
    except Exception:
        pass


def _ratio(checks: List[Tuple[str, bool]]) -> Tuple[float, List[str]]:
    failed = [name for name, ok in checks if not ok]
    return (sum(1 for _, ok in checks if ok) / len(checks) if checks else 0.0), failed


def _meta(parser, attr: str, val: str) -> str:
    for m in parser.metas:
        if m.get(attr) == val:
            return m.get("content", "")
    return ""


# ---------------------------------------------------------------------------
# A. classification
# ---------------------------------------------------------------------------

def score_classification(models: List[L.HubModel], excluded: List[Dict[str, Any]]) -> Dict[str, Any]:
    got = {m.code: m.collection_key for m in models}
    mis = []
    for code, want in GROUND_TRUTH.items():
        if got.get(code) != want:
            mis.append({"code": code, "want": want, "got": got.get(code)})
    extra = sorted(set(got) - set(GROUND_TRUTH))
    adv_keys = {a["key"] for a in ADVERSARIAL_PRIVATE}
    adv_leaks = [m.key for m in models if m.key in adv_keys]
    adv_excluded = sum(1 for e in excluded if e["key"] in adv_keys)
    tag_ok = all(m.tag_line == L.COLLECTIONS_BY_KEY[m.collection_key].tag_line and
                 m.emoji == L.COLLECTIONS_BY_KEY[m.collection_key].emoji for m in models)
    total = len(GROUND_TRUTH) + len(ADVERSARIAL_PRIVATE) + len(extra) + 1
    correct = (len(GROUND_TRUTH) - len(mis)) + (len(ADVERSARIAL_PRIVATE) - len(adv_leaks)) + (1 if tag_ok else 0)
    spot_fail = [c for c in MISSION_SPOT_CHECKS if got.get(c) != GROUND_TRUTH[c]]
    return {
        "accuracy": correct / total,
        "misclassified": mis,
        "unknown_extra_codes": extra,
        "adversarial_leaks": adv_leaks,
        "adversarial_excluded": adv_excluded,
        "spot_check_failures": spot_fail,
        "tag_emoji_consistent": tag_ok,
        "public_count": len(models),
    }


# ---------------------------------------------------------------------------
# B. metadata completeness
# ---------------------------------------------------------------------------

def score_meta(page: str, models: List[L.HubModel]) -> Dict[str, Any]:
    v = L.validate_html5(page)
    p = v["parser"]
    canonical = f"{L.SITE_ORIGIN}/links.html"
    canon_links = [ln.get("href") for ln in p.links if ln.get("rel") == "canonical"]
    title_m = re.search(r"<title>(.*?)</title>", page, re.S)
    title = title_m.group(1) if title_m else ""
    desc = _meta(p, "name", "description")
    jl = L.validate_jsonld(page, [m.url for m in models])
    graph = []
    try:
        for b in L.extract_jsonld(page):
            graph.extend(b.get("@graph", [b]))
    except Exception:
        pass
    item_lists = [g for g in graph if g.get("@type") == "ItemList"]
    main_list = item_lists[0] if item_lists else {}
    jl_urls = {e.get("url") for g in item_lists for e in g.get("itemListElement", [])}
    org = next((g for g in graph if g.get("@type") == "Organization"), {})
    checks = [
        ("title_present_<=60", 10 <= len(title) <= 60),
        ("meta_description_110_160", 110 <= len(desc) <= 160),
        ("canonical_exact", canon_links == [canonical]),
        ("robots_index_follow", "index" in _meta(p, "name", "robots") and "follow" in _meta(p, "name", "robots")),
        ("og_type", _meta(p, "property", "og:type") == "website"),
        ("og_title", bool(_meta(p, "property", "og:title"))),
        ("og_description", bool(_meta(p, "property", "og:description"))),
        ("og_url_canonical", _meta(p, "property", "og:url") == canonical),
        ("og_image_abs", _meta(p, "property", "og:image").startswith("https://")),
        ("og_image_alt", bool(_meta(p, "property", "og:image:alt"))),
        ("og_site_name", bool(_meta(p, "property", "og:site_name"))),
        ("twitter_card", _meta(p, "name", "twitter:card") == "summary_large_image"),
        ("twitter_title", bool(_meta(p, "name", "twitter:title"))),
        ("twitter_description", bool(_meta(p, "name", "twitter:description"))),
        ("twitter_image", _meta(p, "name", "twitter:image").startswith("https://")),
        ("jsonld_valid_and_urls_match", jl["ok"]),
        ("jsonld_collectionpage", "CollectionPage" in jl.get("graph_types", [])),
        ("jsonld_itemlist_count", main_list.get("numberOfItems") == len(models)),
        ("jsonld_direct_web", all(f"{L.SITE_ORIGIN}{w['path']}" in jl_urls for w in L.DIRECT_WEB_EXCLUSIVES)),
        ("jsonld_org_sameAs_mw", L.MW_PROFILE_URL in (org.get("sameAs") or [])),
        ("html5_valid", v["ok"]),
        ("lang_en", p.html_lang == "en"),
        ("theme_color", bool(_meta(p, "name", "theme-color"))),
        ("manifest_icon", any(ln.get("rel") == "manifest" for ln in p.links) and any(ln.get("rel") == "icon" for ln in p.links)),
        ("gsc_slot", "google-site-verification" in page),
        ("semantic_main_nav_sections", p.tag_counts.get("main") == 1 and p.tag_counts.get("nav", 0) >= 2
         and p.tag_counts.get("section", 0) >= 8 and p.tag_counts.get("h2", 0) >= 8),
        ("analytics_once", page.count('src="/analytics.js"') == 1),
        ("card_desc_specific", _thin_desc_ok(page)),
    ]
    r, failed = _ratio(checks)
    return {"completeness": r, "failed": failed, "html_errors": v["errors"], "jsonld_errors": jl["errors"],
            "title_len": len(title), "desc_len": len(desc), "thin_desc_dupes": _thin_desc_dupes(page)}


GENERIC_DESC_RE = re.compile(r"^\s*0\.\d+\s*mm\s*[–-]\s*0\.\d+\s*mm\s*•\s*(organic tree supports.*|zero supports)\s*$", re.I)
# Soft (quality) checks: scored, but not hard test gates.
SOFT_CHECKS = frozenset({"card_desc_specific"})


def _thin_desc_dupes(page: str) -> Dict[str, int]:
    from collections import Counter

    descs = [c["desc"] for c in L.parse_hub_cards(page) if not c["featured"]]
    cnt = Counter(descs)
    return {d: n for d, n in cnt.items() if n > 1 or GENERIC_DESC_RE.match(d)}


def _thin_desc_ok(page: str) -> bool:
    """No duplicated / generic slicer-boilerplate card copy (thin duplicate content + often factually wrong)."""
    return not _thin_desc_dupes(page)


# ---------------------------------------------------------------------------
# C. internal link graph & firewall
# ---------------------------------------------------------------------------

def leak_report(page: str) -> Dict[str, List[str]]:
    visible = page
    return {
        "firewall": sorted({m.group(0) for pat in L.FIREWALL_PATTERNS for m in re.finditer(pat, visible, re.I)}),
        "private": sorted({m.group(0) for pat in L.PRIVATE_PATTERNS for m in re.finditer(pat, visible, re.I)}),
        "personal_name": sorted({m.group(0) for pat in L.PERSONAL_NAME_PATTERNS for m in re.finditer(pat, visible, re.I)}),
        "ip": L.find_ip_hits(visible),
    }


def _unresolved_internal(page: str) -> List[str]:
    """Every root-relative href/src (and same-origin og:image) must map to a real file in pwa_public/."""
    pwa = WORKSPACE / "pwa_public"
    refs = set(re.findall(r'(?:href|src)="(/[^"#?]*)"', page))
    refs |= {u[len(L.SITE_ORIGIN):] for u in re.findall(r'content="(https://cosplaydad3d\.web\.app/[^"]+)"', page)}
    bad = []
    for r in sorted(refs):
        rel = r.lstrip("/")
        target = pwa / rel
        if r.endswith("/"):
            target = target / "index.html"
        if not target.is_file():
            bad.append(r)
    return bad


def score_link_graph(page: str, models: List[L.HubModel], registry: Dict[str, Any]) -> Dict[str, Any]:
    v = L.validate_html5(page)
    p = v["parser"]
    cards = L.parse_hub_cards(page)
    primary_cards = [c for c in cards if not c["featured"]]
    reg_urls = {e.get("url") for e in registry.values()}
    public_urls = {m.url for m in models}
    pill_block = re.search(r'<nav class="pills"[^>]*>(.*?)</nav>', page, re.S)
    pills = re.findall(r'href="#([^"]+)"', pill_block.group(1)) if pill_block else []
    webx_block = re.search(r'<nav class="webx"[^>]*>(.*?)</nav>', page, re.S)
    webx = re.findall(r'href="([^"]+)"', webx_block.group(1)) if webx_block else []
    leaks = leak_report(page)
    sections = re.findall(r'<section class="cat" id="([^"]+)"', page)
    counts_ok = True
    for sid in sections:
        blk = re.search(rf'<section class="cat" id="{sid}".*?</section>', page, re.S).group(0)
        n_badge = int(re.search(r'<span class="count">(\d+)</span>', blk).group(1))
        n_cards = len(re.findall(r'<a class="btn"', blk))
        counts_ok &= n_badge == n_cards and n_cards > 0
    coll_links_ok = all(c.mw_collection_url in page for c in L.COLLECTIONS)
    checks = [
        ("pill_bar_8", len(pills) == 8 and pills[0] == "all"),
        ("pills_resolve", all(pp in p.ids for pp in pills)),
        ("all_7_category_sections", all(L.COLLECTIONS_BY_KEY[k].section_id in sections for k in L.CATEGORY_KEYS)),
        ("start_here_section", "cat-start-here" in sections),
        ("section_counts_match", counts_ok),
        ("direct_web_strip_5", [w["path"] for w in L.DIRECT_WEB_EXCLUSIVES] == webx),
        ("mw_collection_links_8", coll_links_ok),
        ("mw_profile_link", L.MW_PROFILE_URL in page),
        ("home_link", 'href="/"' in page),
        ("no_firewall_leak", not leaks["firewall"]),
        ("no_private_leak", not leaks["private"]),
        ("no_personal_name_leak", not leaks["personal_name"]),
        ("no_ip_token", not leaks["ip"]),
        ("all_card_urls_in_registry", all(c["url"] in reg_urls for c in cards)),
        ("all_public_models_linked", public_urls == {c["url"] for c in primary_cards}),
        ("unique_primary_cards", len(primary_cards) == len({c["key"] for c in primary_cards}) == len(models)),
        ("data_model_on_every_card", all(c["key"] for c in cards)),
        ("noopener_everywhere", v["ok"] or not any("noopener" in e for e in v["errors"])),
        ("no_dangling_anchors", not any("dangling" in e for e in v["errors"])),
        ("root_relative_links_resolve_to_real_files", not _unresolved_internal(page)),
    ]
    r, failed = _ratio(checks)
    return {"score": r, "failed": failed, "leaks": leaks, "n_cards": len(cards), "n_primary_cards": len(primary_cards)}


# ---------------------------------------------------------------------------
# D. url_stamper drop-in + GSC kit
# ---------------------------------------------------------------------------

class _Specs:
    def __init__(self, short_id: str, mw_title: str, archetype: str, file_note: str = "") -> None:
        self.short_id, self.mw_title, self.archetype, self.file_note = short_id, mw_title, archetype, file_note
        self.profile_summary, self.layer_height, self.supports = "", "0.16 mm", "Organic Tree"


def _code_map(models: List[L.HubModel]) -> Dict[str, str]:
    return {m.code: m.collection_key for m in models}


def run_stamper_e2e(registry: Dict[str, Any], legacy_html: str, work: Path) -> Dict[str, Any]:
    """Run the *patched* real url_stamper functions against temp dirs (never Drive / pwa_public)."""
    mod = D.load_sandbox_patched_module(STAGING)
    funnel = work / "funnel"
    ws = work / "ws"
    (ws / "pwa_public").mkdir(parents=True, exist_ok=True)
    funnel.mkdir(parents=True, exist_ok=True)
    (funnel / "MakerWorld_Bio_Link_Hub_Preview.html").write_text(legacy_html, encoding="utf-8")
    reg = {"models": dict(registry), "profile_url": L.MW_PROFILE_URL}
    new_key = "MW_266_Sleeping_Baby_Fox_Shelf_Sitter"
    new_url = "https://makerworld.com/en/models/3999999-sleeping-baby-fox-bookshelf-edge-sitter"
    new_title = "Sleeping Baby Fox - Bookshelf Edge Sitter"
    reg["models"][new_key] = {"short_id": "MW_266", "mw_title": new_title, "url": new_url, "archetype": "cosplay_led",
                              "desc_line": "1-piece print at 0.20 mm layers"}
    (funnel / "live_makerworld_links.json").write_text(json.dumps(reg, ensure_ascii=False), encoding="utf-8")
    specs = _Specs("MW_266", new_title, "cosplay_led", "1-piece print at 0.20 mm layers")
    emoji, tag, desc = mod._card_meta_for_specs(specs, "FOX", folder_name=new_key)
    out: Dict[str, Any] = {"card_meta": (emoji, tag, desc)}
    for _ in range(2):  # second run proves idempotency
        mod.update_bio_link_hub_html(funnel, ws, new_key, new_title, new_url, emoji, tag, desc)
    pwa = (ws / "pwa_public" / "links.html").read_text(encoding="utf-8")
    hub = (funnel / "MakerWorld_Bio_Link_Hub_Preview.html").read_text(encoding="utf-8")
    shelf_blk = re.search(r'<section class="cat" id="cat-shelf-sitters".*?</section>', pwa, re.S)
    out["pwa"] = pwa
    out["new_in_shelf"] = bool(shelf_blk and new_url in shelf_blk.group(0))
    out["new_card_count"] = pwa.count(f'data-model="{new_key}"')
    out["hub_upgraded"] = '<link rel="canonical"' in hub and "cat-shelf-sitters" in hub
    mod.remove_bio_link_hub_card(funnel, ws, new_key, stale_url=new_url)
    pwa2 = (ws / "pwa_public" / "links.html").read_text(encoding="utf-8")
    out["removed"] = new_url not in pwa2 and '<link rel="canonical"' in pwa2
    m265 = mod._card_meta_for_specs(_Specs("MW_265", "Stealth Cat Butt Filigree Coasters & Fluted Caddy", "cosplay_led"),
                                    "CATBUTT", folder_name="MW_265_Stealth_Feline_Filigree_Coasters_And_Caddy")
    m93 = mod._card_meta_for_specs(_Specs("MW_93", "Sleeping Nine-Tailed Kitsune - Bookshelf Sitter", "bookish_shelf"),
                                   "KITSUNE", folder_name="MW_93_Sleeping_Nine_Tailed_Kitsune_Waterfall")
    out["mw265_tag"], out["mw93_tag"] = m265[1], m93[1]
    return out


def score_dropin_gsc(registry: Dict[str, Any], models: List[L.HubModel]) -> Dict[str, Any]:
    legacy = PWA_LINKS.read_text(encoding="utf-8")  # READ-ONLY
    up = L.upgrade_existing_links_html(legacy, registry_models=registry)
    up2 = L.upgrade_existing_links_html(up, registry_models=registry)
    legacy_keys = {c["key"] for c in L.parse_hub_cards(legacy) if c["key"]}
    up_keys = {c["key"] for c in L.parse_hub_cards(up)}
    up_cards = L.parse_hub_cards(up)
    by_key_coll = {}
    for c in up_cards:
        if not c["featured"]:
            m = re.search(rf'data-model="{re.escape(c["key"])}" data-collection="([^"]+)"', up)
            by_key_coll[c["key"]] = m.group(1) if m else ""
    code_of = {m.key: m.code for m in models}
    up_mis = [k for k, coll in by_key_coll.items() if k in code_of and GROUND_TRUTH.get(code_of[k]) != coll]
    # stale URL + firewall injection on legacy
    stale = legacy.replace("https://makerworld.com/en/models/3937155-pipes-drums-scatter-pack-28mm-grimdad",
                           "https://makerworld.com/en/models/3937155-industrial-pipes-drums-10-piece-scatter-pack")
    stale += ('\n<a class="btn" href="https://cosplaydad3d.web.app/accessories.html"><div class="btn-title">VelvetCaliper</div></a>'
              '\n<a class="btn" data-model="LEGACY_POOL_PLUG" href="https://makerworld.com/en/models/3565617-doughboy-pool-winterizing-return-plug-cap-w-tab">'
              '<div class="btn-title">Doughboy Pool Winterizing Return Plug</div></a>')
    up_stale = L.upgrade_existing_links_html(stale, registry_models=registry)
    stale_fixed = ("3937155-pipes-drums-scatter-pack-28mm-grimdad" in up_stale
                   and "industrial-pipes-drums-10-piece" not in up_stale)
    firewall_stripped = not leak_report(up_stale)["firewall"] and not leak_report(up_stale)["private"]
    # patched stamper
    patch_ok, e2e = True, {}
    try:
        arts = D.write_integration_artifacts(STAGING)
        diff_txt = arts["diff"].read_text(encoding="utf-8")
        patch_ok = "_seo_upgrade_hub_html" in diff_txt and "card_meta_from_specs" in diff_txt
        with tempfile.TemporaryDirectory(prefix="sprint03_") as td:
            e2e = run_stamper_e2e(registry, legacy, Path(td))
    except Exception as exc:  # pragma: no cover - recorded as failure
        patch_ok = False
        e2e = {"error": repr(exc)}
    # GSC kit
    ck = L.generate_gsc_checklist(STAGING, public_model_count=len(models))
    ck_txt = ck.read_text(encoding="utf-8")
    fname, body = L.gsc_html_verification_file("google1a2b3c4d5e6f7a8b.html")
    injected = L.inject_gsc_verification_meta(up, "TOKEN123")
    injected2 = L.inject_gsc_verification_meta(injected, "TOKEN123")
    try:
        sm = ET.fromstring(L.render_sitemap_preview())
        sm_ok = len(sm) == 6
    except ET.ParseError:
        sm_ok = False
    checks = [
        ("legacy_upgrade_html_valid", L.validate_html5(up)["ok"]),
        ("legacy_upgrade_jsonld_valid", L.validate_jsonld(up)["ok"]),
        ("legacy_upgrade_preserves_data_models", legacy_keys <= up_keys),
        ("legacy_upgrade_zero_misclassified", not up_mis and len(by_key_coll) >= 60),
        ("legacy_upgrade_has_canonical_og", '<link rel="canonical"' in up and 'property="og:title"' in up),
        ("legacy_upgrade_analytics", up.count('src="/analytics.js"') == 1),
        ("upgrade_idempotent", up == up2),
        ("stale_url_fixed_from_registry", stale_fixed),
        ("firewall_cards_stripped", firewall_stripped),
        ("patch_builds_and_diff", patch_ok),
        ("stamper_e2e_new_model_in_shelf", bool(e2e.get("new_in_shelf"))),
        ("stamper_e2e_idempotent_single_card", e2e.get("new_card_count") == 1),
        ("stamper_e2e_hub_upgraded", bool(e2e.get("hub_upgraded"))),
        ("stamper_e2e_remove_works", bool(e2e.get("removed"))),
        ("stamper_mw265_functional", e2e.get("mw265_tag") == "Functional & Home Decor"),
        ("stamper_mw93_shelf", e2e.get("mw93_tag") == "Bookshelf Edge Sitter"),
        ("gsc_checklist_5_urls", all(f"`{L.SITE_ORIGIN}{u}`" in ck_txt for u in L.GSC_DAY1_URLS)),
        ("gsc_sitemap_and_prefix", f"{L.SITE_ORIGIN}/sitemap.xml" in ck_txt and "URL prefix" in ck_txt),
        ("gsc_both_verification_options", "HTML file" in ck_txt and "google-site-verification" in ck_txt),
        ("gsc_html_file_format", fname == "google1a2b3c4d5e6f7a8b.html" and body.strip() == f"google-site-verification: {fname}"),
        ("gsc_meta_inject_idempotent", injected == injected2 and injected.count('name="google-site-verification"') == 1),
        ("sitemap_robots_preview", sm_ok and "Sitemap: " in L.render_robots_preview()),
        ("checklist_no_full_name", not re.search(r"mc\s*kinney", ck_txt, re.I)),
    ]
    r, failed = _ratio(checks)
    return {"score": r, "failed": failed, "legacy_upgrade_misclassified": up_mis,
            "e2e_error": e2e.get("error"), "card_meta_new": e2e.get("card_meta")}


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def run_pytest() -> Dict[str, Any]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable, "-m", "pytest", str(HERE), "-q", "-p", "no:cacheprovider"],
                          capture_output=True, text=True, cwd=str(WORKSPACE), env=env)
    tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else proc.stderr[-300:]
    passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", tail)) else 0
    failed = int(m.group(1)) if (m := re.search(r"(\d+) failed", tail)) else 0
    errors = int(m.group(1)) if (m := re.search(r"(\d+) errors?", tail)) else 0
    return {"returncode": proc.returncode, "passed": passed, "failed": failed, "errors": errors, "tail": tail}


def run_benchmark(with_pytest: bool = False) -> Dict[str, Any]:
    heartbeat("benchmark", "compiling hub")
    res = L.compile_links_hub(STAGING, pwa_root=WORKSPACE / "pwa_public", extra_candidates=ADVERSARIAL_PRIVATE)
    page, models, registry = res["html"], res["models"], res["registry"]
    A = score_classification(models, res["excluded"])
    B = score_meta(page, models)
    C = score_link_graph(page, models, registry)
    heartbeat("benchmark", "drop-in + GSC scoring")
    Dd = score_dropin_gsc(registry, models)
    S = 35 * A["accuracy"] + 25 * B["completeness"] + 20 * C["score"] + 20 * Dd["score"]
    leaks = C["leaks"]
    floor = {
        "zero_misclassified": not A["misclassified"] and not A["unknown_extra_codes"] and not A["spot_check_failures"],
        "zero_private_vc_name_leaks": not A["adversarial_leaks"] and not any(leaks.values()),
        "html_valid": not B["html_errors"],
        "jsonld_valid": not B["jsonld_errors"],
    }
    out: Dict[str, Any] = {"S": round(S, 3), "A": A, "B": B, "C": C, "D": Dd, "floor": floor, "source": res["source"]}
    if with_pytest:
        heartbeat("benchmark", "running pytest")
        out["pytest"] = run_pytest()
        floor["pytest_green"] = out["pytest"]["returncode"] == 0 and out["pytest"]["failed"] == 0 and out["pytest"]["errors"] == 0
    out["floor_pass"] = all(floor.values())
    (STAGING / "benchmark_last.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    return out


CHAMPION_FILES = [str(HERE / f) for f in ("links_hub_seo.py", "url_stamper_dropin.py", "benchmark_links_hub.py",
                                          "test_links_hub_seo.py", "conftest.py", "pytest.ini")]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default=None)
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    args = ap.parse_args()
    out = run_benchmark(with_pytest=bool(args.round))
    summary = {
        "S": out["S"], "floor_pass": out["floor_pass"], "floor": out["floor"],
        "A": round(out["A"]["accuracy"], 4), "B": round(out["B"]["completeness"], 4),
        "C": round(out["C"]["score"], 4), "D": round(out["D"]["score"], 4),
        "B_failed": out["B"]["failed"], "C_failed": out["C"]["failed"], "D_failed": out["D"]["failed"],
        "misclassified": out["A"]["misclassified"], "pytest": out.get("pytest"), "source": out["source"],
    }
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    if args.round:
        sys.path.insert(0, str(WORKSPACE / "labs" / "active" / "sprint_supervisor"))
        import circuit_breaker as cb  # type: ignore

        failed_names = out["B"]["failed"] + out["C"]["failed"] + out["D"]["failed"]
        err_sig = "" if out["floor_pass"] else ("floor:" + ",".join(k for k, v in out["floor"].items() if not v))
        rec = cb.record_round(
            STAGING, args.round, out["S"], out["floor_pass"],
            floor_details=out["floor"],
            metrics={"A": summary["A"], "B": summary["B"], "C": summary["C"], "D": summary["D"],
                     "failed_checks": failed_names, "pytest": out.get("pytest"), "public_models": out["A"]["public_count"]},
            error_sig=err_sig, is_pivot=args.pivot, hypothesis=args.hypothesis, notes=args.notes,
            champion_files=CHAMPION_FILES,
        )
        print(json.dumps(rec["evaluation"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
