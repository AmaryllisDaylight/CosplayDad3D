#!/usr/bin/env python3
"""
Objective Benchmark Harness for ForgeBlitz Stage-2 Pack D (`benchmark_d3.py`)
=============================================================================
Computes the exact mission composite score `S` (0-100) + fail-closed hard floor
gates from REAL OpenSCAD fuzz compilations, REAL `kinematic_stress` + beam ODE
verification, REAL dual P2S + A1 Mini `.3mf` plate audits & Bambu Studio CLI
slices, and REAL `MODEL_LISTING.md` / BOM / Customizer UX checks:

    S = 30 * (openscad_fuzz_matrix_watertight_rate)
      + 25 * (spring_prong_strain_and_pull_strength_score)
      + 25 * (dual_p2s_a1m_ready_plates_slicer_score)
      + 20 * (seo_bom_and_customizer_ux_score)
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.ready_plate_factory import _format_scad_define, find_openscad_exe_robust
from cosplaydad.cad.stl_io import audit_dfam_part
from cosplaydad.cad.suite_plate_bridge import (
    fuzz_verify_scad,
    is_velvetcaliper_firewalled,
    parse_scad_customizer,
)
from cosplaydad.ops.forgeblitz_breaker import heartbeat, record_round
from cosplaydad.publishing.reality_audit import (
    BRAND_WASTE_TAGS,
    VERIFIED_MW_CATEGORIES,
    _extract_category_from_text,
    _extract_tags_from_text,
    _has_bom_content,
    parse_3mf_truth,
)

SPRINT_DIR = Path(__file__).resolve().parent
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_d3_community_strap_buckles")
SCAD_PATH = SPRINT_DIR / "cosplay_armor_buckles_customizer.scad"

if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))

from build_buckles_ready_plates import (  # noqa: E402
    BOOST_TITLE,
    LISTING_CATEGORY,
    LISTING_TAGS,
    LISTING_TITLE,
    build_dual_ready_plates,
)
from physics_verifier import run_real_stl_kinematic_audit  # noqa: E402


# ---------------------------------------------------------------------------
# 1. Exhaustive OpenSCAD Boundary Fuzz Matrix (0/0/0/1 Raw Watertight Audit)
# ---------------------------------------------------------------------------

def build_full_boundary_fuzz_cases(expanded: bool = False) -> List[Tuple[str, Dict[str, Any]]]:
    """Boundary combinations covering all 5 styles, all 3 trims, and all min/default/max sliders."""
    cases: List[Tuple[str, Dict[str, Any]]] = [
        # All 5 styles at default 25.4 mm
        ("qr_f_default", {"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "25.4"}),
        ("qr_m_default", {"buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "25.4"}),
        ("sl_f_default", {"buckle_style": "slide_lock", "export_part": "female", "webbing_width_preset": "25.4"}),
        ("sl_m_default", {"buckle_style": "slide_lock", "export_part": "male", "webbing_width_preset": "25.4"}),
        ("tg_default",   {"buckle_style": "triglide", "webbing_width_preset": "25.4"}),
        ("al_default",   {"buckle_style": "anchor_loop", "webbing_width_preset": "25.4"}),
        ("ws_default",   {"buckle_style": "wig_safe_clasp", "webbing_width_preset": "25.4"}),

        # Min width (12 mm) + min/max thickness + min/max clearance across all 5 styles
        ("qr_f_min12_t15_cl18", {"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "custom", "custom_webbing_width": 12.0, "webbing_thickness": 1.5, "fit_clearance": 0.18}),
        ("qr_m_min12_t40_cl35", {"buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "custom", "custom_webbing_width": 12.0, "webbing_thickness": 4.0, "fit_clearance": 0.35}),
        ("sl_f_min12_t15_cl35", {"buckle_style": "slide_lock", "export_part": "female", "webbing_width_preset": "custom", "custom_webbing_width": 12.0, "webbing_thickness": 1.5, "fit_clearance": 0.35}),
        ("sl_m_min12_t40_cl18", {"buckle_style": "slide_lock", "export_part": "male", "webbing_width_preset": "custom", "custom_webbing_width": 12.0, "webbing_thickness": 4.0, "fit_clearance": 0.18}),
        ("tg_min12_t40",        {"buckle_style": "triglide", "webbing_width_preset": "custom", "custom_webbing_width": 12.0, "webbing_thickness": 4.0}),
        ("al_min12_r45",        {"buckle_style": "anchor_loop", "webbing_width_preset": "custom", "custom_webbing_width": 12.0, "webbing_thickness": 1.5, "armor_curve_radius": 45.0}),
        ("ws_min12_t15",        {"buckle_style": "wig_safe_clasp", "webbing_width_preset": "custom", "custom_webbing_width": 12.0, "webbing_thickness": 1.5}),

        # Max width (60 mm) + max thickness (4.0 mm) + clearance extremes across all 5 styles
        ("qr_f_max60_t40_cl18", {"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "custom", "custom_webbing_width": 60.0, "webbing_thickness": 4.0, "fit_clearance": 0.18}),
        ("qr_m_max60_t40_cl35", {"buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "custom", "custom_webbing_width": 60.0, "webbing_thickness": 4.0, "fit_clearance": 0.35}),
        ("sl_f_max60_t40_cl18", {"buckle_style": "slide_lock", "export_part": "female", "webbing_width_preset": "custom", "custom_webbing_width": 60.0, "webbing_thickness": 4.0, "fit_clearance": 0.18}),
        ("sl_m_max60_t15_cl35", {"buckle_style": "slide_lock", "export_part": "male", "webbing_width_preset": "custom", "custom_webbing_width": 60.0, "webbing_thickness": 1.5, "fit_clearance": 0.35}),
        ("tg_max60_t40",        {"buckle_style": "triglide", "webbing_width_preset": "custom", "custom_webbing_width": 60.0, "webbing_thickness": 4.0}),
        ("al_max60_r140",       {"buckle_style": "anchor_loop", "webbing_width_preset": "custom", "custom_webbing_width": 60.0, "webbing_thickness": 4.0, "armor_curve_radius": 140.0}),
        ("ws_max60_t40",        {"buckle_style": "wig_safe_clasp", "webbing_width_preset": "custom", "custom_webbing_width": 60.0, "webbing_thickness": 4.0}),

        # All 3 aesthetic trims across standard presets (19, 38, 50.8 mm)
        ("qr_f_38_gothic", {"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "38", "aesthetic_trim": "gothic_chamfer"}),
        ("qr_f_51_elven",  {"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "50.8", "aesthetic_trim": "elven_ribbed"}),
        ("sl_f_38_gothic", {"buckle_style": "slide_lock", "export_part": "female", "webbing_width_preset": "38", "aesthetic_trim": "gothic_chamfer"}),
        ("sl_m_19_elven",  {"buckle_style": "slide_lock", "export_part": "male", "webbing_width_preset": "19", "aesthetic_trim": "elven_ribbed"}),
        ("tg_38_gothic",   {"buckle_style": "triglide", "webbing_width_preset": "38", "aesthetic_trim": "gothic_chamfer"}),
        ("tg_51_elven",    {"buckle_style": "triglide", "webbing_width_preset": "50.8", "aesthetic_trim": "elven_ribbed"}),
        ("al_38_gothic",   {"buckle_style": "anchor_loop", "webbing_width_preset": "38", "aesthetic_trim": "gothic_chamfer", "armor_curve_radius": 90.0}),
        ("al_19_elven",    {"buckle_style": "anchor_loop", "webbing_width_preset": "19", "aesthetic_trim": "elven_ribbed", "armor_curve_radius": 55.0}),
        ("ws_19_gothic",   {"buckle_style": "wig_safe_clasp", "webbing_width_preset": "19", "aesthetic_trim": "gothic_chamfer"}),
        ("ws_38_elven",    {"buckle_style": "wig_safe_clasp", "webbing_width_preset": "38", "aesthetic_trim": "elven_ribbed"}),
    ]
    if expanded:
        cases.extend([
            ("qr_m_19_gothic_cl18", {"buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "19", "aesthetic_trim": "gothic_chamfer", "fit_clearance": 0.18}),
            ("qr_f_19_elven_cl35",  {"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "19", "aesthetic_trim": "elven_ribbed", "fit_clearance": 0.35}),
            ("qr_m_38_elven",       {"buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "38", "aesthetic_trim": "elven_ribbed"}),
            ("qr_m_51_gothic",      {"buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "50.8", "aesthetic_trim": "gothic_chamfer"}),
            ("sl_f_51_elven",       {"buckle_style": "slide_lock", "export_part": "female", "webbing_width_preset": "50.8", "aesthetic_trim": "elven_ribbed"}),
            ("sl_m_51_gothic",      {"buckle_style": "slide_lock", "export_part": "male", "webbing_width_preset": "50.8", "aesthetic_trim": "gothic_chamfer"}),
            ("al_51_r45_gothic",    {"buckle_style": "anchor_loop", "webbing_width_preset": "50.8", "armor_curve_radius": 45.0, "aesthetic_trim": "gothic_chamfer"}),
            ("ws_51_t40_elven",     {"buckle_style": "wig_safe_clasp", "webbing_width_preset": "50.8", "webbing_thickness": 4.0, "aesthetic_trim": "elven_ribbed"}),
            ("qr_f_res24_min",      {"buckle_style": "quick_release", "export_part": "female", "curve_resolution": 24}),
            ("qr_f_res80_max",      {"buckle_style": "quick_release", "export_part": "female", "curve_resolution": 80}),
        ])
    return cases


def run_openscad_fuzz_benchmark(expanded: bool = False) -> Dict[str, Any]:
    exe = find_openscad_exe_robust()
    cases = build_full_boundary_fuzz_cases(expanded=expanded)
    t0 = time.perf_counter()

    def _run_one(case_id: str, defs: Dict[str, Any], td: Path) -> Dict[str, Any]:
        out = td / f"{case_id}.stl"
        cmd = [str(exe), "--backend=manifold", "--export-format=binstl", "-o", str(out)]
        for k, v in defs.items():
            cmd += ["-D", _format_scad_define(k, v)]
        cmd.append(str(SCAD_PATH))
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0 or not out.is_file() or out.stat().st_size <= 84:
            return {"case_id": case_id, "passed": False, "error": f"compile_rc={proc.returncode}"}
        topo = audit_stl_watertight(out)
        dfam = audit_dfam_part(out, name=case_id, bed_mm=(180.0, 180.0, 180.0), bed_margin_mm=4.0)
        strict_ok = (
            topo["open_edges"] == 0
            and topo["nonmanifold_edges"] == 0
            and topo["degenerate_tris"] == 0
            and topo["flipped_edges"] == 0
            and dfam["islands"] == 1
            and float(dfam["min_z_mm"]) <= 0.15
            and float(dfam["z0_area_mm2"]) >= 25.0
            and bool(dfam["fits_bambu_bed"])
        )
        return {
            "case_id": case_id,
            "passed": strict_ok,
            "dims_mm": dfam["dims_mm"],
            "topo": f"{topo['open_edges']}/{topo['nonmanifold_edges']}/{topo['degenerate_tris']}/{dfam['islands']}",
            "z0_area_mm2": dfam["z0_area_mm2"],
            "overhang_gt52_pct": dfam["overhang_gt52_pct"],
            "fits_a1m": dfam["fits_bambu_bed"],
        }

    rows: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="d3_fuzz_") as td:
        td_p = Path(td)
        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = [pool.submit(_run_one, cid, defs, td_p) for cid, defs in cases]
            for fut in as_completed(futs):
                rows.append(fut.result())
    rows.sort(key=lambda r: r["case_id"])

    # Also run official `suite_plate_bridge.fuzz_verify_scad` directly on our Customizer!
    bridge_rep = fuzz_verify_scad(
        SCAD_PATH,
        out_report_path=STAGING_DIR / "bridge_fuzz_report.json",
        out_markdown_path=STAGING_DIR / "bridge_fuzz_report.md",
        max_cases=10,
        bed_key="a1m",
        parallel_workers=4,
    )

    n_total = len(rows) + bridge_rep["summary"]["total_cases"]
    n_pass = sum(1 for r in rows if r["passed"]) + bridge_rep["summary"]["passed"]
    rate = round(n_pass / max(1, n_total), 4)
    return {
        "watertight_rate": rate,
        "floor_pass": bool(n_pass == n_total and bridge_rep["summary"]["all_clean"]),
        "custom_matrix_passed": sum(1 for r in rows if r["passed"]),
        "custom_matrix_total": len(rows),
        "bridge_fuzz_passed": bridge_rep["summary"]["passed"],
        "bridge_fuzz_total": bridge_rep["summary"]["total_cases"],
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "failed_cases": [r for r in rows if not r["passed"]],
        "cases": rows,
    }


# ---------------------------------------------------------------------------
# 2. Dual P2S + A1 Mini Ready-Plates & Foundry Mark Scorer
# ---------------------------------------------------------------------------

def score_dual_ready_plates(build_out: Dict[str, Any]) -> Dict[str, Any]:
    res_p2s = build_out["results"]["p2s"]
    res_a1m = build_out["results"]["a1m"]
    mark_audit = build_out["mark_audit"]

    pa_ok_plates = 0
    slicer_ok_plates = 0
    total_plates = 0
    min_clear_all = 999.0
    thumbs_all_ok = res_p2s.thumbnails_embedded and res_a1m.thumbnails_embedded
    presets_all_ok = res_p2s.preset_verified and res_a1m.preset_verified
    cheat_ok = True

    for res in (res_p2s, res_a1m):
        pa = res.plate_audit_report
        total_plates += len(res.packed_plates)
        if pa.get("passed"):
            pa_ok_plates += len(res.packed_plates)
        else:
            pa_ok_plates += sum(1 for p in pa.get("plates", []) if not p.get("failures"))
        slicer_ok_plates += sum(1 for s in res.slicer_stats if s.passed and not s.warning_message)
        for pl in res.packed_plates:
            min_clear_all = min(min_clear_all, float(pl.min_clearance_mm))
        gm = res.graphic_metrics
        if not (gm.get("width") == 2400 and gm.get("height") == 1800 and gm.get("card_overlaps", 1) == 0):
            cheat_ok = False

    # Foundry Maker's Mark check: 1.5" & 2" backs MUST have full COSPLAY/DAD 3D shield (>=17 holes);
    # ALL smaller parts MUST be unmarked (0 added holes, never CD3D)!
    marked_expected = {"QR_38mm_Female", "SL_38mm_Female", "QR_51mm_Female"}
    marks_valid = True
    mark_details: Dict[str, Any] = {}
    for pid, minfo in mark_audit.items():
        if pid in marked_expected:
            ok_m = (
                minfo["has_maker_mark"]
                and float(minfo["shield_width_mm"]) >= 20.0
                and int(minfo["added_shield_holes"]) >= 17
            )
        else:
            ok_m = (not minfo["has_maker_mark"]) and int(minfo["added_shield_holes"]) == 0
        if not ok_m:
            marks_valid = False
        mark_details[pid] = {"ok": ok_m, "shield_w": minfo["shield_width_mm"], "added_holes": minfo["added_shield_holes"]}

    # Packing density quality (real buffered bed coverage across all 10 plates)
    mean_cov = sum(pl.buffered_coverage_pct for res in (res_p2s, res_a1m) for pl in res.packed_plates) / max(1, total_plates)
    cov_score = min(1.0, mean_cov / 52.0)

    s_pa = pa_ok_plates / max(1, total_plates)
    s_sl = (slicer_ok_plates / max(1, total_plates)) * (1.0 if presets_all_ok else 0.5)
    s_pack = (0.4 if min_clear_all >= 3.0 else 0.0) + (0.3 if (thumbs_all_ok and cheat_ok) else 0.0) + 0.3 * cov_score
    s_mark = 1.0 if marks_valid else 0.0

    plates_score = round(0.30 * s_pa + 0.35 * s_sl + 0.15 * s_pack + 0.20 * s_mark, 4)
    floor_ok = bool(
        pa_ok_plates == total_plates
        and slicer_ok_plates == total_plates
        and presets_all_ok
        and res_p2s.slicer_ok
        and res_a1m.slicer_ok
        and min_clear_all >= 3.0
        and marks_valid
    )
    return {
        "plates_score": plates_score,
        "floor_pass": floor_ok,
        "pa_ok_plates": pa_ok_plates,
        "slicer_ok_plates": slicer_ok_plates,
        "total_plates": total_plates,
        "presets_verified": presets_all_ok,
        "thumbnails_embedded": thumbs_all_ok,
        "cheat_sheets_clean": cheat_ok,
        "min_clearance_mm": round(min_clear_all, 3),
        "mean_buffered_coverage_pct": round(mean_cov, 2),
        "foundry_marks_valid": marks_valid,
        "mark_details": {k: v for k, v in mark_details.items() if k in marked_expected},
        "p2s_grams": res_p2s.total_grams,
        "p2s_time_min": res_p2s.total_print_time_min,
        "a1m_grams": res_a1m.total_grams,
        "a1m_time_min": res_a1m.total_print_time_min,
    }


# ---------------------------------------------------------------------------
# 3. SEO, BOM Reconciliation & Customizer UX Scorer
# ---------------------------------------------------------------------------

def score_seo_bom_and_customizer(build_out: Dict[str, Any]) -> Dict[str, Any]:
    # A. Customizer schema UX
    sch = parse_scad_customizer(SCAD_PATH)
    pmap = sch.param_map()
    has_tabs = len(sch.tabs) >= 3
    has_width = (
        "webbing_width_preset" in pmap
        and {"19", "25.4", "38", "50.8", "custom"}.issubset(set(map(str, pmap["webbing_width_preset"].options)))
        and "custom_webbing_width" in pmap
        and pmap["custom_webbing_width"].min_val == 12.0
        and pmap["custom_webbing_width"].max_val == 60.0
    )
    has_thick = (
        "webbing_thickness" in pmap
        and pmap["webbing_thickness"].min_val == 1.5
        and pmap["webbing_thickness"].max_val == 4.0
    )
    has_styles = (
        "buckle_style" in pmap
        and {"quick_release", "slide_lock", "triglide", "anchor_loop", "wig_safe_clasp"} == set(pmap["buckle_style"].options)
    )
    has_trims = (
        "aesthetic_trim" in pmap
        and {"clean_tactical", "gothic_chamfer", "elven_ribbed"} == set(pmap["aesthetic_trim"].options)
    )
    has_clear = (
        "fit_clearance" in pmap
        and pmap["fit_clearance"].min_val == 0.18
        and pmap["fit_clearance"].max_val == 0.35
        and abs(float(pmap["fit_clearance"].default) - 0.24) < 1e-6
    )
    ux_checks = [has_tabs, has_width, has_thick, has_styles, has_trims, has_clear]
    s_ux = sum(1 for c in ux_checks if c) / len(ux_checks)

    # B. MODEL_LISTING.md strict compliance
    ml_path = SPRINT_DIR / "MODEL_LISTING.md"
    ml_text = ml_path.read_text(encoding="utf-8") if ml_path.is_file() else ""
    cat = _extract_category_from_text(ml_text).lower()
    tags = _extract_tags_from_text(ml_text)
    tags_ok = (
        len(tags) == 10
        and len({t.lower() for t in tags}) == 10
        and not any(t.lower() in BRAND_WASTE_TAGS for t in tags)
    )
    title_ok = len(LISTING_TITLE) <= 50 and LISTING_TITLE in ml_text
    cat_ok = cat in VERIFIED_MW_CATEGORIES
    excl_ok = bool(re.search(r"MakerWorld\s+Exclusive[^:\n]*:\s*`?OFF`?", ml_text, re.I))
    boost_ok = (f"`{BOOST_TITLE}`" in ml_text) and bool(re.search(r"Boost Message", ml_text, re.I))
    no_cd3d = not bool(re.search(r"\bCD3D\b", ml_text))
    no_firewall = not is_velvetcaliper_firewalled(ml_text) and not is_velvetcaliper_firewalled(SCAD_PATH.read_text(encoding="utf-8"))
    meta_checks = [title_ok, cat_ok, tags_ok, excl_ok, boost_ok, no_cd3d, no_firewall]
    s_meta = sum(1 for c in meta_checks if c) / len(meta_checks)

    # C. BOM & .3mf Settings Reconciliation
    bom_ok, bom_msg = _has_bom_content(ml_text)
    p2s_res = build_out["results"]["p2s"]
    a1m_res = build_out["results"]["a1m"]
    p2s_truth = parse_3mf_truth(p2s_res.output_3mf)["summary"]
    a1m_truth = parse_3mf_truth(a1m_res.output_3mf)["summary"]
    grams_match = (f"{p2s_res.total_grams:.1f} g" in ml_text) and (f"{a1m_res.total_grams:.1f} g" in ml_text)
    settings_match = (
        p2s_truth["print_settings_id"] == "0.20mm Standard @BBL P2S"
        and a1m_truth["print_settings_id"] == "0.20mm Standard @BBL A1M"
        and p2s_truth["wall_loops"] == "3"
        and p2s_truth["sparse_infill_density"] == "20%"
        and p2s_truth["enable_support"] == "0"
        and "0.20 mm" in ml_text
        and "3` wall loops" in ml_text
        and "20%` gyroid" in ml_text
        and "Hardware: NONE" in ml_text
    )
    bom_files_ok = (
        p2s_res.bom_json_path is not None and p2s_res.bom_json_path.is_file()
        and a1m_res.bom_json_path is not None and a1m_res.bom_json_path.is_file()
    )
    bom_checks = [bom_ok, grams_match, settings_match, bom_files_ok]
    s_bom = sum(1 for c in bom_checks if c) / len(bom_checks)

    # D. Beginner-friendly Quick-Start Guide & Customizer Docs
    guide_checks = [
        "Quick-Start Threading & Printing Tips" in ml_text,
        "No-Sew Webbing Lock" in ml_text,
        "Customize Any Strap Size" in ml_text,
        "COSPLAY / DAD 3D" in ml_text,
    ]
    s_guide = sum(1 for c in guide_checks if c) / len(guide_checks)

    score = round(0.25 * s_ux + 0.25 * s_meta + 0.25 * s_bom + 0.25 * s_guide, 4)
    return {
        "seo_bom_ux_score": score,
        "floor_pass": bool(no_firewall and no_cd3d and excl_ok and title_ok and tags_ok and cat_ok and bom_ok and settings_match),
        "subscores": {
            "customizer_ux": round(s_ux, 4),
            "seo_metadata": round(s_meta, 4),
            "bom_reconciliation": round(s_bom, 4),
            "guide_docs": round(s_guide, 4),
        },
        "bom_check_msg": bom_msg,
        "title_len": len(LISTING_TITLE),
        "tag_count": len(tags),
        "category": cat,
        "firewall_clean": no_firewall,
    }


# ---------------------------------------------------------------------------
# Top-Level Benchmark + Circuit Breaker Runner
# ---------------------------------------------------------------------------

def run_full_benchmark(
    round_id: Optional[str] = None,
    *,
    expanded_fuzz: bool = False,
    render_3d_audit: bool = False,
    run_pytest_gate: bool = True,
    hypothesis: str = "",
    notes: str = "",
    is_pivot: bool = False,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    heartbeat(STAGING_DIR, f"bench_{round_id or 'eval'}", "Starting physics + fuzz + dual ready-plates benchmark")

    # 1. Physics verification (real OpenSCAD STLs + kinematic_stress + beam ODE)
    heartbeat(STAGING_DIR, "physics", "Running real-STL kinematic & beam physics verification")
    phys = run_real_stl_kinematic_audit()

    # 2. OpenSCAD boundary fuzz matrix (strict 0/0/0/1)
    heartbeat(STAGING_DIR, "fuzz", "Running OpenSCAD Customizer boundary fuzz matrix")
    fuzz = run_openscad_fuzz_benchmark(expanded=expanded_fuzz)

    # 3. Dual P2S + A1 Mini 5-plate ready-plates + real Bambu Studio CLI slice
    heartbeat(STAGING_DIR, "ready_plates", "Building & slicing dual P2S + A1 Mini 5-plate .3mf packs")
    build_out = build_dual_ready_plates(
        STAGING_DIR,
        use_cache=True,
        run_slicer=True,
        render_3d_audit=render_3d_audit,
        physics_summary=phys["summary"],
    )
    plates_sc = score_dual_ready_plates(build_out)

    # 4. SEO, BOM & Customizer UX verification
    seo_sc = score_seo_bom_and_customizer(build_out)

    # 5. Pytest hard floor gate
    pytest_ok = True
    tests_passed = 0
    tests_failed = 0
    if run_pytest_gate:
        heartbeat(STAGING_DIR, "pytest", "Running sprint pytest suite")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", str(SPRINT_DIR), "-q"],
            capture_output=True,
            text=True,
            timeout=300,
        )
        out_txt = (proc.stdout or "") + "\n" + (proc.stderr or "")
        m_p = re.search(r"(\d+)\s+passed", out_txt)
        m_f = re.search(r"(\d+)\s+failed", out_txt)
        tests_passed = int(m_p.group(1)) if m_p else 0
        tests_failed = int(m_f.group(1)) if m_f else (0 if proc.returncode == 0 else 1)
        pytest_ok = (proc.returncode == 0) and (tests_passed > 0) and (tests_failed == 0)

    # Exact mission composite score S (0-100)
    S = round(
        30.0 * fuzz["watertight_rate"]
        + 25.0 * phys["physics_score"]
        + 25.0 * plates_sc["plates_score"]
        + 20.0 * seo_sc["seo_bom_ux_score"],
        3,
    )
    floor_details = {
        "pytest_pass": pytest_ok,
        "tests_passed": tests_passed,
        "tests_failed": tests_failed,
        "fuzz_watertight_pass": fuzz["floor_pass"],
        "physics_pass": phys["floor_pass"],
        "dual_plates_slicer_pass": plates_sc["floor_pass"],
        "seo_bom_firewall_pass": seo_sc["floor_pass"],
    }
    floor_pass = all([
        pytest_ok,
        fuzz["floor_pass"],
        phys["floor_pass"],
        plates_sc["floor_pass"],
        seo_sc["floor_pass"],
    ])

    report = {
        "round_id": round_id or "adhoc",
        "composite_score_S": S,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "components": {
            "fuzz_30": round(30.0 * fuzz["watertight_rate"], 3),
            "physics_25": round(25.0 * phys["physics_score"], 3),
            "plates_slicer_25": round(25.0 * plates_sc["plates_score"], 3),
            "seo_bom_ux_20": round(20.0 * seo_sc["seo_bom_ux_score"], 3),
        },
        "fuzz": {k: v for k, v in fuzz.items() if k != "cases"},
        "physics": phys["summary"],
        "plates": plates_sc,
        "seo_bom_ux": seo_sc,
        "audit_3d_images": build_out.get("audit_3d_images", {}),
    }

    rep_p = STAGING_DIR / f"benchmark_{round_id or 'latest'}.json"
    rep_p.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if round_id:
        champ_files = [
            str(SCAD_PATH),
            str(SPRINT_DIR / "build_buckles_ready_plates.py"),
            str(SPRINT_DIR / "physics_verifier.py"),
            str(SPRINT_DIR / "benchmark_d3.py"),
            str(SPRINT_DIR / "test_community_strap_buckles.py"),
            str(SPRINT_DIR / "MODEL_LISTING.md"),
        ]
        err_sig = ""
        if not floor_pass:
            fails = [k for k, v in floor_details.items() if isinstance(v, bool) and not v]
            err_sig = ",".join(fails)
        brk = record_round(
            STAGING_DIR,
            round_id,
            S,
            floor_pass,
            floor_details=floor_details,
            metrics=report["components"],
            error_sig=err_sig,
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=notes,
            champion_files=champ_files,
        )
        report["breaker"] = brk

    return report


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default=None)
    ap.add_argument("--expanded-fuzz", action="store_true")
    ap.add_argument("--render-3d", action="store_true")
    ap.add_argument("--skip-pytest", action="store_true")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    args = ap.parse_args()

    rep = run_full_benchmark(
        round_id=args.round,
        expanded_fuzz=args.expanded_fuzz,
        render_3d_audit=args.render_3d,
        run_pytest_gate=(not args.skip_pytest),
        hypothesis=args.hypothesis,
        notes=args.notes,
        is_pivot=args.pivot,
    )
    print(json.dumps({
        "round_id": rep["round_id"],
        "S": rep["composite_score_S"],
        "floor_pass": rep["floor_pass"],
        "floor_details": rep["floor_details"],
        "components": rep["components"],
        "breaker_verdict": rep.get("breaker", {}).get("evaluation", {}).get("verdict"),
        "breaker_reason": rep.get("breaker", {}).get("evaluation", {}).get("reason"),
    }, indent=2))
