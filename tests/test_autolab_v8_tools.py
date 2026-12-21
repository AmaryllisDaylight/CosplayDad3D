"""Automated tests for graduated AutoLab V8 2D-to-3D tools."""

from __future__ import annotations

from pathlib import Path

import cv2
import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image

from cosplaydad.cad import parts
from cosplaydad.cad.parts import (
    ReliefExtractionConfig,
    ReliefProjectionConfig,
    build_watertight_bilateral_relief_slab,
    export_binary_stl_from_manifold,
    extract_sculpted_relief,
    project_relief_onto_chassis_stl,
)
from cosplaydad.labs.autolab import compare_interior_relief, unshuffle_and_decide


def _make_synthetic_concept(
    path: Path,
    *,
    dark_bg: bool = False,
    symmetric: bool = True,
    add_dark_interior_shadow: bool = False,
) -> Path:
    h, w = 360, 240
    bg_val = 24 if dark_bg else 250
    img = np.full((h, w, 3), bg_val, dtype=np.uint8)

    # Shield / medallion silhouette
    cx, cy = w // 2, h // 2
    pts = np.array(
        [
            [cx - 66, 40],
            [cx + (66 if symmetric else 42), 40],
            [cx + (66 if symmetric else 82), 195],
            [cx, 320],
            [cx - 66, 195],
        ],
        dtype=np.int32,
    )
    cv2.fillPoly(img, [pts], (155, 158, 162))
    # Outer raised rim & inner embossed cross/medallion
    cv2.polylines(img, [pts], True, (215, 218, 222), 7)
    cv2.circle(img, (cx, cy), 34, (220, 222, 226), 6)
    cv2.circle(img, (cx, cy), 18, (88, 92, 96), -1)
    cv2.line(img, (cx, 62), (cx, 286), (225, 228, 232), 6)
    cv2.line(img, (cx - 46, cy), (cx + 46, cy), (225, 228, 232), 6)
    if add_dark_interior_shadow:
        # Dark interior reflection/leather shadow matching background RGB — must NOT punch a Swiss-cheese hole!
        cv2.circle(img, (cx, cy + 52), 10, (bg_val + 1, bg_val + 1, bg_val + 2), -1)

    img = cv2.GaussianBlur(img, (3, 3), 0.7)
    Image.fromarray(img).save(path)
    return path


def test_v8_sdk_exports() -> None:
    assert hasattr(parts, "image_relief")
    assert hasattr(parts, "hybrid_relief_fusion")
    assert callable(parts.extract_sculpted_relief)
    assert callable(parts.project_relief_onto_chassis_stl)
    assert callable(parts.build_watertight_bilateral_relief_slab)
    assert callable(parts.render_ortho_clay_0deg)
    assert callable(compare_interior_relief)


def test_tool1_symmetric_white_and_asymmetric_dark_no_holes(tmp_path: Path) -> None:
    # 1. Symmetric white backdrop
    p_sym = _make_synthetic_concept(tmp_path / "sym_white.png", dark_bg=False, symmetric=True)
    r_sym = extract_sculpted_relief(
        p_sym,
        cfg=ReliefExtractionConfig(
            target_height_mm=160.0,
            max_grid_h=256,
            use_neural_depth=False,
            shock_iters=2,
            flat_polish_strength=0.20,
        ),
        out_diagnostic_img=tmp_path / "sym_diag.jpg",
    )
    assert r_sym["meta"]["symmetry_enforced"] is True
    assert r_sym["meta"]["mirror_iou_pct"] >= 95.0
    assert (tmp_path / "sym_diag.jpg").is_file()
    assert np.isfinite(r_sym["height_chassis_mm"]).all()
    assert r_sym["meta"]["chassis_mm_std"] > 0.1

    # 2. Asymmetric dark backdrop WITH dark interior shadow matching BG RGB (must NOT punch hole!)
    p_dark = _make_synthetic_concept(
        tmp_path / "asym_dark.png",
        dark_bg=True,
        symmetric=False,
        add_dark_interior_shadow=True,
    )
    r_dark = extract_sculpted_relief(
        p_dark,
        cfg=ReliefExtractionConfig(
            target_height_mm=160.0,
            max_grid_h=256,
            use_neural_depth=False,
            shock_iters=2,
        ),
    )
    assert r_dark["meta"]["symmetry_enforced"] is False
    # Verify border-floodfill closed the dark interior reflection cleanly (1 solid contour, 0 holes)
    fg_u8 = (r_dark["fg_mask"].astype(np.uint8)) * 255
    contours, hier = cv2.findContours(fg_u8, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    holes = [i for i in range(len(contours)) if int(hier[0][i][3]) >= 0]
    assert len(holes) == 0


def test_tool2_interior_diff_monotonic_ranking(tmp_path: Path) -> None:
    p_target = _make_synthetic_concept(tmp_path / "target.png", dark_bg=False, symmetric=True)
    im = np.asarray(Image.open(p_target).convert("RGB"))
    # Blurred copy (degraded relief)
    p_blur = tmp_path / "blurred.png"
    Image.fromarray(cv2.GaussianBlur(im, (15, 15), 4.5)).save(p_blur)
    # Flat blank silhouette copy (zero interior relief)
    p_flat = tmp_path / "flat.png"
    flat = im.copy()
    fg = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY) < 240
    flat[fg] = (155, 158, 162)
    Image.fromarray(flat).save(p_flat)

    m_exact = compare_interior_relief(p_target, p_target, out_diagnostic_img=tmp_path / "exact_diff.jpg")
    m_blur = compare_interior_relief(p_blur, p_target)
    m_flat = compare_interior_relief(p_flat, p_target)

    assert (tmp_path / "exact_diff.jpg").is_file()
    assert len(m_exact["bands"]) == 5
    assert m_exact["composite_interior_score"] > m_blur["composite_interior_score"] > m_flat["composite_interior_score"]
    assert m_exact["interior_ssim_pct"] > 90.0


