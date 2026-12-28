#!/usr/bin/env python3
"""
ForgeBlitz Stage 1 Unified Regression & Integration Suite (`tests/test_forgeblitz_stage1.py`)
=============================================================================================
Verifies all 6 promoted Wave-A champions, the codified ForgeBlitz diminishing-returns
circuit breaker, the Command Center Zero-Idle Cockpit UI, the :5055/:5056 port-collision
fix, and all newly wired `cd3d` CLI subcommands — strictly hermetic & read-only on Drive.
"""

from __future__ import annotations

import importlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import List, Sequence, Tuple

import numpy as np
import pytest

from cosplaydad.config import find_workspace_root

WS_ROOT = find_workspace_root()


def _write_boxes_binary_stl(
    path: Path,
    boxes: Sequence[Tuple[Tuple[float, float, float], Tuple[float, float, float]]],
) -> Path:
    """Write a watertight binary STL containing one or more axis-aligned boxes."""
    tri_templates = [
        (0, 2, 1), (0, 3, 2),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (2, 3, 7), (2, 7, 6),
        (0, 4, 7), (0, 7, 3),
        (1, 2, 6), (1, 6, 5),
    ]
    header = b"ForgeBlitz synthetic binary STL".ljust(80, b"\x00")
    buf = bytearray(header)
    buf += struct.pack("<I", len(tri_templates) * len(boxes))
    for size_xyz, offset_xyz in boxes:
        ox, oy, oz = offset_xyz
        sx, sy, sz = size_xyz
        v = [
            (ox, oy, oz),
            (ox + sx, oy, oz),
            (ox + sx, oy + sy, oz),
            (ox, oy + sy, oz),
            (ox, oy, oz + sz),
            (ox + sx, oy, oz + sz),
            (ox + sx, oy + sy, oz + sz),
            (ox, oy + sy, oz + sz),
        ]
        for i0, i1, i2 in tri_templates:
            p0, p1, p2 = np.array(v[i0]), np.array(v[i1]), np.array(v[i2])
            n = np.cross(p1 - p0, p2 - p0)
            norm = float(np.linalg.norm(n))
            if norm > 0:
                n = n / norm
            buf += struct.pack("<3f", float(n[0]), float(n[1]), float(n[2]))
            for pt in (p0, p1, p2):
                buf += struct.pack("<3f", float(pt[0]), float(pt[1]), float(pt[2]))
            buf += struct.pack("<H", 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(buf))
    return path


def _write_box_binary_stl(
    path: Path,
    size_xyz: Tuple[float, float, float],
    offset_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> Path:
    """Write a watertight binary STL box (12 triangles) for fast hermetic tests."""
    return _write_boxes_binary_stl(path, [(size_xyz, offset_xyz)])


def _node_check_inline_scripts(html_text: str, label: str) -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node executable not available on PATH")
    scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html_text, flags=re.S | re.I)
    assert scripts, f"No inline <script> found in {label}"
    for idx, src in enumerate(scripts):
        if not src.strip():
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(src)
            tmp_js = Path(tf.name)
        try:
            proc = subprocess.run([node, "--check", str(tmp_js)], capture_output=True, text=True, timeout=15)
            assert proc.returncode == 0, f"JS syntax error in {label} script #{idx}:\n{proc.stderr}"
        finally:
            tmp_js.unlink(missing_ok=True)


# =============================================================================
# 1. Promoted Modules & Cold-Import Discipline
# =============================================================================

def test_all_stage1_promoted_modules_importable() -> None:
    modules = [
        "cosplaydad.labs.autolab.ferrari_verifiers",
        "cosplaydad.labs.autolab.ferrari_bridge",
        "cosplaydad.publishing.ferrari_packager",
        "cosplaydad.cad.suite_plate_bridge",
        "cosplaydad.cad.ready_plates_cli",
        "cosplaydad.ops.print_roi_scorer",
        "cosplaydad.ops.idle_printer_scheduler",
        "cosplaydad.ops.scheduler",
        "cosplaydad.ops.scheduler.schemas",
        "cosplaydad.ops.scheduler.filament_engine",
        "cosplaydad.ops.scheduler.state_ledger",
        "cosplaydad.ops.scheduler.catalog_scanner",
        "cosplaydad.ops.scheduler.idle_printer_scheduler",
        "cosplaydad.ops.scheduler.next_print_cli",
        "cosplaydad.ops.queue_adapter",
        "cosplaydad.ops.cockpit_queue_blueprint",
        "cosplaydad.ops.command_center",
        "cosplaydad.ops.forgeblitz_breaker",
        "labs.active.sprint_supervisor.circuit_breaker",
    ]
    for mod_name in modules:
        mod = importlib.import_module(mod_name)
        assert mod is not None


