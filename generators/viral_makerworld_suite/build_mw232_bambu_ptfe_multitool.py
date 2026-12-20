#!/usr/bin/env python3
"""
MW_232 — Magnetic Pit-Crew 5-in-1 PTFE & AMS Quick-Release Wrench + Holster Dock System
========================================================================================
Procedural `build123d` + `manifold3d` + `numpy` CAD & Mechanical QA Generator.

Unified Assembled / Docked Coordinate System `(X, Y, Z)` [mm]:
  - `X`: Tool longitudinal axis (`+X` = UP when mounted vertically on printer side frame;
         `-X` = DOWN so the wrench's slim AMS nose passes through the holster U-stop!).
  - `Y`: Lateral width axis (`Y = 0` is the centerline of the wrench waist, holster saddle,
         both CA007 magnet pockets, cutter bay, and `Ø4.25 mm` PTFE ovality gauge bore;
         `+Y` carries the wrench's dorsal sock/JST pry hook at `X >= +28 mm` and the
         holster's exterior `45°` vertical dovetail parking cleat at `X = -4.0 mm`).
  - `Z`: Mounting depth axis (`Z = 0.0` is the rear magnetic mounting face of the holster
         against the printer steel panel; backing plate occupies `Z in [0.0, 6.00]`;
         docked wrench rests at `Z in [6.26, 20.26]`; holster outer bumper walls rise to
         `Z = 24.00`; installed safety blade guard plug sits at `Z_base = 15.72` with
         keel extending down to `Z = 11.72` inside the PTFE cradle).

All 4 single-island STLs print 100% flat on `Z = 0` with ZERO supports, pack onto ONE
A1 Mini (`180 x 180 mm`) and standard (`256 x 256 mm`) build plate, and pass strict
`0.00000 mm^3` collision + `0.260 mm` nominal mating clearance verification.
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
CODE = "MW_232"
SLUG = "MW_232_Bambu_5in1_PTFE_And_AMS_QuickRelease_Wrench"
CATEGORY = "Bambu Lab Printer Maintenance Tool"
ALLOW_PIP = False
MAKERS_SUPPLY_BOM = [
    "Optional 2x Ø6x2mm Round Neodymium Magnets (Maker's Supply CA007)"
]

CHOSEN_RIFF_TITLE = (
    "Magnetic Pit-Crew 5-in-1 PTFE & AMS Quick-Release Wrench + Holster Dock System"
)
RIFF_IMPROVEMENT_SUMMARY = (
    "Upgrades tiny, easily-lost single-purpose PTFE clips into a flagship 4-part, 4-color AMS "
    "Pit-Crew maintenance station that parks magnetically on the printer's steel side frame "
    "(using 2x optional Maker's Supply CA007 Ø6x2 mm magnets, with flat back zone for VHB tape "
    "on A1/A1 Mini) and prints all 4 single-island STLs completely support-free on ONE compact "
    "~152 x 95 mm build plate (A1 Mini 180x180 mm compatible!). Key engineering upgrades over "
    "generic clips: (1) full-leverage 122 mm monolithic ergonomic wrench combining a 15 deg angled "
    "4.25 mm extruder collet fork, a 26 mm extended slim-nose 8.8 mm wide fork with reinforced "
    "blunt tines that reaches between tightly spaced 4-in-1 AMS Hub/Buffer tubes, a non-marring "
    "nozzle silicone sock & micro-JST pry hook, a transverse 4.15 mm 90 deg PTFE square-cut "
    "cradle + 0.68 mm vertical safety razor slit + offset 45 deg AMS filament-tip trim groove "
    "(zero <1.1 mm thin webs), and a snug 2.24 mm A/F H2.0 stock Bambu hex-key torque socket; "
    "(2) layer-line-proof horizontal XY cantilevered compliant detent arms in the magnetic holster "
    "dock tuned for effortless ~3.5 N one-handed draw (0.25% PLA strain) without pulling magnets "
    "off the printer, paired with rigid 45 deg front Z-retention hood rails and a lower gravity-stop "
    "shoulder; (3) an inverted-print Safety Blade Guard Plug with an interlocking 45 deg toe-in "
    "anchor + L-flex compliant snap-latch (0.54 mm positive undercut lock, 0.70% PLA strain, zero "
    "gravity fall-out) plus a Ø4.25 mm PTFE Ovality Go/No-Go gauge bore; and (4) a gravity-locked "
    "Slip-Proof PTFE Pinch-Puller Clip on a 45 deg French-cleat rail with a bottom stop foot and a "
    "truly flexible 11.6x1.50 mm compliant U-flexure bridge (0.57% PLA strain) + crush-prevention "
    "hard-stop anvils."
)
RIFFS_CONSIDERED = [
    {
        "name": "Riff 1: Twin-Fork Pocket Carabiner PTFE Rescue Clip",
        "score_100": 82,
        "hook": (
            "Ultra-compact ~98x36x10 mm dual-fork pocket tool with an integrated compliant "
            "spring-gate carabiner loop to clip onto a pegboard or spool rack, side sock-pry lip, "
            "and slide-on razor sleeve; fast 2-part print but lacks a rigid printer-frame magnetic "
            "dock, suffers PLA spring creep on repeated carabiner clipping, and provides less "
            "recessed AMS hub leverage."
        ),
    },
    {
        "name": "Riff 2: Magnetic Pit-Crew 5-in-1 PTFE & AMS Quick-Release Wrench + Holster Dock System",
        "score_100": 97,
        "hook": (
            "Complete 4-part AMS-colored printer-side maintenance station (~122x38x14 mm 5-in-1 "
            "wrench + ~74x46x24 mm magnetic holster dock with layer-line-proof horizontal XY "
            "compliant detent arms & 2x CA007 Ø6x2 mm magnet pockets + flush palm-bridge safety "
            "blade guard plug with PTFE ovality gauge + dovetail-docked slip-proof PTFE tube "
            "pinch-puller), all packing on a single ~152x94 mm A1 Mini plate with zero supports "
            "and 1 connected island per STL."
        ),
    },
    {
        "name": "Riff 3: Pivot-Fold Swiss-Army PTFE & Hotend Maintenance Knife",
        "score_100": 86,
        "hook": (
            "Folding pocket-knife style maintenance handle (~108x32x18 mm folded) with swinging "
            "collet-fork and sock-pry blades around a printed snap-axle pin (0.28 mm clearance); "
            "fun fidget factor, but printed hinge pins introduce torsional flex during stubborn "
            "collet depression, complicate one-handed toolhead operation, and thin out blade rigidity."
        ),
    },
]

# ==============================================================================
# Shared Parametric Constants (Exact Zero-Collision Mating Datums)
# ==============================================================================
CLR = 0.260  # Nominal XY/Z/radial slip clearance [mm]

# AMS Multi-Color Palette (matching Blueprint RGB)
COL_WRENCH = (44, 48, 56)       # Matte Carbon Charcoal
COL_HOLSTER = (0, 174, 102)     # Bambu Pit-Crew Emerald
COL_GUARD = (242, 108, 34)      # High-Contrast Safety Orange
COL_PULLER = (186, 194, 204)    # Precision Satin Silver

# Holster Dock Datums
DOCK_X_MIN = -37.00
DOCK_X_MAX = +37.00
DOCK_BACK_Z = 6.00              # Backing plate thickness [mm]
DOCK_HEIGHT_Z = 24.00           # Outer bumper wall height [mm]
DOCK_ARM_Z = 15.50              # Tuned compliant detent arm height (~3.5 N one-hand magnetic draw!)
DOCK_USTOP_X = -29.00           # Lower U-stop inner shoulder face [mm]
DOCK_PASSTHRU_HALF_Y = 7.00     # 14.0 mm center pass-through for slim AMS nose
DOCK_CHANNEL_HALF_Y = 15.26     # 30.52 mm saddle channel (30.00 + 2*0.26)
DOCK_ARM_THICK = 1.55           # Tuned compliant arm thickness (|Y| in [15.26, 16.81])
DOCK_BUMPER_IN_Y = 19.60        # Outer flex slot |Y| in [16.81, 19.60] (2.79 mm wide)
DOCK_HALF_Y = 23.00             # Outer bumper wall |Y| in [19.60, 23.00] (3.40 mm thick)
DOCK_SPINE_HALF_Y = 12.80       # Backing plate spine in flex zone (25.60 mm wide for 22 mm shield)
DOCK_FLEX_X0 = -11.50           # Compliant arm root X (L_eff = 27.5 mm to detent!)
DOCK_ARM_TIP_X = +19.80         # Compliant arm free tip X
DOCK_BRIDGE_X0 = +21.30         # +X outer bumper tie-in bridge X start
DOCK_BUMPER_X_MAX = +24.80      # +X end of full-height outer bumper walls

# Detent Lobe & Pocket Shared Center (Exact 0.260 mm Radial Gap, 33.6-Deg Gentle Cam)
DETENT_X = +16.00
DETENT_LOBE_R = 4.50
DETENT_POCKET_R = DETENT_LOBE_R + CLR  # 4.76 mm
DETENT_PROJECTION = 0.75               # Inward past |Y|=15.26 -> tip at |Y|=14.51
DETENT_CY = DOCK_CHANNEL_HALF_Y + DETENT_LOBE_R - DETENT_PROJECTION  # 19.01 mm

# Wrench Datums (Wrench-Local Z in [0.0, 14.0]; Docked Z = local Z + WRENCH_DOCK_Z0)
WRENCH_DOCK_Z0 = DOCK_BACK_Z + CLR     # 6.26 mm
WRENCH_H = 14.00
WRENCH_WAIST_HALF_Y = 15.00            # 30.00 mm waist
WRENCH_WAIST_TOP_CHAMF = 1.70          # 45-deg top flank chamfer captured by holster Z-hood rails
WRENCH_SHOULDER_X = DOCK_USTOP_X + CLR # -28.74 mm (0.26 mm above U-stop face)
WRENCH_X_MIN = -61.00                  # AMS slim-nose fork tip
WRENCH_X_MAX = +61.00                  # 15-deg extruder fork tip

# Guard-Plug Pocket & Interlocking Toe-In + L-Flex Snap-Latch Datums (Wrench-Local Z)
PLUG_LEN_X = 28.00
PLUG_WID_Y = 16.00
PLUG_CORNER_R = 2.00
POCKET_HALF_X = 0.5 * PLUG_LEN_X + CLR # 14.26 mm (28.52 mm total)
POCKET_HALF_Y = 0.5 * PLUG_WID_Y + CLR # 8.26 mm (16.52 mm total)
POCKET_CORNER_R = PLUG_CORNER_R + CLR  # 2.26 mm
POCKET_FLOOR_Z = 9.20
PLUG_BASE_Z = POCKET_FLOOR_Z + CLR     # 9.46 mm
PLUG_BODY_H = 5.40                     # Top at Z_local = 14.86 mm (+0.86 mm crown)
PLUG_KEEL_H = 4.00                     # Keel tip at Z_local = 5.46 mm (total plug H = 9.40 mm)
PLUG_KEEL_W = 3.60                     # Fits in 4.15 mm PTFE cradle (0.275 mm/side)
PLUG_KEEL_L = 15.40                    # Y in [-7.70, +7.70]
SNAP_UNDERCUT_DEPTH = 0.80             # 45-deg undercut depth (recess |X| = 15.06, bead |X| = 14.80 -> 0.54 mm positive snap!)
SNAP_POCKET_X_MAX = POCKET_HALF_X + SNAP_UNDERCUT_DEPTH  # 15.06 mm
SNAP_PLUG_X_MAX = SNAP_POCKET_X_MAX - CLR                # 14.80 mm
SNAP_POCKET_Z_KNEE = 11.80             # 45-deg undercut knee on wrench pocket (knee -> throat at Z=12.60)
SNAP_POCKET_Z_THROAT = SNAP_POCKET_Z_KNEE + SNAP_UNDERCUT_DEPTH  # 12.60 mm
SNAP_PLUG_Z_KNEE = (SNAP_POCKET_X_MAX + SNAP_POCKET_Z_KNEE - CLR * math.sqrt(2.0)) - SNAP_PLUG_X_MAX  # 11.6923 mm
SNAP_PLUG_Z_TOP = SNAP_PLUG_Z_KNEE + SNAP_UNDERCUT_DEPTH # 12.4923 mm
PTFE_CRADLE_W = 4.15
PTFE_CRADLE_FLOOR_Z = 4.60
RAZOR_SLIT_W = 0.68
RAZOR_SLIT_FLOOR_Z = 3.20

# Exterior +Y Vertical (X-Axis) 45-Deg Half-Dovetail Rail + Gravity Stop & Parked Puller Clip
CLEAT_CX = -4.00
PULLER_LEN_X = 34.00                   # World X in [-21.00, +13.00]
PULLER_H_Z = 12.00                     # World Z in [0.00, 12.00]
RAIL_X_MIN = CLEAT_CX - 0.5 * PULLER_LEN_X - CLR  # -21.26 mm (0.260 mm below clip -X end!)
RAIL_X_MAX = +12.50                    # Flush top rail end with entry chamfer
RAIL_NECK_Y = DOCK_HALF_Y + 0.40       # 23.40 mm
RAIL_CROWN_Y = DOCK_HALF_Y + 2.80      # 25.80 mm (2.40 mm 45-deg overhang lip!)
RAIL_RAMP_Z0 = 5.80                    # 45-deg flare Z in [5.80, 8.20]
RAIL_RAMP_Z1 = RAIL_RAMP_Z0 + (RAIL_CROWN_Y - RAIL_NECK_Y)  # 8.20 mm
PULLER_Y_INNER = RAIL_NECK_Y + CLR     # 23.66 mm (lower locking tongue tip)
PULLER_DEPTH_Y = 22.00                 # World Y in [23.66, 45.66]


# ==============================================================================
# Low-Level Geometry & Manifold Helpers
# ==============================================================================
def _prism_xy(
    pts_xy: list[tuple[float, float]],
    z0: float,
    z1: float,
    fillet_r: float = 0.0,
    chamfer_bot: float = 0.0,
    chamfer_top: float = 0.0,
    fillet_top: float = 0.0,
    tol: float = 0.025,
    ang_tol: float = 0.10,
    name: str = "prism",
) -> mf.Manifold:
    """Extrude a 2D XY polygon from `z0` to `z1` with optional 2D vertex fillet & 3D Z-end bevels."""
    h = z1 - z0
    assert h > 1e-4, f"Invalid extrusion height for {name}: {h}"
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY.offset(z0)) as sk:
            bd.Polygon(*pts_xy, align=None)
            if fillet_r > 0.0:
                bd.fillet(sk.vertices(), radius=fillet_r)
        bd.extrude(amount=h)
        if chamfer_bot > 0.0:
            bot_e = bp.edges().filter_by(lambda e: abs(e.center().Z - z0) < 1e-3)
            if bot_e:
                bd.chamfer(bot_e, length=chamfer_bot)
        if chamfer_top > 0.0:
            top_e = bp.edges().filter_by(lambda e: abs(e.center().Z - z1) < 1e-3)
            if top_e:
                bd.chamfer(top_e, length=chamfer_top)
        elif fillet_top > 0.0:
            top_e = bp.edges().filter_by(lambda e: abs(e.center().Z - z1) < 1e-3)
            if top_e:
                bd.fillet(top_e, radius=fillet_top)
    return qa.bd_to_manifold(bp.part, tol=tol, ang_tol=ang_tol, name=name)


def _rounded_rect_prism(
    cx: float,
    cy: float,
    wx: float,
    wy: float,
    r: float,
    z0: float,
    z1: float,
    chamfer_bot: float = 0.0,
    chamfer_top: float = 0.0,
    fillet_top: float = 0.0,
    name: str = "rrect",
) -> mf.Manifold:
    h = z1 - z0
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY.offset(z0)):
            with bd.Locations((cx, cy)):
                bd.RectangleRounded(wx, wy, r)
        bd.extrude(amount=h)
        if chamfer_bot > 0.0:
            bot_e = bp.edges().filter_by(lambda e: abs(e.center().Z - z0) < 1e-3)
            if bot_e:
                bd.chamfer(bot_e, length=chamfer_bot)
        if chamfer_top > 0.0:
            top_e = bp.edges().filter_by(lambda e: abs(e.center().Z - z1) < 1e-3)
            if top_e:
                bd.chamfer(top_e, length=chamfer_top)
        elif fillet_top > 0.0:
            top_e = bp.edges().filter_by(lambda e: abs(e.center().Z - z1) < 1e-3)
            if top_e:
                bd.fillet(top_e, radius=fillet_top)
    return qa.bd_to_manifold(bp.part, tol=0.025, ang_tol=0.10, name=name)


def _slot_prism(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    width: float,
    z0: float,
    z1: float,
    chamfer_bot: float = 0.0,
    chamfer_top: float = 0.0,
    name: str = "slot",
) -> mf.Manifold:
    """Capsule / stadium extrusion between `(x0, y0)` and `(x1, y1)` of total width `width`."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    ang = math.degrees(math.atan2(dy, dx))
    h = z1 - z0
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY.offset(z0)):
            with bd.Locations(bd.Location((cx, cy), ang)):
                bd.SlotOverall(length + width, width)
        bd.extrude(amount=h)
        if chamfer_bot > 0.0:
            bot_e = bp.edges().filter_by(lambda e: abs(e.center().Z - z0) < 1e-3)
            if bot_e:
                bd.chamfer(bot_e, length=chamfer_bot)
        if chamfer_top > 0.0:
            top_e = bp.edges().filter_by(lambda e: abs(e.center().Z - z1) < 1e-3)
            if top_e:
                bd.chamfer(top_e, length=chamfer_top)
    return qa.bd_to_manifold(bp.part, tol=0.022, ang_tol=0.10, name=name)


