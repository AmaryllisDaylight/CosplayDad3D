#!/usr/bin/env python3
"""
Local-First Viral Blitz Tracker & Throttled Google Drive Sync Engine (`push_blitz_to_gdrive.py`)
===============================================================================================
Keeps heavy STL/3MF/PNG outputs in `_local_blitz_staging/models/` during high-concurrency
Antigravity blitz runs so `GoogleDriveFS.exe` is never overwhelmed, then pushes verified
passing models cleanly to `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\` on demand!

Usage:
  python generators/viral_makerworld_suite/push_blitz_to_gdrive.py status
  python generators/viral_makerworld_suite/push_blitz_to_gdrive.py push --dry-run
  python generators/viral_makerworld_suite/push_blitz_to_gdrive.py push --models MW_201,MW_202
  python generators/viral_makerworld_suite/push_blitz_to_gdrive.py push --all --throttle-sec 2.5
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
from typing import Any

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from path_config import find_drive_root

STAGING_ROOT = REPO_ROOT / "_local_blitz_staging"
MODELS_ROOT = STAGING_ROOT / "models"
MANIFEST_PATH = STAGING_ROOT / "BLITZ_MANIFEST.json"
DASHBOARD_PATH = STAGING_ROOT / "BLITZ_DASHBOARD.md"

HARD_LOCKED_RE = re.compile(r"^MW_(\d+AL|10\d|11\d)(?:_|$)", re.IGNORECASE)


def scan_staged_models() -> list[dict[str, Any]]:
    """Scan `_local_blitz_staging/models/MW_*` and collect QA & file inventory."""
    MODELS_ROOT.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    for folder in sorted(MODELS_ROOT.iterdir()):
        if not folder.is_dir() or not folder.name.startswith("MW_"):
            continue
        qa_file = folder / "QA_REPORT.json"
        stl_dir = folder / "05_Final_STL_Under500k"
        stls = sorted(stl_dir.glob("*.stl")) if stl_dir.exists() else []
        tmfs = sorted((folder / "06_Bambu_3MF_Profile").glob("*.3mf")) if (folder / "06_Bambu_3MF_Profile").exists() else []
        scads = sorted(folder.rglob("*.scad"))
        previews = sorted((folder / "02_Paint_And_Finish_Concepts").glob("*.png")) if (folder / "02_Paint_And_Finish_Concepts").exists() else []
        listing = folder / "MODEL_LISTING.md"

        qa_data: dict[str, Any] = {}
        if qa_file.exists():
            try:
                qa_data = json.loads(qa_file.read_text(encoding="utf-8"))
            except Exception as exc:
                qa_data = {"all_passed": False, "load_error": str(exc)}

        total_bytes = sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
        records.append(
            {
                "slug": folder.name,
                "code": "_".join(folder.name.split("_")[:2]),
                "path": str(folder),
                "qa_passed": bool(qa_data.get("all_passed", False)),
                "category": qa_data.get("category", "Unknown"),
                "chosen_riff_title": qa_data.get("chosen_riff_title", folder.name),
                "riff_improvement_summary": qa_data.get("riff_improvement_summary", ""),
                "makers_supply_bom": qa_data.get("makers_supply_bom", []),
                "stl_count": len(stls),
                "stl_files": [p.name for p in stls],
                "3mf_count": len(tmfs),
                "scad_count": len(scads),
                "preview_pngs": [str(p.relative_to(STAGING_ROOT)).replace("\\", "/") for p in previews],
                "has_listing": listing.exists(),
                "total_size_mb": round(total_bytes / (1024 * 1024), 2),
                "qa_summary": qa_data,
            }
        )
    return records


def rebuild_dashboard() -> tuple[list[dict[str, Any]], Path]:
    """Write `BLITZ_MANIFEST.json` and `BLITZ_DASHBOARD.md` inside `_local_blitz_staging/`."""
    records = scan_staged_models()
    now_iso = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    manifest = {
        "updated_at": now_iso,
        "staging_root": str(STAGING_ROOT),
        "total_models": len(records),
        "passing_models": sum(1 for r in records if r["qa_passed"]),
        "total_stls": sum(r["stl_count"] for r in records),
        "total_size_mb": round(sum(r["total_size_mb"] for r in records), 2),
        "models": records,
    }
    tmp_json = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp_json.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    os.replace(tmp_json, MANIFEST_PATH)

    lines = [
        "# Viral MakerWorld Non-Cosplay CAD Blitz Dashboard (`MW_201`+)",
        "",
        f"- **Updated**: `{now_iso}`",
        f"- **Local Staging Root**: `{STAGING_ROOT}` *(100% isolated from Google DriveFS during blitz)*",
        f"- **Models Built**: **{manifest['passing_models']} / {manifest['total_models']} QA-Verified Passing**",
        f"- **Total Verified Watertight STLs**: **{manifest['total_stls']}** (`{manifest['total_size_mb']:.2f} MB` total)",
        "",
        "## Staged Product Lineup",
        "",
        "| Code | Product Title (Improved Riff) | Category | STLs | `.3mf` | `.scad` | Size | QA Gate |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in records:
        badge = "PASS" if r["qa_passed"] else "CHECK"
        lines.append(
            f"| `{r['code']}` | **{r['chosen_riff_title']}** (`{r['slug']}`) | {r['category']} | "
            f"{r['stl_count']} | {r['3mf_count']} | {r['scad_count']} | {r['total_size_mb']:.1f} MB | **{badge}** |"
        )

    lines.extend(
        [
            "",
            "## Push to Google Drive (`!cosplaydad3d\\04_MakerWorld_Models\\`) When Ready",
            "",
            "```powershell",
            "# Preview what will sync without touching Google Drive:",
            "python generators/viral_makerworld_suite/push_blitz_to_gdrive.py push --dry-run",
            "",
            "# Push specific winners:",
            "python generators/viral_makerworld_suite/push_blitz_to_gdrive.py push --models MW_201,MW_203,MW_205",
            "",
            "# Push all QA-passing models with a 2.5s DriveFS breathing pause between folders:",
            "python generators/viral_makerworld_suite/push_blitz_to_gdrive.py push --all --throttle-sec 2.5",
            "```",
            "",
        ]
    )
    tmp_md = DASHBOARD_PATH.with_suffix(".md.tmp")
    tmp_md.write_text("\n".join(lines), encoding="utf-8")
    os.replace(tmp_md, DASHBOARD_PATH)
    return records, DASHBOARD_PATH


def push_to_gdrive(
    selected_codes: set[str] | None,
    push_all: bool,
    dry_run: bool,
    throttle_sec: float,
) -> int:
    records, _ = rebuild_dashboard()
    drive_root = find_drive_root()
    target_base = drive_root / "04_MakerWorld_Models"
    if not target_base.exists():
        raise FileNotFoundError(f"Google Drive 04_MakerWorld_Models not found at {target_base}")

    candidates = []
    for r in records:
        if not r["qa_passed"]:
            print(f"[SKIP] {r['slug']} (QA_REPORT not passing)")
            continue
        if not push_all and (not selected_codes or r["code"].upper() not in selected_codes):
            continue
        if HARD_LOCKED_RE.match(r["slug"]):
            raise RuntimeError(f"SAFETY ABORT: Refusing to touch locked/cosplay prefix {r['slug']}")
        candidates.append(r)

    if not candidates:
        print("No matching QA-passing staged models selected to push.")
        return 0

    print(f"{'[DRY-RUN] ' if dry_run else ''}Preparing to sync {len(candidates)} model(s) -> {target_base}")
    for idx, r in enumerate(candidates, start=1):
        src = Path(r["path"])
        dst = target_base / r["slug"]
        if dst.exists() and HARD_LOCKED_RE.match(dst.name):
            raise RuntimeError(f"SAFETY ABORT: Destination {dst} matches hard-lock pattern!")
        print(f"  [{idx}/{len(candidates)}] {r['slug']} ({r['total_size_mb']:.2f} MB, {r['stl_count']} STLs) -> {dst}")
        if not dry_run:
            for item in src.rglob("*"):
                if item.is_file():
                    rel = item.relative_to(src)
                    out_f = dst / rel
                    out_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(item, out_f)
            if idx < len(candidates) and throttle_sec > 0:
                time.sleep(throttle_sec)

    print("Sync complete!" if not dry_run else "Dry-run complete (0 files written to Google Drive).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Viral MakerWorld Local Staging & Google Drive Sync")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status", help="Rebuild local BLITZ_DASHBOARD.md and print QA summary")

    p_push = sub.add_parser("push", help="Throttled sync of QA-passing models to Google Drive")
    p_push.add_argument("--models", type=str, default="", help="Comma-separated codes, e.g. MW_201,MW_204")
    p_push.add_argument("--all", action="store_true", help="Push all QA-passing staged models")
    p_push.add_argument("--dry-run", action="store_true", help="Preview sync without writing to Google Drive")
    p_push.add_argument("--throttle-sec", type=float, default=2.5, help="Pause between folders for DriveFS")

    args = ap.parse_args()
    if args.cmd == "status":
        records, dash = rebuild_dashboard()
        print(f"Dashboard updated: {dash}")
        print(f"Staged models: {len(records)} ({sum(1 for r in records if r['qa_passed'])} passing)")
        for r in records:
            st = "PASS" if r["qa_passed"] else "FAIL"
            print(f"  [{st}] {r['slug']}: {r['stl_count']} STLs, {r['3mf_count']} 3MF, {r['total_size_mb']:.2f} MB")
        return 0
    elif args.cmd == "push":
        codes = {c.strip().upper() for c in args.models.split(",") if c.strip()} if args.models else None
        return push_to_gdrive(codes, push_all=args.all, dry_run=args.dry_run, throttle_sec=args.throttle_sec)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
