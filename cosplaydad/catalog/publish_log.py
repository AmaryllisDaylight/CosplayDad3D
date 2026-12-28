#!/usr/bin/env python3
"""
Muse Publish-Log Ingestion for @CosplayDad3D / MakerWorld (`cosplaydad.catalog.publish_log`)
=============================================================================================
Reads the append-only Muse-owned publish log at:
    `!cosplaydad3d/10_Muse_social_media_tracking/MakerWorld_Publish_Log.md`

Expected row format (plain pipe-delimited or Markdown table row):
    date | folder_key | short_id | status | title | url | notes

Valid statuses:
    - `LIVE`       -> Promotes into `live_makerworld_links.json`, `pipeline_state.json`
                      (`published_mw=True`, `publish_status="LIVE"`), stamps IG/FB guides
                      and `MakerWorld_Bio_Link_Hub_Preview.html` / `pwa_public/links.html`.
                      If a `LIVE` row has a pending/empty URL (e.g. `(live, exact URL pending readback)`),
                      marks `published_mw=True` (`publish_status="LIVE"`, `url_pending_stamp=True`)
                      so the model stays out of the upload queue and logs it under `live_url_pending`
                      until the exact public URL is appended.
    - `VERIFYING`  -> Records `publish_status="VERIFYING"`, `published_mw=False` in
                      `pipeline_state.json`. Never re-queues, never marks published.
    - `RESTRICTED` -> Records `publish_status="RESTRICTED"`, `published_mw=False` in
                      `pipeline_state.json`. Removes any live entry from
                      `live_makerworld_links.json` and bio link hub. Never re-queues,
                      never marks published.
    - `WITHDRAWN`  -> Records `publish_status="WITHDRAWN"`, `published_mw=False` in
                      `pipeline_state.json`. Removes any live entry from
                      `live_makerworld_links.json` and bio link hub and excludes from
                      active upload / verifying queues.
    - `DRAFT`      -> Records `publish_status="DRAFT"`, `published_mw=False` in
                      `pipeline_state.json`. Never marks published.

Safety & Idempotency Guarantees:
    - Exact Drive folder name (`folder_key`) is the canonical key.
    - Multiple chronological rows for the same `folder_key` are folded in file order so
      lifecycle transitions (e.g., `VERIFYING` -> `LIVE`, `LIVE` -> `RESTRICTED`) work
      cleanly in an append-only file.
    - URL Conflict Guard: Never silently overwrites a different existing URL in
      `live_makerworld_links.json`, `pipeline_state.json`, or across log rows. Conflicts
      are reported loudly unless explicitly resolved via `resolve_conflicts=[folder_key]`.
    - Idempotent: Re-running sync produces zero duplicate entries and avoids rewriting
      already-stamped `.docx`/`.html` files.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import urlsplit, urlunsplit

import docx

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.publishing.url_stamper import (
    load_or_init_registry,
    remove_bio_link_hub_card,
    scrub_url_from_guides,
    stamp_makerworld_url,
    validate_makerworld_model_url,
)

PUBLISH_LOG_REL_PATH = Path("10_Muse_social_media_tracking") / "MakerWorld_Publish_Log.md"

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_EMPTY_TOKENS = {"", "-", "—", "n/a", "na", "none", "tbd", "pending"}
_MW_MODEL_ID_RE = re.compile(
    r"^https?://(?:www\.)?makerworld\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?models/(\d+)(?:[-/?#]|$)",
    re.IGNORECASE,
)


@dataclass
class PublishLogRow:
    line_no: int
    date: str
    folder_key: str
    short_id: str
    status: str  # Canonical: LIVE | VERIFYING | RESTRICTED | WITHDRAWN | DRAFT
    title: str
    url: str
    notes: str
    raw_status: str = ""


def _is_placeholder_url(raw: str) -> bool:
    """Return True for empty tokens, parenthetical status notes, or Creator Center dashboard links."""
    s = (raw or "").strip()
    low = s.lower()
    if low in _EMPTY_TOKENS:
        return True
    if s.startswith("(") and s.endswith(")") and "http://" not in low and "https://" not in low:
        return True
    if "/my/creator-center" in low:
        return True
    return False


def extract_makerworld_model_id(url: str) -> str:
    """Extract numeric MakerWorld model ID from a public `/models/<id>...` URL, or ''."""
    s = (url or "").strip()
    m = _MW_MODEL_ID_RE.match(s)
    return m.group(1) if m else ""


def _has_url_slug(url: str) -> bool:
    s = (url or "").strip()
    m = re.match(
        r"^https?://(?:www\.)?makerworld\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?models/\d+-(.+)$",
        s,
        re.IGNORECASE,
    )
    return bool(m and m.group(1).strip("/"))


def normalize_url(url: str) -> str:
    """Normalize a URL for reliable equality & conflict comparison."""
    raw = (url or "").strip()
    if _is_placeholder_url(raw):
        return ""
    if raw.lower().startswith("http://"):
        raw = "https://" + raw[7:]
    parts = urlsplit(raw)
    scheme = parts.scheme.lower() or "https"
    netloc = parts.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = parts.path.rstrip("/")
    return urlunsplit((scheme, netloc, path, "", ""))


def urls_conflict(url_a: str, url_b: str) -> bool:
    """
    Return True ONLY when two real public URLs refer to genuinely different listings.
    Placeholder notes, creator-center links, and same-numeric-ID slug updates (e.g.
    in-place title edits or bare-ID -> slugged URL) are NOT conflicts.
    """
    na = normalize_url(url_a)
    nb = normalize_url(url_b)
    if not na or not nb or na == nb:
        return False
    id_a = extract_makerworld_model_id(na)
    id_b = extract_makerworld_model_id(nb)
    if id_a and id_b and id_a == id_b:
        return False
    return True


def normalize_status(raw_status: str) -> Optional[str]:
    """Map status cell to canonical LIVE / VERIFYING / RESTRICTED / WITHDRAWN / DRAFT (or None)."""
    tok = re.sub(r"[^A-Z0-9_/ -]+", "", (raw_status or "").strip().upper())
    if not tok:
        return None
    if tok == "LIVE" or tok.startswith("LIVE "):
        return "LIVE"
    if tok.startswith("VERIFY"):
        return "VERIFYING"
    if tok.startswith("RESTRICT") or "APPEAL" in tok:
        return "RESTRICTED"
    if tok.startswith("WITHDRAW") or tok in ("REVOKED", "DELETED", "PULLED"):
        return "WITHDRAWN"
    if tok == "DRAFT" or tok.startswith("DRAFT "):
        return "DRAFT"
    return None


def _clean_cell(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s.startswith("`") and s.endswith("`"):
        s = s[1:-1].strip()
    return s


def _clean_url_cell(val: str) -> str:
    s = _clean_cell(val)
    # Unwrap markdown link `[label](url)` if Muse wrote one
    md_m = re.match(r"^\[[^\]]*\]\((https?://[^)\s]+)\)$", s)
    if md_m:
        s = md_m.group(1).strip()
    if _is_placeholder_url(s):
        return ""
    return s


def parse_makerworld_publish_log(log_path: Path) -> Tuple[List[PublishLogRow], List[Dict[str, Any]]]:
    """
    Parse `MakerWorld_Publish_Log.md` into ordered `PublishLogRow` entries plus any parse warnings.
    Supports both Markdown table rows (`| a | b | ... |`) and bare pipe lines (`a | b | ...`).
    """
    rows: List[PublishLogRow] = []
    warnings: List[Dict[str, Any]] = []
    if not log_path.exists():
        return rows, warnings

    for idx, raw_line in enumerate(log_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith(("#", ">", "<!--", "```")):
            continue
        if "|" not in line:
            continue

        # Strip optional leading bullet (`- `) and leading/trailing table pipes (`|`)
        if line.startswith("- "):
            line = line[2:].strip()
        if line.startswith("|"):
            line = line[1:]
        if line.endswith("|"):
            line = line[:-1]

        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 4:
            continue

        # Skip markdown table header and separator rows
        first_low = _clean_cell(cells[0]).lower()
        if first_low in ("date", "posted", "publish_date") or set(first_low) <= {"-", ":"}:
            continue
        if all(set(c.strip()) <= {"-", ":"} for c in cells if c.strip()):
            continue

        # Pad to 7 columns; if a title contains an unescaped pipe (e.g. "Pipes & Drums 28mm | GrimDad"),
        # locate the real URL/placeholder column and re-join the title segments cleanly!
        if len(cells) < 7:
            cells.extend([""] * (7 - len(cells)))
        elif len(cells) > 7:
            def _looks_like_url_or_placeholder(c: str) -> bool:
                cc = _clean_cell(c)
                return (
                    cc.startswith(("http://", "https://"))
                    or bool(re.match(r"^\[[^\]]*\]\(https?://[^)\s]+\)$", cc))
                    or _is_placeholder_url(cc)
                )

            if not _looks_like_url_or_placeholder(cells[5]):
                url_idx = next(
                    (i for i in range(6, len(cells)) if _looks_like_url_or_placeholder(cells[i])),
                    None,
                )
                if url_idx is not None:
                    cells = (
                        cells[:4]
                        + [" | ".join(cells[4:url_idx])]
                        + [cells[url_idx]]
                        + [" | ".join(cells[url_idx + 1 :])]
                    )
            if len(cells) > 7:
                cells = cells[:6] + [" | ".join(cells[6:])]

        date_s = _clean_cell(cells[0])
        folder_key = _clean_cell(cells[1])
        short_id = _clean_cell(cells[2])
        raw_status = _clean_cell(cells[3])
        title = _clean_cell(cells[4])
        url = _clean_url_cell(cells[5])
        notes = _clean_cell(cells[6])

        if not _DATE_RE.match(date_s):
            warnings.append(
                {
                    "line": idx,
                    "folder_key": folder_key,
                    "reason": f"Unrecognized date format {date_s!r} (expected YYYY-MM-DD)",
                }
            )
            continue

        status = normalize_status(raw_status)
        if status is None:
            warnings.append(
                {
                    "line": idx,
                    "folder_key": folder_key,
                    "reason": f"Invalid status {raw_status!r} (expected LIVE, VERIFYING, RESTRICTED, WITHDRAWN, or DRAFT)",
                }
            )
            continue

        if not folder_key:
            warnings.append(
                {
                    "line": idx,
                    "folder_key": "",
                    "reason": "Missing exact Drive folder_key",
                }
            )
            continue

        rows.append(
            PublishLogRow(
                line_no=idx,
                date=date_s,
                folder_key=folder_key,
                short_id=short_id,
                status=status,
                title=title,
                url=url,
                notes=notes,
                raw_status=raw_status,
            )
        )

    return rows, warnings


def _find_exact_model_folder(folder_key: str, drive_root: Path) -> Optional[Path]:
    """Resolve ONLY exact Drive folder names across the canonical CosplayDad3D buckets."""
    for bucket in (
        "04_MakerWorld_Models",
        "06_Parametric_Suites",
        "07_Universal_Tabletop_Base_And_Tray_Suite",
    ):
        cand = drive_root / bucket / folder_key
        if cand.is_dir():
            return cand
    return None


def _resolve_folder_key_and_dir(
    folder_key: str,
    row_url: str,
    drive_root: Path,
    live_models: Dict[str, Any],
    state_models: Dict[str, Any],
) -> Tuple[str, Optional[Path]]:
    """
    Resolve a log row's folder key:
    1. Exact Drive folder match (highest priority).
    2. Deterministic fallback by unique numeric MakerWorld model ID already registered
       in `live_makerworld_links.json` or `pipeline_state.json` (handles in-place edits
       logged for non-`MW_` folders such as `01_Universal_Miniature_Bases`).
    """
    exact = _find_exact_model_folder(folder_key, drive_root)
    if exact is not None:
        return folder_key, exact

    mid = extract_makerworld_model_id(row_url)
    if not mid:
        return folder_key, None

    matches: Dict[str, Path] = {}
    for k, entry in live_models.items():
        if not isinstance(entry, dict):
            continue
        if extract_makerworld_model_id(str(entry.get("url") or "")) == mid:
            cand = _find_exact_model_folder(k, drive_root)
            if cand is not None:
                matches[k] = cand
    if not matches:
        for k, entry in state_models.items():
            if not isinstance(entry, dict):
                continue
            if extract_makerworld_model_id(str(entry.get("makerworld_url") or "")) == mid:
                cand = _find_exact_model_folder(k, drive_root)
                if cand is not None:
                    matches[k] = cand

    if len(matches) == 1:
        canon_key, canon_dir = next(iter(matches.items()))
        return canon_key, canon_dir
    return folder_key, None


def _docx_contains_url(docx_path: Path, live_url: str) -> bool:
    if not docx_path.is_file():
        return True  # Nothing to verify if file doesn't exist yet
    try:
        doc = docx.Document(docx_path)
    except Exception:
        return False
    norm_target = normalize_url(live_url)
    for para in doc.paragraphs:
        if live_url in para.text or (norm_target and norm_target in para.text.lower()):
            return True
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if live_url in para.text or (norm_target and norm_target in para.text.lower()):
                        return True
    return False


def _is_fully_stamped(
    model_dir: Path,
    live_url: str,
    funnel_dir: Path,
    workspace_root: Path,
) -> bool:
    """Return True if IG guide, FB guide, Bio Link Hub HTML, and pwa_public/links.html all carry `live_url`."""
    hub_path = funnel_dir / "MakerWorld_Bio_Link_Hub_Preview.html"
    if hub_path.is_file():
        if live_url not in hub_path.read_text(encoding="utf-8", errors="ignore"):
            return False

    pwa_links = workspace_root / "pwa_public" / "links.html"
    if (workspace_root / "pwa_public").is_dir() and hub_path.is_file():
        if not pwa_links.is_file():
            return False
        if live_url not in pwa_links.read_text(encoding="utf-8", errors="ignore"):
            return False

    ig_docx = model_dir / "Instagram_Ready" / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    fb_docx = model_dir / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if ig_docx.is_file() and not _docx_contains_url(ig_docx, live_url):
        return False
    if fb_docx.is_file() and not _docx_contains_url(fb_docx, live_url):
        return False
    return True


def _load_json(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    if not path.is_file():
        return json.loads(json.dumps(default))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return json.loads(json.dumps(default))


def ingest_makerworld_publish_log(
    drive_root: Optional[Path] = None,
    workspace_root: Optional[Path] = None,
    log_path: Optional[Path] = None,
    resolve_conflicts: Optional[Iterable[str]] = None,
    stamp_guides: bool = True,
) -> Dict[str, Any]:
    """
    Ingest `!cosplaydad3d/10_Muse_social_media_tracking/MakerWorld_Publish_Log.md`
    into `live_makerworld_links.json`, `pipeline_state.json`, IG/FB `.docx` guides,
    and `MakerWorld_Bio_Link_Hub_Preview.html` + `pwa_public/links.html`.
    """
    droot = Path(drive_root) if drive_root else find_drive_root()
    ws_root = Path(workspace_root) if workspace_root else find_workspace_root()
    lpath = Path(log_path) if log_path else (droot / PUBLISH_LOG_REL_PATH)
    resolved_set: Set[str] = {k.strip() for k in (resolve_conflicts or []) if k and k.strip()}

    result: Dict[str, Any] = {
        "log_path": str(lpath),
        "log_exists": lpath.is_file(),
        "rows_parsed": 0,
        "unique_folders": 0,
        "promoted_live": [],
        "already_live": [],
        "live_url_pending": [],
        "stamped_guides": [],
        "verifying": [],
        "edit_verifying": [],
        "restricted": [],
        "withdrawn": [],
        "draft": [],
        "conflicts": [],
        "resolved_conflicts": [],
        "parse_warnings": [],
    }

    if not lpath.is_file():
        return result

    rows, parse_warnings = parse_makerworld_publish_log(lpath)
    result["rows_parsed"] = len(rows)
    result["parse_warnings"] = parse_warnings
    if not rows:
        return result

    funnel_dir = droot / "08_Instagram_Advertising_And_MakerWorld_Funnel"
    reg_path, reg_data = load_or_init_registry(funnel_dir)
    live_models: Dict[str, Any] = reg_data.setdefault("models", {})

    state_path = droot / "pipeline_state.json"
    state_data = _load_json(state_path, {"models": {}})
    state_models: Dict[str, Any] = state_data.setdefault("models", {})

    # Fold rows chronologically per resolved canonical folder_key; detect genuine intra-log URL conflicts
    latest_by_folder: Dict[str, PublishLogRow] = {}
    last_live_by_folder: Dict[str, PublishLogRow] = {}
    resolved_dirs: Dict[str, Optional[Path]] = {}
    intra_conflicts: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        canon_key, model_dir = _resolve_folder_key_and_dir(
            row.folder_key,
            row.url,
            droot,
            live_models,
            state_models,
        )
        resolved_dirs[canon_key] = model_dir
        prev = latest_by_folder.get(canon_key)
        if prev is not None:
            if urls_conflict(prev.url, row.url) and canon_key not in resolved_set and row.folder_key not in resolved_set:
                intra_conflicts[canon_key] = {
                    "folder_key": canon_key,
                    "short_id": row.short_id,
                    "status": row.status,
                    "source": "publish_log_internal",
                    "existing_url": prev.url,
                    "log_url": row.url,
                    "line_no": row.line_no,
                    "action": "blocked_url_overwrite",
                    "message": (
                        f"Publish log has conflicting URLs for {canon_key} "
                        f"(line {prev.line_no}: {prev.url} vs line {row.line_no}: {row.url}). "
                        f"Re-run with --resolve-url-conflict {canon_key} to accept the newer URL."
                    ),
                }
                continue
            # If the newer row has a bare URL for the same model ID while the earlier row had a slug, preserve slug
            if (
                prev.url
                and row.url
                and extract_makerworld_model_id(prev.url)
                and extract_makerworld_model_id(prev.url) == extract_makerworld_model_id(row.url)
                and _has_url_slug(prev.url)
                and not _has_url_slug(row.url)
            ):
                row = PublishLogRow(
                    line_no=row.line_no,
                    date=row.date,
                    folder_key=canon_key,
                    short_id=row.short_id,
                    status=row.status,
                    title=row.title,
                    url=prev.url,
                    notes=row.notes,
                    raw_status=row.raw_status,
                )
        if row.status == "LIVE" and row.url:
            last_live_by_folder[canon_key] = row
        elif row.status in ("RESTRICTED", "WITHDRAWN"):
            last_live_by_folder.pop(canon_key, None)
        latest_by_folder[canon_key] = row

    result["unique_folders"] = len(latest_by_folder)

    reg_dirty = False
    state_dirty = False
    now_iso = dt.datetime.now().isoformat(timespec="seconds")

    for folder_key, row in latest_by_folder.items():
        if folder_key in intra_conflicts:
            result["conflicts"].append(intra_conflicts[folder_key])
            continue

        model_dir = resolved_dirs.get(folder_key) or _find_exact_model_folder(folder_key, droot)
        if model_dir is None:
            result["conflicts"].append(
                {
                    "folder_key": folder_key,
                    "short_id": row.short_id,
                    "status": row.status,
                    "source": "folder_lookup",
                    "existing_url": "",
                    "log_url": row.url,
                    "line_no": row.line_no,
                    "action": "skipped_missing_folder",
                    "message": (
                        f"Exact Drive folder {folder_key!r} (line {row.line_no}) not found under "
                        f"04_MakerWorld_Models/, 06_Parametric_Suites/, or 07_Universal_Tabletop_Base_And_Tray_Suite/."
                    ),
                }
            )
            continue

        existing_live = live_models.get(folder_key) if isinstance(live_models.get(folder_key), dict) else {}
        existing_state = state_models.get(folder_key) if isinstance(state_models.get(folder_key), dict) else {}
        existing_url = str(existing_live.get("url") or existing_state.get("makerworld_url") or "").strip()
        if _is_placeholder_url(existing_url):
            existing_url = ""

        has_url_conflict = urls_conflict(existing_url, row.url)
        is_resolved = folder_key in resolved_set or row.folder_key in resolved_set

        if has_url_conflict and not is_resolved:
            result["conflicts"].append(
                {
                    "folder_key": folder_key,
                    "short_id": row.short_id,
                    "status": row.status,
                    "source": "registry_vs_publish_log",
                    "existing_url": existing_url,
                    "log_url": row.url,
                    "line_no": row.line_no,
                    "action": "kept_existing_url_conflict_reported",
                    "message": (
                        f"URL conflict for {folder_key}: existing registry has {existing_url} "
                        f"but Muse log line {row.line_no} ({row.status}) has {row.url}. "
                        f"Existing URL preserved; pass --resolve-url-conflict {folder_key} to accept log URL."
                    ),
                }
            )
            # Even when URL is in conflict, NEVER leave a RESTRICTED, VERIFYING, or WITHDRAWN item
            # queued as ready_to_upload or marked published_mw=True!
            if row.status in ("VERIFYING", "RESTRICTED", "WITHDRAWN"):
                st_entry = state_models.setdefault(folder_key, {})
                st_entry["published_mw"] = False
                st_entry["completed"] = False
                st_entry["publish_status"] = row.status
                st_entry["publish_date"] = row.date
                if row.notes:
                    st_entry["publish_notes"] = row.notes
                if row.title and not st_entry.get("makerworld_title"):
                    st_entry["makerworld_title"] = row.title
                state_dirty = True
                if row.status in ("RESTRICTED", "WITHDRAWN"):
                    if folder_key in live_models:
                        del live_models[folder_key]
                        reg_dirty = True
                    remove_bio_link_hub_card(
                        funnel_dir=funnel_dir,
                        workspace_root=ws_root,
                        folder_name=folder_key,
                        stale_url=existing_url,
                    )
                    result["restricted" if row.status == "RESTRICTED" else "withdrawn"].append(folder_key)
                else:
                    result["verifying"].append(folder_key)
            continue

        if has_url_conflict and is_resolved:
            result["resolved_conflicts"].append(
                {
                    "folder_key": folder_key,
                    "status": row.status,
                    "replaced_url": existing_url,
                    "accepted_url": row.url,
                }
            )

        # ---- LIVE ----
        if row.status == "LIVE":
            effective_url = row.url
            # Preserve existing slug if log only recorded bare numeric model URL for the exact same ID
            if (
                existing_url
                and effective_url
                and extract_makerworld_model_id(existing_url)
                and extract_makerworld_model_id(existing_url) == extract_makerworld_model_id(effective_url)
                and _has_url_slug(existing_url)
                and not _has_url_slug(effective_url)
            ):
                effective_url = existing_url
            elif not effective_url and existing_url:
                effective_url = existing_url

            if not effective_url:
                # Model is confirmed LIVE on MakerWorld, but exact public URL is pending readback.
                # Mark published_mw=True in pipeline_state so it never stays stuck in Verifying or Tier 1,
                # and record in live_url_pending so stamping happens automatically once the URL is appended.
                st_entry = state_models.setdefault(folder_key, {})
                desired_title = row.title or str(st_entry.get("makerworld_title") or "").strip()
                updates = {
                    "completed": True,
                    "published_mw": True,
                    "publish_status": "LIVE",
                    "printed": True,
                    "makerworld_url": "",
                    "url_pending_stamp": True,
                    "publish_date": row.date,
                }
                if desired_title:
                    updates["makerworld_title"] = desired_title
                if row.notes:
                    updates["publish_notes"] = row.notes
                if not st_entry.get("completed_date"):
                    updates["completed_date"] = row.date
                for k, v in updates.items():
                    if st_entry.get(k) != v:
                        st_entry[k] = v
                        state_dirty = True
                result["live_url_pending"].append(folder_key)
                continue

            try:
                validated_url = validate_makerworld_model_url(effective_url)
            except ValueError as exc:
                result["conflicts"].append(
                    {
                        "folder_key": folder_key,
                        "short_id": row.short_id,
                        "status": row.status,
                        "source": "invalid_url",
                        "existing_url": existing_url,
                        "log_url": effective_url,
                        "line_no": row.line_no,
                        "action": "skipped_invalid_url",
                        "message": str(exc),
                    }
                )
                continue

            was_live_same_url = (
                folder_key in live_models
                and normalize_url(str(live_models[folder_key].get("url", ""))) == normalize_url(validated_url)
            )
            title_changed = bool(
                row.title
                and folder_key in live_models
                and str(live_models[folder_key].get("mw_title") or "").strip() != row.title
            )
            needs_stamp = stamp_guides and (
                not was_live_same_url
                or title_changed
                or not _is_fully_stamped(model_dir, validated_url, funnel_dir, ws_root)
            )

            if needs_stamp:
                # Persist any pending deletions/edits to reg_path before stamp_makerworld_url reads it
                if reg_dirty:
                    reg_data["updated_at"] = now_iso
                    reg_path.write_text(json.dumps(reg_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                    reg_dirty = False
                if state_dirty:
                    state_data["updated_at"] = now_iso
                    state_path.write_text(json.dumps(state_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                    state_dirty = False

                stamp_makerworld_url(
                    target=folder_key,
                    raw_url=validated_url,
                    drive_root=droot,
                    workspace_root=ws_root,
                    short_id_override=row.short_id or None,
                    title_override=row.title or None,
                    publish_date=row.date,
                    publish_notes=row.notes,
                    run_downstream_sync=False,
                )
                # Reload mutated files so subsequent loop iterations stay consistent
                _, reg_data = load_or_init_registry(funnel_dir)
                live_models = reg_data.setdefault("models", {})
                state_data = _load_json(state_path, {"models": {}})
                state_models = state_data.setdefault("models", {})
                result["stamped_guides"].append(folder_key)
            elif not was_live_same_url or title_changed:
                # Lightweight registry update (when stamp_guides=False, e.g. dry-ish tests)
                live_models[folder_key] = {
                    "short_id": row.short_id or existing_live.get("short_id") or folder_key,
                    "mw_title": row.title or existing_live.get("mw_title") or folder_key.replace("_", " "),
                    "url": validated_url,
                    "dm_keyword": str(existing_live.get("dm_keyword") or ""),
                    "updated_at": now_iso,
                }
                reg_dirty = True

            # Ensure pipeline_state.json reflects LIVE cleanly & idempotently
            st_entry = state_models.setdefault(folder_key, {})
            desired_title = (
                str(live_models.get(folder_key, {}).get("mw_title") or "").strip()
                or row.title
                or str(st_entry.get("makerworld_title") or "").strip()
            )
            updates = {
                "completed": True,
                "published_mw": True,
                "publish_status": "LIVE",
                "printed": True,
                "makerworld_url": validated_url,
                "makerworld_title": desired_title,
                "publish_date": row.date,
            }
            if row.notes:
                updates["publish_notes"] = row.notes
            if not st_entry.get("completed_date"):
                updates["completed_date"] = row.date
            if st_entry.get("url_pending_stamp"):
                st_entry.pop("url_pending_stamp", None)
                state_dirty = True
            for pending_k in ("edit_verifying", "pending_edit_title", "pending_edit_date", "pending_edit_notes"):
                if pending_k in st_entry:
                    st_entry.pop(pending_k, None)
                    state_dirty = True
            for k, v in updates.items():
                if st_entry.get(k) != v:
                    st_entry[k] = v
                    state_dirty = True

            if was_live_same_url:
                result["already_live"].append(folder_key)
            else:
                result["promoted_live"].append(folder_key)

        # ---- VERIFYING ----
        elif row.status == "VERIFYING":
            # In-place edits on an already-LIVE listing (same numeric MakerWorld model ID) keep the
            # old version LIVE on MakerWorld until verifying clears — NEVER wipe it from live links
            # or links.html! Only initial unpublished submissions move to publish_status="VERIFYING".
            prior_live = last_live_by_folder.get(folder_key)
            prior_live_url = (prior_live.url if prior_live else "") or (
                existing_url if folder_key in live_models else ""
            )
            row_mid = extract_makerworld_model_id(row.url)
            prior_mid = extract_makerworld_model_id(prior_live_url)
            is_live_edit = bool(prior_live_url and row_mid and prior_mid and row_mid == prior_mid)

            if is_live_edit:
                st_entry = state_models.setdefault(folder_key, {})
                live_title = (
                    str(existing_live.get("mw_title") or "").strip()
                    or (prior_live.title if prior_live else "")
                    or str(st_entry.get("makerworld_title") or "").strip()
                )
                desired = {
                    "completed": True,
                    "published_mw": True,
                    "publish_status": "LIVE",
                    "printed": True,
                    "makerworld_url": prior_live_url,
                    "edit_verifying": True,
                    "pending_edit_date": row.date,
                    "pending_edit_notes": row.notes,
                }
                if live_title:
                    desired["makerworld_title"] = live_title
                if row.title:
                    desired["pending_edit_title"] = row.title
                if not st_entry.get("completed_date") and prior_live and prior_live.date:
                    desired["completed_date"] = prior_live.date
                for k, v in desired.items():
                    if st_entry.get(k) != v:
                        st_entry[k] = v
                        state_dirty = True
                if folder_key not in live_models:
                    live_models[folder_key] = {
                        "short_id": (prior_live.short_id if prior_live else row.short_id) or folder_key,
                        "mw_title": live_title or folder_key.replace("_", " "),
                        "url": prior_live_url,
                        "dm_keyword": str(existing_live.get("dm_keyword") or ""),
                        "updated_at": now_iso,
                    }
                    reg_dirty = True
                result["edit_verifying"].append(folder_key)
                continue

            # Never mark published, never add to live_makerworld_links.json
            if folder_key in live_models:
                del live_models[folder_key]
                reg_dirty = True
                remove_bio_link_hub_card(
                    funnel_dir=funnel_dir,
                    workspace_root=ws_root,
                    folder_name=folder_key,
                    stale_url=existing_url or None,
                )

            st_entry = state_models.setdefault(folder_key, {})
            for pending_k in ("edit_verifying", "pending_edit_title", "pending_edit_date", "pending_edit_notes"):
                if pending_k in st_entry:
                    st_entry.pop(pending_k, None)
                    state_dirty = True
            desired = {
                "completed": False,
                "published_mw": False,
                "publish_status": "VERIFYING",
                "publish_date": row.date,
                "publish_notes": row.notes,
            }
            if row.title:
                desired["makerworld_title"] = row.title
            if row.url:
                desired["makerworld_url"] = row.url
            else:
                desired["makerworld_url"] = ""
            for k, v in desired.items():
                if st_entry.get(k) != v:
                    st_entry[k] = v
                    state_dirty = True
            result["verifying"].append(folder_key)

        # ---- RESTRICTED ----
        elif row.status == "RESTRICTED":
            # Remove from live links and bio link hub so restricted model is never treated as LIVE
            if folder_key in live_models:
                del live_models[folder_key]
                reg_dirty = True
            remove_bio_link_hub_card(
                funnel_dir=funnel_dir,
                workspace_root=ws_root,
                folder_name=folder_key,
                stale_url=existing_url or None,
            )
            if has_url_conflict and is_resolved and existing_url:
                scrub_url_from_guides(model_dir, existing_url)

            st_entry = state_models.setdefault(folder_key, {})
            for pending_k in ("edit_verifying", "pending_edit_title", "pending_edit_date", "pending_edit_notes"):
                if pending_k in st_entry:
                    st_entry.pop(pending_k, None)
                    state_dirty = True
            validated_restricted_url = row.url
            if validated_restricted_url:
                try:
                    validated_restricted_url = validate_makerworld_model_url(validated_restricted_url)
                except ValueError:
                    pass
            desired = {
                "completed": False,
                "published_mw": False,
                "publish_status": "RESTRICTED",
                "publish_date": row.date,
                "publish_notes": row.notes,
                "makerworld_url": validated_restricted_url or existing_url,
            }
            if row.title:
                desired["makerworld_title"] = row.title
            for k, v in desired.items():
                if st_entry.get(k) != v:
                    st_entry[k] = v
                    state_dirty = True
            result["restricted"].append(folder_key)

        # ---- WITHDRAWN ----
        elif row.status == "WITHDRAWN":
            if folder_key in live_models:
                del live_models[folder_key]
                reg_dirty = True
            remove_bio_link_hub_card(
                funnel_dir=funnel_dir,
                workspace_root=ws_root,
                folder_name=folder_key,
                stale_url=existing_url or None,
            )
            st_entry = state_models.setdefault(folder_key, {})
            for pending_k in ("edit_verifying", "pending_edit_title", "pending_edit_date", "pending_edit_notes"):
                if pending_k in st_entry:
                    st_entry.pop(pending_k, None)
                    state_dirty = True
            desired = {
                "completed": False,
                "published_mw": False,
                "publish_status": "WITHDRAWN",
                "publish_date": row.date,
                "publish_notes": row.notes,
                "makerworld_url": "",
            }
            if row.title:
                desired["makerworld_title"] = row.title
            for k, v in desired.items():
                if st_entry.get(k) != v:
                    st_entry[k] = v
                    state_dirty = True
            result["withdrawn"].append(folder_key)

        # ---- DRAFT ----
        elif row.status == "DRAFT":
            st_entry = state_models.setdefault(folder_key, {})
            desired = {
                "completed": False,
                "published_mw": False,
                "publish_status": "DRAFT",
                "publish_date": row.date,
                "publish_notes": row.notes,
                "makerworld_url": "",
            }
            if row.title:
                desired["makerworld_title"] = row.title
            for k, v in desired.items():
                if st_entry.get(k) != v:
                    st_entry[k] = v
                    state_dirty = True
            result["draft"].append(folder_key)

    if reg_dirty:
        reg_data["updated_at"] = now_iso
        reg_path.write_text(json.dumps(reg_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if state_dirty:
        state_data["updated_at"] = now_iso
        state_path.write_text(json.dumps(state_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return result
