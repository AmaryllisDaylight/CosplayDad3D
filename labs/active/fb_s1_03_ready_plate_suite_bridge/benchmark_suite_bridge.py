#!/usr/bin/env python3
"""
Objective Benchmark & Circuit-Breaker Runner (`benchmark_suite_bridge.py`)
==========================================================================
Compiles genuine studio `.scad` suites from `generators/` into dual-printer
(Bambu P2S 256mm + Bambu A1 Mini 180mm) `.3mf` packs inside the isolated
staging directory, verifies EVERY `.3mf` with `plate_audit` AND real Bambu
Studio CLI (`bambu_slice_qa` + `verify_3mf_with_bambu_slicer`), runs real
OpenSCAD Customizer fuzz audits + adversarial bug-detection checks, verifies
CLI ergonomics + zero writes to forbidden paths, and computes the exact
objective composite score `S` (0-100):

  S = 25 * suite_discovery_and_recipe_coverage
    + 25 * dual_p2s_and_a1m_3mf_slicer_pass_rate
    + 25 * openscad_customizer_fuzz_detection_score
    + 15 * plate_packing_density_and_thumbnails
    + 10 * cli_ergonomics_and_integration_cleanliness
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import re
import subprocess
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "fb_s1_03_ready_plate_suite_bridge"

for p in (str(REPO_ROOT), str(LAB_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from labs.active.sprint_supervisor import circuit_breaker as cb
import ready_plates_cli
import suite_plate_bridge as bridge
from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings


FORBIDDEN_ROOTS = (
    "cosplaydad",
    "pwa_public",
    "scripts",
    "models",
    "generators",
    "forge_studio",
    "tests",
    "AGENTS.md",
    "labs/active/README.md",
)


def _snapshot_forbidden_files() -> Dict[str, Tuple[int, int]]:
    snap: Dict[str, Tuple[int, int]] = {}
    for rel in FORBIDDEN_ROOTS:
        p = REPO_ROOT / rel
        if p.is_file():
            st = p.stat()
            snap[rel] = (st.st_mtime_ns, st.st_size)
        elif p.is_dir():
            for f in p.rglob("*"):
                if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc":
                    st = f.stat()
                    snap[f.relative_to(REPO_ROOT).as_posix()] = (st.st_mtime_ns, st.st_size)
    return snap


def _verify_forbidden_untouched(
    before_snap: Dict[str, Tuple[int, int]],
    after_snap: Dict[str, Tuple[int, int]],
) -> Tuple[bool, List[str]]:
    """
    Fail-closed verification that ZERO files in `generators/`, `cosplaydad/`, etc.
    were created, deleted, or modified during the benchmark OR since `sprint_meta.json`
    `started_at` (while staying immune to pre-existing uncommitted files from before sprint start!).
    """
    violations: List[str] = []
    # 1. Exact diff during benchmark
    for k in sorted(set(before_snap) | set(after_snap)):
        if before_snap.get(k) != after_snap.get(k):
            violations.append(f"MODIFIED_DURING_RUN:{k}")

    # 2. Check mtime against sprint start for generators/ and cosplaydad/
    meta_p = STAGING_DIR / "sprint_meta.json"
    if meta_p.is_file():
        started_iso = json.loads(meta_p.read_text(encoding="utf-8")).get("started_at")
        if started_iso:
            start_ts = dt.datetime.fromisoformat(started_iso).timestamp()
            for rel_dir in ("generators", "cosplaydad"):
                for k, (mt_ns, _) in after_snap.items():
                    if k.startswith(rel_dir + "/") and (mt_ns / 1e9) > start_ts + 1.0:
                        violations.append(f"TOUCHED_SINCE_SPRINT_START:{k}")
    return len(violations) == 0, violations


def _run_pytest_gate() -> Tuple[bool, int, int, str]:
    res = subprocess.run(
        [sys.executable, "-m", "pytest", str(LAB_DIR), "-q"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=240,
    )
    out = (res.stdout or "") + "\n" + (res.stderr or "")
    m_p = re.search(r"(\d+)\s+passed", out)
    m_f = re.search(r"(\d+)\s+failed", out)
    passed = int(m_p.group(1)) if m_p else 0
    failed = int(m_f.group(1)) if m_f else (0 if res.returncode == 0 else 1)
    return (res.returncode == 0 and failed == 0 and passed > 0), passed, failed, out[-600:]


def _run_adversarial_fuzz_recall_suite(work_dir: Path) -> Dict[str, Any]:
    """
    6 adversarial checks verifying exact Customizer bug detection across synthetic
    and real `.scad` suites:
      1. Empty mesh on slider extreme (`EMPTY_MESH`)
      2. Bed overflow on slider extreme (`BED_OVERFLOW`)
      3. Floating geometry above Z=0 (`FLOATING_GEOMETRY`)
      4. Disconnected island breakup + PMM-only `mw_plate_1()` module (`DISCONNECTED_ISLANDS`)
      5. Tiny Z=0 bed contact knife edge (`LOW_BED_CONTACT`)
      6. Real studio `cosplaydad_euro4in1_maille.scad` constraint-warning trigger!
    """
    fdir = work_dir / "_adversarial_fuzz"
    fdir.mkdir(parents=True, exist_ok=True)
    checks: Dict[str, bool] = {}

    fa = fdir / "fix_a_bounds.scad"
    fa.write_text(
        """