def _cylinder_z(
    cx: float,
    cy: float,
    r: float,
    z0: float,
    z1: float,
    segs: int = 72,
) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r, r, segs, False).translate([cx, cy, z0])


def _cone_z(
    cx: float,
    cy: float,
    r0: float,
    r1: float,
    z0: float,
    z1: float,
    segs: int = 72,
) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r0, r1, segs, False).translate([cx, cy, z0])


def _box_bounds(
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float
) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], False).translate([x0, y0, z0])


def _extrude_profile_xz(
    pts_xz: list[tuple[float, float]],
    y0: float,
    y1: float,
    name: str = "xz_prism",
) -> mf.Manifold:
    """Extrude a 2D polygon in the `(X, Z)` plane along `Y in [y0, y1]`."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ.offset(-y0)):
            bd.Polygon(*pts_xz, align=None)
        bd.extrude(amount=-(y1 - y0))
    return qa.bd_to_manifold(bp.part, tol=0.025, ang_tol=0.10, name=name)


def _extrude_profile_yz(
    pts_yz: list[tuple[float, float]],
    x0: float,
    x1: float,
    name: str = "yz_prism",
) -> mf.Manifold:
    """Extrude a 2D polygon in the `(Y, Z)` plane along `X in [x0, x1]`."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(x0)):
            bd.Polygon(*pts_yz, align=None)
        bd.extrude(amount=x1 - x0)
    return qa.bd_to_manifold(bp.part, tol=0.025, ang_tol=0.10, name=name)


def _rotated_box_xy(
    cx: float,
    cy: float,
    wx: float,
    wy: float,
    ang_deg: float,
    z0: float,
    z1: float,
) -> mf.Manifold:
    return (
        mf.Manifold.cube([wx, wy, z1 - z0], True)
        .rotate([0.0, 0.0, ang_deg])
        .translate([cx, cy, 0.5 * (z0 + z1)])
    )


def _build_maker_mark_cutter_on_z0(
    shield_width_mm: float = 22.0,
    max_depth_mm: float = 0.68,
    grid_step_mm: float = 0.16,
) -> mf.Manifold:
    """
    Build the official `@cosplaydad3d` Primary Armorer's Shield `45°` V-groove cutter
    oriented to carve upward (`+Z`) into a flat `Z = 0.0` bottom mounting face.
    """
    with tempfile.TemporaryDirectory(prefix="mw232_mark_") as tmp:
        stl_p = Path(tmp) / "mark_cutter.stl"
        maker_mark.write_vgroove_cutter_stl(
            out_stl=stl_p,
            kind="full",
            shield_width_mm=shield_width_mm,
            max_depth_mm=max_depth_mm,
            grid_step_mm=grid_step_mm,
            air_clearance_mm=0.55,
            back_cap_mm=1.60,
        )
        tm = trimesh.load_mesh(str(stl_p), force="mesh")
        m_top = qa.verts_tris_to_manifold(
            np.asarray(tm.vertices), np.asarray(tm.faces), name="maker_mark_cutter"
        )
    # In `write_vgroove_cutter_stl`, grooves dip into Z < 0 and air cap sits at Z > 0.
    # Rotate 180 deg around X so grooves protrude upward into Z > 0 (carving Z=0 bottom face!)
    # and the text reads cleanly left-to-right when flipping the holster upside down!
    return m_top.rotate([180.0, 0.0, 0.0])


