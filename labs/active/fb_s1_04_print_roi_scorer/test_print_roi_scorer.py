#!/usr/bin/env python3
"""
Pytest verification suite for `print_roi_scorer.py` (`test_print_roi_scorer.py`)
================================================================================
Covers:
  - Real 235-model Google Drive catalog scoring (strictly read-only)
  - 100% Lane A coverage of actionable printed-unshipped models & verifying separation
  - VelvetCaliper (`MW_100`–`MW_117`, `VC_*`, Cults3D) strict firewall (real + synthetic)
  - Real `.3mf` `Metadata/slice_info.config` parsing accuracy on Drive files
  - Empirical traction learning from `CosplayDad3D_Social_Tracking_Log.xlsx`
  - Deterministic ranking stability & warm-cache performance (<5s)
  - Decision card explainability & MakerWorld Exclusive = OFF guardrail
"""

from __future__ import annotations

import json
import sys
import time
import zipfile
from pathlib import Path

import pytest

WORKSPACE = Path(r"c:\P\CosplayDad3D")
SPRINT_DIR = WORKSPACE / "labs" / "active" / "fb_s1_04_print_roi_scorer"
STAGING_DIR = WORKSPACE / "_local_blitz_staging" / "fb_s1_04_print_roi_scorer"

if str(WORKSPACE) not in sys.path:
    sys.path.insert(0, str(WORKSPACE))
if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))

from cosplaydad.config import find_drive_root
import print_roi_scorer as prs


@pytest.fixture(scope="module")
def drive_root() -> Path:
    droot = find_drive_root()
    assert droot.is_dir(), f"Drive root missing: {droot}"
    return droot


@pytest.fixture(scope="module")
def scored_result(drive_root: Path) -> dict:
    return prs.score_and_triage_catalog(drive_root=drive_root, cache_dir=STAGING_DIR, force_refresh=False)


def test_scores_all_235_models_without_crash(drive_root: Path, scored_result: dict) -> None:
    cat = prs.load_catalog(drive_root)
    assert len(cat["models"]) >= 235
    assert scored_result["summary"]["total_catalog_models"] == len(cat["models"])
    assert len(scored_result["all_models_index"]) == len(cat["models"])


def test_lane_a_captures_all_actionable_printed_unshipped(drive_root: Path, scored_result: dict) -> None:
    cat = prs.load_catalog(drive_root)
    expected_a = set()
    expected_verifying = set()
    for m in cat["models"]:
        st = m["stage"]
        pub_st = str(m.get("publish_status") or "").upper()
        printed = bool(m.get("flags", {}).get("printed") or m.get("counts", {}).get("real_photos", 0) > 0)
        if st in ("published", "withdrawn", "shelved", "restricted") or pub_st in (
            "LIVE",
            "WITHDRAWN",
            "SHELVED",
            "DIRECT_WEB_ONLY",
            "RESTRICTED",
        ):
            continue
        if st == "verifying" or pub_st == "VERIFYING":
            expected_verifying.add(m["id"])
            continue
        if printed and not prs.is_velvet_caliper_model(m):
            expected_a.add(m["id"])

    actual_a = {x["model_id"] for x in scored_result["lane_a_fast_wins"]}
    actual_v = {x["model_id"] for x in scored_result["in_flight_verifying"]}
    assert actual_a == expected_a
    assert actual_v == expected_verifying
    assert len(actual_a) >= 20
    # Must be ordered by fewest minutes to LIVE first
    mins = [x["est_minutes_to_live"] for x in scored_result["lane_a_fast_wins"]]
    assert mins == sorted(mins)


def test_velvet_caliper_firewall_real_and_synthetic(scored_result: dict) -> None:
    # Zero leaks in real output
    public_rows = (
        scored_result["lane_a_fast_wins"]
        + scored_result["lane_b_high_roi_prints"]
        + scored_result["lane_b_overnight_hero_prints"]
        + scored_result["lane_c_hold_backlog"]
    )
    for row in public_rows:
        assert not prs.is_velvet_caliper_model(
            {
                "id": row["model_id"],
                "code": row["code"],
                "title": row["title"],
                "drive_rel_path": row["drive_rel_path"],
            }
        ), f"VelvetCaliper leak detected: {row['model_id']}"

    # Synthetic boundary tests (MW_100..MW_117 firewalled; MW_99 & MW_118 allowed)
    assert prs.is_velvet_caliper_model({"id": "MW_100_Genshin_Impact", "code": "MW_100", "title": "Genshin"})
    assert prs.is_velvet_caliper_model({"id": "MW_109_Clair_Obscur", "code": "MW_109", "title": "Expedition 33"})
    assert prs.is_velvet_caliper_model({"id": "MW_117_Warframe_Valve", "code": "MW_117", "title": "Warframe"})
    assert prs.is_velvet_caliper_model({"id": "VC_11_Brooch", "code": "VC_11", "title": "VelvetCaliper Pin"})
    assert not prs.is_velvet_caliper_model({"id": "MW_99_Baroque_Crest", "code": "MW_99", "title": "Crest"})
    assert not prs.is_velvet_caliper_model({"id": "MW_118_Suncatchers", "code": "MW_118", "title": "Suncatchers"})


