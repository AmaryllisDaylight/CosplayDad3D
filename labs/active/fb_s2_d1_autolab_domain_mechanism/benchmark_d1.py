#!/usr/bin/env python3
"""
ForgeBlitz Stage 2 — Pack D Benchmark (`benchmark_d1.py`)
=========================================================
Runs all 3 reference mechanism families (`twist_iris_shutter`, `compliant_snap_clasp`,
`detent_ratchet_wheel`) from deliberately FLAWED R0 seeds through `MechanismAutoLabRunner`
with REAL `kinematic_stress`, compliant PLA strain, anisotropic Z-layer strength, and
REAL Bambu Studio CLI (`bambu-studio.exe`) dual-bed (`P2S` + `A1M`) slicing!

Computes the exact objective composite score `S` (0-100):
  S = 35 * three_family_autonomous_convergence_rate
    + 25 * kinematic_and_compliant_physics_accuracy
    + 20 * bambu_cli_pip_zero_warning_score
    + 20 * autolab_ferrari_integration_cleanliness
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List

SPRINT_CODE_DIR = Path(__file__).resolve().parent
WS_ROOT = SPRINT_CODE_DIR.parents[2]
STAGING_DIR = WS_ROOT / "_local_blitz_staging" / "fb_s2_d1_autolab_domain_mechanism"

if str(SPRINT_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_CODE_DIR))

import autolab_mechanism_domain as amd  # noqa: E402
from cosplaydad.ops.forgeblitz_breaker import heartbeat  # noqa: E402


def _check_cold_import() -> Dict[str, Any]:
    code = (
        "import sys, time; "
        f"sys.path.insert(0, {str(SPRINT_CODE_DIR)!r}); "
        "t0 = time.perf_counter(); "
        "import autolab_mechanism_domain as amd; "
        "ms = (time.perf_counter() - t0) * 1000.0; "
        "heavy = [m for m in ('manifold3d', 'trimesh', 'cv2', 'scipy', 'numpy') if m in sys.modules]; "
        "print(f'{ms:.2f}|{heavy}')"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20, check=True)
    ms_s, heavy_s = proc.stdout.strip().splitlines()[-1].split("|", 1)
    ms = float(ms_s)
    zero_heavy = heavy_s == "[]"
    return {"cold_import_ms": round(ms, 2), "zero_heavy_imports": zero_heavy, "passed": bool(ms < 150.0 and zero_heavy)}


def _check_3mf_linked_arrays_intact(tmf_path: Path) -> bool:
    """Verify Bambu project_settings.config preserves equal linked filament-slot array lengths (no OOM!)."""
    with zipfile.ZipFile(tmf_path, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
    keys = [
        k
        for k in ("filament_colour", "filament_type", "filament_settings_id", "filament_density", "filament_diameter")
        if isinstance(ps.get(k), list)
    ]
    if len(keys) < 3:
        return False
    lengths = {len(ps[k]) for k in keys}
    return len(lengths) == 1 and next(iter(lengths)) >= 1


def _check_autolab_session_roundtrip(staging_dir: Path, fam_reports: Dict[str, amd.MechanismConvergenceReport]) -> Dict[str, Any]:
    """Verify AutoLabSession + evaluate_mechanism_in_autolab_session fail-closed gate works end-to-end."""
    from PIL import Image
    from cosplaydad.labs.autolab.session import AutoLabSession

    with tempfile.TemporaryDirectory(prefix="d1_autolab_sess_") as td:
        td_p = Path(td)
        dummy_img = td_p / "concept.png"
        Image.new("RGB", (64, 64), (180, 180, 180)).save(dummy_img)
        sess = AutoLabSession(td_p / "sess", asset_id="d1_clasp_check", concept_img=dummy_img, domain="mechanism")

        r0_spec = amd.default_flawed_r0_spec("compliant_snap_clasp")
        r0_res = amd.evaluate_mechanism_in_autolab_session(sess, "R0", r0_spec, run_slicer=False)
        r0_blocked = (r0_res["qa"]["qa_pass"] is False) and (r0_res["ferrari_qa_pass"] is False)

        champ_params = fam_reports["compliant_snap_clasp"].champion_params
        champ_spec = amd.MechanismSpec(family="compliant_snap_clasp", params=champ_params, name="compliant_snap_clasp")
        c_res = amd.evaluate_mechanism_in_autolab_session(sess, "R1", champ_spec, run_slicer=False)
        c_passed = (c_res["qa"]["qa_pass"] is True) and (c_res["ferrari_qa_pass"] is True)

    cli_proc = subprocess.run(
        [sys.executable, str(SPRINT_CODE_DIR / "autolab_mechanism_domain.py"), "--help"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    cli_ok = cli_proc.returncode == 0 and "--family" in cli_proc.stdout
    return {
        "r0_fail_closed_blocked": r0_blocked,
        "champion_session_passed": c_passed,
        "cli_help_ok": cli_ok,
        "passed": bool(r0_blocked and c_passed and cli_ok),
    }


def _check_fence_and_guardrails() -> Dict[str, Any]:
    """Verify zero forbidden files were modified after this sprint initialized (`sprint_meta.json`)."""
    import datetime as dt

    meta_p = STAGING_DIR / "sprint_meta.json"
    t_start = 0.0
    if meta_p.is_file():
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        if meta.get("started_at"):
            t_start = dt.datetime.fromisoformat(meta["started_at"]).timestamp()

    proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=str(WS_ROOT),
        capture_output=True,
        text=True,
        timeout=15,
    )
    forbidden_prefixes = (
        "cosplaydad/",
        "pwa_public/",
        "scripts/",
        "models/",
        "generators/",
        "forge_studio/",
        "tests/",
        "AGENTS.md",
        "labs/active/README.md",
    )
    violations: List[str] = []
    for line in (proc.stdout or "").splitlines():
        if len(line) < 4:
            continue
        rel = line[3:].strip().replace("\\", "/")
        if any(rel == fp or rel.startswith(fp) for fp in forbidden_prefixes):
            p = WS_ROOT / rel
            if (not p.exists()) or p.stat().st_mtime > t_start:
                violations.append(rel)
    return {"forbidden_edit_violations": violations, "passed": len(violations) == 0}


def run_benchmark(*, out_subdir: str = "benchmark_run", slicer_mode: str = "smart") -> Dict[str, Any]:
    t0 = time.time()
    bench_dir = STAGING_DIR / out_subdir
    bench_dir.mkdir(parents=True, exist_ok=True)

    runner = amd.MechanismAutoLabRunner(
        heartbeat_fn=lambda st, m: heartbeat(STAGING_DIR, f"bench:{st}", m),
    )

    fam_reports: Dict[str, amd.MechanismConvergenceReport] = {}
    for fam in amd.SUPPORTED_MECHANISM_FAMILIES:
        spec = amd.default_flawed_r0_spec(fam)
        heartbeat(STAGING_DIR, f"bench_{fam}", f"Starting flawed-R0 closed-loop optimization for {fam}")
        rep = runner.optimize(
            spec,
            bench_dir / fam,
            max_iters=6,
            slicer_mode=slicer_mode,
            slicer_timeout_s=120,
            run_ferrari=True,
        )
        fam_reports[fam] = rep

    # ------------------------------------------------------------------
    # Pillar 1: three_family_autonomous_convergence_rate (35 pts)
    # ------------------------------------------------------------------
    conv_details: Dict[str, Any] = {}
    conv_hits = 0
    for fam, rep in fam_reports.items():
        ce = rep.champion_eval
        r0_truly_flawed = (not rep.r0_passed) and (len(rep.r0_failures) >= 2)
        zero_clash = bool(ce["kinematic"]["collision_free"]) and float(ce["kinematic"]["total_interference_mm3"]) <= 1e-3
        pairs_ok = all(
            0.22 <= float(pr["d_min_mm"]) <= 0.55 or (pr["flex_pair"] and float(pr["d_min_mm"]) >= 0.22)
            for pr in ce["kinematic"]["pairs"]
        )
        strain_ok = all(float(fl["peak_strain_pct"]) < 2.0 and not fl["bottomed_out"] for fl in ce["flexures"])
        stress_ok = all(float(sr["min_sf"]) >= 2.0 for sr in ce["stress"])
        slicer_ok = bool(ce["bambu_slicer"].get("all_printers_passed", False)) if slicer_mode != "off" else True
        fam_ok = bool(r0_truly_flawed and rep.converged and zero_clash and pairs_ok and strain_ok and stress_ok and slicer_ok)
        if fam_ok:
            conv_hits += 1
        conv_details[fam] = {
            "r0_truly_flawed": r0_truly_flawed,
            "r0_failure_count": len(rep.r0_failures),
            "converged": rep.converged,
            "iterations_run": rep.iterations_run,
            "zero_clash": zero_clash,
            "pairs_ok": pairs_ok,
            "strain_ok": strain_ok,
            "stress_ok": stress_ok,
            "slicer_ok": slicer_ok,
            "family_pass": fam_ok,
        }
    p1_rate = conv_hits / float(len(amd.SUPPORTED_MECHANISM_FAMILIES))

    # ------------------------------------------------------------------
    # Pillar 2: kinematic_and_compliant_physics_accuracy (25 pts)
    # ------------------------------------------------------------------
    # 2a. Goldilocks clearance accuracy across all champion pairs
    goldilocks_hits = 0
    total_pairs = 0
    abs_devs: List[float] = []
    witness_diffs: List[float] = []
    for rep in fam_reports.values():
        for pr in rep.champion_eval["kinematic"]["pairs"]:
            total_pairs += 1
            d = float(pr["d_min_mm"])
            if 0.25 <= d <= 0.45:
                goldilocks_hits += 1
            abs_devs.append(abs(d - 0.30))
            w = pr.get("witness") or {}
            if w.get("kd_sample_gap_mm") is not None and d >= 0.0:
                witness_diffs.append(abs(float(w["kd_sample_gap_mm"]) - d))
    mean_dev_mm = sum(abs_devs) / max(1, len(abs_devs))
    c2a = (goldilocks_hits / max(1, total_pairs)) * (1.0 if mean_dev_mm <= 0.035 else max(0.0, 1.0 - (mean_dev_mm - 0.035) * 10.0))

    # 2b. Compliant flexure strain ground truth (closed-form vs solver + R0 > 3% + champion in [0.5, 1.8]%)
    flex_checks = 0
    flex_pass = 0
    for fam in ("compliant_snap_clasp", "detent_ratchet_wheel"):
        rep = fam_reports[fam]
        r0_fl = rep.rounds[0]["flexures"]
        ch_fl = rep.champion_eval["flexures"]
        r0_max_eps = max((float(f["peak_strain_pct"]) for f in r0_fl), default=0.0)
        for f in ch_fl:
            flex_checks += 1
            eps_cf = 100.0 * 1.5 * float(f["thickness_mm"]) * float(f["max_deflection_mm"]) / max(float(f["length_mm"]) ** 2, 1e-9)
            err = abs(eps_cf - float(f["peak_strain_pct"]))
            if err < 0.02 and r0_max_eps > 3.0 and 0.50 <= float(f["peak_strain_pct"]) <= 1.85 and not f["bottomed_out"]:
                flex_pass += 1
    c2b = flex_pass / max(1, flex_checks)

    # 2c. Anisotropic Z-layer stress differentiation + SF >= 2.5 margin
    z_layer_fams = 0
    sf_total = 0
    sf_25_hits = 0
    for rep in fam_reports.values():
        has_z = False
        for sr in rep.champion_eval["stress"]:
            sf_total += 1
            if sr.get("governing_mode") == "Z_LAYER_INTERLAYER":
                has_z = True
            if float(sr.get("min_sf") or 0.0) >= 2.5:
                sf_25_hits += 1
        if has_z:
            z_layer_fams += 1
    c2c = (sf_25_hits / max(1, sf_total)) * (1.0 if z_layer_fams >= 2 else 0.5)

    # 2d. KD-tree witness accuracy + monotonic failure reduction across mutation steps
    witness_ok = (sum(1 for wd in witness_diffs if wd <= 0.08) / max(1, len(witness_diffs))) if witness_diffs else 0.0
    mono_checks = 0
    mono_ok = 0
    for rep in fam_reports.values():
        for i in range(len(rep.rounds) - 1):
            mono_checks += 1
            f_prev = len(rep.rounds[i]["failures"])
            f_next = len(rep.rounds[i + 1]["failures"])
            if f_next < f_prev or rep.rounds[i + 1]["score_100"] > rep.rounds[i]["score_100"]:
                mono_ok += 1
    c2d = 0.5 * witness_ok + 0.5 * (mono_ok / max(1, mono_checks))
    p2_phys = 0.25 * (c2a + c2b + c2c + c2d)

    # ------------------------------------------------------------------
    # Pillar 3: bambu_cli_pip_zero_warning_score (20 pts)
    # ------------------------------------------------------------------
    total_kits = 0
    passed_kits = 0
    linked_ok_kits = 0
    kit_summaries: Dict[str, Any] = {}
    for fam, rep in fam_reports.items():
        kits = (rep.champion_eval.get("bambu_slicer") or {}).get("kits") or {}
        for pk in ("P2S", "A1M"):
            total_kits += 1
            ki = kits.get(pk) or {}
            sl = ki.get("slicer") or {}
            tmf_p = Path(ki["3mf"]) if ki.get("3mf") else None
            linked = bool(tmf_p and tmf_p.is_file() and _check_3mf_linked_arrays_intact(tmf_p))
            if linked and ki.get("single_plate"):
                linked_ok_kits += 1
            k_ok = bool(
                ki.get("passed")
                and ki.get("preset_ok")
                and ki.get("plate_audit_passed")
                and (not sl.get("skipped", True))
                and sl.get("ok")
                and int(sl.get("warning_count", 1)) == 0
                and float(sl.get("support_g", 1.0)) <= 0.01
            )
            if k_ok:
                passed_kits += 1
            kit_summaries[f"{fam}_{pk}"] = {
                "passed": k_ok,
                "preset": ki.get("preset"),
                "plate_audit_passed": ki.get("plate_audit_passed"),
                "linked_arrays_intact": linked,
                "warnings": sl.get("warnings"),
                "print_time_min": sl.get("print_time_min"),
                "filament_g": sl.get("filament_g"),
                "support_g": sl.get("support_g"),
            }
    c3a = passed_kits / max(1, total_kits)
    c3b = linked_ok_kits / max(1, total_kits)

    # 3c: Did R0 PIP Ratchet actually trigger a real Bambu floating-region warning AND get repaired to 0 warnings?
    r0_ratchet_fails = fam_reports["detent_ratchet_wheel"].r0_failures
    r0_had_bambu_float = any("BAMBU_FLOATING" in f or "BAMBU_SLICER" in f for f in r0_ratchet_fails)
    champ_ratchet_clean = bool(fam_reports["detent_ratchet_wheel"].champion_eval["bambu_slicer"].get("all_printers_passed"))
    c3c = 1.0 if (r0_had_bambu_float and champ_ratchet_clean) else (0.5 if champ_ratchet_clean else 0.0)
    p3_bambu = 0.60 * c3a + 0.20 * c3b + 0.20 * c3c

    # ------------------------------------------------------------------
    # Pillar 4: autolab_ferrari_integration_cleanliness (20 pts)
    # ------------------------------------------------------------------
    cold = _check_cold_import()
    ferrari_pass_all = all(
        bool((rep.champion_eval.get("ferrari_suite") or {}).get("qa_pass"))
        and float((rep.champion_eval.get("ferrari_suite") or {}).get("ferrari_score") or 0.0) >= 95.0
        for rep in fam_reports.values()
    )
    sess_rt = _check_autolab_session_roundtrip(STAGING_DIR, fam_reports)
    fence = _check_fence_and_guardrails()
    p4_clean = 0.25 * (
        (1.0 if cold["passed"] else 0.0)
        + (1.0 if ferrari_pass_all else 0.0)
        + (1.0 if sess_rt["passed"] else 0.0)
        + (1.0 if fence["passed"] else 0.0)
    )

    score_s = round(35.0 * p1_rate + 25.0 * p2_phys + 20.0 * p3_bambu + 20.0 * p4_clean, 3)

    dashboard_png = amd.render_convergence_dashboard(
        fam_reports,
        STAGING_DIR / "convergence_dashboard.png",
    )

    summary = {
        "score_S": score_s,
        "dashboard_png": str(dashboard_png),
        "pillars": {
            "three_family_autonomous_convergence_rate": round(p1_rate, 4),
            "kinematic_and_compliant_physics_accuracy": round(p2_phys, 4),
            "bambu_cli_pip_zero_warning_score": round(p3_bambu, 4),
            "autolab_ferrari_integration_cleanliness": round(p4_clean, 4),
        },
        "weighted_contributions": {
            "convergence_35": round(35.0 * p1_rate, 2),
            "physics_25": round(25.0 * p2_phys, 2),
            "bambu_cli_20": round(20.0 * p3_bambu, 2),
            "integration_20": round(20.0 * p4_clean, 2),
        },
        "convergence_details": conv_details,
        "physics_details": {
            "c2a_goldilocks": round(c2a, 4),
            "mean_clearance_dev_mm": round(mean_dev_mm, 4),
            "c2b_flexure_truth": round(c2b, 4),
            "c2c_z_layer_stress": round(c2c, 4),
            "z_layer_families": z_layer_fams,
            "c2d_witness_and_monotonic": round(c2d, 4),
            "max_witness_diff_mm": round(max(witness_diffs), 4) if witness_diffs else None,
        },
        "bambu_cli_details": {
            "c3a_6_of_6_kits": round(c3a, 4),
            "c3b_linked_arrays_single_plate": round(c3b, 4),
            "c3c_r0_floating_detected_and_repaired": round(c3c, 4),
            "r0_ratchet_bambu_floating_triggered": r0_had_bambu_float,
            "kits": kit_summaries,
        },
        "integration_details": {
            "cold_import": cold,
            "ferrari_all_pass_ge95": ferrari_pass_all,
            "autolab_session_roundtrip": sess_rt,
            "fence_guardrails": fence,
        },
        "champion_artifacts": {fam: rep.artifacts for fam, rep in fam_reports.items()},
        "elapsed_s": round(time.time() - t0, 2),
    }

    report_path = STAGING_DIR / "benchmark_d1_report.json"
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    heartbeat(STAGING_DIR, "benchmark_done", f"S={score_s:.2f}")
    return summary


if __name__ == "__main__":
    res = run_benchmark()
    print(json.dumps(res, indent=2))
