#!/usr/bin/env python3
"""
@CosplayDad3D + GrimDad First-Party SEO Telemetry & Attribution Engine
======================================================================
Upgrades `cosplaydad.ops.site_analytics` and `pwa_public/analytics.js` with:
  1. High-precision 17-bucket Referrer, Mobile App & UTM Source Classifier
  2. Landing-Page & Source SEO Conversion Funnel (Delivery vs Conversion separated)
  3. Firewall-Safe & IP-Safe Tracked UTM URL Builder (`build_tracked_url`)
  4. 1-Click Google Search Console CSV Importer (`Queries.csv` & `Pages.csv`)
     and Funnel Joiner highlighting High-Impressions/Low-CTR opportunities
     and High-CTR/High-Conversion winners
  5. CLI & Markdown Report Renderers ready for `cd3d analytics --seo` / `cd3d seo telemetry`

Privacy & Studio Guardrails:
  - 100% cookieless, zero PII, zero IP logging.
  - MakerWorld Exclusive stays OFF; zero VelvetCaliper / Cults3D cross-links;
    zero banned IP tokens; zero personal full names in public outputs.
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime
import io
import json
import re
import urllib.parse
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS

# ---------------------------------------------------------------------------
# Canonical Taxonomy & Studio Safety Constants
# ---------------------------------------------------------------------------

SITE_ORIGIN = "https://cosplaydad3d.web.app"
OWN_HOSTS: Set[str] = {
    "cosplaydad3d.web.app",
    "cosplaydad3d.firebaseapp.com",
}

CANONICAL_TRAFFIC_SOURCES: Tuple[str, ...] = (
    "google_web",
    "google_images",
    "bing",
    "duckduckgo",
    "yahoo",
    "pinterest",
    "reddit",
    "makerworld",
    "yeggi_aggregator",
    "stlfinder_aggregator",
    "thangs_aggregator",
    "youtube",
    "instagram",
    "facebook",
    "tiktok",
    "direct",
    "other_referral",
)

CANONICAL_SOURCE_SET: Set[str] = set(CANONICAL_TRAFFIC_SOURCES)

ORGANIC_SEARCH_SOURCES: Set[str] = {
    "google_web",
    "google_images",
    "bing",
    "duckduckgo",
    "yahoo",
}

AGGREGATOR_SOURCES: Set[str] = {
    "yeggi_aggregator",
    "stlfinder_aggregator",
    "thangs_aggregator",
}

SOCIAL_SOURCES: Set[str] = {
    "pinterest",
    "reddit",
    "youtube",
    "instagram",
    "facebook",
    "tiktok",
}

CHANNEL_GROUP_MAP: Dict[str, str] = {
    "google_web": "organic_search",
    "google_images": "image_search",
    "bing": "organic_search",
    "duckduckgo": "organic_search",
    "yahoo": "organic_search",
    "yeggi_aggregator": "stl_aggregator",
    "stlfinder_aggregator": "stl_aggregator",
    "thangs_aggregator": "stl_aggregator",
    "makerworld": "makerworld_ecosystem",
    "pinterest": "social",
    "reddit": "social",
    "youtube": "social",
    "instagram": "social",
    "facebook": "social",
    "tiktok": "social",
    "direct": "direct",
    "other_referral": "other_referral",
}

# VelvetCaliper / Nora strict firewall tokens (must NEVER appear in tracked URLs or reports)
VELVETCALIPER_FIREWALL_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"velvet\s*caliper", re.I),
    re.compile(r"cults\s*3d", re.I),
    re.compile(r"accessories\.html", re.I),
    re.compile(r"cosplay_accessories_catalog", re.I),
    re.compile(r"(?<![a-z0-9])vc_\d+", re.I),
    re.compile(r"(?<![a-z0-9])nora(?![a-z0-9])", re.I),
)

# Personal name blocklist for public SEO outputs/URLs
PERSONAL_NAME_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"kevin\s+mckinney", re.I),
    re.compile(r"(?<![a-z0-9])mckinney(?![a-z0-9])", re.I),
)

# Combined IP red-list (cosplaydad.publishing.ip_and_seo + terrain red-list)
SEO_IP_REDLIST: Tuple[str, ...] = tuple(
    sorted(
        set(BANNED_IP_TOKENS)
        | {
            "games workshop",
            "gw",
            "aos",
            "d&d",
            "imperium",
            "astartes",
            "adeptus",
            "tyranid",
            "necron",
            "ork",
            "eldar",
            "aeldari",
            "chaos space marine",
            "promethium",
            "wtc",
        }
    )
)

# Known directory-style landing pages on cosplaydad3d.web.app
KNOWN_DIRECTORY_PATHS: Set[str] = {
    "/",
    "/rei/",
    "/asuka/",
    "/rina/",
    "/caitlyn/",
}

# PII heuristic patterns that must NEVER enter UTM parameters
_EMAIL_RE = re.compile(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", re.I)
_IPV4_RE = re.compile(r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)")
_LONG_DIGIT_RE = re.compile(r"\d{8,}")

# International Google / Pinterest / Yahoo / Bing TLD matcher
_GOOGLE_DOMAIN_RE = re.compile(
    r"^(?:[a-z0-9-]+\.)*google\.(?:com|co\.[a-z]{2}|com\.[a-z]{2}|[a-z]{2,3})$",
    re.I,
)
_GOOGLE_IMAGES_HOST_RE = re.compile(
    r"^(?:images|lens)\.google\.(?:com|co\.[a-z]{2}|com\.[a-z]{2}|[a-z]{2,3})$",
    re.I,
)
_PINTEREST_DOMAIN_RE = re.compile(
    r"^(?:[a-z0-9-]+\.)*pinterest\.(?:com|co\.[a-z]{2}|com\.[a-z]{2}|[a-z]{2,3})$",
    re.I,
)

# Android app referrer package mapping (`android-app://<package>/...`)
ANDROID_APP_SOURCE_MAP: Dict[str, str] = {
    "com.google.android.googlequicksearchbox": "google_web",
    "com.google.android.apps.searchlite": "google_web",
    "com.google.ar.lens": "google_images",
    "com.reddit.frontpage": "reddit",
    "com.pinterest": "pinterest",
    "com.instagram.android": "instagram",
    "com.facebook.katana": "facebook",
    "com.facebook.lite": "facebook",
    "com.facebook.orca": "facebook",
    "com.google.android.youtube": "youtube",
    "com.zhiliaoapp.musically": "tiktok",
    "com.ss.android.ugc.trill": "tiktok",
    "com.microsoft.bing": "bing",
    "com.duckduckgo.mobile.android": "duckduckgo",
    "com.yahoo.mobile.client.android.search": "yahoo",
    "bbl.intl.bambulab.com": "makerworld",
    "com.bambulab.handy": "makerworld",
}

# UTM source token normalization map
UTM_SOURCE_ALIASES: Dict[str, str] = {
    "google": "google_web",
    "google_web": "google_web",
    "google_search": "google_web",
    "googlesearch": "google_web",
    "google_images": "google_images",
    "googleimages": "google_images",
    "google_img": "google_images",
    "gimages": "google_images",
    "google_lens": "google_images",
    "bing": "bing",
    "bing_search": "bing",
    "duckduckgo": "duckduckgo",
    "ddg": "duckduckgo",
    "yahoo": "yahoo",
    "yahoo_search": "yahoo",
    "pinterest": "pinterest",
    "pin": "pinterest",
    "pinit": "pinterest",
    "reddit": "reddit",
    "redd": "reddit",
    "makerworld": "makerworld",
    "mw": "makerworld",
    "bambulab": "makerworld",
    "bambu": "makerworld",
    "bambu_handy": "makerworld",
    "yeggi": "yeggi_aggregator",
    "yeggi_aggregator": "yeggi_aggregator",
    "stlfinder": "stlfinder_aggregator",
    "stlfinder_aggregator": "stlfinder_aggregator",
    "thangs": "thangs_aggregator",
    "thangs_aggregator": "thangs_aggregator",
    "youtube": "youtube",
    "yt": "youtube",
    "youtu.be": "youtube",
    "instagram": "instagram",
    "ig": "instagram",
    "insta": "instagram",
    "facebook": "facebook",
    "fb": "facebook",
    "meta": "facebook",
    "tiktok": "tiktok",
    "tt": "tiktok",
    "direct": "direct",
    "(direct)": "direct",
    "none": "direct",
    "(none)": "direct",
}


# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------


@dataclass
class TrafficAttribution:
    source: str
    channel_group: str
    is_organic_search: bool
    matched_by: str
    referrer_host: str = ""
    utm_source: str = ""
    utm_medium: str = ""
    utm_campaign: str = ""
    utm_content: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class GscRow:
    dimension: str  # query text or canonical path
    raw_dimension: str
    clicks: int
    impressions: int
    ctr_pct: float
    position: float
    row_type: str  # "query" | "page"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# 1. Path & Host Normalization Helpers
# ---------------------------------------------------------------------------


def canonicalize_landing_path(raw_path: Optional[str]) -> str:
    """
    Canonicalize a site URL or pathname into a stable landing-page key so
    Firestore events (`/rei`), `models_catalog.json` (`/rei/`), and GSC
    `Pages.csv` (`https://cosplaydad3d.web.app/rei/?utm_source=reddit`)
    always join 1:1.
    """
    if not raw_path:
        return "/"
    s = str(raw_path).strip()
    if not s:
        return "/"

    if "://" in s or s.startswith("//"):
        parsed = urllib.parse.urlsplit(s if "://" in s else "https:" + s)
        path = parsed.path or "/"
    else:
        path = urllib.parse.urlsplit(s).path or "/"

    # Collapse repeated slashes
    path = re.sub(r"/{2,}", "/", path)
    if not path.startswith("/"):
        path = "/" + path

    low = path.lower()
    if low in ("/index.html", "/index.htm", "/"):
        return "/"
    if low.endswith("/index.html"):
        path = path[: -len("index.html")]
    elif low.endswith("/index.htm"):
        path = path[: -len("index.htm")]

    # File-like routes (.html, .pdf, .3mf, etc.) have no trailing slash
    last_seg = path.rstrip("/").rsplit("/", 1)[-1]
    if "." in last_seg:
        return path.rstrip("/") or "/"

    # Directory-style routes (`/rei/`, `/asuka/`, `/rina/`, `/caitlyn/`) keep trailing slash
    if not path.endswith("/"):
        path = path + "/"
    return path


def _host_matches(host: str, domain: str) -> bool:
    """Exact domain or subdomain match (prevents `notgoogle.com` spoofing)."""
    h = host.lower().rstrip(".")
    d = domain.lower().rstrip(".")
    return h == d or h.endswith("." + d)


def _extract_host_and_query(referrer_url: str) -> Tuple[str, str, str, Dict[str, List[str]]]:
    """Return `(scheme, host, path, query_params)` safely for http(s), schemeless, and android-app URLs."""
    raw = str(referrer_url or "").strip()
    if not raw:
        return "", "", "", {}

    if raw.lower().startswith("android-app://"):
        rest = raw[len("android-app://") :]
        pkg = rest.split("/", 1)[0].strip().lower()
        subpath = "/" + rest.split("/", 1)[1] if "/" in rest else "/"
        return "android-app", pkg, subpath, {}

    candidate = raw
    if candidate.startswith("//"):
        candidate = "https:" + candidate
    elif "://" not in candidate:
        # Handle bare host/path strings like "www.yeggi.com/q/rei"
        if re.match(r"^[a-z0-9.-]+\.[a-z]{2,}(?:[/:?#]|$)", candidate, re.I):
            candidate = "https://" + candidate
        else:
            return "", "", "", {}

    try:
        parsed = urllib.parse.urlsplit(candidate)
    except ValueError:
        return "", "", "", {}

    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower().rstrip(".")
    path = parsed.path or "/"
    q = urllib.parse.parse_qs(parsed.query or "", keep_blank_values=True)
    return scheme, host, path, q


def _classify_referrer_url(referrer_url: str) -> Tuple[str, str]:
    """Classify a raw referrer URL into `(canonical_source, referrer_host)`."""
    scheme, host, path, q = _extract_host_and_query(referrer_url)
    if not host:
        return "direct", ""

    if scheme == "android-app":
        if host in ANDROID_APP_SOURCE_MAP:
            return ANDROID_APP_SOURCE_MAP[host], f"android-app://{host}"
        if "googlequicksearchbox" in host:
            return "google_web", f"android-app://{host}"
        if "reddit" in host:
            return "reddit", f"android-app://{host}"
        if "pinterest" in host:
            return "pinterest", f"android-app://{host}"
        if "instagram" in host:
            return "instagram", f"android-app://{host}"
        if "facebook" in host:
            return "facebook", f"android-app://{host}"
        if "youtube" in host:
            return "youtube", f"android-app://{host}"
        if "bambulab" in host or "makerworld" in host:
            return "makerworld", f"android-app://{host}"
        return "other_referral", f"android-app://{host}"

    # Self-referral on own site -> direct (caller may preserve session source)
    clean_host = host[4:] if host.startswith("www.") else host
    if clean_host in OWN_HOSTS:
        return "direct", host

    # Google Images vs Google Web (international TLDs + image query parameters + Google AMP cache)
    if _GOOGLE_IMAGES_HOST_RE.match(host):
        return "google_images", host
    if _host_matches(host, "cdn.ampproject.org"):
        return "google_web", host
    if _GOOGLE_DOMAIN_RE.match(host):
        path_low = path.lower()
        tbm_vals = [v.lower() for v in q.get("tbm", [])]
        udm_vals = [v.lower() for v in q.get("udm", [])]
        if (
            path_low.startswith("/imgres")
            or path_low.startswith("/imghp")
            or "isch" in tbm_vals
            or "2" in udm_vals
            or "imgurl" in q
        ):
            return "google_images", host
        return "google_web", host

    # Other search engines
    if _host_matches(host, "bing.com") or _host_matches(host, "bing.net"):
        return "bing", host
    if _host_matches(host, "duckduckgo.com") or _host_matches(host, "ddg.gg"):
        return "duckduckgo", host
    if _host_matches(host, "yahoo.com") or _host_matches(host, "yahoo.co.jp"):
        return "yahoo", host

    # 3D-printing aggregators & MakerWorld ecosystem
    if _host_matches(host, "makerworld.com") or _host_matches(host, "makerworld.com.cn") or _host_matches(host, "bambulab.com"):
        return "makerworld", host
    if _host_matches(host, "yeggi.com"):
        return "yeggi_aggregator", host
    if _host_matches(host, "stlfinder.com"):
        return "stlfinder_aggregator", host
    if _host_matches(host, "thangs.com"):
        return "thangs_aggregator", host

    # Social platforms (including mobile & link-shim subdomains)
    if _PINTEREST_DOMAIN_RE.match(host) or _host_matches(host, "pin.it"):
        return "pinterest", host
    if _host_matches(host, "reddit.com") or _host_matches(host, "redd.it"):
        return "reddit", host
    if _host_matches(host, "youtube.com") or _host_matches(host, "youtu.be"):
        return "youtube", host
    if _host_matches(host, "instagram.com") or _host_matches(host, "ig.me"):
        return "instagram", host
    if _host_matches(host, "facebook.com") or _host_matches(host, "fb.me") or _host_matches(host, "fb.com"):
        return "facebook", host
    if _host_matches(host, "tiktok.com"):
        return "tiktok", host

    return "other_referral", host


def _classify_utm_source(utm_source: str, utm_medium: str = "") -> Optional[str]:
    """Map explicit `utm_source` (+ `utm_medium` disambiguator) into a canonical bucket."""
    src = str(utm_source or "").strip().lower()
    med = str(utm_medium or "").strip().lower()
    if not src:
        return None

    # Normalize separators
    norm = re.sub(r"[\s\-]+", "_", src)
    norm = re.sub(r"[^a-z0-9_.()]", "", norm)

    # Disambiguate google + image medium
    if norm in ("google", "google_search", "googlesearch") and any(
        tok in med for tok in ("image", "img", "isch", "visual", "lens")
    ):
        return "google_images"

    if norm in UTM_SOURCE_ALIASES:
        return UTM_SOURCE_ALIASES[norm]

    # Check if utm_source is actually a domain like "images.google.co.uk" or "m.youtube.com"
    if "." in src:
        ref_bucket, _ = _classify_referrer_url(src)
        if ref_bucket != "direct":
            return ref_bucket

    # Sub-patterns for clean campaign names like "reddit_bambulab", "pinterest_pins", "yeggi_feed"
    if norm.startswith("reddit_"):
        return "reddit"
    if norm.startswith("pinterest_") or norm.startswith("pin_"):
        return "pinterest"
    if norm.startswith("youtube_") or norm.startswith("yt_"):
        return "youtube"
    if norm.startswith("instagram_") or norm.startswith("ig_"):
        return "instagram"
    if norm.startswith("facebook_") or norm.startswith("fb_"):
        return "facebook"
    if norm.startswith("tiktok_") or norm.startswith("tt_"):
        return "tiktok"
    if norm.startswith("makerworld_") or norm.startswith("mw_") or norm.startswith("bambu_"):
        return "makerworld"
    if norm.startswith("yeggi"):
        return "yeggi_aggregator"
    if norm.startswith("stlfinder"):
        return "stlfinder_aggregator"
    if norm.startswith("thangs"):
        return "thangs_aggregator"
    if norm.startswith("google_image") or norm.startswith("google_img"):
        return "google_images"
    if norm.startswith("google_"):
        return "google_web"
    if norm.startswith("bing_"):
        return "bing"
    if norm.startswith("duckduckgo_") or norm.startswith("ddg_"):
        return "duckduckgo"
    if norm.startswith("yahoo_"):
        return "yahoo"

    return "other_referral"


def _classify_user_agent_inapp(user_agent: str) -> Optional[str]:
    """Detect in-app browsers that strip `document.referrer`."""
    ua = str(user_agent or "")
    if not ua:
        return None
    if re.search(r"Instagram", ua, re.I):
        return "instagram"
    if re.search(r"FBAN|FBAV|FB_IAB", ua, re.I):
        return "facebook"
    if re.search(r"TikTok|BytedanceWebview|musical_ly", ua, re.I):
        return "tiktok"
    if re.search(r"Reddit/", ua, re.I):
        return "reddit"
    if re.search(r"Pinterest", ua, re.I):
        return "pinterest"
    if re.search(r"BambuHandy", ua, re.I):
        return "makerworld"
    return None


def classify_traffic_source_detail(
    referrer_url: Optional[str] = "",
    utm_source: Optional[str] = "",
    utm_medium: Optional[str] = "",
    utm_campaign: Optional[str] = "",
    *,
    utm_content: Optional[str] = "",
    user_agent: Optional[str] = "",
) -> TrafficAttribution:
    """
    Classify `(referrer_url, utm_source, utm_medium, utm_campaign)` into a
    rich `TrafficAttribution` object with one of the 17 canonical source buckets.
    """
    clean_utm_s = str(utm_source or "").strip().lower()
    clean_utm_m = str(utm_medium or "").strip().lower()
    clean_utm_c = str(utm_campaign or "").strip().lower()
    clean_utm_ct = str(utm_content or "").strip().lower()

    ref_bucket, ref_host = _classify_referrer_url(referrer_url or "")

    # Priority 1: Explicit UTM source (unless empty)
    utm_bucket = _classify_utm_source(clean_utm_s, clean_utm_m)
    if utm_bucket is not None:
        return TrafficAttribution(
            source=utm_bucket,
            channel_group=CHANNEL_GROUP_MAP[utm_bucket],
            is_organic_search=utm_bucket in ORGANIC_SEARCH_SOURCES,
            matched_by="utm",
            referrer_host=ref_host,
            utm_source=clean_utm_s,
            utm_medium=clean_utm_m,
            utm_campaign=clean_utm_c,
            utm_content=clean_utm_ct,
        )

    # Priority 2: Referrer URL / Android app referrer
    if referrer_url and str(referrer_url).strip() and ref_bucket != "direct":
        return TrafficAttribution(
            source=ref_bucket,
            channel_group=CHANNEL_GROUP_MAP[ref_bucket],
            is_organic_search=ref_bucket in ORGANIC_SEARCH_SOURCES,
            matched_by="referrer",
            referrer_host=ref_host,
            utm_source=clean_utm_s,
            utm_medium=clean_utm_m,
            utm_campaign=clean_utm_c,
            utm_content=clean_utm_ct,
        )

    # Priority 3: In-app browser User-Agent fallback (when referrer is stripped)
    ua_bucket = _classify_user_agent_inapp(user_agent or "")
    if ua_bucket is not None:
        return TrafficAttribution(
            source=ua_bucket,
            channel_group=CHANNEL_GROUP_MAP[ua_bucket],
            is_organic_search=False,
            matched_by="inapp_ua",
            referrer_host=ref_host,
            utm_source=clean_utm_s,
            utm_medium=clean_utm_m,
            utm_campaign=clean_utm_c,
            utm_content=clean_utm_ct,
        )

    # Priority 4: Direct
    return TrafficAttribution(
        source="direct",
        channel_group="direct",
        is_organic_search=False,
        matched_by="direct",
        referrer_host=ref_host,
        utm_source=clean_utm_s,
        utm_medium=clean_utm_m,
        utm_campaign=clean_utm_c,
        utm_content=clean_utm_ct,
    )


def classify_traffic_source(
    referrer_url: Optional[str] = "",
    utm_source: Optional[str] = "",
    utm_medium: Optional[str] = "",
    utm_campaign: Optional[str] = "",
    *,
    user_agent: Optional[str] = "",
) -> str:
    """
    Classify `(referrer_url, utm_source, utm_medium, utm_campaign)` into one
    of the 17 canonical traffic source buckets.
    """
    return classify_traffic_source_detail(
        referrer_url=referrer_url,
        utm_source=utm_source,
        utm_medium=utm_medium,
        utm_campaign=utm_campaign,
        user_agent=user_agent,
    ).source


# ---------------------------------------------------------------------------
# 2. Landing-Page SEO Conversion Funnel (`compute_seo_funnel`)
# ---------------------------------------------------------------------------


def _parse_compact_target_kv(target: str) -> Dict[str, str]:
    """
    Extract key=value pairs from v1-compat pageview `target` strings like:
      `model=MW_60&utm_s=reddit&utm_m=social&utm_c=mw60_launch&lp=/rei`
    """
    out: Dict[str, str] = {}
    if not target or "=" not in target:
        return out
    for part in target.split("&"):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        k = k.strip().lower()
        v = urllib.parse.unquote_plus(v.strip())
        if k and v:
            out[k] = v
    return out


def _extract_event_attribution(e: Mapping[str, Any]) -> Tuple[str, str, str, str, str, str]:
    """
    Extract `(canonical_source, utm_source, utm_medium, utm_campaign, utm_content, explicit_landing_path)`
    from either v2 explicit Firestore event fields OR v1 `site_analytics` / compact-target fields.
    """
    ev_name = str(e.get("event") or "")
    target_kv = _parse_compact_target_kv(str(e.get("target") or "")) if ev_name == "pageview" else {}

    utm_s = str(e.get("utm_source") or target_kv.get("utm_source") or target_kv.get("utm_s") or "").strip().lower()
    utm_m = str(e.get("utm_medium") or target_kv.get("utm_medium") or target_kv.get("utm_m") or "").strip().lower()
    utm_c = str(e.get("utm_campaign") or target_kv.get("utm_campaign") or target_kv.get("utm_c") or "").strip().lower()
    utm_ct = str(e.get("utm_content") or target_kv.get("utm_content") or target_kv.get("utm_ct") or "").strip().lower()
    explicit_lp = str(e.get("landing_path") or target_kv.get("landing_path") or target_kv.get("lp") or "").strip()

    raw_search_engine = str(e.get("search_engine") or target_kv.get("se") or "").strip().lower()
    raw_ref = str(e.get("referrer") or e.get("referrer_url") or e.get("referrer_host") or "").strip()
    raw_src = str(e.get("source") or "").strip().lower()

    if raw_search_engine in CANONICAL_SOURCE_SET and not utm_s:
        canonical_src = raw_search_engine
    elif utm_s or raw_ref:
        canonical_src = classify_traffic_source(
            referrer_url=raw_ref,
            utm_source=utm_s,
            utm_medium=utm_m,
            utm_campaign=utm_c,
        )
    elif raw_src in CANONICAL_SOURCE_SET:
        canonical_src = raw_src
    elif raw_src and raw_src != "internal":
        # Legacy analytics.js emitted `google`, `search`, `x`, `referral`, or bare hostnames
        if raw_src == "search":
            canonical_src = "bing"  # legacy analytics.js grouped bing+ddg into "search"
        else:
            canonical_src = classify_traffic_source(utm_source=raw_src)
    else:
        canonical_src = "direct"

    return canonical_src, utm_s, utm_m, utm_c, utm_ct, explicit_lp


def _is_3mf_download(target: str) -> bool:
    t = str(target or "").strip().lower()
    return t.endswith(".3mf") or ".3mf?" in t


def _new_bucket_acc() -> Dict[str, Any]:
    return {
        "vids": set(),
        "new_vids": set(),
        "sids": set(),
        "pageviews": 0,
        "direct_3mf_downloads": 0,
        "other_file_downloads": 0,
        "makerworld_outbound_clicks": 0,
        "pdf_guide_opens": 0,
        "converting_vids": set(),
        "converting_sids": set(),
        "organic_vids": set(),
        "sources": collections.Counter(),
        "downloads": collections.Counter(),
        "mw_clicks": collections.Counter(),
        "pdfs": collections.Counter(),
    }


def _finalize_bucket(acc: Dict[str, Any], *, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    uv = len(acc["vids"])
    nv = len(acc["new_vids"])
    sessions = len(acc["sids"])
    pvs = acc["pageviews"]
    dl_3mf = acc["direct_3mf_downloads"]
    dl_other = acc["other_file_downloads"]
    dl_total = dl_3mf + dl_other
    mw = acc["makerworld_outbound_clicks"]
    pdfs = acc["pdf_guide_opens"]
    total_conv_events = dl_total + mw + pdfs
    conv_vids = len(acc["converting_vids"])
    conv_sids = len(acc["converting_sids"])

    conv_rate = round((conv_vids / uv) * 100.0, 2) if uv > 0 else 0.0
    sess_conv_rate = round((conv_sids / sessions) * 100.0, 2) if sessions > 0 else 0.0
    organic_uv = len(acc["organic_vids"])
    organic_share = round((organic_uv / uv) * 100.0, 2) if uv > 0 else 0.0

    row: Dict[str, Any] = {
        # Delivery metrics (strictly separate from conversion)
        "unique_visitors": uv,
        "new_visitors": nv,
        "returning_visitors": max(0, uv - nv),
        "sessions": sessions,
        "pageviews": pvs,
        "organic_search_visitors": organic_uv,
        "organic_search_share_pct": organic_share,
        # Conversion metrics (strictly separate from delivery)
        "direct_3mf_downloads": dl_3mf,
        "other_file_downloads": dl_other,
        "total_direct_downloads": dl_total,
        "makerworld_outbound_clicks": mw,
        "pdf_guide_opens": pdfs,
        "total_conversion_events": total_conv_events,
        "converting_visitors": conv_vids,
        "converting_sessions": conv_sids,
        "conversion_rate_pct": conv_rate,
        "session_conversion_rate_pct": sess_conv_rate,
        # Explicit separated view per CosplayDad3D_Lessons_Learned.md
        "delivery": {
            "unique_visitors": uv,
            "new_visitors": nv,
            "sessions": sessions,
            "pageviews": pvs,
        },
        "conversion": {
            "direct_3mf_downloads": dl_3mf,
            "other_file_downloads": dl_other,
            "total_direct_downloads": dl_total,
            "makerworld_outbound_clicks": mw,
            "pdf_guide_opens": pdfs,
            "converting_visitors": conv_vids,
            "conversion_rate_pct": conv_rate,
        },
        "top_sources": acc["sources"].most_common(6),
        "top_downloads": acc["downloads"].most_common(6),
        "top_mw_clicks": acc["mw_clicks"].most_common(6),
        "top_pdfs": acc["pdfs"].most_common(6),
    }
    if extra:
        row.update(extra)
    return row


def compute_seo_funnel(
    events: Iterable[Mapping[str, Any]],
    *,
    include_known_pages: bool = False,
) -> Dict[str, Any]:
    """
    Compute full SEO delivery & conversion funnel from Firestore analytics rows
    (same schema as `site_analytics.fetch_events`, plus optional v2 SEO fields).

    - Excludes synthetic `test_*` visitor IDs (matching `site_analytics.py`).
    - Reconstructs each session's landing page & acquisition source chronologically
      so multi-page journeys (e.g. Google -> `/rei/` -> `/` -> `click_mw`) are
      attributed to the true SEO landing page and acquisition source.
    - Strictly separates Delivery (`unique_visitors`, `sessions`, `pageviews`)
      from Conversion (`direct_3mf_downloads`, `makerworld_outbound_clicks`,
      `pdf_guide_opens`, `conversion_rate_pct`).
    """
    clean_events = [
        e for e in events if not str(e.get("vid") or "").startswith("test_")
    ]

    # Sort chronologically so first pageview per session is deterministic
    clean_events.sort(key=lambda e: (str(e.get("ts") or ""), str(e.get("day") or ""), str(e.get("id") or "")))

    # Pass 1: Determine session-level landing_path, canonical source, and UTM tuple
    session_landing: Dict[str, str] = {}
    session_source: Dict[str, str] = {}
    session_utm: Dict[str, Tuple[str, str, str, str]] = {}

    for e in clean_events:
        vid = str(e.get("vid") or "")
        sid = str(e.get("sid") or vid or f"anon_{id(e)}")
        ev = str(e.get("event") or "")
        src, utm_s, utm_m, utm_c, utm_ct, explicit_lp = _extract_event_attribution(e)
        path_canon = canonicalize_landing_path(explicit_lp or str(e.get("path") or "/"))

        if sid not in session_landing:
            if ev == "pageview" or explicit_lp:
                session_landing[sid] = path_canon
        if sid not in session_source or (session_source[sid] == "direct" and src != "direct"):
            session_source[sid] = src
        if (utm_s or utm_c) and sid not in session_utm:
            session_utm[sid] = (utm_s, utm_m, utm_c, utm_ct)

    # Fallback landing page for sessions that had conversion events without a pageview in window
    for e in clean_events:
        vid = str(e.get("vid") or "")
        sid = str(e.get("sid") or vid or f"anon_{id(e)}")
        if sid not in session_landing:
            session_landing[sid] = canonicalize_landing_path(str(e.get("path") or "/"))

    # Pass 2: Accumulate overall, by_landing_page, by_source, by_channel_group, by_campaign, matrix, daily_seo
    overall_acc = _new_bucket_acc()
    by_page_acc: Dict[str, Dict[str, Any]] = collections.defaultdict(_new_bucket_acc)
    by_source_acc: Dict[str, Dict[str, Any]] = collections.defaultdict(_new_bucket_acc)
    by_channel_acc: Dict[str, Dict[str, Any]] = collections.defaultdict(_new_bucket_acc)
    by_campaign_acc: Dict[Tuple[str, str, str, str], Dict[str, Any]] = collections.defaultdict(_new_bucket_acc)
    page_source_acc: Dict[Tuple[str, str], Dict[str, Any]] = collections.defaultdict(_new_bucket_acc)
    daily_acc: Dict[str, Dict[str, Any]] = collections.defaultdict(_new_bucket_acc)
    daily_organic_conv_vids: Dict[str, Set[str]] = collections.defaultdict(set)
    daily_organic_pvs: Dict[str, int] = collections.defaultdict(int)

    if include_known_pages:
        for kp in ("/", "/rei/", "/asuka/", "/rina/", "/caitlyn/", "/links.html"):
            _ = by_page_acc[kp]

    def _record_event(
        acc: Dict[str, Any],
        *,
        vid: str,
        sid: str,
        ev: str,
        target: str,
        src: str,
        is_new: bool,
    ) -> None:
        if vid:
            acc["vids"].add(vid)
            if src in ORGANIC_SEARCH_SOURCES:
                acc["organic_vids"].add(vid)
        if sid:
            acc["sids"].add(sid)

        if ev == "pageview":
            acc["pageviews"] += 1
            if is_new and vid:
                acc["new_vids"].add(vid)
            acc["sources"][src] += 1
        elif ev == "download":
            if _is_3mf_download(target):
                acc["direct_3mf_downloads"] += 1
            else:
                acc["other_file_downloads"] += 1
            if target:
                acc["downloads"][target] += 1
            if vid:
                acc["converting_vids"].add(vid)
            if sid:
                acc["converting_sids"].add(sid)
        elif ev == "click_mw":
            acc["makerworld_outbound_clicks"] += 1
            if target:
                acc["mw_clicks"][target] += 1
            if vid:
                acc["converting_vids"].add(vid)
            if sid:
                acc["converting_sids"].add(sid)
        elif ev == "open_pdf":
            acc["pdf_guide_opens"] += 1
            if target:
                acc["pdfs"][target] += 1
            if vid:
                acc["converting_vids"].add(vid)
            if sid:
                acc["converting_sids"].add(sid)

    for e in clean_events:
        vid = str(e.get("vid") or "")
        sid = str(e.get("sid") or vid or f"anon_{id(e)}")
        ev = str(e.get("event") or "")
        target = str(e.get("target") or "").strip()
        is_new = bool(e.get("is_new"))

        landing = session_landing[sid]
        src = session_source.get(sid, "direct")
        channel = CHANNEL_GROUP_MAP.get(src, "other_referral")
        utm_tuple = session_utm.get(sid)

        _record_event(overall_acc, vid=vid, sid=sid, ev=ev, target=target, src=src, is_new=is_new)
        _record_event(by_page_acc[landing], vid=vid, sid=sid, ev=ev, target=target, src=src, is_new=is_new)
        _record_event(by_source_acc[src], vid=vid, sid=sid, ev=ev, target=target, src=src, is_new=is_new)
        _record_event(by_channel_acc[channel], vid=vid, sid=sid, ev=ev, target=target, src=src, is_new=is_new)
        _record_event(page_source_acc[(landing, src)], vid=vid, sid=sid, ev=ev, target=target, src=src, is_new=is_new)

        day_str = str(e.get("day") or "")
        if not day_str and e.get("ts"):
            day_str = str(e.get("ts"))[:10]
        if day_str:
            _record_event(daily_acc[day_str], vid=vid, sid=sid, ev=ev, target=target, src=src, is_new=is_new)
            if src in ORGANIC_SEARCH_SOURCES:
                if ev == "pageview":
                    daily_organic_pvs[day_str] += 1
                elif ev in ("download", "click_mw", "open_pdf") and vid:
                    daily_organic_conv_vids[day_str].add(vid)

        if utm_tuple and utm_tuple[2]:
            camp_key = (src, utm_tuple[1] or "(unset)", utm_tuple[2], utm_tuple[3] or "")
            _record_event(by_campaign_acc[camp_key], vid=vid, sid=sid, ev=ev, target=target, src=src, is_new=is_new)

    by_landing_page = {
        lp: _finalize_bucket(acc, extra={"landing_path": lp})
        for lp, acc in sorted(
            by_page_acc.items(),
            key=lambda kv: (-len(kv[1]["vids"]), -kv[1]["pageviews"], kv[0]),
        )
    }

    by_source = {
        src: _finalize_bucket(
            acc,
            extra={
                "source": src,
                "channel_group": CHANNEL_GROUP_MAP.get(src, "other_referral"),
                "is_organic_search": src in ORGANIC_SEARCH_SOURCES,
            },
        )
        for src, acc in sorted(
            by_source_acc.items(),
            key=lambda kv: (-len(kv[1]["vids"]), -kv[1]["pageviews"], kv[0]),
        )
    }

    by_channel_group = {
        ch: _finalize_bucket(acc, extra={"channel_group": ch})
        for ch, acc in sorted(
            by_channel_acc.items(),
            key=lambda kv: (-len(kv[1]["vids"]), -kv[1]["pageviews"], kv[0]),
        )
    }

    by_campaign = [
        _finalize_bucket(
            acc,
            extra={
                "source": k[0],
                "utm_medium": k[1],
                "utm_campaign": k[2],
                "utm_content": k[3],
            },
        )
        for k, acc in sorted(
            by_campaign_acc.items(),
            key=lambda kv: (-len(kv[1]["converting_vids"]), -len(kv[1]["vids"]), kv[0]),
        )
    ]

    landing_page_by_source = [
        _finalize_bucket(
            acc,
            extra={
                "landing_path": k[0],
                "source": k[1],
                "channel_group": CHANNEL_GROUP_MAP.get(k[1], "other_referral"),
            },
        )
        for k, acc in sorted(
            page_source_acc.items(),
            key=lambda kv: (kv[0][0], -len(kv[1]["vids"]), kv[0][1]),
        )
    ]

    daily_seo: List[Dict[str, Any]] = []
    for day_str in sorted(daily_acc.keys(), reverse=True):
        d_fin = _finalize_bucket(daily_acc[day_str], extra={"day": day_str})
        org_uv = d_fin["organic_search_visitors"]
        d_fin["non_search_visitors"] = max(0, d_fin["unique_visitors"] - org_uv)
        d_fin["organic_search_pageviews"] = daily_organic_pvs.get(day_str, 0)
        d_fin["organic_converting_visitors"] = len(daily_organic_conv_vids.get(day_str, set()))
        daily_seo.append(d_fin)

    return {
        "site": SITE_ORIGIN,
        "raw_event_count": len(clean_events),
        "overall": _finalize_bucket(overall_acc),
        "by_landing_page": by_landing_page,
        "by_source": by_source,
        "by_channel_group": by_channel_group,
        "by_campaign": by_campaign,
        "landing_page_by_source": landing_page_by_source,
        "daily_seo": daily_seo,
    }


# ---------------------------------------------------------------------------
# 3. Firewall-Safe & IP-Safe Tracked UTM URL Builder (`build_tracked_url`)
# ---------------------------------------------------------------------------


def _assert_seo_text_safe(text: str, label: str) -> None:
    """Enforce VelvetCaliper firewall, personal name guard, PII guard, and IP red-list."""
    val = str(text or "")
    # Normalize snake_case / kebab-case UTM slugs so multi-word tokens like
    # "games_workshop" or "kevin-mckinney" or "velvet_caliper" cannot slip past.
    spaced = re.sub(r"[-_/+]+", " ", val)
    for variant in (val, spaced):
        for pat in VELVETCALIPER_FIREWALL_PATTERNS:
            if pat.search(variant):
                raise ValueError(f"VelvetCaliper/Nora firewall violation in {label}: {val!r}")
        for pat in PERSONAL_NAME_PATTERNS:
            if pat.search(variant):
                raise ValueError(f"Personal full name prohibited in public {label}: {val!r}")
    if _EMAIL_RE.search(val) or _IPV4_RE.search(val) or _LONG_DIGIT_RE.search(val):
        raise ValueError(f"PII-like token prohibited in {label}: {val!r}")
    low_variants = (val.lower(), spaced.lower())
    for banned in SEO_IP_REDLIST:
        pat = rf"(?<![a-z0-9]){re.escape(banned)}(?![a-z0-9])"
        if any(re.search(pat, lv) for lv in low_variants):
            raise ValueError(f"Forbidden IP token '{banned}' detected in {label}: {val!r}")


def _sanitize_utm_value(val: str, label: str, max_len: int = 64) -> str:
    raw = str(val or "").strip()
    if not raw:
        return ""
    _assert_seo_text_safe(raw, label)
    slug = re.sub(r"[\s/]+", "_", raw.lower())
    slug = re.sub(r"[^a-z0-9._-]", "", slug)
    slug = re.sub(r"_{2,}", "_", slug).strip("._-")
    if not slug:
        raise ValueError(f"Invalid empty/non-alphanumeric {label}: {val!r}")
    return slug[:max_len]


def build_tracked_url(
    base_url: str,
    *,
    utm_source: str,
    utm_medium: str,
    utm_campaign: str,
    utm_content: str = "",
    utm_term: str = "",
    preserve_existing_utm: bool = False,
) -> str:
    """
    Safely append normalized UTM campaign parameters without clobbering
    existing query parameters or `#fragments`.

    Enforces:
      - VelvetCaliper / Cults3D / Nora strict brand firewall
      - Zero personal full names
      - Zero PII tokens (emails, IPs, long numeric IDs)
      - Zero banned IP tokens (`BANNED_IP_TOKENS` + `TERRAIN_IP_REDLIST`)
      - Safe `http`/`https` schemes only (or site-relative `/path` resolved against `SITE_ORIGIN`)
    """
    raw_url = str(base_url or "").strip()
    if not raw_url:
        raise ValueError("base_url must not be empty")

    # Resolve root-relative paths against SITE_ORIGIN
    if raw_url.startswith("/"):
        raw_url = SITE_ORIGIN + raw_url

    parsed = urllib.parse.urlsplit(raw_url)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"base_url must be a valid http(s) URL or site-relative path: {base_url!r}")

    # Enforce VelvetCaliper firewall & personal name guard on destination URL
    for pat in VELVETCALIPER_FIREWALL_PATTERNS:
        if pat.search(raw_url):
            raise ValueError(f"VelvetCaliper/Nora firewall blocked destination URL: {base_url!r}")
    for pat in PERSONAL_NAME_PATTERNS:
        if pat.search(raw_url):
            raise ValueError(f"Personal name blocked in destination URL: {base_url!r}")

    clean_source = _sanitize_utm_value(utm_source, "utm_source", max_len=48)
    clean_medium = _sanitize_utm_value(utm_medium, "utm_medium", max_len=32)
    clean_campaign = _sanitize_utm_value(utm_campaign, "utm_campaign", max_len=64)
    clean_content = _sanitize_utm_value(utm_content, "utm_content", max_len=48) if utm_content else ""
    clean_term = _sanitize_utm_value(utm_term, "utm_term", max_len=64) if utm_term else ""

    if not clean_source or not clean_medium or not clean_campaign:
        raise ValueError("utm_source, utm_medium, and utm_campaign are all required")

    utm_keys = {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"}
    existing_pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    existing_utm = {k.lower(): v for k, v in existing_pairs if k.lower() in utm_keys}

    kept_pairs = [(k, v) for k, v in existing_pairs if k.lower() not in utm_keys]

    new_utm: List[Tuple[str, str]] = [
        ("utm_source", existing_utm["utm_source"] if (preserve_existing_utm and "utm_source" in existing_utm) else clean_source),
        ("utm_medium", existing_utm["utm_medium"] if (preserve_existing_utm and "utm_medium" in existing_utm) else clean_medium),
        ("utm_campaign", existing_utm["utm_campaign"] if (preserve_existing_utm and "utm_campaign" in existing_utm) else clean_campaign),
    ]
    if clean_content or (preserve_existing_utm and "utm_content" in existing_utm):
        new_utm.append(
            ("utm_content", existing_utm["utm_content"] if (preserve_existing_utm and "utm_content" in existing_utm) else clean_content)
        )
    if clean_term or (preserve_existing_utm and "utm_term" in existing_utm):
        new_utm.append(
            ("utm_term", existing_utm["utm_term"] if (preserve_existing_utm and "utm_term" in existing_utm) else clean_term)
        )

    all_pairs = kept_pairs + new_utm
    encoded_query = urllib.parse.urlencode(all_pairs, doseq=True)
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, encoded_query, parsed.fragment))


DEFAULT_CAMPAIGN_CHANNELS: Tuple[Tuple[str, str, str, str], ...] = (
    ("reddit_bambulab", "reddit", "social", "r_bambulab"),
    ("reddit_cosplayprops", "reddit", "social", "r_cosplayprops"),
    ("reddit_3dprinting", "reddit", "social", "r_3dprinting"),
    ("pinterest_pin", "pinterest", "pin", "vertical_pin"),
    ("youtube_desc", "youtube", "video", "description_link"),
    ("instagram_bio", "instagram", "social", "bio_link"),
    ("facebook_group", "facebook", "community", "build_post"),
    ("makerworld_desc", "makerworld", "referral", "listing_guide"),
)


def build_campaign_kit(
    base_url: str,
    model_code: str,
    *,
    brand: str = "cosplaydad",
    campaign_suffix: str = "launch",
    channels: Optional[Sequence[Tuple[str, str, str, str]]] = None,
) -> Dict[str, str]:
    """
    Generate a full multi-channel set of firewall-safe & IP-safe tracked UTM URLs
    for a CosplayDad3D or GrimDad release.

    Every generated URL is validated by `build_tracked_url` (zero VelvetCaliper leaks,
    zero banned IP tokens, zero personal full names, zero PII).
    """
    clean_code = _sanitize_utm_value(model_code, "model_code", max_len=32)
    clean_suffix = _sanitize_utm_value(campaign_suffix, "campaign_suffix", max_len=24) if campaign_suffix else ""
    brand_low = str(brand or "cosplaydad").strip().lower()
    prefix = "grimdad_" if brand_low == "grimdad" else ""
    campaign = f"{prefix}{clean_code}_{clean_suffix}".strip("_")[:64]

    kit: Dict[str, str] = {}
    for key, src, med, content in (channels or DEFAULT_CAMPAIGN_CHANNELS):
        kit[key] = build_tracked_url(
            base_url,
            utm_source=src,
            utm_medium=med,
            utm_campaign=campaign,
            utm_content=content,
        )
    return kit


# ---------------------------------------------------------------------------
# 4. Google Search Console CSV Importer & Funnel Joiner
# ---------------------------------------------------------------------------


def _parse_gsc_int(raw: Any) -> int:
    s = str(raw or "").strip().replace(",", "").replace(" ", "")
    if not s or s in ("-", "--", "N/A", "n/a"):
        return 0
    return int(round(float(s)))


def _parse_gsc_pct(raw: Any) -> float:
    s = str(raw or "").strip().replace(",", "").replace(" ", "")
    if not s or s in ("-", "--", "N/A", "n/a"):
        return 0.0
    if s.endswith("%"):
        return round(float(s[:-1]), 4)
    val = float(s)
    # If caller passed raw decimal fraction like 0.042 without '%', keep heuristic safe:
    # GSC CSVs always export "4.2%" with '%'; raw floats <= 1.0 with >2 decimals could be ratio
    if 0.0 < val <= 1.0 and "." in s and len(s.split(".")[1]) >= 3:
        return round(val * 100.0, 4)
    return round(val, 4)


def _parse_gsc_float(raw: Any) -> float:
    s = str(raw or "").strip().replace(",", "").replace(" ", "")
    if not s or s in ("-", "--", "N/A", "n/a"):
        return 0.0
    return round(float(s), 2)


def _read_text_auto_encoding(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig", errors="replace")


def import_gsc_csv(
    source: Path | str,
    *,
    kind: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Parse an official Google Search Console `Queries.csv` or `Pages.csv` export
    (accepts a `Path` to a CSV file OR raw CSV text).

    Handles:
      - UTF-8 BOM (`utf-8-sig`) and UTF-16 exports
      - `%` CTR strings (`"4.2%"`, `"0.85%"`, `"0%"`)
      - Comma-separated counts (`"1,240"`)
      - Decimal positions (`"6.4"`)
      - Automatic path canonicalization & deduplication for `Pages.csv`
        (impression-weighted average position + recomputed CTR!)
    """
    if isinstance(source, Path) or (
        isinstance(source, str)
        and "\n" not in source
        and "\r" not in source
        and Path(source).is_file()
    ):
        text = _read_text_auto_encoding(Path(source))
        source_name = Path(source).name
    else:
        text = str(source).lstrip("\ufeff")
        source_name = "<inline_csv>"

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError(f"Empty or malformed GSC CSV: {source_name}")

    # Normalize header map (strip BOM / whitespace / case)
    norm_headers: Dict[str, str] = {}
    for h in reader.fieldnames:
        if h is None:
            continue
        clean_h = h.lstrip("\ufeff").strip().lower()
        norm_headers[clean_h] = h

    def _find_col(candidates: Sequence[str]) -> Optional[str]:
        for c in candidates:
            if c in norm_headers:
                return norm_headers[c]
        return None

    clicks_col = _find_col(("clicks", "click"))
    impr_col = _find_col(("impressions", "impression"))
    ctr_col = _find_col(("ctr", "click-through rate", "click through rate"))
    pos_col = _find_col(("position", "average position", "avg. position", "avg position"))

    query_col = _find_col(("top queries", "query", "queries", "search query"))
    page_col = _find_col(("top pages", "page", "pages", "url", "landing page"))

    if not clicks_col or not impr_col:
        raise ValueError(
            f"GSC CSV missing required Clicks/Impressions columns in {source_name}: {reader.fieldnames}"
        )

    detected_kind = kind
    if not detected_kind:
        if page_col and not query_col:
            detected_kind = "pages"
        elif query_col and not page_col:
            detected_kind = "queries"
        elif "page" in source_name.lower():
            detected_kind = "pages"
        else:
            detected_kind = "queries"

    dim_col = page_col if detected_kind == "pages" else query_col
    if not dim_col:
        # Fallback to first non-metric column
        metric_cols = {clicks_col, impr_col, ctr_col, pos_col}
        for h in reader.fieldnames:
            if h not in metric_cols:
                dim_col = h
                break
    if not dim_col:
        raise ValueError(f"GSC CSV missing dimension column in {source_name}")

    # Aggregate duplicates (especially trailing-slash / http vs https / UTM URL variants in Pages.csv)
    agg: Dict[str, Dict[str, Any]] = {}
    raw_row_count = 0

    for raw_row in reader:
        raw_dim = str(raw_row.get(dim_col) or "").strip()
        if not raw_dim:
            continue
        raw_row_count += 1
        clicks = _parse_gsc_int(raw_row.get(clicks_col))
        impressions = _parse_gsc_int(raw_row.get(impr_col))
        ctr_pct = _parse_gsc_pct(raw_row.get(ctr_col)) if ctr_col else (
            round((clicks / impressions) * 100.0, 2) if impressions > 0 else 0.0
        )
        pos = _parse_gsc_float(raw_row.get(pos_col)) if pos_col else 0.0

        if detected_kind == "pages":
            key = canonicalize_landing_path(raw_dim)
        else:
            key = re.sub(r"\s+", " ", raw_dim).strip().lower()

        if key not in agg:
            agg[key] = {
                "dimension": key,
                "raw_dimension": raw_dim,
                "clicks": clicks,
                "impressions": impressions,
                "weighted_pos_num": pos * max(impressions, 1),
                "weighted_pos_den": max(impressions, 1),
                "reported_ctr_pct": ctr_pct,
                "merged_variants": 1,
            }
        else:
            cur = agg[key]
            cur["clicks"] += clicks
            cur["impressions"] += impressions
            cur["weighted_pos_num"] += pos * max(impressions, 1)
            cur["weighted_pos_den"] += max(impressions, 1)
            cur["merged_variants"] += 1

    rows: List[Dict[str, Any]] = []
    total_clicks = 0
    total_impressions = 0
    weighted_pos_num = 0.0
    weighted_pos_den = 0

    for item in agg.values():
        impr = item["impressions"]
        clk = item["clicks"]
        if item["merged_variants"] == 1 and impr > 0 and abs(item["reported_ctr_pct"] - (clk / impr) * 100.0) <= 0.15:
            ctr = round(item["reported_ctr_pct"], 2)
        else:
            ctr = round((clk / impr) * 100.0, 2) if impr > 0 else 0.0
        pos = round(item["weighted_pos_num"] / item["weighted_pos_den"], 2) if item["weighted_pos_den"] > 0 else 0.0

        rows.append(
            {
                "dimension": item["dimension"],
                "raw_dimension": item["raw_dimension"],
                "clicks": clk,
                "impressions": impr,
                "ctr_pct": ctr,
                "position": pos,
                "row_type": "page" if detected_kind == "pages" else "query",
                "merged_variants": item["merged_variants"],
            }
        )
        total_clicks += clk
        total_impressions += impr
        weighted_pos_num += pos * max(impr, 1)
        weighted_pos_den += max(impr, 1)

    rows.sort(key=lambda r: (-r["clicks"], -r["impressions"], r["dimension"]))

    return {
        "kind": detected_kind,
        "source_name": source_name,
        "raw_row_count": raw_row_count,
        "unique_row_count": len(rows),
        "totals": {
            "clicks": total_clicks,
            "impressions": total_impressions,
            "ctr_pct": round((total_clicks / total_impressions) * 100.0, 2) if total_impressions > 0 else 0.0,
            "avg_position": round(weighted_pos_num / weighted_pos_den, 2) if weighted_pos_den > 0 else 0.0,
        },
        "rows": rows,
    }


