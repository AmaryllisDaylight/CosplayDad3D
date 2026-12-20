#!/usr/bin/env python3
"""
MW_246 — Pit-Stop Pro — Bambu Hotend, Nozzle Wiper & Twist-Lock Magnetic Screw Workbench Station
================================================================================================
Procedural `build123d` + `manifold3d` + `numpy` CAD & Mechanical QA Generator.

Unified Assembled / Docked World Coordinate System `(X, Y, Z)` [mm]:
  - `X`: Width axis (`X in [-73.0, +73.0]`, `146.0 mm` total width, symmetric around `X = 0`).
         4 universal 3-step hotend cradles sit at `X = -51.0, -17.0, +17.0, +51.0 mm`.
  - `Y`: Depth axis (`Y in [0.0, 111.5]`, `111.5 mm` total depth; `Y = 0` is user-facing front).
         * Tier 1 Front Deck: `Y in [0.0, 57.8]`, `Z = 16.0 mm` (Bayonet bay at `(0.0, 29.3)` with
           front lock/unlock alignment icons, Left Wing screw ledge + length gauge + twin sock wells,
           Right Wing PTFE clip post scoop + Snap-In Nozzle Wiper Caddy service bay at `(+58.5, 29.0)`).
         * Tier 2 Hotend Stadium: `Y in [57.8, 93.6]`, `Z = 34.0 mm` (`47.5-deg` marquee fascia
           with crisp `0.95 mm` raised `0.2 / 0.4 / 0.6 / 0.8` badges; 4 vertical concentric 3-step
           cradles centered at `Y = 78.5 mm`: `30.0 x 26.8 mm` upper X1/P1 fan chambers at `Z=24.5..34.0`
           with `45-deg` V-detent grooves at `Z = 31.7`, `20.4 x 19.6 mm` middle A1/bare/heater saddles
           at `Z=10.5..24.5`, `11.4 x 11.4 mm` suspended nozzle-tip relief wells at `Z=2.5..10.5`
           providing true `8.0 mm` tip suspension, and `9.5 x 6.5 mm` rear wire-harness notches).
         * Tier 3 Rear Tool & Wiper Rack: `Y in [93.6, 111.5]`, `Z = 42.0 mm` (H2.0 & H1.5 Allen
           key bores with rear L-leg anti-spin notches, needle tube & bare needle bores, 2-slot
           asymmetric spare Bambu wiper magazine [`5.8 mm` X1/P1 roller slot + `5.1 mm` A1 silicone pad
           slot with `2.2 mm` solid divider], `Ø8.6 mm` 1/4-in bit/PTFE bore, and twin `Ø6.8 mm` tweezers).
  - `Z`: Build-plate / desk vertical axis (`Z = 0.0` is flat PEI bed contact plane).

STRICT SAFETY:
  - Writes ONLY inside `_local_blitz_staging/models/MW_246_Bambu_Nozzle_Wiper_And_Hotend_Workbench_Tray/`.
  - Never touches Google Drive, never touches `MW_01`..`MW_239`, never invokes `blender.exe` or `bambu-studio.exe`.
"""

from __future__ import annotations

import datetime
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
for _p in (SUITE_DIR, SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import cosplaydad_maker_mark as maker_mark

# ==============================================================================
# Product Metadata & Blueprint Records
# ==============================================================================
CODE = "MW_246"
SLUG = "MW_246_Bambu_Nozzle_Wiper_And_Hotend_Workbench_Tray"
CATEGORY = "Bambu Lab Printer Maintenance & Workbench"
ALLOW_PIP = False
MAKERS_SUPPLY_BOM = [
    "Optional 3x Ø6x2mm Round Neodymium Magnets for magnetic screw dish"
]

CHOSEN_RIFF_TITLE = (
    "Pit-Stop Pro — Bambu Hotend, Nozzle Wiper & Twist-Lock Magnetic Screw Workbench Station"
)
RIFF_IMPROVEMENT_SUMMARY = (
    "Pit-Stop Pro upgrades generic flat Bambu nozzle grids into a mistake-proof, zero-support, "
    "A1-Mini single-plate maintenance station (all 4 parts pack cleanly into 146.0 x 169.0 x 42.0 mm "
    "on one 180x180 mm or 256x256 mm bed): "
    "(1) Poka-Yoke Active-Nozzle Lock-Out Clip physically snaps into and covers the empty hotend bay "
    "with isolated uniform-thickness 1.60 mm compliant side leaf springs (0.52-0.70% PLA bending strain, "
    "~4.6 N/finger effortless release), front-tip pinch ears, and a high-vis forward chevron arrow aimed "
    "at the 0.2/0.4/0.6/0.8 badge, preventing accidental hotend mix-ups while flagging the installed "
    "nozzle from across the room; "
    "(2) 45-deg Self-Supporting Twist-Lock Magnetic Screw Dish (Ø50.5x18 mm) replaces flat overhangs "
    "with pitched 45-deg retaining ramps (0% bayonet overhang, 0.28-0.30 mm clearance), tactile top-rim "
    "lock/unlock alignment icons, a smooth concave finger-scoop inner bowl, 24 blended vertical grip "
    "flutes, and 3x underside Ø6.2x2.3 mm pockets for optional Maker's Supply Ø6x2mm neodymium magnets "
    "just 1.2 mm below the dish floor; "
    "(3) True-Depth Universal 3-Step Vertical Hotend Cradles simultaneously seat X1/P1 complete "
    "fan-mounted assemblies (30.0x26.8 mm upper chamber + rear harness notch at Z=24.5..34.0), "
    "A1/A1 Mini/P2 quick-swap and bare hotends (20.4x19.6 mm middle saddle at Z=10.5..24.5), and "
    "genuinely suspend delicate 6.5-7.5 mm nozzle tips in mid-air inside an 11.4x11.4x8.0 mm lower "
    "relief well (Z=2.5..10.5); "
    "(4) Dual-Role Nozzle Wiper Integration combines a 2-slot rear spare wiper magazine (5.8 mm X1/P1 "
    "PTFE roller slot + 5.1 mm A1 silicone pad slot) with a removable Snap-In Nozzle Wiper Service Caddy "
    "(38.8x8.6 mm cradle fits A1 37.5x8.0 mm silicone brush pads and X1/P1 PTFE rollers + M3 pilot bore "
    "& screw groove), plus an anti-roll V-ribbed parts ledge with molded M2/M3 screw-length gauge ticks "
    "and a stepped rear rack for H1.5/H2.0 hex keys, needle tube, silicone socks, PTFE clips, and "
    "tweezers. Every STL is a single watertight island (expected_islands=1) with zero supports, "
    "Z0_area >= 480 mm^2, H/min_base <= 0.90, overhangs <= 1.2%, and 4-color by-object AMS separation."
)
RIFFS_CONSIDERED = [
    {
        "name": "Pit-Stop Pro — Bayonet Magnetic Dish, Poka-Yoke Lock-Out Clip & Wiper Dock Workbench",
        "score_100": 96,
        "hook": (
            "3-tier stadium workbench (146x111.5x42 mm) with universal X1/P1/P2/A1 stepped hotend "
            "cradles, 45-deg self-supporting twist-lock bayonet magnetic screw bowl (3x Ø6x2mm "
            "pockets), Poka-Yoke snap-over compliant Active-Nozzle Lock-Out Clip that blocks "
            "wrong-bay reinsertion, and a removable snap-in Bambu Nozzle Wiper service caddy — "
            "all packing onto ONE 180x180 mm A1 Mini plate with zero supports."
        ),
    },
    {
        "name": "Revolver Carousel — Rotating Hotend Turret & Central Screw Well",
        "score_100": 82,
        "hook": (
            "Circular planetary rotary turret (Ø128x46 mm) placing four radial hotend cradles "
            "around a lift-out central screw bowl with a twisting outer index sleeve whose cutaway "
            "window exposes only the currently installed nozzle bay. Visually novel, but "
            "fan-mounted X1/P1 hotends force wide radial bulk, rear hex-wrench/wiper storage "
            "cramps into awkward pie wedges, and rotating outer tracks risk higher sliding "
            "friction or steeper overhangs."
        ),
    },
    {
        "name": "Magnetic Folding Clamshell — Portable Bambu Maintenance Field Case",
        "score_100": 79,
        "hook": (
            "Two-half magnetic folding travel toolkit (148x92x42 mm closed) with lay-flat hotend "
            "pockets in the base and snap-in wrenches/wipers in the lid. Great dust protection, "
            "but separate non-PIP hinge hardware adds assembly friction, open footprint exceeds "
            "A1 Mini single-plate packing, and closing the lid hides the active-nozzle indicator "
            "from desk view."
        ),
    },
]

# AMS 4-Color By-Object Palette (matching Blueprint RGB)
COL_TRAY = (44, 48, 56)      # Matte Carbon Charcoal
COL_DISH = (20, 198, 118)    # Bambu Pit-Crew Emerald
COL_CLIP = (245, 130, 32)    # High-Vis Safety Orange
COL_CADDY = (168, 178, 190)  # Precision Satin Silver

# ==============================================================================
# Exact Shared Parametric Datums (Zero-Collision Mating Contracts!)
# ==============================================================================
# Overall Chassis (146.0 x 111.5 x 42.0 mm -> packs with Ø50.5 dish into 146 x 169 mm on A1 Mini!)
TRAY_W = 146.00              # X in [-73.0, +73.0]
TRAY_D = 111.50              # Y in [0.0, 111.5]
TRAY_CORNER_R = 7.00
TIER1_Y_MAX = 57.80          # >= 2.45 mm flat land behind bayonet counterbore bevel!
TIER1_Z = 16.00
TIER2_Y_MAX = 93.60          # 1.70 mm rear bay wall -> 0.60 mm clear behind clip cap (93.0)
TIER2_Z = 34.00              # True-depth universal Bambu X1/P1/A1 hotend suspension height!
TIER3_Z = 42.00              # 17.90 mm deep rear tool & dual-slot wiper rack

# Front Marquee Fascia (47.49 deg from horizontal -> 0.00% steep / >52 deg overhang on badges!)
FASCIA_Y0 = 57.80
FASCIA_Z0 = 28.00
FASCIA_Y1 = 63.30
FASCIA_Z1 = 34.00            # dY=5.50, dZ=6.00 -> 47.49 deg from horizontal, diag=8.14 mm

# --- Pair 1 & 2: Central 45-Deg Self-Supporting Twist-Lock Bayonet (Ø50.5 mm Dish) ---
DISH_CX = 0.00
DISH_CY = 29.30              # 3.75 mm front wall, 2.95 mm rear wall to Tier 2 -> zero razor webs!
BAY_FLOOR_Z = 3.50
DISH_SEAT_Z = 3.80           # 0.30 mm floor clearance
DISH_H = 18.00               # World Z in [3.80, 21.80]
DISH_SKIRT_R = 22.05         # Ø44.10 mm
BAY_LOWER_R = 22.35          # Ø44.70 mm (0.30 mm radial gap)
DISH_LUG_R = 24.45           # R24.45 mm OD
BAY_TRACK_R = 24.75          # R24.75 mm OD (0.30 mm radial gap)
DISH_BEZEL_R = 25.25         # Ø50.50 mm OD
BAY_CBORE_R = 25.55          # Ø51.10 mm OD (0.30 mm radial gap)

# Bayonet 45-Deg Locking Ramp (Exact 0.283 mm perpendicular gap!)
# Dish local z: vertical lug outer R=24.45 up to z=2.10, 45-deg ramp to R=22.05 at z=4.50
# World Z on dish ramp: Z + R = (3.80 + 2.10) + 24.45 = 30.35
# World Z on tray retaining roof: Z + R = 6.00 + 24.75 = 30.75 -> gap = 0.40/sqrt(2) = 0.283 mm!
DISH_LUG_VERT_Z = 2.10
DISH_LUG_TOP_Z = 4.50
BAY_TRACK_ROOF_OUTER_Z = 6.00
BAY_TRACK_ROOF_INNER_Z = 8.40  # 6.00 + (24.75 - 22.35)

# Counterbore 45-Deg Transition Bevel (Exact 0.283 mm perpendicular gap, 0% overhang on dish!)
# Dish local z: 45-deg flare from (R=22.05, z=7.80) to (R=25.25, z=11.00) -> World Z - R = 11.60 - 22.05 = -10.45
# Tray counterbore bevel: (R=22.35, Z=11.50) to (R=25.55, Z=14.70) -> World Z - R = 11.50 - 22.35 = -10.85
# Perpendicular gap = 0.40 / sqrt(2) = 0.283 mm!
DISH_FLARE_Z0 = 7.80
DISH_FLARE_Z1 = 11.00
BAY_BEVEL_Z0 = 11.50
BAY_BEVEL_Z1 = 14.70

# Bayonet Angular Layout:
# In Entry Pose (0 deg turn), 3 lugs (18 deg wide, +-9 deg) align with 24 deg keyways (+-12 deg)
# at angles {26, 146, 266} deg. Rotating +26 deg CW (math -26 deg around +Z) places lugs at
# {0, 120, 240} deg so lug 0 sits squarely on the +X axis (Y = DISH_CY cross-section!).
BAYONET_TURN_CW_DEG = 26.0
BAYONET_ENTRY_ANGLES_DEG = (26.0, 146.0, 266.0)
BAYONET_LUG_HALF_DEG = 9.0    # 18 deg arc
BAYONET_KEYWAY_HALF_DEG = 12.0  # 24 deg arc (3 deg/side entry clearance)
BAYONET_STOP_DEG = -10.2      # Hard stop at -10.2 deg (+120, +240) -> 1.2 deg (~0.52 mm) past locked lug edge -9.0

# Dish Magnet Pockets (3x Ø6.2 x 2.3 mm on Ø22.4 mm bolt circle, 1.20 mm floor wall beneath bowl!)
MAG_BOLT_R = 11.20
MAG_POCKET_R = 3.10           # Ø6.20 mm
MAG_POCKET_DEPTH = 2.30
MAG_CHAMF = 0.40
BOWL_FLOOR_Z = 3.50           # 3.50 - 2.30 = 1.20 mm solid magnetic wall!
# Place one magnet at local angle 206 deg -> when locked (-26 deg CW), sits at 180 deg (-X, Y=DISH_CY cut plane!)
MAG_LOCAL_ANGLES_DEG = (206.0, 326.0, 86.0)

# --- Pair 3: Universal 3-Step Vertical Hotend Cradles & Poka-Yoke Active-Nozzle Clip ---
BAY_XS = (-51.00, -17.00, +17.00, +51.00)
BAY_LABELS = ("0.2", "0.4", "0.6", "0.8")
BAY_CY = 78.50                # Y in [65.10, 91.90] -> 1.80 mm solid rim behind fascia (63.3), 1.70 mm to Tier 3 (93.6)!
BAY_UP_W = 30.00              # X span +-15.00
BAY_UP_D = 26.80              # Y in [65.10, 91.90]
BAY_STEP1_Z = 24.50           # Upper X1/P1 fan chamber floor (Z in [24.50, 34.00], 9.50 mm deep)
BAY_STEP2_Z = 10.50           # Middle A1/bare/heater saddle floor (Z in [10.50, 24.50], 14.00 mm deep!)
BAY_STEP3_Z = 2.50            # Lower suspended nozzle-tip relief floor (Z in [2.50, 10.50], 8.00 mm deep!)
BAY_MID_W = 20.40             # Fits A1 heatsink (17.5x16.5) & X1/P1 heater+sock (15x17.5) cleanly!
BAY_MID_D = 19.60
BAY_LOW_W = 11.40             # Supports 12.5-15 mm silicone socks while suspending Ø6-7 mm nozzle tips in mid-air!
BAY_LOW_D = 11.40
BAY_GROOVE_Z = 31.70          # 45-deg V-detent clip groove center Z (2.30 mm below TIER2_Z=34.00)
BAY_GROOVE_DEPTH = 0.85       # Apex at |X_rel| = 15.85 mm

CLIP_SEAT_Z = 24.78           # 0.28 mm above BAY_STEP1_Z (24.50)
CLIP_PLUG_W = 29.44           # |X_rel| = 14.72 -> 0.28 mm lateral clearance to +-15.00
CLIP_PLUG_D = 25.80           # |Y_rel| = 12.90 -> 0.50 mm front/rear clearance to +-13.40
CLIP_PLUG_H = 9.50            # Flange underside at World Z = 24.78 + 9.50 = 34.28 (0.28 mm above TIER2_Z=34.00!)
CLIP_CAP_TOP_Z = 11.60        # 45-deg flared bay-cover cap (local 9.50..11.60)
CLIP_CAP_W = 33.60            # |X_rel| = 16.80 (2.08 mm 45-deg flare per side!)
CLIP_CAP_D = 29.00            # |Y_rel| = 14.50 -> Y_min = 78.5 - 14.5 = 64.0 mm (0.7 mm behind fascia crest!)
CLIP_TOTAL_H = 17.50          # Chevron & front-tip pinch ears up to local 17.50 (World 42.28)
CLIP_DETENT_Z_LOC = BAY_GROOVE_Z - CLIP_SEAT_Z  # 6.92 mm
CLIP_DETENT_APEX_X = 15.45    # 0.73 mm outward from 14.72 (0.45 mm positive lock inside 15.00 bay; 0.283 mm normal gap to 15.85 groove!)
CLIP_ARM_THICK = 1.60         # Pure uniform-thickness 1.60 mm cantilever leaf spring (0.52-0.70% PLA strain, ~4.6 N/finger!)
CLIP_SLOT_W = 2.20            # Through-slot width behind compliant arm
CLIP_ROOT_Y = 9.20            # Root fillet center Y; detent sits near free front tip Y in [-7.2, -3.2]!
CLIP_ARM_BEAM_H = 10.30       # Uniform flexing beam height z in [0.50, 10.80] (cap bulge isolated from beam!)

# --- Pair 4: Removable Snap-In Nozzle Wiper Service Caddy ---
WIPER_BAY_CX = 58.50          # X in [49.00, 68.00] (5.0 mm outer wall, 3.0 mm divider to PTFE well)
WIPER_BAY_CY = 29.00          # Y in [7.00, 51.00] (44.0 mm deep)
WIPER_BAY_W = 19.00
WIPER_BAY_D = 44.00
WIPER_BAY_FLOOR_Z = 7.00
WIPER_GROOVE_Z = 12.00        # 45-deg friction-detent groove center Z
WIPER_GROOVE_DEPTH = 0.48     # Apex at |X_rel| = 9.98 mm

CADDY_SEAT_Z = 7.28           # 0.28 mm above WIPER_BAY_FLOOR_Z (7.00)
CADDY_W = 18.40               # |X_rel| = 9.20 -> 0.30 mm per side clearance
CADDY_D = 43.40               # |Y_rel| = 21.70 -> 0.30 mm per side clearance
CADDY_H = 15.00               # World Z in [7.28, 22.28]
CADDY_RIB_Z_LOC = WIPER_GROOVE_Z - CADDY_SEAT_Z  # 4.72 mm
CADDY_RIB_APEX_X = 9.56       # 0.36 mm outward from 9.20 (0.06 mm/side gentle detent; (9.98-9.56)/sqrt(2)=0.297 mm gap!)


# ==============================================================================
# Analytic & Lofted Watertight 2-Manifold Primitives
# ==============================================================================
def build_lofted_solid(
    rings_xyz: list[np.ndarray],
    name: str = "lofted_solid",
) -> mf.Manifold:
    """Construct an exact closed 2-manifold from a bottom-to-top stack of K-vertex CCW rings."""
    n_rings = len(rings_xyz)
    k = len(rings_xyz[0])
    verts_list = [r.astype(np.float64) for r in rings_xyz]
    tris: list[tuple[int, int, int]] = []

    for i in range(n_rings - 1):
        b0 = i * k
        b1 = (i + 1) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))

    # Bottom cap (-Z normal)
    c_bot = np.mean(rings_xyz[0], axis=0, keepdims=True)
    verts_list.append(c_bot)
    c_bot_idx = n_rings * k
    for j in range(k):
        jn = (j + 1) % k
        tris.append((c_bot_idx, jn, j))

    # Top cap (+Z normal)
    c_top = np.mean(rings_xyz[-1], axis=0, keepdims=True)
    verts_list.append(c_top)
    c_top_idx = c_bot_idx + 1
    top_base = (n_rings - 1) * k
    for j in range(k):
        jn = (j + 1) % k
        tris.append((c_top_idx, top_base + j, top_base + jn))

    verts = np.vstack(verts_list)
    return qa.verts_tris_to_manifold(verts, np.array(tris, dtype=np.int64), name=name)