def test_autolab_lazy_cold_import_remains_fast() -> None:
    code = (
        "import time; t0 = time.perf_counter(); "
        "import cosplaydad.labs.autolab as al; "
        "import cosplaydad.labs.autolab.ferrari_verifiers as fv; "
        "import cosplaydad.labs.autolab.ferrari_bridge as fb; "
        "ms = (time.perf_counter() - t0) * 1000.0; "
        "import sys; "
        "heavy = [m for m in ('manifold3d', 'trimesh', 'cv2', 'scipy') if m in sys.modules]; "
        "print(f'{ms:.2f}|{heavy}')"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20, check=True)
    ms_str, heavy_str = proc.stdout.strip().splitlines()[-1].split("|", 1)
    assert float(ms_str) < 250.0, f"AutoLab cold import regressed: {ms_str} ms"
    assert heavy_str == "[]", f"Heavy CAD modules eagerly imported: {heavy_str}"


# =============================================================================
# 2. Champion 1 — AutoLab Ferrari Verifiers & Bridge
# =============================================================================

def test_autolab_ferrari_wiring_and_fail_closed_gate(tmp_path: Path) -> None:
    import cosplaydad.labs.autolab as al
    from cosplaydad.labs.autolab.ferrari_bridge import is_firewalled_velvetcaliper_path
    from cosplaydad.labs.autolab.ferrari_verifiers import SUPPORTED_DOMAINS, get_default_registry
    from cosplaydad.labs.autolab.pipelines import verify_pipeline_output
    from cosplaydad.labs.autolab.session import AutoLabSession, _round_qa_gate

    assert set(SUPPORTED_DOMAINS) == {"weapon", "terrain", "mechanism", "wearable", "mechatronics", "surface_craft"}
    assert hasattr(AutoLabSession, "evaluate_round_ferrari")
    assert hasattr(AutoLabSession, "build_and_verify_kit")
    assert al.DomainVerifierRegistry is not None

    # Backwards-compatible _round_qa_gate: unchanged when ferrari is absent; fail-closed when ferrari fails
    base_metrics = {"qa": {"is_closed_manifold": True, "islands": 1, "surface_clean": True}}
    assert _round_qa_gate(base_metrics)["qa_pass"] is True

    failed_ferrari = {
        **base_metrics,
        "ferrari": {"qa_pass": False, "strict_gate": True, "failures": ["floating_island_detected"]},
    }
    gated = _round_qa_gate(failed_ferrari)
    assert gated["qa_pass"] is False
    assert gated["ferrari_qa_pass"] is False
    assert "floating_island_detected" in gated["ferrari_failures"]

    # Real geometry verification via pipeline helper (no-slicer fast mode)
    good_stl = _write_box_binary_stl(tmp_path / "good_block.stl", (40.0, 40.0, 20.0), (0.0, 0.0, 0.0))
    rep_ok = verify_pipeline_output(good_stl, "weapon", run_slicer=False)
    assert rep_ok["domain"] == "weapon"
    assert rep_ok["qa_pass"] is True
    assert rep_ok["ferrari_score"] >= 70.0

    # Fail-closed trap: 2-island mesh with disconnected floating island at Z=25 mm must FAIL
    floating_stl = _write_boxes_binary_stl(
        tmp_path / "floating_trap.stl",
        [((40.0, 40.0, 10.0), (0.0, 0.0, 0.0)), ((12.0, 12.0, 12.0), (14.0, 14.0, 25.0))],
    )
    rep_bad = get_default_registry().verify("weapon", floating_stl, run_slicer=False)
    assert rep_bad.qa_pass is False

    # VelvetCaliper firewall guard
    assert is_firewalled_velvetcaliper_path("MW_104_Cosplay_Earrings") is True
    assert is_firewalled_velvetcaliper_path("VelvetCaliper_Pack") is True
    assert is_firewalled_velvetcaliper_path("MW_118_Suncatchers") is False
    assert is_firewalled_velvetcaliper_path("MW_501_Scatter") is False


