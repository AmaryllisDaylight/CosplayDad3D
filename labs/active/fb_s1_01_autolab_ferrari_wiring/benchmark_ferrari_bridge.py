#!/usr/bin/env python3
"""
End-to-End Real Benchmark & Objective Scorer (`benchmark_ferrari_bridge.py`)
============================================================================
Executes REAL Wave-1 CAD verifiers across:
  1. All 4 read-only Google Drive benchmarks (`dagger`, `ruin`, `mask`, `stump`)
  2. Real synthetic Wave-1 positive fixtures (`mech_lego`, `ergonomics` pauldron,
     `mechatronics` virtual-ball conduit enclosure, `surface_craft_v2` + `paint_groove_inlay`)
  3. Six intentionally broken FAIL-CLOSED traps (floating island, thin Z-neck,
     colliding mechanism, blocked wire conduit, wearable head clash, colliding inlay)
  4. Dual-bed (`P2S` + `A1M`) `.3mf` kit compilation + real Bambu Studio CLI slicing
  5. Subprocess cold-import latency + `AutoLabSession` backcompat + fail-closed judge gate

Computes the exact composite objective score `S` (0-100):
  S = 25 * real_drive_benchmark_pass_rate
    + 25 * fail_closed_trap_detection_rate
    + 20 * wave1_domain_coverage_5_of_5
    + 15 * slicer_and_dual_bed_telemetry_accuracy
    + 15 * cold_import_speed_and_backcompat_score
"""

from __future__ import annotations

import inspect
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SPRINT_CODE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_CODE_DIR.parents[2]
STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "fb_s1_01_autolab_ferrari_wiring"

if str(SPRINT_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_CODE_DIR))
if str(REPO_ROOT / "labs" / "active" / "sprint_supervisor") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "labs" / "active" / "sprint_supervisor"))

DRIVE_BENCHMARKS: Dict[str, Dict[str, Any]] = {
    "dagger": {
        "path": Path(
            r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_10_Fantasy_Dagger"
            r"\05_Final_STL_Under500k\MW10_Dragon_Wing_Fantasy_Dagger_Full_Ergonomic_mm.stl"
        ),
        "domain": "weapon",
        "expected_dual_bed": {"P2S": False, "A1M": False},
        "extra": {"allow_split_required": True, "target_sf": 2.5},
    },
    "ruin": {
        "path": Path(
            r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_500_Foldable_Gothic_Two_Storey_Ruin"
            r"\05_Final_STL_Under500k\MW_500_foldable_ruin_hinged_walls.stl"
        ),
        "domain": "terrain",
        "expected_dual_bed": {"P2S": True, "A1M": True},
        "extra": {"bed": "a1_mini", "allow_multi_body": True, "min_rom_deg": 45.0, "require_zero_support": False},
    },
    "mask": {
        "path": Path(
            r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only"
            r"\05_Final_STL_Under500k\01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl"
        ),
        "domain": "wearable",
        "expected_dual_bed": {"P2S": False, "A1M": False},
        "extra": {"size": "M", "allow_split_required": True, "min_combined_fov_pct": 10.0},
    },
    "stump": {
        "path": Path(
            r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_501_Wilds_And_Trench_10pc_Scatter_Pack"
            r"\05_Final_STL_Under500k\MW_501_S01_hollow_lightning_tree_stump.stl"
        ),
        "domain": "terrain",
        "expected_dual_bed": {"P2S": True, "A1M": True},
        "extra": {"bed": "a1_mini", "require_zero_support": True},
    },
}


def _hb(stage: str, msg: str) -> None:
    try:
        import circuit_breaker as cb

        cb.heartbeat(STAGING_DIR, stage, msg)
    except Exception:
        pass


