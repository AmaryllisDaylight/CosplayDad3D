#!/usr/bin/env python3
"""
EmberCore Non-Tripo Analytical Metalwork Primitives Library (`cap_primitives_lib.py`)
=====================================================================================
Pure-analytical `manifold3d` + `numpy` CAD geometry library for museum-grade forged
cosplay metalwork collars, crowns, and reliefs (ZERO Tripo, ZERO raster heightfields!).

Every primitive is engineered for:
  - Guaranteed watertight 2-manifold topology (`open=0`, `non-manifold=0`, `islands=1`)
  - Exact periodic wrapping (`TILE_W = 160.0 mm` = unwrapped `Ø51-54 mm` staff collar)
  - 0.4 mm FDM nozzle crispness (ribs >= 0.8-1.0 mm, beads >= 1.4 mm, 45-deg drafted undercuts)
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa

TILE_W = 160.0


# ==============================================================================
# 1. CORE LOFTING, BOOLEAN & CLIPPING KERNEL
# ==============================================================================
def build_lofted_solid(rings_xyz: list[np.ndarray], cap_ends: bool = True, closed_loop: bool = False, name: str = "loft") -> mf.Manifold:
    """Watertight loft across ordered 3D cross-section rings `[N_rings, K_verts, 3]`."""
    n_rings = len(rings_xyz)
    k = len(rings_xyz[0])
    verts_list = [np.asarray(r, dtype=np.float64) for r in rings_xyz]
    tris: list[tuple[int, int, int]] = []
    n_segs = n_rings if closed_loop else (n_rings - 1)
    for i in range(n_segs):
        b0 = i * k
        b1 = ((i + 1) % n_rings) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))

    total_v = n_rings * k
    if cap_ends and not closed_loop:
        c0 = np.mean(rings_xyz[0], axis=0, keepdims=True)
        verts_list.append(c0)
        c0_i = total_v
        total_v += 1
        for j in range(k):
            jn = (j + 1) % k
            tris.append((c0_i, jn, j))

        c1 = np.mean(rings_xyz[-1], axis=0, keepdims=True)
        verts_list.append(c1)
        c1_i = total_v
        top_b = (n_rings - 1) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append((c1_i, top_b + j, top_b + jn))

    return qa.verts_tris_to_manifold(np.vstack(verts_list), np.asarray(tris, dtype=np.int64), name=name)


def batch_add(parts: list[mf.Manifold]) -> mf.Manifold:
    valid = [p for p in parts if p is not None and not p.is_empty()]
    if len(valid) == 1:
        return valid[0]
    return mf.Manifold.batch_boolean(valid, mf.OpType.Add)


def clip_flat_tile(solid: mf.Manifold, tile_h: float, tile_w: float = TILE_W, x_shift: float = 0.017) -> mf.Manifold:
    """Clip cleanly to exact `[tile_w, tile_h]` with tiny X-phase offset preventing coplanar symmetry cuts."""
    box = mf.Manifold.cube([tile_w, tile_h, 30.0], center=False).translate([x_shift, 0.0, 0.0])
    clipped = solid ^ box
    parts = [p for p in clipped.decompose() if p.volume() > 0.05]
    merged = batch_add(parts) if parts else clipped
    return qa.ground_manifold(merged, center_xy=True)


def sample_cubic_bezier(p0, p1, p2, p3, n: int = 36) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    omt = 1.0 - t
    return (
        (omt ** 3) * np.asarray(p0)
        + 3.0 * (omt ** 2) * t * np.asarray(p1)
        + 3.0 * omt * (t ** 2) * np.asarray(p2)
        + (t ** 3) * np.asarray(p3)
    )


# ==============================================================================
# 2. ANALYTICAL 2D & 3D SWEEP PRIMITIVES (WIRES, RIBBONS, SCROLLS)
# ==============================================================================
def sweep_3d_rod_z_aligned(
    pts_xyz: np.ndarray,
    half_w: np.ndarray | float,
    half_h: np.ndarray | float,
    n_arc: int = 24,
    crown_sharpen: float = 0.0,
    closed_loop: bool = False,
    name: str = "rod",
) -> mf.Manifold:
    """Twist-free Z-aligned 3D forged wire/cable rod sweep (zero Frenet kinks!)."""
    pts = np.asarray(pts_xyz, dtype=np.float64)
    n = len(pts)
    hw_arr = np.broadcast_to(np.asarray(half_w, dtype=np.float64), (n,))
    hh_arr = np.broadcast_to(np.asarray(half_h, dtype=np.float64), (n,))
    if closed_loop:
        tang = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    else:
        tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)

    angs = np.linspace(0.0, 2.0 * math.pi, n_arc, endpoint=False)
    rings: list[np.ndarray] = []
    z_world = np.array([0.0, 0.0, 1.0])

    for i in range(n):
        t = tang[i]
        up = z_world - np.dot(z_world, t) * t
        up /= max(float(np.linalg.norm(up)), 1e-12)
        lat = np.cross(up, t)
        lat /= max(float(np.linalg.norm(lat)), 1e-12)
        hw = float(hw_arr[i])
        hh = float(hh_arr[i])
        ring = np.empty((n_arc, 3), dtype=np.float64)
        for j, a in enumerate(angs):
            c, s = math.cos(a), math.sin(a)
            z_off = hh * s + (crown_sharpen * hh * (max(0.0, s) ** 3) if crown_sharpen > 0 else 0.0)
            ring[j] = pts[i] + (hw * c) * lat + z_off * up
        rings.append(ring)

    return build_lofted_solid(rings, cap_ends=not closed_loop, closed_loop=closed_loop, name=name)


def sweep_3d_multi_rib_ribbon(
    pts_xyz: np.ndarray,
    half_w: float,
    height_z: float,
    n_ribs: int = 4,
    groove_depth_frac: float = 0.42,
    z_floor_clamp: float = 1.4,
    closed_loop: bool = False,
    name: str = "ribbon_3d",
) -> mf.Manifold:
    """
    Sweep a flat-backed MULTI-RIBBED CELTIC RIBBON (e.g. 4 parallel gleaming arris ribs
    divided by 3 crisp longitudinal V-flutes!) along a 3D over-under weaving path `pts_xyz`!
    The ribbon stays strictly flat-aligned to the collar surface (+Z normal) while diving
    smoothly under/over crossing strands and extending solidly down to `z_floor_clamp`!
    """
    pts = np.asarray(pts_xyz, dtype=np.float64)
    n = len(pts)
    # Use 2D planar tangent (dx, dy) for lateral perpendicular so width stays constant on steep Z dives!
    t2 = np.gradient(pts[:, :2], axis=0)
    t2 /= np.maximum(np.linalg.norm(t2, axis=1, keepdims=True), 1e-12)

    # Construct symmetric multi-rib top profile across u in [+1 .. -1]
    u_pts: list[tuple[float, float]] = []
    # Right side wall going up
    u_pts.append((+1.03, -1.0))  # bottom-right anchor (replaced by z_floor_clamp)
    rib_span = 2.0 / n_ribs
    for r in range(n_ribs):
        u_r = 1.0 - r * rib_span
        u_l = u_r - rib_span
        u_mid = 0.5 * (u_r + u_l)
        if r == 0:
            u_pts.append((u_r, 0.32))
        else:
            # Crisp V-flute trough between ribs
            u_pts.append((u_r, 1.0 - groove_depth_frac))
        # Gleaming rounded-peaked rib crest
        u_pts.append((u_r - 0.20 * rib_span, 0.86))
        u_pts.append((u_mid, 1.00))
        u_pts.append((u_l + 0.20 * rib_span, 0.86))
    u_pts.append((-1.00, 0.32))
    u_pts.append((-1.03, -1.0))  # bottom-left anchor (replaced by z_floor_clamp)

    rings: list[np.ndarray] = []
    for i in range(n):
        tx, ty = float(t2[i, 0]), float(t2[i, 1])
        bx, by = -ty, tx
        px, py, pz = float(pts[i, 0]), float(pts[i, 1]), float(pts[i, 2])
        ring = np.empty((len(u_pts), 3), dtype=np.float64)
        for j, (u_val, z_frac) in enumerate(u_pts):
            ring[j, 0] = px + (u_val * half_w) * bx
            ring[j, 1] = py + (u_val * half_w) * by
            if z_frac < 0.0:
                ring[j, 2] = z_floor_clamp
            else:
                ring[j, 2] = pz + z_frac * height_z
        rings.append(ring)

    return build_lofted_solid(rings, cap_ends=not closed_loop, closed_loop=closed_loop, name=name)


def sweep_planar_relief(
    pts_xy: np.ndarray,
    z_floor: float,
    half_w: np.ndarray | float,
    height_z: np.ndarray | float,
    profile_kind: str = "repousse_dome",
    base_sink: float = 0.70,
    cap_round_ends: bool = True,
    closed_loop: bool = False,
    name: str = "relief",
) -> mf.Manifold:
    """
    Sweep a carved metalwork cross-section along 2D curve `pts_xy[N, 2]`:
      - `"repousse_dome"` : Smooth low-relief hand-chased dome
      - `"forged_gothic"` : Crisp V-crested gothic arris ridge with beveled cheeks
      - `"molded_arch"`   : Stepped architectural archivolt molding
    Uses 4-step hemispherical end caps when `cap_round_ends=True` (zero pinched tip bulbs!).
    When `closed_loop=True`, pass unique loop points (`endpoint=False`) for a seamless torus ring!
    """
    pts = np.asarray(pts_xy, dtype=np.float64)
    n = len(pts)
    hw_arr = np.broadcast_to(np.asarray(half_w, dtype=np.float64), (n,)).copy()
    hz_arr = np.broadcast_to(np.asarray(height_z, dtype=np.float64), (n,)).copy()

    if cap_round_ends and not closed_loop and n >= 4:
        t0 = pts[1] - pts[0]
        t0 /= max(float(np.linalg.norm(t0)), 1e-9)
        t1 = pts[-1] - pts[-2]
        t1 /= max(float(np.linalg.norm(t1)), 1e-9)
        cap_angles = [math.radians(22), math.radians(45), math.radians(66), math.radians(82)]
        pre_pts, pre_hw, pre_hz = [], [], []
        for a in reversed(cap_angles):
            pre_pts.append(pts[0] - (hw_arr[0] * math.sin(a)) * t0)
            pre_hw.append(hw_arr[0] * math.cos(a))
            pre_hz.append(hz_arr[0] * (0.45 + 0.55 * math.cos(a)))
        post_pts, post_hw, post_hz = [], [], []
        for a in cap_angles:
            post_pts.append(pts[-1] + (hw_arr[-1] * math.sin(a)) * t1)
            post_hw.append(hw_arr[-1] * math.cos(a))
            post_hz.append(hz_arr[-1] * (0.45 + 0.55 * math.cos(a)))
        pts = np.vstack([pre_pts, pts, post_pts])
        hw_arr = np.concatenate([pre_hw, hw_arr, post_hw])
        hz_arr = np.concatenate([pre_hz, hz_arr, post_hz])
        n = len(pts)

    if closed_loop:
        tang = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    else:
        tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)

    rings: list[np.ndarray] = []
    for i in range(n):
        tx, ty = float(tang[i, 0]), float(tang[i, 1])
        bx, by = -ty, tx
        hw = float(hw_arr[i])
        hz = float(hz_arr[i])

        if profile_kind == "repousse_dome":
            prof = [
                (-hw * 1.04, -base_sink),
                (+hw * 1.04, -base_sink),
                (+hw * 1.00, +hz * 0.24),
                (+hw * 0.88, +hz * 0.58),
                (+hw * 0.62, +hz * 0.85),
                (+hw * 0.30, +hz * 0.97),
                (0.0,        +hz * 1.00),
                (-hw * 0.30, +hz * 0.97),
                (-hw * 0.62, +hz * 0.85),
                (-hw * 0.88, +hz * 0.58),
                (-hw * 1.00, +hz * 0.24),
            ]
        elif profile_kind == "molded_arch":
            prof = [
                (-hw * 1.04, -base_sink),
                (+hw * 1.04, -base_sink),
                (+hw * 1.00, +hz * 0.48),
                (+hw * 0.68, +hz * 0.64),
                (+hw * 0.42, +hz * 0.64),
                (+hw * 0.28, +hz * 0.94),
                (0.0,        +hz * 1.00),
                (-hw * 0.28, +hz * 0.94),
                (-hw * 0.42, +hz * 0.64),
                (-hw * 0.68, +hz * 0.64),
                (-hw * 1.00, +hz * 0.48),
            ]
        else:  # "forged_gothic"
            prof = [
                (-hw * 1.03, -base_sink),
                (+hw * 1.03, -base_sink),
                (+hw * 0.98, +hz * 0.26),
                (+hw * 0.68, +hz * 0.60),
                (+hw * 0.30, +hz * 0.85),
                (0.0,        +hz * 1.00),
                (-hw * 0.30, +hz * 0.85),
                (-hw * 0.68, +hz * 0.60),
                (-hw * 0.98, +hz * 0.26),
            ]

        ring = np.empty((len(prof), 3), dtype=np.float64)
        px, py = float(pts[i, 0]), float(pts[i, 1])
        for j, (ob, oz) in enumerate(prof):
            ring[j, 0] = px + ob * bx
            ring[j, 1] = py + ob * by
            ring[j, 2] = z_floor + oz
        rings.append(ring)

    return build_lofted_solid(rings, cap_ends=not closed_loop, closed_loop=closed_loop, name=name)


# ==============================================================================
# 3. ARCHITECTURAL MOLDING, BEAD, CORD, DENTIL, KNURL & GADROON PRIMITIVES
# ==============================================================================
def build_extruded_molding(y_prof_z: list[tuple[float, float]], x0: float = -6.0, x1: float = TILE_W + 6.0) -> mf.Manifold:
    arr = np.asarray(y_prof_z, dtype=np.float64)
    y, z = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(y * np.roll(z, -1) - np.roll(y, -1) * z))
    poly = list(reversed(y_prof_z)) if area2 < 0 else list(y_prof_z)
    m = mf.CrossSection([poly]).extrude(x1 - x0)
    return m.transform([
        [0.0, 0.0, 1.0, x0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ])


def add_rolled_bead(pts_list: list[tuple[float, float]], y_center: float, z_base: float, r_bead: float, n_arc: int = 12, reverse: bool = False):
    angs = np.linspace(math.pi, 0.0, n_arc) if not reverse else np.linspace(0.0, math.pi, n_arc)
    for a in angs:
        pts_list.append((y_center + r_bead * math.cos(a), z_base + r_bead * math.sin(a)))


def add_concave_cavetto(pts_list: list[tuple[float, float]], y0: float, z0: float, y1: float, z1: float, depth: float, n_arc: int = 16):
    ts = np.linspace(0.0, 1.0, n_arc)
    for t in ts:
        ym = y0 + t * (y1 - y0)
        zm = z0 + t * (z1 - z0) - depth * (math.sin(t * math.pi) ** 1.10)
        pts_list.append((ym, zm))


def build_pearl_milgrain_row(
    y_center: float,
    z_floor: float,
    bead_dia: float = 1.65,
    pitch_x: float = 2.00,
    x0: float = -4.0,
    x1: float = TILE_W + 4.0,
    segments: int = 16,
) -> mf.Manifold:
    """Continuous row of raised spherical pearls seated solidly inside a recessed shadow U-channel."""
    r = 0.5 * bead_dia
    # Slightly ellipsoidal vertical dome seated 0.35*r into the channel floor -> zero overhang, crisp pearls!
    base_pearl = mf.Manifold.sphere(r, segments).scale([1.0, 1.0, 0.92])
    n = int(math.floor((x1 - x0) / pitch_x)) + 1
    parts = [base_pearl.translate([x0 + i * pitch_x, y_center, z_floor + 0.52 * r]) for i in range(n)]
    return batch_add(parts)


def build_tight_twisted_cord(
    y_center: float,
    z_floor: float,
    cord_r: float = 0.95,
    pitch_x: float = 3.8,
    x0: float = -6.0,
    x1: float = TILE_W + 6.0,
) -> mf.Manifold:
    """Tightly spun 2-strand diagonal bronze rope cord seated solidly (nm=0!)."""
    n_cycles = (x1 - x0) / pitch_x
    n_pts = int(round(n_cycles * 36)) + 1
    xs = np.linspace(x0, x1, n_pts)
    th = (xs / pitch_x) * 2.0 * math.pi
    r_orb = cord_r * 0.44
    parts = []
    for k in range(2):
        phi = k * math.pi
        ys = y_center + r_orb * np.sin(th + phi)
        zs = z_floor + cord_r * 0.42 + r_orb * np.cos(th + phi)
        pts = np.column_stack([xs, ys, zs])
        parts.append(sweep_3d_rod_z_aligned(pts, half_w=cord_r * 0.62, half_h=cord_r * 0.62, n_arc=16, name=f"tcord_{k}"))
    return batch_add(parts)


def build_dentil_course(
    y_bottom: float,
    y_top: float,
    z_floor: float,
    depth_z: float = 1.15,
    pitch_x: float = 3.333,
    tooth_frac: float = 0.56,
    x0: float = -4.0,
    x1: float = TILE_W + 4.0,
) -> mf.Manifold:
    """Architectural rectangular dentil blocks with crisp top/side chamfers & 45-deg drafted underside."""
    tw = pitch_x * tooth_frac
    h = y_top - y_bottom
    # Build one crisp beveled dentil tooth (lofted from base on z_floor-0.4 to proud face at z_floor+depth_z)
    b_sink = z_floor - 0.45
    z_face = z_floor + depth_z
    z_mid = z_floor + depth_z * 0.72
    r0 = np.array([[-tw * 0.54, y_bottom - 0.12, b_sink], [+tw * 0.54, y_bottom - 0.12, b_sink],
                   [+tw * 0.54, y_top + 0.12, b_sink],    [-tw * 0.54, y_top + 0.12, b_sink]])
    r1 = np.array([[-tw * 0.50, y_bottom, z_mid],         [+tw * 0.50, y_bottom, z_mid],
                   [+tw * 0.50, y_top, z_mid],            [-tw * 0.50, y_top, z_mid]])
    r2 = np.array([[-tw * 0.39, y_bottom + 0.18, z_face], [+tw * 0.39, y_bottom + 0.18, z_face],
                   [+tw * 0.39, y_top - 0.18, z_face],    [-tw * 0.39, y_top - 0.18, z_face]])
    tooth = build_lofted_solid([r0, r1, r2], cap_ends=True, name="dentil")
    n = int(math.floor((x1 - x0) / pitch_x)) + 1
    return batch_add([tooth.translate([x0 + i * pitch_x, 0.0, 0.0]) for i in range(n)])


def build_milled_knurl_band(
    y_bottom: float,
    y_top: float,
    z_floor: float,
    height_z: float = 0.85,
    pitch_x: float = 1.60,
    tilt_dx: float = 0.0,
    x0: float = -4.0,
    x1: float = TILE_W + 4.0,
) -> mf.Manifold:
    """Precision watchmaker / astrolabe vertical or diagonal milled knurling ribs."""
    rib_xy = np.array([[0.0, y_bottom], [0.5 * tilt_dx, 0.5 * (y_bottom + y_top)], [tilt_dx, y_top]])
    rib = sweep_planar_relief(
        rib_xy, z_floor=z_floor, half_w=pitch_x * 0.34, height_z=height_z,
        profile_kind="forged_gothic", base_sink=0.45, cap_round_ends=False, name="knurl"
    )
    n = int(math.floor((x1 - x0) / pitch_x)) + 1
    return batch_add([rib.translate([x0 + i * pitch_x, 0.0, 0.0]) for i in range(n)])


def build_spiral_gadroon_band(
    y_bottom: float,
    y_top: float,
    z_floor: float,
    pitch_x: float = 5.333,
    tilt_deg: float = 29.5,
    height_z: float = 2.25,
    x0: float = -12.0,
    x1: float = TILE_W + 12.0,
) -> mf.Manifold:
    """
    Classical convex tear-rounded diagonal spiral gadroon molding (`~30 deg` tilt):
    Tightly packed cheek-to-cheek plump pods (`max_hw = 0.54 * pitch * cos(tilt)`) so
    adjacent gadroons kiss edge-to-edge in a continuous diagonal bronze band with crisp
    V-flutes and ZERO separated pill gaps!
    """
    h = y_top - y_bottom
    dx_total = h * math.tan(math.radians(tilt_deg))
    ts = np.linspace(0.0, 1.0, 34)
    xs = -0.5 * dx_total + dx_total * ts
    ys = y_bottom + h * ts
    pts = np.column_stack([xs, ys])
    # Cheek-to-cheek diagonal packing -> lush continuous fluted bronze band!
    max_hw = 0.5 * pitch_x * math.cos(math.radians(tilt_deg)) * 1.12
    swell = 0.76 + 0.24 * (np.sin(ts * math.pi) ** 0.45) * (0.88 + 0.24 * ts)
    hw = max_hw * swell
    hz = height_z * (0.56 + 0.44 * (np.sin(ts * math.pi) ** 0.48) * (0.90 + 0.20 * ts))
    pod = sweep_planar_relief(
        pts, z_floor=z_floor, half_w=hw, height_z=hz,
        profile_kind="repousse_dome", base_sink=0.75, cap_round_ends=True, name="gadroon"
    )
    n = int(math.floor((x1 - x0) / pitch_x)) + 1
    return batch_add([pod.translate([x0 + i * pitch_x, 0.0, 0.0]) for i in range(n)])


# ==============================================================================
# 4. HERO SCULPTURAL PRIMITIVES (BEZELS, SCALES, OGEE ARCHES, ROSES, STARS)
# ==============================================================================
def build_octagonal_cabochon_bezel(
    x_center: float,
    y_center: float,
    z_floor: float,
    flat_od: float = 14.0,
    bezel_h: float = 2.15,
    cab_dia: float = 9.8,
    cab_h: float = 2.85,
) -> mf.Manifold:
    """
    8-faceted jewel-setting octagonal bezel with wide dramatic 40-deg sloped outer & inner
    chamfers (ZERO vertical 90-deg cookie-cutter walls!) snugly cradling a gleaming domed cabochon!
    """
    r_out = (0.5 * flat_od) / math.cos(math.pi / 8.0)
    # Wide 40-deg outer sloped facet (`dr = 1.65 mm` across `2.15 mm` height!) -> gleaming 8-sided ring!
    r_top_out = r_out - 1.60
    r_top_in = r_top_out - 0.85
    r_in = r_top_in - 0.72
    angs = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0

    def oct_poly(r: float) -> list[tuple[float, float]]:
        return [(r * math.cos(a), r * math.sin(a)) for a in angs]

    # Sloped 8-faceted frustum rising straight from the frieze floor (zero vertical cylinder wall!)
    r0 = np.array([[x, y, z_floor - 0.65] for x, y in oct_poly(r_out * 1.04)])
    r1 = np.array([[x, y, z_floor + 0.18] for x, y in oct_poly(r_out)])
    r2 = np.array([[x, y, z_floor + bezel_h] for x, y in oct_poly(r_top_out)])
    outer_oct = build_lofted_solid([r0, r1, r2], cap_ends=True, name="bezel_out")

    # Inner sloped chamfer cradle meeting the cabochon perimeter cleanly
    c0 = np.array([[x, y, z_floor + 0.25] for x, y in oct_poly(r_in)])
    c1 = np.array([[x, y, z_floor + bezel_h + 0.65] for x, y in oct_poly(r_top_in + 0.42)])
    inner_cut = build_lofted_solid([c0, c1], cap_ends=True, name="bezel_cut")
    bezel = outer_oct - inner_cut

    # Smooth gleaming domed cabochon sized to kiss the inner chamfer cleanly!
    r_cab = 0.5 * cab_dia
    cab_sphere = mf.Manifold.sphere(r_cab, 36).scale([1.0, 1.0, (cab_h + 0.5) / r_cab])
    clip_c = mf.Manifold.cube([cab_dia * 2.2, cab_dia * 2.2, cab_h + 3.0], center=False).translate(
        [-cab_dia * 1.1, -cab_dia * 1.1, -0.55]
    )
    cab = (cab_sphere ^ clip_c).translate([0.0, 0.0, z_floor])
    plinth = mf.Manifold.cylinder(0.85, r_cab * 1.01, r_cab * 0.99, 36).translate([0.0, 0.0, z_floor - 0.55])

    return (bezel + cab + plinth).translate([x_center, y_center, 0.0])


def build_shingled_dragon_scale(
    x_center: float,
    y_top: float,
    width: float = 11.75,
    height: float = 12.2,
    z_base_floor: float = 2.35,
    z_top_surface: float = 4.95,
    keel_boost: float = 1.15,
    tuck_top: bool = False,
    n_rows: int = 48,
) -> mf.Manifold:
    """
    True 3D Shingled Roof-Tile Ogival Dragon Shield Scale:
      - Pure C^2 smooth ogive taper `w_frac = (1 - t^2.35)^0.62` (ZERO corner pinch!)
      - Constant cheek bevel angle (`keel_h, edge_drop ~ w_frac^0.88` -> ZERO lower-tip diamond cliff!)
      - When `tuck_top=True` (Row 2+): smooth C^2 shingle tuck ramp buries the upper 42% of the
        scale safely UNDER Row 1's seam valley (`z_keel_R2 < z_edge_R1` -> ZERO poke-through!),
        then emerges seamlessly from underneath Row 1's lower V-notches!
    """
    ts = np.linspace(0.0, 1.0, n_rows)
    rings: list[np.ndarray] = []

    for t in ts:
        y = y_top - t * height
        w_frac = max(0.03, (max(0.0, 1.0 - (t ** 2.35))) ** 0.62)
        hw = 0.5 * width * w_frac

        if tuck_top:
            u_r = min(1.0, max(0.0, t / 0.44))
            ramp = 3.0 * (u_r ** 2) - 2.0 * (u_r ** 3)  # C^1 smoothstep burial ramp!
            z_surf = 2.55 + (z_top_surface - 2.55) * ramp
            keel_h = keel_boost * (0.20 + 0.80 * ramp) * (w_frac ** 0.88)
        else:
            # Gentle forward shingle pitch from upper astragal down toward overlapping lower tip
            z_surf = z_top_surface - 0.30 * (1.0 - t)
            keel_h = keel_boost * (w_frac ** 0.88)

        edge_drop = 0.68 * (w_frac ** 0.88)
        rim_lip = 0.14 * (w_frac ** 0.90)

        z_bot = z_base_floor - 0.65
        ring = np.array([
            [-hw * 0.96, y, z_bot],
            [+hw * 0.96, y, z_bot],
            [+hw * 1.00, y, z_surf - edge_drop],
            [+hw * 0.82, y, z_surf - edge_drop * 0.42 + rim_lip],
            [+hw * 0.44, y, z_surf + keel_h * 0.34],     # Clean continuous sloped cheek
            [0.0,        y, z_surf + keel_h],            # Unbroken constant-angle dorsal keel arris!
            [-hw * 0.44, y, z_surf + keel_h * 0.34],
            [-hw * 0.82, y, z_surf - edge_drop * 0.42 + rim_lip],
            [-hw * 1.00, y, z_surf - edge_drop],
        ], dtype=np.float64)
        ring[:, 0] += x_center
        rings.append(ring)

    return build_lofted_solid(rings, cap_ends=True, name="dragon_scale")


def build_faceted_fang_pyramid(
    x_center: float,
    y_base: float,
    y_tip: float,
    base_hw: float = 1.95,
    z_back: float = 0.0,
    z_base_edge: float = 3.65,
    z_base_ridge: float = 4.95,
    z_tip: float = 1.85,
) -> mf.Manifold:
    """
    Razor-sharp flat-faceted 4-sided Gothic diamond fang pyramid (ZERO rounded/blobby shading!):
    Clean planar triangular faces converging to a crisp reinforced fang point (`0.38 mm` tip).
    """
    tip_hw = 0.32
    r0 = np.array([
        [x_center - base_hw, y_base, z_back],
        [x_center + base_hw, y_base, z_back],
        [x_center + base_hw, y_base, z_base_edge],
        [x_center,           y_base, z_base_ridge],
        [x_center - base_hw, y_base, z_base_edge],
    ], dtype=np.float64)
    r1 = np.array([
        [x_center - tip_hw, y_tip, z_back],
        [x_center + tip_hw, y_tip, z_back],
        [x_center + tip_hw, y_tip, z_tip],
        [x_center,          y_tip, z_tip + 0.45],
        [x_center - tip_hw, y_tip, z_tip],
    ], dtype=np.float64)
    return build_lofted_solid([r0, r1], cap_ends=True, name="fang_pyramid")


def build_faceted_diamond_spear(
    x_center: float,
    y_base: float,
    y_tip: float,
    neck_hw: float = 1.4,
    barb_hw: float = 3.5,
    barb_t: float = 0.42,
    z_back: float = 0.0,
    z_edge: float = 3.4,
    z_ridge: float = 5.4,
) -> mf.Manifold:
    """
    Open-silhouette 4-faceted Gothic halberd / coronet spear finial OR inverted fang thorn!
    Works both upward (`y_tip > y_base`) and downward (`y_tip < y_base`).
    """
    ts = np.linspace(0.0, 1.0, 22)
    rings: list[np.ndarray] = []
    for t in ts:
        y = y_base + t * (y_tip - y_base)
        if t < barb_t:
            u = t / max(barb_t, 1e-6)
            hw = neck_hw + (barb_hw - neck_hw) * (u ** 1.35)
        else:
            u = (t - barb_t) / max(1.0 - barb_t, 1e-6)
            # Keep tip >= 0.48 mm half-width (~1.0 mm full tip) so it NEVER snaps on FDM!
            hw = max(0.42, barb_hw * ((1.0 - u) ** 1.05))
        z_r = z_ridge - (z_ridge - z_edge - 0.35) * (t ** 2.2)
        z_e = z_edge - 0.65 * (t ** 2.0)
        ring = np.array([
            [x_center - hw * 0.92, y, z_back],
            [x_center + hw * 0.92, y, z_back],
            [x_center + hw,        y, z_e],
            [x_center,             y, z_r],
            [x_center - hw,        y, z_e],
        ], dtype=np.float64)
        rings.append(ring)
    return build_lofted_solid(rings, cap_ends=True, name="spear_finial")


def build_bay_clipped_ogee_arch(
    x_left: float,
    x_right: float,
    y_spring: float,
    y_apex: float,
    z_floor: float,
    half_w: float = 1.15,
    height_z: float = 2.65,
    base_sink: float = 0.75,
    profile_kind: str = "molded_arch",
    name: str = "ogee",
) -> mf.Manifold:
    """
    EXACT CATHEDRAL-MITERED POINTED GOTHIC OGEE ARCH (S-INFLECTED REVERSE CURVE!):
    Sweeps from spring `(x_left, y_spring)` curving concave-upward -> inflects cleanly at ~60% height
    -> sweeps inward to a razor-sharp pointed ogee spire peak `(xc, y_apex)`, cleanly mitered on
    both the central peak `x = xc` AND the outer bay walls `[x_left, x_right]`!
    """
    xc = 0.5 * (x_left + x_right)
    rx = 0.5 * (x_right - x_left)
    h = y_apex - y_spring

    # Left half ogee S-curve: starts rising vertically at pier, sweeps gracefully inward, kicks UP to pointed apex!
    p0 = np.array([x_left, y_spring - 0.6])
    p1 = np.array([x_left + 0.08 * rx, y_spring + 0.56 * h])
    p2 = np.array([xc - 0.32 * rx, y_spring + 0.58 * h])
    p3 = np.array([xc, y_apex])
    la = sample_cubic_bezier(p0, p1, p2, p3, n=30)
    # Extend smoothly past apex along tip tangent for razor miter cut at x = xc
    t_tip = la[-1] - la[-2]
    t_tip /= max(float(np.linalg.norm(t_tip)), 1e-9)
    la_ext = np.vstack([la, p3 + t_tip * 1.4, p3 + t_tip * 2.8])

    ra_ext = la_ext.copy()
    ra_ext[:, 0] = 2.0 * xc - ra_ext[:, 0]
    ra_ext = ra_ext[::-1]

    ml = sweep_planar_relief(la_ext, z_floor=z_floor, half_w=half_w, height_z=height_z,
                             profile_kind=profile_kind, base_sink=base_sink, cap_round_ends=False, name=f"{name}_l")
    mr = sweep_planar_relief(ra_ext, z_floor=z_floor, half_w=half_w, height_z=height_z,
                             profile_kind=profile_kind, base_sink=base_sink + 0.03, cap_round_ends=False, name=f"{name}_r")

    cut_l = mf.Manifold.cube([rx + 0.008, 80.0, 40.0], center=False).translate([x_left - 0.004, -20.0, -10.0])
    cut_r = mf.Manifold.cube([rx + 0.008, 80.0, 40.0], center=False).translate([xc - 0.004, -20.0, -10.0])
    return (ml ^ cut_l) + (mr ^ cut_r)


def build_fluted_colonnette(
    x_center: float,
    y_bottom: float,
    y_top: float,
    z_floor: float,
    shaft_r: float = 1.15,
    with_capital: bool = True,
) -> mf.Manifold:
    """Turned Gothic colonnette pier with 3-ring astragal capital & stepped cylindrical base."""
    h = y_top - y_bottom
    parts: list[mf.Manifold] = []
    # Main half-round engaged shaft (cylinder oriented along Y!)
    shaft = mf.Manifold.cylinder(h, shaft_r, shaft_r, 20).rotate([-90.0, 0.0, 0.0]).translate([x_center, y_bottom, z_floor + shaft_r * 0.72])
    # Solid backing pedestal linking cylinder seamlessly to z_floor - 0.6
    ped = mf.Manifold.cube([shaft_r * 1.75, h, shaft_r * 1.25 + 0.6], center=False).translate(
        [x_center - shaft_r * 0.875, y_bottom, z_floor - 0.6]
    )
    parts.extend([shaft, ped])

    # Stepped cylindrical base moldings
    for dy, h_r, rad_m in [(0.0, 0.70, 1.48), (0.65, 0.55, 1.28)]:
        ring = mf.Manifold.cylinder(h_r, shaft_r * rad_m, shaft_r * rad_m, 20).rotate([-90.0, 0.0, 0.0]).translate(
            [x_center, y_bottom + dy, z_floor + shaft_r * 0.72]
        )
        parts.append(ring)

    # 3-ring astragal capital at top
    if with_capital:
        for dy, h_r, rad_m in [(-1.55, 0.42, 1.26), (-1.05, 0.55, 1.42), (-0.48, 0.48, 1.56)]:
            cap = mf.Manifold.cylinder(h_r, shaft_r * rad_m, shaft_r * rad_m, 20).rotate([-90.0, 0.0, 0.0]).translate(
                [x_center, y_top + dy, z_floor + shaft_r * 0.72]
            )
            parts.append(cap)

    return batch_add(parts)


def build_quatrefoil_rose_medallion(
    x_center: float,
    y_center: float,
    z_floor: float,
    outer_r: float = 2.75,
    relief_h: float = 2.35,
    n_petals: int = 4,
) -> mf.Manifold:
    """Slim chamfered circular ring enclosing 4 crisp carved pointed-teardrop Gothic petals + faceted diamond boss."""
    parts: list[mf.Manifold] = []
    # Slimmer (-25%) crisp chamfered outer ring (seamless closed_loop!)
    th = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ring_xy = np.column_stack([x_center + (outer_r - 0.34) * np.cos(th), y_center + (outer_r - 0.34) * np.sin(th)])
    parts.append(sweep_planar_relief(
        ring_xy, z_floor=z_floor, half_w=0.35, height_z=relief_h,
        profile_kind="forged_gothic", base_sink=0.65, cap_round_ends=False, closed_loop=True, name="rose_ring"
    ))
    # 4 crisp carved flat-faceted pointed Gothic teardrop petals radiating from center!
    for k in range(n_petals):
        ang = k * (2.0 * math.pi / n_petals) + math.pi / 4.0
        ca, sa = math.cos(ang), math.sin(ang)
        ts = np.linspace(0.0, 1.0, 16)
        r_pts = 0.22 * outer_r + (0.64 * outer_r) * ts
        px = x_center + r_pts * ca
        py = y_center + r_pts * sa
        # Sharp teardrop silhouette: swells cleanly at t=0.45 then tapers to sharp pointed Gothic petal tip!
        hw = 0.14 + 0.62 * (np.sin(ts * math.pi) ** 0.78) * (1.05 - 0.35 * ts)
        hz = relief_h * (0.62 + 0.34 * (np.sin(ts * math.pi) ** 0.72))
        parts.append(sweep_planar_relief(
            np.column_stack([px, py]), z_floor=z_floor, half_w=hw, height_z=hz,
            profile_kind="forged_gothic", base_sink=0.58, cap_round_ends=True, name=f"petal_{k}"
        ))
    # Tiny crisp faceted diamond rose boss (NOT a big blobby sphere!)
    parts.append(build_faceted_diamond_pip(x_center, y_center, z_floor=z_floor, rx=0.62, ry=0.62, h=relief_h * 1.02))
    return batch_add(parts)


def build_true_4lobe_quatrefoil_oculus(
    x_center: float,
    y_center: float,
    z_floor: float,
    outer_r: float = 2.45,
    relief_h: float = 2.30,
) -> mf.Manifold:
    """
    TRUE HIGH-RESOLUTION 4-LOBE GOTHIC QUATREFOIL OCULUS (ZERO gear teeth, ZERO fat donut!):
    Slim chamfered circular frame ring enclosing 4 smooth tangential semicircular cusped lobes
    meeting at crisp 45-deg Gothic inward points!
    """
    parts: list[mf.Manifold] = []
    # 1. Slim (-30%) crisp chamfered outer frame ring
    th_o = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    parts.append(sweep_planar_relief(
        np.column_stack([x_center + outer_r * np.cos(th_o), y_center + outer_r * np.sin(th_o)]),
        z_floor=z_floor, half_w=0.36, height_z=relief_h,
        profile_kind="forged_gothic", base_sink=0.62, cap_round_ends=False, closed_loop=True, name="oc_frame"
    ))
    # 2. 4 smooth semicircular lobe foils tangent to the inner frame, intersecting cleanly at 4 crisp inward cusps!
    r_lobe = outer_r * 0.46
    d_off = outer_r * 0.48
    for k in range(4):
        base_a = k * (0.5 * math.pi)  # Lobes at 0, 90, 180, 270 deg -> sharp cusps at 45, 135, 225, 315 deg!
        lc_x = x_center + d_off * math.cos(base_a)
        lc_y = y_center + d_off * math.sin(base_a)
        # Sweep 220-deg arc around each lobe so adjacent lobes intersect smoothly at razor inward cusps!
        arc_a = np.linspace(base_a - math.radians(102), base_a + math.radians(102), 24)
        l_xy = np.column_stack([lc_x + r_lobe * np.cos(arc_a), lc_y + r_lobe * np.sin(arc_a)])
        parts.append(sweep_planar_relief(
            l_xy, z_floor=z_floor, half_w=0.31, height_z=relief_h * 0.88,
            profile_kind="forged_gothic", base_sink=0.54 + 0.02 * k, cap_round_ends=False, name=f"qfoil_{k}"
        ))
    return batch_add(parts)


def build_faceted_8pt_starburst(
    x_center: float,
    y_center: float,
    z_floor: float,
    r_card: float = 7.4,
    r_diag: float = 5.1,
    r_in: float = 2.05,
    peak_h: float = 2.95,
    edge_h: float = 0.65,
) -> mf.Manifold:
    """
    True 3D Pyramidal-Faceted 8-Pointed Compass Rose Starburst:
    16 alternating outer tips (4 cardinal + 4 intercardinal) and 8 inner waists,
    each ray forming crisp triangular bevel cheeks meeting at a gleaming central apex!
    """
    n_verts = 16
    pts_2d: list[tuple[float, float]] = []
    for i in range(n_verts):
        ang = i * (2.0 * math.pi / n_verts)
        if i % 4 == 0:
            r = r_card
        elif i % 2 == 0:
            r = r_diag
        else:
            r = r_in
        pts_2d.append((r * math.cos(ang), r * math.sin(ang)))

    # 3-ring pyramid: anchored base (z_floor - 0.65), crisp edge bevel (z_floor + edge_h), central apex!
    z_bot = z_floor - 0.65
    verts: list[list[float]] = []
    for x, y in pts_2d:
        verts.append([x_center + x, y_center + y, z_bot])
    for i, (x, y) in enumerate(pts_2d):
        # Inner waists sit slightly higher than ray tips to sharpen the ridge arris!
        zh = edge_h * (1.55 if i % 2 == 1 else 0.72)
        verts.append([x_center + x, y_center + y, z_floor + zh])
    # Center bottom & center top apex
    c_bot_i = len(verts)
    verts.append([x_center, y_center, z_bot])
    c_top_i = len(verts)
    verts.append([x_center, y_center, z_floor + peak_h])

    tris: list[tuple[int, int, int]] = []
    for i in range(n_verts):
        inxt = (i + 1) % n_verts
        # Side wall quad
        tris.append((i, inxt, n_verts + inxt))
        tris.append((i, n_verts + inxt, n_verts + i))
        # Bottom cap
        tris.append((c_bot_i, inxt, i))
        # Faceted top pyramid ray cheeks!
        tris.append((c_top_i, n_verts + i, n_verts + inxt))

    return qa.verts_tris_to_manifold(np.asarray(verts, dtype=np.float64), np.asarray(tris, dtype=np.int64), name="star8")


def build_sculpted_crescent_moon(
    x_center: float,
    y_center: float,
    z_floor: float,
    radius: float = 4.5,
    max_half_w: float = 1.25,
    peak_h: float = 2.25,
    open_right: bool = True,
) -> mf.Manifold:
    """Graceful domed crescent moon sweeping 240 deg from thick domed belly to razor curved horns."""
    ang_mid = math.pi if open_right else 0.0
    span = math.radians(122.0)
    angs = np.linspace(ang_mid - span, ang_mid + span, 44)
    ts = np.linspace(-1.0, 1.0, len(angs))
    # Crescent spine shifts slightly outward at belly while horns curve gracefully inward
    belly = np.cos(ts * 0.5 * math.pi)
    r_curve = radius + 0.45 * (1.0 - belly)
    xs = x_center + r_curve * np.cos(angs)
    ys = y_center + r_curve * np.sin(angs)
    hw = 0.24 + (max_half_w - 0.24) * (belly ** 1.15)
    hz = 0.70 + (peak_h - 0.70) * (belly ** 0.85)
    return sweep_planar_relief(
        np.column_stack([xs, ys]), z_floor=z_floor, half_w=hw, height_z=hz,
        profile_kind="repousse_dome", base_sink=0.65, cap_round_ends=True, name="crescent"
    )


def build_clothoid_c_scroll(
    p_start: tuple[float, float],
    theta0_deg: float,
    arc_len: float,
    total_turn_deg: float,
    curv_pow: float = 1.45,
    sign: float = 1.0,
    n: int = 64,
) -> np.ndarray:
    """Single-arm Euler/Clothoid scroll (monotonic curvature -> pure Art-Nouveau whiplash C-scroll!)."""
    s = np.linspace(0.0, arc_len, n)
    ds = s[1] - s[0]
    th = math.radians(theta0_deg) + sign * math.radians(total_turn_deg) * ((s / arc_len) ** curv_pow)
    cx, sy = np.cos(th), np.sin(th)
    x = p_start[0] + np.concatenate([[0.0], np.cumsum(0.5 * (cx[:-1] + cx[1:]) * ds)])
    y = p_start[1] + np.concatenate([[0.0], np.cumsum(0.5 * (sy[:-1] + sy[1:]) * ds)])
    return np.column_stack([x, y])


def build_faceted_diamond_pip(x_center: float, y_center: float, z_floor: float, rx: float = 1.1, ry: float = 1.35, h: float = 1.35) -> mf.Manifold:
    """Crisp 4-faceted pyramidal compass diamond marker."""
    z_bot = z_floor - 0.45
    pts = [(rx, 0.0), (0.0, ry), (-rx, 0.0), (0.0, -ry)]
    verts = [[x_center + x, y_center + y, z_bot] for x, y in pts]
    verts += [[x_center + x, y_center + y, z_floor + h * 0.28] for x, y in pts]
    verts.append([x_center, y_center, z_bot])
    verts.append([x_center, y_center, z_floor + h])
    tris = []
    for i in range(4):
        inxt = (i + 1) % 4
        tris.append((i, inxt, 4 + inxt))
        tris.append((i, 4 + inxt, 4 + i))
        tris.append((8, inxt, i))
        tris.append((9, 4 + i, 4 + inxt))
    return qa.verts_tris_to_manifold(np.asarray(verts, dtype=np.float64), np.asarray(tris, dtype=np.int64), name="diamond_pip")
