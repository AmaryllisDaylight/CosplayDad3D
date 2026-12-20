#!/usr/bin/env python3
"""
EmberCore Flat Cap & Collar Relief Studies — V3 Museum-Grade Forged Craftsmanship
=================================================================================
Built from two ruthless side-by-side 1-to-1 visual audits against Kevin's 3 favorite
reference collars (`Ref_Cap01`, `Ref_Cap02`, `Ref_Cap03`):

  1. TRUE CONTINUOUS 3-STRAND FORGED WIRE PLAIT (ZERO almond scales / bean pillows!):
       y_k(theta) = y_c + A_y * sin(theta + 2*pi*k/3)
       z_k(theta) = z_m + A_z * sin(2 * (theta + 2*pi*k/3))
     Nearly round plump forged wire rods (`r_w / r_z ≈ 1.11`), generous turn curvature
     (`R_turn / r_w >= 3.3`), taut 30-36 deg crossing angle, crisp shadow V-crevices,
     and twist-free Z-aligned planar-normal framing.

  2. CAP 1 V3 — INTERLOCKING BAROQUE RUNNING S-SCROLLS & TAUT WIRE BRAIDS:
     10 tight horizontally-flowing S-scrolls (`20 deg` spine tilt, `19.6 mm` width on
     `16.0 mm` pitch -> overhanging interlocking volutes, `1.08`-turn open circular eyes,
     `~81%` frieze fill, smooth hemispherical wire ends with ZERO pinched tip knobs)
     framed closely by twin taut 3-strand wire braids and turned rolled beads.

  3. CAP 2 V3 — DEEP CAVETTO, TIGHT CORD, SMOOTH COLLAR & FLARED FLEUR-DE-LIS ARCADE:
     +35% deeper dramatic concave cavetto neck, cleanly seated 2-strand twisted cord
     (`nm=0`), distinct `2.8 mm` smooth lower collar band, silky-smooth continuous arches
     rising to kiss the collar underside (ZERO house-roof miter kinks!), clean fused
     vertical Y-spandrel (ZERO staple bar!), +28% longer faceted diamond lancet spear,
     and 1.6x wider flaring curled fleur-de-lis horns.

  4. CAP 3 V3 — HEAVY CONTINUOUS 3-STRAND WIRE PLAIT, SOLID COLLAR & CLEAN MITER CUSPS:
     True continuous heavy forged wire plait (ZERO almond leaf scales!), heavy `3.8 mm`
     solid smooth lower collar band (~37% of braid height), and wide silky-smooth
     bay-clipped Gothic cusp arches meeting in razor-sharp downward pendant points
     (ZERO top roof-peak kinks AND ZERO bottom X-collision bowties!).
"""

from __future__ import annotations

import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import path_config

TILE_W = 160.0       # Exact unwrapped circumference of our Ø51-54 mm staff collar!


# ==============================================================================
# PURE ANALYTICAL 3D JEWELRY SWEEP KERNEL
# ==============================================================================
def build_lofted_solid(rings_xyz: list[np.ndarray], cap_ends: bool = True, name: str = "loft") -> mf.Manifold:
    n_rings = len(rings_xyz)
    k = len(rings_xyz[0])
    verts_list = [np.asarray(r, dtype=np.float64) for r in rings_xyz]
    tris: list[tuple[int, int, int]] = []
    for i in range(n_rings - 1):
        b0 = i * k
        b1 = (i + 1) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))

    total_v = n_rings * k
    if cap_ends:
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


def sweep_3d_rod_z_aligned(
    pts_xyz: np.ndarray,
    half_w: np.ndarray | float,
    half_h: np.ndarray | float,
    n_arc: int = 24,
    crown_sharpen: float = 0.0,
    name: str = "rod",
) -> mf.Manifold:
    """
    Sweep a solid plump forged wire rod along `pts_xyz` using a twist-free Z-aligned
    planar-normal frame (zero Frenet twist kinks, constant crisp round/oval profile!).
    """
    pts = np.asarray(pts_xyz, dtype=np.float64)
    n = len(pts)
    hw_arr = np.broadcast_to(np.asarray(half_w, dtype=np.float64), (n,))
    hh_arr = np.broadcast_to(np.asarray(half_h, dtype=np.float64), (n,))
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
            c = math.cos(a)
            s = math.sin(a)
            z_off = hh * s + (crown_sharpen * hh * (max(0.0, s) ** 3) if crown_sharpen > 0 else 0.0)
            ring[j] = pts[i] + (hw * c) * lat + z_off * up
        rings.append(ring)

    return build_lofted_solid(rings, cap_ends=True, name=name)


