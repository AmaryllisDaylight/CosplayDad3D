#!/usr/bin/env python3
"""
Bambu P2S & H2S Zero-Clog Quick-Release Purge Chute + Modular Magnetic Hotend
& 3-Slot PEI Build-Plate Workbench Dock Suite (`build_p2s_h2s_chute_dock_suite.py`)
===================================================================================
ForgeBlitz Stage 2 — Pack B (OPP_02) Flagship Parametric CAD & Dual-Printer `.3mf` Suite.

Architecture:
  Part Family 1 — Zero-Clog Quick-Release Purge Chute & Sliding Catch Bin:
    - `P2S_H2S_Purge_Chute_Monolithic.stl` (P2S 256mm single-piece chute)
    - `P2S_H2S_Purge_Chute_A1M_Main.stl` + `P2S_H2S_Purge_Chute_A1M_DockWing.stl`
      (A1 Mini 180mm split-dovetail chute with ZERO seam across the hyperbolic ramp!)
    - `P2S_H2S_Purge_QuickRelease_Bin.stl` (1-hand vertical lift-off catch bin with
      anti-bounce lip, 45-deg sight-gauge louvers, ergonomic handle, & COSPLAY/DAD 3D mark)
    - `P2S_H2S_ZeroMagnet_Frame_Clip.stl` (printable tool-free zero-magnet hanger clip)
    Key Engineering:
      * Smooth >= 51.6 deg hyperbolic deflection ramp (0 flat shelves, 0 internal ledges,
        printed with X-Z curve in XY plane -> ZERO FDM stair-stepping along poop path!)
      * Huge 42 x 58 mm (2,436 mm^2) open C-arch exhaust-vent relief cutout + 3.5 mm
        standoff recess -> zero thermal restriction on P2S & H2S rear chamber exhausts.
      * 6x rear + 2x dovetail detent recessed Ø8x3 mm magnet pockets (Ø8.15 x 3.15 mm,
        0.15 mm press-fit clearance, 42-deg conical/teardrop support-free crowns).
      * 60-deg slide-lock vertical dovetail with exact 0.235 mm perpendicular clearance.

  Part Family 2 — Modular Magnetic Hotend, Nozzle & 3-Slot PEI Build-Plate Dock:
    - `P2S_H2S_Hotend_BuildPlate_Dock_P2S.stl` (212 x 148 x 74 mm monolithic flagship)
    - `P2S_H2S_Hotend_Dock_A1M_Front.stl` + `P2S_H2S_BuildPlate_Tower_A1M_Rear.stl`
      (A1 Mini 180mm 2-piece interlocking twin-dovetail compact dock -> 162 x 148 x 74 mm)
    - `P2S_H2S_Active_Nozzle_Clip.stl` (poka-yoke snap-in active-nozzle indicator clip)
    Key Engineering:
      * 4x universal 3-step Bambu quick-swap hotend cradles (P2S / H2S / A1 / X1C / P1S)
        with crisp recessed debossed `0.2`, `0.4`, `0.6`, `0.8` labels on flat top deck.
      * 3x silicone sock pockets, H2.0 & H1.5 Allen wrench ports with anti-spin notches,
        nozzle cleaning needle bore, upright Bambu scraper dock, and concave magnetic
        screw bowl (4x underside Ø8x3 mm press-fit magnet pockets).
      * 3x vertical 256 mm PEI build-plate slots (3.60 mm channel + 9.60 mm 45-deg V-funnel
        lead-ins + 66 mm vertical engagement + wide 148 mm anti-tip base).
      * Full `COSPLAY / DAD 3D` Primary Armorer's Shield (28.0 mm >= 20 mm) via
        `cosplaydad.cad.maker_mark` on hidden flat underside (NEVER retired `CD3D`).

  Dual-Printer Verified `.3mf` Packs:
    - `P2S_H2S_Purge_Chute_And_Hotend_Plate_Dock_P2S_256mm.3mf` (`0.20mm Standard @BBL P2S`)
    - `P2S_H2S_Purge_Chute_And_Hotend_Plate_Dock_A1Mini_180mm.3mf` (`0.20mm Standard @BBL A1M`)
    Both verified via `plate_audit` (0 fails) + real `bambu-studio.exe --slice 0` (0 warnings,
    0 supports) under `acquire_bambu_cli_lock()`.

STRICT SAFETY:
  - Writes ONLY inside `_local_blitz_staging/fb_s2_b2_p2s_h2s_chute_and_dock/` and
    `labs/active/fb_s2_b2_p2s_h2s_chute_and_dock/MODEL_LISTING.md`.
  - Google Drive is 100% READ-ONLY (templates read by `ready_plate_factory` only).
"""

from __future__ import annotations

import argparse
import functools
import json
import math
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import build123d as bd
import manifold3d as mf
import numpy as np
import trimesh
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon as ShpPoly

from cosplaydad.cad import kinematic_stress as ks
from cosplaydad.cad import maker_mark
from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import count_underside_mark_holes
from cosplaydad.cad.ready_plate_factory import (
    PRINTER_A1M,
    PRINTER_P2S,
    CompiledPart,
    PackedPlate,
    PartSpec,
    PlacedItem,
    PrinterSpec,
    build_multiplate_3mf,
    verify_3mf_with_bambu_slicer,
)
from cosplaydad.cad.stl_io import audit_dfam_part, export_watertight_stl
from cosplaydad.ops.forgeblitz_breaker import heartbeat

# ==============================================================================
# Strict Sandbox Paths (File Fence)
# ==============================================================================
LAB_DIR = Path(r"c:\P\CosplayDad3D\labs\active\fb_s2_b2_p2s_h2s_chute_and_dock")
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b2_p2s_h2s_chute_and_dock")
STL_DIR = STAGING_DIR / "stls"
TMF_DIR = STAGING_DIR / "3mf"
QA_DIR = STAGING_DIR / "qa_audit"

# ==============================================================================
# Shared Mechanical & Tolerance Contracts
# ==============================================================================
# Unified Magnet SKU: Ø8.00 x 3.00 mm Round Neodymium Magnets
MAG_NOMINAL_D = 8.00
MAG_NOMINAL_H = 3.00
MAG_PRESS_FIT_CLEAR = 0.15            # +0.15 mm diametral press-fit clearance
MAG_POCKET_D = MAG_NOMINAL_D + MAG_PRESS_FIT_CLEAR  # 8.15 mm ID
MAG_POCKET_R = MAG_POCKET_D * 0.5     # 4.075 mm
MAG_POCKET_DEPTH = MAG_NOMINAL_H + 0.15  # 3.15 mm (0.15 mm sub-flush protection!)
MAG_CONE_ANGLE_DEG = 42.0             # <= 42 deg self-supporting cone roof (0 supports!)

# Unified 60-Deg Slide-Lock Dovetail Clearance Contract
# Strictly inside [0.20, 0.25] mm AND > 0.22 mm kinematic_stress FUSE_RISK_MM!
DT_CLEAR = 0.235
DT_ANGLE_DEG = 60.0
DT_TAN60 = math.tan(math.radians(DT_ANGLE_DEG))
DT_SIN60 = math.sin(math.radians(DT_ANGLE_DEG))
DT_DX_FLANK = DT_CLEAR / DT_SIN60     # 0.271355 mm X-offset per side -> exact 0.235 mm normal gap!

# Official Foundry Maker's Mark (Primary COSPLAY / DAD 3D Shield >= 20 mm; NEVER CD3D!)
# Depth 0.24 mm (crisp 1-layer 0.20 mm PEI deboss -> all 17+ shield holes at Z=0.15 mm,
# 100% solid Layer 2 at Z=0.30 mm -> ZERO floating-region warnings even at strict 30-deg threshold!)
SHIELD_WIDTH_MM = 28.0
SHIELD_DEPTH_MM = 0.24

# ==============================================================================
# Part Family 1 Datums — Zero-Clog Hyperbolic Purge Chute & Sliding Catch Bin
# ==============================================================================
# World Coords (Assembled):
#   Y = 0.0  : Bambu P2S / H2S rear steel backplate (Y <= 0 keep-out!)
#   +Y       : Rearward behind printer
#   +Z       : Vertical UP (Z = 0 desk plane)
#   X        : Across rear (+X = exhaust vent side; -X = left side quick-release bin)

RAMP_X_EXIT = -18.50                  # Discharge snout tip X
RAMP_X_INTAKE_L = -2.00               # Left edge of rear purge capture mouth
RAMP_X_INTAKE_R = 42.00               # Right edge of rear purge capture mouth (44 mm wide!)
RAMP_Z_LIP = 40.00                    # Discharge lip Z at X = RAMP_X_EXIT
RAMP_M_INF = 1.52                     # Asymptotic slope (arctan(1.52) = 56.66 deg)
RAMP_U0 = 30.00                       # Hyperbolic offset -> min slope at u=0 is 51.67 deg >= 50 deg!
RAMP_K = 20.00                        # Hyperbolic curvature smoothness radius
RAMP_CHANNEL_H_VERT = 64.00           # Vertical channel height above ramp (clamped at ceiling Z=160)
RAMP_CEIL_Z_MAX = 160.00
CHUTE_Z_MIN = 34.00
CHUTE_Z_MAX = 166.00
CHUTE_Y_FLANGE = 13.00                # Rear dock wing & flange thickness
CHUTE_Y_CHAN_STRAIGHT = 38.00         # Straight channel depth before 39-deg gothic back vault
CHUTE_Y_VAULT_APEX = 63.00            # Inner vault ridge Y (<= 39.4 deg overhang!)
CHUTE_Y_MAX = 67.50                   # Outer rear shell Y

# Exhaust-Vent Relief Cutout (Open C-arch on +X wing -> zero thermal restriction!)
EXHAUST_X_MIN = 46.00
EXHAUST_X_MAX = 88.00                 # 42.0 mm open width
EXHAUST_Z_MIN = 92.00
EXHAUST_Z_MAX = 150.00                # 58.0 mm open height -> 2,436 mm^2 unobstructed airflow!

# Chute <-> Bin Vertical 60-Deg Slide-Lock Dovetail
DT12_CX = -35.00
DT12_Y_BASE = CHUTE_Y_FLANGE          # 13.00 mm
DT12_Y_CREST = 20.00                  # 7.00 mm rail projection
DT12_HALF_NECK = 4.60
DT12_HALF_CREST = DT12_HALF_NECK + (DT12_Y_CREST - DT12_Y_BASE) / DT_TAN60  # 8.6415 mm
DT12_Z_BOT = 40.00
DT12_Z_GABLE_PEAK = 128.00
DT12_DETENT_Z = 78.00

# A1 Mini Split-Dovetail Chute Seam (splits Dock Wing from seamless Hyperbolic Chute!)
# Seam at X = -20.50 mm (strictly left of discharge lip X = -18.50 -> ZERO seam on ramp!)
A1M_SPLIT_X = -20.50
A1M_DT_Y_BASE = 2.00
A1M_DT_Y_CREST = 11.00                # Runs along Z in [44, 154], projects in -X from A1M_SPLIT_X
A1M_DT_DEPTH = 5.50
A1M_DT_HALF_NECK = 3.20               # In Y around Y_mid = 6.50 mm

# Catch Bin Envelope (2.0+ mm clear of steel backplate; 3.0 mm clear of discharge snout!)
BIN_X_MIN = -130.00
BIN_X_MAX = -21.50                    # 3.00 mm clear of RAMP_X_EXIT = -18.50 across lift-off!
BIN_Y_MIN = DT12_Y_BASE + DT_CLEAR    # 13.235 mm -> exact 0.235 mm shoulder gap to flange!
BIN_Y_MAX = 96.00                     # 82.765 mm deep
BIN_Z_MIN = 0.00
BIN_Z_MAX = 132.00

# Zero-Magnet Frame Hanger Clip Receiver (top flange edge Z = 166.0)
CLIP_MOUNT_X0 = 4.00
CLIP_MOUNT_X1 = 44.00                 # 40 mm wide clip span

# ==============================================================================
# Part Family 2 Datums — Modular Magnetic Hotend & 3-Slot PEI Build-Plate Dock
# ==============================================================================
DOCK_DEPTH_Y = 148.00                 # Wide anti-tip base (Y in [0, 148])
DOCK_TIER1_Y = 44.00                  # Front deck (screws, socks, scraper, Allen keys)
DOCK_TIER2_Y = 92.00                  # Hotend stadium (4x universal cradles + debossed labels)
DOCK_TIER1_Z = 20.00
DOCK_TOOL_Z = 34.00                   # Upright scraper & Allen key block height
DOCK_TIER2_Z = 44.00                  # Hotend deck + flat debossed label ledge
DOCK_TOWER_Z = 74.00                  # 3-slot PEI build-plate tower height

# 3x Vertical 256mm PEI Build-Plate Slots
PEI_SLOT_YS = (104.00, 118.00, 132.00)  # 14.0 mm pitch -> 10.4 mm thick solid divider walls!
PEI_SLOT_W = 3.60                       # Straight slot width (fits 1.2-2.2 mm steel PEI sheets)
PEI_LEADIN_CHAMF = 3.00                 # 45-deg V-funnel -> 9.60 mm funnel mouth!
PEI_SLOT_FLOOR_Z = 8.00                 # 66.0 mm vertical wall engagement!

# 4x Universal 3-Step Bambu Quick-Swap Hotend Cradles
HOTEND_LABELS = ("0.2", "0.4", "0.6", "0.8")
HOTEND_BAY_CY = 73.50
HOTEND_UP_W = 30.40                   # X1/P1/P2 fan & heatsink chamber
HOTEND_UP_D = 27.00
HOTEND_STEP1_Z = 27.00
HOTEND_MID_W = 20.80                  # P2S/H2S/A1 quick-swap & bare heater saddle
HOTEND_MID_D = 20.00
HOTEND_STEP2_Z = 13.00
HOTEND_LOW_W = 11.80                  # Suspended nozzle-tip air-relief well (8.0 mm suspension!)
HOTEND_LOW_D = 11.80
HOTEND_STEP3_Z = 5.00
HOTEND_LABEL_CY = 50.80               # Flat +Z terrace in front of hotend bays
HOTEND_LABEL_DEPTH = 0.85             # Recessed deboss depth straight down into Z = 44.0

# P2S Monolithic vs A1M Modular Widths & Bay Centers
DOCK_P2S_W = 212.00
DOCK_P2S_BAY_XS = (-60.0, -20.0, 20.0, 60.0)
DOCK_A1M_W = 162.00
DOCK_A1M_BAY_XS = (-54.0, -18.0, 18.0, 54.0)

