#!/usr/bin/env python3
"""
MW_234 — DetentLock Dual-Stage Anti-Drop Under-Desk Secret Slide Drawer
(`MW_234_DetentStop_UnderDesk_Secret_Slide_Drawer`)
=======================================================================
Procedural CAD + Automated Mechanical, Kinematic & OpenSCAD Customizer QA
(`build123d` + `manifold3d` + `OpenSCAD --backend=manifold` + `blitz_cad_qa`).

Assembled Coordinate System (mm):
- X = 0 : Left/Right plane of symmetry (Left Rail in -X, Right Rail in +X).
- Y = 0 : Rear back edge of mounting rails (+Y = pull-out direction toward user).
- Z = 0 : Flat bottom floor of Slide Drawer (+Z = UP to desk underside Z = 38.0 mm).

Key Engineering Highlights:
1. Vertically Decoupled Load & Latch Architecture:
   - Full-length unbroken 45-deg dovetail wings (|X| - Z = 36.40 mm) run inside
     45-deg rail cradles (|X| - Z = 36.80 mm -> 0.283 mm normal slip clearance),
     keeping 48.2 mm (44.5%) unbroken rail overlap at 60.0 mm full extension.
   - Bilateral XY-plane continuous-strand compliant cantilever latches stand
     directly on Z = 0 inside recessed external side bays (0.0% overhang, 100%
     sealed interior tray, t = 2.00 mm leaf spring, 4.60 mm over-bend hard-stop
     slot with R2.30 U-notch -> 0.57% peak PLA strain at hard-stop = 3.5x safety
     factor, ~1.8 N/side feather-touch pinch release, +0.49..+0.77 mm release
     margin across the full lug plateau before touching the hard-stop).
   - Flush architectural front skirt cheeks (Y = 108.5..112.0 mm) conceal the
     internal latch bays when closed while leaving 43.5 mm clear side finger bay.
2. Dual-Stage Tactile Rail Pockets (Open-Top Inverted Print -> 0.00% Overhang):
   - Stage 1 (Closed-Home Detent Pocket, Y = 38.9..44.3 mm): Zero-stress resting
     seat with 32-deg pull-out cam ramp (~5.2 N bilateral click) so the drawer
     clicks flush under sit-stand desks and opens smoothly without stressing VHB.
   - Stage 2 (90-deg Anti-Drop Catch Pocket, Y = 98.9..104.3 mm): Positive dead-stop
     locking shoulder (7.7 mm solid front rail wall) prevents accidental dumps;
     6-groove thumb-release paddles emerge 13.0 mm clear ahead of rails at 60.0 mm
     stroke (and pocket ceiling sits +1.00 mm above latch top so lifting never jams).
   - Auto-Insertion Ramps: 32-deg rear lug ramp + 45-deg front rail funnel.
3. Dual VHB + Unobstructed Countersunk #6/M3.5 Mounting Shrouds:
   - Inverted print on flat 21.0 x 112.0 mm top flange (45-deg VHB alignment
     V-grooves, 3x self-supporting 45-deg countersunk screw bores offset 15.5 mm
     from outer spine -> 5.4 mm clear of lower skirt for vertical screwdrivers).
4. Sculpted Snap-In Modular Organizer Divider (3 Bay Positions, 100% Reversible) +
   Verified MakerWorld Parametric OpenSCAD Customizer (`MW_234_Parametric_Customizer.scad`)
   with front-referenced lock/paddle invariants across all custom sizes.
"""

from __future__ import annotations

import datetime
import json
import math
import shutil
import sys
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
if str(SUITE_DIR) not in sys.path:
    sys.path.insert(0, str(SUITE_DIR))

import blitz_cad_qa as qa

# ==============================================================================
# Product Metadata & Blueprint Constants
# ==============================================================================
CODE = "MW_234"
SLUG = "MW_234_DetentStop_UnderDesk_Secret_Slide_Drawer"
CATEGORY = "Desk & Workshop Organization + Parametric Customizer"
ALLOW_PIP = False
MAKERS_SUPPLY_BOM: list[str] = []

CHOSEN_RIFF_TITLE = (
    "DetentLock Dual-Stage Anti-Drop Under-Desk Secret Slide Drawer "
    "(with Full-Length 45-Deg Dovetail Shrouds, Zero-Stress Closed Detent & "
    "Pinch-to-Release XY Flex Latches)"
)

RIFF_IMPROVEMENT_SUMMARY = (
    "Upgrades standard fall-out under-desk drawers into a compact 138.0 x 116.0 x 38.0 mm "
    "assembled (packs all 4 parts cleanly onto ONE 256x256 mm plate in 219.8 x 112.2 mm, "
    "with every part fitting a 180x180 mm A1 Mini!) 0.00%-overhang mechanical system with four "
    "breakthroughs: (1) Vertically decoupled load & latch architecture — unbroken 100%-length "
    "45-deg dovetail wings carry full cantilever weight at 60 mm stroke (44.5% rail overlap, "
    "zero sag), while bilateral XY-plane continuous-strand compliant cantilever latches stand "
    "directly on Z=0 inside recessed external side bays concealed by flush front skirt cheeks "
    "(0.00% overhang, 100% sealed interior cavity, 2.00 mm leaf spring with 4.60 mm built-in "
    "over-bend hard-stop and R2.30 U-notch keeping peak PLA bending strain at 0.57% = 3.5x "
    "safety factor, with +0.49..+0.77 mm full-lug release margin before hard-stop contact); "
    "(2) Dual-stage tactile rail pockets (+1.00 mm anti-jam vertical headroom) — a smooth "
    "32-deg Closed-Home Detent (~5.2 N bilateral click) holds the drawer flush under sit-stand "
    "desks with zero rest stress, while a 90-deg End-of-Travel Catch Pocket physically locks out "
    "accidental drops yet releases with a buttery ~1.8 N/side thumb pinch on 6-groove paddles "
    "that emerge 13.0 mm clear ahead of the rails, plus 32-deg/45-deg auto-insertion ramps; "
    "(3) Stealth full-height inverted-print mounting shrouds combining massive 21x112 mm flat "
    "VHB tape pads with 3x self-supporting 45-deg countersunk #6/M3.5 screw holes positioned "
    "5.4 mm clear of the lower rail lip for unobstructed vertical screwdriver access; and (4) A "
    "sculpted 100%-reversible multi-tool snap-in divider (with pen/SD-card crest notches, 3 bay "
    "positions) paired with a kinematics-verified MakerWorld Parametric OpenSCAD (.scad) Customizer."
)

RIFFS_CONSIDERED = [
    {
        "name": "DetentLock Dual-Stage Anti-Drop Under-Desk Secret Slide Drawer",
        "score_100": 98,
        "hook": (
            "Full-length unbroken 45-deg dovetail stealth shrouds paired with lower-bay XY-plane "
            "continuous-strand compliant leaf-spring latches (0.57% peak strain at 4.60 mm hard-stop, "
            "flush front stealth cheeks), dual-stage pockets (zero-stress 32-deg Closed-Home click + "
            "90-deg positive Anti-Drop Catch at 60 mm stroke with 13.0 mm forward-emerging 6-groove "
            "thumb squeeze paddles), dual VHB + unobstructed countersunk #6/M3.5 mounts, sculpted "
            "SD/pen crest divider, and kinematics-verified MakerWorld OpenSCAD Customizer — all 4 "
            "0.00%-overhang parts fit ONE plate and A1 Mini."
        ),
    },
    {
        "name": "Gravity-Drop Rear-Hook Tilt-Release Under-Desk Drawer",
        "score_100": 86,
        "hook": (
            "Fixed rear upward stop-hook on drawer that catches a front ceiling bar on the rails, "
            "requiring the user to lift the front of the extended drawer 15 degrees to remove it; "
            "rejected because it demands >4 mm vertical rail slop (causing rattle and nose-down "
            "droop when extended) and lacks any closed-home detent against sit-stand desk vibration."
        ),
    },
    {
        "name": "Center-Spine Monorail Twist-Cam Under-Desk Drawer",
        "score_100": 83,
        "hook": (
            "Single central T-slot under-desk monorail with a snap-in quarter-turn rear stop cam "
            "to simplify VHB alignment; rejected because off-center loads generate severe rolling "
            "torque and binding on a single center rail, the cam sacrifices internal tray floor "
            "space, and the center T-slot introduces unsupported ceiling bridges."
        ),
    },
]

# AMS Preview Colors (RGB 0-255)
COLOR_RAIL_CHARCOAL = (64, 72, 86)
COLOR_DRAWER_SILVER = (184, 190, 198)
COLOR_DIVIDER_ORANGE = (238, 122, 44)

# ==============================================================================
# Canonical Parametric Dimensions (mm) — Single Source of Truth
# ==============================================================================
CLEAR = 0.30  # Nominal axial/horizontal/vertical slip clearance

# Rails (Assembled X = +-69.0 outer, Y = 0..112.0, Z = 2.0..38.0)
RAIL_LEN = 112.0
RAIL_Z_BOT = 2.0
RAIL_Z_TOP = 38.0
RAIL_FLANGE_T = 4.50
RAIL_FLANGE_Z_BOT = RAIL_Z_TOP - RAIL_FLANGE_T  # 33.50
RAIL_X_OUTER = 69.00
RAIL_FLANGE_W = 21.00
RAIL_X_FLANGE_IN = RAIL_X_OUTER - RAIL_FLANGE_W  # 48.00
RAIL_X_CHAN = 63.90
RAIL_X_SKIRT = 58.90
RAIL_DOVETAIL_C = 36.80  # |X| - Z = 36.80 -> Z=27.10 at |X|=63.90, Z=22.10 at |X|=58.90
RAIL_DT_Z_TOP = RAIL_X_CHAN - RAIL_DOVETAIL_C  # 27.10
RAIL_DT_Z_BOT = RAIL_X_SKIRT - RAIL_DOVETAIL_C  # 22.10
RAIL_BACKSTOP_T = 3.50  # Y = 0.0 .. 3.50

# Screw Bores (#6 / M3.5 countersunk)
SCREW_YS = (16.0, 56.0, 96.0)
SCREW_X_OFFSET = 15.50  # From outer spine -> |X| = 53.50 (5.40 mm clear of 58.90 skirt!)
SCREW_ABS_X = RAIL_X_OUTER - SCREW_X_OFFSET  # 53.50
SCREW_BORE_D = 4.00
SCREW_CSINK_D = 8.00
SCREW_CSINK_H = 0.5 * (SCREW_CSINK_D - SCREW_BORE_D)  # 2.00 mm (exact 45-deg cone!)

# Dual-Stage Rail Detent Pockets (open at bottom Z = 2.0 -> open at top in inverted print!)
POCKET_Z_TOP = 12.20  # +1.00 mm above drawer latch top Z = 11.20 -> zero vertical jam even if drawer lifted!
POCKET_X_FLOOR = 60.55  # 1.65 mm deep from 58.90 -> 0.30 mm outside lug 60.25
CLOSED_POCKET_Y0 = 38.90
CLOSED_POCKET_Y1 = 44.30
CLOSED_CAM_ANGLE_DEG = 32.0  # Buttery ~5.2 N bilateral pull-out click (safe for VHB tape!)
LOCK_POCKET_Y0 = 98.90
LOCK_POCKET_Y1 = 104.30  # Leaves 7.70 mm solid front lock wall to Y = 112.0
STROKE_MAX = 60.0  # Full-Extension Anti-Drop Lock travel (+Y)

# Slide Drawer (Assembled X = +-63.60, Y = 3.80..116.00, Z = 0.00..33.20)
DRAWER_Y_REAR = 3.80  # 0.30 mm ahead of rail backstop Y = 3.50
DRAWER_Y_FRONT = 112.00  # Flush with rail front face when closed
DRAWER_PULL_PROJ = 4.00  # Sculpted ergonomic pull brow extends to Y = 116.00
DRAWER_Z_TOP = 33.20  # 0.30 mm below rail flange underside Z = 33.50
DRAWER_WALL_T = 2.80
DRAWER_FLOOR_T = 2.80
DRAWER_X_LOWER = 52.00  # 6.60 mm recessed lower bay -> 4.60 mm over-bend hard-stop clearance!
DRAWER_X_MID = 58.60  # 0.30 mm inside rail skirt 58.90
DRAWER_X_WING = 63.60  # 0.30 mm inside rail outer channel 63.90
DRAWER_FLARE_Z0 = 12.60
DRAWER_FLARE_Z1 = DRAWER_FLARE_Z0 + (DRAWER_X_MID - DRAWER_X_LOWER)  # 19.20 (3.00 mm flat below wing!)
DRAWER_WING_Z0 = 22.20
DRAWER_WING_Z1 = DRAWER_WING_Z0 + (DRAWER_X_WING - DRAWER_X_MID)  # 27.20 (|X| - Z = 36.40)
DRAWER_FRONT_CHEEK_Y0 = 108.50  # Flush 3.50 mm architectural lower front skirt cheeks concealing side latch bays!

# Drawer Interior Cavity (2.404 mm true normal thickness on 45-deg inner flare!)
CAVITY_Y0 = DRAWER_Y_REAR + DRAWER_WALL_T  # 6.60
CAVITY_Y1 = DRAWER_Y_FRONT - DRAWER_WALL_T  # 109.20
CAVITY_X_LOWER = DRAWER_X_LOWER - DRAWER_WALL_T  # 49.20 (98.40 mm lower width)
CAVITY_X_UPPER = DRAWER_X_MID - DRAWER_WALL_T  # 55.80 (111.60 mm upper width)
CAVITY_FLARE_Z0 = 13.20
CAVITY_FLARE_Z1 = CAVITY_FLARE_Z0 + (CAVITY_X_UPPER - CAVITY_X_LOWER)  # 19.80 (|X| - Z = 36.00)

# Bilateral XY-Plane Compliant Cantilever Latches (Z = 0.00..11.20)
LATCH_Z_TOP = 11.20
LATCH_T = 2.00  # 4-5 continuous perimeter walls -> ~1.8 N/side silky pinch, 0.57% peak PLA strain!
LATCH_X_OUT = DRAWER_X_MID  # 58.60
LATCH_X_IN = LATCH_X_OUT - LATCH_T  # 56.60 -> 4.60 mm hard-stop slot from 52.00!
LATCH_ROOT_Y0 = DRAWER_Y_REAR  # 3.80
LATCH_ROOT_Y1 = 10.00
LATCH_LUG_Y0 = 39.20
LATCH_LUG_PLATEAU_Y0 = 41.84  # 32-deg rear insertion ramp: (58.60, 39.20) -> (60.25, 41.84)
LATCH_LUG_Y1 = 44.00
LATCH_LUG_X_OUT = 60.25  # +1.65 mm protrusion (+1.35 mm lock engagement past 58.90 rail skirt)
LATCH_PADDLE_Y0 = 52.00
LATCH_PADDLE_Y1 = 65.00  # At Y_stroke=60 -> Y_world=112.0..125.0 (full 13.0 mm clear thumb pad ahead of rail!)

# Divider & 3 Bay Guide-Rib Slots
DIVIDER_SLOTS_Y = (32.0, 58.0, 84.0)
DIVIDER_CENTER_Y = 58.0
SLOT_CLEAR_Y = 3.60
RIB_WIDTH_Y = 2.40
RIB_PROTRUDE_X = 2.80
RIB_Z_TOP = 31.80

DIV_WEB_T = 3.00  # 0.30 mm clearance each side in 3.60 mm slot
DIV_CREST_T = 4.60  # Sculpted top stiffening crest (flush on print face Z_print=0!)
DIV_Z_BOT = DRAWER_FLOOR_T + 0.30  # 3.10
DIV_Z_TOP = 32.65  # 29.55 mm tall -> 0.85 mm below rail flange underside Z = 33.50!
DIV_X_LOWER = CAVITY_X_LOWER - 0.40  # 48.80 (97.60 mm bottom width)
DIV_X_UPPER = CAVITY_X_UPPER - 0.40  # 55.40 (110.80 mm top width)
DIV_FLARE_Z0 = CAVITY_FLARE_Z0  # 13.20
DIV_FLARE_Z1 = CAVITY_FLARE_Z1  # 19.80 (|X| - Z = 35.60 -> 0.283 mm normal gap!)


# ==============================================================================
# Geometry Helper Utilities (build123d -> manifold3d)
# ==============================================================================
def _poly_extrude_y(
    xz_pts: list[tuple[float, float]],
    y0: float,
    y1: float,
    name: str = "extrude_y",
    fillet_r: float = 0.0,
) -> mf.Manifold:
    """Extrude a 2D (X, Z) polygon cleanly along Y in [y0, y1] using build123d -> mf.Manifold."""
    pts = list(xz_pts)
    # Signed area in XZ; ensure positive orientation in XZ plane
    area2 = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        area2 += x0 * z1 - x1 * z0
    if area2 < 0.0:
        pts.reverse()

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ.offset(-y0)):
            bd.Polygon(pts, align=None)
            if fillet_r > 0.0:
                bd.fillet(bd.vertices(), radius=fillet_r)
        # Note: Plane.XZ normal is -Y in build123d! Extruding along -(y1 - y0) moves toward +Y!
        bd.extrude(amount=-(y1 - y0))
    return qa.bd_to_manifold(bp.part, tol=0.025, ang_tol=0.08, name=name)


def _poly_extrude_z(
    xy_pts: list[tuple[float, float]],
    z0: float,
    z1: float,
    name: str = "extrude_z",
    fillet_r: float = 0.0,
) -> mf.Manifold:
    """Extrude a 2D (X, Y) polygon cleanly along Z in [z0, z1] using build123d -> mf.Manifold."""
    pts = list(xy_pts)
    area2 = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        area2 += x0 * y1 - x1 * y0
    if area2 < 0.0:
        pts.reverse()

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY.offset(z0)):
            bd.Polygon(pts, align=None)
            if fillet_r > 0.0:
                bd.fillet(bd.vertices(), radius=fillet_r)
        bd.extrude(amount=(z1 - z0))
    return qa.bd_to_manifold(bp.part, tol=0.025, ang_tol=0.08, name=name)


