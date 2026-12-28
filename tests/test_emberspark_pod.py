"""Unit tests for graduated EmberSpark 32 wireless ESP32 micro-light pod SDK (`cosplaydad.cad.parts.emberspark_pod`)."""

from __future__ import annotations

import ast
from pathlib import Path

import manifold3d as mf

from cosplaydad.cad import dfam, parts
from cosplaydad.cad.parts import emberspark_pod as ep


def test_emberspark_pod_facade_and_watertight_geometry() -> None:
    assert parts.emberspark_pod is ep
    assert dfam.emberspark_pod is ep
    assert callable(dfam.build_micro_pod_body)
    assert callable(dfam.build_micro_pod_base_cap)
    assert callable(dfam.build_micro_bay_cutter)

    body = ep.build_micro_pod_body()
    cap = ep.build_micro_pod_base_cap(with_maker_mark=True)
    bay = ep.build_micro_bay_cutter()
    dome = ep.build_standalone_dome_diffuser()

    for m, min_vol in ((body, 1000.0), (cap, 400.0), (bay, 5000.0), (dome, 400.0)):
        assert m.status() == mf.Error.NoError
        assert not m.is_empty()
        assert m.volume() > min_vol

    # Zero-clash internal crossed-axis XIAO ESP32-C3 + 401520 LiPo + WS2812B stack check!
    clearance = ep.verify_internal_hardware_clearance(body, cap)
    assert clearance["zero_clash"] is True, f"Internal hardware clash detected: {clearance}"


def test_graduated_model_recipes_parse_cleanly() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    graduated = [
        repo_root / "models" / "hero_props" / "build_mw313_arlecchino_brooch.py",
        repo_root / "models" / "weapons" / "build_mw309_favonius_sword.py",
        repo_root / "models" / "hero_props" / "build_mw312_rina_mask_8in_lcd.py",
        repo_root / "models" / "hero_props" / "build_mw312_rina_mask_lowtech.py",
        repo_root / "models" / "terrain" / "build_mw504_emberspark6_pack.py",
    ]
    for p in graduated:
        assert p.is_file(), f"Missing graduated recipe: {p}"
        ast.parse(p.read_text(encoding="utf-8"))
