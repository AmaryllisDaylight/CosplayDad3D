#!/usr/bin/env python3
"""
Pytest Suite for `seo_sprint_06_seo_telemetry`
==============================================
Covers 76+ referrer/UTM/mobile-app-referrer vectors (with Python <-> Node.js parity),
landing-page SEO conversion funnel arithmetic, Delivery vs Conversion separation,
VelvetCaliper/IP/PII firewall enforcement, official GSC CSV parsing & funnel join,
JS syntax & cookieless/zero-PII runtime checks, and CLI report rendering.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SPRINT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_DIR.parents[2]
if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import benchmark_seo_telemetry as bench
import seo_telemetry as st


# ---------------------------------------------------------------------------
# 1. Referrer, Mobile App & UTM Classifier (Python + Node.js Parity)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("vec", bench.CLASSIFICATION_VECTORS, ids=[v["id"] for v in bench.CLASSIFICATION_VECTORS])
def test_classify_traffic_source_all_vectors_python(vec: dict) -> None:
    got = st.classify_traffic_source(
        referrer_url=vec.get("referrer_url", ""),
        utm_source=vec.get("utm_source", ""),
        utm_medium=vec.get("utm_medium", ""),
        utm_campaign=vec.get("utm_campaign", ""),
        user_agent=vec.get("user_agent", ""),
    )
    assert got == vec["expected"], f"{vec['id']}: expected {vec['expected']}, got {got}"
    assert got in st.CANONICAL_SOURCE_SET


def test_classify_traffic_source_js_parity_all_vectors(tmp_path: Path) -> None:
    vec_file = tmp_path / "vectors.json"
    vec_file.write_text(json.dumps(bench.CLASSIFICATION_VECTORS), encoding="utf-8")
    proc = subprocess.run(
        ["node", str(SPRINT_DIR / "verify_analytics_js.js"), "--vectors", str(vec_file)],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert proc.returncode == 0, f"JS vector mismatches:\n{proc.stdout}\n{proc.stderr}"
    data = json.loads(proc.stdout)
    assert data["failed"] == 0
    assert data["passed"] == len(bench.CLASSIFICATION_VECTORS)


def test_classify_traffic_source_detail_metadata() -> None:
    d = st.classify_traffic_source_detail(
        referrer_url="https://images.google.co.uk/imgres?imgurl=foo",
    )
    assert d.source == "google_images"
    assert d.channel_group == "image_search"
    assert d.is_organic_search is True
    assert d.matched_by == "referrer"
    assert d.referrer_host == "images.google.co.uk"


def test_canonicalize_landing_path_variants() -> None:
    assert st.canonicalize_landing_path("") == "/"
    assert st.canonicalize_landing_path("/index.html") == "/"
    assert st.canonicalize_landing_path("https://cosplaydad3d.web.app/") == "/"
    assert st.canonicalize_landing_path("/rei") == "/rei/"
    assert st.canonicalize_landing_path("/rei/") == "/rei/"
    assert st.canonicalize_landing_path("https://cosplaydad3d.web.app/rei/index.html?utm_source=reddit") == "/rei/"
    assert st.canonicalize_landing_path("/links.html") == "/links.html"
    assert st.canonicalize_landing_path("https://cosplaydad3d.web.app/links.html?ref=ig#top") == "/links.html"


# ---------------------------------------------------------------------------
# 2. Landing-Page SEO Conversion Funnel
# ---------------------------------------------------------------------------


def test_compute_seo_funnel_exact_arithmetic_and_multipage_attribution() -> None:
    events, _, _ = bench._make_synthetic_dataset()
    funnel = st.compute_seo_funnel(events)

    ov = funnel["overall"]
    # 7 real visitors (test_bot_1 excluded!)
    assert funnel["raw_event_count"] == 15
    assert ov["unique_visitors"] == 7
    assert ov["pageviews"] == 8
    assert ov["direct_3mf_downloads"] == 3
    assert ov["other_file_downloads"] == 1
    assert ov["total_direct_downloads"] == 4
    assert ov["makerworld_outbound_clicks"] == 2
    assert ov["pdf_guide_opens"] == 1
    assert ov["converting_visitors"] == 5
    assert ov["conversion_rate_pct"] == round(5 / 7 * 100.0, 2)

    # Multi-page session s_100002 landed on /rei/ from google_images then clicked MW on /
    rei = funnel["by_landing_page"]["/rei/"]
    assert rei["unique_visitors"] == 2
    assert rei["direct_3mf_downloads"] == 1
    assert rei["makerworld_outbound_clicks"] == 1
    assert rei["pdf_guide_opens"] == 1
    assert rei["conversion_rate_pct"] == 100.0

    # /asuka/ had delivery (1 view) but 0 conversions — strictly separated!
    asuka = funnel["by_landing_page"]["/asuka/"]
    assert asuka["delivery"]["unique_visitors"] == 1
    assert asuka["delivery"]["pageviews"] == 1
    assert asuka["conversion"]["direct_3mf_downloads"] == 0
    assert asuka["conversion"]["conversion_rate_pct"] == 0.0

    # /caitlyn/ received both .3mf and .zip downloads
    cait = funnel["by_landing_page"]["/caitlyn/"]
    assert cait["direct_3mf_downloads"] == 1
    assert cait["other_file_downloads"] == 1
    assert cait["conversion_rate_pct"] == 100.0


def test_compute_seo_funnel_handles_empty_events() -> None:
    funnel = st.compute_seo_funnel([], include_known_pages=True)
    assert funnel["overall"]["unique_visitors"] == 0
    assert funnel["overall"]["conversion_rate_pct"] == 0.0
    assert "/rei/" in funnel["by_landing_page"]
    assert "/caitlyn/" in funnel["by_landing_page"]


# ---------------------------------------------------------------------------
# 3. Tracked UTM URL Builder & Studio Firewall Guardrails
# ---------------------------------------------------------------------------


def test_build_tracked_url_preserves_query_and_fragment() -> None:
    url = st.build_tracked_url(
        "https://cosplaydad3d.web.app/rei/?model=MW_311A&tab=profiles#download",
        utm_source="Reddit",
        utm_medium="Social",
        utm_campaign="MW311A Eva Launch",
        utm_content="Hero Photo",
    )
    assert "model=MW_311A" in url
    assert "tab=profiles" in url
    assert "utm_source=reddit" in url
    assert "utm_medium=social" in url
    assert "utm_campaign=mw311a_eva_launch" in url
    assert "utm_content=hero_photo" in url
    assert url.endswith("#download")


def test_build_tracked_url_replaces_existing_utm_without_duplication() -> None:
    url = st.build_tracked_url(
        "https://cosplaydad3d.web.app/rina/?model=MW_312&utm_source=old&utm_campaign=stale",
        utm_source="pinterest",
        utm_medium="pin",
        utm_campaign="rina_board_launch",
    )
    assert url.count("utm_source=") == 1
    assert "utm_source=pinterest" in url
    assert "model=MW_312" in url


@pytest.mark.parametrize(
    "bad_url,bad_campaign",
    [
        ("https://cults3d.com/en/users/VelvetCaliper", "test_drop"),
        ("https://cosplaydad3d.web.app/accessories.html", "test_drop"),
        ("https://cosplaydad3d.web.app/rei/", "velvetcaliper_crossover"),
        ("https://cosplaydad3d.web.app/rei/", "vc_101_promo"),
        ("https://cosplaydad3d.web.app/rei/", "warhammer_40k_terrain"),
        ("https://cosplaydad3d.web.app/rei/", "games_workshop_ruins"),
        ("https://cosplaydad3d.web.app/rei/", "arcane_caitlyn_rifle"),
        ("https://cosplaydad3d.web.app/rei/", "kevin_mckinney_launch"),
        ("https://cosplaydad3d.web.app/rei/", "buyer@example.com"),
        ("javascript:alert(1)", "xss"),
    ],
)
def test_build_tracked_url_blocks_firewall_ip_and_pii_violations(bad_url: str, bad_campaign: str) -> None:
    with pytest.raises(ValueError):
        st.build_tracked_url(
            bad_url,
            utm_source="reddit",
            utm_medium="social",
            utm_campaign=bad_campaign,
        )


# ---------------------------------------------------------------------------
# 4. Google Search Console CSV Importer & Funnel Joiner
# ---------------------------------------------------------------------------


def test_import_gsc_csv_bom_commas_pct_and_dedup(tmp_path: Path) -> None:
    _, pages_csv, queries_csv = bench._make_synthetic_dataset()
    p_path = tmp_path / "Pages.csv"
    q_path = tmp_path / "Queries.csv"
    p_path.write_text(pages_csv, encoding="utf-8")
    q_path.write_text(queries_csv, encoding="utf-8")

    pages = st.import_gsc_csv(p_path)
    queries = st.import_gsc_csv(q_path)

    assert pages["kind"] == "pages"
    assert pages["raw_row_count"] == 7
    assert pages["unique_row_count"] == 6  # /rei/ http+utm merged with https /rei/
    rei = next(r for r in pages["rows"] if r["dimension"] == "/rei/")
    assert rei["clicks"] == 135
    assert rei["impressions"] == 1700
    assert rei["ctr_pct"] == round(135 / 1700 * 100.0, 2)
    assert rei["merged_variants"] == 2

    assert queries["kind"] == "queries"
    assert queries["unique_row_count"] == 5
    asuka_q = next(r for r in queries["rows"] if r["dimension"] == "asuka hair clips 3d print")
    assert asuka_q["impressions"] == 1350
    assert asuka_q["ctr_pct"] == 0.89
    assert asuka_q["position"] == 6.4


def test_merge_gsc_with_funnel_highlights_opportunities_and_winners() -> None:
    events, pages_csv, queries_csv = bench._make_synthetic_dataset()
    funnel = st.compute_seo_funnel(events)
    pages = st.import_gsc_csv(pages_csv, kind="pages")
    queries = st.import_gsc_csv(queries_csv, kind="queries")

    merged = st.merge_gsc_with_funnel(funnel, gsc_pages=pages, gsc_queries=queries)
    opp_targets = {o["target"] for o in merged["title_rewrite_opportunities"]}
    win_paths = {w["landing_path"] for w in merged["winning_pages"]}
    untracked = {u["landing_path"] for u in merged["untracked_gsc_pages"]}

    assert "/asuka/" in opp_targets
    assert "asuka hair clips 3d print" in opp_targets
    assert "free 3d print cosplay props" in opp_targets
    assert "/rei/" in win_paths
    assert "/caitlyn/" in win_paths
    assert "/rina/" in win_paths
    assert "/forge.html" in untracked


# ---------------------------------------------------------------------------
# 5. JS Syntax, Zero-PII/Cookieless Runtime, and CLI Report Rendering
# ---------------------------------------------------------------------------


def test_analytics_seo_patch_js_syntax_and_runtime_privacy() -> None:
    chk = subprocess.run(
        ["node", "--check", str(SPRINT_DIR / "analytics_seo_patch.js")],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert chk.returncode == 0, chk.stderr

    rt = subprocess.run(
        ["node", str(SPRINT_DIR / "verify_analytics_js.js"), "--runtime-checks"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert rt.returncode == 0, f"{rt.stdout}\n{rt.stderr}"
    res = json.loads(rt.stdout)
    assert res["ok"] is True
    assert res["checks"]["no_cookie_api"] is True
    assert res["checks"]["no_localstorage_api"] is True
    assert res["checks"]["v1_exact_10_keys"] is True


def test_cli_reports_render_cleanly_and_separate_delivery_from_conversion() -> None:
    events, pages_csv, queries_csv = bench._make_synthetic_dataset()
    funnel = st.compute_seo_funnel(events)
    merged = st.merge_gsc_with_funnel(
        funnel,
        gsc_pages=st.import_gsc_csv(pages_csv, kind="pages"),
        gsc_queries=st.import_gsc_csv(queries_csv, kind="queries"),
    )
    cli_out = st.format_seo_report_cli(funnel, merged)
    md_out = st.format_seo_report_md(funnel, merged)

    assert "[DELIVERY" in cli_out
    assert "[CONVERSION" in cli_out
    assert "Title Rewrite Opportunities" in cli_out
    assert "Proven SEO Winners" in cli_out
    assert "**Delivery**" in md_out
    assert "**Conversion**" in md_out
    assert "kevin mckinney" not in cli_out.lower()
    assert "velvetcaliper" not in md_out.lower()


# ---------------------------------------------------------------------------
# 6. R1 Features: GSC ZIP Export, Model Query Clustering, Daily SEO, Campaign Kit & Adapter
# ---------------------------------------------------------------------------


def test_import_gsc_export_zip_and_directory(tmp_path: Path) -> None:
    import zipfile

    _, pages_csv, queries_csv = bench._make_synthetic_dataset()
    zpath = tmp_path / "gsc_export.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("Pages.csv", pages_csv)
        zf.writestr("Queries.csv", queries_csv)

    res_zip = st.import_gsc_export(zpath)
    assert res_zip["pages"]["totals"]["clicks"] == 356
    assert res_zip["queries"]["totals"]["impressions"] == 5850

    dpath = tmp_path / "gsc_dir"
    dpath.mkdir()
    (dpath / "Pages.csv").write_text(pages_csv, encoding="utf-8")
    (dpath / "Queries.csv").write_text(queries_csv, encoding="utf-8")
    res_dir = st.import_gsc_export(dpath)
    assert res_dir["pages"]["unique_row_count"] == 6
    assert res_dir["queries"]["unique_row_count"] == 5


def test_cluster_queries_to_real_models_catalog() -> None:
    _, _, queries_csv = bench._make_synthetic_dataset()
    queries = st.import_gsc_csv(queries_csv, kind="queries")
    clusters = st.cluster_queries_to_models(queries, REPO_ROOT / "pwa_public" / "models_catalog.json")
    by_slug = {c["slug"]: c for c in clusters["by_model"]}
    assert by_slug["rei"]["impressions"] == 1100
    assert by_slug["asuka"]["impressions"] == 1350
    assert by_slug["caitlyn"]["impressions"] == 820
    assert by_slug["rina"]["impressions"] == 690
    assert any(u["query"] == "free 3d print cosplay props" for u in clusters["unmatched_queries"])


def test_daily_seo_trend_and_utm_content_tracking() -> None:
    events, _, _ = bench._make_synthetic_dataset()
    funnel = st.compute_seo_funnel(events)
    assert len(funnel["daily_seo"]) == 3
    days = [d["day"] for d in funnel["daily_seo"]]
    assert days == ["2026-12-28", "2026-12-27", "2026-12-26"]
    d26 = next(d for d in funnel["daily_seo"] if d["day"] == "2026-12-26")
    assert d26["organic_search_visitors"] == 2
    assert d26["organic_converting_visitors"] == 2
    cait_camp = next(c for c in funnel["by_campaign"] if c["utm_campaign"] == "mw305_caitlyn_launch")
    assert cait_camp["utm_content"] == "exploded_photo"


def test_build_campaign_kit_cosplaydad_and_grimdad() -> None:
    kit_cd = st.build_campaign_kit("/rei/", "MW_311A")
    assert len(kit_cd) >= 8
    assert "utm_campaign=mw_311a_launch" in kit_cd["reddit_bambulab"]
    assert kit_cd["pinterest_pin"].startswith("https://cosplaydad3d.web.app/rei/?")

    kit_gd = st.build_campaign_kit("/links.html", "MW_501", brand="grimdad")
    assert "utm_campaign=grimdad_mw_501_launch" in kit_gd["reddit_3dprinting"]


def test_summarize_seo_analytics_dropin_adapter() -> None:
    events, pages_csv, queries_csv = bench._make_synthetic_dataset()
    combined = st.summarize_seo_analytics(
        events,
        gsc_pages=st.import_gsc_csv(pages_csv, kind="pages"),
        gsc_queries=st.import_gsc_csv(queries_csv, kind="queries"),
        catalog_path=REPO_ROOT / "pwa_public" / "models_catalog.json",
        days=30,
    )
    assert combined["site_summary"]["raw_event_count"] == 15
    assert combined["seo_funnel"]["overall"]["unique_visitors"] == 7
    assert combined["gsc_merge"]["winning_pages"]
    assert combined["query_clusters"]["by_model"]
    full_txt = st.format_combined_analytics_seo_report(combined)
    assert "@CosplayDad3D Site Analytics" in full_txt
    assert "@CosplayDad3D + GrimDad SEO Telemetry Report" in full_txt


# ---------------------------------------------------------------------------
# 7. R2 Drop-In Hardening: Merged analytics.js (v1 & v2), Firestore Rules, IP Sync, Edge CSVs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("extended_schema,expected_mode", [(False, "v1_compat"), (True, "v2_extended")])
def test_merged_analytics_js_e2e_v1_and_v2(tmp_path: Path, extended_schema: bool, expected_mode: str) -> None:
    out_js = tmp_path / f"analytics_merged_{expected_mode}.js"
    st.build_merged_analytics_js(
        REPO_ROOT / "pwa_public" / "analytics.js",
        SPRINT_DIR / "analytics_seo_patch.js",
        out_js,
        extended_schema=extended_schema,
    )
    chk = subprocess.run(["node", "--check", str(out_js)], capture_output=True, text=True, timeout=10)
    assert chk.returncode == 0, chk.stderr

    sim = subprocess.run(
        ["node", str(SPRINT_DIR / "verify_analytics_js.js"), "--merged-test", str(out_js)],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert sim.returncode == 0, f"{sim.stdout}\n{sim.stderr}"
    res = json.loads(sim.stdout)
    assert res["ok"] is True
    assert res["mode"] == expected_mode
    assert res["checks"]["cookie_never_touched"] is True
    assert res["checks"]["s1_no_utm_in_localstorage"] is True
    assert res["checks"]["s3_notrack_blocks_all"] is True
    assert res["checks"]["s4_bot_blocked"] is True


def test_firestore_rules_seo_patch_contains_bounded_optional_fields() -> None:
    patch_p = SPRINT_DIR / "firestore_rules_seo_patch.rules"
    txt = patch_p.read_text(encoding="utf-8")
    for req_tok in (
        "match /cosplaydad_analytics_events/{evtId}",
        "hasAll",
        "hasOnly",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_content",
        "landing_path",
        "search_engine",
        "isOptionalBoundedStr",
    ):
        assert req_tok in txt


def test_ip_redlist_and_firewall_synchronized_with_studio_rules() -> None:
    from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS
    from cosplaydad.publishing.audit_rules_v2 import TERRAIN_IP_REDLIST

    redset = set(st.SEO_IP_REDLIST)
    assert set(BANNED_IP_TOKENS).issubset(redset)
    assert set(TERRAIN_IP_REDLIST).issubset(redset)


def test_import_gsc_csv_utf16_and_dash_values_resilience(tmp_path: Path) -> None:
    csv_text = (
        "Top queries,Clicks,Impressions,CTR,Position\n"
        'grimdad modular ruins 28mm,"1,050","12,400",8.47%,3.2\n'
        'new zero click query,0,250,-,18.4\n'
    )
    p = tmp_path / "Queries_utf16.csv"
    p.write_bytes(csv_text.encode("utf-16"))
    parsed = st.import_gsc_csv(p)
    assert parsed["unique_row_count"] == 2
    assert parsed["totals"]["clicks"] == 1050
    assert parsed["totals"]["impressions"] == 12650
    zero_row = next(r for r in parsed["rows"] if r["dimension"] == "new zero click query")
    assert zero_row["ctr_pct"] == 0.0
    assert zero_row["position"] == 18.4


def test_cli_subprocess_campaign_kit_and_build_url() -> None:
    p1 = subprocess.run(
        [
            sys.executable,
            str(SPRINT_DIR / "seo_telemetry.py"),
            "--build-url",
            "https://cosplaydad3d.web.app/caitlyn/?tab=profiles#specs",
            "--utm-source",
            "pinterest",
            "--utm-medium",
            "pin",
            "--utm-campaign",
            "mw305_caitlyn",
            "--utm-content",
            "cover_v2",
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert p1.returncode == 0
    out_url = p1.stdout.strip()
    assert "tab=profiles" in out_url and out_url.endswith("#specs") and "utm_source=pinterest" in out_url

    p2 = subprocess.run(
        [
            sys.executable,
            str(SPRINT_DIR / "seo_telemetry.py"),
            "--campaign-kit",
            "/rei/",
            "--model-code",
            "MW_311A",
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert p2.returncode == 0
    kit = json.loads(p2.stdout)
    assert "reddit_bambulab" in kit and "pinterest_pin" in kit


# ---------------------------------------------------------------------------
# 8. R3 Hardening: UTM Cross-Contamination Prevention, Target Whole-Token Guard & Cluster Output
# ---------------------------------------------------------------------------


def test_js_fresh_utm_clears_stale_utm_content_and_preserves_whole_tokens() -> None:
    node_code = r"""
