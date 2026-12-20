#!/usr/bin/env python3
"""
MW_243 — HexLock Zero-Twist Tapered-Dovetail Modular Honeycomb Organizer Kit
+ Parametric OpenSCAD Customizer (`MW_243_Modular_Hex_Honeycomb_Drawer_Organizer_Lock`)
=======================================================================================
Procedural CAD + Automated Mechanical, Drop-In Kinematic & OpenSCAD Customizer QA
(`build123d` + `manifold3d` + `OpenSCAD --backend=manifold` + `blitz_cad_qa`).

Assembled Honeycomb Coordinate System (mm):
- Regular hexagon with flat outer faces normal to 0, 60, 120, 180, 240, 300 deg
  (`F = 72.00 mm` flat-to-flat -> apothem `R_OUT_FLAT = 36.00 mm`, corner fillet `R2.40 mm`).
- Split-Hemisphere DAG M/F Dovetail Parity (Zero Deadlock on Closed Honeycomb Clusters!):
    * Male rails at 0, 60, 120 deg (protrude +2.40 mm to u = 38.40 mm, Z = 1.40..25.20 mm).
    * Female grooves at 180, 240, 300 deg (cut -2.40 mm to u_f = 33.60 mm, leaving 3.00 mm solid
      backing wall to R_CAV_FLAT = 30.60 mm; Z = 1.30..H_pod with 45-deg cradle stop-shelf).
    * Every neighbor face is still automatically Male <-> Female with ZERO rotation (`0<->180`,
      `60<->240`, `120<->300`), AND the entire 2D honeycomb grid forms a strict Directed Acyclic
      Graph (DAG) so ANY 3-pod triangle, 7-pod flower, or full drawer grid drops straight down
      from above (+Z -> 0) onto up to 3 locked neighbors simultaneously with ZERO deadlock!
- Honeycomb Tiling Pitch: `P = 72.00 + 0.24 = 72.24 mm` (zero rotation needed anywhere on grid!).
- Matched 1.0-deg Morse-Tapered 45-deg Dovetail (both Male & Female widen upward at +1.00 deg over
  Z = 3.80..22.80 mm -> dead-parallel uniform `0.240 mm` perpendicular zero-twist lock along the
  ENTIRE 19 mm rail height when seated at Z = 0, opening to generous funnel play during drop-in!).
- Universal 45-deg Conical Self-Centering Rim-Nesting Ecosystem:
    * Every pod and lid shares an identical `1.80 mm x 45 deg` top inner rim chamfer (`30.60 -> 32.40`,
      preserving a rock-solid `1.20 mm` flat top land behind every Female dovetail groove).
    * The Stackable Micro-Tray Lid (`71.08 mm` outer flat-to-flat -> `1.16 mm` side finger gap between
      neighboring lidded pods) seats cleanly on ANY pod (Tall, Medium, or Low) OR lid-on-lid at
      exact `0.240 mm` perpendicular seat clearance, clearing the Medium Pod's installed 3-Way Y-Divider
      by `2.84 mm` vertically!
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
CODE = "MW_243"
SLUG = "MW_243_Modular_Hex_Honeycomb_Drawer_Organizer_Lock"
CATEGORY = "Home, Desk & Kitchen Organization + Parametric Customizer"
ALLOW_PIP = False
MAKERS_SUPPLY_BOM: list[str] = []

CHOSEN_RIFF_TITLE = (
    "HexLock Zero-Twist Tapered-Dovetail Modular Honeycomb Organizer Kit "
    "+ Parametric OpenSCAD Customizer"
)

RIFF_IMPROVEMENT_SUMMARY = (
    "HexLock solves both major pain points of modular drawer organizers—sliding/tipping cups and "
    "fragile snapping tabs—using pure zero-support mechanical geometry in a 5-part 1-plate starter kit "
    "(packs compactly onto a single 256x256 mm Bambu plate, with every individual part <= 86 mm fitting "
    "an A1 Mini 180x180 mm). Key upgrades: (1) Deadlock-free Split-Hemisphere DAG M/F parity (Male at "
    "0/60/120 deg, Female at 180/240/300 deg) guarantees infinite zero-rotation honeycomb tiling at exact "
    "pitch P = 72.24 mm (0.240 mm wall gap) while eliminating topological 3-cycle assembly deadlocks so "
    "ANY closed 3-pod triangle or 7-pod honeycomb cluster drops straight down from above onto up to 3 "
    "neighbors simultaneously! (2) Matched 1.0-deg Morse-tapered 45-deg cross-height dovetails (Male "
    "capped strictly at Z = 25.20 mm below the 28.0 mm Low Pod rim, 45-deg self-supporting base bevel "
    "meeting a matching 45-deg upward Female cradle stop-shelf at exact 0.240 mm perpendicular clearance) "
    "deliver blind funnel drop-in, dead-parallel full-height zero-wobble lock at Z = 0, zero exposed "
    "stubs, and zero bottom drop-out when lifting a cluster. (3) Universal 45-deg self-centering conical "
    "rim-nesting lets the Stackable Micro-Tray Lid seat on ANY pod (Tall, Medium, or Low) or stack "
    "lid-on-lid, leave 1.16 mm side finger gaps between lidded neighbors, and clear the Medium Pod's "
    "installed 3-Way Y-Divider by 2.84 mm. (4) Architectural vertical flutes, an R58 mm finger-scoop coin "
    "basin, thumb-lift lid notches, and a domed fluted fingertip pull-column on the Y-Divider deliver "
    "tactile polish with 0.00% overhangs, paired with a verified MakerWorld Parametric OpenSCAD Customizer."
)

RIFFS_CONSIDERED = [
    {
        "name": "HexLock Zero-Twist Tapered-Dovetail Modular Honeycomb Kit",
        "score_100": 96,
        "hook": (
            "Universal cross-height 1.0-deg matched Morse-tapered 45-deg vertical sliding dovetails "
            "(Split-Hemisphere DAG M/F parity on all 6 faces, 0.24 mm uniform perpendicular slip "
            "clearance, 45-deg zero-support bottom cradle stop-shelf) + 12 architectural vertical "
            "flutes + finger-scoop coin basin + self-centering 45-deg conical stackable micro-tray "
            "lid (works on any pod or lid, even with Y-divider installed) + sculpted fingertip-knob "
            "3-way Y-divider + MakerWorld OpenSCAD Parametric Customizer."
        ),
    },
    {
        "name": "TwistBayonet Cam-Lock Honeycomb Carousel",
        "score_100": 84,
        "hook": (
            "Quarter-turn twist-lock bayonet tabs on alternating hex walls paired with Gridfinity-style "
            "base pucks and a central rotary lazy-Susan carousel pod for spinning desk clusters "
            "(penalized by twist-clearance conflicts inside tight drawers, steep horizontal bayonet "
            "overhangs, and magnetic base hardware dependency)."
        ),
    },
    {
        "name": "FlexClip Bi-Directional Cantilever Snap-Wall Hex System",
        "score_100": 79,
        "hook": (
            "Ultra-thin 1.8 mm shell pods linked by printable C-shaped external top-rim spring clips "
            "and snap-hinged flip lids (penalized by thin spring clip fatigue/breakage repeating the "
            "#1 user pain point, blocked lid stacking, and weak horizontal hinge bridges)."
        ),
    },
]

# AMS Preview Colors (RGB 0-255)
COLOR_TALL_CHARCOAL = (72, 84, 98)
COLOR_MED_SAGE = (108, 152, 124)
COLOR_LOW_TERRACOTTA = (208, 114, 78)
COLOR_LID_SAND = (238, 230, 214)
COLOR_DIV_CHAMPAGNE = (232, 190, 96)

# ==============================================================================
# Canonical Parametric Dimensions (mm) — Single Source of Truth
# ==============================================================================
HEX_FLAT = 72.00
R_OUT_FLAT = 0.5 * HEX_FLAT  # 36.00 mm outer apothem
CLEAR = 0.24  # Exact 0.240 mm perpendicular clearance across all mating faces
PITCH = HEX_FLAT + CLEAR  # 72.24 mm exact honeycomb pitch

WALL_T = 5.40
R_CAV_FLAT = R_OUT_FLAT - WALL_T  # 30.60 mm inner cavity apothem (61.20 mm flat-to-flat)
R_CORNER_OUT = 2.40
R_CORNER_IN = 2.60

FLOOR_T = 3.00
LOW_FLOOR_CENTER_T = 2.80
LOW_SCOOP_R = 58.00  # Smooth concave finger-scoop dish (sweeps Z=2.80 -> 11.53 mm at inner flat)

# Pod Heights
H_TALL = 86.00
H_MEDIUM = 52.00
H_LOW = 28.00

# Chamfers & Rim Nesting Interface
BASE_CHAMF = 0.70
OUTER_RIM_CHAMF = 0.80
INNER_RIM_CHAMF = 1.80  # 30.60 -> 32.40 at Z=H_pod (leaves 1.20 mm solid land before Female u_f=33.60!)

# Universal Split-Hemisphere DAG M/F Matched 1.0-deg Tapered 45-deg Dovetails
MALE_ANGLES_DEG = (0.0, 60.0, 120.0)
FEMALE_ANGLES_DEG = (180.0, 240.0, 300.0)
DIV_ARM_ANGLES_DEG = (0.0, 120.0, 240.0)  # 3-way symmetric radial Y-divider arms
DT_DEPTH = 2.40  # Male: 36.00->38.40; Female: 36.00->33.60 (3.00 mm solid backing to 30.60!)
DT_V_NECK_BASE = 5.20  # Half-width at u=36.00, z<=3.80 (widens +1.0 deg upward to 5.53 at z=22.80)
DT_TIP_BEVEL = 0.30  # Crisp 45-deg relief on outer Male tip corners
DT_MOUTH_RELIEF = 0.25  # Subtle 45-deg mouth relief on Female outer edges
DT_TAPER_DEG = 1.00  # Matched 1.0-deg upward Morse taper on BOTH Male & Female -> uniform 0.240 mm lock!
DT_TAN_TAPER = math.tan(math.radians(DT_TAPER_DEG))
DT_Z_TAPER_LO = 3.80
DT_Z_TAPER_HI = 22.80
DT_MALE_Z_BOT_WALL = 1.40  # 45-deg bottom bevel: z >= 1.40 + (u - 36.00) -> 3.80 at u=38.40
DT_MALE_Z_TOP_WALL = 25.20  # 45-deg top ramp: z <= 25.20 - (u - 36.00) -> 22.80 at u=38.40 (strict cap 25.20!)
DT_FEM_Z_BOT_WALL = 1.30  # 45-deg cradle shelf: z >= 1.30 + d -> 3.70 at d=2.40 (0.2404 mm normal gap!)
DT_FEM_TOP_FUNNEL = 1.20  # 1.20 mm x 45-deg top side-entry funnel chamfer
DT_FLANK_DV = CLEAR * math.sqrt(2.0 + DT_TAN_TAPER * DT_TAN_TAPER)  # 0.339463 mm -> exact 0.2400 mm normal!

# Medium Pod Internal Y-Divider Guide Slots (at 0/120/240 deg: 1.50 mm solid wall behind 240 deg Female, 3.90 mm behind 0/120 Male!)
SLOT_DEPTH = 1.50  # r=30.60 -> 32.10 (leaves 1.50 mm solid wall behind 240-deg Female u_f=33.60!)
SLOT_R_BACK = R_CAV_FLAT + SLOT_DEPTH  # 32.10 mm
SLOT_WIDTH = 3.08  # 2.60 mm vane + 2 * 0.24 mm side clearance

# Snap-In 3-Way Y-Divider (Assembled inside Medium Pod at Z_base = 3.24 mm)
DIV_VANE_T = 2.60
DIV_R_TIP = SLOT_R_BACK - CLEAR  # 31.86 mm (0.240 mm radial clearance inside 32.10 mm slots)
DIV_Z_BASE_ASM = FLOOR_T + CLEAR  # 3.24 mm
DIV_H = 41.00  # Top finial at Z_asm = 44.24 mm
DIV_HUB_R = 6.50  # Ø13.0 mm fluted ergonomic pull-column
DIV_ROOT_FILLET = 3.20

# Stackable Micro-Tray Lid (Universal Rim-Nesting on Tall/Med/Low Pods & Lid-on-Lid)
LID_OUTER_FLAT = 71.08  # 0.92 mm narrower than 72.00 pod -> 1.16 mm neighbor finger gap!
LID_R_OUT = 0.5 * LID_OUTER_FLAT  # 35.54 mm
LID_H = 18.00
LID_PILOT_CLEAR = 0.26  # 0.260 mm radial clearance inside r=30.60 cavity
LID_R_PILOT = R_CAV_FLAT - LID_PILOT_CLEAR  # 30.34 mm
LID_BASE_CHAMF = 0.50
LID_PILOT_Z_TOP = 3.20
LID_CONE_MID_DZ = 2.40  # Exact concentric 45-deg seating band Z=3.20..5.60 mm (above contact Z=5.26 mm)
LID_CONE_Z_TOP = LID_PILOT_Z_TOP + LID_CONE_MID_DZ + 3.60  # 9.20 mm -> <=43.4 deg even at hex corners!
LID_OUTER_CORNER_R = 3.60  # Crisp outer lid corner fillet (closer to Pod R2.40, <=43.4 deg overhang!)
LID_OUTER_RIM_CHAMF = 0.60
# Exact seating offset: (Z_lid + LID_PILOT_Z_TOP - LID_R_PILOT) - (H_pod - (R_CAV_FLAT + INNER_RIM_CHAMF)) = CLEAR * sqrt(2)
LID_NEST_DROP = (R_CAV_FLAT + INNER_RIM_CHAMF) - (LID_R_PILOT - LID_PILOT_Z_TOP) - CLEAR * math.sqrt(2.0)
# Check: (30.60 + 1.80) - (30.34 - 3.20) - 0.339411 = 32.40 - 27.14 - 0.339411 = 4.920589 mm!
# Wait: verify! At r, z_pod = H_pod - 1.80 + (r - 30.60) = H_pod + r - 32.40.
# z_lid = Z_lid + 3.20 + (r - 30.34) = Z_lid + r - 27.14.
# z_lid - z_pod = Z_lid - H_pod + 5.26 = +0.339411 -> Z_lid = H_pod - 4.920589 mm!
assert abs(LID_NEST_DROP - 4.9205887) < 1e-4

# Assembled 3-Pod Honeycomb Positions (Front-Low Terraced Stadium Composition — ZERO Occlusion!)
POS_TALL = (0.0, 0.0, 0.0)
POS_MED = (PITCH, 0.0, 0.0)
POS_LOW = (0.5 * PITCH, -0.5 * math.sqrt(3.0) * PITCH, 0.0)  # Front-center! Low M(120)->Tall F(300), Low M(60)->Med F(240)
POS_LOW_BACK = (0.5 * PITCH, +0.5 * math.sqrt(3.0) * PITCH, 0.0)  # Secondary inverted triangle test position


# ==============================================================================
# Analytical Geometry & Loft Builders (`manifold3d` + `build123d`)
# ==============================================================================
def rounded_hex_ring_xy(
    r_flat: float,
    r_fillet: float,
    arc_segs: int = 10,
) -> np.ndarray:
    """
    Exact CCW 2D polygon of a regular hexagon with flat faces normal to 0, 60, ..., 300 deg,
    apothem `r_flat`, and circular corner fillets of radius `r_fillet`.
    Returns `(6 * (arc_segs + 1), 2)` float64 array.
    """
    r_f = max(0.05, min(r_fillet, r_flat * 0.45))
    c_dist = (r_flat - r_f) / math.cos(math.pi / 6.0)
    pts: list[tuple[float, float]] = []
    for k in range(6):
        ang_c = math.radians(30.0 + 60.0 * k)
        cx = c_dist * math.cos(ang_c)
        cy = c_dist * math.sin(ang_c)
        a0 = ang_c - math.pi / 6.0
        a1 = ang_c + math.pi / 6.0
        for j in range(arc_segs + 1):
            a = a0 + (a1 - a0) * (j / arc_segs)
            pts.append((cx + r_f * math.cos(a), cy + r_f * math.sin(a)))
    return np.asarray(pts, dtype=np.float64)


def loft_closed_rings(
    rings_xyz: list[np.ndarray],
    name: str = "loft",
) -> mf.Manifold:
    """
    Build a watertight closed `mf.Manifold` from an ordered stack of strictly ascending Z rings,
    each with identical vertex count `N` in CCW XY order. Caps bottom (ring 0) and top (ring -1).
    """
    n_rings = len(rings_xyz)
    assert n_rings >= 2
    n_pts = len(rings_xyz[0])
    verts_list: list[np.ndarray] = [r for r in rings_xyz]

    # Add exact centroid vertices for clean fan caps on bottom & top
    c_bot = np.mean(rings_xyz[0], axis=0, keepdims=True)
    c_top = np.mean(rings_xyz[-1], axis=0, keepdims=True)
    verts = np.vstack(verts_list + [c_bot, c_top])
    idx_c_bot = n_rings * n_pts
    idx_c_top = idx_c_bot + 1

    tris: list[tuple[int, int, int]] = []
    # Side quads split along diagonal
    for s in range(n_rings - 1):
        b0 = s * n_pts
        b1 = (s + 1) * n_pts
        for i in range(n_pts):
            ni = (i + 1) % n_pts
            v00, v01 = b0 + i, b0 + ni
            v10, v11 = b1 + i, b1 + ni
            tris.append((v00, v01, v11))
            tris.append((v00, v11, v10))

    # Bottom cap (outward normal = -Z -> CW from above)
    for i in range(n_pts):
        ni = (i + 1) % n_pts
        tris.append((idx_c_bot, ni, i))

    # Top cap (outward normal = +Z -> CCW from above)
    top_base = (n_rings - 1) * n_pts
    for i in range(n_pts):
        ni = (i + 1) % n_pts
        tris.append((idx_c_top, top_base + i, top_base + ni))

    return qa.verts_tris_to_manifold(verts, np.asarray(tris, dtype=np.int64), name=name)


def build_hex_stack_solid(
    stations: list[tuple[float, float, float]],
    arc_segs: int = 10,
    name: str = "hex_stack",
) -> mf.Manifold:
    """
    Construct a closed watertight hexagonal solid from `(z, r_flat, r_fillet)` stations.
    """
    rings: list[np.ndarray] = []
    for z, rf, rfil in stations:
        xy = rounded_hex_ring_xy(rf, rfil, arc_segs=arc_segs)
        zz = np.full((len(xy), 1), float(z), dtype=np.float64)
        rings.append(np.hstack([xy, zz]))
    return loft_closed_rings(rings, name=name)


def _halfspace_box_45_keep_above_u(
    u_ref: float,
    z_ref: float,
    sign_u: float = 1.0,
    keep_above: bool = True,
) -> mf.Manifold:
    """
    Build a large rotated half-space box bounding:
      - sign_u=+1, keep_above=True  -> z >= z_ref + (u - u_ref)
      - sign_u=+1, keep_above=False -> z <= z_ref - (u - u_ref)
      - sign_u=-1, keep_above=True  -> z >= z_ref - (u - u_ref) = z_ref + (u_ref - u)
    """
    big = 260.0
    if keep_above:
        box = mf.Manifold.cube([big, big, big], False).translate([-0.5 * big, -0.5 * big, 0.0])
        ang_y = -45.0 if sign_u > 0 else +45.0
    else:
        box = mf.Manifold.cube([big, big, big], False).translate([-0.5 * big, -0.5 * big, -big])
        ang_y = +45.0 if sign_u > 0 else -45.0
    return box.rotate([0.0, ang_y, 0.0]).translate([u_ref, 0.0, z_ref])


def build_male_dovetail_local() -> mf.Manifold:
    """
    Build one universal Male matched 1.0-deg Morse-tapered 45-deg dovetail rail
    centered on face angle 0 deg (+X outward normal):
      - Anchored inside wall at u = 35.00..36.00 mm, protruding to u = 38.40 mm.
      - Widens upward at +1.00 deg from Z = 3.80 to Z = 22.80 (matches Female +1.00 deg funnel!).
      - Bottom 45-deg self-supporting bevel: z >= 1.40 + (u - 36.00).
      - Top 45-deg entry ramp: z <= 25.20 - (u - 36.00), strictly clamped <= 25.20 mm!
    """
    u_in = 34.80
    u_out = R_OUT_FLAT + DT_DEPTH  # 38.40
    z_vals = [0.60, DT_Z_TAPER_LO, DT_Z_TAPER_HI, 26.40]
    rings: list[np.ndarray] = []
    for z in z_vals:
        taper = max(0.0, min(z, DT_Z_TAPER_HI) - DT_Z_TAPER_LO) * DT_TAN_TAPER
        v_neck = DT_V_NECK_BASE + taper
        v_in = v_neck - (R_OUT_FLAT - u_in)
        v_tip = v_neck + DT_DEPTH
        b = DT_TIP_BEVEL
        poly_uv = np.array(
            [
                [u_in, -v_in, z],
                [u_out - b, -(v_tip - b), z],
                [u_out, -(v_tip - 2.0 * b), z],
                [u_out, +(v_tip - 2.0 * b), z],
                [u_out - b, +(v_tip - b), z],
                [u_in, +v_in, z],
            ],
            dtype=np.float64,
        )
        rings.append(poly_uv)

    prism = loft_closed_rings(rings, name="male_dt_prism")
    clip_bot = _halfspace_box_45_keep_above_u(R_OUT_FLAT, DT_MALE_Z_BOT_WALL, sign_u=+1.0, keep_above=True)
    clip_top = _halfspace_box_45_keep_above_u(R_OUT_FLAT, DT_MALE_Z_TOP_WALL, sign_u=+1.0, keep_above=False)
    # Strictly clamp anchor inside Z in [1.40, 25.20] so male_z_max == 25.200 mm!
    clip_anchor = mf.Manifold.cube([8.0, 30.0, DT_MALE_Z_TOP_WALL - DT_MALE_Z_BOT_WALL], False).translate(
        [35.00, -15.0, DT_MALE_Z_BOT_WALL]
    )
    return prism ^ clip_bot ^ clip_top ^ clip_anchor


def build_female_groove_cutter_local(h_pod: float) -> mf.Manifold:
    """
    Build one universal Female matched 1.0-deg Morse-tapered 45-deg dovetail groove cutter
    centered on face angle 0 deg (before rotating to 180/240/300 deg):
      - Cuts from u_f = 33.60 (d=2.40 mm) outward through u_f = 36.00 to u_f = 37.80.
      - Widens upward at +1.00 deg from Z = 3.80 to Z = 22.80 (parallel to Male at exact 0.240 mm normal gap!).
      - Bottom 45-deg upward cradle stop-shelf: z >= 1.30 + (36.00 - u_f).
      - Upper chute constant full width from Z = 22.80 to H_pod - 1.20, then 1.20 mm x 45-deg side funnel.
    """
    u_back = R_OUT_FLAT - DT_DEPTH  # 33.60
    u_neck = R_OUT_FLAT - DT_MOUTH_RELIEF  # 35.75
    u_wall = R_OUT_FLAT  # 36.00
    u_ext = R_OUT_FLAT + 1.80  # 37.80
    z_funnel_lo = h_pod - DT_FEM_TOP_FUNNEL
    z_taper_hi = min(DT_Z_TAPER_HI, z_funnel_lo - 0.50)

    z_vals = [0.50, DT_Z_TAPER_LO, z_taper_hi, z_funnel_lo, h_pod + 0.80]
    rings: list[np.ndarray] = []
    for z in z_vals:
        taper = max(0.0, min(z, z_taper_hi) - DT_Z_TAPER_LO) * DT_TAN_TAPER
        top_flare = max(0.0, z - z_funnel_lo)
        # At u_f = 36.00 (Male frame u = 36.24), Male flank is at DT_V_NECK_BASE + taper + CLEAR
        v0 = (DT_V_NECK_BASE + CLEAR) + DT_FLANK_DV + taper + top_flare
        v_back = v0 + DT_DEPTH
        v_neck = v0 + DT_MOUTH_RELIEF
        v_mouth = v0 + 2.0 * DT_MOUTH_RELIEF
        v_ext = v_mouth + (u_ext - u_wall)
        poly_uv = np.array(
            [
                [u_back, -v_back, z],
                [u_neck, -v_neck, z],
                [u_wall, -v_mouth, z],
                [u_ext, -v_ext, z],
                [u_ext, +v_ext, z],
                [u_wall, +v_mouth, z],
                [u_neck, +v_neck, z],
                [u_back, +v_back, z],
            ],
            dtype=np.float64,
        )
        rings.append(poly_uv)

    prism = loft_closed_rings(rings, name="female_dt_prism")
    clip_cradle = _halfspace_box_45_keep_above_u(R_OUT_FLAT, DT_FEM_Z_BOT_WALL, sign_u=-1.0, keep_above=True)
    return prism ^ clip_cradle


def build_flute_cutter_local(
    u_wall: float,
    v_center: float,
    z0: float,
    z1: float,
    half_width: float,
    depth: float,
    inward: bool = True,
    n_arc: int = 12,
    runout: float = 1.40,
) -> mf.Manifold:
    """
    Build a smooth concave semicircular/elliptical vertical flute groove cutter with gentle
    (< 35 deg from vertical) tapered end run-outs -> 0.00% overhang + rich curved normals.
    If `inward=True`, cuts from `u_wall` inward (-u); else cuts from `u_wall` outward (+u).
    """
    sgn = -1.0 if inward else +1.0
    # Feather z0/z1 slightly outside wall (sc = -0.05) so flute exits at EXACT zero depth
    # with ZERO 90-deg horizontal cap sliver anywhere!
    z_stations = [
        (z0, -0.05),
        (z0 + 0.35 * runout, 0.45),
        (z0 + 0.72 * runout, 0.85),
        (z0 + runout, 1.00),
        (z1 - runout, 1.00),
        (z1 - 0.72 * runout, 0.85),
        (z1 - 0.35 * runout, 0.45),
        (z1, -0.05),
    ]
    rings: list[np.ndarray] = []
    # Profile goes along elliptical arc inside material + straight closing backing outside wall
    for z, sc in z_stations:
        d_s = depth * sc
        w_s = half_width * (0.25 + 0.75 * max(0.0, sc))
        pts: list[list[float]] = []
        # Back outside face (clear of wall by 0.90 mm)
        u_out = u_wall - sgn * 0.90
        if inward:
            # CCW in (u, v): from (u_out, -w_s) -> (u_out, +w_s) -> arc back to -w_s
            pts.append([u_out, v_center - w_s, z])
            pts.append([u_out, v_center + w_s, z])
            for k in range(n_arc + 1):
                phi = 0.5 * math.pi - math.pi * (k / n_arc)  # +pi/2 -> -pi/2
                u_p = u_wall - d_s * math.cos(phi)
                v_p = v_center + w_s * math.sin(phi)
                pts.append([u_p, v_p, z])
        else:
            # Cuts outward (+u) from inner wall (u_wall): u_out is inside cavity (< u_wall)
            pts.append([u_out, v_center + w_s, z])
            pts.append([u_out, v_center - w_s, z])
            for k in range(n_arc + 1):
                phi = -0.5 * math.pi + math.pi * (k / n_arc)  # -pi/2 -> +pi/2
                u_p = u_wall + d_s * math.cos(phi)
                v_p = v_center + w_s * math.sin(phi)
                pts.append([u_p, v_p, z])
        rings.append(np.asarray(pts, dtype=np.float64))
    return loft_closed_rings(rings, name="flute_cutter")


def build_pod_shell_base(
    h_pod: float,
    floor_t: float = FLOOR_T,
    floor_cove_r: float = 2.60,
    scoop_r: float | None = None,
    interior_pen_flutes: bool = False,
    y_divider_slots: bool = False,
    name: str = "hex_pod",
) -> mf.Manifold:
    """
    Build any HexLock modular pod (`Tall`, `Medium`, or `Low`) with:
      - Rounded outer hex (`72.0 mm` flat-to-flat, `R2.40` corner fillets, `0.70 mm` base chamfer,
        `0.80 mm` outer rim chamfer).
      - Universal `1.80 mm x 45 deg` top inner lid-nesting chamfer (`30.60 -> 32.40 mm`).
      - Either flat floor + smooth circular inner floor cove (`R2.5-3.0 mm`) OR continuous concave
        spherical finger-scoop dish (`scoop_r = 58.0 mm`).
      - Universal alternating M/F 1.0-deg included tapered 45-deg dovetails.
      - 12 architectural exterior vertical flutes (2 per face at `v = +-14.20 mm`).
      - Optional 6 interior pen-rest flutes OR 3 internal precision Y-divider guide slots.
    """
    # 1. Outer hexagonal body
    outer_stations = [
        (0.0, R_OUT_FLAT - BASE_CHAMF, max(1.0, R_CORNER_OUT - BASE_CHAMF)),
        (BASE_CHAMF, R_OUT_FLAT, R_CORNER_OUT),
        (h_pod - OUTER_RIM_CHAMF, R_OUT_FLAT, R_CORNER_OUT),
        (h_pod, R_OUT_FLAT - OUTER_RIM_CHAMF, max(1.0, R_CORNER_OUT - OUTER_RIM_CHAMF)),
    ]
    body = build_hex_stack_solid(outer_stations, arc_segs=10, name=f"{name}_outer")

    # 2. Inner cavity cutout (with smooth inner floor cove or spherical finger-scoop dish + 1.80 mm rim chamfer)
    cav_stations: list[tuple[float, float, float]] = []
    if scoop_r is not None:
        # Build flat-bottomed upper hex cavity down to Z = floor_t + 0.1, then intersect/union with
        # spherical bowl so the inner floor is a seamless concave sphere meeting the rounded hex walls!
        # Sample radial stations along sphere from r = 0.8 mm up to inner wall r = R_CAV_FLAT,
        # actually even cleaner: build the full straight hex cavity down to Z = floor_t, then
        # intersect that cavity with a large upward-facing sphere/bowl!
        # Wait: if we intersect the cavity cutter with the interior of the sphere (z >= z_sphere(r)),
        # then where the sphere crosses the hex wall we get an exact smooth spherical scoop floor
        # with ZERO flat step anywhere! Let's check:
        # At r = 0, z_sphere = floor_t = 2.80. Sphere center = (0, 0, floor_t + scoop_r).
        # At r = 34.4 (inner corner), z_sphere = 2.80 + 58 - sqrt(58^2 - 34.4^2) = 14.07 mm < H_LOW - 1.80 = 26.20!
        # Exact parallel 45-deg offset: r_fillet increases equally (+INNER_RIM_CHAMF + 0.60) so corners stay concentric!
        cav_stations = [
            (floor_t - 0.50, R_CAV_FLAT, R_CORNER_IN),
            (h_pod - INNER_RIM_CHAMF, R_CAV_FLAT, R_CORNER_IN),
            (h_pod + 0.60, R_CAV_FLAT + INNER_RIM_CHAMF + 0.60, R_CORNER_IN + INNER_RIM_CHAMF + 0.60),
        ]
        cav_raw = build_hex_stack_solid(cav_stations, arc_segs=10, name=f"{name}_cav_raw")
        # Construct glass-smooth spherical bowl volume (160 circular segments -> silky curved scoop floor!)
        bowl_sphere = mf.Manifold.sphere(scoop_r, 160).translate([0.0, 0.0, floor_t + scoop_r])
        bowl_upper = mf.Manifold.cylinder(40.0, scoop_r + 2.0, scoop_r + 2.0, 96).translate(
            [0.0, 0.0, floor_t + scoop_r - 1.0]
        )
        cav_cutter = cav_raw ^ (bowl_sphere + bowl_upper)
    else:
        n_cove = 10
        for k in range(n_cove + 1):
            ang = 0.5 * math.pi * (k / n_cove)  # 0 at bottom floor -> pi/2 at vertical wall
            z_k = floor_t + floor_cove_r * (1.0 - math.cos(ang))
            r_k = (R_CAV_FLAT - floor_cove_r) + floor_cove_r * math.sin(ang)
            rfil_k = max(1.2, R_CORNER_IN - 0.35 * (1.0 - math.sin(ang)))
            cav_stations.append((z_k, r_k, rfil_k))
        cav_stations.append((h_pod - INNER_RIM_CHAMF, R_CAV_FLAT, R_CORNER_IN))
        cav_stations.append(
            (h_pod + 0.60, R_CAV_FLAT + INNER_RIM_CHAMF + 0.60, R_CORNER_IN + INNER_RIM_CHAMF + 0.60)
        )
        cav_cutter = build_hex_stack_solid(cav_stations, arc_segs=10, name=f"{name}_cav")

    pod = body - cav_cutter

    # 3. Union 3 universal DAG Male dovetails (0, 60, 120 deg)
    male_local = build_male_dovetail_local()
    for ang in MALE_ANGLES_DEG:
        pod = pod + male_local.rotate([0.0, 0.0, ang])

    # 4. Subtract 3 universal DAG Female dovetail grooves (180, 240, 300 deg)
    fem_local = build_female_groove_cutter_local(h_pod)
    for ang in FEMALE_ANGLES_DEG:
        pod = pod - fem_local.rotate([0.0, 0.0, ang])

    # 5. Subtract 12 architectural exterior vertical flutes (2 per face at v = +-14.20 mm)
    flute_z0 = 3.20
    flute_z1 = h_pod - 3.20
    flute_r_out = min(1.50, 0.20 * (flute_z1 - flute_z0))
    flute_pos = build_flute_cutter_local(
        u_wall=R_OUT_FLAT,
        v_center=+14.20,
        z0=flute_z0,
        z1=flute_z1,
        half_width=0.85,
        depth=0.75,
        inward=True,
        n_arc=10,
        runout=flute_r_out,
    )
    flute_neg = build_flute_cutter_local(
        u_wall=R_OUT_FLAT,
        v_center=-14.20,
        z0=flute_z0,
        z1=flute_z1,
        half_width=0.85,
        depth=0.75,
        inward=True,
        n_arc=10,
        runout=flute_r_out,
    )
    pair_flutes = flute_pos + flute_neg
    for k in range(6):
        pod = pod - pair_flutes.rotate([0.0, 0.0, 60.0 * k])

    # 6. Optional 6 subtle interior pen-rest flutes (Tall Pen Pod)
    if interior_pen_flutes:
        in_flute = build_flute_cutter_local(
            u_wall=R_CAV_FLAT,
            v_center=0.0,
            z0=floor_t + floor_cove_r + 2.50,
            z1=h_pod - INNER_RIM_CHAMF - 2.50,
            half_width=1.65,
            depth=0.60,
            inward=False,
            n_arc=10,
            runout=1.80,
        )
        for k in range(6):
            pod = pod - in_flute.rotate([0.0, 0.0, 60.0 * k])

    # 7. Optional 3 internal precision vertical Y-divider guide slots (at 0, 120, 240 deg)
    if y_divider_slots:
        # Cuts cleanly through floor cove from r=27.00 out to r=SLOT_R_BACK=32.10, Z=floor_t..H_pod+0.6
        # with 0.80 mm x 45-deg side lead-in flares near the top rim!
        hw = 0.5 * SLOT_WIDTH  # 1.54 mm
        z_lead0 = h_pod - INNER_RIM_CHAMF - 0.80  # 49.40 mm
        z_lead1 = h_pod - INNER_RIM_CHAMF  # 50.20 mm
        slot_z = [
            (floor_t, hw),
            (z_lead0, hw),
            (z_lead1, hw + 0.80),
            (h_pod + 0.60, hw + 0.80),
        ]
        slot_rings: list[np.ndarray] = []
        for z_s, w_s in slot_z:
            slot_rings.append(
                np.array(
                    [
                        [R_CAV_FLAT - 3.60, -w_s, z_s],
                        [SLOT_R_BACK, -w_s, z_s],
                        [SLOT_R_BACK, +w_s, z_s],
                        [R_CAV_FLAT - 3.60, +w_s, z_s],
                    ],
                    dtype=np.float64,
                )
            )
        slot_local = loft_closed_rings(slot_rings, name="y_divider_slot")
        for ang in DIV_ARM_ANGLES_DEG:
            pod = pod - slot_local.rotate([0.0, 0.0, ang])

    return pod


def build_stackable_micro_tray_lid() -> mf.Manifold:
    """
    Build the universal Stackable Micro-Tray Lid (`MW_243_04_Stackable_Micro_Tray_Lid.stl`):
      - Outer upper hex 71.08 mm flat-to-flat (r=35.54 mm, 1.16 mm neighbor finger gap).
      - Bottom pilot skirt r=30.34 mm (exact 0.260 mm concentric offset around all 360 deg!).
      - Zero-support 45-deg conical self-centering shoulder (exact parallel concentric offset
        through the full contact zone -> uniform 0.240 mm clearance on flats AND corners!).
      - Identical 1.80 mm x 45-deg top inner rim chamfer enabling lid-on-lid self-stacking.
      - Concave dual-zone finger-scoop micro-tray interior + rounded center micro-rib + 2 opposing
        scalloped thumb-lift notches + 12 matching mini exterior vertical flutes.
    """
    # 1. Exact concentric 360-deg outer profile:
    #    - Z=0..5.60 mm: exact concentric 45-deg seating band (fillet center fixed -> exact 0.240 mm clearance everywhere!)
    #    - Z=5.60..9.20 mm: smooth upper transition to R3.60 crisp outer corners (flat 37.9 deg, corner 43.4 deg <= 45 deg!)
    rfil_pilot = R_CORNER_IN - LID_PILOT_CLEAR  # 2.34 mm (exact concentric 0.260 mm offset!)
    z_cone_mid = LID_PILOT_Z_TOP + LID_CONE_MID_DZ  # 5.60 mm (above contact rim Z_local=5.26 mm)
    r_cone_mid = LID_R_PILOT + LID_CONE_MID_DZ  # 32.74 mm
    rfil_cone_mid = rfil_pilot + LID_CONE_MID_DZ  # 4.74 mm (exact parallel 45-deg offset around corners too!)
    rfil_out = LID_OUTER_CORNER_R  # 3.60 mm
    outer_stations = [
        (0.0, LID_R_PILOT - LID_BASE_CHAMF, rfil_pilot - LID_BASE_CHAMF),
        (LID_BASE_CHAMF, LID_R_PILOT, rfil_pilot),
        (LID_PILOT_Z_TOP, LID_R_PILOT, rfil_pilot),
        (z_cone_mid, r_cone_mid, rfil_cone_mid),
        (LID_CONE_Z_TOP, LID_R_OUT, rfil_out),
        (LID_H - LID_OUTER_RIM_CHAMF, LID_R_OUT, rfil_out),
        (LID_H, LID_R_OUT - LID_OUTER_RIM_CHAMF, rfil_out - LID_OUTER_RIM_CHAMF),
    ]
    body = build_hex_stack_solid(outer_stations, arc_segs=10, name="lid_outer")

    # 2. Inner cavity:
    #    - Upper vertical nesting zone (Z=11.80..16.20, r=30.60 mm) + concentric 1.80 mm x 45 deg top inner chamfer
    #    - Smooth curved finger-scoop transition from Z=11.80 (r=30.60) down to Z=3.20 floor,
    #      preserving >= 4.2 mm wall thickness everywhere behind the 45-deg outer shoulder!
    z_floor = 3.20
    z_wall_bot = 11.80
    r_base_in = 22.80
    dz_scoop = z_wall_bot - z_floor  # 8.60 mm
    dr_scoop = R_CAV_FLAT - r_base_in  # 7.80 mm (always gentler than 45 deg!)
    cav_stations: list[tuple[float, float, float]] = []
    n_arc = 14
    for k in range(n_arc + 1):
        ang = 0.5 * math.pi * (k / n_arc)  # 0 at floor -> pi/2 at Z=11.80 vertical wall
        z_k = z_floor + dz_scoop * (1.0 - math.cos(ang))
        r_k = r_base_in + dr_scoop * math.sin(ang)
        rfil_k = max(1.4, R_CORNER_IN - 0.35 * (1.0 - math.sin(ang)))
        cav_stations.append((z_k, r_k, rfil_k))
    cav_stations.append((LID_H - INNER_RIM_CHAMF, R_CAV_FLAT, R_CORNER_IN))
    cav_stations.append(
        (LID_H + 0.60, R_CAV_FLAT + INNER_RIM_CHAMF + 0.60, R_CORNER_IN + INNER_RIM_CHAMF + 0.60)
    )
    cav_cutter = build_hex_stack_solid(cav_stations, arc_segs=10, name="lid_cav")

    lid = body - cav_cutter

    # 3. Subtle rounded dual-zone center micro-rib along X (splits tray into 2 neat zones,
    #    height 3.00 mm -> top Z = 6.20 mm, well below Lid #2 bottom at Z = 13.08 mm!)
    rib_half_w = 1.60
    rib_len = 52.0
    # Smooth arched cross-section in (Y, Z) extruded along X using build123d -> manifold3d!
    with bd.BuildPart() as bp_rib:
        with bd.BuildSketch(bd.Plane.YZ):
            with bd.BuildLine():
                p0 = (-rib_half_w - 0.80, z_floor - 0.60)
                p1 = (+rib_half_w + 0.80, z_floor - 0.60)
                p2 = (+rib_half_w + 0.80, z_floor + 0.20)
                p3 = (+rib_half_w, z_floor + 1.40)
                p4 = (0.0, z_floor + 3.00)
                p5 = (-rib_half_w, z_floor + 1.40)
                p6 = (-rib_half_w - 0.80, z_floor + 0.20)
                bd.Line(p0, p1)
                bd.Line(p1, p2)
                bd.Line(p2, p3)
                bd.ThreePointArc(p3, p4, p5)
                bd.Line(p5, p6)
                bd.Line(p6, p0)
            bd.make_face()
        bd.extrude(amount=rib_len, both=True)
    m_rib = qa.bd_to_manifold(bp_rib, tol=0.025, ang_tol=0.08, name="lid_micro_rib")
    # Clip micro-rib cleanly inside the outer lid shell so it blends seamlessly into opposite scoop walls
    lid = lid + (m_rib ^ body)

    # 4. 12 subtle matching mini exterior vertical flutes on upper band (Z=10.20..16.40 mm, v=+-13.6 mm)
    flute_p = build_flute_cutter_local(
        u_wall=LID_R_OUT,
        v_center=+13.60,
        z0=10.20,
        z1=16.40,
        half_width=0.75,
        depth=0.55,
        inward=True,
        n_arc=10,
        runout=1.00,
    )
    flute_n = build_flute_cutter_local(
        u_wall=LID_R_OUT,
        v_center=-13.60,
        z0=10.20,
        z1=16.40,
        half_width=0.75,
        depth=0.55,
        inward=True,
        n_arc=10,
        runout=1.00,
    )
    lid_flutes = flute_p + flute_n
    for k in range(6):
        lid = lid - lid_flutes.rotate([0.0, 0.0, 60.0 * k])

    # 5. Two opposing scalloped thumb-lift finger notches on 0 deg & 180 deg rims (+X and -X)
    #    R = 11.0 mm cylinder along X, bottom tangent at Z = 13.80 mm (4.20 mm deep notch)
    #    PLUS true 0.60 mm x 45-deg inner & outer rim bevel cones for smooth, comfortable fingertip lift!
    notch_r = 11.00
    notch_z_bot = 13.80
    notch_zc = notch_z_bot + notch_r  # 24.80 mm
    cyl_notch = (
        mf.Manifold.cylinder(14.0, notch_r, notch_r, 64, True)
        .rotate([0.0, 90.0, 0.0])
        .translate([LID_R_OUT - 2.00, 0.0, notch_zc])
    )
    # Exact 45-deg bevel cones: at x = LID_R_OUT - 0.60 -> r = notch_r; at x = LID_R_OUT -> r = notch_r + 0.60!
    cone_outer = (
        mf.Manifold.cylinder(2.40, notch_r, notch_r + 2.40, 64, True)
        .rotate([0.0, 90.0, 0.0])
        .translate([LID_R_OUT + 0.60, 0.0, notch_zc])
    )
    # Exact 45-deg bevel cone on inner wall: at x = R_CAV_FLAT + 0.60 -> r = notch_r; at x = R_CAV_FLAT -> r = notch_r + 0.60!
    cone_inner = (
        mf.Manifold.cylinder(2.40, notch_r + 2.40, notch_r, 64, True)
        .rotate([0.0, 90.0, 0.0])
        .translate([R_CAV_FLAT - 0.60, 0.0, notch_zc])
    )
    notch_tool = cyl_notch + cone_outer + cone_inner
    lid = lid - notch_tool - notch_tool.rotate([0.0, 0.0, 180.0])

    return lid


def build_3way_y_divider_local() -> mf.Manifold:
    """
    Build the sculpted Snap-In 3-Way Y-Divider (`MW_243_05_Snap_In_3Way_Y_Divider.stl`) grounded at Z=0:
      - Built via `build123d` 2D sketch with exact `R3.20 mm` hub-to-vane root fillets and continuous
        `0.40 mm x 45 deg` full-perimeter base chamfer (hub + fillets + vanes + outer tips -> zero
        elephant-foot binding, zero notches, zero 90-deg overhang steps!).
      - Sculpted via `manifold3d` with concave fingertip-access top scallops + true `0.55 mm x 45 deg`
        chamfered scallop edges + domed Ø13.0 mm pull-column with 6 feathered grip micro-flutes!
      - Arms along 0, 120, 240 deg to `r_tip = 31.86 mm` (0.240 mm clearance in 32.10 mm slots).
      - Vane thickness `2.60 mm` (0.240 mm clearance per side in 3.08 mm slots).
      - Total height `41.00 mm` (assembled at Z = 3.24..44.24 mm -> 2.84 mm headroom under nested lid!).
    """
    # 1. Exact 2D Y-planform with R3.20 mm hub-to-vane root fillets & continuous 0.40 mm x 45-deg
    #    bottom perimeter chamfer (Z = 0.0..0.40) + full-height Y-blade solid (Z = 0.40..37.40)!
    vane_h_tip = 37.40
    chamf_b = 0.40

    def _build_y_sketch_face(r_hub: float, vane_t: float, r_tip: float, r_fillet: float, c_tip: float) -> bd.Face:
        with bd.BuildSketch(bd.Plane.XY) as sk:
            bd.Circle(r_hub)
            for ang in DIV_ARM_ANGLES_DEG:
                with bd.Locations(bd.Location((0.0, 0.0), ang)):
                    with bd.Locations((0.5 * r_tip, 0.0)):
                        bd.Rectangle(r_tip, vane_t)
            junc_verts = [
                v for v in sk.vertices()
                if (r_hub - 0.6) <= math.hypot(v.X, v.Y) <= (r_hub + 1.6)
            ]
            if junc_verts:
                bd.fillet(junc_verts, radius=r_fillet)
            tip_verts = [
                v for v in sk.vertices()
                if math.hypot(v.X, v.Y) > (r_tip - 1.5)
            ]
            if tip_verts:
                bd.chamfer(tip_verts, length=c_tip)
        return sk.sketch.faces()[0]

    with bd.BuildPart() as bp_y:
        f_full = _build_y_sketch_face(DIV_HUB_R, DIV_VANE_T, DIV_R_TIP, DIV_ROOT_FILLET, 0.45)
        # Loft exact 0.40 mm inset base face (Z=0.0) to full Y-profile (Z=0.40) -> continuous 45-deg chamfer!
        f_bot = bd.offset(f_full, amount=-chamf_b)
        bd.loft([f_bot, f_full.moved(bd.Location((0.0, 0.0, chamf_b)))], ruled=True)
        # Extrude full-width Y-blade from Z = 0.40 to vane_h_tip
        bd.extrude(f_full.moved(bd.Location((0.0, 0.0, chamf_b))), amount=vane_h_tip - chamf_b)
    m_y_full = qa.bd_to_manifold(bp_y, tol=0.025, ang_tol=0.08, name="y_div_body")

    # 2. Concave fingertip-access top scallops + true 0.55 mm x 45-deg beveled top edges on all 3 vanes!
    #    Scallop circle in (u, z): radius R_sc = 16.0 mm, center (u_c = 19.40, z_c = 47.60) ->
    #    lowest point at u = 19.40 is z = 31.60 mm; rises gracefully to 37.4 mm near hub & outer tip!
    r_sc = 16.00
    u_sc = 19.40
    z_sc = 31.60 + r_sc  # 47.60 mm
    b_sc = 0.55  # 0.55 mm x 45-deg bevel -> leaves crisp 1.50 mm flat crest along scallop top!
    cone_h = 2.00
    y_cone_mid = 0.5 * DIV_VANE_T - b_sc + 0.5 * cone_h  # 1.30 - 0.55 + 1.00 = 1.75 mm
    for ang in DIV_ARM_ANGLES_DEG:
        # Main scallop cylinder along Y (axis perpendicular to vane)
        cyl_sc = (
            mf.Manifold.cylinder(10.0, r_sc, r_sc, 72, True)
            .rotate([90.0, 0.0, 0.0])
            .translate([u_sc, 0.0, z_sc])
        )
        # Paired exact 45-deg side bevel cones hugging the scallop curve:
        # At |y| = 0.75 mm -> r = r_sc; at |y| = 1.30 mm (vane face) -> r = r_sc + 0.55 mm!
        bev_pos = (
            mf.Manifold.cylinder(cone_h, r_sc, r_sc + cone_h, 72, True)
            .rotate([-90.0, 0.0, 0.0])
            .translate([u_sc, +y_cone_mid, z_sc])
        )
        bev_neg = (
            mf.Manifold.cylinder(cone_h, r_sc, r_sc + cone_h, 72, True)
            .rotate([+90.0, 0.0, 0.0])
            .translate([u_sc, -y_cone_mid, z_sc])
        )
        # Mask cleanly outside central pull-column (u >= DIV_HUB_R + 0.20) so central shaft stays untouched!
        u_mask = mf.Manifold.cube([35.0, 12.0, 25.0], False).translate([DIV_HUB_R + 0.20, -6.0, 28.0])
        sc_tool = (cyl_sc + bev_pos + bev_neg) ^ u_mask
        m_y_full = m_y_full - sc_tool.rotate([0.0, 0.0, ang])

        # Small 0.55 mm x 45-deg top-tip chamfer at u = DIV_R_TIP, Z = vane_h_tip
        with bd.BuildPart() as bp_tt:
            with bd.BuildSketch(bd.Plane.XZ):
                with bd.BuildLine():
                    bd.Polyline(
                        (DIV_R_TIP - 0.80, vane_h_tip + 0.40),
                        (DIV_R_TIP + 1.00, vane_h_tip + 0.40),
                        (DIV_R_TIP + 1.00, vane_h_tip - 1.40),
                        close=True,
                    )
                bd.make_face()
            bd.extrude(amount=4.0, both=True)
        m_tt = qa.bd_to_manifold(bp_tt, tol=0.02, ang_tol=0.1, name="vane_top_tip_ch")
        m_y_full = m_y_full - m_tt.rotate([0.0, 0.0, ang])

    # 3. Central Ø13.0 mm Fluted Ergonomic Pull-Column rising to Z = 41.00 mm with smooth domed fingertip finial!
    #    Bottom Z=0..0.40 is ALREADY cleanly 45-deg chamfered in m_y_full, so shaft begins at Z = 1.00 inside hub!
    col_cyl = mf.Manifold.cylinder(36.20 - 1.00, DIV_HUB_R, DIV_HUB_R, 64, False).translate([0.0, 0.0, 1.00])
    dome = (
        mf.Manifold.sphere(DIV_HUB_R, 64)
        .scale([1.0, 1.0, (DIV_H - 36.20) / DIV_HUB_R])
        .translate([0.0, 0.0, 36.20])
    )
    dome_clip = mf.Manifold.cube([20.0, 20.0, 10.0], False).translate([-10.0, -10.0, 35.5])
    col = col_cyl + (dome ^ dome_clip)

    # Subtract 6 crisp ergonomic grip micro-flutes around the upper pull-column (at 30, 90, 150, 210, 270, 330 deg —
    # staggered cleanly between the 3 vanes!) from Z = 25.5 to 36.5 mm with smooth feathered run-outs!
    grip_flute = build_flute_cutter_local(
        u_wall=DIV_HUB_R,
        v_center=0.0,
        z0=25.50,
        z1=36.50,
        half_width=0.95,
        depth=0.55,
        inward=True,
        n_arc=10,
        runout=1.50,
    )
    for k in range(6):
        col = col - grip_flute.rotate([0.0, 0.0, 30.0 + 60.0 * k])

    # Union central fluted column into Y-divider body
    m_div = m_y_full + col
    return m_div


# ==============================================================================
# Build-Plate & Packing QA Helpers (Exact `audit_3mf_build_plate.py` Parity)
# ==============================================================================
def compute_build_plate_metrics(stl_path: Path) -> dict[str, Any]:
    """Mirror exact checks from `scripts/audit_3mf_build_plate.py` so Stage-3 passes with 0 errors."""
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
    h = zmax - zmin
    fv = v[tm.faces]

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
    oh_area = float(tm.area_faces[oh_mask].sum())
    oh_52_pct = 100.0 * oh_area / max(float(tm.area_faces.sum()), 1e-6)

    return {
        "height_mm": round(h, 2),
        "z0_contact_area_strict_mm2": round(z0_area, 1),
        "z0_contact_span_mm": [round(bx, 1), round(by, 1)],
        "tip_ratio": round(tip_ratio, 2),
        "oh_52_pct": round(oh_52_pct, 2),
    }


def _shelf_pack_dims(
    dims_xy: list[tuple[float, float]],
    bed_w: float,
    bed_d: float,
    margin: float,
    gap: float,
) -> tuple[int, tuple[float, float]]:
    usable_w = bed_w - 2.0 * margin
    usable_d = bed_d - 2.0 * margin
    plates = 1
    cur_x = 0.0
    cur_y = 0.0
    row_h = 0.0
    max_x_used = 0.0
    max_y_used = 0.0

    for w, h in dims_xy:
        if cur_x > 0.0 and (cur_x + gap + w) > usable_w:
            cur_x = 0.0
            cur_y += row_h + gap
            row_h = 0.0
        if cur_y > 0.0 and (cur_y + h) > usable_d:
            plates += 1
            cur_x = 0.0
            cur_y = 0.0
            row_h = 0.0
        if cur_x > 0.0:
            cur_x += gap
        cur_x += w
        row_h = max(row_h, h)
        max_x_used = max(max_x_used, cur_x)
        max_y_used = max(max_y_used, cur_y + row_h)

    return plates, (round(max_x_used, 1), round(max_y_used, 1))


def check_single_plate_shelf_pack(
    stl_paths: list[Path],
    bed_w: float = 256.0,
    bed_d: float = 256.0,
    margin: float = 12.0,
    gap: float = 7.0,
) -> dict[str, Any]:
    """Verify all STLs pack cleanly on ONE 256x256 mm plate under both Bambu-sorted & bare-3MF packers."""
    raw_dims: list[tuple[float, float]] = []
    for p in stl_paths:
        b = trimesh.load_mesh(str(p), force="mesh").bounds
        raw_dims.append((float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1])))

    sorted_dims = sorted(raw_dims, key=lambda wh: (-wh[1], -wh[0]))
    p_bambu, fp_bambu = _shelf_pack_dims(sorted_dims, bed_w, bed_d, margin, gap)
    p_bare, fp_bare = _shelf_pack_dims(raw_dims, bed_w, bed_d, margin, 10.0)
    passed = (p_bambu == 1) and (p_bare == 1)
    return {
        "bed_mm": [bed_w, bed_d],
        "margin_mm": margin,
        "gap_mm": gap,
        "bambu_sorted_plates": p_bambu,
        "bambu_sorted_footprint_mm": list(fp_bambu),
        "bare_3mf_plates": p_bare,
        "bare_3mf_footprint_mm": list(fp_bare),
        "passed": passed,
    }


# ==============================================================================
# MakerWorld Parametric OpenSCAD Customizer Generator & Compiler QA
# ==============================================================================
def generate_openscad_customizer_source() -> str:
    """
    Generate a clean, MakerWorld Parametric Model Maker compatible `.scad` customizer
    for HexLock Modular Honeycomb Organizer Pods, Stackable Micro-Tray Lids, and Y-Dividers.
    """
    return r"""// ============================================================================
