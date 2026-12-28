#!/usr/bin/env python3
"""
Single Source of Truth Model Catalog (`cosplaydad.catalog.store`)
=================================================================
Unifies Drive folder telemetry (`04_MakerWorld_Models/`, `06_Parametric_Suites/`,
`07_Universal_Tabletop_Base_And_Tray_Suite/`) with `pipeline_state.json`,
`live_makerworld_links.json`, and `cover_style_registry.json` into ONE canonical
master catalog (`!cosplaydad3d/catalog_master.json`).

All downstream dashboards (`MAKERWORLD_STATUS_TRACKER.md`, Pi 5
`cosplaydad_models.json`, `pwa_public/catalog.json`, `Command Center`) derive
from this unified view.
"""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.media.emberstage_ingest import is_true_real_print_photo
from cosplaydad.ops.mw_pipeline import is_mw_locked

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
_MW_NUM_RE = re.compile(r"^MW_(\d+)(AL|A)?(?:_|$)", re.IGNORECASE)


def classify_series_band(folder_name: str, source_bucket: str) -> str:
    """Assign clean series band based on folder naming & reserved winter ID bands."""
    if source_bucket == "parametric":
        return "parametric_suite"
    if source_bucket == "tabletop":
        return "tabletop_suite"
    m = _MW_NUM_RE.match(folder_name)
    if not m:
        return "other"
    num = int(m.group(1))
    if 100 <= num <= 199:
        return "franchise_collection"
    if 200 <= num <= 299:
        return "viral_utility"
    if 400 <= num <= 499:
        return "modular_embercore"
    if 500 <= num <= 599:
        return "tabletop_terrain"
    return "hero_cosplay"


def _safe_load_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _parse_listing_title(md_path: Path) -> str:
    if not md_path.exists():
        return ""
    try:
        txt = md_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""
    m = re.search(r"^#\s+(.+)$", txt, re.MULTILINE)
    if not m:
        return ""
    return re.sub(r"^MW_\d+[A-Za-z]*\s*[—\-:]\s*", "", m.group(1)).strip()


def _dir_nonempty(p: Path) -> bool:
    try:
        return p.is_dir() and any(p.iterdir())
    except OSError:
        return False


