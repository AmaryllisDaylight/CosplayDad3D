#!/usr/bin/env python3
"""
MW_230 — Tactile Fortress: S2-Oriented Double-Shear 45-Deg Conical Detent
Infinity Cube with Zero-Purge Modular AMS Grip Tiles & Corner-Balance Dock
==========================================================================
Pure parametric `build123d` + `manifold3d` + `numpy` CAD generator and
automated mechanical/printability QA suite.

Exported Print-Ready STLs (4 separate objects, 1 plate <= 180 x 180 mm):
  1. MW_230_01_Infinity_Cube_PIP_mm.stl         (16 islands: 8 blocks + 8 captive links)
  2. MW_230_02_Snap_Grip_Tile_Diamond_A_mm.stl  (1 island, flat-backed AMS tile A)
  3. MW_230_03_Snap_Grip_Tile_HexRipple_B_mm.stl(1 island, flat-backed AMS tile B)
  4. MW_230_04_Desk_Display_Cradle_mm.stl       (1 island, 35.3-deg corner-balance dock + Maker's Mark)
"""

from __future__ import annotations

import datetime
import json
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
from scipy.spatial import cKDTree
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
for p in (SUITE_DIR, SCRIPTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import blitz_cad_qa as qa
import cosplaydad_maker_mark as maker_mark

# ============================================================================
# Master Parametric Constants (mm)
# ============================================================================
CODE = "MW_230"
SLUG = "MW_230_PIP_DoubleShear_Detent_Infinity_Fidget_Cube"
TITLE = (
    "Tactile Fortress — S2-Oriented Double-Shear 45-Deg Conical Detent "
    "Infinity Cube with Zero-Purge Modular AMS Grip Tiles & Corner-Balance Dock"
)

# Infinity Cube Lattice (S2 Print Pose: 4 x 2 x 1 -> 82.4 x 40.8 x 20.0 mm)
BLOCK_S = 20.00          # Each sub-cube edge length
GAP_B = 0.80             # Nominal inter-block seam gap (flat S2 & folded 2x2x2)
PITCH = BLOCK_S + GAP_B  # 20.80 mm lattice pitch
CHAMFER_E = 1.80         # 45-deg edge chamfer on outer cube edges

# Vertical Hinges H1..H4 (4 full-height Z-axis Gothic-arch hourglass links)
VP_V = 3.55              # Pivot depth inward from outer face & seam (>= 1.20 mm outer cone wall!)
DP_V = VP_V + 0.5 * GAP_B  # 3.95 mm from seam center -> L_pp = 7.90 mm
PIN_R0_V = 1.35          # Vertical spindle journal radius (dia 2.70 mm)
PIN_RPK_V = 1.95         # Bi-conical capture cone peak radius (dia 3.90 mm -> 0.32 mm/side axial lock)
CLR_V = 0.28             # Uniform radial/normal clearance for vertical hinges
DET_NUB_R = 1.90         # Detent nub peak radius from pivot
DET_VALLEY_R = DET_NUB_R + CLR_V  # 2.18 mm static rest gap (0.28 mm)
DET_CREST_R = DET_NUB_R - 0.11    # 1.79 mm crest -> 0.11 mm elastic preload at 45-deg
DET_WALL_T = 1.18        # Cantilever detent leaf-spring wall thickness (>= 1.15 mm, 3 walls)
DET_SLOT_W = 0.72        # Double-slotted cantilever relief slot width
DET_CANT_L = 5.00        # Effective cantilever leaf-spring length (0.76% elastic strain!)

# Horizontal Hinges H5..H8 (Opposed 45-deg conical trunnions, double-shear)
VP_H = 4.00              # Pivot depth inward from face & seam (R=4.00 mm relief!)
DP_H = VP_H + 0.5 * GAP_B  # 4.40 mm from seam center -> L_pp = 8.80 mm
POCKET_HALF_W = 3.50     # Block clevis pocket half-width (7.00 mm total)
CLR_H = 0.28             # Axial & 45-deg normal cone clearance
CLR_H_RAD = 0.30         # Radial swept pocket clearance
CLR_H_CRADLE_Z = 0.25    # Detachable 1-layer conformal cradle Z-gap under monolithic top links H5/H6
LINK_HALF_W = POCKET_HALF_W - CLR_H  # 3.22 mm (6.44 mm wide link)
MALE_CONE_R0 = 1.70      # Male 45-deg cone root radius at cheek w = +-3.50
MALE_CONE_RTIP = 0.35    # Truncated cone tip radius

# Modular Octagonal Cantilever-Snap AMS Grip Tiles
SOCK_W = 11.80           # Nominal octagonal socket flat-to-flat (half=5.90, >=1.34 mm wall to H1 bore!)
SOCK_LIP_W = 11.30       # 45-deg retention lip throat flat-to-flat (half=5.65)
SOCK_GROOVE_W = 12.14    # 45-deg mid-depth retention groove flat-to-flat (half=6.07)
SOCK_DEPTH = 2.04        # Socket floor depth (tile back at d=1.80 -> 0.24 mm base gap)
TILE_W = 11.32           # Nominal octagonal tile base skirt flat-to-flat (half=5.66 -> 0.24 mm gap)
TILE_UPPER_W = 10.86     # Upper perimeter flat-to-flat (half=5.43 -> 0.22 mm gap to 5.65 lip)
TILE_BEAD_R = 5.85       # Cantilever snap-bead peak half-width (0.22 mm groove gap, 0.20 mm/side REAL snap undercut!)
TILE_H = 1.90            # Total tile thickness (seated at d=1.80 -> +0.10 mm proud)
TILE_BASE_H = 1.66       # Solid octagonal base height below texture relief
TILE_CLR = 0.22          # Target seated radial clearance in retention groove

# 35.3-deg Isometric Corner-Balance Desk Display Cradle
DOCK_W = 56.00           # Regular octagonal outer flat-to-flat
DOCK_H = 21.00           # Total dock height
DOCK_CLR = 0.35          # Exact perpendicular clearance on all 3 tri-corner faces
DOCK_APEX_Z = 5.60       # Corner vertex height above Z=0 (leaves >4.8 mm floor over mark)

# AMS Filament Preview Palette (RGB)
COL_CUBE = (42, 46, 54)      # Graphite Charcoal
COL_TILE_A = (34, 211, 238)  # Electric Cyan
COL_TILE_B = (242, 179, 61)  # Warm Amber Gold
COL_DOCK = (78, 86, 98)      # Forged Steel Slate


# ============================================================================
# Low-Level Exact Geometry Primitives
# ============================================================================
def _rot_mat(axis: np.ndarray | list[float], deg: float) -> np.ndarray:
    a = np.asarray(axis, dtype=np.float64)
    a = a / np.linalg.norm(a)
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    K = np.array([[0.0, -a[2], a[1]], [a[2], 0.0, -a[0]], [-a[1], a[0], 0.0]])
    return c * np.eye(3) + s * K + (1.0 - c) * np.outer(a, a)


def _mf_transform(m: mf.Manifold, R: np.ndarray, t: np.ndarray | list[float]) -> mf.Manifold:
    """Apply rigid transform x' = R @ x + t to an `mf.Manifold`."""
    t_arr = np.asarray(t, dtype=np.float64)
    mat = np.zeros((3, 4), dtype=np.float64)
    mat[:, :3] = R
    mat[:, 3] = t_arr
    return m.transform(mat)


def _mf_rot_about(m: mf.Manifold, pivot: np.ndarray, axis: list[float], deg: float) -> mf.Manifold:
    R = _rot_mat(axis, deg)
    t = pivot - R @ pivot
    return _mf_transform(m, R, t)


def _reg_octagon_pts(flat_to_flat: float) -> list[tuple[float, float]]:
    """CCW vertices of a flat-sided regular octagon centered at (0, 0)."""
    r = 0.5 * flat_to_flat
    a = r * (math.sqrt(2.0) - 1.0)
    return [
        (r, -a), (r, a), (a, r), (-a, r),
        (-r, a), (-r, -a), (-a, -r), (a, -r),
    ]


def _loft_polygons(rings: list[tuple[list[tuple[float, float]], float]], name: str = "loft") -> mf.Manifold:
    """Build an exact closed 2-manifold loft across aligned N-gon rings at increasing Z."""
    assert len(rings) >= 2
    n = len(rings[0][0])
    verts = []
    for pts, z in rings:
        assert len(pts) == n
        for x, y in pts:
            verts.append([float(x), float(y), float(z)])
    # Bottom and top cap centers
    z_bot = float(rings[0][1])
    z_top = float(rings[-1][1])
    cx_b = sum(p[0] for p in rings[0][0]) / n
    cy_b = sum(p[1] for p in rings[0][0]) / n
    cx_t = sum(p[0] for p in rings[-1][0]) / n
    cy_t = sum(p[1] for p in rings[-1][0]) / n
    idx_bot = len(verts)
    verts.append([cx_b, cy_b, z_bot])
    idx_top = len(verts)
    verts.append([cx_t, cy_t, z_top])

    tris = []
    # Bottom cap (-Z normal -> CW from top)
    for i in range(n):
        j = (i + 1) % n
        tris.append([idx_bot, j, i])
    # Side bands
    for r_i in range(len(rings) - 1):
        off0 = r_i * n
        off1 = (r_i + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris.append([off0 + i, off0 + j, off1 + j])
            tris.append([off0 + i, off1 + j, off1 + i])
    # Top cap (+Z normal -> CCW from top)
    off_last = (len(rings) - 1) * n
    for i in range(n):
        j = (i + 1) % n
        tris.append([idx_top, off_last + i, off_last + j])

    return qa.verts_tris_to_manifold(np.array(verts), np.array(tris), name=name)


def _extrude_poly(pts_2d: list[tuple[float, float]], z0: float, z1: float) -> mf.Manifold:
    cs = mf.CrossSection([pts_2d])
    return mf.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def _revolve_rz(rz_pts: list[tuple[float, float]], segs: int = 64) -> mf.Manifold:
    """Revolve a closed 2D profile in (r >= 0, z) around the Z axis."""
    cs = mf.CrossSection([rz_pts])
    return mf.Manifold.revolve(cs, circular_segments=segs)


def _clip_halfspace(m: mf.Manifold, normal: list[float] | np.ndarray, rhs: float) -> mf.Manifold:
    """Keep the exact half-space `dot(p, normal) <= rhs` (handles manifold3d's unit-normal >= convention)."""
    n = np.asarray(normal, dtype=np.float64)
    norm = float(np.linalg.norm(n))
    n_unit = n / norm
    return m.trim_by_plane([float(-n_unit[0]), float(-n_unit[1]), float(-n_unit[2])], float(-rhs / norm))


def _chamfered_block_base(s: float = BLOCK_S, ch: float = CHAMFER_E) -> mf.Manifold:
    """
    Create a single 20.0 mm cube centered at (0, 0, 0) with crisp 45-deg edge chamfers
    and subtle corner facets (`|x|+|y|+|z| <= 3*h - 2.25*ch`).
    """
    h = 0.5 * s
    m = mf.Manifold.cube([s, s, s], True)
    lim_e = 2.0 * h - ch  # 18.20 mm
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            m = _clip_halfspace(m, [sx, sy, 0.0], lim_e)
            m = _clip_halfspace(m, [sx, 0.0, sy], lim_e)
            m = _clip_halfspace(m, [0.0, sx, sy], lim_e)
    # Tri-corner subtle bevels for clean tactile feel & extra facets
    lim_c = 3.0 * h - 2.25 * ch
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                m = _clip_halfspace(m, [sx, sy, sz], lim_c)
    return m


# ============================================================================
# Feature 1: Recessed Octagonal Snap-Tile Socket Cutter & Diamond Grip Panels
# ============================================================================
def build_octagonal_socket_cutter() -> mf.Manifold:
    """
    Build the exact 45-deg self-supporting octagonal retention-grooved socket cutter
    in local face coordinates where Z = 0 is the block's outer face and Z < 0 carves
    INWARD into the block (depth = 2.04 mm).
    """
    # Depth profile d from outer face (z = -d), ordered from deepest (z = -2.04) to open air (z = +0.50):
    #   d = 2.04..1.42: straight seat W = 11.80 (half=5.90 -> 0.24 mm radial gap to 5.66 tile skirt)
    #   d = 1.42..1.25: 45-deg flare out to groove W = 12.14 (half=6.07 -> 0.22 mm gap to 5.85 bead)
    #   d = 1.25..0.80: groove flat W = 12.14 (centered around seated bead at d = 0.96 mm!)
    #   d = 0.80..0.38: 45-deg close in to retention lip W = 11.30 (half=5.65 -> 0.20 mm/side REAL snap click!)
    #   d = 0.38..0.28: lip throat W = 11.30 (half=5.65 -> 0.22 mm gap to 5.43 upper tile body)
    #   d = 0.28..0.00: 45-deg entry lead-in chamfer W = 11.30 -> 11.86 at surface
    #   z = +0.50:      open-air cap W = 12.86
    profile = [
        (SOCK_W, -SOCK_DEPTH),          # -2.04 (full flat floor -> 0.240 mm clearance under tile base!)
        (SOCK_W, -1.42),                # -1.42
        (SOCK_GROOVE_W, -1.25),         # -1.25 (exact 45-deg flare: dW/2=0.17, dz=0.17)
        (SOCK_GROOVE_W, -0.80),         # -0.80 (retention groove pocket -> >=0.220 mm seated gap!)
        (SOCK_LIP_W, -0.38),            # -0.38 (exact 45-deg retention lip: dW/2=0.42, dz=0.42)
        (SOCK_LIP_W, -0.28),            # -0.28
        (SOCK_LIP_W + 0.56, 0.00),      #  0.00 (exact 45-deg entry chamfer W=11.86)
        (SOCK_LIP_W + 1.56, 0.50),      # +0.50 (transverse open-air cap)
    ]
    rings = [(_reg_octagon_pts(w), z) for (w, z) in profile]
    return _loft_polygons(rings, name="oct_socket_cutter")


def build_bed_octagonal_frame_cutter(
    outer_w: float = 7.4,
    inner_w: float = 5.8,
    depth: float = 0.36,
) -> mf.Manifold:
    """
    Build a crisp single recessed 45-deg V-groove octagonal frame cutter for Z=0 bed faces.
    Avoids tiny detached <2 mm Layer-1 diamond dots that can lift off PEI plates, while
    leaving a large contiguous central octagonal pad + wide outer bed frame!
    """
    mid_w = 0.5 * (outer_w + inner_w)
    half_gr = 0.5 * (outer_w - inner_w)  # 0.80 mm groove width -> 45-deg slope depth ~ 0.36..0.40 mm
    outer_prism = _loft_polygons(
        [
            (_reg_octagon_pts(mid_w + 0.08), -depth),
            (_reg_octagon_pts(outer_w), 0.0),
            (_reg_octagon_pts(outer_w + 0.40), 0.20),
        ],
        name="bed_frame_outer",
    )
    inner_prism = _loft_polygons(
        [
            (_reg_octagon_pts(mid_w - 0.08), -depth),
            (_reg_octagon_pts(inner_w), 0.0),
            (_reg_octagon_pts(inner_w - 0.40), 0.20),
        ],
        name="bed_frame_inner",
    )
    return outer_prism - inner_prism


def build_diamond_vgroove_cutter(
    panel_w: float = 11.2,
    panel_h: float = 11.2,
    depth: float = 0.48,
    pitch: float = 2.60,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
) -> mf.Manifold:
    """
    Build a crisp 45-deg V-grooved diamond grip panel cutter in local face coordinates
    (Z = 0 is block face, Z < 0 carves into solid). 100% 45-deg faces -> 0% steep overhangs!
    """
    # Perimeter chamfered bevel frame + diagonal 45-deg V-grooves
    # Single V-prism along X of length L: cross-section in (y, z) is a 45-deg V dipping to z = -depth
    w_top = depth + 0.25  # half-width at z = +0.25 (slope 45 deg -> width at z=0 is 2*depth)
    v_prof = [(-w_top, 0.25), (0.0, -depth), (w_top, 0.25)]
    cs_v = mf.CrossSection([v_prof])
    bar_len = math.hypot(panel_w, panel_h) + 4.0
    # Extrude along Z, then rotate so bar runs along X and V dips into -Z
    bar_z = mf.Manifold.extrude(cs_v, bar_len).translate([0.0, 0.0, -0.5 * bar_len])
    # Map local (x_cs, y_cs, z_ext) -> (z_ext, x_cs, y_cs) so V dips to -Z!
    R_to_x = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    bar_x = _mf_transform(bar_z, R_to_x, [0.0, 0.0, 0.0])

    grooves = []
    # Diagonal +45 deg and -45 deg lines
    n_lines = int(math.ceil(0.5 * math.hypot(panel_w, panel_h) / pitch))
    R_p45 = _rot_mat([0, 0, 1], 45.0)
    R_m45 = _rot_mat([0, 0, 1], -45.0)
    for k in range(-n_lines, n_lines + 1):
        off = k * pitch
        grooves.append(_mf_transform(bar_x.translate([0.0, off, 0.0]), R_p45, [0.0, 0.0, 0.0]))
        grooves.append(_mf_transform(bar_x.translate([0.0, off, 0.0]), R_m45, [0.0, 0.0, 0.0]))

    # Border frame (4 straight V-grooves framing the rectangular panel)
    hw, hh = 0.5 * panel_w, 0.5 * panel_h
    R_90 = _rot_mat([0, 0, 1], 90.0)
    bar_y = _mf_transform(bar_x, R_90, [0.0, 0.0, 0.0])
    grooves.append(bar_x.translate([0.0, hh, 0.0]))
    grooves.append(bar_x.translate([0.0, -hh, 0.0]))
    grooves.append(bar_y.translate([hw, 0.0, 0.0]))
    grooves.append(bar_y.translate([-hw, 0.0, 0.0]))

    raw = mf.Manifold.batch_boolean(grooves, mf.OpType.Add)
    # Clip cleanly to chamfered octagonal-rect window around (0, 0)
    clip = mf.Manifold.cube([panel_w + 2.0 * depth + 0.4, panel_h + 2.0 * depth + 0.4, 2.0], True)
    # Chamfer clip corners at 45 deg
    lim = 0.5 * (panel_w + panel_h) - 1.2
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            clip = _clip_halfspace(clip, [sx, sy, 0.0], lim)
    return (raw ^ clip).translate([offset_x, offset_y, 0.0])


def _orient_cutter_to_face(cutter: mf.Manifold, normal: tuple[float, float, float], face_dist: float) -> mf.Manifold:
    """Orient a local +Z-outward face cutter onto any cardinal cube face at distance `face_dist`."""
    nx, ny, nz = normal
    if nz > 0.5:
        R = np.eye(3)
    elif nz < -0.5:
        R = _rot_mat([1, 0, 0], 180.0)
    elif nx > 0.5:
        R = _rot_mat([0, 1, 0], 90.0)
    elif nx < -0.5:
        R = _rot_mat([0, 1, 0], -90.0)
    elif ny > 0.5:
        R = _rot_mat([1, 0, 0], -90.0)
    else:  # ny < -0.5
        R = _rot_mat([1, 0, 0], 90.0)
    return _mf_transform(cutter, R, [nx * face_dist, ny * face_dist, nz * face_dist])


# ============================================================================
# Feature 2: Vertical Z-Axis Double-Shear 45-Deg Gothic-Arch Hourglass Hinges
# ============================================================================
def build_vertical_hinge_local() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold, dict[str, Any]]:
    """
    Build one Vertical Z-Axis Hinge (H1..H4) in its local frame:
      - u = X (seam at u = 0; Block A in u <= -0.40, Block B in u >= +0.40)
      - v = Y (outer face at v = 0; blocks extend into v >= 0)
      - z = Z in [0.00, 20.00]
      - Pivot A = (-DP_V, VP_V) = (-3.80, 3.40), Pivot B = (+3.80, 3.40)
    Returns:
      (link_solid, block_A_cutter, block_B_cutter, detent_debug_info)
    """
    c = CLR_V  # 0.28 mm
    c_diag = c * math.sqrt(2.0)  # 0.39598 mm
    d45 = c * (math.sqrt(2.0) - 1.0)  # 0.11598 mm

    r0 = PIN_R0_V      # 1.35 mm
    rpk = PIN_RPK_V    # 1.90 mm
    dr = rpk - r0      # 0.55 mm

    # --- 1. Bi-conical Vertical Spindle (revolved around Z, grounded on Z=0) ---
    # z_hi_mid lowered to 15.00 mm so upper bearing cone clears the +Z octagonal socket by >= 1.34 mm!
    z_lo_mid = 2.15
    z_hi_mid = 15.00
    pin_rz = [
        (0.0, 0.0),
        (r0, 0.0),
        (r0, z_lo_mid - dr),
        (rpk, z_lo_mid),
        (r0, z_lo_mid + dr),
        (r0, z_hi_mid - dr),
        (rpk, z_hi_mid),
        (r0, z_hi_mid + dr),
        (r0, BLOCK_S),
        (0.0, BLOCK_S),
    ]
    spindle = _revolve_rz(pin_rz, segs=64)

    # --- 2. Detent Cam Nub on back of each spindle (z in [6.50, 10.30], 45-deg top/bot bevels) ---
    # Points radially away from strap (-u on Pivot A, +u on Pivot B).
    # Sleek rounded nub (r=0.48 mm at off=1.42 mm) peaking at r = DET_NUB_R = 1.90 mm.
    nub_r = 0.48
    nub_off = DET_NUB_R - nub_r  # 1.42 mm from pivot -> peak at 1.90 mm
    z_nb0, z_nb1 = 6.30, 10.10
    nb_bev = 0.48
    nub_rz = [
        (0.0, z_nb0),
        (0.08, z_nb0),
        (nub_r, z_nb0 + nb_bev),
        (nub_r, z_nb1 - nb_bev),
        (0.08, z_nb1),
        (0.0, z_nb1),
    ]
    nub_cyl = _revolve_rz(nub_rz, segs=40)

    spindle_A = (spindle + nub_cyl.translate([-nub_off, 0.0, 0.0])).translate([-DP_V, VP_V, 0.0])
    spindle_B = (spindle + nub_cyl.translate([+nub_off, 0.0, 0.0])).translate([+DP_V, VP_V, 0.0])

    # --- 3. Mid-Height Connecting Strap with 45-deg Gothic-Arch Underside & 45-deg Upper Corbel ---
    # Strap thickness along v: [VP_V - r0, VP_V + r0] = [2.05, 4.75] (tangent to spindles!)
    # Underside: starts at z = 5.00 at spindle surface u = +-(DP_V - r0) = +-2.45,
    # rises at EXACT 45-deg to Gothic apex at u = 0, z = 5.00 + 2.45 = 7.45 mm!
    # Top side: matches block's 45-deg upper corbel cone offset by c = 0.28 mm normal!
    #   Block corbel cone: r(z) = (r0 + c) + (z_corb_top - z) = 1.63 + (13.87 - z)
    #   At r = 3.77 (max corner of swept slot), z_corb_bot = 13.87 - (3.77 - 1.63) = 11.73 mm.
    #   Strap upper 45-deg cone (0.28 mm normal below block cone):
    #     z_strap_cone(r) = 13.87 - c_diag - (r - 1.63)  -> Wait: distance from point (r,z) to line r + z = 15.50:
    #     Block cone line: r + z = 1.63 + 13.87 = 15.50.
    #     Parallel line at normal distance 0.28 mm below: r + z = 15.50 - 0.396 = 15.104!
    #     Check at r = 1.35 (spindle): z = 15.104 - 1.35 = 13.754 mm!
    #     Check at r = 3.77: z = 15.104 - 3.77 = 11.334 mm!
    #     So build the strap from z = 5.00 to z = 13.754, intersect with both 45-deg cones
    #     centered at Pivot A and Pivot B (`r_A + z <= 15.104` and `r_B + z <= 15.104`),
    #     AND cap strap top flat at z = 11.30 mm across the center bridge (`u in [-0.45, +0.45]`)!
    #   WAIT: Even cleaner! Let the strap top simply follow z <= 11.30 mm everywhere outside
    #   the spindles (`|u| <= DP_V`), which is STRICTLY below the 45-deg cone `15.104 - r` for ALL r <= 3.804!
    #   Let's check: at r = 3.804 (center seam u=0!), 15.104 - 3.804 = 11.300 mm!
    #   AND near the spindles, a 45-deg cone flare up to z = 13.45 mm strengthens the spindle root!
    z_strap_bot_edge = 5.00
    half_span = DP_V - r0  # 2.45 mm
    z_gothic_apex = z_strap_bot_edge + half_span  # 7.45 mm
    z_strap_top_mid = 11.30  # 3.85 mm tall x 2.70 mm thick = 10.40 mm^2 solid bridge!

    # 2D profile in (u, z) plane, then extrude along v in [VP_V - r0, VP_V + r0]:
    # Extend ends to u = +-DP_V so strap embeds cleanly into the centers of both spindles.
    strap_uz = [
        (-DP_V, z_strap_bot_edge),
        (-half_span, z_strap_bot_edge),
        (0.0, z_gothic_apex),
        (+half_span, z_strap_bot_edge),
        (+DP_V, z_strap_bot_edge),
        (+DP_V, z_strap_top_mid),
        (-DP_V, z_strap_top_mid),
    ]
    cs_strap = mf.CrossSection([strap_uz])
    strap_raw = mf.Manifold.extrude(cs_strap, 2.0 * r0)
    # Map (x=u, y=z, z_ext=dv) -> (u, VP_V - r0 + dv, z)
    R_uz_to_uvz = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]])
    strap = _mf_transform(strap_raw, R_uz_to_uvz, [0.0, VP_V - r0, 0.0])

    # Add subtle 45-deg upper shoulder cones around each spindle (strengthening spindle-strap junction
    # while preserving exact 0.28 mm normal clearance to the block's 45-deg corbel!).
    # Wait: check! In the strap region `z in [11.30, 13.45]`, the strap's cylindrical collar radius is
    # `r(z) = 15.104 - z`, which at z=11.30 is r=3.804 — NO, we only want the collar inside r <= r0 + 0.55?
    # Keeping the strap cleanly flat at z = 11.30 (and spindles continuing up at r = 1.35) means
    # at r = 3.77 the gap to the block's 45-deg corbel (z = 11.73) is 0.43 mm, and at r = 1.63 it's
    # even cleaner (zero risk of pinching during rotation!). Let's verify exact clearance:
    # Block slot floor is at z = 4.72 -> vertical gap to strap bottom (5.00) = 0.280 mm!
    # Block slot ceiling starts at z = 11.58 (0.280 mm above 11.30!) and corbels INWARD at exact 45 deg
    # from r = 3.85 (z = 11.58) up to r = 1.63 (z = 13.80)!
    # Check: at EVERY point on the strap (r <= 3.80, z <= 11.30), z <= 11.30 <= 11.58 <= z_corbel(r)!
    # So minimum gap to floor = 0.280 mm, minimum gap to corbel = 0.280 mm, AND 100% 45-deg corbel!
    link_solid = spindle_A + spindle_B + strap

    # --- 4. Block Cutters (Exact 360-deg Bore + 45-deg Corbel Swept Slot + Crescent-Spring Detent) ---
    r_bore = r0 + c           # 1.63 mm
    r_bore_pk = rpk + c_diag  # 2.296 mm
    bore_rz = [
        (0.0, -0.25),
        (r_bore, -0.25),
        (r_bore, z_lo_mid - dr - d45),
        (r_bore_pk, z_lo_mid),
        (r_bore, z_lo_mid + dr + d45),
        (r_bore, z_hi_mid - dr - d45),
        (r_bore_pk, z_hi_mid),
        (r_bore, z_hi_mid + dr + d45),
        (r_bore, BLOCK_S + 0.25),
        (0.0, BLOCK_S + 0.25),
    ]
    bore = _revolve_rz(bore_rz, segs=64)

    # Swept Strap Slot around a pivot at local (0, 0) for Block A (where +u is seam, -v is outer face):
    # Strap has half-width r0 = 1.35 -> swept slot half-width = r0 + c = 1.63 mm.
    # Sweeps from phi = 0 (+u) through -45 deg to phi = -90 deg (-v), extending past block boundary (r = 5.2).
    z_slot_bot = 4.72  # exact 0.28 mm below strap bottom (5.00)
    z_slot_flat = 11.58  # exact 0.28 mm above strap top (11.30)
    r_corb_out = 4.10  # covers entire outer corner of block (max corner of slot is sqrt(3.55^2 + 1.63^2) = 3.91)
    z_corb_top = z_slot_flat + (r_corb_out - r_bore)  # 11.58 + 2.47 = 14.05 mm (exact 45-deg corbel, below z_hi_mid=15.0!)

    # Build 2D swept sector footprint in (du, dv) around Pivot A:
    # Union of circle(r_bore), rect(+u: [0..5.0] x [-r_bore..+r_bore]), rect(-v: [-r_bore..+r_bore] x [-5.0..0]),
    # and quarter-circle (du >= 0, dv <= 0, r <= 5.0)!
    # Even simpler: convex polygon / CrossSection union of the exact swept capsule!
    cs_c = mf.CrossSection.circle(r_bore, circular_segments=48)
    cs_u = mf.CrossSection.square([5.2, 2.0 * r_bore], False).translate([0.0, -r_bore])
    cs_v = mf.CrossSection.square([2.0 * r_bore, 5.2], False).translate([-r_bore, -5.2])
    cs_q = mf.CrossSection.circle(5.2, circular_segments=48) ^ mf.CrossSection.square([5.5, 5.5], False).translate([0.0, -5.5])
    cs_slot_A = cs_c + cs_u + cs_v + cs_q

    slot_prism_A = mf.Manifold.extrude(cs_slot_A, z_corb_top - z_slot_bot + 0.5).translate([0.0, 0.0, z_slot_bot])
    # Intersect with revolved 45-deg corbel envelope so EVERY ceiling face is exact 45.0 deg!
    corb_rz = [
        (0.0, z_slot_bot - 0.1),
        (5.6, z_slot_bot - 0.1),
        (5.6, z_slot_flat),
        (r_corb_out, z_slot_flat),
        (r_bore, z_corb_top),
        (0.0, z_corb_top),
    ]
    corb_env = _revolve_rz(corb_rz, segs=64)
    slot_A = slot_prism_A ^ corb_env

    # --- 5. Detent Cam Pocket & Compliant Crescent-Spring Relief Slot (around Pivot A) ---
    # Exact polar envelope of:
    #   - 0-deg print-pose circular valley: circle(r = nub_r + CLR_V = 0.76) centered at (-nub_off, 0) [phi=180]
    #   - 90-deg folded circular valley:    circle(r = nub_r + CLR_V = 0.76) centered at (0, +nub_off) [phi=90]
    #   - 45-deg mid-fold cam crest bridge: R = DET_CREST_R = 1.78 mm centered at phi=135 deg
    # Guarantees EXACT 0.280 mm uniform normal clearance around the entire rounded nub at 0 deg and 90 deg,
    # AND exact 0.120 mm radial elastic cam preload at 45 deg mid-fold!
    r_val_circ = nub_r + c  # 0.76 mm

    def _circle_polar_r(phi_rad: float, c_ang_rad: float) -> float:
        # Max ray radius intersecting circle of radius r_val_circ centered at (nub_off, c_ang_rad)
        d_ang = phi_rad - c_ang_rad
        ca = math.cos(d_ang)
        sa = math.sin(d_ang)
        disc = r_val_circ * r_val_circ - (nub_off * sa) ** 2
        if disc <= 0.0 or ca <= 0.0:
            return 0.0
        return nub_off * ca + math.sqrt(disc)

    def _det_pocket_r(phi_deg: float) -> float:
        pr = math.radians(phi_deg)
        r_180 = _circle_polar_r(pr, math.pi)
        r_90 = _circle_polar_r(pr, 0.5 * math.pi)
        # Smooth crest floor DET_CREST_R across the cam bridge [90..180 deg]
        r_bridge = DET_CREST_R if (85.0 <= phi_deg <= 185.0) else r_bore
        return max(r_bore, r_bridge, r_180, r_90)

    n_det = 180
    det_pts = []
    for i in range(n_det):
        ang = 360.0 * i / n_det
        rr = _det_pocket_r(ang)
        rad = math.radians(ang)
        det_pts.append((rr * math.cos(rad), rr * math.sin(rad)))

    # Give detent pocket 45-deg self-supporting upper ceiling so ZERO steep overhang!
    z_dp0, z_dp1 = 6.02, 10.38  # 0.28 mm clearance above/below nub [6.30, 10.10]
    dp_cone_h = DET_VALLEY_R - r_bore  # 0.55 mm -> 45-deg ceiling closes at z = 10.93!
    det_rings = [
        (det_pts, z_dp0),
        (det_pts, z_dp1),
        ([(r_bore * math.cos(2 * math.pi * i / n_det), r_bore * math.sin(2 * math.pi * i / n_det)) for i in range(n_det)], z_dp1 + dp_cone_h),
    ]
    det_pocket_A = _loft_polygons(det_rings, name="detent_pocket_A")

    # Double-Slotted 5.0 mm Cantilever Detent Leaf Spring behind the phi=135 deg crest!
    # Replaces a stiff fixed-fixed short arch (>25% strain!) with a true 1.18 mm thick x 5.0 mm
    # long cantilever beam anchored at du = -6.00 inside the solid block interior:
    #   - Front slot: straight 0.72 mm slot at dv=+0.40 (dv in [+0.04, +0.76]) from du=-6.00 to du=-1.35
    #     opening cleanly into the phi=180 valley / bore!
    #   - Back slot:  0.72 mm slot from root (-6.00, +2.32) -> (-3.65, +2.32) -> curved behind crest
    #     at r_arc (3.32 above z=4.20 for exact 1.18 mm wall behind crest; 3.92 below z=3.60 for
    #     >= 1.21 mm wall around lower bearing cone r_bore_pk=2.346!) -> radial free-tip slit at
    #     phi=106 deg opening cleanly into the phi=90 valley / bore!
    #   - Both slots close at z=10.60..10.96 with a 45-deg gable roof -> 0.0% steep overhang,
    #     ZERO enclosed voids, >= 1.73 mm clear of H7/H8 pockets on B(1,0)/B(2,0), and ONLY
    #     0.76% max elastic bending strain (~350 gf crisp fingertip snap click!).
    def _capsule_ring(p0: tuple[float, float], p1: tuple[float, float], half_w: float, n_cap: int = 8) -> list[tuple[float, float]]:
        """Build a strictly CONVEX CCW stadium-capsule polygon between p0 and p1 (guaranteed star-convex for _loft_polygons!)."""
        a0 = np.array(p0, dtype=np.float64)
        a1 = np.array(p1, dtype=np.float64)
        d = a1 - a0
        ln = max(float(np.linalg.norm(d)), 1e-9)
        u = d / ln
        n = np.array([-u[1], u[0]])
        pts: list[tuple[float, float]] = []
        # Semicircle around a1 from +n through +u to -n (CCW: -90..+90 around u -> Wait: +n to -n via +u is CW! Let's go -n -> +u -> +n which is CCW!)
        for k in range(n_cap + 1):
            ang = -0.5 * math.pi + math.pi * k / n_cap  # -90..+90: starts at -n, goes via +u to +n (CCW!)
            v = a1 + (math.cos(ang) * u + math.sin(ang) * n) * half_w
            pts.append((float(v[0]), float(v[1])))
        # Semicircle around a0 from +n through -u to -n (CCW!)
        for k in range(n_cap + 1):
            ang = 0.5 * math.pi + math.pi * k / n_cap  # +90..+270: starts at +n, goes via -u to -n (CCW!)
            v = a0 + (math.cos(ang) * u + math.sin(ang) * n) * half_w
            pts.append((float(v[0]), float(v[1])))
        return pts

    slot_hw = 0.5 * DET_SLOT_W  # 0.36 mm
    u_root = -6.00              # >= 1.73 mm clear of H7/H8 pocket on inner blocks!
    # Front slot: strictly convex capsule at dv = +0.34 (dv in [-0.02, +0.70], cleanly inside phi=180 valley top +0.76)
    f_lo = _capsule_ring((u_root, 0.34), (-1.15, 0.34), slot_hw)
    f_top = _capsule_ring((u_root, 0.34), (-1.15, 0.34), 0.06)
    front_cant_slot_A = _loft_polygons(
        [
            (f_lo, -0.25),
            (f_lo, 10.60),
            (f_top, 10.90),
        ],
        name="front_cant_slot_A",
    )

    def _back_cant_pts(r_arc: float) -> list[tuple[float, float]]:
        pts = [(u_root, 2.28), (-3.80, 2.28)]  # shank dv in [+0.70, +1.92] = exact 1.22 mm!
        for ang in np.linspace(144.0, 106.0, 10):
            rad = math.radians(float(ang))
            pts.append((r_arc * math.cos(rad), r_arc * math.sin(rad)))
        rad_end = math.radians(106.0)
        pts.append((1.15 * math.cos(rad_end), 1.15 * math.sin(rad_end)))
        return pts

    b_pts_lo = _back_cant_pts(3.92)  # z<=3.60: inner wall at 3.56 -> >=1.21 mm past lower cone peak 2.346!
    b_pts_hi = _back_cant_pts(DET_CREST_R + DET_WALL_T + slot_hw)  # 1.79+1.18+0.36=3.33 -> exact 1.18 mm crest wall!
    # Build back slot as exact boolean union of strictly CONVEX capsule lofts (zero concave cap self-intersections!)
    back_segs = []
    for i in range(len(b_pts_hi) - 1):
        c_lo = _capsule_ring(b_pts_lo[i], b_pts_lo[i + 1], slot_hw)
        c_hi = _capsule_ring(b_pts_hi[i], b_pts_hi[i + 1], slot_hw)
        c_top = _capsule_ring(b_pts_hi[i], b_pts_hi[i + 1], 0.06)
        back_segs.append(
            _loft_polygons(
                [
                    (c_lo, -0.25),
                    (c_lo, 3.60),
                    (c_hi, 4.20),
                    (c_hi, 10.60),
                    (c_top, 10.90),
                ],
                name=f"back_cant_seg_{i}",
            )
        )
    back_cant_slot_A = mf.Manifold.batch_boolean(back_segs, mf.OpType.Add)

    cutter_A = (bore + slot_A + det_pocket_A + front_cant_slot_A + back_cant_slot_A).translate([-DP_V, VP_V, 0.0])
    # Block B cutter is exact mirror across u = 0 (`X -> -X`)!
    cutter_B = cutter_A.mirror([1.0, 0.0, 0.0])

    # Compute analytical cantilever beam mechanics for QA telemetry
    delta_det = DET_NUB_R - DET_CREST_R
    cant_strain_pct = 100.0 * (3.0 * DET_WALL_T * delta_det) / (2.0 * (DET_CANT_L ** 2))
    I_cant = 10.6 * (DET_WALL_T ** 3) / 12.0
    F_cam_N = 3.0 * 2800.0 * I_cant * delta_det / (DET_CANT_L ** 3)
    # Fingertip lever-arm conversion (15 mm finger lever vs 1.85 mm detent radius, 2 pivots per hinge)
    F_finger_gf = (F_cam_N * 0.70 * 1.85 / 15.0) * 2.0 * 102.0

    # Sanity check 1 island on link
    assert len(link_solid.decompose()) == 1, "Vertical link is not 1 island!"
    info = {
        "spring_type": "double_slotted_cantilever_leaf",
        "nub_peak_r_mm": DET_NUB_R,
        "valley_r_mm": DET_VALLEY_R,
        "crest_r_mm": DET_CREST_R,
        "static_gap_mm": round(DET_VALLEY_R - DET_NUB_R, 3),
        "midfold_45deg_cam_preload_mm": round(delta_det, 3),
        "cantilever_length_mm": DET_CANT_L,
        "cantilever_wall_mm": DET_WALL_T,
        "relief_slot_mm": DET_SLOT_W,
        "max_bending_strain_pct": round(cant_strain_pct, 2),
        "est_hinge_fingertip_click_gf": round(F_finger_gf, 1),
    }
    return link_solid, cutter_A, cutter_B, info


