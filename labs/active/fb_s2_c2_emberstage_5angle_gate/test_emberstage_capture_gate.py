#!/usr/bin/env python3
"""
Unit & Integration Tests for EmberStage 5-Angle Capture Gate (`fb_s2_c2_emberstage_5angle_gate`)
================================================================================================
Strictly read-only against Google Drive; all synthetic failure traps are generated
exclusively inside pytest `tmp_path`.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import List

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .emberstage_capture_gate import (
    GATE_SCHEMA_VERSION,
    GUIDED_SLOTS,
    SLOT_IDS,
    analyze_photo,
    build_ingest_manifest,
    compute_dhash,
    compute_phash,
    evaluate_directory,
    evaluate_shoot,
    export_shoot_gate_report,
    filter_candidates_with_gate_report,
    load_gate_report_for_ingest,
)
from .emberstage_console_panel import (
    UI_HTML_PATH,
    EmberStageGateSession,
    create_fastapi_app,
    create_flask_app,
    load_console_html,
)

DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
MW501_MWR = DRIVE_ROOT / "04_MakerWorld_Models/MW_501_Wilds_And_Trench_10pc_Scatter_Pack/MakerWorld_Ready"
MW503_MWR = DRIVE_ROOT / "04_MakerWorld_Models/MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack/MakerWorld_Ready"
MW304B_MWR = DRIVE_ROOT / "04_MakerWorld_Models/MW_304B_Jester_Mask_Only/MakerWorld_Ready"
MW501_REAL = DRIVE_ROOT / "04_MakerWorld_Models/MW_501_Wilds_And_Trench_10pc_Scatter_Pack/07_Real_Print_Photos"
MW503_REAL = DRIVE_ROOT / "04_MakerWorld_Models/MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack/07_Real_Print_Photos"
MW64_STATIONARY = DRIVE_ROOT / "99_Raw_Originals_Backup/Studio_Captures/MW_64_Dragon_Shield_Door_Knocker"
MW85_BLURRY = DRIVE_ROOT / "99_Raw_Originals_Backup/Studio_Captures/20261213_Inbox_Batch/MW_85_blurry_focus_culled"


def _make_textured_prop_image(seed: int, pose: int, size=(800, 600), bg=(10, 12, 16)) -> Image.Image:
    """Create a realistic, richly textured synthetic 3D-print studio photo with distinct poses."""
    rng = np.random.default_rng(seed)
    w, h = size
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :, 0] = bg[0]
    arr[:, :, 1] = bg[1]
    arr[:, :, 2] = bg[2]
    im = Image.fromarray(arr, mode="RGB")
    dr = ImageDraw.Draw(im)

    # Distinct geometry silhouettes & sculpted ridges per pose (0..4)
    cx, cy = w // 2, h // 2
    if pose == 0:  # Hero 3/4 tall gothic pillar/shield
        dr.polygon([(cx - 140, cy + 210), (cx - 170, cy - 160), (cx, cy - 235), (cx + 165, cy - 150), (cx + 135, cy + 210)], fill=(145, 138, 128))
        for y in range(cy - 180, cy + 190, 22):
            dr.line([(cx - 120, y), (cx + 120, y + 10)], fill=(215, 205, 185), width=4)
            dr.line([(cx - 115, y + 7), (cx + 115, y + 17)], fill=(55, 50, 46), width=3)
        dr.ellipse((cx - 65, cy - 95, cx + 65, cy + 35), fill=(82, 92, 108), outline=(228, 220, 205), width=5)
    elif pose == 1:  # Opposite / Rear wide stepped bastion
        dr.rectangle((cx - 220, cy - 145, cx + 220, cy + 190), fill=(118, 126, 138))
        for x in range(cx - 200, cx + 205, 34):
            dr.rectangle((x, cy - 195, x + 18, cy + 175), fill=(190, 182, 168), outline=(45, 48, 54), width=3)
        dr.rectangle((cx - 95, cy + 40, cx + 95, cy + 185), fill=(48, 52, 60), outline=(210, 200, 185), width=4)
    elif pose == 2:  # Scale / Top overhead diagonal cross layout
        dr.polygon([(cx - 260, cy - 40), (cx - 40, cy - 220), (cx + 250, cy + 30), (cx + 35, cy + 220)], fill=(158, 146, 132))
        for k in range(-180, 190, 28):
            dr.line([(cx - 160, cy + k), (cx + 160, cy - k)], fill=(60, 56, 52), width=5)
        dr.ellipse((cx - 80, cy - 80, cx + 80, cy + 80), fill=(212, 198, 175), outline=(42, 42, 48), width=6)
    elif pose == 3:  # Detail macro asymmetric diagonal rib pattern
        dr.rectangle((cx - 280, cy - 220, cx + 280, cy + 220), fill=(134, 124, 114))
        for k in range(-320, 340, 24):
            dr.line([(cx + k, cy - 220), (cx + k + 140, cy + 220)], fill=(224, 214, 198), width=6)
            dr.line([(cx + k + 10, cy - 220), (cx + k + 150, cy + 220)], fill=(42, 38, 36), width=4)
        for rx in (-150, 0, 150):
            dr.ellipse((cx + rx - 32, cy - 32, cx + rx + 32, cy + 32), fill=(72, 80, 92), outline=(235, 228, 210), width=4)
    else:  # Build-plate textured PEI grid + multiple printed parts
        arr_bp = np.full((h, w, 3), (88, 80, 68), dtype=np.uint8)
        im = Image.fromarray(arr_bp, mode="RGB")
        dr = ImageDraw.Draw(im)
        for gx in range(0, w, 40):
            dr.line([(gx, 0), (gx, h)], fill=(112, 102, 86), width=2)
        for gy in range(0, h, 40):
            dr.line([(0, gy), (w, gy)], fill=(112, 102, 86), width=2)
        for bx, by, bw, bh in [(110, 110, 140, 150), (310, 90, 170, 180), (530, 130, 150, 140), (190, 320, 180, 160), (440, 330, 190, 155)]:
            dr.rectangle((bx, by, bx + bw, by + bh), fill=(195, 190, 182), outline=(45, 45, 50), width=4)
            dr.line([(bx + 15, by + 20), (bx + bw - 15, by + bh - 20)], fill=(95, 90, 86), width=4)

    # Add realistic fine layer-line micro-texture to subject only
    out = np.asarray(im, dtype=np.int16)
    noise = rng.integers(-14, 15, size=(h, w, 1))
    luma = 0.299 * out[:, :, 0] + 0.587 * out[:, :, 1] + 0.114 * out[:, :, 2]
    subj = luma > (bg[0] + 18) if pose != 4 else np.ones((h, w), dtype=bool)
    out = np.where(subj[:, :, None], np.clip(out + noise, 0, 255), out)
    return Image.fromarray(out.astype(np.uint8), mode="RGB")


def _build_valid_synthetic_shoot(tmp_path: Path) -> List[Path]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    names = [
        "01_HERO_0deg_tile14_bright_editorial.jpg",
        "02_Rear_180deg_tile14_bright_editorial.jpg",
        "03_Overhead_90deg_tile01_catalog_white.jpg",
        "04_Detail_35deg_tile02_sculpted_3_4.jpg",
        "05_PEI_BuildPlate_Demo.jpg",
    ]
    paths: List[Path] = []
    for idx, nm in enumerate(names):
        im = _make_textured_prop_image(seed=100 + idx, pose=idx)
        p = tmp_path / nm
        im.save(p, "JPEG", quality=92)
        paths.append(p)
    return paths


# ---------------------------------------------------------------------------
# 1. Pure Pillow + NumPy Architecture Guard (Zero OpenCV Dependency)
# ---------------------------------------------------------------------------


def test_capture_gate_is_pure_pillow_numpy():
    src = (Path(__file__).resolve().parent / "emberstage_capture_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    assert "cv2" not in imports, "emberstage_capture_gate.py must be pure Pillow + NumPy (no cv2 dependency)"
    assert "PIL" in imports and "numpy" in imports


def test_phash_and_dhash_exact_parity_with_audit_rules_v2(tmp_path: Path):
    from cosplaydad.publishing.audit_rules_v2 import _dhash as v2_dhash, _phash as v2_phash

    paths = _build_valid_synthetic_shoot(tmp_path)
    for p in paths:
        with Image.open(p) as im:
            rgb = im.convert("RGB")
            assert np.array_equal(compute_dhash(rgb), v2_dhash(rgb))
            # Pure-NumPy DCT-II must match cv2.dct pHash bit-for-bit (allow <=1 bit on exact median tie)
            diff_bits = int((compute_phash(rgb) != v2_phash(rgb)).sum())
            assert diff_bits <= 1, f"pHash drifted by {diff_bits} bits on {p.name}"


# ---------------------------------------------------------------------------
# 2. Valid Shoot + Failure Traps (Blur, Exposure, Stationary Turntable, EXIF, Missing Angles)
# ---------------------------------------------------------------------------


def test_valid_5angle_shoot_passes_ready_to_unload(tmp_path: Path):
    paths = _build_valid_synthetic_shoot(tmp_path)
    rep = evaluate_shoot(paths, model_id="TEST_5ANGLE")
    assert rep.ready_to_unload is True
    assert rep.verdict == "READY_TO_UNLOAD_BOOTH"
    assert rep.photo_count == 5
    assert rep.distinct_viewpoints >= 3
    assert rep.audit_v2_projected_pass is True
    assert rep.turntable_stuck_detected is False
    assert len(rep.slots) == 5
    assert all(s["filled"] for s in rep.slots)


def test_trap_blurry_focus_blocks_booth(tmp_path: Path):
    paths = _build_valid_synthetic_shoot(tmp_path)
    # Heavily blur shot 2
    with Image.open(paths[1]) as im:
        im.filter(ImageFilter.GaussianBlur(radius=6.0)).save(paths[1], "JPEG", quality=90)
    rep = evaluate_shoot(paths, model_id="TRAP_BLUR")
    assert rep.ready_to_unload is False
    assert any(a["code"] == "BLURRY_FOCUS" and a["severity"] == "RED" for a in rep.alerts)


def test_trap_overexposed_washout_blocks_booth(tmp_path: Path):
    paths = _build_valid_synthetic_shoot(tmp_path)
    with Image.open(paths[0]) as im:
        arr = np.asarray(im, dtype=np.float32)
        washed = np.clip(arr + 185.0, 0, 255).astype(np.uint8)
        Image.fromarray(washed, mode="RGB").save(paths[0], "JPEG", quality=92)
    rep = evaluate_shoot(paths, model_id="TRAP_OVEREXPOSED")
    assert rep.ready_to_unload is False
    assert any(a["code"] == "OVEREXPOSED_WASHOUT" and a["severity"] == "RED" for a in rep.alerts)


def test_trap_underexposed_crushed_blocks_booth(tmp_path: Path):
    paths = _build_valid_synthetic_shoot(tmp_path)
    with Image.open(paths[0]) as im:
        arr = np.asarray(im, dtype=np.float32)
        crushed = np.clip(arr * 0.16, 0, 255).astype(np.uint8)
        Image.fromarray(crushed, mode="RGB").save(paths[0], "JPEG", quality=92)
    rep = evaluate_shoot(paths, model_id="TRAP_UNDEREXPOSED")
    assert rep.ready_to_unload is False
    assert any(a["code"] == "UNDEREXPOSED_CRUSHED" and a["severity"] == "RED" for a in rep.alerts)


def test_trap_stationary_turntable_6_identical_copies_triggers_red_alert(tmp_path: Path):
    base = _make_textured_prop_image(seed=777, pose=0)
    angle_names = [
        "20261228_NEW0024_shot01_HERO_0deg_tile14_bright_editorial.jpg",
        "20261228_NEW0024_shot02_0deg_tile01_catalog_white.jpg",
        "20261228_NEW0024_shot03_35deg_tile14_bright_editorial.jpg",
        "20261228_NEW0024_shot04_125deg_tile05_raking_right.jpg",
        "20261228_NEW0024_shot05_215deg_tile14_bright_editorial.jpg",
        "20261228_NEW0024_shot06_325deg_tile05_raking_right.jpg",
    ]
    paths: List[Path] = []
    for idx, nm in enumerate(angle_names):
        # Slight lighting / brightness shifts (like real studio tiles) while turntable stays stuck!
        gain = [1.0, 1.15, 0.96, 0.88, 1.04, 0.92][idx]
        im = ImageEnhance.Brightness(base).enhance(gain)
        p = tmp_path / nm
        im.save(p, "JPEG", quality=92)
        paths.append(p)

    rep = evaluate_shoot(paths, model_id="TRAP_STATIONARY_NEW0024")
    assert rep.ready_to_unload is False
    assert rep.turntable_stuck_detected is True
    assert rep.turntable_motion_status == "STATIONARY_STUCK"
    assert rep.distinct_viewpoints == 1
    assert any(a["code"] == "TURNTABLE_STUCK_DUPLICATE" and a["severity"] == "RED" for a in rep.alerts)


def test_trap_upside_down_exif_orientation_blocks_booth(tmp_path: Path):
    paths = _build_valid_synthetic_shoot(tmp_path)
    with Image.open(paths[2]) as im:
        exif = im.getexif()
        exif[274] = 3  # 180 deg upside-down un-baked EXIF
        im.save(paths[2], "JPEG", quality=92, exif=exif)
    rep = evaluate_shoot(paths, model_id="TRAP_EXIF_ROT")
    assert rep.ready_to_unload is False
    assert any(a["code"] == "EXIF_UNBAKED_ROTATION" and a["severity"] == "RED" for a in rep.alerts)


def test_trap_missing_angles_blocks_booth(tmp_path: Path):
    paths = _build_valid_synthetic_shoot(tmp_path)[:2]
    rep = evaluate_shoot(paths, model_id="TRAP_FEW_PHOTOS")
    assert rep.ready_to_unload is False
    codes = {a["code"] for a in rep.alerts if a["severity"] == "RED"}
    assert "INSUFFICIENT_PHOTO_COUNT" in codes
    assert "INSUFFICIENT_VIEWPOINTS" in codes


# ---------------------------------------------------------------------------
# 3. Real Read-Only Google Drive Benchmarks
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not MW501_MWR.is_dir(), reason="Google Drive MW_501 not mounted")
def test_real_drive_mw501_and_mw503_and_mw304b_pass_gate():
    for label, folder in (
        ("MW_501", MW501_MWR),
        ("MW_503", MW503_MWR),
        ("MW_304B", MW304B_MWR),
    ):
        real_imgs = sorted(folder.glob("0[345]*_RealLife_*.jpg"))
        assert len(real_imgs) >= 4, f"Expected >=4 real photos in {folder}"
        rep = evaluate_shoot(real_imgs, model_id=label, source_dir=str(folder))
        assert rep.ready_to_unload is True, f"{label} should pass gate; alerts={rep.alerts}"
        assert rep.distinct_viewpoints >= 3
        assert rep.audit_v2_projected_pass is True
        assert rep.ms_per_photo < 150.0, f"{label} latency {rep.ms_per_photo} ms/photo >= 150 ms"


@pytest.mark.skipif(not MW64_STATIONARY.is_dir(), reason="Google Drive MW_64 not mounted")
def test_real_drive_mw64_stationary_shoot_caught():
    imgs = sorted(MW64_STATIONARY.glob("20261213_200153_MW64_shot*.jpg"))
    rep = evaluate_shoot(imgs, model_id="MW_64_STATIONARY")
    assert rep.ready_to_unload is False
    assert rep.turntable_stuck_detected is True
    assert rep.distinct_viewpoints == 1
    assert any(a["code"] == "TURNTABLE_STUCK_DUPLICATE" for a in rep.alerts)


@pytest.mark.skipif(not MW85_BLURRY.is_dir(), reason="Google Drive MW_85 blurry not mounted")
def test_real_drive_mw85_blurry_focus_culled_caught():
    imgs = sorted(MW85_BLURRY.glob("20261213_205858_MW85_shot*.jpg"))
    rep = evaluate_shoot(imgs, model_id="MW_85_BLURRY")
    assert rep.ready_to_unload is False
    assert any(a["code"] == "BLURRY_FOCUS" for a in rep.alerts)


# ---------------------------------------------------------------------------
# 4. Console UI HTML, JS Syntax (`node --check`), Flask Blueprint & FastAPI Router
# ---------------------------------------------------------------------------


def test_console_ui_html_and_js_syntax_clean(tmp_path: Path):
    html = load_console_html()
    assert "READY TO UNLOAD BOOTH" in html or "HOLD — DO NOT UNLOAD BOOTH" in html
    assert "shoot_gate_report.json" in html
    assert "velvetcaliper" not in html.lower()
    assert "cd3d" not in html.lower()

    scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, flags=re.S | re.I)
    assert len(scripts) >= 1
    js_path = tmp_path / "console_ui_check.js"
    js_path.write_text("\n\n".join(scripts), encoding="utf-8")
    proc = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"node --check failed:\n{proc.stderr}"


def test_flask_blueprint_full_workflow_and_export(tmp_path: Path):
    photos = _build_valid_synthetic_shoot(tmp_path / "shoot")
    export_dir = tmp_path / "exports"
    app = create_flask_app(export_dir=export_dir, allowed_roots=[tmp_path])
    app.testing = True
    client = app.test_client()

    # UI & health
    r_ui = client.get("/emberstage-gate")
    assert r_ui.status_code == 200
    assert b"EMBERSTAGE" in r_ui.data

    r_h = client.get("/api/emberstage-gate/health")
    assert r_h.status_code == 200
    assert r_h.get_json()["backend"] == "flask"
    assert r_h.get_json()["slots_count"] == 5

    # Incremental slot-by-slot workflow (live booth capture!)
    for sid, p in zip(SLOT_IDS, photos):
        r_s = client.post(
            f"/api/emberstage-gate/slot/{sid}",
            json={"path": str(p), "model_id": "MW_TEST_FLASK"},
        )
        assert r_s.status_code == 200
        assert r_s.get_json()["ok"] is True

    r_state = client.get("/api/emberstage-gate/state")
    st = r_state.get_json()
    assert st["report"]["ready_to_unload"] is True
    assert st["report"]["distinct_viewpoints"] >= 3

    # Thumbnail route
    r_th = client.get("/api/emberstage-gate/thumb/hero_3q")
    assert r_th.status_code == 200
    assert r_th.mimetype == "image/jpeg"
    assert len(r_th.data) > 500

    # Export shoot_gate_report.json
    r_exp = client.post("/api/emberstage-gate/export", json={"model_id": "MW_TEST_FLASK"})
    assert r_exp.status_code == 200
    exp_data = r_exp.get_json()
    assert exp_data["ok"] is True
    assert Path(exp_data["export_path"]).is_file()
    written = json.loads(Path(exp_data["export_path"]).read_text(encoding="utf-8"))
    assert written["schema_version"] == GATE_SCHEMA_VERSION
    assert written["ready_to_unload"] is True
    assert len(written["recommended_picks"]) == 5

    # Path traversal guard on export filename
    r_bad = client.post("/api/emberstage-gate/export", json={"filename": "../escape.json"})
    assert r_bad.status_code == 403

    # Clear slot + reset
    r_del = client.delete("/api/emberstage-gate/slot/detail_macro")
    assert r_del.status_code == 200
    assert r_del.get_json()["report"]["photo_count"] == 4

    r_rst = client.post("/api/emberstage-gate/reset")
    assert r_rst.status_code == 200
    assert r_rst.get_json()["report"] is None


def test_fastapi_router_pi5_compatibility(tmp_path: Path):
    from fastapi.testclient import TestClient

    photos_dir = tmp_path / "pi5_shoot"
    photos_dir.mkdir(parents=True, exist_ok=True)
    _build_valid_synthetic_shoot(photos_dir)

    export_dir = tmp_path / "pi5_exports"
    app = create_fastapi_app(export_dir=export_dir, allowed_roots=[tmp_path])
    client = TestClient(app)

    assert client.get("/emberstage-gate").status_code == 200
    assert client.get("/api/emberstage-gate/health").json()["backend"] == "fastapi"
    assert len(client.get("/api/emberstage-gate/slots").json()["slots"]) == 5

    r_eval = client.post(
        "/api/emberstage-gate/evaluate",
        json={"directory": str(photos_dir), "model_id": "MW_TEST_PI5"},
    )
    assert r_eval.status_code == 200
    rep = r_eval.json()["report"]
    assert rep["ready_to_unload"] is True
    assert rep["distinct_viewpoints"] >= 3

    r_exp = client.post("/api/emberstage-gate/export", json={"model_id": "MW_TEST_PI5"})
    assert r_exp.status_code == 200
    assert Path(r_exp.json()["export_path"]).is_file()

    # Path traversal guard
    assert client.post("/api/emberstage-gate/export", json={"filename": "..\\bad.json"}).status_code == 403


def test_ingest_bridge_loads_and_filters_gate_manifest(tmp_path: Path):
    photos = _build_valid_synthetic_shoot(tmp_path / "ingest_ok")
    rep = evaluate_shoot(photos, model_id="MW_INGEST_TEST")
    manifest_p = export_shoot_gate_report(rep, tmp_path / "shoot_gate_report.json")
    loaded = load_gate_report_for_ingest(manifest_p)
    assert loaded["ready_to_unload"] is True

    # Reverse candidate order; filter_candidates_with_gate_report should restore slot priority order
    cands = [{"mw_path": str(p), "score": 80.0 + idx} for idx, p in enumerate(reversed(photos))]
    ordered = filter_candidates_with_gate_report(cands, loaded)
    assert len(ordered) == 5
    assert Path(ordered[0]["mw_path"]).name == loaded["recommended_picks"][0]

    # Blocked shoot must refuse ingest unless allow_blocked=True
    with Image.open(photos[1]) as im:
        im.filter(ImageFilter.GaussianBlur(radius=7.0)).save(photos[1], "JPEG", quality=90)
    bad_rep = evaluate_shoot(photos, model_id="MW_INGEST_BLOCKED")
    bad_manifest = build_ingest_manifest(bad_rep)
    with pytest.raises(RuntimeError, match="BLURRY_FOCUS"):
        filter_candidates_with_gate_report(cands, bad_manifest)
    filtered_override = filter_candidates_with_gate_report(cands, bad_manifest, allow_blocked=True)
    assert len(filtered_override) == 4


def test_adversarial_partial_turntable_stall_and_exif8_and_rgba_png(tmp_path: Path):
    # 1. Partial stall: 0deg -> 35deg moved once, then stalled for 125deg, 215deg, 325deg (only 2 clusters -> RED!)
    p0 = _make_textured_prop_image(seed=301, pose=0)
    p1 = _make_textured_prop_image(seed=302, pose=1)
    stall_dir = tmp_path / "partial_stall"
    stall_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for nm, img, gain in [
        ("shot01_HERO_0deg_tile14.jpg", p0, 1.0),
        ("shot02_35deg_tile14.jpg", p1, 1.0),
        ("shot03_125deg_tile05.jpg", p1, 0.94),
        ("shot04_215deg_tile14.jpg", p1, 1.03),
        ("shot05_325deg_tile05.jpg", p1, 0.91),
    ]:
        out = stall_dir / nm
        ImageEnhance.Brightness(img).enhance(gain).save(out, "JPEG", quality=92)
        files.append(out)
    rep = evaluate_shoot(files, model_id="ADV_PARTIAL_STALL")
    assert rep.ready_to_unload is False
    assert rep.turntable_stuck_detected is True
    assert any(a["code"] == "TURNTABLE_STUCK_DUPLICATE" and a["severity"] == "RED" for a in rep.alerts)

    # 2. EXIF orient=8 (90 deg CCW un-baked)
    shoot_ok = _build_valid_synthetic_shoot(tmp_path / "exif8_shoot")
    with Image.open(shoot_ok[0]) as im:
        ex = im.getexif()
        ex[274] = 8
        im.save(shoot_ok[0], "JPEG", quality=92, exif=ex)
    rep8 = evaluate_shoot(shoot_ok, model_id="ADV_EXIF_8")
    assert rep8.ready_to_unload is False
    assert any(a["code"] == "EXIF_UNBAKED_ROTATION" for a in rep8.alerts)

    # 3. RGBA transparent PNG handled cleanly without error
    rgba_path = tmp_path / "transparent_prop.png"
    rgba = p0.convert("RGBA")
    alpha = np.full((600, 800), 255, dtype=np.uint8)
    alpha[:40, :] = 0
    rgba.putalpha(Image.fromarray(alpha, mode="L"))
    rgba.save(rgba_path, "PNG")
    tel, _ = analyze_photo(rgba_path)
    assert tel.focus_status == "SHARP"
    assert tel.exif_upright is True


def test_mobile_base64_slot_upload_flask_and_fastapi(tmp_path: Path):
    import base64
    from fastapi.testclient import TestClient

    photos = _build_valid_synthetic_shoot(tmp_path / "src_photos")
    b64_payloads = [base64.b64encode(p.read_bytes()).decode("ascii") for p in photos]

    # Flask base64 upload
    f_app = create_flask_app(export_dir=tmp_path / "f_exp")
    f_app.testing = True
    fc = f_app.test_client()
    for sid, b64, p in zip(SLOT_IDS, b64_payloads, photos):
        r = fc.post(
            f"/api/emberstage-gate/slot/{sid}",
            json={"image_base64": f"data:image/jpeg;base64,{b64}", "filename": p.name, "model_id": "MW_MOBILE"},
        )
        assert r.status_code == 200
        assert r.get_json()["ok"] is True
    assert fc.get("/api/emberstage-gate/state").get_json()["report"]["ready_to_unload"] is True
    # Traversal rejection on upload filename
    r_bad = fc.post(
        "/api/emberstage-gate/slot/hero_3q",
        json={"image_base64": b64_payloads[0], "filename": "../escape.jpg"},
    )
    assert r_bad.status_code == 403

    # FastAPI base64 upload (Pi 5 mobile browser)
    fa_app = create_fastapi_app(export_dir=tmp_path / "fa_exp")
    fac = TestClient(fa_app)
    r_fa = fac.post(
        "/api/emberstage-gate/slot/buildplate_functional",
        json={"image_base64": b64_payloads[4], "filename": "pei_plate.jpg", "model_id": "MW_PI5_MOB"},
    )
    assert r_fa.status_code == 200
    assert r_fa.json()["saved_file"].endswith(".jpg")


def test_cli_entrypoint_exports_manifest(tmp_path: Path):
    photos_dir = tmp_path / "cli_shoot"
    _build_valid_synthetic_shoot(photos_dir)
    out_json = tmp_path / "cli_out" / "shoot_gate_report.json"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "labs.active.fb_s2_c2_emberstage_5angle_gate.emberstage_capture_gate",
            str(photos_dir),
            "--model-id",
            "CLI_TEST",
            "--export-json",
            str(out_json),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "READY_TO_UNLOAD_BOOTH" in proc.stdout
    assert out_json.is_file()
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["model_id"] == "CLI_TEST"
    assert data["ready_to_unload"] is True