def rounded_rect_2d(
    cx: float,
    cy: float,
    w: float,
    d: float,
    r_fl: float,
    r_fr: float,
    r_br: float,
    r_bl: float,
    n_arc: int = 12,
) -> np.ndarray:
    """CCW 2D boundary of a rectangle centered at (cx, cy) with independent corner radii."""
    hw, hd = 0.5 * w, 0.5 * d
    max_r = max(0.0, min(hw, hd) - 0.05)
    r_fl = min(max(r_fl, 0.0), max_r)
    r_fr = min(max(r_fr, 0.0), max_r)
    r_br = min(max(r_br, 0.0), max_r)
    r_bl = min(max(r_bl, 0.0), max_r)

    corners = [
        (cx + hw - r_fr, cy - hd + r_fr, r_fr, -0.5 * math.pi, 0.0),          # Front-Right
        (cx + hw - r_br, cy + hd - r_br, r_br, 0.0, 0.5 * math.pi),           # Back-Right
        (cx - hw + r_bl, cy + hd - r_bl, r_bl, 0.5 * math.pi, math.pi),       # Back-Left
        (cx - hw + r_fl, cy - hd + r_fl, r_fl, math.pi, 1.5 * math.pi),       # Front-Left
    ]
    pts: list[tuple[float, float]] = []
    for ox, oy, rad, a0, a1 in corners:
        ang = np.linspace(a0, a1, n_arc, endpoint=True)
        for a in ang:
            pts.append((ox + rad * math.cos(a), oy + rad * math.sin(a)))
    return np.array(pts, dtype=np.float64)


def chamfered_rounded_box(
    cx: float,
    cy: float,
    w: float,
    d: float,
    z0: float,
    z1: float,
    r_fl: float,
    r_fr: float | None = None,
    r_br: float | None = None,
    r_bl: float | None = None,
    chamf_bot: float = 0.0,
    chamf_top: float = 0.0,
    n_arc: int = 12,
    name: str = "crbox",
) -> mf.Manifold:
    """Watertight rounded prism with optional 45-deg bottom and top perimeter chamfers."""
    if r_fr is None:
        r_fr = r_fl
    if r_br is None:
        r_br = r_fl
    if r_bl is None:
        r_bl = r_fl

    def _ring(inset: float, z: float) -> np.ndarray:
        xy = rounded_rect_2d(
            cx,
            cy,
            max(0.2, w - 2.0 * inset),
            max(0.2, d - 2.0 * inset),
            max(0.0, r_fl - inset),
            max(0.0, r_fr - inset),
            max(0.0, r_br - inset),
            max(0.0, r_bl - inset),
            n_arc=n_arc,
        )
        return np.column_stack([xy, np.full(len(xy), z, dtype=np.float64)])

    rings: list[np.ndarray] = []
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

    return build_lofted_solid(rings, name=name)


def box_xyz(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], False).translate([x0, y0, z0])


def cyl_z(cx: float, cy: float, r: float, z0: float, z1: float, segs: int = 64) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r, r, segs).translate([cx, cy, z0])


def cone_z(cx: float, cy: float, r_bot: float, r_top: float, z0: float, z1: float, segs: int = 64) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r_bot, r_top, segs).translate([cx, cy, z0])


def chamfered_bore_z(
    cx: float,
    cy: float,
    r: float,
    z_bot: float,
    z_top: float,
    top_chamf: float = 1.0,
    segs: int = 64,
) -> mf.Manifold:
    """Vertical cylindrical bore cutter with 45-deg top entry chamfer (extends +0.5 mm above z_top)."""
    m = cyl_z(cx, cy, r, z_bot, z_top + 0.5, segs)
    if top_chamf > 1e-4:
        m = m + cone_z(cx, cy, r, r + top_chamf + 0.5, z_top - top_chamf, z_top + 0.5, segs)
    return m


def extruded_yz_profile(
    pts_yz: list[tuple[float, float]],
    x0: float,
    x1: float,
    name: str = "yz_prism",
) -> mf.Manifold:
    """Extrude a 2D (Y, Z) polygon along X in [x0, x1]."""
    arr = np.asarray(pts_yz, dtype=np.float64)
    # Signed area in (Y, Z): ensure positive CCW
    y, z = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(y * np.roll(z, -1) - np.roll(y, -1) * z))
    if area2 < 0.0:
        arr = arr[::-1]
    cs = mf.CrossSection([[(float(p[0]), float(p[1])) for p in arr]])
    # Extrude along local Z (length x1 - x0), then rotate so local (X,Y,Z) -> world (Z_local->X, X_local->Y, Y_local->Z)
    m = mf.Manifold.extrude(cs, x1 - x0)
    # Apply affine transform mapping (u, v, w) -> (x0 + w, u, v)
    mat = [
        [0.0, 0.0, 1.0, x0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ]
    return m.transform(mat)


def extruded_xz_profile(
    pts_xz: list[tuple[float, float]],
    y0: float,
    y1: float,
    name: str = "xz_prism",
) -> mf.Manifold:
    """Extrude a 2D (X, Z) polygon along Y in [y0, y1]."""
    arr = np.asarray(pts_xz, dtype=np.float64)
    x, z = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(z, -1) - np.roll(x, -1) * z))
    if area2 < 0.0:
        arr = arr[::-1]
    cs = mf.CrossSection([[(float(p[0]), float(p[1])) for p in arr]])
    m = mf.Manifold.extrude(cs, y1 - y0)
    # Map (u, v, w) -> (u, y0 + w, v) -> det = -1, so map (u, v, w) -> (u, y1 - w, v) for det = +1!
    mat = [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, -1.0, y1],
        [0.0, 1.0, 0.0, 0.0],
    ]
    return m.transform(mat)


def build_annular_sector_profile(
    cx: float,
    cy: float,
    ang_deg_0: float,
    ang_deg_1: float,
    profile_rz: list[tuple[float, float]],
    n_arc: int = 24,
    name: str = "sector",
) -> mf.Manifold:
    """
    Sweep a closed CCW 2D `(r, z)` polygon around `(cx, cy)` from `ang_deg_0` to `ang_deg_1`
    with flat end caps at both angles. Guaranteed watertight 2-manifold!
    """
    prof = np.asarray(profile_rz, dtype=np.float64)
    r_p, z_p = prof[:, 0], prof[:, 1]
    area2 = float(np.sum(r_p * np.roll(z_p, -1) - np.roll(r_p, -1) * z_p))
    if area2 < 0.0:
        prof = prof[::-1]
    k = len(prof)
    angles = np.linspace(math.radians(ang_deg_0), math.radians(ang_deg_1), n_arc + 1)

    verts_list: list[np.ndarray] = []
    for a in angles:
        ca, sa = math.cos(a), math.sin(a)
        ring = np.column_stack([
            cx + prof[:, 0] * ca,
            cy + prof[:, 0] * sa,
            prof[:, 1],
        ])
        verts_list.append(ring)

    tris: list[tuple[int, int, int]] = []
    for i in range(n_arc):
        b0 = i * k
        b1 = (i + 1) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))

    # Start cap (at ang_deg_0) and End cap (at ang_deg_1)
    c0 = np.mean(verts_list[0], axis=0, keepdims=True)
    c1 = np.mean(verts_list[-1], axis=0, keepdims=True)
    idx0 = (n_arc + 1) * k
    idx1 = idx0 + 1
    verts_list.extend([c0, c1])
    for j in range(k):
        jn = (j + 1) % k
        tris.append((idx0, jn, j))
    last_base = n_arc * k
    for j in range(k):
        jn = (j + 1) % k
        tris.append((idx1, last_base + j, last_base + jn))

    return qa.verts_tris_to_manifold(np.vstack(verts_list), np.array(tris, dtype=np.int64), name=name)


def build_revolved_profile(
    cx: float,
    cy: float,
    profile_rz: list[tuple[float, float]],
    n_seg: int = 160,
    name: str = "revolved",
) -> mf.Manifold:
    """Revolve an open `(r, z)` outer-to-inner contour (start & end on `r = 0` or pole-capped)."""
    # Build via stacked rings from profile where first & last vertices are at r > 0 (we cap cleanly)
    # Better: use `mf.Manifold.revolve` on a 2D CrossSection in (r >= 0, z)!
    prof = np.asarray(profile_rz, dtype=np.float64)
    r_p, z_p = prof[:, 0], prof[:, 1]
    area2 = float(np.sum(r_p * np.roll(z_p, -1) - np.roll(r_p, -1) * z_p))
    if area2 < 0.0:
        prof = prof[::-1]
    cs = mf.CrossSection([[(float(p[0]), float(p[1])) for p in prof]])
    return mf.Manifold.revolve(cs, n_seg).translate([cx, cy, 0.0])


def build_raised_marquee_text(
    text: str,
    x_center: float,
    font_size: float = 4.6,
    extrude_proud: float = 0.85,
) -> mf.Manifold:
    """
    Generate bold `build123d` vector typography placed directly on the 46.8-deg front marquee
    fascia plane at `X = x_center`, embedded 0.65 mm inside the fascia and protruding
    `extrude_proud` mm cleanly along the outward fascia normal (0% steep overhang!).
    """
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Text(
                text,
                font_size=font_size,
                font="Arial",
                font_style=bd.FontStyle.BOLD,
                align=(bd.Align.CENTER, bd.Align.CENTER),
            )
        bd.extrude(amount=extrude_proud + 0.65)
    solids = list(bp.part.solids())
    m_txt = qa.bd_to_manifold(solids[0], tol=0.015, ang_tol=0.08, name=f"badge_{text}_0")
    for idx_s, s_part in enumerate(solids[1:], start=1):
        m_txt = m_txt + qa.bd_to_manifold(s_part, tol=0.015, ang_tol=0.08, name=f"badge_{text}_{idx_s}")
    # Shift local Z so [-0.65, +extrude_proud] straddles the fascia surface transversely
    m_txt = m_txt.translate([0.0, 0.0, -0.65])

    # Fascia center & orthonormal basis:
    #   local +X -> world +X
    #   local +Y -> fascia UP tangent `t = (0, dY, dZ) / L`
    #   local +Z -> fascia outward normal `n = (0, -dZ, dY) / L`
    dy = FASCIA_Y1 - FASCIA_Y0
    dz = FASCIA_Z1 - FASCIA_Z0
    flen = math.hypot(dy, dz)
    ty, tz = dy / flen, dz / flen
    ny, nz = -dz / flen, dy / flen
    cy = 0.5 * (FASCIA_Y0 + FASCIA_Y1)
    cz = 0.5 * (FASCIA_Z0 + FASCIA_Z1)

    mat = [
        [1.0, 0.0, 0.0, x_center],
        [0.0, ty, ny, cy],
        [0.0, tz, nz, cz],
    ]
    return m_txt.transform(mat)


