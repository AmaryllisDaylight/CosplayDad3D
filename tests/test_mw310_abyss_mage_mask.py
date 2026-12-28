"""Fast offline unit tests for graduated MW_310 Genshin Impact Abyss Mage Mask CAD recipe."""

from __future__ import annotations

import ast
import importlib.util
import sys
from pathlib import Path

import numpy as np


def _mw310_path() -> Path:
    return Path(__file__).resolve().parent.parent / "models" / "hero_props" / "build_mw310_abyss_mage_mask.py"


def _load_mw310_module():
    path = _mw310_path()
    spec = importlib.util.spec_from_file_location("build_mw310_abyss_mage_mask", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_mw310_zero_lab_imports():
    """Graduated model recipes must never import from `labs/` or `cosplaydad.labs.autolab`."""
    tree = ast.parse(_mw310_path().read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(("labs", "cosplaydad.labs")), f"Forbidden lab import: {alias.name}"
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(("labs", "cosplaydad.labs")), f"Forbidden lab import: {node.module}"


def test_mw310_blueprint_symmetry_and_plague_beak_projection():
    m = _load_mw310_module()
    bp = m.get_locked_blueprint()
    assert "front" in bp and "side" in bp

    builder = m.AbyssMageMaskMW310(params=m.MW310Params(), blueprint=bp)

    # Exact bilateral symmetry along X = 0 across sample heights
    zs = np.linspace(builder.z_bot_mm + 10.0, builder.z_top_mm - 10.0, 25)
    xs = np.full_like(zs, 24.0)
    P_pos = builder.eval_mid_surface(xs, zs)
    P_neg = builder.eval_mid_surface(-xs, zs)
    np.testing.assert_allclose(P_pos[:, 0], -P_neg[:, 0], atol=1e-6)
    np.testing.assert_allclose(P_pos[:, 1], P_neg[:, 1], atol=1e-6)
    np.testing.assert_allclose(P_pos[:, 2], P_neg[:, 2], atol=1e-6)

    # Short plague-doctor beak projects cleanly forward (-Y) past nasal bridge!
    P_bridge = builder.eval_mid_surface(np.array([0.0]), np.array([builder.z_bot_mm + 0.56 * builder.H]))[0]
    P_beak_tip = builder.eval_mid_surface(np.array([0.0]), np.array([builder.z_bot_mm + 0.05 * builder.H]))[0]
    beak_forward_proj = float(P_bridge[1] - P_beak_tip[1])
    assert beak_forward_proj >= 40.0, f"Short plague beak projection too shallow: {beak_forward_proj:.1f} mm"


def test_mw310_watertight_shell_genus_lock_and_tripod_bed():
    m = _load_mw310_module()
    # Fast coarse-mesh smoke check of base shell + eyes + 2 pre-slotted hidden temple bridges!
    p = m.MW310Params(
        n_phi_half=72,
        n_r_inner=24,
        n_rim_arc=6,
        include_bridges=True,
        include_makers_mark=False,
    )
    builder = m.AbyssMageMaskMW310(params=p)
    m_anat, aud = builder.build_mask_anatomical()
    assert aud["open_edges"] == 0
    assert aud["nonmanifold_edges"] == 0
    assert aud["islands"] == 1
    assert aud["genus"] == 4  # 2 eyes + 2 pre-slotted temple bridges!

    # Verify 19.3-deg 3-point PEI tripod bed orientation sits cleanly at Z = 0 and fits 256^3 mm
    m_bed = m.orient_for_tripod_print(m_anat, recline_deg=p.bed_recline_deg, shave_mm=p.bed_shave_mm)
    aud_bed = m.audit_manifold(m_bed, "test_mw310_bed", expected_islands=1)
    assert aud_bed["genus"] == 4
    assert aud_bed["bounds_min"][2] >= -0.05 and aud_bed["bounds_min"][2] <= 0.05
    assert all(e <= 254.0 for e in aud_bed["extents_mm"])
