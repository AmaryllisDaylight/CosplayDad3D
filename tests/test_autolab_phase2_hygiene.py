"""Tests for Phase 2 AutoLab Repository Hygiene & Role Taxonomy Refactor:
- Retired `blender_finish` and `skull_forge` removed from `parts` & archived
- Consolidated fang builders in `fang_forge` (with backwards-compat aliases)
- Explicit positive-inside vs negative-inside SDF operators (`geom_utils`)
- Role-based lazy CAD SDK facades (`cosplaydad.cad.{core,sculpt,dfam,motifs}`)
- Domain-organized `models/{weapons,lamps,mechanisms}/` (replacing `models/autolab_v4/`)
- `cd3d labs --audit` graduation hygiene command
"""

from __future__ import annotations

import ast
import io
import json
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import manifold3d as mf
import numpy as np
import pytest

from cosplaydad import cli
from cosplaydad.cad import core, dfam, motifs, parts, sculpt
from cosplaydad.cad.geom_utils import (
    sdf_intersect_neg_inside,
    sdf_intersect_pos_inside,
    sdf_subtract_neg_inside,
    sdf_subtract_pos_inside,
    sdf_union_neg_inside,
    sdf_union_pos_inside,
)


def test_retired_modules_removed_from_parts_sdk() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    assert not (repo_root / "cosplaydad" / "cad" / "parts" / "blender_finish.py").exists()
    assert not (repo_root / "cosplaydad" / "cad" / "parts" / "skull_forge.py").exists()
    assert (repo_root / "labs" / "archive" / "retired_parts_sdk" / "blender_finish.py").is_file()
    assert (repo_root / "labs" / "archive" / "retired_parts_sdk" / "skull_forge.py").is_file()

    for retired in (
        "blender_finish",
        "apply_blender_finish",
        "skull_forge",
        "DragonSkullForgeSpec",
        "build_dragon_skull_forge",
        "add_anatomical_loft_sdf",
    ):
        assert retired not in parts.__all__
        with pytest.raises(AttributeError):
            getattr(parts, retired)


def test_consolidated_fang_builders_live_in_fang_forge() -> None:
    from cosplaydad.cad.parts import fang_forge, horn_forge, organic_sculpt

    f1 = fang_forge.build_curved_dragon_fang(
        (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), length_mm=14.0, base_r=3.0, add_socket_collar=True
    )
    assert f1.status() == mf.Error.NoError and f1.volume() > 50.0

    f2 = fang_forge.build_analytical_fang(
        (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), length_mm=10.0, base_r=2.0
    )
    assert f2.status() == mf.Error.NoError and f2.volume() > 10.0

    # Backwards-compatible aliases in horn_forge & organic_sculpt still work cleanly
    f1_compat = horn_forge.build_curved_dragon_fang(
        (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), length_mm=14.0, base_r=3.0, add_socket_collar=False
    )
    f2_compat = organic_sculpt.build_analytical_fang(
        (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), length_mm=10.0, base_r=2.0
    )
    assert f1_compat.status() == mf.Error.NoError and f1_compat.volume() > 20.0
    assert f2_compat.status() == mf.Error.NoError and f2_compat.volume() > 10.0


def test_explicit_sdf_sign_conventions_are_dual_and_consistent() -> None:
    a = np.array([-3.0, -1.0, 0.0, 1.5, 4.0], dtype=np.float64)
    b = np.array([-2.0, 0.5, -0.5, 2.0, -1.0], dtype=np.float64)
    k = 1.5

    # Exact mathematical duality: neg-inside SDF(x) == -pos-inside SDF(x)
    assert np.allclose(sdf_union_neg_inside(a, b, k), -sdf_union_pos_inside(-a, -b, k), atol=1e-9)
    assert np.allclose(sdf_intersect_neg_inside(a, b, k), -sdf_intersect_pos_inside(-a, -b, k), atol=1e-9)
    assert np.allclose(sdf_subtract_neg_inside(a, b, k), -sdf_subtract_pos_inside(-a, -b, k), atol=1e-9)

    # Scalar parity check
    assert np.isclose(sdf_union_neg_inside(-1.0, 0.5, 1.5), -sdf_union_pos_inside(1.0, -0.5, 1.5), atol=1e-9)


def test_role_facades_lazy_and_disambiguated() -> None:
    probe = r"""
import json, sys, time
t0 = time.perf_counter()
from cosplaydad.cad import core, dfam, motifs, sculpt
t1 = time.perf_counter()
heavy = [m for m in ("pymeshlab", "trimesh", "cosplaydad.cad.parts.shields", "cosplaydad.cad.parts.mechanisms") if m in sys.modules]
print(json.dumps({"ms": round((t1 - t0) * 1000.0, 1), "heavy": heavy}))
"""
    res = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, check=True)
    data = json.loads(res.stdout.strip().splitlines()[-1])
    assert data["heavy"] == [], f"Facades eagerly loaded heavy modules: {data['heavy']}"
    assert data["ms"] < 1000.0

    # Key role lookups resolve cleanly and disambiguate the two gothic_cathedral modules
    assert callable(core.acquire_blender_gpu_lock)
    assert callable(core.export_watertight_stl)
    assert hasattr(sculpt.fang_forge, "build_sculpted_tooth")
    assert hasattr(dfam.mechanisms, "build_pip_knuckle_hinge")
    assert motifs.staff_gothic is not motifs.weapon_gothic
    assert motifs.staff_gothic.__name__ == "cosplaydad.cad.libs.gothic_cathedral"
    assert motifs.weapon_gothic.__name__ == "cosplaydad.cad.parts.gothic_cathedral"


def test_domain_model_folders_replaced_autolab_v4() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    assert not (repo_root / "models" / "autolab_v4").exists()
    expected = [
        repo_root / "models" / "weapons" / "build_gothic_reliquary_dagger_v8.py",
        repo_root / "models" / "weapons" / "build_dwarven_weapon_kits.py",
        repo_root / "models" / "lamps" / "build_embercore_arcane_lantern.py",
        repo_root / "models" / "mechanisms" / "build_hinged_gothic_lantern.py",
        repo_root / "models" / "mechanisms" / "build_clockwork_planetary_astrolabe.py",
        repo_root / "models" / "mechanisms" / "build_articulated_plate_gauntlet.py",
    ]
    for path in expected:
        assert path.is_file(), f"Missing relocated domain recipe: {path}"
        ast.parse(path.read_text(encoding="utf-8"))


def test_cd3d_labs_audit_cli() -> None:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = cli.main(["labs", "--audit", "--json"])
    assert rc == 0
    report = json.loads(buf.getvalue())
    assert "active_count" in report
    assert "candidates_to_archive" in report
    assert "loose_scripts" in report
    assert report["unlisted_in_readme"] == []
