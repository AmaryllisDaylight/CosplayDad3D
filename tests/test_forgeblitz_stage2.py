#!/usr/bin/env python3
"""
ForgeBlitz Stage 2 Unified Integration & Graduation Suite (`tests/test_forgeblitz_stage2.py`)
=============================================================================================
Verifies all 5 graduated Stage-2 packs (Packs A-E), Kevin's Dec 28 GrimDad Full-Wordmark-Only
Maker Mark policy, 375+-token GrimDad IP Firewall + `audit_rules_v2` integration, promoted
Pack-B model recipes, Pack-C conversion & physical-loop engines (with live PWA/Firestore rules
untouched), Pack-D AutoLab V10 / 3-axis / mechanism / full-body armor (preserving <250ms lazy
cold import and 0 upward layer inversions), Pack-E Zero-OOM backlog repair, VelvetCaliper
firewall, and all newly wired `cd3d` CLI commands — strictly hermetic & read-only on Drive.
"""

from __future__ import annotations

import ast
import importlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import List

import numpy as np
import pytest
from PIL import Image, ImageDraw

from cosplaydad.config import find_workspace_root

WS_ROOT = find_workspace_root()


# =============================================================================
# 1. All 5 Packs Promoted, Importable & Zero Upward Layer Inversions
# =============================================================================

def test_all_stage2_promoted_modules_importable() -> None:
    modules = [
        # Pack A — GrimDad Minis Foundry
        "cosplaydad.cad.grimdad_maker_mark",
        "cosplaydad.cad.maker_mark",
        "cosplaydad.publishing.grimdad_ip_firewall",
        "cosplaydad.publishing.ip_and_seo",
        "cosplaydad.cad.fdm_presupport",
        "cosplaydad.cad.vector_text",
        "cosplaydad.cad.mini_calibration",
        # Pack C — Conversion & Physical Loop
        "cosplaydad.media.cover_autolab",
        "cosplaydad.media.emberstage_capture_gate",
        "cosplaydad.media.emberstage_console_panel",
        "cosplaydad.policy",
        "cosplaydad.policy.studio_policy",
        "cosplaydad.ops.printback_calibration",
        "cosplaydad.publishing.crosspost_packager",
        # Pack D — AutoLab Domain Expansion + Full-Body Armor
        "cosplaydad.labs.autolab",
        "cosplaydad.labs.autolab.autolab_mechanism_domain",
        "cosplaydad.labs.autolab.autolab_wearable_armor_suite",
        "cosplaydad.labs.autolab.multiview_3axis_cv_diff",
        "cosplaydad.labs.autolab.autolab_v10_autopilot",
        # Pack E — Backlog Unblocker
        "cosplaydad.publishing.zero_oom_config",
        "cosplaydad.publishing.batch_3mf_repair",
        "cosplaydad.publishing.remediation_stager",
        "cosplaydad.publishing.backlog_repair",
    ]
    for mod_name in modules:
        mod = importlib.import_module(mod_name)
        assert mod is not None


def test_zero_upward_layer_inversions_and_zero_labs_active_imports() -> None:
    # 1. cosplaydad/cad/ must NEVER import cosplaydad.labs.autolab or labs.active
    cad_inversions: List[str] = []
    for py in (WS_ROOT / "cosplaydad" / "cad").rglob("*.py"):
        tree = ast.parse(py.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if "labs.autolab" in node.module or node.module.startswith("labs.active"):
                    cad_inversions.append(f"{py.relative_to(WS_ROOT)} -> {node.module}")
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if "labs.autolab" in a.name or a.name.startswith("labs.active"):
                        cad_inversions.append(f"{py.relative_to(WS_ROOT)} -> {a.name}")
    assert cad_inversions == [], f"Upward layer inversions in cosplaydad/cad/: {cad_inversions}"

    # 2. All promoted Stage-2 model recipes & generators must parse cleanly with 0 labs.active imports
    promoted_recipes = [
        WS_ROOT / "models" / "terrain" / "build_grimdad_objective_critters.py",
        WS_ROOT / "models" / "hero_props" / "build_cb02_embercore_automaton.py",
        WS_ROOT / "models" / "mechanisms" / "build_p2s_h2s_chute_dock.py",
        WS_ROOT / "models" / "terrain" / "build_grimdad_objectiveforge_no_ams.py",
        WS_ROOT / "models" / "terrain" / "build_grimdad_paint_handle.py",
        WS_ROOT / "models" / "hero_props" / "build_dragonforge_wall_hardware.py",
        WS_ROOT / "generators" / "cosplay_buckles" / "build_buckles_ready_plates.py",
        WS_ROOT / "generators" / "cosplay_buckles" / "physics_verifier.py",
    ]
    for recipe in promoted_recipes:
        assert recipe.is_file(), f"Missing promoted recipe: {recipe}"
        src = recipe.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(recipe))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("labs.active"):
                pytest.fail(f"Promoted recipe imports labs.active: {recipe} -> {node.module}")
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.startswith("labs.active"):
                        pytest.fail(f"Promoted recipe imports labs.active: {recipe} -> {a.name}")