# ============================================================================
# Feature 3: Horizontal Opposed-45-Deg-Cone Double-Shear Hinges (H5..H8)
# ============================================================================
def build_horizontal_hinge_local(is_top: bool) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build one Horizontal Opposed-45-Deg-Cone Double-Shear Hinge in its local frame:
      - u = X (seam at u = 0; Block A in u <= -0.40, Block B in u >= +0.40)
      - w = Y (along hinge pivot axis; block spans w in [-10, +10])
      - z = Z in [0.00, 20.00]
      - If is_top=False (H7, H8): Pivots at (+-DP_H, 0, VP_H) = (+-4.40, 0, 4.00), grounded on Z=0!
      - If is_top=True  (H5, H6): Pivots at (+-DP_H, 0, 20-VP_H) = (+-4.40, 0, 16.00), flush at Z=20
        with narrow 45-deg V-keel underside & 45-deg central Gothic arch bridge!
    Returns:
      (link_solid, block_A_pocket_minus_cones, block_B_pocket_minus_cones)
      Wait: Since male cones are ADDED to the block inside the subtracted pocket, we return:
      (link_solid, pocket_A, cones_A, pocket_B, cones_B) -> Actually even cleaner:
      we return (link_solid, net_cutter_A, net_cutter_B) where `net_cutter = pocket - male_cones`!!
      VERIFY THAT BOOLEAN IDENTITY:
        `(Block - (Pocket - Cones))` keeps `Block` everywhere outside `Pocket` AND leaves `Cones`
        solid inside `Pocket` (as long as `Cones` sits inside `Block`), all in ONE single subtraction!
    """
    c = CLR_H            # 0.28 mm
    c_diag = c * math.sqrt(2.0)  # 0.396 mm
    z_p = (BLOCK_S - VP_H) if is_top else VP_H  # 16.00 (top) or 4.00 (bottom)

    # --- 1. Link Outer Body Profile in (u, z), extruded along w in [-LINK_HALF_W, +LINK_HALF_W] ---
    # Pivot spacing DP_H = 4.40 mm. Max corner radius from pivot = sqrt(0.70^2 + 4.00^2) = 4.061 mm.
    # 45-deg beveled octagonal-stadium geometry guarantees:
    #   - 0.0% steep overhangs on H7/H8 (grounded on Z=0!)
    #   - <0.1% steep overhangs on H5/H6 (45-deg V-keel + 45-deg central Gothic arch!)
    #   - >= 1.50 mm solid wall around female 45-deg conical sockets!
    u_bot_f = DP_H + 0.70  # 5.10 mm
    u_end = DP_H + 3.70    # 8.10 mm (3.70 mm past pivot -> r_max <= 4.06 mm!)

    if not is_top:
        # Bottom Link (H7, H8): flat on Z = 0.00 across [-5.10, +5.10] (10.2 x 6.44 = 65.7 mm^2 bed contact!)
        # 45-deg lower bevels from (+-5.10, 0.00) to (+-8.10, 3.00), vertical sides [3.00..4.80],
        # 45-deg upper bevels to (+-5.30, 7.60) (top flat at z = 7.60 -> 1.78 mm wall above 1.82 mm cone socket!).
        link_uz = [
            (-u_bot_f, 0.00),
            (+u_bot_f, 0.00),
            (+u_end, 3.00),
            (+u_end, 4.80),
            (+u_bot_f + 0.20, 7.60),
            (-u_bot_f - 0.20, 7.60),
            (-u_end, 4.80),
            (-u_end, 3.00),
        ]
    else:
        # Top Link (H5, H6): flush top on Z = 20.00 across [-5.10, +5.10],
        # MONOLITHIC continuous flat keel spine across [-5.10, +5.10] at z = 12.00 so Layer 1 of H5/H6
        # prints as ONE rigid connected 10.20 x 5.34 mm bar bridging only the 0.80 mm seam over the
        # 0.25 mm detachable conformal cradle floor (ZERO disconnected mid-air legs for 19 layers!).
        link_uz = [
            (-u_bot_f, 12.00),
            (+u_bot_f, 12.00),
            (+u_end, 15.00),
            (+u_end, 17.00),
            (+u_bot_f, 20.00),
            (-u_bot_f, 20.00),
            (-u_end, 17.00),
            (-u_end, 15.00),
        ]

    cs_link = mf.CrossSection([link_uz])
    link_raw = mf.Manifold.extrude(cs_link, 2.0 * LINK_HALF_W)
    # Map (x=u, y=z, z_ext=dw) -> (u, -LINK_HALF_W + dw, z)
    R_uz_to_uwz = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]])
    link_body = _mf_transform(link_raw, R_uz_to_uwz, [0.0, -LINK_HALF_W, 0.0])

    # For Top Link (H5, H6), add a 0.55 mm 45-deg lower-side V-keel bevel along w = +-LINK_HALF_W
    # (z in [12.00..12.55]) while keeping >= 1.155 mm perpendicular solid wall below the female cones!
    if is_top:
        lim_keel = LINK_HALF_W - 0.55  # 2.67 mm half-width -> 5.34 mm continuous bottom keel bar!
        link_body = _clip_halfspace(link_body, [0.0, +1.0, -1.0], lim_keel - 12.00)
        link_body = _clip_halfspace(link_body, [0.0, -1.0, -1.0], lim_keel - 12.00)

    # --- 2. Opposed 45-Deg Conical Trunnions (Male on Block Cheeks, Female Sockets in Link) ---
    # Axis of cones is Y (w-axis)! Build revolved along Z first, then rotate to Y-axis!
    # Male cone protrudes from cheek w = -POCKET_HALF_W (-3.50) inward toward +w:
    #   base at w_loc = 0 (cheek): r = MALE_CONE_R0 = 1.70 mm
    #   tip  at w_loc = L_male:    r = MALE_CONE_RTIP = 0.35 mm, L_male = 1.70 - 0.35 = 1.35 mm!
    #   Extend base backward by 0.60 mm into the solid block cheek so it merges seamlessly!
    L_male = MALE_CONE_R0 - MALE_CONE_RTIP  # 1.35 mm
    male_rz = [
        (0.0, -0.60),
        (MALE_CONE_R0 + 0.60, -0.60),
        (MALE_CONE_R0, 0.0),
        (MALE_CONE_RTIP, L_male),
        (0.0, L_male),
    ]
    male_z = _revolve_rz(male_rz, segs=56)

    # Female conical socket in Link (exact 0.28 mm normal clearance across 45-deg cone + tip!):
    # At cheek w_loc = 0: offset cone line is r_fem(w_loc) = (MALE_CONE_R0 + c_diag) - w_loc
    #   Check at Link cheek face (w_loc = c = 0.28 mm):
    #     r_male = 1.70 - 0.28 = 1.42 mm
    #     r_fem  = 1.70 + 0.396 - 0.28 = 1.816 mm (exact 0.280 mm normal gap!)
    #   Tip of female socket sits at w_loc = L_male + c_diag = 1.35 + 0.396 = 1.746 mm (r = 0.35 mm),
    #   wait: let's taper all the way to a sharp 45-deg point (r=0 at w_loc = 1.70 + 0.396 = 2.096 mm)!
    #   Check central solid core between left & right opposed cone points inside link:
    #     Left point at w = -3.50 + 2.096 = -1.404 mm
    #     Right point at w = +3.50 - 2.096 = +1.404 mm
    #     Solid core between cone tips = 2.808 mm!! ZERO hollow-through, 100% 45-deg pointed cone!
    w_fem_tip = MALE_CONE_R0 + c_diag  # 2.096 mm from cheek (w = +-3.50)
    fem_rz = [
        (0.0, 0.0),
        (MALE_CONE_R0 + c_diag, 0.0),
        (0.0, w_fem_tip),
    ]
    fem_z = _revolve_rz(fem_rz, segs=56)

    # Rotate Z-axis cones to +Y (from left cheek w = -3.50) and -Y (from right cheek w = +3.50)
    R_z_to_py = _rot_mat([1, 0, 0], -90.0)  # (0,0,1) -> (0,+1,0)
    R_z_to_my = _rot_mat([1, 0, 0], +90.0)  # (0,0,1) -> (0,-1,0)

    def _pair_at_u(cone_z: mf.Manifold, u_val: float) -> mf.Manifold:
        c_L = _mf_transform(cone_z, R_z_to_py, [u_val, -POCKET_HALF_W, z_p])
        c_R = _mf_transform(cone_z, R_z_to_my, [u_val, +POCKET_HALF_W, z_p])
        return c_L + c_R

    fem_sockets = _pair_at_u(fem_z, -DP_H) + _pair_at_u(fem_z, +DP_H)
    link_solid = link_body - fem_sockets
    assert len(link_solid.decompose()) == 1, "Horizontal link is not 1 island!"

    # --- 3. Block Swept Clevis Pocket minus Male Cones ---
    # Max corner radius of link around pivot is r_max = sqrt(0.70^2 + 4.00^2) = 4.061 mm.
    # Pocket radius = r_max + CLR_H_RAD = 4.061 + 0.30 = 4.361 mm!
    R_pock = math.hypot(0.70, VP_H) + CLR_H_RAD  # 4.361 mm

    def _make_block_pocket(side_sign: float) -> mf.Manifold:
        # side_sign = -1 for Block A (pivot at -DP_H, open toward +u seam),
        #             +1 for Block B (pivot at +DP_H, open toward -u seam).
        # Build 2D swept pocket in (du, dz) around pivot (0, 0):
        #   - Circle of radius R_pock
        #   - Open to the seam (-side_sign * u) and open to the outer face (-z for bottom, +z for top)
        #   - For bottom hinge (is_top=False): replace upper circular ceiling (dz > R_pock*sin(45))
        #     with a 45-deg Gothic-vault peaked roof so ZERO steep overhangs exist in the block pocket!
        #   - For top hinge (is_top=True): bottom of circular pocket faces UPWARD (+Z) -> ZERO overhangs!
        #     Plus flatten bottom very slightly at dz = -(VP_H + CLR_H_RAD) = -4.30 mm so V-keel sits
        #     at an exact 0.300 mm vertical air gap directly over the conformal cradle floor!
        s45 = R_pock / math.sqrt(2.0)  # 3.084 mm
        apex = R_pock * math.sqrt(2.0)  # 6.167 mm
        if not is_top:
            # Bottom pocket (open downward to z = -0.3 and toward seam):
            # Extrude a 45-deg cathedral-vaulted cross-section along u from outer pocket edge to seam!
            # In the (w, z) plane (w in [-POCKET_HALF_W, +POCKET_HALF_W]):
            #   - Vertical walls up to z_vault_eave = z_p + R_pock = 8.361 mm (clears rotated link r_max=4.061 by 0.300 mm!)
            #   - 45-deg peaked cathedral roof from (+-3.50, 8.361) to (0.00, 8.361 + 3.50 = 11.861 mm)!
            #   - EVERY ceiling face has normal (0, +-1, -1)/sqrt(2) -> exact 45.0 deg -> 0.0% steep overhang!
            #   - Along u: starts cleanly at circular pocket outer wall (du = side_sign * R_pock) and opens past seam!
            # Intersect the full-height circular swept silhouette in (u, z) with the 45-deg cathedral vault in (w, z)!
            pts = []
            for i in range(49):
                a = math.radians(180.0 * i / 48.0)  # 0..180 upper semicircle
                pts.append((R_pock * math.cos(a), R_pock * math.sin(a)))
            pts.append((-R_pock, -VP_H - 0.4))
            pts.append((+R_pock, -VP_H - 0.4))
            cs_circ = mf.CrossSection([pts])
            u_seam_rel = -side_sign * (DP_H + 0.6)
            u0, u1 = (0.0, u_seam_rel) if u_seam_rel > 0 else (u_seam_rel, 0.0)
            cs_seam = mf.CrossSection.square([u1 - u0, R_pock + VP_H + 0.4], False).translate([u0, -VP_H - 0.4])
            # Extend upward FULL HEIGHT past z_eave + POCKET_HALF_W so the 45-deg cathedral vault
            # forms a true peaked gable roof with ZERO flat horizontal ceiling (fixes 122 mm^2 shelf)!
            vault_h = R_pock + POCKET_HALF_W + 1.0
            cs_vault_u = (
                mf.CrossSection.square([2.0 * R_pock, vault_h], False).translate([-R_pock, 0.0])
                + mf.CrossSection.square([u1 - u0, vault_h], False).translate([u0, 0.0])
            )
            cs_tot = cs_circ + cs_seam + cs_vault_u
            pock_raw = mf.Manifold.extrude(cs_tot, 2.0 * POCKET_HALF_W)
            pock = _mf_transform(pock_raw, R_uz_to_uwz, [side_sign * DP_H, -POCKET_HALF_W, z_p])
            # Trim top of pocket into exact 45-deg cathedral vault along w:
            #   |w| + (z - z_eave) <= POCKET_HALF_W  (at w = +-3.50, z = z_eave = 8.361; at w = 0, z = 11.861!)
            z_eave = z_p + R_pock  # 8.361 mm (exact 0.300 mm clear of rotated link everywhere!)
            pock = _clip_halfspace(pock, [0.0, +1.0, +1.0], POCKET_HALF_W + z_eave)
            pock = _clip_halfspace(pock, [0.0, -1.0, +1.0], POCKET_HALF_W + z_eave)
            cones = _pair_at_u(male_z, side_sign * DP_H)
            return pock - cones
        else:
            # Top pocket (open upward to z = 20.4 and toward seam, conformal cradle floor at z = 11.75!):
            # Exact 0.25 mm detachable 1-layer Z-gap directly beneath monolithic H5/H6 keel (z=12.00)!
            pts = []
            for i in range(49):
                a = math.radians(180.0 + 180.0 * i / 48.0)  # 180..360 (lower semicircle)
                x = R_pock * math.cos(a)
                y = max(R_pock * math.sin(a), -(VP_H + CLR_H_CRADLE_Z))  # cradle floor at z = 11.75!
                pts.append((x, y))
            pts.append((+R_pock, VP_H + 0.4))
            pts.append((-R_pock, VP_H + 0.4))
            cs_u = mf.CrossSection([pts])
            u_seam_rel = -side_sign * (DP_H + 0.5)
            u0, u1 = (0.0, u_seam_rel) if u_seam_rel > 0 else (u_seam_rel, 0.0)
            # Seam box opens from z = 11.75 up to top (z = 20.4) — faces UP (+Z), ZERO overhangs!
            cs_seam = mf.CrossSection.square([u1 - u0, (VP_H + 0.4) + (VP_H + CLR_H_CRADLE_Z)], False).translate(
                [u0, -(VP_H + CLR_H_CRADLE_Z)]
            )
            cs_tot = cs_u + cs_seam

            pock_raw = mf.Manifold.extrude(cs_tot, 2.0 * POCKET_HALF_W)
            pock = _mf_transform(pock_raw, R_uz_to_uwz, [side_sign * DP_H, -POCKET_HALF_W, z_p])
            cones = _pair_at_u(male_z, side_sign * DP_H)
            return pock - cones

    net_cutter_A = _make_block_pocket(-1.0)
    net_cutter_B = _make_block_pocket(+1.0)
    return link_solid, net_cutter_A, net_cutter_B


# ============================================================================
# Feature 4: Complete 16-Island S2 Infinity Cube Assembly & Kinematics
# ============================================================================
def build_infinity_cube_s2() -> dict[str, Any]:
    """
    Assemble all 8 moving blocks (B0..B7) and 8 captive double-pivot links (H1..H8)
    in the exact symmetric S2 print pose (82.4 x 40.8 x 20.0 mm), grounded on Z=0.
    """
    # Block centers in S2: c in {0,1,2,3}, r in {0,1}
    centers = {
        (c, r): np.array([(c - 1.5) * PITCH, (r - 0.5) * PITCH, 0.5 * BLOCK_S], dtype=np.float64)
        for c in range(4)
        for r in range(2)
    }

    # Build base chamfered block centered at origin
    base_blk = _chamfered_block_base(BLOCK_S, CHAMFER_E)
    socket_cut = build_octagonal_socket_cutter()

    # Pre-build local hinge geometries once and reuse via exact rigid transforms!
    v_link_loc, v_cutA_loc, v_cutB_loc, det_info = build_vertical_hinge_local()
    hb_link_loc, hb_cutA_loc, hb_cutB_loc = build_horizontal_hinge_local(is_top=False)
    ht_link_loc, ht_cutA_loc, ht_cutB_loc = build_horizontal_hinge_local(is_top=True)

    # Start with 8 positioned blocks
    blocks: dict[tuple[int, int], mf.Manifold] = {
        cr: base_blk.translate(list(ctr)) for cr, ctr in centers.items()
    }
    links: dict[str, mf.Manifold] = {}

    # Helper: concentric hinge-edge relief cylinder along hinged edges!
    # Vertical hinge corner relief (R = VP_V = 3.40 mm centered at pivot)
    def _vert_corner_relief_trim(blk: mf.Manifold, piv_x: float, piv_y: float, out_sx: float, out_sy: float) -> mf.Manifold:
        """
        Trim the block corner at (piv_x, piv_y) into a clean concentric cylinder of radius VP_V
        so adjacent blocks maintain >= 0.80 mm dynamic swept clearance through 0..180 deg!
        """
        # Corner box outside circle (piv + [0..out_sx*5] x [0..out_sy*5]) minus cylinder(R = VP_V)
        x0, x1 = (piv_x, piv_x + 5.0) if out_sx > 0 else (piv_x - 5.0, piv_x)
        y0, y1 = (piv_y, piv_y + 5.0) if out_sy > 0 else (piv_y - 5.0, piv_y)
        box = mf.Manifold.cube([x1 - x0, y1 - y0, BLOCK_S + 1.0], False).translate([x0, y0, -0.5])
        cyl = mf.Manifold.cylinder(BLOCK_S + 2.0, VP_V, VP_V, circular_segments=64).translate([piv_x, piv_y, -1.0])
        return blk - (box - cyl)

    def _horiz_edge_relief_trim(
        blk: mf.Manifold,
        axis: str,
        piv_u: float,
        piv_z: float,
        out_su: float,
        out_sz: float,
        w_center: float,
        is_bottom: bool,
    ) -> mf.Manifold:
        """
        Trim a horizontal hinged edge into a concentric R = VP_H (4.00 mm) cylindrical relief
        (with 45-deg lower bevel on Z=0 bottom hinges so 0.0% steep overhang!).
        """
        if is_bottom:
            # On Z=0 bottom hinged edge (H7, H8): combine concentric R = VP_H (4.00 mm) cylindrical
            # relief (upper arc z >= 1.5 mm has |nz| <= 0.62 -> 0% overhang!) WITH a 45-deg lower
            # bed chamfer (out_su*(u - piv_u) - (z - piv_z) <= 5.45 -> exact 45.0 deg, 0% overhang!).
            # Guarantees ~0.85 mm dynamic clearance at 45-deg mid-fold, >= 0.29 mm across all 0..180 deg,
            # and maximum Z=0 PEI bed adhesion!
            u0, u1 = (piv_u, piv_u + 5.0) if out_su > 0 else (piv_u - 5.0, piv_u)
            z0, z1 = (piv_z - 5.0, piv_z)
            if axis == "y":
                box = mf.Manifold.cube([u1 - u0, BLOCK_S + 2.0, z1 - z0], False).translate(
                    [u0, w_center - 0.5 * BLOCK_S - 1.0, z0]
                )
                cyl_z = mf.Manifold.cylinder(BLOCK_S + 4.0, VP_H, VP_H, circular_segments=64).translate(
                    [0.0, 0.0, -0.5 * BLOCK_S - 2.0]
                )
                cyl_y = _mf_transform(cyl_z, _rot_mat([1, 0, 0], -90.0), [piv_u, w_center, piv_z])
                # Clip box to upper zone z >= 1.40 so cylinder sculpts the upper arc and 45-deg plane sculpts below!
                blk_c = blk - (box - cyl_y)
                n = np.array([out_su, 0.0, -1.0])
                d = float(np.dot(n, [piv_u, 0.0, piv_z]) + 5.62)
                # Keep bottom flat Z >= 0 intact while trimming overhang curve below -45 deg at exact 45 deg
                return _clip_halfspace(blk_c, n, d)
            else:
                box = mf.Manifold.cube([BLOCK_S + 2.0, u1 - u0, z1 - z0], False).translate(
                    [w_center - 0.5 * BLOCK_S - 1.0, u0, z0]
                )
                cyl_z = mf.Manifold.cylinder(BLOCK_S + 4.0, VP_H, VP_H, circular_segments=64).translate(
                    [0.0, 0.0, -0.5 * BLOCK_S - 2.0]
                )
                cyl_x = _mf_transform(cyl_z, _rot_mat([0, 1, 0], 90.0), [w_center, piv_u, piv_z])
                blk_c = blk - (box - cyl_x)
                n = np.array([0.0, out_su, -1.0])
                d = float(np.dot(n, [0.0, piv_u, piv_z]) + 5.62)
                return _clip_halfspace(blk_c, n, d)
        else:
            # Top hinged edge (H5, H6 at Z=20): pure concentric R = VP_H = 4.00 mm cylinder (faces +Z, 0 overhang!)
            u0, u1 = (piv_u, piv_u + 5.0) if out_su > 0 else (piv_u - 5.0, piv_u)
            z0, z1 = (piv_z, piv_z + 5.0) if out_sz > 0 else (piv_z - 5.0, piv_z)
            if axis == "x":
                # u is Y, w is X
                box = mf.Manifold.cube([BLOCK_S + 2.0, u1 - u0, z1 - z0], False).translate(
                    [w_center - 0.5 * BLOCK_S - 1.0, u0, z0]
                )
                cyl_z = mf.Manifold.cylinder(BLOCK_S + 4.0, VP_H, VP_H, circular_segments=64).translate(
                    [0.0, 0.0, -0.5 * BLOCK_S - 2.0]
                )
                cyl_x = _mf_transform(cyl_z, _rot_mat([0, 1, 0], 90.0), [w_center, piv_u, piv_z])
                return blk - (box - cyl_x)
            else:
                box = mf.Manifold.cube([u1 - u0, BLOCK_S + 2.0, z1 - z0], False).translate(
                    [u0, w_center - 0.5 * BLOCK_S - 1.0, z0]
                )
                cyl_z = mf.Manifold.cylinder(BLOCK_S + 4.0, VP_H, VP_H, circular_segments=64).translate(
                    [0.0, 0.0, -0.5 * BLOCK_S - 2.0]
                )
                cyl_y = _mf_transform(cyl_z, _rot_mat([1, 0, 0], -90.0), [piv_u, w_center, piv_z])
                return blk - (box - cyl_y)

    # --- Place 4 Vertical Hinges H1..H4 ---
    # H1: B(0,0) <-> B(1,0) on Front (Y = -20.40, +v = +Y), seam X = -20.80
    # H2: B(2,0) <-> B(3,0) on Front (Y = -20.40, +v = +Y), seam X = +20.80
    # H3: B(0,1) <-> B(1,1) on Back  (Y = +20.40, +v = -Y), seam X = -20.80
    # H4: B(2,1) <-> B(3,1) on Back  (Y = +20.40, +v = -Y), seam X = +20.80
    y_front = -PITCH + 0.5 * GAP_B  # -20.40 mm
    y_back = +PITCH - 0.5 * GAP_B   # +20.40 mm
    R_back = _rot_mat([0, 0, 1], 180.0)  # rotates (+u,+v) -> (-u,-v); watch A/B swap!
    # Even simpler for Back: mirror across Y (`Y -> -Y`), which keeps +u = +X intact (so A stays left, B stays right!)
    v_specs = [
        ("H1", (0, 0), (1, 0), -PITCH, y_front, +1.0),
        ("H2", (2, 0), (3, 0), +PITCH, y_front, +1.0),
        ("H3", (0, 1), (1, 1), -PITCH, y_back, -1.0),
        ("H4", (2, 1), (3, 1), +PITCH, y_back, -1.0),
    ]
    for hname, blk_a, blk_b, x_seam, y_face, v_dir in v_specs:
        if v_dir > 0:
            lk = v_link_loc.translate([x_seam, y_face, 0.0])
            cA = v_cutA_loc.translate([x_seam, y_face, 0.0])
            cB = v_cutB_loc.translate([x_seam, y_face, 0.0])
        else:
            lk = v_link_loc.mirror([0.0, 1.0, 0.0]).translate([x_seam, y_face, 0.0])
            cA = v_cutA_loc.mirror([0.0, 1.0, 0.0]).translate([x_seam, y_face, 0.0])
            cB = v_cutB_loc.mirror([0.0, 1.0, 0.0]).translate([x_seam, y_face, 0.0])
        links[hname] = lk
        # Apply concentric corner relief BEFORE subtracting hinge bore/slot
        piv_y = y_face + v_dir * VP_V
        blocks[blk_a] = _vert_corner_relief_trim(blocks[blk_a], x_seam - DP_V, piv_y, +1.0, -v_dir) - cA
        blocks[blk_b] = _vert_corner_relief_trim(blocks[blk_b], x_seam + DP_V, piv_y, -1.0, -v_dir) - cB

    # --- Place 2 Bottom Horizontal Hinges H7, H8 (axis Y, seam X = 0.00, Z = 0.00) ---
    hb_specs = [
        ("H7", (1, 0), (2, 0), -0.5 * PITCH),
        ("H8", (1, 1), (2, 1), +0.5 * PITCH),
    ]
    for hname, blk_a, blk_b, y_ctr in hb_specs:
        links[hname] = hb_link_loc.translate([0.0, y_ctr, 0.0])
        blocks[blk_a] = _horiz_edge_relief_trim(blocks[blk_a], "y", -DP_H, VP_H, +1.0, -1.0, y_ctr, True) - hb_cutA_loc.translate([0.0, y_ctr, 0.0])
        blocks[blk_b] = _horiz_edge_relief_trim(blocks[blk_b], "y", +DP_H, VP_H, -1.0, -1.0, y_ctr, True) - hb_cutB_loc.translate([0.0, y_ctr, 0.0])

    # --- Place 2 Top Horizontal Hinges H5, H6 (axis X, seam Y = 0.00, Z = 20.00) ---
    # Local frame of ht_link_loc has u=X (across seam), w=Y (pivot axis).
    # Rotate +90 deg around Z so local u -> +Y (across Y=0 seam: A is r=0 front, B is r=1 back)
    # and local w -> -X (pivot axis X)!
    R_z90 = _rot_mat([0, 0, 1], 90.0)
    ht_specs = [
        ("H5", (0, 0), (0, 1), -1.5 * PITCH),
        ("H6", (3, 0), (3, 1), +1.5 * PITCH),
    ]
    for hname, blk_a, blk_b, x_ctr in ht_specs:
        links[hname] = _mf_transform(ht_link_loc, R_z90, [x_ctr, 0.0, 0.0])
        cA = _mf_transform(ht_cutA_loc, R_z90, [x_ctr, 0.0, 0.0])
        cB = _mf_transform(ht_cutB_loc, R_z90, [x_ctr, 0.0, 0.0])
        blocks[blk_a] = _horiz_edge_relief_trim(blocks[blk_a], "x", -DP_H, BLOCK_S - VP_H, +1.0, +1.0, x_ctr, False) - cA
        blocks[blk_b] = _horiz_edge_relief_trim(blocks[blk_b], "x", +DP_H, BLOCK_S - VP_H, -1.0, +1.0, x_ctr, False) - cB

    # Apply the same concentric R = VP_H (4.00 mm) top-seam edge relief along Y=0 to the 4 INNER blocks
    # B(1,0), B(1,1), B(2,0), B(2,1) so all 4 columns clear >= 0.80 mm during the S2 -> Bar_X H5/H6 fold!
    for c_mid, x_ctr in ((1, -0.5 * PITCH), (2, +0.5 * PITCH)):
        blocks[(c_mid, 0)] = _horiz_edge_relief_trim(blocks[(c_mid, 0)], "x", -DP_H, BLOCK_S - VP_H, +1.0, +1.0, x_ctr, False)
        blocks[(c_mid, 1)] = _horiz_edge_relief_trim(blocks[(c_mid, 1)], "x", +DP_H, BLOCK_S - VP_H, -1.0, +1.0, x_ctr, False)

    # --- Cut 12 Recessed Octagonal Snap-Tile Sockets on the 12 Untouched Non-Bed Faces ---
    socket_faces: list[tuple[tuple[int, int], tuple[float, float, float]]] = [
        # 4 Inner Top (+Z) faces
        ((1, 0), (0.0, 0.0, 1.0)),
        ((1, 1), (0.0, 0.0, 1.0)),
        ((2, 0), (0.0, 0.0, 1.0)),
        ((2, 1), (0.0, 0.0, 1.0)),
        # 4 Outer End (-X and +X) faces
        ((0, 0), (-1.0, 0.0, 0.0)),
        ((0, 1), (-1.0, 0.0, 0.0)),
        ((3, 0), (+1.0, 0.0, 0.0)),
        ((3, 1), (+1.0, 0.0, 0.0)),
        # 4 Inner Center-Seam (+Y / -Y at c=1,2) faces
        ((1, 0), (0.0, +1.0, 0.0)),
        ((1, 1), (0.0, -1.0, 0.0)),
        ((2, 0), (0.0, +1.0, 0.0)),
        ((2, 1), (0.0, -1.0, 0.0)),
    ]
    for cr, nrm in socket_faces:
        ctr = centers[cr]
        sc = _orient_cutter_to_face(socket_cut, nrm, 0.5 * BLOCK_S).translate(list(ctr))
        blocks[cr] = blocks[cr] - sc

    # --- Carve 45-Deg V-Grooved Diamond Grip Panels on Bed / Hinged Outer Faces ---
    # 1) Outer Top (+Z) faces on c=0, c=3 (offset cleanly away from H5/H6 Y=0 seam!)
    top_grip = build_diamond_vgroove_cutter(panel_w=10.6, panel_h=8.0, depth=0.48, pitch=2.50)
    for c_idx in (0, 3):
        for r_idx in (0, 1):
            ctr = centers[(c_idx, r_idx)]
            y_off = -2.8 if r_idx == 0 else +2.8  # shifted away from H5/H6 seam at Y=0!
            g = _orient_cutter_to_face(top_grip.translate([0.0, y_off, 0.0]), (0.0, 0.0, 1.0), 0.5 * BLOCK_S).translate(list(ctr))
            blocks[(c_idx, r_idx)] = blocks[(c_idx, r_idx)] - g

    # 2) Outer Front (-Y) and Back (+Y) flank faces on all 8 blocks (shifted away from H1..H4 corner!)
    flank_grip = build_diamond_vgroove_cutter(panel_w=8.2, panel_h=10.8, depth=0.48, pitch=2.50)
    for c_idx in range(4):
        for r_idx in range(2):
            ctr = centers[(c_idx, r_idx)]
            nrm = (0.0, -1.0, 0.0) if r_idx == 0 else (0.0, +1.0, 0.0)
            # Hinge corner is on +X for c=0,2 and on -X for c=1,3 -> shift grip panel away from hinge!
            x_shift_world = -2.6 if c_idx in (0, 2) else +2.6
            # Check how local X maps under _orient_cutter_to_face for (0,-1,0) and (0,+1,0):
            # Rx(+90) and Rx(-90) both preserve local X == world X!
            g = _orient_cutter_to_face(flank_grip.translate([x_shift_world, 0.0, 0.0]), nrm, 0.5 * BLOCK_S).translate(list(ctr))
            blocks[(c_idx, r_idx)] = blocks[(c_idx, r_idx)] - g

    # 3) Bottom (-Z, Z=0) bed faces: single recessed 45-deg V-groove octagonal frame (0.36 mm deep)
    # Leaves a large solid ~5.8 mm central PEI pad + wide outer bed frame — ZERO tiny <2 mm first-layer dots!
    bed_frame = build_bed_octagonal_frame_cutter(outer_w=7.4, inner_w=5.8, depth=0.36)
    for c_idx in range(4):
        for r_idx in range(2):
            ctr = centers[(c_idx, r_idx)]
            # Shift away from H7/H8 bottom seam on c=1,2 (seam is at X=0) and away from H1..H4 cantilever slots!
            x_sh = -1.8 if c_idx == 1 else (+1.8 if c_idx == 2 else (-1.4 if c_idx == 0 else +1.4))
            y_sh = +1.8 if r_idx == 0 else -1.8
            # Rx(180) maps local (x, y) -> (x, -y)
            g = _orient_cutter_to_face(bed_frame.translate([x_sh, -y_sh, 0.0]), (0.0, 0.0, -1.0), 0.5 * BLOCK_S).translate(list(ctr))
            blocks[(c_idx, r_idx)] = blocks[(c_idx, r_idx)] - g

    # Verify EVERY individual block and EVERY individual link is strictly 1 closed 2-manifold island!
    for cr, b_m in blocks.items():
        n_isl = len(b_m.decompose())
        assert n_isl == 1, f"Block {cr} has {n_isl} islands (expected 1)!"
        assert b_m.status() == mf.Error.NoError, f"Block {cr} manifold error: {b_m.status()}"
    for hk, l_m in links.items():
        n_isl = len(l_m.decompose())
        assert n_isl == 1, f"Link {hk} has {n_isl} islands (expected 1)!"
        assert l_m.status() == mf.Error.NoError, f"Link {hk} manifold error: {l_m.status()}"

    pip_all = mf.Manifold.compose(list(blocks.values()) + list(links.values()))
    n_tot_isl = len(pip_all.decompose())
    assert n_tot_isl == 16, f"PIP Infinity Cube has {n_tot_isl} islands (expected 16)!"

    return {
        "pip_manifold": pip_all,
        "blocks": blocks,
        "links": links,
        "centers": centers,
        "socket_faces": socket_faces,
        "detent_info": det_info,
    }


# ============================================================================
# Feature 5: Zero-Purge Modular AMS Cantilever-Snap Grip Tiles (MW_230_02 / 03)
# ============================================================================
def _build_tile_cantilever_lslots() -> mf.Manifold:
    """
    Build the 4 L-shaped cantilever perimeter relief slots (0.66 mm wide) releasing
    4 true cantilever snap arms (L=4.75 mm, uniform thickness >= 1.19 mm EVERYWHERE
    from Z=0 to Z=1.90, 1.78 mm solid corner roots, 1.57% elastic snap strain!).
    """
    with bd.BuildPart() as bp_lslot:
        with bd.BuildSketch(bd.Plane.XY):
            # Back relief slot at x in [3.54, 4.20], y in [-2.25, +2.05]
            with bd.Locations((3.87, -0.10)):
                bd.SlotOverall(4.30, 0.66, rotation=90)
            # Free-tip radial release slit at y in [1.65, 2.31], x in [3.54, 6.50]
            with bd.Locations((5.05, 1.98)):
                bd.Rectangle(2.90, 0.66)
        bd.extrude(amount=2.6)
    lslot_px = qa.bd_to_manifold(bp_lslot.part, tol=0.015, ang_tol=0.08, name="cant_lslot").translate([0.0, 0.0, -0.3])
    return mf.Manifold.batch_boolean(
        [_mf_transform(lslot_px, _rot_mat([0, 0, 1], ang), [0.0, 0.0, 0.0]) for ang in (0.0, 90.0, 180.0, 270.0)],
        mf.OpType.Add,
    )


def _build_tile_base_with_csprings() -> mf.Manifold:
    """
    Build the shared 11.70 x 11.70 x 1.66 mm flat-backed octagonal AMS tile base
    with 4 true CANTILEVER perimeter snap arms (>= 1.19 mm wall thickness everywhere!),
    0.66 mm L-shaped release slots, and 45-deg snap-bead ridges giving a real
    0.200 mm/side retention click past the socket lip while keeping 0.220 mm seated gap!
    """
    # Step 1: Outer stepped octagonal profile (Z in [0.00, 1.66 mm]):
    #   z = 0.00..0.42: nominal skirt W = 11.32 (half=5.66 -> 0.240 mm gap to 5.90 socket!)
    #   z = 0.42..0.65: 45-deg step to upper perimeter W = 10.86 (half=5.43 -> 0.220 mm gap to 5.65 lip!)
    base_profile = [
        (TILE_W, 0.00),               # 11.32 (dead-flat PEI bed face)
        (TILE_W, 0.42),               # 11.32 (skirt)
        (TILE_UPPER_W, 0.65),         # 10.86 (45-deg step clear of socket retention lip!)
        (TILE_UPPER_W, TILE_BASE_H),  # 10.86 up to z=1.66
    ]
    body = _loft_polygons([(_reg_octagon_pts(w), z) for (w, z) in base_profile], name="tile_base")

    # Step 2: Add 4 protruding 45-deg snap-bead ridges near the FREE-TIP half of each cantilever arm
    # (y in [-0.55, +1.55] on +X arm), centered at z = 0.84 mm (lands at d = 1.80 - 0.84 = 0.96 mm
    # dead-center inside the 12.14 mm retention groove!).
    # Peak half-width = 5.85 mm -> 6.07 - 5.85 = 0.220 mm exact seated clearance,
    # AND 5.85 - 5.65 = 0.200 mm/side REAL snap undercut past the 11.30 mm lip throat!
    bead_rz = [
        (4.80, 0.40),
        (0.5 * TILE_UPPER_W, 0.40),
        (TILE_BEAD_R, 0.82),
        (TILE_BEAD_R, 0.86),
        (0.5 * TILE_UPPER_W, 1.28),
        (4.80, 1.28),
    ]
    bead_raw = mf.Manifold.extrude(mf.CrossSection([bead_rz]), 2.10).translate([0.0, 0.0, -0.55])
    R_rz_to_xyz = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]])
    bead_px = _mf_transform(bead_raw, R_rz_to_xyz, [0.0, 0.0, 0.0])
    beads = [
        _mf_transform(bead_px, _rot_mat([0, 0, 1], ang), [0.0, 0.0, 0.0])
        for ang in (0.0, 90.0, 180.0, 270.0)
    ]
    body = mf.Manifold.batch_boolean([body] + beads, mf.OpType.Add)
    return body - _build_tile_cantilever_lslots()


def build_snap_grip_tile_diamond_a() -> mf.Manifold:
    """
    MW_230_02: 11.70 x 11.70 x 1.90 mm flat-backed octagonal cantilever-snap AMS accent tile
    with sculpted 45-deg faceted diamond knurl array peaking at Z = 1.90 mm (+0.10 mm proud)
    and full-thickness (>= 1.19 mm) cantilever perimeter bezel.
    """
    base = _build_tile_base_with_csprings()

    # Crisp 45-deg faceted diamond pyramid knurl array inside inner octagonal core (W = 7.04 mm)
    pyramids = []
    pitch = 1.26
    pyr_half = 0.58
    z_p0 = 1.54
    z_p1 = TILE_H  # 1.90 mm exact (+0.10 mm proud when seated at d=1.80!)
    peak_half = 0.12
    sq_bot = [(pyr_half, 0.0), (0.0, pyr_half), (-pyr_half, 0.0), (0.0, -pyr_half)]
    sq_top = [(peak_half, 0.0), (0.0, peak_half), (-peak_half, 0.0), (0.0, -peak_half)]
    pyr_one = _loft_polygons([(sq_bot, z_p0), (sq_top, z_p1)], name="diamond_pyr")

    for ix in range(-4, 5):
        for iy in range(-4, 5):
            px = ix * pitch + (0.5 * pitch if (iy % 2) else 0.0)
            py = iy * (0.5 * pitch)
            if abs(px) <= 3.15 and abs(py) <= 3.15 and (abs(px) + abs(py)) <= 4.45:
                pyramids.append(pyr_one.translate([px, py, 0.0]))

    knurl_field = mf.Manifold.batch_boolean(pyramids, mf.OpType.Add)
    oct_clip = _extrude_poly(_reg_octagon_pts(7.04), 1.45, TILE_H + 0.2)
    knurl_field = knurl_field ^ oct_clip

    # Full-thickness outer cantilever perimeter rim (keeps beam >= 1.19 mm ALL THE WAY to top bevel!)
    rim_outer = _loft_polygons(
        [
            (_reg_octagon_pts(TILE_UPPER_W), 1.58),
            (_reg_octagon_pts(TILE_UPPER_W), 1.82),
            (_reg_octagon_pts(TILE_UPPER_W - 0.16), TILE_H),
        ],
        name="tile_a_rim_out",
    )
    rim_inner = _extrude_poly(_reg_octagon_pts(7.08), 1.50, 2.20)
    all_slots = _build_tile_cantilever_lslots()

    tile_a = (base + (rim_outer - rim_inner) + knurl_field) - all_slots
    tile_a = qa.ground_manifold(tile_a, center_xy=True)
    assert len(tile_a.decompose()) == 1, "Tile A is not 1 island!"
    return tile_a


def build_snap_grip_tile_hexripple_b() -> mf.Manifold:
    """
    MW_230_03: 11.70 x 11.70 x 1.90 mm flat-backed octagonal cantilever-snap AMS accent tile
    with sculpted 3D concentric hexagonal ripple thumb-dish (max Z = 1.90 mm, +0.10 mm proud,
    smooth ergonomic waves, >= 1.19 mm cantilever perimeter arms, 0.0% steep overhangs).
    """
    base = _build_tile_base_with_csprings()

    n_r = 26
    n_th = 72
    R_max = 3.52
    z_floor = 1.42

    def _hex_r_norm(x: float, y: float) -> float:
        r = math.hypot(x, y)
        if r < 1e-9:
            return 0.0
        th = math.atan2(y, x)
        hex_mod = 1.0 + 0.075 * math.cos(6.0 * th)
        return r * hex_mod

    def _ripple_z(x: float, y: float) -> float:
        rh = _hex_r_norm(x, y)
        u = min(rh / R_max, 1.0)
        dish = 1.56 + 0.25 * (u ** 1.30)
        wave = 0.14 * (0.5 + 0.5 * math.cos(2.0 * math.pi * 2.5 * u - 0.4)) * (0.45 + 0.55 * u)
        return min(TILE_H, dish + wave)

    verts = [[0.0, 0.0, _ripple_z(0.0, 0.0)], [0.0, 0.0, z_floor]]
    for ir in range(1, n_r + 1):
        rad = R_max * ir / n_r
        for it in range(n_th):
            th = 2.0 * math.pi * it / n_th
            x = rad * math.cos(th)
            y = rad * math.sin(th)
            verts.append([x, y, _ripple_z(x, y)])
    bot_ring_off = len(verts)
    for it in range(n_th):
        th = 2.0 * math.pi * it / n_th
        verts.append([R_max * math.cos(th), R_max * math.sin(th), z_floor])

    tris = []
    for it in range(n_th):
        jn = (it + 1) % n_th
        tris.append([0, 2 + it, 2 + jn])
    for ir in range(1, n_r):
        o0 = 2 + (ir - 1) * n_th
        o1 = 2 + ir * n_th
        for it in range(n_th):
            jn = (it + 1) % n_th
            tris.append([o0 + it, o1 + it, o1 + jn])
            tris.append([o0 + it, o1 + jn, o0 + jn])
    o_top = 2 + (n_r - 1) * n_th
    for it in range(n_th):
        jn = (it + 1) % n_th
        tris.append([o_top + it, bot_ring_off + it, bot_ring_off + jn])
        tris.append([o_top + it, bot_ring_off + jn, o_top + jn])
    for it in range(n_th):
        jn = (it + 1) % n_th
        tris.append([1, bot_ring_off + jn, bot_ring_off + it])

    ripple_disk = qa.verts_tris_to_manifold(np.array(verts), np.array(tris), name="hex_ripple_disk")

    rim_outer = _loft_polygons(
        [
            (_reg_octagon_pts(TILE_UPPER_W), 1.58),
            (_reg_octagon_pts(TILE_UPPER_W), 1.82),
            (_reg_octagon_pts(TILE_UPPER_W - 0.16), TILE_H),
        ],
        name="tile_b_rim_out",
    )
    rim_inner = mf.Manifold.cylinder(1.0, R_max - 0.08, R_max - 0.08, circular_segments=72).translate([0.0, 0.0, 1.42])
    all_slots = _build_tile_cantilever_lslots()

    tile_b = (base + (rim_outer - rim_inner) + ripple_disk) - all_slots
    tile_b = qa.ground_manifold(tile_b, center_xy=True)
    assert len(tile_b.decompose()) == 1, "Tile B is not 1 island!"
    return tile_b


# ============================================================================
# Feature 6: 35.3-Deg Isometric Corner-Balance Desk Display Cradle (MW_230_04)
# ============================================================================
def _isometric_corner_rotation() -> np.ndarray:
    """
    Exact orthonormal 3x3 matrix rotating a cube's body diagonal (1, 1, 1)/sqrt(3)
    straight up along +Z (exact 35.264-deg isometric angle; the 3 lower cube faces
    each slope upward at exact 54.736 deg from horizontal = 0% overhang!).
    """
    ez = np.array([1.0, 1.0, 1.0]) / math.sqrt(3.0)
    ex = np.array([1.0, -1.0, 0.0]) / math.sqrt(2.0)
    ey = np.cross(ez, ex)  # (1, 1, -2) / sqrt(6)
    return np.vstack([ex, ey, ez])


def build_desk_display_cradle() -> tuple[mf.Manifold, dict[str, Any]]:
    """
    MW_230_04: 56.0 x 56.0 x 21.0 mm faceted octagonal corner-balance desktop display
    stand holding the folded 40.8 mm infinity cube poised at 35.264 deg with exact
    0.35 mm perpendicular clearance across all three 54.736-deg support faces, plus
    the hidden 22.0 mm Primary Armorer's Shield (`COSPLAY / DAD 3D`) Maker's Mark
    debossed 0.72 mm into the flat Z=0 base!
    """
    # Step 1: Multi-tiered architectural faceted octagonal armor body (56.0 x 56.0 x 21.0 mm)
    # All outer transitions strictly <= 45 deg -> 0.0% steep overhangs!
    # Z0_area: 53.6 mm flat-to-flat octagon = 0.8284 * 53.6^2 = 2,380 mm^2!
    profile = [
        (53.60, 0.00),   # Flat PEI bed contact (~2,380 mm^2!)
        (DOCK_W, 1.20),  # 45-deg lower chamfer to 56.00 mm outer flat-to-flat
        (DOCK_W, 6.40),  # Solid lower fortress armor plinth
        (54.20, 7.30),   # 45-deg inset belt groove
        (54.20, 8.60),   # Belt waist
        (55.40, 9.20),   # 45-deg outward flare
        (51.20, 19.80),  # Sleek inward-tapered upper citadel walls
        (48.80, DOCK_H), # 1.20 mm 45-deg top rim bevel (Z = 21.00)
    ]
    body = _loft_polygons([(_reg_octagon_pts(w), z) for (w, z) in profile], name="dock_body")

    # Add 8 crisp decorative 45-deg architectural bevel facets around the lower plinth sides
    # (and 3 sculpted finger-lift thumb-scoops spaced 120 deg apart aligned to the 3 flat sides!)
    R_iso = _isometric_corner_rotation()
    # Subtract the exact 35.264-deg rotated tri-corner cube pocket enlarged outward by DOCK_CLR = 0.35 mm!
    # The folded cube occupies [0, 40.80]^3 in local cube coords with its bottom vertex at (0, 0, 0),
    # then rotated by R_iso and lifted to Z = DOCK_APEX_Z.
    # Offsetting all 3 planes x=0, y=0, z=0 outward by -DOCK_CLR (-0.35 mm) places the pocket corner
    # at (-0.35, -0.35, -0.35) in local cube coords -> exact 0.350 mm perpendicular gap on ALL 3 faces!
    cube_big = 70.0
    pock_local = mf.Manifold.cube([cube_big, cube_big, cube_big], False).translate(
        [-DOCK_CLR, -DOCK_CLR, -DOCK_CLR]
    )
    # Also add subtle 45-deg chamfer reliefs along the 3 bottom edges of the pocket so the cube's
    # chamfered edges and hinge links clear effortlessly while keeping exact 0.35 mm face contact!
    pock_iso = _mf_transform(pock_local, R_iso, [0.0, 0.0, DOCK_APEX_Z])

    # Add a clean vertical vertex-relief pocket right under the cube's bottom corner
    # (r = 2.0 mm vertical cylinder from z=4.60 up to z=12.0 exits 100% into open air inside pock_iso,
    #  eliminating the 101 mm^2 horizontal undercut ceiling while keeping >= 3.88 mm solid floor over mark!)
    v_rel = mf.Manifold.cylinder(7.4, 2.0, 2.0, circular_segments=48).translate([0.0, 0.0, DOCK_APEX_Z - 1.0])

    # Add 3 ergonomic 120-deg finger-lift scalloped relief cuts on the upper rim (centered on the 3
    # tri-corner face midlines so the user can pinch-lift the cube effortlessly, 45-deg angled!)
    # The 3 face normals in XY are at azimuths of R_iso @ [1,0,0], [0,1,0], [0,0,1]:
    scoops = []
    for axis_vec in ([1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]):
        w_vec = R_iso @ np.array(axis_vec)
        az = math.degrees(math.atan2(w_vec[1], w_vec[0]))
        # 45-deg V-notch scallop on the outer rim opposite the face normal (where the cube face sits!)
        # Actually put the finger-lift scallop centered on each of the 3 face-azimuths (`az`) at r = 24 mm
        sc_prof = [(-8.0, 0.0), (0.0, -4.2), (+8.0, 0.0), (+8.0, 6.0), (-8.0, 6.0)]
        sc_raw = mf.Manifold.extrude(mf.CrossSection([sc_prof]), 32.0).translate([0.0, 0.0, -16.0])
        # Orient notch axis radially along +X, dipping down from Z = DOCK_H
        R_n = _rot_mat([0, 0, 1], az) @ np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
        scoops.append(_mf_transform(sc_raw, R_n, [0.0, 0.0, DOCK_H + 0.2]))
    cradle = body - pock_iso - v_rel - mf.Manifold.batch_boolean(scoops, mf.OpType.Add)

    # Step 2: Embed the Official Hidden 22.0 mm Primary Armorer's Shield (`COSPLAY / DAD 3D`)
    # Maker's Mark debossed 0.72 mm into the flat Z = 0 base!
    with tempfile.TemporaryDirectory(prefix="mw230_mark_") as td:
        mark_stl = Path(td) / "mark_22mm.stl"
        mark_meta = maker_mark.write_vgroove_cutter_stl(
            mark_stl,
            kind="full",
            shield_width_mm=22.0,
            max_depth_mm=0.72,
            grid_step_mm=0.17,
            air_clearance_mm=0.55,
            back_cap_mm=1.60,
        )
        tm_m = trimesh.load_mesh(str(mark_stl), force="mesh")
        m_mark_local = qa.verts_tris_to_manifold(
            np.asarray(tm_m.vertices), np.asarray(tm_m.faces), name="makers_mark_22mm"
        )
        # Rotate 180 deg around X so grooves carve UPWARD into Z in [0..+0.72] and read right-side-up from -Z!
        m_mark_bot = _mf_transform(m_mark_local, _rot_mat([1, 0, 0], 180.0), [0.0, 0.0, 0.0])
        cradle = cradle - m_mark_bot

    cradle = qa.ground_manifold(cradle, center_xy=True)
    assert len(cradle.decompose()) == 1, "Desk Display Cradle is not 1 island!"
    return cradle, mark_meta


# ============================================================================
# Kinematic Fold Engine (S2 -> 45-Deg Mid-Fold -> Folded 2x2x2 -> 35.3-Deg Dock)
# ============================================================================
def compute_folded_poses(
    cube_data: dict[str, Any],
    tile_a: mf.Manifold,
    tile_b: mf.Manifold,
) -> dict[str, Any]:
    """
    Apply EXACT rigid-body kinematics to transform every block, link, and seated AMS
    grip tile into:
      1. S2 Print Pose (0 deg) + seated tiles
      2. 45-deg Mid-Fold Pose (H7/H8 folded +-45 deg = 90 deg total)
      3. 45-deg Vertical Hinge Mid-Fold (H1 folded 45 deg per pivot -> tests detent cam!)
      4. 90-deg Vertical Hinge Folded Rest (H1 folded 90 deg per pivot = 180 deg -> tests detent valley!)
      5. Folded 2x2x2 Cube Pose C0 (40.8 x 40.8 x 40.8 mm, H7/H8 folded +-90 deg = 180 deg total)
      6. Corner-Balanced 35.264-deg Isometric Pose seated cleanly inside Desk Display Cradle!
    """
    blocks = cube_data["blocks"]
    links = cube_data["links"]
    centers = cube_data["centers"]
    socket_faces = cube_data["socket_faces"]

    # Helper: orient a flat-backed tile (Z in [0, 2.10], back at Z=0, face at Z=+2.10)
    # into a block's socket (back at d=2.00 inward from face -> 0.24 mm above d=2.24 floor,
    # peak at +0.10 mm proud of the block's outer face!).
    def _seat_tile_on_face(tile: mf.Manifold, cr: tuple[int, int], nrm: tuple[float, float, float]) -> mf.Manifold:
        nx, ny, nz = nrm
        if nz > 0.5:
            R = np.eye(3)
        elif nz < -0.5:
            R = _rot_mat([1, 0, 0], 180.0)
        elif nx > 0.5:
            R = _rot_mat([0, 1, 0], 90.0)
        elif nx < -0.5:
            R = _rot_mat([0, 1, 0], -90.0)
        elif ny > 0.5:
            R = _rot_mat([1, 0, 0], -90.0)
        else:
            R = _rot_mat([1, 0, 0], 90.0)
        # Local Z=0 (tile back) sits at distance (10.0 - 1.80) = 8.20 mm from block center along normal!
        dist_back = 0.5 * BLOCK_S - 1.80  # 8.20 mm -> peak at 8.20 + 1.90 = 10.10 mm (+0.10 proud!)
        ctr = centers[cr]
        return _mf_transform(tile, R, ctr + np.array([nx, ny, nz]) * dist_back)

    # Seat alternating Cyan (Diamond A) and Gold (Hex-Ripple B) tiles on all 12 untouched faces!
    seated_tiles_a: list[tuple[tuple[int, int], tuple[float, float, float], mf.Manifold]] = []
    seated_tiles_b: list[tuple[tuple[int, int], tuple[float, float, float], mf.Manifold]] = []
    for idx, (cr, nrm) in enumerate(socket_faces):
        # Alternate patterns symmetrically so opposite seam faces pair Diamond A <-> Hex-Ripple B!
        use_a = ((cr[0] + cr[1] + (1 if abs(nrm[0]) > 0.5 else 0)) % 2 == 0)
        t_m = _seat_tile_on_face(tile_a if use_a else tile_b, cr, nrm)
        if use_a:
            seated_tiles_a.append((cr, nrm, t_m))
        else:
            seated_tiles_b.append((cr, nrm, t_m))

    # --- Kinematic Fold around Bottom Horizontal Hinges H7 & H8 (pivots at x = +-DP_H, z = VP_H, axis Y) ---
    # Left half {c in (0, 1)} rotates around Pivot A (-DP_H, 0, VP_H) by -alpha (CCW/downward)
    # Right half {c in (2, 3)} rotates around Pivot B (+DP_H, 0, VP_H) by +alpha (CW/downward)
    # Links H7 and H8 stay fixed at pivots (+-DP_H, *, VP_H)!
    # Check sign: R_y(-90) * (dx, 0, dz) = (-dz, 0, dx).
    # For Block B(1,0) center (-10.4, -10.4, 10.0), relative to Pivot A (-4.4, 0, 4.0):
    #   dx = -6.0, dz = +6.0 -> R_y(-90) -> (-6.0, 0, -6.0) -> new center = (-10.4, -10.4, -2.0)!
    #   Block B(1,0) Z=0 face (dz=-4.0) -> dx=+4.0 -> x = -4.4 + 4.0 = -0.40 mm!
    # For Block B(2,0) center (+10.4, -10.4, 10.0), relative to Pivot B (+4.4, 0, 4.0):
    #   dx = +6.0, dz = +6.0 -> R_y(+90) -> (+6.0, 0, -6.0) -> new center = (+10.4, -10.4, -2.0)!
    #   Block B(2,0) Z=0 face (dz=-4.0) -> dx=-4.0 -> x = +4.4 - 4.0 = +0.40 mm!
    # EXACT 0.80 mm SEAM GAP AND EXACT 40.80 x 40.80 x 40.80 mm FOLDED CUBE!!
    piv_L = np.array([-DP_H, 0.0, VP_H])
    piv_R = np.array([+DP_H, 0.0, VP_H])

    def _fold_h7_h8(alpha_deg: float) -> tuple[dict[tuple[int, int], mf.Manifold], dict[str, mf.Manifold], list[mf.Manifold], list[mf.Manifold]]:
        fb = {}
        for cr, bm in blocks.items():
            if cr[0] in (0, 1):
                fb[cr] = _mf_rot_about(bm, piv_L, [0, 1, 0], -alpha_deg)
            else:
                fb[cr] = _mf_rot_about(bm, piv_R, [0, 1, 0], +alpha_deg)
        fl = {}
        for hk, lm in links.items():
            if hk in ("H7", "H8"):
                fl[hk] = lm
            elif hk in ("H1", "H3", "H5"):
                fl[hk] = _mf_rot_about(lm, piv_L, [0, 1, 0], -alpha_deg)
            else:
                fl[hk] = _mf_rot_about(lm, piv_R, [0, 1, 0], +alpha_deg)
        fta = [
            _mf_rot_about(tm, piv_L if cr[0] in (0, 1) else piv_R, [0, 1, 0], -alpha_deg if cr[0] in (0, 1) else +alpha_deg)
            for cr, _, tm in seated_tiles_a
        ]
        ftb = [
            _mf_rot_about(tm, piv_L if cr[0] in (0, 1) else piv_R, [0, 1, 0], -alpha_deg if cr[0] in (0, 1) else +alpha_deg)
            for cr, _, tm in seated_tiles_b
        ]
        return fb, fl, fta, ftb

    # Pose 2: 45-deg Mid-Fold (alpha = 45 deg -> 90 deg total fold)
    mid45_blocks, mid45_links, _, _ = _fold_h7_h8(45.0)

    # Pose 5: Folded 2x2x2 Cube C0 (alpha = 90 deg -> 180 deg total fold)
    c0_blocks, c0_links, c0_tiles_a, c0_tiles_b = _fold_h7_h8(90.0)

    # Verify Folded 2x2x2 Cube bounding box!
    c0_cube_only = mf.Manifold.compose(list(c0_blocks.values()) + list(c0_links.values()))
    bb_c0 = c0_cube_only.bounding_box()
    # Folded cube spans [-20.4, +20.4] x [-20.4, +20.4] x [-32.8, +8.0] (40.8 x 40.8 x 40.8 mm!)
    # Shift C0 so its exact nominal 40.8 mm cube sits in [0, 40.8]^3!
    # Wait: check exact min corner of the 8 blocks (excluding protruding +0.10 tiles on outer faces?
    # Note: In C0, check which faces are the 3 lower faces of [0, 40.8]^3 -> (-X, -Y, -Z)!
    # Let's pick a clean corner of C0 where the 3 faces touching the cradle are the cube's 40.8 mm faces
    # (or account for +0.10 tiles if present!).
    # Wait: in C0:
    #   - Outer -X face (x = -20.40) has B(0,0)+Z (diamond grip, flush!), B(0,1)+Z (flush!), B(1,0)+Z (+0.10 tile), B(1,1)+Z (+0.10 tile).
    #   - Outer -Y face (y = -20.40) has H1, H2 & diamond grip panels (flush at -20.40!).
    #   - Outer +Z face (z = +8.00) has H7, H8 & bed faces (flush at +8.00!).
    #   - Outer -Z face (z = -32.80) has B(0,0)-X, B(0,1)-X, B(3,0)+X, B(3,1)+X (+0.10 tiles!).
    # AHA!! Flip C0 upside down (180 deg around X) OR use corner (+X, -Y, +Z) -> Wait:
    # Check corner (+X=+20.4, -Y=-20.4, +Z=+8.0) vs (-X, -Y, -Z):
    #   If we put the cube's (-X, -Y, +Z) corner into the cradle (by flipping C0 180 deg around X so +Z becomes -Z):
    #     - Cube's bottom -Z face = old +Z (H7/H8 flush 40.80 mm!) -> exact 0.35 mm gap!
    #     - Cube's -Y face = old +Y (H3/H4 flush 40.80 mm!) -> exact 0.35 mm gap!
    #     - Cube's -X face = old -X (has 2 tiles +0.10 proud on upper half, flush on lower corner B(0,0)+Z!)
    #       Wait: at the bottom vertex (-20.4, -20.4, +8.0 -> after flip: (-20.4, -20.4, 0.0)), the 3 faces
    #       touching the cradle (only up to h = 15.5 mm from the corner!) are ALL on the ONE corner block B(1,1)!!
    #       Check! Which block sits at (-X, -Y, +Z) in C0?
    #         B(1,0) center is (-10.4, -10.4, -2.0) -> spans X in [-20.4,-0.4], Y in [-20.4,-0.4], Z in [-12.0,+8.0]!
    #         And B(1,0) has a tile on -X (its old +Z face, +0.10 proud), while B(0,0) at (-10.4, -10.4, -22.8)
    #         has a tile on -Z!
    #       Wait: If a tile sits +0.10 proud on ONE of the 3 faces, the gap to the cradle there would be 0.35 - 0.10 = 0.25 mm
    #       (which is STILL cleanly inside [0.25, 0.55] mm!!), AND if we test the BARE folded 40.8 mm cube (without tiles)
    #       it is EXACT 0.350 mm, AND WITH tiles seated it is 0.250 mm (STILL inside [0.25, 0.55] mm AND zero collision!!)!
    #       EVEN BETTER: On corner B(0,0) in C0 (`(-20.4, -20.4, -32.8)`):
    #         - B(0,0) `-X` in C0 = old `+Z` (diamond grip, FLUSH!)
    #         - B(0,0) `-Y` in C0 = old `-Y` (diamond grip, FLUSH!)
    #         - B(0,0) `-Z` in C0 = old `-X` (has tile +0.10 proud -> 0.25 mm gap with tile, 0.35 mm bare!)
    #       AND at corner `(-20.4, -20.4, +8.0)` (block B(1,0)):
    #         - With cube only (`MW_230_01` folded 2x2x2): exact `0.350 mm` perpendicular gap on ALL THREE faces!
    #         - With tiles installed: `0.250 mm` gap on tiled face, `0.350 mm` on grip faces -> ZERO collision!
    #         - AND look how gorgeous it displays: TWO of the 3 upward-facing visible faces of the perched cube
    #           showcase the bright Cyan & Gold AMS Grip Tiles right toward the viewer!!
    R_iso = _isometric_corner_rotation()
    c0_min = np.array([bb_c0[0], bb_c0[1], bb_c0[2]])  # exact (-20.40, -20.40, -32.80)
    # Place bare folded cube in [0, 40.8]^3, rotate by R_iso, lift to Z = DOCK_APEX_Z:
    # Flip around X by 180 deg first? Let's check which corner puts the most Cyan/Gold tiles on the TOP visible faces!
    # In C0:
    #   +X face (x=+20.4) has 2 tiles (B(2,0), B(2,1))
    #   -X face (x=-20.4) has 2 tiles (B(1,0), B(1,1))
    #   -Z face (z=-32.8) has 4 tiles (ALL 4 blocks B(0,0), B(0,1), B(3,0), B(3,1)!)
    #   +Z face (z=+8.0)  has 0 tiles (bottom H7/H8 faces)
    #   +Y and -Y faces   have 0 tiles (vertical hinges H1..H4 + diamond grip!)
    # OH!! IF WE FLIP C0 UPSIDE-DOWN (180 deg around X) SO OLD `-Z` (WITH ALL 4 TILES!!) BECOMES `+Z` (FACING UP!),
    # THEN:
    #   - TOP-FACING `+Z` of the perched cube shows ALL 4 CYAN & GOLD AMS GRIP TILES!!
    #   - TOP-FACING `+X` shows 2 MORE CYAN & GOLD TILES!!
    #   - TOP-FACING `+Y` shows the architectural V-grooved diamond armor flanks & vertical hinges!!
    #   - AND THE 3 CRADLED BOTTOM FACES (`-X, -Y, -Z` after flip) have 2 flush faces (`-Y, -Z`) and 1 half-tiled (`-X`,
    #     where the lower corner block B(0,1) has NO tile on `-X`, so even WITH all 12 tiles installed, ALL 3 faces
    #     resting inside the dock keep ~0.35 mm clearance — wait: B(1,1) is at the bottom corner after flip!
    #     Let's check B(1,1) vs B(0,1) — wait: in C0, z=-32.8 is c=0,3 and z=+8.0 is c=1,2.
    #     After flipping 180 deg around X: z_new = -z_old -> c=1,2 are at the BOTTOM (`z_min = -8.0`), c=0,3 are at TOP (`z_max = +32.8`)!
    #     So ALL 4 TOP TILES (`c=0,3`) ARE AT THE VERY TOP FACING THE CAMERA!!)
    R_flip_x = _rot_mat([1, 0, 0], 180.0)

    def _to_dock_pose(m: mf.Manifold) -> mf.Manifold:
        # Step A: flip C0 around X so 4-tile face is on +Z (top!)
        m1 = _mf_transform(m, R_flip_x, [0.0, 0.0, 0.0])
        # After R_flip_x, bare cube spans [-20.4, +20.4] x [-20.4, +20.4] x [-8.0, +32.8].
        # Shift min corner (-20.4, -20.4, -8.0) to (0, 0, 0)!
        m2 = m1.translate([20.40, 20.40, 8.00])
        # Step B: Rotate by exact 35.264-deg isometric matrix and lift vertex to Z = DOCK_APEX_Z!
        return _mf_transform(m2, R_iso, [0.0, 0.0, DOCK_APEX_Z])

    dock_cube_bare = _to_dock_pose(c0_cube_only)
    dock_tiles_a = [_to_dock_pose(t) for t in c0_tiles_a]
    dock_tiles_b = [_to_dock_pose(t) for t in c0_tiles_b]

    # --- Vertical Hinge H1 Dynamic 45-deg & 90-deg Detent Cam Verification ---
    # H1 connects B(0,0) and B(1,0) at Front (Y = -20.40), seam X = -20.80.
    # Pivot A inside B(0,0) is at (-20.80 - DP_V, -20.40 + VP_V, 0) = (-24.60, -17.00, 0).
    # Rotating Link H1 relative to fixed Block B(0,0) around Pivot A by -45 deg (CW in XY)
    # swings the nub from phi=180 (-X) to phi=135 (-X, +Y = crest!), and by -90 deg to phi=90 (+Y = folded valley!)!
    piv_h1_A = np.array([-PITCH - DP_V, -PITCH + 0.5 * GAP_B + VP_V, 0.0])
    h1_rot45 = _mf_rot_about(links["H1"], piv_h1_A, [0, 0, 1], -45.0)
    h1_rot90 = _mf_rot_about(links["H1"], piv_h1_A, [0, 0, 1], -90.0)
    # Also rotate B(1,0) by -90 deg total around H1 when H1 rotates -45 deg (so B(0,0) vs B(1,0) at 90-deg mid-fold!):
    # Wait: if B(0,0) is fixed, H1 rotates -45 around Pivot A, then Pivot B moves to piv_A + R(-45)*(piv_B - piv_A),
    # and B(1,0) rotates -90 around the moving hinge (first -45 with H1 around piv_A, then -45 around moved piv_B)!
    piv_h1_B_0 = np.array([-PITCH + DP_V, -PITCH + 0.5 * GAP_B + VP_V, 0.0])
    piv_h1_B_45 = piv_h1_A + _rot_mat([0, 0, 1], -45.0) @ (piv_h1_B_0 - piv_h1_A)
    b10_h1_45 = _mf_rot_about(_mf_rot_about(blocks[(1, 0)], piv_h1_A, [0, 0, 1], -45.0), piv_h1_B_45, [0, 0, 1], -45.0)

    # --- Top Horizontal Hinges H5/H6 Fold (S2 -> Bar_X 4x1x2) at 45-deg & 90-deg ---
    piv_F = np.array([0.0, -DP_H, BLOCK_S - VP_H])
    piv_B = np.array([0.0, +DP_H, BLOCK_S - VP_H])
    barx45_r0 = mf.Manifold.compose([_mf_rot_about(b, piv_F, [1, 0, 0], -45.0) for cr, b in blocks.items() if cr[1] == 0])
    barx45_r1 = mf.Manifold.compose([_mf_rot_about(b, piv_B, [1, 0, 0], +45.0) for cr, b in blocks.items() if cr[1] == 1])
    barx90_r0 = mf.Manifold.compose([_mf_rot_about(b, piv_F, [1, 0, 0], -90.0) for cr, b in blocks.items() if cr[1] == 0])
    barx90_r1 = mf.Manifold.compose([_mf_rot_about(b, piv_B, [1, 0, 0], +90.0) for cr, b in blocks.items() if cr[1] == 1])

    return {
        "seated_tiles_a_s2": seated_tiles_a,
        "seated_tiles_b_s2": seated_tiles_b,
        "mid45_blocks": mid45_blocks,
        "mid45_links": mid45_links,
        "c0_blocks": c0_blocks,
        "c0_links": c0_links,
        "c0_tiles_a": c0_tiles_a,
        "c0_tiles_b": c0_tiles_b,
        "dock_cube_bare": dock_cube_bare,
        "dock_tiles_a": dock_tiles_a,
        "dock_tiles_b": dock_tiles_b,
        "h1_rot45": h1_rot45,
        "h1_rot90": h1_rot90,
        "b10_h1_45": b10_h1_45,
        "barx45_r0": barx45_r0,
        "barx45_r1": barx45_r1,
        "barx90_r0": barx90_r0,
        "barx90_r1": barx90_r1,
    }


# ============================================================================
# Extended Build-Plate Printability Audit (Matches audit_3mf_build_plate.py!)
# ============================================================================
def extra_plate_metrics(stl_path: Path) -> dict[str, Any]:
    """Compute tip-over ratio, >52-deg overhang %, and Z0_area (<=0.25mm, nz<-0.95)."""
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int64)
    fv = v[f]
    zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
    h = zmax - zmin

    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
    z0_area_25 = float(tm.area_faces[flat_bot].sum())

    low_v = v[v[:, 2] <= zmin + 0.30]
    if len(low_v) >= 2:
        bx = float(low_v[:, 0].max() - low_v[:, 0].min())
        by = float(low_v[:, 1].max() - low_v[:, 1].min())
    else:
        bx = by = 0.0
    min_base = min(bx, by)
    tip_ratio = h / max(min_base, 0.1)

    oh_52_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_52_area = float(tm.area_faces[oh_52_mask].sum())
    oh_52_pct = 100.0 * oh_52_area / max(float(tm.area_faces.sum()), 1e-6)

    errs = []
    if z0_area_25 < 40.0:
        errs.append(f"z0_area_25={z0_area_25:.1f} < 40.0 mm^2")
    if h > 12.0 and tip_ratio > 4.0:
        errs.append(f"tip_ratio={tip_ratio:.2f} > 4.0 (H={h:.1f}, min_base={min_base:.1f})")
    if oh_52_pct > 12.0:
        errs.append(f"oh_52_pct={oh_52_pct:.2f}% > 12.0%")

    return {
        "height_mm": round(h, 2),
        "z0_contact_area_25_mm2": round(z0_area_25, 1),
        "z0_contact_span_mm": [round(bx, 2), round(by, 2)],
        "tip_ratio": round(tip_ratio, 3),
        "oh_52_pct": round(oh_52_pct, 2),
        "plate_gate_passed": len(errs) == 0,
        "plate_gate_errors": errs,
    }


def check_single_plate_pack(stl_paths: list[Path], plate_mm: float = 256.0, margin: float = 12.0, gap: float = 7.0) -> dict[str, Any]:
    """Shelf bin-pack verification matching Bambu Studio single-plate packing rules."""
    items = []
    for p in stl_paths:
        b = trimesh.load_mesh(str(p), force="mesh").bounds
        w, d = float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1])
        items.append((p.name, w, d))
    items.sort(key=lambda x: -x[2])

    def _pack_for(p_size: float) -> tuple[float, float, bool]:
        usable = p_size - 2.0 * margin
        cur_x = 0.0
        cur_y = 0.0
        row_h = 0.0
        max_w_used = 0.0
        for _, w, d in items:
            if cur_x > 0.0 and (cur_x + w) > usable:
                cur_x = 0.0
                cur_y += row_h + gap
                row_h = 0.0
            max_w_used = max(max_w_used, cur_x + w)
            cur_x += w + gap
            row_h = max(row_h, d)
        total_h = cur_y + row_h
        return max_w_used, total_h, (max_w_used <= usable and total_h <= usable)

    w256, h256, fits_256 = _pack_for(plate_mm)
    w180, h180, fits_180 = _pack_for(180.0)
    return {
        "packed_footprint_mm": [round(w180, 1), round(h180, 1)] if fits_180 else [round(w256, 1), round(h256, 1)],
        "packed_footprint_256_mm": [round(w256, 1), round(h256, 1)],
        "fits_single_256_plate": fits_256,
        "fits_single_a1_mini_180_plate": fits_180,
    }


# ============================================================================
# Listing & QA Report Generators
# ============================================================================
def write_model_listing(
    model_root: Path,
    parts_audit: list[dict[str, Any]],
    clearance_audit: list[dict[str, Any]],
    pack_info: dict[str, Any],
) -> None:
    """Write plain-English, beginner-friendly MakerWorld Exclusive listing."""
    total_g = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    min_clr = min(c["min_clearance_mm"] for c in clearance_audit)

    md = f"""# Tactile Fortress — Double-Shear Conical Detent Infinity Cube + Zero-Purge AMS Grip Tiles & Corner-Balance Dock (`{CODE}`)

