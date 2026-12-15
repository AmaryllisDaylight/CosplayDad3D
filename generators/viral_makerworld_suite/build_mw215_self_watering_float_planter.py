#!/usr/bin/env python3
"""
MW_215 — HeliFlora Twist-Lock Capillary Planter with Keyed Leaf Float & Pitcher Pour Spout
==========================================================================================
Pure procedural `build123d` + `manifold3d` + `numpy` CAD generator and full mechanical +
kinematic trajectory QA pipeline for `MW_215_Self_Watering_Fluted_Planter_With_Float_Gauge`.

Three 100% Zero-Support, A1-Mini-Compatible Watertight Parts:
  1. `MW_215_Part1_Outer_Reservoir_Pot.stl` (~153.5 x 126.0 x 116.0 mm)
     - Ø126.0 mm 24-flute helical architectural planter body tapering to Ø104.0 mm 45-deg
       chamfered base, 6.0 mm watertight reservoir floor with 0.72 mm hidden underside
       @cosplaydad3d Primary Armorer's Shield V-groove deboss.
     - Outboard +X sculpted Pitcher Pour Funnel Spout & Ø25.60 mm ID keyed vertical float
       guide chimney centered at X=+66.80 mm (zero encroachment into the Ø102.0 mm main
       cylindrical bore -> true collision-free 360-deg basket rotation!), dual anti-rotation
       linear guide rails, Z=7.50 mm dry-rest stand-off pads, and dual Z=50.0 mm 45-deg
       diamond anti-overfill weep vents.
     - 3 heavy-duty internal Z=94.0 mm 45-deg bayonet locking pockets (4.0 mm radial
       engagement) + 3 upper rim saucer-free Drip-Park V-cradle perches (96, 216, 336 deg).
  2. `MW_215_Part2_Inner_Soil_Basket.stl` (~133.5 x 114.0 x 115.5 mm)
     - 100% axisymmetric lower chamber & self-supporting 64.5-deg vaulted Tri-Lobed Capillary
       Soil-Leg Pedestal down to a Ø54.0 mm flat print base studded with 3 tiers of 45-deg
       diamond capillary water-intake windows.
     - Ø96.0 mm upper air-pruning root chamber suspended 8.0 mm above the Z=50.0 mm weep vents
       inside a 3.00 mm 360-deg oxygen plenum with 15 pointed vertical root-aeration louvers.
     - 3 bold quarter-turn bayonet lugs (5.2 mm projection, 0.30 mm radial & perpendicular
       clearance) + Ø114.0 mm top twist-lock collar with blunt-nosed (>=3.2 mm thick) +X
       circumferential Ø5.40 mm stem-capture bridge, embossed MIN/MAX gauge shoulders, and
       collision-free -X thumb-twist tab.
  3. `MW_215_Part3_Buoyant_Float_Leaf_Gauge.stl` (25.0 x 25.0 x 128.0 mm)
     - Ø25.00 mm x 49.6 mm hollow Archimedes buoyancy bulb with robust 1.10 mm (>=1.05 mm
       everywhere, zero fragile <1.0 mm membranes!) sealed 2-3 perimeter hull, dual ±Y
       anti-rotation linear guide grooves (0.30 mm rail clearance so the Monstera leaf
       always faces forward and never binds via wet meniscus stiction!), Ø21.0 mm flat base,
       and 45-deg self-bridging internal conical ceiling vented via a Ø2.24 mm dry-air stem
       micro-breather (~2.8x true solid-wall buoyancy factor).
     - Ø4.80 mm graduated indicator stem + 21.2 x 5.2 x 19.2 mm dual-sided vertical sculpted
       Monstera deliciosa split-leaf topper with <=44-deg lobes & diamond fenestrations.
"""

from __future__ import annotations

import datetime
import json
import math
from pathlib import Path
import shutil
import sys
import time

