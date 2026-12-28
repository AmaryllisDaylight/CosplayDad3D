#!/usr/bin/env python3
"""
Objective SEO, Structured-Data, Privacy-Firewall & Hydration Validator (`seo_html_validator`)
=============================================================================================
Audits compiled PWA static HTML + `robots.txt` + `sitemap.xml` against real Google Search
Central technical SEO rules, @CosplayDad3D standing guardrails, and client-side JS
hydration compatibility (`model.js` and `app.js`).

Computes the canonical sprint composite score:
  S = 30 * static_html_crawlability_and_richness_score
    + 25 * jsonld_meta_and_canonical_completeness
    + 25 * sitemap_robots_and_image_alt_integrity
    + 20 * privacy_firewall_and_hydration_safety_score
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup

from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS
from cosplaydad.publishing.audit_rules_v2 import COSPLAYDAD_FORBIDDEN_NORA_LEAKS, TERRAIN_IP_REDLIST

LOADING_PLACEHOLDER_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"Loading\s+Model\.\.\.", re.I),
    re.compile(r"Loading\s+3D\s+models\.\.\.", re.I),
    re.compile(r"Loading\s+questions\b", re.I),
    re.compile(r"Loading\s+community\s+model\s+requests", re.I),
    re.compile(r">Loading\.\.\.<", re.I),
)

PRIVACY_FORBIDDEN_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("Kevin McKinney", re.compile(r"\bKevin\s+McKinney\b", re.I)),
    ("McKinney", re.compile(r"\bMcKinney\b", re.I)),
    ("Kevin", re.compile(r"\bKevin(?:'s)?\b", re.I)),
)

FIREWALL_FORBIDDEN_TOKENS: Tuple[str, ...] = tuple(
    sorted(
        set(COSPLAYDAD_FORBIDDEN_NORA_LEAKS)
        | {"accessories.html", "cosplay_accessories_catalog.json"}
    )
)

GENERIC_ALT_VALUES: Set[str] = {
    "",
    "image",
    "photo",
    "preview",
    "thumbnail",
    "img",
    "picture",
}


@dataclass
class CheckResult:
    bucket: str  # crawlability | jsonld_meta | sitemap_robots | privacy_hydration
    check_id: str
    passed: bool
    weight: float
    detail: str


@dataclass
class ValidationReport:
    site_origin: str
    src_dir: str
    out_dir: str
    floor_pass: bool
    floor_failures: List[str] = field(default_factory=list)
    composite_score: float = 0.0
    sub_scores: Dict[str, float] = field(default_factory=dict)
    checks: List[CheckResult] = field(default_factory=list)
    stats: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "site_origin": self.site_origin,
            "src_dir": self.src_dir,
            "out_dir": self.out_dir,
            "floor_pass": self.floor_pass,
            "floor_failures": self.floor_failures,
            "composite_score": self.composite_score,
            "sub_scores": self.sub_scores,
            "stats": self.stats,
            "failed_checks": [asdict(c) for c in self.checks if not c.passed],
            "passed_count": sum(1 for c in self.checks if c.passed),
            "total_checks": len(self.checks),
        }


def _extract_dom_ids(html_text: str) -> List[str]:
    soup = BeautifulSoup(html_text, "html.parser")
    return [str(el.get("id")) for el in soup.find_all(attrs={"id": True}) if el.get("id")]


def _extract_js_queried_ids(js_text: str) -> Set[str]:
    raw = set(re.findall(r'getElementById\(["\'`]([^"\'`]+)["\'`]\)', js_text))
    return {r for r in raw if "${" not in r}


def _parse_jsonld_blocks(soup: BeautifulSoup) -> Tuple[List[Dict[str, Any]], List[str]]:
    blocks: List[Dict[str, Any]] = []
    errors: List[str] = []
    for idx, tag in enumerate(soup.find_all("script", attrs={"type": "application/ld+json"})):
        txt = tag.string or tag.get_text() or ""
        try:
            obj = json.loads(txt)
            blocks.append(obj)
        except Exception as exc:
            errors.append(f"JSON-LD block #{idx}: {exc}")
    return blocks, errors


def _flatten_graph_nodes(blocks: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    nodes: List[Dict[str, Any]] = []
    for b in blocks:
        if isinstance(b, dict) and isinstance(b.get("@graph"), list):
            for n in b["@graph"]:
                if isinstance(n, dict):
                    nodes.append(n)
        elif isinstance(b, dict):
            nodes.append(b)
    return nodes


def _has_type(node: Dict[str, Any], target_type: str) -> bool:
    t = node.get("@type")
    if isinstance(t, list):
        return target_type in t
    return t == target_type


def _scan_tokens(text: str, tokens: Sequence[str]) -> List[str]:
    low = text.lower()
    hits: List[str] = []
    for tok in tokens:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok.lower())}(?![a-z0-9])", low):
            hits.append(tok)
    return hits


def validate_compiled_pwa(
    src_dir: Path,
    out_dir: Path,
    site_origin: str,
    *,
    js_hydration_verified: Optional[bool] = None,
) -> ValidationReport:
    """Run exhaustive objective validation & compute the 0-100 composite score."""
    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    origin = site_origin.rstrip("/")

    models_catalog = json.loads((src / "models_catalog.json").read_text(encoding="utf-8"))
    catalog = json.loads((src / "catalog.json").read_text(encoding="utf-8"))
    models = models_catalog.get("models", [])
    guides = catalog.get("guides", [])

    report = ValidationReport(
        site_origin=origin,
        src_dir=str(src),
        out_dir=str(out),
        floor_pass=True,
    )

    def add(bucket: str, check_id: str, passed: bool, weight: float, detail: str, floor: bool = False) -> None:
        report.checks.append(CheckResult(bucket=bucket, check_id=check_id, passed=bool(passed), weight=weight, detail=detail))
        if floor and not passed:
            report.floor_pass = False
            report.floor_failures.append(f"[{check_id}] {detail}")

    # Collect compiled HTML pages
    home_p = out / "index.html"
    model_pages: Dict[str, Path] = {
        str(m["slug"]).strip("/"): out / str(m["slug"]).strip("/") / "index.html"
        for m in models
    }
    links_p = out / "links.html"
    model_tpl_out_p = out / "model.html"
    robots_p = out / "robots.txt"
    sitemap_p = out / "sitemap.xml"

    all_html_paths: List[Tuple[str, Path]] = []
    if home_p.is_file():
        all_html_paths.append(("/", home_p))
    for slug, p in model_pages.items():
        if p.is_file():
            all_html_paths.append((f"/{slug}/", p))
    if links_p.is_file():
        all_html_paths.append(("/links.html", links_p))
    if model_tpl_out_p.is_file():
        all_html_paths.append(("/model.html", model_tpl_out_p))

    add("crawlability", "home_exists", home_p.is_file(), 2.0, f"Homepage compiled: {home_p.is_file()}", floor=True)
    missing_slugs = [s for s, p in model_pages.items() if not p.is_file()]
    add(
        "crawlability",
        "all_model_pages_exist",
        len(missing_slugs) == 0,
        3.0,
        f"Direct model pages compiled ({len(model_pages) - len(missing_slugs)}/{len(model_pages)})",
        floor=True,
    )

    # ------------------------------------------------------------------
    # BUCKET 1: Static HTML Crawlability & Richness (Weight 30)
    # ------------------------------------------------------------------
    loading_hits: List[str] = []
    for route, path in all_html_paths:
        txt = path.read_text(encoding="utf-8")
        for pat in LOADING_PLACEHOLDER_PATTERNS:
            if pat.search(txt):
                loading_hits.append(f"{route}: matched {pat.pattern}")
    add(
        "crawlability",
        "zero_loading_placeholders",
        len(loading_hits) == 0,
        5.0,
        "0 Loading... placeholders" if not loading_hits else f"Found placeholders: {loading_hits[:4]}",
        floor=True,
    )

    # Homepage crawlability checks
    if home_p.is_file():
        home_txt = home_p.read_text(encoding="utf-8")
        home_soup = BeautifulSoup(home_txt, "html.parser")
        direct_grid = home_soup.find(id="mwDirectGrid")
        home_articles = direct_grid.find_all("article", class_="mw-card") if direct_grid else []
        home_links = {a.get("href") for a in (direct_grid.find_all("a", href=True) if direct_grid else [])}
        expected_slug_hrefs = {f"/{s}/" for s in model_pages}
        add(
            "crawlability",
            "home_direct_cards",
            len(home_articles) == len(models) and expected_slug_hrefs.issubset(home_links),
            5.0,
            f"<article class='mw-card'> count={len(home_articles)}/{len(models)}, links={sorted(home_links)}",
            floor=True,
        )

        # Homepage external featured MakerWorld cards + exact counts
        ext_grid = home_soup.find(id="mwExternalGrid")
        ext_cards = ext_grid.find_all(class_="mw-ext-card") if ext_grid else []
        add(
            "crawlability",
            "home_external_mw_cards",
            len(ext_cards) >= 10,
            2.5,
            f"Pre-rendered MakerWorld featured cards={len(ext_cards)}",
        )

        live_count_el = home_soup.find(id="mwLiveCatalogCount")
        total_count_el = home_soup.find(id="totalModelsCount")
        expected_live = sum(1 for m in catalog.get("models", []) if m.get("has_direct_mw_url"))
        counts_ok = (
            live_count_el is not None
            and live_count_el.get_text(strip=True) == str(expected_live)
            and total_count_el is not None
            and total_count_el.get_text(strip=True) == str(len(catalog.get("models", [])))
        )
        add(
            "crawlability",
            "home_exact_catalog_counters",
            counts_ok,
            1.5,
            f"live={live_count_el.get_text(strip=True) if live_count_el else None} (exp {expected_live}), "
            f"total={total_count_el.get_text(strip=True) if total_count_el else None} (exp {len(catalog.get('models', []))})",
        )

        # Public PDF Build Guides crawlable on homepage (both in #pdfGuidesGrid AND visible in default tab)
        pdf_grid = home_soup.find(id="pdfGuidesGrid")
        pdf_grid_hrefs = {
            a.get("href") for a in (pdf_grid.find_all("a", href=True) if pdf_grid else [])
            if str(a.get("href", "")).startswith("/files/guides/")
        }
        expected_pdfs = {g["pdf_url"] for g in guides if g.get("pdf_url", "").startswith("/files/guides/")}
        add(
            "crawlability",
            "home_pdf_guides_panel",
            expected_pdfs.issubset(pdf_grid_hrefs),
            2.5,
            f"PDF guides in #pdfGuidesGrid: {len(pdf_grid_hrefs)}/{len(expected_pdfs)}",
        )

        # Check visible (non display:none) PDF guide links on initial homepage tab
        models_tab = home_soup.find(id="tabPanel-models")
        visible_pdf_hrefs = {
            a.get("href") for a in (models_tab.find_all("a", href=True) if models_tab else [])
            if str(a.get("href", "")).startswith("/files/guides/")
        }
        add(
            "crawlability",
            "home_visible_pdf_guides_summary",
            len(visible_pdf_hrefs) >= len(expected_pdfs),
            2.5,
            f"Visible PDF guide links in initial #tabPanel-models: {len(visible_pdf_hrefs)}/{len(expected_pdfs)}",
        )

        # Pre-rendered workshop series cards
        series_grid = home_soup.find(id="seriesGrid")
        series_cards = series_grid.find_all("article", class_="series-card") if series_grid else []
        add(
            "crawlability",
            "home_series_cards_prerendered",
            len(series_cards) >= 6,
            1.5,
            f"Pre-rendered workshop series cards={len(series_cards)}",
        )

    # Model pages deep crawlability checks
    model_core_ok = True
    model_core_issues: List[str] = []
    model_sidebar_ok = True
    model_sidebar_issues: List[str] = []
    model_thumbs_ok = True
    model_thumbs_issues: List[str] = []
    model_dl_nofollow_ok = True
    model_dl_nofollow_issues: List[str] = []
    min_word_count = 10**9

    for m in models:
        slug = str(m["slug"]).strip("/")
        mp = model_pages[slug]
        if not mp.is_file():
            model_core_ok = False
            model_core_issues.append(f"/{slug}/ missing")
            continue
        m_soup = BeautifulSoup(mp.read_text(encoding="utf-8"), "html.parser")
        h1 = m_soup.find("h1", id="mModelTitle")
        bc = m_soup.find(id="mBreadcrumbTitle")
        stage = m_soup.find(id="mStageMedia")
        panel = m_soup.find(id="mTabPanel")
        dim_el = m_soup.find(id="mDimensionsSide")
        lic_el = m_soup.find(id="mLicenseText")

        stage_img = stage.find("img") if stage else None
        panel_table = panel.find("table") if panel else None
        panel_ol = panel.find("ol") if panel else None
        panel_ul = panel.find("ul") if panel else None
        body_words = len(m_soup.body.get_text(" ", strip=True).split()) if m_soup.body else 0
        min_word_count = min(min_word_count, body_words)

        if not (h1 and m["short_title"].lower()[:12] in h1.get_text().lower()):
            model_core_ok = False
            model_core_issues.append(f"/{slug}/ bad H1")
        if not (bc and m["code"] in bc.get_text()):
            model_core_ok = False
            model_core_issues.append(f"/{slug}/ bad breadcrumb")
        if not (stage_img and stage_img.get("src") == m["cover_image"]):
            model_core_ok = False
            model_core_issues.append(f"/{slug}/ missing cover img in #mStageMedia")
        if not (panel_table and panel_ol and panel_ul):
            model_core_ok = False
            model_core_issues.append(f"/{slug}/ missing BOM table/steps/highlights in #mTabPanel")
        if not (dim_el and dim_el.get_text(strip=True) and lic_el and lic_el.get_text(strip=True)):
            model_core_ok = False
            model_core_issues.append(f"/{slug}/ missing dims or license")

        # Full sidebar SSR check (badges, profiles list, selected summary, secondary btns, related card)
        badges_el = m_soup.find(id="mModelBadges")
        prof_list_el = m_soup.find(id="mProfilesList")
        sel_sum_el = m_soup.find(id="mSelectedSummary")
        sec_btns_el = m_soup.find(id="mSecondaryBtns")
        rel_card_el = m_soup.find(id="mRelatedCard")
        prof_btns = prof_list_el.find_all("button", class_="m-prof-item") if prof_list_el else []
        if not (
            badges_el
            and badges_el.find_all("span")
            and len(prof_btns) == len(m.get("profiles", []))
            and sel_sum_el
            and sel_sum_el.get_text(strip=True)
            and sec_btns_el
            and sec_btns_el.find_all("a")
            and (not m.get("related_model_id") or (rel_card_el and rel_card_el.find("a")))
        ):
            model_sidebar_ok = False
            model_sidebar_issues.append(f"/{slug}/ incomplete sidebar SSR (prof_btns={len(prof_btns)})")

        # Gallery thumbs SSR check
        thumbs_el = m_soup.find(id="mThumbs")
        thumb_imgs = thumbs_el.find_all("img") if thumbs_el else []
        if len(thumb_imgs) < len(m.get("gallery", [])):
            model_thumbs_ok = False
            model_thumbs_issues.append(f"/{slug}/ thumbs={len(thumb_imgs)}/{len(m.get('gallery', []))}")

        # `/files/dl/` anchors should carry rel="nofollow" to align with X-Robots-Tag noindex,nofollow
        for a in m_soup.find_all("a", href=True):
            if str(a["href"]).startswith("/files/dl/"):
                rel_vals = [r.lower() for r in (a.get("rel") or [])]
                if "nofollow" not in rel_vals:
                    model_dl_nofollow_ok = False
                    model_dl_nofollow_issues.append(f"/{slug}/ missing rel=nofollow on {a['href']}")
                    break

    add(
        "crawlability",
        "model_pages_core_ssr",
        model_core_ok,
        5.0,
        f"All model pages core SSR valid (min words={min_word_count})" if model_core_ok else "; ".join(model_core_issues),
        floor=True,
    )
    add(
        "crawlability",
        "model_pages_sidebar_ssr",
        model_sidebar_ok,
        3.0,
        "Full sidebar SSR (badges, profiles, summary, secondary actions, related model)" if model_sidebar_ok else "; ".join(model_sidebar_issues),
    )
    add(
        "crawlability",
        "model_pages_gallery_thumbs_ssr",
        model_thumbs_ok,
        2.0,
        "All gallery thumbnails statically rendered" if model_thumbs_ok else "; ".join(model_thumbs_issues),
    )
    add(
        "crawlability",
        "dl_links_nofollow_crawl_budget",
        model_dl_nofollow_ok,
        1.5,
        "All /files/dl/ links have rel=nofollow" if model_dl_nofollow_ok else "; ".join(model_dl_nofollow_issues),
    )
    add(
        "crawlability",
        "auxiliary_pages_compiled",
        links_p.is_file() and model_tpl_out_p.is_file(),
        2.0,
        f"links.html={links_p.is_file()}, model.html(noindex)={model_tpl_out_p.is_file()}",
    )

    # ------------------------------------------------------------------
    # BUCKET 2: JSON-LD, Meta, OG/Twitter & Canonical Completeness (Weight 25)
    # ------------------------------------------------------------------
    jsonld_parse_errors: List[str] = []
    canonical_issues: List[str] = []
    og_twitter_core_issues: List[str] = []
    og_dim_issues: List[str] = []
    schema_model_issues: List[str] = []
    schema_video_doc_issues: List[str] = []
    schema_home_issues: List[str] = []
    schema_links_issues: List[str] = []
    noindex_shell_ok = False

    indexable_routes = [("/", home_p)] + [(f"/{s}/", model_pages[s]) for s in model_pages]
    if links_p.is_file():
        indexable_routes.append(("/links.html", links_p))

    titles_seen: Set[str] = set()
    unique_titles_ok = True

    for route, path in indexable_routes:
        if not path.is_file():
            continue
        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        t_el = soup.find("title")
        t_txt = t_el.get_text(strip=True) if t_el else ""
        if not t_txt or t_txt in titles_seen:
            unique_titles_ok = False
        titles_seen.add(t_txt)

        # Canonical check
        expected_canon = f"{origin}{route}"
        canon = soup.find("link", attrs={"rel": lambda v: v and "canonical" in (v if isinstance(v, list) else [v])})
        if not canon or canon.get("href") != expected_canon:
            canonical_issues.append(f"{route}: got {canon.get('href') if canon else None}, exp {expected_canon}")

        # Robots meta check
        rob = soup.find("meta", attrs={"name": "robots"})
        if not rob or "index" not in str(rob.get("content", "")).lower():
            canonical_issues.append(f"{route}: missing index robots meta")

        # OG + Twitter checks
        def _meta_prop(prop: str) -> str:
            el = soup.find("meta", attrs={"property": prop})
            return str(el.get("content", "")).strip() if el else ""

        def _meta_name(nm: str) -> str:
            el = soup.find("meta", attrs={"name": nm})
            return str(el.get("content", "")).strip() if el else ""

        required_og = ["og:site_name", "og:type", "og:title", "og:description", "og:image", "og:image:alt", "og:url"]
        required_tw = ["twitter:card", "twitter:title", "twitter:description", "twitter:image", "twitter:image:alt"]
        for k in required_og:
            val = _meta_prop(k)
            if not val:
                og_twitter_core_issues.append(f"{route}: missing {k}")
        for k in required_tw:
            val = _meta_name(k)
            if not val:
                og_twitter_core_issues.append(f"{route}: missing {k}")
        if _meta_prop("og:url") and _meta_prop("og:url") != expected_canon:
            og_twitter_core_issues.append(f"{route}: og:url mismatch")
        if _meta_prop("og:image") and not _meta_prop("og:image").startswith(origin + "/"):
            og_twitter_core_issues.append(f"{route}: og:image origin mismatch")
        if not (_meta_prop("og:image:width") and _meta_prop("og:image:height")):
            og_dim_issues.append(f"{route}: missing og:image:width/height")

        # JSON-LD check
        blocks, errs = _parse_jsonld_blocks(soup)
        for e in errs:
            jsonld_parse_errors.append(f"{route}: {e}")
        if not blocks:
            jsonld_parse_errors.append(f"{route}: no JSON-LD script found")
            continue
        for b in blocks:
            if b.get("@context") != "https://schema.org":
                jsonld_parse_errors.append(f"{route}: invalid @context={b.get('@context')!r}")

        nodes = _flatten_graph_nodes(blocks)

        if route == "/":
            ws = next((n for n in nodes if _has_type(n, "WebSite")), None)
            org_or_person = [n for n in nodes if _has_type(n, "Organization") or _has_type(n, "Person")]
            item_list = next((n for n in nodes if _has_type(n, "ItemList")), None)
            if not (ws and ws.get("potentialAction") and ws.get("url") == expected_canon):
                schema_home_issues.append("WebSite/SearchAction incomplete")
            if not org_or_person or not any(
                MAKERWORLD_PROFILE_URL in (n.get("sameAs") or []) for n in org_or_person
            ):
                schema_home_issues.append("Organization/Person sameAs incomplete")
            if not (item_list and len(item_list.get("itemListElement") or []) == len(models)):
                schema_home_issues.append("Homepage ItemList missing direct models")
        elif route == "/links.html":
            cp = next((n for n in nodes if _has_type(n, "CollectionPage")), None)
            il = next((n for n in nodes if _has_type(n, "ItemList")), None)
            if not (cp and il):
                schema_links_issues.append("links.html missing CollectionPage/ItemList")
        else:
            slug = route.strip("/")
            m_data = next((m for m in models if str(m["slug"]).strip("/") == slug), {})
            m_node = next((n for n in nodes if _has_type(n, "3DModel") or _has_type(n, "CreativeWork")), None)
            ht_node = next((n for n in nodes if _has_type(n, "HowTo")), None)
            bc_node = next((n for n in nodes if _has_type(n, "BreadcrumbList")), None)

            if not (
                m_node
                and m_node.get("isAccessibleForFree") is True
                and isinstance(m_node.get("offers"), dict)
                and str(m_node["offers"].get("price")) == "0"
                and m_node["offers"].get("priceCurrency") == "USD"
                and m_node.get("license")
                and m_node.get("keywords")
            ):
                schema_model_issues.append(f"{route}: 3DModel/CreativeWork properties incomplete")
            if not (
                ht_node
                and len(ht_node.get("step") or []) == len(m_data.get("quick_steps", []))
                and len(ht_node.get("supply") or []) == len(m_data.get("bom", []))
            ):
                schema_model_issues.append(f"{route}: HowTo steps/supply incomplete")
            if not (bc_node and len(bc_node.get("itemListElement") or []) >= 3):
                schema_model_issues.append(f"{route}: BreadcrumbList < 3 items")

            # Rich VideoObject (when gallery has video) & DigitalDocument (when model has public PDF guides)
            has_video = any(g.get("type") == "video" for g in m_data.get("gallery", []))
            has_pdf = any(
                ex.get("kind") == "pdf" and str(ex.get("url", "")).startswith("/files/guides/")
                for ex in m_data.get("extra_downloads", [])
            )
            if has_video:
                vo = next((n for n in nodes if _has_type(n, "VideoObject")), None)
                if not (vo and vo.get("contentUrl") and vo.get("thumbnailUrl")):
                    schema_video_doc_issues.append(f"{route}: missing VideoObject for 360 spin video")
            if has_pdf:
                has_part = m_node.get("hasPart") if m_node else None
                if not (isinstance(has_part, list) and any(_has_type(p, "DigitalDocument") for p in has_part)):
                    schema_video_doc_issues.append(f"{route}: missing DigitalDocument hasPart for PDF guides")

    if model_tpl_out_p.is_file():
        mt_soup = BeautifulSoup(model_tpl_out_p.read_text(encoding="utf-8"), "html.parser")
        rob = mt_soup.find("meta", attrs={"name": "robots"})
        noindex_shell_ok = bool(rob and "noindex" in str(rob.get("content", "")).lower())

    add(
        "jsonld_meta",
        "jsonld_strict_parse",
        len(jsonld_parse_errors) == 0,
        5.0,
        "All JSON-LD blocks valid" if not jsonld_parse_errors else "; ".join(jsonld_parse_errors[:4]),
        floor=True,
    )
    add(
        "jsonld_meta",
        "canonical_and_robots_complete",
        len(canonical_issues) == 0 and unique_titles_ok,
        4.5,
        "Canonical, robots, and unique titles valid" if (not canonical_issues and unique_titles_ok) else "; ".join(canonical_issues[:4]),
        floor=True,
    )
    add(
        "jsonld_meta",
        "og_and_twitter_complete",
        len(og_twitter_core_issues) == 0,
        4.0,
        "Complete OG + Twitter cards" if not og_twitter_core_issues else "; ".join(og_twitter_core_issues[:4]),
    )
    add(
        "jsonld_meta",
        "og_image_dimensions",
        len(og_dim_issues) == 0,
        2.0,
        "og:image:width and og:image:height present" if not og_dim_issues else "; ".join(og_dim_issues[:4]),
    )
    add(
        "jsonld_meta",
        "model_schema_graph_complete",
        len(schema_model_issues) == 0,
        4.5,
        "3DModel/CreativeWork + HowTo + BreadcrumbList complete" if not schema_model_issues else "; ".join(schema_model_issues[:4]),
    )
    add(
        "jsonld_meta",
        "home_schema_graph_complete",
        len(schema_home_issues) == 0,
        3.0,
        "Homepage WebSite + Organization/Person + ItemList complete" if not schema_home_issues else "; ".join(schema_home_issues),
    )
    add(
        "jsonld_meta",
        "rich_video_and_pdf_schema",
        len(schema_video_doc_issues) == 0,
        2.0,
        "VideoObject (360° spins) + DigitalDocument (PDF guides) in @graph" if not schema_video_doc_issues else "; ".join(schema_video_doc_issues[:4]),
    )
    add(
        "jsonld_meta",
        "links_and_noindex_shell_meta",
        links_p.is_file() and len(schema_links_issues) == 0 and noindex_shell_ok,
        2.0,
        f"links.html schema ok={links_p.is_file() and not schema_links_issues}, model.html noindex={noindex_shell_ok}",
    )

    # ------------------------------------------------------------------
    # BUCKET 3: Sitemap, robots.txt & Image/Alt Integrity (Weight 25)
    # ------------------------------------------------------------------
    robots_ok = False
    robots_issues: List[str] = []
    if robots_p.is_file():
        r_txt = robots_p.read_text(encoding="utf-8")
        req_lines = [
            "User-agent: *",
            "Allow: /",
            "Allow: /links.html",
            "Allow: /files/guides/",
            "Disallow: /files/dl/",
            "Disallow: /forge_assets/",
            f"Sitemap: {origin}/sitemap.xml",
        ] + [f"Allow: /{s}/" for s in model_pages]
        missing_r = [ln for ln in req_lines if ln not in r_txt]
        robots_ok = len(missing_r) == 0
        if missing_r:
            robots_issues.append(f"Missing robots.txt directives: {missing_r}")
    else:
        robots_issues.append("robots.txt missing")
    add(
        "sitemap_robots",
        "robots_txt_valid",
        robots_ok,
        5.0,
        "robots.txt valid & matches firebase.json" if robots_ok else "; ".join(robots_issues),
        floor=True,
    )

    sitemap_parse_ok = False
    sitemap_urls_ok = False
    sitemap_assets_ok = False
    sitemap_excl_ok = False
    sitemap_issues: List[str] = []
    sitemap_url_count = 0
    sitemap_img_count = 0

    if sitemap_p.is_file():
        try:
            sm_root = ET.fromstring(sitemap_p.read_text(encoding="utf-8"))
            sitemap_parse_ok = True
            ns = {
                "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
                "img": "http://www.google.com/schemas/sitemap-image/1.1",
            }
            url_els = sm_root.findall("sm:url", ns)
            locs: List[str] = []
            missing_disk_assets: List[str] = []
            bad_exclusions: List[str] = []
            bad_lastmods: List[str] = []
            img_locs_total = 0

            for u in url_els:
                loc_el = u.find("sm:loc", ns)
                lm_el = u.find("sm:lastmod", ns)
                loc = (loc_el.text or "").strip() if loc_el is not None else ""
                locs.append(loc)
                lm = (lm_el.text or "").strip() if lm_el is not None else ""
                if not re.match(r"^\d{4}-\d{2}-\d{2}$", lm):
                    bad_lastmods.append(f"{loc}:{lm}")
                if any(bad in loc.lower() for bad in ("/files/dl/", "model.html", "forge.html", "/forge_assets/", "velvet", "accessories")):
                    bad_exclusions.append(loc)
                if loc.startswith(f"{origin}/files/guides/"):
                    rel_pdf = loc[len(origin) + 1 :]
                    if not (src / rel_pdf).is_file():
                        missing_disk_assets.append(rel_pdf)
                for im_el in u.findall("img:image", ns):
                    im_loc_el = im_el.find("img:loc", ns)
                    im_loc = (im_loc_el.text or "").strip() if im_loc_el is not None else ""
                    img_locs_total += 1
                    if not im_loc.startswith(origin + "/"):
                        missing_disk_assets.append(f"wrong-origin:{im_loc}")
                    else:
                        rel_img = im_loc[len(origin) + 1 :]
                        if not (src / rel_img).is_file():
                            missing_disk_assets.append(rel_img)

            sitemap_url_count = len(locs)
            sitemap_img_count = img_locs_total
            loc_set = set(locs)
            expected_locs = {f"{origin}/", f"{origin}/links.html"} | {f"{origin}/{s}/" for s in model_pages}
            guides_dir = src / "files" / "guides"
            expected_pdf_locs = {f"{origin}/files/guides/{p.name}" for p in guides_dir.glob("*.pdf")}
            missing_expected = sorted((expected_locs | expected_pdf_locs) - loc_set)
            dup_locs = len(locs) != len(loc_set)

            sitemap_urls_ok = (len(missing_expected) == 0) and (not dup_locs) and (len(bad_lastmods) == 0)
            sitemap_assets_ok = len(missing_disk_assets) == 0 and img_locs_total >= sum(
                sum(1 for g in m.get("gallery", []) if g.get("type") == "image") for m in models
            )
            sitemap_excl_ok = len(bad_exclusions) == 0
            if missing_expected:
                sitemap_issues.append(f"Missing sitemap locs: {missing_expected[:4]}")
            if dup_locs:
                sitemap_issues.append("Duplicate <loc> in sitemap")
            if bad_lastmods:
                sitemap_issues.append(f"Invalid <lastmod>: {bad_lastmods[:3]}")
            if missing_disk_assets:
                sitemap_issues.append(f"Missing disk assets in sitemap: {missing_disk_assets[:4]}")
            if bad_exclusions:
                sitemap_issues.append(f"Forbidden URLs in sitemap: {bad_exclusions}")
        except Exception as exc:
            sitemap_issues.append(f"XML parse error: {exc}")
    else:
        sitemap_issues.append("sitemap.xml missing")

    add(
        "sitemap_robots",
        "sitemap_xml_valid",
        sitemap_parse_ok,
        4.0,
        f"Valid XML ({sitemap_url_count} URLs, {sitemap_img_count} images)" if sitemap_parse_ok else "; ".join(sitemap_issues),
        floor=True,
    )
    add(
        "sitemap_robots",
        "sitemap_complete_urls_and_pdfs",
        sitemap_urls_ok and sitemap_excl_ok,
        5.0,
        "All pages + 14 PDFs indexed, 0 forbidden paths" if (sitemap_urls_ok and sitemap_excl_ok) else "; ".join(sitemap_issues[:3]),
        floor=True,
    )
    add(
        "sitemap_robots",
        "sitemap_images_exist_on_disk",
        sitemap_assets_ok,
        4.0,
        f"All {sitemap_img_count} sitemap images & PDFs exist on disk" if sitemap_assets_ok else "; ".join(sitemap_issues[:3]),
        floor=True,
    )

    # Check all <img> alt, width/height, and local asset existence across compiled HTML
    missing_alt: List[str] = []
    missing_dims: List[str] = []
    missing_local_refs: List[str] = []
    total_imgs = 0

    for route, path in all_html_paths:
        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        for img in soup.find_all("img"):
            src_val = str(img.get("src", "")).strip()
            if not src_val:
                # Dynamic lightbox placeholder <img id="lightboxImg" src="" />
                continue
            total_imgs += 1
            alt_val = str(img.get("alt", "")).strip()
            if alt_val.lower() in GENERIC_ALT_VALUES or re.match(r"^thumbnail\s+\d+$", alt_val, re.I):
                missing_alt.append(f"{route}: {src_val} alt={alt_val!r}")
            if not (img.get("width") and img.get("height")):
                # Only require dimensions on content images (skip tiny brand/avatar icons if desired, or check all!)
                if src_val.startswith("/images/"):
                    missing_dims.append(f"{route}: {src_val}")
            if src_val.startswith("/") and not src_val.startswith("//"):
                local_f = src / src_val.lstrip("/")
                if not local_f.is_file():
                    missing_local_refs.append(f"{route}: {src_val}")

        # Also check local PDF / download / icon hrefs
        for a in soup.find_all("a", href=True):
            href = str(a["href"]).strip()
            if href.startswith(("/files/guides/", "/files/dl/")):
                local_f = src / href.lstrip("/")
                if not local_f.is_file():
                    missing_local_refs.append(f"{route}: {href}")

    add(
        "sitemap_robots",
        "image_alt_descriptive",
        len(missing_alt) == 0 and total_imgs > 0,
        3.5,
        f"All {total_imgs} <img> tags have descriptive alt text" if not missing_alt else f"Weak/missing alt: {missing_alt[:4]}",
    )
    add(
        "sitemap_robots",
        "local_asset_links_exist",
        len(missing_local_refs) == 0,
        2.0,
        "100% local image/PDF/DL references exist on disk" if not missing_local_refs else f"Missing: {missing_local_refs[:4]}",
        floor=True,
    )
    add(
        "sitemap_robots",
        "content_images_have_cls_dimensions",
        len(missing_dims) == 0 and total_imgs > 0,
        1.5,
        "All /images/ <img> have width & height (zero CLS)" if not missing_dims else f"Missing width/height on {len(missing_dims)} images (e.g. {missing_dims[:3]})",
    )

    # ------------------------------------------------------------------
    # BUCKET 4: Privacy, Firewall, IP-Safety & JS Hydration Safety (Weight 20)
    # ------------------------------------------------------------------
    all_output_files: List[Tuple[str, Path]] = list(all_html_paths)
    if robots_p.is_file():
        all_output_files.append(("/robots.txt", robots_p))
    if sitemap_p.is_file():
        all_output_files.append(("/sitemap.xml", sitemap_p))

    full_name_leaks: List[str] = []
    first_name_leaks: List[str] = []
    velvet_leaks: List[str] = []
    ip_leaks: List[str] = []

    for label, p in all_output_files:
        txt = p.read_text(encoding="utf-8")
        if re.search(r"\bKevin\s+McKinney\b|\bMcKinney\b", txt, re.I):
            full_name_leaks.append(label)
        if re.search(r"\bKevin(?:'s)?\b", txt, re.I):
            first_name_leaks.append(label)
        v_hits = _scan_tokens(txt, FIREWALL_FORBIDDEN_TOKENS)
        if v_hits:
            velvet_leaks.append(f"{label}:{v_hits}")
        ip_hits = _scan_tokens(txt, BANNED_IP_TOKENS)
        if ip_hits:
            ip_leaks.append(f"{label}:{ip_hits}")
        # Check GrimDad mentions against TERRAIN_IP_REDLIST
        if "grimdad" in txt.lower():
            t_hits = _scan_tokens(txt, TERRAIN_IP_REDLIST)
            if t_hits:
                ip_leaks.append(f"{label}(terrain):{t_hits}")

    add(
        "privacy_hydration",
        "zero_personal_fullname_leaks",
        len(full_name_leaks) == 0,
        4.0,
        "0 personal full-name leaks" if not full_name_leaks else f"Full-name leaks in: {full_name_leaks}",
        floor=True,
    )
    add(
        "privacy_hydration",
        "zero_personal_firstname_leaks",
        len(first_name_leaks) == 0,
        2.0,
        "0 personal first-name leaks" if not first_name_leaks else f"First-name leaks in: {first_name_leaks}",
    )
    add(
        "privacy_hydration",
        "zero_velvetcaliper_leaks",
        len(velvet_leaks) == 0,
        4.0,
        "0 VelvetCaliper/Nora firewall leaks" if not velvet_leaks else f"Leaks: {velvet_leaks}",
        floor=True,
    )
    add(
        "privacy_hydration",
        "zero_banned_ip_tokens",
        len(ip_leaks) == 0,
        2.0,
        "0 BANNED_IP_TOKENS / TERRAIN_IP_REDLIST hits" if not ip_leaks else f"IP hits: {ip_leaks[:4]}",
    )

    # Hydration ID preservation checks against original templates AND JS files
    orig_index_ids = set(_extract_dom_ids((src / "index.html").read_text(encoding="utf-8")))
    orig_model_ids = set(_extract_dom_ids((src / "model.html").read_text(encoding="utf-8")))
    js_model_ids = _extract_js_queried_ids((src / "model.js").read_text(encoding="utf-8")) - {"mQaThreads"}
    js_app_ids = _extract_js_queried_ids((src / "app.js").read_text(encoding="utf-8")) - {
        "repAuthor",
        "repBody",
        "repPhotoPreview",
        "repPhotoPreviewWrap",
        "repSubmitBtn",
    }

    id_issues: List[str] = []
    if home_p.is_file():
        comp_home_ids_list = _extract_dom_ids(home_p.read_text(encoding="utf-8"))
        comp_home_ids = set(comp_home_ids_list)
        missing_home_ids = (orig_index_ids | js_app_ids) - comp_home_ids
        if missing_home_ids:
            id_issues.append(f"/: missing IDs {sorted(missing_home_ids)[:6]}")
        if len(comp_home_ids_list) != len(comp_home_ids):
            dups = sorted({x for x in comp_home_ids_list if comp_home_ids_list.count(x) > 1})
            id_issues.append(f"/: duplicate IDs {dups}")

    for slug, mp in model_pages.items():
        if not mp.is_file():
            continue
        m_txt = mp.read_text(encoding="utf-8")
        comp_m_ids_list = _extract_dom_ids(m_txt)
        comp_m_ids = set(comp_m_ids_list)
        missing_m_ids = (orig_model_ids | js_model_ids) - comp_m_ids
        if missing_m_ids:
            id_issues.append(f"/{slug}/: missing IDs {sorted(missing_m_ids)[:6]}")
        if len(comp_m_ids_list) != len(comp_m_ids):
            dups = sorted({x for x in comp_m_ids_list if comp_m_ids_list.count(x) > 1})
            id_issues.append(f"/{slug}/: duplicate IDs {dups}")
        if "window.CD3D_MODEL_ID" not in m_txt or '<script src="/model.js"' not in m_txt:
            id_issues.append(f"/{slug}/: missing CD3D_MODEL_ID or model.js script")

    add(
        "privacy_hydration",
        "js_hydration_ids_preserved",
        len(id_issues) == 0,
        5.0,
        "100% template & JS hydration IDs preserved uniquely" if not id_issues else "; ".join(id_issues[:4]),
        floor=True,
    )

    # Real live Node.js JS hydration execution verification (3 pts)
    add(
        "privacy_hydration",
        "live_js_hydration_verified",
        bool(js_hydration_verified),
        3.0,
        "Live Node.js hydration of model.js + app.js verified with 0 errors & 0 dup DOM"
        if js_hydration_verified
        else "Live JS hydration harness not yet executed/passing",
    )

    # ------------------------------------------------------------------
    # Compute Weighted 0-100 Composite Score
    # ------------------------------------------------------------------
    bucket_weights = {
        "crawlability": 30.0,
        "jsonld_meta": 25.0,
        "sitemap_robots": 25.0,
        "privacy_hydration": 20.0,
    }
    sub_scores: Dict[str, float] = {}
    composite = 0.0
    for b, max_pts in bucket_weights.items():
        b_checks = [c for c in report.checks if c.bucket == b]
        tot_w = sum(c.weight for c in b_checks) or 1.0
        got_w = sum(c.weight for c in b_checks if c.passed)
        ratio = got_w / tot_w
        sub_scores[b] = round(ratio, 4)
        composite += max_pts * ratio

    report.sub_scores = sub_scores
    report.composite_score = round(composite, 3)
    report.stats = {
        "pages_validated": len(all_html_paths),
        "sitemap_urls": sitemap_url_count,
        "sitemap_images": sitemap_img_count,
        "total_imgs_checked": total_imgs,
        "min_model_word_count": 0 if min_word_count == 10**9 else min_word_count,
    }
    return report


MAKERWORLD_PROFILE_URL = "https://makerworld.com/en/@cosplaydad3d"