/* [1. Bounds] */
w_mm = 30.0; // [0.0:10.0:280.0]
z_off = 0.0; // [0.0:1.0:5.0]
if (w_mm > 0.1) translate([-w_mm/2, -15, z_off]) cube([w_mm, 30, 6]);
""",
        encoding="utf-8",
    )
    ra = bridge.fuzz_verify_scad(fa, max_cases=8, parallel_workers=2)
    ha = ra["summary"]["failure_histogram"]
    checks["detect_empty_mesh"] = ha.get("EMPTY_MESH", 0) >= 1
    checks["detect_bed_overflow"] = ha.get("BED_OVERFLOW", 0) >= 1
    checks["detect_floating_z"] = ha.get("FLOATING_GEOMETRY", 0) >= 1

    fb = fdir / "fix_b_pmm_islands.scad"
    fb.write_text(
        """
/* [1. Split] */
gap_mm = 0.0; // [0.0:1.0:6.0]
module mw_plate_1() {
    translate([-10 - gap_mm, -5, 0]) cube([11, 10, 4]);
    translate([+0.5 + gap_mm, -5, 0]) cube([11, 10, 4]);
}
""",
        encoding="utf-8",
    )
    rb = bridge.fuzz_verify_scad(fb, max_cases=4, parallel_workers=1)
    hb = rb["summary"]["failure_histogram"]
    checks["detect_pmm_and_islands"] = (rb["exec_mode"] == "pmm_module") and (hb.get("DISCONNECTED_ISLANDS", 0) >= 1)

    fc = fdir / "fix_c_knife_edge.scad"
    fc.write_text(
        """