# =============================================================================
# 3. Champion 2 — MakerWorld Ferrari Release Packager
# =============================================================================

def test_ferrari_packager_guardrails_and_cli_parser(tmp_path: Path) -> None:
    from cosplaydad.publishing import ferrari_packager as fp

    # Staging fence blocks Drive & repo directories
    with pytest.raises((PermissionError, ValueError)):
        fp.assert_staging_safe_and_not_drive(Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_01"))
    with pytest.raises((PermissionError, ValueError)):
        fp.assert_staging_safe_and_not_drive(WS_ROOT / "cosplaydad")
    assert fp.assert_staging_safe_and_not_drive(tmp_path / "staged_out") == (tmp_path / "staged_out").resolve()

    # VelvetCaliper firewall
    with pytest.raises(PermissionError):
        fp.assert_velvetcaliper_firewall("MW_109", "MW_109_Clair_Obscur_Accessories")
    with pytest.raises(PermissionError):
        fp.assert_velvetcaliper_firewall("MW_301", "Public_Armor", texts=["Buy from VelvetCaliper on Cults3D"])
    assert fp.assert_velvetcaliper_firewall("MW_118", "MW_118_Suncatchers")["firewall_passed"] is True
    assert fp.assert_velvetcaliper_firewall("MW_501", "MW_501_Wilds_And_Trench_10pc_Scatter_Pack")["firewall_passed"] is True

    # Boost Me Dec 28 standard (locked title "Boost Me", headline on Line 1, <= 500 chars)
    bm = fp.normalize_boost_me("Fuel the Forge!", "Drop a Boost to unlock Plate 2!")
    assert bm["boost_title"] == "Boost Me"
    assert bm["boost_message"].startswith("Fuel the Forge!")
    assert len(bm["boost_message"]) <= 500

    # Retired CD3D maker's mark sanitizer
    clean_txt = fp.sanitize_retired_makers_mark("Embossed with CD3D mark on base")
    assert "CD3D" not in clean_txt
    assert "COSPLAY / DAD 3D" in clean_txt

    # Truthful tag sync: exact 10 tags & strips dishonest "support free" if supports enabled
    tags = fp.sync_truthful_tags(
        ["terrain", "support free", "no supports", "grimdad", "miniature", "tabletop", "wargaming", "rpg", "scenery", "ruins", "extra1"],
        title="GrimDad Gothic Ruin 28mm Tabletop Terrain",
        has_supports=True,
        is_grimdad=True,
    )
    assert len(tags) == 10
    assert "grimdad" in [t.lower() for t in tags]
    assert not any("support free" in t.lower() or "no supports" in t.lower() for t in tags)

    ap = fp.build_ferrari_cli_parser()
    assert ap.prog == "cd3d pack-ferrari"


# =============================================================================
# 4. Champion 3 — Ready-Plate Suite Bridge
# =============================================================================

def test_ready_plate_suite_bridge_discovery_and_parser() -> None:
    from cosplaydad.cad import ready_plates_cli, suite_plate_bridge as spb

    reg = spb.get_default_registry()
    cov = reg.discover_with_coverage()
    assert cov["registered_recipe_count"] >= 16
    assert cov["scad_family_coverage_ratio"] == 1.0
    assert cov["scad_file_coverage_ratio"] == 1.0

    # Zero VelvetCaliper items discovered or registered
    assert spb.is_velvetcaliper_firewalled("MW_105_Accessories") is True
    assert spb.is_velvetcaliper_firewalled("VelvetCaliper") is True
    assert spb.is_velvetcaliper_firewalled("MW_118_Suncatchers") is False
    for r in cov["recipes"]:
        assert not spb.is_velvetcaliper_firewalled(r["suite_id"])

    # Parse real PMM module `.scad` file (`HypeChain_All_Styles_Customizer.scad`)
    hype_scad = WS_ROOT / "generators" / "hype_chains" / "HypeChain_All_Styles_Customizer.scad"
    if hype_scad.is_file():
        schema = spb.parse_scad_customizer(hype_scad)
        assert schema.exec_mode == "pmm_module"
        assert "mw_plate_1" in schema.pmm_modules
        assert len(schema.params) >= 5

    # CLI list --json works cleanly
    import io
    from contextlib import redirect_stdout

    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = ready_plates_cli.main(["list", "--json"])
    assert rc == 0
    parsed = json.loads(buf.getvalue())
    assert parsed["registered_recipe_count"] >= 16


# =============================================================================
# 5. Champion 4 — Print ROI Scorer
# =============================================================================

def test_print_roi_scorer_units_firewall_and_xml(tmp_path: Path) -> None:
    from cosplaydad.ops import print_roi_scorer as prs

    # VelvetCaliper firewall boundaries
    assert prs.is_velvet_caliper_model({"id": "MW_100_Genshin", "code": "MW_100", "title": "Genshin"}) is True
    assert prs.is_velvet_caliper_model({"id": "MW_117_Warframe", "code": "MW_117", "title": "Warframe"}) is True
    assert prs.is_velvet_caliper_model({"id": "VC_12_Pin", "code": "VC_12", "title": "VelvetCaliper Pin"}) is True
    assert prs.is_velvet_caliper_model({"id": "MW_99_Crest", "code": "MW_99", "title": "Crest"}) is False
    assert prs.is_velvet_caliper_model({"id": "MW_118_Suncatchers", "code": "MW_118", "title": "Suncatchers"}) is False

    # Meter-unit raw Tripo STL auto-scale detection (0.20 x 0.15 x 0.10 m -> 200 x 150 x 100 mm)
    meter_stl = _write_box_binary_stl(tmp_path / "tripo_meters_v1.stl", (0.20, 0.15, 0.10))
    ext_m, vol_m, area_m, tris_m = prs.fast_measure_stl(meter_stl)
    assert tris_m == 12
    assert abs(ext_m[0] - 200.0) < 0.5 and abs(ext_m[1] - 150.0) < 0.5 and abs(ext_m[2] - 100.0) < 0.5
    assert vol_m > 2900.0  # 20*15*10 = 3000 cm^3

    # Millimeter STL stays exact (40 x 30 x 20 mm)
    mm_stl = _write_box_binary_stl(tmp_path / "normal_mm.stl", (40.0, 30.0, 20.0))
    ext_mm, vol_mm, _, tris_mm = prs.fast_measure_stl(mm_stl)
    assert tris_mm == 12
    assert abs(ext_mm[0] - 40.0) < 0.5 and abs(ext_mm[1] - 30.0) < 0.5 and abs(ext_mm[2] - 20.0) < 0.5
    assert abs(vol_mm - 24.0) < 0.5

    # Bambu slice_info.config XML parsing
    xml = (
        "<config><plate>"
        '<metadata key="prediction" value="7200"/>'
        '<metadata key="weight" value="84.5"/>'
        '<metadata key="support_used" value="false"/>'
        '<filament id="1" type="PLA" color="#111111" used_g="84.5"/>'
        "</plate></config>"
    )
    parsed = prs.parse_slice_info_config(xml)
    assert parsed is not None
    assert parsed["total_hours"] == 2.0
    assert parsed["total_grams"] == 84.5
    assert parsed["support_used"] is False


# =============================================================================
# 6. Champion 5 — Idle Printer Scheduler + Direct print_roi_scorer Bridge
# =============================================================================

def test_idle_printer_scheduler_roi_bridge_and_constraints(tmp_path: Path) -> None:
    from cosplaydad.ops.idle_printer_scheduler import (
        IdlePrinterScheduler,
        PrintCandidate,
        QueueSnapshot,
        SchedulerStateStore,
        check_printer_constraints,
        default_printer_fleet,
    )

    # Verify QueueSnapshot.from_roi_json natively parses print_roi_scorer 3-lane output!
    s04_payload = {
        "drive_root": str(tmp_path),
        "lane_a_fast_wins": [
            {
                "model_id": "MW_503_Gothic_Scatter",
                "code": "MW_503",
                "title": "Gothic Sanctuary Scatter",
                "stage": "ready_to_upload",
                "printed": True,
                "demand_score": 45.0,
                "est_minutes_to_live": 12,
                "real_photo_count": 6,
                "why_it_won": "Already printed, 12 min to LIVE",
            }
        ],
        "lane_b_high_roi_prints": [
            {
                "model_id": "MW_213_Astrolabe",
                "code": "MW_213",
                "title": "Astrolabe Spinner",
                "stage": "needs_emberstage",
                "printed": False,
                "demand_score": 52.0,
                "roi_per_hour": 31.5,
                "est_print_hours": 1.8,
                "est_filament_g": 45.0,
                "fits_a1_mini": True,
                "bbox_mm": [110.0, 110.0, 22.0],
                "filament_colors_or_materials": ["PLA Basic Grey"],
                "primary_print_file": str(tmp_path / "MW_213.3mf"),
                "why_it_won": "Fast high-demand PIP spinner",
            },
            {
                "model_id": "MW_304_Oversize_Monolith",
                "code": "MW_304",
                "title": "Oversize 240mm Mask",
                "stage": "needs_emberstage",
                "printed": False,
                "demand_score": 40.0,
                "roi_per_hour": 14.0,
                "est_print_hours": 11.0,
                "est_filament_g": 240.0,
                "fits_a1_mini": False,
                "bbox_mm": [240.0, 210.0, 195.0],
                "filament_colors_or_materials": ["PLA Matte Black"],
                "primary_print_file": str(tmp_path / "MW_304.3mf"),
            },
            {
                "model_id": "MW_105_VelvetCaliper_Earrings",
                "code": "MW_105",
                "title": "VelvetCaliper Secret",
                "stage": "needs_emberstage",
                "printed": False,
                "demand_score": 99.0,
                "roi_per_hour": 99.0,
                "est_print_hours": 1.0,
                "est_filament_g": 15.0,
                "bbox_mm": [40.0, 40.0, 10.0],
                "filament_colors_or_materials": ["PLA Silk Gold"],
                "primary_print_file": str(tmp_path / "MW_105.3mf"),
            },
        ],
        "lane_b_overnight_hero_prints": [],
    }
    snap = QueueSnapshot.from_roi_json(s04_payload)
    assert len(snap.fast_wins) == 1
    assert snap.fast_wins[0].model_id == "MW_503_Gothic_Scatter"
    assert snap.fast_wins[0].real_photos == 6
    assert len(snap.candidates) == 3

    store = SchedulerStateStore(state_dir=tmp_path / "sched_state")
    sched = IdlePrinterScheduler(snap, state_store=store)

    # A1 Mini must reject the 240mm monolith, and VelvetCaliper MW_105 must be filtered out!
    fleet = default_printer_fleet()
    big_cand = [c for c in snap.candidates if c.model_id == "MW_304_Oversize_Monolith"][0]
    ok_a1m, viols, _ = check_printer_constraints(big_cand, fleet["a1m"])
    assert ok_a1m is False and viols

    rec_quick = sched.recommend_next(window="quick", printer_id="a1m", top_n=5)
    rec_ids = [r["model_id"] for r in rec_quick["recommendations"]]
    assert "MW_213_Astrolabe" in rec_ids
    assert "MW_304_Oversize_Monolith" not in rec_ids
    assert "MW_105_VelvetCaliper_Earrings" not in rec_ids

    # State lifecycle + empirical calibration + fit-note parsing
    store.mark_started("MW_213_Astrolabe", "p2s", est_hours=2.4, est_grams=45.0)
    rec, cal = store.mark_done(
        "MW_213_Astrolabe",
        actual_hours=2.64,
        actual_grams=49.5,
        fit_note="Silk PLA peg +0.05mm tight",
    )
    assert cal.sample_count == 1
    assert abs(cal.global_time_ratio - 1.10) < 0.02
    assert any("Silk" in k for k in cal.clearance_offsets_mm)


# =============================================================================
# 7. Champion 6 — Command Center Zero-Idle Cockpit UI & :5055/:5056 Port Fix
# =============================================================================

def test_command_center_cockpit_routes_and_js_syntax(tmp_path: Path) -> None:
    from cosplaydad.ops import cockpit_queue_blueprint as cqb
    from cosplaydad.ops import command_center as cc
    from cosplaydad.ops.idle_printer_scheduler import PrintCandidate, QueueSnapshot
    from cosplaydad.ops.queue_adapter import QueueEngineAdapter

    # Verify blueprint is mounted onto canonical command_center.app
    rules = {r.rule for r in cc.app.url_map.iter_rules()}
    for expected_route in (
        "/print-queue",
        "/api/print-queue/health",
        "/api/print-queue/studio-health",
        "/api/print-queue/recommend",
        "/api/print-queue/action",
    ):
        assert expected_route in rules, f"Missing Cockpit route on command_center.app: {expected_route}"
    assert "tab-queue" in cc.INDEX_HTML
    assert "printQueueFrame" in cc.INDEX_HTML

    # Hermetic Flask test client covering UI, recommend, actions, firewall, and path security
    tmf_file = tmp_path / "MW_213_Astrolabe.3mf"
    tmf_file.write_bytes(b"PK\x05\x06" + b"\x00" * 18)
    snap = QueueSnapshot(
        source="unit_test",
        drive_root=str(tmp_path),
        candidates=[
            PrintCandidate(
                model_id="MW_213_Astrolabe",
                code="MW_213",
                title="Astrolabe <img src=x onerror=alert(1)>",
                stage="needs_emberstage",
                roi_score=82.5,
                tmf_path=str(tmf_file),
                est_hours=3.5,
                est_grams=72.0,
                filaments=["PLA Basic Grey"],
                max_obj_dims_mm=(110.0, 110.0, 24.0),
            ),
            PrintCandidate(
                model_id="MW_104_VelvetCaliper_Leak",
                code="MW_104",
                title="Secret Nora Pack",
                stage="needs_emberstage",
                roi_score=99.0,
                tmf_path=str(tmf_file),
                est_hours=2.0,
                est_grams=30.0,
                filaments=["PLA Matte Black"],
                is_velvetcaliper=True,
            ),
        ],
        fast_wins=[],
    )
    adapter = QueueEngineAdapter(
        drive_root=tmp_path,
        workspace_root=tmp_path,
        state_dir=tmp_path / "state",
        cache_dir=tmp_path / "cache",
        snapshot=snap,
    )
    app = cqb.create_standalone_app(adapter)
    client = app.test_client()

    r_ui = client.get("/print-queue")
    assert r_ui.status_code == 200
    assert b"Zero-Idle Printer Cockpit" in r_ui.data

    r_h = client.get("/api/print-queue/health")
    assert r_h.status_code == 200
    assert r_h.get_json()["ok"] is True

    r_rec = client.get("/api/print-queue/recommend?window=daytime&printer=p2s")
    assert r_rec.status_code == 200
    rec_data = r_rec.get_json()
    assert rec_data["guardrails"]["makerworld_exclusive"] == "OFF"
    rec_ids = [item["model_id"] for item in rec_data["recommendations"]]
    assert "MW_213_Astrolabe" in rec_ids
    assert "MW_104_VelvetCaliper_Leak" not in rec_ids

    # Actions + path-traversal security
    r_act = client.post(
        "/api/print-queue/action",
        json={"action": "open-in-bambu", "tmf_path": str(tmf_file), "dry_run": True},
    )
    assert r_act.status_code == 200 and r_act.get_json()["ok"] is True

    r_bad = client.post(
        "/api/print-queue/action",
        json={"action": "open-in-bambu", "tmf_path": r"C:\Windows\System32\calc.exe", "dry_run": True},
    )
    assert r_bad.status_code in (400, 403)

    r_trav = client.get("/api/print-queue/thumb/../../etc/passwd")
    assert r_trav.status_code in (400, 403, 404)

    # Zero JS syntax errors in Cockpit UI, patched Command Center HTML, and forge.js
    _node_check_inline_scripts(cqb.COCKPIT_HTML, "cockpit_queue_blueprint.COCKPIT_HTML")
    _node_check_inline_scripts(cc.INDEX_HTML, "command_center.INDEX_HTML")


def test_port_collision_fix_5055_vs_5056() -> None:
    forge_server_txt = (WS_ROOT / "forge_studio" / "server.py").read_text(encoding="utf-8")
    assert 'os.environ.get("FORGE_PORT", "5056")' in forge_server_txt
    assert '"http://127.0.0.1:5055"' in forge_server_txt
    assert '"http://127.0.0.1:5056"' in forge_server_txt
    assert '"port": FORGE_PORT' in forge_server_txt
    assert "port=FORGE_PORT" in forge_server_txt

    bat_txt = (WS_ROOT / "Launch_Armor_Forge.bat").read_text(encoding="utf-8")
    assert "set FORGE_PORT=5056" in bat_txt
    assert ":5055" not in bat_txt
    assert "--port %FORGE_PORT%" in bat_txt

    forge_html = (WS_ROOT / "pwa_public" / "forge.html").read_text(encoding="utf-8")
    assert "http://127.0.0.1:5056" in forge_html
    assert 'value="http://127.0.0.1:5055"' not in forge_html

    forge_js = (WS_ROOT / "pwa_public" / "forge.js").read_text(encoding="utf-8")
    assert 'return "http://127.0.0.1:5056";' in forge_js
    node = shutil.which("node")
    if node:
        proc = subprocess.run([node, "--check", str(WS_ROOT / "pwa_public" / "forge.js")], capture_output=True, text=True, timeout=15)
        assert proc.returncode == 0, proc.stderr


# =============================================================================
# 8. ForgeBlitz Protocol & Circuit Breaker Promotion
# =============================================================================

def test_forgeblitz_breaker_and_compat_shim(tmp_path: Path) -> None:
    from cosplaydad.ops import forgeblitz_breaker as fb
    from labs.active.sprint_supervisor import circuit_breaker as shim

    assert shim.evaluate is fb.evaluate
    assert shim.record_round is fb.record_round

    # Verify convergence path
    s1 = tmp_path / "conv"
    fb.init_sprint(s1, "test_conv", {"target_score": 90.0, "converged_min_gain": 2.0})
    r0 = fb.record_round(s1, "R0", 91.0, True)
    assert r0["entry"]["decision"] == "KEEP"
    assert r0["evaluation"]["verdict"] == "CONTINUE"
    r1 = fb.record_round(s1, "R1", 92.2, True)
    assert r1["evaluation"]["verdict"] == "STOP_CONVERGED"
    assert r1["evaluation"]["should_stop"] is True
    done_p = fb.write_done(s1, "test_conv", status="STOP_CONVERGED", summary="ok", tests_passed=5, tests_failed=0)
    assert done_p.is_file()
    assert json.loads(done_p.read_text(encoding="utf-8"))["best_score"] == 92.2

    # Verify plateau -> PIVOT_REQUIRED -> STOP_DIMINISHING_RETURNS
    s2 = tmp_path / "plateau"
    fb.init_sprint(s2, "test_plateau", {"target_score": 95.0, "min_gain": 1.5, "max_pivots": 1})
    fb.record_round(s2, "R0", 75.0, True)
    fb.record_round(s2, "R1", 75.5, True)
    r2 = fb.record_round(s2, "R2", 76.0, True)
    assert r2["evaluation"]["verdict"] == "PIVOT_REQUIRED"
    r3 = fb.record_round(s2, "R3", 76.2, True, is_pivot=True)
    assert r3["evaluation"]["verdict"] == "STOP_DIMINISHING_RETURNS"

    # AGENTS.md codifies ForgeBlitz + :5056 port
    agents_md = (WS_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "ForgeBlitz Autonomous R&D Protocol" in agents_md
    assert "forgeblitz_breaker" in agents_md
    assert "FORGE_PORT=5056" in agents_md


# =============================================================================
# 9. Unified `cd3d` CLI Smoke Tests
# =============================================================================

@pytest.mark.parametrize(
    "argv,expected_token",
    [
        (["next-print", "--help"], "Zero-Idle Printer Scheduler"),
        (["queue", "--help"], "calibration"),
        (["pack-ferrari", "--help"], "Ferrari Release Packager"),
        (["ready-plates", "--help"], "ready-plates"),
        (["autolab", "--help"], "verify-ferrari"),
        (["autolab", "verify-ferrari", "--help"], "--domain"),
    ],
)
def test_cd3d_cli_stage1_smoke(argv: List[str], expected_token: str) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "cosplaydad.cli", *argv],
        capture_output=True,
        text=True,
        timeout=25,
    )
    assert proc.returncode == 0, f"CLI failed for {argv}: {proc.stderr}"
    combined = (proc.stdout or "") + (proc.stderr or "")
    assert expected_token.lower() in combined.lower(), f"Expected {expected_token!r} in:\n{combined}"
