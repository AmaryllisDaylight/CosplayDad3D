#!/usr/bin/env python3
"""
@CosplayDad3D Local Desktop Pipeline Command Center (http://127.0.0.1:5055)
===========================================================================
Replaces the retired `myairotica` cloud-sync review app with a zero-lag local
desktop publishing & workflow hub across `G:\\My Drive\\!cosplaydad3d`:

1. MakerWorld 2-Wave Funnel (All MW_01..MW_69+ models & Parametric Suites):
   - Auto-detects STL count, Real Print Photos, .3MF profiles, AL Lock, and MakerWorld_Ready/ kits.
   - Wave 1 ("Raw EmberStage Launch") vs Wave 2 ("Optional Hero Paint Queue") filters.
   - 1-click native Windows Explorer folder open + 1-click Copy Title / Tags / Description.
   - Persistent local state (`!cosplaydad3d/pipeline_state.json` — auto-synced via Google Drive).
2. EmberStage Inbox (`01_Inbox_Drop/Studio_*`):
   - Preview OAK-D captures, inspect telemetry, pick target model, and 1-click Polish & Route!
3. Desktop Instagram Queue (`02_Ready_To_Post/`):
   - Copy caption, pop open `Instagram_Carousel/` in Explorer, and 1-click Mark Posted & Archive.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

from flask import Flask, Response, abort, jsonify, request, send_file

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cms_manager import ARCHIVE_DIR, READY_DIR, mark_batch_posted, parse_post_copy
from emberstage_ingest import (
    export_pi_model_catalog,
    ingest_target_from_inbox,
    is_true_real_print_photo,
    list_all_project_targets,
    scan_inbox_studio_shoots,
)
from mw_pipeline import is_mw_locked
from path_config import find_drive_root, find_workspace_root
from stamp_makerworld_url import (
    EXISTING_MW_URL_OR_TOKEN_RE,
    infer_dm_keyword,
    load_or_init_registry,
    update_bio_link_hub_html,
    update_facebook_brag_docx,
    validate_makerworld_model_url,
)
from sync_cosplay_catalog import scan_cosplay_accessories, write_cosplay_catalog

WORKSPACE_ROOT = find_workspace_root()
DRIVE_ROOT = find_drive_root()
MW_DIR = DRIVE_ROOT / "04_MakerWorld_Models"
PARAMETRIC_DIR = DRIVE_ROOT / "06_Parametric_Suites"
TABLETOP_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
EMBERSTAGE_DIR = DRIVE_ROOT / "09_EmberStage_Studio_Lighting_Rig"
STATE_PATH = DRIVE_ROOT / "pipeline_state.json"
MW_TRACKER_MD_PATH = DRIVE_ROOT / "MAKERWORLD_STATUS_TRACKER.md"
COSPLAY_CATALOG_FALLBACK = WORKSPACE_ROOT / ".local_cache" / "velvetcaliper_accessories_catalog.json"
PRIMED_BUILDER_SCRIPT = WORKSPACE_ROOT / "scripts" / "build_makerworld_primed.py"
PROMOTE_SCRIPT = WORKSPACE_ROOT / "scripts" / "promote_primed_to_ready.py"

_COSPLAY_CACHE: Dict = {"data": None}
_SERIES_RE = re.compile(r"^MW_(?:10[0-9]|11[0-7])$")
_PROMOTE_SERIES_RE = re.compile(r"^MW_(?:10[1-9]|11[0-7])$")
_CHAR_CODE_RE = re.compile(r"^C\d{3}$")

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}

app = Flask(__name__)
try:
    from cosplaydad.ops.cockpit_queue_blueprint import register_print_queue

    register_print_queue(app, self_port=int(os.environ.get("COSPLAYDAD_HUB_PORT", "5055")))
except Exception:
    pass


def load_state() -> Dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"models": {}}


def save_state(state: Dict) -> None:
    state["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def parse_model_listing(md_path: Path) -> Dict[str, str]:
    """Extract clean Title, Tags, and Description from MODEL_LISTING.md or MakerWorld docs."""
    res = {"title": "", "tags": "", "description": ""}
    if not md_path.exists():
        return res
    try:
        txt = md_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return res

    m_title = re.search(r"^#\s+(.+)$", txt, re.MULTILINE)
    if m_title:
        res["title"] = re.sub(r"^MW_\d+[A-Za-z]*\s*[—\-:]\s*", "", m_title.group(1)).strip()

    m_tags = re.search(r"(?:Tags|Keywords)\s*[:\*]+\s*([^\n]+)", txt, re.IGNORECASE)
    if m_tags:
        res["tags"] = m_tags.group(1).strip(" `*")

    # Extract description section if present, else clean full text
    m_desc = re.search(
        r"##\s*(?:MakerWorld\s+)?Description[^\n]*\n(.*?)(?:\n##\s+|\Z)",
        txt,
        re.IGNORECASE | re.DOTALL,
    )
    res["description"] = (m_desc.group(1) if m_desc else txt).strip()
    return res


def pick_best_thumbnail(proj_dir: Path) -> Optional[Path]:
    """Find best cover thumbnail (MakerWorld_Ready > real print photo > clay render > concept)."""
    mw_ready = proj_dir / "MakerWorld_Ready"
    if mw_ready.exists():
        imgs = sorted([p for p in mw_ready.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
        if imgs:
            return imgs[0]

    rp = proj_dir / "07_Real_Print_Photos"
    if rp.exists():
        imgs = sorted([p for p in rp.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
        real_first = [p for p in imgs if is_true_real_print_photo(p.name)]
        if real_first:
            return real_first[0]
        if imgs:
            return imgs[0]

    for sub in ("02_Paint_And_Finish_Concepts", "01_4Pose_Turnarounds", "02_CAD_Renders_And_Diagrams"):
        sd = proj_dir / sub
        if sd.exists():
            imgs = sorted([p for p in sd.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
            if imgs:
                return imgs[0]

    imgs = sorted([p for p in proj_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
    return imgs[0] if imgs else None


def collect_all_pipeline_models() -> List[Dict]:
    state = load_state().get("models", {})
    items: List[Dict] = []

    # 1. All MW_01..MW_94+ folders (including all 3 MW_60_* variants!)
    if MW_DIR.exists():
        for d in sorted(MW_DIR.iterdir()):
            if not d.is_dir() or not d.name.startswith("MW_"):
                continue
            stls = list((d / "05_Final_STL_Under500k").glob("*.stl")) if (d / "05_Final_STL_Under500k").exists() else []
            scads = list(d.glob("*.scad"))
            profiles = list((d / "06_Bambu_3MF_Profile").glob("*.3mf")) if (d / "06_Bambu_3MF_Profile").exists() else []
            mw_ready_dir = d / "MakerWorld_Ready"
            has_mw_ready_dir = mw_ready_dir.exists() and any(mw_ready_dir.iterdir())
            has_mw_cover = mw_ready_dir.exists() and any(
                p.name.startswith("01_Cover_") for p in mw_ready_dir.iterdir() if p.is_file()
            )
            if not profiles and has_mw_ready_dir:
                profiles = list(mw_ready_dir.glob("*.3mf"))
            if not profiles and (d / "05_Final_STL_Under500k").exists():
                profiles = list((d / "05_Final_STL_Under500k").glob("*.3mf"))
            if not scads and has_mw_ready_dir:
                scads = list(mw_ready_dir.glob("*.scad"))

            rp_dir = d / "07_Real_Print_Photos"
            real_photos = []
            clay_renders = []
            if rp_dir.exists():
                for p in sorted(rp_dir.iterdir()):
                    if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                        if is_true_real_print_photo(p.name):
                            real_photos.append(p)
                        else:
                            clay_renders.append(p)

            has_mw_ready = bool(has_mw_ready_dir and (has_mw_cover or len(real_photos) > 0))
            has_mw_docs_only = bool(has_mw_ready_dir and not has_mw_ready)

            listing = parse_model_listing(d / "MODEL_LISTING.md")
            parts = d.name.split("_", 2)
            code = f"{parts[0]}_{parts[1]}" if len(parts) >= 2 else d.name
            nice_name = listing["title"] or (parts[2].replace("_", " ") if len(parts) >= 3 else d.name)

            st_entry = state.get(d.name, {})
            printed = bool(st_entry.get("printed", len(real_photos) > 0))
            shot_emberstage = bool(
                st_entry.get(
                    "shot_emberstage",
                    any("emberstage" in p.name.lower() for p in real_photos),
                )
            )
            publish_status = str(st_entry.get("publish_status", "")).strip().upper()
            publish_date = str(st_entry.get("publish_date", "")).strip()
            publish_notes = str(st_entry.get("publish_notes", "")).strip()
            shelved = bool(st_entry.get("shelved", False)) or publish_status in ("SHELVED", "PERSONAL", "PRIVATE")
            if shelved:
                published_mw = False
                if not publish_status:
                    publish_status = "SHELVED"
            elif publish_status in ("VERIFYING", "RESTRICTED", "WITHDRAWN", "DRAFT"):
                published_mw = False
            else:
                published_mw = bool(st_entry.get("published_mw", False))
                if published_mw and not publish_status:
                    publish_status = "LIVE"
            makerworld_url = "" if (shelved or publish_status == "WITHDRAWN") else str(st_entry.get("makerworld_url", ""))
            paint_queue = bool(st_entry.get("paint_queue", False))
            painted = bool(st_entry.get("painted", False))
            notes = str(st_entry.get("notes", "") or publish_notes)

            stl_total = len(stls) + len(scads)
            # Compute primary funnel bucket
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
            elif has_mw_ready:
                stage = "ready_to_upload"
            elif stl_total > 0 and len(real_photos) > 0:
                stage = "five_yard_line"  # Has STL + Real Photos -> just needs .3MF / MakerWorld_Ready!
            elif stl_total > 0:
                stage = "needs_emberstage"  # Has STL -> ready for Wave 1 raw shoot!
            else:
                stage = "cad_wip"

            thumb = pick_best_thumbnail(d)
            thumb_rel = str(thumb.relative_to(DRIVE_ROOT)).replace("\\", "/") if thumb else ""

            items.append(
                {
                    "id": d.name,
                    "code": code,
                    "title": nice_name,
                    "category": "Sculpted & Kit Models",
                    "locked_al": is_mw_locked(d.name),
                    "rel_dir": f"04_MakerWorld_Models/{d.name}",
                    "stl_count": len(stls),
                    "scad_count": len(scads),
                    "profile_3mf_count": len(profiles),
                    "real_photo_count": len(real_photos),
                    "clay_render_count": len(clay_renders),
                    "has_mw_ready": has_mw_ready,
                    "has_mw_docs_only": has_mw_docs_only,
                    "printed": printed,
                    "shot_emberstage": shot_emberstage,
                    "published_mw": published_mw,
                    "shelved": shelved,
                    "publish_status": publish_status,
                    "publish_date": publish_date,
                    "publish_notes": publish_notes,
                    "makerworld_url": makerworld_url,
                    "paint_queue": paint_queue,
                    "painted": painted,
                    "notes": notes,
                    "stage": stage,
                    "thumb": thumb_rel,
                    "copy_title": listing["title"] or nice_name,
                    "copy_tags": listing["tags"],
                    "copy_desc": listing["description"],
                }
            )

    # 2. Parametric Hype Chains Suite (06_Parametric_Suites/01_Hype_Chains_And_Warriors_Vault)
    hype_dir = PARAMETRIC_DIR / "01_Hype_Chains_And_Warriors_Vault" / "Hype_Chain_Bail"
    if hype_dir.exists():
        mid = "Parametric_01_Hype_Chains"
        st_entry = {**state.get(mid, {}), **state.get("01_Hype_Chains_And_Warriors_Vault", {})}
        published_mw = bool(st_entry.get("published_mw", False))
        mw_ready_dir = hype_dir / "MakerWorld_Ready"
        has_mw_ready = mw_ready_dir.exists() and any(mw_ready_dir.iterdir())
        raw_rp = hype_dir / "02_Raw_Real_Print_Photos"
        rp_count = len([p for p in raw_rp.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]) if raw_rp.exists() else 0
        profiles = list(hype_dir.rglob("*.3mf"))
        scads = list((PARAMETRIC_DIR / "01_Hype_Chains_And_Warriors_Vault").rglob("*.scad"))
        thumb = pick_best_thumbnail(hype_dir)
        thumb_rel = str(thumb.relative_to(DRIVE_ROOT)).replace("\\", "/") if thumb else ""
        items.append(
            {
                "id": mid,
                "code": "SUITE_01",
                "title": "Custom Word Hype Chain & Award Medallion Maker",
                "category": "Parametric OpenSCAD Suite",
                "locked_al": False,
                "rel_dir": "06_Parametric_Suites/01_Hype_Chains_And_Warriors_Vault/Hype_Chain_Bail",
                "stl_count": len(scads),
                "scad_count": len(scads),
                "profile_3mf_count": len(profiles),
                "real_photo_count": rp_count,
                "clay_render_count": 1,
                "has_mw_ready": has_mw_ready,
                "has_mw_docs_only": False,
                "printed": bool(st_entry.get("printed", rp_count > 0)),
                "shot_emberstage": bool(st_entry.get("shot_emberstage", False)),
                "published_mw": published_mw,
                "makerworld_url": str(st_entry.get("makerworld_url", "")),
                "paint_queue": bool(st_entry.get("paint_queue", False)),
                "painted": bool(st_entry.get("painted", False)),
                "notes": str(st_entry.get("notes", "")),
                "stage": "published" if published_mw else ("ready_to_upload" if has_mw_ready else "needs_emberstage"),
                "thumb": thumb_rel,
                "copy_title": "Custom Word Hype Chain & Award Medallion Maker",
                "copy_tags": "hype chain, sports medallion, custom necklace, openscad, parametric",
                "copy_desc": "",
            }
        )

    # 3. Parametric Tabletop Suite (4 sub-products)
    if TABLETOP_DIR.exists():
        for d in sorted(TABLETOP_DIR.iterdir()):
            if d.is_dir() and re.match(r"^\d{2}_", d.name) and not d.name.startswith("00_"):
                mid = f"Tabletop_{d.name}"
                mw_ready_dir = d / "MakerWorld_Ready"
                has_mw_ready = mw_ready_dir.exists() and any(mw_ready_dir.iterdir())
                raw_imgs = [p for p in d.glob("IMG_*.jpg")]
                profiles = list(d.rglob("*.3mf"))
                stls = list(d.rglob("*.stl")) + list(d.rglob("*.scad"))
                st_entry = {**state.get(mid, {}), **state.get(d.name, {})}
                published_mw = bool(st_entry.get("published_mw", False))
                thumb = pick_best_thumbnail(d)
                thumb_rel = str(thumb.relative_to(DRIVE_ROOT)).replace("\\", "/") if thumb else ""
                items.append(
                    {
                        "id": mid,
                        "code": f"SCAD_{d.name[:2]}",
                        "title": str(st_entry.get("makerworld_title") or "").strip() or d.name[3:].replace("_", " "),
                        "category": "Parametric OpenSCAD Suite",
                        "locked_al": False,
                        "rel_dir": f"07_Universal_Tabletop_Base_And_Tray_Suite/{d.name}",
                        "stl_count": len(stls),
                        "scad_count": 1,
                        "profile_3mf_count": len(profiles),
                        "real_photo_count": len(raw_imgs) if raw_imgs else (3 if has_mw_ready else 0),
                        "clay_render_count": 1,
                        "has_mw_ready": has_mw_ready,
                        "has_mw_docs_only": False,
                        "printed": bool(st_entry.get("printed", True)),
                        "shot_emberstage": bool(st_entry.get("shot_emberstage", False)),
                        "published_mw": published_mw,
                        "makerworld_url": str(st_entry.get("makerworld_url", "")),
                        "paint_queue": bool(st_entry.get("paint_queue", False)),
                        "painted": bool(st_entry.get("painted", False)),
                        "notes": str(st_entry.get("notes", "")),
                        "stage": "published" if published_mw else ("ready_to_upload" if has_mw_ready else "needs_emberstage"),
                        "thumb": thumb_rel,
                        "copy_title": d.name[3:].replace("_", " "),
                        "copy_tags": "tabletop, miniature bases, wargaming, openscad, parametric",
                        "copy_desc": "",
                    }
                )

    # 4. EmberStage Studio Lighting Rig (09_EmberStage_Studio_Lighting_Rig)
    if EMBERSTAGE_DIR.exists():
        mid = "EmberStage_Rig"
        st_entry = state.get(mid, {})
        published_mw = bool(st_entry.get("published_mw", False))
        rig_stls = list((EMBERSTAGE_DIR / "01_Printable_STLs").rglob("*.stl")) if (EMBERSTAGE_DIR / "01_Printable_STLs").exists() else []
        rig_profiles = list(EMBERSTAGE_DIR.rglob("*.3mf"))
        listing = parse_model_listing(EMBERSTAGE_DIR / "MODEL_LISTING.md")
        thumb = pick_best_thumbnail(EMBERSTAGE_DIR)
        thumb_rel = str(thumb.relative_to(DRIVE_ROOT)).replace("\\", "/") if thumb else ""
        items.append(
            {
                "id": mid,
                "code": "RIG_09",
                "title": listing["title"] or "EmberStage Motorized Studio Lighting & Photo Rig",
                "category": "Studio Hardware",
                "locked_al": False,
                "rel_dir": "09_EmberStage_Studio_Lighting_Rig",
                "stl_count": len(rig_stls),
                "scad_count": 0,
                "profile_3mf_count": len(rig_profiles),
                "real_photo_count": 0,
                "clay_render_count": 16,
                "has_mw_ready": False,
                "has_mw_docs_only": True,
                "printed": bool(st_entry.get("printed", True)),
                "shot_emberstage": bool(st_entry.get("shot_emberstage", False)),
                "published_mw": published_mw,
                "makerworld_url": str(st_entry.get("makerworld_url", "")),
                "paint_queue": False,
                "painted": False,
                "notes": str(st_entry.get("notes", "Working hardware rig — needs real rig photos + .3MF")),
                "stage": "published" if published_mw else "needs_emberstage",
                "thumb": thumb_rel,
                "copy_title": listing["title"] or "EmberStage Studio Lighting Rig",
                "copy_tags": listing["tags"] or "photobox, turntable, studio lighting, sk6812, esp32, raspberry pi",
                "copy_desc": listing["description"],
            }
        )

    return items


def export_makerworld_tracker_md(
    models: Optional[List[Dict]] = None,
    conflicts: Optional[List[Dict]] = None,
    output_path: Optional[Path] = None,
) -> Path:
    """Write a scannable Markdown MakerWorld Status Tracker to `!cosplaydad3d/MAKERWORLD_STATUS_TRACKER.md`."""
    if models is None:
        models = collect_all_pipeline_models()

    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    live = [m for m in models if m["stage"] == "published"]
    verifying = [m for m in models if m["stage"] == "verifying"]
    restricted = [m for m in models if m["stage"] == "restricted"]
    withdrawn = [m for m in models if m["stage"] == "withdrawn"]
    shelved = [m for m in models if m["stage"] == "shelved"]
    unpub = [m for m in models if m["stage"] not in ("published", "verifying", "restricted", "withdrawn", "shelved")]

    ready_now = [m for m in unpub if m["stage"] == "ready_to_upload"]
    has_photos = [m for m in unpub if m["stage"] == "five_yard_line"]
    docs_wait_shoot = [m for m in unpub if m["stage"] == "needs_emberstage" and m["has_mw_docs_only"]]
    sliced_wait_shoot = [m for m in unpub if m["stage"] == "needs_emberstage" and not m["has_mw_docs_only"] and m["profile_3mf_count"] > 0]
    stl_wait_slice_shoot = [m for m in unpub if m["stage"] == "needs_emberstage" and not m["has_mw_docs_only"] and m["profile_3mf_count"] == 0]
    cad_wip = [m for m in unpub if m["stage"] == "cad_wip"]

    lines: List[str] = [
        "# @CosplayDad3D — MakerWorld Publishing & EmberStage Shoot Tracker",
        "",
        f"> **Last Synced**: `{now_str}` | **Profile**: [makerworld.com/en/@CosplayDad3D](https://makerworld.com/en/@CosplayDad3D)",
        "> **Muse Publish Log (Source of Truth for Muse Uploads)**: Append new rows to `10_Muse_social_media_tracking/MakerWorld_Publish_Log.md` (`date | folder_key | short_id | status | title | url | notes`) and run `cd3d sync`. Do not hand-edit this generated tracker.",
        f"> **Interactive UI**: Run `c:\\P\\CosplayDad3D\\Launch_Command_Center.bat` (`http://127.0.0.1:5055`) to check boxes, open folders, and 1-click ingest EmberStage shoots!",
        "",
    ]

    if conflicts:
        lines += [
            f"## 🚨 Unresolved Publish Log Conflicts ({len(conflicts)}) — Manual Review Required",
            "*`cd3d sync` never silently overwrites a different existing URL. Review and re-run with `cd3d sync --resolve-url-conflict <folder_key>` if you intend to replace it.*",
            "",
            "| Folder Key | Status | Existing URL | Log URL | Details |",
            "| :--- | :---: | :--- | :--- | :--- |",
        ]
        for c in conflicts:
            lines.append(
                f"| `{c.get('folder_key', '')}` | `{c.get('status', '')}` | {c.get('existing_url') or '-'} | {c.get('log_url') or '-'} | {c.get('message', '')} |"
            )
        lines.append("")

    lines += [
        "## Snapshot Summary",
        "",
        "| Bucket | Count | What It Needs Next |",
        "| :--- | :---: | :--- |",
        f"| **✅ Live on MakerWorld** | **{len(live)}** | Already published on `@CosplayDad3D` |",
        f"| **⏳ Verifying on MakerWorld** | **{len(verifying)}** | Submitted — waiting on MakerWorld verification (**DO NOT RESUBMIT**) |",
        f"| **⚠️ Restricted / Appeal Pending** | **{len(restricted)}** | Restricted / appeal active (**DO NOT RESUBMIT / DO NOT RE-QUEUE**) |",
        f"| **🚀 Tier 1 — MakerWorld Ready + Has Real Photos** | **{len(ready_now)}** | **100% ready to upload right now!** (`MakerWorld_Ready/` + EmberStage photos + `.3mf`) |",
        f"| **🎯 Tier 2 — Has Real Print Photos (5-Yard Line)** | **{len(has_photos)}** | Already photographed! Just run `makerworld_ready` (+ slice `.3mf` where `0`) |",
        f"| **📋 Tier 3 — Upload Docs & Guides Built, Needs Photos** | **{len(docs_wait_shoot)}** | `MakerWorld_Ready/` docs/diagrams done — just print & shoot on EmberStage! |",
        f"| **📸 Tier 4 — `.3MF` Sliced & Ready to Print + Shoot** | **{len(sliced_wait_shoot)}** | Final STLs + `.3mf` ready — send to Bambu printer, shoot on EmberStage, `makerworld_ready` |",
        f"| **🧱 Tier 5 — Final STLs Done (Needs `.3MF` + Print + Shoot)** | **{len(stl_wait_slice_shoot)}** | Watertight STLs finished — slice `.3mf`, print, shoot on EmberStage |",
        f"| **🧪 Tier 6 — 2D Concept Only (No STL Yet)** | **{len(cad_wip)}** | Pull Tripo 3D mesh first |",
        f"| **📦 Shelved / Personal (Not for MakerWorld)** | **{len(shelved)}** | Personal/private keepsakes — files kept intact, permanently excluded from MakerWorld |",
        f"| **Total Unpublished Queue** | **{len(unpub)}** | *(Out of **{len(models)}** total catalog products; excludes {len(live)} live, {len(verifying)} verifying, {len(restricted)} restricted, {len(withdrawn)} withdrawn, {len(shelved)} shelved)* |",
        "",
        "---",
        "",
    ]

    if verifying:
        lines += [
            f"## ⏳ Verifying on MakerWorld — Do Not Resubmit ({len(verifying)})",
            "*Already submitted to MakerWorld Publish Manager. Wait for live URL and append a `LIVE` row to `10_Muse_social_media_tracking/MakerWorld_Publish_Log.md` once approved.*",
            "",
            "| Date | Code | Local Project | Title | Notes |",
            "| :---: | :---: | :--- | :--- | :--- |",
        ]
        for m in verifying:
            lines.append(
                f"| `{m.get('publish_date') or '-'}` | `{m['code']}` | `{m['id']}` | **{m['title']}** | {m.get('publish_notes') or 'Verifying on MakerWorld — do not resubmit'} |"
            )
        lines.append("")

    if restricted:
        lines += [
            f"## ⚠️ Restricted / Appeal Pending — Do Not Resubmit ({len(restricted)})",
            "*Currently restricted on MakerWorld. Do NOT re-queue, do NOT resubmit, and do NOT promote as live until appeal clears and a `LIVE` row is appended to `10_Muse_social_media_tracking/MakerWorld_Publish_Log.md`.*",
            "",
            "| Date | Code | Local Project | Title | MakerWorld URL | Notes |",
            "| :---: | :---: | :--- | :--- | :--- | :--- |",
        ]
        for m in restricted:
            u = m.get("makerworld_url") or ""
            ulink = f"[{u}]({u})" if u else "-"
            lines.append(
                f"| `{m.get('publish_date') or '-'}` | `{m['code']}` | `{m['id']}` | **{m['title']}** | {ulink} | {m.get('publish_notes') or 'Restricted / appeal pending — do not resubmit'} |"
            )
        lines.append("")

    lines += [
        f"## 🚀 Tier 1 — Unpublished, Has Real Photos & 100% `MakerWorld_Ready/` ({len(ready_now)})",
        "*Everything is inside `MakerWorld_Ready/` (4:3 & 3:4 covers, real EmberStage photos, 360° spin, `.3mf` profiles, `.scad` files, and `00_MAKERWORLD_UPLOAD_ANSWERS.docx`). Upload today!*",
        "",
        "| Done | Code | Model / Suite | Real Photos | `.3MF` | STLs | Upload Package Folder |",
        "| :---: | :---: | :--- | :---: | :---: | :---: | :--- |",
    ]
    for m in ready_now:
        lines.append(
            f"| [ ] | `{m['code']}` | **{m['title']}** | {m['real_photo_count']} | {m['profile_3mf_count']} | {m['stl_count']} | `{m['rel_dir']}/MakerWorld_Ready` |"
        )

    lines += [
        "",
        f"## 🎯 Tier 2 — Unpublished & Already Has Real Print Photos ({len(has_photos)})",
        "*Physical prints are already photographed in `07_Real_Print_Photos/` — fastest wins without even needing a new print!*",
        "",
        "| Done | Code | Model | Real Photos | `.3MF` | STLs | Lock | What's Left |",
        "| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for m in has_photos:
        need = "Run `makerworld_ready`" if m["profile_3mf_count"] > 0 else "Slice `.3mf` + run `makerworld_ready`"
        if m["shot_emberstage"]:
            need += " *(OAK-D/Rig shots ready)*"
        lock = "🔒 AL" if m["locked_al"] else "-"
        lines.append(
            f"| [ ] | `{m['code']}` | **{m['title']}** | {m['real_photo_count']} | {m['profile_3mf_count']} | {m['stl_count']} | {lock} | {need} |"
        )

    lines += [
        "",
        f"## 📋 Tier 3 — Upload Docs & CAD Galleries Pre-Built, Waiting on Real Photos ({len(docs_wait_shoot)})",
        "*`MakerWorld_Ready/` Word answers, PDF Build Guides, and technical diagrams are already finished — just needs physical print photos!*",
        "",
        "| Done | Code | Model | `.3MF` | STLs | Folder | What's Left |",
        "| :---: | :---: | :--- | :---: | :---: | :--- | :--- |",
    ]
    for m in docs_wait_shoot:
        need = "Shoot on EmberStage (`01..05` covers)" if m["profile_3mf_count"] > 0 else "Slice `.3mf` + Print & Shoot on EmberStage"
        lines.append(
            f"| [ ] | `{m['code']}` | **{m['title']}** | {m['profile_3mf_count']} | {m['stl_count']} | `{m['rel_dir']}` | {need} |"
        )

    lines += [
        "",
        f"## 📸 Tier 4 — `.3MF` Sliced & Ready to Print + Shoot on EmberStage ({len(sliced_wait_shoot)})",
        "*Both final `.stl` files and Bambu `.3mf` print profiles exist — ready to hit Print and drop onto the EmberStage turntable!*",
        "",
        "| Done | Code | Model | `.3MF` | STLs | Lock | Folder |",
        "| :---: | :---: | :--- | :---: | :---: | :---: | :--- |",
    ]
    for m in sliced_wait_shoot:
        lock = "🔒 AL" if m["locked_al"] else "-"
        lines.append(
            f"| [ ] | `{m['code']}` | **{m['title']}** | {m['profile_3mf_count']} | {m['stl_count']} | {lock} | `{m['rel_dir']}` |"
        )

    lines += [
        "",
        f"## 🧱 Tier 5 — Final STLs Complete (Needs `.3MF` + Print + EmberStage Shoot) ({len(stl_wait_slice_shoot)})",
        "",
        "| Done | Code | Model | STLs | Lock | Folder |",
        "| :---: | :---: | :--- | :---: | :---: | :--- |",
    ]
    for m in stl_wait_slice_shoot:
        lock = "🔒 AL" if m["locked_al"] else "-"
        lines.append(
            f"| [ ] | `{m['code']}` | **{m['title']}** | {m['stl_count']} | {lock} | `{m['rel_dir']}` |"
        )

    if cad_wip:
        lines += [
            "",
            f"## 🧪 Tier 6 — 2D Turnaround Concept Only (No STL Yet) ({len(cad_wip)})",
            "",
            "| Code | Model | Folder |",
            "| :---: | :--- | :--- |",
        ]
        for m in cad_wip:
            lines.append(f"| `{m['code']}` | **{m['title']}** | `{m['rel_dir']}` |")

    lines += [
        "",
        "---",
        "",
        f"## ✅ Already Live on MakerWorld ({len(live)})",
        "",
        "| Code | Local Project | Live MakerWorld Listing |",
        "| :---: | :--- | :--- |",
    ]
    for m in live:
        link = f"[{m['makerworld_url']}]({m['makerworld_url']})" if m["makerworld_url"] else "*(LIVE — exact URL pending readback & stamping)*"
        lines.append(f"| `{m['code']}` | `{m['id']}` | {link} |")

    if withdrawn:
        lines += [
            "",
            "---",
            "",
            f"## 🚫 Withdrawn / Superseded Listings ({len(withdrawn)})",
            "*Explicitly withdrawn from MakerWorld — do not resubmit unless Kevin directs.*",
            "",
            "| Date | Code | Local Project | Note |",
            "| :---: | :---: | :--- | :--- |",
        ]
        for m in withdrawn:
            note = m.get("publish_notes") or m.get("notes") or "Withdrawn"
            lines.append(f"| `{m.get('publish_date') or '-'}` | `{m['code']}` | `{m['id']}` | {note} |")

    if shelved:
        lines += [
            "",
            "---",
            "",
            f"## 📦 Shelved / Personal — Not for MakerWorld ({len(shelved)})",
            "*All project files remain preserved on Drive; permanently excluded from MakerWorld ready/upload queues.*",
            "",
            "| Code | Local Project | Note |",
            "| :---: | :--- | :--- |",
        ]
        for m in shelved:
            note = m.get("notes") or m.get("publish_notes") or "Personal / private — never list on MakerWorld"
            lines.append(f"| `{m['code']}` | `{m['id']}` | {note} |")

    lines.append("")
    target_path = Path(output_path) if output_path else MW_TRACKER_MD_PATH
    target_path.write_text("\n".join(lines), encoding="utf-8")
    return target_path


def collect_ig_queue() -> List[Dict]:
    batches: List[Dict] = []
    if not READY_DIR.exists():
        return batches
    for bdir in sorted(READY_DIR.iterdir()):
        if not bdir.is_dir() or not bdir.name.startswith("Batch_"):
            continue
        meta = parse_post_copy(bdir / "POST_COPY.md")
        ig_dir = bdir / "Instagram_Carousel"
        slides = []
        if ig_dir.exists():
            for p in sorted(ig_dir.iterdir()):
                if p.is_file() and not p.name.endswith(".poster.jpg"):
                    if p.suffix.lower() in IMAGE_EXTS:
                        slides.append(str(p.relative_to(DRIVE_ROOT)).replace("\\", "/"))
                    elif p.with_suffix(".poster.jpg").exists():
                        slides.append(str(p.with_suffix(".poster.jpg").relative_to(DRIVE_ROOT)).replace("\\", "/"))
        batches.append(
            {
                "folder": bdir.name,
                "title": meta.get("title") or bdir.name.replace("_", " "),
                "category": meta.get("category", ""),
                "caption": meta.get("ig_caption", ""),
                "mw_note": meta.get("mw_caption", ""),
                "slide_count": len(slides),
                "hero_thumb": slides[0] if slides else "",
                "rel_ig_dir": f"02_Ready_To_Post/{bdir.name}/Instagram_Carousel",
                "rel_dir": f"02_Ready_To_Post/{bdir.name}",
            }
        )
    return batches


@app.route("/api/overview")
def api_overview():
    models = collect_all_pipeline_models()
    shoots = scan_inbox_studio_shoots()
    ig_batches = collect_ig_queue()
    archived_count = sum(1 for d in ARCHIVE_DIR.iterdir() if d.is_dir()) if ARCHIVE_DIR.exists() else 0
    targets = list_all_project_targets()
    return jsonify(
        {
            "drive_root": str(DRIVE_ROOT),
            "models": models,
            "studio_shoots": shoots,
            "ig_batches": ig_batches,
            "archived_ig_count": archived_count,
            "targets": targets,
        }
    )


@app.route("/api/model/update", methods=["POST"])
def api_model_update():
    data = request.json or {}
    mid = str(data.get("id") or "").strip()
    if not mid:
        return jsonify({"error": "Missing model id"}), 400
    st = load_state()
    models_map = st.setdefault("models", {})
    cur = models_map.setdefault(mid, {})
    for key in ("printed", "shot_emberstage", "published_mw", "paint_queue", "painted"):
        if key in data:
            cur[key] = bool(data[key])
    if "published_mw" in data:
        cur["completed"] = bool(data["published_mw"])
    if "makerworld_url" in data:
        cur["makerworld_url"] = str(data["makerworld_url"]).strip()
    if "notes" in data:
        cur["notes"] = str(data["notes"])
    save_state(st)
    export_pi_model_catalog()
    export_makerworld_tracker_md()
    return jsonify({"ok": True, "state": cur})


@app.route("/api/open-folder", methods=["POST"])
def api_open_folder():
    data = request.json or {}
    rel = str(data.get("rel_path") or "").strip("/\\")
    target = (DRIVE_ROOT / Path(rel)).resolve()
    root_res = DRIVE_ROOT.resolve()
    if root_res not in target.parents and target != root_res:
        return jsonify({"error": "Invalid path"}), 403
    open_p = target if target.exists() else target.parent
    if os.name == "nt" and open_p.exists():
        os.startfile(str(open_p))
        return jsonify({"ok": True, "opened": str(open_p)})
    return jsonify({"error": f"Path not found: {target}"}), 404


@app.route("/api/studio/ingest", methods=["POST"])
def api_studio_ingest():
    data = request.json or {}
    target_id = str(data.get("target_id") or "").strip()
    velvet_cleanup = bool(data.get("velvet_cleanup", True))
    if not target_id:
        return jsonify({"error": "Select a target model first"}), 400
    try:
        res = ingest_target_from_inbox(
            target_query=target_id,
            max_picks=5,
            velvet_cleanup=velvet_cleanup,
            purge_inbox=True,
        )
        # Also mark target as shot_emberstage + printed in pipeline_state.json
        st = load_state()
        cur = st.setdefault("models", {}).setdefault(str(res["target_id"]), {})
        cur["printed"] = True
        cur["shot_emberstage"] = True
        save_state(st)
        export_makerworld_tracker_md()
        return jsonify({"ok": True, "result": res})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/ig/mark-posted", methods=["POST"])
def api_ig_mark_posted():
    data = request.json or {}
    folder = str(data.get("folder") or "")
    platforms = str(data.get("platforms") or "ig")
    m = re.match(r"^Batch_(\d+)_", folder)
    if not m:
        return jsonify({"error": "Invalid batch folder"}), 400
    try:
        mark_batch_posted(m.group(1), platforms=platforms)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/media/<path:rel_path>")
def serve_media(rel_path: str):
    target = (DRIVE_ROOT / Path(rel_path)).resolve()
    root_res = DRIVE_ROOT.resolve()
    if (root_res not in target.parents and target != root_res) or not target.is_file():
        abort(404)
    return send_file(str(target))


def _get_cosplay_accessories_data(force_refresh: bool = False) -> Dict:
    """Strictly READ-ONLY loader/scanner for MW_100..MW_117 (497 packs across 18 franchises)."""
    script_ready = PRIMED_BUILDER_SCRIPT.is_file()
    promote_ready = PROMOTE_SCRIPT.is_file()
    if not force_refresh and _COSPLAY_CACHE.get("data") is not None:
        return {
            **_COSPLAY_CACHE["data"],
            "source": "cache",
            "primed_script_available": script_ready,
            "promote_script_available": promote_ready,
        }

    try:
        data = scan_cosplay_accessories(drive_root=DRIVE_ROOT, ws_root=WORKSPACE_ROOT)
        _COSPLAY_CACHE["data"] = data
        return {
            **data,
            "source": "live_scan",
            "primed_script_available": script_ready,
            "promote_script_available": promote_ready,
        }
    except Exception:
        if COSPLAY_CATALOG_FALLBACK.is_file():
            data = json.loads(COSPLAY_CATALOG_FALLBACK.read_text(encoding="utf-8"))
            _COSPLAY_CACHE["data"] = data
            return {
                **data,
                "source": "catalog_fallback",
                "primed_script_available": script_ready,
                "promote_script_available": promote_ready,
            }
        raise


@app.route("/api/cosplay-accessories")
def api_cosplay_accessories():
    refresh = str(request.args.get("refresh", "")).strip().lower() in ("1", "true", "yes")
    try:
        payload = _get_cosplay_accessories_data(force_refresh=refresh)
        return jsonify(payload)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cosplay-accessories/prime", methods=["POST"])
def api_cosplay_accessories_prime():
    data = request.json or {}
    series = str(data.get("series") or "").strip().upper()
    code = str(data.get("code") or "").strip().upper()
    rel_path = str(data.get("rel_path") or "").strip("/\\")

    if not rel_path and _SERIES_RE.match(series) and _CHAR_CODE_RE.match(code):
        cat = _get_cosplay_accessories_data(force_refresh=False)
        for p in cat.get("packs") or []:
            if p.get("series") == series and p.get("code") == code:
                rel_path = str(p.get("rel_path") or "")
                break

    if not rel_path:
        return jsonify({"error": "Missing valid series/code or rel_path"}), 400

    pack_dir = (MW_DIR / Path(rel_path)).resolve()
    mw_res = MW_DIR.resolve()
    if mw_res not in pack_dir.parents:
        return jsonify({"error": "Invalid pack path"}), 403

    if PRIMED_BUILDER_SCRIPT.is_file() and _SERIES_RE.match(series) and _CHAR_CODE_RE.match(code):
        try:
            proc = subprocess.run(
                [sys.executable, str(PRIMED_BUILDER_SCRIPT), "--target", series, code],
                capture_output=True,
                text=True,
                timeout=300,
                cwd=str(WORKSPACE_ROOT),
            )
            _COSPLAY_CACHE["data"] = None
            if proc.returncode != 0:
                return jsonify(
                    {
                        "error": (proc.stderr or proc.stdout or "Prime script failed").strip()[-1200:],
                        "returncode": proc.returncode,
                    }
                ), 500
            return jsonify(
                {
                    "ok": True,
                    "mode": "primed_script",
                    "series": series,
                    "code": code,
                    "rel_path": rel_path,
                    "stdout": (proc.stdout or "")[-1200:],
                }
            )
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    primed_dir = pack_dir / "MakerWorld_Primed"
    ready_dir = pack_dir / "MakerWorld_Ready"
    open_target = ready_dir if ready_dir.is_dir() else (primed_dir if primed_dir.is_dir() else pack_dir)
    if not open_target.exists():
        return jsonify({"error": f"Path not found: {open_target}"}), 404

    open_rel = str(open_target.relative_to(DRIVE_ROOT.resolve())).replace("\\", "/")
    if os.name == "nt" and not app.testing:
        os.startfile(str(open_target))
    return jsonify(
        {
            "ok": True,
            "mode": "open_folder_fallback",
            "script_available": PRIMED_BUILDER_SCRIPT.is_file(),
            "series": series,
            "code": code,
            "opened": str(open_target),
            "rel_path": open_rel,
            "message": "Opened folder in Explorer (build_makerworld_primed.py not installed yet).",
        }
    )


def _has_traversal_token(val: str) -> bool:
    return any(tok in val for tok in ("..", "/", "\\", "\x00"))


def _validate_rel_pack_path(rel_path: str) -> Optional[Path]:
    """Return resolved path strictly inside MW_DIR, or None if path traversal is attempted."""
    raw = str(rel_path or "").strip()
    if not raw:
        return None
    if "\x00" in raw or raw.startswith(("/", "\\")) or re.match(r"^[a-zA-Z]:", raw):
        return None
    p_rel = Path(raw)
    if p_rel.is_absolute() or ".." in p_rel.parts:
        return None
    mw_res = MW_DIR.resolve()
    resolved = (mw_res / p_rel).resolve()
    if mw_res not in resolved.parents:
        return None
    return resolved


def _find_cosplay_char_dir(series: str, code: str) -> Optional[Path]:
    """Safely locate `<MW_DIR>/<series>_*/<code>_*` strictly under `MW_DIR`."""
    mw_res = MW_DIR.resolve()
    if not mw_res.is_dir():
        return None
    sdirs = sorted(d for d in mw_res.iterdir() if d.is_dir() and d.name.startswith(series + "_"))
    if not sdirs:
        return None
    cdirs = sorted(d for d in sdirs[0].iterdir() if d.is_dir() and d.name.startswith(code + "_"))
    if not cdirs:
        return None
    target = cdirs[0].resolve()
    if mw_res not in target.parents:
        return None
    return target


def _stamp_url_in_community_draft(draft_path: Path, live_url: str) -> bool:
    """Idempotently replace URL placeholders ONLY inside 1st-Comment sections of 00_COMMUNITY_POST_DRAFT.md."""
    if not draft_path.is_file():
        return False
    raw = draft_path.read_text(encoding="utf-8")
    lines = raw.splitlines(keepends=True)
    in_comment_section = False
    changed = False
    out_lines: List[str] = []
    for ln in lines:
        stripped = ln.strip()
        if stripped.startswith("### "):
            in_comment_section = "1st comment" in stripped.lower()
        elif stripped.startswith("## "):
            in_comment_section = False
        if in_comment_section and EXISTING_MW_URL_OR_TOKEN_RE.search(ln):
            new_ln = EXISTING_MW_URL_OR_TOKEN_RE.sub(live_url, ln)
            if new_ln != ln:
                changed = True
            out_lines.append(new_ln)
        else:
            out_lines.append(ln)
    if changed:
        draft_path.write_text("".join(out_lines), encoding="utf-8")
    return changed


@app.route("/api/cosplay-accessories/promote", methods=["POST"])
def api_cosplay_accessories_promote():
    data = request.json or {}
    raw_series = str(data.get("series") or "").strip()
    raw_code = str(data.get("code") or "").strip()
    raw_rel = str(data.get("rel_path") or "").strip()
    raw_photos_dir = str(data.get("photos_dir") or "").strip()
    dry_run = bool(data.get("dry_run", False))

    # Strict path-traversal guard (403)
    if _has_traversal_token(raw_series) or _has_traversal_token(raw_code):
        return jsonify({"ok": False, "promoted": False, "error": "Invalid series/code (path traversal blocked)"}), 403

    if raw_rel:
        if _validate_rel_pack_path(raw_rel) is None:
            return jsonify({"ok": False, "promoted": False, "error": "Invalid rel_path (path traversal blocked)"}), 403

    photos_dir_arg: Optional[Path] = None
    if raw_photos_dir:
        if "\x00" in raw_photos_dir or ".." in Path(raw_photos_dir).parts:
            return jsonify({"ok": False, "promoted": False, "error": "Invalid photos_dir (path traversal blocked)"}), 403
        d_res = DRIVE_ROOT.resolve()
        p_cand = Path(raw_photos_dir)
        p_res = p_cand.resolve() if p_cand.is_absolute() else (d_res / p_cand).resolve()
        if d_res not in p_res.parents and p_res != d_res:
            return jsonify({"ok": False, "promoted": False, "error": "Invalid photos_dir (outside workspace Drive root)"}), 403
        photos_dir_arg = p_res

    series = raw_series.upper()
    code = raw_code.upper()
    if not series or not code:
        return jsonify({"ok": False, "promoted": False, "error": "Missing required 'series' and 'code'"}), 400

    # Block MW_01..MW_99 and MW_100 strictly (403)
    m_mw = re.match(r"^MW_0*(\d+)$", series)
    if series == "MW_100" or (m_mw and int(m_mw.group(1)) < 100):
        return jsonify(
            {
                "ok": False,
                "promoted": False,
                "error": f"Blocked series '{series}': only MW_101–MW_117 cosplay accessory packs can be promoted.",
            }
        ), 403

    if not _PROMOTE_SERIES_RE.match(series) or not _CHAR_CODE_RE.match(code):
        return jsonify(
            {
                "ok": False,
                "promoted": False,
                "error": "Invalid series or code (expected MW_101..MW_117 and C001..C999)",
            }
        ), 400

    if not PROMOTE_SCRIPT.is_file():
        return jsonify({"ok": False, "promoted": False, "error": "promote_primed_to_ready.py not found"}), 500

    cmd = [
        sys.executable,
        str(PROMOTE_SCRIPT),
        "--target",
        series,
        code,
        "--drive-root",
        str(DRIVE_ROOT),
        "--json",
    ]
    if photos_dir_arg is not None:
        cmd.extend(["--photos-dir", str(photos_dir_arg)])
    if dry_run:
        cmd.append("--dry-run")
    if app.testing:
        cmd.append("--no-sync")

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
            cwd=str(WORKSPACE_ROOT),
        )
    except Exception as e:
        return jsonify({"ok": False, "promoted": False, "error": str(e)}), 500

    stdout_txt = (proc.stdout or "").strip()
    payload: Optional[Dict] = None
    if stdout_txt:
        try:
            payload = json.loads(stdout_txt)
        except Exception:
            # Fallback: parse last JSON line if any stdout chatter occurred
            for ln in reversed(stdout_txt.splitlines()):
                ln_s = ln.strip()
                if ln_s.startswith("{") and ln_s.endswith("}"):
                    try:
                        payload = json.loads(ln_s)
                        break
                    except Exception:
                        pass

    if not isinstance(payload, dict):
        err_msg = (proc.stderr or stdout_txt or "Promotion script failed").strip()[-1200:]
        return jsonify({"ok": False, "promoted": False, "error": err_msg, "returncode": proc.returncode}), 500

    if payload.get("promoted"):
        _COSPLAY_CACHE["data"] = None
        return jsonify(payload), 200

    if payload.get("needs_real_photos"):
        if payload.get("primed_auto_built"):
            _COSPLAY_CACHE["data"] = None
        return jsonify(payload), 200

    if payload.get("dry_run") and payload.get("ok"):
        return jsonify(payload), 200

    err_txt = str(payload.get("error") or proc.stderr or "Promotion failed")
    status_code = 403 if ("blocked" in err_txt.lower() or "traversal" in err_txt.lower()) else 400
    return jsonify(payload), status_code


@app.route("/api/cosplay-accessories/stamp-url", methods=["POST"])
def api_cosplay_accessories_stamp_url():
    data = request.json or {}
    raw_series = str(data.get("series") or "").strip()
    raw_code = str(data.get("code") or "").strip()
    raw_url = str(data.get("url") or "").strip()
    raw_rel = str(data.get("rel_path") or "").strip()
    dm_keyword_in = str(data.get("dm_keyword") or "").strip() or None

    # Strict path-traversal guard (403)
    if _has_traversal_token(raw_series) or _has_traversal_token(raw_code):
        return jsonify({"ok": False, "error": "Invalid series/code (path traversal blocked)"}), 403

    if raw_rel and _validate_rel_pack_path(raw_rel) is None:
        return jsonify({"ok": False, "error": "Invalid rel_path (path traversal blocked)"}), 403

    series = raw_series.upper()
    code = raw_code.upper()
    if not _SERIES_RE.match(series) or not _CHAR_CODE_RE.match(code):
        return jsonify({"ok": False, "error": "Invalid series or code (expected MW_100..MW_117 and C001..C999)"}), 400

    if not raw_url:
        return jsonify({"ok": False, "error": "Missing MakerWorld URL"}), 400

    try:
        live_url = validate_makerworld_model_url(raw_url)
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

    char_dir = _find_cosplay_char_dir(series, code)
    if char_dir is None:
        return jsonify({"ok": False, "error": f"Cosplay pack not found for {series}-{code}"}), 404

    man_path = char_dir / "ACCESSORY_MANIFEST.json"
    if not man_path.is_file():
        return jsonify({"ok": False, "error": f"Missing ACCESSORY_MANIFEST.json for {series}-{code}"}), 404

    try:
        manifest = json.loads(man_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return jsonify({"ok": False, "error": f"Failed to parse manifest: {exc}"}), 500

    project_id = str(manifest.get("project_id") or f"{series}-{code}")
    character = str(manifest.get("character") or char_dir.name.replace("_", " "))
    franchise = str(manifest.get("game") or series)
    rel_pack = f"{char_dir.parent.name}/{char_dir.name}"
    stls = int(manifest.get("total_unique_stls") or len(manifest.get("pieces") or []))
    pla_g = round(float(manifest.get("total_full_costume_pla_g") or 0.0), 1)
    plates = int((manifest.get("bambu_3mf_profile") or {}).get("plate_count") or len((manifest.get("bambu_3mf_profile") or {}).get("plates") or []))

    funnel_dir = DRIVE_ROOT / "08_Instagram_Advertising_And_MakerWorld_Funnel"
    reg_path, reg_data = load_or_init_registry(funnel_dir)
    reg_key = f"{series}-{code}"
    existing = reg_data.get("models", {}).get(reg_key, {}) if isinstance(reg_data.get("models"), dict) else {}

    mw_title = f"{character} Cosplay Hardware Kit - {franchise}"
    if len(mw_title) > 50:
        mw_title = mw_title[:50].rsplit(" ", 1)[0].rstrip(" -:&,|/")

    final_kw = infer_dm_keyword(reg_key, char_dir.name, existing_kw=dm_keyword_in or existing.get("dm_keyword"))
    tag_line = f"Cosplay Hardware Kit • {franchise}"
    desc_line = f"{stls} Watertight STLs • {plates} Bambu Plates • ~{pla_g:.1f}g PLA • Built-In Hidden Mounts"
    now_iso = datetime.datetime.now().isoformat(timespec="seconds")

    reg_data["updated_at"] = now_iso
    reg_data.setdefault("models", {})[reg_key] = {
        "short_id": reg_key,
        "project_id": project_id,
        "series": series,
        "code": code,
        "folder": char_dir.name,
        "rel_path": rel_pack,
        "mw_title": mw_title,
        "url": live_url,
        "dm_keyword": final_kw,
        "archetype": "cosplay_led",
        "tag_line": tag_line,
        "desc_line": desc_line,
        "emoji": "✨",
        "updated_at": now_iso,
    }
    reg_path.write_text(json.dumps(reg_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Idempotently stamp URL into Facebook community post draft / brag docx if present
    draft_updated = _stamp_url_in_community_draft(
        char_dir / "Facebook_And_Community_Ready" / "00_COMMUNITY_POST_DRAFT.md",
        live_url,
    )
    fb_docx = char_dir / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fb_docx.is_file():
        try:
            update_facebook_brag_docx(char_dir, live_url, drive_root=DRIVE_ROOT)
        except Exception:
            pass

    if not app.testing and (funnel_dir / "MakerWorld_Bio_Link_Hub_Preview.html").is_file():
        try:
            update_bio_link_hub_html(
                funnel_dir=funnel_dir,
                workspace_root=WORKSPACE_ROOT,
                folder_name=reg_key,
                mw_title=mw_title,
                live_url=live_url,
                emoji="✨",
                tag_line=tag_line,
                desc_line=desc_line,
            )
        except Exception:
            pass

    # Refresh catalog cache & sync workspace JSON (skip workspace JSON write during unit tests)
    _COSPLAY_CACHE["data"] = None
    catalog_synced = False
    if not app.testing:
        try:
            write_cosplay_catalog()
            catalog_synced = True
        except Exception:
            pass

    fresh = _get_cosplay_accessories_data(force_refresh=True)
    updated_pack = None
    for p in fresh.get("packs") or []:
        if p.get("series") == series and p.get("code") == code:
            updated_pack = p
            break

    return jsonify(
        {
            "ok": True,
            "stamped": True,
            "series": series,
            "code": code,
            "project_id": project_id,
            "status": (updated_pack or {}).get("status", "published"),
            "url": live_url,
            "dm_keyword": final_kw,
            "registry_path": str(reg_path),
            "community_draft_updated": draft_updated,
            "catalog_synced": catalog_synced,
            "pack": updated_pack,
        }
    ), 200


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>@CosplayDad3D — Desktop Pipeline Command Center</title>
  <style>
    :root {
      --bg: #090d16;
      --panel: #111827;
      --card: #162032;
      --border: #26354d;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --amber: #f59e0b;
      --green: #10b981;
      --purple: #a855f7;
      --rose: #f43f5e;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg); color: var(--text);
    }
    header {
      position: sticky; top: 0; z-index: 50;
      background: rgba(9, 13, 22, 0.92); backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border); padding: 14px 24px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px;
    }
    .brand { display: flex; align-items: center; gap: 12px; font-weight: 800; font-size: 1.2rem; }
    .brand span.hl { color: var(--accent); }
    .nav-tabs { display: flex; gap: 8px; flex-wrap: wrap; }
    .tab-btn {
      background: var(--panel); color: var(--muted); border: 1px solid var(--border);
      padding: 9px 15px; border-radius: 9px; cursor: pointer; font-weight: 700; font-size: 0.9rem;
    }
    .tab-btn.active { background: var(--accent); color: #06121e; border-color: var(--accent); }
    .container { max-width: 1640px; margin: 0 auto; padding: 20px 24px 60px; }

    .kpi-row {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
      gap: 12px; margin-bottom: 18px;
    }
    .kpi {
      background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
      padding: 14px 16px; cursor: pointer; transition: border-color 0.15s, transform 0.12s;
    }
    .kpi:hover { border-color: var(--accent); transform: translateY(-1px); }
    .kpi.active { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); }
    .kpi .num { font-size: 1.75rem; font-weight: 900; line-height: 1.1; }
    .kpi .lbl { font-size: 0.8rem; color: var(--muted); margin-top: 4px; font-weight: 600; }

    .toolbar {
      display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between;
      margin-bottom: 18px; background: var(--panel); padding: 12px 16px; border-radius: 12px; border: 1px solid var(--border);
    }
    input[type="search"], select {
      background: var(--bg); color: var(--text); border: 1px solid var(--border);
      padding: 9px 13px; border-radius: 8px; font-size: 0.9rem; min-width: 260px;
    }

    .grid {
      display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 16px;
    }
    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 14px;
      overflow: hidden; display: flex; flex-direction: column;
    }
    .card-thumb {
      height: 210px; background: #070a12; position: relative; overflow: hidden;
      display: flex; align-items: center; justify-content: center;
    }
    .card-thumb img { width: 100%; height: 100%; object-fit: cover; }
    .badges-top {
      position: absolute; top: 9px; left: 9px; right: 9px;
      display: flex; justify-content: space-between; gap: 6px; pointer-events: none;
    }
    .badge {
      padding: 4px 8px; border-radius: 6px; font-size: 0.72rem; font-weight: 800;
      background: rgba(9, 13, 22, 0.86); border: 1px solid var(--border);
    }
    .badge.al { color: #fbbf24; border-color: #f59e0b; }
    .badge.ready { color: #34d399; border-color: #10b981; }
    .badge.yard5 { color: #38bdf8; border-color: #38bdf8; }
    .badge.wave1 { color: #c084fc; border-color: #a855f7; }
    .card-body { padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; flex: 1; }
    .card-title { font-size: 1rem; font-weight: 800; margin: 0; line-height: 1.3; }
    .spec-strip { display: flex; flex-wrap: wrap; gap: 6px; font-size: 0.75rem; color: var(--muted); }
    .spec-chip { background: rgba(255,255,255,0.05); padding: 3px 8px; border-radius: 5px; }
    .spec-chip.ok { color: #6ee7b7; background: rgba(16,185,129,0.14); }
    .spec-chip.miss { color: #fda4af; background: rgba(244,63,94,0.13); }

    .toggles {
      display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px;
      padding: 8px 10px; background: rgba(0,0,0,0.22); border-radius: 8px; font-size: 0.8rem;
    }
    .toggles label { display: flex; align-items: center; gap: 6px; cursor: pointer; user-select: none; }
    .btn-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; }
    .btn {
      background: var(--panel); color: var(--text); border: 1px solid var(--border);
      padding: 7px 10px; border-radius: 7px; font-size: 0.78rem; font-weight: 700; cursor: pointer;
    }
    .btn:hover { border-color: var(--accent); color: var(--accent); }
    .btn.primary { background: var(--accent); color: #06121e; border-color: var(--accent); }
    .btn.green { background: var(--green); color: #051b12; border-color: var(--green); }
    .btn.gold { background: var(--amber); color: #160c02; border-color: var(--amber); }
    .franchise-grid {
      display: grid; grid-template-columns: repeat(auto-fill, minmax(225px, 1fr));
      gap: 9px; margin-bottom: 16px;
    }
    .fr-card {
      background: var(--panel); border: 1px solid var(--border); border-radius: 10px;
      padding: 10px 12px; cursor: pointer; transition: border-color 0.14s, transform 0.12s;
      display: flex; flex-direction: column; gap: 5px;
    }
    .fr-card:hover { border-color: var(--amber); transform: translateY(-1px); }
    .fr-card.active { border-color: var(--amber); box-shadow: 0 0 0 1px var(--amber); background: #192338; }
    .fr-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: 0.84rem; font-weight: 800; }
    .fr-counts { display: flex; flex-wrap: wrap; gap: 5px; font-size: 0.71rem; color: var(--muted); }
    .fr-pill { background: rgba(255,255,255,0.05); padding: 2px 6px; border-radius: 4px; font-weight: 700; }
    .fr-pill.pub { color: #34d399; background: rgba(16,185,129,0.16); }
    .fr-pill.rdy { color: #38bdf8; background: rgba(56,189,248,0.15); }
    .fr-pill.prm { color: #fbbf24; background: rgba(245,158,11,0.15); }
    .cosplay-card {
      background: var(--card); border: 1px solid var(--border); border-radius: 13px;
      padding: 14px 15px; display: flex; flex-direction: column; gap: 9px;
    }
    .cosplay-card.status-published { border-color: rgba(16,185,129,0.6); }
    .cosplay-card.status-ready { border-color: rgba(56,189,248,0.55); }
    .cosplay-card.status-primed { border-color: rgba(245,158,11,0.55); }
    .cosplay-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; }
    .tag-chip {
      background: rgba(245,158,11,0.12); border: 1px solid rgba(245,158,11,0.28);
      color: #fde68a; padding: 2px 7px; border-radius: 5px; font-size: 0.71rem; font-weight: 700;
    }
    .tag-chip.riot {
      background: rgba(16,185,129,0.14); border-color: rgba(16,185,129,0.42); color: #6ee7b7;
    }
    .toast {
      position: fixed; bottom: 22px; right: 22px; background: #0f172a; color: #38bdf8;
      border: 1px solid #38bdf8; padding: 11px 18px; border-radius: 10px; font-weight: 700;
      display: none; z-index: 200; box-shadow: 0 10px 28px rgba(0,0,0,0.5);
    }
    .modal-backdrop {
      position: fixed; inset: 0; background: rgba(5, 9, 18, 0.78); backdrop-filter: blur(4px);
      display: none; align-items: center; justify-content: center; z-index: 250; padding: 18px;
    }
    .modal-backdrop.open { display: flex; }
    .modal-box {
      background: var(--panel); border: 1px solid var(--border); border-radius: 14px;
      width: min(640px, 100%); max-height: 88vh; overflow-y: auto;
      box-shadow: 0 20px 54px rgba(0,0,0,0.65); padding: 18px 20px;
      display: flex; flex-direction: column; gap: 12px;
    }
    .modal-header {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      border-bottom: 1px solid var(--border); padding-bottom: 10px;
    }
    .modal-header h3 { margin: 0; font-size: 1.05rem; }
    .modal-input {
      width: 100%; background: var(--bg); color: var(--text); border: 1px solid var(--border);
      padding: 10px 12px; border-radius: 8px; font-size: 0.9rem;
    }
    .modal-input:focus { outline: none; border-color: var(--accent); }
    .modal-err {
      display: none; background: rgba(244,63,94,0.14); border: 1px solid rgba(244,63,94,0.45);
      color: #fda4af; padding: 9px 11px; border-radius: 8px; font-size: 0.82rem; font-weight: 600;
    }
    .shot-item {
      background: rgba(255,255,255,0.03); border: 1px solid var(--border);
      border-radius: 8px; padding: 9px 11px; font-size: 0.81rem; line-height: 1.4;
    }
    .modal-footer { display: flex; justify-content: flex-end; gap: 8px; flex-wrap: wrap; padding-top: 6px; }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <span>🛡️ @CosplayDad<span class="hl">3D</span> Desktop Command Center</span>
      <span style="font-size:0.78rem;color:var(--muted);font-weight:600;" id="driveLabel"></span>
    </div>
    <div class="nav-tabs">
      <button class="tab-btn" onclick="switchTab('queue')" id="tab-queue">🔥 Next Print Cockpit</button>
      <button class="tab-btn active" onclick="switchTab('mw')" id="tab-mw">🚀 MakerWorld 2-Wave Funnel</button>
      <button class="tab-btn" onclick="switchTab('cosplay')" id="tab-cosplay">✨ Cosplay Library (497)</button>
      <button class="tab-btn" onclick="switchTab('studio')" id="tab-studio">💡 EmberStage Inbox</button>
      <button class="tab-btn" onclick="switchTab('ig')" id="tab-ig">📸 Instagram Queue</button>
      <a class="tab-btn" href="https://cosplaydad3d.web.app" target="_blank" style="text-decoration:none;">💬 Live Support Forum ↗</a>
    </div>
  </header>

  <div class="container">
    <div id="view-queue" style="display:none;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;flex-wrap:wrap;">
        <span style="font-size:0.84rem;color:var(--muted);font-weight:700;">Zero-Idle Printer Cockpit — live 4-slot AMS swap minimizer &amp; time-window queue</span>
        <a class="btn primary" href="/print-queue" target="_blank" rel="noopener" style="text-decoration:none;">↗ Open Fullscreen / Mobile View</a>
      </div>
      <iframe id="printQueueFrame" src="about:blank" data-src="/print-queue?embedded=1" title="Zero-Idle Printer Cockpit" style="width:100%;height:82vh;min-height:680px;border:1px solid var(--border);border-radius:14px;background:#080c14;"></iframe>
    </div>

    <div id="view-mw">
      <div class="kpi-row" id="mwKpis"></div>
      <div class="toolbar">
        <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
          <input type="search" id="mwSearch" placeholder="Search MW_60, Lantern, Bracer, Pauldron, Plinth..." oninput="renderMw()" />
          <span style="font-size:0.82rem;color:var(--muted);">
            <b>2-Wave Tip:</b> Shoot raw unpainted prints on EmberStage (Wave 1) &amp; publish first; star only your top favorites for Wave 2 painting!
          </span>
        </div>
        <button class="btn" onclick="openFolder('04_MakerWorld_Models')">📂 Open 04_MakerWorld_Models</button>
      </div>
      <div class="grid" id="mwGrid"></div>
    </div>

    <div id="view-cosplay" style="display:none;">
      <div class="kpi-row" id="cosplayKpis"></div>
      <div class="toolbar">
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
          <input type="search" id="cosplaySearch" placeholder="Search character, MW_100..117, C001, Halo, Mask..." oninput="renderCosplay(true)" style="min-width:240px;" />
          <select id="cosplayFranchise" onchange="renderCosplay(true)" style="min-width:190px;"></select>
          <select id="cosplayStatus" onchange="renderCosplay(true)" style="min-width:140px;">
            <option value="all">All Statuses</option>
            <option value="built">🧱 Built</option>
            <option value="primed">⚡ Primed</option>
            <option value="ready">🚀 Upload Ready</option>
            <option value="published">✅ Published</option>
          </select>
          <select id="cosplayMaxPla" onchange="renderCosplay(true)" style="min-width:175px;">
            <option value="0">All PLA Weights</option>
            <option value="150">⚡ Quick Test (&lt; 150g PLA)</option>
            <option value="100">🪶 Ultra-Light (&lt; 100g PLA)</option>
            <option value="250">📦 Medium (&lt; 250g PLA)</option>
          </select>
          <select id="cosplaySort" onchange="renderCosplay(true)" style="min-width:165px;">
            <option value="franchise">Sort: Franchise</option>
            <option value="pla_asc">Sort: Lowest PLA</option>
            <option value="stls_desc">Sort: Most STLs</option>
            <option value="status">Sort: Status</option>
          </select>
        </div>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <span id="cosplayMatchCount" style="font-size:0.82rem;color:var(--muted);font-weight:700;"></span>
          <button class="btn" onclick="loadCosplayLibrary(true)">↻ Refresh Live Scan</button>
        </div>
      </div>
      <div class="franchise-grid" id="cosplayFranchiseGrid"></div>
      <div class="grid" id="cosplayGrid"></div>
      <div id="cosplayLoadMore" style="display:none;justify-content:center;gap:10px;margin-top:18px;">
        <button class="btn gold" onclick="loadMoreCosplay()">Show 60 More Packs</button>
        <button class="btn" onclick="showAllCosplay()">Show All Matching</button>
      </div>
    </div>

    <div id="view-studio" style="display:none;">
      <div class="toolbar">
        <div>
          <b>💡 EmberStage Live Captures in 01_Inbox_Drop</b>
          <span style="color:var(--muted);font-size:0.85rem;margin-left:10px;">Auto-crops desktop towers using manifest ROI + removes dark velvet dust specks</span>
        </div>
        <button class="btn" onclick="openFolder('01_Inbox_Drop')">📂 Open 01_Inbox_Drop</button>
      </div>
      <div class="grid" id="studioGrid"></div>
    </div>

    <div id="view-ig" style="display:none;">
      <div class="toolbar">
        <div>
          <b id="igHeaderCount">📸 Active Instagram Batches</b>
          <span style="color:var(--muted);font-size:0.85rem;margin-left:10px;" id="igArchivedNote"></span>
        </div>
        <button class="btn" onclick="openFolder('02_Ready_To_Post')">📂 Open 02_Ready_To_Post</button>
      </div>
      <div class="grid" id="igGrid"></div>
    </div>
  </div>

  <div class="modal-backdrop" id="promotePhotosModal" onclick="if(event.target===this) closePromoteModal()">
    <div class="modal-box">
      <div class="modal-header">
        <h3 id="promoteModalTitle">📸 Real Physical Print Photos Required</h3>
        <button class="btn" onclick="closePromoteModal()">✕</button>
      </div>
      <div id="promoteModalSummary" style="font-size:0.86rem;color:#fde68a;background:rgba(245,158,11,0.12);border:1px solid rgba(245,158,11,0.35);padding:10px 12px;border-radius:8px;line-height:1.45;"></div>
      <div id="promoteModalShots" style="display:flex;flex-direction:column;gap:7px;"></div>
      <div class="modal-footer">
        <button class="btn primary" id="promoteOpenPhotosBtn" onclick="openPromotePhotosFolder()">📂 Open 07_Real_Print_Photos</button>
        <button class="btn" onclick="closePromoteModal()">Close</button>
      </div>
    </div>
  </div>

  <div class="modal-backdrop" id="stampUrlModal" onclick="if(event.target===this) closeStampUrlModal()">
    <div class="modal-box">
      <div class="modal-header">
        <h3 id="stampModalTitle">🔗 Stamp Live MakerWorld URL</h3>
        <button class="btn" onclick="closeStampUrlModal()">✕</button>
      </div>
      <div id="stampModalSub" style="font-size:0.83rem;color:var(--muted);"></div>
      <div>
        <label style="display:block;font-size:0.8rem;font-weight:700;margin-bottom:5px;">Live MakerWorld Model Page URL *</label>
        <input type="url" class="modal-input" id="stampUrlInput" placeholder="https://makerworld.com/en/models/1234567-character-cosplay-kit" />
      </div>
      <div>
        <label style="display:block;font-size:0.8rem;font-weight:700;margin-bottom:5px;">Comment-to-DM Keyword (optional)</label>
        <input type="text" class="modal-input" id="stampKeywordInput" placeholder="Auto-inferred from character name if left blank" />
      </div>
      <div class="modal-err" id="stampModalErr"></div>
      <div class="modal-footer">
        <button class="btn" onclick="closeStampUrlModal()">Cancel</button>
        <button class="btn green" id="stampSaveBtn" onclick="submitStampUrl()">✅ Stamp URL &amp; Flip to Published</button>
      </div>
    </div>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    let STATE = { models: [], studio_shoots: [], ig_batches: [], targets: [] };
    let activeFilter = "all";
    let COSPLAY = { loaded: false, data: null, visible: 60, filtered: [] };
    const COSPLAY_STATUS_ORDER = { published: 0, ready: 1, primed: 2, built: 3 };

    function escHtml(s) {
      return String(s ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function toast(msg) {
      const el = document.getElementById("toast");
      el.textContent = msg;
      el.style.display = "block";
      clearTimeout(window._tTimer);
      window._tTimer = setTimeout(() => { el.style.display = "none"; }, 2400);
    }

    async function loadAll() {
      const r = await fetch("/api/overview");
      STATE = await r.json();
      document.getElementById("driveLabel").textContent = STATE.drive_root;
      document.getElementById("tab-studio").textContent = `💡 EmberStage Inbox (${STATE.studio_shoots.length})`;
      document.getElementById("tab-ig").textContent = `📸 Instagram Queue (${STATE.ig_batches.length})`;
      renderKpis();
      renderMw();
      renderStudio();
      renderIg();
    }

    function switchTab(t) {
      for (const k of ["mw", "cosplay", "studio", "ig", "queue"]) {
        const vEl = document.getElementById("view-" + k);
        const tEl = document.getElementById("tab-" + k);
        if (vEl) vEl.style.display = (k === t) ? "block" : "none";
        if (tEl) tEl.classList.toggle("active", k === t);
      }
      if (t === "queue") {
        const fr = document.getElementById("printQueueFrame");
        if (fr && fr.getAttribute("src") === "about:blank") {
          fr.setAttribute("src", fr.getAttribute("data-src") || "/print-queue?embedded=1");
        }
      }
      if (t === "cosplay" && !COSPLAY.loaded) {
        loadCosplayLibrary(false);
      }
    }

    function setFilter(f) {
      activeFilter = f;
      renderKpis();
      renderMw();
    }

    function renderKpis() {
      const m = STATE.models;
      const counts = {
        all: m.length,
        ready_to_upload: m.filter(x => x.stage === "ready_to_upload").length,
        five_yard_line: m.filter(x => x.stage === "five_yard_line").length,
        sliced_needs_shoot: m.filter(x => x.stage === "needs_emberstage" && x.profile_3mf_count > 0).length,
        needs_emberstage: m.filter(x => x.stage === "needs_emberstage").length,
        published: m.filter(x => x.published_mw).length,
        paint_queue: m.filter(x => x.paint_queue && !x.painted).length,
      };
      const cards = [
        ["all", counts.all, "All Catalog Products", "#f1f5f9"],
        ["ready_to_upload", counts.ready_to_upload, "🚀 Upload Ready (Photos + MW_Ready)", "#34d399"],
        ["five_yard_line", counts.five_yard_line, "🎯 Has Real Photos (Needs MW_Ready)", "#38bdf8"],
        ["sliced_needs_shoot", counts.sliced_needs_shoot, "🖨️ .3MF Sliced (Print & Shoot Next)", "#fbbf24"],
        ["needs_emberstage", counts.needs_emberstage, "📸 All Needs EmberStage Shoot", "#c084fc"],
        ["published", counts.published, "✅ Live on MakerWorld", "#10b981"],
      ];
      document.getElementById("mwKpis").innerHTML = cards.map(([k, num, lbl, col]) => `
        <div class="kpi ${activeFilter === k ? 'active' : ''}" onclick="setFilter('${k}')">
          <div class="num" style="color:${col}">${num}</div>
          <div class="lbl">${lbl}</div>
        </div>
      `).join("");
    }

    async function toggleModel(id, field, val) {
      await fetch("/api/model/update", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, [field]: val })
      });
      await loadAll();
      toast(`Saved ${id} (${field})`);
    }

    async function openFolder(rel_path) {
      const r = await fetch("/api/open-folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rel_path })
      });
      const d = await r.json();
      if (d.ok) toast("Opened folder in Explorer");
      else toast(d.error || "Could not open folder");
    }

    function copyText(txt, label) {
      navigator.clipboard.writeText(txt || "");
      toast(`Copied ${label}!`);
    }

    function renderMw() {
      const q = (document.getElementById("mwSearch").value || "").toLowerCase().trim();
      const list = STATE.models.filter(x => {
        if (activeFilter === "five_yard_line" && x.stage !== "five_yard_line") return false;
        if (activeFilter === "sliced_needs_shoot" && !(x.stage === "needs_emberstage" && x.profile_3mf_count > 0)) return false;
        if (activeFilter === "needs_emberstage" && x.stage !== "needs_emberstage") return false;
        if (activeFilter === "ready_to_upload" && x.stage !== "ready_to_upload") return false;
        if (activeFilter === "published" && !x.published_mw) return false;
        if (activeFilter === "paint_queue" && !(x.paint_queue && !x.painted)) return false;
        if (q && !(`${x.id} ${x.title} ${x.category}`).toLowerCase().includes(q)) return false;
        return true;
      });

      document.getElementById("mwGrid").innerHTML = list.map(x => {
        const imgHtml = x.thumb
          ? `<img src="/media/${encodeURI(x.thumb)}" loading="lazy" />`
          : `<span style="color:var(--muted);font-size:0.85rem;">No preview yet</span>`;
        let stageBadge = `<span class="badge">${x.code}</span>`;
        if (x.published_mw) stageBadge = `<span class="badge ready">✅ Live on MW</span>`;
        else if (x.stage === "shelved") stageBadge = `<span class="badge al">📦 Shelved / Personal</span>`;
        else if (x.stage === "ready_to_upload") stageBadge = `<span class="badge ready">🚀 Upload Ready</span>`;
        else if (x.stage === "five_yard_line") stageBadge = `<span class="badge yard5">🎯 Has Photos</span>`;
        else if (x.has_mw_docs_only) stageBadge = `<span class="badge al">📋 Docs Built • Needs Shoot</span>`;
        else if (x.stage === "needs_emberstage") stageBadge = `<span class="badge wave1">📸 Needs Shoot</span>`;

        const safeTitle = encodeURIComponent(x.copy_title || "");
        const safeTags = encodeURIComponent(x.copy_tags || "");
        const safeDesc = encodeURIComponent(x.copy_desc || "");

        return `
        <div class="card">
          <div class="card-thumb">
            ${imgHtml}
            <div class="badges-top">
              ${stageBadge}
              ${x.locked_al ? '<span class="badge al">🔒 AL Locked Mesh</span>' : ''}
            </div>
          </div>
          <div class="card-body">
            <h3 class="card-title">${x.code} • ${x.title}</h3>
            <div class="spec-strip">
              <span class="spec-chip ${(x.stl_count || x.scad_count) ? 'ok' : 'miss'}">STL: ${x.stl_count}${x.scad_count ? ' + SCAD' : ''}</span>
              <span class="spec-chip ${x.real_photo_count ? 'ok' : 'miss'}">Real Photos: ${x.real_photo_count}</span>
              <span class="spec-chip ${x.profile_3mf_count ? 'ok' : 'miss'}">.3MF: ${x.profile_3mf_count}</span>
              <span class="spec-chip ${x.has_mw_ready ? 'ok' : ''}">${x.has_mw_ready ? '✅ Ready Pkg' : (x.has_mw_docs_only ? '📋 Docs Only' : 'No Ready Pkg')}</span>
            </div>
            <div class="toggles">
              <label><input type="checkbox" ${x.printed ? 'checked' : ''} onchange="toggleModel('${x.id}','printed',this.checked)" /> 🖨️ Printed</label>
              <label><input type="checkbox" ${x.shot_emberstage ? 'checked' : ''} onchange="toggleModel('${x.id}','shot_emberstage',this.checked)" /> 💡 Shot on Rig</label>
              <label><input type="checkbox" ${x.paint_queue ? 'checked' : ''} onchange="toggleModel('${x.id}','paint_queue',this.checked)" /> 🎨 Wave 2 Paint</label>
              <label><input type="checkbox" ${x.published_mw ? 'checked' : ''} onchange="toggleModel('${x.id}','published_mw',this.checked)" /> 🚀 Live on MW</label>
            </div>
            <div class="btn-row">
              <button class="btn primary" onclick="openFolder('${x.rel_dir}')">📂 Folder</button>
              ${(x.has_mw_ready || x.has_mw_docs_only) ? `<button class="btn green" onclick="openFolder('${x.rel_dir}/MakerWorld_Ready')">📦 Upload Kit</button>` : `<button class="btn" onclick="openFolder('${x.rel_dir}/05_Final_STL_Under500k')">🧱 STLs</button>`}
              <button class="btn" onclick="copyText(decodeURIComponent('${safeTitle}'),'Title')">📋 Title</button>
              ${x.makerworld_url ? `<a class="btn green" href="${x.makerworld_url}" target="_blank" style="text-decoration:none;">🔗 Live MW ↗</a>` : (x.copy_desc ? `<button class="btn" onclick="copyText(decodeURIComponent('${safeDesc}'),'Description')">📋 Desc</button>` : '')}
            </div>
          </div>
        </div>`;
      }).join("");
    }

    async function ingestShoot(folder, selectId) {
      const target_id = document.getElementById(selectId).value;
      toast("Polishing & routing EmberStage shoot...");
      const r = await fetch("/api/studio/ingest", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ shoot: folder, target_id, velvet_cleanup: true })
      });
      const d = await r.json();
      if (d.ok) {
        toast(`Routed to ${d.result.target_id}!`);
        await loadAll();
      } else {
        toast(d.error || "Ingest failed");
      }
    }

    function renderStudio() {
      if (!STATE.studio_shoots.length) {
        document.getElementById("studioGrid").innerHTML = `<div style="color:var(--muted);padding:24px;">No waiting EmberStage shoots in 01_Inbox_Drop. Snap a set on the Pi 5 console!</div>`;
        return;
      }
      document.getElementById("studioGrid").innerHTML = STATE.studio_shoots.map((s, idx) => {
        const files = s.files || s.images || [];
        const imgFiles = files.filter(fn => /\.(jpg|jpeg|png)$/i.test(fn));
        const relPrefix = (s.mode === "legacy_folder") ? ('01_Inbox_Drop/' + s.folder + '/') : '01_Inbox_Drop/';
        const thumb = imgFiles.length ? `/media/${encodeURI(relPrefix + imgFiles[0])}` : "";
        const sugId = s.suggested_target ? s.suggested_target.id : "";
        const opts = STATE.targets.map(t => `<option value="${t.id}" ${t.id === sugId ? 'selected' : ''}>${t.code} — ${t.title}</option>`).join("");
        const rawDir = (s.mode === "legacy_folder") ? ('01_Inbox_Drop/' + s.folder) : '01_Inbox_Drop';
        return `
        <div class="card">
          <div class="card-thumb">${thumb ? `<img src="${thumb}" />` : ''}</div>
          <div class="card-body">
            <h3 class="card-title">${s.subject_tag}</h3>
            <div class="spec-strip">
              <span class="spec-chip">${s.image_count ?? imgFiles.length} photos</span>
              <span class="spec-chip">Luma: ${s.subject_luma}</span>
              <span class="spec-chip">Glare: ${s.glare_pct}%</span>
              ${s.prop_color ? `<span class="spec-chip">${s.prop_color}</span>` : ''}
            </div>
            <select id="sel_${idx}" style="width:100%;min-width:0;">${opts}</select>
            <div class="btn-row">
              <button class="btn green" onclick="ingestShoot('${s.folder}', 'sel_${idx}')">✨ Polish &amp; Route to Model</button>
              <button class="btn" onclick="openFolder('${rawDir}')">📂 Raw</button>
            </div>
          </div>
        </div>`;
      }).join("");
    }

    async function markBatch(folder, platforms) {
      const r = await fetch("/api/ig/mark-posted", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ folder, platforms })
      });
      const d = await r.json();
      if (d.ok) {
        toast(`Archived ${folder}!`);
        await loadAll();
      } else {
        toast(d.error || "Error archiving batch");
      }
    }

    function renderIg() {
      document.getElementById("igHeaderCount").textContent = `📸 Active Instagram Queue (${STATE.ig_batches.length} Ready)`;
      document.getElementById("igArchivedNote").textContent = `• ${STATE.archived_ig_count} batches in 03_Posted_Archive`;
      document.getElementById("igGrid").innerHTML = STATE.ig_batches.map(b => {
        const safeCap = encodeURIComponent(b.caption || "");
        return `
        <div class="card">
          <div class="card-thumb">
            ${b.hero_thumb ? `<img src="/media/${encodeURI(b.hero_thumb)}" loading="lazy" />` : ''}
            <div class="badges-top"><span class="badge">${b.slide_count} slides</span></div>
          </div>
          <div class="card-body">
            <h3 class="card-title">${b.title}</h3>
            <p style="font-size:0.8rem;color:var(--muted);margin:0;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;">${b.caption || ''}</p>
            <div class="btn-row">
              <button class="btn primary" onclick="openFolder('${b.rel_ig_dir}')">📂 IG Slides</button>
              <button class="btn" onclick="copyText(decodeURIComponent('${safeCap}'),'IG Caption')">📋 Copy Caption</button>
              <button class="btn green" onclick="markBatch('${b.folder}','ig')">✅ Posted IG</button>
              <button class="btn green" onclick="markBatch('${b.folder}','both')">🚀 Posted Both</button>
            </div>
          </div>
        </div>`;
      }).join("");
    }

    async function loadCosplayLibrary(forceRefresh = false) {
      const grid = document.getElementById("cosplayGrid");
      if (!COSPLAY.loaded || forceRefresh) {
        grid.innerHTML = `<div style="color:var(--muted);padding:24px;">Scanning MW_100–MW_117 cosplay accessory packs...</div>`;
      }
      try {
        const r = await fetch(forceRefresh ? "/api/cosplay-accessories?refresh=1" : "/api/cosplay-accessories");
        const d = await r.json();
        if (!r.ok || d.error) throw new Error(d.error || ("HTTP " + r.status));
        COSPLAY.data = d;
        COSPLAY.loaded = true;
        const total = (d.summary && d.summary.characters) || (d.packs || []).length;
        document.getElementById("tab-cosplay").textContent = `✨ Cosplay Library (${total})`;
        populateCosplayFranchiseSelect();
        renderCosplay(true);
        if (forceRefresh) toast(`Refreshed ${total} cosplay packs (${d.source})`);
      } catch (err) {
        grid.innerHTML = `<div style="color:#fda4af;padding:24px;">Failed to load Cosplay Library: ${escHtml(err.message)}</div>`;
      }
    }

    function populateCosplayFranchiseSelect() {
      const sel = document.getElementById("cosplayFranchise");
      const cur = sel.value || "all";
      const list = (COSPLAY.data && COSPLAY.data.franchises) || [];
      sel.innerHTML = `<option value="all">All ${list.length} Franchises</option>` +
        list.map(f => `<option value="${escHtml(f.series)}">${escHtml(f.series)} · ${escHtml(f.short)} (${f.count})</option>`).join("");
      sel.value = cur;
    }

    function setCosplayQuickFilter(kind) {
      const stSel = document.getElementById("cosplayStatus");
      const plaSel = document.getElementById("cosplayMaxPla");
      if (kind === "quick150") {
        stSel.value = "all";
        plaSel.value = (plaSel.value === "150") ? "0" : "150";
      } else {
        plaSel.value = "0";
        stSel.value = kind;
      }
      renderCosplay(true);
    }

    function selectCosplayFranchise(series) {
      const sel = document.getElementById("cosplayFranchise");
      sel.value = (sel.value === series) ? "all" : series;
      renderCosplay(true);
    }

    function buildCosplaySummaryText(p) {
      const ipNote = p.ip_tier === "GREEN_FREE_ONLY"
        ? "100% Free Non-Commercial (Riot Games Legal Jibber Jabber — Zero Paywalls/Resale)"
        : `Free Non-Commercial Fan CAD (${p.rights_holder || "Safe Harbor"})`;
      const tagStr = (p.tags && p.tags.length) ? p.tags.join(", ") : "Parametric Garment Hardware";
      return [
        `${p.series}-${p.code} — ${p.character} Cosplay Accessories Pack (${p.franchise})`,
        `STLs: ${p.stls} watertight 2-manifold (${p.heroes} bespoke heroes, ${p.curved} body-contoured curved) | ${p.pcs} printed pieces`,
        `Bambu .3MF: ${p.plates} plates (~${p.pla_g}g total PLA) | Zero Tripo 3D | Zero Clear/Resin`,
        `Hardware Features: ${tagStr}`,
        `IP Notice: ${ipNote}`,
        `Folder: 04_MakerWorld_Models/${p.rel_path}`,
      ].join("\n");
    }

    async function primeCosplayPack(series, code, rel_path) {
      toast(`Running prime/open for ${series}-${code}...`);
      try {
        const r = await fetch("/api/cosplay-accessories/prime", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ series, code, rel_path }),
        });
        const d = await r.json();
        if (d.ok) {
          if (d.mode === "primed_script") {
            toast(`Primed ${series}-${code}! Refreshing status...`);
            await loadCosplayLibrary(true);
          } else {
            toast(d.message || `Opened ${series}-${code} folder in Explorer`);
          }
        } else {
          toast(d.error || "Prime action failed");
        }
      } catch (err) {
        toast("Prime error: " + err.message);
      }
    }

    let _promotePhotosRel = "";
    let _stampTarget = { series: "", code: "", character: "" };

    function closePromoteModal() {
      document.getElementById("promotePhotosModal").classList.remove("open");
    }

    function openPromotePhotosFolder() {
      if (_promotePhotosRel) openFolder(_promotePhotosRel);
    }

    async function promoteCosplayPack(series, code, rel_path) {
      toast(`Checking real print photos for ${series}-${code}...`);
      try {
        const r = await fetch("/api/cosplay-accessories/promote", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ series, code, rel_path }),
        });
        const d = await r.json();
        if (d.promoted) {
          toast(`🚀 Promoted ${series}-${code} -> MakerWorld_Ready!`);
          await loadCosplayLibrary(true);
          return;
        }
        if (d.needs_real_photos) {
          _promotePhotosRel = `04_MakerWorld_Models/${rel_path}/07_Real_Print_Photos`;
          document.getElementById("promoteModalTitle").textContent = `📸 Real Print Photos Required — ${series}-${code}`;
          const ign = (d.ignored_cad_proofs || []).length;
          document.getElementById("promoteModalSummary").innerHTML =
            `<b>Promotion Refused (Zero-Fake Policy):</b> Found <b>${d.found_real_photos ?? 0}</b> genuine physical print photo(s) (minimum <b>${d.min_required ?? 2}</b> required; ignored ${ign} CAD proof file(s)).<br/>` +
            `Drop real camera/EmberStage photos into <code>07_Real_Print_Photos/</code> and click <b>Promote → Ready</b> again!`;
          const shots = d.shot_list || [];
          document.getElementById("promoteModalShots").innerHTML = shots.map((s, i) => `
            <div class="shot-item">
              <div><b style="color:var(--accent);">${i + 1}. ${escHtml(s.slot)}</b> <span style="color:var(--muted);">[${escHtml(s.aspect)}]</span></div>
              <div style="color:#6ee7b7;font-size:0.77rem;">${escHtml(s.mw_slot)}</div>
              <div style="color:var(--muted);margin-top:2px;">${escHtml(s.rule)}</div>
            </div>
          `).join("");
          document.getElementById("promotePhotosModal").classList.add("open");
          return;
        }
        toast(d.error || d.message || "Promotion failed");
      } catch (err) {
        toast("Promote error: " + err.message);
      }
    }

    function openStampUrlModal(series, code, character, existingUrl) {
      _stampTarget = { series, code, character };
      document.getElementById("stampModalTitle").textContent = `🔗 Stamp Live MakerWorld URL — ${series}-${code}`;
      document.getElementById("stampModalSub").textContent = `${character} • Updates live_makerworld_links.json, refreshes catalog, and flips pack status to Published.`;
      document.getElementById("stampUrlInput").value = existingUrl || "";
      document.getElementById("stampKeywordInput").value = "";
      const errEl = document.getElementById("stampModalErr");
      errEl.style.display = "none";
      errEl.textContent = "";
      document.getElementById("stampUrlModal").classList.add("open");
      setTimeout(() => document.getElementById("stampUrlInput").focus(), 40);
    }

    function closeStampUrlModal() {
      document.getElementById("stampUrlModal").classList.remove("open");
    }

    async function submitStampUrl() {
      const url = (document.getElementById("stampUrlInput").value || "").trim();
      const dm_keyword = (document.getElementById("stampKeywordInput").value || "").trim();
      const errEl = document.getElementById("stampModalErr");
      const btn = document.getElementById("stampSaveBtn");
      errEl.style.display = "none";
      if (!url) {
        errEl.textContent = "Please paste a live https://makerworld.com/en/models/... URL.";
        errEl.style.display = "block";
        return;
      }
      btn.disabled = true;
      try {
        const r = await fetch("/api/cosplay-accessories/stamp-url", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            series: _stampTarget.series,
            code: _stampTarget.code,
            url,
            dm_keyword: dm_keyword || undefined,
          }),
        });
        const d = await r.json();
        if (!r.ok || !d.ok) {
          errEl.textContent = d.error || "Failed to stamp MakerWorld URL";
          errEl.style.display = "block";
          return;
        }
        closeStampUrlModal();
        toast(`✅ Stamped live MakerWorld URL for ${_stampTarget.series}-${_stampTarget.code}!`);
        await loadCosplayLibrary(true);
      } catch (err) {
        errEl.textContent = "Request error: " + err.message;
        errEl.style.display = "block";
      } finally {
        btn.disabled = false;
      }
    }

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closePromoteModal();
        closeStampUrlModal();
      }
    });

    function renderCosplay(resetLimit = false) {
      if (!COSPLAY.data) return;
      if (resetLimit) COSPLAY.visible = 60;

      const d = COSPLAY.data;
      const packs = d.packs || [];
      const franchises = d.franchises || [];
      const sc = (d.summary && d.summary.status_counts) || {};
      const quickCnt = packs.filter(p => Number(p.pla_g) > 0 && Number(p.pla_g) < 150).length;
      const activeSt = document.getElementById("cosplayStatus").value;
      const activePla = Number(document.getElementById("cosplayMaxPla").value || 0);
      const activeFr = document.getElementById("cosplayFranchise").value;

      const kpiCards = [
        ["all", packs.length, `All Cosplay Kits (${franchises.length} Franchises)`, "#f1f5f9", activeSt === "all" && activePla === 0],
        ["built", sc.built || 0, "🧱 Built (STLs + .3MF Verified)", "#cbd5e1", activeSt === "built"],
        ["primed", sc.primed || 0, "⚡ Primed (MakerWorld_Primed)", "#fbbf24", activeSt === "primed"],
        ["ready", sc.ready || 0, "🚀 Upload Ready (MakerWorld_Ready)", "#38bdf8", activeSt === "ready"],
        ["published", sc.published || 0, "✅ Published on MakerWorld", "#10b981", activeSt === "published"],
        ["quick150", quickCnt, "⚡ Quick Test Prints (< 150g PLA)", "#c084fc", activePla === 150],
      ];
      document.getElementById("cosplayKpis").innerHTML = kpiCards.map(([k, num, lbl, col, isAct]) => `
        <div class="kpi ${isAct ? "active" : ""}" onclick="setCosplayQuickFilter('${k}')">
          <div class="num" style="color:${col}">${num}</div>
          <div class="lbl">${lbl}</div>
        </div>
      `).join("");

      document.getElementById("cosplayFranchiseGrid").innerHTML = franchises.map(f => `
        <div class="fr-card ${activeFr === f.series ? "active" : ""}" onclick="selectCosplayFranchise('${escHtml(f.series)}')">
          <div class="fr-top">
            <span>${escHtml(f.short)} <span style="color:var(--muted);font-size:0.72rem;">${escHtml(f.series)}</span></span>
            <span style="color:var(--amber);">${f.count}</span>
          </div>
          <div class="fr-counts">
            <span class="fr-pill">B:${f.built}</span>
            <span class="fr-pill ${f.primed ? "prm" : ""}">P:${f.primed}</span>
            <span class="fr-pill ${f.ready ? "rdy" : ""}">R:${f.ready}</span>
            <span class="fr-pill ${f.published ? "pub" : ""}">L:${f.published}</span>
            <span class="fr-pill">${f.stls} STLs</span>
          </div>
        </div>
      `).join("");

      const q = (document.getElementById("cosplaySearch").value || "").toLowerCase().trim();
      const tokens = q ? q.split(/\s+/).filter(Boolean) : [];
      const sortMode = document.getElementById("cosplaySort").value;

      const filtered = packs.filter(p => {
        if (activeFr !== "all" && p.series !== activeFr) return false;
        if (activeSt !== "all" && p.status !== activeSt) return false;
        if (activePla > 0 && Number(p.pla_g) >= activePla) return false;
        if (tokens.length) {
          const hay = `${p.series} ${p.code} ${p.series}-${p.code} ${p.character} ${p.franchise} ${p.rights_holder} ${p.status} ${(p.tags || []).join(" ")}`.toLowerCase();
          for (const tok of tokens) {
            if (!hay.includes(tok)) return false;
          }
        }
        return true;
      });

      filtered.sort((a, b) => {
        if (sortMode === "pla_asc") return (a.pla_g - b.pla_g) || a.series.localeCompare(b.series) || a.code.localeCompare(b.code);
        if (sortMode === "stls_desc") return (b.stls - a.stls) || (b.heroes - a.heroes) || a.series.localeCompare(b.series);
        if (sortMode === "status") {
          return ((COSPLAY_STATUS_ORDER[a.status] ?? 9) - (COSPLAY_STATUS_ORDER[b.status] ?? 9)) || a.series.localeCompare(b.series) || a.code.localeCompare(b.code);
        }
        return a.series.localeCompare(b.series) || a.code.localeCompare(b.code);
      });

      COSPLAY.filtered = filtered;
      document.getElementById("cosplayMatchCount").textContent = `Showing ${filtered.length} / ${packs.length} packs`;
      renderCosplayCards();
    }

    function renderCosplayCards() {
      const grid = document.getElementById("cosplayGrid");
      const list = COSPLAY.filtered;
      if (!list.length) {
        grid.innerHTML = `<div style="color:var(--muted);padding:24px;">No cosplay packs match the active filters.</div>`;
        document.getElementById("cosplayLoadMore").style.display = "none";
        return;
      }

      const slice = list.slice(0, COSPLAY.visible);
      const hasPrimeScript = !!(COSPLAY.data && COSPLAY.data.primed_script_available);

      grid.innerHTML = slice.map(p => {
        let stBadge = `<span class="badge">🧱 Built</span>`;
        if (p.status === "published") stBadge = `<span class="badge ready">✅ Published</span>`;
        else if (p.status === "ready") stBadge = `<span class="badge yard5">🚀 Ready</span>`;
        else if (p.status === "primed") stBadge = `<span class="badge al">⚡ Primed</span>`;

        const fullRel = `04_MakerWorld_Models/${p.rel_path}`;
        const readyRel = `${fullRel}/MakerWorld_Ready`;
        const primedRel = (p.status === "ready" || p.status === "published") ? readyRel : `${fullRel}/MakerWorld_Primed`;
        const safeSum = encodeURIComponent(buildCosplaySummaryText(p));
        const safeRelEnc = encodeURIComponent(fullRel);
        const safePrimedEnc = encodeURIComponent(primedRel);
        const safePackRelEnc = encodeURIComponent(p.rel_path);
        const safeCharEnc = encodeURIComponent(p.character || "");
        const safeUrlEnc = encodeURIComponent(p.url || "");
        const canPromote = p.series !== "MW_100";

        const ipChip = p.ip_tier === "GREEN_FREE_ONLY"
          ? `<span class="tag-chip riot">⚖️ Riot Free Non-Commercial</span>`
          : "";
        const tagChips = (p.tags || []).map(t => `<span class="tag-chip">${escHtml(t)}</span>`).join("");

        let lifecycleBtns = "";
        if (p.status === "built") {
          lifecycleBtns = `<button class="btn ${hasPrimeScript ? "gold" : ""}" onclick="primeCosplayPack('${escHtml(p.series)}','${escHtml(p.code)}',decodeURIComponent('${safePackRelEnc}'))">${hasPrimeScript ? "⚡ Build Primed Kit" : "📦 Open Primed / Kit"}</button>`;
        } else if (p.status === "primed") {
          lifecycleBtns =
            `<button class="btn gold" onclick="openFolder(decodeURIComponent('${safePrimedEnc}'))">📦 Open Primed Kit</button>` +
            (canPromote ? `<button class="btn green" onclick="promoteCosplayPack('${escHtml(p.series)}','${escHtml(p.code)}',decodeURIComponent('${safePackRelEnc}'))">🚀 Promote → Ready</button>` : "");
        } else if (p.status === "ready") {
          lifecycleBtns =
            `<button class="btn gold" onclick="openFolder(decodeURIComponent('${safePrimedEnc}'))">📦 Open Ready Kit</button>` +
            `<button class="btn green" onclick="openStampUrlModal('${escHtml(p.series)}','${escHtml(p.code)}',decodeURIComponent('${safeCharEnc}'),decodeURIComponent('${safeUrlEnc}'))">🔗 Stamp MW URL</button>`;
        } else {
          lifecycleBtns =
            `<button class="btn" onclick="openFolder(decodeURIComponent('${safePrimedEnc}'))">📦 Open Ready Kit</button>` +
            `<button class="btn gold" onclick="openStampUrlModal('${escHtml(p.series)}','${escHtml(p.code)}',decodeURIComponent('${safeCharEnc}'),decodeURIComponent('${safeUrlEnc}'))">🏷️ Stamp MW URL</button>`;
        }

        return `
        <div class="cosplay-card status-${escHtml(p.status)}">
          <div class="cosplay-top">
            <span class="badge al">${escHtml(p.series)} · ${escHtml(p.code)}</span>
            ${stBadge}
          </div>
          <h3 class="card-title">${escHtml(p.character)}</h3>
          <div style="font-size:0.78rem;color:var(--accent);font-weight:700;margin-top:-4px;">${escHtml(p.franchise)} <span style="color:var(--muted);font-weight:600;">(${escHtml(p.rights_holder)})</span></div>
          <div class="spec-strip">
            <span class="spec-chip ok">${p.stls} STLs</span>
            <span class="spec-chip">${p.heroes} Heroes</span>
            <span class="spec-chip">${p.curved} Curved</span>
            <span class="spec-chip ok">${p.plates}p .3MF</span>
            <span class="spec-chip ${p.pla_g < 150 ? "ok" : ""}">~${p.pla_g}g PLA (${p.pcs} pcs)</span>
            ${p.flagged ? `<span class="spec-chip miss">${p.flagged} Flagged</span>` : ""}
          </div>
          <div class="spec-strip">${ipChip}${tagChips}</div>
          <div class="btn-row">
            <button class="btn primary" onclick="openFolder(decodeURIComponent('${safeRelEnc}'))">📂 Open Folder</button>
            ${lifecycleBtns}
            <button class="btn" onclick="copyText(decodeURIComponent('${safeSum}'),'MakerWorld Summary')">📋 Copy MW Summary</button>
            ${p.url ? `<a class="btn green" href="${escHtml(p.url)}" target="_blank" style="text-decoration:none;">🔗 Live MW ↗</a>` : ""}
          </div>
        </div>`;
      }).join("");

      const rem = list.length - slice.length;
      const lm = document.getElementById("cosplayLoadMore");
      if (rem > 0) {
        lm.style.display = "flex";
        lm.querySelector(".gold").textContent = `Show ${Math.min(60, rem)} More (${rem} remaining)`;
      } else {
        lm.style.display = "none";
      }
    }

    function loadMoreCosplay() {
      COSPLAY.visible += 60;
      renderCosplayCards();
    }

    function showAllCosplay() {
      COSPLAY.visible = COSPLAY.filtered.length;
      renderCosplayCards();
    }

    loadAll();
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return Response(INDEX_HTML, mimetype="text/html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="@CosplayDad3D Desktop Pipeline Command Center")
    parser.add_argument("--export-tracker", action="store_true", help="Regenerate MAKERWORLD_STATUS_TRACKER.md and exit")
    args = parser.parse_args()
    if args.export_tracker:
        out = export_makerworld_tracker_md()
        print(f"[Tracker] Wrote MakerWorld Status Tracker -> {out}")
        sys.exit(0)

    export_makerworld_tracker_md()
    port = int(os.environ.get("COSPLAYDAD_HUB_PORT", "5055"))
    print(f"============================================================")
    print(f"  @CosplayDad3D Desktop Command Center")
    print(f"  URL: http://127.0.0.1:{port}")
    print(f"  Tracker MD: {MW_TRACKER_MD_PATH}")
    print(f"  Drive Root: {DRIVE_ROOT}")
    print(f"============================================================")
    app.run(host="127.0.0.1", port=port, debug=False)
