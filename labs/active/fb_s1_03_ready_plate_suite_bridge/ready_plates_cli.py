#!/usr/bin/env python3
"""
CLI Adapter for Ready-Plate Suite Bridge (`ready_plates_cli.py`)
================================================================
Drop-in ready for Wave-B integration into `cosplaydad/cli.py` as:
    cd3d ready-plates list [--json] [--all-discovered]
    cd3d ready-plates inspect <suite_id_or_scad> [--json]
    cd3d ready-plates build <suite_id> [--printers p2s,a1m] [--out-dir DIR]
    cd3d ready-plates fuzz <scad_or_suite_id> [--out fuzz_report.json] [--md-out fuzz_report.md]
    cd3d ready-plates doctor [--json]
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

try:
    from labs.active.fb_s1_03_ready_plate_suite_bridge.suite_plate_bridge import (
        build_suite_ready_plates,
        fuzz_all_generators,
        fuzz_verify_scad,
        get_default_registry,
        parse_scad_customizer,
        run_environment_doctor,
    )
except ImportError:
    from suite_plate_bridge import (  # type: ignore[no-redef]
        build_suite_ready_plates,
        fuzz_all_generators,
        fuzz_verify_scad,
        get_default_registry,
        parse_scad_customizer,
        run_environment_doctor,
    )


def _cmd_list(args: argparse.Namespace) -> int:
    reg = get_default_registry()
    cov = reg.discover_with_coverage(include_prototypes=args.include_prototypes)
    if args.json:
        print(json.dumps(cov, indent=2))
        return 0

    print("======================================================================")
    print("  @CosplayDad3D Ready-Plate Parametric Suite Registry")
    print("======================================================================")
    print(
        f"  Discovered Generators : {cov['scad_discovered_count']} SCAD + "
        f"{cov['python_discovered_count']} Python | "
        f"Registered Recipes: {cov['registered_recipe_count']}"
    )
    print(
        f"  SCAD Coverage         : {len(cov['scad_families_covered'])}/{len(cov['scad_families'])} families "
        f"({cov['scad_family_coverage_ratio'] * 100:.1f}%) | "
        f"Files mapped: {cov['scad_file_coverage_ratio'] * 100:.1f}%"
    )
    print("\n  Registered Ready-Plate Suites (`build <SUITE_ID>`):")
    for r in cov["recipes"]:
        tags = []
        if r["allow_pip"]:
            tags.append("PIP")
        if r["pmm_module"]:
            tags.append(f"PMM:{r['pmm_module']}")
        tag_str = f" [{' '.join(tags)}]" if tags else ""
        print(f"    * {r['suite_id']:<32} | {r['brand']:<10} | {r['family']:<26}{tag_str}")
    if args.all_discovered:
        print("\n  All Discovered Generators in `generators/`:")
        for d in cov["discovered"]:
            mapped = ", ".join(d["registered_suite_ids"]) or "(unmapped)"
            print(
                f"    - [{d['kind']:<8}] {d['rel_path']:<66} | "
                f"params={d['param_count']:<3} | {mapped}"
            )
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    reg = get_default_registry()
    target = args.target
    p = Path(target)
    if p.is_file() and p.suffix.lower() == ".scad":
        sch = parse_scad_customizer(p)
        payload = sch.to_dict()
        if args.json:
            print(json.dumps(payload, indent=2))
            return 0
        print(f"SCAD File : {sch.rel_path}")
        print(f"Exec Mode : {sch.exec_mode} (PMM modules: {', '.join(sch.pmm_modules) or 'none'})")
        print(f"Tabs      : {', '.join(sch.tabs) or 'General'}")
        print(f"Params    : {len(sch.params)} ({payload['numeric_param_count']} numeric, {payload['enum_param_count']} enum)")
        for prm in sch.params[:20]:
            rng = f"[{prm.min_val}:{prm.step_val}:{prm.max_val}]" if prm.min_val is not None else ""
            print(f"  - {prm.name:<28} ({prm.param_type:<6}) default={prm.default!r} {rng}")
        return 0

    ent = reg.get(target)
    spec = ent.builder_fn()
    payload = {
        "entry": ent.to_dict(),
        "suite_id": spec.suite_id,
        "title": spec.title,
        "subtitle": spec.subtitle,
        "brand": spec.brand,
        "plate_count": len(spec.plates),
        "plates": [
            {
                "plate_id": pl.plate_id,
                "sku_label": pl.sku_label,
                "short_spec": pl.short_spec,
                "part_count": len(pl.parts),
                "is_paired_set": pl.is_paired_set,
            }
            for pl in spec.plates
        ],
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    print(f"Suite   : {spec.suite_id} — {spec.title}")
    print(f"Brand   : {spec.brand} | Family: {ent.family} | PIP: {ent.allow_pip}")
    print(f"Plates  : {len(spec.plates)}")
    for idx, pl in enumerate(spec.plates, 1):
        print(f"  P{idx:02d}: {pl.sku_label:<30} ({pl.short_spec})")
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    printers = [p.strip() for p in args.printers.split(",") if p.strip()]
    out_dir = Path(args.out_dir).resolve()
    # Keep `--json` stdout 100% pure JSON by redirecting verbose `plate_audit` banners to stderr
    ctx = contextlib.redirect_stdout(sys.stderr) if args.json else contextlib.nullcontext()
    with ctx:
        res_map = build_suite_ready_plates(
            args.suite_id,
            out_dir=out_dir,
            printers=printers,
            packing_strategy=args.strategy,
            run_slicer=(not args.no_slicer),
            use_cache=(not args.no_cache),
        )
    summary = {}
    all_ok = True
    for pk, res in res_map.items():
        pa_ok = bool(res.plate_audit_report.get("passed"))
        ok = pa_ok and res.slicer_ok and res.preset_verified
        if not ok:
            all_ok = False
        summary[pk] = {
            "output_3mf": str(res.output_3mf),
            "cheat_sheet_png": str(res.cheat_sheet_png) if res.cheat_sheet_png else None,
            "bom_json": str(res.bom_json_path) if res.bom_json_path else None,
            "plate_count": len(res.packed_plates),
            "total_objects": sum(pl.object_count for pl in res.packed_plates),
            "total_grams": res.total_grams,
            "total_print_time_min": res.total_print_time_min,
            "plate_audit_passed": pa_ok,
            "slicer_ok": res.slicer_ok,
            "preset_verified": res.preset_verified,
            "thumbnails_embedded": res.thumbnails_embedded,
            "mean_packing_efficiency": round(
                sum(pl.packing_efficiency for pl in res.packed_plates) / max(1, len(res.packed_plates)), 4
            ),
        }

    if args.json:
        print(json.dumps({"suite_id": args.suite_id, "all_ok": all_ok, "printers": summary}, indent=2))
    else:
        for pk, s in summary.items():
            tag = "PASS" if (s["plate_audit_passed"] and s["slicer_ok"] and s["preset_verified"]) else "FAIL"
            print(
                f"[{tag}] {args.suite_id} ({pk.upper()}): {s['plate_count']} plates, "
                f"{s['total_objects']} objs, {s['total_grams']:.1f}g, {s['total_print_time_min']:.1f}m -> {s['output_3mf']}"
            )
    return 0 if all_ok else 1


def _cmd_fuzz(args: argparse.Namespace) -> int:
    target = Path(args.target)
    allow_pip = bool(args.allow_pip)
    pmm_mod = args.pmm_module
    if not target.is_file():
        reg = get_default_registry()
        ent = reg.get(args.target)
        if not ent.source_paths:
            print(f"Suite {args.target!r} has no .scad source file to fuzz.", file=sys.stderr)
            return 2
        target = ent.source_paths[0]
        allow_pip = allow_pip or ent.allow_pip
        pmm_mod = pmm_mod or ent.pmm_module

    out_p = Path(args.out).resolve() if args.out else None
    md_p = Path(args.md_out).resolve() if args.md_out else None
    rep = fuzz_verify_scad(
        target,
        out_report_path=out_p,
        out_markdown_path=md_p,
        max_cases=args.max_cases,
        bed_key=args.bed,
        allow_pip=allow_pip,
        pmm_module=pmm_mod,
        parallel_workers=args.workers,
    )
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        s = rep["summary"]
        print(f"Fuzz Audit: {rep['rel_path']} ({rep['exec_mode']}, bed={rep['bed_target'].upper()})")
        print(
            f"  Cases: {s['total_cases']} | PASS={s['passed']} | WARN={s['warned']} | "
            f"FAIL={s['failed']} | Time={rep['elapsed_sec']:.2f}s"
        )
        if s["failure_histogram"]:
            print(f"  Failures: {s['failure_histogram']}")
        for c in rep["cases"]:
            if c["status"] != "PASS":
                print(f"    [{c['status']}] {c['case_id']}: {c.get('failure_codes') or c.get('warning_codes')}")
        if rep.get("remediation_hints"):
            print("  Recommended Fixes:")
            for h in rep["remediation_hints"]:
                print(f"    * {h}")
        if out_p:
            print(f"  JSON Report -> {out_p}")
        if md_p:
            print(f"  MD Report   -> {md_p}")
    return 0 if rep["summary"]["all_clean"] else 1


def _cmd_fuzz_all(args: argparse.Namespace) -> int:
    fams = [f.strip() for f in args.families.split(",") if f.strip()] if args.families else None
    summary = fuzz_all_generators(
        Path(args.out_dir).resolve(),
        max_cases_per_file=args.max_cases,
        bed_key=args.bed,
        parallel_workers=args.workers,
        only_families=fams,
    )
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"Studio Fuzz Batch: {summary['files_audited']} SCAD files | "
            f"{summary['files_clean']} clean | {summary['files_with_findings']} with findings | "
            f"{summary['total_cases_run']} cases in {summary['elapsed_sec']:.2f}s"
        )
        for r in summary["files"]:
            tag = "CLEAN" if r["all_clean"] else f"FINDINGS({r['failure_histogram']})"
            print(f"  - {r['rel_path']:<66} | {tag}")
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    diag = run_environment_doctor()
    if args.json:
        print(json.dumps(diag, indent=2))
    else:
        print(f"Ready-Plate Suite Bridge Doctor: {'OK' if diag['ok'] else 'ISSUES FOUND'}")
        print(f"  OpenSCAD       : {'OK' if diag['openscad_ok'] else 'MISSING'} ({diag['openscad_exe']})")
        print(f"  Bambu Studio   : {'OK' if diag['bambu_studio_ok'] else 'MISSING'} ({diag['bambu_studio_exe']})")
        print(
            f"  Registry       : {diag['registered_recipes']} recipes | "
            f"{diag['scad_discovered']} SCAD files | "
            f"{diag['scad_family_coverage_ratio']*100:.1f}% family / {diag['scad_file_coverage_ratio']*100:.1f}% file coverage"
        )
        print(
            f"  Guardrails     : Firewall={'CLEAN' if diag['velvetcaliper_firewall_clean'] else 'FAIL'} | "
            f"ExclusiveOff={'OK' if diag['makerworld_exclusive_all_off'] else 'FAIL'}"
        )
    return 0 if diag["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="cd3d ready-plates",
        description="Ready-Plate Parametric Suite Bridge & OpenSCAD Customizer Fuzz-Verifier",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List discovered parametric suites and registered ready-plate recipes")
    p_list.add_argument("--json", action="store_true")
    p_list.add_argument("--all-discovered", action="store_true")
    p_list.add_argument("--include-prototypes", action="store_true")

    p_insp = sub.add_parser("inspect", help="Inspect a registered suite_id or any .scad Customizer schema")
    p_insp.add_argument("target", help="Suite ID or path to .scad file")
    p_insp.add_argument("--json", action="store_true")

    p_bld = sub.add_parser("build", help="Compile dual P2S + A1 Mini ready-plate .3mf packs with QA")
    p_bld.add_argument("suite_id", help="Registered Suite ID (see `list`)")
    p_bld.add_argument("--printers", default="p2s,a1m", help="Comma-separated printers: p2s,a1m")
    p_bld.add_argument("--out-dir", required=True, help="Output directory for .3mf, PNG, and BOM files")
    p_bld.add_argument("--strategy", choices=["optimal", "smart_hex", "grid"], default="optimal")
    p_bld.add_argument("--no-slicer", action="store_true", help="Skip Bambu Studio CLI slicing (plate_audit only)")
    p_bld.add_argument("--no-cache", action="store_true")
    p_bld.add_argument("--json", action="store_true")

    p_fz = sub.add_parser("fuzz", help="Run OpenSCAD Customizer boundary fuzz verification")
    p_fz.add_argument("target", help="Path to .scad file OR registered Suite ID")
    p_fz.add_argument("--out", default="", help="Optional path to write fuzz_report.json")
    p_fz.add_argument("--md-out", default="", help="Optional path to write fuzz_report.md")
    p_fz.add_argument("--max-cases", type=int, default=12)
    p_fz.add_argument("--bed", choices=["p2s", "a1m"], default="p2s")
    p_fz.add_argument("--allow-pip", action="store_true")
    p_fz.add_argument("--pmm-module", default=None)
    p_fz.add_argument("--workers", type=int, default=4)
    p_fz.add_argument("--json", action="store_true")

    p_fza = sub.add_parser("fuzz-all", help="Batch fuzz-audit all production .scad files in generators/")
    p_fza.add_argument("--out-dir", required=True, help="Directory for per-file & unified fuzz reports")
    p_fza.add_argument("--max-cases", type=int, default=6)
    p_fza.add_argument("--bed", choices=["p2s", "a1m"], default="p2s")
    p_fza.add_argument("--families", default="", help="Optional comma-separated generator families filter")
    p_fza.add_argument("--workers", type=int, default=4)
    p_fza.add_argument("--json", action="store_true")

    p_doc = sub.add_parser("doctor", help="Verify OpenSCAD, Bambu Studio, registry coverage & guardrails")
    p_doc.add_argument("--json", action="store_true")

    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = build_parser()
    args = ap.parse_args(list(argv) if argv is not None else None)
    if args.cmd == "list":
        return _cmd_list(args)
    if args.cmd == "inspect":
        return _cmd_inspect(args)
    if args.cmd == "build":
        return _cmd_build(args)
    if args.cmd == "fuzz":
        return _cmd_fuzz(args)
    if args.cmd == "fuzz-all":
        return _cmd_fuzz_all(args)
    if args.cmd == "doctor":
        return _cmd_doctor(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