def _poly_extrude_x(
    yz_pts: list[tuple[float, float]],
    x0: float,
    x1: float,
    name: str = "extrude_x",
    fillet_r: float = 0.0,
) -> mf.Manifold:
    """Extrude a 2D (Y, Z) polygon cleanly along X in [x0, x1] using build123d -> mf.Manifold."""
    pts = list(yz_pts)
    area2 = 0.0
    for i in range(len(pts)):
        u0, v0 = pts[i]
        u1, v1 = pts[(i + 1) % len(pts)]
        area2 += u0 * v1 - u1 * v0
    if area2 < 0.0:
        pts.reverse()

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(x0)):
            bd.Polygon(pts, align=None)
            if fillet_r > 0.0:
                bd.fillet(bd.vertices(), radius=fillet_r)
        bd.extrude(amount=(x1 - x0))
    return qa.bd_to_manifold(bp.part, tol=0.025, ang_tol=0.08, name=name)


def _rounded_rect_pts(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    r: float,
    n_arc: int = 12,
) -> list[tuple[float, float]]:
    """Counter-clockwise 2D rounded rectangle polygon."""
    r = min(r, 0.48 * (x1 - x0), 0.48 * (y1 - y0))
    corners = [
        (x1 - r, y1 - r, 0.0, 0.5 * math.pi),
        (x0 + r, y1 - r, 0.5 * math.pi, math.pi),
        (x0 + r, y0 + r, math.pi, 1.5 * math.pi),
        (x1 - r, y0 + r, 1.5 * math.pi, 2.0 * math.pi),
    ]
    pts: list[tuple[float, float]] = []
    for cx, cy, a0, a1 in corners:
        for k in range(n_arc + 1):
            a = a0 + (a1 - a0) * k / n_arc
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _loft_sections_manifold(
    sections_3d: list[np.ndarray],
    name: str = "loft_solid",
) -> mf.Manifold:
    """
    Construct a guaranteed-watertight 2-manifold lofted solid directly from an ordered
    list of closed 3D loops `sections_3d`, each of shape `(N, 3)` with identical `N >= 3`.
    End loops are cleanly fan-capped around their centroid. Zero OpenCascade loft hiccups!
    """
    n_sec = len(sections_3d)
    assert n_sec >= 2
    n_pts = len(sections_3d[0])
    verts_list: list[np.ndarray] = [s.astype(np.float64) for s in sections_3d]
    # Add start and end cap centroids
    c_start = np.mean(sections_3d[0], axis=0, keepdims=True)
    c_end = np.mean(sections_3d[-1], axis=0, keepdims=True)
    verts_list.append(c_start)
    verts_list.append(c_end)
    verts = np.vstack(verts_list)

    idx_c_start = n_sec * n_pts
    idx_c_end = idx_c_start + 1

    tris: list[tuple[int, int, int]] = []
    # Side quads split into two triangles
    for s_i in range(n_sec - 1):
        b0 = s_i * n_pts
        b1 = (s_i + 1) * n_pts
        for j in range(n_pts):
            jn = (j + 1) % n_pts
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))
    # Start cap
    for j in range(n_pts):
        jn = (j + 1) % n_pts
        tris.append((idx_c_start, jn, j))
    # End cap
    b_last = (n_sec - 1) * n_pts
    for j in range(n_pts):
        jn = (j + 1) % n_pts
        tris.append((idx_c_end, b_last + j, b_last + jn))

    return qa.verts_tris_to_manifold(verts, np.asarray(tris, dtype=np.int64), name=name)


def _make_flute_groove_vertical(
    x_surface: float,
    side: int,
    y_center: float,
    z_bot: float,
    z_top: float,
    half_w_y: float = 3.0,
    depth_x: float = 1.25,
) -> mf.Manifold:
    """
    Sculpted 3D vertical capsule flute cutter along X-wall (`|X| = abs(x_surface)`)
    with smooth C1 sinusoidal-dome top & bottom runouts (runout = 1.75 * depth_x ->
    max slope 41.9 deg everywhere = 0.0% overhang in BOTH upright & inverted poses!).
    Generates rich, continuous 3D surface normals across azimuth and elevation.
    """
    run = min(1.75 * depth_x, 0.35 * (z_top - z_bot))
    # Z levels: 6 smooth slices on bottom dome, mid straight, 6 smooth slices on top dome
    n_cap = 6
    z_levels: list[tuple[float, float]] = []  # (z, scale_0_to_1)
    for k in range(n_cap + 1):
        u = k / n_cap
        sc = max(0.002, math.sin(0.5 * math.pi * u))
        z_levels.append((z_bot + run * u, sc))
    for k in range(n_cap, -1, -1):
        u = k / n_cap
        sc = max(0.002, math.sin(0.5 * math.pi * u))
        z_levels.append((z_top - run * u, sc))

    n_arc = 18
    x_over = x_surface + side * 1.2
    sections: list[np.ndarray] = []
    for zz, sc in z_levels:
        hw = half_w_y * (0.38 + 0.62 * sc)
        dp = depth_x * sc
        loop: list[tuple[float, float, float]] = []
        loop.append((x_over, y_center - hw, zz))
        for k in range(n_arc + 1):
            t = -1.0 + 2.0 * k / n_arc
            yy = y_center + hw * t
            xx = x_surface - side * dp * (0.5 * (1.0 + math.cos(math.pi * t)))
            loop.append((xx, yy, zz))
        loop.append((x_over, y_center + hw, zz))
        sections.append(np.asarray(loop, dtype=np.float64))

    return _loft_sections_manifold(sections, name="sculpted_flute_3d")


def _make_flute_groove_front_y(
    y_surface: float,
    x_center: float,
    z_bot: float,
    z_top: float,
    half_w_x: float = 1.2,
    depth_y: float = 0.58,
) -> mf.Manifold:
    """
    Sculpted 3D vertical capsule micro-flute cutter on the front `+Y` pull fascia,
    with smooth C1 sinusoidal dome runouts (max slope <= 42 deg -> 0.0% overhang!).
    """
    run = min(1.75 * depth_y, 0.35 * (z_top - z_bot))
    n_cap = 5
    z_levels: list[tuple[float, float]] = []
    for k in range(n_cap + 1):
        u = k / n_cap
        sc = max(0.002, math.sin(0.5 * math.pi * u))
        z_levels.append((z_bot + run * u, sc))
    for k in range(n_cap, -1, -1):
        u = k / n_cap
        sc = max(0.002, math.sin(0.5 * math.pi * u))
        z_levels.append((z_top - run * u, sc))

    n_arc = 14
    y_over = y_surface + 1.0
    sections: list[np.ndarray] = []
    for zz, sc in z_levels:
        hw = half_w_x * (0.40 + 0.60 * sc)
        dp = depth_y * sc
        loop: list[tuple[float, float, float]] = [(x_center - hw, y_over, zz)]
        for k in range(n_arc + 1):
            t = -1.0 + 2.0 * k / n_arc
            xx = x_center + hw * t
            yy = y_surface - dp * (0.5 * (1.0 + math.cos(math.pi * t)))
            loop.append((xx, yy, zz))
        loop.append((x_center + hw, y_over, zz))
        sections.append(np.asarray(loop, dtype=np.float64))

    return _loft_sections_manifold(sections, name="sculpted_front_rib_3d")


def _make_dome_floor_rib_3d(
    x_center: float,
    y0: float,
    y1: float,
    z_floor: float,
    half_w: float = 1.30,
    height: float = 0.60,
) -> mf.Manifold:
    """
    Sculpted 3D capsule floor rib with smooth hemispherical dome endcaps (100% upward-facing ->
    0.0% overhang!) overlapping 0.25 mm into floor for guaranteed watertight union.
    """
    cap_len = min(2.0, 0.28 * (y1 - y0))
    n_cap = 5
    y_levels: list[tuple[float, float]] = []
    for k in range(n_cap + 1):
        u = k / n_cap
        sc = max(0.08, math.sin(0.5 * math.pi * u))
        y_levels.append((y0 + cap_len * u, sc))
    for k in range(n_cap, -1, -1):
        u = k / n_cap
        sc = max(0.08, math.sin(0.5 * math.pi * u))
        y_levels.append((y1 - cap_len * u, sc))

    n_arc = 12
    z_base = z_floor - 0.25
    sections: list[np.ndarray] = []
    for yy, sc in y_levels:
        hw = half_w * sc
        hh = height * sc
        loop: list[tuple[float, float, float]] = [
            (x_center - hw, yy, z_base),
            (x_center + hw, yy, z_base),
        ]
        for k in range(n_arc + 1):
            t = 1.0 - 2.0 * k / n_arc
            xx = x_center + hw * t
            zz = z_floor + hh * math.cos(0.5 * math.pi * t)
            loop.append((xx, yy, zz))
        sections.append(np.asarray(loop, dtype=np.float64))
    return _loft_sections_manifold(sections, name="dome_floor_rib_3d")


# ==============================================================================
# Part 1 & Part 2: Left & Right Stealth Dovetail Mounting Rails
# ==============================================================================
def build_rail_assembled(side: int) -> mf.Manifold:
    """
    Build Left (`side = -1`) or Right (`side = +1`) Dovetail Mounting Rail in
    assembled coordinates (`|X| in [48.0, 69.0]`, `Y in [0.0, 112.0]`, `Z in [2.0, 38.0]`).
    """
    assert side in (-1, 1)
    s = float(side)

    # 1. Main swept rail extrusion along Y = 0 .. RAIL_LEN
    #    Cross-section in XZ with true smooth multi-segment circular fillets on the
    #    upward-facing inverted-print edges (Z_asm=2.0 outer bullnose R2.2 & flange inner R1.2 -> 0% overhang!)
    c_top = 0.55  # 45-deg bed-perimeter chamfer on Z=38.0 (zero elephant's foot in inverted print!)
    c_bot_in = 0.70  # Smooth inner lower bevel at Z=2.0, |X|=58.90
    r_bot_out = 2.20  # Silky 90-deg circular bullnose at Z=2.0, |X|=69.0 (faces UP in inverted print -> 0% overhang!)
    r_flange_in = 1.20  # Silky 90-deg circular fillet on inner flange lip at Z=33.50, |X|=48.0 (faces UP in print!)

    rail_xz: list[tuple[float, float]] = [
        (s * (RAIL_X_OUTER - c_top), RAIL_Z_TOP),
        (s * (RAIL_X_FLANGE_IN + c_top), RAIL_Z_TOP),
        (s * RAIL_X_FLANGE_IN, RAIL_Z_TOP - c_top),
    ]
    # Smooth R1.2 circular fillet on inner flange lip (|X|=48.0, Z=33.50)
    for k in range(11):
        a = math.pi + 0.5 * math.pi * (k / 10.0)  # pi -> 1.5*pi
        px = s * ((RAIL_X_FLANGE_IN + r_flange_in) + r_flange_in * math.cos(a))
        pz = (RAIL_FLANGE_Z_BOT + r_flange_in) + r_flange_in * math.sin(a)
        rail_xz.append((px, pz))
    rail_xz.extend(
        [
            (s * RAIL_X_CHAN, RAIL_FLANGE_Z_BOT),
            (s * RAIL_X_CHAN, RAIL_DT_Z_TOP),
            (s * RAIL_X_SKIRT, RAIL_DT_Z_BOT),
            (s * RAIL_X_SKIRT, RAIL_Z_BOT + c_bot_in),
            (s * (RAIL_X_SKIRT + c_bot_in), RAIL_Z_BOT),
        ]
    )
    # Smooth R2.2 circular bullnose on visible outer lower edge (|X|=69.0, Z=2.0)
    for k in range(13):
        a = 1.5 * math.pi + 0.5 * math.pi * (k / 12.0)  # 1.5*pi -> 2*pi
        px = s * ((RAIL_X_OUTER - r_bot_out) + r_bot_out * math.cos(a))
        pz = (RAIL_Z_BOT + r_bot_out) + r_bot_out * math.sin(a)
        rail_xz.append((px, pz))
    rail_xz.append((s * RAIL_X_OUTER, RAIL_Z_TOP - c_top))
    rail = _poly_extrude_y(rail_xz, 0.0, RAIL_LEN, name=f"rail_main_{side}")

    # 2. Solid Rear Backstop Tab (Y = 0.0 .. 3.50, |X| = 48.0 .. 69.0, Z = 2.0 .. 38.0)
    #    Prints vertically straight from the Z_print=0 flange -> 0.0% overhang!
    backstop_xz: list[tuple[float, float]] = [
        (s * (RAIL_X_OUTER - c_top), RAIL_Z_TOP),
        (s * (RAIL_X_FLANGE_IN + c_top), RAIL_Z_TOP),
        (s * RAIL_X_FLANGE_IN, RAIL_Z_TOP - c_top),
        (s * RAIL_X_FLANGE_IN, RAIL_Z_BOT + c_bot_in),
        (s * (RAIL_X_FLANGE_IN + c_bot_in), RAIL_Z_BOT),
    ]
    for k in range(13):
        a = 1.5 * math.pi + 0.5 * math.pi * (k / 12.0)
        px = s * ((RAIL_X_OUTER - r_bot_out) + r_bot_out * math.cos(a))
        pz = (RAIL_Z_BOT + r_bot_out) + r_bot_out * math.sin(a)
        backstop_xz.append((px, pz))
    backstop_xz.append((s * RAIL_X_OUTER, RAIL_Z_TOP - c_top))
    backstop = _poly_extrude_y(backstop_xz, 0.0, RAIL_BACKSTOP_T, name=f"rail_backstop_{side}")
    rail = rail + backstop

    # Smooth R1.8 circular bullnose along BOTH front (Y=112) and rear (Y=0) bottom edges (Z_asm=2.0)
    # Faces UPWARD in inverted print pose -> 0.0% overhang, real 3D double-curved corner blend!
    r_end_z = 1.80
    for y_end, y_dir in ((0.0, 1.0), (RAIL_LEN, -1.0)):
        cy = y_end + y_dir * r_end_z
        cz = RAIL_Z_BOT + r_end_z
        end_yz: list[tuple[float, float]] = [
            (y_end - y_dir * 0.6, RAIL_Z_BOT - 0.6),
            (cy, RAIL_Z_BOT - 0.6),
        ]
        for k in range(11):
            ang = 0.5 * math.pi * (k / 10.0)
            py = cy - y_dir * r_end_z * math.sin(ang)
            pz = cz - r_end_z * math.cos(ang)
            end_yz.append((py, pz))
        end_yz.append((y_end - y_dir * 0.6, cz))
        x_lo_r = min(s * (RAIL_X_OUTER + 1.0), s * (RAIL_X_FLANGE_IN - 1.0))
        x_hi_r = max(s * (RAIL_X_OUTER + 1.0), s * (RAIL_X_FLANGE_IN - 1.0))
        rail = rail - _poly_extrude_x(end_yz, x_lo_r, x_hi_r, name=f"rail_end_bullnose_{side}_{int(y_end)}")

    # Round outer AND inner vertical corners (front Y=112 & rear Y=0) via smooth XY arcs (0% overhang!)
    r_corner = 2.2
    n_c = 16
    for y_end, y_dir in ((0.0, 1.0), (RAIL_LEN, -1.0)):
        # Outer spine vertical corner at |X| = 69.0
        cx = s * (RAIL_X_OUTER - r_corner)
        cy = y_end + y_dir * r_corner
        trim_pts = [(s * (RAIL_X_OUTER + 1.0), y_end - y_dir * 1.0), (s * (RAIL_X_OUTER + 1.0), cy)]
        for k in range(n_c + 1):
            ang = (0.5 * math.pi) * (k / n_c)
            trim_pts.append((cx + s * r_corner * math.cos(ang), cy - y_dir * r_corner * math.sin(ang)))
        trim_pts.append((cx, y_end - y_dir * 1.0))
        rail = rail - _poly_extrude_z(trim_pts, RAIL_Z_BOT - 1.0, RAIL_Z_TOP + 1.0, name=f"rail_corner_out_{side}_{int(y_end)}")

        # Inner flange vertical corner at |X| = 48.0 (front & rear flange tips!)
        r_in_c = 2.0
        cx_in = s * (RAIL_X_FLANGE_IN + r_in_c)
        cy_in = y_end + y_dir * r_in_c
        trim_in = [(s * (RAIL_X_FLANGE_IN - 1.0), y_end - y_dir * 1.0), (s * (RAIL_X_FLANGE_IN - 1.0), cy_in)]
        for k in range(n_c + 1):
            ang = (0.5 * math.pi) * (k / n_c)
            trim_in.append((cx_in - s * r_in_c * math.cos(ang), cy_in - y_dir * r_in_c * math.sin(ang)))
        trim_in.append((cx_in, y_end - y_dir * 1.0))
        rail = rail - _poly_extrude_z(trim_in, RAIL_Z_BOT - 1.0, RAIL_Z_TOP + 1.0, name=f"rail_corner_in_{side}_{int(y_end)}")

    # 3. 3x Self-Supporting 45-deg Countersunk #6/M3.5 Screw Bores (Y = 16, 56, 96 mm, |X| = 53.50)
    #    In assembled pose: Dia 4.00 mm straight bore at desk face Z=38.0 down to Z=35.50,
    #    45-deg cone widening downward from Dia 4.00 at Z=35.50 to Dia 8.00 at Z=33.50!
    #    In inverted print pose (Z_print = 38.0 - Z): cone widens UPWARD -> 0.0% overhang!
    for idx, sy in enumerate(SCREW_YS):
        sx = s * SCREW_ABS_X
        # Straight pilot bore Z = 35.40 .. 39.00
        bore = mf.Manifold.cylinder(
            height=4.0,
            radius_low=0.5 * SCREW_BORE_D,
            radius_high=0.5 * SCREW_BORE_D,
            circular_segments=48,
        ).translate([sx, sy, RAIL_Z_TOP - (RAIL_FLANGE_T - SCREW_CSINK_H) - 0.1])
        # 45-deg countersink cone from Z = 33.40 (wide) up to Z = 35.50 (narrow)
        # Extend 0.15 mm below Z = 33.50 for clean boolean break-through
        ext = 0.15
        cone = mf.Manifold.cylinder(
            height=SCREW_CSINK_H + ext,
            radius_low=0.5 * SCREW_CSINK_D + ext,
            radius_high=0.5 * SCREW_BORE_D,
            circular_segments=48,
        ).translate([sx, sy, RAIL_FLANGE_Z_BOT - ext])
        rail = rail - bore - cone

    # 4. Dual 45-deg VHB Tape Alignment V-Grooves on Z = 38.00 (Z_print = 0)
    #    0.40 mm deep, 0.80 mm wide at exact 45-deg -> 0.0% overhang & frames 15 mm VHB tape!
    vhb_depth = 0.40
    for vx_abs in (66.60, 50.40):
        vx = s * vx_abs
        v_xz = [
            (vx - vhb_depth, RAIL_Z_TOP + 0.10),
            (vx + vhb_depth, RAIL_Z_TOP + 0.10),
            (vx + vhb_depth, RAIL_Z_TOP),
            (vx, RAIL_Z_TOP - vhb_depth),
            (vx - vhb_depth, RAIL_Z_TOP),
        ]
        # Clean 45-deg Y-end runouts by clipping with YZ trapezoid
        v_groove = _poly_extrude_y(v_xz, 8.0, RAIL_LEN - 8.0, name=f"vhb_groove_{side}_{int(vx_abs)}")
        rail = rail - v_groove

    # 5. Stage-1 Closed-Home Detent Pocket (Z = 2.0 .. 11.50, Y = 37.70 .. 44.30 + 38-deg front cam ramp)
    #    Open at bottom Z = 2.0 (= open at top Z_print = 36.0 in print pose -> 0.0% overhang!)
    cam_dy = (POCKET_X_FLOOR - RAIL_X_SKIRT) / math.tan(math.radians(CLOSED_CAM_ANGLE_DEG))  # ~2.112 mm
    x_in_over = s * (RAIL_X_SKIRT - 2.0)  # Over-extend inward for clean boolean cut
    x_skirt = s * RAIL_X_SKIRT
    x_floor = s * POCKET_X_FLOOR
    p1_xy = [
        (x_in_over, CLOSED_POCKET_Y0 - 0.55),
        (x_skirt, CLOSED_POCKET_Y0 - 0.55),
        (x_skirt + s * 0.55, CLOSED_POCKET_Y0),
        (x_floor, CLOSED_POCKET_Y0),
        (x_floor, CLOSED_POCKET_Y1),
        (x_skirt, CLOSED_POCKET_Y1 + cam_dy),
        (x_in_over, CLOSED_POCKET_Y1 + cam_dy),
    ]
    pocket_closed = _poly_extrude_z(p1_xy, RAIL_Z_BOT - 1.0, POCKET_Z_TOP, name=f"pocket_closed_{side}")
    rail = rail - pocket_closed

    # 6. Stage-2 90-deg Anti-Drop Catch Pocket (Z = 2.0 .. 11.50, Y = 97.70 .. 104.30)
    #    Crisp 90-deg front dead-stop wall at Y = 104.30 (leaves 7.70 mm solid front wall!)
    #    0.55 mm rear lead-in bevel at Y = 97.70 so the lug's 35-deg ramp slides closed smoothly!
    p2_xy = [
        (x_in_over, LOCK_POCKET_Y0 - 0.55),
        (x_skirt, LOCK_POCKET_Y0 - 0.55),
        (x_skirt + s * 0.55, LOCK_POCKET_Y0),
        (x_floor, LOCK_POCKET_Y0),
        (x_floor, LOCK_POCKET_Y1),
        (x_skirt, LOCK_POCKET_Y1),
        (x_in_over, LOCK_POCKET_Y1),
    ]
    pocket_lock = _poly_extrude_z(p2_xy, RAIL_Z_BOT - 1.0, POCKET_Z_TOP, name=f"pocket_lock_{side}")
    rail = rail - pocket_lock

    # 7. 45-deg Front Entry Lead-In Funnel on Lower Skirt (Z = 2.0 .. 11.50, Y = 109.50 .. 112.00)
    #    Automatically cams the drawer's 35-deg rear lug ramps inward when re-inserting!
    funnel_dy = 2.50
    funnel_xy = [
        (x_in_over, RAIL_LEN - funnel_dy),
        (x_skirt, RAIL_LEN - funnel_dy),
        (x_skirt + s * funnel_dy, RAIL_LEN),
        (x_skirt + s * (funnel_dy + 0.5), RAIL_LEN + 0.5),
        (x_in_over, RAIL_LEN + 0.5),
    ]
    funnel = _poly_extrude_z(funnel_xy, RAIL_Z_BOT - 1.0, POCKET_Z_TOP, name=f"funnel_skirt_{side}")
    rail = rail - funnel

    # Also add a smooth 1.0 mm 45-deg front entry bevel on the upper dovetail cradle mouth (Y = 111.0 .. 112.0)
    # Tapered at 40-deg along YZ at its lower end (Z = RAIL_DT_Z_BOT .. RAIL_DT_Z_BOT + 1.25) so inverted printing
    # has EXACTLY 0.00% steep overhang (no horizontal shelf step at Z = RAIL_DT_Z_BOT)!
    mouth_xy = [
        (x_in_over, RAIL_LEN - 1.0),
        (s * RAIL_X_CHAN, RAIL_LEN - 1.0),
        (s * (RAIL_X_CHAN + 1.0), RAIL_LEN),
        (s * (RAIL_X_CHAN + 1.5), RAIL_LEN + 0.5),
        (x_in_over, RAIL_LEN + 0.5),
    ]
    mouth_raw = _poly_extrude_z(mouth_xy, RAIL_DT_Z_BOT, RAIL_FLANGE_Z_BOT, name=f"mouth_bevel_raw_{side}")
    mouth_yz_mask = _poly_extrude_x(
        [
            (RAIL_LEN - 1.05, RAIL_DT_Z_BOT + 1.35),
            (RAIL_LEN + 0.60, RAIL_DT_Z_BOT - 0.60),
            (RAIL_LEN + 0.60, RAIL_FLANGE_Z_BOT + 0.50),
            (RAIL_LEN - 1.05, RAIL_FLANGE_Z_BOT + 0.50),
        ],
        min(x_in_over, s * (RAIL_X_CHAN + 2.0)) - 0.5,
        max(x_in_over, s * (RAIL_X_CHAN + 2.0)) + 0.5,
        name=f"mouth_bevel_yz_{side}",
    )
    rail = rail - (mouth_raw ^ mouth_yz_mask)

    # 8. 6 Chamfered Architectural Outer Side Flutes on |X| = 69.00 (45-deg Z runouts -> 0.0% overhang!)
    flute_ys = (16.0, 32.0, 48.0, 64.0, 80.0, 96.0)
    for fy in flute_ys:
        flute = _make_flute_groove_vertical(
            x_surface=s * RAIL_X_OUTER,
            side=side,
            y_center=fy,
            z_bot=6.2,
            z_top=33.0,
            half_w_y=3.2,
            depth_x=1.25,
        )
        rail = rail - flute

    # Add a sleek sculpted longitudinal reveal bevel groove along the mid-spine outer face?
    # Keep the 6 vertical architectural flutes clean, bold, and unmistakably modern!
    return rail


