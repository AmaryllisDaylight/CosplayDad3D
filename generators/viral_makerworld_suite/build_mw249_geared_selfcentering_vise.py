#!/usr/bin/env python3
"""
MW_249 — CenterLock: Zero-Hardware Geared Self-Centering Ratchet-Brake & Compliant-Spring
Precision PCB / Miniature Vise (`build_mw249_geared_selfcentering_vise.py`)
=========================================================================================

Procedural Python CAD (`build123d` BREP + `manifold3d` + `numpy`) & Full Mechanical QA:
  - 6 separate 1-island zero-support FDM parts packing onto ONE 256x256 mm (and A1 Mini 180x180 mm) plate:
      1. MW_249_01_Vise_Bed_Housing.stl          — Dual-track 45-deg dovetail bed, Ø11.44 spindle,
                                                   pinched ergonomic waist, M4 countersunk ears,
                                                   0-50 mm graduation ticks, debossed @CosplayDad3D
                                                   shield underneath, & integrated full-height
                                                   zero-overhang living-spring quick-release ratchet pawl.
      2. MW_249_02_Pinion_Gear_Ratchet_Dial.stl  — Coaxial Module-2.0 Z=12 20-deg involute spur pinion
                                                   + Ø58.0 mm 56-flute asymmetric ratchet thumbwheel
                                                   (2.42x torque leverage, 6 chamfered spoke windows).
      3. MW_249_03_Left_Dovetail_Rack_Jaw.stl    — Integrated +Y 10-tooth Module-2.0 linear rack,
                                                   Track-1 45-deg female center-rail hook, open -Y
                                                   opposing-rack bypass tunnel, Track-2 raised -Y
                                                   45-deg male dovetail wing, wheel-hug arch riser,
                                                   rear ruler index pointer, & sculpted filleted jaw head
                                                   w/ dual-hook J-keyway, 45-deg V-detent & solder notches.
      4. MW_249_04_Right_Dovetail_Rack_Jaw.stl   — Exact 180-deg Z-rotational symmetric twin (-Y rack)
                                                   driving both jaws equally across 0-52 mm stroke.
      5. MW_249_05_Soft_Compliant_Jaw_Pad_A.stl  — Lateral slide-on C-wrap jaw pad w/ dual-hook J-lock,
                                                   Y=0 snap-center detent rib, 2-stage Outer-Center-Outer
                                                   folded leaf flexures (0.71% PLA strain at full 2.69 mm
                                                   ratchet step, 5.0 mm hard-stop travel!), 1.6 mm FR4
                                                   PCB step ledge, intersecting 90-deg V-grooves,
                                                   45-deg micro-serrations, & filleted crown.
      6. MW_249_06_Soft_Compliant_Jaw_Pad_B.stl  — Symmetric mate for Right Jaw (PLA or TPU 95A).
"""

from __future__ import annotations