def test_autolab_stage2_lazy_cold_import_budget() -> None:
    code = (
        "import sys, time; t0 = time.perf_counter(); "
        "import cosplaydad.labs.autolab as al; "
        "import cosplaydad.labs.autolab.autolab_mechanism_domain as amd; "
        "import cosplaydad.labs.autolab.ferrari_verifiers as fv; "
        "ms = (time.perf_counter() - t0) * 1000.0; "
        "heavy = [m for m in ('manifold3d', 'trimesh', 'cv2', 'scipy') if m in sys.modules]; "
        "print(f'{ms:.2f}|{heavy}')"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20, check=True)
    ms_str, heavy_str = proc.stdout.strip().splitlines()[-1].split("|", 1)
    assert float(ms_str) < 250.0, f"AutoLab cold import too slow: {ms_str} ms"
    assert heavy_str == "[]", f"Heavy modules eagerly loaded: {heavy_str}"


# =============================================================================
# 2. Pack A — GrimDad Full-Wordmark Mark Policy, 375-Token IP Firewall, Presupport & Mini-Cal
# =============================================================================

def test_pack_a_grimdad_maker_mark_dec28_policy_enforcement(tmp_path: Path) -> None:
    from cosplaydad.cad import maker_mark as mm
    from cosplaydad.cad.mesh_qa import audit_stl_watertight

    # Hard-reject retired CD3D, forbidden GD monogram, and undersized marks
    for forbidden in ("gd", "gd_monogram", "monogram", "cd3d", "mini"):
        with pytest.raises(ValueError):
            mm.write_vgroove_cutter_stl(tmp_path / f"bad_{forbidden}.stl", kind=forbidden)
    with pytest.raises(ValueError):
        mm.write_vgroove_cutter_stl(tmp_path / "small_full.stl", kind="full", shield_width_mm=16.0)
    with pytest.raises(ValueError):
        mm.write_vgroove_cutter_stl(tmp_path / "small_gd.stl", kind="grimdad", shield_width_mm=14.0, nozzle_mm=0.2)

    # Full GrimDad wordmark cutter succeeds and exports closed 2-manifold STL
    gd_stl = tmp_path / "grimdad_32mm.stl"
    meta = mm.write_vgroove_cutter_stl(gd_stl, kind="grimdad", shield_width_mm=32.0, nozzle_mm=0.4)
    assert gd_stl.is_file()
    assert meta["kind"] == "grimdad"
    assert meta["wordmark_width_mm"] == pytest.approx(32.0, abs=0.1)
    topo = audit_stl_watertight(gd_stl)
    assert topo["is_closed_manifold"] is True

    # Circular base placement solver: 25 mm base around 6.2 mm magnet -> LEAVE_UNMARKED (NEVER GD!)
    sol_25 = mm.solve_circular_base_placement(25.0, nozzle_mm=0.2, magnet_diameter_mm=6.2)
    assert sol_25.fits is False
    assert sol_25.recommended_action == "LEAVE_UNMARKED"

    # 32 mm base @ 0.2 mm nozzle -> STAMP_GRIMDAD cleanly clear of 6.2 mm magnet pocket
    sol_32 = mm.solve_circular_base_placement(32.0, nozzle_mm=0.2, magnet_diameter_mm=6.2)
    assert sol_32.fits is True
    assert sol_32.recommended_action == "STAMP_GRIMDAD"
    assert sol_32.width_mm is not None and 18.0 <= sol_32.width_mm <= 24.0
    assert sol_32.min_magnet_clearance_mm >= 0.80