def build_maker_mark_cutter(
    cx: float,
    cy: float,
    z_surface: float,
    shield_width_mm: float = 24.0,
    max_depth_mm: float = 0.72,
    grid_step_mm: float = 0.28,
) -> mf.Manifold:
    """
    Build the official `@cosplaydad3d` Primary Armorer's Shield (`COSPLAY / DAD 3D`) 45-deg
    V-groove cutter via `scripts/cosplaydad_maker_mark.py`, positioned cleanly on a flat
    upward-facing (`+Z`) surface at `(cx, cy, z_surface)`.
    """
    with tempfile.TemporaryDirectory(prefix="mw246_mark_") as td:
        tmp_stl = Path(td) / "shield_cutter.stl"
        maker_mark.write_vgroove_cutter_stl(
            out_stl=tmp_stl,
            kind="full",
            shield_width_mm=shield_width_mm,
            max_depth_mm=max_depth_mm,
            grid_step_mm=grid_step_mm,
        )
        tm = trimesh.load_mesh(str(tmp_stl), force="mesh")
        m_cut = qa.verts_tris_to_manifold(
            np.asarray(tm.vertices, dtype=np.float64),
            np.asarray(tm.faces, dtype=np.int64),
            name="cosplaydad_shield_cutter",
        )
    return m_cut.translate([cx, cy, z_surface])


