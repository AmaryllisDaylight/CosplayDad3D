#!/usr/bin/env python3
"""
Hermetic & Real-Slicer Test Suite for AutoLab `domain="mechanism"` (`test_autolab_mechanism_domain.py`)
========================================================================================================
Covers:
  1. Cold-import discipline (< 200 ms, zero eager heavy CAD imports) & Studio guardrails
  2. All 3 deliberately flawed R0 seeds genuinely FAIL on real physics checks
  3. Closed-loop `MechanismAutoLabRunner` autonomously mutates & converges all 3 families:
     - `twist_iris_shutter`   (6-blade iris + 36T/12T involute gear + Z-layer pins)
     - `compliant_snap_clasp` (1" webbing clasp + dual compliant PLA arms < 2.0% strain)
     - `detent_ratchet_wheel` (PIP captive 45° bearing + compliant pawl + Z-layer thumb post)
  4. Real Bambu Studio CLI (`bambu-studio.exe`) zero-warning, zero-support, dual-bed (P2S + A1M) `.3mf` gate
  5. Official Wave-1 `DomainVerifierRegistry.verify("mechanism", ...)` & `AutoLabSession` fail-closed gate
  6. Custom third-party family registration & CLI smoke test
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Dict

import pytest

SPRINT_DIR = Path(__file__).resolve().parent
if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))

import autolab_mechanism_domain as amd  # noqa: E402


# ==============================================================================
# 1. Cold-Import Discipline & Studio Guardrails
# ==============================================================================
def test_cold_import_fast_and_stdlib_only() -> None:
    code = (
        "import sys, time; "
        f"sys.path.insert(0, {str(SPRINT_DIR)!r}); "
        "t0 = time.perf_counter(); "
        "import autolab_mechanism_domain as amd; "
        "ms = (time.perf_counter() - t0) * 1000.0; "
        "heavy = [m for m in ('manifold3d', 'trimesh', 'cv2', 'scipy', 'numpy') if m in sys.modules]; "
        "print(f'{ms:.2f}|{heavy}')"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20, check=True)
    ms_s, heavy_s = proc.stdout.strip().splitlines()[-1].split("|", 1)
    assert float(ms_s) < 200.0, f"Cold import too slow: {ms_s} ms"
    assert heavy_s == "[]", f"Eager heavy imports found: {heavy_s}"


def test_velvetcaliper_and_retired_cd3d_guardrails() -> None:
    with pytest.raises(PermissionError):
        amd.MechanismSpec(family="twist_iris_shutter", params={}, name="MW_104_VelvetCaliper_Iris")
    with pytest.raises(PermissionError):
        amd.assert_public_ip_and_brand_clean("Cults3D_Paid_Clasp")
    with pytest.raises(ValueError):
        amd.assert_public_ip_and_brand_clean("Clasp_CD3D_Stamp")
    amd.assert_public_ip_and_brand_clean("COSPLAY_DAD_3D_Iris_Shutter")


# ==============================================================================
# 2. Closed-Loop Autonomous Convergence From Flawed R0 Seeds (All 3 Families)
# ==============================================================================
@pytest.fixture(scope="module")
def converged_reports(tmp_path_factory: pytest.TempPathFactory) -> Dict[str, amd.MechanismConvergenceReport]:
    root = tmp_path_factory.mktemp("mech_domain_conv")
    runner = amd.MechanismAutoLabRunner()
    out: Dict[str, amd.MechanismConvergenceReport] = {}
    for fam in amd.SUPPORTED_MECHANISM_FAMILIES:
        spec = amd.default_flawed_r0_spec(fam)
        out[fam] = runner.optimize(
            spec,
            root / fam,
            max_iters=6,
            slicer_mode="smart",
            slicer_timeout_s=120,
            run_ferrari=True,
        )
    return out


@pytest.mark.parametrize("family", amd.SUPPORTED_MECHANISM_FAMILIES)
def test_flawed_r0_seed_genuinely_fails_then_converges(
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
    family: str,
) -> None:
    rep = converged_reports[family]
    assert rep.r0_passed is False, f"{family}: R0 seed should genuinely fail!"
    assert len(rep.r0_failures) >= 2, f"{family}: expected >=2 real R0 failures, got {rep.r0_failures}"
    assert rep.converged is True, f"{family}: failed to converge! champ failures={rep.champion_eval['failures']}"
    assert len(rep.mutations) >= 1, f"{family}: expected >=1 autonomous mutation step"
    assert Path(rep.ledger_path).is_file()


@pytest.mark.parametrize("family", amd.SUPPORTED_MECHANISM_FAMILIES)
def test_champion_kinematics_zero_clash_and_goldilocks_clearance(
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
    family: str,
) -> None:
    ce = converged_reports[family].champion_eval
    assert ce["topology"]["watertight_pass"] is True
    assert ce["topology"]["open_edges"] == 0
    assert ce["topology"]["nonmanifold_edges"] == 0

    kin = ce["kinematic"]
    assert kin["n_poses"] >= 21
    assert kin["collision_free"] is True
    assert float(kin["total_interference_mm3"]) <= 1e-3

    for pr in kin["pairs"]:
        d = float(pr["d_min_mm"])
        assert float(pr["max_interference_mm3"]) <= 1e-4, pr
        assert d >= 0.22, f"{family} pair {pr['pair']} FUSE_RISK: {d}"
        if not pr["flex_pair"]:
            assert d <= 0.55, f"{family} pair {pr['pair']} RATTLE_TOO_LOOSE: {d}"
        assert 0.25 <= d <= 0.45, f"{family} pair {pr['pair']} outside Goldilocks [0.25, 0.45]: {d}"
        w = pr.get("witness") or {}
        if w.get("kd_sample_gap_mm") is not None:
            assert abs(float(w["kd_sample_gap_mm"]) - d) <= 0.08, f"{family} witness mismatch: {w} vs {d}"


@pytest.mark.parametrize("family", ("compliant_snap_clasp", "detent_ratchet_wheel"))
def test_compliant_flexure_strain_repaired_below_2pct(
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
    family: str,
) -> None:
    rep = converged_reports[family]
    r0_max = max(float(f["peak_strain_pct"]) for f in rep.rounds[0]["flexures"])
    assert r0_max > 3.0, f"{family}: R0 seed should exceed 3.0% strain, got {r0_max}%"

    ch_flex = rep.champion_eval["flexures"]
    assert ch_flex, f"{family}: missing flexure reports"
    for f in ch_flex:
        assert f["bottomed_out"] is False
        assert f["strain_pass"] is True
        eps = float(f["peak_strain_pct"])
        assert 0.4 <= eps < 2.0, f"{family} flexure {f['name']} out of elastic range: {eps}%"
        # Cross-check exact Euler-Bernoulli formula
        eps_cf = 100.0 * 1.5 * float(f["thickness_mm"]) * float(f["max_deflection_mm"]) / (float(f["length_mm"]) ** 2)
        assert eps == pytest.approx(eps_cf, abs=0.02)


@pytest.mark.parametrize("family", amd.SUPPORTED_MECHANISM_FAMILIES)
def test_anisotropic_fdm_stress_safety_factor_ge_2(
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
    family: str,
) -> None:
    ce = converged_reports[family].champion_eval
    assert ce["stress"], f"{family}: expected >=1 anisotropic stress case"
    for sr in ce["stress"]:
        assert sr["ok"] is True
        assert float(sr["min_sf"]) >= 2.0, f"{family} weak neck: {sr}"


@pytest.mark.parametrize("family", amd.SUPPORTED_MECHANISM_FAMILIES)
def test_real_bambu_cli_dual_bed_zero_warnings_zero_supports(
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
    family: str,
) -> None:
    rep = converged_reports[family]
    bambu = rep.champion_eval["bambu_slicer"]
    assert bambu["all_printers_passed"] is True, bambu

    assert Path(rep.artifacts["combined_stl"]).is_file()
    for pk, expected_preset in (("P2S", "0.20mm Standard @BBL P2S"), ("A1M", "0.20mm Standard @BBL A1M")):
        ki = bambu["kits"][pk]
        assert ki["fits_bed"] is True
        assert ki["single_plate"] is True
        assert ki["preset"] == expected_preset
        assert ki["plate_audit_passed"] is True, ki["plate_audit_failures"]
        sl = ki["slicer"]
        assert sl["skipped"] is False
        assert sl["ok"] is True, sl
        assert int(sl["warning_count"]) == 0, sl["warnings"]
        assert float(sl["support_g"]) <= 0.01, sl

        # Verify champion .3mf artifact exists & preserves intact Bambu linked filament arrays
        tmf_p = Path(rep.artifacts[f"3mf_{pk.lower()}"])
        assert tmf_p.is_file()
        with zipfile.ZipFile(tmf_p, "r") as zf:
            ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        arr_lens = {len(ps[k]) for k in ("filament_colour", "filament_type", "filament_settings_id") if isinstance(ps.get(k), list)}
        assert len(arr_lens) == 1


# ==============================================================================
# 3. AutoLab Ferrari & Session Integration Cleanliness
# ==============================================================================
@pytest.mark.parametrize("family", amd.SUPPORTED_MECHANISM_FAMILIES)
def test_champion_passes_official_autolab_ferrari_mechanism_suite(
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
    family: str,
) -> None:
    fs = converged_reports[family].champion_eval["ferrari_suite"]
    assert fs is not None
    assert fs["domain"] == "mechanism"
    assert fs["qa_pass"] is True, fs["failures"]
    assert float(fs["ferrari_score"]) >= 95.0


def test_autolab_session_fail_closed_roundtrip(
    tmp_path: Path,
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
) -> None:
    from PIL import Image
    from cosplaydad.labs.autolab.session import AutoLabSession

    concept = tmp_path / "concept.png"
    Image.new("RGB", (64, 64), (160, 160, 160)).save(concept)
    sess = AutoLabSession(tmp_path / "sess", asset_id="mech_session_test", concept_img=concept, domain="mechanism")

    r0_res = amd.evaluate_mechanism_in_autolab_session(
        sess, "R0", amd.default_flawed_r0_spec("compliant_snap_clasp"), run_slicer=False
    )
    assert r0_res["qa"]["qa_pass"] is False
    assert r0_res["ferrari_qa_pass"] is False

    c_spec = amd.MechanismSpec(
        family="compliant_snap_clasp",
        params=converged_reports["compliant_snap_clasp"].champion_params,
        name="compliant_snap_clasp",
    )
    c_res = amd.evaluate_mechanism_in_autolab_session(sess, "R1", c_spec, run_slicer=False)
    assert c_res["qa"]["qa_pass"] is True
    assert c_res["ferrari_qa_pass"] is True


def test_mutator_tightens_excessive_rattle_clearance() -> None:
    """Prove deterministic mutator handles BOTH too-tight (FUSE) and too-loose (RATTLE > 0.55 mm)."""
    mut = amd.MechanismAutoMutator()
    loose_spec = amd.MechanismSpec(
        family="compliant_snap_clasp",
        params={**amd.SnapClaspParams().to_dict(), "clearance_mm": 0.72},
    )
    fake_ev = amd.MechanismRoundEvaluation(
        round_idx=0,
        round_id="R0",
        family="compliant_snap_clasp",
        params=loose_spec.params,
        passed=False,
        score_100=45.0,
        kinematic={
            "pairs": [
                {"pair": "male_rigid|female_socket", "flex_pair": False, "d_min_mm": 0.72, "max_interference_mm3": 0.0}
            ]
        },
        failures=["RATTLE_TOO_LOOSE: male_rigid|female_socket d_min=0.7200 mm > 0.55 mm"],
    )
    next_spec, step = mut.mutate(loose_spec, fake_ev, 1)
    assert next_spec.params["clearance_mm"] < 0.55
    assert next_spec.params["clearance_mm"] >= 0.25
    assert "clearance_mm" in step.param_deltas


def test_mechanism_cli_help_clean() -> None:
    proc = subprocess.run(
        [sys.executable, str(SPRINT_DIR / "autolab_mechanism_domain.py"), "--help"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert proc.returncode == 0
    assert "--family" in proc.stdout
    assert "twist_iris_shutter" in proc.stdout


def test_r0_ratchet_triggers_real_bambu_floating_warning_and_repairs(
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
) -> None:
    rep = converged_reports["detent_ratchet_wheel"]
    assert any("BAMBU_FLOATING" in f or "BAMBU_SLICER" in f for f in rep.r0_failures), (
        f"Expected real Bambu CLI floating-region failure on R0 ratchet, got {rep.r0_failures}"
    )
    assert rep.champion_params["pawl_overhang_deg"] >= 45.0
    assert rep.champion_eval["bambu_slicer"]["all_printers_passed"] is True


def test_custom_registered_family_autonomous_convergence(tmp_path: Path) -> None:
    """Prove `MechanismAutoLabRunner.register_family` optimizes arbitrary user mechanisms."""
    import manifold3d as mf
    from cosplaydad.cad import kinematic_stress as ksl
    from cosplaydad.cad.parts import mech_lego as ml

    def build_custom_pin_slider(params: dict) -> ml.MechPrimitive:
        c = float(params.get("clearance_mm", 0.30))
        wall_t = float(params.get("wall_t_mm", 5.0))
        # Outer C-track block + sliding square peg riding with clearance `c`
        slot_hw = 5.0 + c
        track = ml.box(-14.0, 14.0, -10.0, 10.0, 0.0, wall_t) - ml.box(-15.0, 15.0, -slot_hw, slot_hw, -1.0, wall_t + 1.0)
        # Connect top/bottom rails at x=-14..-10 so track is 1 solid C-frame
        track = ml.union_all([track, ml.box(-18.0, -13.5, -10.0, 10.0, 0.0, wall_t)])
        slider = ml.box(-8.0, 8.0, -5.0, 5.0, 0.0, wall_t)

        def pose(t: float):
            return {"track": ksl.mat_identity(), "slider": ksl.mat_translate(10.0 * t, 0.0, 0.0)}

        model = ksl.KinematicModel(
            name="custom_pin_slider",
            bodies={"track": track, "slider": slider},
            pose_fn=pose,
            pairs=[("slider", "track")],
            design_clearance_mm=c,
        )
        sc = ksl.StressCase(name="slider_pry", axis=(1.0, 0.0, 0.0), root="min", tip_load_n=10.0, step_mm=1.5, target_sf=2.5)
        return ml.MechPrimitive(name="custom_pin_slider", model=model, print_parts=[track, slider], stress=[(slider, sc)], is_pip=False)

    runner = amd.MechanismAutoLabRunner()
    runner.register_family("custom_pin_slider", build_custom_pin_slider)
    bad_spec = amd.MechanismSpec(
        family="custom_pin_slider",
        params={"clearance_mm": 0.05, "wall_t_mm": 1.6},
    )
    rep = runner.optimize(bad_spec, tmp_path / "custom", max_iters=4, slicer_mode="off", run_ferrari=False)
    assert rep.r0_passed is False
    assert rep.converged is True
    assert 0.25 <= rep.champion_eval["kinematic"]["pairs"][0]["d_min_mm"] <= 0.45
    assert rep.champion_eval["stress"][0]["min_sf"] >= 2.0


def test_render_convergence_dashboard_png(
    tmp_path: Path,
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
) -> None:
    out_png = amd.render_convergence_dashboard(converged_reports, tmp_path / "dash.png")
    assert out_png.is_file()
    assert out_png.stat().st_size > 20_000


def test_verify_mechanism_3mf_kit_and_zero_ip_bleed(
    converged_reports: Dict[str, amd.MechanismConvergenceReport],
) -> None:
    banned_tokens = ("velvetcaliper", "cults3d", "warhammer", "games workshop", "mork borg", "trench crusade")
    for fam, rep in converged_reports.items():
        is_pip = bool(rep.champion_eval["printability"]["is_pip"])
        for pk in ("p2s", "a1m"):
            tmf_p = Path(rep.artifacts[f"3mf_{pk}"])
            v = amd.verify_mechanism_3mf_kit(tmf_p, is_pip=is_pip, run_slicer=False)
            assert v["passed"] is True, f"{fam}_{pk}: {v}"
            assert v["linked_arrays_intact"] is True
            with zipfile.ZipFile(tmf_p, "r") as zf:
                meta_txt = (
                    zf.read("Metadata/model_settings.config").decode("utf-8", errors="ignore")
                    + zf.read("Metadata/project_settings.config").decode("utf-8", errors="ignore")
                )
            low = meta_txt.lower()
            for tok in banned_tokens:
                assert tok not in low, f"IP/firewall bleed {tok!r} in {tmf_p.name}"
            assert "CD3D" not in meta_txt


def test_build_mechanism_from_spec_pipeline_and_cli_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cfg = amd.MechanismPipelineConfig(
        family="compliant_snap_clasp",
        start_from_flawed_seed=True,
        max_iters=4,
        slicer_mode="off",
    )
    rep = amd.build_mechanism_from_spec(tmp_path / "pipe_clasp", cfg)
    assert rep["r0_passed"] is False
    assert rep["converged"] is True

    # Test CLI entrypoint end-to-end in-process (inherits full lock wait without brittle 90s kill)
    capsys.readouterr()
    rc = amd.mechanism_cli([
        "--family",
        "compliant_snap_clasp",
        "--out",
        str(tmp_path / "cli_clasp"),
        "--flawed-seed",
        "--slicer-mode",
        "off",
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    parsed = json.loads(captured.out)
    assert parsed["converged"] is True
    assert parsed["r0_passed"] is False


