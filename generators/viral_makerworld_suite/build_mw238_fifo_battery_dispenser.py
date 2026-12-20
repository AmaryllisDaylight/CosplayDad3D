#!/usr/bin/env python3
"""
MW_238 — Comb-Interlock Constant-Radius Anti-Jam FIFO Dual AA/AAA Battery Vault
         + Quick-Detach Top Dead-Battery Caddy
===============================================================================
Procedural Python CAD (`build123d` + `manifold3d` + `numpy`) + OpenSCAD Customizer
generator with full watertightness, build-plate printability, single-plate packing,
3D mating clearance, virtual IEC battery passage sweep, and 4-panel cutaway QA.

Coordinate Convention (Assembled Pose):
  - X_asm in [-60.0, +60.0] (Width = 120.0 mm): AA bay on Left (-X), AAA bay on Right (+X)
  - Y_asm in [  0.0,  99.5] (Depth =  99.5 mm): Front 45-deg concave open scoop cradle at Y=0..20.0,
    Front Bezel Faceplate at Y=20.0..24.4, Internal Serpentine Cavity at Y=24.4..94.5,
    Solid Rear Wall at Y=94.5..99.5 (facing -Y toward Hero/Front/Cutaway cameras!)
  - Z_asm in [  0.0, 142.98] (Vault H=118.0 mm + Top Dead-Battery Caddy H=28.5 mm)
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

# ===========================================================================
# 0. Model Metadata & Shared Master Parametric Dimensions (Zero Drift!)
# ===========================================================================
MODEL_CODE = "MW_238"
MODEL_SLUG = "MW_238_AntiJam_FIFO_Dual_AA_AAA_Battery_Vault"
MODEL_CATEGORY = "Home Organization + Parametric Customizer"
MODEL_TITLE = (
    "Comb-Interlock Constant-Radius Anti-Jam FIFO Dual AA/AAA Battery Vault "
    "+ Quick-Detach Top Dead-Battery Caddy"
)
ALLOW_PIP = False
MAKERS_SUPPLY_BOM: list[str] = []

# AMS Palette
COLOR_HOUSING = (48, 56, 68)       # Matte Slate Charcoal
COLOR_BEZEL = (232, 236, 242)      # Pearl Silver-White
COLOR_CADDY = (228, 72, 52)        # Signal Terracotta Red
COLOR_BADGE = (244, 176, 36)       # Safety Amber Gold

# Master Width (X_asm) Layout — Exact 120.0 mm
W_TOTAL = 120.0
X_MIN, X_MAX = -60.0, 60.0
T_WALL_OUT = 6.5
W_BAY_AA = 52.0                    # IEC AA len=50.5 -> +0.75 mm/end axial clearance
T_DIVIDER = 8.8                    # 2.4 groove + 4.0 solid core + 2.4 groove
W_BAY_AAA = 46.2                   # IEC AAA len=44.5 -> +0.85 mm/end axial clearance

X_AA_L = X_MIN + T_WALL_OUT        # -53.5
X_AA_R = X_AA_L + W_BAY_AA         # -1.5
X_AA_C = 0.5 * (X_AA_L + X_AA_R)   # -27.5
X_AAA_L = X_AA_R + T_DIVIDER       # +7.3
X_AAA_R = X_AAA_L + W_BAY_AAA      # +53.5
X_AAA_C = 0.5 * (X_AAA_L + X_AAA_R)  # +30.4
X_DIV_C = 0.5 * (X_AA_R + X_AAA_L)   # +2.9

# Comb-Interlock Wall Groove & Tongue Tolerances
GROOVE_DEPTH = 2.40
FIT_COMB_OUT = 0.28                # Sliding fit on outer walls & groove height/depth
FIT_COMB_DIV = 0.30                # Sliding fit across 4.0 mm center divider core
TONGUE_PROTRUDE_OUT = GROOVE_DEPTH - FIT_COMB_OUT  # 2.12 mm
TONGUE_PROTRUDE_DIV = GROOVE_DEPTH - FIT_COMB_DIV  # 2.10 mm

# Master Depth (Y_asm) & Height (Z_asm) Layout
Y_CRADLE_FRONT = 0.0
Y_CRADLE_LIP_TOP = 2.8             # 2.8 mm thick front lip top; inner stop slopes 45 deg down to Y=8.6!
Y_CRADLE_RAMP_FOOT = 8.6           # Exact 45-deg concave stop ramp (0% print overhang!); AA rests at Yc=11.6 (back=18.85)
Y_BEZEL_FRONT = 20.0               # 1.15 mm clear in front of resting AA cell -> effortless vertical finger pick!
T_BEZEL = 4.4
Y_FRONT_IN = Y_BEZEL_FRONT + T_BEZEL  # 24.4 mm
T_REAR_WALL = 5.0
Y_BACK_IN = 94.5                   # Cavity depth D_cav = 70.1 mm (unchanged!)
Y_REAR_OUT = Y_BACK_IN + T_REAR_WALL  # 99.5 mm

H_VAULT = 118.0
Z_BEZEL_BOT = 22.0
Z_BEZEL_TOP = 108.5
Z_HOPPER_TOP = 113.80              # Stepped front hopper deck (< CADDY_Z_ASM=114.48 -> 100% collision-free caddy slide!)
FIT_BEZEL_SEAT = 0.28              # Perimeter & rear shadow-gap seat between Part 1 & Part 2

# Serpentine Gravity Ramp Parameters
THETA_DEG = 6.0
THETA_RAD = math.radians(THETA_DEG)
TAN_T = math.tan(THETA_RAD)
COS_T = math.cos(THETA_RAD)
SIN_T = math.sin(THETA_RAD)

RIB_HEIGHT = 0.80                  # Central anti-skew crown rib relief height
RIB_WIDTH_AA = 18.0
RIB_WIDTH_AAA = 14.0

# Side Low-Strain Cantilever Snap-Release Latches (L=25.5mm, h=1.55mm -> 0.35% strain, 3x Z-layer safety!)
LATCH_Z_BOT = 47.0
LATCH_Z_TOP = 56.5
FIT_LATCH = 0.26

# Top Recessed 45-Deg Dovetail Rails & Quick-Detach Dead-Battery Caddy
Z_RAIL_FLOOR = 114.20
Z_RAIL_TOP = H_VAULT               # 118.00 (3.80 mm rail depth -> 6.0 mm solid side rail cheeks!)
Y_RAIL_FRONT = 46.00               # 48.5 mm rail length leaving 21.6 mm open front-top hopper!
X_RAIL_BOT = 54.00                 # 108.0 mm wide at Z=114.20
X_RAIL_TOP = X_RAIL_BOT - (Z_RAIL_TOP - Z_RAIL_FLOOR)  # 50.20 mm (100.4 mm mouth)
FIT_DOVETAIL = 0.24                # Precision smooth-glide 0.24 mm perpendicular dovetail clearance!
CADDY_DEPTH = 48.0
CADDY_HEIGHT = 28.5
CADDY_Z_ASM = Z_RAIL_FLOOR + FIT_DOVETAIL   # 114.44 mm (0.64 mm clear above Z_HOPPER_TOP=113.80!)
CADDY_Y_BACK = Y_BACK_IN - FIT_DOVETAIL     # 94.26 mm
CADDY_Y_FRONT = CADDY_Y_BACK - CADDY_DEPTH  # 46.26 mm (21.86 mm clear open hopper behind front bezel!)

# Front Header Label Badge (Part 4) — Zero-Glue Rear-Insert Captive 45-Deg Self-Centering Plug!
BADGE_W = 96.0
BADGE_H = 14.4
BADGE_CORNER_R = 2.0
BADGE_BEVEL_D = 1.40               # Rear captive flange (98.8 x 17.2) tapers inward 45 deg to 96.0 x 14.4 -> 0% overhang!
BADGE_FLANGE_D = 1.60              # Sturdy 1.60 mm thick rear captive flange
BADGE_BODY_D = T_BEZEL             # 4.40 mm full faceplate depth (flush front Y=20.0 & flush rear Y=24.4 backstopped by Part 1!)
BADGE_EMBOSS_D = 1.20              # Proud 3D embossed lettering (projects forward to Y=18.80)
BADGE_Z_CENTER = 97.60             # Pocket Z=88.75..106.45 (>2.5 mm solid bridge above E2 & >2.0 mm below bezel top!)
FIT_BADGE = 0.25

RIFFS_CONSIDERED = [
    {
        "name": "Comb-Interlock Constant-Radius Anti-Jam FIFO Vault + Quick-Detach Top Dead-Battery Caddy",
        "hook": (
            "Splits Odd (rear housing) and Even (front bezel) serpentine tiers into a zero-overhang "
            "comb-interlock clamshell printed flat on rear/front faces (<2% overhangs, zero bridges), "
            "using Constant-Channel Wedge Baffles + concentric constant-radius turnarounds + central "
            "anti-skew crown ribs to eliminate double-stacking and diagonal jams, plus a 1-second "
            "slide-off rear-crown 'RECHARGE / DEAD' caddy leaving a permanent front-top fresh-load "
            "hopper and a zero-purge embossed AA/AAA badge. (Viral 98, Mechanical 98, Zero-Support Printability 95)"
        ),
        "score_100": 97,
    },
    {
        "name": "Side-Printed Modular Dovetail Bay Stacker (Split AA/AAA Pods + Bridge Caddy)",
        "hook": (
            "Splits AA and AAA bays into independent side-printed single-bay pods (0% overhang "
            "serpentine extrusions) joined laterally by sliding dovetail rails, closed by a snap-on "
            "louvered side cover and bridged by a top dead-battery tray—highly modular, but needs 5 "
            "larger parts, weakens lateral/wall-mount rigidity across the split seam, and crowds "
            "single-plate packing. (Viral 89, Mechanical 90, Zero-Support Printability 88)"
        ),
        "score_100": 89,
    },
    {
        "name": "Upright Monolithic 45-Deg Corbel Dual-Rail Skeleton Dispenser + Tester Dock",
        "hook": (
            "Prints a one-piece upright dual-bay body by replacing solid ramps with narrow left/right "
            "6.5 mm side rails supported underneath by 45-deg corbels plus a top caddy with voltage-tester "
            "dock—simple 1-piece shell, but 45-deg corbel thickness bloats tier height, open-center rails "
            "omit central anti-skew crown ribs (risking button-end drag), and enclosed interior blocks "
            "easy cleanout. (Viral 87, Mechanical 84, Zero-Support Printability 87)"
        ),
        "score_100": 86,
    },
]

RIFF_SUMMARY = (
    "Eliminates the two chronic failure modes of viral MakerWorld battery dispensers—diagonal corner "
    "wedging/double-stacking jams and support-scarred overhanging internal ramps—via a 4-part "
    "Comb-Interlock Constant-Radius Serpentine architecture (120.0 x 99.5 x 118.0 mm vault with stepped-out "
    "45-deg concave open finger-scoop front dispensing cradle + 28.5 mm top caddy; holds 19 AA + 27 AAA = 46 fresh cells "
    "plus 14 spent cells lying flat). Printing Part 1 flat on its rear wall (carrying Odd serpentine tiers) and Part 2 "
    "flat on its front faceplate (carrying Even serpentine tiers) turns every 6.0-deg gravity ramp into a "
    "nearly vertical extrusion (|nz|=0.105, <0.2% steep overhangs, zero mid-air bridges, zero supports), while "
    "triangular Constant-Channel Wedge Baffles eliminate the widening vertical void between opposing ramps so "
    "cylindrical cells can never pop upward or double-stack. Concentric turnaround arcs (R_outer = R_nose + D_ch: "
    "17.9 mm AA / 13.8 mm AAA) paired with 0.80 mm central anti-skew crown ribs lift battery terminals off layer "
    "seams and prevent button-terminal drag. Twin low-strain (0.35% max strain) side cantilever latches allow 2-second "
    "tool-free clamshell cleanout and reveal a two-tone alternating serpentine comb through 45-deg chevron side louver "
    "windows. A terraced front hopper deck lets the rear-crown 45-deg recessed dovetail-slide 'RECHARGE / DEAD' caddy "
    "glide straight forward one-handed with zero collision while leaving a permanently open 21.8 mm clear top-front "
    "fresh-load hopper (with an anti-double-stack AAA funnel throat), and a rear-insert 45-deg captive Header Label "
    "Badge delivers true 1.2 mm proud 3D embossed 'AA' / 'AAA' text trapped positively between bezel and divider with "
    "zero glue and zero AMS purge waste. All 4 single-island STLs pack cleanly onto ONE 256x256 mm plate and fit "
    "Bambu A1 Mini (all parts <= 123 mm), accompanied by a verified OpenSCAD Parametric Customizer."
)


# ===========================================================================
# 1. Exact Analytical Serpentine Kinematics & 2D/3D Geometry Primitives
# ===========================================================================
def compute_bay_serpentine(
    name: str,
    x_l: float,
    x_r: float,
    d_cell: float,
    l_cell: float,
    d_ch: float,
    r_nose: float,
    rib_w: float,
    z_e1_bot_at_front: float = Z_BEZEL_BOT,
) -> dict[str, Any]:
    """
    Compute exact G1-tangent-continuous 4-tier Constant-Channel serpentine parameters.
    Channel perpendicular height equals `d_ch` identically along EVERY ramp and EVERY
    180-deg concentric turnaround arc!
    """
    r_outer = r_nose + d_ch
    y_c_front = Y_FRONT_IN + r_outer
    y_c_rear = Y_BACK_IN - r_outer
    dy_c = y_c_rear - y_c_front
    assert dy_c > 15.0, f"Bay {name} cavity too shallow for turnarounds!"

    # Bottom Tier 0 floor height at Y = Y_FRONT_IN so E1 lower edge matches Z_BEZEL_BOT cleanly!
    z_floor0_front = z_e1_bot_at_front - d_ch / COS_T

    # Exact vertical tier pitch between consecutive turnaround centers
    dz_tier = dy_c * TAN_T + (2.0 * r_nose + d_ch) / COS_T

    # Turnaround centers (E1=Rear 1->0, O1=Front 2->1, E2=Rear 3->2)
    z_e1 = z_floor0_front + (y_c_rear - Y_FRONT_IN) * TAN_T + r_outer / COS_T
    z_o1 = z_e1 + dz_tier
    z_e2 = z_o1 + dz_tier

    # Verify E2 top at front faceplate stays safely below header badge window
    z_e2_top_front = z_e2 + r_nose / COS_T + (y_c_rear - Y_FRONT_IN) * TAN_T
    z_ceil3_rear_top = z_e2 + r_outer

    return {
        "name": name,
        "x_l": x_l,
        "x_r": x_r,
        "x_c": 0.5 * (x_l + x_r),
        "w_bay": x_r - x_l,
        "d_cell": d_cell,
        "l_cell": l_cell,
        "d_ch": d_ch,
        "r_nose": r_nose,
        "r_outer": r_outer,
        "rib_w": rib_w,
        "y_c_front": y_c_front,
        "y_c_rear": y_c_rear,
        "dy_c": dy_c,
        "dz_tier": dz_tier,
        "z_floor0_front": z_floor0_front,
        "z_e1": z_e1,
        "z_o1": z_o1,
        "z_e2": z_e2,
        "z_e2_top_front": z_e2_top_front,
        "z_ceil3_rear_top": z_ceil3_rear_top,
    }


BAY_AA = compute_bay_serpentine(
    name="AA",
    x_l=X_AA_L,
    x_r=X_AA_R,
    d_cell=14.5,
    l_cell=50.5,
    d_ch=15.4,
    r_nose=2.5,
    rib_w=RIB_WIDTH_AA,
    z_e1_bot_at_front=Z_BEZEL_BOT,
)

BAY_AAA = compute_bay_serpentine(
    name="AAA",
    x_l=X_AAA_L,
    x_r=X_AAA_R,
    d_cell=10.5,
    l_cell=44.5,
    d_ch=11.4,
    r_nose=2.4,
    rib_w=RIB_WIDTH_AAA,
    z_e1_bot_at_front=Z_BEZEL_BOT,
)


def ccw_cs(pts: list[tuple[float, float]]) -> mf.CrossSection:
    """Ensure counter-clockwise (positive signed area) 2D polygon for manifold3d.CrossSection."""
    area2 = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area2 += x0 * y1 - x1 * y0
    if area2 < 0.0:
        pts = list(reversed(pts))
    return mf.CrossSection([pts])


def extrude_yz_to_x(cs_yz: mf.CrossSection, x0: float, x1: float) -> mf.Manifold:
    """
    Extrude a 2D `mf.CrossSection` defined in `(Y_asm, Z_asm)` along `X_asm in [x0, x1]`.
    Mapping: local `(u, v, w)` with `u=Y, v=Z, w in [0, x1-x0]` -> world `(x0 + w, u, v)`.
    """
    assert x1 > x0 + 1e-5
    m = mf.Manifold.extrude(cs_yz, x1 - x0)
    # Apply exact linear transformation matrix (3x4 row-major: [x_out; y_out; z_out])
    # x_out = x0 + 1*w, y_out = 1*u, z_out = 1*v (det = +1 -> preserves outward orientation!)
    mat = np.array(
        [
            [0.0, 0.0, 1.0, x0],
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
        ],
        dtype=np.float64,
    )
    return m.transform(mat)


def extrude_xz_to_y(cs_xz: mf.CrossSection, y0: float, y1: float) -> mf.Manifold:
    """
    Extrude a 2D `mf.CrossSection` defined in `(X_asm, Z_asm)` along `Y_asm in [y0, y1]`.
    Mapping: local `(u=X, v=Z, w in [0, y1-y0])` -> world `(u, y1 - w, v)` (wait: check det!).
    Let's preserve det = +1: `(u, v, w) -> (u, y0 + w, -v)` has det=+1, OR flip v in CrossSection!
    Simpler: `(x_out = u, y_out = y1 - w, z_out = v)` has det = -1!
    Better: map `(u=X, v=-Z, w in [0, y1-y0])`? Or simply rotate X by -90 deg!
    Rotate local `(u, v, w)` by +90 deg around X: `(x, y, z) = (u, -w, v)` -> det = +1!
    Then translate `(0, y1, 0)` -> `y = y1 - w in [y0, y1]`, `x = u`, `z = v`!
    """
    assert y1 > y0 + 1e-5
    m = mf.Manifold.extrude(cs_xz, y1 - y0)
    # Local (u, v, w) -> (u, y1 - w, v) has det = det([[1,0,0],[0,0,-1],[0,1,0]]) = +1!
    mat = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, -1.0, y1],
            [0.0, 1.0, 0.0, 0.0],
        ],
        dtype=np.float64,
    )
    return m.transform(mat)


def rounded_rect_pts_2d(
    cx: float, cy: float, w: float, h: float, r: float, segs_per_corner: int = 8
) -> list[tuple[float, float]]:
    """Counter-clockwise 2D rounded rectangle polygon."""
    hw = 0.5 * w
    hh = 0.5 * h
    r = max(0.0, min(r, hw - 0.02, hh - 0.02))
    if r < 1e-4:
        return [
            (cx - hw, cy - hh),
            (cx + hw, cy - hh),
            (cx + hw, cy + hh),
            (cx - hw, cy + hh),
        ]
    corners = [
        (cx + hw - r, cy - hh + r, -0.5 * math.pi, 0.0),
        (cx + hw - r, cy + hh - r, 0.0, 0.5 * math.pi),
        (cx - hw + r, cy + hh - r, 0.5 * math.pi, math.pi),
        (cx - hw + r, cy - hh + r, math.pi, 1.5 * math.pi),
    ]
    pts: list[tuple[float, float]] = []
    for x0, y0, a0, a1 in corners:
        for i in range(segs_per_corner + 1):
            ang = a0 + (a1 - a0) * (i / segs_per_corner)
            pts.append((x0 + r * math.cos(ang), y0 + r * math.sin(ang)))
    return pts


def hull_prism_slices_xy(
    slices: list[tuple[float, list[tuple[float, float]]]],
) -> mf.Manifold:
    """
    Create a watertight stacked loft by unioning pairwise convex hulls of consecutive
    `(z, pts_xy)` horizontal cross-sections (exact 45-deg flares/chamfers with rounded corners!).
    """
    solids = []
    for (z0, p0), (z1, p1) in zip(slices[:-1], slices[1:]):
        pts3 = [[x, y, z0] for x, y in p0] + [[x, y, z1] for x, y in p1]
        solids.append(mf.Manifold.hull_points(pts3))
    return mf.Manifold.batch_boolean(solids, mf.OpType.Add) if len(solids) > 1 else solids[0]


def hull_prism_slices_xz(
    slices: list[tuple[float, list[tuple[float, float]]]],
) -> mf.Manifold:
    """
    Create a watertight loft along `Y_asm` from consecutive `(y, pts_xz)` slices!
    """
    solids = []
    for (y0, p0), (y1, p1) in zip(slices[:-1], slices[1:]):
        pts3 = [[x, y0, z] for x, z in p0] + [[x, y1, z] for x, z in p1]
        solids.append(mf.Manifold.hull_points(pts3))
    return mf.Manifold.batch_boolean(solids, mf.OpType.Add) if len(solids) > 1 else solids[0]


def make_even_wedge_cs_yz(
    y_root: float,
    y_c: float,
    z_c: float,
    r_nose: float,
    inset: float = 0.0,
    n_arc: int = 24,
) -> mf.CrossSection:
    """
    Exact 2D `(Y, Z)` cross-section of a Front-rooted Even Constant-Channel Wedge (`E1` or `E2`),
    optionally inset uniformly inward by `inset` (or expanded outward if `inset < 0`).
    """
    r = max(0.35, r_nose - inset)
    dy = y_c - y_root
    z_top_root = z_c + r / COS_T + dy * TAN_T
    z_bot_root = z_c - r / COS_T - dy * TAN_T

    phi_top = 0.5 * math.pi - THETA_RAD
    phi_bot = -0.5 * math.pi + THETA_RAD
    # CCW order: bottom-root -> nose arc (phi_bot -> phi_top) -> top-root
    pts: list[tuple[float, float]] = [(y_root, z_bot_root)]
    for i in range(n_arc + 1):
        ang = phi_bot + (phi_top - phi_bot) * (i / n_arc)
        pts.append((y_c + r * math.cos(ang), z_c + r * math.sin(ang)))
    pts.append((y_root, z_top_root))
    return mf.CrossSection([pts])


def make_odd_wedge_cs_yz(
    y_root: float,
    y_c: float,
    z_c: float,
    r_nose: float,
    inset: float = 0.0,
    n_arc: int = 24,
) -> mf.CrossSection:
    """
    Exact 2D `(Y, Z)` cross-section of a Rear-rooted Odd Constant-Channel Wedge (`O1`).
    """
    r = max(0.35, r_nose - inset)
    dy = y_root - y_c
    z_top_root = z_c + r / COS_T + dy * TAN_T
    z_bot_root = z_c - r / COS_T - dy * TAN_T

    phi_top = 0.5 * math.pi + THETA_RAD
    phi_bot = 1.5 * math.pi - THETA_RAD
    # CCW order: top-root -> nose arc (phi_top -> phi_bot) -> bottom-root
    pts: list[tuple[float, float]] = [(y_root, z_top_root)]
    for i in range(n_arc + 1):
        ang = phi_top + (phi_bot - phi_top) * (i / n_arc)
        pts.append((y_c + r * math.cos(ang), z_c + r * math.sin(ang)))
    pts.append((y_root, z_bot_root))
    return mf.CrossSection([pts])


def make_serpentine_air_channel_cs_yz(bay: dict[str, Any], floor_relief: float = 0.0) -> mf.CrossSection:
    """
    Construct the EXACT 2D `(Y, Z)` continuous serpentine air channel cross-section
    for a bay (Tier 0 -> Rear Turn 1->0 -> Tier 1 -> Front Turn 2->1 -> Tier 2 ->
    Rear Turn 3->2 -> Tier 3 + Front-Top Fresh-Load Hopper + Open Front Dispensing Tray).

    When `floor_relief = 0.0`: exact `d_ch` channel over the central anti-skew crown rib.
    When `floor_relief = 0.80`: lowers every ramp floor by 0.80 mm on the outer terminal wings
    so the battery's '+' button and '-' crimp float 0.80 mm clear of layer seams!
    """
    d_ch = bay["d_ch"]
    r_outer = bay["r_outer"]
    y_cf = bay["y_c_front"]
    y_cr = bay["y_c_rear"]
    z_e1 = bay["z_e1"]
    z_o1 = bay["z_o1"]
    z_e2 = bay["z_e2"]
    r_n = bay["r_nose"]

    def _corridor(y0: float, z_bot0: float, y1: float, slope: float, extra_bot: float = 0.0) -> mf.CrossSection:
        zb0 = z_bot0 - extra_bot
        zb1 = z_bot0 + (y1 - y0) * slope - extra_bot
        h_v = d_ch / COS_T
        zt0 = z_bot0 + h_v
        zt1 = z_bot0 + (y1 - y0) * slope + h_v
        return mf.CrossSection([[(y0, zb0), (y1, zb1), (y1, zt1), (y0, zt0)]])

    def _disk(yc: float, zc: float, r: float, n: int = 44) -> mf.CrossSection:
        return mf.CrossSection.circle(r, n).translate([yc, zc])

    # 1. Tier 0 straight corridor (from Y=Y_FRONT_IN to Rear Turnaround center y_cr)
    z0_f = bay["z_floor0_front"]
    c_t0 = _corridor(Y_FRONT_IN, z0_f, y_cr, +TAN_T, extra_bot=floor_relief)

    # 2. Front Open Dispensing Tray continuation (from Y_CRADLE_LIP_TOP=2.8 to Y_FRONT_IN=24.4)
    #    Smooth continuous 6-deg roll-out onto flat resting saddle at Y=8.6..12.0, rising at EXACT
    #    45.0-deg concave stop ramp from Y=8.6 (+floor_relief) up to Y=2.8 -> ZERO print overhang!
    y_flat_end = 12.0
    z_saddle_base = max(4.8, z0_f - (Y_FRONT_IN - y_flat_end) * TAN_T)
    z_saddle = z_saddle_base - floor_relief
    z_lip_crest = z_saddle_base + (Y_CRADLE_RAMP_FOOT - Y_CRADLE_LIP_TOP)  # z_saddle_base + 5.80 mm
    y_ramp_foot = Y_CRADLE_RAMP_FOOT + floor_relief
    c_cradle_open = mf.CrossSection(
        [
            [
                (Y_CRADLE_LIP_TOP, z_lip_crest),
                (y_ramp_foot, z_saddle),
                (y_flat_end, z_saddle),
                (Y_FRONT_IN + 1.0, z0_f + 1.0 * TAN_T - floor_relief),
                (Y_FRONT_IN + 1.0, Z_BEZEL_BOT + 0.2),
                (Y_BEZEL_FRONT + 0.15, Z_BEZEL_BOT + 0.2),
                (Y_BEZEL_FRONT + 0.15, H_VAULT + 6.0),
                (Y_CRADLE_LIP_TOP, H_VAULT + 6.0),
            ]
        ]
    )

    # 3. Rear Turnaround 1->0 (around E1)
    c_turn_r1 = _disk(y_cr, z_e1, r_outer)
    if floor_relief > 0:
        c_turn_r1 = c_turn_r1 + _disk(y_cr, z_e1 - floor_relief, r_outer - 0.15)

    # 4. Tier 1 straight corridor (Front -> Rear, floor = E1 top)
    z1_f = z_e1 + r_n / COS_T + (y_cr - y_cf) * TAN_T
    c_t1 = _corridor(y_cf, z1_f, y_cr, -TAN_T, extra_bot=floor_relief)

    # 5. Front Turnaround 2->1 (around O1)
    c_turn_f2 = _disk(y_cf, z_o1, r_outer)

    # 6. Tier 2 straight corridor (Rear -> Front, floor = O1 top)
    z2_f = z_o1 + r_n / COS_T
    c_t2 = _corridor(y_cf, z2_f, y_cr, +TAN_T, extra_bot=floor_relief)

    # 7. Rear Turnaround 3->2 (around E2)
    c_turn_r3 = _disk(y_cr, z_e2, r_outer)

    # 8. Tier 3 straight corridor (Front -> Rear, floor = E2 top)
    z3_f = z_e2 + r_n / COS_T + (y_cr - Y_FRONT_IN) * TAN_T
    c_t3 = _corridor(Y_FRONT_IN, z3_f, y_cr, -TAN_T, extra_bot=floor_relief)

    # 9. Front-Top Fresh-Load Hopper Entry Chute (open to sky Z=H_VAULT+6 above Tier 3!)
    #    AA bay: unobstructed throat Y in [24.4, 46.0] (21.6 mm < 2*14.5 = 29.0 mm -> single-file!)
    #    AAA bay: 45-deg rear guide funnel narrows throat from Y=46.0 at top down to Y=39.5 (15.1 mm < 2*10.5 = 21.0 mm!)
    #    Both throats include a smooth 2.5 mm 45-deg entry lead-in bevel meeting Tier 3 ceiling (0% overhang!).
    if bay["name"] == "AA":
        z_t3_ceil_hop = z3_f + d_ch / COS_T - (Y_RAIL_FRONT - Y_FRONT_IN) * TAN_T
        hopper_pts = [
            (Y_FRONT_IN, z3_f - floor_relief),
            (Y_RAIL_FRONT + 2.5, z3_f - (Y_RAIL_FRONT + 2.5 - Y_FRONT_IN) * TAN_T - floor_relief),
            (Y_RAIL_FRONT + 2.5, z_t3_ceil_hop - 2.5 * TAN_T),
            (Y_RAIL_FRONT, z_t3_ceil_hop + 2.5),
            (Y_RAIL_FRONT, H_VAULT + 6.0),
            (Y_FRONT_IN, H_VAULT + 6.0),
        ]
    else:
        y_aaa_throat = Y_FRONT_IN + 15.1  # 39.5 mm (15.1 mm single-file AAA throat!)
        z_t3_ceil_th = z3_f + d_ch / COS_T - (y_aaa_throat - Y_FRONT_IN) * TAN_T
        hopper_pts = [
            (Y_FRONT_IN, z3_f - floor_relief),
            (y_aaa_throat + 2.5, z3_f - (y_aaa_throat + 2.5 - Y_FRONT_IN) * TAN_T - floor_relief),
            (y_aaa_throat + 2.5, z_t3_ceil_th - 2.5 * TAN_T),
            (y_aaa_throat, z_t3_ceil_th + 2.5),
            (y_aaa_throat, 102.5),
            (Y_RAIL_FRONT, 109.0),
            (Y_RAIL_FRONT, H_VAULT + 6.0),
            (Y_FRONT_IN, H_VAULT + 6.0),
        ]
    c_hopper = mf.CrossSection([hopper_pts])

    # Union all corridor segments, then subtract the exact wedge islands so turnarounds are razor crisp!
    raw_air = c_t0 + c_cradle_open + c_turn_r1 + c_t1 + c_turn_f2 + c_t2 + c_turn_r3 + c_t3 + c_hopper

    # Note: Even wedges E1/E2 and Odd wedge O1 sit inside the turnaround centers!
    # For the pure air channel (what must stay empty of Part 1 AND Part 2), subtract O1, E1, E2!
    # Wait: E1/E2 belong to Part 2 (so Part 1 MUST also remove E1/E2's volume inside the bay!).
    # Therefore `raw_air` ALREADY includes the channel, and we handle Part 1 vs Part 2 ownership cleanly below!
    return raw_air


def make_part1_bay_cutout_cs_yz(bay: dict[str, Any], floor_relief: float = 0.0) -> mf.CrossSection:
    """
    2D `(Y, Z)` region that MUST BE EMPTY in Part 1 inside a bay:
    = Everything inside the serpentine cavity EXCEPT:
      - Bottom floor below Tier 0 & front cradle saddle
      - Odd Wedge O1 (merged with rear turnaround spandrel between E1 and E2)
      - Upper rear roof above Tier 3 & rear turnaround 3->2 (supporting top dovetail rails!)
    In other words: Part 1 keeps the rear wall, bottom floor, Odd wedge O1, rear turnaround concave scoops,
    and upper rear roof — and carves out the full air channel PLUS Part 2's Even wedges & Front Turnaround scoop!
    """
    air_cs = make_serpentine_air_channel_cs_yz(bay, floor_relief=floor_relief)

    # Also carve the volume occupied by Part 2's E1, E2, and Front Turnaround filler (Y = Y_BEZEL_FRONT..y_cr+r_n)
    # Specifically, everything inside the front bezel zone (`Y in [Y_BEZEL_FRONT, Y_FRONT_IN]`, `Z in [Z_BEZEL_BOT, Z_BEZEL_TOP]`)
    # plus Even wedges E1 and E2 and the front concave turnaround spandrels!
    e1_cs = make_even_wedge_cs_yz(Y_BEZEL_FRONT, bay["y_c_rear"], bay["z_e1"], bay["r_nose"], inset=-0.35)
    e2_cs = make_even_wedge_cs_yz(Y_BEZEL_FRONT, bay["y_c_rear"], bay["z_e2"], bay["r_nose"], inset=-0.35)
    # Front Turnaround spandrels (between Y=Y_BEZEL_FRONT and Front Turnaround circle O1)
    y_cf = bay["y_c_front"]
    z_o1 = bay["z_o1"]
    r_o = bay["r_outer"]
    front_spandrel_box = mf.CrossSection(
        [
            [
                (Y_BEZEL_FRONT, bay["z_e1"] - bay["r_nose"]),
                (y_cf + 0.5, bay["z_e1"] - bay["r_nose"]),
                (y_cf + 0.5, bay["z_e2"] + bay["r_nose"]),
                (Y_BEZEL_FRONT, bay["z_e2"] + bay["r_nose"]),
            ]
        ]
    )
    # Keep Part 1's Odd Wedge O1 strictly untouched!
    o1_keep = make_odd_wedge_cs_yz(Y_BACK_IN + 1.0, bay["y_c_front"], bay["z_o1"], bay["r_nose"], inset=0.0)
    if floor_relief > 0.0:
        # On outer terminal wings, lower ONLY the top rolling face of O1 by `floor_relief` (0.80 mm)
        # while ramping cleanly at EXACT 45 deg before the nose tangent (0.00% steep print overhang!)
        y_ramp0 = bay["y_c_front"] + 0.2
        y_ramp1 = y_ramp0 + floor_relief
        z_top_r0 = bay["z_o1"] + bay["r_nose"] / COS_T + (y_ramp0 - bay["y_c_front"]) * TAN_T
        z_top_r1 = bay["z_o1"] + bay["r_nose"] / COS_T + (y_ramp1 - bay["y_c_front"]) * TAN_T - floor_relief
        z_top_bk = bay["z_o1"] + bay["r_nose"] / COS_T + (Y_BACK_IN + 1.0 - bay["y_c_front"]) * TAN_T - floor_relief
        y_top_cut = [
            (y_ramp0, z_top_r0 + 0.1),
            (y_ramp1, z_top_r1),
            (Y_BACK_IN + 1.0, z_top_bk),
            (Y_BACK_IN + 1.0, z_top_bk + 4.0),
            (y_ramp0, z_top_r0 + 4.0),
        ]
        o1_keep = o1_keep - mf.CrossSection([y_top_cut])

    # Front bezel vertical clearance cutout (Z = Z_BEZEL_BOT - FIT_BEZEL_SEAT .. Z_BEZEL_TOP + FIT_BEZEL_SEAT, Y < Y_FRONT_IN)
    front_bezel_open = mf.CrossSection(
        [
            [
                (-2.0, Z_BEZEL_BOT - FIT_BEZEL_SEAT),
                (Y_FRONT_IN + 0.2, Z_BEZEL_BOT - FIT_BEZEL_SEAT),
                (Y_FRONT_IN + 0.2, H_VAULT + 6.0),
                (-2.0, H_VAULT + 6.0),
            ]
        ]
    )

    cut_cs = (air_cs + e1_cs + e2_cs + front_spandrel_box + front_bezel_open) - o1_keep
    return cut_cs


def make_comb_tongue_cs_yz(bay: dict[str, Any], wedge: str, expand: float = 0.0) -> mf.CrossSection:
    """
    2D `(Y, Z)` profile of the lateral comb-interlock alignment tongue for Even Wedge `E1` or `E2`.
    Inset 1.15 mm inside the wedge flanks (and clipped 3.5 mm shy of the thin nose tip) so
    Part 1's 2.40 mm groove stays 100% concealed inside the solid wedge body with ZERO
    breakthrough into the battery bays!
    When `expand > 0` (e.g. `0.28 mm`), builds the mating groove cutter in Part 1 walls,
    extended forward to `Y = Y_BEZEL_FRONT` so Part 2 slides smoothly straight in!
    """
    z_c = bay["z_e1"] if wedge == "E1" else bay["z_e2"]
    y_c = bay["y_c_rear"]
    r_n = bay["r_nose"]

    # Base tongue is inset 1.20 mm from wedge flanks, and clipped at Y_tip = y_c - 3.0
    inset = 1.20 - expand
    base = make_even_wedge_cs_yz(Y_BEZEL_FRONT if expand > 0 else Y_FRONT_IN - 0.2, y_c, z_c, r_n, inset=inset)

    y_tip = y_c - 3.0 + expand
    clip_box = mf.CrossSection(
        [
            [
                (Y_BEZEL_FRONT - 2.0, z_c - 30.0),
                (y_tip, z_c - 30.0),
                (y_tip, z_c + 30.0),
                (Y_BEZEL_FRONT - 2.0, z_c + 30.0),
            ]
        ]
    )
    cs = base ^ clip_box
    if expand > 0.0:
        # Also sweep the tongue front-ward so the wide front mouth opens cleanly to Y=Y_BEZEL_FRONT
        # Since wedge height increases monotonically toward -Y, the wedge itself IS already monotonic!
        pass
    return cs


# ===========================================================================
# 2. Helper: `@CosplayDad3D` Primary Armorer Shield Maker's Mark (`24 mm`)
# ===========================================================================
def build_maker_mark_cutter_bottom(
    cx: float = 0.0,
    cy: float = 58.0,
    shield_width_mm: float = 24.0,
    max_depth_mm: float = 0.70,
) -> mf.Manifold:
    """
    Build the official `@CosplayDad3D` Primary Armorer Shield (`COSPLAY / DAD 3D`)
    transverse 45-deg V-groove cutter oriented to deboss cleanly upward into the
    bottom base (`Z_asm = 0.0`, solid at `Z > 0`) of Part 1!
    """
    with tempfile.TemporaryDirectory(prefix="mw238_mark_") as tmp:
        cutter_stl = Path(tmp) / "mark_cutter.stl"
        maker_mark.write_vgroove_cutter_stl(
            out_stl=cutter_stl,
            kind="full",
            shield_width_mm=shield_width_mm,
            max_depth_mm=max_depth_mm,
            grid_step_mm=0.22,
            air_clearance_mm=0.55,
            back_cap_mm=1.60,
        )
        tm = trimesh.load_mesh(str(cutter_stl), force="mesh")
        m_raw = qa.verts_tris_to_manifold(
            np.asarray(tm.vertices, dtype=np.float64),
            np.asarray(tm.faces, dtype=np.int64),
            name="cosplaydad_maker_mark",
        )
    # Cutter local has solid in Z<0, air in Z>0. Rotate 180 deg around X -> grooves poke into Z>0!
    return m_raw.rotate([180.0, 0.0, 0.0]).translate([cx, cy, 0.0])


# ===========================================================================
# 3. PART 1 — Main Dual-Bay Serpentine FIFO Vault Housing (`MW_238_01`)
# ===========================================================================
def build_part_01_main_vault_housing() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build Part 1 in Assembled Coordinates `(X_asm, Y_asm, Z_asm)` AND Print-Bed Coordinates
    (flat on Rear Wall `Y_asm = 98.0 -> Z_print = 0.0`).
    """
    # 3A. Exterior Architectural Shell (with rounded corners, 1.6 mm chamfers & terraced front hopper!)
    #     - Rear Crown (`Y = Y_RAIL_FRONT .. Y_REAR_OUT`): full height `H_VAULT = 118.0 mm` carrying 45-deg dovetail rails!
    #     - Front Body (`Y = y_seat .. Y_RAIL_FRONT + 1.0`): stepped cleanly to `Z_HOPPER_TOP = 113.80 mm`
    #       (0.64 mm below Part 3's dovetail bottom -> 100% collision-free front slide-on/off + easier battery loading!)
    #     - Upper Front Hopper Rim (`Y = Y_BEZEL_FRONT .. y_seat + 1.5`, `Z = 108.78 .. 113.80`)
    #     - Lower Open 45-Deg Concave Dispensing Cradle Plinth (`Y = 0.0 .. y_seat + 1.5`, `Z = 0.0 .. 21.72`)
    r_ext = 4.0
    c_ext = 1.6
    y_seat = Y_FRONT_IN + FIT_BEZEL_SEAT  # 24.68 mm

    # Rear Crown Block (`Y = Y_RAIL_FRONT .. Y_REAR_OUT`, full height `118.0 mm`, 1.6 mm rear chamfer)
    rear_crown_slices = [
        (Y_RAIL_FRONT, rounded_rect_pts_2d(0.0, 0.5 * H_VAULT, W_TOTAL, H_VAULT, r_ext, 10)),
        (Y_REAR_OUT - c_ext, rounded_rect_pts_2d(0.0, 0.5 * H_VAULT, W_TOTAL, H_VAULT, r_ext, 10)),
        (
            Y_REAR_OUT,
            rounded_rect_pts_2d(
                0.0, 0.5 * H_VAULT, W_TOTAL - 2.0 * c_ext, H_VAULT - 2.0 * c_ext, max(1.0, r_ext - c_ext), 10
            ),
        ),
    ]
    m_rear_crown = hull_prism_slices_xz(rear_crown_slices)

    # Front Main Body (`Y = y_seat .. Y_RAIL_FRONT + 1.5`, stepped to `Z_HOPPER_TOP = 113.80`)
    front_body_slices = [
        (y_seat, rounded_rect_pts_2d(0.0, 0.5 * Z_HOPPER_TOP, W_TOTAL, Z_HOPPER_TOP, r_ext, 10)),
        (Y_RAIL_FRONT + 1.5, rounded_rect_pts_2d(0.0, 0.5 * Z_HOPPER_TOP, W_TOTAL, Z_HOPPER_TOP, r_ext, 10)),
    ]
    m_front_body = hull_prism_slices_xz(front_body_slices)

    # Upper hopper front frame (`Z = Z_BEZEL_TOP + FIT_BEZEL_SEAT .. Z_HOPPER_TOP`, `Y = Y_BEZEL_FRONT .. y_seat + 1.5`)
    z_up_bot = Z_BEZEL_TOP + FIT_BEZEL_SEAT  # 108.78 mm
    h_up = Z_HOPPER_TOP - z_up_bot           # 5.02 mm
    up_slices = [
        (
            Y_BEZEL_FRONT,
            rounded_rect_pts_2d(0.0, z_up_bot + 0.5 * h_up, W_TOTAL - 2.0, h_up - 0.8, 1.8, 8),
        ),
        (
            Y_BEZEL_FRONT + 1.0,
            rounded_rect_pts_2d(0.0, z_up_bot + 0.5 * h_up, W_TOTAL, h_up, 2.2, 8),
        ),
        (
            y_seat + 1.5,
            rounded_rect_pts_2d(0.0, z_up_bot + 0.5 * h_up, W_TOTAL, h_up, 2.2, 8),
        ),
    ]
    m_upper_rim = hull_prism_slices_xz(up_slices)

    # Forward-projecting Lower Open Dispensing Cradle Plinth (`Y = 0.0 .. y_seat + 1.5`, `Z = 0.0 .. Z_BEZEL_BOT - FIT_BEZEL_SEAT`)
    z_lo_top = Z_BEZEL_BOT - FIT_BEZEL_SEAT  # 21.72 mm
    lo_slices = [
        (
            0.0,
            rounded_rect_pts_2d(0.0, 0.5 * z_lo_top, W_TOTAL - 2.0 * c_ext, z_lo_top - 2.0 * c_ext, 2.2, 10),
        ),
        (
            c_ext,
            rounded_rect_pts_2d(0.0, 0.5 * z_lo_top, W_TOTAL, z_lo_top, r_ext, 10),
        ),
        (
            y_seat + 1.5,
            rounded_rect_pts_2d(0.0, 0.5 * z_lo_top, W_TOTAL, z_lo_top, r_ext, 10),
        ),
    ]
    m_lower_cradle = hull_prism_slices_xz(lo_slices)

    # Combine solid exterior shell (every step narrows as Z_print increases -> 0.00% overhang!)
    m_p1 = m_rear_crown + m_front_body + m_upper_rim + m_lower_cradle

    # 3B. Carve Both Constant-Channel Serpentine Bays (AA & AAA) with 0.80 mm Anti-Skew Crown Ribs!
    bay_cutters: list[mf.Manifold] = []
    for bay in (BAY_AA, BAY_AAA):
        xl, xr, xc = bay["x_l"], bay["x_r"], bay["x_c"]
        rw = bay["rib_w"]
        # Central crown rib zone: exact `d_ch` channel (`floor_relief = 0.0`)
        cs_center = make_part1_bay_cutout_cs_yz(bay, floor_relief=0.0)
        # Outer terminal-relief wings: `floor_relief = 0.80 mm` (keeps battery terminals lifted 0.80 mm!)
        cs_wing = make_part1_bay_cutout_cs_yz(bay, floor_relief=RIB_HEIGHT)

        x_rib_l = xc - 0.5 * rw
        x_rib_r = xc + 0.5 * rw
        bay_cutters.append(extrude_yz_to_x(cs_wing, xl, x_rib_l))
        bay_cutters.append(extrude_yz_to_x(cs_center, x_rib_l - 0.05, x_rib_r + 0.05))
        bay_cutters.append(extrude_yz_to_x(cs_wing, x_rib_r, xr))

        # Sculpted Ergonomic Front U-Scoop Finger Notch in the 45-deg front catch lip (`Y = -1..7.5`)!
        z_saddle_base = max(4.8, bay["z_floor0_front"] - (Y_FRONT_IN - 12.0) * TAN_T)
        z_lip_top = z_saddle_base + (Y_CRADLE_RAMP_FOOT - Y_CRADLE_LIP_TOP)  # Meets 45-deg inner ramp cleanly at Y=2.8!
        cs_front_trim = mf.CrossSection(
            [[(xl, z_lip_top), (xr, z_lip_top), (xr, z_lo_top + 2.0), (xl, z_lo_top + 2.0)]]
        )
        bay_cutters.append(extrude_xz_to_y(cs_front_trim, -1.0, Y_CRADLE_LIP_TOP + 0.25))

        # Smooth circular U-scoop notch dipped 2.4 mm below z_lip_top at bay center (extruded along Z_p1 -> 0% overhang!)
        r_scoop = 11.5 if bay["name"] == "AA" else 9.5
        z_scoop_c = z_lip_top + r_scoop - 2.4
        cs_scoop = mf.CrossSection.circle(r_scoop, 32).translate([xc, z_scoop_c])
        cs_scoop_clip = mf.CrossSection(
            [[(xl + 4.5, z_saddle_base + 2.2), (xr - 4.5, z_saddle_base + 2.2), (xr - 4.5, z_lo_top + 6.0), (xl + 4.5, z_lo_top + 6.0)]]
        )
        bay_cutters.append(extrude_xz_to_y(cs_scoop ^ cs_scoop_clip, -1.0, Y_CRADLE_RAMP_FOOT - 0.8))

    m_p1 = m_p1 - mf.Manifold.batch_boolean(bay_cutters, mf.OpType.Add)

    # 3C. Carve Internal 2.40 mm Comb-Alignment Wall Grooves (Left Wall, Center Divider Both Sides, Right Wall)
    groove_cutters: list[mf.Manifold] = []
    # AA grooves: Left outer wall [-55.90, -53.40] (0.28 fit), Divider AA side [-1.60, +0.90] (0.30 fit)
    for wedge_key in ("E1", "E2"):
        cs_g_aa_out = make_comb_tongue_cs_yz(BAY_AA, wedge_key, expand=FIT_COMB_OUT)
        cs_g_aa_div = make_comb_tongue_cs_yz(BAY_AA, wedge_key, expand=FIT_COMB_DIV)
        groove_cutters.append(extrude_yz_to_x(cs_g_aa_out, X_AA_L - GROOVE_DEPTH, X_AA_L + 0.4))
        groove_cutters.append(extrude_yz_to_x(cs_g_aa_div, X_AA_R - 0.4, X_AA_R + GROOVE_DEPTH))

        cs_g_aaa_div = make_comb_tongue_cs_yz(BAY_AAA, wedge_key, expand=FIT_COMB_DIV)
        cs_g_aaa_out = make_comb_tongue_cs_yz(BAY_AAA, wedge_key, expand=FIT_COMB_OUT)
        groove_cutters.append(extrude_yz_to_x(cs_g_aaa_div, X_AAA_L - GROOVE_DEPTH, X_AAA_L + 0.4))
        groove_cutters.append(extrude_yz_to_x(cs_g_aaa_out, X_AAA_R - 0.4, X_AAA_R + GROOVE_DEPTH))

    m_p1 = m_p1 - mf.Manifold.batch_boolean(groove_cutters, mf.OpType.Add)

    # 3D. Carve Top Recessed 45-Deg Female Dovetail Rails (`Y = Y_RAIL_FRONT .. Y_BACK_IN`, `Z = 114.2 .. 118.0`)
    #     PLUS Open Front-Top Fresh-Load Hopper Cutouts (`Y < Y_RAIL_FRONT` in stepped hopper rim)!
    #     Note: Rear stop wall stays SOLID at `Y = Y_BACK_IN .. Y_REAR_OUT` (94.5..99.5), AND front center divider
    #     stays intact at `Y = 24.68..46.0` (up to `Z = 113.80`) to positively backstop Part 4 Badge from behind!
    dt_pts_xz = [
        (-X_RAIL_BOT, Z_RAIL_FLOOR),
        (+X_RAIL_BOT, Z_RAIL_FLOOR),
        (+X_RAIL_TOP, Z_RAIL_TOP),
        (+X_RAIL_TOP, Z_RAIL_TOP + 3.0),
        (-X_RAIL_TOP, Z_RAIL_TOP + 3.0),
        (-X_RAIL_TOP, Z_RAIL_TOP),
    ]
    m_dovetail_cut = extrude_xz_to_y(mf.CrossSection([dt_pts_xz]), Y_RAIL_FRONT - 0.5, Y_BACK_IN)

    # Crisp 1.0 mm 45-deg front lead-in flare at rail mouth (`Y = Y_RAIL_FRONT .. Y_RAIL_FRONT + 1.0`)
    # Widens outward as Y decreases (+Z_p1 increases) -> upward-facing normal = 0.00% overhang!
    lead_slices = [
        (
            Y_RAIL_FRONT - 0.2,
            [
                (-X_RAIL_BOT - 1.2, Z_RAIL_FLOOR - 0.01),
                (+X_RAIL_BOT + 1.2, Z_RAIL_FLOOR - 0.01),
                (+X_RAIL_TOP + 1.2, Z_RAIL_TOP + 0.01),
                (+X_RAIL_TOP + 1.2, Z_RAIL_TOP + 3.0),
                (-X_RAIL_TOP - 1.2, Z_RAIL_TOP + 3.0),
                (-X_RAIL_TOP - 1.2, Z_RAIL_TOP + 0.01),
            ],
        ),
        (Y_RAIL_FRONT + 1.0, dt_pts_xz),
    ]
    m_dovetail_lead = hull_prism_slices_xz(lead_slices)

    # Open the Front-Top Hopper sky cutouts cleanly between Y = Y_BEZEL_FRONT and Y = Y_RAIL_FRONT
    # across the interior of both bays (leaving 6.5 mm outer walls + 8.8 mm center divider intact at Z<=113.80!)
    hopper_sky_aa = extrude_xz_to_y(
        mf.CrossSection([[(X_AA_L, 106.0), (X_AA_R, 106.0), (X_AA_R, H_VAULT + 4.0), (X_AA_L, H_VAULT + 4.0)]]),
        Y_BEZEL_FRONT - 1.0,
        Y_RAIL_FRONT + 0.5,
    )
    hopper_sky_aaa = extrude_xz_to_y(
        mf.CrossSection([[(X_AAA_L, 106.0), (X_AAA_R, 106.0), (X_AAA_R, H_VAULT + 4.0), (X_AAA_L, H_VAULT + 4.0)]]),
        Y_BEZEL_FRONT - 1.0,
        Y_RAIL_FRONT + 0.5,
    )
    m_p1 = m_p1 - (m_dovetail_cut + m_dovetail_lead + hopper_sky_aa + hopper_sky_aaa)

    # 3E. Carve Twin Side Low-Strain Cantilever Snap-Latch Catch Pockets (Left & Right Walls, Z=46.74..56.76)
    #     At Z in [46.74, 56.76] BOTH outer walls are 100% solid 6.5 mm (zero comb groove or louver conflict!).
    #     Outer track recessed 2.80 mm (`|X|=57.20..62.0`) from Y=Y_BEZEL_FRONT..60.5;
    #     Inner 45-deg barb catch pocket deepens to `|X|=55.95` (leaving 2.45 mm rock-solid wall!) at Y=47.5..56.5!
    latch_cutters: list[mf.Manifold] = []
    lz0 = LATCH_Z_BOT - FIT_LATCH
    lz1 = LATCH_Z_TOP + FIT_LATCH
    for sign in (-1.0, 1.0):
        x_in_ch = 57.20
        x_out_ch = 62.0
        if sign > 0:
            ch_pts_xy = [(x_in_ch, Y_BEZEL_FRONT - 1.0), (x_out_ch, Y_BEZEL_FRONT - 1.0), (x_out_ch, 60.5), (x_in_ch, 60.5)]
            pk_pts_xy = [
                (57.30, 47.40),
                (55.95, 48.75),
                (55.95, 55.25),
                (57.30, 56.60),
            ]
        else:
            ch_pts_xy = [(-x_out_ch, Y_BEZEL_FRONT - 1.0), (-x_in_ch, Y_BEZEL_FRONT - 1.0), (-x_in_ch, 60.5), (-x_out_ch, 60.5)]
            pk_pts_xy = [
                (-57.30, 56.60),
                (-55.95, 55.25),
                (-55.95, 48.75),
                (-57.30, 47.40),
            ]
        m_ch = mf.Manifold.extrude(ccw_cs(ch_pts_xy), lz1 - lz0).translate([0.0, 0.0, lz0])
        m_pk = mf.Manifold.extrude(ccw_cs(pk_pts_xy), lz1 - lz0).translate([0.0, 0.0, lz0])
        latch_cutters.extend([m_ch, m_pk])
    m_p1 = m_p1 - mf.Manifold.batch_boolean(latch_cutters, mf.OpType.Add)

    # 3F. Carve Side 45-Deg Chevron Charge-Level Louver Windows (Left & Right Outer Walls!)
    #     Every louver sits 100% inside open serpentine air AND maintains >= 2.0 mm solid plastic
    #     margin from every comb groove and side latch channel!
    louver_cutters: list[mf.Manifold] = []
    louver_specs_aa = [
        (57.5, 18.0, 11.5, 4.4),   # Tier 0 AA view window
        (57.5, 40.8, 10.5, 3.8),   # Tier 1 AA view window (2.1+ mm below latch pocket!)
        (57.5, 64.0, 10.5, 4.2),   # Tier 2 AA view window (3.0+ mm above latch pocket!)
        (57.5, 91.5, 10.5, 4.4),   # Tier 3 AA view window
    ]
    louver_specs_aaa = [
        (60.5, 20.0, 11.0, 4.0),   # Tier 0 AAA view
        (60.5, 40.2, 10.0, 3.5),   # Tier 1 AAA view (3.0+ mm below latch pocket!)
        (66.5, 62.5, 8.5, 3.4),    # Tier 2 AAA view (2.3+ mm above latch & 2.8+ mm below E2 groove!)
        (60.5, 83.8, 10.0, 3.6),   # Tier 3 AAA view (100% open air!)
    ]

    def _chevron_slot_cs_yz(yc: float, zc: float, hy: float, hz: float) -> mf.CrossSection:
        """
        6-sided hexagonal-chevron slot in (Y, Z) whose front (-Y, i.e. +Z_p1 roof!) and rear (+Y)
        ends taper at EXACT 45 deg -> 0.00% steep overhang in Part 1 print orientation!
        """
        pts = [
            (yc - hy, zc),
            (yc - hy + hz, zc - hz),
            (yc + hy - hz, zc - hz),
            (yc + hy, zc),
            (yc + hy - hz, zc + hz),
            (yc - hy + hz, zc + hz),
        ]
        return mf.CrossSection([pts])

    for yc, zc, hy, hz in louver_specs_aa:
        cs_lv = _chevron_slot_cs_yz(yc, zc, hy, hz)
        louver_cutters.append(extrude_yz_to_x(cs_lv, -62.0, X_AA_L + 0.5))
    for yc, zc, hy, hz in louver_specs_aaa:
        cs_lv = _chevron_slot_cs_yz(yc, zc, hy, hz)
        louver_cutters.append(extrude_yz_to_x(cs_lv, X_AAA_R - 0.5, 62.0))
    m_p1 = m_p1 - mf.Manifold.batch_boolean(louver_cutters, mf.OpType.Add)

    # 3G. Carve Dual Rear 45-Deg Pyramidal Keyhole Wall-Mount Slots (`0.00%` overhang, ZERO dovetail breach!)
    #     Placed in the thick solid upper rear crown (`X = ±35.0`, `Z = 94.0 .. 109.0 mm`):
    #       - Leaves 5.2 mm rock-solid roof below Top Dovetail Rail Floor (`Z_RAIL_FLOOR = 114.20 mm`)!
    #       - Leaves > 5.0 mm solid wall above AA/AAA rear turnaround apexes!
    #       - Deep end (`Y = 93.7 -> 89.5`) caps with an EXACT 45.0-deg pyramidal roof taper -> 0.00 mm^2 overhang!
    kh_cutters: list[mf.Manifold] = []
    for kx in (-35.0, +35.0):
        z_entry = 98.5
        z_top = 104.5
        z_mid = 0.5 * (z_entry + z_top)  # 101.5 mm
        # Lower circular entry bore (Ø9.0 mm) with 45-deg conical deep cap (`Y = 93.7 -> 89.5`, r=4.5 -> 0.3)!
        entry_slices = [
            (89.5, rounded_rect_pts_2d(kx, z_entry, 0.6, 0.6, 0.28, 12)),
            (93.7, rounded_rect_pts_2d(kx, z_entry, 9.0, 9.0, 4.45, 16)),
            (Y_REAR_OUT + 0.5, rounded_rect_pts_2d(kx, z_entry, 9.0, 9.0, 4.45, 16)),
        ]
        kh_cutters.append(hull_prism_slices_xz(entry_slices))

        # Upper screw-head pocket + 45-deg front neck transition + 45-deg deep pyramidal roof cap!
        # Head pocket: 9.0 x 15.0 (Z=94.0..109.0) at Y=93.7..95.3
        # Deep 45-deg cap: tapers 4.2 mm per side over dy=4.2 mm (Y=93.7 -> 89.5) to 0.6 x 6.6 ridge!
        # Front 45-deg transition: tapers 2.2 mm per side over dy=2.2 mm (Y=95.3 -> 97.5) to 4.6 x 10.6 neck!
        cap_ridge = rounded_rect_pts_2d(kx, z_mid, 0.6, 6.6, 0.28, 8)
        head_rect = rounded_rect_pts_2d(kx, z_mid, 9.0, 15.0, 4.45, 12)
        neck_rect = rounded_rect_pts_2d(kx, z_mid, 4.6, 10.6, 2.25, 10)
        kh_slices = [
            (89.5, cap_ridge),
            (93.7, head_rect),
            (95.3, head_rect),
            (97.5, neck_rect),
            (Y_REAR_OUT + 0.5, neck_rect),
        ]
        kh_cutters.append(hull_prism_slices_xz(kh_slices))
    m_p1 = m_p1 - mf.Manifold.batch_boolean(kh_cutters, mf.OpType.Add)

    # 3H. Embed Official `@CosplayDad3D` Primary Armorer Shield (`24.0 mm` wide, `0.70 mm` deboss)
    #     on the flat bottom base (`Z_asm = 0.0`, centered at `X = 0.0, Y_asm = 58.0`)!
    m_mark = build_maker_mark_cutter_bottom(cx=0.0, cy=58.0, shield_width_mm=24.0, max_depth_mm=0.70)
    m_p1 = m_p1 - m_mark

    # 3I. Transform to Print-Bed Pose (flat on Rear Wall `Y_asm = 98.0 -> Z_print = 0.0`)
    #     Rotate -90 deg around X: `(x, y, z) -> (x, z, -y)` -> Y_asm=98 becomes Z=-98, grounded to Z=0!
    m_p1_print = qa.ground_manifold(m_p1.rotate([-90.0, 0.0, 0.0]), center_xy=True)
    return m_p1, m_p1_print


