#!/usr/bin/env python3
"""
@CosplayDad3D First-Party Web Analytics CLI (`cd3d analytics`)
==============================================================
Queries privacy-first cookieless telemetry from Firestore
(`cosplaydad_analytics_events` + archived `cosplaydad_analytics_daily`)
for `https://cosplaydad3d.web.app` (Support Hub, `/links.html`, `/forge.html`),
and optionally includes live Builder Support Q&A & Model Request inbox counts.

Usage:
  cd3d analytics                          # 30-day visitor, source, click & inbox report
  cd3d analytics report --days 7          # Last 7 days
  cd3d analytics report --all --json      # Full history as JSON
  cd3d analytics rollup --older-than 90   # Compact old raw events into daily archive docs
  cd3d analytics purge-test               # Delete synthetic test events (`vid` starting with `test_`)
"""

from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, Iterable, List, Optional, Tuple

from dotenv import load_dotenv

from cosplaydad.config import find_workspace_root as _find_ws

REPO_ROOT = _find_ws()
load_dotenv(REPO_ROOT / ".env")

SITE_ORIGIN = "https://cosplaydad3d.web.app"
PROJECT_ID = "myairotica"
DOC_ROOT = f"projects/{PROJECT_ID}/databases/(default)/documents"
DB_BASE = f"https://firestore.googleapis.com/v1/{DOC_ROOT}"
RUN_QUERY_URL = f"https://firestore.googleapis.com/v1/{DOC_ROOT}:runQuery"
COMMIT_URL = f"https://firestore.googleapis.com/v1/{DOC_ROOT}:commit"

EVENTS_COLLECTION = "cosplaydad_analytics_events"
DAILY_COLLECTION = "cosplaydad_analytics_daily"


def _to_fs_val(val: Any) -> Dict[str, Any]:
    if isinstance(val, bool):
        return {"booleanValue": val}
    if isinstance(val, int):
        return {"integerValue": str(val)}
    if isinstance(val, float):
        return {"doubleValue": val}
    if val is None:
        return {"nullValue": None}
    return {"stringValue": str(val)}


def _from_fs_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    name = doc.get("name", "")
    doc_id = name.rsplit("/", 1)[-1]
    out: Dict[str, Any] = {"id": doc_id, "_name": name}
    for k, v in (doc.get("fields") or {}).items():
        if "stringValue" in v:
            out[k] = v["stringValue"]
        elif "booleanValue" in v:
            out[k] = bool(v["booleanValue"])
        elif "integerValue" in v:
            out[k] = int(v["integerValue"])
        elif "doubleValue" in v:
            out[k] = float(v["doubleValue"])
        else:
            out[k] = None
    return out


def _http_json(url: str, method: str = "GET", payload: Optional[Any] = None) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def _get_admin_key() -> str:
    key = os.environ.get("COSPLAYDAD_SUPPORT_ADMIN_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "Missing COSPLAYDAD_SUPPORT_ADMIN_KEY in c:\\P\\CosplayDad3D\\.env"
        )
    return key


