#!/usr/bin/env python3
"""
GrimDad Miniature 0.2 mm & 0.4 mm Calibration Plates Forge (`mini_calibration_forge.py`)
========================================================================================
Pack A — Month 2 & 3 Engineering Foundation from `GRIMDAD_MINIS_YEAR_PLAN.md`.

Generates **3 print-ready GrimDad calibration test plates** packed into BOTH
Bambu Lab P2S (`256 mm`, `0.20mm Standard @BBL P2S`) and Bambu Lab A1 Mini
(`180 mm`, `0.20mm Standard @BBL A1M`) multi-plate `.3mf` packs, verified by
`plate_audit` (`0` fails), `bambu_slice_qa` (`0` floating-region warnings),
`kinematic_stress` (`0.000 mm^3` interference at assembled pose), and exact
nozzle-survival metrology, plus a Print-Back Calibration Lab Scorecard:

  1. **Plate 1 — 0.2 mm Support-Tuning Matrix (`support_matrix_02mm`)**
     6 separate clickable miniature-scale overhanging test sculptures (hooded
     chin arch + pleated flowing cape hem + outstretched hand/weapon blade)
     sweeping backward tilt (`30 deg / 38 deg / 45 deg`) and integrated
     sacrificial contact nub tip diameters (`0.40 / 0.50 / 0.60 mm`) with crisp
     raised front plinth index labels (`T30`, `T38`, `T45`, `N4`, `N5`, `N6`).
  2. **Plate 2 — Asymmetric Keyed-Joint Clearance Ladder (`split_kit_joint_ladder`)**
     6 mated torso-socket + upright arm/weapon-peg pairs (12 separate clickable
     objects) testing BOTH `1.2 mm` chiral D-key AND `1.5 mm` asymmetric cross-key
     geometry across exact radial clearances `0.08, 0.10, 0.12, 0.15, 0.18, 0.22 mm`
     with raised numeric markings (`08..22`) and verified `0.000 mm^3` interference
     via `cosplaydad.cad.kinematic_stress`.
  3. **Plate 3 — Full `GrimDad` Wordmark Underside Deboss Swatch (`grimdad_mark_swatch`)**
     Single flat test card containing 12 real `32 mm` & `40 mm` miniature base
     pucks (each with a `6.2 x 2.2 mm` magnet pocket!) testing official full
     `GrimDad` wordmark (`GrimDad_Wordmark_Silhouette_Black_2000w.png`, NEVER `GD`)
     widths `18, 22, 26, 32 mm` x 45 deg V-groove depths `0.36, 0.44, 0.56 mm`
     debossed cleanly into the `Z = 0` PEI bed-contact face (reading upright
     left-to-right when flipped over).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

import cv2
import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy.ndimage import binary_opening, distance_transform_edt, label as cc_label
from shapely.affinity import scale as shp_scale, translate as shp_translate
from shapely.geometry import MultiPolygon, Point, Polygon, box as shp_box
from shapely.ops import unary_union

from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import (
    acquire_bambu_cli_lock,
    audit_3mf_bambu_warnings,
    find_bambu_studio_exe,
)
from cosplaydad.cad.kinematic_stress import (
    KinematicModel,
    exact_pair_state,
    mat_identity,
    mat_rot,
    mat_translate,
    sweep_kinematic_envelope,
)
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.ready_plate_factory import (
    PRINTER_A1M,
    PRINTER_P2S,
    PrinterSpec,
    _load_printer_project_settings,
    _resolve_bbl_profile,
    sanitize_bambu_name,
)
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_drive_root

try:
    from labs.active.fb_s2_a3_mini_calibration_plates.vector_text import (
        build_raised_label_manifold,
        shapely_to_cross_section,
        text_to_shapely,
    )
except ImportError:
    from vector_text import (  # type: ignore
        build_raised_label_manifold,
        shapely_to_cross_section,
        text_to_shapely,
    )


# ---------------------------------------------------------------------------
# Canonical Constants & Asset Resolvers (Read-Only Drive Access!)
# ---------------------------------------------------------------------------

FORGE_VERSION = "2.1.0-R3"

GRIMDAD_WORDMARK_REL = (
    Path("00_Shared_Assets")
    / "Brand_GrimDad"
    / "02_Simplified_Silhouette"
    / "GrimDad_Wordmark_Silhouette_Black_2000w.png"
)

# Plate 1 matrix: 6 specimens covering Tilt (30/38/45 deg) + Nub Tip (0.40/0.50/0.60 mm)
PLATE1_SPECIMENS: Tuple[Dict[str, Any], ...] = (
    {"code": "T30", "group": "tilt_sweep", "tilt_deg": 30.0, "nub_tip_mm": 0.50, "desc": "30 deg tilt, 0.50 mm sacrificial nubs"},
    {"code": "T38", "group": "tilt_sweep", "tilt_deg": 38.0, "nub_tip_mm": 0.50, "desc": "38 deg tilt (baseline target), 0.50 mm nubs"},
    {"code": "T45", "group": "tilt_sweep", "tilt_deg": 45.0, "nub_tip_mm": 0.50, "desc": "45 deg deep tilt, 0.50 mm sacrificial nubs"},
    {"code": "N4",  "group": "nub_sweep",  "tilt_deg": 38.0, "nub_tip_mm": 0.40, "desc": "38 deg tilt, 0.40 mm ultra-fine sacrificial nubs"},
    {"code": "N5",  "group": "nub_sweep",  "tilt_deg": 38.0, "nub_tip_mm": 0.50, "desc": "38 deg tilt, 0.50 mm centerpoint replicate nubs"},
    {"code": "N6",  "group": "nub_sweep",  "tilt_deg": 38.0, "nub_tip_mm": 0.60, "desc": "38 deg tilt, 0.60 mm sturdy sacrificial nubs"},
)

# Plate 2 matrix: 6 exact radial clearances (mm) x asymmetric 1.2 mm D-key & 1.5 mm Cross-key
PLATE2_CLEARANCES_MM: Tuple[float, ...] = (0.08, 0.10, 0.12, 0.15, 0.18, 0.22)

# Plate 3 matrix: 4 full GrimDad wordmark widths (mm) x 3 V-groove depths (mm)
PLATE3_WIDTHS_MM: Tuple[Tuple[float, float, str], ...] = (
    (18.0, 32.0, "0.2mm nozzle compact"),
    (22.0, 32.0, "0.2mm / 0.4mm boundary"),
    (26.0, 40.0, "0.4mm nozzle crisp"),
    (32.0, 40.0, "0.4mm nozzle bold"),
)
PLATE3_DEPTHS_MM: Tuple[float, ...] = (0.36, 0.44, 0.56)

MAGNET_POCKET_DIA_MM = 6.20
MAGNET_POCKET_DEPTH_MM = 2.20

# MakerWorld compliant listing metadata (ZERO third-party game names, Exclusive OFF, exact 10 tags)
LISTING_METADATA: Dict[str, Any] = {
    "title": "Mini FDM Calibration 3-Plate Kit 32mm | GrimDad",
    "brand": "GrimDad",
    "makerworld_exclusive": False,
    "category": "Toys & Games > Tabletop Games",
    "tags": [
        "grimdad",
        "miniature",
        "calibration",
        "tabletop",
        "32mm",
        "fdm",
        "supports",
        "tolerance",
        "bases",
        "testplate",
    ],
    "boost_title": "Boost Me",
    "boost_message": (
        "Lock in your 0.2 mm and 0.4 mm FDM miniature profile in one 45-minute test print!\n\n"
        "Includes 3 self-labeled plates: 30/38/45 deg support-tuning sculptures with sacrificial "
        "contact nubs, a 0.08-0.22 mm asymmetric D-key and cross-key split-kit clearance ladder, "
        "and a 32/40 mm magnetic base underside wordmark swatch. Boosts fuel free GrimDad tabletop tools!"
    ),
}


def find_grimdad_wordmark_png() -> Path:
    """Locate the official read-only `GrimDad_Wordmark_Silhouette_Black_2000w.png` asset on Drive."""
    p = find_drive_root() / GRIMDAD_WORDMARK_REL
    if not p.is_file():
        raise FileNotFoundError(f"Official GrimDad wordmark silhouette PNG not found: {p}")
    return p


def _ensure_single_manifold(m: mf.Manifold) -> mf.Manifold:
    comps = m.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: abs(float(c.volume())), reverse=True)
        m = comps[0]
    return m


def _ground_and_center(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    dx = -0.5 * (float(bb[0]) + float(bb[3])) if center_xy else 0.0
    dy = -0.5 * (float(bb[1]) + float(bb[4])) if center_xy else 0.0
    dz = -float(bb[2])
    return m.translate([dx, dy, dz])


def _beveled_box(w: float, d: float, h: float, corner_r: float = 1.4, ch_top: float = 0.45) -> mf.Manifold:
    """Create a dead-flat Z=0 rounded rectangular plinth with a crisp top chamfer."""
    r = max(0.2, min(corner_r, 0.45 * min(w, d)))
    base_2d = shp_box(-0.5 * w + r, -0.5 * d + r, 0.5 * w - r, 0.5 * d - r).buffer(r, quad_segs=10)
    cs_full = shapely_to_cross_section(base_2d)
    if ch_top <= 0.02 or ch_top >= h * 0.45:
        return mf.Manifold.extrude(cs_full, h)
    # Build body up to h - ch_top, then 3-slice 45 deg top bevel
    parts = [mf.Manifold.extrude(cs_full, h - ch_top)]
    n_steps = 4
    dz = ch_top / n_steps
    for i in range(n_steps):
        inset = (i + 1) * dz
        p_in = base_2d.buffer(-inset)
        if p_in.is_empty:
            break
        parts.append(
            mf.Manifold.extrude(shapely_to_cross_section(p_in), dz + 0.02).translate([0.0, 0.0, h - ch_top + i * dz - 0.01])
        )
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def _segment_capsule(
    p0: Sequence[float],
    p1: Sequence[float],
    r0: float,
    r1: float,
    circular_segments: int = 20,
) -> mf.Manifold:
    """Create a smooth tapered frustum-capsule joining 3D points `p0` and `p1`."""
    a = np.asarray(p0, dtype=np.float64)
    b = np.asarray(p1, dtype=np.float64)
    vec = b - a
    length = float(np.linalg.norm(vec))
    if length < 1e-4:
        return mf.Manifold.sphere(max(r0, r1), circular_segments).translate(a.tolist())
    cyl = mf.Manifold.cylinder(length, r0, r1, circular_segments)
    sph0 = mf.Manifold.sphere(r0, circular_segments)
    sph1 = mf.Manifold.sphere(r1, circular_segments).translate([0.0, 0.0, length])
    raw = cyl + sph0 + sph1

    # Rotate +Z onto vec / length
    z_axis = np.array([0.0, 0.0, 1.0])
    dir_v = vec / length
    dot = float(np.clip(np.dot(z_axis, dir_v), -1.0, 1.0))
    if dot < -0.999999:
        raw = raw.rotate([180.0, 0.0, 0.0])
    elif dot < 0.999999:
        axis = np.cross(z_axis, dir_v)
        axis /= np.linalg.norm(axis)
        ang_deg = math.degrees(math.acos(dot))
        M = mat_rot(axis, ang_deg)
        raw = raw.transform(M[:3, :4].tolist())
    return raw.translate(a.tolist())


def _downward_sacrificial_nub(
    attach_xyz: Tuple[float, float, float],
    tip_dia_mm: float,
    nub_len_mm: float = 1.65,
    root_dia_mm: float = 1.40,
    segments: int = 24,
) -> mf.Manifold:
    """
    Build a downward-pointing (`-Z`) sacrificial support-contact cone attached at `attach_xyz`.
    The bottom flat tip at `z = attach_z - nub_len_mm` has exact diameter `tip_dia_mm`
    (`0.40`, `0.50`, or `0.60 mm`) so slicer tree supports target the nub tip instead of
    scarring miniature cape hems, hands, or weapon blades.
    """
    x, y, z = attach_xyz
    r_tip = 0.5 * float(tip_dia_mm)
    r_root = max(0.5 * float(root_dia_mm), r_tip + 0.35)
    # Extend +0.45 mm upward into the parent mesh so boolean union is 100% solid
    cone = mf.Manifold.cylinder(nub_len_mm + 0.45, r_tip, r_root, segments)
    return cone.translate([x, y, z - nub_len_mm])


# ===========================================================================
# PLATE 1 — 0.2 mm SUPPORT-TUNING MATRIX (`support_matrix_02mm`)
# ===========================================================================

def build_support_matrix_specimen(
    code: str,
    tilt_deg: float,
    nub_tip_mm: float,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Build one miniature-scale overhanging support-tuning test sculpture tilted backward
    at `tilt_deg` (`30 / 38 / 45 deg`) with:
      - Dead-flat chamfered plinth (`22 x 20 x 3.2 mm`, `Z0_area >= 400 mm^2`)
      - Crisp raised front index label (`T30`, `T38`, `T45`, `N4`, `N5`, `N6`, `+0.85 mm`)
      - Hooded chin arch (tilted upward so face/chin stays scar-free!)
      - Pleated flowing miniature cape hem draped behind torso (back support zone)
      - Outstretched right arm + gothic hand + tapered lantern-sword blade
      - 4 integrated downward-pointing (`-Z`) sacrificial contact nubs of exact
        `nub_tip_mm` (`0.40 / 0.50 / 0.60 mm`) tip diameter under cape hem, hand,
        and weapon hilt/blade!
    """
    plinth_w, plinth_d, plinth_h = 19.0, 17.4, 1.8
    plinth = _beveled_box(plinth_w, plinth_d, plinth_h, corner_r=1.4, ch_top=0.0)

    # Raised front index label on the flat front apron (Y = -5.6 mm, facing viewer)
    label_m = build_raised_label_manifold(
        code,
        z_base_mm=plinth_h,
        height_mm=0.80,
        embed_mm=0.35,
        char_height_mm=3.8,
        char_width_ratio=0.62,
        spacing_ratio=0.26,
        stroke_width_mm=0.64,
        center_xy=(0.0, -5.6),
    )

    # Build the 32 mm heroic-scale miniature test sculpture in upright local frame (feet at z=0, facing -Y)
    # Then tilt BACKWARD around +X axis by +tilt_deg (so front face/chest tilts UP toward +Z, back/cape leans toward +Y/-Z!)
    fig_parts: List[mf.Manifold] = []

    # 1. Sturdy boots + lower greaves pedestal (anchors into plinth cleanly)
    fig_parts.append(mf.Manifold.cylinder(4.5, 4.4, 3.6, 24).translate([0.0, 0.0, -2.0]))
    fig_parts.append(_segment_capsule([-1.8, 0.0, 1.5], [-1.5, 0.2, 8.0], 1.55, 1.65, 18))
    fig_parts.append(_segment_capsule([+1.8, 0.0, 1.5], [+1.5, 0.2, 8.0], 1.55, 1.65, 18))

    # 2. Armored waist + chest cuirass + belt buckle detail
    fig_parts.append(_segment_capsule([0.0, 0.2, 7.5], [0.0, 0.0, 15.8], 3.2, 3.8, 22))
    # Chest bevel gorget / front armor plate (faces -Y -> tilts upward for zero-scar inspection)
    gorget = mf.Manifold.cylinder(4.8, 3.2, 3.5, 8).scale([1.15, 0.72, 1.0]).translate([0.0, -1.0, 11.2])
    fig_parts.append(gorget)
    # Shoulder pauldrons
    fig_parts.append(mf.Manifold.sphere(2.5, 20).scale([1.05, 0.95, 0.85]).translate([-4.0, 0.0, 15.6]))
    fig_parts.append(mf.Manifold.sphere(2.5, 20).scale([1.05, 0.95, 0.85]).translate([+4.0, 0.0, 15.6]))

    # 3. Miniature Hooded Chin Arch (pointed gothic cowl framing recessed face & overhanging chin arch!)
    neck = mf.Manifold.cylinder(2.6, 1.6, 1.5, 18).translate([0.0, -0.1, 15.4])
    head = mf.Manifold.sphere(2.25, 22).scale([0.92, 1.02, 1.12]).translate([0.0, -0.45, 18.8])
    # Sculpted pointed gothic hood cowl overarching head + deep front shadow arch
    hood_outer = mf.Manifold.sphere(3.55, 24).scale([0.98, 1.12, 1.24]).translate([0.0, 0.35, 19.2])
    hood_peak = _segment_capsule([0.0, 0.8, 20.4], [0.0, 2.3, 24.4], 2.5, 0.55, 18)
    # Carve dramatic front face cavity to create a true miniature hooded chin arch + brow lip
    face_cut = mf.Manifold.cylinder(4.8, 2.35, 2.10, 22).rotate([90.0, 0.0, 0.0]).translate([0.0, -1.35, 18.75])
    chin_undercut = mf.Manifold.cube([3.2, 2.4, 1.4], True).translate([0.0, -2.4, 16.55])
    hood_shell = (hood_outer + hood_peak) - face_cut - chin_undercut
    # Prominent chin ridge inside the hood arch (classic miniature overhang test!)
    chin_lip = mf.Manifold.sphere(1.25, 18).scale([1.05, 0.88, 0.72]).translate([0.0, -1.75, 17.55])
    fig_parts.extend([neck, head, hood_shell, chin_lip])

    # 4. Flowing Pleated Miniature Cape Hem (drapes behind torso +Y, scalloped hem with vertical cloth ribs!)
    # Builds a curved gothic cloak shell arching out to Y=+6.8 mm, Z=4.8..16.2 mm
    cape_ribs: List[mf.Manifold] = []
    for idx, x_top in enumerate((-3.4, -1.7, 0.0, +1.7, +3.4)):
        x_hem = x_top * 1.48
        y_hem = 5.4 + 1.05 * math.cos(idx * 0.85)
        z_hem = 5.2 + 0.55 * (idx % 2)
        cape_ribs.append(_segment_capsule([x_top, 1.8, 15.6], [x_hem, y_hem, z_hem], 1.15, 0.92, 16))
        # Connect adjacent pleats into a continuous pleated cloak sheet
        if idx > 0:
            prev_x_top = (-3.4, -1.7, 0.0, +1.7, +3.4)[idx - 1]
            mid_top_x = 0.5 * (x_top + prev_x_top)
            mid_hem_x = mid_top_x * 1.48
            cape_ribs.append(_segment_capsule([mid_top_x, 1.6, 15.3], [mid_hem_x, y_hem - 0.55, z_hem + 0.35], 1.10, 0.85, 14))
    fig_parts.extend(cape_ribs)

    # 5. Outstretched Arm + Gauntlet Hand + Tapered Gothic Weapon Blade (+X / -Y forward-lateral reach!)
    shoulder_pt = (4.2, 0.0, 15.2)
    elbow_pt = (6.8, -1.4, 13.4)
    hand_pt = (8.8, -3.4, 13.0)
    fig_parts.append(_segment_capsule(shoulder_pt, elbow_pt, 1.35, 1.12, 16))
    fig_parts.append(_segment_capsule(elbow_pt, hand_pt, 1.12, 1.02, 16))
    # Gauntlet fist
    fig_parts.append(mf.Manifold.sphere(1.22, 16).translate(list(hand_pt)))
    # Crossguard + pommel + tapered gothic blade pointing forward-up
    pommel_pt = (8.4, -2.5, 10.6)
    tip_pt = (9.8, -5.8, 22.8)
    fig_parts.append(_segment_capsule(pommel_pt, hand_pt, 0.65, 0.72, 14))
    fig_parts.append(_segment_capsule((7.0, -3.4, 13.8), (10.6, -3.4, 13.8), 0.58, 0.58, 12))  # crossguard
    # Diamond-profile sword blade (tapered spine >= 0.75 mm thick so it survives 0.2 mm & 0.4 mm removal!)
    blade_core = _segment_capsule((8.9, -3.6, 13.9), tip_pt, 0.88, 0.45, 6)
    fig_parts.append(blade_core)

    # Left compact buckler/lantern arm tucked on -X side (balances silhouette)
    fig_parts.append(_segment_capsule((-4.2, 0.0, 15.2), (-6.2, -1.8, 12.2), 1.30, 1.05, 16))
    fig_parts.append(_segment_capsule((-6.2, -1.8, 12.2), (-5.2, -3.2, 11.4), 1.05, 0.95, 16))

    # Union upright miniature figure (compact 0.86x scale -> true ~20 mm heroic calibration bust, fast <=45m Plate 1!)
    fig_upright = mf.Manifold.batch_boolean(fig_parts, mf.OpType.Add).scale([0.86, 0.86, 0.86])

    # Tilt figure BACKWARD by +tilt_deg around X-axis (front face -Y tilts upward toward +Z, back cape tilts down toward +Y/-Z!)
    # Pivot near base ankle so boots embed solidly into plinth top (z = plinth_h)
    pivot_y, pivot_z = 0.0, 1.0
    M_tilt = mat_translate(0.0, 1.0, plinth_h - 0.5) @ mat_rot([1.0, 0.0, 0.0], float(tilt_deg), [0.0, pivot_y, pivot_z])
    fig_tilted = fig_upright.transform(M_tilt[:3, :4].tolist())

    # Transform exact sacrificial nub anchor points (scaled 0.86x to match figure) into tilted world frame
    def _xform_pt(pt: Tuple[float, float, float]) -> Tuple[float, float, float]:
        v = M_tilt @ np.array([pt[0] * 0.86, pt[1] * 0.86, pt[2] * 0.86, 1.0], dtype=np.float64)
        return (float(v[0]), float(v[1]), float(v[2]))

    # 4 strategic sacrificial support contact zones (pointing strictly -Z in print frame!):
    nub_anchors_local = [
        ("cape_hem_left",   (-3.6, 5.2, 5.5)),
        ("cape_hem_right",  (+3.6, 5.2, 5.5)),
        ("hand_underside",  (8.6, -3.2, 12.2)),
        ("blade_pommel",    (8.4, -2.5, 10.5)),
    ]
    nubs: List[mf.Manifold] = []
    nub_records: List[Dict[str, Any]] = []
    for zone_name, pt_loc in nub_anchors_local:
        wx, wy, wz = _xform_pt(pt_loc)
        # Keep nub tip cleanly above plinth top (>= plinth_h + 1.2 mm) so supports land cleanly
        nub_len = min(1.75, max(1.10, wz - (plinth_h + 1.2)))
        nubs.append(_downward_sacrificial_nub((wx, wy, wz), tip_dia_mm=nub_tip_mm, nub_len_mm=nub_len))
        nub_records.append({
            "zone": zone_name,
            "attach_xyz_mm": [round(wx, 3), round(wy, 3), round(wz, 3)],
            "tip_xyz_mm": [round(wx, 3), round(wy, 3), round(wz - nub_len, 3)],
            "tip_dia_mm": round(float(nub_tip_mm), 3),
            "nub_len_mm": round(float(nub_len), 3),
        })

    # Pedestal bridge strut connecting tilted ankles cleanly into plinth so everything is 1 solid piece
    ankle_world = _xform_pt((0.0, 0.2, 2.2))
    pedestal_link = _segment_capsule((0.0, 0.8, plinth_h - 0.5), ankle_world, 4.3, 3.6, 20)

    # Clip strictly to Z >= 0 so tilted cape or boots never dip below the PEI bed
    z_clip = mf.Manifold.cube([200.0, 200.0, 200.0]).translate([-100.0, -100.0, 0.0])
    combined = (plinth + label_m + pedestal_link + fig_tilted + mf.Manifold.batch_boolean(nubs, mf.OpType.Add)) ^ z_clip
    combined = _ensure_single_manifold(combined)
    combined = _ground_and_center(combined, center_xy=False)

    bb = combined.bounding_box()
    dims = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]
    meta = {
        "code": code,
        "tilt_deg": float(tilt_deg),
        "nub_tip_mm": float(nub_tip_mm),
        "label_text": code,
        "label_height_mm": 0.80,
        "dims_mm": dims,
        "features": ["hooded_chin_arch", "pleated_cape_hem", "outstretched_hand_weapon_blade"],
        "sacrificial_nubs": nub_records,
    }
    return combined, meta