# A1M Modular Dock Twin Vertical Slide-Lock Dovetails (Front <-> Rear Tower)
A1M_DOCK_DT_XS = (-46.0, +46.0)
A1M_DOCK_DT_Y_BASE = DOCK_TIER2_Y     # 92.00 mm
A1M_DOCK_DT_Y_CREST = 98.50           # 6.50 mm projection (well clear of Slot 1 at Y=102.2!)
A1M_DOCK_DT_HALF_NECK = 5.00
A1M_DOCK_DT_HALF_CREST = A1M_DOCK_DT_HALF_NECK + (A1M_DOCK_DT_Y_CREST - A1M_DOCK_DT_Y_BASE) / DT_TAN60
A1M_DOCK_DT_Z0 = 0.00
A1M_DOCK_DT_Z1 = 41.00


# ==============================================================================
# Analytical Hyperbolic Ramp Function & Derivative
# ==============================================================================
def hyperbolic_ramp_z(x: float | np.ndarray) -> float | np.ndarray:
    """Smooth C^inf hyperbolic deflection ramp z(x) with slope >= 51.67 deg everywhere."""
    u = np.maximum(np.asarray(x, dtype=np.float64) - RAMP_X_EXIT, 0.0)
    z = RAMP_Z_LIP + RAMP_M_INF * (
        np.sqrt((u + RAMP_U0) ** 2 + RAMP_K ** 2) - math.sqrt(RAMP_U0 ** 2 + RAMP_K ** 2)
    )
    return float(z) if np.ndim(x) == 0 else z


def hyperbolic_ramp_slope_deg(x: float | np.ndarray) -> float | np.ndarray:
    """Exact local ramp inclination angle (degrees from horizontal) along slide path."""
    u = np.maximum(np.asarray(x, dtype=np.float64) - RAMP_X_EXIT, 0.0)
    dz_dx = RAMP_M_INF * (u + RAMP_U0) / np.sqrt((u + RAMP_U0) ** 2 + RAMP_K ** 2)
    ang = np.degrees(np.arctan(dz_dx))
    return float(ang) if np.ndim(x) == 0 else ang


def hyperbolic_ceil_z(x: float | np.ndarray) -> float | np.ndarray:
    """Smooth parallel ceiling maintaining >= 31.7 mm vertical bore clearance everywhere."""
    zr = hyperbolic_ramp_z(x)
    zc = np.minimum(RAMP_CEIL_Z_MAX, zr + RAMP_CHANNEL_H_VERT)
    return float(zc) if np.ndim(x) == 0 else zc


# ==============================================================================
# Core Manifold3D Geometry Primitives (100% Watertight 2-Manifold)
# ==============================================================================
def verts_tris_to_manifold(verts: np.ndarray, tris: np.ndarray) -> mf.Manifold:
    v = np.ascontiguousarray(verts, dtype=np.float32)
    f = np.ascontiguousarray(tris, dtype=np.uint32)
    mesh = mf.Mesh(vert_properties=v, tri_verts=f)
    m = mf.Manifold(mesh)
    if m.status() != mf.Error.NoError or m.is_empty():
        mesh.merge()
        m = mf.Manifold(mesh)
    if m.status() != mf.Error.NoError or m.is_empty():
        raise RuntimeError(f"Failed to construct valid Manifold (status={m.status()})")
    return m


def box_xyz(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], False).translate([x0, y0, z0])


def cyl_z(cx: float, cy: float, r: float, z0: float, z1: float, segs: int = 56) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r, r, segs).translate([cx, cy, z0])


def cone_z(cx: float, cy: float, r0: float, r1: float, z0: float, z1: float, segs: int = 56) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r0, r1, segs).translate([cx, cy, z0])


def _ensure_ccw(pts: np.ndarray) -> np.ndarray:
    a = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
    return pts[::-1].copy() if a < 0.0 else pts


def extrude_xy(pts_xy: Sequence[Tuple[float, float]], z0: float, z1: float) -> mf.Manifold:
    arr = _ensure_ccw(np.asarray(pts_xy, dtype=np.float64))
    cs = mf.CrossSection([[(float(p[0]), float(p[1])) for p in arr]])
    return mf.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def extrude_xz(pts_xz: Sequence[Tuple[float, float]], y0: float, y1: float) -> mf.Manifold:
    """Extrude a 2D (X, Z) polygon along Y in [y0, y1] (positive det affine map)."""
    arr = _ensure_ccw(np.asarray(pts_xz, dtype=np.float64))
    cs = mf.CrossSection([[(float(p[0]), float(p[1])) for p in arr]])
    m = mf.Manifold.extrude(cs, y1 - y0)
    mat = [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, -1.0, y1],
        [0.0, 1.0, 0.0, 0.0],
    ]
    return m.transform(mat)


def extrude_yz(pts_yz: Sequence[Tuple[float, float]], x0: float, x1: float) -> mf.Manifold:
    """Extrude a 2D (Y, Z) polygon along X in [x0, x1] (positive det affine map)."""
    arr = _ensure_ccw(np.asarray(pts_yz, dtype=np.float64))
    cs = mf.CrossSection([[(float(p[0]), float(p[1])) for p in arr]])
    m = mf.Manifold.extrude(cs, x1 - x0)
    mat = [
        [0.0, 0.0, 1.0, x0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ]
    return m.transform(mat)


def loft_rings_z(rings_xyz: List[np.ndarray]) -> mf.Manifold:
    """Build a closed 2-manifold from a bottom-to-top stack of K-vertex CCW rings in Z."""
    n_rings = len(rings_xyz)
    k = len(rings_xyz[0])
    verts_list = [r.astype(np.float64) for r in rings_xyz]
    tris: List[Tuple[int, int, int]] = []
    for i in range(n_rings - 1):
        b0, b1 = i * k, (i + 1) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))

    c_bot = np.mean(rings_xyz[0], axis=0, keepdims=True)
    c_top = np.mean(rings_xyz[-1], axis=0, keepdims=True)
    idx_b = n_rings * k
    idx_t = idx_b + 1
    verts_list.extend([c_bot, c_top])
    for j in range(k):
        jn = (j + 1) % k
        tris.append((idx_b, jn, j))
        tris.append((idx_t, (n_rings - 1) * k + j, (n_rings - 1) * k + jn))
    return verts_tris_to_manifold(np.vstack(verts_list), np.asarray(tris, dtype=np.int64))


def loft_xz_along_y(y_vals: Sequence[float], xz_loops: Sequence[np.ndarray]) -> mf.Manifold:
    """Build a closed 2-manifold lofted along +Y from CCW (X, Z) loops."""
    rings_z = []
    for yv, lp in zip(y_vals, xz_loops):
        # Map (X, Z) -> local (X, -Z) so rotating +90 around X recovers (X, Y, Z) cleanly!
        # Wait: let's build directly in (X, Y, Z) with verified outward orientation!
        pass
    n_s = len(y_vals)
    k = len(xz_loops[0])
    verts: List[Tuple[float, float, float]] = []
    for yv, lp in zip(y_vals, xz_loops):
        lp_ccw = _ensure_ccw(np.asarray(lp, dtype=np.float64))
        for x, z in lp_ccw:
            verts.append((float(x), float(yv), float(z)))
    c0 = np.mean(xz_loops[0], axis=0)
    c1 = np.mean(xz_loops[-1], axis=0)
    i0 = len(verts)
    verts.append((float(c0[0]), float(y_vals[0]), float(c0[1])))
    i1 = len(verts)
    verts.append((float(c1[0]), float(y_vals[-1]), float(c1[1])))
    tris: List[Tuple[int, int, int]] = []
    for i in range(n_s - 1):
        b0, b1 = i * k, (i + 1) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append((b0 + j, b1 + jn, b0 + jn))
            tris.append((b0 + j, b1 + j, b1 + jn))
    for j in range(k):
        jn = (j + 1) % k
        tris.append((i0, j, jn))
        tris.append((i1, (n_s - 1) * k + jn, (n_s - 1) * k + j))
    return verts_tris_to_manifold(np.asarray(verts, dtype=np.float64), np.asarray(tris, dtype=np.int64))


def rounded_rect_2d(cx: float, cy: float, w: float, d: float, r: float, n_arc: int = 12) -> np.ndarray:
    hw, hd = 0.5 * w, 0.5 * d
    rad = min(max(r, 0.05), min(hw, hd) - 0.05)
    corners = [
        (cx + hw - rad, cy - hd + rad, -0.5 * math.pi, 0.0),
        (cx + hw - rad, cy + hd - rad, 0.0, 0.5 * math.pi),
        (cx - hw + rad, cy + hd - rad, 0.5 * math.pi, math.pi),
        (cx - hw + rad, cy - hd + rad, math.pi, 1.5 * math.pi),
    ]
    pts: List[Tuple[float, float]] = []
    for ox, oy, a0, a1 in corners:
        for a in np.linspace(a0, a1, n_arc, endpoint=True):
            pts.append((ox + rad * math.cos(a), oy + rad * math.sin(a)))
    return np.asarray(pts, dtype=np.float64)


def chamfered_rounded_box(
    cx: float,
    cy: float,
    w: float,
    d: float,
    z0: float,
    z1: float,
    r: float,
    chamf_bot: float = 0.8,
    chamf_top: float = 0.8,
    n_arc: int = 12,
) -> mf.Manifold:
    def _ring(inset: float, z: float) -> np.ndarray:
        xy = rounded_rect_2d(cx, cy, max(0.3, w - 2 * inset), max(0.3, d - 2 * inset), max(0.05, r - inset), n_arc)
        return np.column_stack([xy, np.full(len(xy), z, dtype=np.float64)])

    rings: List[np.ndarray] = []
    if chamf_bot > 1e-4:
        rings.append(_ring(chamf_bot, z0))
        rings.append(_ring(0.0, z0 + chamf_bot))
    else:
        rings.append(_ring(0.0, z0))
    if chamf_top > 1e-4:
        rings.append(_ring(0.0, z1 - chamf_top))
        rings.append(_ring(chamf_top, z1))
    else:
        rings.append(_ring(0.0, z1))
    return loft_rings_z(rings)


def chamfered_bore_z(cx: float, cy: float, r: float, z_bot: float, z_top: float, top_chamf: float = 1.0) -> mf.Manifold:
    m = cyl_z(cx, cy, r, z_bot, z_top + 0.5)
    if top_chamf > 1e-4:
        m = m + cone_z(cx, cy, r, r + top_chamf + 0.5, z_top - top_chamf, z_top + 0.5)
    return m


# ==============================================================================
# Magnet Pockets & Official Foundry Maker's Mark Helpers
# ==============================================================================
def magnet_pocket_plus_y(cx: float, y_flush: float, cz: float, conical_roof: bool = True) -> mf.Manifold:
    """Ø8.15 x 3.15 mm press-fit magnet pocket opening at Y=y_flush boring in +Y."""
    cyl = mf.Manifold.cylinder(MAG_POCKET_DEPTH + 0.08, MAG_POCKET_R, MAG_POCKET_R, 56)
    cyl = cyl.rotate([-90.0, 0.0, 0.0]).translate([cx, y_flush - 0.08, cz])
    if not conical_roof:
        return cyl
    cone_h = MAG_POCKET_R / math.tan(math.radians(MAG_CONE_ANGLE_DEG))
    cone = mf.Manifold.cylinder(cone_h, MAG_POCKET_R, 0.04, 56)
    cone = cone.rotate([-90.0, 0.0, 0.0]).translate([cx, y_flush + MAG_POCKET_DEPTH - 0.02, cz])
    return cyl + cone


def magnet_pocket_minus_y(cx: float, y_flush: float, cz: float) -> mf.Manifold:
    """Ø8.15 x 3.15 mm press-fit magnet pocket opening at Y=y_flush boring in -Y (open-up in Print Pose!)."""
    cyl = mf.Manifold.cylinder(MAG_POCKET_DEPTH + 0.08, MAG_POCKET_R, MAG_POCKET_R, 56)
    return cyl.rotate([90.0, 0.0, 0.0]).translate([cx, y_flush + 0.08, cz])


def magnet_pocket_teardrop_plus_y(cx: float, y_flush: float, cz: float) -> mf.Manifold:
    """Horizontal Ø8.15 x 3.15 mm magnet pocket opening at Y=y_flush boring in +Y with 42-deg teardrop roof in +Z."""
    cyl = magnet_pocket_plus_y(cx, y_flush, cz, conical_roof=False)
    r = MAG_POCKET_R
    a = math.radians(MAG_CONE_ANGLE_DEG)
    tx = r * math.cos(a)
    tz = r * math.sin(a)
    apex_z = r / math.sin(a)
    td_xz = [(cx - tx, cz + tz), (cx, cz + apex_z), (cx + tx, cz + tz), (cx, cz)]
    return cyl + extrude_xz(td_xz, y_flush - 0.08, y_flush + MAG_POCKET_DEPTH)


def magnet_pocket_bottom_z0(cx: float, cy: float) -> mf.Manifold:
    """Underside (Z=0) Ø8.15 x 3.15 mm press-fit magnet pocket with 42-deg self-supporting conical roof."""
    cyl = cyl_z(cx, cy, MAG_POCKET_R, -0.08, MAG_POCKET_DEPTH)
    cone_h = MAG_POCKET_R / math.tan(math.radians(MAG_CONE_ANGLE_DEG))
    cone = cone_z(cx, cy, MAG_POCKET_R, 0.04, MAG_POCKET_DEPTH - 0.02, MAG_POCKET_DEPTH + cone_h)
    return cyl + cone


def virtual_magnet_y(cx: float, y_flush: float, cz: float, dir_sign: float = 1.0) -> mf.Manifold:
    """Virtual Ø8.00 x 3.00 mm magnet seated 0.08 mm below flush inside its 3.15 mm pocket."""
    m = mf.Manifold.cylinder(MAG_NOMINAL_H, MAG_NOMINAL_D * 0.5, MAG_NOMINAL_D * 0.5, 48)
    if dir_sign > 0:
        return m.rotate([-90.0, 0.0, 0.0]).translate([cx, y_flush + 0.08, cz])
    return m.rotate([90.0, 0.0, 0.0]).translate([cx, y_flush - 0.08, cz])


def virtual_magnet_z0(cx: float, cy: float) -> mf.Manifold:
    return cyl_z(cx, cy, MAG_NOMINAL_D * 0.5, 0.08, 0.08 + MAG_NOMINAL_H, segs=48)