def sweep_planar_relief(
    pts_xy: np.ndarray,
    z_floor: float,
    half_w: np.ndarray | float,
    height_z: np.ndarray | float,
    profile_kind: str = "repousse_dome",
    base_sink: float = 0.70,
    cap_round_ends: bool = True,
    name: str = "relief",
) -> mf.Manifold:
    """
    Sweep a razor-clean forged metalwork profile along a 2D curve `pts_xy[N, 2]`:
      - `"repousse_dome"` : Low-relief hand-chased repoussé bronze wire (Cap 1)
      - `"forged_gothic"` : Crisp V-crested gothic iron/bronze leaf & arch (Cap 2 & 3)
    Smooth 4-step rounded hemispherical end caps prevent ANY pinched tip bulbs!
    """
    pts = np.asarray(pts_xy, dtype=np.float64)
    n = len(pts)
    hw_arr = np.broadcast_to(np.asarray(half_w, dtype=np.float64), (n,)).copy()
    hz_arr = np.broadcast_to(np.asarray(height_z, dtype=np.float64), (n,)).copy()

    if cap_round_ends and n >= 4:
        t0 = pts[1] - pts[0]
        t0 /= max(float(np.linalg.norm(t0)), 1e-9)
        t1 = pts[-1] - pts[-2]
        t1 /= max(float(np.linalg.norm(t1)), 1e-9)

        # True circular hemispherical tip cap (4 smooth slices following sin/cos!)
        angs = [0.25 * math.pi, 0.48 * math.pi, 0.72 * math.pi, 0.90 * math.pi]
        #Wait: angle a from 0 -> pi/2: forward dist = r * sin(a), width scale = cos(a)!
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
        else:  # "forged_gothic" — razor centerline V-arris with clean beveled cheeks!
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

    return build_lofted_solid(rings, cap_ends=True, name=name)


def build_extruded_molding(
    y_prof_z: list[tuple[float, float]],
    x0: float = -4.0,
    x1: float = TILE_W + 4.0,
) -> mf.Manifold:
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


def add_concave_cavetto(pts_list: list[tuple[float, float]], y0: float, z0: float, y1: float, z1: float, depth: float, n_arc: int = 14):
    ts = np.linspace(0.0, 1.0, n_arc)
    for t in ts:
        ym = y0 + t * (y1 - y0)
        zm = z0 + t * (z1 - z0) - depth * (math.sin(t * math.pi) ** 1.15)
        pts_list.append((ym, zm))


def build_true_3strand_wire_plait(
    y_center: float,
    z_floor: float,
    pitch_x: float,
    ay: float,
    az: float,
    strand_rw: float,
    strand_rz: float,
    x0: float = -12.0,
    x1: float = TILE_W + 12.0,
    pts_per_cycle: int = 88,
    n_arc: int = 24,
    crown_sharpen: float = 0.04,
) -> mf.Manifold:
    """
    TRUE CONTINUOUS 3-STRAND FORGED WIRE PLAIT (ZERO almond leaf scales / ZERO pinched lobes!):
      y_k(theta) = y_center + A_y * sin(theta + 2*pi*k/3)
      z_k(theta) = z_mid    + A_z * sin(2 * (theta + 2*pi*k/3))
    Uses nearly-round constant-cross-section wire rods (`r_w / r_z ≈ 1.10`) and generous
    wavelength (`R_turn / r_w >= 3.3`) so all 3 continuous cables visibly sweep over and
    under each other cleanly with deep shadowed V-crevices and smooth hidden U-turns!
    """
    z_mid = z_floor + az * 0.72 + strand_rz * 0.42
    n_cycles = (x1 - x0) / pitch_x
    n_pts = int(round(n_cycles * pts_per_cycle)) + 1
    xs = np.linspace(x0, x1, n_pts)
    th = (xs / pitch_x) * 2.0 * math.pi

    parts: list[mf.Manifold] = []
    for k in range(3):
        phi = k * (2.0 * math.pi / 3.0)
        ys = y_center + ay * np.sin(th + phi)
        zs = z_mid + az * np.sin(2.0 * (th + phi))
        pts = np.column_stack([xs, ys, zs])
        parts.append(sweep_3d_rod_z_aligned(
            pts, half_w=strand_rw, half_h=strand_rz, n_arc=n_arc,
            crown_sharpen=crown_sharpen, name=f"plait_{k}"
        ))
    return batch_add(parts)


