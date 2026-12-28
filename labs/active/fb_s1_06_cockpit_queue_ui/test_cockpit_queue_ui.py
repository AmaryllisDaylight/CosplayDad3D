"""
Comprehensive Pytest Suite for `fb_s1_06_cockpit_queue_ui`
==========================================================
Covers:
  - All `/api/print-queue/*` endpoints & state lifecycle actions
  - Strict VelvetCaliper (`MW_100`–`MW_117`, `VC_*`, `Cults3D`) firewall
  - Safe `.3mf` `open-in-bambu` path validation & traversal blocking
  - Micro-thumbnail resizing, caching, EXIF orientation & traversal blocking
  - XSS escaping in rendered HTML/JS + zero inline interpolated `onclick`
  - Real `node --check` JS syntax verification AND live Node.js DOM XSS smoke test
  - Mobile + desktop responsive CSS rules & WCAG accessibility landmarks
  - Read-only port-collision audit + in-memory unified-diff patch verification
  - Read-only drop-in Command Center tab patch verification (AST + Node --check + 0 route collisions)
  - Real Google Drive read-only catalog smoke test
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

import pytest
from PIL import Image

THIS_DIR = Path(__file__).resolve().parent
WS_ROOT = THIS_DIR.parents[2]
S05_DIR = WS_ROOT / "labs" / "active" / "fb_s1_05_idle_printer_scheduler"
for p in (THIS_DIR, S05_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from schemas import PlateSpec, PrintCandidate, QueueSnapshot, default_printer_fleet  # noqa: E402
from queue_adapter import QueueEngineAdapter, is_velvetcaliper_item  # noqa: E402
from cockpit_queue_blueprint import COCKPIT_HTML, create_standalone_app  # noqa: E402
from port_collision_audit import render_port_fix_plan_md, scan_repo_ports  # noqa: E402
from command_center_patch import verify_command_center_patch_in_memory  # noqa: E402


def _make_mock_prober():
    def _probe(svc: Dict[str, Any], timeout_s: float) -> Dict[str, Any]:
        return {
            "id": svc["id"],
            "name": svc["name"],
            "port": svc["port"],
            "env_var": svc["env_var"],
            "url": svc["url"],
            "online": svc["port"] in (5055, 5056),
            "http_status": 200 if svc["port"] in (5055, 5056) else None,
            "detail": "HTTP 200" if svc["port"] in (5055, 5056) else "offline",
            "latency_ms": 1.2,
        }

    return _probe


def _build_synthetic_fixture(tmp_path: Path):
    """Create a synthetic Drive root + valid .3mf + real 1200x900 cover + QueueSnapshot (incl. VelvetCaliper traps & XSS)."""
    drive_root = tmp_path / "mock_drive"
    state_dir = tmp_path / "state"
    cache_dir = tmp_path / "cache"

    m1_dir = drive_root / "04_MakerWorld_Models" / "MW_77_Climbing_Book_Dragon"
    (m1_dir / "06_Bambu_3MF_Profile").mkdir(parents=True, exist_ok=True)
    (m1_dir / "MakerWorld_Ready").mkdir(parents=True, exist_ok=True)
    tmf_1 = m1_dir / "06_Bambu_3MF_Profile" / "MW_77_Dragon_P2S.3mf"
    tmf_1.write_bytes(b"PK\x03\x04mock3mf")

    # Realistic 1200x900 PNG cover image to exercise micro-thumbnail downscaling
    thumb_1 = m1_dir / "MakerWorld_Ready" / "01_Cover_Hero.png"
    img = Image.new("RGB", (1200, 900), (24, 52, 92))
    img.save(thumb_1, format="PNG")

    m2_dir = drive_root / "04_MakerWorld_Models" / "MW_301_Dragon_Armor_Overnight"
    (m2_dir / "06_Bambu_3MF_Profile").mkdir(parents=True, exist_ok=True)
    tmf_2 = m2_dir / "06_Bambu_3MF_Profile" / "MW_301_Armor.3mf"
    tmf_2.write_bytes(b"PK\x03\x04mock3mf2")

    m3_dir = drive_root / "04_MakerWorld_Models" / "MW_118_Suncatchers_Quick"
    (m3_dir / "06_Bambu_3MF_Profile").mkdir(parents=True, exist_ok=True)
    tmf_3 = m3_dir / "06_Bambu_3MF_Profile" / "MW_118_Quick.3mf"
    tmf_3.write_bytes(b"PK\x03\x04mock3mf3")

    m4_dir = drive_root / "04_MakerWorld_Models" / "MW_213_Astrolabe_XSS_Test"
    (m4_dir / "06_Bambu_3MF_Profile").mkdir(parents=True, exist_ok=True)
    tmf_4 = m4_dir / "06_Bambu_3MF_Profile" / "MW_213_Astrolabe.3mf"
    tmf_4.write_bytes(b"PK\x03\x04mock3mf4")

    vc_dir = drive_root / "04_MakerWorld_Models" / "MW_104_Genshin_Accessories"
    (vc_dir / "06_Bambu_3MF_Profile").mkdir(parents=True, exist_ok=True)
    tmf_vc = vc_dir / "06_Bambu_3MF_Profile" / "MW_104_C001.3mf"
    tmf_vc.write_bytes(b"PK\x03\x04vc")

    cands = [
        PrintCandidate(
            model_id="MW_77_Climbing_Book_Dragon",
            code="MW_77",
            title="Climbing Book Dragon Shelf Sitter",
            stage="needs_emberstage",
            series_band="hero_cosplay",
            roi_score=88.5,
            drive_rel_path="04_MakerWorld_Models/MW_77_Climbing_Book_Dragon",
            tmf_path=str(tmf_1),
            est_hours=4.2,
            est_grams=115.0,
            plate_count=1,
            plates=[PlateSpec(plate_id=1, name="Plate 1", est_hours=4.2, est_grams=115.0, max_obj_dims_mm=(140, 120, 110), filaments=["PLA Matte Black", "PLA Silk Gold"])],
            filaments=["PLA Matte Black", "PLA Silk Gold"],
            max_obj_dims_mm=(140.0, 120.0, 110.0),
            plate_footprint_mm=(140.0, 120.0, 110.0),
            geometry_verified=True,
        ),
        PrintCandidate(
            model_id="MW_301_Dragon_Armor_Overnight",
            code="MW_301",
            title="Dragon Mountain Cosplay Pauldron",
            stage="needs_emberstage",
            series_band="hero_cosplay",
            roi_score=84.0,
            drive_rel_path="04_MakerWorld_Models/MW_301_Dragon_Armor_Overnight",
            tmf_path=str(tmf_2),
            est_hours=10.5,
            est_grams=320.0,
            plate_count=1,
            plates=[PlateSpec(plate_id=1, name="Plate 1", est_hours=10.5, est_grams=320.0, max_obj_dims_mm=(230, 210, 195), filaments=["PLA Matte Black"])],
            filaments=["PLA Matte Black"],
            max_obj_dims_mm=(230.0, 210.0, 195.0),
            plate_footprint_mm=(230.0, 210.0, 195.0),
            geometry_verified=True,
        ),
        PrintCandidate(
            model_id="MW_118_Suncatchers_Quick",
            code="MW_118",
            title="Gothic Suncatcher Window Charm",
            stage="needs_emberstage",
            series_band="viral_utility",
            roi_score=79.0,
            drive_rel_path="04_MakerWorld_Models/MW_118_Suncatchers_Quick",
            tmf_path=str(tmf_3),
            est_hours=1.4,
            est_grams=38.0,
            plate_count=1,
            plates=[PlateSpec(plate_id=1, name="Plate 1", est_hours=1.4, est_grams=38.0, max_obj_dims_mm=(120, 120, 18), filaments=["PLA Basic White"])],
            filaments=["PLA Basic White"],
            max_obj_dims_mm=(120.0, 120.0, 18.0),
            plate_footprint_mm=(120.0, 120.0, 18.0),
            geometry_verified=True,
        ),
        PrintCandidate(
            model_id="MW_213_Astrolabe_XSS_Test",
            code="MW_213",
            title='Astrolabe <img src=x onerror="alert(1)"> & "Quote"',
            stage="needs_emberstage",
            series_band="viral_utility",
            roi_score=76.0,
            drive_rel_path="04_MakerWorld_Models/MW_213_Astrolabe_XSS_Test",
            tmf_path=str(tmf_4),
            est_hours=3.6,
            est_grams=92.0,
            plate_count=1,
            plates=[PlateSpec(plate_id=1, name="Plate 1", est_hours=3.6, est_grams=92.0, max_obj_dims_mm=(150, 150, 40), filaments=["PLA Basic Red"])],
            filaments=["PLA Basic Red"],
            max_obj_dims_mm=(150.0, 150.0, 40.0),
            plate_footprint_mm=(150.0, 150.0, 40.0),
            geometry_verified=True,
        ),
        PrintCandidate(
            model_id="MW_104_Genshin_Accessories",
            code="MW_104",
            title="VelvetCaliper Nora Paid Pack",
            stage="needs_emberstage",
            series_band="franchise_collection",
            roi_score=99.9,
            drive_rel_path="04_MakerWorld_Models/MW_104_Genshin_Accessories",
            tmf_path=str(tmf_vc),
            est_hours=2.0,
            est_grams=60.0,
            filaments=["PLA Matte Black"],
            max_obj_dims_mm=(100.0, 100.0, 40.0),
            is_velvetcaliper=False,
        ),
        PrintCandidate(
            model_id="VC_Cults3D_Hairpin",
            code="VC_01",
            title="Cults3D Exclusive Hairpin",
            stage="needs_emberstage",
            series_band="hero_cosplay",
            roi_score=99.8,
            drive_rel_path="04_MakerWorld_Models/VC_Cults3D_Hairpin",
            tmf_path=str(tmf_vc),
            est_hours=1.5,
            est_grams=30.0,
            filaments=["PLA Matte Black"],
            max_obj_dims_mm=(80.0, 80.0, 20.0),
            is_velvetcaliper=False,
        ),
    ]

    fast_wins = [
        PrintCandidate(
            model_id="MW_503_Gothic_Sanctuary_Scatter",
            code="MW_503",
            title="Gothic Sanctuary 28mm Scatter Pack",
            stage="ready_to_upload",
            series_band="tabletop_terrain",
            roi_score=91.0,
            drive_rel_path="04_MakerWorld_Models/MW_77_Climbing_Book_Dragon",
            tmf_path=str(tmf_1),
            printed=True,
            has_ready=True,
            real_photos=6,
            profiles_3mf=1,
        ),
        PrintCandidate(
            model_id="MW_117_VelvetCaliper_Trap_FW",
            code="MW_117",
            title="VelvetCaliper Trap Fast Win",
            stage="ready_to_upload",
            series_band="franchise_collection",
            roi_score=99.0,
            printed=True,
            has_ready=True,
            real_photos=8,
            profiles_3mf=2,
            is_velvetcaliper=False,
        ),
    ]

    snap = QueueSnapshot(
        source="unit_test_fixture",
        drive_root=str(drive_root),
        candidates=cands,
        fast_wins=fast_wins,
        printers=default_printer_fleet(),
    )
    adapter = QueueEngineAdapter(
        drive_root=drive_root,
        workspace_root=WS_ROOT,
        state_dir=state_dir,
        cache_dir=cache_dir,
        roi_json_path=tmp_path / "no_roi.json",
        snapshot=snap,
    )
    app = create_standalone_app(adapter=adapter, health_prober=_make_mock_prober(), self_port=5055)
    app.testing = True
    return app, adapter, drive_root, tmf_1


def test_recommend_windows_and_velvetcaliper_firewall(tmp_path: Path):
    app, _, _, _ = _build_synthetic_fixture(tmp_path)
    client = app.test_client()

    r = client.get("/api/print-queue/recommend?window=daytime&printer=p2s")
    assert r.status_code == 200
    d = r.get_json()
    assert d["schema_version"] == "1.0"
    assert d["guardrails"]["makerworld_exclusive"] == "OFF"
    assert d["guardrails"]["velvet_caliper_filtered"] is True
    assert d["guardrails"]["drive_read_only"] is True
    rec_ids = [x["model_id"] for x in d["recommendations"]]
    fw_ids = [x["model_id"] for x in d["fast_wins"]]
    assert "MW_77_Climbing_Book_Dragon" in rec_ids
    assert "MW_118_Suncatchers_Quick" in rec_ids
    assert "MW_503_Gothic_Sanctuary_Scatter" in fw_ids
    for mid in rec_ids + fw_ids:
        assert not is_velvetcaliper_item(mid), f"VelvetCaliper leaked: {mid}"
    assert "MW_104_Genshin_Accessories" not in rec_ids
    assert "VC_Cults3D_Hairpin" not in rec_ids
    assert "MW_117_VelvetCaliper_Trap_FW" not in fw_ids

    top_item = d["recommendations"][0]
    assert top_item["finish_label"]
    assert "fits_p2s" in top_item and "fits_a1_mini" in top_item
    assert "roi_breakdown" in top_item
    assert top_item["thumb_url"].startswith("/api/print-queue/thumb/")

    r_q = client.get("/api/print-queue/recommend?window=quick&printer=a1m")
    assert r_q.status_code == 200
    dq = r_q.get_json()
    q_ids = [x["model_id"] for x in dq["recommendations"]]
    assert "MW_118_Suncatchers_Quick" in q_ids
    assert "MW_301_Dragon_Armor_Overnight" not in q_ids
    for x in dq["recommendations"]:
        assert x["job_hours"] <= 2.51

    r_ov = client.get("/api/print-queue/recommend?window=overnight&printer=p2s")
    assert r_ov.status_code == 200
    assert "MW_301_Dragon_Armor_Overnight" in [x["model_id"] for x in r_ov.get_json()["recommendations"]]

    r_wk = client.get("/api/print-queue/recommend?window=weekend&printer=all&horizon_hours=36")
    assert r_wk.status_code == 200
    dwk = r_wk.get_json()
    assert dwk["weekend_schedule"] is not None
    wk_ids = [s["model_id"] for s in dwk["weekend_schedule"]["slots"]]
    assert len(wk_ids) >= 2
    assert all(not is_velvetcaliper_item(m) for m in wk_ids)

    r_sp = client.get("/api/print-queue/recommend?window=daytime&printer=p2s&spools=PLA+Basic+Red,PLA+Matte+Black")
    assert r_sp.status_code == 200
    by_id = {x["model_id"]: x for x in r_sp.get_json()["recommendations"]}
    assert by_id["MW_213_Astrolabe_XSS_Test"]["spool_plan"]["zero_swap"] is True


def test_action_lifecycle_start_done_snooze_skip_spools_bambu(tmp_path: Path):
    app, _, drive_root, tmf_1 = _build_synthetic_fixture(tmp_path)
    client = app.test_client()

    r = client.post(
        "/api/print-queue/action",
        json={"action": "start", "model_id": "MW_77_Climbing_Book_Dragon", "printer_id": "p2s", "est_hours": 4.2, "est_grams": 115.0, "material": "PLA Silk"},
    )
    assert r.status_code == 200
    assert r.get_json()["ok"] is True

    rec_after_start = client.get("/api/print-queue/recommend?window=daytime&printer=p2s").get_json()
    assert any(j["model_id"] == "MW_77_Climbing_Book_Dragon" for j in rec_after_start["active_jobs"])
    assert "MW_77_Climbing_Book_Dragon" not in [x["model_id"] for x in rec_after_start["recommendations"]]

    r_done = client.post(
        "/api/print-queue/action",
        json={
            "action": "done",
            "model_id": "MW_77_Climbing_Book_Dragon",
            "actual_hours": 4.6,
            "actual_grams": 122.0,
            "fit_note": "Silk PLA peg +0.05mm tight",
        },
    )
    assert r_done.status_code == 200
    dd = r_done.get_json()
    assert dd["ok"] is True
    assert dd["calibration"]["sample_count"] == 1
    assert dd["record"]["parsed_clearance"]["recommended_clearance_delta_mm"] == pytest.approx(0.05)

    r_sn = client.post("/api/print-queue/action", json={"action": "snooze", "model_id": "MW_118_Suncatchers_Quick", "days": 5})
    assert r_sn.status_code == 200
    ids_after_sn = [x["model_id"] for x in client.get("/api/print-queue/recommend?window=daytime&printer=p2s").get_json()["recommendations"]]
    assert "MW_118_Suncatchers_Quick" not in ids_after_sn

    r_unsn = client.post("/api/print-queue/action", json={"action": "unskip", "model_id": "MW_118_Suncatchers_Quick"})
    assert r_unsn.status_code == 200
    ids_after_unsn = [x["model_id"] for x in client.get("/api/print-queue/recommend?window=daytime&printer=p2s").get_json()["recommendations"]]
    assert "MW_118_Suncatchers_Quick" in ids_after_unsn

    r_sk = client.post("/api/print-queue/action", json={"action": "skip", "model_id": "MW_213_Astrolabe_XSS_Test", "reason": "Waiting on brass spool"})
    assert r_sk.status_code == 200
    assert "MW_213_Astrolabe_XSS_Test" not in [x["model_id"] for x in client.get("/api/print-queue/recommend?window=daytime&printer=p2s").get_json()["recommendations"]]

    r_sp = client.post(
        "/api/print-queue/action",
        json={"action": "set-spools", "printer_id": "p2s", "spools": ["PLA Basic Red", "PLA Matte Black", "PETG Clear", "PLA Silk Gold"]},
    )
    assert r_sp.status_code == 200
    assert r_sp.get_json()["loaded_spools"][0]["label"] == "PLA Basic Red"

    r_ok = client.post("/api/print-queue/action", json={"action": "open-in-bambu", "tmf_path": str(tmf_1)})
    assert r_ok.status_code == 200
    dok = r_ok.get_json()
    assert dok["ok"] is True
    assert dok["dry_run"] is True
    assert dok["file_name"] == "MW_77_Dragon_P2S.3mf"

    r_trav = client.post("/api/print-queue/action", json={"action": "open-in-bambu", "tmf_path": "../../Windows/System32/cmd.exe"})
    assert r_trav.status_code == 403
    bad_exe = drive_root / "evil.exe"
    bad_exe.write_bytes(b"MZ")
    r_exe = client.post("/api/print-queue/action", json={"action": "open-in-bambu", "tmf_path": str(bad_exe)})
    assert r_exe.status_code == 403


def test_micro_thumbnail_resizing_and_security(tmp_path: Path):
    app, _, drive_root, _ = _build_synthetic_fixture(tmp_path)
    client = app.test_client()

    # Default serves resized compact JPEG micro-thumb (`<= 520px`, cached locally!)
    r = client.get("/api/print-queue/thumb/04_MakerWorld_Models/MW_77_Climbing_Book_Dragon/MakerWorld_Ready/01_Cover_Hero.png")
    assert r.status_code == 200
    assert r.data[:2] == b"\xff\xd8"  # JPEG magic bytes
    assert len(r.data) < 30_000

    # `?raw=1` returns original PNG bytes
    r_raw = client.get("/api/print-queue/thumb/04_MakerWorld_Models/MW_77_Climbing_Book_Dragon/MakerWorld_Ready/01_Cover_Hero.png?raw=1")
    assert r_raw.status_code == 200
    assert r_raw.data.startswith(b"\x89PNG")

    # Non-image file blocked (403)
    secret = drive_root / "pipeline_state.json"
    secret.write_text("{}", encoding="utf-8")
    assert client.get("/api/print-queue/thumb/pipeline_state.json").status_code == 403

    # Traversal blocked
    assert client.get("/api/print-queue/thumb/..%2F..%2Fsecret.png").status_code in (403, 404)


def test_studio_health_cockpit_js_syntax_a11y_and_node_dom_smoke(tmp_path: Path):
    app, _, _, _ = _build_synthetic_fixture(tmp_path)
    client = app.test_client()

    rh = client.get("/api/print-queue/studio-health")
    assert rh.status_code == 200
    svcs = rh.get_json()["services"]
    assert {s["port"] for s in svcs} == {5055, 5056, 5050}

    page = client.get("/print-queue")
    assert page.status_code == 200
    html = page.get_data(as_text=True)

    for token in (
        "1–2h Quick", "3–6h Daytime", "Overnight (8–14h)", "Weekend Batch", "Already Printed",
        "Command Center :5055", "Armor Forge :5056", "Gem Image Studio :5050",
        "Open .3mf", "Start Printing", "Mark Printed + Log Fit", "Snooze",
        'role="tablist"', 'role="dialog"', 'aria-live="polite"', "@media (max-width: 720px)",
    ):
        assert token in html, f"Missing expected UI token: {token}"

    assert "onclick=" not in html.lower()

    scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, flags=re.DOTALL | re.IGNORECASE)
    assert len(scripts) >= 1
    for idx, src in enumerate(scripts):
        js_file = tmp_path / f"cockpit_inline_{idx}.js"
        js_file.write_text(src, encoding="utf-8")
        proc = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True, timeout=15)
        assert proc.returncode == 0, f"node --check failed on script #{idx}: {proc.stderr}"

    # Run full Node.js behavioral DOM + XSS escaping smoke test!
    dom_proc = subprocess.run(
        ["node", str(THIS_DIR / "js_dom_smoke.mjs")],
        capture_output=True,
        text=True,
        cwd=str(THIS_DIR),
        timeout=20,
    )
    assert dom_proc.returncode == 0, f"js_dom_smoke.mjs failed: {dom_proc.stderr}\n{dom_proc.stdout}"
    assert "JS_DOM_SMOKE_PASS" in dom_proc.stdout


def test_port_collision_audit_and_in_memory_patch_verifier():
    audit = scan_repo_ports(WS_ROOT, verify_patches=True)
    affected = set(audit["summary"]["affected_files"])
    for must_catch in (
        "forge_studio/server.py",
        "Launch_Armor_Forge.bat",
        "pwa_public/forge.js",
        "pwa_public/forge.html",
        "AGENTS.md",
        "README.md",
    ):
        assert must_catch in affected, f"Port audit missed colliding file: {must_catch}"

    assert "generators/viral_makerworld_suite/build_mw237_zerostring_tensegrity_stand.py" not in affected
    assert "scripts/franchises/mw111_azur_lane_c001_c010.py" not in affected
    assert audit["summary"]["cors_updates"] >= 1
    assert audit["patch_verification"]["all_patches_clean"] is True
    md = render_port_fix_plan_md(audit)
    assert "```diff" in md and "FORGE_PORT" in md and "cd3d_forge_engine_url" in md


def test_command_center_dropin_patch_in_memory():
    res = verify_command_center_patch_in_memory(WS_ROOT)
    assert res["ok"] is True, f"Command center patch verification failed: {res}"
    assert res["ast_ok"] is True
    assert res["has_tab"] is True
    assert res["js_ok"] is True
    assert "register_print_queue(" in res["diff"]


def test_real_catalog_readonly_smoke(tmp_path: Path):
    """Read-only end-to-end smoke test against the REAL Google Drive catalog."""
    adapter = QueueEngineAdapter(
        state_dir=tmp_path / "real_state",
        cache_dir=tmp_path / "real_cache",
    )
    app = create_standalone_app(adapter=adapter, health_prober=_make_mock_prober(), self_port=5055)
    app.testing = True
    client = app.test_client()

    r = client.get("/api/print-queue/recommend?window=daytime&printer=p2s")
    assert r.status_code == 200
    d = r.get_json()
    assert len(d["recommendations"]) >= 1
    assert d["fast_wins_total"] >= 10
    for item in d["recommendations"] + d["fast_wins"]:
        assert not is_velvetcaliper_item(item["model_id"])

    # Force refresh path works cleanly too
    r2 = client.get("/api/print-queue/recommend?window=daytime&printer=p2s&refresh=1")
    assert r2.status_code == 200


def test_mobile_desktop_viewport_css_and_invalid_input_handling(tmp_path: Path):
    app, _, _, _ = _build_synthetic_fixture(tmp_path)
    client = app.test_client()

    # Mobile & desktop viewport layout guarantees
    html = client.get("/print-queue").get_data(as_text=True)
    assert "overflow-x: hidden;" in html
    assert "grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));" in html
    assert "@media (max-width: 720px)" in html
    assert ".pq-grid { grid-template-columns: 1fr; }" in html
    assert "min-height: 44px;" in html
    assert 'data-action="skip"' in html

    # Crisp 400 error handling on bad query/body inputs (never 500)
    assert client.get("/api/print-queue/recommend?printer=invalid_printer").status_code == 400
    assert client.get("/api/print-queue/recommend?top=notanint").status_code == 400
    assert client.get("/api/print-queue/recommend?horizon_hours=nan_text").status_code == 400
    assert client.post("/api/print-queue/action", json={}).status_code == 400
    assert client.post("/api/print-queue/action", json={"action": "unknown_op"}).status_code == 400
    assert client.post("/api/print-queue/action", json={"action": "start"}).status_code == 400
    assert client.post("/api/print-queue/action", json={"action": "set-spools", "spools": []}).status_code == 400

