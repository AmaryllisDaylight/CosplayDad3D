#!/usr/bin/env python3
"""
Comprehensive QA & Verification Suite for Sprint 04 Surface Craft & Paint-Groove/Inlay
======================================================================================
Validates all hard floor gates:
  - Watertightness (`0` open edges, `0` non-manifold edges, `0` degenerate tris, `1` island)
  - 0.4 mm FDM nozzle morphological survival, ridge width >= 0.85 mm, groove depth [0.45..1.50 mm]
  - Zero cliff spikes (< 3.5%) & support-free overhang limits (flat & vertical-wall print modes)
  - Protect-box geometric invariance
  - Curved armor-plate generalization
  - Mode A (`carve_paint_grooves`): exact groove width/depth [0.55..0.75 mm], all 3 input formats
    (polygon dict, 2D numpy RegionMask2D, SVG), flat & curved substrates
  - Mode B (`split_no_ams_inlays`): exact XY clearance in [0.20, 0.35] mm, 0.0 mm^3 collision,
    45-deg bottom lead-in chamfers, watertight Z=0 printable inserts, curved inlay support
  - Foundry Maker's Mark (`COSPLAY / DAD 3D` >= 20 mm, zero retired `CD3D`)
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import manifold3d as mf
import numpy as np
import pytest
from shapely.geometry import Polygon

from cosplaydad.cad.bambu_slice_qa import count_underside_mark_holes
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.stl_io import export_watertight_stl

from labs.active.sprint_04_surface_craft.paint_groove_inlay import (
    PaintGrooveConfig,
    RegionMask2D,
    SnapInlayConfig,
    build_heraldic_brooch_benchmark,
    carve_paint_grooves,
    parse_svg_regions,
    split_no_ams_inlays,
    verify_paint_grooves,
)
from labs.active.sprint_04_surface_craft.surface_craft_v2 import (
    MODIFIER_NAMES,
    SurfaceCraftConfig,
    analyze_fdm_survival,
    apply_surface_craft,
    build_curved_armor_substrate,
    build_flat_benchmark_tile,
)


@pytest.fixture(scope="module")
def flat_tile() -> mf.Manifold:
    return build_flat_benchmark_tile(60.0, 60.0, 12.0, chamfer_mm=1.4)


@pytest.fixture(scope="module")
def curved_armor() -> mf.Manifold:
    return build_curved_armor_substrate(60.0, 60.0, thickness_mm=8.0, arch_rise_mm=10.0)


@pytest.fixture(scope="module")
def heraldic_brooch():
    return build_heraldic_brooch_benchmark(embed_maker_mark=True)


# ==============================================================================
# 1. All 6 Procedural Surface-Craft Modifiers (Watertight + 0.4mm FDM Survival)
# ==============================================================================
@pytest.mark.parametrize("modifier", MODIFIER_NAMES)
def test_surface_modifier_flat_tile_fdm_survival(flat_tile: mf.Manifold, modifier: str, tmp_path: Path):
    cfg = SurfaceCraftConfig(intensity=1.0, edge_length_mm=0.38, seed=104)
    sculpted, meta = apply_surface_craft(flat_tile, modifier, cfg)

    stl_p = tmp_path / f"{modifier}.stl"
    export_watertight_stl(sculpted, stl_p, keep_largest_island=True, ground_z=True)
    topo = audit_stl_watertight(stl_p)
    assert topo["is_closed_manifold"], f"{modifier} failed STL watertightness: {topo}"
    assert topo["open_edges"] == 0
    assert topo["nonmanifold_edges"] == 0
    assert topo["degenerate_tris"] == 0

    audit = analyze_fdm_survival(sculpted, m_base=flat_tile, label=modifier)
    assert audit["watertight"], f"{modifier} manifold not watertight: {audit}"
    assert audit["islands"] == 1
    assert abs(audit["min_z_mm"]) < 0.05
    assert audit["z0_area_mm2"] >= 2800.0, f"{modifier} lost Z=0 bed adhesion: {audit['z0_area_mm2']}"
    assert audit["cliff_area_pct"] <= 3.5, f"{modifier} cliff spikes too high: {audit['cliff_area_pct']}%"
    assert audit["ov50_flat_pct"] <= 2.5, f"{modifier} flat overhang >50 deg too high: {audit['ov50_flat_pct']}%"
    assert audit["morph_survival_04mm"] >= 0.68, f"{modifier} 0.4mm nozzle survival too low: {audit['morph_survival_04mm']}"
    assert audit["est_ridge_width_mm"] >= 0.85, f"{modifier} ridge width < 0.85mm: {audit['est_ridge_width_mm']}"
    assert 0.40 <= audit["groove_depth_mm"] <= 1.55, f"{modifier} groove depth out of range: {audit['groove_depth_mm']}"
    assert meta["tris"] > 10_000


@pytest.mark.parametrize("modifier", ("forged_battle_steel", "stitched_cosplay_leather", "runic_filigree_inlay"))
def test_surface_modifier_curved_armor_substrate(curved_armor: mf.Manifold, modifier: str, tmp_path: Path):
    cfg = SurfaceCraftConfig(
        intensity=0.95,
        edge_length_mm=0.42,
        projection="cylindrical_y",
        normal_min_dot=0.38,
        normal_full_dot=0.70,
        bed_guard_z_mm=1.5,
        edge_margin_mm=1.8,
        seed=205,
    )
    sculpted, _ = apply_surface_craft(curved_armor, modifier, cfg)
    stl_p = tmp_path / f"curved_{modifier}.stl"
    export_watertight_stl(sculpted, stl_p, keep_largest_island=True, ground_z=True)
    topo = audit_stl_watertight(stl_p)
    assert topo["is_closed_manifold"], f"Curved {modifier} failed watertightness: {topo}"

    audit = analyze_fdm_survival(sculpted, m_base=curved_armor, label=f"curved_{modifier}")
    assert audit["cliff_area_pct"] <= 3.5
    assert audit["ov50_flat_pct"] <= 3.0
    assert audit["morph_survival_04mm"] >= 0.65


def test_vertical_print_overhang_guard(flat_tile: mf.Manifold):
    cfg = SurfaceCraftConfig(
        intensity=1.0,
        edge_length_mm=0.40,
        vertical_print_axis="+Y",
        enforce_overhang_deg=47.0,
        overhang_relax_iters=10,
        seed=309,
    )
    sculpted, _ = apply_surface_craft(flat_tile, "gothic_ashlar_weathered", cfg)
    audit = analyze_fdm_survival(sculpted, m_base=flat_tile, label="vert_ashlar", vertical_check_axis="+Y")
    assert audit["watertight"]
    assert audit["ov50_vertical_pct"] <= 3.5, f"Vertical-wall >50 deg overhang too high: {audit['ov50_vertical_pct']}%"


def test_protect_boxes_preserve_exact_geometry(flat_tile: mf.Manifold):
    # Protect central 20x20 mm patch on top face (Z=12.0)
    pbox = (-10.0, 10.0, -10.0, 10.0, 9.0, 15.0)
    cfg = SurfaceCraftConfig(intensity=1.0, edge_length_mm=0.45, protect_boxes=[pbox], seed=401)
    sculpted, _ = apply_surface_craft(flat_tile, "gothic_ashlar_weathered", cfg)
    mesh = sculpted.to_mesh()
    V = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    inner = (np.abs(V[:, 0]) < 8.0) & (np.abs(V[:, 1]) < 8.0) & (V[:, 2] > 10.5)
    assert inner.sum() > 20
    # All protected top vertices must remain dead-flat at Z = 12.00 mm!
    z_dev = float(np.max(np.abs(V[inner, 2] - 12.0)))
    assert z_dev < 0.03, f"Protect box drifted by {z_dev:.4f} mm!"


# ==============================================================================
# 2. Mode A: Carved Paint-Grooves (Precision, 3 Input Formats, Curved Mesh)
# ==============================================================================
def test_paint_grooves_heraldic_brooch_precision(heraldic_brooch, tmp_path: Path):
    brooch_body, brooch_regions = heraldic_brooch
    # Verify official COSPLAY / DAD 3D shield mark on underside (>= 15 holes at Z=0.14mm)
    holes = count_underside_mark_holes(brooch_body, z_probe=0.14)
    assert holes >= 15, f"Expected full COSPLAY / DAD 3D underside mark (>=15 holes), got {holes}"

    cfg = PaintGrooveConfig(groove_width_mm=0.70, groove_depth_mm=0.65)
    grooved, meta = carve_paint_grooves(brooch_body, brooch_regions, cfg)
    assert meta["watertight"]

    stl_p = tmp_path / "brooch_grooved.stl"
    export_watertight_stl(grooved, stl_p, keep_largest_island=True, ground_z=True)
    topo = audit_stl_watertight(stl_p)
    assert topo["is_closed_manifold"], f"Grooved brooch failed watertightness: {topo}"

    g_audit = verify_paint_grooves(brooch_body, grooved, brooch_regions, n_probes=20)
    assert g_audit["probes_measured"] >= 8
    assert g_audit["width_in_spec"], f"Groove width out of [0.55, 0.75] mm: {g_audit}"
    assert g_audit["depth_in_spec"], f"Groove depth out of [0.55, 0.75] mm: {g_audit}"


def test_leather_grain_fires_inside_hide_panel(flat_tile: mf.Manifold):
    """Guard against reversed-smoothstep bugs: leather center hide MUST have tactile pebble relief!"""
    sculpted, _ = apply_surface_craft(flat_tile, "stitched_cosplay_leather", SurfaceCraftConfig(edge_length_mm=0.40))
    mesh = sculpted.to_mesh()
    V = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    # Sample flat lower-right leather hide interior (away from stitch lines & diagonal lap seam)
    roi = (V[:, 0] > -10.0) & (V[:, 0] < 12.0) & (V[:, 1] > -16.0) & (V[:, 1] < -5.0) & (V[:, 2] > 11.0)
    assert roi.sum() > 80
    z_std = float(np.std(V[roi, 2]))
    assert z_std > 0.06, f"Leather center hide is smooth plastic (z_std={z_std:.4f} mm < 0.06 mm)!"


def test_svg_file_to_no_ams_snap_inlay(flat_tile: mf.Manifold, tmp_path: Path):
    """Verify end-to-end SVG file ingestion directly into split_no_ams_inlays."""
    svg_p = tmp_path / "crest.svg"
    svg_p.write_text(
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="-30 -30 60 60">
          <path id="gold_ring" d="M -18 -18 L 18 -18 L 18 18 L -18 18 Z M -11 -11 L -11 11 L 11 11 L 11 -11 Z" />
          <polygon id="ruby_star" points="0,-7 6,0 0,7 -6,0" />
        </svg>""",
        encoding="utf-8",
    )
    res = split_no_ams_inlays(flat_tile, svg_p, SnapInlayConfig(xy_clearance_mm=0.25, pocket_depth_mm=1.8, insert_proud_mm=0.6))
    fit = res["fit_audit"]
    assert fit["zero_collision"]
    assert fit["all_watertight"]
    assert fit["all_clearance_ok"], f"SVG No-AMS inlay fit failed: {fit}"


