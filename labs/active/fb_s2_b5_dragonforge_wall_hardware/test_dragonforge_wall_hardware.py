#!/usr/bin/env python3
"""
Pytest Verification Suite for DragonForge Gothic Hidden-Cleat Wall Hardware (`fb_s2_b5_dragonforge_wall_hardware`)
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

import pytest

SPRINT_DIR = Path(__file__).resolve().parent
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b5_dragonforge_wall_hardware")
if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))

from cosplaydad.cad import plate_audit
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.publishing.reality_audit import BRAND_WASTE_TAGS, VERIFIED_MW_CATEGORIES

import build_dragonforge_wall_hardware as df


@pytest.fixture(scope="session")
def bench_report() -> dict:
    rep_p = STAGING_DIR / "benchmark_report.json"
    assert rep_p.is_file(), f"Missing benchmark_report.json at {rep_p}; run benchmark_b5.py first."
    return json.loads(rep_p.read_text(encoding="utf-8"))


def test_all_9_stls_exist_and_watertight_0001(bench_report: dict) -> None:
    stl_dir = STAGING_DIR / "stls"
    expected = [
        "DragonForge_KeyRack_4Hook_P2S_Plaque_mm.stl",
        "DragonForge_KeyRack_4Hook_P2S_WallCleat_mm.stl",
        "DragonForge_KeyRack_3Hook_A1M_Plaque_mm.stl",
        "DragonForge_KeyRack_3Hook_A1M_WallCleat_mm.stl",
        "DragonForge_KeyRack_TalonHook_mm.stl",
        "DragonForge_CoatHook_Escutcheon_mm.stl",
        "DragonForge_CoatHook_HeavyTalon_mm.stl",
        "DragonForge_CoatHook_DragonRing_mm.stl",
        "DragonForge_CoatHook_WallCleat_mm.stl",
    ]
    for fn in expected:
        p = stl_dir / fn
        assert p.is_file() and p.stat().st_size > 1000, f"Missing or tiny STL: {p}"
        w = audit_stl_watertight(p)
        assert w["is_closed_manifold"], f"{fn} not closed manifold: {w}"
        assert w["open_edges"] == 0, f"{fn} open_edges={w['open_edges']}"
        assert w["nonmanifold_edges"] == 0, f"{fn} nonmanifold_edges={w['nonmanifold_edges']}"
        assert w["degenerate_tris"] == 0, f"{fn} degenerate_tris={w['degenerate_tris']}"
    assert bench_report["floor_details"]["all_stls_watertight_0001"] is True


def test_suite_part1_p2s_and_a1m_dimensions(bench_report: dict) -> None:
    topo = bench_report["topology"]
    p2s_d = topo["keyrack_p2s_plaque"]["dims_mm"]
    a1m_d = topo["keyrack_a1m_plaque"]["dims_mm"]
    assert 233.0 <= p2s_d[0] <= 237.0 and 93.0 <= p2s_d[1] <= 97.0, f"P2S KeyRack dims off: {p2s_d}"
    assert 168.0 <= a1m_d[0] <= 172.0 and 93.0 <= a1m_d[1] <= 97.0, f"A1M KeyRack dims off: {a1m_d}"
    assert a1m_d[0] <= 176.0, "A1M KeyRack must fit 180 mm bed cleanly!"


def test_5kg_anisotropic_fdm_hook_strength(bench_report: dict) -> None:
    st = bench_report["stress"]
    coat_xy = st["coat_hook_xy"]
    coat_z = st["coat_hook_z_ref"]
    kr_xy = st["keyrack_hook_xy"]
    assert coat_xy["pass"] is True
    assert float(coat_xy["min_sf"]) >= 2.5, f"Coat hook 5kg SF too low: {coat_xy['min_sf']}"
    assert float(coat_xy["phi_deg_from_bed"]) <= 5.0, "Coat hook must print flat on side (XY fibers)!"
    assert coat_xy["governing_mode"] == "XY_FIBRE"
    assert float(coat_xy["min_sf"]) > float(coat_z["min_sf"]) * 2.0, "Side-printed XY must beat upright Z-layer by >2x!"
    assert float(kr_xy["min_sf"]) >= 2.5, f"Key rack hook 2kg SF too low: {kr_xy['min_sf']}"


def test_hidden_french_cleat_and_articulated_ring_kinematics(bench_report: dict) -> None:
    kin = bench_report["kinematics"]
    for key in ("kr_p2s_cleat_12mm", "kr_a1m_cleat_12mm", "coat_cleat_12mm"):
        assert kin[key]["collision_free"] is True, f"Cleat sweep collision in {key}"
        gap = float(kin[key]["locked_gap_mm"])
        assert 0.18 <= gap <= 0.35, f"Cleat {key} locked precision gap {gap} outside [0.18, 0.35] mm"
    for key in ("kr_hook_insert_8mm", "coat_hook_insert_8mm"):
        assert kin[key]["collision_free"] is True, f"Hook bayonet insertion collision in {key}"
    ring = kin["coat_ring_swing_95deg"]
    assert ring["collision_free"] is True, "Articulated Dragon Ring collides during 0..95 deg swing!"
    assert 0.25 <= float(ring["global_d_min_mm"]) <= 0.45, f"Ring clearance not Goldilocks: {ring['global_d_min_mm']}"


def test_dual_p2s_a1m_3mfs_presets_plate_audit_and_bambu_slicer(bench_report: dict) -> None:
    sl = bench_report["slicer"]
    assert sl["p2s_plate_audit_passed"] is True, f"P2S plate_audit failed: {sl['p2s_plate_audit_failures']}"
    assert sl["a1m_plate_audit_passed"] is True, f"A1M plate_audit failed: {sl['a1m_plate_audit_failures']}"
    assert sl["p2s_slice"]["ok"] is True, f"P2S Bambu slice failed: {sl['p2s_slice']}"
    assert sl["a1m_slice"]["ok"] is True, f"A1M Bambu slice failed: {sl['a1m_slice']}"
    assert sl["p2s_preset"]["ok"] is True, f"P2S preset check failed: {sl['p2s_preset']}"
    assert sl["a1m_preset"]["ok"] is True, f"A1M preset check failed: {sl['a1m_preset']}"

    # Live re-verify standard preset strings & zero supports directly from disk `.3mf`
    for fname, exp_preset, exp_bed in (
        ("DragonForge_Wall_Hardware_Suite_P2S_256mm.3mf", "0.20mm Standard @BBL P2S", "256x256"),
        ("DragonForge_Wall_Hardware_Suite_A1Mini_180mm.3mf", "0.20mm Standard @BBL A1M", "180x180"),
    ):
        p = STAGING_DIR / "3mf" / fname
        assert p.is_file(), f"Missing .3mf: {p}"
        with zipfile.ZipFile(p, "r") as zf:
            ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        assert ps["print_settings_id"] == exp_preset
        assert exp_bed in ps["printable_area"]
        assert str(ps["enable_support"]) == "0"
        pa = plate_audit.audit_3mf(p, render_3d=False, run_slicer_qa=False)
        assert pa["passed"] is True, f"Live plate_audit failed on {fname}: {pa['failures']}"


def test_surface_craft_v2_dragon_scale_fdm_survival(bench_report: dict) -> None:
    sc = bench_report["surface_craft_fdm"]
    for name in ("keyrack_p2s_plaque", "coathook_escutcheon"):
        m = sc[name]
        assert m["watertight"] is True
        assert m["surface_clean"] is True
        assert float(m["cliff_area_pct"]) <= 3.5
        assert float(m["morph_survival_04mm"]) >= 0.65, f"Low 0.4mm survival on {name}: {m['morph_survival_04mm']}"
        assert float(m["relief_span_mm"]) >= 1.2, f"Flat relief on {name}: {m['relief_span_mm']}"


def test_foundry_maker_mark_full_shield_no_cd3d(bench_report: dict) -> None:
    assert df.MAKER_MARK_KEYRACK_W_MM >= 20.0
    assert df.MAKER_MARK_COATHOOK_W_MM >= 20.0
    holes = bench_report["maker_mark_holes"]
    for name in ("keyrack_p2s_plaque", "keyrack_a1m_plaque", "coathook_escutcheon"):
        assert int(holes[name]) >= 17, f"Missing/corrupted COSPLAY / DAD 3D shield on {name}: {holes[name]} holes"


def test_seo_bom_exclusive_off_and_velvetcaliper_firewall(bench_report: dict) -> None:
    assert bench_report["seo_audit"]["ok"] is True, f"SEO/BOM audit failed: {bench_report['seo_audit']}"
    md_p = STAGING_DIR / "MODEL_LISTING.md"
    assert md_p.is_file()
    txt = md_p.read_text(encoding="utf-8")
    low = txt.lower()
    assert not re.search(r"\bcd3d\b", low), "Retired CD3D found in MODEL_LISTING.md!"
    for bad in ("velvetcaliper", "cults3d", "mw_100", "warhammer", "d&d"):
        assert bad not in low, f"Forbidden token {bad!r} found in MODEL_LISTING.md!"
    m_cat = re.search(r"\*\*Category:\*\*\s*`([^`]+)`", txt)
    assert m_cat and m_cat.group(1).strip().lower() in VERIFIED_MW_CATEGORIES
    m_tags = re.search(r"\*\*Tags.*?:\*\*\s*`([^`]+)`", txt)
    tags = [t.strip().lower() for t in m_tags.group(1).split(",") if t.strip()]
    assert len(tags) == 10
    assert not any(t in BRAND_WASTE_TAGS for t in tags)


def test_visual_proof_sheets_exist(bench_report: dict) -> None:
    studio = STAGING_DIR / "DragonForge_Studio_Proof_Sheet.png"
    assert studio.is_file() and studio.stat().st_size > 20_000
    for fn in (
        "DragonForge_Wall_Hardware_Suite_P2S_256mm_PlateAudit_3D.jpg",
        "DragonForge_Wall_Hardware_Suite_A1Mini_180mm_PlateAudit_3D.jpg",
    ):
        p = STAGING_DIR / fn
        assert p.is_file() and p.stat().st_size > 15_000, f"Missing 3D plate audit sheet: {p}"


def test_command_strip_flat_rear_zones_unobstructed() -> None:
    """Verify wide dead-flat Z=0 Command-Strip mounting pads exist on the rear of all plaques."""
    import trimesh

    for fn, min_z0_mm2 in (
        ("DragonForge_KeyRack_4Hook_P2S_Plaque_mm.stl", 12_000.0),
        ("DragonForge_KeyRack_3Hook_A1M_Plaque_mm.stl", 9_000.0),
        ("DragonForge_CoatHook_Escutcheon_mm.stl", 7_500.0),
    ):
        tm = trimesh.load(str(STAGING_DIR / "stls" / fn), force="mesh")
        v = tm.vertices
        fv = v[tm.faces]
        flat_bot = (fv[:, :, 2].max(axis=1) <= 0.20) & (tm.face_normals[:, 2] < -0.95)
        z0_area = float(tm.area_faces[flat_bot].sum())
        assert z0_area >= min_z0_mm2, f"{fn} rear flat Command-Strip/bed area {z0_area:.1f} < {min_z0_mm2}"

