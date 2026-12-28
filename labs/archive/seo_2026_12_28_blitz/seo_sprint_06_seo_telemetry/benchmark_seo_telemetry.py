#!/usr/bin/env python3
"""
Objective Benchmark & Scoring Harness for `seo_sprint_06_seo_telemetry`
=======================================================================
Evaluates `seo_telemetry.py` and `analytics_seo_patch.js` honestly against:
  - 76 realistic + adversarial referrer / mobile-app / UTM test vectors
    (executed in BOTH Python and Node.js for strict cross-runtime parity!)
  - Multi-page session conversion funnel arithmetic & delivery/conversion separation
  - Official Google Search Console `Queries.csv`, `Pages.csv`, and ZIP import + merge
  - Live `firestore.rules` schema validation & merged `analytics.js` end-to-end simulation
  - VelvetCaliper firewall, BANNED_IP_TOKENS + TERRAIN_IP_REDLIST, and zero-PII enforcement
  - 10,000-event runtime performance & pytest suite health

Composite Score Formula:
  S = 35 * referrer_and_utm_classification_accuracy
    + 25 * gsc_csv_and_funnel_attribution_score
    + 25 * site_analytics_and_js_dropin_readiness
    + 15 * test_coverage_and_runtime_score
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

SPRINT_CODE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_CODE_DIR.parents[2]
STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "seo_sprint_06_seo_telemetry"

if str(SPRINT_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_CODE_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import seo_telemetry as st


# ---------------------------------------------------------------------------
# 76 Realistic + Adversarial Referrer / Mobile-App / UTM Classification Vectors
# ---------------------------------------------------------------------------

CLASSIFICATION_VECTORS: List[Dict[str, str]] = [
    # Google Web (desktop, international TLDs, redirector, AMP, Android QuickSearchBox, UTM)
    {"id": "gw_01", "referrer_url": "https://www.google.com/", "expected": "google_web"},
    {"id": "gw_02", "referrer_url": "https://www.google.co.uk/search?q=rei+ayanami+headset+stl", "expected": "google_web"},
    {"id": "gw_03", "referrer_url": "https://www.google.de/search?q=cosplay+3d+druck", "expected": "google_web"},
    {"id": "gw_04", "referrer_url": "https://www.google.ca/", "expected": "google_web"},
    {"id": "gw_05", "referrer_url": "https://www.google.com.au/search?q=caitlyn+rifle+3mf", "expected": "google_web"},
    {"id": "gw_06", "referrer_url": "https://www.google.fr/", "expected": "google_web"},
    {"id": "gw_07", "referrer_url": "https://www.google.co.jp/search?q=evangelion+cosplay", "expected": "google_web"},
    {"id": "gw_08", "referrer_url": "https://www.google.com.br/", "expected": "google_web"},
    {"id": "gw_09", "referrer_url": "https://www.google.com/url?sa=t&source=web&rct=j&url=https://cosplaydad3d.web.app/rei/", "expected": "google_web"},
    {"id": "gw_10", "referrer_url": "https://www.google.com/search?q=cosplay+prop&tbm=vid", "expected": "google_web"},
    {"id": "gw_11", "referrer_url": "android-app://com.google.android.googlequicksearchbox/", "expected": "google_web"},
    {"id": "gw_12", "referrer_url": "android-app://com.google.android.googlequicksearchbox/https/www.google.com", "expected": "google_web"},
    {"id": "gw_13", "referrer_url": "android-app://com.google.android.apps.searchlite/", "expected": "google_web"},
    {"id": "gw_14", "referrer_url": "https://cosplaydad3d-web-app.cdn.ampproject.org/c/s/cosplaydad3d.web.app/rei/", "expected": "google_web"},
    {"id": "gw_15", "referrer_url": "//www.google.es/search?q=grimdad+terrain", "expected": "google_web"},
    {"id": "gw_16", "utm_source": "google", "utm_medium": "organic", "utm_campaign": "seo_test", "expected": "google_web"},

    # Google Images (subdomain, international TLDs, imgres, tbm=isch, udm=2, Lens, UTM)
    {"id": "gi_01", "referrer_url": "https://images.google.com/", "expected": "google_images"},
    {"id": "gi_02", "referrer_url": "https://images.google.co.uk/imgres?imgurl=https://cosplaydad3d.web.app/images/mw311a_rei/01_cover.jpg", "expected": "google_images"},
    {"id": "gi_03", "referrer_url": "https://images.google.de/", "expected": "google_images"},
    {"id": "gi_04", "referrer_url": "https://images.google.com.au/", "expected": "google_images"},
    {"id": "gi_05", "referrer_url": "https://www.google.com/imgres?imgurl=https://cosplaydad3d.web.app/images/mw305_caitlyn/01_cover.jpg", "expected": "google_images"},
    {"id": "gi_06", "referrer_url": "https://www.google.ca/search?q=asuka+headset+3d+print&tbm=isch", "expected": "google_images"},
    {"id": "gi_07", "referrer_url": "https://www.google.com/search?q=rina+chan+board+mask&udm=2", "expected": "google_images"},
    {"id": "gi_08", "referrer_url": "https://lens.google.com/", "expected": "google_images"},
    {"id": "gi_09", "referrer_url": "android-app://com.google.ar.lens/", "expected": "google_images"},
    {"id": "gi_10", "utm_source": "google", "utm_medium": "images", "expected": "google_images"},
    {"id": "gi_11", "utm_source": "google_images", "expected": "google_images"},
    {"id": "gi_12", "referrer_url": "HTTPS://IMAGES.GOOGLE.CA./imghp", "expected": "google_images"},

    # Bing
    {"id": "bg_01", "referrer_url": "https://www.bing.com/search?q=3d+printed+cosplay+props", "expected": "bing"},
    {"id": "bg_02", "referrer_url": "https://cn.bing.com/search?q=rei+headset", "expected": "bing"},
    {"id": "bg_03", "referrer_url": "https://m.bing.com/", "expected": "bing"},
    {"id": "bg_04", "referrer_url": "android-app://com.microsoft.bing/", "expected": "bing"},

    # DuckDuckGo
    {"id": "ddg_01", "referrer_url": "https://duckduckgo.com/", "expected": "duckduckgo"},
    {"id": "ddg_02", "referrer_url": "https://html.duckduckgo.com/html/", "expected": "duckduckgo"},
    {"id": "ddg_03", "referrer_url": "android-app://com.duckduckgo.mobile.android/", "expected": "duckduckgo"},
    {"id": "ddg_04", "utm_source": "ddg", "expected": "duckduckgo"},

    # Yahoo
    {"id": "yh_01", "referrer_url": "https://search.yahoo.com/search?p=cosplay+mask+stl", "expected": "yahoo"},
    {"id": "yh_02", "referrer_url": "https://uk.search.yahoo.com/", "expected": "yahoo"},
    {"id": "yh_03", "referrer_url": "https://r.search.yahoo.com/_ylt=Awr...", "expected": "yahoo"},
    {"id": "yh_04", "referrer_url": "https://search.yahoo.co.jp/search?p=rei", "expected": "yahoo"},
    {"id": "yh_05", "referrer_url": "android-app://com.yahoo.mobile.client.android.search/", "expected": "yahoo"},

    # Pinterest (main, international TLDs, shortener, Android app, UTM)
    {"id": "pin_01", "referrer_url": "https://www.pinterest.com/pin/123456/", "expected": "pinterest"},
    {"id": "pin_02", "referrer_url": "https://www.pinterest.co.uk/", "expected": "pinterest"},
    {"id": "pin_03", "referrer_url": "https://de.pinterest.com/", "expected": "pinterest"},
    {"id": "pin_04", "referrer_url": "https://pin.it/4xYzAbC", "expected": "pinterest"},
    {"id": "pin_05", "referrer_url": "android-app://com.pinterest/", "expected": "pinterest"},
    {"id": "pin_06", "utm_source": "pinterest", "utm_medium": "pin", "utm_campaign": "eva_headsets", "expected": "pinterest"},

    # Reddit (desktop, out/old/sh/amp, shortener, Android app, UTM, in-app UA)
    {"id": "rd_01", "referrer_url": "https://www.reddit.com/r/cosplayprops/", "expected": "reddit"},
    {"id": "rd_02", "referrer_url": "https://out.reddit.com/t3_1abc2de", "expected": "reddit"},
    {"id": "rd_03", "referrer_url": "https://old.reddit.com/r/BambuLab/", "expected": "reddit"},
    {"id": "rd_04", "referrer_url": "https://redd.it/1abc2de", "expected": "reddit"},
    {"id": "rd_05", "referrer_url": "android-app://com.reddit.frontpage/", "expected": "reddit"},
    {"id": "rd_06", "utm_source": "reddit_bambulab", "utm_medium": "social", "utm_campaign": "mw312", "expected": "reddit"},
    {"id": "rd_07", "referrer_url": "", "user_agent": "Mozilla/5.0 Reddit/2026.40.0", "expected": "reddit"},

    # MakerWorld & Bambu ecosystem
    {"id": "mw_01", "referrer_url": "https://makerworld.com/en/@cosplaydad3d", "expected": "makerworld"},
    {"id": "mw_02", "referrer_url": "https://makerworld.com.cn/zh/models/123", "expected": "makerworld"},
    {"id": "mw_03", "referrer_url": "https://forum.bambulab.com/t/cosplay-bracers/99", "expected": "makerworld"},
    {"id": "mw_04", "referrer_url": "android-app://bbl.intl.bambulab.com/", "expected": "makerworld"},
    {"id": "mw_05", "utm_source": "mw", "utm_medium": "profile_bio", "expected": "makerworld"},

    # 3D STL Aggregators (Yeggi, STLFinder, Thangs)
    {"id": "agg_01", "referrer_url": "https://www.yeggi.com/q/rei+ayanami+headset/", "expected": "yeggi_aggregator"},
    {"id": "agg_02", "referrer_url": "https://m.yeggi.com/q/caitlyn+rifle/", "expected": "yeggi_aggregator"},
    {"id": "agg_03", "referrer_url": "https://www.stlfinder.com/3dmodels/rina-chan-board/", "expected": "stlfinder_aggregator"},
    {"id": "agg_04", "referrer_url": "https://thangs.com/search/cosplay%20bracer", "expected": "thangs_aggregator"},
    {"id": "agg_05", "referrer_url": "https://social.thangs.com/m/12345", "expected": "thangs_aggregator"},

    # YouTube, Instagram, Facebook, TikTok
    {"id": "yt_01", "referrer_url": "https://m.youtube.com/watch?v=abc123", "expected": "youtube"},
    {"id": "yt_02", "referrer_url": "https://youtu.be/abc123", "expected": "youtube"},
    {"id": "yt_03", "referrer_url": "android-app://com.google.android.youtube/", "expected": "youtube"},
    {"id": "ig_01", "referrer_url": "https://l.instagram.com/?u=https%3A%2F%2Fcosplaydad3d.web.app", "expected": "instagram"},
    {"id": "ig_02", "referrer_url": "android-app://com.instagram.android/", "expected": "instagram"},
    {"id": "ig_03", "referrer_url": "", "user_agent": "Mozilla/5.0 Instagram 310.0.0", "expected": "instagram"},
    {"id": "fb_01", "referrer_url": "https://l.facebook.com/l.php?u=https%3A%2F%2Fcosplaydad3d.web.app", "expected": "facebook"},
    {"id": "fb_02", "referrer_url": "https://m.facebook.com/", "expected": "facebook"},
    {"id": "fb_03", "referrer_url": "android-app://com.facebook.katana/", "expected": "facebook"},
    {"id": "tt_01", "referrer_url": "https://m.tiktok.com/v/7123456789", "expected": "tiktok"},
    {"id": "tt_02", "referrer_url": "android-app://com.zhiliaoapp.musically/", "expected": "tiktok"},

    # Direct & Self-referral
    {"id": "dir_01", "referrer_url": "", "expected": "direct"},
    {"id": "dir_02", "referrer_url": "https://cosplaydad3d.web.app/rei/", "expected": "direct"},

    # Other referral + Domain-Spoofing Adversarial Checks (MUST NOT false-match!)
    {"id": "oth_01", "referrer_url": "https://www.notgoogle.com/search?q=rei", "expected": "other_referral"},
    {"id": "oth_02", "referrer_url": "https://myreddit.example.org/post", "expected": "other_referral"},
    {"id": "oth_03", "referrer_url": "https://fakemakerworld.net/models", "expected": "other_referral"},
    {"id": "oth_04", "referrer_url": "https://www.printables.com/model/1234", "expected": "other_referral"},
    {"id": "oth_05", "referrer_url": "https://discord.com/channels/123/456", "expected": "other_referral"},

    # UTM precedence over referrer
    {"id": "utm_01", "referrer_url": "https://www.google.com/", "utm_source": "pinterest", "utm_medium": "social", "utm_campaign": "spring_pins", "expected": "pinterest"},
]


def _make_synthetic_dataset() -> Tuple[List[Dict[str, Any]], str, str]:
    """Build realistic Firestore event log + official GSC Pages.csv & Queries.csv."""
    events: List[Dict[str, Any]] = [
        # Session 1 (v1, s1): Google Web -> /rei/ -> downloads 3MF + opens PDF
        {"id": "e01", "day": "2026-12-26", "ts": "2026-12-26T10:00:00Z", "event": "pageview", "path": "/rei", "target": "", "source": "google_web", "device": "desktop", "vid": "v_100001", "sid": "s_100001", "is_new": True},
        {"id": "e02", "day": "2026-12-26", "ts": "2026-12-26T10:01:20Z", "event": "download", "path": "/rei", "target": "MW_311A_Rei_SinglePrint_3Color_AMS_Bambu_P2S.3mf", "source": "google_web", "device": "desktop", "vid": "v_100001", "sid": "s_100001", "is_new": False},
        {"id": "e03", "day": "2026-12-26", "ts": "2026-12-26T10:02:10Z", "event": "open_pdf", "path": "/rei", "target": "MW_311A_Rei_Interface_Headset_Build_Guide.pdf", "source": "google_web", "device": "desktop", "vid": "v_100001", "sid": "s_100001", "is_new": False},
        # Session 2 (v2, s2): Google Images -> /rei/ -> navigates to / -> clicks MakerWorld (multi-page attribution!)
        {"id": "e04", "day": "2026-12-26", "ts": "2026-12-26T11:00:00Z", "event": "pageview", "path": "/rei/", "target": "utm_s=google_images&utm_m=visual&utm_c=eva_cover&lp=/rei/", "source": "google_images", "device": "mobile", "vid": "v_100002", "sid": "s_100002", "is_new": True},
        {"id": "e05", "day": "2026-12-26", "ts": "2026-12-26T11:01:00Z", "event": "pageview", "path": "/", "target": "", "source": "internal", "device": "mobile", "vid": "v_100002", "sid": "s_100002", "is_new": False},
        {"id": "e06", "day": "2026-12-26", "ts": "2026-12-26T11:01:30Z", "event": "click_mw", "path": "/", "target": "MW_60_Flinns_Lantern", "source": "internal", "device": "mobile", "vid": "v_100002", "sid": "s_100002", "is_new": False},
        # Session 3 (v3, s3): Reddit UTM (v2 explicit fields!) -> /caitlyn/ -> downloads 3MF + ZIP
        {"id": "e07", "day": "2026-12-27", "ts": "2026-12-27T09:00:00Z", "event": "pageview", "path": "/caitlyn", "target": "", "source": "reddit", "utm_source": "reddit", "utm_medium": "social", "utm_campaign": "mw305_caitlyn_launch", "utm_content": "exploded_photo", "landing_path": "/caitlyn/", "search_engine": "reddit", "device": "desktop", "vid": "v_100003", "sid": "s_100003", "is_new": True},
        {"id": "e08", "day": "2026-12-27", "ts": "2026-12-27T09:03:00Z", "event": "download", "path": "/caitlyn", "target": "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle_Complete_Kit_256mm.3mf", "source": "reddit", "device": "desktop", "vid": "v_100003", "sid": "s_100003", "is_new": False},
        {"id": "e09", "day": "2026-12-27", "ts": "2026-12-27T09:04:00Z", "event": "download", "path": "/caitlyn", "target": "MW_305_Caitlyn_Crystal_Rose_Rifle_All_25_STLs.zip", "source": "reddit", "device": "desktop", "vid": "v_100003", "sid": "s_100003", "is_new": False},
        # Session 4 (v4, s4): Pinterest -> /asuka/ -> no conversion (delivery only!)
        {"id": "e10", "day": "2026-12-27", "ts": "2026-12-27T12:00:00Z", "event": "pageview", "path": "/asuka", "target": "utm_s=pinterest&utm_m=pin&utm_c=asuka_hero", "source": "pinterest", "device": "mobile", "vid": "v_100004", "sid": "s_100004", "is_new": True},
        # Session 5 (v5, s5): Yeggi -> /rina/ -> downloads 3MF
        {"id": "e11", "day": "2026-12-27", "ts": "2026-12-27T14:00:00Z", "event": "pageview", "path": "/rina", "target": "", "source": "yeggi_aggregator", "device": "desktop", "vid": "v_100005", "sid": "s_100005", "is_new": True},
        {"id": "e12", "day": "2026-12-27", "ts": "2026-12-27T14:02:00Z", "event": "download", "path": "/rina", "target": "MW_312_Rina_LowTech_Magnetic_PLA_Tough.3mf", "source": "yeggi_aggregator", "device": "desktop", "vid": "v_100005", "sid": "s_100005", "is_new": False},
        # Session 6 (v6, s6): Instagram -> /links.html -> clicks MW
        {"id": "e13", "day": "2026-12-28", "ts": "2026-12-28T08:00:00Z", "event": "pageview", "path": "/links.html", "target": "", "source": "instagram", "device": "mobile", "vid": "v_100006", "sid": "s_100006", "is_new": True},
        {"id": "e14", "day": "2026-12-28", "ts": "2026-12-28T08:00:40Z", "event": "click_mw", "path": "/links.html", "target": "MW_46AL_Kraken_Bracer", "source": "instagram", "device": "mobile", "vid": "v_100006", "sid": "s_100006", "is_new": False},
        # Session 7 (v7, s7): Google Web -> / (no conversion)
        {"id": "e15", "day": "2026-12-28", "ts": "2026-12-28T09:00:00Z", "event": "pageview", "path": "/index.html", "target": "", "source": "google", "device": "desktop", "vid": "v_100007", "sid": "s_100007", "is_new": True},
        # Synthetic test visitor (MUST BE EXCLUDED!)
        {"id": "e99", "day": "2026-12-28", "ts": "2026-12-28T09:05:00Z", "event": "pageview", "path": "/rei", "target": "", "source": "google_web", "device": "desktop", "vid": "test_bot_1", "sid": "s_test_1", "is_new": True},
    ]

    # Official GSC Pages.csv with UTF-8 BOM, comma-formatted counts, % CTR, duplicate URL variants
    pages_csv = (
        "\ufeffTop pages,Clicks,Impressions,CTR,Position\n"
        'https://cosplaydad3d.web.app/rei/,120,"1,500",8.0%,4.2\n'
        'http://cosplaydad3d.web.app/rei?utm_source=reddit,15,200,7.5%,5.0\n'
        'https://cosplaydad3d.web.app/asuka/,18,"1,240",1.45%,7.8\n'
        'https://cosplaydad3d.web.app/caitlyn/,85,950,8.95%,3.4\n'
        'https://cosplaydad3d.web.app/rina/,64,800,8.0%,5.1\n'
        'https://cosplaydad3d.web.app/,40,"2,100",1.9%,11.3\n'
        'https://cosplaydad3d.web.app/forge.html,14,420,3.33%,9.2\n'
    )

    queries_csv = (
        "\ufeffTop queries,Clicks,Impressions,CTR,Position\n"
        'rei ayanami headset stl,92,"1,100",8.36%,3.8\n'
        'asuka hair clips 3d print,12,"1,350",0.89%,6.4\n'
        'caitlyn crystal rose rifle 3mf,74,820,9.02%,2.9\n'
        'rina chan board cosplay mask stl,51,690,7.39%,4.7\n'
        'free 3d print cosplay props,8,"1,890",0.42%,12.5\n'
    )
    return events, pages_csv, queries_csv


def _parse_firestore_analytics_rules(rules_path: Path) -> Dict[str, Any]:
    """Parse actual `firestore.rules` to extract the live `cosplaydad_analytics_events` contract."""
    txt = rules_path.read_text(encoding="utf-8")
    m = re.search(r"match /cosplaydad_analytics_events/\{evtId\}\s*\{(.*?)\n    \}", txt, re.S)
    if not m:
        return {"found": False, "has_only": set()}
    block = m.group(1)
    ho = re.search(r"hasOnly\(\[([^\]]+)\]\)", block)
    keys = set(re.findall(r"'([^']+)'", ho.group(1))) if ho else set()
    return {"found": True, "has_only": keys}


def run_benchmark() -> Dict[str, Any]:
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    details: Dict[str, Any] = {}

    # =======================================================================
    # PILLAR 1: Referrer & UTM Classification Accuracy (weight 35)
    # =======================================================================
    py_pass = 0
    py_failures: List[Dict[str, Any]] = []
    for v in CLASSIFICATION_VECTORS:
        got = st.classify_traffic_source(
            referrer_url=v.get("referrer_url", ""),
            utm_source=v.get("utm_source", ""),
            utm_medium=v.get("utm_medium", ""),
            utm_campaign=v.get("utm_campaign", ""),
            user_agent=v.get("user_agent", ""),
        )
        if got == v["expected"]:
            py_pass += 1
        else:
            py_failures.append({"id": v["id"], "expected": v["expected"], "got": got})

    vec_file = STAGING_DIR / "_bench_vectors.json"
    vec_file.write_text(json.dumps(CLASSIFICATION_VECTORS, indent=2), encoding="utf-8")
    js_vec_proc = subprocess.run(
        ["node", str(SPRINT_CODE_DIR / "verify_analytics_js.js"), "--vectors", str(vec_file)],
        capture_output=True,
        text=True,
        timeout=20,
    )
    js_pass = 0
    js_failures: List[Dict[str, Any]] = []
    try:
        js_res = json.loads(js_vec_proc.stdout)
        js_pass = int(js_res.get("passed", 0))
        js_failures = [r for r in js_res.get("results", []) if not r.get("ok")]
    except Exception:
        js_failures = [{"error": js_vec_proc.stderr.strip() or js_vec_proc.stdout.strip()}]

    n_vecs = len(CLASSIFICATION_VECTORS)
    py_acc = py_pass / n_vecs
    js_acc = js_pass / n_vecs
    pillar1_ratio = 0.5 * py_acc + 0.5 * js_acc

    details["pillar1_classification"] = {
        "total_vectors": n_vecs,
        "python_passed": py_pass,
        "js_passed": js_pass,
        "python_acc": round(py_acc, 4),
        "js_acc": round(js_acc, 4),
        "ratio": round(pillar1_ratio, 4),
        "py_failures": py_failures,
        "js_failures": js_failures,
    }

    # =======================================================================
    # PILLAR 2: GSC CSV & Funnel Attribution Score (weight 25)
    # =======================================================================
    events, pages_csv, queries_csv = _make_synthetic_dataset()
    pages_csv_path = STAGING_DIR / "sample_gsc_Pages.csv"
    queries_csv_path = STAGING_DIR / "sample_gsc_Queries.csv"
    events_json_path = STAGING_DIR / "sample_events.json"
    pages_csv_path.write_text(pages_csv, encoding="utf-8")
    queries_csv_path.write_text(queries_csv, encoding="utf-8")
    events_json_path.write_text(json.dumps(events, indent=2), encoding="utf-8")

    # Build a sample GSC ZIP archive too
    gsc_zip_path = STAGING_DIR / "sample_gsc_export.zip"
    with zipfile.ZipFile(gsc_zip_path, "w") as zf:
        zf.writestr("Pages.csv", pages_csv)
        zf.writestr("Queries.csv", queries_csv)

    funnel = st.compute_seo_funnel(events)
    gsc_pages = st.import_gsc_csv(pages_csv_path)
    gsc_queries = st.import_gsc_csv(queries_csv_path)
    merged = st.merge_gsc_with_funnel(funnel, gsc_pages=gsc_pages, gsc_queries=gsc_queries)

    p2_checks: Dict[str, bool] = {}

    # 1. Funnel exact counts across all landing pages
    ov = funnel["overall"]
    p2_checks["funnel_exact_totals"] = (
        ov["unique_visitors"] == 7
        and ov["pageviews"] == 8
        and ov["direct_3mf_downloads"] == 3
        and ov["other_file_downloads"] == 1
        and ov["makerworld_outbound_clicks"] == 2
        and ov["pdf_guide_opens"] == 1
        and ov["converting_visitors"] == 5
        and abs(ov["conversion_rate_pct"] - round(5 / 7 * 100.0, 2)) < 0.02
    )

    # 2. Multi-page session attribution (/rei/ gets v2's click_mw on /!)
    rei = funnel["by_landing_page"].get("/rei/", {})
    p2_checks["multipage_session_attribution"] = (
        rei.get("unique_visitors") == 2
        and rei.get("direct_3mf_downloads") == 1
        and rei.get("makerworld_outbound_clicks") == 1
        and rei.get("pdf_guide_opens") == 1
        and rei.get("conversion_rate_pct") == 100.0
    )

    # 3. Test visitor exclusion + v1 compact target & v2 explicit field decoding
    camp_names = {c["utm_campaign"] for c in funnel.get("by_campaign", [])}
    p2_checks["v1_v2_and_test_exclusion"] = (
        funnel["raw_event_count"] == 15
        and "eva_cover" in camp_names
        and "mw305_caitlyn_launch" in camp_names
        and "asuka_hero" in camp_names
    )

    # 4. Delivery vs Conversion strictly separated in data + reports
    cli_txt = st.format_seo_report_cli(funnel, merged)
    md_txt = st.format_seo_report_md(funnel, merged)
    (STAGING_DIR / "sample_seo_report.txt").write_text(cli_txt, encoding="utf-8")
    (STAGING_DIR / "sample_seo_report.md").write_text(md_txt, encoding="utf-8")
    p2_checks["delivery_conversion_separated"] = (
        "delivery" in ov
        and "conversion" in ov
        and "[DELIVERY" in cli_txt
        and "[CONVERSION" in cli_txt
        and "**Delivery**" in md_txt
        and "**Conversion**" in md_txt
    )

    # 5. GSC Queries & Pages CSV BOM/comma/%/float parsing
    p2_checks["gsc_csv_bom_comma_pct_parse"] = (
        gsc_queries["kind"] == "queries"
        and gsc_queries["unique_row_count"] == 5
        and gsc_queries["totals"]["impressions"] == 5850
        and gsc_pages["kind"] == "pages"
        and gsc_pages["totals"]["clicks"] == 356
    )

    # 6. GSC Pages URL dedup + impression-weighted avg position
    rei_gsc = next((r for r in gsc_pages["rows"] if r["dimension"] == "/rei/"), None)
    expected_wpos = round((4.2 * 1500 + 5.0 * 200) / 1700, 2)
    p2_checks["gsc_url_dedup_weighted_pos"] = (
        rei_gsc is not None
        and rei_gsc["clicks"] == 135
        and rei_gsc["impressions"] == 1700
        and rei_gsc["merged_variants"] == 2
        and abs(rei_gsc["position"] - expected_wpos) < 0.02
    )

    # 7. GSC ZIP export import (`import_gsc_export`)
    if hasattr(st, "import_gsc_export"):
        try:
            zres = st.import_gsc_export(gsc_zip_path)
            p2_checks["gsc_zip_export_import"] = (
                bool(zres.get("pages"))
                and bool(zres.get("queries"))
                and zres["pages"]["totals"]["clicks"] == 356
                and zres["queries"]["totals"]["impressions"] == 5850
            )
        except Exception:
            p2_checks["gsc_zip_export_import"] = False
    else:
        p2_checks["gsc_zip_export_import"] = False

    # 8. High-Impr/Low-CTR opportunities + High-CTR/High-Conv winners + Untracked pages
    opp_targets = {o["target"] for o in merged["title_rewrite_opportunities"]}
    win_paths = {w["landing_path"] for w in merged["winning_pages"]}
    untracked_paths = {u["landing_path"] for u in merged["untracked_gsc_pages"]}
    p2_checks["gsc_insights_accuracy"] = (
        "/asuka/" in opp_targets
        and "asuka hair clips 3d print" in opp_targets
        and "/rei/" in win_paths
        and "/caitlyn/" in win_paths
        and "/forge.html" in untracked_paths
    )

    # 9. Query-to-Model intent clustering against real `pwa_public/models_catalog.json`
    catalog_path = REPO_ROOT / "pwa_public" / "models_catalog.json"
    if hasattr(st, "cluster_queries_to_models"):
        try:
            clusters = st.cluster_queries_to_models(gsc_queries, catalog_path)
            matched_slugs = {c["slug"] for c in clusters.get("by_model", []) if c["impressions"] > 0}
            p2_checks["query_to_model_intent_clustering"] = {"rei", "asuka", "caitlyn", "rina"}.issubset(matched_slugs)
        except Exception:
            p2_checks["query_to_model_intent_clustering"] = False
    else:
        p2_checks["query_to_model_intent_clustering"] = False

    # 10. Daily SEO trend rollup & utm_content breakdown
    p2_checks["daily_seo_and_utm_content"] = (
        isinstance(funnel.get("daily_seo"), list)
        and len(funnel.get("daily_seo", [])) >= 3
        and any(c.get("utm_content") == "exploded_photo" for c in funnel.get("by_campaign", []))
    )

    pillar2_ratio = sum(1 for v in p2_checks.values() if v) / len(p2_checks)
    details["pillar2_gsc_and_funnel"] = {
        "checks": p2_checks,
        "passed": sum(1 for v in p2_checks.values() if v),
        "total": len(p2_checks),
        "ratio": round(pillar2_ratio, 4),
    }

    # =======================================================================
    # PILLAR 3: `site_analytics.py` & JS Drop-In Readiness (weight 25)
    # =======================================================================
    p3_checks: Dict[str, bool] = {}

    # 1. `node --check analytics_seo_patch.js`
    chk = subprocess.run(
        ["node", "--check", str(SPRINT_CODE_DIR / "analytics_seo_patch.js")],
        capture_output=True,
        text=True,
        timeout=10,
    )
    p3_checks["js_syntax_valid"] = chk.returncode == 0

    # 2. JS runtime zero-cookie, zero-localStorage PII, schema checks
    rt = subprocess.run(
        ["node", str(SPRINT_CODE_DIR / "verify_analytics_js.js"), "--runtime-checks"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    rt_json = {}
    if rt.returncode == 0:
        try:
            rt_json = json.loads(rt.stdout)
        except Exception:
            rt_json = {}
    p3_checks["js_runtime_privacy_and_schema"] = bool(rt_json.get("ok"))

    # 3. Live `firestore.rules` v1-compat contract check
    fs_rules = _parse_firestore_analytics_rules(REPO_ROOT / "firestore.rules")
    v1_sample = rt_json.get("v1_sample") or {}
    p3_checks["firestore_v1_rules_exact_match"] = (
        fs_rules["found"]
        and set(v1_sample.keys()) == fs_rules["has_only"]
        and len(v1_sample.get("target", {}).get("stringValue", "")) <= 180
        and 1 <= len(v1_sample.get("source", {}).get("stringValue", "")) <= 64
    )

    # 4. Companion `firestore_rules_seo_patch.rules` present for v2 extended schema
    rules_patch_p = SPRINT_CODE_DIR / "firestore_rules_seo_patch.rules"
    if rules_patch_p.is_file():
        rp_txt = rules_patch_p.read_text(encoding="utf-8")
        p3_checks["firestore_v2_rules_patch_ready"] = all(
            tok in rp_txt for tok in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "landing_path", "search_engine", "hasAll", "hasOnly")
        )
    else:
        p3_checks["firestore_v2_rules_patch_ready"] = False

    # 5. Automated merge test into staging copy of real `pwa_public/analytics.js`
    merged_ok = False
    if hasattr(st, "build_merged_analytics_js"):
        try:
            merged_out = STAGING_DIR / "analytics_merged_preview.js"
            st.build_merged_analytics_js(
                REPO_ROOT / "pwa_public" / "analytics.js",
                SPRINT_CODE_DIR / "analytics_seo_patch.js",
                merged_out,
            )
            chk_m = subprocess.run(["node", "--check", str(merged_out)], capture_output=True, text=True, timeout=10)
            sim_m = subprocess.run(
                ["node", str(SPRINT_CODE_DIR / "verify_analytics_js.js"), "--merged-test", str(merged_out)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            merged_ok = chk_m.returncode == 0 and sim_m.returncode == 0
        except Exception:
            merged_ok = False
    p3_checks["merged_analytics_js_e2e_pass"] = merged_ok

    # 6. `site_analytics.py` drop-in adapter (`summarize_seo_analytics`)
    if hasattr(st, "summarize_seo_analytics"):
        try:
            from cosplaydad.ops import site_analytics

            combined = st.summarize_seo_analytics(events, gsc_pages=gsc_pages, gsc_queries=gsc_queries, days=30)
            p3_checks["site_analytics_dropin_adapter"] = (
                "site_summary" in combined
                and "seo_funnel" in combined
                and "gsc_merge" in combined
                and combined["site_summary"]["raw_event_count"] == 15
            )
        except Exception:
            p3_checks["site_analytics_dropin_adapter"] = False
    else:
        p3_checks["site_analytics_dropin_adapter"] = False

    # 7. `build_tracked_url` safety (firewall, IP redlist, PII, query/fragment preservation)
    url_ok = True
    try:
        u1 = st.build_tracked_url(
            "https://cosplaydad3d.web.app/rei/?model=MW_311A#profiles",
            utm_source="Reddit",
            utm_medium="Social",
            utm_campaign="MW311A Launch",
            utm_content="Hero Photo",
        )
        assert "model=MW_311A" in u1 and u1.endswith("#profiles") and "utm_source=reddit" in u1
        # Must block VelvetCaliper, BANNED_IP_TOKENS, TERRAIN_IP_REDLIST, personal name, PII
        for bad_kwargs in (
            {"base_url": "https://cults3d.com/en/users/VelvetCaliper", "utm_source": "reddit", "utm_medium": "social", "utm_campaign": "test"},
            {"base_url": "https://cosplaydad3d.web.app/accessories.html", "utm_source": "reddit", "utm_medium": "social", "utm_campaign": "test"},
            {"base_url": "https://cosplaydad3d.web.app/rei/", "utm_source": "reddit", "utm_medium": "social", "utm_campaign": "warhammer_40k_drop"},
            {"base_url": "https://cosplaydad3d.web.app/rei/", "utm_source": "reddit", "utm_medium": "social", "utm_campaign": "arcane_caitlyn"},
            {"base_url": "https://cosplaydad3d.web.app/rei/", "utm_source": "reddit", "utm_medium": "social", "utm_campaign": "kevin_mckinney_drop"},
            {"base_url": "https://cosplaydad3d.web.app/rei/", "utm_source": "reddit", "utm_medium": "social", "utm_campaign": "vc_04_promo"},
            {"base_url": "https://cosplaydad3d.web.app/rei/", "utm_source": "reddit", "utm_medium": "social", "utm_campaign": "test@example.com"},
        ):
            blocked = False
            try:
                st.build_tracked_url(**bad_kwargs)
            except ValueError:
                blocked = True
            if not blocked:
                url_ok = False
    except Exception:
        url_ok = False
    p3_checks["tracked_url_safety_and_fidelity"] = url_ok

    # 8. Campaign kit builder (`build_campaign_kit`)
    if hasattr(st, "build_campaign_kit"):
        try:
            kit = st.build_campaign_kit("/rei/", "MW_311A")
            p3_checks["campaign_kit_builder"] = (
                isinstance(kit, dict)
                and len(kit) >= 5
                and all("utm_source=" in u and "utm_campaign=" in u for u in kit.values())
            )
        except Exception:
            p3_checks["campaign_kit_builder"] = False
    else:
        p3_checks["campaign_kit_builder"] = False

    # 9. CLI subprocess end-to-end check (`cli`, `md`, `json`, `--build-url`)
    cli_ok = True
    for fmt in ("cli", "md", "json"):
        cp = subprocess.run(
            [
                sys.executable,
                str(SPRINT_CODE_DIR / "seo_telemetry.py"),
                "--events-json",
                str(events_json_path),
                "--gsc-pages",
                str(pages_csv_path),
                "--gsc-queries",
                str(queries_csv_path),
                "--format",
                fmt,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if cp.returncode != 0 or not cp.stdout.strip():
            cli_ok = False
        if re.search(r"velvetcaliper|kevin mckinney|cults3d", cp.stdout, re.I):
            cli_ok = False
        if fmt == "json":
            try:
                parsed = json.loads(cp.stdout)
                if "funnel" not in parsed or "gsc_merge" not in parsed:
                    cli_ok = False
            except Exception:
                cli_ok = False
    p3_checks["cli_e2e_and_guardrails"] = cli_ok

    # 10. Real `pwa_public/models_catalog.json` URL & .3mf coverage
    cat = json.loads(catalog_path.read_text(encoding="utf-8"))
    cat_ok = True
    for m in cat.get("models", []):
        if st.canonicalize_landing_path(m["url"]) != m["url"]:
            cat_ok = False
        for prof in m.get("profiles", []):
            if not st._is_3mf_download(prof["download_url"]):
                cat_ok = False
    p3_checks["real_models_catalog_compat"] = cat_ok and len(cat.get("models", [])) >= 4

    pillar3_ratio = sum(1 for v in p3_checks.values() if v) / len(p3_checks)
    details["pillar3_dropin_readiness"] = {
        "checks": p3_checks,
        "passed": sum(1 for v in p3_checks.values() if v),
        "total": len(p3_checks),
        "ratio": round(pillar3_ratio, 4),
    }

    # =======================================================================
    # PILLAR 4: Test Coverage & Runtime Score (weight 15)
    # =======================================================================
    pt = subprocess.run(
        [sys.executable, "-m", "pytest", str(SPRINT_CODE_DIR), "-q", "--tb=short"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    pt_out = pt.stdout + "\n" + pt.stderr
    m_pass = re.search(r"(\d+)\s+passed", pt_out)
    m_fail = re.search(r"(\d+)\s+failed", pt_out)
    tests_passed = int(m_pass.group(1)) if m_pass else 0
    tests_failed = int(m_fail.group(1)) if m_fail else (0 if pt.returncode == 0 else 1)
    pytest_green = pt.returncode == 0 and tests_passed > 0 and tests_failed == 0

    # Runtime benchmark 1: 10,000 events through compute_seo_funnel
    big_events: List[Dict[str, Any]] = []
    sample_paths = ["/rei", "/asuka", "/rina", "/caitlyn", "/links.html", "/"]
    sample_srcs = ["google_web", "google_images", "reddit", "pinterest", "yeggi_aggregator", "makerworld", "direct"]
    for i in range(2500):
        vid = f"v_{i:06d}"
        sid = f"s_{i:06d}"
        lp = sample_paths[i % len(sample_paths)]
        src = sample_srcs[i % len(sample_srcs)]
        day = f"2026-12-{(i % 28) + 1:02d}"
        big_events.append({"id": f"pv_{i}", "day": day, "ts": f"{day}T10:00:00Z", "event": "pageview", "path": lp, "target": "", "source": src, "device": "desktop", "vid": vid, "sid": sid, "is_new": True})
        big_events.append({"id": f"dl_{i}", "day": day, "ts": f"{day}T10:01:00Z", "event": "download", "path": lp, "target": "model.3mf", "source": src, "device": "desktop", "vid": vid, "sid": sid, "is_new": False})
        big_events.append({"id": f"mw_{i}", "day": day, "ts": f"{day}T10:02:00Z", "event": "click_mw", "path": lp, "target": "MW_60", "source": src, "device": "desktop", "vid": vid, "sid": sid, "is_new": False})
        big_events.append({"id": f"pd_{i}", "day": day, "ts": f"{day}T10:03:00Z", "event": "open_pdf", "path": lp, "target": "guide.pdf", "source": src, "device": "desktop", "vid": vid, "sid": sid, "is_new": False})

    t0 = time.perf_counter()
    big_funnel = st.compute_seo_funnel(big_events)
    funnel_10k_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    assert big_funnel["overall"]["unique_visitors"] == 2500

    # Runtime benchmark 2: 10,000 classify_traffic_source calls
    t1 = time.perf_counter()
    for i in range(10000):
        v = CLASSIFICATION_VECTORS[i % n_vecs]
        st.classify_traffic_source(
            v.get("referrer_url", ""),
            v.get("utm_source", ""),
            v.get("utm_medium", ""),
            v.get("utm_campaign", ""),
        )
    classify_10k_ms = round((time.perf_counter() - t1) * 1000.0, 2)

    test_depth_score = min(1.0, tests_passed / 35.0) if pytest_green else 0.0
    funnel_speed_score = 1.0 if funnel_10k_ms <= 200.0 else max(0.2, 200.0 / funnel_10k_ms)
    classify_speed_score = 1.0 if classify_10k_ms <= 200.0 else max(0.2, 200.0 / classify_10k_ms)
    artifacts_ready = all(
        (STAGING_DIR / fn).is_file()
        for fn in ("sample_gsc_Pages.csv", "sample_gsc_Queries.csv", "sample_seo_report.txt", "sample_seo_report.md")
    )

    pillar4_ratio = (
        0.40 * test_depth_score
        + 0.25 * funnel_speed_score
        + 0.20 * classify_speed_score
        + 0.15 * (1.0 if artifacts_ready else 0.0)
    )
    details["pillar4_tests_and_runtime"] = {
        "pytest_green": pytest_green,
        "tests_passed": tests_passed,
        "tests_failed": tests_failed,
        "funnel_10k_ms": funnel_10k_ms,
        "classify_10k_ms": classify_10k_ms,
        "artifacts_ready": artifacts_ready,
        "ratio": round(pillar4_ratio, 4),
    }

    # =======================================================================
    # HARD FLOOR GATES & COMPOSITE SCORE S
    # =======================================================================
    floor_details = {
        "pytest_100pct_green": pytest_green,
        "referrer_utm_50plus_100pct": (py_pass == n_vecs and js_pass == n_vecs and n_vecs >= 50),
        "zero_pii_cookie_patterns": bool(p3_checks["js_runtime_privacy_and_schema"]) and bool(p3_checks["tracked_url_safety_and_fidelity"]),
        "clean_gsc_csv_and_funnel_merge": (
            p2_checks["funnel_exact_totals"]
            and p2_checks["gsc_csv_bom_comma_pct_parse"]
            and p2_checks["gsc_insights_accuracy"]
        ),
    }
    floor_pass = all(floor_details.values())

    score = round(
        35.0 * pillar1_ratio
        + 25.0 * pillar2_ratio
        + 25.0 * pillar3_ratio
        + 15.0 * pillar4_ratio,
        3,
    )

    result = {
        "score": score,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "subscores": {
            "referrer_and_utm_35": round(35.0 * pillar1_ratio, 3),
            "gsc_and_funnel_25": round(25.0 * pillar2_ratio, 3),
            "dropin_readiness_25": round(25.0 * pillar3_ratio, 3),
            "tests_and_runtime_15": round(15.0 * pillar4_ratio, 3),
        },
        "details": details,
    }
    (STAGING_DIR / "last_benchmark.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    res = run_benchmark()
    print(json.dumps(res, indent=2))
    raise SystemExit(0 if res["floor_pass"] else 1)