def fetch_events(
    start_day: Optional[str] = None,
    end_day: Optional[str] = None,
    max_rows: int = 20000,
) -> List[Dict[str, Any]]:
    """Query `cosplaydad_analytics_events` filtered by UTC `day` string (`YYYY-MM-DD`)."""
    filters: List[Dict[str, Any]] = []
    if start_day:
        filters.append(
            {
                "fieldFilter": {
                    "field": {"fieldPath": "day"},
                    "op": "GREATER_THAN_OR_EQUAL",
                    "value": {"stringValue": start_day},
                }
            }
        )
    if end_day:
        filters.append(
            {
                "fieldFilter": {
                    "field": {"fieldPath": "day"},
                    "op": "LESS_THAN_OR_EQUAL",
                    "value": {"stringValue": end_day},
                }
            }
        )

    where_clause: Optional[Dict[str, Any]] = None
    if len(filters) == 1:
        where_clause = filters[0]
    elif len(filters) > 1:
        where_clause = {"compositeFilter": {"op": "AND", "filters": filters}}

    events: List[Dict[str, Any]] = []
    page_size = min(5000, max_rows)
    offset = 0

    while len(events) < max_rows:
        sq: Dict[str, Any] = {
            "from": [{"collectionId": EVENTS_COLLECTION}],
            "orderBy": [{"field": {"fieldPath": "day"}, "direction": "DESCENDING"}],
            "limit": min(page_size, max_rows - len(events)),
        }
        if where_clause:
            sq["where"] = where_clause
        if offset:
            sq["offset"] = offset

        rows = _http_json(RUN_QUERY_URL, method="POST", payload={"structuredQuery": sq})
        if not isinstance(rows, list):
            break

        batch = [_from_fs_doc(r["document"]) for r in rows if isinstance(r, dict) and r.get("document")]
        if not batch:
            break
        events.extend(batch)
        if len(batch) < sq["limit"]:
            break
        offset += len(batch)

    return events


def fetch_daily_archives(start_day: Optional[str] = None) -> List[Dict[str, Any]]:
    """Fetch any rolled-up archive documents from `cosplaydad_analytics_daily`."""
    try:
        sq: Dict[str, Any] = {
            "from": [{"collectionId": DAILY_COLLECTION}],
            "orderBy": [{"field": {"fieldPath": "day"}, "direction": "DESCENDING"}],
            "limit": 1000,
        }
        if start_day:
            sq["where"] = {
                "fieldFilter": {
                    "field": {"fieldPath": "day"},
                    "op": "GREATER_THAN_OR_EQUAL",
                    "value": {"stringValue": start_day},
                }
            }
        rows = _http_json(RUN_QUERY_URL, method="POST", payload={"structuredQuery": sq})
        if not isinstance(rows, list):
            return []
        docs = []
        for r in rows:
            if isinstance(r, dict) and r.get("document"):
                d = _from_fs_doc(r["document"])
                if isinstance(d.get("payload_json"), str):
                    try:
                        d["payload"] = json.loads(d["payload_json"])
                    except Exception:
                        d["payload"] = {}
                docs.append(d)
        return docs
    except urllib.error.HTTPError:
        return []


def _utc_day(dt: datetime.datetime) -> str:
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d")


def _window_stats(events: Iterable[Dict[str, Any]]) -> Dict[str, int]:
    vids = set()
    new_vids = set()
    sids = set()
    pageviews = 0
    mw_clicks = 0
    pdf_opens = 0
    downloads = 0
    interactions = 0

    for e in events:
        vid = str(e.get("vid") or "")
        sid = str(e.get("sid") or "")
        ev = str(e.get("event") or "")
        if vid:
            vids.add(vid)
        if sid:
            sids.add(sid)
        if ev == "pageview":
            pageviews += 1
            if e.get("is_new") and vid:
                new_vids.add(vid)
        elif ev == "click_mw":
            mw_clicks += 1
        elif ev == "open_pdf":
            pdf_opens += 1
        elif ev == "download":
            downloads += 1
        elif ev in ("tab_view", "calc_use", "thread_open", "model_find", "forge_action"):
            interactions += 1

    unique_visitors = len(vids)
    new_visitors = len(new_vids)
    return {
        "unique_visitors": unique_visitors,
        "new_visitors": new_visitors,
        "returning_visitors": max(0, unique_visitors - new_visitors),
        "sessions": len(sids),
        "pageviews": pageviews,
        "mw_clicks": mw_clicks,
        "pdf_opens": pdf_opens,
        "downloads": downloads,
        "interactions": interactions,
    }


