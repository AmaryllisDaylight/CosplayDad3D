"""Prop-agnostic watertight STL export and geometric QA for AutoLab (delegates to `cosplaydad.cad.stl_io`)."""

from __future__ import annotations

from pathlib import Path

import manifold3d as mf

from cosplaydad.cad.stl_io import (
    audit_prop_stl,
    export_watertight_stl,
    write_binary_stl as _write_binary_stl,
)


def export_manifold_stl(
    m: mf.Manifold,
    out_path: Path,
    keep_largest_island: bool = True,
    max_tris: int = 460_000,
    ground_z: bool = True,
) -> Path:
    """
    Export a `manifold3d.Manifold` to binary STL centered in XY (grounded at Z=0 if
    `ground_z`, else Z-centered), enforcing single connected manifold island, the
    `0.3s` float32 vertex-collision nudger, and quadric cap if needed.
    """
    if keep_largest_island:
        comps = m.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: c.volume(), reverse=True)
            m = comps[0]

    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    zshift = -bb[2] if ground_z else -0.5 * (bb[2] + bb[5])
    m = m.translate([-cx, -cy, zshift])

    return export_watertight_stl(
        m=m,
        out_path=out_path,
        keep_largest_island=False,  # Already filtered above; avoids double decompose()
        max_tris=max_tris,
        ground_z=False,
        center_xy=False,
        header=b"CosplayDad3D AutoLab Programmatic CAD STL",
    )


__all__ = [
    "_write_binary_stl",
    "audit_prop_stl",
    "export_manifold_stl",
]