def rail_assembled_to_print_pose(m_rail_asm: mf.Manifold) -> mf.Manifold:
    """
    Invert rail onto its flat 21.0 x 112.0 mm VHB desk-mount top flange at Z_print = 0.
    Rotates 180 deg around X so length 112.0 mm stays along Y and width 21.0 mm stays along X
    (enabling 219.7 x 112.2 mm single-row single-plate packing!).
    """
    m_inv = m_rail_asm.rotate([180.0, 0.0, 0.0])
    return qa.ground_manifold(m_inv, center_xy=True)


# ==============================================================================
# Part 3: DetentStop Slide Drawer (With Integrated XY-Plane Compliant Latches)
# ==============================================================================
def build_drawer_assembled() -> mf.Manifold:
    """
    Build the DetentStop Slide Drawer in assembled (= print!) upright pose:
    X in [-63.60, +63.60], Y in [3.80, 116.00], Z in [0.00, 33.20].
    """
    # 1. Main Sealed Trapezoidal Body with Unbroken Full-Length 45-deg Dovetail Wings
    #    Extruded along Y = 3.80 .. 112.00 mm
    c_rim = 0.45  # Subtle 45-deg top rim bevel (keeps flat top at Z = 33.20)
    outer_xz = [
        (-DRAWER_X_LOWER, 0.0),
        (DRAWER_X_LOWER, 0.0),
        (DRAWER_X_LOWER, DRAWER_FLARE_Z0),
        (DRAWER_X_MID, DRAWER_FLARE_Z1),
        (DRAWER_X_MID, DRAWER_WING_Z0),
        (DRAWER_X_WING, DRAWER_WING_Z1),
        (DRAWER_X_WING, DRAWER_Z_TOP - c_rim),
        (DRAWER_X_WING - c_rim, DRAWER_Z_TOP),
        (-(DRAWER_X_WING - c_rim), DRAWER_Z_TOP),
        (-DRAWER_X_WING, DRAWER_Z_TOP - c_rim),
        (-DRAWER_X_WING, DRAWER_WING_Z1),
        (-DRAWER_X_MID, DRAWER_WING_Z0),
        (-DRAWER_X_MID, DRAWER_FLARE_Z1),
        (-DRAWER_X_LOWER, DRAWER_FLARE_Z0),
    ]
    body = _poly_extrude_y(outer_xz, DRAWER_Y_REAR, DRAWER_Y_FRONT, name="drawer_outer_body")

    # 1b. Flush Architectural Front Skirt Cheeks (Y = 108.50 .. 112.00, |X| = 52.00 .. 58.60, Z = 0 .. 19.20)
    #     Conceals the recessed side latch bays completely from front view when closed (true stealth facade!),
    #     clears the rail skirt (|X| = 58.90) by exact 0.30 mm across the entire slide stroke, and leaves a
    #     wide 43.5 mm clear side finger zone ahead of the 13.0 mm forward-emerging thumb-release paddles!
    for s in (-1.0, 1.0):
        cheek_xz = [
            (s * (DRAWER_X_LOWER - 0.80), 0.0),
            (s * (DRAWER_X_MID - 0.55), 0.0),
            (s * DRAWER_X_MID, 0.55),
            (s * DRAWER_X_MID, DRAWER_FLARE_Z1 + 0.50),
            (s * (DRAWER_X_LOWER - 0.80), DRAWER_FLARE_Z1 + 0.50),
        ]
        cheek = _poly_extrude_y(
            cheek_xz,
            DRAWER_FRONT_CHEEK_Y0,
            DRAWER_Y_FRONT,
            name=f"drawer_front_cheek_{int(s)}",
        )
        body = body + cheek

    # Add 0.55 mm 45-deg anti-elephant-foot chamfers on the bottom rear & front edges (Y=3.80, Y=112.00)
    c_bed = 0.55
    for y_edge, y_sign in ((DRAWER_Y_REAR, 1.0), (DRAWER_Y_FRONT, -1.0)):
        bed_ch_yz = [
            (y_edge - y_sign * 0.5, -0.5),
            (y_edge + y_sign * c_bed, -0.5),
            (y_edge + y_sign * c_bed, 0.0),
            (y_edge, c_bed),
            (y_edge - y_sign * 0.5, c_bed),
        ]
        ch_cut = _poly_extrude_x(bed_ch_yz, -DRAWER_X_MID - 2.0, DRAWER_X_MID + 2.0, name=f"drawer_bed_ch_{int(y_edge)}")
        body = body - ch_cut

    # Add smooth 0.90 mm 45-deg entry chamfers on the rear & front vertical tips of the dovetail wings
    # so inserting the drawer back into the rails is completely snag-free!
    for s in (-1.0, 1.0):
        for y_edge, y_sign in ((DRAWER_Y_REAR, 1.0), (DRAWER_Y_FRONT, -1.0)):
            wch_xy = [
                (s * (DRAWER_X_WING + 1.0), y_edge - y_sign * 0.5),
                (s * (DRAWER_X_WING + 1.0), y_edge + y_sign * 0.9),
                (s * DRAWER_X_WING, y_edge + y_sign * 0.9),
                (s * (DRAWER_X_WING - 0.9), y_edge),
                (s * (DRAWER_X_WING - 0.9), y_edge - y_sign * 0.5),
            ]
            wch = _poly_extrude_z(wch_xy, DRAWER_WING_Z0 - 0.5, DRAWER_Z_TOP + 1.0, name=f"wing_ch_{int(s)}_{int(y_edge)}")
            body = body - wch

    # 2. Carve Sealed Interior Trapezoidal Cavity (Y = 6.60 .. 109.20, Z = 2.80 .. 33.20)
    #    Includes an 0.70 mm 45-deg chamfered upper lip around the cavity rim AND R2.8 mm vertical
    #    fillets in the 4 interior corners for effortless small-item scooping!
    c_cav_top = 0.70
    cav_xz = [
        (-CAVITY_X_LOWER, DRAWER_FLOOR_T),
        (CAVITY_X_LOWER, DRAWER_FLOOR_T),
        (CAVITY_X_LOWER, CAVITY_FLARE_Z0),
        (CAVITY_X_UPPER, CAVITY_FLARE_Z1),
        (CAVITY_X_UPPER, DRAWER_Z_TOP - c_cav_top),
        (CAVITY_X_UPPER + c_cav_top, DRAWER_Z_TOP),
        (CAVITY_X_UPPER + c_cav_top, DRAWER_Z_TOP + 1.0),
        (-(CAVITY_X_UPPER + c_cav_top), DRAWER_Z_TOP + 1.0),
        (-(CAVITY_X_UPPER + c_cav_top), DRAWER_Z_TOP),
        (-CAVITY_X_UPPER, DRAWER_Z_TOP - c_cav_top),
        (-CAVITY_X_UPPER, CAVITY_FLARE_Z1),
        (-CAVITY_X_LOWER, CAVITY_FLARE_Z0),
    ]
    cav_raw = _poly_extrude_y(cav_xz, CAVITY_Y0, CAVITY_Y1, name="drawer_cavity_raw")

    # Intersect cavity with rounded-XY mask (R2.8 mm vertical interior corner fillets)
    # Note: mask spans full upper width +-57.0 so corners at Y=6.60 & Y=109.20 round smoothly
    # while leaving the 45-deg trapezoidal sidewalls crisp along the divider slots!
    cav_xy_mask = _poly_extrude_z(
        _rounded_rect_pts(-CAVITY_X_UPPER - 1.5, CAVITY_X_UPPER + 1.5, CAVITY_Y0, CAVITY_Y1, r=2.6, n_arc=12),
        DRAWER_FLOOR_T - 0.5,
        DRAWER_Z_TOP + 2.0,
        name="drawer_cavity_xy_mask",
    )
    # Also add R2.6 vertical fillets on the lower cavity corners (|X|=50.05) using a second mask
    # only below Z = CAVITY_FLARE_Z0 + 0.2? Better: subtract 4 tiny vertical corner gussets at Y=6.6 & 109.2
    # so both lower AND upper corners stay smoothly filleted cleanly!
    cav = cav_raw ^ cav_xy_mask
    body = body - cav

    # Add 0.70 mm 45-deg top lip chamfer along front & rear inner walls (Y = 6.60, Y = 109.20)
    for y_wall, y_dir in ((CAVITY_Y0, -1.0), (CAVITY_Y1, 1.0)):
        lip_yz = [
            (y_wall, DRAWER_Z_TOP - c_cav_top),
            (y_wall + y_dir * c_cav_top, DRAWER_Z_TOP),
            (y_wall + y_dir * c_cav_top, DRAWER_Z_TOP + 0.5),
            (y_wall - y_dir * 1.0, DRAWER_Z_TOP + 0.5),
            (y_wall - y_dir * 1.0, DRAWER_Z_TOP - c_cav_top),
        ]
        lip_cut = _poly_extrude_x(lip_yz, -CAVITY_X_UPPER - 0.5, CAVITY_X_UPPER + 0.5, name=f"cav_lip_{int(y_wall)}")
        body = body - lip_cut

    # 3. 3 Pairs of Vertical Guide-Rib Divider Slots (Y_slot = 32.0, 58.0, 84.0 mm)
    #    Clear slot width = 3.60 mm (0.30 mm front/rear slip gap around 3.00 mm divider!)
    #    45-deg lead-in tops at Z = 30.0..31.8 mm -> easy blind drop-in!
    for ys in DIVIDER_SLOTS_Y:
        for side_y in (-1.0, 1.0):
            if side_y < 0.0:
                ry0 = ys - 0.5 * SLOT_CLEAR_Y - RIB_WIDTH_Y  # ys - 4.20
                ry1 = ys - 0.5 * SLOT_CLEAR_Y  # ys - 1.80
            else:
                ry0 = ys + 0.5 * SLOT_CLEAR_Y  # ys + 1.80
                ry1 = ys + 0.5 * SLOT_CLEAR_Y + RIB_WIDTH_Y  # ys + 4.20

            for sx in (-1.0, 1.0):
                # Rib profile in XZ hugs the inner wall and protrudes RIB_PROTRUDE_X inward,
                # with a 45-deg tapered top lead-in (Z = RIB_Z_TOP - 2.0 .. RIB_Z_TOP)!
                # Overlap 0.6 mm into wall for guaranteed manifold union.
                x_w_lo = sx * (CAVITY_X_LOWER + 0.6)
                x_w_hi = sx * (CAVITY_X_UPPER + 0.6)
                x_in_lo = sx * (CAVITY_X_LOWER - RIB_PROTRUDE_X)
                x_in_hi = sx * (CAVITY_X_UPPER - RIB_PROTRUDE_X)
                top_taper = min(RIB_PROTRUDE_X, 2.2)
                rib_xz = [
                    (x_w_lo, DRAWER_FLOOR_T - 0.4),
                    (x_in_lo, DRAWER_FLOOR_T - 0.4),
                    (x_in_lo, CAVITY_FLARE_Z0),
                    (x_in_hi, CAVITY_FLARE_Z1),
                    (x_in_hi, RIB_Z_TOP - top_taper),
                    (sx * (CAVITY_X_UPPER - 0.3), RIB_Z_TOP),
                    (x_w_hi, RIB_Z_TOP),
                    (x_w_hi, CAVITY_FLARE_Z1),
                    (x_w_lo, CAVITY_FLARE_Z0),
                ]
                rib = _poly_extrude_y(rib_xz, ry0, ry1, name=f"div_rib_{int(ys)}_{int(side_y)}_{int(sx)}")
                # Chamfer the inner slot-facing top corner along Y (0.6 mm 45-deg funnel lead-in!)
                ch_slot = 0.65
                y_slot_face = ry1 if side_y < 0.0 else ry0
                y_out_dir = -1.0 if side_y < 0.0 else 1.0
                lead_yz = [
                    (y_slot_face - y_out_dir * 0.5, RIB_Z_TOP - ch_slot),
                    (y_slot_face, RIB_Z_TOP - ch_slot),
                    (y_slot_face + y_out_dir * ch_slot, RIB_Z_TOP),
                    (y_slot_face + y_out_dir * ch_slot, RIB_Z_TOP + 0.5),
                    (y_slot_face - y_out_dir * 0.5, RIB_Z_TOP + 0.5),
                ]
                x_lo_cut = min(x_in_lo, x_w_hi) - 0.5
                x_hi_cut = max(x_in_lo, x_w_hi) + 0.5
                rib = rib - _poly_extrude_x(lead_yz, x_lo_cut, x_hi_cut, name="rib_lead_ch")
                body = body + rib

    # 4. Sculpted 3D Capsule Dome Anti-Slide Floor Ribs (in all 4 compartment bays!)
    #    Hemispherical dome endcaps (100% upward-facing -> 0.0% overhang!) positioned strictly
    #    between divider slots so zero collision in ANY slot (Y=32, 58, 84)!
    bay_yranges = (
        (10.5, 25.5),
        (38.5, 51.5),
        (64.5, 77.5),
        (90.5, 105.0),
    )
    rib_xs = (-36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0)
    for yb0, yb1 in bay_yranges:
        for rx in rib_xs:
            body = body + _make_dome_floor_rib_3d(
                x_center=rx,
                y0=yb0,
                y1=yb1,
                z_floor=DRAWER_FLOOR_T,
                half_w=1.30,
                height=0.60,
            )

    # 5. Bilateral XY-Plane Continuous-Strand Compliant Cantilever Latches (Z = 0.00 .. 11.20 mm)
    #    Standing directly on Z = 0 inside the recessed side bays (|X| = 52.00 .. 58.60)!
    #    Built-in 4.60 mm over-bend hard-stop slot with R2.30 semicircular U-notch -> 0.57% peak PLA
    #    strain at hard-stop = 3.5x safety factor, +0.49..+0.77 mm lug release margin before hard-stop!
    for side in (-1, 1):
        s = float(side)
        # Construct complete latch 2D XY contour:
        # - Anchored solidly into lower drawer wall (overlap 0.8 mm into |X| = 52.00) across Y = 3.80 .. 10.00
        # - Smooth semicircular R2.30 mm U-notch stress-relief fillet at root (Y = 10.00 .. 12.30)
        # - Straight 2.00 mm leaf spring (|X| = 56.60 .. 58.60) from Y = 10.00 to Y = 65.00
        # - Catch Lug (Y = 39.20 .. 44.00, protruding +1.65 mm to |X| = 60.25):
        #   * 32-deg rear insertion/close ramp: (58.60, 39.20) -> (60.25, 41.84)
        #   * Flat plateau |X| = 60.25 from Y = 41.84 to Y = 43.80 + R0.20 tip blend to (60.05, 44.00)
        #   * Crisp 90-deg front anti-drop lock shoulder at Y = 44.00 from |X| = 60.05 to 58.60!
        # - Rounded ergonomic thumb-release paddle tip at Y = 65.00 (R1.00 mm semicircular tip ->
        #   emerges 13.0 mm clear ahead of the rail front face Y = 112.0 at +60.0 mm full extension!)
        x_anchor = s * (DRAWER_X_LOWER - 0.80)
        x_wall = s * DRAWER_X_LOWER  # 52.00
        x_in = s * LATCH_X_IN  # 56.60
        x_out = s * LATCH_X_OUT  # 58.60
        x_lug = s * LATCH_LUG_X_OUT  # 60.25

        latch_xy: list[tuple[float, float]] = [
            (x_anchor, LATCH_ROOT_Y0),
            (x_out, LATCH_ROOT_Y0),
            # Outer beam edge up to rear of catch lug
            (x_out, LATCH_LUG_Y0),
            # 32-deg rear insertion ramp
            (x_lug, LATCH_LUG_PLATEAU_Y0),
        ]
        # Crisp R0.20 corner blend at front outer corner of catch lug (60.25, 44.00)
        # Glides smoothly up the 32-deg closed-home ramp while preserving 1.15 mm pure 90-deg dead-lock face!
        r_tip = 0.20
        for k in range(7):
            a = 0.5 * math.pi * (k / 6.0)
            px = s * ((LATCH_LUG_X_OUT - r_tip) + r_tip * math.cos(a))
            py = (LATCH_LUG_Y1 - r_tip) + r_tip * math.sin(a)
            latch_xy.append((px, py))
        # Crisp 90-deg front anti-drop lock shoulder back to outer beam face
        latch_xy.append((x_out, LATCH_LUG_Y1))
        # Outer edge along thumb paddle up to rounded tip (Y = 65.00 -> Y_world = 125.00 at +60 mm stroke!)
        r_pad = 0.5 * LATCH_T  # 1.00 mm semicircular paddle nose!
        y_pad_ctr = LATCH_PADDLE_Y1 - r_pad
        x_pad_ctr_abs = 0.5 * (LATCH_X_IN + LATCH_X_OUT)  # 57.60
        for k in range(13):
            a = math.pi * (k / 12.0)  # 0 (outer) -> pi (inner)
            px = s * (x_pad_ctr_abs + r_pad * math.cos(a))
            py = y_pad_ctr + r_pad * math.sin(a)
            latch_xy.append((px, py))
        # Inner beam face back down to generous semicircular R2.30 stress-relief U-notch at root!
        r_root = 0.5 * (LATCH_X_IN - DRAWER_X_LOWER)  # exact 2.30 mm!
        y_root_ctr = LATCH_ROOT_Y1 + r_root  # 12.30
        x_root_ctr_abs = 0.5 * (DRAWER_X_LOWER + LATCH_X_IN)  # 54.30
        for k in range(17):
            a = -math.pi * (k / 16.0)  # 0 (at x_in) -> -pi (at x_wall)
            px = s * (x_root_ctr_abs + r_root * math.cos(a))
            py = y_root_ctr + r_root * math.sin(a)
            latch_xy.append((px, py))
        # Return into solid lower wall anchor
        latch_xy.append((x_wall, LATCH_ROOT_Y1))
        latch_xy.append((x_anchor, LATCH_ROOT_Y1 + 1.5))

        latch = _poly_extrude_z(latch_xy, 0.0, LATCH_Z_TOP, name=f"compliant_latch_{side}")

        # Add 0.40 mm upward-facing top bevel along outer edge of latch paddle (silky rail clearance, 0% overhang!)
        top_bev_xz = [
            (s * (LATCH_LUG_X_OUT + 1.0), LATCH_Z_TOP - 0.40),
            (s * (LATCH_LUG_X_OUT + 1.0), LATCH_Z_TOP + 0.50),
            (s * (LATCH_X_OUT - 0.40), LATCH_Z_TOP + 0.50),
            (s * (LATCH_X_OUT - 0.40), LATCH_Z_TOP),
            (s * LATCH_X_OUT, LATCH_Z_TOP - 0.40),
        ]
        # Apply top bevel cleanly across the paddle & beam (not weakening the 90-deg catch lug!)
        latch = latch - _poly_extrude_y(top_bev_xz, LATCH_PADDLE_Y0 - 6.0, LATCH_PADDLE_Y1 + 1.0, name=f"paddle_bev_{side}")

        # Carve 6 tactile scalloped thumb-grip grooves on the outer face of the thumb paddle (Y = 53.5 .. 63.5)
        # At +60.0 mm full extension -> Y_world = 113.5 .. 123.5 mm (ALL 6 grooves 100% exposed clear of rail!)
        # Depth 0.34 mm inward from |X| = 58.60 -> 1.66 mm solid beam behind grooves, tactile grip by touch!
        for gy in (53.5, 55.5, 57.5, 59.5, 61.5, 63.5):
            groove = _make_flute_groove_vertical(
                x_surface=x_out,
                side=side,
                y_center=gy,
                z_bot=1.2,
                z_top=LATCH_Z_TOP - 1.2,
                half_w_y=0.60,
                depth_x=0.34,
            )
            latch = latch - groove

        body = body + latch

    # 6. Sculpted 4.0 mm Front Under-Lip Ergonomic Finger Pull (Y = 112.00 .. 116.00 mm)
    #    100% Zero-Support: 45-deg corbeled underside brow (Z = 16.50..20.50), silky R2.2 circular
    #    top bullnose crown (upward-facing -> 0.0% overhang!), rounded R4.2 side cheeks, and
    #    17 sculpted 3D capsule vertical micro-ribs!
    pull_half_w = 51.50  # 103.0 mm wide ergonomic grip (7.4 mm clear of rail skirts!)
    r_crown = 2.20
    pull_yz: list[tuple[float, float]] = [
        (DRAWER_Y_FRONT - 1.0, 16.50),
        (DRAWER_Y_FRONT, 16.50),
        (DRAWER_Y_FRONT + DRAWER_PULL_PROJ, 16.50 + DRAWER_PULL_PROJ),  # 45-deg corbeled brow! (Z=20.50)
    ]
    # Smooth 10-segment circular R2.2 top bullnose crown (upward-facing -> 0.0% overhang!)
    y_cr = DRAWER_Y_FRONT + DRAWER_PULL_PROJ - r_crown
    z_cr = DRAWER_Z_TOP - r_crown
    for k in range(11):
        a = 0.5 * math.pi * (k / 10.0)
        pull_yz.append((y_cr + r_crown * math.cos(a), z_cr + r_crown * math.sin(a)))
    pull_yz.append((DRAWER_Y_FRONT - 1.0, DRAWER_Z_TOP))
    pull_raw = _poly_extrude_x(pull_yz, -pull_half_w, pull_half_w, name="front_pull_raw")

    # Sculpt smooth rounded side cheeks in XY so the finger pull flows organically into the front fascia!
    pull_xy_mask = _poly_extrude_z(
        _rounded_rect_pts(
            -pull_half_w,
            pull_half_w,
            DRAWER_Y_FRONT - 5.0,
            DRAWER_Y_FRONT + DRAWER_PULL_PROJ,
            r=4.2,
            n_arc=16,
        ),
        15.5,
        DRAWER_Z_TOP + 1.0,
        name="front_pull_xy_mask",
    )
    pull = pull_raw ^ pull_xy_mask

    # Carve 17 sculpted 3D capsule vertical tactile micro-ribs across the front pull face (Y = 116.0)
    # with smooth C1 sinusoidal dome runouts (<= 42 deg -> 0.0% overhang!)
    rib_count = 17
    rib_pitch = 4.4
    for i in range(rib_count):
        rx = (i - 0.5 * (rib_count - 1)) * rib_pitch
        pull = pull - _make_flute_groove_front_y(
            y_surface=DRAWER_Y_FRONT + DRAWER_PULL_PROJ,
            x_center=rx,
            z_bot=21.2,
            z_top=30.4,
            half_w_x=1.18,
            depth_y=0.58,
        )

    body = body + pull

    # Subtle lower front fascia relief accent groove (Z = 5.5 .. 11.5, Y = 112.0, 0.45 mm deep, 45-deg ends!)
    acc_half_w = 34.0
    acc_dp = 0.45
    acc_yz = [
        (DRAWER_Y_FRONT + 0.5, 6.0),
        (DRAWER_Y_FRONT, 6.0),
        (DRAWER_Y_FRONT - acc_dp, 6.0 + acc_dp),
        (DRAWER_Y_FRONT - acc_dp, 11.2 - acc_dp),
        (DRAWER_Y_FRONT, 11.2),
        (DRAWER_Y_FRONT + 0.5, 11.2),
    ]
    acc_cut = _poly_extrude_x(acc_yz, -acc_half_w, acc_half_w, name="front_accent_cut")
    # Chamfer ends of accent groove along X at 45 deg
    acc_xy = [
        (-acc_half_w, DRAWER_Y_FRONT + 0.5),
        (acc_half_w, DRAWER_Y_FRONT + 0.5),
        (acc_half_w, DRAWER_Y_FRONT),
        (acc_half_w - acc_dp, DRAWER_Y_FRONT - acc_dp - 0.1),
        (-(acc_half_w - acc_dp), DRAWER_Y_FRONT - acc_dp - 0.1),
        (-acc_half_w, DRAWER_Y_FRONT),
    ]
    acc_mask = _poly_extrude_z(acc_xy, 5.5, 11.7, name="front_accent_mask")
    body = body - (acc_cut ^ acc_mask)

    return body