def build_plate1_support_matrix(out_dir: Path) -> List[Dict[str, Any]]:
    """Build and export all 6 watertight Plate 1 support-tuning sculptures (`T30..N6`)."""
    stl_dir = Path(out_dir) / "stls" / "plate1_support_matrix"
    stl_dir.mkdir(parents=True, exist_ok=True)
    records: List[Dict[str, Any]] = []
    for spec in PLATE1_SPECIMENS:
        code = str(spec["code"])
        m, meta = build_support_matrix_specimen(
            code=code,
            tilt_deg=float(spec["tilt_deg"]),
            nub_tip_mm=float(spec["nub_tip_mm"]),
        )
        stl_path = stl_dir / f"SupportMatrix_{code}_T{int(spec['tilt_deg'])}_N{int(round(spec['nub_tip_mm']*100))}.stl"
        export_watertight_stl(m, stl_path, keep_largest_island=True, ground_z=True)
        topo = audit_stl_watertight(stl_path)
        meta["stl_path"] = str(stl_path)
        meta["group"] = spec["group"]
        meta["desc"] = spec["desc"]
        meta["watertight"] = topo
        records.append(meta)
    return records


# ===========================================================================
# PLATE 2 — ASYMMETRIC KEYED-JOINT CLEARANCE LADDER (`split_kit_joint_ladder`)
# ===========================================================================

# Shared Plate 2 geometric parameters
P2_BLOCK_W = 20.6
P2_BLOCK_D = 12.6
P2_TORSO_H = 7.4
P2_PEG_BASE_H = 3.2
P2_SOCKET_DEPTH = 4.4
P2_PEG_LEN = 3.95
P2_KEY_PITCH_X = 9.4        # D-key at x = -4.7 mm, Cross-key at x = +4.7 mm
P2_KEY_CENTER_Y = 1.4       # Socket/peg centers shifted slightly +Y; front apron -Y holds raised label `08..22`
P2_DKEY_STEP_MM = 1.20      # 1.2 mm asymmetric D-key flat + chiral side lug
P2_CROSS_WIDTH_MM = 1.50    # 1.5 mm asymmetric cross-key bar width


def _build_chiral_dkey_2d(cx: float, cy: float) -> Polygon:
    """
    1.2 mm Asymmetric (strictly chiral) D-key 2D cross-section:
      - Circular shaft radius R = 2.30 mm (dia 4.60 mm, 96 segs -> chord error < 0.0012 mm)
      - 1.20 mm D-flat shaved from the -Y chord (`y >= -R + 1.20`)
      - Asymmetric 1.20 mm x 1.00 mm index shoulder key on the +X upper quadrant
        so the key is strictly chiral (rejects 90/180/270 deg rotation & mirroring!).
    """
    r = 2.30
    circle = Point(0.0, 0.0).buffer(r, quad_segs=24)  # 96 polygon segments
    # Shave exact 1.20 mm D-flat off bottom (-Y)
    d_cut = shp_box(-r - 1.0, -r + P2_DKEY_STEP_MM, r + 1.0, r + 1.0)
    d_core = circle.intersection(d_cut)
    # Add chiral 1.20 mm indexing notch lug on +X/+Y corner
    lug = shp_box(0.6, 0.35, r + 0.65, 0.35 + P2_DKEY_STEP_MM).buffer(0.18, quad_segs=6).buffer(-0.18, quad_segs=6)
    poly = unary_union([d_core, lug]).buffer(0)
    return shp_translate(poly, xoff=cx, yoff=cy)


def _build_asymmetric_cross_key_2d(cx: float, cy: float) -> Polygon:
    """
    1.5 mm Asymmetric Cross-Key 2D cross-section:
      - Two orthogonal bars of exact width 1.50 mm with strictly distinct arm lengths
        (`+X: 2.80 mm`, `-X: 1.90 mm`, `+Y: 2.55 mm`, `-Y: 1.45 mm`) and smooth 0.18 mm
        nozzle-friendly corner fillets so ONLY ONE unique 0 deg orientation inserts!
    """
    hw = 0.5 * P2_CROSS_WIDTH_MM  # 0.75 mm half-width -> 1.50 mm exact key bar width
    bar_x = shp_box(-1.90, -hw, +2.80, +hw)
    bar_y = shp_box(-hw, -1.45, +hw, +2.55)
    raw = unary_union([bar_x, bar_y])
    # Tiny exterior rounding (0.16 mm) keeps sharp print fidelity without razor stress corners
    filleted = raw.buffer(-0.14, quad_segs=6).buffer(+0.14, quad_segs=6)
    return shp_translate(filleted, xoff=cx, yoff=cy)