def scan_model_entry(
    proj_dir: Path,
    source_bucket: str,
    pipeline_models: Dict[str, Any],
    live_links: Dict[str, Any],
    cover_entries: Dict[str, Any],
) -> Dict[str, Any]:
    """Build a single canonical catalog record for a model folder."""
    name = proj_dir.name
    m_num = _MW_NUM_RE.match(name)
    code = f"MW_{m_num.group(1)}" if m_num else name
    status_suffix = (m_num.group(2) or "").upper() if m_num else ""
    stl_locked = bool(is_mw_locked(name))

    stl_dir = proj_dir / "05_Final_STL_Under500k"
    prof_dir = proj_dir / "06_Bambu_3MF_Profile"
    rp_dir = proj_dir / "07_Real_Print_Photos"
    primed_dir = proj_dir / "MakerWorld_Primed"
    ready_dir = proj_dir / "MakerWorld_Ready"
    ig_dir = proj_dir / "Instagram_Ready"
    fb_dir = proj_dir / "Facebook_And_Community_Ready"

    stls = list(stl_dir.glob("*.stl")) if stl_dir.is_dir() else []
    scads = list(proj_dir.glob("*.scad"))
    if not scads and ready_dir.is_dir():
        scads = list(ready_dir.glob("*.scad"))

    profiles = list(prof_dir.glob("*.3mf")) if prof_dir.is_dir() else []
    if not profiles and ready_dir.is_dir():
        profiles = list(ready_dir.glob("*.3mf"))
    if not profiles and stl_dir.is_dir():
        profiles = list(stl_dir.glob("*.3mf"))

    real_photos = 0
    clay_renders = 0
    shot_emberstage_detected = False
    if rp_dir.is_dir():
        for p in rp_dir.iterdir():
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                if is_true_real_print_photo(p.name):
                    real_photos += 1
                    if "emberstage" in p.name.lower() or "master_2400x1800" in p.name.lower():
                        shot_emberstage_detected = True
                else:
                    clay_renders += 1

    has_primed = _dir_nonempty(primed_dir)
    has_ready_dir = _dir_nonempty(ready_dir)
    has_cover = ready_dir.is_dir() and any(
        p.name.startswith("01_Cover_") for p in ready_dir.iterdir() if p.is_file()
    )
    has_ready = bool(has_ready_dir and (has_cover or real_photos > 0))

    # Merge state from pipeline_state.json + live_makerworld_links.json + cover_style_registry.json
    st = pipeline_models.get(name) or {}
    link = live_links.get(name) or {}
    cov = cover_entries.get(name) or {}

    publish_status = str(st.get("publish_status") or "").strip().upper()
    publish_date = str(st.get("publish_date") or "").strip()
    publish_notes = str(st.get("publish_notes") or st.get("notes") or "").strip()
    shelved = bool(st.get("shelved")) or publish_status in ("SHELVED", "PERSONAL", "PRIVATE")

    if shelved:
        makerworld_url = ""
        published_mw = False
        if not publish_status:
            publish_status = "SHELVED"
    elif publish_status == "WITHDRAWN":
        makerworld_url = ""
        published_mw = False
    elif publish_status == "RESTRICTED":
        makerworld_url = str(st.get("makerworld_url") or link.get("url") or "").strip()
        published_mw = False
    elif publish_status in ("VERIFYING", "DRAFT"):
        makerworld_url = str(st.get("makerworld_url") or "").strip()
        published_mw = False
    else:
        makerworld_url = str(link.get("url") or st.get("makerworld_url") or "").strip()
        published_mw = bool(st.get("published_mw") or makerworld_url)
        if published_mw and not publish_status:
            publish_status = "LIVE"

    printed = bool(st.get("printed", real_photos > 0))
    shot_emberstage = bool(st.get("shot_emberstage", shot_emberstage_detected))

    stl_total = len(stls) + len(scads)
    if shelved:
        stage = "shelved"
    elif publish_status == "WITHDRAWN":
        stage = "withdrawn"
    elif publish_status == "RESTRICTED":
        stage = "restricted"
    elif publish_status == "VERIFYING":
        stage = "verifying"
    elif published_mw:
        stage = "published"
    elif has_ready:
        stage = "ready_to_upload"
    elif stl_total > 0 and real_photos > 0:
        stage = "five_yard_line"
    elif stl_total > 0 or len(profiles) > 0:
        stage = "needs_emberstage"
    else:
        stage = "cad_wip"

    title = (
        str(link.get("mw_title") or st.get("makerworld_title") or "").strip()
        or _parse_listing_title(proj_dir / "MODEL_LISTING.md")
        or name.replace("_", " ")
    )

    return {
        "id": name,
        "code": code,
        "title": title,
        "source_bucket": source_bucket,
        "series_band": classify_series_band(name, source_bucket),
        "status_suffix": status_suffix,
        "stl_locked": stl_locked,
        "stage": stage,
        "published_mw": published_mw,
        "publish_status": publish_status,
        "publish_date": publish_date,
        "publish_notes": publish_notes,
        "makerworld_url": makerworld_url,
        "dm_keyword": str(link.get("dm_keyword") or ""),
        "cover_category": str(cov.get("category") or ""),
        "cover_layout": str(cov.get("layout") or ""),
        "counts": {
            "stls": len(stls),
            "scads": len(scads),
            "profiles_3mf": len(profiles),
            "real_photos": real_photos,
            "clay_renders": clay_renders,
        },
        "flags": {
            "printed": printed,
            "shot_emberstage": shot_emberstage,
            "painted": bool(st.get("painted", False)),
            "paint_queue": bool(st.get("paint_queue", False)),
            "shelved": shelved,
            "has_primed": has_primed,
            "has_ready": has_ready,
            "has_ig_ready": _dir_nonempty(ig_dir),
            "has_fb_ready": _dir_nonempty(fb_dir),
        },
        "drive_rel_path": str(proj_dir),
    }