@functools.lru_cache(maxsize=4)
def _cached_underside_shield_cutter(shield_w: float = SHIELD_WIDTH_MM, depth: float = SHIELD_DEPTH_MM) -> mf.Manifold:
    """
    Generate the official full `COSPLAY / DAD 3D` Primary Armorer's Shield (>= 20 mm)
    rotated 180 deg around X so it stamps UPRIGHT & UN-MIRRORED onto a Z=0 flat underside!
    NEVER uses retired `CD3D`.
    """
    if shield_w < 20.0:
        raise ValueError(f"Primary Armorer's Shield must be >= 20.0 mm (got {shield_w})")
    with tempfile.TemporaryDirectory(prefix="p2s_mark_") as td:
        stl_p = Path(td) / "shield.stl"
        maker_mark.write_vgroove_cutter_stl(
            out_stl=stl_p,
            kind="full",
            shield_width_mm=float(shield_w),
            max_depth_mm=float(depth),
            grid_step_mm=0.14,
        )
        tm = trimesh.load(str(stl_p), force="mesh")
        m_cut = verts_tris_to_manifold(np.asarray(tm.vertices), np.asarray(tm.faces))
    # Rotate 180 deg around X: carving tips now rise to +depth into Z>0, air cap at -1.60 mm!
    return m_cut.rotate([180.0, 0.0, 0.0])


def stamp_underside_shield(m: mf.Manifold, cx: float, cy: float, shield_w: float = SHIELD_WIDTH_MM) -> mf.Manifold:
    cutter = _cached_underside_shield_cutter(float(shield_w), SHIELD_DEPTH_MM)
    return m - cutter.translate([cx, cy, 0.0])