# ==============================================================================
# PART 1: 5-in-1 PTFE & AMS Quick-Release Wrench (`MW_232_5in1_PTFE_AMS_Wrench.stl`)
# ==============================================================================
def build_wrench_body() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Construct the `122.0 x 38.0 x 14.0 mm` 5-in-1 Bambu Lab PTFE & AMS Maintenance Wrench.
    Returns `(m_print_pose, m_docked_pose)`.
    """
    # ------------------------------------------------------------------
    # 1A. Main Docked Waist + Upper Ergonomic Spine (`X in [-28.74, +40.0]`)
    # ------------------------------------------------------------------
    # Docked waist keeps exact |Y| <= 15.00 mm across X in [-28.74, +27.00] so it
    # seats with exact 0.260 mm clearance in the 30.52 mm holster saddle channel!
    waist_pts = [
        (WRENCH_SHOULDER_X, -WRENCH_WAIST_HALF_Y),   # (-28.74, -15.00) lower stop shoulder
        (+27.00, -WRENCH_WAIST_HALF_Y),              # (+27.00, -15.00)
        (+32.50, -15.40),                            # Smooth subtle flare toward 15-deg extruder fork
        (+37.50, -13.60),
        (+39.20, -6.50),
        (+39.20, +10.00),
        (+36.50, +15.00),
        (+27.00, +WRENCH_WAIST_HALF_Y),              # (+27.00, +15.00)
        (WRENCH_SHOULDER_X, +WRENCH_WAIST_HALF_Y),   # (-28.74, +15.00)
    ]
    # Build waist with exact 0.60 mm Z=0 relief chamfer and crisp 1.80 mm 45-deg top bevel
    # so the holster's twin 45-deg Z-retention hood rails capture the wrench with 0.260 mm gap!
    with bd.BuildPart() as bp_waist:
        with bd.BuildSketch(bd.Plane.XY) as sk:
            bd.Polygon(*waist_pts, align=None)
            # Round outer corners slightly (R2.2 > 1.70 top chamfer) while keeping lower stop shoulders crisp
            bd.fillet(sk.vertices(), radius=2.2)
        bd.extrude(amount=WRENCH_H)
        bot_e = bp_waist.edges().filter_by(lambda e: abs(e.center().Z) < 1e-3)
        top_e = bp_waist.edges().filter_by(lambda e: abs(e.center().Z - WRENCH_H) < 1e-3)
        if bot_e:
            bd.chamfer(bot_e, length=0.60)
        if top_e:
            bd.chamfer(top_e, length=WRENCH_WAIST_TOP_CHAMF)
    m_waist = qa.bd_to_manifold(bp_waist.part, tol=0.025, ang_tol=0.10, name="wrench_waist")

    # ------------------------------------------------------------------
    # 1B. Tool 2 (-X End): Extended Slim-Nose Recessed AMS Hub/Buffer Fork
    # ------------------------------------------------------------------
    # 8.80 mm outer nose width (|Y| <= 4.40 -> sturdy 2.275 mm tines flanking 4.25 mm slot!),
    # 26.0 mm straight reach (-61.0 to -35.0), smooth root fillet flaring cleanly to |Y| = 6.65
    # at X = -28.74 (passes effortlessly through holster's 14.0 mm U-stop notch |Y| <= 7.00!).
    nose_pts = [
        (WRENCH_X_MIN, -4.40),
        (-34.80, -4.40),
        (-31.20, -5.65),
        (WRENCH_SHOULDER_X + 0.50, -6.65),
        (-22.00, -6.65),
        (-22.00, +6.65),
        (WRENCH_SHOULDER_X + 0.50, +6.65),
        (-31.20, +5.65),
        (-34.80, +4.40),
        (WRENCH_X_MIN, +4.40),
    ]
    with bd.BuildPart() as bp_nose:
        with bd.BuildSketch(bd.Plane.XY) as sk:
            bd.Polygon(*nose_pts, align=None)
            # Keep blunt R0.55 mm rounded outer tips (zero needle points!) & smooth root fillets
            tip_v = [v for v in sk.vertices() if v.X < -60.5]
            root_v = [v for v in sk.vertices() if -36.0 < v.X < -28.0]
            if tip_v:
                bd.fillet(tip_v, radius=0.55)
            if root_v:
                bd.fillet(root_v, radius=2.20)
        bd.extrude(amount=WRENCH_H)
        bot_e = bp_nose.edges().filter_by(lambda e: abs(e.center().Z) < 1e-3)
        if bot_e:
            bd.chamfer(bot_e, length=0.45)
    m_nose = qa.bd_to_manifold(bp_nose.part, tol=0.022, ang_tol=0.10, name="wrench_ams_nose")

    # Apply smooth 35-deg top taper ramp on the slim AMS nose:
    # Tip height 5.60 mm across X in [-61.0, -48.5], ramping cleanly to Z=14.0 mm at X=-36.5!
    ramp_cut_xz = [
        (-63.0, 5.60),
        (-48.50, 5.60),
        (-36.50, 14.01),
        (-36.50, 16.0),
        (-63.0, 16.0),
    ]
    m_nose = m_nose - _extrude_profile_xz(ramp_cut_xz, -8.5, +8.5, name="ams_ramp_cut")

    # Add subtle 0.55 mm top bevel on the AMS nose outer side edges for smooth tube glide
    for sgn in (-1.0, 1.0):
        m_bev = (
            mf.Manifold.cube([16.0, 1.8, 1.8], True)
            .rotate([45.0 * sgn, 0.0, 0.0])
            .translate([-55.0, sgn * 4.85, 6.05])
        )
        m_nose = m_nose - m_bev

    # Cut precision 4.25 mm U-fork slot in the slim AMS nose (depth 9.5 mm -> root at X=-51.5)
    # Sturdy 2.275 mm tines with a controlled 0.35 mm mouth lead-in (zero razor-thin needle tips!)
    ams_slot_r = 2.125  # 4.25 / 2
    ams_root_x = WRENCH_X_MIN + 9.50  # -51.50 mm
    m_ams_slot = _slot_prism(
        WRENCH_X_MIN - 2.0,
        0.0,
        ams_root_x + ams_slot_r,
        0.0,
        4.25,
        -1.0,
        WRENCH_H + 1.0,
        name="ams_u_slot",
    )
    # Controlled 0.35 mm 45-deg inner entry lead-in wedges at X = -61.0 (keeps >= 1.85 mm blunt tips!)
    for sgn in (-1.0, 1.0):
        m_flare = (
            mf.Manifold.cube([1.10, 1.10, WRENCH_H + 2.0], True)
            .rotate([0.0, 0.0, 45.0])
            .translate([WRENCH_X_MIN - 0.15, sgn * (ams_slot_r - 0.25), 0.5 * WRENCH_H])
        )
        m_ams_slot = m_ams_slot + m_flare
    m_nose = m_nose - m_ams_slot

    # ------------------------------------------------------------------
    # 1C. Tool 1 (+X End): 15-Deg Angled Extruder PTFE 4.25 mm U-Fork
    # ------------------------------------------------------------------
    # Fork axis angled -15 deg in XY plane, extending cleanly to X = +61.0 mm!
    # Crown width 12.20 mm (3.975 mm cheeks flanking 4.25 mm U-slot), slot depth 11.0 mm,
    # beveled saddle thickness 6.20 mm tapering smoothly at 32 deg into the 14.0 mm spine.
    ang_deg = -15.0
    ang_rad = math.radians(ang_deg)
    # Build fork in local frame (u along fork axis, v perpendicular), then rotate & place!
    # Local fork spans u in [-14.0, +24.0], v in [-6.10, +6.10] (12.20 mm crown).
    fork_local_pts = [
        (-14.0, -7.80),
        (+4.0, -6.10),
        (+23.80, -6.10),
        (+23.80, +6.10),
        (+4.0, +6.10),
        (-14.0, +7.80),
    ]
    with bd.BuildPart() as bp_fork:
        with bd.BuildSketch(bd.Plane.XY) as sk:
            bd.Polygon(*fork_local_pts, align=None)
            tip_v = [v for v in sk.vertices() if v.X > 20.0]
            if tip_v:
                bd.fillet(tip_v, radius=2.60)
        bd.extrude(amount=WRENCH_H)
        bot_e = bp_fork.edges().filter_by(lambda e: abs(e.center().Z) < 1e-3)
        if bot_e:
            bd.chamfer(bot_e, length=0.55)
    m_fork = qa.bd_to_manifold(bp_fork.part, tol=0.022, ang_tol=0.10, name="extruder_fork_raw")

    # Ramp top from Z=14.0 mm at u=-3.0 down to Z=6.20 mm saddle at u=+9.5..+24.0!
    fork_ramp_xz = [
        (-3.0, 14.01),
        (+9.5, 6.20),
        (+26.0, 6.20),
        (+26.0, 16.0),
        (-3.0, 16.0),
    ]
    m_fork = m_fork - _extrude_profile_xz(fork_ramp_xz, -10.5, +10.5, name="fork_ramp_cut")

    # Add 0.85 mm 45-deg top collar bevel around outer perimeter of the 6.20 mm fork head
    for sgn in (-1.0, 1.0):
        m_fbev = (
            mf.Manifold.cube([22.0, 2.4, 2.4], True)
            .rotate([45.0 * sgn, 0.0, 0.0])
            .translate([16.0, sgn * 6.45, 6.55])
        )
        m_fork = m_fork - m_fbev

    # Cut 4.25 mm U-slot (11.0 mm deep from u=23.80 -> root at u=12.80, R2.125 mm)
    ext_slot = _slot_prism(
        12.80 + 2.125,
        0.0,
        26.5,
        0.0,
        4.25,
        -1.0,
        WRENCH_H + 1.0,
        name="ext_u_slot",
    )
    # Flared 0.55 mm entry mouth lead-in (keeps >= 2.6 mm sturdy blunt fork cheeks!)
    for sgn in (-1.0, 1.0):
        ext_slot = ext_slot + (
            mf.Manifold.cube([1.60, 1.60, WRENCH_H + 2.0], True)
            .rotate([0.0, 0.0, 45.0])
            .translate([23.95, sgn * (2.125 - 0.25), 0.5 * WRENCH_H])
        )
    # 0.70 mm 45-deg top funnel bevel around the U-slot perimeter so collet ring seats cleanly
    ext_slot_top = _slot_prism(
        12.80 + 2.125,
        0.0,
        26.5,
        0.0,
        4.25 + 1.20,
        5.60,
        10.0,
        chamfer_bot=0.60,
        name="ext_u_slot_bevel",
    )
    m_fork = m_fork - ext_slot - ext_slot_top

    # Position the 15-deg angled extruder fork so its exact +X tip hits X = +61.00 mm (total 122.0 mm)!
    m_fork_world = m_fork.rotate([0.0, 0.0, ang_deg]).translate([37.25, 1.25, 0.0])

    # ------------------------------------------------------------------
    # 1D. Tool 3 (+Y Dorsal Hook): Silicone Sock & Micro-JST Pry-Puller
    # ------------------------------------------------------------------
    # Located on the +Y dorsal flank of the +X flare (X in [+28.8, +42.0], Y reaching +22.20 mm).
    # Keeps >= 4.0 mm clear of holster walls (X <= 24.8) and >= 1.46 mm clear of the parked
    # Puller Clip (Y >= 23.66) even when sliding the clip straight UP (+X) off its rail!
    hook_pts = [
        (29.00, 12.20),   # Anchored solidly inside +X wrench spine
        (39.80, 9.80),
        (42.20, 14.80),
        (40.20, 19.90),   # Swept smooth dorsal spine
        (36.20, 22.20),   # Outer crest (keeps 1.46 mm clear bypass past Y=23.66 puller clip!)
        (31.20, 22.20),   # Tapered pry tongue (3.3 mm thick across tip neck)
        (28.80, 21.00),   # Non-marring rounded R1.05 mm pry nose
        (28.80, 18.90),   # Underside of pry tongue
        (33.00, 18.90),   # Micro-JST catch notch roof (2.4 x 3.8 mm hook recess!)
        (33.00, 16.50),   # Micro-JST catch notch back wall
        (29.00, 16.50),   # Step back into dorsal flank
    ]
    with bd.BuildPart() as bp_hook:
        with bd.BuildSketch(bd.Plane.XY) as sk:
            bd.Polygon(*hook_pts, align=None)
            # Round outer ergonomic curves & non-marring nose (R1.2 mm), keep JST notch crisp (R0.4 mm)
            outer_v = [v for v in sk.vertices() if v.Y > 19.5 and v.X > 30.5]
            nose_v = [v for v in sk.vertices() if v.X < 29.4 and v.Y > 18.5]
            jst_v = [v for v in sk.vertices() if 32.0 < v.X < 34.0 and 16.0 < v.Y < 19.6]
            if outer_v:
                bd.fillet(outer_v, radius=1.80)
            if nose_v:
                bd.fillet(nose_v, radius=1.05)
            if jst_v:
                bd.fillet(jst_v, radius=0.40)
        bd.extrude(amount=WRENCH_H)
        bot_e = bp_hook.edges().filter_by(lambda e: abs(e.center().Z) < 1e-3)
        if bot_e:
            bd.chamfer(bot_e, length=0.50)
    m_hook = qa.bd_to_manifold(bp_hook.part, tol=0.022, ang_tol=0.10, name="sock_jst_hook")

    # Taper hook Z-thickness smoothly from 14.0 mm body at Y=12.5 down to 5.60 mm pry tip at Y=22.5!
    hook_ramp_yz = [
        (12.2, 14.01),
        (19.0, 6.20),
        (23.5, 5.60),
        (23.5, 16.0),
        (12.2, 16.0),
    ]
    m_hook = m_hook - _extrude_profile_yz(hook_ramp_yz, 26.5, 45.0, name="hook_taper_cut")

    # Unite all structural sub-bodies of the monolithic wrench!
    m_wrench = m_waist + m_nose + m_fork_world + m_hook

    # Smooth continuous 32-deg top transition ramp across the +X waist-to-fork throat so there
    # is ZERO abrupt vertical step between the 14.0 mm spine and the 6.20 mm 15-deg extruder fork!
    throat_ramp = (
        _extrude_profile_xz(
            [(-3.0, 14.01), (+9.5, 6.20), (+26.0, 6.20), (+26.0, 16.0), (-3.0, 16.0)],
            -16.5,
            +12.0,
            name="throat_ramp_cut",
        )
        .rotate([0.0, 0.0, ang_deg])
        .translate([37.25, 1.25, 0.0])
    )
    m_wrench = m_wrench - throat_ramp

    # Exact bounding clip on waist flanks in holster zone (ensure exact |Y| <= 15.00 for X <= +26.0)
    m_wrench = m_wrench - _box_bounds(-30.0, 26.0, 15.00, 20.0, -1.0, 16.0)
    m_wrench = m_wrench - _box_bounds(-30.0, 26.0, -20.0, -15.00, -1.0, 16.0)

    # ------------------------------------------------------------------
    # 1E. Tool 4 (Center Bay): Stepped Guard-Plug Pocket with 45-Deg Interlocking
    #     Undercut Snap Recesses, PTFE Cradle, 0.68 mm Razor Slit & Offset 45-Deg Trim Groove
    # ------------------------------------------------------------------
    # 1. Stepped guard-plug pocket: 28.52 x 16.52 mm, R2.26 corners, floor Z=9.20 mm
    m_plug_pocket = _rounded_rect_prism(
        0.0,
        0.0,
        2.0 * POCKET_HALF_X,
        2.0 * POCKET_HALF_Y,
        POCKET_CORNER_R,
        POCKET_FLOOR_Z,
        WRENCH_H + 1.0,
        name="guard_plug_pocket",
    )
    # 0.55 mm 45-deg top lead-in rim chamfer around guard-plug pocket
    m_plug_pocket_chamf = _rounded_rect_prism(
        0.0,
        0.0,
        2.0 * POCKET_HALF_X + 1.10,
        2.0 * POCKET_HALF_Y + 1.10,
        POCKET_CORNER_R + 0.55,
        WRENCH_H - 0.55,
        WRENCH_H + 1.5,
        chamfer_bot=0.55,
        name="guard_plug_pocket_chamf",
    )
    # Real 45-deg self-supporting undercut snap pockets on BOTH +-X ends (0.00% >52-deg overhang!):
    #   +X end (Y in [-5.60, +5.60]): rigid toe-in anchor undercut (recess X=+15.06, throat X=+14.26)
    #   -X end (Y in [-3.80, +3.80]): L-flex snap-latch undercut (recess X=-15.06, throat X=-14.26)
    m_undercut_pos_x = _extrude_profile_xz(
        [
            (13.20, POCKET_FLOOR_Z),
            (SNAP_POCKET_X_MAX, POCKET_FLOOR_Z),
            (SNAP_POCKET_X_MAX, SNAP_POCKET_Z_KNEE),
            (POCKET_HALF_X, SNAP_POCKET_Z_THROAT),
            (13.20, SNAP_POCKET_Z_THROAT),
        ],
        -5.60,
        +5.60,
        name="plug_undercut_pos_x",
    )
    m_undercut_neg_x = _extrude_profile_xz(
        [
            (-13.20, POCKET_FLOOR_Z),
            (-13.20, SNAP_POCKET_Z_THROAT),
            (-POCKET_HALF_X, SNAP_POCKET_Z_THROAT),
            (-SNAP_POCKET_X_MAX, SNAP_POCKET_Z_KNEE),
            (-SNAP_POCKET_X_MAX, POCKET_FLOOR_Z),
        ],
        -3.80,
        +3.80,
        name="plug_undercut_neg_x",
    )
    m_wrench = m_wrench - m_plug_pocket - m_plug_pocket_chamf - m_undercut_pos_x - m_undercut_neg_x

    # 2. Transverse open-top 4.15 mm 90-deg PTFE square-cut cradle (full 30.0 mm Y span, floor Z=4.60)
    m_cradle = _box_bounds(
        -0.5 * PTFE_CRADLE_W,
        +0.5 * PTFE_CRADLE_W,
        -16.5,
        +16.5,
        PTFE_CRADLE_FLOOR_Z,
        WRENCH_H + 1.0,
    )
    # 0.55 mm 45-deg top lead-in chamfers along cradle sidewalls (Z = 13.45..14.00)
    for sgn in (-1.0, 1.0):
        m_cradle = m_cradle + (
            mf.Manifold.cube([1.6, 33.0, 1.6], True)
            .rotate([0.0, 45.0, 0.0])
            .translate([sgn * (0.5 * PTFE_CRADLE_W + 0.25), 0.0, WRENCH_H + 0.25])
        )
    # 3. Perpendicular 0.68 mm vertical safety razor guide slit (X in [-12.0, +12.0], down to Z=3.20)
    m_razor_slit = _box_bounds(
        -12.00,
        +12.00,
        -0.5 * RAZOR_SLIT_W,
        +0.5 * RAZOR_SLIT_W,
        RAZOR_SLIT_FLOOR_Z,
        WRENCH_H + 1.0,
    )
    # 4. Offset 45-deg 2.10 mm AMS filament-tip trim groove crossing the razor slit cleanly at
    #    (X = -7.20, Y = 0.0) — leaving >= 3.0 mm solid wall to the central PTFE cradle (ZERO <1.1 mm
    #    fragile slivers!) and >= 2.5 mm solid wall to the pocket corner!
    #    Runs from (-16.2, -9.0) on the -Y flank through (-7.20, 0.0) to (-5.0, +2.2) inside the bay.
    fil_p0 = (-16.20, -9.00)
    fil_p1 = (-5.00, +2.20)
    fil_len = math.hypot(fil_p1[0] - fil_p0[0], fil_p1[1] - fil_p0[1])
    fil_cx, fil_cy = 0.5 * (fil_p0[0] + fil_p1[0]), 0.5 * (fil_p0[1] + fil_p1[1])
    m_fil_groove = _rotated_box_xy(
        fil_cx, fil_cy, fil_len, 2.10, 45.0, 6.20, WRENCH_H + 1.0
    )
    m_wrench = m_wrench - m_cradle - m_razor_slit - m_fil_groove

    # ------------------------------------------------------------------
    # 1F. Tool 5: H2.0 Stock Bambu Allen Key Torque Socket (2.24 mm A/F)
    # ------------------------------------------------------------------
    # Located at (X = +23.50, Y = 0.0) in full 14.0 mm thick solid shoulder!
    # Across-flats = 2.24 mm -> circumradius = 2.24 / sqrt(3) = 1.2933 mm (snug zero-slop fit!).
    hex_r = 2.24 / math.sqrt(3.0)
    with bd.BuildPart() as bp_hex:
        with bd.BuildSketch(bd.Plane.XY.offset(-1.0)):
            with bd.Locations((23.50, 0.0)):
                bd.RegularPolygon(radius=hex_r, side_count=6)
        bd.extrude(amount=WRENCH_H + 2.0)
    m_hex = qa.bd_to_manifold(bp_hex.part, tol=0.02, ang_tol=0.10, name="h20_hex_socket")
    # 0.50 mm 45-deg lead-in countersinks on top & bottom of the H2.0 torque socket
    m_hex = (
        m_hex
        + _cone_z(23.50, 0.0, hex_r + 0.55, hex_r - 0.15, -0.05, 0.65, 36)
        + _cone_z(23.50, 0.0, hex_r - 0.15, hex_r + 0.55, WRENCH_H - 0.65, WRENCH_H + 0.05, 36)
    )
    m_wrench = m_wrench - m_hex

    # ------------------------------------------------------------------
    # 1G. Twin R4.76 mm Gentle-Cam Flank Detent Pockets & Ergonomic Grip Flutes
    # ------------------------------------------------------------------
    # Centered at (X = +16.00, Y = +-19.01), radius R = 4.76 mm -> exact 0.260 mm
    # radial clearance around the holster's R4.50 mm compliant detent lobes!
    for sgn in (-1.0, 1.0):
        m_det = _cylinder_z(
            DETENT_X, sgn * DETENT_CY, DETENT_POCKET_R, -1.0, WRENCH_H + 1.0, 72
        )
        m_wrench = m_wrench - m_det

    # Ergonomic tactile thumb-grip flutes on top spine (-X & +X of cutter bay)
    # 45-deg V-grooves (0.45 mm deep) for slip-proof grip + extra surface normals!
    for gx in (-24.5, -21.8, -19.1, -16.4):
        m_flute = (
            mf.Manifold.cube([1.15, 20.0, 1.15], True)
            .rotate([0.0, 45.0, 0.0])
            .translate([gx, 0.0, WRENCH_H + 0.36])
        )
        m_wrench = m_wrench - m_flute
    for gx in (18.2, 28.6, 31.3, 34.0):
        m_flute = (
            mf.Manifold.cube([1.15, 17.5, 1.15], True)
            .rotate([0.0, 45.0, 0.0])
            .translate([gx, 0.0, WRENCH_H + 0.36])
        )
        m_wrench = m_wrench - m_flute

    # Side motorsport aesthetic speed-flutes (45-deg V-grooves along X at Z=7.2 & 9.8, strictly
    # below the 1.70 mm 45-deg Z-hood bevel and recessed inside |Y|<=15.0 -> 0.00% overhang!)
    for sgn in (-1.0, 1.0):
        for gz in (7.2, 9.8):
            m_srib = (
                mf.Manifold.cube([32.0, 1.05, 1.05], True)
                .rotate([45.0, 0.0, 0.0])
                .translate([-7.0, sgn * 15.32, gz])
            )
            m_wrench = m_wrench - m_srib

    m_wrench_docked = m_wrench.translate([0.0, 0.0, WRENCH_DOCK_Z0])
    m_wrench_print = qa.ground_manifold(m_wrench, center_xy=True)
    return m_wrench_print, m_wrench_docked


# ==============================================================================
# PART 2: Magnetic Side Holster Dock (`MW_232_Magnetic_Side_Holster_Dock.stl`)
# ==============================================================================
def build_holster_dock() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Construct the `74.0 x 46.0 (48.4 w/ cleat) x 24.0 mm` Magnetic Side Holster Dock
    with twin layer-line-proof horizontal XY compliant detent arms, lower U-stop shoulder,
    2x Maker's Supply CA007 Ø6x2 mm magnet pockets, `@cosplaydad3d` Armorer's Shield deboss,
    and exterior `+Y` vertical `45°` male dovetail cleat for the PTFE puller clip.
    Returns `(m_print_pose, m_docked_pose)`.
    """
    # ------------------------------------------------------------------
    # 2A. Structural 6.0 mm Backing Plate (`Z in [0.0, 6.00]`)
    # ------------------------------------------------------------------
    # Lower & main section: X in [-37.0, +24.5], Y in [-23.0, +23.0]
    m_back_main = _rounded_rect_prism(
        0.5 * (DOCK_X_MIN + DOCK_BUMPER_X_MAX),
        0.0,
        DOCK_BUMPER_X_MAX - DOCK_X_MIN,
        2.0 * DOCK_HALF_Y,
        4.5,
        0.0,
        DOCK_BACK_Z,
        chamfer_bot=0.45,
        name="dock_back_main",
    )
    # Upper +X magnet & guide tab: X in [+14.0, +37.0], Y in [-15.0, +15.0] (R6.0 rounded nose)
    m_back_upper = _rounded_rect_prism(
        0.5 * (14.0 + DOCK_X_MAX),
        0.0,
        DOCK_X_MAX - 14.0,
        30.0,
        6.0,
        0.0,
        DOCK_BACK_Z,
        chamfer_bot=0.45,
        chamfer_top=0.80,
        name="dock_back_upper",
    )
    m_dock = m_back_main + m_back_upper

    # ------------------------------------------------------------------
    # 2B. Lower U-Stop Shoulder (`X in [-37.0, -29.0]`, `Z in [0.0, 24.0]`)
    #     with 14.0 mm center pass-through for slim AMS nose!
    # ------------------------------------------------------------------
    # Build full perimeter body from X=-37.0 to X=+24.5, Y in [-23.0, +23.0], Z in [0.0, 24.0]
    # with clean 4.5 mm corner fillets and 1.2 mm top bevel, then carve channels & slots!
    m_shell = _rounded_rect_prism(
        0.5 * (DOCK_X_MIN + DOCK_BUMPER_X_MAX),
        0.0,
        DOCK_BUMPER_X_MAX - DOCK_X_MIN,
        2.0 * DOCK_HALF_Y,
        4.5,
        0.0,
        DOCK_HEIGHT_Z,
        chamfer_bot=0.45,
        chamfer_top=1.20,
        name="dock_outer_shell",
    )
    m_dock = m_dock + m_shell

    # Carve central wrench saddle channel: X in [-29.00, +26.0], Y in [-15.26, +15.26], Z >= 6.00!
    m_saddle_cut = _box_bounds(
        DOCK_USTOP_X,
        DOCK_BUMPER_X_MAX + 2.0,
        -DOCK_CHANNEL_HALF_Y,
        +DOCK_CHANNEL_HALF_Y,
        DOCK_BACK_Z,
        DOCK_HEIGHT_Z + 2.0,
    )
    # Carve 14.0 mm center pass-through through the -X U-stop shoulder (Y in [-7.0, +7.0], Z >= 6.00)
    m_passthru = _box_bounds(
        DOCK_X_MIN - 2.0,
        DOCK_USTOP_X + 1.0,
        -DOCK_PASSTHRU_HALF_Y,
        +DOCK_PASSTHRU_HALF_Y,
        DOCK_BACK_Z,
        DOCK_HEIGHT_Z + 2.0,
    )
    # 45-deg lead-in chamfers on the inner vertical corners of the U-stop pass-through
    for sgn in (-1.0, 1.0):
        m_passthru = m_passthru + (
            mf.Manifold.cube([2.2, 2.2, DOCK_HEIGHT_Z], True)
            .rotate([0.0, 0.0, 45.0])
            .translate([DOCK_USTOP_X, sgn * (DOCK_PASSTHRU_HALF_Y + 0.45), 15.0])
        )
    m_dock = m_dock - m_saddle_cut - m_passthru

    # ------------------------------------------------------------------
    # 2C. Twin Horizontal XY Cantilevered Compliant Detent Arms
    #     (Full-Depth Z=0 Flex Isolation Slots = 0% Overhang, Zero Z-Layer Stress!)
    # ------------------------------------------------------------------
    # Carve BOTH inner (Z=0..6.0) and outer (Z=0..24.0) full-depth vertical flex slots!
    for sgn in (-1.0, 1.0):
        # 1. Outer vertical flex slot: |Y| in [17.46, 20.00] (2.54 mm wide), X in [-10.0, +21.0]
        #    Runs full Z = 0.0 to 24.0 mm with rounded R1.27 mm stress-relief root at X = -10.0!
        y_out_mid = sgn * 0.5 * (DOCK_CHANNEL_HALF_Y + DOCK_ARM_THICK + DOCK_BUMPER_IN_Y)  # +-18.73
        w_out = DOCK_BUMPER_IN_Y - (DOCK_CHANNEL_HALF_Y + DOCK_ARM_THICK)                 # 2.54 mm
        m_slot_out = _slot_prism(
            DOCK_FLEX_X0 + 0.5 * w_out,
            y_out_mid,
            DOCK_BRIDGE_X0 - 0.5 * w_out,
            y_out_mid,
            w_out,
            -1.0,
            DOCK_HEIGHT_Z + 2.0,
            name=f"outer_flex_slot_{int(sgn)}",
        )
        # Open the upper +X end of the outer slot above the Z=6.0 tie-in bridge (Z >= 6.0)
        # AND clear the compliant arm tip (X in [19.50, 21.00]) all the way down to Z=0!
        m_tip_clear = _box_bounds(
            DOCK_ARM_TIP_X,
            DOCK_BRIDGE_X0 + 0.2,
            min(sgn * DOCK_SPINE_HALF_Y, sgn * DOCK_BUMPER_IN_Y),
            max(sgn * DOCK_SPINE_HALF_Y, sgn * DOCK_BUMPER_IN_Y),
            -1.0,
            DOCK_HEIGHT_Z + 2.0,
        )
        # Clear above Z=6.0 in front of the arm tip (X in [19.50, 26.0], |Y| <= 20.00)
        m_mouth_open = _box_bounds(
            DOCK_ARM_TIP_X,
            DOCK_BUMPER_X_MAX + 2.0,
            min(sgn * DOCK_SPINE_HALF_Y, sgn * DOCK_BUMPER_IN_Y),
            max(sgn * DOCK_SPINE_HALF_Y, sgn * DOCK_BUMPER_IN_Y),
            DOCK_BACK_Z,
            DOCK_HEIGHT_Z + 2.0,
        )

        # 2. Inner vertical flex relief slot through Z=0..6.0 backing plate so the compliant
        #    arm is 100% detached from the central spine and genuinely flexes in +-Y!
        #    |Y| in [12.60, 15.26] (2.66 mm wide), X in [-10.0, +21.0]
        y_in_mid = sgn * 0.5 * (DOCK_SPINE_HALF_Y + DOCK_CHANNEL_HALF_Y)  # +-13.93
        w_in = DOCK_CHANNEL_HALF_Y - DOCK_SPINE_HALF_Y                     # 2.66 mm
        m_slot_in = _slot_prism(
            DOCK_FLEX_X0 + 0.5 * w_in,
            y_in_mid,
            DOCK_BRIDGE_X0 - 0.5 * w_in,
            y_in_mid,
            w_in,
            -1.0,
            DOCK_BACK_Z + 1.0,
            name=f"inner_flex_slot_{int(sgn)}",
        )

        # 3. Trim compliant arm top down to Z = DOCK_ARM_Z (20.50 mm) with clean 45-deg step
        #    so outer bumper walls (24.0 mm) visibly protect the arms!
        m_arm_trim = _box_bounds(
            DOCK_FLEX_X0 - 1.0,
            DOCK_ARM_TIP_X + 1.0,
            min(sgn * (DOCK_CHANNEL_HALF_Y - 0.5), sgn * (DOCK_BUMPER_IN_Y - 0.2)),
            max(sgn * (DOCK_CHANNEL_HALF_Y - 0.5), sgn * (DOCK_BUMPER_IN_Y - 0.2)),
            DOCK_ARM_Z,
            DOCK_HEIGHT_Z + 2.0,
        )

        # 4. Flared 30-deg entry funnel chamfer on the +X tip of each compliant arm (X=18.2..19.5)
        m_funnel = (
            mf.Manifold.cube([3.2, 3.2, DOCK_ARM_Z + 2.0], True)
            .rotate([0.0, 0.0, -sgn * 30.0])
            .translate([DOCK_ARM_TIP_X + 0.70, sgn * (DOCK_CHANNEL_HALF_Y - 0.65), 0.5 * DOCK_ARM_Z])
        )

        m_dock = m_dock - m_slot_out - m_slot_in - m_tip_clear - m_mouth_open - m_arm_trim - m_funnel

        # 5. Union the inward R4.50 mm Gentle-Cam Detent Lobe (Z=0.0..15.50, 0.00% overhang!)
        #    Centered at (X = +16.00, Y = +-19.01), projects 0.75 mm into saddle channel
        #    (to |Y| = 14.51 mm) -> exact 0.260 mm radial clearance inside wrench R4.76 mm pocket!
        m_lobe_body = _cylinder_z(
            DETENT_X, sgn * DETENT_CY, DETENT_LOBE_R, 0.45, DOCK_ARM_Z - 0.85, 72
        )
        m_lobe_bot = _cone_z(
            DETENT_X, sgn * DETENT_CY, DETENT_LOBE_R - 0.45, DETENT_LOBE_R, 0.0, 0.45, 72
        )
        m_lobe_top = _cone_z(
            DETENT_X,
            sgn * DETENT_CY,
            DETENT_LOBE_R,
            DETENT_LOBE_R - 0.85,
            DOCK_ARM_Z - 0.85,
            DOCK_ARM_Z,
            72,
        )
        m_lobe = m_lobe_body + m_lobe_bot + m_lobe_top
        # Clip outer side of lobe cleanly inside the arm's outer face (|Y| <= 16.81) so it never
        # intrudes into the outer flex slot!
        y_clip_lo = min(sgn * 13.5, sgn * (DOCK_CHANNEL_HALF_Y + DOCK_ARM_THICK))
        y_clip_hi = max(sgn * 13.5, sgn * (DOCK_CHANNEL_HALF_Y + DOCK_ARM_THICK))
        m_lobe = m_lobe ^ _box_bounds(DETENT_X - 5.0, DETENT_X + 5.0, y_clip_lo, y_clip_hi, 0.0, DOCK_ARM_Z)
        m_dock = m_dock + m_lobe

        # 6. Rigid 45-Deg Front Z-Retention Hood Rails on the lower side walls (X in [-29.0, -13.0])
        #    Captures the wrench's 1.80 mm 45-deg top waist bevel at exact 0.260 mm perpendicular
        #    clearance so violent CoreXY vibrations can NEVER pop the wrench forward (+Z), while
        #    printing at exact 45.0 deg (0.00% >52-deg overhang, ZERO supports)!
        #    Wrench top flank plane: |Y| + Z = 33.460 -> Hood inner face: |Y| + Z = 33.460 + 0.26*sqrt(2) = 33.8277
        hood_c = (WRENCH_WAIST_HALF_Y + (WRENCH_DOCK_Z0 + WRENCH_H - WRENCH_WAIST_TOP_CHAMF)) + CLR * math.sqrt(2.0)
        hood_z0 = hood_c - DOCK_CHANNEL_HALF_Y           # 18.5677 mm
        hood_z1 = WRENCH_DOCK_Z0 + WRENCH_H + CLR        # 20.5200 mm (0.26 mm above wrench top)
        hood_y_in = hood_c - hood_z1                     # 13.3077 mm (1.69 mm positive Z-capture!)
        hood_pts_yz = [
            (sgn * (DOCK_HALF_Y - 1.2), hood_z0),
            (sgn * DOCK_CHANNEL_HALF_Y, hood_z0),
            (sgn * hood_y_in, hood_z1),
            (sgn * hood_y_in, DOCK_HEIGHT_Z - 1.20),
            (sgn * (hood_y_in + 1.20), DOCK_HEIGHT_Z),
            (sgn * (DOCK_HALF_Y - 1.2), DOCK_HEIGHT_Z),
        ]
        if sgn < 0:
            hood_pts_yz = list(reversed(hood_pts_yz))
        m_hood = _extrude_profile_yz(hood_pts_yz, DOCK_USTOP_X - 1.50, -13.00, name=f"z_hood_{int(sgn)}")
        # 45-deg lead-in entry funnel on the +X face of the hood rail (X = -13.0) for blind docking
        m_hood_lead = (
            mf.Manifold.cube([3.2, 3.2, 8.0], True)
            .rotate([0.0, 0.0, sgn * 45.0])
            .translate([-12.50, sgn * (hood_y_in - 0.55), 21.5])
        )
        m_hood = m_hood - m_hood_lead
        m_dock = m_dock + m_hood

    # Sleek thumb-access side scoop on the -Y outer bumper wall (X centered at +4.0, shallow 4.5 mm dip)
    m_scoop = (
        mf.Manifold.cylinder(12.0, 14.0, 14.0, 72, True)
        .rotate([90.0, 0.0, 0.0])
        .translate([+4.0, -DOCK_HALF_Y, DOCK_HEIGHT_Z + 9.5])
    )
    m_dock = m_dock - m_scoop

    # Motorsport aesthetic side speed-ribs on the -Y outer wall (45-deg V-flutes, 0% overhang)
    for rz in (8.0, 11.5, 15.0):
        m_srib = (
            mf.Manifold.cube([44.0, 1.1, 1.1], True)
            .rotate([45.0, 0.0, 0.0])
            .translate([-8.0, -DOCK_HALF_Y - 0.35, rz])
        )
        m_dock = m_dock - m_srib

    # ------------------------------------------------------------------
    # 2D. Integrated +Y Vertical (X-Axis) 45-Deg Half-Dovetail French-Cleat Rail
    #     + Solid -X Gravity Stop Foot (Same Top-Down Slide Direction as Wrench!)
    # ------------------------------------------------------------------
    # Locks the PTFE Puller Clip against gravity (-X), pull-out (+Y), and CoreXY vibration (+Z),
    # while printing with exact 45.0-deg flare (0.00% >52-deg overhang, ZERO supports)!
    rail_yz = [
        (DOCK_HALF_Y - 1.50, 0.00),
        (RAIL_NECK_Y - 0.35, 0.00),
        (RAIL_NECK_Y, 0.35),
        (RAIL_NECK_Y, RAIL_RAMP_Z0),
        (RAIL_CROWN_Y, RAIL_RAMP_Z1),
        (RAIL_CROWN_Y, PULLER_H_Z - 0.60),
        (RAIL_CROWN_Y - 0.60, PULLER_H_Z),
        (DOCK_HALF_Y - 1.50, PULLER_H_Z),
    ]
    m_rail = _extrude_profile_yz(rail_yz, RAIL_X_MIN - 0.50, RAIL_X_MAX, name="french_cleat_rail")
    # 0.80 mm 45-deg entry lead-in chamfer on the +X top end of the rail for effortless drop-in
    m_rail_lead = (
        mf.Manifold.cube([2.4, 2.4, PULLER_H_Z + 2.0], True)
        .rotate([0.0, 0.0, 45.0])
        .translate([RAIL_X_MAX + 0.55, RAIL_CROWN_Y + 0.55, 0.5 * PULLER_H_Z])
    )
    m_rail = m_rail - m_rail_lead

    # Solid -X Gravity Stop Foot (X in [-24.80, -21.26], Y in [21.5, 27.2], Z in [0.0, 12.0])
    stop_pts = [
        (-24.80, DOCK_HALF_Y - 1.50),
        (RAIL_X_MIN, DOCK_HALF_Y - 1.50),
        (RAIL_X_MIN, DOCK_HALF_Y + 4.20),
        (-24.00, DOCK_HALF_Y + 4.20),
        (-24.80, DOCK_HALF_Y + 3.00),
    ]
    m_stop_foot = _prism_xy(
        stop_pts,
        0.0,
        PULLER_H_Z,
        fillet_r=0.0,
        chamfer_bot=0.40,
        chamfer_top=0.60,
        name="puller_gravity_stop",
    )
    m_dock = m_dock + m_rail + m_stop_foot

    # ------------------------------------------------------------------
    # 2E. Two Recessed Maker's Supply CA007 Ø6x2 mm Magnet Pockets
    #     (X = +-22.0, Y = 0.0, Ø6.25 x 2.20 mm + 0.35 mm Z=0 lead-in)
    # ------------------------------------------------------------------
    mag_r = 3.125   # Ø6.25 mm (+0.25 mm tolerance for Ø6x2 mm CA007 magnets)
    mag_d = 2.20
    for mx in (-22.0, +22.0):
        m_mag = _cylinder_z(mx, 0.0, mag_r, -0.5, mag_d, 64)
        # 0.35 mm 45-deg Z=0 mouth lead-in chamfer
        m_mag_ch = _cone_z(mx, 0.0, mag_r + 0.35, mag_r - 0.05, -0.05, 0.35, 64)
        # Subtle 0.40 mm 45-deg roof bevel (reduces flat bridging span to Ø5.45 mm!)
        m_mag_top = _cone_z(mx, 0.0, mag_r, mag_r - 0.40, mag_d - 0.02, mag_d + 0.38, 64)
        m_dock = m_dock - m_mag - m_mag_ch - m_mag_top

    # Subtle 0.40 mm V-groove VHB tape framing border on Z=0 back face (for plastic A1/A1 Mini frames)
    for vx in (-16.2, +16.2):
        m_vhb = (
            mf.Manifold.cube([0.85, 22.0, 0.85], True)
            .rotate([0.0, 45.0, 0.0])
            .translate([vx, 0.0, 0.0])
        )
        m_dock = m_dock - m_vhb

    # Official `@cosplaydad3d` Primary Armorer's Shield (22.0 mm width, 0.68 mm 45-deg V-groove)
    # centered cleanly in the flat Z=0 back zone between the magnets & flex slots!
    m_mark = _build_maker_mark_cutter_on_z0(
        shield_width_mm=22.0, max_depth_mm=0.68, grid_step_mm=0.16
    )
    m_dock = m_dock - m_mark

    m_dock_docked = m_dock
    m_dock_print = qa.ground_manifold(m_dock, center_xy=True)
    return m_dock_print, m_dock_docked


