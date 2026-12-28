#!/usr/bin/env python3
"""
Unit & Integration Test Suite for Pack-D (`test_3axis_cv_and_autopilot.py`)
===========================================================================
Covers:
  1. Synthetic & Real 3-Axis Orthographic Calibration & Scale Normalization
  2. Adversarial 3D Distortion Trap Detection (pancake, bloat, Y-shear, X-twist)
     proving Front-only spoofs (`front_iou > 0.98`) fail immediately on Side/Top!
  3. Zero False-Positive Faithful Control Verification
  4. Physical vs Front-Height-Locked Scale Modes & Chamfer mm Accuracy
  5. Standing Studio Guardrails (VelvetCaliper firewall block, Exclusive=OFF,
     GrimDad IP redlist block, Boost Me lock, exact 10 tags, Maker's Mark policy)
  6. AutoLabSession Drop-In Integration (`AutoLabV10Mixin`) & CLI Argument Parsing
  7. Real End-to-End Artifacts Verification (when staging artifacts are present)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict

import cv2
import numpy as np
import pytest
import trimesh
from PIL import Image

SANDBOX_DIR = Path(__file__).resolve().parent
REPO_ROOT = SANDBOX_DIR.parents[2]
for p in (str(REPO_ROOT), str(SANDBOX_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import autolab_v10_autopilot as v10
import multiview_3axis_cv_diff as mv3


def _make_synthetic_3axis_bundle(
    out_dir: Path,
    *,
    stem: str,
    ext_xyz: tuple[float, float, float],
    resolution: int = 256,
    ortho_scale_mm: float | None = None,
    shear_yz: float = 0.0,
    twist_yx: float = 0.0,
    relief_amp: float = 1.0,
) -> Dict:
    """
    Create a physically calibrated synthetic 3-axis orthographic bundle (clay RGBA,
    view-space normal RGBA, 16-bit metric depth PNG) for fast deterministic unit tests!
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    sx, sy, sz = ext_xyz
    max_s = max(sx, sy, sz)
    os_mm = float(ortho_scale_mm) if ortho_scale_mm is not None else max_s * 1.20
    mpp = os_mm / float(resolution)
    half_s = os_mm * 0.5625

    # World coordinate grid per axis
    lin = (np.arange(resolution, dtype=np.float32) - 0.5 * (resolution - 1)) * mpp
    uu, vv_down = np.meshgrid(lin, lin)
    vv = -vv_down  # +v points UP!

    axes_files = {}
    for ax in mv3.AXES:
        if ax == "front":
            # (X, Z) ellipsoid silhouette with curved Y relief
            r2 = (uu / (0.5 * sx)) ** 2 + (vv / (0.5 * sz)) ** 2
            fg = r2 <= 1.0
            y_surface = np.where(fg, 0.5 * sy * np.sqrt(np.maximum(0.0, 1.0 - r2)), 0.0)
            # Apply twist / shear to front depth surface (silhouette stays 100% IDENTICAL!)
            z_cam = np.where(fg, y_surface + shear_yz * vv + twist_yx * uu, 0.0)
            # Analytic surface normal on front ellipsoid + subtle relief ribs
            rib = relief_amp * 2.0 * np.sin(uu * 0.25) * np.cos(vv * 0.20)
            z_cam = np.where(fg, z_cam + rib, 0.0)
            gx = np.gradient(z_cam, mpp, axis=1)
            gy = np.gradient(z_cam, -mpp, axis=0)
            nx, ny, nz = -gx, -gy, np.ones_like(gx)
        elif ax == "side":
            # (Y, Z) profile affected by Y scale and Z shear!
            u_eff = uu - shear_yz * vv
            r2 = (u_eff / (0.5 * sy)) ** 2 + (vv / (0.5 * sz)) ** 2
            fg = r2 <= 1.0
            z_cam = np.where(fg, 0.5 * sx * np.sqrt(np.maximum(0.0, 1.0 - r2)), 0.0)
            gx = np.gradient(z_cam, mpp, axis=1)
            gy = np.gradient(z_cam, -mpp, axis=0)
            nx, ny, nz = -gx, -gy, np.ones_like(gx)
        else:
            # Top (+Z): (X, Y) profile affected by Y scale and X twist!
            v_eff = vv - twist_yx * uu
            r2 = (uu / (0.5 * sx)) ** 2 + (v_eff / (0.5 * sy)) ** 2
            fg = r2 <= 1.0
            z_cam = np.where(fg, 0.5 * sz * np.sqrt(np.maximum(0.0, 1.0 - r2)), 0.0)
            gx = np.gradient(z_cam, mpp, axis=1)
            gy = np.gradient(z_cam, -mpp, axis=0)
            nx, ny, nz = -gx, -gy, np.ones_like(gx)

        nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / np.maximum(nlen, 1e-6), ny / np.maximum(nlen, 1e-6), nz / np.maximum(nlen, 1e-6)

        # Lambertian studio clay shading (upper-left key light)
        l_dir = np.array([-0.45, 0.45, 0.77], dtype=np.float32)
        lam = np.clip(nx * l_dir[0] + ny * l_dir[1] + nz * l_dir[2], 0.0, 1.0)
        shade = np.clip(70.0 + 165.0 * lam, 0, 255).astype(np.uint8)
        clay_rgba = np.zeros((resolution, resolution, 4), dtype=np.uint8)
        clay_rgba[fg, 0] = shade[fg]
        clay_rgba[fg, 1] = shade[fg]
        clay_rgba[fg, 2] = np.clip(shade[fg].astype(np.int32) + 4, 0, 255).astype(np.uint8)
        clay_rgba[fg, 3] = 255

        norm_rgba = np.zeros((resolution, resolution, 4), dtype=np.uint8)
        norm_rgba[fg, 0] = np.clip((nx[fg] * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
        norm_rgba[fg, 1] = np.clip((ny[fg] * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
        norm_rgba[fg, 2] = np.clip((nz[fg] * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
        norm_rgba[fg, 3] = 255

        d_norm = np.clip(0.50 + 0.45 * (z_cam / max(1.0, half_s)), 0.05, 0.95)
        depth_u16 = np.where(fg, np.round(d_norm * 65535.0), 0).astype(np.uint16)

        cp = out_dir / f"{ax}_clay.png"
        np_ = out_dir / f"{ax}_normal.png"
        dp = out_dir / f"{ax}_depth.png"
        Image.fromarray(clay_rgba, "RGBA").save(cp)
        Image.fromarray(norm_rgba, "RGBA").save(np_)
        cv2.imwrite(str(dp), depth_u16)
        axes_files[ax] = {"clay": str(cp), "normal": str(np_), "depth": str(dp)}

    return {
        "stl": str(out_dir / f"{stem}.stl"),
        "stem": stem,
        "resolution": resolution,
        "ortho_scale_mm": round(os_mm, 4),
        "mm_per_px": round(mpp, 6),
        "depth_half_span_mm": round(half_s, 4),
        "bbox_mm": [round(sx, 2), round(sy, 2), round(sz, 2)],
        "max_span_mm": round(max_s, 2),
        "device_used": "SYNTHETIC",
        "axes": axes_files,
    }


def test_3axis_identity_and_faithful_control_pass(tmp_path: Path) -> None:
    ref = _make_synthetic_3axis_bundle(tmp_path / "ref", stem="mask_ref", ext_xyz=(140.0, 100.0, 220.0))
    cand = _make_synthetic_3axis_bundle(tmp_path / "cand", stem="mask_ok", ext_xyz=(140.0, 101.5, 220.0))
    sheet = tmp_path / "diff_ok.jpg"
    res = mv3.compare_3axis_bundles(ref, cand, out_sheet=sheet)

    assert res.three_axis_pass is True
    assert res.spoof_detected is False
    assert res.spoof_type == "NONE"
    assert res.front_iou >= 0.98
    assert res.side_iou >= 0.95
    assert res.top_iou >= 0.95
    assert res.depth_thickness_ratio_error < 0.05
    assert res.mean_chamfer_mm < 2.0
    assert sheet.is_file()
    with Image.open(sheet) as im:
        assert im.width <= 1600


def test_3axis_catches_pancake_and_bloat_front_only_spoofs(tmp_path: Path) -> None:
    ref = _make_synthetic_3axis_bundle(tmp_path / "ref", stem="hero_ref", ext_xyz=(140.0, 100.0, 220.0))
    pancake = _make_synthetic_3axis_bundle(tmp_path / "pan", stem="hero_pancake", ext_xyz=(140.0, 25.0, 220.0))
    bloat = _make_synthetic_3axis_bundle(tmp_path / "bloat", stem="hero_bloat", ext_xyz=(140.0, 200.0, 220.0))

    res_pan = mv3.compare_3axis_bundles(ref, pancake)
    assert res_pan.front_iou > 0.98, f"Expected front-only spoof > 0.98, got {res_pan.front_iou}"
    assert res_pan.front_only_would_pass is True
    assert res_pan.three_axis_pass is False
    assert res_pan.spoof_detected is True
    assert res_pan.spoof_type == "FRONT_ONLY_SPOOF_PANCAKE"
    assert res_pan.side_iou < 0.35
    assert res_pan.top_iou < 0.35
    assert res_pan.depth_thickness_ratio_error > 0.65

    res_bloat = mv3.compare_3axis_bundles(ref, bloat)
    assert res_bloat.front_iou > 0.98, f"Expected front-only spoof > 0.98, got {res_bloat.front_iou}"
    assert res_bloat.front_only_would_pass is True
    assert res_bloat.three_axis_pass is False
    assert res_bloat.spoof_detected is True
    assert res_bloat.spoof_type == "FRONT_ONLY_SPOOF_BLOAT"
    assert res_bloat.side_iou < 0.60
    assert res_bloat.top_iou < 0.60
    assert res_bloat.depth_thickness_ratio_error > 0.85


def test_3axis_catches_shear_and_asymmetric_twist_spoofs(tmp_path: Path) -> None:
    ref = _make_synthetic_3axis_bundle(tmp_path / "ref", stem="mask_ref", ext_xyz=(140.0, 100.0, 220.0))
    sheared = _make_synthetic_3axis_bundle(tmp_path / "shear", stem="mask_shear", ext_xyz=(140.0, 100.0, 220.0), shear_yz=0.45)
    twisted = _make_synthetic_3axis_bundle(tmp_path / "twist", stem="mask_twist", ext_xyz=(140.0, 100.0, 220.0), twist_yx=0.55)

    r_sh = mv3.compare_3axis_bundles(ref, sheared)
    assert r_sh.front_iou > 0.98
    assert r_sh.three_axis_pass is False
    assert r_sh.spoof_detected is True
    assert r_sh.spoof_type == "FRONT_ONLY_SPOOF_SHEAR_OR_WARP"
    assert r_sh.side_iou < 0.78

    r_tw = mv3.compare_3axis_bundles(ref, twisted)
    assert r_tw.front_iou > 0.98
    assert r_tw.three_axis_pass is False
    assert r_tw.spoof_detected is True
    assert r_tw.spoof_type == "FRONT_ONLY_SPOOF_TWIST_ASYM"
    assert r_tw.top_iou < 0.78
    assert r_tw.bilateral_x_symmetry_drift > 0.05


def test_scale_mode_front_height_locked_still_catches_pancake(tmp_path: Path) -> None:
    ref = _make_synthetic_3axis_bundle(tmp_path / "ref", stem="ref", ext_xyz=(120.0, 80.0, 200.0))
    # Uniformly half-size AND pancake-flattened in Y: height normalization aligns Front, still catches pancake!
    cand_pan = _make_synthetic_3axis_bundle(tmp_path / "pan_half", stem="pan_half", ext_xyz=(60.0, 12.0, 100.0))
    r_pan = mv3.compare_3axis_bundles(ref, cand_pan, scale_mode="front_height_locked")
    assert r_pan.front_iou > 0.95
    assert r_pan.three_axis_pass is False
    assert r_pan.spoof_detected is True
    assert r_pan.side_iou < 0.45

    # Clean uniform 0.5x scaled model passes under `front_height_locked`!
    cand_iso = _make_synthetic_3axis_bundle(tmp_path / "iso_half", stem="iso_half", ext_xyz=(60.0, 40.0, 100.0))
    r_iso = mv3.compare_3axis_bundles(ref, cand_iso, scale_mode="front_height_locked")
    assert r_iso.front_iou > 0.96
    assert r_iso.side_iou > 0.94
    assert r_iso.top_iou > 0.94
    assert r_iso.three_axis_pass is True


def test_adversarial_stl_trap_generator_preserves_xz_exactly(tmp_path: Path) -> None:
    box = trimesh.creation.icosphere(subdivisions=2, radius=40.0)
    box.apply_scale([1.0, 0.7, 1.5])
    src = tmp_path / "toy_mask.stl"
    box.export(str(src))

    traps = mv3.generate_adversarial_3d_traps(src, tmp_path / "traps")
    assert set(traps.keys()) == {
        "pancake_025",
        "bloat_200",
        "shear_yz",
        "asymmetric_twist_yx",
        "faithful_control",
    }
    base_ext = box.extents
    pan_m = trimesh.load(traps["pancake_025"]["stl"], force="mesh", process=False)
    bloat_m = trimesh.load(traps["bloat_200"]["stl"], force="mesh", process=False)
    # X and Z extents unchanged; Y shrunk 0.25x and bloated 2.00x!
    assert abs(pan_m.extents[0] - base_ext[0]) < 1e-3
    assert abs(pan_m.extents[2] - base_ext[2]) < 1e-3
    assert abs(pan_m.extents[1] / base_ext[1] - 0.25) < 1e-3
    assert abs(bloat_m.extents[1] / base_ext[1] - 2.00) < 1e-3


def test_autopilot_blocks_velvetcaliper_firewall_and_ip_violations(tmp_path: Path) -> None:
    dummy_stl = tmp_path / "MW_104_VelvetCaliper_Hairpin.stl"
    trimesh.creation.box(extents=(40.0, 20.0, 60.0)).export(str(dummy_stl))

    cfg_vc = v10.AutopilotConfig(
        asset_id="MW_104_VelvetCaliper",
        title="Hairpin Cosplay Prop",
        domain="weapon",
    )
    res_vc = v10.run_autolab_v10_autopilot(dummy_stl, tmp_path / "out_vc", cfg_vc)
    assert res_vc.overall_pass is False
    assert any("VELVETCALIPER_FIREWALL_BLOCK" in f for f in res_vc.failures)

    # GrimDad IP redlist + Exclusive ON + bad Boost title checks
    cfg_bad = v10.AutopilotConfig(
        asset_id="MW_501_Bad_Terrain",
        title="Warhammer 40k Ruin",  # missing '| GrimDad' + IP redlist!
        domain="terrain",
        makerworld_exclusive=True,
        boost_title="Support Me",
        tags=["a", "b"],
    )
    ok, fails, meta = v10._validate_standing_guardrails(
        tmp_path / "clean_ruin.stl", cfg_bad, "terrain", "grimdad", cfg_bad.tags
    )
    assert ok is False
    joined = " ".join(fails)
    assert "EXCLUSIVE_MUST_BE_OFF" in joined
    assert "GRIMDAD_TITLE_FORMAT_FAIL" in joined
    assert "TAG_COUNT_FAIL" in joined
    assert "GRIMDAD_TAG_MISSING" in joined
    assert "GRIMDAD_IP_REDLIST_HIT" in joined
    assert "BOOST_TITLE_LOCK_FAIL" in joined
    assert "GD" in meta["maker_mark_policy"]["forbidden_monograms"]
    assert "CD3D" in meta["maker_mark_policy"]["forbidden_monograms"]


def test_autolab_v10_mixin_drop_in_compatibility() -> None:
    from cosplaydad.labs.autolab.session import AutoLabSession

    class V10Session(v10.AutoLabV10Mixin, AutoLabSession):
        pass

    assert hasattr(V10Session, "evaluate_round")
    assert hasattr(V10Session, "evaluate_round_ferrari")
    assert hasattr(V10Session, "evaluate_round_3axis")
    assert hasattr(V10Session, "run_v10_autopilot")


def test_supersampled_analytical_rasterizer_matches_synthetic_box(tmp_path: Path) -> None:
    box = trimesh.creation.box(extents=(100.0, 40.0, 200.0))
    src = tmp_path / "calib_box.stl"
    box.export(str(src))
    ortho_s = 240.0
    res = 240  # Exact 1.0 mm/px!
    m_front = mv3.rasterize_stl_axis_calibrated(src, "front", ortho_s, res, supersample=4)
    m_side = mv3.rasterize_stl_axis_calibrated(src, "side", ortho_s, res, supersample=4)
    m_top = mv3.rasterize_stl_axis_calibrated(src, "top", ortho_s, res, supersample=4)

    fw, fh = mv3._mask_extents_mm(m_front, 1.0)
    sw, sh = mv3._mask_extents_mm(m_side, 1.0)
    tw, th = mv3._mask_extents_mm(m_top, 1.0)
    assert abs(fw - 100.0) <= 1.5 and abs(fh - 200.0) <= 1.5
    assert abs(sw - 40.0) <= 1.5 and abs(sh - 200.0) <= 1.5
    assert abs(tw - 100.0) <= 1.5 and abs(th - 40.0) <= 1.5


def test_three_axis_qa_gate_forces_judge_revert_on_pancake_spoof(tmp_path: Path) -> None:
    """Even if blind Flash + Pro judges unanimously pick a pancake spoof, fail-closed 3-axis QA REVERTS!"""
    from cosplaydad.labs.autolab.judge import decide_dual_tier

    ref = _make_synthetic_3axis_bundle(tmp_path / "ref", stem="hero_ref", ext_xyz=(140.0, 100.0, 220.0))
    pan = _make_synthetic_3axis_bundle(tmp_path / "pan", stem="hero_pan", ext_xyz=(140.0, 25.0, 220.0))
    diff_pan = mv3.compare_3axis_bundles(ref, pan)

    champ_m = {"qa": {"qa_pass": True, "is_closed_manifold": True, "surface_clean": True}, "silhouette_iou": 95.0}
    chall_m = {
        "qa": {"qa_pass": True, "is_closed_manifold": True, "surface_clean": True},
        "silhouette_iou": 99.5,
        "three_axis": diff_pan.to_dict(),
    }
    qa_by_id = {
        "champ": mv3.three_axis_round_qa_gate(champ_m),
        "pancake_challenger": mv3.three_axis_round_qa_gate(chall_m),
    }
    assert qa_by_id["champ"]["qa_pass"] is True
    assert qa_by_id["pancake_challenger"]["qa_pass"] is False
    assert qa_by_id["pancake_challenger"]["spoof_detected"] is True

    # Simulate BOTH blind judges being fooled by front-only view and voting DECISIVELY for option B (pancake!)
    ab_key = {"options": {"A": "champ", "B": "pancake_challenger"}}
    fooled_vote = {"winner": "B", "margin": "DECISIVE", "scores": {"A": 7.5, "B": 9.4}}
    gate = decide_dual_tier(
        flash_json=fooled_vote,
        pro_json=fooled_vote,
        ab_key=ab_key,
        metrics_by_id={"champ": {"silhouette_iou": 95.0}, "pancake_challenger": {"silhouette_iou": 99.5}},
        qa_by_id=qa_by_id,
        champion_id="champ",
    )
    assert gate["decision"] == "REVERT"
    assert gate["new_champion"] == "champ"


def test_cli_entrypoint_exports() -> None:
    assert callable(mv3.diff_3axis_cli)
    assert callable(v10.autolab_v10_cli)
    with pytest.raises(SystemExit) as e1:
        mv3.diff_3axis_cli(["--help"])
    assert e1.value.code == 0
    with pytest.raises(SystemExit) as e2:
        v10.autolab_v10_cli(["--help"])
    assert e2.value.code == 0


def test_real_3axis_forensic_spoof_classification_when_present() -> None:
    """Verify exact forensic spoof classification across all 15 real Drive trap benchmarks."""
    staging = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_d4_autolab_3axis_cv_diff")
    reps = sorted(staging.glob("benchmark_R*.json"))
    if not reps:
        pytest.skip("No benchmark_R*.json yet")
    latest = json.loads(reps[-1].read_text(encoding="utf-8"))
    tr = latest.get("trap_results") or {}
    for mkey in ("mw304b_mask", "mw10_dagger", "mw500_ruin"):
        assert mkey in tr
        assert tr[mkey]["pancake_025"]["spoof_type"] == "FRONT_ONLY_SPOOF_PANCAKE"
        assert tr[mkey]["pancake_025"]["front_iou"] > 0.98
        assert tr[mkey]["bloat_200"]["spoof_type"] == "FRONT_ONLY_SPOOF_BLOAT"
        assert tr[mkey]["bloat_200"]["front_iou"] > 0.98
        assert tr[mkey]["shear_yz"]["spoof_detected"] is True
        assert tr[mkey]["asymmetric_twist_yx"]["spoof_detected"] is True
        assert tr[mkey]["faithful_control"]["three_axis_pass"] is True
        assert tr[mkey]["faithful_control"]["spoof_detected"] is False


def test_real_staging_artifacts_when_present() -> None:
    """If benchmark_d4 has generated real staging artifacts, verify them strictly."""
    staging = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_d4_autolab_3axis_cv_diff")
    auto_dagger = staging / "03_v10_autopilot_runs" / "MW_10_Fantasy_Dagger" / "autopilot_v10_report.json"
    auto_ruin = staging / "03_v10_autopilot_runs" / "MW_500_Foldable_Gothic_Ruin" / "autopilot_v10_report.json"
    if not auto_dagger.is_file():
        pytest.skip("Real staging benchmark not yet executed in this test pass")

    for report_p, expect_mp4 in ((auto_dagger, True), (auto_ruin, False)):
        assert report_p.is_file()
        rep = json.loads(report_p.read_text(encoding="utf-8"))
        assert rep["overall_pass"] is True, f"{report_p.parent.name} failed: {rep.get('failures')}"
        assert Path(rep["outputs"]["p2s_3mf"]).is_file()
        assert Path(rep["outputs"]["a1m_3mf"]).is_file()
        assert Path(rep["outputs"]["p2s_plate_audit_3d"]).is_file()
        assert Path(rep["outputs"]["exploded_web_4x3"]).is_file()
        assert Path(rep["outputs"]["exploded_reel_9x16"]).is_file()
        if expect_mp4:
            assert Path(rep["outputs"]["reel_mp4"]).is_file()
            assert Path(rep["outputs"]["reel_keyframes"]).is_file()
        man_p = Path(rep["outputs"]["audit_rules_v2_manifest"])
        assert man_p.is_file()
        man = json.loads(man_p.read_text(encoding="utf-8"))
        assert man["audit_report_v2"]["verdict"] == "READY"
        vs = Path(rep["outputs"]["visual_summary_sheet"])
        assert vs.is_file()
        with Image.open(vs) as im:
            assert im.width <= 1600