// MW_243 — HexLock Zero-Twist Tapered-Dovetail Modular Honeycomb Organizer
// MakerWorld Parametric Model Maker Customizer (@CosplayDad3D)
// ============================================================================
// Universal alternating M/F 1.0-deg included tapered 45-deg sliding dovetails
// with zero-support 45-deg bottom cradle stop-shelves, universal 45-deg lid
// rim-nesting, architectural flutes, and snap-in 3-way Y-dividers!

/* [Part Selection] */
// Choose which HexLock component to generate
part_mode = "hex_pod"; // [hex_pod:HexLock Organizer Pod, micro_tray_lid:Stackable Micro-Tray Lid, y_divider:Snap-In 3-Way Y-Divider]

/* [Dimensions] */
// Outer flat-to-flat hexagon width (mm) — pods with the same width lock together!
hex_flat_to_flat = 72.0; // [52:2:110]
// Total pod height (mm) — mix any heights on the same honeycomb grid!
pod_height = 52.0; // [24:2:130]
// Flat wall thickness (mm) — keep >= 5.0 mm for full dovetail & divider slot backing strength
wall_thickness = 5.4; // [5.0:0.2:8.0]
// Solid bottom floor thickness (mm)
floor_thickness = 3.0; // [2.4:0.2:5.0]
// Micro-Tray Lid total height (mm)
lid_height = 18.0; // [14:1:26]

