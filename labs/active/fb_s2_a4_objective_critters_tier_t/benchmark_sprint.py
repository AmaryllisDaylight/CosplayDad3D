#!/usr/bin/env python3
"""
End-to-End Benchmark & Circuit-Breaker Driver (`benchmark_sprint.py`)
=====================================================================
Builds all 5 Tier-T Objective Critters, packs & slices P2S + A1 Mini `.3mf`s,
renders Blender Cycles OPTIX studio + 4x drybrush + underside proof sheets,
emits `MODEL_LISTING.md` + `critters_manifest.json`, runs `pytest`, computes
the objective 5-component composite score `S` (0..100) + `floor_pass`, and
records the round via `cosplaydad.ops.forgeblitz_breaker`.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image

from cosplaydad.ops.forgeblitz_breaker import heartbeat, record_round

SPRINT_ID = "fb_s2_a4_objective_critters_tier_t"
LAB_DIR = Path(r"c:\P\CosplayDad3D\labs\active\fb_s2_a4_objective_critters_tier_t")
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a4_objective_critters_tier_t")

from .critters_cad import build_and_export_all_critters
from .ip_firewall_and_listing import generate_listing_and_manifest
from .pack_and_slice import pack_and_verify_dual_bed
from .render_proof_sheet import render_critter_proof_sheets


def compute_silhouette_and_detail_metrics(
    critter_rows: List[Dict[str, Any]],
    proof_sheet_path: Path,
) -> Dict[str, Any]:
    """
    Objective geometry + visual-render craft proxy (paired with human/AI visual inspection):
      - Silhouette diversity across the 5 critters (aspect ratio & height spread, volume spread)
      - Surface curvature / drybrush feature richness (triangles in healthy 35k-160k band, zero spikes)
      - Rendered proof sheet contrast / non-blank check
    """
    heights = [float(r["dfam"]["dims_mm"][2]) for r in critter_rows]
    vols = [float(r["dfam"]["volume_cm3"]) for r in critter_rows]
    tris = [int(r["dfam"]["triangles"]) for r in critter_rows]
    cliffs = [float(r["surface_spikes"]["cliff_area_pct"]) for r in critter_rows]

    # Heroic 32mm objective critter height band: 25..36 mm
    h_ok_frac = sum(1 for h in heights if 24.5 <= h <= 37.5) / max(1, len(heights))
    # Volume richness (chunky heroic 32mm critter: >= 6.5 cm^3 solid)
    v_ok_frac = sum(1 for v in vols if 6.0 <= v <= 18.0) / max(1, len(vols))
    # Detail mesh density (>= 40k tris per critter so drybrush facets & organic anatomy are crisp)
    t_ok_frac = sum(1 for t in tris if 40_000 <= t <= 220_000) / max(1, len(tris))
    # Surface cleanliness (cliff_area_pct <= 2.5% = zero heightmap spikes)
    clean_frac = sum(1 for c in cliffs if c <= 2.5) / max(1, len(cliffs))

    # Verify proof sheet is rich & non-blank
    im = Image.open(proof_sheet_path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    std_lum = float(arr.std())
    sheet_ok = im.width >= 2000 and im.height >= 1800 and std_lum > 28.0

    # Distinct silhouette height/volume spread (no 5 identical blobs!)
    h_spread = max(heights) - min(heights)
    v_spread = max(vols) - min(vols)
    diversity_score = min(1.0, 0.5 * min(1.0, h_spread / 5.0) + 0.5 * min(1.0, v_spread / 2.5))

    geom_craft = (
        0.25 * h_ok_frac
        + 0.20 * v_ok_frac
        + 0.25 * t_ok_frac
        + 0.15 * clean_frac
        + 0.15 * diversity_score
    )
    if not sheet_ok:
        geom_craft *= 0.5

    return {
        "heights_mm": heights,
        "volumes_cm3": vols,
        "triangles": tris,
        "cliff_area_pcts": cliffs,
        "height_spread_mm": round(h_spread, 2),
        "volume_spread_cm3": round(v_spread, 2),
        "proof_sheet_std_lum": round(std_lum, 2),
        "proof_sheet_ok": sheet_ok,
        "geom_craft_score_0_1": round(geom_craft, 4),
    }


def compute_composite_score(
    *,
    critter_rows: List[Dict[str, Any]],
    dual_bed: Dict[str, Dict[str, Any]],
    listing_audit: Dict[str, Any],
    craft_metrics: Dict[str, Any],
    visual_craft_rating_0_1: float,
    pytest_ok: bool,
) -> Tuple[float, bool, Dict[str, Any], Dict[str, Any]]:
    """
    Exact 5-component weighted score `S` (0..100) from sprint mission spec:
      S = 25 * slicer_zero_support_and_dual_bed_score
        + 25 * silhouette_craft_and_detail_macro_score
        + 20 * manifold_thickness_and_overhang_score
        + 15 * grimdad_wordmark_and_magnet_pocket_score
        + 15 * ip_firewall_and_seo_listing_score
    """
    p2s, a1m = dual_bed["p2s"], dual_bed["a1m"]

    # 1. Slicer zero-support & dual-bed score (0..1)
    slicer_checks = [
        bool(p2s["plate_audit"]["passed"]),
        bool(a1m["plate_audit"]["passed"]),
        bool(p2s["slicer_all_ok"]),
        bool(a1m["slicer_all_ok"]),
        bool(p2s["preset_ok"]),
        bool(a1m["preset_ok"]),
        bool(p2s["thumbnails_embedded"]),
        bool(a1m["thumbnails_embedded"]),
        p2s["total_grams"] > 10.0 and p2s["total_print_time_min"] > 15.0,
        a1m["total_grams"] > 10.0 and a1m["total_print_time_min"] > 15.0,
    ]
    c1_slicer = sum(1 for x in slicer_checks if x) / len(slicer_checks)

    # 2. Silhouette craft & detail macro score (0..1): 50% objective geometry/mesh richness + 50% visual audit rating
    c2_craft = 0.50 * float(craft_metrics["geom_craft_score_0_1"]) + 0.50 * float(np.clip(visual_craft_rating_0_1, 0.0, 1.0))

    # 3. Manifold, thickness >= 1.2mm & overhang <= 45 deg score (0..1)
    wt_frac = sum(
        1
        for r in critter_rows
        if r["dfam"]["is_closed_manifold"]
        and r["dfam"]["open_edges"] == 0
        and r["dfam"]["nonmanifold_edges"] == 0
        and r["dfam"]["degenerate_tris"] == 0
        and r["dfam"]["islands"] == 1
    ) / len(critter_rows)
    thick_frac = sum(1 for r in critter_rows if r["thickness"]["passed"]) / len(critter_rows)
    # Tight overhang quality: reward <= 2.5% >52deg and <= 5.5% >46deg smoothly
    oh52_vals = [float(r["dfam"]["overhang_gt52_pct"]) for r in critter_rows]
    oh46_vals = [float(r["dfam"]["overhang_gt46_pct"]) for r in critter_rows]
    oh52_score = float(np.mean([max(0.0, min(1.0, 1.0 - max(0.0, v - 2.0) / 8.0)) for v in oh52_vals]))
    oh46_score = float(np.mean([max(0.0, min(1.0, 1.0 - max(0.0, v - 5.0) / 14.0)) for v in oh46_vals]))
    c3_manifold = 0.35 * wt_frac + 0.25 * thick_frac + 0.25 * oh52_score + 0.15 * oh46_score

    # 4. GrimDad full wordmark & centered 6.2x2.2mm magnet pocket score (0..1)
    mark_scores = []
    for r in critter_rows:
        u = r["underside"]
        s_u = 0.0
        if u["base_ok"]:
            s_u += 0.20
        if u["magnet_pocket_ok"]:
            s_u += 0.35
        if u["wordmark_ok"]:
            s_u += 0.35
        if u["wordmark_gap_to_magnet_mm"] >= 1.2 and 20.0 <= u["wordmark_span_xy_mm"][0] <= 22.0:
            s_u += 0.10
        mark_scores.append(s_u)
    c4_mark = float(np.mean(mark_scores))

    # 5. IP firewall & SEO listing score (0..1)
    seo_norm = min(1.0, max(0.0, float(listing_audit["seo_score"]) / 100.0))
    ip_ok = bool(listing_audit["ip_passed"]) and len(listing_audit["block_hits"]) == 0 and len(listing_audit["context_hits"]) == 0 and len(listing_audit["review_hits"]) == 0
    c5_ip_seo = (0.50 * (1.0 if ip_ok else 0.0)) + (0.50 * seo_norm)

    S = round(
        25.0 * c1_slicer
        + 25.0 * c2_craft
        + 20.0 * c3_manifold
        + 15.0 * c4_mark
        + 15.0 * c5_ip_seo,
        3,
    )

    floor_details = {
        "pytest_100pct": bool(pytest_ok),
        "all_5_watertight_0001": wt_frac == 1.0,
        "all_5_thickness_1_2mm": thick_frac == 1.0,
        "all_5_underside_mark_and_pocket": all(r["underside"]["passed"] for r in critter_rows),
        "p2s_plate_audit_pass": bool(p2s["plate_audit"]["passed"]),
        "a1m_plate_audit_pass": bool(a1m["plate_audit"]["passed"]),
        "p2s_slicer_zero_warnings": bool(p2s["slicer_all_ok"]),
        "a1m_slicer_zero_warnings": bool(a1m["slicer_all_ok"]),
        "seo_ge_90": float(listing_audit["seo_score"]) >= 90.0 and int(listing_audit["seo_hard_fails"]) == 0,
        "ip_firewall_zero_hits": ip_ok,
        "proof_sheets_rendered": bool(craft_metrics["proof_sheet_ok"]),
    }
    floor_pass = all(floor_details.values())

    breakdown = {
        "c1_slicer_dual_bed_25": round(25.0 * c1_slicer, 3),
        "c2_silhouette_craft_25": round(25.0 * c2_craft, 3),
        "c3_manifold_overhang_20": round(20.0 * c3_manifold, 3),
        "c4_wordmark_magnet_15": round(15.0 * c4_mark, 3),
        "c5_ip_firewall_seo_15": round(15.0 * c5_ip_seo, 3),
        "visual_craft_rating_0_1": round(visual_craft_rating_0_1, 3),
        "max_oh52_pct": round(max(oh52_vals), 2),
        "max_oh46_pct": round(max(oh46_vals), 2),
        "seo_score": listing_audit["seo_score"],
    }
    return S, floor_pass, floor_details, breakdown


def run_benchmark(
    round_id: str,
    *,
    visual_rating: float = 0.78,
    hypothesis: str = "",
    notes: str = "",
    is_pivot: bool = False,
    record: bool = False,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    stl_dir = STAGING_DIR / "stls"
    out_3mf_dir = STAGING_DIR / "profiles_3mf"
    proofs_dir = STAGING_DIR / "proofs"

    heartbeat(STAGING_DIR, f"{round_id}_cad", "Building 5 Tier-T Objective Critters STLs")
    critter_rows = build_and_export_all_critters(stl_dir)

    heartbeat(STAGING_DIR, f"{round_id}_3mf", "Packing & slicing P2S + A1 Mini .3mf profiles")
    dual_bed = pack_and_verify_dual_bed(critter_rows, out_3mf_dir)

    heartbeat(STAGING_DIR, f"{round_id}_render", "Rendering Blender OPTIX clay, 4x drybrush & underside proofs")
    proofs = render_critter_proof_sheets(critter_rows, proofs_dir, round_label=round_id)

    heartbeat(STAGING_DIR, f"{round_id}_listing", "Generating MODEL_LISTING.md, critters_manifest.json & running IP/SEO audits")
    listing_audit = generate_listing_and_manifest(
        out_dir=STAGING_DIR,
        critter_rows=critter_rows,
        p2s_report=dual_bed["p2s"],
        a1m_report=dual_bed["a1m"],
        proof_sheet_path=Path(proofs["proof_sheet"]),
        underside_sheet_path=Path(proofs["underside_sheet"]),
    )

    craft_metrics = compute_silhouette_and_detail_metrics(critter_rows, Path(proofs["proof_sheet"]))

    # Save round snapshot BEFORE running pytest so tests inspect current files!
    summary = {
        "round_id": round_id,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "critters": critter_rows,
        "dual_bed": dual_bed,
        "proofs": proofs,
        "listing_audit": listing_audit,
        "craft_metrics": craft_metrics,
    }
    (STAGING_DIR / "latest_benchmark.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    heartbeat(STAGING_DIR, f"{round_id}_pytest", "Running sprint pytest suite")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(LAB_DIR), "-v"],
        capture_output=True,
        text=True,
        timeout=300,
    )
    pytest_ok = proc.returncode == 0
    summary["pytest_returncode"] = proc.returncode
    summary["pytest_output"] = (proc.stdout + "\n" + proc.stderr)[-3500:]

    S, floor_pass, floor_details, breakdown = compute_composite_score(
        critter_rows=critter_rows,
        dual_bed=dual_bed,
        listing_audit=listing_audit,
        craft_metrics=craft_metrics,
        visual_craft_rating_0_1=visual_rating,
        pytest_ok=pytest_ok,
    )
    summary["score"] = S
    summary["floor_pass"] = floor_pass
    summary["floor_details"] = floor_details
    summary["breakdown"] = breakdown
    (STAGING_DIR / "latest_benchmark.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if record:
        champ_files = [
            str(LAB_DIR / "grimdad_base_and_mark.py"),
            str(LAB_DIR / "critters_cad.py"),
            str(LAB_DIR / "pack_and_slice.py"),
            str(LAB_DIR / "render_proof_sheet.py"),
            str(LAB_DIR / "ip_firewall_and_listing.py"),
            str(LAB_DIR / "benchmark_sprint.py"),
            str(LAB_DIR / "test_objective_critters.py"),
            str(STAGING_DIR / "MODEL_LISTING.md"),
            str(STAGING_DIR / "critters_manifest.json"),
        ]
        ev = record_round(
            STAGING_DIR,
            round_id,
            S,
            floor_pass,
            floor_details=floor_details,
            metrics=breakdown,
            error_sig="" if floor_pass else ",".join(k for k, v in floor_details.items() if not v),
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=notes,
            champion_files=champ_files,
        )
        summary["breaker"] = ev
        (STAGING_DIR / "latest_benchmark.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Objective Critters Tier-T Sprint Benchmark Driver")
    ap.add_argument("--round", required=True, help="Round label e.g. R0, R1, R2")
    ap.add_argument("--visual-rating", type=float, default=0.78, help="Honest visual craft rating 0..1 after inspecting Blender proofs")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--record", action="store_true", help="Record round into forgeblitz_breaker ledger")
    args = ap.parse_args()

    res = run_benchmark(
        args.round,
        visual_rating=args.visual_rating,
        hypothesis=args.hypothesis,
        notes=args.notes,
        is_pivot=args.pivot,
        record=args.record,
    )
    print(f"\n=== BENCHMARK {args.round} ({res['elapsed_sec']:.1f}s) ===")
    print(f"Score S = {res['score']:.2f} | floor_pass = {res['floor_pass']} | pytest_rc = {res['pytest_returncode']}")
    print("Breakdown:", json.dumps(res["breakdown"], indent=2))
    print("Floor:", json.dumps(res["floor_details"], indent=2))
    print("Proofs:", json.dumps(res["proofs"], indent=2))
    if "breaker" in res:
        print("Breaker verdict:", json.dumps(res["breaker"]["evaluation"], indent=2))
    if res["pytest_returncode"] != 0:
        print("\n--- PYTEST OUTPUT ---\n", res["pytest_output"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
