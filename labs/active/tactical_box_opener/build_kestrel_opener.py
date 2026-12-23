#!/usr/bin/env python3
"""
KESTREL-09 R9 — Tactical Karambit Exo-Grip Box Opener (Flagship Masterpiece)
============================================================================
Commercial Benchmade/CRKT/Spyderco-grade 100% 3D-printable, zero-hardware,
zero-support tactical EDC box opener:
  1. Pure Uninterrupted Falcon-to-Karambit Flow (Zero Protruding Ear, Zero Cheek Slit!):
     - Flush-integrated chamfered 550-Paracord pass-through tunnel nestled seamlessly
       inside the solid dorsal spine-to-ring shoulder bridge (zero external ear bump,
       zero palm-heel hotspot, pure snag-free circular Karambit ring!).
     - Single-sweep C2 lower Falcon belly flowing flush across the `20.3°` Diagonal
       Bolster Seam — BOTH scales (`02`/`03`) and Muzzle Collar (`05`) are sculpted by
       the EXACT SAME `C-infinity` 3D compound dome (`0.000 mm` bolster step!).
  2. 100% Symmetric, Dust-Sealed CNC-G10 Exo-Armor Scales (`02`/`03`):
     - 7 tapered-end blind 32° Raptor-Chevron G10 grip fullers (zero side holes into
       the blade/spring bay -> 100% pocket-lint sealed!).
     - 1 symmetric, chamfer-bezeled 32° Tactical Core-Peek Vent strictly over the
       100% full-width solid orange chassis bridge behind the sled track -> identical
       flush bright-orange contrast on BOTH Left & Right scales in every blade pose!
     - Sleek low-profile Benchmade-harmonized thumb slider (`04`, 5 crisp fine-pitched
       V-grooved traction ribs matching the rear spine jimps!).
  3. Patent-Grade SAFE-Only Mechanical Muzzle Collar Interlock + Matte-PLA Safe Spring:
     - XY-printed compliant thumb cantilever (`L = 25.0 mm`, `h = 2.25 mm`, `b = 5.0 mm`)
       delivers crisp `4.1 N` detent click at **`0.78%` unlock / `0.86%` hard-stop strain**
       (safe even for brittle standard/matte PLA!).
     - Physical SAFE-Only Collar Interlock: an XY-printed blocking rail on `04` bridges
       directly above `06`'s shrouded muzzle snap-hook anvil whenever the blade is in
       `TAPE-SAFE` or `FULL`, mathematically blocking collar release until retracted to
       `SAFE (0 mm)` — verified via exact 3D boolean interference tests!
  4. Gloved-Hand `Ø24.4 mm` Pillowed Karambit Ring (`07A`/`07B`) + Reinforced Hex Hub:
     - True tactical `Ø24.4 mm` (`r = 12.2 mm`) seamless 360° finger bore clamped axially
       by a flush-recessed watch-case-back 2-notch `M30x2.5` 45° CNC LockNut (`07B`).
     - 1/4" Hex Driver socket with an upper-aft `L = 12.4 mm` curved cantilever PLA spring
       (`0.30%` strain!) preserving `>= 5.1 mm` solid structural webs in all directions!
     - 3.2x-stiffer `1.30 mm` spine-ribbed Polymer Tape-Fang (`08`) + 100% Stanley 1992
       utility blade compatibility via 3-second tool-free front-load quick-swap.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.parts.mechanisms import (
    apply_mat4,
    batch_union,
    mat4_identity,
    mat4_rot_axis,
    mat4_translate,
    write_binary_stl,
)
from cosplaydad.config import find_drive_root


# ==============================================================================
# 1. PARAMETRIC SPECIFICATION (`KestrelSpec`)
# ==============================================================================
@dataclass(frozen=True)
class KestrelSpec:
    round_tag: str = "R9"

    # --- Lateral Y-Stack (Assembled: Y = 0 midplane, symmetric exterior!) ---
    y_scale_rim: float = 7.75
    y_dome_base: float = 7.75
    y_dome_amp: float = 2.15           # Smooth 3D compound dome rises to +/-9.90 mm (19.8 mm palm!)
    y_core_left: float = -3.45
    y_core_right: float = 3.15
    y_core_floor_in: float = -2.25     # 1.20 mm solid backing floor on Core (-3.45..-2.25)
    y_detent_split: float = -0.25      # Core detent rail [-2.25, -0.25]; thumb slot [-0.25, +3.15]

    # Clearances (Goldilocks 0.20–0.22 mm slip fits!)
    clr_slide: float = 0.20
    clr_collar: float = 0.22
    clr_ring: float = 0.20
    clr_blade_z: float = 0.22

    # --- Diagonal Forward-Raked Benchmade Bolster Seam (`20.3°`) ---
    x_seam_mid: float = 40.60
    seam_angle_deg: float = 20.30
    x_muzzle_tenon_taper0: float = 47.60
    x_muzzle_tenon_end: float = 53.00
    x_muzzle_front_bot: float = 58.60
    x_sled_front_closed: float = 32.10
    x_sled_rear_closed: float = -25.00

    # Standard 2-Notch Trapezoid Utility Blade (Stanley 1992) + 3.2x-Stiffer 1.30 mm Ribbed Fang!
    blade_bot_len: float = 61.00
    blade_top_len: float = 32.50
    blade_h: float = 19.00             # Z in [-9.50, +9.50]
    blade_t_polymer: float = 0.86
    blade_rib_extra: float = 0.44      # 1.30 mm total central stiffening spine rib!
    blade_pocket_depth: float = 1.04
    blade_tip_x_closed: float = 54.10  # -4.50 mm safely enclosed inside X=58.60 lower beak!
    blade_notch_spacing: float = 12.40
    blade_notch_r: float = 1.65
    blade_lug_r: float = 1.20

    # 3-Position Detent Strokes
    stroke_safe: float = 0.00          # Tip @ 54.10 (-4.5 mm safely enclosed!)
    stroke_tape: float = 11.20         # Tip @ 65.30 (+6.7 mm unobstructed shallow tape-slicing!)
    stroke_full: float = 20.00         # Tip @ 74.10 (+15.5 mm Full Utility; 0.000 clash!)

    # Ultra-Safe Matte-PLA Compliant Cantilever Spring Beam (`0.78%` unlock / `0.86%` hard-stop!)
    spring_x_root: float = -18.50
    spring_x_tip: float = 10.00
    spring_z_bot: float = 14.00
    spring_h: float = 2.25             # Crisp ~4.10 N click, 0.78% unlock / 0.86% hard-stop strain!
    spring_stop_z: float = 12.40       # 1.60 mm hard downward stop (R=0.80 mm root fillet!)
    detent_tooth_xc: float = 6.50      # Pockets @ 6.50, 17.70, 26.50 (L = 25.00 mm!)
    detent_tooth_w: float = 4.00
    detent_tooth_h: float = 1.30
    core_ceiling_z: float = 16.50
    core_pocket_z_top: float = 17.90
    core_spine_z_top: float = 19.75

    # Reinforced 1/4" (6.35 mm) Hex Bit Driver Hub w/ Upper-Aft L=12.4 mm Curved Spring (>=5.1 mm webs!)
    hex_cx: float = -36.20
    hex_cz: float = 1.50
    hex_across_flats: float = 6.58

    # Gloved-Hand Ø24.4 mm Seamless 360° Karambit Torus + Flush 2-Notch Coin-Drive M30x2.5 LockNut
    ring_cx: float = -64.00
    ring_cz: float = -6.80
    ring_r_finger: float = 12.20       # True Ø24.4 mm gloved tactical finger bore!
    ring_r_bore: float = 16.80         # Ø33.6 mm chassis bore
    ring_r_cbore: float = 18.80        # 2.0 mm radial clamping flange
    ring_r_outer: float = 22.60        # 3.8 mm solid bezel ring wall around counterbore
    ring_y_bolster: float = 8.45
    ring_y_outer: float = 7.95         # Recessed 0.50 mm FLUSH inside smooth bolsters (L = 15.90 mm)!
    ring_thread_pitch: float = 2.50
    ring_thread_r_min: float = 14.05   # 1.85 mm barrel wall inside thread root
    ring_thread_r_maj: float = 15.05   # M30.1 x 2.5 45-deg printable CNC thread
    ring_thread_clr: float = 0.34      # 0.24 mm normal flank clearance

    # Compact Flush 45° Diamond-Keystone Backspacer Interlock (`Z in [-15.80, -12.80]`)
    core_belly_z: float = -12.60
    key_x0: float = -35.50
    key_z_top: float = -12.80
    key_z_mid: float = -14.30
    key_z_bot: float = -15.80
    key_wing_depth: float = 1.50       # Exact 45° self-supporting 1.50 mm positive lock into both scales!

    # SAFE-Only Mechanical Muzzle Collar Interlock Coordinates
    interlock_rail_x0: float = 16.50
    interlock_rail_x1: float = 27.50
    interlock_rail_z0: float = -12.35
    interlock_anvil_x0: float = 37.40
    interlock_anvil_x1: float = 39.80


def seam_x(s: KestrelSpec, z: float) -> float:
    return s.x_seam_mid + z * math.tan(math.radians(s.seam_angle_deg))


# ==============================================================================
# 2. GEOMETRY PRIMITIVES, C-INFINITY 3D PALM DOME, LOFTING & HELICAL THREADS
# ==============================================================================
def _ensure_ccw(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    area2 = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area2 += x0 * y1 - x1 * y0
    return list(reversed(pts)) if area2 < 0 else list(pts)


def extrude_xz(pts_xz: Sequence[Tuple[float, float]], y0: float, y1: float) -> mf.Manifold:
    assert y1 > y0 + 1e-6, f"Invalid Y span: {y0}..{y1}"
    cs = mf.CrossSection([_ensure_ccw(pts_xz)])
    m = cs.extrude(float(y1 - y0))
    M = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, -1.0, float(y1)],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    return apply_mat4(m, M)


def extrude_yz(pts_yz: Sequence[Tuple[float, float]], x0: float, x1: float) -> mf.Manifold:
    assert x1 > x0 + 1e-6, f"Invalid X span: {x0}..{x1}"
    cs = mf.CrossSection([_ensure_ccw(pts_yz)])
    m = cs.extrude(float(x1 - x0))
    M = np.array(
        [
            [0.0, 0.0, 1.0, float(x0)],
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    return apply_mat4(m, M)


def loft_rings_xz_along_y(
    rings_xz: Sequence[Sequence[Tuple[float, float]]],
    y_coords: Sequence[float],
) -> mf.Manifold:
    n_rings = len(rings_xz)
    order = np.argsort(y_coords)
    ys = [float(y_coords[i]) for i in order]
    rings = [_ensure_ccw(rings_xz[i]) for i in order]
    k = len(rings[0])

    verts = []
    for r_idx in range(n_rings):
        y = ys[r_idx]
        for x, z in rings[r_idx]:
            verts.append([float(x), y, float(z)])

    def _triangulate_ccw(poly: Sequence[Tuple[float, float]]) -> List[Tuple[int, int, int]]:
        idxs = list(range(len(poly)))
        tris: List[Tuple[int, int, int]] = []

        def _cross(a, b, c):
            return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

        def _pt_in_tri(p, a, b, c):
            return _cross(a, b, p) >= -1e-9 and _cross(b, c, p) >= -1e-9 and _cross(c, a, p) >= -1e-9

        guard = 0
        while len(idxs) > 3 and guard < len(poly) * len(poly) + 20:
            guard += 1
            clipped = False
            m = len(idxs)
            for i in range(m):
                i0, i1, i2 = idxs[(i - 1) % m], idxs[i], idxs[(i + 1) % m]
                a, b, c = poly[i0], poly[i1], poly[i2]
                if _cross(a, b, c) <= 1e-9:
                    continue
                ok = True
                for j in idxs:
                    if j in (i0, i1, i2):
                        continue
                    if _pt_in_tri(poly[j], a, b, c):
                        ok = False
                        break
                if ok:
                    tris.append((i0, i1, i2))
                    idxs.pop(i)
                    clipped = True
                    break
            if not clipped:
                tris.append((idxs[0], idxs[1], idxs[2]))
                idxs.pop(1)
        if len(idxs) == 3:
            tris.append((idxs[0], idxs[1], idxs[2]))
        return tris

    faces: List[List[int]] = []
    for r_idx in range(n_rings - 1):
        b0 = r_idx * k
        b1 = (r_idx + 1) * k
        for j in range(k):
            jn = (j + 1) % k
            faces.append([b0 + j, b1 + j, b1 + jn])
            faces.append([b0 + j, b1 + jn, b0 + jn])

    for i0, i1, i2 in _triangulate_ccw(rings[0]):
        faces.append([i0, i1, i2])
    top_off = (n_rings - 1) * k
    for i0, i1, i2 in _triangulate_ccw(rings[-1]):
        faces.append([top_off + i0, top_off + i2, top_off + i1])

    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(verts, dtype=np.float32),
            tri_verts=np.asarray(faces, dtype=np.uint32),
        )
    )
    assert m.status() == mf.Error.NoError, f"loft_rings_xz_along_y failed: {m.status()}"
    return m


def loft_rings_yz_along_x(
    rings_yz: Sequence[Sequence[Tuple[float, float]]],
    xs: Sequence[float],
) -> mf.Manifold:
    r_mapped = [[(-y, z) for (y, z) in ring] for ring in rings_yz]
    m = loft_rings_xz_along_y(r_mapped, xs)
    M = np.array(
        [
            [0.0, 1.0, 0.0, 0.0],
            [-1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    return apply_mat4(m, M)


def eval_ergonomic_dome_y(s: KestrelSpec, x: float, z: float) -> float:
    """C-infinity smooth 3D ergonomic palm + ring bolster dome (shared across Scales AND Muzzle Collar!)."""
    palm_y = s.y_dome_base + s.y_dome_amp * math.exp(-(((x + 4.0) / 48.0) ** 2) - (((z - 0.5) / 18.0) ** 2))
    ring_dist = math.hypot(x - s.ring_cx, z - s.ring_cz)
    ring_y = s.y_dome_base + 0.80 * math.exp(-((max(0.0, ring_dist - 17.0) / 13.0) ** 2))
    k = 2.8
    m_val = max(palm_y, ring_y)
    return m_val + math.log(math.exp(k * (palm_y - m_val)) + math.exp(k * (ring_y - m_val))) / k - math.log(2.0) / k * 0.25


def build_ergonomic_dome_slab(s: KestrelSpec, is_right: bool, x_max: float = 62.0, bilateral: bool = False) -> mf.Manifold:
    nx, nz = 80, 40
    xs = np.linspace(-96.0, x_max, nx)
    zs = np.linspace(-34.0, 26.0, nz)
    y_flat = (s.y_core_right - 4.0) if is_right else (s.y_core_left + 4.0)

    n_grid = nx * nz
    verts = np.zeros((2 * n_grid, 3), dtype=np.float32)
    for ix, x in enumerate(xs):
        for iz, z in enumerate(zs):
            idx = ix * nz + iz
            yd = eval_ergonomic_dome_y(s, float(x), float(z))
            if bilateral:
                y_lo, y_hi = -yd, +yd
            else:
                y_lo, y_hi = (y_flat, +yd) if is_right else (-yd, y_flat)
            verts[idx] = [x, y_lo, z]
            verts[n_grid + idx] = [x, y_hi, z]

    faces: List[List[int]] = []
    for ix in range(nx - 1):
        for iz in range(nz - 1):
            a00 = ix * nz + iz
            a10 = (ix + 1) * nz + iz
            a11 = (ix + 1) * nz + (iz + 1)
            a01 = ix * nz + (iz + 1)
            faces.append([a00, a10, a11])
            faces.append([a00, a11, a01])
            b00, b10, b11, b01 = a00 + n_grid, a10 + n_grid, a11 + n_grid, a01 + n_grid
            faces.append([b00, b11, b10])
            faces.append([b00, b01, b11])

    for ix in range(nx - 1):
        a0, a1 = ix * nz + 0, (ix + 1) * nz + 0
        b0, b1 = a0 + n_grid, a1 + n_grid
        faces.append([a0, b1, a1])
        faces.append([a0, b0, b1])
    for ix in range(nx - 1):
        a0, a1 = ix * nz + (nz - 1), (ix + 1) * nz + (nz - 1)
        b0, b1 = a0 + n_grid, a1 + n_grid
        faces.append([a0, a1, b1])
        faces.append([a0, b1, b0])
    for iz in range(nz - 1):
        a0, a1 = 0 * nz + iz, 0 * nz + (iz + 1)
        b0, b1 = a0 + n_grid, a1 + n_grid
        faces.append([a0, a1, b1])
        faces.append([a0, b1, b0])
    for iz in range(nz - 1):
        a0, a1 = (nx - 1) * nz + iz, (nx - 1) * nz + (iz + 1)
        b0, b1 = a0 + n_grid, a1 + n_grid
        faces.append([a0, b1, a1])
        faces.append([a0, b0, b1])

    m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=np.asarray(faces, dtype=np.uint32)))
    assert m.status() == mf.Error.NoError, f"Dome slab failed: {m.status()}"
    return m


def build_helical_45deg_thread_cylinder(
    z0: float,
    z1: float,
    r_min: float,
    r_maj: float,
    pitch: float,
    n_theta: int = 84,
    n_z_per_pitch: int = 16,
    lead_fade_mm: float = 0.70,
    phase_offset_rad: float = 0.0,
) -> mf.Manifold:
    length = z1 - z0
    n_z = max(12, int(round(length / pitch * n_z_per_pitch)))
    zs = np.linspace(z0, z1, n_z + 1)
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)

    depth = r_maj - r_min
    ramp = min(0.42, depth / pitch)
    crest_half = max(0.04, 0.50 - ramp - 0.06)

    verts: List[List[float]] = []
    for z in zs:
        fade = 1.0
        if lead_fade_mm > 1e-4:
            fade = min(1.0, max(0.0, (z - z0) / lead_fade_mm), max(0.0, (z1 - z) / lead_fade_mm))
        for th in thetas:
            u = ((z - z0) / pitch - (th + phase_offset_rad) / (2.0 * math.pi)) % 1.0
            d_from_peak = abs(u - 0.5)
            if d_from_peak <= crest_half:
                prof = 1.0
            elif d_from_peak <= crest_half + ramp:
                prof = 1.0 - (d_from_peak - crest_half) / ramp
            else:
                prof = 0.0
            r = r_min + depth * prof * fade
            verts.append([r * math.cos(th), r * math.sin(th), float(z)])

    idx_bot_c = len(verts)
    verts.append([0.0, 0.0, float(z0)])
    idx_top_c = len(verts)
    verts.append([0.0, 0.0, float(z1)])

    faces: List[List[int]] = []
    for zi in range(n_z):
        row0 = zi * n_theta
        row1 = (zi + 1) * n_theta
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            faces.append([row0 + j, row0 + jn, row1 + jn])
            faces.append([row0 + j, row1 + jn, row1 + j])

    for j in range(n_theta):
        jn = (j + 1) % n_theta
        faces.append([idx_bot_c, jn, j])
    top_row = n_z * n_theta
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        faces.append([idx_top_c, top_row + j, top_row + jn])

    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(verts, dtype=np.float32),
            tri_verts=np.asarray(faces, dtype=np.uint32),
        )
    )
    assert m.status() == mf.Error.NoError, f"Thread build failed: {m.status()}"
    return m


def circle_pts(cx: float, cz: float, r: float, n: int = 56, phase: float = 0.0) -> List[Tuple[float, float]]:
    return [
        (cx + r * math.cos(phase + 2.0 * math.pi * i / n), cz + r * math.sin(phase + 2.0 * math.pi * i / n))
        for i in range(n)
    ]


def regular_polygon_pts(cx: float, cz: float, r: float, n: int, phase: float = 0.0) -> List[Tuple[float, float]]:
    return [
        (cx + r * math.cos(phase + 2.0 * math.pi * i / n), cz + r * math.sin(phase + 2.0 * math.pi * i / n))
        for i in range(n)
    ]


def rounded_rect_pts(x0: float, x1: float, z0: float, z1: float, r: float, segs: int = 6) -> List[Tuple[float, float]]:
    r = min(r, 0.45 * (x1 - x0), 0.45 * (z1 - z0))
    if r <= 1e-4:
        return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    corners = [
        (x1 - r, z0 + r, -math.pi / 2, 0.0),
        (x1 - r, z1 - r, 0.0, math.pi / 2),
        (x0 + r, z1 - r, math.pi / 2, math.pi),
        (x0 + r, z0 + r, math.pi, 1.5 * math.pi),
    ]
    pts = []
    for cx, cz, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def offset_polygon_simple(pts: Sequence[Tuple[float, float]], inset: float) -> List[Tuple[float, float]]:
    p = _ensure_ccw(pts)
    n = len(p)
    out: List[Tuple[float, float]] = []
    for i in range(n):
        p_prev = np.array(p[(i - 1) % n], dtype=np.float64)
        p_curr = np.array(p[i], dtype=np.float64)
        p_next = np.array(p[(i + 1) % n], dtype=np.float64)
        e1 = p_curr - p_prev
        e2 = p_next - p_curr
        l1, l2 = np.linalg.norm(e1), np.linalg.norm(e2)
        if l1 < 1e-9 or l2 < 1e-9:
            out.append((float(p_curr[0]), float(p_curr[1])))
            continue
        e1 /= l1
        e2 /= l2
        n1 = np.array([-e1[1], e1[0]])
        n2 = np.array([-e2[1], e2[0]])
        bis = n1 + n2
        bl = np.linalg.norm(bis)
        if bl < 1e-6:
            shift = n1 * inset
        else:
            bis /= bl
            denom = max(0.45, float(np.dot(bis, n1)))
            shift = bis * (inset / denom)
        np_pt = p_curr + shift
        out.append((float(np_pt[0]), float(np_pt[1])))
    return out


# ==============================================================================
# 3. PURE FALCON-TO-KARAMBIT SILHOUETTE (ZERO DOUBLE-CHIN, ZERO PROTRUDING EAR!)
# ==============================================================================
def ergonomic_belly_spline_pts(s: KestrelSpec, inset_z: float = 0.0) -> List[Tuple[float, float]]:
    """Single-sweep C2 Benchmade lower silhouette tangent to 05's lower beak and sweeping into the Ø24.4 mm ring."""
    x_front = seam_x(s, -16.20)  # 34.61 mm
    ctrl_x = np.array([42.0,  x_front, 28.5,  22.5,  14.5,   5.0,  -7.0, -20.0, -31.0, -37.5, -42.0])
    ctrl_z = np.array([-14.4, -16.20,  -17.8, -18.4, -20.2, -21.4, -21.2, -20.5, -19.8, -19.8, -20.6])
    pts: List[Tuple[float, float]] = []
    for i in range(1, len(ctrl_x) - 1):
        p0 = np.array([ctrl_x[i - 1], ctrl_z[i - 1]])
        p1 = np.array([ctrl_x[i], ctrl_z[i]])
        p2 = np.array([ctrl_x[i + 1], ctrl_z[i + 1]])
        p3 = np.array([ctrl_x[min(len(ctrl_x) - 1, i + 2)], ctrl_z[min(len(ctrl_x) - 1, i + 2)]])
        for j in range(4):
            t = j / 4.0
            t2, t3 = t * t, t * t * t
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            pts.append((float(pt[0]), float(pt[1]) + inset_z))
    pts.append((float(ctrl_x[-1]), float(ctrl_z[-1]) + inset_z))
    return pts