def test_tool3_flat_back_slab_and_chassis_fusion_watertight(tmp_path: Path) -> None:
    p_sym = _make_synthetic_concept(tmp_path / "crest.png", dark_bg=True, symmetric=True, add_dark_interior_shadow=True)
    relief = extract_sculpted_relief(
        p_sym,
        cfg=ReliefExtractionConfig(
            target_height_mm=120.0,
            max_grid_h=220,
            use_neural_depth=False,
            standalone_depth_mm=5.0,
            chassis_relief_mm=4.0,
            shock_iters=1,
        ),
    )

    # 1. Zero-chassis flat-backed plaque (`bilateral=False`): must be 0/0/0/1 AND print-bed flat rear!
    slab_stl = tmp_path / "flat_plaque.stl"
    res_slab = build_watertight_bilateral_relief_slab(
        relief_data=relief,
        out_stl=slab_stl,
        base_half_thick_mm=3.5,
        bilateral=False,
        target_edge_mm=1.6,
        max_tris=45_000,
    )
    assert res_slab["qa"]["qa_pass"] is True
    assert res_slab["qa"]["open_edges"] == 0
    assert res_slab["qa"]["nonmanifold_edges"] == 0
    assert res_slab["qa"]["islands"] == 1
    mesh_slab = trimesh.load_mesh(str(slab_stl), force="mesh")
    back_y = mesh_slab.vertices[mesh_slab.vertex_normals[:, 1] > 0.80, 1]
    assert len(back_y) > 20
    assert float(np.std(back_y)) < 1e-4

    # 2. Chassis relief projection with linear-knee limiter & bilateral normal filter: 0/0/0/1 watertight!
    chassis_stl = tmp_path / "chassis.stl"
    box = mf.Manifold.cube([62.0, 12.0, 120.0], center=True).translate([0.0, 0.0, 60.0])
    export_binary_stl_from_manifold(box, chassis_stl, keep_largest_island=True)

    fused_stl = tmp_path / "fused.stl"
    res_proj = project_relief_onto_chassis_stl(
        chassis_stl=chassis_stl,
        relief_data=relief,
        out_stl=fused_stl,
        cfg=ReliefProjectionConfig(
            target_edge_mm=2.2,
            hero_remesh_edge_mm=1.4,
            remesh_iters=2,
            hero_remesh_iters=2,
            max_relief_to_thick_ratio=0.75,
            bilateral_normal_iters=2,
            bilateral_vertex_iters=3,
            max_tris=40_000,
        ),
    )
    assert res_proj["qa"]["qa_pass"] is True
    assert res_proj["qa"]["open_edges"] == 0
    assert res_proj["qa"]["nonmanifold_edges"] == 0
    assert res_proj["qa"]["islands"] == 1


def test_judge_unshuffle_defect_key_fallback() -> None:
    ab_key = {"options": {"A": "R02", "B": "R01"}}
    verdict = unshuffle_and_decide(
        judge_json={
            "winner": "A",
            "margin": "clear",
            "scores": {"A": 8.4, "B": 7.7},
            "top_3_defects_of_winner_vs_target": ["d1", "d2", "d3"],
        },
        ab_key=ab_key,
        metrics_by_id={"R01": {"silhouette_iou": 95.0}, "R02": {"silhouette_iou": 95.8}},
        qa_by_id={"R01": {"qa_pass": True}, "R02": {"qa_pass": True}},
        champion_id="R01",
    )
    assert verdict["decision"] == "KEEP"
    assert verdict["new_champion"] == "R02"
    assert verdict["top_3_defects"] == ["d1", "d2", "d3"]


def test_promoted_gothic_dagger_v8_chassis_manifold() -> None:
    from models.autolab_v4.build_gothic_reliquary_dagger_v8 import (
        build_true3d_gothic_dagger_chassis,
    )

    m = build_true3d_gothic_dagger_chassis()
    bb = m.bounding_box()
    dims = [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]]
    assert 170.0 <= dims[0] <= 178.0
    assert 30.0 <= dims[1] <= 42.0
    assert 456.0 <= dims[2] <= 464.0
    assert m.volume() > 150_000.0