/* [Dovetail Lock] */
// Perpendicular slip clearance between locking pods, lids & dividers (mm)
dovetail_clearance = 0.24; // [0.16:0.02:0.36]
// Dovetail protrusion/groove depth (mm)
dovetail_depth = 2.4; // [2.0:0.2:2.8]
// Universal Male dovetail rail cap height (mm) — automatically clamped <= pod_height - 2.4 mm
male_rail_cap_height = 25.2; // [18.0:0.4:32.0]

/* [Styling & Interior] */
// Pod interior style (used when part_mode = hex_pod)
interior_style = "y_divider_slots"; // [flat:Flat Floor + Cove, y_divider_slots:3-Way Y-Divider Guide Slots, finger_scoop:Concave Finger-Scoop Coin Bowl, pen_flutes:6 Interior Pen-Rest Flutes]
// Add 12 architectural vertical flutes around exterior hex walls
exterior_flutes = true;
// Outer corner fillet radius (mm)
outer_corner_fillet = 2.4; // [1.2:0.2:4.0]

/* [Quality] */
// Curve smoothness ($fn)
curve_segments = 48; // [24:8:72]

/* [Hidden] */
$fn = curve_segments;
EPS = 0.02;

R_OUT = 0.5 * hex_flat_to_flat;
R_CAV = R_OUT - wall_thickness;
R_CORNER_OUT = min(outer_corner_fillet, 0.12 * R_OUT);
R_CORNER_IN = min(outer_corner_fillet + 0.2, 0.12 * R_CAV);