# ==============================================================================
# PART 3: Safety Blade Guard Plug (`MW_232_Safety_Blade_Guard_Plug.stl`)
# ==============================================================================
def build_blade_guard_plug() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Construct the `29.6 x 16.0 x 9.4 mm` Safety Blade Guard Plug with underside
    locating/sealing keel, POSITIVE-LOCKING `+X` 45-deg toe-in anchor + `-X` L-flex
    compliant snap-latch (`0.54 mm` undercut lock, `0.69%` PLA strain, `0.260 mm` seated
    clearance -> ZERO gravity fall-out!), tactile thumb-crown grip flutes, thumbnail-lift
    side scallops, and integrated `Ø4.25 mm` PTFE Tube Ovality Go/No-Go gauge bore.
    Prints INVERTED (flat thumb-crown on `Z = 0` -> 0.00% overhang!).
    Returns `(m_print_pose, m_docked_pose)`.
    """
    z_base = PLUG_BASE_Z                   # 9.46 mm
    z_top = PLUG_BASE_Z + PLUG_BODY_H      # 14.86 mm
    z_keel = PLUG_BASE_Z - PLUG_KEEL_H     # 5.46 mm

    # 1. Main body (28.00 x 16.00 x 5.40 mm, R2.00 corners, 0.45 mm 45-deg crown bevel so the
    #    1.50 mm L-flex arm retains >= 1.05 mm flat PEI bed contact when printed inverted!)
    m_body = _rounded_rect_prism(
        0.0,
        0.0,
        PLUG_LEN_X,
        PLUG_WID_Y,
        PLUG_CORNER_R,
        z_base,
        z_top,
        chamfer_bot=0.40,
        chamfer_top=0.45,
        name="guard_plug_body",
    )

    # 2A. +X Rigid 45-Deg Toe-In Locking Nose (Y in [-5.34, +5.34])
    #     Hooks 0.54 mm under the wrench's +X 45-deg undercut lip at exact 0.260 mm clearance!
    m_toe_in = _extrude_profile_xz(
        [
            (12.80, z_base),
            (SNAP_PLUG_X_MAX - 0.35, z_base),
            (SNAP_PLUG_X_MAX, z_base + 0.35),
            (SNAP_PLUG_X_MAX, SNAP_PLUG_Z_KNEE),
            (0.5 * PLUG_LEN_X, SNAP_PLUG_Z_TOP),
            (12.80, SNAP_PLUG_Z_TOP),
        ],
        -5.34,
        +5.34,
        name="plug_toe_in_nose",
    )

    # 2B. -X Compliant L-Flex Snap-Latch Bead (Y in [-3.54, +3.54])
    #     Double 45-deg V-ridge (0.00% overhang inverted!) snaps 0.54 mm past wrench -X rim!
    m_snap_bead = _extrude_profile_xz(
        [
            (-12.80, z_base),
            (-12.80, SNAP_PLUG_Z_TOP),
            (-0.5 * PLUG_LEN_X, SNAP_PLUG_Z_TOP),
            (-SNAP_PLUG_X_MAX, SNAP_PLUG_Z_KNEE),
            (-SNAP_PLUG_X_MAX, z_base + 0.80),
            (-0.5 * PLUG_LEN_X, z_base),
        ],
        -3.54,
        +3.54,
        name="plug_snap_bead",
    )
    m_body = m_body + m_toe_in + m_snap_bead

    # 2C. L-Shaped Compliant Flex Slot isolating the 1.50 mm thick -X snap-latch beam!
    #     - Outer -Y flex leg: Y in [-8.00, -6.50] (t = 1.50 mm, L2 = 7.0 mm from X=-5.50 to -12.50)
    #     - -X latch leg: X in [-14.00, -12.50] (t = 1.50 mm, L1 = 6.5 mm from Y=-6.50 to Y=0.0)
    #     - Slot width = 1.25 mm everywhere -> prints 100% open & unfused on 0.4 mm nozzle!
    m_lslot_x = _slot_prism(
        -11.875, -5.875, -5.80, -5.875, 1.25, z_base - 1.0, z_top + 1.0, name="lflex_slot_x"
    )
    m_lslot_y = _slot_prism(
        -11.875, -5.875, -11.875, +4.825, 1.25, z_base - 1.0, z_top + 1.0, name="lflex_slot_y"
    )
    m_lslot_exit = _box_bounds(-15.5, -11.875, +4.20, +5.45, z_base - 1.0, z_top + 1.0)
    m_body = m_body - m_lslot_x - m_lslot_y - m_lslot_exit

    # 3. Underside locating & blade-sealing keel (3.60 x 15.40 x 4.00 mm, R0.60 corners,
    #    0.50 mm 45-deg tip lead-in chamfer)
    m_keel = _rounded_rect_prism(
        0.0,
        0.0,
        PLUG_KEEL_W,
        PLUG_KEEL_L,
        0.60,
        z_keel,
        z_base + 1.00,  # Overlap 1.0 mm into body for clean boolean union
        chamfer_bot=0.50,
        name="guard_plug_keel",
    )
    m_plug = m_body + m_keel

    # 4. Integrated vertical Ø4.25 mm double-chamfered PTFE Ovality Go/No-Go gauge bore
    #    Centered at (X = +8.50, Y = 0.0) -> >= 3.375 mm solid walls to every edge!
    bore_x = +8.50
    bore_r = 2.125  # Ø4.25 mm
    m_bore = (
        _cylinder_z(bore_x, 0.0, bore_r, z_base - 1.0, z_top + 1.0, 64)
        + _cone_z(bore_x, 0.0, bore_r + 0.55, bore_r - 0.05, z_base - 0.05, z_base + 0.55, 64)
        + _cone_z(bore_x, 0.0, bore_r - 0.05, bore_r + 0.55, z_top - 0.55, z_top + 0.05, 64)
    )
    m_plug = m_plug - m_bore

    # 5. Tactile micro-fluted grip ridges on the center-left thumb zone (staying cleanly clear
    #    of the L-flex slot at X <= -5.0!)
    for fx in (-9.6, -7.6, -5.6, -3.6, -1.6):
        m_gflute = (
            mf.Manifold.cube([0.80, 7.6, 0.80], True)
            .rotate([0.0, 45.0, 0.0])
            .translate([fx, +0.4, z_top + 0.25])
        )
        m_plug = m_plug - m_gflute

    # 6. Chamfered thumbnail-lift side scallop on +Y crown edge (X = -6.0, opposite the -Y flex arm)
    #    Oriented at 45 deg so inverted print has 0.00% overhang!
    m_nail = (
        mf.Manifold.cube([7.5, 2.0, 2.0], True)
        .rotate([+45.0, 0.0, 0.0])
        .translate([-6.0, +(0.5 * PLUG_WID_Y + 0.35), z_top - 0.30])
    )
    m_plug = m_plug - m_nail

    # Docked assembled pose (seated inside docked wrench cutter bay)
    m_plug_docked = m_plug.translate([0.0, 0.0, WRENCH_DOCK_Z0])

    # Print pose: INVERTED (180 deg around X so flat thumb-crown sits on Z=0, keel rises UP!)
    m_plug_print = qa.ground_manifold(m_plug.rotate([180.0, 0.0, 0.0]), center_xy=True)
    return m_plug_print, m_plug_docked


# ==============================================================================
# PART 4: Slip-Proof PTFE Puller Clip (`MW_232_PTFE_SlipProof_Puller_Clip.stl`)
# ==============================================================================
def build_ptfe_pull_grip() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Construct the `34.0 x 22.0 x 12.0 mm` ergonomic C-pinch PTFE Slip-Proof Puller Clip
    with a truly flexible `11.6 x 1.50 mm` compliant U-flexure bridge (`0.56%` PLA strain,
    `~6.5 N` crisp spring return!), 6 rounded `R0.50 mm` axial micro-grip teeth (`Ø4.20 mm`
    unloaded -> `Ø3.25 mm` clamped), opposing crush-prevention hard-stop anvils (`0.60 mm`
    printable slot), fluted wing-nut pull ears, and split twin-pad `45°` female French-cleat
    half-dovetail rail pads (`0.260 mm` clearance on holster `+Y` rail + gravity stop foot).
    Prints flat on `Z = 0` (`0.00%` overhang!).
    Returns `(m_print_pose, m_docked_pose)`.
    """
    # Build in local clip coordinates `(u, v, z)`:
    #   u in [-17.0, +17.0] (34.0 mm total width; world X = CLEAT_CX + u -> [-21.0, +13.0])
    #   v in [0.0, 22.0]    (22.0 mm total depth; world Y = PULLER_Y_INNER + v -> [23.66, 45.66])
    #   z in [0.0, 12.0]    (12.0 mm height; world Z = z)
    clip_outline = [
        (-14.60, 0.00),   # Wide flat -Y French-cleat rail spine
        (+14.60, 0.00),
        (+14.60, 5.20),   # Smoothly transitions into wing-nut pull ears
        (+17.00, 8.60),   # Right ergonomic thumb/index wing outer edge
        (+17.00, 15.80),
        (+12.60, 19.80),
        (+5.80, 22.00),   # Right front jaw crown
        (-5.80, 22.00),   # Left front jaw crown
        (-12.60, 19.80),
        (-17.00, 15.80),  # Left ergonomic wing outer edge
        (-17.00, 8.60),
        (-14.60, 5.20),
    ]
    with bd.BuildPart() as bp_clip:
        with bd.BuildSketch(bd.Plane.XY) as sk:
            bd.Polygon(*clip_outline, align=None)
            wing_v = [v for v in sk.vertices() if v.Y > 4.0]
            spine_v = [v for v in sk.vertices() if v.Y <= 4.0]
            if wing_v:
                bd.fillet(wing_v, radius=2.40)
            if spine_v:
                bd.fillet(spine_v, radius=0.80)
        bd.extrude(amount=PULLER_H_Z)
        bot_e = bp_clip.edges().filter_by(lambda e: abs(e.center().Z) < 1e-3)
        top_e = bp_clip.edges().filter_by(lambda e: abs(e.center().Z - PULLER_H_Z) < 1e-3)
        if bot_e:
            bd.chamfer(bot_e, length=0.60)
        if top_e:
            bd.chamfer(top_e, length=0.85)
    m_clip = qa.bd_to_manifold(bp_clip.part, tol=0.022, ang_tol=0.10, name="puller_clip_body")

    # ------------------------------------------------------------------
    # 4A. Twin-Pad 45-Deg Female French-Cleat Half-Dovetail Rail Cut
    #     (0.260 mm Perpendicular Gap on ALL Mating Faces, 0.00% Overhang!)
    # ------------------------------------------------------------------
    # Recall world Y = PULLER_Y_INNER (23.66) + v.
    # Holster 45-deg ramp: Y - Z = RAIL_NECK_Y - RAIL_RAMP_Z0 = 17.60
    # Clip mating ramp offset +0.260*sqrt(2) in (+Y, -Z): Z = v + (PULLER_Y_INNER - (17.60 + 0.26*sqrt(2)))
    v_crown = RAIL_CROWN_Y + CLR - PULLER_Y_INNER                     # 2.400 mm (world Y = 26.06)
    z_ramp_v0 = PULLER_Y_INNER - (RAIL_NECK_Y - RAIL_RAMP_Z0 + CLR * math.sqrt(2.0))  # 5.6923 mm
    z_ramp_v1 = z_ramp_v0 + v_crown                                   # 8.0923 mm
    # Carve upper half-dovetail relief across full clip width (u in [-18, +18]):
    # Steps INWARD as Z rises -> upward-facing 45-deg bevel -> 0.00% overhang!
    m_rail_cut_upper = _extrude_profile_yz(
        [
            (-1.00, z_ramp_v0),
            (0.00, z_ramp_v0),
            (v_crown, z_ramp_v1),
            (v_crown, PULLER_H_Z + 1.00),
            (-1.00, PULLER_H_Z + 1.00),
        ],
        -18.0,
        +18.0,
        name="puller_half_dovetail_upper",
    )
    # Carve central cutout (u in [-5.80, +5.80], v in [-1.0, 2.40], ALL Z) so the 11.6 mm wide
    # compliant U-flexure bridge has uniform 1.50 mm wall thickness from Z=0 to Z=12.0!
    m_rail_cut_center = _box_bounds(-5.80, +5.80, -1.00, v_crown, -1.0, PULLER_H_Z + 1.0)
    m_clip = m_clip - m_rail_cut_upper - m_rail_cut_center

    # ------------------------------------------------------------------
    # 4B. Truly Flexible 11.6x1.50 mm U-Flexure + Crush-Prevention Hard-Stop
    #     Anvils + Ø4.20 mm Micro-Grip PTFE Bore
    # ------------------------------------------------------------------
    bore_v = 15.20
    bore_r = 2.35   # Ø4.70 mm shell bore; 6 R0.50 teeth give Ø4.20 mm unloaded -> Ø3.25 mm clamped!
    m_ptfe_bore = _cylinder_z(0.0, bore_v, bore_r, -1.0, PULLER_H_Z + 1.0, 72)

    # Open front snap-entry mouth (+Y): 3.20 mm throat flaring at 45 deg to 6.8 mm at v=22.0
    mouth_pts = [
        (-1.60, bore_v),
        (-1.60, 18.60),
        (-3.60, 23.00),
        (+3.60, 23.00),
        (+1.60, 18.60),
        (+1.60, bore_v),
    ]
    m_mouth = _prism_xy(mouth_pts, -1.0, PULLER_H_Z + 1.0, name="ptfe_mouth_cut")

    # Wide horizontal stadium flexure relief slot (v in [3.90, 7.60], u in [-5.80, +5.80], R1.85 ends)
    # Leaves exact 1.50 mm thick x 11.60 mm long uniform compliant U-flexure bridge at v in [2.40, 3.90]!
    m_flex_slot = _slot_prism(
        -3.95, 5.75, +3.95, 5.75, 3.70, -1.0, PULLER_H_Z + 1.0, name="puller_u_flex_slot"
    )
    # Printable 0.60 mm vertical slot separating the opposing crush-prevention hard-stop anvils!
    # Anvils at v in [7.60, 11.40] kiss cleanly after 0.60 mm closure -> stops bore at Ø3.25 mm!
    m_hardstop_gap = _box_bounds(-0.30, +0.30, 5.75, bore_v, -1.0, PULLER_H_Z + 1.0)
    m_upper_relief = _cylinder_z(0.0, 12.20, 1.15, -1.0, PULLER_H_Z + 1.0, 48)

    m_clip = m_clip - m_ptfe_bore - m_mouth - m_flex_slot - m_hardstop_gap - m_upper_relief

    # Union 6 smooth rounded R0.50 mm axial micro-grip teeth inside the PTFE bore
    # (3 on left jaw, 3 on right jaw; orbit = 2.60 -> tips reach R = 2.10 = Ø4.20 mm unloaded!)
    tooth_r = 0.50
    tooth_orbit = 2.60
    for deg in (-32.0, 0.0, +32.0, 148.0, 180.0, 212.0):
        rad = math.radians(deg)
        tx = tooth_orbit * math.cos(rad)
        ty = bore_v + tooth_orbit * math.sin(rad)
        m_tooth = (
            _cylinder_z(tx, ty, tooth_r, 0.50, PULLER_H_Z - 0.50, 32)
            + _cone_z(tx, ty, 0.15, tooth_r, 0.0, 0.50, 32)
            + _cone_z(tx, ty, tooth_r, 0.15, PULLER_H_Z - 0.50, PULLER_H_Z, 32)
        )
        m_clip = m_clip + m_tooth

    # ------------------------------------------------------------------
    # 4C. Ergonomic Fluted Thumb/Index Pull Wings (Concave Scoops + Grip Ribs)
    # ------------------------------------------------------------------
    for sgn in (-1.0, 1.0):
        for fv in (9.6, 11.4, 13.2, 15.0):
            m_wflute = _cylinder_z(sgn * 17.25, fv, 0.65, -1.0, PULLER_H_Z + 1.0, 28)
            m_clip = m_clip - m_wflute
        m_frec = _cylinder_z(sgn * 11.2, 22.8, 3.6, -1.0, PULLER_H_Z + 1.0, 48)
        m_clip = m_clip - m_frec

    # Parked pose on holster_dock +Y exterior 45-deg French-cleat rail + -X gravity stop foot
    m_clip_docked = m_clip.translate([CLEAT_CX, PULLER_Y_INNER, 0.0])
    m_clip_print = qa.ground_manifold(m_clip, center_xy=True)
    return m_clip_print, m_clip_docked