def test_excluded_statuses_never_in_actionable_lanes(scored_result: dict) -> None:
    actionable_ids = {
        x["model_id"]
        for x in (
            scored_result["lane_a_fast_wins"]
            + scored_result["lane_b_high_roi_prints"]
            + scored_result["lane_b_overnight_hero_prints"]
        )
    }
    # Known withdrawn, shelved, direct_web_only, verifying, published
    for forbidden in (
        "MW_304A_Jester_Mask_The_Freak_Circus",
        "MW_96_Theater_Performer_Giant_Lollipop_Figurine",
        "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle",
        "MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask",
        "MW_501_Wilds_And_Trench_10pc_Scatter_Pack",
        "MW_31_Octagonal_European_4in1_Chainmail_Full_Plate",
    ):
        assert forbidden not in actionable_ids, f"Forbidden/excluded model leaked into actionable queue: {forbidden}"


def test_real_3mf_slice_info_parsing(drive_root: Path) -> None:
    targets = [
        (
            "04_MakerWorld_Models/MW_311A_Evangelion_Rei_Interface_Headset/MakerWorld_Ready/MW_311A_Rei_Interface_Headset_SingleColor_1Plate_Bambu_P2S.3mf",
            2.72,
            42.7,
        ),
        (
            "04_MakerWorld_Models/MW_311B_Evangelion_Asuka_Interface_Headset/MakerWorld_Ready/MW_311B_Asuka_Interface_Headset_SingleColor_1Plate_Bambu_P2S.3mf",
            2.66,
            42.5,
        ),
        (
            "04_MakerWorld_Models/MW_311A_Evangelion_Rei_Interface_Headset/06_Bambu_3MF_Profile/MW_311_Combined_Rei_And_Asuka_SinglePrint_4Color_AMS_Bambu_P2S.3mf",
            15.77,
            252.0,
        ),
    ]
    for rel, exp_h, exp_g in targets:
        fp = drive_root / rel
        assert fp.is_file(), f"Missing real sliced 3MF: {fp}"
        with zipfile.ZipFile(fp, "r") as zf:
            xml = zf.read("Metadata/slice_info.config").decode("utf-8", errors="ignore")
        parsed = prs.parse_slice_info_config(xml)
        assert parsed is not None
        assert abs(parsed["total_hours"] - exp_h) <= 0.05
        assert abs(parsed["total_grams"] - exp_g) <= 0.5
        assert parsed["plate_count"] == 1


def test_empirical_traction_learned_from_excel(scored_result: dict) -> None:
    s = scored_result["summary"]
    assert s["excel_tracked_models"] >= 50
    assert s["excel_catalog_matched"] >= 50
    bms = scored_result["empirical_category_benchmarks"]
    assert len(bms) >= 7
    # Categories backed by real live models must carry real non-zero stats
    assert bms["bookshelf_sitter"]["sample_count"] >= 10
    assert bms["home_decor_wall_mount"]["mean_dl_per_day"] > 1.0
    assert bms["tabletop_grimdad"]["sample_count"] >= 4


def test_lane_b_roi_ordering_and_overnight_separation(scored_result: dict) -> None:
    lane_b = scored_result["lane_b_high_roi_prints"]
    overnight = scored_result["lane_b_overnight_hero_prints"]
    assert len(lane_b) >= 40
    assert len(overnight) >= 1
    rois = [x["roi_per_hour"] for x in lane_b]
    assert rois == sorted(rois, reverse=True)
    for item in lane_b:
        assert item["est_print_hours"] <= 12.0
        assert item["has_3mf"] or item["has_stl"]
        assert not item["printed"]
    for item in overnight:
        assert item["est_print_hours"] > 12.0


def test_deterministic_and_warm_fast(drive_root: Path, scored_result: dict) -> None:
    t0 = time.perf_counter()
    res2 = prs.score_and_triage_catalog(drive_root=drive_root, cache_dir=STAGING_DIR, force_refresh=False)
    warm_s = time.perf_counter() - t0
    assert warm_s < 5.0, f"Warm run took {warm_s:.2f}s (>= 5.0s budget)"
    assert [x["model_id"] for x in scored_result["lane_b_high_roi_prints"][:25]] == [
        x["model_id"] for x in res2["lane_b_high_roi_prints"][:25]
    ]
    assert [x["model_id"] for x in scored_result["lane_a_fast_wins"]] == [
        x["model_id"] for x in res2["lane_a_fast_wins"]
    ]


def test_exports_and_guardrails(tmp_path: Path, scored_result: dict) -> None:
    assert scored_result["guardrails"]["makerworld_exclusive"] == "OFF"
    assert scored_result["guardrails"]["drive_read_only"] is True
    jp, mp = prs.export_outputs(scored_result, tmp_path)
    assert jp.is_file() and mp.is_file()
    loaded = json.loads(jp.read_text(encoding="utf-8"))
    assert loaded["summary"]["total_catalog_models"] == scored_result["summary"]["total_catalog_models"]
    md_text = mp.read_text(encoding="utf-8")
    assert "Lane A" in md_text and "Lane B" in md_text and "Exclusive:** `OFF`" in md_text
    assert "VelvetCaliper" not in md_text or "VelvetCaliper Firewall" in md_text