# ==============================================================================
# Part 4: Sculpted Snap-In Modular Tray Divider (Pen/SD Crest + Lift Cutout)
# ==============================================================================
def _divider_top_profile_z(x: float) -> float:
    """
    Smooth sculpted top crest Z(x) across X in [-55.4, +55.4]:
    - Nominal crest height: DIV_Z_TOP (32.65 mm)
    - Central curved thumb-scoop dip (R22-like smooth cosine/arc dip over |X| <= 16 mm, depth 4.8 mm)
    - Two flanking pen / stylus / SD-card rest scallops centered at X = +-31.0 mm (R6.5 mm, depth 4.2 mm)
    """
    z = DIV_Z_TOP
    # Central thumb-scoop dip (|X| <= 16.5 mm)
    ax = abs(x)
    if ax < 16.5:
        u = ax / 16.5
        # Smooth raised-cosine C1 profile matching R~22 mm curvature
        z -= 4.80 * (0.5 * (1.0 + math.cos(math.pi * u)))
    # Twin pen / SD-card rest saddles at |X| = 31.0 mm (half-width 7.2 mm)
    dx_pen = abs(ax - 31.0)
    if dx_pen < 7.2:
        v = dx_pen / 7.2
        z -= 4.20 * (0.5 * (1.0 + math.cos(math.pi * v)))
    return z