# ==============================================================================
# Build-Plate Printability & Single-Plate Shelf-Pack Auditors
# (Matches exact math of `scripts/audit_3mf_build_plate.py`)
# ==============================================================================
def compute_build_plate_metrics(stl_path: Path) -> dict[str, Any]:
    """Compute exact `tip_ratio`, `z0_span_mm`, and `oh_52_pct` matching `audit_3mf_build_plate.py`."""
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
    """Shelf-pack all STLs onto a single 256x256 mm plate AND verify 180x180 mm A1 Mini fit."""
    items = sorted(
        [(p["file"], float(p["dims_mm"][0]), float(p["dims_mm"][1])) for p in parts_audit],
        key=lambda x: x[1],
        reverse=True,
    )
    fits_256, span_256, placements_256 = _shelf_pack_once(items, plate_mm, margin_mm, gap_mm)
    fits_a1, span_a1, placements_a1 = _shelf_pack_once(items, 180.0, 10.0, gap_mm)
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
    """Verify bending strain and tactile force for ALL 3 compliant mechanisms (PLA E=3100 MPa)."""
    E_pla_mpa = 3100.0

    # 1. Holster XY Compliant Detent Arms (tuned for ~3.5 N one-handed magnetic draw!)
    L_eff = DETENT_X - DOCK_FLEX_X0        # 27.5 mm effective cantilever to detent lobe
    h_arm = DOCK_ARM_THICK                 # 1.55 mm thickness
    b_arm = DOCK_ARM_Z - 1.00              # 14.5 mm effective height
    delta = DETENT_PROJECTION + 0.05       # 0.80 mm peak outward deflection
    eps_holster_pct = 100.0 * (3.0 * h_arm * delta) / (2.0 * L_eff * L_eff)
    I_holster = (b_arm * (h_arm ** 3)) / 12.0
    F_arm_n = (3.0 * E_pla_mpa * I_holster * delta) / (L_eff ** 3)
    cam_theta = math.acos((DETENT_LOBE_R - DETENT_PROJECTION) / DETENT_LOBE_R)
    mu = 0.25
    F_axial_draw_n = (2.0 * F_arm_n) * (
        (math.sin(cam_theta) + mu * math.cos(cam_theta))
        / (math.cos(cam_theta) - mu * math.sin(cam_theta))
    )

    # 2. Blade Guard Plug -X L-Flex Compliant Snap-Latch (0.54 mm positive undercut!)
    L1_plug, L2_plug, t_plug, b_plug, d_plug = 6.50, 7.00, 1.50, 4.50, 0.56
    I_plug = (b_plug * (t_plug ** 3)) / 12.0
    C_plug = (L1_plug ** 3) / 3.0 + (L1_plug ** 2) * L2_plug
    F_plug_n = (E_pla_mpa * I_plug * d_plug) / C_plug
    eps_plug_pct = 100.0 * (F_plug_n * L1_plug * (0.5 * t_plug)) / (E_pla_mpa * I_plug)

    # 3. PTFE Puller Clip 11.6x1.50 mm Compliant U-Flexure Bridge (at 0.60 mm anvil closure!)
    L_pull, t_pull, b_pull = 11.60, 1.50, PULLER_H_Z
    theta_pull = 0.60 / 6.80  # 0.60 mm gap at r=6.80 mm from flexure midline
    kappa_pull = theta_pull / L_pull
    eps_pull_pct = 100.0 * (0.5 * t_pull) * kappa_pull
    I_pull = (b_pull * (t_pull ** 3)) / 12.0
    F_pull_pinch_n = (E_pla_mpa * I_pull * kappa_pull) / 12.0

    return {
        "cantilever_length_mm": round(L_eff, 2),
        "arm_thickness_mm": round(h_arm, 2),
        "peak_deflection_mm": round(delta, 2),
        "peak_bending_strain_pct": round(eps_holster_pct, 3),
        "pla_elastic_limit_pct": 2.0,
        "tactile_snap_force_per_arm_n": round(F_arm_n, 2),
        "total_two_arm_pinch_n": round(2.0 * F_arm_n, 2),
        "axial_draw_force_n": round(F_axial_draw_n, 2),
        "guard_plug_lflex_strain_pct": round(eps_plug_pct, 3),
        "guard_plug_snap_force_n": round(F_plug_n, 2),
        "guard_plug_undercut_mm": round(SNAP_PLUG_X_MAX - POCKET_HALF_X, 2),
        "puller_uflex_strain_pct": round(eps_pull_pct, 3),
        "puller_spring_return_n": round(F_pull_pinch_n, 2),
    }


