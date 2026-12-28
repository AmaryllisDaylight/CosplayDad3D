#!/usr/bin/env python3
"""
Pytest Verification Suite for Pack B — CyberBrick Fast-Track (CB_01 + CB_02)
============================================================================
Validates all hard floor gates on generated staged artifacts (and runs
fresh builds if artifacts are absent):
  1. CB_01 read-only audit caught real gaps AND staged remediation bundle passes
     100% Fast-Track checks (Exclusive=OFF, P2S + A1M standard presets, 0 slicer
     warnings, BOM tables, locked Boost Me, 10 tags, 0 VelvetCaliper bleed,
     valid official-parser JSONs, Maker's Mark >= 15 holes).
  2. CB_02 all 8 STLs watertight (0/0/1), full COSPLAY / DAD 3D shield (>= 15 holes),
     true 1.64 mm fluted optical diffuser sleeve, 0 hardware clash.
  3. CB_02 21-pose counter-rotating planetary gear sweep (0.000 mm^3 collision) &
     21-pose tool-free flex-latch door sweep (0.000 mm^3 collision, < 2.0% strain)
     & anisotropic FDM gear-tooth SF >= 2.0.
  4. CB_02 autonomous >= 4.5 mm virtual-ball wire conduits 100% pass on disk STL.
  5. CB_02 official-parser JSON validation + MicroPython boot.py live simulation +
     wiring diagram PNG (1920x1080) & SVG + kit-matched BOM.
  6. CB_02 BOTH P2S (`0.20mm Standard @BBL P2S`) AND A1 Mini (`0.20mm Standard @BBL A1M`)
     `.3mf` profiles pass `plate_audit` (0 failures) AND real Bambu CLI `bambu_slice_qa`
     (0 floating warnings) with intact linked filament array lengths!
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

SPRINT_DIR = Path(__file__).resolve().parent
STAGING_ROOT = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b1_cyberbrick_fasttrack")
CB01_STAGED = STAGING_ROOT / "cb01_fasttrack_staged"
CB02_OUT = STAGING_ROOT / "cb02_orrery_lantern"

if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))

import build_cb02_embercore_automaton as cb02
import cb01_fasttrack_auditor as cb01
from cosplaydad.cad.mechatronics.cyberbrick_docgen import validate_cyberbrick_json_official


@pytest.fixture(scope="session")
def cb01_summary() -> dict:
    rep_p = CB01_STAGED / "cb01_fasttrack_audit_report.json"
    if rep_p.is_file():
        return json.loads(rep_p.read_text(encoding="utf-8"))
    return cb01.build_cb01_staged_remediation(staged_dir=CB01_STAGED, run_slicer=True)


@pytest.fixture(scope="session")
def cb02_report() -> dict:
    rep_p = CB02_OUT / "cb02_qa_report.json"
    if rep_p.is_file():
        return json.loads(rep_p.read_text(encoding="utf-8"))
    return cb02.build_cb02_orrery_lantern(out_dir=CB02_OUT, run_bambu_slicer=True)


# ==============================================================================
# CB_01 FAST-TRACK AUDIT & STAGED REMEDIATION TESTS
# ==============================================================================
def test_cb01_before_audit_detects_real_blockers_readonly(cb01_summary: dict) -> None:
    before = cb01_summary["before_audit"]
    assert before["mode"] == "drive_readonly"
    assert before["blocker_count"] >= 3, f"Expected real blockers caught on Drive CB_01, got {before}"
    failed_ids = {c["check_id"] for c in before["checks"] if not c["passed"]}
    assert "makerworld_exclusive_off" in failed_ids, "Must catch CB_01 Exclusive=ON policy violation!"
    assert "3mf_a1m_preset_and_arrays" in failed_ids, "Must catch missing A1 Mini standard .3mf!"


def test_cb01_staged_remediation_100_percent_fasttrack_ready(cb01_summary: dict) -> None:
    after = cb01_summary["after_audit"]
    assert after["fasttrack_ready"] is True, f"Staged CB_01 still has blockers: {[c for c in after['checks'] if not c['passed']]}"
    assert after["blocker_count"] == 0
    assert after["passed_checks"] == after["total_checks"]


def test_cb01_staged_dual_p2s_and_a1m_standard_presets_zero_warnings(cb01_summary: dict) -> None:
    p2s_p = Path(cb01_summary["p2s_3mf"])
    a1m_p = Path(cb01_summary["a1m_3mf"])
    assert p2s_p.is_file() and a1m_p.is_file()
    m_p2s = cb01._check_3mf_preset_and_arrays(p2s_p, "0.20mm Standard @BBL P2S", 256)
    m_a1m = cb01._check_3mf_preset_and_arrays(a1m_p, "0.20mm Standard @BBL A1M", 180)
    assert m_p2s["preset_ok"] and m_p2s["bed_ok"] and m_p2s["arrays_ok"], m_p2s
    assert m_a1m["preset_ok"] and m_a1m["bed_ok"] and m_a1m["arrays_ok"], m_a1m
    slicer = cb01_summary["after_audit"]["metrics"]["slicer"]
    assert slicer["p2s"]["slicer"]["ok"] is True and len(slicer["p2s"]["slicer"]["warnings"]) == 0
    assert slicer["a1m"]["slicer"]["ok"] is True and len(slicer["a1m"]["slicer"]["warnings"]) == 0


def test_cb01_staged_policy_exclusive_off_firewall_and_mark(cb01_summary: dict) -> None:
    docx_txt = cb01._read_docx_text(Path(cb01_summary["upload_answers_docx"]))
    md_txt = Path(cb01_summary["model_listing_md"]).read_text(encoding="utf-8")
    assert cb01._extract_exclusive_setting(docx_txt) == "OFF"
    assert cb01._extract_exclusive_setting(md_txt) == "OFF"
    assert cb01._scan_text_patterns({"docx": docx_txt, "md": md_txt}, cb01.VELVET_FIREWALL_PATTERNS) == []
    assert cb01._scan_text_patterns({"docx": docx_txt, "md": md_txt}, cb01.RETIRED_MARK_PATTERNS) == []
    assert cb01_summary["after_audit"]["metrics"]["mark_holes_01a"] >= 15


# ==============================================================================
# CB_02 GOTHIC ROTATING ORRERY LANTERN TESTS
# ==============================================================================
def test_cb02_all_stls_watertight_and_diffuser_1p64mm(cb02_report: dict) -> None:
    assert cb02_report["all_parts_watertight_001"] is True
    assert len(cb02_report["parts"]) >= 8
    for p in cb02_report["parts"]:
        assert Path(p["stl"]).is_file()
        assert p["open_edges"] == 0 and p["nonmanifold_edges"] == 0 and p["islands"] == 1
    assert 1.60 <= float(cb02_report["diffuser_wall_mm"]) <= 1.72
    assert cb02_report["mark_pass"] is True and cb02_report["mark_holes"] >= 15


def test_cb02_planetary_counter_rotation_and_door_21_pose_zero_clash(cb02_report: dict) -> None:
    gt = cb02_report["gear_train"]
    assert gt["planetary_identity_exact"] is True
    assert gt["counter_rotation_ratios"]["inner_crown"] < 0.0
    assert gt["counter_rotation_ratios"]["outer_cage"] > 0.0

    orr = cb02_report["orrery_kinematic_sweep"]
    assert orr["n_poses"] >= 21
    assert orr["collision_free"] is True, f"Orrery collision: {orr['pairs']}"
    assert orr["total_interference_mm3"] == 0.0

    door = cb02_report["door_kinematic_sweep"]
    assert door["n_poses"] >= 21
    assert door["collision_free"] is True, f"Door collision: {door['pairs']}"
    assert all(f["strain_pass"] and not f["bottomed_out"] for f in door["flex"]), door["flex"]


def test_cb02_anisotropic_gear_tooth_and_rib_stress_sf_ge_2(cb02_report: dict) -> None:
    ts = cb02_report["gear_tooth_stress"]
    rs = cb02_report["outer_rib_stress"]
    assert ts["ok"] is True and float(ts["min_sf"]) >= 2.0, ts
    assert rs["ok"] is True and float(rs["min_sf"]) >= 2.0, rs


def test_cb02_hardware_clearance_and_virtual_ball_conduits(cb02_report: dict) -> None:
    assert cb02_report["hardware_pair_overlaps_mm3"] == 0.0
    assert cb02_report["max_hw_clash_mm3"] <= 1e-4
    assert cb02_report["all_virtual_ball_pass"] is True
    vbs = cb02_report["virtual_ball_audits"]
    assert len(vbs) >= 5
    for a in vbs:
        assert a["passed"] is True, a
        assert a["collision_vol_mm3"] <= 1e-4
        assert float(a["conduit_diameter_mm"]) >= 4.5
        assert float(a["min_bend_radius_mm"]) >= 6.0
        assert float(a["min_remaining_wall_mm"]) >= 1.6


def test_cb02_json_micropython_bom_and_diagrams(cb02_report: dict) -> None:
    json_p = Path(cb02_report["json_path"])
    assert json_p.is_file()
    cfg = json.loads(json_p.read_text(encoding="utf-8"))
    val = validate_cyberbrick_json_official(cfg)
    assert val["passed"] is True and val["used_official_parser"] is True

    mp = cb02_report["micropython_bundle"]
    assert mp["has_root_boot_py"] is True
    assert mp["within_bambu_limits"] is True
    assert mp["runtime_sim_passed"] is True
    assert (CB02_OUT / "boot.py").is_file()

    assert cb02_report["bom"]["primary_kit"] in ("ZK004", "ZK006", "ZK003")
    assert len(cb02_report["bom"].get("addons", [])) == 0

    assert cb02_report["wiring_diagram_png"]["passed"] is True
    svg_p = Path(cb02_report["wiring_diagram_svg"])
    assert svg_p.is_file()
    assert ET.fromstring(svg_p.read_text(encoding="utf-8")).tag.endswith("svg")

    docx_txt = cb01._read_docx_text(Path(cb02_report["upload_answers_docx"]))
    md_txt = Path(cb02_report["model_listing_md"]).read_text(encoding="utf-8")
    assert cb01._extract_exclusive_setting(docx_txt) == "OFF"
    assert cb01._extract_exclusive_setting(md_txt) == "OFF"
    assert len(cb01._extract_tags_from_text(docx_txt)) == 10
    assert cb01._scan_text_patterns({"docx": docx_txt, "md": md_txt}, cb01.VELVET_FIREWALL_PATTERNS + cb01.RETIRED_MARK_PATTERNS) == []


def test_cb02_dual_p2s_and_a1m_3mfs_pass_plate_audit_and_bambu_slicer(cb02_report: dict) -> None:
    p2s_p = Path(cb02_report["p2s_3mf"])
    a1m_p = Path(cb02_report["a1m_3mf"])
    assert p2s_p.is_file() and a1m_p.is_file()

    m_p2s = cb01._check_3mf_preset_and_arrays(p2s_p, "0.20mm Standard @BBL P2S", 256)
    m_a1m = cb01._check_3mf_preset_and_arrays(a1m_p, "0.20mm Standard @BBL A1M", 180)
    assert m_p2s["preset_ok"] and m_p2s["bed_ok"] and m_p2s["arrays_ok"], m_p2s
    assert m_a1m["preset_ok"] and m_a1m["bed_ok"] and m_a1m["arrays_ok"], m_a1m

    assert cb02_report["p2s_plate_audit_passed"] is True, cb02_report["p2s_plate_audit_failures"]
    assert cb02_report["a1m_plate_audit_passed"] is True, cb02_report["a1m_plate_audit_failures"]

    sq_p2s = cb02_report["p2s_slicer_qa"]
    sq_a1m = cb02_report["a1m_slicer_qa"]
    assert sq_p2s.get("ok") is True and len(sq_p2s.get("warnings", [])) == 0, sq_p2s
    assert sq_a1m.get("ok") is True and len(sq_a1m.get("warnings", [])) == 0, sq_a1m