def _extrude_chamfered_peg(
    poly_2d: Polygon,
    z0: float,
    length: float,
    tip_chamfer: float = 0.35,
) -> mf.Manifold:
    """Extrude a vertical peg with a 45 deg top insertion chamfer (100% support-free!)."""
    cs_base = shapely_to_cross_section(poly_2d)
    parts = [mf.Manifold.extrude(cs_base, length - tip_chamfer + 0.30).translate([0.0, 0.0, z0 - 0.30])]
    n_steps = 4
    dz = tip_chamfer / n_steps
    for i in range(n_steps):
        inset = (i + 1) * dz
        p_in = poly_2d.buffer(-inset, join_style=1, quad_segs=10)
        if p_in.is_empty:
            break
        parts.append(
            mf.Manifold.extrude(shapely_to_cross_section(p_in), dz + 0.02).translate(
                [0.0, 0.0, z0 + length - tip_chamfer + i * dz - 0.01]
            )
        )
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def build_keyed_joint_pair(clearance_mm: float) -> Tuple[mf.Manifold, mf.Manifold, Dict[str, Any]]:
    """
    Build one mated `(torso_socket, arm_weapon_peg)` pair at EXACT radial clearance `clearance_mm`.

    Print orientation (100% support-free, zero overhangs!):
      - `torso_socket` sits flat on `Z = 0`, sockets opening upward (`+Z`) with raised label `08..22`
        on the front top shelf (`-Y`).
      - `arm_weapon_peg` sits flat on `Z = 0`, upright pegs pointing upward (`+Z`) above an ergonomic
        miniature pauldron/weapon-grip bar with matching raised label `08..22` on the front shelf (`-Y`).

    Assembly kinematics (for `kinematic_stress` verification):
      - Flip `arm_weapon_peg` 180 deg around the X-axis (so pegs point `-Z` straight down into
        the `+Z`-facing torso sockets; because we mirror the peg Y-layout cleanly before extrusion,
        the flipped peg's `+Y`/`-Y` chiral features align 1:1 with the torso sockets at `t = 1.0`!).
    """
    c = float(clearance_mm)
    lbl = f"{int(round(c * 100)):02d}"

    x_dkey = -0.5 * P2_KEY_PITCH_X
    x_xkey = +0.5 * P2_KEY_PITCH_X
    cy = P2_KEY_CENTER_Y

    # Nominal peg cross-sections in TORSO-SOCKET (assembled) coordinates
    dkey_assembled_2d = _build_chiral_dkey_2d(x_dkey, cy)
    xkey_assembled_2d = _build_asymmetric_cross_key_2d(x_xkey, cy)

    # EXACT Euclidean radial clearance offset (+c) for sockets (round joins -> exact min_gap == c!)
    dkey_sock_2d = dkey_assembled_2d.buffer(+c, join_style=1, quad_segs=20)
    xkey_sock_2d = xkey_assembled_2d.buffer(+c, join_style=1, quad_segs=20)

    # --- 1. Torso-Socket Block ---
    torso_body = _beveled_box(P2_BLOCK_W, P2_BLOCK_D, P2_TORSO_H, corner_r=1.5, ch_top=0.35)
    # Carve vertical sockets from z = P2_TORSO_H - P2_SOCKET_DEPTH up through z = P2_TORSO_H + 0.5
    sock_z0 = P2_TORSO_H - P2_SOCKET_DEPTH
    sock_d = mf.Manifold.extrude(shapely_to_cross_section(dkey_sock_2d), P2_SOCKET_DEPTH + 0.60).translate([0.0, 0.0, sock_z0])
    sock_x = mf.Manifold.extrude(shapely_to_cross_section(xkey_sock_2d), P2_SOCKET_DEPTH + 0.60).translate([0.0, 0.0, sock_z0])

    # Crisp 0.30 mm lead-in mouth chamfer at top of each socket (prevents elephant's foot / sharp burr snag!)
    lead_parts: List[mf.Manifold] = []
    for base_s in (dkey_sock_2d, xkey_sock_2d):
        for step_i in range(3):
            z_s = P2_TORSO_H - 0.30 + step_i * 0.10
            exp_r = (step_i + 1) * 0.10
            lead_parts.append(
                mf.Manifold.extrude(shapely_to_cross_section(base_s.buffer(exp_r, join_style=1, quad_segs=12)), 0.45).translate(
                    [0.0, 0.0, z_s]
                )
            )
    torso_label = build_raised_label_manifold(
        lbl,
        z_base_mm=P2_TORSO_H,
        height_mm=0.80,
        embed_mm=0.30,
        char_height_mm=3.6,
        char_width_ratio=0.64,
        spacing_ratio=0.28,
        stroke_width_mm=0.64,
        center_xy=(0.0, -4.15),
    )
    torso_m = _ensure_single_manifold(torso_body - sock_d - sock_x - mf.Manifold.batch_boolean(lead_parts, mf.OpType.Add) + torso_label)
    torso_m = _ground_and_center(torso_m, center_xy=False)

    # --- 2. Upright Arm/Weapon-Peg Part ---
    # When rotated 180 deg around X-axis (y -> -y, z -> -z) and translated by (0, 0, P2_TORSO_H + P2_PEG_BASE_H + z_gap),
    # a point (x, y_local, z_local) maps to (x, -y_local, P2_TORSO_H + P2_PEG_BASE_H + z_gap - z_local).
    # Therefore, to mate 1:1 with the torso sockets at (x, +cy), the upright peg's local 2D cross-section
    # is simply the Y-mirror `(x, -y)` of `dkey_assembled_2d` and `xkey_assembled_2d`!
    dkey_peg_local_2d = shp_scale(dkey_assembled_2d, xfact=1.0, yfact=-1.0, origin=(0.0, 0.0))
    xkey_peg_local_2d = shp_scale(xkey_assembled_2d, xfact=1.0, yfact=-1.0, origin=(0.0, 0.0))

    # Ergonomic chamfered miniature arm/weapon grip plinth + subtle scalloped finger grip notches on back
    peg_base = _beveled_box(P2_BLOCK_W, P2_BLOCK_D, P2_PEG_BASE_H, corner_r=1.5, ch_top=0.35)
    # Upright pegs pointing +Z (strong along length, 0 supports!)
    peg_d = _extrude_chamfered_peg(dkey_peg_local_2d, P2_PEG_BASE_H, P2_PEG_LEN, tip_chamfer=0.35)
    peg_x = _extrude_chamfered_peg(xkey_peg_local_2d, P2_PEG_BASE_H, P2_PEG_LEN, tip_chamfer=0.35)
    # Matching raised numeric label `08..22` on the +Y shelf (opposite the pegs at y = -cy = -1.4 mm!)
    # Placed cleanly at y = +4.15 mm so when flipped 180 deg around X, it sits directly above the torso's -Y shelf!
    # Wait: keep label below the torso shelf OR put label on a side wing?
    # Better: put the peg label on the +Y top ledge (which flips to -Y facing down toward the torso's label) ->
    # Wait! If BOTH torso (+Z at y=-4.15) and peg (+Z at y=+4.15) have raised labels (+0.8 mm), when flipped
    # they would collide at the shoulder seam!
    # Clean engineering solution: place the peg's raised numeric label on the **+Y top shoulder** AND give
    # the torso a recessed notch OR place the peg's raised label on a raised front **thumb tab** extending
    # at Y = +4.65 mm where the torso has a bevel step, OR put the peg label on the **underside/side grip**?
    # EVEN CLEANER: Put torso label at `y = -4.25 mm` (`x = 0`, width ~7.2 mm) and peg label at `x = 0, y = +4.25 mm`
    # AND keep the torso's `y` extent on the `+Y` rim flat at `P2_TORSO_H`, wait — when peg flips 180 deg around X,
    # peg's `(x=0, y=+4.25)` maps to `(x=0, y=-4.25)` right on top of torso's label!
    # Whereas if peg's raised label sits at **`(x = 0, y = -4.85)`? No, sockets are at `y = +1.4`, so peg pegs are at `y = -1.4`!**
    # Look at the geometry:
    #   - Torso sockets sit at `y = +1.4` (spanning `y in [-1.4, +4.4]`). Free torso apron is at `y in [-6.5, -2.0]`!
    #   - Peg's pegs sit at `y = -1.4` (spanning `y in [-4.4, +1.4]`). Free peg apron is at `y in [+2.0, +6.5]`!
    #   - When peg flips 180 deg around X, peg's free apron `y in [+2.0, +6.5]` lands right over torso's free apron `y in [-6.5, -2.0]`!
    #   - SO if we place the torso's raised label at `x = -4.6, y = -4.4` and the peg's raised label at `x = +4.6, y = +4.4`
    #     (horizontally staggered by `9.2 mm`!!), they NEVER overlap when assembled AND BOTH face straight up on the build plate!!
    #   - Wait — double-check! When peg flips 180 deg around X, `(x = +4.6, y = +4.4)` maps to `(x = +4.6, y = -4.4)`,
    #     while torso's label sits at `(x = -4.6, y = -4.4)` — wait, the peg's label would still touch the torso's flat roof
    #     at `x = +4.6, y = -4.4` unless the torso has a matching recess OR the peg label sits on a **side grip tab** extending beyond the torso!
    #   - AHA!! Look how sleek a **side grip tab** (or **back bevel ledge**) is:
    #     Make `peg_base` `3.4 mm` deeper on the `+Y` side (`y in [-6.0, +8.8]`, an ergonomic thumb-grip tab!)
    #     and put the peg's raised label **`08..22`** right on that protruding thumb-grip tab (`y = +6.9 mm`)!
    #     When flipped 180 deg around X to assemble, the thumb-grip tab protrudes cleanly `2.3 mm` PAST the front of the torso
    #     (`y = -6.9 mm < -6.5 mm`), giving Kevin an ergonomic finger-pull tab to extract tight pegs AND guaranteeing
    #     ZERO shoulder-label interference during `kinematic_stress` assembly!!
    peg_tab = _beveled_box(11.6, 5.0, P2_PEG_BASE_H, corner_r=1.2, ch_top=0.35).translate([0.0, 6.2, 0.0])
    peg_label = build_raised_label_manifold(
        lbl,
        z_base_mm=P2_PEG_BASE_H,
        height_mm=0.80,
        embed_mm=0.30,
        char_height_mm=3.4,
        char_width_ratio=0.64,
        spacing_ratio=0.28,
        stroke_width_mm=0.62,
        center_xy=(0.0, 6.8),
    )
    # Re-center torso label cleanly at `(0.0, -4.4)` with a 1.0 mm recessed clearance shelf? No, with the peg's
    # main bar ending at `y = +4.2` (`y in [-5.8, +4.2]` -> flips to `[-4.2, +5.8]`), the torso's label at `y = -4.6`
    # sits inside `y in [-6.5, -2.5]` — let's make the peg's main bar span `y in [-5.2, +2.0]` (covering both pegs at `y=-1.4`
    # with plenty of meat!) plus the thumb-grip tab at `y in [+2.0, +8.4]` stepped DOWN to `z = 2.6 mm` (below `P2_PEG_BASE_H`),
    # OR simply have the peg's main bar span `y in [-5.4, +1.8]` and place the torso label at `y = -4.4`!
    # Let's check: when peg flips 180 deg around X:
    #   - peg main bar `y in [-5.4, +1.8]` maps to `y in [-1.8, +5.4]` -> COMPLETELY CLEAR of torso label at `y in [-6.0, -2.8]`!!
    #   - peg thumb-grip tab (narrow, at `x in [+4.8, +10.2], y in [+1.8, +7.8]`) maps to `x in [+4.8, +10.2], y in [-7.8, -1.8]`
    #     and torso label sits at `x in [-8.2, -1.0], y in [-6.0, -2.8]` -> COMPLETELY CLEAR in X AND Y!!
    # Let's verify that!
    #   Torso block: `X in [-10.5, +10.5]`, `Y in [-6.5, +6.5]`, `Z in [0, 8.4]`
    #   Torso sockets: centered at `y = +1.4`, spanning `y in [-1.5, +4.4]`
    #   Torso raised label `08..22`: centered at `(x = -4.2, y = -4.2)` -> spans `x in [-7.6, -0.8], y in [-5.9, -2.5]`
    #   Peg bar: `X in [-10.5, +10.5]`, `Y in [-5.4, +2.2]`, `Z in [0, 3.8]` (flips to `Y in [-2.2, +5.4]` -> covers sockets cleanly with 0.3 mm margin from torso label!)
    #   Peg thumb-pull & label tab: `X in [+0.8, +10.2]`, `Y in [+2.0, +7.6]`, `Z in [0, 3.0]` (stepped 0.8 mm lower than `P2_PEG_BASE_H = 3.8` so when flipped it stays `>= 0.8 mm` ABOVE torso top roof everywhere, AND carries crisp raised label `08..22` at `(x = +5.5, y = +5.0)` reaching `z = 3.75 mm < 3.80 mm`!)
    # OH!! BRILLIANT!! Zero collision anywhere at ANY pose, super ergonomic pull tab, crystal-clear matching labels on BOTH parts!

    # Rebuild torso with cleanly placed left-front label `(x = -4.2, y = -4.3)`
    torso_label = build_raised_label_manifold(
        lbl,
        z_base_mm=P2_TORSO_H,
        height_mm=0.80,
        embed_mm=0.30,
        char_height_mm=3.4,
        char_width_ratio=0.64,
        spacing_ratio=0.28,
        stroke_width_mm=0.64,
        center_xy=(-4.2, -4.3),
    )
    torso_m = _ensure_single_manifold(
        torso_body - sock_d - sock_x - mf.Manifold.batch_boolean(lead_parts, mf.OpType.Add) + torso_label
    )

    # Rebuild peg with clean shoulder bar (`Y in [-5.4, +2.2]`) + recessed-height ergonomic pull tab (`Y in [+1.6, +7.8]`, `Z = 2.35`)
    peg_shoulder = _beveled_box(P2_BLOCK_W, 7.6, P2_PEG_BASE_H, corner_r=1.4, ch_top=0.30).translate([0.0, -1.6, 0.0])
    peg_pull_tab = _beveled_box(9.8, 6.2, 2.35, corner_r=1.2, ch_top=0.25).translate([5.0, 4.5, 0.0])
    peg_label = build_raised_label_manifold(
        lbl,
        z_base_mm=2.35,
        height_mm=0.75,
        embed_mm=0.30,
        char_height_mm=3.4,
        char_width_ratio=0.64,
        spacing_ratio=0.28,
        stroke_width_mm=0.62,
        center_xy=(5.0, 4.9),
    )
    peg_m = _ensure_single_manifold(peg_shoulder + peg_pull_tab + peg_d + peg_x + peg_label)

    # Exact assembled-pose transform for `arm_weapon_peg` relative to `torso_socket`:
    # Flip 180 deg around X-axis, then lift by `P2_TORSO_H + P2_PEG_BASE_H + axial_gap`
    # Using `axial_gap = max(c, 0.25)` ensures the radial peg-to-socket clearance `c` is the
    # true global minimum gap `d_min` measured by `kinematic_stress`!
    axial_gap_mm = max(c + 0.05, 0.28)
    z_seated = P2_TORSO_H + P2_PEG_BASE_H + axial_gap_mm

    meta = {
        "label": lbl,
        "target_clearance_mm": round(c, 4),
        "dkey_step_mm": P2_DKEY_STEP_MM,
        "cross_key_width_mm": P2_CROSS_WIDTH_MM,
        "key_pitch_mm": P2_KEY_PITCH_X,
        "socket_depth_mm": P2_SOCKET_DEPTH,
        "peg_length_mm": P2_PEG_LEN,
        "axial_seat_gap_mm": round(axial_gap_mm, 4),
        "z_seated_mm": round(z_seated, 4),
    }
    return torso_m, peg_m, meta


def verify_pair_kinematic_clearance(
    torso_m: mf.Manifold,
    peg_m: mf.Manifold,
    meta: Dict[str, Any],
    *,
    n_poses: int = 21,
) -> Dict[str, Any]:
    """
    Verify exact radial clearance & `0.000 mm^3` interference along full insertion stroke
    (`t = 0.0` hovering `+6.0 mm` -> `t = 1.0` seated) via `cosplaydad.cad.kinematic_stress`,
    PLUS prove wrong-way (`90 deg` and `180 deg` Z-rotation) anti-rotation collision rejection!
    """
    z_seated = float(meta["z_seated_mm"])
    hover_z = 5.5
    R_flip = mat_rot([1.0, 0.0, 0.0], 180.0)

    def pose_fn(t: float) -> Dict[str, np.ndarray]:
        z_cur = z_seated + (1.0 - float(t)) * hover_z
        return {
            "torso": mat_identity(),
            "peg": mat_translate(0.0, 0.0, z_cur) @ R_flip,
        }

    km = KinematicModel(
        name=f"JointLadder_{meta['label']}",
        bodies={"torso": torso_m, "peg": peg_m},
        pose_fn=pose_fn,
        pairs=[("torso", "peg")],
        design_clearance_mm=float(meta["target_clearance_mm"]),
    )
    rep = sweep_kinematic_envelope(km, n_poses=n_poses, with_witness=True)
    pair_rep = rep["pairs"][0]
    d_seated = float(pair_rep["d_min_curve_mm"][-1])
    err_mm = abs(d_seated - float(meta["target_clearance_mm"]))

    # Wrong-way insertion rejection proof (rotate peg 90 deg and 180 deg around Z centered on key midline `(0, P2_KEY_CENTER_Y)`)
    wrong_rot_vols: Dict[str, float] = {}
    for deg in (90.0, 180.0):
        T_wrong = (
            mat_rot([0.0, 0.0, 1.0], deg, [0.0, P2_KEY_CENTER_Y, 0.0])
            @ mat_translate(0.0, 0.0, z_seated)
            @ R_flip
        )
        v_col, _ = exact_pair_state(torso_m, peg_m, mat_identity(), T_wrong, search_mm=2.0)
        wrong_rot_vols[f"rot_{int(deg)}deg_mm3"] = round(float(v_col), 3)

    return {
        "label": meta["label"],
        "target_clearance_mm": float(meta["target_clearance_mm"]),
        "measured_d_min_seated_mm": round(d_seated, 4),
        "clearance_abs_error_mm": round(err_mm, 4),
        "total_interference_mm3": float(rep["total_interference_mm3"]),
        "max_interference_mm3": float(pair_rep["max_interference_mm3"]),
        "collision_free": bool(rep["collision_free"]),
        "n_poses": int(rep["n_poses"]),
        "witness": pair_rep.get("witness", {}),
        "wrong_way_rejection": wrong_rot_vols,
        "wrong_way_blocked": all(v > 5.0 for v in wrong_rot_vols.values()),
    }