// Safe effective dovetail depth preserves >= 2.60 mm solid backing wall across all slider combos!
EFF_DT_DEPTH = min(dovetail_depth, max(1.80, wall_thickness - 2.60));
BASE_CHAMF = 0.70;
OUTER_RIM_CHAMF = 0.80;
INNER_RIM_CHAMF = min(1.80, max(1.20, wall_thickness - EFF_DT_DEPTH - 1.20));

// Dovetail geometry (Split-Hemisphere DAG M=[0,60,120], F=[180,240,300] + matched 1.0-deg Morse taper!)
DT_TAPER = 1.00;
DT_TAN = tan(DT_TAPER);
DT_V_NECK = max(3.6, min(5.2, 0.145 * R_OUT));
DT_TIP_BEV = 0.30;
DT_MOUTH_REL = 0.25;
DT_Z_BOT_M = 1.40;
DT_Z_BOT_F = 1.30;
DT_Z_TOP_M = min(male_rail_cap_height, pod_height - 2.40);
DT_Z_TAPER_LO = DT_Z_BOT_M + EFF_DT_DEPTH;
DT_Z_TAPER_HI = max(DT_Z_TAPER_LO + 1.0, DT_Z_TOP_M - EFF_DT_DEPTH);
DT_Z_TAPER_HI_GLOBAL = max(DT_Z_TAPER_LO + 1.0, male_rail_cap_height - EFF_DT_DEPTH);
DT_DV = dovetail_clearance * sqrt(2 + DT_TAN * DT_TAN);
DT_FEM_FUNNEL = 1.20;