# ==============================================================================
# Synthetic REAL Wave-1 Fixtures (Valid + Fail-Closed Traps)
# ==============================================================================
def build_valid_mechatronics_bundle() -> Dict[str, Any]:
    """Build a real CyberBrick/EmberCore carved enclosure with unobstructed routed conduit."""
    import manifold3d as mf
    from cosplaydad.cad import mechatronics as mech

    host = mf.Manifold.cube([90.0, 60.0, 36.0]).translate([-45.0, -30.0, 0.0])
    p_start = mech.PortEndpoint(
        module_id="ctrl",
        port_name="led_out",
        pos=(-26.0, 0.0, 14.0),
        normal=(1.0, 0.0, 0.0),
        connector_type="SH1.0",
        connector_diameter_mm=4.2,
        max_wire_len_mm=200.0,
        signal_kind="led",
    )
    p_end = mech.PortEndpoint(
        module_id="led",
        port_name="in",
        pos=(26.0, 0.0, 14.0),
        normal=(-1.0, 0.0, 0.0),
        connector_type="SH1.0",
        connector_diameter_mm=4.2,
        max_wire_len_mm=200.0,
        signal_kind="led",
    )
    cspec = mech.ConduitSpec(
        name="ctrl_to_led",
        start=p_start,
        end=p_end,
        conduit_diameter_mm=6.6,
        connector_ball_diameter_mm=4.4,
        min_bend_radius_mm=6.0,
        min_wall_mm=2.0,
        teardrop_roof=True,
        max_cable_length_mm=200.0,
    )
    rc = mech.route_conduit(cspec, host_shell=host)
    # Service-access pockets open cleanly out the +/-X ends so carved enclosure is a single connected shell (zero trapped void!)
    cav_l = mf.Manifold.cube([22.0, 18.0, 18.0], center=True).translate([-36.0, 0.0, 14.0])
    cav_r = mf.Manifold.cube([22.0, 18.0, 18.0], center=True).translate([36.0, 0.0, 14.0])
    carved = host - (rc.solid + cav_l + cav_r)
    return {
        "carved": carved,
        "host_shell": host,
        "routed_conduits": [rc],
        "placed_modules": {},
    }


def build_blocked_conduit_bundle(valid_bundle: Dict[str, Any]) -> Dict[str, Any]:
    """Trap: insert a solid baffle plug directly across the center of the routed wire conduit."""
    import manifold3d as mf

    baffle = mf.Manifold.cube([10.0, 14.0, 14.0], center=True).translate([0.0, 0.0, 14.0])
    blocked = valid_bundle["carved"] + baffle
    return {
        "carved": blocked,
        "host_shell": valid_bundle["host_shell"],
        "routed_conduits": valid_bundle["routed_conduits"],
        "placed_modules": {},
    }


def build_floating_island_trap_stl(out_stl: Path) -> Path:
    """Trap: grounded base slab + detached cube hovering 15 mm in mid-air."""
    import manifold3d as mf
    from cosplaydad.cad.stl_io import export_watertight_stl

    base = mf.Manifold.cube([40.0, 40.0, 8.0]).translate([-20.0, -20.0, 0.0])
    floater = mf.Manifold.cube([12.0, 12.0, 10.0]).translate([-6.0, -6.0, 23.0])
    combo = base + floater
    export_watertight_stl(combo, out_stl, keep_largest_island=False, ground_z=False)
    return out_stl


def build_thin_z_neck_trap_stl(out_stl: Path) -> Path:
    """Trap: tall upright cantilever printed along Z with a 3.6 mm thin waist neck (Z-layer snap!)."""
    import manifold3d as mf
    from cosplaydad.cad.stl_io import export_watertight_stl

    base = mf.Manifold.cylinder(20.0, 16.0, 16.0, 32)
    neck = mf.Manifold.cylinder(30.0, 1.8, 1.8, 32).translate([0.0, 0.0, 18.0])
    top = mf.Manifold.cylinder(80.0, 12.0, 10.0, 32).translate([0.0, 0.0, 46.0])
    part = base + neck + top
    export_watertight_stl(part, out_stl, keep_largest_island=True, ground_z=True)
    return out_stl