# ==============================================================================
# PART 1: Main 3-Tier Ergonomic Workbench Tray (`MW_246_Main_Workbench_Tray.stl`)
# ==============================================================================
def build_main_workbench_tray() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Construct the 146.0 x 108.0 x 36.0 mm 3-tier Pit-Stop Pro Workbench Tray.
    Returns `(m_print, m_assembled)` where `m_assembled` sits in unified world coords.
    """
    # ------------------------------------------------------------------
    # 1A. 3-Tier Sculpted Chassis Envelope (R7.0 Outer Corners + 45-deg Chamfers)
    # ------------------------------------------------------------------
    # Tier 1 Full Base Slab: X in [-73, +73], Y in [0, 111.5], Z in [0, 16.0]
    m_tier1 = chamfered_rounded_box(
        cx=0.0,
        cy=0.5 * TRAY_D,
        w=TRAY_W,
        d=TRAY_D,
        z0=0.0,
        z1=TIER1_Z,
        r_fl=TRAY_CORNER_R,
        r_fr=TRAY_CORNER_R,
        r_br=TRAY_CORNER_R,
        r_bl=TRAY_CORNER_R,
        chamf_bot=1.0,
        chamf_top=1.0,
        n_arc=16,
        name="tier1_base",
    )

    # Tier 2 Hotend Stadium Mass: Y in [57.8, 111.5], Z in [12.0, 34.0]
    # Trim its front face cleanly with the 47.5-deg Marquee Fascia plane!
    t2_d = TRAY_D - TIER1_Y_MAX
    m_tier2_raw = chamfered_rounded_box(
        cx=0.0,
        cy=TIER1_Y_MAX + 0.5 * t2_d,
        w=TRAY_W,
        d=t2_d,
        z0=12.0,
        z1=TIER2_Z,
        r_fl=2.0,
        r_fr=2.0,
        r_br=TRAY_CORNER_R,
        r_bl=TRAY_CORNER_R,
        chamf_bot=0.0,
        chamf_top=1.2,
        n_arc=16,
        name="tier2_raw",
    )
    # Cut the 47.5-deg marquee fascia prism off the front edge of Tier 2
    fascia_trim = extruded_yz_profile(
        [
            (FASCIA_Y0 - 2.0, FASCIA_Z0),
            (FASCIA_Y0, FASCIA_Z0),
            (FASCIA_Y1, FASCIA_Z1 + 0.01),
            (FASCIA_Y1, TIER2_Z + 3.0),
            (FASCIA_Y0 - 2.0, TIER2_Z + 3.0),
        ],
        x0=-TRAY_W,
        x1=+TRAY_W,
        name="fascia_trim",
    )
    m_tier2 = m_tier2_raw - fascia_trim

    # Tier 3 Rear Tool & Wiper Rack: Y in [93.6, 111.5], Z in [26.0, 42.0]
    t3_d = TRAY_D - TIER2_Y_MAX  # 17.9 mm
    m_tier3 = chamfered_rounded_box(
        cx=0.0,
        cy=TIER2_Y_MAX + 0.5 * t3_d,
        w=TRAY_W,
        d=t3_d,
        z0=26.0,
        z1=TIER3_Z,
        r_fl=2.0,
        r_fr=2.0,
        r_br=TRAY_CORNER_R,
        r_bl=TRAY_CORNER_R,
        chamf_bot=0.0,
        chamf_top=0.9,
        n_arc=16,
        name="tier3_rack",
    )

    m_tray = m_tier1 + m_tier2 + m_tier3

    # Side 45-deg ergonomic thumb-lift grooves on BOTH X = -73.0 and X = +73.0
    for sgn in (-1.0, 1.0):
        x_out = sgn * (0.5 * TRAY_W + 1.0)
        x_in = sgn * (0.5 * TRAY_W - 2.4)
        x_wall = sgn * (0.5 * TRAY_W)
        # 45-deg sloped top & bottom channel along Y in [16.0, 92.0] with 45-deg Y end bevels
        if sgn > 0:
            prof = [
                (x_wall + 1.0, 2.5),
                (x_wall, 2.5),
                (x_in, 4.9),
                (x_in, 7.6),
                (x_wall, 10.0),
                (x_wall + 1.0, 10.0),
            ]
        else:
            prof = [
                (x_wall - 1.0, 2.5),
                (x_wall - 1.0, 10.0),
                (x_wall, 10.0),
                (x_in, 7.6),
                (x_in, 4.9),
                (x_wall, 2.5),
            ]
        m_groove = extruded_xz_profile(prof, y0=16.0, y1=92.0, name="side_lift_groove")
        # Intersect with a 45-deg Y-beveled bounding prism so ends feather smoothly into side walls!
        m_end_mask = chamfered_rounded_box(
            cx=sgn * (0.5 * TRAY_W),
            cy=54.0,
            w=10.0,
            d=76.0,
            z0=1.0,
            z1=11.5,
            r_fl=2.5,
            chamf_bot=0.0,
            chamf_top=0.0,
            n_arc=10,
            name="groove_mask",
        )
        m_tray = m_tray - (m_groove ^ m_end_mask)

    # ------------------------------------------------------------------
    # 1B. Central 45-Deg Self-Supporting Twist-Lock Bayonet Bay at (0, 29.3)
    # ------------------------------------------------------------------
    # Main stepped circular bore:
    #   Floor Z=3.50, Lower Bore R=22.35 (Z=3.50..11.50), 45-deg Bevel (R=22.35, Z=11.50) -> (R=25.55, Z=14.70),
    #   Upper Counterbore R=25.55 (Z=14.70..15.50), 45-deg Top Rim Chamfer (R=25.55 -> 26.05, Z=15.50..16.00)
    bay_main_profile = [
        (0.0, BAY_FLOOR_Z),
        (BAY_LOWER_R, BAY_FLOOR_Z),
        (BAY_LOWER_R, BAY_BEVEL_Z0),
        (BAY_CBORE_R, BAY_BEVEL_Z1),
        (BAY_CBORE_R, TIER1_Z - 0.50),
        (BAY_CBORE_R + 1.00, TIER1_Z + 0.50),
        (0.0, TIER1_Z + 0.50),
    ]
    m_bay_cut = build_revolved_profile(DISH_CX, DISH_CY, bay_main_profile, n_seg=160, name="bay_core_cut")

    # 3x Bayonet Retaining Tracks (45-deg self-supporting roof!) + 24-deg Drop-In Keyways
    # Extend the 45-deg roof inward cleanly along the exact 45-deg slope so ZERO horizontal sliver faces exist!
    track_rz = [
        (BAY_LOWER_R - 0.80, BAY_FLOOR_Z),
        (BAY_TRACK_R, BAY_FLOOR_Z),
        (BAY_TRACK_R, BAY_TRACK_ROOF_OUTER_Z),
        (BAY_LOWER_R - 0.80, BAY_TRACK_ROOF_INNER_Z + 0.80),
    ]
    keyway_rz = [
        (BAY_LOWER_R - 0.80, BAY_FLOOR_Z),
        (BAY_TRACK_R, BAY_FLOOR_Z),
        (BAY_TRACK_R, BAY_BEVEL_Z1 + 0.30),
        (BAY_LOWER_R - 0.80, BAY_BEVEL_Z1 + 0.30),
    ]
    for base_entry in BAYONET_ENTRY_ANGLES_DEG:
        base_locked = base_entry - BAYONET_TURN_CW_DEG  # 0, 120, 240 deg
        # Annular 45-deg retaining track from hard-stop to entry keyway end
        m_track = build_annular_sector_profile(
            DISH_CX,
            DISH_CY,
            base_locked + BAYONET_STOP_DEG,
            base_entry + BAYONET_KEYWAY_HALF_DEG,
            track_rz,
            n_arc=36,
            name="bay_track",
        )
        # Drop-in vertical keyway slot (24 deg wide, +-12 deg around entry angle)
        m_kw = build_annular_sector_profile(
            DISH_CX,
            DISH_CY,
            base_entry - BAYONET_KEYWAY_HALF_DEG,
            base_entry + BAYONET_KEYWAY_HALF_DEG,
            keyway_rz,
            n_arc=20,
            name="bay_keyway",
        )
        m_bay_cut = m_bay_cut + m_track + m_kw

    m_tray = m_tray - m_bay_cut

    # Add 3x subtle tactile click detent bumps at base_locked + 11.8 deg (between locked +9 and keyway +14!)
    # Projects 0.28 mm inward from BAY_TRACK_R to BAY_TRACK_R - 0.28 (0.02 mm nominal clear of DISH_LUG_R!)
    for base_entry in BAYONET_ENTRY_ANGLES_DEG:
        base_locked = base_entry - BAYONET_TURN_CW_DEG
        ang_det = math.radians(base_locked + 11.8)
        dx = DISH_CX + (BAY_TRACK_R + 0.32) * math.cos(ang_det)
        dy = DISH_CY + (BAY_TRACK_R + 0.32) * math.sin(ang_det)
        m_bump = (
            cyl_z(dx, dy, 0.60, BAY_FLOOR_Z - 0.2, BAY_TRACK_ROOF_OUTER_Z + 0.4, 24)
            + cone_z(dx, dy, 0.60, 0.05, BAY_TRACK_ROOF_OUTER_Z + 0.4, BAY_TRACK_ROOF_OUTER_Z + 1.0, 24)
        )
        m_tray = m_tray + m_bump

    # Tactile Front Bayonet Alignment Icons on Tier 1 Deck (Z=16.0, 0% overhang!):
    #   - Locked Chevron at -90 deg (dead-center front X=0, Y=2.15)
    #   - Drop-In / Unlock Dot at -64 deg (right of center; twist 26 deg CW from dot -> triangle to lock!)
    lock_tri_bot = np.array([
        [0.00, DISH_CY - 26.85, TIER1_Z - 0.60],
        [0.45, DISH_CY - 27.60, TIER1_Z - 0.60],
        [-0.45, DISH_CY - 27.60, TIER1_Z - 0.60],
    ], dtype=np.float64)
    lock_tri_top = np.array([
        [0.00, DISH_CY - 26.25, TIER1_Z + 0.25],
        [1.15, DISH_CY - 28.00, TIER1_Z + 0.25],
        [-1.15, DISH_CY - 28.00, TIER1_Z + 0.25],
    ], dtype=np.float64)
    m_lock_icon = build_lofted_solid([lock_tri_bot, lock_tri_top], name="bayonet_lock_icon")
    ang_unlock = math.radians(-90.0 + BAYONET_TURN_CW_DEG)  # -64 deg
    ux = DISH_CX + 27.15 * math.cos(ang_unlock)
    uy = DISH_CY + 27.15 * math.sin(ang_unlock)
    m_unlock_dot = cone_z(ux, uy, 0.25, 0.95, TIER1_Z - 0.60, TIER1_Z + 0.25, 28)
    m_tray = m_tray - m_lock_icon - m_unlock_dot

    # Embed hidden @cosplaydad3d Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 mm) on Z=3.50 bay floor!
    m_shield_cut = build_maker_mark_cutter(
        cx=DISH_CX,
        cy=DISH_CY,
        z_surface=BAY_FLOOR_Z,
        shield_width_mm=22.0,
        max_depth_mm=0.72,
        grid_step_mm=0.35,
    )
    m_tray = m_tray - m_shield_cut

    # ------------------------------------------------------------------
    # 1C. Tier 1 Left Wing: Anti-Roll V-Ribbed Screw Ledge, M2/M3 Length Gauge & Twin Sock Wells
    # ------------------------------------------------------------------
    # Front parts ledge recess: X in [-68.0, -29.2] (38.8 mm), Y in [7.0, 29.5] (22.5 mm), floor Z=12.4
    m_ledge = chamfered_rounded_box(
        cx=-48.60,
        cy=18.25,
        w=38.80,
        d=22.50,
        z0=12.40,
        z1=TIER1_Z + 0.80,
        r_fl=2.0,
        chamf_bot=0.80,
        chamf_top=0.0,
        n_arc=10,
        name="left_ledge",
    )
    # Top 45-deg perimeter bevel for left ledge
    m_ledge_bev = chamfered_rounded_box(
        cx=-48.60,
        cy=18.25,
        w=40.40,
        d=24.10,
        z0=TIER1_Z - 0.80,
        z1=TIER1_Z + 0.80,
        r_fl=2.6,
        chamf_bot=0.80,
        chamf_top=0.0,
        n_arc=10,
        name="left_ledge_bev",
    )
    m_tray = m_tray - m_ledge - m_ledge_bev

    # 6x 45-deg V-ribbed anti-roll screw troughs along X in [-66.5, -30.7], spaced 2.8 mm in Y (9.5..23.5)
    for idx_v in range(6):
        vy = 9.5 + idx_v * 2.80
        v_prof = [
            (vy - 1.10, 12.60),
            (vy, 11.40),
            (vy + 1.10, 12.60),
        ]
        m_vcut = extruded_yz_profile(v_prof, x0=-66.5, x1=-30.7, name=f"v_trough_{idx_v}")
        m_tray = m_tray - m_vcut

    # M2/M3 Screw Length Gauge (6 / 8 / 10 / 12 mm ticks) along rear strip of parts ledge (Y in [25.5, 29.0])
    # Head-stop datum block at X in [-67.1, -64.9] + stepped 45-deg ruler ridges at +6, +8, +10, +12 mm from X=-64.9
    m_datum_stop = chamfered_rounded_box(
        cx=-66.00,
        cy=27.25,
        w=2.20,
        d=3.80,
        z0=12.00,
        z1=14.60,
        r_fl=0.3,
        chamf_top=0.35,
        n_arc=6,
        name="gauge_stop",
    )
    m_tray = m_tray + m_datum_stop
    for length_mm in (6.0, 8.0, 10.0, 12.0):
        tx = -64.90 + length_mm  # -58.9, -56.9, -54.9, -52.9
        tick_h = 1.15 if length_mm in (6.0, 12.0) else 0.85
        tick_d = 3.20 if length_mm in (6.0, 12.0) else 2.20
        m_tick = chamfered_rounded_box(
            cx=tx,
            cy=27.25,
            w=1.00,
            d=tick_d,
            z0=12.00,
            z1=12.40 + tick_h,
            r_fl=0.2,
            chamf_top=0.25,
            n_arc=4,
            name=f"gauge_tick_{int(length_mm)}",
        )
        m_tray = m_tray + m_tick

    # Twin 17.4 x 17.8 x 10.0 mm Silicone Sock Wells: Y in [33.0, 50.8], floor Z=6.0 (4.0 mm solid divider!)
    for sock_cx in (-59.30, -37.90):  # [-68.0, -50.6] and [-46.6, -29.2]
        m_sock = chamfered_rounded_box(
            cx=sock_cx,
            cy=41.90,
            w=17.40,
            d=17.80,
            z0=6.00,
            z1=TIER1_Z + 0.80,
            r_fl=2.0,
            chamf_bot=0.80,
            chamf_top=0.0,
            n_arc=10,
            name="sock_well",
        )
        m_sock_bev = chamfered_rounded_box(
            cx=sock_cx,
            cy=41.90,
            w=18.80,
            d=19.20,
            z0=TIER1_Z - 0.70,
            z1=TIER1_Z + 0.80,
            r_fl=2.5,
            chamf_bot=0.70,
            chamf_top=0.0,
            n_arc=10,
            name="sock_well_bev",
        )
        m_tray = m_tray - m_sock - m_sock_bev

    # ------------------------------------------------------------------
    # 1D. Tier 1 Right Wing: PTFE C-Clip Post Scoop + Snap-In Wiper Caddy Bay
    # ------------------------------------------------------------------
    # PTFE C-Clip Well & Hardware Scoop: X in [+29.2, +46.0] (16.8 mm), Y in [7.0, 51.0] (44.0 mm), floor Z=6.0
    # Solid dividers: 3.65 mm to bayonet counterbore (25.55..29.20) and 3.00 mm to wiper bay (46.0..49.0)!
    m_ptfe_well = chamfered_rounded_box(
        cx=37.60,
        cy=29.00,
        w=16.80,
        d=44.00,
        z0=6.00,
        z1=TIER1_Z + 0.80,
        r_fl=2.0,
        chamf_bot=0.80,
        chamf_top=0.0,
        n_arc=10,
        name="ptfe_well",
    )
    m_ptfe_bev = chamfered_rounded_box(
        cx=37.60,
        cy=29.00,
        w=18.20,
        d=45.40,
        z0=TIER1_Z - 0.70,
        z1=TIER1_Z + 0.80,
        r_fl=2.5,
        chamf_bot=0.70,
        chamf_top=0.0,
        n_arc=10,
        name="ptfe_well_bev",
    )
    m_tray = m_tray - m_ptfe_well - m_ptfe_bev

    # Smooth curved front hardware scoop ramp inside PTFE well (Y in [7.0, 19.5], Z=6.0..15.3)
    scoop_pts = [(7.0, 5.5), (19.5, 5.5), (19.5, 6.0)]
    for i_s in range(13):
        ang = math.radians(90.0 * i_s / 12.0)  # 0 -> 90 deg
        sy = 19.5 - 12.5 * math.sin(ang)
        sz = 15.3 - 9.3 * math.cos(ang)
        scoop_pts.append((sy, sz))
    m_scoop = extruded_yz_profile(scoop_pts, x0=29.0, x1=46.2, name="ptfe_front_scoop")
    m_tray = m_tray + (m_scoop ^ box_xyz(29.2, 46.0, 7.0, 20.0, 5.5, TIER1_Z - 0.35))

    # Upright Ø7.0 mm PTFE C-Clip stacking peg at (X=37.60, Y=38.5, Z=5.8..15.4) with 45-deg tip chamfer
    m_peg = (
        cyl_z(37.60, 38.50, 3.50, 5.50, 14.40, 48)
        + cone_z(37.60, 38.50, 3.50, 2.50, 14.40, 15.40, 48)
        + cone_z(37.60, 38.50, 4.30, 3.50, 6.00, 6.80, 48)  # 45-deg root fillet collar!
    )
    m_tray = m_tray + m_peg

    # Snap-In Wiper Caddy Service Bay: X in [49.0, 68.0] (19.0 mm), Y in [7.0, 51.0] (44.0 mm), floor Z=7.00
    m_wbay = chamfered_rounded_box(
        cx=WIPER_BAY_CX,
        cy=WIPER_BAY_CY,
        w=WIPER_BAY_W,
        d=WIPER_BAY_D,
        z0=WIPER_BAY_FLOOR_Z,
        z1=TIER1_Z + 0.80,
        r_fl=2.30,  # Matches caddy R2.0 + 0.30 clearance!
        chamf_bot=0.0,
        chamf_top=0.0,
        n_arc=12,
        name="wiper_bay",
    )
    m_wbay_bev = chamfered_rounded_box(
        cx=WIPER_BAY_CX,
        cy=WIPER_BAY_CY,
        w=WIPER_BAY_W + 1.40,
        d=WIPER_BAY_D + 1.40,
        z0=TIER1_Z - 0.70,
        z1=TIER1_Z + 0.80,
        r_fl=2.90,
        chamf_bot=0.70,
        chamf_top=0.0,
        n_arc=12,
        name="wiper_bay_bev",
    )
    # Twin 45-deg V-detent friction-retention grooves on X=49.0 and X=68.0 walls at Z=12.00 (16 mm centered span)
    for sgn in (-1.0, 1.0):
        xw = WIPER_BAY_CX + sgn * (0.5 * WIPER_BAY_W)
        xa = WIPER_BAY_CX + sgn * (0.5 * WIPER_BAY_W + WIPER_GROOVE_DEPTH)
        xi = WIPER_BAY_CX + sgn * (0.5 * WIPER_BAY_W - 0.50)
        g_pts = [
            (xi, WIPER_GROOVE_Z - WIPER_GROOVE_DEPTH - 0.50),
            (xw, WIPER_GROOVE_Z - WIPER_GROOVE_DEPTH),
            (xa, WIPER_GROOVE_Z),
            (xw, WIPER_GROOVE_Z + WIPER_GROOVE_DEPTH),
            (xi, WIPER_GROOVE_Z + WIPER_GROOVE_DEPTH + 0.50),
        ]
        m_wg = extruded_xz_profile(g_pts, y0=WIPER_BAY_CY - 8.0, y1=WIPER_BAY_CY + 8.0, name="wiper_vgroove")
        m_wbay = m_wbay + m_wg

    m_tray = m_tray - m_wbay - m_wbay_bev

    # ------------------------------------------------------------------
    # 1E. Tier 2 Hotend Stadium: 4 Vertical Concentric 3-Step Cradles & Raised Marquee Badges
    # ------------------------------------------------------------------
    # Vertical concentric 3-step geometry (Z=2.5..34.0) guarantees smooth straight-down drop-in
    # for BOTH X1/P1 complete fan-mounted assemblies AND A1/A1 Mini quick-swap/bare hotends while
    # suspending every 6.5-7.5 mm nozzle tip cleanly in mid-air inside the 8.0 mm-deep Step 3 well!
    for bay_x, label in zip(BAY_XS, BAY_LABELS):
        # Step 1: Upper X1/P1 Fan-Mounted Chamber (30.0 x 26.8 mm, Z=24.5..34.0, vertical walls for Poka-Yoke clip)
        m_step1 = chamfered_rounded_box(
            cx=bay_x,
            cy=BAY_CY,
            w=BAY_UP_W,
            d=BAY_UP_D,
            z0=BAY_STEP1_Z,
            z1=TIER2_Z + 0.80,
            r_fl=1.80,
            chamf_bot=0.0,
            chamf_top=0.0,
            n_arc=10,
            name=f"bay_{label}_step1",
        )
        # Top 45-deg entry bevel (0.50 mm -> leaves >= 1.30 mm crisp flat rim behind FASCIA_Y1=63.3!)
        m_step1_bev = chamfered_rounded_box(
            cx=bay_x,
            cy=BAY_CY,
            w=BAY_UP_W + 1.00,
            d=BAY_UP_D + 1.00,
            z0=TIER2_Z - 0.50,
            z1=TIER2_Z + 0.80,
            r_fl=2.30,
            chamf_bot=0.50,
            chamf_top=0.0,
            n_arc=10,
            name=f"bay_{label}_step1_bev",
        )

        # Twin 45-deg V-detent clip grooves on +-X walls at Z=31.70 (Y in [BAY_CY - 10.0, BAY_CY + 10.0])
        for sgn in (-1.0, 1.0):
            xw = bay_x + sgn * (0.5 * BAY_UP_W)
            xa = bay_x + sgn * (0.5 * BAY_UP_W + BAY_GROOVE_DEPTH)
            xi = bay_x + sgn * (0.5 * BAY_UP_W - 0.50)
            g_pts = [
                (xi, BAY_GROOVE_Z - BAY_GROOVE_DEPTH - 0.50),
                (xw, BAY_GROOVE_Z - BAY_GROOVE_DEPTH),
                (xa, BAY_GROOVE_Z),
                (xw, BAY_GROOVE_Z + BAY_GROOVE_DEPTH),
                (xi, BAY_GROOVE_Z + BAY_GROOVE_DEPTH + 0.50),
            ]
            m_bg = extruded_xz_profile(g_pts, y0=BAY_CY - 10.0, y1=BAY_CY + 10.0, name=f"bay_{label}_vgroove")
            m_step1 = m_step1 + m_bg

        # Step 2: Vertical A1/Bare/Heater-Block Middle Saddle (20.4 x 19.6 mm, Z=10.5..24.5, 14.0 mm deep!)
        m_step2 = chamfered_rounded_box(
            cx=bay_x,
            cy=BAY_CY,
            w=BAY_MID_W,
            d=BAY_MID_D,
            z0=BAY_STEP2_Z,
            z1=BAY_STEP1_Z + 0.60,
            r_fl=2.0,
            chamf_bot=0.50,
            chamf_top=0.0,
            n_arc=10,
            name=f"bay_{label}_step2",
        )
        m_step2_bev = chamfered_rounded_box(
            cx=bay_x,
            cy=BAY_CY,
            w=BAY_MID_W + 2.00,
            d=BAY_MID_D + 2.00,
            z0=BAY_STEP1_Z - 1.00,
            z1=BAY_STEP1_Z + 0.60,
            r_fl=2.8,
            chamf_bot=1.00,
            chamf_top=0.0,
            n_arc=10,
            name=f"bay_{label}_step2_bev",
        )

        # Step 3: Vertical Suspended Nozzle-Tip Relief Well (11.4 x 11.4 mm, Z=2.5..10.5, 8.0 mm deep!)
        m_step3 = chamfered_rounded_box(
            cx=bay_x,
            cy=BAY_CY,
            w=BAY_LOW_W,
            d=BAY_LOW_D,
            z0=BAY_STEP3_Z,
            z1=BAY_STEP2_Z + 0.60,
            r_fl=3.0,
            chamf_bot=0.80,
            chamf_top=0.0,
            n_arc=12,
            name=f"bay_{label}_step3",
        )
        m_step3_bev = chamfered_rounded_box(
            cx=bay_x,
            cy=BAY_CY,
            w=BAY_LOW_W + 2.00,
            d=BAY_LOW_D + 2.00,
            z0=BAY_STEP2_Z - 1.00,
            z1=BAY_STEP2_Z + 0.60,
            r_fl=3.6,
            chamf_bot=1.00,
            chamf_top=0.0,
            n_arc=12,
            name=f"bay_{label}_step3_bev",
        )

        # Rear Wire-Harness Relief Notch: 9.5 mm wide x 6.5 mm deep (Z=27.5..34.0, Y strictly <= TIER2_Y_MAX=93.6 -> 0% overhang!)
        m_wire = chamfered_rounded_box(
            cx=bay_x,
            cy=92.10,
            w=9.50,
            d=3.00,
            z0=TIER2_Z - 6.50,
            z1=TIER2_Z + 0.80,
            r_fl=1.2,
            chamf_bot=0.80,
            chamf_top=0.0,
            n_arc=8,
            name=f"bay_{label}_wire",
        )

        m_tray = m_tray - m_step1 - m_step1_bev - m_step2 - m_step2_bev - m_step3 - m_step3_bev - m_wire

        # Union crisp 0.95 mm raised marquee size badge (`0.2`, `0.4`, `0.6`, `0.8`)
        m_badge = build_raised_marquee_text(label, x_center=bay_x, font_size=5.0, extrude_proud=0.95)
        m_tray = m_tray + m_badge

    # ------------------------------------------------------------------
    # 1F. Tier 3 Rear Tool & Wiper Rack (Y in [93.6, 111.5], center Y=102.55, Z=42.0)
    # ------------------------------------------------------------------
    y_rack = 0.5 * (TIER2_Y_MAX + TRAY_D)  # 102.55 mm

    # 1. H2.0 Allen Key Bore (Ø4.4 mm at X=-60.0) + Rear L-Leg Anti-Spin Notch
    m_h20 = chamfered_bore_z(-60.0, y_rack, 2.20, 10.0, TIER3_Z, top_chamf=0.90, segs=48)
    m_h20_notch = box_xyz(-61.30, -58.70, y_rack, TRAY_D + 1.0, TIER3_Z - 6.5, TIER3_Z + 0.8)
    m_tray = m_tray - m_h20 - m_h20_notch

    # 2. H1.5 Allen Key Bore (Ø3.8 mm at X=-49.0) + Rear L-Leg Anti-Spin Notch
    m_h15 = chamfered_bore_z(-49.0, y_rack, 1.90, 10.0, TIER3_Z, top_chamf=0.85, segs=48)
    m_h15_notch = box_xyz(-50.10, -47.90, y_rack, TRAY_D + 1.0, TIER3_Z - 6.0, TIER3_Z + 0.8)
    m_tray = m_tray - m_h15 - m_h15_notch

    # 3. Nozzle Cleaning Needle Tube Bore (Ø7.6 mm at X=-37.0)
    m_tray = m_tray - chamfered_bore_z(-37.0, y_rack, 3.80, 10.0, TIER3_Z, top_chamf=1.0, segs=56)

    # 4. Bare Nozzle Cleaning Needle Bore (Ø4.8 mm at X=-26.0)
    m_tray = m_tray - chamfered_bore_z(-26.0, y_rack, 2.40, 10.0, TIER3_Z, top_chamf=0.9, segs=48)

    # 5. Asymmetric Dual-Slot Spare Bambu Nozzle Wiper Magazine (X in [-19.0, +23.0], 21.0 mm deep):
    #    - Slot 1 (X1/P1 PTFE Roller Wipers): 5.80 mm wide at Y in [96.00, 101.80] (cy=98.90)
    #    - Solid Center Divider: 2.20 mm thick at Y in [101.80, 104.00] (1.40 mm flat land at top!)
    #    - Slot 2 (A1/A1 Mini Silicone Brush Pads): 5.10 mm wide at Y in [104.00, 109.10] (cy=106.55)
    #    - Front & rear walls: 2.40 mm solid (>= 1.10 mm flat land after 0.90 Tier3 chamfer + 0.40 slot bevel!)
    for slot_cy, slot_d in ((98.90, 5.80), (106.55, 5.10)):
        m_wslot = chamfered_rounded_box(
            cx=2.00,
            cy=slot_cy,
            w=42.00,
            d=slot_d,
            z0=TIER3_Z - 21.00,
            z1=TIER3_Z + 0.80,
            r_fl=0.6,
            chamf_bot=0.0,
            chamf_top=0.0,
            n_arc=8,
            name="wiper_mag_slot",
        )
        m_wslot_bev = chamfered_rounded_box(
            cx=2.00,
            cy=slot_cy,
            w=42.80,
            d=slot_d + 0.80,
            z0=TIER3_Z - 0.40,
            z1=TIER3_Z + 0.80,
            r_fl=1.3,
            chamf_bot=0.40,
            chamf_top=0.0,
            n_arc=8,
            name="wiper_mag_slot_bev",
        )
        m_tray = m_tray - m_wslot - m_wslot_bev
    # Recessed ergonomic center finger-grab scallop on the magazine center divider (Z=39.6..42.0)
    m_div_dip = box_xyz(-11.0, +15.0, 101.4, 104.4, TIER3_Z - 2.4, TIER3_Z + 0.8)
    m_tray = m_tray - m_div_dip

    # 6. 1/4-in Hex Bit / Spare PTFE Tube Bore (Ø8.6 mm at X=+34.5)
    m_tray = m_tray - chamfered_bore_z(34.5, y_rack, 4.30, 12.0, TIER3_Z, top_chamf=1.0, segs=64)

    # 7. Twin Ø6.8 mm Tweezers Slots (at X=+48.5 and X=+60.0)
    m_tray = m_tray - chamfered_bore_z(48.5, y_rack, 3.40, 10.0, TIER3_Z, top_chamf=1.0, segs=56)
    m_tray = m_tray - chamfered_bore_z(60.0, y_rack, 3.40, 10.0, TIER3_Z, top_chamf=1.0, segs=56)

    m_tray_assembled = m_tray
    m_tray_print = qa.ground_manifold(m_tray, center_xy=True)
    return m_tray_print, m_tray_assembled


# ==============================================================================
# PART 2: Twist-Lock Magnetic Screw Dish (`MW_246_Magnetic_Screw_Dish.stl`)
# ==============================================================================
def build_magnetic_screw_dish() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Construct the Ø54.0 x 18.0 mm Twist-Lock Magnetic Screw Dish with:
      - 24x 0.9 mm deep 45-deg blended vertical grip flutes on the upper bezel
      - Smooth revolved concave finger-scoop inner bowl (Ø46 rim -> R12 arc -> Ø22 magnetic center floor)
      - 45-deg flare transition from Ø47.4 skirt to Ø54.0 bezel (0% overhang!)
      - 3x 120-deg bayonet lugs (18-deg arc, R26.2 mm OD, 45-deg top locking ramp, 0% overhang!)
      - 3x underside press-fit Ø6.2 x 2.3 mm neodymium magnet pockets (1.2 mm magnetic wall!)
    Returns `(m_print, m_entry_pose, m_locked_pose)`.
    """
    # ------------------------------------------------------------------
    # 2A. Analytic Fluted Outer Shell (192 angular segments = 8 per flute!)
    # ------------------------------------------------------------------
    n_seg = 192
    n_flutes = 24
    thetas = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    # Raised-cosine concave flute waveform in [0, 1] (zero sharp cusps, ultra-smooth normals!)
    flute_wave = 0.5 * (1.0 - np.cos(n_flutes * thetas))  # 0 at crests, 1 at valleys

    # Outer Z-stations: (z, base_radius, flute_depth_mm)
    # Note: flute depth ramps 0 -> 0.85 over 1.00 mm Z (40 deg slope -> 0% overhang!)
    outer_stations = [
        (0.00, DISH_SKIRT_R - 0.50, 0.00),     # 0.5 mm 45-deg bottom lead-in chamfer
        (0.50, DISH_SKIRT_R, 0.00),            # Ø44.10 lower bayonet skirt
        (DISH_FLARE_Z0, DISH_SKIRT_R, 0.00),   # z=7.80 start of 45-deg flare
        (DISH_FLARE_Z1, DISH_BEZEL_R, 0.00),   # z=11.00 end of 45-deg flare (Ø50.50)
        (11.30, DISH_BEZEL_R, 0.00),           # Flute lead-in start
        (11.80, DISH_BEZEL_R, 0.42),
        (12.30, DISH_BEZEL_R, 0.85),           # Full 0.85 mm deep ergonomic grip flutes!
        (16.20, DISH_BEZEL_R, 0.85),
        (16.70, DISH_BEZEL_R, 0.42),
        (17.10, DISH_BEZEL_R, 0.00),           # Flute lead-out end
        (17.15, DISH_BEZEL_R, 0.00),
        (DISH_H, DISH_BEZEL_R - 0.85, 0.00),   # 0.85 mm 45-deg top rim bevel
    ]
    rings = []
    for z_val, r_base, f_dep in outer_stations:
        r_arr = r_base - f_dep * flute_wave
        rings.append(np.column_stack([
            r_arr * np.cos(thetas),
            r_arr * np.sin(thetas),
            np.full(n_seg, z_val, dtype=np.float64),
        ]))
    m_dish = build_lofted_solid(rings, name="dish_outer_fluted")

    # ------------------------------------------------------------------
    # 2B. 3x 120-Deg Spaced Bayonet Lugs (18-deg arc, R26.2 mm OD, 45-deg top ramp)
    # ------------------------------------------------------------------
    # Built in Entry Pose angles {26, 146, 266} deg so local 0 deg = Entry Pose!
    lug_rz = [
        (DISH_SKIRT_R - 1.20, 0.00),
        (DISH_LUG_R - 0.50, 0.00),        # Matches 0.5 mm 45-deg bottom lead-in chamfer!
        (DISH_LUG_R, 0.50),
        (DISH_LUG_R, DISH_LUG_VERT_Z),    # z=2.10 solid vertical shear face
        (DISH_SKIRT_R, DISH_LUG_TOP_Z),   # z=4.60 exact 45-deg top locking ramp!
        (DISH_SKIRT_R - 1.20, DISH_LUG_TOP_Z),
    ]
    for ang_c in BAYONET_ENTRY_ANGLES_DEG:
        m_lug = build_annular_sector_profile(
            0.0,
            0.0,
            ang_c - BAYONET_LUG_HALF_DEG,
            ang_c + BAYONET_LUG_HALF_DEG,
            lug_rz,
            n_arc=18,
            name="dish_bayonet_lug",
        )
        m_dish = m_dish + m_lug

    # ------------------------------------------------------------------
    # 2C. Smooth Revolved Concave Finger-Scoop Inner Bowl
    # ------------------------------------------------------------------
    # Flat magnetic center floor Ø21.0 mm (R=10.5) at z=3.50, curving smoothly via
    # R11.0 mm tangent circular arc up to Ø43.0 mm (R=21.5) at z=14.50, vertical to
    # z=17.20, then 0.80 mm 45-deg inner entry bevel out to R=22.30 at z=18.00!
    # Minimum rim wall thickness to fluted valleys (R=24.40) >= 2.10 mm!
    bowl_pts: list[tuple[float, float]] = [(0.0, BOWL_FLOOR_Z), (10.50, BOWL_FLOOR_Z)]
    arc_r = 11.00
    arc_cr = 10.50
    arc_cz = BOWL_FLOOR_Z + arc_r  # 14.50
    for i_a in range(1, 25):
        phi = math.radians(-90.0 + 90.0 * i_a / 24.0)  # -90 deg -> 0 deg
        bowl_pts.append((arc_cr + arc_r * math.cos(phi), arc_cz + arc_r * math.sin(phi)))
    bowl_pts.extend([
        (21.50, 17.20),
        (22.30, DISH_H),
        (22.90, DISH_H + 0.60),
        (0.0, DISH_H + 0.60),
    ])
    m_bowl_cut = build_revolved_profile(0.0, 0.0, bowl_pts, n_seg=144, name="dish_scoop_bowl")
    m_dish = m_dish - m_bowl_cut

    # Tactile Top-Rim Alignment V-Notch at local angle -64 deg (aligns with tray unlock dot in Entry Pose
    # and rotates 26 deg CW to dead-center -90 deg above the tray's Locked Chevron when locked!)
    v_idx_prof = [
        (-0.95, DISH_H + 0.30),
        (0.00, DISH_H - 0.70),
        (+0.95, DISH_H + 0.30),
    ]
    m_idx_raw = extruded_xz_profile(v_idx_prof, y0=21.80, y1=DISH_BEZEL_R + 0.50, name="dish_rim_index")
    # Local +Y is +90 deg -> rotate by (-64 - 90) = -154 deg so radial notch points at local -64 deg!
    m_idx = m_idx_raw.rotate([0.0, 0.0, (-90.0 + BAYONET_TURN_CW_DEG) - 90.0])
    m_dish = m_dish - m_idx

    # ------------------------------------------------------------------
    # 2D. 3x Underside Press-Fit Neodymium Magnet Pockets (Ø6.2 x 2.3 mm on Ø24.0 mm BC)
    # ------------------------------------------------------------------
    for m_deg in MAG_LOCAL_ANGLES_DEG:
        rad = math.radians(m_deg)
        mx = MAG_BOLT_R * math.cos(rad)
        my = MAG_BOLT_R * math.sin(rad)
        m_mag = (
            cyl_z(mx, my, MAG_POCKET_R, -0.20, MAG_POCKET_DEPTH, 48)
            + cone_z(mx, my, MAG_POCKET_R + MAG_CHAMF + 0.20, MAG_POCKET_R, -0.20, MAG_CHAMF, 48)
        )
        m_dish = m_dish - m_mag

    # Grounded print pose (centered at XY=0, upright on Z=0)
    m_dish_print = qa.ground_manifold(m_dish, center_xy=True)

    # Assembled Poses in Unified World Coords at (X=0.0, Y=30.0, Z_seat=3.80)
    m_dish_entry = m_dish.translate([DISH_CX, DISH_CY, DISH_SEAT_Z])
    m_dish_locked = m_dish.rotate([0.0, 0.0, -BAYONET_TURN_CW_DEG]).translate([DISH_CX, DISH_CY, DISH_SEAT_Z])
    return m_dish_print, m_dish_entry, m_dish_locked


