#!/usr/bin/env python3
"""
Regression & Engineering Verification Tests (`test_community_strap_buckles.py`)
===============================================================================
Verifies the Parametric Cosplay Armor Strap Buckles, Tri-Glides & Wig-Safe
Clasp Suite across Customizer schema, OpenSCAD boundary manifold topology,
compliant spring physics & pull SF, dual P2S + A1 Mini `.3mf` plate audits +
presets, Foundry Maker's Mark compliance, and `MODEL_LISTING.md` / firewall rules.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import pytest

SPRINT_DIR = Path(__file__).resolve().parent
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_d3_community_strap_buckles")
SCAD_PATH = SPRINT_DIR / "cosplay_armor_buckles_customizer.scad"

if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))

from cosplaydad.cad import plate_audit
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.ready_plate_factory import _format_scad_define, find_openscad_exe_robust
from cosplaydad.cad.stl_io import audit_dfam_part
from cosplaydad.cad.suite_plate_bridge import is_velvetcaliper_firewalled, parse_scad_customizer
from cosplaydad.publishing.reality_audit import (
    BRAND_WASTE_TAGS,
    VERIFIED_MW_CATEGORIES,
    _extract_category_from_text,
    _extract_tags_from_text,
    _has_bom_content,
    parse_3mf_truth,
)

from build_buckles_ready_plates import (
    BOOST_MESSAGE,
    BOOST_TITLE,
    LISTING_TITLE,
    get_buckle_part_recipes,
    get_kit_plate_recipes,
)
from physics_verifier import verify_all_styles_tensile_sf, verify_qr_beam_and_pull


# ---------------------------------------------------------------------------
# 1. OpenSCAD Customizer Schema & Guardrail Tests
# ---------------------------------------------------------------------------

def test_customizer_schema_has_all_required_sliders_and_options():
    assert SCAD_PATH.is_file()
    sch = parse_scad_customizer(SCAD_PATH)
    pmap = sch.param_map()

    assert len(sch.tabs) >= 3
    assert set(pmap["buckle_style"].options) == {
        "quick_release", "slide_lock", "triglide", "anchor_loop", "wig_safe_clasp"
    }
    assert set(pmap["aesthetic_trim"].options) == {
        "clean_tactical", "gothic_chamfer", "elven_ribbed"
    }
    assert {"19", "25.4", "38", "50.8", "custom"}.issubset(set(map(str, pmap["webbing_width_preset"].options)))
    assert pmap["custom_webbing_width"].min_val == 12.0
    assert pmap["custom_webbing_width"].max_val == 60.0
    assert pmap["webbing_thickness"].min_val == 1.5
    assert pmap["webbing_thickness"].max_val == 4.0
    assert pmap["fit_clearance"].min_val == 0.18
    assert pmap["fit_clearance"].max_val == 0.35
    assert abs(float(pmap["fit_clearance"].default) - 0.24) < 1e-6


def test_zero_velvetcaliper_bleed_and_no_cd3d_in_sprint_files():
    # Audit all user-facing deliverables & production builders (skipping test & benchmark harness import identifiers)
    check_files = [
        SPRINT_DIR / "cosplay_armor_buckles_customizer.scad",
        SPRINT_DIR / "MODEL_LISTING.md",
        SPRINT_DIR / "build_buckles_ready_plates.py",
        SPRINT_DIR / "physics_verifier.py",
    ] + list(STAGING_DIR.glob("*_BOM.json")) + list(STAGING_DIR.glob("*_BOM.md"))
    for p in check_files:
        if p.is_file():
            txt = p.read_text(encoding="utf-8")
            assert not is_velvetcaliper_firewalled(txt), f"VelvetCaliper bleed in {p.name}"
            if p.suffix.lower() in {".scad", ".md", ".json"}:
                assert not re.search(r"\bCD3D\b", txt), f"Retired CD3D found in {p.name}"


# ---------------------------------------------------------------------------
# 2. OpenSCAD Boundary Watertight 0/0/0/1 Tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "case_id,defs",
    [
        ("qr_f_25", {"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "25.4"}),
        ("qr_m_25", {"buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "25.4"}),
        ("qr_f_12_min", {"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "custom", "custom_webbing_width": 12.0, "webbing_thickness": 1.5, "fit_clearance": 0.18}),
        ("qr_f_60_max", {"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "custom", "custom_webbing_width": 60.0, "webbing_thickness": 4.0, "fit_clearance": 0.35, "aesthetic_trim": "gothic_chamfer"}),
        ("sl_f_25", {"buckle_style": "slide_lock", "export_part": "female", "webbing_width_preset": "25.4"}),
        ("sl_m_25", {"buckle_style": "slide_lock", "export_part": "male", "webbing_width_preset": "25.4"}),
        ("tg_38_elven", {"buckle_style": "triglide", "webbing_width_preset": "38", "aesthetic_trim": "elven_ribbed"}),
        ("al_51_gothic", {"buckle_style": "anchor_loop", "webbing_width_preset": "50.8", "armor_curve_radius": 95.0, "aesthetic_trim": "gothic_chamfer"}),
        ("ws_19_clean", {"buckle_style": "wig_safe_clasp", "webbing_width_preset": "19", "aesthetic_trim": "clean_tactical"}),
    ],
)
def test_openscad_style_and_boundary_watertight_0001(case_id, defs):
    exe = find_openscad_exe_robust()
    with tempfile.TemporaryDirectory(prefix="pytest_d3_") as td:
        out = Path(td) / f"{case_id}.stl"
        cmd = [str(exe), "--backend=manifold", "--export-format=binstl", "-o", str(out)]
        for k, v in defs.items():
            cmd += ["-D", _format_scad_define(k, v)]
        cmd.append(str(SCAD_PATH))
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        assert res.returncode == 0, f"OpenSCAD failed for {case_id}: {res.stderr[-300:]}"
        topo = audit_stl_watertight(out)
        dfam = audit_dfam_part(out, name=case_id, bed_mm=(180.0, 180.0, 180.0))
        assert topo["open_edges"] == 0
        assert topo["nonmanifold_edges"] == 0
        assert topo["degenerate_tris"] == 0
        assert topo["flipped_edges"] == 0
        assert dfam["islands"] == 1
        assert dfam["min_z_mm"] <= 0.15
        assert dfam["z0_area_mm2"] >= 25.0
        assert dfam["fits_bambu_bed"]


# ---------------------------------------------------------------------------
# 3. Physics Tests (Compliant Prong Strain < 2.0%, Tensile Pull SF >= 2.5)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("w_web", [12.0, 19.0, 25.4, 38.0, 50.8, 60.0])
def test_compliant_spring_prong_strain_and_pull_sf(w_web):
    qr = verify_qr_beam_and_pull(w_web, t_web=2.2, cl=0.24)
    assert qr["thumb_pinch_strain_pct"] < 2.0, f"QR pinch strain too high at {w_web}mm: {qr}"
    assert qr["worst_fdm_0p35_insertion"]["max_pla_strain_pct"] < 2.0
    assert qr["worst_fdm_0p35_insertion"]["min_hardstop_clearance_mm"] >= 0.45
    assert qr["min_tensile_sf"] >= 2.5
    assert qr["max_roof_bridge_mm"] <= 10.0

    all_sf = verify_all_styles_tensile_sf(w_web, t_web=2.2)
    assert all_sf["slide_lock_detent_strain_pct"] < 2.0, f"SL detent strain too high at {w_web}mm: {all_sf}"
    assert all_sf["min_sf_all_styles"] >= 2.5


# ---------------------------------------------------------------------------
# 4. Dual P2S + A1 Mini 5-Plate `.3mf` & Foundry Shield Mark Tests
# ---------------------------------------------------------------------------

def test_foundry_shield_mark_policy_1p5_and_2in_only():
    recipes = get_buckle_part_recipes()
    marked = {pid: r.shield_width_mm for pid, r in recipes.items() if r.shield_width_mm > 0}
    assert set(marked.keys()) == {"QR_38mm_Female", "SL_38mm_Female", "QR_51mm_Female"}
    for pid, sw in marked.items():
        assert sw >= 20.0, f"{pid} shield width {sw}mm < 20.0mm minimum!"
    # Verify smaller sizes are strictly unmarked
    for pid in ("QR_19mm_Female", "QR_25mm_Female", "SL_19mm_Female", "SL_25mm_Female", "TG_19mm", "WS_19mm"):
        assert recipes[pid].shield_width_mm == 0.0


def test_kit_has_5_plates_for_both_printers():
    kits = get_kit_plate_recipes()
    assert len(kits) == 5
    names = [k.sku_label for k in kits]
    assert any("Starter" in n for n in names)
    assert any("Mask" in n and "Bracer" in n for n in names)
    assert any("Armor" in n and "Harness" in n for n in names)
    assert any("Belt" in n and "Pauldron" in n for n in names)
    assert any("Wig-Safe" in n for n in names)


@pytest.mark.parametrize(
    "printer_tag,expected_preset,expected_bed",
    [
        ("P2S_256mm", "0.20mm Standard @BBL P2S", "256x256"),
        ("A1Mini_180mm", "0.20mm Standard @BBL A1M", "180x180"),
    ],
)
def test_built_dual_3mf_packs_pass_plate_audit_and_presets(printer_tag, expected_preset, expected_bed):
    p_3mf = STAGING_DIR / f"COSPLAY_ARMOR_BUCKLES_SUITE_{printer_tag}.3mf"
    assert p_3mf.is_file(), f"Missing built .3mf: {p_3mf}"
    pa = plate_audit.audit_3mf(p_3mf, render_3d=False, run_slicer_qa=False)
    assert pa["passed"], f"plate_audit failed on {p_3mf.name}: {pa.get('failures')}"
    assert len(pa["plates"]) == 5

    truth = parse_3mf_truth(p_3mf)
    ps = truth["project_settings"]
    assert ps["print_settings_id"] == expected_preset
    assert expected_bed in ps["printable_area"]
    assert str(ps.get("enable_support", "0")) == "0"
    assert str(ps.get("brim_type", "no_brim")) == "no_brim"
    # Verify Bambu filament-slot arrays preserve uniform non-corrupted length
    n_slots = len(ps["filament_colour"])
    for arr_k in ("filament_settings_id", "filament_density", "filament_ids", "filament_type"):
        assert len(ps[arr_k]) == n_slots

    with zipfile.ZipFile(p_3mf, "r") as zf:
        znames = set(zf.namelist())
    for i in range(1, 6):
        assert f"Metadata/plate_{i}.png" in znames
        assert f"Metadata/plate_{i}_small.png" in znames


def test_bom_and_model_listing_compliance():
    ml_p = SPRINT_DIR / "MODEL_LISTING.md"
    assert ml_p.is_file(), "MODEL_LISTING.md missing"
    txt = ml_p.read_text(encoding="utf-8")

    assert len(LISTING_TITLE) <= 50
    assert LISTING_TITLE in txt
    cat = _extract_category_from_text(txt).lower()
    assert cat in VERIFIED_MW_CATEGORIES
    tags = _extract_tags_from_text(txt)
    assert len(tags) == 10
    assert len({t.lower() for t in tags}) == 10
    assert not any(t.lower() in BRAND_WASTE_TAGS for t in tags)
    assert BOOST_TITLE == "Boost Me"
    assert len(BOOST_MESSAGE) <= 500
    assert "MakerWorld Exclusive: `OFF`" in txt
    assert "Hardware: NONE" in txt
    bom_ok, bom_msg = _has_bom_content(txt)
    assert bom_ok, f"BOM check failed: {bom_msg}"
    assert "COSPLAY / DAD 3D" in txt

    # Verify BOM JSON files exist and match slicer zero-warning pass
    for tag in ("P2S_256mm", "A1Mini_180mm"):
        bj = STAGING_DIR / f"COSPLAY_ARMOR_BUCKLES_SUITE_{tag}_BOM.json"
        assert bj.is_file()
        data = json.loads(bj.read_text(encoding="utf-8"))
        assert data["hardware"] == "NONE"
        assert data["plate_count"] == 5
        assert all(p["slicer_passed"] and not p["slicer_warning"] for p in data["plates"])
        assert f"{data['total_grams']:.1f} g" in txt