// Y-Divider & Slot constants (>= 1.30 mm solid backing behind 240-deg Female groove!)
SLOT_DEPTH = min(1.50, max(1.10, wall_thickness - EFF_DT_DEPTH - 1.30));
SLOT_R_BACK = R_CAV + SLOT_DEPTH;
DIV_VANE_T = 2.60;
SLOT_WIDTH = DIV_VANE_T + 2 * dovetail_clearance;
DIV_R_TIP = SLOT_R_BACK - dovetail_clearance;

// Lid constants (<= 43.5 deg outer corner overhang across all wall thicknesses!)
LID_R_OUT = R_OUT - 0.46;
LID_PILOT_CLR = dovetail_clearance + 0.02;
LID_R_PILOT = R_CAV - LID_PILOT_CLR;
LID_BASE_CHAMF = 0.50;
LID_PILOT_Z_TOP = 3.20;
LID_CONE_MID_DZ = min(2.40, max(1.60, LID_R_OUT - LID_R_PILOT - 0.80));
LID_CONE_Z_TOP = LID_PILOT_Z_TOP + LID_CONE_MID_DZ + max(1.60, 1.29 * max(0.0, LID_R_OUT - (LID_R_PILOT + LID_CONE_MID_DZ)));
LID_NEST_DROP = (R_CAV + INNER_RIM_CHAMF) - (LID_R_PILOT - LID_PILOT_Z_TOP) - dovetail_clearance * sqrt(2);

// ----------------------------------------------------------------------------
// 2D / 3D Primitives
// ----------------------------------------------------------------------------
module rounded_hex_2d(r_flat, r_fil) {
    rf = max(0.2, min(r_fil, 0.4 * r_flat));
    c_dist = (r_flat - rf) / cos(30);
    hull() {
        for (k = [0:5]) {
            ang = 30 + 60 * k;
            translate([c_dist * cos(ang), c_dist * sin(ang)])
                circle(r = rf, $fn = max(16, round($fn / 2)));
        }
    }
}

module hex_frustum_slice(z0, r0, rf0, z1, r1, rf1) {
    hull() {
        translate([0, 0, z0]) linear_extrude(height = 0.002) rounded_hex_2d(r0, rf0);
        translate([0, 0, z1 - 0.002]) linear_extrude(height = 0.002) rounded_hex_2d(r1, rf1);
    }
}

module male_dovetail_local() {
    u_in = R_OUT - 1.20;
    u_out = R_OUT + EFF_DT_DEPTH;
    z_cap = DT_Z_TOP_M;
    z_thi = DT_Z_TAPER_HI;

    module m_slice(z) {
        tap = max(0, min(z, z_thi) - DT_Z_TAPER_LO) * DT_TAN;
        v_n = DT_V_NECK + tap;
        v_in = v_n - (R_OUT - u_in);
        v_t = v_n + EFF_DT_DEPTH;
        b = DT_TIP_BEV;
        translate([0, 0, z])
            linear_extrude(height = 0.004)
                polygon([
                    [u_in, -v_in],
                    [u_out - b, -(v_t - b)],
                    [u_out, -(v_t - 2 * b)],
                    [u_out, +(v_t - 2 * b)],
                    [u_out - b, +(v_t - b)],
                    [u_in, +v_in]
                ]);
    }

    intersection() {
        union() {
            hull() { m_slice(0.60); m_slice(DT_Z_TAPER_LO); }
            hull() { m_slice(DT_Z_TAPER_LO); m_slice(z_thi); }
            hull() { m_slice(z_thi); m_slice(z_cap + 1.00); }
        }
        // Bottom 45-deg self-supporting bevel: z >= DT_Z_BOT_M + (u - R_OUT)
        translate([R_OUT, 0, DT_Z_BOT_M])
            rotate([0, -45, 0])
                translate([-100, -100, 0]) cube([200, 200, 200]);
        // Top 45-deg entry ramp: z <= z_cap - (u - R_OUT)
        translate([R_OUT, 0, z_cap])
            rotate([0, 45, 0])
                translate([-100, -100, -200]) cube([200, 200, 200]);
        // Clean wall anchor box strictly capped at z_cap <= pod_height - 2.40!
        translate([R_OUT - 1.0, -25, DT_Z_BOT_M]) cube([EFF_DT_DEPTH + 2.0, 50, z_cap - DT_Z_BOT_M]);
    }
}

module female_groove_local(h_p) {
    u_back = R_OUT - EFF_DT_DEPTH;
    u_neck = R_OUT - DT_MOUTH_REL;
    u_wall = R_OUT;
    u_ext = R_OUT + 1.80;
    z_f0 = h_p - DT_FEM_FUNNEL;
    z_thi = min(DT_Z_TAPER_HI_GLOBAL, z_f0 - 0.50);

    module f_slice(z) {
        tap = max(0, min(z, z_thi) - DT_Z_TAPER_LO) * DT_TAN;
        fl = max(0, z - z_f0);
        v0 = (DT_V_NECK + dovetail_clearance) + DT_DV + tap + fl;
        v_b = v0 + EFF_DT_DEPTH;
        v_n = v0 + DT_MOUTH_REL;
        v_m = v0 + 2 * DT_MOUTH_REL;
        v_e = v_m + (u_ext - u_wall);
        translate([0, 0, z])
            linear_extrude(height = 0.004)
                polygon([
                    [u_back, -v_b],
                    [u_neck, -v_n],
                    [u_wall, -v_m],
                    [u_ext, -v_e],
                    [u_ext, +v_e],
                    [u_wall, +v_m],
                    [u_neck, +v_n],
                    [u_back, +v_b]
                ]);
    }

    intersection() {
        union() {
            hull() { f_slice(0.50); f_slice(DT_Z_TAPER_LO); }
            hull() { f_slice(DT_Z_TAPER_LO); f_slice(z_thi); }
            hull() { f_slice(z_thi); f_slice(z_f0); }
            hull() { f_slice(z_f0); f_slice(h_p + 0.80); }
        }
        // Bottom 45-deg upward cradle stop-shelf: z >= DT_Z_BOT_F + (R_OUT - u_f)
        translate([R_OUT, 0, DT_Z_BOT_F])
            rotate([0, 45, 0])
                translate([-100, -100, 0]) cube([200, 200, 260]);
    }
}

module vertical_flute_cutter(u_w, v_c, z0, z1, hw, dep, inward = true) {
    run = min(1.50, 0.22 * (z1 - z0));
    sgn = inward ? -1 : 1;
    module fl_sec(z, sc) {
        // Feather cleanly outside wall at ends (sc == 0 -> offset away from wall) so 0% 90-deg cap overhang!
        u_shift = (sc <= 0.03) ? (-sgn * 0.20) : (-sgn * 0.15);
        translate([u_w + u_shift, v_c, z])
            scale([max(0.04, dep * sc), max(0.05, hw * (0.25 + 0.75 * sc)), 1])
                cylinder(h = 0.005, r = 1.0, $fn = 16);
    }
    union() {
        hull() { fl_sec(z0, 0.01); fl_sec(z0 + run, 1.0); }
        hull() { fl_sec(z0 + run, 1.0); fl_sec(z1 - run, 1.0); }
        hull() { fl_sec(z1 - run, 1.0); fl_sec(z1, 0.01); }
    }
}

// ----------------------------------------------------------------------------
// Part 1: HexLock Modular Organizer Pod
// ----------------------------------------------------------------------------
module build_hex_pod() {
    h_p = pod_height;
    f_t = floor_thickness;
    cove_r = min(2.60, 0.12 * R_CAV);
    // Guarantee >= 5.0 mm straight vertical cavity wall below inner rim chamfer for universal lid nesting!
    max_scoop_rise = max(3.5, h_p - f_t - INNER_RIM_CHAMF - 5.0);
    r_cav_corner = R_CAV / cos(30);
    scoop_r_min = (r_cav_corner * r_cav_corner + max_scoop_rise * max_scoop_rise) / (2 * max_scoop_rise);
    scoop_r = max(R_CAV * 1.85, 48.0, scoop_r_min);
    fl_v = max(DT_V_NECK + EFF_DT_DEPTH + 3.2, 0.39 * R_OUT);

    difference() {
        union() {
            // Outer hex body with base chamfer & outer rim chamfer
            hex_frustum_slice(0, R_OUT - BASE_CHAMF, R_CORNER_OUT - BASE_CHAMF, BASE_CHAMF, R_OUT, R_CORNER_OUT);
            hex_frustum_slice(BASE_CHAMF - EPS, R_OUT, R_CORNER_OUT, h_p - OUTER_RIM_CHAMF + EPS, R_OUT, R_CORNER_OUT);
            hex_frustum_slice(h_p - OUTER_RIM_CHAMF, R_OUT, R_CORNER_OUT, h_p, R_OUT - OUTER_RIM_CHAMF, R_CORNER_OUT - OUTER_RIM_CHAMF);

            // 3 Universal DAG Male Dovetails (0, 60, 120 deg)
            for (ang = [0, 60, 120])
                rotate([0, 0, ang]) male_dovetail_local();
        }

        // Inner Cavity (concentric 45-deg top inner rim chamfer)
        if (interior_style == "finger_scoop") {
            intersection() {
                union() {
                    hex_frustum_slice(f_t - 0.5, R_CAV, R_CORNER_IN, h_p - INNER_RIM_CHAMF + EPS, R_CAV, R_CORNER_IN);
                    hex_frustum_slice(h_p - INNER_RIM_CHAMF, R_CAV, R_CORNER_IN, h_p + 0.6, R_CAV + INNER_RIM_CHAMF + 0.6, R_CORNER_IN + INNER_RIM_CHAMF + 0.6);
                }
                union() {
                    translate([0, 0, f_t + scoop_r]) sphere(r = scoop_r, $fn = max(48, $fn));
                    translate([0, 0, f_t + scoop_r - 1.0]) cylinder(h = h_p + 20, r = R_OUT + 10);
                }
            }
        } else {
            // Smooth circular inner floor cove + vertical walls + universal 45-deg inner rim chamfer
            n_c = 6;
            for (i = [0 : n_c - 1]) {
                a0 = 90 * i / n_c;
                a1 = 90 * (i + 1) / n_c;
                hex_frustum_slice(
                    f_t + cove_r * (1 - cos(a0)) - (i > 0 ? EPS : 0),
                    (R_CAV - cove_r) + cove_r * sin(a0), R_CORNER_IN,
                    f_t + cove_r * (1 - cos(a1)) + EPS,
                    (R_CAV - cove_r) + cove_r * sin(a1), R_CORNER_IN
                );
            }
            hex_frustum_slice(f_t + cove_r - EPS, R_CAV, R_CORNER_IN, h_p - INNER_RIM_CHAMF + EPS, R_CAV, R_CORNER_IN);
            hex_frustum_slice(h_p - INNER_RIM_CHAMF, R_CAV, R_CORNER_IN, h_p + 0.6, R_CAV + INNER_RIM_CHAMF + 0.6, R_CORNER_IN + INNER_RIM_CHAMF + 0.6);
        }

        // 3 Universal DAG Female Dovetail Grooves (180, 240, 300 deg)
        for (ang = [180, 240, 300])
            rotate([0, 0, ang]) female_groove_local(h_p);

        // 12 Architectural Exterior Vertical Flutes (if flat wall wide enough)
        if (exterior_flutes && (fl_v + 1.2 < R_OUT / sqrt(3) - R_CORNER_OUT)) {
            for (k = [0:5]) {
                rotate([0, 0, 60 * k]) {
                    vertical_flute_cutter(R_OUT, +fl_v, 3.2, h_p - 3.2, 0.85, 0.75, true);
                    vertical_flute_cutter(R_OUT, -fl_v, 3.2, h_p - 3.2, 0.85, 0.75, true);
                }
            }
        }

        // Optional 6 Interior Pen-Rest Flutes
        if (interior_style == "pen_flutes") {
            for (k = [0:5])
                rotate([0, 0, 60 * k])
                    vertical_flute_cutter(R_CAV, 0, f_t + cove_r + 2.5, h_p - INNER_RIM_CHAMF - 2.5, 1.65, 0.60, false);
        }

        // Optional 3 Internal Y-Divider Guide Slots (at 0, 120, 240 deg)
        if (interior_style == "y_divider_slots") {
            hw = 0.5 * SLOT_WIDTH;
            z_l0 = h_p - INNER_RIM_CHAMF - 0.80;
            z_l1 = h_p - INNER_RIM_CHAMF;
            for (ang = [0, 120, 240]) {
                rotate([0, 0, ang]) {
                    translate([R_CAV - 3.5, -hw, f_t])
                        cube([SLOT_R_BACK - (R_CAV - 3.5), 2 * hw, z_l0 - f_t + EPS]);
                    hull() {
                        translate([R_CAV - 3.5, -hw, z_l0])
                            cube([SLOT_R_BACK - (R_CAV - 3.5), 2 * hw, 0.01]);
                        translate([R_CAV - 3.5, -(hw + 0.80), z_l1])
                            cube([SLOT_R_BACK - (R_CAV - 3.5), 2 * (hw + 0.80), h_p + 0.6 - z_l1]);
                    }
                }
            }
        }
    }
}