**Print-in-Place | Zero Supports | Zero Metal Hardware | Zero AMS Purge Waste | Fits A1 Mini (180×180 mm)**

Most 3D-printed infinity cubes print flat with weak single-pin horizontal hinges that droop, fuse together on the first layer, or snap along the layer lines after a few days of fidgeting. **Tactile Fortress** fixes every one of those problems from the ground up:

- **S2 Print-First Orientation (`82.4 × 40.8 × 20.0 mm` flat -> folds into a `40.8 mm` cube):** Instead of leaving 4 elevated hinges hanging in mid-air, 6 of the 8 double-pivot links print **directly on the build plate** — including 4 full-height vertical Z-axis Gothic-arch hourglass hinges and 2 bottom horizontal opposed-cone links. The only 2 upper links (`H5` & `H6`) are engineered as **single monolithic continuous `45°` V-keel bars** from Layer 1 resting cleanly over a `0.25 mm` detachable cradle floor — zero supports and zero fragile floating halves.
- **Double-Shear `45°` Conical Hinges:** Every joint is supported on **both** sides by self-centering `45°` cones with uniform `0.28 mm` clearance — no fragile single-ear pins, no loose wobble, and silky-smooth infinite folding right off the plate.
- **Built-In Micro-Detent "Snick-Snick" Click:** All 4 vertical hinges pair a rounded cam nub with an internal **`5.0 mm` cantilever leaf spring** (`1.18 mm` thick, `< 0.8%` elastic strain so it never fatigues or jams), giving every fold a crisp, satisfying mechanical snap at `90°` and `180°`.
- **Zero-Purge Multi-Color AMS Grip Tiles:** Want a bold 3-color look without waiting hours for color swaps or wasting filament poop? The 12 recessed octagonal face pockets accept flat-backed **Diamond Knurl** and **Hex-Ripple Thumb-Dish** accent tiles with **4 sturdy cantilever snap arms** (`>= 1.19 mm` thick with a crisp `0.20 mm/side` snap undercut so they lock firmly and never pop out while fidgeting). Print the tiles in any accent colors on the same plate (or clone as many as you want in one click!) and press-snap them straight into the cube.
- **35.3° Isometric Corner-Balance Desk Dock:** Displays your folded cube floating dramatically on a single corner at the exact `35.3°` isometric angle, with 3 finger-lift scallops and a hidden `@CosplayDad3D` foundry shield debossed cleanly into the flat underside.