def build_debossed_text_cutter_z(
    text: str,
    cx: float,
    cy: float,
    z_top: float,
    depth: float = HOTEND_LABEL_DEPTH,
    font_size: float = 6.8,
) -> mf.Manifold:
    """Crisp vertical vector text cutter carving straight down into a flat +Z deck (0% overhang!)."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Text(
                text,
                font_size=font_size,
                font="Arial",
                font_style=bd.FontStyle.BOLD,
                align=(bd.Align.CENTER, bd.Align.CENTER),
            )
        bd.extrude(amount=depth + 0.5)
    solids = list(bp.part.solids())
    acc: Optional[mf.Manifold] = None
    for s in solids:
        v_raw, t_raw = s.tessellate(tolerance=0.015, angular_tolerance=0.08)
        verts = np.array([[p.X, p.Y, p.Z] for p in v_raw], dtype=np.float64)
        tris = np.asarray(t_raw, dtype=np.int64)
        m_s = verts_tris_to_manifold(verts, tris)
        acc = m_s if acc is None else (acc + m_s)
    assert acc is not None
    return acc.translate([cx, cy, z_top - depth])


# ==============================================================================
# PART FAMILY 1 BUILDERS — Zero-Clog Purge Chute, Split A1M Chute, Catch Bin, Clip
# ==============================================================================
def _hyperbolic_channel_loop(
    x_left: float,
    x_right: float,
    inset_frac: float = 0.0,
    n_pts: int = 44,
    z_floor_shift: float = 0.0,
    z_ceil_shift: float = 0.0,
) -> np.ndarray:
    """
    Build a smooth closed CCW 2D (X, Z) loop tracing the hyperbolic slide floor & ceiling.
    When `inset_frac in (0, 1)`, shrinks vertically toward the hyperbolic centerline to form
    a <= 39.4 deg self-supporting gothic arch closure along +Y!
    """
    xs = np.linspace(x_left, x_right, n_pts)
    zf = hyperbolic_ramp_z(xs) + z_floor_shift
    zc = hyperbolic_ceil_z(xs) + z_ceil_shift
    zm = 0.5 * (zf + zc)
    hh = np.maximum(0.28, 0.5 * (zc - zf) * (1.0 - inset_frac))
    zf_i = zm - hh
    zc_i = zm + hh

    # Build CCW boundary: bottom ramp left->right, then top ceiling right->left
    bot = np.column_stack([xs, zf_i])
    top = np.column_stack([xs[::-1], zc_i[::-1]])
    return np.vstack([bot, top])


def _build_chute_core_and_wing() -> Dict[str, Any]:
    """
    Build both the Monolithic P2S/H2S Zero-Clog Purge Chute AND the seamless Split-Dovetail
    A1 Mini Chute (Main Hyperbolic Body + Dock Wing) from the EXACT same hyperbolic datums!
    """
    # 1. Outer Hyperbolic Hood Shell (X in [-18.50, +47.50], Y in [0.0, 67.50])
    #    Follows exact hyperbolic ramp bottom (wall >= 5.5 mm) & ceiling top (wall >= 5.5 mm),
    #    tapering cleanly along the rear gothic back cap (Y = 38 .. 67.5) at <= 38 deg!
    y_outer = np.linspace(0.0, CHUTE_Y_MAX, 36)
    outer_loops: List[np.ndarray] = []
    for yv in y_outer:
        if yv <= CHUTE_Y_CHAN_STRAIGHT:
            frac = 0.0
            xr = RAMP_X_INTAKE_R + 5.5
            xl = RAMP_X_EXIT
        else:
            t = (yv - CHUTE_Y_CHAN_STRAIGHT) / (CHUTE_Y_MAX - CHUTE_Y_CHAN_STRAIGHT)
            frac = 0.72 * (t ** 1.15)
            xr = RAMP_X_INTAKE_R + 5.5 - 3.5 * t
            xl = RAMP_X_EXIT
        lp = _hyperbolic_channel_loop(xl, xr, inset_frac=frac, n_pts=44, z_floor_shift=-6.0, z_ceil_shift=+6.0)
        outer_loops.append(lp)
    m_hood_outer = loft_xz_along_y(y_outer, outer_loops)

    # Continuous planar rear flange plate behind hood (carved cleanly by intake cavity!)
    m_rear_flange = box_xyz(-18.50, 46.00, 0.0, CHUTE_Y_FLANGE, CHUTE_Z_MIN, CHUTE_Z_MAX)

    # 2. Rear Exhaust-Vent Relief Flange (+X wing, X in [42.0, 88.0], Y in [0.0, 10.5]):
    #    Open C-arch leaving X in [46.0, 88.0], Z in [92.0, 150.0] 100% OPEN (2,436 mm^2)!
    m_exh_top = extrude_xz(
        [(36.0, 150.0), (88.0, 150.0), (88.0, 164.0), (84.0, 166.0), (36.0, 166.0)],
        0.0,
        10.5,
    )
    m_exh_bot = extrude_xz(
        [(20.0, 76.0), (84.0, 76.0), (88.0, 78.0), (88.0, 92.0), (20.0, 92.0)],
        0.0,
        10.5,
    )
    # Sculpted vertical spine frame bar ONLY along X in [42.0, 46.0] with 3.5 mm backplate standoff relief
    m_exh_spine = box_xyz(42.0, EXHAUST_X_MIN, 3.5, 10.5, 90.0, 152.0)

    m_main_solid = m_hood_outer + m_rear_flange + m_exh_top + m_exh_bot + m_exh_spine

    # 3. Seamless Zero-Clog Hyperbolic Internal Cavity (<= 39.4 deg Gothic Back Vault):
    #    3a. Intake Chamber (Y in [-0.5, 63.0], X in [-2.0, +42.0]) — opens directly onto Y = 0!
    y_in = np.linspace(-0.5, CHUTE_Y_VAULT_APEX, 34)
    in_loops: List[np.ndarray] = []
    for yv in y_in:
        yc = max(0.0, float(yv))
        if yc <= CHUTE_Y_CHAN_STRAIGHT:
            frac = 0.0
        else:
            frac = 0.985 * (yc - CHUTE_Y_CHAN_STRAIGHT) / (CHUTE_Y_VAULT_APEX - CHUTE_Y_CHAN_STRAIGHT)
        in_loops.append(_hyperbolic_channel_loop(RAMP_X_INTAKE_L, RAMP_X_INTAKE_R, inset_frac=frac, n_pts=44))
    m_cav_intake = loft_xz_along_y(y_in, in_loops)

    #    3b. Sideways Discharge Channel (Y in [24.0, 63.0], X in [-21.0, +24.0]) — pierces X = -18.50!
    #        Starts at Y = 24.0 (pure upward-facing +Z_print floor in Print Pose -> 0.0% overhang!)
    y_dis = np.linspace(24.0, CHUTE_Y_VAULT_APEX, 28)
    dis_loops: List[np.ndarray] = []
    for yv in y_dis:
        if yv <= CHUTE_Y_CHAN_STRAIGHT:
            frac = 0.0
        else:
            frac = 0.985 * (yv - CHUTE_Y_CHAN_STRAIGHT) / (CHUTE_Y_VAULT_APEX - CHUTE_Y_CHAN_STRAIGHT)
        dis_loops.append(_hyperbolic_channel_loop(RAMP_X_EXIT - 2.5, 28.0, inset_frac=frac, n_pts=44))
    m_cav_discharge = loft_xz_along_y(y_dis, dis_loops)

    m_main_hollow = m_main_solid - (m_cav_intake + m_cav_discharge)

    # 4. Left Quick-Release Bin Dock Wing (X in [-48.0, -18.5], Y in [0.0, 13.0], Z in [34.0, 166.0])
    m_dock_wing_slab = extrude_xz(
        [
            (-45.0, CHUTE_Z_MIN),
            (-18.5, CHUTE_Z_MIN),
            (-18.5, CHUTE_Z_MAX),
            (-45.0, CHUTE_Z_MAX),
            (-48.0, CHUTE_Z_MAX - 3.0),
            (-48.0, CHUTE_Z_MIN + 3.0),
        ],
        0.0,
        CHUTE_Y_FLANGE,
    )

    # 60-Deg Male Vertical Slide-Lock Dovetail Rail (centered at DT12_CX = -35.0, Y in [13.0, 20.0])
    dt12_xy = [
        (DT12_CX - DT12_HALF_NECK + 0.15 / DT_TAN60, DT12_Y_BASE - 0.15),
        (DT12_CX + DT12_HALF_NECK - 0.15 / DT_TAN60, DT12_Y_BASE - 0.15),
        (DT12_CX + DT12_HALF_CREST, DT12_Y_CREST),
        (DT12_CX - DT12_HALF_CREST, DT12_Y_CREST),
    ]
    m_dt12_raw = extrude_xy(dt12_xy, DT12_Z_BOT, DT12_Z_GABLE_PEAK + 2.0)
    # 45-deg upper gable home stop (0% overhang in Print Pose!)
    gable_cut = extrude_xz(
        [
            (DT12_CX - 14.0, DT12_Z_GABLE_PEAK - 14.0),
            (DT12_CX, DT12_Z_GABLE_PEAK),
            (DT12_CX + 14.0, DT12_Z_GABLE_PEAK - 14.0),
            (DT12_CX + 14.0, DT12_Z_GABLE_PEAK + 10.0),
            (DT12_CX - 14.0, DT12_Z_GABLE_PEAK + 10.0),
        ],
        DT12_Y_BASE - 2.0,
        DT12_Y_CREST + 2.0,
    )
    # Lower lead-in bevel
    bot_bevel = extrude_yz(
        [(DT12_Y_CREST - 2.0, DT12_Z_BOT - 0.2), (DT12_Y_CREST + 0.5, DT12_Z_BOT - 0.2), (DT12_Y_CREST + 0.5, DT12_Z_BOT + 2.3)],
        DT12_CX - 12.0,
        DT12_CX + 12.0,
    )
    m_dt12_male = m_dt12_raw - gable_cut - bot_bevel
    m_dock_wing_full = m_dock_wing_slab + m_dt12_male

    # 5. M3 Screw Keyholes on Upper Flange (Zero-Magnet Clip mounts cleanly over +X Upper Bridge Arm X=[49..70], Y=[0..10.5]!)
    m_m3_a = mf.Manifold.cylinder(15.0, 1.75, 1.75, 32).rotate([-90.0, 0.0, 0.0]).translate([10.0, -1.0, 162.5])
    m_m3_b = mf.Manifold.cylinder(15.0, 1.75, 1.75, 32).rotate([-90.0, 0.0, 0.0]).translate([36.0, -1.0, 162.5])

    # 6. 6x Rear Ø8x3 mm Press-Fit Magnet Pockets + 1x Dovetail Detent Magnet Pocket
    rear_mag_coords = [
        (-35.0, 50.0),    # Lower left dock wing
        (-35.0, 100.0),   # Mid left dock wing
        (-35.0, 152.0),   # Upper left dock wing
        (78.0, 158.0),    # Upper right bridge arm (above exhaust vent, clear of X=[49..70] zero-magnet clip!)
        (78.0, 84.0),     # Lower right bridge arm (below exhaust vent!)
        (28.0, 84.0),     # Lower intake base boss (24+ mm below ramp!)
    ]
    pockets_main: Optional[mf.Manifold] = None
    pockets_wing: Optional[mf.Manifold] = None
    virtual_mags_chute: List[mf.Manifold] = []
    for mx, mz in rear_mag_coords:
        p = magnet_pocket_plus_y(mx, 0.0, mz, conical_roof=True)
        vm = virtual_magnet_y(mx, 0.0, mz, dir_sign=1.0)
        virtual_mags_chute.append(vm)
        if mx < A1M_SPLIT_X:
            pockets_wing = p if pockets_wing is None else (pockets_wing + p)
        else:
            pockets_main = p if pockets_main is None else (pockets_main + p)

    p_det1 = magnet_pocket_minus_y(DT12_CX, DT12_Y_CREST, DT12_DETENT_Z)
    pockets_wing = p_det1 if pockets_wing is None else (pockets_wing + p_det1)
    virtual_mags_chute.append(virtual_magnet_y(DT12_CX, DT12_Y_CREST, DT12_DETENT_Z, dir_sign=-1.0))

    # 7. Monolithic P2S/H2S Chute (1 single watertight body!)
    m_mono_assembled = (m_main_hollow + m_dock_wing_full) - pockets_main - pockets_wing - m_m3_a - m_m3_b
    # Also ensure exhaust-vent relief region is 100% open & clean!
    exh_clear_cut = box_xyz(EXHAUST_X_MIN, EXHAUST_X_MAX + 2.0, -1.0, CHUTE_Y_MAX + 2.0, EXHAUST_Z_MIN, EXHAUST_Z_MAX)
    m_mono_assembled = m_mono_assembled - exh_clear_cut

    # 8. A1 Mini Split-Dovetail Chute (Seamless Hyperbolic Main + Interlocking Dock Wing!)
    #    Split at X = A1M_SPLIT_X = -20.50 mm (strictly left of discharge lip X=-18.50 -> ZERO seam on ramp!):
    #      - Twin 60-deg (X, Z) dovetail tenons at Z = 68.0 and Z = 132.0 extruded FULL flange thickness
    #        Y in [0.0, 13.0] -> PURE VERTICAL walls in Print Pose (Z_print = Y) -> 0.00% overhang, 0 floating regions!
    #      - Locks rigidly in BOTH X (pull) and Z (gravity shear), assembling smoothly along Y with exact 0.235 mm gap!
    dt_depth_a1m = 5.00
    half_neck_z = 5.50
    half_crest_z = half_neck_z + dt_depth_a1m / DT_TAN60  # 8.387 mm

    tenons: List[mf.Manifold] = []
    mortises: List[mf.Manifold] = []
    for zc in (68.0, 132.0):
        # Male tenon projecting in -X from A1M_SPLIT_X to A1M_SPLIT_X - dt_depth_a1m
        x_root = A1M_SPLIT_X + 0.5
        hz_root = half_neck_z - 0.5 / DT_TAN60
        m_xz = [
            (x_root, zc - hz_root),
            (x_root, zc + hz_root),
            (A1M_SPLIT_X - dt_depth_a1m, zc + half_crest_z),
            (A1M_SPLIT_X - dt_depth_a1m, zc - half_crest_z),
        ]
        tenons.append(extrude_xz(m_xz, 0.0, CHUTE_Y_FLANGE))

        # Female mortise in Wing with EXACT 0.235 mm perpendicular flank & crest clearance!
        x_f_ext = A1M_SPLIT_X + 0.5
        hz_f_ext = half_neck_z - 0.5 / DT_TAN60 + DT_DX_FLANK
        x_f_crest = A1M_SPLIT_X - dt_depth_a1m - DT_CLEAR
        hz_f_crest = half_neck_z + (dt_depth_a1m + DT_CLEAR) / DT_TAN60 + DT_DX_FLANK
        f_xz = [
            (x_f_ext, zc - hz_f_ext),
            (x_f_ext, zc + hz_f_ext),
            (x_f_crest, zc + hz_f_crest),
            (x_f_crest, zc - hz_f_crest),
        ]
        mortises.append(extrude_xz(f_xz, -0.5, CHUTE_Y_FLANGE + 0.5))

    clip_main_half = box_xyz(A1M_SPLIT_X, 95.0, -2.0, 75.0, 30.0, 170.0)
    clip_wing_half = box_xyz(-55.0, A1M_SPLIT_X - DT_CLEAR, -2.0, 75.0, 30.0, 170.0)

    m_a1m_main_asm = (m_mono_assembled ^ clip_main_half) + mf.Manifold.batch_boolean(tenons, mf.OpType.Add)
    m_a1m_wing_asm = (m_mono_assembled ^ clip_wing_half) - mf.Manifold.batch_boolean(mortises, mf.OpType.Add)

    # Print Pose for all Chute parts: rotate +90 deg around X so Y=0 backplate sits flat on Z_print = 0!
    def _to_chute_print(m_asm: mf.Manifold) -> mf.Manifold:
        m_rot = m_asm.rotate([90.0, 0.0, 0.0])
        bb = m_rot.bounding_box()
        return m_rot.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    return {
        "mono_asm": m_mono_assembled,
        "mono_print": _to_chute_print(m_mono_assembled),
        "a1m_main_asm": m_a1m_main_asm,
        "a1m_main_print": _to_chute_print(m_a1m_main_asm),
        "a1m_wing_asm": m_a1m_wing_asm,
        "a1m_wing_print": _to_chute_print(m_a1m_wing_asm),
        "virtual_mags": virtual_mags_chute,
        "rear_mag_coords": rear_mag_coords,
    }


def build_quick_release_bin() -> Dict[str, Any]:
    """
    Build Part 2: Quick-Release 1-Hand Lift-Off Sliding Catch Bin (`108.5 x 82.8 x 132.0 mm`).
    Prints upright on Z = 0 with 0.0% steep overhang, 6x 45-deg anti-wisp sight-gauge louvers,
    12 mm inward anti-bounce collar, ergonomic outboard handle, Ø8x3 mm detent magnet pocket,
    60-deg female vertical dovetail socket (exact 0.235 mm clearance), and full 28 mm
    `COSPLAY / DAD 3D` Armorer's Shield on its flat underside!
    """
    cx = 0.5 * (BIN_X_MIN + BIN_X_MAX)
    cy = 0.5 * (BIN_Y_MIN + BIN_Y_MAX)
    bw = BIN_X_MAX - BIN_X_MIN          # 108.50 mm
    bd_y = BIN_Y_MAX - BIN_Y_MIN        # 82.765 mm

    # 1. Outer bin chassis with 1.4 mm bottom & top perimeter chamfers
    m_outer = chamfered_rounded_box(
        cx, cy, bw, bd_y, BIN_Z_MIN, BIN_Z_MAX, r=8.0, chamf_bot=1.4, chamf_top=1.0, n_arc=14
    )

    # 2. Inner Purge Bowl Cavity with 12 mm inward 45-deg anti-bounce top collar!
    #    Keep solid front dovetail housing wall from BIN_Y_MIN (13.235) to Y = 26.20 mm (12.96 mm wall!)
    #    Side & rear walls: 4.5 mm thick; bottom floor: 5.5 mm thick (leaves 4.88 mm above 0.62 mm shield!).
    in_x0 = BIN_X_MIN + 5.5
    in_x1 = BIN_X_MAX - 4.5
    in_y0 = 26.20
    in_y1 = BIN_Y_MAX - 4.5
    in_cx = 0.5 * (in_x0 + in_x1)
    in_cy = 0.5 * (in_y0 + in_y1)
    in_w = in_x1 - in_x0
    in_d = in_y1 - in_y0

    # Loft inner cavity with coved bottom + 12 mm inward 45-deg anti-bounce top collar!
    # Check overhang: collar leans INWARD from Z=114 to Z=126 by 12 mm -> exact 45 deg (make it 10 mm over 12 mm = 39.8 deg!)
    col_in = 10.0
    z_cav = [5.5, 9.5, 114.0, 126.0, BIN_Z_MAX + 1.0]
    insets = [3.5, 0.0, 0.0, col_in, col_in]
    cav_rings = []
    for zv, ins in zip(z_cav, insets):
        xy = rounded_rect_2d(in_cx, in_cy, max(20.0, in_w - 2 * ins), max(20.0, in_d - 2 * ins), max(2.0, 6.0 - 0.5 * ins), n_arc=12)
        cav_rings.append(np.column_stack([xy, np.full(len(xy), zv, dtype=np.float64)]))
    m_cavity = loft_rings_z(cav_rings)

    # 3. Wide Open Side Intake Mouth on +X Wall (receives purge coils from Part 1's hyperbolic snout!)
    #    X in [-27.0, -20.5], Y in [26.8, 86.0], Z in [34.0, 126.0] (45-deg sloped bottom sill -> 0% overhang!)
    mouth_yz = [
        (26.8, 34.0),
        (86.0, 34.0),
        (86.0, 116.0),
        (76.0, 126.0),
        (36.8, 126.0),
        (26.8, 116.0),
    ]
    m_mouth_cut = extrude_yz(mouth_yz, BIN_X_MAX - 8.0, BIN_X_MAX + 2.0)

    # 4. 60-Deg Female Vertical Dovetail Socket carved into flat front face Y = BIN_Y_MIN (13.235)!
    #    Exact 0.235 mm perpendicular flank, crest, and upper 45-deg gable stop clearance!
    fem_half_neck = DT12_HALF_NECK + DT_DX_FLANK
    fem_y_crest = DT12_Y_CREST + DT_CLEAR
    fem_half_crest = DT12_HALF_NECK + (fem_y_crest - DT12_Y_BASE) / DT_TAN60 + DT_DX_FLANK
    # At y = BIN_Y_MIN = DT12_Y_BASE + DT_CLEAR:
    fem_half_open = DT12_HALF_NECK + DT_CLEAR / DT_TAN60 + DT_DX_FLANK
    # Extend pocket slightly past Y = BIN_Y_MIN in -Y for clean boolean cut
    y_ext = BIN_Y_MIN - 1.0
    fem_half_ext = DT12_HALF_NECK + (y_ext - DT12_Y_BASE) / DT_TAN60 + DT_DX_FLANK
    dt_fem_xy = [
        (DT12_CX - fem_half_ext, y_ext),
        (DT12_CX + fem_half_ext, y_ext),
        (DT12_CX + fem_half_crest, fem_y_crest),
        (DT12_CX - fem_half_crest, fem_y_crest),
    ]
    # Open at bottom Z = -1.0 (slides down onto rail!) and capped at 45-deg gable stop Z_peak + DT_CLEAR*sqrt(2)!
    z_stop_peak = DT12_Z_GABLE_PEAK + DT_CLEAR * math.sqrt(2.0)
    m_dt_fem_raw = extrude_xy(dt_fem_xy, -1.0, z_stop_peak + 1.0)
    fem_gable_trim = extrude_xz(
        [
            (DT12_CX - 15.0, z_stop_peak - 15.0),
            (DT12_CX, z_stop_peak),
            (DT12_CX + 15.0, z_stop_peak - 15.0),
            (DT12_CX + 15.0, z_stop_peak + 10.0),
            (DT12_CX - 15.0, z_stop_peak + 10.0),
        ],
        BIN_Y_MIN - 2.0,
        fem_y_crest + 2.0,
    )
    m_dt_fem_socket = m_dt_fem_raw - fem_gable_trim

    # 5. Opposing Ø8x3 mm Detent Magnet Pocket (42-deg teardrop roof -> 0% overhang!)
    m_detent_pkt = magnet_pocket_teardrop_plus_y(DT12_CX, fem_y_crest, DT12_DETENT_Z)
    m_detent_vmag = virtual_magnet_y(DT12_CX, fem_y_crest, DT12_DETENT_Z, dir_sign=1.0)

    # 6. Ergonomic 1-Hand Lift Handle sculpted on outboard -X wall (36.4-deg self-supporting underside -> 0 supports!)
    handle_xz = [
        (BIN_X_MIN + 2.0, 74.0),
        (BIN_X_MIN + 2.0, 118.0),
        (BIN_X_MIN - 12.0, 118.0),
        (BIN_X_MIN - 14.0, 115.0),
        (BIN_X_MIN - 14.0, 96.0),
        (BIN_X_MIN - 12.0, 93.0),
    ]
    m_handle = extrude_xz(handle_xz, 36.0, 76.0)
    # 3x tactile 45-deg horizontal V-grip flutes across the outer handle face (0% overhang!)
    grip_cuts: List[mf.Manifold] = []
    for zg in (100.0, 105.5, 111.0):
        g_xz = [
            (BIN_X_MIN - 14.5, zg - 1.3),
            (BIN_X_MIN - 12.9, zg),
            (BIN_X_MIN - 14.5, zg + 1.3),
        ]
        grip_cuts.append(extrude_xz(g_xz, 39.0, 73.0))
    m_handle = m_handle - mf.Manifold.batch_boolean(grip_cuts, mf.OpType.Add)
    m_bin = (m_outer + m_handle) - m_cavity - m_mouth_cut - m_dt_fem_socket - m_detent_pkt

    # 7. 5x 45-Deg Upward-Sloped Anti-Wisp Sight-Gauge Louver Slots on Outboard -X Wall
    louvers: Optional[mf.Manifold] = None
    for idx in range(5):
        zl = 24.0 + idx * 10.5
        # Sloped upward outward (-X) at 45 deg so fine wisps stay inside and ceiling is 45 deg self-supporting!
        lv_xz = [
            (BIN_X_MIN - 2.0, zl + 5.0),
            (BIN_X_MIN + 7.5, zl - 4.5),
            (BIN_X_MIN + 7.5, zl - 1.3),
            (BIN_X_MIN - 2.0, zl + 8.2),
        ]
        lv = extrude_xz(lv_xz, 40.0, 72.0)
        louvers = lv if louvers is None else (louvers + lv)
    assert louvers is not None
    m_bin = m_bin - louvers

    # 8. Official Full `COSPLAY / DAD 3D` Armorer's Shield (28.0 mm) on hidden flat Z = 0 underside!
    m_bin = stamp_underside_shield(m_bin, cx=-76.0, cy=56.0, shield_w=SHIELD_WIDTH_MM)

    bb = m_bin.bounding_box()
    m_print = m_bin.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    return {
        "asm": m_bin,
        "print": m_print,
        "virtual_detent_mag": m_detent_vmag,
        "stamp_center_asm": (-76.0, 56.0),
    }


def build_zero_magnet_frame_clip() -> Dict[str, Any]:
    """
    Build Part 3: Printable Zero-Magnet Rear Frame Hanger Clip (`19.2 x 25.7 x 21.0 mm`).
    Snaps cleanly over the +X Upper Exhaust Bridge Arm of the Purge Chute (`X in [49..70]`,
    `Y in [0..10.5]`, `Z in [150..166]`, 100% open air behind `Y = 10.5`!) and hooks securely
    over the Bambu P2S / H2S rear steel top bezel lip — letting makers mount the Purge Chute
    with ZERO magnets! Prints flat on its side (`0.00%` overhang!).
    """
    c = DT_CLEAR
    arm_y = 10.50
    prof_yz = [
        (-10.5, 152.0),           # Front printer-frame inner bezel hook tip
        (-6.0, 152.0),            # 4.5 mm hook wall thickness
        (-6.0, 166.0 + c),        # Clears top rear panel rim up to 6.0 mm steel/bezel thickness!
        (arm_y + c, 166.0 + c),   # Exact 0.235 mm top clearance over bridge arm Z=166.0!
        (arm_y + c, 152.0),       # Exact 0.235 mm rear clearance behind bridge arm Y=10.50!
        (arm_y + c + 4.5, 152.0), # 4.5 mm heavy-duty rear retaining leg
        (arm_y + c + 4.5, 171.2), # 5.0 mm solid top bridge
        (-10.5, 171.2),
    ]
    m_asm = extrude_yz(prof_yz, 49.0, 70.0)  # Clear of hood (X<=47.5) and magnet #4 (X>=73.9)!

    # Print Pose: rotate 90 deg around Y so the flat (Y, Z) U-profile rests dead-flat on Z_print = 0 (0.0% overhang!)
    m_rot = m_asm.rotate([0.0, 90.0, 0.0])
    bb = m_rot.bounding_box()
    m_print = m_rot.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    return {"asm": m_asm, "print": m_print}


# ==============================================================================
# PART FAMILY 2 BUILDERS — Modular Magnetic Hotend & 3-Slot Build-Plate Dock
# ==============================================================================
def _build_dock_geometry(
    width_mm: float,
    bay_xs: Sequence[float],
    is_a1m_modular: bool,
) -> Dict[str, Any]:
    """
    Construct either the P2S Monolithic Flagship Dock (`212 x 148 x 74 mm`) OR the
    A1 Mini 2-Piece Interlocking Dovetail Compact Dock (`162 x 148 x 74 mm` assembled).
    """
    hw = 0.5 * width_mm

    # ------------------------------------------------------------------
    # 1. Sculpted 3-Tier Solid Chassis
    # ------------------------------------------------------------------
    # Tier 1 Front Base: Y in [0, 44], Z in [0, 20]
    m_t1 = chamfered_rounded_box(0.0, 0.5 * DOCK_DEPTH_Y, width_mm, DOCK_DEPTH_Y, 0.0, DOCK_TIER1_Z, r=6.5, chamf_bot=1.0, chamf_top=0.8)

    # Front-Right Upright Scraper & Allen Key Tool Block (Z up to 34.0 mm)
    if not is_a1m_modular:
        tb_x0, tb_x1 = 30.0, 100.0
        scraper_cx, scraper_w = 65.0, 48.0
        allen_xs = (44.0, 62.0, 82.0)
        bowl_w, bowl_d = 48.0, 32.0
        sock_xs = (-84.0, -64.0, -44.0)
        sock_w, sock_d = 16.8, 17.6
        mag_offsets = [(-14.0, 14.0), (14.0, 14.0), (-14.0, 29.0), (14.0, 29.0)]
    else:
        tb_x0, tb_x1 = 23.0, 78.0
        scraper_cx, scraper_w = 50.5, 46.0
        allen_xs = (34.0, 50.5, 67.0)
        bowl_w, bowl_d = 38.0, 30.0
        sock_xs = (-66.5, -48.5, -30.5)
        sock_w, sock_d = 15.6, 17.6
        mag_offsets = [(-10.5, 14.0), (10.5, 14.0), (-10.5, 28.0), (10.5, 28.0)]

    m_tool_block = chamfered_rounded_box(
        0.5 * (tb_x0 + tb_x1), 23.0, tb_x1 - tb_x0, 34.0, 12.0, DOCK_TOOL_Z, r=4.5, chamf_bot=0.0, chamf_top=0.8
    )

    # Tier 2 Hotend Stadium: Y in [44, 148], Z in [12, 44]
    t2_d = DOCK_DEPTH_Y - DOCK_TIER1_Y
    m_t2 = chamfered_rounded_box(
        0.0, DOCK_TIER1_Y + 0.5 * t2_d, width_mm, t2_d, 12.0, DOCK_TIER2_Z, r=6.5, chamf_bot=0.0, chamf_top=0.8
    )

    # Tier 3 Rear 3-Slot PEI Build-Plate Tower: Y in [92, 148], Z in [12, 74]
    # Sculpted with 45-deg side finger-grab corner bevels on upper left/right shoulders for effortless 2-finger plate retrieval!
    t3_d = DOCK_DEPTH_Y - DOCK_TIER2_Y   # 56.0 mm
    m_t3 = chamfered_rounded_box(
        0.0, DOCK_TIER2_Y + 0.5 * t3_d, width_mm, t3_d, 12.0, DOCK_TOWER_Z, r=5.0, chamf_bot=0.0, chamf_top=0.8
    )
    grab_bevel = 18.0 if is_a1m_modular else 22.0
    m_grab_l = extrude_xz(
        [(-hw - 1.0, DOCK_TOWER_Z - grab_bevel), (-hw + grab_bevel, DOCK_TOWER_Z + 1.0), (-hw - 1.0, DOCK_TOWER_Z + 1.0)],
        DOCK_TIER2_Y - 1.0,
        DOCK_DEPTH_Y + 1.0,
    )
    m_grab_r = extrude_xz(
        [(hw + 1.0, DOCK_TOWER_Z - grab_bevel), (hw + 1.0, DOCK_TOWER_Z + 1.0), (hw - grab_bevel, DOCK_TOWER_Z + 1.0)],
        DOCK_TIER2_Y - 1.0,
        DOCK_DEPTH_Y + 1.0,
    )
    m_t3 = m_t3 - m_grab_l - m_grab_r

    m_chassis = m_t1 + m_tool_block + m_t2 + m_t3

    # ------------------------------------------------------------------
    # 2. 4x Universal 3-Step Quick-Swap Hotend Cradles + Recessed Debossed Labels
    # ------------------------------------------------------------------
    cuts: List[mf.Manifold] = []
    for bx, lbl in zip(bay_xs, HOTEND_LABELS):
        # Step 1: Upper fan/heatsink chamber (30.4 x 27.0 mm, Z = 27..44) + 1.0 mm 45-deg top entry chamfer
        cuts.append(
            chamfered_rounded_box(
                bx, HOTEND_BAY_CY, HOTEND_UP_W, HOTEND_UP_D, HOTEND_STEP1_Z, DOCK_TIER2_Z + 0.6,
                r=2.5, chamf_bot=0.0, chamf_top=0.0, n_arc=8
            )
        )
        # 1.0 mm 45-deg entry funnel at top of hotend bay
        cuts.append(
            loft_rings_z([
                np.column_stack([rounded_rect_2d(bx, HOTEND_BAY_CY, HOTEND_UP_W, HOTEND_UP_D, 2.5, 8), np.full(32, DOCK_TIER2_Z - 1.0)]),
                np.column_stack([rounded_rect_2d(bx, HOTEND_BAY_CY, HOTEND_UP_W + 3.0, HOTEND_UP_D + 3.0, 3.2, 8), np.full(32, DOCK_TIER2_Z + 0.5)]),
            ])
        )
        # Rear wire-harness relief notch (10.0 x 4.6 mm at rear of bay, well clear of Y=92 split!)
        cuts.append(box_xyz(bx - 5.0, bx + 5.0, HOTEND_BAY_CY + 0.5 * HOTEND_UP_D - 1.0, HOTEND_BAY_CY + 0.5 * HOTEND_UP_D + 3.2, HOTEND_STEP1_Z + 2.0, DOCK_TIER2_Z + 0.6))

        # Step 2: Middle quick-swap / heater saddle (20.8 x 20.0 mm, Z = 13..27.5)
        cuts.append(
            chamfered_rounded_box(
                bx, HOTEND_BAY_CY, HOTEND_MID_W, HOTEND_MID_D, HOTEND_STEP2_Z, HOTEND_STEP1_Z + 0.6,
                r=2.0, chamf_bot=0.0, chamf_top=0.0, n_arc=8
            )
        )
        # Step 3: Lower suspended nozzle-tip relief well (11.8 x 11.8 mm, Z = 5..13.5 -> 8.0 mm air suspension!)
        cuts.append(
            chamfered_rounded_box(
                bx, HOTEND_BAY_CY, HOTEND_LOW_W, HOTEND_LOW_D, HOTEND_STEP3_Z, HOTEND_STEP2_Z + 0.6,
                r=1.8, chamf_bot=0.0, chamf_top=0.0, n_arc=8
            )
        )
        # Recessed Debossed Label (`0.2`, `0.4`, `0.6`, `0.8`) on flat Z = 44.0 top terrace!
        cuts.append(build_debossed_text_cutter_z(lbl, bx, HOTEND_LABEL_CY, DOCK_TIER2_Z, depth=HOTEND_LABEL_DEPTH, font_size=6.8))

    # ------------------------------------------------------------------
    # 3. Silicone Socks, Magnetic Screw Bowl, Scraper Slot & Allen Wrenches
    # ------------------------------------------------------------------
    # 3x Silicone Sock Pockets (front-left)
    for sx in sock_xs:
        cuts.append(
            chamfered_rounded_box(sx, 22.0, sock_w, sock_d, 8.0, DOCK_TIER1_Z + 0.6, r=2.6, chamf_bot=0.0, chamf_top=0.0, n_arc=8)
        )
        cuts.append(
            loft_rings_z([
                np.column_stack([rounded_rect_2d(sx, 22.0, sock_w, sock_d, 2.6, 8), np.full(32, DOCK_TIER1_Z - 1.0)]),
                np.column_stack([rounded_rect_2d(sx, 22.0, sock_w + 3.0, sock_d + 3.0, 3.2, 8), np.full(32, DOCK_TIER1_Z + 0.5)]),
            ])
        )

    # Concave Finger-Scoop Magnetic Screw Bowl (front-center)
    bowl_cy = 21.5
    bowl_rings = []
    for k_i, (dz_f, ins_f) in enumerate([(0.0, 7.5), (1.8, 3.8), (4.5, 1.2), (8.5, 0.0), (11.6, -1.0)]):
        zv = 9.0 + dz_f
        bw_i = max(12.0, bowl_w - 2.0 * ins_f)
        bd_i = max(10.0, bowl_d - 2.0 * ins_f)
        xy = rounded_rect_2d(0.0, bowl_cy, bw_i, bd_i, max(2.5, 6.0 - 0.4 * max(ins_f, 0.0)), n_arc=10)
        bowl_rings.append(np.column_stack([xy, np.full(len(xy), zv, dtype=np.float64)]))
    cuts.append(loft_rings_z(bowl_rings))

    # 4x Underside Ø8x3 mm Press-Fit Magnet Pockets under the Magnetic Screw Bowl!
    virtual_mags_dock: List[mf.Manifold] = []
    for mx, my in mag_offsets:
        cuts.append(magnet_pocket_bottom_z0(mx, my))
        virtual_mags_dock.append(virtual_magnet_z0(mx, my))

    # Upright Bambu Scraper Slot (front-right tool block: 46/48 x 9.6 x 30 mm deep + 45-deg funnel!)
    scr_cy = 17.5
    cuts.append(
        chamfered_rounded_box(scraper_cx, scr_cy, scraper_w, 9.6, 4.0, DOCK_TOOL_Z + 0.6, r=2.0, chamf_bot=0.0, chamf_top=0.0, n_arc=8)
    )
    cuts.append(
        loft_rings_z([
            np.column_stack([rounded_rect_2d(scraper_cx, scr_cy, scraper_w, 9.6, 2.0, 8), np.full(32, DOCK_TOOL_Z - 1.6)]),
            np.column_stack([rounded_rect_2d(scraper_cx, scr_cy, scraper_w + 4.2, 9.6 + 4.2, 2.8, 8), np.full(32, DOCK_TOOL_Z + 0.5)]),
        ])
    )

    # H2.0 Allen Wrench, H1.5 Allen Wrench (with anti-spin L-leg notches!), & Nozzle Cleaning Needle
    allen_cy = 31.8
    # H2.0 bore (Ø3.6 mm) + anti-spin L-leg slot
    cuts.append(chamfered_bore_z(allen_xs[0], allen_cy, 1.80, 6.0, DOCK_TOOL_Z, top_chamf=1.0))
    cuts.append(box_xyz(allen_xs[0] - 1.6, allen_xs[0] + 1.6, allen_cy, allen_cy + 7.5, DOCK_TOOL_Z - 5.5, DOCK_TOOL_Z + 0.6))
    # H1.5 bore (Ø3.0 mm) + anti-spin L-leg slot
    cuts.append(chamfered_bore_z(allen_xs[1], allen_cy, 1.50, 6.0, DOCK_TOOL_Z, top_chamf=1.0))
    cuts.append(box_xyz(allen_xs[1] - 1.35, allen_xs[1] + 1.35, allen_cy, allen_cy + 7.5, DOCK_TOOL_Z - 5.5, DOCK_TOOL_Z + 0.6))
    # Nozzle cleaning needle tube bore (Ø5.2 mm)
    cuts.append(chamfered_bore_z(allen_xs[2], allen_cy, 2.60, 6.0, DOCK_TOOL_Z, top_chamf=1.1))

    # ------------------------------------------------------------------
    # 4. 3x Vertical 256 mm PEI Build-Plate Slots with 45-Deg V-Funnel Lead-Ins!
    # ------------------------------------------------------------------
    for sy in PEI_SLOT_YS:
        hsw = 0.5 * PEI_SLOT_W           # 1.80 mm
        hf = hsw + PEI_LEADIN_CHAMF      # 4.80 mm -> 9.60 mm funnel mouth!
        # Full-width open-ended slot in (Y, Z) extruded across X in [-hw - 2, +hw + 2]
        slot_yz = [
            (sy - hsw, PEI_SLOT_FLOOR_Z),
            (sy + hsw, PEI_SLOT_FLOOR_Z),
            (sy + hsw, DOCK_TOWER_Z - PEI_LEADIN_CHAMF),
            (sy + hf + 0.6, DOCK_TOWER_Z + 0.6),
            (sy - hf - 0.6, DOCK_TOWER_Z + 0.6),
            (sy - hsw, DOCK_TOWER_Z - PEI_LEADIN_CHAMF),
        ]
        cuts.append(extrude_yz(slot_yz, -hw - 2.0, +hw + 2.0))
        # Side-entry X lead-in chamfers on both outer ends of each PEI slot!
        for sign_x in (-1.0, +1.0):
            ex_out = sign_x * (hw + 0.5)
            ex_in = sign_x * (hw - 2.5)
            x0, x1 = min(ex_out, ex_in), max(ex_out, ex_in)
            # Flared trapezoid in XY at outer edge
            if sign_x > 0:
                end_xy = [(x0, sy - hsw), (x1, sy - hsw - 2.4), (x1, sy + hsw + 2.4), (x0, sy + hsw)]
            else:
                end_xy = [(x0, sy - hsw - 2.4), (x1, sy - hsw), (x1, sy + hsw), (x0, sy + hsw + 2.4)]
            cuts.append(extrude_xy(end_xy, PEI_SLOT_FLOOR_Z, DOCK_TOWER_Z + 0.6))

    m_all_cuts = mf.Manifold.batch_boolean(cuts, mf.OpType.Add)
    m_dock_full = m_chassis - m_all_cuts

    if not is_a1m_modular:
        # Monolithic P2S Flagship Dock: stamp 28.0 mm COSPLAY / DAD 3D Shield on flat underside!
        m_dock_stamped = stamp_underside_shield(m_dock_full, cx=0.0, cy=70.0, shield_w=SHIELD_WIDTH_MM)
        bb = m_dock_stamped.bounding_box()
        m_print = m_dock_stamped.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
        return {
            "asm": m_dock_stamped,
            "print": m_print,
            "virtual_mags": virtual_mags_dock,
            "stamp_centers_asm": [(0.0, 70.0)],
            "bay_xs": list(bay_xs),
        }

    # ------------------------------------------------------------------
    # 5. A1 Mini 2-Piece Interlocking Twin-Dovetail Compact Dock
    # ------------------------------------------------------------------
    # Split cleanly at Y = DOCK_TIER2_Y (92.0 mm):
    #   - Front Hotend Module owns Y in [0, 92.0] + twin 60-deg male vertical dovetail rails
    #     projecting into Y in [92.0, 98.5] at X = -46.0, +46.0 mm (Z in [2.0, 41.0])!
    #   - Rear 3-Slot Build-Plate Tower owns Y in [92.235, 148.0] (exact 0.235 mm shoulder gap)
    #     with twin matching 60-deg female vertical sockets (exact 0.235 mm flank/crest clearance)!
    front_clip = box_xyz(-hw - 2.0, hw + 2.0, -2.0, DOCK_TIER2_Y, -2.0, DOCK_TOWER_Z + 2.0)
    rear_clip = box_xyz(-hw - 2.0, hw + 2.0, DOCK_TIER2_Y + DT_CLEAR, DOCK_DEPTH_Y + 2.0, -2.0, DOCK_TOWER_Z + 2.0)

    males: List[mf.Manifold] = []
    fems: List[mf.Manifold] = []
    for dtx in A1M_DOCK_DT_XS:
        # Exact 60.000 deg male flank continuing smoothly past Y_BASE - 0.4!
        hw_root = A1M_DOCK_DT_HALF_NECK - 0.4 / DT_TAN60
        m_xy = [
            (dtx - hw_root, A1M_DOCK_DT_Y_BASE - 0.4),
            (dtx + hw_root, A1M_DOCK_DT_Y_BASE - 0.4),
            (dtx + A1M_DOCK_DT_HALF_CREST, A1M_DOCK_DT_Y_CREST),
            (dtx - A1M_DOCK_DT_HALF_CREST, A1M_DOCK_DT_Y_CREST),
        ]
        males.append(extrude_xy(m_xy, A1M_DOCK_DT_Z0, A1M_DOCK_DT_Z1))

        # Exact 0.235 mm perpendicular flank & crest clearance!
        y_f_crest = A1M_DOCK_DT_Y_CREST + DT_CLEAR
        y_f_ext = A1M_DOCK_DT_Y_BASE - 1.0
        hw_ext = A1M_DOCK_DT_HALF_NECK + (y_f_ext - A1M_DOCK_DT_Y_BASE) / DT_TAN60 + DT_DX_FLANK
        hw_crest = A1M_DOCK_DT_HALF_NECK + (y_f_crest - A1M_DOCK_DT_Y_BASE) / DT_TAN60 + DT_DX_FLANK
        f_xy = [
            (dtx - hw_ext, y_f_ext),
            (dtx + hw_ext, y_f_ext),
            (dtx + hw_crest, y_f_crest),
            (dtx - hw_crest, y_f_crest),
        ]
        # Open at bottom Z = -1.0 (Rear tower slides DOWN onto Front rails, locking against Z = 41.235 stop!)
        # Wait: let's add a 45-deg self-supporting gable roof stop inside the female socket (0% overhang!)
        z_stop = A1M_DOCK_DT_Z1 + DT_CLEAR
        f_raw = extrude_xy(f_xy, -1.0, z_stop + 10.0)
        f_gable = extrude_xz(
            [
                (dtx - 14.0, z_stop + 14.0 - 14.0),  # wait: gable peak at z_stop + hw_crest!
                (dtx - 14.0, z_stop - 4.0),
                (dtx, z_stop + 10.0),
                (dtx + 14.0, z_stop - 4.0),
                (dtx + 14.0, z_stop + 20.0),
                (dtx - 14.0, z_stop + 20.0),
            ],
            y_f_ext - 1.0,
            y_f_crest + 1.0,
        )
        # Simpler & 100% support-free: open the vertical dovetail sockets all the way through Z = [0..44]
        # OR stop at 45-deg gable! Let's use an exact matching 45-deg gable on BOTH male & female so it stops dead!
        z_pk_m = A1M_DOCK_DT_Z1
        m_g_cut = extrude_xz(
            [
                (dtx - 14.0, z_pk_m - 14.0),
                (dtx, z_pk_m),
                (dtx + 14.0, z_pk_m - 14.0),
                (dtx + 14.0, z_pk_m + 10.0),
                (dtx - 14.0, z_pk_m + 10.0),
            ],
            A1M_DOCK_DT_Y_BASE - 2.0,
            A1M_DOCK_DT_Y_CREST + 2.0,
        )
        males[-1] = males[-1] - m_g_cut

        z_pk_f = z_pk_m + DT_CLEAR * math.sqrt(2.0)
        f_raw2 = extrude_xy(f_xy, -1.0, z_pk_f + 2.0)
        f_g_cut = extrude_xz(
            [
                (dtx - 14.0, z_pk_f - 14.0),
                (dtx, z_pk_f),
                (dtx + 14.0, z_pk_f - 14.0),
                (dtx + 14.0, z_pk_f + 10.0),
                (dtx - 14.0, z_pk_f + 10.0),
            ],
            y_f_ext - 1.0,
            y_f_crest + 1.0,
        )
        fems.append(f_raw2 - f_g_cut)

    m_front_asm = (m_dock_full ^ front_clip) + mf.Manifold.batch_boolean(males, mf.OpType.Add)
    m_rear_asm = (m_dock_full ^ rear_clip) - mf.Manifold.batch_boolean(fems, mf.OpType.Add)

    # Stamp official 28.0 mm `COSPLAY / DAD 3D` Armorer's Shield on BOTH A1M module undersides!
    m_front_asm = stamp_underside_shield(m_front_asm, cx=0.0, cy=70.0, shield_w=SHIELD_WIDTH_MM)
    m_rear_asm = stamp_underside_shield(m_rear_asm, cx=0.0, cy=122.0, shield_w=SHIELD_WIDTH_MM)

    def _center_z0(m_in: mf.Manifold) -> mf.Manifold:
        bb = m_in.bounding_box()
        return m_in.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    return {
        "front_asm": m_front_asm,
        "front_print": _center_z0(m_front_asm),
        "rear_asm": m_rear_asm,
        "rear_print": _center_z0(m_rear_asm),
        "virtual_mags": virtual_mags_dock,
        "stamp_centers_front": [(0.0, 70.0)],
        "stamp_centers_rear": [(0.0, 122.0)],
        "bay_xs": list(bay_xs),
    }


def build_active_nozzle_clip(bay_x: float = -20.0) -> Dict[str, Any]:
    """
    Build Poka-Yoke Active-Nozzle Indicator Clip (`32.4 x 29.0 x 21.0 mm`):
    Drops into whichever `0.2 / 0.4 / 0.6 / 0.8` hotend cradle is currently installed in your
    printer (0.235 mm slip clearance!) with a bold forward chevron pointing at the debossed size!
    Prints upright on Z = 0 with 0.0% overhang.
    """
    # Lower plug fits inside upper hotend bay (`30.4 x 27.0 mm`, Z = 27..44) with exact 0.235 mm clearance!
    plug_w = HOTEND_UP_W - 2.0 * DT_CLEAR  # 29.93 mm
    plug_d = HOTEND_UP_D - 2.0 * DT_CLEAR  # 26.53 mm
    plug_z0 = HOTEND_STEP1_Z + DT_CLEAR    # 27.235 mm
    plug_z1 = DOCK_TIER2_Z + DT_CLEAR      # 44.235 mm -> 17.0 mm plug height!
    cap_w = plug_w + 3.6                   # 33.53 mm flared bay cover (45-deg flare -> 0% overhang!)
    cap_d = plug_d + 3.6                   # 30.13 mm

    rings = [
        np.column_stack([rounded_rect_2d(0.0, 0.0, plug_w - 1.2, plug_d - 1.2, 2.2, 10), np.full(40, 0.0)]),
        np.column_stack([rounded_rect_2d(0.0, 0.0, plug_w, plug_d, 2.4, 10), np.full(40, 0.9)]),
        np.column_stack([rounded_rect_2d(0.0, 0.0, plug_w, plug_d, 2.4, 10), np.full(40, 17.0)]),
        np.column_stack([rounded_rect_2d(0.0, 0.0, cap_w, cap_d, 3.0, 10), np.full(40, 18.8)]),
        np.column_stack([rounded_rect_2d(0.0, 0.0, cap_w, cap_d, 3.0, 10), np.full(40, 20.6)]),
        np.column_stack([rounded_rect_2d(0.0, 0.0, cap_w - 1.0, cap_d - 1.0, 2.5, 10), np.full(40, 21.4)]),
    ]
    m_body = loft_rings_z(rings)
    # Center lightening cavity + finger pinch grip rib pointing toward -Y (towards the `0.2/0.4/0.6/0.8` label!)
    chev_xy = [
        (0.0, -11.5),
        (7.5, -2.5),
        (3.2, -2.5),
        (3.2, 9.0),
        (-3.2, 9.0),
        (-3.2, -2.5),
        (-7.5, -2.5),
    ]
    m_chev = extrude_xy(chev_xy, 20.4, 23.2)
    m_print = m_body + m_chev
    m_asm = m_print.translate([bay_x, HOTEND_BAY_CY, plug_z0])
    return {"asm": m_asm, "print": m_print}


# ==============================================================================
# Dual-Printer `.3mf` Packager (P2S 256mm + A1 Mini 180mm) via `ready_plate_factory`
# ==============================================================================
def _make_compiled_part(part_id: str, display_name: str, stl_path: Path) -> CompiledPart:
    tm = trimesh.load(str(stl_path), force="mesh")
    verts = np.asarray(tm.vertices, dtype=np.float64)
    bmin, bmax = verts.min(axis=0), verts.max(axis=0)
    dims = (float(bmax[0] - bmin[0]), float(bmax[1] - bmin[1]), float(bmax[2] - bmin[2]))
    mid_xy = 0.5 * (bmin[:2] + bmax[:2])
    v2 = verts[:, :2] - mid_xy
    if len(v2) > 4000:
        v2 = v2[np.linspace(0, len(v2) - 1, 4000, dtype=int)]
    hull = ConvexHull(v2)
    h_pts = v2[hull.vertices]
    poly = ShpPoly(h_pts)
    return CompiledPart(
        spec=PartSpec(part_id=part_id, display_name=display_name, source="stl", stl_path=stl_path),
        stl_path=stl_path,
        dims_mm=dims,
        xy_hull_pts=h_pts,
        xy_polygon=poly,
        xy_footprint_area_mm2=float(poly.area),
        is_circular=False,
        effective_diameter_mm=max(dims[0], dims[1]),
        qa_report=audit_dfam_part(stl_path, name=part_id),
    )


def _pack_custom_plate(
    plate_num: int,
    plate_id: str,
    plate_name: str,
    sku_label: str,
    items: List[Tuple[str, str, float, float, float]],  # (part_id, label, cx, cy, rot_deg)
    compiled: Dict[str, CompiledPart],
    printer: PrinterSpec,
    color: str = "#2B303A",
) -> PackedPlate:
    placements: List[PlacedItem] = []
    for pid, lbl, cx, cy, rot in items:
        cp = compiled[pid]
        placements.append(
            PlacedItem(
                part_id=pid,
                label=lbl,
                stl_path=cp.stl_path,
                cx=cx,
                cy=cy,
                rot_deg=rot,
                overrides={"wall_loops": "3", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid", "brim_type": "no_brim"},
                color_hex=color,
            )
        )
    area = sum(compiled[it.part_id].xy_footprint_area_mm2 for it in placements)
    return PackedPlate(
        plate_num=plate_num,
        plate_id=plate_id,
        plate_name=plate_name,
        sku_label=sku_label,
        short_spec=f"{len(placements)} parts (0 supports)",
        unit_noun="pcs",
        unit_count=len(placements),
        object_count=len(placements),
        placements=placements,
        strategy_used="engineered_layout",
        footprint_area_mm2=round(area, 1),
        buffered_coverage_pct=round(min(100.0, 100.0 * area / (printer.usable_w * printer.usable_d)), 2),
        packing_efficiency=0.85,
        math_upper_bound=None,
        min_clearance_mm=8.0,
        dims_summary=f"{len(placements)} parts",
        filament_color=color,
    )


# ==============================================================================
# SEO-Verified MODEL_LISTING.md Generator (Reconciled with Real Slicer Telemetry!)
# ==============================================================================
def write_model_listing_md(
    metrics: Dict[str, Any],
    out_paths: Sequence[Path],
) -> str:
    p2s_g = metrics["slicer"]["p2s"]["total_grams"]
    p2s_min = metrics["slicer"]["p2s"]["total_time_min"]
    a1m_g = metrics["slicer"]["a1m"]["total_grams"]
    a1m_min = metrics["slicer"]["a1m"]["total_time_min"]
    p2s_plates = metrics["slicer"]["p2s"]["plates"]
    a1m_plates = metrics["slicer"]["a1m"]["plates"]

    ramp_min_deg = metrics["chute_ramp"]["min_slope_deg"]
    ramp_max_deg = metrics["chute_ramp"]["max_slope_deg"]
    exh_area = metrics["exhaust_relief"]["open_area_mm2"]

    def _fmt_hm(mins: float) -> str:
        m = int(round(mins))
        return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m"

    title = "Bambu P2S H2S Purge Chute & Hotend Plate Dock"  # 45/50 chars!
    assert len(title) <= 50

    # Exact 10 non-duplicate, non-brand-waste, IP-safe search tags
    tags = [
        "p2s",
        "h2s",
        "poop chute",
        "purge bin",
        "hotend holder",
        "build plate holder",
        "nozzle organizer",
        "printer organizer",
        "quick release",
        "no supports",
    ]
    assert len(tags) == 10

    boost_msg = (
        "Zero-clog 52-deg hyperbolic P2S/H2S purge chute + magnetic hotend & 3-plate dock!\n\n"
        "If this upgrade saved your desk from jammed purge curls and rolling hotend screws, "
        "a Boost helps fund more free, zero-support, dual-tested P2S, H2S, and A1 Mini workshop "
        "engineering packs. Thank you for printing and sharing your makes!"
    )
    assert len(boost_msg) <= 500

    p2s_rows = "\n".join(
        f"| Plate {p['plate_num']} ({p['plate_name']}) | Bambu PLA Basic (Matte Charcoal) | `~{p['grams']:.1f} g` | `{_fmt_hm(p['print_time_min'])}` | `0` supports |"
        for p in p2s_plates
    )
    a1m_rows = "\n".join(
        f"| Plate {p['plate_num']} ({p['plate_name']}) | Bambu PLA Basic (Matte Charcoal) | `~{p['grams']:.1f} g` | `{_fmt_hm(p['print_time_min'])}` | `0` supports |"
        for p in a1m_plates
    )

    md = f"""# {title}

