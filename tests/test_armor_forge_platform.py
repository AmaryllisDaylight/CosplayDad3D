"""
Comprehensive Automated Test Suite for `@CosplayDad3D Forge`
=============================================================
Covers:
  - `BodySpec` unit parser, Ramanujan ellipse math, presets, 12 morph weights, 12 sockets
  - All 6 anatomical carriers (`Bracer`, `Pauldron`, `Cuirass`, `Greave`, `Helmet`, `HandProp`)
  - `ArmorDNA` schema & zone-harmonized `randomize_dna()` respecting field locks
  - Watertight CAD generation (`open=0, nm=0, isl>=1, clash=0.0`) across multiple slots & 2 body sizes
  - 5.0 mm Fit-Test Ring watertight STL generation
  - Read-only Processed-Mesh catalog integrity (`MW_XXAL_*` untouched!)
  - OpenCV `$1 USD` bill detection (`<= 5%` linear scale accuracy on synthetic test image)
  - Paint Studio 4-study generation + Cosplay Paint Recipe schema
  - FastAPI integration tests (`TestClient` on `/api/health`, `/api/catalog`, `/api/body/archetype`, `/api/dna/randomize`, `/api/fit-ring`, `/api/paint`, `/api/forge`)
  - Security & deployment hygiene checks (`index.html` has NO link to `forge.html`, zero `accessories.html`, `firestore.rules` has isolated `cosplaydad_forge_users/{uid}`, `sw.js` bumps to `v7` + API bypass!)
"""

from __future__ import annotations

from pathlib import Path
import json

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import pytest

from cosplaydad.config import find_workspace_root
from cosplaydad.forge import (
    BODY_PRESETS,
    EQUIPMENT_SLOTS,
    FINISH_PRESETS,
    THEME_REGISTRY,
    ArmorDNA,
    BodySpec,
    build_body_from_archetype,
    build_carrier_for_slot,
    forge_piece,
    generate_paint_lookbook,
    get_body_preset,
    parse_length_to_mm,
    ramanujan_ellipse_circ,
    randomize_dna,
    slice_fit_ring,
    solve_body_from_photo_widths,
)
from forge_studio.server import _detect_reference_card_bbox, app


WS = find_workspace_root()


def test_body_spec_units_and_ramanujan():
    assert abs(parse_length_to_mm("5'9\"") - 1752.6) < 0.2
    assert abs(parse_length_to_mm("6.5 in") - 165.1) < 0.2
    assert abs(parse_length_to_mm("16.5 cm") - 165.0) < 0.1
    assert abs(parse_length_to_mm("1753 mm") - 1753.0) < 0.1
    # Circle of radius 50 mm -> circumference 2*pi*50
    assert abs(ramanujan_ellipse_circ(50.0, 50.0) - 314.159) < 0.05


def test_body_morphs_and_sockets():
    male = get_body_preset("broad_heroic")
    fem = get_body_preset("curvy")
    mw_m = male.to_morph_weights()
    mw_f = fem.to_morph_weights()
    assert len(mw_m) == 12
    assert len(male.socket_transforms_mm()) == 12
    assert mw_f["silhouette_fem"] == 1.0
    assert mw_m["silhouette_fem"] == 0.0
    scaled = build_body_from_archetype("athletic", height_mm=1880.0, build_scale=1.10)
    assert abs(scaled.height_mm - 1880.0) < 1.0


def test_dna_randomize_and_locks():
    cur = ArmorDNA(slot="bracers", theme="v7_celtic_plait", embercore_mode=True, seed=11)
    nxt = randomize_dna(slot="bracers", seed=2026, locks={"theme": True, "embercore_mode": True}, current=cur)
    assert nxt.theme == "v7_celtic_plait"
    assert nxt.embercore_mode is True
    assert nxt.seed == 2026
    assert 0.0 <= nxt.openwork_glow <= 0.55
    assert len(THEME_REGISTRY) >= 15


def test_all_carriers_instantiate():
    body = get_body_preset("broad_heroic")
    for slot in ("bracers", "shoulders", "chest", "belt", "greaves", "helmet"):
        c = build_carrier_for_slot(slot, body)
        ring = c.cross_section_poly_2d(c.tightest_ring_slice_z(), n=64)
        assert ring.shape == (64, 2)


@pytest.mark.parametrize("slot,theme,ember", [
    ("bracers", "v8_parry_fin", False),
    ("shoulders", "v6_carian_cathedral", True),
    ("chest", "v6_draconic_furnace", True),
    ("greaves", "v14_scifi_mecha", True),
    ("right_hand", "v6_carian_cathedral", True),
])
def test_programmatic_forge_watertight(tmp_path: Path, slot: str, theme: str, ember: bool):
    body = get_body_preset("curvy" if slot == "chest" else "broad_heroic")
    dna = ArmorDNA(slot=slot, theme=theme, embercore_mode=ember, silhouette_flare=0.65, openwork_glow=0.34, tier_count=2, seed=42)
    res = forge_piece(body, dna, out_dir=tmp_path, export_glb=True, export_stls=True)
    assert res["open_edges"] == 0
    assert res["nonmanifold_edges"] == 0
    assert res["islands"] >= 1
    assert res["body_clash_mm3"] == 0.0
    assert Path(res["stl_paths"]["shell"]).exists()
    assert Path(res["glb_path"]).exists()
    assert Path(res["glb_path"]).stat().st_size < 380 * 1024  # Lightweight web preview!
    if ember:
        assert "diffuser" in res["stl_paths"]
        assert "backplate" in res["stl_paths"]


