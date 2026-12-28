#!/usr/bin/env python3
"""
Unit & Integration Tests for AutoLab Wave-1 Ferrari Wiring (`test_autolab_ferrari_wiring.py`)
=============================================================================================
Tests all 6 AutoLab domains, all 5 real Wave-1 CAD adapters (NO mocks for core math!),
all fail-closed trap rejections, `AutoLabSession` zero-regression compatibility,
fail-closed blind judge gating, dual-bed `.3mf` kit verification, and cold-import speed.
"""

from __future__ import annotations

import inspect
import subprocess
import sys
from pathlib import Path

import pytest

SPRINT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_DIR.parents[2]
STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "fb_s1_01_autolab_ferrari_wiring"
CACHE_DIR = STAGING_DIR / "slicer_cache"

if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))

from autolab_ferrari_bridge import (
    SessionFerrariConfig,
    build_and_verify_kit,
    evaluate_round_ferrari,
    ferrari_round_qa_gate,
    is_firewalled_velvetcaliper_path,
    make_ferrari_session,
    resolve_ferrari_domain,
    verify_ferrari_cli,
)
from benchmark_ferrari_bridge import (
    DRIVE_BENCHMARKS,
    build_blocked_conduit_bundle,
    build_colliding_mechanism_model,
    build_floating_island_trap_stl,
    build_thin_z_neck_trap_stl,
    build_valid_mechatronics_bundle,
    build_valid_surface_and_inlay_fixtures,
    build_wearable_clash_trap_stl,
)
from ferrari_domain_verifiers import (
    SUPPORTED_DOMAINS,
    DomainVerifierRegistry,
    get_default_registry,
    verify_mechatronics_conduit,
    verify_mechanism_kinematics,
    verify_printcraft_slicer,
    verify_surface_and_inlay,
    verify_wearable_ergo,
)


def _has_drive() -> bool:
    return all(spec["path"].is_file() for spec in DRIVE_BENCHMARKS.values())


# ------------------------------------------------------------------------------
# 1. Cold Import Speed & Existing AutoLab Zero-Regression Back-Compat
# ------------------------------------------------------------------------------
def test_cold_import_is_lazy_and_fast():
    code = (
        "import sys, time; "
        f"sys.path.insert(0, r'{SPRINT_DIR}'); "
        "t0 = time.perf_counter(); "
        "import ferrari_domain_verifiers, autolab_ferrari_bridge; "
        "dt = (time.perf_counter() - t0) * 1000.0; "
        "loaded_heavy = [m for m in ('numpy','trimesh','manifold3d','cv2','scipy') if m in sys.modules]; "
        "print(f'{dt:.2f}|{loaded_heavy}')"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True, timeout=30)
    dt_str, heavy_str = proc.stdout.strip().splitlines()[-1].split("|", 1)
    assert float(dt_str) < 250.0, f"Cold import too slow: {dt_str} ms"
    assert heavy_str == "[]", f"Heavy CAD deps leaked into top-level import: {heavy_str}"


def test_existing_autolab_session_signature_and_imports_unchanged():
    import cosplaydad.labs.autolab as al
    from cosplaydad.labs.autolab.session import AutoLabSession

    assert hasattr(al, "AutoLabSession")
    params = list(inspect.signature(AutoLabSession.evaluate_round).parameters.keys())
    for required in ("round_id", "stl_path", "bed_stl_path", "skip_render", "allow_mirror_x"):
        assert required in params
    assert set(SUPPORTED_DOMAINS) == {"weapon", "terrain", "mechanism", "wearable", "mechatronics", "surface_craft"}
    assert resolve_ferrari_domain("dagger") == "weapon"
    assert resolve_ferrari_domain("mask") == "wearable"
    assert resolve_ferrari_domain("cyberbrick") == "mechatronics"


def test_registry_fails_closed_on_unknown_domain():
    reg = DomainVerifierRegistry()
    res = reg.verify("nonexistent_domain", Path("does_not_exist.stl"), run_slicer=False)
    assert res.qa_pass is False
    assert res.ferrari_score == 0.0
    assert any("UNSUPPORTED_DOMAIN" in f for f in res.failures)