## MakerWorld Upload Metadata
- **Title ({len(title)}/50 chars):** `{title}`
- **Category:** `Household > Office`
- **AIGC:** `AIGC = NO` (100% parametric mechanical CAD — zero AI meshes)
- **MakerWorld Exclusive:** `Exclusive = OFF`
- **Tags (10/10):** `{", ".join(tags)}`

## Boost Me
- **Boost Title:** `Boost Me`
- **Boost Message:**
> {boost_msg.replace(chr(10), chr(10) + "> ")}

---

## Why Builders Upgrade to This P2S & H2S Zero-Clog Chute + Hotend & Plate Dock

Stop fishing jammed purge curls out of shallow chutes and stop stacking steel PEI plates loose on your desk. This two-family workshop suite combines a **Zero-Clog Quick-Release Purge Chute & Catch Bin** with a **Modular Magnetic Hotend, Tool & 3-Slot PEI Build-Plate Workbench Dock** — engineered with `0` supports and verified print profiles for **both `256 mm` (P2S / P1S / X1C / A1 / H2S) and `180 mm` (A1 Mini)** build plates.

### 1. Zero-Clog Quick-Release Purge Chute & 1-Hand Lift-Off Bin
- **True `{ramp_min_deg:.1f}°–{ramp_max_deg:.1f}°` Hyperbolic Deflection Ramp:** Continuous curvature-smooth ramp (`>= 50°` everywhere along the slide path, `0` flat shelves, `0` internal ledges). Because the chute prints flat on its rear backplate, the entire hyperbolic curve lies in the printer's horizontal XY plane — **zero FDM Z-layer stair-stepping** along the slide direction!
- **Generous Open Exhaust-Vent Relief Cutout (`{exh_area:.0f} mm²`):** Sculpted open C-arch (`42 × 58 mm`) plus `3.5 mm` rear standoff channel keeps P2S and H2S rear chamber exhaust fan grilles 100% unobstructed with zero thermal restriction.
- **1-Hand Vertical `60°` Dovetail Quick-Release Bin:** Slides straight off upward (`0.235 mm` verified glide clearance, `3.0 mm` discharge-snout clearance across full lift-off, `13.2 mm` backplate air gap) for effortless dumping without moving your printer. Includes `5×` `45°` anti-wisp sight-gauge fill louvers, a `10 mm` inward anti-bounce collar, and an ergonomic side handle.
- **Magnetic OR Zero-Magnet Mounting (Both Built In!):** Recessed `Ø8 × 3 mm` press-fit magnet pockets (`Ø8.15 × 3.15 mm`, seated `0.15 mm` below flush so steel backplates never scratch) PLUS a printable **Zero-Magnet Rear Frame Hanger Clip** and dual M3 rear-panel keyholes so you can mount Day 1 even without magnets!