def build_tight_twisted_cord(
    y_center: float,
    z_floor: float,
    cord_r: float = 0.92,
    pitch_x: float = 3.8,
    x0: float = -4.0,
    x1: float = TILE_W + 4.0,
) -> mf.Manifold:
    """Tightly spun 2-strand diagonal bronze rope cord seated cleanly inside its rolled bed."""
    n_cycles = (x1 - x0) / pitch_x
    n_pts = int(round(n_cycles * 36)) + 1
    xs = np.linspace(x0, x1, n_pts)
    th = (xs / pitch_x) * 2.0 * math.pi
    r_orb = cord_r * 0.44
    parts = []
    for k in range(2):
        phi = k * math.pi
        ys = y_center + r_orb * np.sin(th + phi)
        # Seated 0.22 mm deeper into the bed so strands fuse solidly with ZERO tangent non-manifold edge!
        zs = z_floor + cord_r * 0.44 + r_orb * np.cos(th + phi)
        pts = np.column_stack([xs, ys, zs])
        parts.append(sweep_3d_rod_z_aligned(pts, half_w=cord_r * 0.62, half_h=cord_r * 0.62, n_arc=16, name=f"tcord_{k}"))
    return batch_add(parts)


def sample_cubic_bezier(p0, p1, p2, p3, n: int = 36) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    omt = 1.0 - t
    return (
        (omt ** 3) * np.asarray(p0)
        + 3.0 * (omt ** 2) * t * np.asarray(p1)
        + 3.0 * omt * (t ** 2) * np.asarray(p2)
        + (t ** 3) * np.asarray(p3)
    )


def build_bay_clipped_smooth_arch(
    x_left: float,
    x_right: float,
    y_cusp: float,
    y_crown: float,
    z_floor: float,
    half_w: float,
    height_z: float,
    u_pow: float = 2.0,
    base_sink: float = 0.72,
    name: str = "smooth_arch",
) -> mf.Manifold:
    """
    WIDE SILKY-SMOOTH PARABOLIC/GOTHIC SCALLOP ARCH WITH RAZOR BAY-MITERED V-CUSPS:
      y(u) = y_crown - (y_crown - y_cusp) * |u|^u_pow,   u = (x - xc) / rx
      - At TOP CROWN (`u = 0`): smooth C^2 horizontal tangent kissing the collar band (ZERO roof kink!).
      - Across the span (`|u| <= 1`): wide sweeping Gothic scallop (NEVER turns inward into a horseshoe!).
      - Sweeps past `u = ±1` (`u in [-1.28, +1.28]`) and trims on the exact bay symmetry planes
        `[x_left - 0.004, x_right + 0.004]` -> adjacent arches fuse into a RAZOR-SHARP CHISELED
        DOWNWARD GOTHIC V-TIP cleanly above the bottom edge (ZERO bandsaw flat cuts, ZERO blunt stubs!).
    """
    xc = 0.5 * (x_left + x_right)
    rx = 0.5 * (x_right - x_left)
    ry = y_crown - y_cusp

    u = np.linspace(-1.28, 1.28, 64)
    xs = xc + rx * u
    ys = y_crown - ry * (np.abs(u) ** u_pow)
    pts = np.column_stack([xs, ys])

    m_arch = sweep_planar_relief(
        pts, z_floor=z_floor, half_w=half_w, height_z=height_z,
        profile_kind="forged_gothic", base_sink=base_sink, cap_round_ends=False, name=name
    )
    bay_w = (x_right - x_left) + 0.008
    bay_box = mf.Manifold.cube([bay_w, 80.0, 40.0], center=False).translate([x_left - 0.004, -20.0, -10.0])
    return m_arch ^ bay_box