# ===========================================================================
# 4. PART 2 — Front Bezel Comb Retainer (`MW_238_02`)
# ===========================================================================
def build_part_02_front_bezel() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build Part 2 (Front Faceplate + Interlocking Even Wedges E1/E2 + Concave Front
    Turnaround Scoops + 0.80 mm Anti-Skew Crown Ribs + 2.12 mm Lateral Comb Tongues +
    Twin Side Cantilever Snap-Release Latches + Header Badge 45-Deg Through-Window)
    in Assembled Pose AND Print-Bed Pose (flat on Front Faceplate, rotated 90 deg for
    optimal single-plate packing!).
    """
    h_bez = Z_BEZEL_TOP - Z_BEZEL_BOT  # 86.50 mm
    zc_bez = 0.5 * (Z_BEZEL_BOT + Z_BEZEL_TOP)  # 65.25 mm

    # 4A. Chamfered Front Faceplate (`Y_asm in [18.50, 22.90]`, `X in [-60, +60]`, `Z in [22.0, 108.5]`)
    c_f = 1.2
    fp_slices = [
        (
            Y_BEZEL_FRONT,
            rounded_rect_pts_2d(0.0, zc_bez, W_TOTAL - 2.0 * c_f, h_bez - 2.0 * c_f, 2.6, 10),
        ),
        (
            Y_BEZEL_FRONT + c_f,
            rounded_rect_pts_2d(0.0, zc_bez, W_TOTAL, h_bez, 3.8, 10),
        ),
        (
            Y_FRONT_IN,
            rounded_rect_pts_2d(0.0, zc_bez, W_TOTAL, h_bez, 3.8, 10),
        ),
    ]
    m_p2 = hull_prism_slices_xz(fp_slices)

    # 4B. Interlocking Even Constant-Channel Wedge Baffles (`E1`, `E2`) + Seamless Front Turnaround
    #     Concave Scoops + 0.80 mm Central Anti-Skew Crown Ribs + 2.12 mm Lateral Alignment Tongues!
    bezel_adds: list[mf.Manifold] = []
    for bay, prot_l, prot_r in (
        (BAY_AA, TONGUE_PROTRUDE_OUT, TONGUE_PROTRUDE_DIV),
        (BAY_AAA, TONGUE_PROTRUDE_DIV, TONGUE_PROTRUDE_OUT),
    ):
        xl = bay["x_l"] + FIT_COMB_OUT
        xr = bay["x_r"] - (FIT_COMB_DIV if bay["name"] == "AA" else FIT_COMB_OUT)
        if bay["name"] == "AAA":
            xl = bay["x_l"] + FIT_COMB_DIV
        xc = bay["x_c"]
        rw = bay["rib_w"]
        x_rib_l = xc - 0.5 * rw
        x_rib_r = xc + 0.5 * rw

        # Build the 2D `(Y, Z)` solid profile of Part 2 inside this bay:
        # = (Even Wedge E1) + (Even Wedge E2) + (Front Turnaround 2->1 concave spandrels at Y=Y_FRONT_IN..y_cf)
        #   MINUS the Front Turnaround circle `R_outer` around `(y_cf, z_o1)`!
        cs_e1 = make_even_wedge_cs_yz(Y_FRONT_IN - 0.5, bay["y_c_rear"], bay["z_e1"], bay["r_nose"], inset=0.0)
        cs_e2 = make_even_wedge_cs_yz(Y_FRONT_IN - 0.5, bay["y_c_rear"], bay["z_e2"], bay["r_nose"], inset=0.0)

        # Front Turnaround 2->1 Concave Scoop: fills triangular spandrels at top & bottom of front turnaround
        y_cf = bay["y_c_front"]
        z_o1 = bay["z_o1"]
        r_o = bay["r_outer"]
        turn_disk = mf.CrossSection.circle(r_o, 44).translate([y_cf, z_o1])
        # Spandrel bounding box spanning from E1 centerline up to E2 centerline, Y in [Y_FRONT_IN-0.5, y_cf]
        spandrel_box = mf.CrossSection(
            [
                [
                    (Y_FRONT_IN - 0.5, bay["z_e1"]),
                    (y_cf, bay["z_e1"]),
                    (y_cf, bay["z_e2"]),
                    (Y_FRONT_IN - 0.5, bay["z_e2"]),
                ]
            ]
        )
        # Subtract the air corridors of Tier 1 & Tier 2 + turnaround disk so ONLY the exact G1-tangent spandrels remain!
        air_cs = make_serpentine_air_channel_cs_yz(bay, floor_relief=0.0)
        cs_front_spandrels = spandrel_box - air_cs - turn_disk
        # Clip cleanly inside faceplate Z bounds so nothing sticks below Z_BEZEL_BOT or above E2
        clip_z = mf.CrossSection(
            [
                [
                    (Y_FRONT_IN - 0.5, Z_BEZEL_BOT + 0.05),
                    (Y_BACK_IN, Z_BEZEL_BOT + 0.05),
                    (Y_BACK_IN, bay["z_e2_top_front"] + 0.5),
                    (Y_FRONT_IN - 0.5, bay["z_e2_top_front"] + 0.5),
                ]
            ]
        )
        cs_center_solid = (cs_e1 + cs_e2 + cs_front_spandrels) ^ clip_z

        # Outer terminal-relief wings: relieve the TOP rolling faces of E1 and E2 by RIB_HEIGHT (0.80 mm)
        # while ramping cleanly at EXACT 45 deg before the rounded nose tangent -> 0.00% steep overhang!
        wing_relief_cuts = []
        for z_c in (bay["z_e1"], bay["z_e2"]):
            y_ramp0 = bay["y_c_rear"] - 1.0
            y_ramp1 = y_ramp0 + RIB_HEIGHT
            z_top_f = z_c + bay["r_nose"] / COS_T + (bay["y_c_rear"] - Y_FRONT_IN) * TAN_T
            z_top_r0 = z_c + bay["r_nose"] / COS_T + (bay["y_c_rear"] - y_ramp0) * TAN_T
            z_top_r1 = z_c + bay["r_nose"] / COS_T + (bay["y_c_rear"] - y_ramp1) * TAN_T
            wing_relief_cuts.append(
                mf.CrossSection(
                    [
                        [
                            (Y_FRONT_IN - 0.5, z_top_f - RIB_HEIGHT),
                            (y_ramp0, z_top_r0 - RIB_HEIGHT),
                            (y_ramp1, z_top_r1 + 0.1),
                            (y_ramp1, z_top_r1 + 4.0),
                            (Y_FRONT_IN - 0.5, z_top_f + 4.0),
                        ]
                    ]
                )
            )
        cs_wing_solid = cs_center_solid - wing_relief_cuts[0] - wing_relief_cuts[1]

        bezel_adds.append(extrude_yz_to_x(cs_wing_solid, xl, x_rib_l + 0.02))
        bezel_adds.append(extrude_yz_to_x(cs_center_solid, x_rib_l, x_rib_r))
        bezel_adds.append(extrude_yz_to_x(cs_wing_solid, x_rib_r - 0.02, xr))

        # Lateral 2.12 / 2.10 mm Comb-Alignment Tongues extending into Part 1's 2.40 mm wall grooves!
        for wedge_key in ("E1", "E2"):
            cs_tongue = make_comb_tongue_cs_yz(bay, wedge_key, expand=0.0)
            bezel_adds.append(extrude_yz_to_x(cs_tongue, bay["x_l"] - prot_l, bay["x_r"] + prot_r))

    # 4C. Twin Side Low-Strain Cantilever Snap-Release Latches (`Z_asm in [47.0, 56.5]`, Left & Right sides!)
    #     Engineered specifically for Z-axis printed PLA:
    #       - Beam length L = 25.4 mm, thickness h = 1.55 mm (4 solid perimeters), 45-deg root stress fillet,
    #         barb snap deflection delta = 0.99 mm -> max root strain = 0.35% (>3x safety factor in Z-tension!).
    #       - Part 1 catch pocket: front 45-deg wall |x| + y = 104.70, floor |x| = 55.95, rear wall y - |x| = -0.70.
    #       - Uniform 0.26 mm perpendicular clearance in seated pose + 45-deg sloped ramps (0.00% overhang!).
    for sign in (-1.0, 1.0):
        pts_pos = [
            (57.40, Y_BEZEL_FRONT + 2.5),  # Rooted solidly inside front faceplate with 45-deg root fillet!
            (59.70, Y_BEZEL_FRONT + 2.5),
            (59.70, 55.60),
            (60.70, 56.60),                # 45-deg flared ergonomic thumb-release ear (0% overhang!)
            (60.70, 59.40),
            (59.90, 60.00),                # Rounded rear tip (0.50 mm clear of Y=60.5 pocket end!)
            (58.15, 60.00),
            (58.15, 56.54),
            (56.21, 54.60),                # Rear 45-deg auto-click lead-in flank
            (56.21, 48.86),                # Flat barb crest (0.26 mm clear of 55.95 pocket floor!)
            (58.15, 46.92),                # Front 45-deg barb retention flank (0.26 mm perp clearance!)
            (58.15, 25.10),                # End of 45-deg root stress-relief fillet
            (57.40, 24.35),                # Start of 45-deg root stress-relief fillet at rear of faceplate
        ]
        if sign > 0:
            pts_xy = pts_pos
        else:
            pts_xy = [(-x, y) for x, y in reversed(pts_pos)]
        m_arm = mf.Manifold.extrude(ccw_cs(pts_xy), LATCH_Z_TOP - LATCH_Z_BOT).translate(
            [0.0, 0.0, LATCH_Z_BOT]
        )
        bezel_adds.append(m_arm)

    m_p2 = m_p2 + mf.Manifold.batch_boolean(bezel_adds, mf.OpType.Add)

    # 4D. Carve Upper Header Label Badge Rear-Insert Captive 45-Deg Window!
    #     Window widens OUTWARD toward rear (+Y_asm = +Z_p2) at 45 deg -> 0.00% overhang on BOTH Part 2 & Part 4!
    #     Part 4 drops in from the back of Part 2, stops dead flush on the 45-deg bevel (CANNOT fall out front!),
    #     and is positively backstopped (0.28 mm gap!) by Part 1's center divider when latched -> ZERO GLUE NEEDED!
    w_win_f = BADGE_W + 2.0 * FIT_BADGE
    h_win_f = BADGE_H + 2.0 * FIT_BADGE
    r_win_f = BADGE_CORNER_R + FIT_BADGE
    w_win_r = BADGE_W + 2.0 * BADGE_BEVEL_D + 2.0 * FIT_BADGE
    h_win_r = BADGE_H + 2.0 * BADGE_BEVEL_D + 2.0 * FIT_BADGE
    r_win_r = BADGE_CORNER_R + 0.6 + FIT_BADGE

    y_bevel_f_badge = Y_BEZEL_FRONT + (BADGE_BODY_D - BADGE_FLANGE_D - BADGE_BEVEL_D)  # 21.40
    y_bevel_r_badge = Y_BEZEL_FRONT + (BADGE_BODY_D - BADGE_FLANGE_D)                  # 22.80
    dy_shift = FIT_BADGE * (math.sqrt(2.0) - 1.0)
    y_tap0 = y_bevel_f_badge - dy_shift
    y_tap1 = y_bevel_r_badge - dy_shift

    win_slices = [
        (Y_BEZEL_FRONT - 0.5, rounded_rect_pts_2d(0.0, BADGE_Z_CENTER, w_win_f, h_win_f, r_win_f, 10)),
        (y_tap0, rounded_rect_pts_2d(0.0, BADGE_Z_CENTER, w_win_f, h_win_f, r_win_f, 10)),
        (y_tap1, rounded_rect_pts_2d(0.0, BADGE_Z_CENTER, w_win_r, h_win_r, r_win_r, 10)),
        (Y_FRONT_IN + 0.5, rounded_rect_pts_2d(0.0, BADGE_Z_CENTER, w_win_r, h_win_r, r_win_r, 10)),
    ]
    m_badge_win = hull_prism_slices_xz(win_slices)

    # 4E. Carve Front Vertical Charge-Gauge Sight Slots (centered on AA & AAA front turnarounds!)
    #     Capsule-ended vertical slots with crisp 1.0 mm 45-deg front chamfers (0% overhang in Z_p2!)
    sight_cutters: list[mf.Manifold] = []
    for bay, slot_w, z0, z1 in (
        (BAY_AA, 10.0, 44.0, 65.5),
        (BAY_AAA, 8.5, 41.5, 61.5),
    ):
        xc = bay["x_c"]
        zc_s = 0.5 * (z0 + z1)
        sh = z1 - z0
        r_s = 0.5 * slot_w - 0.05
        cs_slot = mf.CrossSection([rounded_rect_pts_2d(xc, zc_s, slot_w, sh, r_s, 10)])
        sight_cutters.append(extrude_xz_to_y(cs_slot, Y_BEZEL_FRONT - 0.5, Y_FRONT_IN + 8.5))
        ch_slices = [
            (Y_BEZEL_FRONT - 0.2, rounded_rect_pts_2d(xc, zc_s, slot_w + 2.0, sh + 2.0, r_s + 1.0, 10)),
            (Y_BEZEL_FRONT + 0.9, rounded_rect_pts_2d(xc, zc_s, slot_w, sh, r_s, 10)),
        ]
        sight_cutters.append(hull_prism_slices_xz(ch_slices))

    # Crisp 45-deg V-grooves flanking center divider on front faceplate (sharp 0.10 mm apex -> 0.00% overhang!)
    for gx in (-4.8, +10.6):
        g_slices = [
            (Y_BEZEL_FRONT - 0.15, rounded_rect_pts_2d(gx, 56.0, 1.80, 54.0, 0.85, 6)),
            (Y_BEZEL_FRONT + 0.70, rounded_rect_pts_2d(gx, 56.0, 0.10, 52.3, 0.04, 6)),
        ]
        sight_cutters.append(hull_prism_slices_xz(g_slices))

    m_p2 = m_p2 - m_badge_win - mf.Manifold.batch_boolean(sight_cutters, mf.OpType.Add)

    # 4F. Transform to Print-Bed Pose:
    #     1) Rotate +90 deg around X: `(x, y, z) -> (x, -z, y)` -> Front faceplate (`Y_asm=18.5`) on Z=0!
    #     2) Rotate +90 deg around Z: swaps X (120 mm) and Y (86.5 mm) -> `86.5 x 120.0 x 63.1 mm` on bed
    #        for compact side-by-side single-plate packing next to Part 1 (`120.0 x 118.0 mm`)!
    m_p2_print = qa.ground_manifold(
        m_p2.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0]),
        center_xy=True,
    )
    return m_p2, m_p2_print


# ===========================================================================
# 5. PART 3 — Quick-Detach Top Dead-Battery Caddy (`MW_238_03`)
# ===========================================================================
def build_part_03_dead_battery_caddy() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build Part 3 (Quick-Detach 'RECHARGE / DEAD' Top Caddy) in Print-Bed Pose
    (grounded at Z_p3 = 0..28.5 mm) AND Assembled Pose (seated in Part 1's rear-crown
    45-deg dovetail rails at Y_asm = 46.26..94.26, Z_asm = 114.44..142.94 mm!).
    Enforces >= 3.20 mm minimum wall thickness everywhere AND true flat-bottom full-length
    pockets (52.4 mm AA / 46.6 mm AAA) so spent cells rest flat on tailored anti-rattle saddles!
    """
    # Compute exact 45-deg male dovetail foot widths for uniform 0.240 mm perpendicular clearance!
    c_foot = X_RAIL_BOT - FIT_DOVETAIL * math.sqrt(2.0)  # 53.6606
    z_p3_neck = (Z_RAIL_TOP + 0.30) - CADDY_Z_ASM        # 3.86 mm (0.30 mm above rail top lip!)
    x_foot_bot = c_foot - (CADDY_Z_ASM - Z_RAIL_FLOOR)   # 53.421 mm (base width = 106.84 mm)
    x_foot_neck = c_foot - ((Z_RAIL_TOP + 0.30) - Z_RAIL_FLOOR)  # 49.561 mm (neck width = 99.12 mm)

    # Outward 45-deg flare from neck (`|X|=49.561` at `Z_p3=3.86`) to full `|X|=60.0` at `Z_p3=14.30 mm`!
    z_p3_flare_top = z_p3_neck + (0.5 * W_TOTAL - x_foot_neck)  # 14.299 mm
    assert z_p3_flare_top < CADDY_HEIGHT - 4.0

    d = CADDY_DEPTH  # 48.0 mm
    r_c = 4.0

    # Build outer caddy shell via stacked horizontal rounded-rectangle hull slices (100% <= 45 deg slopes!)
    outer_slices = [
        (0.0, rounded_rect_pts_2d(0.0, 0.0, 2.0 * x_foot_bot, d, 3.0, 10)),
        (z_p3_neck, rounded_rect_pts_2d(0.0, 0.0, 2.0 * x_foot_neck, d, 2.6, 10)),
        (z_p3_flare_top, rounded_rect_pts_2d(0.0, 0.0, W_TOTAL, d, r_c, 10)),
        (CADDY_HEIGHT - 1.5, rounded_rect_pts_2d(0.0, 0.0, W_TOTAL, d, r_c, 10)),
        (CADDY_HEIGHT, rounded_rect_pts_2d(0.0, 0.0, W_TOTAL - 3.0, d - 3.0, r_c - 1.2, 10)),
    ]
    m_caddy = hull_prism_slices_xy(outer_slices)

    # Add Twin 45-Deg Supported Ergonomic Side Finger-Grip Ribs (`|X| = 60.0 -> 61.5`, `Z_p3 = 17.5..26.5`)!
    # Works effortlessly one-handed both on a desk AND flush wall-mounted (rear stays 100% flush!)
    grip_solids: list[mf.Manifold] = []
    for sign in (-1.0, 1.0):
        gx_in = sign * (0.5 * W_TOTAL - 0.6)
        gx_out = sign * (0.5 * W_TOTAL + 1.5)
        cx_in = sign * (0.5 * W_TOTAL - 0.3)
        cx_out = sign * (0.5 * W_TOTAL + 0.45)
        w_in = 1.2
        w_out = 2.7
        g_slices = [
            (17.5, rounded_rect_pts_2d(cx_in, 0.0, w_in, 24.0, 0.5, 6)),
            (19.6, rounded_rect_pts_2d(cx_out, 0.0, w_out, 26.0, 1.1, 6)),
            (25.0, rounded_rect_pts_2d(cx_out, 0.0, w_out, 26.0, 1.1, 6)),
            (26.5, rounded_rect_pts_2d(cx_in, 0.0, w_in, 24.0, 0.5, 6)),
        ]
        grip_solids.append(hull_prism_slices_xy(g_slices))
    m_caddy = m_caddy + mf.Manifold.batch_boolean(grip_solids, mf.OpType.Add)

    # Carve Dual Full-Length Flat-Bottom Dead-Battery Pockets (`Z_floor = 9.0 mm`, wall >= 3.20 mm EVERYWHERE!):
    #   - At Z=9.00: outer shell |X| = 54.70 mm. Inner pockets span |X| <= 51.50 -> 3.20 mm solid wall!
    #   - Left DEAD AA Pocket: X in [-51.50, +0.90] (52.40 mm wide at floor -> 50.5 mm AA lies 100% FLAT!)
    #     flaring parallel to the outer 45-deg wall to X in [-56.20, +0.90] at Z=14.30 (wall stays >= 3.20 mm!)
    #   - Center Divider: X in [+0.90, +4.90] (4.00 mm rock-solid divider!)
    #   - Right DEAD AAA Pocket: X in [+4.90, +51.50] (46.60 mm wide at floor -> 44.5 mm AAA lies 100% FLAT!)
    #     flaring parallel to the outer 45-deg wall to X in [+4.90, +56.20] at Z=14.30 (wall stays >= 3.20 mm!)
    z_floor = 9.0
    y_pkt_in = d - 7.0  # 41.0 mm clear front-to-back (3.5 mm front & rear walls; fits 2 AA rows / 3 AAA rows!)
    pkt_aa_slices = [
        (z_floor, rounded_rect_pts_2d(-25.30, 0.0, 52.40, y_pkt_in, 2.2, 8)),
        (z_p3_flare_top, rounded_rect_pts_2d(-27.65, 0.0, 57.10, y_pkt_in, 2.8, 8)),
        (CADDY_HEIGHT + 2.0, rounded_rect_pts_2d(-27.65, 0.0, 57.10, y_pkt_in, 2.8, 8)),
    ]
    pkt_aaa_slices = [
        (z_floor, rounded_rect_pts_2d(+28.20, 0.0, 46.60, y_pkt_in, 2.2, 8)),
        (z_p3_flare_top, rounded_rect_pts_2d(+30.55, 0.0, 51.30, y_pkt_in, 2.8, 8)),
        (CADDY_HEIGHT + 2.0, rounded_rect_pts_2d(+30.55, 0.0, 51.30, y_pkt_in, 2.8, 8)),
    ]
    m_pkt_aa = hull_prism_slices_xy(pkt_aa_slices)
    m_pkt_aaa = hull_prism_slices_xy(pkt_aaa_slices)

    # Ergonomic U-finger scoop dip in the center divider so grabbing dead cells is effortless!
    cs_div_scoop = mf.CrossSection.circle(9.0, 28).translate([0.0, CADDY_HEIGHT + 2.5])
    m_div_scoop = extrude_yz_to_x(cs_div_scoop, -1.0, +6.5)
    m_caddy = m_caddy - m_pkt_aa - m_pkt_aaa - m_div_scoop

    # Add Tailored Anti-Rattle Saddle Ridges on BOTH flat pocket floors:
    #   - Left DEAD AA bay: 2 dedicated 16.5 mm valleys (ridges at Y=-16.5, 0.0, +16.5 -> AA cells nest at Y=±8.25!)
    #   - Right DEAD AAA bay: 3 dedicated 11.6 mm valleys (ridges at Y=-17.5, -5.8, +5.8, +17.5 -> AAA cells at -11.65, 0, +11.65!)
    saddle_ridges: list[mf.Manifold] = []
    for x0_r, x1_r, ry_list in (
        (-50.2, -0.4, (-16.5, 0.0, +16.5)),
        (+6.2, +50.2, (-17.5, -5.8, +5.8, +17.5)),
    ):
        for ry in ry_list:
            r_pts_yz = [
                (ry - 1.8, z_floor - 0.5),
                (ry + 1.8, z_floor - 0.5),
                (ry + 0.4, z_floor + 1.4),
                (ry - 0.4, z_floor + 1.4),
            ]
            saddle_ridges.append(extrude_yz_to_x(mf.CrossSection([r_pts_yz]), x0_r, x1_r))
    m_caddy = m_caddy + mf.Manifold.batch_boolean(saddle_ridges, mf.OpType.Add)

    # Carve crisp shallow 0.55 mm recessed 'RECHARGE | DEAD' callout onto the upper front vertical face!
    with bd.BuildPart() as bp_txt:
        with bd.BuildSketch(bd.Plane.XZ.offset(-0.5 * d - 0.4)):
            bd.Text(
                "RECHARGE  |  DEAD",
                font_size=6.2,
                font="Bahnschrift",
                font_style=bd.FontStyle.BOLD,
                align=(bd.Align.CENTER, bd.Align.CENTER),
            )
        bd.extrude(amount=0.95)  # Cuts crisp 0.55 mm into the -Y front wall!
    m_txt = qa.bd_to_manifold(bp_txt.part, tol=0.04, ang_tol=0.14, name="caddy_front_text")
    bb_t = m_txt.bounding_box()
    m_txt = m_txt.translate(
        [
            -0.5 * (bb_t[0] + bb_t[3]),
            (-0.5 * d + 0.55) - bb_t[4],
            21.6 - 0.5 * (bb_t[2] + bb_t[5]),
        ]
    )
    m_caddy = m_caddy - m_txt

    bb_c = m_caddy.bounding_box()
    m_caddy_z0 = m_caddy.translate([0.0, 0.0, -bb_c[2]])
    y_c_asm = 0.5 * (CADDY_Y_FRONT + CADDY_Y_BACK)  # 70.26 mm (foot spans 46.26..94.26!)
    m_p3_asm = m_caddy_z0.translate([0.0, y_c_asm, CADDY_Z_ASM])
    m_p3_print = qa.ground_manifold(m_caddy_z0, center_xy=True)
    return m_p3_asm, m_p3_print