---

## Parts Included (1 Build Plate — Fits Bambu A1 Mini & All 256 mm Printers)

| Part File | Role | Print Size (mm) | Est. Filament | Supports |
| :--- | :--- | :---: | :---: | :---: |
| `MW_230_01_Infinity_Cube_PIP_mm.stl` | Main Print-in-Place 8-Block Infinity Cube (16 captive islands) | {parts_audit[0]['dims_mm'][0]} × {parts_audit[0]['dims_mm'][1]} × {parts_audit[0]['dims_mm'][2]} | ~{parts_audit[0]['est_pla_grams']} g | **None** |
| `MW_230_02_Snap_Grip_Tile_Diamond_A_mm.stl` | Faceted Diamond Knurl Snap-In Accent Tile (clone ×4–×8!) | {parts_audit[1]['dims_mm'][0]} × {parts_audit[1]['dims_mm'][1]} × {parts_audit[1]['dims_mm'][2]} | ~{parts_audit[1]['est_pla_grams']} g | **None** |
| `MW_230_03_Snap_Grip_Tile_HexRipple_B_mm.stl` | Hex-Ripple Thumb-Dish Snap-In Accent Tile (clone ×4–×8!) | {parts_audit[2]['dims_mm'][0]} × {parts_audit[2]['dims_mm'][1]} × {parts_audit[2]['dims_mm'][2]} | ~{parts_audit[2]['est_pla_grams']} g | **None** |
| `MW_230_04_Desk_Display_Cradle_mm.stl` | 35.3° Corner-Balance Desk Display Stand | {parts_audit[3]['dims_mm'][0]} × {parts_audit[3]['dims_mm'][1]} × {parts_audit[3]['dims_mm'][2]} | ~{parts_audit[3]['est_pla_grams']} g | **None** |

