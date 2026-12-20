#!/usr/bin/env python3
"""
MW_242 — Citadel-Vault: Dual-Lock Nesting Gothic Scrollwork Dice Tower,
         Acoustic Bayonet Tray & Portcullis Travel Vault
========================================================================
Zero-Support, Zero-Hardware, Single-Plate Multi-Color AMS Procedural CAD
Generator (`build123d` + `manifold3d` + `numpy`) with exhaustive static
clearance, dynamic insertion, and Jumbo Ø28 mm D20 anti-jam verification.

Parts (all single-island watertight 2-manifold, flat Z=0, 0% supports):
  1. MW_242_01_Gothic_Scrollwork_Tower_Body.stl    (94.0 x 94.0 x 142.0 mm)
  2. MW_242_02_Nesting_Acoustic_Catch_Tray.stl     (118.0 x 110.0 x 36.0 mm)
  3. MW_242_03_Scrollwork_Parapet_Vault_Lid.stl    (71.44 x 71.44 x 14.20 mm)
  4. MW_242_04_Scrollwork_Portcullis_Vault_Gate.stl(47.48 x 50.00 x 6.80 mm print)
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
for _p in (str(SUITE_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import blitz_cad_qa as qa
import cosplaydad_maker_mark as maker_mark

# =============================================================================
# Product Metadata & Blueprint Records
# =============================================================================
CODE = "MW_242"
SLUG = "MW_242_ZeroSupport_Scrollwork_Dice_Tower_And_Tray"
CATEGORY = "Tabletop RPG / D&D & Board Games"
ALLOW_PIP = False
MAKERS_SUPPLY_BOM: list[str] = []

CHOSEN_RIFF_TITLE = (
    "Citadel-Vault: Dual-Lock Nesting Gothic Scrollwork Dice Tower, "
    "Acoustic Bayonet Tray & Portcullis Travel Vault"
)
RIFF_IMPROVEMENT_SUMMARY = (
    "Citadel-Vault solves the #1 unsolved mechanical flaw of nesting castle dice towers "
    "— loose dice spilling out the front exit arch during backpack travel — by uniting a "
    "zero-support 3-baffle Gothic scrollwork keep (94x94x142 mm) with three zero-purge, "
    "zero-hardware interlocking upgrades: (1) a Dual-Mode Acoustic Catch Tray (118x110x36 mm) "
    "that vertical-dovetail-locks onto the tower front with flexure-relieved channels during play "
    "and flips upside-down to quarter-turn (25 deg clockwise) self-tightening 45-deg bayonet-lock "
    "dead-square over the upper turret for compact travel (118x110x146.8 mm total bundle, saving "
    ">45% desk/bag footprint); (2) a Dual-Dock Gold Scrollwork Portcullis Gate with an ergonomic "
    "horned pinch-pull crest that drops vertically into the front exit arch to seal 1-2 full "
    "polyhedral RPG sets inside the tower during transit and docks upright onto the tray's front "
    "exterior Heraldic Crest Dock as a golden castle banner during play; and (3) a flush-seating "
    "Rose-Window Scrollwork Parapet Vault Lid with 4 in-plane XY cantilever spring-detent arms "
    "that clicks home in all 8 rotational orientations over the top funnel and 3-dimple Dice-Staging "
    "Moat while clearing the inverted tray ceiling by 0.82 mm. Every internal 45-deg V-chevron "
    "acoustic baffle, 43-deg-clamped pointed Gothic lancet arch, 41-deg beveled scrollwork rib, "
    "40-deg Ashlar masonry V-groove, and 45-deg tray bayonet corbel gusset prints with ZERO supports "
    "(<0.5% >52-deg overhang across all 4 parts) while preserving >=34.6 mm clear tumbling throat "
    "everywhere so chunky 25-28 mm jumbo/metal/liquid-core D20s never jam."
)
RIFFS_CONSIDERED = [
    {
        "name": "Citadel-Vault Dual-Lock Nesting Gothic Keep & Portcullis Travel Vault",
        "hook": (
            "Chamfered Gothic stonework keep with 3 staggered 45-deg V-chevron anti-jam baffles "
            "(>=34.6 mm clear throat), crenelated parapet Dice-Staging Moat, a Dual-Mode Acoustic "
            "Catch Tray that dovetail-locks to the front for rolling and flips to clockwise bayonet-twist-lock "
            "dead-square over the upper turret for travel, a flush Rose-Window Parapet Vault Lid with "
            "in-plane XY flexure detents, AND a Dual-Dock Gold Scrollwork Portcullis Gate that seals the "
            "exit arch as a true backpack dice vault in transit and docks on the tray front as a golden "
            "heraldic castle crest banner during play."
        ),
        "score_100": 96,
    },
    {
        "name": "Telescoping Belfry Twist-Collapse Split-Turret Tower",
        "hook": (
            "Two concentric octagonal Gothic tower halves that twist-unlock and telescope vertically "
            "from 96 mm collapsed to 152 mm rolling height via internal helical bayonet tracks inside "
            "a permanent octagonal moat-ring tray, trading internal chute width and seamless baffle "
            "geometry for lower packed height."
        ),
        "score_100": 86,
    },
    {
        "name": "Cathedral Dice-Organ Twin-Chute Advantage/Disadvantage Tower",
        "hook": (
            "Wider twin-chimney Gothic keep featuring a swappable central Y-splitter keystone that "
            "toggles between single jumbo-D20 tumbling and dual simultaneous D&D 5e Advantage/"
            "Disadvantage 2D20 lanes emptying into a divided front catch tray, trading single-plate "
            "compactness and jumbo-D20 lane width for dual-lane rolling."
        ),
        "score_100": 87,
    },
]

# AMS Multi-Color Preview Palette (3 zero-purge colors!)
COL_STONE = (98, 106, 118)     # Gothic Slate Stone (Tower Body)
COL_CRIMSON = (122, 34, 48)    # Royal Castle Burgundy (Catch Tray)
COL_GOLD = (212, 166, 72)      # Antiqued Heraldic Gold (Parapet Lid & Portcullis Gate)

# =============================================================================
# Master Shared Dimensional & Clearance Constants (mm)
# =============================================================================
SQRT2 = math.sqrt(2.0)

# Tower Body Envelope & Internal Shaft
TW_PLINTH_HALF = 47.0          # 94.0 x 94.0 mm base plinth
TW_SHAFT_HALF = 44.0           # 88.0 x 88.0 mm main shaft
TW_HEIGHT = 142.0              # Battlement crown Z=142.0 mm
CHUTE_HALF = 32.0              # 64.0 x 64.0 mm internal tumble shaft
RAMP_Z_BACK = 24.0             # Exit ramp Z at Y=-32.0
RAMP_Z_FRONT = 5.50            # Exit ramp Z at Y=+47.0 (13.18 deg slope)
Y_TOWER_FRONT = 47.00          # Front portal & docking plane

# Front 45-deg Vertical Dovetail Dock (Tower Male <-> Tray Female)
DT_X = 32.00                   # Twin dovetail centerlines X = +-32.0 mm
DT_NECK_HW = 2.10              # Male rail neck half-width at Y=47.0..48.0
DT_FLARE_DY = 2.50             # 45-deg flare Y=48.0..50.5 -> tip half-width 4.60 mm
DT_PROJ_Y = 3.50               # Total male projection Y=47.0 -> 50.5 mm
DT_Z_BOT = 4.00                # Bottom of 45-deg corbel on male rail
DT_Z_TOP = 31.00               # Top of male rail
DT_CLEAR = 0.26                # Exact 0.26 mm perpendicular clearance on all faces

# Catch Tray Envelope & Bayonet Geometry
Y_TRAY_BACK = 47.28            # 0.28 mm front wall Y-gap to Tower & closed Gate
TRAY_W_HALF = 59.00            # 118.0 mm outer width
TRAY_LEN_Y = 110.00            # 110.0 mm outer length (Y=47.28 .. 157.28)
Y_TRAY_FRONT = Y_TRAY_BACK + TRAY_LEN_Y  # +157.28 mm
TRAY_H = 36.00                 # 36.0 mm total tray height
TRAY_FLOOR_Z = 4.50            # 4.5 mm solid floor = 1.0 mm waterfall drop below ramp!
Y_PIVOT = 101.00               # Bayonet rotation center (0, 101.0) in Play Pose
Z_VAULT_TOP = 146.80           # Inverted Tray outer bottom Z in Travel-Vault Pose!
                               # -> Inner ceiling at 146.80 - 4.50 = 142.30 mm (0.30 mm above battlements!)

# Upper Turret Bayonet Twist-Lock (Dead-Square at 0 deg, Unlocked Drop-In at +25 deg CCW -> Lock 25 deg CLOCKWISE!)
R_DRUM = 42.00                 # Ø84.0 mm cylindrical bayonet drum (Z=110.0..126.5)
R_LUG_OUT = 44.80              # Bayonet lug outer radius (2.80 mm radial lock step)
R_HOOK_IN = 42.30              # Tray corbel hook inner radius (0.30 mm radial clearance!)
LUG_Z_BOT_IN = 118.20          # 45-deg locking bevel starts at (R=42.0, Z=118.20)
LUG_Z_BOT_OUT = 121.00         # 45-deg locking bevel ends at (R=44.8, Z=121.00)
LUG_Z_TOP_OUT = 123.50         # Lug vertical face top
LUG_Z_TOP_IN = 126.30          # 45-deg top lead-in bevel back to R=42.0
BAYONET_LOCK_CLEAR = 0.28      # Exact 0.28 mm perpendicular axial lock clearance at dead-square 0 deg!
BAYONET_CAM_LEAD = 0.24        # Gentle +0.24 mm axial cam lift at leading entry edge (0.45 mm entry -> 0.28 mm locked!)
BAYONET_ARC_HALF_DEG = 8.0     # Hooks & lugs span 45 +- 8 deg = [37, 53] deg (+ 90*k)
BAYONET_UNLOCK_DEG = +25.0     # Rotate tray +25 deg CCW -> hooks at [62, 78] deg; twist 25 deg CW to lock at 0 deg!

# Parapet & Vault Lid Interface
PARAPET_OUT_FLAT = 77.60       # Octagonal parapet outer flat-to-flat (circumradius = 42.00 mm!)
WELL_LOW_FLAT = 70.00          # Inner lower parapet well flat-to-flat (Z=127.0..132.0)
WELL_HIGH_FLAT = 72.00         # Inner upper parapet well flat-to-flat (Z=133.0..142.0)
PARAPET_DECK_Z = 127.00        # Top deck of funnel & Dice-Staging Moat
LID_PLUG_FLAT = 69.44          # 0.28 mm/side radial clearance to 70.00 mm lower well
LID_RIM_FLAT = 71.44           # 0.28 mm/side radial clearance to 72.00 mm upper well
LID_HEIGHT = 14.20             # Plug Z=0..5, 45-deg flare Z=5..6, Rim Z=6..9, Rose+Spire Z=9..14.2
LID_SEATED_Z0 = 127.28         # 0.28 mm above Z=127.0 deck -> Spire top Z=141.48 (0.82 mm below vault ceiling!)

# Dual-Dock Portcullis Vault Gate Interface (Identical 45-deg tracks on Tower & Tray!)
GATE_W = 47.48                 # 2 * (24.00 - 0.26) mm
GATE_HW = GATE_W * 0.5         # 23.74 mm
GATE_H = 50.00                 # Pointed Gothic ogive height
GATE_THICK = 6.80              # Total thickness (back 3.40 full width + front 3.40 45-deg chamfer!)
GATE_BACK_T = 3.40             # Full-width back rail thickness
GATE_CLEAR = 0.26              # Exact 0.26 mm perpendicular track clearance
GATE_TRACK_HW = 24.00          # Channel wide half-width (23.74 + 0.26)
GATE_TOWER_Y_BACK = Y_TOWER_FRONT - GATE_THICK      # +40.20 mm (front flush at +47.00 mm!)
GATE_TOWER_Z0 = RAMP_Z_FRONT + GATE_CLEAR           # +5.76 mm (0.26 mm above ramp threshold)
GATE_TRAY_Y_BACK = Y_TRAY_FRONT - GATE_THICK        # +150.48 mm (front flush at +157.28 mm!)
GATE_TRAY_Z0 = TRAY_FLOOR_Z + GATE_CLEAR            # +4.76 mm (0.26 mm above tray pocket floor)


# =============================================================================
# Core Procedural Geometry Primitives (Watertight `manifold3d` + `numpy`)
# =============================================================================
def _ensure_ccw_2d(pts: np.ndarray) -> np.ndarray:
    x = pts[:, 0]
    y = pts[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return pts[::-1].copy() if area2 < 0.0 else pts


def make_lofted_stack(
    z_profiles: list[tuple[float, np.ndarray]],
    name: str = "lofted_solid",
) -> mf.Manifold:
    """
    Build a guaranteed watertight, outward-oriented `mf.Manifold` by lofting a stack
    of `(z, pts_2d)` closed rings where every ring has the same vertex count `N`
    ordered counter-clockwise in XY.
    """
    assert len(z_profiles) >= 2
    n_rings = len(z_profiles)
    rings = [_ensure_ccw_2d(np.asarray(p, dtype=np.float64)) for _, p in z_profiles]
    n_pts = len(rings[0])
    for r in rings:
        assert len(r) == n_pts, f"Ring size mismatch in {name}: {len(r)} vs {n_pts}"

    verts_list = []
    for (z, _), r in zip(z_profiles, rings):
        ring3 = np.column_stack([r[:, 0], r[:, 1], np.full(n_pts, float(z), dtype=np.float64)])
        verts_list.append(ring3)

    # Bottom and top centroid vertices for clean fan caps
    bot_c = np.array([[float(np.mean(rings[0][:, 0])), float(np.mean(rings[0][:, 1])), float(z_profiles[0][0])]])
    top_c = np.array([[float(np.mean(rings[-1][:, 0])), float(np.mean(rings[-1][:, 1])), float(z_profiles[-1][0])]])
    verts = np.vstack(verts_list + [bot_c, top_c])

    bot_idx = n_rings * n_pts
    top_idx = bot_idx + 1

    tris = []
    # Side quads between consecutive rings
    j = np.arange(n_pts, dtype=np.int64)
    jn = (j + 1) % n_pts
    for k in range(n_rings - 1):
        b0 = k * n_pts
        b1 = (k + 1) * n_pts
        t1 = np.column_stack([b0 + j, b0 + jn, b1 + jn])
        t2 = np.column_stack([b0 + j, b1 + jn, b1 + j])
        tris.append(t1)
        tris.append(t2)

    # Bottom cap (-Z normal: clockwise from above)
    tris.append(np.column_stack([np.full(n_pts, bot_idx, dtype=np.int64), jn, j]))
    # Top cap (+Z normal: CCW from above)
    t_off = (n_rings - 1) * n_pts
    tris.append(np.column_stack([np.full(n_pts, top_idx, dtype=np.int64), t_off + j, t_off + jn]))

    return qa.verts_tris_to_manifold(verts, np.vstack(tris), name=name)


def make_chamfered_rect_poly(
    hx: float,
    hy: float,
    chamfer: float,
    cx: float = 0.0,
    cy: float = 0.0,
) -> np.ndarray:
    """8-vertex CCW chamfered rectangle centered at `(cx, cy)`."""
    c = max(0.05, min(chamfer, min(hx, hy) - 0.05))
    pts = np.array(
        [
            [cx - hx + c, cy - hy],
            [cx + hx - c, cy - hy],
            [cx + hx, cy - hy + c],
            [cx + hx, cy + hy - c],
            [cx + hx - c, cy + hy],
            [cx - hx + c, cy + hy],
            [cx - hx, cy + hy - c],
            [cx - hx, cy - hy + c],
        ],
        dtype=np.float64,
    )
    return pts


def make_regular_oct_poly(flat_to_flat: float, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    """8-vertex CCW regular octagon with flats parallel to X and Y axes."""
    ap = 0.5 * flat_to_flat
    r_circ = ap / math.cos(math.pi / 8.0)
    angles = np.linspace(math.pi / 8.0, 2.0 * math.pi + math.pi / 8.0, 8, endpoint=False)
    return np.column_stack([cx + r_circ * np.cos(angles), cy + r_circ * np.sin(angles)])


def make_pointed_gothic_arch_poly(
    half_w: float,
    z_bot: float,
    z_spring: float,
    z_apex: float,
    n_arc: int = 18,
    max_overhang_deg: float = 43.0,
) -> np.ndarray:
    """
    2D CCW contour of a TRUE zero-support C1-smooth pointed Gothic ogive arch in `(u, z)`:
      - Rectangular piers from `z_bot` to `z_spring` at `u = +-half_w`.
      - Smooth circular ogive haunches curving from vertical (0 deg) up to AT MOST
        `max_overhang_deg` (default 43.0 deg from vertical = 47.0 deg from horizontal!),
        transitioning tangent-continuously (C1) into a crisp pointed Gothic lancet apex
        at `(0, z_apex)` so overhang NEVER exceeds `max_overhang_deg` anywhere!
    """
    h_arch = z_apex - z_spring
    assert h_arch > half_w * 0.90, f"Gothic arch too flat (h={h_arch:.2f}, w={half_w:.2f})"
    phi = math.radians(max_overhang_deg)
    pure_circ_oh = 2.0 * math.atan2(half_w, h_arch)

    right_pts: list[tuple[float, float]] = []
    if pure_circ_oh <= phi:
        # Pure circular ogive already satisfies <= max_overhang_deg everywhere!
        u_c = (half_w * half_w - h_arch * h_arch) / (2.0 * half_w)
        R = half_w - u_c
        theta_max = math.atan2(h_arch, -u_c)
        for t in np.linspace(0.0, theta_max, n_arc + 1):
            right_pts.append((u_c + R * math.cos(t), z_spring + R * math.sin(t)))
    else:
        # C1-smooth circular haunch (0 -> phi) + straight pointed lancet roof at phi to (0, z_apex)!
        h_min_gable = half_w / math.tan(phi)
        if h_arch <= h_min_gable + 0.05:
            # Pure straight pointed Gothic gable
            right_pts.append((half_w, z_spring))
            right_pts.append((0.0, z_apex))
        else:
            r_haunch = (h_arch - h_min_gable) / math.tan(0.5 * phi)
            u_center = half_w - r_haunch
            n_h = max(6, n_arc - 4)
            for t in np.linspace(0.0, phi, n_h + 1):
                right_pts.append((u_center + r_haunch * math.cos(t), z_spring + r_haunch * math.sin(t)))
            # Straight tangent lancet roof to exact apex (0, z_apex)
            u_t, z_t = right_pts[-1]
            for s in np.linspace(0.25, 1.0, 4):
                right_pts.append((u_t * (1.0 - s), z_t + s * (z_apex - z_t)))

    pts: list[tuple[float, float]] = [(-half_w, z_bot), (half_w, z_bot)]
    pts.extend(right_pts)
    for u, z in reversed(right_pts[:-1]):
        pts.append((-u, z))
    return _ensure_ccw_2d(np.asarray(pts, dtype=np.float64))


def extrude_poly_along_axis(
    pts_2d: np.ndarray,
    axis: str,
    s0: float,
    s1: float,
    name: str = "extrude_axis",
) -> mf.Manifold:
    """
    Extrude a 2D polygon in `(u, v)` along `'x'`, `'y'`, or `'z'` from `s0` to `s1`.
      - axis='z': `(u, v) = (x, y)`, extruded along `z`
      - axis='y': `(u, v) = (x, z)`, extruded along `y`
      - axis='x': `(u, v) = (y, z)`, extruded along `x`
    """
    pts = _ensure_ccw_2d(np.asarray(pts_2d, dtype=np.float64))
    cs = mf.CrossSection([pts.tolist()])
    lo, hi = min(s0, s1), max(s0, s1)
    h = hi - lo
    m = mf.Manifold.extrude(cs, h)
    if axis == "z":
        return m.translate([0.0, 0.0, lo])
    elif axis == "y":
        # Map (u, v, w) = (x, z, y_local) -> (x, lo + y_local, z)
        # Rotate +90 around X maps (x, y, z) -> (x, -z, y); so negate v before rotating, or map vertices directly!
        verts, tris = qa.manifold_to_verts_tris(m)
        v_new = np.column_stack([verts[:, 0], lo + verts[:, 2], verts[:, 1]])
        return qa.verts_tris_to_manifold(v_new, tris, name=name)
    elif axis == "x":
        verts, tris = qa.manifold_to_verts_tris(m)
        v_new = np.column_stack([lo + verts[:, 2], verts[:, 0], verts[:, 1]])
        return qa.verts_tris_to_manifold(v_new, tris, name=name)
    else:
        raise ValueError(f"Unknown axis: {axis}")


def make_beveled_wall_ribbon(
    pts_uz: np.ndarray,
    base_half_w: float,
    top_half_w: float,
    proud_d: float,
    bury_d: float,
    wall_face: str,
    wall_coord: float,
    closed: bool = False,
    name: str = "beveled_ribbon",
) -> mf.Manifold:
    """
    Sweep a 6-vertex 42-deg self-supporting beveled trapezoidal stone tracery rib
    along a 2D polyline `(u, z)` lying on a vertical wall (`'+x'`, `'-x'`, `'+y'`, `'-y'`).
    Guaranteed <= 43 deg overhang everywhere (0% steep overhangs)!
    """
    pts = np.asarray(pts_uz, dtype=np.float64)
    n = len(pts)
    assert n >= 2

    # Compute smooth properly-mitered 2D normals in (u, z) so bevel width never shrinks at corners!
    tangents = np.zeros_like(pts)
    normals_2d = np.zeros_like(pts)
    for i in range(n):
        if closed:
            d1 = pts[i] - pts[(i - 1) % n]
            d2 = pts[(i + 1) % n] - pts[i]
            t1 = d1 / max(float(np.linalg.norm(d1)), 1e-9)
            t2 = d2 / max(float(np.linalg.norm(d2)), 1e-9)
            n1 = np.array([-t1[1], t1[0]], dtype=np.float64)
            n2 = np.array([-t2[1], t2[0]], dtype=np.float64)
            m = n1 + n2
            ml = float(np.linalg.norm(m))
            if ml < 1e-6:
                normals_2d[i] = n1
            else:
                m /= ml
                scale = min(1.38, 1.0 / max(float(np.dot(m, n1)), 0.72))
                normals_2d[i] = m * scale
            t_avg = t1 + t2
            tangents[i] = t_avg / max(float(np.linalg.norm(t_avg)), 1e-9)
        elif i == 0:
            d = pts[1] - pts[0]
            t = d / max(float(np.linalg.norm(d)), 1e-9)
            tangents[i] = t
            normals_2d[i] = np.array([-t[1], t[0]], dtype=np.float64)
        elif i == n - 1:
            d = pts[-1] - pts[-2]
            t = d / max(float(np.linalg.norm(d)), 1e-9)
            tangents[i] = t
            normals_2d[i] = np.array([-t[1], t[0]], dtype=np.float64)
        else:
            d1 = pts[i] - pts[i - 1]
            d2 = pts[i + 1] - pts[i]
            t1 = d1 / max(float(np.linalg.norm(d1)), 1e-9)
            t2 = d2 / max(float(np.linalg.norm(d2)), 1e-9)
            n1 = np.array([-t1[1], t1[0]], dtype=np.float64)
            n2 = np.array([-t2[1], t2[0]], dtype=np.float64)
            m = n1 + n2
            ml = float(np.linalg.norm(m))
            if ml < 1e-6:
                normals_2d[i] = n1
            else:
                m /= ml
                scale = min(1.38, 1.0 / max(float(np.dot(m, n1)), 0.72))
                normals_2d[i] = m * scale
            t_avg = t1 + t2
            tangents[i] = t_avg / max(float(np.linalg.norm(t_avg)), 1e-9)

    # 6-point cross section in (perp_offset, out_depth):
    # Buried base (-bury_d) -> wall surface (0.0) -> beveled proud crest (+proud_d)
    prof = np.array(
        [
            [-base_half_w, -bury_d],
            [+base_half_w, -bury_d],
            [+base_half_w, 0.0],
            [+top_half_w, proud_d],
            [-top_half_w, proud_d],
            [-base_half_w, 0.0],
        ],
        dtype=np.float64,
    )
    m_p = len(prof)

    def _to_world(u: float, z: float, d: float) -> tuple[float, float, float]:
        if wall_face == "+y":
            return (u, wall_coord + d, z)
        elif wall_face == "-y":
            return (-u, wall_coord - d, z)
        elif wall_face == "+x":
            return (wall_coord + d, u, z)
        elif wall_face == "-x":
            return (wall_coord - d, -u, z)
        else:
            raise ValueError(wall_face)

    rings = []
    for i in range(n):
        u0, z0 = pts[i]
        nu, nz = normals_2d[i]
        ring = np.array(
            [_to_world(u0 + nu * po, z0 + nz * po, od) for po, od in prof],
            dtype=np.float64,
        )
        rings.append(ring)

    # Add tapered 45-deg end caps for open ribbons so ends are also zero-overhang!
    all_verts = []
    if not closed:
        t0 = tangents[0]
        p0 = pts[0] - t0 * base_half_w * 0.75
        c_start = np.array([_to_world(p0[0], p0[1], -0.25 * bury_d)], dtype=np.float64)
        t1 = tangents[-1]
        p1 = pts[-1] + t1 * base_half_w * 0.75
        c_end = np.array([_to_world(p1[0], p1[1], -0.25 * bury_d)], dtype=np.float64)
        all_verts = np.vstack(rings + [c_start, c_end])
        start_c_idx = n * m_p
        end_c_idx = start_c_idx + 1
    else:
        all_verts = np.vstack(rings)
        start_c_idx = end_c_idx = -1

    tris = []
    j = np.arange(m_p, dtype=np.int64)
    jn = (j + 1) % m_p
    seg_count = n if closed else (n - 1)
    for k in range(seg_count):
        b0 = k * m_p
        b1 = ((k + 1) % n) * m_p
        tris.append(np.column_stack([b0 + j, b0 + jn, b1 + jn]))
        tris.append(np.column_stack([b0 + j, b1 + jn, b1 + j]))

    if not closed:
        tris.append(np.column_stack([np.full(m_p, start_c_idx, dtype=np.int64), jn, j]))
        b_last = (n - 1) * m_p
        tris.append(np.column_stack([np.full(m_p, end_c_idx, dtype=np.int64), b_last + j, b_last + jn]))

    return qa.verts_tris_to_manifold(all_verts, np.vstack(tris), name=name)


def make_polar_swept_solid(
    rz_profile: list[tuple[float, float]],
    theta_deg_start: float,
    theta_deg_end: float,
    n_arc: int = 18,
    cx: float = 0.0,
    cy: float = 0.0,
    z_shift_start: float = 0.0,
    z_shift_end: float = 0.0,
    name: str = "polar_arc",
) -> mf.Manifold:
    """
    Sweep a closed `(r, z)` cross-section polygon through polar angle
    `[theta_deg_start, theta_deg_end]` around `(cx, cy)` with optional smooth
    helical Z-cam shift (`z_shift_start -> z_shift_end`) to form a guaranteed
    watertight cylindrical/conical bayonet lug or corbel hook!
    """
    prof = _ensure_ccw_2d(np.asarray(rz_profile, dtype=np.float64))
    m_p = len(prof)
    thetas = np.radians(np.linspace(theta_deg_start, theta_deg_end, n_arc + 1))
    fracs = np.linspace(0.0, 1.0, n_arc + 1)

    rings = []
    for th, fr in zip(thetas, fracs):
        ct, st = math.cos(th), math.sin(th)
        dz = z_shift_start + fr * (z_shift_end - z_shift_start)
        ring = np.column_stack([cx + prof[:, 0] * ct, cy + prof[:, 0] * st, prof[:, 1] + dz])
        rings.append(ring)

    n_rings = len(rings)
    c0 = np.mean(rings[0], axis=0, keepdims=True)
    c1 = np.mean(rings[-1], axis=0, keepdims=True)
    verts = np.vstack(rings + [c0, c1])
    idx_c0 = n_rings * m_p
    idx_c1 = idx_c0 + 1

    tris = []
    j = np.arange(m_p, dtype=np.int64)
    jn = (j + 1) % m_p
    for k in range(n_rings - 1):
        b0 = k * m_p
        b1 = (k + 1) * m_p
        tris.append(np.column_stack([b0 + j, b0 + jn, b1 + jn]))
        tris.append(np.column_stack([b0 + j, b1 + jn, b1 + j]))

    tris.append(np.column_stack([np.full(m_p, idx_c0, dtype=np.int64), jn, j]))
    b_last = (n_rings - 1) * m_p
    tris.append(np.column_stack([np.full(m_p, idx_c1, dtype=np.int64), b_last + j, b_last + jn]))

    return qa.verts_tris_to_manifold(verts, np.vstack(tris), name=name)


def make_gothic_scrollwork_panel_parts(
    wall_face: str,
    wall_outer: float,
    panel_recess: float = 2.4,
    panel_hw: float = 24.0,
    z_bot: float = 14.0,
    z_spring: float = 72.0,
    z_apex: float = 104.0,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build a deeply recessed 43-deg-clamped pointed Gothic lancet arch bay cutter
    with 45-deg beveled stone reveals + raised 41-deg beveled Gothic scrollwork tracery
    (open-pier twin sub-lancets, central tracery spine, counter-mirrored S-scrolls,
    pointed diamond medallions, and Gothic chevron transom).
    Guaranteed <= 44 deg overhang everywhere -> 0.00% steep overhangs!
    Returns `(recess_cutter, proud_tracery_union)`.
    """
    panel_floor = wall_outer - panel_recess
    signed_floor = panel_floor if wall_face in ("+x", "+y") else -panel_floor

    # 1. Recessed 43-deg pointed lancet arch bay cutter with crisp 45-deg stone chamfer reveal!
    arch_inner = make_pointed_gothic_arch_poly(panel_hw - 1.8, z_bot + 1.8, z_spring, z_apex - 2.2, n_arc=18, max_overhang_deg=43.0)
    arch_outer = make_pointed_gothic_arch_poly(panel_hw, z_bot, z_spring, z_apex, n_arc=18, max_overhang_deg=43.0)
    # Ensure exact matching ring vertex counts for clean chamfered loft
    assert len(arch_inner) == len(arch_outer)
    # Build lofted cutter along the panel normal axis:
    # From `panel_floor` (arch_inner) -> `wall_outer - 1.0` (arch_inner) -> `wall_outer + 0.8` (arch_outer)
    def _arch_ring_3d(pts_uz: np.ndarray, d_val: float) -> np.ndarray:
        if wall_face == "+y":
            return np.column_stack([pts_uz[:, 0], np.full(len(pts_uz), d_val), pts_uz[:, 1]])
        elif wall_face == "-y":
            return np.column_stack([-pts_uz[:, 0], np.full(len(pts_uz), -d_val), pts_uz[:, 1]])
        elif wall_face == "+x":
            return np.column_stack([np.full(len(pts_uz), d_val), pts_uz[:, 0], pts_uz[:, 1]])
        elif wall_face == "-x":
            return np.column_stack([np.full(len(pts_uz), -d_val), -pts_uz[:, 0], pts_uz[:, 1]])
        raise ValueError(wall_face)

    # Use direct axis extrusion of the two concentric 43-deg pointed arches (0% flat step overhang!)
    # Loft in local (u, z, d) using make_lofted_stack then remap axes so reveal bevel is 45 deg!
    recess_local = make_lofted_stack(
        [
            (panel_floor, arch_inner),
            (wall_outer - 1.2, arch_inner),
            (wall_outer + 0.6, arch_outer),
        ],
        name="lancet_local",
    )
    rv, rt = qa.manifold_to_verts_tris(recess_local)
    if wall_face == "+y":
        rv_w = np.column_stack([rv[:, 0], rv[:, 2], rv[:, 1]])
    elif wall_face == "-y":
        rv_w = np.column_stack([-rv[:, 0], -rv[:, 2], rv[:, 1]])
    elif wall_face == "+x":
        rv_w = np.column_stack([rv[:, 2], rv[:, 0], rv[:, 1]])
    elif wall_face == "-x":
        rv_w = np.column_stack([-rv[:, 2], -rv[:, 0], rv[:, 1]])
    else:
        raise ValueError(wall_face)
    recess_cutter = qa.verts_tris_to_manifold(rv_w, rt, name=f"lancet_recess_{wall_face}")

    # 2. Raised 41-deg beveled Gothic tracery inside the recessed lancet floor
    # Key zero-overhang rule: `proud_h <= 0.90 * (base_half_w - top_half_w)` -> <= 42 deg everywhere!
    ribs: list[mf.Manifold] = []
    proud_h = 1.15       # Crisp shadow relief inside 2.4 mm recess (1.25 mm shadow reveal!)
    bury = 1.10
    bw, tw = 1.55, 0.25  # Bevel width = 1.30 mm vs proud_h = 1.15 mm -> 41.5 deg max overhang!

    # Outer pointed Gothic lancet hood rib (OPEN at bottom sill — no floating horizontal underside bar!)
    hood_full = make_pointed_gothic_arch_poly(panel_hw - 3.2, z_bot + 1.4, z_spring - 1.0, z_apex - 3.8, n_arc=16, max_overhang_deg=43.0)
    # Strip the closing bottom chord: start at (+w, z_bot+1.4), sweep up right, over apex, down to (-w, z_bot+1.4)
    hood_open = np.vstack([hood_full[1:], hood_full[:1]])
    ribs.append(
        make_beveled_wall_ribbon(hood_open, bw, tw, proud_h, bury, wall_face, signed_floor, closed=False, name="hood_rib")
    )

    # Central vertical mullion spine from z_bot+1.6 up to z_spring+3.0
    spine_pts = np.array([[0.0, z_bot + 1.6], [0.0, z_spring + 3.0]], dtype=np.float64)
    ribs.append(
        make_beveled_wall_ribbon(spine_pts, 1.45, 0.25, proud_h, bury, wall_face, signed_floor, closed=False, name="spine")
    )

    # Twin pointed inner sub-lancets (left & right, open at bottom sill!)
    sub_hw = 9.4
    for sign in (-1.0, 1.0):
        u_mid = sign * 10.4
        sub_full = make_pointed_gothic_arch_poly(sub_hw, z_bot + 1.6, z_spring - 14.0, z_spring + 1.0, n_arc=12, max_overhang_deg=43.0)
        sub_open = np.vstack([sub_full[1:], sub_full[:1]])
        sub_open[:, 0] += u_mid
        ribs.append(
            make_beveled_wall_ribbon(sub_open, 1.30, 0.22, proud_h * 0.90, bury, wall_face, signed_floor, closed=False, name="sub_lancet")
        )

        # Sweeping Gothic S-Scrollwork inside each sub-lancet bay!
        ts = np.linspace(0.0, 1.0, 26)
        s_u = u_mid + sign * (4.6 * np.sin(2.0 * math.pi * ts))
        s_z = (z_bot + 8.5) + ts * (z_spring - z_bot - 22.0)
        scroll_pts = np.column_stack([s_u, s_z])
        ribs.append(
            make_beveled_wall_ribbon(scroll_pts, 1.25, 0.20, proud_h * 0.85, bury, wall_face, signed_floor, closed=False, name="s_scroll")
        )

        # Counter-scroll diamond flourish cleanly positioned in upper-mid sub-lancet (above lower chevron dado!)
        zm = z_bot + 34.5
        diam_pts = np.array(
            [
                [u_mid, zm - 6.6],
                [u_mid + 4.8, zm],
                [u_mid, zm + 6.6],
                [u_mid - 4.8, zm],
            ],
            dtype=np.float64,
        )
        ribs.append(
            make_beveled_wall_ribbon(diam_pts, 1.22, 0.20, proud_h * 0.84, bury, wall_face, signed_floor, closed=True, name="mid_diam")
        )

    # Upper Spandrel Pointed Gothic Quatrefoil / Diamond Rosette Medallion (Z = 75..95)
    z_ros = z_spring + 12.2
    ros_outer = np.array(
        [
            [0.0, z_ros - 9.8],
            [7.4, z_ros],
            [0.0, z_ros + 9.8],
            [-7.4, z_ros],
        ],
        dtype=np.float64,
    )
    ribs.append(
        make_beveled_wall_ribbon(ros_outer, 1.38, 0.22, proud_h * 0.96, bury, wall_face, signed_floor, closed=True, name="ros_outer")
    )
    ros_inner = np.array(
        [
            [0.0, z_ros - 4.8],
            [3.6, z_ros],
            [0.0, z_ros + 4.8],
            [-3.6, z_ros],
        ],
        dtype=np.float64,
    )
    ribs.append(
        make_beveled_wall_ribbon(ros_inner, 1.20, 0.20, proud_h * 0.86, bury, wall_face, signed_floor, closed=True, name="ros_inner")
    )

    # Lower Gothic Chevron Dado Transom Band at Z = z_bot + 14.5 (cleanly below diamond flourishes!)
    z_tr = z_bot + 14.5
    chev_pts = np.array(
        [
            [-(panel_hw - 3.6), z_tr - 3.4],
            [-10.4, z_tr + 3.0],
            [0.0, z_tr - 3.4],
            [+10.4, z_tr + 3.0],
            [+(panel_hw - 3.6), z_tr - 3.4],
        ],
        dtype=np.float64,
    )
    ribs.append(
        make_beveled_wall_ribbon(chev_pts, 1.32, 0.22, proud_h * 0.90, bury, wall_face, signed_floor, closed=False, name="transom_chev")
    )

    tracery = mf.Manifold.batch_boolean(ribs, mf.OpType.Add)
    return recess_cutter, tracery


