#!/usr/bin/env python3
"""Deterministic synthetic stress meshes for the PrintCraft optimizer benchmark & tests."""

from __future__ import annotations

import manifold3d as mf


def tapered_long_prop(length_mm: float = 340.0) -> mf.Manifold:
    """
    340 mm tapered staff/prop segment lying along +X (as-modeled horizontal like a CAD export):
    tapered octagon-ish shaft (r 22 -> 13), a raised collar ring, and a pommel knob.
    Needs a 2-piece split on P2S (> 236 mm usable diagonal-limited) and 3 pieces on A1 Mini.
    """
    shaft = mf.Manifold.cylinder(length_mm, 26.0, 15.0, circular_segments=48)
    collar = mf.Manifold.cylinder(12.0, 34.0, 34.0, circular_segments=48).translate([0.0, 0.0, 0.32 * length_mm])
    collar2 = mf.Manifold.cylinder(8.0, 22.0, 22.0, circular_segments=48).translate([0.0, 0.0, 0.70 * length_mm])
    pommel = mf.Manifold.sphere(20.0, circular_segments=48).translate([0.0, 0.0, -6.0])
    m = shaft + collar + collar2 + pommel
    # Lay horizontally along +X (as delivered by a typical CAD export)
    return m.rotate([0.0, 90.0, 0.0])


def overhang_bracket() -> mf.Manifold:
    """
    Gamma-shaped wall bracket modeled upright: 22 x 22 x 90 mm post with a 95 mm horizontal
    shelf arm (8 mm thick) cantilevered from the top + a 45-deg gusset. As-modeled it needs
    heavy support under the arm; lying on its flat side it is support-free.
    """
    post = mf.Manifold.cube([22.0, 22.0, 90.0])
    arm = mf.Manifold.cube([95.0, 22.0, 8.0]).translate([0.0, 0.0, 82.0])
    gusset = mf.Manifold.extrude(mf.CrossSection([[(22.0, 52.0), (52.0, 82.0), (22.0, 82.0)]]), 22.0)
    # extrude along Z then rotate the XY profile into the XZ plane
    gusset = gusset.rotate([90.0, 0.0, 0.0]).translate([0.0, 22.0, 0.0])
    lip = mf.Manifold.cube([6.0, 22.0, 14.0]).translate([89.0, 0.0, 90.0])
    return post + arm + gusset + lip


__all__ = ["tapered_long_prop", "overhang_bracket"]