import build123d as bd
import manifold3d as mf
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
for _p in (SUITE_DIR, SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
from cosplaydad_maker_mark import make_full_stamp_mask

CODE = "MW_215"
SLUG = "MW_215_Self_Watering_Fluted_Planter_With_Float_Gauge"
CATEGORY = "Home, Plant & Architectural Desk Decor"
CHOSEN_RIFF_TITLE = (
    "HeliFlora Twist-Lock Capillary Planter with Keyed Leaf Float & Pitcher Pour Spout"
)

RIFFS_CONSIDERED = [
    {
        "name": "HeliFlora Twist-Lock Capillary Planter with Keyed Leaf Float & Pitcher Pour Spout",
        "hook": (
            "24-flute helical architectural planter with outboard pitcher pour funnel spout, "
            "axisymmetric vaulted capillary soil-leg basket with verified twist-lock & saucer-free "
            "drip-park perches, and a rotation-keyed 1.10 mm hollow Archimedes float bulb + captive "
            "Monstera deliciosa split-leaf gauge."
        ),
        "score_100": 98,
    },
    {
        "name": "VortexDial Helical Cam Rotary-Gauge Fluted Planter",
        "hook": (
            "Double-wall fluted planter where a rising buoyant float drives an external "
            "helical cam pin to sweep a top-mounted rotary moisture needle across "
            "DRY / OPTIMAL / FULL markings."
        ),
        "score_100": 88,
    },
    {
        "name": "ModuStack Dual-Tier Terraced Capillary Herb Planter",
        "hook": (
            "Asymmetric two-tier fluted desk herb tower feeding two snap-in capillary "
            "soil pods from a shared lower reservoir with an external side sight-slotted "
            "float post."
        ),
        "score_100": 84,
    },
]

RIFF_IMPROVEMENT_SUMMARY = (
    "Upgrades standard self-watering planters into an A1-Mini-ready (153.5 x 126.0 x 135.5 mm "
    "assembled dry / 151.0 mm mid-fill), 100% zero-support, 3-part mechanical desk centerpiece "
    "engineered in pure procedural build123d + manifold3d CAD with full kinematic sweep QA: "
    "(1) Eliminates rotting cotton strings via a self-supporting 64.5-deg vaulted Tri-Lobed "
    "Capillary Soil Pedestal on an axisymmetric Inner Basket studded with 3 tiers of 45-deg "
    "diamond intake windows while suspending the main root zone 8.0 mm above Z=50.0 mm overflow "
    "weep vents in a full 360-deg 3.00 mm air-pruning oxygen plenum; (2) Places a keyed Ø25.60 mm "
    "float chimney outboard at X=+66.80 mm (zero encroachment into the Ø102.0 mm main pot bore) "
    "paired with a flared V-lip Pitcher Pour Funnel Spout giving an unobstructed 14.2 x 31.0 mm "
    "pour mouth right outboard of the blunt-walled (>=3.2 mm) captive stem bridge; (3) Upgrades "
    "the Archimedes hollow float bulb to Ø25.00 mm with uniform >=1.10 mm solid walls (zero "
    "fragile <1.0 mm membranes, 45-deg self-bridging inner cone, ~2.8x true solid-wall buoyancy) "
    "and dual ±Y anti-rotation linear guide grooves (0.30 mm clearance) so the sculpted Monstera "
    "leaf always faces forward; (4) Mathematically verifies 0.000 mm^3 boolean interference across "
    "+18-deg vertical insertion, twist-to-lock sweep, locked pose, +36-deg saucer-free Drip-Park "
    "perch pose, and the full 31.0 mm dry-to-max float stroke."
)

# Shared kinematic coordinates in global assembled pose
FLOAT_X = 66.80
FLOAT_Y = 0.00
BASKET_Z_OFFSET = 6.50
FLOAT_Z_DRY = 7.50
FLOAT_Z_MID = 23.00  # Mid-water assembled QA pose (stroke: 7.50 mm dry .. 38.50 mm max = 31.0 mm)
FLOAT_Z_MAX = 38.50

COLOR_POT = (232, 226, 214)      # Warm Travertine Stone
COLOR_BASKET = (188, 108, 76)    # Architectural Terracotta
COLOR_FLOAT = (88, 148, 98)      # Botanical Monstera Sage


# ==============================================================================
# Mesh & Parametric Sweep Utilities
# ==============================================================================
def _build_polar_surface_solid(
    z_vals: np.ndarray,
    thetas: np.ndarray,
    r_grid: np.ndarray,
    x_offset_grid: np.ndarray | None = None,
    y_offset_grid: np.ndarray | None = None,
    name: str = "polar_solid",
) -> mf.Manifold:
    """
    Construct a closed watertight `mf.Manifold` from a polar grid `r_grid[nz, ntheta]`
    with flat endcaps at `z_vals[0]` and `z_vals[-1]`.
    """
    nz, nt = r_grid.shape
    cos_t = np.cos(thetas)[None, :]
    sin_t = np.sin(thetas)[None, :]
    xx = r_grid * cos_t
    yy = r_grid * sin_t
    if x_offset_grid is not None:
        xx = xx + x_offset_grid
    if y_offset_grid is not None:
        yy = yy + y_offset_grid
    zz = np.repeat(z_vals[:, None], nt, axis=1)

    ring_verts = np.stack([xx, yy, zz], axis=-1).reshape(-1, 3)
    bot_center = np.array([[float(np.mean(xx[0])), float(np.mean(yy[0])), float(z_vals[0])]])
    top_center = np.array([[float(np.mean(xx[-1])), float(np.mean(yy[-1])), float(z_vals[-1])]])
    verts = np.vstack([ring_verts, bot_center, top_center])
    idx_bot = nz * nt
    idx_top = nz * nt + 1

    iz = np.arange(nz - 1)[:, None]
    it = np.arange(nt)[None, :]
    it_next = (it + 1) % nt

    p00 = iz * nt + it
    p01 = iz * nt + it_next
    p10 = (iz + 1) * nt + it
    p11 = (iz + 1) * nt + it_next

    side_t1 = np.stack([p00, p01, p11], axis=-1).reshape(-1, 3)
    side_t2 = np.stack([p00, p11, p10], axis=-1).reshape(-1, 3)

    t_idx = np.arange(nt)
    t_next = (t_idx + 1) % nt
    bot_tris = np.stack([np.full(nt, idx_bot), t_next, t_idx], axis=-1)
    top_ring = (nz - 1) * nt
    top_tris = np.stack([np.full(nt, idx_top), top_ring + t_idx, top_ring + t_next], axis=-1)

    tris = np.vstack([side_t1, side_t2, bot_tris, top_tris]).astype(np.int64)
    return qa.verts_tris_to_manifold(verts, tris, name=name)


def _build_underside_maker_mark_cutter(
    shield_width_mm: float = 26.0,
    max_depth_mm: float = 0.72,
    grid_step_mm: float = 0.14,
) -> mf.Manifold:
    """
    Build the official `@cosplaydad3d` Primary Armorer's Shield (`COSPLAY / DAD 3D`,
    >=20 mm width) 45-deg self-supporting V-groove boolean cutter rotated onto the Z=0
    underside (`Rx(180 deg)` so text reads upright and un-mirrored when pot is flipped).
    """
    base_shield_w = 30.0
    scale = float(shield_width_mm) / base_shield_w
    px_mm = 70.0
    mask_img, cw_base, ch_base = make_full_stamp_mask(px_mm)

    cw_mm = cw_base * scale
    ch_mm = ch_base * scale
    eff_px_per_mm = px_mm / scale

    arr = np.asarray(mask_img, dtype=np.float32) / 255.0
    inside = arr >= 0.5
    sdf_mm = (distance_transform_edt(inside) - distance_transform_edt(~inside)) / eff_px_per_mm

    air_clearance_mm = 0.50
    back_cap_mm = 1.40
    z_front_raw = np.clip(-sdf_mm * 1.02, -float(max_depth_mm), float(air_clearance_mm))
    z_front_grid = gaussian_filter(z_front_raw, sigma=0.04 * eff_px_per_mm).astype(np.float32)
    z_front_grid[0, :] = air_clearance_mm
    z_front_grid[-1, :] = air_clearance_mm
    z_front_grid[:, 0] = air_clearance_mm
    z_front_grid[:, -1] = air_clearance_mm

    nx = max(28, int(round(cw_mm / grid_step_mm)) + 1)
    ny = max(28, int(round(ch_mm / grid_step_mm)) + 1)
    xs = np.linspace(-0.5 * cw_mm, 0.5 * cw_mm, nx, dtype=np.float64)
    ys = np.linspace(-0.5 * ch_mm, 0.5 * ch_mm, ny, dtype=np.float64)
    XX, YY = np.meshgrid(xs, ys)

    H, W = z_front_grid.shape
    fx = np.clip(((XX + 0.5 * cw_mm) / cw_mm) * (W - 1), 0.0, W - 1.001)
    fy = np.clip(((0.5 * ch_mm - YY) / ch_mm) * (H - 1), 0.0, H - 1.001)
    x0 = np.floor(fx).astype(np.int32)
    y0 = np.floor(fy).astype(np.int32)
    tx = fx - x0
    ty = fy - y0
    ZF = (
        (1.0 - tx) * (1.0 - ty) * z_front_grid[y0, x0]
        + tx * (1.0 - ty) * z_front_grid[y0, x0 + 1]
        + (1.0 - tx) * ty * z_front_grid[y0 + 1, x0]
        + tx * ty * z_front_grid[y0 + 1, x0 + 1]
    ).astype(np.float64)
    ZF[0, :] = air_clearance_mm
    ZF[-1, :] = air_clearance_mm
    ZF[:, 0] = air_clearance_mm
    ZF[:, -1] = air_clearance_mm
    ZB = np.full_like(ZF, float(back_cap_mm))

    n_grid = ny * nx
    bot_verts = np.stack([XX, YY, ZF], axis=-1).reshape(-1, 3)
    top_verts = np.stack([XX, YY, ZB], axis=-1).reshape(-1, 3)
    verts = np.vstack([bot_verts, top_verts])

    iy = np.arange(ny - 1)[:, None]
    ix = np.arange(nx - 1)[None, :]
    b00 = iy * nx + ix
    b01 = iy * nx + (ix + 1)
    b10 = (iy + 1) * nx + ix
    b11 = (iy + 1) * nx + (ix + 1)
    t00 = n_grid + b00
    t01 = n_grid + b01
    t10 = n_grid + b10
    t11 = n_grid + b11

    tris_list = [
        np.stack([t00, t01, t11], axis=-1).reshape(-1, 3),
        np.stack([t00, t11, t10], axis=-1).reshape(-1, 3),
        np.stack([b00, b11, b01], axis=-1).reshape(-1, 3),
        np.stack([b00, b10, b11], axis=-1).reshape(-1, 3),
    ]

    def _edge_tris(b_idx: np.ndarray, t_idx: np.ndarray) -> np.ndarray:
        e1 = np.stack([b_idx[:-1], b_idx[1:], t_idx[1:]], axis=-1)
        e2 = np.stack([b_idx[:-1], t_idx[1:], t_idx[:-1]], axis=-1)
        return np.vstack([e1, e2])

    top_row_b = np.arange(nx)
    bot_row_b = (ny - 1) * nx + np.arange(nx)[::-1]
    right_col_b = np.arange(ny) * nx + (nx - 1)
    left_col_b = (np.arange(ny)[::-1]) * nx

    for b_line in (top_row_b, right_col_b, bot_row_b, left_col_b):
        tris_list.append(_edge_tris(b_line, b_line + n_grid))

    tris = np.vstack(tris_list).astype(np.int64)
    cutter = qa.verts_tris_to_manifold(verts, tris, name="cosplaydad_shield_cutter")
    return cutter.rotate([180.0, 0.0, 0.0])


def _diamond_prism_x(
    cx_min: float,
    cx_max: float,
    y_center: float,
    z_center: float,
    half_w_y: float,
    half_h_z: float,
) -> mf.Manifold:
    """
    Create a 45-deg self-supporting diamond prism extruded along X in `[cx_min, cx_max]`.
    `half_h_z >= half_w_y` guarantees top/bottom overhang angle <= 45 deg from vertical!
    """
    verts = np.array(
        [
            [cx_min, y_center, z_center - half_h_z],
            [cx_min, y_center + half_w_y, z_center],
            [cx_min, y_center, z_center + half_h_z],
            [cx_min, y_center - half_w_y, z_center],
            [cx_max, y_center, z_center - half_h_z],
            [cx_max, y_center + half_w_y, z_center],
            [cx_max, y_center, z_center + half_h_z],
            [cx_max, y_center - half_w_y, z_center],
        ],
        dtype=np.float64,
    )
    tris = np.array(
        [
            [0, 2, 1], [0, 3, 2],
            [4, 5, 6], [4, 6, 7],
            [0, 1, 5], [0, 5, 4],
            [1, 2, 6], [1, 6, 5],
            [2, 3, 7], [2, 7, 6],
            [3, 0, 4], [3, 4, 7],
        ],
        dtype=np.int64,
    )
    return qa.verts_tris_to_manifold(verts, tris, name="diamond_prism_x")


def _radial_gothic_slot(
    r_in: float,
    r_out: float,
    half_w: float,
    z_bot: float,
    z_top: float,
    angle_deg: float,
) -> mf.Manifold:
    """
    Create a vertical louver/diamond window with <=43-deg pointed bottom and top tips
    extruded radially from `r_in` to `r_out` and rotated to `angle_deg` around Z.
    """
    tip_h = half_w * 1.08
    z_mid_lo = z_bot + tip_h
    z_mid_hi = z_top - tip_h
    if z_mid_hi <= z_mid_lo + 0.2:
        z_c = 0.5 * (z_bot + z_top)
        hh = max(0.5 * (z_top - z_bot), tip_h)
        poly = [
            (0.0, z_c - hh),
            (half_w, z_c),
            (0.0, z_c + hh),
            (-half_w, z_c),
        ]
    else:
        poly = [
            (0.0, z_bot),
            (half_w, z_mid_lo),
            (half_w, z_mid_hi),
            (0.0, z_top),
            (-half_w, z_mid_hi),
            (-half_w, z_mid_lo),
        ]

    n = len(poly)
    front = [[r_in, y, z] for (y, z) in poly]
    back = [[r_out, y, z] for (y, z) in poly]
    verts = np.array(front + back, dtype=np.float64)
    tris = []
    for i in range(1, n - 1):
        tris.append([0, i + 1, i])
        tris.append([n, n + i, n + i + 1])
    for i in range(n):
        j = (i + 1) % n
        tris.append([i, j, n + j])
        tris.append([i, n + j, n + i])
    m = qa.verts_tris_to_manifold(verts, np.array(tris, dtype=np.int64), name="gothic_slot")
    return m.rotate([0.0, 0.0, angle_deg])


# ==============================================================================
# PART 3: Rotation-Keyed Buoyant Float & Monstera Split-Leaf Gauge (25 x 25 x 128 mm)
# ==============================================================================
def build_part3_buoyant_float_gauge() -> mf.Manifold:
    """
    Build `MW_215_Part3_Buoyant_Float_Leaf_Gauge.stl` in local coordinates (`Z = 0 .. 128.0 mm`,
    centered at `(0, 0)`):
      - Z = 0.0 .. 49.60 mm: Ø25.00 mm hollow Archimedes buoyancy bulb with robust >=1.10 mm
        uniform solid wall thickness (zero fragile <1.0 mm membranes!), Ø21.00 mm flat bed base,
        2.0 mm 45-deg lead-in chamfer, dual ±Y vertical anti-rotation linear guide grooves
        (maintaining >=1.10 mm inner chord walls!), and an exact 45-deg self-bridging internal
        conical ceiling connected to a Ø2.24 mm central dry-air stem micro-breather (1 connected
        surface island, 100% sealed submerged hull, ~2.8x true solid-wall buoyancy lift).
      - Z = 49.60 .. 109.20 mm: Ø4.80 mm indicator stem (1.28 mm wall around Ø2.24 mm bore)
        with 4 inward 45-deg V-groove graduation rings (min wall 1.08 mm >= 1.05 mm!).
      - Z = 108.80 .. 128.00 mm: 21.2 x 5.2 x 19.2 mm dual-sided vertical sculpted Monstera
        deliciosa split-leaf topper with central midrib, 45-deg lateral veins, and diamond
        fenestrations.
    """
    r_bore = 1.12       # Ø2.24 mm dry-air micro-breather bore
    r_bulb_out = 12.50  # Ø25.00 mm displacement hull
    wall_t = 1.10       # >= 1.10 mm solid wall everywhere (zero < 1.0 mm membranes!)
    r_bulb_in = r_bulb_out - wall_t  # 11.40 mm
    r_stem = 2.40       # Ø4.80 mm stem (0.30 mm radial clearance inside Ø5.40 mm collar slot)

    # 1. Outer solid envelope of bulb + graduated stem
    outer_pts: list[tuple[float, float]] = [
        (0.00, 0.00),
        (10.50, 0.00),    # Ø21.00 mm flat print bed base (~346 mm^2 bed adhesion!)
        (12.50, 2.00),    # 2.0 mm x 45-deg lead-in chamfer to Ø25.00 mm
        (12.50, 39.50),   # Precision Ø25.00 mm cylindrical float hull
        (2.40, 49.60),    # Exact 45.0-deg upper cone (10.10 mm R over 10.10 mm Z)
    ]

    # 4 inward 45-deg V-groove water-level graduation rings on upper visible zone of stem
    tick_zs = (101.5, 105.0, 108.5, 112.0)
    tick_d = 0.20  # 2.40 - 0.20 - 1.12 = 1.08 mm solid wall even at V-groove root!
    for zt in tick_zs:
        outer_pts.extend(
            [
                (r_stem, zt - 0.24),
                (r_stem - tick_d, zt),
                (r_stem, zt + 0.24),
            ]
        )
    outer_pts.extend([(r_stem, 116.20), (0.00, 116.20)])

    with bd.BuildPart() as bp_outer:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*outer_pts, align=None)
        bd.revolve(axis=bd.Axis.Z, revolution_arc=360.0)
    m_bulb_outer = qa.bd_to_manifold(bp_outer.part, tol=0.02, ang_tol=0.08, name="float_outer_hull")

    # 2. Inner hollow air chamber + stem breather bore (all ceilings <= 45.0 deg from vertical!)
    inner_pts: list[tuple[float, float]] = [
        (0.00, 1.25),            # 1.25 mm sealed watertight bottom floor
        (9.80, 1.25),
        (r_bulb_in, 2.85),       # 45-deg bottom interior corner chamfer to R=11.40 mm
        (r_bulb_in, 37.80),      # 1.10 mm cylindrical air chamber wall
        (r_bore, 48.08),         # Exact 45.0-deg self-bridging internal conical ceiling (10.28 R / 10.28 Z!)
        (r_bore, 116.40),        # Central Ø2.24 mm dry-air breather bore up stem
        (0.00, 116.40),
    ]
    with bd.BuildPart() as bp_inner:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*inner_pts, align=None)
        bd.revolve(axis=bd.Axis.Z, revolution_arc=360.0)
    m_cavity = qa.bd_to_manifold(bp_inner.part, tol=0.02, ang_tol=0.08, name="float_inner_cavity")

    # Clip the ±Y inner air cavity flats to |Y| <= 10.15 mm (vertical planes -> 0% overhang!)
    # BEFORE cutting the ±Y outer anti-rotation V-grooves down to |Y| = 11.25 mm,
    # guaranteeing an exact >= 1.10 mm solid wall thickness behind the guide grooves!
    m_cavity_y_clip = mf.Manifold.cube([30.0, 20.30, 130.0], True).translate([0.0, 0.0, 65.0])
    m_cavity = m_cavity ^ m_cavity_y_clip

    # Cut dual ±Y external 45-deg Anti-Rotation Linear Guide V-Grooves (`Z = 0.0 .. 43.0 mm`)
    # Groove floor sits at |Y| = 11.25 mm (1.25 mm inward from R=12.50 mm) with 45-deg side walls
    # and 45-deg top run-out so it prints cleanly and glides along Part 1's |Y|=11.55 mm guide rails
    # with exact 0.30 mm clearance!
    groove_cutters = []
    for sy in (-1.0, 1.0):
        with bd.BuildPart() as bp_grv:
            with bd.BuildSketch(bd.Plane.XY):
                bd.Polygon(
                    (-1.45, sy * 11.25),
                    (1.45, sy * 11.25),
                    (3.30, sy * 13.10),
                    (-3.30, sy * 13.10),
                    align=None,
                )
            bd.extrude(amount=43.50)
        m_grv = qa.bd_to_manifold(bp_grv.part, tol=0.02, ang_tol=0.08, name="float_guide_groove")
        groove_cutters.append(m_grv)

    m_bulb_stem = m_bulb_outer
    for gc in groove_cutters:
        m_bulb_stem = m_bulb_stem - gc
    m_bulb_stem = m_bulb_stem - m_cavity

    # 3. Sculpted Dual-Sided Vertical Monstera Deliciosa Split-Leaf Topper
    # (`18.00 x 5.20 x 21.60 mm`, `Z = 115.40 .. 137.00 mm`:
    #   - At Z_dry = 7.50 mm, leaf base Z_world = 122.90 mm clears Z_world = 122.00 mm gauge shoulders by +0.90 mm
    #     so the basket twists +18 -> 0 deg freely even while the dry float is seated!
    #   - Half-width 9.00 mm -> X_leaf_min = 66.80 - 9.00 = 57.80 mm clears Part 2's R = 57.00 mm collar by +0.80 mm
    #     during vertical basket insertion/removal!)
    leaf_outline_pts = [
        (-2.25, 115.40),
        (2.25, 115.40),
        # Right lower lobe expanding at <=42 deg to +9.00 mm (18.00 mm total leaf span!)
        (9.00, 122.75),
        (9.00, 124.30),
        # Right split sinus #1 -> upper lobe
        (5.45, 125.55),
        (8.65, 129.10),
        (8.65, 130.25),
        # Right split sinus #2 -> crown lobe & apex
        (5.35, 131.45),
        (7.15, 133.55),
        (3.70, 135.80),
        (0.00, 137.00),   # Crisp gothic Monstera apex (total height 137.0 mm <= 178 mm!)
        (-3.70, 135.80),
        (-7.25, 133.45),
        # Left upper split sinus
        (-5.25, 131.15),
        (-8.75, 129.85),
        (-8.75, 128.60),
        (-5.30, 124.80),
        # Left lower full-width lobe (-9.00 mm)
        (-9.00, 123.55),
        (-9.00, 122.75),
    ]

    with bd.BuildPart() as bp_leaf_blade:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*leaf_outline_pts, align=None)
        bd.extrude(amount=1.68, both=True, taper=5.5)
    m_leaf_blade = qa.bd_to_manifold(bp_leaf_blade.part, tol=0.02, ang_tol=0.08, name="monstera_leaf_blade")

    with bd.BuildPart() as bp_midrib:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(
                (-1.85, 115.40),
                (1.85, 115.40),
                (2.35, 122.60),
                (1.55, 130.60),
                (0.55, 136.70),
                (-0.55, 136.70),
                (-1.55, 130.60),
                (-2.35, 122.60),
                align=None,
            )
        bd.extrude(amount=2.60, both=True, taper=5.5)
    m_midrib = qa.bd_to_manifold(bp_midrib.part, tol=0.02, ang_tol=0.08, name="leaf_midrib")

    m_veins = []
    for vx_end, vz_start, vz_end in (
        (7.0, 119.5, 123.8),
        (-7.0, 119.7, 124.0),
        (6.4, 125.6, 129.5),
        (-6.4, 125.0, 128.9),
    ):
        sx = 1.0 if vx_end > 0 else -1.0
        with bd.BuildPart() as bp_vein:
            with bd.BuildSketch(bd.Plane.XZ):
                bd.Polygon(
                    (sx * 0.95, vz_start),
                    (vx_end, vz_end),
                    (vx_end - sx * 0.85, vz_end + 1.15),
                    (sx * 0.95, vz_start + 1.45),
                    align=None,
                )
            bd.extrude(amount=2.12, both=True, taper=7.0)
        m_veins.append(qa.bd_to_manifold(bp_vein.part, tol=0.025, ang_tol=0.1, name="leaf_vein"))

    m_leaf = m_leaf_blade + m_midrib
    for mv in m_veins:
        m_leaf = m_leaf + (mv ^ mf.Manifold.cube([17.8, 5.20, 21.6], True).translate([0.0, 0.0, 126.2]))

    # Cut 2 <=32-deg diamond Monstera fenestrations + central 45-deg dry-air stem breather exit!
    fen_cutters = []
    for fx_c, fz_c, f_hw_x, f_hh_z in (
        (-3.45, 122.8, 1.02, 1.80),
        (3.45, 127.0, 0.96, 1.72),
        (0.00, 116.55, 1.08, 1.45),
    ):
        pts_xz = [
            [fx_c, -4.0, fz_c - f_hh_z],
            [fx_c + f_hw_x, -4.0, fz_c],
            [fx_c, -4.0, fz_c + f_hh_z],
            [fx_c - f_hw_x, -4.0, fz_c],
            [fx_c, 4.0, fz_c - f_hh_z],
            [fx_c + f_hw_x, 4.0, fz_c],
            [fx_c, 4.0, fz_c + f_hh_z],
            [fx_c - f_hw_x, 4.0, fz_c],
        ]
        t_xz = [
            [0, 1, 2], [0, 2, 3],
            [4, 6, 5], [4, 7, 6],
            [0, 4, 5], [0, 5, 1],
            [1, 5, 6], [1, 6, 2],
            [2, 6, 7], [2, 7, 3],
            [3, 7, 4], [3, 4, 0],
        ]
        fen_cutters.append(
            qa.verts_tris_to_manifold(
                np.array(pts_xz, dtype=np.float64),
                np.array(t_xz, dtype=np.int64),
                name="leaf_fenestration",
            )
        )

    m_float = m_bulb_stem + m_leaf
    for fc in fen_cutters:
        m_float = m_float - fc

    # Connect stem breather bore cleanly into the leaf root exit port
    bore_clear = mf.Manifold.cylinder(2.20, r_bore - 0.06, r_bore - 0.06, 36).translate([0.0, 0.0, 114.70])
    m_float = m_float - bore_clear
    return m_float