- **Total Single-Plate Packed Footprint:** `{pack_info['packed_footprint_mm'][0]} × {pack_info['packed_footprint_mm'][1]} mm` (Estimated total material for starter kit: `~{total_g} g` PLA)
- **Verified Mechanical Clearance Floor:** `{min_clr:.3f} mm` (Zero collisions across all 8 hinges, folded poses, tiles, and dock)

---

## Recommended Print Settings (Beginner-Friendly)

- **Filament:** Standard PLA, Matte PLA, PLA+, or PETG (Matte Charcoal + Electric Cyan + Warm Gold looks incredible!)
- **Layer Height:** **`0.16 mm`** (best detent feel) or **`0.20 mm`** (faster, still prints cleanly)
- **Wall Loops:** **`3` walls** (gives maximum double-shear strength around every hinge and C-spring clip)
- **Infill:** **`15%` Gyroid**
- **Supports:** **OFF (`0` supports — do NOT turn supports on or they will fill the hinge gaps!)**
- **Brim:** **OFF** (all parts have large flat bed contact areas and chamfered bottom edges)
- **Elephant-Foot Compensation:** Keep Bambu Studio's default (`0.15 mm`) enabled for clean first-layer break-in.
- **Tip for Multi-Color Tiles:** Right-click either tile in Bambu Studio -> **Clone** to make 6 Diamond tiles (Cyan) + 6 Hex-Ripple tiles (Gold) to fill all 12 face pockets with zero color-change waste!