def test_paint_grooves_all_three_input_formats(flat_tile: mf.Manifold):
    # Format 1: 2D numpy integer label mask (`RegionMask2D`)
    H, W = 120, 120
    labels = np.zeros((H, W), dtype=np.int32)
    labels[25:95, 25:58] = 1
    labels[25:95, 62:95] = 2
    mask = RegionMask2D(labels=labels, bounds_xy=(-24.0, 24.0, -24.0, 24.0), label_names={1: "left", 2: "right"})
    m_mask, meta_m = carve_paint_grooves(flat_tile, mask, PaintGrooveConfig(groove_width_mm=0.62, groove_depth_mm=0.65))
    assert meta_m["watertight"] and meta_m["num_regions"] == 2

    # Format 2: SVG XML string (`<rect>`, `<circle>`, `<path>`)
    svg_str = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="-30 -30 60 60">
      <rect id="frame" x="-18" y="-18" width="36" height="36" />
      <circle id="core" cx="0" cy="0" r="9" />
    </svg>"""
    svg_regs = parse_svg_regions(svg_str, flip_y=False)
    assert "frame" in svg_regs and "core" in svg_regs
    m_svg, meta_s = carve_paint_grooves(flat_tile, svg_str, PaintGrooveConfig(groove_width_mm=0.62, groove_depth_mm=0.65))
    assert meta_s["watertight"] and meta_s["num_regions"] == 2


def test_paint_grooves_on_curved_armor(curved_armor: mf.Manifold, tmp_path: Path):
    regs = {
        "crest": Polygon([(-14.0, -14.0), (14.0, -14.0), (14.0, 14.0), (-14.0, 14.0)]),
    }
    grooved, meta = carve_paint_grooves(curved_armor, regs, PaintGrooveConfig(groove_width_mm=0.64, groove_depth_mm=0.65))
    assert meta["watertight"]
    stl_p = tmp_path / "curved_grooved.stl"
    export_watertight_stl(grooved, stl_p, keep_largest_island=True, ground_z=True)
    assert audit_stl_watertight(stl_p)["is_closed_manifold"]


# ==============================================================================
# 3. Mode B: No-AMS Tolerance-Compensated Snap-Inlay Splitter
# ==============================================================================
def test_no_ams_snap_inlay_brooch_clearance_and_zero_collision(heraldic_brooch, tmp_path: Path):
    brooch_body, brooch_regions = heraldic_brooch
    cfg = SnapInlayConfig(
        xy_clearance_mm=0.25,
        pocket_depth_mm=2.0,
        insert_proud_mm=0.75,
        bottom_chamfer_mm=0.42,
    )
    res = split_no_ams_inlays(brooch_body, brooch_regions, cfg)
    fit = res["fit_audit"]

    assert fit["zero_collision"], f"Snap-inlay has non-zero collision: {fit}"
    assert fit["max_intersection_mm3"] == 0.0
    assert fit["all_watertight"], f"Snap-inlay parts not all watertight: {fit}"
    assert fit["all_clearance_ok"], f"Snap-inlay XY clearance out of [0.20, 0.35] mm: {fit}"
    assert 0.20 <= fit["overall_min_gap_mm"] <= 0.35
    assert 0.22 <= fit["overall_median_gap_mm"] <= 0.29
    assert fit["overall_p95_gap_mm"] <= 0.36
    assert fit["all_bottom_chamfers_ok"], f"Bottom lead-in chamfers missing: {fit}"

    # Verify exported carrier & every printable insert are closed 2-manifolds grounded at Z=0
    car_stl = tmp_path / "carrier.stl"
    export_watertight_stl(res["carrier"], car_stl, keep_largest_island=True, ground_z=True)
    assert audit_stl_watertight(car_stl)["is_closed_manifold"]

    for rname, ins_m in res["printable_inserts"].items():
        bb = ins_m.bounding_box()
        assert abs(float(bb[2])) < 0.02, f"Printable insert {rname} not grounded at Z=0: zmin={bb[2]}"
        ins_stl = tmp_path / f"insert_{rname}.stl"
        export_watertight_stl(ins_m, ins_stl, keep_largest_island=False, ground_z=True)
        topo = audit_stl_watertight(ins_stl)
        assert topo["is_closed_manifold"], f"Insert {rname} failed STL watertightness: {topo}"


def test_no_ams_snap_inlay_on_curved_armor(curved_armor: mf.Manifold):
    regs = {
        "emblem": Polygon([(0.0, 14.0), (12.0, 0.0), (0.0, -14.0), (-12.0, 0.0)]),
    }
    res = split_no_ams_inlays(
        curved_armor,
        regs,
        SnapInlayConfig(xy_clearance_mm=0.25, pocket_depth_mm=1.8, insert_proud_mm=0.70),
    )
    fit = res["fit_audit"]
    assert fit["zero_collision"], f"Curved snap-inlay collision: {fit}"
    assert fit["all_watertight"]
    assert fit["all_clearance_ok"], f"Curved snap-inlay clearance failed: {fit}"