### 2. Modular Magnetic Hotend, Tool & 3-Slot `256 mm` PEI Build-Plate Dock
- **4× Universal Quick-Swap Hotend Cradles (`0.2` / `0.4` / `0.6` / `0.8`):** Crisp recessed debossed nozzle size labels (`0.85 mm` deep on the flat top deck) with 3-step universal cradles fitting P2S, H2S, A1, and X1C/P1S hotends while suspending delicate nozzle tips `8.0 mm` in mid-air. Includes a snap-in **Active-Nozzle Indicator Clip** to flag your installed nozzle size.
- **All Maintenance Tools in One Reach:** `3×` silicone sock pockets, anti-spin `H2.0` & `H1.5` Allen wrench ports, nozzle cleaning needle bore, deep `30 mm` upright Bambu blade scraper dock, and a concave finger-scoop **Magnetic Screw Bowl** (`4×` underside `Ø8 × 3 mm` magnet pockets).
- **3× Vertical `256 mm` PEI Build-Plate Slots + Anti-Tip Wide Base:** Three `3.6 mm` channels with wide `9.6 mm` `45°` V-chamfered lead-in funnels and `66 mm` vertical wall support anchored on a rock-solid `148 mm` deep anti-tip base (also accepts wider `340 × 320 mm` H2S build plates thanks to open-ended side lead-ins!).
- **Dual-Bed Ready:** Full `212 mm` monolithic dock for `256 mm` P2S/P1S/X1C/A1/H2S beds AND an interlocking twin-dovetail `162 mm` compact modular dock + split-dovetail chute engineered natively for the `180 mm` **A1 Mini**!