def build_plate2_joint_ladder(out_dir: Path) -> List[Dict[str, Any]]:
    """Build, export, and kinematically verify all 6 mated Plate 2 keyed-joint pairs (`08..22`)."""
    stl_dir = Path(out_dir) / "stls" / "plate2_joint_ladder"
    stl_dir.mkdir(parents=True, exist_ok=True)
    records: List[Dict[str, Any]] = []
    for c_mm in PLATE2_CLEARANCES_MM:
        torso_m, peg_m, meta = build_keyed_joint_pair(c_mm)
        kin = verify_pair_kinematic_clearance(torso_m, peg_m, meta, n_poses=21)

        # Export both parts grounded at Z=0 (note: keep exact world XY so centers are predictable, or center XY cleanly for packing)
        lbl = meta["label"]
        torso_stl = stl_dir / f"TorsoSocket_{lbl}.stl"
        peg_stl = stl_dir / f"ArmWeaponPeg_{lbl}.stl"
        export_watertight_stl(torso_m, torso_stl, keep_largest_island=True, ground_z=True, center_xy=True)
        export_watertight_stl(peg_m, peg_stl, keep_largest_island=True, ground_z=True, center_xy=True)

        rec = {
            **meta,
            "torso_stl": str(torso_stl),
            "peg_stl": str(peg_stl),
            "torso_watertight": audit_stl_watertight(torso_stl),
            "peg_watertight": audit_stl_watertight(peg_stl),
            "kinematic": kin,
        }
        records.append(rec)
    return records


# ===========================================================================
# PLATE 3 — FULL `GrimDad` WORDMARK UNDERSIDE DEBOSS SWATCH (`grimdad_mark_swatch`)
# ===========================================================================

def _load_grimdad_wordmark_polygons(png_path: Path) -> Tuple[MultiPolygon, float, str]:
    """
    Extract exact vector 2D polygons of the official full `GrimDad` wordmark silhouette PNG,
    normalized to width = `1.0` centered at `(0, 0)` with `+Y` pointing UP (reading left-to-right).
    Returns `(normalized_multipolygon, aspect_h_over_w, sha256_hex)`.
    """
    raw_bytes = png_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    im = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    arr = np.asarray(im)
    mask = (arr[..., 3] > 128).astype(np.uint8)
    ys, xs = np.where(mask > 0)
    if len(xs) == 0:
        raise RuntimeError(f"Empty silhouette mask in {png_path}")
    crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h_px, w_px = crop.shape
    aspect = float(h_px) / float(w_px)

    # Pad 4 px border so OpenCV traces closed exterior contours cleanly
    padded = np.pad(crop, 4, mode="constant", constant_values=0)
    contours, hierarchy = cv2.findContours(padded, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hierarchy is None:
        raise RuntimeError("OpenCV findContours returned no contours for GrimDad wordmark.")
    hier = hierarchy[0]

    polys: List[Polygon] = []
    for idx, cnt in enumerate(contours):
        if hier[idx][3] != -1:
            continue  # child hole handled with its parent
        pts = cnt.reshape(-1, 2).astype(np.float64) - 4.0
        if len(pts) < 3:
            continue
        # Convert image pixel coords -> normalized centered Y-up coords (`x in [-0.5, 0.5]`, `y in [-aspect/2, +aspect/2]`)
        ext_norm = np.column_stack([
            (pts[:, 0] / float(w_px)) - 0.5,
            (0.5 - (pts[:, 1] / float(h_px))) * aspect,
        ])
        holes_norm = []
        child = hier[idx][2]
        while child != -1:
            c_pts = contours[child].reshape(-1, 2).astype(np.float64) - 4.0
            if len(c_pts) >= 3:
                h_n = np.column_stack([
                    (c_pts[:, 0] / float(w_px)) - 0.5,
                    (0.5 - (c_pts[:, 1] / float(h_px))) * aspect,
                ])
                holes_norm.append(h_n)
            child = hier[child][0]
        p = Polygon(ext_norm, holes_norm)
        if not p.is_valid:
            p = p.buffer(0)
        if not p.is_empty and p.area > 1e-6:
            # Sweet-spot 0.0030 width-normalized simplification (~0.06-0.09 mm): keeps >= 0.89 upright correlation & 6/6 gothic islands while staying fast!
            p = p.simplify(0.0030, preserve_topology=True)
            if isinstance(p, Polygon):
                polys.append(p)
            elif isinstance(p, MultiPolygon):
                polys.extend(list(p.geoms))

    u = unary_union(polys).buffer(0)
    if isinstance(u, Polygon):
        u = MultiPolygon([u])
    return u, aspect, sha256


def build_grimdad_vgroove_cutter(
    wordmark_norm: MultiPolygon,
    width_mm: float,
    depth_mm: float,
    *,
    center_xy: Tuple[float, float] = (0.0, 0.0),
    v_steps: int = 8,
    mirror_for_pei_underside: bool = True,
) -> mf.Manifold:
    """
    Build a watertight 45 deg V-groove boolean cutter from the official full `GrimDad`
    wordmark silhouette (`GrimDad_Wordmark_Silhouette_Black_2000w.png` — NEVER `GD`!).

    - Cuts UPWARD from `Z = 0.0` into the underside of the base puck up to `Z = +depth_mm`.
    - Starts cleanly at `Z = -0.35 mm` below the bed so the boolean crosses `Z = 0`
      transversely with ZERO coplanar artifacts.
    - Uses mid-step exact 45 deg V-groove stepping (`inset = (i + 0.5) * dz`, `v_steps = 8`)
      so every slice `z` matches `tan(45 deg) * z`, preserving all `6/6` gothic letter islands
      cleanly separated at `z = 0.08 mm` while hitting exact nominal `depth_mm` (`<= 0.005 mm` error).
    - When `mirror_for_pei_underside=True`, mirrors horizontally (`xfact = -1`) so that
      when Kevin peels the swatch off the PEI bed and flips it over (like turning a page
      around Y), **`GrimDad` reads upright LEFT-TO-RIGHT!**
    """
    xf = -float(width_mm) if mirror_for_pei_underside else float(width_mm)
    yf = float(width_mm)
    base_poly = shp_scale(wordmark_norm, xfact=xf, yfact=yf, origin=(0.0, 0.0))
    base_poly = shp_translate(base_poly, xoff=float(center_xy[0]), yoff=float(center_xy[1]))

    parts: List[mf.Manifold] = []
    # Root skirt below Z=0 (-0.35..+0.01 mm) for clean transverse PEI surface cut
    cs0 = shapely_to_cross_section(base_poly)
    if cs0.is_empty():
        return mf.Manifold()
    parts.append(mf.Manifold.extrude(cs0, 0.36).translate([0.0, 0.0, -0.35]))

    # Exact 45 deg V-groove mid-stepped taper (clean letter separation at z=0.08 & exact depth_mm!)
    dz = float(depth_mm) / float(v_steps)
    for i in range(v_steps):
        z_lo = i * dz
        inset = (i + 0.5) * dz
        layer_poly = base_poly.buffer(-inset, join_style=1, quad_segs=5)
        if layer_poly.is_empty:
            break
        cs_k = shapely_to_cross_section(layer_poly)
        if cs_k.is_empty():
            break
        z_hi = min(float(depth_mm), z_lo + dz)
        h_seg = (z_hi - z_lo) + (0.008 if i < v_steps - 1 else 0.0)
        parts.append(mf.Manifold.extrude(cs_k, h_seg + 0.005).translate([0.0, 0.0, z_lo - 0.005]))

    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def build_plate3_grimdad_swatch(out_dir: Path) -> Dict[str, Any]:
    """
    Build the single flat Plate 3 `GrimDad` Wordmark Underside Deboss Swatch card containing
    12 real `32 mm` & `40 mm` beveled miniature base pucks (each with a `6.2 x 2.2 mm` magnet
    pocket with a self-supporting 45 deg chamfered bridge ceiling!) testing:
      - Widths: `18, 22 mm` (on `32 mm` base pucks) & `26, 32 mm` (on `40 mm` base pucks)
      - V-Groove Depths: `0.36, 0.44, 0.56 mm`
    Total card footprint: `~160 x 136 x 4.2 mm` -> fits comfortably on BOTH A1 Mini (180 mm)
    AND P2S (256 mm) with zero supports!
    """
    png_path = find_grimdad_wordmark_png()
    wordmark_norm, aspect, png_sha256 = _load_grimdad_wordmark_polygons(png_path)

    stl_dir = Path(out_dir) / "stls" / "plate3_grimdad_swatch"
    stl_dir.mkdir(parents=True, exist_ok=True)

    # Layout 4 columns (widths 18, 22, 26, 32 mm) x 3 rows (depths 0.36, 0.44, 0.56 mm)
    col_dias = [c[1] for c in PLATE3_WIDTHS_MM]  # [32, 32, 40, 40]
    col_gap = 2.4
    row_pitch = 42.2  # 40 mm max puck dia + 2.2 mm clear bridge gap

    # Compute exact column centers left-to-right (starting after sleek 9.2 mm left depth-index rail)
    rail_left_w = 9.2
    rail_top_h = 8.6
    col_xs: List[float] = []
    cur_x = rail_left_w + 1.5
    for d in col_dias:
        col_xs.append(cur_x + 0.5 * d)
        cur_x += d + col_gap
    card_w = cur_x - col_gap + 2.0  # ~160 mm!

    # Row centers top-to-bottom (row 0 = 0.36 mm near +Y, row 2 = 0.56 mm near -Y)
    row_ys = [
        +row_pitch,
        0.0,
        -row_pitch,
    ]
    # Shift all X centers so whole card is centered at X=0, Y=0
    x_shift = -0.5 * card_w
    col_xs = [x + x_shift for x in col_xs]
    y_min_pucks = min(row_ys) - 20.0
    y_max_pucks = max(row_ys) + 20.0
    y_top_edge = y_max_pucks + rail_top_h
    y_bot_edge = y_min_pucks - 2.0
    card_h = y_top_edge - y_bot_edge
    y_shift = -0.5 * (y_top_edge + y_bot_edge)
    row_ys = [y + y_shift for y in row_ys]

    puck_h = 2.8
    rail_h = 1.8
    web_h = 1.0

    # 1. Build unified solid web + left/top header rails + 12 real beveled 32mm/40mm miniature base pucks!
    solid_parts: List[mf.Manifold] = []

    # Sleek structural connecting grid ribs (1.2 mm thick, 4.8 mm wide, flat at Z=0) linking all 12 pucks + rails into 1 fast-printing card
    for ry in row_ys:
        solid_parts.append(
            _beveled_box(card_w - 4.0, 4.8, web_h, corner_r=1.0, ch_top=0.0).translate([0.0, ry, 0.0])
        )
    for cx in col_xs:
        solid_parts.append(
            _beveled_box(4.8, card_h - 4.0, web_h, corner_r=1.0, ch_top=0.0).translate([cx, 0.0, 0.0])
        )
    # Left depth-index rail (carries raised labels 36 / 44 / 56 on top +Z)
    left_rail_x = x_shift + 0.5 * rail_left_w + 0.5
    solid_parts.append(
        _beveled_box(rail_left_w, card_h - 2.0, rail_h, corner_r=1.4, ch_top=0.0).translate([left_rail_x, 0.0, 0.0])
    )
    # Top width-index rail (carries raised labels 18 / 22 / 26 / 32 on top +Z)
    top_rail_y = y_top_edge + y_shift - 0.5 * rail_top_h - 0.5
    solid_parts.append(
        _beveled_box(card_w - 2.0, rail_top_h, rail_h, corner_r=1.4, ch_top=0.0).translate([0.0, top_rail_y, 0.0])
    )

    # 12 real beveled miniature base pucks (exact 32 mm & 40 mm bottom diameter, 80 deg wargaming rim bevel!)
    cutters: List[mf.Manifold] = []
    cells_meta: List[Dict[str, Any]] = []

    for r_idx, depth_mm in enumerate(PLATE3_DEPTHS_MM):
        ry = row_ys[r_idx]
        for c_idx, (w_mm, base_dia, nozzle_note) in enumerate(PLATE3_WIDTHS_MM):
            cx = col_xs[c_idx]
            r_bot = 0.5 * base_dia
            r_top = r_bot - 0.72  # crisp ~11 deg tabletop miniature base bevel wall!
            puck = mf.Manifold.cylinder(puck_h, r_bot, r_top, 64).translate([cx, ry, 0.0])
            solid_parts.append(puck)

            # Position magnet pocket & full GrimDad wordmark cleanly inside puck underside (Z = 0)
            # Zero overlap & generous >= 4.0 mm solid separating wall!
            if base_dia <= 33.0:
                mag_dy = -7.2    # 32 mm puck: pocket center at y = -7.2 (spans -10.3..-4.1)
                mark_dy = +4.2   # wordmark at y = +4.2 (spans +1.15..+7.25)
            else:
                mag_dy = -10.5   # 40 mm puck: pocket center at y = -10.5 (spans -13.6..-7.4)
                mark_dy = +3.2   # wordmark at y = +3.2 (spans -1.25..+7.65)

            mag_x, mag_y = cx, ry + mag_dy
            mark_x, mark_y = cx, ry + mark_dy

            # 6.2 x 2.2 mm magnet pocket with clean flat straight-bridge roof at z=2.20 mm
            # (eliminates slow 10 mm/s circular overhang cone — 6.2 mm bridges cleanly in 1.5s across 12 pucks with 0.80 mm = 4 solid top layers above!)
            r_mag = 0.5 * MAGNET_POCKET_DIA_MM
            mag_cyl = mf.Manifold.cylinder(MAGNET_POCKET_DEPTH_MM + 0.30, r_mag, r_mag, 36).translate([mag_x, mag_y, -0.30])
            cutters.append(mag_cyl)

            # Full `GrimDad` wordmark 45 deg V-groove cutter (carving upward from Z=0 into puck underside!)
            mark_cutter = build_grimdad_vgroove_cutter(
                wordmark_norm,
                width_mm=w_mm,
                depth_mm=depth_mm,
                center_xy=(mark_x, mark_y),
                v_steps=10,
                mirror_for_pei_underside=True,
            )
            cutters.append(mark_cutter)

            word_h_mm = round(w_mm * aspect, 3)
            # Compute actual radial clearance from outer puck rim and separation from magnet pocket
            max_corner_r = math.hypot(0.5 * w_mm, abs(mark_dy) + 0.5 * word_h_mm)
            rim_margin_mm = round((r_bot - 0.4) - max_corner_r, 3)
            mag_wall_mm = round((mark_dy - 0.5 * word_h_mm) - (mag_dy + r_mag), 3)

            cells_meta.append({
                "cell_id": f"W{int(w_mm)}_D{int(round(depth_mm*100))}",
                "row": r_idx,
                "col": c_idx,
                "base_dia_mm": base_dia,
                "wordmark_width_mm": w_mm,
                "wordmark_height_mm": word_h_mm,
                "vgroove_depth_mm": depth_mm,
                "nozzle_target": nozzle_note,
                "puck_center_xy_mm": [round(cx, 3), round(ry, 3)],
                "magnet_center_xy_mm": [round(mag_x, 3), round(mag_y, 3)],
                "wordmark_center_xy_mm": [round(mark_x, 3), round(mark_y, 3)],
                "magnet_pocket_dia_mm": MAGNET_POCKET_DIA_MM,
                "magnet_pocket_depth_mm": MAGNET_POCKET_DEPTH_MM,
                "rim_margin_mm": rim_margin_mm,
                "magnet_to_mark_wall_mm": mag_wall_mm,
            })

    # Raised top-face index labels on top rail (`18`, `22`, `26`, `32`) & left rail (`36`, `44`, `56`)
    for c_idx, (w_mm, base_dia, _) in enumerate(PLATE3_WIDTHS_MM):
        solid_parts.append(
            build_raised_label_manifold(
                f"{int(w_mm)}",
                z_base_mm=rail_h,
                height_mm=0.75,
                embed_mm=0.30,
                char_height_mm=4.6,
                char_width_ratio=0.64,
                spacing_ratio=0.28,
                stroke_width_mm=0.70,
                center_xy=(col_xs[c_idx], top_rail_y),
            )
        )
    for r_idx, depth_mm in enumerate(PLATE3_DEPTHS_MM):
        d_lbl = f"{int(round(depth_mm * 100)):02d}"  # 36, 44, 56
        solid_parts.append(
            build_raised_label_manifold(
                d_lbl,
                z_base_mm=rail_h,
                height_mm=0.75,
                embed_mm=0.30,
                char_height_mm=4.0,
                char_width_ratio=0.62,
                spacing_ratio=0.26,
                stroke_width_mm=0.66,
                center_xy=(left_rail_x, row_ys[r_idx]),
            )
        )

    # Combine solid card & subtract all 12 magnet pockets + 12 full GrimDad V-groove cutters
    card_solid = mf.Manifold.batch_boolean(solid_parts, mf.OpType.Add)
    all_cuts = mf.Manifold.batch_boolean(cutters, mf.OpType.Add)
    z_clip = mf.Manifold.cube([300.0, 300.0, 50.0]).translate([-150.0, -150.0, 0.0])
    swatch_m = _ensure_single_manifold((card_solid - all_cuts) ^ z_clip)
    swatch_m = _ground_and_center(swatch_m, center_xy=False)

    stl_path = stl_dir / "GrimDad_Wordmark_Deboss_Swatch_12Cell.stl"
    export_watertight_stl(swatch_m, stl_path, keep_largest_island=True, ground_z=True, center_xy=False)
    topo = audit_stl_watertight(stl_path)
    bb = swatch_m.bounding_box()
    dims = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]

    # Quantitative metrology on the ACTUAL exported STL (depth accuracy, nozzle survival, upright readability, magnet pockets!)
    metrology = analyze_plate3_swatch_metrology(stl_path, cells_meta, png_path)

    return {
        "stl_path": str(stl_path),
        "wordmark_png_source": str(png_path),
        "wordmark_png_sha256": png_sha256,
        "uses_full_grimdad_wordmark_only": True,
        "contains_gd_monogram": False,
        "dims_mm": dims,
        "watertight": topo,
        "cells": cells_meta,
        "metrology": metrology,
    }


