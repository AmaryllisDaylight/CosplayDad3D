#!/usr/bin/env python3
"""
Unified Backlog `.3mf` Zero-OOM Preset Repair & Pre-Publish Remediation (`cosplaydad.publishing.backlog_repair`)
=================================================================================================================
Promoted from ForgeBlitz Stage 2 Pack E2 (`fb_s2_e2_backlog_3mf_repair_and_remed`, S=100.0).
Provides a single discoverable production API & CLI (`cd3d backlog-repair`) for:
  - `scan`       : Read-only Drive scan for rejected-preset & un-audited backlog `.3mf`s
  - `repair-3mf` : Zero-OOM Standard-Preset P2S + A1 Mini `.3mf` re-packer & audit factory
  - `remediate`  : Non-destructive pre-publish staged Zero-FAIL remediation bundles + dashboard
  - `check-oom`  : Fail-closed Bambu Studio Zero-OOM `project_settings.config` array-length guard

SAFETY: Google Drive (`!cosplaydad3d`) is 100% READ-ONLY during scan/repair/remediate;
all outputs stage locally with dry-run-by-default apply scripts.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional, Sequence

from cosplaydad.publishing.batch_3mf_repair import (
    DEFAULT_STAGING_ROOT,
    PRIORITY_REJECTED_CODES,
    PRIORITY_UNAUDITED_IN_PROD_CODES,
    repair_model_3mf,
    run_batch_3mf_repair,
    scan_backlog_3mfs,
    write_safe_apply_script,
)
from cosplaydad.publishing.remediation_stager import (
    PREPUBLISH_TARGET_CODES,
    run_prepublish_remediation,
    stage_remediation_for_model,
    write_remediation_dashboard,
    write_safe_remediation_apply_script,
)
from cosplaydad.publishing.zero_oom_config import (
    PRINTER_SPECS,
    audit_project_settings_dict,
    audit_zero_oom_config,
    build_zero_oom_project_settings,
    load_native_template,
)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="cd3d backlog-repair",
        description="Zero-OOM Standard-Preset .3mf Repair & Pre-Publish Remediation Engine (Drive read-only)",
    )
    sub = ap.add_subparsers(dest="subcmd", required=True)

    p_scan = sub.add_parser("scan", help="Scan Drive read-only for rejected-preset & backlog .3mf archives")
    p_scan.add_argument("--drive-root", type=Path, default=None)

    p_rep = sub.add_parser("repair-3mf", help="Stage Zero-OOM Standard-Preset P2S + A1 Mini repaired .3mf packs")
    p_rep.add_argument("--staging-dir", type=Path, default=DEFAULT_STAGING_ROOT)
    p_rep.add_argument("--models", nargs="*", help="Specific MW codes to repair")
    p_rep.add_argument("--include-unaudited", nargs="*", default=[])
    p_rep.add_argument("--max-models", type=int, default=None)
    p_rep.add_argument("--no-render", action="store_true")
    p_rep.add_argument("--no-slicer", action="store_true")
    p_rep.add_argument("--no-a1m", action="store_true")

    p_rem = sub.add_parser("remediate", help="Stage non-destructive Zero-FAIL pre-publish remediation bundles")
    p_rem.add_argument("--staging-dir", type=Path, default=DEFAULT_STAGING_ROOT)
    p_rem.add_argument("--models", nargs="*", default=list(PREPUBLISH_TARGET_CODES))
    p_rem.add_argument("--verify-slicer", action="store_true")

    p_oom = sub.add_parser("check-oom", help="Run fail-closed Zero-OOM Bambu config guard on a .3mf file")
    p_oom.add_argument("tmf_path", type=Path)

    args = ap.parse_args(list(argv) if argv is not None else None)
    if args.subcmd == "scan":
        scan = scan_backlog_3mfs(drive_root=args.drive_root)
        print(json.dumps({k: v for k, v in scan.items() if k != "unaudited_in_production"}, indent=2))
        return 0
    if args.subcmd == "repair-3mf":
        res = run_batch_3mf_repair(
            staging_root=args.staging_dir,
            target_codes=args.models,
            include_unaudited=args.include_unaudited,
            max_models=args.max_models,
            render_3d=not args.no_render,
            verify_slicer=not args.no_slicer,
            generate_a1m=not args.no_a1m,
        )
        print(json.dumps(res["metrics"], indent=2))
        return 0
    if args.subcmd == "remediate":
        res = run_prepublish_remediation(
            staging_root=args.staging_dir,
            codes=args.models,
            verify_slicer=bool(args.verify_slicer),
        )
        print(json.dumps(res["metrics"], indent=2))
        return 0
    rep = audit_zero_oom_config(args.tmf_path)
    print(json.dumps(rep, indent=2))
    return 0 if rep.get("passed") else 1


__all__ = [
    "DEFAULT_STAGING_ROOT",
    "PREPUBLISH_TARGET_CODES",
    "PRINTER_SPECS",
    "PRIORITY_REJECTED_CODES",
    "PRIORITY_UNAUDITED_IN_PROD_CODES",
    "audit_project_settings_dict",
    "audit_zero_oom_config",
    "build_zero_oom_project_settings",
    "load_native_template",
    "main",
    "repair_model_3mf",
    "run_batch_3mf_repair",
    "run_prepublish_remediation",
    "scan_backlog_3mfs",
    "stage_remediation_for_model",
    "write_remediation_dashboard",
    "write_safe_apply_script",
    "write_safe_remediation_apply_script",
]


if __name__ == "__main__":
    raise SystemExit(main())