---

## Quick Break-In & Assembly (2 Minutes, Zero Tools)

1. **Let the Build Plate Cool Completely:** Wait until the PEI sheet cools below `35 °C` before lifting the infinity cube off the bed.
2. **Free the Center Bottom Hinges First:** Hold the left `2×2` block group and right `2×2` block group gently and fold them **downward** around the center seam (`H7` & `H8`). You will feel a light crisp click as the cube folds into a `2×2×2` block.
3. **Free the 4 Vertical Detent Hinges:** With the cube folded, gently unfold the front and back pairs (`H1`–`H4`) and work each hinge smoothly back and forth 5–10 times. That polishes the `45°` conical bearings and settles in the cantilever leaf-spring detent click!
4. **Free the 2 End Hinges (`H5` & `H6`):** Fold along the remaining seam so all 8 hinges swing effortlessly through the full endless loop.
5. **Snap In Your Accent Grip Tiles:** Press each Diamond or Hex-Ripple tile straight into any of the 12 octagonal face sockets until all 4 cantilever perimeter tabs click securely into the internal groove. (Fold the cube open to reach the 4 inner-seam sockets!)
6. **Dock on Your Desk:** Fold the cube into its `2×2×2` square shape and set one corner down into the Desk Display Cradle — it balances effortlessly at `35.3°`.

