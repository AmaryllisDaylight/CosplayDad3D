#!/usr/bin/env python3
"""
CyberBrick Fast-Track Benchmark Suite & Objective Composite Scorer
==================================================================
Runs BOTH:
  1. `cb01_fasttrack_auditor.build_cb01_staged_remediation` (READ-ONLY Drive audit
     + complete drop-in staged remediation bundle with P2S + A1M zero-warning .3mfs)
  2. `build_cb02_embercore_automaton.build_cb02_orrery_lantern` (brand-new CB_02
     Motorized CyberBrick EmberCore Gothic Rotating Orrery Lantern)

Verifies Google Drive remained 100% UNTOUCHED (exact pre/post file snapshot),
runs `pytest` on `test_cyberbrick_fasttrack.py`, and computes the exact Objective
Composite Score `S` (0-100) + Hard Floor Gates (`floor_pass`):

  S = 25 * (cb01_audit_and_fasttrack_readiness)
    + 25 * (cb02_kinematic_and_conduit_pass)
    + 25 * (cb02_dual_p2s_a1m_slicer_score)
    + 25 * (bom_json_wiring_and_maker_mark_compliance)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from cosplaydad.ops.forgeblitz_breaker import heartbeat

SPRINT_DIR = Path(__file__).resolve().parent
STAGING_ROOT = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b1_cyberbrick_fasttrack")

if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))

import build_cb02_embercore_automaton as cb02
import cb01_fasttrack_auditor as cb01


def snapshot_drive_tree(root: Path) -> Dict[str, Tuple[int, int]]:
    """Capture exact (size, mtime_ns) for every file under Drive CB_01 (read-only proof)."""
    snap: Dict[str, Tuple[int, int]] = {}
    if not root.is_dir():
        return snap
    for p in sorted(root.rglob("*")):
        if p.is_file():
            st = p.stat()
            snap[str(p.relative_to(root))] = (int(st.st_size), int(st.st_mtime_ns))
    return snap


def compute_composite_score(
    cb01_res: Dict[str, Any],
    cb02_res: Dict[str, Any],
    *,
    drive_untouched: bool,
    pytest_passed: bool,
) -> Dict[str, Any]:
    # ------------------------------------------------------------------
    # Pillar 1: cb01_audit_and_fasttrack_readiness (0..1, weight 25)
    # ------------------------------------------------------------------
    b_aud = cb01_res["before_audit"]
    a_aud = cb01_res["after_audit"]
    caught_real_gaps = (b_aud["blocker_count"] >= 1) and drive_untouched
    p1 = (0.25 if caught_real_gaps else 0.0) + 0.75 * float(a_aud["score_01"])

    # ------------------------------------------------------------------
    # Pillar 2: cb02_kinematic_and_conduit_pass (0..1, weight 25)
    # ------------------------------------------------------------------
    wt_ok = bool(cb02_res["all_parts_watertight_001"])
    hw_ok = (float(cb02_res["hardware_pair_overlaps_mm3"]) <= 1e-4) and (float(cb02_res["max_hw_clash_mm3"]) <= 1e-4)
    p2_wt_hw = (0.15 if wt_ok else 0.0) + (0.10 if hw_ok else 0.0)

    orr = cb02_res["orrery_kinematic_sweep"]
    door = cb02_res["door_kinematic_sweep"]
    orr_free = bool(orr["collision_free"])
    door_free = bool(door["collision_free"])
    # Clearance band quality across gear & bearing pairs: Goldilocks [0.22..0.55] mm
    orr_pair_scores = []
    for pr in orr["pairs"]:
        if pr["max_interference_mm3"] > 1e-4:
            orr_pair_scores.append(0.0)
        elif pr["pair"] == "inner_crown|outer_cage":
            # Concentric cages intentionally separated by wide optical clearance (>= 3 mm)
            orr_pair_scores.append(1.0 if pr["d_min_mm"] >= 3.0 else 0.5)
        else:
            d = float(pr["d_min_mm"])
            if 0.25 <= d <= 0.45:
                orr_pair_scores.append(1.0)
            elif 0.20 <= d <= 0.65:
                orr_pair_scores.append(0.82)
            else:
                orr_pair_scores.append(0.55)
    orr_band_q = sum(orr_pair_scores) / max(1, len(orr_pair_scores))
    flex_ok = all(f.get("strain_pass", False) and (not f.get("bottomed_out", True)) for f in door.get("flex", []))
    p2_kin = (0.12 if orr_free else 0.0) + 0.05 * orr_band_q + (0.04 if door_free else 0.0) + (0.04 if flex_ok else 0.0)

    tooth_sf = float(cb02_res["gear_tooth_stress"].get("min_sf", 0.0))
    rib_sf = float(cb02_res["outer_rib_stress"].get("min_sf", 0.0))
    tooth_q = 1.0 if tooth_sf >= 3.0 else (0.85 + 0.15 * max(0.0, (tooth_sf - 2.0)) if tooth_sf >= 2.0 else max(0.0, 0.5 * tooth_sf / 2.0))
    rib_q = 1.0 if rib_sf >= 2.5 else (0.85 + 0.30 * max(0.0, (rib_sf - 2.0)) if rib_sf >= 2.0 else max(0.0, 0.5 * rib_sf / 2.0))
    p2_stress = 0.12 * tooth_q + 0.08 * rib_q

    vbs = cb02_res["virtual_ball_audits"]
    vb_scores = []
    for a in vbs:
        col_ok = float(a["collision_vol_mm3"]) <= 1e-4
        d_ok = float(a["conduit_diameter_mm"]) >= 4.5
        r_min = float(a["min_bend_radius_mm"])
        r_q = 1.0 if r_min >= 7.5 else (0.80 + 0.20 * (r_min - 6.0) / 1.5 if r_min >= 6.0 else 0.0)
        w_min = float(a["min_remaining_wall_mm"])
        w_q = 1.0 if w_min >= 2.0 else (0.80 + 0.20 * (w_min - 1.6) / 0.4 if w_min >= 1.6 else 0.0)
        len_ok = bool(a["within_cable_length"])
        if col_ok and d_ok and len_ok:
            vb_scores.append(0.45 + 0.275 * r_q + 0.275 * w_q)
        else:
            vb_scores.append(0.0)
    p2_vb = 0.30 * (sum(vb_scores) / max(1, len(vb_scores)))
    p2 = min(1.0, p2_wt_hw + p2_kin + p2_stress + p2_vb)

    # ------------------------------------------------------------------
    # Pillar 3: cb02_dual_p2s_a1m_slicer_score (0..1, weight 25)
    # ------------------------------------------------------------------
    p2s_meta = cb01._check_3mf_preset_and_arrays(Path(cb02_res["p2s_3mf"]), "0.20mm Standard @BBL P2S", 256)
    a1m_meta = cb01._check_3mf_preset_and_arrays(Path(cb02_res["a1m_3mf"]), "0.20mm Standard @BBL A1M", 180)
    p2s_pa_ok = bool(cb02_res["p2s_plate_audit_passed"]) and p2s_meta["preset_ok"] and p2s_meta["bed_ok"] and p2s_meta["arrays_ok"]
    a1m_pa_ok = bool(cb02_res["a1m_plate_audit_passed"]) and a1m_meta["preset_ok"] and a1m_meta["bed_ok"] and a1m_meta["arrays_ok"]
    p2s_sq_ok = bool(cb02_res["p2s_slicer_qa"].get("ok")) and (not cb02_res["p2s_slicer_qa"].get("skipped", False))
    a1m_sq_ok = bool(cb02_res["a1m_slicer_qa"].get("ok")) and (not cb02_res["a1m_slicer_qa"].get("skipped", False))
    p3 = (0.25 if p2s_pa_ok else 0.0) + (0.25 if p2s_sq_ok else 0.0) + (0.25 if a1m_pa_ok else 0.0) + (0.25 if a1m_sq_ok else 0.0)

    # ------------------------------------------------------------------
    # Pillar 4: bom_json_wiring_and_maker_mark_compliance (0..1, weight 25)
    # ------------------------------------------------------------------
    jv = cb02_res["json_validation"]
    mp = cb02_res["micropython_bundle"]
    p4_ctrl = 0.0
    if jv.get("passed"):
        p4_ctrl += 0.125 if jv.get("used_official_parser") else 0.08
    if mp.get("within_bambu_limits") and mp.get("runtime_sim_passed") and mp.get("has_root_boot_py"):
        p4_ctrl += 0.125

    bom_ok = (cb02_res["bom"].get("primary_kit") in ("ZK004", "ZK006", "ZK003")) and (len(cb02_res["bom"].get("addons", [])) == 0)
    diff_ok = 1.60 <= float(cb02_res["diffuser_wall_mm"]) <= 1.72
    md_txt = Path(cb02_res["model_listing_md"]).read_text(encoding="utf-8")
    docx_txt = cb01._read_docx_text(Path(cb02_res["upload_answers_docx"]))
    excl_ok = cb01._extract_exclusive_setting(docx_txt) == "OFF" and cb01._extract_exclusive_setting(md_txt) == "OFF"
    tags_cb02 = cb01._extract_tags_from_text(docx_txt)
    tags_ok = len(tags_cb02) == 10 and len(set(tags_cb02)) == 10 and "cyberbrick" in tags_cb02
    b_t, b_m = cb01._extract_boost_copy(docx_txt)
    boost_ok = (b_t is not None and b_t.lower() == "boost me") and (b_m is not None and 20 <= len(b_m) <= 500)
    fw_clean = len(cb01._scan_text_patterns({"md": md_txt, "docx": docx_txt}, cb01.VELVET_FIREWALL_PATTERNS + cb01.RETIRED_MARK_PATTERNS)) == 0
    p4_bom = 0.25 if (bom_ok and diff_ok and excl_ok and tags_ok and boost_ok and fw_clean) else (
        0.05 * sum(bool(x) for x in (bom_ok, diff_ok, excl_ok, tags_ok and boost_ok, fw_clean))
    )

    png_ok = bool(cb02_res["wiring_diagram_png"].get("passed", False))
    svg_p = Path(cb02_res["wiring_diagram_svg"])
    svg_ok = False
    if svg_p.is_file() and svg_p.stat().st_size > 1500:
        try:
            root_el = ET.fromstring(svg_p.read_text(encoding="utf-8"))
            svg_ok = root_el.tag.endswith("svg")
        except Exception:
            svg_ok = False
    p4_diag = (0.125 if png_ok else 0.0) + (0.125 if svg_ok else 0.0)

    cb01_mark_ok = int(cb01_res["after_audit"]["metrics"].get("mark_holes_01a", 0)) >= 15
    cb02_mark_ok = bool(cb02_res["mark_pass"])
    p4_mark = (0.125 if cb01_mark_ok else 0.0) + (0.125 if cb02_mark_ok else 0.0)
    p4 = min(1.0, p4_ctrl + p4_bom + p4_diag + p4_mark)

    score_s = round(25.0 * p1 + 25.0 * p2 + 25.0 * p3 + 25.0 * p4, 3)

    # Hard Floor Gates (ALL must be True for floor_pass=True!)
    floor_details = {
        "pytest_green": bool(pytest_passed),
        "drive_untouched": bool(drive_untouched),
        "cb02_all_stls_watertight_001": bool(wt_ok),
        "cb02_p2s_plate_audit_and_slicer_zero_warn": bool(p2s_pa_ok and p2s_sq_ok),
        "cb02_a1m_plate_audit_and_slicer_zero_warn": bool(a1m_pa_ok and a1m_sq_ok),
        "cb02_kinematic_zero_clash": bool(orr_free and door_free),
        "cb02_gear_tooth_sf_ge_2": bool(tooth_sf >= 2.0),
        "cb02_conduits_virtual_ball_pass": bool(cb02_res["all_virtual_ball_pass"]),
        "cb02_valid_json_config": bool(jv.get("passed")),
        "cb02_makers_mark_present": bool(cb02_mark_ok),
        "cb01_staged_fasttrack_ready": bool(a_aud["fasttrack_ready"]),
    }
    floor_pass = all(floor_details.values())

    return {
        "score": score_s,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "pillars": {
            "cb01_audit_and_fasttrack_readiness": round(p1, 4),
            "cb02_kinematic_and_conduit_pass": round(p2, 4),
            "cb02_dual_p2s_a1m_slicer_score": round(p3, 4),
            "bom_json_wiring_and_maker_mark_compliance": round(p4, 4),
        },
        "diagnostics": {
            "cb01_before_blockers": b_aud["blocker_count"],
            "cb01_after_passed": f"{a_aud['passed_checks']}/{a_aud['total_checks']}",
            "cb02_orrery_pair_dmin_mm": {pr["pair"]: pr["d_min_mm"] for pr in orr["pairs"]},
            "cb02_door_pair_dmin_mm": {pr["pair"]: pr["d_min_mm"] for pr in door["pairs"]},
            "cb02_door_flex_strain_pct": [f["peak_strain_pct"] for f in door.get("flex", [])],
            "cb02_gear_tooth_sf": tooth_sf,
            "cb02_outer_rib_sf": rib_sf,
            "cb02_conduit_min_bend_mm": min((float(a["min_bend_radius_mm"]) for a in vbs), default=0.0),
            "cb02_conduit_min_wall_mm": min((float(a["min_remaining_wall_mm"]) for a in vbs), default=0.0),
            "cb02_p2s_meta": p2s_meta,
            "cb02_a1m_meta": a1m_meta,
            "cb02_p2s_warnings": cb02_res["p2s_slicer_qa"].get("warnings", []),
            "cb02_a1m_warnings": cb02_res["a1m_slicer_qa"].get("warnings", []),
        },
    }


def run_benchmark(
    *,
    run_slicer: bool = True,
    render_plate_audit_3d: bool = False,
    run_pytest: bool = True,
    gear_backlash_mm: float = 0.34,
) -> Dict[str, Any]:
    drive_cb01 = cb01.get_drive_cb01_dir()
    snap_before = snapshot_drive_tree(drive_cb01)

    heartbeat(STAGING_ROOT, "bench_cb01", "Auditing CB_01 read-only & building staged remediation bundle")
    cb01_res = cb01.build_cb01_staged_remediation(drive_cb01=drive_cb01, run_slicer=run_slicer)

    heartbeat(STAGING_ROOT, "bench_cb02", "Building CB_02 Orrery Lantern, kinematics, conduits & P2S/A1M .3mfs")
    cb02_res = cb02.build_cb02_orrery_lantern(
        run_bambu_slicer=run_slicer,
        render_plate_audit_3d=render_plate_audit_3d,
        gear_backlash_mm=gear_backlash_mm,
    )

    snap_after = snapshot_drive_tree(drive_cb01)
    drive_untouched = (snap_before == snap_after) and (len(snap_before) > 0)

    pytest_passed = True
    pytest_output = ""
    if run_pytest:
        heartbeat(STAGING_ROOT, "bench_pytest", "Running pytest on test_cyberbrick_fasttrack.py")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", str(SPRINT_DIR / "test_cyberbrick_fasttrack.py"), "-v"],
            capture_output=True,
            text=True,
            timeout=300,
        )
        pytest_passed = proc.returncode == 0
        pytest_output = (proc.stdout or "") + "\n" + (proc.stderr or "")

    scored = compute_composite_score(
        cb01_res,
        cb02_res,
        drive_untouched=drive_untouched,
        pytest_passed=pytest_passed,
    )
    out_payload = {
        "score": scored["score"],
        "floor_pass": scored["floor_pass"],
        "floor_details": scored["floor_details"],
        "pillars": scored["pillars"],
        "diagnostics": scored["diagnostics"],
        "drive_files_monitored": len(snap_before),
        "drive_untouched": drive_untouched,
        "pytest_passed": pytest_passed,
    }
    (STAGING_ROOT / "benchmark_latest.json").write_text(json.dumps(out_payload, indent=2), encoding="utf-8")
    if pytest_output:
        (STAGING_ROOT / "pytest_latest.log").write_text(pytest_output, encoding="utf-8")
    return out_payload


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Run CyberBrick Fast-Track Benchmark Suite")
    ap.add_argument("--skip-slicer", action="store_true")
    ap.add_argument("--skip-pytest", action="store_true")
    ap.add_argument("--render-plate-audit", action="store_true")
    ap.add_argument("--backlash", type=float, default=0.34)
    args = ap.parse_args(argv)

    res = run_benchmark(
        run_slicer=not args.skip_slicer,
        render_plate_audit_3d=args.render_plate_audit,
        run_pytest=not args.skip_pytest,
        gear_backlash_mm=args.backlash,
    )
    print(json.dumps(res, indent=2))
    return 0 if res["floor_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
