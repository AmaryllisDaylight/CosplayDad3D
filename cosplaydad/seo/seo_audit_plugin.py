#!/usr/bin/env python3
"""
`cd3d audit --v2` MakerWorld SEO Plugin (`seo_audit_plugin`)
============================================================
Zero-breaking-change drop-in for `cosplaydad/publishing/audit_rules_v2.py`.

Integration (seo_sprint_07_integrate) is a 3-line change inside
`run_audit_v2(...)` after the DOCX/BOM suite:

    from cosplaydad.publishing.mw_seo_plugin import run_seo_checks_from_package
    run_seo_checks_from_package(report, pkg_dir)

or, when the caller already extracted title/tags/description:

    run_seo_checks_v2(report, title=..., tags=..., description=..., ...)

Severity contract (keeps LIVE gold winners at 0 false-positive FAILs):
  FAIL -> hard contract breaks only: title > 50 chars, tags > 10 (or < 8),
          missing `grimdad` tag on GrimDad/MW_5XX, VelvetCaliper/Nora leak,
          banned IP tokens on GrimDad / IP-safe lines.
  WARN -> every optimization hint (codename lead, academic lead, duplicate
          tags, missing A1 Mini profile, weak description hook, ...).
  PASS -> one summary row per component that has no findings.
Only `report.add(...)` and `report.metrics[...]` are touched.
"""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:  # package-relative when promoted, flat import inside the lab
    from .mw_seo_engine import SeoAuditResult, detect_is_grimdad, score_listing_seo
except ImportError:  # pragma: no cover
    from mw_seo_engine import SeoAuditResult, detect_is_grimdad, score_listing_seo  # type: ignore

SEO_DOMAIN = "MakerWorld SEO"
_HARD_FAIL_RULES = {
    "seo_title_missing",
    "seo_title_length",
    "seo_tags_count",
    "seo_tags_grimdad_missing",
    "seo_nora_leak",
    "seo_ip_banned",
    "seo_tags_ip",
    "seo_desc_ip",
}
_COMPONENT_LABEL = {
    "title": "SEO Title (search-first)",
    "tags": "SEO 10-Tag Slot Rubric",
    "description": "SEO Description Hook",
    "profile": "SEO A1 Mini Filter Profile",
    "collection": "SEO Collection Cross-Links",
}


def _status_for(finding: Any) -> str:
    if finding.hard_fail and finding.rule_id in _HARD_FAIL_RULES:
        return "FAIL"
    return "WARN"


def run_seo_checks_v2(
    report: Any,
    *,
    title: str,
    tags: Optional[Sequence[str]],
    description: Optional[str] = None,
    is_grimdad: Optional[bool] = None,
    has_a1_mini_profile: Optional[bool] = None,
    is_ip_safe_line: Optional[bool] = None,
    package_name: str = "",
) -> SeoAuditResult:
    """Run the MakerWorld SEO suite and append findings to an `AuditReportV2` (duck-typed)."""
    t0 = time.perf_counter()
    pkg = package_name or getattr(report, "package_name", "") or ""
    grim = detect_is_grimdad(pkg, title or "", tags) if is_grimdad is None else bool(is_grimdad)
    res = score_listing_seo(
        title or "",
        list(tags) if tags is not None else None,
        description,
        is_grimdad=grim,
        has_a1_mini_profile=has_a1_mini_profile,
        is_ip_safe_line=is_ip_safe_line,
        package_name=pkg,
    )
    by_comp: Dict[str, List[Any]] = {}
    for fd in res.findings:
        if fd.severity == "info":
            continue
        by_comp.setdefault(fd.component, []).append(fd)
        report.add(
            fd.rule_id,
            SEO_DOMAIN,
            _COMPONENT_LABEL.get(fd.component, f"SEO {fd.component}"),
            fd.evidence[:200] if fd.evidence else (title or "")[:120],
            fd.message,
            _status_for(fd),
            note=f"[{fd.severity}] {fd.message}",
            remediation=fd.remediation,
        )
    for comp, score in res.component_scores.items():
        if comp not in by_comp:
            report.add(
                f"seo_{comp}_ok",
                SEO_DOMAIN,
                _COMPONENT_LABEL.get(comp, f"SEO {comp}"),
                (title or "")[:120] if comp == "title" else f"{comp} checked",
                f"score {score}/100",
                "PASS",
            )
    # Summary row (WARN when listing would benefit from the suggested rewrite)
    summary_status = "PASS" if res.score_0_100 >= 80 or res.hard_fails else "WARN"
    report.add(
        "seo_listing_score",
        SEO_DOMAIN,
        "SEO Listing Score (MakerWorld exact-match)",
        f"{len(title or '')}/50 chars, {len(tags or [])} tags",
        f"{res.score_0_100}/100 grade {res.grade}",
        summary_status,
        note=("" if res.suggested_title == title else f"Suggested title: {res.suggested_title!r}"),
        remediation=("" if res.suggested_title == title else f"Consider: {res.suggested_title}"),
    )
    metrics = getattr(report, "metrics", None)
    if isinstance(metrics, dict):
        metrics["seo"] = {
            "score": res.score_0_100,
            "grade": res.grade,
            "component_scores": res.component_scores,
            "suggested_title": res.suggested_title,
            "suggested_tags": res.suggested_tags,
            "hard_fail_rules": sorted({f.rule_id for f in res.hard_fails}),
            "is_grimdad": grim,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }
    return res


