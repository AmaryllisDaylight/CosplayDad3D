#!/usr/bin/env python3
"""
MW_229 v4 — Miss Zepp "Team Velocity" Victorian Steampunk Science Automaton Desk Station
========================================================================================
Full EmberCore/Horology-Grade Steampunk CAD Engine (`100%` 3D-Printed Bambu Lab PLA Tough,
ZERO metal hardware, ZERO loose hex shafts, ZERO uncaptured bearings, ZERO flat spaghetti bridges!).

Mechanical Breakthroughs (Built Directly From Real-World Prototype Feedback):
  1. 100% TRUE ROUND BEARING JOURNALS (`Ø10.0 mm` / `Ø12.4 mm`) — ZERO hex shafts riding in bearings!
  2. 360-DEG CAPTURED ENGINE-BLOCK CLAMSHELL clamped tight by 6 chunky 3D-printed brass
     Quarter-Turn Bayonet Cam-Lock Bolts (0 metal screws, physically impossible for ANY shaft to fall out!).
  3. FOUR ONE-PIECE MONOLITHIC ROTORS (replaces 15 loose wobbly parts!):
     - `04A_Gold_Monolithic_Wave_Camshaft`: 18T gear + 3 smooth round journals + all 7 phased eccentric
       cams (0..360 deg) fused into ONE solid vertical part (`45-deg` cam cones -> 0% overhang!).
     - `05_Gold_Monolithic_Main_Crank_Shaft`: 24T gear + both 16T 45-deg Miter Bevels facing +X +
       2 smooth round journals + deep keyed female crank drive socket fused into ONE solid part!
     - `06_Gold_Compound_Skyline_BevelSpur`: Rear 16T Miter Bevel + smooth front round journal +
       Rear 16T Skyline Spur + rear pilot bearing socket fused into ONE solid compound gear (supported BOTH ends!).
     - `07A_Gold_Orrery_Bevel_Spindle`: Top 16T Miter Bevel + captive thrust flange + smooth vertical
       round shaft + visible keyed top post fused into ONE piece (zero blind holes!).
  4. SEPARATE DROP-ON STEAMPUNK SIGN HOUSING (`03`): Prints 100% FLAT on its back -> zero horizontal
     rail overhangs, zero spaghetti, razor-sharp rivets & front pockets; snaps onto the closed gearbox AFTER
     you assemble & test-crank everything in the open!
  5. REAL VICTORIAN S-CURVED STEAMPUNK HAND-CRANK (`R_throw = 22 mm`, `26.2 mm` > 1" desk clearance)
     with molded gothic ribs, chunky turned `Ø15 x 32 mm` free-spinning grip, & split-collet click-lock tang!
  6. FULL STEAMPUNK STYLE OVERHAUL (reusing `steampunk_clockwork_lib.py` & `filigree_primitives_lib.py`):
     - Museum-grade 360-deg wrapped Geneva Horology Pen Cup Cage (3 meshing watch-gear cascades,
       pointed-arch watchmaker bridges, bolted portholes & 3-step lathed coin-edge collars)!
     - Geared + 3-strand braided-cable 4-Ring PIP Atom Globe (`0.38 mm` PLA Tough gaps) with TWO
       external equatorial brass side pins resting wide-open in a pierced Victorian Meridian Cradle!
     - Jules Verne riveted boiler plinth with 3 bolted teardrop-arch front viewing portholes,
       4 ornate brass corner gear-feet bosses, swept steam conduits w/ hex unions & front-right pressure gauge!
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import math
from pathlib import Path
import sys
import tempfile
from typing import Any

import manifold3d as mf
import numpy as np
from scipy.spatial import Voronoi
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box as shapely_box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
FRANCHISE_DIR = SCRIPTS_DIR / "franchises"
for _p in (SUITE_DIR, SCRIPTS_DIR, FRANCHISE_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_mw229_miss_zepp_clockwork_orrery_desk as v2_mod
import build_mw42_v11_steampunk_r4 as sp_r4
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import cosplaydad_maker_mark as maker_mark
import filigree_primitives_lib as fp
from path_config import find_drive_root
import steampunk_clockwork_lib as sp

MODEL_CODE = "MW_229"
MODEL_SLUG = "MW_229_Miss_Zepp_Clockwork_Velocity_Orrery_Desk_Station"

COLOR_NAVY_HEX = "#1B3258"
COLOR_GOLD_HEX = "#D8AF45"

# ==============================================================================
# Master v4 Steampunk Automaton Coordinates (Single Source of Truth!)
# ==============================================================================
PLINTH_W = 240.0     # X in [-120.0, +120.0] (w/ corner gear-feet stays <= 242 mm < 246 mm bed!)
PLINTH_D = 114.0     # Y in [-57.0, +57.0]
BODY_W = 234.0       # X in [-117.0, +117.0]
BODY_D = 94.0        # Y in [-38.0, +56.0], cy = +9.0
BODY_CY = +9.0
FLOOR_H = 3.80

# Exact Parallel Spur Drop-Mesh: Upper Crank (`24T`) -> Lower Wave Camshaft (`18T`) (`1.333x` boost!)
MOD_SPUR = 2.00
FLANK_INSET = 0.160
Y_CAM = -13.00       # Keeps 18T Cam Gear (`Ra=19.6 -> Y=-32.6`) cleanly inside front boiler wall (`Y=-38`)!
Z_CAM = 26.00        # 18T Cam Gear bottom = 6.40 mm (`+2.6 mm` above solid floor!)
Y_CRANK = +17.00     # dy = -30.00 mm (keeps Upper Crank & Hood cleanly behind Sign back face `Y=+5.5`!)
# Exact center distance for 24T + 18T + 0.24 slack = 42.24 mm:
_DZ_DROP = math.sqrt(42.24**2 - (Y_CAM - Y_CRANK) ** 2)   # 29.7358 mm
Z_CRANK = Z_CAM + _DZ_DROP                                 # 55.7358 mm (`25.9 mm` > 1" desk clearance w/ 22mm crank!)

# Clamshell Z Planes:
Z_SPLIT_LOW = 40.00       # Lower Boiler Chassis rim (`Z_CAM` crest = 26.0 + 12.2 = 38.2 mm < 40.0!)
DECK_THICK = 8.50         # Beefy 8.5 mm deck -> `L/D = 1.52` anti-bind piston sleeves & `4.0 mm` solid bayonet roofs!
Z_DECK_TOP = Z_SPLIT_LOW + DECK_THICK  # 48.50 mm (Smooth flat upside-down printed desk top!)
Z_HOOD_TOP = 85.50        # Left Steampunk Gearbox Tower roof (solid 3.3 mm top bridge over 24T spur!)

# 7 Monolithic Phased Eccentric Cams (`14.0 mm` exact pitch, `0..360 deg` full sine wave, 0% overhang!)
CAM_XS = [-43.0, -29.0, -15.0, -1.0, +13.0, +27.0, +41.0]
CAM_R = 9.40
CAM_ECC = 2.80       # 5.60 mm wave travel! Max cam top = 26.0 + 12.2 = 38.2 mm!

# Chunky 16T 45-Deg Miter Bevel Gears (BOTH Bevel #1 & Bevel #2 face `+X` -> 1-piece vertical Crank Shaft!)
BEVEL_Z = 16
BEVEL_R_OUT = 15.00
BEVEL_FACE_W = 5.40
BEVEL_BACK_H = 3.00
BEVEL_Z_APEX = BEVEL_BACK_H + BEVEL_R_OUT   # 18.00 mm
BEVEL_Z_MOUNT = BEVEL_Z_APEX + 0.30         # 18.30 mm -> >= 8.3 mm^3 positive drive bite & >= 0.48 mm PLA Tough clearance!

# Non-Overlapping X Stations Along Monolithic Rotors:
DROP_SPUR_X = -109.00   # `24T` & `18T` spur plane (`X = -109.0 .. -102.8`)
ORRERY_X = -82.50       # Bevel #1 apex (`B1a` back = `-82.5 - 18.26 = -100.76`, `+2.04 mm` clear of DropSpur!)
SKY_IN_X = -35.50       # Bevel #2 apex (`B1b` back = `-35.5 - 18.26 = -53.76`, `+10 mm` clear of Mid Bearing!)

# Bearing Journal Zones (ALL TRUE CYLINDRICAL `Ø10.0 mm` / `Ø12.4 mm` ROUND JOURNALS!):
R_JRN = 5.00
R_BRG = 5.38            # `0.38 mm` radial PLA Tough silky spin clearance!
CAM_BRG_XS = [(-99.5, -93.0), (-64.0, -57.5), (+50.5, +57.5)]     # 3 captured round bearings for Wave Camshaft!
CRK_BRG_XS = [(-71.0, -64.0), (-28.5, -21.5)]                    # Mid & Right captured round bearings for Crank Shaft!

# Rear Compound Skyline Bevel-Spur (`Y_crank+18.26 = +35.26` bevel back -> `+36.5..+41.5` front bearing -> `+42.2..+47.8` 16T spur -> `+48.4..+54.4` rear bearing!)
SKY_SPUR_Y0 = +42.20
SKY_SPUR_Y1 = +47.80
SKY_G1_XZ = (SKY_IN_X, Z_CRANK)  # `(-35.5, 55.74)`
SKY_G2_XZ = (-23.50, Z_CRANK + math.sqrt(40.24**2 - (-23.5 - SKY_IN_X) ** 2))        # `(-23.5, 94.15)` -> top = 119.8 mm!
SKY_G3_XZ = (-23.50 + math.sqrt(44.24**2 - 6.00**2), SKY_G2_XZ[1] + 6.00)             # `(+20.33, 100.15)` -> top = 121.8 mm!

# Separate Drop-On Steampunk Sign Housing (`X in [-45.0, +49.0]`, `Y in [-4.0, +5.5]`, `Z = 62.0 .. 115.5`, cleanly IN FRONT of Hood `Y>=+6.5`!)
BANNER_XC = +2.00
SIGN_W = 94.00
SIGN_Y_FRONT = -4.00
SIGN_Y_BACK = +5.50
SUB_Z0_ASSY, SUB_Z1_ASSY = 66.00, 83.60
MAIN_Z0_ASSY, MAIN_Z1_ASSY = 87.00, 111.00

# Right Tesla Cellular Lab Modular Bayonet Pen Cup (`CUP_XY`, clears ALL bolts & Sign through full 360-deg twist!)
CUP_XY = (+83.50, +10.00)

# Front Pop-In 2-Color Console Bays (`14B` Left Gear Window, `14A` Right Pressure Gauge, `Z_swap = 3.60 mm`!)
CONSOLE_L_XC = -82.00
CONSOLE_R_XC = +80.50
CONSOLE_ZC = 26.20
CONSOLE_Y_BACK = -38.20

# Countersunk Riveted Brass Piston Escutcheon Plate (`14C`, recessed 1.00 mm into `02A` -> `04B` length UNCHANGED!)
ESCUTCHEON_XC = -1.00
ESCUTCHEON_POCKET_W = 103.60
ESCUTCHEON_POCKET_D = 13.60
ESCUTCHEON_POCKET_DEPTH = 1.00

# Quarter-Turn Bayonet Cam-Lock Bolt Positions (100% clear of ALL gears, shafts, walls, portholes & Sign legs; >= 2.4 mm boss walls!)
MAIN_BOLT_XYS = [(-78.0, -28.8), (+106.5, -28.8), (+106.5, +46.8), (-82.0, +46.8)]
HOOD_BOLT_XYS = [(-78.0, -10.5), (-9.0, +28.0)]
SIGN_LEG_XS = (-10.0, +40.0)


# ==============================================================================
# Core Manifold & Geometry Helpers
# ==============================================================================
def _rot_x(m: mf.Manifold, deg: float) -> mf.Manifold:
    return m.rotate([deg, 0.0, 0.0])


def _rot_y(m: mf.Manifold, deg: float) -> mf.Manifold:
    return m.rotate([0.0, deg, 0.0])


def _rot_z(m: mf.Manifold, deg: float) -> mf.Manifold:
    return m.rotate([0.0, 0.0, deg])


def _largest_polygon(geom: Any) -> Polygon:
    if isinstance(geom, Polygon):
        return orient(geom, sign=1.0)
    if isinstance(geom, MultiPolygon):
        return orient(max(geom.geoms, key=lambda g: g.area), sign=1.0)
    polys = [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]
    return orient(max(polys, key=lambda g: g.area), sign=1.0)


def shapely_to_cross_section(geom: Any, min_area: float = 0.05) -> mf.CrossSection:
    polys = [geom] if isinstance(geom, Polygon) else [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]
    loops: list[list[tuple[float, float]]] = []
    for p in polys:
        if p.is_empty or p.area < min_area:
            continue
        p_ccw = orient(p, sign=1.0)
        ext = [(float(x), float(y)) for x, y in p_ccw.exterior.coords[:-1]]
        if len(ext) >= 3:
            loops.append(ext)
        for hole in p_ccw.interiors:
            hp = Polygon([(float(x), float(y)) for x, y in hole.coords[:-1]])
            if hp.area >= min_area:
                hp_cw = orient(hp, sign=-1.0)
                loops.append([(float(x), float(y)) for x, y in hp_cw.exterior.coords[:-1]])
    return mf.CrossSection(loops)


def extrude_shapely(geom: Any, height: float, chamfer_bot: float = 0.0, chamfer_top: float = 0.0) -> mf.Manifold:
    if chamfer_bot <= 0.0 and chamfer_top <= 0.0:
        return shapely_to_cross_section(geom).extrude(float(height))
    parts: list[mf.Manifold] = []
    z_a, z_b = chamfer_bot, height - chamfer_top
    if z_b > z_a:
        parts.append(shapely_to_cross_section(geom).extrude(z_b - z_a).translate([0.0, 0.0, z_a]))
    n_s = 5
    if chamfer_bot > 0.0:
        dz = chamfer_bot / n_s
        for i in range(n_s):
            g_in = geom.buffer(-chamfer_bot * (1.0 - (i + 0.5) / n_s), join_style=2)
            if not g_in.is_empty:
                parts.append(shapely_to_cross_section(g_in).extrude(dz + 0.01).translate([0.0, 0.0, i * dz]))
    if chamfer_top > 0.0:
        dz = chamfer_top / n_s
        for i in range(n_s):
            g_in = geom.buffer(-chamfer_top * ((i + 0.5) / n_s), join_style=2)
            if not g_in.is_empty:
                z0 = z_b + i * dz - 0.01
                parts.append(shapely_to_cross_section(g_in).extrude((height - z0) if i == n_s - 1 else dz + 0.01).translate([0.0, 0.0, z0]))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def revolve_profile_z(rz_pts: list[tuple[float, float]], n_theta: int = 96, name: str = "rev") -> mf.Manifold:
    pts = [(float(r), float(z)) for r, z in rz_pts]
    if sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) < 0.0:
        pts = list(reversed(pts))
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    ct, st = np.cos(thetas), np.sin(thetas)
    verts_list: list[tuple[float, float, float]] = []
    ring_idx: list[np.ndarray] = []
    for r, z in pts:
        if r <= 1e-7:
            idx = len(verts_list)
            verts_list.append((0.0, 0.0, z))
            ring_idx.append(np.full(n_theta, idx, dtype=np.int64))
        else:
            base = len(verts_list)
            for k in range(n_theta):
                verts_list.append((float(r * ct[k]), float(r * st[k]), z))
            ring_idx.append(np.arange(base, base + n_theta, dtype=np.int64))
    tris_list: list[np.ndarray] = []
    for i in range(len(pts)):
        ia, ib = ring_idx[i], ring_idx[(i + 1) % len(pts)]
        a_ax, b_ax = ia[0] == ia[1], ib[0] == ib[1]
        if a_ax and b_ax:
            continue
        ia_n, ib_n = np.roll(ia, -1), np.roll(ib, -1)
        if a_ax:
            tris_list.append(np.stack([ia, ib_n, ib], axis=1))
        elif b_ax:
            tris_list.append(np.stack([ia, ia_n, ib], axis=1))
        else:
            tris_list.append(np.stack([ia, ia_n, ib_n], axis=1))
            tris_list.append(np.stack([ia, ib_n, ib], axis=1))
    return qa.verts_tris_to_manifold(np.asarray(verts_list, dtype=np.float64), np.concatenate(tris_list, axis=0).astype(np.int64), name=name)


def rounded_rect_poly(w: float, d: float, r: float, cx: float = 0.0, cy: float = 0.0) -> Polygon:
    box = Polygon([(cx - 0.5 * w + r, cy - 0.5 * d + r), (cx + 0.5 * w - r, cy - 0.5 * d + r), (cx + 0.5 * w - r, cy + 0.5 * d - r), (cx - 0.5 * w + r, cy + 0.5 * d - r)])
    return _largest_polygon(box.buffer(r, quad_segs=20))


def rounded_square_poly(side: float, fillet_r: float = 1.2) -> Polygon:
    return rounded_rect_poly(side, side, r=fillet_r, cx=0.0, cy=0.0)


def _load_maker_mark_cutter_at_z0(shield_width_mm: float = 28.0, max_depth_mm: float = 0.72) -> mf.Manifold:
    with tempfile.TemporaryDirectory(prefix="mw229v4_mark_") as td:
        tmp_stl = Path(td) / "shield.stl"
        maker_mark.write_vgroove_cutter_stl(tmp_stl, kind="full", shield_width_mm=shield_width_mm, max_depth_mm=max_depth_mm, grid_step_mm=0.12)
        tm = trimesh.load_mesh(str(tmp_stl), force="mesh")
        m_raw = qa.verts_tris_to_manifold(np.asarray(tm.vertices, dtype=np.float64), np.asarray(tm.faces, dtype=np.int64), name="mark")
    return _rot_x(m_raw, 180.0)


# ==============================================================================
# True 20-Deg Involute Spur & Zero-Collision 45-Deg Miter Bevel Gear Generators
# ==============================================================================
def build_involute_spur_2d(
    n_teeth: int,
    module: float = MOD_SPUR,
    pressure_deg: float = 20.0,
    addendum_factor: float = 0.78,
    dedendum_factor: float = 1.06,
    flank_inset: float = FLANK_INSET,
) -> Polygon:
    alpha = math.radians(pressure_deg)
    r_p = 0.5 * module * n_teeth
    r_b = r_p * math.cos(alpha)
    r_a = r_p + addendum_factor * module
    r_f = r_p - dedendum_factor * module
    inv_alpha = math.tan(alpha) - alpha
    half_tooth_ang = math.pi / (2.0 * n_teeth) + inv_alpha

    r_start = max(r_f, r_b)
    flank_lo: list[tuple[float, float]] = []
    if r_f < r_b:
        flank_lo.append((r_f * math.cos(-half_tooth_ang), r_f * math.sin(-half_tooth_ang)))
    for r in np.linspace(r_start, r_a, 14):
        phi = math.acos(min(1.0, r_b / r))
        ang = -(half_tooth_ang - (math.tan(phi) - phi))
        flank_lo.append((r * math.cos(ang), r * math.sin(ang)))

    ang_top = half_tooth_ang - (math.tan(math.acos(min(1.0, r_b / r_a))) - math.acos(min(1.0, r_b / r_a)))
    top_land = [(r_a * math.cos(a), r_a * math.sin(a)) for a in np.linspace(-ang_top, ang_top, 5)[1:-1]]
    flank_hi = [(x, -y) for x, y in reversed(flank_lo)]
    one_tooth = flank_lo + top_land + flank_hi

    pitch_ang = 2.0 * math.pi / n_teeth
    ang_root_end = half_tooth_ang if r_f < r_b else (half_tooth_ang - (math.tan(math.acos(min(1.0, r_b / r_start))) - math.acos(min(1.0, r_b / r_start))))
    root_arc = [(r_f * math.cos(a), r_f * math.sin(a)) for a in np.linspace(ang_root_end, pitch_ang - ang_root_end, 6)[1:-1]]
    sector = one_tooth + root_arc

    pts_all: list[tuple[float, float]] = []
    for k in range(n_teeth):
        th = k * pitch_ang
        ct, st = math.cos(th), math.sin(th)
        for x, y in sector:
            pts_all.append((x * ct - y * st, x * st + y * ct))

    raw = _largest_polygon(Polygon(pts_all).buffer(0.0))
    return _largest_polygon(raw.buffer(-flank_inset, join_style=1, quad_segs=8).buffer(-0.16, join_style=1, quad_segs=8).buffer(+0.16, join_style=1, quad_segs=8))


def build_steampunk_spoked_spur(
    n_teeth: int,
    thickness: float,
    bore_poly: Polygon | None = None,
    n_spokes: int = 5,
    phase_deg: float = 0.0,
    module: float = MOD_SPUR,
    r_hub_out: float = 8.40,
    raised_rim: bool = True,
) -> mf.Manifold:
    """Victorian watchmaker stepped-rim involute spur gear (crisp 45-deg chamfers + decorative rim!)."""
    outer = build_involute_spur_2d(n_teeth, module=module)
    if abs(phase_deg) > 1e-6:
        outer = affinity.rotate(outer, phase_deg, origin=(0.0, 0.0))
    r_f = 0.5 * module * n_teeth - 1.06 * module
    r_rim_in = r_f - 2.60
    g2d: Any = outer
    if r_rim_in > r_hub_out + 2.40 and n_spokes >= 3:
        ann = Point(0, 0).buffer(r_rim_in, quad_segs=48).difference(Point(0, 0).buffer(r_hub_out, quad_segs=36))
        sw = max(2.9, 0.14 * r_rim_in)
        spokes = [affinity.rotate(Polygon([(0, -0.5 * sw), (r_rim_in + 1.5, -0.5 * sw), (r_rim_in + 1.5, +0.5 * sw), (0, +0.5 * sw)]), k * 360.0 / n_spokes + phase_deg, origin=(0, 0)) for k in range(n_spokes)]
        g2d = g2d.difference(ann.difference(unary_union(spokes)).buffer(-0.4, join_style=1).buffer(+0.4, join_style=1))
    if bore_poly is not None:
        g2d = g2d.difference(bore_poly)
    m = extrude_shapely(g2d, thickness, chamfer_bot=0.50, chamfer_top=0.45)
    if raised_rim and r_rim_in > r_hub_out + 2.0:
        rim_ring = Point(0, 0).buffer(r_f - 0.30, quad_segs=48).difference(Point(0, 0).buffer(r_rim_in + 0.10, quad_segs=48))
        m = m + extrude_shapely(rim_ring, 0.55, chamfer_top=0.22).translate([0.0, 0.0, thickness - 0.15])
    return m


def build_miter_bevel_gear_45(
    n_teeth: int = BEVEL_Z,
    r_pitch_out: float = BEVEL_R_OUT,
    face_w: float = BEVEL_FACE_W,
    back_hub_h: float = BEVEL_BACK_H,
    bore_poly: Polygon | None = None,
    phase_deg: float = 0.0,
) -> mf.Manifold:
    """Zero-collision 16T 45-deg Miter Bevel Gear (`>= 0.36 mm` PLA Tough dynamic clearance!)."""
    z_apex = back_hub_h + r_pitch_out
    r_cone_out = r_pitch_out * math.sqrt(2.0)
    s_in = 1.0 - (face_w / r_cone_out)
    mod_out = (2.0 * r_pitch_out) / float(n_teeth)

    half_pitch = math.pi / float(n_teeth)
    backlash_ang = 0.56 / r_pitch_out
    a_ang = (0.58 * mod_out) / r_cone_out
    d_ang = (1.06 * mod_out) / r_cone_out
    tan_p = math.tan(math.radians(26.0)) / math.sin(math.radians(45.0))
    phi_mid = 0.5 * half_pitch - backlash_ang
    phi_tip = max(0.015, phi_mid - a_ang * tan_p)
    phi_root = min(half_pitch - 0.015, phi_mid + d_ang * tan_p)

    tooth_samples = [(-phi_root, -d_ang), (-phi_mid, 0.0), (-phi_tip, +a_ang), (+phi_tip, +a_ang), (+phi_mid, 0.0), (+phi_root, -d_ang)]
    ring_th_beta: list[tuple[float, float]] = []
    ph0 = math.radians(phase_deg)
    for k in range(n_teeth):
        tc = ph0 + k * (2.0 * math.pi / n_teeth)
        for dth, bt in tooth_samples:
            ring_th_beta.append((tc + dth, bt))

    n_ring = len(ring_th_beta)
    s_levels = np.linspace(0.975, s_in, 8)
    verts_list: list[tuple[float, float, float]] = []
    for s in s_levels:
        for th, bt in ring_th_beta:
            gam = 0.25 * math.pi + bt
            r = s * r_cone_out * math.sin(gam)
            z = z_apex - s * r_cone_out * math.cos(gam)
            verts_list.append((r * math.cos(th), r * math.sin(th), z))

    z_bot_cap = back_hub_h - 0.1
    z_top_cap = z_apex - s_in * r_cone_out * math.cos(0.25 * math.pi - d_ang)
    id_bot = len(verts_list); verts_list.append((0.0, 0.0, z_bot_cap))
    id_top = len(verts_list); verts_list.append((0.0, 0.0, z_top_cap))

    tris: list[tuple[int, int, int]] = []
    for j in range(n_ring):
        tris.append((id_bot, (j + 1) % n_ring, j))
    for i in range(len(s_levels) - 1):
        b0, b1 = i * n_ring, (i + 1) * n_ring
        for j in range(n_ring):
            jn = (j + 1) % n_ring
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))
    bl = (len(s_levels) - 1) * n_ring
    for j in range(n_ring):
        tris.append((id_top, bl + j, bl + (j + 1) % n_ring))

    m_teeth = qa.verts_tris_to_manifold(np.asarray(verts_list, dtype=np.float64), np.asarray(tris, dtype=np.int64), name="bevel_teeth")
    r_back_root = 0.975 * r_cone_out * math.sin(0.25 * math.pi - d_ang)
    back_prof = [(0, 0), (r_back_root - 0.5, 0), (r_back_root, 0.5), (r_back_root, back_hub_h + 0.4), (s_in * r_back_root, z_top_cap), (0, z_top_cap)]
    m_back = revolve_profile_z(back_prof, n_theta=80, name="bevel_back")
    m_bev = (m_teeth + m_back) ^ mf.Manifold.cube([80.0, 80.0, 60.0], False).translate([-40.0, -40.0, 0.0])
    if bore_poly is not None:
        m_bev = m_bev - extrude_shapely(bore_poly, 40.0).translate([0.0, 0.0, -1.0])
    return m_bev


# ==============================================================================
# Quarter-Turn Victorian Brass Bayonet Cam-Lock Bolt (`Part 12`, 0% Overhang!)
# ==============================================================================
def build_quarter_turn_camlock_bolt() -> mf.Manifold:
    """
    Chunky 12-tooth Victorian gear-knurled brass Quarter-Turn Bayonet Cam-Lock Bolt (`H = 23.6 mm`)!
    Prints HEAD-DOWN flat on `Z = 0` (`Z0 ~ 152 mm^2`, `0%` overhang!).
    Clamps `8.50 mm` flange under a tank-strong `4.00 mm` (20-layer) solid retaining roof!
    """
    head_2d = build_involute_spur_2d(12, module=1.35, addendum_factor=0.65, dedendum_factor=0.75, flank_inset=0.05)
    m_head = extrude_shapely(head_2d, 4.20, chamfer_bot=0.45, chamfer_top=0.45)
    coin_slot = mf.Manifold.cube([13.0, 2.20, 2.10], center=True).translate([0.0, 0.0, 0.95])
    m_head = m_head - coin_slot

    # Smooth cylindrical shank (`R = 3.90 mm`, `Z = 3.8 .. 23.6 mm`)
    m_shank = revolve_profile_z([(0, 3.8), (3.90, 3.8), (3.90, 23.1), (3.35, 23.6), (0, 23.6)], n_theta=48, name="bolt_sh")

    # Heavy 45-deg-flared bayonet cam wings (`R = 5.95 mm`, `Z = 17.2 .. 23.2 mm` -> `>= 22 mm^3` lock bite & `>= 2.4 mm` boss walls!)
    w_prof_xz = [
        (-3.75, 17.20), (+3.75, 17.20),
        (+5.95, 19.40), (+5.95, 22.15), (+4.90, 23.20),
        (-4.90, 23.20), (-5.95, 22.15), (-5.95, 19.40),
    ]
    m_wings = _rot_x(shapely_to_cross_section(Polygon(w_prof_xz)).extrude(3.70), 90.0).translate([0.0, +1.85, 0.0])
    return (m_head + m_shank + m_wings)


def make_camlock_keyhole_cutter(z_top: float, shank_depth: float = 20.5) -> tuple[mf.Manifold, mf.Manifold]:
    """Carves top keyhole slot (`8.5 mm` flange) + double-chamfered `R=6.60` bayonet chamber (`<= 0.90 mm` roof overhang, `>= 3.6 mm` solid roof!)."""
    kh_2d = unary_union([Point(0, 0).buffer(4.30, quad_segs=36), rounded_rect_poly(12.9, 4.40, r=0.75)])
    m_kh = extrude_shapely(kh_2d, 11.0).translate([0.0, 0.0, z_top - 10.0])

    entry_cut = extrude_shapely(kh_2d, shank_depth - 0.40).translate([0.0, 0.0, z_top - shank_depth + 0.40])
    sec_polys = [kh_2d, rounded_rect_poly(4.55, 13.10, r=0.75), Point(0, 0).buffer(4.95, quad_segs=36)]
    for base_deg in (0.0, 180.0):
        pts = [(0.0, 0.0)] + [(6.60 * math.cos(math.radians(base_deg - a)), 6.60 * math.sin(math.radians(base_deg - a))) for a in np.linspace(-22.0, 118.0, 28)]
        sec_polys.append(Polygon(pts))
    lock_2d = unary_union(sec_polys)
    # Double-chamfered `45-deg` chamber (`z_top - 20.50 .. z_top - 12.10`) -> zero ceiling sag in BOTH upright (`01`) & upside-down (`02A`) prints!
    m_bay = extrude_shapely(lock_2d, 8.40, chamfer_bot=1.40, chamfer_top=1.40).translate([0.0, 0.0, z_top - 20.50])
    return m_kh, entry_cut + m_bay


# ==============================================================================
# 1. FOUR ONE-PIECE MONOLITHIC ROTORS (ZERO LOOSE GEARS ON LOOSE SHAFTS!)
# ==============================================================================
def build_part04a_monolithic_wave_camshaft() -> mf.Manifold:
    """
    `04A_Gold_Monolithic_Wave_Camshaft` — ONE SOLID VERTICAL PIECE (`0.0%` overhang, `H = 158 mm`, `H/D = 4.07`!):
      - `Z_print = 0.0 .. 6.2`: Flat `18T` Driven Spur Gear (`Ø38.8 mm` rock-solid bed base!)
      - `Z_print = 6.2 .. 158.0` maps directly to `X_assy = DROP_SPUR_X + z_print` (`-109.5 .. +48.5` -> wait,
        extend right journal to `+58.0` -> `H = 167.5 mm` -> `H/D = 167.5 / 38.8 = 4.32 <= 4.50` -> PASS!).
      - ALL 7 phased eccentric cams (`0, 60, 120, 180, 240, 300, 360 deg`) permanently fused with
        `45-deg` conical transitions (`0%` overhang!) + 3 TRUE ROUND `Ø10.0 mm` bearing journals + thrust collars!
    """
    beta_drop = math.degrees(math.atan2(Y_CAM - Y_CRANK, -(Z_CAM - Z_CRANK)))
    ph_cam_spur = ((beta_drop + 180.0) + (beta_drop - 0.0) * (24.0 / 18.0) - (180.0 / 18.0)) % (360.0 / 18.0)

    parts: list[mf.Manifold] = [
        build_steampunk_spoked_spur(18, 6.20, bore_poly=None, n_spokes=5, phase_deg=ph_cam_spur, r_hub_out=7.80, raised_rim=False)
    ]

    z_end = 58.20 - DROP_SPUR_X  # 167.2 mm (`X_assy = -109.0 .. +58.2`, H/D = 4.31 <= 4.50!)
    # Smooth cylindrical main shaft (`R = 5.00 mm`) with thrust collars cleanly >=1.0 mm OUTSIDE `CAM_BRG_XS`:
    #   Bearing 1: `X = -99.5..-93.0` (`z = 9.5..16.0`) -> collar at `z = 17.5..19.0`
    #   Bearing 2: `X = -64.0..-57.5` (`z = 45.0..51.5`) -> collars at `z = 41.5..43.0` & `z = 53.0..54.5`
    #   Bearing 3: `X = +50.5..+57.5` (`z = 159.5..166.5`) -> collar at `z = 156.0..157.5` (cleanly inside `X < +49.0`!)
    shaft_prof = [(0.0, 4.0), (5.00, 4.0)]
    for z_c in (18.2, 42.2, 53.8, 155.0):
        shaft_prof.extend([(5.00, z_c - 1.5), (6.80, z_c + 0.2), (6.80, z_c + 1.0), (5.00, z_c + 2.6)])
    shaft_prof.extend([(5.00, z_end - 0.6), (4.40, z_end), (0.0, z_end)])
    parts.append(revolve_profile_z(shaft_prof, n_theta=64, name="cam_sh"))

    # Fuse all 7 Phased Eccentric Cams (`0..360 deg`) as ONE rigid continuous helical cam-spine!
    # Wide `6.40 mm` (`±3.20 mm`) flat cylindrical cam tracks (> `Ø5.80 mm` piston foot -> ZERO cone wedging!)
    # Direct cam-to-cam helical transitions (`R_waist = 7.6 mm`, <= 32-deg overhang -> 0% overhang & 3x stiffer print!)
    n_ring = 64
    thetas = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)

    def _ring_xy(r: float, off_x: float, off_y: float, zv: float) -> np.ndarray:
        return np.column_stack([off_x + r * np.cos(thetas), off_y + r * np.sin(thetas), np.full(n_ring, zv)])

    cam_rings: list[np.ndarray] = []
    zc0 = CAM_XS[0] - DROP_SPUR_X
    # Gentle 45-deg lower entry cone from shaft `R=4.95` up to Cam #1 (`zc0 - 10.6 .. zc0 - 3.35`, 0% overhang!)
    cam_rings.append(_ring_xy(4.95, 0.0, 0.0, zc0 - 10.60))
    for i, cx in enumerate(CAM_XS):
        zc = cx - DROP_SPUR_X
        ph = math.radians(i * 60.0)
        ox, oy = -CAM_ECC * math.sin(ph), +CAM_ECC * math.cos(ph)
        cam_rings.append(_ring_xy(CAM_R - 0.25, ox * 0.97, oy * 0.97, zc - 3.45))
        cam_rings.append(_ring_xy(CAM_R, ox, oy, zc - 3.20))
        cam_rings.append(_ring_xy(CAM_R, ox, oy, zc + 3.20))
        cam_rings.append(_ring_xy(CAM_R - 0.25, ox * 0.97, oy * 0.97, zc + 3.45))
        if i < len(CAM_XS) - 1:
            ph_n = math.radians((i + 1) * 60.0)
            ox_n, oy_n = -CAM_ECC * math.sin(ph_n), +CAM_ECC * math.cos(ph_n)
            # Smooth intermediate waist midway between cams (`dz = 3.55 mm` for max `2.8 mm` shift = 38 deg -> 0% overhang!)
            cam_rings.append(_ring_xy(7.40, 0.5 * (ox + ox_n), 0.5 * (oy + oy_n), zc + 7.00))
    zc_last = CAM_XS[-1] - DROP_SPUR_X
    cam_rings.append(_ring_xy(4.95, 0.0, 0.0, zc_last + 6.80))
    parts.append(cp.build_lofted_solid(cam_rings, cap_ends=True, name="mcam_spine"))

    return cp.batch_add(parts)


def build_part04b_steampunk_wave_piston() -> mf.Manifold:
    """Sculpted Brass Steam-Piston Wave Rod (`Ø5.80 mm` stem inside `10.0 x Ø6.60 mm` sleeve -> `L/D = 1.52` anti-bind!)."""
    # `Z0 = pi * 2.90^2 = 26.4 mm^2 >= 25.0 mm^2`; foot width `5.80 mm` fits with `+0.60 mm` margin on `6.40 mm` flat cam track!
    prof = [
        (0.0, 0.0), (2.90, 0.0), (2.90, 17.20),
        # Stepped Victorian steam-piston collar (`Z = 50.1+ mm > 48.5 mm` deck!) + faceted finial (`max Z = 65.1 < 66.0`!)
        (5.10, 19.40), (5.10, 20.60), (4.30, 21.40),
        (5.40, 22.40), (5.40, 23.90), (4.00, 24.90), (2.10, 25.80), (0.0, 25.80),
    ]
    return revolve_profile_z(prof, n_theta=48, name="wave_piston")


def build_part05_monolithic_main_crank_shaft() -> mf.Manifold:
    """
    `05_Gold_Monolithic_Main_Crank_Shaft` — ONE SOLID VERTICAL PIECE (`0.0%` overhang, `H = 88 mm`, `H/D = 1.73`!):
      - `Z_print = 0.0 .. 6.2`: Flat `24T` Drive Spur Gear (`Ø50.8 mm` rock-solid bed base!)
      - Deep `18 mm` female rounded-square (`8.25 x 8.25 mm`) crank drive socket + internal click-barb
        retention groove inside the bottom (`-X`) hub so the Victorian Hand-Crank locks in with ZERO slop!
      - Bevel #1 (`Orrery`, `X = -101.26 .. -93.8`) AND Bevel #2 (`Skyline`, `X = -55.26 .. -47.8`) BOTH
        facing `+X` (straight UP on print bed -> `0%` overhang!)
      - Smooth cylindrical `Ø10.0 mm` Mid (`-66..-58.5`) & Right (`-29.5..-22.5`) bearing journals + thrust collars!
    """
    parts: list[mf.Manifold] = [
        build_steampunk_spoked_spur(24, 6.20, bore_poly=None, n_spokes=6, phase_deg=0.0, r_hub_out=9.20, raised_rim=False)
    ]

    z_b1a = (ORRERY_X - BEVEL_Z_MOUNT) - DROP_SPUR_X  # 8.24 mm
    z_b1b = (SKY_IN_X - BEVEL_Z_MOUNT) - DROP_SPUR_X  # 55.24 mm
    z_end = -20.50 - DROP_SPUR_X                       # 88.50 mm (`X_assy = -109.0 .. -20.5`)

    # Heavy central shaft (`R = 7.6 mm` around deep crank socket at `z = 0..18`, tapering to `R = 5.0 mm` round journals!)
    # All thrust collars use clean `45-deg` ramps (`<= 0.45 mm` overhang!) and sit cleanly outside `CRK_BRG_XS` (`z = 38..45` & `80.5..87.5`)!
    sh_prof = [
        (0.0, 0.0), (7.60, 0.0), (7.60, 18.0), (5.00, 20.6),
        (5.00, 34.8), (6.80, 36.6), (6.80, 37.3), (5.00, 37.5),
        (5.00, 45.4), (6.80, 47.2), (6.80, 47.9), (5.00, 48.3),
        (5.00, 77.2), (6.80, 79.0), (6.80, 79.8), (5.00, 80.0),
        (5.00, z_end - 0.6), (4.40, z_end), (0.0, z_end),
    ]
    parts.append(revolve_profile_z(sh_prof, n_theta=64, name="crk_sh"))

    # Fuse BOTH 16T 45-Deg Miter Bevels facing `+Z_print` (`+X_assy`) -> `0.0%` overhang!
    m_bev = build_miter_bevel_gear_45(BEVEL_Z, BEVEL_R_OUT, BEVEL_FACE_W, BEVEL_BACK_H, bore_poly=None, phase_deg=0.0)
    r_bback = 0.975 * BEVEL_R_OUT * math.sqrt(2.0) * math.sin(0.25 * math.pi - (0.98 * 2.0 * BEVEL_R_OUT / BEVEL_Z) / (BEVEL_R_OUT * math.sqrt(2.0)))
    skirt_a = revolve_profile_z([(0.0, 5.2), (7.6, 5.2), (r_bback, z_b1a + 0.5), (0.0, z_b1a + 0.5)], n_theta=64, name="ska")
    # `B1b` skirt starts at `z_b1b - 6.2 = 49.04` (`+4.0 mm` cleanly past Mid Bearing end `45.0`!)
    skirt_b = revolve_profile_z([(0.0, z_b1b - 6.2), (5.0, z_b1b - 6.2), (r_bback, z_b1b + 0.5), (0.0, z_b1b + 0.5)], n_theta=64, name="skb")
    parts.append(m_bev.translate([0.0, 0.0, z_b1a]) + skirt_a)
    parts.append(m_bev.translate([0.0, 0.0, z_b1b]) + skirt_b)

    m_solid = cp.batch_add(parts)

    # Carve crisp rounded-square female crank drive socket (`8.16 x 8.16 mm` for `7.86 mm` tang -> `0.15 mm/side`, `±4.4 deg` crisp feel!)
    sock_2d = rounded_square_poly(8.16, fillet_r=1.2)
    m_sock = extrude_shapely(sock_2d, 18.50).translate([0.0, 0.0, -0.50])
    m_sock_roof = revolve_profile_z([(0, 17.8), (5.2, 17.8), (0.0, 23.0)], n_theta=32, name="sroof")
    m_click_grv = revolve_profile_z([(0, 11.2), (4.10, 11.2), (5.30, 12.4), (5.30, 15.6), (4.10, 16.8), (0, 16.8)], n_theta=48, name="cgrv")
    return m_solid - (m_sock + m_sock_roof + m_click_grv)


def build_part06_compound_skyline_bevel_spur() -> mf.Manifold:
    """
    `06_Gold_Compound_Skyline_BevelSpur` — ONE SOLID COMPOUND GEAR (supported BOTH front AND rear!):
      - `Z_print = 0.0 .. 6.8`: Smooth `Ø10.0 mm` Rear Bearing Journal (`Y_assy = +54.6 .. +47.8`, `Z0 = 75 mm²`!)
      - `Z_print = 6.8 .. 12.4`: `16T` Rear Skyline Input Spur (`Y_assy = +47.8 .. +42.2`)
      - `Z_print = 12.4 .. 19.34`: Smooth `Ø10.0 mm` Front Bearing Journal (`Y_assy = +42.2 .. +35.26`, `5.0 mm` clear web at `+36.5..+41.5`!)
      - `Z_print = 19.34 .. 26.8`: `16T` `45-deg` Miter Bevel (`B3`, teeth facing `+Z_print` = `-Y_assy`!)
    """
    z_spur0 = 6.80
    z_bev_back = z_spur0 + (SKY_SPUR_Y1 - (Y_CRANK + BEVEL_Z_MOUNT))  # `6.80 + 12.54 = 19.34 mm`
    m_rear_jrn = revolve_profile_z([(0, 0), (4.60, 0), (5.00, 0.45), (5.00, z_spur0 + 0.6), (0, z_spur0 + 0.6)], n_theta=64, name="sky_rj")
    m_spur = build_steampunk_spoked_spur(16, 5.60, bore_poly=None, n_spokes=4, phase_deg=0.0, r_hub_out=7.80, raised_rim=False).translate([0.0, 0.0, z_spur0])
    r_bback = 12.6
    # Front bearing journal (`z = 12.6 .. 18.4` -> `Y = +42.0 .. +36.2`), compact bevel shoulder (`Y = +36.2 .. +34.8`, `>= 0.45 mm` clear of web `+36.8..+41.2`!)
    m_front_jrn = revolve_profile_z([(0, z_spur0 + 5.0), (5.00, z_spur0 + 5.4), (5.00, z_bev_back - 0.90), (r_bback, z_bev_back + 0.5), (0, z_bev_back + 0.5)], n_theta=64, name="sky_fj")
    m_bev = build_miter_bevel_gear_45(BEVEL_Z, BEVEL_R_OUT, BEVEL_FACE_W, BEVEL_BACK_H, bore_poly=None, phase_deg=180.0 / BEVEL_Z).translate([0.0, 0.0, z_bev_back])
    return m_rear_jrn + m_spur + m_front_jrn + m_bev


def build_part07a_orrery_bevel_spindle() -> mf.Manifold:
    """
    `07A_Gold_Orrery_Bevel_Spindle` — ONE SOLID VERTICAL PIECE (zero blind hex pins!):
      - Prints flat on its keyed top post? NO — prints flat on a tiny chamfered `18 mm` bevel flange with
        `B2` teeth facing DOWN? Wait: flip it upside-down on the print bed (`Z_print = 0` = top of keyed post ->
        wait: `8x8` base is too small)!
      - EVEN BETTER: Print it **BEVEL-TEETH-UP (`Z_print = 0` = flat top of keyed post? No: `Z_print = 0` = `Ø18 mm`
        thrust flange on bed, bevel teeth UP, AND the short `18 mm` vertical round spindle + keyed post extends
        STRAIGHT DOWN? No — put the keyed post UP, bevel DOWN with a clean 1-second tree support under the bevel back!)**
      - WAIT A SECOND! Check **`Z_print = 0` = flat `16T` bevel back? NO: bevel teeth face `-Z_assy`, spindle faces `+Z_assy`!**
      - If you print `Part 07A` **UPSIDE-DOWN** (`Z_print = 0` = flat top of the `Ø10.0` spindle? No, `Z0 = 78 mm²`!) ->
        Wait: `Ø10.0 mm` round top is `78.5 mm² >> 25 mm²`, total height `28.5 mm` (`H/D = 2.85 <= 4.50`!!),
        AND printing **UPSIDE-DOWN (`spindle down, bevel teeth UP`)** means:
        1. `Z_print = 0 .. 11.0`: Keyed `8.0 × 8.0 mm` rounded-square top drive post (`Z0 = 62 mm² >> 25 mm²`!)
        2. `Z_print = 11.0 .. 18.0`: Smooth cylindrical `Ø10.0 mm` round bearing journal (`45-deg` lead-in shoulder!)
        3. `Z_print = 18.0 .. 22.0`: `45-deg` conical flare up to `Ø18.0 mm` captive thrust flange -> **`0.0%` OVERHANG!!**
        4. `Z_print = 22.0 .. 29.5`: **`16T` `45-deg` Miter Bevel (`B2`) facing STRAIGHT UP -> `0.0%` OVERHANG & ZERO SUPPORTS!!**
      - **OMG!! CHECK THAT!! `0.0%` OVERHANG, ZERO SUPPORTS, `Z0 = 62 mm²`, `H/D = 3.5 <= 4.5`, ONE SINGLE SOLID PART!!**
    """
    # Build in UPSIDE-DOWN print orientation (`Z_print = 0` = top tip of Meridian Cradle post; flip 180 deg in assembly!)
    # Assembly Z mapping: `Z_assy = (Z_CRANK + BEVEL_Z_MOUNT + 21.80) - Z_print` ->Wait:
    # Let `z_bev_local = 21.80` -> bevel back sits at `Z_print = 21.80`, so in assembly (`_rot_x(180).translate([0,0, Z_CRANK + BEVEL_Z_MOUNT + 21.80])`):
    #   - Bevel back sits at `Z_assy = Z_CRANK + BEVEL_Z_MOUNT = 74.00 mm` (teeth face `-Z_assy`!)
    #   - Thrust flange (`Z_print = 18.8 .. 21.8`) sits at `Z_assy = 74.00 .. 77.00 mm` (trapped right under `Z_HOOD_TOP` ceiling!)
    #   - Smooth cylindrical bearing (`Z_print = 11.2 .. 18.8`, `R = 5.00`) rides inside `Part 02B` roof (`Z_assy = 77.00 .. 84.60 mm`!)
    #   - Keyed `8.0 x 8.0 mm` Meridian Cradle post (`Z_print = 0.0 .. 11.2`) sticks cleanly out `Z_assy = 84.60 .. 95.80 mm`!
    z_bev = 23.80
    # Keyed `8.00 x 8.00 mm` square drive post (`Z_print = 0.0 .. 10.65`) w/ Z-layer-safe compliant split-collet snap-barbs on `±X`!
    # Locks `07A` permanently into `09_Meridian_Cradle` so `07A` hangs suspended from `02B`'s thrust collar & can NEVER fall out!
    m_post = extrude_shapely(rounded_square_poly(8.00, fillet_r=1.2), 10.65, chamfer_bot=0.40)
    # `±X` flexing snap-barbs (`X = ±4.48 mm`, `Y = ±2.65 mm` -> corner R=5.20 << 5.38 Hood bore!, `0.79%` Z-strain, `0%` overhang!)
    barb_xz = [
        (-3.65, 0.00), (+3.65, 0.00),
        (+4.48, 0.85), (+4.48, 2.35), (+3.95, 2.88),
        (-3.95, 2.88), (-4.48, 2.35), (-4.48, 0.85),
    ]
    m_barbs = _rot_x(shapely_to_cross_section(Polygon(barb_xz)).extrude(5.30), 90.0).translate([0.0, +2.65, 0.0])
    # Smooth 47-deg cone (`Z = 17.4 .. 24.3`, `R = 5.0 -> 12.6`) -> ZERO supports, 0.38 mm bore clearance, shoulder stays cleanly below `tur_collar`!
    m_spindle = revolve_profile_z([
        (0.0, 10.15), (4.20, 10.15), (5.00, 10.65), (5.00, 17.4),
        (12.60, z_bev + 0.5), (0.0, z_bev + 0.5),
    ], n_theta=64, name="orr_sp")
    m_bev = build_miter_bevel_gear_45(BEVEL_Z, BEVEL_R_OUT, BEVEL_FACE_W, BEVEL_BACK_H, bore_poly=None, phase_deg=180.0 / BEVEL_Z).translate([0.0, 0.0, z_bev])
    # Deep `14.0 mm` vertical split-collet slot w/ `45-deg` peaked roof (`L = 12.4 mm`, `2.10 mm` wide -> `0.69%` Z-layer strain << `1.25%`, `0%` overhang!)
    slot_xz = [(-1.05, -0.5), (+1.05, -0.5), (+1.05, 13.40), (0.0, 14.50), (-1.05, 13.40)]
    m_slot = _rot_x(shapely_to_cross_section(Polygon(slot_xz)).extrude(14.0), 90.0).translate([0.0, +7.0, 0.0])
    return (m_post + m_barbs + m_spindle + m_bev) - m_slot


# ==============================================================================
# 2. REAL VICTORIAN STEAMPUNK S-CURVE HAND-CRANK & CHUNKY TURNED GRIP (`11A/B`)
# ==============================================================================
def build_part11_victorian_hand_crank_and_grip() -> tuple[mf.Manifold, mf.Manifold]:
    """
    `11A_Gold_Victorian_SCurve_HandCrank` & `11B_Gold_Turned_Crank_Grip`:
      - Sculpted S-curved cast-brass Victorian arm (`R_throw = 22.0 mm`, molded raised border rib, riveted hub!)
      - Beefy `Ø12.4 mm` (`R=6.20`) smooth round left-wall bearing neck + `16 mm` rounded-square (`7.85 mm`)
        drive tang with a **compliant PLA Tough split-collet snap-click barb** that locks solidly inside `Part 05`!
      - Chunky `Ø15.2 x 32.0 mm` Victorian turned free-spinning brass grip on a thick `Ø8.0 mm` split-collet pin!
    """
    # S-curve centerline from `(0, 0)` to `(0, 22.0)` with graceful `+X` / `-X` Victorian S-inflection (`±3.8 mm`)
    ts = np.linspace(0.0, 1.0, 25)
    s_pts = [(3.8 * math.sin(2.0 * math.pi * t), 22.0 * t) for t in ts]
    arm_core = LineString(s_pts).buffer(5.2, cap_style=1, join_style=1)
    hub_0 = Point(0.0, 0.0).buffer(9.8, quad_segs=48)
    hub_1 = Point(0.0, 22.0).buffer(7.6, quad_segs=48)
    arm_2d = unary_union([arm_core, hub_0, hub_1])
    # Sculpted molded top frame ridge along S-curve!
    rib_2d = unary_union([LineString(s_pts).buffer(2.6, cap_style=1, join_style=1), Point(0, 0).buffer(6.4, quad_segs=36), Point(0, 22.0).buffer(4.8, quad_segs=36)])

    # Build arm at `Z = 0 .. 8.2 mm`, bearing neck + drive tang extending in `-Z` -> Wait: print with Drive Tang UP!
    # Check orientation: if Arm sits at `Z = 0 .. 8.2 mm`, handle post rises UP (`+Z = 8.2 .. 42.0`),
    # AND drive tang goes `-Z` -> CANNOT go below `Z = 0`!
    # SOLUTION: Print Arm with **Drive Tang (`+Z`) on ONE side, and the Handle Grip Pivot Bolt (`11C`) snaps/bolts from the front**?
    # EVEN CLEANER (`0` supports, 2 parts!):
    #   - **`11A_Victorian_SCurve_Crank`**: Flat face on `Z = 0` (`Z = 0..8.0`), **Bearing Neck + Split-Collet Drive Tang**
    #     rises straight UP (`Z = 8.0 .. 34.0 mm`), and at `(0, 22.0)` is a keyed `Ø8.2 mm` hole!
    #   - **`11B_Turned_Handle_Grip`** (`Ø15.2 x 32 mm`) spins freely on **`11C_Captive_Handle_Pin`** (chunky brass mushroom bolt
    #     that passes straight through `11B` and split-collet CLICKS permanently into the `(0, 22.0)` socket of `11A`!)
    #   - **CHECK THAT:** ZERO supports on ALL THREE crank parts, massive bed adhesion (`Z0 > 450 mm²`), thick `Ø8 mm` pivot pin!
    arm_hole = Point(0.0, 22.0).buffer(4.25, quad_segs=36)
    m_arm = extrude_shapely(arm_2d.difference(arm_hole), 8.00, chamfer_bot=0.65, chamfer_top=0.65)
    # Recessed gothic panel groove carved into the flat outer face (`Z = 0..0.9 mm`, zero overhang, zero interference on inner Z=8.0 face!)
    m_rib_groove = extrude_shapely(rib_2d.difference(Point(0, 0).buffer(5.6, quad_segs=36)).difference(Point(0, 22.0).buffer(5.0, quad_segs=36)), 0.90).translate([0.0, 0.0, -0.10])
    # Recessed inner counterbore pocket (`R = 5.10 mm`, `Z = 4.9..8.4 mm`) at `(0, 22.0)` so `11C`'s split-collet barb clicks flush INSIDE `11A` (+1.0 mm clear of Boiler Wall)!
    m_hub_cbore = revolve_profile_z([(0, 4.9), (4.25, 4.9), (5.10, 5.4), (5.10, 8.4), (0, 8.4)], n_theta=48, name="hcb").translate([0.0, 22.0, 0.0])

    # Integral `Ø12.4 mm` (`R=6.20`) smooth round left-wall bearing neck (`Z = 8.0 .. 15.8` -> `X = -117.4 .. -109.6`, `+0.6 mm` clear of Part 05!)
    m_neck = revolve_profile_z([(0, 7.6), (6.20, 7.6), (6.20, 15.2), (5.30, 15.9), (0, 15.9)], n_theta=64, name="crk_neck")
    m_tang = extrude_shapely(rounded_square_poly(7.86, fillet_r=1.15), 17.40, chamfer_top=0.60).translate([0.0, 0.0, 15.40])
    # Z-layer-safe compliant split-collet barb (`L = 15.0 mm` flex arms, `2.2 mm` slot, `0.24 mm` per-side barb -> `0.51%` strain << `1.25%`!)
    m_barb = revolve_profile_z([(0, 28.2), (3.85, 28.2), (4.34, 29.4), (4.34, 30.8), (3.65, 32.1), (0, 32.1)], n_theta=48, name="tbarb")
    tang_slot = mf.Manifold.cube([2.20, 12.0, 16.50], False).translate([-1.10, -6.0, 17.2])
    m_crank = (m_arm - m_rib_groove - m_hub_cbore) + m_neck + ((m_tang + m_barb) - tang_slot)

    # Chunky Turned Victorian Handle Grip (`Ø15.7 mm x 30.0 mm`, contoured wine-barrel profile w/ brass end rings!)
    grip_prof = [
        (4.35, 0.0), (6.20, 0.0), (6.80, 0.8), (6.80, 3.0), (5.90, 4.2),
        (7.70, 11.0), (7.85, 16.5), (7.45, 22.5), (6.10, 26.5),
        (7.10, 27.6), (7.10, 29.4), (6.40, 30.0), (4.35, 30.0),
    ]
    m_grip = revolve_profile_z(grip_prof, n_theta=64, name="turn_grip")

    # Heavy Captive Brass Handle Pivot Bolt (`11C`, `L = 14.5 mm` flex arms, `2.1 mm` slot, `0.24 mm` barb -> `0.49%` Z-layer strain!)
    pin_prof = [
        (0.0, 0.0), (6.40, 0.0), (7.00, 0.6), (7.00, 2.8), (3.92, 3.3),
        (3.92, 39.0), (4.49, 39.7), (4.49, 40.7), (3.65, 41.6), (0.0, 41.6),
    ]
    m_hpin = revolve_profile_z(pin_prof, n_theta=48, name="hpin") - mf.Manifold.cube([2.20, 12.0, 15.5], False).translate([-1.10, -6.0, 26.8])
    return m_crank, m_grip, m_hpin


# ==============================================================================
# 3. STEAMPUNK GEARED + BRAIDED-CABLE SIDE-PINNED 4-RING ATOM GLOBE & MERIDIAN CRADLE!
# ==============================================================================
def build_part08_steampunk_geared_sidepin_atom() -> tuple[list[mf.Manifold], mf.Manifold]:
    """
    Upgrades the proven `0.38 mm` Bambu PLA Tough 4-Ring PIP Atom Armillary Gyro with:
      1. 32 crisp chamfered watchmaker gear teeth around the outer ring perimeter!
      2. Raised braided/beaded brass astrolabe border rim on top & bottom!
      3. TWO external equatorial brass side trunnion pins (`+X` & `-X`, `Ø5.2 mm` with sculpted Victorian
         spherical end beads!) so it rests WIDE OPEN in the Pierced Meridian Cradle AND lifts out to fidget!
    """
    rings_raw, _ = v2_mod.build_part05_pip_4ring_atom_gyro()
    r0 = rings_raw[0]  # Outer ring (`R_out = 29.0`, `Z = 0 .. 13.6 mm`, center `Z = 6.8 mm`)

    # 1. Add 32 crisp 45-deg-beveled steampunk gear teeth around the outer ring (`R_inner = 27.2 > 26.5` -> preserves exact 0.380 mm Ring 1<->2 gap!)
    gear_outer_2d = build_involute_spur_2d(32, module=1.85, addendum_factor=0.72, dedendum_factor=0.75, flank_inset=0.06)
    gear_ring_2d = gear_outer_2d.difference(Point(0, 0).buffer(27.2, quad_segs=64))
    m_teeth = extrude_shapely(gear_ring_2d, 11.10, chamfer_bot=1.55, chamfer_top=1.55).translate([0.0, 0.0, 1.25])

    # 2. Raised astrolabe knurled/beaded cable rim along top & bottom edges (`32` decorative cable beads around `R = 27.7`!)
    beads = [
        mf.Manifold.sphere(1.25, 14).scale([1.0, 1.0, 0.72]).translate([27.7 * math.cos(math.radians(k * 11.25)), 27.7 * math.sin(math.radians(k * 11.25)), zb])
        for k in range(32) for zb in (1.35, 12.25)
    ]

    # 3. TWO external equatorial brass side trunnion pins (`±X` at `Y = 0, Z = 6.80 mm`!):
    # Pin journal `R = 2.60 mm` (`X = 30.8 .. 38.0`), spherical Victorian end-bead `R = 3.55 mm` at `X = 38.8 .. 40.0` (`+0.9 mm` axial play!)
    pin_rz = [(0.0, 27.2), (3.85, 27.2), (3.85, 30.2), (2.60, 30.8), (2.60, 38.0), (3.55, 38.8), (3.55, 40.0), (2.20, 41.0), (0.0, 41.0)]
    m_pin_pos = _rot_y(revolve_profile_z(pin_rz, n_theta=40, name="apin_p"), +90.0).translate([0.0, 0.0, 6.80])
    m_pin_neg = _rot_y(revolve_profile_z(pin_rz, n_theta=40, name="apin_n"), -90.0).translate([0.0, 0.0, 6.80])

    r0_steampunk = cp.batch_add([r0, m_teeth, m_pin_pos, m_pin_neg, *beads])
    rings_v4 = [r0_steampunk, rings_raw[1], rings_raw[2], rings_raw[3]]

    # 4. Continuous Contoured Breakaway Cradle Fin under ONLY the two external side pins (`enable_support = 0` on `08` ->
    #    ZERO slicer supports ever enter the 4 inner `0.38 mm` PIP rings, AND ZERO unsupported pin span! Snaps off cleanly in 1 twist!)
    breakaway_fins: list[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        # Contoured XZ cradle rail hugging the exact underside of pin journal (`Z=4.20`) + spherical end-bead (`Z=3.25`)!
        # Wide `3.8 mm` flat bed foot (`Z = 0..1.0`) tapering smoothly to a crisp `0.55 mm` single-perimeter snap-edge!
        pad = mf.Manifold.cube([9.6, 3.8, 1.0], False).translate([sx * 35.8 - 4.8, -1.9, 0.0])
        rail_xz = [
            (sx * 31.0, 0.6), (sx * 40.6, 0.6),
            (sx * 40.6, 3.65), (sx * 39.8, 3.45), (sx * 38.6, 3.45), (sx * 37.8, 4.38),
            (sx * 31.0, 4.38),
        ]
        if sx < 0:
            rail_xz = list(reversed(rail_xz))
        # Taper thin wall from `1.20 mm` at base up to `0.44 mm` crisp snap-edge w/ 2 V-relief notches for effortless bare-finger snap-off!
        rail_base = _rot_x(shapely_to_cross_section(Polygon(rail_xz)).extrude(1.20), 90.0).translate([0.0, +0.60, 0.0])
        rail_tip = _rot_x(shapely_to_cross_section(Polygon(rail_xz)).extrude(0.44), 90.0).translate([0.0, +0.22, 0.0])
        rail_base_clipped = rail_base ^ mf.Manifold.cube([100.0, 20.0, 2.70], False).translate([-50.0, -10.0, 0.0])
        # Cut 2 narrow `1.4 mm` V-notches between the 3 contact nibs (`±32.4, ±35.8, ±39.3`) -> `< 0.70 mm` overhang AND instant clean snap-off!
        notch_cuts = [
            mf.Manifold.cube([1.4, 4.0, 1.8], False).translate([sx * 34.1 - 0.7, -2.0, 2.75]),
            mf.Manifold.cube([1.4, 4.0, 1.8], False).translate([sx * 37.5 - 0.7, -2.0, 2.75]),
        ]
        breakaway_fins.extend([pad, rail_base_clipped, rail_tip - cp.batch_add(notch_cuts)])
    m_gyro_print = cp.batch_add([r0_steampunk + cp.batch_add(breakaway_fins), rings_raw[1], rings_raw[2], rings_raw[3]])
    return rings_v4, m_gyro_print


def build_part09_steampunk_meridian_cradle() -> mf.Manifold:
    """
    `09_Gold_Steampunk_Meridian_Cradle`:
      - Ornate pierced Victorian astronomical meridian yoke rising from a lathed astrolabe base collar!
      - Locks solidly onto `Part 07A`'s visible `8.0 x 8.0 mm` keyed post sticking out of the Left Tower!
      - Two open-top U-saddle pillow-block yokes at `X = ±33.8 mm, Z = 54.0 mm` cradle the Geared Atom
        Globe's external side pins wide-open in mid-air (`R_saddle = 2.98 mm` for `R_pin = 2.60 mm` -> `0.38 mm` spin)!
    """
    z_atom_c = 54.00  # Atom center Z in cradle local coords -> `Z_assy = 83.8 + 54.0 = 137.8 mm`!
    # 1. Precision-lathed stepped Victorian astrolabe pedestal collar (`Z = 0 .. 18.0 mm`)
    ped_prof = [
        (0.0, 0.0), (13.6, 0.0), (14.4, 0.8), (14.4, 4.2), (12.8, 5.2), (12.8, 12.2),
        (14.0, 13.4), (14.0, 15.8), (11.2, 18.0), (0.0, 18.0),
    ]
    m_ped = revolve_profile_z(ped_prof, n_theta=64, name="mer_ped")
    # 8 brass collar rivets around pedestal band (`Z = 8.7`)
    ped_rivs = [mf.Manifold.sphere(1.30, 12).translate([12.8 * math.cos(math.radians(k * 45)), 12.8 * math.sin(math.radians(k * 45)), 8.7]) for k in range(8)]

    # 2. Pierced Openwork Victorian Meridian Lyre Arch (`R_outer = 37.3`, `R_inner = 32.0`, centered at `(0, z_atom_c)`)!
    angs = np.linspace(-180.0, 0.0, 73)  # Sweeps smoothly under the Atom from `-X` (`-180 deg`) to `+X` (`0 deg`)!
    outer_arc = [(37.3 * math.cos(math.radians(a)), z_atom_c + 37.3 * math.sin(math.radians(a))) for a in angs]
    inner_arc = [(32.2 * math.cos(math.radians(a)), z_atom_c + 32.2 * math.sin(math.radians(a))) for a in reversed(angs)]
    # Add sculpted Gothic stem neck connecting pedestal `(±11.0, 15.5)` seamlessly into bottom of meridian arch `(±14.0, 22.0)`!
    stem_poly = Polygon([(-10.8, 13.0), (+10.8, 13.0), (+13.5, 22.0), (-13.5, 22.0)])
    # Add two proud Pillow-Block U-Saddle Ears (`X = ±31.7 .. ±37.2`, cleanly straddling `R=2.60` pin `30.8..38.0`!)
    ears = []
    for sx in (-1.0, +1.0):
        xc = sx * 34.45
        ear_box = rounded_rect_poly(5.5, 11.2, r=1.5, cx=xc, cy=z_atom_c - 0.8)
        ears.append(ear_box)
    yoke_2d = unary_union([Polygon(outer_arc + inner_arc), stem_poly, *ears])
    # Carve decorative teardrop openwork piercing cutouts along lower shoulders + center Victorian diamond!
    cut_holes = [
        Point(0.0, 19.5).buffer(3.2, quad_segs=24),
        Point(-25.8, z_atom_c - 24.5).buffer(2.2, quad_segs=20),
        Point(+25.8, z_atom_c - 24.5).buffer(2.2, quad_segs=20),
    ]
    yoke_2d = yoke_2d.difference(unary_union(cut_holes))
    m_yoke = _rot_x(extrude_shapely(yoke_2d, 10.60, chamfer_bot=0.90, chamfer_top=0.90), 90.0).translate([0.0, +5.30, 0.0])

    # Carve open-top U-saddle pillow-block grooves (`R = 2.98 mm` around `Y = 0, Z = z_atom_c`, open upward `+Z`!)
    u_yz = unary_union([
        Point(0.0, z_atom_c).buffer(2.98, quad_segs=36),
        Polygon([(-2.98, z_atom_c), (+2.98, z_atom_c), (+3.65, z_atom_c + 8.0), (-3.65, z_atom_c + 8.0)]),
    ])
    m_u_cut = _rot_z(_rot_x(shapely_to_cross_section(u_yz).extrude(90.0), 90.0), 90.0)
    bb_u = m_u_cut.bounding_box()
    m_u_cut = m_u_cut.translate([-0.5 * (bb_u[0] + bb_u[3]), 0.0, 0.0])

    # Add decorative brass rivets embedded cleanly into solid front & back faces of meridian arch (`isl = 1`!)
    arch_rivs = []
    for a_deg in (-156, -118, -62, -24):
        rx = 34.7 * math.cos(math.radians(a_deg))
        rz = z_atom_c + 34.7 * math.sin(math.radians(a_deg))
        for sy in (-4.45, +4.45):
            arch_rivs.append(mf.Manifold.sphere(1.25, 10).scale([1.0, 0.70, 1.0]).translate([rx, sy, rz]))

    # Deep keyed bottom socket (`8.36 x 8.36 mm`) + internal `45-deg` captive snap-lock pocket (`Z = 7.05 .. 10.60 mm`, `X = ±4.85 mm`)!
    # Locks `07A`'s split-collet post (`±4.48 mm` barb @ `Z_09 = 7.49 .. 8.99 mm`) permanently captive (`~0.25 mm` catch, `>= 4.5 mm^3` pull-out bite!)
    m_sock = extrude_shapely(rounded_square_poly(8.36, fillet_r=1.2), 10.80).translate([0.0, 0.0, -0.30])
    pock_xz = [
        (-4.18, 7.05), (+4.18, 7.05),
        (+4.85, 7.62), (+4.85, 10.60), (0.0, 15.45),
        (-4.85, 10.60), (-4.85, 7.62),
    ]
    m_click_pock = _rot_x(shapely_to_cross_section(Polygon(pock_xz)).extrude(8.36), 90.0).translate([0.0, +4.18, 0.0])
    m_sroof = revolve_profile_z([(0, 10.4), (4.85, 10.4), (0, 15.25)], n_theta=32, name="msrf")
    return cp.batch_add([m_ped, m_yoke, *ped_rivs, *arch_rivs]) - (m_u_cut + m_sock + m_click_pock + m_sroof)


# ==============================================================================
# 4. MODULAR BAYONET #5 TESLA CELLULAR LAB PEN CUP (`10A` + `10B` + `10C`)!
# ==============================================================================
def _hex_poly(apothem: float, cx: float = 0.0, cy: float = 0.0, rot_deg: float = 0.0) -> Polygon:
    """Regular hexagon with FLAT FRONT/BACK faces (`normals at ±90 deg`, corners at `0, ±60, ±120, 180 deg`)."""
    r_c = apothem / math.cos(math.radians(30.0))
    pts = [
        (cx + r_c * math.cos(math.radians(rot_deg + k * 60.0)), cy + r_c * math.sin(math.radians(rot_deg + k * 60.0)))
        for k in range(6)
    ]
    return Polygon(pts)


def _enforce_steep_roof_on_cell(poly: Polygon, min_slope: float = 1.15) -> Polygon:
    """
    Convex roof-cap INTERSECTION strictly inside the shrunk Voronoi cell (`poly`):
    Guarantees every upper-facing cutout edge has slope >= atan(min_slope) (~49 deg+)
    while NEVER expanding into neighboring brass ribs -> mathematically ZERO mid-air floats!
    """
    if poly.is_empty or poly.area < 1.2:
        return poly
    minx, miny, maxx, maxy = poly.bounds
    coords = list(poly.exterior.coords)
    # Pick highest point (or midpoint of top flat chord) as the Gothic/benzene apex `(u_top, v_top)`
    top_pts = [c for c in coords if c[1] >= maxy - 0.15]
    u_top = float(np.mean([c[0] for c in top_pts])) if top_pts else 0.5 * (minx + maxx)
    v_top = float(maxy)
    span = max(maxx - minx, maxy - miny) + 20.0
    y_bot = min(miny - 20.0, v_top - min_slope * span - 5.0)
    # Convex downward wedge `v <= v_top - min_slope * |u - u_top|`
    wedge = Polygon([
        (u_top, v_top),
        (u_top + span, v_top - min_slope * span),
        (u_top + span, y_bot),
        (u_top - span, y_bot),
        (u_top - span, v_top - min_slope * span),
    ])
    res = poly.intersection(wedge).buffer(0)
    if res.is_empty:
        return Polygon()
    best = _largest_polygon(res)
    return best if best.area >= 2.8 else Polygon()


def _build_cellular_voronoi_panel_2d(win_w: float, v0: float, v1: float, rib_half_w: float = 0.90) -> list[Polygon]:
    """
    Deterministic organic biological/benzene Voronoi cellular cutouts for one flat hex wall of `10A`!
    Produces ~17 pierced cells per wall with `>= 1.80 mm` brass struts & `>= 47 deg` peaked cell tops (`0` floats!).
    """
    rng = np.random.default_rng(22905)
    seeds: list[tuple[float, float]] = []
    # Staggered vertical benzene grid (`3` columns x `7` rows, stretched vertically for naturally steep roofs)
    u_pitch = 7.40
    v_pitch = 8.40
    for row in range(-2, 11):
        vc = v0 + 1.5 + row * v_pitch
        u_shift = 0.5 * u_pitch if (row % 2 == 1) else 0.0
        for col in range(-3, 4):
            uc = col * u_pitch + u_shift
            # Organic jitter bounded so cell struts stay chunky & balanced
            du = float(rng.uniform(-1.35, +1.35))
            dv = float(rng.uniform(-1.10, +1.10))
            seeds.append((uc + du, vc + dv))

    pts = np.asarray(seeds, dtype=np.float64)
    # Stretch Y mildly during Voronoi tessellation -> naturally taller, steeper cellular polygons!
    pts_scaled = np.column_stack([pts[:, 0], pts[:, 1] * 0.84])
    vor = Voronoi(pts_scaled)

    # Outer clip window with pointed 50-deg top gable so even top-row cells have zero flat bridge overhang!
    hw = 0.5 * win_w
    gable_h = 3.20
    clip_win = Polygon([
        (-hw, v0), (+hw, v0),
        (+hw, v1 - gable_h), (+hw - gable_h, v1),
        (-hw + gable_h, v1), (-hw, v1 - gable_h),
    ])

    holes: list[Polygon] = []
    for reg_idx in vor.point_region:
        reg = vor.regions[reg_idx]
        if not reg or -1 in reg:
            continue
        verts = [(float(vor.vertices[vi][0]), float(vor.vertices[vi][1] / 0.84)) for vi in reg]
        if len(verts) < 3:
            continue
        p = Polygon(verts).buffer(0)
        if p.is_empty:
            continue
        p_clip = p.intersection(clip_win)
        if p_clip.is_empty:
            continue
        # Shrink inward by `rib_half_w` to leave solid `>= 1.8 mm` brass ribs, then round inner corners!
        p_in = p_clip.buffer(-rib_half_w, join_style=2)
        if p_in.is_empty:
            continue
        # Round corners subtly (`0.42 mm`) then enforce steep `>= 48 deg` upper roofs!
        p_rnd = p_in.buffer(-0.42, join_style=1, quad_segs=6).buffer(+0.42, join_style=1, quad_segs=6)
        if p_rnd.is_empty:
            continue
        sub_polys = [p_rnd] if isinstance(p_rnd, Polygon) else [g for g in getattr(p_rnd, "geoms", []) if isinstance(g, Polygon)]
        for sp_poly in sub_polys:
            if sp_poly.area < 3.2:
                continue
            sp_steep = _enforce_steep_roof_on_cell(sp_poly, min_slope=1.10)
            # Re-clip cleanly inside window ceiling (keeping >= 1.6 mm top brass rail below `v1`)
            sp_steep = sp_steep.intersection(clip_win.buffer(-0.20))
            if not sp_steep.is_empty and sp_steep.area >= 3.0:
                holes.append(_largest_polygon(sp_steep))
    return holes


def _bayonet_lug_sector(r_in: float, r_out: float, ang_center_deg: float, ang_width_deg: float, n_arc: int = 16) -> Polygon:
    a0 = math.radians(ang_center_deg - 0.5 * ang_width_deg)
    a1 = math.radians(ang_center_deg + 0.5 * ang_width_deg)
    angs = np.linspace(a0, a1, n_arc)
    outer = [(r_out * math.cos(a), r_out * math.sin(a)) for a in angs]
    inner = [(r_in * math.cos(a), r_in * math.sin(a)) for a in reversed(angs)]
    return Polygon(outer + inner)


# Indexed 3-Lug Quarter-Turn Bayonet Twist-Lock Specs (`Lug #1` wider = dead-front index key!)
CUP_BAYONET_LUGS = [(0.0, 38.0), (120.0, 26.0), (240.0, 26.0)]
CUP_BAYONET_TWIST_DEG = 42.0  # Drop cup on rotated +42 deg CCW, twist 42 deg CW (righty-tighty!) to lock dead-front!


def build_part10c_cup_bayonet_hub() -> mf.Manifold:
    """
    `10C_Navy_Cup_Bayonet_Hub` — Captive Modular Quarter-Turn Bayonet Turret (`sup=0`, `0.0%` overhang!):
      - Trapped permanently between `01_Boiler_Chassis` (`Z=40.0`) and `02A_Clamshell_Deck` (`Z=40.06..48.50`)!
      - Hexagonal lower anti-rotation flange (`Z_print = 0..4.05`, smooth `45-deg` taper) locks rotationally in `02A`!
      - 3 asymmetric `45-deg`-flared bayonet lugs (`Z_print = 11.4..15.3`, `0%` overhang) lock `10A`
        (and any future Teacher Subject Cylinder!) dead-front with a crisp 35-deg twist!
    """
    # `Z_print = 0.00` seats at `Z_assy = 40.15 mm` (`+0.15 mm` clear above `01` solid deck!)
    # Smooth lofted Hex lower flange (`apothem = 18.60 mm` at Z=0..1.35 -> `15.90 mm` at Z=4.05) -> ZERO tangent seams!
    def _hex_ring_xy(ap: float, zv: float) -> np.ndarray:
        rc = ap / math.cos(math.radians(30.0))
        pts = [(rc * math.cos(math.radians(k * 60.0)), rc * math.sin(math.radians(k * 60.0)), zv) for k in range(6)]
        # Subdivide each hex edge into 4 segments (24 pts) for crisp watertight lofting
        out = []
        for i in range(6):
            p0, p1 = pts[i], pts[(i + 1) % 6]
            for j in range(4):
                t = j / 4.0
                out.append((p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1]), zv))
        return np.asarray(out, dtype=np.float64)

    m_hex = cp.build_lofted_solid([
        _hex_ring_xy(18.70, 0.00),
        _hex_ring_xy(19.05, 0.35),
        _hex_ring_xy(19.05, 1.35),
        _hex_ring_xy(16.35, 4.05),
    ], cap_ends=True, name="hub_hex_flange")

    # Smooth cylindrical neck (`R=18.55` inside `02A`'s `R=19.10` bore, tapering to `R=15.40` turret stem by `Z_assy=48.55`!)
    m_body = revolve_profile_z([
        (0.0, 0.0), (18.20, 0.0), (18.55, 0.35),
        (18.55, 7.90), (15.40, 8.40),
        (15.40, 14.75), (14.80, 15.30), (0.0, 15.30),
    ], n_theta=72, name="cup_hub_body")

    # 3 Indexed `45-deg`-flared bayonet lugs (`R = 15.40 -> 18.45 mm`, strictly `< 19.10 mm` `02A` bore so `02A` drops straight over!)
    lugs: list[mf.Manifold] = []
    n_arc = 16
    for li, (ang_c, ang_w) in enumerate(CUP_BAYONET_LUGS):
        a0 = math.radians(ang_c - 0.5 * ang_w)
        a1 = math.radians(ang_c + 0.5 * ang_w)

        def _lug_ring(r_out: float, zv: float, shrink_ang: float = 0.0) -> np.ndarray:
            aa = np.linspace(a0 + shrink_ang, a1 - shrink_ang, n_arc)
            pts = [(r_out * math.cos(a), r_out * math.sin(a), zv) for a in aa]
            pts += [(13.80 * math.cos(a), 13.80 * math.sin(a), zv) for a in reversed(aa)]
            return np.asarray(pts, dtype=np.float64)

        lugs.append(cp.build_lofted_solid([
            _lug_ring(15.20, 11.20),
            _lug_ring(18.45, 14.45),
            _lug_ring(18.45, 14.95),
            _lug_ring(18.05, 15.30, shrink_ang=0.02),
        ], cap_ends=True, name=f"bay_lug_{li}"))

    return cp.batch_add([m_hex, m_body, *lugs])


def build_part10_tesla_cellular_lab_cup() -> tuple[mf.Manifold, mf.Manifold]:
    """
    `10A_Gold_Tesla_Cellular_Lab_Cage` & `10B_Navy_Hex_Inner_Pen_Cup` (`v5.1` Dramatic Outboard Tesla Coils!):
      - `10A` (`H = 88.0 mm`, `R_max = 33.85 mm` -> clears ALL bolts & Sign through full 360-deg bayonet twist!):
        * Slimmer hexagonal cellular core (`a_wall = 22.90`, corner `26.44 mm`) so all 6 outboard vertical ribbed
          Tesla ceramic-insulator coils (`R_ins = 31.00`, `R_fin = 2.85`, `13` deep-cut biconical `45-deg` fins!)
          stand proudly outboard with **`3.65 mm` of open daylight** behind every coil tube and **`2.35 mm` of
          clear air** behind every cooling disc — connected by bold `48-deg` swept brass pipe elbows & union collars!
        * Wide-open pierced organic cellular/Voronoi brass windows (`20.6 x 58.0 mm`, sleek `1.60 mm` struts,
          `49-deg+` convex roof caps -> `0` mid-air floats, `sup = 0`!) revealing rich Midnight Navy behind every cell!
        * Single sleek beveled hexagonal brass crown rim (`a = 25.80`, tucked INSIDE the outboard Tesla coils!)
          hiding `10B`'s top rim `3.60 mm` invisibly beneath it!
      - `10B` (`H = 74.6 mm`, smooth corner-filleted Midnight Navy hex liner):
        * Drops into `10A` (`0.48 mm` slip), seats on `10A`'s `45-deg` hex shelf at `Z_local = 9.80 mm`!
    """
    a_in = 20.60      # Inner smooth hexagonal cavity apothem (`corner R = 23.79`)
    a_wall = 22.90    # Slimmer outer cellular wall apothem (`2.30 mm` brass lattice wall, `corner R = 26.44`)

    def _hex_loft_ring(ap: float, zv: float) -> np.ndarray:
        rc = ap / math.cos(math.radians(30.0))
        pts = [(rc * math.cos(math.radians(k * 60.0)), rc * math.sin(math.radians(k * 60.0)), zv) for k in range(6)]
        out = []
        for i in range(6):
            p0, p1 = pts[i], pts[(i + 1) % 6]
            for j in range(4):
                t = j / 4.0
                out.append((p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1]), zv))
        return np.asarray(out, dtype=np.float64)

    # --- 1. Gear-Toothed Hexagonal Base Pedestal (`Z = 0.0 .. 14.4 mm`, `R_gear = 30.2 mm` < outboard coils `33.85 mm`!) ---
    gear_base_2d = build_involute_spur_2d(36, module=1.60, addendum_factor=0.68, dedendum_factor=0.78, flank_inset=0.04)
    m_gear_skirt = extrude_shapely(gear_base_2d, 4.60, chamfer_bot=0.50, chamfer_top=0.55)
    m_ped_loft = cp.build_lofted_solid([
        _hex_loft_ring(25.20, 3.80),
        _hex_loft_ring(25.60, 4.20),
        _hex_loft_ring(25.60, 7.60),
        _hex_loft_ring(24.20, 9.00),
        _hex_loft_ring(24.20, 10.60),
        _hex_loft_ring(25.50, 11.90),
        _hex_loft_ring(25.50, 13.80),
        _hex_loft_ring(a_wall, 14.80),
    ], cap_ends=True, name="cup_ped_loft")

    # --- 2. Six Slim Hexagonal Walls (`Z = 13.0 .. 74.5 mm`) + Single Sleek Beveled Hex Crown (`a = 25.80 < coils!`) ---
    m_hex_solid = cp.build_lofted_solid([
        _hex_loft_ring(a_wall, 13.00),
        _hex_loft_ring(a_wall, 74.50),
        _hex_loft_ring(25.80, 77.40),
        _hex_loft_ring(25.80, 80.70),
        _hex_loft_ring(25.05, 81.45),
        _hex_loft_ring(25.05, 82.45),
        _hex_loft_ring(25.80, 83.20),
        _hex_loft_ring(25.80, 87.05),
        _hex_loft_ring(24.85, 88.00),
    ], cap_ends=True, name="cup_hex_body")

    # Wider, sleeker organic Voronoi cellular windows (`20.6 x 58.0 mm`, `1.60 mm` brass struts, `49-deg+` roofs -> `0` floats!)
    cell_holes = _build_cellular_voronoi_panel_2d(win_w=20.60, v0=15.20, v1=73.20, rib_half_w=0.80)
    cell_cut_2d = unary_union(cell_holes)
    m_panel_cut_front = _rot_x(shapely_to_cross_section(cell_cut_2d).extrude(10.0), 90.0).translate([0.0, -(a_in - 2.0), 0.0])
    all_panel_cuts = [_rot_z(m_panel_cut_front, k * 60.0) for k in range(6)]

    # Thin crisp architectural window trim stiles flanking each open cellular bay (never encroaching on the outboard coil gap!)
    frame_bars: list[mf.Manifold] = []
    for k in range(6):
        ang = k * 60.0
        for su in (-11.1, +11.1):
            bar = mf.Manifold.cube([1.15, 0.90, 60.5], False).translate([su - 0.575, -a_wall - 0.35, 14.2])
            frame_bars.append(_rot_z(bar, ang))

    # --- 3. SIX DRAMATIC FREE-STANDING OUTBOARD TESLA CERAMIC-INSULATOR COIL BUTTRESSES (`3.65 mm` OPEN DAYLIGHT GAP!) ---
    # Coil centerline at `R_ins = 31.00 mm`, chunky `R_fin = 2.85 mm` biconical discs -> `R_max = 33.85 mm < 34.42 mm`!
    # Clear air behind coil core (`29.45 - 26.44 = +3.01 mm` past sharp corner, `+3.65 mm` past bevel!) & behind discs (`+1.71 mm`!)
    r_ins = 31.00
    r_core = 1.55
    r_fin = 2.85
    # 13 chunky deep-cut biconical `45-deg` ceramic insulator discs (`Z = 19.6 .. 68.8 mm`, `4.10 mm` pitch) + top/bottom union collars!
    ins_rz: list[tuple[float, float]] = [
        (0.0, 16.40), (r_core, 16.40),
        # Lower brass pipe-union collar nut (`Z = 16.6 .. 18.2`)
        (r_core, 16.60), (2.40, 17.25), (2.40, 17.85), (r_core, 18.40),
    ]
    for fi in range(13):
        zf = 19.80 + fi * 4.05  # 19.80 .. 68.40 mm (13 dramatic deep-shadow ceramic discs!)
        ins_rz.extend([
            (r_core, zf - 1.60),
            (r_fin, zf - 0.25),
            (r_fin, zf + 0.25),
            (r_core, zf + 1.60),
        ])
    ins_rz.extend([
        # Upper brass pipe-union collar nut (`Z = 69.8 .. 71.4`)
        (r_core, 69.90), (2.40, 70.50), (2.40, 71.10), (r_core, 71.65),
        (r_core, 72.10), (0.0, 72.10),
    ])
    m_ins_col = revolve_profile_z(ins_rz, n_theta=28, name="tesla_col").translate([r_ins, 0.0, 0.0])

    # Bold Swept `48-deg` Outboard Pipe Elbows connecting Hex Pedestal (`R=24.8, Z=10.2`) -> Coil (`R=31.0, Z=17.0`) & Top (`Z=71.5 -> 78.2`)!
    n_el = 24
    th_el = np.linspace(0.0, 2.0 * math.pi, n_el, endpoint=False)

    def _elbow_ring(rc: float, zc: float, r_tube: float) -> np.ndarray:
        return np.column_stack([rc + r_tube * np.cos(th_el), r_tube * np.sin(th_el), np.full(n_el, zc)])

    low_rings = [
        _elbow_ring(24.60, 10.20, 2.40),
        _elbow_ring(26.10, 11.75, 2.20),
        _elbow_ring(27.80, 13.55, 2.00),
        _elbow_ring(29.50, 15.35, 1.85),
        _elbow_ring(r_ins, 17.00, 1.75),
    ]
    top_rings = [
        _elbow_ring(r_ins, 71.40, 1.75),
        _elbow_ring(29.50, 73.05, 1.85),
        _elbow_ring(27.80, 74.85, 2.00),
        _elbow_ring(26.10, 76.65, 2.20),
        _elbow_ring(24.60, 78.20, 2.40),
    ]
    m_el_low = cp.build_lofted_solid(low_rings, cap_ends=True, name="tel_low")
    m_el_top = cp.build_lofted_solid(top_rings, cap_ends=True, name="tel_top")
    # Sculpted brass bulkhead socket flanges where each elbow enters the pedestal & crown (`0%` overhang!)
    m_fl_low = _rot_y(revolve_profile_z([(0, 0), (2.95, 0), (2.95, 1.2), (2.20, 2.0), (0, 2.0)], n_theta=20, name="fll"), 90.0).translate([25.2, 0.0, 11.8])
    m_fl_top = _rot_y(revolve_profile_z([(0, 0), (2.95, 0), (2.95, 1.2), (2.20, 2.0), (0, 2.0)], n_theta=20, name="flt"), 90.0).translate([25.2, 0.0, 76.6])
    m_one_buttress = m_ins_col + m_el_low + m_el_top + m_fl_low + m_fl_top
    all_buttresses = [_rot_z(m_one_buttress, k * 60.0) for k in range(6)]

    # --- 4. Zero-Overhang Female 3-Lug Quarter-Turn Bayonet Socket (`Z = 0.0 .. 9.8 mm`) + Smooth Hex Cavity (`Z = 7.2..88.0`) ---
    entry_polys = [Point(0, 0).buffer(16.00, quad_segs=64)]
    for ang_c, ang_w in CUP_BAYONET_LUGS:
        entry_polys.append(_bayonet_lug_sector(13.5, 19.20, ang_c - CUP_BAYONET_TWIST_DEG, ang_w + 4.5))
    m_bay_entry = extrude_shapely(unary_union(entry_polys), 6.50).translate([0.0, 0.0, -0.40])

    m_bay_cham = revolve_profile_z([
        (0.0, 2.30), (16.00, 2.30),
        (19.20, 5.50), (19.20, 8.20), (0.0, 8.20),
    ], n_theta=72, name="bay_ch")
    # Smooth lofted `45-deg` Hex Cavity (`18.40 @ 7.20 -> a_in=20.60 @ 9.60 -> 20.60 @ 87.10 -> 21.60 @ 88.20`)!
    m_hex_cav = cp.build_lofted_solid([
        _hex_loft_ring(18.40, 7.20),
        _hex_loft_ring(a_in, 9.60),
        _hex_loft_ring(a_in, 87.10),
        _hex_loft_ring(a_in + 1.00, 88.20),
        _hex_loft_ring(a_in + 1.00, 90.00),
    ], cap_ends=True, name="cup_hex_cav")

    # 3 Hard-Stop Ribs inside bayonet lock chamber (`Z = 2.00..7.35`), embedded cleanly into solid outer wall (`R = 16.10..21.8`)!
    stops: list[mf.Manifold] = []
    for ang_c, ang_w in CUP_BAYONET_LUGS:
        stop_ang = ang_c + 0.5 * ang_w + 5.5
        s_poly = _bayonet_lug_sector(16.10, 21.8, stop_ang, 7.0)
        stops.append(extrude_shapely(s_poly, 5.35, chamfer_top=0.45).translate([0.0, 0.0, 2.00]))

    m_cage_raw = (
        cp.batch_add([m_gear_skirt, m_ped_loft, m_hex_solid, *frame_bars, *all_buttresses])
        - cp.batch_add([*all_panel_cuts, m_bay_entry, m_bay_cham, m_hex_cav])
    )
    m_cage = m_cage_raw + cp.batch_add(stops)
    comps = sorted(m_cage.decompose(), key=lambda c: c.volume(), reverse=True)
    m_cage = comps[0]

    # --- 5. Smooth Corner-Filleted Midnight Navy Hexagonal Inner Pen Cup (`10B`, `H = 74.6 mm`, tucked `3.6 mm` below brass rim!) ---
    # Seats cleanly at `Z_local = 9.80 mm` (`Z_top = 84.40 < 88.00`) with `0.48 mm` radial slip!
    a_cup_out = 20.12
    a_cup_in = 17.90
    h_cup = 74.60
    hex_out_rnd = _hex_poly(a_cup_out).buffer(-1.30, join_style=1, quad_segs=10).buffer(+1.30, join_style=1, quad_segs=10)
    hex_in_rnd = _hex_poly(a_cup_in).buffer(-1.30, join_style=1, quad_segs=10).buffer(+1.30, join_style=1, quad_segs=10)
    m_cup_floor = extrude_shapely(hex_out_rnd, 4.80, chamfer_bot=1.80)
    m_cup_wall = extrude_shapely(hex_out_rnd.difference(hex_in_rnd), h_cup - 4.20, chamfer_top=0.65).translate([0.0, 0.0, 4.20])
    return m_cage, m_cup_floor + m_cup_wall


# ==============================================================================
# 4B. TWO FLAT 2-COLOR POP-IN CONSOLES (`14A`, `14B`, `Z_swap = 3.60 mm`) +
#     COUNTERSUNK RIVETED BRASS PISTON ESCUTCHEON PLATE (`14C`)!
# ==============================================================================
def build_part14a_console_pressure_gauge() -> mf.Manifold:
    """
    `14A_Console_Pressure_Gauge` — Flat 2-Color Print on Plate 4 (Navy -> Brass Gold @ `Z = 3.60 mm`, `0.0%` overhang!):
      - Slides straight DOWN into Right Front Console Frame of `01_Boiler_Chassis`, locked 100% captive by `02A`!
      - `Z = 0.00 .. 2.25`: Navy slide flange (`41.0 x 26.2 mm`)
      - `Z = 2.25 .. 3.60`: Navy stepped front dial window (`35.4 x 23.4 mm`, shifted `+1.25 mm` up to center in window!)
      - `Z = 3.60 .. 5.40`: Gleaming Brass Pressure Gauge Bezel, 9 radial ticks, angled pointer needle, bottom crescent
        scale plate, flanking toggle/valve controls, and riveted brass border!
    """
    z_swap = 3.60
    y_win = +1.25
    flange_2d = rounded_rect_poly(41.0, 26.2, r=1.0, cx=0.0, cy=0.0)
    win_2d = rounded_rect_poly(35.4, 23.4, r=1.2, cx=0.0, cy=y_win)
    m_flange = extrude_shapely(flange_2d, 2.25, chamfer_bot=0.30)
    m_win = extrude_shapely(win_2d, z_swap - 1.95).translate([0.0, 0.0, 1.95])

    gold_parts: list[mf.Manifold] = []
    # Crisp Brass inner window trim border + 4 corner rivets
    trim_2d = win_2d.difference(win_2d.buffer(-1.15, join_style=2))
    gold_parts.append(extrude_shapely(trim_2d, 1.05, chamfer_top=0.25).translate([0.0, 0.0, z_swap - 0.25]))
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            gold_parts.append(
                extrude_shapely(Point(sx * 15.6, y_win + sy * 9.6).buffer(0.95, quad_segs=16), 1.15, chamfer_top=0.35)
                .translate([0.0, 0.0, z_swap - 0.25])
            )

    # Center Victorian Pressure Gauge Bezel (`R_out = 9.4`, `R_in = 7.4`, `Z = 3.60 .. 5.45`)!
    gx, gy = 0.0, y_win
    bezel_2d = Point(gx, gy).buffer(9.40, quad_segs=56).difference(Point(gx, gy).buffer(7.35, quad_segs=48))
    gold_parts.append(extrude_shapely(bezel_2d, 2.10, chamfer_top=0.65).translate([0.0, 0.0, z_swap - 0.25]))
    # 8 miniature bezel rivets around gauge ring
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        gold_parts.append(
            extrude_shapely(Point(gx + 8.35 * math.cos(a), gy + 8.35 * math.sin(a)).buffer(0.65, quad_segs=12), 2.25, chamfer_top=0.25)
            .translate([0.0, 0.0, z_swap - 0.25])
        )
    # 9 Radial Dial Ticks (`-30 .. +210 deg`)
    for tk in range(9):
        ta = math.radians(-30.0 + tk * 30.0)
        seg = LineString([(gx + 5.1 * math.cos(ta), gy + 5.1 * math.sin(ta)), (gx + 7.0 * math.cos(ta), gy + 7.0 * math.sin(ta))]).buffer(0.45)
        gold_parts.append(extrude_shapely(seg, 0.95, chamfer_top=0.20).translate([0.0, 0.0, z_swap - 0.25]))
    # Bottom Crescent Maker-Dial Plate (6 o'clock accent just like reference!)
    cresc_pts = [(gx + 6.9 * math.cos(math.radians(a)), gy + 6.9 * math.sin(math.radians(a))) for a in np.linspace(-145.0, -35.0, 18)]
    cresc_2d = Polygon(cresc_pts).intersection(shapely_box(gx - 8.0, gy - 8.0, gx + 8.0, gy - 3.0))
    if not cresc_2d.is_empty:
        gold_parts.append(extrude_shapely(cresc_2d, 0.95, chamfer_top=0.20).translate([0.0, 0.0, z_swap - 0.25]))
    # Angled Brass Pointer Needle + Central Turned Pivot Hub!
    needle = LineString([(gx - 2.2, gy - 1.5), (gx + 5.6, gy + 4.3)]).buffer(0.68)
    gold_parts.append(extrude_shapely(needle, 1.30, chamfer_top=0.28).translate([0.0, 0.0, z_swap - 0.25]))
    gold_parts.append(extrude_shapely(Point(gx, gy).buffer(1.90, quad_segs=24), 1.60, chamfer_top=0.45).translate([0.0, 0.0, z_swap - 0.25]))

    # Flanking Steampunk Controls (Left: Rotary Dial + Toggle Switch; Right: Dual Pressure Valve Knobs!)
    # Left Upper Rotary Indicator (`u = -13.0, v = y_win + 4.2`)
    gold_parts.append(extrude_shapely(Point(-13.0, y_win + 4.2).buffer(2.35, quad_segs=24).difference(Point(-13.0, y_win + 4.2).buffer(1.25, quad_segs=20)), 1.55, chamfer_top=0.35).translate([0.0, 0.0, z_swap - 0.25]))
    gold_parts.append(extrude_shapely(Point(-13.0, y_win + 4.2).buffer(0.90, quad_segs=16), 1.85, chamfer_top=0.30).translate([0.0, 0.0, z_swap - 0.25]))
    # Left Lower Toggle Switch (`u = -13.0, v = y_win - 4.2`)
    gold_parts.append(extrude_shapely(Point(-13.0, y_win - 4.2).buffer(2.25, quad_segs=24), 1.25, chamfer_top=0.35).translate([0.0, 0.0, z_swap - 0.25]))
    tog_arm = LineString([(-13.0, y_win - 4.2), (-11.6, y_win - 6.6)]).buffer(0.75)
    gold_parts.append(extrude_shapely(unary_union([tog_arm, Point(-11.6, y_win - 6.6).buffer(1.05, quad_segs=16)]), 1.90, chamfer_top=0.40).translate([0.0, 0.0, z_swap - 0.25]))
    # Right Upper & Lower Brass Knurled Valve Knobs (`u = +13.0, v = y_win ± 4.2`)
    for sy in (+4.2, -4.2):
        gold_parts.append(extrude_shapely(Point(+13.0, y_win + sy).buffer(2.20, quad_segs=24), 1.45, chamfer_top=0.35).translate([0.0, 0.0, z_swap - 0.25]))
        gold_parts.append(extrude_shapely(Point(+13.0, y_win + sy).buffer(1.15, quad_segs=16), 1.95, chamfer_top=0.35).translate([0.0, 0.0, z_swap - 0.25]))

    return cp.batch_add([m_flange, m_win, *gold_parts])


def build_part14b_console_gear_window() -> mf.Manifold:
    """
    `14B_Console_Gear_Window` — Flat 2-Color Print on Plate 4 (Navy -> Brass Gold @ `Z = 3.60 mm`, `0.0%` overhang!):
      - Slides straight DOWN into Left Front Console Frame of `01_Boiler_Chassis`, locked 100% captive by `02A`!
      - Showcases a riveted brass viewing bezel enclosing 5 multi-level interlocking spoked Brass watchmaker gears
        popping out of a deep Midnight Navy shadow box!
    """
    z_swap = 3.60
    y_win = +1.25
    flange_2d = rounded_rect_poly(37.0, 26.2, r=1.0, cx=0.0, cy=0.0)
    win_2d = rounded_rect_poly(31.4, 23.4, r=1.2, cx=0.0, cy=y_win)
    m_flange = extrude_shapely(flange_2d, 2.25, chamfer_bot=0.30)
    m_win = extrude_shapely(win_2d, z_swap - 1.95).translate([0.0, 0.0, 1.95])

    gold_parts: list[mf.Manifold] = []
    # Proud Beveled Brass Viewing-Window Aperture Frame (`31.4 x 23.4` outer, `26.8 x 18.8` inner shadow box!)
    inner_ap = rounded_rect_poly(26.8, 18.8, r=1.8, cx=0.0, cy=y_win)
    bezel_2d = win_2d.difference(inner_ap)
    gold_parts.append(extrude_shapely(bezel_2d, 1.85, chamfer_top=0.50).translate([0.0, 0.0, z_swap - 0.25]))
    # 8 brass rivets around the bezel frame
    for rx in (-13.8, -4.6, +4.6, +13.8):
        for sy in (-1.0, +1.0):
            gold_parts.append(
                extrude_shapely(Point(rx, y_win + sy * 10.5).buffer(0.70, quad_segs=14), 2.05, chamfer_top=0.25)
                .translate([0.0, 0.0, z_swap - 0.25])
            )

    # 5 Interlocking Spoked Brass Watchmaker Gears Clipped Cleanly Inside the Shadow-Box Aperture!
    def _spoked_gear_2d(nt: int, mod: float, cx: float, cy: float, ph: float, n_sp: int = 5) -> Polygon:
        g = build_involute_spur_2d(nt, module=mod, addendum_factor=0.75, dedendum_factor=0.95, flank_inset=0.04)
        g = affinity.rotate(g, ph, origin=(0.0, 0.0))
        r_f = 0.5 * mod * nt - 0.95 * mod
        r_rim = r_f - 1.35
        r_hub = max(1.60, 0.30 * r_f)
        if r_rim > r_hub + 1.20:
            ann = Point(0, 0).buffer(r_rim, quad_segs=32).difference(Point(0, 0).buffer(r_hub, quad_segs=24))
            spokes = [
                affinity.rotate(Polygon([(0, -0.55), (r_rim + 1.0, -0.55), (r_rim + 1.0, +0.55), (0, +0.55)]), k * 360.0 / n_sp + ph, origin=(0, 0))
                for k in range(n_sp)
            ]
            g = g.difference(ann.difference(unary_union(spokes)))
        g = g.difference(Point(0, 0).buffer(0.75, quad_segs=16))
        return affinity.translate(g, xoff=cx, yoff=cy)

    # Layer 1 (deeper recessed gears: `Z = 3.60 .. 4.65`) & Layer 2 (foreground meshing gears: `Z = 3.60 .. 5.15`)!
    clip_box = inner_ap.buffer(+0.30)  # Slight embed into brass bezel wall -> zero disconnected slivers!
    gear_specs = [
        # (n_teeth, mod, cx, cy, phase_deg, n_spokes, h_above_swap)
        (16, 0.95, -8.5, y_win - 3.0, 12.0, 5, 1.05),
        (14, 0.95, +8.8, y_win + 3.2, 24.0, 5, 1.05),
        (15, 0.92, -0.2, y_win - 4.4, 8.0, 5, 1.50),
        (12, 0.92, -7.2, y_win + 4.4, 18.0, 4, 1.50),
        (13, 0.92, +7.6, y_win - 4.6, 5.0, 4, 1.45),
    ]
    for nt, mod, gcx, gcy, ph, nsp, hz in gear_specs:
        g2 = _spoked_gear_2d(nt, mod, gcx, gcy, ph, nsp).intersection(clip_box)
        if not g2.is_empty and g2.area > 1.0:
            gold_parts.append(extrude_shapely(g2, hz + 0.25, chamfer_top=0.22).translate([0.0, 0.0, z_swap - 0.25]))
            # Tiny brass axle pin hub in center if inside aperture
            if inner_ap.contains(Point(gcx, gcy)):
                gold_parts.append(
                    extrude_shapely(Point(gcx, gcy).buffer(1.30, quad_segs=18), hz + 0.45, chamfer_top=0.30)
                    .translate([0.0, 0.0, z_swap - 0.25])
                )

    return cp.batch_add([m_flange, m_win, *gold_parts])


def build_part14c_piston_escutcheon_plate() -> mf.Manifold:
    """
    `14C_Gold_Piston_Escutcheon_Plate` — Countersunk Riveted Brass Escutcheon Rail (`Plate 3`, `0.0%` overhang!):
      - Drops `1.00 mm` countersunk into `02A_Clamshell_Deck`'s top pocket (`Z_assy = 47.56 .. 49.26`),
        protruding a sleek `0.76 mm` chamfered brass reveal above the Midnight Navy deck!
      - 7 sculpted turned brass collar bushings (`R_bore = 3.35`, `45-deg` inner top lead-in `R=3.85 @ Z_assy=50.20`)
        clear ALL 7 UNCHANGED `04B` Wave Pistons by `>= 0.60 mm` even at dead-bottom cam stroke!
      - 6 domed brass corner & center-span rivets matching Kevin's closeup reference!
    """
    # Built in local print coords (`Z_print = 0` = bottom face sitting at `Z_assy = 47.56 mm`, centered at `(0, 0)`!)
    # Mapped in assembly to `(ESCUTCHEON_XC = -1.0, Y_CAM = -13.0, Z_assy = 47.56)`!
    plate_w = ESCUTCHEON_POCKET_W - 0.72  # 102.88 mm (`0.36 mm`/side snug fit inside `103.60` pocket!)
    plate_d = ESCUTCHEON_POCKET_D - 0.72  # 12.88 mm (`0.36 mm`/side snug fit inside `13.60` pocket!)
    plate_h = 1.70                        # `Z_assy = 47.56 .. 49.26` (`0.76 mm` proud reveal above `48.50` deck!)

    # Octagonal/chamfered-corner brass base rail
    hw, hd, ch = 0.5 * plate_w, 0.5 * plate_d, 1.50
    rail_poly = Polygon([
        (-hw + ch, -hd), (+hw - ch, -hd), (+hw, -hd + ch), (+hw, +hd - ch),
        (+hw - ch, +hd), (-hw + ch, +hd), (-hw, +hd - ch), (-hw, -hd + ch),
    ])
    m_rail = extrude_shapely(rail_poly, plate_h, chamfer_bot=0.40, chamfer_top=0.60)

    # 7 Sculpted Turned Brass Collar Bushings (`X_local = cx - ESCUTCHEON_XC` -> `-42, -28, -14, 0, +14, +28, +42`)
    # Outer turned shoulder rises to `Z_print = 2.64 mm` (`Z_assy = 50.20 mm`); `45-deg` inner bevel (`R=3.35 -> 3.85`)
    # gives `0.60 mm` radial/diagonal clearance to `04B`'s unchanged `45-deg` flare (`R=2.90 @ Z=50.10`)!
    collars: list[mf.Manifold] = []
    bores: list[mf.Manifold] = []
    col_rz = [
        (3.35, 0.00), (5.20, 0.00), (5.20, 1.55),
        (5.05, 1.85), (5.05, 2.30), (4.65, 2.64),
        (3.85, 2.64), (3.35, 2.14),
    ]
    m_one_collar = revolve_profile_z(col_rz, n_theta=48, name="esc_col")
    m_one_bore = revolve_profile_z([
        (0.0, -0.50), (3.35, -0.50), (3.35, 2.14), (3.95, 2.74), (3.95, 3.50), (0.0, 3.50),
    ], n_theta=48, name="esc_bore")
    for cx in CAM_XS:
        xl = cx - ESCUTCHEON_XC
        collars.append(m_one_collar.translate([xl, 0.0, 0.0]))
        bores.append(m_one_bore.translate([xl, 0.0, 0.0]))

    # 6 Domed Brass Rivets (4 corners + 2 center-front/back accents!)
    rivs: list[mf.Manifold] = []
    for rx, ry in [
        (-hw + 3.2, -hd + 2.4), (-hw + 3.2, +hd - 2.4),
        (+hw - 3.2, -hd + 2.4), (+hw - 3.2, +hd - 2.4),
        (0.0, -hd + 1.8), (0.0, +hd - 1.8),
    ]:
        rivs.append(
            revolve_profile_z([(0.0, 1.0), (1.10, 1.0), (1.10, 1.85), (0.70, 2.25), (0.0, 2.38)], n_theta=20, name="esc_riv")
            .translate([rx, ry, 0.0])
        )

    return (cp.batch_add([m_rail, *collars, *rivs]) - cp.batch_add(bores))


# ==============================================================================
# 5. STEAMPUNK BOILER CHASSIS (`01`), CLAMSHELL DECK (`02A`), GEARBOX HOOD (`02B`) & DROP-ON SIGN (`03`)!
# ==============================================================================
def build_part01_steampunk_boiler_chassis() -> mf.Manifold:
    """
    `01_Navy_Steampunk_Boiler_Chassis` (v5.0 Skeletonized Exhibition Gallery + Pop-In Console Frames!):
      - Stepped Victorian ogee base plinth + 4 sculpted corner gear-feet (clean marker-free front terrace!)
      - Wide-open `100 mm` Open-Top Center Camshaft Exhibition Gallery (`X = -53 .. +47, Z = 13 .. 40`, `0%` bridge overhang!)
        framing all 7 gleaming golden wave cams in full daylight with chamfered riveted boiler molding!
      - Left (`14B` Gear Window) & Right (`14A` Pressure Gauge) proud beveled slide-in front console frames
        (`Y = -42.8 .. -38.0`, sitting flat on plinth step -> `0%` overhang, `Main_Bolt_1/2` `2.40 mm` walls 100% intact!),
        locked permanently captive from above by `02A_Clamshell_Deck`'s front cornice brow!
      - 3 Lower Half-Round Wave Camshaft Saddles + 2 Upper Crank Engine-Block Webs + 2 Skyline Webs + 4 Bayonet Chambers!
    """
    base_foot = rounded_rect_poly(PLINTH_W, PLINTH_D, r=14.0, cx=0.0, cy=0.0)
    base_tier2 = rounded_rect_poly(PLINTH_W - 5.0, PLINTH_D - 5.0, r=12.5, cx=0.0, cy=0.0)
    body_outer = rounded_rect_poly(BODY_W, BODY_D, r=11.0, cx=0.0, cy=BODY_CY)  # X in [-117, +117], Y in [-38, +56]

    m_foot1 = extrude_shapely(base_foot, 6.20, chamfer_bot=0.60, chamfer_top=0.85)
    m_foot2 = extrude_shapely(base_tier2, 5.20, chamfer_top=1.00).translate([0.0, 0.0, 5.40])
    m_body = extrude_shapely(body_outer, Z_SPLIT_LOW - 3.80).translate([0.0, 0.0, 3.80])

    # 4 Ornate Steampunk Corner Gear-Feet Peeking Out Beneath All 4 Plinth Corners (overall footprint <= 241 x 114 mm < 246 mm!)
    gfoot_2d = build_involute_spur_2d(16, module=1.45, addendum_factor=0.72, dedendum_factor=0.80, flank_inset=0.04)
    corner_gears = [
        extrude_shapely(gfoot_2d, 5.40, chamfer_bot=0.45, chamfer_top=0.55).translate([sx * 107.5, sy * 44.0, 0.0])
        for sx in (-1.0, +1.0) for sy in (-1.0, +1.0)
    ]

    # Main Open-Top Automaton Gearbox Chamber (`X in [-112.5, +50.0]`, `Y in [-34.0, +52.0]`, `Z = 3.8 .. 44.0`)
    # Clears 18T Cam Gear (`Y=-32.6`), 24T Crank Gear (`Y=+42.6`), & Right Cam Thrust Collar (`X=+49.5`)!
    cav_main = rounded_rect_poly(162.5, 86.0, r=5.0, cx=-31.25, cy=+9.0)
    m_cav = extrude_shapely(cav_main, 44.0).translate([0.0, 0.0, FLOOR_H])

    front_adds: list[mf.Manifold] = []
    front_cuts: list[mf.Manifold] = []

    # 1. WIDE-OPEN `100 mm` OPEN-TOP CENTER CAMSHAFT EXHIBITION GALLERY (`X = -53.0 .. +47.0`, `Z = 13.0 .. 40.0`)!
    #    ZERO bridge overhang on `01` — `02A_Clamshell_Deck`'s smooth underside forms the razor-sharp top lintel!
    # Proud riveted U-frame surround (`X = -56.4 .. +50.4`, `Y = -40.2 .. -37.2`, `Z = 9.5 .. 39.95`, sits solid on plinth -> 0% overhang!)
    m_gal_frame = mf.Manifold.cube([106.8, 3.00, 30.45], False).translate([-56.4, -40.20, 9.50])
    front_adds.append(m_gal_frame)
    # Chamfered-corner open-top gallery window cutter (`X = -53.0 .. +47.0`, `Z = 13.0 .. 41.5`, 45-deg lower corners!)
    gal_win_xz = [
        (-53.0, 41.5), (-53.0, 16.5), (-49.5, 13.0),
        (+43.5, 13.0), (+47.0, 16.5), (+47.0, 41.5),
    ]
    front_cuts.append(_rot_x(shapely_to_cross_section(Polygon(gal_win_xz)).extrude(14.0), 90.0).translate([0.0, -30.5, 0.0]))
    # Crisp 45-deg outer bevel lip around gallery bottom sill (`Y = -40.2 -> -41.4`? No, flush boiler rivets along bottom & jambs!)
    for rx in np.linspace(-51.0, +45.0, 7):
        front_adds.append(mf.Manifold.sphere(1.05, 10).scale([1.0, 0.65, 1.0]).translate([float(rx), -40.15, 11.55]))
    for rx in (-54.7, +48.7):
        for rz in (16.5, 25.0, 33.5, 38.2):
            front_adds.append(mf.Manifold.sphere(1.05, 10).scale([1.0, 0.65, 1.0]).translate([rx, -40.15, rz]))

    # 2. LEFT (`14B` Gear Window) & RIGHT (`14A` Pressure Gauge) PROUD BEVELED SLIDE-IN CONSOLE FRAMES (`0.0%` OVERHANG!)
    #    Built proud on `Y = -42.8 .. -37.2` resting solidly on plinth (`Z = 9.5 .. 39.95`) so `Main_Bolt_1/2` `2.40 mm` walls stay 100% SOLID!
    for c_xc, outer_w, slot_w, win_w in [
        (CONSOLE_L_XC, 44.0, 37.80, 32.20),   # Left Bay (`14B` Gear Window, X in [-104.0, -60.0])
        (CONSOLE_R_XC, 48.0, 41.80, 36.20),   # Right Bay (`14A` Pressure Gauge, X in [+56.5, +104.5])
    ]:
        # Solid proud bezel housing rising straight off the flat plinth step (`Z = 9.5 .. 39.95`, `Y = -42.80 .. -37.20`)
        front_adds.append(mf.Manifold.cube([outer_w, 5.60, 30.45], False).translate([c_xc - 0.5 * outer_w, -42.80, 9.50]))
        # Back slide-flange channel (`Y = -40.70 .. -38.00`, `Z = 12.80 .. 41.50` -> strictly in front of `-38.0` wall!)
        front_cuts.append(mf.Manifold.cube([slot_w, 2.70, 28.70], False).translate([c_xc - 0.5 * slot_w, -40.70, 12.80]))
        # Front viewing aperture through bezel lips (`Y = -44.00 .. -40.55`, `Z = 15.20 .. 41.50` -> 0% overhang vertical lips!)
        front_cuts.append(mf.Manifold.cube([win_w, 3.45, 26.30], False).translate([c_xc - 0.5 * win_w, -44.00, 15.20]))
        # Riveted Victorian boiler plate border studs around frame (`Y = -42.75`)
        for rx in np.linspace(c_xc - 0.5 * outer_w + 2.6, c_xc + 0.5 * outer_w - 2.6, 5):
            front_adds.append(mf.Manifold.sphere(1.05, 10).scale([1.0, 0.65, 1.0]).translate([float(rx), -42.75, 12.60]))
        for sx in (-1.0, +1.0):
            rx = c_xc + sx * (0.5 * outer_w - 1.9)
            for rz in (20.0, 28.5, 37.0):
                front_adds.append(mf.Manifold.sphere(1.05, 10).scale([1.0, 0.65, 1.0]).translate([rx, -42.75, rz]))
        # Decorative low-profile plinth sill plate accent right in front of each console (`Z = 10.0 .. 12.2`, `0%` overhang!)
        sill_2d = rounded_rect_poly(22.0, 4.4, r=0.8, cx=c_xc, cy=-47.2)
        sill_in = rounded_rect_poly(18.6, 2.0, r=0.4, cx=c_xc, cy=-47.2)
        front_adds.append(extrude_shapely(sill_2d.difference(sill_in), 2.10, chamfer_top=0.45).translate([0.0, 0.0, 10.0]))

    # Side Swept Steampunk Steam-Conduit Pipes along Right Boiler Wall (`X = +117.0`)!
    pipe_pts_r = np.array([[-24.0, 17.0], [-10.0, 17.0], [+4.0, 31.0], [+42.0, 31.0]])
    m_pipe_r = sp.make_swept_steam_pipe_flat(pipe_pts_r, pipe_r=1.80, z_center=0.70, z_bot=-1.00, coupling_ts=[0.18, 0.82], hex_nut_ts=[0.50], name="rpipe")
    front_adds.append(_rot_z(_rot_x(m_pipe_r, 90.0), 90.0).translate([+116.6, 0.0, 0.0]))

    # --- INTERNAL ENGINE-BLOCK BEARING WEBS (TRUE HALF-ROUND `R = 5.38 mm` LOWER SADDLES!) ---
    webs: list[mf.Manifold] = []
    # 1. Three Lower Wave Camshaft Bearing Webs (`Z = FLOOR_H .. Z_CAM = 26.0`)
    for x0, x1 in CAM_BRG_XS:
        webs.append(mf.Manifold.cube([x1 - x0, 18.0, Z_CAM - FLOOR_H], False).translate([x0, Y_CAM - 9.0, FLOOR_H]))
    cam_cyl = _rot_y(mf.Manifold.cylinder(175.0, R_BRG, R_BRG, 56), 90.0).translate([-106.0, Y_CAM, Z_CAM])
    cam_open_top = mf.Manifold.cube([175.0, 2.0 * R_BRG, 20.0], False).translate([-106.0, Y_CAM - R_BRG, Z_CAM])
    # Carve right journal & bearing-cap pocket into right solid bulkhead (`X = +49.8 .. +59.2`, `Y = Y_CAM ± 9.2`, `Z = Z_CAM .. 42.0`)
    r_brg_pocket = mf.Manifold.cube([9.6, 18.6, 22.0], False).translate([+49.8, Y_CAM - 9.3, Z_CAM])

    # 2. Upper Engine-Block Main Bearing Webs rising cleanly to `Z = Z_CRANK = 55.74`!
    webs.append(mf.Manifold.cube([7.2, 20.0, Z_CRANK - FLOOR_H], False).translate([-117.0, Y_CRANK - 10.0, FLOOR_H]))
    for x0, x1 in CRK_BRG_XS:
        webs.append(mf.Manifold.cube([x1 - x0, 18.0, Z_CRANK - FLOOR_H], False).translate([x0, Y_CRANK - 9.0, FLOOR_H]))
    # Front (`Y = +36.8..+41.2`) AND Rear (`Y = +48.4..+54.6`) Compound Skyline Bearing Webs -> supported BOTH ends!
    webs.append(mf.Manifold.cube([17.0, 4.4, Z_CRANK - FLOOR_H], False).translate([SKY_IN_X - 8.5, +36.8, FLOOR_H]))
    webs.append(mf.Manifold.cube([17.0, 6.2, Z_CRANK - FLOOR_H], False).translate([SKY_IN_X - 8.5, +48.4, FLOOR_H]))

    # Half-round lower saddle cutouts at `Z_CRANK`:
    crk_l_cyl = _rot_y(mf.Manifold.cylinder(14.0, 6.58, 6.58, 56), 90.0).translate([-120.0, Y_CRANK, Z_CRANK])
    crk_l_top = mf.Manifold.cube([14.0, 13.16, 12.0], False).translate([-120.0, Y_CRANK - 6.58, Z_CRANK])
    crk_m_cyl = _rot_y(mf.Manifold.cylinder(60.0, R_BRG, R_BRG, 56), 90.0).translate([-75.0, Y_CRANK, Z_CRANK])
    crk_m_top = mf.Manifold.cube([60.0, 2.0 * R_BRG, 12.0], False).translate([-75.0, Y_CRANK - R_BRG, Z_CRANK])
    sky_f_cyl = _rot_x(mf.Manifold.cylinder(26.0, R_BRG, R_BRG, 56), -90.0).translate([SKY_IN_X, +34.0, Z_CRANK])
    sky_f_top = mf.Manifold.cube([2.0 * R_BRG, 26.0, 12.0], False).translate([SKY_IN_X - R_BRG, +34.0, Z_CRANK])

    # 3. Four Corner Bayonet Cam-Lock Bosses + Chambers (`R_boss = 9.00` vs `R_chamber = 6.60` -> `2.40 mm` = 6-perimeter walls!)
    bolt_bosses: list[mf.Manifold] = []
    bolt_cuts: list[mf.Manifold] = []
    for bx, by in MAIN_BOLT_XYS:
        bolt_bosses.append(mf.Manifold.cylinder(Z_SPLIT_LOW - FLOOR_H, 9.00, 9.00, 44).translate([bx, by, FLOOR_H]))
        _, m_bay = make_camlock_keyhole_cutter(Z_DECK_TOP, shank_depth=20.5)
        bolt_cuts.append(m_bay.translate([bx, by, 0.0]))

    m_shield = _load_maker_mark_cutter_at_z0(shield_width_mm=28.0, max_depth_mm=0.72)
    return (
        cp.batch_add([m_foot1, m_foot2, m_body, *corner_gears, *front_adds])
        - cp.batch_add([m_cav, *front_cuts, r_brg_pocket, m_shield])
        + cp.batch_add([*webs, *bolt_bosses])
        - cp.batch_add([cam_cyl, cam_open_top, crk_l_cyl, crk_l_top, crk_m_cyl, crk_m_top, sky_f_cyl, sky_f_top, *bolt_cuts])
    )


def build_part02a_upper_clamshell_deck() -> mf.Manifold:
    """
    `02A_Navy_Upper_Clamshell_Bearing_Deck` (v5.0 — flipped UPSIDE-DOWN at STL export so `Z_DECK_TOP` prints GLASS-SMOOTH!):
      - Sculpted Victorian Front Console Cornice Brow (`Y = -43.2 .. -37.0`) forms the razor-sharp top lintel over the
        `100 mm` Camshaft Exhibition Gallery AND traps both pop-in front consoles (`14A` & `14B`) 100% captive!
      - Shallow `1.00 mm` countersunk beveled rectangular pocket on top (`Z = 47.50 .. 48.50`) for `14C_Gold_Piston_Escutcheon_Plate`!
      - Zero-overhang stepped hex-keyed through-bore at `CUP_XY` trapping `10C_Navy_Cup_Bayonet_Hub` permanently!
      - 3 integral downward upper half-round Camshaft bearing caps + 7 anti-bind wave-piston sleeves + 4 Main Bolt keyholes
        + 2 Hood Bayonet chambers + 2 Sign locking sockets!
    """
    deck_base = rounded_rect_poly(BODY_W - 0.6, BODY_D - 0.6, r=10.8, cx=0.0, cy=BODY_CY)
    # Sculpted Front Console Cornice Brow (`X = -105.0 .. +105.0`, `Y = -43.2 .. -35.0`, 45-deg side returns -> 0% overhang!)
    front_brow = Polygon([
        (-110.5, -36.0), (-105.0, -43.2), (+105.0, -43.2), (+110.5, -36.0),
    ])
    deck_poly = _largest_polygon(unary_union([deck_base, front_brow]))

    # Cutouts through deck slab (`X in [-117, +117]`, `Y in [-43.2, +56]`):
    gb_open_l = rounded_rect_poly(54.0, 36.0, r=3.5, cx=-90.0, cy=+18.0)              # X in [-117, -63], Y in [0, +36]
    gb_open_r = rounded_rect_poly(47.5, 52.0, r=3.5, cx=-44.25, cy=+29.0)            # X in [-68, -20.5], Y in [+3, +55]
    sky_spur_open = rounded_rect_poly(42.0, 14.0, r=2.0, cx=SKY_IN_X, cy=+45.0)      # X in [-56.5, -14.5], Y in [+38, +52]
    drop_open = rounded_rect_poly(12.0, 78.0, r=2.0, cx=-105.9, cy=+4.5)             # X in [-111.9, -99.9], Y in [-34.5, +43.5]

    deck_2d = deck_poly.difference(unary_union([gb_open_l, gb_open_r, sky_spur_open, drop_open]))
    # Start `0.06 mm` above `Z_SPLIT_LOW` in CAD so boolean seam overlap with Boiler rim is strictly `0.0000 mm^3`!
    m_deck = extrude_shapely(deck_2d, DECK_THICK - 0.06, chamfer_bot=0.45).translate([0.0, 0.0, Z_SPLIT_LOW + 0.06])

    # 1. Three Downward Upper Half-Round Bearing Caps clamping `Part 04A_Wave_Camshaft` 360-deg shut!
    caps: list[mf.Manifold] = []
    for x0, x1 in CAM_BRG_XS:
        caps.append(mf.Manifold.cube([x1 - x0 - 0.50, 17.2, Z_SPLIT_LOW - Z_CAM + 0.8], False).translate([x0 + 0.25, Y_CAM - 8.6, Z_CAM + 0.06]))
    cam_cap_cut = _rot_y(mf.Manifold.cylinder(175.0, R_BRG, R_BRG, 56), 90.0).translate([-106.0, Y_CAM, Z_CAM])
    cam_bot_cut = mf.Manifold.cube([175.0, 2.0 * R_BRG, 10.0], False).translate([-106.0, Y_CAM - R_BRG, Z_CAM - 9.94])

    # 2. Seven Deep Downward Anti-Bind Wave-Piston Guide Sleeves (`10.0 mm` seamless bore `R = 3.30` -> `L/D = 1.52`!)
    sleeves = [
        revolve_profile_z([(0.0, 38.5), (5.20, 38.5), (5.80, Z_SPLIT_LOW + 1.0), (0.0, Z_SPLIT_LOW + 1.0)], n_theta=40, name=f"slv_{i}").translate([cx, Y_CAM, 0.0])
        for i, cx in enumerate(CAM_XS)
    ]
    sleeve_bores = [
        mf.Manifold.cylinder(14.0, 3.30, 3.30, 48).translate([cx, Y_CAM, 37.5])
        for cx in CAM_XS
    ]

    # 3. Four Corner Keyhole Slots (Main Bolts) + Two Deep Hood Bayonet Lock Bosses (`4.00 mm` SOLID roof, `Z = 34.0..48.5`!)
    cuts: list[mf.Manifold] = [cam_cap_cut, cam_bot_cut, *sleeve_bores]
    adds: list[mf.Manifold] = [*caps, *sleeves]
    for bx, by in MAIN_BOLT_XYS:
        m_kh, _ = make_camlock_keyhole_cutter(Z_DECK_TOP, shank_depth=20.5)
        cuts.append(m_kh.translate([bx, by, 0.0]))

    for hx, hy in HOOD_BOLT_XYS:
        adds.append(mf.Manifold.cylinder(14.5, 9.00, 9.00, 44).translate([hx, hy, Z_DECK_TOP - 14.5]))
        _, m_bay_h = make_camlock_keyhole_cutter(Z_DECK_TOP + DECK_THICK, shank_depth=20.5)
        cuts.append(m_bay_h.translate([hx, hy, 0.0]))

    # 4. Two Deep Keyed Locking Sockets (`SIGN_LEG_XS = (-10.0, +40.0)`, flush to `Z_DECK_TOP` -> 0.0 mm bed overhang!)
    for sx in SIGN_LEG_XS:
        adds.append(mf.Manifold.cube([18.4, 11.6, 11.5], False).translate([sx - 9.2, -3.6, Z_DECK_TOP - 11.5]))
        cuts.append(extrude_shapely(rounded_rect_poly(14.9, 7.9, r=0.8, cx=sx, cy=+2.0), 11.0).translate([0.0, 0.0, Z_DECK_TOP - 10.2]))

    # 5. Shallow `1.00 mm`-Deep Countersunk Rectangular Pocket on Top of Deck (`Z = 47.50 .. 48.50`) for `14C` Brass Escutcheon!
    hw, hd, ch = 0.5 * ESCUTCHEON_POCKET_W, 0.5 * ESCUTCHEON_POCKET_D, 1.65
    pock_2d = Polygon([
        (ESCUTCHEON_XC - hw + ch, Y_CAM - hd), (ESCUTCHEON_XC + hw - ch, Y_CAM - hd),
        (ESCUTCHEON_XC + hw, Y_CAM - hd + ch), (ESCUTCHEON_XC + hw, Y_CAM + hd - ch),
        (ESCUTCHEON_XC + hw - ch, Y_CAM + hd), (ESCUTCHEON_XC - hw + ch, Y_CAM + hd),
        (ESCUTCHEON_XC - hw, Y_CAM + hd - ch), (ESCUTCHEON_XC - hw, Y_CAM - hd + ch),
    ])
    # Chamfer bottom edge of pocket (`Z_assy = 47.50`) so upside-down print tapers inward + self-centers `14C`!
    cuts.append(extrude_shapely(pock_2d, ESCUTCHEON_POCKET_DEPTH + 0.50, chamfer_bot=0.45).translate([0.0, 0.0, Z_DECK_TOP - ESCUTCHEON_POCKET_DEPTH]))

    # 6. Zero-Overhang Stepped Hex-Keyed Bayonet Hub Through-Bore at `CUP_XY` (`10C_Navy_Cup_Bayonet_Hub`, ZERO bridge!)
    #    Smooth lofted hex pocket (`apothem = 19.25` at `Z_assy = 39.5..42.10` tapering at `45-deg` to `16.40` at `44.95`)
    #    meeting smooth upper round bore `R = 18.80` (`0.60 mm` radial slip around `10C` `R = 18.20` neck!)
    def _hex_bore_ring(ap: float, zv: float) -> np.ndarray:
        rc = ap / math.cos(math.radians(30.0))
        pts = [(CUP_XY[0] + rc * math.cos(math.radians(k * 60.0)), CUP_XY[1] + rc * math.sin(math.radians(k * 60.0)), zv) for k in range(6)]
        out = []
        for i in range(6):
            p0, p1 = pts[i], pts[(i + 1) % 6]
            for j in range(4):
                t = j / 4.0
                out.append((p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1]), zv))
        return np.asarray(out, dtype=np.float64)

    hub_bore_top = mf.Manifold.cylinder(10.0, 19.10, 19.10, 72).translate([CUP_XY[0], CUP_XY[1], Z_SPLIT_LOW - 0.50])
    hub_hex_bot = cp.build_lofted_solid([
        _hex_bore_ring(19.65, Z_SPLIT_LOW - 0.50),
        _hex_bore_ring(19.65, Z_SPLIT_LOW + 2.10),
        _hex_bore_ring(16.55, Z_SPLIT_LOW + 5.60),
    ], cap_ends=True, name="hub_hex_pock")
    cuts.extend([hub_bore_top, hub_hex_bot])

    return (m_deck + cp.batch_add(adds)) - cp.batch_add(cuts)


def build_part02b_steampunk_gearbox_hood() -> mf.Manifold:
    """
    `02B_Navy_Steampunk_Gearbox_Hood` (v5.0 — with Pointed `48-deg` Gothic Bevel-Gear Observatory Arch under the Atom!):
      - Clamps ALL FIVE upper smooth round journals 360-deg shut + Monoblock Rear Skyline Bridge!
      - NEW Pointed `48-deg` Gothic Bevel-Gear Observatory Arch (`X = -100.5 .. -75.5`, `Z = 58.2 .. 81.2`) right under
        the spinning Geared Atom, proudly exposing the meshing `45-deg` golden Bevel #1 gears in full daylight!
    """
    # Left Orrery Tower (`X in [-117.0, -56.0]`, `Y in [-0.70, +36.40]` -> sturdy `2.2 mm` front arch wall, `+0.82 mm` clear of Hood Bolt 1!)
    tower_2d = rounded_rect_poly(61.0, 37.1, r=6.5, cx=-86.5, cy=+17.85)
    m_tower = extrude_shapely(tower_2d, Z_HOOD_TOP - Z_DECK_TOP, chamfer_top=2.0).translate([0.0, 0.0, Z_DECK_TOP])

    # Mid/Rear Bevel #2 & Skyline Drive Housing (`X in [-58.0, -19.5]`, `Y in [+6.5, +55.5]`, `Z = 48.5 .. 76.0` -> solid `3.4 mm` roof!)
    rear_2d = rounded_rect_poly(38.5, 49.0, r=5.5, cx=-38.75, cy=+31.0)
    m_rear = extrude_shapely(rear_2d, 76.0 - Z_DECK_TOP, chamfer_top=1.6).translate([0.0, 0.0, Z_DECK_TOP])

    # Two Compact Bolt-Flange Ears for `HOOD_BOLT_XYS = [(-78.0, -10.5), (-9.0, +28.0)]`
    ear1 = extrude_shapely(rounded_rect_poly(19.0, 19.0, r=4.5, cx=-78.0, cy=-8.0), DECK_THICK, chamfer_top=0.60).translate([0.0, 0.0, Z_DECK_TOP])
    ear2 = extrude_shapely(rounded_rect_poly(25.0, 22.0, r=5.0, cx=-10.5, cy=+28.0), DECK_THICK, chamfer_top=0.60).translate([0.0, 0.0, Z_DECK_TOP])
    m_flange = ear1 + ear2

    # --- RIGID MONOBLOCK REAR SKYLINE BRIDGE (`Y = +48.5 .. +55.5`, ZERO CANTILEVER, 0% OVERHANG!) ---
    g2x, g2z = SKY_G2_XZ
    g3x, g3z = SKY_G3_XZ
    bridge_base = Polygon([
        (-55.5, Z_DECK_TOP), (+33.0, Z_DECK_TOP), (+33.0, 74.0), (g3x + 11.0, g3z),
        (g3x, g3z + 11.0), (g2x, g2z + 11.0), (g2x - 11.0, g2z), (-46.0, 74.0), (-55.5, 74.0),
    ])
    boss_g2 = Point(g2x, g2z).buffer(11.6, quad_segs=48)
    boss_g3 = Point(g3x, g3z).buffer(11.6, quad_segs=48)
    bridge_2d = unary_union([bridge_base, boss_g2, boss_g3])
    arch_r = 8.2
    axc, azc = +5.0, 64.0
    v_arch_pts = [(axc + arch_r * math.cos(math.radians(a)), azc + arch_r * math.sin(math.radians(a))) for a in np.linspace(135.0, 405.0, 28)]
    v_arch_pts.append((axc, azc + arch_r * math.sqrt(2.0)))
    bridge_2d = bridge_2d.difference(Polygon(v_arch_pts))
    m_sky_bridge = _rot_x(extrude_shapely(bridge_2d, 7.00, chamfer_bot=0.60, chamfer_top=0.45), 90.0).translate([0.0, +55.50, 0.0])

    # Steampunk rivets along top cornice of Left Tower (cleanly above Gothic Observatory Arch peak!) + rear face of Skyline Bridge
    rivs: list[mf.Manifold] = []
    for rx in (-111, -104, -71, -62):
        rivs.append(mf.Manifold.sphere(1.20, 10).scale([1.0, 0.65, 1.0]).translate([rx, -0.65, 81.2]))
    for (bx, bz) in (SKY_G2_XZ, SKY_G3_XZ):
        for rk in range(6):
            ra = math.radians(rk * 60.0)
            rivs.append(mf.Manifold.sphere(1.15, 10).scale([1.0, 0.60, 1.0]).translate([bx + 8.6 * math.cos(ra), +55.45, bz + 8.6 * math.sin(ra)]))
    # Dedicated flat top gravity thrust bearing collar (`Z = 87.85 mm`, ONLY `0.15 mm` below Meridian Cradle `88.00 mm` -> ZERO bevel jam!)
    tur_collar = revolve_profile_z([(5.38, 85.0), (14.8, 85.0), (14.8, 86.8), (13.6, 87.85), (5.95, 87.85), (5.95, 87.10), (5.38, 86.50)], n_theta=64, name="tcol").translate([ORRERY_X, Y_CRANK, 0.0])
    rivs.append(tur_collar)

    # --- INTERNAL AUTOMATON CHAMBERS & MATCHING UPPER HALF-ROUND BEARING CAPS ---
    cuts: list[mf.Manifold] = []
    # 1. Left/Mid Crank & Bevel #1 Internal Chamber (`X in [-109.8, -71.0]`, `Y in [Y_CRANK-16.0, Y_CRANK+16.5]`, `Z = 45.5 .. 75.5`)
    cuts.append(mf.Manifold.cube([38.8, 32.5, 31.0], False).translate([-109.8, Y_CRANK - 16.0, Z_DECK_TOP - 1.0]))
    # Open Skeleton-Watch Arch for `24T` Crank Spur (`X in [-109.8, -102.0]`, `Z = 45.5 .. 82.2` -> leaves solid `3.3 mm` roof bridge!)
    cuts.append(mf.Manifold.cube([7.8, 55.0, 82.2 - (Z_DECK_TOP - 1.0)], False).translate([-109.8, Y_CRANK - 27.5, Z_DECK_TOP - 1.0]))
    # Conical top clearance pocket for `B2` (`Bevel #3`) cleanly clearing `Part 07A`'s bevel OD (`15.0`) & 47-deg cone!
    b2_dome = revolve_profile_z([(0, 50.0), (16.4, 50.0), (16.4, 74.5), (14.7, 76.2), (5.38, 83.4), (5.38, 86.50), (5.95, 87.10), (5.95, 89.0), (0, 89.0)], n_theta=64, name="b2_dm").translate([ORRERY_X, Y_CRANK, 0.0])
    cuts.append(b2_dome)

    # NEW v5.0: POINTED `48-DEG` GOTHIC BEVEL-GEAR OBSERVATORY ARCH UNDER THE SPINNING ATOM (`X = -100.5 .. -75.5, Z = 58.2 .. 81.2`)!
    # Exposes BOTH meshing `45-deg` golden Miter Bevel #1 gears (`05` horizontal + `07A` vertical) in full daylight (`0%` overhang)!
    goth_arch_xz = [
        (-100.5, 58.2), (-75.5, 58.2),
        (-75.5, 67.2), (-88.0, 81.2), (-100.5, 67.2),
    ]
    cuts.append(_rot_x(shapely_to_cross_section(Polygon(goth_arch_xz)).extrude(8.5), 90.0).translate([0.0, +4.0, 0.0]))
    # Subtle `45-deg` recessed bevel surround on front face (`Y = -0.7 .. +0.2`) so the Gothic Observatory Arch catches studio highlights!
    goth_bevel_xz = Polygon(goth_arch_xz).buffer(+1.10, join_style=2)
    cuts.append(_rot_x(extrude_shapely(goth_bevel_xz, 1.30, chamfer_bot=0.90), 90.0).translate([0.0, +0.20, 0.0]))

    # 2. Bevel #2 Chamber + Rear-Bevel `B3` Chamber + Rear `16T` Compound Skyline Gear Bay
    cuts.append(mf.Manifold.cube([35.5, 31.8, 72.6 - (Z_DECK_TOP - 1.0)], False).translate([-64.0, +5.0, Z_DECK_TOP - 1.0]))
    cuts.append(mf.Manifold.cube([34.5, 10.0, 72.6 - (Z_DECK_TOP - 1.0)], False).translate([-52.5, +26.8, Z_DECK_TOP - 1.0]))
    cuts.append(mf.Manifold.cube([37.0, 7.2, 34.0], False).translate([-55.0, +41.2, Z_DECK_TOP - 1.0]))

    # 3. Cut the 5 exact `Z_CRANK = 55.74` Upper Half-Round Bearing Caps (`Z <= Z_CRANK` cleared cleanly!):
    cuts.append(_rot_y(mf.Manifold.cylinder(12.0, 6.58, 6.58, 56), 90.0).translate([-120.0, Y_CRANK, Z_CRANK]))
    cuts.append(mf.Manifold.cube([12.0, 21.0, Z_CRANK - Z_DECK_TOP + 1.0], False).translate([-120.0, Y_CRANK - 10.5, Z_DECK_TOP - 1.0]))
    cuts.append(_rot_y(mf.Manifold.cylinder(55.0, R_BRG, R_BRG, 56), 90.0).translate([-73.0, Y_CRANK, Z_CRANK]))
    cuts.append(mf.Manifold.cube([9.0, 19.0, Z_CRANK - Z_DECK_TOP + 1.0], False).translate([-72.0, Y_CRANK - 9.5, Z_DECK_TOP - 1.0]))
    cuts.append(mf.Manifold.cube([10.5, 19.0, Z_CRANK - Z_DECK_TOP + 1.0], False).translate([-29.0, Y_CRANK - 9.5, Z_DECK_TOP - 1.0]))
    cuts.append(_rot_x(mf.Manifold.cylinder(26.0, R_BRG, R_BRG, 56), -90.0).translate([SKY_IN_X, +34.0, Z_CRANK]))
    cuts.append(mf.Manifold.cube([18.0, 5.2, Z_CRANK - Z_DECK_TOP + 1.0], False).translate([SKY_IN_X - 9.0, +36.4, Z_DECK_TOP - 1.0]))
    cuts.append(mf.Manifold.cube([18.0, 9.0, Z_CRANK - Z_DECK_TOP + 1.0], False).translate([SKY_IN_X - 9.0, +48.0, Z_DECK_TOP - 1.0]))

    # 4. Two Keyhole Slots for Hood Quarter-Turn Cam-Lock Bolts + Two Precision Skyline Bridge Axle Bores!
    for hx, hy in HOOD_BOLT_XYS:
        m_kh, _ = make_camlock_keyhole_cutter(Z_DECK_TOP + DECK_THICK, shank_depth=20.5)
        cuts.append(m_kh.translate([hx, hy, 0.0]))
    for (ex, ez) in (SKY_G2_XZ, SKY_G3_XZ):
        cuts.append(_rot_x(mf.Manifold.cylinder(12.0, 4.24, 4.24, 48), -90.0).translate([ex, +46.0, ez]))
        cuts.append(_rot_x(revolve_profile_z([(0, 0), (4.24, 0), (5.15, 0.8), (5.15, 3.0), (0, 3.0)], n_theta=48, name="skcb"), -90.0).translate([ex, +53.3, ez]))

    return cp.batch_add([m_tower, m_rear, m_flange, m_sky_bridge, *rivs]) - cp.batch_add(cuts)


def build_v4_swave_plaques() -> dict[str, mf.Manifold]:
    """
    Clean v4.2 Flat-Back S-Wave Name Plaques (`0.0%` overhang — ZERO old v2 dovetail cliff!):
      - Full `88.0 mm` S-wave contour right from `Z = 0.0 .. 3.60 mm` (`0.40 mm` bottom chamfer for crisp pocket seating)
      - Raised brass frame border & bold `MISS ZEPP` / `TEAM VELOCITY • 7TH GRADE SCIENCE` letters at `Z = 3.60 .. 5.50 mm`!
    """
    def _one_plaque(
        plaque_len: float,
        plaque_h: float,
        text_lines: list[tuple[str, str, float, float, float, float]],
        z_swap: float = 3.60,
        z_tot: float = 5.50,
        add_rivets: bool = True,
    ) -> mf.Manifold:
        xs = np.linspace(-0.5 * plaque_len, +0.5 * plaque_len, 65)
        amp = 1.65
        half_band = 0.5 * (plaque_h - 0.50) - amp
        top_pts = [(float(u), amp * math.sin(math.pi * float(u) / 48.0) + half_band) for u in xs]
        bot_pts = [(float(u), amp * math.sin(math.pi * float(u) / 48.0) - half_band) for u in reversed(xs)]
        full_face = _largest_polygon(Polygon(top_pts + bot_pts).buffer(0.0))
        m_base = extrude_shapely(full_face, z_swap, chamfer_bot=0.40)
        border_2d = full_face.difference(full_face.buffer(-1.40, join_style=1))
        m_border = extrude_shapely(border_2d, (z_tot - z_swap) + 0.25, chamfer_top=0.25).translate([0.0, 0.0, z_swap - 0.25])
        text_solids = [
            v2_mod._build_wave_text_manifold(t_str, f_p, f_sz, sp_x, z_swap - 0.30, z_tot, trk, y_off, wave_amp=amp)
            for (t_str, f_p, f_sz, sp_x, trk, y_off) in text_lines
        ]
        extras: list[mf.Manifold] = [m_base, m_border, *text_solids]
        if add_rivets:
            for sx in (-1.0, +1.0):
                rx = sx * (0.5 * plaque_len - 4.0)
                wy = amp * math.sin(math.pi * rx / 48.0)
                for sy in (-1.0, +1.0):
                    ry = wy + sy * (half_band - 3.0)
                    extras.append(
                        extrude_shapely(Point(rx, ry).buffer(1.15, quad_segs=20), (z_tot - z_swap) + 0.20, chamfer_top=0.35)
                        .translate([0.0, 0.0, z_swap - 0.25])
                    )
        return mf.Manifold.batch_boolean(extras, mf.OpType.Add)

    return {
        "13A_Plaque_MISS_ZEPP_Wave_Crest": qa.ground_manifold(_one_plaque(
            v2_mod.PLAQUE_LEN, MAIN_Z1_ASSY - MAIN_Z0_ASSY,
            [("MISS ZEPP", v2_mod.FONT_SERIF_BOLD, 13.4, 76.0, 1.1, 0.0)],
            z_swap=3.60, z_tot=5.50, add_rivets=True,
        ), center_xy=True),
        "13B_Subtitle_TeamVelocity_7thGradeScience": qa.ground_manifold(_one_plaque(
            v2_mod.PLAQUE_LEN, SUB_Z1_ASSY - SUB_Z0_ASSY,
            [("TEAM VELOCITY", v2_mod.FONT_SANS_BOLD, 5.10, 74.0, 0.85, +2.75),
             ("7TH GRADE SCIENCE", v2_mod.FONT_SANS_BOLD, 4.95, 76.0, 0.60, -2.75)],
            z_swap=3.60, z_tot=5.10, add_rivets=False,
        ), center_xy=True),
    }


def build_part03_steampunk_sign_housing(plaques_map: dict[str, mf.Manifold]) -> mf.Manifold:
    """
    `03_Navy_Steampunk_Sign_Housing` (PRINTS 100% FLAT ON ITS BACK `Y = SIGN_Y_BACK = +5.5` -> `0.0%` OVERHANG, ZERO SPAGHETTI!):
      - Pure, clean drop-on Steampunk Nameplate Stand with ZERO rear gear holes!
      - Drops directly into `Part 02A`'s two deep locking sockets (`SIGN_LEG_XS = (-10, +40)`) AFTER test-cranking everything open!
      - Precision recessed front drop-in pockets carved directly from exact plaque geometry (`+0.38 mm` snug PLA Tough fit)!
    """
    xs = np.linspace(-0.5 * SIGN_W, +0.5 * SIGN_W, 65)
    top_xz = [(BANNER_XC + float(u), 115.5 + v2_mod.ribbon_wave_y(u)) for u in xs]
    bot_xz = [(BANNER_XC + float(u), 62.0) for u in reversed(xs)]
    frame_poly = Polygon(top_xz + bot_xz)

    # Two Heavy Integral Locking Legs (`13.8 x 7.0 mm`, `Y = -1.5 .. +5.5`, `Z = 39.2 .. 62.8` -> `9.3 mm` solid socket depth!)
    legs_2d = [Polygon([(sx - 6.9, 39.2), (sx + 6.9, 39.2), (sx + 6.9, 62.8), (sx - 6.9, 62.8)]) for sx in SIGN_LEG_XS]
    m_main = _rot_x(extrude_shapely(frame_poly, SIGN_Y_BACK - SIGN_Y_FRONT, chamfer_top=0.70), 90.0).translate([0.0, SIGN_Y_BACK, 0.0])
    m_legs = _rot_x(extrude_shapely(unary_union(legs_2d), 7.00, chamfer_bot=0.40, chamfer_top=0.40), 90.0).translate([0.0, SIGN_Y_BACK, 0.0])

    # Exact Plaque Drop-In Pockets carved from plaque body (`+0.38 mm` snug drop-in fit!)
    def _exact_plaque_pocket(m_plq: mf.Manifold, z_mid: float) -> mf.Manifold:
        polys: list[Polygon] = []
        for zs in (0.6, 1.8, 3.2):
            for loop in m_plq.slice(zs).to_polygons():
                if len(loop) >= 3:
                    polys.append(Polygon(loop))
        p2d = unary_union(polys).buffer(+0.38, join_style=2, quad_segs=12)
        return _rot_x(shapely_to_cross_section(p2d).extrude(4.60), 90.0).translate([BANNER_XC, SIGN_Y_FRONT + 3.30, z_mid])

    pock_main = _exact_plaque_pocket(plaques_map["13A_Plaque_MISS_ZEPP_Wave_Crest"], 0.5 * (MAIN_Z0_ASSY + MAIN_Z1_ASSY))
    pock_sub = _exact_plaque_pocket(plaques_map["13B_Subtitle_TeamVelocity_7thGradeScience"], 0.5 * (SUB_Z0_ASSY + SUB_Z1_ASSY))

    rivs = []
    for rz in (65.0, 75.5, 86.0, 97.0, 108.5):
        for rx in (BANNER_XC - 45.4, BANNER_XC + 45.4):
            rivs.append(mf.Manifold.sphere(1.20, 12).scale([1.0, 0.65, 1.0]).translate([rx, SIGN_Y_FRONT, rz]))

    return cp.batch_add([m_main, m_legs, *rivs]) - cp.batch_add([pock_main, pock_sub])


def build_skyline_gears_and_axles() -> dict[str, mf.Manifold]:
    b_12 = math.degrees(math.atan2(-(SKY_G2_XZ[1] - SKY_G1_XZ[1]), SKY_G2_XZ[0] - SKY_G1_XZ[0]))
    ph_g2 = ((b_12 + 180.0) + (b_12 - 0.0) * (16.0 / 24.0) - (180.0 / 24.0)) % (360.0 / 24.0)
    b_23 = math.degrees(math.atan2(-(SKY_G3_XZ[1] - SKY_G2_XZ[1]), SKY_G3_XZ[0] - SKY_G2_XZ[0]))
    ph_g3 = ((b_23 + 180.0) + (b_23 - ph_g2) * (24.0 / 20.0) - (180.0 / 20.0)) % (360.0 / 20.0)

    out: dict[str, mf.Manifold] = {}
    bore_sky = Point(0, 0).buffer(4.46, quad_segs=48)
    out["07B_Gold_Skyline_Crown_24T"] = qa.ground_manifold(build_steampunk_spoked_spur(24, 5.60, bore_poly=bore_sky, n_spokes=6, phase_deg=ph_g2), center_xy=False)
    out["07C_Gold_Skyline_Crown_20T"] = qa.ground_manifold(build_steampunk_spoked_spur(20, 5.60, bore_poly=bore_sky, n_spokes=5, phase_deg=ph_g3), center_xy=False)

    # Short, Zero-Cantilever Captive Split-Collet Brass Skyline Pin (`H = 17.4 mm`, clicks permanently into `02B` Rear Skyline Bridge!)
    # `Z = 0..2.6`: 10-tooth brass cap (`Y = +39.0..+41.6`, `+0.6 mm` front play!)
    # `Z = 2.6..9.1`: Smooth `R = 4.06` front gear journal (`0.400 mm` silky spin inside `R = 4.46` gear bore!)
    # `Z = 9.1..15.1`: Smooth `R = 3.92` bridge shaft inside `02B` Rear Bridge (`R = 4.24` bore -> `0.32 mm` slip fit!)
    # `Z = 15.1..17.4`: Compliant split-collet barb (`R = 4.44 < 4.46` gear bore -> `0.000` gear pass-through, `0.20 mm` lock bite, `0.76%` Z-strain!)
    head_2d = build_involute_spur_2d(10, module=1.40, addendum_factor=0.55, dedendum_factor=0.65, flank_inset=0.05)
    m_cap = extrude_shapely(head_2d, 2.60, chamfer_bot=0.40, chamfer_top=0.40)
    pin_prof = [
        (0.0, 2.2), (4.06, 2.2), (4.06, 9.10), (3.92, 9.40), (3.92, 15.10),
        (4.44, 15.70), (4.44, 16.50), (3.65, 17.40), (0.0, 17.40),
    ]
    m_pin_body = revolve_profile_z(pin_prof, n_theta=48, name="sky_cpin")
    pin_slot = mf.Manifold.cube([2.20, 12.0, 13.0], False).translate([-1.10, -6.0, 5.2])
    out["07D_Gold_Skyline_Standoff_Axle"] = m_cap + (m_pin_body - pin_slot)
    return out


# ==============================================================================
# Full v4 Dynamic Assembly Constructor (Exact `0..360 deg` Crank Kinematics!)
# ==============================================================================
def assemble_v4_at_angle(parts: dict[str, mf.Manifold], gyro_rings: list[mf.Manifold], crank_deg: float = 0.0) -> dict[str, mf.Manifold]:
    P: dict[str, mf.Manifold] = {}
    P["Boiler_Chassis"] = parts["01_Navy_Steampunk_Boiler_Chassis"]
    # `02A` was exported UPSIDE-DOWN (`_rot_x(180)` + grounded to Z=0) -> second `_rot_x(180)` ALREADY restores exact `Y`!
    P["Clamshell_Deck"] = _rot_x(parts["02A_Navy_Upper_Clamshell_Bearing_Deck"], 180.0).translate([0.0, 0.0, Z_DECK_TOP])
    P["Gearbox_Hood"] = parts["02B_Navy_Steampunk_Gearbox_Hood"].translate([0.0, 0.0, Z_DECK_TOP])
    # `03_Sign` was exported FLAT ON ITS BACK (`_rot_x(-90)` + grounded) -> `_rot_x(+90)` restores exact `X, Z`!
    P["Sign_Housing"] = _rot_x(parts["03_Navy_Steampunk_Sign_Housing"], +90.0).translate([0.0, SIGN_Y_BACK, 0.0])

    # Plaques dropped into recessed front pockets of `Part 03` (`Y_back = SIGN_Y_FRONT + 2.85`)!
    P["Plaque_MISS_ZEPP"] = _rot_x(parts["13A_Plaque_MISS_ZEPP_Wave_Crest"], 90.0).translate([BANNER_XC, SIGN_Y_FRONT + 2.85, 0.5 * (MAIN_Z0_ASSY + MAIN_Z1_ASSY)])
    P["Plaque_TEAM_VELOCITY"] = _rot_x(parts["13B_Subtitle_TeamVelocity_7thGradeScience"], 90.0).translate([BANNER_XC, SIGN_Y_FRONT + 2.85, 0.5 * (SUB_Z0_ASSY + SUB_Z1_ASSY)])

    # Modular Quarter-Turn Bayonet #5 Tesla Cellular Lab Pen Cup (`10C` Hub + `10A` Cage + `10B` Hex Liner!)
    P["Cup_Bayonet_Hub"] = parts["10C_Navy_Cup_Bayonet_Hub"].translate([CUP_XY[0], CUP_XY[1], Z_SPLIT_LOW + 0.15])
    P["Tesla_Cup_Cage"] = parts["10A_Gold_Tesla_Cellular_Lab_Cage"].translate([CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 0.15])
    P["Navy_Inner_Cup"] = parts["10B_Navy_Hex_Inner_Pen_Cup"].translate([CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 0.15 + 9.80])

    # Two Pop-In Flat 2-Color Front Consoles (`14A` Right Pressure Gauge, `14B` Left Gear Window) — locked captive under `02A`!
    P["Console_Pressure_Gauge"] = _rot_x(parts["14A_Console_Pressure_Gauge"], 90.0).translate([CONSOLE_R_XC, CONSOLE_Y_BACK, CONSOLE_ZC])
    P["Console_Gear_Window"] = _rot_x(parts["14B_Console_Gear_Window"], 90.0).translate([CONSOLE_L_XC, CONSOLE_Y_BACK, CONSOLE_ZC])

    # Countersunk Riveted Brass Piston Escutcheon Plate (`14C`, recessed 1.00 mm into `02A` -> `04B` length UNCHANGED!)
    P["Piston_Escutcheon_Plate"] = parts["14C_Gold_Piston_Escutcheon_Plate"].translate([ESCUTCHEON_XC, Y_CAM, Z_DECK_TOP - ESCUTCHEON_POCKET_DEPTH + 0.06])

    # 6 Chunky Brass Quarter-Turn Bayonet Cam-Lock Bolts (turned 90-deg into locked position!)
    for idx, (bx, by) in enumerate(MAIN_BOLT_XYS):
        P[f"Main_Bolt_{idx+1}"] = _rot_z(_rot_x(parts["12_Gold_QuarterTurn_CamLock_Bolt"], 180.0), -90.0).translate([bx, by, Z_DECK_TOP + 4.20])
    for idx, (hx, hy) in enumerate(HOOD_BOLT_XYS):
        P[f"Hood_Bolt_{idx+1}"] = _rot_z(_rot_x(parts["12_Gold_QuarterTurn_CamLock_Bolt"], 180.0), -90.0).translate([hx, hy, Z_DECK_TOP + DECK_THICK + 4.20])

    cam_deg = -crank_deg * (24.0 / 18.0)

    # 1. Monolithic Wave Camshaft (`04A`) + 7 Steampunk Wave Pistons (`04B`)
    P["Monolithic_Wave_Camshaft"] = _rot_x(_rot_y(parts["04A_Gold_Monolithic_Wave_Camshaft"], +90.0), cam_deg).translate([DROP_SPUR_X, Y_CAM, Z_CAM])
    for i, cx in enumerate(CAM_XS):
        th_rad = math.radians(cam_deg + i * 60.0)
        dy_c = CAM_ECC * math.cos(th_rad)
        dz_c = CAM_ECC * math.sin(th_rad)
        y_touch = max(-2.90, min(+2.90, dy_c))
        z_cam_top = Z_CAM + dz_c + math.sqrt(max(0.0, CAM_R**2 - (y_touch - dy_c) ** 2))
        P[f"Wave_Piston_{i+1}"] = parts["04B_Gold_Steampunk_Wave_Piston"].translate([cx, Y_CAM, z_cam_top + 0.30])

    # 2. Monolithic Main Crank Shaft (`05`) + Victorian S-Curve Hand-Crank (`11A/B/C`)
    # `_rot_y(+90)` maps `+Z_print -> +X_assy` so Captive Handle Pin (`Z=0..41.6`) runs INWARD from `X=-159.35` straight THROUGH `11A` (`X=-125.4..-117.4`)!
    P["Monolithic_Crank_Shaft"] = _rot_x(_rot_y(parts["05_Gold_Monolithic_Main_Crank_Shaft"], +90.0), crank_deg).translate([DROP_SPUR_X, Y_CRANK, Z_CRANK])
    P["Victorian_Hand_Crank"] = _rot_x(_rot_y(parts["11A_Gold_Victorian_SCurve_HandCrank"], +90.0), crank_deg).translate([-125.40, Y_CRANK, Z_CRANK])
    m_grip_u = parts["11B_Gold_Turned_Crank_Grip"].translate([0.0, 22.0, 3.60])
    m_hpin_u = parts["11C_Gold_Captive_Handle_Pin"].translate([0.0, 22.0, 0.0])
    P["Turned_Crank_Grip"] = _rot_x(_rot_y(m_grip_u, +90.0), crank_deg).translate([-125.40 - 33.95, Y_CRANK, Z_CRANK])
    P["Captive_Handle_Pin"] = _rot_x(_rot_y(m_hpin_u, +90.0), crank_deg).translate([-125.40 - 33.95, Y_CRANK, Z_CRANK])

    # 3. 1-Piece Orrery Vertical Bevel-Spindle (`07A`) + Pierced Meridian Cradle (`09`) + Geared Side-Pinned 4-Ring Atom (`08`)!
    P["Orrery_Bevel_Spindle"] = _rot_z(_rot_x(parts["07A_Gold_Orrery_Bevel_Spindle"], 180.0), +crank_deg).translate([ORRERY_X, Y_CRANK, Z_CRANK + BEVEL_Z_MOUNT + 23.80])
    z_cradle = Z_HOOD_TOP + 2.50  # `88.00 mm` (`+0.80 mm` above collar `87.20` AND `+0.45 mm` above 07A round shoulder `87.55`!)
    P["Meridian_Cradle"] = _rot_z(parts["09_Gold_Steampunk_Meridian_Cradle"], +crank_deg).translate([ORRERY_X, Y_CRANK, z_cradle])

    rx90 = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=np.float64)
    ry90 = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], dtype=np.float64)
    cur_r = np.eye(3)
    unfolded = []
    for idx, mr in enumerate(gyro_rings):
        if idx > 0:
            cur_r = cur_r @ (ry90 if ["Y", "X", "Y"][idx - 1] == "Y" else rx90)
        v, t = qa.manifold_to_verts_tris(mr)
        vc = (v - np.array([0.0, 0.0, 6.80])) @ cur_r.T
        unfolded.append(_rot_z(_rot_x(qa.verts_tris_to_manifold(vc, t, name=f"ug4_{idx}"), 90.0), +crank_deg).translate([ORRERY_X, Y_CRANK, z_cradle + 54.00]))
    P["Geared_Atom_Globe"] = cp.batch_add(unfolded)

    # 4. 1-Piece Compound Rear Skyline Bevel-Spur (`06`) + Rear Skyline Watchmaker Gears (`07B`, `07C`) + Short Captive Brass Axle Pins (`07D`)!
    # `06` has rear journal `Z_print = 0..6.8`, `16T` spur `6.8..12.4`, bevel back `19.26` -> `_rot_x(+90)` maps `+Z_print -> -Y_assy`!
    P["Compound_Skyline_Drive"] = _rot_y(_rot_x(parts["06_Gold_Compound_Skyline_BevelSpur"], +90.0), +crank_deg).translate([SKY_IN_X, SKY_SPUR_Y1 + 6.80, Z_CRANK])
    P["Skyline_Crown_24T"] = _rot_y(_rot_x(parts["07B_Gold_Skyline_Crown_24T"], -90.0), -crank_deg * 16.0 / 24.0).translate([SKY_G2_XZ[0], SKY_SPUR_Y0, SKY_G2_XZ[1]])
    P["Skyline_Crown_20T"] = _rot_y(_rot_x(parts["07C_Gold_Skyline_Crown_20T"], -90.0), +crank_deg * 16.0 / 20.0).translate([SKY_G3_XZ[0], SKY_SPUR_Y0, SKY_G3_XZ[1]])
    # `_rot_x(-90)` maps `+Z_print -> +Y_assy`: cap sits IN FRONT at `Y = +39.0..+41.6`, barb snaps captive behind `02B` Rear Bridge (`+54.0..+55.4`)!
    P["Skyline_Axle_A"] = _rot_x(parts["07D_Gold_Skyline_Standoff_Axle"], -90.0).translate([SKY_G2_XZ[0], +39.00, SKY_G2_XZ[1]])
    P["Skyline_Axle_B"] = _rot_x(parts["07D_Gold_Skyline_Standoff_Axle"], -90.0).translate([SKY_G3_XZ[0], +39.00, SKY_G3_XZ[1]])
    return P


def build_and_verify_v4(out_root: Path | None = None) -> dict[str, Any]:
    drive_root = find_drive_root()
    model_dir = out_root or (drive_root / "04_MakerWorld_Models" / MODEL_SLUG)
    for sub in ("02_Paint_And_Finish_Concepts", "04_Blender_Working", "05_Final_STL_Under500k", "06_Bambu_3MF_Profile", "08_Build_Guide"):
        (model_dir / sub).mkdir(parents=True, exist_ok=True)
    stl_dir = model_dir / "05_Final_STL_Under500k"
    tmf_dir = model_dir / "06_Bambu_3MF_Profile"

    for old_stl in stl_dir.glob("MW_229_*.stl"):
        old_stl.unlink(missing_ok=True)

    print(f"[MW_229 v4 — Victorian Steampunk Science Automaton] Building all solids -> {model_dir}")
    parts: dict[str, mf.Manifold] = {}

    parts["01_Navy_Steampunk_Boiler_Chassis"] = qa.ground_manifold(build_part01_steampunk_boiler_chassis(), center_xy=False)
    # Flip `02A` UPSIDE-DOWN so smooth top desk surface prints dead-flat on `Z = 0`!
    m_02a_assy = build_part02a_upper_clamshell_deck()
    parts["02A_Navy_Upper_Clamshell_Bearing_Deck"] = qa.ground_manifold(_rot_x(m_02a_assy, 180.0), center_xy=False)
    parts["02B_Navy_Steampunk_Gearbox_Hood"] = qa.ground_manifold(build_part02b_steampunk_gearbox_hood(), center_xy=False)
    plaques_built = build_v4_swave_plaques()
    parts.update(plaques_built)
    # Flip `03_Sign` FLAT ON ITS BACK (`_rot_x(-90)` -> `Y_back` on `Z_print = 0`, all front steampunk rivets & drop-in pockets UP!)
    m_03_assy = build_part03_steampunk_sign_housing(plaques_built)
    parts["03_Navy_Steampunk_Sign_Housing"] = qa.ground_manifold(_rot_x(m_03_assy, -90.0), center_xy=False)

    parts["04A_Gold_Monolithic_Wave_Camshaft"] = qa.ground_manifold(build_part04a_monolithic_wave_camshaft(), center_xy=False)
    parts["04B_Gold_Steampunk_Wave_Piston"] = qa.ground_manifold(build_part04b_steampunk_wave_piston(), center_xy=False)
    parts["05_Gold_Monolithic_Main_Crank_Shaft"] = qa.ground_manifold(build_part05_monolithic_main_crank_shaft(), center_xy=False)
    parts["06_Gold_Compound_Skyline_BevelSpur"] = qa.ground_manifold(build_part06_compound_skyline_bevel_spur(), center_xy=False)
    parts["07A_Gold_Orrery_Bevel_Spindle"] = qa.ground_manifold(build_part07a_orrery_bevel_spindle(), center_xy=False)
    parts.update(build_skyline_gears_and_axles())

    gyro_rings, m_gyro = build_part08_steampunk_geared_sidepin_atom()
    parts["08_Gold_Steampunk_Geared_SidePin_Atom_Gyro"] = qa.ground_manifold(m_gyro, center_xy=False)
    parts["09_Gold_Steampunk_Meridian_Cradle"] = qa.ground_manifold(build_part09_steampunk_meridian_cradle(), center_xy=False)

    m_cage, m_cup = build_part10_tesla_cellular_lab_cup()
    parts["10A_Gold_Tesla_Cellular_Lab_Cage"] = qa.ground_manifold(m_cage, center_xy=False)
    parts["10B_Navy_Hex_Inner_Pen_Cup"] = qa.ground_manifold(m_cup, center_xy=False)
    parts["10C_Navy_Cup_Bayonet_Hub"] = qa.ground_manifold(build_part10c_cup_bayonet_hub(), center_xy=False)

    parts["14A_Console_Pressure_Gauge"] = qa.ground_manifold(build_part14a_console_pressure_gauge(), center_xy=True)
    parts["14B_Console_Gear_Window"] = qa.ground_manifold(build_part14b_console_gear_window(), center_xy=True)
    parts["14C_Gold_Piston_Escutcheon_Plate"] = qa.ground_manifold(build_part14c_piston_escutcheon_plate(), center_xy=False)

    m_crk, m_grp, m_hpn = build_part11_victorian_hand_crank_and_grip()
    parts["11A_Gold_Victorian_SCurve_HandCrank"] = qa.ground_manifold(m_crk, center_xy=False)
    parts["11B_Gold_Turned_Crank_Grip"] = qa.ground_manifold(m_grp, center_xy=False)
    parts["11C_Gold_Captive_Handle_Pin"] = qa.ground_manifold(m_hpn, center_xy=False)
    parts["12_Gold_QuarterTurn_CamLock_Bolt"] = qa.ground_manifold(build_quarter_turn_camlock_bolt(), center_xy=False)

    # Export & Audit Every Watertight STL
    part_reports: list[dict[str, Any]] = []
    stl_paths: dict[str, Path] = {}
    for key, m_solid in parts.items():
        sp_path = stl_dir / f"{MODEL_CODE}_{key}.stl"
        qa.write_binary_stl(m_solid, sp_path, header_text=f"CosplayDad3D {MODEL_CODE} v4 Steampunk {key}")
        stl_paths[key] = sp_path
        exp_isl = 4 if "SidePin_Atom" in key else 1
        rep = qa.audit_part_stl(sp_path, expected_islands=exp_isl, min_tris=300, max_tris=480000, min_unique_normals=30, max_dim_xy=248.0, max_dim_z=248.0, min_bed_area_mm2=25.0)
        print(f"  [STL] {sp_path.name}: {rep['dims_mm']} mm | isl={rep['islands']} | oh={rep['steep_overhang_pct']}% | bed={rep['bed_contact_area_mm2']} -> {'PASS' if rep['passed'] else rep['errors']}")
        part_reports.append(rep)

    # Exhaustive Static + 360-Deg Dynamic Kinematic Audit
    print("\n  [360-DEG KINEMATIC AUDIT] Checking ALL static pairs + full 360-deg dynamic sweeps...")
    P0 = assemble_v4_at_angle(parts, gyro_rings, crank_deg=0.0)
    lbls = list(P0.keys())
    issues: list[str] = []
    for i in range(len(lbls)):
        for j in range(i + 1, len(lbls)):
            a, b = lbls[i], lbls[j]
            ba, bb = P0[a].bounding_box(), P0[b].bounding_box()
            if ba[3] < bb[0] or bb[3] < ba[0] or ba[4] < bb[1] or bb[4] < ba[1] or ba[5] < bb[2] or bb[5] < ba[2]:
                continue
            ov = float((P0[a] ^ P0[b]).volume())
            if ov > 1e-3:
                issues.append(f"STATIC @ 0deg: {a} <-> {b} ov={ov:.3f} mm^3")
                print(f"    [FAIL] {issues[-1]}")
    if not issues:
        print(f"    [PASS] 0 static collisions across all {len(lbls)*(len(lbls)-1)//2} pairs @ 0 deg!")

    for label, a_k, b_k in [
        ("Drop Spur (Crank 24T <-> Cam 18T)", "Monolithic_Crank_Shaft", "Monolithic_Wave_Camshaft"),
        ("Bevel #1 (Crank <-> Orrery Spindle)", "Monolithic_Crank_Shaft", "Orrery_Bevel_Spindle"),
        ("Bevel #2 (Crank <-> Compound Skyline)", "Monolithic_Crank_Shaft", "Compound_Skyline_Drive"),
        ("Skyline Mesh A (Compound 16T <-> 24T)", "Compound_Skyline_Drive", "Skyline_Crown_24T"),
        ("Skyline Mesh B (24T <-> 20T)", "Skyline_Crown_24T", "Skyline_Crown_20T"),
        ("Wave Camshaft <-> Boiler Chassis", "Monolithic_Wave_Camshaft", "Boiler_Chassis"),
        ("Wave Camshaft <-> Clamshell Deck", "Monolithic_Wave_Camshaft", "Clamshell_Deck"),
        ("Crank Shaft <-> Boiler Chassis", "Monolithic_Crank_Shaft", "Boiler_Chassis"),
        ("Crank Shaft <-> Gearbox Hood", "Monolithic_Crank_Shaft", "Gearbox_Hood"),
        ("Compound Skyline <-> Gearbox Hood", "Compound_Skyline_Drive", "Gearbox_Hood"),
        ("Orrery Spindle <-> Gearbox Hood", "Orrery_Bevel_Spindle", "Gearbox_Hood"),
        ("Wave Piston 1 <-> Camshaft", "Wave_Piston_1", "Monolithic_Wave_Camshaft"),
        ("Wave Piston 1 <-> Clamshell Deck", "Wave_Piston_1", "Clamshell_Deck"),
        ("Wave Piston 1 <-> Piston Escutcheon Plate", "Wave_Piston_1", "Piston_Escutcheon_Plate"),
        ("Wave Piston 4 <-> Piston Escutcheon Plate", "Wave_Piston_4", "Piston_Escutcheon_Plate"),
        ("Turned Grip <-> Crank & Boiler", "Turned_Crank_Grip", "Boiler_Chassis"),
        ("Geared Atom <-> Meridian Cradle", "Geared_Atom_Globe", "Meridian_Cradle"),
        ("Geared Atom <-> Sign Housing", "Geared_Atom_Globe", "Sign_Housing"),
    ]:
        max_ov = 0.0
        for deg in range(0, 360, 30):
            Pd = assemble_v4_at_angle(parts, gyro_rings, crank_deg=float(deg))
            max_ov = max(max_ov, float((Pd[a_k] ^ Pd[b_k]).volume()))
        ok = max_ov < 1e-3
        print(f"    [{'PASS' if ok else 'FAIL'}] 360-deg {label}: max_ov = {max_ov:.4f} mm^3")
        if not ok:
            issues.append(f"360-deg {label}: max_ov={max_ov:.4f} mm^3")

    min_grip_z = min(assemble_v4_at_angle(parts, gyro_rings, crank_deg=float(d))["Turned_Crank_Grip"].bounding_box()[2] for d in range(0, 360, 15))
    print(f"    [ERGONOMICS] Victorian Crank Turned Grip Lowest Z Above Desk (360-deg min): {min_grip_z:.2f} mm ({min_grip_z/25.4:.2f} in)!")

    # Pack Native 4-Plate Bambu Studio `.3mf` with Smart Build-Plate-Only Tree Supports ONLY on parts that benefit!
    from build_mw100_bambu_3mf import build_native_multiplate_3mf, pack_group_onto_plates

    SUPPORT_TREE_BP = {"enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1", "support_threshold_angle": "32"}
    NO_SUPPORT = {"enable_support": "0"}
    PARTS_NEEDING_TREE = {
        "02B_Navy_Steampunk_Gearbox_Hood",
        "06_Gold_Compound_Skyline_BevelSpur",
        "09_Gold_Steampunk_Meridian_Cradle",
    }
    PARTS_NEEDING_BRIM = {
        "04A_Gold_Monolithic_Wave_Camshaft",
        "04B_Gold_Steampunk_Wave_Piston",
        "06_Gold_Compound_Skyline_BevelSpur",
        "07A_Gold_Orrery_Bevel_Spindle",
    }

    def _ents(items: list[tuple[str, str]]) -> list[tuple[Path, str, float, float, dict[str, str]]]:
        res = []
        for k, lbl in items:
            p = stl_paths[k]
            b = trimesh.load_mesh(str(p), force="mesh").bounds
            opts = dict(SUPPORT_TREE_BP if k in PARTS_NEEDING_TREE else NO_SUPPORT)
            if k in PARTS_NEEDING_BRIM:
                opts["brim_type"] = "outer_only"
                opts["brim_width"] = "5"
            res.append((p, lbl, float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1]), opts))
        return res

    plate1_items = [
        ("01_Navy_Steampunk_Boiler_Chassis", "01_Navy_Steampunk_Boiler_Chassis"),
        ("02A_Navy_Upper_Clamshell_Bearing_Deck", "02A_Navy_Upper_Clamshell_Bearing_Deck"),
    ]
    plate2_items = [
        ("02B_Navy_Steampunk_Gearbox_Hood", "02B_Navy_Steampunk_Gearbox_Hood"),
        ("03_Navy_Steampunk_Sign_Housing", "03_Navy_Steampunk_Sign_Housing"),
        ("10B_Navy_Hex_Inner_Pen_Cup", "10B_Navy_Hex_Inner_Pen_Cup"),
        ("10C_Navy_Cup_Bayonet_Hub", "10C_Navy_Cup_Bayonet_Hub"),
    ]
    plate3_items = [
        ("10A_Gold_Tesla_Cellular_Lab_Cage", "10A_Gold_Tesla_Cellular_Lab_Cage"),
        ("08_Gold_Steampunk_Geared_SidePin_Atom_Gyro", "08_Gold_Steampunk_Geared_SidePin_Atom_Gyro"),
        ("09_Gold_Steampunk_Meridian_Cradle", "09_Gold_Steampunk_Meridian_Cradle"),
        ("14C_Gold_Piston_Escutcheon_Plate", "14C_Gold_Piston_Escutcheon_Plate"),
        ("04A_Gold_Monolithic_Wave_Camshaft", "04A_Gold_Monolithic_Wave_Camshaft"),
        ("05_Gold_Monolithic_Main_Crank_Shaft", "05_Gold_Monolithic_Main_Crank_Shaft"),
        ("06_Gold_Compound_Skyline_BevelSpur", "06_Gold_Compound_Skyline_BevelSpur"),
        ("07A_Gold_Orrery_Bevel_Spindle", "07A_Gold_Orrery_Bevel_Spindle"),
        ("07B_Gold_Skyline_Crown_24T", "07B_Gold_Skyline_Crown_24T"),
        ("07C_Gold_Skyline_Crown_20T", "07C_Gold_Skyline_Crown_20T"),
        ("07D_Gold_Skyline_Standoff_Axle", "07D_Gold_Skyline_Standoff_Axle_A"),
        ("07D_Gold_Skyline_Standoff_Axle", "07D_Gold_Skyline_Standoff_Axle_B"),
        ("11A_Gold_Victorian_SCurve_HandCrank", "11A_Gold_Victorian_SCurve_HandCrank"),
        ("11B_Gold_Turned_Crank_Grip", "11B_Gold_Turned_Crank_Grip"),
        ("11C_Gold_Captive_Handle_Pin", "11C_Gold_Captive_Handle_Pin"),
    ]
    for idx in range(1, 8):
        plate3_items.append(("04B_Gold_Steampunk_Wave_Piston", f"04B_Gold_Steampunk_Wave_Piston_{idx}"))
    for idx in range(1, 7):
        plate3_items.append(("12_Gold_QuarterTurn_CamLock_Bolt", f"12_Gold_QuarterTurn_CamLock_Bolt_{idx}"))

    plate4_items = [
        ("13A_Plaque_MISS_ZEPP_Wave_Crest", "13A_Plaque_MISS_ZEPP_Wave_Crest"),
        ("13B_Subtitle_TeamVelocity_7thGradeScience", "13B_Subtitle_TeamVelocity_7thGradeScience"),
        ("14A_Console_Pressure_Gauge", "14A_Console_Pressure_Gauge"),
        ("14B_Console_Gear_Window", "14B_Console_Gear_Window"),
    ]

    plates = []
    plates.extend(pack_group_onto_plates("Plate 1 - Navy Boiler Chassis & Clamshell Deck", COLOR_NAVY_HEX, 1, _ents(plate1_items), margin=5.0, gap=4.5))
    plates.extend(pack_group_onto_plates("Plate 2 - Navy Hood, Sign, Hex Cup & Bayonet Hub", COLOR_NAVY_HEX, 1, _ents(plate2_items), margin=5.5, gap=5.0))
    plates.extend(pack_group_onto_plates("Plate 3 - Brass Rotors, Atom, Escutcheon & Tesla Cup", COLOR_GOLD_HEX, 2, _ents(plate3_items), margin=4.5, gap=3.5))
    plates.extend(pack_group_onto_plates("Plate 4 - Flat 3.6mm Swap Banners & Front Consoles", COLOR_NAVY_HEX, 1, _ents(plate4_items), margin=8.0, gap=7.0))

    print(f"\n  [3MF] Total packed plates = {len(plates)}")
    if len(plates) <= 4:
        out_3mf = tmf_dir / f"{MODEL_CODE}_Miss_Zepp_Clockwork_Velocity_Orrery_MultiPlate.3mf"
        build_native_multiplate_3mf(plates, [COLOR_NAVY_HEX, COLOR_GOLD_HEX], out_3mf, "Miss Zepp Steampunk Science Automaton v5.0")
        print(f"  [3MF] Wrote Native {len(plates)}-Plate Bambu Studio 3MF -> {out_3mf}")
    else:
        issues.append(f"Plate count {len(plates)} > 4!")

    print(f"\n  >>> v4 TOTAL ISSUES: {len(issues)}")
    for it in issues:
        print("      -", it)
    return {"issues": issues, "all_parts_passed": all(r["passed"] for r in part_reports)}


if __name__ == "__main__":
    res = build_and_verify_v4()
    if res["issues"] or not res["all_parts_passed"]:
        sys.exit(1)