# ------------------------------------------------------------------------------
# 2. Fail-Closed Trap Detection (Real Wave-1 Physics — NO Mocks!)
# ------------------------------------------------------------------------------
def test_trap_floating_island_rejected_with_real_bambu_slicer(tmp_path):
    stl = build_floating_island_trap_stl(tmp_path / "trap_floating.stl")
    res = verify_printcraft_slicer(stl, run_slicer=True, slicer_timeout_s=90, cache_dir=CACHE_DIR)
    assert res.qa_pass is False
    assert any("FLOATING_ISLAND" in f or "FLOATING_REGIONS" in f for f in res.failures)
    assert len(res.metrics["floating_islands"]) == 1
    assert res.metrics["slicer_zero_support"]["ok"] is False


def test_trap_thin_z_neck_rejected_by_anisotropic_stress(tmp_path):
    stl = build_thin_z_neck_trap_stl(tmp_path / "trap_thin_neck.stl")
    res = verify_mechanism_kinematics(stl, target_sf=2.5)
    assert res.qa_pass is False
    assert res.metrics["min_sf"] < 1.5
    assert any("WEAK_STRUCTURAL_NECK" in f for f in res.failures)
    assert res.metrics["stress_analyses"][0]["governing_mode"] == "Z_LAYER_INTERLAYER"
    assert len(res.bottleneck_hints) >= 1


def test_trap_colliding_mechanism_rejected_by_kinematic_sweep():
    model = build_colliding_mechanism_model()
    res = verify_mechanism_kinematics(model, n_poses=21)
    assert res.qa_pass is False
    assert res.metrics["kinematic_sweep"]["collision_free"] is False
    assert res.metrics["kinematic_sweep"]["total_interference_mm3"] > 1.0
    assert any("COLLISION" in f for f in res.failures)


def test_trap_blocked_wire_conduit_rejected_by_virtual_ball():
    valid = build_valid_mechatronics_bundle()
    blocked = build_blocked_conduit_bundle(valid)
    res_ok = verify_mechatronics_conduit(valid)
    assert res_ok.qa_pass is True
    assert res_ok.metrics["virtual_ball_audits"][0]["collision_vol_mm3"] == 0.0

    res_bad = verify_mechatronics_conduit(blocked)
    assert res_bad.qa_pass is False
    assert res_bad.metrics["virtual_ball_audits"][0]["collision_vol_mm3"] > 10.0
    assert any("CONDUIT_VIRTUAL_BALL_FAIL" in f for f in res_bad.failures)


def test_trap_wearable_solid_block_rejected_by_ergonomics(tmp_path):
    stl = build_wearable_clash_trap_stl(tmp_path / "trap_wearable.stl")
    res = verify_wearable_ergo(stl, size="M")
    assert res.qa_pass is False
    assert any("SIGHTLINE_FOV" in f or "UNHOLLOWED" in f or "MANNEQUIN_CLASH" in f for f in res.failures)


def test_surface_craft_and_paint_groove_inlay_pass_and_trap(tmp_path):
    fix = build_valid_surface_and_inlay_fixtures(tmp_path)

    # Valid forged battle steel tile passes 0.4 mm FDM nozzle survival
    r_tile = verify_surface_and_inlay(fix["tile_steel"], base_mesh=fix["tile_base"], require_relief=True)
    assert r_tile.qa_pass is True
    assert r_tile.metrics["fdm_survival"]["morph_survival_04mm"] >= 0.45
    assert r_tile.metrics["fdm_survival"]["surface_clean"] is True

    # Valid Mode A grooves + Mode B No-AMS snap-inlay passes
    r_brooch = verify_surface_and_inlay(
        fix["brooch_grooved"],
        base_mesh=fix["brooch_base"],
        paint_groove_regions=fix["brooch_regions"],
        inlay_kit=fix["inlay_kit"],
        require_relief=False,
    )
    assert r_brooch.qa_pass is True
    assert r_brooch.metrics["paint_grooves"]["width_in_spec"] is True
    assert r_brooch.metrics["snap_inlay"]["zero_collision"] is True
    assert r_brooch.metrics["snap_inlay"]["all_clearance_ok"] is True

    # Trap: shifted colliding snap-inlay fails closed!
    r_bad = verify_surface_and_inlay(
        fix["brooch_grooved"],
        inlay_kit=fix["bad_inlay_kit"],
        require_relief=False,
    )
    assert r_bad.qa_pass is False
    assert any("INLAY_COLLISION" in f or "INLAY_CLEARANCE_OOS" in f for f in r_bad.failures)


