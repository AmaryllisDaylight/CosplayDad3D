#!/usr/bin/env python3
"""
Tests for Ready-Plate Suite Bridge, OpenSCAD Customizer Fuzz-Verifier & CLI
===========================================================================
All test scratch outputs stay strictly inside `tmp_path`; `generators/` and
Google Drive remain 100% read-only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import ready_plates_cli
import suite_plate_bridge as bridge
from cosplaydad.config import find_workspace_root


def test_velvetcaliper_firewall_and_guardrails():
    assert bridge.is_velvetcaliper_firewalled("VelvetCaliper_Suite")
    assert bridge.is_velvetcaliper_firewalled("MW_104_Cosplay_Earrings")
    assert bridge.is_velvetcaliper_firewalled("MW_117_Accessory")
    assert not bridge.is_velvetcaliper_firewalled("MW_118_Suncatchers")
    assert not bridge.is_velvetcaliper_firewalled("TABLETOP_ROUND_BASES_LOCAL")

    reg = bridge.get_default_registry()
    for ent in reg.list_entries():
        assert not bridge.is_velvetcaliper_firewalled(ent.suite_id)
        assert ent.makerworld_exclusive is False
        spec = ent.builder_fn()
        assert spec.suite_id == ent.suite_id
        assert len(spec.plates) >= 1
        for src_p in ent.source_paths:
            assert src_p.is_file(), f"Missing SCAD source for {ent.suite_id}: {src_p}"

    # Refusing firewalled registration
    with pytest.raises(ValueError):
        reg.register(
            bridge.SuiteRecipeEntry(
                suite_id="MW_108_VELVETCALIPER_TEST",
                family="test",
                title="Blocked",
                source_kind="callable",
                source_paths=[],
                brand="cosplaydad",
                builder_fn=lambda: None,  # type: ignore[return-value]
            )
        )


def test_full_generators_discovery_and_100pct_scad_coverage():
    ws = find_workspace_root()
    reg = bridge.get_default_registry(ws)
    cov = reg.discover_with_coverage()

    # Every production SCAD family & file in generators/ is discovered and mapped!
    assert cov["scad_discovered_count"] == 17
    assert cov["registered_recipe_count"] == 16
    assert cov["scad_family_coverage_ratio"] == pytest.approx(1.0)
    assert cov["scad_file_coverage_ratio"] == pytest.approx(1.0)
    for fam in (
        "chainmail",
        "christmas_trees",
        "hype_chains",
        "mini_book_studio",
        "ornaments",
        "snowflakes",
        "tabletop_scad_suite",
        "wall_projection_plug_pather",
    ):
        assert fam in cov["scad_families_covered"]


def test_customizer_schema_parsing_across_exec_modes():
    ws = find_workspace_root()

    cm_sch = bridge.parse_scad_customizer(ws / "generators/chainmail/cosplaydad_euro4in1_maille.scad", ws)
    cm_map = cm_sch.param_map()
    assert cm_sch.exec_mode == "direct"
    assert cm_map["outer_diameter"].min_val == pytest.approx(8.5)
    assert cm_map["outer_diameter"].step_val == pytest.approx(0.1)
    assert cm_map["outer_diameter"].max_val == pytest.approx(55.0)
    assert cm_map["ring_sides"].param_type == "enum"
    assert 8 in cm_map["ring_sides"].options and 4 in cm_map["ring_sides"].options
    assert "EPS" not in cm_map

    hc_sch = bridge.parse_scad_customizer(ws / "generators/hype_chains/HypeChain_All_Styles_Customizer.scad", ws)
    assert hc_sch.exec_mode == "pmm_module"
    assert "mw_plate_1" in hc_sch.pmm_modules

    tb_sch = bridge.parse_scad_customizer(ws / "generators/tabletop_scad_suite/01_universal_miniature_bases.scad", ws)
    assert tb_sch.exec_mode == "cli_preview"
    assert tb_sch.param_map()["base_height"].min_val == pytest.approx(2.5)
    assert tb_sch.param_map()["base_height"].max_val == pytest.approx(8.0)


def test_fuzz_detects_synthetic_customizer_bugs(tmp_path: Path):
    buggy_scad = tmp_path / "buggy_customizer.scad"
    buggy_scad.write_text(
        """