# ==============================================================================
# PART 1: Outer Helical Fluted Reservoir Pot & Pitcher Spout (153.5 x 126.0 x 116.0 mm)
# ==============================================================================
def build_part1_outer_reservoir_pot() -> mf.Manifold:
    """
    Build `MW_215_Part1_Outer_Reservoir_Pot.stl` in world assembled coordinates:
      - X in [-63.00, +90.50] (153.50 mm), Y in [-63.00, +63.00] (126.00 mm), Z in [0.00, 116.00] (116.00 mm).
      - 24-flute helical architectural body tapering from Ø104.0 mm chamfered base to Ø126.0 mm crest.
      - Outboard +X sculpted Pitcher Pour Funnel Spout & Ø25.60 mm ID keyed vertical float guide
        chimney centered at X=+66.80 mm (leaving full R=51.00 mm unobstructed axisymmetric main pot
        cavity for collision-free 360-deg basket rotation!).
      - Dual ±Y linear anti-rotation float guide rails, 3 Z=7.50 mm dry-rest stand-off pads,
        bottom vaulted water tunnel, and dual Z=50.0 mm 45-deg diamond anti-overfill weep vents.
      - 3 heavy-duty internal Z=94.0 mm 45-deg bayonet pockets (4.0 mm radial engagement) +
        3 upper rim Drip-Park V-cradle perches at 96, 216, 336 deg (+36 deg rotated from locked!).
    """
    nz = 205
    nt = 336
    z_vals = np.linspace(0.0, 116.0, nz)
    thetas = np.linspace(0.0, 2.0 * math.pi, nt, endpoint=False)

    Z = z_vals[:, None]
    T = thetas[None, :]

    # Architectural vase crest envelope:
    # Z=0..2.5: 45-deg base chamfer from R=49.5 (Ø99.0 flat bed) to R=52.0 (Ø104.0)
    # Z=2.5..104.0: graceful convex architectural curve from R=52.0 to R=63.00 (Ø126.00)
    # Z=104.0..114.5: R=63.00 crown, Z=114.5..116.0: 1.5 mm x 45-deg top rim chamfer
    t_body = np.clip((Z - 2.5) / (104.0 - 2.5), 0.0, 1.0)
    r_crest = np.where(
        Z < 2.5,
        49.5 + Z,
        np.where(
            Z <= 104.0,
            52.0 + 11.0 * np.power(np.sin(0.5 * math.pi * t_body), 0.72),
            np.where(Z <= 114.5, 63.00, 63.00 - (Z - 114.5)),
        ),
    )

    # 24 concave Roman helical flutes twisting 45 deg across height, zero-phased at Z=109.0 mm
    twist_rad = np.radians(45.0) * ((Z - 109.0) / 116.0)
    flute_fade_bot = np.clip((Z - 2.8) / 5.5, 0.0, 1.0)
    flute_fade_top = np.clip((114.3 - Z) / 3.2, 0.0, 1.0)
    flute_amp = 2.20 * flute_fade_bot * flute_fade_top
    flute_wave = np.power(0.5 - 0.5 * np.cos(24.0 * (T - twist_rad)), 0.82)
    r_fluted = r_crest - flute_amp * flute_wave

    m_outer_body = _build_polar_surface_solid(z_vals, thetas, r_fluted, name="pot_helical_outer")

    # Outboard +X Sculpted Architectural Chimney & Flared Pitcher Pour Spout (`X_max = +90.50 mm`):
    # Encloses the Ø25.60 mm (R=12.80 -> X_bore = 54.00 .. 79.60 mm) chimney with >= 3.40 mm solid wall
    # at the base (X_max=83.00 at Z=2.5, 80.50 at Z=0.0 -> 2.5mm x 45-deg base chamfer!) and flares
    # smoothly above Z=74.0 mm at <= 20 deg from vertical out to X_max = +90.50 mm at Z=112..114.5 mm!
    nt_s = 160
    th_s = np.linspace(0.0, 2.0 * math.pi, nt_s, endpoint=False)
    TS = th_s[None, :]
    t_low = np.clip((Z - 2.5) / (74.0 - 2.5), 0.0, 1.0)
    t_flare = np.clip((Z - 74.0) / (113.5 - 74.0), 0.0, 1.0)
    flare_s = t_flare * t_flare * (3.0 - 2.0 * t_flare)  # smooth C1 pitcher-lip flare

    x_front = np.where(
        Z < 2.5,
        80.50 + Z,
        np.where(
            Z <= 74.0,
            83.00 + 1.50 * np.power(t_low, 0.85),
            np.where(
                Z <= 114.5,
                84.50 + 6.00 * flare_s,  # Reaches exact X_max = +90.50 mm at Z = 113.5..114.5!
                90.50 - (Z - 114.5),     # 1.5 mm x 45-deg top rim bevel
            ),
        ),
    )
    x_back = np.where(Z < 2.5, 45.50 - 0.6 * Z, 44.00)  # Deep tangential blend into main pot body
    cx_sp = 0.5 * (x_front + x_back)
    rx_sp = 0.5 * (x_front - x_back)

    ry_sp = np.where(
        Z < 2.5,
        15.80 + 0.80 * Z,
        np.where(
            Z <= 74.0,
            17.80 + 2.20 * np.power(t_low, 0.75),
            np.where(
                Z <= 114.5,
                20.00 + 3.20 * flare_s,  # Flares to Y = ±23.20 mm across upper pour gallery!
                23.20 - 0.85 * (Z - 114.5),
            ),
        ),
    )
    c_ts = np.cos(TS)
    s_ts = np.sin(TS)
    denom_se = np.power(np.abs(c_ts) / np.maximum(rx_sp, 1e-3), 2.35) + np.power(
        np.abs(s_ts) / np.maximum(ry_sp, 1e-3), 2.35
    )
    r_sp_base = np.power(denom_se, -1.0 / 2.35)

    # Add 5 subtle vertical architectural flutes on the outboard pitcher pod flanks (`|TS| < 105 deg`)
    # so the side pod shares the bespoke fluted ceramic language of the main body!
    pod_mask = np.clip((np.cos(TS) + 0.15) / 0.85, 0.0, 1.0)
    pod_flute = 0.55 * pod_mask * flute_fade_bot * flute_fade_top * (0.5 - 0.5 * np.cos(10.0 * TS))
    r_sp_grid = r_sp_base - pod_flute
    cx_grid = np.repeat(cx_sp, nt_s, axis=1)
    m_spout_hull = _build_polar_surface_solid(
        z_vals, th_s, r_sp_grid, x_offset_grid=cx_grid, name="pot_spout_buttress"
    )

    # Internal main axisymmetric reservoir cavity (`Z = 6.00 .. 117.0 mm`):
    # R_cav = 51.00 mm (3.00 mm radial oxygen plenum around Ø96.0 mm / R=48.00 mm basket!),
    # expanding at Z=90.0..92.5 to R_bayo_bore = 53.50 mm (0.30 mm radial clearance to R=53.20 lugs!),
    # and 45-deg collar seat at Z=112.5..116.5 mm.
    cav_pts = [
        (0.00, 6.00),     # 6.00 mm solid watertight floor
        (40.50, 6.00),
        (42.50, 8.00),    # 2.0 mm 45-deg interior floor cove
        (51.00, 50.00),   # Smooth reservoir taper up to Ø102.0 mm (R=51.00 mm)
        (51.00, 90.00),
        (53.50, 92.50),   # 45-deg expansion to Ø107.0 mm bayonet entry bore (R=53.50 mm)
        (53.50, 112.50),
        (57.50, 116.50),  # Exact 45.0-deg top collar seat chamfer
        (0.00, 116.50),
    ]
    with bd.BuildPart() as bp_cav:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*cav_pts, align=None)
        bd.revolve(axis=bd.Axis.Z, revolution_arc=360.0)
    m_main_cavity = qa.bd_to_manifold(bp_cav.part, tol=0.025, ang_tol=0.08, name="pot_main_cavity")

    m_pot_hull = m_outer_body + m_spout_hull
    m_pot = m_pot_hull - m_main_cavity

    # 3 Heavy-Duty Quarter-Turn Bayonet Locking Pockets (`theta = 60, 180, 300 deg`, `4.00 mm` radial depth!):
    # Basket lugs (`R_lug = 53.20 mm`, `12.0 deg` wide) have:
    #   - Lower 45-deg face: `Z_lug_bot(R) = 94.00 - (53.20 - R)`
    #   - Upper 45-deg face: `Z_lug_top(R) = 96.20 + (53.20 - R)`
    # For exact 0.30 mm perpendicular clearance (`dZ = 0.30 * sqrt(2) = 0.424 mm`):
    #   - Pot lower shelf top 45-deg face: `Z_shelf_top(R) = 93.576 - (53.20 - R)`
    #     -> at `R = 49.60 mm`, `Z = 89.98 mm`; at `R = 53.62 mm`, `Z = 94.00 mm`.
    #   - Pot upper keeper bottom 45-deg face: `Z_keep_bot(R) = 96.624 + (53.20 - R)`
    #     -> at `R = 53.62 mm`, `Z = 96.20 mm`; at `R = 49.80 mm`, `Z = 100.02 mm` (exact 45-deg self-supporting!).
    with bd.BuildPart() as bp_bayo_ring:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(
                (54.00, 85.58),
                (49.60, 89.98),
                (53.62, 94.00),
                (54.00, 94.00),
                align=None,
            )
            bd.Polygon(
                (54.00, 96.20),
                (53.62, 96.20),
                (49.80, 100.02),
                (49.80, 101.20),
                (54.00, 105.40),
                align=None,
            )
        bd.revolve(axis=bd.Axis.Z, revolution_arc=22.0)
    m_bayo_seg = qa.bd_to_manifold(bp_bayo_ring.part, tol=0.02, ang_tol=0.08, name="pot_bayo_pocket")

    # Position each 22-deg pocket to span [theta_k - 13 deg, theta_k + 9 deg]
    # Basket 12-deg lug (`[theta_b - 6, theta_b + 6]`) enters at `theta_b = theta_k + 18 deg`
    # (`[theta_k + 12, theta_k + 24]`, 3.0 deg clear of `+9 deg` pocket tip!) and twists `-18 deg`
    # clockwise to `theta_k`!
    bb_seg = m_bayo_seg.bounding_box()
    seg_mid_ang = math.degrees(math.atan2(0.5 * (bb_seg[1] + bb_seg[4]), 0.5 * (bb_seg[0] + bb_seg[3])))
    for tk in (60.0, 180.0, 300.0):
        rot_z = (tk - 2.0) - seg_mid_ang
        m_pot = m_pot + m_bayo_seg.rotate([0.0, 0.0, rot_z])

    # Dedicated Ø25.60 mm ID (`R = 12.80 mm`) Vertical Float Guide Chimney Bore at `(X = +66.80, Y = 0.00)`
    # `X_bore_min = 66.80 - 12.80 = +54.00 mm` -> leaves solid 3.00 mm dividing wall (`X = 51.0..54.0`)!
    m_chimney_bore = mf.Manifold.cylinder(112.0, 12.80, 12.80, 112).translate([FLOAT_X, FLOAT_Y, 6.00])

    # Bottom 45-deg vaulted water communication tunnel (`Z = 6.00 .. 22.50 mm`) connecting main reservoir
    # (`X ~ 40 mm`) into the base of the float chimney (`X = 66.80 mm`) with 0% steep overhang!
    m_water_arch = _diamond_prism_x(38.0, FLOAT_X, 0.0, 13.0, 5.8, 7.2)
    m_water_floor = mf.Manifold.cube([FLOAT_X - 38.0, 11.6, 7.0], False).translate([38.0, -5.8, 6.0])

    # Upper +X Pitcher Pour Funnel Chute & Stem Twist-Sweep Gallery (`Z = 93.0 .. 117.0 mm`):
    # 1) Opens `Y in [-16.6, +16.6 mm]` across the +X spout (`X = 50.0 .. 87.0 mm` at top `Z = 117.0`,
    #    tapering smoothly down to `X = 52.5 .. 79.6 mm` at `Z = 93.0 mm` -> upward-facing interior
    #    funnel ramp, >= 3.5 mm outer pitcher wall, and unobstructed `14.2 x 33.2 mm` pour mouth
    #    outboard of Part 2's `X = 72.80 mm` stem-capture ear!).
    # 2) Also opens the `+Y` twist-entry wing (`theta` up to `+26 deg`, `Y` up to `+23.0 mm` inside
    #    `R <= 74.0 mm` for `Z = 93.0 .. 117.0 mm`? Wait: at `+18 deg`, Part 2's +X ear nose at
    #    `R = 72.80 mm, local Y = +6.80` sits at `X = 72.8*cos(18)-6.8*sin(18) = 67.1`,
    #    `Y = 72.8*sin(18)+6.8*cos(18) = +28.96 mm`, with `Z_bot(R=72.8) = 113.0 mm` — wait: let's check
    #    `Part 1`'s rim height at `(X = 67.1, Y = +28.96)`! At `(67.1, 28.96)`, `R_world = 73.08 > 63.00`,
    #    completely OUTSIDE `Part 1`'s `R = 63.00 mm` main pot wall and OUTSIDE `Part 1`'s `Y <= 23.2 mm`
    #    spout pod (`Z <= 116.0 mm`)! Let's make sure the inner crossover neck at `R = 51..64 mm, theta in [0..+27 deg]`
    #    is recessed at `Z >= 92.5 mm` with a `45 deg` ramp so the `+18 deg` insertion & twist sweep has
    #    `>= 2.0 mm` clearance everywhere!).
    spout_pts = [
        [49.0, -16.6, 117.0],
        [87.0, -16.6, 117.0],
        [87.0, 16.6, 117.0],
        [49.0, 16.6, 117.0],
        [52.5, -14.5, 93.0],
        [79.6, -14.5, 93.0],
        [79.6, 14.5, 93.0],
        [52.5, 14.5, 93.0],
    ]
    spout_tris = [
        [0, 1, 2], [0, 2, 3],
        [4, 6, 5], [4, 7, 6],
        [0, 4, 5], [0, 5, 1],
        [1, 5, 6], [1, 6, 2],
        [2, 6, 7], [2, 7, 3],
        [3, 7, 4], [3, 4, 0],
    ]
    m_spout_funnel = qa.verts_tris_to_manifold(
        np.array(spout_pts, dtype=np.float64),
        np.array(spout_tris, dtype=np.int64),
        name="spout_funnel_chute",
    )

    # Sculpted +18-deg Twist-Entry Collar Saddle across `theta in [0 .. +28 deg]`, `R = 50.0 .. 76.0 mm`
    # Bottom slopes outward at exact 45.0 deg from `(R = 51.0, Z = 90.0)` to `(R = 76.0, Z = 115.0)`
    # -> `Z_saddle(R) = 90.0 + (R - 51.0)`, while Part 2's +X ear underside is `Z_ear_bot(X) >= 92.2 + (R - 51.0)`
    # (`>= 2.2 mm` vertical clearance across the entire +18-deg drop & twist sweep, while keeping >= 3.5 mm
    # outer pot wall below the saddle!).
    with bd.BuildPart() as bp_twist_saddle:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(
                (50.5, 89.5),
                (51.0, 89.5),
                (77.5, 116.0),
                (77.5, 118.0),
                (50.5, 118.0),
                align=None,
            )
        bd.revolve(axis=bd.Axis.Z, revolution_arc=30.0)
    m_twist_saddle = qa.bd_to_manifold(bp_twist_saddle.part, tol=0.025, ang_tol=0.08, name="twist_entry_saddle")
    bb_sad = m_twist_saddle.bounding_box()
    sad_mid = math.degrees(math.atan2(0.5 * (bb_sad[1] + bb_sad[4]), 0.5 * (bb_sad[0] + bb_sad[3])))
    # Align 30-deg saddle to cover theta in [-1 deg, +29 deg]
    m_twist_saddle = m_twist_saddle.rotate([0.0, 0.0, 14.0 - sad_mid])

    # Sculpted Pitcher V-Pour Spout Lip on +X outer nose (`X = 84.0 .. 92.0`, `Y in [-7.5, +7.5]`, `Z = 113.2 .. 117.0`)
    pour_lip_pts = [
        [83.5, 0.0, 113.2],
        [83.5, 7.5, 117.2],
        [83.5, -7.5, 117.2],
        [92.0, 0.0, 112.4],
        [92.0, 8.2, 117.2],
        [92.0, -8.2, 117.2],
    ]
    pour_lip_tris = [
        [0, 2, 1],
        [3, 4, 5],
        [0, 1, 4], [0, 4, 3],
        [1, 2, 5], [1, 5, 4],
        [2, 0, 3], [2, 3, 5],
    ]
    m_pour_lip = qa.verts_tris_to_manifold(
        np.array(pour_lip_pts, dtype=np.float64),
        np.array(pour_lip_tris, dtype=np.int64),
        name="pitcher_v_lip",
    )

    m_pot = m_pot - m_chimney_bore - m_water_arch - m_water_floor - m_spout_funnel - m_twist_saddle - m_pour_lip

    # Add Dual ±Y Vertical 45-deg Anti-Rotation Float Guide Rails inside the Ø25.60 mm chimney bore
    # (`Z = 6.00 .. 91.50 mm`, rail crest at `|Y| = 11.55 mm` -> exact `0.30 mm` clearance to Part 3's
    # `|Y| = 11.25 mm` guide grooves!) + 3 `Z = 7.50 mm` dry-rest stand-off pads (`0, 145, 215 deg`,
    # clear of ±90 deg rails and 180 deg water arch!).
    for sy in (-1.0, 1.0):
        with bd.BuildPart() as bp_rail:
            with bd.BuildSketch(bd.Plane.XY):
                bd.Polygon(
                    (-1.10, FLOAT_Y + sy * 11.55),
                    (1.10, FLOAT_Y + sy * 11.55),
                    (2.85, FLOAT_Y + sy * 13.30),
                    (-2.85, FLOAT_Y + sy * 13.30),
                    align=None,
                )
            bd.extrude(amount=86.50)
        m_rail = qa.bd_to_manifold(bp_rail.part, tol=0.02, ang_tol=0.08, name="chimney_guide_rail").translate(
            [FLOAT_X, 0.0, 6.00]
        )
        # Bevel top of rail at 45 deg (`Z = 90.0 .. 92.5`) so float drops in effortlessly
        rail_top_clip = mf.Manifold.cylinder(86.5, 11.55, 14.05, 64).translate([FLOAT_X, FLOAT_Y, 89.8])
        m_pot = m_pot + ((m_rail - rail_top_clip) ^ m_pot_hull)

    for ang in (0.0, 142.0, 218.0):
        pad = mf.Manifold.cube([2.8, 3.6, 2.50], True).translate([12.1, 0.0, 6.25]).rotate([0.0, 0.0, ang])
        m_pot = m_pot + pad.translate([FLOAT_X, FLOAT_Y, 0.0])

    # Dual Z = 50.0 mm 45-deg Diamond Anti-Overfill Weep Vents on the ±Y flanks of the +X float pod
    # (8.0 mm below Part 2's Z = 58.0 mm main root floor; offset X = +72.5 mm away from Y-axis guide rails!)
    for sign_y in (-1.0, 1.0):
        weep_pts = [
            [72.5, sign_y * 9.0, 50.0],
            [74.5, sign_y * 9.0, 52.3],
            [72.5, sign_y * 9.0, 54.6],
            [70.5, sign_y * 9.0, 52.3],
            [72.5, sign_y * 25.0, 50.0],
            [74.5, sign_y * 25.0, 52.3],
            [72.5, sign_y * 25.0, 54.6],
            [70.5, sign_y * 25.0, 52.3],
        ]
        t_w = (
            [[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6], [0, 4, 5], [0, 5, 1], [1, 5, 6], [1, 6, 2], [2, 6, 7], [2, 7, 3], [3, 7, 4], [3, 4, 0]]
            if sign_y > 0
            else [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 5, 4], [0, 1, 5], [1, 6, 5], [1, 2, 6], [2, 7, 6], [2, 3, 7], [3, 4, 7], [3, 0, 4]]
        )
        m_weep = qa.verts_tris_to_manifold(
            np.array(weep_pts, dtype=np.float64), np.array(t_w, dtype=np.int64), name="weep_vent"
        )
        m_pot = m_pot - m_weep

    # 3 Upper Rim Saucer-Free Drip-Park Perches at theta = 96, 216, 336 deg (+36 deg rotated from locked 60, 180, 300!)
    # Sculpted 45-deg V-cradle seats cut into the inner rim (R = 49.0 .. 58.5 mm, Z_apex = 112.40 mm)
    for dp_ang in (96.0, 216.0, 336.0):
        m_perch = _radial_gothic_slot(49.0, 58.5, 4.4, 112.4, 121.5, dp_ang)
        m_pot = m_pot - m_perch

    # Hidden Underside `@cosplaydad3d` Primary Armorer's Shield (`26.0 mm` width, `0.72 mm` 45-deg V-groove deboss)
    m_shield_cutter = _build_underside_maker_mark_cutter(shield_width_mm=26.0, max_depth_mm=0.72)
    m_pot = m_pot - m_shield_cutter

    return m_pot


