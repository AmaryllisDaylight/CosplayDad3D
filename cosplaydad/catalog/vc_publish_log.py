#!/usr/bin/env python3
"""
VelvetCaliper (Nora) — Firewalled Cults3D Publish-Log Ingestion & Sync
======================================================================
Reads the append-only Muse-owned Cults3D publish log at:
    `!VelvetCaliper/10_Muse_social_media_tracking/Cults3D_Publish_Log.md`

Expected row format (same 7-column pipe format as the studio log):
    date | folder_key | short_id | status | title | url | notes

Valid statuses:
    - `LIVE`       -> Promotes into `08_Instagram_Advertising_And_Cults3D_Funnel/live_cults3d_links.json`
                      and `vc_pipeline_state.json` (`published_cults=True`, `publish_status="LIVE"`).
    - `VERIFYING`  -> Records `publish_status="VERIFYING"`, `published_cults=False` in
                      `vc_pipeline_state.json`. Never re-queues, never marks live.
    - `RESTRICTED` -> Records `publish_status="RESTRICTED"`, `published_cults=False` in
                      `vc_pipeline_state.json`, removes from `live_cults3d_links.json`.
                      Never re-queues, never marks live.

Strict Persona Firewall:
    Every file written into `!VelvetCaliper/` is verified before write to contain ZERO
    cross-brand strings and ZERO em dashes (`\u2014`) or en dashes (`\u2013`).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple
from urllib.parse import urlsplit, urlunsplit

from cosplaydad.config import find_drive_root

VC_PUBLISH_LOG_REL_PATH = Path("10_Muse_social_media_tracking") / "Cults3D_Publish_Log.md"
VC_LIVE_LINKS_REL_PATH = Path("08_Instagram_Advertising_And_Cults3D_Funnel") / "live_cults3d_links.json"
VC_STATE_REL_PATH = Path("vc_pipeline_state.json")
VC_MASTER_REL_PATH = Path("vc_catalog_master.json")
VC_TRACKER_REL_PATH = Path("VELVETCALIPER_MASTER_UPLOAD_TRACKER.md")

FORBIDDEN_NORA_OUTPUT_RE = re.compile(
    r"cosplaydad|makerworld|embercore|goldilocks|foundry|mw_|cd3d|esp32|\bdad\b|\u2014|\u2013",
    re.IGNORECASE,
)

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DESIGN_ID_RE = re.compile(r"\bdesign\s*#?\s*(\d{5,})\b", re.IGNORECASE)
_PRICE_RE = re.compile(r"\$(\d+(?:\.\d{1,2})?)")
_EMPTY_TOKENS = {"", "-", "n/a", "na", "none", "tbd", "pending", "pending_url"}

RESIN_STATUE_SERIES: List[Dict[str, Any]] = [
    {
        "folder_key": "VC_01_Genshin_Istaroth",
        "short_id": "VC_01",
        "game": "Genshin Impact",
        "character": "Istaroth (God of Time)",
        "display_title": "Genshin Impact - Istaroth 5-Part Keyed Resin Statue",
        "price_usd": 11.50,
    },
    {
        "folder_key": "VC_02_Code_Geass_Lelouch_Zero",
        "short_id": "VC_02",
        "game": "Code Geass",
        "character": "Lelouch vi Britannia (Zero)",
        "display_title": "Code Geass - Lelouch (Zero) 14-Part Keyed Gothic Ruins Diorama",
        "price_usd": 11.50,
    },
    {
        "folder_key": "VC_03_Eminence_In_Shadow_Cid_Kagenou",
        "short_id": "VC_03",
        "game": "The Eminence in Shadow",
        "character": "Shadow (Cid Kagenou)",
        "display_title": "The Eminence in Shadow - Shadow (Cid) 14-Part Keyed Gothic Diorama",
        "price_usd": 11.50,
    },
    {
        "folder_key": "VC_04_Code_Geass_Lancelot_Albion_Suzaku",
        "short_id": "VC_04",
        "game": "Code Geass",
        "character": "Lancelot Albion & Suzaku Kururugi",
        "display_title": "Code Geass - Lancelot Albion & Suzaku Kururugi 7-Part Dual-Edition Statue",
        "price_usd": 11.50,
    },
]


@dataclass
class VCPublishLogRow:
    line_no: int
    date: str
    folder_key: str
    short_id: str
    status: str  # LIVE | VERIFYING | RESTRICTED
    title: str
    url: str
    notes: str
    design_id: str = ""
    raw_status: str = ""


def find_vc_drive_root() -> Path:
    """Auto-detect `!VelvetCaliper` on Google Drive without hardcoding drive letters."""
    env_override = os.environ.get("VELVETCALIPER_DRIVE_ROOT")
    if env_override:
        p = Path(env_override)
        if p.exists():
            return p
    return find_drive_root().parent / "!VelvetCaliper"


def assert_firewall_clean(text: str, label: str = "output") -> None:
    """Hard-fail if any forbidden cross-brand token or em/en dash appears in Nora files."""
    m = FORBIDDEN_NORA_OUTPUT_RE.search(text)
    if m:
        raise ValueError(
            f"[FIREWALL BLOCK] Forbidden token {m.group(0)!r} detected in VelvetCaliper {label}!"
        )


def _write_firewall_safe(path: Path, text: str) -> Path:
    assert_firewall_clean(text, label=path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def normalize_cults_url(url: str) -> str:
    raw = (url or "").strip()
    if raw.lower() in _EMPTY_TOKENS:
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


def validate_cults3d_url(raw_url: str) -> str:
    url = raw_url.strip()
    if url.lower().startswith("http://"):
        url = "https://" + url[7:]
    parts = urlsplit(url)
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    if host != "cults3d.com" or "/3d-model/" not in parts.path.lower():
        raise ValueError(
            f"Invalid Cults3D model page URL: {raw_url!r}. "
            "Expected https://cults3d.com/en/3d-model/<category>/<slug>"
        )
    return url


def normalize_vc_status(raw_status: str) -> Optional[str]:
    tok = re.sub(r"[^A-Z0-9_/ -]+", "", (raw_status or "").strip().upper())
    if not tok:
        return None
    if tok == "LIVE" or tok.startswith("LIVE "):
        return "LIVE"
    if tok.startswith("VERIFY"):
        return "VERIFYING"
    if tok.startswith("RESTRICT") or "APPEAL" in tok or "SUSPEND" in tok:
        return "RESTRICTED"
    return None


def _clean_cell(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s.startswith("`") and s.endswith("`"):
        s = s[1:-1].strip()
    return s


def _clean_folder_key(val: str) -> str:
    s = _clean_cell(val).replace("\\", "/").strip("/")
    if s.startswith("04_Cults3D_Models/"):
        s = s[len("04_Cults3D_Models/"):]
    if s.endswith("/Cults3D_Ready"):
        s = s[: -len("/Cults3D_Ready")]
    return s.strip("/")


def _clean_url_cell(val: str) -> str:
    s = _clean_cell(val)
    md_m = re.match(r"^\[[^\]]*\]\((https?://[^)\s]+)\)$", s)
    if md_m:
        s = md_m.group(1).strip()
    if s.lower() in _EMPTY_TOKENS:
        return ""
    return s


def _extract_design_id(url: str, notes: str) -> str:
    for src in (notes, url):
        m = _DESIGN_ID_RE.search(src or "")
        if m:
            return m.group(1)
    return ""


def _infer_price_usd(folder_key: str, notes: str, listing_path: Optional[Path] = None) -> float:
    m_note = _PRICE_RE.search(notes or "")
    if m_note:
        try:
            return round(float(m_note.group(1)), 2)
        except ValueError:
            pass
    if listing_path and listing_path.is_file():
        head = "\n".join(listing_path.read_text(encoding="utf-8", errors="ignore").splitlines()[:15])
        m_list = _PRICE_RE.search(head)
        if m_list:
            try:
                return round(float(m_list.group(1)), 2)
            except ValueError:
                pass
    top = folder_key.split("/")[0]
    if re.match(r"^VC_0\d_", top) or re.match(r"^VC_[1-9]\d_", top):
        return 11.50
    return 4.00


def _infer_category_type(folder_key: str) -> str:
    top = folder_key.split("/")[0]
    if re.match(r"^VC_1\d\d_", top):
        return "cosplay_kit"
    return "resin_statue"


def parse_cults3d_publish_log(log_path: Path) -> Tuple[List[VCPublishLogRow], List[Dict[str, Any]]]:
    """Parse `Cults3D_Publish_Log.md` in 7-column pipe format."""
    rows: List[VCPublishLogRow] = []
    warnings: List[Dict[str, Any]] = []
    if not log_path.is_file():
        return rows, warnings

    for idx, raw_line in enumerate(log_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith(("#", ">", "<!--", "```")):
            continue
        if "|" not in line:
            continue

        if line.startswith("- "):
            line = line[2:].strip()
        if line.startswith("|"):
            line = line[1:]
        if line.endswith("|"):
            line = line[:-1]

        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 4:
            continue

        first_low = _clean_cell(cells[0]).lower()
        if first_low in ("date", "posted", "publish_date") or set(first_low) <= {"-", ":"}:
            continue
        if all(set(c.strip()) <= {"-", ":"} for c in cells if c.strip()):
            continue

        if len(cells) < 7:
            cells.extend([""] * (7 - len(cells)))
        elif len(cells) > 7:
            cells = cells[:6] + [" ; ".join(cells[6:])]

        date_s = _clean_cell(cells[0])
        folder_key = _clean_folder_key(cells[1])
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

        status = normalize_vc_status(raw_status)
        if status is None:
            warnings.append(
                {
                    "line": idx,
                    "folder_key": folder_key,
                    "reason": f"Invalid status {raw_status!r} (expected LIVE, VERIFYING, or RESTRICTED)",
                }
            )
            continue

        if not folder_key:
            warnings.append(
                {
                    "line": idx,
                    "folder_key": "",
                    "reason": "Missing exact folder_key under 04_Cults3D_Models/",
                }
            )
            continue

        rows.append(
            VCPublishLogRow(
                line_no=idx,
                date=date_s,
                folder_key=folder_key,
                short_id=short_id,
                status=status,
                title=title,
                url=url,
                notes=notes,
                design_id=_extract_design_id(url, notes),
                raw_status=raw_status,
            )
        )

    return rows, warnings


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


def ingest_cults3d_publish_log(
    vc_root: Optional[Path] = None,
    log_path: Optional[Path] = None,
    resolve_conflicts: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """
    Ingest `!VelvetCaliper/10_Muse_social_media_tracking/Cults3D_Publish_Log.md`
    into `08_Instagram_Advertising_And_Cults3D_Funnel/live_cults3d_links.json`
    and `vc_pipeline_state.json`.
    """
    root = Path(vc_root) if vc_root else find_vc_drive_root()
    lpath = Path(log_path) if log_path else (root / VC_PUBLISH_LOG_REL_PATH)
    models_root = root / "04_Cults3D_Models"
    resolved_set: Set[str] = {_clean_folder_key(k) for k in (resolve_conflicts or []) if k and k.strip()}

    result: Dict[str, Any] = {
        "log_path": str(lpath),
        "log_exists": lpath.is_file(),
        "rows_parsed": 0,
        "unique_folders": 0,
        "promoted_live": [],
        "already_live": [],
        "verifying": [],
        "restricted": [],
        "conflicts": [],
        "resolved_conflicts": [],
        "parse_warnings": [],
    }

    if not lpath.is_file():
        return result

    rows, warnings = parse_cults3d_publish_log(lpath)
    result["rows_parsed"] = len(rows)
    result["parse_warnings"] = warnings
    if not rows:
        return result

    # Fold chronological rows per exact folder_key; detect intra-log URL or design_id conflicts
    latest_by_folder: Dict[str, VCPublishLogRow] = {}
    intra_conflicts: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        prev = latest_by_folder.get(row.folder_key)
        if prev is not None:
            prev_u = normalize_cults_url(prev.url)
            cur_u = normalize_cults_url(row.url)
            url_mismatch = bool(prev_u and cur_u and prev_u != cur_u)
            id_mismatch = bool(prev.design_id and row.design_id and prev.design_id != row.design_id)
            if (url_mismatch or id_mismatch) and row.folder_key not in resolved_set:
                intra_conflicts[row.folder_key] = {
                    "folder_key": row.folder_key,
                    "short_id": row.short_id,
                    "status": row.status,
                    "source": "publish_log_internal",
                    "existing_url": prev.url or (f"Design {prev.design_id}" if prev.design_id else ""),
                    "log_url": row.url or (f"Design {row.design_id}" if row.design_id else ""),
                    "line_no": row.line_no,
                    "action": "blocked_url_overwrite",
                    "message": (
                        f"Publish log has conflicting URL/Design ID for {row.folder_key} "
                        f"(line {prev.line_no} vs line {row.line_no}). "
                        f"Pass --resolve-url-conflict {row.folder_key} to accept the newer row."
                    ),
                }
                continue
            # Carry forward URL or design_id when a newer row omits it
            if not row.url and prev.url:
                row.url = prev.url
            if not row.design_id and prev.design_id:
                row.design_id = prev.design_id
        latest_by_folder[row.folder_key] = row

    result["unique_folders"] = len(latest_by_folder)

    links_path = root / VC_LIVE_LINKS_REL_PATH
    links_data = _load_json(
        links_path,
        {
            "updated_at": "",
            "profile_url": "https://cults3d.com/en/users/VelvetCaliper/3d-models",
            "models": {},
        },
    )
    live_models: Dict[str, Any] = links_data.setdefault("models", {})

    state_path = root / VC_STATE_REL_PATH
    state_data = _load_json(state_path, {"updated_at": "", "models": {}})
    state_models: Dict[str, Any] = state_data.setdefault("models", {})

    links_dirty = False
    state_dirty = False
    now_iso = dt.datetime.now().isoformat(timespec="seconds")

    for folder_key, row in latest_by_folder.items():
        if folder_key in intra_conflicts:
            result["conflicts"].append(intra_conflicts[folder_key])
            continue

        model_dir = models_root / Path(folder_key)
        if not model_dir.is_dir():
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
                    "message": f"Exact folder {folder_key!r} (line {row.line_no}) not found under 04_Cults3D_Models/.",
                }
            )
            continue

        existing_live = live_models.get(folder_key) if isinstance(live_models.get(folder_key), dict) else {}
        existing_state = state_models.get(folder_key) if isinstance(state_models.get(folder_key), dict) else {}
        existing_url = str(existing_live.get("url") or existing_state.get("cults3d_url") or "").strip()
        existing_did = str(existing_live.get("design_id") or existing_state.get("design_id") or "").strip()

        norm_existing = normalize_cults_url(existing_url)
        norm_log = normalize_cults_url(row.url)
        url_conflict = bool(norm_existing and norm_log and norm_existing != norm_log)
        did_conflict = bool(existing_did and row.design_id and existing_did != row.design_id)

        if (url_conflict or did_conflict) and folder_key not in resolved_set:
            result["conflicts"].append(
                {
                    "folder_key": folder_key,
                    "short_id": row.short_id,
                    "status": row.status,
                    "source": "registry_vs_publish_log",
                    "existing_url": existing_url or (f"Design {existing_did}" if existing_did else ""),
                    "log_url": row.url or (f"Design {row.design_id}" if row.design_id else ""),
                    "line_no": row.line_no,
                    "action": "kept_existing_url_conflict_reported",
                    "message": (
                        f"Conflict for {folder_key}: existing registry has "
                        f"{existing_url or ('Design ' + existing_did)} vs log line {row.line_no} "
                        f"{row.url or ('Design ' + row.design_id)}. Existing value preserved."
                    ),
                }
            )
            if row.status in ("VERIFYING", "RESTRICTED"):
                st_entry = state_models.setdefault(folder_key, {})
                st_entry["published_cults"] = False
                st_entry["publish_status"] = row.status
                st_entry["publish_date"] = row.date
                if row.notes:
                    st_entry["publish_notes"] = row.notes
                state_dirty = True
                if row.status == "RESTRICTED":
                    if folder_key in live_models:
                        del live_models[folder_key]
                        links_dirty = True
                    result["restricted"].append(folder_key)
                else:
                    result["verifying"].append(folder_key)
            continue

        if (url_conflict or did_conflict) and folder_key in resolved_set:
            result["resolved_conflicts"].append(
                {
                    "folder_key": folder_key,
                    "status": row.status,
                    "replaced_url": existing_url or existing_did,
                    "accepted_url": row.url or row.design_id,
                }
            )

        validated_url = ""
        if row.url:
            try:
                validated_url = validate_cults3d_url(row.url)
            except ValueError as exc:
                result["conflicts"].append(
                    {
                        "folder_key": folder_key,
                        "short_id": row.short_id,
                        "status": row.status,
                        "source": "invalid_url",
                        "existing_url": existing_url,
                        "log_url": row.url,
                        "line_no": row.line_no,
                        "action": "skipped_invalid_url",
                        "message": str(exc),
                    }
                )
                continue

        listing_path = model_dir / "Cults3D_Ready" / "CULTS3D_LISTING.md"
        price_usd = _infer_price_usd(folder_key, row.notes, listing_path=listing_path)
        category_type = _infer_category_type(folder_key)
        effective_url = validated_url or existing_url
        effective_did = row.design_id or existing_did

        if row.status == "LIVE":
            was_live = folder_key in live_models
            desired_live = {
                "short_id": row.short_id or existing_live.get("short_id") or folder_key.split("/")[-1],
                "title": row.title or existing_live.get("title") or folder_key.split("/")[-1].replace("_", " "),
                "url": effective_url,
                "design_id": effective_did,
                "price_usd": price_usd,
                "category_type": category_type,
                "publish_date": row.date,
                "notes": row.notes,
                "updated_at": existing_live.get("updated_at") or now_iso,
            }
            cmp_old = {k: v for k, v in existing_live.items() if k != "updated_at"}
            cmp_new = {k: v for k, v in desired_live.items() if k != "updated_at"}
            if not was_live or cmp_old != cmp_new:
                desired_live["updated_at"] = now_iso
                live_models[folder_key] = desired_live
                links_dirty = True

            st_entry = state_models.setdefault(folder_key, {})
            desired_state = {
                "published_cults": True,
                "publish_status": "LIVE",
                "short_id": desired_live["short_id"],
                "cults3d_title": desired_live["title"],
                "cults3d_url": effective_url,
                "design_id": effective_did,
                "price_usd": price_usd,
                "category_type": category_type,
                "publish_date": row.date,
                "publish_notes": row.notes,
            }
            for k, v in desired_state.items():
                if st_entry.get(k) != v:
                    st_entry[k] = v
                    state_dirty = True

            if was_live:
                result["already_live"].append(folder_key)
            else:
                result["promoted_live"].append(folder_key)

        elif row.status == "VERIFYING":
            if folder_key in live_models:
                del live_models[folder_key]
                links_dirty = True
            st_entry = state_models.setdefault(folder_key, {})
            desired_state = {
                "published_cults": False,
                "publish_status": "VERIFYING",
                "short_id": row.short_id or st_entry.get("short_id") or folder_key.split("/")[-1],
                "cults3d_title": row.title or st_entry.get("cults3d_title") or folder_key.split("/")[-1].replace("_", " "),
                "cults3d_url": effective_url,
                "design_id": effective_did,
                "price_usd": price_usd,
                "category_type": category_type,
                "publish_date": row.date,
                "publish_notes": row.notes,
            }
            for k, v in desired_state.items():
                if st_entry.get(k) != v:
                    st_entry[k] = v
                    state_dirty = True
            result["verifying"].append(folder_key)

        elif row.status == "RESTRICTED":
            if folder_key in live_models:
                del live_models[folder_key]
                links_dirty = True
            st_entry = state_models.setdefault(folder_key, {})
            desired_state = {
                "published_cults": False,
                "publish_status": "RESTRICTED",
                "short_id": row.short_id or st_entry.get("short_id") or folder_key.split("/")[-1],
                "cults3d_title": row.title or st_entry.get("cults3d_title") or folder_key.split("/")[-1].replace("_", " "),
                "cults3d_url": effective_url,
                "design_id": effective_did,
                "price_usd": price_usd,
                "category_type": category_type,
                "publish_date": row.date,
                "publish_notes": row.notes,
            }
            for k, v in desired_state.items():
                if st_entry.get(k) != v:
                    st_entry[k] = v
                    state_dirty = True
            result["restricted"].append(folder_key)

    if links_dirty or not links_path.is_file():
        links_data["updated_at"] = now_iso
        _write_firewall_safe(links_path, json.dumps(links_data, indent=2, ensure_ascii=False) + "\n")

    if state_dirty or not state_path.is_file():
        state_data["updated_at"] = now_iso
        _write_firewall_safe(state_path, json.dumps(state_data, indent=2, ensure_ascii=False) + "\n")

    return result


def _check_gallery_exists(path: Path) -> bool:
    return path.is_file()


def build_vc_master_catalog(
    vc_root: Optional[Path] = None,
    conflicts: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Build Nora's canonical Cults3D master catalog (`vc_catalog_master.json`)."""
    root = Path(vc_root) if vc_root else find_vc_drive_root()
    models_root = root / "04_Cults3D_Models"

    links_data = _load_json(root / VC_LIVE_LINKS_REL_PATH, {"models": {}})
    live_models: Dict[str, Any] = links_data.get("models") or {}

    state_data = _load_json(root / VC_STATE_REL_PATH, {"models": {}})
    state_models: Dict[str, Any] = state_data.get("models") or {}

    qa_data = _load_json(root / "quality_audit_497.json", {"kits": []})
    qa_kits: List[Dict[str, Any]] = qa_data.get("kits") or []

    # Check actual on-disk Gallery Slide 01 for all kits in parallel (fast on Drive FUSE)
    hero_name = "01_Hero_3_4_Studio_Layout_1600x1600.jpg"
    kit_hero_paths = [
        models_root / k["series_folder"] / k["source_folder"] / "Cults3D_Ready" / "Gallery" / hero_name
        for k in qa_kits
    ]
    if kit_hero_paths:
        with ThreadPoolExecutor(max_workers=12) as ex:
            kit_has_gallery = list(ex.map(_check_gallery_exists, kit_hero_paths))
    else:
        kit_has_gallery = []

    items: List[Dict[str, Any]] = []

    # 1. Resin Statues (VC_01..VC_99)
    seen_resin: Set[str] = set()
    resin_specs = list(RESIN_STATUE_SERIES)
    if models_root.is_dir():
        for d in sorted(models_root.iterdir()):
            if d.is_dir() and re.match(r"^VC_0?\d{1,2}_", d.name) and not re.match(r"^VC_1\d\d_", d.name):
                if not any(r["folder_key"] == d.name for r in resin_specs):
                    m_id = re.match(r"^(VC_\d+)", d.name)
                    resin_specs.append(
                        {
                            "folder_key": d.name,
                            "short_id": m_id.group(1) if m_id else d.name,
                            "game": "",
                            "character": d.name.replace("_", " "),
                            "display_title": d.name.replace("_", " "),
                            "price_usd": 11.50,
                        }
                    )

    for spec in resin_specs:
        fkey = spec["folder_key"]
        if fkey in seen_resin:
            continue
        rdir = models_root / fkey
        if not rdir.is_dir():
            continue
        seen_resin.add(fkey)
        has_gal = (rdir / "Cults3D_Ready" / "Gallery" / hero_name).is_file()
        st = state_models.get(fkey) or {}
        lk = live_models.get(fkey) or {}
        pstatus = str(st.get("publish_status") or "").strip().upper()
        if pstatus == "RESTRICTED":
            published = False
            stage = "restricted"
        elif pstatus == "VERIFYING":
            published = False
            stage = "verifying"
        elif bool(st.get("published_cults") or lk):
            published = True
            pstatus = "LIVE"
            stage = "published"
        elif has_gal:
            published = False
            stage = "ready_rendered"
        else:
            published = False
            stage = "packaged_unrendered"

        items.append(
            {
                "folder_key": fkey,
                "short_id": str(lk.get("short_id") or st.get("short_id") or spec["short_id"]),
                "series_folder": fkey,
                "game": spec["game"],
                "title": str(lk.get("title") or st.get("cults3d_title") or spec["display_title"]),
                "category_type": "resin_statue",
                "price_usd": float(lk.get("price_usd") or st.get("price_usd") or spec["price_usd"]),
                "tier": "TIER_1_CERTIFIED",
                "grade": "S",
                "unique_stls": 15 if fkey != "VC_01_Genshin_Istaroth" else 5,
                "printed_pieces": 15 if fkey != "VC_01_Genshin_Istaroth" else 5,
                "has_1600_gallery": has_gal,
                "stage": stage,
                "published_cults": published,
                "publish_status": pstatus,
                "publish_date": str(lk.get("publish_date") or st.get("publish_date") or ""),
                "publish_notes": str(lk.get("notes") or st.get("publish_notes") or ""),
                "cults3d_url": str(lk.get("url") or st.get("cults3d_url") or ""),
                "design_id": str(lk.get("design_id") or st.get("design_id") or ""),
            }
        )

    # 2. Cosplay Hardware Kits (from quality_audit_497.json or on-disk VC_100..VC_117 fallback)
    if qa_kits:
        for k, has_gal in zip(qa_kits, kit_has_gallery):
            fkey = f"{k['series_folder']}/{k['source_folder']}"
            st = state_models.get(fkey) or {}
            lk = live_models.get(fkey) or {}
            tier = str(k.get("tier") or "TIER_1_CERTIFIED")
            pstatus = str(st.get("publish_status") or "").strip().upper()
            if pstatus == "RESTRICTED":
                published = False
                stage = "restricted"
            elif pstatus == "VERIFYING":
                published = False
                stage = "verifying"
            elif bool(st.get("published_cults") or lk):
                published = True
                pstatus = "LIVE"
                stage = "published"
            elif tier == "TIER_3_HOLD":
                published = False
                stage = "hold"
            elif has_gal:
                published = False
                stage = "ready_rendered"
            else:
                published = False
                stage = "packaged_unrendered"

            clean_char = str(k.get("character") or k["source_folder"]).replace("\u2014", "-").replace("\u2013", "-")
            default_title = f"{clean_char} ({k.get('game', '')})".strip()
            items.append(
                {
                    "folder_key": fkey,
                    "short_id": str(lk.get("short_id") or st.get("short_id") or k.get("vc_kit_name") or k["source_folder"]),
                    "series_folder": k["series_folder"],
                    "game": str(k.get("game") or ""),
                    "title": str(lk.get("title") or st.get("cults3d_title") or default_title).replace("\u2014", "-").replace("\u2013", "-"),
                    "category_type": "cosplay_kit",
                    "price_usd": float(lk.get("price_usd") or st.get("price_usd") or 4.00),
                    "tier": tier,
                    "grade": str(k.get("grade") or ""),
                    "unique_stls": int(k.get("unique_stls") or 0),
                    "printed_pieces": int(k.get("printed_pieces") or 0),
                    "has_1600_gallery": bool(has_gal),
                    "stage": stage,
                    "published_cults": published,
                    "publish_status": pstatus,
                    "publish_date": str(lk.get("publish_date") or st.get("publish_date") or ""),
                    "publish_notes": str(lk.get("notes") or st.get("publish_notes") or ""),
                    "cults3d_url": str(lk.get("url") or st.get("cults3d_url") or ""),
                    "design_id": str(lk.get("design_id") or st.get("design_id") or ""),
                }
            )
    elif models_root.is_dir():
        # Minimal fallback for mock-drive unit tests without quality_audit_497.json
        for sdir in sorted(models_root.iterdir()):
            if not sdir.is_dir() or not re.match(r"^VC_1\d\d_", sdir.name):
                continue
            for cdir in sorted(sdir.iterdir()):
                if not cdir.is_dir():
                    continue
                fkey = f"{sdir.name}/{cdir.name}"
                has_gal = (cdir / "Cults3D_Ready" / "Gallery" / hero_name).is_file()
                st = state_models.get(fkey) or {}
                lk = live_models.get(fkey) or {}
                pstatus = str(st.get("publish_status") or "").strip().upper()
                if pstatus == "RESTRICTED":
                    published, stage = False, "restricted"
                elif pstatus == "VERIFYING":
                    published, stage = False, "verifying"
                elif bool(st.get("published_cults") or lk):
                    published, pstatus, stage = True, "LIVE", "published"
                elif has_gal:
                    published, stage = False, "ready_rendered"
                else:
                    published, stage = False, "packaged_unrendered"
                items.append(
                    {
                        "folder_key": fkey,
                        "short_id": str(lk.get("short_id") or st.get("short_id") or cdir.name),
                        "series_folder": sdir.name,
                        "game": sdir.name.replace("_", " "),
                        "title": str(lk.get("title") or st.get("cults3d_title") or cdir.name.replace("_", " ")),
                        "category_type": "cosplay_kit",
                        "price_usd": float(lk.get("price_usd") or st.get("price_usd") or 4.00),
                        "tier": "TIER_1_CERTIFIED",
                        "grade": "S",
                        "unique_stls": 0,
                        "printed_pieces": 0,
                        "has_1600_gallery": has_gal,
                        "stage": stage,
                        "published_cults": published,
                        "publish_status": pstatus,
                        "publish_date": str(lk.get("publish_date") or st.get("publish_date") or ""),
                        "publish_notes": str(lk.get("notes") or st.get("publish_notes") or ""),
                        "cults3d_url": str(lk.get("url") or st.get("cults3d_url") or ""),
                        "design_id": str(lk.get("design_id") or st.get("design_id") or ""),
                    }
                )

    by_stage: Dict[str, int] = {}
    for m in items:
        by_stage[m["stage"]] = by_stage.get(m["stage"], 0) + 1

    live_items = [m for m in items if m["stage"] == "published"]
    live_kits = [m for m in live_items if m["category_type"] == "cosplay_kit"]
    live_resin = [m for m in live_items if m["category_type"] == "resin_statue"]

    kits_only = [m for m in items if m["category_type"] == "cosplay_kit"]
    resin_only = [m for m in items if m["category_type"] == "resin_statue"]
    tier1_kits = sum(1 for m in kits_only if m["tier"] == "TIER_1_CERTIFIED")
    tier2_kits = sum(1 for m in kits_only if m["tier"] == "TIER_2_USABLE_WITH_NOTE")
    tier3_hold = sum(1 for m in kits_only if m["tier"] == "TIER_3_HOLD")

    summary: Dict[str, Any] = {
        "total_models": len(items),
        "total_resin_statues": len(resin_only),
        "total_cosplay_kits": len(kits_only),
        "live_total": len(live_items),
        "live_cosplay_kits": len(live_kits),
        "live_resin_statues": len(live_resin),
        "live_face_value_usd": round(sum(float(m["price_usd"]) for m in live_items), 2),
        "verifying_total": by_stage.get("verifying", 0),
        "restricted_total": by_stage.get("restricted", 0),
        "ready_rendered_bullpen": by_stage.get("ready_rendered", 0),
        "packaged_unrendered": by_stage.get("packaged_unrendered", 0),
        "tier1_certified_kits": tier1_kits,
        "tier2_usable_kits": tier2_kits,
        "tier3_hold_kits": tier3_hold,
        "by_stage": by_stage,
    }

    catalog: Dict[str, Any] = {
        "schema_version": "1.0",
        "persona": "VelvetCaliper",
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "summary": summary,
        "models": items,
    }
    if conflicts:
        catalog["publish_log_conflicts"] = conflicts
    return catalog