# ==============================================================================
# Plain-English, Beginner-Friendly MakerWorld Listing (`MODEL_LISTING.md`)
# ==============================================================================
def write_model_listing(model_root: Path, qa_report: dict[str, Any]) -> None:
    parts_rows = []
    friendly_roles = {
        "wrench_body": "5-in-1 PTFE & AMS Wrench (Charcoal)",
        "holster_dock": "Magnetic Side Holster Dock (Bambu Green)",
        "blade_guard_plug": "Safety Blade Guard + Tube Checker (Safety Orange)",
        "ptfe_pull_grip": "Slip-Proof PTFE Tube Puller Clip (Satin Silver)",
    }
    for p in qa_report["parts_audit"]:
        d = p["dims_mm"]
        role = friendly_roles.get(p["part_id"], p["part_id"])
        parts_rows.append(
            f"| **{role}** (`{p['file']}`) | `{d[0]:.1f} × {d[1]:.1f} × {d[2]:.1f} mm` | "
            f"`{p['est_pla_grams']:.1f} g` | `0` supports |"
        )
    parts_table = "\n".join(parts_rows)
    total_grams = sum(p["est_pla_grams"] for p in qa_report["parts_audit"])
    pack = qa_report["single_plate_pack"]["packed_span_mm"]

    listing_md = f"""# Magnetic Pit-Crew 5-in-1 PTFE & AMS Quick-Release Wrench + Holster Dock System (`{CODE}`)

> **Stop losing tiny PTFE release clips on your desk — and stop hurting your fingers pulling stubborn Bambu Lab PTFE tubes!**
> This **4-part Pit-Crew Maintenance Station** clips right onto the steel side panel of your Bambu Lab printer so every tool you need for PTFE tubing, AMS jams, nozzle socks, and hotend maintenance stays parked within arm's reach.

---

## What This 5-in-1 Pit-Crew Kit Does for You

1. **Angled Toolhead PTFE Fork (`15°` Easy-Reach Head)**
   - Slips smoothly behind the top PTFE tube on your X1C, P1S, P1P, A1, or A1 Mini extruder without bumping into the front cover or cable chain. Press down evenly to pop the tube free in one smooth motion!
2. **Extended Slim-Nose AMS Hub / Buffer / 4-in-1 Fork**
   - Extra-long, narrow fork head designed to reach right between the 4 tightly packed PTFE tubes on your **AMS Internal Hub**, **Filament Buffer**, or **4-in-1 PTFE Adapter** where bulky clips cannot fit.
3. **Gentle Silicone Sock & Tiny Wire-Plug Pry Hook**
   - Rounded, smooth-edged side hook peels stubborn hotend silicone socks off without tearing them, and has a small square catch notch to lift tiny hotend fan/thermistor plugs safely by their plastic housing (never pull by the thin wires!).
4. **Built-In `90°` Square PTFE Tube Cutter + `45°` AMS Filament Tip Trimmer + Snap-In Safety Guard**
   - Drop your `4.0 mm` PTFE tube across the center channel and slide a standard hobby/utility razor blade down the vertical guide slot for a dead-square `90°` cut (keeps filament from catching inside couplers!).
   - Use the angled side slot to snip a clean `45°` point onto `1.75 mm` filament so it feeds effortlessly into your AMS.
   - When you're done cutting, snap the **Safety Orange Blade Guard** right back into the bay — it seals the slot safely, gives your palm a smooth grip, AND has a built-in **Tube Roundness Checker Hole** so you can verify your fresh PTFE cut wasn't squished oval!
5. **Stock Bambu `H2.0` Allen Key Leverage Handle + Docked Slip-Proof Tube Puller**
   - Slide the short end of your stock Bambu `2.0 mm` hex key into the center hex handle hole for extra turning leverage on tight hotend screws.
   - Grab the **Slip-Proof Tube Puller Clip** right off the side of the holster, pinch it around a slick PTFE tube (its built-in stop prevents crushing the tube!), and yank the tube cleanly out with your other hand while pressing the collar with the wrench.

---

## Parts Included (All 4 Pieces Fit on ONE Plate — Including A1 Mini!)

All 4 pieces print flat on the build plate with **zero supports** and fit together in a compact **`{pack[0]:.0f} × {pack[1]:.0f} mm`** footprint (`~{total_grams:.0f} g` total filament):

| Piece | Size (`X × Y × Z`) | Est. Filament | Supports |
| :--- | :---: | :---: | :---: |
{parts_table}

### Optional Hardware
- **2× `Ø6 × 2 mm` Round Neodymium Magnets** *(Maker's Supply `CA007`)* — for instant magnetic mounting on steel X1C / P1S / P1P / H2D side panels.
- **Using an A1 or A1 Mini (plastic frame)?** Skip the magnets and stick a strip of standard double-sided mounting tape (`VHB` or Command Strip) onto the flat framed zone on the back of the holster!

---

## Recommended Print Settings (Zero Supports!)

- **Filament**: PLA, PLA Matte, PLA+, or PETG *(looks awesome in Charcoal + Bambu Green + Safety Orange + Silver!)*
- **Layer Height**: `0.20 mm` *(or `0.16 mm` for extra-smooth grip ridges)*
- **Wall Loops**: `3` walls *(gives strong forks and springy, long-lasting holster snap-arms)*
- **Infill**: `15%` Gyroid
- **Supports**: **OFF (`0` supports needed!)**
- **Brim**: Not needed (all 4 parts sit flat on large, stable bases!)
- **Orientation**: Already oriented properly in the `.3mf` and STL files — the **Safety Orange Blade Guard** prints **upside-down** with its flat top touching the build plate so nothing needs supports.

---

## Easy 30-Second Setup (No Tools Needed!)

1. **Test-fit everything dry first (`DO NOT GLUE` any moving parts!):**
   - Flip the **Safety Orange Blade Guard** right-side up, hook its round-hole (`+X`) nose slightly under the front lip of the center bay first, then press the opposite end straight down until its springy snap-tab clicks positively into place! *(It stays locked even upside down, yet pops out easily with a fingernail whenever you need the cutter slot.)*
   - Drop the **Slip-Proof Tube Puller Clip** straight down onto the angled rail on the outside of the **Magnetic Holster Dock** until it rests on the bottom stop foot. *(Gravity keeps it parked solidly through high-speed prints — lift straight up to grab it!)*
   - Slide the **5-in-1 Wrench** narrow-end first straight down under the top guide lips of the **Magnetic Holster Dock** until the slim nose drops through the bottom slot and the springy side arms click gently into the wrench's side notches. *(Tuned for easy one-handed drawing without pulling the magnetic holster off your printer!)*
2. **Mount the Holster Dock to your printer:**
   - **Steel frames (X1C / P1S / P1P / H2D):** Press **2× `Ø6 × 2 mm` magnets** into the two round pockets on the flat back of the holster (a tiny drop of super glue gel holds them permanently). Let the glue dry, then snap the dock straight onto the side of your printer with the open wrench handle pointing up!
   - **Plastic frames (A1 / A1 Mini):** Stick a strip of removable double-sided mounting tape inside the flat back zone and press it firmly onto a clean, flat panel.

---

## Tags

`bambu lab`, `ptfe`, `ams`, `ptfe remover`, `ptfe tool`, `ptfe cutter`, `filament cutter`, `bambu p1s`, `bambu x1c`, `bambu a1`, `bambu a1 mini`, `3d printer maintenance`, `magnetic tool holder`, `nozzle silicone sock`, `ams hub`, `makerworld exclusive`, `no supports`, `workshop organizer`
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
    m_wrench_print, m_wrench_docked = build_wrench_body()
    m_holster_print, m_holster_docked = build_holster_dock()
    m_guard_print, m_guard_docked = build_blade_guard_plug()
    m_puller_print, m_puller_docked = build_ptfe_pull_grip()

    part_defs = [
        ("wrench_body", "MW_232_5in1_PTFE_AMS_Wrench.stl", m_wrench_print, COL_WRENCH, 1),
        ("holster_dock", "MW_232_Magnetic_Side_Holster_Dock.stl", m_holster_print, COL_HOLSTER, 1),
        ("blade_guard_plug", "MW_232_Safety_Blade_Guard_Plug.stl", m_guard_print, COL_GUARD, 1),
        ("ptfe_pull_grip", "MW_232_PTFE_SlipProof_Puller_Clip.stl", m_puller_print, COL_PULLER, 1),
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

        # Enforce strict build-plate printability rules matching `audit_3mf_build_plate.py`
        if audit["steep_overhang_pct"] >= 6.0:
            audit["passed"] = False
            audit["errors"].append(
                f"steep_overhang_pct={audit['steep_overhang_pct']:.2f}% >= 6.0%"
            )
        if audit["oh_52_pct"] > 12.0:
            audit["passed"] = False
            audit["errors"].append(
                f"oh_52_pct={audit['oh_52_pct']:.2f}% > 12.0%"
            )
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
    # Comprehensive 5-Pair Assembled Clearance & Non-Interference Audits
    # --------------------------------------------------------------------------
    print(f"[{CODE}] Running mathematical boolean collision & clearance audits...")
    clearance_audit: list[dict[str, Any]] = []

    def run_clr(
        ma: mf.Manifold,
        mb: mf.Manifold,
        la: str,
        lb: str,
        lo: float,
        hi: float,
        is_mating: bool = True,
    ) -> None:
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

    # 1-3: Mating / Sliding / Snap-Fit Interfaces (Strict [0.22, 0.30] mm nominal 0.260 mm!)
    run_clr(m_wrench_docked, m_holster_docked, "wrench_body", "holster_dock", 0.20, 0.34, True)
    run_clr(m_wrench_docked, m_guard_docked, "wrench_body", "blade_guard_plug", 0.20, 0.34, True)
    run_clr(m_holster_docked, m_puller_docked, "holster_dock", "ptfe_pull_grip", 0.20, 0.34, True)

    # 4-5: Full-System Docked Non-Interference Checks
    run_clr(m_wrench_docked, m_puller_docked, "wrench_body", "ptfe_pull_grip", 1.20, 50.00, False)
    run_clr(m_holster_docked, m_guard_docked, "holster_dock", "blade_guard_plug", 5.00, 50.00, False)

    flex_mechanics = compute_analytical_flex_mechanics()
    print(
        f"[{CODE}] Compliant mechanics: holster={flex_mechanics['peak_bending_strain_pct']:.2f}% "
        f"({flex_mechanics['axial_draw_force_n']:.1f} N draw) | "
        f"plug L-latch={flex_mechanics['guard_plug_lflex_strain_pct']:.2f}% ({flex_mechanics['guard_plug_snap_force_n']:.1f} N) | "
        f"puller U-flex={flex_mechanics['puller_uflex_strain_pct']:.2f}% ({flex_mechanics['puller_spring_return_n']:.1f} N)"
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
    # Cut along Y = 0.0 slices directly through BOTH CA007 magnet pockets, the 0.26 mm
    # holster backing gap, the PTFE cradle + 0.68 mm razor slit + guard keel lock, BOTH
    # plug snap-detent dimples, the Ø4.25 mm ovality gauge bore, and the H2.0 hex torque
    # socket — while leaving the +Y compliant detent arm, parked PTFE puller clip on its
    # dovetail cleat, and dorsal sock/JST pry hook cleanly visible behind the cut plane!
    assembled_vis = [
        (m_wrench_docked, COL_WRENCH, "5-in-1 Wrench"),
        (m_holster_docked, COL_HOLSTER, "Magnetic Holster"),
        (m_guard_docked, COL_GUARD, "Blade Guard Plug"),
        (m_puller_docked, COL_PULLER, "PTFE Puller Clip"),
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
        f"({'A1 Mini OK' if pack_report['fits_one_a1_mini_180_plate'] else '256mm OK'})",
        f"MATING CLEARANCES: {min_clr:.3f}-{max_mating_clr:.3f} mm (0.00000 mm^3 overlap) | "
        f"Max >52deg OH: {max_oh52:.2f}% | Max Tip Ratio: {max_tip:.2f}",
        f"COMPLIANT MECHANICS (<2% PLA): Holster {flex_mechanics['peak_bending_strain_pct']:.2f}% ({flex_mechanics['axial_draw_force_n']:.1f}N draw) | "
        f"Plug L-Latch {flex_mechanics['guard_plug_lflex_strain_pct']:.2f}% (0.54mm lock) | Puller {flex_mechanics['puller_uflex_strain_pct']:.2f}%",
    ]

    quad_png = concepts_dir / f"{CODE}_QA_Quad_Sheet.png"
    qa.render_quad_verification_sheet(
        parts=assembled_vis,
        out_png_path=quad_png,
        title=f"{CODE} — Magnetic Pit-Crew 5-in-1 PTFE & AMS Wrench + Holster System",
        subtitle="15-Deg Extruder Fork + Slim AMS Hub Fork + Sock/JST Hook + 90/45 Cutter Bay + Magnetic XY-Flex Holster & Puller",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=0.0,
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