def build_colliding_mechanism_model():
    """Trap: KinematicModel whose moving arm collides squarely into its base block."""
    import manifold3d as mf
    from cosplaydad.cad import kinematic_stress as ks

    base = mf.Manifold.cube([30.0, 20.0, 12.0]).translate([-15.0, -10.0, 0.0])
    # Arm starts overlapping base by 8x10x8 mm -> massive collision!
    arm = mf.Manifold.cube([30.0, 10.0, 8.0]).translate([-5.0, -5.0, 2.0])

    def pose(t: float):
        return {
            "base": ks.mat_identity(),
            "arm": ks.mat_rot((0.0, 0.0, 1.0), 45.0 * t, (0.0, 0.0, 6.0)),
        }

    return ks.KinematicModel(
        name="colliding_arm_trap",
        bodies={"base": base, "arm": arm},
        pose_fn=pose,
        pairs=[("base", "arm")],
        design_clearance_mm=0.30,
    )


def build_wearable_clash_trap_stl(out_stl: Path) -> Path:
    """Trap: solid un-hollowed block with zero eye cutouts (0% FOV, no shell wall)."""
    import manifold3d as mf
    from cosplaydad.cad.stl_io import export_watertight_stl

    block = mf.Manifold.cube([150.0, 110.0, 170.0]).translate([-75.0, -130.0, 0.0])
    export_watertight_stl(block, out_stl, keep_largest_island=True, ground_z=True)
    return out_stl


def build_valid_surface_and_inlay_fixtures(work_dir: Path) -> Dict[str, Any]:
    """Build real `surface_craft_v2` tile + `paint_groove_inlay` brooch (Mode A + Mode B + broken trap)."""
    from cosplaydad.cad.parts import paint_groove_inlay as pgi
    from cosplaydad.cad.parts import surface_craft_v2 as sc2
    from cosplaydad.cad.stl_io import export_watertight_stl

    # 1. Surface craft forged steel tile (coarse 0.55 mm edge for fast benchmark while still FDM-clean)
    tile_base = sc2.build_flat_benchmark_tile(width_mm=50.0, depth_mm=50.0, height_mm=10.0)
    tile_steel, _ = sc2.forged_battle_steel(tile_base, sc2.SurfaceCraftConfig(edge_length_mm=0.55))
    tile_stl = work_dir / "valid_forged_steel_tile.stl"
    export_watertight_stl(tile_steel, tile_stl, keep_largest_island=True, ground_z=True)

    # 2. Mode A paint grooves + Mode B No-AMS snap inlay brooch
    brooch_base, brooch_regions = pgi.build_heraldic_brooch_benchmark(embed_maker_mark=False)
    brooch_grooved, _ = pgi.carve_paint_grooves(brooch_base, brooch_regions)
    inlay_kit = pgi.split_no_ams_inlays(brooch_base, brooch_regions)

    # 3. Trap: colliding snap-inlay (0.0 mm clearance / inflated insert colliding into carrier!)
    bad_inserts = {}
    for k, ins_m in inlay_kit["assembled_inserts"].items():
        # Shift laterally by 2.5 mm so insert slams straight into the carrier pocket wall!
        bad_inserts[k] = ins_m.translate([2.5, 0.0, 0.0])
    bad_inlay_kit = {
        **inlay_kit,
        "assembled_inserts": bad_inserts,
    }

    return {
        "tile_base": tile_base,
        "tile_steel": tile_steel,
        "tile_stl": tile_stl,
        "brooch_base": brooch_base,
        "brooch_regions": brooch_regions,
        "brooch_grooved": brooch_grooved,
        "inlay_kit": inlay_kit,
        "bad_inlay_kit": bad_inlay_kit,
    }


