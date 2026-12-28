#!/usr/bin/env python3
"""
Unit & Integration Test Suite for FDM Presupport Engine v1 (`test_fdm_presupport_engine.py`)
============================================================================================
Validates:
  1. Step 1 Tilt Optimizer (`optimize_mini_tilt`): backward tilt selection, front keep-out
     zone rotation & front overhang elimination.
  2. Step 2 Overhang & Island Detector (`detect_overhang_islands`): local Z-minima floating
     islands, steep overhangs (>45 deg), zero keep-out contacts, and clean split-kit flagging
     when an inescapable front floating island sits strictly inside the face keep-out zone.
  3. Step 3 Support Tree Router (`build_fdm_presupports`): base pads at Z=0 (3.0-5.0 mm x 0.6 mm),
     tapered trunks (1.6-2.4 mm), branching arms (1.1-1.5 mm), max angle <= 42 deg, micro-neck
     breakaway nubs (0.45-0.60 mm tip), optional Z-gap mode (0.08-0.12 mm), and diagonal
     cross-bracing on tall slender trunks (>18 mm).
  4. Step 4 Dual-Output Packer, Watertight 0/0/0/1 QA, Standard Bambu Preset (`0.20mm Standard @BBL P2S`),
     GrimDad IP & VelvetCaliper firewall cleanliness, Contact-Map PNG diagnostics, AND real
     Bambu Studio CLI zero-floating verification across all 3 benchmark miniatures!
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import manifold3d as mf
import numpy as np
import pytest

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from benchmark_presupport import (
    STAGING_DIR,
    _check_3mf_integrity,
    _check_firewall_clean,
    build_mini_dual_weapon_scout,
    build_mini_lantern_warden_hero,
    build_mini_swamp_horror,
)
from fdm_presupport_forge import (
    KeepOutZone,
    NozzleSpec,
    PresupportConfig,
    build_fdm_presupports,
    detect_overhang_islands,
    manifold_to_trimesh,
    optimize_mini_tilt,
    presupport_miniature,
    safe_audit_3mf_bambu,
    safe_audit_stl_bambu,
)


def test_nozzle_specs_and_firewall():
    n02 = NozzleSpec.for_nozzle(0.2)
    n04 = NozzleSpec.for_nozzle(0.4)
    assert n02.nozzle_mm == 0.2
    assert n02.bambu_standard_preset == "0.20mm Standard @BBL P2S"
    assert n02.max_volumetric_speed_mm3s <= 2.0
    assert n04.nozzle_mm == 0.4
    assert _check_firewall_clean(n02.notes + " " + n04.notes) == []


def test_tilt_optimizer_eliminates_front_jaw_overhang():
    mini = build_mini_swamp_horror()
    cfg = PresupportConfig(verify_bambu=False)
    tilt = optimize_mini_tilt(mini, config=cfg)

    assert len(tilt.candidates) == len(cfg.tilt_candidates_deg)
    assert tilt.optimal_tilt_deg in (30.0, 35.0, 40.0, 45.0), (
        f"Expected backward tilt 30-45 deg for hunched jaw mini, got {tilt.optimal_tilt_deg}"
    )
    assert tilt.front_overhang_after_mm2 <= tilt.front_overhang_before_mm2
    bb = tilt.tilted_manifold.bounding_box()
    assert abs(float(bb[2])) < 1e-3, "Tilted mini must be grounded at Z=0"


def test_inescapable_front_island_flags_split_kit_and_places_zero_keepout_contacts():
    """
    Construct a synthetic mini with an isolated floating chin/medallion spike
    strictly inside an explicit front keep-out zone at 0 deg tilt:
    detector MUST flag `split_kit_recommended=True` AND place ZERO contacts inside keep-out!
    """
    base = mf.Manifold.cylinder(2.5, 12.0, 12.0, 28)
    pillar = mf.Manifold.cylinder(26.0, 3.0, 3.0, 20).translate([0.0, 0.0, 2.0])
    # Hanging spike protruding straight toward -Y (front) at Z=16..24, dropping down to Z=13.5!
    arm = mf.Manifold.cube([3.0, 9.0, 2.5], True).translate([0.0, -4.5, 22.0])
    spike = mf.Manifold.cylinder(7.0, 1.4, 1.4, 16).translate([0.0, -8.0, 14.5])
    mini = base + pillar + arm + spike

    # Explicit keep-out box fully enclosing the front hanging spike
    ko = KeepOutZone(
        name="strict_front_medallion_keepout",
        center=(0.0, -8.0, 18.0),
        axes=((1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0)),
        half_extents=(4.0, 4.0, 6.0),
    )
    cfg = PresupportConfig(tilt_candidates_deg=(0.0,), verify_bambu=False, add_base_cradle=False)
    tilt = optimize_mini_tilt(mini, config=cfg, keepout_zones=[ko])
    det = detect_overhang_islands(
        tilt.tilted_manifold, tilt.tilted_trimesh, tilt.keepout_zones, config=cfg, tilt_deg=0.0
    )

    assert det.split_kit_recommended is True
    assert len(det.inescapable_front_islands) >= 1
    tree = build_fdm_presupports(tilt.tilted_manifold, tilt.tilted_trimesh, det.contacts, tilt.keepout_zones, config=cfg)
    assert tree.contacts_in_keepout == 0
    assert tree.tree_segments_in_keepout == 0


def test_tree_geometry_specs_z_gap_mode_and_bracing():
    """Verify both micro_neck and z_gap modes, pad/trunk/branch radii, <=42 deg angles, and >18 mm bracing."""
    mini = build_mini_lantern_warden_hero()
    cfg_neck = PresupportConfig(contact_mode="micro_neck", verify_bambu=False)
    tilt = optimize_mini_tilt(mini, config=cfg_neck)
    det = detect_overhang_islands(
        tilt.tilted_manifold, tilt.tilted_trimesh, tilt.keepout_zones, config=cfg_neck, tilt_deg=tilt.optimal_tilt_deg
    )
    assert det.island_count >= 2, "Lantern Warden must detect >= 2 real floating islands (lantern + sword/cape)"

    tree = build_fdm_presupports(tilt.tilted_manifold, tilt.tilted_trimesh, det.contacts, tilt.keepout_zones, config=cfg_neck)
    assert tree.contacts_in_keepout == 0
    assert tree.tree_segments_in_keepout == 0
    assert tree.max_tree_angle_deg <= 42.0, f"Tree exceeded 42 deg overhang limit: {tree.max_tree_angle_deg}"
    assert tree.support_mass_ratio < 0.35, f"Support mass ratio too high: {tree.support_mass_ratio}"

    # Verify build-plate pads sit at Z=0 with diameter in [3.0, 5.0] mm and thickness 0.6 mm
    pads = [s for s in tree.segments if s.kind == "pad"]
    assert len(pads) >= 2
    for p in pads:
        assert abs(p.p0[2]) < 1e-6
        assert abs((p.p1[2] - p.p0[2]) - cfg_neck.pad_height_mm) < 1e-3
        assert 3.0 <= (2.0 * p.r0) <= 5.05

    # Verify tall trunks (>18 mm) are braced
    for tid in tree.tall_trunk_ids:
        assert tid in tree.braced_trunk_ids, f"Tall trunk {tid} (>18 mm) is unbraced!"

    # Also test optional z_gap mode (0.10 mm gap)
    cfg_gap = PresupportConfig(contact_mode="z_gap", z_gap_mm=0.10, verify_bambu=False)
    tree_gap = build_fdm_presupports(tilt.tilted_manifold, tilt.tilted_trimesh, det.contacts, tilt.keepout_zones, config=cfg_gap)
    assert tree_gap.contacts_in_keepout == 0
    assert tree_gap.max_tree_angle_deg <= 42.0
    assert tree_gap.support_manifold.num_tri() > 0


@pytest.mark.parametrize(
    "mini_name,builder_fn",
    [
        ("lantern_warden_hero", build_mini_lantern_warden_hero),
        ("swamp_horror", build_mini_swamp_horror),
        ("dual_weapon_scout", build_mini_dual_weapon_scout),
    ],
)
def test_benchmark_minis_end_to_end_real_bambu_cli(mini_name: str, builder_fn, tmp_path: Path):
    """
    End-to-end ground-truth verification on all 3 procedural miniatures:
      1. Unsupported STL FAILS real Bambu Studio CLI (floating regions!).
      2. Presupported .3mf (supports OFF, standard P2S preset) PASSES real Bambu CLI (0 warnings!).
      3. Zero contacts & zero branches in front/face keep-out zone.
      4. Watertight 0/0/0/1 topology on both unsupported & presupported meshes.
      5. Support mass ratio < 35%, max tree angle <= 42 deg, contact-map PNG & JSON present.
    """
    # Reuse staging artifacts if already generated by benchmark_presupport.py in this run,
    # otherwise generate cleanly inside tmp_path.
    staged_dir = STAGING_DIR / mini_name
    staged_3mf = staged_dir / f"{mini_name}_presupported.3mf"
    staged_unsup = staged_dir / f"{mini_name}_unsupported.stl"
    staged_rep = staged_dir / f"{mini_name}_presupport_report.json"

    if staged_3mf.exists() and staged_unsup.exists() and staged_rep.exists():
        rep = json.loads(staged_rep.read_text(encoding="utf-8"))
        unsup_stl = staged_unsup
        presup_3mf = staged_3mf
        png_path = Path(rep["outputs"]["contact_map_png"])
        # Re-verify real Bambu Studio CLI live on the shipped artifacts!
        unsup_warn = safe_audit_stl_bambu(unsup_stl, label=f"t_{mini_name}_u", timeout=45, retries=2)
        assert unsup_warn and not unsup_warn.startswith("SLICER_TIMEOUT"), f"{mini_name} unsupported STL should fail Bambu CLI!"
        bambu_res = safe_audit_3mf_bambu(presup_3mf, plate=1, timeout=45, retries=2)
        assert bambu_res["ok"], f"{mini_name} presupported .3mf failed Bambu CLI: {bambu_res}"
    else:
        mini = builder_fn()
        res = presupport_miniature(mini, name=mini_name, out_dir=tmp_path / mini_name, config=PresupportConfig())
        assert res.unsupported_stl is not None and res.presupported_3mf is not None
        assert res.report_json is not None and res.contact_map_png is not None
        unsup_warn = safe_audit_stl_bambu(res.unsupported_stl, label=f"t_{mini_name}_u", timeout=45, retries=2)
        assert unsup_warn and not unsup_warn.startswith("SLICER_TIMEOUT"), f"{mini_name} unsupported STL should fail Bambu CLI!"
        assert res.bambu_presupported_ok, f"{mini_name} failed Bambu CLI: {res.bambu_presupported_warnings}"
        presup_3mf = res.presupported_3mf
        png_path = res.contact_map_png
        rep = json.loads(res.report_json.read_text(encoding="utf-8"))

    # Common strict assertions
    assert rep["contacts_in_keepout"] == 0
    assert rep["tree_segments_in_keepout"] == 0
    assert rep["max_tree_angle_deg"] <= 42.0
    assert rep["support_mass_ratio"] < 0.35
    assert rep["bambu_presupported_ok"] is True

    wt_p = rep["watertight_presupported"]
    wt_u = rep["watertight_unsupported"]
    for wt in (wt_p, wt_u):
        assert wt["is_closed_manifold"] is True
        assert wt["open_edges"] == 0
        assert wt["nonmanifold_edges"] == 0
        assert wt["degenerate_tris"] == 0
        assert wt["islands"] == 1

    tmf_ok, tmf_issues = _check_3mf_integrity(presup_3mf)
    assert tmf_ok, f"3MF integrity failed: {tmf_issues}"
    assert png_path.exists() and png_path.stat().st_size > 20_000
    assert _check_firewall_clean(json.dumps(rep)) == []


def test_configurable_front_vector_and_04mm_cli(tmp_path: Path):
    """Verify arbitrary front vector (+X) orientation independence & CLI execution on 0.4 mm profile."""
    from cosplaydad.cad.stl_io import export_watertight_stl
    from fdm_presupport_forge import main as forge_main

    # Rotate Swamp Horror by +90 deg around Z so its front now faces +X instead of -Y!
    mini_rot = build_mini_swamp_horror().rotate([0.0, 0.0, 90.0])
    in_stl = tmp_path / "swamp_plus_x.stl"
    export_watertight_stl(mini_rot, in_stl, keep_largest_island=True, ground_z=True, center_xy=True)

    out_dir = tmp_path / "cli_out"
    rc = forge_main([str(in_stl), "-o", str(out_dir), "--nozzle", "0.4", "--front", "1,0,0", "--no-bambu"])
    assert rc == 0
    rep = json.loads((out_dir / "swamp_plus_x_presupport_report.json").read_text(encoding="utf-8"))
    assert rep["optimal_tilt_deg"] in (30.0, 35.0, 40.0, 45.0)
    assert rep["contacts_in_keepout"] == 0
    assert rep["tree_segments_in_keepout"] == 0
    assert rep["max_tree_angle_deg"] <= 42.0
    assert rep["nozzle_spec"]["nozzle_mm"] == 0.4
    assert Path(rep["outputs"]["unsupported_stl"]).exists()
    assert Path(rep["outputs"]["presupported_3mf"]).exists()
    assert Path(rep["outputs"]["contact_map_png"]).exists()

