"""
AutoLab Phase 3 Regression & Integration Tests (`tests/test_autolab_phase3.py`)
===============================================================================
Covers every Phase 3 architectural upgrade, shared helper, promoted SDK, and CLI:
  - `cosplaydad.cad.sheets` unified Pillow sheet & font compositor
  - `concept_mask.extract_concept_mask` blank/uniform-image zero-crash guard
  - `stl_io.audit_dfam_part` & `dfam` facade lazy exports
  - `cosplaydad.cad.parts.photo_frame` watertight chassis, bed orientation & sight warp
  - `vision_diff` & `interior_diff` zero-wrap shifts and 4-panel relief contrast
  - `judge` blind header stripping and dynamic diff-column omission
  - `ledger` & `meta_grader` `interior_diff` Stage-3 routing and velocity tracking
  - `AutoLabSession` end-to-end offline lifecycle & fail-closed champion promotion
  - `cd3d autolab` CLI (`--help`, `blueprint`, `diff`, `blind`, `grade`)
  - PEP 562 lazy cold-import speed for `cosplaydad.labs.autolab` & `organic_vault`
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw


def _make_synthetic_frame_concept(path: Path, bg=(24, 27, 32), fg=(175, 178, 184)) -> Path:
    im = Image.new("RGB", (320, 400), bg)
    dr = ImageDraw.Draw(im)
    dr.rectangle([40, 40, 280, 360], fill=fg)
    dr.rectangle([108, 108, 212, 292], fill=bg)
    for cx, cy in [(74, 74), (246, 74), (74, 326), (246, 326), (160, 74), (160, 326)]:
        dr.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(225, 228, 232), outline=(95, 98, 104), width=3)
    im.save(path)
    return path


def _make_synthetic_dagger_concept(path: Path) -> Path:
    im = Image.new("RGB", (260, 520), (24, 27, 32))
    dr = ImageDraw.Draw(im)
    dr.polygon([(130, 36), (156, 290), (104, 290)], fill=(192, 196, 202))
    dr.rectangle([58, 286, 202, 316], fill=(170, 175, 182))
    dr.rectangle([116, 316, 144, 444], fill=(155, 158, 165))
    dr.ellipse([104, 438, 156, 488], fill=(205, 208, 214))
    im.save(path)
    return path


class TestSheetsAndMasks:
    def test_sheets_compositor_and_header_strip(self, tmp_path: Path):
        from cosplaydad.cad.sheets import (
            compose_grid_sheet,
            compose_horizontal_panels,
            fit_tile,
            load_font,
            strip_header_bar,
        )

        f = load_font(16)
        assert f is not None

        a = Image.new("RGB", (200, 120), (200, 40, 40))
        b = Image.new("RGB", (120, 200), (40, 180, 90))
        tile = fit_tile(a, 100, 100)
        assert tile.size == (100, 100)

        stripped = strip_header_bar(a, strip_px=30)
        assert stripped.size == (200, 90)
        # Never over-strip tiny images
        tiny = Image.new("RGB", (80, 40), (10, 20, 30))
        assert strip_header_bar(tiny, strip_px=35).size == (80, 40)

        horiz = tmp_path / "horiz.jpg"
        compose_horizontal_panels([a, b], horiz, labels=["A", "B"])
        assert horiz.is_file()

        grid = tmp_path / "grid.jpg"
        compose_grid_sheet([("1", a), ("2", b), ("3", a), ("4", b)], grid, cols=2, tile_size=(160, 160), title="GRID")
        assert grid.is_file()

    def test_concept_mask_handles_blank_image_without_crashing(self, tmp_path: Path):
        from cosplaydad.cad.concept_mask import extract_concept_mask

        blank = tmp_path / "blank.png"
        Image.new("RGB", (240, 300), (24, 27, 32)).save(blank)
        res = extract_concept_mask(blank, canvas_h=240, canvas_w=180)
        assert res["true_mask"].shape == (240, 180)
        assert int(res["true_mask"].sum()) == 0
        assert res["info"]["norm_w"] == 0.0 and res["info"]["norm_h"] == 0.0


class TestDfamAndPhotoFrameSDK:
    def test_audit_dfam_part_and_dfam_facade(self, tmp_path: Path):
        from cosplaydad.cad import dfam
        from cosplaydad.cad.stl_io import export_binary_stl_from_manifold

        cube = mf.Manifold.cube([60.0, 60.0, 40.0], center=False).translate([-30.0, -30.0, 0.0])
        stl_p = tmp_path / "cube.stl"
        export_binary_stl_from_manifold(cube, stl_p)

        rep = dfam.audit_dfam_part(stl_p)
        assert rep["qa_pass"] is True
        assert rep["is_closed_manifold"] is True
        assert rep["islands"] == 1
        assert rep["fits_bambu_bed"] is True
        assert abs(rep["min_z_mm"]) < 0.05
        assert rep["z0_area_mm2"] > 3500.0
        assert rep["overhang_gt55_pct"] == 0.0

    def test_photo_frame_chassis_bed_orientation_and_sight_warp(self, tmp_path: Path):
        from cosplaydad.cad import dfam
        from cosplaydad.cad.parts.photo_frame import (
            DEFAULT_FRAME_SPEC,
            align_concept_sight_window,
            build_frame_chassis,
            crop_concept_to_frame_bbox,
            orient_frame_for_bed,
        )
        from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold

        assert dfam.photo_frame.DEFAULT_FRAME_SPEC == DEFAULT_FRAME_SPEC

        chassis_bed = orient_frame_for_bed(build_frame_chassis())
        stl_p = tmp_path / "frame_bed.stl"
        export_binary_stl_from_manifold(chassis_bed, stl_p)

        qa = audit_prop_stl(stl_p)
        assert qa["is_closed_manifold"] is True
        assert qa["islands"] == 1

        d_rep = dfam.audit_dfam_part(stl_p)
        assert d_rep["qa_pass"] is True
        assert d_rep["fits_bambu_bed"] is True
        assert abs(d_rep["min_z_mm"]) < 0.05
        assert d_rep["z0_area_mm2"] > 20_000.0

        concept = _make_synthetic_frame_concept(tmp_path / "frame_concept.png")
        cropped = crop_concept_to_frame_bbox(concept, tmp_path / "cropped.png", pad_px=20)
        aligned = align_concept_sight_window(cropped, tmp_path / "aligned.png", pad_px=20)
        assert cropped.is_file() and aligned.is_file()


class TestVisionInteriorJudgeLedgerMeta:
    def test_zero_wrap_shifts_and_4panel_relief_contrast(self, tmp_path: Path):
        from cosplaydad.labs.autolab.interior_diff import _shift_mask_xy
        from cosplaydad.labs.autolab.vision_diff import _shift_mask_x, compute_relief_contrast

        m = np.zeros((16, 16), dtype=np.uint8)
        m[4:12, 13:16] = 255
        shifted = _shift_mask_x(m, 5)
        assert int(shifted[:, :5].sum()) == 0

        shifted2 = _shift_mask_xy(m, 4, 5)
        assert int(shifted2[:5, :].sum()) == 0 and int(shifted2[:, :4].sum()) == 0

        sheet4 = Image.new("RGB", (1600, 400), (20, 22, 26))
        dr = ImageDraw.Draw(sheet4)
        for x in range(440, 760, 12):
            dr.rectangle([x, 60, x + 5, 340], fill=(210, 210, 210))
        sp = tmp_path / "sheet4.jpg"
        sheet4.save(sp)
        rc = compute_relief_contrast(sp)
        assert rc > 5.0

    def test_judge_omits_diff_column_when_absent_and_strips_headers(self, tmp_path: Path):
        from cosplaydad.labs.autolab.judge import build_blind_judge_prompt, compose_blind_ab_sheet

        c_img = _make_synthetic_dagger_concept(tmp_path / "c.png")
        r1 = tmp_path / "r1.png"
        r2 = tmp_path / "r2.png"
        Image.new("RGB", (800, 600), (80, 90, 110)).save(r1)
        Image.new("RGB", (800, 600), (110, 90, 80)).save(r2)

        out_nodiff = tmp_path / "blind_nodiff.jpg"
        key_p = tmp_path / "blind_nodiff_key.json"
        key = compose_blind_ab_sheet(
            prev_audit_img=r1,
            curr_audit_img=r2,
            target_concept_img=c_img,
            out_path=out_nodiff,
            seed=7,
            key_out_path=key_p,
            strip_header_px=42,
        )
        assert out_nodiff.is_file() and key_p.is_file()
        assert set(key["options"].values()) == {"prev", "curr"}
        assert key["has_diff_overlay"] is False
        im_nodiff = Image.open(out_nodiff)

        out_diff = tmp_path / "blind_diff.jpg"
        key_d = compose_blind_ab_sheet(
            prev_audit_img=r1,
            curr_audit_img=r2,
            target_concept_img=c_img,
            out_path=out_diff,
            prev_diff_img=r1,
            curr_diff_img=r2,
            seed=7,
        )
        assert key_d["has_diff_overlay"] is True
        im_diff = Image.open(out_diff)
        assert im_nodiff.width < im_diff.width

        p_nodiff = build_blind_judge_prompt(out_nodiff, num_options=2, has_diff_overlay=False)
        assert "Red/Blue" not in p_nodiff
        p_diff = build_blind_judge_prompt(out_diff, num_options=2, has_diff_overlay=True)
        assert "Red/Blue" in p_diff

    def test_ledger_routes_interior_weakness_and_meta_grader_tracks_interior(self, tmp_path: Path):
        from cosplaydad.labs.autolab.ledger import AutoLabLedger, route_next_bottleneck
        from cosplaydad.labs.autolab.meta_grader import grade_process

        sil_good = {
            "silhouette_iou": 88.0,
            "outer_envelope_iou": 92.0,
            "width_profile_mae": 0.02,
            "void_filled_pct": 0.5,
            "void_match_score": 85.0,
            "relief_contrast": 14.0,
        }
        weak_int = {
            "composite_interior_score": 48.0,
            "edge_f1_pct": 42.0,
            "cavity_ncc_pct": 51.0,
            "worst_band": {"band": "B3_Mid_40_60", "score": 39.2},
        }
        route = route_next_bottleneck(sil_good, interior_metrics=weak_int)
        assert route["stage"] == 3
        assert route["worst_band"] == "B3_Mid_40_60"
        assert "Interior=48.0" in route["directive"]

        lp = tmp_path / "ledger.jsonl"
        led = AutoLabLedger(lp)
        led.append({
            "asset_id": "test_prop",
            "prop_class": "weapon",
            "iteration": "R1",
            "technique_tag": "baseline",
            "decision": "BASE",
            "metrics_before": {"silhouette_iou": 82.0, "composite_interior_score": 48.0},
            "metrics_after": {"silhouette_iou": 82.0, "composite_interior_score": 48.0},
            "blind_score_before": 6.0,
            "blind_score_after": 6.0,
        })
        led.append({
            "asset_id": "test_prop",
            "prop_class": "weapon",
            "iteration": "R2",
            "technique_tag": "relief_upgrade",
            "decision": "KEEP",
            "metrics_before": {"silhouette_iou": 82.0, "composite_interior_score": 48.0},
            "metrics_after": {"silhouette_iou": 86.5, "composite_interior_score": 67.5},
            "blind_score_before": 6.0,
            "blind_score_after": 8.2,
        })
        rep = grade_process(lp)
        assert rep["mean_total_iou_gain_pct"] == 4.5
        assert rep["mean_total_interior_gain"] == 19.5
        assert rep["assets"]["test_prop"]["delta_interior"] == 19.5


class TestAutoLabSessionAndCLI:
    def test_autolab_session_offline_lifecycle(self, tmp_path: Path):
        from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
        from cosplaydad.labs.autolab.session import AutoLabSession

        concept = _make_synthetic_dagger_concept(tmp_path / "dagger.png")
        s1 = tmp_path / "r1.stl"
        s2 = tmp_path / "r2.stl"
        export_binary_stl_from_manifold(mf.Manifold.cube([40, 12, 320], center=True).translate([0, 0, 160]), s1)
        export_binary_stl_from_manifold(mf.Manifold.cube([50, 14, 340], center=True).translate([0, 0, 170]), s2)

        sess = AutoLabSession(tmp_path / "session", asset_id="dagger_test", concept_img=concept, domain="weapon")
        bp = sess.extract_blueprint()
        assert bp["target_height_mm"] == 380.0

        m1 = sess.evaluate_round("R1", s1, skip_render=True, existing_ortho_clay=concept, existing_audit_sheet=concept)
        assert m1["qa"]["is_closed_manifold"] is True
        assert m1["composite_interior_score"] is not None
        sess.record_baseline("R1", m1, technique="weapon_v1", judge_score=6.5)

        m2 = sess.evaluate_round("R2", s2, skip_render=True, existing_ortho_clay=concept, existing_audit_sheet=concept)
        blind = sess.compose_blind_ab("R1_vs_R2", "R1", m1, "R2", m2, seed=19)
        assert Path(blind["sheet_path"]).is_file()

        r2_ltr = blind["key"]["reverse"]["R2"]
        r1_ltr = blind["key"]["reverse"]["R1"]
        v_good = {"winner": r2_ltr, "margin": "DECISIVE", "scores": {r2_ltr: 8.1, r1_ltr: 6.4}}
        dec = sess.record_duel_decision(
            "R2",
            challenger_metrics=m2,
            champion_metrics=m1,
            blind_key=blind["key"],
            flash_verdict=v_good,
            pro_verdict=v_good,
            hypothesis="Widen grip/blade proportions",
            technique="weapon_v2",
        )
        assert dec["gate"]["decision"] == "KEEP"
        assert dec["ledger_entry"]["blind_score_before"] == 6.4
        assert dec["ledger_entry"]["blind_score_after"] == 8.1
        assert sess.get_champion()["round_id"] == "R2"

        # Invalid judge verdict fails closed and preserves R2 as champion!
        dec_bad = sess.record_duel_decision(
            "R3",
            challenger_metrics=m1,
            champion_metrics=m2,
            blind_key=blind["key"],
            flash_verdict={},
            pro_verdict=v_good,
            hypothesis="Bad judge test",
            technique="broken",
            challenger_id="R1",
            champion_id="R2",
        )
        assert dec_bad["gate"]["decision"] == "REVERT"
        assert sess.get_champion()["round_id"] == "R2"

        grade = sess.grade(out_png=tmp_path / "scorecard.png")
        assert grade["total_rounds"] == 2
        assert grade["kept_upgrades"] == 1
        assert grade["honest_reverts"] == 1
        assert (tmp_path / "scorecard.png").is_file()

    def test_cd3d_autolab_cli_smoke(self, tmp_path: Path):
        from cosplaydad.cli import main as cd3d_main
        from cosplaydad.cad.stl_io import export_binary_stl_from_manifold

        concept = _make_synthetic_dagger_concept(tmp_path / "cli_dagger.png")
        bp_out = tmp_path / "bp.json"
        assert cd3d_main(["autolab", "blueprint", str(concept), "--out", str(bp_out), "--height", "360"]) == 0
        assert bp_out.is_file()
        assert json.loads(bp_out.read_text(encoding="utf-8"))["target_height_mm"] == 360.0

        stl_p = tmp_path / "cli_cube.stl"
        export_binary_stl_from_manifold(mf.Manifold.cube([40, 12, 320], center=True).translate([0, 0, 160]), stl_p)
        assert cd3d_main(["autolab", "diff", str(stl_p), str(concept), "--render", str(concept), "--out-dir", str(tmp_path)]) == 0
        assert (tmp_path / "cli_cube_diff_sil.jpg").is_file()
        assert (tmp_path / "cli_cube_diff_interior.jpg").is_file()

        blind_out = tmp_path / "cli_blind.jpg"
        assert cd3d_main(["autolab", "blind", str(concept), "--cand", f"a={concept}", "--cand", f"b={concept}", "--out", str(blind_out)]) == 0
        assert blind_out.is_file()

    def test_lazy_cold_import_latency(self):
        for mod in ("cosplaydad.labs.autolab", "cosplaydad.cad.organic_vault"):
            t0 = time.perf_counter()
            res = subprocess.run(
                [sys.executable, "-c", f"import {mod}"],
                capture_output=True,
                text=True,
                check=True,
            )
            dt = time.perf_counter() - t0
            assert res.returncode == 0
            assert dt < 1.2, f"{mod} cold import too slow: {dt:.3f}s"


class TestTripoV3Bridge:
    def test_dotenv_bom_stripping_and_fail_closed_guardrail(self, tmp_path: Path):
        import pytest
        from cosplaydad.cad import sculpt
        from cosplaydad.cad.parts.tripo_sculpt import (
            TripoSculptConfig,
            _read_key_from_dotenv,
            run_tripo_shape_raw,
        )

        assert sculpt.tripo_sculpt.TripoSculptConfig is TripoSculptConfig

        # UTF-8 BOM + quoted key parses cleanly
        env_p = tmp_path / ".env"
        env_p.write_bytes('\ufeffTRIPO_API_KEY="tsk_mock_1234567890"\n'.encode("utf-8"))
        assert _read_key_from_dotenv(env_p) == "tsk_mock_1234567890"

        concept = _make_synthetic_dagger_concept(tmp_path / "front.png")
        out_glb = tmp_path / "uncached.glb"
        # Hard fail-closed guardrail blocks paid API when allow_paid_api=False
        with pytest.raises(PermissionError):
            run_tripo_shape_raw(concept, out_glb, allow_paid_api=False)

        # Cache hit returns immediately with 0 credits even when allow_paid_api=False
        out_glb.write_bytes(b"x" * 256)
        res = run_tripo_shape_raw(concept, out_glb, allow_paid_api=False)
        assert res["reused"] is True
        assert res["credits_spent"] == 0.0

    def test_mocked_tripo_multiview_end_to_end_pipeline(self, tmp_path: Path, monkeypatch):
        import pytest
        import trimesh
        from cosplaydad.cad.parts import tripo_sculpt
        from cosplaydad.labs.autolab.pipelines import OrganicPipelineConfig, build_organic_from_concept

        # Build a real valid GLB blob on disk to serve from our mocked download endpoint
        box = trimesh.creation.icosphere(subdivisions=2, radius=40.0)
        box.apply_scale([0.9, 1.15, 1.3])
        glb_bytes = box.export(file_type="glb")

        front = _make_synthetic_dagger_concept(tmp_path / "front.png")
        side = _make_synthetic_dagger_concept(tmp_path / "side.png")
        back = _make_synthetic_dagger_concept(tmp_path / "back.png")

        # Low-balance safety floor blocks before submitting generation task
        monkeypatch.setattr(tripo_sculpt, "find_tripo_api_key", lambda override=None: "tsk_fake_test_key")
        monkeypatch.setattr(tripo_sculpt, "get_tripo_balance", lambda api_key=None, timeout_s=15.0: {"balance": 10.0, "frozen": 0.0})
        with pytest.raises(RuntimeError, match="below safety floor"):
            tripo_sculpt.run_tripo_shape_raw(front, tmp_path / "lowbal.glb", allow_paid_api=True)

        # Full mocked 4-view (front + left + auto-mirrored right + back) run
        bal_calls = iter([{"balance": 640.0, "frozen": 0.0}, {"balance": 615.0, "frozen": 0.0}])
        uploaded_names = []
        created_payloads = []
        poll_calls = iter([
            {"code": 0, "data": {"status": "running", "progress": 40}},
            {"code": 0, "data": {"status": "success", "progress": 100, "output": {"model_url": "https://mock.tripo/mesh.glb"}}},
        ])

        class _MockResp:
            def __init__(self, status_code=200, json_data=None, body=b""):
                self.status_code = status_code
                self._json = json_data
                self._body = body

            def json(self):
                return self._json

            def raise_for_status(self):
                if self.status_code >= 400:
                    raise RuntimeError(f"HTTP {self.status_code}")

            def iter_content(self, chunk_size=65536):
                yield self._body

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def _mock_post(url, headers=None, files=None, json=None, timeout=30):
            if url.endswith("/files"):
                fname = files["file"][0]
                uploaded_names.append(fname)
                return _MockResp(200, {"code": 0, "data": {"file_token": f"tok_{fname}"}})
            if url.endswith("/generation/multiview-to-model"):
                created_payloads.append(json)
                return _MockResp(200, {"code": 0, "data": {"task_id": "task_mock_999"}})
            raise AssertionError(f"Unexpected POST URL: {url}")

        def _mock_get(url, headers=None, stream=False, timeout=20):
            if "/tasks/" in url:
                return _MockResp(200, next(poll_calls))
            if url == "https://mock.tripo/mesh.glb":
                return _MockResp(200, body=glb_bytes)
            raise AssertionError(f"Unexpected GET URL: {url}")

        monkeypatch.setattr(tripo_sculpt, "get_tripo_balance", lambda api_key=None, timeout_s=15.0: next(bal_calls))
        monkeypatch.setattr(tripo_sculpt.requests, "post", _mock_post)
        monkeypatch.setattr(tripo_sculpt.requests, "get", _mock_get)
        monkeypatch.setattr(tripo_sculpt.time, "sleep", lambda _: None)

        work = tmp_path / "work"
        out_stl = tmp_path / "tripo_organic.stl"
        cfg = OrganicPipelineConfig(
            backend="tripo",
            allow_paid_tripo=True,
            target_height_mm=160.0,
            sharpen_iters=0,
            seal_posterior_core=False,
            add_occipital_osteology=False,
            flat_base_cut_mm=2.0,
            max_tris=50_000,
        )
        res = build_organic_from_concept(
            front_img=front,
            out_stl=out_stl,
            work_dir=work,
            side_img=side,
            back_img=back,
            cfg=cfg,
        )
        assert res["backend"] == "tripo"
        assert res["credits_spent"] == 25.0
        assert res["qa"]["is_closed_manifold"] is True
        assert res["qa"]["islands"] == 1
        assert len(uploaded_names) == 4  # front + left + auto-mirrored right + back!
        assert created_payloads[0]["geometry_quality"] == "detailed"
        assert created_payloads[0]["texture"] is False

        # Re-running with same inputs MUST hit hash cache with 0 credits spent!
        res2 = build_organic_from_concept(
            front_img=front,
            out_stl=tmp_path / "tripo_organic_cached.stl",
            work_dir=work,
            side_img=side,
            back_img=back,
            cfg=OrganicPipelineConfig(
                backend="tripo",
                allow_paid_tripo=False,  # Even without paid flag, cache hit succeeds for free!
                target_height_mm=160.0,
                sharpen_iters=0,
                seal_posterior_core=False,
                add_occipital_osteology=False,
                flat_base_cut_mm=2.0,
                max_tris=50_000,
            ),
        )
        assert res2["credits_spent"] == 0.0
        assert res2["raw_info"]["reused"] is True