def measure_cold_import_and_backcompat(work_dir: Path, stump_stl: Path, trap_stl: Path) -> Dict[str, Any]:
    """Measure cold import latency in a fresh subprocess + AutoLabSession backcompat + fail-closed judge gate."""
    code = (
        "import sys, time; "
        f"sys.path.insert(0, r'{SPRINT_CODE_DIR}'); "
        "t0 = time.perf_counter(); "
        "import ferrari_domain_verifiers, autolab_ferrari_bridge; "
        "t1 = time.perf_counter(); "
        "import cosplaydad.labs.autolab as al; "
        "t2 = time.perf_counter(); "
        "print(f'{(t1-t0)*1000:.2f},{(t2-t1)*1000:.2f}')"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        return {"ok": False, "error": proc.stderr.strip(), "score_01": 0.0}
    parts = proc.stdout.strip().splitlines()[-1].split(",")
    bridge_ms = float(parts[0])
    autolab_ms = float(parts[1])

    # Verify AutoLabSession.evaluate_round signature unchanged
    from cosplaydad.labs.autolab.judge import unshuffle_and_decide
    from cosplaydad.labs.autolab.session import AutoLabSession

    sig = list(inspect.signature(AutoLabSession.evaluate_round).parameters.keys())
    expected_params = [
        "self",
        "round_id",
        "stl_path",
        "bed_stl_path",
        "render_samples",
        "skip_render",
        "existing_ortho_clay",
        "existing_audit_sheet",
        "concept_override",
        "allow_mirror_x",
    ]
    sig_ok = all(p in sig for p in expected_params)

    # Verify fail-closed judge gate: Ferrari QA fail forces REVERT even if blind judge loves challenger!
    from autolab_ferrari_bridge import ferrari_round_qa_gate, verify_ferrari_cli

    champ_m = {"qa": {"is_closed_manifold": True, "islands": 1, "surface_clean": True, "qa_pass": True}}
    chal_m = {
        "qa": {"is_closed_manifold": True, "islands": 1, "surface_clean": True, "qa_pass": True},
        "ferrari": {"qa_pass": False, "strict_gate": True, "ferrari_score": 32.0, "failures": ["FLOATING_ISLAND_DETECTED"]},
    }
    ab_key = {"options": {"A": "champ", "B": "chal"}}
    judge_json = {"winner": "B", "margin": "DECISIVE", "scores": {"A": 6.0, "B": 9.5}}
    gate = unshuffle_and_decide(
        judge_json=judge_json,
        ab_key=ab_key,
        metrics_by_id={"champ": {}, "chal": {}},
        qa_by_id={"champ": ferrari_round_qa_gate(champ_m), "chal": ferrari_round_qa_gate(chal_m)},
        champion_id="champ",
    )
    fail_closed_judge_ok = gate["decision"] == "REVERT"

    # Verify CLI returns 0 on passing STL and 1 on failing trap STL (--no-slicer fast check)
    rc_pass = verify_ferrari_cli([str(stump_stl), "--domain", "terrain", "--bed", "a1_mini", "--no-slicer"])
    rc_fail = verify_ferrari_cli([str(trap_stl), "--domain", "terrain", "--no-slicer"])
    cli_ok = (rc_pass == 0) and (rc_fail == 1)

    # Score speed (0..1): <= 80 ms full score, degrades linearly up to 250 ms
    speed_01 = 1.0 if bridge_ms <= 80.0 else max(0.0, 1.0 - (bridge_ms - 80.0) / 170.0)
    score_01 = (
        0.35 * speed_01
        + 0.25 * (1.0 if sig_ok else 0.0)
        + 0.20 * (1.0 if fail_closed_judge_ok else 0.0)
        + 0.20 * (1.0 if cli_ok else 0.0)
    )
    return {
        "ok": bool(sig_ok and fail_closed_judge_ok and cli_ok),
        "bridge_cold_import_ms": round(bridge_ms, 2),
        "autolab_cold_import_ms": round(autolab_ms, 2),
        "session_sig_preserved": sig_ok,
        "fail_closed_judge_ok": fail_closed_judge_ok,
        "cli_exit_codes": {"pass": rc_pass, "fail": rc_fail, "ok": cli_ok},
        "score_01": round(score_01, 4),
    }


def run_benchmark(round_id: str = "R0", run_slicer: bool = True) -> Dict[str, Any]:
    from autolab_ferrari_bridge import build_and_verify_kit
    from ferrari_domain_verifiers import get_default_registry, verify_printcraft_slicer

    t0 = time.time()
    work_dir = STAGING_DIR / "bench_work"
    cache_dir = STAGING_DIR / "slicer_cache"
    work_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    reg = get_default_registry()

    # ------------------------------------------------------------------
    # 1. Real Read-Only Drive Benchmarks (4/4)
    # ------------------------------------------------------------------
    drive_results: Dict[str, Any] = {}
    for key, spec in DRIVE_BENCHMARKS.items():
        _hb(f"{round_id}_drive_{key}", f"Verifying Drive benchmark {key} ({spec['domain']})")
        res = reg.verify(
            spec["domain"],
            spec["path"],
            run_slicer=run_slicer,
            slicer_timeout_s=150,
            cache_dir=cache_dir,
            extra=spec["extra"],
        )
        drive_results[key] = res.to_dict()

    drive_passed = sum(1 for r in drive_results.values() if r["qa_pass"])
    drive_rate = drive_passed / len(DRIVE_BENCHMARKS)

    # ------------------------------------------------------------------
    # 2. Real Wave-1 Positive Adapters (5/5)
    # ------------------------------------------------------------------
    _hb(f"{round_id}_wave1_adapters", "Running all 5 real Wave-1 domain adapters")
    from cosplaydad.cad.parts import mech_lego

    # Mechanism positive (real pip_barrel_hinge!)
    hinge = mech_lego.pip_barrel_hinge()
    mech_res = reg.verify(
        "mechanism",
        hinge,
        run_slicer=run_slicer,
        slicer_timeout_s=120,
        cache_dir=cache_dir,
        extra={"n_poses": 21, "label": "pip_barrel_hinge"},
    ).to_dict()

    # Mechatronics positive (real routed virtual-ball conduit!)
    mech_bundle = build_valid_mechatronics_bundle()
    mecha_res = reg.verify(
        "mechatronics",
        mech_bundle,
        run_slicer=run_slicer,
        slicer_timeout_s=120,
        cache_dir=cache_dir,
        extra={"label": "valid_cb_enclosure"},
    ).to_dict()

    # Surface craft + paint-groove + snap-inlay positive (real surface_craft_v2 + paint_groove_inlay!)
    surf_fix = build_valid_surface_and_inlay_fixtures(work_dir)
    surf_res = reg.verify(
        "surface_craft",
        surf_fix["brooch_grooved"],
        run_slicer=run_slicer,
        slicer_timeout_s=120,
        cache_dir=cache_dir,
        extra={
            "base_mesh": surf_fix["brooch_base"],
            "paint_groove_regions": surf_fix["brooch_regions"],
            "inlay_kit": surf_fix["inlay_kit"],
            "require_relief": False,
            "label": "brooch_grooved_inlay",
        },
    ).to_dict()
    tile_res = reg.verify(
        "surface_craft",
        surf_fix["tile_stl"],
        run_slicer=False,
        extra={"base_mesh": surf_fix["tile_base"], "require_relief": True, "label": "forged_steel_tile"},
    ).to_dict()

    adapter_checks = {
        "1_printcraft_slicer": bool(drive_results["stump"]["qa_pass"] and drive_results["ruin"]["qa_pass"]),
        "2_mechanism_kinematics": bool(mech_res["qa_pass"]),
        "3_wearable_ergo": bool(drive_results["mask"]["qa_pass"]),
        "4_mechatronics_conduit": bool(mecha_res["qa_pass"]),
        "5_surface_and_inlay": bool(surf_res["qa_pass"] and tile_res["qa_pass"]),
    }
    adapter_rate = sum(1 for v in adapter_checks.values() if v) / 5.0

    # ------------------------------------------------------------------
    # 3. Fail-Closed Trap Detection (6/6)
    # ------------------------------------------------------------------
    _hb(f"{round_id}_traps", "Running 6 fail-closed broken mesh/kit traps")
    trap_float_stl = build_floating_island_trap_stl(work_dir / "trap_floating_island.stl")
    trap_neck_stl = build_thin_z_neck_trap_stl(work_dir / "trap_thin_z_neck.stl")
    trap_coll_model = build_colliding_mechanism_model()
    trap_blocked_bundle = build_blocked_conduit_bundle(mech_bundle)
    trap_wear_stl = build_wearable_clash_trap_stl(work_dir / "trap_wearable_clash.stl")

    traps: Dict[str, Any] = {}
    t_float = reg.verify("terrain", trap_float_stl, run_slicer=run_slicer, slicer_timeout_s=90, cache_dir=cache_dir)
    traps["floating_island"] = {"caught": not t_float.qa_pass, "failures": t_float.failures}

    t_neck = reg.verify("weapon", trap_neck_stl, run_slicer=False, extra={"target_sf": 2.5})
    traps["thin_z_neck"] = {"caught": not t_neck.qa_pass, "failures": t_neck.failures}

    t_coll = reg.verify("mechanism", trap_coll_model, run_slicer=False)
    traps["colliding_mechanism"] = {"caught": not t_coll.qa_pass, "failures": t_coll.failures}

    t_block = reg.verify("mechatronics", trap_blocked_bundle, run_slicer=False)
    traps["blocked_wire_conduit"] = {"caught": not t_block.qa_pass, "failures": t_block.failures}

    t_wear = reg.verify("wearable", trap_wear_stl, run_slicer=False)
    traps["wearable_clash"] = {"caught": not t_wear.qa_pass, "failures": t_wear.failures}

    t_inlay = reg.verify(
        "surface_craft",
        surf_fix["brooch_grooved"],
        run_slicer=False,
        extra={"inlay_kit": surf_fix["bad_inlay_kit"], "require_relief": False},
    )
    traps["colliding_snap_inlay"] = {"caught": not t_inlay.qa_pass, "failures": t_inlay.failures}

    traps_caught = sum(1 for v in traps.values() if v["caught"])
    trap_rate = traps_caught / len(traps)

    # ------------------------------------------------------------------
    # 4. Slicer & Dual-Bed Telemetry Accuracy (5 subchecks)
    # ------------------------------------------------------------------
    _hb(f"{round_id}_kit_compile", "Compiling & verifying dual-bed P2S + A1M .3mf kit on stump")
    stump_sl = (drive_results["stump"]["verifiers"].get("printcraft_slicer") or {}).get("metrics") or {}
    stump_zs = stump_sl.get("slicer_zero_support") or {}
    stump_a1m = stump_sl.get("slicer_a1m") or {}

    sub_real_gcode = bool(
        stump_zs.get("ok")
        and float(stump_zs.get("filament_g", 0.0)) > 0.5
        and float(stump_zs.get("print_time_min", 0.0)) > 1.0
        and int(stump_zs.get("gcode_layers", 0)) > 10
    )
    sub_dual_bed_matrix = all(
        ((drive_results[k]["verifiers"].get("printcraft_slicer") or {}).get("metrics") or {}).get("dual_bed_fit")
        == spec["expected_dual_bed"]
        for k, spec in DRIVE_BENCHMARKS.items()
    )
    sub_a1m_telemetry = bool(
        stump_a1m.get("ok")
        and stump_a1m.get("process") == "0.20mm Standard @BBL A1M"
        and float(stump_a1m.get("filament_g", 0.0)) > 0.5
    )

    # Check repeat call hits cache cleanly
    r_cache = verify_printcraft_slicer(
        DRIVE_BENCHMARKS["stump"]["path"],
        run_slicer=run_slicer,
        cache_dir=cache_dir,
        require_zero_support=True,
    )
    sub_cache_hit = bool((r_cache.metrics.get("slicer_zero_support") or {}).get("cache_hit", False)) if run_slicer else False

    # End-to-end dual-bed kit build & verify on stump (P2S + A1M `.3mf` kits!)
    kit_rep = build_and_verify_kit(
        DRIVE_BENCHMARKS["stump"]["path"],
        work_dir / "stump_dual_kits",
        name="MW501_Stump",
        domain="terrain",
        printers=("P2S", "A1M"),
        compile_dual_bed=True,
        top_k=1,
        run_slicer=run_slicer,
        cache_dir=cache_dir,
        domain_extra={"bed": "a1_mini", "require_zero_support": True},
    )
    sub_dual_kit_build = bool(
        kit_rep.get("overall_pass")
        and set((kit_rep.get("kits") or {}).keys()) == {"P2S", "A1M"}
        and all(k.get("kit_pass") for k in (kit_rep.get("kits") or {}).values())
    )

    slicer_checks = {
        "real_gcode_telemetry": sub_real_gcode,
        "dual_bed_fit_matrix": sub_dual_bed_matrix,
        "a1m_real_slice_telemetry": sub_a1m_telemetry,
        "cache_hit_on_repeat": sub_cache_hit,
        "dual_bed_kit_build_and_audit": sub_dual_kit_build,
    }
    slicer_rate = sum(1 for v in slicer_checks.values() if v) / len(slicer_checks)

    # ------------------------------------------------------------------
    # 5. Cold-Import Speed & Back-Compat
    # ------------------------------------------------------------------
    _hb(f"{round_id}_cold_import", "Measuring cold import speed & AutoLab back-compat")
    cold_rep = measure_cold_import_and_backcompat(
        work_dir, DRIVE_BENCHMARKS["stump"]["path"], trap_float_stl
    )
    cold_rate = float(cold_rep.get("score_01", 0.0))

    # Exact composite objective score S (0-100)
    score_breakdown = {
        "real_drive_benchmarks_25": round(25.0 * drive_rate, 3),
        "fail_closed_traps_25": round(25.0 * trap_rate, 3),
        "wave1_domain_coverage_20": round(20.0 * adapter_rate, 3),
        "slicer_dual_bed_accuracy_15": round(15.0 * slicer_rate, 3),
        "cold_import_backcompat_15": round(15.0 * cold_rate, 3),
    }
    total_score = round(sum(score_breakdown.values()), 3)

    report = {
        "round_id": round_id,
        "score": total_score,
        "score_breakdown": score_breakdown,
        "drive_benchmarks": {
            k: {
                "domain": v["domain"],
                "qa_pass": v["qa_pass"],
                "ferrari_score": v["ferrari_score"],
                "failures": v["failures"],
                "warnings": v["warnings"],
                "dual_bed_fit": ((v["verifiers"].get("printcraft_slicer") or {}).get("metrics") or {}).get("dual_bed_fit"),
                "elapsed_s": v["elapsed_s"],
            }
            for k, v in drive_results.items()
        },
        "wave1_adapters": {
            "checks": adapter_checks,
            "mechanism_score": mech_res["ferrari_score"],
            "mechatronics_score": mecha_res["ferrari_score"],
            "surface_brooch_score": surf_res["ferrari_score"],
            "surface_tile_score": tile_res["ferrari_score"],
        },
        "fail_closed_traps": traps,
        "slicer_and_dual_bed": {
            "checks": slicer_checks,
            "kit_summary": {
                k: {
                    "plates": v.get("plates"),
                    "process": v.get("process"),
                    "kit_pass": v.get("kit_pass"),
                    "totals": v.get("totals"),
                }
                for k, v in (kit_rep.get("kits") or {}).items()
            },
        },
        "cold_import_and_backcompat": cold_rep,
        "elapsed_s": round(time.time() - t0, 2),
    }
    out_p = STAGING_DIR / f"benchmark_{round_id}.json"
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rid = sys.argv[1] if len(sys.argv) > 1 else "R0"
    rep = run_benchmark(round_id=rid, run_slicer=True)
    print(json.dumps({
        "round_id": rep["round_id"],
        "score": rep["score"],
        "score_breakdown": rep["score_breakdown"],
        "drive_pass": {k: v["qa_pass"] for k, v in rep["drive_benchmarks"].items()},
        "traps_caught": {k: v["caught"] for k, v in rep["fail_closed_traps"].items()},
        "adapters": rep["wave1_adapters"]["checks"],
        "slicer_checks": rep["slicer_and_dual_bed"]["checks"],
        "cold_import": rep["cold_import_and_backcompat"],
        "elapsed_s": rep["elapsed_s"],
    }, indent=2))