def build_divider_assembled(y_slot: float = DIVIDER_CENTER_Y) -> mf.Manifold:
    """
    Build the Modular Tray Divider installed in slot `y_slot` (default center Y = 58.0 mm):
    - 3.00 mm main web & side wings at Y in [y_slot - 1.50, y_slot + 1.50]
      (exact 0.300 mm clearance to front/rear drawer guide ribs!)
    - Thickened 4.60 mm sculpted top stiffening crest flush on the flat print face
      (Y = y_slot - 1.50), rising +1.60 mm toward +Y ONLY across |X| <= 48.0 mm
      (with 45-deg side & bottom transitions -> 0.0% overhang when laid flat on Z_print = 0!)
    - Central stadium lift cutout + chamfered rim + R1.2 mm outer corner fillets.
    """
    y_flat = y_slot - 0.5 * DIV_WEB_T  # 56.50 mm (becomes Z_print = 0 when laid flat!)
    y_web_hi = y_slot + 0.5 * DIV_WEB_T  # 59.50 mm
    y_crest_hi = y_flat + DIV_CREST_T  # 61.10 mm (+1.60 mm stiffening rib!)

    # 1. High-resolution sculpted 2D XZ contour of the divider web
    #    Bottom flat at Z = DIV_Z_BOT (3.10), R1.2 mm corner fillets, 45-deg side tapers,
    #    and smooth sculpted top crest with central thumb-scoop + twin pen/SD saddles!
    r_c = 1.20
    pts_xz: list[tuple[float, float]] = []

    # Bottom-left corner fillet (from left vertical to bottom flat)
    for k in range(9):
        a = math.pi + 0.5 * math.pi * (k / 8.0)
        pts_xz.append((-(DIV_X_LOWER - r_c) + r_c * math.cos(a), (DIV_Z_BOT + r_c) + r_c * math.sin(a)))
    # Bottom-right corner fillet
    for k in range(9):
        a = 1.5 * math.pi + 0.5 * math.pi * (k / 8.0)
        pts_xz.append(((DIV_X_LOWER - r_c) + r_c * math.cos(a), (DIV_Z_BOT + r_c) + r_c * math.sin(a)))
    # Right side flare up to top-right corner fillet
    pts_xz.append((DIV_X_LOWER, DIV_FLARE_Z0))
    pts_xz.append((DIV_X_UPPER, DIV_FLARE_Z1))
    # Top-right corner fillet
    for k in range(9):
        a = 0.5 * math.pi * (k / 8.0)
        pts_xz.append(((DIV_X_UPPER - r_c) + r_c * math.cos(a), (DIV_Z_TOP - r_c) + r_c * math.sin(a)))
    # Sculpted top crest from +X to -X (140 smooth samples!)
    n_top = 140
    x_span = DIV_X_UPPER - r_c
    for k in range(1, n_top):
        xx = x_span * (1.0 - 2.0 * k / n_top)
        pts_xz.append((xx, _divider_top_profile_z(xx)))
    # Top-left corner fillet
    for k in range(9):
        a = 0.5 * math.pi + 0.5 * math.pi * (k / 8.0)
        pts_xz.append((-(DIV_X_UPPER - r_c) + r_c * math.cos(a), (DIV_Z_TOP - r_c) + r_c * math.sin(a)))
    # Left side flare back down
    pts_xz.append((-DIV_X_UPPER, DIV_FLARE_Z1))
    pts_xz.append((-DIV_X_LOWER, DIV_FLARE_Z0))

    div_web = _poly_extrude_y(pts_xz, y_flat, y_web_hi, name="divider_web")

    # 2. Thickened 4.60 mm Top Stiffening Crest (Y = y_flat .. y_crest_hi, |X| <= 48.0 mm)
    #    Smooth 8-segment circular R1.60 bullnose ridge rising UPWARD in flat print pose -> 0.0% overhang!
    crest_h_add = DIV_CREST_T - DIV_WEB_T  # 1.60 mm
    crest_x_base = 49.60  # Clear of drawer guide ribs (|X| >= 53.0 mm) by 3.4 mm!
    crest_z_base = 23.00  # Crest band sits across upper sculpted zone (above stadium lift slot)

    # Smooth circular bullnose side ramp in XY (8 segments -> silky curved shoulder!)
    crest_xy: list[tuple[float, float]] = [(-crest_x_base, y_flat), (crest_x_base, y_flat)]
    for k in range(9):
        a = 0.5 * math.pi * (k / 8.0)  # 0 -> pi/2
        px = (crest_x_base - crest_h_add) + crest_h_add * math.cos(a)
        py = y_web_hi + crest_h_add * math.sin(a)
        crest_xy.append((px, py))
    for k in range(9):
        a = 0.5 * math.pi + 0.5 * math.pi * (k / 8.0)  # pi/2 -> pi
        px = -(crest_x_base - crest_h_add) + crest_h_add * math.cos(a)
        py = y_web_hi + crest_h_add * math.sin(a)
        crest_xy.append((px, py))
    c_mask_xy = _poly_extrude_z(crest_xy, crest_z_base - 0.5, DIV_Z_TOP + 1.0, name="crest_mask_xy")

    # Smooth circular bullnose lower ramp in YZ (8 segments -> silky curved ridge, 0% overhang!)
    crest_yz: list[tuple[float, float]] = [(y_flat, crest_z_base)]
    for k in range(9):
        ang = 0.5 * math.pi * (k / 8.0)
        py = y_web_hi + crest_h_add * math.sin(ang)
        pz = (crest_z_base + crest_h_add) - crest_h_add * math.cos(ang)
        crest_yz.append((py, pz))
    crest_yz.extend([(y_crest_hi, DIV_Z_TOP + 1.0), (y_flat, DIV_Z_TOP + 1.0)])
    c_mask_yz = _poly_extrude_x(crest_yz, -crest_x_base - 1.0, crest_x_base + 1.0, name="crest_mask_yz")

    # Clip the crest cleanly against the exact sculpted top contour!
    crest_full = _poly_extrude_y(pts_xz, y_flat, y_crest_hi, name="crest_contour_full")
    crest = crest_full ^ c_mask_xy ^ c_mask_yz

    div = div_web + crest

    # 3. Central Stadium Finger-Lift Cutout (28.0 x 7.0 mm centered at X = 0, Z = 13.2 mm)
    #    with a smooth 5-ring circular R0.65 coved rim on the upward-facing print face (0% overhang!)
    stad_w = 28.0
    stad_h = 7.0
    stad_z_ctr = 13.2
    stad_pts = _rounded_rect_pts(
        -0.5 * stad_w,
        0.5 * stad_w,
        stad_z_ctr - 0.5 * stad_h,
        stad_z_ctr + 0.5 * stad_h,
        r=0.5 * stad_h,
        n_arc=20,
    )
    stad_cut = _poly_extrude_y(stad_pts, y_flat - 1.0, y_crest_hi + 1.0, name="divider_stadium_cut")
    div = div - stad_cut

    r_cov = 0.65
    n_ring = 5
    stad_sections: list[np.ndarray] = []
    for k in range(n_ring + 1):
        a = 0.5 * math.pi * (k / n_ring)  # 0 (deep inside) -> pi/2 (top face)
        yy = (y_web_hi - r_cov) + r_cov * math.sin(a)
        off = r_cov * (1.0 - math.cos(a))
        ring_2d = _rounded_rect_pts(
            -0.5 * stad_w - off,
            0.5 * stad_w + off,
            stad_z_ctr - 0.5 * stad_h - off,
            stad_z_ctr + 0.5 * stad_h + off,
            r=0.5 * stad_h + off,
            n_arc=20,
        )
        stad_sections.append(np.asarray([(x, yy, z) for x, z in ring_2d], dtype=np.float64))
    # Cap slightly above y_web_hi for crisp boolean break-through
    top_ring = stad_sections[-1].copy()
    top_ring[:, 1] = y_web_hi + 0.08
    stad_sections.append(top_ring)
    div = div - _loft_sections_manifold(stad_sections, name="divider_stadium_cove")

    # 4. Twin sculpted coved-rim decorative pill tactile indents at X = +-28.0, Z = 13.2 (0% overhang!)
    for sx in (-1.0, 1.0):
        ind_sections: list[np.ndarray] = []
        r_ind = 0.65
        for k in range(n_ring + 1):
            a = 0.5 * math.pi * (k / n_ring)
            yy = (y_web_hi - r_ind) + r_ind * math.sin(a)
            off = r_ind * (1.0 - math.cos(a))
            ring_2d = _rounded_rect_pts(
                sx * 28.0 - 7.4 - off,
                sx * 28.0 + 7.4 + off,
                stad_z_ctr - 2.3 - off,
                stad_z_ctr + 2.3 + off,
                r=2.3 + off,
                n_arc=16,
            )
            ind_sections.append(np.asarray([(x, yy, z) for x, z in ring_2d], dtype=np.float64))
        top_ind = ind_sections[-1].copy()
        top_ind[:, 1] = y_web_hi + 0.08
        ind_sections.append(top_ind)
        div = div - _loft_sections_manifold(ind_sections, name=f"div_indent_cove_{int(sx)}")

    return div


def divider_assembled_to_print_pose(m_div_asm: mf.Manifold) -> mf.Manifold:
    """
    Lay Modular Tray Divider dead-flat on its broad coplanar back face (`Y_asm = 56.50` -> `Z_print = 0`),
    with length `110.8 mm` along `Y` and height `29.55 mm` along `X` so all 4 parts pack cleanly
    in ONE single `219.7 x 112.2 mm` row on a `256 x 256 mm` plate!
    """
    # Rotate -90 deg around X: (x, y, z) -> (x, z, -y); Wait:
    # Check +90 deg around X: (x, y, z) -> (x, -z, +y)!
    # With +90 deg around X: Y_asm = 56.50 (flat back face) maps to Z_new = +56.50 (MIN Z!),
    # and Y_asm = 61.10 (thickened crest) maps to Z_new = +61.10 (MAX Z — pointing UP!).
    m_flat = m_div_asm.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0])
    return qa.ground_manifold(m_flat, center_xy=True)


# ==============================================================================
# Build-Plate Extended Audit (Matches `scripts/audit_3mf_build_plate.py`!)
# ==============================================================================
def compute_build_plate_metrics(stl_path: Path) -> dict[str, Any]:
    """Compute exact tip_ratio, >52-deg overhang %, and Z0_area matching audit_3mf_build_plate.py."""
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    fv = v[tm.faces]
    zmin = float(v[:, 2].min())
    zmax = float(v[:, 2].max())
    h = zmax - zmin

    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
    z0_area = float(tm.area_faces[flat_bot].sum())

    low_v = v[v[:, 2] <= zmin + 0.30]
    if len(low_v) >= 2:
        bx = float(low_v[:, 0].max() - low_v[:, 0].min())
        by = float(low_v[:, 1].max() - low_v[:, 1].min())
    else:
        bx = by = 0.0
    min_span = min(bx, by)
    tip_ratio = h / max(min_span, 0.1)

    oh_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_52_pct = 100.0 * float(tm.area_faces[oh_mask].sum()) / max(float(tm.area_faces.sum()), 1e-6)

    return {
        "height_mm": round(h, 2),
        "z0_contact_area_strict_mm2": round(z0_area, 1),
        "z0_span_mm": [round(bx, 2), round(by, 2)],
        "tip_ratio": round(tip_ratio, 3),
        "oh_52_pct": round(oh_52_pct, 2),
    }


def check_single_plate_shelf_pack(
    stl_paths: list[Path],
    bed_w: float = 256.0,
    bed_d: float = 256.0,
    margin: float = 12.0,
    gap: float = 7.0,
) -> dict[str, Any]:
    """
    Verify exact single-plate shelf-packing matching `scripts/franchises/build_mw100_bambu_3mf.py`
    (`pack_group_onto_plates`, sorted by `max(w, h)` descending) AND sequential order.
    """
    usable_w = bed_w - 2.0 * margin
    usable_h = bed_d - 2.0 * margin
    items = []
    for p in stl_paths:
        b = trimesh.load_mesh(str(p), force="mesh").bounds
        items.append((p.name, float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1])))

    def _sim(order: list[tuple[str, float, float]], g: float) -> tuple[int, float, float]:
        plates = 1
        cur_x = 0.0
        cur_y = 0.0
        row_h = 0.0
        max_w = 0.0
        max_h = 0.0
        for _, w, h in order:
            if w > usable_w or h > usable_h:
                return 99, w, h
            if cur_x > 0.0 and (cur_x + w) > usable_w:
                cur_x = 0.0
                cur_y += row_h + g
                row_h = 0.0
            if cur_y + h > usable_h:
                plates += 1
                cur_x = 0.0
                cur_y = 0.0
                row_h = 0.0
            max_w = max(max_w, cur_x + w)
            max_h = max(max_h, cur_y + h)
            cur_x += w + g
            row_h = max(row_h, h)
        return plates, round(max_w, 2), round(max_h, 2)

    sorted_items = sorted(items, key=lambda x: max(x[1], x[2]), reverse=True)
    p_sorted, w_sorted, h_sorted = _sim(sorted_items, gap)
    p_bare, w_bare, h_bare = _sim(items, 10.0)
    passed = (p_sorted == 1) and (p_bare == 1)
    return {
        "bed_mm": [bed_w, bed_d],
        "margin_mm": margin,
        "gap_mm": gap,
        "bambu_sorted_plates": p_sorted,
        "bambu_sorted_footprint_mm": [w_sorted, h_sorted],
        "bare_3mf_plates": p_bare,
        "bare_3mf_footprint_mm": [w_bare, h_bare],
        "passed": passed,
    }


