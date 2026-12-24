"""Fast offline unit tests for graduated MW_304A Jester Mask V2 (Universal Adult M-XL) CAD recipe."""

from __future__ import annotations

import ast
import importlib.util
import sys
from pathlib import Path

import numpy as np


def _mw304a_path() -> Path:
    return Path(__file__).resolve().parent.parent / "models" / "hero_props" / "build_mw304a_jester_mask.py"


def _load_mw304a_module():
    path = _mw304a_path()
    spec = importlib.util.spec_from_file_location("build_mw304a_jester_mask", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_mw304a_zero_lab_imports():
    """Graduated model recipes must never import from `labs/` or `cosplaydad.labs.autolab`."""
    tree = ast.parse(_mw304a_path().read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(("labs", "cosplaydad.labs")), f"Forbidden lab import: {alias.name}"
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(("labs", "cosplaydad.labs")), f"Forbidden lab import: {node.module}"


def test_mw304a_blueprint_defaults_and_surface_symmetry():
    m = _load_mw304a_module()
    bp = m.get_locked_blueprint()
    assert {"front", "side", "back"}.issubset(bp.keys())

    p = m.MaskParams()
    # Universal Adult M-XL & Smooth Porcelain Gold Master locks
    assert p.px_to_mm >= 0.355
    assert p.include_straps is True
    assert p.include_breath_slits is False
    assert p.include_makers_mark is True
    assert p.lip_rim_mm == 0.0 and p.chin_boss_mm == 0.0 and p.lip_hollow_mm == 0.0
    assert p.paint_inlay_recess_mm == 0.0

    builder = m.JesterMask304A(params=p, blueprint=bp)

    # Exact bilateral X-symmetry across mid-face heights
    zs = np.linspace(builder.z_chin + 25.0, builder.z_crown - 25.0, 21)
    xs = np.full_like(zs, 26.0)
    P_pos = builder.eval_mid_surface(xs, zs)
    P_neg = builder.eval_mid_surface(-xs, zs)
    np.testing.assert_allclose(P_pos[:, 0], -P_neg[:, 0], atol=1e-6)
    np.testing.assert_allclose(P_pos[:, 1], P_neg[:, 1], atol=1e-6)
    np.testing.assert_allclose(P_pos[:, 2], P_neg[:, 2], atol=1e-6)

    # Sculpted anime nose peak projects cleanly forward (-Y) past brow bridge
    z_nose_scan = np.linspace(builder.z_eye - 55.0, builder.z_eye - 25.0, 41)
    P_nose_scan = builder.eval_mid_surface(np.zeros_like(z_nose_scan), z_nose_scan)
    y_nose_tip = float(P_nose_scan[:, 1].min())
    P_brow = builder.eval_mid_surface(np.array([0.0]), np.array([builder.z_eye + 15.0]))[0]
    assert float(P_brow[1] - y_nose_tip) >= 10.0, f"Nose projection too flat: {float(P_brow[1] - y_nose_tip):.2f} mm"


def test_mw304a_watertight_genus_lock_mxl_width_and_256_diag_bed():
    m = _load_mw304a_module()
    # Fast coarse-resolution smoke build: shell + pre-trimmed horns + solid grin + open eyes + 4 hidden bridges
    p = m.MaskParams(
        n_phi=180,
        n_r_inner=36,
        n_rim_arc=8,
        horn_n_u=48,
        horn_n_circ=36,
        engraver_ppm=3.6,
        include_straps=True,
        include_breath_slits=False,
        include_makers_mark=False,
    )
    builder = m.JesterMask304A(params=p)
    m_anat, aud = builder.build_mask_anatomical()
    assert aud["open_edges"] == 0
    assert aud["nonmanifold_edges"] == 0
    assert aud["islands"] == 1
    assert aud["genus"] == 6  # 2 open cat-eyes + 4 pre-slotted rear-tucked Footman strap bridges
    assert aud["extents_mm"][0] >= 184.0, f"Universal M-XL outer width too narrow: {aud['extents_mm'][0]}"

    # Verify 45-deg diagonal 256mm bed orientation sits cleanly at Z = 0 and fits Bambu 256^3 mm
    m_diag = m.orient_for_256_diagonal(m_anat, recline_deg=44.0, shave_chin_mm=p.bed_shave_chin_mm)
    aud_diag = m.audit_manifold(m_diag, "test_mw304a_256diag", expected_islands=1)
    assert aud_diag["genus"] == 6
    assert -0.05 <= aud_diag["bounds_min"][2] <= 0.05
    assert all(e <= 254.0 for e in aud_diag["extents_mm"]), f"Exceeds 256mm bed: {aud_diag['extents_mm']}"

    # Verify flat eye mesh retainers print flat at Z = 0 with genus == 1
    m_eye_r = builder.build_flat_mesh_retainer(builder.eye_polys[-1])
    aud_eye = m.audit_manifold(m_eye_r, "test_mw304a_eye_retainer", expected_islands=1)
    assert aud_eye["genus"] == 1
    assert -0.05 <= aud_eye["bounds_min"][2] <= 0.05