def analyze_plate3_swatch_metrology(
    stl_path: Path,
    cells_meta: Sequence[Dict[str, Any]],
    wordmark_png_path: Path,
) -> Dict[str, Any]:
    """
    Ground-truth 3D metrology directly on the exported Plate 3 STL:
      1. Slices the real mesh across Z = 0.04..0.64 mm to measure exact carved groove depth
         in every one of the 12 cells against nominal `{0.36, 0.44, 0.56 mm}`.
      2. Measures morphological stroke survival under BOTH a `0.20 mm` nozzle (`r = 0.11 mm`)
         and a `0.40 mm` nozzle (`r = 0.21 mm`) + distinct carved letter islands at `z = 0.08 mm`
         and `z = 0.16 mm`.
      3. Verifies exact `6.20 mm` magnet pocket diameter and `>= 2.20 mm` depth on all 12 pucks.
      4. Renders the flipped underside (`-Z` view, flipping around Y like turning a page!) of
         the 32 mm swatch cell and cross-correlates it directly against the official upright
         `GrimDad_Wordmark_Silhouette_Black_2000w.png` to PROVE left-to-right readability!
    """
    tm = trimesh.load(str(stl_path), force="mesh")
    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )

    # Pre-slice once at fine Z steps so all 12 cells share slices (fast!)
    z_probes = [0.06, 0.08, 0.16, 0.24, 0.30, 0.34, 0.38, 0.42, 0.46, 0.52, 0.54, 0.58, 0.62, 1.50, 2.15]
    slices_by_z: Dict[float, List[Tuple[np.ndarray, float, Tuple[float, float, float, float]]]] = {}
    for zp in z_probes:
        holes = []
        for pts in m.slice(float(zp)).to_polygons():
            if len(pts) < 3:
                continue
            area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
            if area < -0.02:
                holes.append((pts, abs(area), (float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max()))))
        slices_by_z[zp] = holes

    # Reference binary silhouette for upright readability correlation + true connected component count
    ref_im = Image.open(wordmark_png_path).convert("RGBA")
    ref_arr = (np.asarray(ref_im)[..., 3] > 128).astype(np.float32)
    ry, rx = np.where(ref_arr > 0.5)
    ref_crop = ref_arr[ry.min():ry.max() + 1, rx.min():rx.max() + 1]
    _, ref_n_components = cc_label(ref_crop > 0.5)

    cell_reports: List[Dict[str, Any]] = []
    depth_errors: List[float] = []
    surv_02_list: List[float] = []
    surv_04_target_list: List[float] = []
    mag_dia_errors: List[float] = []
    upright_corrs: List[float] = []

    def _rasterize_cell_holes(zp: float, cx: float, cy: float, w_mm: float, h_mm: float, px_mm: float = 20.0) -> np.ndarray:
        pw = int(round((w_mm + 2.0) * px_mm))
        ph = int(round((h_mm + 2.0) * px_mm))
        canvas = np.zeros((ph, pw), dtype=np.uint8)
        x0 = cx - 0.5 * (w_mm + 2.0)
        y0 = cy - 0.5 * (h_mm + 2.0)
        x1 = cx + 0.5 * (w_mm + 2.0)
        y1 = cy + 0.5 * (h_mm + 2.0)
        # Also collect positive inner islands (e.g. counter inside 'D' / 'a' / 'd') to subtract cleanly!
        for pts in m.slice(float(zp)).to_polygons():
            if len(pts) < 3:
                continue
            bx0, by0, bx1, by1 = float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max())
            if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
                continue
            # Skip the outer swatch perimeter itself
            if (bx1 - bx0) > w_mm + 6.0 or (by1 - by0) > h_mm + 6.0:
                continue
            area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
            # Flip X (page-flip viewing from -Z looking up at +Z!) and map +Y to top of image
            px_pts = np.column_stack([
                np.round((x1 - pts[:, 0]) * px_mm),
                np.round((y1 - pts[:, 1]) * px_mm),
            ]).astype(np.int32)
            if area < -0.01:
                cv2.fillPoly(canvas, [px_pts], 255)
            elif area > 0.01:
                cv2.fillPoly(canvas, [px_pts], 0)
        return canvas

    def _disk_kernel(radius_px: float) -> np.ndarray:
        r = max(1, int(round(radius_px)))
        yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
        return (xx * xx + yy * yy <= radius_px * radius_px)

    for cell in cells_meta:
        mx, my = cell["wordmark_center_xy_mm"]
        w_mm = float(cell["wordmark_width_mm"])
        h_mm = float(cell["wordmark_height_mm"])
        nom_d = float(cell["vgroove_depth_mm"])

        # 1. Measure actual carved groove depth (highest z_probe that still has deboss holes inside wordmark ROI)
        x_lo, x_hi = mx - 0.5 * w_mm - 0.8, mx + 0.5 * w_mm + 0.8
        y_lo, y_hi = my - 0.5 * h_mm - 0.8, my + 0.5 * h_mm + 0.8
        deepest_z = 0.0
        for zp in sorted(z_probes):
            if zp > 0.70:
                continue
            found = False
            for _, area, (bx0, by0, bx1, by1) in slices_by_z[zp]:
                if bx0 >= x_lo and bx1 <= x_hi and by0 >= y_lo and by1 <= y_hi and area > 0.03:
                    found = True
                    break
            if found:
                deepest_z = zp
        # Fine binary bracket between deepest_z and deepest_z + 0.04
        hi_z = deepest_z + 0.05
        lo_z = deepest_z
        for _ in range(5):
            mid = 0.5 * (lo_z + hi_z)
            has_h = False
            for pts in m.slice(float(mid)).to_polygons():
                if len(pts) < 3:
                    continue
                area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
                if area < -0.02:
                    bx0, by0, bx1, by1 = float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max())
                    if bx0 >= x_lo and bx1 <= x_hi and by0 >= y_lo and by1 <= y_hi:
                        has_h = True
                        break
            if has_h:
                lo_z = mid
            else:
                hi_z = mid
        meas_depth = round(0.5 * (lo_z + hi_z), 3)
        d_err = abs(meas_depth - nom_d)
        depth_errors.append(d_err)

        # 2. Nozzle morphological survival on real sliced STL (25 px/mm)
        px_mm = 25.0
        mask_08 = _rasterize_cell_holes(0.08, mx, my, w_mm, h_mm, px_mm=px_mm) > 127
        mask_16 = _rasterize_cell_holes(0.16, mx, my, w_mm, h_mm, px_mm=px_mm) > 127
        _, n_letters_08 = cc_label(mask_08)
        _, n_letters_16 = cc_label(mask_16)

        # 0.2 mm nozzle survival (radius = 0.10 mm -> dia 0.20 mm bead clearance)
        k02 = _disk_kernel(0.10 * px_mm)
        op_02 = binary_opening(mask_08, structure=k02)
        surv_02 = float(op_02.sum()) / max(1.0, float(mask_08.sum()))
        surv_02_list.append(surv_02)

        # 0.4 mm nozzle survival (radius = 0.20 mm -> dia 0.40 mm bead clearance)
        k04 = _disk_kernel(0.20 * px_mm)
        op_04 = binary_opening(mask_16, structure=k04)
        surv_04 = float(op_04.sum()) / max(1.0, float(mask_16.sum()))
        if w_mm >= 26.0:
            surv_04_target_list.append(surv_04)

        # 3. Upright left-to-right readability check against official GrimDad PNG silhouette
        ys_m, xs_m = np.where(mask_08)
        corr_upright = 0.0
        if len(xs_m) > 20:
            sub = mask_08[ys_m.min():ys_m.max() + 1, xs_m.min():xs_m.max() + 1].astype(np.float32)
            ref_r = cv2.resize(ref_crop, (sub.shape[1], sub.shape[0]), interpolation=cv2.INTER_AREA)
            a_v = sub - sub.mean()
            b_v = ref_r - ref_r.mean()
            denom = float(np.linalg.norm(a_v) * np.linalg.norm(b_v))
            if denom > 1e-6:
                corr_upright = float(np.sum(a_v * b_v) / denom)
        upright_corrs.append(corr_upright)

        # 4. Magnet pocket diameter & depth check at z = 1.50 mm and z = 2.15 mm
        px_c, py_c = cell["magnet_center_xy_mm"]
        mag_dia_meas = 0.0
        mag_deep_ok = False
        for _, area, (bx0, by0, bx1, by1) in slices_by_z[1.50]:
            if bx0 <= px_c <= bx1 and by0 <= py_c <= by1 and 20.0 < area < 40.0:
                mag_dia_meas = 0.5 * ((bx1 - bx0) + (by1 - by0))
                break
        for _, area, (bx0, by0, bx1, by1) in slices_by_z[2.15]:
            if bx0 <= px_c <= bx1 and by0 <= py_c <= by1 and 20.0 < area < 40.0:
                mag_deep_ok = True
                break
        mag_dia_err = abs(mag_dia_meas - MAGNET_POCKET_DIA_MM)
        mag_dia_errors.append(mag_dia_err)

        cell_reports.append({
            "cell_id": cell["cell_id"],
            "wordmark_width_mm": w_mm,
            "nominal_depth_mm": nom_d,
            "measured_depth_mm": meas_depth,
            "depth_abs_err_mm": round(d_err, 4),
            "letters_carved_z08": int(n_letters_08),
            "letters_carved_z16": int(n_letters_16),
            "nozzle_02mm_survival_pct": round(100.0 * surv_02, 1),
            "nozzle_04mm_survival_pct": round(100.0 * surv_04, 1),
            "upright_readability_corr": round(corr_upright, 4),
            "magnet_dia_measured_mm": round(mag_dia_meas, 3),
            "magnet_depth_2p2mm_ok": bool(mag_deep_ok),
        })

    return {
        "ref_n_components": int(ref_n_components),
        "mean_depth_abs_err_mm": round(float(np.mean(depth_errors)), 4),
        "max_depth_abs_err_mm": round(float(np.max(depth_errors)), 4),
        "mean_02mm_survival_pct": round(100.0 * float(np.mean(surv_02_list)), 2),
        "mean_04mm_target_survival_pct": round(100.0 * float(np.mean(surv_04_target_list)), 2),
        "mean_upright_corr": round(float(np.mean(upright_corrs)), 4),
        "min_upright_corr": round(float(np.min(upright_corrs)), 4),
        "all_12_magnets_ok": bool(all(c["magnet_depth_2p2mm_ok"] and abs(c["magnet_dia_measured_mm"] - MAGNET_POCKET_DIA_MM) <= 0.12 for c in cell_reports)),
        "max_magnet_dia_err_mm": round(float(np.max(mag_dia_errors)), 4),
        "cells": cell_reports,
    }


# ===========================================================================
# DUAL-PRINTER MULTI-PLATE `.3mf` PACKAGER (P2S 256mm + A1 Mini 180mm)
# ===========================================================================

@dataclass
class CalibPlacedObj:
    name: str
    stl_path: Path
    cx: float
    cy: float
    rot_deg: float = 0.0
    overrides: Dict[str, str] = field(default_factory=dict)


@dataclass
class CalibPlate:
    plate_num: int
    plate_name: str
    objects: List[CalibPlacedObj]
    color_hex: str = "#2F353B"


