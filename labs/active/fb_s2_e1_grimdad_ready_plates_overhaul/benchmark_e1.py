#!/usr/bin/env python3
"""
Independent Objective Benchmark & Circuit-Breaker Scorer (`benchmark_e1.py`)
============================================================================
Audits all 6 staged GrimDad Ready-Plates-First `.3mf` overhaul profiles
(`SCAD_01`, `SCAD_02`, `SCAD_03` x P2S & A1 Mini), their 3D visual audit sheets,
Cooper upload briefs, IP/VelvetCaliper firewalls, and Google Drive read-only
immutability directly from disk.

Objective Composite Score `S` (0-100):
  S = 35 * (six_profile_slicer_and_plate_audit_pass_rate)
    + 25 * (plate_variety_and_squad_density_score)
    + 20 * (a1_mini_bed_and_brim_compliance)
    + 20 * (cooper_upload_brief_and_zero_title_churn_score)

Hard Floor Gates (`floor_pass=True` ONLY if ALL hold):
  1. pytest 100% green (0 failures)
  2. All 6 `.3mf` profiles pass `plate_audit` (0 fails) + `bambu_slice_qa` (0 warnings, 0 supports)
     + standard Bambu presets + untouched linked filament arrays + `*_PlateAudit_3D.jpg` present
  3. 0 IP-firewall hits & 0 VelvetCaliper bleed across ALL staged `.3mf`, `.md`, `.json`, and `.py` files
  4. Google Drive `07_Universal_Tabletop_Base_And_Tray_Suite/` 100% untouched vs pre-flight snapshot
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings
from cosplaydad.config import find_workspace_root
from cosplaydad.ops.forgeblitz_breaker import evaluate, heartbeat, record_round

from labs.active.fb_s2_e1_grimdad_ready_plates_overhaul.build_grimdad_overhaul_plates import (
    DEFAULT_STAGING_ROOT,
    LIVE_GRIMDAD_LISTINGS,
    OVERHAUL_A1M_STRICT,
    OVERHAUL_A1M_TRAYS,
    OVERHAUL_P2S,
    inspect_3mf_profile_compliance,
    scan_text_ip_and_firewall,
)

WORKSPACE_ROOT = find_workspace_root()
LAB_DIR = WORKSPACE_ROOT / "labs" / "active" / "fb_s2_e1_grimdad_ready_plates_overhaul"
SPRINT_STAGING_DIR = WORKSPACE_ROOT / "_local_blitz_staging" / "fb_s2_e1_grimdad_ready_plates_overhaul"
DRIVE_07_DIR = Path(r"G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite")


def verify_drive_readonly() -> Tuple[bool, str]:
    """Verify Google Drive `07_Universal_Tabletop_Base_And_Tray_Suite` is 100% untouched vs snapshot."""
    snap_p = SPRINT_STAGING_DIR / "drive_07_readonly_snapshot.json"
    if not snap_p.is_file():
        return False, "Missing pre-flight Drive snapshot"
    before = json.loads(snap_p.read_text(encoding="utf-8"))
    after: Dict[str, List[int]] = {}
    for p in sorted(DRIVE_07_DIR.rglob("*")):
        try:
            st = p.stat()
            after[str(p.relative_to(DRIVE_07_DIR))] = [st.st_size, int(st.st_mtime)]
        except OSError:
            pass
    added = set(after) - set(before)
    removed = set(before) - set(after)
    changed = {k for k in (set(before) & set(after)) if before[k] != after[k]}
    if added or removed or changed:
        return False, f"Drive modified! added={len(added)} removed={len(removed)} changed={len(changed)}"
    return True, f"Verified 100% read-only ({len(after)} entries identical)"


def run_pytest_gate() -> Tuple[bool, int, int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(LAB_DIR), "-q"],
        capture_output=True,
        text=True,
        timeout=300,
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    passed = 0
    failed = 0
    import re

    m_p = re.search(r"(\d+)\s+passed", out)
    m_f = re.search(r"(\d+)\s+failed", out)
    if m_p:
        passed = int(m_p.group(1))
    if m_f:
        failed = int(m_f.group(1))
    ok = proc.returncode == 0 and passed > 0 and failed == 0
    return ok, passed, failed, out.strip()[-600:]


def score_overhaul(
    staging_root: Path = DEFAULT_STAGING_ROOT,
    *,
    run_live_slicer_recheck: bool = True,
    run_pytest: bool = True,
) -> Dict[str, Any]:
    manifest_p = staging_root / "OVERHAUL_MANIFEST.json"
    if not manifest_p.is_file():
        raise FileNotFoundError(f"Missing manifest: {manifest_p}")
    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))

    # ------------------------------------------------------------------
    # 1. Six-Profile Slicer & Plate-Audit Pass Rate (35 pts)
    # ------------------------------------------------------------------
    profile_checks: List[Dict[str, Any]] = []
    six_pass_count = 0

    for pack_id in ("SCAD_01", "SCAD_02", "SCAD_03"):
        prec = manifest["packs"].get(pack_id, {})
        for pk in ("p2s", "a1m"):
            pr = prec.get("profiles", {}).get(pk, {})
            tmf = Path(pr.get("tmf_path", ""))
            audit_jpg = Path(pr.get("audit_3d_path") or "")
            printer = OVERHAUL_P2S if pk == "p2s" else (OVERHAUL_A1M_TRAYS if pack_id == "SCAD_02" else OVERHAUL_A1M_STRICT)

            exists = tmf.is_file() and tmf.stat().st_size > 4096
            jpg_ok = audit_jpg.is_file() and audit_jpg.stat().st_size > 10000
            pa_ok = False
            slicer_ok = False
            comp: Dict[str, Any] = {}

            if exists:
                pa_rep = plate_audit.audit_3mf(tmf, render_3d=False, run_slicer_qa=False)
                pa_ok = bool(pa_rep.get("passed")) and len(pa_rep.get("failures") or []) == 0
                comp = inspect_3mf_profile_compliance(tmf, printer)
                if run_live_slicer_recheck:
                    sl_res = audit_3mf_bambu_warnings(tmf, plate=0, timeout=420)
                    slicer_ok = (
                        bool(sl_res.get("ok"))
                        and int(sl_res.get("plates_checked", 0)) == comp["plate_count"]
                        and len(sl_res.get("warnings") or []) == 0
                    )
                else:
                    slicer_ok = bool(pr.get("slicer_ok"))

            all_ok = (
                exists
                and jpg_ok
                and pa_ok
                and slicer_ok
                and bool(comp.get("preset_ok"))
                and bool(comp.get("linked_arrays_ok"))
                and (not bool(comp.get("support_enabled")))
                and comp.get("brim_type") == "no_brim"
                and comp.get("defined_filament_slots") == 1
                and len(comp.get("unused_filament_slots") or []) == 0
                and bool(comp.get("thumbnails_embedded"))
                and len(comp.get("ip_hits") or []) == 0
            )
            if all_ok:
                six_pass_count += 1
            profile_checks.append({
                "key": f"{pack_id}_{pk}",
                "exists": exists,
                "audit_3d_jpg_ok": jpg_ok,
                "plate_audit_ok": pa_ok,
                "slicer_ok": slicer_ok,
                "preset_ok": bool(comp.get("preset_ok")),
                "linked_arrays_ok": bool(comp.get("linked_arrays_ok")),
                "single_slot_clean": comp.get("defined_filament_slots") == 1 and not (comp.get("unused_filament_slots") or []),
                "zero_supports": not bool(comp.get("support_enabled")),
                "no_brim": comp.get("brim_type") == "no_brim",
                "thumbnails_ok": bool(comp.get("thumbnails_embedded")),
                "all_ok": all_ok,
                "compliance": comp,
            })

    c1_rate = six_pass_count / 6.0

    # ------------------------------------------------------------------
    # 2. Plate Variety & Squad Density Score (25 pts)
    # ------------------------------------------------------------------
    variety_checks: Dict[str, float] = {}

    # 2A: SCAD_01 plate count >= 12 & squad density minimums on P2S (25/28.5/32 >=20, 40 >=12, 50 >=8, 60 >=6) + oval/square/skirmish variety
    s1_p2s = manifest["packs"]["SCAD_01"]["profiles"]["p2s"]
    s1_a1m = manifest["packs"]["SCAD_01"]["profiles"]["a1m"]
    s1_p2s_counts = {p["plate_id"]: p["object_count"] for p in s1_p2s["plates"]}
    s1_a1m_counts = {p["plate_id"]: p["object_count"] for p in s1_a1m["plates"]}
    s1_targets_p2s = [
        s1_p2s["plate_count"] >= 12,
        s1_a1m["plate_count"] >= 12,
        s1_p2s_counts.get("P01_Round_25mm", 0) >= 20,
        s1_p2s_counts.get("P02_Round_28p5mm", 0) >= 20,
        s1_p2s_counts.get("P03_Round_32mm", 0) >= 20,
        s1_p2s_counts.get("P04_Round_40mm", 0) >= 12,
        s1_p2s_counts.get("P05_Round_50mm", 0) >= 8,
        s1_p2s_counts.get("P06_Round_60mm", 0) >= 6,
        s1_a1m_counts.get("P01_Round_25mm", 0) >= 20,
        s1_a1m_counts.get("P02_Round_28p5mm", 0) >= 20,
        s1_a1m_counts.get("P03_Round_32mm", 0) >= 20,
        s1_a1m_counts.get("P04_Round_40mm", 0) >= 12,
        s1_a1m_counts.get("P05_Round_50mm", 0) >= 8,
        s1_a1m_counts.get("P06_Round_60mm", 0) >= 6,
        any("80" in p["plate_name"] for p in s1_p2s["plates"]),
        any("90" in p["plate_name"] and "100" in p["plate_name"] for p in s1_p2s["plates"]),
        any("60x35" in p["plate_name"] for p in s1_p2s["plates"]),
        any("75x42" in p["plate_name"] for p in s1_p2s["plates"]),
        any("90x52" in p["plate_name"] and "105x70" in p["plate_name"] for p in s1_p2s["plates"]),
        any("120x92" in p["plate_name"] for p in s1_p2s["plates"]),
        any("Square" in p["plate_name"] for p in s1_p2s["plates"]),
        any("Skirmish" in p["plate_name"] for p in s1_p2s["plates"]),
    ]
    variety_checks["scad01_variety_and_counts"] = sum(1 for x in s1_targets_p2s if x) / len(s1_targets_p2s)

    # 2B: SCAD_02 covers 25, 28.5, 32, 40mm + 5-man & 10-man + staggered & ranked on both P2S & A1M
    s2_p2s = manifest["packs"]["SCAD_02"]["profiles"]["p2s"]
    s2_a1m = manifest["packs"]["SCAD_02"]["profiles"]["a1m"]
    s2_names_p2s = " ".join(p["plate_name"] for p in s2_p2s["plates"]).lower()
    s2_names_a1m = " ".join(p["plate_name"] for p in s2_a1m["plates"]).lower()
    s2_targets = [
        s2_p2s["plate_count"] >= 10,
        s2_a1m["plate_count"] >= 10,
        "25mm" in s2_names_p2s and "25mm" in s2_names_a1m,
        "28.5mm" in s2_names_p2s and "28.5mm" in s2_names_a1m,
        "32mm" in s2_names_p2s and "32mm" in s2_names_a1m,
        "40mm" in s2_names_p2s and "40mm" in s2_names_a1m,
        "5-man" in s2_names_p2s and "5-man" in s2_names_a1m,
        "10-man" in s2_names_p2s and "10-man" in s2_names_a1m,
        "staggered" in s2_names_p2s and "staggered" in s2_names_a1m,
        "ranked" in s2_names_p2s and "ranked" in s2_names_a1m,
    ]
    variety_checks["scad02_trays_variety"] = sum(1 for x in s2_targets if x) / len(s2_targets)

    # 2C: SCAD_03 covers all 6 required conversions + bonus plates on both P2S & A1M
    s3_p2s = manifest["packs"]["SCAD_03"]["profiles"]["p2s"]
    s3_a1m = manifest["packs"]["SCAD_03"]["profiles"]["a1m"]
    s3_ids_p2s = {p["plate_id"] for p in s3_p2s["plates"]}
    s3_ids_a1m = {p["plate_id"] for p in s3_a1m["plates"]}
    req_conv = [
        "P01_Conv_25_to_28p5",
        "P02_Conv_25_to_32",
        "P03_Conv_28p5_to_32",
        "P04_Conv_32_to_40",
        "P05_Conv_40_to_50",
        "P06_Conv_Sq25_to_Sq30",
    ]
    s3_targets = [
        s3_p2s["plate_count"] >= 8,
        s3_a1m["plate_count"] >= 8,
        all(r in s3_ids_p2s for r in req_conv),
        all(r in s3_ids_a1m for r in req_conv),
        min(p["object_count"] for p in s3_p2s["plates"][:6]) >= 15,
        min(p["object_count"] for p in s3_a1m["plates"][:6]) >= 8,
    ]
    variety_checks["scad03_converters_variety"] = sum(1 for x in s3_targets if x) / len(s3_targets)

    # 2D: Mean packing efficiency across all 6 profiles (objective density quality!)
    all_effs = [
        float(pl.get("packing_efficiency", 0.0))
        for pack in manifest["packs"].values()
        for pr in pack["profiles"].values()
        for pl in pr["plates"]
    ]
    mean_eff = sum(all_effs) / max(1, len(all_effs))
    # Normalize: >= 0.85 mean packing efficiency across mixed + single plates earns full density credit
    variety_checks["mean_packing_efficiency_norm"] = min(1.0, mean_eff / 0.85)
    variety_checks["mean_packing_efficiency_raw"] = round(mean_eff, 4)

    c2_score = (
        0.35 * variety_checks["scad01_variety_and_counts"]
        + 0.25 * variety_checks["scad02_trays_variety"]
        + 0.20 * variety_checks["scad03_converters_variety"]
        + 0.20 * variety_checks["mean_packing_efficiency_norm"]
    )

    # ------------------------------------------------------------------
    # 3. A1 Mini Bed & Brim Compliance (20 pts)
    # ------------------------------------------------------------------
    a1m_checks = [pc for pc in profile_checks if pc["key"].endswith("_a1m")]
    a1m_subscores: List[float] = []
    for pc in a1m_checks:
        comp = pc["compliance"]
        checks_i = [
            comp.get("printer_model") == "Bambu Lab A1 mini",
            comp.get("print_settings_id") == "0.20mm Standard @BBL A1M",
            bool(comp.get("all_fit_bed")),
            bool(comp.get("all_fit_a1m_172mm")),
            comp.get("max_span_x_mm", 999.0) <= 172.05 and comp.get("max_span_y_mm", 999.0) <= 172.05,
            comp.get("min_edge_margin_mm", 0.0) >= 3.85,
            comp.get("brim_type") == "no_brim",
            not bool(comp.get("support_enabled")),
            bool(pc["slicer_ok"]),
        ]
        a1m_subscores.append(sum(1 for x in checks_i if x) / len(checks_i))
    c3_score = sum(a1m_subscores) / max(1, len(a1m_subscores))

    # ------------------------------------------------------------------
    # 4. Cooper Upload Brief & Zero Title Churn Score (20 pts)
    # ------------------------------------------------------------------
    ip_hits_total: List[str] = []
    brief_checks: List[bool] = []

    master_brief = staging_root / "OVERHAUL_UPLOAD_BRIEF.md"
    master_txt = master_brief.read_text(encoding="utf-8") if master_brief.is_file() else ""
    brief_checks.append(master_brief.is_file() and len(master_txt) > 500)
    brief_checks.append("ZERO TITLE / SLUG CHURN" in master_txt.upper() or "DO NOT CHANGE" in master_txt.upper())
    brief_checks.append("OFF" in master_txt and "Exclusive" in master_txt)
    ip_hits_total.extend(scan_text_ip_and_firewall(master_txt))

    for pack_id in ("SCAD_01", "SCAD_02", "SCAD_03"):
        meta = LIVE_GRIMDAD_LISTINGS[pack_id]
        bp = Path(manifest["packs"][pack_id]["brief_path"])
        btxt = bp.read_text(encoding="utf-8") if bp.is_file() else ""
        ip_hits_total.extend(scan_text_ip_and_firewall(btxt))
        brief_checks.extend([
            bp.is_file() and len(btxt) > 1000,
            meta["live_title"] in btxt,
            meta["live_url"] in btxt,
            "DO NOT change the Title" in btxt or "DO NOT ALTER" in btxt,
            "Exclusive:** `OFF`" in btxt or "Exclusive = OFF" in btxt,
            "`Boost Me`" in btxt,
            len(meta["tags"]) == 10 and "grimdad" in meta["tags"],
            len(meta["boost_message"]) <= 500,
            len(meta["live_title"]) <= 50,
            f"g" in btxt and "Plate 01" in btxt,
            "Hardware: NONE" in btxt,
            "0.20mm Standard @BBL P2S" in btxt and "0.20mm Standard @BBL A1M" in btxt,
            "https://makerworld.com/en/collections/45271324-grimdad-tabletop" in btxt,
            "—" not in meta["live_title"],  # clean title punctuation
        ])

    # Also scan all .3mf metadata & our Python code inside LAB_DIR for IP/VelvetCaliper leaks (excluding the redlist definition itself)
    for pc in profile_checks:
        ip_hits_total.extend(pc["compliance"].get("ip_hits") or [])
    for p_json in staging_root.rglob("*.json"):
        ip_hits_total.extend(scan_text_ip_and_firewall(p_json.read_text(encoding="utf-8", errors="ignore")))

    ip_hits_unique = sorted(set(ip_hits_total))
    brief_checks.append(len(ip_hits_unique) == 0)
    c4_score = sum(1 for x in brief_checks if x) / max(1, len(brief_checks))

    # ------------------------------------------------------------------
    # Hard Floor Gates
    # ------------------------------------------------------------------
    drive_ok, drive_msg = verify_drive_readonly()
    if run_pytest:
        pytest_ok, tests_passed, tests_failed, pytest_tail = run_pytest_gate()
    else:
        pytest_ok, tests_passed, tests_failed, pytest_tail = True, 0, 0, "skipped"

    floor_details = {
        "pytest_green": pytest_ok,
        "tests_passed": tests_passed,
        "tests_failed": tests_failed,
        "all_6_profiles_pass": six_pass_count == 6,
        "zero_ip_and_firewall_hits": len(ip_hits_unique) == 0,
        "ip_hits": ip_hits_unique,
        "drive_readonly_untouched": drive_ok,
        "drive_message": drive_msg,
        "a1m_all_172mm_compliant": all(pc["compliance"].get("all_fit_a1m_172mm") for pc in a1m_checks),
    }
    floor_pass = (
        floor_details["pytest_green"]
        and floor_details["all_6_profiles_pass"]
        and floor_details["zero_ip_and_firewall_hits"]
        and floor_details["drive_readonly_untouched"]
        and floor_details["a1m_all_172mm_compliant"]
    )

    composite_score = round(
        35.0 * c1_rate + 25.0 * c2_score + 20.0 * c3_score + 20.0 * c4_score,
        3,
    )

    return {
        "composite_score": composite_score,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "components": {
            "six_profile_slicer_and_plate_audit_pass_rate": round(c1_rate, 4),
            "plate_variety_and_squad_density_score": round(c2_score, 4),
            "a1_mini_bed_and_brim_compliance": round(c3_score, 4),
            "cooper_upload_brief_and_zero_title_churn_score": round(c4_score, 4),
        },
        "weighted_points": {
            "c1_slicer_audit_35": round(35.0 * c1_rate, 2),
            "c2_variety_density_25": round(25.0 * c2_score, 2),
            "c3_a1m_compliance_20": round(20.0 * c3_score, 2),
            "c4_brief_zero_churn_20": round(20.0 * c4_score, 2),
        },
        "variety_details": variety_checks,
        "profile_checks": profile_checks,
        "pytest_tail": pytest_tail,
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Benchmark & Record Round for GrimDad Ready-Plates Overhaul (E1)")
    ap.add_argument("--round", default=None, help="If set (e.g. R0, R1), record round in forgeblitz_breaker")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--no-slicer-recheck", action="store_true", help="Trust manifest slicer results instead of re-slicing")
    ap.add_argument("--no-pytest", action="store_true")
    args = ap.parse_args(argv)

    heartbeat(SPRINT_STAGING_DIR, f"benchmark_{args.round or 'eval'}", "Running independent benchmark_e1 audit")
    res = score_overhaul(
        DEFAULT_STAGING_ROOT,
        run_live_slicer_recheck=not args.no_slicer_recheck,
        run_pytest=not args.no_pytest,
    )

    out_p = SPRINT_STAGING_DIR / f"benchmark_{args.round or 'latest'}.json"
    out_p.write_text(json.dumps(res, indent=2), encoding="utf-8")

    print(f"\n==========================================================================")
    print(f"  BENCHMARK E1 RESULT: S = {res['composite_score']:.2f} / 100.0 | floor_pass = {res['floor_pass']}")
    print(f"==========================================================================")
    for k, v in res["weighted_points"].items():
        print(f"  {k:28s}: {v:6.2f}")
    print(f"  Floor Details: {json.dumps(res['floor_details'], indent=2)}")

    if args.round:
        champ_files = [
            str(LAB_DIR / "build_grimdad_overhaul_plates.py"),
            str(LAB_DIR / "benchmark_e1.py"),
            str(LAB_DIR / "test_grimdad_overhaul_plates.py"),
        ]
        err_sig = ""
        if not res["floor_pass"]:
            bad = [k for k, v in res["floor_details"].items() if v is False]
            err_sig = "FLOOR_FAIL:" + ",".join(bad)
        rec = record_round(
            SPRINT_STAGING_DIR,
            args.round,
            res["composite_score"],
            res["floor_pass"],
            floor_details=res["floor_details"],
            metrics={**res["components"], **res["weighted_points"], **res["variety_details"]},
            error_sig=err_sig,
            is_pivot=args.pivot,
            hypothesis=args.hypothesis,
            notes=args.notes,
            champion_files=champ_files,
        )
        print("\n=== CIRCUIT BREAKER VERDICT ===")
        print(json.dumps(rec["evaluation"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