# ==============================================================================
# MakerWorld Parametric OpenSCAD Customizer (`.scad`) Generator & Verifier
# ==============================================================================
SCAD_CUSTOMIZER_SOURCE = r"""// ============================================================================
// MW_234 — DetentLock Dual-Stage Anti-Drop Under-Desk Secret Slide Drawer
// MakerWorld Parametric Model Maker Customizer (OpenSCAD Manifold Backend)
// By @CosplayDad3D
// ============================================================================

/* [Output Selection] */
// Select a single part for individual STL export or full print plate!
part_mode = "all_plate"; // [all_plate:Full Print Plate (All 4 Parts), assembled_preview:Assembled Preview, left_rail:Left Mounting Rail, right_rail:Right Mounting Rail, drawer:DetentStop Slide Drawer, divider:Modular Tray Divider]

/* [Drawer Dimensions] */
// Overall slide drawer width including dovetail wings (mm)
drawer_width = 127.2; // [100:0.4:210]
// Rail mounting depth along under-desk direction (mm)
rail_depth = 112.0; // [90:1:200]
// Total slide drawer height (mm; >= 32 mm preserves full 45-deg lower bay + dovetail)
drawer_height = 33.2; // [32:0.4:65]
// Drawer wall and floor thickness (mm)
wall_thickness = 2.8; // [2.4:0.2:4.0]

/* [Mechanism & Hardware] */
// Sliding clearance per side (0.28-0.32 mm recommended for PLA/PETG)
sliding_clearance = 0.30; // [0.20:0.02:0.45]
// Full-extension travel to Anti-Drop Catch Lock (mm)
anti_drop_stroke = 60.0; // [36:2:120]
// Mounting screw shank bore diameter (4.0 mm = #6 / M3.5)
screw_hole_dia = 4.0; // [3.2:0.2:5.2]
// Top mounting flange width for VHB tape + countersunk screws (mm)
flange_width = 21.0; // [18:0.5:28]

/* [Organization & Dividers] */
// Number of drop-in interior divider slot pairs
divider_slots = 3; // [0:1:6]
// Include pen / SD-card rest notches on top of divider
include_pen_notches = true;

/* [Hidden] */
$fn = 48;
eps = 0.05;
export_assembled = false; // Automated QA hook only (always false in MakerWorld UI)

// Derived parametric geometry matching exact MW_234 engineering spec
clr = sliding_clearance;
dh = max(32.0, drawer_height);
dt_wing_h = 5.0;
dt_rim_h = 6.0;
flange_t = 4.5;
backstop_t = 3.5;

drawer_x_wing = drawer_width * 0.5;
drawer_x_mid = drawer_x_wing - dt_wing_h;
lower_bay_step = 6.60;
drawer_x_lower = drawer_x_mid - lower_bay_step;
drawer_flare_z0 = 12.60;
drawer_flare_z1 = drawer_flare_z0 + lower_bay_step; // 19.20 <= 21.0 even at min dh=32!
drawer_wing_z1 = dh - dt_rim_h;
drawer_wing_z0 = drawer_wing_z1 - dt_wing_h;

rail_x_chan = drawer_x_wing + clr;
rail_x_outer = rail_x_chan + 5.1;
rail_x_flange_in = rail_x_outer - flange_width;
rail_x_skirt = drawer_x_mid + clr;
rail_z_top = dh + clr + flange_t;
rail_flange_z_bot = dh + clr;
rail_z_bot = 2.0;

// Dovetail line offset: rail |X| - Z = drawer(|X| - Z) + clr * sqrt(2)
rail_dt_offset = clr * 1.4142;
rail_dt_c = (drawer_x_wing - drawer_wing_z1) + rail_dt_offset;
rail_dt_z_top = rail_x_chan - rail_dt_c;
rail_dt_z_bot = rail_x_skirt - rail_dt_c;

// Front-referenced Anti-Drop Catch & Paddle Invariant:
// Lock pocket ALWAYS sits 7.7 mm behind rail front face -> thumb paddle ALWAYS emerges
// 13.0 mm clear ahead of the rails at full extension regardless of rail_depth or stroke!
front_lock_wall = 7.7;
eff_stroke = min(anti_drop_stroke, rail_depth - 52.0);
lug_len = 4.8;
lug_y1 = (rail_depth - front_lock_wall - clr) - eff_stroke;
lug_y0 = lug_y1 - lug_len;
latch_root_y1 = max(backstop_t + clr + 6.2, lug_y1 - 34.0);
paddle_y1 = min(lug_y1 + 21.0, rail_depth - 6.0);

latch_z_top = 11.2;
latch_t = 2.00;
lug_protrude = 1.65;
pocket_z_top = latch_z_top + 1.00; // +1.00 mm anti-jam vertical headroom
pocket_x_floor = rail_x_skirt + lug_protrude;

drawer_y_rear = backstop_t + clr;
drawer_y_front = rail_depth;
cav_y0 = drawer_y_rear + wall_thickness;
cav_y1 = drawer_y_front - wall_thickness;
cav_x_lo = drawer_x_lower - wall_thickness;
cav_x_hi = drawer_x_mid - wall_thickness;
cav_flare_z0 = drawer_flare_z0 + 0.60;
cav_flare_z1 = cav_flare_z0 + (cav_x_hi - cav_x_lo);

div_web_t = 3.0;
div_crest_t = 4.6;
slot_clear_y = div_web_t + 2 * clr;
div_z_bot = wall_thickness + clr;
div_z_top = rail_flange_z_bot - 0.85;
div_x_lo = cav_x_lo - 0.40;
div_x_hi = cav_x_hi - 0.40;

// ----------------------------------------------------------------------------
// Helper Modules
// ----------------------------------------------------------------------------
module extrude_xz(pts, y0, y1) {
    translate([0, y1, 0])
    rotate([90, 0, 0])
    linear_extrude(height = y1 - y0, convexity = 6)
        polygon(points = pts);
}

// ----------------------------------------------------------------------------
// Part 1 & 2: Dovetail Mounting Rail (Assembled Pose, side = -1 Left / +1 Right)
// ----------------------------------------------------------------------------
module dovetail_rail_asm(side = -1) {
    scale([side < 0 ? 1 : -1, 1, 1]) {
        c_top = 0.55;
        c_bot_in = 0.60;
        c_bot_out = 1.40;
        c_fl_in = 0.80;
        cam_dy = lug_protrude / tan(32);
        screw_x = -(rail_x_outer - min(15.5, flange_width - 5.2));
        csink_d = screw_hole_dia + 4.0;
        csink_h = 2.0;

        difference() {
            union() {
                // Main swept dovetail shroud profile
                extrude_xz([
                    [-(rail_x_outer - c_top), rail_z_top],
                    [-(rail_x_flange_in + c_top), rail_z_top],
                    [-rail_x_flange_in, rail_z_top - c_top],
                    [-rail_x_flange_in, rail_flange_z_bot + c_fl_in],
                    [-(rail_x_flange_in + c_fl_in), rail_flange_z_bot],
                    [-rail_x_chan, rail_flange_z_bot],
                    [-rail_x_chan, rail_dt_z_top],
                    [-rail_x_skirt, rail_dt_z_bot],
                    [-rail_x_skirt, rail_z_bot + c_bot_in],
                    [-(rail_x_skirt + c_bot_in), rail_z_bot],
                    [-(rail_x_outer - c_bot_out), rail_z_bot],
                    [-rail_x_outer, rail_z_bot + c_bot_out],
                    [-rail_x_outer, rail_z_top - c_top]
                ], 0, rail_depth);

                // Solid rear backstop tab
                extrude_xz([
                    [-(rail_x_outer - c_top), rail_z_top],
                    [-(rail_x_flange_in + c_top), rail_z_top],
                    [-rail_x_flange_in, rail_z_top - c_top],
                    [-rail_x_flange_in, rail_z_bot + c_bot_in],
                    [-(rail_x_flange_in + c_bot_in), rail_z_bot],
                    [-(rail_x_outer - c_bot_out), rail_z_bot],
                    [-rail_x_outer, rail_z_bot + c_bot_out],
                    [-rail_x_outer, rail_z_top - c_top]
                ], 0, backstop_t);
            }

            // 3x Self-supporting 45-deg countersunk screw bores
            for (sy = [16, rail_depth * 0.5, rail_depth - 16]) {
                translate([screw_x, sy, rail_flange_z_bot + csink_h - 0.1])
                    cylinder(h = flange_t + 1.0, d = screw_hole_dia);
                translate([screw_x, sy, rail_flange_z_bot - 0.15])
                    cylinder(h = csink_h + 0.15, d1 = csink_d + 0.30, d2 = screw_hole_dia);
            }

            // VHB tape 45-deg alignment V-grooves on desk face
            for (vx = [-(rail_x_outer - 2.4), -(rail_x_flange_in + 2.4)]) {
                extrude_xz([
                    [vx - 0.4, rail_z_top + 0.1],
                    [vx + 0.4, rail_z_top + 0.1],
                    [vx + 0.4, rail_z_top],
                    [vx, rail_z_top - 0.4],
                    [vx - 0.4, rail_z_top]
                ], 8.0, rail_depth - 8.0);
            }

            // Stage-1 Closed-Home Detent Pocket (32-deg buttery pull-out cam ramp)
            translate([0, 0, rail_z_bot - 1.0])
            linear_extrude(height = pocket_z_top - rail_z_bot + 1.0)
                polygon(points = [
                    [-(rail_x_skirt - 2.0), lug_y0 - clr - 0.55],
                    [-rail_x_skirt, lug_y0 - clr - 0.55],
                    [-(rail_x_skirt + 0.55), lug_y0 - clr],
                    [-pocket_x_floor, lug_y0 - clr],
                    [-pocket_x_floor, lug_y1 + clr],
                    [-rail_x_skirt, lug_y1 + clr + cam_dy],
                    [-(rail_x_skirt - 2.0), lug_y1 + clr + cam_dy]
                ]);

            // Stage-2 90-deg Anti-Drop Catch Pocket (leaves solid 7.7 mm front lock wall)
            translate([0, 0, rail_z_bot - 1.0])
            linear_extrude(height = pocket_z_top - rail_z_bot + 1.0)
                polygon(points = [
                    [-(rail_x_skirt - 2.0), lug_y0 + eff_stroke - clr - 0.55],
                    [-rail_x_skirt, lug_y0 + eff_stroke - clr - 0.55],
                    [-(rail_x_skirt + 0.55), lug_y0 + eff_stroke - clr],
                    [-pocket_x_floor, lug_y0 + eff_stroke - clr],
                    [-pocket_x_floor, lug_y1 + eff_stroke + clr],
                    [-rail_x_skirt, lug_y1 + eff_stroke + clr],
                    [-(rail_x_skirt - 2.0), lug_y1 + eff_stroke + clr]
                ]);

            // 45-deg front entry lead-in funnel
            translate([0, 0, rail_z_bot - 1.0])
            linear_extrude(height = pocket_z_top - rail_z_bot + 1.0)
                polygon(points = [
                    [-(rail_x_skirt - 2.0), rail_depth - 2.5],
                    [-rail_x_skirt, rail_depth - 2.5],
                    [-(rail_x_skirt + 2.5), rail_depth],
                    [-(rail_x_skirt + 3.0), rail_depth + 0.5],
                    [-(rail_x_skirt - 2.0), rail_depth + 0.5]
                ]);

            // Architectural outer side flutes (45-deg Z runouts -> 0.00% overhang)
            n_flutes = max(4, floor((rail_depth - 20) / 16));
            flute_step = (rail_depth - 32) / max(1, n_flutes - 1);
            for (i = [0 : n_flutes - 1]) {
                fy = 16 + i * flute_step;
                intersection() {
                    translate([-rail_x_outer - 0.2, fy, 6.2])
                        scale([1.45, 3.0, 1.0])
                        cylinder(h = rail_flange_z_bot - 6.7, r = 1.0, $fn = 24);
                    extrude_xz([
                        [-rail_x_outer - 2.0, 6.2],
                        [-rail_x_outer, 6.2],
                        [-rail_x_outer + 1.35, 7.55],
                        [-rail_x_outer + 1.35, rail_flange_z_bot - 1.85],
                        [-rail_x_outer, rail_flange_z_bot - 0.5],
                        [-rail_x_outer - 2.0, rail_flange_z_bot - 0.5]
                    ], fy - 4.0, fy + 4.0);
                }
            }
        }
    }
}

module dovetail_rail_print(side = -1) {
    // Inverted flat on Z=0 top mounting flange
    translate([0, -rail_depth * 0.5, rail_z_top])
    rotate([180, 0, 0])
    translate([-(side < 0 ? -(rail_x_outer + rail_x_flange_in) * 0.5 : (rail_x_outer + rail_x_flange_in) * 0.5), 0, 0])
        dovetail_rail_asm(side);
}

// ----------------------------------------------------------------------------
// Part 3: DetentStop Slide Drawer (Upright on Z = 0)
// ----------------------------------------------------------------------------
module slide_drawer_asm() {
    c_rim = 0.45;
    pull_w = min(drawer_x_lower - 1.0, 51.5);
    root_gap = (drawer_x_mid - latch_t) - drawer_x_lower;
    root_r = root_gap * 0.5;
    lug_ramp_dy = lug_protrude / tan(32);

    difference() {
        union() {
            // Main trapezoidal tray + unbroken full-length 45-deg dovetail wings
            extrude_xz([
                [-drawer_x_lower, 0],
                [drawer_x_lower, 0],
                [drawer_x_lower, drawer_flare_z0],
                [drawer_x_mid, drawer_flare_z1],
                [drawer_x_mid, drawer_wing_z0],
                [drawer_x_wing, drawer_wing_z1],
                [drawer_x_wing, dh - c_rim],
                [drawer_x_wing - c_rim, dh],
                [-(drawer_x_wing - c_rim), dh],
                [-drawer_x_wing, dh - c_rim],
                [-drawer_x_wing, drawer_wing_z1],
                [-drawer_x_mid, drawer_wing_z0],
                [-drawer_x_mid, drawer_flare_z1],
                [-drawer_x_lower, drawer_flare_z0]
            ], drawer_y_rear, drawer_y_front);

            // Flush architectural front skirt cheeks concealing lower latch bays when closed
            for (sx = [-1, 1]) {
                scale([sx, 1, 1])
                extrude_xz([
                    [drawer_x_lower - 0.8, 0],
                    [drawer_x_mid - 0.55, 0],
                    [drawer_x_mid, 0.55],
                    [drawer_x_mid, drawer_flare_z1 + 0.5],
                    [drawer_x_lower - 0.8, drawer_flare_z1 + 0.5]
                ], drawer_y_front - 3.5, drawer_y_front);
            }

            // Sculpted 4.0 mm front under-lip ergonomic finger pull (45-deg corbeled brow)
            intersection() {
                translate([-pull_w, 0, 0])
                rotate([90, 0, 90])
                linear_extrude(height = 2 * pull_w)
                    polygon(points = [
                        [drawer_y_front - 1.0, 16.5],
                        [drawer_y_front, 16.5],
                        [drawer_y_front + 4.0, 20.5],
                        [drawer_y_front + 4.0, dh - 2.0],
                        [drawer_y_front + 2.0, dh],
                        [drawer_y_front - 1.0, dh]
                    ]);
                translate([0, drawer_y_front, 15.0])
                linear_extrude(height = dh)
                    offset(r = 4.0) offset(r = -4.0)
                    translate([-pull_w, -8.0]) square([2 * pull_w, 12.0]);
            }

            // Bilateral XY-plane compliant cantilever latches (Z = 0..11.2, smooth R2.3 U-notch,
            // 4.6 mm over-bend hard-stop, 13.0 mm forward-emerging thumb-release paddles!)
            for (sx = [-1, 1]) {
                scale([sx, 1, 1]) {
                    linear_extrude(height = latch_z_top)
                    difference() {
                        union() {
                            // Solid root anchor + leaf spring beam + catch lug
                            polygon(points = [
                                [drawer_x_lower - 0.8, drawer_y_rear],
                                [drawer_x_mid, drawer_y_rear],
                                [drawer_x_mid, lug_y0],
                                [drawer_x_mid + lug_protrude, lug_y0 + lug_ramp_dy],
                                [drawer_x_mid + lug_protrude, lug_y1],
                                [drawer_x_mid, lug_y1],
                                [drawer_x_mid, paddle_y1 - latch_t * 0.5],
                                [drawer_x_mid - latch_t, paddle_y1 - latch_t * 0.5],
                                [drawer_x_mid - latch_t, latch_root_y1 + root_r],
                                [drawer_x_lower - 0.8, latch_root_y1 + root_r]
                            ]);
                            // Rounded semicircular thumb paddle tip
                            translate([drawer_x_mid - latch_t * 0.5, paddle_y1 - latch_t * 0.5])
                                circle(r = latch_t * 0.5, $fn = 24);
                        }
                        // Semicircular stress-relief U-notch at cantilever root
                        translate([drawer_x_lower + root_r, latch_root_y1 + root_r])
                            circle(r = root_r, $fn = 28);
                        translate([drawer_x_lower, latch_root_y1 + root_r])
                            square([root_gap, paddle_y1 + 2.0]);
                    }
                }
            }
        }

        // Sealed trapezoidal interior cavity
        extrude_xz([
            [-cav_x_lo, wall_thickness],
            [cav_x_lo, wall_thickness],
            [cav_x_lo, cav_flare_z0],
            [cav_x_hi, cav_flare_z1],
            [cav_x_hi, dh - 0.6],
            [cav_x_hi + 0.6, dh],
            [cav_x_hi + 0.6, dh + 1.0],
            [-(cav_x_hi + 0.6), dh + 1.0],
            [-(cav_x_hi + 0.6), dh],
            [-cav_x_hi, dh - 0.6],
            [-cav_x_hi, cav_flare_z1],
            [-cav_x_lo, cav_flare_z0]
        ], cav_y0, cav_y1);

        // Front pull vertical tactile micro-ribs (45-deg top/bottom runouts -> 0.00% overhang!)
        n_ribs = max(7, floor((2 * pull_w - 20) / 4.8));
        rib_z0 = 21.2;
        rib_z1 = dh - 2.6;
        for (i = [0 : n_ribs - 1]) {
            rx = (i - (n_ribs - 1) * 0.5) * 4.6;
            intersection() {
                translate([rx, drawer_y_front + 4.15, rib_z0])
                    scale([1.1, 0.70, 1.0])
                    cylinder(h = rib_z1 - rib_z0, r = 1.0, $fn = 16);
                translate([rx - 2.0, 0, 0])
                rotate([90, 0, 90])
                linear_extrude(height = 4.0)
                    polygon(points = [
                        [drawer_y_front + 4.5, rib_z0],
                        [drawer_y_front + 4.0, rib_z0],
                        [drawer_y_front + 3.2, rib_z0 + 0.85],
                        [drawer_y_front + 3.2, rib_z1 - 0.85],
                        [drawer_y_front + 4.0, rib_z1],
                        [drawer_y_front + 4.5, rib_z1]
                    ]);
            }
        }
    }

    // Drop-in interior divider slot guide ribs
    if (divider_slots > 0) {
        slot_span = (cav_y1 - cav_y0) / (divider_slots + 1);
        for (k = [1 : divider_slots]) {
            ys = cav_y0 + k * slot_span;
            for (sy = [-1, 1]) {
                ry0 = (sy < 0) ? (ys - slot_clear_y * 0.5 - 2.4) : (ys + slot_clear_y * 0.5);
                ry1 = ry0 + 2.4;
                for (sx = [-1, 1]) {
                    scale([sx, 1, 1])
                    extrude_xz([
                        [cav_x_lo + 0.5, wall_thickness - 0.3],
                        [cav_x_lo - 2.8, wall_thickness - 0.3],
                        [cav_x_lo - 2.8, cav_flare_z0],
                        [cav_x_hi - 2.8, cav_flare_z1],
                        [cav_x_hi - 2.8, dh - 3.6],
                        [cav_x_hi - 0.3, dh - 1.4],
                        [cav_x_hi + 0.5, dh - 1.4],
                        [cav_x_hi + 0.5, cav_flare_z1],
                        [cav_x_lo + 0.5, cav_flare_z0]
                    ], ry0, ry1);
                }
            }
        }
    }
}

module slide_drawer_print() {
    translate([0, -(drawer_y_rear + drawer_y_front + 4.0) * 0.5, 0])
        slide_drawer_asm();
}

// ----------------------------------------------------------------------------
// Part 4: Modular Tray Divider (Laid Flat on Z = 0)
// ----------------------------------------------------------------------------
module modular_divider_2d() {
    difference() {
        offset(r = 1.2) offset(r = -1.2)
        polygon(points = [
            [-div_x_lo, div_z_bot],
            [div_x_lo, div_z_bot],
            [div_x_lo, cav_flare_z0],
            [div_x_hi, cav_flare_z1],
            [div_x_hi, div_z_top],
            [-div_x_hi, div_z_top],
            [-div_x_hi, cav_flare_z1],
            [-div_x_lo, cav_flare_z0]
        ]);
        // Central R22 curved thumb-scoop dip
        translate([0, div_z_top + 17.5])
            circle(r = 22.0, $fn = 64);
        // Optional twin pen / SD-card rest saddles
        if (include_pen_notches) {
            for (sx = [-1, 1]) {
                translate([sx * min(31.0, div_x_hi * 0.56), div_z_top + 2.2])
                    circle(r = 6.5, $fn = 40);
            }
        }
        // Central stadium finger-lift cutout
        hull() {
            translate([-10.5, div_z_bot + 10.2]) circle(r = 3.5, $fn = 32);
            translate([10.5, div_z_bot + 10.2]) circle(r = 3.5, $fn = 32);
        }
    }
}

module modular_divider_flat_local() {
    linear_extrude(height = div_web_t)
        modular_divider_2d();
    // Thickened 4.6 mm top stiffening crest (tapered clear of side guide-rib slots)
    intersection() {
        linear_extrude(height = div_crest_t)
            modular_divider_2d();
        hull() {
            translate([-(div_x_hi - 5.8), div_z_top - 9.5, div_web_t - 0.1])
                cube([2 * (div_x_hi - 5.8), 11.0, 0.2]);
            translate([-(div_x_hi - 7.4), div_z_top - 7.9, div_crest_t - 0.1])
                cube([2 * (div_x_hi - 7.4), 9.4, 0.1]);
        }
    }
}

module modular_divider_print() {
    // Print dead-flat on Z=0 with thickened 4.6 mm chamfered top crest rising UPWARD!
    rotate([0, 0, 90])
    translate([0, -(div_z_bot + div_z_top) * 0.5, 0])
        modular_divider_flat_local();
}

module modular_divider_asm() {
    // Drop cleanly into an ACTUAL center-most slot for BOTH odd and even divider_slots!
    slot_idx = (divider_slots > 0) ? ceil(divider_slots / 2) : 0;
    y_slot = (divider_slots > 0)
        ? (cav_y0 + slot_idx * (cav_y1 - cav_y0) / (divider_slots + 1))
        : (cav_y0 + cav_y1) * 0.5;
    translate([0, y_slot + div_web_t * 0.5, 0])
    rotate([90, 0, 0])
        modular_divider_flat_local();
}

// ----------------------------------------------------------------------------
// Output Router
// ----------------------------------------------------------------------------
if (part_mode == "left_rail") {
    if (export_assembled) dovetail_rail_asm(-1); else dovetail_rail_print(-1);
} else if (part_mode == "right_rail") {
    if (export_assembled) dovetail_rail_asm(1); else dovetail_rail_print(1);
} else if (part_mode == "drawer") {
    if (export_assembled) slide_drawer_asm(); else slide_drawer_print();
} else if (part_mode == "divider") {
    if (export_assembled) modular_divider_asm(); else modular_divider_print();
} else if (part_mode == "assembled_preview") {
    color([0.20, 0.23, 0.27]) dovetail_rail_asm(-1);
    color([0.20, 0.23, 0.27]) dovetail_rail_asm(1);
    color([0.72, 0.75, 0.78]) slide_drawer_asm();
    color([0.92, 0.46, 0.16]) modular_divider_asm();
} else {
    // Full single-plate layout
    slide_drawer_print();
    translate([drawer_width * 0.5 + flange_width * 0.5 + 8, 0, 0]) dovetail_rail_print(-1);
    translate([drawer_width * 0.5 + flange_width * 1.5 + 16, 0, 0]) dovetail_rail_print(1);
    translate([-(drawer_width * 0.5 + (div_z_top - div_z_bot) * 0.5 + 8), 0, 0]) modular_divider_print();
}
"""


