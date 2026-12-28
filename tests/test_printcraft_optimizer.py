"""
Tests for sprint_01_printcraft (PrintCraft dual-printer slicer-in-the-loop compiler).

Fast deterministic unit tests + real Bambu Studio CLI integration tests (synthetic bracket +
real MW_501 stump benchmark subset). Run:
    pytest "c:\\P\\CosplayDad3D\\labs\\active\\sprint_01_printcraft" -v
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

from cosplaydad.cad import gcode_telemetry as gt
from cosplaydad.cad import kit_packer as kp
from cosplaydad.cad import printcraft_optimizer as po


class _SyntheticMeshes:
    @staticmethod
    def tapered_long_prop(length_mm: float = 340.0):
        shaft = mf.Manifold.cylinder(length_mm, 26.0, 15.0, circular_segments=48)
        collar = mf.Manifold.cylinder(12.0, 34.0, 34.0, circular_segments=48).translate([0.0, 0.0, 0.32 * length_mm])
        collar2 = mf.Manifold.cylinder(8.0, 22.0, 22.0, circular_segments=48).translate([0.0, 0.0, 0.70 * length_mm])
        pommel = mf.Manifold.sphere(20.0, circular_segments=48).translate([0.0, 0.0, -6.0])
        return (shaft + collar + collar2 + pommel).rotate([0.0, 90.0, 0.0])

    @staticmethod
    def overhang_bracket():
        post = mf.Manifold.cube([22.0, 22.0, 90.0])
        arm = mf.Manifold.cube([95.0, 22.0, 8.0]).translate([0.0, 0.0, 82.0])
        gusset = mf.Manifold.extrude(mf.CrossSection([[(22.0, 52.0), (52.0, 82.0), (22.0, 82.0)]]), 22.0)
        gusset = gusset.rotate([90.0, 0.0, 0.0]).translate([0.0, 22.0, 0.0])
        lip = mf.Manifold.cube([6.0, 22.0, 14.0]).translate([89.0, 0.0, 90.0])
        return post + arm + gusset + lip


sm = _SyntheticMeshes()

import manifold3d as mf  # noqa: E402

STAGING = kp.SPRINT_STAGING
TEST_OUT = STAGING / "pytest_out"


def _bambu_available() -> bool:
    try:
        from cosplaydad.cad.bambu_slice_qa import find_bambu_studio_exe

        return find_bambu_studio_exe().exists()
    except Exception:
        return False


# ---------------------------------------------------------------------------
# gcode telemetry
# ---------------------------------------------------------------------------
FAKE_GCODE = """; HEADER_BLOCK_START
; total filament weight [g] : 1.50
; HEADER_BLOCK_END
M83 ; relative
G1 X0 Y0 E5 ; start purge (before first layer -> ignored)
; CHANGE_LAYER
; Z_HEIGHT: 0.2
; LAYER_HEIGHT: 0.2
; FEATURE: Brim
G1 X1 Y1 E10
; FEATURE: Outer wall
G1 X10 Y0 E1.0
G1 X10 Y10 E1.0
G1 X0 Y10 E1.0
; FEATURE: Support
G1 X5 Y5 E2.0
; CHANGE_LAYER
; Z_HEIGHT: 0.4
; LAYER_HEIGHT: 0.2
; FEATURE: Support interface
G1 X6 Y6 E3.0
; FEATURE: Sparse infill
G1 X7 Y7 E4.0
"""


def test_parse_gcode_features_support_and_first_layer(tmp_path):
    g = tmp_path / "plate_1.gcode"
    g.write_text(FAKE_GCODE, encoding="utf-8")
    r = gt.parse_gcode(g)
    assert r["layers"] == 2
    assert r["support_extrusion_mm"] == pytest.approx(5.0)
    area = math.pi * 0.875 ** 2
    assert r["support_g"] == pytest.approx(5.0 * area / 1000.0 * 1.24, abs=1e-3)
    # first layer: outer wall 3.0 + support 2.0 (brim excluded)
    assert r["first_layer_area_mm2"] == pytest.approx(5.0 * area / 0.2, rel=1e-2)
    assert r["header"]["total filament weight [g]"] == "1.50"
    assert r["first_layer_hull_mm2"] > 0.0


def test_tip_stability_centered_vs_offset():
    sq = np.array([[0, 0], [20, 0], [20, 20], [0, 20]], float)
    st = gt.tip_stability(sq, (10, 10), 10.0)
    assert st["cg_margin_mm"] == pytest.approx(10.0)
    assert st["tip_angle_deg"] == pytest.approx(45.0, abs=0.1)
    st2 = gt.tip_stability(sq, (25, 10), 10.0)
    assert st2["cg_margin_mm"] < 0.0


# ---------------------------------------------------------------------------
# orientation
# ---------------------------------------------------------------------------
def test_bracket_orientation_prefers_flat_support_free_face():
    b = sm.overhang_bracket()
    cands = po.orientation_candidates(b, [kp.PRINTERS["P2S"], kp.PRINTERS["A1M"]])
    best = cands[0]
    assert best.zero_support_ok
    assert best.h == pytest.approx(22.0, abs=0.5)
    assert best.support_proxy < 0.01
    # as-modeled (upright) orientation has a cantilevered arm -> worse heuristic
    tm = po.m_to_tm(b)
    asis = po.evaluate_rotation(tm, np.eye(3), "asis", [kp.PRINTERS["P2S"]])
    assert asis.support_proxy > best.support_proxy
    assert asis.heuristic > best.heuristic


def test_diagonal_45deg_bed_fit_on_a1_mini():
    bar = mf.Manifold.cube([190.0, 14.0, 10.0], True)
    a1m = kp.PRINTERS["A1M"]
    assert po.fits_any_orientation(bar, a1m)
    tm = po.m_to_tm(bar)
    c = po.evaluate_rotation(tm, np.eye(3), "flat", [a1m])
    assert c.fits["A1M"]
    assert 30.0 <= c.yaw["A1M"] <= 60.0  # diagonal placement
    long_bar = mf.Manifold.cube([260.0, 14.0, 10.0], True)
    assert not po.fits_any_orientation(long_bar, a1m)


def test_candidate_normals_are_unique_unit_vectors():
    tm = po.m_to_tm(sm.overhang_bracket())
    ns = po.candidate_normals(tm)
    assert len(ns) >= 6
    for i, (n, _) in enumerate(ns):
        assert np.linalg.norm(n) == pytest.approx(1.0, abs=1e-6)
        for m_, _ in ns[i + 1:]:
            assert float(np.dot(n, m_)) < 0.996


# ---------------------------------------------------------------------------
# splitting + keys + bore
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def prop_bored():
    p = sm.tapered_long_prop()
    opts = po.SplitOptions(spine_rod_d_mm=8.0)
    pb, bore = po.maybe_spine_bore(p, opts)
    return pb, bore, opts


def test_spine_bore_applied_with_wall_margin(prop_bored):
    _, bore, _ = prop_bored
    assert bore is not None and bore["applied"]
    assert bore["min_wall_mm"] >= 1.6
    assert bore["bore_diameter_mm"] == pytest.approx(8.44, abs=0.01)


@pytest.mark.parametrize("printer_key,expected", [("P2S", 2), ("A1M", 3)])
def test_tapered_prop_split_counts_keys_and_fit(prop_bored, printer_key, expected):
    pb, bore, opts = prop_bored
    pr = kp.PRINTERS[printer_key]
    r = po.split_to_fit(pb, pr, opts, bore=bore)
    assert len(r["pieces"]) == expected
    assert len(r["seams"]) == expected - 1
    for piece in r["pieces"]:
        assert po.fits_any_orientation(piece, pr)
        assert po.count_shells(piece) == 1  # bore opened by seams -> single shell
    assert len(r["keys"]) >= expected - 1
    for k in r["keys"]:
        assert k["bore_through_d_mm"] > 0.0  # hollow hex sleeve around the spine rod
        assert k["measured_clearance_mm"] == pytest.approx(0.30, abs=0.02)
    tot = sum(float(p.volume()) for p in r["pieces"])
    assert tot == pytest.approx(float(pb.volume()) - sum(0.0 for _ in r["keys"]), rel=0.08)


def test_key_clearance_goldilocks_measured():
    kg = po._key_geometry(12.0, 12.0)
    clr = po.measure_key_clearance(kg["key_world"], kg["mortise_cutter"], 12.0)
    assert clr == pytest.approx(0.30, abs=0.01)


def test_split_pieces_export_watertight(tmp_path, prop_bored):
    pb, bore, opts = prop_bored
    r = po.split_to_fit(pb, kp.PRINTERS["P2S"], opts, bore=bore)
    for i, piece in enumerate(r["pieces"] + r["key_parts"]):
        meta = po._export_final(po.ground_center(piece), tmp_path / f"p{i}.stl")
        assert meta["watertight"] and meta["islands"] == 1
        assert meta["open_edges"] == 0 and meta["nonmanifold_edges"] == 0


def test_clamshell_split_double_sided_relief_goes_flat_face_down():
    lens = mf.Manifold.sphere(30.0, circular_segments=64).scale([2.0, 1.0, 0.4])
    pr = kp.PRINTERS["P2S"]
    base = po._best_fit_proxy(lens, pr)
    assert base is not None and (base.support_proxy > 0.03 or not base.zero_support_ok)
    cl = po.clamshell_split(lens, pr, po.SplitOptions())
    assert cl is not None
    assert len(cl["pieces"]) == 2
    assert cl["keys"], "clamshell seam must carry Goldilocks keys"
    for k in cl["keys"]:
        assert k["measured_clearance_mm"] == pytest.approx(0.30, abs=0.02)
    for half in cl["pieces"]:
        c = po._best_fit_proxy(half, pr)
        assert c.zero_support_ok and c.z0_area > 1000.0
        assert po.count_shells(half) == 1


def test_solid_islands_reattaches_cavity():
    outer = mf.Manifold.cube([20, 20, 20], True)
    inner = mf.Manifold.cube([5, 5, 5], True)
    hollow = outer - inner
    assert len(hollow.decompose()) == 2
    isl = po.solid_islands(hollow)
    assert len(isl) == 1
    assert float(isl[0].volume()) == pytest.approx(8000 - 125, rel=1e-6)


# ---------------------------------------------------------------------------
# packing + scoring
# ---------------------------------------------------------------------------
def test_shelf_pack_no_overlap_within_bed():
    items = [{"name": f"i{k}", "stl": "x", "w": 60.0, "d": 40.0, "brim": 5.0 if k % 2 else 0.0, "overrides": {}} for k in range(9)]
    pr = kp.PRINTERS["A1M"]
    plates = kp.shelf_pack(items, pr)
    assert sum(len(p) for p in plates) == 9
    for pl in plates:
        rects = []
        for it in pl:
            hw, hd = 0.5 * it["_fw"], 0.5 * it["_fd"]
            x0, x1, y0, y1 = it["cx"] - hw, it["cx"] + hw, it["cy"] - hd, it["cy"] + hd
            assert x0 >= pr.edge_margin_mm - 1e-6 and x1 <= pr.bed[0] - pr.edge_margin_mm + 1e-6
            assert y0 >= pr.edge_margin_mm - 1e-6 and y1 <= pr.bed[1] - pr.edge_margin_mm + 1e-6
            for (a0, a1, b0, b1) in rects:
                assert min(a1, x1) - max(a0, x0) <= 1e-6 or min(b1, y1) - max(b0, y0) <= 1e-6
            rects.append((x0, x1, y0, y1))


def test_printcraft_kit_report_structure_and_helpers():
    assert "P2S" in kp.PRINTERS and "A1M" in kp.PRINTERS
    assert kp.PRINTERS["A1M"].bed == (180.0, 180.0, 180.0)
    assert kp.PRINTERS["P2S"].bed == (256.0, 256.0, 256.0)


# ---------------------------------------------------------------------------
# REAL Bambu Studio CLI integration
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not _bambu_available(), reason="Bambu Studio CLI not installed")
def test_a1m_profile_context_restores_and_targets_a1_mini(tmp_path):
    bm = kp.pack_3mf._load_bambu_builder()
    before = (bm.BED_W, bm.PLATE_PITCH, bm.load_bambu_p2s_settings_template)
    piece = po.ground_center(mf.Manifold.cube([30.0, 30.0, 10.0]))
    stl = tmp_path / "cube.stl"
    po.export_watertight_stl(piece, stl, keep_largest_island=True, ground_z=True)
    plates = kp.shelf_pack([{"name": "cube", "stl": str(stl), "w": 30.0, "d": 30.0, "brim": 0.0, "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES)}], kp.PRINTERS["A1M"])
    out = kp.pack_kit_3mf(plates, kp.PRINTERS["A1M"], tmp_path / "cube_A1M.3mf", "cube")
    assert (bm.BED_W, bm.PLATE_PITCH, bm.load_bambu_p2s_settings_template) == before
    info = kp.read_3mf_printer(out)
    assert info["print_settings_id"] == "0.20mm Standard @BBL A1M"
    assert info["printable_area"][2] == "180x180"
    assert "A1 mini" in str(info["printer_model"])
    assert kp.audit_kit(out)["passed"]


@pytest.mark.skipif(not _bambu_available(), reason="Bambu Studio CLI not installed")
def test_integration_bracket_dual_printer_kits_zero_warnings():
    rep = po.compile_kits(sm.overhang_bracket(), "PYT_Bracket", TEST_OUT / "bracket", top_k=2)
    for pk, kit in rep["kits"].items():
        assert kit["audit"]["passed"], kit["audit"]["failures"]
        assert kit["telemetry"]["return_code"] == 0
        assert not kit["telemetry"]["warnings"], kit["telemetry"]["warnings"]
        assert kit["printer_settings"]["print_settings_id"] == kp.PRINTERS[pk].process
        piece = [p for p in kit["parts"] if p["kind"] == "piece"][0]
        assert piece["watertight"] and piece["islands"] == 1
        assert piece["preset"].startswith("zero_support")
        assert float((piece.get("chosen") or {}).get("support_g", 0.0)) <= float(piece["baseline"]["support_g"])
        pl = kit["telemetry"]["plates"][0]
        assert pl["print_time_min"] > 0 and pl["filament_g"] > 0 and pl["first_layer_area_mm2"] > 0
        assert 0.0 < pl["bbox_utilization"] < 1.0
    assert (TEST_OUT / "bracket" / "PYT_Bracket_printcraft_report.json").is_file()


@pytest.mark.skipif(not (_bambu_available() and (STAGING / "bench_inputs" / "MW_501_S01_hollow_lightning_tree_stump.stl").is_file()),
                    reason="benchmark copy / Bambu CLI unavailable")
def test_integration_real_benchmark_stump_both_printers():
    stl = STAGING / "bench_inputs" / "MW_501_S01_hollow_lightning_tree_stump.stl"
    rep = po.compile_kits(stl, "PYT_Stump", TEST_OUT / "stump", top_k=1)
    for pk, kit in rep["kits"].items():
        assert kit["audit"]["passed"], kit["audit"]["failures"]
        assert not kit["telemetry"]["warnings"], kit["telemetry"]["warnings"]
        assert kit["plates"] == 1
        assert all(p["watertight"] and p["islands"] == 1 for p in kit["parts"])