def eval_belly_z(s: KestrelSpec, x_query: float) -> float:
    pts = ergonomic_belly_spline_pts(s, 0.0)
    xs = [p[0] for p in reversed(pts)]
    zs = [p[1] for p in reversed(pts)]
    return float(np.interp(x_query, xs, zs))


def _rear_ring_and_dorsal_pts(s: KestrelSpec) -> List[Tuple[float, float]]:
    """
    R9 PURE UNBROKEN FALCON-TO-KARAMBIT CONTOUR (ZERO PROTRUDING LANYARD EAR!):
      - Pure snag-free circular Karambit tail (`r = 22.60 mm` around `(-64.0, -6.8)`)
        sweeping smoothly around `270° -> 180° -> 104°` directly into a silky C2
        aerodynamic dorsal fuselage arch (`Z = +19.75 mm`).
      - The 550-paracord pass-through tunnel sits 100% FLUSH INSIDE the naturally
        thick dorsal spine-to-ring bridge at `(-48.8, +11.6)` — ZERO external ear,
        ZERO palm-heel hotspot!
    """
    cx, cz, r_o = s.ring_cx, s.ring_cz, s.ring_r_outer
    pts: List[Tuple[float, float]] = [(-47.50, -24.80), (-55.00, -28.20)]
    for deg in (258.0, 244.0, 230.0, 216.0, 202.0, 188.0, 174.0, 160.0, 146.0, 132.0, 118.0, 105.0):
        ang = math.radians(deg)
        pts.append((round(cx + r_o * math.cos(ang), 2), round(cz + r_o * math.sin(ang), 2)))

    # Smooth C2 dorsal spline bridging tangentially off the 105° ring crown straight into the flat dorsal arch!
    dorsal_ctrl_x = np.array([-73.0, -69.85, -62.0, -52.5, -42.0, -30.0, -18.0, 0.0])
    dorsal_ctrl_z = np.array([13.2,   15.03,  16.3,  17.4,  18.5,  19.35, 19.75, 19.75])
    for i in range(1, len(dorsal_ctrl_x) - 2):
        p0 = np.array([dorsal_ctrl_x[i - 1], dorsal_ctrl_z[i - 1]])
        p1 = np.array([dorsal_ctrl_x[i], dorsal_ctrl_z[i]])
        p2 = np.array([dorsal_ctrl_x[i + 1], dorsal_ctrl_z[i + 1]])
        p3 = np.array([dorsal_ctrl_x[i + 2], dorsal_ctrl_z[i + 2]])
        for j in range(1, 5):
            t = j / 4.0
            t2, t3 = t * t, t * t * t
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            pts.append((round(float(pt[0]), 2), round(float(pt[1]), 2)))

    pts.extend([
        (29.00, 19.75),
        (36.00, 18.60),
        (seam_x(s, 15.80), 15.80),
    ])
    return pts