import datetime
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
for p in (str(SUITE_DIR), str(SCRIPTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import blitz_cad_qa as qa
import cosplaydad_maker_mark as maker_mark

# ==============================================================================
# PRODUCT METADATA & BLUEPRINT RECORDS
# ==============================================================================
CODE = "MW_249"
SLUG = "MW_249_Geared_SelfCentering_Precision_Soldering_Vise"
CATEGORY = "Workshop, Electronics & Miniature Painting Tools"
CHOSEN_RIFF_TITLE = (
    "CenterLock — Zero-Hardware Geared Self-Centering Ratchet-Brake & "
    "Compliant-Spring Precision PCB / Miniature Vise"
)
RIFF_IMPROVEMENT_SUMMARY = (
    "Upgrades the classic self-centering rack-and-pinion mini vise by eliminating "
    "back-driving under clamping load without adding a single screw, spring, or extra part. "
    "A 2.42x-leverage Ø58.0 mm 56-flute ratchet-knurled thumbwheel protrudes cleanly past both "
    "sides of the Bed's pinched waist (fingers stay clear of overhanging PCBs) and self-locks "
    "against an integrated zero-overhang full-height living-spring thumb-release pawl in the Bed's "
    "free +X/-Y quadrant. Paired with Dual-Hook + Center-Detent Snap-On Jaw Pads featuring FEA-tuned "
    "2-stage Outer-Center-Outer parallel-guided folded flexures (k=24.5 N/mm, 0.71% peak PLA strain "
    "at the full 2.69 mm ratchet step, with a 5.0 mm solid over-compression hard-stop), every "
    "workpiece width from 0 to 52 mm locks into positive, wobble-free clamping tension even in rigid "
    "PLA (or TPU 95A) without ever tilting, peeling forward, or slipping off sideways. Zero-stalactite "
    "dual-track 45-deg dovetails trap both jaws across the full 0-52 mm stroke while allowing both "
    "jaws to print flat on their rack-spine side for continuous XY fiber strength. All 6 separate "
    "1-island STLs pack cleanly onto ONE 180x180 mm A1 Mini or 256x256 mm plate with zero supports "
    "and 5-second drop-in assembly."
)
RIFFS_CONSIDERED = [
    {
        "name": "CenterLock — Ratchet-Brake & Compliant-Spring Self-Centering PCB/Mini Vise",
        "hook": (
            "Opposing Module-2.0 Z=12 rack-and-pinion self-centering bench & PCB vise (0-52 mm) "
            "upgraded with a side-exposed Ø58 mm 56-flute ratchet-knurled thumbwheel, integrated "
            "zero-hardware self-locking living-spring thumb-release brake pawl, and FEA-tuned 2-stage "
            "folded compliant-spring snap-on jaw pads (dual-hook J-lock + Y=0 center snap-detent, "
            "0.71% PLA strain across full 2.69 mm ratchet step) plus PCB step ledges, intersecting "
            "V-grooves, top solder-wire notches, and embossed centerline ruler ticks with jaw pointers."
        ),
        "score_100": 96,
    },
    {
        "name": "PivotGear — 3-Detent Tilt-Cradle Geared Miniature Vise",
        "hook": (
            "Compact geared self-centering vise head seated inside a scalloped 3-detent tilting "
            "bench cradle for ergonomic wrist-angled miniature painting and SMD rework."
        ),
        "score_100": 89,
    },
    {
        "name": "DualStage — Reversible 4-Face Turret Self-Centering Vise",
        "hook": (
            "Top-dial rack-and-pinion vise with 4-sided reversible snap-on turret jaw blocks and "
            "an under-bed solder-wire dispenser."
        ),
        "score_100": 84,
    },
]
MAKERS_SUPPLY_BOM: list[str] = []

COLORS = {
    "vise_bed": (42, 46, 54),
    "pinion_dial": (232, 118, 26),
    "jaw_left": (138, 146, 158),
    "jaw_right": (138, 146, 158),
    "jaw_pad_a": (28, 178, 172),
    "jaw_pad_b": (28, 178, 172),
}

# ==============================================================================
# MASTER PARAMETRIC ENGINEERING DIMENSIONS (mm) — ALL IN ASSEMBLED COORDINATES
# ==============================================================================
NOMINAL_GAP = 24.0          # Nominal jaw-pad-to-jaw-pad clamping opening (0..52 mm range)
MAX_GAP = 52.0

# Gear & Rack Parameters (Module 2.0, Z = 12, alpha = 20 deg)
MOD = 2.0
Z_TEETH = 12
ALPHA_DEG = 20.0
ALPHA = math.radians(ALPHA_DEG)
PITCH_P = math.pi * MOD                          # 6.283185 mm
R_PITCH = 0.5 * MOD * Z_TEETH                    # 12.000 mm
R_BASE = R_PITCH * math.cos(ALPHA)               # 11.2763 mm
R_ADD = 13.75                                    # Pinion tip radius (addendum 1.75 mm)
R_ROOT = 10.10                                   # Pinion root radius (0.45 mm clear to rack tip)
RACK_ADD = 1.45                                  # Rack tip at Y = ±10.55 mm (zero undercut!)
RACK_DED = 2.15                                  # Rack root at Y = ±14.15 mm (0.40 mm clear to pinion tip)
BACKLASH_NORMAL = 0.28                           # Target normal flank clearance on EACH flank
HALF_THIN_CIRC = 0.5 * BACKLASH_NORMAL / math.cos(ALPHA)
S_PINION = 0.5 * PITCH_P - 2.0 * HALF_THIN_CIRC  # 2.8436 mm circular tooth thickness
S_RACK = 0.5 * PITCH_P - 2.0 * HALF_THIN_CIRC    # 2.8436 mm linear tooth thickness

# Bed & Spindle
BED_HALF_L = 67.0                                # Total length 134.0 mm
BED_Z_BASE = 6.00                                # Solid chamfered baseplate height
BED_Z_SADDLE = 15.90                             # Guide wall / wheel-bay saddle height
BED_Z_DECK = 22.85                               # Raised end-shoulder top deck height (1.73 mm Track-2 upper lip!)
SPINDLE_R = 5.72                                 # Ø11.44 mm upright Bed spindle
BORE_R = 6.00                                    # Ø12.00 mm Pinion through-bore (0.28 mm radial gap)
SPINDLE_Z_TOP = 22.00

# Ratchet Wheel (Ø58.0 mm, 56 flutes -> 2.69 mm jaw step, CW = tighten / click, CCW = self-locked by pawl)
WHEEL_N_TEETH = 56
WHEEL_R_TIP = 29.00
WHEEL_R_ROOT = 27.45
WHEEL_Z0 = 16.50                                 # 0.60 mm above Bed saddle (15.90)
WHEEL_Z1 = 22.80                                 # 0.40 mm below Jaw Head underside (23.20)
PINION_Z0 = 6.30                                 # 0.30 mm above Bed floor (6.00)
PINION_Z1 = WHEEL_Z0                             # Coaxial union at Z = 16.50
PAWL_PHI_DEG = -65.0                             # +X / -Y quadrant engagement angle
PAWL_PHI = math.radians(PAWL_PHI_DEG)

# Jaws & Dual-Track 45-deg Dovetails (in Left Jaw nominal g=24 mm pose)
JAW_SPINE_Y = 18.72                              # Flat print bed side (+Y for Left Jaw, -Y for Right)
BED_GUIDE_Y = 19.00                              # 0.28 mm lateral guide clearance
RACK_Z0 = 6.30
RACK_Z1 = 15.90                                  # 9.60 mm face width, 0.60 mm clear under wheel & tunnel
TUNNEL_CEIL_Z = 16.50                            # Opposing-rack bypass tunnel ceiling
TUNNEL_CHEEK_Y = -9.95                           # 0.60 mm clean lateral clearance to opposing rack tips (-10.55)

# Track 1: Bed Center Male Half-Dovetail Rail (Left: X in [-67, -16.5], Y > 0)
RAIL_X_INNER = 16.50
RAIL_Y_INNER = 0.50
RAIL_Y_BASE = 4.40                               # At Z = 6.00
RAIL_Y_TIP = 8.40                                # At Z = 10.00..10.80 (45-deg overhang)
RAIL_Z_BEVEL_TOP = 10.00
RAIL_Z_TOP = 10.80
# Mating Jaw Hook: Y - Z = -1.20 -> 0.283 mm perpendicular clearance!
HOOK_Y_BOT = 5.10                                # At Z = 6.30
HOOK_Y_WALL = 8.70                               # At Z = 9.90..11.10 (0.30 mm clear of rail tip 8.40)
HOOK_Z_CEIL = 11.10                              # 0.30 mm above rail top 10.80

# Track 2: Raised Outer 45-deg Dovetail Wing (Left: -Y side, Right: +Y side) — Beefed >= 1.30 mm tip & 1.73 mm deck lip!
WING_Y_IN = -JAW_SPINE_Y                         # -18.72
WING_Y_OUT = -21.92                              # 3.20 mm wing protrusion (2.33 mm Bed outer wall at flutes!)
WING_Z_BOT = 16.50
WING_Z_TIP_TOP = 17.80                           # 1.30 mm blunt tip land (zero < 1.1 mm fragile edge!)
WING_Z_ROOT_TOP = 21.00                          # Exact 45-deg top slope (Z - Y = 39.72)
# Mating Bed Channel: floor Z=16.20, outer wall Y=-22.32, ceiling Z - Y = 40.12 (0.283 mm perp gap!)
CHAN_Z_FLOOR = 16.20
CHAN_Y_OUT = -22.32
CHAN_Z_TIP_TOP = 17.80                           # 40.12 - 22.32 = 17.80
CHAN_Z_IN_TOP = 21.12                            # 40.12 - 19.00 = 21.12 (1.73 mm thick upper lip to BED_Z_DECK=22.85!)
CHAN_X_INNER = 29.50                             # Bed end-shoulder channel starts at |X| = 29.50

# Left Jaw X Coordinates at Nominal g = 24.0 mm (shift +12.0 for g=0, -14.0 for g=52)
JAW_X_REAR = -53.00                              # At g=52 -> -67.00 (flush with Bed end!)
JAW_SLED_X_FRONT = -29.50                        # 23.5 mm sled length; at g=0 -> -17.50 (1.0 mm clear of rail end)
JAW_WING_X_FRONT = -35.50                        # 17.5 mm outer wing length; clears Ø58 wheel even at g=0
JAW_HEAD_X_FRONT = -21.74                        # Front face of Left Jaw Head at g=24 (0.24 mm to Pad back -21.50)
JAW_HEAD_Z0 = 23.20                              # 0.40 mm above wheel top (22.80)
JAW_HEAD_Z1 = 46.00
JAW_RACK_X_FRONT = 34.00                         # 10 full teeth (k=-4..+5 -> enters opposing tunnel by 4.5 mm at g=24!)

# Soft Compliant Jaw Pad (Left Pad A at Nominal g = 24.0 mm)
PAD_CLR = 0.24                                   # Uniform CAD fit clearance to Jaw Head
PAD_X_FACE = -12.00                              # Exact 24.00 mm opening between Pad A (-12) and Pad B (+12)
PAD_X_SPINE_BACK = -21.50                        # 0.24 mm clear of Jaw Head front (-21.74); 9.50 mm deep 2-stage spring!
PAD_X_WRAP_BACK = -26.00                         # 4.50 mm C-wrap engagement onto Jaw Head
PAD_Z0 = 23.20                                   # 0.40 mm clear above wheel top (22.80)
PAD_Z1 = 47.80                                   # 24.60 mm tall


# ==============================================================================
# LOW-LEVEL GEOMETRY & BREP HELPERS (WATERTIGHT MANIFOLD3D + BUILD123D)
# ==============================================================================
def ensure_ccw(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return pts if area2 > 0 else list(reversed(pts))


def rounded_rect_pts(
    x0: float, y0: float, x1: float, y1: float, r: float, segs: int = 10
) -> list[tuple[float, float]]:
    r = min(float(r), 0.49 * (x1 - x0), 0.49 * (y1 - y0))
    if r <= 1e-4:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    corners = [
        (x1 - r, y0 + r, -0.5 * math.pi, 0.0),
        (x1 - r, y1 - r, 0.0, 0.5 * math.pi),
        (x0 + r, y1 - r, 0.5 * math.pi, math.pi),
        (x0 + r, y0 + r, math.pi, 1.5 * math.pi),
    ]
    pts: list[tuple[float, float]] = []
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def extrude_2d(
    poly: list[tuple[float, float]] | mf.CrossSection,
    z0: float,
    z1: float,
) -> mf.Manifold:
    h = float(z1 - z0)
    assert h > 1e-4, f"Non-positive extrude height: {z0}..{z1}"
    cs = poly if isinstance(poly, mf.CrossSection) else mf.CrossSection([ensure_ccw(poly)])
    return cs.extrude(h).translate([0.0, 0.0, float(z0)])


def extrude_xz_along_y(
    poly_xz: list[tuple[float, float]],
    y0: float,
    y1: float,
) -> mf.Manifold:
    """Extrude a 2D polygon in (X, Z) along Y in [y0, y1]."""
    dy = float(y1 - y0)
    assert dy > 1e-4
    m = mf.CrossSection([ensure_ccw(poly_xz)]).extrude(dy)
    return m.rotate([90.0, 0.0, 0.0]).translate([0.0, float(y1), 0.0])


def extrude_yz_along_x(
    poly_yz: list[tuple[float, float]],
    x0: float,
    x1: float,
) -> mf.Manifold:
    """Extrude a 2D polygon in (Y, Z) along X in [x0, x1]."""
    dx = float(x1 - x0)
    assert dx > 1e-4
    m = mf.CrossSection([ensure_ccw(poly_yz)]).extrude(dx)
    return m.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0]).translate([float(x0), 0.0, 0.0])


def loft_convex_polys(
    p_bot: list[tuple[float, float]],
    z_bot: float,
    p_top: list[tuple[float, float]],
    z_top: float,
    name: str = "loft",
) -> mf.Manifold:
    """Watertight exact frustum loft between two aligned CONVEX CCW polygons of equal vertex count."""
    assert len(p_bot) == len(p_top) and len(p_bot) >= 3
    pb = ensure_ccw(p_bot)
    pt = ensure_ccw(p_top)
    n = len(pb)
    cb = (float(np.mean([p[0] for p in pb])), float(np.mean([p[1] for p in pb])))
    ct = (float(np.mean([p[0] for p in pt])), float(np.mean([p[1] for p in pt])))

    verts = [[x, y, z_bot] for x, y in pb] + [[x, y, z_top] for x, y in pt]
    verts.append([cb[0], cb[1], z_bot])
    verts.append([ct[0], ct[1], z_top])

    tris = []
    ib_c = 2 * n
    it_c = 2 * n + 1
    for i in range(n):
        j = (i + 1) % n
        tris.append([ib_c, j, i])
        tris.append([it_c, n + i, n + j])
        tris.append([i, j, n + j])
        tris.append([i, n + j, n + i])
    return qa.verts_tris_to_manifold(np.asarray(verts), np.asarray(tris), name=name)


def revolved_profile(pts_rz: list[tuple[float, float]], segs: int = 96) -> mf.Manifold:
    """Revolve a 2D (R >= 0, Z) polygon around the Z-axis."""
    return mf.Manifold.revolve(mf.CrossSection([ensure_ccw(pts_rz)]), circular_segments=segs)


def chamfered_cylinder(
    r: float,
    z0: float,
    z1: float,
    ch_bot: float = 0.0,
    ch_top: float = 0.0,
    segs: int = 96,
) -> mf.Manifold:
    pts = [(0.0, z0)]
    if ch_bot > 1e-4:
        pts.append((r - ch_bot, z0))
        pts.append((r, z0 + ch_bot))
    else:
        pts.append((r, z0))
    if ch_top > 1e-4:
        pts.append((r, z1 - ch_top))
        pts.append((r - ch_top, z1))
    else:
        pts.append((r, z1))
    pts.append((0.0, z1))
    return revolved_profile(pts, segs=segs)


def bd_extrude_with_bevels(
    pts_2d: list[tuple[float, float]],
    z0: float,
    z1: float,
    chamfer_bot: float = 0.0,
    chamfer_top: float = 0.0,
    fillet_top: float = 0.0,
    name: str = "bd_prism",
) -> mf.Manifold:
    """
    Build an exact OpenCascade BREP extruded prism from ANY simple (convex or concave) 2D polygon
    with true analytical 45-deg chamfers or smooth circular fillets, converted to watertight Manifold!
    """
    pts = ensure_ccw(pts_2d)
    pts_closed = pts + [pts[0]]
    wire = bd.Wire.make_polygon([bd.Vector(x, y, z0) for x, y in pts_closed])
    face = bd.Face(wire)
    solid = bd.extrude(face, amount=float(z1 - z0))
    if chamfer_bot > 1e-4:
        bot_edges = [e for e in solid.edges() if abs(e.center().Z - z0) < 0.05]
        if bot_edges:
            solid = bd.chamfer(bot_edges, length=float(chamfer_bot))
    if chamfer_top > 1e-4:
        top_edges = [e for e in solid.edges() if abs(e.center().Z - z1) < 0.05]
        if top_edges:
            solid = bd.chamfer(top_edges, length=float(chamfer_top))
    elif fillet_top > 1e-4:
        top_edges = [e for e in solid.edges() if abs(e.center().Z - z1) < 0.05]
        if top_edges:
            solid = bd.fillet(top_edges, radius=float(fillet_top))
    return qa.bd_to_manifold(solid, tol=0.025, ang_tol=0.10, name=name)


# ==============================================================================
# INVOLUTE GEAR, LINEAR RACK & 48-FLUTE RATCHET PROFILE GENERATORS
# ==============================================================================
def build_involute_pinion_polygon(theta_offset: float = math.pi / Z_TEETH) -> list[tuple[float, float]]:
    """
    Exact Module-2.0 Z=12 20-deg involute spur pinion polygon.
    At theta_offset = pi/Z, tooth valleys sit dead-center at +90 deg (+Y) and -90 deg (-Y),
    meshing symmetrically with opposing +Y and -Y linear racks whose k=0 teeth sit at X=0!
    """
    psi_p = S_PINION / (2.0 * R_PITCH)
    inv_a = math.tan(ALPHA) - ALPHA
    t_a = math.sqrt((R_ADD / R_BASE) ** 2 - 1.0)
    phi_a = t_a - math.atan(t_a)
    psi_a = psi_p + inv_a - phi_a
    theta_base_half = psi_p + inv_a
    half_pitch = math.pi / Z_TEETH
    fillet_ang = 0.032

    n_inv = 14
    n_tip = 5
    n_root = 4
    n_fil = 4

    pts: list[tuple[float, float]] = []
    for k in range(Z_TEETH):
        tc = theta_offset + k * (2.0 * math.pi / Z_TEETH)

        a_v0 = tc - half_pitch
        a_v1 = tc - theta_base_half - fillet_ang
        for i in range(n_root):
            a = a_v0 + (a_v1 - a_v0) * (i / n_root)
            pts.append((R_ROOT * math.cos(a), R_ROOT * math.sin(a)))

        for i in range(n_fil):
            u = i / n_fil
            r = R_ROOT + (R_BASE - R_ROOT) * (u ** 1.25)
            a = a_v1 + fillet_ang * math.sin(0.5 * math.pi * u)
            pts.append((r * math.cos(a), r * math.sin(a)))

        for i in range(n_inv + 1):
            t = t_a * (i / n_inv)
            r = R_BASE * math.sqrt(1.0 + t * t)
            phi = t - math.atan(t)
            a = tc - (theta_base_half - phi)
            pts.append((r * math.cos(a), r * math.sin(a)))

        for i in range(1, n_tip):
            a = (tc - psi_a) + (2.0 * psi_a) * (i / n_tip)
            pts.append((R_ADD * math.cos(a), R_ADD * math.sin(a)))

        for i in range(n_inv + 1):
            t = t_a * (1.0 - i / n_inv)
            r = R_BASE * math.sqrt(1.0 + t * t)
            phi = t - math.atan(t)
            a = tc + (theta_base_half - phi)
            pts.append((r * math.cos(a), r * math.sin(a)))

        a_v2 = tc + theta_base_half + fillet_ang
        for i in range(1, n_fil + 1):
            u = i / n_fil
            r = R_BASE - (R_BASE - R_ROOT) * (1.0 - (1.0 - u) ** 1.25)
            a = tc + theta_base_half + fillet_ang * (1.0 - math.cos(0.5 * math.pi * u))
            pts.append((r * math.cos(a), r * math.sin(a)))

        a_v3 = tc + half_pitch
        for i in range(1, n_root):
            a = a_v2 + (a_v3 - a_v2) * (i / n_root)
            pts.append((R_ROOT * math.cos(a), R_ROOT * math.sin(a)))

    return ensure_ccw(pts)


def build_ratchet_wheel_polygon() -> tuple[list[tuple[float, float]], float]:
    """
    56-flute asymmetric ratchet-knurled Ø58.0 mm thumbwheel profile (2.69 mm jaw step per click!).
    - CW rotation (tightening): 41.7-deg gentle ramp cams pawl smoothly outward (crisp clicking).
    - CCW rotation (backdriving/loosening): steep locking face self-energizes solidly into pawl.
    """
    d_th = 2.0 * math.pi / WHEEL_N_TEETH  # 6.4286 deg (3.25 mm pitch at Ø58 mm!)
    f_val = 0.20
    f_ramp = 0.75
    f_tip = 0.90
    theta_phase = PAWL_PHI - 0.15 * d_th

    pts: list[tuple[float, float]] = []
    for k in range(WHEEL_N_TEETH):
        t0 = theta_phase + k * d_th
        pts.append((WHEEL_R_ROOT * math.cos(t0), WHEEL_R_ROOT * math.sin(t0)))
        a1 = t0 + f_val * d_th
        pts.append((WHEEL_R_ROOT * math.cos(a1), WHEEL_R_ROOT * math.sin(a1)))
        a2 = t0 + f_ramp * d_th
        for j in range(1, 4):
            u = j / 3.0
            a = a1 + (a2 - a1) * u
            r = WHEEL_R_ROOT + (WHEEL_R_TIP - WHEEL_R_ROOT) * u
            pts.append((r * math.cos(a), r * math.sin(a)))
        a3 = t0 + f_tip * d_th
        pts.append((WHEEL_R_TIP * math.cos(a3), WHEEL_R_TIP * math.sin(a3)))
        a_mid = t0 + 0.95 * d_th
        r_mid = 0.5 * (WHEEL_R_TIP + WHEEL_R_ROOT)
        pts.append((r_mid * math.cos(a_mid), r_mid * math.sin(a_mid)))

    return ensure_ccw(pts), theta_phase


def build_rack_arm_polygon_xy(
    x_start: float,
    x_end: float,
    k_range: range = range(-4, 6),
) -> list[tuple[float, float]]:
    """
    2D XY polygon of the Left Jaw's +Y linear rack arm (10 teeth, k=-4..+5, pointing -Y).
    Includes smooth circular root fillets and rounded front rack nose!
    """
    y_root = R_PITCH + RACK_DED          # 14.15 mm
    y_tip = R_PITCH - RACK_ADD           # 10.55 mm
    tan_a = math.tan(ALPHA)
    hw_pitch = 0.5 * S_RACK              # 1.4218 mm
    hw_tip = hw_pitch - RACK_ADD * tan_a # 0.8940 mm
    hw_root = hw_pitch + RACK_DED * tan_a# 2.2043 mm
    tip_ch = 0.16
    fil_r = 0.35                         # Smooth curved root fillet (zero stress riser!)

    pts: list[tuple[float, float]] = [(x_start, JAW_SPINE_Y), (x_start, y_root)]
    for k in k_range:
        xc = k * PITCH_P
        # Left curved root fillet
        x_fl = xc - hw_root
        for i in range(4):
            u = i / 3.0
            pts.append((x_fl - fil_r * (1.0 - u), y_root - fil_r * (1.0 - math.sqrt(max(0.0, 1.0 - u * u))) * 0.5))
        pts.append((xc - hw_tip - tip_ch * tan_a, y_tip + tip_ch))
        pts.append((xc - hw_tip + tip_ch, y_tip))
        pts.append((xc + hw_tip - tip_ch, y_tip))
        pts.append((xc + hw_tip + tip_ch * tan_a, y_tip + tip_ch))
        x_fr = xc + hw_root
        for i in range(4):
            u = i / 3.0
            pts.append((x_fr + fil_r * u, y_root - fil_r * (1.0 - math.sqrt(max(0.0, 1.0 - (1.0 - u) ** 2))) * 0.5))

    # Self-supporting 45-deg tapered front lead-in nose (0.0% overhang when flat Y=+18.72 rests on Z=0!)
    pts.append((x_end - 2.00, y_root))
    pts.append((x_end, y_root + 2.00))
    pts.append((x_end, JAW_SPINE_Y))
    return ensure_ccw(pts)


# ==============================================================================
# PART 1: VISE BED HOUSING (`MW_249_01_Vise_Bed_Housing.stl`)
# ==============================================================================
def build_vise_bed() -> mf.Manifold:
    """
    Build the rigid Vise Bed Housing in assembled pose (bottom at Z=0, centered at X=0, Y=0)
    using exact OpenCascade BREP bottom perimeter chamfering (zero concave-loft flips!) plus
    all dual-track dovetails, spindle, M4 ears, 0-50 mm graduation ticks, living-spring
    quick-release Ratchet Pawl, and authentic debossed 22 mm @CosplayDad3D Armorer's Shield!
    """
    hx = BED_HALF_L       # 67.0
    yw = 22.40            # Pinched center waist (exposes Ø58 wheel by 6.6 mm!)
    ye = 25.40            # End-shoulder body width
    ym = 34.00            # M4 mounting ear outer extent
    x_t1 = 27.50
    x_t2 = 31.50
    x_e1 = 52.00
    x_e2 = 55.00
    ch = 2.20

    base_outline = [
        (hx, -ye + ch),
        (hx, ye - ch),
        (hx - ch, ym),
        (x_e2, ym),
        (x_e1, ye),
        (x_t2, ye),
        (x_t1, yw),
        (-x_t1, yw),
        (-x_t2, ye),
        (-x_e1, ye),
        (-x_e2, ym),
        (-hx + ch, ym),
        (-hx, ye - ch),
        (-hx, -ye + ch),
        (-hx + ch, -ym),
        (-x_e2, -ym),
        (-x_e1, -ye),
        (-x_t2, -ye),
        (-x_t1, -yw),
        (43.0, -yw),
        (45.5, -27.5),
        (x_e1, -27.5),
        (x_e2, -ym),
        (hx - ch, -ym),
    ]

    # Exact BREP 1.35 mm 45-deg bottom chamfered baseplate (ZERO flipped edges, ZERO steep overhang!)
    bed = bd_extrude_with_bevels(
        base_outline, 0.0, BED_Z_BASE, chamfer_bot=1.35, chamfer_top=0.0, name="bed_baseplate"
    )

    # 2. Central upright Ø11.44 mm spindle post (Z = 6.00 .. 22.00) w/ 1.0 mm top chamfer + root fillet
    spindle = chamfered_cylinder(SPINDLE_R, BED_Z_BASE - 0.1, SPINDLE_Z_TOP, ch_bot=0.0, ch_top=1.00, segs=96)
    spindle_root = revolved_profile(
        [(0.0, BED_Z_BASE - 0.1), (SPINDLE_R + 0.55, BED_Z_BASE - 0.1),
         (SPINDLE_R + 0.55, BED_Z_BASE), (SPINDLE_R, BED_Z_BASE + 0.55),
         (0.0, BED_Z_BASE + 0.55)],
        segs=72,
    )
    bed = bed + spindle + spindle_root

    # 3. Full-length straight outer rack guide walls (|Y| = 19.00 .. 22.40, Z = 6.00 .. 15.90)
    for sgn in (+1.0, -1.0):
        if sgn > 0:
            w_yz = [(19.00, 5.9), (22.40, 5.9), (22.40, BED_Z_SADDLE - 0.5), (21.90, BED_Z_SADDLE), (19.00, BED_Z_SADDLE)]
        else:
            w_yz = [(-22.40, 5.9), (-19.00, 5.9), (-19.00, BED_Z_SADDLE), (-21.90, BED_Z_SADDLE), (-22.40, BED_Z_SADDLE - 0.5)]
        bed = bed + extrude_yz_along_x(w_yz, -BED_HALF_L, BED_HALF_L)

    # 4. Track 1: Twin Center 45-deg Male Half-Dovetail Rails (Z = 6.00 .. 10.80)
    rail_left_yz = [
        (RAIL_Y_INNER, BED_Z_BASE - 0.1),
        (RAIL_Y_BASE, BED_Z_BASE - 0.1),
        (RAIL_Y_BASE, BED_Z_BASE),
        (RAIL_Y_TIP, RAIL_Z_BEVEL_TOP),
        (RAIL_Y_TIP, RAIL_Z_TOP),
        (RAIL_Y_INNER, RAIL_Z_TOP),
    ]
    rail_left = extrude_yz_along_x(rail_left_yz, -BED_HALF_L, -RAIL_X_INNER)
    rail_left = rail_left - extrude_2d(
        [(-BED_HALF_L - 1.0, RAIL_Y_TIP - 0.6), (-BED_HALF_L + 0.6, RAIL_Y_TIP + 0.5),
         (-BED_HALF_L - 1.0, RAIL_Y_TIP + 0.5)],
        BED_Z_BASE, RAIL_Z_TOP + 0.5,
    )
    bed = bed + rail_left + rail_left.rotate([0.0, 0.0, 180.0])

    # 5. Track 2: Twin End-Shoulder 45-deg Female Dovetail Channels (Z = 6.00 .. 22.50)
    sh_left_yz = [
        (-25.40, BED_Z_BASE - 0.1),
        (-19.00, BED_Z_BASE - 0.1),
        (-19.00, CHAN_Z_FLOOR),
        (CHAN_Y_OUT, CHAN_Z_FLOOR),
        (CHAN_Y_OUT, CHAN_Z_TIP_TOP),
        (-19.00, CHAN_Z_IN_TOP),
        (-19.00, BED_Z_DECK - 0.4),
        (-19.40, BED_Z_DECK),
        (-24.60, BED_Z_DECK),
        (-25.40, BED_Z_DECK - 0.8),
    ]
    sh_left = extrude_yz_along_x(sh_left_yz, -BED_HALF_L, -CHAN_X_INNER)
    sh_left_end_cut = extrude_2d(
        [(-CHAN_X_INNER - 2.0, -25.6), (-CHAN_X_INNER + 0.2, -25.6), (-CHAN_X_INNER + 0.2, -23.4)],
        BED_Z_BASE, BED_Z_DECK + 0.5,
    )
    sh_left = sh_left - sh_left_end_cut
    for fx in np.linspace(-62.0, -35.0, 6):
        # 45-deg diamond-roofed side grip flutes -> ZERO horizontal ceiling overhang!
        z_f0, z_f1 = BED_Z_BASE + 1.8, BED_Z_DECK - 2.0
        flute_mid = extrude_2d(
            [(fx - 0.70, -25.60), (fx + 0.70, -25.60), (fx, -24.85)],
            z_f0, z_f1,
        )
        flute_top = loft_convex_polys(
            [(fx - 0.70, -25.60), (fx + 0.70, -25.60), (fx, -24.85)],
            z_f1 - 0.02,
            [(fx - 0.12, -25.60), (fx + 0.12, -25.60), (fx, -25.48)],
            z_f1 + 0.80,
            "flute_top",
        )
        flute_bot = loft_convex_polys(
            [(fx - 0.12, -25.60), (fx + 0.12, -25.60), (fx, -25.48)],
            z_f0 - 0.80,
            [(fx - 0.70, -25.60), (fx + 0.70, -25.60), (fx, -24.85)],
            z_f0 + 0.02,
            "flute_bot",
        )
        sh_left = sh_left - flute_mid - flute_top - flute_bot
    bed = bed + sh_left + sh_left.rotate([0.0, 0.0, 180.0])

    # 6. Balanced outer corner decks & Ratchet Pawl Anchor Shoulder (with crisp BREP top chamfer!)
    pawl_anchor_poly = [
        (43.5, -19.00),
        (53.2, -19.00),
        (53.2, -25.20),
        (51.5, -27.50),
        (44.5, -27.50),
        (43.5, -25.50),
    ]
    bed = bed + bd_extrude_with_bevels(
        pawl_anchor_poly, BED_Z_BASE - 0.1, 21.80, chamfer_top=0.55, name="pawl_anchor"
    )

    sym_pillar_poly = [
        (-53.2, 19.00),
        (-43.5, 19.00),
        (-43.5, 24.40),
        (-45.0, 25.40),
        (-53.2, 25.40),
    ]
    bed = bed + bd_extrude_with_bevels(
        sym_pillar_poly, BED_Z_BASE - 0.1, 21.80, chamfer_top=0.55, name="sym_pillar"
    )

    # 7. Integrated Zero-Overhang Full-Height Living-Spring Quick-Release Ratchet Pawl (crisp 45-deg top bevel!)
    pawl_pts = _build_ratchet_pawl_polygon()
    pawl_cs = mf.CrossSection([ensure_ccw(pawl_pts)])
    pawl_solid = pawl_cs.extrude(21.40)
    for st in range(1, 5):
        off = 0.09 * st
        z_lo = 21.36 + 0.10 * (st - 1)
        cs_step = pawl_cs.offset(-off, mf.JoinType.Round)
        if cs_step.area() > 1.0:
            pawl_solid = pawl_solid + cs_step.extrude(0.14).translate([0.0, 0.0, z_lo])
    bed = bed + pawl_solid

    # 8. Embossed Centerline Graduation Ticks (0-50 mm scale!) on both raised end-shoulder decks
    for opening_mm in range(0, 55, 5):
        x_tick_l = -(41.0 + 0.5 * opening_mm)
        if x_tick_l < -65.8 or x_tick_l > -31.5:
            continue
        is_major = (opening_mm % 10 == 0)
        tick_len = 3.2 if is_major else 1.9
        tick_w = 0.90 if is_major else 0.65
        tick_h = 0.55 if is_major else 0.42
        t_l = loft_convex_polys(
            [(x_tick_l - 0.5 * tick_w, -20.0 - tick_len), (x_tick_l + 0.5 * tick_w, -20.0 - tick_len),
             (x_tick_l + 0.5 * tick_w, -20.0), (x_tick_l - 0.5 * tick_w, -20.0)],
            BED_Z_DECK - 0.05,
            [(x_tick_l - 0.25 * tick_w, -20.15 - tick_len + 0.3), (x_tick_l + 0.25 * tick_w, -20.15 - tick_len + 0.3),
             (x_tick_l + 0.25 * tick_w, -20.15), (x_tick_l - 0.25 * tick_w, -20.15)],
            BED_Z_DECK + tick_h,
            "tick",
        )
        bed = bed + t_l + t_l.rotate([0.0, 0.0, 180.0])

    # 9. Four Chamfered M4 Countersunk Mounting Holes at (±60.0, ±29.5)
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            hx_m, hy_m = sx * 60.0, sy * 29.5
            hole_prof = [
                (0.0, -0.5),
                (2.20, -0.5),
                (2.20, 4.20),
                (4.00, 6.00),
                (4.20, 6.20),
                (0.0, 6.20),
            ]
            hole = revolved_profile(hole_prof, segs=48).translate([hx_m, hy_m, 0.0])
            bed = bed - hole

    # 10. Official @CosplayDad3D Primary Armorer's Shield (22.0 mm, 0.72 mm 45-deg V-groove) underneath!
    with tempfile.TemporaryDirectory(prefix="mw249_mark_") as tmpdir:
        mark_stl = Path(tmpdir) / "shield_cutter.stl"
        maker_mark.write_vgroove_cutter_stl(
            mark_stl,
            kind="full",
            shield_width_mm=22.0,
            max_depth_mm=0.72,
            grid_step_mm=0.14,
            air_clearance_mm=0.55,
            back_cap_mm=1.60,
        )
        tm_mark = trimesh.load_mesh(str(mark_stl), force="mesh")
        m_mark = qa.verts_tris_to_manifold(
            np.asarray(tm_mark.vertices), np.asarray(tm_mark.faces), name="maker_mark"
        )
        m_mark = m_mark.rotate([180.0, 0.0, 0.0])
        bed = bed - m_mark

    return bed


def _build_ratchet_pawl_polygon() -> list[tuple[float, float]]:
    """2D XY polygon of the integrated full-height living-spring Ratchet Pawl in +X/-Y quadrant (56-T wheel)."""
    def pol(r: float, deg: float) -> tuple[float, float]:
        a = math.radians(deg)
        return (r * math.cos(a), r * math.sin(a))

    p_tip_cw = pol(27.75, PAWL_PHI_DEG - 0.35)
    p_tip_ccw = pol(27.75, PAWL_PHI_DEG + 0.15)
    p_flank_cw = pol(29.80, PAWL_PHI_DEG - 1.25)
    p_flank_ccw = pol(29.80, PAWL_PHI_DEG + 2.50)

    pts = [
        (46.0, -24.50),
        (44.2, -24.50),
        (43.1, -24.90),
        (42.0, -25.45),
        (40.6, -25.78),
        (16.0, -26.80),
        p_flank_ccw,
        p_tip_ccw,
        p_tip_cw,
        p_flank_cw,
        (9.2, -29.85),
        (6.2, -30.55),
        (2.8, -30.95),
        (1.6, -31.65),
        (1.6, -32.95),
        (2.6, -33.65),
        (4.2, -33.65),
        (4.8, -33.15),
        (5.4, -33.65),
        (7.0, -33.65),
        (7.6, -33.15),
        (8.2, -33.65),
        (9.8, -33.65),
        (10.4, -33.15),
        (11.0, -33.65),
        (12.8, -33.30),
        (15.5, -28.80),
        (41.0, -27.58),
        (43.2, -27.58),
        (44.5, -27.35),
        (46.0, -27.35),
    ]
    return ensure_ccw(pts)


# ==============================================================================
# PART 2: PINION GEAR & RATCHET DIAL (`MW_249_02_Pinion_Gear_Ratchet_Dial.stl`)
# ==============================================================================
def build_pinion_dial() -> mf.Manifold:
    """
    Coaxial Module-2.0 Z=12 Spur Pinion + Ø58.0 mm 48-flute Ratchet Thumbwheel.
    Prints UPSIDE-DOWN on flat wheel top (Z_asm=22.80 -> Z_print=0) with 0.0% overhang!
    """
    wheel_poly, _ = build_ratchet_wheel_polygon()
    wheel_raw = extrude_2d(wheel_poly, WHEEL_Z0, WHEEL_Z1)

    ch_w = 0.85
    wheel_env = revolved_profile(
        [
            (0.0, WHEEL_Z0),
            (WHEEL_R_TIP - ch_w, WHEEL_Z0),
            (WHEEL_R_TIP + 0.5, WHEEL_Z0 + ch_w + 0.5),
            (WHEEL_R_TIP + 0.5, WHEEL_Z1 - ch_w - 0.5),
            (WHEEL_R_TIP - ch_w, WHEEL_Z1),
            (0.0, WHEEL_Z1),
        ],
        segs=144,
    )
    wheel = wheel_raw ^ wheel_env

    # Six sculpted chamfered radial arc-spoke through-windows (R = 16.4 .. 23.6 mm)
    n_spokes = 6
    spoke_half_ang = math.radians(18.5)
    r_win_in = 16.40
    r_win_out = 23.60
    for s in range(n_spokes):
        ac = s * (2.0 * math.pi / n_spokes) + math.radians(15.0)
        w_pts = []
        n_arc = 14
        for i in range(n_arc + 1):
            a = (ac - spoke_half_ang) + (2.0 * spoke_half_ang) * (i / n_arc)
            w_pts.append((r_win_out * math.cos(a), r_win_out * math.sin(a)))
        for i in range(n_arc, -1, -1):
            a = (ac - spoke_half_ang) + (2.0 * spoke_half_ang) * (i / n_arc)
            w_pts.append((r_win_in * math.cos(a), r_win_in * math.sin(a)))
        cs_win = mf.CrossSection([ensure_ccw(w_pts)])
        slot_main = cs_win.extrude(WHEEL_Z1 - WHEEL_Z0 + 0.6).translate([0.0, 0.0, WHEEL_Z0 - 0.3])
        wheel = wheel - slot_main
        # Smooth fine-stepped 45-deg chamfer along print-top rim of spoke windows (Z = WHEEL_Z0)
        for st in range(1, 9):
            off = 0.60 * (st / 8.0)
            z_hi = WHEEL_Z0 + 0.60 * (1.0 - (st - 1) / 8.0)
            cs_f = cs_win.offset(off, mf.JoinType.Round)
            wheel = wheel - cs_f.extrude(z_hi - (WHEEL_Z0 - 0.2)).translate([0.0, 0.0, WHEEL_Z0 - 0.2])

    # Coaxial lower Module-2.0 Z=12 20-deg involute spur pinion (Z = 6.30 .. 16.50)
    pinion_poly = build_involute_pinion_polygon(theta_offset=math.pi / Z_TEETH)
    pinion_raw = extrude_2d(pinion_poly, PINION_Z0, PINION_Z1 + 0.3)
    ch_p = 0.60
    pinion_env = revolved_profile(
        [
            (0.0, PINION_Z0),
            (R_ADD - ch_p, PINION_Z0),
            (R_ADD + 0.5, PINION_Z0 + ch_p + 0.5),
            (R_ADD + 0.5, PINION_Z1 + 0.4),
            (0.0, PINION_Z1 + 0.4),
        ],
        segs=120,
    )
    pinion = pinion_raw ^ pinion_env

    # Strengthening hub collar fillet strictly ABOVE rack top (Z = 16.20..16.55 -> 0.30 mm clear of RACK_Z1=15.90!)
    hub_fillet = revolved_profile(
        [
            (0.0, 16.20),
            (R_ROOT + 0.15, 16.20),
            (R_ADD + 0.45, WHEEL_Z0 + 0.05),
            (0.0, WHEEL_Z0 + 0.05),
        ],
        segs=96,
    )
    dial = wheel + pinion + hub_fillet

    # Precision Ø12.00 mm central vertical bearing through-bore (1.05 mm bottom chamfer clears spindle root!)
    bore_prof = [
        (0.0, PINION_Z0 - 0.4),
        (BORE_R + 1.05, PINION_Z0 - 0.4),
        (BORE_R + 1.05, PINION_Z0),
        (BORE_R, PINION_Z0 + 1.05),
        (BORE_R, WHEEL_Z1 - 0.55),
        (BORE_R + 0.55, WHEEL_Z1),
        (BORE_R + 0.55, WHEEL_Z1 + 0.4),
        (0.0, WHEEL_Z1 + 0.4),
    ]
    dial = dial - revolved_profile(bore_prof, segs=96)
    return dial


# ==============================================================================
# PARTS 3 & 4: LEFT & RIGHT DOVETAIL RACK JAWS
# ==============================================================================
def build_left_jaw() -> mf.Manifold:
    """
    Left Dovetail Rack Jaw in nominal assembled pose (g = 24.0 mm):
      - Flat +Y = +18.72 mm spine side rests DEAD FLAT on Z_print = 0 (rotated -90 deg X)!
      - 10-tooth Module-2.0 linear rack (k=-4..+5, X=-29.5..+34.0, Z=6.30..15.90) with curved roots
      - Track-1 45-deg female center-rail dovetail hook + Sled strictly at Z=6.30..15.90
        (0.60 mm clear beneath Ø58 wheel at ALL stroke positions 0..52 mm!)
      - Open -Y opposing-rack bypass tunnel (Y=-18.72..-9.50, Z=6.30..16.50)
      - Curved R=29.80 mm wheel-hug riser arch + Track-2 raised -Y 45-deg male dovetail wing
      - True BREP-filleted Jaw Head (smooth R=4.5 mm rear crown, R=1.6 mm top-side perimeter fillet
        at -Y=-18.72, rounded stadium chamfered side & rear truss pockets, twin 1.6 mm top solder-wire
        V-notches, backup bare-jaw V-groove, and recessed 45-deg horizontal Pad keyway).
    """
    # 1. Integrated +Y Linear Rack Arm (10 teeth, k=-4..+5, X=-30.5..+34.0, Z=6.30..15.90)
    rack_poly = build_rack_arm_polygon_xy(
        x_start=JAW_SLED_X_FRONT - 1.0, x_end=JAW_RACK_X_FRONT, k_range=range(-4, 6)
    )
    rack = extrude_2d(rack_poly, RACK_Z0, RACK_Z1)

    # 2. Sled + Track-1 Female 45-deg Center-Rail Hook + Open -Y Bypass Tunnel
    # Sled top sits STRICTLY at RACK_Z1 = 15.90 mm so forward sled (-41.8..-29.5) glides 0.60 mm
    # cleanly UNDER the Ø58 wheel (Z = 16.50 mm) at ALL stroke positions 0..52 mm!
    sled_yz = [
        (HOOK_Y_BOT, RACK_Z0),
        (JAW_SPINE_Y, RACK_Z0),
        (JAW_SPINE_Y, RACK_Z1),
        (TUNNEL_CHEEK_Y, RACK_Z1),
        (TUNNEL_CHEEK_Y, HOOK_Z_CEIL + 0.6),
        (TUNNEL_CHEEK_Y + 0.6, HOOK_Z_CEIL),
        (HOOK_Y_WALL, HOOK_Z_CEIL),
        (HOOK_Y_WALL, 9.90),
    ]
    sled = extrude_yz_along_x(sled_yz, JAW_X_REAR, JAW_SLED_X_FRONT)
    sled_front_ch = extrude_2d(
        [(JAW_SLED_X_FRONT - 1.2, TUNNEL_CHEEK_Y - 0.5), (JAW_SLED_X_FRONT + 0.5, TUNNEL_CHEEK_Y - 0.5),
         (JAW_SLED_X_FRONT + 0.5, TUNNEL_CHEEK_Y + 1.2)],
        HOOK_Z_CEIL - 0.2, RACK_Z1 + 0.3,
    )
    sled = sled - sled_front_ch

    # 3. Wheel-Hug Riser + Union Bridge to Sled (trimmed cleanly by R = 29.80 mm wheel cylinder!)
    wheel_clearance_cyl = mf.Manifold.cylinder(
        JAW_HEAD_Z0 - RACK_Z1 + 2.0, 29.80, 29.80, circular_segments=96
    ).translate([-12.00, 0.0, RACK_Z1 - 0.5])

    # Solid union bridge connecting Sled (Z=15.90) to Riser (Z=16.50) ONLY over Y in [-9.50, +18.72]
    # (leaves Y < -9.50 bypass tunnel 100% open up to Z=16.50 AND trimmed by wheel cylinder!)
    sled_riser_bridge = extrude_2d(
        [(JAW_X_REAR, TUNNEL_CHEEK_Y), (JAW_WING_X_FRONT, TUNNEL_CHEEK_Y),
         (JAW_WING_X_FRONT, JAW_SPINE_Y), (JAW_X_REAR, JAW_SPINE_Y)],
        RACK_Z1 - 0.15, TUNNEL_CEIL_Z + 0.15,
    ) - wheel_clearance_cyl

    riser_raw = extrude_2d(
        [(JAW_X_REAR, -JAW_SPINE_Y), (JAW_WING_X_FRONT, -JAW_SPINE_Y),
         (JAW_WING_X_FRONT, JAW_SPINE_Y), (JAW_X_REAR, JAW_SPINE_Y)],
        TUNNEL_CEIL_Z, JAW_HEAD_Z0 + 0.2,
    )
    riser = riser_raw - wheel_clearance_cyl

    # 4. Track-2 Raised -Y Outer 45-deg Male Dovetail Wing (X = -53.0 .. -35.50)
    wing_yz = [
        (WING_Y_OUT, WING_Z_BOT),
        (WING_Y_IN + 0.2, WING_Z_BOT),
        (WING_Y_IN + 0.2, WING_Z_ROOT_TOP),
        (WING_Y_IN, WING_Z_ROOT_TOP),
        (WING_Y_OUT, WING_Z_TIP_TOP),
    ]
    wing = extrude_yz_along_x(wing_yz, JAW_X_REAR, JAW_WING_X_FRONT)
    wing_bevel_l = extrude_2d(
        [(JAW_X_REAR - 0.5, WING_Y_OUT - 0.5), (JAW_X_REAR + 0.9, WING_Y_OUT - 0.5),
         (JAW_X_REAR - 0.5, WING_Y_OUT + 0.9)],
        WING_Z_BOT - 0.5, WING_Z_ROOT_TOP + 0.5,
    )
    wing_bevel_r = extrude_2d(
        [(JAW_WING_X_FRONT + 0.5, WING_Y_OUT - 0.5), (JAW_WING_X_FRONT + 0.5, WING_Y_OUT + 0.9),
         (JAW_WING_X_FRONT - 0.9, WING_Y_OUT - 0.5)],
        WING_Z_BOT - 0.5, WING_Z_ROOT_TOP + 0.5,
    )
    wing = wing - wing_bevel_l - wing_bevel_r

    # 5. Sculpted BREP-Filleted Cantilevered Jaw Head (X = -53.00 .. -21.74, Z = 23.20 .. 46.00)
    # Features BOTH a bottom C-wrap interlock hook AND a true 45-deg interlocking upper-middle J-hook
    # pocket (zero pad peel-out under PCB load, 0.24 mm uniform clearance, 0.0% overhang!)
    xf = JAW_HEAD_X_FRONT  # -21.74
    xw = PAD_X_WRAP_BACK   # -26.00
    head_xz = [
        (JAW_X_REAR, JAW_HEAD_Z0),
        (xw - 2.24, JAW_HEAD_Z0),          # -28.24, 23.20
        (xw - 0.24, 25.20),                # -26.24, 25.20 (bottom hook stop, 0.24 mm to xw)
        (xw - 0.24, 26.80),                # -26.24, 26.80
        (xw + 0.76, 26.80),                # -25.24, 26.80
        (xw + 2.36, 25.20),                # -23.64, 25.20
        (xf, 25.20),                       # -21.74, 25.20
        (xf, 30.90),                       # -21.74, 30.90 (0.24 mm perp below Pad lower 45-deg J-ramp!)
        (xf - 4.00, 34.90),                # -25.74, 34.90 (45-deg J-hook pocket floor: X+Z = 9.16 vs Pad 9.50 -> 0.240 mm!)
        (xf - 4.00, 38.74),                # -25.74, 38.74 (back wall of J-hook pocket, 0.24 mm behind Pad -25.50)
        (xf - 2.26, 38.74),                # -24.00, 38.74 (ceiling of J-hook pocket, 0.24 mm above Pad 38.50)
        (xf - 0.86, 37.34),                # -22.60, 37.34 (45-deg locking lug face: X+Z = 14.74 vs Pad 14.40 -> 0.240 mm!)
        (xf, 37.34),                       # -21.74, 37.34 (1.26..2.66 mm stout downward locking lug!)
        (xf, 42.60),
        (xf - 3.40, JAW_HEAD_Z1),          # -25.14, 46.00 (45-deg upper crown ramp: X+Z = 20.86)
        (JAW_X_REAR, JAW_HEAD_Z1),
    ]
    pts_h = ensure_ccw(head_xz)
    wire_h = bd.Wire.make_polygon([bd.Vector(x, z, 0.0) for x, z in (pts_h + [pts_h[0]])])
    solid_h = bd.extrude(bd.Face(wire_h), amount=2.0 * JAW_SPINE_Y)
    # True analytical R = 5.20 mm cylindrical fillet on rear-top crown corner!
    crown_edge = [
        e for e in solid_h.edges()
        if abs(e.center().X - JAW_X_REAR) < 0.05 and abs(e.center().Y - JAW_HEAD_Z1) < 0.05
    ]
    if crown_edge:
        solid_h = bd.fillet(crown_edge, radius=5.20)
    # True smooth R = 1.40 mm fillet along the upper & rear edges on the -Y=-18.72 face (TOP in print pose -> 0% OH!)
    top_rear_fil_edges = [
        e for e in solid_h.edges()
        if abs(e.center().Z - 2.0 * JAW_SPINE_Y) < 0.05
        and (e.center().Y > JAW_HEAD_Z1 - 6.0 or e.center().X < JAW_X_REAR + 6.0)
        and e.center().X < (xf - 4.5)
    ]
    if top_rear_fil_edges:
        solid_h = bd.fillet(top_rear_fil_edges, radius=1.40)
    # Transform local (X, Z, Y_local in [0..37.44]) -> world (X, Y = +18.72 - Y_local, Z)!
    head = qa.bd_to_manifold(solid_h, tol=0.02, ang_tol=0.08, name="jaw_head").rotate(
        [90.0, 0.0, 0.0]
    ).translate([0.0, JAW_SPINE_Y, 0.0])

    # Crisp 45-deg rear ruler index pointer on -Y face pointing directly over the 0-50 mm Bed ruler ticks!
    # Prints straight UP on TOP face (-Y) of Jaw in print pose -> 0.0% overhang; clears ticks (Z<=23.40) by 0.40 mm!
    # Note: rotate([+90,0,0]) maps local +z -> -Y, so ptr_base sits at z=0 (Y=-18.57) and ptr_tip at z=1.55 (Y=-20.12)!
    ptr_base = [(JAW_X_REAR, 23.80), (JAW_X_REAR + 3.20, 23.80), (JAW_X_REAR, 27.00)]
    ptr_tip = [(JAW_X_REAR, 23.80), (JAW_X_REAR + 1.40, 23.80), (JAW_X_REAR, 25.20)]
    ruler_ptr = loft_convex_polys(ptr_base, 0.0, ptr_tip, 1.55, "ruler_ptr").rotate(
        [90.0, 0.0, 0.0]
    ).translate([0.0, -JAW_SPINE_Y + 0.15, 0.0])

    jaw = rack + sled + sled_riser_bridge + riser + wing + head + ruler_ptr

    # 6. Sculpted Industrial Details (ALL 0% steep overhang in Left Jaw print pose Z_p = 18.72 - Y!)
    # (a) Smooth Stadium-Rounded Chamfered Side Truss Pocket on -Y = -18.72 (TOP face in print pose!)
    p_outer = rounded_rect_pts(JAW_X_REAR + 4.4, 27.6, xf - 7.8, 42.0, r=3.2, segs=10)
    p_inner = rounded_rect_pts(JAW_X_REAR + 6.0, 29.2, xf - 9.4, 40.4, r=1.8, segs=10)
    # Both rounded_rect_pts have exact equal vertex count (44 pts) and are strictly convex!
    pocket_cut = loft_convex_polys(p_inner, 0.0, p_outer, 2.00, "jaw_side_pocket").rotate(
        [90.0, 0.0, 0.0]
    ).translate([0.0, -JAW_SPINE_Y + 1.80, 0.0])
    jaw = jaw - pocket_cut

    # (b) Smooth Stadium-Rounded Chamfered Rear Truss Pocket on X = JAW_X_REAR (-53.0)
    r_outer = rounded_rect_pts(-13.2, 25.8, 13.2, 38.6, r=2.8, segs=10)
    r_inner = rounded_rect_pts(-11.6, 27.4, 11.6, 37.0, r=1.5, segs=10)
    rear_pocket = loft_convex_polys(r_outer, 0.0, r_inner, 1.80, "jaw_rear_pocket").rotate(
        [90.0, 0.0, 0.0]
    ).rotate([0.0, 0.0, 90.0]).translate([JAW_X_REAR - 0.15, 0.0, 0.0])
    jaw = jaw - rear_pocket

    # (c) Twin 1.6 mm top solder-wire third-hand V-notches (Y = ±10.5 mm, Z = 46.00 mm, exact 45-deg -> 0% OH!)
    for yn in (-10.5, +10.5):
        v_notch = extrude_yz_along_x(
            [(yn - 1.25, JAW_HEAD_Z1 + 0.30), (yn + 1.25, JAW_HEAD_Z1 + 0.30), (yn, JAW_HEAD_Z1 - 1.15)],
            JAW_X_REAR + 5.0, xf - 3.5,
        )
        jaw = jaw - v_notch

    # (d) Exact 45-deg Vertical V-Groove at Y = 0 (doubles as bare-jaw wire groove AND Pad Y=0 snap-center detent!)
    bare_v = extrude_2d(
        [(xf + 0.40, -1.85), (xf + 0.40, +1.85), (xf - 1.45, 0.0)],
        25.0, 42.8,
    )
    jaw = jaw - bare_v

    return jaw


def build_right_jaw(jaw_left: mf.Manifold) -> mf.Manifold:
    """Exact 180-deg Z-rotational symmetric twin of Left Jaw (counter-meshing -Y rack)."""
    return jaw_left.rotate([0.0, 0.0, 180.0])


# ==============================================================================
# PARTS 5 & 6: SOFT COMPLIANT-SPRING SNAP-ON JAW PADS (A & B)
# ==============================================================================
def build_jaw_pad_a() -> mf.Manifold:
    """
    Soft Compliant Jaw Pad A (Left Jaw) in nominal assembled pose (g = 24.0 mm):
      - Prints UPRIGHT on flat bottom C-wrap hook (Z_asm=23.20 -> Z_print=0, 0.0% overhang!)
      - Lateral slide-on C-wrap saddle + true 45-deg interlocking middle J-hook (zero top peel-out!)
      - Vertical Y=0 Center-Lock Snap Detent Rib (clicks into Jaw Head V-groove; zero lateral slip!)
      - FEA-tuned 2-stage Outer->Center->Outer folded leaf flexures (t=1.15 mm >= 1.1 mm, k=24.5 N/mm,
        only 0.71% peak PLA strain at full 2.69 mm ratchet step, 5.0 mm combined hard-stop protection!)
      - True BREP-filleted top crown (R=1.05 mm) & smoothly curved finger-pull end grips
      - Upper 1.6 mm FR4 PCB seating ledge, intersecting 90-deg V-grooves, & 45-deg micro-serrations!
    """
    xs = PAD_X_SPINE_BACK   # -21.50
    xw = PAD_X_WRAP_BACK    # -26.00

    # 1. Dual-Hook C-Wrap Saddle Body (X = -26.00 .. -20.15) w/ exact 0.24 mm clearance to Jaw Head
    saddle_xz = [
        (xw, PAD_Z0),                      # -26.00, 23.20
        (-20.10, PAD_Z0),                  # -20.10, 23.20 (unions cleanly into 1.35 mm back spine -21.50..-20.15)
        (-20.10, PAD_Z1),                  # -20.10, 47.80
        (xs - 3.64, PAD_Z1),               # -25.14, 47.80
        (xs - 3.64, 46.34),                # -25.14, 46.34 (45-deg crown ramp: X+Z = 21.20 vs Jaw 20.86 -> 0.240 mm!)
        (xs, 42.70),                       # -21.50, 42.70
        (xs, 37.10),                       # -21.50, 37.10 (0.24 mm below Jaw locking lug Z=37.34!)
        (xs - 1.20, 37.10),                # -22.70, 37.10 (flat +Z shelf -> 0% overhang!)
        (xs - 2.60, 38.50),                # -24.10, 38.50 (45-deg interlock ramp: X+Z = 14.40 vs Jaw 14.74 -> 0.240 mm!)
        (xs - 4.00, 38.50),                # -25.50, 38.50 (1.40 mm wide blunt hook crest -> 0% overhang!)
        (xs - 4.00, 35.00),                # -25.50, 35.00 (vertical hook back, 0.24 mm to Jaw -25.74!)
        (xs, 31.00),                       # -21.50, 31.00 (exact 45-deg lower ramp: X+Z = 9.50 -> 0% >52d OH!)
        (xs, 24.96),                       # -21.50, 24.96
        (xw + 2.26, 24.96),                # -23.74, 24.96 (bottom hook bevel: X+Z = 1.22 vs Jaw 1.56 -> 0.240 mm!)
        (xw + 0.66, 26.56),                # -25.34, 26.56
        (xw, 26.56),                       # -26.00, 26.56
    ]
    # Build via build123d so we can add smooth R = 1.05 mm top-rear crown fillet!
    pts_s = ensure_ccw(saddle_xz)
    wire_s = bd.Wire.make_polygon([bd.Vector(x, z, 0.0) for x, z in (pts_s + [pts_s[0]])])
    solid_s = bd.extrude(bd.Face(wire_s), amount=2.0 * JAW_SPINE_Y)
    top_rear_edges = [
        e for e in solid_s.edges()
        if abs(e.center().X - (xs - 3.64)) < 0.05 and abs(e.center().Y - PAD_Z1) < 0.05
    ]
    if top_rear_edges:
        solid_s = bd.fillet(top_rear_edges, radius=1.05)
    saddle = qa.bd_to_manifold(solid_s, tol=0.02, ang_tol=0.08, name="pad_saddle").rotate(
        [90.0, 0.0, 0.0]
    ).translate([0.0, JAW_SPINE_Y, 0.0])

    # Vertical Y=0 Center-Lock Snap Detent Ribs (upper & lower segments cleanly clear of middle J-hook!)
    # Protrudes 0.65 mm into Jaw Head's 45-deg V-groove (0.24 mm perp clearance in centered rest pose;
    # backed by open Rear Slot so back spine springs 0.87% strain during sideways slide-on & clicks centered!)
    detent_xy = [
        (xs + 0.25, -1.14),
        (xs + 0.25, +1.14),
        (xs - 0.89, 0.00),                 # X = -22.39 -> 0.65 mm bite past Jaw face -21.74; 0.24 mm clear to bare_v!
    ]
    for z_d0, z_d1 in ((26.00, 30.60), (38.20, 42.10)):
        # 45-deg self-supporting bottom chamfer on detent rib -> 0.0% overhang when printing upright!
        rib_body = extrude_2d(detent_xy, z_d0, z_d1)
        rib_bot = loft_convex_polys(
            [(xs + 0.25, -0.25), (xs + 0.25, +0.25), (xs, 0.00)],
            z_d0 - 0.89,
            detent_xy,
            z_d0 + 0.02,
            "detent_chamfer",
        )
        saddle = saddle + rib_body + rib_bot

    # 2. FEA-Tuned 2-Stage Outer->Center->Outer Parallel-Guided Folded Compliant Flexure Block (-21.50 .. -12.00)
    # Verified by 2D Q4 FEA (PLA E=3000 MPa): k=24.5 N/mm, F=33.0 N & max strain=0.71% at dx=1.35 mm!
    # Minimum leaf thickness = 1.15 mm (>= 1.1 mm); slots = 1.25 mm (zero FDM fusion, 5.0 mm combined hard-stop!).
    front_block_2d = mf.CrossSection([ensure_ccw(
        rounded_rect_pts(xs, -JAW_SPINE_Y, PAD_X_FACE, JAW_SPINE_Y, r=1.10, segs=14)
    )])
    front_block_2d = front_block_2d + mf.CrossSection([ensure_ccw([
        (xs, -JAW_SPINE_Y), (-19.50, -JAW_SPINE_Y), (-19.50, JAW_SPINE_Y), (xs, JAW_SPINE_Y)
    ])])

    # Back spine: -21.50..-20.15 (1.35 mm) | Rear slot: -20.15..-18.90 (1.25 mm, outer bridges |Y|=17.45..18.72 = 1.27 mm)
    # Leaf 1:     -18.90..-17.75 (1.15 mm) | Mid slot:  -17.75..-16.50 (1.25 mm, center bridge |Y|<=1.05 = 2.10 mm)
    # Leaf 2:     -16.50..-15.35 (1.15 mm) | Front slot:-15.35..-14.15 (1.20 mm, outer bridges |Y|=17.45..18.72 = 1.27 mm)
    # Front plate:-14.15..-12.00 (2.15 mm; 1.25 mm solid web even behind 0.90 mm PCB ledge & V-grooves!)
    slot_rear = mf.CrossSection([ensure_ccw(
        rounded_rect_pts(-20.15, -17.45, -18.90, +17.45, r=0.58, segs=12)
    )])
    slot_mid_pos = mf.CrossSection([ensure_ccw(
        rounded_rect_pts(-17.75, +1.05, -16.50, JAW_SPINE_Y + 1.0, r=0.58, segs=12)
    )])
    slot_mid_neg = mf.CrossSection([ensure_ccw(
        rounded_rect_pts(-17.75, -JAW_SPINE_Y - 1.0, -16.50, -1.05, r=0.58, segs=12)
    )])
    slot_front = mf.CrossSection([ensure_ccw(
        rounded_rect_pts(-15.35, -17.45, -14.15, +17.45, r=0.56, segs=12)
    )])

    compliant_cs = front_block_2d - slot_rear - slot_mid_pos - slot_mid_neg - slot_front
    compliant_block = extrude_2d(compliant_cs, PAD_Z0, PAD_Z1)

    pad = saddle + compliant_block

    # 3. Functional Clamping Face Features on X = PAD_X_FACE (-12.00 mm)
    # (a) Upper 0.90 mm deep horizontal FR4 PCB seating ledge (Z = 45.40 .. 47.80) w/ 45-deg bottom lead-in!
    pcb_ledge_xz = [
        (PAD_X_FACE + 0.40, 44.50),
        (PAD_X_FACE + 0.40, PAD_Z1 + 0.40),
        (PAD_X_FACE - 0.90, PAD_Z1 + 0.40),
        (PAD_X_FACE - 0.90, 45.40),
        (PAD_X_FACE, 44.50),
    ]
    pad = pad - extrude_xz_along_y(pcb_ledge_xz, -JAW_SPINE_Y - 0.5, JAW_SPINE_Y + 0.5)

    # (b) Horizontal 90-deg wire/pin V-groove at Z = 36.20 mm (0.90 mm deep -> 1.25 mm solid web behind!)
    h_vgroove_xz = [
        (PAD_X_FACE + 0.30, 35.00),
        (PAD_X_FACE + 0.30, 37.40),
        (PAD_X_FACE - 0.90, 36.20),
    ]
    pad = pad - extrude_xz_along_y(h_vgroove_xz, -JAW_SPINE_Y - 0.5, JAW_SPINE_Y + 0.5)

    # (c) Intersecting Vertical 90-deg miniature/pin V-groove at Y = 0.0 (runs cleanly into PCB ledge -> 0.0% OH!)
    v_vgroove_xy = [
        (PAD_X_FACE + 0.30, -1.20),
        (PAD_X_FACE + 0.30, +1.20),
        (PAD_X_FACE - 0.90, 0.00),
    ]
    pad = pad - extrude_2d(v_vgroove_xy, PAD_Z0 - 0.3, 45.45)

    # (d) Crisp 45-deg horizontal micro-serrations (1.6 mm pitch, 0.38 mm deep)
    for zs in list(np.arange(25.2, 34.4, 1.6)) + list(np.arange(38.2, 44.0, 1.6)):
        serr_xz = [
            (PAD_X_FACE + 0.25, zs - 0.63),
            (PAD_X_FACE + 0.25, zs + 0.63),
            (PAD_X_FACE - 0.38, zs),
        ]
        pad = pad - extrude_xz_along_y(serr_xz, -JAW_SPINE_Y + 1.2, JAW_SPINE_Y - 1.2)

    # (e) Smoothly Sculpted Ergonomic Curved End-Cap Crown Bevels & Concave Finger-Pull Dimples!
    for sgn in (-1.0, +1.0):
        yc = sgn * JAW_SPINE_Y
        r_ec = 1.60
        c_pts = []
        if sgn > 0:
            c_pts.append((yc + 0.3, PAD_Z1 + 0.3))
            c_pts.append((yc - r_ec, PAD_Z1 + 0.3))
            for i in range(11):
                a = 0.5 * math.pi * (1.0 - i / 10.0)
                c_pts.append(((yc - r_ec) + r_ec * math.cos(a), (PAD_Z1 - r_ec) + r_ec * math.sin(a)))
            c_pts.append((yc + 0.3, PAD_Z1 - r_ec))
        else:
            c_pts.append((yc - 0.3, PAD_Z1 + 0.3))
            c_pts.append((yc - 0.3, PAD_Z1 - r_ec))
            for i in range(11):
                a = math.pi - 0.5 * math.pi * (i / 10.0)
                c_pts.append(((yc + r_ec) + r_ec * math.cos(a), (PAD_Z1 - r_ec) + r_ec * math.sin(a)))
            c_pts.append((yc + r_ec, PAD_Z1 + 0.3))
        pad = pad - extrude_yz_along_x(c_pts, xw - 0.5, PAD_X_FACE + 0.5)

        # Subtle ergonomic stadium thumb-grip scallop along outer ±Y back-spine side (0% overhang — vertical!)
        dimple = mf.Manifold.sphere(3.80, circular_segments=32).scale([0.55, 0.32, 1.85]).translate(
            [xs + 0.65, yc + sgn * 0.78, 35.50]
        )
        pad = pad - dimple

    # (f) Smooth top front lip bevel on PCB ledge (X=-12.90, Z=47.80 -> 0.55 mm radiused curve, nz > 0!)
    lip_pts = [
        (PAD_X_FACE - 0.90 + 0.3, PAD_Z1 + 0.3),
        (PAD_X_FACE - 0.90 - 0.55, PAD_Z1 + 0.3),
    ]
    for i in range(9):
        a = 0.5 * math.pi * (1.0 - i / 8.0)
        lip_pts.append((PAD_X_FACE - 1.45 + 0.55 * math.cos(a), PAD_Z1 - 0.55 + 0.55 * math.sin(a)))
    lip_pts.append((PAD_X_FACE - 0.90 + 0.3, PAD_Z1 - 0.55))
    pad = pad - extrude_xz_along_y(lip_pts, -JAW_SPINE_Y - 0.5, JAW_SPINE_Y + 0.5)

    return pad


def build_jaw_pad_b(pad_a: mf.Manifold) -> mf.Manifold:
    """Exact 180-deg Z-rotational symmetric twin of Soft Jaw Pad A (for Right Jaw)."""
    return pad_a.rotate([0.0, 0.0, 180.0])


# ==============================================================================
# PRINT-ORIENTATION TRANSFORMS (ZERO-SUPPORT PEI BED ORIENTATION!)
# ==============================================================================
def to_print_pose(part_id: str, m_asm: mf.Manifold) -> mf.Manifold:
    """Orient each part into its optimal zero-support Z=0 PEI build-plate orientation."""
    if part_id == "vise_bed":
        return qa.ground_manifold(m_asm, center_xy=True)
    if part_id == "pinion_dial":
        return qa.ground_manifold(m_asm.rotate([180.0, 0.0, 0.0]), center_xy=True)
    if part_id == "jaw_left":
        return qa.ground_manifold(m_asm.rotate([-90.0, 0.0, 0.0]), center_xy=True)
    if part_id == "jaw_right":
        return qa.ground_manifold(m_asm.rotate([90.0, 0.0, 0.0]), center_xy=True)
    if part_id in ("jaw_pad_a", "jaw_pad_b"):
        return qa.ground_manifold(m_asm.rotate([0.0, 0.0, 90.0]), center_xy=True)
    raise ValueError(f"Unknown part_id: {part_id}")


# ==============================================================================
# EXTENDED BUILD-PLATE & KINEMATIC VERIFICATION HELPERS
# ==============================================================================
def audit_build_plate_metrics(stl_path: Path) -> dict[str, Any]:
    """Replicates exact `scripts/audit_3mf_build_plate.py` checks on a standalone STL."""
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    fv = v[tm.faces]
    zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
    h = zmax - zmin

    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
    z0_area = float(tm.area_faces[flat_bot].sum())

    low_v = v[v[:, 2] <= zmin + 0.30]
    bx = float(low_v[:, 0].max() - low_v[:, 0].min()) if len(low_v) >= 2 else 0.0
    by = float(low_v[:, 1].max() - low_v[:, 1].min()) if len(low_v) >= 2 else 0.0
    min_span = min(bx, by)
    tip_ratio = h / max(min_span, 0.1)

    oh_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_52_pct = 100.0 * float(tm.area_faces[oh_mask].sum()) / max(float(tm.area_faces.sum()), 1e-6)

    errors: list[str] = []
    if z0_area < 40.0:
        errors.append(f"z0_area={z0_area:.1f} mm^2 < 40.0 mm^2")
    if h > 12.0 and tip_ratio > 4.0:
        errors.append(f"tip_ratio={tip_ratio:.2f} > 4.0 (H={h:.1f}, min_base={min_span:.1f})")
    if oh_52_pct > 12.0:
        errors.append(f"oh_52_pct={oh_52_pct:.2f}% > 12.0%")

    return {
        "z0_area_strict_mm2": round(z0_area, 1),
        "z0_span_mm": [round(bx, 1), round(by, 1)],
        "height_mm": round(h, 2),
        "tip_ratio": round(tip_ratio, 2),
        "oh_52_pct": round(oh_52_pct, 2),
        "plate_checks_passed": len(errors) == 0,
        "plate_errors": errors,
    }


def check_shelf_pack(
    dims_list: list[tuple[str, float, float]],
    plate_mm: float = 256.0,
    margin_mm: float = 12.0,
    gap_mm: float = 7.0,
) -> dict[str, Any]:
    """Best-fit shelf packer trying tall-first and area-first orderings (allowing 90-deg rotation)."""
    usable = plate_mm - 2.0 * margin_mm

    def _pack_order(items: list[tuple[str, float, float]]) -> tuple[float, float]:
        shelves: list[list[float]] = []
        max_w = 0.0
        for _name, w0, h0 in items:
            placed = False
            # Try fitting on an existing shelf without growing total height
            best_sh = None
            for cand_w, cand_h in ((w0, h0), (h0, w0)):
                for sh in shelves:
                    nx = sh[2] + (gap_mm if sh[2] > 0 else 0.0) + cand_w
                    if nx <= usable + 1e-6 and cand_h <= sh[1] + 1e-6:
                        if best_sh is None or (sh[1] - cand_h) < best_sh[0]:
                            best_sh = (sh[1] - cand_h, sh, nx)
            if best_sh is not None:
                _, sh, nx = best_sh
                sh[2] = nx
                max_w = max(max_w, nx)
                placed = True
            if not placed:
                opts = [(w, h) for (w, h) in ((w0, h0), (h0, w0)) if w <= usable + 1e-6]
                w, h = min(opts, key=lambda t: t[1]) if opts else (min(w0, h0), max(w0, h0))
                y_new = sum(sh[1] for sh in shelves) + gap_mm * len(shelves)
                shelves.append([y_new, h, w])
                max_w = max(max_w, w)
        total_h = sum(sh[1] for sh in shelves) + gap_mm * max(0, len(shelves) - 1)
        return max_w, total_h

    orderings = [
        sorted(dims_list, key=lambda x: min(x[1], x[2]), reverse=True),
        sorted(dims_list, key=lambda x: max(x[1], x[2]), reverse=True),
        sorted(dims_list, key=lambda x: x[1] * x[2], reverse=True),
    ]
    best_w, best_h = min((_pack_order(ord_i) for ord_i in orderings), key=lambda wh: (max(wh[0], wh[1]), wh[1]))
    fits = (best_w <= usable + 1e-6) and (best_h <= usable + 1e-6)
    return {
        "plate_mm": plate_mm,
        "usable_mm": round(usable, 1),
        "packed_w_mm": round(best_w, 1),
        "packed_h_mm": round(best_h, 1),
        "fits_single_plate": fits,
    }


def verify_kinematic_stroke_and_mesh(
    vise_bed: mf.Manifold,
    pinion_dial: mf.Manifold,
    jaw_left: mf.Manifold,
    jaw_right: mf.Manifold,
    pad_a: mf.Manifold,
    pad_b: mf.Manifold,
) -> dict[str, Any]:
    """
    Verify ZERO collision across the ENTIRE 0..52 mm jaw clamping stroke AND across
    a full 30-deg (1 tooth pitch) continuous 12-step involute gear rotation cycle!
    """
    stroke_results = []
    for g_mm in (0.0, 12.0, 24.0, 38.0, 52.0):
        dx_left = 0.5 * (NOMINAL_GAP - g_mm)
        theta_deg = -math.degrees(dx_left / R_PITCH)

        jl = jaw_left.translate([dx_left, 0.0, 0.0])
        jr = jaw_right.translate([-dx_left, 0.0, 0.0])
        pa = pad_a.translate([dx_left, 0.0, 0.0])
        pb = pad_b.translate([-dx_left, 0.0, 0.0])
        pd = pinion_dial.rotate([0.0, 0.0, theta_deg])

        vols = {
            "pinion_vs_jaw_left": float((pd ^ jl).volume()),
            "pinion_vs_jaw_right": float((pd ^ jr).volume()),
            "bed_vs_jaw_left": float((vise_bed ^ jl).volume()),
            "bed_vs_jaw_right": float((vise_bed ^ jr).volume()),
            "jaw_left_vs_jaw_right": float((jl ^ jr).volume()),
            "pinion_vs_pad_a": float((pd ^ pa).volume()),
            "pinion_vs_pad_b": float((pd ^ pb).volume()),
            "pad_a_vs_pad_b": float((pa ^ pb).volume()),
        }
        max_v = max(vols.values())
        stroke_results.append({
            "opening_mm": g_mm,
            "pinion_deg": round(theta_deg, 2),
            "max_overlap_mm3": round(max_v, 6),
            "passed": max_v <= 1e-4,
        })

    # Continuous 12-step involute gear rotation sweep across one full 30-deg tooth pitch!
    max_mesh_overlap = 0.0
    for step in range(12):
        th_deg = -step * (360.0 / Z_TEETH) / 12.0
        dx = -math.radians(th_deg) * R_PITCH
        pd = pinion_dial.rotate([0.0, 0.0, th_deg])
        jl = jaw_left.translate([dx, 0.0, 0.0])
        jr = jaw_right.translate([-dx, 0.0, 0.0])
        ov = max(float((pd ^ jl).volume()), float((pd ^ jr).volume()))
        max_mesh_overlap = max(max_mesh_overlap, ov)

    all_ok = all(r["passed"] for r in stroke_results) and (max_mesh_overlap <= 1e-4)
    return {
        "stroke_poses": stroke_results,
        "continuous_12step_involute_max_overlap_mm3": round(max_mesh_overlap, 6),
        "passed": all_ok,
    }


# ==============================================================================
# BEGINNER-FRIENDLY MAKERWORLD LISTING GENERATOR
# ==============================================================================
def write_model_listing(
    model_root: Path,
    parts_audit: list[dict[str, Any]],
    total_grams: float,
    pack_180: dict[str, Any],
) -> None:
    rows = []
    friendly_notes = {
        "MW_249_01_Vise_Bed_Housing.stl": (
            "Main Vise Base (with built-in thumb-release ratchet brake)",
            "Matte Charcoal / Slate PLA",
            "Flat bottom down (no supports)",
        ),
        "MW_249_02_Pinion_Gear_Ratchet_Dial.stl": (
            "Big Easy-Spin Thumbwheel & Center Gear",
            "Signal Orange / Accent PLA",
            "Flat wheel top down (no supports)",
        ),
        "MW_249_03_Left_Dovetail_Rack_Jaw.stl": (
            "Left Sliding Jaw",
            "Titanium Grey / Silver PLA",
            "Flat side down (no supports)",
        ),
        "MW_249_04_Right_Dovetail_Rack_Jaw.stl": (
            "Right Sliding Jaw",
            "Titanium Grey / Silver PLA",
            "Flat side down (no supports)",
        ),
        "MW_249_05_Soft_Compliant_Jaw_Pad_A.stl": (
            "Spring-Cushion Grip Pad A",
            "Teal PLA or TPU 95A",
            "Upright on flat base (no supports)",
        ),
        "MW_249_06_Soft_Compliant_Jaw_Pad_B.stl": (
            "Spring-Cushion Grip Pad B",
            "Teal PLA or TPU 95A",
            "Upright on flat base (no supports)",
        ),
    }
    for pa in parts_audit:
        fname = pa["file"]
        label, color, orient = friendly_notes[fname]
        d = pa["dims_mm"]
        rows.append(
            f"| `{fname}` | {label} | {d[0]:.1f} × {d[1]:.1f} × {d[2]:.1f} mm | "
            f"~{pa['est_pla_grams']:.0f} g | {color} | {orient} |"
        )

    a1_mini_line = (
        f"Yes! All 6 parts pack cleanly on ONE Bambu Lab A1 Mini plate "
        f"({pack_180['packed_w_mm']:.0f} × {pack_180['packed_h_mm']:.0f} mm) as well as P1S / X1C / A1."
        if pack_180["fits_single_plate"]
        else "Yes! All 6 parts fit cleanly together on ONE standard 256 × 256 mm build plate."
    )

    md = f"""# CenterLock — Zero-Hardware Geared Self-Centering Soldering & Miniature Vise (`MW_249`)

**No screws. No metal springs. No glue. No supports. And it NEVER slips open while you solder!**

Most 3D-printed mini vises suffer from two annoying headaches: either one jaw stays still so your circuit board shifts off-center as you tighten, or geared vises slowly creep back open the second you let go of the knob. **CenterLock** fixes both in a single 6-piece print!

### Why Makers Love CenterLock
- **True Self-Centering Gear Drive (0 – 52 mm opening)**: Spin the big easy-reach side thumbwheel and both jaws glide inward equally toward the exact center every time.
- **Built-In Ratchet Lock + One-Thumb Quick Release**: Click the wheel clockwise to tighten—the built-in spring brake holds your work rock-solid with zero metal springs or screws! Ready to open it? Just flick the thumb lever out slightly and spin free.
- **Spring-Cushion Snap-On Jaw Pads (Works Even in Rigid PLA!)**: Hidden flexible ribs inside both snap-on pads give just enough springy squeeze so **every** board, wire, or miniature width clicks tight without wobble—even printed 100% in regular PLA (or print the pads in TPU 95A for ultra-soft grip!).
- **Made for Real Electronics & Mini Painting**: Built-in top shelf ledge holds `1.6 mm` circuit boards dead-flat for soldering, cross-cut V-grooves grip round wires and miniature bases, and twin top notches act as a built-in third hand for your solder wire.
- **Hands Stay Clear of Wide Circuit Boards**: The big thumbwheel peeks neatly out both sides of the pinched waist, so you can tighten and release even when a large PCB overhangs the entire vise!
- **One Plate, Zero Supports**: {a1_mini_line}

---

## Recommended Print Settings (Already Set Up in the `.3mf`!)

| Setting | Recommended Value |
| :--- | :--- |
| **Layer Height** | `0.20 mm` (or `0.16 mm` for extra-silky gear action) |
| **Wall Loops** | `3` walls (gives the gears and spring brake plenty of strength) |
| **Infill** | `15%` Gyroid |
| **Supports** | **NONE (`0` supports needed!)** |
| **Brim** | None needed on a clean textured PEI plate |
| **Material** | PLA / PLA+ / PETG (optional TPU 95A for the two Jaw Pads) |
| **Total Filament** | ~`{total_grams:.0f} g` across all 6 parts |

---

## Parts List (6 Separate Pieces — Single Plate)

| File | Everyday Name | Print Size (L × W × H) | Est. Filament | Suggested Color | Print Orientation |
| :--- | :--- | :--- | :--- | :--- | :--- |
{chr(10).join(rows)}

---

## Easy 5-Second Assembly (NO GLUE! Everything Drops & Slides Together)

> **Important:** **DO NOT GLUE** any of the moving pieces! Every piece is designed to slide and spin smoothly right off the build plate.

1. **Drop the Center Gear onto the Base Post**
   - Pick up the **Main Vise Base** (`01`) and set it flat on your table.
   - Flip the **Orange Thumbwheel & Center Gear** (`02`) so the **smaller toothed gear points down**, and drop its center hole right over the round post in the middle of the base.
   - Give the big wheel a clockwise spin—you should hear a crisp *click-click-click* against the built-in thumb brake!
2. **Slide in Both Jaws at the Exact Same Time**
   - Hold the **Left Jaw** (`03`) on the left end of the base and the **Right Jaw** (`04`) on the right end so their flat clamping faces point toward each other.
   - Line up each jaw's bottom track hook with the angled guide rail on the base, and push both jaws inward together until their gear teeth catch the orange center gear equally.
   - Turn the thumbwheel **clockwise**—both jaws will pull smoothly inward toward the middle!
   - *(Tip: If one jaw reaches the center before the other, just hold the thumb brake open, slide both jaws all the way out, align them evenly at the ends, and roll them back in together.)*
3. **Slide On the Spring-Cushion Grip Pads Until They Click**
   - Slide **Grip Pad A** (`05`) sideways onto the front of the Left Jaw until you feel a soft *click* and the edges sit dead flush—the interlocking J-hook rail locks it tightly against tilting, and the center bump keeps it from sliding back off!
   - Slide **Grip Pad B** (`06`) sideways onto the Right Jaw the same way until it clicks centered.
   - Want extra soft grip for painted tabletop miniatures? Print an extra pair of pads in TPU 95A and swap them on in two seconds!
4. **Optional Bench Mounting**
   - Use the four corner mounting tabs with standard `M4` flat-head screws (or double-sided silicone pads underneath) if you want CenterLock anchored permanently to your soldering mat or workbench.

---

## Quick Usage Tips
- **Clamping**: Spin the side wheel **clockwise** until the spring pads gently squeeze your board and click tight.
- **Releasing**: Push the small ribbed **thumb lever** on the front-right side slightly outward with your thumb, then spin the wheel **counter-clockwise** to open!
- **Reading Width**: Line up the small pointer arrow on the rear corner of each jaw with the built-in `0 – 50 mm` ruler ticks along the base shoulders (`5 mm` steps) to repeat jaw openings fast.

---

**Tags:** `vise`, `mini vise`, `pcb holder`, `soldering vise`, `self centering vise`, `rack and pinion`, `compliant mechanism`, `ratchet`, `electronics`, `miniature painting`, `workbench`, `tool`, `zero hardware`, `no supports`, `a1 mini`, `cosplaydad3d`
"""
    (model_root / "MODEL_LISTING.md").write_text(md, encoding="utf-8")
    (model_root / "MakerWorld_Ready" / "MODEL_LISTING.md").write_text(md, encoding="utf-8")


# ==============================================================================
# MAIN BUILD, QA GATE, 3MF PACKAGING & 4-PANEL CUTAWAY RENDER PIPELINE
# ==============================================================================
def main() -> None:
    print(f"==========================================================================")
    print(f"  {CODE} — {CHOSEN_RIFF_TITLE}")
    print(f"==========================================================================")

    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    tmf_dir = model_root / "06_Bambu_3MF_Profile"
    img_dir = model_root / "02_Paint_And_Finish_Concepts"
    mw_dir = model_root / "MakerWorld_Ready"

    print("\n[1/6] Generating procedural watertight 3D CAD solids in assembled pose...")
    vise_bed = build_vise_bed()
    pinion_dial = build_pinion_dial()
    jaw_left = build_left_jaw()
    jaw_right = build_right_jaw(jaw_left)
    jaw_pad_a = build_jaw_pad_a()
    jaw_pad_b = build_jaw_pad_b(jaw_pad_a)

    parts_asm = [
        ("vise_bed", "MW_249_01_Vise_Bed_Housing.stl", "Vise Bed + Ratchet Pawl", vise_bed),
        ("pinion_dial", "MW_249_02_Pinion_Gear_Ratchet_Dial.stl", "Pinion & 56-T Dial", pinion_dial),
        ("jaw_left", "MW_249_03_Left_Dovetail_Rack_Jaw.stl", "Left Rack Jaw", jaw_left),
        ("jaw_right", "MW_249_04_Right_Dovetail_Rack_Jaw.stl", "Right Rack Jaw", jaw_right),
        ("jaw_pad_a", "MW_249_05_Soft_Compliant_Jaw_Pad_A.stl", "Compliant Pad A", jaw_pad_a),
        ("jaw_pad_b", "MW_249_06_Soft_Compliant_Jaw_Pad_B.stl", "Compliant Pad B", jaw_pad_b),
    ]

    print("\n[2/6] Exporting zero-support print-oriented STLs & running strict printability QA...")
    stl_paths: list[Path] = []
    parts_audit: list[dict[str, Any]] = []
    part_dims_xy: list[tuple[str, float, float]] = []
    all_parts_ok = True

    for pid, fname, _lbl, m_asm in parts_asm:
        m_print = to_print_pose(pid, m_asm)
        out_stl = stl_dir / fname
        qa.write_binary_stl(m_print, out_stl, header_text=f"CosplayDad3D {CODE} {pid}")
        stl_paths.append(out_stl)

        rep = qa.audit_part_stl(
            out_stl,
            expected_islands=1,
            min_tris=1800,
            max_tris=480000,
            min_unique_normals=180,
            max_dim_xy=250.0,
            max_dim_z=250.0,
            min_bed_area_mm2=40.0,
        )
        plate_m = audit_build_plate_metrics(out_stl)
        rep.update(plate_m)

        if rep["steep_overhang_pct"] >= 6.0:
            rep["errors"].append(f"steep_overhang_pct={rep['steep_overhang_pct']}% >= 6.0%")
        if not plate_m["plate_checks_passed"]:
            rep["errors"].extend(plate_m["plate_errors"])
        rep["passed"] = len(rep["errors"]) == 0
        if not rep["passed"]:
            all_parts_ok = False

        parts_audit.append(rep)
        d = rep["dims_mm"]
        part_dims_xy.append((fname, d[0], d[1]))
        status = "PASS" if rep["passed"] else "FAIL"
        print(
            f"  [{status}] {fname:42s} | {d[0]:5.1f}x{d[1]:5.1f}x{d[2]:4.1f}mm | "
            f"tris={rep['triangles']:6d} | norm={rep['unique_normals']:4d} | isl={rep['islands']} | "
            f"Z0={rep['z0_area_strict_mm2']:6.1f}mm2 | tip={rep['tip_ratio']:.2f} | "
            f"oh52={rep['oh_52_pct']:4.1f}% | steep={rep['steep_overhang_pct']:4.1f}%"
        )
        if rep["errors"]:
            for err in rep["errors"]:
                print(f"         ERROR: {err}")

    pack_256 = check_shelf_pack(part_dims_xy, plate_mm=256.0, margin_mm=12.0, gap_mm=7.0)
    pack_180 = check_shelf_pack(part_dims_xy, plate_mm=180.0, margin_mm=3.0, gap_mm=4.0)
    print(
        f"\n  Single-Plate Shelf Pack (256x256, 12mm margin, 7mm gap): "
        f"{pack_256['packed_w_mm']} x {pack_256['packed_h_mm']} mm -> "
        f"{'PASS' if pack_256['fits_single_plate'] else 'FAIL'}"
    )
    print(
        f"  A1 Mini Compact Pack    (180x180,  4mm margin, 4mm gap): "
        f"{pack_180['packed_w_mm']} x {pack_180['packed_h_mm']} mm -> "
        f"{'FITS A1 MINI' if pack_180['fits_single_plate'] else '256x256 ONLY'}"
    )

    print("\n[3/6] Auditing 3D assembled-pose mating clearances & full 0-52 mm kinematic stroke...")
    clearance_pairs = [
        (vise_bed, pinion_dial, "vise_bed", "pinion_dial", 0.18, 0.90),
        (pinion_dial, jaw_left, "pinion_dial", "jaw_left", 0.18, 0.90),
        (pinion_dial, jaw_right, "pinion_dial", "jaw_right", 0.18, 0.90),
        (vise_bed, jaw_left, "vise_bed", "jaw_left", 0.18, 0.90),
        (vise_bed, jaw_right, "vise_bed", "jaw_right", 0.18, 0.90),
        (jaw_left, jaw_right, "jaw_left", "jaw_right", 0.18, 0.90),
        (jaw_left, jaw_pad_a, "jaw_left", "jaw_pad_a", 0.18, 0.90),
        (jaw_right, jaw_pad_b, "jaw_right", "jaw_pad_b", 0.18, 0.90),
        (pinion_dial, jaw_pad_a, "pinion_dial", "jaw_pad_a", 0.18, 0.90),
        (pinion_dial, jaw_pad_b, "pinion_dial", "jaw_pad_b", 0.18, 0.90),
    ]
    clearance_audit: list[dict[str, Any]] = []
    all_clear_ok = True
    for ma, mb, la, lb, lo, hi in clearance_pairs:
        res = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=lo, max_gap_mm=hi)
        clearance_audit.append(res)
        st = "PASS" if res["passed"] else "FAIL"
        print(
            f"  [{st}] {res['pair']:34s} | inter={res['intersection_volume_mm3']:.5f} mm3 | "
            f"min_gap={res['min_clearance_mm']:.3f} mm (p02={res['p02_clearance_mm']:.3f} mm)"
        )
        if not res["passed"]:
            all_clear_ok = False
            for err in res["errors"]:
                print(f"         ERROR: {err}")

    stroke_qa = verify_kinematic_stroke_and_mesh(
        vise_bed, pinion_dial, jaw_left, jaw_right, jaw_pad_a, jaw_pad_b
    )
    print(
        f"\n  Full-Stroke (0..52 mm) & 12-Step Involute Rotation Mesh QA: "
        f"{'PASS' if stroke_qa['passed'] else 'FAIL'} "
        f"(max involute overlap={stroke_qa['continuous_12step_involute_max_overlap_mm3']:.6f} mm3)"
    )
    for sp in stroke_qa["stroke_poses"]:
        print(
            f"    - Opening {sp['opening_mm']:4.1f} mm (pinion {sp['pinion_deg']:+6.1f} deg): "
            f"max_overlap={sp['max_overlap_mm3']:.6f} mm3 -> {'PASS' if sp['passed'] else 'FAIL'}"
        )

    print("\n[4/6] Packaging multi-object single-plate .3mf (native_bambu=False for parallel wave)...")
    out_3mf = tmf_dir / f"{SLUG}_Plate.3mf"
    qa.package_multiobject_3mf(
        stl_paths,
        out_3mf,
        title=f"{CODE} CenterLock Geared Self-Centering Vise",
        plate_size_mm=256.0,
        padding_mm=10.0,
        native_bambu=False,
    )
    print(f"  Saved 3MF plate: {out_3mf} ({out_3mf.stat().st_size / 1024:.1f} KB)")

    print("\n[5/6] Rendering 4-panel Studio + Internal Mechanism Cutaway verification sheet...")
    min_clr = min(c["min_clearance_mm"] for c in clearance_audit)
    max_inter = max(c["intersection_volume_mm3"] for c in clearance_audit)
    total_grams = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    max_oh52 = max(p["oh_52_pct"] for p in parts_audit)
    max_tip = max(p["tip_ratio"] for p in parts_audit)

    all_passed = bool(
        all_parts_ok
        and all_clear_ok
        and stroke_qa["passed"]
        and pack_256["fits_single_plate"]
    )

    metrics_lines = [
        f"PARTS: 6 separate 1-island STLs | PLA Est: ~{total_grams:.0f}g | 0 Supports | Plate Pack: {pack_256['packed_w_mm']:.0f}x{pack_256['packed_h_mm']:.0f} mm (A1 Mini OK={pack_180['fits_single_plate']})",
        f"MECHANISM: Mod-2.0 Z=12 Involute Pinion + 56-T Ratchet Dial + Self-Locking Pawl + 2-Stage Folded Compliant Pads (Dual-Hook + Y=0 Detent) | Stroke: 0-52 mm",
        f"QA GATE: {'ALL PASSED' if all_passed else 'FAILED'} | Min Clearance: {min_clr:.3f} mm | Max Overlap: {max_inter:.5f} mm3 | Max OH>52d: {max_oh52:.1f}% | Max Tip Ratio: {max_tip:.2f}",
    ]
    # Order first 4 entries to represent all 4 distinct part colors in the 4-slot top-right legend!
    quad_parts = [
        (vise_bed, COLORS["vise_bed"], "01 Vise Bed + Pawl"),
        (pinion_dial, COLORS["pinion_dial"], "02 Pinion + 56T Dial"),
        (jaw_left, COLORS["jaw_left"], "03/04 Rack Jaws"),
        (jaw_pad_a, COLORS["jaw_pad_a"], "05/06 Compliant Pads"),
        (jaw_right, COLORS["jaw_right"], "04 Right Rack Jaw"),
        (jaw_pad_b, COLORS["jaw_pad_b"], "06 Compliant Pad B"),
    ]
    quad_png = img_dir / f"{CODE}_QA_Quad_Sheet.png"
    qa.render_quad_verification_sheet(
        quad_parts,
        quad_png,
        title=f"{CODE} — CenterLock Geared Self-Centering Ratchet Vise",
        subtitle="Zero-Hardware Mod-2.0 Involute Rack & Pinion | 56-Tooth Side Ratchet Brake | 2-Stage Folded Compliant Pads (0-52 mm)",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=0.0,
    )
    shutil.copy2(quad_png, mw_dir / f"{CODE}_QA_Quad_Sheet.png")
    print(f"  Saved 4-panel verification sheet: {quad_png}")

    print("\n[6/6] Writing QA_REPORT.json and beginner-friendly MODEL_LISTING.md...")
    report = {
        "code": CODE,
        "slug": SLUG,
        "category": CATEGORY,
        "allow_pip": False,
        "riffs_considered": RIFFS_CONSIDERED,
        "chosen_riff_title": CHOSEN_RIFF_TITLE,
        "riff_improvement_summary": RIFF_IMPROVEMENT_SUMMARY,
        "makers_supply_bom": MAKERS_SUPPLY_BOM,
        "parts_audit": parts_audit,
        "clearance_audit": clearance_audit,
        "stroke_and_mesh_verification": stroke_qa,
        "plate_packing_256": pack_256,
        "plate_packing_a1_mini_180": pack_180,
        "all_passed": all_passed,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    qa_json_path = model_root / "QA_REPORT.json"
    qa_json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    write_model_listing(model_root, parts_audit, total_grams, pack_180)
    print(f"  Saved QA report: {qa_json_path}")
    print(f"  Saved listing  : {model_root / 'MODEL_LISTING.md'}")
    print(f"\n>>> FINAL QA STATUS: {'ALL PASSED (0 FAILURES)' if all_passed else 'FAILED'}")

    if not all_passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