def build_master_catalog(drive_root: Optional[Path] = None) -> Dict[str, Any]:
    """Scan Drive and merge all tracking registries into one canonical master catalog."""
    droot = Path(drive_root) if drive_root else find_drive_root()
    pipeline_raw = _safe_load_json(droot / "pipeline_state.json")
    pipeline_models = pipeline_raw.get("models") if isinstance(pipeline_raw, dict) else {}
    if not isinstance(pipeline_models, dict):
        pipeline_models = {}

    links_raw = _safe_load_json(
        droot / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
    )
    live_links = links_raw.get("models") if isinstance(links_raw, dict) else {}
    if not isinstance(live_links, dict):
        live_links = {}

    cover_raw = _safe_load_json(
        droot / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "cover_style_registry.json"
    )
    cover_entries = (
        cover_raw.get("models")
        or cover_raw.get("assigned")
        or cover_raw.get("history")
        or {}
    )
    if not isinstance(cover_entries, dict):
        cover_entries = {}

    models: List[Dict[str, Any]] = []

    mw_dir = droot / "04_MakerWorld_Models"
    if mw_dir.is_dir():
        for d in sorted(mw_dir.iterdir()):
            if d.is_dir() and d.name.startswith("MW_"):
                models.append(
                    scan_model_entry(d, "makerworld", pipeline_models, live_links, cover_entries)
                )

    param_dir = droot / "06_Parametric_Suites"
    if param_dir.is_dir():
        for d in sorted(param_dir.iterdir()):
            if d.is_dir() and not d.name.startswith(("_", ".")):
                models.append(
                    scan_model_entry(d, "parametric", pipeline_models, live_links, cover_entries)
                )

    tabletop_dir = droot / "07_Universal_Tabletop_Base_And_Tray_Suite"
    if tabletop_dir.is_dir():
        for d in sorted(tabletop_dir.iterdir()):
            if d.is_dir() and re.match(r"^\d{2}_", d.name):
                models.append(
                    scan_model_entry(d, "tabletop", pipeline_models, live_links, cover_entries)
                )

    # Normalize drive_rel_path relative to droot
    for m in models:
        try:
            m["drive_rel_path"] = str(Path(m["drive_rel_path"]).relative_to(droot)).replace("\\", "/")
        except ValueError:
            pass

    stage_counts: Dict[str, int] = {}
    band_counts: Dict[str, int] = {}
    locked_count = 0
    for m in models:
        stage_counts[m["stage"]] = stage_counts.get(m["stage"], 0) + 1
        band_counts[m["series_band"]] = band_counts.get(m["series_band"], 0) + 1
        if m["stl_locked"]:
            locked_count += 1

    # Count active labs in workspace
    ws = find_workspace_root()
    active_labs_dir = ws / "labs" / "active"
    active_labs = (
        sorted(p.name for p in active_labs_dir.iterdir() if p.name != "README.md")
        if active_labs_dir.is_dir()
        else []
    )

    return {
        "schema_version": "2.0",
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "drive_root": str(droot),
        "summary": {
            "total_models": len(models),
            "stl_locked_models": locked_count,
            "live_links_registered": len(live_links),
            "by_stage": stage_counts,
            "by_series_band": band_counts,
            "active_labs": active_labs,
        },
        "models": models,
    }


def save_master_catalog(
    catalog: Optional[Dict[str, Any]] = None,
    drive_root: Optional[Path] = None,
) -> Path:
    """Persist canonical `catalog_master.json` to Google Drive root."""
    droot = Path(drive_root) if drive_root else find_drive_root()
    cat = catalog if catalog is not None else build_master_catalog(droot)
    out = droot / "catalog_master.json"
    out.write_text(json.dumps(cat, indent=2), encoding="utf-8")
    return out
