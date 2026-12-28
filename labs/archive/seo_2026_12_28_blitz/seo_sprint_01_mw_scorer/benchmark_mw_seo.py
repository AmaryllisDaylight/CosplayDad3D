#!/usr/bin/env python3
"""
Benchmark for the MakerWorld SEO engine + `cd3d audit --v2` plugin.

Composite objective (0-100):
  S = 35 * adversarial_defect_recall
    + 30 * gold_winner_zero_fp_and_high_score_rate
    + 20 * live_catalog_separation_and_rewrite_validity
    + 15 * audit_v2_dropin_and_runtime_score

Drive is accessed 100% READ-ONLY (files are stat-snapshotted before/after the
sweep to prove zero writes). Outputs go ONLY to the sprint staging dir.
"""

from __future__ import annotations

import inspect
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
for p in (str(LAB_DIR), str(REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import mw_seo_engine as eng  # noqa: E402
import seo_audit_plugin as plug  # noqa: E402
from seo_fixtures import (  # noqa: E402
    ADVERSARIAL,
    CLEAN_CONTROLS,
    CONTROL_FORBIDDEN,
    GOLD,
    LIVE_GOLD_PREFIXES,
    LIVE_WEAK_PREFIXES,
    generated_adversarial,
)

STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "seo_sprint_01_mw_scorer"
GOLD_MIN_SCORE = 85
LIVE_MARGIN = 10
RUNTIME_BUDGET_MS = 3.0


def _safe_out(path: Path) -> Path:
    """Guard: every write must land inside the sprint staging dir."""
    rp = path.resolve()
    if STAGING_DIR.resolve() not in rp.parents and rp != STAGING_DIR.resolve():
        raise PermissionError(f"Refusing to write outside staging dir: {rp}")
    return rp


def _new_report(name: str = "bench"):
    from cosplaydad.publishing.audit_rules_v2 import AuditReportV2

    return AuditReportV2(package_path=f"<bench>/{name}", package_name=name, platform="makerworld")


def _plugin_run(fx: Dict[str, Any]):
    rep = _new_report(fx.get("package_name") or fx["id"])
    res = plug.run_seo_checks_v2(
        rep,
        title=fx["title"],
        tags=fx.get("tags"),
        description=fx.get("description"),
        is_grimdad=fx.get("is_grimdad"),
        has_a1_mini_profile=fx.get("has_a1_mini_profile"),
        is_ip_safe_line=fx.get("is_ip_safe_line"),
        package_name=fx.get("package_name", ""),
    )
    return rep, res


# ---------------------------------------------------------------------------
# 1. Adversarial recall
# ---------------------------------------------------------------------------


def bench_adversarial() -> Dict[str, Any]:
    """FP-adjusted defect recall = recall(hand + generated fixtures) x specificity(clean controls)."""
    total = 0
    hit = 0
    rows = []
    fixtures = ADVERSARIAL + generated_adversarial()
    for fx in fixtures:
        rep, res = _plugin_run(fx)
        got = {f.rule_id for f in rep.findings if f.status in ("FAIL", "WARN")} | res.rule_ids
        fails = {f.rule_id for f in rep.fails}
        missing = [r for r in fx["expect"] if r not in got]
        total += len(fx["expect"])
        hit += len(fx["expect"]) - len(missing)
        fail_ok = True
        if fx.get("expect_fail"):
            total += 1
            fail_ok = bool(set(fx["expect"]) & fails)
            hit += int(fail_ok)
        rows.append({"id": fx["id"], "expect": fx["expect"], "missing": missing, "fail_ok": fail_ok,
                     "score": res.score_0_100, "fails": sorted(fails), "suggested_title": res.suggested_title})
    recall = hit / total if total else 0.0
    fp_rows = []
    for c in CLEAN_CONTROLS:
        grim = bool(c.get("grim"))
        sc = eng.score_title(c["title"], is_grimdad=grim)
        bad = sorted({f.rule_id for f in sc.findings} & set(CONTROL_FORBIDDEN))
        if bad:
            fp_rows.append({"title": c["title"], "false_positives": bad})
    specificity = 1.0 - len(fp_rows) / len(CLEAN_CONTROLS)
    return {"recall": recall * specificity, "raw_recall": recall, "specificity": specificity,
            "hit": hit, "total": total, "fixtures": len(fixtures), "rows": rows, "control_fps": fp_rows,
            "missed": [r for r in rows if r["missing"] or not r["fail_ok"]]}


# ---------------------------------------------------------------------------
# 2. Gold winners
# ---------------------------------------------------------------------------


def bench_gold() -> Dict[str, Any]:
    rows = []
    ok = 0
    for fx in GOLD:
        rep, res = _plugin_run(fx)
        # Also verify the bare live title alone triggers zero FAIL
        rep2 = _new_report(fx["id"])
        res2 = plug.run_seo_checks_v2(rep2, title=fx["title"], tags=None, description=None,
                                      package_name=fx["package_name"])
        nfail = len(rep.fails) + len(rep2.fails)
        good = nfail == 0 and res.score_0_100 >= GOLD_MIN_SCORE and res2.score_0_100 >= GOLD_MIN_SCORE
        ok += int(good)
        rows.append({"id": fx["id"], "title": fx["title"], "score": res.score_0_100, "grade": res.grade,
                     "fails": [f.rule_id for f in rep.fails + rep2.fails],
                     "title_only_score": res2.score_0_100,
                     "warns": [f.rule_id for f in rep.warnings], "pass": good,
                     "components": res.component_scores})
    return {"rate": ok / len(GOLD), "ok": ok, "total": len(GOLD), "rows": rows}


# ---------------------------------------------------------------------------
# 3. Live catalog sweep (READ-ONLY)
# ---------------------------------------------------------------------------


def _mw_id(url: str) -> str:
    m = re.search(r"/models/(\d+)", url or "")
    return m.group(1) if m else ""


def _snapshot(paths: List[Path]) -> Dict[str, Tuple[int, int]]:
    snap = {}
    for p in paths:
        try:
            st = p.stat()
            snap[str(p)] = (st.st_mtime_ns, st.st_size)
        except OSError:
            pass
    return snap


def load_live_models(drive_root: Optional[Path] = None) -> Tuple[List[Dict[str, Any]], List[Path]]:
    """Union of live_makerworld_links.json + catalog_master.json published + publish-log LIVE rows."""
    if drive_root is None:
        from cosplaydad.config import find_drive_root

        drive_root = Path(find_drive_root())
    dr = Path(drive_root)
    read_paths: List[Path] = []
    cat_p = dr / "catalog_master.json"
    ll_p = dr / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
    log_p = dr / "10_Muse_social_media_tracking" / "MakerWorld_Publish_Log.md"
    by_id: Dict[str, Dict[str, Any]] = {}

    def upsert(mid: str, **kw: Any) -> None:
        rec = by_id.setdefault(mid, {"mw_id": mid})
        for k, v in kw.items():
            if v and not rec.get(k):
                rec[k] = v

    if ll_p.is_file():
        read_paths.append(ll_p)
        ll = json.loads(ll_p.read_text(encoding="utf-8"))
        for key, v in (ll.get("models") or {}).items():
            mid = _mw_id(v.get("url", "")) or f"key:{key}"
            upsert(mid, folder_key=key, title_live_links=v.get("mw_title", ""), url=v.get("url", ""),
                   archetype=v.get("archetype", ""))
    if cat_p.is_file():
        read_paths.append(cat_p)
        cat = json.loads(cat_p.read_text(encoding="utf-8"))
        for m in cat.get("models", []):
            if not (m.get("published_mw") or m.get("stage") == "published"):
                continue
            mid = _mw_id(m.get("makerworld_url", "")) or f"key:{m.get('id')}"
            rel = m.get("drive_rel_path", "")
            upsert(mid, folder_key=Path(rel).name if rel else m.get("id"), title_catalog=m.get("title", ""),
                   drive_rel_path=rel, code=m.get("code", ""), url=m.get("makerworld_url", ""))
    if log_p.is_file():
        read_paths.append(log_p)
        latest: Dict[str, Dict[str, str]] = {}
        for line in log_p.read_text(encoding="utf-8", errors="ignore").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 7 or not re.match(r"\d{4}-\d{2}-\d{2}", cells[0]):
                continue
            # title may itself contain '|' (GrimDad): url is the first cell starting with http
            url_idx = next((i for i, c in enumerate(cells) if c.startswith("http")), None)
            if url_idx is None:
                continue
            status = cells[3].upper()
            title = " | ".join(cells[4:url_idx]).strip()
            mid = _mw_id(cells[url_idx])
            if not mid:
                continue
            latest[mid] = {"status": status, "title": title, "folder_key": cells[1], "url": cells[url_idx]}
        for mid, row in latest.items():
            if row["status"] == "LIVE":
                upsert(mid, title_publish_log=row["title"], folder_key=row["folder_key"], url=row["url"])
            elif mid in by_id:
                by_id[mid]["withdrawn_or_pending"] = row["status"]

    out = []
    for mid, rec in by_id.items():
        if rec.get("withdrawn_or_pending"):
            continue
        rec["title"] = rec.get("title_publish_log") or rec.get("title_live_links") or rec.get("title_catalog") or ""
        out.append(rec)
    out.sort(key=lambda r: r.get("folder_key", ""))
    return out, read_paths


def _resolve_folder(dr: Path, rec: Dict[str, Any]) -> Optional[Path]:
    rel = rec.get("drive_rel_path")
    if rel and (dr / rel).is_dir():
        return dr / rel
    key = rec.get("folder_key", "")
    for parent in ("04_MakerWorld_Models", "06_Parametric_Suites", "07_Universal_Tabletop_Base_And_Tray_Suite"):
        cand = dr / parent / key
        if key and cand.is_dir():
            return cand
    return None


def _rewrite_valid(old: str, new: str, grim: bool, old_score: int, context_hooks: Optional[List[str]] = None) -> bool:
    if new == old:
        return old_score >= 88
    if len(new) > eng.TITLE_MAX:
        return False
    sc = eng.score_title(new, is_grimdad=grim)
    if sc.hard_fails:
        return False
    if grim and not re.search(r"\|\s*GrimDad$", new):
        return False
    noun = eng.first_searchable_noun(new)
    if noun is None or noun[1] >= eng.FRONT_NOUN_WINDOW:
        return False
    if any(pos < eng.CODENAME_LEAD_WINDOW for _w, pos, _k in eng.find_codenames(new)):
        return False
    # never invent features absent from the original title context
    if not set(eng.detect_hooks(new)) <= set(eng.detect_hooks(old)) | set(context_hooks or []):
        return False
    need = old_score + 5 if old_score < 80 else old_score
    return sc.score >= need


def _auc(pos: List[float], neg: List[float]) -> float:
    if not pos or not neg:
        return 0.0
    wins = 0.0
    for p in pos:
        for n in neg:
            wins += 1.0 if p > n else (0.5 if p == n else 0.0)
    return wins / (len(pos) * len(neg))


def bench_live(drive_root: Optional[Path] = None, write_outputs: bool = True) -> Dict[str, Any]:
    if drive_root is None:
        from cosplaydad.config import find_drive_root

        drive_root = Path(find_drive_root())
    dr = Path(drive_root)
    models, read_paths = load_live_models(dr)
    listing_paths = []
    folders: Dict[str, Optional[Path]] = {}
    for rec in models:
        f = _resolve_folder(dr, rec)
        folders[rec["mw_id"]] = f
        if f and (f / "MODEL_LISTING.md").is_file():
            listing_paths.append(f / "MODEL_LISTING.md")
    before = _snapshot(read_paths + listing_paths)

    rows = []
    t0 = time.perf_counter()
    for rec in models:
        title = rec["title"]
        key = rec.get("folder_key", "")
        folder = folders.get(rec["mw_id"])
        grim = eng.detect_is_grimdad(key, title)
        t_sc = eng.score_title(title, is_grimdad=grim)
        fields: Dict[str, Any] = {"tags": None, "description": None}
        a1 = None
        if folder is not None:
            ml = folder / "MODEL_LISTING.md"
            if ml.is_file():
                fields = plug.extract_listing_fields(ml.read_text(encoding="utf-8", errors="ignore"))
            a1 = plug.detect_a1_mini_profile(folder)
        # title-only plugin pass = what can be asserted about the LIVE listing
        rep = _new_report(key)
        plug.run_seo_checks_v2(rep, title=title, tags=None, description=None, package_name=key,
                               has_a1_mini_profile=None)
        full = eng.score_listing_seo(title, fields.get("tags"), fields.get("description"), is_grimdad=grim,
                                     has_a1_mini_profile=a1, package_name=key)
        rewrite = eng.suggest_title_rewrite(title, is_grimdad=grim, tags=fields.get("tags"),
                                            description=fields.get("description")) if t_sc.score < 88 else title
        rows.append({
            "mw_id": rec["mw_id"], "folder_key": key, "url": rec.get("url", ""), "title": title,
            "title_len": len(title), "is_grimdad": grim, "title_score": t_sc.score,
            "title_findings": [f.rule_id for f in t_sc.findings if f.severity != "info"],
            "live_title_plugin_fails": [f.rule_id for f in rep.fails],
            "suggested_title": rewrite,
            "suggested_title_score": eng.score_title(rewrite, is_grimdad=grim).score,
            "rewrite_valid": _rewrite_valid(title, rewrite, grim, t_sc.score, eng.detect_hooks(
                " ".join([title, " ".join(fields.get("tags") or []), fields.get("description") or ""]))),
            "tags_source": "MODEL_LISTING.md (pre-upload draft)" if fields.get("tags") is not None else "unavailable",
            "draft_tags": fields.get("tags"),
            "has_a1_mini_profile": a1,
            "listing_score": full.score_0_100, "listing_grade": full.grade,
            "listing_findings": sorted({f.rule_id for f in full.findings if f.severity != "info"}),
            "suggested_tags": full.suggested_tags,
            "label": ("weak" if any(key.startswith(p + "_") for p in LIVE_WEAK_PREFIXES)
                      else "gold" if any(key.startswith(p + "_") for p in LIVE_GOLD_PREFIXES) else ""),
        })
    elapsed = time.perf_counter() - t0
    after = _snapshot(read_paths + listing_paths)
    drive_unchanged = before == after

    weak = [r["title_score"] for r in rows if r["label"] == "weak"]
    gold = [r["title_score"] for r in rows if r["label"] == "gold"]
    auc = _auc(gold, weak)
    margin_pairs = [(g, w) for g in gold for w in weak]
    margin_rate = (sum(1 for g, w in margin_pairs if g - w >= LIVE_MARGIN) / len(margin_pairs)) if margin_pairs else 0.0
    needing = [r for r in rows if r["title_score"] < 88]
    valid = sum(1 for r in needing if r["rewrite_valid"])
    rewrite_rate = valid / len(needing) if needing else 1.0
    live_fail_rows = [r for r in rows if r["live_title_plugin_fails"]]
    res = {
        "count": len(rows),
        "elapsed_sec": round(elapsed, 3),
        "drive_unchanged": drive_unchanged,
        "files_snapshotted": len(before),
        "auc_gold_vs_weak": round(auc, 4),
        "margin_separation_rate": round(margin_rate, 4),
        "weak_scores": weak,
        "gold_scores": gold,
        "rewrites_needed": len(needing),
        "rewrites_valid": valid,
        "rewrite_validity_rate": round(rewrite_rate, 4),
        "live_title_fail_rows": [(r["folder_key"], r["live_title_plugin_fails"]) for r in live_fail_rows],
        "mean_title_score": round(sum(r["title_score"] for r in rows) / max(1, len(rows)), 2),
        "rows": rows,
    }
    res["live_component"] = 0.5 * margin_rate + 0.5 * rewrite_rate
    if write_outputs:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)
        _safe_out(STAGING_DIR / "live_65_seo_scores.json").write_text(
            json.dumps({k: v for k, v in res.items()}, indent=2, ensure_ascii=False), encoding="utf-8")
        _safe_out(STAGING_DIR / "live_65_seo_report.md").write_text(_live_report_md(res), encoding="utf-8")
    return res


def _live_report_md(res: Dict[str, Any]) -> str:
    rows = sorted(res["rows"], key=lambda r: (r["title_score"], r["folder_key"]))
    lines = [
        f"# Live MakerWorld Catalog SEO Sweep ({res['count']} live models, read-only)",
        "",
        f"- Mean title score: **{res['mean_title_score']}** | Gold-vs-weak AUC: **{res['auc_gold_vs_weak']}** | "
        f"Rewrite validity: **{res['rewrites_valid']}/{res['rewrites_needed']}** | Drive unchanged: **{res['drive_unchanged']}** "
        f"({res['files_snapshotted']} files stat-verified) | Sweep time: {res['elapsed_sec']}s",
        f"- Live titles with plugin FAIL (title-only): {len(res['live_title_fail_rows'])} {res['live_title_fail_rows']}",
        "- `draft_tags` come from each package's `MODEL_LISTING.md` (pre-upload drafts; MakerWorld trims to 10 at upload),",
        "  so listing scores are advisory. Title scores reflect the exact LIVE MakerWorld title.",
        "",
        "## Lowest title scores first (biggest search-first upside)",
        "",
        "| # | Folder | Live title | Len | Title score | Findings | Suggested rewrite (score) | Listing score |",
        "| ---: | :--- | :--- | ---: | ---: | :--- | :--- | ---: |",
    ]
    for i, r in enumerate(rows, 1):
        sug = "(keep)" if r["suggested_title"] == r["title"] else f"{r['suggested_title']} ({r['suggested_title_score']})"
        lines.append(
            f"| {i} | `{r['folder_key'][:40]}` | {r['title'].replace('|', '&#124;')} | {r['title_len']} | {r['title_score']} | "
            f"{', '.join(r['title_findings']) or '-'} | {sug.replace('|', '&#124;')} | {r['listing_score']} |"
        )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 4. Drop-in compatibility + runtime
# ---------------------------------------------------------------------------


def bench_dropin() -> Dict[str, Any]:
    checks: Dict[str, bool] = {}
    sig = inspect.signature(plug.run_seo_checks_v2)
    want = {"report", "title", "tags", "description", "is_grimdad", "has_a1_mini_profile", "is_ip_safe_line", "package_name"}
    checks["signature"] = want <= set(sig.parameters)
    rep = _new_report("dropin")
    n0 = len(rep.findings)
    plug.run_seo_checks_v2(rep, title=GOLD[4]["title"], tags=GOLD[4]["tags"], description=GOLD[4]["description"],
                           is_grimdad=True, has_a1_mini_profile=True, is_ip_safe_line=True, package_name=GOLD[4]["package_name"])
    statuses = {f.status for f in rep.findings}
    checks["appends_findings"] = (
        len(rep.findings) > n0 and statuses <= {"PASS", "FAIL", "WARN"}
        and all(f.rule_id.startswith("seo_") for f in rep.findings) and "seo" in rep.metrics
    )
    try:
        legacy = rep.to_legacy_report()
        md = rep.to_markdown()
        d = rep.to_dict()
        checks["serializers"] = bool(legacy.rows if hasattr(legacy, "rows") else True) and "seo_" in md and d["verdict"] in ("READY", "BLOCKED")
    except Exception:
        checks["serializers"] = False
    # Runtime: full listing through plugin
    fx_all = GOLD + ADVERSARIAL
    t0 = time.perf_counter()
    n = 0
    for _ in range(5):
        for fx in fx_all:
            _plugin_run(fx)
            n += 1
    per_ms = (time.perf_counter() - t0) * 1000.0 / n
    checks["runtime"] = per_ms < RUNTIME_BUDGET_MS
    runtime_frac = 1.0 if per_ms <= RUNTIME_BUDGET_MS else max(0.0, 1.0 - (per_ms - RUNTIME_BUDGET_MS) / 12.0)
    score = (sum(checks[k] for k in ("signature", "appends_findings", "serializers")) + runtime_frac) / 4.0
    return {"score": score, "checks": checks, "per_listing_ms": round(per_ms, 3)}


def run_benchmark(write_outputs: bool = True, drive_root: Optional[Path] = None) -> Dict[str, Any]:
    adv = bench_adversarial()
    gold = bench_gold()
    live = bench_live(drive_root, write_outputs=write_outputs)
    drop = bench_dropin()
    S = 35 * adv["recall"] + 30 * gold["rate"] + 20 * live["live_component"] + 15 * drop["score"]
    out = {
        "S": round(S, 3),
        "adversarial_recall": round(adv["recall"], 4),
        "gold_rate": round(gold["rate"], 4),
        "live_component": round(live["live_component"], 4),
        "dropin_score": round(drop["score"], 4),
        "gold_zero_fp": all(not r["fails"] for r in gold["rows"]),
        "drive_unchanged": live["drive_unchanged"],
        "live_count": live["count"],
        "adversarial": {k: v for k, v in adv.items() if k != "rows"},
        "gold": gold,
        "live_summary": {k: v for k, v in live.items() if k != "rows"},
        "dropin": drop,
    }
    if write_outputs:
        _safe_out(STAGING_DIR / "benchmark_results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


if __name__ == "__main__":
    r = run_benchmark()
    brief = {k: r[k] for k in ("S", "adversarial_recall", "gold_rate", "live_component", "dropin_score",
                               "gold_zero_fp", "drive_unchanged", "live_count")}
    print(json.dumps(brief, indent=2))
    print("MISSED:", json.dumps(r["adversarial"]["missed"], indent=1, ensure_ascii=False))
    print("GOLD:", json.dumps([(g["id"], g["score"], g["fails"], g["warns"]) for g in r["gold"]["rows"]], ensure_ascii=False))
    ls = r["live_summary"]
    print("SPECIFICITY:", r["adversarial"]["specificity"], r["adversarial"]["control_fps"], "raw recall", r["adversarial"]["raw_recall"])
    print("LIVE:", ls["auc_gold_vs_weak"], "margin", ls["margin_separation_rate"], ls["weak_scores"], ls["gold_scores"], ls["rewrites_valid"], "/", ls["rewrites_needed"],
          "fails:", ls["live_title_fail_rows"])
    print("DROPIN:", r["dropin"])