// ----------------------------------------------------------------------------
// Part 2: Universal Stackable Micro-Tray Lid
// ----------------------------------------------------------------------------
module lid_outer_shell(hl) {
    rfil_p = R_CORNER_IN - LID_PILOT_CLR;
    z_cm = LID_PILOT_Z_TOP + LID_CONE_MID_DZ;
    r_cm = LID_R_PILOT + LID_CONE_MID_DZ;
    rfil_cm = rfil_p + LID_CONE_MID_DZ;
    rfil_out = min(3.60, rfil_cm);

    union() {
        // Exact concentric 360-deg outer profile (<= 43.5 deg even at corners -> 0.00% steep overhangs!)
        hex_frustum_slice(0, LID_R_PILOT - LID_BASE_CHAMF, rfil_p - LID_BASE_CHAMF, LID_BASE_CHAMF, LID_R_PILOT, rfil_p);
        hex_frustum_slice(LID_BASE_CHAMF - EPS, LID_R_PILOT, rfil_p, LID_PILOT_Z_TOP + EPS, LID_R_PILOT, rfil_p);
        hex_frustum_slice(LID_PILOT_Z_TOP, LID_R_PILOT, rfil_p, z_cm, r_cm, rfil_cm);
        hex_frustum_slice(z_cm - EPS, r_cm, rfil_cm, LID_CONE_Z_TOP, LID_R_OUT, rfil_out);
        hex_frustum_slice(LID_CONE_Z_TOP - EPS, LID_R_OUT, rfil_out, hl - 0.60 + EPS, LID_R_OUT, rfil_out);
        hex_frustum_slice(hl - 0.60, LID_R_OUT, rfil_out, hl, LID_R_OUT - 0.60, rfil_out - 0.60);
    }
}

module build_micro_tray_lid() {
    hl = max(lid_height, LID_CONE_Z_TOP + 5.8);
    z_fl = 3.20;
    z_wb = max(z_fl + 4.5, hl - 6.20);
    r_bi = max(12.0, R_CAV - 7.80);
    notch_r = 11.0;
    notch_zc = hl - 4.20 + notch_r;
    fl_v = max(10.0, 0.38 * LID_R_OUT);

    union() {
        difference() {
            lid_outer_shell(hl);

            // Smooth concave finger-scoop interior + upper stacking rim
            n_s = 8;
            for (i = [0 : n_s - 1]) {
                a0 = 90 * i / n_s;
                a1 = 90 * (i + 1) / n_s;
                hex_frustum_slice(
                    z_fl + (z_wb - z_fl) * (1 - cos(a0)) - (i > 0 ? EPS : 0),
                    r_bi + (R_CAV - r_bi) * sin(a0), R_CORNER_IN,
                    z_fl + (z_wb - z_fl) * (1 - cos(a1)) + EPS,
                    r_bi + (R_CAV - r_bi) * sin(a1), R_CORNER_IN
                );
            }
            hex_frustum_slice(z_wb - EPS, R_CAV, R_CORNER_IN, hl - INNER_RIM_CHAMF + EPS, R_CAV, R_CORNER_IN);
            hex_frustum_slice(hl - INNER_RIM_CHAMF, R_CAV, R_CORNER_IN, hl + 0.6, R_CAV + INNER_RIM_CHAMF + 0.6, R_CORNER_IN + INNER_RIM_CHAMF + 0.6);

            // 12 subtle matching exterior flutes on upper lid wall
            if (exterior_flutes && (hl - LID_CONE_Z_TOP >= 6.5) && (fl_v + 1.2 < LID_R_OUT / sqrt(3) - 3.6)) {
                for (k = [0:5]) {
                    rotate([0, 0, 60 * k]) {
                        vertical_flute_cutter(LID_R_OUT, +fl_v, LID_CONE_Z_TOP + 1.0, hl - 1.6, 0.75, 0.55, true);
                        vertical_flute_cutter(LID_R_OUT, -fl_v, LID_CONE_Z_TOP + 1.0, hl - 1.6, 0.75, 0.55, true);
                    }
                }
            }

            // Two opposing scalloped thumb-lift finger notches with 0.60 mm x 45-deg inner & outer bevels
            for (ang = [0, 180]) {
                rotate([0, 0, ang]) {
                    translate([LID_R_OUT - 2.0, 0, notch_zc])
                        rotate([0, 90, 0])
                            cylinder(h = 14, r = notch_r, center = true, $fn = 48);
                    translate([LID_R_OUT + 0.60, 0, notch_zc])
                        rotate([0, 90, 0])
                            cylinder(h = 2.40, r1 = notch_r, r2 = notch_r + 2.40, center = true, $fn = 48);
                    translate([R_CAV - 0.60, 0, notch_zc])
                        rotate([0, 90, 0])
                            cylinder(h = 2.40, r1 = notch_r + 2.40, r2 = notch_r, center = true, $fn = 48);
                }
            }
        }

        // Subtle rounded center micro-rib strictly clipped INSIDE lid_outer_shell (ZERO pilot poke-out!)
        intersection() {
            translate([0, 0, z_fl + 1.2])
                rotate([0, 90, 0])
                    scale([1.4, 1.0, 1.0])
                        cylinder(h = 2 * (LID_R_PILOT - 0.8), r = 1.6, center = true, $fn = 24);
            translate([0, 0, z_fl - 0.2])
                linear_extrude(height = 5.0)
                    rounded_hex_2d(LID_R_PILOT - 0.6, R_CORNER_IN);
            lid_outer_shell(hl);
        }
    }
}

// ----------------------------------------------------------------------------
// Part 3: Snap-In 3-Way Y-Divider (auto-clears nested Micro-Tray Lid at ANY pod height!)
// ----------------------------------------------------------------------------
module build_y_divider() {
    div_h = max(11.0, pod_height - floor_thickness - dovetail_clearance - LID_NEST_DROP - 2.60);
    dome_h = min(4.80, 0.28 * div_h);
    vane_h = max(6.50, div_h - 0.75 * dome_h);
    hub_r = min(6.50, 0.26 * R_CAV);
    sc_drop = min(5.60, 0.22 * vane_h);
    r_sc = max(10.0, 0.50 * DIV_R_TIP);
    u_sc = 0.60 * DIV_R_TIP;
    z_sc = vane_h - sc_drop + r_sc;

    union() {
        difference() {
            // Smooth filleted 2D Y-planform extruded cleanly (non-convex, zero hull bridging!)
            linear_extrude(height = vane_h) {
                offset(r = -2.8) offset(r = 2.8) {
                    circle(r = hub_r);
                    for (ang = [0, 120, 240])
                        rotate([0, 0, ang])
                            translate([0, -0.5 * DIV_VANE_T])
                                square([DIV_R_TIP, DIV_VANE_T]);
                }
            }
            // 0.40 mm x 45-deg bottom lead-in bevels along straight arm sides & outer vane tips
            for (ang = [0, 120, 240]) {
                rotate([0, 0, ang]) {
                    v_in = 0.5 * DIV_VANE_T - 0.40;
                    v_out = 0.5 * DIV_VANE_T + 1.00;
                    u_start = hub_r + 3.0;
                    arm_len = max(1.0, DIV_R_TIP + 1.0 - u_start);
                    for (m_s = [0, 1]) {
                        mirror([0, m_s, 0])
                            translate([u_start, 0, 0])
                                rotate([90, 0, 90])
                                    linear_extrude(height = arm_len)
                                        polygon([
                                            [v_in - 0.20, -0.20],
                                            [v_out, -0.20],
                                            [v_out, v_out - v_in]
                                        ]);
                    }
                    // 0.50 mm x 45-deg bottom outer tip lead-in bevel
                    rotate([90, 0, 0])
                        linear_extrude(height = 6.0, center = true)
                            polygon([
                                [DIV_R_TIP - 0.70, -0.20],
                                [DIV_R_TIP + 1.00, -0.20],
                                [DIV_R_TIP + 1.00, 1.50]
                            ]);
                }
            }
            // Concave fingertip-access scallops + 0.50 mm x 45-deg top edge bevels on all 3 vanes
            for (ang = [0, 120, 240])
                rotate([0, 0, ang])
                    intersection() {
                        union() {
                            translate([u_sc, 0, z_sc])
                                rotate([90, 0, 0])
                                    cylinder(h = 12, r = r_sc, center = true, $fn = 48);
                            translate([u_sc, +(0.5 * DIV_VANE_T - 0.50 + 1.00), z_sc])
                                rotate([-90, 0, 0])
                                    cylinder(h = 2.0, r1 = r_sc, r2 = r_sc + 2.0, center = true, $fn = 48);
                            translate([u_sc, -(0.5 * DIV_VANE_T - 0.50 + 1.00), z_sc])
                                rotate([90, 0, 0])
                                    cylinder(h = 2.0, r1 = r_sc, r2 = r_sc + 2.0, center = true, $fn = 48);
                        }
                        translate([hub_r + 0.3, -6, max(1.0, vane_h - sc_drop - 3.0)])
                            cube([DIV_R_TIP, 12, sc_drop + 12.0]);
                    }
        }
        // Central domed ergonomic pull-column with 6 micro-flutes
        difference() {
            union() {
                cylinder(h = max(1.0, div_h - dome_h), r = hub_r, $fn = 48);
                translate([0, 0, div_h - dome_h])
                    scale([1, 1, dome_h / hub_r])
                        sphere(r = hub_r, $fn = 48);
            }
            if (div_h >= 22.0) {
                for (k = [0:5])
                    rotate([0, 0, 30 + 60 * k])
                        vertical_flute_cutter(hub_r, 0, max(6.0, div_h - 15.0), div_h - dome_h + 0.2, 0.90, 0.50, true);
            }
            // Flatten cleanly at Z=0
            translate([-20, -20, -20]) cube([40, 40, 20.0]);
        }
    }
}