def import_gsc_export(path: Path | str) -> Dict[str, Any]:
    """
    1-Click Google Search Console importer accepting:
      - An official GSC `.zip` bundle (auto-extracting `Pages.csv` & `Queries.csv`)
      - A directory containing `Pages.csv` and/or `Queries.csv`
      - A single `.csv` file (auto-detected as `pages` or `queries`)
    Strictly read-only on disk.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"GSC export path not found: {p}")

    out: Dict[str, Any] = {"source_path": str(p), "pages": None, "queries": None}

    if p.is_file() and p.suffix.lower() == ".zip":
        with zipfile.ZipFile(p, "r") as zf:
            for member in sorted(zf.namelist()):
                base = Path(member).name.lower()
                if not base.endswith(".csv"):
                    continue
                raw_bytes = zf.read(member)
                text = (
                    raw_bytes.decode("utf-16")
                    if (raw_bytes.startswith(b"\xff\xfe") or raw_bytes.startswith(b"\xfe\xff"))
                    else raw_bytes.decode("utf-8-sig", errors="replace")
                )
                if "page" in base and out["pages"] is None:
                    out["pages"] = import_gsc_csv(text, kind="pages")
                    out["pages"]["source_name"] = f"{p.name}!{member}"
                elif "quer" in base and out["queries"] is None:
                    out["queries"] = import_gsc_csv(text, kind="queries")
                    out["queries"]["source_name"] = f"{p.name}!{member}"
        return out

    if p.is_dir():
        for child in sorted(p.glob("*.csv")):
            low = child.name.lower()
            if "page" in low and out["pages"] is None:
                out["pages"] = import_gsc_csv(child, kind="pages")
            elif "quer" in low and out["queries"] is None:
                out["queries"] = import_gsc_csv(child, kind="queries")
        return out

    parsed = import_gsc_csv(p)
    out[parsed["kind"]] = parsed
    return out


_GENERIC_STOPWORDS: Set[str] = {
    "free", "3d", "print", "printable", "stl", "3mf", "file", "files", "model",
    "models", "cosplay", "prop", "props", "bambu", "ams", "for", "and", "the",
    "with", "kit", "full", "scale", "pair", "multi", "color", "multicolor",
    "anime", "game", "zero", "supports", "no", "diy",
}


def cluster_queries_to_models(
    gsc_queries: Mapping[str, Any],
    models_catalog: Path | str | Mapping[str, Any],
) -> Dict[str, Any]:
    """
    Map Google Search Console search queries to direct-hosted models in
    `pwa_public/models_catalog.json` (+ GrimDad tabletop cluster), rolling up
    impressions/clicks/CTR/avg_pos per model and flagging unmatched demand queries.
    """
    if isinstance(models_catalog, Mapping):
        cat_data = dict(models_catalog)
    else:
        cat_data = json.loads(Path(models_catalog).read_text(encoding="utf-8"))

    model_specs: List[Dict[str, Any]] = []
    for m in cat_data.get("models", []):
        slug = str(m.get("slug") or "").strip().lower()
        code = str(m.get("code") or "").strip().lower()
        url = canonicalize_landing_path(m.get("url") or f"/{slug}/")
        phrases: Set[str] = set()
        tokens: Set[str] = set()
        for field_val in (slug, code, m.get("short_title", ""), m.get("franchise", "")):
            fv = str(field_val or "").strip().lower()
            if fv:
                phrases.add(fv)
                for tok in re.findall(r"[a-z0-9]+", fv):
                    if len(tok) >= 3 and tok not in _GENERIC_STOPWORDS:
                        tokens.add(tok)
        for tag in m.get("tags", []):
            tv = str(tag or "").strip().lower()
            if tv and tv not in _GENERIC_STOPWORDS:
                phrases.add(tv)
                for tok in re.findall(r"[a-z0-9]+", tv):
                    if len(tok) >= 3 and tok not in _GENERIC_STOPWORDS:
                        tokens.add(tok)
        model_specs.append(
            {
                "id": m.get("id", slug),
                "code": m.get("code", ""),
                "slug": slug,
                "landing_path": url,
                "short_title": m.get("short_title", slug),
                "phrases": phrases,
                "tokens": tokens,
                "clicks": 0,
                "impressions": 0,
                "wpos_num": 0.0,
                "wpos_den": 0,
                "queries": [],
            }
        )

    # Also track GrimDad tabletop intent cluster
    grimdad_cluster: Dict[str, Any] = {
        "id": "grimdad-tabletop",
        "code": "MW_5XX",
        "slug": "grimdad",
        "landing_path": "/links.html",
        "short_title": "GrimDad 28-32mm Tabletop Terrain & Bases",
        "phrases": {"grimdad", "miniature bases", "wargame terrain", "28mm terrain", "32mm terrain"},
        "tokens": {"grimdad", "miniature", "terrain", "wargame", "tabletop", "ruins", "28mm", "32mm"},
        "clicks": 0,
        "impressions": 0,
        "wpos_num": 0.0,
        "wpos_den": 0,
        "queries": [],
    }
    all_specs = model_specs + [grimdad_cluster]
    unmatched: List[Dict[str, Any]] = []

    for qr in gsc_queries.get("rows", []):
        qtext = str(qr.get("dimension") or "").strip().lower()
        qtoks = set(re.findall(r"[a-z0-9]+", qtext)) - _GENERIC_STOPWORDS
        best_spec = None
        best_score = 0

        for spec in all_specs:
            sc = 0
            if spec["slug"] and spec["slug"] in qtoks:
                sc += 5
            if spec["code"] and spec["code"].lower() in qtext:
                sc += 5
            for ph in spec["phrases"]:
                if len(ph) >= 4 and ph in qtext:
                    sc += 3
            overlap = qtoks & spec["tokens"]
            sc += len(overlap) * 2
            if sc > best_score:
                best_score = sc
                best_spec = spec

        if best_spec is not None and best_score >= 3:
            impr = int(qr.get("impressions", 0) or 0)
            clk = int(qr.get("clicks", 0) or 0)
            pos = float(qr.get("position", 0.0) or 0.0)
            best_spec["clicks"] += clk
            best_spec["impressions"] += impr
            best_spec["wpos_num"] += pos * max(impr, 1)
            best_spec["wpos_den"] += max(impr, 1)
            best_spec["queries"].append(
                {
                    "query": qtext,
                    "clicks": clk,
                    "impressions": impr,
                    "ctr_pct": float(qr.get("ctr_pct", 0.0) or 0.0),
                    "position": pos,
                }
            )
        else:
            unmatched.append(
                {
                    "query": qtext,
                    "clicks": int(qr.get("clicks", 0) or 0),
                    "impressions": int(qr.get("impressions", 0) or 0),
                    "ctr_pct": float(qr.get("ctr_pct", 0.0) or 0.0),
                    "position": float(qr.get("position", 0.0) or 0.0),
                }
            )

    by_model: List[Dict[str, Any]] = []
    for spec in all_specs:
        impr = spec["impressions"]
        clk = spec["clicks"]
        by_model.append(
            {
                "id": spec["id"],
                "code": spec["code"],
                "slug": spec["slug"],
                "landing_path": spec["landing_path"],
                "short_title": spec["short_title"],
                "clicks": clk,
                "impressions": impr,
                "ctr_pct": round((clk / impr) * 100.0, 2) if impr > 0 else 0.0,
                "avg_position": round(spec["wpos_num"] / spec["wpos_den"], 2) if spec["wpos_den"] > 0 else 0.0,
                "query_count": len(spec["queries"]),
                "queries": sorted(spec["queries"], key=lambda r: (-r["impressions"], -r["clicks"])),
            }
        )

    by_model.sort(key=lambda r: (-r["impressions"], -r["clicks"], r["slug"]))
    unmatched.sort(key=lambda r: (-r["impressions"], -r["clicks"], r["query"]))
    return {
        "by_model": by_model,
        "unmatched_queries": unmatched,
    }


def _expected_ctr_for_position(position: float) -> float:
    """Empirical organic search CTR benchmark curve (%) by average SERP position."""
    if position <= 0:
        return 5.0
    if position <= 1.5:
        return 24.0
    if position <= 2.5:
        return 14.0
    if position <= 3.5:
        return 9.5
    if position <= 5.5:
        return 6.0
    if position <= 8.5:
        return 3.8
    if position <= 12.0:
        return 2.2
    return 1.2


def merge_gsc_with_funnel(
    funnel: Mapping[str, Any],
    *,
    gsc_pages: Optional[Mapping[str, Any]] = None,
    gsc_queries: Optional[Mapping[str, Any]] = None,
    min_impressions_opp: int = 100,
    low_ctr_threshold_pct: float = 3.0,
    high_ctr_threshold_pct: float = 5.0,
    high_conv_threshold_pct: float = 15.0,
) -> Dict[str, Any]:
    """
    Join Google Search Console `Pages.csv` and `Queries.csv` imports against
    on-site Firestore landing-page conversion funnel metrics to identify:
      - `page_scoreboard`: unified per-page GSC delivery + on-site delivery + on-site conversion
      - `title_rewrite_opportunities`: High Impressions / Low CTR pages & queries
      - `winning_pages`: High CTR / High Conversion pages to amplify
      - `conversion_leak_pages`: High search clicks but weak on-site download/click conversion
      - `untracked_gsc_pages`: GSC pages getting traffic with 0 Firestore analytics events
    """
    funnel_pages: Dict[str, Dict[str, Any]] = dict(funnel.get("by_landing_page") or {})
    gsc_page_rows: Dict[str, Dict[str, Any]] = {}
    if gsc_pages and gsc_pages.get("rows"):
        for r in gsc_pages["rows"]:
            lp = canonicalize_landing_path(r.get("dimension") or r.get("raw_dimension"))
            gsc_page_rows[lp] = r

    all_paths = sorted(set(funnel_pages.keys()) | set(gsc_page_rows.keys()))
    page_scoreboard: List[Dict[str, Any]] = []
    title_rewrite_pages: List[Dict[str, Any]] = []
    winning_pages: List[Dict[str, Any]] = []
    conversion_leak_pages: List[Dict[str, Any]] = []
    untracked_gsc_pages: List[Dict[str, Any]] = []

    for lp in all_paths:
        fp = funnel_pages.get(lp) or {}
        gp = gsc_page_rows.get(lp) or {}

        gsc_impr = int(gp.get("impressions", 0) or 0)
        gsc_clicks = int(gp.get("clicks", 0) or 0)
        gsc_ctr = float(gp.get("ctr_pct", 0.0) or 0.0)
        gsc_pos = float(gp.get("position", 0.0) or 0.0)

        uv = int(fp.get("unique_visitors", 0) or 0)
        pvs = int(fp.get("pageviews", 0) or 0)
        dl_3mf = int(fp.get("direct_3mf_downloads", 0) or 0)
        dl_other = int(fp.get("other_file_downloads", 0) or 0)
        mw_clicks = int(fp.get("makerworld_outbound_clicks", 0) or 0)
        pdf_opens = int(fp.get("pdf_guide_opens", 0) or 0)
        conv_vids = int(fp.get("converting_visitors", 0) or 0)
        conv_rate = float(fp.get("conversion_rate_pct", 0.0) or 0.0)

        expected_ctr = _expected_ctr_for_position(gsc_pos) if gsc_impr > 0 else 0.0
        missed_clicks_est = (
            round(max(0.0, gsc_impr * (max(expected_ctr, low_ctr_threshold_pct) - gsc_ctr) / 100.0), 1)
            if gsc_impr > 0
            else 0.0
        )
        impr_to_conv_pct = round((conv_vids / gsc_impr) * 100.0, 3) if gsc_impr > 0 else 0.0

        row = {
            "landing_path": lp,
            # GSC Search Delivery
            "gsc_impressions": gsc_impr,
            "gsc_clicks": gsc_clicks,
            "gsc_ctr_pct": gsc_ctr,
            "gsc_position": gsc_pos,
            # On-site Delivery
            "unique_visitors": uv,
            "pageviews": pvs,
            # On-site Conversion
            "direct_3mf_downloads": dl_3mf,
            "other_file_downloads": dl_other,
            "makerworld_outbound_clicks": mw_clicks,
            "pdf_guide_opens": pdf_opens,
            "converting_visitors": conv_vids,
            "conversion_rate_pct": conv_rate,
            # Joined Diagnostics
            "expected_ctr_pct": expected_ctr,
            "est_missed_clicks": missed_clicks_est,
            "impressions_to_conversion_pct": impr_to_conv_pct,
        }
        page_scoreboard.append(row)

        if gsc_impr >= min_impressions_opp and gsc_ctr < low_ctr_threshold_pct:
            title_rewrite_pages.append(
                {
                    "type": "page",
                    "target": lp,
                    "impressions": gsc_impr,
                    "clicks": gsc_clicks,
                    "ctr_pct": gsc_ctr,
                    "position": gsc_pos,
                    "est_missed_clicks": missed_clicks_est,
                    "conversion_rate_pct": conv_rate,
                    "action": (
                        "Rewrite <title> & meta description (lead with searchable prop + scale + 'Free .3MF') "
                        "to lift CTR toward position benchmark."
                    ),
                }
            )

        if gsc_impr >= 20 and gsc_ctr >= high_ctr_threshold_pct and conv_rate >= high_conv_threshold_pct and conv_vids >= 1:
            winning_pages.append(
                {
                    "landing_path": lp,
                    "gsc_impressions": gsc_impr,
                    "gsc_clicks": gsc_clicks,
                    "gsc_ctr_pct": gsc_ctr,
                    "gsc_position": gsc_pos,
                    "unique_visitors": uv,
                    "direct_3mf_downloads": dl_3mf,
                    "makerworld_outbound_clicks": mw_clicks,
                    "pdf_guide_opens": pdf_opens,
                    "conversion_rate_pct": conv_rate,
                    "action": "Proven SEO winner — amplify via Pinterest pins, Reddit build posts, and internal cross-links.",
                }
            )

        if gsc_clicks >= 20 and uv >= 10 and conv_rate < 5.0:
            conversion_leak_pages.append(
                {
                    "landing_path": lp,
                    "gsc_clicks": gsc_clicks,
                    "unique_visitors": uv,
                    "conversion_rate_pct": conv_rate,
                    "action": "High search arrival but low conversion — inspect above-the-fold download CTA & real print photos.",
                }
            )

        if gsc_clicks >= 5 and pvs == 0:
            untracked_gsc_pages.append(
                {
                    "landing_path": lp,
                    "gsc_clicks": gsc_clicks,
                    "gsc_impressions": gsc_impr,
                    "action": "Receiving Google Search clicks with 0 site telemetry events — verify /analytics.js is loaded.",
                }
            )

    # Query-level opportunities (High Impressions / Low CTR) & top winning queries
    title_rewrite_queries: List[Dict[str, Any]] = []
    top_queries: List[Dict[str, Any]] = []
    if gsc_queries and gsc_queries.get("rows"):
        for qr in gsc_queries["rows"]:
            impr = int(qr.get("impressions", 0) or 0)
            clk = int(qr.get("clicks", 0) or 0)
            ctr = float(qr.get("ctr_pct", 0.0) or 0.0)
            pos = float(qr.get("position", 0.0) or 0.0)
            exp_ctr = _expected_ctr_for_position(pos)
            missed = round(max(0.0, impr * (max(exp_ctr, low_ctr_threshold_pct) - ctr) / 100.0), 1)

            top_queries.append(
                {
                    "query": qr["dimension"],
                    "clicks": clk,
                    "impressions": impr,
                    "ctr_pct": ctr,
                    "position": pos,
                }
            )
            if impr >= min_impressions_opp and ctr < low_ctr_threshold_pct:
                title_rewrite_queries.append(
                    {
                        "type": "query",
                        "target": qr["dimension"],
                        "impressions": impr,
                        "clicks": clk,
                        "ctr_pct": ctr,
                        "position": pos,
                        "est_missed_clicks": missed,
                        "action": (
                            f"Add exact query intent '{qr['dimension']}' to page <title>/H1/meta description "
                            f"(pos {pos:.1f}, CTR {ctr:.2f}% vs {exp_ctr:.1f}% benchmark)."
                        ),
                    }
                )

    page_scoreboard.sort(key=lambda r: (-r["gsc_clicks"], -r["unique_visitors"], r["landing_path"]))
    title_rewrite_opportunities = sorted(
        title_rewrite_pages + title_rewrite_queries,
        key=lambda r: (-r["est_missed_clicks"], -r["impressions"], r["target"]),
    )
    winning_pages.sort(key=lambda r: (-r["conversion_rate_pct"], -r["gsc_ctr_pct"], -r["gsc_clicks"]))

    return {
        "gsc_pages_totals": (gsc_pages or {}).get("totals") or {},
        "gsc_queries_totals": (gsc_queries or {}).get("totals") or {},
        "page_scoreboard": page_scoreboard,
        "title_rewrite_opportunities": title_rewrite_opportunities,
        "winning_pages": winning_pages,
        "conversion_leak_pages": conversion_leak_pages,
        "untracked_gsc_pages": untracked_gsc_pages,
        "top_queries": top_queries[:25],
    }


# ---------------------------------------------------------------------------
# 5. CLI & Markdown Report Renderers (`cd3d analytics --seo` / `cd3d seo telemetry`)
# ---------------------------------------------------------------------------


def format_seo_report_cli(
    funnel: Mapping[str, Any],
    merged_gsc: Optional[Mapping[str, Any]] = None,
    *,
    query_clusters: Optional[Mapping[str, Any]] = None,
    window_label: str = "Last 30 Days",
) -> str:
    """Format a compact terminal report matching `site_analytics.format_report` style."""
    ov = funnel["overall"]
    lines: List[str] = [
        "=" * 76,
        f"  @CosplayDad3D + GrimDad SEO Telemetry Report — {window_label}",
        "=" * 76,
        "  [DELIVERY — Views & Reach]",
        f"    Unique Visitors : {ov['unique_visitors']} ({ov['new_visitors']} new, {ov['returning_visitors']} returning)",
        f"    Sessions / Views: {ov['sessions']} sessions | {ov['pageviews']} pageviews",
        f"    Organic Search  : {ov['organic_search_visitors']} visitors ({ov['organic_search_share_pct']:.1f}% of total)",
        "  [CONVERSION — Downloads, MakerWorld Clicks & PDF Guides]",
        f"    Direct .3MF DLs : {ov['direct_3mf_downloads']} (+ {ov['other_file_downloads']} other files = {ov['total_direct_downloads']} total)",
        f"    MW Outbound     : {ov['makerworld_outbound_clicks']} clicks | PDF Guides: {ov['pdf_guide_opens']} opens",
        f"    Conversion Rate : {ov['conversion_rate_pct']:.2f}% of visitors ({ov['converting_visitors']}/{ov['unique_visitors']}) | "
        f"{ov['session_conversion_rate_pct']:.2f}% of sessions",
    ]

    by_page = funnel.get("by_landing_page") or {}
    if by_page:
        lines.append("\n  Landing-Page Funnel (Delivery | Conversion):")
        lines.append(
            f"    {'Landing Page':<16} {'UV':>5} {'Views':>6} | {'3MF':>4} {'MW':>4} {'PDF':>4} {'Conv%':>7}"
        )
        for lp, m in by_page.items():
            lines.append(
                f"    {lp:<16} {m['unique_visitors']:>5} {m['pageviews']:>6} | "
                f"{m['direct_3mf_downloads']:>4} {m['makerworld_outbound_clicks']:>4} "
                f"{m['pdf_guide_opens']:>4} {m['conversion_rate_pct']:>6.1f}%"
            )

    by_src = funnel.get("by_source") or {}
    if by_src:
        lines.append("\n  Traffic Sources (17-Bucket Canonical Attribution — Delivery | Conversion):")
        lines.append(
            f"    {'Source':<22} {'UV':>5} {'Views':>6} | {'3MF':>4} {'MW':>4} {'PDF':>4} {'Conv%':>7}"
        )
        for src, m in by_src.items():
            lines.append(
                f"    {src:<22} {m['unique_visitors']:>5} {m['pageviews']:>6} | "
                f"{m['direct_3mf_downloads']:>4} {m['makerworld_outbound_clicks']:>4} "
                f"{m['pdf_guide_opens']:>4} {m['conversion_rate_pct']:>6.1f}%"
            )

    campaigns = funnel.get("by_campaign") or []
    if campaigns:
        lines.append("\n  UTM Campaigns (Delivery | Conversion):")
        for c in campaigns[:10]:
            lines.append(
                f"    - {c['source']} / {c['utm_medium']} / {c['utm_campaign']:<24} "
                f"UV={c['unique_visitors']} Views={c['pageviews']} | "
                f"3MF={c['direct_3mf_downloads']} MW={c['makerworld_outbound_clicks']} "
                f"Conv={c['conversion_rate_pct']:.1f}%"
            )

    if merged_gsc:
        opps = merged_gsc.get("title_rewrite_opportunities") or []
        wins = merged_gsc.get("winning_pages") or []
        leaks = merged_gsc.get("conversion_leak_pages") or []
        untracked = merged_gsc.get("untracked_gsc_pages") or []

        lines.append("\n" + "-" * 76)
        lines.append("  Google Search Console x On-Site Funnel Join:")
        if opps:
            lines.append("  [HIGH IMPRESSIONS / LOW CTR — Title Rewrite Opportunities]")
            for o in opps[:8]:
                lines.append(
                    f"    * [{o['type'].upper()}] {o['target']:<36} "
                    f"impr={o['impressions']} clk={o['clicks']} CTR={o['ctr_pct']:.2f}% pos={o['position']:.1f} "
                    f"(+{o['est_missed_clicks']:.0f} est clicks)"
                )
        if wins:
            lines.append("  [HIGH CTR / HIGH CONVERSION — Proven SEO Winners]")
            for w in wins[:8]:
                lines.append(
                    f"    + {w['landing_path']:<18} CTR={w['gsc_ctr_pct']:.2f}% pos={w['gsc_position']:.1f} | "
                    f"Conv={w['conversion_rate_pct']:.1f}% (3MF={w['direct_3mf_downloads']}, MW={w['makerworld_outbound_clicks']})"
                )
        if leaks:
            lines.append("  [HIGH SEARCH CLICKS / LOW CONVERSION — Page UX Leaks]")
            for lk in leaks[:5]:
                lines.append(
                    f"    ! {lk['landing_path']:<18} gsc_clicks={lk['gsc_clicks']} UV={lk['unique_visitors']} Conv={lk['conversion_rate_pct']:.1f}%"
                )
        if untracked:
            lines.append("  [UNTRACKED GSC PAGES — Missing /analytics.js?]")
            for u in untracked[:5]:
                lines.append(
                    f"    ? {u['landing_path']:<18} gsc_clicks={u['gsc_clicks']} gsc_impr={u['gsc_impressions']}"
                )

    if query_clusters:
        active_models = [m for m in (query_clusters.get("by_model") or []) if m.get("impressions", 0) > 0]
        if active_models:
            lines.append("\n  Model Search Intent Clusters (GSC Queries x models_catalog.json):")
            for m in active_models[:10]:
                lines.append(
                    f"    - {m['code']:<8} {m['landing_path']:<12} impr={m['impressions']:>5} "
                    f"clk={m['clicks']:>4} CTR={m['ctr_pct']:>5.2f}% pos={m['avg_position']:>4.1f} ({m['query_count']} queries)"
                )

    return "\n".join(lines)


def format_seo_report_md(
    funnel: Mapping[str, Any],
    merged_gsc: Optional[Mapping[str, Any]] = None,
    *,
    query_clusters: Optional[Mapping[str, Any]] = None,
    window_label: str = "Last 30 Days",
) -> str:
    """Format a Markdown report suitable for dashboards, Muse handoffs, and docs."""
    ov = funnel["overall"]
    lines: List[str] = [
        f"# @CosplayDad3D + GrimDad SEO Telemetry Report ({window_label})",
        "",
        "## Executive Summary (Delivery vs Conversion Separated)",
        "",
        "| Metric Group | Metric | Value |",
        "| :--- | :--- | ---: |",
        f"| **Delivery** | Unique Visitors | {ov['unique_visitors']} ({ov['new_visitors']} new / {ov['returning_visitors']} returning) |",
        f"| **Delivery** | Sessions / Pageviews | {ov['sessions']} / {ov['pageviews']} |",
        f"| **Delivery** | Organic Search Visitors | {ov['organic_search_visitors']} ({ov['organic_search_share_pct']:.1f}%) |",
        f"| **Conversion** | Direct `.3MF` Downloads | {ov['direct_3mf_downloads']} (+ {ov['other_file_downloads']} other files) |",
        f"| **Conversion** | MakerWorld Outbound Clicks | {ov['makerworld_outbound_clicks']} |",
        f"| **Conversion** | PDF Build Guide Opens | {ov['pdf_guide_opens']} |",
        f"| **Conversion** | Visitor Conversion Rate | **{ov['conversion_rate_pct']:.2f}%** ({ov['converting_visitors']}/{ov['unique_visitors']}) |",
        "",
        "## Landing-Page SEO Conversion Funnel",
        "",
        "| Landing Page | Visitors | Pageviews | `.3MF` DLs | MW Clicks | PDF Opens | Conv Rate |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for lp, m in (funnel.get("by_landing_page") or {}).items():
        lines.append(
            f"| `{lp}` | {m['unique_visitors']} | {m['pageviews']} | "
            f"{m['direct_3mf_downloads']} | {m['makerworld_outbound_clicks']} | "
            f"{m['pdf_guide_opens']} | **{m['conversion_rate_pct']:.2f}%** |"
        )

    lines.extend(
        [
            "",
            "## Traffic Source Attribution",
            "",
            "| Canonical Source | Channel Group | Visitors | Pageviews | `.3MF` DLs | MW Clicks | PDF Opens | Conv Rate |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for src, m in (funnel.get("by_source") or {}).items():
        lines.append(
            f"| `{src}` | `{m['channel_group']}` | {m['unique_visitors']} | {m['pageviews']} | "
            f"{m['direct_3mf_downloads']} | {m['makerworld_outbound_clicks']} | "
            f"{m['pdf_guide_opens']} | **{m['conversion_rate_pct']:.2f}%** |"
        )

    if merged_gsc:
        opps = merged_gsc.get("title_rewrite_opportunities") or []
        wins = merged_gsc.get("winning_pages") or []
        lines.extend(["", "## Google Search Console x On-Site Funnel Insights", ""])
        if opps:
            lines.extend(
                [
                    "### High Impressions / Low CTR (Title Rewrite Opportunities)",
                    "",
                    "| Type | Query / Page | Impressions | Clicks | CTR | Avg Pos | Est. Missed Clicks |",
                    "| :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
                ]
            )
            for o in opps[:12]:
                lines.append(
                    f"| `{o['type']}` | `{o['target']}` | {o['impressions']} | {o['clicks']} | "
                    f"{o['ctr_pct']:.2f}% | {o['position']:.1f} | +{o['est_missed_clicks']:.1f} |"
                )
            lines.append("")
        if wins:
            lines.extend(
                [
                    "### High CTR / High Conversion Winners",
                    "",
                    "| Landing Page | GSC Impressions | GSC Clicks | GSC CTR | Avg Pos | On-Site Conv Rate | `.3MF` DLs | MW Clicks |",
                    "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
                ]
            )
            for w in wins[:12]:
                lines.append(
                    f"| `{w['landing_path']}` | {w['gsc_impressions']} | {w['gsc_clicks']} | "
                    f"{w['gsc_ctr_pct']:.2f}% | {w['gsc_position']:.1f} | **{w['conversion_rate_pct']:.2f}%** | "
                    f"{w['direct_3mf_downloads']} | {w['makerworld_outbound_clicks']} |"
                )

    if query_clusters:
        active_models = [m for m in (query_clusters.get("by_model") or []) if m.get("impressions", 0) > 0]
        if active_models:
            lines.extend(
                [
                    "",
                    "## Model Search Intent Clusters (`models_catalog.json`)",
                    "",
                    "| Code | Landing Page | Model | Impressions | Clicks | CTR | Avg Pos | Queries |",
                    "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
                ]
            )
            for m in active_models:
                lines.append(
                    f"| `{m['code']}` | `{m['landing_path']}` | {m['short_title']} | "
                    f"{m['impressions']} | {m['clicks']} | {m['ctr_pct']:.2f}% | "
                    f"{m['avg_position']:.1f} | {m['query_count']} |"
                )

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 6. Drop-In `site_analytics.py` Integration Adapter (`cd3d analytics --seo`)
# ---------------------------------------------------------------------------


def summarize_seo_analytics(
    events: List[Dict[str, Any]],
    *,
    daily_archives: Optional[List[Dict[str, Any]]] = None,
    gsc_pages: Optional[Mapping[str, Any]] = None,
    gsc_queries: Optional[Mapping[str, Any]] = None,
    gsc_export: Optional[Path | str] = None,
    catalog_path: Optional[Path | str] = None,
    now_utc: Optional[datetime.datetime] = None,
    days: Optional[int] = 30,
) -> Dict[str, Any]:
    """
    Drop-in combined summary adapter matching `cosplaydad.ops.site_analytics.summarize_analytics`
    so `cd3d analytics --seo` wires in cleanly without duplicating Firestore fetch logic.
    """
    from cosplaydad.ops import site_analytics

    site_summary = site_analytics.summarize_analytics(
        events,
        daily_archives=daily_archives,
        now_utc=now_utc,
        days=days,
    )
    funnel = compute_seo_funnel(events)

    pages_obj = gsc_pages
    queries_obj = gsc_queries
    if gsc_export is not None:
        exp = import_gsc_export(gsc_export)
        pages_obj = pages_obj or exp.get("pages")
        queries_obj = queries_obj or exp.get("queries")

    gsc_merge = (
        merge_gsc_with_funnel(funnel, gsc_pages=pages_obj, gsc_queries=queries_obj)
        if (pages_obj or queries_obj)
        else None
    )
    query_clusters = (
        cluster_queries_to_models(queries_obj, catalog_path)
        if (queries_obj and catalog_path)
        else None
    )

    return {
        "site_summary": site_summary,
        "seo_funnel": funnel,
        "gsc_merge": gsc_merge,
        "query_clusters": query_clusters,
    }


def format_combined_analytics_seo_report(
    combined: Mapping[str, Any],
    *,
    support_snap: Optional[Dict[str, Any]] = None,
) -> str:
    """Render standard `site_analytics.format_report` followed by SEO attribution & GSC insights."""
    from cosplaydad.ops import site_analytics

    site_sum = combined["site_summary"]
    win_label = f"Last {site_sum['window_days']} Days" if site_sum.get("window_days") else "All Time"
    parts = [
        site_analytics.format_report(site_sum, support_snap=support_snap),
        "",
        format_seo_report_cli(
            combined["seo_funnel"],
            combined.get("gsc_merge"),
            query_clusters=combined.get("query_clusters"),
            window_label=win_label,
        ),
    ]
    return "\n".join(parts)


_ANALYTICS_JS_FIELDS_ANCHOR = """    const body = JSON.stringify({
      fields: {
        day: { stringValue: day },
        ts: { stringValue: nowIso },
        event: { stringValue: eventName },
        path: { stringValue: path },
        target: { stringValue: cleanTarget },
        source: { stringValue: source },
        device: { stringValue: device },
        vid: { stringValue: vid },
        sid: { stringValue: sid },
        is_new: { booleanValue: isNewFlag },
      },
    });"""


def build_merged_analytics_js(
    base_analytics_js: Path | str,
    patch_js: Path | str,
    out_path: Path | str,
    *,
    extended_schema: bool = False,
) -> Path:
    """
    Deterministically merge `analytics_seo_patch.js` into a copy of
    `pwa_public/analytics.js` without modifying the source file.

    - `extended_schema=False` (default): 100% compatible with live `firestore.rules`
      (`hasOnly` exact 10 keys) — zero-downtime drop-in!
    - `extended_schema=True`: emits optional bounded v2 SEO fields once
      `firestore_rules_seo_patch.rules` is deployed.
    """
    base_src = Path(base_analytics_js).read_text(encoding="utf-8")
    patch_src = Path(patch_js).read_text(encoding="utf-8")

    # Normalize CRLF -> LF for reliable anchor matching
    base_norm = base_src.replace("\r\n", "\n")
    if _ANALYTICS_JS_FIELDS_ANCHOR not in base_norm:
        raise ValueError(
            "Could not locate Firestore fields payload anchor in base analytics.js"
        )

    ext_lit = "true" if extended_schema else "false"
    replacement = f"""    const baseFields = {{
      day: {{ stringValue: day }},
      ts: {{ stringValue: nowIso }},
      event: {{ stringValue: eventName }},
      path: {{ stringValue: path }},
      target: {{ stringValue: cleanTarget }},
      source: {{ stringValue: source }},
      device: {{ stringValue: device }},
      vid: {{ stringValue: vid }},
      sid: {{ stringValue: sid }},
      is_new: {{ booleanValue: isNewFlag }},
    }};
    const seoApi = window.CD3DSeoTelemetry;
    const finalFields = seoApi
      ? seoApi.enrichFirestoreFields(baseFields, seoApi.captureSessionSeoContext(), {{
          extendedSchema: {ext_lit},
        }})
      : baseFields;
    const body = JSON.stringify({{ fields: finalFields }});"""

    merged_body = base_norm.replace(_ANALYTICS_JS_FIELDS_ANCHOR, replacement, 1)
    combined = (
        patch_src.replace("\r\n", "\n").rstrip()
        + "\n\n// --- Merged pwa_public/analytics.js (SEO-upgraded) ---\n"
        + merged_body
    )

    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(combined, encoding="utf-8")
    return out_p


# ---------------------------------------------------------------------------
# CLI Entrypoint (Drop-in for `cd3d analytics --seo` & `cd3d seo telemetry`)
# ---------------------------------------------------------------------------


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cd3d seo telemetry",
        description="@CosplayDad3D + GrimDad First-Party SEO Telemetry & GSC Attribution CLI",
    )
    parser.add_argument("--events-json", help="Read Firestore events from local JSON file instead of live query")
    parser.add_argument("--days", type=int, default=30, help="Lookback window in days when querying live Firestore")
    parser.add_argument("--all", action="store_true", help="Query full Firestore event history")
    parser.add_argument("--gsc-export", help="Path to official GSC ZIP export, directory, or single CSV")
    parser.add_argument("--gsc-pages", help="Path to Google Search Console Pages.csv export")
    parser.add_argument("--gsc-queries", help="Path to Google Search Console Queries.csv export")
    parser.add_argument("--catalog", help="Optional path to pwa_public/models_catalog.json for query clustering")
    parser.add_argument("--format", choices=("cli", "md", "json"), default="cli", help="Output format")
    parser.add_argument("--build-url", help="Build a firewall-safe tracked UTM URL instead of running a report")
    parser.add_argument("--campaign-kit", help="Generate a full multi-channel tracked UTM kit for this URL")
    parser.add_argument("--model-code", default="MW_00", help="Model code for --campaign-kit (e.g. MW_311A)")
    parser.add_argument("--brand", choices=("cosplaydad", "grimdad"), default="cosplaydad")
    parser.add_argument("--utm-source", default="")
    parser.add_argument("--utm-medium", default="")
    parser.add_argument("--utm-campaign", default="")
    parser.add_argument("--utm-content", default="")

    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.campaign_kit:
        kit = build_campaign_kit(args.campaign_kit, args.model_code, brand=args.brand)
        print(json.dumps(kit, indent=2, ensure_ascii=False))
        return 0

    if args.build_url:
        print(
            build_tracked_url(
                args.build_url,
                utm_source=args.utm_source,
                utm_medium=args.utm_medium,
                utm_campaign=args.utm_campaign,
                utm_content=args.utm_content,
            )
        )
        return 0

    if args.events_json:
        events = json.loads(Path(args.events_json).read_text(encoding="utf-8"))
        window_label = Path(args.events_json).name
    else:
        from cosplaydad.ops import site_analytics

        now = datetime.datetime.now(datetime.timezone.utc)
        start_day = None if args.all else site_analytics._utc_day(now - datetime.timedelta(days=max(1, args.days) - 1))
        events = site_analytics.fetch_events(start_day=start_day)
        window_label = "All Time" if args.all else f"Last {args.days} Days"

    funnel = compute_seo_funnel(events)
    gsc_pages = import_gsc_csv(Path(args.gsc_pages), kind="pages") if args.gsc_pages else None
    gsc_queries = import_gsc_csv(Path(args.gsc_queries), kind="queries") if args.gsc_queries else None
    if args.gsc_export:
        exp = import_gsc_export(Path(args.gsc_export))
        gsc_pages = gsc_pages or exp.get("pages")
        gsc_queries = gsc_queries or exp.get("queries")

    merged = merge_gsc_with_funnel(funnel, gsc_pages=gsc_pages, gsc_queries=gsc_queries) if (gsc_pages or gsc_queries) else None
    clusters = cluster_queries_to_models(gsc_queries, Path(args.catalog)) if (gsc_queries and args.catalog) else None

    if args.format == "json":
        payload: Dict[str, Any] = {"funnel": funnel}
        if merged is not None:
            payload["gsc_merge"] = merged
        if clusters is not None:
            payload["query_clusters"] = clusters
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    elif args.format == "md":
        print(format_seo_report_md(funnel, merged, query_clusters=clusters, window_label=window_label))
    else:
        print(format_seo_report_cli(funnel, merged, query_clusters=clusters, window_label=window_label))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
