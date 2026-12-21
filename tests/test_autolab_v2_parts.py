"""Smoke & regression tests for AutoLab V2 Engine + Reusable 10-Part LEGO Foundry SDK."""

from __future__ import annotations

from pathlib import Path

from cosplaydad.cad import parts as lego
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    compose_part_macro_blind_ab,
    grade_process,
)


def test_lego_parts_sdk_exports_all_master_parts() -> None:
    expected = [
        "lego_radial_axe_blade",
        "lego_curved_shaft_with_recessed_panels",
        "lego_smooth_crescent_cutter",
        "lego_dwarven_knotwork_socket",
        "lego_dwarven_leather_grip_bay",
        "lego_dwarven_war_poll",
        "lego_dwarven_diamond_cheek",
        "lego_dwarven_octagonal_pommel",
        "lego_dwarven_crossguard",
        "lego_cathedral_arcade_crossguard",
        "lego_cathedral_ricasso_shrine",
        "lego_cathedral_tabernacle_pommel",
        "lego_gothic_winged_socket",
        "build_analytical_wrapped_leather_grip",
        "build_mirrored_shingle_leather_grip",
        "build_chiseled_dwarven_plait_panel",
        "build_angular_dwarven_fretwork_panel",
        "build_engraved_runes_cutters",
        "build_sharp_arris_fluted_barrel",
        "build_double_terrace_pierced_window",
        "build_beaded_collar_ring",
        "build_forged_hammer_peen_plate",
        "build_organic_oak_wood_shaft",
        "build_taut_diagonal_leather_wrap",
    ]
    for name in expected:
        assert hasattr(lego, name), f"Missing LEGO Master Part: {name}"
        assert callable(getattr(lego, name))


def test_v3_museum_forged_and_organic_primitives_watertight() -> None:
    peen = lego.build_forged_hammer_peen_plate(
        [(-15.0, -15.0), (15.0, -15.0), (15.0, 15.0), (-15.0, 15.0)],
        y_back=5.0,
        y_front=10.0,
        sy=1.0,
        step_mm=3.0,
    )
    assert peen.num_tri() > 100 and peen.volume() > 1000.0
    oak = lego.build_organic_oak_wood_shaft(0.0, 60.0, rx=20.0, ry=18.0, n_theta=72, n_z=20)
    assert oak.num_tri() > 500 and oak.volume() > 40_000.0
    leather = lego.build_taut_diagonal_leather_wrap(0.0, 60.0, rx=20.0, ry=18.0, n_turns=2.5)
    assert leather.num_tri() > 500 and leather.volume() > 40_000.0


def test_part_macro_helper_exported() -> None:
    assert callable(compose_part_macro_blind_ab)


def test_grade_process_preserves_before_state_when_all_reverted(tmp_path: Path) -> None:
    lp = tmp_path / "ledger.jsonl"
    led = AutoLabLedger(lp)
    # Asset A: 2 kept upgrades
    led.append({
        "asset_id": "S2_Sword",
        "prop_class": "greatsword",
        "iteration": "R2",
        "technique_tag": "lego_upgrade",
        "decision": "KEEP",
        "blind_score_before": 6.0,
        "blind_score_after": 7.5,
        "metrics_before": {"silhouette_iou": 93.0},
        "metrics_after": {"silhouette_iou": 95.0},
    })
    # Asset B: single control benchmark that reverted (must preserve BEFORE=4.0, not rejected AFTER=3.5!)
    led.append({
        "asset_id": "B4_Control",
        "prop_class": "dagger",
        "iteration": "BF",
        "technique_tag": "blender_voxel_finish",
        "decision": "REVERT",
        "blind_score_before": 4.0,
        "blind_score_after": 3.5,
        "metrics_before": {"silhouette_iou": 78.6},
        "metrics_after": {"silhouette_iou": 78.6},
    })

    sc = grade_process(lp)
    assert sc["assets"]["B4_Control"]["end_blind_score"] == 4.0
    assert sc["assets"]["B4_Control"]["delta_blind_score"] == 0.0
    assert sc["assets"]["S2_Sword"]["delta_blind_score"] == 1.5
    assert sc["assets"]["S2_Sword"]["rel_error_reduction_pct"] > 20.0
    assert sc["process_grade_out_of_10"] >= 7.0
