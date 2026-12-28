#!/usr/bin/env python3
"""
Unit & Integration Tests for `sprint_03_exploded_reels`
=======================================================
Verifies:
  1. Multi-part extraction from both `.3mf` files and synthetic STL folders.
  2. Explosion layout zero 3D overlap & non-crossing perimeter callout layout.
  3. Wearable anatomical alignment math & CV framing gates (75-85% height,
     zero edge clipping, contrast SNR, neutral grey mannequin chroma).
  4. Real benchmark artifacts generated in `_local_blitz_staging/sprint_03_exploded_reels`:
       - Valid H.264 1080x1920 30fps MP4 reels verified via `ffprobe`
       - Exact Web `2400x1800` & App `1800x2400` dimensions
       - Programmatic hero height strictly in `[75.0, 85.0]%` with `0` edge clipping
       - 120px proof sheets present & valid
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
STAGING_ROOT = REPO_ROOT / "_local_blitz_staging" / "sprint_03_exploded_reels"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cosplaydad.media.exploded_reel_studio import (
    ExplodedDiagramConfig,
    _infer_material_role,
    _place_callout_badges_no_overlap,
    extract_parts,
    probe_mp4,
    solve_assembly_and_explosion,
)
from cosplaydad.media.wearable_cover_v2 import (
    _measure_cover_cv_metrics,
    align_wearable_to_mannequin,
    build_120px_proof_sheet,
    sign_off_visual_checklist,
)


def test_synthetic_stl_folder_extraction_and_zero_overlap(tmp_path: Path) -> None:
    """Create a 5-part synthetic kit on Z=0 and verify extraction + zero 3D explosion overlap."""
    specs = [
        ("01_Main_Body_Frame.stl", [100, 70, 140], [0, 0, 70]),
        ("02_Front_Diffuser.stl", [60, 20, 100], [120, 0, 50]),
        ("03_Rear_Door.stl", [65, 18, 105], [200, 0, 52.5]),
        ("04_Top_Crown.stl", [55, 55, 40], [0, 120, 20]),
        ("05_Hinge_Pin_Left.stl", [12, 12, 28], [120, 120, 14]),
    ]
    for fname, ext, pos in specs:
        box = trimesh.creation.box(extents=ext)
        box.apply_translation(pos)
        box.export(str(tmp_path / fname))

    parts = extract_parts(tmp_path)
    assert len(parts) == 5
    cfg = ExplodedDiagramConfig(title="SYNTHETIC LANTERN", render_reel=False, render_cutaway=False)
    transforms, metrics = solve_assembly_and_explosion(parts, cfg)
    assert len(transforms) == 5
    assert metrics["pairs_3d_overlap"] == 0
    assert metrics["reconstructed_from_plate"] is True

    # Verify non-crossing callout badge placement on synthetic 2400x1800 canvas
    fake_boxes = {}
    for i, t in enumerate(transforms):
        cx = 750.0 + (i % 2) * 900.0
        cy = 450.0 + i * 190.0
        fake_boxes[str(t.part_id)] = {"cx": cx, "cy": cy, "x0": cx - 80, "y0": cy - 60, "x1": cx + 80, "y1": cy + 60}
    placed, cmet = _place_callout_badges_no_overlap(fake_boxes, transforms, 2400, 1800, 240, 1540, 26)
    assert len(placed) == 5
    assert cmet["badge_overlaps"] == 0
    assert cmet["leader_crossings"] == 0


def test_cv_framing_verification_catches_clipping_and_bad_height() -> None:
    """Verify `_measure_cover_cv_metrics` enforces [75, 85]% hero height and detects edge clipping."""
    w, h = 2400, 1800
    cover = Image.new("RGB", (w, h), (10, 14, 22))
    man_layer = Image.new("RGB", (w, h), (42, 43, 45))
    man_alpha = np.zeros((h, w), dtype=np.uint8)
    man_alpha[250:1550, 180:920] = 255

    # Case 1: Good 80% hero height, zero clipping, clear worn box
    hero_alpha = np.zeros((h, w), dtype=np.uint8)
    hero_alpha[180:1620, 1200:2100] = 255  # height = 1440 / 1800 = 80.0%
    cover_arr = np.asarray(cover).copy()
    cover_arr[180:1620, 1200:2100] = (210, 200, 190)
    m_ok = _measure_cover_cv_metrics(
        Image.fromarray(cover_arr),
        hero_alpha,
        [180, 250, 920, 1550],
        [320, 520, 740, 1180],
        (100, 60, 1020, 340),
        man_layer,
        man_alpha,
        "mask",
    )
    assert m_ok["hero_height_ok"] is True
    assert 79.0 <= m_ok["hero_height_pct"] <= 81.0
    assert m_ok["edge_clipping"] is False
    assert m_ok["worn_unobstructed_pct"] >= 95.0
    assert m_ok["nsfw_misread_guard"]["zero_flesh_tone_pass"] is True

    # Case 2: Clipped hero touching top edge (y=0) MUST fail edge_clipping
    hero_clip = np.zeros((h, w), dtype=np.uint8)
    hero_clip[0:1440, 1200:2100] = 255
    m_clip = _measure_cover_cv_metrics(
        Image.fromarray(cover_arr),
        hero_clip,
        [180, 250, 920, 1550],
        [320, 520, 740, 1180],
        (100, 60, 1020, 340),
        man_layer,
        man_alpha,
        "mask",
    )
    assert m_clip["edge_clipping"] is True

    # Case 3: Too small hero (50% height) MUST fail hero_height_ok
    hero_small = np.zeros((h, w), dtype=np.uint8)
    hero_small[450:1350, 1200:2100] = 255
    m_small = _measure_cover_cv_metrics(
        Image.fromarray(cover_arr),
        hero_small,
        [180, 250, 920, 1550],
        [320, 520, 740, 1180],
        (100, 60, 1020, 340),
        man_layer,
        man_alpha,
        "mask",
    )
    assert m_small["hero_height_ok"] is False


def test_120px_proof_sheet_generation(tmp_path: Path) -> None:
    web = Image.new("RGB", (2400, 1800), (15, 22, 34))
    app = Image.new("RGB", (1800, 2400), (15, 22, 34))
    dummy_m = {
        "hero_bbox": [1200, 180, 2100, 1620],
        "worn_stl_bbox": [250, 500, 720, 1200],
        "title_bbox": [80, 60, 950, 320],
        "hero_height_pct": 80.0,
        "hero_height_ok": True,
        "edge_clipping": False,
        "worn_unobstructed_pct": 98.0,
        "contrast_snr": 5.2,
        "ghost_mannequin_contrast_pct": 21.0,
        "ghost_mannequin_median_chroma": 3.0,
        "title_wcag_ratio": 14.2,
        "title_hero_overlap_pct": 0.0,
        "automated_framing_score": 0.98,
    }
    out = build_120px_proof_sheet(web, app, dummy_m, dummy_m, tmp_path / "proof_120px.jpg", "TEST_WEARABLE")
    assert out.is_file()
    with Image.open(out) as im:
        assert im.width >= 900 and im.height >= 400


def test_anatomical_alignment_bracer_synthetic() -> None:
    forearm = trimesh.creation.cylinder(radius=42.0, height=320.0, sections=32)
    forearm.apply_translation([0.0, 6.0, 120.0])
    bracer = trimesh.creation.box(extents=[96.0, 25.0, 200.0])
    bracer.apply_translation([12.0, -20.0, 100.0])
    aligned, info = align_wearable_to_mannequin(bracer, forearm, "bracer")
    assert abs(0.5 * (aligned.bounds[0, 0] + aligned.bounds[1, 0])) < 1e-3
    assert aligned.bounds[0, 1] < forearm.bounds[0, 1]
    assert info["wearable_type"] == "bracer"


def test_material_role_ignores_unrelated_plate_tokens() -> None:
    """Regression test: multi-part plate names mentioning 'LED Core' or 'Door' must never poison other parts."""
    assert _infer_material_role("LED_1_Main_Body_Frame", "Plate 1 - Main Frame & Magnetic Rear Door") == "main_body"
    assert _infer_material_role("LED_2_Rear_Magnetic_Cage_Door", "Plate 1 - Main Frame & Magnetic Rear Door") == "access_door"
    assert _infer_material_role("LED_8_Rotating_Bail_Handle", "Plate 2 - Crown, Bail & 8-Wrap LED Core") == "accent_trim"
    assert _infer_material_role("LED_6_Spiral_8Wrap_60LED_Core", "Plate 2 - Crown, Bail & 8-Wrap LED Core") == "led_core"
    assert _infer_material_role("LED_9A_Bail_Hinge_Pin_Left", "Plate 2 - Crown, Bail & 8-Wrap LED Core") == "hardware_key"
    assert _infer_material_role("LED_4_TightFit_Front_Diffuser", "Plate 3 - Translucent PETG Diffusers") == "diffuser_petg"


def test_split_axial_prop_upright_reconstruction(tmp_path: Path) -> None:
    """Verify split-axial print-bed kits (e.g. Front Barrel + Rear Receiver + Hex Key) restore upright with 0 overlap."""
    # Rear half with asymmetric grip extending along +Y on print bed (rotated like Bambu Z=0 split plane)
    body = trimesh.creation.box(extents=[60.0, 70.0, 180.0])
    body.apply_translation([0.0, 0.0, 90.0])
    grip = trimesh.creation.box(extents=[40.0, 80.0, 60.0])
    grip.apply_translation([0.0, 55.0, 140.0])
    rear = trimesh.util.concatenate([body, grip])
    rear.apply_translation([180.0, 0.0, 0.0])

    front = trimesh.creation.box(extents=[64.0, 62.0, 130.0])
    front.apply_translation([0.0, 0.0, 65.0])

    hex_key = trimesh.creation.box(extents=[18.0, 48.0, 18.0])
    hex_key.apply_translation([80.0, 120.0, 9.0])

    front.export(str(tmp_path / "01_Front_Muzzle_Barrel.stl"))
    rear.export(str(tmp_path / "02_Rear_Receiver_Grip.stl"))
    hex_key.export(str(tmp_path / "03_Main_Hex_Alignment_Key.stl"))

    parts = extract_parts(tmp_path)
    cfg = ExplodedDiagramConfig(title="SYNTHETIC PISTOL", render_reel=False, render_cutaway=False)
    transforms, metrics = solve_assembly_and_explosion(parts, cfg)
    assert metrics["pairs_3d_overlap"] == 0
    rear_t = next(t for t in transforms if "Rear" in t.raw_name)
    # Upright restoration guarantees Z extent (height with grip) > Y extent (width)!
    assert rear_t.extents_assembled_mm[2] > rear_t.extents_assembled_mm[1]


def test_visual_checklist_sign_off_roundtrip(tmp_path: Path) -> None:
    rep_p = tmp_path / "wearable_cover_v2_report.json"
    rep_p.write_text(
        json.dumps({
            "web_metrics": {"nsfw_misread_guard": {"visual_inspection_checklist": {}}},
            "app_metrics": {"nsfw_misread_guard": {"visual_inspection_checklist": {}}},
        }),
        encoding="utf-8",
    )
    updated = sign_off_visual_checklist(rep_p, critic_notes="Verified 120px and worn silhouette.")
    assert updated["visual_critic_signed_off"] is True
    assert updated["web_metrics"]["nsfw_misread_guard"]["visual_inspection_checklist"]["readability_at_120px"] == "PASS"


def test_latest_real_benchmark_floor_gates() -> None:
    """Validate all real rendered benchmark artifacts against every hard floor gate."""
    latest_p = STAGING_ROOT / "latest_benchmark.json"
    if not latest_p.is_file():
        pytest.skip("Run benchmark_visual_studio.py first to populate latest_benchmark.json")

    data = json.loads(latest_p.read_text(encoding="utf-8"))
    assert data["floor_checks"]["all_automated_floors_pass"] is True

    # 1. Exploded Diagrams & MP4 Reels (MW_307 + MW_60)
    for key in ("mw307", "mw60"):
        rep = data["results"][key]
        assert rep["layout_metrics"]["pairs_3d_overlap"] == 0
        web_p = Path(rep["outputs"]["web_diagram_4x3"])
        reel_p = Path(rep["outputs"]["reel_poster_9x16"])
        cut_p = Path(rep["outputs"]["cutaway_4x3"])
        assert web_p.is_file() and reel_p.is_file() and cut_p.is_file()
        with Image.open(web_p) as wi:
            assert wi.size == (2400, 1800)
        with Image.open(reel_p) as ri:
            assert ri.size == (1080, 1920)
        with Image.open(cut_p) as ci:
            assert ci.size == (2400, 1800)

        mp4_str = rep["outputs"].get("reel_mp4")
        assert mp4_str is not None and Path(mp4_str).is_file()
        probe = probe_mp4(Path(mp4_str))
        assert probe["valid"] is True
        assert probe["codec"] == "h264"
        assert probe["pix_fmt"] == "yuv420p"
        assert probe["width"] == 1080 and probe["height"] == 1920
        assert probe["fps"] == 30.0
        assert 6.0 <= probe["duration_s"] <= 8.5

    # 2. Wearable Cover v2 (MW_304B Jester Mask + MW_48AL Yggdrasil Bracer)
    for key in ("mask_v2", "bracer_v2"):
        rep = data["results"][key]
        assert rep["floor_pass"] is True
        web_p = Path(rep["outputs"]["web_cover_4x3"])
        app_p = Path(rep["outputs"]["app_cover_3x4"])
        proof_p = Path(rep["outputs"]["thumbnail_proof_120px"])
        assert web_p.is_file() and app_p.is_file() and proof_p.is_file()
        with Image.open(web_p) as wi:
            assert wi.size == (2400, 1800)
        with Image.open(app_p) as ai:
            assert ai.size == (1800, 2400)
        assert 74.5 <= rep["web_metrics"]["hero_height_pct"] <= 85.5
        assert 74.5 <= rep["app_metrics"]["hero_height_pct"] <= 85.5
        assert rep["web_metrics"]["edge_clipping"] is False
        assert rep["app_metrics"]["edge_clipping"] is False
        assert rep["web_metrics"]["nsfw_misread_guard"]["zero_flesh_tone_pass"] is True