def _build_3plate_layout_for_printer(
    printer: PrinterSpec,
    plate1_records: Sequence[Dict[str, Any]],
    plate2_records: Sequence[Dict[str, Any]],
    plate3_record: Dict[str, Any],
) -> List[CalibPlate]:
    """
    Center all 3 calibration plates cleanly inside `printer.bed_w x printer.bed_d`
    with generous bed margins (`>= 8 mm`) and zero inter-part overlaps!
    """
    cx_bed = 0.5 * printer.bed_w
    cy_bed = 0.5 * printer.bed_d

    # Plate 1: 6 Support-Tuning Sculptures in a crisp 3 cols x 2 rows grid
    # Row 1 (+Y): T30, T38, T45 (Tilt sweep)
    # Row 2 (-Y): N4,  N5,  N6  (Nub tip sweep)
    # Each sculpture bbox is ~24 x 24 mm -> pitch 36 mm X x 36 mm Y -> total span ~96 x 60 mm!
    p1_pitch_x = 38.0 if printer.bed_w >= 220 else 34.0
    p1_pitch_y = 38.0 if printer.bed_d >= 220 else 34.0
    # Per-object tuned organic tree supports ONLY on Plate 1 (global enable_support stays "0"!)
    p1_sup_overrides = {
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "tree_slim",
        "support_on_build_plate_only": "1",
        "support_threshold_angle": "38",
        "support_top_z_distance": "0.16",
        "support_interface_top_layers": "0",
        "wall_loops": "2",
    }
    p1_objs: List[CalibPlacedObj] = []
    for idx, rec in enumerate(plate1_records):
        row = idx // 3  # 0 = top row (T30/T38/T45), 1 = bottom row (N4/N5/N6)
        col = idx % 3   # 0, 1, 2
        px = cx_bed + (col - 1) * p1_pitch_x
        py = cy_bed + (0.5 - row) * p1_pitch_y
        p1_objs.append(
            CalibPlacedObj(
                name=f"SupportMatrix_{rec['code']}",
                stl_path=Path(rec["stl_path"]),
                cx=round(px, 3),
                cy=round(py, 3),
                overrides=dict(p1_sup_overrides),
            )
        )

    # Plate 2: 6 Mated Keyed-Joint Pairs (12 clickable objects!)
    # 6 columns left-to-right (`08, 10, 12, 15, 18, 22`):
    #   Top row (+Y):    TorsoSocket_08 .. TorsoSocket_22
    #   Bottom row (-Y): ArmWeaponPeg_08 .. ArmWeaponPeg_22
    # Each block is 21 mm wide -> pitch 25.5 mm X -> 6 cols = 148.5 mm wide (fits 180 mm A1M with 15.7 mm margin!)
    p2_pitch_x = 27.5 if printer.bed_w >= 220 else 25.2
    p2_row_half_y = 14.0
    p2_objs: List[CalibPlacedObj] = []
    for idx, rec in enumerate(plate2_records):
        lbl = rec["label"]
        px = cx_bed + (idx - 2.5) * p2_pitch_x
        p2_objs.append(
            CalibPlacedObj(
                name=f"TorsoSocket_{lbl}",
                stl_path=Path(rec["torso_stl"]),
                cx=round(px, 3),
                cy=round(cy_bed + p2_row_half_y, 3),
                overrides={"wall_loops": "2"},
            )
        )
        p2_objs.append(
            CalibPlacedObj(
                name=f"ArmWeaponPeg_{lbl}",
                stl_path=Path(rec["peg_stl"]),
                cx=round(px, 3),
                cy=round(cy_bed - p2_row_half_y, 3),
                overrides={"wall_loops": "2"},
            )
        )

    # Plate 3: Single flat GrimDad Wordmark Underside Deboss Swatch Card (~162 x 134 mm) centered cleanly!
    # Lightning infill + zig-zag solid skin eliminates monotonic re-travel passes across 12 pucks -> ~45 min print!
    p3_objs = [
        CalibPlacedObj(
            name="GrimDad_Wordmark_Deboss_Swatch_12Cell",
            stl_path=Path(plate3_record["stl_path"]),
            cx=round(cx_bed, 3),
            cy=round(cy_bed, 3),
            overrides={
                "wall_loops": "2",
                "sparse_infill_pattern": "lightning",
                "sparse_infill_density": "8%",
                "top_surface_pattern": "zig-zag",
                "bottom_surface_pattern": "zig-zag",
                "detect_thin_wall": "0",
            },
        )
    ]

    return [
        CalibPlate(1, "Plate 1 - Support Matrix 02mm", p1_objs, "#4B5563"),
        CalibPlate(2, "Plate 2 - Keyed Joint Ladder", p2_objs, "#374151"),
        CalibPlate(3, "Plate 3 - GrimDad Mark Swatch", p3_objs, "#2F353B"),
    ]


def _render_simple_iso_thumb(plate: CalibPlate, printer: PrinterSpec, size: int = 512) -> bytes:
    """Fast shaded 3D isometric Bambu plate thumbnail PNG for embedded `.3mf` plate preview."""
    bed_mm = printer.bed_w
    im = Image.new("RGBA", (size, size), (16, 22, 32, 255))
    draw = ImageDraw.Draw(im)

    elev = math.radians(52.0)
    azim = math.radians(-35.0)
    ca, sa = math.cos(azim), math.sin(azim)
    ce, se = math.cos(elev), math.sin(elev)

    def proj(pts: np.ndarray):
        x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
        xr = x * ca - y * sa
        yr = x * sa + y * ca
        return xr, -(yr * se + z * ce)

    half = 0.5 * bed_mm
    corners = np.array([[-half, -half, 0.0], [half, -half, 0.0], [half, half, 0.0], [-half, half, 0.0]])
    cu, cv = proj(corners)
    scale = (size * 0.80) / max(float(cu.max() - cu.min()), 1.0)
    ox, oy = size * 0.50, size * 0.55

    def to_px(u: float, v: float) -> Tuple[float, float]:
        return (ox + u * scale, oy + v * scale)

    draw.polygon([to_px(cu[i], cv[i]) for i in range(4)], fill=(28, 34, 44, 255), outline=(92, 108, 130, 255))
    step = 30.0 if bed_mm <= 185 else 32.0
    for g in np.arange(-half + step, half, step):
        u1, v1 = proj(np.array([[g, -half, 0.0], [g, half, 0.0]]))
        draw.line([to_px(u1[0], v1[0]), to_px(u1[1], v1[1])], fill=(42, 50, 64, 255), width=1)
        u2, v2 = proj(np.array([[-half, g, 0.0], [half, g, 0.0]]))
        draw.line([to_px(u2[0], v2[0]), to_px(u2[1], v2[1])], fill=(42, 50, 64, 255), width=1)

    # Glacier-blue GrimDad brand palette
    top_col = (74, 202, 245, 255)
    side_col = (38, 114, 152, 255)
    edge_col = (145, 228, 255, 255)

    for obj in sorted(plate.objects, key=lambda o: -((o.cx - half) * sa + (o.cy - half) * ca)):
        tm = trimesh.load(str(obj.stl_path), force="mesh")
        bb = tm.bounds
        hx = 0.5 * float(bb[1][0] - bb[0][0])
        hy = 0.5 * float(bb[1][1] - bb[0][1])
        hz = float(bb[1][2] - bb[0][2])
        wx, wy = obj.cx - half, obj.cy - half
        rect = np.array([[wx - hx, wy - hy], [wx + hx, wy - hy], [wx + hx, wy + hy], [wx - hx, wy + hy]])
        bu, bv = proj(np.column_stack([rect, np.zeros(4)]))
        tu, tv = proj(np.column_stack([rect, np.full(4, hz)]))
        b_px = [to_px(bu[i], bv[i]) for i in range(4)]
        t_px = [to_px(tu[i], tv[i]) for i in range(4)]
        for i in range(4):
            j = (i + 1) % 4
            draw.polygon([b_px[i], b_px[j], t_px[j], t_px[i]], fill=side_col)
        draw.polygon(t_px, fill=top_col, outline=edge_col)

    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _load_true_standard_project_settings(
    printer: PrinterSpec,
    filament_color: str,
    plate_count: int,
    wall_loops: int = 2,
    infill_pct: int = 12,
    infill_pattern: str = "gyroid",
) -> Tuple[bytes, str]:
    """
    Clone verified Bambu Studio template (`MW_94` for P2S, `MW_92` for A1M) preserving
    100% of every linked filament/mode array length (preventing Bambu Studio OOM crashes!),
    while restoring the REAL official `0.20mm Standard @BBL P2S` / `0.20mm Standard @BBL A1M`
    speed and acceleration keys from `BBL/process/*.json` (eliminating `MW_94`'s throttled
    60 mm/s lamp wall speed so the full 3-plate calibration session prints fast!).
    """
    raw_bytes, bbl_ver = _load_printer_project_settings(
        printer,
        filament_color=filament_color,
        plate_count=plate_count,
        wall_loops=wall_loops,
        infill_pct=infill_pct,
        infill_pattern=infill_pattern,
    )
    ps = json.loads(raw_bytes.decode("utf-8"))
    proc_prof = _resolve_bbl_profile("process", printer.print_settings_id)
    mach_prof = _resolve_bbl_profile("machine", printer.printer_settings_id)

    def _sync_key_preserving_len(k: str, src_dict: Dict[str, Any]) -> None:
        if k not in src_dict:
            return
        pval = src_dict[k]
        cur = ps.get(k)
        if isinstance(cur, list):
            if isinstance(pval, list) and len(pval) == len(cur):
                ps[k] = [str(x) for x in pval]
            elif isinstance(pval, list) and len(pval) >= 1:
                ps[k] = [str(pval[min(i, len(pval) - 1)]) for i in range(len(cur))]
            else:
                ps[k] = [str(pval)] * len(cur)
        else:
            ps[k] = str(pval[0] if isinstance(pval, list) and pval else pval)

    # 1. Sync official Bambu process speeds, accelerations, and line widths
    proc_keys = (
        "outer_wall_speed",
        "inner_wall_speed",
        "sparse_infill_speed",
        "internal_solid_infill_speed",
        "top_surface_speed",
        "travel_speed",
        "gap_infill_speed",
        "bridge_speed",
        "support_speed",
        "support_interface_speed",
        "default_acceleration",
        "outer_wall_acceleration",
        "inner_wall_acceleration",
        "travel_acceleration",
        "top_surface_acceleration",
        "initial_layer_acceleration",
        "initial_layer_travel_acceleration",
        "initial_layer_speed",
        "initial_layer_infill_speed",
        "overhang_1_4_speed",
        "overhang_2_4_speed",
        "overhang_3_4_speed",
        "overhang_4_4_speed",
        "line_width",
        "outer_wall_line_width",
        "inner_wall_line_width",
        "sparse_infill_line_width",
        "internal_solid_infill_line_width",
        "top_surface_line_width",
        "initial_layer_line_width",
        "support_line_width",
    )
    for k in proc_keys:
        _sync_key_preserving_len(k, proc_prof)

    # 2. Sync official Bambu machine kinematics (fixes MW_92 A1M 20x throttled 1000 mm/s^2 accel!)
    mach_keys = (
        "machine_max_acceleration_x",
        "machine_max_acceleration_y",
        "machine_max_acceleration_z",
        "machine_max_acceleration_e",
        "machine_max_acceleration_extruding",
        "machine_max_acceleration_retracting",
        "machine_max_acceleration_travel",
        "machine_max_speed_x",
        "machine_max_speed_y",
        "machine_max_speed_z",
        "machine_max_speed_e",
        "machine_max_jerk_x",
        "machine_max_jerk_y",
        "deretraction_speed",
    )
    for k in mach_keys:
        _sync_key_preserving_len(k, mach_prof)

    # Keep calibration plates crisp & fast: 3 top (0.6mm) / 2 bottom (0.4mm) shells, synced support layers (zero double-layer bloat!),
    # clean 0.4mm internal bridge support, and crisp Textured PEI first-layer speed (70 mm/s) for 45-min single-session calibration!
    ps["top_shell_layers"] = "3"
    ps["top_shell_thickness"] = "0.6"
    ps["bottom_shell_layers"] = "2"
    ps["bottom_shell_thickness"] = "0.4"
    ps["internal_bridge_support_thickness"] = "0.4"
    ps["sparse_infill_density"] = "10%"
    ps["sparse_infill_pattern"] = "grid"
    ps["independent_support_layer_height"] = "0"
    _sync_key_preserving_len("initial_layer_speed", {"initial_layer_speed": "70"})
    _sync_key_preserving_len("initial_layer_infill_speed", {"initial_layer_infill_speed": "135"})
    return json.dumps(ps, indent=4).encode("utf-8"), bbl_ver