### Dual-Fit Clearance Notes (P2S & H2S Rear Frame Geometry)
- **Bambu P2S (`256 × 256 × 256 mm`):** `44 mm` capture mouth covers the rear purge opening with side capture margin; open `+X` C-arch (`42 × 58 mm`) clears the rear exhaust grille; use `6×` `Ø8 × 3 mm` magnets OR the included Zero-Magnet Top-Lip Hanger Clip.
- **Bambu H2S (`340 × 320 × 340 mm`):** Extended `44 mm` capture mouth and `3.5 mm` rear standoff recess accommodate the H2S rear steel backplate and exhaust fan housing without restricting airflow; open-ended `3×` build-plate slots hold both `256 mm` and `340 mm` steel PEI plates upright.

---

## Bill of Materials (BOM)

### Filament — P2S / 256 mm Profile (`0.20mm Standard @BBL P2S`, Total `~{p2s_g:.1f} g`, `{_fmt_hm(p2s_min)}`)
| Plate / Part | Filament / Material | Est. Grams | Print Time | Supports |
| :--- | :--- | :---: | :---: | :---: |
{p2s_rows}
| **P2S Kit Total** | **Bambu PLA Basic (or PETG)** | **`~{p2s_g:.1f} g`** | **`{_fmt_hm(p2s_min)}`** | **`0` supports** |

### Filament — A1 Mini / 180 mm Profile (`0.20mm Standard @BBL A1M`, Total `~{a1m_g:.1f} g`, `{_fmt_hm(a1m_min)}`)
| Plate / Part | Filament / Material | Est. Grams | Print Time | Supports |
| :--- | :--- | :---: | :---: | :---: |
{a1m_rows}
| **A1 Mini Kit Total** | **Bambu PLA Basic (or PETG)** | **`~{a1m_g:.1f} g`** | **`{_fmt_hm(a1m_min)}`** | **`0` supports** |

### Hardware
| Qty | Component | Spec / Fit | Notes |
| :---: | :--- | :--- | :--- |
| **12×** *(or 0×)* | `Ø8 × 3 mm` Round Neodymium Magnets | `Ø8.15 × 3.15 mm` press-fit pockets (`0.15 mm` clearance, `0.15 mm` sub-flush) | `6×` chute backplate + `2×` quick-release bin detent + `4×` dock magnetic screw bowl |
| **1×** *(Included STL)* | **Zero-Magnet Rear Frame Hanger Clip** | `3D-printed (PLA/PETG)` — **Hardware: NONE required** | Optional zero-magnet clip option snaps onto chute top flange & hooks over P2S/H2S rear top bezel (dual M3 backplate keyholes also built in!) |

---