def export_vc_tracker_md(
    catalog: Dict[str, Any],
    vc_root: Optional[Path] = None,
    conflicts: Optional[List[Dict[str, Any]]] = None,
) -> Path:
    """Rebuild `!VelvetCaliper/VELVETCALIPER_MASTER_UPLOAD_TRACKER.md` with strict firewall hygiene."""
    root = Path(vc_root) if vc_root else find_vc_drive_root()
    out_path = root / VC_TRACKER_REL_PATH
    now_str = dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    s = catalog["summary"]
    models: List[Dict[str, Any]] = catalog["models"]

    live = [m for m in models if m["stage"] == "published"]
    live_resin = [m for m in live if m["category_type"] == "resin_statue"]
    live_kits = [m for m in live if m["category_type"] == "cosplay_kit"]
    verifying = [m for m in models if m["stage"] == "verifying"]
    restricted = [m for m in models if m["stage"] == "restricted"]
    bullpen = [m for m in models if m["stage"] == "ready_rendered"]

    lines: List[str] = [
        "# VelvetCaliper (Nora) - Master Cults3D Catalog & Drip-Release Tracker",
        "",
        f"> **Last Synced:** `{now_str}` | **Store:** [cults3d.com/en/users/VelvetCaliper/3d-models](https://cults3d.com/en/users/VelvetCaliper/3d-models)",
        "> **Muse Publish Log (Source of Truth for Muse Uploads):** Append new rows to `10_Muse_social_media_tracking/Cults3D_Publish_Log.md` (`date | folder_key | short_id | status | title | url | notes`) and run `00_Shared_Assets/Scripts_And_Templates/vc_sync_catalog.py`. Do not hand-edit this generated tracker.",
        "",
    ]

    if conflicts:
        lines += [
            f"## Unresolved Publish Log Conflicts ({len(conflicts)}) - Manual Review Required",
            "*Sync never silently overwrites a different existing URL or Design ID. Review and re-run with `--resolve-url-conflict <folder_key>` if intentional.*",
            "",
            "| Folder Key | Status | Existing Value | Log Value | Details |",
            "| :--- | :---: | :--- | :--- | :--- |",
        ]
        for c in conflicts:
            lines.append(
                f"| `{c.get('folder_key', '')}` | `{c.get('status', '')}` | {c.get('existing_url') or '-'} | {c.get('log_url') or '-'} | {c.get('message', '')} |"
            )
        lines.append("")

    approved_sellable = s["total_resin_statues"] + s["tier1_certified_kits"] + s["tier2_usable_kits"]
    approved_value = s["total_resin_statues"] * 11.50 + (s["tier1_certified_kits"] + s["tier2_usable_kits"]) * 4.00

    lines += [
        "## Snapshot Summary",
        "",
        "| Bucket | Count | Details |",
        "| :--- | :---: | :--- |",
        f"| **LIVE on Cults3D** | **{s['live_total']}** | **`{s['live_cosplay_kits']}` cosplay kits @ `$4.00` + `{s['live_resin_statues']}` resin statues @ `$11.50`** (`${s['live_face_value_usd']:,.2f} USD` live catalog value) |",
        f"| **VERIFYING on Cults3D** | **{s['verifying_total']}** | Submitted and awaiting review (**DO NOT RESUBMIT**) |",
        f"| **RESTRICTED / Appeal Pending** | **{s['restricted_total']}** | Restricted or appeal active (**DO NOT RESUBMIT / DO NOT RE-QUEUE**) |",
        f"| **Audited & Rendered Bullpen Ready** | **{s['ready_rendered_bullpen']}** | Full 4-slide `1600x1600` galleries rendered & ready for next upload wave |",
        f"| **Packaged Kits Awaiting Gallery Render** | **{s['packaged_unrendered']}** | Tier 1 / Tier 2 ZIP kits packaged; render `1600x1600` gallery before upload |",
        f"| **Tier 3 HOLD (Release-Gate Blocked)** | **{s['tier3_hold_kits']}** | Blocked automatically by `audit_vc_release_gate.py` until upgraded |",
        f"| **Total Packaged Cults3D Catalog** | **{s['total_models']}** | `{s['total_resin_statues']}` Resin Statues @ `$11.50` + `{s['total_cosplay_kits']}` Cosplay Kits @ `$4.00` (`{approved_sellable}` sellable = `${approved_value:,.2f} USD`) |",
        "",
        "---",
        "",
    ]

    if verifying:
        lines += [
            f"## VERIFYING on Cults3D - Do Not Resubmit ({len(verifying)})",
            "*Already submitted to Cults3D. Wait for approval and append a `LIVE` row to `10_Muse_social_media_tracking/Cults3D_Publish_Log.md` once live.*",
            "",
            "| Date | Short ID | Folder Key | Price | Notes |",
            "| :---: | :---: | :--- | :---: | :--- |",
        ]
        for m in verifying:
            lines.append(
                f"| `{m['publish_date'] or '-'}` | `{m['short_id']}` | `04_Cults3D_Models/{m['folder_key']}/Cults3D_Ready` | `${m['price_usd']:.2f}` | {m['publish_notes'] or 'Verifying - do not resubmit'} |"
            )
        lines.append("")

    if restricted:
        lines += [
            f"## RESTRICTED / Appeal Pending - Do Not Resubmit ({len(restricted)})",
            "*Currently restricted on Cults3D. Do NOT re-queue or resubmit until cleared.*",
            "",
            "| Date | Short ID | Folder Key | Design / URL | Notes |",
            "| :---: | :---: | :--- | :--- | :--- |",
        ]
        for m in restricted:
            ref = m["cults3d_url"] or (f"Design {m['design_id']}" if m["design_id"] else "-")
            lines.append(
                f"| `{m['publish_date'] or '-'}` | `{m['short_id']}` | `04_Cults3D_Models/{m['folder_key']}/Cults3D_Ready` | {ref} | {m['publish_notes'] or 'Restricted - do not resubmit'} |"
            )
        lines.append("")

    lines += [
        f"## LIVE ON CULTS3D ({len(live)} Verified: {len(live_kits)} Kits @ $4.00 + {len(live_resin)} Resin Statues @ $11.50)",
        "",
        f"### Keyed MSLA Resin Statues ({len(live_resin)} @ $11.50)",
        "",
        "| Done | Date | Short ID | Folder Path | Price | Design ID / Link | Notes |",
        "| :---: | :---: | :---: | :--- | :---: | :--- | :--- |",
    ]
    for m in live_resin:
        if m["cults3d_url"]:
            label = f"Design {m['design_id']}" if m["design_id"] else "Live Listing"
            ref = f"[{label}]({m['cults3d_url']})"
        elif m["design_id"]:
            ref = f"Design `{m['design_id']}`"
        else:
            ref = "LIVE (URL pending)"
        lines.append(
            f"| [x] | `{m['publish_date'] or '-'}` | `{m['short_id']}` | `04_Cults3D_Models/{m['folder_key']}/Cults3D_Ready` | `${m['price_usd']:.2f}` | {ref} | {m['publish_notes'] or '-'} |"
        )

    lines += [
        "",
        f"### Cosplay Hardware Kits ({len(live_kits)} @ $4.00)",
        "",
        "| Done | Date | Short ID | Folder Path | Grade | Price | Design ID / Link | Notes |",
        "| :---: | :---: | :---: | :--- | :---: | :---: | :--- | :--- |",
    ]
    for m in live_kits:
        if m["cults3d_url"]:
            label = f"Design {m['design_id']}" if m["design_id"] else "Live Listing"
            ref = f"[{label}]({m['cults3d_url']})"
        elif m["design_id"]:
            ref = f"Design `{m['design_id']}`"
        else:
            ref = "LIVE (URL pending)"
        lines.append(
            f"| [x] | `{m['publish_date'] or '-'}` | `{m['short_id']}` | `04_Cults3D_Models/{m['folder_key']}/Cults3D_Ready` | `{m['grade'] or '-'}` | `${m['price_usd']:.2f}` | {ref} | {m['publish_notes'] or '-'} |"
        )

    lines += [
        "",
        f"## AUDITED BULLPEN READY TO UPLOAD ({len(bullpen)} Rendered & QA-Gated Listings)",
        "*Unpublished, non-hold listings with `1600x1600` 4-slide galleries ready on disk. Excludes all LIVE, VERIFYING, RESTRICTED, and TIER_3_HOLD items.*",
        "",
        "| Done | Short ID | Folder Path | Tier / Grade | STLs / Pcs | Price |",
        "| :---: | :---: | :--- | :---: | :---: | :---: |",
    ]
    for m in bullpen:
        tier_lbl = f"{m['grade']} (Scope Note)" if m["tier"] == "TIER_2_USABLE_WITH_NOTE" else (m["grade"] or "S")
        lines.append(
            f"| [ ] | `{m['short_id']}` | `04_Cults3D_Models/{m['folder_key']}/Cults3D_Ready` | `{tier_lbl}` | `{m['unique_stls']} / {m['printed_pieces']}` | `${m['price_usd']:.2f}` |"
        )

    # Complete series inventory
    by_series: Dict[str, List[Dict[str, Any]]] = {}
    for m in models:
        by_series.setdefault(m["series_folder"], []).append(m)

    lines += [
        "",
        "## Complete `04_Cults3D_Models/` Inventory",
        "",
        "| Model / Series Folder | Game / Title | Total ZIPs | LIVE | Tier 1 (S/A) | Tier 2 (B/Note) | Tier 3 (HOLD) | Price |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for series_folder in sorted(by_series.keys()):
        rows_s = by_series[series_folder]
        first = rows_s[0]
        live_c = sum(1 for x in rows_s if x["stage"] == "published")
        t1_c = sum(1 for x in rows_s if x["tier"] == "TIER_1_CERTIFIED")
        t2_c = sum(1 for x in rows_s if x["tier"] == "TIER_2_USABLE_WITH_NOTE")
        t3_c = sum(1 for x in rows_s if x["tier"] == "TIER_3_HOLD")
        label = first["title"] if first["category_type"] == "resin_statue" else first["game"]
        lines.append(
            f"| `{series_folder}` | {label} | `{len(rows_s)}` | **`{live_c}`** | `{t1_c}` | `{t2_c}` | `{t3_c}` | `${first['price_usd']:.2f}` |"
        )

    lines += [
        "",
        "## Folder Architecture & Standing Rules",
        "- **`00_Shared_Assets/`** - Brand kit, scripts, and release QA gate (`audit_vc_release_gate.py`, `vc_sync_catalog.py`).",
        "- **`04_Cults3D_Models/`** - All `VC_01..VC_99` resin statues (`$11.50`) and `VC_100..VC_117` hardware suites (`$4.00`), each with `Cults3D_Ready/` (`*.zip`, `Gallery/`, `CULTS3D_LISTING.md`, `SPEC_SHEET.txt`).",
        "- **`08_Instagram_Advertising_And_Cults3D_Funnel/`** - Reddit `u/VelvetCaliper` playbook and `live_cults3d_links.json` live listings registry.",
        "- **`10_Muse_social_media_tracking/`** - Append-only `Cults3D_Publish_Log.md`, daily posting briefs, social tracking workbook, and `300px` thumbnail sheets.",
        "- **Standing Quality Rules:** Every release must pass `audit_vc_release_gate.py` (`1600x1600` 4-slide JPG gallery, `0` EXIF, zeroed 80-byte STL headers, zero em/en dashes, AI Generated flag = `NO`, `TIER_3_HOLD` blocked, strict persona isolation).",
        "",
    ]

    text = "\n".join(lines)
    return _write_firewall_safe(out_path, text)


def sync_velvetcaliper(
    vc_root: Optional[Path] = None,
    resolve_conflicts: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Run full firewalled VelvetCaliper Cults3D publish-log ingestion and tracker rebuild."""
    root = Path(vc_root) if vc_root else find_vc_drive_root()
    ingest_res = ingest_cults3d_publish_log(
        vc_root=root,
        resolve_conflicts=resolve_conflicts,
    )
    catalog = build_vc_master_catalog(
        vc_root=root,
        conflicts=ingest_res.get("conflicts") or None,
    )
    master_path = _write_firewall_safe(
        root / VC_MASTER_REL_PATH,
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
    )
    tracker_path = export_vc_tracker_md(
        catalog,
        vc_root=root,
        conflicts=ingest_res.get("conflicts") or None,
    )

    return {
        "persona": "VelvetCaliper",
        "vc_root": str(root),
        "master_catalog": str(master_path),
        "tracker_md": str(tracker_path),
        "live_links_json": str(root / VC_LIVE_LINKS_REL_PATH),
        "pipeline_state_json": str(root / VC_STATE_REL_PATH),
        "summary": catalog["summary"],
        "muse_publish_log": ingest_res,
    }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="VelvetCaliper (Nora) firewalled Cults3D publish-log sync")
    ap.add_argument(
        "--resolve-url-conflict",
        action="append",
        default=[],
        metavar="FOLDER_KEY",
        help="Explicitly accept the Cults3D publish-log URL/Design ID for a conflicting folder_key.",
    )
    args = ap.parse_args()
    print(json.dumps(sync_velvetcaliper(resolve_conflicts=args.resolve_url_conflict or None), indent=2))