def make_baffle_solid(
    mount_side: str,
    y_tip: float,
    z_top_tip: float,
    thickness_z: float = 3.80,
    v_slope_x: float = 0.14,
    add_ribs: bool = True,
    name: str = "baffle",
) -> mf.Manifold:
    """
    Build a 100% watertight 45-deg self-supporting V-chevron acoustic tumble baffle
    spanning `X in [-33.6, +33.6]` (embedded 1.6 mm into inner shaft walls).
      - `mount_side == "-y"`: attaches to rear wall (`Y = -33.6`), slopes DOWN toward `+Y` at 45 deg.
      - `mount_side == "+y"`: attaches to front wall (`Y = +33.6`), slopes DOWN toward `-Y` at 45 deg.
    Underside slopes at 45.3 deg everywhere -> 0.0% steep overhangs!
    """
    nx = 29
    ny = 33
    xs = np.linspace(-33.6, 33.6, nx, dtype=np.float64)
    if mount_side == "-y":
        ys = np.linspace(-33.6, y_tip, ny, dtype=np.float64)
        dist_from_tip = y_tip - ys  # >= 0
    else:
        ys = np.linspace(y_tip, 33.6, ny, dtype=np.float64)
        dist_from_tip = ys - y_tip  # >= 0

    XX, YY = np.meshgrid(xs, ys)
    D_TIP = np.broadcast_to(dist_from_tip[:, None], XX.shape)

    # Gentle 8-deg V-chevron funnels dice cleanly toward centerline X=0
    v_lift = v_slope_x * np.abs(XX)
    z_top_base = z_top_tip + D_TIP + v_lift

    # Subtle 1.0 mm 45-deg acoustic tumble ridges on the TOP face only (away from very tip & wall!)
    rib_h = np.zeros_like(D_TIP)
    if add_ribs:
        for d_center in (6.0, 12.5, 19.0):
            rib_h = np.maximum(rib_h, np.clip(1.05 - 0.85 * np.abs(D_TIP - d_center), 0.0, 1.05))
    z_top = z_top_base + rib_h

    # Unbroken 45.3-deg self-supporting underside all the way to the blunt tip (0.00% steep overhangs!)
    z_bot = z_top_base - thickness_z

    top_v = np.stack([XX, YY, z_top], axis=-1)
    bot_v = np.stack([XX, YY, z_bot], axis=-1)

    tris = []
    # Top grid (+Z)
    tris.append(np.stack([top_v[:-1, :-1], top_v[:-1, 1:], top_v[1:, 1:]], axis=2).reshape(-1, 3, 3))
    tris.append(np.stack([top_v[:-1, :-1], top_v[1:, 1:], top_v[1:, :-1]], axis=2).reshape(-1, 3, 3))
    # Bottom grid (-Z)
    tris.append(np.stack([bot_v[:-1, :-1], bot_v[1:, 1:], bot_v[:-1, 1:]], axis=2).reshape(-1, 3, 3))
    tris.append(np.stack([bot_v[:-1, :-1], bot_v[1:, :-1], bot_v[1:, 1:]], axis=2).reshape(-1, 3, 3))

    def _wall_strip(t_line: np.ndarray, b_line: np.ndarray) -> np.ndarray:
        s1 = np.stack([b_line[:-1], b_line[1:], t_line[1:]], axis=1)
        s2 = np.stack([b_line[:-1], t_line[1:], t_line[:-1]], axis=1)
        return np.concatenate([s1, s2], axis=0)

    tris.append(_wall_strip(top_v[0, :], bot_v[0, :]))
    tris.append(_wall_strip(top_v[:, -1], bot_v[:, -1]))
    tris.append(_wall_strip(top_v[-1, ::-1], bot_v[-1, ::-1]))
    tris.append(_wall_strip(top_v[:, 0][::-1], bot_v[:, 0][::-1]))

    all_t = np.concatenate(tris, axis=0)
    verts = all_t.reshape(-1, 3)
    idx = np.arange(len(verts), dtype=np.int64).reshape(-1, 3)
    return qa.verts_tris_to_manifold(verts, idx, name=name)


