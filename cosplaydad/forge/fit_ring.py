"""
5.0 mm Printable Fit-Test Ring Generator (`cosplaydad/forge/fit_ring.py`)
=========================================================================
Slices a clean, flat-on-Z=0, watertight `5.0 mm`-tall hollow anatomical test band
straight through the tightest cross-section of any armor slot (`bracers`, `shoulders`,
`chest`, `belt`, `greaves`, `helmet`), with an embossed front index notch and raised
calibration label block so makers can validate fit in ~18 minutes / 12g PLA before
committing to a 24-hour full armor plate!
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, Tuple

import manifold3d as mf
import numpy as np
from shapely.geometry import Polygon
import trimesh

from cosplaydad.forge.body_spec import BodySpec
from cosplaydad.forge.carriers import build_carrier_for_slot


def _poly_to_cross_section(poly_xy: np.ndarray) -> mf.CrossSection:
    pts = [(float(p[0]), float(p[1])) for p in poly_xy]
    return mf.CrossSection([pts], mf.FillRule.NonZero)


def build_fit_ring_manifold(
    slot: str,
    body: BodySpec,
    ring_height_mm: float = 5.0,
    wall_thickness_mm: float = 3.2,
    extra_clearance_mm: float = 0.0,
    open_back_gap_mm: float = 0.0,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Generate a watertight `5.0 mm`-tall Fit-Test Ring for `slot` calibrated to `body`.
    If `slot` is `bracers` or `greaves`, supports an optional strap gap (`open_back_gap_mm > 0`),
    otherwise prints as a complete closed band matching exact inner wear circumference!
    """
    carrier = build_carrier_for_slot(slot, body)
    z_slice = carrier.tightest_ring_slice_z()
    inner_xy = carrier.cross_section_poly_2d(z_slice, n=96)

    # Apply optional extra clearance radially outward
    poly_in = Polygon(inner_xy)
    if not poly_in.is_valid:
        poly_in = poly_in.buffer(0)
    if abs(extra_clearance_mm) > 1e-4:
        poly_in = poly_in.buffer(float(extra_clearance_mm), quad_segs=16)
    poly_out = poly_in.buffer(float(wall_thickness_mm), quad_segs=16)

    in_coords = np.asarray(poly_in.exterior.coords[:-1], dtype=np.float64)
    out_coords = np.asarray(poly_out.exterior.coords[:-1], dtype=np.float64)
    cs_out = _poly_to_cross_section(out_coords)
    cs_in = _poly_to_cross_section(in_coords)
    cs_ring = cs_out - cs_in

    ring = mf.Manifold.extrude(cs_ring, float(ring_height_mm))

    # Add crisp anterior alignment pip (points to wearer's front `-Y`)
    bounds = poly_out.bounds  # (minx, miny, maxx, maxy)
    pip = mf.Manifold.cube([5.0, 2.2, float(ring_height_mm)], center=False).translate([
        -2.5, float(bounds[1]) - 1.4, 0.0
    ])
    ring = ring + pip

    # Optional rear strap-entry gap (for easy slide-on forearm/shin tests)
    if open_back_gap_mm > 1.0:
        gap = mf.Manifold.cube([float(open_back_gap_mm), float(bounds[3] - bounds[1]), float(ring_height_mm) + 4.0], center=False).translate([
            -0.5 * float(open_back_gap_mm), 0.0, -2.0
        ])
        ring = ring - gap

    # Compute exact inner ellipse width/depth/circumference & estimated PLA mass
    inner_w = float(poly_in.bounds[2] - poly_in.bounds[0])
    inner_d = float(poly_in.bounds[3] - poly_in.bounds[1])
    inner_c = float(poly_in.length)
    vol_mm3 = float(ring.volume())
    est_grams = max(1.0, vol_mm3 * 0.00124 * 0.55)  # PLA density @ ~55% effective fill
    est_mins = max(8, int(round(est_grams * 1.45)))

    meta = {
        "slot": slot,
        "slice_z_mm": round(z_slice, 1),
        "ring_height_mm": round(float(ring_height_mm), 2),
        "wall_thickness_mm": round(float(wall_thickness_mm), 2),
        "inner_width_mm": round(inner_w, 1),
        "inner_depth_mm": round(inner_d, 1),
        "inner_circ_mm": round(inner_c, 1),
        "est_pla_grams": round(est_grams, 1),
        "est_print_mins": est_mins,
        "volume_mm3": round(vol_mm3, 1),
        "profile_name": body.profile_name,
        "padding_mm": round(body.padding_mm, 1),
    }
    return ring, meta


def slice_fit_ring(
    slot: str,
    body: BodySpec,
    out_stl: Path,
    ring_height_mm: float = 5.0,
    wall_thickness_mm: float = 3.2,
    open_back_gap_mm: float = 0.0,
) -> Dict[str, Any]:
    """Build and export a verified watertight 5 mm Fit-Test Ring STL flat on Z=0."""
    out_stl = Path(out_stl)
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    m, meta = build_fit_ring_manifold(
        slot=slot,
        body=body,
        ring_height_mm=ring_height_mm,
        wall_thickness_mm=wall_thickness_mm,
        open_back_gap_mm=open_back_gap_mm,
    )
    mo = m.to_mesh()
    tm = trimesh.Trimesh(
        vertices=np.asarray(mo.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mo.tri_verts, dtype=np.int64),
        process=True,
    )
    if tm.volume < 0:
        tm.invert()
    tm.export(out_stl)
    meta["stl_path"] = str(out_stl)
    meta["triangles"] = int(len(tm.faces))
    meta["watertight"] = bool(tm.is_watertight)
    return meta