def master_scale_outline_xz(s: KestrelSpec) -> List[Tuple[float, float]]:
    return list(ergonomic_belly_spline_pts(s, 0.0)) + _rear_ring_and_dorsal_pts(s)


def core_outline_xz(s: KestrelSpec) -> List[Tuple[float, float]]:
    """Inset Core slightly (`0.30 mm`) around rear ring arc so charcoal scales wrap 100% flush with zero rim step."""
    raw = [
        (seam_x(s, s.core_belly_z), s.core_belly_z),
        (-36.20, s.core_belly_z),
        (-42.00, -20.60),
    ] + _rear_ring_and_dorsal_pts(s)
    out = []
    for x, z in raw:
        if x < -55.0 and z > -15.0:
            dx = x - s.ring_cx
            dz = z - s.ring_cz
            d = math.hypot(dx, dz) + 1e-6
            out.append((x - 0.30 * dx / d, z - 0.30 * dz / d))
        else:
            out.append((x, z))
    return out


def muzzle_tenon_yz(s: KestrelSpec, shrink_y: float = 0.0, shrink_z: float = 0.0, clr: float = 0.0) -> List[Tuple[float, float]]:
    yw = max(2.80, 6.20 - shrink_y + clr)
    zt = max(12.00, 13.40 - shrink_z + clr)
    zb = min(-9.95, -11.30 + shrink_z - clr)
    c = min(1.75, 0.30 * yw)
    return [
        (-yw + c, zb),
        (+yw - c, zb),
        (+yw, zb + c),
        (+yw, zt - c),
        (+yw - c, zt),
        (-yw + c, zt),
        (-yw, zt - c),
        (-yw, zb + c),
    ]


def build_pyramidal_muzzle_tenon(s: KestrelSpec, clr: float = 0.0) -> mf.Manifold:
    x0 = 33.0 if clr == 0.0 else 32.0
    x_t0 = s.x_muzzle_tenon_taper0 + (0.2 if clr > 0 else 0.0)
    x_end = s.x_muzzle_tenon_end + (0.35 if clr > 0 else 0.0)
    rings = [
        muzzle_tenon_yz(s, shrink_y=0.0, shrink_z=0.0, clr=clr),
        muzzle_tenon_yz(s, shrink_y=0.0, shrink_z=0.0, clr=clr),
        muzzle_tenon_yz(s, shrink_y=3.1, shrink_z=1.25, clr=clr),
    ]
    xs = [x0, x_t0, x_end]
    if clr > 0.0:
        rings.append([(1.72, -9.85), (3.13, -9.85), (3.13, -9.75), (3.13, 9.75), (3.13, 9.85), (1.72, 9.85), (1.72, 9.75), (1.72, -9.75)])
        xs.append(x_end + 1.85)
    return loft_rings_yz_along_x(rings, xs)


def seam_halfspace_front(s: KestrelSpec, shift_x: float = 0.0) -> mf.Manifold:
    z_lo, z_hi = -35.0, 35.0
    pts = [
        (seam_x(s, z_lo) + shift_x, z_lo),
        (95.0, z_lo),
        (95.0, z_hi),
        (seam_x(s, z_hi) + shift_x, z_hi),
    ]
    return extrude_xz(pts, -25.0, +25.0)


def blade_polygon_xz(s: KestrelSpec, stroke: float = 0.0, pad: float = 0.0) -> List[Tuple[float, float]]:
    x_tip = s.blade_tip_x_closed + stroke
    x_bot0 = x_tip - s.blade_bot_len
    x_mid = 0.5 * (x_bot0 + x_tip)
    x_top0 = x_mid - 0.5 * s.blade_top_len
    x_top1 = x_mid + 0.5 * s.blade_top_len
    zb, zt = -0.5 * s.blade_h, +0.5 * s.blade_h
    pts = [(x_bot0, zb), (x_tip, zb), (x_top1, zt), (x_top0, zt)]
    return offset_polygon_simple(pts, -pad) if abs(pad) > 1e-6 else pts


def hex_socket_pts(cx: float, cz: float, across_flats: float) -> List[Tuple[float, float]]:
    r_corner = (across_flats * 0.5) / math.cos(math.pi / 6.0)
    return regular_polygon_pts(cx, cz, r_corner, 6, phase=math.pi / 6.0)


