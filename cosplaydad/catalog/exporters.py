#!/usr/bin/env python3
"""
Derived View Exporters (`cosplaydad.catalog.exporters`)
=======================================================
Takes the Single Source of Truth (`catalog_master.json`) and cleanly updates all
downstream read-only views so nothing drifts out of sync:
  1. `!cosplaydad3d/catalog_master.json` (canonical master index)
  2. `!cosplaydad3d/pipeline_state.json` (reconciles any live MakerWorld URLs)
  3. `!cosplaydad3d/09_EmberStage_Studio_Lighting_Rig/cosplaydad_models.json` (Pi 5 rig dropdown)
  4. `!cosplaydad3d/MAKERWORLD_STATUS_TRACKER.md` (human-readable Markdown tracker)
  5. Optional: `pwa_public/catalog.json` (Builder Support Forum PWA catalog)
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

from cosplaydad.catalog.publish_log import ingest_makerworld_publish_log
from cosplaydad.catalog.store import build_master_catalog, save_master_catalog
from cosplaydad.config import find_drive_root, find_workspace_root


def reconcile_pipeline_state(catalog: Dict[str, Any], drive_root: Path) -> int:
    """
    Non-destructively sync live MakerWorld URLs discovered in `live_makerworld_links.json`
    into `pipeline_state.json` so Command Center always reflects every live listing.
    Never re-promotes entries marked `VERIFYING` or `RESTRICTED`.
    Returns count of entries updated.
    """
    state_path = drive_root / "pipeline_state.json"
    if state_path.exists():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception:
            state = {"models": {}}
    else:
        state = {"models": {}}

    models_map = state.setdefault("models", {})
    updated = 0
    for item in catalog.get("models", []):
        if item.get("stage") in ("verifying", "restricted", "shelved", "withdrawn"):
            continue
        if item.get("published_mw") and item.get("makerworld_url"):
            entry = models_map.setdefault(item["id"], {})
            if entry.get("shelved") or str(entry.get("publish_status") or "").strip().upper() in (
                "VERIFYING",
                "RESTRICTED",
                "SHELVED",
                "WITHDRAWN",
                "DRAFT",
                "PERSONAL",
                "PRIVATE",
            ):
                continue
            changed = False
            if not entry.get("published_mw"):
                entry["published_mw"] = True
                changed = True
            if not entry.get("publish_status"):
                entry["publish_status"] = "LIVE"
                changed = True
            if not entry.get("makerworld_url"):
                entry["makerworld_url"] = item["makerworld_url"]
                changed = True
            if not entry.get("makerworld_title") and item.get("title"):
                entry["makerworld_title"] = item["title"]
                changed = True
            if changed:
                updated += 1

    if updated > 0 or not state_path.exists():
        state["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
        state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return updated


def sync_all(
    drive_root: Optional[Path] = None,
    with_pwa: bool = False,
    resolve_conflicts: Optional[Sequence[str]] = None,
    stamp_guides: bool = True,
    workspace_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Run full Single Source of Truth sync:
    1. Ingest append-only Muse publish log (`10_Muse_social_media_tracking/MakerWorld_Publish_Log.md`)
    2. Build & persist `catalog_master.json` + reconcile `pipeline_state.json`
    3. Regenerate Pi 5 `cosplaydad_models.json` and `MAKERWORLD_STATUS_TRACKER.md` (+ optional PWA)
    """
    droot = Path(drive_root) if drive_root else find_drive_root()
    ws_root = Path(workspace_root) if workspace_root else find_workspace_root()

    muse_log_res = ingest_makerworld_publish_log(
        drive_root=droot,
        workspace_root=ws_root,
        resolve_conflicts=resolve_conflicts,
        stamp_guides=stamp_guides,
    )

    catalog = build_master_catalog(droot)
    if muse_log_res.get("conflicts"):
        catalog["publish_log_conflicts"] = muse_log_res["conflicts"]
    master_path = save_master_catalog(catalog, droot)
    reconciled = reconcile_pipeline_state(catalog, droot)

    results: Dict[str, Any] = {
        "master_catalog": str(master_path),
        "total_models": catalog["summary"]["total_models"],
        "live_links_registered": catalog["summary"]["live_links_registered"],
        "by_stage": catalog["summary"]["by_stage"],
        "by_series_band": catalog["summary"]["by_series_band"],
        "pipeline_state_reconciled": reconciled,
        "muse_publish_log": muse_log_res,
    }

    is_default_drive = drive_root is None
    if is_default_drive:
        # Rebuild Pi 5 EmberStage model catalog (`09_EmberStage_Studio_Lighting_Rig/cosplaydad_models.json`)
        try:
            from cosplaydad.media.emberstage_ingest import export_pi_model_catalog

            pi_out = export_pi_model_catalog()
            results["pi_catalog"] = str(pi_out)
        except Exception as exc:
            results["pi_catalog_error"] = str(exc)

        # Rebuild MAKERWORLD_STATUS_TRACKER.md
        try:
            from cosplaydad.ops.command_center import export_makerworld_tracker_md

            tracker_out = export_makerworld_tracker_md(
                conflicts=muse_log_res.get("conflicts") or None,
            )
            results["tracker_md"] = str(tracker_out)
        except Exception as exc:
            results["tracker_md_error"] = str(exc)

    if with_pwa:
        try:
            from cosplaydad.catalog.sync_support import sync_catalog

            pwa_res = sync_catalog()
            results["pwa_catalog_synced"] = True
            results["pwa_model_count"] = len(pwa_res.get("models", [])) if isinstance(pwa_res, dict) else None
        except Exception as exc:
            results["pwa_catalog_error"] = str(exc)

    return results