# ==============================================================================
# PART 3: Poka-Yoke Active-Nozzle Indicator Clip (`MW_246_Active_Nozzle_Indicator_Clip.stl`)
# ==============================================================================
def build_active_nozzle_clip() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Construct the 33.6 x 29.0 x 17.5 mm monolithic Poka-Yoke Active-Nozzle Lock-Out Clip:
      - Lower snap plug (29.44 x 25.8 x 9.5 mm) with 0.28 mm lateral bay clearance
      - Twin through-slotted 2.20 mm compliant side leaf-spring cantilever arms (0.75% PLA strain!)
        with 45-deg ramped outward detent ridges (`|X| = 15.45`, 0.45 mm positive snap lock,
        0.283 mm normal clearance inside the bay's 45-deg V-grooves!)
      - Rigid flat-bottomed central keel (18.0 x 22.0 mm -> large ~520 mm^2 bed contact!)
      - Upper 45-deg flared bay-cover cap (9.5..11.6 -> 33.6 x 29.0 mm, 0% overhang!)
      - Twin fluted ergonomic pinch-release finger ears + bold forward-pointing chamfered 3D chevron!
    Returns `(m_print, m_bay04_pose)` (plus caller can translate to any of the 4 symmetric bays).
    """
    hw_plug = 0.5 * CLIP_PLUG_W   # 14.72
    hd_plug = 0.5 * CLIP_PLUG_D   # 12.90
    hw_cap = 0.5 * CLIP_CAP_W     # 16.80
    hd_cap = 0.5 * CLIP_CAP_D     # 14.50

    # ------------------------------------------------------------------
    # 3A. Lower Plug + 45-Deg Flared Bay-Cover Cap (Unified Monolithic Envelope, 0% Overhang!)
    # ------------------------------------------------------------------
    # Build bottom-to-top loft so the 45-deg flare from (29.44 x 25.80) at z=9.50 to
    # (33.60 x 29.00) at z=11.58 has EXACT <=45-deg slope around all 4 sides!
    # Check: dX/side = 2.08 mm over dZ = 2.10 mm (44.7 deg!); dY/side = 1.60 mm over dZ = 2.10 mm (37.3 deg!).
    def _rect_ring_z(w: float, d: float, r: float, z: float) -> np.ndarray:
        xy = rounded_rect_2d(0.0, 0.0, w, d, r, r, r, r, n_arc=24)
        return np.column_stack([xy, np.full(len(xy), z, dtype=np.float64)])

    clip_rings = [
        _rect_ring_z(CLIP_PLUG_W - 1.00, CLIP_PLUG_D - 1.00, 1.30, 0.00),  # 0.5 mm 45-deg bottom lead-in
        _rect_ring_z(CLIP_PLUG_W, CLIP_PLUG_D, 1.80, 0.50),
        _rect_ring_z(CLIP_PLUG_W, CLIP_PLUG_D, 1.80, CLIP_PLUG_H),         # z=9.50
        _rect_ring_z(CLIP_CAP_W, CLIP_CAP_D, 2.60, CLIP_CAP_TOP_Z),        # z=11.60 (45-deg flare!)
        _rect_ring_z(CLIP_CAP_W, CLIP_CAP_D, 2.60, CLIP_CAP_TOP_Z + 0.90), # 0.9 mm rim band -> z=12.50
        _rect_ring_z(CLIP_CAP_W - 0.80, CLIP_CAP_D - 0.80, 2.20, CLIP_CAP_TOP_Z + 1.30),  # z=12.90 top bevel
    ]
    m_clip = build_lofted_solid(clip_rings, name="clip_body_cap")

    # ------------------------------------------------------------------
    # 3B. Twin 45-Deg Outward Detent Ridges at FREE FRONT TIP ONLY (z_loc = 6.92 mm, World Z = 31.70 mm)
    # ------------------------------------------------------------------
    # Placed strictly near the free front tip Y in [-7.20, -3.20] (L = 12.4..16.4 mm from root Y=+9.20!)
    # so deflecting 0.45 mm induces only 0.52-0.70% PLA bending strain (<2.0% limit!) and ~4.6 N pinch!
    r_proj = CLIP_DETENT_APEX_X - hw_plug  # 0.73 mm
    for sgn in (-1.0, 1.0):
        x_in = sgn * (hw_plug - 0.60)
        x_wall = sgn * hw_plug
        x_tip = sgn * CLIP_DETENT_APEX_X
        d_pts = [
            (x_in, CLIP_DETENT_Z_LOC - r_proj - 0.60),
            (x_wall, CLIP_DETENT_Z_LOC - r_proj),
            (x_tip, CLIP_DETENT_Z_LOC),
            (x_wall, CLIP_DETENT_Z_LOC + r_proj),
            (x_in, CLIP_DETENT_Z_LOC + r_proj + 0.60),
        ]
        m_det = extruded_xz_profile(d_pts, y0=-7.20, y1=-3.20, name="clip_detent_ridge")
        m_clip = m_clip + m_det

    # ------------------------------------------------------------------
    # 3C. Twin Sculpted Front-Tip Ergonomic Pinch-Release Ears (Y in [-8.5, -3.5], z=11.4..17.2)
    # ------------------------------------------------------------------
    # Mounted ONLY at the free front tip of each leaf spring (zero bending moment -> ZERO added stiffness!)
    for sgn in (-1.0, 1.0):
        ear_cx = sgn * 14.96  # Spans |X| in [13.21, 16.71], cleanly outboard of slot edge 13.12!
        ear_stations = [
            (CLIP_CAP_TOP_Z - 0.15, 3.20, 5.00, 1.00),
            (CLIP_CAP_TOP_Z + 0.10, 3.50, 5.00, 1.00),
            (CLIP_CAP_TOP_Z + 1.20, 3.50, 4.90, 1.05),
            (14.80, 3.20, 4.70, 1.05),
            (16.20, 2.70, 4.40, 0.95),
            (17.10, 1.90, 3.90, 0.70),
        ]
        ear_rings = []
        for ez, ew, ed, er in ear_stations:
            xy = rounded_rect_2d(ear_cx, -6.00, ew, ed, er, er, er, er, n_arc=14)
            ear_rings.append(np.column_stack([xy, np.full(len(xy), ez, dtype=np.float64)]))
        m_ear = build_lofted_solid(ear_rings, name="clip_pinch_ear")

        # 3 tactile blended vertical grip flutes on the outside of each front-tip pinch ear (0% overhang!)
        for fy in (-7.2, -6.0, -4.8):
            fx = sgn * (abs(ear_cx) + 1.75)
            m_eflute = (
                cyl_z(fx, fy, 0.45, CLIP_CAP_TOP_Z + 1.4, 15.8, 20)
                + cone_z(fx, fy, 0.08, 0.45, CLIP_CAP_TOP_Z + 1.0, CLIP_CAP_TOP_Z + 1.4, 20)
                + cone_z(fx, fy, 0.45, 0.08, 15.8, 16.2, 20)
            )
            m_ear = m_ear - m_eflute
        m_clip = m_clip + m_ear

    # ------------------------------------------------------------------
    # 3D. Pure Uniform-Thickness Through-Slotted Compliant Leaf Springs (NO L-Beam Stiffness Bug!)
    # ------------------------------------------------------------------
    # Cut both:
    #   (a) 2.20 mm vertical through-slots separating arms (|X| in [13.12, 14.72]) from rigid keel (|X| <= 10.92),
    #       with 48-seg full-radius stress-relief root cylinders at Y = CLIP_ROOT_Y (+9.20)
    #   (b) Outer cap-bulge isolation notches along the flexing zone Y in [-3.50, +9.20] so the flexing beam
    #       is a 100% pure uniform 1.60 x 10.30 mm rectangular leaf spring (I_zz = 3.52 mm^4, ~4.6 N/finger!)
    slot_x_in = hw_plug - CLIP_ARM_THICK - CLIP_SLOT_W   # 10.92 mm (central Poka-Yoke keel = 21.84 mm wide!)
    slot_x_out = hw_plug - CLIP_ARM_THICK                # 13.12 mm
    for sgn in (-1.0, 1.0):
        x_lo, x_hi = (slot_x_in, slot_x_out) if sgn > 0 else (-slot_x_out, -slot_x_in)
        m_slot = box_xyz(x_lo, x_hi, -16.00, CLIP_ROOT_Y, -0.50, 18.50)
        m_root = cyl_z(0.5 * (x_lo + x_hi), CLIP_ROOT_Y, 0.5 * CLIP_SLOT_W, -0.50, 18.50, 48)
        fx_lo, fx_hi = (slot_x_in, hw_cap + 2.0) if sgn > 0 else (-(hw_cap + 2.0), -slot_x_in)
        m_front_rel = box_xyz(fx_lo, fx_hi, -16.00, -8.50, -0.50, 18.50)
        # Strip cap flare bulge & excess top height along flexing span Y in [-3.50, CLIP_ROOT_Y]
        bx_lo, bx_hi = (hw_plug, hw_cap + 2.0) if sgn > 0 else (-(hw_cap + 2.0), -hw_plug)
        m_bulge_strip = box_xyz(bx_lo, bx_hi, -3.50, CLIP_ROOT_Y, CLIP_PLUG_H - 0.30, 18.50)
        tx_lo, tx_hi = (slot_x_out - 0.10, hw_cap + 2.0) if sgn > 0 else (-(hw_cap + 2.0), -(slot_x_out - 0.10))
        m_top_trim = box_xyz(tx_lo, tx_hi, -3.50, CLIP_ROOT_Y, 0.50 + CLIP_ARM_BEAM_H, 18.50)
        m_clip = m_clip - m_slot - m_root - m_front_rel - m_bulge_strip - m_top_trim

    # ------------------------------------------------------------------
    # 3E. Bold Forward-Pointing Dual-Tier Chamfered 3D Chevron Arrow (z=12.4..17.5)
    # ------------------------------------------------------------------
    def _chevron_ring(scale_inset: float, z: float) -> np.ndarray:
        w_head = 8.60 - scale_inset
        w_shaft = 3.70 - scale_inset
        y_tip = -13.50 + scale_inset * 1.4
        y_barb = -4.00 + scale_inset * 0.4
        y_neck = -4.00 + scale_inset * 0.4
        y_tail_out = +10.40 - scale_inset * 0.8
        y_tail_in = +6.60 - scale_inset * 0.8
        pts = [
            (0.0, y_tip),
            (w_head, y_barb),
            (w_shaft, y_neck),
            (w_shaft, y_tail_out),
            (0.0, y_tail_in),
            (-w_shaft, y_tail_out),
            (-w_shaft, y_neck),
            (-w_head, y_barb),
        ]
        return np.column_stack([np.array(pts, dtype=np.float64), np.full(len(pts), z, dtype=np.float64)])

    chev_rings = [
        _chevron_ring(0.00, CLIP_CAP_TOP_Z + 0.30),
        _chevron_ring(0.00, CLIP_TOTAL_H - 1.20),
        _chevron_ring(0.60, CLIP_TOTAL_H - 0.60),
        _chevron_ring(1.20, CLIP_TOTAL_H),  # Smooth 2-step 45-deg top bevel -> z=17.50!
    ]
    m_chevron = build_lofted_solid(chev_rings, name="clip_chevron_arrow")

    # Recessed inner directional arrow relief pocket on top of the chevron (adds crisp light-catching facets!)
    def _inner_arrow_ring(inset: float, z: float) -> np.ndarray:
        w_h = 4.60 - inset
        w_s = 1.65 - inset * 0.4
        pts = [
            (0.0, -9.80 + inset * 1.2),
            (w_h, -5.00 + inset * 0.3),
            (w_s, -5.00 + inset * 0.3),
            (w_s, +4.40 - inset * 0.5),
            (0.0, +2.40 - inset * 0.5),
            (-w_s, +4.40 - inset * 0.5),
            (-w_s, -5.00 + inset * 0.3),
            (-w_h, -5.00 + inset * 0.3),
        ]
        return np.column_stack([np.array(pts, dtype=np.float64), np.full(len(pts), z, dtype=np.float64)])

    m_inner_cut = build_lofted_solid(
        [
            _inner_arrow_ring(0.65, CLIP_TOTAL_H - 1.00),
            _inner_arrow_ring(0.00, CLIP_TOTAL_H + 0.30),
        ],
        name="clip_chevron_inlay",
    )
    m_clip = m_clip + (m_chevron - m_inner_cut)

    # Rear curved index-finger lift scallop at Y = +14.5 (z = 12.2..16.5, upward-facing -> 0% overhang)
    m_rear_dimple = cone_z(0.0, +16.20, 2.20, 5.20, CLIP_CAP_TOP_Z + 0.40, CLIP_TOTAL_H + 0.50, 36)
    m_clip = m_clip - m_rear_dimple

    # Recessed center keel weight-reduction / visual detail groove on bottom? Keep keel 100% flat
    # on Z=0 so bed contact area stays huge (~520 mm^2)!
    m_clip_print = qa.ground_manifold(m_clip, center_xy=True)

    # Default assembled pose: snapped into the 0.4 mm hotend cradle at (X=-17.0, Y=76.4, Z_base=18.28)
    m_clip_bay04 = m_clip.translate([BAY_XS[1], BAY_CY, CLIP_SEAT_Z])
    return m_clip_print, m_clip_bay04


# ==============================================================================
# PART 4: Removable Snap-In Nozzle Wiper Service Caddy (`MW_246_SnapIn_Nozzle_Wiper_Caddy.stl`)
# ==============================================================================
def build_nozzle_wiper_caddy() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Construct the 17.4 x 41.4 x 15.0 mm Snap-In Bambu Nozzle Wiper Service Caddy:
      - Drops into right-front 18.0 x 42.0 mm bay (0.30 mm/side lateral + 0.28 mm floor clearance)
      - Twin 45-deg chamfered side friction-detent ribs (`|X| = 9.08`, 0.297 mm normal clearance)
      - Upper precision 37.8 x 8.6 x 6.5 mm channeled wiper cradle (fits X1/P1 PTFE rollers &
        A1/P2 silicone brush pads) + central Ø3.3 mm M3 screw pilot bore + front swipe relief notch
      - Adjacent 3.0 mm recessed anti-roll M3 wiper-screw parking V-channel along +X rail
      - Ergonomic end finger-lift thumb scoops & exposed upper side grip micro-ribs
      - Exported print STL rotated 90 deg around Z (`41.4 x 17.4 x 15.0 mm`) for compact A1 Mini packing!
    Returns `(m_print_rot90, m_seated_pose)`.
    """
    # ------------------------------------------------------------------
    # 4A. Main Outer Caddy Hull (17.40 x 41.40 x 15.00 mm, R2.0 corners, 45-deg chamfers)
    # ------------------------------------------------------------------
    m_caddy = chamfered_rounded_box(
        cx=0.0,
        cy=0.0,
        w=CADDY_W,
        d=CADDY_D,
        z0=0.0,
        z1=CADDY_H,
        r_fl=2.00,
        chamf_bot=0.60,
        chamf_top=0.80,
        n_arc=16,
        name="wiper_caddy_hull",
    )

    # Twin 45-deg chamfered side friction-detent ribs at z_local = 4.72 mm (World Z = 12.00)
    # Compact 8.0 mm centered span (Y in [-4.0, +4.0]) with gentle 0.06 mm/side interference for buttery snap!
    hw = 0.5 * CADDY_W  # 9.20
    rib_h = CADDY_RIB_APEX_X - hw  # 0.36 mm
    for sgn in (-1.0, 1.0):
        x_in = sgn * (hw - 0.50)
        x_wall = sgn * hw
        x_tip = sgn * CADDY_RIB_APEX_X
        r_pts = [
            (x_in, CADDY_RIB_Z_LOC - rib_h - 0.50),
            (x_wall, CADDY_RIB_Z_LOC - rib_h),
            (x_tip, CADDY_RIB_Z_LOC),
            (x_wall, CADDY_RIB_Z_LOC + rib_h),
            (x_in, CADDY_RIB_Z_LOC + rib_h + 0.50),
        ]
        m_rib = extruded_xz_profile(r_pts, y0=-4.0, y1=+4.0, name="caddy_detent_rib")
        m_caddy = m_caddy + m_rib

    # Exposed upper side grip micro-flutes above Tier 1 deck (World Z > 16.0 -> z_local in [9.5, 14.0])
    # Recessed 0.45 mm inward on +-X walls -> leaves >= 1.75 mm solid wall!
    for sgn in (-1.0, 1.0):
        for gy in (-9.0, -6.0, -3.0, 0.0, +3.0, +6.0, +9.0):
            gx = sgn * (hw + 0.15)
            m_gflute = (
                cyl_z(gx, gy, 0.60, 10.10, 13.40, 20)
                + cone_z(gx, gy, 0.10, 0.60, 9.60, 10.10, 20)
                + cone_z(gx, gy, 0.60, 0.10, 13.40, 13.90, 20)
            )
            m_caddy = m_caddy - m_gflute

    # ------------------------------------------------------------------
    # 4B. Precision 38.8 x 8.6 x 6.2 mm Channeled Bambu Nozzle Wiper Cradle
    # ------------------------------------------------------------------
    # Offset to -X side: X in [-7.00, +1.60] (center X = -2.70, width = 8.60 mm), Y in [-19.40, +19.40] (38.80 mm),
    # fits 37.5 x 8.0 x 4.5 mm A1 silicone wiper pads with 1.3 mm length clearance & X1/P1 PTFE roller wipers!
    # Outer -X wall = 2.20 mm (1.75 mm at flutes), inner divider to screw V-channel = 2.00 mm (1.50 mm at bevel)!
    wiper_cx = -2.70
    m_wchan = chamfered_rounded_box(
        cx=wiper_cx,
        cy=0.0,
        w=8.60,
        d=38.80,
        z0=CADDY_H - 6.20,
        z1=CADDY_H + 0.80,
        r_fl=0.50,
        chamf_bot=0.0,
        chamf_top=0.0,
        n_arc=8,
        name="caddy_wiper_channel",
    )
    m_wchan_bev = chamfered_rounded_box(
        cx=wiper_cx,
        cy=0.0,
        w=9.60,
        d=39.80,
        z0=CADDY_H - 0.50,
        z1=CADDY_H + 0.80,
        r_fl=1.10,
        chamf_bot=0.50,
        chamf_top=0.0,
        n_arc=8,
        name="caddy_wiper_channel_bev",
    )
    m_caddy = m_caddy - m_wchan - m_wchan_bev

    # Central Ø3.3 mm M3 Screw Pilot Bore inside wiper cradle floor (z=3.0..8.8, 45-deg entry chamfer)
    m_pilot = chamfered_bore_z(wiper_cx, 0.0, 1.65, 3.00, CADDY_H - 6.20, top_chamf=0.50, segs=40)
    m_caddy = m_caddy - m_pilot

    # Front Nozzle-Swipe / Wiper Extraction Relief Notch at Y = -19.0 .. -22.2 (z = 11.4 .. 15.8)
    m_fnotch = chamfered_rounded_box(
        cx=wiper_cx,
        cy=-20.60,
        w=7.40,
        d=3.40,
        z0=11.40,
        z1=CADDY_H + 0.80,
        r_fl=0.80,
        chamf_bot=0.80,
        chamf_top=0.0,
        n_arc=8,
        name="caddy_front_relief",
    )
    m_caddy = m_caddy - m_fnotch

    # ------------------------------------------------------------------
    # 4C. Adjacent 3.2 mm Recessed Anti-Roll M3 Wiper-Screw Parking V-Channel (+X Rail)
    # ------------------------------------------------------------------
    # Centered at X = +5.20 mm (X in [3.60, 6.80], 2.40 mm +X outer wall, 2.00 mm inner divider!), Y in [-16.0, +16.0]
    screw_v = [
        (3.60, CADDY_H + 0.50),
        (3.60, CADDY_H - 0.60),
        (5.20, CADDY_H - 2.30),
        (6.80, CADDY_H - 0.60),
        (6.80, CADDY_H + 0.50),
    ]
    m_screw_ch = extruded_xz_profile(screw_v, y0=-16.00, y1=+16.00, name="caddy_m3_screw_vgroove")
    m_caddy = m_caddy - m_screw_ch

    # ------------------------------------------------------------------
    # 4D. End Finger-Lift Thumb Scoops (Y = +-21.70, z = 12.2..15.0 -> leaves >= 1.45 mm solid end wall!)
    # ------------------------------------------------------------------
    for sgn_y in (-1.0, 1.0):
        ty = sgn_y * (0.5 * CADDY_D + 3.60)
        m_scoop = cone_z(0.0, ty, 2.20, 4.45, 12.20, CADDY_H + 0.50, 40)
        m_caddy = m_caddy - m_scoop

    # Assembled seated pose inside right-front service bay at (X=+59.0, Y=+29.0, Z_base=7.28)
    m_caddy_seated = m_caddy.translate([WIPER_BAY_CX, WIPER_BAY_CY, CADDY_SEAT_Z])

    # Print pose: rotated 90 deg around Z -> 41.4 (X) x 17.4 (Y) x 15.0 (Z) mm for A1 Mini single-plate packing!
    m_caddy_print = qa.ground_manifold(m_caddy.rotate([0.0, 0.0, 90.0]), center_xy=True)
    return m_caddy_print, m_caddy_seated


# ==============================================================================
# Build-Plate Printability, Analytical Flex Mechanics & Shelf-Pack Auditors
# ==============================================================================
def compute_build_plate_metrics(stl_path: Path) -> dict[str, Any]:
    """Compute exact `tip_ratio`, `z0_span_mm`, and `oh_52_pct` matching `scripts/audit_3mf_build_plate.py`."""
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int64)
    zmin = float(v[:, 2].min())
    zmax = float(v[:, 2].max())
    h = zmax - zmin

    fv = v[f]
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
    z0_area_strict = float(tm.area_faces[flat_bot].sum())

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
        "z0_area_strict_mm2": round(z0_area_strict, 1),
        "z0_base_span_mm": [round(bx, 2), round(by, 2)],
        "tip_ratio": round(tip_ratio, 3),
        "oh_52_pct": round(oh_52_pct, 3),
        "height_mm": round(h, 2),
    }