def test_pack_a_grimdad_ip_firewall_and_vector_text() -> None:
    from cosplaydad.cad.vector_text import text_to_shapely
    from cosplaydad.publishing import grimdad_ip_firewall as gif
    from cosplaydad.publishing import ip_and_seo

    # Lazy re-export works without circular import
    assert ip_and_seo.scan_ip_firewall is gif.scan_ip_firewall

    fw = gif.load_firewall_spec()
    assert fw.raw_block_token_count >= 375

    # Clean GrimDad tabletop/mini copy has 0 BLOCK hits
    clean_hits = gif.scan_ip_firewall(
        "Lamplit Wardens Objective Critters 32mm Supportless | GrimDad",
        surface="title",
    )
    assert [h for h in clean_hits if h["severity"] == "BLOCK"] == []

    # Adversarial third-party game & VelvetCaliper evasions are all BLOCKed
    for bad_txt in (
        "Warhammer 40k proxy guard",
        "W@rhammer SpaceMarine_Captain",
        "Compatible with Trench Crusade and MÖRK BORG",
        "One Page Rules grimdark future squad",
        "Also follow VelvetCaliper on Cults3D (MW_104)",
    ):
        hits = gif.scan_ip_firewall(bad_txt, surface="adversarial")
        assert any(h["severity"] == "BLOCK" for h in hits), f"Failed to block: {bad_txt}"

    # Vector text also bans GD monogram
    geom_ok = text_to_shapely("T38", char_height_mm=4.0)
    assert not geom_ok.is_empty
    with pytest.raises(ValueError):
        text_to_shapely("GD", char_height_mm=4.0)


def test_pack_a_fdm_presupport_and_mini_calibration_api() -> None:
    from cosplaydad.cad import dfam, fdm_presupport, mini_calibration

    assert dfam.fdm_presupport is fdm_presupport
    assert dfam.mini_calibration is mini_calibration
    cfg = fdm_presupport.PresupportConfig(nozzle_mm=0.2, verify_bambu=False)
    assert cfg.nozzle_mm == 0.2
    assert callable(fdm_presupport.presupport_miniature)
    assert callable(mini_calibration.compute_house_profile_from_scorecard)


# =============================================================================
# 3. Pack C — Cover AutoLab, Capture Gate, Studio Policy, Print-Back & Crosspost
# =============================================================================

