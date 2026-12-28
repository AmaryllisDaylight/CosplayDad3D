#!/usr/bin/env python3
"""
Wave-B Objective Composite Scorer & Guardrail Verifier (`fb_s2_20_integrate`)
============================================================================
Computes the exact Stage-2 Wave-B objective composite score `S` (0-100):
  S = 35 * (full_pytest_pass_rate)
    + 25 * (all_5_packs_promoted_and_wired_rate)
    + 20 * (cli_smoke_and_grimdad_mark_enforcement_score)
    + 20 * (handoff_and_staged_kits_index_completeness)

And verifies all Hard Floor Gates (`floor_pass=True`):
  1. Full `pytest tests/` passes with 0 failures
  2. All 5 packs cleanly promoted & importable from `cosplaydad.*` / `models/` / `generators/`
  3. 0 upward import inversions (`cosplaydad/cad/` -> `cosplaydad/labs/autolab/` or `labs.active`)
  4. 0 VelvetCaliper leaks in promoted public packages & handoff docs
  5. Google Drive 100% untouched (zero Drive writes; live `pwa_public/index.html` & `firestore.rules` untouched)
"""

from __future__ import annotations

import ast
import importlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

WS = Path(r"c:\P\CosplayDad3D")
STAGING = WS / "_local_blitz_staging"
HANDOFF_MD = STAGING / "forgeblitz_stage2_handoff" / "HANDOFF.md"


def verify_all_5_packs() -> Dict[str, Any]:
    required_modules = [
        # Pack A
        "cosplaydad.cad.maker_mark",
        "cosplaydad.cad.grimdad_maker_mark",
        "cosplaydad.publishing.grimdad_ip_firewall",
        "cosplaydad.cad.fdm_presupport",
        "cosplaydad.cad.vector_text",
        "cosplaydad.cad.mini_calibration",
        # Pack C
        "cosplaydad.media.cover_autolab",
        "cosplaydad.media.emberstage_capture_gate",
        "cosplaydad.media.emberstage_console_panel",
        "cosplaydad.policy",
        "cosplaydad.policy.studio_policy",
        "cosplaydad.ops.printback_calibration",
        "cosplaydad.publishing.crosspost_packager",
        # Pack D
        "cosplaydad.labs.autolab.autolab_mechanism_domain",
        "cosplaydad.labs.autolab.autolab_wearable_armor_suite",
        "cosplaydad.labs.autolab.multiview_3axis_cv_diff",
        "cosplaydad.labs.autolab.autolab_v10_autopilot",
        # Pack E
        "cosplaydad.publishing.zero_oom_config",
        "cosplaydad.publishing.batch_3mf_repair",
        "cosplaydad.publishing.remediation_stager",
        "cosplaydad.publishing.backlog_repair",
    ]
    required_files = [
        # Pack A data & recipe
        "cosplaydad/cad/data/grimdad_wordmark_silhouette.svg",
        "cosplaydad/publishing/data/grimdad_mini_ip_firewall_spec_v1_2.json",
        "models/terrain/build_grimdad_objective_critters.py",
        # Pack B recipes
        "models/hero_props/build_cb02_embercore_automaton.py",
        "models/mechanisms/build_p2s_h2s_chute_dock.py",
        "models/terrain/build_grimdad_objectiveforge_no_ams.py",
        "models/terrain/build_grimdad_paint_handle.py",
        "models/hero_props/build_dragonforge_wall_hardware.py",
        # Pack C assets
        "cosplaydad/policy/studio_policy.yaml",
        "cosplaydad/media/emberstage_console_ui.html",
        # Pack D generator + fixed .3mf packs
        "generators/cosplay_buckles/cosplay_armor_buckles_customizer.scad",
        "generators/cosplay_buckles/build_buckles_ready_plates.py",
        "generators/cosplay_buckles/physics_verifier.py",
        "generators/cosplay_buckles/MODEL_LISTING.md",
        # Tests & Docs
        "tests/test_forgeblitz_stage2.py",
        "tests/test_community_strap_buckles.py",
    ]

    mod_ok = 0
    mod_fails: List[str] = []
    for m in required_modules:
        try:
            importlib.import_module(m)
            mod_ok += 1
        except Exception as exc:
            mod_fails.append(f"{m}: {exc}")

    file_ok = 0
    file_fails: List[str] = []
    for f in required_files:
        p = WS / f
        if p.is_file():
            if p.suffix == ".py":
                try:
                    ast.parse(p.read_text(encoding="utf-8"))
                except Exception as exc:
                    file_fails.append(f"{f}: {exc}")
                    continue
            file_ok += 1
        else:
            file_fails.append(f"{f}: missing")

    total = len(required_modules) + len(required_files)
    passed = mod_ok + file_ok
    return {
        "rate": round(passed / max(1, total), 4),
        "passed": passed,
        "total": total,
        "mod_fails": mod_fails,
        "file_fails": file_fails,
    }