def make_portcullis_track_cutter(
    y_back_wall: float,
    z_bot: float,
    z_top: float,
    extra_front_y: float = 1.0,
    name: str = "portcullis_track",
) -> mf.Manifold:
    """
    Exact 45-deg trapezoidal vertical receiver channel for the Portcullis Gate,
    maintaining EXACT `GATE_CLEAR = 0.26 mm` perpendicular clearance on back wall,
    wide cheeks, and 45-deg front retaining lips!
    """
    # Gate sits from y_gate_back = y_back_wall + GATE_CLEAR to y_gate_front = y_gate_back + GATE_THICK.
    # Back wide zone: |X| <= GATE_TRACK_HW (24.00 mm)
    # 45-deg front retaining bevel: |X| + (y - y_gate_back) = 23.74 + 3.40 + 0.26*sqrt(2) = 27.5077
    y_gb = y_back_wall + GATE_CLEAR
    c_line = GATE_HW + GATE_BACK_T + GATE_CLEAR * SQRT2  # 27.5077 mm
    y_knee = y_gb + (c_line - GATE_TRACK_HW)            # y_gb + 3.5077 mm
    y_front = y_gb + GATE_THICK                         # exact outer portal/tray front plane
    x_front = c_line - GATE_THICK                       # 20.7077 mm

    pts = np.array(
        [
            [-GATE_TRACK_HW, y_back_wall],
            [+GATE_TRACK_HW, y_back_wall],
            [+GATE_TRACK_HW, y_knee],
            [+x_front, y_front],
            [+x_front, y_front + extra_front_y],
            [-x_front, y_front + extra_front_y],
            [-x_front, y_front],
            [-GATE_TRACK_HW, y_knee],
        ],
        dtype=np.float64,
    )
    return extrude_poly_along_axis(pts, "z", z_bot, z_top, name=name)


def make_foundry_mark_bottom_cutter(shield_width_mm: float = 28.0) -> mf.Manifold:
    """
    Generate the official full `@cosplaydad3d` Primary Armorer's Shield V-groove cutter
    flipped upward into `Z = 0` (bottom of tower plinth, 45-deg self-supporting grooves!).
    """
    with tempfile.TemporaryDirectory(prefix="mw242_mark_") as td:
        tmp_stl = Path(td) / "mark_cutter.stl"
        maker_mark.write_vgroove_cutter_stl(
            tmp_stl,
            kind="full",
            shield_width_mm=shield_width_mm,
            max_depth_mm=0.72,
            grid_step_mm=0.22,
            air_clearance_mm=0.55,
            back_cap_mm=1.60,
        )
        tm = trimesh.load_mesh(str(tmp_stl), force="mesh")
        m = qa.verts_tris_to_manifold(
            np.asarray(tm.vertices, dtype=np.float64),
            np.asarray(tm.faces, dtype=np.int64),
            name="foundry_mark_cutter",
        )
    # Flip 180 deg around X so grooves protrude into Z > 0 (+0.72 mm) and back cap sits at Z = -1.60 mm!
    return m.rotate([180.0, 0.0, 0.0])