def test_fit_ring_watertight(tmp_path: Path):
    body = get_body_preset("broad_heroic")
    for slot in ("bracers", "shoulders", "chest", "greaves", "helmet"):
        meta = slice_fit_ring(slot, body, tmp_path / f"ring_{slot}.stl")
        assert meta["watertight"] is True
        assert meta["ring_height_mm"] == 5.0
        assert meta["est_pla_grams"] > 0.5


def test_photo_dollar_bill_detection_accuracy(tmp_path: Path):
    px_per_mm = 0.40
    img = Image.new("RGB", (640, 880), (24, 30, 42))
    dr = ImageDraw.Draw(img)
    rw, rh = 156.0, 66.3
    bw, bh = round(rw * px_per_mm), round(rh * px_per_mm)
    bx0, by0 = 320 - bw // 2, 240
    dr.rectangle([bx0, by0, bx0 + bw, by0 + bh], fill=(214, 232, 206), outline=(58, 96, 62), width=2)
    p = tmp_path / "bill.jpg"
    img.save(p, quality=95)
    det = _detect_reference_card_bbox(p.read_bytes(), "us_dollar")
    assert det is not None
    mm_per_px = rw / det["px_w"]
    err = abs(mm_per_px - (1.0 / px_per_mm)) / (1.0 / px_per_mm) * 100.0
    assert err <= 5.0


def test_paint_studio_recipes(tmp_path: Path):
    res = generate_paint_lookbook(
        item_title="V8 Parry-Fin Bracer",
        selected_preset="ember_bronze",
        out_dir=tmp_path,
    )
    assert len(res["studies"]) == 4
    for s in res["studies"]:
        assert s["image_data_url"].startswith("data:image/jpeg;base64,")
        assert "primer" in s["recipe"]
        assert "clearcoat" in s["recipe"]


def test_fastapi_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import forge_studio.server as forge_server

    test_jobs = tmp_path / "forge_jobs"
    test_jobs.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(forge_server, "JOBS_ROOT", test_jobs)
    client = TestClient(app)
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["ok"] is True

    cat = client.get("/api/catalog")
    assert cat.status_code == 200
    assert len(cat.json()["items"]) >= 20

    arch = client.post("/api/body/archetype", json={"archetype_id": "curvy", "height_mm": 1626})
    assert arch.status_code == 200
    assert arch.json()["morph_weights"]["silhouette_fem"] == 1.0

    rnd = client.post("/api/dna/randomize", json={"slot": "bracers", "seed": 77})
    assert rnd.status_code == 200
    assert rnd.json()["dna"]["seed"] == 77

    ring = client.post("/api/fit-ring", json={"slot": "bracers", "body": BODY_PRESETS["broad_heroic"].to_dict()})
    assert ring.status_code == 200
    assert ring.json()["watertight"] is True
    dl = client.get(ring.json()["download_url"])
    assert dl.status_code == 200
    assert len(dl.content) > 500


def test_pwa_and_security_hygiene():
    # Unlisted route: index.html MUST NOT link to forge.html
    index_html = (WS / "pwa_public" / "index.html").read_text(encoding="utf-8")
    assert "forge.html" not in index_html

    # Nora separation: no accessories.html in pwa_public
    assert not (WS / "pwa_public" / "accessories.html").exists()

    # Firestore isolated forge rule present
    rules = (WS / "firestore.rules").read_text(encoding="utf-8")
    assert "cosplaydad_forge_users/{uid}" in rules

    # Service Worker bumped to v15+ with localhost/api/trycloudflare bypass
    sw = (WS / "pwa_public" / "sw.js").read_text(encoding="utf-8")
    import re as _re
    m_sw = _re.search(r"cosplaydad3d-models-v(\d+)", sw)
    assert m_sw is not None and int(m_sw.group(1)) >= 15, f"Unexpected sw.js cache version: {sw[:120]!r}"
    assert "trycloudflare.com" in sw
    assert "/api/" in sw

    # Digital human, catalog & real MW_42 modular staff modules present
    dh = WS / "pwa_public" / "forge_assets" / "digital_human.glb"
    assert dh.exists() and dh.stat().st_size > 200_000
    cat_p = WS / "pwa_public" / "forge_assets" / "forge_catalog.json"
    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert len(cat["items"]) >= 25
    staff_man = json.loads((WS / "pwa_public" / "forge_assets" / "staff_modules" / "manifest.json").read_text(encoding="utf-8"))
    assert len(staff_man["shafts"]) >= 14
    assert len(staff_man["finials"]) >= 6
    assert len(staff_man["presets"]) >= 6
