#!/usr/bin/env python3
"""
Unit & Integration Test Suite for `sprint_05_ready_plates` (`test_ready_plate_factory.py`)
==========================================================================================
Verifies:
  1. OpenSCAD discovery & real `.scad` compilation (`01_universal_miniature_bases2026.scad`,
     `03_base_size_converters.scad`, and bonus `02_parametric_movement_trays.scad`).
  2. Python `manifold3d` cosplay strap hardware generation (watertight 0/0/0/1, single island,
     flat Z=0, full `COSPLAY / DAD 3D` >= 20mm shield mark on buckle females, zero `CD3D`).
  3. Packing geometric invariants (exact inter-part clearance >= 3.0mm, bed margin >= 6.0mm,
     equal male/female counts on paired plates, valid Bambu plate names).
  4. Dual-printer `.3mf` integrity for both P2S (`0.20mm Standard @BBL P2S`, `256x256`) and
     A1 Mini (`0.20mm Standard @BBL A1M`, `180x180`) + `plate_audit` + `2400x1800` cheat sheet.
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest
from PIL import Image

SPRINT_CODE_DIR = Path(__file__).resolve().parent
SPRINT_STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\sprint_05_ready_plates")

if str(SPRINT_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_CODE_DIR))

from cosplaydad.cad import plate_audit
from cosplaydad.cad.stl_io import audit_dfam_part
from cosplaydad.cad.ready_plate_presets import (
    ALL_BENCHMARK_SUITES,
    COSPLAY_STRAP_HARDWARE,
    GRIMDAD_CONVERTER_RINGS,
    GRIMDAD_MOVEMENT_TRAYS,
    GRIMDAD_ROUND_BASES,
    build_cosplay_buckle_female_stamped,
    build_cosplay_buckle_male,
    build_cosplay_dring,
    build_cosplay_triglide,
)
from cosplaydad.cad.ready_plate_factory import (
    PRINTER_A1M,
    PRINTER_P2S,
    circle_square_math_upper_bound,
    compile_part,
    find_openscad_exe_robust,
    pack_plate,
    sanitize_bambu_name,
    verify_plate_placements,
)


def test_openscad_exe_discovered():
    exe = find_openscad_exe_robust()
    assert exe.exists(), f"OpenSCAD not found at {exe}"


def test_presets_completeness_and_maker_mark_policy():
    assert len(GRIMDAD_ROUND_BASES.plates) == 8
    assert len(GRIMDAD_CONVERTER_RINGS.plates) == 4
    assert len(COSPLAY_STRAP_HARDWARE.plates) == 9
    assert len(ALL_BENCHMARK_SUITES) == 3

    # Verify full COSPLAY / DAD 3D shield >= 20mm policy on all stamped parts
    marked_parts = [
        p
        for pl in COSPLAY_STRAP_HARDWARE.plates
        for p in pl.parts
        if p.has_maker_mark
    ]
    assert len(marked_parts) == 3, "All 3 quick-release buckle sizes must carry full shield mark"
    for p in marked_parts:
        assert p.maker_mark_width_mm >= 20.0
        assert "CD3D" not in p.display_name.upper()


def test_cosplay_hardware_watertight_and_dfam(tmp_path: Path):
    samples = [
        ("tg20", build_cosplay_triglide(20.0)),
        ("dr25", build_cosplay_dring(25.0)),
        ("bm38", build_cosplay_buckle_male(39.6)),
        ("bf25", build_cosplay_buckle_female_stamped(26.6, 20.5)),
    ]
    for nm, man in samples:
        stl = tmp_path / f"{nm}.stl"
        from cosplaydad.cad.stl_io import export_watertight_stl

        export_watertight_stl(man, stl, keep_largest_island=True, ground_z=True, center_xy=True)
        qa = audit_dfam_part(stl, name=nm)
        assert qa["qa_pass"], f"{nm} failed DfAM QA: {qa['issues']}"
        assert qa["is_closed_manifold"]
        assert qa["open_edges"] == 0
        assert qa["nonmanifold_edges"] == 0
        assert qa["islands"] == 1
        assert abs(qa["min_z_mm"]) <= 0.05


def test_movement_tray_scad_compiles_cleanly(tmp_path: Path):
    tray_part = GRIMDAD_MOVEMENT_TRAYS.plates[2].parts[0]  # 40mm 3-model tray (fits both P2S & A1M!)
    cp = compile_part(tray_part, tmp_path, use_cache=False)
    assert cp.stl_path.is_file()
    assert cp.qa_report["qa_pass"], f"Movement tray failed DfAM: {cp.qa_report['issues']}"
    assert cp.dims_mm[0] < PRINTER_A1M.usable_w


def test_circle_math_upper_bounds_sanity():
    # Known Packomania theorems: 100mm + 3mm gap on 168mm usable -> ratio 1.66 < 1.707 -> exactly 1
    assert circle_square_math_upper_bound(168.0, 168.0, 100.0, 3.0) == 1
    # 100mm on 244mm usable -> ratio 2.398 < 2.414 -> exactly 4
    assert circle_square_math_upper_bound(244.0, 244.0, 100.0, 3.0) == 4
    # 60mm on 168mm usable -> ratio 2.714 >= 2.639 -> 6
    assert circle_square_math_upper_bound(168.0, 168.0, 60.0, 3.0) == 6
    # 25mm on 244mm usable -> realistic finite-square hex bound (~80-90)
    b25 = circle_square_math_upper_bound(244.0, 244.0, 25.0, 3.0)
    assert 80 <= b25 <= 90


def test_sanitize_bambu_name_removes_forbidden_chars():
    clean = sanitize_bambu_name('Plate 01: 25mm/32mm "Bases" <Test>?*')
    for bad in '<>:/\\|?*"':
        assert bad not in clean


def test_paired_buckle_packing_invariants(tmp_path: Path):
    buckle_plate = COSPLAY_STRAP_HARDWARE.plates[6]  # 20mm pairs
    compiled = {
        p.part_id: compile_part(p, tmp_path, use_cache=True)
        for p in buckle_plate.parts
    }
    for printer in (PRINTER_P2S, PRINTER_A1M):
        packed_grid = pack_plate(1, buckle_plate, compiled, printer, "#262A34", strategy="grid")
        packed_smart = pack_plate(1, buckle_plate, compiled, printer, "#262A34", strategy="smart_hex")
        assert packed_smart.unit_count >= packed_grid.unit_count
        assert packed_smart.object_count == 2 * packed_smart.unit_count
        m_cnt = sum(1 for it in packed_smart.placements if "Male" in it.part_id)
        f_cnt = sum(1 for it in packed_smart.placements if "Female" in it.part_id)
        assert m_cnt == f_cnt == packed_smart.unit_count
        min_c = verify_plate_placements(packed_smart.placements, compiled, printer, printer.gap_mm)
        assert min_c >= printer.gap_mm - 0.10


def test_smart_hex_beats_grid_on_circular_bases(tmp_path: Path):
    # 25mm and 60mm round bases on P2S MUST strictly beat naive grid packing!
    for plate_idx in (0, 5):  # 25mm, 60mm
        pspec = GRIMDAD_ROUND_BASES.plates[plate_idx]
        cp = compile_part(pspec.parts[0], tmp_path, use_cache=True)
        # Second call MUST hit content-hash cache!
        cp_cached = compile_part(pspec.parts[0], tmp_path, use_cache=True)
        assert cp_cached.cache_hit is True
        g_res = pack_plate(1, pspec, {cp.spec.part_id: cp}, PRINTER_P2S, "#2F353B", strategy="grid")
        h_res = pack_plate(1, pspec, {cp.spec.part_id: cp}, PRINTER_P2S, "#2F353B", strategy="smart_hex")
        assert h_res.unit_count > g_res.unit_count, f"Expected smart_hex > grid on {pspec.sku_label}"
        min_c = verify_plate_placements(h_res.placements, {cp.spec.part_id: cp}, PRINTER_P2S, PRINTER_P2S.gap_mm)
        assert min_c >= PRINTER_P2S.gap_mm - 0.10


def test_lbfgs_optimal_reaches_packomania_optima_and_timecap(tmp_path: Path):
    # 80mm on P2S: grid=4, hex=6 -> optimal L-BFGS-B hits exact 8/8!
    p80 = GRIMDAD_ROUND_BASES.plates[6]
    cp80 = compile_part(p80.parts[0], tmp_path, use_cache=True)
    opt80 = pack_plate(7, p80, {cp80.spec.part_id: cp80}, PRINTER_P2S, "#2F353B", strategy="optimal")
    assert opt80.unit_count == 8, f"Expected exact 8x 80mm on P2S, got {opt80.unit_count}"
    assert verify_plate_placements(opt80.placements, {cp80.spec.part_id: cp80}, PRINTER_P2S, 3.0) >= 2.95

    # 60mm on P2S: grid=9, hex=13 -> optimal L-BFGS-B hits exact 14/14!
    p60 = GRIMDAD_ROUND_BASES.plates[5]
    cp60 = compile_part(p60.parts[0], tmp_path, use_cache=True)
    opt60 = pack_plate(6, p60, {cp60.spec.part_id: cp60}, PRINTER_P2S, "#2F353B", strategy="optimal")
    assert opt60.unit_count == 14, f"Expected exact 14x 60mm on P2S, got {opt60.unit_count}"

    # Per-plate print-time cap mode cleanly caps dense 25mm base plate for Bambu Handy quick-print!
    p25 = GRIMDAD_ROUND_BASES.plates[0]
    cp25 = compile_part(p25.parts[0], tmp_path, use_cache=True)
    full25 = pack_plate(1, p25, {cp25.spec.part_id: cp25}, PRINTER_P2S, "#2F353B", strategy="optimal")
    capped25 = pack_plate(
        1, p25, {cp25.spec.part_id: cp25}, PRINTER_P2S, "#2F353B", strategy="optimal", max_plate_minutes=60.0
    )
    assert 1 <= capped25.unit_count < full25.unit_count
    assert "timecap" in capped25.strategy_used
    assert verify_plate_placements(capped25.placements, {cp25.spec.part_id: cp25}, PRINTER_P2S, 3.0) >= 2.95


def test_latest_round_staged_outputs_if_present():
    ptr = SPRINT_STAGING_DIR / "latest_round.txt"
    if not ptr.is_file():
        pytest.skip("No benchmark round staged yet.")
    round_dir = Path(ptr.read_text(encoding="utf-8").strip())
    if not round_dir.is_dir():
        pytest.skip(f"Staged round dir missing: {round_dir}")

    expected_stems = [
        f"{s.suite_id}_{pr.short_tag}"
        for s in ALL_BENCHMARK_SUITES
        for pr in (PRINTER_P2S, PRINTER_A1M)
    ]
    for stem in expected_stems:
        tmf = round_dir / f"{stem}.3mf"
        png = round_dir / f"{stem}_PlateIndex.png"
        bom = round_dir / f"{stem}_BOM.json"
        assert tmf.is_file(), f"Missing 3MF: {tmf}"
        assert png.is_file(), f"Missing Plate-Index PNG: {png}"
        assert bom.is_file(), f"Missing BOM JSON: {bom}"

        # Verify standard Bambu preset inside .3mf
        expected_preset = "0.20mm Standard @BBL A1M" if "A1Mini" in stem else "0.20mm Standard @BBL P2S"
        with zipfile.ZipFile(tmf, "r") as zf:
            ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        assert ps.get("print_settings_id") == expected_preset
        assert str(ps.get("enable_support", "0")) == "0"

        # Verify plate_audit passes with 0 failures
        rep = plate_audit.audit_3mf(tmf, render_3d=False, run_slicer_qa=False)
        assert rep["passed"], f"plate_audit failed on {tmf.name}: {rep['failures']}"

        # Verify 2400x1800 Plate-Index graphic & dark-studio contrast range
        with Image.open(png) as im:
            assert im.size == (2400, 1800)
            import numpy as np
            arr = np.asarray(im, dtype=np.float32)
            lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
            assert 10.0 <= float(lum.mean()) <= 75.0, f"{png.name} mean_lum={lum.mean():.2f} out of studio range"
            assert float(np.percentile(lum, 95)) >= 120.0, f"{png.name} p95_lum too low"

        # Verify BOM has positive slicer grams & minutes and zero warnings on every plate
        bom_data = json.loads(bom.read_text(encoding="utf-8"))
        assert bom_data["plate_count"] >= 4
        for pl in bom_data["plates"]:
            assert pl["slicer_passed"], f"Slicer failed on {stem} P{pl['plate_num']}: {pl['slicer_warning']}"
            assert pl["slicer_warning"] == ""
            assert pl["slicer_grams"] > 0.0
            assert pl["slicer_print_time_min"] > 0.0
            assert pl["min_clearance_mm"] >= 2.90