/* [1. Dimensions] */
part_width = 30.0; // [0.0:5.0:300.0]
lift_z = 0.0; // [0.0:1.0:10.0]
split_mode = false;
/* [Hidden] */
if (part_width > 0.1) {
    if (split_mode) {
        translate([-25, 0, lift_z]) cube([10, 10, 5]);
        translate([25, 0, lift_z]) cube([10, 10, 5]);
    } else {
        translate([-part_width/2, -15, lift_z]) cube([part_width, 30, 5]);
    }
}
""",
        encoding="utf-8",
    )
    rep_p = tmp_path / "fuzz_report.json"
    md_p = tmp_path / "fuzz_report.md"
    rep = bridge.fuzz_verify_scad(
        buggy_scad, out_report_path=rep_p, out_markdown_path=md_p, max_cases=10, parallel_workers=2
    )
    assert rep_p.is_file() and md_p.is_file()
    loaded = json.loads(rep_p.read_text(encoding="utf-8"))
    hist = loaded["summary"]["failure_histogram"]
    assert loaded["cases"][0]["case_id"] == "default"
    assert loaded["cases"][0]["status"] == "PASS"
    assert hist.get("EMPTY_MESH", 0) >= 1
    assert hist.get("BED_OVERFLOW", 0) >= 1
    assert hist.get("FLOATING_GEOMETRY", 0) >= 1
    assert len(loaded["remediation_hints"]) >= 2


def test_fuzz_detects_disconnected_islands_and_pmm_shim(tmp_path: Path):
    pmm_scad = tmp_path / "pmm_island_bug.scad"
    pmm_scad.write_text(
        """