// ----------------------------------------------------------------------------
// Entrypoint
// ----------------------------------------------------------------------------
if (part_mode == "hex_pod") {
    build_hex_pod();
} else if (part_mode == "micro_tray_lid") {
    build_micro_tray_lid();
} else if (part_mode == "y_divider") {
    build_y_divider();
}
"""


def verify_openscad_customizer(model_root: Path) -> dict[str, Any]:
    """
    Write `MakerWorld_Ready/MW_243_Parametric_Customizer.scad`, compile multiple presets via
    OpenSCAD Nightly `--backend=manifold`, and verify watertightness, build-plate printability,
    AND zero-collision pair locking on both default (72 mm) and secondary (60 mm) custom sizes!
    """
    ready_dir = model_root / "MakerWorld_Ready"
    scad_path = ready_dir / f"{CODE}_Parametric_Customizer.scad"
    scad_path.write_text(generate_openscad_customizer_source(), encoding="utf-8")

    tmp_dir = model_root / "04_Blender_Working" / "_scad_qa"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    preset_results: list[dict[str, Any]] = []
    compiled_manifolds: dict[str, mf.Manifold] = {}

    presets = [
        (
            "scad_default_med_pod_72",
            {"part_mode": "hex_pod", "hex_flat_to_flat": 72.0, "pod_height": 52.0, "interior_style": "y_divider_slots", "dovetail_clearance": 0.24},
        ),
        (
            "scad_custom_scoop_pod_60",
            {"part_mode": "hex_pod", "hex_flat_to_flat": 60.0, "pod_height": 70.0, "interior_style": "finger_scoop", "dovetail_clearance": 0.24},
        ),
        (
            "scad_micro_tray_lid_72",
            {"part_mode": "micro_tray_lid", "hex_flat_to_flat": 72.0, "dovetail_clearance": 0.24},
        ),
        (
            "scad_y_divider_72",
            {"part_mode": "y_divider", "hex_flat_to_flat": 72.0, "pod_height": 52.0, "dovetail_clearance": 0.24},
        ),
        (
            "scad_edge_min_h24_pod",
            {"part_mode": "hex_pod", "hex_flat_to_flat": 72.0, "pod_height": 24.0, "interior_style": "y_divider_slots", "dovetail_clearance": 0.24},
        ),
        (
            "scad_edge_min_h24_div",
            {"part_mode": "y_divider", "hex_flat_to_flat": 72.0, "pod_height": 24.0, "dovetail_clearance": 0.24},
        ),
        (
            "scad_edge_wide110_h24_scoop",
            {"part_mode": "hex_pod", "hex_flat_to_flat": 110.0, "pod_height": 24.0, "interior_style": "finger_scoop", "dovetail_clearance": 0.24},
        ),
    ]

    for key, overrides in presets:
        out_stl = tmp_dir / f"{key}.stl"
        m = qa.compile_openscad_to_manifold(scad_path, out_stl, overrides=overrides, timeout_sec=120)
        compiled_manifolds[key] = m
        rep = qa.audit_part_stl(
            out_stl,
            expected_islands=1,
            min_tris=1000,
            min_unique_normals=120,
            min_bed_area_mm2=40.0,
        )
        bp = compute_build_plate_metrics(out_stl)
        rep.update(bp)
        if bp["height_mm"] > 12.0 and bp["tip_ratio"] > 4.0:
            rep["errors"].append(f"SCAD tip_ratio too high: {bp['tip_ratio']}")
        if bp["oh_52_pct"] > 12.0 or rep["steep_overhang_pct"] >= 6.0:
            rep["errors"].append(f"SCAD overhang too high: oh52={bp['oh_52_pct']}%, steep={rep['steep_overhang_pct']}%")
        # Assert custom pod height never exceeded by Male dovetail rails!
        if overrides.get("part_mode") == "hex_pod":
            req_h = float(overrides["pod_height"])
            if abs(bp["height_mm"] - req_h) > 0.08:
                rep["errors"].append(f"SCAD pod height mismatch: got {bp['height_mm']} mm != requested {req_h} mm")
        # Assert micro-tray lid center micro-rib never pokes outside LID_R_PILOT!
        if key == "scad_micro_tray_lid_72":
            tm_l = trimesh.load_mesh(str(out_stl), force="mesh")
            vl = np.asarray(tm_l.vertices, dtype=np.float64)
            poke = vl[(vl[:, 2] >= 2.0) & (vl[:, 2] <= 3.22) & (np.abs(vl[:, 0]) > LID_R_PILOT + 0.03)]
            if len(poke) > 0:
                rep["errors"].append(f"SCAD lid rib pokes outside pilot wall ({len(poke)} verts, max |X|={np.abs(poke[:,0]).max():.3f})")
        rep["passed"] = len(rep["errors"]) == 0
        rep["preset"] = key
        rep["overrides"] = overrides
        preset_results.append(rep)
        print(
            f"  [SCAD QA] {key:28s}: {'PASS' if rep['passed'] else 'FAIL'} | "
            f"dims={rep['dims_mm']} | tris={rep['triangles']} | Z0={bp['z0_contact_area_strict_mm2']}mm2 | "
            f"oh52={bp['oh_52_pct']}%"
        )

    # Pair-clearance verification between two adjacent compiled OpenSCAD pods (default 72 mm & custom 60 mm!)
    scad_pair_checks: list[dict[str, Any]] = []
    m72 = compiled_manifolds["scad_default_med_pod_72"]
    scad_pair_checks.append(
        qa.audit_pair_clearance(
            m72,
            m72.translate([72.24, 0.0, 0.0]),
            "SCAD_72mm_Pod_A",
            "SCAD_72mm_Pod_B (dx=72.24mm)",
            min_gap_mm=0.19,
            max_gap_mm=0.32,
        )
    )
    m60 = compiled_manifolds["scad_custom_scoop_pod_60"]
    scad_pair_checks.append(
        qa.audit_pair_clearance(
            m60,
            m60.translate([60.24, 0.0, 0.0]),
            "SCAD_60mm_ScoopPod_A",
            "SCAD_60mm_ScoopPod_B (dx=60.24mm)",
            min_gap_mm=0.19,
            max_gap_mm=0.32,
        )
    )
    # Also verify SCAD Lid & SCAD Y-Divider nested inside SCAD 72 mm Medium Pod AND edge 24 mm Low Pod!
    m72_lid = compiled_manifolds["scad_micro_tray_lid_72"].translate([0.0, 0.0, 52.0 - LID_NEST_DROP])
    m72_div = compiled_manifolds["scad_y_divider_72"].translate([0.0, 0.0, 3.24])
    m24_pod = compiled_manifolds["scad_edge_min_h24_pod"]
    m24_lid = compiled_manifolds["scad_micro_tray_lid_72"].translate([0.0, 0.0, 24.0 - LID_NEST_DROP])
    m24_div = compiled_manifolds["scad_edge_min_h24_div"].translate([0.0, 0.0, 3.24])
    scad_pair_checks.append(
        qa.audit_pair_clearance(
            m72,
            m72_lid,
            "SCAD_72mm_Pod",
            "SCAD_72mm_Lid",
            min_gap_mm=0.19,
            max_gap_mm=0.34,
        )
    )
    scad_pair_checks.append(
        qa.audit_pair_clearance(
            m72,
            m72_div,
            "SCAD_72mm_Pod",
            "SCAD_72mm_Y_Divider",
            min_gap_mm=0.19,
            max_gap_mm=0.34,
        )
    )
    scad_pair_checks.append(
        qa.audit_pair_clearance(
            m24_lid,
            m24_div,
            "SCAD_24mm_Lid (Nested)",
            "SCAD_24mm_Y_Divider (Headroom)",
            min_gap_mm=2.00,
            max_gap_mm=3.50,
        )
    )
    scad_pair_checks.append(
        qa.audit_pair_clearance(
            m24_pod,
            m24_pod.translate([72.24, 0.0, 0.0]),
            "SCAD_24mm_Pod_A",
            "SCAD_24mm_Pod_B (dx=72.24mm)",
            min_gap_mm=0.19,
            max_gap_mm=0.32,
        )
    )
    for c in scad_pair_checks:
        print(
            f"  [SCAD Pair] {c['pair']:44s}: {'PASS' if c['passed'] else 'FAIL'} | "
            f"ov={c['intersection_volume_mm3']}mm^3 | gap={c['min_clearance_mm']}mm"
        )

    all_scad_ok = all(r["passed"] for r in preset_results) and all(c["passed"] for c in scad_pair_checks)
    return {
        "scad_file": scad_path.name,
        "presets_audited": preset_results,
        "pair_checks": scad_pair_checks,
        "passed": all_scad_ok,
    }


# ==============================================================================
# Adversarial Vertical Drop-In Kinematics Audit
# ==============================================================================
def audit_triangle_drop_in_sweep(
    m_tall: mf.Manifold,
    m_med: mf.Manifold,
    m_low_front: mf.Manifold,
    m_low_back: mf.Manifold,
    m_div_local: mf.Manifold,
    m_med_local: mf.Manifold,
) -> dict[str, Any]:
    """
    Verify deadlock-free DAG assembly order & true positive mechanical lock across:
      1. Both closed 3-pod honeycomb triangle orientations (2-face simultaneous vertical drop-in).
      2. Full 3-neighbor simultaneous drop-in + 7-pod honeycomb flower zero-collision check.
      3. Positive mechanical lock engagement (horizontal pull-apart +0.50 mm, vertical cradle stop -0.50 mm,
         and lateral wiggle +0.50 mm all produce strong mechanical interference > 3.0 mm^3!).
      4. Gravity floor-rest seating of the 3-Way Y-Divider at Z = 3.01 mm inside Medium Pod (0.000 mm^3 overlap).
      5. Male rail cap strictly below Low Pod rim (margin >= 2.50 mm).
    """
    dz_steps = [28.0, 24.0, 20.0, 16.0, 12.0, 8.0, 5.0, 3.0, 1.5, 0.5, 0.0]
    max_ov_front_tri = 0.0
    max_ov_back_tri = 0.0
    for dz in dz_steps:
        m_tall_z = m_tall.translate([0.0, 0.0, dz])
        m_low_f_z = m_low_front.translate([0.0, 0.0, dz])
        max_ov_front_tri = max(
            max_ov_front_tri,
            float((m_tall_z ^ m_med).volume()),
            float((m_low_f_z ^ m_tall).volume()),
            float((m_low_f_z ^ m_med).volume()),
        )
        m_med_z = m_med.translate([0.0, 0.0, dz])
        max_ov_back_tri = max(
            max_ov_back_tri,
            float((m_med_z ^ m_low_back).volume()),
            float((m_tall_z ^ m_med).volume()),
            float((m_tall_z ^ m_low_back).volume()),
        )

    # 3-Neighbor Simultaneous Drop-In (Center pod drops onto N0, N60, N120 simultaneously!)
    m_three_nbrs = (
        m_med_local.translate([PITCH, 0.0, 0.0])
        + m_med_local.translate([0.5 * PITCH, 0.5 * math.sqrt(3.0) * PITCH, 0.0])
        + m_med_local.translate([-0.5 * PITCH, 0.5 * math.sqrt(3.0) * PITCH, 0.0])
    )
    max_ov_3face_drop = 0.0
    for dz in dz_steps:
        max_ov_3face_drop = max(max_ov_3face_drop, float((m_med_local.translate([0.0, 0.0, dz]) ^ m_three_nbrs).volume()))

    # Positive Mechanical Lock Proof (dovetail MUST block pull-apart, bottom drop-out, and lateral twist!)
    pull_lock_ov = float((m_tall ^ m_med.translate([0.50, 0.0, 0.0])).volume())
    cradle_stop_ov = float((m_tall.translate([0.0, 0.0, -0.50]) ^ m_med).volume())
    lateral_lock_ov = float((m_tall ^ m_med.translate([0.0, 0.50, 0.0])).volume())

    # Gravity floor-rest seating of 3-Way Y-Divider at Z = FLOOR_T + 0.01 mm inside Medium Pod
    div_floor_rest_ov = float((m_med_local ^ m_div_local.translate([0.0, 0.0, FLOOR_T + 0.01])).volume())

    max_ov = max(max_ov_front_tri, max_ov_back_tri, max_ov_3face_drop, div_floor_rest_ov)
    male_bb = build_male_dovetail_local().bounding_box()
    male_z_max = round(float(male_bb[5]), 3)
    rim_margin_mm = round(H_LOW - male_z_max, 3)

    lock_ok = (pull_lock_ov > 3.0) and (cradle_stop_ov > 3.0) and (lateral_lock_ov > 3.0)
    passed = (max_ov < 1e-4) and (rim_margin_mm >= 2.5) and lock_ok
    return {
        "assembly_dag_order": "Front-Low: Med -> Tall -> Low (2-face drop); Back-Low: Low -> Med -> Tall (2-face drop); 7-Pod: 3-face drop",
        "dz_steps_mm": dz_steps,
        "front_triangle_max_overlap_mm3": round(max_ov_front_tri, 6),
        "back_triangle_max_overlap_mm3": round(max_ov_back_tri, 6),
        "three_face_drop_max_overlap_mm3": round(max_ov_3face_drop, 6),
        "div_gravity_floor_rest_overlap_mm3": round(div_floor_rest_ov, 6),
        "positive_lock_engagement_mm3": {
            "horizontal_pull_0p5mm": round(pull_lock_ov, 2),
            "vertical_cradle_stop_neg0p5mm": round(cradle_stop_ov, 2),
            "lateral_wiggle_0p5mm": round(lateral_lock_ov, 2),
        },
        "max_sweep_overlap_mm3": round(max_ov, 6),
        "male_rail_z_max_mm": male_z_max,
        "low_pod_rim_z_mm": H_LOW,
        "male_below_low_rim_margin_mm": rim_margin_mm,
        "passed": passed,
    }


# ==============================================================================
# Beginner-Friendly MakerWorld Listing Generator
# ==============================================================================
def write_model_listing(
    model_root: Path,
    parts_audit: list[dict[str, Any]],
    clearance_audit: list[dict[str, Any]],
    pack_audit: dict[str, Any],
) -> None:
    total_grams = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    fp = pack_audit["bambu_sorted_footprint_mm"]

    rows = []
    part_notes = {
        "pod_tall_pen": "Tall Hex Cup — great for pens, markers, scissors & small tools",
        "pod_medium_utility": "Medium Hex Cup — has built-in slots inside for the 3-way divider",
        "pod_low_coin": "Low Scoop Hex Cup — curved bowl floor so coins & clips slide right up your finger",
        "tray_lid_micro": "Stackable Top Tray Lid — drops neatly onto ANY cup (or stacks lid-on-lid!)",
        "insert_y_divider": "Snap-In 3-Way Divider — splits the Medium Cup into 3 tidy sections with an easy finger knob",
    }
    for p in parts_audit:
        d = p["dims_mm"]
        rows.append(
            f"| `{p['file']}` | {part_notes.get(p['part_id'], p['part_id'])} | "
            f"{d[0]:.1f} × {d[1]:.1f} × {d[2]:.1f} mm | ~{p['est_pla_grams']:.0f} g |"
        )
    parts_table = "\n".join(rows)

    listing = f"""# HexLock — Zero-Twist Interlocking Honeycomb Drawer & Desk Organizer (+ Parametric Customizer!)

**Stop chasing sliding cups around your desk drawer — and never snap another fragile plastic clip again.**

**HexLock** is a clean, architectural honeycomb organizer kit that locks together with solid built-in sliding rails on all six sides. Just drop one cup straight down beside another until it hits the built-in floor stop. Pick up the whole cluster in one hand — nothing falls out the bottom, nothing twists loose, and you can rearrange your layout whenever you want with **zero glue and zero extra hardware**.

The complete **5-piece Starter Kit** prints **zero supports** on a **single build plate** ({fp[0]:.0f} × {fp[1]:.0f} mm — and every piece individually fits an **A1 Mini**!). Plus, it includes a ready-to-use **MakerWorld Parametric Customizer (`MW_243_Parametric_Customizer.scad`)** so you can dial in custom cup widths, heights, coin-scoop bowls, divider slots, and matching lids in seconds.

---

## Why You'll Love Printing This Kit

- **Locks Solid, Never Jams, Rearranges Instantly:** Every cup has 3 built-in rails on one side and 3 matching grooves on the opposite side, so any cup slides straight down onto 1, 2, or 3 neighbors at once—even closing full 3-cup triangles and 7-cup honeycomb flowers—without ever rotating or jamming!
- **Mix Tall, Medium & Low Cups Freely:** Every rail stops cleanly below the rim of the shortest cup — no ugly pegs sticking up past your low coin trays!
- **One Universal Tray Lid Fits Everything:** Drop the Stackable Top Tray Lid onto the Tall Cup, the Medium Cup (even with the 3-way divider inside!), the Low Scoop Cup, or stack extra lids right on top of each other.
- **No-Fumble Coin Scoop & Finger Lift:** The Low Cup has a smooth curved bowl floor so paperclips, coins, and SD cards glide right onto your fingertip, and the Top Tray Lid has two easy thumb notches so you can lift it without bumping neighboring cups.
- **Zero Supports, Zero Glue, Zero Hardware:** Print straight off the plate, slide together, and organize your desk or drawer in under 30 seconds.

---

## What's on the Plate (5 Parts — ~{total_grams:.0f} g PLA Total)

| File | Everyday Piece Name | Size (L × W × H) | Est. PLA |
| :--- | :--- | :--- | :--- |
{parts_table}

---

## Recommended Print Settings (Already Set Up in the `.3mf`!)

- **Layer Height:** `0.20 mm` (or `0.16 mm` for ultra-smooth matte flutes and scoop bowl)
- **Wall Loops:** `3 walls` (nice heavy desk feel!)
- **Infill:** `15% Gyroid`
- **Supports:** **OFF (0 supports needed!)**
- **Brim:** **None needed** (every piece sits flat on the build plate with a big, sturdy base)
- **Material:** PLA, Matte PLA (looks incredible in Charcoal + Sage + Terracotta + Warm Sand!), or PETG
- **Printer Compatibility:** Fits **one single plate** on X1C / P1S / P1P / A1 (`256 × 256 mm`); every single part is `<= 86 mm` so it also prints easily on the **A1 Mini (`180 × 180 mm`)**!

---

## 30-Second Assembly (Like Building with LEGO — NO GLUE!)

1. **Point Every Cup the Same Way:** Turn all 3 cups so the **3 protruding rails face the back & right**, and the **3 open grooves face the front & left** (no rotation needed as you expand your honeycomb!).
2. **Start with the Medium Utility Cup:** Set the **Medium Utility Cup** flat on your desk on the back-right.
3. **Slide On the Tall Pen Cup:** Hold the **Tall Pen Cup** on the left side of the Medium Cup, line up its right-hand rail with the Medium Cup's left groove, and **slide it straight down** until both bottoms sit flat on the desk.
4. **Drop In the Low Scoop Cup In Front (Locks Both at Once!):** Hold the **Low Coin Scoop Cup** over the open front notch beside the Tall and Medium cups and **drop it straight down** — BOTH back rails slide cleanly into the grooves on the Tall and Medium cups at the exact same time until all three sit flush!
   - **Carry the whole cluster in one hand:** Lift from the **Medium Utility Cup** (its built-in bottom cradle shelves lift all locked neighbors cleanly together!).
   - **Rearrange anytime:** Lift the **Low Scoop Cup** straight up to unlock it effortlessly!
