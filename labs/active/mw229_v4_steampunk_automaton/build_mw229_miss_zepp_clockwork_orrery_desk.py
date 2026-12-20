#!/usr/bin/env python3
"""
MW_229 — Miss Zepp "Team Velocity" Kinetic Clockwork Orrery & Science Desk Station (v2 — PLA Tough Audited!)
============================================================================================================
Full 360-degree dynamic sweep & Bambu Lab PLA Tough DFM-hardened CAD generator.

Engineering Upgrades (v2 — Verified 0 Collisions Across All 231 Static Pairs & All 360-deg Dynamic Sweeps):
  1. Concentric 360-Deg Rotating Octagonal Pen Cup (`G5` @ `+81.5, +4.0`, `R_max = 34.6 mm`):
     - Protruding side handle removed (impossible to spin 360 deg next to banner); replaced with
       8 tactile knurled grip flutes around the top & bottom Gold Cage rims + wide Ø56 mm deck
       thrust ring underneath so loaded pens/scissors never tip or bind!
  2. Concentric 360-Deg Orbiting Orrery Turret & 4-Ring Atom Gyro (`G1` @ `-85.5, +8.03`, `cx_off = 0.0`):
     - Ø58.0 mm Print-in-Place 4-Ring Atom/Armillary Gyro with **PLA Tough `0.38 mm` trunnion gap**
       and `0.72 mm` spherical inter-ring gap (`0` stuck rings in Bambu PLA Tough!).
     - Slim Ø25.6 mm lower column clears Left Wind-Up Key & Velocity Arrow across full 360 deg;
       upper Ø62.4 mm crescent cradle clears Banner Wall (`+3.3 mm`) and Back Wheels (`+6.7 mm`) at all 360 deg!
  3. Zero-Bind Left Vintage Wind-Up Key (`GK` @ `-111.5, -14.15`):
     - Compact 26 mm wide `<= 42-deg` Gothic arch key bow (`< 1%` overhang!), clearing Velocity Arrow
       by `> 10 mm` and Orrery Stem by `> 8 mm` through full 360-deg rotation!
  4. Compliant PLA Tough `CLICK / SILENT` Rear Slide Switch (`04G`):
     - Entire slider sits cleanly beneath the upper deck (`2.9 mm` vertical clearance); rear finger tab
       stays behind the deck edge in BOTH `SILENT` and `CLICK` positions; compliant side-leaf detent
       spring clicks crisply into recessed wall notches with zero binding!
  5. Stepped Front Whiteboard Marker Terrace (`244 x 116 mm` monolithic plinth):
     - Front Expo marker groove sits cleanly ahead of the 3 Front Clockwork Gallery Windows with
       a solid bulkhead wall between them (zero window-roof breakthrough!).
  6. Bold 2-Line Stacked S-Wave Subtitle Banner (`TEAM VELOCITY` / `7TH GRADE SCIENCE`):
     - Every letter stroke is `>= 0.80 mm` wide (`2+` perimeters on a `0.40 mm` nozzle in PLA Tough!).
  7. Friction-Free Rear Escapement Wheels (`20T` & `16T`) + Snug Tapered Diamond Snap Pins:
     - `0.38 mm` radial spin clearance, `0.40 mm` axial play, built-in rear wall spacer bosses,
       and `0.09 mm` PLA Tough friction press-fit diamond pin tips!
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import argparse
import datetime
import json
import math
from pathlib import Path
import sys
import tempfile
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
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
import cosplaydad_maker_mark as maker_mark
from path_config import find_drive_root

MODEL_CODE = "MW_229"
MODEL_SLUG = "MW_229_Miss_Zepp_Clockwork_Velocity_Orrery_Desk_Station"

COLOR_NAVY_HEX = "#1B3258"
COLOR_GOLD_HEX = "#D8AF45"
COLOR_NAVY_RGB = (27, 50, 88)
COLOR_GOLD_RGB = (216, 175, 69)

FONT_SERIF_BOLD = str(Path(r"C:\Windows\Fonts\georgiab.ttf"))
FONT_SANS_BOLD = str(Path(r"C:\Windows\Fonts\ariblk.ttf"))

# ==============================================================================
# Master Kinematic Coordinates & Bambu Lab PLA Tough Gear Constants (m = 2.00 mm)
# ==============================================================================
MOD = 2.00
PRESSURE_DEG = 20.0
CENTER_SLACK_MM = 0.18   # Extra center margin for smooth 6-gear PLA Tough spin
FLANK_INSET_2D = 0.145   # Yields ~0.37 mm 3D normal tooth backlash across full 360 deg!

# Exact geometrically linked gear centers on 244.0 x 116.0 mm plinth (X in [-122, +122], Y in [-58, +58])
_P5 = (+81.500, +4.000)
_C45 = 32.0 + 20.0 + CENTER_SLACK_MM  # 52.18
_Y4 = -20.000
_P4 = (_P5[0] - math.sqrt(_C45**2 - (_Y4 - _P5[1]) ** 2), _Y4)

_C34 = 20.0 + 24.0 + CENTER_SLACK_MM  # 44.18
_Y3 = -18.000
_P3 = (_P4[0] - math.sqrt(_C34**2 - (_Y3 - _P4[1]) ** 2), _Y3)

_C23 = 24.0 + 22.0 + CENTER_SLACK_MM  # 46.18
_Y2 = -15.000
_P2 = (_P3[0] - math.sqrt(_C23**2 - (_Y2 - _P3[1]) ** 2), _Y2)

_C12 = 22.0 + 16.0 + CENTER_SLACK_MM  # 38.18
_X1 = -85.500
_P1 = (_X1, _P2[1] + math.sqrt(_C12**2 - (_X1 - _P2[0]) ** 2))

_C1K = 16.0 + 18.0 + CENTER_SLACK_MM  # 34.18
_XK = -111.500
_PK = (_XK, _P1[1] - math.sqrt(_C1K**2 - (_XK - _P1[0]) ** 2))

GEAR_SPECS: dict[str, dict[str, Any]] = {
    "G5": {"z": 32, "xy": _P5, "role": "PenCup_Carousel_32T"},
    "G4": {"z": 20, "xy": _P4, "role": "FrontRight_Idler_20T"},
    "G3": {"z": 24, "xy": _P3, "role": "Center_Master_24T"},
    "G2": {"z": 22, "xy": _P2, "role": "FrontLeft_Idler_22T"},
    "G1": {"z": 16, "xy": _P1, "role": "Orrery_Turret_16T"},
    "GK": {"z": 18, "xy": _PK, "role": "Left_ThumbDrive_18T"},
}

PLINTH_W = 244.0
PLINTH_D = 116.0
FLOOR_H = 4.60
GEAR_Z0 = 5.40       # Low-friction thrust washer height = 0.80 mm above floor
GEAR_BODY_H = 7.20   # Gear bodies sit Z_assy = 5.65 .. 12.85 mm (0.25 mm axial air gap)
LOWER_WALL_H = 15.60
UPPER_DECK_Z0 = 15.60
UPPER_DECK_H = 4.80  # Upper deck top = Z_assy = 20.40 mm

# Bambu PLA Tough Journal Tolerances (0.35 mm radial clearance = silky free spin!)
AXLE_R = 4.30        # Ø8.60 mm Navy axles
GEAR_BORE_R = 4.65   # Ø9.30 mm Gold gear bores -> 0.35 mm radial clearance!

CORNER_POSTS_XY = [
    (-108.0, +46.0),
    (+108.0, +46.0),
    (-88.0, -34.0),
    (+108.0, -34.0),
]

# Banner Riser & S-Wave Plaques (`X in [-51.0, +42.0]`, centered at `X = -4.5`, width `93.0 mm`)
BANNER_XC = -4.50
BANNER_SPAN = 93.00
PLAQUE_LEN = 88.00
SUB_Z0, SUB_Z1 = 19.20, 36.80   # 17.60 mm tall 2-line stacked subtitle (`Z_assy = 34.80 .. 52.40`)
MAIN_Z0, MAIN_Z1 = 41.60, 65.60 # 24.00 mm tall main MISS ZEPP banner (`Z_assy = 57.20 .. 81.20`)

# Upper Crest Rear Escapement Wheels (`20T` & `16T`, C = 36.18 mm, centered cleanly behind banner!)
ESCAPEMENT_A_XZ = (-25.50, 79.50)             # 20T (Ra = 21.6 -> X_min = -47.1, clears Orrery -54.3 by +7.2 mm!)
ESCAPEMENT_B_XZ = (-25.50 + 36.18, 79.50)     # 16T (Ra = 17.6 -> X_max = +28.3, clears Pen Cup +46.9 by +18.6 mm!)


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
    if not polys:
        raise RuntimeError(f"Expected Polygon, got {type(geom)}")
    return orient(max(polys, key=lambda g: g.area), sign=1.0)


def shapely_to_cross_section(geom: Any, min_area: float = 0.06) -> mf.CrossSection:
    polys: list[Polygon] = []
    if isinstance(geom, Polygon):
        polys = [geom]
    elif hasattr(geom, "geoms"):
        polys = [g for g in geom.geoms if isinstance(g, Polygon)]
    loops: list[list[tuple[float, float]]] = []
    for p in polys:
        if p.is_empty or p.area < min_area:
            continue
        p_ccw = orient(p, sign=1.0)
        ext = [(float(x), float(y)) for x, y in p_ccw.exterior.coords[:-1]]
        if len(ext) >= 3:
            loops.append(ext)
        for hole in p_ccw.interiors:
            h_pts = [(float(x), float(y)) for x, y in hole.coords[:-1]]
            hp = Polygon(h_pts)
            if hp.area >= min_area:
                hp_cw = orient(hp, sign=-1.0)
                loops.append([(float(x), float(y)) for x, y in hp_cw.exterior.coords[:-1]])
    if not loops:
        raise RuntimeError("Empty CrossSection from Shapely geometry")
    return mf.CrossSection(loops)


def extrude_shapely(
    geom: Any,
    height: float,
    chamfer_bot: float = 0.0,
    chamfer_top: float = 0.0,
) -> mf.Manifold:
    if chamfer_bot <= 0.0 and chamfer_top <= 0.0:
        return shapely_to_cross_section(geom).extrude(float(height))

    parts: list[mf.Manifold] = []
    z_a = chamfer_bot
    z_b = height - chamfer_top
    if z_b > z_a:
        parts.append(shapely_to_cross_section(geom).extrude(z_b - z_a).translate([0.0, 0.0, z_a]))
    n_steps = 5
    if chamfer_bot > 0.0:
        dz = chamfer_bot / n_steps
        for i in range(n_steps):
            inset = chamfer_bot * (1.0 - (i + 0.5) / n_steps)
            g_in = geom.buffer(-inset, join_style=2)
            if not g_in.is_empty:
                parts.append(shapely_to_cross_section(g_in).extrude(dz + 0.01).translate([0.0, 0.0, i * dz]))
    if chamfer_top > 0.0:
        dz = chamfer_top / n_steps
        for i in range(n_steps):
            inset = chamfer_top * ((i + 0.5) / n_steps)
            g_in = geom.buffer(-inset, join_style=2)
            if not g_in.is_empty:
                z0 = z_b + i * dz - 0.01
                h_s = (height - z0) if i == n_steps - 1 else (dz + 0.01)
                parts.append(shapely_to_cross_section(g_in).extrude(h_s).translate([0.0, 0.0, z0]))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def revolve_profile_z(rz_pts: list[tuple[float, float]], n_theta: int = 128, name: str = "rev") -> mf.Manifold:
    pts = [(float(r), float(z)) for r, z in rz_pts]
    area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area2 < 0.0:
        pts = list(reversed(pts))

    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    ct, st = np.cos(thetas), np.sin(thetas)
    verts_list: list[tuple[float, float, float]] = []
    ring_indices: list[np.ndarray] = []

    for r, z in pts:
        if r <= 1e-7:
            idx = len(verts_list)
            verts_list.append((0.0, 0.0, z))
            ring_indices.append(np.full(n_theta, idx, dtype=np.int64))
        else:
            base = len(verts_list)
            for k in range(n_theta):
                verts_list.append((float(r * ct[k]), float(r * st[k]), z))
            ring_indices.append(np.arange(base, base + n_theta, dtype=np.int64))

    tris_list: list[np.ndarray] = []
    for i in range(len(pts)):
        ia = ring_indices[i]
        ib = ring_indices[(i + 1) % len(pts)]
        a_ax = ia[0] == ia[1]
        b_ax = ib[0] == ib[1]
        if a_ax and b_ax:
            continue
        ia_n = np.roll(ia, -1)
        ib_n = np.roll(ib, -1)
        if a_ax:
            tris_list.append(np.stack([ia, ib_n, ib], axis=1))
        elif b_ax:
            tris_list.append(np.stack([ia, ia_n, ib], axis=1))
        else:
            tris_list.append(np.stack([ia, ia_n, ib_n], axis=1))
            tris_list.append(np.stack([ia, ib_n, ib], axis=1))

    return qa.verts_tris_to_manifold(
        np.asarray(verts_list, dtype=np.float64),
        np.concatenate(tris_list, axis=0).astype(np.int64),
        name=name,
    )


def _load_maker_mark_cutter_at_z0(shield_width_mm: float = 28.0, max_depth_mm: float = 0.72) -> mf.Manifold:
    with tempfile.TemporaryDirectory(prefix="mw229_mark_") as td:
        tmp_stl = Path(td) / "shield_cutter.stl"
        maker_mark.write_vgroove_cutter_stl(
            tmp_stl, kind="full", shield_width_mm=shield_width_mm, max_depth_mm=max_depth_mm, grid_step_mm=0.12
        )
        tm = trimesh.load_mesh(str(tmp_stl), force="mesh")
        m_raw = qa.verts_tris_to_manifold(
            np.asarray(tm.vertices, dtype=np.float64),
            np.asarray(tm.faces, dtype=np.int64),
            name="cosplaydad_shield_cutter",
        )
    return _rot_x(m_raw, 180.0)


def rounded_rect_poly(w: float, d: float, r: float, cx: float = 0.0, cy: float = 0.0) -> Polygon:
    box = Polygon(
        [
            (cx - 0.5 * w + r, cy - 0.5 * d + r),
            (cx + 0.5 * w - r, cy - 0.5 * d + r),
            (cx + 0.5 * w - r, cy + 0.5 * d - r),
            (cx - 0.5 * w + r, cy + 0.5 * d - r),
        ]
    )
    return _largest_polygon(box.buffer(r, quad_segs=24))


def regular_ngon_poly(n: int, r_circum: float, rot_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0) -> Polygon:
    angs = [math.radians(rot_deg + k * 360.0 / n) for k in range(n)]
    return Polygon([(cx + r_circum * math.cos(a), cy + r_circum * math.sin(a)) for a in angs])


# ==============================================================================
# True 20-Deg Involute Astronomical Spoked Gear Builder (PLA Tough Tuned)
# ==============================================================================
def build_involute_spur_2d(
    n_teeth: int,
    module: float = MOD,
    pressure_deg: float = PRESSURE_DEG,
    addendum_factor: float = 0.80,
    dedendum_factor: float = 1.04,
    flank_inset: float = FLANK_INSET_2D,
) -> Polygon:
    alpha = math.radians(pressure_deg)
    r_p = 0.5 * module * n_teeth
    r_b = r_p * math.cos(alpha)
    r_a = r_p + addendum_factor * module
    r_f = r_p - dedendum_factor * module
    inv_alpha = math.tan(alpha) - alpha
    half_tooth_ang = math.pi / (2.0 * n_teeth) + inv_alpha

    r_start = max(r_f, r_b)
    radii = np.linspace(r_start, r_a, 18)
    flank_lo: list[tuple[float, float]] = []
    if r_f < r_b:
        flank_lo.append((r_f * math.cos(-half_tooth_ang), r_f * math.sin(-half_tooth_ang)))
    for r in radii:
        phi = math.acos(min(1.0, r_b / r))
        inv_phi = math.tan(phi) - phi
        ang = -(half_tooth_ang - inv_phi)
        flank_lo.append((r * math.cos(ang), r * math.sin(ang)))

    ang_top = half_tooth_ang - (math.tan(math.acos(min(1.0, r_b / r_a))) - math.acos(min(1.0, r_b / r_a)))
    top_land = [(r_a * math.cos(a), r_a * math.sin(a)) for a in np.linspace(-ang_top, ang_top, 5)[1:-1]]
    flank_hi = [(x, -y) for x, y in reversed(flank_lo)]
    one_tooth = flank_lo + top_land + flank_hi

    pitch_ang = 2.0 * math.pi / n_teeth
    ang_root_end = half_tooth_ang if r_f < r_b else (
        half_tooth_ang - (math.tan(math.acos(min(1.0, r_b / r_start))) - math.acos(min(1.0, r_b / r_start)))
    )
    root_arc = [(r_f * math.cos(a), r_f * math.sin(a)) for a in np.linspace(ang_root_end, pitch_ang - ang_root_end, 6)[1:-1]]
    sector = one_tooth + root_arc

    pts_all: list[tuple[float, float]] = []
    for k in range(n_teeth):
        th = k * pitch_ang
        ct, st = math.cos(th), math.sin(th)
        for x, y in sector:
            pts_all.append((x * ct - y * st, x * st + y * ct))

    raw_poly = _largest_polygon(Polygon(pts_all).buffer(0.0))
    return _largest_polygon(
        raw_poly.buffer(-flank_inset, join_style=1, quad_segs=12)
        .buffer(-0.18, join_style=1, quad_segs=12)
        .buffer(+0.18, join_style=1, quad_segs=12)
    )


def build_spoked_clockwork_gear_manifold(
    n_teeth: int,
    thickness: float = GEAR_BODY_H,
    bore_r: float = GEAR_BORE_R,
    n_spokes: int = 5,
    phase_deg: float = 0.0,
    module: float = MOD,
    add_hub_boss: bool = True,
) -> mf.Manifold:
    outer_poly = build_involute_spur_2d(n_teeth, module=module)
    if abs(phase_deg) > 1e-6:
        outer_poly = affinity.rotate(outer_poly, phase_deg, origin=(0.0, 0.0))

    r_f = 0.5 * module * n_teeth - 1.04 * module
    r_rim_in = r_f - 2.60
    r_hub_out = max(bore_r + 3.40, 8.20)

    gear_2d: Any = outer_poly
    if r_rim_in > r_hub_out + 2.50 and n_spokes >= 3:
        annulus = Point(0.0, 0.0).buffer(r_rim_in, quad_segs=48).difference(
            Point(0.0, 0.0).buffer(r_hub_out, quad_segs=36)
        )
        spokes = []
        spoke_w = max(3.0, 0.14 * r_rim_in)
        for k in range(n_spokes):
            ang = k * 360.0 / n_spokes + phase_deg
            bar = Polygon([(0.0, -0.5 * spoke_w), (r_rim_in + 1.5, -0.5 * spoke_w), (r_rim_in + 1.5, +0.5 * spoke_w), (0.0, +0.5 * spoke_w)])
            spokes.append(affinity.rotate(bar, ang, origin=(0.0, 0.0)))
        windows = annulus.difference(unary_union(spokes)).buffer(-0.45, join_style=1).buffer(+0.45, join_style=1)
        gear_2d = gear_2d.difference(windows)

    if bore_r > 0.05:
        gear_2d = gear_2d.difference(Point(0.0, 0.0).buffer(bore_r, quad_segs=48))

    # 0.55 mm bottom chamfer eliminates PLA Tough elephant-foot tooth binding!
    m_gear = extrude_shapely(gear_2d, thickness, chamfer_bot=0.55, chamfer_top=0.45)

    if add_hub_boss and bore_r > 0.05:
        hub_ring = Point(0.0, 0.0).buffer(bore_r + 2.60, quad_segs=48).difference(
            Point(0.0, 0.0).buffer(bore_r + 0.35, quad_segs=48)
        )
        m_hub = extrude_shapely(hub_ring, thickness + 0.45)
        m_gear = m_gear + m_hub
    return m_gear


def compute_meshed_gear_phases() -> dict[str, float]:
    phases: dict[str, float] = {"G5": 0.0}
    for parent, child in [("G5", "G4"), ("G4", "G3"), ("G3", "G2"), ("G2", "G1"), ("G1", "GK")]:
        zp, zc = GEAR_SPECS[parent]["z"], GEAR_SPECS[child]["z"]
        xp, yp = GEAR_SPECS[parent]["xy"]
        xc, yc = GEAR_SPECS[child]["xy"]
        beta_deg = math.degrees(math.atan2(yc - yp, xc - xp))
        ph_p = phases[parent]
        ph_c = (beta_deg + 180.0) + (beta_deg - ph_p) * (zp / float(zc)) - (180.0 / float(zc))
        phases[child] = ph_c % (360.0 / zc)
    return phases


# ==============================================================================
# Part 01: Midnight Navy Clockwork Lower Chassis (244 x 116 mm — Stepped Marker Terrace!)
# ==============================================================================
def _make_hex_arch_window_cutter_y(width_x: float, z0: float, z_top: float, y_center: float, depth_y: float) -> mf.Manifold:
    hw = 0.5 * width_x
    roof_drop = min(hw * 0.65, 0.48 * (z_top - z0))
    z_shoulder = z_top - roof_drop
    pts_xz = [(-hw, z0), (+hw, z0), (+hw, z_shoulder), (+hw - roof_drop, z_top), (-hw + roof_drop, z_top), (-hw, z_shoulder)]
    m = shapely_to_cross_section(Polygon(pts_xz)).extrude(depth_y)
    return _rot_x(m, 90.0).translate([0.0, y_center + 0.5 * depth_y, 0.0])


def build_part01_navy_lower_chassis() -> mf.Manifold:
    """
    `MW_229_01_Navy_Clockwork_Lower_Chassis.stl` (`244.0 x 116.0 x 19.8 mm`):
      - Stepped front whiteboard marker terrace (`Y = -58 .. -44.5`, `Z = 0 .. 9.6 mm`, concave cradle
        floor at `Z = 4.8 mm`) completely separated from the raised gear-box front bulkhead (`Y = -44.5 .. -39.5`,
        `Z = 0 .. 15.6 mm`) so the 3 Front Clockwork Gallery Windows have a solid unbroken roof beam!
      - Smooth `16.80 mm` wide rear clicker channel with TWO subtractive rounded V-notches on the left wall
        (`Y = +29.0` for `CLICK`, `Y = +32.5` for `SILENT` — zero inward crash bumps!).
      - Open-top left thumbwheel alcove (`R = 22.5 mm`) around `GK` (`0.0%` overhang!).
      - 6 stepped `Ø8.60 mm` Navy gear axles (`0.35 mm` radial clearance in PLA Tough!).
    """
    # 1. Stepped Base Foot (`244 x 116`, Z = 0 .. 9.6 mm) + Raised Gear-Box Perimeter (`239 x 99` shifted back to Y in [-44.5, +54.5], Z = 3.6 .. 15.6 mm)
    base_foot = rounded_rect_poly(PLINTH_W, PLINTH_D, r=16.0, cx=0.0, cy=0.0)
    gearbox_outer = rounded_rect_poly(PLINTH_W - 5.0, 99.0, r=13.5, cx=0.0, cy=+5.0)  # Y in [-44.5, +54.5]!

    m_foot = extrude_shapely(base_foot, 9.60, chamfer_bot=0.60, chamfer_top=1.00)
    m_box = extrude_shapely(gearbox_outer, LOWER_WALL_H - 3.60).translate([0.0, 0.0, 3.60])
    m_shell = m_foot + m_box

    # 2. Front Whiteboard Marker Cradle carved cleanly into the front terrace (`Y = -55.0 .. -46.2`, `Z = 5.0 .. 10.5`, completely ahead of Y = -44.5 gearbox wall!)
    trough_len = 128.0
    trough_prof_yz = [(-55.2, 10.4), (-50.6, 5.2), (-46.0, 10.4)]
    m_trough = _rot_z(_rot_x(shapely_to_cross_section(Polygon(trough_prof_yz)).extrude(trough_len), 90.0), 90.0)
    bb_t = m_trough.bounding_box()
    m_trough = m_trough.translate([-10.0 - 0.5 * (bb_t[0] + bb_t[3]), -50.6 - 0.5 * (bb_t[1] + bb_t[4]), 0.0])

    # 3. Recessed Gear Amphitheater Cavity (`Z = FLOOR_H = 4.60 .. 16.5 mm`)
    cav_main = rounded_rect_poly(PLINTH_W - 15.0, 86.0, r=10.0, cx=0.0, cy=+6.0)
    # Front bulkhead inner face sits at Y = -41.5 (solid 3.0 mm front wall Y = -44.5 .. -41.5!)
    safe_bound = rounded_rect_poly(PLINTH_W - 12.0, 92.5, r=10.0, cx=0.0, cy=+4.75)
    gear_wells = [
        Point(spec["xy"][0], spec["xy"][1]).buffer(0.5 * MOD * spec["z"] + 3.60, quad_segs=48)
        for k, spec in GEAR_SPECS.items() if k != "GK"
    ]
    cav_poly = unary_union([cav_main, *[w.intersection(safe_bound) for w in gear_wells]])
    m_cavity = extrude_shapely(cav_poly, 14.0).translate([0.0, 0.0, FLOOR_H])

    # 4. Three Solid-Roofed Front Clockwork Gallery Windows punched through the `Y = -44.5 .. -39.0` front bulkhead (`Z = 5.4 .. 13.4 mm` -> solid `2.2 mm` roof lintel!)
    win_cutters = [
        _make_hex_arch_window_cutter_y(28.0, 5.4, 13.4, y_center=-41.5, depth_y=12.0).translate([GEAR_SPECS["G2"]["xy"][0], 0.0, 0.0]),
        _make_hex_arch_window_cutter_y(32.0, 5.4, 13.4, y_center=-41.5, depth_y=12.0).translate([GEAR_SPECS["G3"]["xy"][0], 0.0, 0.0]),
        _make_hex_arch_window_cutter_y(28.0, 5.4, 13.4, y_center=-41.5, depth_y=12.0).translate([GEAR_SPECS["G4"]["xy"][0], 0.0, 0.0]),
    ]
    # Left Open-Top Thumbwheel Alcove for GK (`R = 22.6 mm`, open all the way to Z = 16.5 -> 0% overhang!)
    gk_x, gk_y = GEAR_SPECS["GK"]["xy"]
    win_cutters.append(extrude_shapely(Point(gk_x, gk_y).buffer(22.60, quad_segs=48), 14.0).translate([0.0, 0.0, FLOOR_H]))

    # 5. Rear Clicker Slide Guideway aligned with G3 (`X = P3.x`), smooth 16.80 mm channel + 2 subtractive detent pockets on +X wall!
    gx3 = GEAR_SPECS["G3"]["xy"][0]
    ch_rect = Polygon([(gx3 - 8.40, +10.0), (gx3 + 8.40, +10.0), (gx3 + 8.40, +60.0), (gx3 - 8.40, +60.0)])
    # Subtractive detent notches on +X side wall at Y = +36.5 (CLICK) and Y = +40.0 (SILENT) (`3.50 mm` travel!)
    notch_click = Polygon([(gx3 + 8.1, 35.1), (gx3 + 9.45, 36.5), (gx3 + 8.1, 37.9)])
    notch_silent = Polygon([(gx3 + 8.1, 38.6), (gx3 + 9.45, 40.0), (gx3 + 8.1, 41.4)])
    m_clicker_slot = extrude_shapely(unary_union([ch_rect, notch_click, notch_silent]), 14.0).translate([0.0, 0.0, FLOOR_H])

    # 6. Official 28.0 mm @cosplaydad3d Armorer's Shield debossed 0.72 mm on Z = 0 flat underside
    m_shield = _load_maker_mark_cutter_at_z0(shield_width_mm=28.0, max_depth_mm=0.72)

    m_chassis = m_shell - mf.Manifold.batch_boolean([m_cavity, m_trough, m_clicker_slot, m_shield, *win_cutters], mf.OpType.Add)

    # 7. Six Low-Friction Vertical Gear Axles + Four Corner Snap Alignment Posts
    add_posts: list[mf.Manifold] = []
    for g_key, spec in GEAR_SPECS.items():
        ax, ay = spec["xy"]
        axle_prof = [
            (0.0, 4.40),
            (6.60, 4.40),
            (6.60, GEAR_Z0),
            (AXLE_R, GEAR_Z0),
            (AXLE_R, 14.20),
            (AXLE_R - 0.85, 15.05),
            (0.0, 15.05),
        ]
        add_posts.append(revolve_profile_z(axle_prof, n_theta=64, name=f"axle_{g_key}").translate([ax, ay, 0.0]))

    for idx, (px, py) in enumerate(CORNER_POSTS_XY):
        post_prof = [
            (0.0, 4.40),
            (6.40, 4.40),
            (6.40, LOWER_WALL_H),
            (3.75, LOWER_WALL_H),
            (3.75, LOWER_WALL_H + 3.40),
            (2.95, LOWER_WALL_H + 4.20),
            (0.0, LOWER_WALL_H + 4.20),
        ]
        add_posts.append(revolve_profile_z(post_prof, n_theta=48, name=f"cpost_{idx}").translate([px, py, 0.0]))

    return m_chassis + mf.Manifold.batch_boolean(add_posts, mf.OpType.Add)


# ==============================================================================
# Part 02: Midnight Navy Upper Skylight Deck & S-Wave Crest Riser
# ==============================================================================
def ribbon_wave_y(x_val: float) -> float:
    return 2.80 * math.sin(math.pi * float(x_val) / 48.0)


def build_part02_navy_upper_deck_and_riser() -> mf.Manifold:
    """
    `MW_229_02_Navy_Upper_Deck_And_Ribbon_Riser.stl`:
      - Matches gearbox outer perimeter (`239 x 99 mm`, `Y in [-44.5, +54.5]`) leaving the stepped front
        whiteboard marker terrace wide open ahead of it!
      - Raised `Ø56 mm` Circular Thrust Bearing Ring around `G5`'s hole so a loaded Pen Cup rides
        flat and wobble-free!
      - Compact `93.0 mm` wide S-Wave Banner Riser (`X in [-51.0, +42.0]`) clearing BOTH the 360-deg
        swept Orrery Atom Globe (`-54.3 mm`) AND the 360-deg swept Pen Cup (`+46.9 mm`)!
      - Two rear Escapement Diamond Sockets (`r_d = 4.30 mm`) with built-in `0.80 mm` wall spacer
        bosses so the 2 back wheels never rub the Navy wall!
    """
    deck_poly = rounded_rect_poly(PLINTH_W - 5.2, 98.6, r=13.3, cx=0.0, cy=+5.0)

    g1x, g1y = GEAR_SPECS["G1"]["xy"]
    g5x, g5y = GEAR_SPECS["G5"]["xy"]
    gkx, gky = GEAR_SPECS["GK"]["xy"]
    deck_holes = [
        Point(g1x, g1y).buffer(9.25, quad_segs=48),
        Point(g5x, g5y).buffer(17.70, quad_segs=64),
        Point(gkx, gky).buffer(7.45, quad_segs=48),
    ]
    # 3 Panoramic Clockwork Skylights directly over G2, G3, G4 (`Y in [-36.0, -10.5]`)
    sky_left = rounded_rect_poly(26.0, 22.0, r=5.5, cx=GEAR_SPECS["G2"]["xy"][0] + 2.0, cy=-23.0)
    sky_mid = rounded_rect_poly(32.0, 23.0, r=6.0, cx=GEAR_SPECS["G3"]["xy"][0], cy=-23.5)
    sky_right = rounded_rect_poly(26.0, 22.0, r=5.5, cx=GEAR_SPECS["G4"]["xy"][0] - 1.0, cy=-23.0)
    deck_holes.extend([sky_left, sky_mid, sky_right])

    # 2 Precision Mortise Slots for the Golden Velocity Arrow tenons (`X = -50.0` and `X = +6.0`, `Y = -5.5`)
    arrow_slot_L = rounded_rect_poly(11.96, 5.96, r=1.2, cx=-50.0, cy=-5.5)
    arrow_slot_R = rounded_rect_poly(11.96, 5.96, r=1.2, cx=+6.0, cy=-5.5)
    deck_holes.extend([arrow_slot_L, arrow_slot_R])

    deck_2d = deck_poly.difference(unary_union(deck_holes))
    m_deck = extrude_shapely(deck_2d, UPPER_DECK_H, chamfer_top=0.70)

    # Rotary Collars + Wide Ø56 mm Anti-Tip Thrust Bearing Ring under the Spinning Pen Cup (`G5`)!
    collars: list[mf.Manifold] = []
    for (cx, cy, r_in, r_out, h_c) in (
        (g1x, g1y, 9.25, 13.50, 7.00),
        (g5x, g5y, 17.70, 28.00, 6.40),  # Wide Ø56 mm thrust ring supports full Pen Cup base!
        (gkx, gky, 7.45, 10.60, 6.20),
    ):
        c_poly = Point(cx, cy).buffer(r_out, quad_segs=56).difference(Point(cx, cy).buffer(r_in, quad_segs=56))
        collars.append(extrude_shapely(c_poly, h_c, chamfer_top=0.75))

    # Sweeping S-Wave Crest Riser (`X in [-51.0, +42.0]`, `Y in [+3.0, +16.5]`, `Z_local = 3.5 .. 69.5`)
    xs = np.linspace(-0.5 * BANNER_SPAN, +0.5 * BANNER_SPAN, 65)
    top_xz = [(BANNER_XC + float(u), 69.2 + ribbon_wave_y(u)) for u in xs]
    bot_xz = [(BANNER_XC + float(u), 3.5) for u in reversed(xs)]
    m_riser = _rot_x(shapely_to_cross_section(Polygon(top_xz + bot_xz)).extrude(13.5), 90.0).translate([0.0, +16.5, 0.0])

    # Low sculpted rear buttresses (strictly capped at Z_local = 36.0 -> `Z_assy = 51.6`, 6.3 mm below Escapement 20T!)
    buttresses: list[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        bx = BANNER_XC + sx * (0.5 * BANNER_SPAN - 4.8)
        b_yz = [(+3.0, 3.5), (+24.0, 3.5), (+24.0, 8.0), (+16.5, 36.0), (+3.0, 36.0)]
        m_b = _rot_z(_rot_x(shapely_to_cross_section(Polygon(b_yz)).extrude(8.5), 90.0), 90.0)
        bb_b = m_b.bounding_box()
        buttresses.append(m_b.translate([bx - 0.5 * (bb_b[0] + bb_b[3]), +13.5 - 0.5 * (bb_b[1] + bb_b[4]), 0.0]))

    # Two Horizontal 45-Deg Self-Supporting Dovetail Tracks + Right Stops (`0.50 mm` clear of 88.0 mm plaques!)
    rail_len = BANNER_SPAN - 1.4  # 91.6 mm -> X in [-50.3, +41.3]

    def _make_lower_rail(z_p0: float) -> mf.Manifold:
        prof = [(3.40, z_p0 - 3.20), (1.00, z_p0 - 0.80), (1.00, z_p0 + 1.50), (2.70, z_p0 - 0.20), (3.40, z_p0 - 0.20)]
        m = _rot_z(_rot_x(shapely_to_cross_section(Polygon(prof)).extrude(rail_len), 90.0), 90.0)
        bb = m.bounding_box()
        return m.translate([BANNER_XC - 0.5 * (bb[0] + bb[3]), 3.40 - bb[4], 0.0])

    def _make_upper_rail(z_p1: float) -> mf.Manifold:
        prof = [(3.40, z_p1 + 0.20), (2.70, z_p1 + 0.20), (1.00, z_p1 - 1.50), (1.00, z_p1 + 0.80), (3.40, z_p1 + 3.20)]
        m = _rot_z(_rot_x(shapely_to_cross_section(Polygon(prof)).extrude(rail_len), 90.0), 90.0)
        bb = m.bounding_box()
        return m.translate([BANNER_XC - 0.5 * (bb[0] + bb[3]), 3.40 - bb[4], 0.0])

    rails = [
        _make_lower_rail(SUB_Z0),
        _make_upper_rail(SUB_Z1),
        _make_lower_rail(MAIN_Z0),
        _make_upper_rail(MAIN_Z1),
        mf.Manifold.cube([1.8, 2.3, SUB_Z1 - SUB_Z0 + 0.4], False).translate([BANNER_XC + 0.5 * PLAQUE_LEN + 0.45, 1.0, SUB_Z0 - 0.2]),
        mf.Manifold.cube([1.8, 2.3, MAIN_Z1 - MAIN_Z0 + 0.4], False).translate([BANNER_XC + 0.5 * PLAQUE_LEN + 0.45, 1.0, MAIN_Z0 - 0.2]),
    ]

    # Rear Escapement Mounting Bosses (built-in +0.90 mm spacer washers at Y = 16.5..17.4 so wheels spin cleanly clear of back wall!)
    esc_bosses: list[mf.Manifold] = []
    esc_sockets: list[mf.Manifold] = []
    for (ex, ez_assy) in (ESCAPEMENT_A_XZ, ESCAPEMENT_B_XZ):
        ez_loc = ez_assy - UPPER_DECK_Z0
        # 45-deg self-supporting octagonal spacer washer protruding +0.90 mm on rear face (`Y = 16.5 .. 17.4`)
        boss_prof = [(0.0, 0.0), (7.2, 0.0), (6.3, 0.90), (0.0, 0.90)]
        m_wb = _rot_x(revolve_profile_z(boss_prof, n_theta=32, name="wboss"), -90.0).translate([ex, +16.50, ez_loc])
        esc_bosses.append(m_wb)
        # 45-deg diamond press socket (`r_d = 4.30 mm`, depth `10.5 mm` into banner wall)
        r_d = 4.30
        diam_xz = [(ex, ez_loc - r_d), (ex + r_d, ez_loc), (ex, ez_loc + r_d), (ex - r_d, ez_loc)]
        esc_sockets.append(_rot_x(shapely_to_cross_section(Polygon(diam_xz)).extrude(11.5), 90.0).translate([0.0, +18.2, 0.0]))

    # Four Conical-Roofed Corner Alignment Sockets (`0.27 mm` radial slip-fit in PLA Tough!)
    post_sockets: list[mf.Manifold] = []
    for idx, (px, py) in enumerate(CORNER_POSTS_XY):
        sock_prof = [(0.0, -0.20), (4.50, -0.20), (4.03, 0.45), (4.03, 4.50), (0.0, 8.53)]
        post_sockets.append(revolve_profile_z(sock_prof, n_theta=48, name=f"psock_{idx}").translate([px, py, 0.0]))

    return (
        m_deck
        + m_riser
        + mf.Manifold.batch_boolean([*collars, *buttresses, *rails, *esc_bosses], mf.OpType.Add)
        - mf.Manifold.batch_boolean([*esc_sockets, *post_sockets], mf.OpType.Add)
    )


# ==============================================================================
# Part 03 & Part 08: Concentric 360-Deg Rotating Octagonal Pen Cup & Knurled Gold Cage
# ==============================================================================
def build_part03_navy_octagonal_pen_cup() -> mf.Manifold:
    """
    `MW_229_03_Navy_Octagonal_Fluted_Pen_Cup.stl` (`57.2 x 57.2 x 84.0 mm`):
      - Concentric 8-sided fluted Midnight Navy inner cup (`Ø48 mm` interior x `72 mm` deep).
      - Bottom hex drive socket (`r = 6.68 mm`, 45-deg roof) locks onto `G5`'s central hex pin!
    """
    r_outer = 30.80
    r_inner = 25.60
    outer_oct = regular_ngon_poly(8, r_outer, rot_deg=22.5)
    flutes = []
    r_apothem = r_outer * math.cos(math.radians(22.5))
    for k in range(8):
        ang = k * 45.0
        for off in (-4.8, 0.0, +4.8):
            flutes.append(affinity.rotate(Point(r_apothem + 0.55, off).buffer(1.40, quad_segs=16), ang, origin=(0.0, 0.0)))
    cup_wall_2d = outer_oct.difference(unary_union(flutes)).difference(regular_ngon_poly(8, r_inner, rot_deg=22.5))
    cup_floor_2d = outer_oct.difference(unary_union(flutes))

    m_floor = extrude_shapely(cup_floor_2d, 11.80, chamfer_bot=0.60)
    m_wall = extrude_shapely(cup_wall_2d, 84.00 - 11.20, chamfer_top=0.85).translate([0.0, 0.0, 11.20])

    sock_layers = [extrude_shapely(regular_ngon_poly(6, 6.72), 4.50).translate([0.0, 0.0, -0.10])]
    for s in range(14):
        z0 = 4.35 + s * 0.48
        rs = max(0.35, 6.72 - (s + 1) * 0.48)
        sock_layers.append(extrude_shapely(regular_ngon_poly(6, rs), 0.52).translate([0.0, 0.0, z0]))

    return (m_floor + m_wall) - mf.Manifold.batch_boolean(sock_layers, mf.OpType.Add)


def Line_buffer_45(y0: float, z0: float, slope: float, span: float, half_w: float) -> Polygon:
    dy = span
    dz = slope * span
    nx = -slope * half_w
    nz = half_w
    return Polygon([(y0 - dy - nx, z0 - dz - nz), (y0 + dy - nx, z0 + dz - nz), (y0 + dy + nx, z0 + dz + nz), (y0 - dy + nx, z0 - dz + nz)])


def build_part08_gold_filigree_cup_cage() -> mf.Manifold:
    """
    `MW_229_08_Gold_Octagonal_Filigree_Cup_Cage.stl` (`64.0 x 64.0 x 86.0 mm`, `R_max = 34.60 mm`):
      - 100% concentric 360-deg symmetrical sleeve (`0` protruding side bosses -> clears Banner Wall
        by `+4.90 mm` through a full 360-deg spin!).
      - Tactile scalloped/knurled finger-grip beads on the 8 corners of the top crown collar so Miss Zepp
        effortlessly twists the cup 360 deg to drive the whole clockwork desk engine!
      - Wide flat underside (`R = 17.9 .. 34.6 mm`) rides smoothly `0.35 mm` above `Part 02`'s Ø56 mm
        anti-tip thrust ring!
    """
    r_in_oct = 31.20   # 0.40 mm radial PLA Tough slip-fit around Part 03 (`r_outer = 30.80`)!
    r_mid_oct = 33.80
    r_foot_oct = 34.60 # Swept circle diameter = 69.2 mm -> X_min = 81.5 - 34.6 = +46.9 mm!

    inner_void_2d = regular_ngon_poly(8, r_in_oct, rot_deg=22.5)
    base_ring_2d = regular_ngon_poly(8, r_foot_oct, rot_deg=22.5).difference(regular_ngon_poly(8, 17.95, rot_deg=22.5))
    m_foot = extrude_shapely(base_ring_2d, 5.20, chamfer_bot=0.60, chamfer_top=1.00)

    body_2d = regular_ngon_poly(8, r_mid_oct, rot_deg=22.5).difference(inner_void_2d)
    m_body = extrude_shapely(body_2d, 86.00 - 4.00).translate([0.0, 0.0, 4.00])

    # Tactile knurled top crown collar (16 subtle grip flutes around outer octagonal crown!)
    crown_outer = regular_ngon_poly(8, r_foot_oct, rot_deg=22.5)
    grips = [
        Point(33.4 * math.cos(math.radians(k * 22.5 + 11.25)), 33.4 * math.sin(math.radians(k * 22.5 + 11.25))).buffer(1.40, quad_segs=16)
        for k in range(16)
    ]
    crown_2d = unary_union([crown_outer, *grips]).difference(inner_void_2d)
    m_crown = extrude_shapely(crown_2d, 9.00, chamfer_bot=1.80, chamfer_top=1.00).translate([0.0, 0.0, 77.00])

    # 8 symmetrical openwork 45-deg clockwork-diamond filigree faces (`0.0%` steep overhangs!)
    filigree_cutters: list[mf.Manifold] = []
    for k in range(8):
        ang = k * 45.0
        for z_c in (22.0, 44.0, 65.0):
            w_h, h_h = 6.2, 7.6
            win_yz = Polygon([(-w_h, z_c), (0.0, z_c - h_h), (+w_h, z_c), (0.0, z_c + h_h)])
            hub_sq = Polygon([(-2.6, z_c), (0.0, z_c - 2.6), (+2.6, z_c), (0.0, z_c + 2.6)])
            bar_a = Line_buffer_45(0.0, z_c, +1.0, 9.0, half_w=1.05)
            bar_b = Line_buffer_45(0.0, z_c, -1.0, 9.0, half_w=1.05)
            open_2d = win_yz.difference(unary_union([hub_sq, bar_a, bar_b]))
            m_cut = _rot_z(_rot_x(shapely_to_cross_section(open_2d).extrude(14.0), 90.0), 90.0)
            bb = m_cut.bounding_box()
            m_cut = m_cut.translate([32.0 - 0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), 0.0])
            filigree_cutters.append(_rot_z(m_cut, ang))

    return (m_foot + m_body + m_crown) - mf.Manifold.batch_boolean(filigree_cutters, mf.OpType.Add)


# ==============================================================================
# Part 04A..04H: Synchronized PLA Tough Brass Gear Train, Compliant Clicker & Wind-Up Key
# ==============================================================================
def build_all_drivetrain_gears() -> dict[str, mf.Manifold]:
    phases = compute_meshed_gear_phases()
    out: dict[str, mf.Manifold] = {}

    cone_void = revolve_profile_z(
        [(0.0, -0.2), (GEAR_BORE_R, -0.2), (GEAR_BORE_R, 10.20), (0.0, 10.20 + GEAR_BORE_R)],
        n_theta=48,
        name="gear_bore_cone",
    )

    # 04A: G5 (32T) Pen-Cup Carousel Gear + Neck (`R=17.05` clears 17.70 bore by `0.65 mm`) + Octagonal Step + Hex Pin
    m_g5_base = build_spoked_clockwork_gear_manifold(32, thickness=GEAR_BODY_H, bore_r=GEAR_BORE_R, n_spokes=6, phase_deg=phases["G5"])
    m_g5_neck = extrude_shapely(Point(0.0, 0.0).buffer(17.05, quad_segs=64), 16.50)
    m_g5_oct = extrude_shapely(regular_ngon_poly(8, 17.60, rot_deg=22.5), 4.00, chamfer_top=0.45).translate([0.0, 0.0, 16.40])
    # Top of hex pin sits at Z_local = 26.20 -> Z_assy = 31.85 < 32.20 roof start inside Navy Pen Cup (0.000 mm^3 overlap!)
    m_g5_hex = extrude_shapely(regular_ngon_poly(6, 6.38), 5.90, chamfer_top=0.60).translate([0.0, 0.0, 20.30])
    out["04A_Gold_Gear5_PenCup_Carousel_32T"] = (m_g5_base + m_g5_neck + m_g5_oct + m_g5_hex) - cone_void

    # 04B, 04C, 04D: Spoked Gallery Idler Gears
    out["04B_Gold_Gear4_FrontRight_Idler_20T"] = build_spoked_clockwork_gear_manifold(20, thickness=GEAR_BODY_H, bore_r=GEAR_BORE_R, n_spokes=5, phase_deg=phases["G4"])
    out["04C_Gold_Gear3_Center_Master_24T"] = build_spoked_clockwork_gear_manifold(24, thickness=GEAR_BODY_H, bore_r=GEAR_BORE_R, n_spokes=6, phase_deg=phases["G3"])
    out["04D_Gold_Gear2_FrontLeft_Idler_22T"] = build_spoked_clockwork_gear_manifold(22, thickness=GEAR_BODY_H, bore_r=GEAR_BORE_R, n_spokes=5, phase_deg=phases["G2"])

    # 04E: G1 (16T) Orrery Turret Drive Gear (`2:1` Velocity Overdrive!)
    m_g1_base = build_spoked_clockwork_gear_manifold(16, thickness=GEAR_BODY_H, bore_r=GEAR_BORE_R, n_spokes=4, phase_deg=phases["G1"])
    m_g1_neck = extrude_shapely(Point(0.0, 0.0).buffer(8.65, quad_segs=56), 17.80)
    m_g1_hex = extrude_shapely(regular_ngon_poly(6, 5.85), 5.80, chamfer_top=0.65).translate([0.0, 0.0, 17.70])
    out["04E_Gold_Gear1_Orrery_Turret_16T"] = (m_g1_base + m_g1_neck + m_g1_hex) - cone_void

    # 04F: GK (18T) Left Thumbwheel & Wind-Up Key Gear
    m_gk_base = build_spoked_clockwork_gear_manifold(18, thickness=GEAR_BODY_H, bore_r=GEAR_BORE_R, n_spokes=5, phase_deg=phases["GK"])
    m_gk_neck = extrude_shapely(Point(0.0, 0.0).buffer(6.85, quad_segs=48), 17.00)
    m_gk_hex = extrude_shapely(regular_ngon_poly(6, 4.95), 5.20, chamfer_top=0.55).translate([0.0, 0.0, 16.90])
    out["04F_Gold_GearK_Left_ThumbDrive_18T"] = (m_gk_base + m_gk_neck + m_gk_hex) - cone_void

    # 04G: Compliant PLA Tough Classroom Clicker Mode Slide Switch (`SILENT` <-> `CLICK`, `3.50 mm` travel!)
    # Designed in Chassis coordinates centered at X = 0 (installed at X = P3.x):
    #   - Channel width = 16.80 mm (`X in [-8.40, +8.40]`). Slider width = 16.00 mm (`0.40 mm` per-side clearance!).
    #   - G3 outer teeth reach `Y = -18.0 + 25.6 = +7.60 mm`.
    #   - In `SILENT` detent (pawl tip at `Y = +9.60 mm`, `2.00 mm` clear of G3!), the side detent nib sits
    #     at `Y = +40.00 mm` inside Part 01's rear wall notch (`Y = +40.0`, `X = +8.1..+9.45`)!
    #   - Sliding `-3.50 mm` forward into `CLICK` detent snaps the compliant leaf nib into `Y = +36.50 mm`
    #     and moves the S-flexure pawl tip to `Y = +6.10 mm` (`1.50 mm` crisp watch-tick engagement into G3!).
    #   - Entire slider body height = `7.20 mm` (`Z_assy = 4.95 .. 12.15 mm` -> **`3.45 mm` below Upper Deck `Z = 15.6`!**).
    #   - Tall `11.5 mm` ergonomic rear thumb tab sits strictly at `Y = +59.5 .. +66.5 mm` (`SILENT`) /
    #     `+56.0 .. +63.0 mm` (`CLICK`) — ALWAYS behind `Upper_Deck_Riser`'s back edge (`Y = +54.3 mm`)!!
    body_main = rounded_rect_poly(13.20, 26.0, r=1.8, cx=-1.40, cy=+42.0)  # Left side at X=-8.00, right side at X=+5.20 (room for flexing detent leaf!)
    tail_bridge = rounded_rect_poly(16.00, 14.5, r=1.8, cx=0.0, cy=+57.5)
    # Compliant cantilevered detent leaf beam on +X side (rooted at Y=+50.5, running forward to nib at Y=+40.0, X=+8.00..+8.95)
    leaf_arm = LineString([(+6.80, +51.0), (+7.35, +40.0), (+7.10, +35.0)]).buffer(0.68, cap_style=1, join_style=1)
    detent_nib = Polygon([(+7.40, +38.9), (+8.95, +40.0), (+7.40, +41.1)]).buffer(0.25, join_style=1)
    # Compliant S-flexure clicker pawl arm from Y = +30.0 forward to tip at Y = +9.60
    s_arm = LineString([(0.0, +30.0), (+4.8, +25.0), (-4.8, +19.0), (+4.2, +13.5), (0.0, +10.8)]).buffer(1.10, cap_style=1, join_style=1)
    pawl_tip = Polygon([(-1.35, +11.4), (+1.35, +11.4), (0.0, +9.55)]).buffer(0.32, join_style=1)
    slider_2d = unary_union([body_main, tail_bridge, leaf_arm, detent_nib, s_arm, pawl_tip])
    m_slider = extrude_shapely(slider_2d, 7.00, chamfer_bot=0.40, chamfer_top=0.35)
    # Rear thumb grip at cy=+65.5 (`Y = +62.4..+68.6` in SILENT, `+58.9..+65.1` in CLICK -> ALWAYS clear of Y=+58.0 plinth back!)
    m_grip = extrude_shapely(rounded_rect_poly(18.0, 6.2, r=1.8, cx=0.0, cy=+65.5), 11.20, chamfer_bot=0.40, chamfer_top=0.80)
    out["04G_Gold_Clicker_Mode_Slide_Switch"] = qa.ground_manifold(m_slider + m_grip, center_xy=False)

    # 04H: Compact Vintage Brass Wind-Up Key (`26.0 mm` wide -> `R_swept = 13.0 mm`, `< 1.0%` overhang!)
    # All upward arches <= 42 deg from vertical -> 0% steep overhangs!
    collar_prof = [
        (0.0, 0.0),
        (8.20, 0.0),
        (8.70, 0.60),
        (8.70, 7.20),
        (5.50, 10.60),
        (4.50, 10.60),
        (4.50, 14.50),
        (0.0, 14.50),
    ]
    m_kcollar = revolve_profile_z(collar_prof, n_theta=64, name="key_collar")
    # Strict <= 42 deg Gothic double-loop key bow (`X in [-12.8, +12.8]`, `Z in [10.5, 30.8]`, thickness `Y = 5.4 mm`)
    outer_bow = Polygon(
        [
            (-4.4, 10.6),
            (+4.4, 10.6),
            (+12.8, 20.2),
            (+12.8, 23.4),
            (+5.8, 30.8),
            (+2.6, 30.8),
            (0.0, 28.0),
            (-2.6, 30.8),
            (-5.8, 30.8),
            (-12.8, 23.4),
            (-12.8, 20.2),
        ]
    )
    hole_R = Polygon([(+3.0, 21.8), (+6.3, 18.0), (+9.6, 21.8), (+6.3, 25.8)])
    hole_L = Polygon([(-3.0, 21.8), (-6.3, 18.0), (-9.6, 21.8), (-6.3, 25.8)])
    m_bow = _rot_x(shapely_to_cross_section(outer_bow.difference(unary_union([hole_R, hole_L]))).extrude(5.40), 90.0).translate([0.0, +2.70, 0.0])
    # Conical-roofed bottom hex socket (`r = 5.26 mm` mates GK `r = 4.95 mm` -> `0.27 mm` normal clearance!)
    ksock = [extrude_shapely(regular_ngon_poly(6, 5.26), 5.60).translate([0.0, 0.0, -0.10])]
    for s in range(12):
        z0 = 5.45 + s * 0.45
        rs = max(0.35, 5.26 - (s + 1) * 0.45)
        ksock.append(extrude_shapely(regular_ngon_poly(6, rs), 0.50).translate([0.0, 0.0, z0]))
    out["04H_Gold_Vintage_Clockwork_WindUp_Key"] = (m_kcollar + m_bow) - mf.Manifold.batch_boolean(ksock, mf.OpType.Add)

    return out


# ==============================================================================
# Part 05 & Part 06: PLA-Tough Print-in-Place 4-Ring Atom Gyro & Concentric Turret
# ==============================================================================
ASTRO_H = 13.60
ASTRO_ZMID = 6.80


def _spherical_ring_rz(r_out: float, r_in: float, cyl_outer: bool = False, ch: float = 0.60) -> list[tuple[float, float]]:
    hz = 0.5 * ASTRO_H
    if cyl_outer:
        outer = [(r_out - ch, 0.0), (r_out, ch), (r_out, ASTRO_H - ch), (r_out - ch, ASTRO_H)]
    else:
        zlo, zhi = -hz + ch, hz - ch
        r_lo = math.sqrt(r_out**2 - zlo**2)
        outer = [(r_lo - ch, 0.0)]
        for zv in np.linspace(zlo, zhi, 32):
            outer.append((math.sqrt(r_out**2 - float(zv) ** 2), ASTRO_ZMID + float(zv)))
        outer.append((r_lo - ch, ASTRO_H))
    zhi_i, zlo_i = hz - ch, -hz + ch
    r_hi = math.sqrt(r_in**2 - zhi_i**2)
    inner = [(r_hi + ch, ASTRO_H)]
    for zv in np.linspace(zhi_i, zlo_i, 32):
        inner.append((math.sqrt(r_in**2 - float(zv) ** 2), ASTRO_ZMID + float(zv)))
    inner.append((r_hi + ch, 0.0))
    return outer + inner


def _make_trunnion_frustum(a_vals: np.ndarray, rho_grid: np.ndarray, axis: str, sign: int, name: str) -> mf.Manifold:
    n_ax, n_ang = rho_grid.shape
    alphas = np.linspace(0.0, 2.0 * math.pi, n_ang, endpoint=False)
    u1 = rho_grid * np.cos(alphas)[None, :]
    u2 = rho_grid * np.sin(alphas)[None, :]
    ax_c = (sign * a_vals)[:, None] * np.ones((1, n_ang), dtype=np.float64)
    if axis == "Y":
        X, Y, Z = u1, ax_c, ASTRO_ZMID + u2
        cs, ce = np.array([[0.0, float(sign * a_vals[0]), ASTRO_ZMID]]), np.array([[0.0, float(sign * a_vals[-1]), ASTRO_ZMID]])
    else:
        X, Y, Z = ax_c, u1, ASTRO_ZMID + u2
        cs, ce = np.array([[float(sign * a_vals[0]), 0.0, ASTRO_ZMID]]), np.array([[float(sign * a_vals[-1]), 0.0, ASTRO_ZMID]])
    rv = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    verts = np.vstack([rv, cs, ce])
    ids, ide = len(rv), len(rv) + 1
    tris: list[tuple[int, int, int]] = []
    for j in range(n_ang):
        tris.append((ids, (j + 1) % n_ang, j))
    for i in range(n_ax - 1):
        b0, b1 = i * n_ang, (i + 1) * n_ang
        for j in range(n_ang):
            jn = (j + 1) % n_ang
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))
    bl = (n_ax - 1) * n_ang
    for j in range(n_ang):
        tris.append((ide, bl + j, bl + (j + 1) % n_ang))
    return qa.verts_tris_to_manifold(verts, np.asarray(tris, dtype=np.int64), name=name)


def build_part05_pip_4ring_atom_gyro() -> tuple[list[mf.Manifold], mf.Manifold]:
    """
    `MW_229_05_Gold_PIP_4Ring_Atom_Astrolabe_Gyro.stl` (`Ø58.0 x 13.6 mm`, `4` PIP islands):
      - Tuned specifically for **Bambu Lab PLA Tough**:
        - `0.72 mm` spherical inter-ring gap (`R_out = 29.00, 23.68, 18.36, 13.04 mm`).
        - **`0.38 mm` normal conical trunnion gap** + **`0.38 mm` axial tip gap** + `0.60 mm`
          45-deg elephant-foot chamfers -> breaks free effortlessly in PLA Tough!
    """
    specs = [
        (29.00, 24.40, True),   # Ring 1 (Ø58.0 mm outer)
        (23.68, 19.08, False),  # Ring 2 (gap = 0.72 mm)
        (18.36, 13.76, False),  # Ring 3 (gap = 0.72 mm)
        (13.04, 0.00, False),   # Ring 4 (Atomic Nucleus & 6-Petal Electron Star Core!)
    ]
    axes = ["Y", "X", "Y"]
    rings: list[mf.Manifold] = []
    trunnion_gap = 0.38  # PLA Tough PIP break-free goldilocks gap!

    for idx, (r_out, r_in, cyl_o) in enumerate(specs):
        if r_in > 0.0:
            m_r = revolve_profile_z(_spherical_ring_rz(r_out, r_in, cyl_outer=cyl_o), n_theta=144, name=f"gyro_r{idx+1}")
            ax_in = axes[idx]
            for sgn in (+1, -1):
                a_pin_tip = r_in + 1.45
                a_vals = np.linspace(r_in - 1.20, a_pin_tip + trunnion_gap, 22)
                rho = (1.50 + trunnion_gap * math.sqrt(2.0) + (a_pin_tip - a_vals))[:, None] * np.ones((1, 72))
                m_r = m_r - _make_trunnion_frustum(a_vals, rho, ax_in, sgn, f"gsock_{idx}_{sgn}")
            if idx > 0:
                r_in_parent = specs[idx - 1][1]
                ax_out = axes[idx - 1]
                for sgn in (+1, -1):
                    a_tip = r_in_parent + 1.45
                    a_vals = np.linspace(r_out - 1.25, a_tip, 22)
                    rho = (1.50 + (a_tip - a_vals))[:, None] * np.ones((1, 72))
                    m_r = m_r + _make_trunnion_frustum(a_vals, rho, ax_out, sgn, f"gpin_{idx}_{sgn}")
            rings.append(m_r)
        else:
            hz = 0.5 * ASTRO_H
            zlo, zhi = -hz + 0.60, hz - 0.60
            r_lo = math.sqrt(r_out**2 - zlo**2)
            prof = [(0.0, 0.0), (r_lo - 0.60, 0.0)]
            for zv in np.linspace(zlo, zhi, 28):
                prof.append((math.sqrt(r_out**2 - float(zv) ** 2), ASTRO_ZMID + float(zv)))
            prof.extend([(r_lo - 0.60, ASTRO_H), (0.0, ASTRO_H)])
            m_core = revolve_profile_z(prof, n_theta=128, name="atom_core")

            petal_2d = Polygon([(5.2, 0.0), (7.8, 1.6), (10.0, 0.0), (7.8, -1.6)]).buffer(0.35, join_style=1)
            m_pet = extrude_shapely(petal_2d, ASTRO_H + 2.0).translate([0.0, 0.0, -1.0])
            m_core = m_core - mf.Manifold.batch_boolean([_rot_z(m_pet, k * 60.0) for k in range(6)], mf.OpType.Add)

            r_in_parent = specs[2][1]
            for sgn in (+1, -1):
                a_tip = r_in_parent + 1.45
                a_vals = np.linspace(r_out - 1.25, a_tip, 22)
                rho = (1.50 + (a_tip - a_vals))[:, None] * np.ones((1, 72))
                m_core = m_core + _make_trunnion_frustum(a_vals, rho, "Y", sgn, f"gpin_core_{sgn}")
            rings.append(m_core)

    return rings, mf.Manifold.batch_boolean(rings, mf.OpType.Add)


def build_part06_gold_orrery_crescent_turret() -> mf.Manifold:
    """
    `MW_229_06_Gold_Orrery_Crescent_Cradle_Turret.stl` (`62.4 x 25.6 x 76.0 mm`, **100% Concentric**!):
      - `cx_off = 0.0` (dead-concentric with `G1` spin axis -> swept 360-deg radius = `31.20 mm`!).
      - Slim lower column (`R <= 12.8 mm` from `Z_local = 0 .. 34.0`, `Z_assy = 23.6 .. 57.6`) clears
        Left Wind-Up Key (`Z_max = 53.5`) & Velocity Arrow across ALL `360 deg`!
      - Sweeping crescent cradle holds the Ø58.0 mm 4-Ring Atom Globe centered at `Z_local = 85.0 mm`
        (`Z_assy = 108.6 mm`) -> clears Banner Wall (`+3.3 mm`) and Escapement 20T (`+7.2 mm`) all `360 deg`!
    """
    ped_2d = regular_ngon_poly(8, 12.40, rot_deg=22.5)
    m_ped = extrude_shapely(ped_2d, 38.0, chamfer_bot=0.55, chamfer_top=1.00)

    z_sph = 88.50
    cresc_xz = Polygon(
        [
            (-11.4, 0.0),
            (+11.4, 0.0),
            (+11.4, 38.0),
            (+29.8, 59.5),
            (+31.2, 65.5),
            (+31.2, 78.3),
            (+30.0, 79.5),
            (-30.0, 79.5),
            (-31.2, 78.3),
            (-31.2, 65.5),
            (-29.8, 59.5),
            (-11.4, 38.0),
        ]
    )
    m_cresc = _rot_x(shapely_to_cross_section(cresc_xz).extrude(20.6), 90.0).translate([0.0, +10.3, 0.0])

    # Saddle groove for Ø58.0 x 13.6 mm Ring 1 (`R_saddle = 29.38 mm`, width `14.36 mm` = 0.38 mm PLA Tough slip!)
    m_saddle = _rot_x(
        revolve_profile_z([(0.0, -7.18), (29.38, -7.18), (29.38, +7.18), (0.0, +7.18)], n_theta=144, name="sad"),
        90.0,
    ).translate([0.0, 0.0, z_sph])
    m_gclear = mf.Manifold.sphere(24.80, 96).translate([0.0, 0.0, z_sph])

    # Bottom hex socket mating G1 (`r_hex = 5.85 mm` -> `r = 6.18 mm` = 0.28 mm normal clearance, 45-deg roof!)
    hsock = [extrude_shapely(regular_ngon_poly(6, 6.18), 6.20).translate([0.0, 0.0, -0.10])]
    for s in range(13):
        z0 = 6.05 + s * 0.48
        rs = max(0.35, 6.18 - (s + 1) * 0.48)
        hsock.append(extrude_shapely(regular_ngon_poly(6, rs), 0.52).translate([0.0, 0.0, z0]))

    return (m_ped + m_cresc) - mf.Manifold.batch_boolean([m_saddle, m_gclear, *hsock], mf.OpType.Add)


# ==============================================================================
# Part 07A..07D: Upper Crest Spoked Escapement Wheels (`20T` & `16T`) & Tapered Snap Pins
# ==============================================================================
def build_crest_escapement_parts() -> dict[str, mf.Manifold]:
    out: dict[str, mf.Manifold] = {}
    # 20T & 16T meshing rear wheels (`thickness = 5.60 mm`, `add_hub_boss=False` so faces stay flush & snag-free!)
    out["07A_Gold_Crest_Escapement_Wheel_20T"] = build_spoked_clockwork_gear_manifold(
        20, thickness=5.60, bore_r=4.35, n_spokes=5, phase_deg=0.0, add_hub_boss=False
    )
    out["07B_Gold_Crest_Escapement_Wheel_16T"] = build_spoked_clockwork_gear_manifold(
        16, thickness=5.60, bore_r=4.35, n_spokes=4, phase_deg=11.25, add_hub_boss=False
    )
    # Flanged Axle Pins (`07C` & `07D`) tuned for PLA Tough:
    #   - Cap head: Z = 0.00 .. 1.90 mm (Ø15.6 mm).
    #   - Smooth Bearing Journal: Z = 1.90 .. 8.20 mm (ends at Y_assy = 25.90 - 8.20 = +17.70 mm, +0.30 mm OUTSIDE the Y=+17.40 rear boss!).
    #     Radius `R = 3.92 mm` inside `R = 4.35 mm` wheel bore -> **`0.43 mm` radial spin clearance** & `0.40 mm` axial play!
    #   - Snug Tapered Diamond Press-Stem (`Z = 8.20 .. 18.00 mm`, `r_d = 4.18 -> 4.04 mm` into `r_d = 4.30 mm` socket -> 0.000 mm^3 interference & firm thumb press!).
    cap_prof = [
        (0.0, 0.0),
        (7.40, 0.0),
        (7.80, 0.45),
        (7.80, 1.80),
        (3.92, 2.10),
        (3.92, 8.20),
        (0.0, 8.20),
    ]
    m_cap = revolve_profile_z(cap_prof, n_theta=64, name="esc_axle_cap")
    stem_slices: list[mf.Manifold] = []
    n_st = 12
    for i in range(n_st):
        t = i / float(n_st - 1)
        rd = 4.16 * (1.0 - t) + 4.02 * t
        d2d = Polygon([(0.0, -rd), (+rd, 0.0), (0.0, +rd), (-rd, 0.0)])
        stem_slices.append(extrude_shapely(d2d, 0.90).translate([0.0, 0.0, 8.15 + i * 0.80]))
    m_pin = m_cap + mf.Manifold.batch_boolean(stem_slices, mf.OpType.Add)
    out["07C_Gold_Crest_Escapement_AxlePin_A"] = m_pin
    out["07D_Gold_Crest_Escapement_AxlePin_B"] = m_pin
    return out


# ==============================================================================
# Part 09: Sweeping Golden Velocity Arrow & 3D Atom Sculpture (Zero 360-Deg Interference!)
# ==============================================================================
def build_part09_uncentered() -> mf.Manifold:
    """
    Sweeps cleanly from `X = -76.0` to `X = +36.0` (leaving `> 10 mm` 360-deg clearance to the Left
    Wind-Up Key at `-111.5` AND keeping left curl height `<= 32 mm` above deck [`Z_assy <= 52.4 mm`]
    so the orbiting Crescent Cradle [`Z >= 59 mm`] sails cleanly above it!).
    """
    spine_pts = [
        (-52.0, 29.0),
        (-63.5, 25.5),
        (-70.5, 19.5),
        (-70.5, 12.8),
        (-62.0, 7.2),
        (-40.0, 7.6),
        (-12.0, 8.8),
        (+14.0, 10.0),
    ]
    main_swoosh = LineString(spine_pts).buffer(3.80, cap_style=1, join_style=1, quad_segs=24)
    upper_trail = LineString([(-51.0, 25.2), (-61.0, 21.5), (-65.0, 15.8), (-56.0, 12.0), (-26.0, 13.0)]).buffer(1.70, cap_style=1, join_style=1, quad_segs=16)
    lower_trail = LineString([(-65.5, 7.5), (-50.0, 3.6), (-22.0, 4.2), (+8.0, 5.2)]).buffer(1.65, cap_style=1, join_style=1, quad_segs=16)
    arrowhead = Polygon([(+10.0, +13.6), (+10.0, +6.4), (+6.5, +3.0), (+36.0, +10.0), (+6.5, +17.2)]).buffer(0.55, join_style=1)

    # Pedestals & deck tenons aligned strictly to Part 02's mortise slots at `X = -50.0` and `X = +6.0`!
    ped_L = rounded_rect_poly(15.0, 9.0, r=2.0, cx=-50.0, cy=+4.2)
    ped_R = rounded_rect_poly(15.0, 10.5, r=2.0, cx=+6.0, cy=+5.0)
    atom_cx, atom_cy = -62.0, +12.2
    atom_back = Point(atom_cx, atom_cy).buffer(11.8, quad_segs=48)

    clip_above = Polygon([(-120.0, 0.0), (+60.0, 0.0), (+60.0, +70.0), (-120.0, +70.0)])
    base_2d = unary_union([main_swoosh, upper_trail, lower_trail, arrowhead, ped_L, ped_R, atom_back]).intersection(clip_above)

    m_body = extrude_shapely(base_2d, 5.40, chamfer_top=0.75)
    ridge_swoosh = LineString(spine_pts).buffer(1.95, cap_style=1, join_style=1, quad_segs=20)
    ridge_head = arrowhead.buffer(-1.70, join_style=1)
    m_ridge = extrude_shapely(unary_union([ridge_swoosh, ridge_head]), 2.30, chamfer_top=0.75).translate([0.0, 0.0, 5.00])

    ellipse_outer = affinity.scale(Point(0.0, 0.0).buffer(1.0, quad_segs=48), xfact=14.0, yfact=5.8)
    ellipse_inner = affinity.scale(Point(0.0, 0.0).buffer(1.0, quad_segs=48), xfact=11.3, yfact=3.2)
    orbit_0 = ellipse_outer.difference(ellipse_inner)
    atom_parts: list[mf.Manifold] = []
    for idx, ang in enumerate([0.0, 60.0, 120.0]):
        r_rot = affinity.translate(affinity.rotate(orbit_0, ang, origin=(0.0, 0.0)), xoff=atom_cx, yoff=atom_cy).intersection(clip_above)
        h_orb = 2.50 + idx * 0.55
        atom_parts.append(extrude_shapely(r_rot, h_orb, chamfer_top=0.45).translate([0.0, 0.0, 5.00]))
        ea = math.radians(ang)
        ex = atom_cx + 12.6 * math.cos(ea)
        ey = max(2.8, atom_cy + 12.6 * math.sin(ea))
        atom_parts.append(extrude_shapely(Point(ex, ey).buffer(2.20, quad_segs=28), h_orb + 0.85, chamfer_top=0.85).translate([0.0, 0.0, 5.00]))
    atom_parts.append(extrude_shapely(Point(atom_cx, atom_cy).buffer(3.60, quad_segs=36), 4.20, chamfer_top=1.50).translate([0.0, 0.0, 5.00]))

    # Tenons: 11.36 x 5.36 mm into Part 02's 11.96 x 5.96 mm slots (`0.30 mm/side` PLA Tough slip-fit!)
    tenon_L = rounded_rect_poly(11.36, 4.70, r=0.9, cx=-50.0, cy=-1.85)
    tenon_R = rounded_rect_poly(11.36, 4.70, r=0.9, cx=+6.0, cy=-1.85)
    m_tenons = extrude_shapely(unary_union([tenon_L, tenon_R]), 5.36, chamfer_bot=0.35, chamfer_top=0.35)
    return m_body + m_ridge + m_tenons + mf.Manifold.batch_boolean(atom_parts, mf.OpType.Add)


# ==============================================================================
# Part 10A & 10B: Bold 0.40 mm Nozzle-Hardened S-Wave Plaques (`>= 0.80 mm` strokes!)
# ==============================================================================
def _build_wave_text_manifold(
    text_str: str,
    font_path: str,
    font_size: float,
    span_x: float,
    z_base: float,
    z_top: float,
    tracking_extra: float = 1.0,
    y_line_offset: float = 0.0,
    wave_amp: float = 1.65,
) -> mf.Manifold:
    chars = list(text_str)
    glyph_parts: list[tuple[str, Any, float]] = []
    for ch in chars:
        if ch == " ":
            glyph_parts.append((" ", None, font_size * 0.34))
        elif ch in ("•", "*"):
            glyph_parts.append(("•", "DIAMOND_STUD", font_size * 0.55))
        else:
            sk = bd.Text(ch, font_size=font_size, font_path=font_path, align=(bd.Align.CENTER, bd.Align.CENTER))
            bb = sk.bounding_box()
            glyph_parts.append((ch, sk, float(bb.max.X - bb.min.X)))

    raw_total = sum(w for _, _, w in glyph_parts) + tracking_extra * max(0, len(glyph_parts) - 1)
    scale_x = min(1.0, span_x / max(raw_total, 1.0))
    eff_track = tracking_extra * scale_x
    total_w = sum(w * scale_x for _, _, w in glyph_parts) + eff_track * max(0, len(glyph_parts) - 1)
    cur_x = -0.5 * total_w
    h_ext = z_top - z_base

    manifolds: list[mf.Manifold] = []
    for ch, sk, w in glyph_parts:
        w_s = w * scale_x
        cx = cur_x + 0.5 * w_s
        cur_x += w_s + eff_track
        if sk is None:
            continue
        wy = wave_amp * math.sin(math.pi * cx / 48.0) + y_line_offset
        slope = (wave_amp * math.pi / 48.0) * math.cos(math.pi * cx / 48.0)
        ang_deg = math.degrees(math.atan(slope)) * 0.65
        if sk == "DIAMOND_STUD":
            r_s = 0.36 * font_size
            d_poly = Polygon([(0.0, -r_s), (+r_s, 0.0), (0.0, +r_s), (-r_s, 0.0)]).buffer(0.15, join_style=1)
            manifolds.append(_rot_z(extrude_shapely(d_poly, h_ext, chamfer_top=0.25), ang_deg).translate([cx, wy, z_base]))
            continue
        solid_ch = bd.extrude(sk, amount=h_ext)
        m_ch = qa.bd_to_manifold(solid_ch, tol=0.02, ang_tol=0.08, name=f"glyph_{ord(ch)}")
        if scale_x < 0.999:
            m_ch = m_ch.scale([scale_x, 1.0, 1.0])
        manifolds.append(_rot_z(m_ch, ang_deg).translate([cx, wy, z_base]))

    return mf.Manifold.batch_boolean(manifolds, mf.OpType.Add)


def _build_swave_plaque(
    plaque_len: float,
    dovetail_h: float,
    text_lines: list[tuple[str, str, float, float, float, float]],  # (text, font, size, span_x, track, y_off)
    z_swap_eff: float = 3.60,
    z_tot_eff: float = 5.40,
    add_rivets: bool = True,
) -> mf.Manifold:
    dh = dovetail_h - 0.44  # 0.22 mm/side PLA Tough smooth dovetail slide clearance!
    dt_len = plaque_len - 4.0
    dt_slices: list[mf.Manifold] = []
    n_dt = 9
    dz = 1.80 / n_dt
    for i in range(n_dt):
        shrink = 1.80 * ((i + 0.5) / n_dt)
        dt_slices.append(extrude_shapely(rounded_rect_poly(dt_len - 1.0, dh - 2.0 * shrink, r=1.0), dz + 0.02).translate([0.0, 0.0, i * dz]))
    m_dovetail = mf.Manifold.batch_boolean(dt_slices, mf.OpType.Add)

    xs = np.linspace(-0.5 * plaque_len, +0.5 * plaque_len, 65)
    amp = 1.65
    half_band = 0.5 * dh + 0.25 - amp

    def _wave_poly_at_t(t: float) -> Polygon:
        neck_hy = 0.5 * (dh - 3.60)
        top_pts, bot_pts = [], []
        for u in xs:
            wy = amp * math.sin(math.pi * float(u) / 48.0)
            top_pts.append((float(u), (1.0 - t) * neck_hy + t * (wy + half_band)))
            bot_pts.append((float(u), (1.0 - t) * (-neck_hy) + t * (wy - half_band)))
        return _largest_polygon(Polygon(top_pts + list(reversed(bot_pts))).buffer(0.0))

    flare_slices: list[mf.Manifold] = []
    n_fl = 10
    dz_f = (z_swap_eff - 1.78) / n_fl
    for i in range(n_fl):
        flare_slices.append(extrude_shapely(_wave_poly_at_t((i + 1) / float(n_fl)), dz_f + 0.03).translate([0.0, 0.0, 1.78 + i * dz_f]))

    full_face = _wave_poly_at_t(1.0)
    border_2d = full_face.difference(full_face.buffer(-1.40, join_style=1))
    m_border = extrude_shapely(border_2d, (z_tot_eff - z_swap_eff) + 0.25, chamfer_top=0.25).translate([0.0, 0.0, z_swap_eff - 0.25])

    text_solids = [
        _build_wave_text_manifold(t_str, f_p, f_sz, sp_x, z_swap_eff - 0.30, z_tot_eff, trk, y_off, wave_amp=amp)
        for (t_str, f_p, f_sz, sp_x, trk, y_off) in text_lines
    ]

    extras: list[mf.Manifold] = [m_dovetail, *flare_slices, m_border, *text_solids]
    if add_rivets:
        for sx in (-1.0, +1.0):
            rx = sx * (0.5 * plaque_len - 4.0)
            wy = amp * math.sin(math.pi * rx / 48.0)
            for sy in (-1.0, +1.0):
                ry = wy + sy * (half_band - 3.0)
                extras.append(
                    extrude_shapely(Point(rx, ry).buffer(1.15, quad_segs=20), (z_tot_eff - z_swap_eff) + 0.20, chamfer_top=0.35)
                    .translate([0.0, 0.0, z_swap_eff - 0.25])
                )
    return mf.Manifold.batch_boolean(extras, mf.OpType.Add)


def build_all_plaques() -> dict[str, mf.Manifold]:
    out: dict[str, mf.Manifold] = {}
    out["10A_Plaque_MISS_ZEPP_Wave_Crest"] = _build_swave_plaque(
        plaque_len=PLAQUE_LEN,
        dovetail_h=MAIN_Z1 - MAIN_Z0,
        text_lines=[("MISS ZEPP", FONT_SERIF_BOLD, 13.4, 76.0, 1.1, 0.0)],
        z_swap_eff=3.60,
        z_tot_eff=5.50,
        add_rivets=True,
    )
    # Bold 2-Line Stacked S-Wave Subtitle Banner (`>= 0.80 mm` letter strokes for a 0.40 mm nozzle in PLA Tough!)
    out["10B_Subtitle_TeamVelocity_7thGradeScience"] = _build_swave_plaque(
        plaque_len=PLAQUE_LEN,
        dovetail_h=SUB_Z1 - SUB_Z0,
        text_lines=[
            ("TEAM VELOCITY", FONT_SANS_BOLD, 5.10, 74.0, 0.85, +2.75),
            ("7TH GRADE SCIENCE", FONT_SANS_BOLD, 4.95, 76.0, 0.60, -2.75),
        ],
        z_swap_eff=3.60,
        z_tot_eff=5.10,
        add_rivets=False,
    )
    return out


# ==============================================================================
# Full 3D Assembled Pose Constructor
# ==============================================================================
def assemble_full_station(parts: dict[str, mf.Manifold], gyro_rings: list[mf.Manifold]) -> list[tuple[str, mf.Manifold, tuple[int, int, int]]]:
    navy, gold = COLOR_NAVY_RGB, COLOR_GOLD_RGB
    posed: list[tuple[str, mf.Manifold, tuple[int, int, int]]] = []

    posed.append(("Lower_Chassis", parts["01_Navy_Clockwork_Lower_Chassis"], navy))
    posed.append(("Upper_Deck_Riser", parts["02_Navy_Upper_Deck_And_Ribbon_Riser"].translate([0.0, 0.0, UPPER_DECK_Z0 + 0.02]), navy))

    z_g = GEAR_Z0 + 0.25  # 5.65 mm
    for gk, p_name in [
        ("G5", "04A_Gold_Gear5_PenCup_Carousel_32T"),
        ("G4", "04B_Gold_Gear4_FrontRight_Idler_20T"),
        ("G3", "04C_Gold_Gear3_Center_Master_24T"),
        ("G2", "04D_Gold_Gear2_FrontLeft_Idler_22T"),
        ("G1", "04E_Gold_Gear1_Orrery_Turret_16T"),
        ("GK", "04F_Gold_GearK_Left_ThumbDrive_18T"),
    ]:
        gx, gy = GEAR_SPECS[gk]["xy"]
        posed.append((f"Gear_{gk}", parts[p_name].translate([gx, gy, z_g]), gold))

    # Clicker Switch in exact SILENT detent (`X = P3.x`, Y exact from uncentered CAD coordinates, Z = FLOOR_H + 0.35 = 4.95 mm)
    posed.append(("Clicker_Switch", parts["04G_Gold_Clicker_Mode_Slide_Switch"].translate([GEAR_SPECS["G3"]["xy"][0], 0.0, FLOOR_H + 0.35]), gold))

    # Left Wind-Up Key docked onto GK's top hex spindle (`Z = z_g + 17.25`)
    gkx, gky = GEAR_SPECS["GK"]["xy"]
    posed.append(("Left_WindUp_Key", parts["04H_Gold_Vintage_Clockwork_WindUp_Key"].translate([gkx, gky, z_g + 17.25]), gold))

    # Concentric Rotating Pen Cup Assembly on G5 (`0.35 mm` axial lift above `Part 02`'s Ø56 mm thrust ring at `Z = 15.6 + 6.4 = 22.0` -> `z_cage = 22.35`)
    g5x, g5y = GEAR_SPECS["G5"]["xy"]
    z_cage = UPPER_DECK_Z0 + 6.75  # 22.35 mm (`0.35 mm` over Part 02 thrust ring, engaged cleanly onto G5's `Z = 5.65 + 16.4..20.4 = 22.05..26.05` octagonal shoulder!)
    posed.append(("Gold_Cup_Cage", parts["08_Gold_Octagonal_Filigree_Cup_Cage"].translate([g5x, g5y, z_cage]), gold))
    posed.append(("Navy_Pen_Cup", parts["03_Navy_Octagonal_Fluted_Pen_Cup"].translate([g5x, g5y, z_cage + 5.45]), navy))

    # Concentric Left Orrery Turret + Unfolded 4-Ring Atom Globe (`cx_off = 0.0`!)
    g1x, g1y = GEAR_SPECS["G1"]["xy"]
    z_tur = z_g + 18.00  # 23.65 mm
    posed.append(("Orrery_Turret", parts["06_Gold_Orrery_Crescent_Cradle_Turret"].translate([g1x, g1y, z_tur]), gold))

    rx90 = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
    ry90 = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])
    cur_r = np.eye(3)
    unfolded: list[mf.Manifold] = []
    for idx, mr in enumerate(gyro_rings):
        if idx > 0:
            cur_r = cur_r @ (ry90 if ["Y", "X", "Y"][idx - 1] == "Y" else rx90)
        v, t = qa.manifold_to_verts_tris(mr)
        vc = (v - np.array([0.0, 0.0, ASTRO_ZMID])) @ cur_r.T
        unfolded.append(_rot_x(qa.verts_tris_to_manifold(vc, t, name=f"unf_{idx}"), 90.0).translate([g1x, g1y, z_tur + 88.50]))
    posed.append(("Atom_Armillary_Gyro", mf.Manifold.batch_boolean(unfolded, mf.OpType.Add), gold))

    # Upper Rear Escapement Wheels (`20T` & `16T`) & Tapered Snap Pins (`0.40 mm` wall air gap & `0.40 mm` pin cap gap!)
    for lbl, w_key, p_key, (ex, ez) in (
        ("Escapement_20T", "07A_Gold_Crest_Escapement_Wheel_20T", "07C_Gold_Crest_Escapement_AxlePin_A", ESCAPEMENT_A_XZ),
        ("Escapement_16T", "07B_Gold_Crest_Escapement_Wheel_16T", "07D_Gold_Crest_Escapement_AxlePin_B", ESCAPEMENT_B_XZ),
    ):
        # Rear boss face sits at Y = +17.40; Wheel spans Y = +17.85 .. +23.45 (`0.45 mm` gap to boss!)
        posed.append((lbl, _rot_x(parts[w_key], -90.0).translate([ex, +17.85, ez]), gold))
        # Pin cap inner face (`Z_pin = 1.90`) sits at `Y = +24.00` (`0.55 mm` axial gap to wheel!), pin outer face at `Y = +25.90`!
        posed.append((f"{lbl}_Pin", _rot_x(parts[p_key], +90.0).translate([ex, +25.90, ez]), gold))

    # Slide-In S-Wave Plaques (`10A` MISS ZEPP & `10B` 2-Line TEAM VELOCITY / 7TH GRADE SCIENCE)
    posed.append(("Plaque_MISS_ZEPP", _rot_x(parts["10A_Plaque_MISS_ZEPP_Wave_Crest"], 90.0).translate([BANNER_XC, +2.76, UPPER_DECK_Z0 + 0.5 * (MAIN_Z0 + MAIN_Z1)]), gold))
    posed.append(("Plaque_TEAM_VELOCITY", _rot_x(parts["10B_Subtitle_TeamVelocity_7thGradeScience"], 90.0).translate([BANNER_XC, +2.76, UPPER_DECK_Z0 + 0.5 * (SUB_Z0 + SUB_Z1)]), gold))

    # Sweeping Golden Velocity Arrow & 3D Atom plugged into Part 02's deck slots (`Y = -5.50`)
    posed.append(("Velocity_Arrow_Atom", _rot_x(build_part09_uncentered(), 90.0).translate([0.0, -2.82, UPPER_DECK_Z0 + UPPER_DECK_H + 0.25]), gold))
    return posed


# ==============================================================================
# Export, Verify & Pack Native 4-Plate Bambu Studio `.3mf`
# ==============================================================================
def build_and_verify_all(out_root: Path | None = None) -> dict[str, Any]:
    drive_root = find_drive_root()
    model_dir = out_root or (drive_root / "04_MakerWorld_Models" / MODEL_SLUG)
    for sub in ("02_Paint_And_Finish_Concepts", "04_Blender_Working", "05_Final_STL_Under500k", "06_Bambu_3MF_Profile", "08_Build_Guide"):
        (model_dir / sub).mkdir(parents=True, exist_ok=True)

    stl_dir = model_dir / "05_Final_STL_Under500k"
    tmf_dir = model_dir / "06_Bambu_3MF_Profile"
    work_dir = model_dir / "04_Blender_Working"

    # Remove superseded v1 STLs (`08A`, `08B`, `07A_24T`, `07B_20T`) so the folder stays spotless!
    for old_f in (
        "MW_229_08A_Gold_Octagonal_Filigree_Cup_Cage.stl",
        "MW_229_08B_Gold_Cup_Side_WindUp_Handle.stl",
        "MW_229_07A_Gold_Crest_Escapement_Wheel_24T.stl",
        "MW_229_07B_Gold_Crest_Escapement_Wheel_20T.stl",
    ):
        (stl_dir / old_f).unlink(missing_ok=True)

    print(f"[MW_229 v2 — PLA Tough Hardened] Building parametric solids in -> {model_dir}")
    parts: dict[str, mf.Manifold] = {}
    parts["01_Navy_Clockwork_Lower_Chassis"] = qa.ground_manifold(build_part01_navy_lower_chassis(), center_xy=False)
    parts["02_Navy_Upper_Deck_And_Ribbon_Riser"] = qa.ground_manifold(build_part02_navy_upper_deck_and_riser(), center_xy=False)
    parts["03_Navy_Octagonal_Fluted_Pen_Cup"] = qa.ground_manifold(build_part03_navy_octagonal_pen_cup(), center_xy=False)

    for k, m in build_all_drivetrain_gears().items():
        parts[k] = qa.ground_manifold(m, center_xy=False)

    gyro_rings, m_gyro = build_part05_pip_4ring_atom_gyro()
    parts["05_Gold_PIP_4Ring_Atom_Astrolabe_Gyro"] = qa.ground_manifold(m_gyro, center_xy=False)
    parts["06_Gold_Orrery_Crescent_Cradle_Turret"] = qa.ground_manifold(build_part06_gold_orrery_crescent_turret(), center_xy=False)

    for k, m in build_crest_escapement_parts().items():
        parts[k] = qa.ground_manifold(m, center_xy=False)

    parts["08_Gold_Octagonal_Filigree_Cup_Cage"] = qa.ground_manifold(build_part08_gold_filigree_cup_cage(), center_xy=False)
    parts["09_Gold_Velocity_Arrow_And_3D_Atom"] = qa.ground_manifold(build_part09_uncentered(), center_xy=True)

    for k, m in build_all_plaques().items():
        parts[k] = qa.ground_manifold(m, center_xy=True)

    part_reports: list[dict[str, Any]] = []
    stl_paths_by_key: dict[str, Path] = {}
    for key, m_solid in parts.items():
        stl_path = stl_dir / f"{MODEL_CODE}_{key}.stl"
        qa.write_binary_stl(m_solid, stl_path, header_text=f"CosplayDad3D {MODEL_CODE} v2 {key}")
        stl_paths_by_key[key] = stl_path
        exp_islands = 4 if "PIP_4Ring" in key else 1
        rep = qa.audit_part_stl(
            stl_path,
            expected_islands=exp_islands,
            min_tris=400,
            max_tris=480000,
            min_unique_normals=40,
            max_dim_xy=248.0,
            max_dim_z=248.0,
            min_bed_area_mm2=25.0,
        )
        print(f"  [STL] {stl_path.name}: {rep['dims_mm']} mm | isl={rep['islands']} | oh={rep['steep_overhang_pct']}% -> {'PASS' if rep['passed'] else rep['errors']}")
        part_reports.append(rep)

    # Pack Native 4-Plate Bambu Studio `.3mf` (`21` clean clickable objects!)
    from build_mw100_bambu_3mf import build_native_multiplate_3mf, pack_group_onto_plates

    gold_keys = [
        "04A_Gold_Gear5_PenCup_Carousel_32T",
        "04B_Gold_Gear4_FrontRight_Idler_20T",
        "04C_Gold_Gear3_Center_Master_24T",
        "04D_Gold_Gear2_FrontLeft_Idler_22T",
        "04E_Gold_Gear1_Orrery_Turret_16T",
        "04F_Gold_GearK_Left_ThumbDrive_18T",
        "04G_Gold_Clicker_Mode_Slide_Switch",
        "04H_Gold_Vintage_Clockwork_WindUp_Key",
        "05_Gold_PIP_4Ring_Atom_Astrolabe_Gyro",
        "06_Gold_Orrery_Crescent_Cradle_Turret",
        "07A_Gold_Crest_Escapement_Wheel_20T",
        "07B_Gold_Crest_Escapement_Wheel_16T",
        "07C_Gold_Crest_Escapement_AxlePin_A",
        "07D_Gold_Crest_Escapement_AxlePin_B",
        "08_Gold_Octagonal_Filigree_Cup_Cage",
        "09_Gold_Velocity_Arrow_And_3D_Atom",
    ]
    plaque_keys = ["10A_Plaque_MISS_ZEPP_Wave_Crest", "10B_Subtitle_TeamVelocity_7thGradeScience"]

    def _entries_for(k_list: list[str]) -> list[tuple[Path, str, float, float, dict[str, str]]]:
        ents = []
        for k in k_list:
            p = stl_paths_by_key[k]
            b = trimesh.load_mesh(str(p), force="mesh").bounds
            ents.append((p, k, float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1]), {"enable_support": "0"}))
        return ents

    plates = []
    plates.extend(pack_group_onto_plates("Plate 1 - Midnight Navy Chassis & Riser", COLOR_NAVY_HEX, 1, _entries_for(["01_Navy_Clockwork_Lower_Chassis", "02_Navy_Upper_Deck_And_Ribbon_Riser"]), margin=5.5, gap=5.0))
    plates.extend(pack_group_onto_plates("Plate 2 - Midnight Navy Inner Pen Cup", COLOR_NAVY_HEX, 1, _entries_for(["03_Navy_Octagonal_Fluted_Pen_Cup"]), margin=8.0, gap=6.0))
    plates.extend(pack_group_onto_plates("Plate 3 - Silk Gold Clockwork & Orrery", COLOR_GOLD_HEX, 2, _entries_for(gold_keys), margin=7.0, gap=4.5))
    plates.extend(pack_group_onto_plates("Plate 4 - Flat 3.6mm Swap Name Banners", COLOR_NAVY_HEX, 1, _entries_for(plaque_keys), margin=10.0, gap=8.0))

    out_3mf = tmf_dir / f"{MODEL_CODE}_Miss_Zepp_Clockwork_Velocity_Orrery_MultiPlate.3mf"
    bambu_info = build_native_multiplate_3mf(plates, [COLOR_NAVY_HEX, COLOR_GOLD_HEX], out_3mf, "Miss Zepp Team Velocity Clockwork Orrery Desk Station")
    print(f"  [3MF] Wrote Native 4-Plate Bambu Studio 3MF -> {out_3mf} ({len(plates)} plates)")

    report = {
        "model_code": MODEL_CODE,
        "version": "v2_PLA_Tough_360_Audited",
        "timestamp": datetime.datetime.now().isoformat(),
        "bambu_3mf": str(out_3mf),
        "bambu_info": bambu_info,
        "parts": part_reports,
        "all_parts_passed": all(r["passed"] for r in part_reports),
    }
    (work_dir / "QA_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()
    rep = build_and_verify_all(args.out_dir)
    if not rep["all_parts_passed"]:
        sys.exit(1)
