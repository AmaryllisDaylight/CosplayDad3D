#!/usr/bin/env python3
"""
Read-Only Live Catalog Regression Sweeper (`sweep_catalog_readonly.py`)
=======================================================================
Sweeps 20+ real `@CosplayDad3D` packages on Google Drive (strictly READ-ONLY —
zero writes to Drive!) using `audit_rules_v2`, analyzes precision, recall,
false-positive rate on gold LIVE packages, and runtime efficiency, and writes
a crystal-clear triage matrix to:
    `c:\\P\\CosplayDad3D\\_local_blitz_staging\\sprint_08_audit_v2\\catalog_sweep_report.md`
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Ensure sprint dir & repo root are importable when run as a script
SPRINT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_DIR.parents[2]
for p in (str(SPRINT_DIR), str(REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from cosplaydad.config import find_drive_root
from audit_rules_v2 import (
    AuditReportV2,
    _measure_cover_optical,
    audit_cults3d_v2,
    audit_package_v2,
    load_catalog_index,
)

DEFAULT_STAGING = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\sprint_08_audit_v2")

# Gold-standard recent LIVE packages (Dec 25-27 clean packages built under v2 standards).
# Used to objectively measure False Positive Rate (0 false positives expected!).
GOLD_LIVE_CODES: Tuple[str, ...] = (
    "MW_37AL",
    "MW_43AL",
    "MW_44AL",
    "MW_49AL",
    "MW_51AL",
    "MW_265",
    "MW_304B",
    "MW_311B",
)

# LIVE historical / pre-manual-edit packages where Cooper fixed defects in MakerWorld UI
# or later retrofitted covers/titles without overwriting old Drive files (True Positive recall checks!).
HISTORICAL_LIVE_CODES: Tuple[str, ...] = (
    "MW_39AL",
    "MW_46AL",
    "MW_48AL",
    "MW_52AL",
    "MW_61",
    "MW_93",
    "MW_259",
    "MW_311A",
    "MW_502",
)

# READY_TO_PUBLISH & Pre-Publish Queue packages (actionable blockers before Cooper upload!)
READY_TO_PUBLISH_CODES: Tuple[str, ...] = (
    "MW_01",
    "MW_02",
    "MW_32",
    "MW_98",
    "MW_227",
    "MW_500",
)

# Real VelvetCaliper Cults3D READY_TO_PUBLISH packages (read-only firewall & gallery verification!)
VELVETCALIPER_CODES: Tuple[str, ...] = (
    "VC_04",
    "VC_11",
)


def _resolve_model_dir(mw_dir: Path, code: str) -> Optional[Path]:
    for d in sorted(mw_dir.iterdir()):
        if d.is_dir() and (d.name == code or d.name.startswith(code + "_")):
            return d
    return None


def _check_approved_grimdad_covers(drive_root: Path) -> List[Dict[str, Any]]:
    """Verify approved GrimDad retrofit covers pass blue-only 8.8% lockup & 120px contrast (read-only)."""
    results: List[Dict[str, Any]] = []
    gd_dirs = [
        drive_root / "00_Shared_Assets" / "Brand_GrimDad" / "04_Cover_Lockup_And_Proofs",
        drive_root / "00_Shared_Assets" / "Brand_GrimDad" / "05_Retrofit_Covers",
    ]
    for gdir in gd_dirs:
        if not gdir.is_dir():
            continue
        for jpg in sorted(gdir.glob("*.jpg")):
            m = _measure_cover_optical(jpg)
            is_app = m["size"] == (1800, 2400)
            min_blue = 8.0 if is_app else 5.0
            ok = (
                m["bl_warm_pct"] <= 0.8
                and m["bl_blue_pct"] >= min_blue
                and (0.062 <= m["bl_lockup_h_frac"] <= 0.108)
                and m["bl_lum_mean"] <= 85.0
                and m["th120_std"] >= 18.0
                and m["th120_dyn"] >= 65.0
            )
            results.append(
                {
                    "file": jpg.name,
                    "size": m["size"],
                    "bl_blue_pct": m["bl_blue_pct"],
                    "bl_warm_pct": m["bl_warm_pct"],
                    "bl_lockup_h_frac": m["bl_lockup_h_frac"],
                    "bl_lum_mean": m["bl_lum_mean"],
                    "th120_std": m["th120_std"],
                    "pass": ok,
                }
            )
    return results


def run_catalog_sweep(
    out_dir: Path = DEFAULT_STAGING,
    drive_root: Optional[Path] = None,
) -> Dict[str, Any]:
    t_start = time.perf_counter()
    dr = drive_root or find_drive_root()
    mw_dir = dr / "04_MakerWorld_Models"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Load catalog index ONCE (fast!)
    t_cat0 = time.perf_counter()
    catalog = load_catalog_index(drive_root=dr)
    cat_load_sec = time.perf_counter() - t_cat0

    all_groups: List[Tuple[str, Tuple[str, ...]]] = [
        ("GOLD_LIVE", GOLD_LIVE_CODES),
        ("HISTORICAL_LIVE", HISTORICAL_LIVE_CODES),
        ("READY_TO_PUBLISH", READY_TO_PUBLISH_CODES),
    ]

    entries: List[Dict[str, Any]] = []
    errors: List[str] = []

    for group_name, codes in all_groups:
        for code in codes:
            pkg = _resolve_model_dir(mw_dir, code)
            if pkg is None:
                errors.append(f"{code}: folder not found under {mw_dir}")
                continue
            try:
                rep: AuditReportV2 = audit_package_v2(pkg, drive_root=dr, catalog=catalog)
                entries.append(
                    {
                        "code": code,
                        "group": group_name,
                        "folder": pkg.name,
                        "verdict": rep.verdict,
                        "fail_count": len(rep.fails),
                        "warn_count": len(rep.warnings),
                        "pass_count": sum(1 for f in rep.findings if f.status == "PASS"),
                        "total_checks": len(rep.findings),
                        "elapsed_sec": round(rep.elapsed_sec, 3),
                        "fail_rules": [f.rule_id for f in rep.fails],
                        "warn_rules": [f.rule_id for f in rep.warnings],
                        "fail_details": [f"`{f.rule_id}`: {f.note}" for f in rep.fails],
                        "warn_details": [f"`{f.rule_id}`: {f.note}" for f in rep.warnings],
                        "report": rep.to_dict(),
                    }
                )
            except Exception as exc:
                errors.append(f"{code}: EXCEPTION {type(exc).__name__}: {exc}")

    # Also sweep VelvetCaliper Cults3D READY_TO_PUBLISH packages (read-only!)
    vc_root = dr.parent / "!VelvetCaliper" / "04_Cults3D_Models"
    if vc_root.is_dir():
        for vc_code in VELVETCALIPER_CODES:
            vp = _resolve_model_dir(vc_root, vc_code)
            if vp is None:
                continue
            target_vc = vp / "Cults3D_Ready" if (vp / "Cults3D_Ready").is_dir() else vp
            try:
                rep_vc = audit_cults3d_v2(target_vc)
                entries.append(
                    {
                        "code": vc_code,
                        "group": "VELVETCALIPER_READY",
                        "folder": vp.name,
                        "verdict": rep_vc.verdict,
                        "fail_count": len(rep_vc.fails),
                        "warn_count": len(rep_vc.warnings),
                        "pass_count": sum(1 for f in rep_vc.findings if f.status == "PASS"),
                        "total_checks": len(rep_vc.findings),
                        "elapsed_sec": round(rep_vc.elapsed_sec, 3),
                        "fail_rules": [f.rule_id for f in rep_vc.fails],
                        "warn_rules": [f.rule_id for f in rep_vc.warnings],
                        "fail_details": [f"`{f.rule_id}`: {f.note}" for f in rep_vc.fails],
                        "warn_details": [f"`{f.rule_id}`: {f.note}" for f in rep_vc.warnings],
                        "report": rep_vc.to_dict(),
                    }
                )
            except Exception as exc:
                errors.append(f"{vc_code}: EXCEPTION {type(exc).__name__}: {exc}")

    grimdad_proofs = _check_approved_grimdad_covers(dr)
    total_sec = time.perf_counter() - t_start

    # Compute summary statistics
    gold_entries = [e for e in entries if e["group"] == "GOLD_LIVE"]
    gold_zero_fail = sum(1 for e in gold_entries if e["fail_count"] == 0)
    gold_total_checks = sum(e["total_checks"] for e in gold_entries)
    gold_total_fails = sum(e["fail_count"] for e in gold_entries)
    gold_pkg_zfp = gold_zero_fail / max(1, len(gold_entries))
    gold_check_zfp = (gold_total_checks - gold_total_fails) / max(1, gold_total_checks)

    gd_proofs_pass = sum(1 for g in grimdad_proofs if g["pass"])
    gd_proofs_rate = gd_proofs_pass / max(1, len(grimdad_proofs))

    # Mean runtime per swept package that actually has MakerWorld_Ready/
    mwr_entries = [e for e in entries if e["total_checks"] > 1]
    mean_sec_per_pkg = sum(e["elapsed_sec"] for e in mwr_entries) / max(1, len(mwr_entries))

    summary: Dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "drive_root": str(dr),
        "packages_swept": len(entries),
        "mwr_packages_swept": len(mwr_entries),
        "exceptions": len(errors),
        "catalog_load_sec": round(cat_load_sec, 3),
        "total_sweep_sec": round(total_sec, 3),
        "mean_sec_per_pkg": round(mean_sec_per_pkg, 3),
        "gold_live_count": len(gold_entries),
        "gold_live_zero_fail_count": gold_zero_fail,
        "gold_live_pkg_zero_fp_rate": round(gold_pkg_zfp, 4),
        "gold_live_check_zero_fp_rate": round(gold_check_zfp, 4),
        "grimdad_proofs_checked": len(grimdad_proofs),
        "grimdad_proofs_passed": gd_proofs_pass,
        "grimdad_proofs_pass_rate": round(gd_proofs_rate, 4),
        "errors": errors,
        "entries": entries,
        "grimdad_proofs": grimdad_proofs,
    }

    # Write JSON + Markdown triage matrix strictly inside staging dir (NEVER Drive!)
    json_path = out_dir / "catalog_sweep_results.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md_lines = [
        "# Reality Audit v2 — Read-Only Live Catalog Regression Sweep",
        "",
        f"- **Generated:** `{summary['generated_at']}` (Strictly READ-ONLY — 0 writes to Google Drive)",
        f"- **Packages Swept:** `{summary['packages_swept']}` (`{summary['mwr_packages_swept']}` with `MakerWorld_Ready/`, `{summary['exceptions']}` exceptions)",
        f"- **Runtime:** `{summary['total_sweep_sec']:.2f}s` total (`{summary['mean_sec_per_pkg']:.2f}s` mean/package; catalog index load `{summary['catalog_load_sec']:.2f}s`)",
        f"- **Gold LIVE Zero-FP Rate:** `{gold_zero_fail}/{len(gold_entries)}` packages (`{gold_pkg_zfp*100:.1f}%`), per-check specificity `{gold_check_zfp*100:.1f}%` (`{gold_total_fails}` fails / `{gold_total_checks}` checks)",
        f"- **Approved GrimDad Cover Proofs:** `{gd_proofs_pass}/{len(grimdad_proofs)}` passed (`{gd_proofs_rate*100:.1f}%`)",
        "",
        "## Triage Matrix (All Swept Packages)",
        "",
        "| Group | Code | Verdict | Pass | Warn | Fail | Time (s) | Failing Rules / Actionable Triage |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]

    for e in entries:
        rules_str = "; ".join(e["fail_rules"]) if e["fail_rules"] else ("(clean)" if not e["warn_rules"] else f"WARN: {', '.join(e['warn_rules'])}")
        md_lines.append(
            f"| {e['group']} | `{e['code']}` | **{e['verdict']}** | {e['pass_count']} | {e['warn_count']} | {e['fail_count']} | {e['elapsed_sec']:.2f} | {rules_str} |"
        )

    md_lines.append("")
    md_lines.append("## Detailed Findings by Group")
    report_groups = list(all_groups) + [("VELVETCALIPER_READY", VELVETCALIPER_CODES)]
    for group_name, _ in report_groups:
        md_lines.append(f"\n### {group_name}")
        for e in [x for x in entries if x["group"] == group_name]:
            md_lines.append(f"- **`{e['code']}`** (`{e['folder']}`) -> **{e['verdict']}** ({e['fail_count']} FAIL, {e['warn_count']} WARN, {e['elapsed_sec']:.2f}s)")
            for d in e["fail_details"]:
                md_lines.append(f"  - FAIL {d}")
            for w in e["warn_details"]:
                md_lines.append(f"  - WARN {w}")

    md_lines.append("\n## Approved GrimDad Cover Proofs (Optical Calibration)")
    md_lines.append("| File | Size | Blue % | Warm % | Lockup H % | Band Lum | 120px Std | Pass |")
    md_lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for g in grimdad_proofs:
        md_lines.append(
            f"| `{g['file']}` | {g['size'][0]}x{g['size'][1]} | {g['bl_blue_pct']:.2f}% | {g['bl_warm_pct']:.2f}% | "
            f"{g['bl_lockup_h_frac']*100:.2f}% | {g['bl_lum_mean']:.1f} | {g['th120_std']:.1f} | **{'PASS' if g['pass'] else 'FAIL'}** |"
        )

    md_path = out_dir / "catalog_sweep_report.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Read-Only Live Catalog Regression Sweeper")
    ap.add_argument("--out-dir", default=str(DEFAULT_STAGING))
    args = ap.parse_args()
    res = run_catalog_sweep(out_dir=Path(args.out_dir))
    print(
        json.dumps(
            {k: v for k, v in res.items() if k not in ("entries", "grimdad_proofs")},
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
