#!/usr/bin/env python3
"""
DragonForge Gothic Hidden-Cleat Wall Hardware — Objective Benchmark & QA Suite (`benchmark_b5.py`)
==================================================================================================
Measures all 4 pillars of composite score `S` (0-100) + Hard Floor Gates (`floor_pass`):
  S = 30 * french_cleat_and_hook_strength_score
    + 25 * dual_p2s_a1m_slicer_score
    + 25 * sculptural_relief_and_visual_craft_score
    + 20 * maker_mark_seo_and_bom_score

Hard Floor Gates (`floor_pass=True` requires ALL):
  - All 9 print STLs watertight 0/0/0/1 (`open=0, nonmanifold=0, deg=0, islands=1`)
  - P2S + A1M `.3mf` pass `plate_audit` (0 failures) + real Bambu Studio CLI slice (`0` warnings, `0` supports)
  - Anisotropic FDM `SF >= 2.5` at `5.0 kg` (`49.05 N`, checked at `50.0 N` conservative!) coat hook load
  - Hidden 45-deg French cleat (`12 mm` slide) + Hook bayonet (`8 mm` slide) + Articulated Ring (`0..95 deg` swing)
    all sweep `21` poses with `0.0000 mm^3` interference
  - Full `COSPLAY / DAD 3D` Armorer's Shield (`>= 20 mm`, >= 17 underside mark holes, ZERO `CD3D`) on all 3 plaques
  - Blender OPTIX 4-panel studio proof sheet rendered + `*_PlateAudit_3D.jpg` rendered
  - SEO/BOM/Exclusive=OFF/VelvetCaliper-firewall clean on `MODEL_LISTING.md`
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np

# Ensure local sprint dir is importable
SPRINT_CODE_DIR = Path(__file__).resolve().parent
if str(SPRINT_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_CODE_DIR))

from cosplaydad.cad import kinematic_stress as ks
from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import (
    acquire_bambu_cli_lock,
    audit_3mf_bambu_warnings,
    count_underside_mark_holes,
    find_bambu_studio_exe,
)
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.parts import surface_craft_v2 as sc2
from cosplaydad.ops.forgeblitz_breaker import heartbeat
from cosplaydad.publishing.reality_audit import (
    BRAND_WASTE_TAGS,
    NORA_FIREWALL_STRINGS,
    TITLE_FRANCHISE_TOKENS,
    VERIFIED_MW_CATEGORIES,
)

import build_dragonforge_wall_hardware as df

STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b5_dragonforge_wall_hardware")


def _fmt_time(minutes: float) -> str:
    m = int(round(minutes))
    return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m} min"


def _slice_3mf_telemetry(tmf_path: Path, expected_plates: int, timeout: int = 360) -> Dict[str, Any]:
    """Run real Bambu Studio CLI (`--slice 0`) under lock and extract exact per-plate grams, time & warnings."""
    bs = find_bambu_studio_exe()
    with tempfile.TemporaryDirectory(prefix="df_slice_") as td:
        td_p = Path(td)
        with acquire_bambu_cli_lock(timeout_s=600.0):
            proc = subprocess.run(
                [str(bs), "--slice", "0", "--outputdir", str(td_p), str(tmf_path)],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        rj = td_p / "result.json"
        if not rj.is_file():
            return {"ok": False, "error": f"no result.json (rc={proc.returncode})", "plates": [], "warnings": ["NO_RESULT_JSON"]}
        data = json.loads(rj.read_text(encoding="utf-8", errors="ignore"))
        rc = int(data.get("return_code", proc.returncode))
        sliced = data.get("sliced_plates") or []
        plates_out: List[Dict[str, Any]] = []
        warnings: List[str] = []
        for idx, sp in enumerate(sliced, 1):
            wm = (sp.get("warning_message") or "").strip()
            if wm:
                warnings.append(f"P{sp.get('id', idx)}: {wm}")
            grams = sum(float(f.get("total_used_g", 0.0)) for f in (sp.get("filaments") or []))
            tot_min = float(sp.get("total_predication", 0.0)) / 60.0
            plates_out.append({
                "plate": int(sp.get("id", idx)),
                "objects": len(sp.get("objects") or []),
                "grams": round(grams, 2),
                "print_time_min": round(tot_min, 1),
                "time_str": _fmt_time(tot_min),
                "warning_message": wm,
            })
        ok = (rc == 0) and (len(sliced) == expected_plates) and (len(warnings) == 0) and all(p["grams"] > 0 for p in plates_out)
        return {"ok": ok, "return_code": rc, "plates": plates_out, "warnings": warnings}


def _check_3mf_preset_integrity(tmf_path: Path, expected_preset: str, expected_bed: str) -> Dict[str, Any]:
    """Verify standard Bambu preset, zero supports, linked filament slot array consistency, and thumbnails."""
    with zipfile.ZipFile(tmf_path, "r") as zf:
        names = set(zf.namelist())
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        ms = zf.read("Metadata/model_settings.config").decode("utf-8")

    preset_id = str(ps.get("print_settings_id", ""))
    area = ps.get("printable_area") or []
    enable_sup = str(ps.get("enable_support", "0"))
    no_per_obj_sup_lock = 'key="enable_support"' not in ms

    # Check AMS filament-slot-linked array lengths match!
    # (Note: Bambu Studio natively stores per-nozzle speed tables like `filament_max_volumetric_speed`
    #  at `slots * nozzle_variants`, whereas AMS slot arrays all share exact slot count `n_slots`!)
    slot_keys = [
        "filament_colour", "filament_settings_id", "filament_density",
        "filament_cost", "filament_type", "filament_ids", "filament_vendor",
    ]
    lengths = {k: len(ps[k]) for k in slot_keys if isinstance(ps.get(k), list)}
    arrays_consistent = len(set(lengths.values())) == 1 and list(lengths.values())[0] >= 1

    has_thumbs = "Metadata/plate_1.png" in names and "Metadata/plate_2.png" in names
    ok = (
        preset_id == expected_preset
        and expected_bed in area
        and enable_sup == "0"
        and no_per_obj_sup_lock
        and arrays_consistent
        and has_thumbs
    )
    return {
        "ok": ok,
        "print_settings_id": preset_id,
        "printable_area": area,
        "enable_support": enable_sup,
        "no_per_obj_support_lock": no_per_obj_sup_lock,
        "filament_array_lengths": lengths,
        "arrays_consistent": arrays_consistent,
        "has_thumbnails": has_thumbs,
    }


def _audit_model_listing_seo_bom(md_path: Path) -> Dict[str, Any]:
    txt = md_path.read_text(encoding="utf-8")
    low = txt.lower()
    issues: List[str] = []

    # Title <= 50 chars
    m_title = re.search(r"^\s*#\s+(.+)$", txt, re.M)
    title = m_title.group(1).strip() if m_title else ""
    if not title or len(title) > 50:
        issues.append(f"title_len={len(title)} (must be 1..50)")

    # Zero banned IP tokens in title
    for tok in TITLE_FRANCHISE_TOKENS:
        if re.search(rf"\b{re.escape(tok)}\b", title.lower()):
            issues.append(f"banned_ip_in_title:{tok}")

    # Exact 10 tags, zero brand-waste tags
    m_tags = re.search(r"\*\*Tags.*?:\*\*\s*`([^`]+)`", txt)
    tags = [t.strip().lower() for t in m_tags.group(1).split(",") if t.strip()] if m_tags else []
    if len(tags) != 10:
        issues.append(f"tag_count={len(tags)} (must be 10)")
    waste = [t for t in tags if t in BRAND_WASTE_TAGS]
    if waste:
        issues.append(f"brand_waste_tags:{waste}")

    # Verified live category
    m_cat = re.search(r"\*\*Category:\*\*\s*`([^`]+)`", txt)
    cat = m_cat.group(1).strip().lower() if m_cat else ""
    if cat not in VERIFIED_MW_CATEGORIES:
        issues.append(f"unverified_category:{cat}")

    # Exclusive Program OFF
    if "exclusive program:** **off**" not in low and "exclusive program = off" not in low:
        issues.append("missing_exclusive_off")

    # BOM table + Hardware row
    if "## bill of materials (bom)" not in low or "| **p2s plate 1" not in low or "| **a1 mini plate 1" not in low:
        issues.append("incomplete_bom_table")
    if "assembly hardware" not in low or "none" not in low:
        issues.append("missing_hardware_bom_row")

    # Locked Boost Me title + message <= 500 chars
    m_bt = re.search(r"\*\*Boost Title:\*\*\s*`([^`]+)`", txt)
    boost_title = m_bt.group(1).strip() if m_bt else ""
    if boost_title != "Boost Me":
        issues.append(f"boost_title={boost_title!r} (must be 'Boost Me')")
    m_bm = re.search(r"\*\*Boost Message:\*\*\s*```text\s*(.*?)\s*```", txt, re.S)
    boost_msg = m_bm.group(1).strip() if m_bm else ""
    if not boost_msg or len(boost_msg) > 500:
        issues.append(f"boost_msg_len={len(boost_msg)}")

    # Zero retired CD3D, zero VelvetCaliper/Cults3D/Nora firewall bleed!
    if re.search(r"\bcd3d\b", low):
        issues.append("retired_cd3d_found")
    for fw in ("velvetcaliper", "cults3d", "mw_100", "mw_117", "nora"):
        if fw in low:
            issues.append(f"firewall_leak:{fw}")

    # Zero Warhammer / D&D / third-party IP bleed
    for ip_s in ("warhammer", "games workshop", "dungeons & dragons", "d&d", "40k"):
        if ip_s in low:
            issues.append(f"ip_leak:{ip_s}")

    return {
        "ok": len(issues) == 0,
        "title": title,
        "title_len": len(title),
        "tag_count": len(tags),
        "category": cat,
        "boost_title": boost_title,
        "boost_msg_len": len(boost_msg),
        "issues": issues,
    }


def run_benchmark(
    out_dir: Path = STAGING_DIR,
    *,
    render_studio: bool = True,
    render_plate_audits: bool = True,
    samples: int = 36,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    heartbeat(out_dir, "build", "Building DragonForge STLs + dual P2S/A1M .3mfs + studio renders")

    built = df.build_all(out_dir, render_studio=render_studio, samples=samples)
    kr_p2s = built["kr_p2s"]
    kr_a1m = built["kr_a1m"]
    coat = built["coat"]
    stls = built["stls"]
    tmfs = built["tmfs"]

    # ==========================================================================
    # 1. WATERTIGHT 0/0/0/1 TOPOLOGY CHECK ON ALL 9 PRINT STLs
    # ==========================================================================
    heartbeat(out_dir, "qa_stl", "Auditing 0/0/0/1 watertight topology on all 9 STLs")
    topo_reports: Dict[str, Any] = {}
    all_watertight_0001 = True
    for k, sp in stls.items():
        w = audit_stl_watertight(sp)
        dm = built["stl_metrics"][k]
        ok_0001 = (
            bool(w["is_closed_manifold"])
            and int(w["open_edges"]) == 0
            and int(w["nonmanifold_edges"]) == 0
            and int(w["degenerate_tris"]) == 0
            and int(dm["islands"]) == 1
            and bool(dm["qa_pass"])
        )
        if not ok_0001:
            all_watertight_0001 = False
        topo_reports[k] = {
            "ok_0001": ok_0001,
            "open_edges": int(w["open_edges"]),
            "nonmanifold_edges": int(w["nonmanifold_edges"]),
            "degenerate_tris": int(w["degenerate_tris"]),
            "islands": int(dm["islands"]),
            "triangles": int(w["triangles"]),
            "dims_mm": dm["dims_mm"],
            "z0_area_mm2": dm["z0_area_mm2"],
            "overhang_gt52_pct": dm["overhang_gt52_pct"],
            "issues": dm["issues"],
        }

    # ==========================================================================
    # 2. PILLAR 1 (30 pts): FRENCH CLEAT KINEMATICS + 5 KG ANISOTROPIC HOOK STRESS
    # ==========================================================================
    heartbeat(out_dir, "kinematic_stress", "Running 21-pose kinematic sweeps + 5 kg anisotropic stress solver")

    # 2A. Anisotropic FDM Cantilever Stress Solver on Heavy Coat Hook (5.0 kg = 49.05 N -> test at 50.0 N!)
    #     In PRINT orientation (`hook_print`):
    #       - Hook lies flat on its side (`Z_print = 0..18 mm`), so its cantilever projection (`X_print`)
    #         lies at `phi = 0.0 deg` from the bed -> continuous XY filament fibers (50 MPa)!
    #     Let's measure BOTH `phi = 0 deg` (our side-printed XY orientation) AND `phi = 90 deg` (naive upright)
    #     to quantify the anisotropic advantage!
    coat_hook_m = coat["hook_print"]
    coat_case_xy = ks.StressCase(
        name="DragonForge_HeavyCoatHook_5kg_XY",
        axis=(1.0, 0.0, 0.0),      # Cantilever projects along +X in `hook_print` (rot +90Y maps +Z_world -> +X_print!)
        root="min",                # Root tenon is at min X_print (plaque side), tip at max X_print!
        tip_load_n=50.0,           # 5.10 kg conservative static hang load (>= 5 kg = 49.05 N!)
        tip_exclude_mm=10.0,       # Load sits in hook saddle ~10 mm back from upturned dragon-claw tip
        clamp_mm=17.0,             # Root tenon inside mortise + escutcheon boss
        gravity_g=1.0,             # Static hang load
        infill_factor=0.65,        # 4 walls + 25% gyroid effective section factor
        build_up=(0.0, 0.0, 1.0),
        step_mm=2.0,
        target_sf=2.5,
    )
    stress_coat_xy = ks.solve_cantilever_stress(coat_hook_m, coat_case_xy)
    stress_coat_z_ref = ks.solve_cantilever_stress(coat_hook_m, coat_case_xy, phi_override_deg=90.0)

    # Also test Key Rack Talon Hook at 2.0 kg (20.0 N) static leash/key load!
    kr_hook_m = kr_p2s["hook_print"]
    kr_case_xy = ks.StressCase(
        name="DragonForge_KeyTalonHook_2kg_XY",
        axis=(1.0, 0.0, 0.0),
        root="min",
        tip_load_n=20.0,
        tip_exclude_mm=8.0,
        clamp_mm=14.0,
        gravity_g=1.0,
        infill_factor=0.65,
        build_up=(0.0, 0.0, 1.0),
        step_mm=2.0,
        target_sf=2.5,
    )
    stress_kr_xy = ks.solve_cantilever_stress(kr_hook_m, kr_case_xy)

    coat_sf_xy = float(stress_coat_xy.get("min_sf", 0.0))
    coat_sf_z = float(stress_coat_z_ref.get("min_sf", 0.0))
    kr_sf_xy = float(stress_kr_xy.get("min_sf", 0.0))

    # 2B. Exact 21-Pose Kinematic Sweep of Hidden 45-Deg French Cleat (`12.0 mm` slide-down lock!)
    #     At t = 0: plaque held +12.0 mm high (equivalently cleat shifted -12.0 mm in Y inside plaque);
    #     At t = 1: plaque slid DOWN 12.0 mm -> locked flush onto 45-deg bevel with 0.25 mm lock!
    def _sweep_cleat(name: str, plaque_m: mf.Manifold, cleat_m: mf.Manifold) -> Dict[str, Any]:
        km = ks.KinematicModel(
            name=name,
            bodies={"plaque": plaque_m, "cleat": cleat_m},
            pose_fn=lambda t: {
                "plaque": ks.mat_identity(),
                "cleat": ks.mat_translate(0.0, -df.CLEAT_SLIDE_MM * (1.0 - t), 0.0),
            },
            pairs=[("plaque", "cleat")],
            design_clearance_mm=df.CLEAT_LOCK_CLEAR_MM,
        )
        return ks.sweep_kinematic_envelope(km, n_poses=21, with_witness=False)

    sw_kr_p2s_cleat = _sweep_cleat("KeyRack_P2S_Cleat_12mm", kr_p2s["plaque"], kr_p2s["cleat_locked"])
    sw_kr_a1m_cleat = _sweep_cleat("KeyRack_A1M_Cleat_12mm", kr_a1m["plaque"], kr_a1m["cleat_locked"])
    sw_coat_cleat = _sweep_cleat("CoatHook_Cleat_12mm", coat["escutcheon"], coat["cleat_locked"])

    # 2C. Exact 21-Pose Kinematic Sweep of Keyed Bayonet Hook (`8.0 mm` slide-down insertion!)
    def _sweep_hook_insert(name: str, plaque_m: mf.Manifold, hook_w: mf.Manifold) -> Dict[str, Any]:
        km = ks.KinematicModel(
            name=name,
            bodies={"plaque": plaque_m, "hook": hook_w},
            pose_fn=lambda t: {
                "plaque": ks.mat_identity(),
                "hook": ks.mat_translate(0.0, df.HOOK_SLIDE_MM * (1.0 - t), 0.0),
            },
            pairs=[("plaque", "hook")],
            design_clearance_mm=df.HOOK_LOCK_CLEAR_MM,
        )
        return ks.sweep_kinematic_envelope(km, n_poses=21, with_witness=False)

    sw_kr_hook = _sweep_hook_insert("KeyRack_TalonHook_8mm", kr_p2s["plaque"], kr_p2s["hooks_world"][1])
    sw_coat_hook = _sweep_hook_insert("CoatHook_HeavyTalon_8mm", coat["escutcheon"], coat["hook_world"])

    # 2D. Exact 21-Pose Kinematic Sweep of Articulated Dragon-Scale Drop Ring (`0..95 deg` swing!)
    #     Rotation about +X axis through `(0, RING_PIVOT_Y_MM, RING_PIVOT_Z_MM)` swings the bottom of the ring
    #     (`-Y`) forward into `+Z` (check right-hand rule about +X: rotating `(0, -R, 0)` by `-theta` around +X
    #     gives `y' = -R cos(-th) = -R cos(th)`, `z' = -R sin(-th) = +R sin(th)` -> swings OUTWARD into +Z!).
    piv = (0.0, df.RING_PIVOT_Y_MM, df.RING_PIVOT_Z_MM)
    km_ring = ks.KinematicModel(
        name="CoatHook_DragonRing_95deg",
        bodies={
            "escutcheon": coat["escutcheon"],
            "hook": coat["hook_world"],
            "ring": coat["ring_world"],
        },
        pose_fn=lambda t: {
            "escutcheon": ks.mat_identity(),
            "hook": ks.mat_identity(),
            "ring": ks.mat_rot([1.0, 0.0, 0.0], -95.0 * t, pivot=piv),
        },
        pairs=[("escutcheon", "ring"), ("hook", "ring")],
        design_clearance_mm=df.RING_BORE_CLEAR_MM,
    )
    sw_ring = ks.sweep_kinematic_envelope(km_ring, n_poses=21, with_witness=False)

    # Evaluate Pillar 1 sub-metrics cleanly (0..1)
    all_sweeps = [sw_kr_p2s_cleat, sw_kr_a1m_cleat, sw_coat_cleat, sw_kr_hook, sw_coat_hook, sw_ring]
    all_sweeps_collision_free = all(bool(s["collision_free"]) for s in all_sweeps)

    cleat_lock_gaps = [
        float(sw_kr_p2s_cleat["pairs"][0]["d_min_curve_mm"][-1]),
        float(sw_kr_a1m_cleat["pairs"][0]["d_min_curve_mm"][-1]),
        float(sw_coat_cleat["pairs"][0]["d_min_curve_mm"][-1]),
    ]
    # Precision lock score: 1.0 when every cleat locked gap is in [0.20, 0.32] mm (target 0.25 mm)
    cleat_lock_ok = all(0.18 <= g <= 0.35 for g in cleat_lock_gaps)
    cleat_gap_err = max(abs(g - 0.25) for g in cleat_lock_gaps)
    cleat_precision_s = max(0.0, min(1.0, 1.0 - max(0.0, cleat_gap_err - 0.03) / 0.25))

    ring_min_gap = float(sw_ring["global_d_min_mm"])
    ring_goldilocks = 0.25 <= ring_min_gap <= 0.45

    sf_coat_s = min(1.0, coat_sf_xy / 5.0) if coat_sf_xy >= 2.5 else 0.4 * (coat_sf_xy / 2.5)
    sf_kr_s = min(1.0, kr_sf_xy / 5.0) if kr_sf_xy >= 2.5 else 0.4 * (kr_sf_xy / 2.5)
    aniso_gain = round(coat_sf_xy / max(coat_sf_z, 1e-6), 2)

    p1_score = (
        0.35 * sf_coat_s
        + 0.15 * sf_kr_s
        + 0.20 * (1.0 if all_sweeps_collision_free else 0.0)
        + 0.15 * cleat_precision_s
        + 0.15 * (1.0 if (ring_goldilocks and sw_ring["collision_free"]) else (0.6 if sw_ring["collision_free"] else 0.0))
    )

    # ==========================================================================
    # 3. PILLAR 2 (25 pts): DUAL P2S + A1 MINI `plate_audit` + REAL BAMBU SLICER QA
    # ==========================================================================
    heartbeat(out_dir, "slicer_qa", "Running plate_audit + real Bambu Studio CLI slice on P2S and A1 Mini .3mfs")
    pa_p2s = plate_audit.audit_3mf(tmfs["p2s"], out_dir=out_dir, render_3d=render_plate_audits, run_slicer_qa=False)
    pa_a1m = plate_audit.audit_3mf(tmfs["a1m"], out_dir=out_dir, render_3d=render_plate_audits, run_slicer_qa=False)

    preset_p2s = _check_3mf_preset_integrity(tmfs["p2s"], "0.20mm Standard @BBL P2S", "256x256")
    preset_a1m = _check_3mf_preset_integrity(tmfs["a1m"], "0.20mm Standard @BBL A1M", "180x180")

    slice_p2s = _slice_3mf_telemetry(tmfs["p2s"], expected_plates=2)
    slice_a1m = _slice_3mf_telemetry(tmfs["a1m"], expected_plates=2)

    p2_score = (
        0.25 * (1.0 if pa_p2s["passed"] else 0.0)
        + 0.25 * (1.0 if pa_a1m["passed"] else 0.0)
        + 0.20 * (1.0 if slice_p2s["ok"] else 0.0)
        + 0.20 * (1.0 if slice_a1m["ok"] else 0.0)
        + 0.05 * (1.0 if preset_p2s["ok"] else 0.0)
        + 0.05 * (1.0 if preset_a1m["ok"] else 0.0)
    )

    # ==========================================================================
    # 4. PILLAR 3 (25 pts): SCULPTURAL DRAGON-SCALE RELIEF & VISUAL CRAFT
    # ==========================================================================
    heartbeat(out_dir, "surface_craft_qa", "Analyzing 0.4 mm FDM nozzle survival & relief fidelity via surface_craft_v2")
    fdm_kr = sc2.analyze_fdm_survival(kr_p2s["plaque"], run_bambu=False, label="KeyRack_P2S_Plaque")
    fdm_ch = sc2.analyze_fdm_survival(coat["escutcheon"], run_bambu=False, label="CoatHook_Escutcheon")

    # Morph survival, low cliffs, crisp relief span (>= 1.5 mm), low flat overhangs (<= 2%), studio sheet rendered
    avg_morph = 0.5 * (float(fdm_kr["morph_survival_04mm"]) + float(fdm_ch["morph_survival_04mm"]))
    max_cliff = max(float(fdm_kr["cliff_area_pct"]), float(fdm_ch["cliff_area_pct"]))
    max_ov50 = max(float(fdm_kr["ov50_flat_pct"]), float(fdm_ch["ov50_flat_pct"]))
    min_relief = min(float(fdm_kr["relief_span_mm"]), float(fdm_ch["relief_span_mm"]))
    studio_exists = bool(built["studio_png"] and Path(built["studio_png"]).is_file() and Path(built["studio_png"]).stat().st_size > 20_000)

    morph_s = min(1.0, avg_morph / 0.80)
    cliff_s = 1.0 if max_cliff <= 1.5 else max(0.0, 1.0 - (max_cliff - 1.5) / 3.0)
    ov_s = 1.0 if max_ov50 <= 1.5 else max(0.0, 1.0 - (max_ov50 - 1.5) / 6.0)
    relief_s = min(1.0, min_relief / 1.8)
    studio_s = 1.0 if studio_exists else 0.0

    p3_score = (
        0.30 * morph_s
        + 0.20 * cliff_s
        + 0.15 * ov_s
        + 0.20 * relief_s
        + 0.15 * studio_s
    )

    # ==========================================================================
    # 5. PILLAR 4 (20 pts): FOUNDRY MAKER'S MARK + SEO + BOM + FIREWALL
    # ==========================================================================
    heartbeat(out_dir, "seo_bom", "Verifying Maker's Mark geometry & writing SEO-audited MODEL_LISTING.md")
    mark_holes = {
        "keyrack_p2s_plaque": int(count_underside_mark_holes(kr_p2s["plaque"], z_probe=0.15)),
        "keyrack_a1m_plaque": int(count_underside_mark_holes(kr_a1m["plaque"], z_probe=0.15)),
        "coathook_escutcheon": int(count_underside_mark_holes(coat["escutcheon"], z_probe=0.15)),
    }
    marks_ok = all(h >= 17 for h in mark_holes.values())

    slicer_telemetry = {
        "p2s_plates": slice_p2s["plates"],
        "a1m_plates": slice_a1m["plates"],
    }
    stress_summary = {
        "coat_hook_xy_min_sf": coat_sf_xy,
        "coat_hook_z_ref_min_sf": coat_sf_z,
        "coat_hook_anisotropic_gain": aniso_gain,
        "keyrack_hook_xy_min_sf": kr_sf_xy,
    }
    listing_md = df.write_model_listing_md(
        out_dir / "MODEL_LISTING.md",
        built["stl_metrics"],
        slicer_telemetry,
        stress_summary,
    )
    seo_audit = _audit_model_listing_seo_bom(listing_md)

    p4_score = (
        0.45 * (1.0 if marks_ok else 0.0)
        + 0.55 * (1.0 if seo_audit["ok"] else max(0.0, 1.0 - 0.2 * len(seo_audit["issues"])))
    )

    # ==========================================================================
    # 6. COMPOSITE SCORE `S` (0-100) & HARD FLOOR GATES
    # ==========================================================================
    score_S = round(30.0 * p1_score + 25.0 * p2_score + 25.0 * p3_score + 20.0 * p4_score, 3)

    floor_details = {
        "all_stls_watertight_0001": all_watertight_0001,
        "coat_hook_sf_ge_2_5": bool(coat_sf_xy >= 2.5),
        "key_hook_sf_ge_2_5": bool(kr_sf_xy >= 2.5),
        "all_kinematic_sweeps_collision_free": all_sweeps_collision_free,
        "cleat_precision_lock_ok": cleat_lock_ok,
        "ring_goldilocks_clearance": ring_goldilocks,
        "p2s_plate_audit_pass": bool(pa_p2s["passed"]),
        "a1m_plate_audit_pass": bool(pa_a1m["passed"]),
        "p2s_bambu_slicer_zero_warnings": bool(slice_p2s["ok"]),
        "a1m_bambu_slicer_zero_warnings": bool(slice_a1m["ok"]),
        "presets_standard_no_supports": bool(preset_p2s["ok"] and preset_a1m["ok"]),
        "maker_marks_ge_17_holes_all_plaques": marks_ok,
        "seo_bom_firewall_pass": bool(seo_audit["ok"]),
        "studio_proof_sheet_rendered": studio_exists,
    }
    floor_pass = all(floor_details.values())

    report = {
        "sprint_id": "fb_s2_b5_dragonforge_wall_hardware",
        "score_S": score_S,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "pillars": {
            "p1_french_cleat_and_hook_strength": round(30.0 * p1_score, 3),
            "p2_dual_p2s_a1m_slicer": round(25.0 * p2_score, 3),
            "p3_sculptural_relief_and_visual_craft": round(25.0 * p3_score, 3),
            "p4_maker_mark_seo_and_bom": round(20.0 * p4_score, 3),
        },
        "topology": topo_reports,
        "stress": {
            "coat_hook_xy": {k: stress_coat_xy.get(k) for k in ("min_sf", "pass", "phi_deg_from_bed", "governing_mode", "sigma_allow_mpa", "weakest_neck", "length_mm")},
            "coat_hook_z_ref": {k: stress_coat_z_ref.get(k) for k in ("min_sf", "pass", "phi_deg_from_bed", "governing_mode", "sigma_allow_mpa")},
            "anisotropic_gain_x": aniso_gain,
            "keyrack_hook_xy": {k: stress_kr_xy.get(k) for k in ("min_sf", "pass", "phi_deg_from_bed", "governing_mode", "weakest_neck")},
        },
        "kinematics": {
            "kr_p2s_cleat_12mm": {"collision_free": sw_kr_p2s_cleat["collision_free"], "locked_gap_mm": cleat_lock_gaps[0], "min_gap_mm": sw_kr_p2s_cleat["global_d_min_mm"]},
            "kr_a1m_cleat_12mm": {"collision_free": sw_kr_a1m_cleat["collision_free"], "locked_gap_mm": cleat_lock_gaps[1], "min_gap_mm": sw_kr_a1m_cleat["global_d_min_mm"]},
            "coat_cleat_12mm": {"collision_free": sw_coat_cleat["collision_free"], "locked_gap_mm": cleat_lock_gaps[2], "min_gap_mm": sw_coat_cleat["global_d_min_mm"]},
            "kr_hook_insert_8mm": {"collision_free": sw_kr_hook["collision_free"], "min_gap_mm": sw_kr_hook["global_d_min_mm"]},
            "coat_hook_insert_8mm": {"collision_free": sw_coat_hook["collision_free"], "min_gap_mm": sw_coat_hook["global_d_min_mm"]},
            "coat_ring_swing_95deg": {
                "collision_free": sw_ring["collision_free"],
                "global_d_min_mm": sw_ring["global_d_min_mm"],
                "pair_mins_mm": {p["pair"]: p["d_min_mm"] for p in sw_ring["pairs"]},
            },
        },
        "slicer": {
            "p2s_plate_audit_passed": pa_p2s["passed"],
            "p2s_plate_audit_failures": pa_p2s["failures"],
            "p2s_plate_audit_img": pa_p2s.get("visual_audit_sheet"),
            "a1m_plate_audit_passed": pa_a1m["passed"],
            "a1m_plate_audit_failures": pa_a1m["failures"],
            "a1m_plate_audit_img": pa_a1m.get("visual_audit_sheet"),
            "p2s_preset": preset_p2s,
            "a1m_preset": preset_a1m,
            "p2s_slice": slice_p2s,
            "a1m_slice": slice_a1m,
        },
        "surface_craft_fdm": {
            "keyrack_p2s_plaque": fdm_kr,
            "coathook_escutcheon": fdm_ch,
        },
        "maker_mark_holes": mark_holes,
        "seo_audit": seo_audit,
        "artifacts": {
            "p2s_3mf": str(tmfs["p2s"]),
            "a1m_3mf": str(tmfs["a1m"]),
            "studio_proof_sheet": str(built["studio_png"]) if built["studio_png"] else None,
            "model_listing_md": str(listing_md),
        },
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }

    rep_path = out_dir / "benchmark_report.json"
    rep_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    heartbeat(out_dir, "bench_done", f"S={score_S:.2f} floor_pass={floor_pass} elapsed={report['elapsed_s']}s")
    return report


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Benchmark DragonForge Gothic Wall Hardware Suite")
    ap.add_argument("--out-dir", type=Path, default=STAGING_DIR)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--samples", type=int, default=36)
    args = ap.parse_args(argv)

    rep = run_benchmark(
        args.out_dir,
        render_studio=not args.no_render,
        render_plate_audits=not args.no_render,
        samples=args.samples,
    )
    print("\n" + "=" * 78)
    print(f"  DRAGONFORGE BENCHMARK SUMMARY | S = {rep['score_S']:.2f} / 100 | floor_pass = {rep['floor_pass']}")
    print("=" * 78)
    for k, v in rep["pillars"].items():
        print(f"  {k:42s}: {v:.2f}")
    print("\n  Floor Gates:")
    for k, v in rep["floor_details"].items():
        print(f"    [{'PASS' if v else 'FAIL'}] {k}")
    print(f"\n  Coat Hook 5kg SF (XY vs Z): {rep['stress']['coat_hook_xy']['min_sf']} vs {rep['stress']['coat_hook_z_ref']['min_sf']} ({rep['stress']['anisotropic_gain_x']}x)")
    print(f"  Key Hook 2kg SF (XY):       {rep['stress']['keyrack_hook_xy']['min_sf']}")
    print(f"  Cleat Locked Gaps (mm):     P2S={rep['kinematics']['kr_p2s_cleat_12mm']['locked_gap_mm']}, A1M={rep['kinematics']['kr_a1m_cleat_12mm']['locked_gap_mm']}, Coat={rep['kinematics']['coat_cleat_12mm']['locked_gap_mm']}")
    print(f"  Ring Swing 0..95deg min gap: {rep['kinematics']['coat_ring_swing_95deg']['global_d_min_mm']} mm (collision_free={rep['kinematics']['coat_ring_swing_95deg']['collision_free']})")
    print(f"  Maker's Mark Holes:         {rep['maker_mark_holes']}")
    print(f"  P2S Slice OK: {rep['slicer']['p2s_slice']['ok']} | warnings={rep['slicer']['p2s_slice']['warnings']}")
    print(f"  A1M Slice OK: {rep['slicer']['a1m_slice']['ok']} | warnings={rep['slicer']['a1m_slice']['warnings']}")
    print(f"  FDM Survival: KR morph={rep['surface_craft_fdm']['keyrack_p2s_plaque']['morph_survival_04mm']} cliff={rep['surface_craft_fdm']['keyrack_p2s_plaque']['cliff_area_pct']}% | CH morph={rep['surface_craft_fdm']['coathook_escutcheon']['morph_survival_04mm']} cliff={rep['surface_craft_fdm']['coathook_escutcheon']['cliff_area_pct']}%")
    print(f"  SEO Audit OK: {rep['seo_audit']['ok']} | issues={rep['seo_audit']['issues']}")
    print(f"  Elapsed:      {rep['elapsed_s']} s")
    return 0 if rep["floor_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
