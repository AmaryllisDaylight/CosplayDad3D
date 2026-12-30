"""Smoke & printability regression tests for `foundry_factory_craft` industrial CAD SDK."""

from __future__ import annotations

from pathlib import Path

import manifold3d as mf
import numpy as np

from cosplaydad.cad import dfam, parts, sculpt
from cosplaydad.cad.parts import foundry_factory_craft as ffc
from cosplaydad.publishing.grimdad_ip_firewall import scan_ip_firewall


def _overhang_pct_gt52(m: mf.Manifold) -> float:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int32)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    nz = cr[:, 2] / np.maximum(1e-12, 2.0 * areas)
    cz = (v0[:, 2] + v1[:, 2] + v2[:, 2]) / 3.0
    ov = (nz < -0.788) & (cz > 0.35)
    return float(100.0 * areas[ov].sum() / max(1e-9, areas.sum()))


def test_foundry_factory_craft_facades_and_ip_clean() -> None:
    assert parts.foundry_factory_craft is ffc
    assert sculpt.foundry_factory_craft is ffc
    assert dfam.foundry_factory_craft is ffc
    assert callable(dfam.build_industrial_grating_deck)
    assert callable(dfam.build_capsule_vault_bulkhead_door)
    assert callable(dfam.build_riveted_boiler_silo)
    assert callable(dfam.build_9tube_heat_exchanger_module)
    src = Path(ffc.__file__).read_text(encoding="utf-8")
    assert scan_ip_firewall(src) == []


def test_foundry_primitives_watertight_and_support_free() -> None:
    deck = ffc.build_industrial_grating_deck(
        [(0.0, 0.0), (110.0, 0.0), (110.0, 65.0), (85.0, 82.0), (0.0, 82.0)],
        broken_front_pts_xy=[(110.0, 65.0), (85.0, 82.0)],
        checker_patches=[(42.0, 42.0, 22.0, 14.0, 15.0)],
        mark_center_xy=(50.0, 40.0),
    )
    assert deck.status() == mf.Error.NoError and not deck.is_empty()
    assert _overhang_pct_gt52(deck) < 2.0

    boiler = ffc.build_riveted_boiler_silo(radius=21.0, height=120.0, cap_style="domed_louver")
    assert boiler.status() == mf.Error.NoError and not boiler.is_empty()
    assert _overhang_pct_gt52(boiler) < 2.0

    boiler_c = ffc.build_riveted_boiler_silo(radius=19.0, height=78.0, cap_style="conical_reducer")
    assert boiler_c.status() == mf.Error.NoError and not boiler_c.is_empty()
    assert _overhang_pct_gt52(boiler_c) < 2.0

    for kind in ("vertical_wall_elbow", "boiler_gooseneck", "lower_wall_elbow", "ground_pipeline"):
        p = ffc.build_heavy_flanged_pipe_run(kind=kind, pipe_r=8.5, height_z=75.0, length_y=44.0)
        assert p.status() == mf.Error.NoError and not p.is_empty()
        assert _overhang_pct_gt52(p) < 2.5, f"{kind} overhang too high"

    door = ffc.build_capsule_vault_bulkhead_door()
    assert door.status() == mf.Error.NoError and not door.is_empty()
    assert _overhang_pct_gt52(door) < 2.5

    pil = ffc.build_factory_fluted_pilaster()
    frieze = ffc.build_factory_dentil_frieze(80.0)
    cut_w, mul_w = ffc.build_factory_mullion_window(shattered=False)
    vent = ffc.build_circular_louver_vent()
    fly = ffc.build_industrial_flywheel_medallion()
    sw = ffc.build_telemetry_switchbox()
    rail = ffc.build_xbrace_guardrail_panel()
    roof = ffc.build_ribbed_factory_roof_panel()
    for m in (pil, frieze, cut_w, mul_w, vent, fly, sw, rail, roof):
        assert m.status() == mf.Error.NoError and not m.is_empty()
    for name_m, m_chk, lim in [
        ("pilaster", pil, 2.2), ("frieze", frieze, 2.2), ("window", mul_w, 6.0),
        ("vent", vent, 2.2), ("switchbox", sw, 2.2), ("rail", rail, 2.2), ("roof", roof, 2.2),
    ]:
        assert _overhang_pct_gt52(m_chk) < lim, f"{name_m} overhang too high: {_overhang_pct_gt52(m_chk):.2f}%"

    tank = ffc.build_horizontal_armored_tank_module(mark_underside=False)
    exch = ffc.build_9tube_heat_exchanger_module(mark_underside=False)
    drums = ffc.build_industrial_drum_cluster()
    crate = ffc.build_bolted_supply_crate()
    for m in (tank, exch, drums, crate):
        assert m.status() == mf.Error.NoError and not m.is_empty()
        assert _overhang_pct_gt52(m) < 2.0
