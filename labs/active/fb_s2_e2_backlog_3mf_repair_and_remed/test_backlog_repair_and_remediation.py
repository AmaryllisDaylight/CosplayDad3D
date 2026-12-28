#!/usr/bin/env python3
"""
Comprehensive Unit & Real-Data Verification Suite (`test_backlog_repair_and_remediation.py`)
============================================================================================
Verifies:
  1. Zero-OOM Config Guard catches synthetic half-trimmed Dec-28-style OOM arrays,
     non-standard presets, preset/layer-height lies, and out-of-bounds extruders.
  2. Native 1-slot P2S, 2-slot P2S, and 1-slot A1M templates pass Zero-OOM Guard with 0 mismatches.
  3. VelvetCaliper firewall + Drive read-only fence + AL-lock STL protection are hard-enforced.
  4. Real staged `.3mf` repairs (`>= 5` rejected-preset models!) pass Zero-OOM Guard,
     `plate_audit` (0 failures + `PlateAudit_3D.jpg`), and real Bambu CLI slicer QA (0 warnings).
  5. Real staged pre-publish remediations across `MW_01, MW_02, MW_09, MW_32, MW_42, MW_98,
     MW_227, MW_500` drop `audit_rules_v2` failure counts cleanly, enforce locked `"Boost Me"`,
     exact 10 SEO tags, Exclusive = OFF, GrimDad `| GrimDad` + `8.8%` blue lockup on `MW_500`,
     and explicitly flag human-required holds in `REMEDIATION_REVIEW_DASHBOARD.md`.
  6. Dry-run apply scripts exit 0 in dry-run mode (0 copied) and refuse `--apply` without
     `--confirm-drive-write`.
  7. Zero VelvetCaliper leaks and zero Drive modifications.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import batch_3mf_preset_repair as b3r  # noqa: E402
import benchmark_e2 as bme2  # noqa: E402
import prepublish_remediation_stager as prs  # noqa: E402
import zero_oom_config_guard as zocg  # noqa: E402

from cosplaydad.config import find_drive_root  # noqa: E402
from cosplaydad.publishing import audit_rules_v2 as av2  # noqa: E402

STAGING_ROOT = b3r.DEFAULT_STAGING_ROOT


# ---------------------------------------------------------------------------
# 1. Zero-OOM Config Guard Unit Tests (Dec 28 Half-Trim OOM Regression!)
# ---------------------------------------------------------------------------


def test_zero_oom_guard_passes_native_p2s_1slot_and_2slot_and_a1m():
    for pk, slots in (("P2S", 1), ("P2S", 2), ("A1M", 1)):
        ps, _ = zocg.build_zero_oom_project_settings(pk, slots, plate_count=2)
        res = zocg.audit_project_settings_dict(
            ps,
            plate_count=2,
            used_extruders=list(range(1, slots + 1)),
            expected_printer=pk,
            expected_slots=slots,
        )
        assert res["passed"], f"{pk}/{slots}-slot failed Zero-OOM guard: {res['mismatches']}"
        assert res["mismatch_count"] == 0
        assert res["preset_is_standard"] is True
        assert res["preset_lh_matches"] is True


def test_zero_oom_guard_catches_dec28_half_trimmed_filament_arrays():
    """Simulate the exact Dec 28 OOM bug: trimming filament_colour 2->1 while leaving len=6 variant matrices!"""
    ps2 = zocg.load_native_template("P2S", 2)
    broken = copy.deepcopy(ps2)
    broken["print_settings_id"] = "0.20mm Standard @BBL P2S"
    broken["layer_height"] = "0.2"
    # Half-trim ONLY filament_colour & filament_type from 2 -> 1, leaving filament_flow_ratio at len=6!
    broken["filament_colour"] = broken["filament_colour"][:1]
    broken["filament_type"] = broken["filament_type"][:1]
    res = zocg.audit_project_settings_dict(broken, plate_count=1, used_extruders=[1], expected_printer="P2S")
    assert res["passed"] is False
    assert res["mismatch_count"] >= 2
    joined = " | ".join(res["mismatches"]).lower()
    assert "core per-filament" in joined or "oom" in joined or "template" in joined


def test_zero_oom_guard_catches_rejected_preset_and_preset_lh_lie():
    ps, _ = zocg.build_zero_oom_project_settings("P2S", 1)
    # Test rejected preset name
    bad_p = copy.deepcopy(ps)
    bad_p["print_settings_id"] = "0.16mm Optimal @BBL P2S"
    bad_p["layer_height"] = "0.16"
    r1 = zocg.audit_project_settings_dict(bad_p, plate_count=1, used_extruders=[1])
    assert r1["passed"] is False
    assert any("Non-standard/rejected preset" in m for m in r1["mismatches"])

    # Test preset-name lie (0.20mm Standard with layer_height=0.16)
    bad_lh = copy.deepcopy(ps)
    bad_lh["layer_height"] = "0.16"
    r2 = zocg.audit_project_settings_dict(bad_lh, plate_count=1, used_extruders=[1])
    assert r2["passed"] is False
    assert any("Preset/layer_height mismatch" in m for m in r2["mismatches"])


def test_zero_oom_guard_catches_oob_extruder_and_bad_different_settings_len():
    ps, _ = zocg.build_zero_oom_project_settings("P2S", 1)
    r_oob = zocg.audit_project_settings_dict(ps, plate_count=1, used_extruders=[1, 2])
    assert r_oob["passed"] is False
    assert any("Out-of-bounds extruder" in m for m in r_oob["mismatches"])

    bad_ds = copy.deepcopy(ps)
    bad_ds["different_settings_to_system"] = ["", ""]  # Should be 1 + 2 = 3
    r_ds = zocg.audit_project_settings_dict(bad_ds, plate_count=1, used_extruders=[1])
    assert r_ds["passed"] is False
    assert any("different_settings_to_system" in m for m in r_ds["mismatches"])


# ---------------------------------------------------------------------------
# 2. Safety Guardrails: Drive Fence, VelvetCaliper Firewall & AL-Lock Detection
# ---------------------------------------------------------------------------


def test_drive_read_only_fence_and_velvetcaliper_firewall():
    dr = find_drive_root()
    with pytest.raises(PermissionError):
        b3r.assert_staging_fenced(dr / "04_MakerWorld_Models" / "MW_09_EmberCore_Mage_Filigree_Tasset")
    with pytest.raises(PermissionError):
        b3r.assert_staging_fenced(Path(r"c:\P\CosplayDad3D\cosplaydad\cad"))
    assert b3r.is_velvetcaliper_code("MW_100") is True
    assert b3r.is_velvetcaliper_code("MW_117_Warframe") is True
    assert b3r.is_velvetcaliper_code("VC_04") is True
    assert b3r.is_velvetcaliper_code("MW_118_Suncatchers") is False
    assert b3r.is_al_locked("MW_54AL_Necromancer_Human_Skull_Spine_Bracer") is True
    assert b3r.is_al_locked("MW_09_EmberCore_Mage_Filigree_Tasset") is False


def test_backlog_scanner_excludes_velvetcaliper_and_live_and_shelved():
    scan = b3r.scan_backlog_3mfs()
    all_codes = {
        c["code"]
        for bucket in ("rejected_presets", "missing_settings", "unaudited_in_production")
        for c in scan[bucket]
    }
    # Zero VelvetCaliper, zero LIVE/SHELVED/WITHDRAWN/DIRECT_WEB_ONLY
    for forbidden in ("MW_96", "MW_304A", "MW_305", "MW_312", "MW_100", "MW_101", "MW_117", "MW_501", "MW_502", "MW_503"):
        assert forbidden not in all_codes, f"Forbidden/excluded model leaked into backlog scan: {forbidden}"
    # Must discover genuine rejected-preset targets
    rej_codes = {c["code"] for c in scan["rejected_presets"]}
    for expected in ("MW_09", "MW_54AL", "MW_266", "MW_268", "MW_270", "MW_272"):
        assert expected in rej_codes, f"Expected rejected-preset model missing from scan: {expected}"


# ---------------------------------------------------------------------------
# 3. Real Staged Output Verification (Batch .3mf Repairs + Remediation Packs)
# ---------------------------------------------------------------------------


def test_real_staged_3mf_repairs_manifest_and_zero_oom():
    man_p = STAGING_ROOT / "staged_3mf_repairs" / "repair_manifest.json"
    assert man_p.is_file(), f"Run benchmark_e2.py first — missing {man_p}"
    man = json.loads(man_p.read_text(encoding="utf-8"))
    m = man["metrics"]
    assert m["rejected_preset_passed"] >= 5, f"Need >=5 real rejected-preset models repaired, got {m['rejected_preset_passed']}"
    assert m["total_zero_oom_mismatches"] == 0, f"Found Zero-OOM mismatches: {m['total_zero_oom_mismatches']}"
    assert m["a1m_generated_and_passed"] >= 3, f"Expected >=3 A1 Mini native siblings verified, got {m['a1m_generated_and_passed']}"

    for rec in man["repairs"]:
        assert rec["al_stl_untouched"] is True
        p2s = rec["p2s"]
        p2s_path = Path(p2s["path"])
        assert p2s_path.is_file()
        assert p2s["passed"] is True, f"{rec['code']} P2S failed QA: {p2s}"
        assert p2s["slicer_qa"]["checked"] is True and p2s["slicer_qa"]["ok"] is True
        assert p2s["slicer_qa"]["filament_g"] > 0.0
        assert p2s["plate_audit"]["passed"] is True
        # Independent live re-check with Zero-OOM guard on disk file
        live_oom = zocg.audit_zero_oom_config(p2s_path, expected_printer="P2S")
        assert live_oom["passed"], f"{rec['code']} live Zero-OOM check failed: {live_oom['mismatches']}"

        if rec.get("a1m"):
            a1m_path = Path(rec["a1m"]["path"])
            assert a1m_path.is_file()
            assert rec["a1m"]["passed"] is True
            live_a1m = zocg.audit_zero_oom_config(a1m_path, expected_printer="A1M")
            assert live_a1m["passed"], f"{rec['code']} live A1M Zero-OOM check failed: {live_a1m['mismatches']}"
            # Verify realistic PLA volumetric speed (>= 12 mm^3/s, not crippled 2 mm^3/s!)
            import zipfile as _zf
            with _zf.ZipFile(a1m_path, "r") as z:
                ps_a = json.loads(z.read("Metadata/project_settings.config").decode("utf-8"))
            vols = [float(v) for v in (ps_a.get("filament_max_volumetric_speed") or ["21"])]
            assert all(v >= 12.0 for v in vols), f"{rec['code']} A1M crippled volumetric speed: {vols}"


def test_real_staged_prepublish_remediations_and_mw500_grimdad():
    man_p = STAGING_ROOT / "staged_remediations" / "remediation_manifest.json"
    dash_p = STAGING_ROOT / "staged_remediations" / "REMEDIATION_REVIEW_DASHBOARD.md"
    assert man_p.is_file() and dash_p.is_file(), "Run benchmark_e2.py first — missing remediation outputs"

    man = json.loads(man_p.read_text(encoding="utf-8"))
    by_code = {r["code"]: r for r in man["models"]}
    for req_code in prs.PREPUBLISH_TARGET_CODES:
        assert req_code in by_code, f"Missing staged remediation for {req_code}"
        rec = by_code[req_code]
        staged_dir = Path(rec["staged_dir"])
        assert (staged_dir / "MakerWorld_Ready" / "00_MAKERWORLD_UPLOAD_ANSWERS.docx").is_file()
        assert (staged_dir / "MODEL_LISTING.md").is_file()
        assert (staged_dir / "remediation_diff.json").is_file()
        assert rec["after_fail_count"] <= rec["before_fail_count"]
        assert rec["doc_summary"]["boost_title"] == "Boost Me"
        assert len(rec["doc_summary"]["tags"]) == 10

    # Verify 100% audit_rules_v2 failure reduction across ALL 8 models (8/8 READY!)
    assert man["metrics"]["fail_reduction_rate"] == 1.0, f"Expected 100% fail reduction, got: {man['metrics']}"
    assert man["metrics"]["models_ready_after"] == len(prs.PREPUBLISH_TARGET_CODES)

    # Verify MW_02 bed-fit brim clamp resolved build_volume_plate_fit cleanly
    mw02_dir = Path(by_code["MW_02"]["staged_dir"])
    rep_02 = av2.audit_package_v2(mw02_dir)
    assert rep_02.verdict == "READY", f"MW_02 failed: {[(f.rule_id, f.note) for f in rep_02.fails]}"

    # Verify MW_500 GrimDad standing compliance via live audit_package_v2!
    mw500_dir = Path(by_code["MW_500"]["staged_dir"])
    rep_500 = av2.audit_package_v2(mw500_dir)
    by_rule = {f.rule_id: f for f in rep_500.findings}
    assert by_rule["docx_title_rules"].status == "PASS"
    assert by_rule["docx_tags_10"].status == "PASS"
    assert by_rule["docx_exclusive_off"].status == "PASS"
    assert by_rule["cover_grimdad_lockup"].status == "PASS", f"MW_500 GrimDad lockup failed: {by_rule['cover_grimdad_lockup'].note}"
    assert by_rule["terrain_sop_mw5xx"].status == "PASS", f"MW_500 Terrain SOP failed: {by_rule['terrain_sop_mw5xx'].note}"

    # Verify dashboard explicitly lists human holds
    dash_txt = dash_p.read_text(encoding="utf-8")
    assert "HUMAN-REQUIRED HOLDS" in dash_txt
    assert "MW_01" in dash_txt and "MW_32" in dash_txt and "MW_42" in dash_txt and "MW_500" in dash_txt


def test_apply_scripts_safe_dry_run_and_zero_leaks():
    checks = bme2.verify_apply_scripts_dry_run(STAGING_ROOT)
    assert checks["repair_apply"]["dry_run_ok"] is True
    assert checks["repair_apply"]["refuses_unconfirmed_apply"] is True
    assert checks["remed_apply"]["dry_run_ok"] is True
    assert checks["remed_apply"]["refuses_unconfirmed_apply"] is True

    leaks = bme2.scan_staging_for_leaks(STAGING_ROOT)
    assert leaks["velvetcaliper_leaks"] == [], f"VelvetCaliper leak(s): {leaks['velvetcaliper_leaks']}"
    assert leaks["retired_cd3d_leaks"] == [], f"Retired CD3D mark leak(s): {leaks['retired_cd3d_leaks']}"


def test_benchmark_e2_zero_drive_writes_and_floor_pass():
    bm_p = STAGING_ROOT / "benchmark_e2_results.json"
    assert bm_p.is_file(), "Missing benchmark_e2_results.json"
    bm = json.loads(bm_p.read_text(encoding="utf-8"))
    assert bm["floor_details"]["drive_untouched_0_writes"] is True, f"Drive touched: {bm['floor_details']['drive_diffs']}"
    assert bm["benchmark_floor_pass"] is True, f"Benchmark floor failed: {bm['floor_details']}"
    assert bm["score"] >= 92.0


def test_all_eight_staged_remediations_pass_live_audit_v2_zero_fails():
    """Independently re-run `audit_package_v2` live across all 8 staged bundles and prove 0 FAILs."""
    man = json.loads((STAGING_ROOT / "staged_remediations" / "remediation_manifest.json").read_text(encoding="utf-8"))
    cat = av2.load_catalog_index()
    for rec in man["models"]:
        staged_dir = Path(rec["staged_dir"])
        live_rep = av2.audit_package_v2(staged_dir, catalog=cat)
        assert live_rep.verdict == "READY", (
            f"{rec['code']} live audit_package_v2 failed: {[(f.rule_id, f.note) for f in live_rep.fails]}"
        )


def test_al_locked_mw54al_preserved_and_repaired_cleanly():
    man = json.loads((STAGING_ROOT / "staged_3mf_repairs" / "repair_manifest.json").read_text(encoding="utf-8"))
    rec = next((r for r in man["repairs"] if r["code"] == "MW_54AL"), None)
    assert rec is not None, "MW_54AL missing from repair manifest"
    assert rec["al_locked"] is True
    assert rec["al_stl_untouched"] is True
    assert rec["p2s"]["passed"] is True
    assert rec["p2s"]["zero_oom_guard"]["mismatch_count"] == 0
    assert rec["p2s"]["slicer_qa"]["ok"] is True
    assert rec["a1m_decision"]["status"] == "A1M_SKIPPED_MONOLITH_TOO_LARGE"


def test_h2s_oversized_auto_selects_split_p2s_for_mw11():
    dr = find_drive_root()
    mw11_dir = dr / "04_MakerWorld_Models" / "MW_11_Twin_Serpent_Dragon_Dagger"
    h2s_3mf = mw11_dir / "06_Bambu_3MF_Profile" / "EmberCore_Twin_Serpent_Dragon_Dagger_v1.3mf"
    if mw11_dir.is_dir() and h2s_3mf.is_file():
        chosen, note = b3r._select_best_source_3mf_for_p2s(mw11_dir, h2s_3mf)
        assert "split_p2s" in note.lower()
        assert chosen.name != h2s_3mf.name


def test_apply_script_blocks_stl_destinations(tmp_path: Path):
    """Prove the generated apply script hard-blocks any .stl write even with --apply --confirm-drive-write."""
    fake_src = tmp_path / "dummy.stl"
    fake_src.write_bytes(b"solid test\nendsolid test\n")
    fake_manifest = tmp_path / "bad_manifest.json"
    fake_manifest.write_text(
        json.dumps({
            "repairs": [{
                "code": "MW_54AL",
                "overall_passed": True,
                "apply_targets": [{
                    "staged_file": str(fake_src),
                    "drive_dest": str(tmp_path / "dest_locked.stl"),
                    "kind": "BAD_STL",
                }],
            }]
        }),
        encoding="utf-8",
    )
    script = STAGING_ROOT / "staged_3mf_repairs" / "apply_staged_3mf_repairs.py"
    res = subprocess.run(
        [sys.executable, str(script), "--manifest", str(fake_manifest), "--apply", "--confirm-drive-write"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert res.returncode == 3
    assert "BLOCKED STL/CAD GUARD" in res.stdout
    assert not (tmp_path / "dest_locked.stl").exists()