# ---------------------------------------------------------------------------
# Optional package-level extractor (read-only) for `cd3d audit <pkg> --v2`
# ---------------------------------------------------------------------------

_TAGS_LINE_RES = (
    re.compile(r"(?im)^[\-\*\s]*\**Tags[^:\n]*:\**\s*`?([^`\n]+)`?"),
    re.compile(r"(?im)^Tags\s*\([^)]*\)\s*:\s*(.+)$"),
)
_TITLE_RES = (
    re.compile(r"(?im)^[\-\*\s]*\**(?:Primary|Option\s*1)\s*\[[^\]]*\]\**\s*:\s*\**`?([^`\n]+?)`?\**\s*$"),
    re.compile(r"(?im)^[\-\*\s]*\**(?:MakerWorld\s+)?Title\**\s*:\s*`?([^`\n]+?)`?\s*$"),
)


def extract_listing_fields(text: str) -> Dict[str, Any]:
    """Pull title / tags / description out of MODEL_LISTING.md-style text."""
    out: Dict[str, Any] = {"title": "", "tags": None, "description": None}
    for rx in _TITLE_RES:
        m = rx.search(text)
        if m:
            out["title"] = m.group(1).strip().strip("*").strip()
            break
    for rx in _TAGS_LINE_RES:
        m = rx.search(text)
        if m:
            out["tags"] = [t.strip() for t in m.group(1).strip().strip("`").split(",") if t.strip()]
            break
    m = re.search(r"(?ims)^##\s*(?:Overview|Description)[^\n]*\n(.+?)(?:^##\s|\Z)", text)
    if m:
        out["description"] = m.group(1).strip()
    return out


def detect_a1_mini_profile(pkg_dir: Path) -> Optional[bool]:
    """Read-only filename sniff for an A1 Mini `.3mf` profile inside a package."""
    pkg_dir = Path(pkg_dir)
    if not pkg_dir.is_dir():
        return None
    found_any = False
    for sub in ("MakerWorld_Ready", "06_Bambu_3MF_Profile", "."):
        d = pkg_dir / sub
        if not d.is_dir():
            continue
        for p in d.glob("*.3mf"):
            found_any = True
            if re.search(r"a1[\s_-]?mini|a1m(?![a-z])", p.name, re.I):
                return True
    return False if found_any else None


def run_seo_checks_from_package(report: Any, pkg_dir: Path, *, title_override: Optional[str] = None) -> Optional[SeoAuditResult]:
    """Extract fields read-only from `MODEL_LISTING.md` and run `run_seo_checks_v2`."""
    pkg_dir = Path(pkg_dir)
    ml = pkg_dir / "MODEL_LISTING.md"
    if not ml.is_file():
        report.add("seo_listing_source", SEO_DOMAIN, "SEO Listing Source", "MODEL_LISTING.md", "MISSING", "WARN",
                   note="No MODEL_LISTING.md to SEO-audit")
        return None
    fields = extract_listing_fields(ml.read_text(encoding="utf-8", errors="ignore"))
    return run_seo_checks_v2(
        report,
        title=title_override or fields["title"],
        tags=fields["tags"],
        description=fields["description"],
        is_grimdad=None,
        has_a1_mini_profile=detect_a1_mini_profile(pkg_dir),
        is_ip_safe_line=None,
        package_name=pkg_dir.name,
    )