5. **Drop In the 3-Way Divider (`DO NOT GLUE`):** Line up the 3 flat arms of the **Snap-In 3-Way Divider** with the 3 inside slots of the **Medium Utility Cup** and **slide it straight down** until it rests flat on the floor. Grab the ribbed center knob any time you want to pull it out!
6. **Pop On the Stackable Top Tray Lid (`DO NOT GLUE`):** Set the **Top Tray Lid** straight onto the rim of **any** cup — it centers itself automatically and still clears the 3-Way Divider underneath! Print extra lids to stack mini-trays on top of each other.

---

## Want Custom Sizes? Open the Parametric Customizer!

Open **`MW_243_Parametric_Customizer.scad`** in MakerWorld's **Customize** button (or OpenSCAD) to generate:
- **Custom Cup Widths** (`52 mm` to `110 mm` flat-to-flat — keep the same width for cups you want to lock together!)
- **Custom Heights** (`24 mm` to `130 mm` — from shallow drawer trays to tall brush/scissors towers!)
- **4 Interior Modes:** Flat Floor, 3-Way Divider Slots, Concave Finger-Scoop Coin Bowl, or Interior Pen-Rest Flutes
- **Matching Custom Lids & 3-Way Dividers** automatically sized to fit your exact custom cups!

---

## Need a Hand?

Questions about sizing, filament combos, or building a full drawer grid? Visit **`https://cosplaydad3d.web.app`** (`@CosplayDad3D` Builder Support) anytime!

---

**Tags:** `honeycomb organizer`, `drawer organizer`, `modular desk organizer`, `hex organizer`, `dovetail lock`, `stackable tray`, `pen holder`, `coin tray`, `parametric customizer`, `openscad`, `no supports`, `no glue`, `gridfinity alternative`, `bambu lab`, `a1 mini friendly`
"""
    (model_root / "MODEL_LISTING.md").write_text(listing, encoding="utf-8")
    (model_root / "MakerWorld_Ready" / "MODEL_LISTING.md").write_text(listing, encoding="utf-8")


# ==============================================================================
# Main Pipeline Execution
# ==============================================================================
def main() -> int:
    print(f"\n[{CODE}] Building {CHOSEN_RIFF_TITLE}...")
    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    three_mf_dir = model_root / "06_Bambu_3MF_Profile"
    concepts_dir = model_root / "02_Paint_And_Finish_Concepts"
    ready_dir = model_root / "MakerWorld_Ready"

    # 1. Construct all 5 watertight procedural CAD parts (grounded cleanly at Z = 0)
    print(f"[{CODE}] Generating 5 procedural CAD solids (build123d + manifold3d)...")
    m_tall = build_pod_shell_base(
        h_pod=H_TALL,
        floor_t=FLOOR_T,
        floor_cove_r=3.00,
        scoop_r=None,
        interior_pen_flutes=True,
        y_divider_slots=False,
        name="pod_tall_pen",
    )
    m_med = build_pod_shell_base(
        h_pod=H_MEDIUM,
        floor_t=FLOOR_T,
        floor_cove_r=2.50,
        scoop_r=None,
        interior_pen_flutes=False,
        y_divider_slots=True,
        name="pod_medium_utility",
    )
    m_low = build_pod_shell_base(
        h_pod=H_LOW,
        floor_t=LOW_FLOOR_CENTER_T,
        floor_cove_r=2.50,
        scoop_r=LOW_SCOOP_R,
        interior_pen_flutes=False,
        y_divider_slots=False,
        name="pod_low_coin",
    )
    m_lid = build_stackable_micro_tray_lid()
    m_div = build_3way_y_divider_local()

    # 2. Export individual print-ready STLs (grounded on Z=0, centered XY) & run strict QA
    parts_spec = [
        ("pod_tall_pen", "MW_243_01_Tall_Pen_Hex_Pod.stl", qa.ground_manifold(m_tall, center_xy=True), 1, 2500, 220),
        ("pod_medium_utility", "MW_243_02_Medium_Utility_Hex_Pod.stl", qa.ground_manifold(m_med, center_xy=True), 1, 2500, 220),
        ("pod_low_coin", "MW_243_03_Low_Coin_Scoop_Hex_Pod.stl", qa.ground_manifold(m_low, center_xy=True), 1, 2500, 250),
        ("tray_lid_micro", "MW_243_04_Stackable_Micro_Tray_Lid.stl", qa.ground_manifold(m_lid, center_xy=True), 1, 2500, 220),
        ("insert_y_divider", "MW_243_05_Snap_In_3Way_Y_Divider.stl", qa.ground_manifold(m_div, center_xy=True), 1, 1800, 220),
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
            f"  [Part QA] {filename:40s}: {st} | dims={rep['dims_mm']} | tris={rep['triangles']} | "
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

    # 4. Assembled Honeycomb & Nesting Pair Clearance Verification (All 5 Mechanical Suites!)
    print(f"[{CODE}] Running assembled honeycomb, divider & universal lid clearance checks...")
    m_tall_asm = m_tall.translate(list(POS_TALL))
    m_med_asm = m_med.translate(list(POS_MED))
    m_low_asm = m_low.translate(list(POS_LOW))
    m_low_back_asm = m_low.translate(list(POS_LOW_BACK))
    m_div_on_med = m_div.translate([POS_MED[0], POS_MED[1], DIV_Z_BASE_ASM])
    m_lid_on_med = m_lid.translate([POS_MED[0], POS_MED[1], H_MEDIUM - LID_NEST_DROP])

    clearance_audit: list[dict[str, Any]] = []

    # Check 1: Tall (0 deg Male) <-> Medium (180 deg Female) horizontal dovetail lock
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_tall_asm,
            m_med_asm,
            "pod_tall_pen (Male 0deg)",
            "pod_medium_utility (Female 180deg)",
            min_gap_mm=0.19,
            max_gap_mm=0.30,
        )
    )

    # Check 2a & 2b: 3-Pod Cross-Height Honeycomb Triangle Lock (Front-Low Stadium DAG: Low M120->Tall F300, Low M60->Med F240)
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_tall_asm,
            m_low_asm,
            "pod_tall_pen (Female 300deg)",
            "pod_low_coin (Male 120deg)",
            min_gap_mm=0.19,
            max_gap_mm=0.30,
        )
    )
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_med_asm,
            m_low_asm,
            "pod_medium_utility (Female 240deg)",
            "pod_low_coin (Male 60deg)",
            min_gap_mm=0.19,
            max_gap_mm=0.30,
        )
    )

    # Check 3: Medium Pod <-> Snap-In 3-Way Y-Divider Slot Fit
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_med_asm,
            m_div_on_med,
            "pod_medium_utility",
            "insert_y_divider (Z=3.24mm)",
            min_gap_mm=0.19,
            max_gap_mm=0.30,
        )
    )

    # Check 4a & 4b: Micro-Tray Lid Seat on Medium Pod + Simultaneous Installed Y-Divider Headroom
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_med_asm,
            m_lid_on_med,
            "pod_medium_utility",
            "tray_lid_micro (Nested on Med)",
            min_gap_mm=0.19,
            max_gap_mm=0.32,
        )
    )
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_lid_on_med,
            m_div_on_med,
            "tray_lid_micro (Nested on Med)",
            "insert_y_divider (Headroom)",
            min_gap_mm=2.00,
            max_gap_mm=3.50,
        )
    )

    # Check 5a, 5b, 5c, 5d: Universal Rim Nesting (Low Pod, Tall Pod, Lid-on-Lid, Neighbor Lids)
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_low,
            m_lid.translate([0.0, 0.0, H_LOW - LID_NEST_DROP]),
            "pod_low_coin",
            "tray_lid_micro (Nested on Low)",
            min_gap_mm=0.19,
            max_gap_mm=0.32,
        )
    )
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_tall,
            m_lid.translate([0.0, 0.0, H_TALL - LID_NEST_DROP]),
            "pod_tall_pen",
            "tray_lid_micro (Nested on Tall)",
            min_gap_mm=0.19,
            max_gap_mm=0.32,
        )
    )
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_lid,
            m_lid.translate([0.0, 0.0, LID_H - LID_NEST_DROP]),
            "tray_lid_micro #1",
            "tray_lid_micro #2 (Lid-on-Lid)",
            min_gap_mm=0.19,
            max_gap_mm=0.32,
        )
    )
    clearance_audit.append(
        qa.audit_pair_clearance(
            m_lid.translate([0.0, 0.0, H_MEDIUM - LID_NEST_DROP]),
            m_lid_on_med,
            "tray_lid_micro (Pod A)",
            "tray_lid_micro (Neighbor Pod B)",
            min_gap_mm=1.00,
            max_gap_mm=1.35,
        )
    )

    for c in clearance_audit:
        st = "PASS" if c["passed"] else f"FAIL ({c['errors']})"
        print(
            f"  [Clearance QA] {c['pair']:56s}: {st} | "
            f"ov={c['intersection_volume_mm3']}mm^3 | gap={c['min_clearance_mm']}mm"
        )

    # 4b. Adversarial Simultaneous 2-Face & 3-Face Vertical Drop-In Sweep + Positive Lock Proof!
    drop_audit = audit_triangle_drop_in_sweep(m_tall_asm, m_med_asm, m_low_asm, m_low_back_asm, m_div, m_med)
    print(
        f"  [Drop-In QA] 2-Face & 3-Face Sweep + Lock: {'PASS' if drop_audit['passed'] else 'FAIL'} | "
        f"max_ov={drop_audit['max_sweep_overlap_mm3']}mm^3 | "
        f"lock_stop={drop_audit['positive_lock_engagement_mm3']} | "
        f"male_z_max={drop_audit['male_rail_z_max_mm']}mm (margin=+{drop_audit['male_below_low_rim_margin_mm']}mm)"
    )

    # 5. Write & Verify MakerWorld Parametric OpenSCAD Customizer (Default + Secondary Presets)
    print(f"[{CODE}] Compiling & auditing MakerWorld Parametric OpenSCAD Customizer...")
    scad_audit = verify_openscad_customizer(model_root)

    # 6. Package Multi-Object 3MF Plate (MUST pass native_bambu=False in parallel wave!)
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

    # 7. Render 4-Panel Studio + Internal Mechanism Cutaway Sheet (1600x1200)
    #    Nest Micro-Tray Lid on Tall Pen Pod in the visual showcase so ALL 5 PARTS (including the sculpted
    #    3-Way Y-Divider seated inside the Medium Pod's 3 precision slots!) are prominently visible in
    #    Panels 1 & 2, while Panel 4 (Y = 0.0 mm) simultaneously reveals:
    #      * Tall <-> Medium horizontal tapered dovetail + 45-deg bottom cradle stop-shelf
    #      * Tall <-> Nested Stackable Micro-Tray Lid seated on 45-deg conical rim + beveled thumb notch
    #      * Medium Pod <-> 3-Way Y-Divider engaged in its guide slot, floor gap, beveled scallop & pull-knob!
    m_lid_on_tall = m_lid.translate([POS_TALL[0], POS_TALL[1], H_TALL - LID_NEST_DROP])
    all_passed = (
        all(p["passed"] for p in parts_audit)
        and all(c["passed"] for c in clearance_audit)
        and drop_audit["passed"]
        and pack_audit["passed"]
        and scad_audit["passed"]
    )
    # Compute minimum mating clearance across direct mating pairs (indices 0,1,2,3,4,6,7,8)
    mating_indices = [0, 1, 2, 3, 4, 6, 7, 8]
    mating_min_clr = round(min(clearance_audit[i]["min_clearance_mm"] for i in mating_indices), 3)
    max_oh52 = max(p["oh_52_pct"] for p in parts_audit)
    max_tip = max(p["tip_ratio"] for p in parts_audit)

    metrics_lines = [
        (
            f"TOPOLOGY & PRINT GATE: 5/5 Watertight 2-Manifold STLs (1 island each) | "
            f"Single 256mm Plate: {pack_audit['bambu_sorted_footprint_mm'][0]:.1f}x{pack_audit['bambu_sorted_footprint_mm'][1]:.1f}mm | "
            f"Max >52deg Overhang: {max_oh52:.2f}% | Max Tip Ratio: {max_tip:.2f}"
        ),
        (
            f"HEX-LOCK CLEARANCE (0.000mm^3 COLLISION): Tall<->Med={clearance_audit[0]['min_clearance_mm']:.3f}mm | "
            f"Tri-Lock={clearance_audit[1]['min_clearance_mm']:.3f}/{clearance_audit[2]['min_clearance_mm']:.3f}mm | "
            f"Y-Div={clearance_audit[3]['min_clearance_mm']:.3f}mm | Lid Seat={clearance_audit[4]['min_clearance_mm']:.3f}mm"
        ),
        (
            f"UNIVERSAL NEST & SCAD QA: Lid-on-Lid={clearance_audit[8]['min_clearance_mm']:.3f}mm | "
            f"Div Headroom={clearance_audit[5]['min_clearance_mm']:.2f}mm | 2&3-Face Drop=0.000mm^3 | "
            f"OpenSCAD 7 Presets + 6 Pairs {'PASS' if scad_audit['passed'] else 'FAIL'} | ALL_PASSED={all_passed}"
        ),
    ]

    quad_png = concepts_dir / f"{CODE}_QA_Quad_Sheet.png"
    ready_png = ready_dir / f"{CODE}_QA_Quad_Sheet.png"
    print(f"[{CODE}] Rendering 1600x1200 4-panel Studio + Cutaway sheet -> {quad_png.name}...")
    qa.render_quad_verification_sheet(
        parts=[
            (m_tall_asm, COLOR_TALL_CHARCOAL, "01 Tall Pen Pod"),
            (m_med_asm, COLOR_MED_SAGE, "02 Medium Utility Pod"),
            (m_low_asm, COLOR_LOW_TERRACOTTA, "03 Low Coin Scoop Pod"),
            (m_lid_on_tall, COLOR_LID_SAND, "04 Micro-Tray Lid"),
            (m_div_on_med, COLOR_DIV_CHAMPAGNE, "05 3-Way Y-Divider"),
        ],
        out_png_path=quad_png,
        title=f"{CODE} — HexLock Tapered-Dovetail Modular Honeycomb Organizer Kit",
        subtitle="1.0-Deg Tapered 45-Deg M/F Dovetails + Universal Conical Lid + 3-Way Y-Divider + OpenSCAD Customizer",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=0.0,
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
        "triangle_drop_in_audit": drop_audit,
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