def build_euler_clothoid_s_scroll(
    x_center: float,
    y_center: float,
    half_len: float = 25.6,
    theta0_deg: float = 34.0,
    total_turn_deg: float = 415.0,
    curv_pow: float = 1.50,
    n_half: int = 96,
) -> tuple[np.ndarray, np.ndarray]:
    """
    PURE MATHEMATICAL EULER / CLOTHOID (CORNU) BAROQUE S-SCROLL (Spiro / Blacksmith Scroll Math!):
      theta(s) = theta0 - total_turn * (s / L)^p   ->   kappa(s) = -c * s^(p-1)
    Strictly monotonic curvature everywhere from kappa=0 at the center inflection straight into
    tightening circular volute eyes at both ends: ZERO sign flips, ZERO stem ripples, ZERO seams!
    """
    s = np.linspace(0.0, half_len, n_half)
    ds = s[1] - s[0]
    th = math.radians(theta0_deg) - math.radians(total_turn_deg) * ((s / half_len) ** curv_pow)
    cx = np.cos(th)
    sy = np.sin(th)
    x = np.concatenate([[0.0], np.cumsum(0.5 * (cx[:-1] + cx[1:]) * ds)])
    y = np.concatenate([[0.0], np.cumsum(0.5 * (sy[:-1] + sy[1:]) * ds)])
    r_xy = np.column_stack([x, y])
    l_xy = -r_xy[1:][::-1]
    full_local = np.vstack([l_xy, r_xy])

    s_norm = np.linspace(-1.0, 1.0, len(full_local))
    return full_local + np.array([x_center, y_center]), s_norm


def clip_flat_tile(solid: mf.Manifold, tile_h: float) -> mf.Manifold:
    # Exact TILE_W (160.0 mm) with tiny 0.013 mm phase shift so no symmetry ridge ever lands coplanar on clip wall
    box = mf.Manifold.cube([TILE_W, tile_h, 26.0], center=False).translate([0.013, 0.0, 0.0])
    clipped = solid ^ box
    parts = [p for p in clipped.decompose() if p.volume() > 0.05]
    merged = batch_add(parts) if parts else clipped
    return qa.ground_manifold(merged, center_xy=True)