# ------------------------------------------------------------------------------
# 3. Real Wave-1 Mechanism Primitive (`mech_lego.pip_barrel_hinge`)
# ------------------------------------------------------------------------------
def test_mech_lego_pip_barrel_hinge_passes_mechanism_domain():
    from cosplaydad.cad.parts import mech_lego

    hinge = mech_lego.pip_barrel_hinge()
    res = get_default_registry().verify(
        "mechanism",
        hinge,
        run_slicer=True,
        slicer_timeout_s=120,
        cache_dir=CACHE_DIR,
        extra={"n_poses": 21, "label": "test_pip_hinge"},
    )
    assert res.qa_pass is True, f"Hinge failed: {res.failures}"
    assert res.ferrari_score >= 85.0
    km = res.verifiers["mechanism_kinematics"]["metrics"]
    assert km["kinematic_sweep"]["collision_free"] is True
    assert km["kinematic_sweep"]["pairs"][0]["band"] == "GOLDILOCKS"


# ------------------------------------------------------------------------------
# 4. Real Read-Only Google Drive Benchmarks (All 4 STLs!)
# ------------------------------------------------------------------------------
@pytest.mark.skipif(not _has_drive(), reason="Google Drive !cosplaydad3d benchmarks not mounted")
def test_drive_benchmark_stump_terrain_and_dual_bed_kit(tmp_path):
    spec = DRIVE_BENCHMARKS["stump"]
    res = get_default_registry().verify(
        spec["domain"], spec["path"], run_slicer=True, cache_dir=CACHE_DIR, extra=spec["extra"]
    )
    assert res.qa_pass is True, f"Stump failed: {res.failures}"
    ps = res.verifiers["printcraft_slicer"]["metrics"]
    assert ps["dual_bed_fit"] == {"P2S": True, "A1M": True}
    assert ps["slicer_zero_support"]["ok"] is True
    assert ps["slicer_zero_support"]["filament_g"] > 0.5
    assert ps["slicer_a1m"]["ok"] is True

    # Also test full `build_and_verify_kit` dual-bed P2S + A1M `.3mf` kit compilation!
    kit = build_and_verify_kit(
        spec["path"],
        tmp_path / "stump_kits",
        name="StumpTest",
        domain="terrain",
        printers=("P2S", "A1M"),
        compile_dual_bed=True,
        top_k=1,
        run_slicer=True,
        cache_dir=CACHE_DIR,
        domain_extra=spec["extra"],
    )
    assert kit["overall_pass"] is True
    assert kit["kits"]["P2S"]["kit_pass"] is True
    assert kit["kits"]["P2S"]["process"] == "0.20mm Standard @BBL P2S"
    assert kit["kits"]["A1M"]["kit_pass"] is True
    assert kit["kits"]["A1M"]["process"] == "0.20mm Standard @BBL A1M"


@pytest.mark.skipif(not _has_drive(), reason="Google Drive !cosplaydad3d benchmarks not mounted")
def test_drive_benchmark_ruin_hinged_terrain_and_rom():
    spec = DRIVE_BENCHMARKS["ruin"]
    res = get_default_registry().verify(
        spec["domain"], spec["path"], run_slicer=True, cache_dir=CACHE_DIR, extra=spec["extra"]
    )
    assert res.qa_pass is True, f"Ruin failed: {res.failures}"
    assert "mechanism_kinematics" in res.verifiers
    km = res.verifiers["mechanism_kinematics"]["metrics"]
    assert km["static_clearance"]["collisions"] == 0
    assert km["hinge_rom"][0]["total_rom_deg"] >= 90.0