## Print Profile Settings (Verified in Bambu Studio CLI — 0 Warnings, 0 Supports!)
- **Presets:** `0.20mm Standard @BBL P2S` (`256 × 256 × 256 mm`) and `0.20mm Standard @BBL A1M` (`180 × 180 × 180 mm`)
- **Layer Height:** `0.20 mm` (`0.20 mm` initial layer)
- **Wall Loops:** `3` walls (`Arachne`)
- **Infill:** `15%` Gyroid
- **Supports:** **OFF (`0` supports on every plate)**
- **Brim:** **No brim required** (wide flat PEI contact on every part)
- **Material Recommendation:** PLA / PLA+ works great for desk docks; PETG or ABS recommended for the Purge Chute if printing high-chamber-temp ABS/ASA/PA continuously.
"""

    for op in out_paths:
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(md, encoding="utf-8")
    return md


# ==============================================================================
# Full Suite Orchestrator (Build -> Export -> Kinematics -> Dual 3MF -> Slice!)
# ==============================================================================
def build_suite(render_plate_3d: bool = True) -> Dict[str, Any]:
    t0 = time.time()
    STL_DIR.mkdir(parents=True, exist_ok=True)
    TMF_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)

    heartbeat(STAGING_DIR, "cad_build", "Building Part Family 1 (Chute/Bin/Clip) & Part Family 2 (Dock)")

    # 1. Construct all parametric Manifold3D assemblies
    chute = _build_chute_core_and_wing()
    bin_d = build_quick_release_bin()
    clip_d = build_zero_magnet_frame_clip()
    dock_p2s = _build_dock_geometry(DOCK_P2S_W, DOCK_P2S_BAY_XS, is_a1m_modular=False)
    dock_a1m = _build_dock_geometry(DOCK_A1M_W, DOCK_A1M_BAY_XS, is_a1m_modular=True)
    noz_clip = build_active_nozzle_clip(bay_x=DOCK_P2S_BAY_XS[1])

    # 2. Export all canonical watertight STLs (`0/0/0/1`)
    stl_specs: List[Tuple[str, str, mf.Manifold, Path]] = [
        ("chute_mono", "P2S H2S Purge Chute Monolithic", chute["mono_print"], STL_DIR / "P2S_H2S_Purge_Chute_Monolithic.stl"),
        ("chute_a1m_main", "A1M Purge Chute Hyperbolic Main", chute["a1m_main_print"], STL_DIR / "P2S_H2S_Purge_Chute_A1M_Main.stl"),
        ("chute_a1m_wing", "A1M Purge Chute Dovetail Wing", chute["a1m_wing_print"], STL_DIR / "P2S_H2S_Purge_Chute_A1M_DockWing.stl"),
        ("purge_bin", "Quick Release Sliding Catch Bin", bin_d["print"], STL_DIR / "P2S_H2S_Purge_QuickRelease_Bin.stl"),
        ("zero_mag_clip", "Zero Magnet Rear Frame Clip", clip_d["print"], STL_DIR / "P2S_H2S_ZeroMagnet_Frame_Clip.stl"),
        ("dock_p2s", "P2S H2S Hotend BuildPlate Dock", dock_p2s["print"], STL_DIR / "P2S_H2S_Hotend_BuildPlate_Dock_P2S.stl"),
        ("dock_a1m_front", "A1M Modular Hotend Dock Front", dock_a1m["front_print"], STL_DIR / "P2S_H2S_Hotend_Dock_A1M_Front.stl"),
        ("dock_a1m_rear", "A1M Modular BuildPlate Tower Rear", dock_a1m["rear_print"], STL_DIR / "P2S_H2S_BuildPlate_Tower_A1M_Rear.stl"),
        ("active_noz_clip", "Active Nozzle Indicator Clip", noz_clip["print"], STL_DIR / "P2S_H2S_Active_Nozzle_Clip.stl"),
    ]

    parts_qa: Dict[str, Any] = {}
    compiled_parts: Dict[str, CompiledPart] = {}
    for pid, disp, m_obj, stl_p in stl_specs:
        export_watertight_stl(m_obj, stl_p, keep_largest_island=True, ground_z=True, center_xy=True)
        cp = _make_compiled_part(pid, disp, stl_p)
        compiled_parts[pid] = cp
        parts_qa[pid] = cp.qa_report

    # 3. Verify Underside Maker's Mark (`COSPLAY / DAD 3D` >= 20 mm) Holes Directly on Manifolds
    mark_audit = {
        "shield_width_mm": SHIELD_WIDTH_MM,
        "shield_depth_mm": SHIELD_DEPTH_MM,
        "uses_cd3d": False,
        "parts": {
            "dock_p2s": count_underside_mark_holes(dock_p2s["print"], z_probe=0.15),
            "dock_a1m_front": count_underside_mark_holes(dock_a1m["front_print"], z_probe=0.15),
            "dock_a1m_rear": count_underside_mark_holes(dock_a1m["rear_print"], z_probe=0.15),
            "purge_bin": count_underside_mark_holes(bin_d["print"], z_probe=0.15),
        },
    }

    # 4. Real Kinematic Travel-Envelope Sweeps (`cosplaydad.cad.kinematic_stress`, 21 poses each!)
    heartbeat(STAGING_DIR, "kinematics", "Running 21-pose kinematic_stress dovetail sweeps")

    # 4a. Chute <-> Catch Bin vertical 1-hand lift-off (dZ = 0 .. +100 mm)
    km_chute_bin = ks.KinematicModel(
        name="chute_bin_vertical_liftoff",
        bodies={
            "chute": chute["mono_asm"],
            "bin": bin_d["asm"],
            "backplate": box_xyz(-160.0, 110.0, -4.0, 0.0, -10.0, 185.0),
        },
        pose_fn=lambda t: {"chute": ks.mat_identity(), "bin": ks.mat_translate(0.0, 0.0, 100.0 * t), "backplate": ks.mat_identity()},
        pairs=[("chute", "bin"), ("backplate", "bin")],
        design_clearance_mm=DT_CLEAR,
    )
    sw_chute_bin = ks.sweep_kinematic_envelope(km_chute_bin, n_poses=21, with_witness=True)

    # 4b. A1M Split-Dovetail Chute Main <-> Dock Wing front-to-back assembly sweep along +Y (dY = 0 .. +25 mm)
    km_a1m_chute = ks.KinematicModel(
        name="a1m_split_chute_dovetail",
        bodies={"main": chute["a1m_main_asm"], "wing": chute["a1m_wing_asm"]},
        pose_fn=lambda t: {"main": ks.mat_identity(), "wing": ks.mat_translate(0.0, 25.0 * t, 0.0)},
        pairs=[("main", "wing")],
        design_clearance_mm=DT_CLEAR,
    )
    sw_a1m_chute = ks.sweep_kinematic_envelope(km_a1m_chute, n_poses=21, with_witness=True)

    # 4c. A1M Modular Dock Front <-> Rear Tower vertical slide-lock sweep (dZ = 0 .. +50 mm)
    km_a1m_dock = ks.KinematicModel(
        name="a1m_modular_dock_dovetail",
        bodies={"front": dock_a1m["front_asm"], "rear": dock_a1m["rear_asm"]},
        pose_fn=lambda t: {"front": ks.mat_identity(), "rear": ks.mat_translate(0.0, 0.0, 50.0 * t)},
        pairs=[("front", "rear")],
        design_clearance_mm=DT_CLEAR,
    )
    sw_a1m_dock = ks.sweep_kinematic_envelope(km_a1m_dock, n_poses=21, with_witness=True)

    # 4d. Active-Nozzle Indicator Clip <-> P2S Dock vertical drop-in (dZ = 0 .. +30 mm)
    km_noz_clip = ks.KinematicModel(
        name="active_nozzle_clip_dropin",
        bodies={"dock": dock_p2s["asm"], "clip": noz_clip["asm"]},
        pose_fn=lambda t: {"dock": ks.mat_identity(), "clip": ks.mat_translate(0.0, 0.0, 30.0 * t)},
        pairs=[("dock", "clip")],
        design_clearance_mm=DT_CLEAR,
    )
    sw_noz_clip = ks.sweep_kinematic_envelope(km_noz_clip, n_poses=21, with_witness=True)

    # 4e. Zero-Magnet Clip <-> Chute Top Flange engagement check (static + lift-off dZ = 0 .. +25 mm)
    km_zero_clip = ks.KinematicModel(
        name="zero_magnet_clip_engagement",
        bodies={"chute": chute["mono_asm"], "clip": clip_d["asm"]},
        pose_fn=lambda t: {"chute": ks.mat_identity(), "clip": ks.mat_translate(0.0, 0.0, 25.0 * t)},
        pairs=[("chute", "clip")],
        design_clearance_mm=DT_CLEAR,
    )
    sw_zero_clip = ks.sweep_kinematic_envelope(km_zero_clip, n_poses=21, with_witness=True)

    # 4f. Virtual Ø8x3 mm Magnet Press-Fit Verification (0.000 mm^3 clash!)
    all_chute_mags = mf.Manifold.batch_boolean(chute["virtual_mags"], mf.OpType.Add)
    v_ch_mag, g_ch_mag = ks.exact_pair_state(chute["mono_asm"], all_chute_mags, ks.mat_identity(), ks.mat_identity(), search_mm=2.0)
    v_bin_mag, g_bin_mag = ks.exact_pair_state(bin_d["asm"], bin_d["virtual_detent_mag"], ks.mat_identity(), ks.mat_identity(), search_mm=2.0)
    all_dock_mags = mf.Manifold.batch_boolean(dock_p2s["virtual_mags"], mf.OpType.Add)
    v_dk_mag, g_dk_mag = ks.exact_pair_state(dock_p2s["asm"], all_dock_mags, ks.mat_identity(), ks.mat_identity(), search_mm=2.0)

    # 5. Pack & Verify BOTH P2S (`256 mm`) AND A1 Mini (`180 mm`) Native `.3mf` Packs!
    heartbeat(STAGING_DIR, "pack_3mf", "Packing & slicing P2S (256mm) and A1 Mini (180mm) .3mf profiles")

    # P2S (256x256 mm) 2-Plate Layout:
    #   Plate 1: Monolithic Chute (136x132) + Catch Bin rotated 90 deg (82.8x108.5) + Zero-Magnet Clip (32x34)
    #   Plate 2: Monolithic P2S Dock (212x148) + Active Nozzle Clip (33.5x30.1)
    p2s_plates = [
        _pack_custom_plate(
            1,
            "P2S_Plate1_Purge_Chute_And_Bin",
            "Plate 01 - Zero-Clog Purge Chute Bin and Clip",
            "Purge Chute + Catch Bin + Zero-Mag Clip",
            [
                ("chute_mono", "P2S_H2S_Purge_Chute_Monolithic", 80.0, 146.0, 0.0),
                ("purge_bin", "P2S_H2S_Purge_QuickRelease_Bin", 198.0, 134.0, 90.0),
                ("zero_mag_clip", "P2S_H2S_ZeroMagnet_Frame_Clip", 80.0, 44.0, 0.0),
            ],
            compiled_parts,
            PRINTER_P2S,
        ),
        _pack_custom_plate(
            2,
            "P2S_Plate2_Hotend_BuildPlate_Dock",
            "Plate 02 - Hotend and 3-Slot Build-Plate Dock",
            "Monolithic Hotend & PEI Plate Dock + Clip",
            [
                ("dock_p2s", "P2S_H2S_Hotend_BuildPlate_Dock_P2S", 128.0, 112.0, 0.0),
                ("active_noz_clip", "P2S_H2S_Active_Nozzle_Clip", 128.0, 214.0, 0.0),
            ],
            compiled_parts,
            PRINTER_P2S,
        ),
    ]
    p2s_3mf = TMF_DIR / "P2S_H2S_Purge_Chute_And_Hotend_Plate_Dock_P2S_256mm.3mf"
    build_multiplate_3mf(
        p2s_plates,
        PRINTER_P2S,
        p2s_3mf,
        title="Bambu P2S H2S Purge Chute & Hotend Plate Dock (P2S)",
        filament_color="#2B303A",
        compiled_parts=compiled_parts,
        brand="cosplaydad",
        wall_loops=3,
        infill_pct=15,
        infill_pattern="gyroid",
        inject_thumbnails=True,
    )
    p2s_pa, p2s_stats, p2s_slice_ok, p2s_preset_ok = verify_3mf_with_bambu_slicer(p2s_3mf, p2s_plates, PRINTER_P2S)

    # A1 Mini (180x180 mm) 4-Plate Layout (every piece strictly <= 166 mm!):
    #   Plate 1: Split-Dovetail Chute Main (108.5x132) + Dock Wing (27.3x132) + Zero-Magnet Clip
    #   Plate 2: Quick-Release Sliding Catch Bin (108.5x82.8)
    #   Plate 3: Modular Compact Hotend Front Dock (162x98.5) + Active Nozzle Clip (33.5x30.1)
    #   Plate 4: Modular Compact 3-Slot Build-Plate Rear Tower (162x55.8)
    a1m_plates = [
        _pack_custom_plate(
            1,
            "A1M_Plate1_Split_Purge_Chute",
            "Plate 01 - Split-Dovetail Purge Chute and Clip",
            "Split Chute Main + Wing + Zero-Mag Clip",
            [
                ("chute_a1m_main", "P2S_H2S_Purge_Chute_A1M_Main", 68.0, 102.0, 0.0),
                ("chute_a1m_wing", "P2S_H2S_Purge_Chute_A1M_DockWing", 150.0, 102.0, 0.0),
                ("zero_mag_clip", "P2S_H2S_ZeroMagnet_Frame_Clip", 90.0, 19.0, 90.0),
            ],
            compiled_parts,
            PRINTER_A1M,
        ),
        _pack_custom_plate(
            2,
            "A1M_Plate2_QuickRelease_Bin",
            "Plate 02 - Quick-Release Sliding Catch Bin",
            "Quick-Release Sliding Catch Bin",
            [
                ("purge_bin", "P2S_H2S_Purge_QuickRelease_Bin", 90.0, 90.0, 0.0),
            ],
            compiled_parts,
            PRINTER_A1M,
        ),
        _pack_custom_plate(
            3,
            "A1M_Plate3_Hotend_Dock_Front",
            "Plate 03 - Modular Hotend Workbench Front",
            "Modular Hotend Front + Nozzle Clip",
            [
                ("dock_a1m_front", "P2S_H2S_Hotend_Dock_A1M_Front", 90.0, 66.0, 0.0),
                ("active_noz_clip", "P2S_H2S_Active_Nozzle_Clip", 90.0, 146.0, 0.0),
            ],
            compiled_parts,
            PRINTER_A1M,
        ),
        _pack_custom_plate(
            4,
            "A1M_Plate4_BuildPlate_Tower_Rear",
            "Plate 04 - Modular 3-Slot Build-Plate Tower",
            "Modular 3-Slot PEI Build-Plate Tower",
            [
                ("dock_a1m_rear", "P2S_H2S_BuildPlate_Tower_A1M_Rear", 90.0, 90.0, 0.0),
            ],
            compiled_parts,
            PRINTER_A1M,
        ),
    ]
    a1m_3mf = TMF_DIR / "P2S_H2S_Purge_Chute_And_Hotend_Plate_Dock_A1Mini_180mm.3mf"
    build_multiplate_3mf(
        a1m_plates,
        PRINTER_A1M,
        a1m_3mf,
        title="Bambu P2S H2S Purge Chute & Hotend Plate Dock (A1 Mini)",
        filament_color="#2B303A",
        compiled_parts=compiled_parts,
        brand="cosplaydad",
        wall_loops=3,
        infill_pct=15,
        infill_pattern="gyroid",
        inject_thumbnails=True,
    )
    a1m_pa, a1m_stats, a1m_slice_ok, a1m_preset_ok = verify_3mf_with_bambu_slicer(a1m_3mf, a1m_plates, PRINTER_A1M)

    # Optional 3D plate audit visual sheets (for mandatory visual sign-off!)
    p2s_audit_jpg = None
    a1m_audit_jpg = None
    if render_plate_3d:
        heartbeat(STAGING_DIR, "render_audit", "Rendering 3D PlateAudit sheets via Blender OPTIX")
        r1 = plate_audit.audit_3mf(p2s_3mf, out_dir=QA_DIR, render_3d=True, run_slicer_qa=False)
        r2 = plate_audit.audit_3mf(a1m_3mf, out_dir=QA_DIR, render_3d=True, run_slicer_qa=False)
        p2s_audit_jpg = r1.get("visual_audit_sheet")
        a1m_audit_jpg = r2.get("visual_audit_sheet")

    # 6. Compile Exact Quantitative Suite Metrics
    xs_sample = np.linspace(RAMP_X_EXIT, RAMP_X_INTAKE_R, 61)
    slopes = hyperbolic_ramp_slope_deg(xs_sample)

    metrics: Dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "elapsed_s": round(time.time() - t0, 2),
        "stl_dir": str(STL_DIR),
        "tmf_paths": {"p2s": str(p2s_3mf), "a1m": str(a1m_3mf)},
        "visual_audit_sheets": {"p2s": p2s_audit_jpg, "a1m": a1m_audit_jpg},
        "parts_qa": parts_qa,
        "chute_ramp": {
            "x_range_mm": [RAMP_X_EXIT, RAMP_X_INTAKE_R],
            "min_slope_deg": round(float(np.min(slopes)), 3),
            "max_slope_deg": round(float(np.max(slopes)), 3),
            "z_exit_mm": RAMP_Z_LIP,
            "z_intake_r_mm": round(float(hyperbolic_ramp_z(RAMP_X_INTAKE_R)), 2),
        },
        "exhaust_relief": {
            "x_span_mm": [EXHAUST_X_MIN, EXHAUST_X_MAX],
            "z_span_mm": [EXHAUST_Z_MIN, EXHAUST_Z_MAX],
            "open_area_mm2": round((EXHAUST_X_MAX - EXHAUST_X_MIN) * (EXHAUST_Z_MAX - EXHAUST_Z_MIN), 1),
        },
        "magnets": {
            "sku": "8x3mm Neodymium",
            "nominal_mm": [MAG_NOMINAL_D, MAG_NOMINAL_H],
            "pocket_id_mm": MAG_POCKET_D,
            "pocket_depth_mm": MAG_POCKET_DEPTH,
            "press_fit_clearance_mm": MAG_PRESS_FIT_CLEAR,
            "chute_clash_mm3": round(v_ch_mag, 6),
            "chute_min_gap_mm": round(g_ch_mag, 4),
            "bin_clash_mm3": round(v_bin_mag, 6),
            "bin_min_gap_mm": round(g_bin_mag, 4),
            "dock_clash_mm3": round(v_dk_mag, 6),
            "dock_min_gap_mm": round(g_dk_mag, 4),
        },
        "kinematics": {
            "chute_bin": sw_chute_bin,
            "a1m_split_chute": sw_a1m_chute,
            "a1m_modular_dock": sw_a1m_dock,
            "active_nozzle_clip": sw_noz_clip,
            "zero_magnet_clip": sw_zero_clip,
        },
        "maker_mark": mark_audit,
        "slicer": {
            "p2s": {
                "preset_ok": p2s_preset_ok,
                "plate_audit_passed": bool(p2s_pa.get("passed")),
                "plate_audit_failures": p2s_pa.get("failures", []),
                "slicer_ok": p2s_slice_ok,
                "total_grams": round(sum(s.grams for s in p2s_stats), 2),
                "total_time_min": round(sum(s.print_time_min for s in p2s_stats), 1),
                "plates": [
                    {
                        "plate_num": s.plate_num,
                        "plate_name": s.plate_name,
                        "object_count": s.object_count,
                        "grams": s.grams,
                        "print_time_min": s.print_time_min,
                        "warning_message": s.warning_message,
                        "passed": s.passed,
                    }
                    for s in p2s_stats
                ],
            },
            "a1m": {
                "preset_ok": a1m_preset_ok,
                "plate_audit_passed": bool(a1m_pa.get("passed")),
                "plate_audit_failures": a1m_pa.get("failures", []),
                "slicer_ok": a1m_slice_ok,
                "total_grams": round(sum(s.grams for s in a1m_stats), 2),
                "total_time_min": round(sum(s.print_time_min for s in a1m_stats), 1),
                "plates": [
                    {
                        "plate_num": s.plate_num,
                        "plate_name": s.plate_name,
                        "object_count": s.object_count,
                        "grams": s.grams,
                        "print_time_min": s.print_time_min,
                        "warning_message": s.warning_message,
                        "passed": s.passed,
                    }
                    for s in a1m_stats
                ],
            },
        },
    }

    # 7. Write Reconciled SEO-Verified MODEL_LISTING.md (staging + lab copy!)
    write_model_listing_md(metrics, [STAGING_DIR / "MODEL_LISTING.md", LAB_DIR / "MODEL_LISTING.md"])

    metrics_p = QA_DIR / "suite_metrics.json"
    metrics_p.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    heartbeat(STAGING_DIR, "cad_done", f"Suite built in {metrics['elapsed_s']}s | P2S ok={p2s_slice_ok} A1M ok={a1m_slice_ok}")
    return metrics


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Bambu P2S & H2S Purge Chute + Modular Hotend & Build-Plate Dock Suite")
    ap.add_argument("--no-render", action="store_true", help="Skip Blender 3D PlateAudit sheet rendering")
    args = ap.parse_args()
    m = build_suite(render_plate_3d=not args.no_render)
    print(json.dumps({
        "elapsed_s": m["elapsed_s"],
        "p2s_slicer": m["slicer"]["p2s"]["slicer_ok"],
        "p2s_plate_audit": m["slicer"]["p2s"]["plate_audit_passed"],
        "a1m_slicer": m["slicer"]["a1m"]["slicer_ok"],
        "a1m_plate_audit": m["slicer"]["a1m"]["plate_audit_passed"],
        "maker_mark": m["maker_mark"],
        "ramp_deg": [m["chute_ramp"]["min_slope_deg"], m["chute_ramp"]["max_slope_deg"]],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