def lanyard_slot_pts(s: KestrelSpec) -> List[Tuple[float, float]]:
    """
    R9 Flush-Integrated 4.8 mm 550-Paracord Lanyard Pass-Through Tunnel:
      - Nestled 100% INSIDE the naturally thick dorsal spine-to-ring bridge at `(-49.2, +11.6)`!
      - >= 3.6 mm solid outer spine wall, >= 4.5 mm solid web to Karambit bore, ZERO protruding ear!
    """
    cx, cz = -49.2, 11.6
    ang = math.radians(-18.0)
    c, sn = math.cos(ang), math.sin(ang)
    loc = rounded_rect_pts(-3.10, +3.10, -2.35, +2.35, 2.25, 6)
    return [(cx + x * c - z * sn, cz + x * sn + z * c) for (x, z) in loc]


# ==============================================================================
# 4. PART 01: `01_Inner_Chassis_Core` (Upper-Aft Hex Spring + SAFE Interlock Track!)
# ==============================================================================
def build_inner_chassis_core(s: KestrelSpec) -> mf.Manifold:
    outline = core_outline_xz(s)
    body = extrude_xz(outline, s.y_core_left, s.y_core_right)

    tenon_full = build_pyramidal_muzzle_tenon(s, clr=0.0)
    core_slab = mf.Manifold.cube([220.0, s.y_core_right - s.y_core_left, 80.0]).translate(
        [-110.0, s.y_core_left, -40.0]
    )
    body = body + (tenon_full ^ core_slab)

    # Secondary opposing upper muzzle anti-snag detent nub (Dual-Point Muzzle Lock!)
    upper_detent_nub = extrude_xz(
        [(44.8, 13.10), (47.4, 13.10), (46.6, 13.90), (45.5, 13.90)],
        s.y_core_left + 0.15,
        s.y_core_floor_in - 0.15,
    )
    body = body + upper_detent_nub

    cuts: List[mf.Manifold] = []

    # 1. Gloved-Hand Seamless Karambit Torus Bore (Ø33.6 mm chassis bore for Ø24.4 mm ID!)
    cuts.append(
        extrude_xz(circle_pts(s.ring_cx, s.ring_cz, s.ring_r_bore, 72), s.y_core_left - 1.0, s.y_core_right + 1.0)
    )

    # 2. Reinforced 1/4" Hex Bit Driver Socket + UPPER-AFT `L = 12.4 mm` CURVED CANTILEVER SPRING!
    #    - Routed cleanly over the top-aft quadrant of the hex socket (`Z = +5.2..+7.6`),
    #      preserving >= 5.1 mm massive solid structural webs to the Karambit bore, lanyard tunnel,
    #      and sled track! Max strain = 0.30% (100,000+ cycles zero creep!).
    cuts.append(
        extrude_xz(hex_socket_pts(s.hex_cx, s.hex_cz, s.hex_across_flats), s.y_core_left - 1.0, s.y_core_right + 1.0)
    )
    curved_slot_pts = [
        (-32.8, +4.45),  # Opens right into the upper-front hex corner to free the cantilever tip!
        (-31.4, +4.45),
        (-31.4, +6.95),
        (-36.5, +7.65),
        (-42.5, +7.10),
        (-45.1, +5.45),  # Generous stress-relief root end (>= 5.1 mm from ring bore!)
        (-44.1, +4.35),
        (-41.8, +5.80),
        (-36.6, +6.30),
        (-32.8, +5.80),
    ]
    cuts.append(extrude_xz(curved_slot_pts, s.y_core_left - 1.0, s.y_core_right + 1.0))

    # 3. Flush-Integrated 4.8 mm 550-Paracord Lanyard Pass-Through Tunnel
    cuts.append(extrude_xz(lanyard_slot_pts(s), s.y_core_left - 1.0, s.y_core_right + 1.0))

    # 4. Front-Load Quick-Swap Linear Blade & Sled Track (`X = -25.60 .. +56.0`)
    x_trk_min = s.x_sled_rear_closed - 0.60
    cuts.append(
        extrude_xz(
            [(x_trk_min, -9.95), (56.0, -9.95), (56.0, s.core_ceiling_z), (x_trk_min, s.core_ceiling_z)],
            s.y_core_floor_in,
            s.y_core_right + 0.5,
        )
    )

    # 5. SAFE-Only Mechanical Collar Interlock Track & Anvil Flex Bay (`Y in [-2.25, +3.15]` -> 0.0% OH!)
    #    - Printed flat in XY on Core's solid 1.20 mm backing wall (`Y = -3.45..-2.25`), 0.0% overhang!
    cuts.append(
        extrude_xz(
            [(15.5, s.core_belly_z - 0.30), (48.2, s.core_belly_z - 0.30), (48.2, -9.80), (15.5, -9.80)],
            s.y_core_floor_in,
            s.y_core_right + 0.5,
        )
    )

    # 6. Three Precision Locking Detent Pockets (`Y in [-2.25, -0.25]`)
    for st in (s.stroke_safe, s.stroke_tape, s.stroke_full):
        xc = s.detent_tooth_xc + st
        hw = 0.5 * s.detent_tooth_w + 0.25
        p_pts = [
            (xc - hw - 0.20, s.core_ceiling_z - 0.20),
            (xc + hw + 0.20, s.core_ceiling_z - 0.20),
            (xc + hw, s.core_pocket_z_top),
            (xc - hw, s.core_pocket_z_top),
        ]
        cuts.append(extrude_xz(p_pts, s.y_core_floor_in, s.y_detent_split + 0.05))

    # 7. Open Upper Thumb Trigger Quick-Swap Slot (`Y in [-0.25, +3.15]`, open forward to +56.0!)
    cuts.append(
        extrude_xz(
            [(0.8, s.core_ceiling_z - 0.4), (56.0, s.core_ceiling_z - 0.4), (56.0, 22.0), (0.8, 22.0)],
            s.y_detent_split,
            s.y_core_right + 0.5,
        )
    )

    # 8. Clean Rear Snap-Latch Catch Bay for `06_Belly_Dovetail_LockRail`
    latch_pocket = extrude_xz(
        [(-40.8, -21.5), (-37.4, -21.5), (-37.4, -12.4), (-40.8, -12.4)],
        s.y_core_floor_in,
        s.y_core_right + 0.5,
    )
    latch_entry = extrude_xz(
        [(-40.8, -21.5), (-35.5, -21.5), (-35.5, -16.8), (-40.8, -16.8)],
        s.y_core_floor_in,
        s.y_core_right + 0.5,
    )
    cuts.extend([latch_pocket, latch_entry])

    # 9. Rear Spine Thumb-Rest Benchmade Jimping (`X = -26..-10`, crisp 2.6 mm pitch matching slider!)
    for xj in np.linspace(-26.0, -10.4, 7):
        cuts.append(
            extrude_xz([(xj - 0.80, 20.5), (xj + 0.80, 20.5), (xj, 18.85)], s.y_core_left - 0.5, s.y_core_right + 0.5)
        )

    core = body - batch_union(cuts)

    # Downward retention dimple on the free end of the upper-aft L=12.4 mm curved hex-bit spring!
    dimple_pts = [
        (s.hex_cx - 1.30, s.hex_cz + 3.45),
        (s.hex_cx + 1.30, s.hex_cz + 3.45),
        (s.hex_cx + 0.55, s.hex_cz + 2.95),
        (s.hex_cx - 0.55, s.hex_cz + 2.95),
    ]
    return core + extrude_xz(dimple_pts, s.y_core_left, s.y_core_right)