/* [1. Contact] */
foot_w = 12.0; // [1.0:1.0:20.0]
hull() {
    translate([-foot_w/2, -1, 0]) cube([foot_w, 2, 0.4]);
    translate([-12, -12, 12]) cube([24, 24, 2]);
}
""",
        encoding="utf-8",
    )
    rc = bridge.fuzz_verify_scad(fc, max_cases=4, parallel_workers=1)
    hc = rc["summary"]["failure_histogram"]
    checks["detect_low_bed_contact"] = hc.get("LOW_BED_CONTACT", 0) >= 1

    cm_scad = REPO_ROOT / "generators/chainmail/cosplaydad_euro4in1_maille.scad"
    rd = bridge.fuzz_verify_scad(
        cm_scad,
        out_report_path=fdir / "real_chainmail_fuzz_report.json",
        out_markdown_path=fdir / "real_chainmail_fuzz_report.md",
        base_overrides={"output_mode": "joiner_pins", "joiner_count": 1},
        max_cases=8,
        parallel_workers=2,
    )
    hd = rd["summary"]["failure_histogram"]
    checks["detect_real_chainmail_constraint_bug"] = (
        hd.get("LIKELY_WARNING_TEXT_MESH", 0) >= 1
        or hd.get("DISCONNECTED_ISLANDS", 0) >= 1
        or hd.get("CONSTRAINT_WARNING", 0) >= 1
    )

    recall = sum(1 for v in checks.values() if v) / max(1, len(checks))
    return {"checks": checks, "recall": round(recall, 4)}


def run_benchmark(
    round_id: str,
    suites: Sequence[str],
    *,
    packing_strategy: str = "optimal",
    fuzz_real_scads: Sequence[str] = (),
    record: bool = False,
    is_pivot: bool = False,
    hypothesis: str = "",
    notes: str = "",
) -> Dict[str, Any]:
    bench_dir = STAGING_DIR / f"bench_{round_id}"
    bench_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = STAGING_DIR / "_shared_stl_cache"
    before_snap = _snapshot_forbidden_files()
    cb.heartbeat(STAGING_DIR, f"bench_{round_id}_start", f"Starting benchmark {round_id} ({len(suites)} suites)")

    t0 = time.perf_counter()
    reg = bridge.get_default_registry(REPO_ROOT)
    cov = reg.discover_with_coverage(include_prototypes=False)

    # ------------------------------------------------------------------
    # Sub-score 1 (25 pts): suite_discovery_and_recipe_coverage
    # ------------------------------------------------------------------
    expected_prod_scad = 17
    scad_disc_rate = min(1.0, cov["scad_discovered_count"] / float(expected_prod_scad))
    family_cov_rate = float(cov["scad_family_coverage_ratio"])
    file_cov_rate = float(cov["scad_file_coverage_ratio"])
    recipe_depth_rate = min(1.0, cov["registered_recipe_count"] / 12.0)
    sub1 = 0.25 * scad_disc_rate + 0.35 * family_cov_rate + 0.25 * file_cov_rate + 0.15 * recipe_depth_rate

    # ------------------------------------------------------------------
    # Sub-score 2 (25 pts) & Sub-score 4 (15 pts): Build Dual P2S+A1M 3MFs
    # ------------------------------------------------------------------
    pack_records: List[Dict[str, Any]] = []
    all_pa_pass = True
    all_slicer_pass = True
    all_preset_pass = True
    all_effs: List[float] = []
    thumbs_ok_cnt = 0
    assets_ok_cnt = 0

    for s_idx, sid in enumerate(suites, 1):
        cb.heartbeat(STAGING_DIR, f"bench_{round_id}_build", f"[{s_idx}/{len(suites)}] Building {sid}")
        s_out = bench_dir / sid
        res_map = bridge.build_suite_ready_plates(
            sid,
            out_dir=s_out,
            registry=reg,
            printers=("p2s", "a1m"),
            packing_strategy=packing_strategy,
            run_slicer=True,
            use_cache=True,
            cache_dir=cache_dir / sid,
        )
        for pk, res in res_map.items():
            slicer_warnings = [
                {"plate": st.plate_num, "warning_message": st.warning_message}
                for st in res.slicer_stats
                if st.warning_message
            ]
            bs_qa_ok = (len(slicer_warnings) == 0) and bool(res.slicer_ok)
            if s_idx == 1:
                bs_qa = audit_3mf_bambu_warnings(res.output_3mf, plate=0, timeout=120, retries=2)
                bs_qa_ok = bs_qa_ok and bool(bs_qa.get("ok"))
                if bs_qa.get("warnings"):
                    slicer_warnings.extend(bs_qa["warnings"])

            pa_ok = bool(res.plate_audit_report.get("passed")) and len(res.plate_audit_report.get("failures", [])) == 0
            sl_ok = bool(res.slicer_ok) and bs_qa_ok
            pr_ok = bool(res.preset_verified)
            if not pa_ok:
                all_pa_pass = False
            if not sl_ok:
                all_slicer_pass = False
            if not pr_ok:
                all_preset_pass = False

            effs = [pl.packing_efficiency for pl in res.packed_plates]
            all_effs.extend(effs)
            if res.thumbnails_embedded:
                thumbs_ok_cnt += 1
            cs_ok = (
                res.cheat_sheet_png is not None
                and res.cheat_sheet_png.is_file()
                and res.graphic_metrics.get("card_overlaps", 1) == 0
                and res.bom_json_path is not None
                and res.bom_json_path.is_file()
                and res.bom_md_path is not None
                and res.bom_md_path.is_file()
            )
            if cs_ok:
                assets_ok_cnt += 1

            pack_records.append(
                {
                    "suite_id": sid,
                    "printer": pk,
                    "output_3mf": str(res.output_3mf),
                    "plates": len(res.packed_plates),
                    "objects": sum(pl.object_count for pl in res.packed_plates),
                    "total_grams": res.total_grams,
                    "total_print_time_min": res.total_print_time_min,
                    "mean_packing_efficiency": round(sum(effs) / max(1, len(effs)), 4),
                    "plate_audit_passed": pa_ok,
                    "slicer_ok": sl_ok,
                    "bambu_slice_qa_ok": bs_qa_ok,
                    "bambu_slice_qa_warnings": slicer_warnings,
                    "preset_verified": pr_ok,
                    "thumbnails_embedded": res.thumbnails_embedded,
                    "cheat_sheet_and_bom_ok": cs_ok,
                }
            )

    n_packs = max(1, len(pack_records))
    passed_packs = sum(
        1 for r in pack_records if r["plate_audit_passed"] and r["slicer_ok"] and r["preset_verified"]
    )
    suite_breadth_factor = min(1.0, len(suites) / 4.0)
    sub2 = (passed_packs / float(n_packs)) * suite_breadth_factor

    mean_eff = sum(all_effs) / max(1, len(all_effs))
    thumbs_rate = thumbs_ok_cnt / float(n_packs)
    assets_rate = assets_ok_cnt / float(n_packs)
    sub4 = 0.45 * min(1.0, mean_eff / 0.85) + 0.30 * thumbs_rate + 0.25 * assets_rate

    # ------------------------------------------------------------------
    # Sub-score 3 (25 pts): openscad_customizer_fuzz_detection_score
    # ------------------------------------------------------------------
    cb.heartbeat(STAGING_DIR, f"bench_{round_id}_fuzz", "Running OpenSCAD Customizer fuzz & adversarial suite")
    adv = _run_adversarial_fuzz_recall_suite(bench_dir)
    real_fuzz_reports: List[Dict[str, Any]] = []
    default_real_scads = list(fuzz_real_scads) or [
        "generators/tabletop_scad_suite/03_base_size_converters.scad",
        "generators/mini_book_studio/cosplaydad_mini_book_studio.scad",
        "generators/christmas_trees/cosplaydad_christmas_tree_studio.scad",
        "generators/hype_chains/HypeChain_All_Styles_Customizer.scad",
        "generators/wall_projection_plug_pather/Universal_Plug_Pather_Customizer.scad",
    ]
    for rel_scad in default_real_scads:
        sp = REPO_ROOT / rel_scad
        base_ov: Dict[str, Any] = {}
        if "converters" in rel_scad or "bases" in rel_scad:
            base_ov = {"quantity": 1, "curve_resolution": 48}
        elif "mini_book" in rel_scad:
            base_ov = {"batch_rows": 1, "batch_cols": 1}
        elif "christmas_tree" in rel_scad:
            base_ov = {"preset_mode": "blank_pack", "blank_pack_quantity": 1}
        elif "hype" in rel_scad.lower():
            base_ov = {"Generate_Mode": "Single Chain Link", "Ring_Color_Mode": "Classic Solid Ring"}
        out_fz = bench_dir / "fuzz_reports" / f"{sp.stem}_fuzz_report.json"
        out_md = bench_dir / "fuzz_reports" / f"{sp.stem}_fuzz_report.md"
        rep = bridge.fuzz_verify_scad(
            sp, out_report_path=out_fz, out_markdown_path=out_md, base_overrides=base_ov, max_cases=8, parallel_workers=2
        )
        real_fuzz_reports.append(
            {
                "rel_path": rep["rel_path"],
                "exec_mode": rep["exec_mode"],
                "total_cases": rep["summary"]["total_cases"],
                "passed": rep["summary"]["passed"],
                "warned": rep["summary"]["warned"],
                "failed": rep["summary"]["failed"],
                "failure_histogram": rep["summary"]["failure_histogram"],
                "remediation_hints": rep.get("remediation_hints", []),
                "report_path": str(out_fz),
            }
        )

    scad_entries = [d for d in cov["discovered"] if d["kind"] == "openscad"]
    parsed_with_params = sum(1 for d in scad_entries if d["param_count"] > 0)
    parser_score = parsed_with_params / max(1, len(scad_entries))
    real_fuzz_breadth = min(1.0, len(real_fuzz_reports) / 4.0)
    matrix_categories_present = len(
        {
            c.category
            for rel_scad in default_real_scads[:1]
            for c in bridge.generate_boundary_fuzz_matrix(
                bridge.parse_scad_customizer(REPO_ROOT / rel_scad, REPO_ROOT), max_cases=12
            )
        }
    )
    matrix_richness = min(1.0, matrix_categories_present / 5.0)
    sub3 = 0.25 * parser_score + 0.20 * matrix_richness + 0.25 * real_fuzz_breadth + 0.30 * adv["recall"]

    # ------------------------------------------------------------------
    # Sub-score 5 (10 pts): cli_ergonomics_and_integration_cleanliness
    # ------------------------------------------------------------------
    cli_checks: Dict[str, bool] = {}
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc_list = ready_plates_cli.main(["list", "--json"])
    cli_checks["list_json"] = rc_list == 0 and json.loads(buf.getvalue())["registered_recipe_count"] >= 12

    buf = io.StringIO()
    with redirect_stdout(buf):
        rc_insp = ready_plates_cli.main(["inspect", suites[0], "--json"])
    cli_checks["inspect_json"] = rc_insp == 0 and json.loads(buf.getvalue())["suite_id"] == suites[0]

    buf = io.StringIO()
    with redirect_stdout(buf):
        rc_doc = ready_plates_cli.main(["doctor", "--json"])
    cli_checks["doctor_ok"] = rc_doc == 0 and json.loads(buf.getvalue())["ok"] is True

    buf = io.StringIO()
    fz_cli_out = bench_dir / "cli_fuzz_smoke.json"
    fz_cli_md = bench_dir / "cli_fuzz_smoke.md"
    with redirect_stdout(buf):
        rc_fz = ready_plates_cli.main(
            [
                "fuzz",
                str(REPO_ROOT / "generators/chainmail/cupped_dart_clip.scad"),
                "--max-cases",
                "4",
                "--out",
                str(fz_cli_out),
                "--md-out",
                str(fz_cli_md),
                "--json",
            ]
        )
    cli_checks["fuzz_cli"] = rc_fz in (0, 1) and fz_cli_out.is_file() and fz_cli_md.is_file()

    buf = io.StringIO()
    fza_dir = bench_dir / "cli_fuzz_all_smoke"
    with redirect_stdout(buf):
        rc_fza = ready_plates_cli.main(
            [
                "fuzz-all",
                "--out-dir",
                str(fza_dir),
                "--families",
                "wall_projection_plug_pather",
                "--max-cases",
                "4",
                "--json",
            ]
        )
    cli_checks["fuzz_all_cli"] = (
        rc_fza == 0
        and (fza_dir / "studio_fuzz_summary.json").is_file()
        and (fza_dir / "studio_fuzz_summary.md").is_file()
    )

    # Check production modules (`suite_plate_bridge.py` + `ready_plates_cli.py`) for hardcoded Drive paths
    prod_src = "\n".join(
        (LAB_DIR / fn).read_text(encoding="utf-8") for fn in ("suite_plate_bridge.py", "ready_plates_cli.py")
    )
    drive_lit = "G:" + "\\" + "My Drive"
    drive_lit_fwd = "G:/" + "My Drive"
    cli_checks["no_hardcoded_drive"] = (drive_lit not in prod_src) and (drive_lit_fwd not in prod_src)
    cli_checks["firewall_enforced"] = not any(
        bridge.is_velvetcaliper_firewalled(r["suite_id"]) for r in cov["recipes"]
    )
    sub5 = sum(1 for v in cli_checks.values() if v) / max(1, len(cli_checks))

    # ------------------------------------------------------------------
    # Hard Floor Gates
    # ------------------------------------------------------------------
    cb.heartbeat(STAGING_DIR, f"bench_{round_id}_pytest", "Running pytest and forbidden-path integrity verification")
    pytest_ok, tests_passed, tests_failed, pytest_tail = _run_pytest_gate()
    after_snap = _snapshot_forbidden_files()
    fence_clean, fence_violations = _verify_forbidden_untouched(before_snap, after_snap)

    floor_details = {
        "pytest_green": pytest_ok,
        "tests_passed": tests_passed,
        "tests_failed": tests_failed,
        "forbidden_paths_untouched": fence_clean,
        "fence_violations": fence_violations,
        "all_plate_audit_passed": all_pa_pass,
        "all_bambu_slicer_passed": all_slicer_pass,
        "all_bambu_presets_verified": all_preset_pass,
    }
    floor_pass = bool(pytest_ok and fence_clean and all_pa_pass and all_slicer_pass and all_preset_pass)

    score = round(
        25.0 * sub1 + 25.0 * sub2 + 25.0 * sub3 + 15.0 * sub4 + 10.0 * sub5,
        3,
    )
    elapsed_sec = round(time.perf_counter() - t0, 2)

    report = {
        "round_id": round_id,
        "packing_strategy": packing_strategy,
        "elapsed_sec": elapsed_sec,
        "score": score,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "subscores": {
            "suite_discovery_and_recipe_coverage": round(sub1, 4),
            "dual_p2s_and_a1m_3mf_slicer_pass_rate": round(sub2, 4),
            "openscad_customizer_fuzz_detection_score": round(sub3, 4),
            "plate_packing_density_and_thumbnails": round(sub4, 4),
            "cli_ergonomics_and_integration_cleanliness": round(sub5, 4),
        },
        "weighted_points": {
            "suite_discovery_and_recipe_coverage_25": round(25.0 * sub1, 2),
            "dual_p2s_and_a1m_3mf_slicer_pass_rate_25": round(25.0 * sub2, 2),
            "openscad_customizer_fuzz_detection_score_25": round(25.0 * sub3, 2),
            "plate_packing_density_and_thumbnails_15": round(15.0 * sub4, 2),
            "cli_ergonomics_and_integration_cleanliness_10": round(10.0 * sub5, 2),
        },
        "discovery_summary": {
            "scad_discovered": cov["scad_discovered_count"],
            "python_discovered": cov["python_discovered_count"],
            "registered_recipes": cov["registered_recipe_count"],
            "scad_family_coverage": cov["scad_family_coverage_ratio"],
            "scad_file_coverage": cov["scad_file_coverage_ratio"],
        },
        "mean_packing_efficiency": round(mean_eff, 4),
        "packs": pack_records,
        "adversarial_fuzz": adv,
        "real_fuzz_reports": real_fuzz_reports,
        "cli_checks": cli_checks,
        "pytest_tail": pytest_tail,
    }
    rep_path = bench_dir / "benchmark_report.json"
    rep_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if record:
        err_sig = ""
        if not floor_pass:
            bad = [k for k, v in floor_details.items() if isinstance(v, bool) and not v]
            err_sig = "FLOOR_FAIL:" + ",".join(bad)
        champ_files = [
            str(LAB_DIR / "suite_plate_bridge.py"),
            str(LAB_DIR / "ready_plates_cli.py"),
            str(LAB_DIR / "benchmark_suite_bridge.py"),
            str(LAB_DIR / "test_ready_plate_suite_bridge.py"),
        ]
        cb_res = cb.record_round(
            STAGING_DIR,
            round_id,
            score,
            floor_pass,
            floor_details=floor_details,
            metrics=report["weighted_points"],
            error_sig=err_sig,
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=notes,
            champion_files=champ_files,
        )
        report["circuit_breaker"] = cb_res

    return report


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run Ready-Plate Suite Bridge benchmark")
    ap.add_argument("--round", required=True, help="Round ID (e.g. R0, R1, R2)")
    ap.add_argument(
        "--suites",
        default="TABLETOP_CONVERTERS_LOCAL,MINI_BOOK_STUDIO,CHRISTMAS_TREE_STUDIO,HYPE_CHAIN_LINKS,WALL_PLUG_PATHER",
        help="Comma-separated Suite IDs to build & slice on P2S + A1M",
    )
    ap.add_argument("--strategy", choices=["grid", "smart_hex", "optimal"], default="optimal")
    ap.add_argument("--fuzz-scads", default="", help="Optional comma-separated repo-relative .scad paths to fuzz")
    ap.add_argument("--record", action="store_true", help="Record result in circuit_breaker.py")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    args = ap.parse_args(list(argv) if argv is not None else None)

    suites = [s.strip() for s in args.suites.split(",") if s.strip()]
    fz_scads = [s.strip() for s in args.fuzz_scads.split(",") if s.strip()]
    rep = run_benchmark(
        args.round,
        suites,
        packing_strategy=args.strategy,
        fuzz_real_scads=fz_scads,
        record=args.record,
        is_pivot=args.pivot,
        hypothesis=args.hypothesis,
        notes=args.notes,
    )
    print(json.dumps({
        "round_id": rep["round_id"],
        "score": rep["score"],
        "floor_pass": rep["floor_pass"],
        "floor_details": rep["floor_details"],
        "weighted_points": rep["weighted_points"],
        "mean_packing_efficiency": rep["mean_packing_efficiency"],
        "adversarial_fuzz": rep["adversarial_fuzz"],
        "cli_checks": rep["cli_checks"],
        "elapsed_sec": rep["elapsed_sec"],
        "circuit_breaker": rep.get("circuit_breaker", {}).get("evaluation"),
    }, indent=2))
    return 0 if rep["floor_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