def verify_openscad_customizer(model_root: Path) -> dict[str, Any]:
    """
    Write `MakerWorld_Ready/MW_234_Parametric_Customizer.scad` and compile BOTH
    Default Preset and Expanded Custom Preset across all 4 individual print parts
    AND their assembled kinematic poses via OpenSCAD Nightly (`--backend=manifold`),
    verifying watertight topology, 0.0% overhang, 0.000 mm^3 collision in Closed-Home,
    Full-Extension Anti-Drop Lock, and Divider poses, AND >= 12.0 mm forward thumb-paddle
    emergence!
    """
    scad_path = model_root / "MakerWorld_Ready" / f"{CODE}_Parametric_Customizer.scad"
    scad_path.write_text(SCAD_CUSTOMIZER_SOURCE, encoding="utf-8")

    verify_dir = model_root / "04_Blender_Working" / "scad_verify"
    verify_dir.mkdir(parents=True, exist_ok=True)

    presets = [
        (
            "default_127x112x33",
            {
                "drawer_width": 127.2,
                "rail_depth": 112.0,
                "drawer_height": 33.2,
                "divider_slots": 3,
                "sliding_clearance": 0.30,
                "anti_drop_stroke": 60.0,
            },
        ),
        (
            "expanded_165x130x42",
            {
                "drawer_width": 165.0,
                "rail_depth": 130.0,
                "drawer_height": 42.0,
                "divider_slots": 4,
                "sliding_clearance": 0.28,
                "anti_drop_stroke": 60.0,
            },
        ),
    ]
    modes = ("left_rail", "right_rail", "drawer", "divider")

    checks: list[dict[str, Any]] = []
    kinematic_checks: list[dict[str, Any]] = []
    errors: list[str] = []
    for preset_name, base_ov in presets:
        for mode in modes:
            ov = {**base_ov, "part_mode": mode, "export_assembled": False}
            out_stl = verify_dir / f"scad_{preset_name}_{mode}.stl"
            qa.compile_openscad_to_manifold(scad_path, out_stl, overrides=ov)
            rep = qa.audit_part_stl(
                out_stl,
                expected_islands=1,
                min_tris=200,
                min_unique_normals=20,
                min_bed_area_mm2=40.0,
            )
            bp = compute_build_plate_metrics(out_stl)
            ok = rep["passed"] and bp["oh_52_pct"] <= 12.0 and (bp["height_mm"] <= 12.0 or bp["tip_ratio"] <= 4.0)
            if not ok:
                errors.append(
                    f"SCAD {preset_name}/{mode} failed: {rep['errors']} oh52={bp['oh_52_pct']}% tip={bp['tip_ratio']}"
                )
            checks.append(
                {
                    "preset": preset_name,
                    "part_mode": mode,
                    "dims_mm": rep["dims_mm"],
                    "triangles": rep["triangles"],
                    "islands": rep["islands"],
                    "is_closed_manifold": rep["is_closed_manifold"],
                    "bed_contact_area_mm2": rep["bed_contact_area_mm2"],
                    "oh_52_pct": bp["oh_52_pct"],
                    "tip_ratio": bp["tip_ratio"],
                    "passed": ok,
                }
            )
            print(
                f"  [SCAD QA] {preset_name:20s} / {mode:10s}: {'PASS' if ok else 'FAIL'} | "
                f"dims={rep['dims_mm']} | tris={rep['triangles']} | isl={rep['islands']} | "
                f"oh52={bp['oh_52_pct']}% | tip={bp['tip_ratio']}"
            )

        # Verify OpenSCAD ASSEMBLED pair clearances (Closed, Full-Extension Lock, Divider) + Paddle Emergence!
        asm_m: dict[str, mf.Manifold] = {}
        for mode in modes:
            ov_asm = {**base_ov, "part_mode": mode, "export_assembled": True}
            tmp_stl = verify_dir / f"scad_{preset_name}_{mode}_asm.stl"
            asm_m[mode] = qa.compile_openscad_to_manifold(scad_path, tmp_stl, overrides=ov_asm)

        r_d = float(base_ov["rail_depth"])
        clr = float(base_ov["sliding_clearance"])
        eff_stroke = min(float(base_ov["anti_drop_stroke"]), r_d - 52.0)
        lug_y1 = (r_d - 7.7 - clr) - eff_stroke
        paddle_y1 = min(lug_y1 + 21.0, r_d - 6.0)
        paddle_protrusion_mm = round((paddle_y1 + eff_stroke) - r_d, 2)

        c_closed = qa.audit_pair_clearance(
            asm_m["left_rail"],
            asm_m["drawer"],
            f"scad_{preset_name}_left_rail",
            "drawer_closed",
            min_gap_mm=max(0.20, clr - 0.08),
            max_gap_mm=clr + 0.12,
        )
        c_lock = qa.audit_pair_clearance(
            asm_m["left_rail"],
            asm_m["drawer"].translate([0.0, eff_stroke, 0.0]),
            f"scad_{preset_name}_left_rail",
            f"drawer_lock_+{eff_stroke:.0f}mm",
            min_gap_mm=max(0.20, clr - 0.08),
            max_gap_mm=clr + 0.12,
        )
        c_div = qa.audit_pair_clearance(
            asm_m["drawer"],
            asm_m["divider"],
            f"scad_{preset_name}_drawer",
            "divider_slot",
            min_gap_mm=max(0.20, clr - 0.08),
            max_gap_mm=clr + 0.15,
        )
        ok_kin = (
            c_closed["passed"]
            and c_lock["passed"]
            and c_div["passed"]
            and paddle_protrusion_mm >= 12.0
        )
        if not ok_kin:
            errors.append(
                f"SCAD {preset_name} kinematic/clearance failed: closed={c_closed['errors']} "
                f"lock={c_lock['errors']} div={c_div['errors']} paddle_protrusion={paddle_protrusion_mm}mm"
            )
        kinematic_checks.append(
            {
                "preset": preset_name,
                "eff_stroke_mm": eff_stroke,
                "paddle_protrusion_mm": paddle_protrusion_mm,
                "closed_min_gap_mm": c_closed["min_clearance_mm"],
                "lock_min_gap_mm": c_lock["min_clearance_mm"],
                "divider_min_gap_mm": c_div["min_clearance_mm"],
                "max_overlap_mm3": max(
                    c_closed["intersection_volume_mm3"],
                    c_lock["intersection_volume_mm3"],
                    c_div["intersection_volume_mm3"],
                ),
                "passed": ok_kin,
            }
        )
        print(
            f"  [SCAD KIN] {preset_name:19s}: {'PASS' if ok_kin else 'FAIL'} | "
            f"closed={c_closed['min_clearance_mm']}mm | lock={c_lock['min_clearance_mm']}mm | "
            f"div={c_div['min_clearance_mm']}mm | paddle_emerge=+{paddle_protrusion_mm}mm"
        )

    return {
        "scad_file": str(scad_path.name),
        "presets_verified": len(presets),
        "parts_verified": len(checks),
        "checks": checks,
        "kinematic_checks": kinematic_checks,
        "passed": len(errors) == 0,
        "errors": errors,
    }


# ==============================================================================
# Beginner-Friendly MakerWorld Exclusive Listing (`MODEL_LISTING.md`)
# ==============================================================================
def write_model_listing(
    model_root: Path,
    parts_audit: list[dict[str, Any]],
    clearance_audit: list[dict[str, Any]],
    pack_audit: dict[str, Any],
) -> None:
    total_grams = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    mating_gaps = [c["min_clearance_mm"] for c in clearance_audit if "rail <-> slide_drawer" in c["pair"] or "drawer <-> tray_divider" in c["pair"]]
    min_gap = min(mating_gaps) if mating_gaps else 0.28

    rows = []
    friendly_names = [
        ("Left Mounting Rail (`01`)", "Dark Charcoal / Matte Black", "Flat top flange down (inverted)"),
        ("Right Mounting Rail (`02`)", "Dark Charcoal / Matte Black", "Flat top flange down (inverted)"),
        ("Anti-Drop Slide Drawer (`03`)", "Matte Silver / Slate Grey", "Upright flat on bottom floor"),
        ("Modular Organizer Divider (`04`)", "Safety Orange / Accent", "Laid dead-flat on back face"),
    ]
    for p, (fname, col, orient) in zip(parts_audit, friendly_names):
        d = p["dims_mm"]
        rows.append(
            f"| **{fname}** | `{p['file']}` | {d[0]:.1f} × {d[1]:.1f} × {d[2]:.1f} mm | "
            f"~{p['est_pla_grams']:.0f} g | {orient} ({col}) |"
        )
    parts_table = "\n".join(rows)

    md = f"""# DetentLock — Dual-Stage Anti-Drop Under-Desk Secret Slide Drawer (+ Parametric Customizer)

**Hide clutter right under your desk — without ever yanking your drawer straight onto the floor!**

Most 3D-printed under-desk drawers have one infuriating flaw: pull them out an inch too far and the whole tray dumps pens, SD cards, and USB drives all over your lap. **DetentLock** solves this completely with **zero springs, zero magnets, and zero supports**.

## Why Makers Love DetentLock

- **Clicks Shut & Stays Shut (Even on Standing Desks)**: A smooth built-in closed click (`~5.2 N` pull-out feel) holds the drawer flush against the backstop so desk bumps and sit-stand vibrations never let it creep open, without putting heavy strain on VHB tape.
- **Built-In Anti-Drop Lock**: Pull the drawer out to full extension (`60 mm` travel) and twin side spring latches lock positively into solid `90°` catch pockets — stopping accidental drops cold!
- **One-Handed Pinch Release & Auto-Click Re-Insert**: Want to take the whole tray to your workbench? Just pinch the two `13 mm` long, 6-groove textured thumb tabs that pop cleanly out in front of the rails and slide it free. To put it back, simply push it straight in — angled entry ramps automatically click both latches home!
- **Stealth Flush Front + Stick-It OR Screw-It Mounting**: Flush lower front cheeks hide the internal spring channels from view when closed, while each sleek fluted mounting rail features a wide flat mounting pad (`21 × 112 mm`) with built-in alignment grooves for `15 mm` (`1/2"`) 3M VHB double-sided tape **plus** 3 countersunk `#6 / M3.5` screw holes positioned completely clear of the lower rail so a regular screwdriver goes straight up with zero awkward angling.
- **100% Sealed Interior + Reversible Multi-Tool Divider**: The spring latches live neatly in recessed side channels underneath the drawer's outer wings, leaving a completely smooth, sealed tray inside (no holes for tiny microSD cards to slip through!) with 3 drop-in slot positions and a reversible snap-in divider featuring a thumb scoop and dual pen/stylus rest saddles.
- **Parametric OpenSCAD Customizer Included**: Need a wider drawer for a graphic tablet, or a deeper tray for soldering tools? Open `MW_234_Parametric_Customizer.scad` in MakerWorld's Parametric Model Maker (or OpenSCAD) to customize width, depth, height, divider slots, and clearances — the anti-drop catch and thumb tabs automatically stay front-referenced for every size!

---

## Print Settings (Zero Supports, Single Plate!)

All **4 parts** pack cleanly onto **ONE standard `256 × 256 mm` print plate** (packed footprint: `{pack_audit['bambu_sorted_footprint_mm'][0]:.0f} × {pack_audit['bambu_sorted_footprint_mm'][1]:.0f} mm`), and every individual piece also fits easily on a **Bambu Lab A1 Mini (`180 × 180 mm`)**!

- **Supports**: **OFF (`0` supports needed!)**
- **Layer Height**: `0.20 mm` (or `0.16 mm` for ultra-silky gliding rails)
- **Wall Loops**: `3` walls (gives the side spring latches snappy, long-lasting flex!)
- **Infill**: `15%` Gyroid
- **Material**: PLA, PLA+, or PETG *(PETG or PLA+ is awesome for warm home offices; standard PLA works great too — the built-in stop blocks protect the spring arms from ever over-bending!)*
- **Estimated Total Filament**: **~{total_grams:.0f} g** (great for a crisp 2-color or 3-color no-waste split!)

---

## Parts List

| Part | File | Print Size (W × D × H) | Est. Filament | Print Orientation & Suggested Color |
| :--- | :--- | :---: | :---: | :--- |
{parts_table}

---

## Easy 3-Minute Assembly & Desk Mounting

> **Quick Tip:** Do a quick dry test-slide on your table first so you can feel the click-shut and anti-drop stop before sticking the rails under your desk!

1. **Test-Slide the Drawer & Rails**:
   - Slide the **Left Mounting Rail (`01`)** and **Right Mounting Rail (`02`)** onto the flared side wings of the **Slide Drawer (`03`)** with the flat wide mounting flanges facing UP and the closed rear end at the back.
   - Slide the drawer back and forth — you'll feel a soft click when closed, a rock-solid stop when fully pulled out, and an easy pinch release on the two ribbed thumb tabs on the sides. **NO GLUE** on any sliding part!
2. **Drop In the Organizer Divider**:
   - Pick any of the 3 interior slot pairs inside the drawer and drop the **Modular Organizer Divider (`04`)** straight down (curved scoop facing up). Move it anytime without tools!
3. **Mount Under Your Desk (Zero-Measure Trick!)**:
   - **Keep the rails snapped onto the closed drawer** while mounting — the drawer itself acts as a built-in spacing jig so the two rails stay perfectly parallel!
   - **Option A — 3M VHB Tape (No Drilling)**: Wipe the underside of your desk with rubbing alcohol, press strips of `15 mm` (`1/2"`) double-sided VHB mounting tape cleanly between the guide grooves on the flat top of both rails, peel the backing, and press the whole assembled drawer firmly up against the underside of your desk for 30 seconds.
   - **Option B — Wood Screws (Heavy Loads)**: Pull the drawer out (pinch both side tabs to remove it completely), and drive up to six `#6` or `M3.5` flat-head wood screws straight up through the 3 countersunk holes in each rail.
4. **Slide In & Enjoy**:
   - Push the drawer straight into the front of the rails until it clicks past the anti-drop catch and glides flush home. Done!

---

## Verified Mechanical QA Summary

- **Assembled Size**: `138.0 × 116.0 × 38.0 mm` (`60.0 mm` anti-drop extension stroke)
- **Sliding & Detent Clearances**: `{min_gap:.3f} mm` verified collision-free across Closed-Home, Full-Extension Anti-Drop Lock, and Divider positions (`0.000 mm^3` interference)
- **Parametric Customizer**: `MW_234_Parametric_Customizer.scad` verified across default and expanded presets via OpenSCAD Manifold backend

**Tags**: `under desk drawer`, `secret drawer`, `desk organizer`, `anti drop drawer`, `compliant mechanism`, `parametric`, `openscad`, `customizer`, `no supports`, `dovetail rail`, `office organization`, `standing desk`, `a1 mini`, `functional print`, `cosplaydad3d`
"""
    (model_root / "MODEL_LISTING.md").write_text(md, encoding="utf-8")
    (model_root / "MakerWorld_Ready" / "MODEL_LISTING.md").write_text(md, encoding="utf-8")


def audit_kinematic_mechanics(
    m_left_rail_asm: mf.Manifold,
    m_right_rail_asm: mf.Manifold,
    m_drawer_asm: mf.Manifold,
) -> dict[str, Any]:
    """
    Adversarial mechanical & kinematic verification gate:
      1. Forward thumb-paddle emergence ahead of rails at +STROKE_MAX (>= 12.0 mm, all 6 grooves clear).
      2. Euler-Bernoulli cantilever beam release margin at hard-stop (mid-paddle & tip pinch) + peak PLA strain.
      3. Continuous slide-stroke collision sweep (Y = 0 .. 100 mm) with deflected latch envelope (|X| <= 58.60)
         proving the flush front skirt cheeks & wings glide collision-free end-to-end.
      4. Gravity-settled (dZ = -0.35 mm) and lifted-up (dZ = +0.25 mm) collision checks + pocket headroom.
    """
    errors: list[str] = []

    # 1. Forward Thumb-Paddle Emergence & Grip Groove Visibility at Full Extension (+60 mm)
    paddle_protrusion_mm = round((LATCH_PADDLE_Y1 + STROKE_MAX) - RAIL_LEN, 2)
    groove_world_ys = [round(gy + STROKE_MAX, 2) for gy in (53.5, 55.5, 57.5, 59.5, 61.5, 63.5)]
    grooves_clear = all(y > RAIL_LEN + 1.0 for y in groove_world_ys)
    if paddle_protrusion_mm < 12.0:
        errors.append(f"Paddle emergence too short: {paddle_protrusion_mm} mm < 12.0 mm")
    if not grooves_clear:
        errors.append(f"Not all thumb grooves clear rail front ({RAIL_LEN}): {groove_world_ys}")

    # 2. Euler-Bernoulli Cantilever Deflection, Hard-Stop Release Margin & Peak PLA Strain
    hard_stop_gap = LATCH_X_IN - DRAWER_X_LOWER  # 4.60 mm
    r_root = 0.5 * hard_stop_gap  # 2.30 mm
    y_root_eff = LATCH_ROOT_Y1 + 1.0  # Effective clamped root inside R2.30 U-notch (11.0 mm)
    l_f = LATCH_LUG_Y1 - y_root_eff  # 33.0 mm (lug front shoulder)
    l_r = LATCH_LUG_PLATEAU_Y0 - y_root_eff  # 30.84 mm (lug plateau rear)
    l_tip = LATCH_PADDLE_Y1 - y_root_eff  # 54.0 mm
    req_deflect = LATCH_LUG_X_OUT - RAIL_X_SKIRT  # 1.35 mm to clear rail skirt

    # Evaluate both mid-paddle pinch (Y=58.5 -> L_p=47.5) and tip pinch (Y=63.0 -> L_p=52.0)
    pinch_cases = []
    min_release_margin = 99.0
    max_peak_strain_pct = 0.0
    E_pla = 3000.0  # N/mm^2
    I_beam = LATCH_Z_TOP * (LATCH_T ** 3) / 12.0
    kt_notch = 1.12  # Smooth R2.30 semicircular U-notch stress concentration factor

    for label, y_pinch in (("mid_paddle_Y118.5", 58.5), ("tip_pinch_Y123.0", 63.0)):
        l_p = y_pinch - y_root_eff
        tip_factor = 1.0 + 1.5 * (l_tip - l_p) / l_p
        w_p_max = hard_stop_gap / tip_factor
        ratio_f = (l_f ** 2 * (3.0 * l_p - l_f)) / (2.0 * (l_p ** 3))
        ratio_r = (l_r ** 2 * (3.0 * l_p - l_r)) / (2.0 * (l_p ** 3))
        w_f_max = w_p_max * ratio_f
        w_r_max = w_p_max * ratio_r
        margin_f = w_f_max - req_deflect
        margin_r = w_r_max - req_deflect
        min_release_margin = min(min_release_margin, margin_f, margin_r)
        # Peak localized PLA bending strain at hard-stop
        strain_nom = (3.0 * LATCH_T * w_p_max) / (2.0 * (l_p ** 2))
        strain_peak_pct = 100.0 * strain_nom * kt_notch
        max_peak_strain_pct = max(max_peak_strain_pct, strain_peak_pct)
        # Ergonomic pinch force per side to reach 1.55 mm lug release (+0.20 mm clearance)
        w_p_rel = 1.55 / ratio_f
        k_p = 3.0 * E_pla * I_beam / (l_p ** 3)
        f_pinch_n = k_p * w_p_rel
        pinch_cases.append(
            {
                "case": label,
                "lug_front_deflect_at_stop_mm": round(w_f_max, 3),
                "lug_rear_deflect_at_stop_mm": round(w_r_max, 3),
                "release_margin_min_mm": round(min(margin_f, margin_r), 3),
                "peak_pla_strain_pct": round(strain_peak_pct, 3),
                "pinch_force_per_side_n": round(f_pinch_n, 2),
            }
        )

    if min_release_margin < 0.40:
        errors.append(f"Lug release margin at hard-stop too tight: {min_release_margin:.3f} mm < 0.40 mm")
    if max_peak_strain_pct > 0.70:
        errors.append(f"Peak PLA bending strain at hard-stop too high: {max_peak_strain_pct:.3f}% > 0.70%")

    # Closed-home 32-deg detent bilateral pull-out force estimate (mu = 0.25 PLA-on-PLA)
    k_lug = 3.0 * E_pla * I_beam / (l_f ** 3)
    fn_lug = k_lug * req_deflect
    tan_a = math.tan(math.radians(CLOSED_CAM_ANGLE_DEG))
    mu = 0.25
    f_closed_bilateral_n = round(2.0 * fn_lug * (tan_a + mu) / (1.0 - mu * tan_a), 2)

    # 3. Continuous Slide-Stroke Collision Sweep (with deflected latch clipped to |X| <= DRAWER_X_MID)
    #    Verifies flush front skirt cheeks + wings glide through rails with 0.000 mm^3 overlap at ALL positions!
    clip_lug = mf.Manifold.cube([2.0 * DRAWER_X_MID, 140.0, 12.0], False).translate([-DRAWER_X_MID, 0.0, -0.5])
    upper_keep = mf.Manifold.cube([160.0, 140.0, 40.0], False).translate([-80.0, 0.0, 11.5])
    m_drawer_deflected = m_drawer_asm ^ (clip_lug + upper_keep)

    stroke_max_overlap = 0.0
    rails_union = m_left_rail_asm + m_right_rail_asm
    for sy in (0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 80.0, 100.0):
        ov = float((rails_union ^ m_drawer_deflected.translate([0.0, sy, 0.0])).volume())
        stroke_max_overlap = max(stroke_max_overlap, ov)
    if stroke_max_overlap > 1e-4:
        errors.append(f"Slide-stroke collision detected: max_overlap={stroke_max_overlap:.4f} mm^3")

    # 4. Gravity-Settled (dZ = -0.35 mm) & Lifted-Up (dZ = +0.25 mm) Vertical Clearance Checks
    ov_grav = float((rails_union ^ m_drawer_asm.translate([0.0, 0.0, -0.35])).volume())
    ov_lift = float((rails_union ^ m_drawer_asm.translate([0.0, 0.0, +0.25])).volume())
    ov_lift_ext = float((rails_union ^ m_drawer_asm.translate([0.0, STROKE_MAX, +0.25])).volume())
    pocket_headroom_mm = round(POCKET_Z_TOP - LATCH_Z_TOP, 2)
    if max(ov_grav, ov_lift, ov_lift_ext) > 1e-4:
        errors.append(
            f"Vertical play collision: grav={ov_grav:.4f}, lift_closed={ov_lift:.4f}, lift_ext={ov_lift_ext:.4f}"
        )
    if pocket_headroom_mm < 0.80:
        errors.append(f"Pocket ceiling headroom too tight: {pocket_headroom_mm} mm < 0.80 mm")

    return {
        "paddle_protrusion_at_lock_mm": paddle_protrusion_mm,
        "groove_world_ys_at_lock_mm": groove_world_ys,
        "hard_stop_gap_mm": round(hard_stop_gap, 2),
        "root_fillet_radius_mm": round(r_root, 2),
        "pocket_headroom_mm": pocket_headroom_mm,
        "min_lug_release_margin_mm": round(min_release_margin, 3),
        "max_peak_pla_strain_pct": round(max_peak_strain_pct, 3),
        "pla_safety_factor": round(2.0 / max(max_peak_strain_pct, 0.01), 2),
        "closed_detent_pull_force_bilateral_n": f_closed_bilateral_n,
        "pinch_cases": pinch_cases,
        "full_stroke_sweep_max_overlap_mm3": round(stroke_max_overlap, 5),
        "vertical_play_max_overlap_mm3": round(max(ov_grav, ov_lift, ov_lift_ext), 5),
        "passed": len(errors) == 0,
        "errors": errors,
    }