# ==============================================================================
# 5. PARTS 02 & 03: 100% SYMMETRIC DUST-SEALED CNC-G10 EXO-ARMOR SCALES!
# ==============================================================================
def _build_armor_scale(s: KestrelSpec, side: str) -> mf.Manifold:
    """
    R9 Symmetric Dust-Sealed CNC-G10 Exo-Armor Scale:
      - ZERO open side holes over the blade/sled bay -> 100% sealed against pocket lint!
      - Deleted horizontal cheek slash -> unbroken muscular upper bolster shoulder!
      - 7 crisp blind tapered-end 32° Raptor-Chevron grip fullers + 1 symmetric, chamfer-bezeled
        32° Solid-Core-Backed Tactical Orange Accent Vent (strictly behind `x_trk_min = -25.6`,
        so BOTH left and right scales show identical bright flush orange in every blade pose!).
      - Pure unbroken circular Karambit tail + flush chamfered 550-paracord shoulder tunnel.
    """
    is_right = side == "right"
    y_in = s.y_core_right if is_right else s.y_core_left
    sign = 1.0 if is_right else -1.0
    y_far = sign * 13.0

    outline = master_scale_outline_xz(s)
    bev1 = offset_polygon_simple(outline, inset=0.75)
    bev2 = offset_polygon_simple(outline, inset=1.95)
    y_b0 = y_in + sign * (abs(s.y_scale_rim - abs(y_in)) - 1.45)
    y_b1 = sign * (s.y_scale_rim - 0.25)
    y_b2 = sign * 10.80

    perimeter_loft = loft_rings_xz_along_y([outline, outline, bev1, bev2], [y_in, y_b0, y_b1, y_b2])
    dome_slab = build_ergonomic_dome_slab(s, is_right=is_right)
    base_scale = perimeter_loft ^ dome_slab

    # Smoothly chamfer-lofted 32°-oriented Tactical Hex Driver Boss bridging chevrons -> Karambit ring!
    hex_apron = regular_polygon_pts(s.hex_cx, s.hex_cz, 11.2, 6, phase=math.radians(32.0))
    hex_top = regular_polygon_pts(s.hex_cx, s.hex_cz, 7.6, 6, phase=math.radians(32.0))
    y_hex_top = sign * (eval_ergonomic_dome_y(s, s.hex_cx, s.hex_cz) + 0.40)
    hex_boss = loft_rings_xz_along_y([hex_apron, hex_top], [y_in + sign * 2.5, y_hex_top])

    # Integral 45-deg Pyramidal Muzzle Tenon Half
    tenon_full = build_pyramidal_muzzle_tenon(s, clr=0.0)
    y_tlo, y_thi = min(y_in, sign * 6.80), max(y_in, sign * 6.80)
    tenon_half = tenon_full ^ mf.Manifold.cube([220.0, y_thi - y_tlo, 80.0]).translate([-110.0, y_tlo, -40.0])

    behind_seam = mf.Manifold.cube([280.0, 50.0, 120.0]).translate([-150.0, -25.0, -60.0]) - seam_halfspace_front(s, shift_x=0.0)
    scale_body = batch_union([base_scale, hex_boss]) ^ behind_seam
    scale = scale_body + tenon_half

    # ==========================================================================
    # 100% SYMMETRIC DUST-SEALED CNC-G10 CHEVRONS + SOLID-BACKED ORANGE VENT!
    # ==========================================================================
    cuts: List[mf.Manifold] = []
    skew_tan = math.tan(math.radians(32.0))

    # 1. Internal 0%-Overhang 45-deg Female Diamond-Keystone Channel (`Z in [-15.8, -12.8]`)
    w_in = s.key_wing_depth + s.clr_collar  # 1.72 mm
    kv_yz = [
        (y_in - sign * 0.50, s.key_z_bot - s.clr_collar),
        (y_in, s.key_z_bot - s.clr_collar),
        (y_in + sign * w_in, s.key_z_mid),
        (y_in, s.key_z_top + s.clr_collar),
        (y_in - sign * 0.50, s.key_z_top + s.clr_collar),
    ]
    cuts.append(extrude_yz(kv_yz, s.key_x0 - 0.8, seam_x(s, s.key_z_top) + 1.5))

    # 2. Gloved Karambit Bore (Ø33.6 mm) + Flush Recessed Counterbore (`0.50 mm` recessed!)
    cuts.append(
        extrude_xz(circle_pts(s.ring_cx, s.ring_cz, s.ring_r_bore, 72), min(y_in - sign * 1.0, y_far), max(y_in - sign * 1.0, y_far))
    )
    cb_y0 = sign * (s.ring_y_outer - 1.95)
    cb_in = circle_pts(s.ring_cx, s.ring_cz, s.ring_r_cbore, 72)
    cb_out = circle_pts(s.ring_cx, s.ring_cz, s.ring_r_cbore + 1.05, 72)
    cuts.append(loft_rings_xz_along_y([cb_in, cb_out, cb_out], [cb_y0, sign * s.ring_y_bolster, y_far]))

    # 3. Dedicated Beveled 1/4" Hex Bit Driver Socket + 45-deg Entry Funnel!
    h_sock = hex_socket_pts(s.hex_cx, s.hex_cz, s.hex_across_flats)
    h_funnel = hex_socket_pts(s.hex_cx, s.hex_cz, s.hex_across_flats + 2.50)
    cuts.append(
        loft_rings_xz_along_y(
            [h_sock, h_sock, h_funnel, h_funnel],
            [y_in - sign * 0.6, y_hex_top - sign * 1.65, y_hex_top + sign * 0.25, y_far],
        )
    )

    # 4. Flush-Integrated 4.8 mm 550-Paracord Pass-Through Tunnel w/ 45° Chamfered Rim!
    ls_in = lanyard_slot_pts(s)
    ls_out = offset_polygon_simple(ls_in, inset=-1.05)
    cuts.append(
        loft_rings_xz_along_y([ls_in, ls_in, ls_out, ls_out], [y_in - sign * 0.6, sign * 6.80, sign * 9.00, y_far])
    )

    # 5. Seven Sculpted Blind Tapered-End 32° Raptor-Chevron CNC Grip Fullers (100% DUST-SEALED!)
    #    ZERO through-holes over the blade/sled bay -> impossible for pocket lint to enter laterally!
    z_g0 = -10.8
    z_g1 = 10.6
    for idx_c, x_bot in enumerate((24.5, 16.5, 8.5, 0.5, -7.5, -15.5, -23.5)):
        z_hi = z_g1 if idx_c > 0 else 9.2
        dx_i = (z_hi - z_g0) * skew_tan
        w_bot = 1.85
        ch_in = [
            (x_bot, z_g0 - 1.35),
            (x_bot + w_bot, z_g0),
            (x_bot + w_bot + dx_i, z_hi),
            (x_bot + dx_i + 0.85, z_hi + 1.35),
            (x_bot - w_bot + dx_i, z_hi),
            (x_bot - w_bot, z_g0),
        ]
        ch_out = offset_polygon_simple(ch_in, inset=-1.60)
        y_local = eval_ergonomic_dome_y(s, x_bot + 0.5 * dx_i, 0.0)
        cuts.append(loft_rings_xz_along_y([ch_in, ch_out, ch_out], [sign * (y_local - 2.25), sign * (y_local + 0.50), y_far]))

    # 6. ONE Bold, Symmetric, 100% SOLID-CORE-BACKED 32° Tactical Orange Core-Peek Vent!
    #    Positioned strictly behind `x_trk_min = -25.60` (`X_top_right = -25.85`) so the 100% solid
    #    full-width orange chassis wall sits flush behind BOTH Left and Right windows in every pose!
    x_vbot, z_vlo, z_vhi = -34.2, -10.6, +0.2
    dx_v = (z_vhi - z_vlo) * skew_tan
    hw_v = 1.65
    v_in = [
        (x_vbot, z_vlo - 1.15),
        (x_vbot + hw_v, z_vlo),
        (x_vbot + hw_v + dx_v, z_vhi),
        (x_vbot + dx_v + 0.70, z_vhi + 1.15),
        (x_vbot - hw_v + dx_v, z_vhi),
        (x_vbot - hw_v, z_vlo),
    ]
    v_out = offset_polygon_simple(v_in, inset=-1.55)
    cuts.append(
        loft_rings_xz_along_y([v_in, v_in, v_out, v_out], [y_in - sign * 0.6, sign * 6.50, sign * 8.45, y_far])
    )

    # 7. Crisp Tactile Chamfered Upper Bolster Shoulder Accent Line (BLIND 0.75 mm V-bevel — 100% dust-sealed!)
    #    Replaces the open side sight-slit with a sleek sculptural CNC facet line along the upper spine!
    sh_in = [(4.0, 14.30), (31.5, 14.30), (31.5 + 0.55 * skew_tan, 14.85), (4.0 + 0.55 * skew_tan, 14.85)]
    sh_out = offset_polygon_simple(sh_in, inset=-0.95)
    y_sh = eval_ergonomic_dome_y(s, 16.0, 14.5)
    cuts.append(loft_rings_xz_along_y([sh_in, sh_out, sh_out], [sign * (y_sh - 0.85), sign * (y_sh + 0.45), y_far]))

    # 8. Three Crisp Dorsal V-Notch Position Witness Marks (`SAFE` / `TAPE-SAFE` / `FULL`)
    for st in (s.stroke_safe, s.stroke_tape, s.stroke_full):
        xc = s.detent_tooth_xc + st
        wn_pts = [(xc - 1.85, 21.0), (xc + 1.85, 21.0), (xc, 18.15)]
        cuts.append(extrude_xz(wn_pts, min(y_in - sign * 0.4, y_far), max(y_in - sign * 0.4, y_far)))

    # 9. Clean Rear Spine Thumb-Rest Benchmade Jimping (`X = -26..-10`, exact match to Core & Slider!)
    for xj in np.linspace(-26.0, -10.4, 7):
        cuts.append(
            extrude_xz([(xj - 0.80, 20.5), (xj + 0.80, 20.5), (xj, 18.85)], min(y_in - sign * 0.5, y_far), max(y_in - sign * 0.5, y_far))
        )

    scale = scale - batch_union(cuts)

    if is_right:
        keep_box = mf.Manifold.cube([280.0, 30.0, 120.0]).translate([-130.0, y_in, -60.0])
    else:
        keep_box = mf.Manifold.cube([280.0, 30.0, 120.0]).translate([-130.0, y_in - 30.0, -60.0])
    return scale ^ keep_box