@pytest.mark.skipif(not _has_drive(), reason="Google Drive !cosplaydad3d benchmarks not mounted")
def test_drive_benchmark_dagger_weapon_stress_and_split_preview():
    spec = DRIVE_BENCHMARKS["dagger"]
    res = get_default_registry().verify(
        spec["domain"], spec["path"], run_slicer=True, cache_dir=CACHE_DIR, extra=spec["extra"]
    )
    assert res.qa_pass is True, f"Dagger failed: {res.failures}"
    ps = res.verifiers["printcraft_slicer"]["metrics"]
    assert ps["dual_bed_fit"] == {"P2S": False, "A1M": False}
    assert ps["requires_split"] == {"P2S": True, "A1M": True}
    assert ps["split_preview"]["pieces"] >= 2
    km = res.verifiers["mechanism_kinematics"]["metrics"]
    assert km["min_sf"] >= 4.0


@pytest.mark.skipif(not _has_drive(), reason="Google Drive !cosplaydad3d benchmarks not mounted")
def test_drive_benchmark_mask_wearable_ergonomics():
    spec = DRIVE_BENCHMARKS["mask"]
    res = get_default_registry().verify(
        spec["domain"], spec["path"], run_slicer=True, cache_dir=CACHE_DIR, extra=spec["extra"]
    )
    assert res.qa_pass is True, f"Mask failed: {res.failures}"
    we = res.verifiers["wearable_ergo"]["metrics"]["fit"]
    assert we["mannequin_collision_mm3"] == 0.0
    assert we["eyeglasses_compatible"] is True
    assert we["fov"]["combined_fov_pct"] >= 20.0


# ------------------------------------------------------------------------------
# 5. AutoLabSession Mixin, Fail-Closed Blind Judge Gate & CLI Entrypoint
# ------------------------------------------------------------------------------
def test_autolab_ferrari_session_and_fail_closed_judge_gate(tmp_path):
    from PIL import Image
    from cosplaydad.labs.autolab.judge import unshuffle_and_decide

    concept = tmp_path / "concept.png"
    Image.new("RGB", (128, 128), (24, 27, 32)).save(concept)

    sess = make_ferrari_session(
        session_dir=tmp_path / "sess",
        asset_id="TEST_PROP",
        concept_img=concept,
        domain="terrain",
        ferrari_config=SessionFerrariConfig(domain="terrain", run_slicer=False),
    )

    trap_stl = build_floating_island_trap_stl(tmp_path / "trap.stl")
    m_chal = sess.evaluate_round_ferrari("r1_trap", trap_stl, skip_base_cv=True)
    assert m_chal["ferrari_qa_pass"] is False
    assert m_chal["qa"]["qa_pass"] is False
    assert (tmp_path / "sess" / "01_Rounds" / "r1_trap" / "metrics.json").is_file()

    # Even if blind visual judge picks challenger 9.5 vs 6.0, fail-closed gate MUST REVERT!
    m_champ = {"qa": {"is_closed_manifold": True, "islands": 1, "surface_clean": True, "qa_pass": True}}
    gate = unshuffle_and_decide(
        judge_json={"winner": "B", "margin": "DECISIVE", "scores": {"A": 6.0, "B": 9.5}},
        ab_key={"options": {"A": "r0", "B": "r1_trap"}},
        metrics_by_id={"r0": {}, "r1_trap": {}},
        qa_by_id={"r0": ferrari_round_qa_gate(m_champ), "r1_trap": ferrari_round_qa_gate(m_chal)},
        champion_id="r0",
    )
    assert gate["decision"] == "REVERT"

    # CLI exits non-zero on failing trap
    rc = verify_ferrari_cli([str(trap_stl), "--domain", "terrain", "--no-slicer", "--json"])
    assert rc == 1