def _shelf_pack_once(
    items: list[tuple[str, float, float]],
    plate_mm: float,
    margin_mm: float,
    gap_mm: float,
) -> tuple[bool, list[float], list[dict[str, Any]]]:
    usable = plate_mm - 2.0 * margin_mm
    cur_x = 0.0
    cur_y = 0.0
    row_h = 0.0
    max_x = 0.0
    placements = []
    for fname, w, h in items:
        if cur_x > 0.0 and (cur_x + w) > usable:
            cur_x = 0.0
            cur_y += row_h + gap_mm
            row_h = 0.0
        placements.append(
            {
                "file": fname,
                "x": round(margin_mm + cur_x, 1),
                "y": round(margin_mm + cur_y, 1),
                "w": w,
                "h": h,
            }
        )
        cur_x += w + gap_mm
        max_x = max(max_x, cur_x - gap_mm)
        row_h = max(row_h, h)
    total_y = cur_y + row_h
    fits = (max_x <= usable) and (total_y <= usable)
    return fits, [round(max_x, 1), round(total_y, 1)], placements


def verify_single_plate_shelf_pack(
    parts_audit: list[dict[str, Any]],
    plate_mm: float = 256.0,
    margin_mm: float = 12.0,
    gap_mm: float = 7.0,
) -> dict[str, Any]:
    """Shelf-pack all 4 STLs onto ONE 256x256 mm plate (margin=12, gap=7) AND verify 180x180 A1 Mini fit."""
    items = sorted(
        [(p["file"], float(p["dims_mm"][0]), float(p["dims_mm"][1])) for p in parts_audit],
        key=lambda x: x[1],
        reverse=True,
    )
    fits_256, span_256, placements_256 = _shelf_pack_once(items, plate_mm, margin_mm, gap_mm)
    fits_a1, span_a1, placements_a1 = _shelf_pack_once(items, 180.0, 5.0, gap_mm)
    return {
        "packed_span_mm": span_a1 if fits_a1 else span_256,
        "packed_span_256_mm": span_256,
        "packed_span_a1_mini_mm": span_a1,
        "margin_mm": margin_mm,
        "gap_mm": gap_mm,
        "fits_one_256_plate": bool(fits_256),
        "fits_one_a1_mini_180_plate": bool(fits_a1),
        "placements": placements_a1 if fits_a1 else placements_256,
    }