def summarize_analytics(
    events: List[Dict[str, Any]],
    daily_archives: Optional[List[Dict[str, Any]]] = None,
    now_utc: Optional[datetime.datetime] = None,
    days: Optional[int] = 30,
) -> Dict[str, Any]:
    """Aggregate raw events + optional archived daily rollups into a structured report."""
    now = now_utc or datetime.datetime.now(datetime.timezone.utc)
    today_str = _utc_day(now)
    d7_str = _utc_day(now - datetime.timedelta(days=6))
    d30_str = _utc_day(now - datetime.timedelta(days=29))

    # Filter out any test_* visitors from live reporting just in case
    clean_events = [e for e in events if not str(e.get("vid") or "").startswith("test_")]

    today_events = [e for e in clean_events if str(e.get("day") or "") == today_str]
    d7_events = [e for e in clean_events if str(e.get("day") or "") >= d7_str]
    d30_events = [e for e in clean_events if str(e.get("day") or "") >= d30_str]

    window_totals = _window_stats(clean_events)
    today_stats = _window_stats(today_events)
    d7_stats = _window_stats(d7_events)
    d30_stats = _window_stats(d30_events)

    # Group live events by day
    by_day_events: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for e in clean_events:
        day = str(e.get("day") or "")
        if day:
            by_day_events[day].append(e)

    # Counters across the requested window
    pages: collections.Counter[str] = collections.Counter()
    deep_links: collections.Counter[str] = collections.Counter()
    mw_clicks: collections.Counter[str] = collections.Counter()
    pdf_opens: collections.Counter[str] = collections.Counter()
    downloads: collections.Counter[str] = collections.Counter()
    threads: collections.Counter[str] = collections.Counter()
    searches: collections.Counter[str] = collections.Counter()
    calc_uses: collections.Counter[str] = collections.Counter()
    tabs: collections.Counter[str] = collections.Counter()

    # Track unique sessions per source & unique visitors per device
    source_sids: Dict[str, set] = collections.defaultdict(set)
    device_vids: Dict[str, set] = collections.defaultdict(set)

    for e in clean_events:
        ev = str(e.get("event") or "")
        path = str(e.get("path") or "/")
        target = str(e.get("target") or "").strip()
        src = str(e.get("source") or "direct")
        dev = str(e.get("device") or "desktop")
        vid = str(e.get("vid") or "")
        sid = str(e.get("sid") or vid)

        if sid:
            source_sids[src].add(sid)
        if vid:
            device_vids[dev].add(vid)

        if ev == "pageview":
            pages[path] += 1
            if target:
                deep_links[f"{path}?{target}"] += 1
        elif ev == "click_mw" and target:
            mw_clicks[target] += 1
        elif ev == "open_pdf" and target:
            pdf_opens[target] += 1
        elif ev == "download" and target:
            downloads[target] += 1
        elif ev == "thread_open" and target:
            threads[target] += 1
        elif ev == "model_find" and target:
            searches[target] += 1
        elif ev == "calc_use" and target:
            calc_uses[target] += 1
        elif ev == "tab_view" and target:
            tabs[target] += 1

    sources: collections.Counter[str] = collections.Counter({k: len(v) for k, v in source_sids.items()})
    devices: collections.Counter[str] = collections.Counter({k: len(v) for k, v in device_vids.items()})

    # Build daily rows from live events
    daily_map: Dict[str, Dict[str, Any]] = {}
    for day, evs in by_day_events.items():
        st = _window_stats(evs)
        daily_map[day] = {
            "day": day,
            "visitors": st["unique_visitors"],
            "new_visitors": st["new_visitors"],
            "sessions": st["sessions"],
            "pageviews": st["pageviews"],
            "mw_clicks": st["mw_clicks"],
            "pdf_opens": st["pdf_opens"],
            "archived": False,
        }

    # Merge any archived daily docs for days not present in raw events
    archived_days_merged = 0
    for arch in daily_archives or []:
        day = str(arch.get("day") or arch.get("id") or "")
        if not day or day in daily_map:
            continue
        p = arch.get("payload") or {}
        daily_map[day] = {
            "day": day,
            "visitors": int(p.get("visitors", arch.get("visitors", 0)) or 0),
            "new_visitors": int(p.get("new_visitors", arch.get("new_visitors", 0)) or 0),
            "sessions": int(p.get("sessions", arch.get("sessions", 0)) or 0),
            "pageviews": int(p.get("pageviews", arch.get("pageviews", 0)) or 0),
            "mw_clicks": int(p.get("mw_clicks", arch.get("mw_clicks", 0)) or 0),
            "pdf_opens": int(p.get("pdf_opens", arch.get("pdf_opens", 0)) or 0),
            "archived": True,
        }
        archived_days_merged += 1
        window_totals["unique_visitors"] += daily_map[day]["visitors"]
        window_totals["new_visitors"] += daily_map[day]["new_visitors"]
        window_totals["sessions"] += daily_map[day]["sessions"]
        window_totals["pageviews"] += daily_map[day]["pageviews"]
        window_totals["mw_clicks"] += daily_map[day]["mw_clicks"]
        window_totals["pdf_opens"] += daily_map[day]["pdf_opens"]
        for k, v in (p.get("pages") or {}).items():
            pages[k] += int(v)
        for k, v in (p.get("sources") or {}).items():
            sources[k] += int(v)
        for k, v in (p.get("devices") or {}).items():
            devices[k] += int(v)
        for k, v in (p.get("mw_clicks_by_target") or {}).items():
            mw_clicks[k] += int(v)
        for k, v in (p.get("pdf_opens_by_target") or {}).items():
            pdf_opens[k] += int(v)

    daily_rows = sorted(daily_map.values(), key=lambda r: r["day"], reverse=True)

    return {
        "site": SITE_ORIGIN,
        "generated_utc": now.isoformat(timespec="seconds"),
        "window_days": days,
        "raw_event_count": len(clean_events),
        "archived_days_merged": archived_days_merged,
        "today": today_stats,
        "last_7d": d7_stats,
        "last_30d": d30_stats,
        "window": window_totals,
        "daily": daily_rows,
        "top_pages": pages.most_common(12),
        "top_deep_links": deep_links.most_common(10),
        "sources": sources.most_common(12),
        "devices": devices.most_common(5),
        "top_mw_clicks": mw_clicks.most_common(15),
        "top_pdf_opens": pdf_opens.most_common(12),
        "top_downloads": downloads.most_common(10),
        "top_threads": threads.most_common(10),
        "top_searches": searches.most_common(10),
        "calc_uses": calc_uses.most_common(5),
        "tab_views": tabs.most_common(5),
    }