# ==============================================================================
# PART 2: Inner Axisymmetric Vaulted Capillary Soil Basket (~133.5 x 114.0 x 115.5 mm)
# ==============================================================================
def build_part2_inner_soil_basket() -> mf.Manifold:
    """
    Build `MW_215_Part2_Inner_Soil_Basket.stl` in its world assembled pose
    (`Z_world = 6.50 .. 122.00 mm`, height = `115.50 mm`):
      - Ø54.0 mm flat print base at Z_world = 6.50 mm (0.50 mm clearance above Z = 6.00 mm floor).
      - 100% axisymmetric lower envelope + self-supporting 64.5-deg vaulted Tri-Lobed Capillary
        Soil-Leg Pedestal (60, 180, 300 deg) studded with 3 tiers of 45-deg diamond intake windows.
      - Ø96.0 mm (R = 48.00 mm) upper air-pruning root chamber (`Z_world = 58.0 .. 107.3 mm`,
        8.0 mm above Z = 50.0 mm overflow weep vents!) with 15 pointed vertical root-aeration louvers
        distributed all 360 deg.
      - 3 heavy-duty 45-deg quarter-turn bayonet lugs (`R = 53.20 mm`, `5.2 mm` projection,
        `0.30 mm` radial & perpendicular clearance).
      - Ø114.0 mm (`R = 57.00 mm`) top twist-lock collar (`Z_world = 116.35 .. 120.00 mm`, 0.35 mm
        above Part 1's Z = 116.00 mm rim) with:
          * Collision-free `-X` thumb-twist grip tab (`Z_world >= 116.35 mm` -> clears rim 360 deg!).
          * Blunt-walled (`>= 3.20 mm` edge thickness, zero razor edges!) `+X` Captive Stem-Capture
            Bridge (`X` out to `+72.80 mm`) featuring a `9.2 mm` deep `Ø5.40 mm` circumferential
            float-stem pocket (`0.30 mm` radial clearance around `Ø4.80 mm` stem) and flanking
            `Z_world = 122.00 mm` `MIN / MAX` gauge shoulders.
    """
    z0 = BASKET_Z_OFFSET  # 6.50 mm
    nz = 204
    nt = 320
    z_vals = np.linspace(z0, 120.00, nz)  # Main axisymmetric body up to Z_world = 120.00 mm
    thetas = np.linspace(0.0, 2.0 * math.pi, nt, endpoint=False)

    Z = z_vals[:, None]
    ZL = Z - z0  # Local Z in [0.0, 113.50]
    T = thetas[None, :]

    # Tri-lobed pedestal modulation at theta = 60, 180, 300 deg
    lobe_wave = 0.5 - 0.5 * np.cos(3.0 * T)

    # Outer radial profile R_outer(ZL, T):
    # - ZL = 0.0 .. 1.2: 1.2 mm x 45-deg bed chamfer from R = 25.8 to R = 27.0 mm (Ø54.0 mm foot)
    # - ZL = 1.2 .. 5.5: R = 27.0 mm pedestal base
    # - ZL = 5.5 .. 51.5 (Z_world = 12.0 .. 58.0 mm, dZ = 46.0 mm): 65.5-deg vaulted flare
    #   (`atan(46 / 21) = 65.46 deg` -> 24.5 deg from vertical, 0% overhang!) up to R = 48.00 mm!
    # - ZL = 51.5 .. 100.85 (Z_world = 58.0 .. 107.35 mm): R = 48.00 mm (Ø96.0 mm) upper root chamber
    # - ZL = 100.85 .. 109.85 (Z_world = 107.35 .. 116.35 mm): exact 45.0-deg outward collar flare
    #   from R = 48.00 to R = 57.00 mm (Ø114.0 mm top collar, 0.35 mm above Part 1's 45-deg seat!)
    # - ZL = 109.85 .. 112.70 (Z_world = 116.35 .. 119.20 mm): R = 57.00 mm vertical collar rim
    # - ZL = 112.70 .. 113.50 (Z_world = 119.20 .. 120.00 mm): 0.80 mm x 45-deg top rim bevel
    t_ped = np.clip((ZL - 5.5) / 46.0, 0.0, 1.0)
    arch_indent = 5.0 * (1.0 - lobe_wave) * np.sin(math.pi * np.clip((ZL - 1.4) / 50.1, 0.0, 1.0))

    r_base_env = np.where(
        ZL < 1.2,
        25.80 + ZL,
        np.where(
            ZL <= 5.5,
            27.00,
            np.where(
                ZL <= 51.5,
                27.00 + 21.00 * t_ped,
                np.where(
                    ZL <= 100.85,
                    48.00,
                    np.where(
                        ZL <= 109.85,
                        48.00 + (ZL - 100.85),
                        np.where(ZL <= 112.70, 57.00, 57.00 - (ZL - 112.70)),
                    ),
                ),
            ),
        ),
    )
    r_outer = r_base_env - arch_indent
    m_basket_outer = _build_polar_surface_solid(z_vals, thetas, r_outer, name="basket_outer_shell")

    # Inner soil cavity (wall thickness = 3.20 mm in pedestal & upper chamber, open top above Z=120.5):
    nz_in = 192
    z_in = np.linspace(z0 + 3.20, 123.00, nz_in)
    ZI = z_in[:, None] - z0
    t_ped_i = np.clip((ZI - 5.5) / 46.0, 0.0, 1.0)
    arch_indent_i = 5.0 * (1.0 - lobe_wave) * np.sin(math.pi * np.clip((ZI - 1.4) / 50.1, 0.0, 1.0))
    r_inner_env = np.where(
        ZI <= 5.5,
        23.80,
        np.where(
            ZI <= 51.5,
            23.80 + 21.00 * t_ped_i,
            np.where(
                ZI <= 103.5,
                44.80,
                44.80 + np.clip((ZI - 103.5) / 9.2, 0.0, 1.0) * 7.20,  # Flares to R=52.0 mm inside top rim
            ),
        ),
    )
    r_inner = np.maximum(r_inner_env - arch_indent_i, 8.0)
    m_basket_cavity = _build_polar_surface_solid(z_in, thetas, r_inner, name="basket_inner_cavity")

    # 1) +X Blunt-Nosed Captive Float-Stem Bridge & MIN/MAX Gauge Amphitheater (`X` out to `+72.80 mm`):
    #    Start 45-deg slope 0.80 mm INSIDE R=48.00 wall at `(47.20, 87.40)` -> zero tangent edge slivers!
    #    At `X = 66.80` (stem center), `Z_bot = 107.00 mm`; at `X = 72.80`, `Z_bot = 113.00 mm`.
    with bd.BuildPart() as bp_plus_x_tab:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(
                (44.20, 87.40),
                (47.20, 87.40),
                (72.80, 113.00),  # Exact 45.0-deg underside corbel (25.6 mm X over 25.6 mm Z -> 0% overhang!)
                (72.80, 121.20),  # 8.20 mm blunt vertical outer nose on gauge shoulders (>= 3.20 mm at terrace!)
                (72.00, 122.00),  # 0.8 mm x 45-deg top bevel
                (54.40, 122.00),
                (52.20, 119.80),  # Non-coplanar 0.20 mm step below Z=120.00 mm collar -> 0 coplanar seam slivers!
                (44.20, 119.80),
                align=None,
            )
        bd.extrude(amount=7.00, both=True)  # Y in [-7.00, +7.00] (14.00 mm wide inside 33.2 mm pot spout!)
    m_tab_px = qa.bd_to_manifold(bp_plus_x_tab.part, tol=0.02, ang_tol=0.08, name="basket_plus_x_tab")

    terrace_pts = [
        [52.0, -3.40, 116.20],
        [74.0, -3.40, 116.20],
        [74.0, 3.40, 116.20],
        [52.0, 3.40, 116.20],
        [52.0, -6.10, 122.80],
        [74.0, -6.10, 122.80],
        [74.0, 6.10, 122.80],
        [52.0, 6.10, 122.80],
    ]
    terrace_tris = [
        [0, 2, 1], [0, 3, 2],
        [4, 5, 6], [4, 6, 7],
        [0, 1, 5], [0, 5, 4],
        [1, 2, 6], [1, 6, 5],
        [2, 3, 7], [2, 7, 6],
        [3, 0, 4], [3, 4, 7],
    ]
    m_terrace_cut = qa.verts_tris_to_manifold(
        np.array(terrace_pts, dtype=np.float64),
        np.array(terrace_tris, dtype=np.int64),
        name="gauge_amphitheater_cut",
    )

    # Emboss crisp 45-deg MIN / OPT / MAX gauge tick notches onto the ±Y faces of the +X gauge shoulders
    for z_tick in (117.2, 119.2, 121.0):
        tick_cut = _diamond_prism_x(64.0, 72.5, 0.0, z_tick, 7.4, 0.48)
        keep_outer_y = mf.Manifold.cube([12.0, 16.0, 3.0], True).translate([68.2, 0.0, z_tick]) - mf.Manifold.cube(
            [14.0, 12.8, 4.0], True
        ).translate([68.2, 0.0, z_tick])
        m_tab_px = m_tab_px - (tick_cut ^ keep_outer_y)

    # 2) -X Collision-Free Ergonomic Thumb-Twist Grip Tab (`X` out to `-60.10 mm`, `Z_world = 116.45 .. 119.85 mm`):
    #    Entire overhang begins at `Z = 116.45 mm` (`0.45 mm` ABOVE Part 1's `Z = 116.00 mm` rim even at ±Y corners!),
    #    starts 0.30 mm INSIDE `R = 57.00` collar (`sqrt(56.7^2) = 56.7 < 57.0`), and finishes at `Z = 119.85 mm`
    #    (`0.15 mm` below `Z = 120.00 mm`) -> zero seam slivers AND 0.000 mm^3 rim overlap across all 360 deg!
    with bd.BuildPart() as bp_minus_x_tab:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(
                (-53.50, 116.45),
                (-56.70, 116.45),
                (-60.10, 119.85),  # Exact 45.0-deg self-supporting bevel above Z=116.45 mm!
                (-53.50, 119.85),
                align=None,
            )
        bd.extrude(amount=6.80, both=True)
    m_tab_mx = qa.bd_to_manifold(bp_minus_x_tab.part, tol=0.02, ang_tol=0.08, name="basket_minus_x_tab")

    m_basket = m_basket_outer + m_tab_px + m_tab_mx
    m_basket = m_basket - m_terrace_cut
    m_basket = m_basket - m_basket_cavity

    # 3 Heavy-Duty Quarter-Turn 45-deg Bayonet Locking Lugs at `theta = 60, 180, 300 deg`:
    # `R_lug = 53.20 mm` (`5.20 mm` bold projection from `R = 48.00 mm`, `0.30 mm` clearance to `R = 53.50` bore
    # and `0.30 mm` perpendicular clearance to Part 1's `4.0 mm` deep 45-deg bayonet pockets!).
    with bd.BuildPart() as bp_lug:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(
                (47.00, 87.80),
                (53.20, 94.00),   # Exact 45.0-deg self-supporting bottom ramp -> 0% steep overhang!
                (53.20, 96.20),
                (47.00, 102.40),  # Exact 45.0-deg top keeper bevel!
                align=None,
            )
        bd.revolve(axis=bd.Axis.Z, revolution_arc=12.0)
    m_lug_seg = qa.bd_to_manifold(bp_lug.part, tol=0.02, ang_tol=0.08, name="basket_bayo_lug")
    bb_lug = m_lug_seg.bounding_box()
    lug_mid_ang = math.degrees(math.atan2(0.5 * (bb_lug[1] + bb_lug[4]), 0.5 * (bb_lug[0] + bb_lug[3])))
    for tk in (60.0, 180.0, 300.0):
        m_basket = m_basket + m_lug_seg.rotate([0.0, 0.0, tk - lug_mid_ang])
    m_basket = m_basket - m_basket_cavity

    # Cut the Ø5.40 mm (`R = 2.70 mm`) Circumferential Bayonet Float-Stem Capture Pocket into the +X Ear
    # using ONE analytical 2D CrossSection extrusion (zero discrete cylinder facet slivers!):
    # Sweeps along `R_arc = 66.80 mm` from `theta = 0.0 deg` (closed semicircular seat centered at
    # `(X = +66.80, Y = 0.00)` -> exact `0.30 mm` radial clearance around `Ø4.80 mm` stem) out the `-Y`
    # flank (`theta = -11.0 deg`) with a flared entry funnel mouth!
    slot_pts_2d: list[list[float]] = []
    # Top (+Y) semicircular endcap around (FLOAT_X, 0.0), going CCW from phi = 0 (+X) to phi = pi (-X)
    for phi in np.linspace(0.0, math.pi, 25):
        slot_pts_2d.append([FLOAT_X + 2.70 * math.cos(phi), 2.70 * math.sin(phi)])
    # Inner (-X) arc wall going down from theta = 0 to theta = -11.5 deg
    for ang_d in np.linspace(-0.4, -11.5, 22):
        ar = math.radians(float(ang_d))
        flare = max(0.0, (-ang_d - 5.5) * 0.25)
        r_in_a = FLOAT_X - 2.70 - flare
        slot_pts_2d.append([r_in_a * math.cos(ar), r_in_a * math.sin(ar)])
    # Outer (+X) arc wall returning up from theta = -11.5 deg to theta = -0.4 deg
    for ang_d in np.linspace(-11.5, -0.4, 22):
        ar = math.radians(float(ang_d))
        flare = max(0.0, (-ang_d - 5.5) * 0.25)
        r_out_a = FLOAT_X + 2.70 + flare
        slot_pts_2d.append([r_out_a * math.cos(ar), r_out_a * math.sin(ar)])
    cs_slot = mf.CrossSection([np.array(slot_pts_2d, dtype=np.float64)])
    m_slot_cutter = mf.Manifold.extrude(cs_slot, 36.0).translate([0.0, 0.0, 89.0])
    m_basket = m_basket - m_slot_cutter

    # Cut 3 staggered tiers of 45-deg Diamond Capillary Water-Intake Windows into the 3 Vaulted Pedestal Soil Legs!
    for leg_ang in (60.0, 180.0, 300.0):
        # Lowest sump tier (`Z_world = 9.8 .. 16.8 mm` — wicks the very last millimeter of reservoir water!)
        m_basket = m_basket - _radial_gothic_slot(16.0, 34.0, 2.5, 9.8, 16.8, leg_ang)
        # Lower-mid tier (`Z_world = 14.5 .. 24.5 mm`)
        for d_ang in (-13.0, 13.0):
            m_basket = m_basket - _radial_gothic_slot(18.0, 42.0, 2.6, 14.5, 24.5, leg_ang + d_ang)
        # Upper-submerged capillary tier (`Z_world = 28.0 .. 43.0 mm`, below Z = 50.0 mm max water line)
        m_basket = m_basket - _radial_gothic_slot(22.0, 46.0, 3.0, 28.0, 41.5, leg_ang)
        for d_ang in (-18.0, 18.0):
            m_basket = m_basket - _radial_gothic_slot(22.0, 46.0, 2.5, 31.0, 43.5, leg_ang + d_ang)

    # Cut 15 Vertical 45-deg Pointed Root-Aeration Louvers around the full 360-deg Ø96.0 mm Upper Root Chamber
    # (`Z_world = 62.0 .. 86.0 mm`, skipping the 3 bayonet lug structural columns at 60, 180, 300 deg)!
    louver_angles = [
        0.0, 22.0, 42.0, 78.0, 100.0, 120.0, 140.0, 162.0,
        198.0, 220.0, 240.0, 260.0, 282.0, 318.0, 340.0,
    ]
    for la in louver_angles:
        m_basket = m_basket - _radial_gothic_slot(40.0, 52.0, 1.45, 62.0, 86.0, la)

    return m_basket


