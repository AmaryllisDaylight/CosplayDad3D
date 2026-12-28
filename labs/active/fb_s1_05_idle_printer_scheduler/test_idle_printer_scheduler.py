"""
Pytest Suite for Zero-Idle Printer Scheduler (`test_idle_printer_scheduler.py`)
===============================================================================
Covers hard floor gates, time-window constraints, bed/material/AMS constraints,
VelvetCaliper firewall, decoupled `print_roi_scorer` JSON contract + standalone
`catalog_master.json` fallback, state lifecycle, print-back calibration, and CLI.
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from catalog_scanner import scan_catalog_snapshot
from filament_engine import (
    hex_to_canonical_filament,
    normalize_filament,
    optimize_job_sequence_2opt_belady,
    plan_ams_swaps,
)
from idle_printer_scheduler import (
    IdlePrinterScheduler,
    check_printer_constraints,
    resolve_time_window,
)
from next_print_cli import main as cli_main
from schemas import (
    STANDARD_PRESET_A1M,
    STANDARD_PRESET_P2S,
    PlateSpec,
    PrintCandidate,
    QueueSnapshot,
    default_printer_fleet,
    is_velvetcaliper_model,
)
from state_ledger import SchedulerStateStore, parse_fit_note


def _make_synthetic_snapshot() -> QueueSnapshot:
    cands = [
        PrintCandidate(
            model_id="MW_203_Quick_Fidget",
            code="MW_203",
            title="Quick Planetary Fidget",
            stage="needs_emberstage",
            series_band="viral_utility",
            roi_score=88.0,
            tmf_path="/fake/MW_203.3mf",
            est_hours=1.8,
            est_grams=58.0,
            filaments=["PLA Matte Black"],
            max_obj_dims_mm=(72.0, 72.0, 22.0),
            plate_footprint_mm=(72.0, 72.0, 22.0),
            profiles_3mf=1,
        ),
        PrintCandidate(
            model_id="MW_207_Daytime_Lamp",
            code="MW_207",
            title="Daytime Caustic Lamp",
            stage="needs_emberstage",
            series_band="viral_utility",
            roi_score=91.0,
            tmf_path="/fake/MW_207.3mf",
            est_hours=5.2,
            est_grams=175.0,
            filaments=["PLA Basic White", "PLA Silk Gold"],
            simultaneous_colors=2,
            max_obj_dims_mm=(138.0, 138.0, 152.0),
            plate_footprint_mm=(138.0, 138.0, 152.0),
            profiles_3mf=1,
        ),
        PrintCandidate(
            model_id="MW_49_Overnight_Pauldron",
            code="MW_49",
            title="Overnight Druid Pauldron",
            stage="needs_emberstage",
            series_band="hero_cosplay",
            roi_score=86.0,
            tmf_path="/fake/MW_49.3mf",
            est_hours=10.4,
            est_grams=340.0,
            filaments=["PLA Matte Black", "PLA Silk Gold"],
            simultaneous_colors=2,
            max_obj_dims_mm=(235.0, 195.0, 210.0),
            plate_footprint_mm=(235.0, 195.0, 210.0),
            profiles_3mf=1,
        ),
        PrintCandidate(
            model_id="MW_99_Giant_14h_Monolith",
            code="MW_99",
            title="Giant 14h Monolith",
            stage="needs_emberstage",
            series_band="hero_cosplay",
            roi_score=96.0,
            tmf_path="/fake/MW_99.3mf",
            est_hours=14.0,
            est_grams=490.0,
            filaments=["PLA Basic Red"],
            max_obj_dims_mm=(240.0, 220.0, 235.0),
            plate_footprint_mm=(240.0, 220.0, 235.0),
            profiles_3mf=1,
        ),
        PrintCandidate(
            model_id="MW_11_H2S_Oversized_Dagger",
            code="MW_11",
            title="H2S Oversized Dagger",
            stage="needs_emberstage",
            series_band="hero_cosplay",
            roi_score=95.0,
            tmf_path="/fake/MW_11.3mf",
            est_hours=4.0,
            est_grams=150.0,
            filaments=["PLA Basic Grey"],
            max_obj_dims_mm=(272.0, 62.0, 153.0),
            plate_footprint_mm=(272.0, 62.0, 153.0),
            profile_printer_model="Bambu Lab H2S",
            profile_bed_mm=(340.0, 320.0, 340.0),
            profiles_3mf=1,
        ),
        PrintCandidate(
            model_id="MW_88_ABS_Enclosure_Part",
            code="MW_88",
            title="ABS High-Temp Bracket",
            stage="needs_emberstage",
            series_band="viral_utility",
            roi_score=85.0,
            tmf_path="/fake/MW_88.3mf",
            est_hours=2.0,
            est_grams=60.0,
            filaments=["ABS Matte Black"],
            material_family="ABS",
            requires_enclosure=True,
            max_obj_dims_mm=(90.0, 90.0, 40.0),
            plate_footprint_mm=(90.0, 90.0, 40.0),
            profiles_3mf=1,
        ),
        PrintCandidate(
            model_id="MW_89_Five_Color_Badge",
            code="MW_89",
            title="Five Color Badge",
            stage="needs_emberstage",
            series_band="viral_utility",
            roi_score=92.0,
            tmf_path="/fake/MW_89.3mf",
            est_hours=1.5,
            est_grams=40.0,
            filaments=["PLA Matte Black", "PLA Basic White", "PLA Silk Gold", "PLA Basic Red", "PLA Basic Blue"],
            simultaneous_colors=5,
            max_obj_dims_mm=(80.0, 80.0, 12.0),
            plate_footprint_mm=(80.0, 80.0, 12.0),
            profiles_3mf=1,
        ),
        PrintCandidate(
            model_id="MW_101_Honkai_Star_Rail_Kit",
            code="MW_101",
            title="VelvetCaliper HSR Brooch Kit",
            stage="needs_emberstage",
            series_band="franchise_collection",
            roi_score=99.0,
            tmf_path="/fake/MW_101.3mf",
            est_hours=1.5,
            est_grams=45.0,
            filaments=["PLA Silk Gold"],
            max_obj_dims_mm=(90.0, 90.0, 20.0),
            plate_footprint_mm=(90.0, 90.0, 20.0),
            is_velvetcaliper=True,
            profiles_3mf=1,
        ),
    ]
    fast_wins = [
        PrintCandidate(
            model_id="MW_223_Clicker_Pad",
            code="MW_223",
            title="Quad Clicker Pad",
            stage="ready_to_upload",
            series_band="viral_utility",
            roi_score=94.0,
            printed=True,
            has_ready=True,
            real_photos=5,
            profiles_3mf=2,
            drive_rel_path="04_MakerWorld_Models/MW_223_Clicker_Pad",
        ),
        PrintCandidate(
            model_id="MW_229_Orrery_Station",
            code="MW_229",
            title="Clockwork Orrery Station",
            stage="five_yard_line",
            series_band="viral_utility",
            roi_score=87.0,
            printed=True,
            has_ready=False,
            real_photos=12,
            profiles_3mf=1,
            drive_rel_path="04_MakerWorld_Models/MW_229_Orrery_Station",
        ),
    ]
    return QueueSnapshot(source="synthetic_test", candidates=cands, fast_wins=fast_wins)


def test_hard_window_constraints_never_violated(tmp_path: Path) -> None:
    store = SchedulerStateStore(tmp_path)
    sched = IdlePrinterScheduler(_make_synthetic_snapshot(), state_store=store)
    now = dt.datetime(2026, 12, 28, 13, 0, 0)

    # 3h window MUST NEVER return 14h monolith or 10.4h pauldron or 5.2h lamp
    res = sched.recommend_next(max_hours=3.0, printer_id="p2s", top_n=10, now=now)
    ids = [r["model_id"] for r in res["recommendations"]]
    assert "MW_99_Giant_14h_Monolith" not in ids
    assert "MW_49_Overnight_Pauldron" not in ids
    assert "MW_207_Daytime_Lamp" not in ids
    assert "MW_203_Quick_Fidget" in ids
    for r in res["recommendations"]:
        assert r["job_hours"] <= 3.0 + 1e-6

    # Overnight slot strongly prefers 10.4h zero-swap pauldron over 1.8h quick fidget
    ov = sched.recommend_next(window="overnight", printer_id="p2s", top_n=5, now=dt.datetime(2026, 12, 28, 22, 0, 0))
    assert ov["recommendations"][0]["model_id"] == "MW_49_Overnight_Pauldron"
    for r in ov["recommendations"]:
        assert r["job_hours"] <= 14.0 + 1e-6


def test_finish_by_and_clock_auto_windows() -> None:
    t_midday = dt.datetime(2026, 12, 28, 13, 0, 0)
    w_fin = resolve_time_window("auto", finish_by="16:30", now=t_midday)
    assert abs(w_fin.max_hours - 3.5) < 0.05

    # Wrapping past midnight (e.g. 22:00 -> 07:30 next day = 9.5h)
    t_night = dt.datetime(2026, 12, 28, 22, 0, 0)
    w_wrap = resolve_time_window("auto", finish_by="07:30", now=t_night)
    assert abs(w_wrap.max_hours - 9.5) < 0.05

    # Auto clock awareness
    assert resolve_time_window("auto", now=dt.datetime(2026, 12, 28, 22, 30)).name == "overnight"
    assert resolve_time_window("auto", now=dt.datetime(2026, 12, 28, 19, 15)).name == "quick"
    assert resolve_time_window("auto", now=dt.datetime(2026, 12, 28, 10, 0)).name == "daytime"


def test_fleet_bed_brim_enclosure_and_ams_constraints() -> None:
    fleet = default_printer_fleet()
    p2s, a1m = fleet["p2s"], fleet["a1m"]
    assert p2s.standard_preset == STANDARD_PRESET_P2S
    assert a1m.standard_preset == STANDARD_PRESET_A1M

    snap = _make_synthetic_snapshot()
    by_id = {c.model_id: c for c in snap.candidates}

    # 240mm monolith fits P2S, BLOCKED on A1 Mini
    assert check_printer_constraints(by_id["MW_99_Giant_14h_Monolith"], p2s)[0] is True
    assert check_printer_constraints(by_id["MW_99_Giant_14h_Monolith"], a1m)[0] is False

    # 272mm H2S dagger BLOCKED on P2S and A1 Mini
    assert check_printer_constraints(by_id["MW_11_H2S_Oversized_Dagger"], p2s)[0] is False
    assert check_printer_constraints(by_id["MW_11_H2S_Oversized_Dagger"], a1m)[0] is False

    # ABS fits enclosed P2S, BLOCKED on open-frame A1 Mini
    assert check_printer_constraints(by_id["MW_88_ABS_Enclosure_Part"], p2s)[0] is True
    assert check_printer_constraints(by_id["MW_88_ABS_Enclosure_Part"], a1m)[0] is False

    # 5 simultaneous colors BLOCKED on 4-slot AMS
    assert check_printer_constraints(by_id["MW_89_Five_Color_Badge"], p2s)[0] is False

    # Brim overflow: 174mm part + 8mm brim (= +16mm -> 190mm) exceeds 180mm A1 Mini!
    brim_part = PrintCandidate(
        model_id="MW_TEST_Brim",
        code="MW_TEST",
        title="Brim Overflow Part",
        stage="needs_emberstage",
        tmf_path="/fake/brim.3mf",
        max_obj_dims_mm=(174.0, 120.0, 60.0),
        plate_footprint_mm=(174.0, 120.0, 60.0),
        brim_width_mm=8.0,
    )
    assert check_printer_constraints(brim_part, a1m)[0] is False
    assert check_printer_constraints(brim_part, p2s)[0] is True


def test_velvetcaliper_firewall_default_and_opt_in(tmp_path: Path) -> None:
    assert is_velvetcaliper_model("MW_101_Honkai_Star_Rail") is True
    assert is_velvetcaliper_model("MW_117_Warframe") is True
    assert is_velvetcaliper_model("MW_118_Suncatchers", series_band="franchise_collection") is False
    assert is_velvetcaliper_model("MW_42_EmberCore_Staff") is False

    store = SchedulerStateStore(tmp_path)
    sched = IdlePrinterScheduler(_make_synthetic_snapshot(), state_store=store)
    res_default = sched.recommend_next(max_hours=5.0, printer_id="p2s", top_n=10)
    assert all(r["model_id"] != "MW_101_Honkai_Star_Rail_Kit" for r in res_default["recommendations"])

    res_opt_in = sched.recommend_next(max_hours=5.0, printer_id="p2s", top_n=10, include_velvetcaliper=True)
    assert any(r["model_id"] == "MW_101_Honkai_Star_Rail_Kit" for r in res_opt_in["recommendations"])


def test_ams_zero_swap_bonus_and_belady_eviction() -> None:
    # Bambu default neutral grey #C8C8C8 must map to Grey (zero swaps against PLA Basic Grey),
    # NOT metallic Silk Silver unless explicitly Silk/Silver!
    g_tough = hex_to_canonical_filament("#C8C8C8", filament_setting="Bambu PLA Tough+ @BBL P2S", filament_type="PLA")
    assert g_tough.color == "Grey"
    s_silk = hex_to_canonical_filament("#C8C8C8", filament_setting="Bambu PLA Silk Silver", filament_type="PLA")
    assert s_silk.color == "Silver"

    loaded = ["PLA Matte Black", "PLA Basic Grey", "PLA Silk Gold", "PLA Basic White"]
    p0 = plan_ams_swaps(["PLA Matte Black", "PLA Silk Gold", g_tough.label], loaded, ams_slots=4)
    assert p0.zero_swap is True
    assert p0.swaps_needed == 0

    # Belady eviction should evict the spool NOT needed in upcoming jobs (PLA Basic Grey -> Slot 2)
    future = [
        ["PLA Matte Black"],
        ["PLA Silk Gold", "PLA Basic White"],
    ]
    pb = plan_ams_swaps(
        ["PLA Basic Red"],
        loaded,
        ams_slots=4,
        future_jobs_spools=future,
        eviction_policy="belady",
    )
    assert pb.swaps_needed == 1
    assert pb.swap_actions[0]["remove"] == "PLA Basic Grey"


def test_state_lifecycle_and_printback_calibration(tmp_path: Path) -> None:
    store = SchedulerStateStore(tmp_path)
    snap = _make_synthetic_snapshot()
    now = dt.datetime(2026, 12, 28, 13, 0, 0)

    # Start hides MW_203 from recommendations
    store.mark_started("MW_203_Quick_Fidget", "p2s", est_hours=1.8, est_grams=58.0, material="PLA Silk", now=now)
    sched = IdlePrinterScheduler(snap, state_store=store)
    res = sched.recommend_next(max_hours=3.0, printer_id="p2s", top_n=5, now=now)
    assert all(r["model_id"] != "MW_203_Quick_Fidget" for r in res["recommendations"])

    # Done logs feedback + updates calibration summary + parses clearance fit note
    rec, cal = store.mark_done(
        "MW_203_Quick_Fidget",
        actual_hours=2.16,
        actual_grams=52.0,
        fit_note="Silk PLA peg +0.05mm tight",
        now=now + dt.timedelta(hours=2.2),
    )
    assert rec["parsed_clearance"]["recommended_clearance_delta_mm"] == pytest.approx(0.05)
    assert cal.sample_count == 1
    assert "PLA Silk" in cal.clearance_offsets_mm

    # Snooze hides MW_207 until expiry, then reappears
    store.mark_snooze("MW_207_Daytime_Lamp", days=7, now=now)
    assert "MW_207_Daytime_Lamp" in store.active_suppressed_ids(now=now + dt.timedelta(days=3))
    assert "MW_207_Daytime_Lamp" not in store.active_suppressed_ids(now=now + dt.timedelta(days=8))

    # Skip permanently hides until unskipped
    store.mark_skip("MW_49_Overnight_Pauldron", reason="Out of matte black", now=now)
    assert "MW_49_Overnight_Pauldron" in store.active_suppressed_ids(now=now + dt.timedelta(days=30))

    # Spools set persists normalized labels
    pr = store.set_spools("p2s", ["Matte Black", "Silk Gold", "Basic Red", "Basic White"])
    assert pr.loaded_spools[2] == "PLA Basic Red"


def test_decoupled_roi_scorer_json_contract_and_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    roi_payload = {
        "schema_version": "1.0",
        "ranked_candidates": [
            {
                "id": "MW_301_Hero_Prop",
                "title": "Hero Prop From ROI Scorer",
                "stage": "needs_emberstage",
                "roi_score": 93.5,
                "estimated_hours": 3.4,
                "pla_g": 118.0,
                "filaments": ["PLA Matte Black", "PLA Silk Gold"],
                "bbox_mm": [150, 120, 95],
                "tmf_path": "/fake/MW_301.3mf",
            },
            {
                "id": "MW_302_Already_Printed",
                "title": "Already Printed Ready Kit",
                "stage": "ready_to_upload",
                "roi_score": 97.0,
                "printed": True,
                "real_photos": 6,
            },
        ],
    }
    roi_file = tmp_path / "roi_out.json"
    roi_file.write_text(json.dumps(roi_payload), encoding="utf-8")
    state_dir = tmp_path / "state"
    opened: list[str] = []

    rc = cli_main(
        [
            "--state-dir",
            str(state_dir),
            "--catalog-json",
            str(tmp_path / "nonexistent_catalog.json"),
            "--roi-json",
            str(roi_file),
            "--window",
            "daytime",
            "--open",
            "--json",
        ],
        open_hook=lambda p: (opened.append(p) or True),
    )
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["recommendations"][0]["model_id"] == "MW_301_Hero_Prop"
    assert out["fast_wins"][0]["model_id"] == "MW_302_Already_Printed"
    assert opened == ["/fake/MW_301.3mf"]

    # Also verify human-readable output works cleanly
    rc2 = cli_main(
        [
            "--state-dir",
            str(state_dir),
            "--catalog-json",
            str(tmp_path / "nonexistent_catalog.json"),
            "--roi-json",
            str(roi_file),
            "--window",
            "daytime",
        ]
    )
    assert rc2 == 0
    txt = capsys.readouterr().out
    assert "PRINT RIGHT NOW" in txt
    assert "ALREADY PRINTED" in txt
    assert "Hero Prop From ROI Scorer" in txt


def test_2opt_belady_sequencing_cuts_swaps_dramatically() -> None:
    loaded = ["PLA Matte Black", "PLA Basic Grey", "PLA Silk Gold", "PLA Basic White"]
    # Adversarial interleaved jobs switching between Red, Blue, Cyan, Green, Purple repeatedly
    interleaved = [
        ["PLA Basic Red"],
        ["PLA Basic Blue"],
        ["PLA Basic Cyan"],
        ["PLA Basic Green"],
        ["PLA Basic Purple"],
        ["PLA Basic Red"],
        ["PLA Basic Blue"],
        ["PLA Basic Cyan"],
        ["PLA Basic Green"],
        ["PLA Basic Purple"],
        ["PLA Matte Black", "PLA Silk Gold"],
    ]
    # Naive FIFO in original order
    cur = list(loaded)
    naive_swaps = 0
    for jf in interleaved:
        sp = plan_ams_swaps(jf, cur, ams_slots=4, eviction_policy="fifo")
        naive_swaps += sp.swaps_needed
        cur = list(sp.resulting_spools)

    order, plans, opt_swaps, opt_zero = optimize_job_sequence_2opt_belady(interleaved, loaded, ams_slots=4)
    assert len(order) == len(interleaved)
    assert sorted(order) == list(range(len(interleaved)))
    # 5 unique new colors -> theoretical optimum is AT MOST 5 swaps (vs 10+ naive)!
    assert opt_swaps <= 5
    assert opt_swaps <= naive_swaps * 0.55
    assert opt_zero >= 6


def test_dual_printer_fleet_concurrent_dispatch(tmp_path: Path) -> None:
    store = SchedulerStateStore(tmp_path)
    sched = IdlePrinterScheduler(_make_synthetic_snapshot(), state_store=store)
    plan = sched.plan_fleet_weekend_batch(horizon_hours=24.0, now=dt.datetime(2026, 12, 28, 9, 0))
    assert plan.eviction_policy == "fleet_dp_knapsack+2opt+belady"
    printers_used = {s.printer_id for s in plan.slots}
    model_ids = [s.model_id for s in plan.slots]
    assert len(model_ids) == len(set(model_ids)), "Fleet dispatcher must never double-book a model!"
    assert "a1m" in printers_used and "p2s" in printers_used
    # Oversized 240mm monolith / 235mm pauldron MUST ONLY land on P2S, never A1M
    for s in plan.slots:
        if s.model_id in ("MW_49_Overnight_Pauldron", "MW_99_Giant_14h_Monolith", "MW_88_ABS_Enclosure_Part"):
            assert s.printer_id == "p2s"


def test_real_catalog_smoke_readonly(tmp_path: Path) -> None:
    """Smoke test against Kevin's real Drive catalog_master.json (strictly READ-ONLY)."""
    from cosplaydad.config import find_drive_root

    droot = find_drive_root()
    cpath = droot / "catalog_master.json"
    if not cpath.is_file():
        pytest.skip("Real Google Drive catalog_master.json not mounted in this environment")

    mtime_before = cpath.stat().st_mtime_ns
    snap = scan_catalog_snapshot(drive_root=droot)
    assert len(snap.candidates) >= 50
    assert len(snap.fast_wins) >= 10
    assert all(not c.is_velvetcaliper for c in snap.candidates)
    assert sum(1 for c in snap.candidates if c.geometry_verified) >= 50

    store = SchedulerStateStore(tmp_path / "real_state")
    sched = IdlePrinterScheduler(snap, state_store=store)
    res = sched.recommend_next(window="daytime", printer_id="p2s", top_n=3)
    assert len(res["recommendations"]) == 3
    assert len(res["fast_wins"]) == 3
    for r in res["recommendations"]:
        assert r["job_hours"] <= 6.5 + 1e-6
        assert Path(r["tmf_path"]).suffix.lower() == ".3mf"

    # Verify Drive untouched
    assert cpath.stat().st_mtime_ns == mtime_before
