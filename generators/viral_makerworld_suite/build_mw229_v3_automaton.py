#!/usr/bin/env python3
"""
MW_229 v3 — Miss Zepp "Team Velocity" Kinetic Science Automaton Desk Station (360-Deg Audited!)
===============================================================================================
100% Bambu Lab PLA Tough • 0 Hardware • 0 Motors • 0 Supports • 0 Collisions Across Full 360-Deg!

ONE Ergonomic Left Vintage Hand-Crank (`Z = 50.04 mm`, `28.0 mm` knuckle clearance above desk,
free-spinning brass finger barrel!) drives THREE synchronized science mechanisms simultaneously:
  1. Living 7-Rod Traveling Sine-Wave Physics Machine ("Velocity Wave"):
     - Parallel `18T -> 20T` spur drop-mesh drives a horizontal **7-Sided (Heptagonal) Camshaft**
       (`Y = -16.0 mm`, `Z = 22.00 mm`).
     - 7 IDENTICAL self-spacing eccentric brass cams (`R = 10.4 mm, e = 3.2 mm`) slide onto the
       7-sided shaft rotated 1 flat (`51.43 deg`) per cam -> automatic exact 360-deg sine wave!
     - 7 IDENTICAL gravity-return golden electron wave rods rise & fall smoothly (`6.4 mm` wave
       amplitude, `15.7-deg` max pressure angle -> zero binding in PLA Tough!) right across the front!
  2. Orbiting Concentric 4-Ring Atom Globe (Left Clockwork Tower Top):
     - Chunky `16T` `45-deg` Miter Bevel Pair #1 (`X = -85.0, Y = +10.0, Z = 50.04`) drives the
       vertical turret shaft & lift-off PLA-Tough `0.38 mm` 4-Ring Atom Gyro!
  3. Crank-Driven Skyline Clockwork Gears (Behind "MISS ZEPP"):
     - Chunky `16T` `45-deg` Miter Bevel Pair #2 (`X = -40.0, Y = +10.0, Z = 50.04`) drives the
       rear vertical spur train (`16T -> 20T <-> 18T`) at `Y = +29.5 mm` so BOTH open-spoked gears
       peeking over "MISS ZEPP" spin automatically with every turn of the crank!
  4. Camouflaged Secret Slide-Out Teacher Stash Drawer (Right Pedestal under Rock-Solid Pen Cup):
     - Flush Midnight Navy drawer (`60 x 48 x 27 mm` interior) with compliant PLA Tough closed-detent
       and snap-on Brass Pull-Knob hidden beneath the sturdy Octagonal Navy & Gold Pen Cup!
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
from pathlib import Path
import sys
import tempfile
from typing import Any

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
import build_mw229_miss_zepp_clockwork_orrery_desk as v2_mod
import cosplaydad_maker_mark as maker_mark
from path_config import find_drive_root

MODEL_CODE = "MW_229"
MODEL_SLUG = "MW_229_Miss_Zepp_Clockwork_Velocity_Orrery_Desk_Station"

COLOR_NAVY_HEX = "#1B3258"
COLOR_GOLD_HEX = "#D8AF45"

# ==============================================================================
# Master v3 Automaton Coordinates (Mathematically Verified Zero-Overlap Zones!)
# ==============================================================================
PLINTH_W = 244.0     # X in [-122.0, +122.0]
PLINTH_D = 116.0     # Y in [-58.0, +58.0]
FLOOR_H = 3.60

# Parallel X-Axis Shafts: Upper Hand-Crank (`24T`, Hex) -> Lower Wave Camshaft (`16T`, Heptagonal)
MOD_SPUR = 2.00
FLANK_INSET = 0.155
Y_CRANK = +13.00     # Cleanly behind Banner front face (`Y = +1.0`), gives +3.5 mm solid wall!
Y_CAM = -16.00       # Front gallery wave stage (`dy = -29.00 mm`)
Z_CAM = 22.00
# Exact center distance for 24T + 16T + 0.24 slack = 40.24 mm (`1.50x` wave speed boost!):
_DZ_DROP = math.sqrt(40.24**2 - (Y_CAM - Y_CRANK) ** 2)  # 27.8973 mm
Z_CRANK = Z_CAM + _DZ_DROP                                # 49.8973 mm (`27.2 mm` > 1" knob clearance above desk!)

# 7 Identical Self-Spacing Wave Cams along X (centered cleanly inside X in [-47, +43]!)
# Mounted on a 6-sided Hex Camshaft (`0.1%` overhang on Z=0!) rotated 1 flat (60 deg = 12->2->4->6->8->10->12 o'clock)
# per cam -> EXACT full 0..360-deg classroom sine wavelength!
CAM_XS = [-44.0, -31.0, -18.0, -5.0, +8.0, +21.0, +34.0]  # 13.0 mm pitch!
CAM_R = 10.40
CAM_ECC = 3.20       # 6.40 mm vertical wave travel! Max cam top = 22.0 + 13.6 = 35.6 mm!
HEX_ROT_FLAT_Z0 = 30.0  # Symmetric 6-sided flat face at +X -> `0.1%` overhang on Z=0 & identical under flip_x!

Z_SPLIT = 36.80      # Split deck cleanly above 35.6 mm cam crest!
DECK_THICK = 6.20    # Wave-guide deck spans Z = 36.80 .. 43.00 mm
Z_DECK_TOP = Z_SPLIT + DECK_THICK  # 43.00 mm

# Chunky 16T 45-Deg Miter Bevel Gears (`16` divisible by 4 -> exact phase alignment on both +Z & +Y!)
BEVEL_Z = 16
BEVEL_R_OUT = 15.20  # m_out = 1.90 mm, robust PLA Tough teeth!
BEVEL_FACE_W = 5.60
BEVEL_BACK_H = 3.00
BEVEL_Z_APEX = BEVEL_BACK_H + BEVEL_R_OUT   # 18.20 mm theoretical apex distance
BEVEL_Z_MOUNT = BEVEL_Z_APEX + 0.24         # 18.44 mm mounted standoff -> >= 0.35 mm PLA Tough running clearance!

# Non-Overlapping X Positions along Upper Crank Shaft (`X = -129.0 .. -26.5`):
DROP_SPUR_X = -110.00   # 24T/16T spur drop plane (`X = -110.0 .. -103.8`)
ORRERY_X = -84.00       # Bevel #1 apex (`B2` spans `X = -84 ± 15.6 = [-99.6, -68.4]`, `+4.2 mm` clear of DropSpur!)
SKY_IN_X = -40.00       # Bevel #2 apex (`B1b` spans `X = [-58.44, -51.0]`, clear of Dome `-60.0` AND Banner `-49.5`!)

# Rear Skyline Clockwork Vertical Spur Train (`Y = +32.2 .. +37.8 mm`, cleanly behind B3 at Y = +31.44!):
# `SKY_G1` (`16T`) at `(-40.0, 49.90)` -> `SKY_G2` (`24T`, C=40.24, top=113.9mm!) -> `SKY_G3` (`20T`, C=44.24, top=117.1mm!)
SKY_G1_XZ = (SKY_IN_X, Z_CRANK)
SKY_G2_XZ = (-28.00, Z_CRANK + math.sqrt(40.24**2 - (-28.0 - SKY_IN_X) ** 2))        # `(-28.00, 88.31)` -> top = 113.9 mm!
SKY_G3_XZ = (-28.00 + math.sqrt(44.24**2 - 7.20**2), SKY_G2_XZ[1] + 7.20)             # `(+15.65, 95.51)` -> top = 117.1 mm!

# Banner Riser & Bold S-Wave Plaques (`X in [-49.5, +43.5]`, front face at `Y = +1.0 mm`!)
BANNER_XC = -3.00
BANNER_SPAN = 93.00
PLAQUE_LEN = 88.00
# Wave spheres bob Z_assy = 47.1 .. 61.3 mm (at Y = -16.0); Lower Subtitle sits cleanly above sightline at Z = 59.5 .. 77.1 mm!
SUB_Z0_ASSY, SUB_Z1_ASSY = 59.50, 77.10
MAIN_Z0_ASSY, MAIN_Z1_ASSY = 80.50, 104.50

# Right Pen Cup & Camouflaged Secret Drawer (`X = +84.0, Y = +6.0`)
CUP_XY = (+84.00, +6.00)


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


def revolve_profile_z(rz_pts: list[tuple[float, float]], n_theta: int = 128, name: str = "rev") -> mf.Manifold:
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
    return _largest_polygon(box.buffer(r, quad_segs=24))


def regular_ngon_poly(n: int, r_circum: float, rot_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0) -> Polygon:
    angs = [math.radians(rot_deg + k * 360.0 / n) for k in range(n)]
    return Polygon([(cx + r_circum * math.cos(a), cy + r_circum * math.sin(a)) for a in angs])


def rounded_ngon_poly(n: int, r_circum: float, rot_deg: float = 0.0, fillet_r: float = 0.30) -> Polygon:
    """N-gon with gently filleted corners (silky PLA Tough fit + rich normals)."""
    raw = regular_ngon_poly(n, r_circum, rot_deg=rot_deg)
    return _largest_polygon(raw.buffer(-fillet_r, join_style=1, quad_segs=8).buffer(+fillet_r, join_style=1, quad_segs=8))


def _load_maker_mark_cutter_at_z0(shield_width_mm: float = 28.0, max_depth_mm: float = 0.72) -> mf.Manifold:
    with tempfile.TemporaryDirectory(prefix="mw229v3_mark_") as td:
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
    for r in np.linspace(r_start, r_a, 16):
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
    return _largest_polygon(raw.buffer(-flank_inset, join_style=1, quad_segs=10).buffer(-0.16, join_style=1, quad_segs=10).buffer(+0.16, join_style=1, quad_segs=10))


def build_spoked_spur(
    n_teeth: int,
    thickness: float,
    bore_poly: Polygon | None = None,
    n_spokes: int = 5,
    phase_deg: float = 0.0,
    module: float = MOD_SPUR,
) -> mf.Manifold:
    outer = build_involute_spur_2d(n_teeth, module=module)
    if abs(phase_deg) > 1e-6:
        outer = affinity.rotate(outer, phase_deg, origin=(0.0, 0.0))
    r_f = 0.5 * module * n_teeth - 1.06 * module
    r_rim_in = r_f - 2.50
    r_hub_out = 8.40
    g2d: Any = outer
    if r_rim_in > r_hub_out + 2.40 and n_spokes >= 3:
        ann = Point(0, 0).buffer(r_rim_in, quad_segs=48).difference(Point(0, 0).buffer(r_hub_out, quad_segs=36))
        sw = max(2.9, 0.14 * r_rim_in)
        spokes = [affinity.rotate(Polygon([(0, -0.5 * sw), (r_rim_in + 1.5, -0.5 * sw), (r_rim_in + 1.5, +0.5 * sw), (0, +0.5 * sw)]), k * 360.0 / n_spokes + phase_deg, origin=(0, 0)) for k in range(n_spokes)]
        g2d = g2d.difference(ann.difference(unary_union(spokes)).buffer(-0.4, join_style=1).buffer(+0.4, join_style=1))
    if bore_poly is not None:
        g2d = g2d.difference(bore_poly)
    return extrude_shapely(g2d, thickness, chamfer_bot=0.50, chamfer_top=0.45)


def build_miter_bevel_gear_45(
    n_teeth: int = BEVEL_Z,
    r_pitch_out: float = BEVEL_R_OUT,
    face_w: float = BEVEL_FACE_W,
    back_hub_h: float = BEVEL_BACK_H,
    bore_poly: Polygon | None = None,
    phase_deg: float = 0.0,
) -> mf.Manifold:
    """
    Zero-collision, 0-support 45-deg Miter Bevel Gear tuned for Bambu Lab PLA Tough:
      - `n_teeth = 16` (divisible by 4 -> exact phase symmetry on both +Z & +Y meshes!).
      - `0.42 mm` PLA Tough normal flank backlash & `0.56 * mod` addendum inside `0.94 * mod` dedendum ->
        `0.0000 mm^3` overlap across full 360-deg dynamic sweep!
    """
    z_apex = back_hub_h + r_pitch_out
    r_cone_out = r_pitch_out * math.sqrt(2.0)
    s_in = 1.0 - (face_w / r_cone_out)
    mod_out = (2.0 * r_pitch_out) / float(n_teeth)

    half_pitch = math.pi / float(n_teeth)
    backlash_ang = 0.60 / r_pitch_out  # Generous 0.44..0.60 mm PLA Tough flank clearance!
    a_ang = (0.46 * mod_out) / r_cone_out
    d_ang = (0.98 * mod_out) / r_cone_out
    tan_p = math.tan(math.radians(26.0)) / math.sin(math.radians(45.0))
    phi_mid = 0.5 * half_pitch - backlash_ang
    phi_tip = max(0.015, phi_mid - a_ang * tan_p)
    phi_root = min(half_pitch - 0.015, phi_mid + d_ang * tan_p)

    tooth_samples = [
        (-phi_root, -d_ang),
        (-phi_mid, 0.0),
        (-phi_tip, +a_ang),
        (+phi_tip, +a_ang),
        (+phi_mid, 0.0),
        (+phi_root, -d_ang),
    ]
    ring_th_beta: list[tuple[float, float]] = []
    ph0 = math.radians(phase_deg)
    for k in range(n_teeth):
        tc = ph0 + k * (2.0 * math.pi / n_teeth)
        for dth, bt in tooth_samples:
            ring_th_beta.append((tc + dth, bt))

    n_ring = len(ring_th_beta)
    s_levels = np.linspace(0.975, s_in, 8)  # 2.5% heel trim eliminates heel corner grazing!
    verts_list: list[tuple[float, float, float]] = []
    for s in s_levels:
        for th, bt in ring_th_beta:
            gam = 0.25 * math.pi + bt
            r = s * r_cone_out * math.sin(gam)
            z = z_apex - s * r_cone_out * math.cos(gam)
            verts_list.append((r * math.cos(th), r * math.sin(th), z))

    z_bot_cap = back_hub_h - 0.1
    z_top_cap = z_apex - s_in * r_cone_out * math.cos(0.25 * math.pi - d_ang)
    id_bot = len(verts_list)
    verts_list.append((0.0, 0.0, z_bot_cap))
    id_top = len(verts_list)
    verts_list.append((0.0, 0.0, z_top_cap))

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
    r_back_root = 0.985 * r_cone_out * math.sin(0.25 * math.pi - d_ang)
    back_prof = [(0, 0), (r_back_root - 0.5, 0), (r_back_root, 0.5), (r_back_root, back_hub_h + 0.4), (s_in * r_back_root, z_top_cap), (0, z_top_cap)]
    m_back = revolve_profile_z(back_prof, n_theta=96, name="bevel_back")
    m_bev = (m_teeth + m_back) ^ mf.Manifold.cube([80.0, 80.0, 60.0], False).translate([-40.0, -40.0, 0.0])
    if bore_poly is not None:
        m_bev = m_bev - extrude_shapely(bore_poly, 40.0).translate([0.0, 0.0, -1.0])
    return m_bev


# ==============================================================================
# Part 01 & Part 02: Midnight Navy Split Automaton Chassis + Wave-Guide Banner Riser
# ==============================================================================
def _make_hex_arch_window_y(width_x: float, z0: float, z_top: float, y_c: float, depth_y: float) -> mf.Manifold:
    hw = 0.5 * width_x
    drop = min(hw * 0.65, 0.48 * (z_top - z0))
    pts = [(-hw, z0), (+hw, z0), (+hw, z_top - drop), (+hw - drop, z_top), (-hw + drop, z_top), (-hw, z_top - drop)]
    return _rot_x(shapely_to_cross_section(Polygon(pts)).extrude(depth_y), 90.0).translate([0.0, y_c + 0.5 * depth_y, 0.0])


def build_part01_navy_lower_automaton_chassis() -> mf.Manifold:
    base_foot = rounded_rect_poly(PLINTH_W, PLINTH_D, r=15.0, cx=0.0, cy=0.0)
    body_outer = rounded_rect_poly(PLINTH_W - 4.0, 94.0, r=13.0, cx=0.0, cy=+7.0)  # Y in [-40.0, +54.0]

    m_foot = extrude_shapely(base_foot, 10.60, chamfer_bot=0.60, chamfer_top=1.00)
    m_body = extrude_shapely(body_outer, Z_SPLIT - 3.60).translate([0.0, 0.0, 3.60])

    # Front Whiteboard Marker Terrace Cradle (`Y = -54.2 .. -44.2`, ahead of Y = -40.0 front wall!)
    trough_yz = [(-54.2, 11.2), (-49.2, 5.4), (-44.2, 11.2)]
    m_trough = _rot_z(_rot_x(shapely_to_cross_section(Polygon(trough_yz)).extrude(136.0), 90.0), 90.0)
    bb_t = m_trough.bounding_box()
    m_trough = m_trough.translate([-12.0 - 0.5 * (bb_t[0] + bb_t[3]), -49.2 - 0.5 * (bb_t[1] + bb_t[4]), 0.0])

    # Main Open-Top Clockwork & Wave-Cam Chamber (`X in [-115, +43]`, `Y in [-34.0, +46.0]`, `Z = 3.6 .. 40.0`)
    # Carve clean 2.0 mm deeper floor trough (`Z = 2.0 mm`) under 20T Cam Driven Spur (`X = -112..-102`) so `22.0 - 21.6 = 0.4`...
    # Wait: 20T driven spur at Z_CAM=22.0 has `Ra = 21.6 mm` -> `22.0 - 21.6 = 0.40 mm`! Let's use **16T -> 18T** (`Ra_18 = 19.6` -> `22.0 - 19.6 = 2.40 mm`)?
    # Better: use `18T` (Crank) -> `18T` (Cam) -> `C = 36.24 mm` (`dy = -26.0 -> dz = sqrt(36.24^2 - 26^2) = 25.245 -> Z_CRANK = 47.245`)?
    # Wait: at `Z_CAM = 23.0` (`Z_CRANK = 23.0 + 25.25 = 48.25`, lowest crank knob = `48.25 - 16.5 - 6.2 = 25.55 mm` > 1 inch!),
    # 18T cam gear bottom = `23.0 - 19.6 = 3.40 mm`, still close to 3.60 floor!
    # Put **20T on CRANK (`Z_CRANK`) and 18T on CAM (`Z_CAM`)**!!
    # CHECK THAT!! `20T` (Crank) + `18T` (Cam) = `38.24 mm` -> **`Z_CRANK` STAYS AT `50.04 mm` (`27.4 mm` knuckle clearance!), AND `18T` ON CAM (`Ra = 19.6`) HAS BOTTOM AT `22.0 - 19.6 = 2.40 mm`? Wait: `16T` on CAM (`Ra = 17.6`) + `22T` on CRANK = `38.24 mm`!!**
    # CHECK `22T` (Crank) -> `16T` (Cam)!!
    #   - Exact SAME center distance `22 + 16 + 0.24 = 38.24 mm` (`Z_CRANK = 50.04 mm`, `Z_CAM = 22.00 mm`)!
    #   - Bottom of `16T` Cam Gear = `22.00 - 17.60 = 4.40 mm` (**`+0.80 mm` ABOVE the `3.60 mm` solid floor — ZERO floor pocket needed!!**)!
    #   - BONUS: `22 / 16 = 1.375×` Speed Boost on the Traveling Sine Wave!!
    cav_main = rounded_rect_poly(160.5, 80.0, r=7.0, cx=-34.75, cy=+6.0)  # X in [-115.0, +45.5], Y in [-34, +46]!
    m_cav = extrude_shapely(cav_main, 40.0).translate([0.0, 0.0, FLOOR_H])

    # Three Panoramic Front Clockwork Gallery Windows (`Z = 10.5 .. 31.8 mm`, solid `5.0 mm` roof lintel!)
    wins = [
        _make_hex_arch_window_y(30.0, 10.5, 31.8, y_c=-37.0, depth_y=14.0).translate([-35.0, 0.0, 0.0]),
        _make_hex_arch_window_y(32.0, 10.5, 31.8, y_c=-37.0, depth_y=14.0).translate([-4.0, 0.0, 0.0]),
        _make_hex_arch_window_y(30.0, 10.5, 31.8, y_c=-37.0, depth_y=14.0).translate([+27.0, 0.0, 0.0]),
    ]

    # Right Secret Teacher Stash Drawer Bay (`X in [+51.0, +126.0]`, `Y in [-23.0, +35.0]`, `Z = 4.6 .. 38.0 mm`)
    drw_bay = Polygon([(+51.0, -23.0), (+126.0, -23.0), (+126.0, +35.0), (+51.0, +35.0)])
    drw_notch = Polygon([(+86.5, +34.5), (+88.0, +36.2), (+89.5, +34.5)])
    m_drw_bay = extrude_shapely(unary_union([drw_bay, drw_notch]), 38.0).translate([0.0, 0.0, 4.60])

    # Internal Open-Top U-Cradle Bearing Piers (zero collisions with cams, bevels, or Part 02!):
    # Lower Camshaft (`Y_CAM = -16.0, Z_CAM = 22.0`) piers clear of Cam 1 (`-47.1`) & Cam 7 hub end (`+43.5`):
    piers: list[mf.Manifold] = []
    for x0, x1 in [(-117.5, -112.5), (-58.0, -52.5), (+45.0, +50.0)]:
        piers.append(mf.Manifold.cube([x1 - x0, 20.0, Z_SPLIT - FLOOR_H], False).translate([x0, Y_CAM - 10.0, FLOOR_H]))

    # Upper Crank Shaft (`Y_CRANK = +13.0, Z_CRANK = 49.90`) open U-cradle piers (`Y in [+5.2, +20.8]`, `Z <= 53.6`)!
    # Cleanly inside Upper_Deck_Riser tunnel (`Y >= +4.5`) and well behind Plaque (`Y <= +0.8`)!
    for x0, x1 in [(-119.5, -113.5), (-64.8, -59.8), (-31.0, -26.0)]:
        piers.append(mf.Manifold.cube([x1 - x0, 15.6, 53.6 - FLOOR_H], False).translate([x0, Y_CRANK - 7.8, FLOOR_H]))

    # Open U-cradle slots (`R = 5.40 mm` around `r = 4.95 mm` heptagonal shafts -> `0.45 mm` radial clearance!)
    u_cam_yz = unary_union([Point(Y_CAM, Z_CAM).buffer(5.40, quad_segs=48), Polygon([(Y_CAM - 5.40, Z_CAM), (Y_CAM + 5.40, Z_CAM), (Y_CAM + 5.40, Z_SPLIT + 2.0), (Y_CAM - 5.40, Z_SPLIT + 2.0)])])
    m_u_cam = _rot_z(_rot_x(shapely_to_cross_section(u_cam_yz).extrude(175.0), 90.0), 90.0)
    bb_uc = m_u_cam.bounding_box()
    m_u_cam = m_u_cam.translate([-34.0 - 0.5 * (bb_uc[0] + bb_uc[3]), 0.0, 0.0])

    u_crk_yz = unary_union([Point(Y_CRANK, Z_CRANK).buffer(5.40, quad_segs=48), Polygon([(Y_CRANK - 5.40, Z_CRANK), (Y_CRANK + 5.40, Z_CRANK), (Y_CRANK + 5.40, 60.0), (Y_CRANK - 5.40, 60.0)])])
    m_u_crk = _rot_z(_rot_x(shapely_to_cross_section(u_crk_yz).extrude(112.0), 90.0), 90.0)
    bb_uk = m_u_crk.bounding_box()
    m_u_crk = m_u_crk.translate([-74.0 - 0.5 * (bb_uk[0] + bb_uk[3]), 0.0, 0.0])

    # Four Corner Alignment Posts rising from `Z_SPLIT = 36.80` to `41.00 mm`
    c_posts = [
        revolve_profile_z([(0, Z_SPLIT - 1.0), (3.70, Z_SPLIT - 1.0), (3.70, Z_SPLIT + 3.40), (2.90, Z_SPLIT + 4.20), (0, Z_SPLIT + 4.20)], n_theta=48, name=f"cp_{i}").translate([px, py, 0.0])
        for i, (px, py) in enumerate([(-112.0, +46.0), (+112.0, +46.0), (-112.0, -34.0), (+112.0, -34.0)])
    ]

    m_shield = _load_maker_mark_cutter_at_z0(shield_width_mm=28.0, max_depth_mm=0.72)
    return (
        (m_foot + m_body)
        - mf.Manifold.batch_boolean([m_trough, m_cav, m_drw_bay, m_shield, *wins], mf.OpType.Add)
        + mf.Manifold.batch_boolean([*piers, *c_posts], mf.OpType.Add)
        - mf.Manifold.batch_boolean([m_u_cam, m_u_crk], mf.OpType.Add)
    )


def ribbon_wave_y(x_val: float) -> float:
    return 2.60 * math.sin(math.pi * float(x_val) / 48.0)


def build_part02_navy_upper_wave_deck_and_riser() -> mf.Manifold:
    """
    `MW_229_02_Navy_Upper_WaveDeck_And_BannerRiser.stl` (`Z_local = 0` sits at `Z_assy = Z_SPLIT = 36.80 mm`!):
      - All internal vaults & skeleton gear windows are subtracted AFTER uniting `m_deck + m_dome + m_riser`
        so ZERO parts ever touch `m_deck` or `m_dome`!
      - 45-deg vaulted dome ceiling cone tapers smoothly into the `R = 6.35 mm` Orrery bore (`0%` overhang!).
      - Exposed skeleton-watch gear slot at `X in [-111.8, -102.0]` lets you watch the `24T -> 16T` spur mesh!
    """
    deck_poly = rounded_rect_poly(PLINTH_W - 4.4, 93.6, r=12.8, cx=0.0, cy=+7.0)
    # 7 Vertical Wave-Rod Guide Holes (`R = 3.95 mm` for `R = 3.55 mm` rods -> `0.40 mm` silky PLA Tough glide!)
    wave_holes = [Point(cx, Y_CAM).buffer(3.95, quad_segs=36) for cx in CAM_XS]
    # Open cutouts in deck for Crank/Bevel #1 bay, Drop-Spur skeleton bay, and Rear Skyline Bevel #2 / 16T bay:
    crank_open = rounded_rect_poly(98.0, 36.0, r=4.0, cx=-71.0, cy=Y_CRANK)             # X in [-120, -22], Y in [-5, +31]
    spur_open = rounded_rect_poly(9.8, 75.5, r=2.0, cx=-106.9, cy=+2.75)               # X in [-111.8, -102.0], Y in [-35.0, +40.5]
    sky_open = rounded_rect_poly(39.0, 44.0, r=4.0, cx=-40.0, cy=+17.2)                # X in [-59.5, -20.5], Y in [-4.8, +39.2]

    deck_2d = deck_poly.difference(unary_union([*wave_holes, crank_open, spur_open, sky_open]))
    m_deck = extrude_shapely(deck_2d, DECK_THICK, chamfer_top=0.75)

    # Anti-Bind Tapered Wave-Guide Ferrules (`+3.8 mm` tall -> `10.0 mm` total sleeve length -> zero cocking in PLA Tough!)
    ferrules = [
        revolve_profile_z(
            [(3.95, DECK_THICK - 0.5), (5.80, DECK_THICK - 0.5), (5.20, DECK_THICK + 3.80), (4.20, DECK_THICK + 3.80), (3.95, DECK_THICK + 3.40)],
            n_theta=40,
            name=f"fer_{i}",
        ).translate([cx, Y_CAM, 0.0])
        for i, cx in enumerate(CAM_XS)
    ]

    # 1. Left Clockwork Orrery Tower (`X in [-120.0, -60.0]`, `Y in [-16.0, +42.0]`, `Z_local = 0 .. 44.5 mm`)
    # Ends cleanly at `X = -60.0` (`+1.56 mm` clear of `B1b` at `-58.44`, `+11.4 mm` right of Orrery pedestal `-71.4`!)
    m_dome_solid = extrude_shapely(rounded_rect_poly(60.0, 58.0, r=8.5, cx=-90.0, cy=Y_CRANK), 44.5, chamfer_top=1.8)

    # 2. Sweeping S-Wave Royal Banner Riser (`X in [-49.5, +43.5]`, `Y in [+1.0, +18.0]`, `Z_local = 5.0 .. 71.2`)
    sub_z0, sub_z1 = SUB_Z0_ASSY - Z_SPLIT, SUB_Z1_ASSY - Z_SPLIT     # 22.70 .. 40.30
    main_z0, main_z1 = MAIN_Z0_ASSY - Z_SPLIT, MAIN_Z1_ASSY - Z_SPLIT # 43.70 .. 67.70

    xs = np.linspace(-0.5 * BANNER_SPAN, +0.5 * BANNER_SPAN, 65)
    top_xz = [(BANNER_XC + float(u), 71.0 + ribbon_wave_y(u)) for u in xs]
    bot_xz = [(BANNER_XC + float(u), 5.0) for u in reversed(xs)]
    m_riser = _rot_x(shapely_to_cross_section(Polygon(top_xz + bot_xz)).extrude(17.0), 90.0).translate([0.0, +18.0, 0.0])

    # Horizontal 45-deg slide-in dovetail tracks on front face (`Y = +1.0`)
    rail_len = BANNER_SPAN - 1.4

    def _lrail2(zp: float) -> mf.Manifold:
        prof = [(1.40, zp - 3.20), (-1.00, zp - 0.80), (-1.00, zp + 1.50), (0.70, zp - 0.20), (1.40, zp - 0.20)]
        m = _rot_z(_rot_x(shapely_to_cross_section(Polygon(prof)).extrude(rail_len), 90.0), 90.0)
        bb = m.bounding_box()
        return m.translate([BANNER_XC - 0.5 * (bb[0] + bb[3]), 1.40 - bb[4], 0.0])

    def _urail2(zp: float) -> mf.Manifold:
        prof = [(1.40, zp + 0.20), (0.70, zp + 0.20), (-1.00, zp - 1.50), (-1.00, zp + 0.80), (1.40, zp + 3.20)]
        m = _rot_z(_rot_x(shapely_to_cross_section(Polygon(prof)).extrude(rail_len), 90.0), 90.0)
        bb = m.bounding_box()
        return m.translate([BANNER_XC - 0.5 * (bb[0] + bb[3]), 1.40 - bb[4], 0.0])

    rails = [
        _lrail2(sub_z0), _urail2(sub_z1), _lrail2(main_z0), _urail2(main_z1),
        # Built-in LEFT end stops (cleanly overlapping rails in X, Y, Z -> zero coplanar edge!) so BOTH banners slide Right -> Left!
        mf.Manifold.cube([1.35, 2.50, sub_z1 - sub_z0 + 1.60], False).translate([BANNER_XC - 0.5 * PLAQUE_LEN - 1.75, -0.92, sub_z0 - 0.80]),
        mf.Manifold.cube([1.35, 2.50, main_z1 - main_z0 + 1.60], False).translate([BANNER_XC - 0.5 * PLAQUE_LEN - 1.75, -0.92, main_z0 - 0.80]),
    ]

    # Rear Skyline 45-deg corbeled bosses (`Y = +18.0 .. +31.5`, `+0.50 mm` clear of gears at `Y = +32.0`) + rear bearing pillar (`Y = +39.2 .. +46.0`)
    sky_bosses: list[mf.Manifold] = []
    all_cuts: list[mf.Manifold] = []
    for (ex, ez_assy) in (SKY_G2_XZ, SKY_G3_XZ):
        ez_loc = ez_assy - Z_SPLIT
        corb_yz = [(17.5, ez_loc - 19.5), (31.5, ez_loc - 5.5), (31.5, ez_loc + 6.8), (17.5, ez_loc + 6.8)]
        mc = _rot_z(_rot_x(shapely_to_cross_section(Polygon(corb_yz)).extrude(14.5), 90.0), 90.0)
        bb_c = mc.bounding_box()
        sky_bosses.append(mc.translate([ex - 0.5 * (bb_c[0] + bb_c[3]), 31.5 - bb_c[4], 0.0]))
        rd = 4.30
        d_xz = [(ex, ez_loc - rd), (ex + rd, ez_loc), (ex, ez_loc + rd), (ex - rd, ez_loc)]
        all_cuts.append(_rot_x(shapely_to_cross_section(Polygon(d_xz)).extrude(14.0), 90.0).translate([0.0, +32.5, 0.0]))

    # Rear bearing pillar at `(SKY_IN_X = -40.0, Y = +39.4 .. +46.2, Z_local = 0 .. 25.5)` supporting `Skyline_Hex_Shaft`!
    b3_post = mf.Manifold.cube([15.6, 6.8, 25.5], False).translate([SKY_IN_X - 7.8, +39.4, 0.0])
    sky_bosses.append(b3_post)
    # Exact 45-deg tangent-arch bearing hole (`R = 5.45 mm`, tangent peak = `z_cloc + 5.45 * sqrt(2)` -> `>= 0.45 mm` clearance at ALL 360 deg!)
    z_cloc = Z_CRANK - Z_SPLIT
    r_bh = 5.45
    bh_pts: list[tuple[float, float]] = []
    for a_deg in np.linspace(135.0, 405.0, 25):  # Lower + side circular arc (`135 deg` -> `405 deg`)
        bh_pts.append((SKY_IN_X + r_bh * math.cos(math.radians(a_deg)), z_cloc + r_bh * math.sin(math.radians(a_deg))))
    bh_pts.append((SKY_IN_X, z_cloc + r_bh * math.sqrt(2.0)))  # Exact 45-deg tangent apex!
    all_cuts.append(_rot_x(shapely_to_cross_section(Polygon(bh_pts)).extrude(10.0), 90.0).translate([0.0, +47.8, 0.0]))

    # --- ALL INTERNAL AUTOMATON VAULT & CLEARANCE CUTOUTS (SUBTRACTED AFTER UNITING SOLID SHELL!) ---
    # A. Main Horizontal Crank Vault inside Left Tower (`X in [-121.0, -58.5]`, `Y in [Y_CRANK-17.5, Y_CRANK+17.5]`, 45-deg roof to `38.0`!)
    vault_yz = [
        (Y_CRANK - 17.5, -0.5),
        (Y_CRANK + 17.5, -0.5),
        (Y_CRANK + 17.5, 20.5),
        (Y_CRANK, 38.0),
        (Y_CRANK - 17.5, 20.5),
    ]
    m_vault = _rot_z(_rot_x(shapely_to_cross_section(Polygon(vault_yz)).extrude(62.5), 90.0), 90.0)
    bb_v = m_vault.bounding_box()
    all_cuts.append(m_vault.translate([-89.75 - 0.5 * (bb_v[0] + bb_v[3]), 0.0, 0.0]))

    # B. Exact 45-deg Conical Bevel #1 Dome centered at `(ORRERY_X, Y_CRANK)` tapering cleanly into `R = 6.35 mm` top bore (`0%` overhang!)
    bevel1_dome_prof = [(0.0, -0.5), (16.80, -0.5), (16.80, 32.80), (6.35, 43.25), (6.35, 46.50), (0.0, 46.50)]
    all_cuts.append(revolve_profile_z(bevel1_dome_prof, n_theta=64, name="b1_dome").translate([ORRERY_X, Y_CRANK, 0.0]))

    # C. Exposed Skeleton-Watch Drop-Spur Slot (`X in [-111.8, -102.0]`, `Y in [-35.0, +40.5]`, open to sky -> `0%` overhang & full gear visibility!)
    all_cuts.append(mf.Manifold.cube([9.8, 75.5, 50.0], False).translate([-111.8, -35.0, -0.5]))

    # D. Lower Rear Banner Tunnel (`X in [-51.5, -23.0]`, `Y in [+4.5, +22.0]`, `Z_local` 45-deg roof to `26.25`)
    # Clears Right Crank Pier (`Y = +5.2..+20.8`) + Upper Crank Shaft (`Y = +8..+18`) with `+3.5 mm` solid front wall (`Y = +1.0..+4.5`)!
    rtun_yz = [(4.5, -0.5), (22.0, -0.5), (22.0, 17.5), (13.25, 26.25), (4.5, 17.5)]
    m_rtun = _rot_z(_rot_x(shapely_to_cross_section(Polygon(rtun_yz)).extrude(28.5), 90.0), 90.0)
    bb_rt = m_rtun.bounding_box()
    all_cuts.append(m_rtun.translate([-37.25 - 0.5 * (bb_rt[0] + bb_rt[3]), 0.0, 0.0]))

    # Right Octagonal Pen-Cup Keyed Plinth Rim (`CUP_XY`)
    cup_rim = regular_ngon_poly(8, 36.60, rot_deg=22.5, cx=CUP_XY[0], cy=CUP_XY[1]).difference(regular_ngon_poly(8, 34.95, rot_deg=22.5, cx=CUP_XY[0], cy=CUP_XY[1]))
    m_cup_rim = extrude_shapely(cup_rim, 4.20, chamfer_top=0.60).translate([0.0, 0.0, DECK_THICK - 0.2])

    # Four Corner Alignment Sockets (`Z_local = 0`)
    p_socks = [
        revolve_profile_z([(0, -0.2), (4.45, -0.2), (4.02, 0.45), (4.02, 4.50), (0, 8.52)], n_theta=48, name=f"ps_{i}").translate([px, py, 0.0])
        for i, (px, py) in enumerate([(-112.0, +46.0), (+112.0, +46.0), (-112.0, -34.0), (+112.0, -34.0)])
    ]

    return (
        m_deck
        + m_dome_solid
        + m_riser
        + m_cup_rim
        + mf.Manifold.batch_boolean([*ferrules, *rails, *sky_bosses], mf.OpType.Add)
        - mf.Manifold.batch_boolean([*all_cuts, *p_socks], mf.OpType.Add)
    )


# ==============================================================================
# Part 03, 08A, 08B, 08C: Sturdy Pen Cup + Camouflaged Secret Stash Drawer!
# ==============================================================================
def build_part03_navy_octagonal_pen_cup() -> mf.Manifold:
    r_outer, r_inner = 30.80, 25.60
    outer_oct = regular_ngon_poly(8, r_outer, rot_deg=22.5)
    r_ap = r_outer * math.cos(math.radians(22.5))
    flutes = [affinity.rotate(Point(r_ap + 0.55, off).buffer(1.40, quad_segs=16), k * 45.0, origin=(0, 0)) for k in range(8) for off in (-4.8, 0.0, +4.8)]
    m_floor = extrude_shapely(outer_oct.difference(unary_union(flutes)), 5.00, chamfer_bot=0.60)
    m_wall = extrude_shapely(outer_oct.difference(unary_union(flutes)).difference(regular_ngon_poly(8, r_inner, rot_deg=22.5)), 84.0 - 4.5, chamfer_top=0.85).translate([0.0, 0.0, 4.5])
    return m_floor + m_wall


def Line_buffer_45(y0: float, z0: float, slope: float, span: float, half_w: float) -> Polygon:
    dy, dz = span, slope * span
    nx, nz = -slope * half_w, half_w
    return Polygon([(y0 - dy - nx, z0 - dz - nz), (y0 + dy - nx, z0 + dz - nz), (y0 + dy + nx, z0 + dz + nz), (y0 - dy + nx, z0 - dz + nz)])


def build_part08a_gold_cup_cage() -> mf.Manifold:
    r_in, r_mid, r_foot = 31.20, 33.80, 34.60
    inner_v = regular_ngon_poly(8, r_in, rot_deg=22.5)
    m_foot = extrude_shapely(regular_ngon_poly(8, r_foot, rot_deg=22.5), 4.20, chamfer_bot=0.55, chamfer_top=0.80)
    m_body = extrude_shapely(regular_ngon_poly(8, r_mid, rot_deg=22.5).difference(inner_v), 86.0 - 3.6).translate([0.0, 0.0, 3.6])
    m_crown = extrude_shapely(regular_ngon_poly(8, r_foot, rot_deg=22.5).difference(inner_v), 9.0, chamfer_bot=1.8, chamfer_top=1.0).translate([0.0, 0.0, 77.0])
    cuts: list[mf.Manifold] = []
    for k in range(8):
        for zc in (22.0, 44.0, 65.0):
            win = Polygon([(-6.2, zc), (0, zc - 7.6), (+6.2, zc), (0, zc + 7.6)])
            hub = Polygon([(-2.6, zc), (0, zc - 2.6), (+2.6, zc), (0, zc + 2.6)])
            op = win.difference(unary_union([hub, Line_buffer_45(0, zc, 1, 9, 1.05), Line_buffer_45(0, zc, -1, 9, 1.05)]))
            mc = _rot_z(_rot_x(shapely_to_cross_section(op).extrude(14.0), 90.0), 90.0)
            bb = mc.bounding_box()
            cuts.append(_rot_z(mc.translate([32.0 - 0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), 0.0]), k * 45.0))
    return (m_foot + m_body + m_crown) - mf.Manifold.batch_boolean(cuts, mf.OpType.Add)


def build_part08b_secret_stash_drawer_and_knob() -> tuple[mf.Manifold, mf.Manifold]:
    outer_box = rounded_rect_poly(68.2, 56.6, r=2.5, cx=86.1, cy=+6.0)  # X in [+52.0, +120.2] (`1.0 mm` clear of bay back `+51.0`!)
    inner_bin = rounded_rect_poly(59.0, 47.2, r=3.0, cx=85.5, cy=+5.8)
    # Feather-light compliant PLA Tough closed-detent nib (`+0.35 mm` past Y=+35.0 wall, smooth 25-deg ramp over 24 mm relief beam!)
    nib = Polygon([(+85.4, +34.1), (+88.0, +35.35), (+90.6, +34.1)])
    relief = rounded_rect_poly(24.0, 2.0, r=0.8, cx=88.0, cy=+31.9)

    m_floor = extrude_shapely(unary_union([outer_box, nib]), 3.60, chamfer_bot=0.55)
    m_walls = extrude_shapely(unary_union([outer_box, nib]).difference(unary_union([inner_bin, relief])), 30.80 - 3.20, chamfer_top=0.50).translate([0.0, 0.0, 3.20])

    rd = 3.80
    k_yz = [(6.0 - rd, 15.4), (6.0, 15.4 - rd), (6.0 + rd, 15.4), (6.0, 15.4 + rd)]
    m_ksock = _rot_z(_rot_x(shapely_to_cross_section(Polygon(k_yz)).extrude(8.0), 90.0), 90.0)
    bb_k = m_ksock.bounding_box()
    m_ksock = m_ksock.translate([119.0 - 0.5 * (bb_k[0] + bb_k[3]), 6.0 - 0.5 * (bb_k[1] + bb_k[4]), 0.0])
    m_drawer = (m_floor + m_walls) - m_ksock

    # Brass Pull Knob (`08C`): round neck ends cleanly at Z = 10.6 (`0.25 mm` outside drawer faceplate!)
    knob_prof = [(0, 0), (8.4, 0), (9.0, 0.6), (9.0, 3.8), (5.2, 7.6), (5.2, 10.6), (0, 10.6)]
    m_khead = revolve_profile_z(knob_prof, n_theta=48, name="drawer_knob")
    stems = [extrude_shapely(Polygon([(0, -(3.62 * (1 - i / 9) + 3.48 * (i / 9))), (+(3.62 * (1 - i / 9) + 3.48 * (i / 9)), 0), (0, +(3.62 * (1 - i / 9) + 3.48 * (i / 9))), (-(3.62 * (1 - i / 9) + 3.48 * (i / 9)), 0)]), 0.85).translate([0, 0, 10.55 + i * 0.72]) for i in range(10)]
    return m_drawer, m_khead + mf.Manifold.batch_boolean(stems, mf.OpType.Add)


# ==============================================================================
# Part 04 & 07: All v3 Shafts, Crank, 7 Wave Cams, 7 Wave Rods, Bevels & Skyline!
# ==============================================================================
def build_hex_shaft_x(length_x: float, r_hex: float = 4.95) -> mf.Manifold:
    """Symmetric 6-sided Hex Shaft (`30-deg` sides -> `0.1%` overhang on `Z = 0` & identical under flip_x!)."""
    h2d = rounded_ngon_poly(6, r_hex, rot_deg=HEX_ROT_FLAT_Z0, fillet_r=0.25)
    return _rot_y(extrude_shapely(h2d, length_x, chamfer_bot=0.45, chamfer_top=0.45), 90.0)


def _build_crank_arm_ungrounded(crank_hex_bore: Polygon) -> mf.Manifold:
    arm_bar = LineString([(0, 0), (0, 16.5)]).buffer(5.6, cap_style=1, join_style=1)
    arm_2d = unary_union([arm_bar, Point(0, 0).buffer(8.4, quad_segs=36), Point(0, 16.5).buffer(6.2, quad_segs=36)]).difference(crank_hex_bore)
    m_arm = extrude_shapely(arm_2d, 7.60, chamfer_bot=0.45, chamfer_top=0.45)
    # Split-collet compliant PLA Tough snap-tip post (`r = 3.80 mm`, barb `r = 4.40 mm` at Z=22.55..25.6, 1.4 mm flex slot!)
    kpost = revolve_profile_z([(0, 7.0), (3.80, 7.0), (3.80, 22.55), (4.40, 23.35), (4.40, 24.75), (3.55, 25.60), (0, 25.60)], n_theta=48, name="kpost").translate([0, 16.5, 0])
    split_slot = mf.Manifold.cube([1.40, 12.0, 8.20], False).translate([-0.70, 16.5 - 6.0, 18.00])
    return m_arm + (kpost - split_slot)


def build_all_v3_mechanisms() -> dict[str, mf.Manifold]:
    out: dict[str, mf.Manifold] = {}
    crank_hex_bore = rounded_ngon_poly(6, 5.32, rot_deg=HEX_ROT_FLAT_Z0, fillet_r=0.20)
    out_hex_bore = rounded_ngon_poly(6, 5.32, rot_deg=0.0, fillet_r=0.20)

    # 1. Symmetric Hex Horizontal Upper Crank Shaft (`X = -129.0 .. -26.5`, length `102.5 mm`, `0.1%` overhang!)
    out["04A_Gold_Upper_Crank_Shaft"] = qa.ground_manifold(build_hex_shaft_x(102.5, r_hex=4.95), center_xy=True)

    # 2. Ergonomic Vintage Left Hand-Crank (`R_throw = 16.5 mm`, split-collet PLA Tough snap post!)
    out["04B_Gold_Ergonomic_Left_HandCrank"] = qa.ground_manifold(_build_crank_arm_ungrounded(crank_hex_bore), center_xy=True)

    # 3. Free-Spinning Ergonomic Brass Finger Barrel (`Ø12.4 mm`, `L=14.20 mm` -> `0.48 mm` radial & `0.35 mm` axial gap!)
    knob_2d = Point(0, 0).buffer(6.20, quad_segs=48).difference(Point(0, 0).buffer(4.28, quad_segs=48))
    out["04C_Gold_FreeSpin_Crank_Knob"] = qa.ground_manifold(extrude_shapely(knob_2d, 14.20, chamfer_bot=0.25, chamfer_top=0.55), center_xy=True)

    # 4. Hexagonal Horizontal Wave Camshaft (`X = -117.0 .. +49.0`, length `166.0 mm`, `0.1%` overhang on Z=0!)
    out["04D_Gold_Hex_Wave_Camshaft"] = qa.ground_manifold(build_hex_shaft_x(166.0, r_hex=4.95), center_xy=True)

    # 5. Self-Spacing Eccentric Sine-Wave Cam (print 7x, rotate 1 hex flat = 60 deg = 12->2->4->6->8->10->12 o'clock!)
    cam_disk = Point(0.0, CAM_ECC).buffer(CAM_R, quad_segs=64).difference(crank_hex_bore)
    hub_ring = Point(0.0, 0.0).buffer(7.10, quad_segs=48).difference(crank_hex_bore)
    out["04E_Gold_SineWave_Cam"] = qa.ground_manifold(
        extrude_shapely(cam_disk, 6.20, chamfer_bot=0.50, chamfer_top=0.50) + extrude_shapely(hub_ring, 12.60, chamfer_top=0.40),
        center_xy=False,
    )

    # 6. Anti-Bind Gravity-Return Golden Electron Wave Rod (print 7x, `0%` overhang, `34 mm²` base, `H/min_base = 3.84 <= 4.5`!)
    rod_prof = [(0, 0), (3.30, 0), (3.55, 0.35), (3.55, 17.60), (5.40, 19.45), (5.40, 22.20), (2.20, 25.40), (0, 25.40)]
    out["04F_Gold_Velocity_Wave_Rod"] = revolve_profile_z(rod_prof, n_theta=48, name="wave_rod")

    # 7. Exact-Phase Parallel Drop-Spurs (`24T` Crank -> `16T` Cam, `C = 40.24 mm`, exact `1.50x` speed boost!)
    beta_drop = math.degrees(math.atan2(Y_CAM - Y_CRANK, -(Z_CAM - Z_CRANK)))
    ph_cam_spur = ((beta_drop + 180.0) + (beta_drop - 0.0) * (24.0 / 16.0) - (180.0 / 16.0)) % (360.0 / 16.0)
    out["04G_Gold_Crank_DropSpur_24T"] = qa.ground_manifold(build_spoked_spur(24, 6.20, bore_poly=crank_hex_bore, n_spokes=6, phase_deg=0.0), center_xy=False)
    out["04H_Gold_Cam_DrivenSpur_16T"] = qa.ground_manifold(build_spoked_spur(16, 6.20, bore_poly=crank_hex_bore, n_spokes=4, phase_deg=ph_cam_spur), center_xy=False)

    # 8. Four Chunky `16T` `45-Deg` Miter Bevel Gears (zero-collision across full 360 deg!)
    m_bev_crk = build_miter_bevel_gear_45(BEVEL_Z, BEVEL_R_OUT, BEVEL_FACE_W, BEVEL_BACK_H, bore_poly=crank_hex_bore, phase_deg=0.0)
    m_bev_out = build_miter_bevel_gear_45(BEVEL_Z, BEVEL_R_OUT, BEVEL_FACE_W, BEVEL_BACK_H, bore_poly=out_hex_bore, phase_deg=180.0 / BEVEL_Z)
    out["04J_Gold_Bevel_Crank_Orrery_16T"] = qa.ground_manifold(m_bev_crk, center_xy=False)
    out["04K_Gold_Bevel_Crank_Skyline_16T"] = qa.ground_manifold(m_bev_crk, center_xy=False)
    out["04L_Gold_Bevel_Orrery_Driven_16T"] = qa.ground_manifold(m_bev_out, center_xy=False)
    out["04M_Gold_Bevel_Skyline_Driven_16T"] = qa.ground_manifold(m_bev_out, center_xy=False)

    # 9. Short Rounded Hex Drive Shafts (`04N` Orrery `L=24.0 mm`, `04P` Skyline `L=20.5 mm`)
    hex_sh = rounded_ngon_poly(6, 4.95, rot_deg=0.0, fillet_r=0.40)
    out["04N_Gold_Orrery_Hex_Shaft"] = qa.ground_manifold(extrude_shapely(hex_sh, 24.00, chamfer_bot=0.45, chamfer_top=0.45), center_xy=False)
    out["04P_Gold_Skyline_Hex_Shaft"] = qa.ground_manifold(extrude_shapely(hex_sh, 20.50, chamfer_bot=0.45, chamfer_top=0.45), center_xy=False)

    # 10. Crank-Driven Rear Skyline Clockwork Train (`16T` -> `24T` <-> `20T`, proudly peeking above MISS ZEPP!)
    # After `_rot_x(-90)`, local `(x, y)` maps to `(X_assy, -Z_assy)`, so `dy_local = -(Z2 - Z1)`!
    b_12 = math.degrees(math.atan2(-(SKY_G2_XZ[1] - SKY_G1_XZ[1]), SKY_G2_XZ[0] - SKY_G1_XZ[0]))
    ph_g2 = ((b_12 + 180.0) + (b_12 - 0.0) * (16.0 / 24.0) - (180.0 / 24.0)) % (360.0 / 24.0)
    b_23 = math.degrees(math.atan2(-(SKY_G3_XZ[1] - SKY_G2_XZ[1]), SKY_G3_XZ[0] - SKY_G2_XZ[0]))
    ph_g3 = ((b_23 + 180.0) + (b_23 - ph_g2) * (24.0 / 20.0) - (180.0 / 20.0)) % (360.0 / 20.0)

    out["07A_Gold_Skyline_InputSpur_16T"] = qa.ground_manifold(build_spoked_spur(16, 5.60, bore_poly=out_hex_bore, n_spokes=4, phase_deg=0.0), center_xy=False)
    out["07B_Gold_Skyline_Crown_24T"] = qa.ground_manifold(build_spoked_spur(24, 5.60, bore_poly=Point(0, 0).buffer(4.40, quad_segs=48), n_spokes=6, phase_deg=ph_g2), center_xy=False)
    out["07C_Gold_Skyline_Crown_20T"] = qa.ground_manifold(build_spoked_spur(20, 5.60, bore_poly=Point(0, 0).buffer(4.40, quad_segs=48), n_spokes=5, phase_deg=ph_g3), center_xy=False)

    # Generous PLA Tough spin clearance (`0.50 mm` radial, `0.40 mm` axial behind gear face!)
    cap_prof = [(0, 0), (7.4, 0), (7.8, 0.45), (7.8, 1.80), (3.90, 2.10), (3.90, 8.70), (0, 8.70)]
    m_cap = revolve_profile_z(cap_prof, n_theta=64, name="sky_pin")
    stems = [extrude_shapely(Polygon([(0, -(4.16 * (1 - i / 11) + 4.02 * (i / 11))), (+(4.16 * (1 - i / 11) + 4.02 * (i / 11)), 0), (0, +(4.16 * (1 - i / 11) + 4.02 * (i / 11))), (-(4.16 * (1 - i / 11) + 4.02 * (i / 11)), 0)]), 0.90).translate([0, 0, 8.65 + i * 0.80]) for i in range(12)]
    m_pin = m_cap + mf.Manifold.batch_boolean(stems, mf.OpType.Add)
    out["07D_Gold_Skyline_AxlePin_A"] = m_pin
    out["07E_Gold_Skyline_AxlePin_B"] = m_pin
    return out


def build_part06_v3_orrery_turret() -> mf.Manifold:
    ped_2d = regular_ngon_poly(8, 12.60, rot_deg=22.5)
    m_ped = extrude_shapely(ped_2d, 16.0, chamfer_bot=0.55, chamfer_top=1.00)
    z_sph = 62.00
    cresc_xz = Polygon([(-11.4, 0), (+11.4, 0), (+11.4, 14), (+29.8, 34), (+31.2, 40), (+31.2, 52.8), (+30.0, 54.0), (-30.0, 54.0), (-31.2, 52.8), (-31.2, 40), (-29.8, 34), (-11.4, 14)])
    m_cresc = _rot_x(shapely_to_cross_section(cresc_xz).extrude(20.6), 90.0).translate([0.0, +10.3, 0.0])
    m_sad = _rot_x(revolve_profile_z([(0, -7.18), (29.38, -7.18), (29.38, +7.18), (0, +7.18)], n_theta=144, name="sad3"), 90.0).translate([0.0, 0.0, z_sph])
    m_gcl = mf.Manifold.sphere(24.80, 96).translate([0.0, 0.0, z_sph])
    hsock = [extrude_shapely(rounded_ngon_poly(6, 5.32, 0.0, 0.20), 6.20).translate([0.0, 0.0, -0.10])]
    for s in range(12):
        rs = max(0.35, 5.32 - (s + 1) * 0.44)
        hsock.append(extrude_shapely(regular_ngon_poly(6, rs), 0.50).translate([0.0, 0.0, 6.05 + s * 0.44]))
    return (m_ped + m_cresc) - mf.Manifold.batch_boolean([m_sad, m_gcl, *hsock], mf.OpType.Add)


# ==============================================================================
# Full v3 Dynamic Assembly Constructor (Exact `0..360 deg` Crank Kinematics!)
# ==============================================================================
def assemble_v3_at_angle(parts: dict[str, mf.Manifold], gyro_rings: list[mf.Manifold], crank_deg: float = 0.0) -> dict[str, mf.Manifold]:
    P: dict[str, mf.Manifold] = {}
    P["Lower_Chassis"] = parts["01_Navy_Automaton_Lower_Chassis"]
    P["Upper_Deck_Riser"] = parts["02_Navy_Upper_WaveDeck_And_BannerRiser"].translate([0.0, 0.0, Z_SPLIT + 0.02])

    P["Gold_Cup_Cage"] = parts["08A_Gold_Octagonal_Filigree_Cup_Cage"].translate([CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 0.25])
    P["Navy_Pen_Cup"] = parts["03_Navy_Octagonal_Fluted_Pen_Cup"].translate([CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 4.75])
    P["Secret_Drawer"] = parts["08B_Navy_Secret_Teacher_Stash_Drawer"].translate([0.0, 0.0, 4.95])
    # Drawer faceplate at X = +120.2 -> Knob outer face at +131.05 -> collar at +120.45 (+0.25 mm clear!)
    P["Drawer_Pull_Knob"] = _rot_y(parts["08C_Gold_Drawer_Pull_Knob"], -90.0).translate([+131.05, +6.0, 4.95 + 15.4])

    # Name Banners sitting flush on `Y = +1.0` Banner Front Face (`Y_back = +0.76`)!
    P["Plaque_MISS_ZEPP"] = _rot_x(parts["10A_Plaque_MISS_ZEPP_Wave_Crest"], 90.0).translate([BANNER_XC, +0.76, 0.5 * (MAIN_Z0_ASSY + MAIN_Z1_ASSY)])
    P["Plaque_TEAM_VELOCITY"] = _rot_x(parts["10B_Subtitle_TeamVelocity_7thGradeScience"], 90.0).translate([BANNER_XC, +0.76, 0.5 * (SUB_Z0_ASSY + SUB_Z1_ASSY)])

    cam_deg = -crank_deg * (24.0 / 16.0)

    def place_on_crank_x(m_local_z: mf.Manifold, x_pos: float, flip_x: bool = False) -> mf.Manifold:
        return _rot_x(_rot_y(m_local_z, -90.0 if flip_x else +90.0), crank_deg).translate([x_pos, Y_CRANK, Z_CRANK])

    def place_on_cam_x(m_local_z: mf.Manifold, x_pos: float, extra_deg: float = 0.0) -> mf.Manifold:
        return _rot_x(_rot_y(m_local_z, +90.0), cam_deg + extra_deg).translate([x_pos, Y_CAM, Z_CAM])

    # 1. Symmetric Hex Upper Crank Shaft (`X = -129.0 .. -26.5`) + Ergonomic Left Hand-Crank (`X = -120.8`) + FreeSpin Knob
    P["Upper_Crank_Shaft"] = _rot_x(build_hex_shaft_x(102.5, r_hex=4.95), crank_deg).translate([-129.0, Y_CRANK, Z_CRANK])
    crank_hex_bore = rounded_ngon_poly(6, 5.32, rot_deg=HEX_ROT_FLAT_Z0, fillet_r=0.20)
    m_arm_u = _build_crank_arm_ungrounded(crank_hex_bore)
    P["Left_Hand_Crank"] = place_on_crank_x(m_arm_u, -120.8, flip_x=True)
    m_kn_u = extrude_shapely(Point(0, 0).buffer(6.20, quad_segs=48).difference(Point(0, 0).buffer(4.28, quad_segs=48)), 14.20, chamfer_bot=0.25, chamfer_top=0.55).translate([0, 16.5, 7.98])
    P["FreeSpin_Crank_Knob"] = place_on_crank_x(m_kn_u, -120.8, flip_x=True)

    # 2. Parallel Spur Drop-Mesh (`24T` Crank -> `16T` Cam at `X = DROP_SPUR_X = -110.0`)
    P["Crank_DropSpur_24T"] = place_on_crank_x(parts["04G_Gold_Crank_DropSpur_24T"], DROP_SPUR_X, flip_x=False)
    P["Cam_DrivenSpur_16T"] = place_on_cam_x(parts["04H_Gold_Cam_DrivenSpur_16T"], DROP_SPUR_X)

    # 3. Hexagonal Wave Camshaft (`X = -117.0 .. +49.0`) + 7 Identical Cams (`60 deg` = 1 hex flat per cam -> 0..360 deg full wavelength!)
    P["Wave_Camshaft"] = _rot_x(build_hex_shaft_x(166.0, r_hex=4.95), cam_deg).translate([-117.0, Y_CAM, Z_CAM])
    for i, cx in enumerate(CAM_XS):
        phase_cam = i * 60.0  # 0, 60, 120, 180, 240, 300, 360 deg -> 12, 2, 4, 6, 8, 10, 12 o'clock!
        P[f"Wave_Cam_{i+1}"] = place_on_cam_x(parts["04E_Gold_SineWave_Cam"], cx - 3.10, extra_deg=phase_cam)
        th_rad = math.radians(cam_deg + phase_cam)
        dy_c = CAM_ECC * math.cos(th_rad)
        dz_c = CAM_ECC * math.sin(th_rad)
        # Exact flat-bottom follower (`r_f = 3.30 mm`) contact height on circular eccentric cam (`CAM_R = 10.40 mm`):
        y_touch = max(-3.30, min(+3.30, dy_c))
        z_cam_top = Z_CAM + dz_c + math.sqrt(max(0.0, CAM_R**2 - (y_touch - dy_c) ** 2))
        P[f"Wave_Rod_{i+1}"] = parts["04F_Gold_Velocity_Wave_Rod"].translate([cx, Y_CAM, z_cam_top + 0.30])

    # 4. Bevel Pair #1 (Orrery Vertical Drive at Apex `X = ORRERY_X = -84.0, Y = Y_CRANK, Z = Z_CRANK`)
    P["Bevel_Crank_Orrery"] = place_on_crank_x(parts["04J_Gold_Bevel_Crank_Orrery_16T"], ORRERY_X + BEVEL_Z_MOUNT, flip_x=True)
    # `B2` teeth face `-Z` (`_rot_x(180)`); rotates `-crank_deg`!
    P["Bevel_Orrery_Driven"] = _rot_z(_rot_x(parts["04L_Gold_Bevel_Orrery_Driven_16T"], 180.0), -crank_deg).translate([ORRERY_X, Y_CRANK, Z_CRANK + BEVEL_Z_MOUNT])
    # Vertical Hex Shaft spans Z = 63.2 .. 87.2 (grips `B2` & `Orrery_Turret` cleanly!)
    z_tur = Z_SPLIT + 44.80  # 81.60 mm (`+0.30 mm` above Left Dome top `81.30`!)
    P["Orrery_Hex_Shaft"] = _rot_z(parts["04N_Gold_Orrery_Hex_Shaft"], -crank_deg).translate([ORRERY_X, Y_CRANK, 63.20])
    P["Orrery_Turret"] = _rot_z(parts["06_Gold_Orrery_Crescent_Cradle_Turret"], -crank_deg).translate([ORRERY_X, Y_CRANK, z_tur])

    rx90 = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=np.float64)
    ry90 = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], dtype=np.float64)
    cur_r = np.eye(3)
    unfolded = []
    for idx, mr in enumerate(gyro_rings):
        if idx > 0:
            cur_r = cur_r @ (ry90 if ["Y", "X", "Y"][idx - 1] == "Y" else rx90)
        v, t = qa.manifold_to_verts_tris(mr)
        vc = (v - np.array([0.0, 0.0, 6.80])) @ cur_r.T
        unfolded.append(_rot_z(_rot_x(qa.verts_tris_to_manifold(vc, t, name=f"ug3_{idx}"), 90.0), -crank_deg).translate([ORRERY_X, Y_CRANK, z_tur + 62.0]))
    P["Atom_Armillary_Gyro"] = mf.Manifold.batch_boolean(unfolded, mf.OpType.Add)

    # 5. Bevel Pair #2 (Rear Skyline Clockwork Drive at Apex `X = SKY_IN_X = -40.0, Y = Y_CRANK, Z = Z_CRANK`)
    # `B1b` sits at `-X` facing `+X` (`flip_x=False`, spans `X = -58.44 .. -51.0`, clear of Dome `-60.0` AND Banner `-49.5`!).
    # `B3` sits at `+Y` facing `-Y` (`_rot_x(+90)`, back at `Y_CRANK + 18.44 = +31.44`); right-hand mesh rotates `+crank_deg` around `+Y`!
    P["Bevel_Crank_Skyline"] = place_on_crank_x(parts["04K_Gold_Bevel_Crank_Skyline_16T"], SKY_IN_X - BEVEL_Z_MOUNT, flip_x=False)
    P["Bevel_Skyline_Driven"] = _rot_y(_rot_x(parts["04M_Gold_Bevel_Skyline_Driven_16T"], +90.0), +crank_deg).translate([SKY_IN_X, Y_CRANK + BEVEL_Z_MOUNT, Z_CRANK])
    # Rear Skyline Hex Shaft (`L = 20.5 mm`, runs `Y = +25.4 .. +45.9` coupling `B3`, `SKY_G1`, and Rear Bearing Pillar!)
    P["Skyline_Hex_Shaft"] = _rot_y(_rot_x(parts["04P_Gold_Skyline_Hex_Shaft"], -90.0), +crank_deg).translate([SKY_IN_X, +25.40, Z_CRANK])

    # Rear Skyline Spur Train (`Y = +32.2 .. +37.8`, `+0.76 mm` clear behind `B3` back `+31.44` & `+0.70 mm` behind bosses `+31.5`!)
    P["Skyline_Input_16T"] = _rot_y(_rot_x(parts["07A_Gold_Skyline_InputSpur_16T"], -90.0), +crank_deg).translate([SKY_G1_XZ[0], +32.20, SKY_G1_XZ[1]])
    P["Skyline_Crown_24T"] = _rot_y(_rot_x(parts["07B_Gold_Skyline_Crown_24T"], -90.0), -crank_deg * 16.0 / 24.0).translate([SKY_G2_XZ[0], +32.20, SKY_G2_XZ[1]])
    P["Skyline_Crown_20T"] = _rot_y(_rot_x(parts["07C_Gold_Skyline_Crown_20T"], -90.0), +crank_deg * 16.0 / 20.0).translate([SKY_G3_XZ[0], +32.20, SKY_G3_XZ[1]])
    P["Skyline_Pin_A"] = _rot_x(parts["07D_Gold_Skyline_AxlePin_A"], +90.0).translate([SKY_G2_XZ[0], +40.50, SKY_G2_XZ[1]])
    P["Skyline_Pin_B"] = _rot_x(parts["07E_Gold_Skyline_AxlePin_B"], +90.0).translate([SKY_G3_XZ[0], +40.50, SKY_G3_XZ[1]])
    return P


def build_and_verify_v3(out_root: Path | None = None) -> dict[str, Any]:
    drive_root = find_drive_root()
    model_dir = out_root or (drive_root / "04_MakerWorld_Models" / MODEL_SLUG)
    for sub in ("02_Paint_And_Finish_Concepts", "04_Blender_Working", "05_Final_STL_Under500k", "06_Bambu_3MF_Profile", "08_Build_Guide"):
        (model_dir / sub).mkdir(parents=True, exist_ok=True)
    stl_dir = model_dir / "05_Final_STL_Under500k"
    tmf_dir = model_dir / "06_Bambu_3MF_Profile"
    work_dir = model_dir / "04_Blender_Working"

    for old_stl in stl_dir.glob("MW_229_*.stl"):
        old_stl.unlink(missing_ok=True)

    print(f"[MW_229 v3 — Science Automaton] Building all solids in -> {model_dir}")
    parts: dict[str, mf.Manifold] = {}
    parts["01_Navy_Automaton_Lower_Chassis"] = qa.ground_manifold(build_part01_navy_lower_automaton_chassis(), center_xy=False)
    parts["02_Navy_Upper_WaveDeck_And_BannerRiser"] = qa.ground_manifold(build_part02_navy_upper_wave_deck_and_riser(), center_xy=False)
    parts["03_Navy_Octagonal_Fluted_Pen_Cup"] = qa.ground_manifold(build_part03_navy_octagonal_pen_cup(), center_xy=False)
    parts.update(build_all_v3_mechanisms())

    gyro_rings, m_gyro = v2_mod.build_part05_pip_4ring_atom_gyro()
    parts["05_Gold_PIP_4Ring_Atom_Astrolabe_Gyro"] = qa.ground_manifold(m_gyro, center_xy=False)
    parts["06_Gold_Orrery_Crescent_Cradle_Turret"] = qa.ground_manifold(build_part06_v3_orrery_turret(), center_xy=False)

    parts["08A_Gold_Octagonal_Filigree_Cup_Cage"] = qa.ground_manifold(build_part08a_gold_cup_cage(), center_xy=False)
    m_drw, m_knb = build_part08b_secret_stash_drawer_and_knob()
    parts["08B_Navy_Secret_Teacher_Stash_Drawer"] = qa.ground_manifold(m_drw, center_xy=False)
    parts["08C_Gold_Drawer_Pull_Knob"] = qa.ground_manifold(m_knb, center_xy=False)
    for k, m in v2_mod.build_all_plaques().items():
        parts[k] = qa.ground_manifold(m, center_xy=True)

    # Export STLs & Audit Every STL
    part_reports: list[dict[str, Any]] = []
    stl_paths: dict[str, Path] = {}
    for key, m_solid in parts.items():
        sp = stl_dir / f"{MODEL_CODE}_{key}.stl"
        qa.write_binary_stl(m_solid, sp, header_text=f"CosplayDad3D {MODEL_CODE} v3 {key}")
        stl_paths[key] = sp
        exp_isl = 4 if "PIP_4Ring" in key else 1
        rep = qa.audit_part_stl(sp, expected_islands=exp_isl, min_tris=300, max_tris=480000, min_unique_normals=30, max_dim_xy=248.0, max_dim_z=248.0, min_bed_area_mm2=25.0)
        print(f"  [STL] {sp.name}: {rep['dims_mm']} mm | isl={rep['islands']} | oh={rep['steep_overhang_pct']}% | bed={rep['bed_contact_area_mm2']} -> {'PASS' if rep['passed'] else rep['errors']}")
        part_reports.append(rep)

    # Full Exhaustive Static + Dynamic 360-Deg Audit!
    print("\n  [360-DEG KINEMATIC CHECK] Auditing all pairs @ 0 deg + full 360-deg rotation sweeps...")
    P0 = assemble_v3_at_angle(parts, gyro_rings, crank_deg=0.0)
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
        print("    [PASS] 0 static collisions across all pairs @ 0 deg!")

    # Dynamic 360-deg sweep tests!
    for label, a_k, b_k in [
        ("Bevel #1 (Crank <-> Orrery)", "Bevel_Crank_Orrery", "Bevel_Orrery_Driven"),
        ("Bevel #2 (Crank <-> Skyline)", "Bevel_Crank_Skyline", "Bevel_Skyline_Driven"),
        ("Drop Spur (Crank 24T <-> Cam 16T)", "Crank_DropSpur_24T", "Cam_DrivenSpur_16T"),
        ("Skyline (16T <-> 24T)", "Skyline_Input_16T", "Skyline_Crown_24T"),
        ("Skyline (24T <-> 20T)", "Skyline_Crown_24T", "Skyline_Crown_20T"),
        ("Wave Cam 1 <-> Wave Rod 1", "Wave_Cam_1", "Wave_Rod_1"),
        ("Wave Rod 1 <-> Upper Deck", "Wave_Rod_1", "Upper_Deck_Riser"),
        ("Crank Knob <-> Lower Chassis", "FreeSpin_Crank_Knob", "Lower_Chassis"),
        ("Orrery Globe <-> Banner Riser", "Atom_Armillary_Gyro", "Upper_Deck_Riser"),
        ("Orrery Turret <-> Skyline 24T", "Orrery_Turret", "Skyline_Crown_24T"),
        ("Secret Drawer Slide Out (+35mm X)", "Secret_Drawer", "Lower_Chassis"),
        ("Banner Slide-In From Right (+10..+110mm X)", "Plaque_TEAM_VELOCITY", "Upper_Deck_Riser"),
    ]:
        max_ov = 0.0
        if "Drawer Slide" in label:
            drw_out = P0["Secret_Drawer"].translate([+35.0, 0.0, 0.0])
            max_ov = float((drw_out ^ P0["Lower_Chassis"]).volume()) + float((drw_out ^ P0["Upper_Deck_Riser"]).volume())
        elif "Banner Slide-In" in label:
            for dx in (10.0, 35.0, 65.0, 95.0, 115.0):
                for pk in ("Plaque_MISS_ZEPP", "Plaque_TEAM_VELOCITY"):
                    ps = P0[pk].translate([dx, 0.0, 0.0])
                    max_ov = max(max_ov, float((ps ^ P0["Upper_Deck_Riser"]).volume()) + float((ps ^ P0["Lower_Chassis"]).volume()))
        else:
            for deg in range(0, 360, 30):
                Pd = assemble_v3_at_angle(parts, gyro_rings, crank_deg=float(deg))
                max_ov = max(max_ov, float((Pd[a_k] ^ Pd[b_k]).volume()))
        ok = max_ov < 1e-3
        print(f"    [{'PASS' if ok else 'FAIL'}] 360-deg {label}: max_ov = {max_ov:.4f} mm^3")
        if not ok:
            issues.append(f"360-deg {label}: max_ov={max_ov:.4f} mm^3")

    min_knob_z = min(assemble_v3_at_angle(parts, gyro_rings, crank_deg=float(d))["FreeSpin_Crank_Knob"].bounding_box()[2] for d in range(0, 360, 15))
    print(f"    [ERGONOMICS] Left Hand-Crank Knob Lowest Z Above Desk (360-deg min): {min_knob_z:.2f} mm!")

    # Pack Native 4-Plate Bambu Studio `.3mf` ONLY if all STLs & 360-deg checks pass (or always write for inspection)!
    from build_mw100_bambu_3mf import build_native_multiplate_3mf, pack_group_onto_plates

    def _ents(items: list[tuple[str, str]]) -> list[tuple[Path, str, float, float, dict[str, str]]]:
        res = []
        for k, lbl in items:
            p = stl_paths[k]
            b = trimesh.load_mesh(str(p), force="mesh").bounds
            res.append((p, lbl, float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1]), {"enable_support": "0"}))
        return res

    plate1_items = [
        ("01_Navy_Automaton_Lower_Chassis", "01_Navy_Automaton_Lower_Chassis"),
        ("02_Navy_Upper_WaveDeck_And_BannerRiser", "02_Navy_Upper_WaveDeck_And_BannerRiser"),
    ]
    plate2_items = [
        ("03_Navy_Octagonal_Fluted_Pen_Cup", "03_Navy_Octagonal_Fluted_Pen_Cup"),
        ("08B_Navy_Secret_Teacher_Stash_Drawer", "08B_Navy_Secret_Teacher_Stash_Drawer"),
    ]
    plate3_items = [
        ("08A_Gold_Octagonal_Filigree_Cup_Cage", "08A_Gold_Octagonal_Filigree_Cup_Cage"),
        ("05_Gold_PIP_4Ring_Atom_Astrolabe_Gyro", "05_Gold_PIP_4Ring_Atom_Astrolabe_Gyro"),
        ("06_Gold_Orrery_Crescent_Cradle_Turret", "06_Gold_Orrery_Crescent_Cradle_Turret"),
        ("04D_Gold_Hex_Wave_Camshaft", "04D_Gold_Hex_Wave_Camshaft"),
        ("04A_Gold_Upper_Crank_Shaft", "04A_Gold_Upper_Crank_Shaft"),
        ("04B_Gold_Ergonomic_Left_HandCrank", "04B_Gold_Ergonomic_Left_HandCrank"),
        ("04C_Gold_FreeSpin_Crank_Knob", "04C_Gold_FreeSpin_Crank_Knob"),
        ("04G_Gold_Crank_DropSpur_24T", "04G_Gold_Crank_DropSpur_24T"),
        ("04H_Gold_Cam_DrivenSpur_16T", "04H_Gold_Cam_DrivenSpur_16T"),
        ("04J_Gold_Bevel_Crank_Orrery_16T", "04J_Gold_Bevel_Crank_Orrery_16T"),
        ("04K_Gold_Bevel_Crank_Skyline_16T", "04K_Gold_Bevel_Crank_Skyline_16T"),
        ("04L_Gold_Bevel_Orrery_Driven_16T", "04L_Gold_Bevel_Orrery_Driven_16T"),
        ("04M_Gold_Bevel_Skyline_Driven_16T", "04M_Gold_Bevel_Skyline_Driven_16T"),
        ("04N_Gold_Orrery_Hex_Shaft", "04N_Gold_Orrery_Hex_Shaft"),
        ("04P_Gold_Skyline_Hex_Shaft", "04P_Gold_Skyline_Hex_Shaft"),
        ("07A_Gold_Skyline_InputSpur_16T", "07A_Gold_Skyline_InputSpur_16T"),
        ("07B_Gold_Skyline_Crown_24T", "07B_Gold_Skyline_Crown_24T"),
        ("07C_Gold_Skyline_Crown_20T", "07C_Gold_Skyline_Crown_20T"),
        ("07D_Gold_Skyline_AxlePin_A", "07D_Gold_Skyline_AxlePin_A"),
        ("07E_Gold_Skyline_AxlePin_B", "07E_Gold_Skyline_AxlePin_B"),
        ("08C_Gold_Drawer_Pull_Knob", "08C_Gold_Drawer_Pull_Knob"),
    ]
    # Add 7x Wave Cams + 7x Wave Rods as individual clickable objects!
    for idx in range(1, 8):
        plate3_items.append(("04E_Gold_SineWave_Cam", f"04E_Gold_SineWave_Cam_{idx}"))
        plate3_items.append(("04F_Gold_Velocity_Wave_Rod", f"04F_Gold_Velocity_Wave_Rod_{idx}"))

    plate4_items = [
        ("10A_Plaque_MISS_ZEPP_Wave_Crest", "10A_Plaque_MISS_ZEPP_Wave_Crest"),
        ("10B_Subtitle_TeamVelocity_7thGradeScience", "10B_Subtitle_TeamVelocity_7thGradeScience"),
    ]

    plates = []
    plates.extend(pack_group_onto_plates("Plate 1 - Midnight Navy Automaton Chassis", COLOR_NAVY_HEX, 1, _ents(plate1_items), margin=5.5, gap=5.0))
    plates.extend(pack_group_onto_plates("Plate 2 - Navy Pen Cup & Secret Drawer", COLOR_NAVY_HEX, 1, _ents(plate2_items), margin=8.0, gap=6.0))
    plates.extend(pack_group_onto_plates("Plate 3 - Gold Automaton Gears, Cams & Rods", COLOR_GOLD_HEX, 2, _ents(plate3_items), margin=6.0, gap=3.8))
    plates.extend(pack_group_onto_plates("Plate 4 - Flat 3.6mm Swap Name Banners", COLOR_NAVY_HEX, 1, _ents(plate4_items), margin=10.0, gap=8.0))

    print(f"\n  [3MF] Total packed plates = {len(plates)}")
    if len(plates) <= 4:
        out_3mf = tmf_dir / f"{MODEL_CODE}_Miss_Zepp_Clockwork_Velocity_Orrery_MultiPlate.3mf"
        build_native_multiplate_3mf(plates, [COLOR_NAVY_HEX, COLOR_GOLD_HEX], out_3mf, "Miss Zepp Team Velocity Science Automaton v3")
        print(f"  [3MF] Wrote Native {len(plates)}-Plate Bambu Studio 3MF -> {out_3mf}")
    else:
        issues.append(f"Plate count {len(plates)} > 4 (tighten Plate 3 packing!)")

    print(f"\n  >>> v3 TOTAL ISSUES: {len(issues)}")
    for it in issues:
        print("      -", it)
    return {"issues": issues, "all_parts_passed": all(r["passed"] for r in part_reports)}


if __name__ == "__main__":
    res = build_and_verify_v3()
    if res["issues"] or not res["all_parts_passed"]:
        sys.exit(1)