def fetch_support_snapshot() -> Dict[str, Any]:
    """Quick snapshot of Support Q&A inbox and Model Requests (non-fatal if offline)."""
    try:
        from cosplaydad.ops import support_forum

        unanswered = support_forum.list_threads(include_all=False)
        all_threads = support_forum.list_threads(include_all=True)
        all_reqs = support_forum.list_requests(only_open=False)
        user_threads = [t for t in all_threads if not str(t.get("id", "")).startswith("kb_")]
        user_reqs = [r for r in all_reqs if not str(r.get("id", "")).startswith("req_seed_")]
        return {
            "ok": True,
            "unanswered_questions": len(unanswered),
            "total_user_questions": len(user_threads),
            "total_user_requests": len(user_reqs),
            "unanswered_items": [
                {"id": t["id"], "title": t.get("title", ""), "author": t.get("author_name", "")}
                for t in unanswered[:5]
            ],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def format_report(summary: Dict[str, Any], support_snap: Optional[Dict[str, Any]] = None) -> str:
    """Format a clean human/agent-readable CLI report."""
    lines: List[str] = []
    win_label = f"Last {summary['window_days']} Days" if summary.get("window_days") else "All Time"
    lines.append("=" * 64)
    lines.append(f"  @CosplayDad3D Site Analytics ({summary['site']}) — {win_label}")
    lines.append("=" * 64)

    t = summary["today"]
    d7 = summary["last_7d"]
    w = summary["window"]

    lines.append(
        f"  Today (UTC)   : {t['unique_visitors']} visitors ({t['new_visitors']} new) | "
        f"{t['sessions']} sessions | {t['pageviews']} pageviews | {t['mw_clicks']} MW clicks | {t['pdf_opens']} PDFs"
    )
    lines.append(
        f"  Last 7 Days   : {d7['unique_visitors']} visitors ({d7['new_visitors']} new) | "
        f"{d7['sessions']} sessions | {d7['pageviews']} pageviews | {d7['mw_clicks']} MW clicks | {d7['pdf_opens']} PDFs"
    )
    lines.append(
        f"  {win_label:<13} : {w['unique_visitors']} visitors ({w['new_visitors']} new, {w['returning_visitors']} returning) | "
        f"{w['sessions']} sessions | {w['pageviews']} pageviews | {w['mw_clicks']} MW clicks | {w['pdf_opens']} PDFs"
    )

    if support_snap and support_snap.get("ok"):
        lines.append("-" * 64)
        lines.append(
            f"  Messages Inbox: {support_snap['unanswered_questions']} unanswered Q&A | "
            f"{support_snap['total_user_questions']} total visitor questions | "
            f"{support_snap['total_user_requests']} community model requests"
        )
        for item in support_snap.get("unanswered_items") or []:
            lines.append(f"    -> [{item['id']}] {item['title']} (by {item['author']})")

    if summary["raw_event_count"] == 0 and summary["archived_days_merged"] == 0:
        lines.append("\n  No visitor events recorded yet in this window.")
        lines.append("  Tip: Open https://cosplaydad3d.web.app/?notrack=1 on your own devices to exclude your visits.")
        return "\n".join(lines)

    if summary["daily"]:
        lines.append("\n  Daily Breakdown (UTC, most recent 14 active days):")
        lines.append(f"    {'Date':<12} {'Visitors':>8} {'New':>5} {'Sessions':>8} {'Views':>7} {'MW Clicks':>9} {'PDFs':>5}")
        for r in summary["daily"][:14]:
            tag = "*" if r.get("archived") else " "
            lines.append(
                f"    {r['day']:<11}{tag} {r['visitors']:>8} {r['new_visitors']:>5} "
                f"{r['sessions']:>8} {r['pageviews']:>7} {r['mw_clicks']:>9} {r['pdf_opens']:>5}"
            )

    def _section(title: str, pairs: List[Tuple[str, int]], unit: str = "") -> None:
        if not pairs:
            return
        lines.append(f"\n  {title}:")
        suffix = f" {unit}" if unit else ""
        for k, v in pairs:
            lines.append(f"    - {k:<46} {v:>5}{suffix}")

    _section("Top Pages (Pageviews)", summary["top_pages"])
    _section("Traffic Sources (Sessions)", summary["sources"])
    _section("Devices (Unique Visitors)", summary["devices"])
    _section("Top Clicked MakerWorld Models", summary["top_mw_clicks"], "clicks")
    _section("Top Opened PDF Build Guides", summary["top_pdf_opens"], "opens")
    _section("Top File Downloads", summary["top_downloads"], "downloads")
    _section("Top Deep-Link Landings", summary["top_deep_links"])
    _section("Top Viewed Q&A / KB Threads", summary["top_threads"])
    _section("Top Model Finder Searches", summary["top_searches"])
    _section("Fit Calculator Uses", summary["calc_uses"])

    return "\n".join(lines)


def _delete_event_ids(event_ids: List[str]) -> int:
    """Admin-authenticated batch deletion of raw analytics event IDs."""
    if not event_ids:
        return 0
    admin_key = _get_admin_key()
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    deleted = 0
    # Each delete requires 1 sig write + 1 delete = 2 writes (stay well under Firestore 500-write limit)
    for i in range(0, len(event_ids), 200):
        chunk = event_ids[i : i + 200]
        writes: List[Dict[str, Any]] = []
        for eid in chunk:
            writes.append(
                {
                    "update": {
                        "name": f"{DOC_ROOT}/cosplaydad_admin_sigs/{eid}",
                        "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
                    }
                }
            )
            writes.append({"delete": f"{DOC_ROOT}/{EVENTS_COLLECTION}/{eid}"})
        _http_json(COMMIT_URL, method="POST", payload={"writes": writes})
        deleted += len(chunk)
    return deleted


def purge_test_events(prefix: str = "test_") -> Dict[str, Any]:
    """Delete synthetic test events whose `vid` starts with `prefix`."""
    all_events = fetch_events(max_rows=10000)
    matching = [e["id"] for e in all_events if str(e.get("vid") or "").startswith(prefix)]
    deleted = _delete_event_ids(matching)
    return {"ok": True, "prefix": prefix, "deleted": deleted}


def rollup_old_events(older_than_days: int = 90, dry_run: bool = False) -> Dict[str, Any]:
    """Compact raw events older than `older_than_days` into `cosplaydad_analytics_daily/{YYYY-MM-DD}`."""
    now = datetime.datetime.now(datetime.timezone.utc)
    cutoff = _utc_day(now - datetime.timedelta(days=older_than_days))
    old_events = fetch_events(end_day=cutoff, max_rows=20000)
    if not old_events:
        return {"ok": True, "cutoff_day": cutoff, "days_rolled": 0, "events_compacted": 0, "dry_run": dry_run}

    by_day: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for e in old_events:
        day = str(e.get("day") or "")
        if day and day <= cutoff:
            by_day[day].append(e)

    if dry_run:
        return {
            "ok": True,
            "cutoff_day": cutoff,
            "days_rolled": len(by_day),
            "events_compacted": sum(len(v) for v in by_day.values()),
            "dry_run": True,
        }

    admin_key = _get_admin_key()
    now_iso = now.isoformat(timespec="seconds")
    days_rolled = 0
    deleted_total = 0

    for day, evs in sorted(by_day.items()):
        summary = summarize_analytics(evs, now_utc=now, days=None)
        st = summary["window"]
        payload = {
            "visitors": st["unique_visitors"],
            "new_visitors": st["new_visitors"],
            "sessions": st["sessions"],
            "pageviews": st["pageviews"],
            "mw_clicks": st["mw_clicks"],
            "pdf_opens": st["pdf_opens"],
            "pages": dict(summary["top_pages"]),
            "sources": dict(summary["sources"]),
            "devices": dict(summary["devices"]),
            "mw_clicks_by_target": dict(summary["top_mw_clicks"]),
            "pdf_opens_by_target": dict(summary["top_pdf_opens"]),
        }
        writes = [
            {
                "update": {
                    "name": f"{DOC_ROOT}/cosplaydad_admin_sigs/{day}",
                    "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
                }
            },
            {
                "update": {
                    "name": f"{DOC_ROOT}/{DAILY_COLLECTION}/{day}",
                    "fields": {
                        "day": _to_fs_val(day),
                        "visitors": _to_fs_val(st["unique_visitors"]),
                        "pageviews": _to_fs_val(st["pageviews"]),
                        "payload_json": _to_fs_val(json.dumps(payload)),
                        "updated_at": _to_fs_val(now_iso),
                    },
                }
            },
        ]
        _http_json(COMMIT_URL, method="POST", payload={"writes": writes})
        deleted_total += _delete_event_ids([e["id"] for e in evs])
        days_rolled += 1

    return {
        "ok": True,
        "cutoff_day": cutoff,
        "days_rolled": days_rolled,
        "events_compacted": deleted_total,
        "dry_run": False,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cd3d analytics",
        description="@CosplayDad3D First-Party Site Analytics (cosplaydad3d.web.app)",
    )
    sub = parser.add_subparsers(dest="cmd")

    rep = sub.add_parser("report", help="Show visitor, traffic source, click & support inbox report")
    rep.add_argument("--days", type=int, default=30, help="Lookback window in days (default: 30)")
    rep.add_argument("--all", action="store_true", help="Include all historical events + archived daily rollups")
    rep.add_argument("--json", action="store_true", help="Output structured JSON")
    rep.add_argument("--no-support", action="store_true", help="Skip support forum inbox check")
    rep.add_argument("--seo", action="store_true", help="Include 17-bucket organic search, UTM & landing-page funnel report")
    rep.add_argument("--gsc-export", default=None, help="Path to Google Search Console .zip or folder export")
    rep.add_argument("--gsc-pages", default=None, help="Path to Google Search Console Pages.csv")
    rep.add_argument("--gsc-queries", default=None, help="Path to Google Search Console Queries.csv")
    rep.add_argument("--catalog", default=None, help="Path to models_catalog.json for query clustering")
    rep.add_argument("--format", choices=["cli", "md", "json"], default="cli", help="SEO report format")

    rol = sub.add_parser("rollup", help="Compact raw events older than N days into daily archive docs")
    rol.add_argument("--older-than", type=int, default=90, help="Days threshold (default: 90)")
    rol.add_argument("--dry-run", action="store_true", help="Preview counts without modifying Firestore")

    prg = sub.add_parser("purge-test", help="Delete synthetic test events (default prefix: test_)")
    prg.add_argument("--prefix", default="test_", help="Visitor ID (`vid`) prefix to delete")

    args = parser.parse_args(argv)
    cmd = args.cmd or "report"

    if cmd == "report":
        days = None if getattr(args, "all", False) else getattr(args, "days", 30)
        now = datetime.datetime.now(datetime.timezone.utc)
        start_day = None if days is None else _utc_day(now - datetime.timedelta(days=max(1, days) - 1))

        events = fetch_events(start_day=start_day)
        archives = fetch_daily_archives(start_day=start_day)
        support_snap = None if getattr(args, "no_support", False) else fetch_support_snapshot()

        wants_seo = bool(
            getattr(args, "seo", False)
            or getattr(args, "gsc_export", None)
            or getattr(args, "gsc_pages", None)
            or getattr(args, "gsc_queries", None)
        )
        if wants_seo:
            from cosplaydad.seo import seo_telemetry

            combined = seo_telemetry.summarize_seo_analytics(
                events,
                daily_archives=archives,
                gsc_export=getattr(args, "gsc_export", None),
                gsc_pages=seo_telemetry.import_gsc_csv(args.gsc_pages, kind="pages") if getattr(args, "gsc_pages", None) else None,
                gsc_queries=seo_telemetry.import_gsc_csv(args.gsc_queries, kind="queries") if getattr(args, "gsc_queries", None) else None,
                catalog_path=getattr(args, "catalog", None) or (REPO_ROOT / "pwa_public" / "models_catalog.json"),
                now_utc=now,
                days=days,
            )
            fmt = "json" if getattr(args, "json", False) else getattr(args, "format", "cli")
            if fmt == "json":
                out = dict(combined)
                if support_snap is not None:
                    out["support_inbox"] = support_snap
                print(json.dumps(out, indent=2, ensure_ascii=False))
            elif fmt == "md":
                print(seo_telemetry.format_seo_report_md(combined))
            else:
                print(seo_telemetry.format_combined_analytics_seo_report(combined, support_snap=support_snap))
            return 0

        summary = summarize_analytics(events, daily_archives=archives, now_utc=now, days=days)

        if getattr(args, "json", False):
            out = dict(summary)
            if support_snap is not None:
                out["support_inbox"] = support_snap
            print(json.dumps(out, indent=2, ensure_ascii=False))
        else:
            print(format_report(summary, support_snap=support_snap))
        return 0

    if cmd == "rollup":
        res = rollup_old_events(older_than_days=args.older_than, dry_run=args.dry_run)
        print(json.dumps(res, indent=2))
        return 0

    if cmd == "purge-test":
        res = purge_test_events(prefix=args.prefix)
        print(json.dumps(res, indent=2))
        return 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