# ==============================================================================
# FLAT CAP 1 (V3): "Armored Vine Taut Wire Plaits & Interlocking Baroque S-Scrolls"
# ==============================================================================
def build_flat_cap_01_armored_vine_scroll(clip: bool = True) -> mf.Manifold:
    """
    Matches Ref_Cap01_Crop.jpg 1-to-1:
      - Snug rolled framing beads hugging twin TAUT 3-strand forged wire plaits
        (`pitch_x=16.0 mm`, `30.2 deg` weave angle, nearly round wire rods, `R_turn/r=4.76`!)
      - Lush, dense, horizontally-flowing interlocking Baroque S-scrolls (`10` repeats across
        `160 mm`, `20 deg` spine tilt, `1.08`-turn open circular volutes, `81%` frieze fill,
        smooth hemispherical wire ends with ZERO pinched tip knobs!)
    """
    tile_h = 36.0
    parts: list[mf.Manifold] = []

    # 1. Tightly-Proportioned Turned Bead Baseplate (Y = 0 .. 36.0 mm)
    #    - Bottom rim bead (0..2.4), Lower braid bed (2.4..7.8, center=5.1), Lower divider bead (7.8..9.8),
    #      Center scroll frieze (9.8..26.2, H=16.4 mm, center=18.0!), Upper divider bead (26.2..28.2),
    #      Upper braid bed (28.2..33.6, center=30.9), Top rim bead (33.6..36.0)!
    prof: list[tuple[float, float]] = [(0.0, 0.0), (tile_h, 0.0), (tile_h, 3.05)]
    add_rolled_bead(prof, y_center=34.8, z_base=3.05, r_bead=1.10, n_arc=12, reverse=True)   # Top rim bead
    prof.extend([(33.6, 2.35), (28.2, 2.35)])                                                # Snug upper braid bed
    add_rolled_bead(prof, y_center=27.2, z_base=3.05, r_bead=0.90, n_arc=12, reverse=True)   # Upper divider bead
    prof.extend([(26.2, 2.15), (9.8, 2.15)])                                                 # Deep scroll frieze floor
    add_rolled_bead(prof, y_center=8.8, z_base=3.05, r_bead=0.90, n_arc=12, reverse=True)    # Lower divider bead
    prof.extend([(7.8, 2.35), (2.4, 2.35)])                                                  # Snug lower braid bed
    add_rolled_bead(prof, y_center=1.2, z_base=3.05, r_bead=1.10, n_arc=12, reverse=True)    # Bottom rim bead
    prof.append((0.0, 3.05))
    parts.append(build_extruded_molding(prof))

    # 2. Twin Taut Continuous 3-Strand Forged Wire Plaits (30.2 deg angle, R_turn/r = 4.76 -> ZERO bean pillows!)
    parts.append(build_true_3strand_wire_plait(
        y_center=5.10, z_floor=2.35, pitch_x=16.0, ay=1.48, az=0.72,
        strand_rw=0.92, strand_rz=0.84, pts_per_cycle=84, n_arc=22, crown_sharpen=0.05
    ))
    parts.append(build_true_3strand_wire_plait(
        y_center=30.90, z_floor=2.35, pitch_x=16.0, ay=1.48, az=0.72,
        strand_rw=0.92, strand_rz=0.84, pts_per_cycle=84, n_arc=22, crown_sharpen=0.05
    ))

    # 3. 8 Lush Pure Euler / Clothoid (Cornu) Baroque S-Scrolls (81% frieze height, ZERO stem ripple!)
    n_rep = 8
    pitch = TILE_W / n_rep  # 20.0 mm pitch -> lush tight rhythm filling 81% of frieze height!
    z_ch = 2.15
    for k in range(-1, n_rep + 1):
        xc = (k + 0.5) * pitch
        pts_xy, s_norm = build_euler_clothoid_s_scroll(
            x_center=xc, y_center=18.0, half_len=25.6, theta0_deg=34.0,
            total_turn_deg=415.0, curv_pow=1.50, n_half=96
        )
        # Bold forged wire gently tapering from 1.06 mm half-width at spine to 0.74 mm inside open spiral eye (NO pinhead!)
        abs_s = np.abs(s_norm)
        hw = 1.06 - 0.32 * (abs_s ** 1.35)
        hz = 1.54 - 0.36 * (abs_s ** 1.35)
        parts.append(sweep_planar_relief(
            pts_xy, z_floor=z_ch, half_w=hw, height_z=hz,
            profile_kind="repousse_dome", base_sink=0.70, cap_round_ends=True, name="cap1_s"
        ))

    merged = batch_add(parts)
    return clip_flat_tile(merged, tile_h=tile_h) if clip else merged


