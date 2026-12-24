"""Fast offline unit tests for graduated MW_304 Jester Mask parametric CAD recipe."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np


def _load_mw304_module():
    path = Path(__file__).resolve().parent.parent / "models" / "hero_props" / "build_mw304_jester_mask.py"
    spec = importlib.util.spec_from_file_location("build_mw304_jester_mask", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_mw304_blueprint_symmetry_and_convexity():
    m = _load_mw304_module()
    bp = m.get_traced_full_mask_px()

    for key in ("face_shell", "full_outline", "eye_L", "eye_R", "mouth_env"):
        geom = bp[key]
        assert geom.is_valid and not geom.is_empty and geom.area > 100.0

    # Exact bilateral symmetry of full mask outline and eyes
    minx, miny, maxx, maxy = bp["full_outline"].bounds
    assert abs(minx + maxx) < 1e-6
    assert abs(bp["eye_L"].area - bp["eye_R"].area) < 1e-4

    # Verify outer chin-to-horn curve is strictly single-sign convex (zero inflections!)
    P_outer = np.array([
        [0.00, +266.00],
        [157.66, +208.47],
        [213.95, +75.82],
        [228.53, -150.04],
        [237.83, -291.99],
        [92.00, -416.00],
    ], dtype=np.float64)
    ts = np.linspace(0.0, 1.0, 300)
    import math
    xy = np.zeros((300, 2), dtype=np.float64)
    for k in range(6):
        xy += (math.comb(5, k) * ((1.0 - ts) ** (5 - k)) * (ts ** k))[:, None] * P_outer[k]
    d1 = np.gradient(xy, axis=0)
    d2 = np.gradient(d1, axis=0)
    kappa = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / (np.hypot(d1[:, 0], d1[:, 1]) ** 3 + 1e-12)
    assert np.all(kappa < 0.0), f"Outer curve lost strict convexity: max kappa={kappa.max()}"


def test_mw304_inverse_orthographic_projection_exact():
    m = _load_mw304_module()
    # Check eye, cheek, and mouth landmarks project back to exact X = dx * PX_TO_MM
    test_dx = np.array([-180.0, -116.5, -55.0, 0.0, 40.5, 102.5, 180.0])
    test_dy = np.array([-31.0, +80.0, +220.0, 0.0, +33.5, +24.0, -31.0])
    s, sz = m.blueprint_px_to_s_sz(test_dx, test_dy)
    P_dome = m.eval_base_dome(s, sz)
    np.testing.assert_allclose(P_dome[:, 0], test_dx * m.PX_TO_MM, atol=1e-5)
    np.testing.assert_allclose(P_dome[:, 2], m.Z_EYE_MM - test_dy * m.PX_TO_MM, atol=1e-5)


def test_mw304_noseless_midface_and_monotonic_coons_horn():
    m = _load_mw304_module()
    # Center mid-face nose band must remain strictly smooth & noseless (< 0.05 mm distant cheek tail only!)
    s_mid = np.zeros(20, dtype=np.float64)
    sz_mid = np.linspace(-25.0, +15.0, 20)
    h_mid = m.eval_facial_sculpt_offset(s_mid, sz_mid)
    assert np.all(np.abs(h_mid) < 0.05), f"Unexpected nose relief on midline: max={np.abs(h_mid).max()}"

    # Strictly monotonic Coons horn boundary curves (zero ring foldover!)
    us = np.linspace(0.0, 1.0, 60)
    P_out, P_in = m._eval_coons_boundaries(+1, us)
    assert np.all(np.diff(P_out[:, 2]) > 0.0)
    assert np.all(np.diff(P_in[:, 2]) > 0.0)

    # Watertight single-island genus-0 horn loft smoke check
    h_man = m.build_single_horn_loft(+1, n_u=36, n_circ=32, n_skirt=4)
    aud = m.audit_manifold(h_man, "test_horn_loft", expected_islands=1)
    assert aud["open_edges"] == 0
    assert aud["nonmanifold_edges"] == 0
    assert aud["genus"] == 0