# ===========================================================================
# 6. PART 4 — Zero-Glue Rear-Insert Captive 3D Embossed AA/AAA Badge (`MW_238_04`)
# ===========================================================================
def build_part_04_header_badge() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build Part 4 (Zero-Glue Rear-Insert Captive 45-Deg Self-Centering Header Label Badge
    with 1.2 mm proud 3D embossed 'AA' / 'AAA' typography + downward FIFO flow chevrons)
    in Print-Bed Pose (flat on wide rear captive flange `Z_p4 = 0`, 0.00% overhang!) AND
    Assembled Pose (dropped in from rear of Part 2, stopped flush by 45-deg front bevel,
    and positively backstopped by Part 1's solid center divider -> CANNOT fall out front OR back!).
    """
    # Print pose: Z_p4 = 0 at rear back face (`Y_asm = 24.40`), Z_p4 = 4.40 flush with front face (`Y_asm = 20.00`),
    #             Z_p4 = 5.60 at tips of proud 3D embossed letters (`Y_asm = 18.80`)!
    w_flange = BADGE_W + 2.0 * BADGE_BEVEL_D   # 98.8 mm (wider rear captive flange!)
    h_flange = BADGE_H + 2.0 * BADGE_BEVEL_D   # 17.2 mm
    r_flange = BADGE_CORNER_R + 0.6            # 2.6 mm

    body_slices = [
        (0.0, rounded_rect_pts_2d(0.0, 0.0, w_flange, h_flange, r_flange, 12)),
        (BADGE_FLANGE_D, rounded_rect_pts_2d(0.0, 0.0, w_flange, h_flange, r_flange, 12)),
        (BADGE_FLANGE_D + BADGE_BEVEL_D, rounded_rect_pts_2d(0.0, 0.0, BADGE_W, BADGE_H, BADGE_CORNER_R, 12)),
        (BADGE_BODY_D - 0.30, rounded_rect_pts_2d(0.0, 0.0, BADGE_W, BADGE_H, BADGE_CORNER_R, 12)),
        (BADGE_BODY_D, rounded_rect_pts_2d(0.0, 0.0, BADGE_W - 0.6, BADGE_H - 0.6, BADGE_CORNER_R - 0.25, 12)),
    ]
    m_badge = hull_prism_slices_xy(body_slices)

    # Subtle recessed oval/pill frame bezel (0.35 mm deep) around the inner field for crisp contrast!
    frame_outer = mf.CrossSection([rounded_rect_pts_2d(0.0, 0.0, BADGE_W - 3.4, BADGE_H - 2.8, 1.5, 10)])
    frame_inner = mf.CrossSection([rounded_rect_pts_2d(0.0, 0.0, BADGE_W - 5.0, BADGE_H - 4.4, 1.1, 10)])
    m_groove = mf.Manifold.extrude(frame_outer - frame_inner, 0.6).translate([0.0, 0.0, BADGE_BODY_D - 0.35])
    m_badge = m_badge - m_groove

    # Proud 1.20 mm 3D Chamfered Embossed 'AA' (centered over AA bay),
    # 'AAA' (centered over AAA bay), center divider pill, and balanced downward FIFO chevrons!
    with bd.BuildPart() as bp_emboss:
        with bd.BuildSketch(bd.Plane.XY.offset(BADGE_BODY_D - 0.15)):
            with bd.Locations((X_AA_C - 4.0, 0.0)):
                bd.Text(
                    "AA",
                    font_size=8.6,
                    font="Bahnschrift",
                    font_style=bd.FontStyle.BOLD,
                    align=(bd.Align.CENTER, bd.Align.CENTER),
                )
            with bd.Locations((X_AAA_C - 6.0, 0.0)):
                bd.Text(
                    "AAA",
                    font_size=8.0,
                    font="Bahnschrift",
                    font_style=bd.FontStyle.BOLD,
                    align=(bd.Align.CENTER, bd.Align.CENTER),
                )
            with bd.Locations((X_DIV_C, 0.0)):
                bd.SlotOverall(7.4, 2.0, rotation=90.0)
        bd.extrude(amount=BADGE_EMBOSS_D + 0.15, taper=12.0)

    m_emboss = qa.bd_to_manifold(bp_emboss.part, tol=0.03, ang_tol=0.10, name="badge_embossed_text")

    # Twin chamfered downward FIFO flow chevrons (`▼`) strictly inside badge inner border!
    chev_solids: list[mf.Manifold] = []
    for cx_ch in (X_AA_C + 13.0, X_AAA_C + 10.2):
        for dy_off in (+1.6, -1.9):
            pts_b = [
                (cx_ch - 3.1, dy_off + 1.6),
                (cx_ch, dy_off - 1.4),
                (cx_ch + 3.1, dy_off + 1.6),
                (cx_ch + 2.0, dy_off + 2.4),
                (cx_ch, dy_off + 0.4),
                (cx_ch - 2.0, dy_off + 2.4),
            ]
            pts_t = [
                (cx_ch - 2.6, dy_off + 1.5),
                (cx_ch, dy_off - 0.9),
                (cx_ch + 2.6, dy_off + 1.5),
                (cx_ch + 1.8, dy_off + 2.0),
                (cx_ch, dy_off + 0.7),
                (cx_ch - 1.8, dy_off + 2.0),
            ]
            leg_l = hull_prism_slices_xy(
                [
                    (BADGE_BODY_D - 0.15, [pts_b[0], pts_b[1], pts_b[4], pts_b[5]]),
                    (BADGE_BODY_D + BADGE_EMBOSS_D, [pts_t[0], pts_t[1], pts_t[4], pts_t[5]]),
                ]
            )
            leg_r = hull_prism_slices_xy(
                [
                    (BADGE_BODY_D - 0.15, [pts_b[1], pts_b[2], pts_b[3], pts_b[4]]),
                    (BADGE_BODY_D + BADGE_EMBOSS_D, [pts_t[1], pts_t[2], pts_t[3], pts_t[4]]),
                ]
            )
            chev_solids.extend([leg_l, leg_r])

    m_badge = m_badge + m_emboss + mf.Manifold.batch_boolean(chev_solids, mf.OpType.Add)
    m_p4_print = qa.ground_manifold(m_badge, center_xy=True)

    m_p4_asm = m_p4_print.rotate([90.0, 0.0, 0.0]).translate(
        [0.0, Y_BEZEL_FRONT + BADGE_BODY_D, BADGE_Z_CENTER]
    )
    return m_p4_asm, m_p4_print


# ===========================================================================
# 7. Virtual IEC Battery Passage Sweep QA (`Ø14.5x50.5 AA` & `Ø10.5x44.5 AAA`)
# ===========================================================================
def build_virtual_battery_sweep_gauges(bay: dict[str, Any]) -> mf.Manifold:
    """
    Generate 17 non-overlapping virtual IEC battery cylinder samples placed along the
    entire serpentine centerline (Front Cradle -> Tier 0 -> Rear Turnaround 1->0 ->
    Tier 1 -> Front Turnaround 2->1 -> Tier 2 -> Rear Turnaround 3->2 -> Tier 3 ->
    Front-Top Fresh-Load Hopper) to mathematically verify ZERO collision and >= 0.42 mm
    radial clearance + >= 0.75 mm axial clearance everywhere!
    """
    d_cell = bay["d_cell"]
    l_cell = bay["l_cell"]
    xc = bay["x_c"]
    r_mid = bay["r_nose"] + 0.5 * bay["d_ch"]
    y_cf = bay["y_c_front"]
    y_cr = bay["y_c_rear"]
    z_e1 = bay["z_e1"]
    z_o1 = bay["z_o1"]
    z_e2 = bay["z_e2"]

    centers_yz: list[tuple[float, float]] = []

    # Front resting cell in open 45-deg concave dispensing cradle (`Y_ramp_foot=8.6` -> exact tangent center!)
    z_saddle = max(4.8, bay["z_floor0_front"] - (Y_FRONT_IN - 12.0) * TAN_T)
    y_rest = Y_CRADLE_RAMP_FOOT + 0.5 * d_cell * (math.sqrt(2.0) - 1.0) + 0.50
    centers_yz.append((y_rest, z_saddle + 0.5 * d_cell + 0.45))

    # Tier 0 ramp (3 samples)
    for frac in (0.15, 0.50, 0.85):
        y = Y_FRONT_IN + frac * (y_cr - Y_FRONT_IN)
        z = bay["z_floor0_front"] + (y - Y_FRONT_IN) * TAN_T + 0.5 * bay["d_ch"] / COS_T
        centers_yz.append((y, z))

    # Rear Turnaround 1->0 (3 samples around the 180-deg concentric arc!)
    for deg in (-60.0, 0.0, +60.0):
        a = math.radians(deg)
        centers_yz.append((y_cr + r_mid * math.cos(a), z_e1 + r_mid * math.sin(a)))

    # Tier 1 ramp (3 samples)
    z1_base = z_e1 + r_mid / COS_T
    for frac in (0.15, 0.50, 0.85):
        y = y_cf + frac * (y_cr - y_cf)
        z = z1_base + (y_cr - y) * TAN_T
        centers_yz.append((y, z))

    # Front Turnaround 2->1 (3 samples around the 180-deg concentric arc!)
    for deg in (120.0, 180.0, 240.0):
        a = math.radians(deg)
        centers_yz.append((y_cf + r_mid * math.cos(a), z_o1 + r_mid * math.sin(a)))

    # Tier 2 ramp (3 samples)
    z2_base = z_o1 + r_mid / COS_T
    for frac in (0.15, 0.50, 0.85):
        y = y_cf + frac * (y_cr - y_cf)
        z = z2_base + (y - y_cf) * TAN_T
        centers_yz.append((y, z))

    # Rear Turnaround 3->2 (3 samples around the 180-deg concentric arc!)
    for deg in (-60.0, 0.0, +60.0):
        a = math.radians(deg)
        centers_yz.append((y_cr + r_mid * math.cos(a), z_e2 + r_mid * math.sin(a)))

    # Tier 3 ramp (3 samples) + Front-Top Hopper entry
    z3_base = z_e2 + r_mid / COS_T
    for frac in (0.15, 0.50, 0.85):
        y = Y_FRONT_IN + frac * (y_cr - Y_FRONT_IN)
        z = z3_base + (y_cr - y) * TAN_T
        centers_yz.append((y, z))
    centers_yz.append((Y_FRONT_IN + 0.5 * d_cell + 1.0, H_VAULT - 6.0))

    cyl_base = mf.Manifold.cylinder(l_cell, 0.5 * d_cell, 0.5 * d_cell, 32, True).rotate([0.0, 90.0, 0.0])
    gauges = [cyl_base.translate([xc, y, z]) for y, z in centers_yz]
    return mf.Manifold.batch_boolean(gauges, mf.OpType.Add)


def build_caddy_dead_battery_gauges() -> mf.Manifold:
    """
    Place 2 full-length IEC AA (Ø14.5x50.5) cells flat in the Left Dead-AA pocket AND
    3 full-length IEC AAA (Ø10.5x44.5) cells flat in the Right Dead-AAA pocket of Part 3
    (in Assembled Pose) to mathematically prove spent cells rest flat on the floor saddles!
    """
    y_c_asm = 0.5 * (CADDY_Y_FRONT + CADDY_Y_BACK)
    z_fl_asm = CADDY_Z_ASM + 9.0  # Caddy flat pocket floor Z in assembled pose!
    cyl_aa = mf.Manifold.cylinder(50.5, 7.25, 7.25, 32, True).rotate([0.0, 90.0, 0.0])
    cyl_aaa = mf.Manifold.cylinder(44.5, 5.25, 5.25, 32, True).rotate([0.0, 90.0, 0.0])
    cells: list[mf.Manifold] = []
    # 2 AA cells nested cleanly in the 2 AA saddle valleys (Y_local = ±8.25)
    for dy in (-8.25, +8.25):
        cells.append(cyl_aa.translate([-25.30, y_c_asm + dy, z_fl_asm + 7.25 + 0.45]))
    # 3 AAA cells nested cleanly in the 3 AAA saddle valleys (Y_local = -11.65, 0.0, +11.65)
    for dy in (-11.65, 0.0, +11.65):
        cells.append(cyl_aaa.translate([+28.20, y_c_asm + dy, z_fl_asm + 5.25 + 0.45]))
    return mf.Manifold.batch_boolean(cells, mf.OpType.Add)


# ===========================================================================
# 8. OpenSCAD Parametric Customizer Generator (`MW_238_Parametric_Customizer.scad`)
# ===========================================================================
OPENSCAD_CUSTOMIZER_SOURCE = r'''// ============================================================================
// MW_238 — Comb-Interlock Constant-Radius Anti-Jam FIFO Battery Vault
// MakerWorld Parametric Model Maker Customizer (OpenSCAD --backend=manifold)
// Designed by @CosplayDad3D
// ============================================================================

/* [Part Selection] */
// Choose which part to export (or preview assembled)
part_to_render = "housing"; // ["housing":Main Vault Housing (Part 1), "bezel":Front Bezel Comb Retainer (Part 2), "caddy":Top Dead-Battery Caddy (Part 3), "badge":Header Label Badge (Part 4), "assembly_preview":Assembled Cutaway Preview]

/* [Battery Presets] */
// Select a standard battery preset or choose "Custom" below
bay_preset = "AA_AAA_Dual"; // ["AA_AAA_Dual":Dual AA + AAA (Default), "Dual_AA":Dual AA + AA, "Dual_AAA":Dual AAA + AAA, "Dual_18650":Dual 18650 Li-Ion, "Dual_CR123A":Dual CR123A Photo, "Custom":Custom Diameters & Lengths]

/* [Custom Cell Dimensions (used when preset = Custom)] */
custom_left_dia_mm = 14.5; // [8.0:0.1:26.5]
custom_left_len_mm = 50.5; // [28.0:0.5:72.0]
custom_right_dia_mm = 10.5; // [8.0:0.1:26.5]
custom_right_len_mm = 44.5; // [28.0:0.5:72.0]

/* [Serpentine & Fit Tuning] */
// Number of gravity tiers (must be even: 2, 4, or 6)
tier_count = 4; // [2, 4, 6]
// Internal front-to-back serpentine cavity depth (mm)
cavity_depth_mm = 70.0; // [52.0:2.0:110.0]
// Gravity ramp slope angle (degrees)
ramp_angle_deg = 6.0; // [4.5:0.5:9.0]
// Extra diameter clearance inside constant-radius channel (mm)
channel_clearance_mm = 0.90; // [0.60:0.05:1.40]
// Sliding comb & dovetail clearance (mm)
fit_tolerance_mm = 0.28; // [0.18:0.02:0.40]

/* [Features & Labels] */
include_keyholes = true;
include_side_louvers = true;
include_top_dovetail = true;
badge_left_text = "AA";
badge_right_text = "AAA";

/* [Hidden] */
$fn = 36;

// Resolve preset dimensions
l_dia = (bay_preset == "AA_AAA_Dual" || bay_preset == "Dual_AA") ? 14.5 :
        (bay_preset == "Dual_AAA") ? 10.5 :
        (bay_preset == "Dual_18650") ? 18.6 :
        (bay_preset == "Dual_CR123A") ? 17.0 : custom_left_dia_mm;

l_len = (bay_preset == "AA_AAA_Dual" || bay_preset == "Dual_AA") ? 50.5 :
        (bay_preset == "Dual_AAA") ? 44.5 :
        (bay_preset == "Dual_18650") ? 65.5 :
        (bay_preset == "Dual_CR123A") ? 34.5 : custom_left_len_mm;

r_dia = (bay_preset == "Dual_AA") ? 14.5 :
        (bay_preset == "AA_AAA_Dual" || bay_preset == "Dual_AAA") ? 10.5 :
        (bay_preset == "Dual_18650") ? 18.6 :
        (bay_preset == "Dual_CR123A") ? 17.0 : custom_right_dia_mm;

r_len = (bay_preset == "Dual_AA") ? 50.5 :
        (bay_preset == "AA_AAA_Dual" || bay_preset == "Dual_AAA") ? 44.5 :
        (bay_preset == "Dual_18650") ? 65.5 :
        (bay_preset == "Dual_CR123A") ? 34.5 : custom_right_len_mm;

// Derived structural dimensions
t_wall = 6.5;
t_div = 8.8;
groove_d = 2.4;
w_bay_l = l_len + 1.5;
w_bay_r = r_len + 1.7;
w_total = t_wall + w_bay_l + t_div + w_bay_r + t_wall;

x_l0 = -w_total/2 + t_wall;
x_l1 = x_l0 + w_bay_l;
x_r0 = x_l1 + t_div;
x_r1 = x_r0 + w_bay_r;
x_lc = 0.5 * (x_l0 + x_l1);
x_rc = 0.5 * (x_r0 + x_r1);

t_bezel = 4.4;
t_rear = 5.0;
cradle_ext = max(l_dia, r_dia) + 4.0;
y_bezel_f = cradle_ext;
y_front_in = y_bezel_f + t_bezel;
y_back_in = y_front_in + cavity_depth_mm;
y_rear_out = y_back_in + t_rear;

tan_t = tan(ramp_angle_deg);
cos_t = cos(ramp_angle_deg);
sin_t = sin(ramp_angle_deg);

d_ch_l = l_dia + channel_clearance_mm;
d_ch_r = r_dia + channel_clearance_mm;
r_nose_l = max(2.2, l_dia * 0.17);
r_nose_r = max(2.2, r_dia * 0.17);
r_out_l = r_nose_l + d_ch_l;
r_out_r = r_nose_r + d_ch_r;

y_cf_l = y_front_in + r_out_l;
y_cr_l = y_back_in - r_out_l;
dy_l = max(14.0, y_cr_l - y_cf_l);
dz_l = dy_l * tan_t + (2 * r_nose_l + d_ch_l) / cos_t;

y_cf_r = y_front_in + r_out_r;
y_cr_r = y_back_in - r_out_r;
dy_r = max(14.0, y_cr_r - y_cf_r);
dz_r = dy_r * tan_t + (2 * r_nose_r + d_ch_r) / cos_t;

z_bezel_bot = max(d_ch_l, d_ch_r) / cos_t + 6.5;
z_f0_l = z_bezel_bot - d_ch_l / cos_t;
z_f0_r = z_bezel_bot - d_ch_r / cos_t;

z_e1_l = z_f0_l + (y_cr_l - y_front_in) * tan_t + r_out_l / cos_t;
z_e1_r = z_f0_r + (y_cr_r - y_front_in) * tan_t + r_out_r / cos_t;

n_pairs = tier_count / 2;
z_top_l = z_e1_l + (tier_count - 2) * dz_l + r_nose_l / cos_t + (y_cr_l - y_front_in) * tan_t;
z_top_r = z_e1_r + (tier_count - 2) * dz_r + r_nose_r / cos_t + (y_cr_r - y_front_in) * tan_t;
z_badge_c = max(z_top_l, z_top_r) + 11.5;
z_bezel_top = z_badge_c + 10.5;
h_vault = z_bezel_top + 9.5;
z_rail_fl = h_vault - 3.8;
z_hopper_top = z_rail_fl - 0.4;
y_rail_f = y_front_in + max(d_ch_l, d_ch_r) + 6.2;

// 2D helpers
module rounded_rect_2d(w, h, r) {
    rr = min(r, w/2 - 0.1, h/2 - 0.1);
    offset(r = rr) offset(delta = -rr) square([w, h], center = true);
}

module even_wedge_2d(y_root, yc, zc, rn, inset=0) {
    r = max(0.4, rn - inset);
    dy = yc - y_root;
    zt = zc + r / cos_t + dy * tan_t;
    zb = zc - r / cos_t - dy * tan_t;
    hull() {
        translate([yc, zc]) circle(r = r);
        polygon([[y_root, zb], [y_root + 0.1, zb], [y_root + 0.1, zt], [y_root, zt]]);
    }
}

module odd_wedge_2d(y_root, yc, zc, rn, inset=0) {
    r = max(0.4, rn - inset);
    dy = y_root - yc;
    zt = zc + r / cos_t + dy * tan_t;
    zb = zc - r / cos_t - dy * tan_t;
    hull() {
        translate([yc, zc]) circle(r = r);
        polygon([[y_root - 0.1, zb], [y_root, zb], [y_root, zt], [y_root - 0.1, zt]]);
    }
}

module extrude_yz_x(x0, x1) {
    translate([x0, 0, 0])
        rotate([90, 0, 90])
            linear_extrude(height = x1 - x0)
                children();
}

module serpentine_bay_air_2d(d_ch, rn, ro, ycf, ycr, z_f0, z_e1, dz) {
    // Bottom 45-deg concave cradle (0% print overhang!) + smooth continuous rollout into Tier 0
    z_sad = max(4.5, z_f0 - (y_front_in - 12.0) * tan_t);
    y_lip = 2.8;
    y_foot = 8.6;
    z_crest = z_sad + (y_foot - y_lip);
    polygon([
        [y_lip, z_crest],
        [y_foot, z_sad],
        [12.0, z_sad],
        [y_front_in + 0.5, z_f0 + 0.5 * tan_t],
        [y_front_in + 0.5, z_bezel_bot + 0.2],
        [y_bezel_f + 0.2, z_bezel_bot + 0.2],
        [y_bezel_f + 0.2, h_vault + 5],
        [y_lip, h_vault + 5]
    ]);
    // Tier 0 ramp
    hull() {
        translate([y_front_in, z_f0 + d_ch/2]) circle(r = d_ch/2);
        translate([y_cr, z_e1 - ro + d_ch/2]) circle(r = d_ch/2);
    }
    // Loop over serpentine tiers
    for (k = [0 : tier_count - 2]) {
        zc_cur = z_e1 + k * dz;
        is_rear = (k % 2 == 0);
        yc_cur = is_rear ? ycr : ycf;
        translate([yc_cur, zc_cur]) circle(r = ro);
        if (k < tier_count - 2) {
            zc_nxt = zc_cur + dz;
            yc_nxt = is_rear ? ycf : ycr;
            // Straight channel connecting turnaround k to k+1
            hull() {
                translate([yc_cur, zc_cur + rn + d_ch/2]) circle(r = d_ch/2);
                translate([yc_nxt, zc_nxt - rn - d_ch/2]) circle(r = d_ch/2);
            }
        }
    }
    // Top entry ramp + front-top hopper
    z_top_c = z_e1 + (tier_count - 2) * dz;
    hull() {
        translate([ycr, z_top_c + rn + d_ch/2]) circle(r = d_ch/2);
        translate([y_front_in, z_top_c + rn + d_ch/2 + (ycr - y_front_in) * tan_t]) circle(r = d_ch/2);
    }
    polygon([
        [y_front_in, z_top_c + rn + (ycr - y_front_in) * tan_t],
        [y_rail_f, z_top_c + rn + (ycr - y_rail_f) * tan_t],
        [y_rail_f, h_vault + 5],
        [y_front_in, h_vault + 5]
    ]);
}

module part1_housing_asm() {
    y_seat = y_front_in + fit_tolerance_mm;
    difference() {
        union() {
            // Rear crown shell (full height h_vault for top 45-deg dovetail rails, chamfered rear!)
            hull() {
                translate([0, y_rail_f, h_vault/2])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total, h_vault, 3.5);
                translate([0, y_rear_out - 1.5, h_vault/2])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total, h_vault, 3.5);
                translate([0, y_rear_out - 0.1, h_vault/2])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total - 3.0, h_vault - 3.0, 2.0);
            }
            // Front body stepped cleanly to z_hopper_top (< caddy bottom -> collision-free front slide-off!)
            hull() {
                translate([0, y_seat, z_hopper_top/2])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total, z_hopper_top, 3.5);
                translate([0, y_rail_f + 1.0, z_hopper_top/2])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total, z_hopper_top, 3.5);
            }
            // Lower stepped-out open cradle plinth
            hull() {
                translate([0, 0, (z_bezel_bot - fit_tolerance_mm)/2])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total - 3.0, z_bezel_bot - fit_tolerance_mm - 3.0, 2.0);
                translate([0, 1.5, (z_bezel_bot - fit_tolerance_mm)/2])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total, z_bezel_bot - fit_tolerance_mm, 3.5);
                translate([0, y_seat + 1.0, (z_bezel_bot - fit_tolerance_mm)/2])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total, z_bezel_bot - fit_tolerance_mm, 3.5);
            }
            // Upper front hopper frame (stepped cleanly to z_hopper_top!)
            h_up = z_hopper_top - (z_bezel_top + fit_tolerance_mm);
            translate([0, y_bezel_f, z_bezel_top + fit_tolerance_mm + h_up/2])
                rotate([-90, 0, 0]) linear_extrude(y_seat - y_bezel_f + 1.0)
                    rounded_rect_2d(w_total, h_up, 2.2);
        }

        // Carve Left & Right serpentine cavities (keeping Odd wedges intact!)
        for (bay = [
            [x_l0, x_l1, d_ch_l, r_nose_l, r_out_l, y_cf_l, y_cr_l, z_f0_l, z_e1_l, dz_l],
            [x_r0, x_r1, d_ch_r, r_nose_r, r_out_r, y_cf_r, y_cr_r, z_f0_r, z_e1_r, dz_r]
        ]) {
            extrude_yz_x(bay[0], bay[1])
                difference() {
                    union() {
                        serpentine_bay_air_2d(bay[2], bay[3], bay[4], bay[5], bay[6], bay[7], bay[8], bay[9]);
                        // Even wedge & front turnaround clearances
                        for (k = [0 : 2 : tier_count - 2]) {
                            even_wedge_2d(y_bezel_f, bay[6], bay[8] + k * bay[9], bay[3], inset=-0.35);
                        }
                        translate([y_bezel_f, z_bezel_bot - fit_tolerance_mm])
                            square([bay[5] - y_bezel_f + 0.4, h_vault - z_bezel_bot + 4.0]);
                    }
                    // Keep Odd wedges!
                    for (k = [1 : 2 : tier_count - 2]) {
                        odd_wedge_2d(y_back_in + 1.0, bay[5], bay[8] + k * bay[9], bay[3], inset=0);
                    }
                }
            // Front ergonomic lip trim meeting 45-deg inner ramp cleanly at y=2.8
            z_sad_b = max(4.5, bay[7] - (y_front_in - 12.0) * tan_t);
            translate([bay[0], -1, z_sad_b + 5.8])
                cube([bay[1] - bay[0], 4.0, z_bezel_bot]);
        }

        // Comb-alignment wall grooves
        for (bay = [
            [x_l0, x_l1, r_nose_l, y_cr_l, z_e1_l, dz_l],
            [x_r0, x_r1, r_nose_r, y_cr_r, z_e1_r, dz_r]
        ]) {
            for (k = [0 : 2 : tier_count - 2]) {
                extrude_yz_x(bay[0] - groove_d, bay[0] + 0.5)
                    intersection() {
                        even_wedge_2d(y_bezel_f, bay[3], bay[4] + k * bay[5], bay[2], inset=1.2 - fit_tolerance_mm);
                        translate([y_bezel_f - 1, -10]) square([bay[3] - y_bezel_f - 2.0, h_vault + 20]);
                    }
                extrude_yz_x(bay[1] - 0.5, bay[1] + groove_d)
                    intersection() {
                        even_wedge_2d(y_bezel_f, bay[3], bay[4] + k * bay[5], bay[2], inset=1.2 - fit_tolerance_mm);
                        translate([y_bezel_f - 1, -10]) square([bay[3] - y_bezel_f - 2.0, h_vault + 20]);
                    }
            }
        }

        // Top true 45-deg female dovetail rails (open cleanly out the front at y_rail_f!)
        if (include_top_dovetail) {
            x_rb = w_total/2 - 6.0;
            x_rt = x_rb - (h_vault - z_rail_fl);
            translate([0, y_rail_f - 0.5, 0])
                rotate([-90, 0, 0])
                    linear_extrude(height = y_back_in - y_rail_f + 0.5)
                        polygon([
                            [-x_rb, -z_rail_fl],
                            [x_rb, -z_rail_fl],
                            [x_rt, -h_vault],
                            [x_rt, -h_vault - 3],
                            [-x_rt, -h_vault - 3],
                            [-x_rt, -h_vault]
                        ]);
        }

        // Side 45-deg chevron louver windows
        if (include_side_louvers) {
            for (k = [0 : tier_count - 1]) {
                zc_lv = z_bezel_bot + (k + 0.5) * ((z_bezel_top - z_bezel_bot) / tier_count);
                yc_lv = 0.5 * (y_front_in + y_back_in);
                for (xs = [-w_total/2 - 1, x_r1 - 0.5]) {
                    extrude_yz_x(xs, xs + t_wall + 1.5)
                        polygon([[yc_lv - 10, zc_lv], [yc_lv - 6, zc_lv - 4], [yc_lv + 6, zc_lv - 4],
                                 [yc_lv + 10, zc_lv], [yc_lv + 6, zc_lv + 4], [yc_lv - 6, zc_lv + 4]]);
                }
            }
        }

        // Rear 45-deg pyramidal keyhole wall-mount slots (safely below z_rail_fl, 0% overhang deep cap!)
        if (include_keyholes) {
            for (kx = [-w_total * 0.28, w_total * 0.28]) {
                z_k = z_rail_fl - 15.5;
                hull() {
                    translate([kx, y_back_in - 4.8, z_k])
                        rotate([-90, 0, 0]) cylinder(h = 0.1, r = 0.3);
                    translate([kx, y_back_in - 0.6, z_k])
                        rotate([-90, 0, 0]) cylinder(h = t_rear + 1.2, r = 4.5);
                }
                hull() {
                    translate([kx, y_back_in - 4.8, z_k + 3.0])
                        rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(0.6, 6.6, 0.25);
                    translate([kx, y_back_in - 0.6, z_k + 3.0])
                        rotate([-90, 0, 0]) linear_extrude(1.6) rounded_rect_2d(9.0, 15.0, 4.4);
                }
                hull() {
                    translate([kx, y_back_in + 0.8, z_k + 3.0])
                        rotate([-90, 0, 0]) linear_extrude(0.2) rounded_rect_2d(9.0, 15.0, 4.4);
                    translate([kx, y_rear_out - 2.0, z_k + 3.0])
                        rotate([-90, 0, 0]) linear_extrude(2.5) rounded_rect_2d(4.6, 10.6, 2.2);
                }
            }
        }
    }
}

module part2_bezel_asm() {
    h_b = z_bezel_top - z_bezel_bot;
    zc_b = 0.5 * (z_bezel_bot + z_bezel_top);
    difference() {
        union() {
            // Chamfered front faceplate
            hull() {
                translate([0, y_bezel_f, zc_b])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total - 2.4, h_b - 2.4, 2.4);
                translate([0, y_bezel_f + 1.2, zc_b])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total, h_b, 3.5);
                translate([0, y_front_in - 0.1, zc_b])
                    rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_total, h_b, 3.5);
            }
            // Interlocking Even wedges + lateral comb tongues
            for (bay = [
                [x_l0, x_l1, r_nose_l, y_cr_l, z_e1_l, dz_l],
                [x_r0, x_r1, r_nose_r, y_cr_r, z_e1_r, dz_r]
            ]) {
                for (k = [0 : 2 : tier_count - 2]) {
                    extrude_yz_x(bay[0] + fit_tolerance_mm, bay[1] - fit_tolerance_mm)
                        even_wedge_2d(y_front_in - 0.3, bay[3], bay[4] + k * bay[5], bay[2], inset=0);
                    extrude_yz_x(bay[0] - (groove_d - fit_tolerance_mm), bay[1] + (groove_d - fit_tolerance_mm))
                        intersection() {
                            even_wedge_2d(y_front_in - 0.3, bay[3], bay[4] + k * bay[5], bay[2], inset=1.2);
                            translate([y_front_in - 1, -10]) square([bay[3] - y_front_in - 2.0, h_vault + 20]);
                        }
                }
            }
        }
        // Rear-insert captive 45-deg Header Badge window (widens rearward -> 0% overhang, badge never falls out front!)
        w_win_f = min(w_total - 24.0, 96.0) + 2 * fit_tolerance_mm;
        h_win_f = 14.4 + 2 * fit_tolerance_mm;
        w_win_r = w_win_f + 2.8;
        h_win_r = h_win_f + 2.8;
        translate([0, y_bezel_f - 0.4, z_badge_c])
            rotate([-90, 0, 0]) linear_extrude(1.8) rounded_rect_2d(w_win_f, h_win_f, 2.2);
        hull() {
            translate([0, y_bezel_f + 1.3, z_badge_c])
                rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_win_f, h_win_f, 2.2);
            translate([0, y_bezel_f + 2.7, z_badge_c])
                rotate([-90, 0, 0]) linear_extrude(0.1) rounded_rect_2d(w_win_r, h_win_r, 2.8);
        }
        translate([0, y_bezel_f + 2.6, z_badge_c])
            rotate([-90, 0, 0]) linear_extrude(2.2) rounded_rect_2d(w_win_r, h_win_r, 2.8);
    }
}

module part3_caddy_print() {
    d_c = 48.0;
    h_c = 28.5;
    x_rb = w_total/2 - 6.0;
    c_f = x_rb - fit_tolerance_mm * sqrt(2);
    w_bot = 2 * (c_f - fit_tolerance_mm);
    w_neck = 2 * (c_f - 4.1);
    z_fl_top = 3.86 + (w_total/2 - w_neck/2);
    z_pkt_fl = 9.0;
    x_out_fl = w_neck/2 + (z_pkt_fl - 3.86);
    difference() {
        union() {
            hull() {
                linear_extrude(0.1) rounded_rect_2d(w_bot, d_c, 2.8);
                translate([0, 0, 3.86]) linear_extrude(0.1) rounded_rect_2d(w_neck, d_c, 2.4);
            }
            hull() {
                translate([0, 0, 3.86]) linear_extrude(0.1) rounded_rect_2d(w_neck, d_c, 2.4);
                translate([0, 0, z_fl_top]) linear_extrude(0.1) rounded_rect_2d(w_total, d_c, 3.8);
                translate([0, 0, h_c - 1.5]) linear_extrude(0.1) rounded_rect_2d(w_total, d_c, 3.8);
                translate([0, 0, h_c - 0.1]) linear_extrude(0.1) rounded_rect_2d(w_total - 3.0, d_c - 3.0, 2.4);
            }
        }
        // Dual flat-bottom dead-battery pockets with >= 3.2 mm minimum side walls everywhere!
        for (sign = [-1, 1]) {
            pw_bot = x_out_fl - 3.2 - 2.0;
            pw_top = w_total/2 - 3.8 - 2.0;
            cx_bot = sign * (2.0 + pw_bot/2);
            cx_top = sign * (2.0 + pw_top/2);
            hull() {
                translate([cx_bot, 0, z_pkt_fl]) linear_extrude(0.1) rounded_rect_2d(pw_bot, d_c - 7.0, 2.2);
                translate([cx_top, 0, z_fl_top]) linear_extrude(0.1) rounded_rect_2d(pw_top, d_c - 7.0, 2.8);
                translate([cx_top, 0, h_c + 2.0]) linear_extrude(0.1) rounded_rect_2d(pw_top, d_c - 7.0, 2.8);
            }
        }
    }
}

module part4_badge_print() {
    bw = min(w_total - 24.0, 96.0);
    bh = 14.4;
    union() {
        // Rear-insert captive flange (wider on bed Z=0, tapers inward 45 deg -> 0.00% overhang!)
        hull() {
            linear_extrude(1.6) rounded_rect_2d(bw + 2.8, bh + 2.8, 2.6);
            translate([0, 0, 3.0]) linear_extrude(0.1) rounded_rect_2d(bw, bh, 2.0);
        }
        hull() {
            translate([0, 0, 2.9]) linear_extrude(1.2) rounded_rect_2d(bw, bh, 2.0);
            translate([0, 0, 4.3]) linear_extrude(0.1) rounded_rect_2d(bw - 0.6, bh - 0.6, 1.8);
        }
        translate([-bw * 0.25, 0, 4.3])
            linear_extrude(1.2)
                text(badge_left_text, size=8.0, font="Liberation Sans:style=Bold", halign="center", valign="center");
        translate([bw * 0.25, 0, 4.3])
            linear_extrude(1.2)
                text(badge_right_text, size=8.0, font="Liberation Sans:style=Bold", halign="center", valign="center");
    }
}

// Output Dispatch (Zero-Support Print Orientation per part!)
if (part_to_render == "housing") {
    translate([0, -h_vault/2, y_rear_out])
        rotate([-90, 0, 0])
            part1_housing_asm();
} else if (part_to_render == "bezel") {
    translate([0, 0, -y_bezel_f])
        rotate([90, 0, 0])
            part2_bezel_asm();
} else if (part_to_render == "caddy") {
    part3_caddy_print();
} else if (part_to_render == "badge") {
    part4_badge_print();
} else {
    color([0.20, 0.24, 0.30]) part1_housing_asm();
    color([0.90, 0.92, 0.95]) part2_bezel_asm();
    color([0.88, 0.30, 0.22]) translate([0, y_back_in - 24.24, z_rail_fl + fit_tolerance_mm]) part3_caddy_print();
}
'''


# ===========================================================================
# 9. Build-Plate Printability Audit Helper (`audit_3mf_build_plate.py` parity!)
# ===========================================================================
def compute_plate_printability_metrics(stl_path: Path) -> dict[str, Any]:
    """
    Replicates the exact `audit_3mf_build_plate.py` checks (`Z0_area`, `tip_ratio`,
    and `oh_52_pct` for faces with `normal.z < -0.788` above `z_min + 0.30 mm`)!
    """
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int64)
    zmin = float(v[:, 2].min())
    zmax = float(v[:, 2].max())
    h = zmax - zmin

    fv = v[f]
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
    z0_area = float(tm.area_faces[flat_bot].sum())

    low_v = v[v[:, 2] <= zmin + 0.30]
    bx = float(low_v[:, 0].max() - low_v[:, 0].min()) if len(low_v) >= 2 else 0.0
    by = float(low_v[:, 1].max() - low_v[:, 1].min()) if len(low_v) >= 2 else 0.0
    min_span = min(bx, by)
    tip_ratio = h / max(min_span, 0.1)

    oh_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_52_pct = 100.0 * float(tm.area_faces[oh_mask].sum()) / max(float(tm.area_faces.sum()), 1e-6)

    return {
        "height_mm": round(h, 2),
        "z0_contact_area_strict_mm2": round(z0_area, 1),
        "z0_span_mm": [round(bx, 1), round(by, 1)],
        "tip_ratio": round(tip_ratio, 3),
        "oh_52_pct": round(oh_52_pct, 2),
    }


def verify_single_plate_shelf_pack(
    stl_paths: list[Path],
    bed_w: float = 256.0,
    bed_h: float = 256.0,
    margin: float = 12.0,
    gap: float = 7.0,
) -> dict[str, Any]:
    """
    Exact shelf-packing verification mirroring `pack_group_onto_plates` (`margin=12, gap=7`).
    Asserts all STLs pack onto ONE 256x256 mm build plate with zero overlaps!
    """
    usable_w = bed_w - 2.0 * margin
    usable_h = bed_h - 2.0 * margin
    items = []
    for p in stl_paths:
        b = trimesh.load_mesh(str(p), force="mesh").bounds
        w = float(b[1][0] - b[0][0])
        h = float(b[1][1] - b[0][1])
        items.append((p.name, w, h))
    items.sort(key=lambda t: (-t[2], -t[1], t[0]))

    plates = 1
    cur_x = 0.0
    cur_y = 0.0
    row_h = 0.0
    max_x_used = 0.0
    max_y_used = 0.0
    placements = []
    for name, w, h in items:
        if cur_x > 0.0 and (cur_x + w) > usable_w:
            cur_x = 0.0
            cur_y += row_h + gap
            row_h = 0.0
        if cur_y + h > usable_h:
            plates += 1
            cur_x = 0.0
            cur_y = 0.0
            row_h = 0.0
        placements.append({"file": name, "x0": round(cur_x, 1), "y0": round(cur_y, 1), "w": round(w, 1), "h": round(h, 1)})
        max_x_used = max(max_x_used, cur_x + w)
        max_y_used = max(max_y_used, cur_y + h)
        cur_x += w + gap
        row_h = max(row_h, h)

    return {
        "plates_needed": plates,
        "usable_bed_mm": [usable_w, usable_h],
        "packed_footprint_mm": [round(max_x_used, 1), round(max_y_used, 1)],
        "placements": placements,
        "passed": plates == 1 and max_x_used <= usable_w and max_y_used <= usable_h,
    }


# ===========================================================================
# 10. Plain-English Beginner-Friendly MakerWorld Listing (`MODEL_LISTING.md`)
# ===========================================================================
def write_model_listing(
    model_root: Path,
    parts_audit: list[dict[str, Any]],
    clearance_audit: list[dict[str, Any]],
) -> None:
    total_grams = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    rows = []
    friendly_names = [
        "01 — Main Dual AA/AAA Vault Body",
        "02 — Snap-On Front Cover & Inner Ramp Comb",
        "03 — Slide-Off Top Dead-Battery Tray",
        "04 — Snap-In 3D Embossed AA / AAA Label Plate",
    ]
    colors = ["Matte Charcoal / Dark Grey", "Pearl White / Silver", "Signal Red / Terracotta", "Warm Gold / Amber"]
    for idx, p in enumerate(parts_audit):
        d = p["dims_mm"]
        rows.append(
            f"| {friendly_names[idx]} | `{p['file']}` | {colors[idx]} | "
            f"{d[0]:.1f} × {d[1]:.1f} × {d[2]:.1f} mm | ~{p['est_pla_grams']:.0f} g |"
        )
    parts_table = "\n".join(rows)

    listing = f"""# Anti-Jam FIFO Dual AA & AAA Battery Dispenser + Slide-Off Dead Battery Tray (`{MODEL_CODE}`)

**Tired of AA and AAA batteries jamming sideways inside 3D-printed dispensers — or leaving ugly support scars inside the ramps?**

This two-tone desktop or wall-mount battery organizer fixes both problems at once. It holds **19 fresh AA batteries + 27 fresh AAA batteries (46 fresh cells total)** in strict **First-In, First-Out** order so your oldest batteries always get used first — PLUS a **slide-off red tray on top** with flat, full-length compartments that hold up to **14 dead or waiting-to-charge batteries** while leaving the stepped top-front loading slot permanently open!

---

## Why This Dispenser Never Jams
- **No More Sideways Wedging:** Smooth curved turnarounds and full-height angled wedge dividers keep the track the exact right size all the way down, so batteries can never bounce up, double-stack, or jam in a corner.
- **Raised Center Glide Track:** A subtle raised center rib runs down every ramp so the metal ends of each battery float slightly off the ramp and never catch on print lines.
- **Easy Finger Grab:** The bottom tray steps cleanly out in front of the cover with a gentle angled stop cradle so you can pinch and lift the next AA or AAA battery straight up with zero knuckle-bumping.
- **Zero-Support Print Orientation:** The main body prints flat on its back and the front cover prints flat on its face — so every internal ramp prints cleanly straight upward with **0 supports** and **0 messy bridges**.
- **2-Second Tool-Free Cleanout:** Pinch the two long-reach spring tabs on the left and right sides to slide the front cover straight off anytime — no screws, no glue required!
- **Slide-Off Top Dead-Battery Tray:** Grab the built-in side grip ribs and glide the red top tray straight forward over the stepped loading rim to carry dead rechargeables to your charger (works both on a desk and mounted on a wall!).
- **Zero-Glue, Zero-Purge Multi-Color Look:** Print all 4 pieces on **one single 256×256 mm build plate** (every piece also fits the **Bambu Lab A1 Mini**!) — the raised 3D **AA / AAA** badge drops into the back of the front cover and locks permanently between the cover and body with zero glue and zero AMS waste!
- **Parametric OpenSCAD Customizer Included:** Customize for **Dual AA**, **Dual AAA**, **18650**, **CR123A**, custom battery sizes, or 2 / 4 / 6 tiers using `MW_238_Parametric_Customizer.scad`!

---

## Recommended Print Settings (Zero Supports!)
| Setting | Recommended Value |
| :--- | :--- |
| **Printer Compatibility** | Fits **1 Plate** on X1C / P1S / P1P / P2S / A1 (`256×256 mm`) AND fits **A1 Mini** (`180×180 mm`) |
| **Nozzle / Layer Height** | `0.4 mm` nozzle · `0.20 mm` Standard (or `0.16 mm` for extra-silky ramps) |
| **Walls & Infill** | `3` walls · `15%` Gyroid infill |
| **Supports** | **OFF (0% Supports Required)** |
| **Brim** | Not needed (every part has a huge flat base on the build plate) |
| **Material** | PLA, PLA+, or PETG |
| **Estimated Total Filament** | ~**{total_grams:.0f} g** total across all 4 parts |

---

## Parts Breakdown (All 4 Included on Plate 1)
| Piece | File | Suggested Color | Print Footprint (W × D × H) | Est. Filament |
| :--- | :--- | :--- | :--- | :--- |
{parts_table}

---

## Easy 3-Step Assembly (Zero Glue, Zero Screws!)
1. **Drop in the AA / AAA Label Plate (Part 04):** Flip the front cover (**Part 02**) face-down on your table. Drop the gold **AA / AAA** badge (**Part 04**) face-down into the top window from the **back** — its angled lip centers itself and stops flush with the front face so it can never fall forward.
2. **Slide on the Front Cover (Part 02):** Stand the dark main body (**Part 01**) upright on your table. Line up the inner ramp fins of the front cover (**Part 02**) with the matching side grooves inside the main body, and push straight back until both side spring tabs **click** cleanly into place! The body's center wall automatically traps the gold badge from behind with zero glue — and **DO NOT GLUE** the cover so you can pinch the side tabs to open it anytime.
3. **Slide on the Top Dead-Battery Tray (Part 03):** Hold the red dead-battery tray (**Part 03**) by its side grips and slide it straight back onto the top rails from the front until it hits the back stop. **DO NOT GLUE** — pull it straight forward whenever you're ready to carry spent batteries to your charger!

### Optional Wall Mounting
Two built-in keyhole slots on the upper back let you hang the vault on two standard `#6` or `M3.5` / `M4` flat-head or pan-head screws spaced **70 mm apart**.

---

## Tags
`battery dispenser`, `aa battery holder`, `aaa battery holder`, `fifo battery organizer`, `anti jam battery rack`, `dead battery tray`, `desk organizer`, `workshop storage`, `no supports`, `a1 mini`, `parametric`, `openscad`, `customizer`, `makerworld exclusive`, `cosplaydad3d`
"""
    (model_root / "MODEL_LISTING.md").write_text(listing, encoding="utf-8")
    (model_root / "MakerWorld_Ready" / "MODEL_LISTING.md").write_text(listing, encoding="utf-8")


# ===========================================================================
# 11. Main Execution & Full Mechanical / Printability QA Pipeline
# ===========================================================================
def main() -> int:
    print(f"\n==========================================================================")
    print(f"  {MODEL_CODE}: {MODEL_TITLE}")
    print(f"==========================================================================")
    print(f"  AA  Bay: X=[{BAY_AA['x_l']:.1f}, {BAY_AA['x_r']:.1f}], D_ch={BAY_AA['d_ch']:.1f}, "
          f"R_out={BAY_AA['r_outer']:.1f}, Z_E1={BAY_AA['z_e1']:.2f}, Z_O1={BAY_AA['z_o1']:.2f}, "
          f"Z_E2={BAY_AA['z_e2']:.2f}, Z_E2_top_front={BAY_AA['z_e2_top_front']:.2f}")
    print(f"  AAA Bay: X=[{BAY_AAA['x_l']:.1f}, {BAY_AAA['x_r']:.1f}], D_ch={BAY_AAA['d_ch']:.1f}, "
          f"R_out={BAY_AAA['r_outer']:.1f}, Z_E1={BAY_AAA['z_e1']:.2f}, Z_O1={BAY_AAA['z_o1']:.2f}, "
          f"Z_E2={BAY_AAA['z_e2']:.2f}, Z_E2_top_front={BAY_AAA['z_e2_top_front']:.2f}")

    model_root = qa.init_model_folders(MODEL_SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    work_dir = model_root / "04_Blender_Working"
    profile_dir = model_root / "06_Bambu_3MF_Profile"
    concepts_dir = model_root / "02_Paint_And_Finish_Concepts"
    mw_ready_dir = model_root / "MakerWorld_Ready"

    # 1. Build all 4 procedural CAD solids (both Assembled Pose & Print-Bed Pose!)
    print(f"\n[{MODEL_CODE}] Building Part 01: Main Vault Housing + @CosplayDad3D Shield...")
    m01_asm, m01_print = build_part_01_main_vault_housing()

    print(f"[{MODEL_CODE}] Building Part 02: Front Bezel Comb Retainer + Snap Latches...")
    m02_asm, m02_print = build_part_02_front_bezel()

    print(f"[{MODEL_CODE}] Building Part 03: Quick-Detach Top Dead-Battery Caddy...")
    m03_asm, m03_print = build_part_03_dead_battery_caddy()

    print(f"[{MODEL_CODE}] Building Part 04: 3D Embossed AA/AAA Header Label Badge...")
    m04_asm, m04_print = build_part_04_header_badge()

    # 2. Export all 4 print-ready STLs & run strict per-part topological + build-plate QA
    part_defs = [
        ("main_vault_housing", "MW_238_01_Main_Vault_Housing.stl", m01_print, COLOR_HOUSING, 1),
        ("front_bezel_comb_retainer", "MW_238_02_Front_Bezel_Comb_Retainer.stl", m02_print, COLOR_BEZEL, 1),
        ("dead_battery_top_caddy", "MW_238_03_Dead_Battery_Top_Caddy.stl", m03_print, COLOR_CADDY, 1),
        ("aa_aaa_header_label_badge", "MW_238_04_AA_AAA_Header_Label_Badge.stl", m04_print, COLOR_BADGE, 1),
    ]

    stl_paths: list[Path] = []
    parts_audit: list[dict[str, Any]] = []
    for part_id, fname, m_solid, rgb, exp_islands in part_defs:
        p_stl = stl_dir / fname
        qa.write_binary_stl(m_solid, p_stl)
        stl_paths.append(p_stl)

        audit = qa.audit_part_stl(
            p_stl,
            expected_islands=exp_islands,
            min_tris=1800,
            min_unique_normals=180,
            max_dim_xy=178.0,
            max_dim_z=178.0,
            min_bed_area_mm2=40.0,
        )
        plate_m = compute_plate_printability_metrics(p_stl)
        audit.update(plate_m)

        # Enforce strict Wave-4 build-plate printability gates!
        if audit["steep_overhang_pct"] >= 6.0:
            audit["passed"] = False
            audit["errors"].append(f"Steep overhang {audit['steep_overhang_pct']:.2f}% >= 6.0%")
        if audit["oh_52_pct"] > 12.0:
            audit["passed"] = False
            audit["errors"].append(f">52-deg overhang {audit['oh_52_pct']:.2f}% > 12.0%")
        if audit["height_mm"] > 12.0 and audit["tip_ratio"] > 4.0:
            audit["passed"] = False
            audit["errors"].append(f"Tip ratio {audit['tip_ratio']:.2f} > 4.0")
        if audit["z0_contact_area_strict_mm2"] < 40.0:
            audit["passed"] = False
            audit["errors"].append(f"Strict Z0 contact area {audit['z0_contact_area_strict_mm2']:.1f} < 40.0 mm^2")

        audit["part_id"] = part_id
        audit["ams_color_rgb"] = list(rgb)
        parts_audit.append(audit)
        status = "PASS" if audit["passed"] else f"FAIL ({audit['errors']})"
        print(
            f"  [Part QA] {fname:42s} | {status} | dims={audit['dims_mm']} | "
            f"tris={audit['triangles']:,} | nrm={audit['unique_normals']} | "
            f"Z0={audit['z0_contact_area_strict_mm2']:.0f}mm2 | tip={audit['tip_ratio']:.2f} | "
            f"oh52={audit['oh_52_pct']:.2f}% | steep={audit['steep_overhang_pct']:.2f}%"
        )

    # 3. Single-Plate 256x256 Shelf-Packing Verification
    pack_check = verify_single_plate_shelf_pack(stl_paths, bed_w=256.0, bed_h=256.0, margin=12.0, gap=7.0)
    print(
        f"\n  [Plate Pack QA] plates={pack_check['plates_needed']} | "
        f"packed={pack_check['packed_footprint_mm']} <= {pack_check['usable_bed_mm']} | "
        f"passed={pack_check['passed']}"
    )

    # 4. 3D Assembled Mating & Non-Collision Clearance Verification!
    print(f"\n[{MODEL_CODE}] Auditing 3D assembled clearances across all 4 mating interfaces...")
    mating_pairs = [
        (m01_asm, m02_asm, "main_vault_housing", "front_bezel_comb_retainer", 0.18, 0.90),
        (m01_asm, m03_asm, "main_vault_housing", "dead_battery_top_caddy", 0.18, 0.90),
        (m02_asm, m04_asm, "front_bezel_comb_retainer", "aa_aaa_header_label_badge", 0.18, 0.90),
        (m01_asm, m04_asm, "main_vault_housing", "aa_aaa_header_label_badge_rear_backstop", 0.18, 0.90),
    ]
    clearance_audit: list[dict[str, Any]] = []
    for ma, mb, la, lb, lo, hi in mating_pairs:
        c_res = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=lo, max_gap_mm=hi)
        if not (lo <= c_res["min_clearance_mm"] <= hi):
            c_res["passed"] = False
            c_res["errors"].append(
                f"min_clearance_mm={c_res['min_clearance_mm']:.3f} outside strict [{lo}, {hi}] mm"
            )
        clearance_audit.append(c_res)
        status = "PASS" if c_res["passed"] else f"FAIL ({c_res['errors']})"
        print(
            f"  [Mating QA] {c_res['pair']:56s} | {status} | "
            f"overlap={c_res['intersection_volume_mm3']:.5f} mm^3 | min_gap={c_res['min_clearance_mm']:.3f} mm"
        )

    # Non-collision & hopper envelope check
    envelope_pairs = [
        (m02_asm, m03_asm, "front_bezel_comb_retainer", "dead_battery_top_caddy", 5.2, 60.0),
    ]
    envelope_audit: list[dict[str, Any]] = []
    for ma, mb, la, lb, lo, hi in envelope_pairs:
        e_res = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=lo, max_gap_mm=hi)
        envelope_audit.append(e_res)
        status = "PASS" if e_res["passed"] else f"FAIL ({e_res['errors']})"
        print(
            f"  [Envelope QA] {e_res['pair']:54s} | {status} | "
            f"overlap={e_res['intersection_volume_mm3']:.5f} mm^3 | min_gap={e_res['min_clearance_mm']:.3f} mm"
        )

    # 4B. MANDATORY KINEMATIC SLIDE-IN ASSEMBLY SWEEP QA (Zero Ship-in-a-Bottle Collisions!)
    print(f"\n[{MODEL_CODE}] Auditing full kinematic slide-in assembly strokes...")
    latch_mask_l = mf.Manifold.cube([10.0, 65.0, 14.0], False).translate([-65.7, 20.0, 45.0])
    latch_mask_r = mf.Manifold.cube([10.0, 65.0, 14.0], False).translate([55.7, 20.0, 45.0])
    m02_core = m02_asm - latch_mask_l - latch_mask_r
    kinematic_audit: list[dict[str, Any]] = []
    for label, m_static, m_moving, dy_vals in (
        ("part2_core_slide_into_part1", m01_asm, m02_core, np.linspace(-68.0, 0.0, 69)),
        ("part3_caddy_slide_onto_part1", m01_asm, m03_asm, np.linspace(-64.0, 0.0, 65)),
        ("part4_badge_rear_insert_into_part2", m02_asm, m04_asm, np.linspace(+14.0, 0.0, 29)),
    ):
        max_ov_k = 0.0
        for dy in dy_vals:
            ov = float((m_static ^ m_moving.translate([0.0, float(dy), 0.0])).volume())
            if ov > max_ov_k:
                max_ov_k = ov
        k_pass = max_ov_k <= 1e-4
        kinematic_audit.append(
            {
                "motion": label,
                "steps_checked": int(len(dy_vals)),
                "max_overlap_mm3": round(max_ov_k, 6),
                "passed": k_pass,
            }
        )
        print(f"  [Kinematic QA] {label:38s} | {'PASS' if k_pass else 'FAIL'} | max_overlap={max_ov_k:.6f} mm^3 ({len(dy_vals)} steps)")

    # 5. Virtual IEC Battery Passage Sweep & Dead-Battery Caddy Flat-Fit Verification!
    print(f"\n[{MODEL_CODE}] Auditing Virtual IEC AA & AAA Passage Sweeps + Caddy Flat Fit...")
    m_vault_asm = m01_asm + m02_asm
    m_aa_gauges = build_virtual_battery_sweep_gauges(BAY_AA)
    m_aaa_gauges = build_virtual_battery_sweep_gauges(BAY_AAA)
    m_dead_caddy_gauges = build_caddy_dead_battery_gauges()
    battery_audit: list[dict[str, Any]] = []
    for m_host, m_g, host_lbl, lbl, lo_b, hi_b in (
        (m_vault_asm, m_aa_gauges, "assembled_vault", "iec_AA_14.5x50.5_sweep_23poses", 0.40, 1.20),
        (m_vault_asm, m_aaa_gauges, "assembled_vault", "iec_AAA_10.5x44.5_sweep_23poses", 0.40, 1.20),
        (m03_asm, m_dead_caddy_gauges, "dead_battery_top_caddy", "flat_floor_2xAA_3xAAA_cells", 0.30, 1.50),
    ):
        b_res = qa.audit_pair_clearance(m_host, m_g, host_lbl, lbl, min_gap_mm=lo_b, max_gap_mm=hi_b)
        battery_audit.append(b_res)
        status = "PASS" if b_res["passed"] else f"FAIL ({b_res['errors']})"
        print(
            f"  [Battery QA] {b_res['pair']:55s} | {status} | "
            f"overlap={b_res['intersection_volume_mm3']:.5f} mm^3 | min_gap={b_res['min_clearance_mm']:.3f} mm"
        )

    # 6. Write & Verify OpenSCAD Parametric Customizer (`MakerWorld_Ready/MW_238_Parametric_Customizer.scad`)
    scad_path = mw_ready_dir / f"{MODEL_CODE}_Parametric_Customizer.scad"
    scad_path.write_text(OPENSCAD_CUSTOMIZER_SOURCE, encoding="utf-8")
    print(f"\n[{MODEL_CODE}] Compiling & Auditing OpenSCAD Parametric Customizer ({scad_path.name})...")
    scad_checks: list[dict[str, Any]] = []
    for tag, overrides, min_t, min_n in (
        ("default_housing_AA_AAA", {"part_to_render": "housing", "bay_preset": "AA_AAA_Dual"}, 600, 40),
        ("custom_housing_18650", {"part_to_render": "housing", "bay_preset": "Dual_18650"}, 600, 40),
        ("default_bezel_AA_AAA", {"part_to_render": "bezel", "bay_preset": "AA_AAA_Dual"}, 600, 40),
        ("default_caddy_AA_AAA", {"part_to_render": "caddy", "bay_preset": "AA_AAA_Dual"}, 300, 24),
        ("default_badge_AA_AAA", {"part_to_render": "badge", "bay_preset": "AA_AAA_Dual"}, 300, 24),
    ):
        tmp_stl = work_dir / f"scad_verify_{tag}.stl"
        m_scad = qa.compile_openscad_to_manifold(scad_path, tmp_stl, overrides=overrides)
        m_scad_g = qa.ground_manifold(m_scad, center_xy=True)
        qa.write_binary_stl(m_scad_g, tmp_stl)
        s_aud = qa.audit_part_stl(
            tmp_stl,
            expected_islands=1,
            min_tris=min_t,
            min_unique_normals=min_n,
            max_dim_xy=250.0,
            max_dim_z=250.0,
            min_bed_area_mm2=40.0,
        )
        s_aud["preset_test"] = tag
        scad_checks.append(s_aud)
        print(
            f"  [SCAD QA] {tag:26s} | passed={s_aud['passed']} | dims={s_aud['dims_mm']} | "
            f"tris={s_aud['triangles']:,} | closed={s_aud['is_closed_manifold']} | isl={s_aud['islands']}"
        )

    # 7. Package All 4 Print-Ready STLs into Multi-Object `.3mf` (`native_bambu=False` in parallel wave!)
    out_3mf = profile_dir / f"{MODEL_SLUG}_Plate.3mf"
    qa.package_multiobject_3mf(
        stl_paths=stl_paths,
        out_3mf_path=out_3mf,
        title=f"{MODEL_CODE} - {MODEL_TITLE}",
        native_bambu=False,
    )
    shutil.copy2(out_3mf, mw_ready_dir / out_3mf.name)
    print(f"\n[{MODEL_CODE}] Packaged multi-object 3MF (native_bambu=False): {out_3mf.name}")

    # 8. Aggregate Overall QA Verdict
    all_parts_ok = all(p["passed"] for p in parts_audit)
    all_clear_ok = all(c["passed"] for c in clearance_audit)
    all_env_ok = all(e["passed"] for e in envelope_audit)
    all_kin_ok = all(k["passed"] for k in kinematic_audit)
    all_bat_ok = all(b["passed"] for b in battery_audit)
    all_scad_ok = all(s["passed"] for s in scad_checks)
    all_passed = bool(
        all_parts_ok and all_clear_ok and all_env_ok and all_kin_ok and all_bat_ok and all_scad_ok and pack_check["passed"]
    )

    min_c = min(c["min_clearance_mm"] for c in clearance_audit)
    max_c = max(c["min_clearance_mm"] for c in clearance_audit)
    total_tris = sum(p["triangles"] for p in parts_audit)

    # 9. Render 4-Panel Studio + Internal Cross-Section Cutaway Sheet (`1600x1200`)
    #    Cut plane `Y_asm = 57.5 mm` slices simultaneously through Part 1 outer walls/divider/grooves,
    #    Part 2 Even wedges + lateral comb tongues (0.28 mm gap!), Part 1 Odd wedges + 0.80 mm crown ribs,
    #    AND Part 1 top 45-deg dovetail rails + Part 3 red dead-battery caddy (>=3.2 mm walls!) engagement!
    assembled_parts_vis = [
        (m01_asm, COLOR_HOUSING, "01 Main Vault Housing"),
        (m02_asm, COLOR_BEZEL, "02 Front Bezel Comb"),
        (m03_asm, COLOR_CADDY, "03 Dead-Battery Caddy"),
        (m04_asm, COLOR_BADGE, "04 AA/AAA Label Badge"),
    ]
    max_ov = max(c["intersection_volume_mm3"] for c in clearance_audit)
    max_oh52 = max(p["oh_52_pct"] for p in parts_audit)
    metrics_lines = [
        f"STL QA: {len(parts_audit)}/4 WATERTIGHT 2-MANIFOLDS | {total_tris:,} TRIS | 1 ISL/STL | MAX >52deg OH={max_oh52:.2f}% | 1-PLATE {pack_check['packed_footprint_mm'][0]:.0f}x{pack_check['packed_footprint_mm'][1]:.0f}mm",
        f"MATING & KINEMATICS: {max_ov:.5f} mm^3 OVERLAP (4 PAIRS + 3 SLIDE SWEEPS) | MIN GAP={min_c:.3f}..{max_c:.3f}mm | ZERO-GLUE CAPTIVE BADGE",
        f"IEC BATTERY QA: AA={battery_audit[0]['min_clearance_mm']:.3f}mm, AAA={battery_audit[1]['min_clearance_mm']:.3f}mm, CADDY FLAT={battery_audit[2]['min_clearance_mm']:.3f}mm | 5 SCAD TESTS | ALL_PASSED={all_passed}",
    ]
    quad_png = concepts_dir / f"{MODEL_CODE}_QA_Quad_Sheet.png"
    qa.render_quad_verification_sheet(
        parts=assembled_parts_vis,
        out_png_path=quad_png,
        title=f"{MODEL_CODE} — Comb-Interlock Anti-Jam FIFO Dual AA/AAA Battery Vault",
        subtitle="Constant-Radius Serpentine Baffles + Crown Ribs + Quick-Detach Top Dead-Battery Caddy + OpenSCAD Customizer",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=57.5,
    )
    shutil.copy2(quad_png, mw_ready_dir / quad_png.name)
    print(f"[{MODEL_CODE}] Rendered 4-panel verification sheet: {quad_png}")

    # 10. Write QA_REPORT.json & MODEL_LISTING.md
    qa_report = {
        "code": MODEL_CODE,
        "slug": MODEL_SLUG,
        "category": MODEL_CATEGORY,
        "allow_pip": ALLOW_PIP,
        "riffs_considered": RIFFS_CONSIDERED,
        "chosen_riff_title": MODEL_TITLE,
        "riff_improvement_summary": RIFF_SUMMARY,
        "makers_supply_bom": MAKERS_SUPPLY_BOM,
        "parts_audit": parts_audit,
        "clearance_audit": clearance_audit,
        "envelope_audit": envelope_audit,
        "kinematic_assembly_audit": kinematic_audit,
        "battery_passage_audit": battery_audit,
        "single_plate_pack": pack_check,
        "scad_customizer_audit": scad_checks,
        "all_passed": all_passed,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    (model_root / "QA_REPORT.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    write_model_listing(model_root, parts_audit, clearance_audit)

    print(f"\n[{MODEL_CODE}] DONE -> all_passed={all_passed}, stls={len(stl_paths)}, min_clr={min_c:.3f} mm")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