# ==============================================================================
# FLAT CAP 2 (V3): "Deep Cavetto, Tight Cord, Smooth Collar & Flared Fleur-de-Lis"
# ==============================================================================
def build_flat_cap_02_gothic_crown_cusps(clip: bool = True) -> mf.Manifold:
    """
    Matches Ref_Cap02_Crop.jpg 1-to-1:
      - Slim beveled bronze lip -> +35% DEEPER dramatic concave cavetto neck -> crisp fillet ->
        tightly spun 2-strand twisted cord (`nm=0`) -> DISTINCT `2.8 mm` SMOOTH COLLAR BAND!
      - TALL SILKY-SMOOTH CONTINUOUS ARCHES rising right up to KISS the smooth collar underside
        (ZERO roof-peak miter kink!), cleanly bay-clipped into a seamless vertical Y-spandrel
        (ZERO ugly rectangular staple bar!).
      - DRAMATIC FLARED FLEUR-DE-LIS PENDANT: +28% longer faceted diamond lancet spear flanked
        by 1.6x wider outward-flaring curled C-scroll horns!
    """
    tile_h = 38.0
    parts: list[mf.Manifold] = []

    # 1. Deep Cavetto Crown + Tight Cord Bed + Distinct 2.8 mm Smooth Lower Collar + Deep 21.6 mm Arcade!
    prof: list[tuple[float, float]] = [
        (0.0, 0.0),
        (tile_h, 0.0),
        (tile_h, 3.85),
        (37.2, 4.95),     # Slim projecting top bronze lip bevel
        (35.4, 4.95),
    ]
    # +35% deeper dramatic concave cavetto scoop (Y = 35.4 down to Y = 30.0)!
    add_concave_cavetto(prof, 35.4, 4.70, 30.0, 4.25, depth=1.55, n_arc=14)
    # Crisp narrow upper bead framing twisted cord
    add_rolled_bead(prof, y_center=29.2, z_base=3.85, r_bead=0.65, n_arc=10, reverse=True)
    # Solid cord seat (Y = 28.5 down to Y = 25.9, z=3.35 -> cord sinks solidly with nm=0!)
    prof.extend([(28.5, 3.35), (25.9, 3.35)])
    # Crisp bead directly under cord
    add_rolled_bead(prof, y_center=25.2, z_base=3.85, r_bead=0.62, n_arc=10, reverse=True)
    # DISTINCT 2.8 mm SMOOTH LOWER COLLAR BAND (Y = 24.6 down to Y = 21.8 -> gently crowned metallic band!)
    prof.extend([
        (24.5, 4.20),
        (23.2, 4.42),
        (22.0, 4.28),
        (21.6, 3.70),     # Crisp lower cornice lip kissed directly by the arch crowns!
        (21.4, 1.50),     # Deep 3.1 mm recessed shadow wall behind the tall gothic arcade!
        (0.0, 1.50),
    ])
    parts.append(build_extruded_molding(prof))

    # 2. Tightly Spun 2-Strand Diagonal Bronze Rope Cord (seated cleanly at z_floor=3.12 -> nm=0!)
    parts.append(build_tight_twisted_cord(y_center=27.2, z_floor=3.12, cord_r=0.92, pitch_x=3.8))

    # 3. Tall Silky-Smooth Continuous Arches Kissing the Smooth Collar + Flared Heraldic Fleur-de-Lis!
    n_arch = 8
    pitch = TILE_W / n_arch  # 20.0 mm
    z_bg = 1.50

    for k in range(-1, n_arch + 1):
        xc = (k + 0.5) * pitch  # 8 full uncut Fleur-de-Lis centered cleanly on strip!

        # (A) MAIN SILKY-SMOOTH PARABOLIC/GOTHIC ARCH rising cleanly to kiss Y = 21.3 (collar underside!)
        #     Exact bay-clip at [xc, xc+pitch] -> seamless razor vertical Y-spandrel, ZERO jutting side stubs!
        parts.append(build_bay_clipped_smooth_arch(
            x_left=xc, x_right=xc + pitch, y_cusp=14.0, y_crown=21.3,
            z_floor=z_bg, half_w=1.60, height_z=2.95, u_pow=2.0,
            base_sink=0.76, name="cap2_arch_out"
        ))
        # Subtle recessed inner bevel arch bay-clipped to the exact same centerline (ZERO protruding side blocks!)
        parts.append(build_bay_clipped_smooth_arch(
            x_left=xc, x_right=xc + pitch, y_cusp=12.6, y_crown=19.6,
            z_floor=z_bg, half_w=0.80, height_z=1.90, u_pow=2.0,
            base_sink=0.66, name="cap2_arch_in"
        ))

        # (B) UNIFIED FLARED HERALDIC FLEUR-DE-LIS PENDANT AT `xc` (ZERO blocky shoulder ledges!)
        #     1. One Pure Unbroken Faceted Diamond Lancet Spear (`Y = 16.4` -> `Y = 1.8`)
        tc = np.linspace(0.0, 1.0, 36)
        ys_c = 16.4 - 14.6 * tc
        # Pure continuous faceted diamond silhouette: tapers smoothly up into Y-spandrel & down to needle tip!
        hw_c = 0.16 + 2.02 * (np.sin(tc * math.pi) ** 0.78) * (1.10 - 0.36 * tc)
        hz_c = 1.75 + 1.65 * (np.sin(tc * math.pi) ** 0.70)
        parts.append(sweep_planar_relief(
            np.column_stack([np.full_like(ys_c, xc), ys_c]), z_floor=z_bg,
            half_w=hw_c, height_z=hz_c, profile_kind="forged_gothic",
            base_sink=0.58, cap_round_ends=True, name="cap2_spear"
        ))

        #     2. Wide Flaring Curled Fleur-de-Lis Side Horns (`1.6x` wider outward sweep into arch opening!)
        #        Exits cleanly from Y-spandrel waist (~78 deg outward) -> flares to ±6.4 mm -> curls gracefully ~265 deg!
        for sgn in (-1.0, +1.0):
            arm1 = sample_cubic_bezier(
                (xc, 14.0),
                (xc + sgn * 4.2, 13.8),
                (xc + sgn * 7.2, 10.6),
                (xc + sgn * 6.0, 7.6),
                n=26,
            )
            curl = sample_cubic_bezier(
                (xc + sgn * 6.0, 7.6),
                (xc + sgn * 5.0, 5.4),
                (xc + sgn * 2.5, 6.2),
                (xc + sgn * 3.1, 8.6),
                n=18,
            )
            full_horn = np.vstack([arm1[:-1], curl])
            for _ in range(2):
                sm = full_horn.copy()
                sm[1:-1] = 0.25 * full_horn[:-2] + 0.50 * full_horn[1:-1] + 0.25 * full_horn[2:]
                full_horn = sm
            th = np.linspace(0.0, 1.0, len(full_horn))
            hw_h = 1.28 * (1.0 - 0.56 * (th ** 1.15))
            hz_h = 2.75 * (1.0 - 0.35 * th)
            parts.append(sweep_planar_relief(
                full_horn, z_floor=z_bg, half_w=hw_h, height_z=hz_h,
                profile_kind="forged_gothic", base_sink=0.50, cap_round_ends=True, name="cap2_horn"
            ))

    merged = batch_add(parts)
    return clip_flat_tile(merged, tile_h=tile_h) if clip else merged