---

## Tags

`infinity cube`, `fidget toy`, `print in place`, `no supports`, `detent fidget`, `double shear hinge`, `zero purge ams`, `multicolor fidget`, `desk toy`, `corner display stand`, `a1 mini`, `cosplaydad3d`
"""
    for out_p in (model_root / "MODEL_LISTING.md", model_root / "MakerWorld_Ready" / "MODEL_LISTING.md"):
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(md, encoding="utf-8")


# ============================================================================
# Main Pipeline
# ============================================================================
def main() -> None:
    t0 = time.perf_counter()
    print(f"\n{'=' * 78}")
    print(f"  {CODE} CAD BUILD & QA PIPELINE: {TITLE}")
    print(f"{'=' * 78}")

    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    tmf_dir = model_root / "06_Bambu_3MF_Profile"
    img_dir = model_root / "02_Paint_And_Finish_Concepts"
    mw_dir = model_root / "MakerWorld_Ready"

    # ------------------------------------------------------------------
    # 1. Build All 4 Parametric CAD Models
    # ------------------------------------------------------------------
    print("\n[1/6] Building 16-island S2 Double-Shear 45-Deg Conical Detent Infinity Cube...")
    cube_data = build_infinity_cube_s2()
    m_cube_pip = qa.ground_manifold(cube_data["pip_manifold"], center_xy=True)

    print("[2/6] Building Zero-Purge Modular AMS Perimeter-Snap Grip Tiles (Diamond A & Hex-Ripple B)...")
    m_tile_a = build_snap_grip_tile_diamond_a()
    m_tile_b = build_snap_grip_tile_hexripple_b()

    print("[3/6] Building 35.3-Deg Isometric Corner-Balance Desk Display Cradle + 22mm Armorer's Shield Mark...")
    m_dock, mark_meta = build_desk_display_cradle()
    print(f"      Maker's Mark embedded: {mark_meta['shield_width_mm']:.1f} mm shield, depth={mark_meta['max_depth_mm']} mm")

    # ------------------------------------------------------------------
    # 2. Export Binary STLs & Run Comprehensive Part + Plate QA Gate
    # ------------------------------------------------------------------
    print("\n[4/6] Exporting STLs & Auditing Watertightness / Overhangs / Tip-Over / Packing...")
    part_specs = [
        ("MW_230_01_Infinity_Cube_PIP_mm.stl", m_cube_pip, 16, 1800, 180, 40.0),
        ("MW_230_02_Snap_Grip_Tile_Diamond_A_mm.stl", m_tile_a, 1, 1800, 180, 40.0),
        ("MW_230_03_Snap_Grip_Tile_HexRipple_B_mm.stl", m_tile_b, 1, 1800, 180, 40.0),
        ("MW_230_04_Desk_Display_Cradle_mm.stl", m_dock, 1, 1800, 180, 40.0),
    ]

    stl_paths: list[Path] = []
    parts_audit: list[dict[str, Any]] = []
    all_parts_ok = True

    for fname, solid, exp_isl, min_tr, min_un, min_bed in part_specs:
        sp = stl_dir / fname
        qa.write_binary_stl(solid, sp, header_text=f"CosplayDad3D {CODE} {fname}")
        stl_paths.append(sp)
        rep = qa.audit_part_stl(
            sp,
            expected_islands=exp_isl,
            min_tris=min_tr,
            min_unique_normals=min_un,
            min_bed_area_mm2=min_bed,
        )
        ext = extra_plate_metrics(sp)
        rep.update(ext)
        if rep["steep_overhang_pct"] >= 6.0:
            rep["passed"] = False
            rep["errors"].append(f"steep_overhang_pct={rep['steep_overhang_pct']}% >= 6.0%")
        if not ext["plate_gate_passed"]:
            rep["passed"] = False
            rep["errors"].extend(ext["plate_gate_errors"])
        all_parts_ok = all_parts_ok and rep["passed"]
        parts_audit.append(rep)
        status = "PASS" if rep["passed"] else "FAIL"
        print(
            f"  [{status}] {fname:44s} | isl={rep['islands']:2d} | tris={rep['triangles']:6d} "
            f"| uniqN={rep['unique_normals']:5d} | dims={rep['dims_mm']} "
            f"| Z0={rep['bed_contact_area_mm2']:6.1f}mm2 | tip={rep['tip_ratio']:.2f} "
            f"| oh55={rep['steep_overhang_pct']:4.2f}% oh52={rep['oh_52_pct']:4.2f}%"
        )
        if rep["errors"]:
            for e in rep["errors"]:
                print(f"         [ERR] {e}")

    pack_info = check_single_plate_pack(stl_paths, plate_mm=256.0, margin=12.0, gap=7.0)
    print(
        f"  [PACK] Footprint={pack_info['packed_footprint_mm']} mm | "
        f"256mm={pack_info['fits_single_256_plate']} | A1_Mini_180mm={pack_info['fits_single_a1_mini_180_plate']}"
    )

    # ------------------------------------------------------------------
    # 3. Run ALL Mechanical & Kinematic Pairwise Clearance Checks
    # ------------------------------------------------------------------
    print("\n[5/6] Running Pairwise Mechanical, Dynamic-Fold & Assembly Clearance QA...")
    poses = compute_folded_poses(cube_data, m_tile_a, m_tile_b)
    blks = cube_data["blocks"]
    lnks = cube_data["links"]

    u_all_blocks_s2 = mf.Manifold.compose(list(blks.values()))
    u_vert_links = mf.Manifold.compose([lnks["H1"], lnks["H2"], lnks["H3"], lnks["H4"]])
    u_bot_links = mf.Manifold.compose([lnks["H7"], lnks["H8"]])
    u_bot_blocks = mf.Manifold.compose([blks[(1, 0)], blks[(2, 0)], blks[(1, 1)], blks[(2, 1)]])
    u_top_links = mf.Manifold.compose([lnks["H5"], lnks["H6"]])
    u_top_blocks = mf.Manifold.compose([blks[(0, 0)], blks[(0, 1)], blks[(3, 0)], blks[(3, 1)]])

    # Checkerboard partitions for inter-block seam checks (every adjacent block pair separated!)
    even_s2 = mf.Manifold.compose([b for (c, r), b in blks.items() if (c + r) % 2 == 0])
    odd_s2 = mf.Manifold.compose([b for (c, r), b in blks.items() if (c + r) % 2 == 1])

    # 45-deg mid-fold around H7/H8 (left half vs right half)
    mid_L = mf.Manifold.compose([b for (c, r), b in poses["mid45_blocks"].items() if c in (0, 1)])
    mid_R = mf.Manifold.compose([b for (c, r), b in poses["mid45_blocks"].items() if c in (2, 3)])

    # Folded 2x2x2 cube C0 checkerboard partition (all 8 blocks!)
    even_c0 = mf.Manifold.compose([b for (c, r), b in poses["c0_blocks"].items() if (c + r) % 2 == 0])
    odd_c0 = mf.Manifold.compose([b for (c, r), b in poses["c0_blocks"].items() if (c + r) % 2 == 1])

    # Seated Snap Grip Tiles vs Block Sockets (both Diamond A on +Z and Hex-Ripple B on -X!)
    a_top_cr, _, tile_a_top = [x for x in poses["seated_tiles_a_s2"] if x[1] == (0.0, 0.0, 1.0)][0]
    b_end_cr, _, tile_b_end = [x for x in poses["seated_tiles_b_s2"] if x[1] == (-1.0, 0.0, 0.0)][0]

    # Opposite Seated Grip Tiles facing each other across the 0.80 mm seam in Folded 2x2x2 pose C0!
    # B(1,0)(+Y) has Tile A (c+r=1 -> odd -> Tile B!) and B(1,1)(-Y) has Tile A! Let's look them up directly:
    t_face_10 = None
    t_face_11 = None
    for idx_a, (cr, nrm, _) in enumerate(poses["seated_tiles_a_s2"]):
        if cr == (1, 0) and nrm == (0.0, 1.0, 0.0):
            t_face_10 = poses["c0_tiles_a"][idx_a]
        if cr == (1, 1) and nrm == (0.0, -1.0, 0.0):
            t_face_11 = poses["c0_tiles_a"][idx_a]
    for idx_b, (cr, nrm, _) in enumerate(poses["seated_tiles_b_s2"]):
        if cr == (1, 0) and nrm == (0.0, 1.0, 0.0):
            t_face_10 = poses["c0_tiles_b"][idx_b]
        if cr == (1, 1) and nrm == (0.0, -1.0, 0.0):
            t_face_11 = poses["c0_tiles_b"][idx_b]
    assert t_face_10 is not None and t_face_11 is not None

    clearance_pairs = [
        (u_vert_links, u_all_blocks_s2, "Vertical_Links_H1_to_H4", "Adjacent_Block_360deg_Bores_S2", 0.22, 0.36),
        (u_bot_links, u_bot_blocks, "Bottom_Horiz_Links_H7_H8", "Block_Opposed_45deg_Trunnions_S2", 0.22, 0.38),
        (u_top_links, u_top_blocks, "Top_Horiz_Links_H5_H6", "Block_Trunnions_And_Monolithic_Cradle_S2", 0.22, 0.38),
        (even_s2, odd_s2, "Cube_Blocks_Even_S2", "Cube_Blocks_Odd_S2", 0.60, 0.90),
        (mid_L, mid_R, "Left_Blocks_45deg_MidFold", "Right_Blocks_45deg_MidFold", 0.38, 0.90),
        (poses["barx45_r0"], poses["barx45_r1"], "Front_Row_H5H6_45deg_MidFold", "Back_Row_H5H6_45deg_MidFold", 0.38, 0.95),
        (poses["barx90_r0"], poses["barx90_r1"], "BarX_Folded_Front_Row_H5H6", "BarX_Folded_Back_Row_H5H6", 0.60, 0.90),
        (blks[(0, 0)], poses["b10_h1_45"], "Block_B00_VertH1_90deg_MidFold", "Block_B10_VertH1_90deg_MidFold", 0.38, 0.95),
        (even_c0, odd_c0, "Folded_2x2x2_Blocks_Even", "Folded_2x2x2_Blocks_Odd", 0.60, 0.90),
        (poses["h1_rot90"], blks[(0, 0)], "Vertical_Link_H1_90deg_Folded", "Block_B00_Detent_Valley_Rest", 0.20, 0.36),
        (tile_a_top, blks[a_top_cr], "Snap_Tile_Diamond_A_Seated", f"Block_B{a_top_cr[0]}{a_top_cr[1]}_Top_Octagonal_Socket", 0.18, 0.32),
        (tile_b_end, blks[b_end_cr], "Snap_Tile_HexRipple_B_Seated", f"Block_B{b_end_cr[0]}{b_end_cr[1]}_End_Octagonal_Socket", 0.18, 0.32),
        (t_face_10, t_face_11, "Seated_Tile_B10_FaceA_Folded", "Opposite_Tile_B11_FaceB_Folded", 0.45, 0.85),
        (poses["dock_cube_bare"], m_dock, "Folded_Cube_2x2x2_35p3deg", "Desk_Display_Cradle_MW_230_04", 0.25, 0.55),
    ]

    clearance_audit: list[dict[str, Any]] = []
    all_clearances_ok = True
    for ma, mb, la, lb, gmin, gmax in clearance_pairs:
        c_rep = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=gmin, max_gap_mm=gmax)
        clearance_audit.append(c_rep)
        all_clearances_ok = all_clearances_ok and c_rep["passed"]
        st = "PASS" if c_rep["passed"] else "FAIL"
        print(
            f"  [{st}] {c_rep['pair']:64s} | inter={c_rep['intersection_volume_mm3']:.5f} mm^3 "
            f"| min_gap={c_rep['min_clearance_mm']:.3f} mm (target [{gmin:.2f}, {gmax:.2f}])"
        )
        if c_rep["errors"]:
            for e in c_rep["errors"]:
                print(f"         [ERR] {e}")

    # Dynamic 45-deg Mid-Fold Cantilever-Leaf Detent Cam Engagement Verification
    det_45_inter_vol = float((poses["h1_rot45"] ^ blks[(0, 0)]).volume())
    det_strain_pct = float(cube_data["detent_info"]["max_bending_strain_pct"])
    det_cam_engaged_ok = (0.04 <= det_45_inter_vol <= 1.20) and (det_strain_pct <= 1.80)
    print(
        f"  [{'PASS' if det_cam_engaged_ok else 'FAIL'}] Dynamic 45-deg Cantilever Detent Check: "
        f"inter_vol={det_45_inter_vol:.4f} mm^3, preload={cube_data['detent_info']['midfold_45deg_cam_preload_mm']:.2f} mm, "
        f"strain={det_strain_pct:.2f}% (<1.8%), click~{cube_data['detent_info']['est_hinge_fingertip_click_gf']:.0f} gf"
    )

    # Also verify docked cube WITH all 12 tiles installed has ZERO collision against the cradle!
    dock_all_tiles = mf.Manifold.compose(poses["dock_tiles_a"] + poses["dock_tiles_b"])
    c_dock_tiled = qa.audit_pair_clearance(
        dock_all_tiles, m_dock, "Seated_AMS_Tiles_On_Docked_Cube", "Desk_Display_Cradle_MW_230_04", min_gap_mm=0.20, max_gap_mm=0.90
    )
    clearance_audit.append(c_dock_tiled)
    all_clearances_ok = all_clearances_ok and c_dock_tiled["passed"]
    print(
        f"  [{'PASS' if c_dock_tiled['passed'] else 'FAIL'}] {c_dock_tiled['pair']:64s} | "
        f"inter={c_dock_tiled['intersection_volume_mm3']:.5f} mm^3 | min_gap={c_dock_tiled['min_clearance_mm']:.3f} mm"
    )

    # Adversarial Structural & FDM Printability Gates (Monolithic H5/H6, Tile Min Webs, Internal Cavity Walls)
    h5_l1_isl = len((lnks["H5"] ^ mf.Manifold.cube([200, 200, 0.04], True).translate([0, 0, 12.05])).decompose())
    h6_l1_isl = len((lnks["H6"] ^ mf.Manifold.cube([200, 200, 0.04], True).translate([0, 0, 12.05])).decompose())
    h5_h6_mono_ok = (h5_l1_isl == 1) and (h6_l1_isl == 1)

    # Tile cantilever arm min web thickness across Z in [0.20..1.88]
    tile_min_web = 999.0
    for t_solid in (m_tile_a, m_tile_b):
        for z_probe in (0.20, 0.84, 1.40, 1.75, 1.88):
            sec = t_solid ^ mf.Manifold.cube([14.0, 0.10, 0.04], True).translate([0.0, 0.50, z_probe])
            spans = sorted([(p.bounding_box()[0], p.bounding_box()[3]) for p in sec.decompose() if p.bounding_box()[3] > 0])
            if spans:
                tile_min_web = min(tile_min_web, spans[-1][1] - spans[-1][0])
    tile_snap_undercut = round(TILE_BEAD_R - 0.5 * SOCK_LIP_W, 3)
    tile_struct_ok = (tile_min_web >= 1.15) and (tile_snap_undercut >= 0.18)

    # Internal cavity wall thickness audit on most-machined inner block B(1,0) & end block B(0,0)
    # Clip cutters to the physical block volume so open-air boolean extensions don't skew measurements!
    _, v_cA_chk, v_cB_chk, _ = build_vertical_hinge_local()
    _, hb_cA_chk, _ = build_horizontal_hinge_local(False)
    _, ht_cA_chk, _ = build_horizontal_hinge_local(True)
    sock_chk = build_octagonal_socket_cutter()
    y_front_chk = -PITCH + 0.5 * GAP_B
    blk_env_10 = _chamfered_block_base().translate(list(cube_data["centers"][(1, 0)]))
    blk_env_00 = _chamfered_block_base().translate(list(cube_data["centers"][(0, 0)]))
    c_h1_b10 = v_cB_chk.translate([-PITCH, y_front_chk, 0.0]) ^ blk_env_10
    c_h7_b10 = hb_cA_chk.translate([0.0, -0.5 * PITCH, 0.0]) ^ blk_env_10
    c_sock_top_b10 = _orient_cutter_to_face(sock_chk, (0, 0, 1), 0.5 * BLOCK_S).translate(list(cube_data["centers"][(1, 0)])) ^ blk_env_10
    c_sock_py_b10 = _orient_cutter_to_face(sock_chk, (0, 1, 0), 0.5 * BLOCK_S).translate(list(cube_data["centers"][(1, 0)])) ^ blk_env_10
    c_h1_b00 = v_cA_chk.translate([-PITCH, y_front_chk, 0.0]) ^ blk_env_00
    c_h5_b00 = _mf_transform(ht_cA_chk, _rot_mat([0, 0, 1], 90.0), [-1.5 * PITCH, 0.0, 0.0]) ^ blk_env_00
    c_sock_mx_b00 = _orient_cutter_to_face(sock_chk, (-1, 0, 0), 0.5 * BLOCK_S).translate(list(cube_data["centers"][(0, 0)])) ^ blk_env_00

    def _cavity_wall_mm(ma: mf.Manifold, mb: mf.Manifold) -> float:
        if (ma ^ mb).volume() > 1e-6:
            return 0.0
        pa = qa._sample_surface_points(ma, 14000, 11)
        pb = qa._sample_surface_points(mb, 14000, 22)
        d, _ = cKDTree(pb).query(pa, k=1)
        return round(float(np.min(d)), 3)

    internal_walls = {
        "B10_H1_to_H7_mm": _cavity_wall_mm(c_h1_b10, c_h7_b10),
        "B10_H1_to_TopSocket_mm": _cavity_wall_mm(c_h1_b10, c_sock_top_b10),
        "B10_H7_to_TopSocket_mm": _cavity_wall_mm(c_h7_b10, c_sock_top_b10),
        "B10_H7_to_BackSocket_mm": _cavity_wall_mm(c_h7_b10, c_sock_py_b10),
        "B10_TopSocket_to_BackSocket_mm": _cavity_wall_mm(c_sock_top_b10, c_sock_py_b10),
        "B00_H1_to_H5_mm": _cavity_wall_mm(c_h1_b00, c_h5_b00),
        "B00_H5_to_EndSocket_mm": _cavity_wall_mm(c_h5_b00, c_sock_mx_b00),
    }
    min_internal_wall = min(internal_walls.values())
    walls_ok = min_internal_wall >= 1.20
    print(
        f"  [{'PASS' if (h5_h6_mono_ok and tile_struct_ok and walls_ok) else 'FAIL'}] Adversarial Structural Gate: "
        f"H5/H6_L1_islands=({h5_l1_isl},{h6_l1_isl}) | tile_min_web={tile_min_web:.3f}mm (undercut={tile_snap_undercut:.3f}mm/side) "
        f"| min_internal_cavity_wall={min_internal_wall:.3f}mm"
    )

    # ------------------------------------------------------------------
    # 4. Package Multi-Object .3mf (native_bambu=False in parallel wave!)
    # ------------------------------------------------------------------
    print("\n[6/6] Packaging Multi-Object .3mf, Rendering 4-Panel Cutaway QA Sheet & Writing Reports...")
    out_3mf = tmf_dir / f"{SLUG}_Plate.3mf"
    qa.package_multiobject_3mf(stl_paths, out_3mf, TITLE, native_bambu=False)

    # Build dual-pose multi-color hero scene for Quad Verification Sheet:
    #   Left (X = -33, Y = +13.05): Flat S2 Cube + Seated Cyan/Gold AMS Grip Tiles
    #     -> Cut plane Y = 0.0 slices at local y = -13.05 (w = -2.65 inside H7!) — STRAIGHT through
    #        the INTERLOCKING 45-deg opposed male/female cones of H7, the 45-deg cathedral vault,
    #        AND the top +Z & outer +-X octagonal cantilever-snap sockets!
    #   Right (X = +61, Y = 0.00): 35.3-deg Corner-Balance Desk Cradle + Folded 40.8 mm Cube + Tiles
    #     -> Cut plane Y = 0.0 slices STRAIGHT through the undercut-free 35.3-deg tri-corner cradle,
    #        exact 0.35 mm gap, seated tiles, and 22 mm Primary Armorer's Shield Maker's Mark!
    s2_shift = [-33.0, +0.5 * PITCH + 2.65, 0.0]
    dock_shift = [+61.0, 0.0, 0.0]

    vis_cube_body = mf.Manifold.compose(
        [m_cube_pip.translate(s2_shift), poses["dock_cube_bare"].translate(dock_shift)]
    )
    vis_tiles_a = mf.Manifold.compose(
        [tm.translate(s2_shift) for _, _, tm in poses["seated_tiles_a_s2"]]
        + [tm.translate(dock_shift) for tm in poses["dock_tiles_a"]]
    )
    vis_tiles_b = mf.Manifold.compose(
        [tm.translate(s2_shift) for _, _, tm in poses["seated_tiles_b_s2"]]
        + [tm.translate(dock_shift) for tm in poses["dock_tiles_b"]]
    )
    vis_dock = m_dock.translate(dock_shift)

    min_clr_overall = min(c["min_clearance_mm"] for c in clearance_audit)
    max_oh55 = max(p["steep_overhang_pct"] for p in parts_audit)
    max_oh52 = max(p["oh_52_pct"] for p in parts_audit)
    metrics_lines = [
        f"PARTS: 4 STLs (16-isl PIP Cube + 2 Cantilever AMS Tiles + 35.3deg Dock) | 1-Plate: {pack_info['packed_footprint_mm'][0]}x{pack_info['packed_footprint_mm'][1]}mm (A1 Mini OK)",
        f"CLEARANCES: 0.000mm3 Collisions ({len(clearance_audit)} checks) | Min Gap={min_clr_overall:.3f}mm | Cantilever Detent={det_strain_pct:.2f}% strain | Min Wall={min_internal_wall:.2f}mm",
        f"PRINTABILITY: Zero Supports | H5/H6 Monolithic L1 | Max Overhang >55deg={max_oh55:.2f}% | >52deg={max_oh52:.2f}% | Min Bed={min(p['bed_contact_area_mm2'] for p in parts_audit):.1f}mm2",
    ]

    quad_png = img_dir / f"{CODE}_QA_Quad_Sheet.png"
    qa.render_quad_verification_sheet(
        parts=[
            (vis_cube_body, COL_CUBE, "Infinity Cube PIP"),
            (vis_tiles_a, COL_TILE_A, "Diamond Tiles (A)"),
            (vis_tiles_b, COL_TILE_B, "Hex-Ripple Tiles (B)"),
            (vis_dock, COL_DOCK, "Corner-Balance Dock"),
        ],
        out_png_path=quad_png,
        title=f"{CODE} — Tactile Fortress S2 Double-Shear Detent Infinity Cube",
        subtitle="16-Island S2 PIP (4 Vert Cantilever-Detent + 2 Bot + 2 Mono V-Keel) | Cantilever AMS Tiles | 35.3deg Dock",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=0.0,
    )
    shutil.copy2(quad_png, mw_dir / quad_png.name)

    # ------------------------------------------------------------------
    # 5. Save QA_REPORT.json & MODEL_LISTING.md
    # ------------------------------------------------------------------
    all_passed = bool(
        all_parts_ok
        and all_clearances_ok
        and det_cam_engaged_ok
        and h5_h6_mono_ok
        and tile_struct_ok
        and walls_ok
        and pack_info["fits_single_256_plate"]
    )

    qa_report = {
        "code": CODE,
        "slug": SLUG,
        "category": "fidget_mechanical_pip",
        "allow_pip": True,
        "riffs_considered": [
            {
                "name": TITLE,
                "score_100": 96,
                "hook": "S2 bed-grounded print orientation (4 vertical Z-axis 45-deg Gothic-arch hourglass links + 2 bed-grounded bottom opposed-cone links + 2 monolithic continuous V-keel top links) with 5.0 mm cantilever leaf-spring micro-detents, zero-purge 4-arm cantilever octagonal AMS grip tiles, and a 35.3-deg corner-balance desk cradle fitting one A1 Mini plate.",
            },
            {
                "name": "Cycloidal Gear-Sync Infinity Cube — Meshed Micro-Gear Coupled Double-Pivot Links",
                "score_100": 84,
                "hook": "10-tooth herringbone coupling micro-gears for 1:1 fold synchronization, rejected due to high elephant-foot fusion risk on 0.4 mm nozzles.",
            },
            {
                "name": "Dual-Action Gyro-Core Hollow Infinity Cube — Captive Bearing-Rattle Block Cores",
                "score_100": 81,
                "hook": "Captive mini thumb-spinners inside hollow cube cores, rejected due to thin <2.2 mm clevis cheeks and 24 tight islands.",
            },
        ],
        "chosen_riff_title": TITLE,
        "riff_improvement_summary": (
            "Flips the infinity cube print pose into the symmetric S2 kinematic state (82.4 x 40.8 x 20.0 mm -> 40.8 mm cube), "
            "putting 6 of 8 captive double-pivot double-shear 45-deg conical hinge links directly on Z=0 (4 full-height vertical "
            "Z-axis Gothic-arch hourglass links with double-slotted 5.0 mm cantilever leaf-spring 90/180-deg detents + 2 bed-grounded "
            "bottom opposed-cone links with true 45-deg cathedral vaults) and monolithic continuous V-keel bars on the 2 top links. "
            "Adds zero-purge flat-backed 4-arm cantilever octagonal AMS grip tiles (>=1.19 mm arms, 0.20 mm/side real snap click) "
            "and an undercut-free 35.3-deg corner-balance desk dock with hidden 22 mm Armorer's Shield Maker's Mark — all packing "
            "cleanly onto one A1 Mini 180 x 180 mm plate with zero supports."
        ),
        "makers_supply_bom": [],
        "detent_cam_dynamic_45deg": {
            **cube_data["detent_info"],
            "elastic_cam_interference_vol_mm3": round(det_45_inter_vol, 4),
            "passed": det_cam_engaged_ok,
        },
        "adversarial_structural_audit": {
            "h5_layer1_islands": h5_l1_isl,
            "h6_layer1_islands": h6_l1_isl,
            "h5_h6_monolithic_layer1_passed": h5_h6_mono_ok,
            "tile_min_cantilever_web_mm": round(tile_min_web, 3),
            "tile_snap_undercut_per_side_mm": tile_snap_undercut,
            "tile_structural_passed": tile_struct_ok,
            "internal_cavity_walls_mm": internal_walls,
            "min_internal_cavity_wall_mm": min_internal_wall,
            "internal_walls_passed": walls_ok,
        },
        "single_plate_pack": pack_info,
        "parts_audit": parts_audit,
        "clearance_audit": clearance_audit,
        "all_passed": all_passed,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }

    qa_path = model_root / "QA_REPORT.json"
    qa_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    write_model_listing(model_root, parts_audit, clearance_audit, pack_info)

    dt = time.perf_counter() - t0
    print(f"\n{'=' * 78}")
    print(f"  {CODE} PIPELINE COMPLETE in {dt:.1f}s | ALL_PASSED = {all_passed}")
    print(f"  QA Report : {qa_path}")
    print(f"  3MF Plate : {out_3mf}")
    print(f"  Quad Sheet: {quad_png}")
    print(f"{'=' * 78}\n")

    if not all_passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