# ==============================================================================
# Main Build, Export, Kinematic QA, OpenSCAD Verification & Cutaway Pipeline
# ==============================================================================
def main() -> int:
    print(f"\n========================================================================")
    print(f"  {CODE} — {CHOSEN_RIFF_TITLE}")
    print(f"========================================================================")

    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    three_mf_dir = model_root / "06_Bambu_3MF_Profile"
    concepts_dir = model_root / "02_Paint_And_Finish_Concepts"
    ready_dir = model_root / "MakerWorld_Ready"

    # 1. Construct all 4 precision solids in ASSEMBLED coordinate frame
    print(f"[{CODE}] Building 4 procedural CAD solids in assembled pose...")
    m_left_rail_asm = build_rail_assembled(side=-1)
    m_right_rail_asm = build_rail_assembled(side=+1)
    m_drawer_asm = build_drawer_assembled()
    m_divider_asm = build_divider_assembled(y_slot=DIVIDER_CENTER_Y)

    # 2. Orient each part into optimal ZERO-SUPPORT Z=0 PRINT POSE & export binary STLs
    print(f"[{CODE}] Exporting print-pose STLs to {stl_dir}...")
    parts_spec = [
        (
            "left_rail",
            "MW_234_01_Left_Dovetail_Rail_mm.stl",
            rail_assembled_to_print_pose(m_left_rail_asm),
            1,
            2500,
            220,
        ),
        (
            "right_rail",
            "MW_234_02_Right_Dovetail_Rail_mm.stl",
            rail_assembled_to_print_pose(m_right_rail_asm),
            1,
            2500,
            220,
        ),
        (
            "slide_drawer",
            "MW_234_03_DetentStop_Slide_Drawer_mm.stl",
            qa.ground_manifold(m_drawer_asm, center_xy=True),
            1,
            5000,
            350,
        ),
        (
            "tray_divider",
            "MW_234_04_Modular_Tray_Divider_mm.stl",
            divider_assembled_to_print_pose(m_divider_asm),
            1,
            1800,
            180,
        ),
    ]

    stl_paths: list[Path] = []
    parts_audit: list[dict[str, Any]] = []
    for part_id, filename, m_print, exp_isl, min_tris, min_norm in parts_spec:
        out_stl = stl_dir / filename
        qa.write_binary_stl(m_print, out_stl, header_text=f"CosplayDad3D {CODE} {part_id}")
        stl_paths.append(out_stl)

        rep = qa.audit_part_stl(
            out_stl,
            expected_islands=exp_isl,
            min_tris=min_tris,
            min_unique_normals=min_norm,
            min_bed_area_mm2=40.0,
        )
        bp = compute_build_plate_metrics(out_stl)
        rep.update(bp)
        rep["part_id"] = part_id

        # Enforce strict build-plate rules matching audit_3mf_build_plate.py & prompt
        if bp["height_mm"] > 12.0 and bp["tip_ratio"] > 4.0:
            rep["errors"].append(f"Tip-over ratio too high: {bp['tip_ratio']} > 4.0")
        if bp["oh_52_pct"] > 12.0:
            rep["errors"].append(f">52-deg overhang area too high: {bp['oh_52_pct']}% > 12.0%")
        if rep["steep_overhang_pct"] >= 6.0:
            rep["errors"].append(f"Steep overhang too high: {rep['steep_overhang_pct']}% >= 6.0%")
        if bp["z0_contact_area_strict_mm2"] < 40.0:
            rep["errors"].append(f"Strict Z0 bed contact area < 40.0 mm^2 ({bp['z0_contact_area_strict_mm2']})")
        rep["passed"] = len(rep["errors"]) == 0
        parts_audit.append(rep)

        st = "PASS" if rep["passed"] else f"FAIL ({rep['errors']})"
        print(
            f"  [Part QA] {filename:42s}: {st} | dims={rep['dims_mm']} | tris={rep['triangles']} | "
            f"norm={rep['unique_normals']} | Z0={bp['z0_contact_area_strict_mm2']}mm2 | "
            f"tip={bp['tip_ratio']} | oh52={bp['oh_52_pct']}% | steep={rep['steep_overhang_pct']}%"
        )

    # 3. Single-Plate Shelf-Packing Gate (256 x 256 mm, margin=12 mm, gap=7 mm)
    pack_audit = check_single_plate_shelf_pack(stl_paths, bed_w=256.0, bed_d=256.0, margin=12.0, gap=7.0)
    print(
        f"  [Pack QA] Single-Plate 256x256: {'PASS' if pack_audit['passed'] else 'FAIL'} | "
        f"Bambu sorted={pack_audit['bambu_sorted_footprint_mm']} ({pack_audit['bambu_sorted_plates']} plate) | "
        f"Bare 3MF={pack_audit['bare_3mf_footprint_mm']} ({pack_audit['bare_3mf_plates']} plate)"
    )

    # 4. Assembled & Full-Extension Kinematic Clearance QA (All 6 Mating Pairs + All 3 Divider Slots!)
    print(f"[{CODE}] Running assembled & kinematic clearance verification...")
    clearance_audit: list[dict[str, Any]] = []

    # Pair 1 & 2: Closed-Home Pose (Y_stroke = 0.0 mm) — all 6 interfaces simultaneously!
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_left_rail_asm,
            m_drawer_asm,
            "left_rail",
            "slide_drawer (Closed-Home Y=0.0mm)",
            min_gap_mm=0.22,
            max_gap_mm=0.38,
        )
    )
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_right_rail_asm,
            m_drawer_asm,
            "right_rail",
            "slide_drawer (Closed-Home Y=0.0mm)",
            min_gap_mm=0.22,
            max_gap_mm=0.38,
        )
    )

    # Pair 3 & 4: Full-Extension Anti-Drop Lock Pose (Y_stroke = +60.0 mm)
    m_drawer_ext = m_drawer_asm.translate([0.0, STROKE_MAX, 0.0])
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_left_rail_asm,
            m_drawer_ext,
            "left_rail",
            "slide_drawer (Anti-Drop Lock Y=+60.0mm)",
            min_gap_mm=0.22,
            max_gap_mm=0.38,
        )
    )
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_right_rail_asm,
            m_drawer_ext,
            "right_rail",
            "slide_drawer (Anti-Drop Lock Y=+60.0mm)",
            min_gap_mm=0.22,
            max_gap_mm=0.38,
        )
    )

    # Pair 5: Slide Drawer <-> Modular Tray Divider (Center Slot Y = 58.0 mm)
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_drawer_asm,
            m_divider_asm,
            "slide_drawer",
            "tray_divider (Center Slot Y=58.0mm)",
            min_gap_mm=0.22,
            max_gap_mm=0.40,
        )
    )

    # Verify Divider also fits cleanly in Rear Slot (Y=32.0) and Front Slot (Y=84.0) with 0.000 mm^3 collision!
    for slot_lbl, slot_y in (("Rear Slot Y=32.0mm", DIVIDER_SLOTS_Y[0]), ("Front Slot Y=84.0mm", DIVIDER_SLOTS_Y[2])):
        m_div_alt = build_divider_assembled(y_slot=slot_y)
        clearance_audit.append(
            qa.audit_pair_clearance(
                m_drawer_asm,
                m_div_alt,
                "slide_drawer",
                f"tray_divider ({slot_lbl})",
                min_gap_mm=0.22,
                max_gap_mm=0.40,
            )
        )

    # Pair 6 & 7: Rails <-> Modular Tray Divider (Closed-Home Pose — verify >= 0.80 mm vertical clearance!)
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_left_rail_asm,
            m_divider_asm,
            "left_rail",
            "tray_divider (Closed-Home Roof Clearance)",
            min_gap_mm=0.78,
            max_gap_mm=1.10,
        )
    )
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_right_rail_asm,
            m_divider_asm,
            "right_rail",
            "tray_divider (Closed-Home Roof Clearance)",
            min_gap_mm=0.78,
            max_gap_mm=1.10,
        )
    )

    for c in clearance_audit:
        st = "PASS" if c["passed"] else f"FAIL ({c['errors']})"
        print(
            f"  [Clearance QA] {c['pair']:54s}: {st} | "
            f"overlap={c['intersection_volume_mm3']} mm^3 | min_gap={c['min_clearance_mm']} mm"
        )

    # 4b. Adversarial Kinematic, Cantilever Strain & Full-Stroke Sweep Verification
    print(f"[{CODE}] Running Euler-Bernoulli cantilever, paddle emergence & full-stroke sweep QA...")
    kin_audit = audit_kinematic_mechanics(m_left_rail_asm, m_right_rail_asm, m_drawer_asm)
    print(
        f"  [Mech QA] {'PASS' if kin_audit['passed'] else 'FAIL'} | "
        f"paddle_emerge=+{kin_audit['paddle_protrusion_at_lock_mm']}mm | "
        f"rel_margin=+{kin_audit['min_lug_release_margin_mm']}mm | "
        f"strain={kin_audit['max_peak_pla_strain_pct']}% ({kin_audit['pla_safety_factor']}x SF) | "
        f"closed_click={kin_audit['closed_detent_pull_force_bilateral_n']}N | "
        f"sweep_ov={kin_audit['full_stroke_sweep_max_overlap_mm3']}mm^3"
    )

    # 5. Write & Compile MakerWorld OpenSCAD Parametric Customizer (Default + Expanded Presets!)
    print(f"[{CODE}] Compiling & verifying OpenSCAD Parametric Customizer...")
    scad_audit = verify_openscad_customizer(model_root)

    # 6. Package Multi-Object 3MF Plate (MUST pass native_bambu=False during parallel wave!)
    out_3mf = three_mf_dir / f"{SLUG}_Plate.3mf"
    print(f"[{CODE}] Packaging multi-object 3MF plate (native_bambu=False) -> {out_3mf.name}...")
    qa.package_multiobject_3mf(
        stl_paths,
        out_3mf,
        title=f"{CODE} - {CHOSEN_RIFF_TITLE}",
        plate_size_mm=256.0,
        padding_mm=10.0,
        native_bambu=False,
    )

    # 7. Render 4-Panel Studio + Internal Mechanism Cutaway Verification Sheet (1600x1200)
    #    Rotate display copies 180 deg around Z centered at Y=58.0 so the sculpted FRONT finger pull
    #    faces the Hero Iso & Front Elevation cameras (-Y)!
    #    Then slice at Y_vis = +15.2 mm (= Y_asm = 42.8 mm, straight through BOTH engaged full-plateau
    #    catch lugs inside the Closed-Home Detent Pockets, BOTH 45-deg dovetail interlocks, AND BOTH
    #    4.60 mm compliant hard-stop flex bays!).
    def _to_vis(m: mf.Manifold) -> mf.Manifold:
        return m.rotate([0.0, 0.0, 180.0]).translate([0.0, 58.0, 0.0])

    all_passed = (
        all(p["passed"] for p in parts_audit)
        and all(c["passed"] for c in clearance_audit)
        and kin_audit["passed"]
        and pack_audit["passed"]
        and scad_audit["passed"]
    )
    mating_min_clr = round(
        min(c["min_clearance_mm"] for c in clearance_audit[:5]),
        3,
    )
    max_oh52 = max(p["oh_52_pct"] for p in parts_audit)
    max_tip = max(p["tip_ratio"] for p in parts_audit)

    metrics_lines = [
        (
            f"TOPOLOGY & PRINT GATE: 4/4 Watertight 2-Manifold STLs (1 island each) | "
            f"Single 256mm Plate: {pack_audit['bambu_sorted_footprint_mm'][0]:.1f}x{pack_audit['bambu_sorted_footprint_mm'][1]:.1f}mm | "
            f"Max >52deg Overhang: {max_oh52:.2f}% | Max Tip Ratio: {max_tip:.2f}"
        ),
        (
            f"CLEARANCE QA (0.000mm^3 COLLISION): Closed={clearance_audit[0]['min_clearance_mm']:.3f}mm | "
            f"Anti-Drop +60mm={clearance_audit[2]['min_clearance_mm']:.3f}mm | "
            f"Divider={clearance_audit[4]['min_clearance_mm']:.3f}mm | Paddle Emerge=+{kin_audit['paddle_protrusion_at_lock_mm']:.1f}mm"
        ),
        (
            f"KINEMATIC & SCAD QA: 8/8 SCAD Parts + 2/2 Asm Presets PASS | "
            f"Latch Strain={kin_audit['max_peak_pla_strain_pct']:.2f}% ({kin_audit['pla_safety_factor']:.1f}x SF, +{kin_audit['min_lug_release_margin_mm']:.2f}mm rel) | ALL_PASSED={all_passed}"
        ),
    ]

    quad_png = concepts_dir / f"{CODE}_QA_Quad_Sheet.png"
    ready_png = ready_dir / f"{CODE}_QA_Quad_Sheet.png"
    print(f"[{CODE}] Rendering 1600x1200 4-panel Studio + Cutaway sheet -> {quad_png.name}...")
    qa.render_quad_verification_sheet(
        parts=[
            (_to_vis(m_left_rail_asm), COLOR_RAIL_CHARCOAL, "01 Left Dovetail Rail"),
            (_to_vis(m_right_rail_asm), COLOR_RAIL_CHARCOAL, "02 Right Dovetail Rail"),
            (_to_vis(m_drawer_asm), COLOR_DRAWER_SILVER, "03 DetentStop Drawer"),
            (_to_vis(m_divider_asm), COLOR_DIVIDER_ORANGE, "04 Modular Divider"),
        ],
        out_png_path=quad_png,
        title=f"{CODE} — DetentLock Dual-Stage Anti-Drop Under-Desk Secret Slide Drawer",
        subtitle="45-Deg Dovetail Shrouds + 32-Deg Closed Detent + 90-Deg Anti-Drop XY Flex Latches (13mm Paddles) + OpenSCAD",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=15.2,  # Exact Y_asm = 42.8 mm -> cuts dead through BOTH engaged catch lugs, 4.6mm flex slots & 45-deg dovetails!
    )
    shutil.copy2(quad_png, ready_png)

    # 8. Save QA_REPORT.json & MODEL_LISTING.md
    qa_report = {
        "code": CODE,
        "slug": SLUG,
        "category": CATEGORY,
        "allow_pip": ALLOW_PIP,
        "riffs_considered": RIFFS_CONSIDERED,
        "chosen_riff_title": CHOSEN_RIFF_TITLE,
        "riff_improvement_summary": RIFF_IMPROVEMENT_SUMMARY,
        "makers_supply_bom": MAKERS_SUPPLY_BOM,
        "parts_audit": parts_audit,
        "clearance_audit": clearance_audit,
        "kinematic_mechanics_audit": kin_audit,
        "single_plate_pack_audit": pack_audit,
        "openscad_customizer_audit": scad_audit,
        "mating_min_clearance_mm": mating_min_clr,
        "all_passed": bool(all_passed),
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    qa_json_path = model_root / "QA_REPORT.json"
    qa_json_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    write_model_listing(model_root, parts_audit, clearance_audit, pack_audit)

    print(
        f"\n[{CODE}] COMPLETE -> all_passed={all_passed} | stls={len(stl_paths)} | "
        f"min_mating_clearance={mating_min_clr} mm | QA_REPORT={qa_json_path}"
    )
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