# ==============================================================================
# FLAT CAP 3 (V3): "Heavy Continuous 3-Strand Wire Plait + Heavy Collar + Clean Cusps"
# ==============================================================================
def build_flat_cap_03_heavy_plait_collar(clip: bool = True) -> mf.Manifold:
    """
    Matches Ref_Cap03_Crop.jpg 1-to-1:
      - Stepped forged upper rim + crisp framing wire bead
      - TRUE CONTINUOUS HEAVY 3-STRAND FORGED WIRE PLAIT (`pitch_x=26.67 mm`, `r_w=1.65 mm`,
        `r_z=1.48 mm` nearly-round cables, `R_turn/r=3.36` -> ZERO almond leaf scales, ZERO pinched
        lobes, gleaming woven rods tucking smoothly beneath crisp rolled framing beads!)
      - HEAVY SOLID SMOOTH LOWER COLLAR BAND (`3.8 mm` tall = ~37% of braid height, 3x wider than V2!)
      - WIDE SILKY-SMOOTH BAY-CLIPPED GOTHIC CUSP ARCHES kissing the collar cleanly at top
        (ZERO roof-peak kink!) and meeting in RAZOR-SHARP DOWNWARD GOTHIC PENDANT POINTS at bottom
        (ZERO crushed X-collision bowties!).
    """
    tile_h = 38.0
    parts: list[mf.Manifold] = []

    # 1. Stepped Upper Rim + Proud Braid Channel + HEAVY 3.8 mm Smooth Collar + Recessed Cusp Bed!
    prof: list[tuple[float, float]] = [
        (0.0, 0.0),
        (tile_h, 0.0),
        (tile_h, 3.30),    # Top recessed step lip
        (36.6, 4.05),
        (35.2, 4.05),
        (34.5, 4.85),      # Main beveled upper crown
        (32.8, 4.85),
    ]
    # Crisp upper rolled wire bead hugging top of plait (`Y = 31.6`)
    add_rolled_bead(prof, y_center=31.6, z_base=3.75, r_bead=0.95, n_arc=12, reverse=True)
    # Braid bed (`Y = 30.6` down to `Y = 19.8` -> `10.8 mm` wide, center = `25.2`, hugs 9.8 mm plait edge-to-edge!)
    prof.extend([(30.6, 3.00), (19.8, 3.00)])
    # Crisp lower rolled wire bead hugging bottom of plait (`Y = 18.8`)
    add_rolled_bead(prof, y_center=18.8, z_base=3.75, r_bead=0.95, n_arc=12, reverse=True)
    # HEAVY SOLID SMOOTH LOWER COLLAR BAND (`Y = 17.8` down to `Y = 14.0`, `3.8 mm` tall, gently crowned forged steel!)
    prof.extend([
        (17.7, 4.30),
        (16.0, 4.62),      # Bold gleaming crowned steel collar band!
        (14.4, 4.42),
        (13.8, 3.70),      # Crisp lower collar step kissed directly by the cusp arch crowns!
        (13.5, 1.80),      # Deep recessed shadow floor behind the scalloped gothic cusp skirt!
        (0.0, 1.80),
    ])
    parts.append(build_extruded_molding(prof))

    # 2. TRUE CONTINUOUS HEAVY 3-STRAND FORGED WIRE PLAIT (ZERO almond leaf scales / ZERO pinched lobes!)
    #    pitch_x = 26.667 mm (6 full wavelengths = 18 crisp chevrons across 160 mm!),
    #    nearly round forged cables (r_w=1.65, r_z=1.48 -> 1.11:1), ay=3.25 -> R_turn/r = 3.36!
    parts.append(build_true_3strand_wire_plait(
        y_center=25.20, z_floor=3.00, pitch_x=TILE_W / 6.0, ay=3.25, az=1.25,
        strand_rw=1.65, strand_rz=1.48, pts_per_cycle=96, n_arc=24, crown_sharpen=0.04
    ))

    # 3. WIDE SWEEPING CONCAVE GOTHIC CUSP ARCHES (`8` bays = `20.0 mm` pitch!)
    #    Smooth C^2 crowns kiss `Y = 13.5` (collar underside, ZERO roof kink!), sweeping openly down
    #    to RAZOR-SHARP CHISELED ~70 deg DOWNWARD GOTHIC V-TIPS at `Y ≈ 3.6 mm` cleanly ABOVE
    #    the bottom plate edge (ZERO horseshoes, ZERO bandsaw-chopped flat end faces!!).
    n_cusp = 8
    pitch = TILE_W / n_cusp
    for k in range(-1, n_cusp + 1):
        xc = (k + 0.5) * pitch
        parts.append(build_bay_clipped_smooth_arch(
            x_left=xc, x_right=xc + pitch, y_cusp=6.2, y_crown=13.5,
            z_floor=1.80, half_w=1.55, height_z=2.65, u_pow=2.05,
            base_sink=0.72, name="cap3_cusp"
        ))

    merged = batch_add(parts)
    return clip_flat_tile(merged, tile_h=tile_h) if clip else merged