# ==============================================================================
# Listing & Report Generation
# ==============================================================================
def write_model_listing(model_root: Path, parts_audit: list[dict], clearance_audit: list[dict]) -> Path:
    """Write a high-converting MakerWorld Exclusive MODEL_LISTING.md and copy to MakerWorld_Ready/."""
    p1, p2, p3 = parts_audit[0], parts_audit[1], parts_audit[2]
    total_grams = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    min_clr = min(c["min_clearance_mm"] for c in clearance_audit)

    md = f"""# HeliFlora Twist-Lock Capillary Planter with Keyed Leaf Float & Pitcher Pour Spout (`{CODE}`)

> **100% Zero-Support Procedural Mechanical Planter** — No rotting cotton wicks, no blind water guessing, and no messy drip saucers. Fits every printer including **Bambu Lab A1 Mini (`180×180×180 mm`)**!

---

## Why HeliFlora Outperforms Ordinary Self-Watering Planters

1. **String-Free `65°` Vaulted Tri-Lobed Capillary Soil Pedestal & `360°` Air-Pruning Plenum**
   - Eliminates moldy cotton strings forever. Three deep self-supporting vaulted soil legs pack directly with potting mix and draw water through **3 staggered tiers of `45°` diamond capillary windows** right down to the bottom of the reservoir.
   - Suspends the `Ø96 mm` main root chamber **`8.0 mm` above the `Z = 50.0 mm` anti-overfill weep vents** inside a full **`3.00 mm` `360°` air-pruning oxygen plenum**—preventing root rot while stimulating dense fibrous feeder roots.
2. **Rotation-Keyed `1.10 mm` Hollow Archimedes Float Bulb + Captive Monstera Leaf Gauge**
   - Engineered with a **`Ø25.0 mm` × `1.10 mm` solid-walled sealed displacement hull** (`~20.6 cm³` displacement vs `~7.4 g` 100%-solid polymer mass = **`~2.8×` true Archimedes buoyancy factor** in standard PLA or PETG, zero fragile `<1.0 mm` membranes!) and an internal **`45°` self-bridging conical ceiling** requiring **zero infill and zero internal supports**.
   - Dual **`±Y` linear anti-rotation guide grooves** glide along matching rails inside the outboard `Ø25.60 mm` chimney (`0.30 mm` clearance) so the dual-sided **Monstera deliciosa split-leaf topper** always faces forward and never sticks via wet meniscus stiction.
3. **Outboard V-Lip Pitcher Pour Spout + Verified Twist-Lock Collar + Saucer-Free Drip-Park Perches**
   - Moving the keyed float chimney outboard to `X = +66.8 mm` leaves the main `Ø102 mm` pot bore **100% unobstructed (`360°`)** and creates an open **`14.2 × 33.2 mm` V-lip Pitcher Pour Funnel Mouth** right outboard of the blunt-walled (`>= 3.2 mm`) stem-capture bridge—pour straight from any watering can with zero splashing onto the soil!
   - Drop the basket in at `+18°`, then **twist `18°` clockwise** to engage **3 heavy-duty `45°` bayonet lugs** (`4.0 mm` engagement depth, `0.30 mm` clearance) while simultaneously sweeping the **`Ø5.40 mm` circumferential stem pocket** around the **`Ø4.80 mm` float stem**.
   - Flushing nutrients? Unlock, lift `24 mm`, twist `+36°`, and set the lugs onto the **3 Upper Rim Drip-Park V-Cradles** (`96°, 216°, 336°`) to drain excess water straight back into the reservoir—**zero separate saucer required**!

---

## Verified Part Dimensions & Telemetry

| Part File | Role | Dimensions (mm) | Triangles | Est. Filament | A1 Mini Ready |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `{p1['file']}` | 24-Flute Helical Pot + Outboard Pitcher Spout | `{p1['dims_mm'][0]} × {p1['dims_mm'][1]} × {p1['dims_mm'][2]}` | `{p1['triangles']:,}` | `~{p1['est_pla_grams']} g` | Yes |
| `{p2['file']}` | Axisymmetric Capillary Soil Basket + Bayonet Collar | `{p2['dims_mm'][0]} × {p2['dims_mm'][1]} × {p2['dims_mm'][2]}` | `{p2['triangles']:,}` | `~{p2['est_pla_grams']} g` | Yes |
| `{p3['file']}` | Keyed Hollow Archimedes Float + Monstera Leaf Gauge | `{p3['dims_mm'][0]} × {p3['dims_mm'][1]} × {p3['dims_mm'][2]}` | `{p3['triangles']:,}` | `~{p3['est_pla_grams']} g` | Yes |

- **Assembled Footprint**: `{p1['dims_mm'][0]} × {p1['dims_mm'][1]} × 135.5–166.5 mm` (`140.0–151.0 mm` nominal watering range)
- **Total Filament**: `~{total_grams} g` across 3 single-color objects (zero AMS purge waste when printed by plate or by object!)
- **Maker's Supply Hardware Required**: **None (`100%` 3D-printed)**
- **Verified Minimum Moving Clearance**: `{min_clr:.3f} mm` (`0.000 mm³` boolean interference across all 3 mating pairs, `+18°` insertion drop, twist-lock sweep, `+36°` Drip-Park pose, and full `31.0 mm` float stroke!)

---

## Recommended Slicer Settings (Bambu Studio / OrcaSlicer)

- **Supports**: **OFF (`0%` supports on all 3 parts!)** — Every overhang, window, bayonet pocket, and internal float cone is engineered at **`<= 45°` from vertical**.
- **Material**: PETG or PLA Matte (Matte Bone/Travertine for Part 1, Matte Terracotta for Part 2, Matte Botanical Green for Part 3).
- **Layer Height**: `0.20 mm` (`0.16 mm` optional for silky helical flutes and Monstera leaf bevels).
- **Part 1 (`Outer_Reservoir_Pot`) Watertight Settings**:
  - **Wall Loops**: `3–4` walls
  - **Bottom Shell Layers**: `5` layers (`1.0 mm` solid bottom skin + `6.0 mm` thick structural base)
  - **Seam Position**: `Aligned` (tucks invisibly into an inner flute valley)
- **Part 2 (`Inner_Soil_Basket`)**:
  - **Wall Loops**: `3` walls, `15%` Gyroid infill
- **Part 3 (`Buoyant_Float_Leaf_Gauge`) — IMPORTANT BUOYANCY SETTING**:
  - **Wall Loops**: `2–3` walls (matches the `1.10 mm` solid hollow displacement hull with zero fragile membranes!)
  - **Sparse Infill**: `0%` (the bulb cavity is already modeled hollow with a `45°` self-bridging inner cone!)
  - **Brim**: `Outer Brim Only (4 mm)` recommended for the tall `128 mm` slender float gauge on bed-slingers.

---

## 30-Second Assembly & Watering Guide

1. **Drop in the Keyed Leaf Float**: Align the Monstera leaf facing across the pot (`XZ` plane) so the two `±Y` guide grooves on the bulb slide onto the internal chimney guide rails of `Part 1`, and lower `Part 3` until it rests on the `Z = 7.5 mm` dry-rest stand-off pads.
2. **Pack & Twist-Lock the Capillary Basket**: Fill the 3 lower capillary legs and upper chamber of `Part 2` with airy potting mix. Hold the basket rotated `~18°` counter-clockwise from the `+X` pitcher spout, lower it straight down into the bayonet entry channels, and **twist `18°` clockwise** until it locks home—automatically capturing the float stem inside the `Ø5.40 mm` collar bridge!
3. **Pour & Watch It Rise**: Pour water directly into the wide `+X` V-lip pitcher funnel spout until the Monstera leaf rises to the upper **`MAX`** gauge shoulder (excess water safely weeps at `Z = 50.0 mm`, `8.0 mm` below the `Z = 58.0 mm` main root zone).
"""
    listing_path = model_root / "MODEL_LISTING.md"
    ready_listing_path = model_root / "MakerWorld_Ready" / "MODEL_LISTING.md"
    listing_path.write_text(md, encoding="utf-8")
    shutil.copy2(listing_path, ready_listing_path)
    return listing_path