/* [1. Geometry] */
bridge_gap = 0.0; // [0.0:1.0:8.0]
module mw_plate_1() {
    translate([-10 - bridge_gap, -5, 0]) cube([12, 10, 4]);
    translate([+2 + bridge_gap, -5, 0]) cube([12, 10, 4]);
}
""",
        encoding="utf-8",
    )
    sch = bridge.parse_scad_customizer(pmm_scad, tmp_path)
    assert sch.exec_mode == "pmm_module"
    rep = bridge.fuzz_verify_scad(pmm_scad, max_cases=4, parallel_workers=1)
    assert rep["summary"]["failed"] >= 1
    assert rep["summary"]["failure_histogram"].get("DISCONNECTED_ISLANDS", 0) >= 1


def test_fuzz_catches_real_chainmail_constraint_warning(tmp_path: Path):
    """Smart Tab + dynamic-range priority catches outer_diameter vs wire_thickness constraint violation."""
    ws = find_workspace_root()
    cm_scad = ws / "generators/chainmail/cosplaydad_euro4in1_maille.scad"
    rep_p = tmp_path / "cm_fuzz.json"
    rep = bridge.fuzz_verify_scad(
        cm_scad,
        out_report_path=rep_p,
        base_overrides={"output_mode": "joiner_pins", "joiner_count": 1},
        max_cases=8,
        parallel_workers=2,
    )
    assert rep_p.is_file()
    assert rep["cases"][0]["status"] == "PASS"
    hist = rep["summary"]["failure_histogram"]
    assert (
        hist.get("LIKELY_WARNING_TEXT_MESH", 0) >= 1
        or hist.get("DISCONNECTED_ISLANDS", 0) >= 1
        or hist.get("CONSTRAINT_WARNING", 0) >= 1
    )


def test_fuzz_real_studio_scad_converters_and_hype_pmm(tmp_path: Path):
    ws = find_workspace_root()
    conv = ws / "generators/tabletop_scad_suite/03_base_size_converters.scad"
    rep_c = bridge.fuzz_verify_scad(
        conv, base_overrides={"quantity": 1, "curve_resolution": 48}, max_cases=6, parallel_workers=2
    )
    assert rep_c["summary"]["total_cases"] >= 4
    assert rep_c["cases"][0]["status"] == "PASS"

    hype = ws / "generators/hype_chains/HypeChain_All_Styles_Customizer.scad"
    rep_h = bridge.fuzz_verify_scad(
        hype,
        base_overrides={"Generate_Mode": "Single Chain Link", "Ring_Color_Mode": "Classic Solid Ring"},
        max_cases=4,
        parallel_workers=2,
    )
    assert rep_h["exec_mode"] == "pmm_module"
    assert rep_h["cases"][0]["compile_ok"] is True
    assert rep_h["cases"][0]["islands"] == 1


def test_build_no_slicer_dual_printer_plate_audit(tmp_path: Path):
    """Fast end-to-end dual P2S + A1M build & plate_audit verification for Wall Plug Pather."""
    res_map = bridge.build_suite_ready_plates(
        "WALL_PLUG_PATHER",
        out_dir=tmp_path / "plug_out",
        printers=("p2s", "a1m"),
        packing_strategy="optimal",
        run_slicer=False,
    )
    assert set(res_map.keys()) == {"p2s", "a1m"}
    for pk, res in res_map.items():
        assert res.output_3mf.is_file()
        assert res.plate_audit_report["passed"] is True
        assert res.thumbnails_embedded is True
        assert res.cheat_sheet_png is not None and res.cheat_sheet_png.is_file()
        assert res.bom_json_path is not None and res.bom_json_path.is_file()
        assert res.bom_md_path is not None and res.bom_md_path.is_file()


def test_cli_list_inspect_doctor_and_fuzz(tmp_path: Path, capsys):
    rc = ready_plates_cli.main(["list", "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["registered_recipe_count"] == 16
    assert data["scad_file_coverage_ratio"] == pytest.approx(1.0)

    rc2 = ready_plates_cli.main(["inspect", "HYPE_CHAIN_LINKS", "--json"])
    assert rc2 == 0
    insp = json.loads(capsys.readouterr().out)
    assert insp["suite_id"] == "HYPE_CHAIN_LINKS"
    assert insp["plate_count"] == 3

    rc3 = ready_plates_cli.main(["doctor", "--json"])
    assert rc3 == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["ok"] is True
    assert doc["velvetcaliper_firewall_clean"] is True
    assert doc["makerworld_exclusive_all_off"] is True

    fz_json = tmp_path / "dart_fuzz.json"
    fz_md = tmp_path / "dart_fuzz.md"
    rc4 = ready_plates_cli.main(
        [
            "fuzz",
            str(find_workspace_root() / "generators/chainmail/cupped_dart_clip.scad"),
            "--max-cases",
            "4",
            "--out",
            str(fz_json),
            "--md-out",
            str(fz_md),
            "--json",
        ]
    )
    assert rc4 in (0, 1)
    assert fz_json.is_file() and fz_md.is_file()


def test_paired_set_chainmail_front_clasps_and_pip_swatches(tmp_path: Path):
    """Verify paired Male+Female packing AND Print-In-Place multi-island preservation."""
    paired_res = bridge.build_suite_ready_plates(
        "CHAINMAIL_FRONT_CLASPS",
        out_dir=tmp_path / "paired_clasps",
        printers=("a1m",),
        packing_strategy="optimal",
        run_slicer=False,
    )
    res_p = paired_res["a1m"]
    assert res_p.plate_audit_report["passed"] is True
    for pl in res_p.packed_plates:
        assert pl.unit_noun == "pairs"
        assert pl.object_count == 2 * pl.unit_count

    pip_res = bridge.build_suite_ready_plates(
        "CHAINMAIL_SWATCHES_PIP",
        out_dir=tmp_path / "pip_swatches",
        printers=("a1m",),
        packing_strategy="optimal",
        run_slicer=False,
    )
    res_pip = pip_res["a1m"]
    assert res_pip.plate_audit_report["passed"] is True
    # Confirm multi-island PIP rings were preserved (10 islands per 3x3 swatch, NOT stripped to 1!)
    first_obj = res_pip.plate_audit_report["plates"][0]["objects"][0]
    assert first_obj["islands"] > 1


def test_cli_build_and_fuzz_all(tmp_path: Path, capsys):
    rc_b = ready_plates_cli.main(
        [
            "build",
            "TABLETOP_CONVERTERS_LOCAL",
            "--printers",
            "a1m",
            "--out-dir",
            str(tmp_path / "cli_build"),
            "--no-slicer",
            "--json",
        ]
    )
    assert rc_b == 0
    b_out = json.loads(capsys.readouterr().out)
    assert b_out["all_ok"] is True
    assert b_out["printers"]["a1m"]["plate_audit_passed"] is True

    rc_fa = ready_plates_cli.main(
        [
            "fuzz-all",
            "--out-dir",
            str(tmp_path / "cli_fuzz_all"),
            "--families",
            "christmas_trees",
            "--max-cases",
            "4",
            "--json",
        ]
    )
    assert rc_fa == 0
    fa_out = json.loads(capsys.readouterr().out)
    assert fa_out["files_audited"] == 1
    assert (tmp_path / "cli_fuzz_all" / "studio_fuzz_summary.json").is_file()
    assert (tmp_path / "cli_fuzz_all" / "studio_fuzz_summary.md").is_file()