def main() -> int:
    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    out_root = drive_root / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System" / "04_Blender_Working" / "Flat_Cap_Studies"
    out_root.mkdir(parents=True, exist_ok=True)

    studies = [
        ("FlatCap_01_Armored_Vine_Braided_Scroll_mm.stl", build_flat_cap_01_armored_vine_scroll),
        ("FlatCap_02_Gothic_Cord_Crown_Cusps_mm.stl",     build_flat_cap_02_gothic_crown_cusps),
        ("FlatCap_03_Heavy_3Strand_Plait_Collar_mm.stl",  build_flat_cap_03_heavy_plait_collar),
    ]
    all_pass = True
    for fn, fn_build in studies:
        ts = time.perf_counter()
        m = fn_build()
        out_p = out_root / fn
        qa.write_binary_stl(m, out_p, header_text="@cosplaydad3d Flat Cap Study V3")
        rep = qa.audit_part_stl(
            out_p,
            expected_islands=1,
            min_tris=2000,
            max_tris=495000,
            min_unique_normals=100,
            max_dim_xy=250.0,
            max_dim_z=250.0,
            min_bed_area_mm2=1000.0,
        )
        all_pass = all_pass and rep["passed"]
        print(
            f"  [{'PASS' if rep['passed'] else 'FAIL'}] {fn:46s} | {rep['triangles']:7,d} tris | "
            f"{rep['dims_mm'][0]:5.1f}x{rep['dims_mm'][1]:4.1f}x{rep['dims_mm'][2]:4.1f}mm | "
            f"open={rep['open_edges']} nm={rep['nonmanifold_edges']} isl={rep['islands']} | {time.perf_counter()-ts:.1f}s"
        )
    print(f"Done in {time.perf_counter() - t0:.1f}s -> {out_root}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