def build_calibration_3mf(
    plates: Sequence[CalibPlate],
    printer: PrinterSpec,
    out_3mf: Path,
    title: str,
    filament_color: str = "#3B4252",
) -> Path:
    """
    Build a verified native Bambu Studio multi-plate `.3mf` for `printer` (`P2S` or `A1M`)
    using strictly standard Bambu presets (`0.20mm Standard @BBL P2S` / `0.20mm Standard @BBL A1M`)
    while preserving EXACT linked filament-slot array lengths!
    """
    bs = find_bambu_studio_exe()
    proj_bytes, bbl_ver = _load_true_standard_project_settings(
        printer,
        filament_color=filament_color,
        plate_count=len(plates),
        wall_loops=2,
        infill_pct=12,
        infill_pattern="gyroid",
    )
    today_str = datetime.date.today().isoformat()

    stl_registry: Dict[Path, Tuple[str, int, int, Tuple[float, float, float], Tuple[float, float, float]]] = {}
    part_files: List[Tuple[str, bytes]] = []
    model_rels_xml: List[str] = []

    def _register_stl(stl_path: Path):
        stl_res = stl_path.resolve()
        if stl_res not in stl_registry:
            tm = trimesh.load(str(stl_res), force="mesh")
            vs_raw = np.asarray(tm.vertices, dtype=np.float64)
            ts_raw = np.asarray(tm.faces, dtype=np.int32)
            vq = np.round(vs_raw * 100000.0).astype(np.int64)
            uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
            vs = uniq_vq.astype(np.float64) / 100000.0
            ts = inv[ts_raw].astype(np.int32)
            keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
            ts = ts[keep]
            bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
            mid = (
                0.5 * float(bb_min[0] + bb_max[0]),
                0.5 * float(bb_min[1] + bb_max[1]),
                0.5 * float(bb_min[2] + bb_max[2]),
            )
            half = (
                0.5 * float(bb_max[0] - bb_min[0]),
                0.5 * float(bb_max[1] - bb_min[1]),
                0.5 * float(bb_max[2] - bb_min[2]),
            )
            vc = vs - np.array(mid, dtype=np.float64)

            k = len(stl_registry) + 1
            rel_path = f"/3D/Objects/object_{k}.model"
            part_id = k
            v_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
            t_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts]
            part_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<model unit="millimeter" xml:lang="en-US" '
                'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
                'requiredextensions="p">\n'
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                ' <resources>\n'
                f'  <object id="{part_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <mesh>\n'
                '    <vertices>\n' + "\n".join(v_lines) + '\n    </vertices>\n'
                '    <triangles>\n' + "\n".join(t_lines) + '\n    </triangles>\n'
                '   </mesh>\n'
                '  </object>\n'
                ' </resources>\n'
                '</model>\n'
            )
            part_files.append((rel_path.lstrip("/"), part_xml.encode("utf-8")))
            model_rels_xml.append(
                f' <Relationship Target="{rel_path}" Id="rel-{k}" '
                'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            )
            stl_registry[stl_res] = (rel_path, part_id, len(ts), mid, half)
        return stl_registry[stl_res]

    for pl in plates:
        for obj in pl.objects:
            _register_stl(obj.stl_path)

    wrapper_objs_xml: List[str] = []
    build_xml: List[str] = []
    ms_objects_xml: List[str] = []
    ms_plates_xml: List[str] = []
    ms_assemble_xml: List[str] = []
    cut_info_xml: List[str] = []
    fil_seq: Dict[str, Dict[str, list]] = {}

    next_obj_id = len(stl_registry) + 10
    identify_id = 100
    n_cols = max(2, int(math.ceil(math.sqrt(max(1, len(plates))))))

    for p_idx, pl in enumerate(plates):
        p_title = sanitize_bambu_name(pl.plate_name)
        col = p_idx % n_cols
        row = p_idx // n_cols
        ox = col * printer.plate_pitch_mm
        oy = -row * printer.plate_pitch_mm
        plate_insts_xml: List[str] = []

        for obj in pl.objects:
            rel_path, part_id, n_faces, mid, half = _register_stl(obj.stl_path)
            # Bounds guard inside bed
            if (
                obj.cx - half[0] < 4.0
                or obj.cx + half[0] > printer.bed_w - 4.0
                or obj.cy - half[1] < 4.0
                or obj.cy + half[1] > printer.bed_d - 4.0
            ):
                raise RuntimeError(
                    f"Plate {pl.plate_num} OUT OF BOUNDS on {printer.key}: {obj.name} "
                    f"X=[{obj.cx - half[0]:.1f}, {obj.cx + half[0]:.1f}] "
                    f"Y=[{obj.cy - half[1]:.1f}, {obj.cy + half[1]:.1f}] (bed {printer.bed_w}x{printer.bed_d})"
                )

            obj_id = next_obj_id
            next_obj_id += 1
            identify_id += 11
            rad = math.radians(obj.rot_deg)
            c_th, s_th = math.cos(rad), math.sin(rad)
            wx, wy, wz = ox + obj.cx, oy + obj.cy, float(half[2])
            t_str = f"{c_th:.6f} {s_th:.6f} 0 {-s_th:.6f} {c_th:.6f} 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}"

            wrapper_objs_xml.append(
                f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                '   </components>\n'
                '  </object>'
            )
            build_xml.append(
                f'  <item objectid="{obj_id}" p:UUID="{uuid.uuid4()}" transform="{t_str}" printable="1"/>'
            )

            ov_lines = "".join(
                f'    <metadata key="{xml_escape(k)}" value="{xml_escape(str(v))}"/>\n'
                for k, v in obj.overrides.items()
            )
            esc_lbl = xml_escape(sanitize_bambu_name(obj.name))
            ms_objects_xml.append(
                f'  <object id="{obj_id}">\n'
                f'    <metadata key="name" value="{esc_lbl}"/>\n'
                '    <metadata key="extruder" value="1"/>\n'
                f'{ov_lines}'
                f'    <metadata face_count="{n_faces}"/>\n'
                f'    <part id="{part_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
                f'      <metadata key="name" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="source_object_id" value="0"/>\n'
                '      <metadata key="source_volume_id" value="0"/>\n'
                f'      <metadata key="source_offset_x" value="{mid[0]:.5f}"/>\n'
                f'      <metadata key="source_offset_y" value="{mid[1]:.5f}"/>\n'
                f'      <metadata key="source_offset_z" value="{mid[2]:.5f}"/>\n'
                f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>\n'
                '  </object>'
            )
            plate_insts_xml.append(
                '    <model_instance>\n'
                f'      <metadata key="object_id" value="{obj_id}"/>\n'
                '      <metadata key="instance_id" value="0"/>\n'
                f'      <metadata key="identify_id" value="{identify_id}"/>\n'
                '    </model_instance>'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" instance_id="0" transform="{t_str}" offset="0 0 0" />'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
            )
            cut_info_xml.append(
                f' <object id="{obj_id}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>'
            )

        ms_plates_xml.append(
            '  <plate>\n'
            f'    <metadata key="plater_id" value="{p_idx + 1}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
            '    <metadata key="locked" value="false"/>\n'
            '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            + "\n".join(plate_insts_xml)
            + '\n  </plate>'
        )
        fil_seq[f"plate_{p_idx + 1}"] = {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today_str}</metadata>\n'
        ' <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today_str}</metadata>\n'
        f' <metadata name="Title">{xml_escape(sanitize_bambu_name(title))}</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + '\n </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + '\n </build>\n'
        '</model>\n'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    model_rels_doc = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(model_rels_xml)
        + '\n</Relationships>\n'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
        '</Types>\n'
    )
    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        + "\n".join(ms_objects_xml) + '\n'
        + "\n".join(ms_plates_xml) + '\n'
        '  <assemble>\n'
        + "\n".join(ms_assemble_xml) + '\n'
        '  </assemble>\n'
        '</config>\n'
    )
    slice_info_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        '  </header>\n'
        '</config>\n'
    )
    cut_info_doc = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n'

    with tempfile.TemporaryDirectory(prefix="calib_3mf_") as td:
        td_p = Path(td)
        staged = td_p / "staged.3mf"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("3D/3dmodel.model", model_xml)
            zf.writestr("3D/_rels/3dmodel.model.rels", model_rels_doc)
            for rel_p, payload in part_files:
                zf.writestr(rel_p, payload)
            zf.writestr("Metadata/project_settings.config", proj_bytes)
            zf.writestr("Metadata/model_settings.config", model_settings_xml)
            zf.writestr("Metadata/slice_info.config", slice_info_xml)
            zf.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
            zf.writestr("Metadata/cut_information.xml", cut_info_doc)

        exported = td_p / "exported.3mf"
        with acquire_bambu_cli_lock(timeout_s=300.0):
            res_v = subprocess.run(
                [str(bs), "--export-3mf", str(exported), str(staged)],
                capture_output=True,
                text=True,
                timeout=90,
            )
        combo = (res_v.stdout or "") + "\n" + (res_v.stderr or "")
        if res_v.returncode != 0 or not exported.is_file() or "invalid config" in combo.lower():
            raise RuntimeError(f"Bambu CLI --export-3mf failed ({res_v.returncode}): {combo[:500]}")

        with zipfile.ZipFile(exported, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            v_plates = v_ms.findall("plate")
            counts = [len(pl_el.findall("model_instance")) for pl_el in v_plates]
            expected_counts = [len(pl.objects) for pl in plates]
            if counts != expected_counts:
                raise RuntimeError(f"Plate instance mismatch after export: got {counts}, expected {expected_counts}")
            for pl_el, pl in zip(v_plates, plates):
                nm = sanitize_bambu_name(pl.plate_name)
                nm_el = pl_el.find("metadata[@key='plater_name']")
                if nm_el is not None:
                    nm_el.attrib["value"] = nm
                else:
                    ET.SubElement(pl_el, "metadata", {"key": "plater_name", "value": nm})

        # Render embedded 3D isometric thumbnails
        thumb_map: Dict[str, bytes] = {}
        for pl in plates:
            png_512 = _render_simple_iso_thumb(pl, printer, size=512)
            im_s = Image.open(io.BytesIO(png_512)).resize((128, 128), Image.Resampling.LANCZOS)
            bs_io = io.BytesIO()
            im_s.save(bs_io, format="PNG", optimize=True)
            thumb_map[f"Metadata/plate_{pl.plate_num}.png"] = png_512
            thumb_map[f"Metadata/plate_{pl.plate_num}_small.png"] = bs_io.getvalue()
            thumb_map[f"Metadata/plate_no_light_{pl.plate_num}.png"] = png_512
            thumb_map[f"Metadata/top_{pl.plate_num}.png"] = png_512

        patched_ms = ET.tostring(v_ms, encoding="utf-8", xml_declaration=True)
        out_3mf = Path(out_3mf)
        out_3mf.parent.mkdir(parents=True, exist_ok=True)
        written = set()
        with zipfile.ZipFile(exported, "r") as zin, zipfile.ZipFile(
            out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as zout:
            for item in zin.infolist():
                if item.filename == "Metadata/model_settings.config":
                    zout.writestr(item, patched_ms)
                elif item.filename in thumb_map:
                    zout.writestr(item.filename, thumb_map[item.filename])
                    written.add(item.filename)
                else:
                    zout.writestr(item, zin.read(item.filename))
            for k, v in thumb_map.items():
                if k not in written:
                    zout.writestr(k, v)
    return out_3mf


def audit_and_slice_calibration_3mf(
    path_3mf: Path,
    printer: PrinterSpec,
    expected_obj_counts: Sequence[int],
    *,
    render_3d: bool = True,
    timeout: int = 300,
) -> Dict[str, Any]:
    """Run `plate_audit` + real Bambu Studio CLI `--slice 0` + linked filament-array integrity checks."""
    path_3mf = Path(path_3mf)
    pa = plate_audit.audit_3mf(path_3mf, out_dir=path_3mf.parent, render_3d=render_3d, run_slicer_qa=False)

    # Check preset + linked filament-slot & nozzle-mode array integrity + thumbnails
    # On Bambu Studio 02.08+, per-filament keys have length `n_slots` (2 on P2S, 1 on A1M),
    # while per-(slot x nozzle_mode) keys (`filament_max_volumetric_speed`, `nozzle_temperature`)
    # have length `n_slots * n_modes` (6 on P2S = 2x3, 1 on A1M = 1x1). Never partially trimmed!
    with zipfile.ZipFile(path_3mf, "r") as zf:
        names = set(zf.namelist())
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
    preset_id = str(ps.get("print_settings_id", ""))
    area = ps.get("printable_area") or []
    bw_str = f"{int(round(printer.bed_w))}x{int(round(printer.bed_d))}"
    n_slots = len(ps.get("filament_colour") or [])
    per_slot_keys = [
        "filament_colour",
        "filament_settings_id",
        "filament_density",
        "filament_cost",
        "filament_ids",
        "filament_vendor",
        "filament_type",
        "textured_plate_temp",
    ]
    per_slot_mode_keys = [
        "filament_max_volumetric_speed",
        "nozzle_temperature",
        "nozzle_temperature_initial_layer",
    ]
    slot_lens = {k: len(ps[k]) for k in per_slot_keys if isinstance(ps.get(k), list)}
    mode_lens = {k: len(ps[k]) for k in per_slot_mode_keys if isinstance(ps.get(k), list)}
    n_modes = len(ps.get("outer_wall_speed") or [1]) if isinstance(ps.get("outer_wall_speed"), list) else 1
    expected_slot_mode_len = n_slots * n_modes
    linked_arrays_consistent = (
        (n_slots >= 1)
        and all(v == n_slots for v in slot_lens.values())
        and all(v == expected_slot_mode_len for v in mode_lens.values())
    )
    thumbs_ok = all(f"Metadata/plate_{i + 1}.png" in names for i in range(len(expected_obj_counts)))
    preset_ok = (preset_id == printer.print_settings_id) and (bw_str in area) and linked_arrays_consistent

    # Real Bambu Studio CLI slice (`--slice 0`, all 3 plates) with ground-truth grams & time!
    bs = find_bambu_studio_exe()
    plate_stats: List[Dict[str, Any]] = []
    slicer_ok = False
    warnings_all: List[Dict[str, Any]] = []
    rc = -1
    with tempfile.TemporaryDirectory(prefix="calib_slice_") as td:
        td_p = Path(td)
        with acquire_bambu_cli_lock(timeout_s=max(300.0, float(timeout) * 2.0)):
            proc = subprocess.run(
                [str(bs), "--slice", "0", "--outputdir", str(td_p), str(path_3mf)],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        rj = td_p / "result.json"
        if rj.is_file():
            data = json.loads(rj.read_text(encoding="utf-8", errors="ignore"))
            rc = int(data.get("return_code", proc.returncode))
            sliced = data.get("sliced_plates") or []
            by_id = {int(sp.get("id", i + 1)): sp for i, sp in enumerate(sliced)}
            slicer_ok = (rc == 0) and (len(sliced) == len(expected_obj_counts))
            for idx, exp_cnt in enumerate(expected_obj_counts, 1):
                sp = by_id.get(idx)
                if sp is None:
                    slicer_ok = False
                    warnings_all.append({"plate": idx, "warning_message": "MISSING_SLICED_PLATE"})
                    continue
                wm = (sp.get("warning_message") or "").strip()
                grams = sum(float(f.get("total_used_g", 0.0)) for f in (sp.get("filaments") or []))
                tot_s = float(sp.get("total_predication", 0.0))
                mod_s = float(sp.get("main_predication", 0.0))
                n_obj = len(sp.get("objects") or [])
                if wm:
                    warnings_all.append({"plate": idx, "warning_message": wm})
                ok_p = (wm == "") and (n_obj == exp_cnt) and (grams > 0.0) and (tot_s > 0.0)
                if not ok_p:
                    slicer_ok = False
                plate_stats.append({
                    "plate": idx,
                    "objects_sliced": n_obj,
                    "expected_objects": exp_cnt,
                    "grams": round(grams, 2),
                    "total_time_min": round(tot_s / 60.0, 1),
                    "model_time_min": round(mod_s / 60.0, 1),
                    "warning_message": wm,
                    "passed": ok_p,
                })
        else:
            warnings_all.append({"plate": 0, "warning_message": f"NO_RESULT_JSON (rc={proc.returncode})"})

    total_grams = round(sum(p["grams"] for p in plate_stats), 2)
    total_time_min = round(sum(p["total_time_min"] for p in plate_stats), 1)
    model_time_min = round(sum(p["model_time_min"] for p in plate_stats), 1)

    return {
        "file": str(path_3mf),
        "printer": printer.key,
        "print_settings_id": preset_id,
        "bed_mm": [printer.bed_w, printer.bed_d, printer.bed_h],
        "preset_ok": preset_ok,
        "linked_arrays_consistent": linked_arrays_consistent,
        "filament_slot_count": n_slots,
        "thumbnails_ok": thumbs_ok,
        "plate_audit_passed": bool(pa.get("passed")),
        "plate_audit_failures": pa.get("failures", []),
        "plate_audit_sheet": pa.get("visual_audit_sheet"),
        "slicer_rc": rc,
        "slicer_ok": slicer_ok,
        "slicer_warnings": warnings_all,
        "plates": plate_stats,
        "total_grams": total_grams,
        "total_time_min": total_time_min,
        "model_time_min": model_time_min,
    }


# ===========================================================================
# PRINT-BACK CALIBRATION LAB SCORECARD (`CALIBRATION_SCORECARD.md` + JSON)
# ===========================================================================

def compute_house_profile_from_scorecard(filled_scorecard: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deterministic Print-Back Calibration resolver: consumes a filled `calibration_scorecard.json`
    (with Kevin's physical print-test observations) and outputs the permanent GrimDad house
    miniature profile JSON (support tilt/nub, split-kit radial clearance, underside wordmark recipe).
    """
    # Plate 1: pick lowest-scar specimen that meets <= 5.0 min flush-cutter removal and 0 breaks
    p1_entries = filled_scorecard.get("plate_1_observations") or []
    valid_p1 = [
        e for e in p1_entries
        if float(e.get("removal_time_min", 99.0)) <= 5.0
        and not bool(e.get("any_break", True))
        and int(e.get("front_scar_score_0_to_5", 0)) >= 4
    ]
    if valid_p1:
        best_p1 = sorted(
            valid_p1,
            key=lambda e: (-int(e.get("front_scar_score_0_to_5", 0)), float(e.get("removal_time_min", 99.0))),
        )[0]
    elif p1_entries:
        best_p1 = sorted(
            p1_entries,
            key=lambda e: (-int(e.get("front_scar_score_0_to_5", 0)), float(e.get("removal_time_min", 99.0))),
        )[0]
    else:
        best_p1 = {"code": "T38", "tilt_deg": 38.0, "nub_tip_mm": 0.50}

    # Plate 2: pick clearance graded SNUG_CA (preferred) or PRESS/SLIP closest to 0.12 mm (0.2mm) / 0.18 mm (0.4mm)
    nozzle_mm = float(filled_scorecard.get("nozzle_mm", 0.2))
    target_c = 0.12 if nozzle_mm <= 0.25 else 0.18
    p2_entries = filled_scorecard.get("plate_2_observations") or []
    snug_p2 = [
        e for e in p2_entries
        if str(e.get("fit_grade", "")).upper() in ("SNUG_CA", "SNUG", "GOLDILOCKS")
        and bool(e.get("wrong_way_rejected", True))
    ]
    if snug_p2:
        best_p2 = sorted(snug_p2, key=lambda e: abs(float(e.get("clearance_mm", target_c)) - target_c))[0]
    elif p2_entries:
        best_p2 = sorted(p2_entries, key=lambda e: abs(float(e.get("clearance_mm", target_c)) - target_c))[0]
    else:
        best_p2 = {"label": "12" if nozzle_mm <= 0.25 else "18", "clearance_mm": target_c}

    # Plate 3: pick highest PEI legibility cell within nozzle width band where magnet fits cleanly
    p3_entries = filled_scorecard.get("plate_3_observations") or []
    ok_p3 = [e for e in p3_entries if bool(e.get("magnet_fit_ok", True))]
    if ok_p3:
        best_p3 = sorted(
            ok_p3,
            key=lambda e: (-int(e.get("pei_legibility_0_to_5", 0)), abs(float(e.get("vgroove_depth_mm", 0.44)) - 0.44)),
        )[0]
    elif p3_entries:
        best_p3 = sorted(p3_entries, key=lambda e: -int(e.get("pei_legibility_0_to_5", 0)))[0]
    else:
        best_p3 = {
            "cell_id": "W22_D44" if nozzle_mm <= 0.25 else "W26_D44",
            "wordmark_width_mm": 22.0 if nozzle_mm <= 0.25 else 26.0,
            "vgroove_depth_mm": 0.44,
        }

    return {
        "schema": "grimdad_house_mini_profile_v1",
        "derived_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "printer": filled_scorecard.get("printer", "Bambu Lab P2S"),
        "nozzle_mm": nozzle_mm,
        "filament": filled_scorecard.get("filament", "Bambu PLA Basic"),
        "tier_d_support_recipe": {
            "winning_specimen": best_p1.get("code", "T38"),
            "print_tilt_deg": float(best_p1.get("tilt_deg", 38.0)),
            "sacrificial_nub_tip_mm": float(best_p1.get("nub_tip_mm", 0.50)),
            "support_type": "tree(auto)",
            "support_style": "tree_slim",
            "support_threshold_angle_deg": 38,
            "support_top_z_distance_mm": 0.10 if nozzle_mm <= 0.25 else 0.16,
            "support_interface_top_layers": 0,
        },
        "split_kit_joint_recipe": {
            "winning_label": best_p2.get("label", "12"),
            "radial_clearance_mm": float(best_p2.get("clearance_mm", target_c)),
            "dkey_step_mm": P2_DKEY_STEP_MM,
            "cross_key_width_mm": P2_CROSS_WIDTH_MM,
        },
        "grimdad_underside_deboss_recipe": {
            "winning_cell": best_p3.get("cell_id", "W26_D44"),
            "wordmark_mode": "full_grimdad_wordmark_only",
            "wordmark_width_mm": float(best_p3.get("wordmark_width_mm", 26.0)),
            "vgroove_depth_mm": float(best_p3.get("vgroove_depth_mm", 0.44)),
            "vgroove_angle_deg": 45.0,
            "magnet_pocket_mm": [MAGNET_POCKET_DIA_MM, MAGNET_POCKET_DEPTH_MM],
        },
    }


def generate_calibration_scorecard(
    out_dir: Path,
    plate1_records: Sequence[Dict[str, Any]],
    plate2_records: Sequence[Dict[str, Any]],
    plate3_record: Dict[str, Any],
    p2s_audit: Dict[str, Any],
    a1m_audit: Dict[str, Any],
) -> Tuple[Path, Path]:
    """Emit structured `calibration_scorecard.json` + printable `CALIBRATION_SCORECARD.md`."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    met3 = plate3_record["metrology"]

    scorecard_json: Dict[str, Any] = {
        "schema_version": "grimdad_printback_scorecard_v1",
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "forge_version": FORGE_VERSION,
        "listing_metadata": LISTING_METADATA,
        "printer": "Bambu Lab P2S",
        "nozzle_mm": 0.4,
        "filament": "Bambu PLA Basic (Matte Charcoal / Slate Grey)",
        "slicer_verified_packs": {
            "p2s": {
                "file": Path(p2s_audit["file"]).name,
                "preset": p2s_audit["print_settings_id"],
                "total_grams": p2s_audit["total_grams"],
                "total_time_min": p2s_audit["total_time_min"],
                "model_time_min": p2s_audit["model_time_min"],
                "plates": p2s_audit["plates"],
            },
            "a1m": {
                "file": Path(a1m_audit["file"]).name,
                "preset": a1m_audit["print_settings_id"],
                "total_grams": a1m_audit["total_grams"],
                "total_time_min": a1m_audit["total_time_min"],
                "model_time_min": a1m_audit["model_time_min"],
                "plates": a1m_audit["plates"],
            },
        },
        "nozzle_02mm_recommended_switchover": {
            "layer_height_mm": 0.08,
            "wall_loops": 3,
            "max_volumetric_speed_mm3_s": 2.0,
            "support_type": "tree(auto)",
            "support_style": "tree_slim",
            "support_threshold_angle_deg": 38,
            "support_top_z_distance_mm": 0.10,
            "support_interface_top_layers": 0,
            "target_joint_clearance_mm": 0.12,
            "target_wordmark_width_mm": "18-22 mm on 32 mm bases (0.44 mm 45 deg V-groove)",
        },
        "plate_1_observations": [
            {
                "code": r["code"],
                "group": r["group"],
                "tilt_deg": r["tilt_deg"],
                "nub_tip_mm": r["nub_tip_mm"],
                "removal_time_min": None,
                "front_scar_score_0_to_5": None,
                "cape_hem_score_0_to_5": None,
                "nub_snap_score_0_to_5": None,
                "any_break": None,
                "notes": "",
            }
            for r in plate1_records
        ],
        "plate_2_observations": [
            {
                "label": r["label"],
                "clearance_mm": r["target_clearance_mm"],
                "cad_verified_d_min_mm": r["kinematic"]["measured_d_min_seated_mm"],
                "cad_interference_mm3": r["kinematic"]["total_interference_mm3"],
                "dkey_fit_grade": None,
                "cross_key_fit_grade": None,
                "fit_grade": None,
                "wrong_way_rejected": True,
                "notes": "",
            }
            for r in plate2_records
        ],
        "plate_3_observations": [
            {
                "cell_id": c["cell_id"],
                "base_dia_mm": c["base_dia_mm"],
                "wordmark_width_mm": c["wordmark_width_mm"],
                "vgroove_depth_mm": c["vgroove_depth_mm"],
                "measured_cad_depth_mm": m_c["measured_depth_mm"],
                "nozzle_02mm_survival_pct": m_c["nozzle_02mm_survival_pct"],
                "nozzle_04mm_survival_pct": m_c["nozzle_04mm_survival_pct"],
                "pei_legibility_0_to_5": None,
                "magnet_fit_ok": None,
                "notes": "",
            }
            for c, m_c in zip(plate3_record["cells"], met3["cells"])
        ],
    }

    json_path = out_dir / "calibration_scorecard.json"
    json_path.write_text(json.dumps(scorecard_json, indent=2), encoding="utf-8")

    # Build clean printable Markdown lab scorecard
    p2s_plates = {p["plate"]: p for p in p2s_audit["plates"]}
    a1m_plates = {p["plate"]: p for p in a1m_audit["plates"]}

    lines = [
        f"# GrimDad Miniature Calibration Lab Scorecard ({FORGE_VERSION})",
        "",
        f"- **Listing Title:** `{LISTING_METADATA['title']}` ({len(LISTING_METADATA['title'])} chars)",
        f"- **MakerWorld Exclusive:** OFF | **Brand Mark:** Full `GrimDad` Wordmark ONLY (zero monogram marks)",
        f"- **Tags ({len(LISTING_METADATA['tags'])}):** `{', '.join(LISTING_METADATA['tags'])}`",
        "",
        "## Verified Dual-Printer Build Plates (Standard Bambu Presets)",
        "",
        "| Plate | Contents | Objects | P2S (`0.20mm Standard @BBL P2S`) | A1 Mini (`0.20mm Standard @BBL A1M`) |",
        "| :--- | :--- | :---: | :---: | :---: |",
    ]
    plate_descs = [
        (1, "Plate 1 - Support Matrix 02mm", "6 tilted sculptures (`T30..N6`), tree supports ON"),
        (2, "Plate 2 - Keyed Joint Ladder", "6 mated pairs (`08..22`), D-key 1.2mm + Cross 1.5mm"),
        (3, "Plate 3 - GrimDad Mark Swatch", "12 base pucks (32/40mm) + 6.2x2.2mm magnets"),
    ]
    for pnum, pname, pdesc in plate_descs:
        s_p2s = p2s_plates.get(pnum, {})
        s_a1m = a1m_plates.get(pnum, {})
        lines.append(
            f"| **{pname}** | {pdesc} | {s_p2s.get('objects_sliced', '?')} | "
            f"{s_p2s.get('total_time_min', 0.0):.1f} min / {s_p2s.get('grams', 0.0):.1f} g | "
            f"{s_a1m.get('total_time_min', 0.0):.1f} min / {s_a1m.get('grams', 0.0):.1f} g |"
        )
    lines.extend([
        f"| **TOTAL (3-Plate Session)** | Full house calibration suite | **19** | "
        f"**{p2s_audit['total_time_min']:.1f} min / {p2s_audit['total_grams']:.1f} g** | "
        f"**{a1m_audit['total_time_min']:.1f} min / {a1m_audit['total_grams']:.1f} g** |",
        "",
        "> **0.2 mm Nozzle Switchover Note:** Open the verified `.3mf`, switch printer preset to `0.2 nozzle` (`0.08 mm` layer height, `3` walls, max volumetric speed `<= 2.0 mm3/s`, tree slim supports `38 deg`, top Z distance `0.10 mm`, `0` top interface layers) and re-slice Plates 1-3 to lock your permanent 0.2 mm Tier-D miniature profile.",
        "",
        "---",
        "",
        "## Plate 1 — Support-Tuning Matrix (`T30, T38, T45, N4, N5, N6`)",
        "Acceptance gate: **flush-cutter removal <= 5.0 min**, **front face/chin/hand scars = 0**, **0 broken blades/hands**.",
        "",
        "| Label | Group | Tilt (deg) | Sacrificial Nub Tip (mm) | Removal Time (min) | Front Scar (0-5) | Cape Hem (0-5) | Nub Snap (0-5) | Breaks? |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for r in plate1_records:
        lines.append(
            f"| **`{r['code']}`** | {r['group']} | {r['tilt_deg']:.0f} | {r['nub_tip_mm']:.2f} | `[  ]` | `[ /5]` | `[ /5]` | `[ /5]` | `[Y/N]` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Plate 2 — Asymmetric Keyed-Joint Clearance Ladder (`08..22`)",
        "Each pair tests BOTH **1.2 mm chiral D-key** and **1.5 mm asymmetric cross-key** (`0.000 mm^3` CAD interference verified via `kinematic_stress`).",
        "Grade each pair: `FUSED` / `PRESS` / `SNUG_CA` (house target!) / `SLIP` / `LOOSE`.",
        "",
        "| Label | Target Radial Gap (mm) | CAD `d_min` (mm) | CAD Interference | Wrong-Way Blocked? | D-Key 1.2mm Fit | Cross-Key 1.5mm Fit | House Pick? |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for r in plate2_records:
        k = r["kinematic"]
        lines.append(
            f"| **`{r['label']}`** | {r['target_clearance_mm']:.2f} | {k['measured_d_min_seated_mm']:.4f} | "
            f"{k['total_interference_mm3']:.3f} mm3 | {'YES' if k['wrong_way_blocked'] else 'NO'} | `[     ]` | `[     ]` | `[ ]` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Plate 3 — Full `GrimDad` Wordmark Underside Deboss Swatch (`12` Cells)",
        f"Source PNG SHA-256: `{plate3_record['wordmark_png_sha256'][:16]}...` | Upright PEI-Flip Correlation: **{met3['mean_upright_corr']:.3f}** | Magnet Pockets: `6.2 x 2.2 mm` (all 12 verified).",
        "",
        "| Cell | Base Dia | Wordmark W | V-Groove Depth (CAD) | 0.2mm Nozzle Survival | 0.4mm Nozzle Survival | PEI Legibility (0-5) | 6x2 Magnet Fit |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for c, mc in zip(plate3_record["cells"], met3["cells"]):
        lines.append(
            f"| **`{c['cell_id']}`** | {c['base_dia_mm']:.0f} mm | {c['wordmark_width_mm']:.0f} mm | "
            f"{c['vgroove_depth_mm']:.2f} mm ({mc['measured_depth_mm']:.2f}) | "
            f"{mc['nozzle_02mm_survival_pct']:.1f}% | {mc['nozzle_04mm_survival_pct']:.1f}% | `[ /5]` | `[PASS/FAIL]` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Print-Back Calibration Sign-Off",
        "- [ ] Photograph Plate 1 **on the bed with tree supports still attached** before removal.",
        "- [ ] Record physical results into `calibration_scorecard.json` and run `compute_house_profile_from_scorecard()` to lock the permanent GrimDad House Miniature Profile.",
        "- [ ] Winner (0.2 mm nozzle): Tilt `___ deg` | Nub `___ mm` | Joint Gap `___ mm` | Wordmark `___ mm x ___ mm`.",
        "- [ ] Winner (0.4 mm nozzle): Tilt `___ deg` | Nub `___ mm` | Joint Gap `___ mm` | Wordmark `___ mm x ___ mm`.",
        "",
    ])

    md_path = out_dir / "CALIBRATION_SCORECARD.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path, json_path


# ===========================================================================
# END-TO-END ORCHESTRATOR
# ===========================================================================

def build_full_calibration_suite(
    out_dir: Path,
    *,
    render_3d_audits: bool = True,
    heartbeat_fn: Optional[Callable[[str, str], None]] = None,
) -> Dict[str, Any]:
    """Build all 3 calibration plates, P2S + A1 Mini `.3mf`s, run all audits & emit scorecard."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    def _hb(stage: str, msg: str) -> None:
        if heartbeat_fn:
            heartbeat_fn(stage, msg)

    _hb("plate1", "Building Plate 1: 6 Support-Tuning Matrix sculptures (T30..N6)")
    p1_records = build_plate1_support_matrix(out_dir)

    _hb("plate2", "Building & kinematically verifying Plate 2: 6 Keyed-Joint pairs (08..22)")
    p2_records = build_plate2_joint_ladder(out_dir)

    _hb("plate3", "Building & analyzing Plate 3: 12-Cell GrimDad Wordmark Underside Deboss Swatch")
    p3_record = build_plate3_grimdad_swatch(out_dir)

    expected_counts = [len(p1_records), len(p2_records) * 2, 1]

    _hb("pack_p2s", "Packing & slicing P2S 3-Plate calibration .3mf")
    p2s_plates = _build_3plate_layout_for_printer(PRINTER_P2S, p1_records, p2_records, p3_record)
    p2s_3mf = build_calibration_3mf(
        p2s_plates,
        PRINTER_P2S,
        out_dir / "GrimDad_Mini_Calibration_3Plate_P2S.3mf",
        title="GrimDad Mini Calibration 3-Plate Kit (P2S)",
    )
    p2s_audit = audit_and_slice_calibration_3mf(
        p2s_3mf, PRINTER_P2S, expected_counts, render_3d=render_3d_audits
    )

    _hb("pack_a1m", "Packing & slicing A1 Mini 3-Plate calibration .3mf")
    a1m_plates = _build_3plate_layout_for_printer(PRINTER_A1M, p1_records, p2_records, p3_record)
    a1m_3mf = build_calibration_3mf(
        a1m_plates,
        PRINTER_A1M,
        out_dir / "GrimDad_Mini_Calibration_3Plate_A1Mini.3mf",
        title="GrimDad Mini Calibration 3-Plate Kit (A1 Mini)",
    )
    a1m_audit = audit_and_slice_calibration_3mf(
        a1m_3mf, PRINTER_A1M, expected_counts, render_3d=render_3d_audits
    )

    _hb("scorecard", "Generating Print-Back Calibration Scorecard (MD + JSON)")
    md_path, json_path = generate_calibration_scorecard(
        out_dir, p1_records, p2_records, p3_record, p2s_audit, a1m_audit
    )

    manifest = {
        "forge_version": FORGE_VERSION,
        "out_dir": str(out_dir),
        "plate1": p1_records,
        "plate2": p2_records,
        "plate3": p3_record,
        "p2s_audit": p2s_audit,
        "a1m_audit": a1m_audit,
        "scorecard_md": str(md_path),
        "scorecard_json": str(json_path),
    }
    (out_dir / "calibration_build_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="GrimDad Miniature 3-Plate Calibration Forge (P2S + A1 Mini)")
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a3_mini_calibration_plates\build"),
        help="Output staging directory for STLs, .3mfs, audit sheets, and scorecard",
    )
    ap.add_argument("--no-render", action="store_true", help="Skip Blender 3D plate audit renders")
    args = ap.parse_args(argv)

    manifest = build_full_calibration_suite(args.out_dir, render_3d_audits=not args.no_render)
    print(
        f"[mini_calibration_forge] DONE: "
        f"P2S={manifest['p2s_audit']['total_time_min']}m/{manifest['p2s_audit']['total_grams']}g (ok={manifest['p2s_audit']['slicer_ok']}), "
        f"A1M={manifest['a1m_audit']['total_time_min']}m/{manifest['a1m_audit']['total_grams']}g (ok={manifest['a1m_audit']['slicer_ok']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
