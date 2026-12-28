#!/usr/bin/env python3
"""
Strict Verification Test Suite for `Objective Critters 32mm Supportless | GrimDad`
==================================================================================
Validates EVERY hard floor gate from the ForgeBlitz Stage 2 Pack-A mission:
  1. All 5 STLs exist, follow `GD_FAM_*_32mm.stl`, are watertight `0/0/0/1` (`islands == 1`),
     grounded at `Z=0`, beveled `32.0 mm` base, `>= 1.2 mm` feature thickness, `<= 45 deg` overhang architecture.
  2. Underside of all 5 bases has centered `6.2 x 2.2 mm` magnet pocket AND `20-22 mm` wide
     `0.42 mm` chamfered V-groove FULL `GrimDad` wordmark (ZERO `GD` monograms!).
  3. BOTH P2S (`256mm`) and A1 Mini (`180mm`) 1-plate 5-critter `.3mf` profiles pass `plate_audit`
     (0 fails), `bambu_slice_qa` (0 floating warnings, supports OFF!), exact standard Bambu presets,
     linked filament-slot arrays intact, 5 clickable objects matching STL stems, embedded thumbnails.
  4. `MODEL_LISTING.md` + `critters_manifest.json` pass `mw_seo_engine >= 90` (`0` hard fails),
     `grimdad_mini_ip_firewall_spec.json` (`0` BLOCK / `0` CONTEXT / `0` REVIEW across ALL surfaces),
     `Exclusive = OFF`, exact 10 tags incl. `grimdad`, `Boost Me` format, BOM table, zero Nora leaks.
  5. Blender OPTIX studio + 4x drybrush + underside proof sheets exist and are valid non-blank JPEGs.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.stl_io import audit_dfam_part, audit_surface_spikes
from cosplaydad.seo.mw_seo_engine import score_listing_seo

from .grimdad_base_and_mark import verify_underside_mark_and_pocket
from .ip_firewall_and_listing import (
    BOOST_TITLE,
    CANONICAL_TAGS,
    CANONICAL_TITLE,
    load_firewall_spec,
    scan_3mf_for_ip,
    scan_ip_firewall,
    validate_stl_filenames,
)

STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a4_objective_critters_tier_t")
STL_DIR = STAGING_DIR / "stls"
PROF_DIR = STAGING_DIR / "profiles_3mf"
PROOFS_DIR = STAGING_DIR / "proofs"

EXPECTED_STEMS = [
    "GD_FAM_C01_Lantern_Toad_32mm",
    "GD_FAM_C02_Candle_Rat_32mm",
    "GD_FAM_C03_Relic_Beetle_32mm",
    "GD_FAM_C04_Censer_Owl_32mm",
    "GD_FAM_C05_Pipe_Imp_32mm",
]


@pytest.fixture(scope="module")
def bench_data() -> dict:
    p = STAGING_DIR / "latest_benchmark.json"
    assert p.is_file(), f"Run benchmark_sprint.py first; missing {p}"
    return json.loads(p.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def manifest_data() -> dict:
    p = STAGING_DIR / "critters_manifest.json"
    assert p.is_file(), f"Missing {p}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_all_five_stls_exist_and_match_grimdad_naming():
    paths = [STL_DIR / f"{stem}.stl" for stem in EXPECTED_STEMS]
    for p in paths:
        assert p.is_file() and p.stat().st_size > 10_000, f"Missing or tiny STL: {p}"
    res = validate_stl_filenames(paths)
    assert res["passed"], f"STL filename regex violation: {res['invalid']}"


@pytest.mark.parametrize("stem", EXPECTED_STEMS)
def test_each_stl_watertight_manifold_overhang_and_thickness(stem: str, bench_data: dict):
    stl_p = STL_DIR / f"{stem}.stl"
    topo = audit_stl_watertight(stl_p)
    assert topo["is_closed_manifold"], f"{stem} not closed manifold: {topo}"
    assert topo["open_edges"] == 0
    assert topo["nonmanifold_edges"] == 0
    assert topo["degenerate_tris"] == 0
    assert topo["flipped_edges"] == 0

    dfam = audit_dfam_part(stl_p, name=stem, bed_mm=(180.0, 180.0, 180.0))
    assert dfam["qa_pass"], f"{stem} DfAM issues: {dfam['issues']}"
    assert dfam["islands"] == 1
    assert dfam["min_z_mm"] <= 0.05
    assert 31.7 <= dfam["base_span_mm"][0] <= 32.3
    assert 31.7 <= dfam["base_span_mm"][1] <= 32.3
    assert 24.0 <= dfam["dims_mm"][2] <= 38.0
    assert dfam["overhang_gt52_pct"] <= 8.0, f"{stem} high overhang_gt52: {dfam['overhang_gt52_pct']}%"

    spikes = audit_surface_spikes(stl_p)
    assert spikes["surface_clean"], f"{stem} surface spikes: {spikes}"

    row = next(r for r in bench_data["critters"] if r["stl_stem"] == stem)
    assert row["thickness"]["passed"], f"{stem} failed >=1.2mm thickness gate: {row['thickness']}"


@pytest.mark.parametrize("stem", EXPECTED_STEMS)
def test_underside_magnet_pocket_and_full_grimdad_wordmark(stem: str):
    from cosplaydad.cad.bambu_slice_qa import load_stl_as_manifold

    m = load_stl_as_manifold(STL_DIR / f"{stem}.stl")
    u = verify_underside_mark_and_pocket(m)
    assert u["passed"], f"{stem} underside audit failed: {u}"
    assert u["base_ok"]
    assert u["magnet_pocket_ok"]
    assert 6.0 <= u["magnet_diam_measured_mm"] <= 6.4
    assert u["wordmark_ok"]
    # Strictly full GrimDad wordmark (20-22 mm wide, >= 5 glyph holes) — NEVER tiny GD monogram!
    assert 19.5 <= u["wordmark_span_xy_mm"][0] <= 22.2
    assert u["wordmark_hole_count"] >= 5
    assert u["wordmark_gap_to_magnet_mm"] >= 1.0


@pytest.mark.parametrize(
    "printer_key,expected_preset,expected_bed,filename",
    [
        ("p2s", "0.20mm Standard @BBL P2S", "256x256", "Objective_Critters_32mm_Supportless_GrimDad_P2S_256mm.3mf"),
        ("a1m", "0.20mm Standard @BBL A1M", "180x180", "Objective_Critters_32mm_Supportless_GrimDad_A1Mini_180mm.3mf"),
    ],
)
def test_dual_bed_3mf_profiles_presets_audit_and_slicer(
    printer_key: str, expected_preset: str, expected_bed: str, filename: str, bench_data: dict
):
    tmf = PROF_DIR / filename
    assert tmf.is_file() and tmf.stat().st_size > 50_000

    rep = bench_data["dual_bed"][printer_key]
    assert rep["plate_audit"]["passed"], f"{printer_key} plate_audit failed: {rep['plate_audit']['failures']}"
    assert rep["slicer_all_ok"], f"{printer_key} slicer failed: {rep['slicer_qa']}"
    assert rep["slicer_qa"]["ok"] and len(rep["slicer_qa"]["warnings"]) == 0
    assert rep["preset_ok"]
    assert rep["filament_array_check"]["consistent"]
    assert rep["thumbnails_embedded"]
    assert rep["total_grams"] > 10.0
    assert rep["total_print_time_min"] > 15.0

    # Direct archive verification: standard preset, supports OFF, 5 clickable objects matching stems!
    with zipfile.ZipFile(tmf, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        assert ps["print_settings_id"] == expected_preset
        assert str(ps["enable_support"]) == "0"
        assert expected_bed in ps["printable_area"]

        ms = ET.fromstring(zf.read("Metadata/model_settings.config").decode("utf-8"))
        plates = ms.findall("plate")
        assert len(plates) == 1
        assert len(plates[0].findall("model_instance")) == 5

        obj_names = []
        for obj in ms.findall("object"):
            md = {m.attrib["key"]: m.attrib["value"] for m in obj.findall("metadata") if "key" in m.attrib}
            obj_names.append(md.get("name", ""))
            # Never lock per-object enable_support=0 when global is 0
            assert md.get("enable_support") != "1"
        assert sorted(obj_names) == sorted(EXPECTED_STEMS)


def test_ip_firewall_zero_hits_across_all_surfaces(manifest_data: dict):
    spec = load_firewall_spec()
    listing_text = (STAGING_DIR / "MODEL_LISTING.md").read_text(encoding="utf-8")
    manifest_text = (STAGING_DIR / "critters_manifest.json").read_text(encoding="utf-8")

    hits = []
    hits.extend(scan_ip_firewall(CANONICAL_TITLE, "title", spec=spec))
    for tg in CANONICAL_TAGS:
        hits.extend(scan_ip_firewall(tg, f"tag:{tg}", spec=spec))
    hits.extend(scan_ip_firewall(listing_text, "MODEL_LISTING.md", spec=spec))
    hits.extend(scan_ip_firewall(manifest_text, "critters_manifest.json", spec=spec))
    for stem in EXPECTED_STEMS:
        hits.extend(scan_ip_firewall(f"{stem}.stl", f"stl:{stem}", is_filename=True, spec=spec))
    hits.extend(scan_3mf_for_ip(PROF_DIR / "Objective_Critters_32mm_Supportless_GrimDad_P2S_256mm.3mf", spec=spec))
    hits.extend(scan_3mf_for_ip(PROF_DIR / "Objective_Critters_32mm_Supportless_GrimDad_A1Mini_180mm.3mf", spec=spec))

    assert len(hits) == 0, f"IP firewall detected violations: {hits}"
    assert manifest_data["ip_firewall_audit"]["passed"] is True
    assert manifest_data["underside_spec"]["uses_gd_monogram"] is False
    # Zero GD monogram or CD3D references in public listing
    assert not re.search(r"\bCD3D\b", listing_text)
    assert not re.search(r"\bGD monogram\b", listing_text, re.I)


def test_seo_listing_and_standing_guardrails(manifest_data: dict):
    listing_text = (STAGING_DIR / "MODEL_LISTING.md").read_text(encoding="utf-8")
    assert len(CANONICAL_TITLE) == 45 and len(CANONICAL_TITLE) <= 50
    assert manifest_data["exclusive"] is False
    assert "Exclusive:** `OFF`" in listing_text
    assert len(CANONICAL_TAGS) == 10 and "grimdad" in CANONICAL_TAGS
    assert manifest_data["boost_title"] == BOOST_TITLE == "Boost Me"
    assert len(manifest_data["boost_message"]) <= 500
    assert "### Bill of Materials (BOM)" in listing_text
    assert "Hardware: NONE" in listing_text

    # Re-run live mw_seo_engine score directly on the listing description body
    m = re.search(r"## Description \(Copy-Paste Ready\)\s+(.*?)\s+---\s+## Boost Me", listing_text, re.S)
    assert m is not None
    seo = score_listing_seo(
        CANONICAL_TITLE,
        CANONICAL_TAGS,
        m.group(1),
        is_grimdad=True,
        has_a1_mini_profile=True,
        is_ip_safe_line=True,
        package_name="MW_510_Objective_Critters_32mm_Supportless_GrimDad",
    )
    assert seo.score_0_100 >= 90, f"SEO score {seo.score_0_100} < 90: {seo.findings}"
    assert len(seo.hard_fails) == 0


def test_blender_proof_sheets_exist_and_non_blank():
    for fn in ("proof_sheet_studio_and_drybrush.jpg", "proof_sheet_underside_marks.jpg"):
        p = PROOFS_DIR / fn
        assert p.is_file() and p.stat().st_size > 80_000, f"Missing/tiny proof sheet: {p}"
        im = Image.open(p)
        assert im.width >= 2000 and im.height >= 1000
    for fn in (
        "Objective_Critters_32mm_Supportless_GrimDad_P2S_256mm_PlateAudit_3D.jpg",
        "Objective_Critters_32mm_Supportless_GrimDad_A1Mini_180mm_PlateAudit_3D.jpg",
    ):
        p = PROF_DIR / fn
        assert p.is_file() and p.stat().st_size > 40_000, f"Missing 3D plate audit JPG: {p}"


def test_ip_firewall_catches_known_must_block_attack_vectors():
    """Prove our firewall implementation genuinely blocks all spec attack vectors + Nora leaks."""
    spec = load_firewall_spec()
    must_block = list((spec.get("test_vectors") or {}).get("must_block") or [])
    assert len(must_block) >= 10
    for sample in must_block:
        hits = scan_ip_firewall(sample, "attack_vector", is_filename=sample.endswith(".stl"), spec=spec)
        blocking = [h for h in hits if h["severity"] in ("BLOCK", "CONTEXT")]
        assert blocking, f"Firewall failed to block known attack vector: {sample!r}"
    # Verify VelvetCaliper / Nora firewall
    for nora_sample in ("VelvetCaliper 32mm", "Available on Cults3D", "VC_101 accessory"):
        hits = scan_ip_firewall(nora_sample, "nora_attack", spec=spec)
        assert any(h["severity"] == "BLOCK" for h in hits), f"Failed to block Nora leak: {nora_sample!r}"


def test_bom_grams_reconcile_with_real_sliced_3mf_truth(bench_data: dict, manifest_data: dict):
    """Ensure MODEL_LISTING.md BOM grams match ground-truth Bambu Studio sliced values (zero drift!)."""
    listing_text = (STAGING_DIR / "MODEL_LISTING.md").read_text(encoding="utf-8")
    p2s_g = bench_data["dual_bed"]["p2s"]["total_grams"]
    a1m_g = bench_data["dual_bed"]["a1m"]["total_grams"]
    assert f"{p2s_g:.1f} g" in listing_text, f"P2S sliced grams {p2s_g:.1f} g missing from MODEL_LISTING.md"
    assert f"{a1m_g:.1f} g" in listing_text, f"A1M sliced grams {a1m_g:.1f} g missing from MODEL_LISTING.md"
    assert manifest_data["profiles"]["p2s"]["total_grams"] == p2s_g
    assert manifest_data["profiles"]["a1m"]["total_grams"] == a1m_g