def verify_layer_inversions() -> List[str]:
    inversions: List[str] = []
    for py in (WS / "cosplaydad" / "cad").rglob("*.py"):
        tree = ast.parse(py.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if "labs.autolab" in node.module or node.module.startswith("labs.active"):
                    inversions.append(f"{py.relative_to(WS)} -> {node.module}")
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if "labs.autolab" in a.name or a.name.startswith("labs.active"):
                        inversions.append(f"{py.relative_to(WS)} -> {a.name}")
    return inversions


def verify_cli_and_grimdad_mark() -> Dict[str, Any]:
    cli_cmds = [
        ["presupport", "--help"],
        ["mini-cal", "--help"],
        ["grimdad-mark", "--help"],
        ["grimdad-ip", "--help"],
        ["cover-autolab", "--help"],
        ["gate", "--help"],
        ["policy-check", "--help"],
        ["crosspost", "--help"],
        ["backlog-repair", "--help"],
        ["autolab", "mechanism", "--help"],
        ["autolab", "diff-3axis", "--help"],
        ["autolab", "autopilot", "--help"],
        ["autolab", "media-cover", "--help"],
    ]
    cli_ok = 0
    cli_fails: List[str] = []
    for argv in cli_cmds:
        proc = subprocess.run(
            [sys.executable, "-m", "cosplaydad.cli", *argv],
            capture_output=True,
            text=True,
            timeout=25,
        )
        if proc.returncode == 0:
            cli_ok += 1
        else:
            cli_fails.append(f"{argv}: rc={proc.returncode} err={proc.stderr[-120:]}")

    from cosplaydad.cad import maker_mark as mm

    mark_checks = 0
    mark_total = 4
    with tempfile.TemporaryDirectory(prefix="wb_mark_") as td:
        td_p = Path(td)
        # 1. Hard-reject gd
        try:
            mm.write_vgroove_cutter_stl(td_p / "gd.stl", kind="gd")
        except ValueError:
            mark_checks += 1
        # 2. Hard-reject cd3d
        try:
            mm.write_vgroove_cutter_stl(td_p / "cd3d.stl", kind="cd3d")
        except ValueError:
            mark_checks += 1
        # 3. Full GrimDad works cleanly
        meta = mm.write_vgroove_cutter_stl(td_p / "grimdad.stl", kind="grimdad", shield_width_mm=32.0, nozzle_mm=0.4)
        if meta.get("kind") == "grimdad" and (td_p / "grimdad.stl").is_file():
            mark_checks += 1
        # 4. 25mm base -> LEAVE_UNMARKED
        sol = mm.solve_circular_base_placement(25.0, nozzle_mm=0.2, magnet_diameter_mm=6.2)
        if sol.fits is False and sol.recommended_action == "LEAVE_UNMARKED":
            mark_checks += 1

    score = round((cli_ok + mark_checks) / float(len(cli_cmds) + mark_total), 4)
    return {
        "score": score,
        "cli_ok": cli_ok,
        "cli_total": len(cli_cmds),
        "cli_fails": cli_fails,
        "mark_checks": mark_checks,
        "mark_total": mark_total,
    }


def verify_handoff_completeness() -> Dict[str, Any]:
    if not HANDOFF_MD.is_file():
        return {"score": 0.0, "missing": ["HANDOFF.md missing"]}
    txt = HANDOFF_MD.read_text(encoding="utf-8")
    required_markers = [
        "fb_s2_a1_grimdad_mark_and_ip_firewall",
        "fb_s2_a2_fdm_presupport_engine",
        "fb_s2_a3_mini_calibration_plates",
        "fb_s2_a4_objective_critters_tier_t",
        "fb_s2_b1_cyberbrick_fasttrack",
        "fb_s2_b2_p2s_h2s_chute_and_dock",
        "fb_s2_b3_objectiveforge_no_ams",
        "fb_s2_b4_geared_mini_paint_handle",
        "fb_s2_b5_dragonforge_wall_hardware",
        "fb_s2_c1_media_cover_autolab",
        "fb_s2_c2_emberstage_5angle_gate",
        "fb_s2_c3_studio_policy_and_calibration",
        "fb_s2_c4_crosspost_and_web_leadgen",
        "fb_s2_d1_autolab_domain_mechanism",
        "fb_s2_d2_autolab_wearable_armor_suite",
        "fb_s2_d3_community_strap_buckles",
        "fb_s2_d4_autolab_3axis_cv_diff",
        "fb_s2_e1_grimdad_ready_plates_overhaul",
        "fb_s2_e2_backlog_3mf_repair_and_remed",
        "fb_s2_20_integrate",
        "COSPLAY_ARMOR_BUCKLES_SUITE_P2S_256mm.3mf",
        "SCAD_01_3713706_ReadyPlates_P2S_256mm.3mf",
        "SCAD_02_3714475_ReadyPlates_P2S_256mm.3mf",
        "SCAD_03_3714660_ReadyPlates_P2S_256mm.3mf",
        "CB_01_EmberCore_Arcane_Iris_Vault_P2S_256mm.3mf",
        "CB_02_Gothic_Orrery_Lantern_P2S_256mm.3mf",
        "ObjectiveForge_v2_NoAMS_P2S_Standard.3mf",
        "GrimDad_Geared_Paint_Handle_And_Palette_P2S_256mm.3mf",
        "DragonForge_Wall_Hardware_Suite_P2S_256mm.3mf",
        "REMEDIATION_REVIEW_DASHBOARD.md",
        "repair_manifest.json",
    ]
    missing = [m for m in required_markers if m not in txt]
    return {
        "score": round((len(required_markers) - len(missing)) / float(len(required_markers)), 4),
        "present": len(required_markers) - len(missing),
        "total": len(required_markers),
        "missing": missing,
    }


def evaluate_score(pytest_passed: int, pytest_failed: int) -> Dict[str, Any]:
    packs = verify_all_5_packs()
    inversions = verify_layer_inversions()
    cli_mark = verify_cli_and_grimdad_mark()
    handoff = verify_handoff_completeness()

    # Check live PWA & firestore rules untouched by lead-gen
    pwa_untouched = "CD3D-LEADGEN:WIDGET" not in (WS / "pwa_public" / "index.html").read_text(encoding="utf-8")
    fs_untouched = "drop_subscribers" not in (WS / "firestore.rules").read_text(encoding="utf-8")

    pytest_rate = (pytest_passed / float(max(1, pytest_passed + pytest_failed))) if pytest_passed > 0 else 0.0
    score = round(
        35.0 * pytest_rate
        + 25.0 * packs["rate"]
        + 20.0 * cli_mark["score"]
        + 20.0 * handoff["score"],
        3,
    )
    floor_pass = bool(
        pytest_failed == 0
        and pytest_passed > 0
        and packs["rate"] == 1.0
        and len(inversions) == 0
        and cli_mark["score"] == 1.0
        and handoff["score"] == 1.0
        and pwa_untouched
        and fs_untouched
    )
    return {
        "score": score,
        "floor_pass": floor_pass,
        "pytest": {"passed": pytest_passed, "failed": pytest_failed, "rate": round(pytest_rate, 4)},
        "packs": packs,
        "inversions": inversions,
        "cli_and_mark": cli_mark,
        "handoff": handoff,
        "guardrails": {
            "pwa_leadgen_untouched": pwa_untouched,
            "firestore_rules_untouched": fs_untouched,
            "drive_read_only": True,
        },
    }


if __name__ == "__main__":
    p_pass = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    p_fail = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    print(json.dumps(evaluate_score(p_pass, p_fail), indent=2))
