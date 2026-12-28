#!/usr/bin/env python3
"""
Automated Test Suite for `@CosplayDad3D` PWA Static SEO Pre-Renderer (`test_pwa_seo_compiler.py`)
=================================================================================================
Compiles the real read-only `pwa_public/` inputs into the staging preview directory
(`_local_blitz_staging/seo_sprint_02_pwa_ssr/preview_pwa`) and runs exhaustive
checks on static HTML crawlability, JSON-LD validity, sitemap/robots integrity,
privacy/VelvetCaliper/IP guardrails, multi-origin portability, idempotency,
synthetic future-model scaling, and live Node.js client-side JS hydration.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from bs4 import BeautifulSoup

from labs.active.seo_sprint_02_pwa_ssr.pwa_seo_compiler import (
    DEFAULT_SITE_ORIGIN,
    compile_pwa_seo,
    generate_pretty_model_pages,
    main as compiler_cli_main,
    normalize_origin,
    parse_iso_duration,
    sanitize_public_models_catalog,
)
from labs.active.seo_sprint_02_pwa_ssr.seo_html_validator import validate_compiled_pwa

WS_ROOT = Path(r"c:\P\CosplayDad3D")
PWA_SRC = WS_ROOT / "pwa_public"
SPRINT_CODE = WS_ROOT / "labs" / "active" / "seo_sprint_02_pwa_ssr"
STAGING_PREVIEW = WS_ROOT / "_local_blitz_staging" / "seo_sprint_02_pwa_ssr" / "preview_pwa"


@pytest.fixture(scope="module")
def compiled_preview():
    res = compile_pwa_seo(PWA_SRC, STAGING_PREVIEW, site_origin=DEFAULT_SITE_ORIGIN)
    return res


def test_compile_produces_all_expected_outputs(compiled_preview):
    for rel in ("index.html", "links.html", "model.html", "robots.txt", "sitemap.xml"):
        assert (STAGING_PREVIEW / rel).is_file(), f"Missing {rel}"
    for slug in ("rei", "asuka", "rina", "caitlyn"):
        assert (STAGING_PREVIEW / slug / "index.html").is_file()
    assert compiled_preview.pdf_guides_indexed == 14


def test_zero_loading_placeholders_in_all_rendered_html(compiled_preview):
    for html_p in STAGING_PREVIEW.rglob("*.html"):
        txt = html_p.read_text(encoding="utf-8")
        assert "Loading Model..." not in txt, f"Found Loading Model... in {html_p}"
        assert "Loading 3D models..." not in txt, f"Found Loading 3D models... in {html_p}"
        assert "Loading questions" not in txt, f"Found Loading questions in {html_p}"
        assert "Loading community model requests" not in txt, f"Found Loading requests in {html_p}"
        assert ">Loading...<" not in txt, f"Found >Loading...< in {html_p}"


def test_model_pages_static_content_sidebar_and_jsonld(compiled_preview):
    mc = json.loads((PWA_SRC / "models_catalog.json").read_text(encoding="utf-8"))
    for m in mc["models"]:
        slug = m["slug"].strip("/")
        p = STAGING_PREVIEW / slug / "index.html"
        soup = BeautifulSoup(p.read_text(encoding="utf-8"), "html.parser")

        h1 = soup.find("h1", id="mModelTitle")
        assert h1 is not None and m["title"] in h1.get_text()
        bc = soup.find(id="mBreadcrumbTitle")
        assert bc is not None and m["code"] in bc.get_text()

        # Hero stage cover image with real pixel dimensions + LCP fetchpriority
        stage = soup.find(id="mStageMedia")
        assert stage is not None
        img = stage.find("img")
        assert img is not None and img.get("src") == m["cover_image"]
        assert len(str(img.get("alt", "")).strip()) >= 20
        assert int(img.get("width", 0)) > 0 and int(img.get("height", 0)) > 0

        # Gallery thumbs & sidebar pre-rendering
        thumbs = soup.find(id="mThumbs").find_all("button", class_="m-thumb")
        assert len(thumbs) == len(m["gallery"])
        prof_btns = soup.find(id="mProfilesList").find_all("button", class_="m-prof-item")
        assert len(prof_btns) == len(m["profiles"])
        dl_btn = soup.find(id="mPrimaryDlBtn")
        assert dl_btn is not None and dl_btn.get("href", "").startswith("/files/dl/")
        assert "nofollow" in [r.lower() for r in (dl_btn.get("rel") or [])]

        # Tab panel richness
        panel = soup.find(id="mTabPanel")
        assert panel is not None
        assert panel.find("table") is not None
        assert panel.find("ol") is not None
        assert panel.find("ul") is not None
        assert soup.find(id="mDimensionsSide").get_text(strip=True) == m["dimensions_mm"]
        assert soup.find(id="mLicenseText").get_text(strip=True) == m["license"]

        # Canonical + OG + OG dimensions + Twitter
        canon = soup.find("link", attrs={"rel": "canonical"})
        assert canon is not None and canon.get("href") == f"{DEFAULT_SITE_ORIGIN}/{slug}/"
        og_img = soup.find("meta", attrs={"property": "og:image"})
        assert og_img is not None and og_img.get("content") == f"{DEFAULT_SITE_ORIGIN}{m['cover_image']}"
        assert soup.find("meta", attrs={"property": "og:image:width"}) is not None
        assert soup.find("meta", attrs={"property": "og:image:height"}) is not None

        # Strict JSON-LD parsing + VideoObject + DigitalDocument
        ld_scripts = soup.find_all("script", attrs={"type": "application/ld+json"})
        assert len(ld_scripts) == 1
        data = json.loads(ld_scripts[0].get_text())
        assert data["@context"] == "https://schema.org"
        graph = data["@graph"]
        types_flat = []
        for node in graph:
            t = node.get("@type")
            types_flat.extend(t if isinstance(t, list) else [t])
        assert "3DModel" in types_flat
        assert "HowTo" in types_flat
        assert "BreadcrumbList" in types_flat
        has_vid = any(g.get("type") == "video" for g in m["gallery"])
        if has_vid:
            assert "VideoObject" in types_flat
        model_node = next(n for n in graph if "3DModel" in (n["@type"] if isinstance(n["@type"], list) else [n["@type"]]))
        assert any(p.get("@type") == "DigitalDocument" for p in model_node.get("hasPart", []))


def test_homepage_and_links_static_cards_and_jsonld(compiled_preview):
    soup = BeautifulSoup((STAGING_PREVIEW / "index.html").read_text(encoding="utf-8"), "html.parser")
    grid = soup.find(id="mwDirectGrid")
    assert grid is not None
    articles = grid.find_all("article", class_="mw-card")
    assert len(articles) == 4
    hrefs = {a.get("href") for a in grid.find_all("a", href=True)}
    assert {"/rei/", "/asuka/", "/rina/", "/caitlyn/"}.issubset(hrefs)

    # All 14 public PDF guides visible on default homepage tab
    models_tab = soup.find(id="tabPanel-models")
    vis_pdfs = {
        a.get("href") for a in models_tab.find_all("a", href=True)
        if str(a.get("href", "")).startswith("/files/guides/")
    }
    assert len(vis_pdfs) == 14

    canon = soup.find("link", attrs={"rel": "canonical"})
    assert canon is not None and canon.get("href") == f"{DEFAULT_SITE_ORIGIN}/"

    ld_scripts = soup.find_all("script", attrs={"type": "application/ld+json"})
    assert len(ld_scripts) == 1
    data = json.loads(ld_scripts[0].get_text())
    graph = data["@graph"]
    ws = next(n for n in graph if n.get("@type") == "WebSite")
    assert ws["potentialAction"]["@type"] == "SearchAction"

    # links.html canonical + CollectionPage + home link
    l_soup = BeautifulSoup((STAGING_PREVIEW / "links.html").read_text(encoding="utf-8"), "html.parser")
    l_canon = l_soup.find("link", attrs={"rel": "canonical"})
    assert l_canon is not None and l_canon.get("href") == f"{DEFAULT_SITE_ORIGIN}/links.html"
    assert l_soup.find("a", href="/") is not None
    l_ld = json.loads(l_soup.find("script", attrs={"type": "application/ld+json"}).get_text())
    assert any(n.get("@type") == "CollectionPage" for n in l_ld["@graph"])

    # model.html shell has noindex, follow
    m_soup = BeautifulSoup((STAGING_PREVIEW / "model.html").read_text(encoding="utf-8"), "html.parser")
    rob = m_soup.find("meta", attrs={"name": "robots"})
    assert rob is not None and "noindex" in rob.get("content", "").lower()


def test_robots_and_sitemap_integrity(compiled_preview):
    robots = (STAGING_PREVIEW / "robots.txt").read_text(encoding="utf-8")
    assert "User-agent: *" in robots
    assert "Allow: /files/guides/" in robots
    assert "Disallow: /files/dl/" in robots
    assert "Disallow: /forge_assets/" in robots
    assert f"Sitemap: {DEFAULT_SITE_ORIGIN}/sitemap.xml" in robots

    root = ET.fromstring((STAGING_PREVIEW / "sitemap.xml").read_text(encoding="utf-8"))
    ns = {
        "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
        "img": "http://www.google.com/schemas/sitemap-image/1.1",
    }
    locs = [el.text for el in root.findall("sm:url/sm:loc", ns)]
    assert f"{DEFAULT_SITE_ORIGIN}/" in locs
    assert f"{DEFAULT_SITE_ORIGIN}/links.html" in locs
    for slug in ("rei", "asuka", "rina", "caitlyn"):
        assert f"{DEFAULT_SITE_ORIGIN}/{slug}/" in locs
    pdf_locs = [l for l in locs if "/files/guides/" in l and l.endswith(".pdf")]
    assert len(pdf_locs) == 14
    for pl in pdf_locs:
        rel = pl[len(DEFAULT_SITE_ORIGIN) + 1 :]
        assert (PWA_SRC / rel).is_file(), f"Missing PDF on disk: {rel}"
    for l in locs:
        assert "/files/dl/" not in l
        assert "model.html" not in l
        assert "velvet" not in l.lower()
        assert "accessories" not in l.lower()
    img_locs = [el.text for el in root.findall("sm:url/img:image/img:loc", ns)]
    assert len(img_locs) >= 30
    for im in img_locs:
        rel = im[len(DEFAULT_SITE_ORIGIN) + 1 :]
        assert (PWA_SRC / rel).is_file(), f"Missing sitemap image on disk: {rel}"


def test_live_node_js_hydration_zero_errors_zero_duplicates(compiled_preview):
    harness = SPRINT_CODE / "hydration_smoke.mjs"
    proc = subprocess.run(
        ["node", str(harness), str(PWA_SRC), str(STAGING_PREVIEW)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, f"Node hydration failed:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
    payload = json.loads(proc.stdout.strip())
    assert payload["ok"] is True
    assert payload["home_hydrated"] is True
    assert set(payload["models_hydrated"]) == {"rei", "asuka", "rina", "caitlyn"}


def test_privacy_firewall_ip_safety_and_validator_100pct(compiled_preview):
    report = validate_compiled_pwa(
        PWA_SRC,
        STAGING_PREVIEW,
        DEFAULT_SITE_ORIGIN,
        js_hydration_verified=True,
    )
    assert report.floor_pass, f"Floor gate failures: {report.floor_failures}"
    assert report.composite_score >= 92.0, f"Score {report.composite_score} below target; failed={report.to_dict()['failed_checks']}"
    for p in STAGING_PREVIEW.rglob("*"):
        if p.is_file():
            txt = p.read_text(encoding="utf-8")
            assert "Kevin" not in txt and "kevin" not in txt.lower(), f"Personal name leaked in {p}"
            assert "McKinney" not in txt and "mckinney" not in txt.lower(), f"Surname leaked in {p}"
            assert "velvetcaliper" not in txt.lower(), f"VelvetCaliper leaked in {p}"
            assert "accessories.html" not in txt.lower(), f"accessories.html leaked in {p}"


def test_custom_domain_origin_override_via_env(tmp_path, monkeypatch):
    monkeypatch.setenv("CD3D_SITE_ORIGIN", "https://cosplaydad3d.com/")
    assert normalize_origin() == "https://cosplaydad3d.com"
    compile_pwa_seo(PWA_SRC, tmp_path)
    for p in tmp_path.rglob("*"):
        if p.is_file():
            txt = p.read_text(encoding="utf-8")
            assert "cosplaydad3d.web.app" not in txt, f"Hardcoded web.app leaked in {p}"
    assert "Sitemap: https://cosplaydad3d.com/sitemap.xml" in (tmp_path / "robots.txt").read_text(encoding="utf-8")
    assert "<loc>https://cosplaydad3d.com/rei/</loc>" in (tmp_path / "sitemap.xml").read_text(encoding="utf-8")


def test_idempotent_fresh_and_in_place_recompilation(tmp_path):
    # 1. Two independent compiles match byte-for-byte
    out_a = tmp_path / "run_a"
    out_b = tmp_path / "run_b"
    compile_pwa_seo(PWA_SRC, out_a, site_origin=DEFAULT_SITE_ORIGIN)
    compile_pwa_seo(PWA_SRC, out_b, site_origin=DEFAULT_SITE_ORIGIN)
    files_a = sorted(p.relative_to(out_a) for p in out_a.rglob("*") if p.is_file())
    files_b = sorted(p.relative_to(out_b) for p in out_b.rglob("*") if p.is_file())
    assert files_a == files_b
    for rel in files_a:
        assert (out_a / rel).read_text(encoding="utf-8") == (out_b / rel).read_text(encoding="utf-8")

    # 2. Re-compiling USING ALREADY-COMPILED HTML as input produces identical output (true idempotency!)
    in_place_src = tmp_path / "in_place"
    in_place_src.mkdir()
    for fn in ("models_catalog.json", "catalog.json"):
        shutil.copy2(PWA_SRC / fn, in_place_src / fn)
    (in_place_src / "files" / "guides").mkdir(parents=True)
    for pdf in (PWA_SRC / "files" / "guides").glob("*.pdf"):
        (in_place_src / "files" / "guides" / pdf.name).write_bytes(b"%PDF-1.4\n")
    shutil.copytree(PWA_SRC / "images", in_place_src / "images")
    for rel in ("index.html", "model.html", "links.html"):
        shutil.copy2(out_a / rel, in_place_src / rel)

    out_c = tmp_path / "run_c"
    compile_pwa_seo(in_place_src, out_c, site_origin=DEFAULT_SITE_ORIGIN)
    for rel in (
        "index.html",
        "links.html",
        "model.html",
        "robots.txt",
        "rei/index.html",
        "asuka/index.html",
        "rina/index.html",
        "caitlyn/index.html",
    ):
        assert (out_c / rel).read_text(encoding="utf-8") == (out_a / rel).read_text(encoding="utf-8"), f"Not idempotent on {rel}"


def test_future_synthetic_model_auto_compiles(tmp_path):
    """Adding a 5th future model to models_catalog.json auto-generates its SSR page, robots Allow, sitemap & home card."""
    synth_src = tmp_path / "synth_src"
    synth_src.mkdir()
    for fn in ("index.html", "model.html", "links.html", "catalog.json"):
        shutil.copy2(PWA_SRC / fn, synth_src / fn)
    shutil.copytree(PWA_SRC / "images", synth_src / "images")
    (synth_src / "files" / "guides").mkdir(parents=True)

    mc = json.loads((PWA_SRC / "models_catalog.json").read_text(encoding="utf-8"))
    mc["models"].append(
        {
            "id": "mw599-grimdad-bunker-28mm",
            "code": "MW_599",
            "slug": "bunker-28mm",
            "url": "/bunker-28mm/",
            "title": "Gothic Ruined Bunker 28mm | GrimDad",
            "short_title": "Gothic Ruined Bunker 28mm",
            "subtitle": "Support-free 28-32mm tabletop wargaming bunker & scatter terrain by GrimDad.",
            "franchise": "GrimDad Tabletop",
            "category": "Tabletop Terrain & Miniatures",
            "badges": ["28-32MM SCALE", "ZERO SUPPORTS"],
            "featured_rank": 5,
            "published_date": "2026-12-28",
            "license": "Free for Personal Use",
            "printer_fit": ["A1 Mini", "P2S"],
            "dimensions_mm": "140 × 120 × 95 mm",
            "summary_stats": {"print_time": "3h 15m", "filament_g": "115 g"},
            "cover_image": "/images/showcase_tabletop_plinths.jpg",
            "gallery": [
                {"type": "image", "src": "/images/showcase_tabletop_plinths.jpg", "caption": "28mm ruined bunker front view"}
            ],
            "profiles": [
                {
                    "id": "bunker_std",
                    "name": "Support-Free 0.20mm Profile",
                    "badge": "ZERO SUPPORTS",
                    "recommended": True,
                    "filename": "MW_599_Bunker_28mm.3mf",
                    "download_url": "/files/dl/bunker/MW_599_Bunker_28mm.3mf",
                    "size": "2.1 MB",
                    "plates": 1,
                    "objects": "3 parts",
                    "layer_height": "0.20 mm",
                    "walls": "3 walls",
                    "infill": "15% Gyroid",
                    "supports": "NONE",
                    "print_time": "3h 15m",
                    "filament_g": "115 g",
                    "notes": "Prints flat with zero supports.",
                    "plate_breakdown": ["Plate 1: Bunker roof + walls"],
                }
            ],
            "extra_downloads": [],
            "highlights": ["100% support-free 28-32mm terrain"],
            "bom": [{"item": "Matte Gray PLA", "color": "#64748b", "qty": "115 g", "notes": "Hardware: NONE"}],
            "quick_steps": ["Slice at 0.20mm with zero supports.", "Snap roof onto base."],
            "tags": ["grimdad", "tabletop terrain", "28mm", "3mf"],
        }
    )
    (synth_src / "models_catalog.json").write_text(json.dumps(mc, indent=2), encoding="utf-8")

    out = tmp_path / "synth_out"
    res = compile_pwa_seo(synth_src, out, site_origin="https://cosplaydad3d.com")
    assert "bunker-28mm" in res.model_slugs
    assert (out / "bunker-28mm" / "index.html").is_file()
    assert "Allow: /bunker-28mm/" in (out / "robots.txt").read_text(encoding="utf-8")
    assert "<loc>https://cosplaydad3d.com/bunker-28mm/</loc>" in (out / "sitemap.xml").read_text(encoding="utf-8")
    home_soup = BeautifulSoup((out / "index.html").read_text(encoding="utf-8"), "html.parser")
    assert len(home_soup.find(id="mwDirectGrid").find_all("article", class_="mw-card")) == 5


def test_iso_duration_parser():
    assert parse_iso_duration("2h 42m") == "PT2H42M"
    assert parse_iso_duration("~3h 55m (AMS)") == "PT3H55M"
    assert parse_iso_duration("Approx. 6.5 hrs total") == "PT6H30M"
    assert parse_iso_duration("Approx. 11 hrs total (8 plates)") == "PT11H"
    assert parse_iso_duration("45 min") == "PT45M"
    assert parse_iso_duration("8 Plates") is None


def test_xss_script_breakout_and_velvetcaliper_filtering(tmp_path):
    """Ensure hostile HTML/script tags are escaped in JSON-LD & HTML and VelvetCaliper entries are dropped."""
    synth_src = tmp_path / "sec_src"
    synth_src.mkdir()
    for fn in ("index.html", "model.html", "links.html", "catalog.json"):
        shutil.copy2(PWA_SRC / fn, synth_src / fn)
    (synth_src / "images").mkdir()
    shutil.copy2(PWA_SRC / "images" / "og_share_banner.jpg", synth_src / "images" / "og_share_banner.jpg")
    (synth_src / "files" / "guides").mkdir(parents=True)

    mc = {
        "updated_at": "2026-12-28",
        "creator": {"handle": "@CosplayDad3D", "name": "Kevin McKinney"},
        "models": [
            {
                "id": "safe-xss-test",
                "code": "MW_901",
                "slug": "xss-prop",
                "url": "/xss-prop/",
                "title": 'Test </script><script>alert(1)</script> & "Prop"',
                "short_title": "Test Prop",
                "subtitle": "Safe prop built by Kevin McKinney with </script> test.",
                "category": "Cosplay Props",
                "published_date": "2026-12-28",
                "license": "Free Personal Use",
                "dimensions_mm": "100 × 100 × 50 mm",
                "cover_image": "/images/og_share_banner.jpg",
                "gallery": [{"type": "image", "src": "/images/og_share_banner.jpg", "caption": "Clean <b>caption</b>"}],
                "profiles": [],
                "extra_downloads": [],
                "highlights": ["Checked by Kevin's workshop"],
                "bom": [{"item": "PLA", "qty": "50 g", "notes": "Hardware: NONE"}],
                "quick_steps": ["Print flat."],
                "tags": ["cosplay", "3mf"],
            },
            {
                "id": "blocked-nora-item",
                "code": "VC_101",
                "slug": "velvet-leak",
                "url": "/velvet-leak/",
                "title": "VelvetCaliper Cults3D Secret Pack",
                "short_title": "Velvet Leak",
                "subtitle": "Should never be compiled into CosplayDad3D PWA!",
                "cover_image": "/images/og_share_banner.jpg",
                "gallery": [],
                "profiles": [],
                "extra_downloads": [],
                "highlights": [],
                "bom": [],
                "quick_steps": [],
                "tags": ["velvetcaliper"],
            },
        ],
    }
    (synth_src / "models_catalog.json").write_text(json.dumps(mc), encoding="utf-8")

    # Verify sanitize_public_models_catalog scrubs personal name and drops VelvetCaliper
    sanitized = sanitize_public_models_catalog(mc)
    assert sanitized["creator"]["name"] == "@CosplayDad3D"
    assert len(sanitized["models"]) == 1
    assert "Kevin" not in json.dumps(sanitized)

    out = tmp_path / "sec_out"
    res = compile_pwa_seo(synth_src, out, site_origin=DEFAULT_SITE_ORIGIN)
    assert res.model_slugs == ["xss-prop"]
    assert not (out / "velvet-leak").exists()
    prop_html = (out / "xss-prop" / "index.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in prop_html
    assert "Kevin" not in prop_html
    assert "velvetcaliper" not in prop_html.lower()
    # JSON-LD still parses strictly as valid JSON!
    soup = BeautifulSoup(prop_html, "html.parser")
    ld = json.loads(soup.find("script", attrs={"type": "application/ld+json"}).get_text())
    assert ld["@context"] == "https://schema.org"


def test_firebase_json_header_alignment(compiled_preview):
    """Verify robots.txt and sitemap.xml align 100% with firebase.json X-Robots-Tag / caching rules."""
    fb = json.loads((WS_ROOT / "firebase.json").read_text(encoding="utf-8"))
    headers = fb["hosting"]["headers"]
    dl_rule = next(h for h in headers if h["source"] == "/files/dl/**")
    assert any(
        kv["key"] == "X-Robots-Tag" and "noindex" in kv["value"]
        for kv in dl_rule["headers"]
    )
    guides_rule = next(h for h in headers if h["source"] == "/files/guides/**")
    assert not any(kv["key"] == "X-Robots-Tag" for kv in guides_rule["headers"])

    robots = (STAGING_PREVIEW / "robots.txt").read_text(encoding="utf-8")
    assert "Disallow: /files/dl/" in robots
    assert "Allow: /files/guides/" in robots
    sitemap = (STAGING_PREVIEW / "sitemap.xml").read_text(encoding="utf-8")
    assert "/files/dl/" not in sitemap
    assert "/files/guides/" in sitemap


def test_cli_verify_and_dropin_stage_web_models_adapter(tmp_path):
    """Test CLI `--verify --sanitize-catalog` mode and `generate_pretty_model_pages` drop-in adapter."""
    cli_out = tmp_path / "cli_out"
    rc = compiler_cli_main(
        [
            "--src",
            str(PWA_SRC),
            "--out",
            str(cli_out),
            "--origin",
            "https://cosplaydad3d.com",
            "--sanitize-catalog",
            "--verify",
        ]
    )
    assert rc == 0
    san_json = (cli_out / "models_catalog.json").read_text(encoding="utf-8")
    assert "Kevin" not in san_json and "McKinney" not in san_json

    dropin_out = tmp_path / "dropin_out"
    mc = json.loads((PWA_SRC / "models_catalog.json").read_text(encoding="utf-8"))
    res = generate_pretty_model_pages(mc["models"], PWA_SRC, out_dir=dropin_out, site_origin=DEFAULT_SITE_ORIGIN)
    assert set(res.model_slugs) == {"rei", "asuka", "rina", "caitlyn"}
    assert (dropin_out / "sitemap.xml").is_file()


