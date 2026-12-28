#!/usr/bin/env python3
"""
Pytest Verification Suite for GrimDad Ready-Plates-First Overhaul (`test_grimdad_overhaul_plates.py`)
=====================================================================================================
Validates:
  1. Unit invariants: live listing locks, Boost Me standard, exact 10 IP-safe tags,
     IP & VelvetCaliper firewall scanner, heterogeneous packer math.
  2. Real staged `.3mf` artifact gates across ALL 6 profiles (SCAD_01/02/03 x P2S & A1M):
     - Standard Bambu presets (`0.20mm Standard @BBL P2S` / `A1M`), 0 preset lies
     - Single filament slot (`defined_filament_slots == 1`, 0 unused slots, intact linked arrays)
     - Zero supports, zero brim, embedded thumbnails
     - `plate_audit` 0 failures + `*_PlateAudit_3D.jpg` present
     - Real Bambu Studio CLI slicer 0 warnings (from manifest + compliance check)
     - Strict A1 Mini `<= 172.0 mm` occupied span & `>= 3.85 mm` edge clearance on EVERY plate
  3. Additive-only Cooper upload briefs (`OVERHAUL_UPLOAD_BRIEF.md`):
     - Exact live titles & URLs preserved (ZERO title/slug churn)
     - `Exclusive = OFF`, `Boost Me`, `Hardware: NONE`, exact plate tables
     - ZERO IP-firewall hits & ZERO VelvetCaliper bleed
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from cosplaydad.cad import plate_audit
from labs.active.fb_s2_e1_grimdad_ready_plates_overhaul.build_grimdad_overhaul_plates import (
    DEFAULT_STAGING_ROOT,
    LIVE_GRIMDAD_LISTINGS,
    OVERHAUL_A1M_STRICT,
    OVERHAUL_A1M_TRAYS,
    OVERHAUL_P2S,
    build_scad01_blueprints,
    build_scad02_blueprints,
    build_scad03_blueprints,
    inspect_3mf_profile_compliance,
    scan_text_ip_and_firewall,
)


# ---------------------------------------------------------------------------
# 1. Unit & Policy Guardrail Tests
# ---------------------------------------------------------------------------

def test_live_listings_zero_churn_and_policy_locks():
    assert set(LIVE_GRIMDAD_LISTINGS.keys()) == {"SCAD_01", "SCAD_02", "SCAD_03"}
    expected_urls = {
        "SCAD_01": "https://makerworld.com/en/models/3713706-miniature-bases-15-170mm-maker-grimdad",
        "SCAD_02": "https://makerworld.com/en/models/3714475-wargaming-movement-trays-15-170mm-grimdad",
        "SCAD_03": "https://makerworld.com/en/models/3714660-base-size-converters-rings-grimdad",
    }
    for pid, meta in LIVE_GRIMDAD_LISTINGS.items():
        assert meta["live_url"] == expected_urls[pid]
        assert len(meta["live_title"]) <= 50
        assert meta["live_title"].endswith("| GrimDad")
        assert len(meta["tags"]) == 10
        assert "grimdad" in meta["tags"]
        assert meta["boost_title"] == "Boost Me"
        assert len(meta["boost_message"]) <= 500
        # Zero IP / VelvetCaliper hits in metadata
        blob = " ".join([meta["live_title"], meta["boost_message"], meta["profile_notes"], *meta["tags"]])
        assert scan_text_ip_and_firewall(blob) == []


def test_ip_and_velvetcaliper_firewall_scanner_catches_violations():
    assert scan_text_ip_and_firewall("Grimdark 32mm beveled miniature bases | GrimDad") == []
    assert any("IP:" in h for h in scan_text_ip_and_firewall("Compatible with Warhammer 40k armies"))
    assert any("IP:" in h for h in scan_text_ip_and_firewall("Great for Trench Crusade or OPR games"))
    assert any("IP:" in h for h in scan_text_ip_and_firewall("Built for D&D and Mork Borg tabletop"))
    assert any("FIREWALL:" in h for h in scan_text_ip_and_firewall("Cross-link to VelvetCaliper Cults3D"))
    assert any("FIREWALL:" in h for h in scan_text_ip_and_firewall("See MW_104 kit by Nora"))


def test_blueprints_meet_variety_minimums():
    bp1 = build_scad01_blueprints()
    bp2 = build_scad02_blueprints()
    bp3 = build_scad03_blueprints()
    assert len(bp1) >= 12
    assert len(bp2) >= 10
    assert len(bp3) >= 8


# ---------------------------------------------------------------------------
# 2. Staged Overhaul Pack Artifact Tests (All 6 Real .3mf Profiles)
# ---------------------------------------------------------------------------

def _load_manifest() -> dict:
    mp = DEFAULT_STAGING_ROOT / "OVERHAUL_MANIFEST.json"
    assert mp.is_file(), f"Run build_grimdad_overhaul_plates.py first — missing {mp}"
    return json.loads(mp.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "pack_id,printer_key",
    [
        ("SCAD_01", "p2s"),
        ("SCAD_01", "a1m"),
        ("SCAD_02", "p2s"),
        ("SCAD_02", "a1m"),
        ("SCAD_03", "p2s"),
        ("SCAD_03", "a1m"),
    ],
)
def test_staged_3mf_passes_plate_audit_preset_and_slicer(pack_id: str, printer_key: str):
    manifest = _load_manifest()
    pr = manifest["packs"][pack_id]["profiles"][printer_key]
    tmf = Path(pr["tmf_path"])
    assert tmf.is_file() and tmf.stat().st_size > 4096

    # 3D visual audit sheet + 2400x1800 Plate-Index Cheat Sheet exist
    audit_jpg = Path(pr["audit_3d_path"])
    cheat_png = Path(pr["cheat_sheet_path"])
    assert audit_jpg.is_file() and audit_jpg.stat().st_size > 10000
    assert cheat_png.is_file() and cheat_png.stat().st_size > 20000

    # Real plate_audit check (0 failures, every object separate & grounded)
    pa = plate_audit.audit_3mf(tmf, render_3d=False, run_slicer_qa=False)
    assert pa["passed"] is True, f"plate_audit failed: {pa['failures']}"
    assert len(pa["failures"]) == 0

    # Slicer passed with 0 warnings & positive grams/time on every plate
    assert pr["slicer_ok"] is True
    for pl in pr["plates"]:
        assert pl["slicer_passed"] is True
        assert pl["slicer_warning"] == ""
        assert pl["grams"] > 0.0
        assert pl["print_time_min"] > 0.0

    # Deep compliance check directly on disk
    printer = OVERHAUL_P2S if printer_key == "p2s" else (OVERHAUL_A1M_TRAYS if pack_id == "SCAD_02" else OVERHAUL_A1M_STRICT)
    comp = inspect_3mf_profile_compliance(tmf, printer)
    assert comp["preset_ok"] is True, f"Preset error: {comp['print_settings_id']} ({comp['preset_reason']})"
    assert comp["linked_arrays_ok"] is True
    assert comp["defined_filament_slots"] == 1
    assert comp["unused_filament_slots"] == []
    assert comp["support_enabled"] is False
    assert comp["brim_type"] == "no_brim"
    assert comp["thumbnails_embedded"] is True
    assert comp["all_fit_bed"] is True
    assert comp["ip_hits"] == []

    if printer_key == "a1m":
        assert comp["printer_model"] == "Bambu Lab A1 mini"
        assert comp["print_settings_id"] == "0.20mm Standard @BBL A1M"
        assert comp["all_fit_a1m_172mm"] is True, f"A1M >172mm overflow: {comp['per_plate_bounds']}"
        assert comp["max_span_x_mm"] <= 172.05
        assert comp["max_span_y_mm"] <= 172.05
        assert comp["min_edge_margin_mm"] >= 3.85
    else:
        assert comp["printer_model"] == "Bambu Lab P2S"
        assert comp["print_settings_id"] == "0.20mm Standard @BBL P2S"


def test_scad01_squad_density_thresholds():
    manifest = _load_manifest()
    for pk in ("p2s", "a1m"):
        pr = manifest["packs"]["SCAD_01"]["profiles"][pk]
        assert pr["plate_count"] >= 12
        by_id = {p["plate_id"]: p["object_count"] for p in pr["plates"]}
        assert by_id["P01_Round_25mm"] >= 20
        assert by_id["P02_Round_28p5mm"] >= 20
        assert by_id["P03_Round_32mm"] >= 20
        assert by_id["P04_Round_40mm"] >= 12
        assert by_id["P05_Round_50mm"] >= 8
        assert by_id["P06_Round_60mm"] >= 6


def test_scad02_pinwheel_density_and_coverage():
    manifest = _load_manifest()
    # Verify R1 4-way pinwheel upgrade: 40mm 5-man P2S = 4 trays (+33%), 28.5mm 5-man A1M = 4 trays (+33%)!
    s2_p2s_by_id = {p["plate_id"]: p for p in manifest["packs"]["SCAD_02"]["profiles"]["p2s"]["plates"]}
    s2_a1m_by_id = {p["plate_id"]: p for p in manifest["packs"]["SCAD_02"]["profiles"]["a1m"]["plates"]}
    assert s2_p2s_by_id["P11_Tray_40_5Man_Stag"]["object_count"] == 4
    assert s2_a1m_by_id["P04_Tray_28p5_5Man_Stag"]["object_count"] == 4

    for pk in ("p2s", "a1m"):
        s2 = manifest["packs"]["SCAD_02"]["profiles"][pk]
        names2 = " ".join(p["plate_name"] for p in s2["plates"]).lower()
        for tok in ("25mm", "28.5mm", "32mm", "40mm", "5-man", "10-man", "staggered", "ranked"):
            assert tok in names2, f"Missing {tok!r} in SCAD_02 {pk}"

        s3 = manifest["packs"]["SCAD_03"]["profiles"][pk]
        ids3 = {p["plate_id"] for p in s3["plates"]}
        for req in (
            "P01_Conv_25_to_28p5",
            "P02_Conv_25_to_32",
            "P03_Conv_28p5_to_32",
            "P04_Conv_32_to_40",
            "P05_Conv_40_to_50",
            "P06_Conv_Sq25_to_Sq30",
        ):
            assert req in ids3, f"Missing {req!r} in SCAD_03 {pk}"


def test_cooper_upload_briefs_zero_churn_and_zero_ip_hits():
    manifest = _load_manifest()
    master_p = Path(manifest["master_brief_path"])
    assert master_p.is_file()
    master_txt = master_p.read_text(encoding="utf-8")
    assert scan_text_ip_and_firewall(master_txt) == []
    assert "ZERO Title / Slug Churn" in master_txt or "ZERO TITLE / SLUG CHURN" in master_txt.upper()

    for pack_id, meta in LIVE_GRIMDAD_LISTINGS.items():
        bp = Path(manifest["packs"][pack_id]["brief_path"])
        assert bp.is_file()
        txt = bp.read_text(encoding="utf-8")
        assert scan_text_ip_and_firewall(txt) == []
        assert meta["live_title"] in txt
        assert meta["live_url"] in txt
        assert "Exclusive:** `OFF`" in txt
        assert "`Boost Me`" in txt
        assert "Hardware: NONE" in txt
        assert "0.20mm Standard @BBL P2S" in txt
        assert "0.20mm Standard @BBL A1M" in txt


def test_master_brief_gfm_table_pipe_escaping():
    manifest = _load_manifest()
    master_txt = Path(manifest["master_brief_path"]).read_text(encoding="utf-8")
    table_lines = [ln for ln in master_txt.splitlines() if ln.strip().startswith("|")]
    assert len(table_lines) >= 8
    # Every data row must have exact same column count (11 columns) after ignoring escaped \|
    for ln in table_lines:
        stripped_esc = ln.replace(r"\|", "PIPE")
        cols = [c for c in stripped_esc.strip().strip("|").split("|")]
        assert len(cols) == 11, f"Malformed GFM table row ({len(cols)} cols): {ln}"


def test_plate_index_cheat_sheets_grimdad_blue_only_and_resolution():
    import numpy as np
    from PIL import Image

    manifest = _load_manifest()
    for pack_id in ("SCAD_01", "SCAD_02", "SCAD_03"):
        for pk in ("p2s", "a1m"):
            png = Path(manifest["packs"][pack_id]["profiles"][pk]["cheat_sheet_path"])
            assert png.is_file()
            im = Image.open(png).convert("RGB")
            assert im.size == (2400, 1800)
            arr = np.asarray(im, dtype=np.int16)
            # GrimDad strict blue-only palette check: ZERO saturated orange pixels (R>180, G in 60..165, B<80)
            orange_mask = (arr[..., 0] > 180) & (arr[..., 1] > 60) & (arr[..., 1] < 165) & (arr[..., 2] < 80)
            orange_pct = 100.0 * float(orange_mask.mean())
            assert orange_pct < 0.01, f"{png.name} leaked {orange_pct:.3f}% orange pixels (GrimDad must be blue-only!)"


def test_audit_rules_v2_zero_preset_lies_on_all_six_3mfs():
    from cosplaydad.publishing.audit_rules_v2 import extract_3mf_truth_v2

    manifest = _load_manifest()
    for pack_id in ("SCAD_01", "SCAD_02", "SCAD_03"):
        for pk in ("p2s", "a1m"):
            tmf = Path(manifest["packs"][pack_id]["profiles"][pk]["tmf_path"])
            truth = extract_3mf_truth_v2(tmf)
            s = truth["summary"]
            assert s["preset_lh_mismatch"] is False
            assert s["layer_height"] == "0.2"
            assert s["support_enabled"] is False
            assert s["global_brim_type"] == "no_brim"
            assert s["defined_filament_slots"] == 1
            assert s["unused_filament_slots"] == []