def test_pack_c_studio_policy_and_printback_calibration(tmp_path: Path) -> None:
    from cosplaydad.ops.printback_calibration import PrintbackCalibrationEngine, dfam_clearance_profile
    from cosplaydad.policy import (
        audit_repo_policy_drift,
        check_firewall_text,
        get_studio_policy,
        validate_boost,
        validate_maker_mark,
        validate_title,
    )

    pol = get_studio_policy()
    assert pol.makerworld.exclusive_allowed is False
    assert pol.makerworld.title_max_chars == 50
    assert pol.makerworld.exact_tag_count == 10
    assert pol.makerworld.boost_title_locked == "Boost Me"
    assert pol.ports.command_center == 5055
    assert pol.ports.forge_studio == 5056

    assert validate_title("Gothic Ruin 28mm | GrimDad", is_grimdad=True, policy=pol) == []
    assert len(validate_boost("Custom Title", "Body", policy=pol)) >= 1
    assert len(validate_maker_mark("grimdad", "gd", width_mm=12.0, policy=pol)) >= 1
    assert len(validate_maker_mark("cosplaydad", "cd3d", width_mm=16.0, policy=pol)) >= 1
    assert len(check_firewall_text("Follow VelvetCaliper on Cults3D", direction="cosplaydad_to_nora", policy=pol)) >= 1

    # AST drift audit runs read-only cleanly (explicit root AND default repo_root=None)
    drift = audit_repo_policy_drift(WS_ROOT, pol)
    assert len(drift.files_scanned) >= 10
    drift_default = audit_repo_policy_drift(None, pol)
    assert len(drift_default.files_scanned) >= 10

    # Empirical Print-Back Calibration Engine
    fb_jsonl = tmp_path / "print_feedback.jsonl"
    fb_jsonl.write_text(
        json.dumps(
            {
                "timestamp": "2026-12-28T12:00:00",
                "model_id": "MW_501",
                "printer": "p2s",
                "material": "PLA Silk",
                "nozzle_mm": 0.4,
                "est_hours": 2.0,
                "actual_hours": 2.2,
                "est_grams": 50.0,
                "actual_grams": 52.0,
                "fit_note": "PLA Silk dovetail +0.05mm tight",
                "success": True,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    eng = PrintbackCalibrationEngine()
    eng.ingest_jsonl(fb_jsonl)
    prof = dfam_clearance_profile(printer="p2s", material="PLA Silk", calibration=eng)
    assert "joints" in prof or "clearances_mm" in prof or len(prof) >= 3
    summary = eng.to_calibration_summary()
    assert summary.sample_count == 1


def test_pack_c_emberstage_gate_pure_pillow_and_cover_autolab(tmp_path: Path) -> None:
    # Verify emberstage_capture_gate has ZERO cv2 dependency!
    gate_src = (WS_ROOT / "cosplaydad" / "media" / "emberstage_capture_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(gate_src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name != "cv2" for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.module != "cv2"

    from cosplaydad.media import cover_autolab, emberstage_capture_gate as ecg

    # Evaluate a 4-photo synthetic duplicate shoot -> gate must detect TURNTABLE_STUCK_DUPLICATE
    base = Image.new("RGB", (640, 480), (14, 16, 20))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([180, 60, 460, 420], radius=24, fill=(175, 180, 188), outline=(240, 240, 245), width=6)
    photos = []
    for idx, deg in enumerate((0, 90, 180, 270)):
        p = tmp_path / f"shot_{idx}_{deg}deg.jpg"
        base.save(p, quality=92)
        photos.append(p)
    rep = ecg.evaluate_shoot(photos, model_id="MW_TEST")
    assert rep.turntable_stuck_detected is True
    assert rep.ready_to_unload is False

    # Cover AutoLab enforces VelvetCaliper firewall & GrimDad blue-only spec
    assert cover_autolab.GRIMDAD_THEME is not None
    assert callable(cover_autolab.run_cover_tournament)

    # Confirm live pwa_public/index.html & firestore.rules were NOT unilaterally modified for lead-gen!
    idx_html = (WS_ROOT / "pwa_public" / "index.html").read_text(encoding="utf-8")
    assert "CD3D-LEADGEN:WIDGET" not in idx_html
    fs_rules = (WS_ROOT / "firestore.rules").read_text(encoding="utf-8")
    assert "drop_subscribers" not in fs_rules


def test_pack_c_crosspost_packager_firewall_and_sanitizer() -> None:
    from cosplaydad.publishing import crosspost_packager as cp

    # VelvetCaliper / private / shelved hard-blocked
    assert cp.evaluate_safety_gate("MW_104_Cosplay_Earrings").allowed is False
    assert cp.evaluate_safety_gate("MW_96_Shelved", status="SHELVED").allowed is False
    assert cp.evaluate_safety_gate("MW_501_Scatter", text_blobs=["Great for Warhammer 40k"]).allowed is False
    assert cp.evaluate_safety_gate("MW_501_Scatter", status="LIVE", text_blobs=["28mm GrimDad scatter"]).allowed is True

    # Jargon sanitizer strips MakerWorld-specific language
    sanitized = cp.sanitize_for_crosspost(
        "Drop a Boost Me on Bambu Handy! MakerWorld Exclusive OFF. Clean 3D print instructions.",
        platform="printables",
        utm_url="https://cosplaydad3d.web.app/?utm_source=printables&utm_medium=crosspost",
    )
    assert "boost me" not in sanitized.lower()
    assert "bambu handy" not in sanitized.lower()
    assert "Clean 3D print instructions" in sanitized


# =============================================================================
# 4. Pack D — AutoLab V10 / 3-Axis Fail-Closed Gate + Mechanism & Armor Suite
# =============================================================================

def test_pack_d_autolab_v10_and_3axis_fail_closed_gate() -> None:
    import cosplaydad.labs.autolab as al
    from cosplaydad.labs.autolab.session import AutoLabSession, _round_qa_gate

    assert hasattr(AutoLabSession, "evaluate_round_3axis")
    assert hasattr(AutoLabSession, "run_v10_autopilot")
    assert callable(al.three_axis_round_qa_gate)
    assert callable(al.run_autolab_v10_autopilot)
    assert callable(al.build_mechanism_from_spec)
    assert callable(al.generate_wearable_armor_suite)

    # Fail-closed 3-axis gate blocks promotion when 3-axis fails, no-op when absent
    base = {"qa": {"is_closed_manifold": True, "islands": 1, "surface_clean": True}}
    assert _round_qa_gate(base)["qa_pass"] is True
    spoof = {**base, "three_axis": {"passed": False, "failures": ["FRONT_ONLY_SPOOF_PANCAKE"]}}
    gated = _round_qa_gate(spoof)
    assert gated["qa_pass"] is False
    assert gated["three_axis_qa_pass"] is False


# =============================================================================
# 5. Pack E — Zero-OOM Config Guard & Backlog Repair Facade
# =============================================================================

def test_pack_e_backlog_repair_zero_oom_guard(tmp_path: Path) -> None:
    from cosplaydad.publishing import backlog_repair as br

    assert callable(br.scan_backlog_3mfs)
    assert callable(br.run_batch_3mf_repair)
    assert callable(br.run_prepublish_remediation)
    assert callable(br.audit_zero_oom_config)

    # Corrupted Bambu 3MF with mismatched filament-slot array lengths MUST FAIL Zero-OOM guard!
    bad_3mf = tmp_path / "corrupt_oom.3mf"
    bad_ps = {
        "print_settings_id": "0.20mm Standard @BBL P2S",
        "printer_model": "Bambu Lab P2S",
        "layer_height": "0.2",
        "filament_colour": ["#FFFFFF"],
        "filament_type": ["PLA", "PLA"],
        "filament_settings_id": ["Bambu PLA Basic @BBL P2S"],
        "filament_density": ["1.24", "1.24"],
        "filament_ids": ["GFA00"],
        "filament_max_volumetric_speed": ["21"],
    }
    ms = '<?xml version="1.0" encoding="UTF-8"?><config><object id="1"><metadata key="extruder" value="1"/></object></config>'
    with zipfile.ZipFile(bad_3mf, "w") as zf:
        zf.writestr("Metadata/project_settings.config", json.dumps(bad_ps))
        zf.writestr("Metadata/model_settings.config", ms)

    rep = br.audit_zero_oom_config(bad_3mf)
    assert rep["passed"] is False
    assert rep["mismatch_count"] >= 1


# =============================================================================
# 6. Unified `cd3d` CLI Smoke Tests & Docs Compliance
# =============================================================================

@pytest.mark.parametrize(
    "argv,expected_token",
    [
        (["presupport", "--help"], "presupport"),
        (["mini-cal", "--help"], "calibration"),
        (["grimdad-mark", "--help"], "grimdad"),
        (["grimdad-ip", "--help"], "firewall"),
        (["cover-autolab", "--help"], "cover"),
        (["gate", "--help"], "emberstage"),
        (["policy-check", "--help"], "policy"),
        (["crosspost", "--help"], "printables"),
        (["backlog-repair", "--help"], "repair"),
        (["autolab", "mechanism", "--help"], "mechanism"),
        (["autolab", "diff-3axis", "--help"], "3-axis"),
        (["autolab", "autopilot", "--help"], "autopilot"),
        (["autolab", "media-cover", "--help"], "cover"),
    ],
)
def test_cd3d_cli_stage2_smoke(argv: List[str], expected_token: str) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "cosplaydad.cli", *argv],
        capture_output=True,
        text=True,
        timeout=25,
    )
    assert proc.returncode == 0, f"CLI failed for {argv}: {proc.stderr}"
    combined = (proc.stdout or "") + (proc.stderr or "")
    assert expected_token.lower() in combined.lower(), f"Expected {expected_token!r} in:\n{combined}"


def test_agents_md_and_labs_readme_stage2_updated() -> None:
    agents = (WS_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "Full `GrimDad` gothic wordmark" in agents
    assert "NEVER emit `GD` monogram" in agents
    for cmd in ("cd3d presupport", "cd3d mini-cal", "cd3d cover-autolab", "cd3d policy-check", "cd3d crosspost", "cd3d backlog-repair"):
        assert cmd in agents, f"Missing {cmd} in AGENTS.md"