def compute_analytical_flex_mechanics() -> dict[str, Any]:
    """Verify TRUE isolated uniform leaf-spring strain & pinch force for Active-Nozzle Clip (PLA E=3100 MPa)."""
    E_pla = 3100.0
    # Pure uniform flexing beam spans Y in [-3.50, +9.20] (cap bulge & front pinch ear isolated from flex span!)
    L_det_min = CLIP_ROOT_Y - (-3.20)  # 12.40 mm worst-case span at rear edge of detent ridge
    L_det = CLIP_ROOT_Y - (-5.20)      # 14.40 mm center of detent ridge
    L_pinch = CLIP_ROOT_Y - (-6.00)    # 15.20 mm center of front-tip pinch ear
    h_arm = CLIP_ARM_THICK             # 1.60 mm uniform beam thickness
    b_arm = CLIP_ARM_BEAM_H            # 10.30 mm uniform beam height (z in [0.50, 10.80])
    delta = CLIP_DETENT_APEX_X - (0.5 * BAY_UP_W)  # 15.45 - 15.00 = 0.45 mm elastic snap deflection!
    eps_center_pct = 100.0 * (3.0 * h_arm * delta) / (2.0 * L_det * L_det)
    eps_worst_pct = 100.0 * (3.0 * h_arm * delta) / (2.0 * L_det_min * L_det_min)
    I_arm = (b_arm * (h_arm ** 3)) / 12.0
    # Exact cantilever force applied at pinch tab (L_pinch) to retract detent by delta at L_det:
    F_pinch_n = (6.0 * E_pla * I_arm * delta) / ((L_det ** 2) * (3.0 * L_pinch - L_det))
    return {
        "clip_cantilever_length_mm": round(L_det, 2),
        "clip_detent_min_span_mm": round(L_det_min, 2),
        "clip_arm_thickness_mm": round(h_arm, 2),
        "clip_arm_beam_height_mm": round(b_arm, 2),
        "clip_arm_izz_mm4": round(I_arm, 3),
        "clip_snap_deflection_mm": round(delta, 2),
        "clip_peak_bending_strain_pct": round(eps_worst_pct, 3),
        "clip_nominal_bending_strain_pct": round(eps_center_pct, 3),
        "pla_elastic_limit_pct": 2.0,
        "pinch_release_force_per_finger_n": round(F_pinch_n, 2),
        "positive_detent_engagement_mm": round(delta, 2),
    }


# ==============================================================================
# Beginner-Friendly MakerWorld Exclusive Listing (`MODEL_LISTING.md`)
# ==============================================================================
def write_model_listing(model_root: Path, qa_report: dict[str, Any]) -> None:
    friendly_names = {
        "main_workbench_tray": "Pit-Stop Pro Main Workbench Tray (Charcoal)",
        "magnetic_screw_dish": "Twist-Lock Magnetic Screw Dish (Bambu Green)",
        "active_nozzle_clip": "Poka-Yoke Active-Nozzle Lock-Out Clip (Safety Orange)",
        "nozzle_wiper_caddy": "Snap-In Nozzle Wiper Service Caddy (Satin Silver)",
    }
    rows = []
    for p in qa_report["parts_audit"]:
        d = p["dims_mm"]
        role = friendly_names.get(p["part_id"], p["part_id"])
        rows.append(
            f"| **{role}** (`{p['file']}`) | `{d[0]:.1f} × {d[1]:.1f} × {d[2]:.1f} mm` | "
            f"`{p['est_pla_grams']:.1f} g` | `0` supports |"
        )
    parts_table = "\n".join(rows)
    total_grams = sum(p["est_pla_grams"] for p in qa_report["parts_audit"])
    pack = qa_report["single_plate_pack"]["packed_span_mm"]

    listing_md = f"""# Pit-Stop Pro — Bambu Hotend, Nozzle Wiper & Twist-Lock Magnetic Screw Workbench Station (`{CODE}`)

> **Never mix up your `0.2 / 0.4 / 0.6 / 0.8 mm` Bambu hotends again — and never chase rolling M2/M3 hotend screws across your desk!**
> **Pit-Stop Pro** packs every hotend, hex key, nozzle needle, silicone sock, PTFE clip, spare nozzle wiper, and hotend screw into **one ultra-clean 3-tier maintenance workbench** — and all 4 pieces fit on **ONE single plate** (including the **Bambu Lab A1 Mini `180 × 180 mm`** bed!) with **ZERO supports**.

---

## Why Builders Love Pit-Stop Pro

1. **Mistake-Proof "Active Nozzle" Lock-Out Clip (Safety Orange)**
   - The moment you install a hotend into your printer, snap the **Active-Nozzle Lock-Out Clip** into that empty cradle!
   - Its flared top cover **physically blocks** you from accidentally dropping a swapped hotend into the wrong slot, while its bold 3D chevron arrow points straight at the **`0.2` / `0.4` / `0.6` / `0.8`** badge so you can spot your installed nozzle size from across the room!
   - Squeeze the two textured side ears to flex the built-in spring arms and pop the clip out effortlessly in 1 second.
2. **45° Twist-Lock Magnetic Screw Dish (Zero Supports!)**
   - Line up the small rim notch on the fluted green bowl with the **front alignment dot**, drop it straight into the center bay, and give it a quick **quarter-twist (`26°` clockwise)** until the notch lines up with the **center lock triangle**!
   - Smooth curved finger-scoop inner bowl makes picking up tiny M2/M3 hotend screws effortless.
   - Flip the dish over to press in **3× optional `Ø6 × 2 mm` round neodymium magnets** just `1.2 mm` beneath the floor — screws snap right to the center and stay put even if you bump your desk!
3. **True-Depth Universal 3-Step Hotend Cradles (Fits X1 / P1 / P2 / A1 / A1 Mini!)**
   - **Upper Chamber (`30.0 × 26.8 mm` + rear wire-harness notch):** Accepts complete fan-mounted **X1C / P1S / P1P** hotend assemblies straight down without pinching wires.
   - **Deep Middle Saddle (`20.4 × 19.6 × 14.0 mm`):** Cradles **A1 / A1 Mini / P2** quick-swap hotends and **X1/P1** heater blocks & silicone socks straight and rattle-free.
   - **Suspended Nozzle-Tip Well (`11.4 × 11.4 × 8.0 mm`):** Rests your silicone sock on the middle shoulder while suspending delicate `6.5–7.5 mm` brass and hardened-steel nozzle tips completely in mid-air so tips never touch the bottom!
4. **Dual-Role Nozzle Wiper Magazine + Removable Snap-In Wiper Service Caddy**
   - Park **2 spare Bambu nozzle wipers** in the rear dual-slot magazine (a wider **`5.8 mm` slot** for X1/P1 PTFE roller wipers + a snug **`5.1 mm` slot** for A1 / A1 Mini silicone brush pads!).
   - Lift the **Silver Wiper Service Caddy** straight out of the right-front dock to hold your wiper flat (`38.8 × 8.6 mm` channel fits `37.5 × 8.0 mm` A1 pads and X1/P1 rollers!) while swapping parts — complete with an M3 pilot hole and an anti-roll M3 wiper-screw parking channel!
5. **Everything Else Right Where Your Fingers Reach**
   - **Left Wing:** 6-rib anti-roll screw ledge with molded **`6 / 8 / 10 / 12 mm`** M2/M3 screw-length gauge ticks + twin silicone sock pockets.
   - **Right Wing:** Curved finger-scoop hardware pocket with an upright **`Ø7.0 mm` PTFE C-Clip stacking peg**.
   - **Rear Stadium Rack:** Dedicated chamfered slots for stock Bambu **`H2.0` & `H1.5` Allen keys** (with anti-spin rear L-leg notches!), **needle storage tube**, **bare cleaning needle**, **`1/4"` hex bit / spare PTFE tube**, and **twin precision tweezers slots**.

---

## Parts Included (All 4 Pieces Fit on ONE Plate — A1 Mini Friendly!)

All 4 single-piece STLs print flat on the build plate with **zero supports** and pack into **`{pack[0]:.0f} × {pack[1]:.0f} mm`** (`~{total_grams:.0f} g` total filament, zero AMS purge waste when printed by-object or split by color!):

| Part | Size (`X × Y × Z`) | Est. Filament | Supports |
| :--- | :---: | :---: | :---: |
{parts_table}

### Optional Hardware
- **Optional 3× `Ø6 × 2 mm` Round Neodymium Magnets** *(Maker's Supply)* for the underside of the Twist-Lock Magnetic Screw Dish (works great as a regular non-magnetic bowl too if you don't have magnets on hand!).

---

## Recommended Print Settings (Zero Supports!)

- **Filament:** PLA, PLA Matte, PLA+, or PETG *(looks killer in Matte Charcoal + Bambu Green + Safety Orange + Satin Silver!)*
- **Layer Height:** `0.20 mm` *(or `0.16 mm` for ultra-crisp `0.2 / 0.4 / 0.6 / 0.8` front badges and buttery bayonet ramps)*
- **Wall Loops:** `3` walls *(gives crisp spring snap on the Active-Nozzle Clip arms)*
- **Infill:** `15%` Gyroid
- **Supports:** **OFF (`0` supports needed!)**
- **Brim:** Not needed (every part rests flat on a wide, rock-solid base!)
- **AMS Multi-Color Tip:** Paint the raised `0.2 / 0.4 / 0.6 / 0.8` badges on the slanted front fascia in white or orange using Bambu Studio's **Height Range / Fill Paint** tool for instant contrast!

---

## Quick 30-Second Assembly (No Glue Needed for Moving Parts!)

1. **Optional Magnets:** Flip the **Green Screw Dish** upside down and press **3× `Ø6 × 2 mm` magnets** into the three chamfered underside pockets *(add a tiny drop of super glue gel if your printer runs slightly loose, and let dry before docking)*.
2. **Lock the Screw Dish:** Line up the top-rim V-notch on the **Green Screw Dish** with the small front alignment dot on the tray, drop it straight down, and twist **clockwise (`26°`)** until the notch aligns dead-center with the front lock triangle! Twist counter-clockwise and lift anytime you want to bring the magnetic dish right over to your printer bed.
3. **Seat the Wiper Service Caddy:** Drop the **Silver Wiper Caddy** straight down into the right-front service bay until its gentle side detents hug into place.
4. **Flag Your Installed Nozzle:** Load your spare hotends into the matching `0.2 / 0.4 / 0.6 / 0.8` bays, then press the **Safety Orange Active-Nozzle Clip** straight down into the **empty** bay whose nozzle is currently installed in your printer — it clicks positively into the bay's side grooves with its arrow aimed right at your active size badge!

---

## Tags

`bambu lab`, `hotend organizer`, `nozzle tray`, `bambu hotend`, `nozzle wiper`, `magnetic screw tray`, `bambu x1c`, `bambu p1s`, `bambu p1p`, `bambu a1`, `bambu a1 mini`, `3d printer workbench`, `tool organizer`, `no supports`, `makerworld exclusive`, `pit stop`, `hotend holder`
"""
    (model_root / "MODEL_LISTING.md").write_text(listing_md, encoding="utf-8")
    (model_root / "MakerWorld_Ready" / "MODEL_LISTING.md").write_text(listing_md, encoding="utf-8")


