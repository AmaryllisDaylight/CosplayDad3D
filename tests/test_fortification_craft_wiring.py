#!/usr/bin/env python3
"""Unit tests verifying permanent wiring, CLI exposure, watertightness & IP hygiene of fortification_craft & macro_audit_rig."""

from __future__ import annotations

import pathlib

import manifold3d as mf

from cosplaydad.cad import core, dfam, parts, sculpt
from cosplaydad.labs import autolab
from cosplaydad.publishing.grimdad_ip_firewall import scan_ip_firewall


def test_lazy_facade_and_autolab_wiring():
    assert hasattr(sculpt, "fortification_craft")
    assert hasattr(dfam, "fortification_craft")
    assert hasattr(parts, "fortification_craft")
    assert hasattr(core, "macro_audit_rig")
    assert callable(dfam.build_bolted_manway_hatch)
    assert callable(dfam.build_flanged_valve_manifold)
    assert callable(dfam.build_forged_gothic_tie_strap)
    assert callable(dfam.build_gothic_drainage_scupper)
    assert callable(dfam.build_gothic_trefoil_mullion)
    assert callable(dfam.build_shattered_ruin_skyline_blocks)
    assert callable(dfam.build_broken_floor_cliff_and_joists)
    assert callable(core.render_macro_section_suite)
    assert callable(autolab.render_macro_section_suite)
    assert callable(autolab.compose_blind_macro_ab)
    assert callable(autolab.compose_macro_before_after)


def test_fortification_and_gothic_primitives_watertight():
    fc = sculpt.fortification_craft

    for kind in ("hex_washer", "slotted_screw", "socket_cap", "dome_rivet"):
        m = fc.build_precision_fastener(kind, radius=1.0, proud=0.8, axis="-Y")
        assert m.status() == mf.Error.NoError and m.volume() > 1.0

    manway = fc.build_bolted_manway_hatch(outer_r=9.5, depth_proud=3.4, axis="+Y")
    assert manway.status() == mf.Error.NoError and manway.volume() > 500.0

    valve = fc.build_flanged_valve_manifold(pipe_r=2.4, wheel_r=5.0, with_integrated_gauge=True, face_axis="+Y")
    assert valve.status() == mf.Error.NoError and valve.volume() > 500.0

    strap = fc.build_forged_gothic_tie_strap(width_x=16.0, height_z=5.6, wrap_depth_mm=5.0)
    assert strap.status() == mf.Error.NoError and strap.volume() > 100.0

    scupper = fc.build_gothic_drainage_scupper(spout_len=8.0)
    assert scupper.status() == mf.Error.NoError and scupper.volume() > 150.0

    mullion = fc.build_gothic_trefoil_mullion(cx=0.0, z_sill=10.0, z_spring=38.0, half_w=12.5, rise=17.5, y_center=6.5)
    assert mullion.status() == mf.Error.NoError and mullion.volume() > 250.0

    sky_blocks, segs = fc.build_shattered_ruin_skyline_blocks([(0.0, 90.0), (40.0, 72.0), (80.0, 48.0)], y_front=0.0, y_back=13.5)
    assert sky_blocks.status() == mf.Error.NoError and sky_blocks.volume() > 500.0 and len(segs) == 2

    cliff, joists, csegs = fc.build_broken_floor_cliff_and_joists([(120.0, 16.0), (100.0, 62.0), (40.0, 82.0)], deck_t=6.8)
    assert cliff.status() == mf.Error.NoError and cliff.volume() > 100.0
    assert joists.status() == mf.Error.NoError and joists.volume() > 50.0
    assert len(csegs) == 2


def test_promoted_modules_zero_ip_violations():
    root = pathlib.Path(__file__).resolve().parents[1]
    for rel in (
        "cosplaydad/cad/parts/fortification_craft.py",
        "cosplaydad/cad/macro_audit_rig.py",
    ):
        txt = (root / rel).read_text(encoding="utf-8")
        hits = scan_ip_firewall(txt)
        assert hits == [], f"IP firewall violations in {rel}: {hits}"