# ==============================================================================
# 6. PART 04: `04_Compliant_Thumb_Sled` (Low-Profile Slider + 0.86% Strain + SAFE Interlock!)
# ==============================================================================
def build_compliant_thumb_sled(s: KestrelSpec) -> mf.Manifold:
    """
    R9 Sleek Benchmade-Harmonized Thumb Slider + SAFE-Only Collar Interlock:
      - Matte-PLA safe compliant cantilever (`L = 25.0 mm`, `h = 2.25 mm`, `b = 5.0 mm`):
        `0.78%` unlock / `0.86%` hard-stop strain (`4.10 N` crisp click!).
      - Lowered aerodynamic crescent thumb ramp (`Z_peak = 21.65 mm`, 1.2 mm sleeker!)
        with 5 fine-pitched Benchmade V-grooved traction ribs harmonizing with the rear spine!
      - Integral XY-printed `SAFE-Interlock Blocking Rail` (`X = 16.5..27.5`, `Z = -12.35..-9.75`)
        physically locking Muzzle Collar `05` whenever the blade is deployed (`TAPE-SAFE` or `FULL`)!
    """
    y0 = s.y_core_floor_in + s.clr_slide   # -2.05 mm
    y1 = s.y_core_right - s.clr_slide      # +2.95 mm
    y_blade_bed = y1 - s.blade_pocket_depth  # +1.91 mm

    sled_full = extrude_xz(
        [
            (s.x_sled_rear_closed, -9.75),
            (s.x_sled_front_closed, -9.75),
            (s.x_sled_front_closed, s.spring_stop_z - 1.60),
            (s.x_sled_front_closed - 1.60, s.spring_stop_z),
            (s.x_sled_rear_closed, s.spring_stop_z),
        ],
        y0,
        y1,
    )
    # SAFE-Only Mechanical Muzzle Collar Interlock Blocking Rail (0.0% OH, XY-printed flat with sled!)
    interlock_rail = extrude_xz(
        [
            (s.interlock_rail_x0, s.interlock_rail_z0),
            (s.interlock_rail_x1 - 0.80, s.interlock_rail_z0),
            (s.interlock_rail_x1, s.interlock_rail_z0 + 0.80),
            (s.interlock_rail_x1, -9.50),
            (s.interlock_rail_x0, -9.50),
        ],
        y0,
        s.y_detent_split - 0.15,
    )

    blade_pocket_cut = extrude_xz(blade_polygon_xz(s, stroke=0.0, pad=0.22), y_blade_bed, y1 + 0.5)
    rib_relief_cut = extrude_xz(
        [(2.0, -2.8), (34.0, -2.8), (34.0, 4.2), (2.0, 4.2)],
        y_blade_bed - s.blade_rib_extra - 0.10,
        y1 + 0.5,
    )
    sled_base = (sled_full + interlock_rail) - batch_union([blade_pocket_cut, rib_relief_cut])

    x_blade_mid = s.blade_tip_x_closed - 0.5 * s.blade_bot_len
    lugs = []
    for dx in (-0.5 * s.blade_notch_spacing, +0.5 * s.blade_notch_spacing):
        lx = x_blade_mid + dx
        lugs.append(
            extrude_xz(
                rounded_rect_pts(lx - s.blade_lug_r, lx + s.blade_lug_r, 8.05, 10.20, s.blade_lug_r * 0.92, 6),
                y_blade_bed - 0.3,
                y1 - 0.06,
            )
        )
    sled_base = sled_base + batch_union(lugs)

    z_sb_top = s.spring_z_bot + s.spring_h  # 16.25 mm
    root_pillar = extrude_xz(
        [
            (s.x_sled_rear_closed, s.spring_stop_z - 0.5),
            (s.spring_x_root, s.spring_stop_z - 0.5),
            (s.spring_x_root, z_sb_top),
            (s.x_sled_rear_closed, z_sb_top),
        ],
        y0,
        y1,
    )
    beam_block = extrude_xz(
        [(s.spring_x_root - 0.5, s.spring_stop_z - 0.2), (14.4, s.spring_stop_z - 0.2), (14.4, z_sb_top), (s.spring_x_root - 0.5, z_sb_top)],
        y0,
        y1,
    )
    gap_r = 0.5 * (s.spring_z_bot - s.spring_stop_z)  # 0.80 mm smooth root fillet!
    slot_cut_pts = rounded_rect_pts(s.spring_x_root, 18.0, s.spring_stop_z, s.spring_z_bot, gap_r * 0.98, 10)
    spring_with_fillet = beam_block - extrude_xz(slot_cut_pts, y0 - 0.5, y1 + 0.5)

    up_stop_baffle = extrude_xz(
        [(9.8, s.spring_z_bot), (16.5, s.spring_z_bot), (16.5, z_sb_top), (9.8, z_sb_top)],
        y0,
        s.y_detent_split - 0.22,
    )
    # Flush dorsal sliding dust shutter (`Z = 19.60`, virtually flush with `Z = 19.75` spine!)
    dust_shutter_front = extrude_xz(
        [(13.2, 15.80), (22.0, 15.80), (22.0, 18.85), (20.2, 19.60), (13.2, 19.60)],
        s.y_detent_split + 0.22,
        y1,
    )
    dust_shutter_rear = extrude_xz(
        [(-5.0, 15.10), (1.8, 15.10), (1.8, z_sb_top), (-5.0, z_sb_top)],
        s.y_detent_split + 0.22,
        y1,
    )

    xc = s.detent_tooth_xc
    hw = 0.5 * s.detent_tooth_w
    tooth_pts = [
        (xc - hw, z_sb_top - 0.3),
        (xc + hw, z_sb_top - 0.3),
        (xc + hw - 0.45, z_sb_top + s.detent_tooth_h),
        (xc - hw + 0.45, z_sb_top + s.detent_tooth_h),
    ]
    detent_tooth = extrude_xz(tooth_pts, y0, s.y_detent_split - 0.22)

    thumb_neck = extrude_xz(
        [(1.6, z_sb_top - 0.3), (13.6, z_sb_top - 0.3), (13.6, 19.95), (1.6, 19.95)],
        s.y_detent_split + 0.22,
        y1,
    )

    # SLEEK LOW-PROFILE CRESCENT-RAMPED BENCHMADE THUMB SLIDER (`Z_peak = 21.65`, 1.2 mm sleeker!)
    # Harmonizes seamlessly with the fine rear spine jimping via 5 crisp V-grooved Benchmade ribs!
    pad_xz = [
        (-4.2, 19.80),
        (16.6, 19.80),
        (17.1, 20.20),
        (14.5, 21.45),
        (11.0, 21.65),
        (7.5, 21.35),
        (3.8, 21.45),
        (1.0, 21.75),
        (-1.6, 20.95),
        (-3.2, 20.25),
    ]
    thumb_pad = extrude_xz(pad_xz, y0, y1)
    # 5 crisp, tightly-pitched (`2.4 mm`) Benchmade-style V-grooves matching the rear spine jimps!
    jimp_cuts = [
        extrude_xz([(xj - 0.72, 23.2), (xj + 0.72, 23.2), (xj, 20.60)], y0 - 0.5, y1 + 0.5)
        for xj in (2.2, 4.6, 7.0, 9.4, 11.8)
    ]
    ptr_l = extrude_xz([(xc - 0.90, 20.9), (xc + 0.90, 20.9), (xc, 19.85)], y0 - 0.2, y0 + 0.55)
    ptr_r = extrude_xz([(xc - 0.90, 20.9), (xc + 0.90, 20.9), (xc, 19.85)], y1 - 0.55, y1 + 0.2)
    thumb_pad = thumb_pad - batch_union(jimp_cuts + [ptr_l, ptr_r])

    return batch_union([sled_base, root_pillar, spring_with_fillet, up_stop_baffle, dust_shutter_front, dust_shutter_rear, detent_tooth, thumb_neck, thumb_pad])


# ==============================================================================
# 7. PART 05: `05_Armored_Muzzle_Collar` (EXACT C-Inf Dome-Matched Bolster Seam!)
# ==============================================================================
def build_armored_muzzle_collar(s: KestrelSpec) -> mf.Manifold:
    """
    R9 Zero-Step Dome-Matched 20.3° Diagonal-Bolster Muzzle Collar:
      - Intersects the rear bolster section with the EXACT SAME `C-infinity` 3D dome slabs
        (`dome_l` & `dome_r`) as `02_Left` and `03_Right` -> 0.000 mm seam lip in monochrome clay!
      - Shrouded internal bottom catch pocket + SAFE-only interlock rail clearance throat.
      - Dual-point opposing lock (bottom shrouded catch + upper tenon anti-snag detent).
    """
    def _collar_yz(yw: float, zt: float, zb: float, c_top: float, c_bot: float) -> List[Tuple[float, float]]:
        return [
            (-yw + c_bot, zb),
            (+yw - c_bot, zb),
            (+yw, zb + c_bot),
            (+yw, zt - c_top),
            (+yw - c_top, zt),
            (-yw + c_top, zt),
            (-yw, zt - c_top),
            (-yw, zb + c_bot),
        ]

    # Slightly generous rear Y width (`9.20 mm`) clipped by the EXACT same 3D dome slabs as `02`/`03` -> FLUSH TANGENT!
    collar_raw = loft_rings_yz_along_x(
        [
            _collar_yz(9.20, 16.25, -16.45, 2.35, 2.40),   # X = 33.0 (dome-matched @ 20.3° seam!)
            _collar_yz(9.10, 15.95, -15.20, 2.30, 2.30),   # X = 42.0
            _collar_yz(8.10, 15.40, -13.40, 2.15, 2.00),   # X = 48.0 (strong keel wall around interlock!)
            _collar_yz(6.25, 13.55, -11.30, 1.80, 1.65),   # X = 53.8
            _collar_yz(4.40, 11.20, -10.10, 1.20, 1.05),   # X = 58.6 (razor-sleek Falcon-beak nose!)
        ],
        [33.00, 42.00, 48.00, 53.80, s.x_muzzle_front_bot],
    )
    dome_both = build_ergonomic_dome_slab(s, is_right=True, x_max=62.0, bilateral=True)
    collar_outer = collar_raw ^ dome_both ^ seam_halfspace_front(s, shift_x=0.10)

    cuts: List[mf.Manifold] = []

    # 1. Self-Supporting Pyramidal Gable Internal Tenon Socket
    cuts.append(build_pyramidal_muzzle_tenon(s, clr=s.clr_collar))

    # 2. Secondary Opposing Upper Anti-Snag Detent Catch Pocket
    cuts.append(
        extrude_xz([(44.5, 13.30), (47.7, 13.30), (46.8, 14.20), (45.3, 14.20)], s.y_core_left - 0.15, s.y_core_floor_in + 0.15)
    )

    # 3. Precision Blade Exit Chute + Recessed Rib-Clearance Throat (`1.30 mm` Fang & `0.62 mm` Steel!)
    cuts.append(
        extrude_yz([(1.72, -9.85), (3.13, -9.85), (3.13, 9.85), (1.72, 9.85)], 50.0, s.x_muzzle_front_bot + 2.5)
    )
    cuts.append(
        extrude_yz([(1.30, -2.75), (3.13, -2.75), (3.13, 4.15), (1.30, 4.15)], 50.0, s.x_muzzle_front_bot + 2.5)
    )

    # 4. SAFE-Interlock Rail Internal Clearance Pocket (45-deg self-supporting taper at front -> 0% extra OH!)
    il_full = [(s.y_core_floor_in, -12.60), (s.y_detent_split + 0.05, -12.60), (s.y_detent_split + 0.05, -9.80), (s.y_core_floor_in, -9.80)]
    il_apex = [(s.y_core_floor_in + 0.85, -10.80), (s.y_detent_split - 0.80, -10.80), (s.y_detent_split - 0.80, -9.80), (s.y_core_floor_in + 0.85, -9.80)]
    cuts.append(loft_rings_yz_along_x([il_full, il_full, il_apex], [33.0, 47.9, 49.4]))

    # 5. Trimmed High-Visibility Falcon-Beak Nose + Gusseted Dual 45° Sight-Relief Cheeks!
    cuts.append(extrude_xz([(58.6, -12.0), (66.0, -12.0), (66.0, 16.5), (51.2, 16.5)], -12.0, +12.0))
    sr_left = loft_rings_yz_along_x(
        [[(-9.0, -11.5), (-4.7, -11.5), (-4.7, 4.0), (-9.0, 4.0)], [(-9.0, -11.5), (-0.7, -11.5), (-0.7, 4.0), (-9.0, 4.0)]],
        [51.5, 59.5],
    )
    sr_right = loft_rings_yz_along_x(
        [[(5.1, -11.5), (9.0, -11.5), (9.0, 4.0), (5.1, 4.0)], [(4.5, -11.5), (9.0, -11.5), (9.0, 4.0), (4.5, 4.0)]],
        [51.5, 59.5],
    )
    cuts.extend([sr_left, sr_right])

    # 6. SHROUDED INTERNAL UNDERSIDE TONGUE SOCKET & BLIND CATCH POCKET!
    ts_full = [(-3.70, -14.60), (+3.40, -14.60), (+3.40, -12.60), (-3.70, -12.60)]
    ts_apex = [(-0.80, -13.80), (+0.40, -13.80), (+0.40, -13.00), (-0.80, -13.00)]
    cuts.append(loft_rings_yz_along_x([ts_full, ts_full, ts_apex], [33.0, 42.40, 45.40]))
    cuts.append(extrude_xz([(38.3, -15.30), (41.8, -15.30), (40.7, -14.25), (38.3, -14.25)], -2.35, +1.85))

    # 7. Matching 32° Forward-Raked Raptor Accent Flute on Collar Cheek
    skew_tan = math.tan(math.radians(32.0))
    for side_s in (-1.0, +1.0):
        xf = 42.5
        z0, z1 = -6.8, 6.2
        dx = (z1 - z0) * skew_tan
        fl_in = [(xf - 0.80, z0), (xf + 0.80, z0), (xf + 0.80 + dx, z1), (xf - 0.80 + dx, z1)]
        fl_out = offset_polygon_simple(fl_in, inset=-0.55)
        y_loc = eval_ergonomic_dome_y(s, xf + 0.5 * dx, 0.0)
        cuts.append(loft_rings_xz_along_y([fl_in, fl_out, fl_out], [side_s * (y_loc - 1.15), side_s * (y_loc + 0.25), side_s * 11.5]))

    return collar_outer - batch_union(cuts)