# ------------------------------------------------------------------------------
# 6. R2 Hardening: Direct .3mf Audit, Timeout Guard, Maker's Mark, Articulated
#    Armor, PlacedModule Hardware Clash, Full CV+Ferrari Session & Firewall
# ------------------------------------------------------------------------------
def test_direct_3mf_verification_and_timeout_fail_closed(tmp_path, monkeypatch):
    import manifold3d as mf
    from cosplaydad.cad import gcode_telemetry as gt
    from cosplaydad.cad import kit_packer as kp
    from cosplaydad.cad.stl_io import export_watertight_stl

    cube = mf.Manifold.cube([24.0, 24.0, 12.0])
    stl_p = tmp_path / "cube.stl"
    export_watertight_stl(cube, stl_p, ground_z=True)
    it = {"name": "cube", "stl": str(stl_p), "w": 24.0, "d": 24.0, "brim": 0.0, "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES)}
    tmf_p = tmp_path / "cube_p2s.3mf"
    kp.pack_kit_3mf(kp.shelf_pack([it], kp.PRINTERS["P2S"]), kp.PRINTERS["P2S"], tmf_p, "CubeP2S")

    # 1. Direct `.3mf` verification passes real plate_audit + standard preset + Bambu CLI!
    res = verify_printcraft_slicer(tmf_p, run_slicer=True, slicer_timeout_s=90, cache_dir=CACHE_DIR)
    assert res.qa_pass is True, f"Direct .3mf verification failed: {res.failures}"
    assert res.metrics["target_kind"] == "3mf"
    assert res.metrics["plate_audit"]["passed"] is True
    assert res.metrics["printer_settings"]["print_settings_id"] == "0.20mm Standard @BBL P2S"

    # 2. Graceful timeout guard MUST fail closed with `BAMBU_SLICER_TIMEOUT` (never crash!)
    def _boom_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=["bambu-studio.exe"], timeout=1)

    monkeypatch.setattr(gt, "slice_3mf", _boom_timeout)
    res_to = verify_printcraft_slicer(tmf_p, run_slicer=True, slicer_timeout_s=1, cache_dir=tmp_path / "fresh_cache")
    assert res_to.qa_pass is False
    assert any("BAMBU_SLICER_TIMEOUT" in f for f in res_to.failures)


def test_foundry_maker_mark_enforced_when_requested(tmp_path):
    from cosplaydad.cad.parts import paint_groove_inlay as pgi
    from cosplaydad.cad.stl_io import export_watertight_stl

    marked_body, _ = pgi.build_heraldic_brooch_benchmark(embed_maker_mark=True)
    plain_body, _ = pgi.build_heraldic_brooch_benchmark(embed_maker_mark=False)

    marked_stl = tmp_path / "marked.stl"
    plain_stl = tmp_path / "plain.stl"
    export_watertight_stl(marked_body, marked_stl, ground_z=True)
    export_watertight_stl(plain_body, plain_stl, ground_z=True)

    r_ok = verify_printcraft_slicer(marked_stl, run_slicer=False, check_maker_mark=True)
    assert r_ok.qa_pass is True, f"Marked brooch failed: {r_ok.failures}"
    assert r_ok.metrics["maker_mark_holes"] >= 15

    r_fail = verify_printcraft_slicer(plain_stl, run_slicer=False, check_maker_mark=True)
    assert r_fail.qa_pass is False
    assert any("MAKER_MARK_MISSING" in f for f in r_fail.failures)


def test_articulated_armor_pauldron_flexion_passes():
    from cosplaydad.cad import ergonomics as ergo

    pauldron = ergo.build_articulated_pauldron()
    res = verify_wearable_ergo(pauldron, flexion_angles_deg=(0.0, 55.0, 110.0))
    assert res.qa_pass is True, f"Pauldron flexion failed: {res.failures}"
    assert res.metrics["mode"] == "articulated_armor"
    assert res.metrics["flexion_audit"]["flexion_pass"] is True