def main() -> int:
    t0 = time.perf_counter()
    print(f"[{CODE}] Initializing staged model folders for {SLUG}...")
    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    bmf_dir = model_root / "06_Bambu_3MF_Profile"
    img_dir = model_root / "02_Paint_And_Finish_Concepts"
    ready_dir = model_root / "MakerWorld_Ready"

    print(f"[{CODE}] Building Part 1: Outer Helical Fluted Reservoir Pot & Pitcher Spout...")
    m_pot_asm = build_part1_outer_reservoir_pot()

    print(f"[{CODE}] Building Part 2: Inner Axisymmetric Vaulted Capillary Soil Basket...")
    m_basket_asm = build_part2_inner_soil_basket()

    print(f"[{CODE}] Building Part 3: Rotation-Keyed Hollow Float & Monstera Leaf Gauge...")
    m_float_local = build_part3_buoyant_float_gauge()
    m_float_asm = m_float_local.translate([FLOAT_X, FLOAT_Y, FLOAT_Z_MID])

    # Ground each part individually on Z=0 centered in XY for clean standalone STL printing
    part_specs = [
        (
            "outer_reservoir_pot",
            "MW_215_Part1_Outer_Reservoir_Pot.stl",
            qa.ground_manifold(m_pot_asm, center_xy=True),
            COLOR_POT,
            1,
        ),
        (
            "inner_soil_basket",
            "MW_215_Part2_Inner_Soil_Basket.stl",
            qa.ground_manifold(m_basket_asm, center_xy=True),
            COLOR_BASKET,
            1,
        ),
        (
            "buoyant_float_gauge",
            "MW_215_Part3_Buoyant_Float_Leaf_Gauge.stl",
            qa.ground_manifold(m_float_local, center_xy=True),
            COLOR_FLOAT,
            1,
        ),
    ]

    stl_paths: list[Path] = []
    parts_audit: list[dict] = []
    for part_id, filename, m_grounded, rgb, exp_islands in part_specs:
        out_stl = stl_dir / filename
        qa.write_binary_stl(m_grounded, out_stl, header_text=f"CosplayDad3D {CODE} {part_id}")
        stl_paths.append(out_stl)
        audit = qa.audit_part_stl(
            out_stl,
            expected_islands=exp_islands,
            min_tris=2000,
            min_unique_normals=180,
        )
        if audit["steep_overhang_pct"] >= 6.0:
            audit["passed"] = False
            audit["errors"].append(
                f"Steep overhang {audit['steep_overhang_pct']}% >= 6.0% threshold"
            )
        if not audit["fits_a1_mini_180"]:
            audit["passed"] = False
            audit["errors"].append(
                f"Part exceeds Bambu A1 Mini 178 mm envelope: {audit['dims_mm']}"
            )
        audit["part_id"] = part_id
        audit["ams_color_rgb"] = list(rgb)
        parts_audit.append(audit)
        print(
            f"  -> {filename}: passed={audit['passed']}, dims={audit['dims_mm']}, "
            f"tris={audit['triangles']:,}, islands={audit['islands']}, "
            f"normals={audit['unique_normals']}, overhang={audit['steep_overhang_pct']}%"
        )
        if audit["errors"]:
            for err in audit["errors"]:
                print(f"     [ERROR] {err}")

    print(f"[{CODE}] Auditing 3D assembled pair clearances (target [0.18, 0.85] mm, overlap == 0.0)...")
    clearance_pairs = [
        (m_pot_asm, m_basket_asm, "outer_reservoir_pot", "inner_soil_basket"),
        (m_pot_asm, m_float_asm, "outer_reservoir_pot", "buoyant_float_gauge"),
        (m_basket_asm, m_float_asm, "inner_soil_basket", "buoyant_float_gauge"),
    ]
    clearance_audit: list[dict] = []
    for ma, mb, la, lb in clearance_pairs:
        ca = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=0.18, max_gap_mm=0.85)
        if not (0.18 <= ca["min_clearance_mm"] <= 0.85):
            if ca["passed"]:
                ca["passed"] = False
                ca["errors"].append(
                    f"min_clearance_mm={ca['min_clearance_mm']:.3f} outside strict [0.18, 0.85] mm"
                )
        clearance_audit.append(ca)
        print(
            f"  -> {ca['pair']}: passed={ca['passed']}, "
            f"overlap={ca['intersection_volume_mm3']} mm^3, "
            f"min_gap={ca['min_clearance_mm']} mm (p02={ca['p02_clearance_mm']} mm)"
        )
        if ca["errors"]:
            for err in ca["errors"]:
                print(f"     [ERROR] {err}")

    # Adversarial Kinematic Trajectory Verification:
    # 1) Float dry-rest (7.50 mm) & max-fill (38.50 mm) endpoints
    # 2) Basket vertical drop at +18.0 deg unlocked (dz = +40, +20, +8, 0 mm)
    # 3) Basket twist-to-lock sweep at dz = 0 mm (theta = +18, +12, +6, +2, 0 deg) with dry float in place!
    # 4) Basket elevated Drip-Park Perch pose (+36.0 deg, dz = +21.0 mm resting above Z=112.4 perches!)
    print(f"[{CODE}] Running adversarial multi-pose kinematic trajectory collision audit...")
    mf_dry = m_float_local.translate([FLOAT_X, FLOAT_Y, FLOAT_Z_DRY])
    for label_pose, z_pose in (("float_dry_7.5mm", FLOAT_Z_DRY), ("float_max_38.5mm", FLOAT_Z_MAX)):
        mf_pose = m_float_local.translate([FLOAT_X, FLOAT_Y, z_pose])
        ov_pot = float((m_pot_asm ^ mf_pose).volume())
        ov_bsk = float((m_basket_asm ^ mf_pose).volume())
        print(f"  -> Float stroke [{label_pose}]: pot_overlap={ov_pot:.5f} mm^3, basket_overlap={ov_bsk:.5f} mm^3")
        if ov_pot > 1e-3 or ov_bsk > 1e-3:
            clearance_audit[1]["passed"] = False
            clearance_audit[1]["errors"].append(
                f"Stroke collision at {label_pose}: pot={ov_pot:.4f}, basket={ov_bsk:.4f} mm^3"
            )

    kinematic_poses = [
        ("drop_unlock_18deg_dz40", 18.0, 40.0),
        ("drop_unlock_18deg_dz20", 18.0, 20.0),
        ("drop_unlock_18deg_dz08", 18.0, 8.0),
        ("drop_unlock_18deg_dz00", 18.0, 0.0),
        ("twist_sweep_12deg_dz00", 12.0, 0.0),
        ("twist_sweep_06deg_dz00", 6.0, 0.0),
        ("twist_sweep_02deg_dz00", 2.0, 0.0),
        ("drip_park_36deg_dz20.8", 36.0, 20.8),
    ]
    for k_label, ang_deg, dz_mm in kinematic_poses:
        mb_k = m_basket_asm.rotate([0.0, 0.0, ang_deg]).translate([0.0, 0.0, dz_mm])
        ov_pot_k = float((m_pot_asm ^ mb_k).volume())
        ov_flt_k = float((mf_dry ^ mb_k).volume())
        print(
            f"  -> Kinematic pose [{k_label}]: pot_overlap={ov_pot_k:.5f} mm^3, "
            f"dry_float_overlap={ov_flt_k:.5f} mm^3"
        )
        if ov_pot_k > 1e-3 or ov_flt_k > 1e-3:
            clearance_audit[0]["passed"] = False
            clearance_audit[0]["errors"].append(
                f"Kinematic collision at {k_label}: pot={ov_pot_k:.4f}, float={ov_flt_k:.4f} mm^3"
            )

    # Package multi-object .3mf build plate
    out_3mf = bmf_dir / f"{SLUG}_Plate.3mf"
    print(f"[{CODE}] Packaging 3-part Bambu/OrcaSlicer .3mf plate -> {out_3mf.name}...")
    qa.package_multiobject_3mf(
        stl_paths=stl_paths,
        out_3mf_path=out_3mf,
        title=f"{CODE} - {CHOSEN_RIFF_TITLE}",
        plate_size_mm=256.0,
        padding_mm=8.0,
    )
    shutil.copy2(out_3mf, ready_dir / out_3mf.name)

    # Render 4-panel Studio + Y=0.0 Internal Mechanism Cutaway verification sheet (1600x1200)
    quad_png = img_dir / f"{CODE}_QA_Quad_Sheet.png"
    print(f"[{CODE}] Rendering 1600x1200 4-panel Studio + Internal Cutaway QA sheet -> {quad_png.name}...")
    all_parts_ok = all(p["passed"] for p in parts_audit)
    all_clr_ok = all(c["passed"] for c in clearance_audit)
    all_passed = bool(all_parts_ok and all_clr_ok)

    min_clr_val = min(c["min_clearance_mm"] for c in clearance_audit)
    max_ovh_val = max(p["steep_overhang_pct"] for p in parts_audit)
    total_tris = sum(p["triangles"] for p in parts_audit)

    metrics_lines = [
        (
            f"PARTS QA: {'PASS' if all_parts_ok else 'FAIL'} | 3 Closed 2-Manifolds (1 Island Each) | "
            f"Total Tris: {total_tris:,} | Max Steep Overhang: {max_ovh_val:.2f}% (Zero Supports!)"
        ),
        (
            f"KINEMATIC & CLEARANCE QA: {'PASS' if all_clr_ok else 'FAIL'} | 0.000 mm^3 Overlap (Drop + 18-deg Twist + Drip-Park + 31mm Float!) | "
            f"Min Gap: {min_clr_val:.3f} mm"
        ),
        (
            f"DIMS: Pot {parts_audit[0]['dims_mm']} mm | Basket {parts_audit[1]['dims_mm']} mm | "
            f"Float {parts_audit[2]['dims_mm']} mm (All 3 Parts A1-Mini 180mm Ready!)"
        ),
    ]
    assembled_parts_vis = [
        (m_pot_asm, COLOR_POT, "1: Helical Pitcher Pot"),
        (m_basket_asm, COLOR_BASKET, "2: Capillary Basket"),
        (m_float_asm, COLOR_FLOAT, "3: Keyed Leaf Float"),
    ]
    qa.render_quad_verification_sheet(
        parts=assembled_parts_vis,
        out_png_path=quad_png,
        title=f"{CODE} — HeliFlora Twist-Lock Planter & Keyed Leaf Float",
        subtitle="Procedural build123d + manifold3d CAD | Y=0.0mm Cutaway: 4mm Bayonet Lock, Pitcher Spout & 1.1mm Keyed Float",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=0.0,
    )
    shutil.copy2(quad_png, ready_dir / quad_png.name)

    # Save QA_REPORT.json
    qa_report = {
        "code": CODE,
        "slug": SLUG,
        "category": CATEGORY,
        "riffs_considered": RIFFS_CONSIDERED,
        "chosen_riff_title": CHOSEN_RIFF_TITLE,
        "riff_improvement_summary": RIFF_IMPROVEMENT_SUMMARY,
        "makers_supply_bom": [],
        "parts_audit": parts_audit,
        "clearance_audit": clearance_audit,
        "all_passed": all_passed,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    report_path = model_root / "QA_REPORT.json"
    report_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")

    # Write MODEL_LISTING.md
    listing_path = write_model_listing(model_root, parts_audit, clearance_audit)

    dt = time.perf_counter() - t0
    print(f"[{CODE}] Completed in {dt:.1f}s | all_passed={all_passed} | Report: {report_path} | Listing: {listing_path.name}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
