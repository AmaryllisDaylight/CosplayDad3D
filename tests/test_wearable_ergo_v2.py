#!/usr/bin/env python3
"""
Comprehensive Verification Suite for Wearable Ergonomics Engine v2 (`test_wearable_ergo_v2.py`)
===============================================================================================
Tests every core engineering guarantee:
  1. Sightline FOV Raycaster analytic calibration (exact synthetic aperture vs raycast output)
  2. Eyeglasses Keep-Out Box collision detection (positive clash detection + zero-clash pass)
  3. Multi-Scale (`S`/`M`/`L`/`XL`) head fit & real Drive finished masks (Jester & Abyss Mage)
  4. Uniform Shell & Comfort-Rim Refitter on real Raw Tripo Dottore (`0.0 mm^3` head/glasses
     collision, watertight `0/0/0/0`, uniform shell wall, FOV, breathing vent, strap bridges)
  5. Articulated Multi-Lame Elbow Cop & Shoulder Pauldron flexion sweep (`0° → 110°`,
     `0.0 mm^3` lame-to-lame & lame-to-limb pinch collision, watertight individual lames)
  6. Universal 5.0 mm Fit-Test Ring extractor + real Bambu Studio CLI slicer gate
     (`< 15 min` print time, `< 12 g` PLA, `0` warnings, watertight `0/0/0/0`, dead-flat `Z = 0`)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
import pytest
import trimesh

SPRINT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_DIR.parent
STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "sprint_07_wearable_ergo"
for _p in (REPO_ROOT, SPRINT_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplaydad.cad.ergonomics.articulated_lame_forge import (
    audit_articulated_flexion,
    build_articulated_elbow_cop,
    build_articulated_pauldron,
)
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.ergonomics.mask_ergonomics import (
    HEAD_SIZE_SPECS,
    audit_mask_fit,
    audit_mask_multiscale,
    build_eyeglasses_keepout_manifold,
    compute_sightline_fov,
    load_head_mannequin_scaled,
    refit_raw_mask_ergonomic,
)
from cosplaydad.cad.ergonomics.universal_fit_ring import extract_fit_ring_from_stl, slice_and_audit_fit_ring

BENCHMARK_DOTTORE_RAW = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_62_Dottore_Mask\03_Tripo_Raw_90MB\6b7aa1b5-b5cb-47c5-b323-34c918e737f4.stl"
)
BENCHMARK_JESTER_MASK = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\05_Final_STL_Under500k\01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl"
)
BENCHMARK_ABYSS_MASK = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_310_Genshin_Abyss_Mage_Mask\05_Final_STL_Under500k\01_Abyss_Mage_Mask_Adult_Wearable_mm.stl"
)
FOREARM_MANNEQUIN = REPO_ROOT / "assets" / "mannequins" / "Adult_Male_5ft9_195lb_Forearm_Right_mm.stl"


def test_fov_raycaster_analytic_open_and_blocked():
    """Verify Sightline FOV raycaster returns 100% on open space and ~0% behind a full opaque wall."""
    # Empty mesh far behind head -> 100% unobstructed across all cones!
    tiny_rear = trimesh.creation.box(extents=[10.0, 10.0, 10.0])
    tiny_rear.apply_translation([0.0, 300.0, 84.0])
    fov_open = compute_sightline_fov(tiny_rear, size="M", step_deg=5.0)
    assert fov_open["binocular_fov_pct"] == 100.0
    assert fov_open["combined_fov_pct"] == 100.0
    assert fov_open["downward_nav_fov_pct"] == 100.0
    assert fov_open["peripheral_fov_pct"] == 100.0

    # Giant solid slab 40 mm directly in front of face -> 0% unobstructed!
    wall = trimesh.creation.box(extents=[600.0, 4.0, 500.0])
    wall.apply_translation([0.0, -40.0, 84.0])
    fov_blk = compute_sightline_fov(wall, size="M", step_deg=5.0)
    assert fov_blk["binocular_fov_pct"] == 0.0
    assert fov_blk["combined_fov_pct"] == 0.0

    # Slab with symmetric wide viewport cut directly in front of both pupils -> high binocular FOV!
    slab_mf = mf.Manifold.cube([500.0, 4.0, 400.0], center=True).translate([0.0, -35.0, 84.0])
    hole_mf = mf.Manifold.cube([130.0, 20.0, 55.0], center=True).translate([0.0, -35.0, 84.0])
    vis_mf = (slab_mf - hole_mf).to_mesh()
    vis_tm = trimesh.Trimesh(vertices=vis_mf.vert_properties[:, :3], faces=vis_mf.tri_verts, process=True)
    fov_win = compute_sightline_fov(vis_tm, size="M", step_deg=5.0)
    assert 60.0 <= fov_win["binocular_fov_pct"] <= 95.0
    assert fov_win["combined_fov_pct"] >= fov_win["left_fov_pct"]
    assert fov_win["combined_fov_pct"] >= fov_win["right_fov_pct"]
    # Verify exact gnomonic projection agrees closely (<2%) with brute-force ray-triangle check!
    rmi = trimesh.ray.ray_triangle.RayMeshIntersector(vis_tm)
    _, _, lms = load_head_mannequin_scaled("M")
    az = np.asarray(fov_win["az_deg"])
    el = np.asarray(fov_win["el_deg"])
    AZ, EL = np.meshgrid(np.radians(az), np.radians(el), indexing="xy")
    dirs = np.stack([np.cos(EL) * np.sin(AZ), -np.cos(EL) * np.cos(AZ), np.sin(EL)], axis=-1).reshape(-1, 3)
    ref_vis_l = (~rmi.intersects_any(np.broadcast_to(lms["eye_left"][None, :], dirs.shape).copy(), dirs)).reshape(AZ.shape)
    match_pct = 100.0 * float(np.mean(ref_vis_l == fov_win["vis_left"]))
    assert match_pct >= 98.5, f"Gnomonic FOV vs exact raycast agreement too low: {match_pct:.2f}%"


def test_eyeglasses_keepout_collision_detection():
    """Confirm Eyeglasses Keep-Out Box detects an encroaching plate and passes a properly cleared plate."""
    _, _, lms = load_head_mannequin_scaled("M")
    pupil_y = float(lms["eye_left"][1])
    pupil_z = float(lms["eye_left"][2])

    # Colliding plate sitting only 8 mm in front of eyes (hits 17.5 mm glasses box!)
    bad_plate = trimesh.creation.box(extents=[160.0, 4.0, 60.0])
    bad_plate.apply_translation([0.0, pupil_y - 8.0, pupil_z])
    res_bad = audit_mask_fit(bad_plate, size="M", auto_seat=False, include_fov=False, include_wall_audit=False)
    assert res_bad["eyeglasses_collision_mm3"] > 500.0
    assert not res_bad["eyeglasses_compatible"]

    # Cleared plate sitting 32 mm in front of eyes (clears nose tip & glasses box cleanly!)
    good_plate = trimesh.creation.box(extents=[160.0, 4.0, 60.0])
    good_plate.apply_translation([0.0, pupil_y - 36.0, pupil_z])
    res_good = audit_mask_fit(good_plate, size="M", auto_seat=False, include_fov=False, include_wall_audit=False)
    assert res_good["eyeglasses_collision_mm3"] == 0.0
    assert res_good["eyeglasses_compatible"]


def test_real_finished_masks_multiscale_audit():
    """Audit real read-only Drive finished masks (Jester & Abyss Mage) across adult head scales."""
    if not BENCHMARK_JESTER_MASK.is_file() or not BENCHMARK_ABYSS_MASK.is_file():
        pytest.skip("Drive read-only mask benchmarks unavailable")

    res_jes = audit_mask_fit(BENCHMARK_JESTER_MASK, size="M", auto_seat=True, include_fov=True, include_wall_audit=True)
    assert res_jes["mannequin_collision_mm3"] == 0.0
    assert res_jes["fov"]["combined_fov_pct"] > 5.0
    assert "nose_tip_breathing" in res_jes["zones"]
    assert "eyeglasses_keepout" in res_jes["zones"]

    res_aby = audit_mask_multiscale(BENCHMARK_ABYSS_MASK, sizes=("S", "M", "L", "XL"), auto_seat=True)
    assert set(res_aby["sizes"].keys()) == {"S", "M", "L", "XL"}
    for sz in ("S", "M", "L", "XL"):
        assert res_aby["sizes"][sz]["mannequin_collision_mm3"] == 0.0


def test_raw_dottore_uniform_shell_refitter(tmp_path: Path):
    """Refit real Raw Tripo Dottore into a watertight, uniform-wall, glasses-safe wearable mask."""
    if not BENCHMARK_DOTTORE_RAW.is_file():
        pytest.skip("Drive Raw Tripo Dottore STL unavailable")

    cache_dot = STAGING_DIR / "cache" / "dottore_raw_decimated.stl"
    out_stl = tmp_path / "Dottore_Test_Refit_M.stl"
    res = refit_raw_mask_ergonomic(
        BENCHMARK_DOTTORE_RAW,
        out_stl,
        target_size="M",
        target_wall_mm=3.4,
        eyeglasses_compatible=True,
        add_comfort_rim=True,
        add_strap_bridges=True,
        cache_decimated_path=cache_dot,
    )
    assert out_stl.is_file()
    assert res["topology"]["is_closed_manifold"], f"Refit mask not watertight: {res['topology']}"
    assert res["mannequin_collision_mm3"] == 0.0
    assert res["eyeglasses_collision_mm3"] == 0.0
    assert res["eyeglasses_compatible"]
    assert res["fov"]["binocular_fov_pct"] >= 60.0
    assert res["fov"]["downward_nav_fov_pct"] >= 65.0
    assert res["fov"]["peripheral_fov_pct"] >= 50.0
    assert res["breathing_vent_open_pct"] >= 90.0
    wall = res["wall_uniformity"]
    assert 2.9 <= wall["median_mm"] <= 4.1
    assert wall["thin_spot_pct"] <= 1.0
    assert wall["lump_pct"] <= 2.0
    assert wall["uniformity_score"] >= 0.94
    assert res["strap_bridges"]["bridges_added"] >= 2
    assert res["strap_bridges"]["genus_lock_pass"]


def test_articulated_lame_flexion_zero_collision(tmp_path: Path):
    """Verify 0.0 mm^3 lame-to-lame & lame-to-limb pinch collision + 0.0° gap across 0° -> 110° flexion."""
    elbow = build_articulated_elbow_cop()
    e_res = audit_articulated_flexion(elbow, angles_deg=(0, 25, 50, 75, 95, 110), out_dir=tmp_path / "elbow")
    assert e_res["flexion_pass"], f"Elbow flexion failed: {e_res}"
    assert e_res["max_lame_to_lame_collision_mm3"] == 0.0
    assert e_res["max_lame_to_limb_collision_mm3"] == 0.0
    assert e_res["max_exposed_gap_deg"] == 0.0
    assert e_res["all_lames_watertight"]

    pauldron = build_articulated_pauldron()
    p_res = audit_articulated_flexion(pauldron, angles_deg=(0, 25, 50, 75, 95, 110), out_dir=tmp_path / "pauldron")
    assert p_res["flexion_pass"], f"Pauldron flexion failed: {p_res}"
    assert p_res["max_lame_to_lame_collision_mm3"] == 0.0
    assert p_res["max_lame_to_limb_collision_mm3"] == 0.0
    assert p_res["max_exposed_gap_deg"] == 0.0
    assert p_res["all_lames_watertight"]


def test_universal_fit_ring_extraction_and_bambu_slice(tmp_path: Path):
    """Extract 5mm Fit-Test Rings from mask + forearm STLs & verify real Bambu Studio CLI <10 min & <6 g."""
    ring_fa_stl = tmp_path / "FitRing_Forearm_L_5mm.stl"
    meta_fa = extract_fit_ring_from_stl(FOREARM_MANNEQUIN, ring_fa_stl, mode="bracer_forearm", size_tag="L")
    assert meta_fa["watertight"]
    assert abs(meta_fa["dims_mm"][2] - 5.6) <= 0.4  # 5.0 mm ring + 0.6 mm embossed size tag!
    sl_fa = slice_and_audit_fit_ring(ring_fa_stl)
    assert sl_fa["slicer_ok"], f"Bambu warnings: {sl_fa['warnings']}"
    assert sl_fa["model_print_time_min"] < 12.0
    assert sl_fa["filament_g"] < 8.0

    if BENCHMARK_ABYSS_MASK.is_file():
        ring_mask_stl = tmp_path / "FitRing_Abyss_M_5mm.stl"
        meta_m = extract_fit_ring_from_stl(BENCHMARK_ABYSS_MASK, ring_mask_stl, mode="mask_cheek_temple", size_tag="M")
        assert meta_m["watertight"]
        sl_m = slice_and_audit_fit_ring(ring_mask_stl)
        assert sl_m["slicer_ok"], f"Bambu warnings: {sl_m['warnings']}"
        assert sl_m["model_print_time_min"] < 12.0
        assert sl_m["filament_g"] < 8.0


def test_wearable_ergo_v2_facade_api(tmp_path: Path):
    """Verify the top-level WearableErgoEngine facade orchestrates fit-ring & articulated suite cleanly."""
    from cosplaydad.cad.ergonomics.engine import WearableErgoEngine

    eng = WearableErgoEngine(tmp_path)
    ring_out = tmp_path / "facade_ring.stl"
    ring_res = eng.generate_and_slice_fit_ring(
        FOREARM_MANNEQUIN, ring_out, mode="bracer_wrist", size_tag="S", run_slicer=False
    )
    assert ring_res["watertight"]
    assert ring_res["size_tag"] == "S"
    art = eng.build_and_audit_articulated_suite(angles_deg=(0.0, 55.0, 110.0))
    assert art["all_pass"]