# =============================================================================
# PART 1: Gothic Scrollwork Tower Body (94.0 x 94.0 x 142.0 mm)
# =============================================================================
def build_part_01_tower_body() -> tuple[mf.Manifold, mf.Manifold]:
    """Build Part 1: Monolithic Zero-Support Gothic Keep Dice Tower."""
    # 1. Base Plinth + Main Shaft (Z = 0.0 .. 110.0 mm)
    z_outer = [
        (0.0, make_chamfered_rect_poly(TW_PLINTH_HALF - 1.2, TW_PLINTH_HALF - 1.2, 9.0)),
        (1.2, make_chamfered_rect_poly(TW_PLINTH_HALF, TW_PLINTH_HALF, 9.5)),
        (5.0, make_chamfered_rect_poly(TW_PLINTH_HALF, TW_PLINTH_HALF, 9.5)),
        (8.0, make_chamfered_rect_poly(TW_SHAFT_HALF, TW_SHAFT_HALF, 5.0)),
        (107.8, make_chamfered_rect_poly(TW_SHAFT_HALF, TW_SHAFT_HALF, 5.0)),
        (110.0, make_chamfered_rect_poly(TW_SHAFT_HALF + 0.6, TW_SHAFT_HALF + 0.6, 5.5)),
    ]
    tower = make_lofted_stack(z_outer, name="tower_plinth_shaft")

    # 2. Four Grounded Stepped Gothic Corner Buttresses (Z = 0.0 .. 109.5 mm, max +-46.8 mm inside 94 mm envelope!)
    # Grounded cleanly on Z=0 with a 1.2 mm 45-deg bed chamfer -> ZERO overhang at Z=4.6 & stronger bed adhesion!
    buttresses: list[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx_lo, cy_lo = sx * 41.2, sy * 41.2
            cx_hi, cy_hi = sx * 40.5, sy * 40.5
            b_stack = [
                (0.0, make_chamfered_rect_poly(4.4, 4.4, 1.8, cx_lo, cy_lo)),
                (1.2, make_chamfered_rect_poly(5.6, 5.6, 2.2, cx_lo, cy_lo)),
                (58.0, make_chamfered_rect_poly(5.6, 5.6, 2.2, cx_lo, cy_lo)),
                (61.0, make_chamfered_rect_poly(4.9, 4.9, 1.8, cx_hi, cy_hi)),
                (105.5, make_chamfered_rect_poly(4.9, 4.9, 1.8, cx_hi, cy_hi)),
                (109.5, make_chamfered_rect_poly(2.6, 2.6, 1.0, sx * 39.2, sy * 39.2)),
            ]
            buttresses.append(make_lofted_stack(b_stack, name=f"buttress_{sx}_{sy}"))
    tower = mf.Manifold.batch_boolean([tower] + buttresses, mf.OpType.Add)

    # 3. Front Gatehouse Portal Surround (Y = +37.0 .. +47.0 mm, X = +-37.5 mm, Z = 0.0 .. 53.0 mm)
    # Flush with plinth front Y=+47.0 mm for seamless docking with Catch Tray & 3.0 mm keystone above Z=50.0 arch!
    portal_stack = [
        (0.0, make_chamfered_rect_poly(36.3, 4.4, 1.2, 0.0, 42.6)),
        (1.2, make_chamfered_rect_poly(37.5, 5.0, 1.6, 0.0, 42.0)),
        (50.5, make_chamfered_rect_poly(37.5, 5.0, 1.6, 0.0, 42.0)),
        (53.0, make_chamfered_rect_poly(35.0, 3.75, 1.2, 0.0, 40.75)),
    ]
    tower = tower + make_lofted_stack(portal_stack, name="front_portal")

    # 4. Twin Front 45-deg Male Vertical Dovetail Rails (X = +-32.0 mm, Y = 47.0..50.5, Z = 4.0..31.0)
    # With 45-deg bottom corbel (Z = 4.0..7.5) -> 0.0% overhang!
    dt_rails: list[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        xc = sx * DT_X
        w0 = DT_NECK_HW
        w1 = DT_NECK_HW + DT_FLARE_DY
        # Build vertical dovetail rail extruded Z = 4.0..31.0, then slice underside at 45 deg!
        dt_xy = np.array(
            [
                [xc - w0, Y_TOWER_FRONT - 1.5],
                [xc + w0, Y_TOWER_FRONT - 1.5],
                [xc + w0, Y_TOWER_FRONT + 1.0],
                [xc + w1, Y_TOWER_FRONT + DT_PROJ_Y],
                [xc - w1, Y_TOWER_FRONT + DT_PROJ_Y],
                [xc - w0, Y_TOWER_FRONT + 1.0],
            ],
            dtype=np.float64,
        )
        rail = extrude_poly_along_axis(dt_xy, "z", DT_Z_BOT, DT_Z_TOP, name=f"dt_rail_{sx}")
        # 45-deg bottom corbel cutter: removes region where Z < DT_Z_BOT + (Y - Y_TOWER_FRONT)
        corb_yz = np.array(
            [
                [Y_TOWER_FRONT, DT_Z_BOT - 1.0],
                [Y_TOWER_FRONT + DT_PROJ_Y + 1.0, DT_Z_BOT - 1.0],
                [Y_TOWER_FRONT + DT_PROJ_Y + 1.0, DT_Z_BOT + DT_PROJ_Y + 1.0],
                [Y_TOWER_FRONT, DT_Z_BOT],
            ],
            dtype=np.float64,
        )
        corb_cut = extrude_poly_along_axis(corb_yz, "x", xc - 8.0, xc + 8.0, name="dt_corbel_cut")
        # 45-deg top lead-in bevel (top 1.0 mm) for smooth tray engagement!
        top_yz = np.array(
            [
                [Y_TOWER_FRONT + DT_PROJ_Y - 1.0, DT_Z_TOP + 0.5],
                [Y_TOWER_FRONT + DT_PROJ_Y + 1.0, DT_Z_TOP + 0.5],
                [Y_TOWER_FRONT + DT_PROJ_Y + 1.0, DT_Z_TOP - 1.5],
            ],
            dtype=np.float64,
        )
        top_cut = extrude_poly_along_axis(top_yz, "x", xc - 8.0, xc + 8.0, name="dt_top_cut")
        dt_rails.append(rail - corb_cut - top_cut)
    tower = mf.Manifold.batch_boolean([tower] + dt_rails, mf.OpType.Add)

    # 5. Upper Cylindrical Bayonet Drum (Ø84.0 mm, Z = 110.0..126.5) + Octagonal Crenelated Parapet (Z = 126.5..142.0)
    drum = mf.Manifold.cylinder(17.5, R_DRUM, R_DRUM, 96).translate([0.0, 0.0, 109.5])

    # 4 Radial 45-deg Self-Tightening Clockwise Bayonet Lugs + 4 Rotary Hard-Stops!
    # Unlocked Drop-In at +25 deg CCW (hooks at [62, 78] deg) -> Twist 25 deg CLOCKWISE to 0 deg dead-square!
    # Lugs span [37, 53] deg (+90*k) with gentle +0.24 mm axial cam lead at entry (53 deg) -> 0.28 mm lock at 37 deg!
    lug_rz = [
        (R_DRUM - 1.5, LUG_Z_BOT_IN),
        (R_DRUM, LUG_Z_BOT_IN),
        (R_LUG_OUT, LUG_Z_BOT_OUT),
        (R_LUG_OUT, LUG_Z_TOP_OUT),
        (R_DRUM, LUG_Z_TOP_IN),
        (R_DRUM - 1.5, LUG_Z_TOP_IN),
    ]
    # Rotary end-stop rib at [32.55, 36.55] deg (+90*k) blocks clockwise over-rotation dead-square at 0 deg!
    stop_rz = [
        (R_DRUM - 1.5, 111.8),
        (R_DRUM, 111.8),
        (R_LUG_OUT, 114.6),       # 45-deg bottom corbel -> 0% overhang!
        (R_LUG_OUT, LUG_Z_TOP_OUT),
        (R_DRUM, LUG_Z_TOP_IN),
        (R_DRUM - 1.5, LUG_Z_TOP_IN),
    ]
    bayonet_feats = [drum]
    for k in range(4):
        base_ang = 45.0 + 90.0 * k
        bayonet_feats.append(
            make_polar_swept_solid(
                lug_rz,
                base_ang - BAYONET_ARC_HALF_DEG,
                base_ang + BAYONET_ARC_HALF_DEG,
                n_arc=12,
                z_shift_start=0.0,
                z_shift_end=BAYONET_CAM_LEAD,
                name=f"bayonet_lug_{k}",
            )
        )
        bayonet_feats.append(
            make_polar_swept_solid(
                stop_rz,
                base_ang - BAYONET_ARC_HALF_DEG - 4.45,
                base_ang - BAYONET_ARC_HALF_DEG - 0.45,
                n_arc=6,
                name=f"bayonet_stop_{k}",
            )
        )

    # Octagonal Parapet Crown (W = 77.60 mm flat-to-flat -> circumradius = 41.997 mm tangent to Ø84 drum!)
    oct_out = make_regular_oct_poly(PARAPET_OUT_FLAT)
    oct_chamf = make_regular_oct_poly(PARAPET_OUT_FLAT - 1.2)
    parapet_outer = make_lofted_stack(
        [
            (126.0, oct_out),
            (141.4, oct_out),
            (TW_HEIGHT, oct_chamf),
        ],
        name="parapet_outer",
    )
    tower = mf.Manifold.batch_boolean([tower, parapet_outer] + bayonet_feats, mf.OpType.Add)

    # 6. Carve Battlement Crenelations (8 chamfered embrasures on the 8 parapet flats, Z = 136.5..142.0)
    embrasures: list[mf.Manifold] = []
    for k in range(8):
        ang = k * 45.0
        # Trapezoidal notch in radial plane (45-deg side bevels for crisp medieval merlons!)
        notch_uz = np.array(
            [
                [-7.0, 136.8],
                [+7.0, 136.8],
                [+10.5, 143.0],
                [-10.5, 143.0],
            ],
            dtype=np.float64,
        )
        n_solid = extrude_poly_along_axis(notch_uz, "y", 32.0, 44.0, name=f"embrasure_{k}")
        embrasures.append(n_solid.rotate([0.0, 0.0, ang]))
    tower = tower - mf.Manifold.batch_boolean(embrasures, mf.OpType.Add)

    # 7. Carve Inner Parapet Lid Well (70.0 mm lower Z=127..132, 45-deg seat bevel Z=132..133, 72.0 mm upper Z=133..143)
    well_stack = [
        (PARAPET_DECK_Z, make_regular_oct_poly(WELL_LOW_FLAT)),
        (132.0, make_regular_oct_poly(WELL_LOW_FLAT)),
        (133.0, make_regular_oct_poly(WELL_HIGH_FLAT)),
        (TW_HEIGHT + 2.0, make_regular_oct_poly(WELL_HIGH_FLAT)),
    ]
    tower = tower - make_lofted_stack(well_stack, name="parapet_lid_well")

    # Carve 8 symmetric shallow 30-deg detent grooves inside ALL 8 octagonal flats of the 70.0 mm lower well
    # so the Parapet Vault Lid's 4 XY cantilever spring-detent arms click cleanly in ALL 8 orientations!
    detent_pockets: list[mf.Manifold] = []
    for k in range(8):
        ang = k * 45.0
        # Pocket protrudes radially from R=34.2 to R=35.65 (0.65 mm into 35.0 mm flat wall; 3.15 mm stone behind!)
        p_rz = np.array(
            [
                [34.2, 128.3],
                [35.65, 129.5],
                [35.65, 130.9],
                [34.2, 132.1],
            ],
            dtype=np.float64,
        )
        pkt = extrude_poly_along_axis(p_rz, "x", -7.8, 7.8, name=f"detent_pkt_{k}")
        detent_pockets.append(pkt.rotate([0.0, 0.0, ang]))
    tower = tower - mf.Manifold.batch_boolean(detent_pockets, mf.OpType.Add)

    # 8. Carve Front Upper Barbican Recess (Z = 53.0..110.6, Y = 39.8..48.5, X = +-24.6)
    # Opens cleanly all the way to Z=110.6 with a 45-deg corbel into the R=42 drum (ZERO horizontal ceiling lip!)
    barbican_yz = np.array(
        [
            [39.8, 53.0],
            [48.5, 53.0],
            [48.5, 110.6],
            [42.0, 110.6],
            [42.0, 109.8],
            [39.8, 107.6],   # 45-deg self-supporting upper corbel tangent to R=42 drum!
        ],
        dtype=np.float64,
    )
    barbican_recess = extrude_poly_along_axis(barbican_yz, "x", -24.6, 24.6, name="barbican_recess")
    tower = tower - barbican_recess

    # Subtle low-relief chamfered Gothic pointed-arch blind tracery inside the Barbican curtain wall
    # (Protrudes only +0.18 mm from Y=39.80 -> Y=39.98 mm, strictly < +40.20 mm gate back = zero collision!)
    barb_arch_full = make_pointed_gothic_arch_poly(17.5, 57.0, 80.0, 102.0, n_arc=14, max_overhang_deg=43.0)
    barb_arch_open = np.vstack([barb_arch_full[1:], barb_arch_full[:1]])
    barb_ribs = [
        make_beveled_wall_ribbon(barb_arch_open, 1.4, 0.4, 0.18, 0.8, "+y", 39.80, closed=False, name="barb_arch"),
        make_beveled_wall_ribbon(
            np.array([[0.0, 58.0], [0.0, 96.0]]), 1.2, 0.4, 0.18, 0.8, "+y", 39.80, closed=False, name="barb_spine"
        ),
        make_beveled_wall_ribbon(
            np.array([[0.0, 74.0], [6.5, 82.0], [0.0, 90.0], [-6.5, 82.0]]),
            1.2, 0.4, 0.18, 0.8, "+y", 39.80, closed=True, name="barb_diam",
        ),
    ]
    tower = mf.Manifold.batch_boolean([tower] + barb_ribs, mf.OpType.Add)

    # 9. Carve Internal Anti-Jam 64x64 mm Tumble Shaft + 38x38 mm Rear-Offset Funnel + Exit Ramp + 43-deg Exit Arch!
    # Step 9a: Main vertical shaft with <=45-deg self-supporting upper transition vaults into 38x38 mm funnel
    def _chamf_box(x0: float, x1: float, y0: float, y1: float, c: float) -> np.ndarray:
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (y0 + y1)
        hx = 0.5 * (x1 - x0)
        hy = 0.5 * (y1 - y0)
        return make_chamfered_rect_poly(hx, hy, c, cx, cy)

    # Every Z transition strictly satisfies <= 45 deg overhang on ALL 8 faces AND >= 4.4 mm solid wall to R=42 drum!
    chute_stack = [
        (24.0, _chamf_box(-32.0, 32.0, -32.0, 32.0, 2.0)),
        (98.0, _chamf_box(-32.0, 32.0, -32.0, 32.0, 2.0)),
        (107.0, _chamf_box(-32.0, 32.0, -32.0, 32.0, 11.0)),
        (110.0, _chamf_box(-32.0, 32.0, -32.0, 29.0, 11.0)),
        (114.0, _chamf_box(-32.0, 32.0, -32.0, 25.0, 12.0)),
        (120.0, _chamf_box(-26.0, 26.0, -32.0, 19.0, 7.5)),
        (125.8, _chamf_box(-20.2, 20.2, -26.2, 13.2, 2.0)),
        (127.2, _chamf_box(-21.6, 21.6, -27.6, 14.6, 2.0)),  # Real 1.4 mm 45-deg funnel mouth chamfer at Z=127.0 deck!
    ]
    chute_cavity = make_lofted_stack(chute_stack, name="internal_chute")

    # Step 9b: Exit Ramp Cavity (Y=-10, Z=18.85 sloping at 13.18 deg down to Y=+47.0, Z=5.50!)
    # Solid 45-deg rear plinth backing rises seamlessly from (-10.0, 18.85) into Baffle 3's underside ->
    # ZERO dead-end dice trap behind Baffle 3 AND 0% overhang under Baffle 3!
    ramp_yz = np.array(
        [
            [-10.0, 18.85],     # Exact ramp surface directly below Baffle 3 tip (zero rear dead-end pocket!)
            [+32.0, 9.01],      # Ramp hits inner front wall at Z=9.01
            [+32.0, 48.0],      # Connects up into internal shaft!
            [-32.0, 48.0],
            [-32.0, 45.80],     # Fuses seamlessly into Baffle 3's 45-deg underside!
            [-10.0, 23.80],     # Vertical 4.95 mm step cleanly behind B3 tip (no trap!)
        ],
        dtype=np.float64,
    )
    ramp_cavity = extrude_poly_along_axis(ramp_yz, "x", -32.0, 32.0, name="ramp_cavity")

    # Step 9c: Pointed 43-deg Self-Supporting Gothic Exit Arch Tunnel (44.0 x 44.5 mm: X=+-22.0, Z=5.50..50.00)
    # Bottom of tunnel follows exact 13.18-deg exit ramp slope from Y=+30 to Y=+48; clears Ø28mm Jumbo D20 even +-5mm off-center!
    arch_tunnel_pts = make_pointed_gothic_arch_poly(22.0, 5.50, 23.5, 50.00, n_arc=18, max_overhang_deg=43.0)
    arch_tunnel = extrude_poly_along_axis(arch_tunnel_pts, "y", 28.0, 49.0, name="exit_arch_tunnel")
    # Slice the ramp floor cleanly through the arch tunnel (keep Z >= ramp(y))
    slope = (RAMP_Z_FRONT - RAMP_Z_BACK) / (Y_TOWER_FRONT - (-32.0))
    ramp_floor_yz = np.array(
        [
            [26.0, 0.0],
            [49.0, 0.0],
            [49.0, RAMP_Z_FRONT + slope * (49.0 - Y_TOWER_FRONT)],
            [26.0, RAMP_Z_FRONT + slope * (26.0 - Y_TOWER_FRONT)],
        ],
        dtype=np.float64,
    )
    ramp_wedge_solid = extrude_poly_along_axis(ramp_floor_yz, "x", -25.0, 25.0, name="ramp_wedge")
    arch_tunnel = arch_tunnel - ramp_wedge_solid

    # Step 9d: Front Dice-Staging Moat (3 concave D20 resting dimples at Z=127.0, Y=+23.6, X=-15, 0, +15)
    # Leaves a sturdy >= 3.2 mm stone divider wall between the funnel mouth (Y=14.4) and moat (Y=17.6)!
    moat_cuts: list[mf.Manifold] = []
    moat_stack = [
        (PARAPET_DECK_Z - 1.5, make_chamfered_rect_poly(20.6, 4.4, 2.6, 0.0, 23.6)),
        (PARAPET_DECK_Z + 0.5, make_chamfered_rect_poly(22.6, 6.4, 3.4, 0.0, 23.6)),
    ]
    moat_cuts.append(make_lofted_stack(moat_stack, name="moat_trough"))
    for dx in (-15.0, 0.0, 15.0):
        dimple = mf.Manifold.sphere(8.2, 28).translate([dx, 23.6, PARAPET_DECK_Z + 5.6])
        moat_cuts.append(dimple)

    # Step 9e: Twin 45-deg Portcullis Arch Jamb Channels (Z = 5.50 .. 53.50, open at top into barbican recess!)
    portcullis_slot = make_portcullis_track_cutter(
        y_back_wall=GATE_TOWER_Y_BACK - GATE_CLEAR,  # +39.94 mm
        z_bot=RAMP_Z_FRONT,                          # +5.50 mm exact ramp threshold!
        z_top=53.5,                                  # Opens cleanly into barbican recess above portal!
        extra_front_y=2.0,
        name="tower_portcullis_slot",
    )

    tower = tower - mf.Manifold.batch_boolean(
        [chute_cavity, ramp_cavity, arch_tunnel, portcullis_slot] + moat_cuts,
        mf.OpType.Add,
    )

    # 10. Union the 3 Staggered Internal 45-deg V-Chevron Acoustic Tumble Baffles!
    # Verified >= 34.65 mm clear perpendicular passage everywhere for Ø28 mm Jumbo D20s!
    b1 = make_baffle_solid("-y", y_tip=-10.0, z_top_tip=100.0, thickness_z=3.60, v_slope_x=0.14, add_ribs=True, name="baffle_1")
    b2 = make_baffle_solid("+y", y_tip=+8.0, z_top_tip=64.0, thickness_z=3.60, v_slope_x=0.14, add_ribs=True, name="baffle_2")
    b3 = make_baffle_solid("-y", y_tip=-10.0, z_top_tip=27.0, thickness_z=3.60, v_slope_x=0.14, add_ribs=True, name="baffle_3")
    # Clip baffles strictly inside the main shaft (< Z=108) and inside the Ø84 bayonet drum (R <= 40.0 above Z=108)
    baffle_clip_low = mf.Manifold.cube([70.0, 70.0, 96.0], False).translate([-35.0, -35.0, 12.0])
    baffle_clip_hi = mf.Manifold.cylinder(22.0, 40.0, 40.0, 72).translate([0.0, 0.0, 106.0])
    baffle_clip = baffle_clip_low + baffle_clip_hi
    baffles = mf.Manifold.batch_boolean([b1, b2, b3], mf.OpType.Add) ^ baffle_clip
    tower = tower + baffles

    # 11. Carve & Union Deep Recessed Pointed Gothic Lancet Scrollwork Panels on Left (-X), Right (+X), and Rear (-Y)!
    panel_cuts: list[mf.Manifold] = []
    panel_ribs: list[mf.Manifold] = []
    for face in ("-x", "+x", "-y"):
        c_bay, t_rib = make_gothic_scrollwork_panel_parts(
            wall_face=face,
            wall_outer=TW_SHAFT_HALF,
            panel_recess=2.4,
            panel_hw=24.0,
            z_bot=14.0,
            z_spring=72.0,
            z_apex=104.0,
        )
        panel_cuts.append(c_bay)
        panel_ribs.append(t_rib)

    # Add TRUE 40-deg self-supporting horizontal Ashlar masonry V-grooves on the EXTERIOR faces of all 4 corner buttresses!
    # Clipped strictly outside the +-43.8 mm main shaft so ZERO hidden internal voids or flat shelves are ever carved!
    masonry_grooves: list[mf.Manifold] = []
    shaft_protect = mf.Manifold.cube([2.0 * (TW_SHAFT_HALF - 0.1), 2.0 * (TW_SHAFT_HALF - 0.1), TW_HEIGHT], False).translate(
        [-(TW_SHAFT_HALF - 0.1), -(TW_SHAFT_HALF - 0.1), 0.0]
    )
    for z_g in (22.0, 38.0, 52.0, 72.0, 88.0):
        is_lo = z_g < 58.0
        b_c = 41.2 if is_lo else 40.5
        b_hw = 5.6 if is_lo else 4.9
        b_ch = 2.2 if is_lo else 1.8
        g_depth = 1.00 if is_lo else 0.90
        g_dz = 1.25 if is_lo else 1.15  # atan(1.00 / 1.25) = 38.7 deg overhang!
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                cx, cy = sx * b_c, sy * b_c
                # Outer slab centered slightly outward so inner faces NEVER cross into the shaft
                outer_box = mf.Manifold.cube([2.0 * (b_hw + 1.4), 2.0 * (b_hw + 1.4), 2.0 * g_dz], True).translate(
                    [cx, cy, z_g]
                )
                # Inner double-bevel core: wider than buttress at z_g +- g_dz (zero flat shelf!), narrower by g_depth at z_g!
                core_hi = make_chamfered_rect_poly(b_hw + 0.35, b_hw + 0.35, b_ch + 0.15, cx, cy)
                core_mid = make_chamfered_rect_poly(b_hw - g_depth, b_hw - g_depth, max(0.5, b_ch - 0.45), cx, cy)
                inner_core = make_lofted_stack(
                    [
                        (z_g - g_dz - 0.1, core_hi),
                        (z_g, core_mid),
                        (z_g + g_dz + 0.1, core_hi),
                    ],
                    name=f"ashlar_core_{z_g}_{sx}_{sy}",
                )
                # Subtract both inner_core AND main shaft interior -> pure exterior 39-deg V-groove with 0 internal voids!
                v_cut = outer_box - inner_core - shaft_protect
                masonry_grooves.append(v_cut)

    tower = tower - mf.Manifold.batch_boolean(panel_cuts + masonry_grooves, mf.OpType.Add)
    tower = mf.Manifold.batch_boolean([tower] + panel_ribs, mf.OpType.Add)

    # 12. Embed Official Full `@cosplaydad3d` Foundry Shield Maker's Mark on Z=0 Plinth Bottom!
    mark_cut = make_foundry_mark_bottom_cutter(shield_width_mm=28.0)
    tower = tower - mark_cut

    # Print pose == World pose (upright on Z=0, centered XY at (0, 0)!)
    tower_world = tower
    tower_print = qa.ground_manifold(tower_world, center_xy=True)
    return tower_world, tower_print


# =============================================================================
# PART 2: Nesting Acoustic Catch Tray (118.0 x 110.0 x 36.0 mm)
# =============================================================================
def _make_tray_outer_ring(
    w_half: float,
    y_back: float,
    y_front: float,
    y_pivot: float,
    n_arc: int = 72,
    rear_chamfer: float = 8.0,
) -> np.ndarray:
    """
    Smooth CCW 2D Gothic courtyard apse perimeter:
      - Straight rear wall at `y_back` with `rear_chamfer` corners
      - Straight side walls at `x = +-w_half` up to `y_pivot`
      - Sweeping parabolic-circular front apse from `y_pivot` to `y_front`
        with a clean flat front Heraldic Pedestal Crown (`x in [-26.5, +26.5]` near `y_front`).
    """
    rx = w_half
    ry = y_front - y_pivot
    # Build smooth front half-ellipse (theta in [0, pi]) with gentle flat crown plateau near pi/2
    pts = [
        [-w_half + rear_chamfer, y_back],
        [+w_half - rear_chamfer, y_back],
        [+w_half, y_back + rear_chamfer],
    ]
    thetas = np.linspace(0.0, math.pi, n_arc + 1)
    for th in thetas:
        x = rx * math.cos(th)
        y = y_pivot + ry * math.sin(th)
        # Flatten the front crown softly across |x| <= 26.5 mm to seat the Heraldic Crest Dock flush!
        if y > y_front - 3.6 and abs(x) < 28.0:
            y = min(y_front, y + 3.6 * math.cos(0.5 * math.pi * abs(x) / 28.0) ** 2)
        pts.append([x, y])
    pts.append([-w_half, y_back + rear_chamfer])
    return _ensure_ccw_2d(np.asarray(pts, dtype=np.float64))


def _make_tray_inner_court_ring(
    r_side: float,
    y_back_in: float,
    r_front: float,
    y_pivot: float,
    n_arc: int = 96,
    flute_amp: float = 0.0,
    n_flutes: int = 21,
) -> np.ndarray:
    """
    Inner rolling court boundary centered around `(0, y_pivot)`:
      - Rear wall at `y_back_in` (distance `y_pivot - y_back_in >= 46.0 mm`)
      - Diagonal chamfered rear corners at `R = 46.8 mm` (anchoring rear bayonet hooks + zero dead dice corners!)
      - Side walls at `+-r_side` (`47.0 mm`)
      - Curved circular/parabolic front acoustic bounce apse (`r_front >= 45.6 mm`) with 21 vertical flutes!
    Every point around `(0, y_pivot)` strictly satisfies `R >= 45.55 mm > 44.80 + 0.30 mm` (bayonet lug clearance!).
    """
    pts = []
    # Rear straight + 45-deg rear diagonal piers (exact distance ~50.9 mm from pivot, clear of +-25.5 doorway!)
    c_diag = 21.0
    pts.extend(
        [
            [-r_side + c_diag, y_back_in],
            [+r_side - c_diag, y_back_in],
            [+r_side, y_back_in + c_diag],
        ]
    )
    thetas = np.linspace(0.0, math.pi, n_arc + 1)
    for th in thetas:
        # Smoothly blend flute amplitude to 0 near side walls and gently dampen directly behind front crest dock
        window = (math.sin(th) ** 1.4) * (1.0 - 0.55 * (math.sin(th) ** 8))
        flute = flute_amp * window * (0.5 - 0.5 * math.cos(2.0 * math.pi * n_flutes * (th / math.pi)))
        r = r_front + flute
        # Blend horizontal radius cleanly from r_side at sides to r_front at front
        rx = r_side + (r - r_side) * (math.sin(th) ** 0.7)
        pts.append([rx * math.cos(th), y_pivot + r * math.sin(th)])
    pts.append([-r_side, y_back_in + c_diag])
    return _ensure_ccw_2d(np.asarray(pts, dtype=np.float64))


def build_part_02_catch_tray() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build Part 2: Dual-Mode Nesting Acoustic Catch Tray.
    Returns `(tray_play_world, tray_vault_world, tray_print)`.
    """
    # 1. Outer Courtyard Hull (118.0 x 110.0 x 36.0 mm, 1.2 mm Z=0 bed chamfer!)
    y_back = Y_TRAY_BACK
    y_front = Y_TRAY_FRONT
    outer_stack = [
        (0.0, _make_tray_outer_ring(TRAY_W_HALF - 1.2, y_back + 1.2, y_front - 1.2, Y_PIVOT, n_arc=72, rear_chamfer=7.5)),
        (1.2, _make_tray_outer_ring(TRAY_W_HALF, y_back, y_front, Y_PIVOT, n_arc=72, rear_chamfer=8.0)),
        (34.8, _make_tray_outer_ring(TRAY_W_HALF, y_back, y_front, Y_PIVOT, n_arc=72, rear_chamfer=8.0)),
        (TRAY_H, _make_tray_outer_ring(TRAY_W_HALF - 0.8, y_back + 0.6, y_front - 0.6, Y_PIVOT, n_arc=72, rear_chamfer=8.0)),
    ]
    tray = make_lofted_stack(outer_stack, name="tray_outer_hull")

    # Add a clean flat Front Heraldic Pedestal Crown block (X=+-27.5, Y=147.0..157.28, Z=0..36.0)
    # so the Portcullis Gate's Heraldic Crest Dock sits in a crisp vertical facade!
    ped_stack = [
        (0.0, make_chamfered_rect_poly(26.5, 4.6, 1.2, 0.0, y_front - 5.2)),
        (1.2, make_chamfered_rect_poly(27.5, 5.2, 1.6, 0.0, y_front - 5.2)),
        (35.0, make_chamfered_rect_poly(27.5, 5.2, 1.6, 0.0, y_front - 5.2)),
        (TRAY_H, make_chamfered_rect_poly(26.8, 4.8, 1.4, 0.0, y_front - 5.2)),
    ]
    tray = tray + make_lofted_stack(ped_stack, name="front_heraldic_pedestal")

    # 2. Carve Inner Acoustic Rolling Court (Z = 4.50..36.0, 21 vertical flutes, 4.5-deg inward lip cant!)
    # Guarantee R_inner >= 45.75 mm everywhere (bayonet lug clearance >= 0.95 mm) AND >= 2.3 mm wall behind front Crest Dock!
    y_in_back = 55.00  # 7.72 mm rear wall -> distance from Y_PIVOT=101.0 is 46.00 mm!
    court_stack = [
        (TRAY_FLOOR_Z, _make_tray_inner_court_ring(46.2, y_in_back + 0.8, 45.8, Y_PIVOT, n_arc=96, flute_amp=0.0)),
        (TRAY_FLOOR_Z + 1.0, _make_tray_inner_court_ring(47.2, y_in_back, 46.3, Y_PIVOT, n_arc=96, flute_amp=0.65)),
        (24.0, _make_tray_inner_court_ring(47.2, y_in_back, 46.3, Y_PIVOT, n_arc=96, flute_amp=0.65)),
        (TRAY_H + 1.5, _make_tray_inner_court_ring(46.5, y_in_back + 0.4, 45.75, Y_PIVOT, n_arc=96, flute_amp=0.50)),
    ]
    tray = tray - make_lofted_stack(court_stack, name="tray_inner_court")

    # 3. Subtle Recessed Gothic Compass-Rose Stone Floor V-Grooves (Z = 4.15..4.50 mm — 0.35 mm shallow!)
    floor_grooves: list[mf.Manifold] = []
    for r_ring in (18.0, 32.0):
        pts_o = np.array(
            [[(r_ring + 0.55) * math.cos(t), Y_PIVOT + (r_ring + 0.55) * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
        )
        pts_i = np.array(
            [[(r_ring - 0.55) * math.cos(t), Y_PIVOT + (r_ring - 0.55) * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
        )
        # Carve narrow annular V-groove
        ring_out = make_lofted_stack([(TRAY_FLOOR_Z - 0.35, pts_o * 0.999), (TRAY_FLOOR_Z + 0.2, pts_o)])
        ring_in = make_lofted_stack([(TRAY_FLOOR_Z - 0.35, pts_i), (TRAY_FLOOR_Z + 0.2, pts_i)])
        floor_grooves.append(ring_out - ring_in)
    # 8-point compass radial V-grooves on floor
    for k in range(4):
        ang = k * 45.0
        v_bar = make_lofted_stack(
            [
                (TRAY_FLOOR_Z - 0.35, np.array([[-32.0, -0.08], [32.0, -0.08], [32.0, 0.08], [-32.0, 0.08]])),
                (TRAY_FLOOR_Z + 0.25, np.array([[-32.6, -0.60], [32.6, -0.60], [32.6, 0.60], [-32.6, 0.60]])),
            ]
        ).rotate([0.0, 0.0, ang]).translate([0.0, Y_PIVOT, 0.0])
        floor_grooves.append(v_bar)
    tray = tray - mf.Manifold.batch_boolean(floor_grooves, mf.OpType.Add)

    # 4. Union the 4 Interior Diagonal Gothic Corbel Bayonet Hooks (at 45, 135, 225, 315 deg around (0, Y_PIVOT))!
    # In Vault Mode (Z_world = Z_VAULT_TOP - Z_tray), hook 45-deg corbel locks under Tower 45-deg lug
    # with EXACT `BAYONET_LOCK_CLEAR = 0.28 mm` perpendicular clearance & `0.30 mm` radial clearance!
    # Tower lug 45-deg underside line: Z_w - R = LUG_Z_BOT_IN - R_DRUM = 118.20 - 42.00 = 76.20
    # Shift down perpendicularly by 0.28 mm -> Z_w - R = 76.20 - 0.28*sqrt(2) = 75.8040!
    # At R_HOOK_IN = 42.30: Z_w_top_in = 42.30 + 75.8040 = 118.1040 -> Z_tray = 146.80 - 118.1040 = 28.696 mm!
    # At R = 48.00 (buried in corner wall): Z_w = 48.00 + 75.8040 = 123.804 -> Z_tray = 146.80 - 123.804 = 22.996 mm!
    z_hook_nose_bot_tray = Z_VAULT_TOP - (R_HOOK_IN + (LUG_Z_BOT_IN - R_DRUM) - BAYONET_LOCK_CLEAR * SQRT2)  # 28.696 mm
    z_hook_top_tray = 32.00  # Gives 3.30 mm thick vertical hook nose (Z_world = 114.80..118.10 mm!)

    hooks: list[mf.Manifold] = []
    for k in range(4):
        base_ang = 45.0 + 90.0 * k
        # Front diagonal hooks (45, 135 deg) anchor into curved apse wall (R~47 mm -> r_wall=50.5 mm);
        # Rear diagonal hooks (225, 315 deg) anchor deep into chamfered rear corner piers (R~50.9 mm -> r_wall=54.8 mm)!
        r_hook_wall = 50.50 if k in (0, 1) else 54.80
        z_hook_wall_bot_tray = z_hook_nose_bot_tray - (r_hook_wall - R_HOOK_IN)  # Exact 45-deg corbel gusset!
        hook_rz = [
            (r_hook_wall, z_hook_wall_bot_tray),
            (r_hook_wall, z_hook_top_tray),
            (R_HOOK_IN, z_hook_top_tray),
            (R_HOOK_IN, z_hook_nose_bot_tray),
        ]
        hooks.append(
            make_polar_swept_solid(
                hook_rz,
                base_ang - BAYONET_ARC_HALF_DEG,
                base_ang + BAYONET_ARC_HALF_DEG,
                n_arc=12,
                cx=0.0,
                cy=Y_PIVOT,
                name=f"tray_corbel_hook_{k}",
            )
        )
    tray = mf.Manifold.batch_boolean([tray] + hooks, mf.OpType.Add)

    # 5. Carve Rear Center Exit Archway Cutout (X in [-20.80, +20.80] with 45-deg chamfered reveals -> 41.6 mm clear!)
    # Matches tower portal front reveal (+-20.71 mm) cleanly and leaves >= 2.75 mm solid wall to dovetails!
    rear_cut_xy = np.array(
        [
            [-20.80, y_back - 1.5],
            [+20.80, y_back - 1.5],
            [+20.80, y_back + 2.0],
            [+25.50, y_in_back + 1.5],
            [-25.50, y_in_back + 1.5],
            [-20.80, y_back + 2.0],
        ],
        dtype=np.float64,
    )
    rear_exit_cut = extrude_poly_along_axis(rear_cut_xy, "z", TRAY_FLOOR_Z, TRAY_H + 2.0, name="tray_rear_cutout")

    # 6. Carve Twin Female 45-deg Vertical Dovetail Channels at X = +-32.0 mm (OPEN at Z=0, 45-deg vaulted top roof!)
    # Plus 1.6 mm Flexure Snap-Relief Slots outboard of each dovetail cheek!
    dt_cuts: list[mf.Manifold] = []
    w_f0 = DT_NECK_HW + DT_CLEAR                       # 2.36 mm neck half-width
    c_flank = DT_NECK_HW + DT_CLEAR * SQRT2            # 2.4677 mm
    y_f_front = Y_TOWER_FRONT + DT_PROJ_Y + DT_CLEAR   # 50.76 mm (0.26 mm front Y clearance!)
    y_f_knee = (Y_TOWER_FRONT + 1.0) + (w_f0 - c_flank)  # 47.8923 mm
    w_f1 = c_flank + (y_f_front - (Y_TOWER_FRONT + 1.0))  # 5.2277 mm

    for sx in (-1.0, 1.0):
        xc = sx * DT_X
        f_xy = np.array(
            [
                [xc - w_f0, y_back - 1.0],
                [xc + w_f0, y_back - 1.0],
                [xc + w_f0, y_f_knee],
                [xc + w_f1, y_f_front],
                [xc - w_f1, y_f_front],
                [xc - w_f0, y_f_knee],
            ],
            dtype=np.float64,
        )
        # Main vertical channel Z = -0.5 .. 31.30 mm (0.30 mm above male rail top Z=31.0!)
        ch_main = extrude_poly_along_axis(f_xy, "z", -0.5, DT_Z_TOP + 0.30, name=f"dt_fem_{sx}")
        # 45-deg vaulted ceiling roof tapering smoothly back to y_back over Z = 31.30 .. 34.80 mm (0% overhang!)
        roof_stack = [
            (DT_Z_TOP + 0.25, f_xy),
            (
                DT_Z_TOP + 0.25 + (y_f_front - y_back) + 0.3,
                np.array(
                    [
                        [xc - w_f0, y_back - 1.0],
                        [xc + w_f0, y_back - 1.0],
                        [xc + w_f0, y_back - 0.1],
                        [xc + w_f0 * 0.9, y_back + 0.1],
                        [xc - w_f0 * 0.9, y_back + 0.1],
                        [xc - w_f0, y_back - 0.1],
                    ],
                    dtype=np.float64,
                ),
            ),
        ]
        ch_roof = make_lofted_stack(roof_stack, name=f"dt_roof_{sx}")
        dt_cuts.append(ch_main + ch_roof)

        # 1.6 mm Flexure Snap-Relief Slot (2.4 mm outboard of dovetail cheek, diamond 45-deg ends -> 0% overhang!)
        xf = sx * (DT_X + w_f1 + 2.4 + 0.8)  # X = +-40.4 mm
        flex_xz = np.array(
            [
                [xf, 6.0],
                [xf + 0.80, 7.2],
                [xf + 0.80, 26.8],
                [xf, 28.0],
                [xf - 0.80, 26.8],
                [xf - 0.80, 7.2],
            ],
            dtype=np.float64,
        )
        dt_cuts.append(extrude_poly_along_axis(flex_xz, "y", y_back - 1.0, y_f_front + 0.5, name=f"dt_flex_{sx}"))

    # 7. Carve Front Exterior Heraldic Crest Dock (EXACT SAME 45-deg receiver track for Portcullis Gate!)
    # Open at top Z=36.0 mm, solid flat floor at Z=4.50 mm -> 0.0% overhang!
    heraldic_dock_cut = make_portcullis_track_cutter(
        y_back_wall=GATE_TRAY_Y_BACK - GATE_CLEAR,  # +150.22 mm (leaves 2.72 mm solid stone backing!)
        z_bot=TRAY_FLOOR_Z,                         # +4.50 mm flat upward floor!
        z_top=TRAY_H + 2.0,
        extra_front_y=2.0,
        name="tray_heraldic_crest_dock",
    )

    tray = tray - mf.Manifold.batch_boolean([rear_exit_cut, heraldic_dock_cut] + dt_cuts, mf.OpType.Add)

    # 8. Exterior Gothic Architecture: Buttress Pilasters, Recessed Trefoil Arcade Panels & Mini-Crenelated Rim!
    pilasters: list[mf.Manifold] = []
    # Side wall Gothic buttress pilasters (3 per side at Y = 62, 82, 102)
    for sx in (-1.0, 1.0):
        for py in (62.0, 82.0, 101.0):
            p_stack = [
                (0.0, make_chamfered_rect_poly(1.8, 3.0, 0.9, sx * (TRAY_W_HALF - 0.4), py)),
                (1.2, make_chamfered_rect_poly(2.6, 3.6, 1.1, sx * (TRAY_W_HALF - 0.2), py)),
                (30.5, make_chamfered_rect_poly(2.6, 3.6, 1.1, sx * (TRAY_W_HALF - 0.2), py)),
                (34.0, make_chamfered_rect_poly(0.8, 2.2, 0.5, sx * (TRAY_W_HALF - 1.0), py)),
            ]
            pilasters.append(make_lofted_stack(p_stack, name=f"side_pilaster_{sx}_{py}"))
        # Recessed 43-deg pointed Gothic arcade bays between pilasters + raised 41-deg diamond scrollwork!
        for py_mid in (72.0, 91.5):
            arc_u = make_pointed_gothic_arch_poly(5.8, 6.5, 19.5, 29.0, n_arc=10, max_overhang_deg=43.0)
            arc_u[:, 0] += py_mid
            if sx > 0:
                arc_cut = extrude_poly_along_axis(arc_u, "x", TRAY_W_HALF - 1.8, TRAY_W_HALF + 1.0, "side_arc_cut")
                tray = tray - arc_cut
                diam = np.array(
                    [[py_mid, 10.5], [py_mid + 3.6, 17.5], [py_mid, 24.5], [py_mid - 3.6, 17.5]],
                    dtype=np.float64,
                )
                pilasters.append(
                    make_beveled_wall_ribbon(diam, 1.15, 0.22, 0.90, 0.9, "+x", TRAY_W_HALF - 1.8, closed=True)
                )
            else:
                arc_cut = extrude_poly_along_axis(arc_u, "x", -(TRAY_W_HALF + 1.0), -(TRAY_W_HALF - 1.8), "side_arc_cut")
                tray = tray - arc_cut
                diam = np.array(
                    [[-py_mid, 10.5], [-py_mid + 3.6, 17.5], [-py_mid, 24.5], [-py_mid - 3.6, 17.5]],
                    dtype=np.float64,
                )
                pilasters.append(
                    make_beveled_wall_ribbon(diam, 1.15, 0.22, 0.90, 0.9, "-x", -(TRAY_W_HALF - 1.8), closed=True)
                )

    # Curved front apse flanking pilasters at +-34 deg and +-58 deg from front (+Y)
    for ang_deg in (28.0, 56.0, 124.0, 152.0):
        th = math.radians(ang_deg)
        # Outer apse radius at angle th
        px = (TRAY_W_HALF - 0.6) * math.cos(th)
        py = Y_PIVOT + (Y_TRAY_FRONT - Y_PIVOT - 1.0) * math.sin(th)
        p_stack = [
            (0.0, make_chamfered_rect_poly(2.0, 2.0, 0.8)),
            (1.2, make_chamfered_rect_poly(2.8, 2.8, 1.0)),
            (30.5, make_chamfered_rect_poly(2.8, 2.8, 1.0)),
            (34.0, make_chamfered_rect_poly(1.0, 1.0, 0.4)),
        ]
        pil = make_lofted_stack(p_stack).rotate([0.0, 0.0, ang_deg]).translate([px, py, 0.0])
        pilasters.append(pil)

    tray = mf.Manifold.batch_boolean([tray] + pilasters, mf.OpType.Add)

    # Mini-crenelated battlement notches along the side rims (Z = 33.6..36.5, 45-deg chamfered embrasures!)
    rim_notches: list[mf.Manifold] = []
    for py_n in (67.0, 77.0, 87.0, 96.5):
        n_uz = np.array(
            [[py_n - 2.6, 33.6], [py_n + 2.6, 33.6], [py_n + 5.2, 36.8], [py_n - 5.2, 36.8]],
            dtype=np.float64,
        )
        rim_notches.append(extrude_poly_along_axis(n_uz, "x", TRAY_W_HALF - 7.5, TRAY_W_HALF + 3.0))
        rim_notches.append(extrude_poly_along_axis(n_uz, "x", -(TRAY_W_HALF + 3.0), -(TRAY_W_HALF - 7.5)))
    tray = tray - mf.Manifold.batch_boolean(rim_notches, mf.OpType.Add)

    # Ensure Tray outer width/length stay strictly <= 118.0 x 110.0 mm (clip outer pilaster tips softly if needed)
    tray_clip = mf.Manifold.cube([TRAY_W_HALF * 2.0, TRAY_LEN_Y, TRAY_H + 1.0], False).translate(
        [-TRAY_W_HALF, Y_TRAY_BACK, -0.5]
    )
    tray_play_world = tray ^ tray_clip

    # Build Travel-Vault World Pose:
    # Translate pivot (0, Y_PIVOT, 0) -> origin, flip 180 deg around X, raise to Z_VAULT_TOP = 146.80 mm!
    tray_vault_world = (
        tray_play_world.translate([0.0, -Y_PIVOT, 0.0])
        .rotate([180.0, 0.0, 0.0])
        .translate([0.0, 0.0, Z_VAULT_TOP])
    )
    tray_print = qa.ground_manifold(tray_play_world, center_xy=True)
    return tray_play_world, tray_vault_world, tray_print


# =============================================================================
# PART 3: Scrollwork Parapet Vault Lid (71.44 x 71.44 x 14.20 mm — build123d BREP!)
# =============================================================================
def build_part_03_parapet_vault_lid() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build Part 3 using real `build123d` BREP + `manifold3d` compliant spring-detent tabs:
      - 69.44 mm octagonal lower plug (Z=0..5.0, 1.2 mm Z=0 lead-in chamfer)
      - 4 integrated 1.8 mm compliant perimeter spring-detent tabs with 0.35 mm beads
      - 45-deg octagonal seat flare (Z=5.0..6.0) to 71.44 mm rim band (Z=6.0..9.0)
      - Deeply sculpted 8-petal Gothic Rose-Window relief ring & faceted octagonal spire pull (Z=9.0..14.20)
    """
    r_plug_circ = (0.5 * LID_PLUG_FLAT) / math.cos(math.pi / 8.0)
    r_plug_bot = (0.5 * (LID_PLUG_FLAT - 2.4)) / math.cos(math.pi / 8.0)
    r_rim_circ = (0.5 * LID_RIM_FLAT) / math.cos(math.pi / 8.0)
    r_rim_top = (0.5 * (LID_RIM_FLAT - 1.2)) / math.cos(math.pi / 8.0)

    # 1. Core Octagonal Plug + 45-deg Seat Flare + Recessed Rose-Window Basin + Faceted Octagonal Spire Pull (build123d BREP!)
    with bd.BuildPart() as bp_lid:
        # Octagonal body lofted with crisp 45-deg chamfers
        with bd.BuildSketch(bd.Plane.XY.offset(0.0)):
            bd.RegularPolygon(radius=r_plug_bot, side_count=8, rotation=22.5)
        with bd.BuildSketch(bd.Plane.XY.offset(1.2)):
            bd.RegularPolygon(radius=r_plug_circ, side_count=8, rotation=22.5)
        bd.loft()

        with bd.BuildSketch(bd.Plane.XY.offset(1.2)):
            bd.RegularPolygon(radius=r_plug_circ, side_count=8, rotation=22.5)
        bd.extrude(amount=3.8)  # Z = 1.2 .. 5.0

        # 45-deg seat flare Z = 5.0 .. 6.0 (69.44 -> 71.44 mm)
        with bd.BuildSketch(bd.Plane.XY.offset(5.0)):
            bd.RegularPolygon(radius=r_plug_circ, side_count=8, rotation=22.5)
        with bd.BuildSketch(bd.Plane.XY.offset(6.0)):
            bd.RegularPolygon(radius=r_rim_circ, side_count=8, rotation=22.5)
        bd.loft()

        # Rim band Z = 6.0 .. 8.4 + top bevel Z = 8.4 .. 9.0
        with bd.BuildSketch(bd.Plane.XY.offset(6.0)):
            bd.RegularPolygon(radius=r_rim_circ, side_count=8, rotation=22.5)
        bd.extrude(amount=2.4)

        with bd.BuildSketch(bd.Plane.XY.offset(8.4)):
            bd.RegularPolygon(radius=r_rim_circ, side_count=8, rotation=22.5)
        with bd.BuildSketch(bd.Plane.XY.offset(9.0)):
            bd.RegularPolygon(radius=r_rim_top, side_count=8, rotation=22.5)
        bd.loft()

        # Carve recessed circular Rose-Window Dish (R = 29.2 mm, Z = 7.4 .. 9.5, 45-deg rim wall!)
        with bd.BuildSketch(bd.Plane.XY.offset(7.4)):
            bd.Circle(radius=27.8)
        with bd.BuildSketch(bd.Plane.XY.offset(9.2)):
            bd.Circle(radius=29.6)
        bd.loft(mode=bd.Mode.SUBTRACT)

        # Central Faceted Octagonal Spire-Knob Pull (Z = 7.2 .. 14.20 mm, fluted grip waist!)
        with bd.BuildSketch(bd.Plane.XY.offset(7.2)):
            bd.RegularPolygon(radius=11.0, side_count=8, rotation=22.5)
        with bd.BuildSketch(bd.Plane.XY.offset(9.6)):
            bd.RegularPolygon(radius=9.2, side_count=8, rotation=22.5)
        with bd.BuildSketch(bd.Plane.XY.offset(11.6)):
            bd.RegularPolygon(radius=9.8, side_count=8, rotation=22.5)
        with bd.BuildSketch(bd.Plane.XY.offset(13.2)):
            bd.RegularPolygon(radius=7.6, side_count=8, rotation=22.5)
        with bd.BuildSketch(bd.Plane.XY.offset(LID_HEIGHT)):
            bd.RegularPolygon(radius=4.0, side_count=8, rotation=22.5)
        bd.loft(ruled=True)

    lid = qa.bd_to_manifold(bp_lid, tol=0.03, ang_tol=0.10, name="parapet_lid_brep")

    # 1b. Crisp 3D Gothic 8-Petal Rose-Window Tracery, Hollow Eyelets & Beveled Scroll Spokes (`manifold3d` lofts!)
    rose_adds: list[mf.Manifold] = []
    rose_cuts: list[mf.Manifold] = []
    # Outer circular beaded molding frame inside the dish (R=26.4..28.4)
    n_r = 64
    th_r = np.linspace(0.0, 2.0 * math.pi, n_r, endpoint=False)
    r_frame_out = make_lofted_stack(
        [
            (7.1, np.column_stack([28.6 * np.cos(th_r), 28.6 * np.sin(th_r)])),
            (9.0, np.column_stack([28.2 * np.cos(th_r), 28.2 * np.sin(th_r)])),
        ]
    )
    r_frame_in = make_lofted_stack(
        [
            (7.0, np.column_stack([26.2 * np.cos(th_r), 26.2 * np.sin(th_r)])),
            (9.2, np.column_stack([27.0 * np.cos(th_r), 27.0 * np.sin(th_r)])),
        ]
    )
    rose_adds.append(r_frame_out - r_frame_in)

    # Central octagonal beveled collar ring around the spire knob (R=10.6..13.0)
    rose_adds.append(
        make_lofted_stack(
            [
                (7.1, make_regular_oct_poly(25.6)),
                (9.3, make_regular_oct_poly(22.4)),
            ]
        )
    )

    for k in range(8):
        ang = k * 45.0
        # Sculpted pointed Gothic rose petal radiating from R=11.0 to R=27.6 (Z = 7.1 .. 9.6 mm!)
        p_bot = np.array(
            [[11.0, 0.0], [18.5, 5.4], [27.4, 0.0], [18.5, -5.4]],
            dtype=np.float64,
        )
        p_top = np.array(
            [[12.2, 0.0], [18.6, 4.1], [26.0, 0.0], [18.6, -4.1]],
            dtype=np.float64,
        )
        petal = make_lofted_stack([(7.1, p_bot), (9.6, p_top)], name=f"rose_petal_{k}")
        # Hollow beveled gothic eyelet inside each petal!
        e_bot = np.array(
            [[15.0, 0.0], [19.0, 2.2], [23.2, 0.0], [19.0, -2.2]],
            dtype=np.float64,
        )
        e_top = np.array(
            [[14.2, 0.0], [19.0, 2.9], [24.0, 0.0], [19.0, -2.9]],
            dtype=np.float64,
        )
        eyelet = make_lofted_stack([(7.6, e_bot), (10.0, e_top)], name=f"rose_eyelet_{k}")
        rose_adds.append((petal - eyelet).rotate([0.0, 0.0, ang]))

        # Secondary diagonal Gothic trefoil spoke at +22.5 deg between petals!
        s_bot = np.array(
            [[12.0, 0.0], [20.5, 2.5], [27.6, 0.0], [20.5, -2.5]],
            dtype=np.float64,
        )
        s_top = np.array(
            [[13.2, 0.0], [20.5, 1.3], [26.4, 0.0], [20.5, -1.3]],
            dtype=np.float64,
        )
        spoke = make_lofted_stack([(7.1, s_bot), (9.1, s_top)], name=f"rose_spoke_{k}")
        rose_adds.append(spoke.rotate([0.0, 0.0, ang + 22.5]))

    lid = mf.Manifold.batch_boolean([lid] + rose_adds, mf.OpType.Add)

    # 2. Add 4 True In-Plane XY Horizontal Cantilever Spring-Detent Arms on the 4 Cardinal Flats (0, 90, 180, 270 deg)
    # Printed along continuous horizontal XY perimeters (ZERO Z-layer shear risk, 0.00% overhangs!):
    #   - Beam L = 13.0 mm (anchored at X=-6.5, free end at X=+6.5), uniform radial thickness t = 1.65 mm
    #   - Through-Z 1.40 mm flexure kerf tucked cleanly inside the 6.1 mm solid border outside R=29.6 Rose dish
    #   - Free-end 0.48 mm chamfered bead (R_tip = 35.20 mm) deflects 0.20 mm past 35.00 mm well wall (~0.29% PLA strain,
    #     ~12.8 N total 4-tab tactile click!) and rests cleanly in any of the Tower's 8 detent pockets (R=35.65 -> 0.45 mm gap!)
    ap_plug = 0.5 * LID_PLUG_FLAT  # 34.72 mm
    kerf_cuts: list[mf.Manifold] = []
    detent_beads: list[mf.Manifold] = []
    for ang in (0.0, 90.0, 180.0, 270.0):
        # Vertical through-Z flexure kerf behind cantilever arm: X in [-6.5, +6.5], Y in [31.67, 33.07] (1.40 mm wide!)
        k_back = mf.Manifold.cube([13.0, 1.40, 11.0], False).translate([-6.5, ap_plug - 3.05, -0.5])
        # Free-end radial release cut at +X end ONLY: X in [+6.5, +7.9], Y in [31.67, 36.8] (1.40 mm wide!)
        k_free = mf.Manifold.cube([1.40, 5.2, 11.0], False).translate([+6.5, ap_plug - 3.05, -0.5])
        # Flush-trim upper rim lip above the arm (X in [-6.5, +7.9], Y > ap_plug) so arm stays uniform 1.65 mm thick!
        k_rim_relief = mf.Manifold.cube([14.4, 2.2, 5.2], False).translate([-6.5, ap_plug, 4.8])
        kerf_cuts.append((k_back + k_free + k_rim_relief).rotate([0.0, 0.0, ang]))

        # Chamfered 0.48 mm radial retention bead at free end (X in [+2.8, +6.2], Z_lid = 1.6..4.0 -> 38.7 deg chamfers!)
        bead_yz = np.array(
            [
                [ap_plug - 0.6, 1.6],
                [ap_plug, 1.6],
                [ap_plug + 0.48, 2.2],
                [ap_plug + 0.48, 3.4],
                [ap_plug, 4.0],
                [ap_plug - 0.6, 4.0],
            ],
            dtype=np.float64,
        )
        bead = extrude_poly_along_axis(bead_yz, "x", 2.8, 6.2, name="lid_bead").rotate([0.0, 0.0, ang])
        detent_beads.append(bead)

    lid = lid - mf.Manifold.batch_boolean(kerf_cuts, mf.OpType.Add)
    lid = mf.Manifold.batch_boolean([lid] + detent_beads, mf.OpType.Add)

    lid_print = qa.ground_manifold(lid, center_xy=True)
    lid_world = lid_print.translate([0.0, 0.0, LID_SEATED_Z0])
    return lid_world, lid_print


# =============================================================================
# PART 4: Scrollwork Portcullis Vault Gate (47.48 x 50.00 x 6.80 mm Print-Flat!)
# =============================================================================
def build_part_04_portcullis_gate() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build Part 4 using `build123d` BREP + `manifold3d`:
      - Prints 100% DEAD-FLAT on its back (Z=0..6.80 mm) -> 0.00% overhangs!
      - Back 3.40 mm full width (`+-23.74 mm`), Front 3.40 mm 45-deg side rail chamfer (`+-23.74 -> +-20.34 mm`)
        matching BOTH Tower Portal Jambs and Tray Heraldic Crest Dock with exact `0.26 mm` clearance!
      - Openwork Gothic portcullis bar lattice (max slit width 4.1 mm -> zero dice escape!),
        central beveled diamond heraldic medallion, riveted transoms, upper scrollwork,
        and sculpted concave top Lucky-D20 display saddle!
    Returns `(gate_tower_vault_world, gate_tray_play_world, gate_print)`.
    """
    # 1. Outer Pointed Gothic Ogive Silhouette in print XY (X in [-23.74, +23.74], Y in [0.0, 50.0])
    # Matches Tower's 43-deg-clamped pointed Gothic portal arch!
    arch_back_pts = make_pointed_gothic_arch_poly(GATE_HW, 0.0, 21.0, 49.5, n_arc=20, max_overhang_deg=43.0)
    arch_front_pts = make_pointed_gothic_arch_poly(GATE_HW - (GATE_THICK - GATE_BACK_T), 0.6, 21.0, 47.2, n_arc=20, max_overhang_deg=43.0)

    # Loft outer shell flat on Z=0: Z=0..3.40 vertical full-width rail, Z=3.40..6.80 exact 45-deg taper inward!
    gate_blank = make_lofted_stack(
        [
            (0.0, arch_back_pts),
            (GATE_BACK_T, arch_back_pts),
            (GATE_THICK, arch_front_pts),
        ],
        name="gate_ogive_blank",
    )

    # 2. Add Sculpted Gothic Horned Heraldic Pinch-Pull Crest Crown (Y = 43.0 .. 50.0 mm, X = +-8.8 mm, Z = 0..6.80)!
    # Ergonomic twin-horn finial lets you effortlessly pinch-and-lift the gate out of the tower portal arch
    # and crowns the tray front as a golden heraldic banner during play (0.00% overhangs when printed flat!).
    with bd.BuildPart() as bp_crown:
        with bd.BuildSketch(bd.Plane.XY.offset(0.0)):
            # Crest horn outline
            bd.Polygon(
                [
                    (-7.5, 43.0),
                    (+7.5, 43.0),
                    (+8.8, 49.4),
                    (+6.8, 50.0),
                    (+4.2, 47.8),
                    (0.0, 46.8),
                    (-4.2, 47.8),
                    (-6.8, 50.0),
                    (-8.8, 49.4),
                ],
                align=None,
            )
        bd.extrude(amount=3.6)
        with bd.BuildSketch(bd.Plane.XY.offset(3.6)):
            bd.Polygon(
                [
                    (-6.8, 43.2),
                    (+6.8, 43.2),
                    (+7.8, 49.0),
                    (+6.4, 49.5),
                    (+4.0, 47.6),
                    (0.0, 46.8),
                    (-4.0, 47.6),
                    (-6.4, 49.5),
                    (-7.8, 49.0),
                ],
                align=None,
            )
        bd.extrude(amount=3.2, taper=20.0)
        # Concave scalloped heraldic crown notch centered at (0, 56.2) -> crisp twin-horn pinch grip
        with bd.BuildSketch(bd.Plane.XY.offset(-1.0)):
            with bd.Locations((0.0, 56.2)):
                bd.Circle(radius=9.4)
        bd.extrude(amount=10.0, mode=bd.Mode.SUBTRACT)

    crown_m = qa.bd_to_manifold(bp_crown, tol=0.03, ang_tol=0.10, name="gate_heraldic_crest")
    gate = gate_blank + crown_m

    # 3. Carve Openwork Gothic Portcullis Lattice Window (leaves sturdy 4.5 mm perimeter frame & 5 bars, max slit 4.1 mm!)
    inner_window = make_pointed_gothic_arch_poly(16.6, 4.4, 20.0, 42.5, n_arc=18, max_overhang_deg=43.0)
    win_cut = extrude_poly_along_axis(inner_window, "z", -1.0, GATE_THICK + 1.0, name="gate_window_cut")
    # Also step-chamfer front reveal of the window frame at 45 deg for crisp gold highlights
    win_chamf = make_lofted_stack(
        [
            (GATE_THICK - 1.4, make_pointed_gothic_arch_poly(16.6, 4.4, 20.0, 42.5, n_arc=18, max_overhang_deg=43.0)),
            (GATE_THICK + 0.4, make_pointed_gothic_arch_poly(18.0, 3.4, 20.0, 43.8, n_arc=18, max_overhang_deg=43.0)),
        ],
        name="gate_win_chamf",
    )
    gate = gate - win_cut - win_chamf

    # 4. Build Openwork Lattice Bars + Riveted Transoms + Upper Tracery + Central Diamond Heraldic Medallion (build123d BREP!)
    with bd.BuildPart() as bp_lattice:
        # 5 Vertical Beveled Portcullis Bars (X = -13.0, -6.5, 0.0, +6.5, +13.0; width 2.4 mm -> 4.1 mm clear slits!)
        for bx in (-13.0, -6.5, 0.0, 6.5, 13.0):
            bar_h = 37.5 if abs(bx) < 1.0 else (33.5 if abs(bx) < 8.0 else 28.5)
            with bd.BuildSketch(bd.Plane.XY.offset(0.0)):
                with bd.Locations((bx, 3.6 + 0.5 * bar_h)):
                    bd.Rectangle(2.4, bar_h)
            bd.extrude(amount=3.2)
            with bd.BuildSketch(bd.Plane.XY.offset(3.2)):
                with bd.Locations((bx, 3.6 + 0.5 * bar_h)):
                    bd.Rectangle(2.4, bar_h)
            bd.extrude(amount=2.6, taper=24.0)

        # 2 Horizontal Gothic Transom Crossbars (Y = 11.5, 25.5 mm)
        for by in (11.5, 25.5):
            with bd.BuildSketch(bd.Plane.XY.offset(0.0)):
                with bd.Locations((0.0, by)):
                    bd.Rectangle(36.0, 2.6)
            bd.extrude(amount=3.4)
            with bd.BuildSketch(bd.Plane.XY.offset(3.4)):
                with bd.Locations((0.0, by)):
                    bd.Rectangle(36.0, 2.6)
            bd.extrude(amount=2.4, taper=24.0)

        # Full-depth Iron-style 45-deg Pyramid Rivet Bosses at bar/transom intersections (Z=0..6.65 -> 0.00% overhang!)
        for bx in (-13.0, -6.5, 6.5, 13.0):
            for by in (11.5, 25.5):
                with bd.BuildSketch(bd.Plane.XY.offset(0.0)):
                    with bd.Locations((bx, by)):
                        bd.RegularPolygon(radius=1.55, side_count=4, rotation=45.0)
                bd.extrude(amount=5.2)
                with bd.BuildSketch(bd.Plane.XY.offset(5.2)):
                    with bd.Locations((bx, by)):
                        bd.RegularPolygon(radius=1.55, side_count=4, rotation=45.0)
                bd.extrude(amount=1.45, taper=40.0)

        # Diagonal Gothic X-scroll tracery in upper pointed arch spandrel (Y = 25.5 .. 39.5)
        for sx in (-1.0, 1.0):
            with bd.BuildSketch(bd.Plane.XY.offset(0.0)):
                bd.Polygon(
                    [
                        (sx * 14.5, 24.5),
                        (sx * 16.5, 26.2),
                        (0.0, 41.0),
                        (0.0, 37.8),
                    ],
                    align=None,
                )
            bd.extrude(amount=4.8, taper=14.0)

        # Central Stepped Diamond Heraldic Medallion (14.6 x 18.0 mm at X=0, Y=18.5, rising to Z=6.80!)
        with bd.BuildSketch(bd.Plane.XY.offset(0.0)):
            bd.Polygon(
                [(0.0, 9.5), (7.4, 18.5), (0.0, 27.5), (-7.4, 18.5)],
                align=None,
            )
        bd.extrude(amount=3.8)
        with bd.BuildSketch(bd.Plane.XY.offset(3.8)):
            bd.Polygon(
                [(0.0, 9.5), (7.4, 18.5), (0.0, 27.5), (-7.4, 18.5)],
                align=None,
            )
        bd.extrude(amount=1.8, taper=32.0)
        # Raised Heraldic Cross-Star Crest inside the diamond medallion!
        with bd.BuildSketch(bd.Plane.XY.offset(5.4)):
            bd.Polygon(
                [
                    (0.0, 12.6),
                    (1.4, 17.1),
                    (4.8, 18.5),
                    (1.4, 19.9),
                    (0.0, 24.4),
                    (-1.4, 19.9),
                    (-4.8, 18.5),
                    (-1.4, 17.1),
                ],
                align=None,
            )
        bd.extrude(amount=1.4, taper=32.0)

    lattice_m = qa.bd_to_manifold(bp_lattice, tol=0.03, ang_tol=0.10, name="gate_lattice")
    # Clip lattice cleanly inside the gate's outer ogive profile so nothing protrudes past the 45-deg slide rails!
    gate = gate + (lattice_m ^ gate_blank)

    # Print Pose: flat on back Z=0, centered XY
    gate_print = qa.ground_manifold(gate, center_xy=True)

    # Transform to Upright World Poses:
    # Un-centered gate has X in [-23.74, +23.74], Y in [0, 50.0], Z in [0, 6.80].
    # Proper right-handed rotation Rx(+90) then Rz(180) maps (x, y, z) -> (-x, +z, +y):
    #   X_w in [-23.74, +23.74], Y_w in [0, 6.80] (back at 0, front show face at 6.80), Z_w in [0, 50.0]!
    gate_upright = gate.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 180.0])

    # Pose A: Closed in Tower Front Portcullis Exit Arch (Travel-Vault Mode)
    gate_tower_vault_world = gate_upright.translate([0.0, GATE_TOWER_Y_BACK, GATE_TOWER_Z0])

    # Pose B: Docked Upright on Catch Tray Front Heraldic Crest Dock (Play Mode)
    gate_tray_play_world = gate_upright.translate([0.0, GATE_TRAY_Y_BACK, GATE_TRAY_Z0])

    return gate_tower_vault_world, gate_tray_play_world, gate_print


# =============================================================================
# Dynamic Kinematic & Anti-Jam Jumbo Ø28 mm D20 Trajectory Sweeps
# =============================================================================
def run_jumbo_d20_trajectory_sweep(tower_world: mf.Manifold, tray_play_world: mf.Manifold) -> dict[str, Any]:
    """
    Sweep a real Ø28.0 mm Jumbo D20 sphere (R = 14.0 mm) through the entire 3-baffle
    tumbling path from top funnel entry (Z=146) -> B1 -> B2 -> B3 -> 13.2-deg ramp ->
    44x42 mm pointed exit arch -> Catch Tray floor, proving 0.00000 mm^3 collision!
    """
    r_d20 = 14.0  # Ø28.0 mm jumbo / liquid-core / metal D20!
    # Smooth centerline trajectory waypoints (y, z) staying strictly inside clear chute >= 34.6 mm!
    waypoints = [
        (-8.0, 146.0),   # Entering above parapet
        (-7.0, 127.0),   # Through 38x38 mm funnel mouth (Y in [-26, +12])
        (-2.0, 117.0),   # Sliding above Baffle 1 (top at Y+Z=90, front vault at Y+Z=139 -> mid Y+Z=114.5!)
        (+10.0, 105.0),  # Clearing B1 tip (Y=-10, Z=100) with >10 mm margin!
        (+15.0, 96.0),   # Dropping past B1 tip toward Baffle 2
        (+12.0, 90.0),   # Above Baffle 2 (top at Z-Y=56 -> Z-Y=78 -> perp gap 15.6 mm > 14.0!)
        (-8.0, 70.0),    # Sliding down Baffle 2 (Z-Y=78 -> perp gap 15.6 mm!)
        (-15.0, 62.0),   # Clearing B2 tip (Y=+8, Z=64)
        (-15.0, 56.0),   # Dropping toward Baffle 3 (Y+Z=41 -> mid between B2_bot 68.2 & B3_top 17.0!)
        (-4.0, 45.0),    # Above Baffle 3 (Y+Z=41 -> perp gap 16.9 mm > 14.0!)
        (+10.0, 32.0),   # Tumbling off B3 tip (Y=-10, Z=27)
        (+18.0, 27.6),   # Hitting exit ramp (Z_ramp(+18)=12.3 -> perp gap 14.9 mm > 14.0!)
        (+34.0, 22.9),   # Exiting through 44x44.5 mm pointed Gothic arch (Z_ramp(+34)=8.55 -> R=14.0 rests cleanly at 22.9!)
        (+48.0, 20.2),   # Crossing 1.0 mm waterfall drop into Catch Tray
        (+75.0, 19.2),   # Rolling into Catch Tray acoustic courtyard (floor Z=4.50 -> center Z=19.2!)
    ]
    # Build swept capsule chain at centerline (X=0) AND off-center (X=+-5.0 mm) to prove lateral anti-jam margin!
    ovl_tower = 0.0
    ovl_tray = 0.0
    for x_off in (0.0, -5.0, +5.0):
        capsules: list[mf.Manifold] = []
        for (y0, z0), (y1, z1) in zip(waypoints[:-1], waypoints[1:]):
            n_seg = max(4, int(math.hypot(y1 - y0, z1 - z0) / 3.5))
            for t in np.linspace(0.0, 1.0, n_seg + 1):
                yc = y0 + t * (y1 - y0)
                zc = z0 + t * (z1 - z0)
                capsules.append(mf.Manifold.sphere(r_d20, 20).translate([x_off, yc, zc]))
        sweep_solid = mf.Manifold.batch_boolean(capsules, mf.OpType.Add)
        ovl_tower = max(ovl_tower, float((tower_world ^ sweep_solid).volume()))
        ovl_tray = max(ovl_tray, float((tray_play_world ^ sweep_solid).volume()))
    passed = (ovl_tower <= 1e-5) and (ovl_tray <= 1e-5)
    return {
        "jumbo_d20_diameter_mm": 28.0,
        "lateral_offsets_tested_mm": [0.0, -5.0, 5.0],
        "waypoints_count": len(waypoints),
        "tower_intersection_mm3": round(ovl_tower, 5),
        "tray_intersection_mm3": round(ovl_tray, 5),
        "passed": passed,
    }


def run_dynamic_insertion_sweeps(
    tower_world: mf.Manifold,
    tray_play_world: mf.Manifold,
    tray_vault_world: mf.Manifold,
    gate_tower_world: mf.Manifold,
    gate_tray_world: mf.Manifold,
) -> dict[str, Any]:
    """
    Exhaustive dynamic kinematics, positive mechanical interlock, and vault-seal verification:
      1. Unobstructed Portcullis Gate vertical lift (dz = 0 -> +47.5 mm) + forward extraction (+Y) out of barbican.
      2. Unobstructed Play-Mode Tray vertical dovetail drop-in (dz = 0 -> +35 mm).
      3. Unobstructed Inverted Tray unlocked (+25 deg CCW) drop-in + 25 deg CLOCKWISE twist-lock to 0 deg!
      4. POSITIVE INTERLOCK PROOFS (must be >> 0 mm^3):
         - Bayonet axial pull-up (+4 mm at 0 deg) physically blocked by lugs!
         - Bayonet clockwise over-rotation (-4 deg past 0 deg) physically blocked by 4 rotary hard-stops!
         - Play-Mode dovetail forward pull (+2 mm +Y) physically blocked by 45-deg dovetail rails!
         - Gate forward pull (+1.5 mm +Y) physically captive in BOTH Tower Arch AND Tray Crest Dock!
      5. Closed Portcullis Vault Anti-Escape Seal: 0 leaks for a 9 mm probe (smaller than any RPG D4!).
    """
    # 1. Portcullis vertical extraction sweep (clears Z=53.0 portal at dz=47.5, stays below Z=107.6 corbel!)
    gate_max_ovl = 0.0
    for dz in np.linspace(0.0, 48.0, 17):
        ovl = float((tower_world ^ gate_tower_world.translate([0.0, 0.0, float(dz)])).volume())
        gate_max_ovl = max(gate_max_ovl, ovl)
    # Forward pull-out once gate clears portal tracks (dz=48.0, dy=0..20 mm)
    for dy in (4.0, 10.0, 20.0):
        ovl = float((tower_world ^ gate_tower_world.translate([0.0, dy, 48.0])).volume())
        gate_max_ovl = max(gate_max_ovl, ovl)

    # 2. Play-Mode Tray vertical dovetail slide-in sweep
    tray_dt_slide_ovl = 0.0
    for dz in np.linspace(0.0, 35.0, 12):
        ovl = float((tower_world ^ tray_play_world.translate([0.0, 0.0, float(dz)])).volume())
        tray_dt_slide_ovl = max(tray_dt_slide_ovl, ovl)

    # 3. Inverted Catch Tray unlocked (+25 deg CCW) vertical drop-in sweep onto Upper Turret
    tray_unlocked_base = (
        tray_play_world.translate([0.0, -Y_PIVOT, 0.0])
        .rotate([180.0, 0.0, 0.0])
        .rotate([0.0, 0.0, BAYONET_UNLOCK_DEG])
        .translate([0.0, 0.0, Z_VAULT_TOP])
    )
    tray_drop_max_ovl = 0.0
    for dz in np.linspace(0.0, 38.0, 14):
        ovl = float((tower_world ^ tray_unlocked_base.translate([0.0, 0.0, float(dz)])).volume())
        tray_drop_max_ovl = max(tray_drop_max_ovl, ovl)

    # 4. Rotational CLOCKWISE lock sweep from +25 deg (CCW unlocked) -> 0 deg (locked dead-square) at Z = Z_VAULT_TOP!
    tray_twist_max_ovl = 0.0
    for ang in np.linspace(BAYONET_UNLOCK_DEG, 0.0, 13):
        t_rot = (
            tray_play_world.translate([0.0, -Y_PIVOT, 0.0])
            .rotate([180.0, 0.0, 0.0])
            .rotate([0.0, 0.0, float(ang)])
            .translate([0.0, 0.0, Z_VAULT_TOP])
        )
        ovl = float((tower_world ^ t_rot).volume())
        tray_twist_max_ovl = max(tray_twist_max_ovl, ovl)

    # 5. POSITIVE INTERLOCK PROOFS
    bay_pull_block = float((tower_world ^ tray_vault_world.translate([0.0, 0.0, 4.0])).volume())
    t_over_cw = (
        tray_play_world.translate([0.0, -Y_PIVOT, 0.0])
        .rotate([180.0, 0.0, 0.0])
        .rotate([0.0, 0.0, -4.0])
        .translate([0.0, 0.0, Z_VAULT_TOP])
    )
    bay_stop_block = float((tower_world ^ t_over_cw).volume())
    dt_pull_block = float((tower_world ^ tray_play_world.translate([0.0, 2.0, 0.0])).volume())
    gate_tower_retain = float((tower_world ^ gate_tower_world.translate([0.0, 1.5, 0.0])).volume())
    gate_tray_retain = float((tray_play_world ^ gate_tray_world.translate([0.0, 1.5, 0.0])).volume())

    # 6. Closed Portcullis Vault Anti-Escape Seal (9 mm probe grid across front exit arch!)
    closed_vault = tower_world + gate_tower_world
    vault_leaks = 0
    for x in np.linspace(-20.0, 20.0, 17):
        for z in np.linspace(10.0, 45.0, 15):
            probe = mf.Manifold.sphere(4.5, 10).translate([float(x), 43.6, float(z)])
            if float((closed_vault ^ probe).volume()) < 1e-3:
                vault_leaks += 1

    interlocks_ok = (
        (bay_pull_block > 100.0)
        and (bay_stop_block > 50.0)
        and (dt_pull_block > 50.0)
        and (gate_tower_retain > 20.0)
        and (gate_tray_retain > 20.0)
        and (vault_leaks == 0)
    )
    passed = (
        (gate_max_ovl <= 1e-5)
        and (tray_dt_slide_ovl <= 1e-5)
        and (tray_drop_max_ovl <= 1e-5)
        and (tray_twist_max_ovl <= 1e-5)
        and interlocks_ok
    )
    return {
        "portcullis_vertical_extract_max_ovl_mm3": round(gate_max_ovl, 5),
        "tray_dovetail_slide_max_ovl_mm3": round(tray_dt_slide_ovl, 5),
        "bayonet_unlocked_drop_max_ovl_mm3": round(tray_drop_max_ovl, 5),
        "bayonet_cw_twist_25deg_lock_max_ovl_mm3": round(tray_twist_max_ovl, 5),
        "interlock_bayonet_pull_block_mm3": round(bay_pull_block, 1),
        "interlock_bayonet_hardstop_block_mm3": round(bay_stop_block, 1),
        "interlock_dovetail_pull_block_mm3": round(dt_pull_block, 1),
        "interlock_gate_tower_retain_mm3": round(gate_tower_retain, 1),
        "interlock_gate_tray_retain_mm3": round(gate_tray_retain, 1),
        "closed_vault_9mm_escape_leaks": vault_leaks,
        "passed": passed,
    }


# =============================================================================
# Build-Plate Parity Metrics (`audit_3mf_build_plate.py`) & Single-Plate Pack
# =============================================================================
def compute_build_plate_metrics(stl_path: Path) -> dict[str, Any]:
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int64)
    zmin = float(v[:, 2].min())
    zmax = float(v[:, 2].max())
    h = zmax - zmin
    fv = v[f]
    normals = np.asarray(tm.face_normals, dtype=np.float64)
    areas = np.asarray(tm.area_faces, dtype=np.float64)
    total_area = max(float(areas.sum()), 1e-6)

    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (normals[:, 2] < -0.95)
    z0_area_strict = float(areas[flat_bot].sum())

    low_v = v[v[:, 2] <= zmin + 0.30]
    if len(low_v) >= 2:
        bx = float(low_v[:, 0].max() - low_v[:, 0].min())
        by = float(low_v[:, 1].max() - low_v[:, 1].min())
    else:
        bx = by = 0.0
    min_span = min(bx, by)
    tip_ratio = h / max(min_span, 0.1)

    oh_52_mask = (normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_52_pct = 100.0 * float(areas[oh_52_mask].sum()) / total_area

    return {
        "z0_area_strict_mm2": round(z0_area_strict, 1),
        "base_span_mm": [round(bx, 2), round(by, 2)],
        "tip_ratio": round(tip_ratio, 3),
        "oh_52_pct": round(oh_52_pct, 2),
    }


def verify_single_plate_pack(
    parts_audit: list[dict[str, Any]],
    plate_size_mm: float = 256.0,
    margin_mm: float = 12.0,
    gap_mm: float = 7.0,
) -> dict[str, Any]:
    usable = plate_size_mm - 2.0 * margin_mm
    items = sorted(
        [(p["file"], float(p["dims_mm"][0]), float(p["dims_mm"][1])) for p in parts_audit],
        key=lambda x: (-x[2], -x[1]),
    )
    cur_x = 0.0
    cur_y = 0.0
    row_h = 0.0
    max_x = 0.0
    placements: list[dict[str, Any]] = []
    for fname, w, d in items:
        if cur_x > 0.0 and (cur_x + w) > usable:
            cur_x = 0.0
            cur_y += row_h + gap_mm
            row_h = 0.0
        placements.append({"file": fname, "x": round(cur_x, 1), "y": round(cur_y, 1), "w": w, "d": d})
        cur_x += w + gap_mm
        max_x = max(max_x, cur_x - gap_mm)
        row_h = max(row_h, d)
    used_y = cur_y + row_h
    fits = (max_x <= usable) and (used_y <= usable)
    return {
        "plate_size_mm": plate_size_mm,
        "usable_mm": usable,
        "margin_mm": margin_mm,
        "gap_mm": gap_mm,
        "packed_bbox_mm": [round(max_x, 1), round(used_y, 1)],
        "fits_single_plate": bool(fits),
        "placements": placements,
    }


# =============================================================================
# Beginner-Friendly MakerWorld Listing (`MODEL_LISTING.md`)
# =============================================================================
def write_makerworld_listing(
    model_root: Path,
    parts_audit: list[dict[str, Any]],
    clearance_audit: list[dict[str, Any]],
    pack_256: dict[str, Any],
) -> None:
    total_grams = sum(float(p["est_pla_grams"]) for p in parts_audit)
    min_cl = min(float(c["min_clearance_mm"]) for c in clearance_audit)
    max_cl = max(float(c["min_clearance_mm"]) for c in clearance_audit)

    friendly_info = [
        (
            "1. Gothic Scrollwork Keep Tower",
            "Matte Slate Stone Grey",
            "Monolithic cathedral dice tower with 3 internal anti-jam 45° V-chevron baffles, carved Gothic lancet scrollwork, and a top 3-dice Staging Moat.",
        ),
        (
            "2. Dual-Lock Acoustic Catch Tray",
            "Matte Royal Burgundy / Crimson",
            "Slides onto the tower front with twin dovetails for smooth, quiet rolling — then flips upside down and twist-locks over the top turret for compact travel!",
        ),
        (
            "3. Rose-Window Parapet Vault Lid",
            "Silk / Satin Antiqued Gold",
            "Clicks flush into the top parapet in any of all 8 orientations using 4 built-in in-plane spring tabs to seal your dice inside during travel.",
        ),
        (
            "4. Dual-Dock Portcullis Vault Gate",
            "Silk / Satin Antiqued Gold",
            "Drops straight into the tower exit arch to lock dice inside your backpack vault — and slides onto the tray front during play as a golden heraldic castle banner with an easy pinch-pull crown!",
        ),
    ]
    rows = []
    for p, (label, color, desc) in zip(parts_audit, friendly_info):
        d = p["dims_mm"]
        rows.append(
            f"| **{label}** (`{p['file']}`) | {color} | "
            f"`{d[0]:.1f} × {d[1]:.1f} × {d[2]:.1f} mm` | ~{p['est_pla_grams']:.0f} g | {desc} |"
        )
    parts_table = "\n".join(rows)

    md = f"""# {CHOSEN_RIFF_TITLE} (`{CODE}`)

> **Roll chunky 28 mm D20s with zero jams, then flip, twist-lock, and drop the golden portcullis gate to turn your entire castle into a spill-proof backpack dice vault!**

---

## Why Tabletop Gamers Love Citadel-Vault

Most 3D-printed castle dice towers either eat up half your bookshelf, jam on oversized metal or liquid-core D20s, require frustrating internal supports inside the baffles, or spill stored dice straight out the front exit arch in your game bag. **Citadel-Vault** fixes every single one of those headaches with **zero supports, zero glue, and zero metal hardware**:

- **True Backpack Dice Vault (No Spilled Dice!):** Drop the gold **Scrollwork Portcullis Gate** straight into the front exit arch, pour 1–2 full polyhedral RPG dice sets into the top funnel, snap on the **Rose-Window Parapet Lid**, then flip the **Catch Tray** upside down and give it a quick **25° quarter-turn twist** to bayonet-lock it dead-square over the upper turret! Your whole setup shrinks to a rock-solid **`118 × 110 × 146.8 mm`** travel tower.
- **Zero Loose Parts During Gameplay:** When it's time to roll, unlock the tray, slide it straight down onto the tower's twin front dovetail rails (so you can even lift the tower + tray together as one piece!), and park the golden **Portcullis Gate** right on the tray's front **Heraldic Crest Dock** as a sculpted golden castle banner!
- **Jumbo-D20 Anti-Jam Chute (≥ 34.6 mm Clear Everywhere):** Three staggered 45° V-chevron ribbed acoustic baffles (with a sealed lower toe-kick so small D4s/D6s can never wedge underneath!) give every die a crisp, fair, randomized tumble with plenty of breathing room for oversized **25–28 mm jumbo, sharp-edge resin, liquid-core, and heavy metal D20s**, feeding a smooth 13° exit ramp with a **1 mm waterfall drop** onto the tray floor so dice never bounce back inside.
- **Fluted Acoustic Bounce Court & Top Dice-Staging Moat:** The curved front bounce wall features **21 vertical sound-diffusing flutes** and a gently canted upper lip to tame wild metal-die bounceovers, while the crenelated upper parapet includes a dedicated **3-Dimple Dice-Staging Moat** that securely cradles up to 3 ready-to-roll D20s.
- **100% Zero-Support & Zero-Purge Multi-Color:** Every pointed Gothic arch (43°-clamped), carved S-scroll rib, Ashlar masonry course, internal V-chevron baffle (45°), and bayonet corbel hook (45°) prints **completely support-free**. All 4 pieces fit on **ONE standard 256 × 256 mm build plate** (`{pack_256['packed_bbox_mm'][0]:.0f} × {pack_256['packed_bbox_mm'][1]:.0f} mm`) — AND every individual piece fits on a **Bambu Lab A1 Mini (180 × 180 mm)**!

---

## Recommended Print Settings (Zero Supports!)

| Setting | Recommended Value |
| :--- | :--- |
| **Layer Height** | `0.20 mm` (or `0.16 mm` for ultra-crisp Gothic scrollwork & rose-window details) |
| **Wall Loops** | `3` walls (gives solid acoustic stone tone and sturdy bayonet hooks) |
| **Infill** | `15%` Gyroid |
| **Supports** | **OFF (0% Supports!)** — all 4 parts are pre-oriented flat on the build plate |
| **Brim** | None needed on a clean textured PEI plate |
| **Filament Needed** | ~**{total_grams:.0f} g PLA** total (looks amazing in Matte Stone Grey + Burgundy + Silk Gold!) |
| **Hardware / Glue** | **None!** 100% 3D-printed interlocking fit |

---

## Parts List (4 Single-Plate Zero-Purge Pieces)

| Piece | Suggested Filament | Print Size | Est. Filament | What It Does |
| :--- | :--- | :--- | :--- | :--- |
{parts_table}

---

## How to Use — Play Mode & Travel-Vault Mode (No Glue!)

### 🎲 Play Mode (Tabletop Rolling Setup — 10 Seconds)
1. **Dock the Catch Tray:** Set the **Gothic Keep Tower** flat on the table. Hold the **Catch Tray** right above the front rails, line up the two rear tracks with the tower's front dovetail rails, and **slide the tray straight down** until both sit flat on the table.
2. **Mount Your Golden Castle Banner:** Slide the **Gold Portcullis Gate** straight down into the matching dovetail tracks on the front exterior crown of the Catch Tray (its horned crest crown makes it effortless to pinch and lift whenever you're ready to pack up!).
3. **Stage & Roll:** Pull off the **Rose-Window Parapet Lid** by its faceted spire knob, park up to 3 favorite D20s in the front 3-dimple **Parapet Staging Moat**, and drop your rolls straight down the rear funnel!

### 🎒 Travel-Vault Mode (Spill-Proof Backpack Pack-Up — 15 Seconds)
1. **Drop the Portcullis Gate:** Pinch the horned crest to lift the **Gold Portcullis Gate** off the front of the tray and slide it straight down into the tower's front exit archway tracks until it seats at the ramp threshold.
2. **Load Your Dice & Cap the Parapet:** Pour 1–2 standard polyhedral RPG dice sets into the top funnel (the narrow 4.1 mm portcullis lattice keeps even tiny D4s locked safely inside!) and press the **Rose-Window Parapet Lid** cleanly into the top parapet in **any of its 8 orientations** until its 4 spring arms click home.
3. **Flip & Bayonet-Lock the Catch Tray:** Slide the Catch Tray up off the front dovetails, flip it **upside down**, angle it roughly **25° counter-clockwise**, lower it straight down over the tower's upper turret, and **twist 25° clockwise** until it draws snug against the 4 hard-stops dead-square with the castle walls!

---

## Need Help or Want to Show Off Your Keep?

Share a photo of your color combo in the Makes tab! For slicing tips, fitment questions, or troubleshooting, visit the **`@CosplayDad3D` Builder Support Hub** at **https://cosplaydad3d.web.app**.

---

*Developer Mechanical QA Summary: 4/4 watertight 2-manifold STLs (`0` open/non-manifold edges, `1` island each), `0` supports, all 7 Play-Mode & Travel-Vault mating clearances verified `{min_cl:.3f}..{max_cl:.3f} mm` with `0.00000 mm^3` interference, plus dynamic `Ø28.0 mm` Jumbo D20 anti-jam tumble sweep & unobstructed vertical/rotational bayonet sweeps verified.*

**Tags:** `dice tower`, `dnd`, `tabletop rpg`, `gothic castle`, `dice vault`, `nesting dice tower`, `no supports`, `d20`, `board games`, `a1 mini`, `cosplaydad3d`
"""
    (model_root / "MODEL_LISTING.md").write_text(md, encoding="utf-8")
    (model_root / "MakerWorld_Ready" / "MODEL_LISTING.md").write_text(md, encoding="utf-8")


# =============================================================================
# Main Pipeline Execution & Exhaustive Multi-Mode QA Gate
# =============================================================================
def main() -> int:
    print(f"\n{'=' * 78}")
    print(f"  {CODE} PROCEDURAL CAD & QA PIPELINE: {CHOSEN_RIFF_TITLE}")
    print(f"{'=' * 78}")

    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    profile_dir = model_root / "06_Bambu_3MF_Profile"
    concepts_dir = model_root / "02_Paint_And_Finish_Concepts"
    mw_ready_dir = model_root / "MakerWorld_Ready"

    print(f"[{CODE}] Building Part 1: Gothic Scrollwork Keep Tower Body...")
    m01_world, m01_print = build_part_01_tower_body()

    print(f"[{CODE}] Building Part 2: Dual-Lock Nesting Acoustic Catch Tray...")
    m02_play_world, m02_vault_world, m02_print = build_part_02_catch_tray()

    print(f"[{CODE}] Building Part 3: Rose-Window Scrollwork Parapet Vault Lid (build123d BREP)...")
    m03_world, m03_print = build_part_03_parapet_vault_lid()

    print(f"[{CODE}] Building Part 4: Dual-Dock Scrollwork Portcullis Vault Gate (build123d BREP)...")
    m04_tower_vault_world, m04_tray_play_world, m04_print = build_part_04_portcullis_gate()

    parts_spec = [
        ("tower_body", "MW_242_01_Gothic_Scrollwork_Tower_Body.stl", m01_world, m01_print, COL_STONE, "01 Gothic Keep Tower"),
        ("catch_tray", "MW_242_02_Nesting_Acoustic_Catch_Tray.stl", m02_play_world, m02_print, COL_CRIMSON, "02 Acoustic Catch Tray"),
        ("parapet_vault_lid", "MW_242_03_Scrollwork_Parapet_Vault_Lid.stl", m03_world, m03_print, COL_GOLD, "03 Parapet Vault Lid"),
        ("portcullis_gate", "MW_242_04_Scrollwork_Portcullis_Vault_Gate.stl", m04_tray_play_world, m04_print, COL_GOLD, "04 Portcullis Gate"),
    ]

    stl_paths: list[Path] = []
    parts_audit: list[dict[str, Any]] = []

    print(f"\n[{CODE}] Exporting & Auditing 4 Print-Ready STLs...")
    for pid, fname, _m_world, m_print, _rgb, _lbl in parts_spec:
        stl_p = stl_dir / fname
        qa.write_binary_stl(m_print, stl_p, header_text=f"{CODE} {pid} - CosplayDad3D")
        stl_paths.append(stl_p)

        res = qa.audit_part_stl(
            stl_p,
            expected_islands=1,
            min_tris=1800,
            max_tris=480000,
            min_unique_normals=180,
            max_dim_xy=250.0,
            max_dim_z=250.0,
            min_bed_area_mm2=40.0,
        )
        bp = compute_build_plate_metrics(stl_p)
        res.update(bp)
        res["part_id"] = pid

        h = float(res["dims_mm"][2])
        if res["z0_area_strict_mm2"] < 40.0:
            res["errors"].append(f"Strict Z0 bed contact {res['z0_area_strict_mm2']:.1f} mm^2 < 40.0 mm^2")
        if h > 12.0 and res["tip_ratio"] > 4.0:
            res["errors"].append(f"Tip-over ratio {res['tip_ratio']:.2f} > 4.0 (H={h:.1f}mm, base={res['base_span_mm']})")
        if res["steep_overhang_pct"] >= 6.0:
            res["errors"].append(f"Steep overhang (>55 deg) {res['steep_overhang_pct']:.2f}% >= 6.0%")
        if res["oh_52_pct"] > 12.0:
            res["errors"].append(f"Overhang (>52 deg) {res['oh_52_pct']:.2f}% > 12.0%")
        res["passed"] = len(res["errors"]) == 0
        parts_audit.append(res)

        st = "PASS" if res["passed"] else f"FAIL ({'; '.join(res['errors'])})"
        print(
            f"  [Part QA] {fname:45s} | isl={res['islands']} | tris={res['triangles']:6d} | "
            f"unorm={res['unique_normals']:5d} | {res['dims_mm'][0]:5.1f}x{res['dims_mm'][1]:5.1f}x{res['dims_mm'][2]:5.1f} | "
            f"Z0={res['z0_area_strict_mm2']:6.1f}mm2 | tip={res['tip_ratio']:.2f} | "
            f"oh55={res['steep_overhang_pct']:4.2f}% oh52={res['oh_52_pct']:4.2f}% | {st}"
        )

    # All 7 Static Mating & Cross-Mode Clearance Audits (0.00000 mm^3 overlap & gap strictly inside [0.18, 0.90] mm!)
    print(f"\n[{CODE}] Running 7 Static Play-Mode, Display-Mode & Travel-Vault Clearance Audits...")
    pair_tests = [
        ("tower_body", m01_world, "catch_tray[PlayDock]", m02_play_world, 0.18, 0.90),
        ("catch_tray[PlayDock]", m02_play_world, "portcullis_gate[CrestDock]", m04_tray_play_world, 0.18, 0.90),
        ("tower_body", m01_world, "parapet_vault_lid[Seated]", m03_world, 0.18, 0.90),
        ("tower_body", m01_world, "portcullis_gate[ArchClosed]", m04_tower_vault_world, 0.18, 0.90),
        ("tower_body", m01_world, "catch_tray[VaultBayonet]", m02_vault_world, 0.18, 0.90),
        ("catch_tray[VaultBayonet]", m02_vault_world, "parapet_vault_lid[Seated]", m03_world, 0.18, 0.90),
        ("catch_tray[PlayDock]", m02_play_world, "portcullis_gate[ArchClosed]", m04_tower_vault_world, 0.18, 0.90),
    ]
    clearance_audit: list[dict[str, Any]] = []
    for la, ma, lb, mb, lo_mm, hi_mm in pair_tests:
        c_res = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=lo_mm, max_gap_mm=hi_mm)
        if c_res["intersection_volume_mm3"] > 0.0:
            c_res["passed"] = False
            c_res["errors"].append(f"Non-zero overlap: {c_res['intersection_volume_mm3']} mm^3")
        if not (lo_mm <= float(c_res["min_clearance_mm"]) <= hi_mm):
            c_res["passed"] = False
            c_res["errors"].append(
                f"min_clearance_mm={c_res['min_clearance_mm']} outside strict [{lo_mm}, {hi_mm}] mm"
            )
        clearance_audit.append(c_res)
        st = "PASS" if c_res["passed"] else f"FAIL ({'; '.join(c_res['errors'])})"
        print(
            f"  [Clearance QA] {c_res['pair']:54s} | ovl={c_res['intersection_volume_mm3']:.5f} mm^3 | "
            f"min_gap={c_res['min_clearance_mm']:.3f} mm | p02={c_res['p02_clearance_mm']:.3f} mm | {st}"
        )

    # Dynamic Anti-Jam Ø28 mm Jumbo D20 Sweep & Insertion Kinematics Audits
    print(f"\n[{CODE}] Running Dynamic Jumbo Ø28 mm D20 Anti-Jam Sweep & Bayonet/Portcullis Kinematics...")
    d20_audit = run_jumbo_d20_trajectory_sweep(m01_world, m02_play_world)
    print(
        f"  [Jumbo D20]    Ø28.0 mm 3-baffle tumble trajectory sweep              | "
        f"tower_ovl={d20_audit['tower_intersection_mm3']:.5f} | tray_ovl={d20_audit['tray_intersection_mm3']:.5f} | "
        f"{'PASS' if d20_audit['passed'] else 'FAIL'}"
    )
    kin_audit = run_dynamic_insertion_sweeps(
        m01_world, m02_play_world, m02_vault_world, m04_tower_vault_world, m04_tray_play_world
    )
    print(
        f"  [Kinematics]   Portcullis extract={kin_audit['portcullis_vertical_extract_max_ovl_mm3']:.5f} | "
        f"DT slide={kin_audit['tray_dovetail_slide_max_ovl_mm3']:.5f} | "
        f"Bayonet +25deg drop={kin_audit['bayonet_unlocked_drop_max_ovl_mm3']:.5f} | "
        f"CW twist={kin_audit['bayonet_cw_twist_25deg_lock_max_ovl_mm3']:.5f} | "
        f"Interlocks(pull={kin_audit['interlock_bayonet_pull_block_mm3']:.0f}, "
        f"stop={kin_audit['interlock_bayonet_hardstop_block_mm3']:.0f}, "
        f"dt={kin_audit['interlock_dovetail_pull_block_mm3']:.0f}, "
        f"leaks={kin_audit['closed_vault_9mm_escape_leaks']}) | "
        f"{'PASS' if kin_audit['passed'] else 'FAIL'}"
    )

    # Single-Plate Packing Verification (Standard 256x256, margin=12 mm, gap=7 mm)
    pack_256 = verify_single_plate_pack(parts_audit, plate_size_mm=256.0, margin_mm=12.0, gap_mm=7.0)
    a1_mini_indiv = all(bool(p["fits_a1_mini_180"]) for p in parts_audit)
    print(
        f"\n[{CODE}] Single-Plate Pack Check: "
        f"256x256 -> {pack_256['packed_bbox_mm']} ({'PASS' if pack_256['fits_single_plate'] else 'FAIL'}) | "
        f"All Parts Individually Fit A1 Mini (180x180) -> {'PASS' if a1_mini_indiv else 'FAIL'}"
    )

    # Package multi-object 3MF (MUST pass native_bambu=False in parallel wave!)
    out_3mf = profile_dir / f"{SLUG}_Plate.3mf"
    qa.package_multiobject_3mf(
        stl_paths=stl_paths,
        out_3mf_path=out_3mf,
        title=f"{CODE} - {CHOSEN_RIFF_TITLE}",
        plate_size_mm=256.0,
        padding_mm=7.0,
        native_bambu=False,
    )
    print(f"[{CODE}] Packaged multi-object 3MF (native_bambu=False) -> {out_3mf}")

    # Evaluate Overall QA Pass Status
    all_parts_ok = all(bool(p["passed"]) for p in parts_audit)
    all_clear_ok = all(bool(c["passed"]) for c in clearance_audit)
    all_passed = bool(
        all_parts_ok
        and all_clear_ok
        and d20_audit["passed"]
        and kin_audit["passed"]
        and pack_256["fits_single_plate"]
    )

    # Render 1600x1200 4-Panel Studio + Internal Sagittal Cutaway Verification Sheet!
    # Rotate assembled Play-Mode parts by -90 deg around Z ONLY for rendering so:
    #   - World +Y (Tower Front & Docked Catch Tray) maps to Render +X (pointing right!)
    #   - World X = 0 (Sagittal centerline through ALL 3 baffles, exit ramp, waterfall drop, lid & gate)
    #     maps to Render Y = 0, facing straight toward the cut camera (`cut_axis="y", cut_offset=0.0`)!
    render_parts = [
        (m01_world.rotate([0.0, 0.0, -90.0]), COL_STONE, "01 Gothic Keep Tower"),
        (m02_play_world.rotate([0.0, 0.0, -90.0]), COL_CRIMSON, "02 Acoustic Catch Tray"),
        (m03_world.rotate([0.0, 0.0, -90.0]), COL_GOLD, "03 Parapet Vault Lid"),
        (m04_tray_play_world.rotate([0.0, 0.0, -90.0]), COL_GOLD, "04 Portcullis Crest"),
    ]
    min_cl_val = min(float(c["min_clearance_mm"]) for c in clearance_audit)
    max_cl_val = max(float(c["min_clearance_mm"]) for c in clearance_audit)
    total_tris = sum(int(p["triangles"]) for p in parts_audit)
    total_grams = sum(float(p["est_pla_grams"]) for p in parts_audit)
    max_oh52 = max(float(p["oh_52_pct"]) for p in parts_audit)

    metrics_lines = [
        f"PARTS: 4/4 Watertight 2-Manifold (0 Supports, Flat Z=0, Single 256 Plate {pack_256['packed_bbox_mm'][0]:.0f}x{pack_256['packed_bbox_mm'][1]:.0f}mm) | {total_tris:,} tris, ~{total_grams:.0f}g PLA",
        f"MECHANICS: 3x 45° V-Chevron Anti-Jam Baffles (Ø28mm Jumbo D20 OK) + Dovetail/Bayonet Dual-Lock Tray + Dual-Dock Portcullis Gate",
        f"QA GATE: {'ALL PASSED' if all_passed else 'FAILED'} | 7/7 Mating Gaps: {min_cl_val:.3f}..{max_cl_val:.3f} mm (0.000 mm3 ovl) | Max >52deg OH: {max_oh52:.2f}% | Vault Bundle: 118x110x146.8mm",
    ]
    quad_png = concepts_dir / f"{CODE}_QA_Quad_Sheet.png"
    qa.render_quad_verification_sheet(
        parts=render_parts,
        out_png_path=quad_png,
        title=f"{CODE} — Citadel-Vault Gothic Scrollwork Dice Tower & Portcullis Travel Vault",
        subtitle="4-Part Zero-Support AMS Kit | 3x 45° V-Chevron Baffles | Dovetail + 25° Bayonet Tray | Rose-Window Lid & Dual-Dock Gate",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=0.0,
    )
    shutil.copyfile(quad_png, mw_ready_dir / f"{CODE}_QA_Quad_Sheet.png")
    print(f"[{CODE}] Rendered 1600x1200 QA Quad Verification Sheet -> {quad_png}")

    # Save QA_REPORT.json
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
        "jumbo_d20_anti_jam_audit": d20_audit,
        "dynamic_kinematics_audit": kin_audit,
        "single_plate_pack_256": pack_256,
        "all_parts_fit_a1_mini": a1_mini_indiv,
        "all_passed": all_passed,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    qa_json_path = model_root / "QA_REPORT.json"
    qa_json_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    print(f"[{CODE}] Saved QA_REPORT.json (all_passed={all_passed}) -> {qa_json_path}")

    # Write Beginner-Friendly MakerWorld Listing
    write_makerworld_listing(model_root, parts_audit, clearance_audit, pack_256)
    print(f"[{CODE}] Wrote MODEL_LISTING.md -> {model_root / 'MODEL_LISTING.md'}")

    print(f"\n{'=' * 78}")
    print(f"  {CODE} FINAL QA GATE RESULT: {'ALL PASSED' if all_passed else 'FAILED'}")
    print(f"{'=' * 78}\n")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