const seo = require(process.argv[1]);
const map = new Map();
const sess = {
  getItem: (k) => (map.has(k) ? map.get(k) : null),
  setItem: (k, v) => map.set(k, String(v)),
};
const c1 = seo.captureSessionSeoContext({
  search: "?utm_source=reddit&utm_medium=social&utm_campaign=camp_a&utm_content=exploded_a",
  pathname: "/rei/",
  referrer: "https://out.reddit.com/t3_1",
  sessionStorage: sess,
});
// Second campaign in same tab WITHOUT utm_content must NOT inherit exploded_a!
const c2 = seo.captureSessionSeoContext({
  search: "?utm_source=pinterest&utm_medium=pin&utm_campaign=camp_b",
  pathname: "/asuka/",
  referrer: "https://pin.it/xyz",
  sessionStorage: sess,
});
// Whole-token target boundary guard (>180 chars must drop whole trailing tokens, never slice mid-value)
const longTarget = "model=" + "x".repeat(145);
const v1 = seo.enrichFirestoreFields(
  {
    day: { stringValue: "2026-12-28" },
    ts: { stringValue: "2026-12-28T12:00:00Z" },
    event: { stringValue: "pageview" },
    path: { stringValue: "/asuka" },
    target: { stringValue: longTarget },
    source: { stringValue: "direct" },
    device: { stringValue: "desktop" },
    vid: { stringValue: "v_1234567890" },
    sid: { stringValue: "s_1234567890" },
    is_new: { booleanValue: true },
  },
  c2,
  { extendedSchema: false }
);
console.log(JSON.stringify({ c1, c2, target: v1.target.stringValue }));
"""
    proc = subprocess.run(
        ["node", "-e", node_code, str(SPRINT_DIR / "analytics_seo_patch.js")],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["c1"]["utm_content"] == "exploded_a"
    assert data["c2"]["utm_campaign"] == "camp_b"
    assert data["c2"]["utm_content"] == ""
    assert len(data["target"]) <= 180
    # Whole token check: no truncated partial token like "utm_c=ca"
    for seg in data["target"].split("&"):
        if seg.startswith("utm_c="):
            assert seg == "utm_c=camp_b"


def test_query_clusters_render_in_cli_and_markdown_reports() -> None:
    events, pages_csv, queries_csv = bench._make_synthetic_dataset()
    funnel = st.compute_seo_funnel(events)
    pages = st.import_gsc_csv(pages_csv, kind="pages")
    queries = st.import_gsc_csv(queries_csv, kind="queries")
    merged = st.merge_gsc_with_funnel(funnel, gsc_pages=pages, gsc_queries=queries)
    clusters = st.cluster_queries_to_models(queries, REPO_ROOT / "pwa_public" / "models_catalog.json")

    cli_txt = st.format_seo_report_cli(funnel, merged, query_clusters=clusters)
    md_txt = st.format_seo_report_md(funnel, merged, query_clusters=clusters)
    assert "Model Search Intent Clusters" in cli_txt
    assert "MW_311A" in cli_txt
    assert "## Model Search Intent Clusters" in md_txt
    assert "`MW_305`" in md_txt