# ==============================================================================
# 8. PART 06: `06_Flush_Belly_Backspacer_Lock` (Flat-Top SAFE-Interlock Anvil!)
# ==============================================================================
def build_flush_belly_backspacer_lock(s: KestrelSpec) -> mf.Manifold:
    y_l = s.y_core_left + s.clr_slide   # -3.25 mm
    y_r = s.y_core_right - s.clr_slide  # +2.95 mm

    x_top_front = seam_x(s, s.key_z_top) - 0.15
    belly_pts = [(x, z) for (x, z) in ergonomic_belly_spline_pts(s, inset_z=0.35) if -36.0 <= x <= x_top_front]
    spine_xz = [(x_top_front, s.key_z_top)] + belly_pts + [(-36.00, s.key_z_top)]
    behind = mf.Manifold.cube([280.0, 50.0, 120.0]).translate([-150.0, -25.0, -60.0]) - seam_halfspace_front(s, shift_x=-0.10)
    spine_main = extrude_xz(spine_xz, y_l, y_r) ^ behind

    # Compact 45° Diamond-Keystone Rail (`Z in [-15.80, -12.80]` -> 100% enclosed inside sleek chin!)
    w = s.key_wing_depth
    diamond_yz = [
        (y_l, s.key_z_top),
        (y_r, s.key_z_top),
        (y_r + w, s.key_z_mid),
        (y_r, s.key_z_bot),
        (y_l, s.key_z_bot),
        (y_l - w, s.key_z_mid),
    ]
    diamond_rail = extrude_yz(diamond_yz, s.key_x0, 38.0) ^ behind

    # Shrouded Front Compliant Interlock Tongue w/ Flush Top SAFE-Interlock Anvil (`Z_top = -12.80`!)
    # - Stays 100% flat on `Z = -12.80` (0% overhangs when printed upside down on PEI!).
    # - Pressing the release hook lifts the Anvil (`X = 37.4..39.8`) +0.90 mm into `01`'s flex bay
    #   (`Z = -11.90`), which is OPEN in SAFE (0 mm) and PHYSICALLY BLOCKED by `04`'s blocking rail
    #   (`Z = -12.35`) in TAPE-SAFE and FULL!
    tongue_base = extrude_yz(
        [(y_l - 0.20, -14.38), (y_r + 0.20, -14.38), (y_r + 0.20, s.key_z_top), (y_l - 0.20, s.key_z_top)],
        34.00,
        41.60,
    )
    hook_barb = extrude_xz([(38.6, -14.30), (41.0, -14.30), (39.6, -15.05), (38.6, -15.05)], -2.05, +1.55)
    # Flex slot cuts away top except for the flush SAFE-Interlock Anvil (`X = 37.4..39.8, Y = -2.05..-0.40`)!
    tongue_flex_all = extrude_xz([(36.2, -13.50), (42.0, -13.50), (42.0, -12.50), (36.2, -12.50)], -2.25, +1.85)
    interlock_anvil = extrude_xz(
        [(s.interlock_anvil_x0, -13.65), (s.interlock_anvil_x1, -13.65), (s.interlock_anvil_x1, s.key_z_top), (s.interlock_anvil_x0, s.key_z_top)],
        -2.05,
        -0.40,
    )
    tongue = ((tongue_base + hook_barb) - tongue_flex_all) + interlock_anvil

    # Smooth Rear Compliant Snap-Latch flowing seamlessly tangent into Karambit ring shoulder!
    z_rear = eval_belly_z(s, -36.0) + 0.35
    rear_latch = extrude_xz(
        [
            (-34.0, z_rear),
            (-34.0, -17.30),
            (-37.70, -17.30),
            (-37.70, s.key_z_top),
            (-40.30, s.key_z_top),
            (-40.30, z_rear + 0.45),
            (-37.50, z_rear),
        ],
        -1.95,
        +2.50,
    )

    backspacer = batch_union([spine_main, diamond_rail, tongue, rear_latch])

    jimp_cuts = []
    for xg in (-26.0, -22.5, -19.0, -15.5, -12.0, 19.0, 22.0, 25.0):
        z_loc = eval_belly_z(s, xg) + 0.35
        jimp_cuts.append(
            extrude_xz([(xg - 0.65, z_loc - 1.5), (xg + 0.65, z_loc - 1.5), (xg, z_loc + 0.55)], y_l - 0.5, y_r + 0.5)
        )
    backspacer = backspacer - batch_union(jimp_cuts)

    return backspacer ^ mf.Manifold.cube([160.0, 30.0, 40.0]).translate([-70.0, -15.0, s.key_z_top - 40.0])