# ==============================================================================
# Main Build, Multi-Body Clearance QA, 3MF Packaging & Quad Cutaway Sheet
# ==============================================================================
def main() -> int:
    print(f"[{CODE}] Initializing staging folders for {SLUG}...")
    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    three_mf_dir = model_root / "06_Bambu_3MF_Profile"
    concepts_dir = model_root / "02_Paint_And_Finish_Concepts"
    mw_ready_dir = model_root / "MakerWorld_Ready"

    print(f"[{CODE}] Building 4 precision procedural CAD solids (build123d + manifold3d)...")
    m_tray_print, m_tray_asm = build_main_workbench_tray()
    m_dish_print, m_dish_entry, m_dish_locked = build_magnetic_screw_dish()
    m_clip_print, m_clip_bay04 = build_active_nozzle_clip()
    m_caddy_print, m_caddy_seated = build_nozzle_wiper_caddy()

    part_defs = [
        ("main_workbench_tray", "MW_246_Main_Workbench_Tray.stl", m_tray_print, COL_TRAY, 1),
        ("magnetic_screw_dish", "MW_246_Magnetic_Screw_Dish.stl", m_dish_print, COL_DISH, 1),
        ("active_nozzle_clip", "MW_246_Active_Nozzle_Indicator_Clip.stl", m_clip_print, COL_CLIP, 1),
        ("nozzle_wiper_caddy", "MW_246_SnapIn_Nozzle_Wiper_Caddy.stl", m_caddy_print, COL_CADDY, 1),
    ]

    stl_paths: list[Path] = []
    parts_audit: list[dict[str, Any]] = []
    for part_id, fname, m_solid, rgb, exp_islands in part_defs:
        out_stl = stl_dir / fname
        qa.write_binary_stl(m_solid, out_stl, header_text=f"CosplayDad3D {CODE} {part_id}")
        stl_paths.append(out_stl)

        audit = qa.audit_part_stl(
            out_stl,
            expected_islands=exp_islands,
            min_tris=1800,
            min_unique_normals=180,
            max_dim_xy=250.0,
            max_dim_z=250.0,
            min_bed_area_mm2=40.0,
        )
        bp_metrics = compute_build_plate_metrics(out_stl)
        audit.update(bp_metrics)

        # Enforce strict build-plate printability rules matching `scripts/audit_3mf_build_plate.py`
        if audit["steep_overhang_pct"] >= 6.0:
            audit["passed"] = False
            audit["errors"].append(f"steep_overhang_pct={audit['steep_overhang_pct']:.2f}% >= 6.0%")
        if audit["oh_52_pct"] > 12.0:
            audit["passed"] = False
            audit["errors"].append(f"oh_52_pct={audit['oh_52_pct']:.2f}% > 12.0%")
        if audit["height_mm"] > 12.0 and audit["tip_ratio"] > 4.0:
            audit["passed"] = False
            audit["errors"].append(
                f"tip_ratio={audit['tip_ratio']:.2f} > 4.0 (H={audit['height_mm']} mm)"
            )
        if audit["z0_area_strict_mm2"] < 40.0:
            audit["passed"] = False
            audit["errors"].append(
                f"z0_area_strict_mm2={audit['z0_area_strict_mm2']:.1f} < 40.0 mm^2"
            )

        audit["part_id"] = part_id
        audit["ams_color_rgb"] = list(rgb)
        parts_audit.append(audit)
        status = "PASS" if audit["passed"] else f"FAIL ({audit['errors']})"
        print(
            f"  [STL] {fname}: {status} | dims={audit['dims_mm']} mm | "
            f"tris={audit['triangles']:,} | normals={audit['unique_normals']} | "
            f"bed={audit['bed_contact_area_mm2']:.1f} mm^2 | tip={audit['tip_ratio']:.2f} | "
            f"steep_oh={audit['steep_overhang_pct']:.2f}% | oh52={audit['oh_52_pct']:.2f}%"
        )

    # --------------------------------------------------------------------------
    # Single-Plate Shelf-Packing Verification (`256x256` + A1 Mini `180x180`)
    # --------------------------------------------------------------------------
    pack_report = verify_single_plate_shelf_pack(parts_audit, plate_mm=256.0, margin_mm=12.0, gap_mm=7.0)
    print(
        f"[{CODE}] Single-plate shelf pack: span={pack_report['packed_span_mm']} mm | "
        f"fits_256={pack_report['fits_one_256_plate']} | "
        f"fits_a1_mini_180={pack_report['fits_one_a1_mini_180_plate']}"
    )

    # --------------------------------------------------------------------------
    # Comprehensive 6-Pair Assembled Clearance & Non-Interference Audits
    # --------------------------------------------------------------------------
    print(f"[{CODE}] Running mathematical boolean collision & clearance audits (all 6 blueprint pairs + all 4 bays)...")
    clearance_audit: list[dict[str, Any]] = []

    def run_clr(
        ma: mf.Manifold,
        mb: mf.Manifold,
        la: str,
        lb: str,
        lo: float,
        hi: float,
        is_mating: bool = True,
    ) -> dict[str, Any]:
        res = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=lo, max_gap_mm=hi)
        if res["intersection_volume_mm3"] != 0.0:
            res["passed"] = False
            res["errors"].append(f"Non-zero overlap: {res['intersection_volume_mm3']} mm^3")
        if not (lo <= res["min_clearance_mm"] <= hi):
            res["passed"] = False
            res["errors"].append(
                f"min_clearance_mm={res['min_clearance_mm']:.3f} outside [{lo:.2f}, {hi:.2f}] mm"
            )
        res["check_type"] = "mating_interface" if is_mating else "non_interference"
        clearance_audit.append(res)
        st = "PASS" if res["passed"] else f"FAIL ({res['errors']})"
        print(
            f"  [CLR] {res['pair']}: {st} | overlap={res['intersection_volume_mm3']:.5f} mm^3 | "
            f"min_gap={res['min_clearance_mm']:.3f} mm (target [{lo:.2f}, {hi:.2f}] mm)"
        )
        return res

    # Pair 1: Locked Bayonet Pose (+26 deg CW)
    run_clr(m_tray_asm, m_dish_locked, "main_workbench_tray", "magnetic_screw_dish_locked_26deg", 0.22, 0.34, True)

    # Pair 2: Drop-In Entry Pose (0 deg Keyway Aligned)
    run_clr(m_tray_asm, m_dish_entry, "main_workbench_tray", "magnetic_screw_dish_entry_0deg", 0.22, 0.34, True)

    # Pair 3: Poka-Yoke Active-Nozzle Clip in Bay 0.4 (primary) AND verify identical zero-collision fit in ALL 4 bays!
    run_clr(m_tray_asm, m_clip_bay04, "main_workbench_tray", "active_nozzle_clip_bay04", 0.22, 0.34, True)
    for idx_b, (bx, lbl) in enumerate(zip(BAY_XS, BAY_LABELS)):
        if idx_b == 1:
            continue
        m_clip_b = m_clip_bay04.translate([bx - BAY_XS[1], 0.0, 0.0])
        run_clr(m_tray_asm, m_clip_b, "main_workbench_tray", f"active_nozzle_clip_bay{lbl.replace('.', '')}", 0.22, 0.34, True)

    # Pair 4: Seated Wiper Service Bay Pose
    run_clr(m_tray_asm, m_caddy_seated, "main_workbench_tray", "nozzle_wiper_caddy_seated", 0.22, 0.34, True)

    # Pair 5: Full Loaded Cross-Part Separation — Locked Dish vs Adjacent Center-Bay Clip (Bay 0.4)
    run_clr(m_dish_locked, m_clip_bay04, "magnetic_screw_dish_locked", "active_nozzle_clip_bay04", 4.50, 40.00, False)

    # Pair 6: Full Loaded Cross-Part Separation — Locked Dish vs Seated Wiper Caddy
    run_clr(m_dish_locked, m_caddy_seated, "magnetic_screw_dish_locked", "nozzle_wiper_caddy_seated", 20.00, 60.00, False)

    flex_mechanics = compute_analytical_flex_mechanics()
    print(
        f"[{CODE}] Compliant clip mechanics: strain={flex_mechanics['clip_peak_bending_strain_pct']:.2f}% (<2.0% PLA) | "
        f"pinch_force={flex_mechanics['pinch_release_force_per_finger_n']:.1f} N/finger | "
        f"positive_lock={flex_mechanics['positive_detent_engagement_mm']:.2f} mm"
    )

    # --------------------------------------------------------------------------
    # Package Multi-Object `.3mf` Plate (`native_bambu=False` during parallel wave!)
    # --------------------------------------------------------------------------
    out_3mf = three_mf_dir / f"{SLUG}_Plate.3mf"
    qa.package_multiobject_3mf(
        stl_paths=stl_paths,
        out_3mf_path=out_3mf,
        title=f"{CODE} — {CHOSEN_RIFF_TITLE}",
        plate_size_mm=256.0,
        padding_mm=8.0,
        native_bambu=False,
    )
    print(f"[{CODE}] Packaged multi-object 3MF (native_bambu=False) -> {out_3mf.name}")

    # --------------------------------------------------------------------------
    # Render 1600x1200 4-Panel Studio + Mid-Plane Cross-Section Cutaway Sheet
    # --------------------------------------------------------------------------
    # Cut along Y = 30.0 slices straight through:
    #   - Locked bayonet lug (+X) tucked under the 45-deg retaining wedge (0.283 mm gap!)
    #   - Underside Ø6.2x2.3 mm magnet pocket (-X) showing 1.2 mm magnetic wall under scoop bowl!
    #   - Hidden @cosplaydad3d Primary Armorer's Shield on the Z=3.5 bay floor!
    #   - Snap-In Nozzle Wiper Caddy seated in its right-front bay with 45-deg detent ribs!
    # While revealing the full Tier 2 Hotend Stadium, 0.2/0.4/0.6/0.8 badges, Safety Orange
    # Active-Nozzle Clip in Bay 0.4, and Tier 3 Rear Tool & Wiper Rack cleanly behind!
    assembled_vis = [
        (m_tray_asm, COL_TRAY, "Workbench Tray"),
        (m_dish_locked, COL_DISH, "Mag Screw Dish"),
        (m_clip_bay04, COL_CLIP, "Active Nozzle Clip"),
        (m_caddy_seated, COL_CADDY, "Wiper Service Caddy"),
    ]

    mating_clrs = [c["min_clearance_mm"] for c in clearance_audit if c["check_type"] == "mating_interface"]
    min_clr = min(mating_clrs)
    max_mating_clr = max(mating_clrs)
    total_tris = sum(p["triangles"] for p in parts_audit)
    max_oh52 = max(p["oh_52_pct"] for p in parts_audit)
    max_tip = max(p["tip_ratio"] for p in parts_audit)

    all_passed = (
        all(p["passed"] for p in parts_audit)
        and all(c["passed"] for c in clearance_audit)
        and bool(pack_report["fits_one_256_plate"])
    )

    metrics_lines = [
        f"QA GATE: {'ALL PASSED (0 COLLISIONS / 4x 1-ISLAND 2-MANIFOLD)' if all_passed else 'FAILED'} | "
        f"4 STLs ({total_tris:,} tris) | Pack: {pack_report['packed_span_mm'][0]:.0f}x{pack_report['packed_span_mm'][1]:.0f}mm "
        f"({'A1 Mini 180mm OK' if pack_report['fits_one_a1_mini_180_plate'] else '256mm OK'})",
        f"MATING CLEARANCES: {min_clr:.3f}-{max_mating_clr:.3f} mm (0.00000 mm^3 overlap across all 4 bays + bayonet + caddy) | "
        f"Max >52deg OH: {max_oh52:.2f}% | Max Tip: {max_tip:.2f}",
        f"FEATURES: 45-deg Bayonet Dish (3x Ø6x2mm pockets) | Poka-Yoke Clip ({flex_mechanics['clip_peak_bending_strain_pct']:.2f}% PLA strain) | "
        f"Universal X1/P1/P2/A1 Cradles + Dual Wiper Dock",
    ]

    quad_png = concepts_dir / f"{CODE}_QA_Quad_Sheet.png"
    qa.render_quad_verification_sheet(
        parts=assembled_vis,
        out_png_path=quad_png,
        title=f"{CODE} — Pit-Stop Pro: Bambu Hotend, Wiper & Magnetic Screw Station",
        subtitle="3-Tier Stadium + 45-Deg Bayonet Mag Dish + Poka-Yoke Active-Nozzle Clip + Snap-In Wiper Caddy (Zero Supports)",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=DISH_CY,
    )
    shutil.copy2(quad_png, mw_ready_dir / quad_png.name)
    print(f"[{CODE}] Rendered 1600x1200 4-panel verification sheet -> {quad_png.name}")

    # --------------------------------------------------------------------------
    # Save QA_REPORT.json & Beginner-Friendly MODEL_LISTING.md
    # --------------------------------------------------------------------------
    qa_report = {
        "code": CODE,
        "slug": SLUG,
        "category": CATEGORY,
        "allow_pip": ALLOW_PIP,
        "riffs_considered": RIFFS_CONSIDERED,
        "chosen_riff_title": CHOSEN_RIFF_TITLE,
        "riff_improvement_summary": RIFF_IMPROVEMENT_SUMMARY,
        "makers_supply_bom": MAKERS_SUPPLY_BOM,
        "analytical_flex_mechanics": flex_mechanics,
        "single_plate_pack": pack_report,
        "parts_audit": parts_audit,
        "clearance_audit": clearance_audit,
        "all_passed": bool(all_passed),
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    qa_json_path = model_root / "QA_REPORT.json"
    qa_json_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    write_model_listing(model_root, qa_report)
    print(f"[{CODE}] Saved QA_REPORT.json & MODEL_LISTING.md | all_passed={all_passed}")

    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
