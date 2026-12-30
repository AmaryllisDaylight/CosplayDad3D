#!/usr/bin/env python3
"""
Unified `@CosplayDad3D` CLI (`cd3d`)
====================================
Single discoverable command entrypoint replacing 25+ memorized script paths.

Examples:
    cd3d status                         # Instant studio dashboard (models, funnel, labs, inbox)
    cd3d sync [--with-pwa]              # Rebuild Single Source of Truth catalog & all derived views
    cd3d qa path/to/file.3mf            # Auto-runs 3D build-plate audit (.3mf) or preprint QA gate
    cd3d qa --slicer path/to/file.3mf   # Runs real Bambu Studio CLI zero-floating-region slicer QA (.3mf/.stl)
    cd3d qa --long-prop path/to/kit.3mf # Runs long-prop structural, wall-loop & rod-bore audit
    cd3d audit MW_46AL                  # Mandatory Pre-Handoff Reality Audit Gate (MakerWorld/IG/Cults3D)
    cd3d audit --v2 MW_46AL             # Cooper-Proof Reality Audit v2 (object overrides, brim math, optical CV)
    cd3d audit --sweep                  # Read-only 25-package live catalog regression sweep
    cd3d printcraft model.stl           # Dual-printer (P2S + A1 Mini) slicer-in-the-loop auto-split compiler
    cd3d exploded kit.3mf --out-dir ... # Auto-exploded 4:3/9:16 diagrams, X-Ray cutaways & fast-hook MP4 Reel
    cd3d wearable-cover ...             # Wearable Cover v2 (ghost mannequin worn-context + real print hero)
    cd3d mechatronics ...               # CyberBrick & EmberCore hardware envelopes, conduit router & wiring docgen
    cd3d ergo ...                       # Wearable Ergonomics v2 (FOV/glasses mask refit, articulated lames, 9m fit-ring)
    cd3d render model.stl --preset clay # Unified headless Blender studio render
    cd3d pack-3mf kit.json --audit      # Unified native Bambu multi-plate .3mf packager
    cd3d pack-ferrari <src> -o <dir>    # Unified Ferrari Release Packager (PrintCraft + Exploded + Covers + Audit v2)
    cd3d ready-plates [list|build|fuzz] # Dual-printer Ready-Plate Suite Bridge & OpenSCAD Customizer fuzzer
    cd3d autolab [blueprint|verify-ferrari|...]  # AutoLab Concept-to-STL, Ferrari Verifiers, CV Diffs & Judging
    cd3d next-print [--window ...]      # Zero-Idle Printer Picker & AMS 4-slot swap minimizer
    cd3d queue [start|done|snooze|...]  # Persistent local print queue state & empirical print-back calibration
    cd3d terrain-vault [--queue KIT]    # Refresh & inspect Grim Dark Terrain Vault ledger
    cd3d terrain-promote <KIT_ID>       # Promote Grim Dark vault kit -> MW_500–599 + cd3d sync
    cd3d sculpt-3d front.jpg --out a.stl # Local RTX 3090 Multi-View 3D Concept Sculptor
    cd3d sculpt-industrial in.stl --out out.stl # 2-Stream OpenVDB Concrete/Fortified-Ferrocrete/Steel Sculptor
    cd3d macro-audit in.stl [--preset auto|wall|ruin_l] # 6-Section Flat-Shaded Macro Audit & Dual Overhang Heatmap
    cd3d vault [search|fetch|list|...]  # CC0 Organic Donor Vault & Anti-Clone Chimera Forge
    cd3d inbox [convert-inbox|...]      # Run CMS inbox processor
    cd3d support [check|view|reply]     # Builder Support Forum CLI
    cd3d analytics [report|rollup]      # First-party cosplaydad3d.web.app traffic & clicks CLI (--seo supported)
    cd3d seo [score|build-pwa|...]      # MakerWorld SEO scorer, PWA SSR/sitemap/JSON-LD, rescue & Pinterest kit
    cd3d presupport <mini.stl> -o dir   # GrimDad procedural FDM presupport generator (0.2mm / 0.4mm)
    cd3d mini-cal [--out-dir dir]       # GrimDad 3-plate 0.2mm/0.4mm miniature calibration plate forge
    cd3d grimdad-mark [survival|stamp]  # GrimDad full gothic wordmark 45deg V-groove cutter & stamper
    cd3d grimdad-ip [scan-text|scan-pkg]# GrimDad 375+-token IP Firewall & Tier T/D QA gate
    cd3d cover-autolab --model-id ...   # AutoLab domain='media' 3-variant Cover & Reel-Hook tournament
    cd3d gate <shoot_dir>               # EmberStage 5-angle real-time optical capture gate (pure Pillow/NumPy)
    cd3d policy-check [--audit-drift]   # Machine-readable Studio Policy loader & AST repo drift auditor
    cd3d crosspost [--audit-catalog|...] # Printables & Thangs cross-post packager (Exclusive=OFF, Drive read-only)
    cd3d backlog-repair [scan|repair-3mf|remediate|check-oom]  # Zero-OOM .3mf repair & pre-publish remediation stager
    cd3d command-center                 # Launch local Desktop Command Center (:5055)
    cd3d labs [--audit] [--json]        # Show active R&D labs, archive summary & graduation hygiene audit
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
    for stage in ("published", "verifying", "restricted", "ready_to_upload", "five_yard_line", "needs_emberstage", "cad_wip"):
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
    res = sync_all(
        with_pwa=args.with_pwa,
        resolve_conflicts=args.resolve_url_conflict or None,
    )
    print(json.dumps(res, indent=2))
    return 0


def _cmd_sync_vc(args: argparse.Namespace) -> int:
    from cosplaydad.catalog.vc_publish_log import sync_velvetcaliper

    res = sync_velvetcaliper(
        resolve_conflicts=args.resolve_url_conflict or None,
    )
    print(json.dumps(res, indent=2))
    return 0


def _audit_labs_hygiene(ws: Path) -> dict:
    """Non-destructive graduation hygiene audit for `labs/active/` and `cosplaydad/cad/parts/`."""
    import re

    active_dir = ws / "labs" / "active"
    readme_txt = (active_dir / "README.md").read_text(encoding="utf-8", errors="ignore") if (active_dir / "README.md").is_file() else ""

    # Collect existing promoted model/generator filenames for sibling graduation detection
    promoted_files: list[str] = []
    for base_name in ("models", "generators"):
        bdir = ws / base_name
        if bdir.is_dir():
            for p in bdir.rglob("*.py"):
                if "__pycache__" not in p.parts:
                    promoted_files.append(str(p.relative_to(ws)).replace("\\", "/"))

    generic_nouns = frozenset({
        "build", "makerworld", "ready", "suite", "active", "dice", "tower",
        "vortex", "hourglass", "lamp", "ring", "fidget", "slider", "frame",
        "frames", "mini", "tactical", "card", "gift", "shelf", "bonsai",
    })

    def _find_graduated_siblings(item_name: str) -> list[str]:
        low = item_name.lower()
        mw_ids = re.findall(r"mw[_]?(\d{2,4})", low)
        tokens = [t for t in re.split(r"[^a-z0-9]+", low) if len(t) >= 4 and t not in generic_nouns]
        hits = []
        for pf in promoted_files:
            pf_low = pf.lower()
            if any(re.search(rf"mw[_]?{mid}(?!\d)", pf_low) for mid in mw_ids):
                hits.append(pf)
            elif len(tokens) >= 2 and sum(1 for t in tokens if t in pf_low) >= 2:
                hits.append(pf)
        return sorted(set(hits))

    active_entries = []
    if active_dir.is_dir():
        for p in sorted(active_dir.iterdir()):
            if p.name == "README.md":
                continue
            is_dir = p.is_dir()
            n_files = sum(1 for f in p.rglob("*") if f.is_file() and "__pycache__" not in f.parts) if is_dir else 1
            in_readme = p.name in readme_txt
            siblings = _find_graduated_siblings(p.name)
            flags = []
            if not is_dir and p.suffix == ".py":
                flags.append("LOOSE_SCRIPT")
            if not in_readme:
                flags.append("UNLISTED_IN_README")
            if siblings:
                flags.append("LIKELY_GRADUATED_READY_TO_ARCHIVE")
            active_entries.append({
                "name": p.name,
                "kind": "dir" if is_dir else "file",
                "files": n_files,
                "in_readme": in_readme,
                "graduated_siblings": siblings,
                "flags": flags,
            })

    # Check whether every module in `cosplaydad/cad/parts/` is referenced by at least 1 test
    tests_dir = ws / "tests"
    test_corpus = ""
    if tests_dir.is_dir():
        test_corpus = "\n".join(
            f.read_text(encoding="utf-8", errors="ignore")
            for f in tests_dir.glob("*.py")
        )
    parts_dir = ws / "cosplaydad" / "cad" / "parts"
    untested_parts = []
    if parts_dir.is_dir():
        for py in sorted(parts_dir.glob("*.py")):
            if py.name == "__init__.py":
                continue
            stem = py.stem
            # Check module name or any top-level exported symbol from that module
            if stem not in test_corpus:
                untested_parts.append(stem)

    return {
        "active_count": len(active_entries),
        "candidates_to_archive": [e["name"] for e in active_entries if "LIKELY_GRADUATED_READY_TO_ARCHIVE" in e["flags"]],
        "loose_scripts": [e["name"] for e in active_entries if "LOOSE_SCRIPT" in e["flags"]],
        "unlisted_in_readme": [e["name"] for e in active_entries if "UNLISTED_IN_README" in e["flags"]],
        "parts_missing_direct_module_test_ref": untested_parts,
        "active_entries": active_entries,
    }


def _cmd_labs(args: argparse.Namespace) -> int:
    ws = find_workspace_root()
    active_dir = ws / "labs" / "active"
    archive_dir = ws / "labs" / "archive"

    if getattr(args, "audit", False):
        report = _audit_labs_hygiene(ws)
        if getattr(args, "json", False):
            print(json.dumps(report, indent=2))
            return 0
        print("=== LABS GRADUATION HYGIENE AUDIT ===")
        print(f"  Active items          : {report['active_count']}")
        print(f"  Likely graduated      : {len(report['candidates_to_archive'])}")
        print(f"  Loose root .py files  : {len(report['loose_scripts'])}")
        print(f"  Unlisted in README.md : {len(report['unlisted_in_readme'])}")
        if report["candidates_to_archive"]:
            print("\n  Candidates Ready to Archive (graduated sibling already exists in models/ or generators/):")
            for entry in report["active_entries"]:
                if "LIKELY_GRADUATED_READY_TO_ARCHIVE" in entry["flags"]:
                    print(f"    * {entry['name']:<34} ({entry['files']:>2} files) -> {entry['graduated_siblings'][0]}")
        if report["loose_scripts"]:
            print("\n  Loose Scripts in labs/active/ (move to publishing/ or labs/archive/):")
            for name in report["loose_scripts"]:
                print(f"    * {name}")
        if report["parts_missing_direct_module_test_ref"]:
            print("\n  SDK Modules Without Direct Module-Name Test Reference:")
            print("    " + ", ".join(report["parts_missing_direct_module_test_ref"]))
        return 0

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
        print("Usage: cd3d qa [--long-prop | --slicer] <file.3mf | model_or_stl> [args...]")
        return 2
    if "--long-prop" in extra:
        clean_args = [a for a in extra if a != "--long-prop"]
        return _delegate_module("cosplaydad.cad.long_prop_audit", clean_args)
    if extra[0] == "--slicer":
        return _delegate_module("cosplaydad.cad.bambu_slice_qa", list(extra[1:]) or ["--help"])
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
        ap.add_argument(
            "--resolve-url-conflict",
            action="append",
            default=[],
            metavar="FOLDER_KEY",
            help="Explicitly accept the Muse publish-log URL for a folder_key whose existing registry URL differs.",
        )
        return _cmd_sync(ap.parse_args(rest))
    if cmd == "sync-vc":
        ap = argparse.ArgumentParser(prog="cd3d sync-vc")
        ap.add_argument(
            "--resolve-url-conflict",
            action="append",
            default=[],
            metavar="FOLDER_KEY",
            help="Explicitly accept the Cults3D publish-log URL for a folder_key whose existing registry URL differs.",
        )
        return _cmd_sync_vc(ap.parse_args(rest))
    if cmd == "labs":
        ap = argparse.ArgumentParser(prog="cd3d labs")
        ap.add_argument("--audit", action="store_true", help="Run non-destructive graduation & SDK hygiene audit")
        ap.add_argument("--json", action="store_true", help="Emit audit output as JSON")
        return _cmd_labs(ap.parse_args(rest))
    if cmd == "qa":
        return _cmd_qa(rest)
    if cmd == "audit":
        if rest and rest[0] == "--sweep":
            return _delegate_module("cosplaydad.publishing.catalog_sweep", rest[1:])
        if rest and rest[0] == "--v2":
            return _delegate_module("cosplaydad.publishing.audit_rules_v2", rest[1:] or ["--help"])
        return _delegate_module("cosplaydad.publishing.reality_audit", rest or ["--help"])
    if cmd == "printcraft":
        return _delegate_module("cosplaydad.cad.printcraft_optimizer", rest or ["--help"])
    if cmd == "exploded":
        return _delegate_module("cosplaydad.media.exploded_reel_studio", rest or ["--help"])
    if cmd == "wearable-cover":
        return _delegate_module("cosplaydad.media.wearable_cover_v2", rest or ["--help"])
    if cmd == "mechatronics":
        return _delegate_module("cosplaydad.cad.mechatronics.router", rest or ["--help"])
    if cmd == "ergo":
        return _delegate_module("cosplaydad.cad.ergonomics.engine", rest or ["--help"])
    if cmd == "render":
        return _delegate_module("cosplaydad.cad.render", rest)
    if cmd == "pack-3mf":
        return _delegate_module("cosplaydad.cad.pack_3mf", rest)
    if cmd in ("pack-ferrari", "ferrari-pack"):
        return _delegate_module("cosplaydad.publishing.ferrari_packager", rest or ["--help"])
    if cmd == "ready-plates":
        return _delegate_module("cosplaydad.cad.ready_plates_cli", rest or ["--help"])
    if cmd == "next-print":
        return _delegate_module("cosplaydad.ops.scheduler.next_print_cli", rest)
    if cmd == "queue":
        return _delegate_module("cosplaydad.ops.scheduler.next_print_cli", ["queue", *(rest or ["--help"])])
    if cmd == "autolab":
        return _delegate_module("cosplaydad.labs.autolab.cli", rest or ["--help"])
    if cmd == "terrain-vault":
        return _delegate_module("cosplaydad.publishing.terrain_promote", ["vault", *rest])
    if cmd == "terrain-promote":
        return _delegate_module("cosplaydad.publishing.terrain_promote", rest or ["--help"])
    if cmd == "sculpt-3d":
        return _delegate_module("cosplaydad.cad.parts.local_3d_sculpt", rest or ["--help"])
    if cmd == "sculpt-industrial":
        from cosplaydad.cad.parts.industrial_surface_craft import main as _sculpt_industrial_main

        try:
            return int(_sculpt_industrial_main(rest or ["--help"]))
        except SystemExit as exc:
            return int(exc.code) if isinstance(exc.code, int) else 0
    if cmd == "macro-audit":
        from cosplaydad.cad.macro_audit_rig import main as _macro_audit_main

        try:
            return int(_macro_audit_main(rest or ["--help"]))
        except SystemExit as exc:
            return int(exc.code) if isinstance(exc.code, int) else 0
    if cmd == "vault":
        return _delegate_module("cosplaydad.cad.organic_vault.cli", rest or ["--help"])
    if cmd == "inbox":
        return _delegate_module("cosplaydad.ops.cms_manager", rest or ["convert-inbox"])
    if cmd == "support":
        return _delegate_module("cosplaydad.ops.support_forum", rest or ["check"])
    if cmd == "analytics":
        return _delegate_module("cosplaydad.ops.site_analytics", rest or ["report"])
    if cmd == "seo":
        from cosplaydad.seo import cli_main as _seo_cli_main

        return int(_seo_cli_main(rest))
    if cmd == "presupport":
        return _delegate_module("cosplaydad.cad.fdm_presupport", rest or ["--help"])
    if cmd == "mini-cal":
        return _delegate_module("cosplaydad.cad.mini_calibration", rest)
    if cmd == "grimdad-mark":
        return _delegate_module("cosplaydad.cad.grimdad_maker_mark", rest or ["--help"])
    if cmd == "grimdad-ip":
        return _delegate_module("cosplaydad.publishing.grimdad_ip_firewall", rest or ["--help"])
    if cmd == "cover-autolab":
        return _delegate_module("cosplaydad.media.cover_autolab", rest or ["--help"])
    if cmd == "gate":
        return _delegate_module("cosplaydad.media.emberstage_capture_gate", rest or ["--help"])
    if cmd == "policy-check":
        from cosplaydad.policy.studio_policy import main as _policy_main

        try:
            return int(_policy_main(rest or ["--audit-drift"]))
        except SystemExit as exc:
            return int(exc.code) if isinstance(exc.code, int) else 0
    if cmd == "crosspost":
        return _delegate_module("cosplaydad.publishing.crosspost_packager", rest or ["--help"])
    if cmd == "backlog-repair":
        return _delegate_module("cosplaydad.publishing.backlog_repair", rest or ["--help"])
    if cmd == "command-center":
        return _delegate_module("cosplaydad.ops.command_center", rest)

    print(f"Unknown command: {cmd!r}\nRun `cd3d --help` for available commands.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
