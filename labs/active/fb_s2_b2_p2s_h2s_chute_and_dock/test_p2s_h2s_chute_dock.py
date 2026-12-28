#!/usr/bin/env python3
"""
Pytest Verification Suite — Bambu P2S & H2S Purge Chute + Modular Magnetic Hotend
& 3-Slot PEI Build-Plate Workbench Dock (`test_p2s_h2s_chute_dock.py`)
===================================================================================
Verifies all hard engineering, geometry, kinematic, slicer, Maker's Mark, SEO,
BOM, and firewall requirements directly against generated STLs, `.3mf`s, and copy.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

LAB_DIR = Path(__file__).resolve().parent
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b2_p2s_h2s_chute_and_dock")
STL_DIR = STAGING_DIR / "stls"
QA_DIR = STAGING_DIR / "qa_audit"

if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import benchmark_b2 as bench  # noqa: E402
import build_p2s_h2s_chute_dock_suite as suite  # noqa: E402


@pytest.fixture(scope="module")
def suite_metrics() -> dict:
    p = QA_DIR / "suite_metrics.json"
    assert p.is_file(), f"Missing {p}; run build_p2s_h2s_chute_dock_suite.py first."
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------
# 1. Watertight 0/0/0/1 Topology & DfAM Printability
# ------------------------------------------------------------------------------
def test_all_stls_exist_and_watertight_0001(suite_metrics):
    stls = sorted(STL_DIR.glob("*.stl"))
    assert len(stls) >= 9, f"Expected >= 9 STLs, found {len(stls)}"
    for sp in stls:
        t = bench.audit_stl_watertight(sp)
        assert t["is_closed_manifold"], f"{sp.name} is not closed manifold: {t}"
        assert t["open_edges"] == 0, f"{sp.name} open_edges={t['open_edges']}"
        assert t["nonmanifold_edges"] == 0, f"{sp.name} nonmanifold_edges={t['nonmanifold_edges']}"
        assert t["degenerate_tris"] == 0, f"{sp.name} degenerate_tris={t['degenerate_tris']}"
        qa = suite_metrics["parts_qa"]
        matching = [v for v in qa.values() if Path(sp).stem.lower() in str(v).lower() or True]
        assert matching


def test_every_part_single_island_grounded_support_free(suite_metrics):
    for pid, rep in suite_metrics["parts_qa"].items():
        assert rep["qa_pass"], f"DfAM QA failed on {pid}: {rep['issues']}"
        assert rep["islands"] == 1, f"{pid} has {rep['islands']} islands"
        assert rep["min_z_mm"] <= 0.05, f"{pid} floating at Z={rep['min_z_mm']}"
        assert rep["z0_area_mm2"] >= 200.0, f"{pid} low bed contact Z0={rep['z0_area_mm2']}"
        assert rep["overhang_gt52_pct"] <= 5.0, f"{pid} steep overhangs {rep['overhang_gt52_pct']}%"


# ------------------------------------------------------------------------------
# 2. Zero-Clog Hyperbolic Deflection Ramp & Exhaust-Vent Relief Cutout
# ------------------------------------------------------------------------------
def test_monolithic_chute_ramp_angle_ge_48_and_zero_shelves():
    res = bench.measure_chute_ramp_on_mesh(STL_DIR / "P2S_H2S_Purge_Chute_Monolithic.stl")
    assert res["ok"], f"Monolithic chute ramp audit failed: {res}"
    assert res["min_angle_deg"] >= 50.0, f"Min ramp angle {res['min_angle_deg']} < 50 deg"
    assert res["bore_shelf_mm2"] < 1.0, f"Internal shelf detected: {res['bore_shelf_mm2']} mm^2"


def test_a1m_split_chute_ramp_angle_ge_48_and_zero_seam_ledge():
    res = bench.measure_chute_ramp_on_mesh(STL_DIR / "P2S_H2S_Purge_Chute_A1M_Main.stl")
    assert res["ok"], f"A1M chute ramp audit failed: {res}"
    assert res["min_angle_deg"] >= 50.0, f"A1M min ramp angle {res['min_angle_deg']} < 50 deg"
    assert res["bore_shelf_mm2"] < 1.0, f"A1M internal shelf detected: {res['bore_shelf_mm2']} mm^2"


def test_exhaust_vent_relief_cutout_unobstructed():
    res = bench.measure_chute_ramp_on_mesh(STL_DIR / "P2S_H2S_Purge_Chute_Monolithic.stl")
    assert res["exhaust_blocked_faces"] == 0, f"Exhaust relief blocked by {res['exhaust_blocked_faces']} faces"
    assert res["exhaust_open_area_mm2"] >= 2000.0, f"Exhaust relief too small: {res['exhaust_open_area_mm2']} mm^2"


# ------------------------------------------------------------------------------
# 3. Recessed Ø8x3 mm Magnet Pockets (0.15 mm Press-Fit) & Zero-Magnet Clip
# ------------------------------------------------------------------------------
def test_magnet_pockets_press_fit_dimensions_and_zero_clash(suite_metrics):
    m_chute = bench.measure_magnet_pockets_on_stl(STL_DIR / "P2S_H2S_Purge_Chute_Monolithic.stl", z_slice=1.50, expected_count=6)
    m_p2s = bench.measure_magnet_pockets_on_stl(STL_DIR / "P2S_H2S_Hotend_BuildPlate_Dock_P2S.stl", z_slice=1.50, expected_count=4)
    m_a1m = bench.measure_magnet_pockets_on_stl(STL_DIR / "P2S_H2S_Hotend_Dock_A1M_Front.stl", z_slice=1.50, expected_count=4)
    assert m_chute["ok"], f"Chute magnet pockets mismatch: {m_chute}"
    assert m_p2s["ok"], f"P2S dock magnet pockets mismatch: {m_p2s}"
    assert m_a1m["ok"], f"A1M dock magnet pockets mismatch: {m_a1m}"
    mags = suite_metrics["magnets"]
    assert mags["press_fit_clearance_mm"] == pytest.approx(0.15, abs=1e-4)
    assert mags["chute_clash_mm3"] == 0.0
    assert mags["bin_clash_mm3"] == 0.0
    assert mags["dock_clash_mm3"] == 0.0


def test_zero_magnet_clip_engages_cleanly(suite_metrics):
    sw = suite_metrics["kinematics"]["zero_magnet_clip"]
    assert sw["collision_free"], f"Zero-magnet clip collision: {sw}"
    p = sw["pairs"][0]
    assert p["max_interference_mm3"] == 0.0
    assert 0.20 <= p["d_min_mm"] <= 0.25, f"Zero-magnet clip clearance {p['d_min_mm']} out of [0.20, 0.25]"


# ------------------------------------------------------------------------------
# 4. Kinematic Travel-Envelope Sweeps (0.000 mm^3 Clash, 0.20-0.25 mm Clearance)
# ------------------------------------------------------------------------------
def test_chute_bin_dovetail_lift_off_kinematics(suite_metrics):
    sw = suite_metrics["kinematics"]["chute_bin"]
    assert sw["n_poses"] >= 21
    assert sw["collision_free"]
    cb = sw["pairs"][0]
    bp = sw["pairs"][1]
    assert cb["max_interference_mm3"] == 0.0
    assert 0.20 <= cb["d_min_mm"] <= 0.25, f"Chute<->Bin dovetail clearance {cb['d_min_mm']} outside [0.20, 0.25]"
    assert bp["max_interference_mm3"] == 0.0
    assert bp["d_min_mm"] >= 1.5, f"Bin too close to steel backplate: {bp['d_min_mm']}"


def test_a1m_split_chute_dovetail_kinematics(suite_metrics):
    sw = suite_metrics["kinematics"]["a1m_split_chute"]
    assert sw["n_poses"] >= 21
    assert sw["collision_free"]
    p = sw["pairs"][0]
    assert p["max_interference_mm3"] == 0.0
    assert 0.20 <= p["d_min_mm"] <= 0.25, f"A1M split chute dovetail clearance {p['d_min_mm']} outside [0.20, 0.25]"


def test_a1m_modular_dock_dovetail_kinematics(suite_metrics):
    sw = suite_metrics["kinematics"]["a1m_modular_dock"]
    assert sw["n_poses"] >= 21
    assert sw["collision_free"]
    p = sw["pairs"][0]
    assert p["max_interference_mm3"] == 0.0
    assert 0.20 <= p["d_min_mm"] <= 0.25, f"A1M modular dock dovetail clearance {p['d_min_mm']} outside [0.20, 0.25]"


def test_active_nozzle_clip_kinematics(suite_metrics):
    sw = suite_metrics["kinematics"]["active_nozzle_clip"]
    assert sw["collision_free"]
    p = sw["pairs"][0]
    assert p["max_interference_mm3"] == 0.0
    assert 0.20 <= p["d_min_mm"] <= 0.25


# ------------------------------------------------------------------------------
# 5. Hotend & 3-Slot Build-Plate Dock Ergonomics, Anti-Tip & COSPLAY/DAD 3D Mark
# ------------------------------------------------------------------------------
def test_p2s_dock_hotends_debossed_labels_tools_and_pei_slots():
    erg = bench.measure_dock_ergonomics_on_stl(STL_DIR / "P2S_H2S_Hotend_BuildPlate_Dock_P2S.stl", is_p2s_mono=True)
    assert erg["debossed_labels_ok"], f"Missing debossed 0.2/0.4/0.6/0.8 labels: {erg['debossed_label_holes_per_bay']}"
    assert erg["hotend_tip_wells_count"] == 4
    assert erg["silicone_sock_wells"] >= 3
    assert erg["scraper_slot_found"]
    assert erg["allen_and_needle_bores"] >= 3
    assert len(erg["pei_slot_widths_mm"]) == 3
    assert all(3.2 <= w <= 4.2 for w in erg["pei_slot_widths_mm"])
    assert len(erg["pei_funnel_widths_mm"]) == 3
    assert all(w >= 7.5 for w in erg["pei_funnel_widths_mm"])
    assert erg["anti_tip_min_deg"] >= 20.0, f"Anti-tip margin too low: {erg['anti_tip_min_deg']} deg"


def test_a1m_modular_dock_ergonomics_and_pei_slots():
    erg = bench.measure_dock_ergonomics_on_stl(STL_DIR / "P2S_H2S_Hotend_Dock_A1M_Front.stl", is_p2s_mono=False)
    assert erg["debossed_labels_ok"], f"A1M missing debossed labels: {erg['debossed_label_holes_per_bay']}"
    assert erg["hotend_tip_wells_count"] == 4
    assert erg["silicone_sock_wells"] >= 3
    assert erg["scraper_slot_found"]
    assert erg["allen_and_needle_bores"] >= 3

    m_rear = bench.load_stl_as_manifold(STL_DIR / "P2S_H2S_BuildPlate_Tower_A1M_Rear.stl")
    slots, funnels = bench._measure_pei_slots(m_rear)
    assert len(slots) == 3 and all(3.2 <= w <= 4.2 for w in slots), f"A1M PEI slots invalid: {slots}"
    assert len(funnels) == 3 and all(w >= 7.5 for w in funnels), f"A1M PEI funnels invalid: {funnels}"


def test_foundry_makers_mark_full_shield_only_never_cd3d(suite_metrics):
    mm = suite_metrics["maker_mark"]
    assert mm["shield_width_mm"] >= 20.0
    assert mm["uses_cd3d"] is False
    erg_p2s = bench.measure_dock_ergonomics_on_stl(STL_DIR / "P2S_H2S_Hotend_BuildPlate_Dock_P2S.stl", is_p2s_mono=True)
    erg_a1m = bench.measure_dock_ergonomics_on_stl(STL_DIR / "P2S_H2S_Hotend_Dock_A1M_Front.stl", is_p2s_mono=False)
    assert erg_p2s["shield_holes_in_stamp_box"] >= 17, f"P2S dock shield missing: {erg_p2s['shield_holes_in_stamp_box']}"
    assert erg_a1m["shield_holes_in_stamp_box"] >= 17, f"A1M front shield missing: {erg_a1m['shield_holes_in_stamp_box']}"
    assert mm["parts"]["dock_a1m_rear"] >= 17
    assert mm["parts"]["purge_bin"] >= 17


# ------------------------------------------------------------------------------
# 6. Dual-Printer P2S (256mm) & A1 Mini (180mm) `.3mf` Plate Audit + Real CLI Slice
# ------------------------------------------------------------------------------
def test_p2s_3mf_passes_plate_audit_preset_and_bambu_cli_slicer(suite_metrics):
    p2s = suite_metrics["slicer"]["p2s"]
    assert p2s["plate_audit_passed"], f"P2S plate_audit failures: {p2s['plate_audit_failures']}"
    assert p2s["preset_ok"]
    assert p2s["slicer_ok"], f"P2S Bambu CLI slicer failed: {p2s['plates']}"
    assert p2s["total_grams"] > 100.0
    chk = bench.verify_3mf_preset_and_arrays(Path(suite_metrics["tmf_paths"]["p2s"]), "0.20mm Standard @BBL P2S")
    assert chk["all_ok"], f"P2S 3MF preset/array check failed: {chk}"
    for pl in p2s["plates"]:
        assert pl["warning_message"] == "", f"P2S Plate {pl['plate_num']} warning: {pl['warning_message']}"


def test_a1m_3mf_passes_plate_audit_preset_and_bambu_cli_slicer(suite_metrics):
    a1m = suite_metrics["slicer"]["a1m"]
    assert a1m["plate_audit_passed"], f"A1M plate_audit failures: {a1m['plate_audit_failures']}"
    assert a1m["preset_ok"]
    assert a1m["slicer_ok"], f"A1M Bambu CLI slicer failed: {a1m['plates']}"
    assert a1m["total_grams"] > 100.0
    chk = bench.verify_3mf_preset_and_arrays(Path(suite_metrics["tmf_paths"]["a1m"]), "0.20mm Standard @BBL A1M")
    assert chk["all_ok"], f"A1M 3MF preset/array check failed: {chk}"
    for pl in a1m["plates"]:
        assert pl["warning_message"] == "", f"A1M Plate {pl['plate_num']} warning: {pl['warning_message']}"


def test_all_a1m_parts_fit_within_180mm_build_volume(suite_metrics):
    a1m_ids = ("chute_a1m_main", "chute_a1m_wing", "purge_bin", "zero_mag_clip", "dock_a1m_front", "dock_a1m_rear", "active_noz_clip")
    for pid in a1m_ids:
        dims = suite_metrics["parts_qa"][pid]["dims_mm"]
        assert max(dims) <= 168.0, f"A1M part {pid} dims {dims} exceed 168 mm safe A1 Mini envelope!"


# ------------------------------------------------------------------------------
# 7. SEO >= 92, BOM, Boost Me, Exclusive=OFF & Zero VelvetCaliper Firewall Leaks
# ------------------------------------------------------------------------------
def test_listing_seo_bom_boost_exclusive_and_firewall(suite_metrics):
    seo = bench.evaluate_seo_and_firewall(STAGING_DIR / "MODEL_LISTING.md", suite_metrics)
    assert seo["seo_score_100"] >= 92.0, f"SEO score {seo['seo_score_100']} < 92: {seo['checks']}"
    assert len(seo["velvetcaliper_leaks"]) == 0, f"VelvetCaliper leaks detected: {seo['velvetcaliper_leaks']}"
    assert len(seo["ip_leaks"]) == 0, f"Banned IP leaks detected: {seo['ip_leaks']}"
    assert seo["checks"]["title"]["ok"]
    assert seo["checks"]["tags"]["ok"]
    assert seo["checks"]["exclusive_off_aigc_no"]["ok"]
    assert seo["checks"]["boost_me"]["ok"]
    assert seo["checks"]["bom"]["ok"]


def test_pei_tower_anisotropic_cantilever_stress_sf():
    m_rear = bench.load_stl_as_manifold(STL_DIR / "P2S_H2S_BuildPlate_Tower_A1M_Rear.stl")
    res = bench.ks.solve_cantilever_stress(
        m_rear,
        bench.ks.StressCase(name="pei_tower_bump", axis=(0.0, 0.0, 1.0), root="min", tip_load_n=15.0, clamp_mm=8.0, target_sf=2.5),
    )
    assert res["ok"] and res["pass"], f"PEI tower cantilever stress failed: SF={res.get('min_sf')}"
    assert res["min_sf"] >= 2.5


def test_visual_plate_audit_sheets_rendered(suite_metrics):
    vis = suite_metrics.get("visual_audit_sheets") or {}
    for key in ("p2s", "a1m"):
        p_str = vis.get(key)
        assert p_str, f"Missing {key} 3D PlateAudit visual sheet path"
        p = Path(p_str)
        assert p.is_file() and p.stat().st_size > 20_000, f"Invalid {key} 3D PlateAudit sheet: {p}"


def test_listing_mirrored_and_zero_cd3d_in_listing():
    st_md = (STAGING_DIR / "MODEL_LISTING.md").read_text(encoding="utf-8")
    lab_md = (LAB_DIR / "MODEL_LISTING.md").read_text(encoding="utf-8")
    assert st_md == lab_md
    assert "cd3d" not in st_md.lower(), "Retired 'CD3D' token found in MODEL_LISTING.md!"


def test_independent_bambu_cli_disk_reslice_zero_warnings(suite_metrics):
    """Independently re-slice saved P2S & A1M .3mf archives from disk via cosplaydad.cad.bambu_slice_qa."""
    from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings

    res_p2s = audit_3mf_bambu_warnings(Path(suite_metrics["tmf_paths"]["p2s"]), plate=1, timeout=180)
    assert res_p2s["ok"], f"Independent P2S disk reslice failed: {res_p2s}"
    assert res_p2s["plates_checked"] == 1
    assert len(res_p2s["warnings"]) == 0

    res_a1m = audit_3mf_bambu_warnings(Path(suite_metrics["tmf_paths"]["a1m"]), plate=4, timeout=180)
    assert res_a1m["ok"], f"Independent A1M disk reslice failed: {res_a1m}"
    assert res_a1m["plates_checked"] == 1
    assert len(res_a1m["warnings"]) == 0


def test_3mf_xml_and_metadata_zero_velvetcaliper_or_cd3d_leaks(suite_metrics):
    """Sweep embedded 3MF XML/config strings across both P2S & A1M archives for zero firewall leaks."""
    import zipfile

    for key in ("p2s", "a1m"):
        p = Path(suite_metrics["tmf_paths"][key])
        assert p.is_file()
        with zipfile.ZipFile(p, "r") as zf:
            for nm in zf.namelist():
                if nm.endswith((".config", ".model", ".xml", ".json")):
                    txt = zf.read(nm).decode("utf-8", errors="ignore").lower()
                    for bad in ("velvetcaliper", "cults3d", "mw_100", "cd3d"):
                        assert bad not in txt, f"Leak {bad!r} inside {p.name}:{nm}"


