#!/usr/bin/env python3
"""
Unified `@CosplayDad3D` CLI (`cd3d`)
====================================
Single discoverable command entrypoint replacing 25+ memorized script paths.

Examples:
    cd3d status                         # Instant studio dashboard (models, funnel, labs, inbox)
    cd3d sync [--with-pwa]              # Rebuild Single Source of Truth catalog & all derived views
    cd3d qa path/to/file.3mf            # Auto-runs 3D build-plate audit (.3mf) or preprint QA gate
    cd3d render model.stl --preset clay # Unified headless Blender studio render
    cd3d pack-3mf kit.json --audit      # Unified native Bambu multi-plate .3mf packager
    cd3d sculpt-3d front.jpg --out a.stl # Local RTX 3090 Multi-View 3D Concept Sculptor
    cd3d vault [search|fetch|list|...]  # CC0 Organic Donor Vault & Anti-Clone Chimera Forge
    cd3d inbox [convert-inbox|...]      # Run CMS inbox processor
    cd3d support [check|view|reply]     # Builder Support Forum CLI
    cd3d command-center                 # Launch local Desktop Command Center (:5055)
    cd3d labs                           # Show active R&D labs & archive summary
"""

from __future__ import annotations

import argparse
import json
import runpy
import sys
from pathlib import Path
from typing import Optional, Sequence

import cosplaydad  # noqa: F401 — installs legacy aliases
from cosplaydad.catalog.exporters import sync_all
from cosplaydad.catalog.store import build_master_catalog
from cosplaydad.config import find_drive_root, find_workspace_root


def _cmd_status(args: argparse.Namespace) -> int:
    droot = find_drive_root()
    ws = find_workspace_root()
    cat = build_master_catalog(droot)
    s = cat["summary"]

    inbox_dir = droot / "01_Inbox_Drop"
    inbox_items = (
        [p for p in inbox_dir.iterdir() if p.name not in ("README.txt", "_manifests", "_culled")]
        if inbox_dir.is_dir()
        else []
    )

    if args.json:
        out = dict(s)
        out["inbox_items"] = len(inbox_items)
        print(json.dumps(out, indent=2))
        return 0

    print("============================================================")
    print("  @CosplayDad3D Studio Status")
    print("============================================================")
    print(f"  Workspace : {ws}")
    print(f"  Drive Root: {droot}")
    print(f"  Models    : {s['total_models']} total ({s['stl_locked_models']} AL-locked, {s['live_links_registered']} live URLs)")
    print(f"  Inbox Drop: {len(inbox_items)} pending items")
    print("\n  Funnel Stages:")
    for stage in ("published", "ready_to_upload", "five_yard_line", "needs_emberstage", "cad_wip"):
        cnt = s["by_stage"].get(stage, 0)
        print(f"    - {stage:<18} {cnt:>4}")
    print("\n  Series Bands:")
    for band, cnt in sorted(s["by_series_band"].items()):
        print(f"    - {band:<22} {cnt:>4}")
    print("\n  Active R&D Labs (`labs/active/`):")
    if s["active_labs"]:
        for lab in s["active_labs"]:
            print(f"    * {lab}")
    else:
        print("    (none)")
    return 0


def _cmd_sync(args: argparse.Namespace) -> int:
    res = sync_all(with_pwa=args.with_pwa)
    print(json.dumps(res, indent=2))
    return 0


def _cmd_labs(_args: argparse.Namespace) -> int:
    ws = find_workspace_root()
    active_dir = ws / "labs" / "active"
    archive_dir = ws / "labs" / "archive"
    print("=== ACTIVE LABS (labs/active/) ===")
    if active_dir.is_dir():
        items = sorted(p for p in active_dir.iterdir() if p.name != "README.md")
        for p in items:
            tag = "DIR " if p.is_dir() else "FILE"
            print(f"  [{tag}] {p.name}")
    print("\n=== ARCHIVED R&D CLUSTERS (labs/archive/) ===")
    if archive_dir.is_dir():
        for p in sorted(archive_dir.iterdir()):
            if p.is_dir():
                cnt = sum(1 for f in p.rglob("*.py") if "__pycache__" not in f.parts)
                print(f"  [DIR ] {p.name:<28} ({cnt:>3} .py files)")
    return 0


def _delegate_module(mod_name: str, extra_args: Sequence[str]) -> int:
    saved = sys.argv[:]
    try:
        sys.argv = [mod_name, *extra_args]
        runpy.run_module(mod_name, run_name="__main__")
        return 0
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 0
    finally:
        sys.argv = saved


def _cmd_qa(extra: Sequence[str]) -> int:
    if not extra:
        print("Usage: cd3d qa <file.3mf | model_or_stl> [args...]")
        return 2
    first = extra[0]
    if first.lower().endswith(".3mf"):
        return _delegate_module("cosplaydad.cad.plate_audit", extra)
    return _delegate_module("cosplaydad.cad.preprint_qa", extra)


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if not raw or raw[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0

    cmd, rest = raw[0], raw[1:]

    if cmd == "status":
        ap = argparse.ArgumentParser(prog="cd3d status")
        ap.add_argument("--json", action="store_true")
        return _cmd_status(ap.parse_args(rest))
    if cmd == "sync":
        ap = argparse.ArgumentParser(prog="cd3d sync")
        ap.add_argument("--with-pwa", action="store_true", help="Also regenerate pwa_public/catalog.json")
        return _cmd_sync(ap.parse_args(rest))
    if cmd == "labs":
        return _cmd_labs(argparse.Namespace())
    if cmd == "qa":
        return _cmd_qa(rest)
    if cmd == "render":
        return _delegate_module("cosplaydad.cad.render", rest)
    if cmd == "pack-3mf":
        return _delegate_module("cosplaydad.cad.pack_3mf", rest)
    if cmd == "sculpt-3d":
        return _delegate_module("cosplaydad.cad.parts.local_3d_sculpt", rest or ["--help"])
    if cmd == "vault":
        return _delegate_module("cosplaydad.cad.organic_vault.cli", rest or ["--help"])
    if cmd == "inbox":
        return _delegate_module("cosplaydad.ops.cms_manager", rest or ["convert-inbox"])
    if cmd == "support":
        return _delegate_module("cosplaydad.ops.support_forum", rest or ["check"])
    if cmd == "command-center":
        return _delegate_module("cosplaydad.ops.command_center", rest)

    print(f"Unknown command: {cmd!r}\nRun `cd3d --help` for available commands.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