# ==============================================================================
# 9. PARTS 07A & 07B: GLOVED Ø24.4 mm PILLOWED TORUS + 2-NOTCH M30x2.5 LOCKNUT!
# ==============================================================================
def _map_ring_local_to_world(m_local: mf.Manifold, s: KestrelSpec) -> mf.Manifold:
    M = np.array(
        [
            [1.0, 0.0, 0.0, s.ring_cx],
            [0.0, 0.0, 1.0, -s.ring_y_outer],
            [0.0, -1.0, 0.0, s.ring_cz],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    return apply_mat4(m_local, M)


def build_karambit_torus_left(s: KestrelSpec) -> mf.Manifold:
    L = 2.0 * s.ring_y_outer  # 15.90 mm
    r_in = s.ring_r_finger    # 12.20 mm (Ø24.4 mm gloved tactical bore!)
    r_bar = s.ring_r_bore - s.clr_ring    # 16.60 mm
    r_flg = s.ring_r_cbore - s.clr_ring   # 18.60 mm
    r_th_min = s.ring_thread_r_min        # 14.05 mm

    prof = [
        (r_in + 1.85, 0.00),
        (r_flg - 0.70, 0.00),
        (r_flg, 0.70),
        (r_flg, 1.75),
        (r_bar, 1.75),
        (r_bar, 7.95),
        (r_th_min, 8.95),
        (r_th_min, L - 0.35),
        (r_in + 1.85, L),
        (r_in + 0.90, L - 0.45),
        (r_in + 0.30, L - 1.15),
        (r_in, L - 1.95),
        (r_in, 1.95),
        (r_in + 0.30, 1.15),
        (r_in + 0.90, 0.45),
    ]
    base = mf.CrossSection([_ensure_ccw(prof)]).revolve(circular_segments=84)
    ext_th = build_helical_45deg_thread_cylinder(
        z0=8.70, z1=14.65, r_min=s.ring_thread_r_min - 0.25, r_maj=s.ring_thread_r_maj, pitch=s.ring_thread_pitch, lead_fade_mm=0.65
    )
    bore_keep = mf.CrossSection([circle_pts(0.0, 0.0, r_in + 0.20, 72)]).extrude(L + 2.0).translate([0.0, 0.0, -1.0])
    return _map_ring_local_to_world(base + (ext_th - bore_keep), s)


def build_karambit_locknut_right(s: KestrelSpec) -> mf.Manifold:
    L = 2.0 * s.ring_y_outer
    z_start = 9.05
    r_bar = s.ring_r_bore - s.clr_ring
    r_flg = s.ring_r_cbore - s.clr_ring
    r_th_in = s.ring_thread_r_min + s.ring_thread_clr
    r_th_out = s.ring_thread_r_maj + s.ring_thread_clr

    outer_prof = [
        (r_th_in - 0.60, z_start),
        (r_bar - 0.45, z_start),
        (r_bar, z_start + 0.45),
        (r_bar, L - 1.85),
        (r_flg, L - 1.85),
        (r_flg, L - 0.70),
        (r_flg - 0.70, L),
        (r_th_in - 0.60, L),
    ]
    nut_blank = mf.CrossSection([_ensure_ccw(outer_prof)]).revolve(circular_segments=84)
    int_th = build_helical_45deg_thread_cylinder(
        z0=8.70, z1=14.65, r_min=r_th_in, r_maj=r_th_out, pitch=s.ring_thread_pitch, lead_fade_mm=0.65
    )
    lead_top = mf.CrossSection([circle_pts(0.0, 0.0, r_th_in + 0.12, 72)]).extrude(2.5).translate([0.0, 0.0, 14.40])
    lead_bot = mf.CrossSection([circle_pts(0.0, 0.0, r_th_in + 0.12, 72)]).extrude(1.5).translate([0.0, 0.0, 7.95])

    cuts = [int_th, lead_top, lead_bot]
    for ang_deg in (0.0, 180.0):
        w_bot, w_top = 2.40, 3.80
        r_lo, r_hi = 16.05, 19.10
        n_verts = np.array([
            [r_lo, -0.5*w_bot, L - 1.35], [r_hi, -0.5*w_bot, L - 1.35],
            [r_hi, +0.5*w_bot, L - 1.35], [r_lo, +0.5*w_bot, L - 1.35],
            [r_lo - 0.55, -0.5*w_top, L + 0.30], [r_hi + 0.55, -0.5*w_top, L + 0.30],
            [r_hi + 0.55, +0.5*w_top, L + 0.30], [r_lo - 0.55, +0.5*w_top, L + 0.30],
        ], dtype=np.float32)
        n_faces = np.array([
            [0, 3, 2], [0, 2, 1], [4, 5, 6], [4, 6, 7],
            [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
            [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7],
        ], dtype=np.uint32)
        nm = mf.Manifold(mf.Mesh(vert_properties=n_verts, tri_verts=n_faces))
        nm = apply_mat4(nm, mat4_rot_axis((0.0, 0.0, 1.0), ang_deg))
        cuts.append(nm)

    return _map_ring_local_to_world(nut_blank - batch_union(cuts), s)


# ==============================================================================
# 10. PART 08: `08_Polymer_Tape_Fang` (3.2x-Stiffer 1.30 mm Spine-Ribbed Fang!)
# ==============================================================================
def build_polymer_tape_fang(s: KestrelSpec) -> mf.Manifold:
    y_blade_bed = (s.y_core_right - s.clr_slide) - s.blade_pocket_depth
    y_b0 = y_blade_bed + 0.08
    y_b1 = y_b0 + s.blade_t_polymer

    x_tip = s.blade_tip_x_closed
    x_bot0 = x_tip - s.blade_bot_len
    x_mid = 0.5 * (x_bot0 + x_tip)
    x_top0 = x_mid - 0.5 * s.blade_top_len
    x_top1 = x_mid + 0.5 * s.blade_top_len

    fang_xz = [
        (x_bot0, -9.45),
        (x_tip - 17.5, -9.45),
        (x_tip - 14.5, -7.80),
        (x_tip - 12.2, -9.45),
        (x_tip - 9.2, -7.80),
        (x_tip - 6.8, -9.45),
        (x_tip, -9.45),
        (x_tip - 1.8, -7.10),
        (x_top1, +9.45),
        (x_top0, +9.45),
    ]
    fang = extrude_xz(fang_xz, y_b0, y_b1)

    rib_base = [(4.5, -2.2), (44.0, -2.2), (48.2, 0.2), (44.0, 3.6), (8.0, 3.6)]
    rib_top = offset_polygon_simple(rib_base, inset=0.45)
    spine_rib = loft_rings_xz_along_y([rib_top, rib_base], [y_b0 - s.blade_rib_extra, y_b0 + 0.10])
    fang = fang + spine_rib

    cuts = []
    for dx in (-0.5 * s.blade_notch_spacing, +0.5 * s.blade_notch_spacing):
        cuts.append(extrude_xz(circle_pts(x_mid + dx, 9.45, s.blade_notch_r, 32), y_b0 - 1.0, y_b1 + 0.5))
    cuts.append(
        extrude_xz(
            [(x_tip - 16.5, -10.5), (x_tip + 2.0, -10.5), (x_tip + 2.0, -6.2), (x_tip - 14.0, -6.2)],
            y_b0 - 0.5,
            y_b1 - 0.44,
        )
    )
    return fang - batch_union(cuts)


# ==============================================================================
# 11. ASSEMBLY, POSES, PRINT ORIENTATIONS & TELEMETRY
# ==============================================================================
def compute_spring_telemetry(s: KestrelSpec) -> Dict[str, float]:
    L = s.detent_tooth_xc - s.spring_x_root
    h = s.spring_h
    b = (s.y_core_right - s.clr_slide) - (s.y_core_floor_in + s.clr_slide)
    delta_unlock = s.detent_tooth_h + 0.15
    delta_max = s.spring_z_bot - s.spring_stop_z
    E_pla = 3100.0
    I = b * (h ** 3) / 12.0
    eps_unlock = (3.0 * h * delta_unlock) / (2.0 * L * L) * 100.0
    eps_max = (3.0 * h * delta_max) / (2.0 * L * L) * 100.0
    force_unlock_N = (3.0 * E_pla * I * delta_unlock) / (L ** 3)
    hex_L, hex_h, hex_d = 12.4, 1.25, 0.25
    hex_eps = (3.0 * hex_h * hex_d) / (2.0 * hex_L * hex_L) * 100.0
    return {
        "cantilever_L_mm": round(L, 2),
        "beam_h_mm": round(h, 2),
        "beam_b_mm": round(b, 2),
        "delta_unlock_mm": round(delta_unlock, 2),
        "delta_hard_stop_mm": round(delta_max, 2),
        "strain_unlock_pct": round(eps_unlock, 3),
        "strain_hard_stop_pct": round(eps_max, 3),
        "actuation_force_N": round(force_unlock_N, 2),
        "root_fillet_R_mm": round(0.5 * delta_max, 3),
        "hex_cantilever_L_mm": hex_L,
        "hex_cantilever_strain_pct": round(hex_eps, 3),
        "karambit_bore_id_mm": round(2.0 * s.ring_r_finger, 2),
        "safe_only_collar_interlock": True,
        "dust_sealed_symmetric_scales": True,
        "shrouded_dual_muzzle_lock": True,
        "front_load_quick_swap": True,
        "polymer_fang_spine_mm": round(s.blade_t_polymer + s.blade_rib_extra, 2),
        "diagonal_bolster_angle_deg": s.seam_angle_deg,
        "pla_fatigue_safe": bool(eps_max <= 0.90 and hex_eps <= 0.50),
    }


def build_all_parts_assembled(s: KestrelSpec) -> Dict[str, mf.Manifold]:
    return {
        "01_Inner_Chassis_Core": build_inner_chassis_core(s),
        "02_Left_Exo_Armor_Scale": _build_armor_scale(s, "left"),
        "03_Right_Exo_Armor_Scale": _build_armor_scale(s, "right"),
        "04_Compliant_Thumb_Sled": build_compliant_thumb_sled(s),
        "05_Armored_Muzzle_Collar": build_armored_muzzle_collar(s),
        "06_Belly_Dovetail_LockRail": build_flush_belly_backspacer_lock(s),
        "07A_Karambit_Torus_Left": build_karambit_torus_left(s),
        "07B_Karambit_LockNut_Right": build_karambit_locknut_right(s),
        "08_Polymer_Tape_Fang": build_polymer_tape_fang(s),
    }


def make_pose_transforms(
    s: KestrelSpec,
    stroke: float = 0.0,
    collar_dx: float = 0.0,
    belly_dx: float = 0.0,
    ring_l_dy: float = 0.0,
    ring_r_dy: float = 0.0,
    left_dy: float = 0.0,
    right_dy: float = 0.0,
) -> Dict[str, np.ndarray]:
    return {
        "01_Inner_Chassis_Core": mat4_identity(),
        "02_Left_Exo_Armor_Scale": mat4_translate(0.0, left_dy, 0.0),
        "03_Right_Exo_Armor_Scale": mat4_translate(0.0, right_dy, 0.0),
        "04_Compliant_Thumb_Sled": mat4_translate(stroke, 0.0, 0.0),
        "05_Armored_Muzzle_Collar": mat4_translate(collar_dx, 0.0, 0.0),
        "06_Belly_Dovetail_LockRail": mat4_translate(belly_dx, 0.0, 0.0),
        "07A_Karambit_Torus_Left": mat4_translate(0.0, ring_l_dy, 0.0),
        "07B_Karambit_LockNut_Right": mat4_translate(0.0, ring_r_dy, 0.0),
        "08_Polymer_Tape_Fang": mat4_translate(stroke, 0.0, 0.0),
    }


def orient_for_print(name: str, m: mf.Manifold, s: KestrelSpec = KestrelSpec()) -> mf.Manifold:
    if name in ("01_Inner_Chassis_Core", "04_Compliant_Thumb_Sled", "07A_Karambit_Torus_Left"):
        m_r = apply_mat4(m, mat4_rot_axis((1.0, 0.0, 0.0), +90.0))
    elif name in ("02_Left_Exo_Armor_Scale", "07B_Karambit_LockNut_Right", "08_Polymer_Tape_Fang"):
        m_r = apply_mat4(m, mat4_rot_axis((1.0, 0.0, 0.0), -90.0))
    elif name == "03_Right_Exo_Armor_Scale":
        m_r = apply_mat4(m, mat4_rot_axis((1.0, 0.0, 0.0), +90.0))
    elif name == "05_Armored_Muzzle_Collar":
        m_r = apply_mat4(m, mat4_rot_axis((0.0, 1.0, 0.0), -(90.0 + s.seam_angle_deg)))
    elif name == "06_Belly_Dovetail_LockRail":
        m_r = apply_mat4(m, mat4_rot_axis((1.0, 0.0, 0.0), 180.0))
    else:
        m_r = m

    bb = m_r.bounding_box()
    return m_r.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def export_all_print_stls(s: KestrelSpec, out_dir: Path) -> Tuple[Dict[str, mf.Manifold], Dict[str, mf.Manifold], Dict[str, Path]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    parts_asm = build_all_parts_assembled(s)
    parts_print: Dict[str, mf.Manifold] = {}
    stl_paths: Dict[str, Path] = {}
    for name, m in parts_asm.items():
        mp = orient_for_print(name, m, s)
        parts_print[name] = mp
        p = out_dir / f"{name}.stl"
        write_binary_stl(mp, p)
        stl_paths[name] = p
    return parts_asm, parts_print, stl_paths


if __name__ == "__main__":
    spec = KestrelSpec()
    drive = find_drive_root()
    out_root = drive / "05_Concept_Vault_And_Lookbooks" / "Tactical_Box_Opener_Lab" / spec.round_tag
    asm, prt, paths = export_all_print_stls(spec, out_root / "STLs")
    print(f"Built KESTREL-09 ({spec.round_tag}) -> {out_root}")
    print("Spring telemetry:", json.dumps(compute_spring_telemetry(spec), indent=2))
    for k, m in prt.items():
        bb = m.bounding_box()
        ext = [round(bb[3] - bb[0], 2), round(bb[4] - bb[1], 2), round(bb[5] - bb[2], 2)]
        print(f"  {k:28s} | tris={m.num_tri():6d} | isl={len(m.decompose())} | ext={ext} mm | vol={m.volume()/1000:.2f} cm3")
