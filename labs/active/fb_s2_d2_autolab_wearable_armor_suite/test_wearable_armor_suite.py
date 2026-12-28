#!/usr/bin/env python3
"""
Unit & Integration Tests for Matched Full-Body Articulated Cosplay Armor Suite
(`test_wearable_armor_suite.py`)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import autolab_wearable_armor_suite as suite_mod
from autolab_wearable_armor_suite import (
    COSPLAYER_BODY_PRESETS,
    FOUNDRY_SHIELD_W_MM,
    MIN_MANNEQUIN_CLEARANCE_MM,
    MIN_STRAP_OUTER_WALL_MM,
    STANDARD_BAMBU_PRESETS,
    CosplayerBodySpec,
    GothicRibbedDNA,
    WearableAutoLabEvaluator,
    audit_pauldron_flexion,
    compile_dual_bed_suite_3mfs,
    generate_wearable_armor_suite,
    register_wearable_suite_domain,
    verify_wearable_armor_suite,
)
from cosplaydad.labs.autolab.ferrari_verifiers import DomainVerifierRegistry


@pytest.fixture(scope="module")
def adult_m_suite(tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("suite_adult_m")
    return generate_wearable_armor_suite("Adult M", GothicRibbedDNA(), out_dir=out_dir, export_stls=True)


@pytest.fixture(scope="module")
def dual_bed_kits(adult_m_suite, tmp_path_factory):
    kit_dir = tmp_path_factory.mktemp("kits_3mf")
    return compile_dual_bed_suite_3mfs(adult_m_suite, kit_dir, printers=("P2S", "A1M"), run_slicer=False)


# ------------------------------------------------------------------------------
# 1. CosplayerBodySpec Presets, Custom Measurements & Forge Bridge
# ------------------------------------------------------------------------------
def test_body_spec_presets_and_monotonicity():
    specs = [CosplayerBodySpec.from_preset(k) for k in ("Adult S", "Adult M", "Adult L", "Adult XL")]
    for field_name in ("head_circ_mm", "wrist_circ_mm", "forearm_circ_mm", "bicep_circ_mm", "shoulder_span_mm", "calf_circ_mm", "shin_len_mm"):
        vals = [getattr(s, field_name) for s in specs]
        assert vals[0] < vals[1] < vals[2] < vals[3], f"{field_name} not monotonically increasing: {vals}"

    # Short aliases & unit string overrides
    custom = CosplayerBodySpec.from_preset("L", wrist_circ_mm="7.5 in", head_circ_mm="60 cm")
    assert abs(custom.wrist_circ_mm - 190.5) < 0.2
    assert abs(custom.head_circ_mm - 600.0) < 0.2

    # Round-trip with canonical cosplaydad.forge.body_spec.BodySpec
    fb = specs[1].to_forge_body_spec()
    back = CosplayerBodySpec.from_forge_body_spec(fb, bicep_circ_mm=332.0)
    assert abs(back.head_circ_mm - specs[1].head_circ_mm) < 0.5
    assert abs(back.calf_circ_mm - specs[1].calf_circ_mm) < 0.5


# ------------------------------------------------------------------------------
# 2. Watertight 0/0/0/1 Topology Across All 4 Armor Pieces + 4 Fit Rings
# ------------------------------------------------------------------------------
def test_all_exported_stls_watertight_0001(adult_m_suite):
    assert adult_m_suite["all_watertight_0001"] is True
    qa_map = adult_m_suite["exported_qa"]
    assert len(qa_map) >= 12, f"Expected all 4 armor pieces + lames + split greave + dovetails + 4 fit rings, got {list(qa_map)}"
    for name, info in qa_map.items():
        assert info["watertight_0001"] is True, f"{name} failed watertight 0/0/0/1: {info}"
        assert info["open_edges"] == 0
        assert info["nonmanifold_edges"] == 0
        assert info["degenerate_tris"] == 0
        assert info["islands"] == 1
        assert info["surface_clean"] is True, f"{name} failed surface spike gate: {info}"


# ------------------------------------------------------------------------------
# 3. Piece 1 — Vented Visor Half-Mask Ergonomics, FOV, Glasses & Breathing
# ------------------------------------------------------------------------------
def test_visor_half_mask_ergonomics_and_fov(adult_m_suite):
    from cosplaydad.cad.ergonomics import mask_ergonomics as me

    mask = adult_m_suite["mask"]
    assert mask["head_collision_mm3"] <= 0.01
    assert mask["min_head_clearance_mm"] >= MIN_MANNEQUIN_CLEARANCE_MM
    assert mask["eyeglasses_collision_mm3"] <= 0.01

    fit = me.audit_mask_fit(adult_m_suite["wear_stls"]["mask_wear"], size="M", auto_seat=False, include_fov=True, include_wall_audit=True)
    assert fit["mannequin_collision_mm3"] <= 0.01
    assert fit["fov"]["combined_fov_pct"] >= 30.0
    assert fit["fov"]["downward_nav_fov_pct"] >= 20.0
    assert fit["breathing_vent_open_pct"] >= 80.0
    assert fit["eyeglasses_compatible"] is True
    assert fit["wall_uniformity"]["p05_mm"] >= 2.2


# ------------------------------------------------------------------------------
# 4. Piece 2 — 3-Lame Articulated Pauldron 0° -> 110° Arm-Raise Flexion
# ------------------------------------------------------------------------------
def test_3lame_pauldron_0_to_110_flexion(adult_m_suite):
    pauldron = adult_m_suite["pauldron"]
    assert len(pauldron["lames"]) == 3
    flex = audit_pauldron_flexion(pauldron, angles_deg=(0.0, 20.0, 40.0, 60.0, 80.0, 100.0, 110.0))
    assert flex["flexion_pass"] is True, f"Flexion failed: {flex}"
    assert flex["max_lame_to_lame_collision_mm3"] <= 0.01
    assert flex["max_lame_to_limb_collision_mm3"] <= 0.01
    assert flex["min_limb_clearance_mm"] >= MIN_MANNEQUIN_CLEARANCE_MM
    assert flex["max_exposed_gap_deg"] <= 0.5


# ------------------------------------------------------------------------------
# 5. Piece 3 — Forearm Bracer Clearances, Blind 1" Straps & COSPLAY/DAD 3D Shield
# ------------------------------------------------------------------------------
def test_bracer_clearances_straps_and_foundry_shield(adult_m_suite):
    bracer = adult_m_suite["bracer"]
    assert bracer["mannequin_collision_mm3"] <= 0.01
    assert bracer["min_mannequin_clearance_mm"] >= MIN_MANNEQUIN_CLEARANCE_MM

    # 4x blind inner-bore 1-inch strap slots with >= 3.0 mm remaining outer wall
    straps = bracer["strap_slots"]
    assert len(straps) == 4
    for s in straps:
        assert s["strap_w_mm"] >= 26.0
        assert s["exterior_protrusion_mm"] == 0.0
        assert s["remaining_outer_wall_mm"] >= MIN_STRAP_OUTER_WALL_MM
        assert s["raycast_outer_wall_mm"] >= MIN_STRAP_OUTER_WALL_MM
        assert s["wall_pass"] is True

    # Full COSPLAY / DAD 3D Armorer's Shield (>= 20 mm, NEVER retired CD3D)
    mm = bracer["maker_mark"]
    assert mm["kind"] == "full_COSPLAY_DAD_3D_shield"
    assert mm["shield_width_mm"] >= 20.0
    assert mm["groove_holes_at_probe"] >= 12
    assert mm["mark_pass"] is True


# ------------------------------------------------------------------------------
# 6. Piece 4 — Shin Greave Clearances, Goldilocks Dovetail Splits & 1" Straps
# ------------------------------------------------------------------------------
def test_greave_splits_dovetails_and_straps(adult_m_suite):
    greave = adult_m_suite["greave"]
    assert greave["mannequin_collision_mm3"] <= 0.01
    assert greave["min_mannequin_clearance_mm"] >= MIN_MANNEQUIN_CLEARANCE_MM

    dt_p2s = greave["dovetail_audit_p2s"]
    assert dt_p2s["dovetail_pass"] is True
    assert dt_p2s["n_sections"] >= 2
    assert dt_p2s["n_keys"] >= 2
    assert dt_p2s["max_key_socket_collision_mm3"] <= 0.01
    assert dt_p2s["max_key_limb_collision_mm3"] <= 0.01
    for k in dt_p2s["keys"]:
        assert 0.24 <= k["total_xy_clearance_mm"] <= 0.36

    assert greave["dovetail_audit_a1m"]["dovetail_pass"] is True
    assert len(greave["strap_slots"]) == 4
    for s in greave["strap_slots"]:
        assert s["remaining_outer_wall_mm"] >= MIN_STRAP_OUTER_WALL_MM
        assert s["raycast_outer_wall_mm"] >= MIN_STRAP_OUTER_WALL_MM


# ------------------------------------------------------------------------------
# 7. Plate-1 Fit-Test Rings & Dual-Bed P2S + A1 Mini `.3mf` Plate Audits
# ------------------------------------------------------------------------------
def test_plate1_fit_rings_and_dual_bed_3mfs(adult_m_suite, dual_bed_kits):
    ring_names = {r["name"] for r in adult_m_suite["fit_rings"]}
    assert ring_names == {"fit_ring_brow", "fit_ring_wrist", "fit_ring_forearm", "fit_ring_calf"}

    for pk, expected_preset in (("P2S", "0.20mm Standard @BBL P2S"), ("A1M", "0.20mm Standard @BBL A1M")):
        k = dual_bed_kits[pk]
        assert k["preset"] == expected_preset
        assert k["preset_ok"] is True
        assert k["plate_audit"]["passed"] is True, f"{pk} plate_audit failed: {k['plate_audit']['failures']}"
        assert Path(k["3mf"]).is_file()
        assert k["plates"] >= 2
        # Plate 1 must contain all 4 clickable fit rings!
        p1_objs = k["plate_audit"]["plates"][0]["objects"]
        assert len(p1_objs) == 4


# ------------------------------------------------------------------------------
# 8. Parametric S -> XL & Custom Asymmetric Cosplayer Scaling
# ------------------------------------------------------------------------------
def test_parametric_s_xl_and_custom_scaling(tmp_path):
    s_suite = generate_wearable_armor_suite("Adult S", out_dir=tmp_path / "S", export_stls=True)
    xl_suite = generate_wearable_armor_suite("Adult XL", out_dir=tmp_path / "XL", export_stls=True)

    assert s_suite["all_watertight_0001"] is True
    assert xl_suite["all_watertight_0001"] is True
    assert s_suite["mask"]["head_collision_mm3"] <= 0.01
    assert xl_suite["mask"]["head_collision_mm3"] <= 0.01
    assert s_suite["bracer"]["mannequin_collision_mm3"] <= 0.01
    assert xl_suite["bracer"]["mannequin_collision_mm3"] <= 0.01
    assert s_suite["greave"]["mannequin_collision_mm3"] <= 0.01
    assert xl_suite["greave"]["mannequin_collision_mm3"] <= 0.01

    # Adult XL inner spans strictly larger than Adult S across all 4 fit rings!
    s_spans = {r["name"]: r["inner_span_x_mm"] for r in s_suite["fit_rings"]}
    xl_spans = {r["name"]: r["inner_span_x_mm"] for r in xl_suite["fit_rings"]}
    for rk in s_spans:
        assert xl_spans[rk] > s_spans[rk] + 4.0, f"{rk} did not scale cleanly S->XL: S={s_spans[rk]}, XL={xl_spans[rk]}"

    # Tall XL greave must split cleanly to fit A1 Mini (180 mm height limit!)
    for pp in xl_suite["greave"]["a1m_print_parts"]:
        bb = pp["manifold"].bounding_box()
        assert float(bb[5] - bb[2]) <= 174.0, f"XL A1M greave part {pp['name']} exceeds 174 mm: {bb[5]-bb[2]:.1f}"


# ------------------------------------------------------------------------------
# 9. AutoLab `domain="wearable"` Fail-Closed Hook & Studio Firewall Compliance
# ------------------------------------------------------------------------------
def test_autolab_wearable_hook_fail_closed(adult_m_suite):
    reg = DomainVerifierRegistry()
    register_wearable_suite_domain(reg)
    assert "wearable_suite" in reg.domains

    # Clean suite passes
    ok_res = reg.verify("wearable_suite", adult_m_suite, run_slicer=False)
    assert ok_res.qa_pass is True
    assert ok_res.ferrari_score >= 95.0

    # Synthetic injected mannequin collision fails CLOSED!
    bad_coll = {**adult_m_suite, "greave": {**adult_m_suite["greave"], "mannequin_collision_mm3": 12.5}}
    fail_res = reg.verify("wearable_suite", bad_coll, run_slicer=False)
    assert fail_res.qa_pass is False
    assert any("GREAVE_SHIN_COLLISION" in f for f in fail_res.failures)

    # Synthetic thin strap wall fails CLOSED!
    bad_strap = {
        **adult_m_suite,
        "bracer": {
            **adult_m_suite["bracer"],
            "strap_slots": [{"label": "bad_slot", "remaining_outer_wall_mm": 1.8, "raycast_outer_wall_mm": 1.8}],
        },
    }
    fail_strap = verify_wearable_armor_suite(bad_strap, run_slicer=False)
    assert fail_strap.qa_pass is False
    assert any("STRAP_WALL_THIN" in f for f in fail_strap.failures)


def test_studio_guardrails_firewall_and_maker_mark_policy():
    src_text = (HERE / "autolab_wearable_armor_suite.py").read_text(encoding="utf-8")
    # Strict VelvetCaliper firewall (zero bleed!)
    assert not re.search(r"velvetcaliper|cults3d|mw_10[0-9]|mw_11[0-7]", src_text, re.IGNORECASE)
    # Full COSPLAY / DAD 3D shield >= 20 mm; never retired CD3D mini stamp
    assert FOUNDRY_SHIELD_W_MM >= 20.0
    assert 'kind="mini"' not in src_text
    assert STANDARD_BAMBU_PRESETS == ("0.20mm Standard @BBL P2S", "0.20mm Standard @BBL A1M")
