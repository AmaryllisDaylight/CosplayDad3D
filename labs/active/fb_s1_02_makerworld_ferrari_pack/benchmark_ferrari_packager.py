#!/usr/bin/env python3
"""
Benchmark Harness for `ferrari_release_packager.py` (`fb_s1_02_makerworld_ferrari_pack`)
========================================================================================
Runs real end-to-end staged packaging across all 3 read-only Google Drive benchmarks:
  1. MW_307 Miss Fortune Broken Covenant Prestige Pistol (multi-part .3mf prop kit)
  2. MW_304B Horned Jester Cosplay Mask (wearable mask STL + real photo + P2S .3mf)
  3. MW_501_S01 Hollow Lightning Tree Stump (GrimDad terrain scatter STL -> native P2S + A1M + 8.8% lockup)
  + Bonus real-folder verification: MW_501 full 10pc GrimDad scatter pack (full Stage-2 READY audit)

Strictly writes ONLY inside:
  `c:\P\CosplayDad3D\_local_blitz_staging\fb_s1_02_makerworld_ferrari_pack`
and verifies cryptographic before/after snapshots of all Drive benchmark directories
to prove Google Drive remained 100% untouched.

Computes exact objective 4-pillar score `S` (0-100) + `floor_pass` and composes ONE
compact `<= 1600px` combined proof sheet for visual inspection.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[3]
LAB_DIR = Path(__file__).resolve().parent
STAGING_ROOT = REPO_ROOT / "_local_blitz_staging" / "fb_s1_02_makerworld_ferrari_pack"
SUPERVISOR_DIR = REPO_ROOT / "labs" / "active" / "sprint_supervisor"

if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))
if str(SUPERVISOR_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISOR_DIR))

import circuit_breaker  # noqa: E402
import ferrari_release_packager as frp  # noqa: E402
from cosplaydad.media import cover_style_engine as cse  # noqa: E402


# Read-only Drive benchmark sources
DRIVE_MODELS = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models")
MW_307_DIR = DRIVE_MODELS / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol"
MW_307_3MF = MW_307_DIR / "06_Bambu_3MF_Profile" / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf"

MW_304B_DIR = DRIVE_MODELS / "MW_304B_Jester_Mask_Only"
MW_304B_STL = MW_304B_DIR / "05_Final_STL_Under500k" / "01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl"
MW_304B_HERO = MW_304B_DIR / "07_Real_Print_Photos" / "01_EmberStage_HERO_0deg_painted_sculpted_3_4_4x3_2400x1800.jpg"

MW_501_DIR = DRIVE_MODELS / "MW_501_Wilds_And_Trench_10pc_Scatter_Pack"
MW_501_S01_STL = MW_501_DIR / "05_Final_STL_Under500k" / "MW_501_S01_hollow_lightning_tree_stump.stl"
MW_501_S01_PHOTO = MW_501_DIR / "07_Real_Print_Photos" / "MW_501_Piece_S01_Hollow_Lightning_Tree_Stump.jpg"


def snapshot_drive_dirs(dirs: List[Path]) -> str:
    """Compute a deterministic SHA-256 fingerprint of all files (relative path, size, mtime_ns) in Drive dirs."""
    h = hashlib.sha256()
    for d in sorted(dirs):
        h.update(f"DIR:{d}\n".encode("utf-8"))
        if not d.is_dir():
            h.update(b"MISSING\n")
            continue
        for f in sorted(d.rglob("*")):
            if f.is_file():
                st = f.stat()
                rel = str(f.relative_to(d))
                h.update(f"{rel}|{st.st_size}|{st.st_mtime_ns}\n".encode("utf-8"))
    return h.hexdigest()


def build_combined_proof_sheet(
    bench_results: Dict[str, frp.FerrariReleaseResult],
    out_path: Path,
    round_id: str,
    score_summary: Dict[str, Any],
) -> Path:
    """Stitch individual benchmark proof sheets into ONE compact <=1600px master visual proof."""
    W = 1560
    pad = 18
    hdr_h = 84
    panels: List[Tuple[str, Image.Image]] = []
    for key, res in bench_results.items():
        if res.proof_sheet_path and Path(res.proof_sheet_path).is_file():
            im = Image.open(res.proof_sheet_path).convert("RGB")
            target_w = W - 2 * pad
            sc = target_w / float(im.width)
            resized = im.resize((target_w, int(round(im.height * sc))), Image.Resampling.LANCZOS)
            panels.append((key, resized))

    total_h = hdr_h + pad + sum(im.height + pad for _, im in panels)
    canvas = Image.new("RGB", (W, max(200, total_h)), (8, 11, 17))
    d = ImageDraw.Draw(canvas)
    f_hdr = cse.load_din(28, 700, 86)
    f_sub = cse.load_din(17, 600, 88)

    d.rectangle([0, 0, W, hdr_h], fill=(16, 22, 34))
    d.text((pad, 12), f"FERRARI RELEASE PACKAGER — MASTER PROOF ({round_id})", font=f_hdr, fill=(248, 251, 255))
    sub = (
        f"SCORE S={score_summary['score']:.2f}/100  |  FLOOR={score_summary['floor_pass']}  |  "
        f"P1_3MF={score_summary['pillars']['dual_printer_3mf_and_slicer_score']:.3f}  "
        f"P2_EXPL={score_summary['pillars']['exploded_diagram_and_mp4_reel_score']:.3f}  "
        f"P3_COV={score_summary['pillars']['wearable_v2_and_grimdad_cover_quality']:.3f}  "
        f"P4_AUD={score_summary['pillars']['end_to_end_audit_v2_and_resilience_score']:.3f}"
    )
    d.text((pad, 50), sub, font=f_sub, fill=(103, 232, 249))

    y = hdr_h + pad
    for _key, im in panels:
        canvas.paste(im, (pad, y))
        y += im.height + pad

    # Cap width strictly <= 1600px and height reasonable for fast single read_file visual audit
    if canvas.width > 1600:
        sc = 1600.0 / canvas.width
        canvas = canvas.resize((1600, int(round(canvas.height * sc))), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=88, optimize=True)
    return out_path


def compute_objective_score(
    results: Dict[str, frp.FerrariReleaseResult],
    drive_untouched: bool,
    pytest_passed: bool,
) -> Dict[str, Any]:
    """
    Strict, honest 4-pillar objective scoring formula:
      S = 25 * P1 (dual_printer_3mf_and_slicer_score)
        + 25 * P2 (exploded_diagram_and_mp4_reel_score)
        + 25 * P3 (wearable_v2_and_grimdad_cover_quality)
        + 25 * P4 (end_to_end_audit_v2_and_resilience_score)
    """
    r307 = results["mw307_pistol"]
    r304 = results["mw304b_mask"]
    r501s = results["mw501_s01_stump"]
    r501f = results["mw501_full_pack"]

    # --- Pillar 1: Dual-Printer .3mf & Slicer Score (0..1) ---
    p1_checks: Dict[str, float] = {}
    # MW_307 P2S verified + 0 unused slots + explicit A1M skip
    dp307 = r307.dual_printer
    p1_checks["mw307_p2s_qa"] = 1.0 if (dp307.get("has_p2s") and dp307.get("all_profiles_passed")) else 0.0
    p1_checks["mw307_a1m_skip_reason"] = 1.0 if dp307.get("a1m_status") == "A1M_SKIPPED_MONOLITH_TOO_LARGE" else 0.0
    p1_checks["mw307_zero_unused_slots"] = 1.0 if all(len(p.get("unused_filament_slots", [1])) == 0 for p in dp307.get("profiles", [])) else 0.0
    # MW_304B P2S verified + 0 unused slots + explicit A1M skip
    dp304 = r304.dual_printer
    p1_checks["mw304b_p2s_qa"] = 1.0 if (dp304.get("has_p2s") and dp304.get("all_profiles_passed")) else 0.0
    p1_checks["mw304b_a1m_skip_reason"] = 1.0 if dp304.get("a1m_status") == "A1M_SKIPPED_MONOLITH_TOO_LARGE" else 0.0
    p1_checks["mw304b_zero_unused_slots"] = 1.0 if all(len(p.get("unused_filament_slots", [1])) == 0 for p in dp304.get("profiles", [])) else 0.0
    # MW_501_S01 BOTH native P2S + native A1M generated & verified with Bambu CLI 0 warnings!
    dp501s = r501s.dual_printer
    p1_checks["mw501s_has_p2s"] = 1.0 if dp501s.get("has_p2s") else 0.0
    p1_checks["mw501s_has_native_a1m"] = 1.0 if (
        dp501s.get("has_a1m")
        and dp501s.get("a1m_status") == "A1M_GENERATED_NATIVE"
        and any("@BBL A1M" in str(p.get("print_settings_id", "")) for p in dp501s.get("profiles", []))
    ) else 0.0
    p1_checks["mw501s_slicer_zero_warn"] = 1.0 if (
        dp501s.get("all_profiles_passed")
        and all(p.get("slicer_qa", {}).get("checked") and p.get("slicer_qa", {}).get("ok") for p in dp501s.get("profiles", []))
    ) else 0.0
    p1_checks["mw501s_zero_unused_slots"] = 1.0 if all(len(p.get("unused_filament_slots", [1])) == 0 for p in dp501s.get("profiles", [])) else 0.0
    p1_score = sum(p1_checks.values()) / max(1, len(p1_checks))

    # --- Pillar 2: Exploded Diagram & MP4 Reel Score (0..1) ---
    p2_checks: Dict[str, float] = {}
    ex307 = r307.exploded_reel
    dims307 = ex307.get("dimensions", {})
    rp307 = ex307.get("reel_probe") or {}
    p2_checks["mw307_exploded_ran"] = 1.0 if ex307.get("ran") else 0.0
    p2_checks["mw307_web_4x3_2400x1800"] = 1.0 if dims307.get("makerworld_exploded_web_4x3") == [2400, 1800] else 0.0
    p2_checks["mw307_cutaway_4x3_2400x1800"] = 1.0 if dims307.get("makerworld_cutaway_4x3") == [2400, 1800] else 0.0
    p2_checks["mw307_reel_poster_1080x1920"] = 1.0 if dims307.get("instagram_reel_poster_9x16") == [1080, 1920] else 0.0
    p2_checks["mw307_mp4_ffprobe_valid"] = 1.0 if bool(rp307.get("valid")) else 0.0
    p2_checks["mw307_routed_mw_and_ig"] = 1.0 if (
        "MakerWorld_Ready" in str(ex307.get("outputs", {}).get("makerworld_exploded_web_4x3", ""))
        and "Instagram_Ready" in str(ex307.get("outputs", {}).get("instagram_reel_mp4", ""))
    ) else 0.0
    wc_m = ex307.get("web_callout_metrics", {})
    p2_checks["mw307_zero_callout_clashes"] = 1.0 if (
        ex307.get("ran")
        and wc_m.get("badge_overlaps", 1) == 0
        and wc_m.get("leader_crossings", 1) == 0
    ) else 0.0
    lm = ex307.get("layout_metrics", {})
    p2_checks["mw307_zero_3d_overlap"] = 1.0 if (
        ex307.get("ran")
        and lm.get("pairs_3d_overlap", 1) == 0
        and lm.get("pairs_2d_overlap", 1) == 0
    ) else 0.0
    p2_checks["single_part_clean_skip"] = 1.0 if (
        r304.exploded_reel.get("status") == "EXPLODED_SKIPPED_SINGLE_PART"
        and r501s.exploded_reel.get("status") == "EXPLODED_SKIPPED_SINGLE_PART"
    ) else 0.0
    p2_score = sum(p2_checks.values()) / max(1, len(p2_checks))

    # --- Pillar 3: Wearable v2 & GrimDad Cover Quality (0..1) ---
    p3_checks: Dict[str, float] = {}
    all_dims_ok = all(
        r.covers.get("web_size") == [2400, 1800] and r.covers.get("app_size") == [1800, 2400]
        for r in results.values()
    )
    p3_checks["all_exact_cover_dims"] = 1.0 if all_dims_ok else 0.0
    # MW_304B Wearable Cover v2
    c304 = r304.covers
    wr304 = c304.get("wearable_report", {})
    p3_checks["mw304b_wearable_v2_route"] = 1.0 if (c304.get("route") == "wearable_cover_v2" and wr304.get("floor_pass")) else 0.0
    p3_checks["mw304b_hero_75_85"] = 1.0 if (
        74.5 <= float(wr304.get("web_hero_height_pct", 0)) <= 85.5
        and 74.5 <= float(wr304.get("app_hero_height_pct", 0)) <= 85.5
        and not wr304.get("edge_clipping", True)
    ) else 0.0
    p3_checks["mw304b_framing_score"] = float(wr304.get("combined_framing_score", 0.0))
    # MW_501_S01 & MW_501 Full GrimDad 8.8% Blue-Only Lockup
    for tag_k, r_gd in (("mw501s", r501s), ("mw501f", r501f)):
        cgd = r_gd.covers
        ow = cgd.get("optical_web", {})
        oa = cgd.get("optical_app", {})
        p3_checks[f"{tag_k}_grimdad_route"] = 1.0 if cgd.get("route") == "grimdad_lockup" else 0.0
        gd_blue_ok = (
            ow.get("bl_warm_pct", 99) <= 0.8 and oa.get("bl_warm_pct", 99) <= 0.8
            and ow.get("bl_blue_pct", 0) >= 5.0 and oa.get("bl_blue_pct", 0) >= 8.0
            and 0.062 <= ow.get("bl_lockup_h_frac", 0) <= 0.108
            and 0.062 <= oa.get("bl_lockup_h_frac", 0) <= 0.108
        )
        p3_checks[f"{tag_k}_grimdad_blue_8_8"] = 1.0 if gd_blue_ok else 0.0
        hero_ok_gd = (0.68 <= ow.get("hero_h_frac", 0) <= 0.92) and (0.68 <= oa.get("hero_h_frac", 0) <= 0.92)
        p3_checks[f"{tag_k}_hero_framing"] = 1.0 if hero_ok_gd else 0.5 if (ow.get("hero_h_frac", 0) >= 0.55) else 0.0
    # MW_307 honest CAD cover + 120px readability
    c307 = r307.covers
    ow307 = c307.get("optical_web", {})
    p3_checks["mw307_honest_cad_cover"] = 1.0 if (
        c307.get("labeled_3d_cad_preview") is True
        and ow307.get("th120_std", 0) >= 18.0
        and ow307.get("th120_sharp", 0) >= 40.0
    ) else 0.0
    # Compact <=1600px proof sheets generated for all
    proofs_ok = all(
        r.proof_sheet_path and Path(r.proof_sheet_path).is_file() and Image.open(r.proof_sheet_path).width <= 1600
        for r in results.values()
    )
    p3_checks["compact_proof_sheets"] = 1.0 if proofs_ok else 0.0
    p3_score = sum(p3_checks.values()) / max(1, len(p3_checks))

    # --- Pillar 4: End-to-End Audit v2 & Resilience Score (0..1) ---
    p4_checks: Dict[str, float] = {}
    p4_checks["mw304b_audit_v2_ready"] = 1.0 if (
        r304.audit_v2.get("verdict") == "READY"
        and r304.audit_v2.get("fail_count") == 0
    ) else 0.0
    p4_checks["mw304b_zero_warns"] = 1.0 if r304.audit_v2.get("warn_count", 9) == 0 else 0.5
    p4_checks["mw501f_audit_v2_ready"] = 1.0 if (
        r501f.audit_v2.get("verdict") == "READY"
        and r501f.audit_v2.get("fail_count") == 0
    ) else 0.0
    p4_checks["mw501f_zero_warns"] = 1.0 if r501f.audit_v2.get("warn_count", 9) == 0 else 0.5
    p4_checks["mw307_zero_non_photo_fails"] = 1.0 if r307.audit_v2.get("non_photo_fail_count", 9) == 0 else 0.0
    p4_checks["mw501s_zero_non_photo_fails"] = 1.0 if r501s.audit_v2.get("non_photo_fail_count", 9) == 0 else 0.0
    # SEO quality average (normalized)
    seo_scores = [float(r.seo.get("score_0_100", 0)) for r in results.values()]
    seo_hard_ok = all(len(r.seo.get("hard_fails", [])) == 0 and r.seo.get("tag_count") == 10 and r.seo.get("final_title_len", 99) <= 50 for r in results.values())
    p4_checks["seo_contracts_and_quality"] = (sum(seo_scores) / (100.0 * len(seo_scores))) if seo_hard_ok else 0.0
    # Guardrails & Manifest integrity
    gr_ok = all(
        r.guardrails.get("exclusive_model_program") == "OFF"
        and r.guardrails.get("boost_title_locked") == "Boost Me"
        and r.guardrails.get("velvetcaliper_firewall") is True
        and r.guardrails.get("exact_10_tags") is True
        and Path(r.manifest_path).is_file()
        for r in results.values()
    )
    p4_checks["guardrails_and_manifests"] = 1.0 if gr_ok else 0.0
    p4_checks["drive_untouched"] = 1.0 if drive_untouched else 0.0
    p4_checks["pytest_green"] = 1.0 if pytest_passed else 0.0
    p4_score = sum(p4_checks.values()) / max(1, len(p4_checks))

    total_S = round(25.0 * (p1_score + p2_score + p3_score + p4_score), 3)

    # Hard floor gates
    mp4_valid = bool((r307.exploded_reel.get("reel_probe") or {}).get("valid"))
    zero_manifest_errors = (
        r304.audit_v2.get("fail_count") == 0
        and r501f.audit_v2.get("fail_count") == 0
        and r307.audit_v2.get("non_photo_fail_count") == 0
        and r501s.audit_v2.get("non_photo_fail_count") == 0
    )
    floor_details = {
        "pytest_100pct_green": pytest_passed,
        "drive_100pct_untouched": drive_untouched,
        "mp4_ffprobe_valid": mp4_valid,
        "exact_cover_dims_2400x1800_and_1800x2400": all_dims_ok,
        "zero_audit_v2_manifest_errors": zero_manifest_errors,
    }
    floor_pass = all(floor_details.values())

    return {
        "score": total_S,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "pillars": {
            "dual_printer_3mf_and_slicer_score": round(p1_score, 4),
            "exploded_diagram_and_mp4_reel_score": round(p2_score, 4),
            "wearable_v2_and_grimdad_cover_quality": round(p3_score, 4),
            "end_to_end_audit_v2_and_resilience_score": round(p4_score, 4),
        },
        "pillar_breakdown": {
            "P1_dual_printer": p1_checks,
            "P2_exploded_reel": p2_checks,
            "P3_covers": p3_checks,
            "P4_audit_resilience": p4_checks,
        },
    }


def run_benchmark(round_id: str, record: bool = False, hypothesis: str = "", is_pivot: bool = False) -> Dict[str, Any]:
    t0 = time.perf_counter()
    run_dir = STAGING_ROOT / f"bench_{round_id}"
    if run_dir.exists():
        shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True, exist_ok=True)

    hb = lambda stage, msg: circuit_breaker.heartbeat(STAGING_ROOT, f"{round_id}:{stage}", msg)
    hb("start", f"Starting benchmark {round_id}")

    drive_dirs = [MW_307_DIR, MW_304B_DIR, MW_501_DIR]
    snap_before = snapshot_drive_dirs(drive_dirs)

    results: Dict[str, frp.FerrariReleaseResult] = {}

    # 1. MW_307 Multi-Part Prop Kit (Exploded Diagram + Cutaway + MP4 Reel + P2S QA + A1M Skip)
    hb("mw307", "Packaging MW_307 multi-part prop kit")
    results["mw307_pistol"] = frp.package_model_ferrari(
        frp.FerrariPackageSpec(
            source_folder=MW_307_DIR,
            model_id="MW_307",
            package_name="MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol",
            tmf_paths=[MW_307_3MF],
            title="Gothic Flintlock Cosplay Pistol - Keyed Kit",
            subtitle="4-PART KEYED COSPLAY PROP • 256MM BED",
            badge_text="COSPLAY WEAPON KIT",
            cover_category="cosplay_props",
            category="Props & Cosplays > Cosplay Weapons",
            tags=[
                "cosplay pistol", "cosplay weapon", "flintlock pistol", "gothic prop",
                "costume prop", "cosplay prop", "keyed assembly", "no ams",
                "fantasy cosplay", "convention",
            ],
            still_samples=24,
            heartbeat_cb=hb,
        ),
        run_dir,
    )

    # 2. MW_304B Wearable Mask (Wearable Cover v2 + Boost Repair + Unused Slot Prune + A1M Skip + Audit v2 READY)
    hb("mw304b", "Packaging MW_304B wearable mask")
    results["mw304b_mask"] = frp.package_model_ferrari(
        frp.FerrariPackageSpec(
            source_folder=MW_304B_DIR,
            model_id="MW_304B",
            package_name="MW_304B_Jester_Mask_Only",
            stl_paths=[MW_304B_STL],
            real_photo_paths=[MW_304B_HERO],
            wearable_type="mask",
            wearable_samples=32,
            heartbeat_cb=hb,
        ),
        run_dir,
    )

    # 3. MW_501_S01 GrimDad Terrain Scatter Piece (Compile BOTH native P2S & A1M .3mf + GrimDad 8.8% lockup)
    hb("mw501_s01", "Packaging MW_501_S01 GrimDad scatter piece (dual-printer P2S + A1M)")
    results["mw501_s01_stump"] = frp.package_model_ferrari(
        frp.FerrariPackageSpec(
            source_folder=None,
            model_id="MW_501",
            package_name="MW_501_S01_Hollow_Lightning_Tree_Stump",
            stl_paths=[MW_501_S01_STL],
            real_photo_paths=[MW_501_S01_PHOTO],
            is_grimdad=True,
            title="Hollow Tree Stump Scatter Terrain 28mm | GrimDad",
            category="Miniatures > Architecture",
            tags=[
                "tabletop terrain", "scatter terrain", "wargaming scenery", "tree stump",
                "28mm terrain", "32mm terrain", "support free", "grimdark",
                "tabletop gaming", "grimdad",
            ],
            filament_name="Bambu PLA Tough+",
            filament_color="Matte Gray",
            top_k_orient=2,
            heartbeat_cb=hb,
        ),
        run_dir,
    )

    # 4. MW_501 Full GrimDad Scatter Pack Folder (Verify full 10pc GrimDad Stage-2 READY with Boost repair + lockup!)
    hb("mw501_full", "Packaging MW_501 full GrimDad scatter pack (Stage-2 READY check)")
    results["mw501_full_pack"] = frp.package_model_ferrari(
        frp.FerrariPackageSpec(
            source_folder=MW_501_DIR,
            model_id="MW_501",
            package_name="MW_501_Wilds_And_Trench_10pc_Scatter_Pack",
            is_grimdad=True,
            enable_exploded_reel=False,  # 10 independent scatter pieces, not an assembly
            heartbeat_cb=hb,
        ),
        run_dir,
    )

    snap_after = snapshot_drive_dirs(drive_dirs)
    drive_untouched = (snap_before == snap_after)

    # Update `latest` symlink/pointer JSON for pytest integration checks
    latest_meta = {
        "round_id": round_id,
        "run_dir": str(run_dir),
        "drive_untouched": drive_untouched,
        "manifests": {k: r.manifest_path for k, r in results.items()},
    }
    (STAGING_ROOT / "latest_benchmark.json").write_text(json.dumps(latest_meta, indent=2), encoding="utf-8")

    # Run pytest against the lab test suite
    hb("pytest", f"Running pytest on {LAB_DIR}")
    pt = subprocess.run(
        [sys.executable, "-m", "pytest", str(LAB_DIR), "-q"],
        capture_output=True, text=True, timeout=180,
    )
    pytest_passed = (pt.returncode == 0)

    score_summary = compute_objective_score(results, drive_untouched, pytest_passed)
    score_summary["round_id"] = round_id
    score_summary["elapsed_sec"] = round(time.perf_counter() - t0, 2)
    score_summary["pytest_returncode"] = pt.returncode
    score_summary["pytest_tail"] = (pt.stdout + "\n" + pt.stderr).strip()[-800:]

    # Compose ONE compact <=1600px combined master proof sheet
    master_proof = build_combined_proof_sheet(
        results,
        run_dir / f"master_proof_{round_id}.jpg",
        round_id,
        score_summary,
    )
    score_summary["master_proof_sheet"] = str(master_proof)
    score_summary["manifests"] = {k: r.manifest_path for k, r in results.items()}
    (run_dir / "benchmark_summary.json").write_text(json.dumps(score_summary, indent=2), encoding="utf-8")

    if record:
        rec = circuit_breaker.record_round(
            STAGING_ROOT,
            round_id=round_id,
            score=score_summary["score"],
            floor_pass=score_summary["floor_pass"],
            floor_details=score_summary["floor_details"],
            metrics=score_summary["pillars"],
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=f"S={score_summary['score']:.2f}, floor={score_summary['floor_pass']}, elapsed={score_summary['elapsed_sec']}s",
            champion_files=[
                str(LAB_DIR / "ferrari_release_packager.py"),
                str(LAB_DIR / "benchmark_ferrari_packager.py"),
                str(LAB_DIR / "test_ferrari_release_packager.py"),
            ],
        )
        score_summary["circuit_breaker"] = rec

    return score_summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark Ferrari Release Packager across 3 Drive benchmarks")
    ap.add_argument("--round", default="R0")
    ap.add_argument("--record", action="store_true", help="Record round to circuit_breaker.py")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--hypothesis", default="Baseline unified Ferrari Release Packager Bridge")
    args = ap.parse_args()

    out = run_benchmark(args.round, record=args.record, hypothesis=args.hypothesis, is_pivot=args.pivot)
    print(json.dumps(out, indent=2))
    return 0 if out["floor_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