def test_mechatronics_placed_module_clearance_and_clash_trap():
    import manifold3d as mf
    from cosplaydad.cad import mechatronics as mech

    host = mf.Manifold.cube([80.0, 80.0, 50.0]).translate([-40.0, -40.0, 0.0])
    pm = mech.PlacedModule(
        module_id="ctrl_main",
        sku="XA003",
        center_xyz=(0.0, 0.0, 28.0),
        insertion_dir="+z",
        insertion_distance_mm=30.0,
    )
    carved_ok = host - pm.world_full_cutter()
    r_ok = verify_mechatronics_conduit(carved_ok, placed_modules={"ctrl_main": pm})
    assert r_ok.qa_pass is True, f"Carved PlacedModule failed: {r_ok.failures}"
    assert r_ok.metrics["hardware_clearance"]["ctrl_main"]["passed"] is True

    # Trap: un-carved solid host clashes straight through PlacedModule hardware envelope!
    r_bad = verify_mechatronics_conduit(host, placed_modules={"ctrl_main": pm})
    assert r_bad.qa_pass is False
    assert any("HARDWARE_ENVELOPE_CLASH" in f for f in r_bad.failures)


def test_ferrari_session_full_cv_plus_record_duel_fail_closed(tmp_path):
    import manifold3d as mf
    from PIL import Image, ImageDraw
    from cosplaydad.cad.stl_io import export_watertight_stl

    # Create a clean isolated dark-slate silhouette concept image + matching STL
    concept = tmp_path / "concept_box.png"
    im = Image.new("RGB", (256, 256), (24, 27, 32))
    draw = ImageDraw.Draw(im)
    draw.rectangle([76, 48, 180, 208], fill=(210, 210, 210))
    im.save(concept)

    good_stl = tmp_path / "good_box.stl"
    export_watertight_stl(mf.Manifold.cube([30.0, 20.0, 46.0]).translate([-15.0, -10.0, 0.0]), good_stl, ground_z=True)
    bad_stl = build_floating_island_trap_stl(tmp_path / "bad_floater.stl")

    sess = make_ferrari_session(
        session_dir=tmp_path / "full_sess",
        asset_id="BOX_PROP",
        concept_img=concept,
        domain="terrain",
        target_height_mm=46.0,
        ferrari_config=SessionFerrariConfig(domain="terrain", run_slicer=False),
    )

    m_r0 = sess.evaluate_round_ferrari("r0_good", good_stl, skip_render=True)
    assert m_r0["silhouette_iou"] > 50.0
    assert m_r0["ferrari_qa_pass"] is True
    sess.record_baseline("r0_good", m_r0, technique="parametric_base")

    m_r1 = sess.evaluate_round_ferrari("r1_floater", bad_stl, skip_render=True)
    assert m_r1["ferrari_qa_pass"] is False
    assert m_r1["qa"]["qa_pass"] is False

    # Call `sess.record_duel_decision(...)` directly — MUST fail closed to REVERT!
    duel = sess.record_duel_decision(
        round_id="r1_floater",
        challenger_metrics=m_r1,
        champion_metrics=m_r0,
        blind_key={"options": {"A": "r0_good", "B": "r1_floater"}},
        flash_verdict={"winner": "B", "margin": "DECISIVE", "scores": {"A": 6.5, "B": 9.4}},
        pro_verdict={"winner": "B", "margin": "DECISIVE", "scores": {"A": 6.8, "B": 9.3}},
        hypothesis="Test fail-closed Ferrari gate inside AutoLabSession.record_duel_decision",
        technique="floater_trap",
        challenger_id="r1_floater",
        champion_id="r0_good",
    )
    assert duel["gate"]["decision"] == "REVERT"
    assert sess.get_champion()["round_id"] == "r0_good"


def test_velvetcaliper_firewall_guard():
    assert is_firewalled_velvetcaliper_path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_104_Anime_Pin\model.stl") is True
    assert is_firewalled_velvetcaliper_path("VelvetCaliper_Package_v1") is True
    assert is_firewalled_velvetcaliper_path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_501_Wilds\stump.stl") is False
    assert is_firewalled_velvetcaliper_path("MW_10_Fantasy_Dagger") is False

