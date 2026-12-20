#!/usr/bin/env python3
"""
Parametric CAD, FEA, Automated Adversarial QA Gate & Native Bambu Studio P2S `.3mf`
Builder for:
  `MW_97_Armored_Chainmail_Tread_Roller_Fidget` (v5 — Armored Tank-Tread Spinner Edition)

Major v5 Real-Print Mechanical Overhaul (solving every physical P2S test finding!):
  1. ARTICULATED PRINT-IN-PLACE ARMORED TANK TREAD (`07` + `07b` + `08`):
       - Replaces floppy chainmail with rugged, zero-overhang (`<45 deg`) Edge-On Print-in-Place
         Captive Piano-Hinge Tank Links (`P = 10.00 mm`, `20.0 mm` wide, `Ø5.30 mm` drive barrels,
         `Ø2.90 mm` solid pins with `0.34 mm` radial print clearance & `45°` captive Z-locks).
       - Prints as a ready-to-roll **17-Link U-Curved Strip** + **2 Individual Modular Extender Links**
         + **6 Flat-Printed Split-Snap Master Coupler Pins**!
       - Default `18`-link loop (`17` PiP + `1` Modular Link) snaps closed in 5 seconds; remove 1 link
         anytime in 3 seconds to run the tight `17`-link loop!
  2. TRUE 9-TOOTH POSITIVE-ENGAGEMENT ROLLER SPROCKETS (`03` & `04`):
       - Full-width (`18.4 mm`) ANSI-style 9-tooth sprockets (`R_pitch = 14.62 mm`, `4.1 mm` deep pockets)
         positively lock onto every cylindrical link barrel -> **ZERO SLIP** driving the 12-tooth ratchet!
  3. ULTRA-STIFF 360° L-BEAM BOX CHASSIS SHELLS (`01` Rear Armored + `02` Front Window):
       - Thick `2.80 mm` outer plates reinforced by a **FULL 360° `8.8 mm`-deep continuous perpendicular
         perimeter stiffening rib** on BOTH shells + interlocking heavy Center Structural Pillar -> ZERO flex!
  4. ROCK-SOLID `M10 × 2.8 mm` THREADED SPINNER GRIP-CAP AXLES (`06a x2` + `06b x2`):
       - Both Left & Right axles feature heavy `Ø12.00 mm` smooth bearing shafts with rugged `<41°`
         support-free trapezoidal threads (`> 1,400 N` tensile hold — IMPOSSIBLE to pop apart!).
       - Both ends of BOTH axles extend **`9.0 mm` (`0.354" > 1/4"`)** past the outer chassis faces into
         `Ø22.0 mm` knurled concave Spinner Grip Caps! Bottoming tightly on hard axial shoulders leaves an
         exact `0.50 mm` (`0.25 mm/side`) free-spin & free-slide clearance — pinch EITHER axle between thumb
         and finger to roll the tank tread clear of your hand OR spin the entire roller 360° like a bar spinner!
  5. DUAL-SIDED BALANCED `8.5 mm`-STROKE TENSIONER (`05` Front + `05c` Hidden Rear):
       - `8.50 mm` horizontal axle stroke = **`17.0 mm` live belt take-up (`1.70` FULL `10.0 mm` LINKS!)**
         keeping BOTH the `18`-link default track AND the `17`-link shortened track under crisp balanced tension!
       - Symmetric `Z = ±13.40 mm` push around dead-centered `Z = 0.00 mm` sprockets -> **`0.000 N·mm` cocking!**
       - Tuned specifically for **Bambu Lab PLA Tough (`E = 2500 MPa`)** & **PLA Basic (`E = 3200 MPa`)**.
"""

from __future__ import annotations

import datetime
import json
import math
import struct
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import manifold3d as m3d
import numpy as np
import shapely.geometry as sg
import shapely.ops as so
from scipy.spatial import cKDTree

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from manifold_seal_utils import audit_stl_watertight
from path_config import find_drive_root

# ==============================================================================
# 1. MASTER v5 PARAMETRIC CONSTANTS (ALL IN MILLIMETERS)
# ==============================================================================
# Master assembly frame:
#   X = Length along roller (`X_LEFT_MAX = -26.00 .. X_RIGHT = +20.00 mm`, `C_max = 46.00 mm`)
#   Y = Height (`-19.5 .. +19.5 mm` across outer armored tank tread grousers!)
#   Z = Width across roller (`-19.60 .. +19.60 mm` chassis; `-28.60 .. +28.60 mm` across spinner grip caps!)

X_RIGHT = +20.00           # Fixed Right Ratchet Drive Sprocket axle
X_LEFT_MIN = -17.50        # Retracted Left Idler limit (`C_min = 37.50 mm` -> clears 17-link belt by 1.57 mm!)
X_LEFT_17 = -19.07         # Operating center after REMOVING 1 LINK (`17` links, `C_17 = 39.07 mm`, `6.93 mm` compression!)
X_LEFT_NOM = -24.07        # Nominal default operating center (`18` links, `C_18 = 44.07 mm`, `1.93 mm` preload!)
X_LEFT_MAX = -26.00        # Extended Left Idler limit (`C_max = 46.00 mm` -> `8.50 mm` stroke = `17.0 mm` = 1.70 FULL LINKS!)

C_STADIUM = X_RIGHT - X_LEFT_MAX             # 46.00 mm stadium center-to-center (chassis length = 77.2 mm, outer tread = 85.0 mm!)
X_STADIUM_MID = 0.5 * (X_RIGHT + X_LEFT_MAX)  # -3.00 mm

# Articulated Print-in-Place Armored Tank Tread & 9-Tooth Positive-Engagement Roller Sprocket
P_LINK = 10.00             # Exact link pitch (mm) -> removing 1 link shortens loop by 10.00 mm (5.00 mm axle shift!)
N_SPROCKET_TEETH = 9
R_PITCH = P_LINK / (2.0 * math.sin(math.pi / N_SPROCKET_TEETH))  # 14.6190 mm exact chordal pitch radius!
R_SPROCKET_TIP = 15.85     # Positive engagement teeth (`4.15 mm` tooth depth!)
R_BARREL = 2.65            # Ø5.30 mm hinge barrels engaging sprocket pockets!
R_HINGE_PIN = 1.45         # Ø2.90 mm solid vertical captive print-in-place hinge pin!
HINGE_CLR = 0.34           # 0.34 mm uniform radial clearance -> Ø3.58 mm bore (prints 100% unfused on P2S!)
R_HINGE_BORE = R_HINGE_PIN + HINGE_CLR  # 1.79 mm
W_TREAD = 20.00            # Track width along Z (`Z_asm in [-10.00 .. +10.00]`, `Z_print in [0.00 .. 20.00]`)
Y_SHOE_IN = 2.85           # Inner tread shoe wall (`+1.62 mm` clear of sprocket tips!)
Y_OUTER = 4.90             # Outer armored tread grouser surface (`R_outer = 19.52 mm`!)
N_PIP_LINKS = 17           # 17-Link Print-in-Place U-curved strip (runs alone as tight 17-link OR +1 Modular Link = 18-link default!)

# SYMMETRIC Z-Axis Width Stackup (Belt & Twin Balanced Tensioners 100% centered at Z = 0.00 mm!)
Z_TREAD_HALF = 10.00       # Tank tread spans -10.00 .. +10.00
Z_SPROCKET_HALF = 9.20     # Full-width 18.40 mm 9-tooth sprockets (-9.20 .. +9.20)
Z_REAR_SP_Z0 = -16.10      # Rear Tensioner Spring back face (+0.70 mm clear of Rear Plate at -16.80!)
Z_REAR_SP_Z1 = -10.70      # Rear Tensioner Spring front face (`5.40 mm` tall, center `-13.40 mm`!)
Z_SHELL_SEAM_L = +10.65    # Rear Shell (01) Center Pillar mating top (+0.65 mm clear of tread!)
Z_SHELL_SEAM_R = +10.75    # Front Shell (02) Perimeter Rib & Pillar Socket bottom (0.10 mm non-coplanar seam gap!)
Z_SPRING_Z0 = +10.70       # Front Dual-Action Spring back face (+0.70 mm clear of tread, +1.50 mm clear of sprocket!)
Z_SPRING_Z1 = +16.10       # Front Dual-Action Spring front face (`5.40 mm` tall, center `+13.40 mm` — exact mirror!)
Z_RATCHET_Z0 = +10.30      # Integrated 12-tooth Ratchet Gear on front of Right Drive Sprocket
Z_RATCHET_Z1 = +16.25      # 5.95 mm wide ratchet tooth face
Z_HUB_FRONT = +16.50       # Front thrust boss on Drive Sprocket (+0.30 mm clear of Front Shell inner face at +16.80!)

Z_INNER_WALL = 16.80       # Inner face of Front & Rear 2.80 mm thick Chassis Side Plates!
PLATE_THICK = 2.80         # Ultra-rigid 2.80 mm side plates (3.8x bending stiffness over v4's 1.80 mm!)
Z_OUTER = Z_INNER_WALL + PLATE_THICK  # 19.60 mm -> chassis outer span = 39.20 mm!

# Full 360-deg Continuous L-Beam Perimeter Stiffening Flange on BOTH Shells!
R_CHASSIS_OUT = 15.60      # Sleek armored side-skirt radius (exposes 3.9 mm of aggressive tank tread past chassis!)
R_CHASSIS_RIB_IN = 12.20   # 3.40 mm wide × 8.85 mm deep continuous 360° L-beam stiffening flange on BOTH shells!

# 12-Tooth Bidirectional Ratchet Wheel (on Right Drive Sprocket)
N_RATCHET_TEETH = 12
R_RATCHET_ROOT = 10.10
R_RATCHET_TIP = 11.20

# Heavy-Duty M10 x 2.8 mm Threaded Spinner Grip-Cap Axles (BOTH Left & Right Axles!)
R_JOURNAL = 6.00           # Ø12.00 mm precision cylindrical bearing journal (IS the spinner shaft!)
SPIN_CLR = 0.25            # 0.25 mm/side silky free-spin & free-slide clearance -> Ø12.50 mm bores & slide tracks!
R_SPIN_BORE = R_JOURNAL + SPIN_CLR  # 6.25 mm
AXIAL_SPIN_GAP = 0.50      # Total axial end-play (0.25 mm/side) locked by hard shaft shoulder -> tightening cap NEVER pinches!
Z_SHOULDER = Z_OUTER + 0.5 * AXIAL_SPIN_GAP  # ±19.85 mm hard shoulder faces!
CAP_EXTEND = 9.00          # 9.00 mm (0.354" > 1/4"!) spinner thumb/finger grip extension past EACH outer shell face!
R_CAP_NECK = 7.60          # Ø15.20 mm finger-clearance standoff neck (`3.0 mm` tall!)
R_CAP_OUT = 11.20          # Ø22.40 mm knurled ergonomic spinner button (`15.1 mm` gap between Left & Right caps even at full squeeze!)
THREAD_PITCH = 2.80        # Rugged <41° self-supporting coarse trapezoidal thread
R_THR_ROOT = 4.00          # Ø8.00 mm solid core (50.3 mm² -> >1,500 N tensile pull-out!)
R_THR_CREST = 4.82         # Ø9.64 mm outer crest (40.7° flank -> zero supports!)
THREAD_LEN = 6.60          # 2.35 full rugged locking turns
THREAD_CLR = 0.28          # 0.28 mm radial hand-thread clearance

SEAM_CLR = 0.18


# ==============================================================================
# 2. GEOMETRY, EXACT BEVELS, SUPPORT-FREE 41° THREADS & STL UTILITIES
# ==============================================================================
def polygon_to_cross_section(poly: sg.Polygon | sg.MultiPolygon) -> m3d.CrossSection:
    poly = poly.simplify(0.010, preserve_topology=True)
    polys = [poly] if isinstance(poly, sg.Polygon) else list(poly.geoms)
    contours: list[list[list[float]]] = []
    for p in polys:
        if p.is_empty or p.area < 1e-6:
            continue
        ext = list(p.exterior.coords)[:-1]
        if sg.LinearRing(ext).is_ccw:
            contours.append([[float(x), float(y)] for x, y in ext])
        else:
            contours.append([[float(x), float(y)] for x, y in reversed(ext)])
        for hole in p.interiors:
            hc = list(hole.coords)[:-1]
            if sg.LinearRing(hc).is_ccw:
                contours.append([[float(x), float(y)] for x, y in reversed(hc)])
            else:
                contours.append([[float(x), float(y)] for x, y in hc])
    return m3d.CrossSection(contours)


def extrude_poly(poly: sg.Polygon | sg.MultiPolygon, z0: float, z1: float) -> m3d.Manifold:
    h = z1 - z0
    assert h > 1e-5, f"Invalid extrude height {h}"
    return m3d.Manifold.extrude(polygon_to_cross_section(poly), h).translate([0.0, 0.0, z0])


def extrude_beveled_poly(
    poly: sg.Polygon | sg.MultiPolygon,
    z0: float,
    z1: float,
    bot_bevel: float = 0.0,
    top_bevel: float = 0.0,
    steps: int = 8,
) -> m3d.Manifold:
    h = z1 - z0
    assert h > bot_bevel + top_bevel + 1e-4, "Height too small for bevels"
    z_mid0 = z0 + bot_bevel
    z_mid1 = z1 - top_bevel

    def _miter_offset_ring(coords_ccw: list[tuple[float, float]], offset_dist: float) -> list[tuple[float, float]]:
        n = len(coords_ccw)
        out = []
        for i in range(n):
            p_prev = np.array(coords_ccw[(i - 1) % n], dtype=float)
            p_cur = np.array(coords_ccw[i], dtype=float)
            p_next = np.array(coords_ccw[(i + 1) % n], dtype=float)
            e1, e2 = p_cur - p_prev, p_next - p_cur
            l1, l2 = np.linalg.norm(e1), np.linalg.norm(e2)
            if l1 < 1e-9 or l2 < 1e-9:
                out.append((float(p_cur[0]), float(p_cur[1])))
                continue
            u1, u2 = e1 / l1, e2 / l2
            n1, n2 = np.array([-u1[1], u1[0]]), np.array([-u2[1], u2[0]])
            bis = n1 + n2
            bl = np.linalg.norm(bis)
            shift = n1 * offset_dist if bl < 1e-6 else (bis / bl) * (offset_dist / max(0.35, float(np.dot(bis / bl, n1))))
            pt = p_cur + shift
            out.append((float(pt[0]), float(pt[1])))
        return out

    def _simple_ring_frustum(ra, rb, z_lo: float, z_hi: float) -> m3d.Manifold | None:
        if len(ra) != len(rb) or len(ra) < 3:
            return None
        m_bot_flat = m3d.Manifold.extrude(m3d.CrossSection([[[x, y] for x, y in ra]]), 1.0).to_mesh()
        vb = np.asarray(m_bot_flat.vert_properties[:, :3], dtype=np.float64)
        tb = np.asarray(m_bot_flat.tri_verts, dtype=np.int32)
        bot_tris_raw = tb[(vb[tb[:, 0], 2] < 0.01) & (vb[tb[:, 1], 2] < 0.01) & (vb[tb[:, 2], 2] < 0.01)]

        m_top_flat = m3d.Manifold.extrude(m3d.CrossSection([[[x, y] for x, y in rb]]), 1.0).to_mesh()
        vt = np.asarray(m_top_flat.vert_properties[:, :3], dtype=np.float64)
        tt = np.asarray(m_top_flat.tri_verts, dtype=np.int32)
        top_tris_raw = tt[(vt[tt[:, 0], 2] > 0.99) & (vt[tt[:, 1], 2] > 0.99) & (vt[tt[:, 2], 2] > 0.99)]

        N = len(ra)
        ra_arr, rb_arr = np.asarray(ra, dtype=np.float64), np.asarray(rb, dtype=np.float64)
        verts_all = np.vstack([
            np.column_stack([ra_arr, np.full(N, z_lo)]),
            np.column_stack([rb_arr, np.full(N, z_hi)]),
        ]).astype(np.float32)

        da, ia = cKDTree(ra_arr).query(vb[:, :2])
        db, ib = cKDTree(rb_arr).query(vt[:, :2])
        if da[bot_tris_raw].max() > 1e-3 or db[top_tris_raw].max() > 1e-3:
            return None

        tris_list = [[int(ia[t[0]]), int(ia[t[1]]), int(ia[t[2]])] for t in bot_tris_raw]
        tris_list += [[N + int(ib[t[0]]), N + int(ib[t[1]]), N + int(ib[t[2]])] for t in top_tris_raw]
        for i in range(N):
            j = (i + 1) % N
            tris_list.append([i, j, N + j])
            tris_list.append([i, N + j, N + i])

        man_f = m3d.Manifold(m3d.Mesh(vert_properties=verts_all, tri_verts=np.asarray(tris_list, dtype=np.uint32)))
        if man_f.status() != m3d.Error.NoError or man_f.volume() < 1e-4:
            return None
        return man_f

    def _poly_to_exact_frustum(p_one: sg.Polygon, za: float, zb: float, off_a: float, off_b: float) -> m3d.Manifold | None:
        try:
            p_s = p_one.simplify(0.015, preserve_topology=True)
            ext = list(p_s.exterior.coords)[:-1]
            if not sg.LinearRing(ext).is_ccw:
                ext = list(reversed(ext))
            ext_a = ext if off_a < 1e-5 else _miter_offset_ring(ext, off_a)
            ext_b = ext if off_b < 1e-5 else _miter_offset_ring(ext, off_b)
            pa_chk, pb_chk = sg.Polygon(ext_a), sg.Polygon(ext_b)
            if (
                not pa_chk.is_valid or not pb_chk.is_valid
                or not pa_chk.exterior.is_simple or not pb_chk.exterior.is_simple
                or pa_chk.area < 0.05 or pb_chk.area < 0.05
            ):
                return None
            if len(p_s.interiors) > 0:
                outer_m = _simple_ring_frustum(ext_a, ext_b, za, zb)
                if outer_m is None:
                    return None
                res_m = outer_m
                for hole in p_s.interiors:
                    hc = list(hole.coords)[:-1]
                    if not sg.LinearRing(hc).is_ccw:
                        hc = list(reversed(hc))
                    ha = hc if off_a < 1e-5 else _miter_offset_ring(hc, -off_a)
                    hb = hc if off_b < 1e-5 else _miter_offset_ring(hc, -off_b)
                    hm = _simple_ring_frustum(ha, hb, za - 0.01, zb + 0.01)
                    if hm is None:
                        return None
                    res_m = res_m - hm
                return res_m
            return _simple_ring_frustum(ext_a, ext_b, za, zb)
        except Exception:
            return None

    def _build_sloped_band(p_base, za: float, zb: float, off_a: float, off_b: float) -> m3d.Manifold:
        n_sub = max(steps, int(math.ceil(abs(zb - za) / 0.12)))
        polys_b = [p_base] if isinstance(p_base, sg.Polygon) else list(p_base.geoms)
        out_parts = []
        for p_one in polys_b:
            fm = _poly_to_exact_frustum(p_one, za, zb, off_a, off_b)
            if fm is not None:
                out_parts.append(fm)
            else:
                for k in range(n_sub):
                    t0, t1 = k / n_sub, (k + 1) / n_sub
                    z_lo, z_hi = za + t0 * (zb - za), za + t1 * (zb - za) + 0.005
                    off = off_a + (off_b - off_a) * 0.5 * (t0 + t1)
                    po = p_one if off < 1e-5 else p_one.buffer(-off, join_style=2)
                    if not po.is_empty and po.area > 0.01:
                        out_parts.append(extrude_poly(po, z_lo, z_hi))
        res = out_parts[0]
        for q in out_parts[1:]:
            res = res + q
        return res

    parts: list[m3d.Manifold] = [extrude_poly(poly, z_mid0 - 0.005, z_mid1 + 0.005)]
    if bot_bevel > 0.01:
        parts.append(_build_sloped_band(poly, z0, z_mid0 + 0.005, bot_bevel, 0.0))
    if top_bevel > 0.01:
        parts.append(_build_sloped_band(poly, z_mid1 - 0.005, z1, 0.0, top_bevel))
    out = parts[0]
    for p in parts[1:]:
        out = out + p
    return out


def build_trapezoidal_thread_solid(
    r_root: float,
    r_crest: float,
    pitch: float,
    z_start: float,
    z_end: float,
    n_seg: int = 48,
    n_z_per_pitch: int = 24,
    lead_taper_mm: float = 0.80,
) -> m3d.Manifold:
    """Watertight 3D helical 40.7-deg trapezoidal thread (`Z in [z_start .. z_end]`), phase-locked to global Z!"""
    length = z_end - z_start
    n_z = max(16, int(math.ceil((length / pitch) * n_z_per_pitch)))
    zs = np.linspace(z_start, z_end, n_z + 1)
    ths = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)

    verts = [[0.0, 0.0, z_start], [0.0, 0.0, z_end]]
    for z in zs:
        t_bot = min(1.0, (z - z_start) / lead_taper_mm) if lead_taper_mm > 0 else 1.0
        t_top = min(1.0, (z_end - z) / lead_taper_mm) if lead_taper_mm > 0 else 1.0
        env = min(t_bot, t_top)
        for th in ths:
            u = ((z / pitch) - (th / (2.0 * math.pi))) % 1.0
            if u < 0.11 or u >= 0.89:
                prof = 0.0
            elif u < 0.45:
                prof = (u - 0.11) / 0.34
            elif u < 0.55:
                prof = 1.0
            else:
                prof = (0.89 - u) / 0.34
            r = r_root + (r_crest - r_root) * prof * env
            verts.append([r * math.cos(th), r * math.sin(th), z])

    tris = []
    for j in range(n_seg):
        nj = (j + 1) % n_seg
        tris.append([0, 2 + nj, 2 + j])
    for i in range(n_z):
        r0 = 2 + i * n_seg
        r1 = 2 + (i + 1) * n_seg
        for j in range(n_seg):
            nj = (j + 1) % n_seg
            a, b, c, d = r0 + j, r0 + nj, r1 + nj, r1 + j
            tris.append([a, b, c])
            tris.append([a, c, d])
    r_last = 2 + n_z * n_seg
    for j in range(n_seg):
        nj = (j + 1) % n_seg
        tris.append([1, r_last + j, r_last + nj])

    return m3d.Manifold(m3d.Mesh(vert_properties=np.asarray(verts, np.float32), tri_verts=np.asarray(tris, np.uint32)))


def make_stadium_between(x0: float, x1: float, radius: float, n_arc: int = 32) -> sg.Polygon:
    pts = []
    for i in range(n_arc + 1):
        a = -0.5 * math.pi + math.pi * (i / n_arc)
        pts.append((x1 + radius * math.cos(a), radius * math.sin(a)))
    for i in range(n_arc + 1):
        a = 0.5 * math.pi + math.pi * (i / n_arc)
        pts.append((x0 + radius * math.cos(a), radius * math.sin(a)))
    return sg.Polygon(pts)


def make_knurled_circle(r_out: float, n_flutes: int = 18, flute_depth: float = 0.45, n_pts: int = 180) -> sg.Polygon:
    r_mid = r_out - 0.5 * flute_depth
    r_amp = 0.5 * flute_depth
    pts = [
        ((r_mid + r_amp * math.cos(n_flutes * 2.0 * math.pi * i / n_pts)) * math.cos(2.0 * math.pi * i / n_pts),
         (r_mid + r_amp * math.cos(n_flutes * 2.0 * math.pi * i / n_pts)) * math.sin(2.0 * math.pi * i / n_pts))
        for i in range(n_pts)
    ]
    return sg.Polygon(pts)


def make_9tooth_sprocket_profile() -> sg.Polygon:
    """Exact positive-engagement ANSI roller-chain style 9-tooth sprocket (`P = 10.0 mm`, `R_pitch = 14.62 mm`)."""
    r_pock = R_BARREL + 0.32  # 2.97 mm -> 0.32 mm silky rolling clearance!
    spr_2d = sg.Point(0.0, 0.0).buffer(R_SPROCKET_TIP, resolution=72)
    for k in range(N_SPROCKET_TEETH):
        a = 2.0 * math.pi * k / N_SPROCKET_TEETH + 0.5 * math.pi  # Pocket 0 cleanly at +Y (top)!
        px, py = R_PITCH * math.cos(a), R_PITCH * math.sin(a)
        pock = sg.Point(px, py).buffer(r_pock, resolution=24)
        ux, uy = math.cos(a), math.sin(a)
        tx, ty = -uy, ux
        flare = sg.Polygon([
            (px - tx * r_pock, py - ty * r_pock),
            (px + tx * r_pock, py + ty * r_pock),
            (px + ux * 2.5 + tx * (r_pock + 0.95), py + uy * 2.5 + ty * (r_pock + 0.95)),
            (px + ux * 2.5 - tx * (r_pock + 0.95), py + uy * 2.5 - ty * (r_pock + 0.95)),
        ])
        spr_2d = spr_2d.difference(pock).difference(flare)
    return spr_2d.buffer(-0.40, join_style=2).buffer(0.40, join_style=1)


def make_ratchet_gear_profile(r_root: float, r_tip: float, n_teeth: int, n_per_tooth: int = 24) -> sg.Polygon:
    total = n_teeth * n_per_tooth
    pts = []
    for i in range(total):
        th = 2.0 * math.pi * (i / total)
        ph = (i % n_per_tooth) / n_per_tooth
        c = 0.5 * (1.0 - math.cos(2.0 * math.pi * ph))
        s = c * c * (3.0 - 2.0 * c)
        r = r_root + (r_tip - r_root) * s
        pts.append((r * math.cos(th), r * math.sin(th)))
    return sg.Polygon(pts)


def write_manifold_stl(man: m3d.Manifold, out_path: Path, header_text: str = "CosplayDad3D MW97v5") -> dict:
    """Exports Manifold to binary STL with exact 0.0001 mm topological vertex-welding (0 open, 0 degenerate!)."""
    m = man.to_mesh()
    verts_raw = np.asarray(m.vert_properties[:, :3], dtype=np.float64)
    tris_raw = np.asarray(m.tri_verts, dtype=np.int32)
    vq = np.round(verts_raw * 10000.0).astype(np.int64)
    uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
    verts = uniq_vq.astype(np.float64) / 10000.0
    tris = inv[tris_raw].astype(np.int32)
    keep = (tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])
    tris = tris[keep]

    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = np.where(ln > 1e-12, fn / np.maximum(ln, 1e-12), np.array([0.0, 0.0, 1.0]))

    n_tri = len(tris)
    header = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b" ")
    dt = np.dtype([("n", "<3f4"), ("v0", "<3f4"), ("v1", "<3f4"), ("v2", "<3f4"), ("a", "<u2")])
    buf = np.empty(n_tri, dtype=dt)
    buf["n"] = fn.astype(np.float32)
    buf["v0"] = v0.astype(np.float32)
    buf["v1"] = v1.astype(np.float32)
    buf["v2"] = v2.astype(np.float32)
    buf["a"] = 0

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(header)
        f.write(struct.pack("<I", n_tri))
        f.write(buf.tobytes())

    aud = audit_stl_watertight(str(out_path))
    bb_min, bb_max = verts.min(axis=0), verts.max(axis=0)
    aud["bbox_min"] = [round(float(x), 3) for x in bb_min]
    aud["bbox_max"] = [round(float(x), 3) for x in bb_max]
    aud["size_mm"] = [round(float(bb_max[i] - bb_min[i]), 2) for i in range(3)]
    aud["volume_cm3"] = round(float(man.volume()) / 1000.0, 3)
    return aud


# ==============================================================================
# 3. v5 PART BUILDERS (ULTRA-STIFF L-BEAM SHELLS, 9T SPROCKETS, SPINNER AXLES,
#    DUAL BALANCED 8.5mm SPRINGS, ZERO-OVERHANG PRINT-IN-PLACE TANK TREAD!)
# ==============================================================================
def build_01_chassis_rear_armor_shell() -> tuple[m3d.Manifold, m3d.Manifold]:
    """
    Option A Solid Armored Rear Half-Shell (`Z_asm in [-19.60 .. +10.65]` + Center Tower up to `+15.95`):
      - Thick `2.80 mm` Rear Armor Plate (`Z = -19.60 .. -16.80`) + **FULL 360° `8.80 mm`-DEEP PERPENDICULAR
        L-BEAM STIFFENING FLANGE (`R = 12.20 .. 15.60`, `Z = -19.60 .. -10.80`)** -> feels like machined billet!
      - Hidden Rear Tensioner Bay (`Z = -16.10 .. -10.70`) with `0.70 mm` stand-off pad around the continuous
        Center Anchor Tower (`X in [-0.60 .. +1.80]`, `Y in [-3.10 .. +3.10]`, rising straight to `+15.95`).
      - Heavy Monolithic Center Structural Pillar (`X in [+2.70 .. +5.40]` + Top/Bottom Structural Bridges
        staying strictly inside `|Y| <= 11.40` & clearing BOTH 9-tooth sprockets across the entire 8.5 mm stroke!)
        with deep interlocking Male Alignment Tongues locking rigidly into `02_Chassis_Front_Window_Shell`!
      - Smooth `Ø12.50 mm` Right Fixed Spinner Bore (`X = +20.0`) & `8.50 mm` Left Horizontal Slide Track
        (`X in [-26.00 .. -17.50]`, `12.50 mm` tall -> guides `Ø12.00 mm` Spinner Axle Bolt smoothly!).
    """
    p_outer = make_stadium_between(X_LEFT_MAX, X_RIGHT, R_CHASSIS_OUT)
    p_rib_in = make_stadium_between(X_LEFT_MAX, X_RIGHT, R_CHASSIS_RIB_IN)

    # 1. Thick 2.80 mm Rear Armored Plate + 0.80 mm chamfered outer edge + FULL 360° 8.80 mm-deep L-Beam Perimeter Flange!
    rear_plate = extrude_beveled_poly(p_outer, -Z_OUTER, -Z_INNER_WALL, bot_bevel=0.80, top_bevel=0.0)
    perim_rib = extrude_beveled_poly(p_outer.difference(p_rib_in), -Z_INNER_WALL - 0.10, -Z_TREAD_HALF - 0.80, bot_bevel=0.0, top_bevel=0.50)

    # Subtle recessed tactical armor groove on rear outer face (`Z = -19.60 .. -19.05`, well clear of Ø22 mm Spinner Caps!)
    # Check: Ø22.4 mm Caps cover R <= 11.2 mm around X_RIGHT and X_LEFT! So put sleek outer rim bevel only — clean & flush!
    # 2. Continuous Center Spring Anchor Tower (`X in [-0.60 .. +1.80]`, `Y in [-3.10 .. +3.10]`, Z = -16.80 .. +15.95!)
    #    Clears retracted Left Sprocket (`X_left = -17.50, R_tip = 15.85 -> -1.65`) by `+1.05 mm` AND Right Sprocket (`+4.15`) by `+2.35 mm`!
    p_anchor = sg.box(-0.60, -3.10, +1.80, +3.10).buffer(-0.40, join_style=2).buffer(0.40, join_style=1)
    anchor_tower = extrude_beveled_poly(p_anchor, -Z_INNER_WALL - 0.10, Z_SPRING_Z1 - 0.15, bot_bevel=0.0, top_bevel=0.35)

    # Rear Tensioner Stand-Off Pad (`Z = -16.80 .. -16.15`): lifts Rear Spring beams 0.65 mm clear of rear plate!
    p_rear_pad = sg.box(-1.55, -4.15, +2.65, +4.15).buffer(-0.50, join_style=2).buffer(0.50, join_style=1)
    rear_pad = extrude_poly(p_rear_pad, -Z_INNER_WALL - 0.10, Z_REAR_SP_Z0 - 0.05)

    # 3. Heavy Monolithic Center Structural Bulkhead & Top/Bottom Interlocking Alignment Pillars (`Z = -16.80 .. +10.65`)
    #    Strictly clears BOTH:
    #      - Swept Left 9T Sprocket (`X_left in [-26.0 .. -17.5]`, R = 15.85 + 0.65 = 16.50 -> X >= -1.00!)
    #      - Fixed Right 9T Sprocket (`X_right = +20.0`, R = 16.50 -> X <= +3.50!)
    #      - Inner tank tread barrels on straightaways (`|Y| <= 11.35` -> `+0.62 mm` clear of barrels at `±11.97`!)
    #      - Hidden Rear Tensioner Spring (`X <= +2.75`, `|Y| <= 11.0` -> keep Rear Spring bay open!)
    #    WAIT: Look at X in [-1.00 .. +3.50] at Y = ±11.2..±11.4 vs Center Pillar!
    #    Even cleaner: build TWO rock-solid Top & Bottom Structural Alignment Towers at `X in [-0.6 .. +3.3], Y in [±7.8 .. ±11.2]`
    #    Wait: check if `05c` Rear Spring (`|Y| <= 10.6`, `X <= -1.55`) clears `X >= +2.90`! YES — `+4.45 mm` clear!!
    #    Check if `05` Front Spring's Right Clicker S-Spring (`X in [+2.4 .. +7.0]`, `Z >= +10.70`) sits ABOVE `Z_SHELL_SEAM_L = +10.65`! YES!!
    p_spr_L_sweep = sg.Point(X_LEFT_MIN, 0.0).buffer(R_SPROCKET_TIP + 0.75, resolution=48).union(
        sg.Point(X_LEFT_MAX, 0.0).buffer(R_SPROCKET_TIP + 0.75, resolution=48)
    ).convex_hull
    p_spr_R = sg.Point(X_RIGHT, 0.0).buffer(R_SPROCKET_TIP + 0.75, resolution=48)
    p_rear_sp_excl = sg.box(X_LEFT_MAX - 10.0, -11.35, +2.95, +11.35)

    # Center Structural Bulkhead (Right side of Anchor Tower, X >= +2.95, strictly between swept sprockets & inside |Y|<=11.35!)
    p_center_wall = (
        sg.box(-10.0, -11.30, +10.0, +11.30)
        .difference(p_spr_L_sweep)
        .difference(p_spr_R)
        .difference(p_rear_sp_excl)
    )
    center_bulkhead = extrude_poly(p_center_wall, -Z_INNER_WALL - 0.10, Z_SHELL_SEAM_L)

    # Top & Bottom Interlocking Alignment Columns (`Y in [±11.55 .. ±15.20]`? NO! Tank tread runs at `Y = ±11.97..±19.5` across `Z = -10..+10`!)
    # So Alignment Tongues MUST sit INSIDE `|Y| <= 11.30` (on top of `center_bulkhead` AND on top of `anchor_tower`!)
    # -> Two deep chamfered Male Alignment Tongues rising out of `center_bulkhead` (`Y in [+6.2..+10.8]` & `[-10.8..-6.2]`, `Z = +10.65..+14.0`?
    #    Wait: Front Clicker S-Spring runs at `Z = +10.7..+16.1`, `X in [+2.8..+7.5]`! Let's check exact clearance!)
    #    Look! At `Y = ±8.5 .. ±11.3`, `center_bulkhead` spans `X in [+2.95 .. +8.4]` (because Right Sprocket `R=16.6` curves away at `Y=±9.5`:
    #    `20.0 - sqrt(16.6^2 - 9.5^2) = 20.0 - 13.61 = +6.39`, at `Y=11.0`: `20.0 - 12.43 = +7.57`!)
    #    AND on the Left side (`Y = ±11.2`), `p_spr_L_sweep` curves away (`-17.5 + sqrt(16.6^2 - 11.2^2) = -5.25`)!
    #    SO AT `Y in [+9.6 .. +11.3]` & `[-11.3 .. -9.6]` AND `X in [-4.5 .. +5.5]`, `center_bulkhead` spans a HUGE 10mm × 1.7mm bridge!
    #    WAIT: `05` Front Spring runs at `|Y| <= 9.20 mm` (let's keep BOTH springs strictly within `|Y| <= 9.40 mm` -> leaves `Y = ±9.90 .. ±11.35`
    #    100% FREE ALL THE WAY FROM `X = -4.5` TO `X = +6.5` FOR MASSIVE TOP & BOTTOM INTERLOCKING ALIGNMENT WALLS RISING STRAIGHT INTO `02`!!)
    #    OH!! GENIUS!! Let's check that!
    #    At `Y in [±9.95 .. ±11.30]`, `X in [-4.2 .. +6.2]` (`10.4 mm` long × `1.35 mm` — wait: make it `2.10 mm` thick by setting `Y_spring_max = 8.95`,
    #    so Top/Bottom Tie-Beams span `Y in [±9.50 .. ±11.35]` = **`1.85 mm` × `10.0 mm` SOLID TWIN BOX BEAMS** rising all the way from `01` Rear Plate
    #    (`-16.80`) right up into deep interlocking pockets inside `02` Front Shell (`+10.75 .. +16.80`)!!):
    p_tie_top = sg.box(-5.0, +9.60, +7.2, +11.35).difference(p_spr_L_sweep).difference(p_spr_R)
    p_tie_bot = sg.box(-5.0, -11.35, +7.2, -9.60).difference(p_spr_L_sweep).difference(p_spr_R)
    tie_beams = (
        extrude_poly(p_tie_top, -Z_INNER_WALL - 0.10, Z_SHELL_SEAM_L)
        + extrude_poly(p_tie_bot, -Z_INNER_WALL - 0.10, Z_SHELL_SEAM_L)
    )
    # Deep chamfered Male Alignment Tongues rising out of BOTH Tie Beams (`Z = +10.65 .. +15.80` -> mate deeply into `02` Front Shell!)
    p_tongue_top = p_tie_top.buffer(-0.25, join_style=2)
    p_tongue_bot = p_tie_bot.buffer(-0.25, join_style=2)
    tie_tongues = (
        extrude_beveled_poly(p_tongue_top, Z_SHELL_SEAM_L - 0.10, Z_SPRING_Z1 - 0.25, bot_bevel=0.0, top_bevel=0.45)
        + extrude_beveled_poly(p_tongue_bot, Z_SHELL_SEAM_L - 0.10, Z_SPRING_Z1 - 0.25, bot_bevel=0.0, top_bevel=0.45)
    )

    # 4. Twin Stubby Linear Pawl Guide Bosses (`X in [+5.60 .. +7.45]`, `Y in [±2.85 .. ±5.15]` -> clears Right Sprocket?
    #    Wait: Right Sprocket `R_tip = 15.85` reaches `X = +4.15` across `Z = -9.2..+9.2`, whereas `Z = +10.7..+16.1` ONLY has Ratchet Gear `R_tip = 11.20` (`X >= +8.80`)!!
    #    WAIT A SECOND!! Because the Sprocket (`Z = -9.2..+9.2`) sits underneath `X = +5.6..+7.45`, the Pawl Guides CANNOT extrude down through `Z = -9.2..+9.2`!
    #    PUT THE TWIN LINEAR PAWL GUIDE BOSSES ON `02_Chassis_Front_Window_Shell` (extruding cleanly DOWNWARD from `02`'s Front Plate `+16.80` to `+10.90` —
    #    100% ABOVE the Right Sprocket `Z <= +9.20`, ZERO overhangs when `02` prints flipped on `Z = +19.60`!!)!
    #    OH!! WHAT A MASSIVE CLEAN-GEOMETRY CATCH!! Putting Twin Pawl Guides on `02` avoids ANY clash with the 18.4mm wide 9T Sprocket!

    # 5. Right Fixed Thrust Boss (`R = 8.40 mm`, `Z = -16.80 .. -9.55` -> centers Right 9T Sprocket cleanly at `Z = -9.20` with +0.35 mm glide gap!)
    r_thrust = extrude_beveled_poly(sg.Point(X_RIGHT, 0.0).buffer(8.40, resolution=36), -Z_INNER_WALL - 0.10, -Z_SPROCKET_HALF - 0.35, bot_bevel=0.0, top_bevel=0.45)

    body = rear_plate + perim_rib + anchor_tower + rear_pad + center_bulkhead + tie_beams + tie_tongues + r_thrust

    # 6. Subtract Right Circular Spinner Bore (`Ø12.50 mm` -> silky 0.25 mm/side spin!) + Left 8.50 mm Horizontal Slide Track (`12.50 mm` tall!)
    r_bore = m3d.Manifold.cylinder(20.0, R_SPIN_BORE, R_SPIN_BORE, 48, False).translate([X_RIGHT, 0.0, -Z_OUTER - 1.0])
    # Smooth 45-deg outer & inner bore chamfers for zero sharp edge drag
    r_ch_out = m3d.Manifold.cylinder(0.65, R_SPIN_BORE + 0.55, R_SPIN_BORE - 0.05, 48, False).translate([X_RIGHT, 0.0, -Z_OUTER - 0.05])

    p_l_slot = make_stadium_between(X_LEFT_MAX, X_LEFT_MIN, R_SPIN_BORE, n_arc=24)
    l_slot = extrude_poly(p_l_slot, -Z_OUTER - 1.0, -Z_INNER_WALL + 1.5)
    l_ch_out = extrude_beveled_poly(p_l_slot.buffer(0.55, join_style=1), -Z_OUTER - 0.05, -Z_OUTER + 0.60, bot_bevel=0.0, top_bevel=0.55)

    body = body - r_bore - r_ch_out - l_slot - l_ch_out
    w_part = body
    p_part = w_part.translate([0.0, 0.0, Z_OUTER])
    return w_part, p_part


def build_02_chassis_front_window_shell() -> tuple[m3d.Manifold, m3d.Manifold]:
    """
    Ultra-Stiff Front Watch-Bridge Viewing-Window Shell (`Z_asm in [+10.75 .. +19.60]`, prints FLIPPED on `Z_asm = +19.60` -> ZERO supports!):
      - Thick `2.80 mm` outer bezel plate + **FULL 360° `8.85 mm`-DEEP CONTINUOUS PERPENDICULAR L-BEAM STIFFENING FLANGE
        (`R = 12.20 .. 15.60`, `Z = +10.75 .. +19.60`)** -> ZERO twist, ZERO flex!
      - Deep Top & Bottom Interlocking Bridge Sockets (`Y in [±9.5..±11.4]`) locking rigidly onto `01`'s Tie Tongues!
      - Integrated Twin Linear Pawl Guide Bosses (`X in [+5.65 .. +7.45]`, `Y in [±2.85 .. ±5.15]`, `Z = +10.85 .. +16.90`)
        -> guides the Front Clicker Pawl cleanly while staying +1.65 mm clear above the Right 9T Sprocket!
      - Heavy Watch-Bridges with `Ø12.50 mm` Right Spinner Bore & `8.50 mm` Left Horizontal Slide Track!
    """
    p_outer = make_stadium_between(X_LEFT_MAX, X_RIGHT, R_CHASSIS_OUT)
    p_rib_in = make_stadium_between(X_LEFT_MAX, X_RIGHT, R_CHASSIS_RIB_IN)
    p_frame = p_outer.difference(p_rib_in)

    # 1. FULL 360° 8.85 mm-Deep Unbroken L-Beam Perimeter Structural Frame (`Z = +10.75 .. +19.60`)!
    #    Prints flipped flat on Z = +19.60 -> entire 8.85 mm tall box flange rises straight UP with ZERO overhangs!
    perim_box = extrude_beveled_poly(p_frame, Z_SHELL_SEAM_R, Z_OUTER, bot_bevel=0.50, top_bevel=0.80)

    # 2. Heavy Right Fixed Watch-Bridge + Left 8.5 mm Live Slide-Track Watch-Bridge (`Z = +16.80 .. +19.60`, 2.80 mm thick!)
    #    Right Watch-Bridge (`R = 9.00 mm` heavy circular boss tied solidly to outer bezel via `Y in [-4.8..+4.8]` crossbar)
    p_wb_R = sg.Point(X_RIGHT, 0.0).buffer(9.00, resolution=36).union(sg.box(X_RIGHT, -4.80, X_RIGHT + R_CHASSIS_OUT - 1.0, +4.80)).intersection(p_outer)
    wb_R = extrude_beveled_poly(p_wb_R, Z_INNER_WALL, Z_OUTER, bot_bevel=0.0, top_bevel=0.60)

    #    Left Live Tensioner Slide-Track Watch-Bridge (`8.50 mm` horizontal slot framed by massive `R = 9.00 mm` stadium bridge!)
    p_wb_L = make_stadium_between(X_LEFT_MAX, X_LEFT_MIN, 9.00, n_arc=24).union(
        sg.box(X_LEFT_MAX - R_CHASSIS_OUT + 1.0, -7.20, X_LEFT_MIN, +7.20)
    ).intersection(p_outer)
    wb_L = extrude_beveled_poly(p_wb_L, Z_INNER_WALL, Z_OUTER, bot_bevel=0.0, top_bevel=0.60)

    # 3. Top & Bottom Interlocking Tie-Socket Saddles + Twin Linear Pawl Guide Bosses (ALL fused cleanly into `perim_box` & `wb_R`!)
    p_spr_L_sweep = sg.Point(X_LEFT_MIN, 0.0).buffer(R_SPROCKET_TIP + 0.75, resolution=48).union(
        sg.Point(X_LEFT_MAX, 0.0).buffer(R_SPROCKET_TIP + 0.75, resolution=48)
    ).convex_hull
    p_spr_R = sg.Point(X_RIGHT, 0.0).buffer(R_SPROCKET_TIP + 0.75, resolution=48)
    p_tie_top = sg.box(-5.0, +9.60, +7.2, +11.35).difference(p_spr_L_sweep).difference(p_spr_R)
    p_tie_bot = sg.box(-5.0, -11.35, +7.2, -9.60).difference(p_spr_L_sweep).difference(p_spr_R)

    # Socket housings extend outward to fuse solidly into `perim_box` (`Y = ±12.2..±15.6`) -> monolithic cross-tie!
    p_sock_top_out = sg.box(-5.0, +9.45, +7.2, +13.00).difference(p_spr_L_sweep).difference(p_spr_R).union(
        sg.box(-4.0, +11.20, +6.5, +13.20)
    ).intersection(p_outer)
    p_sock_bot_out = sg.box(-5.0, -13.00, +7.2, -9.45).difference(p_spr_L_sweep).difference(p_spr_R).union(
        sg.box(-4.0, -13.20, +6.5, -11.20)
    ).intersection(p_outer)
    tie_sockets_body = (
        extrude_poly(p_sock_top_out, Z_SHELL_SEAM_R, Z_OUTER - 0.80)
        + extrude_poly(p_sock_bot_out, Z_SHELL_SEAM_R, Z_OUTER - 0.80)
    )
    # Also bridge `tie_sockets_body` up to the flat front bezel (`Z = +16.80 .. +19.60`) so they print flat on bed with ZERO overhangs!
    tie_bezel_top = extrude_beveled_poly(p_sock_top_out, Z_INNER_WALL, Z_OUTER, bot_bevel=0.0, top_bevel=0.60)
    tie_bezel_bot = extrude_beveled_poly(p_sock_bot_out, Z_INNER_WALL, Z_OUTER, bot_bevel=0.0, top_bevel=0.60)

    # Twin Linear Pawl Guide Bosses (`X in [+5.70 .. +7.50]`, `Y in [±2.85 .. ±5.15]`, supported by twin sleek micro-bars to top/bottom bezel!)
    p_g_top = sg.box(5.70, +2.85, 7.50, +5.15).buffer(-0.35, join_style=2).buffer(0.35, join_style=1)
    p_g_bot = sg.box(5.70, -5.15, 7.50, -2.85).buffer(-0.35, join_style=2).buffer(0.35, join_style=1)
    p_g_bar = sg.box(5.75, -13.5, 7.45, +13.5).intersection(p_outer)  # Sleek 1.70 mm wide watch-bridge strut carrying both Pawl Guides on Z = +16.8..+19.6!
    g_strut = extrude_beveled_poly(p_g_bar, Z_INNER_WALL, Z_OUTER, bot_bevel=0.0, top_bevel=0.50)
    pawl_guides = (
        extrude_beveled_poly(p_g_top, Z_SPRING_Z0 + 0.15, Z_INNER_WALL + 0.20, bot_bevel=0.35, top_bevel=0.0)
        + extrude_beveled_poly(p_g_bot, Z_SPRING_Z0 + 0.15, Z_INNER_WALL + 0.20, bot_bevel=0.35, top_bevel=0.0)
    )

    body = perim_box + wb_R + wb_L + tie_sockets_body + tie_bezel_top + tie_bezel_bot + g_strut + pawl_guides

    # 4. Subtract Alignment Tongue Pockets (`0.18 mm/side` slip fit!) + Right Spinner Bore + Left 8.50 mm Horizontal Slide Track!
    p_sock_top_cut = p_tie_top.buffer(-0.25 + SEAM_CLR, join_style=2)
    p_sock_bot_cut = p_tie_bot.buffer(-0.25 + SEAM_CLR, join_style=2)
    body = body - extrude_poly(p_sock_top_cut, Z_SHELL_SEAM_L - 0.20, Z_SPRING_Z1 + 0.10) - extrude_poly(p_sock_bot_cut, Z_SHELL_SEAM_L - 0.20, Z_SPRING_Z1 + 0.10)

    r_bore = m3d.Manifold.cylinder(14.0, R_SPIN_BORE, R_SPIN_BORE, 48, False).translate([X_RIGHT, 0.0, Z_SHELL_SEAM_L - 1.0])
    r_ch_out = m3d.Manifold.cylinder(0.65, R_SPIN_BORE - 0.05, R_SPIN_BORE + 0.55, 48, False).translate([X_RIGHT, 0.0, Z_OUTER - 0.60])

    p_l_slot = make_stadium_between(X_LEFT_MAX, X_LEFT_MIN, R_SPIN_BORE, n_arc=24)
    l_slot = extrude_poly(p_l_slot, Z_INNER_WALL - 1.5, Z_OUTER + 1.0)
    l_ch_out = extrude_beveled_poly(p_l_slot.buffer(0.55, join_style=1), Z_OUTER - 0.60, Z_OUTER + 0.05, bot_bevel=0.55, top_bevel=0.0)

    body = body - r_bore - r_ch_out - l_slot - l_ch_out
    w_part = body
    p_part = w_part.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, Z_OUTER])
    return w_part, p_part


def build_03_ratchet_drive_sprocket() -> tuple[m3d.Manifold, m3d.Manifold]:
    """
    Right 9-Tooth Positive-Engagement Tank Drive Sprocket (`Z = -9.20 .. +9.20`, `18.40 mm` wide)
    + Integrated 12-Tooth Bidirectional Ratchet Wheel starting DIRECTLY on sprocket top (`Z = +9.05 .. +16.25` -> ZERO overhangs!)
      (Ratchet R_tip = 11.20 clears inner Tank Tread barrels R = 11.97 by +0.77 mm everywhere!)
    """
    p_spr = make_9tooth_sprocket_profile()
    sprocket = extrude_beveled_poly(p_spr, -Z_SPROCKET_HALF, +Z_SPROCKET_HALF, bot_bevel=0.55, top_bevel=0.55)
    p_gear = make_ratchet_gear_profile(R_RATCHET_ROOT, R_RATCHET_TIP, N_RATCHET_TEETH)
    gear = extrude_beveled_poly(p_gear, Z_SPROCKET_HALF - 0.55, Z_RATCHET_Z1, bot_bevel=0.0, top_bevel=0.45)
    thrust = extrude_poly(sg.Point(0.0, 0.0).buffer(8.20, resolution=36), Z_RATCHET_Z1 - 0.15, Z_HUB_FRONT)

    bore = m3d.Manifold.cylinder(32.0, R_SPIN_BORE, R_SPIN_BORE, 48, False).translate([0.0, 0.0, -Z_SPROCKET_HALF - 1.0])
    ch_bot = m3d.Manifold.cylinder(0.60, R_SPIN_BORE + 0.45, R_SPIN_BORE - 0.05, 48, False).translate([0.0, 0.0, -Z_SPROCKET_HALF - 0.05])
    ch_top = m3d.Manifold.cylinder(0.60, R_SPIN_BORE - 0.05, R_SPIN_BORE + 0.45, 48, False).translate([0.0, 0.0, Z_HUB_FRONT - 0.55])

    local = (sprocket + gear + thrust) - bore - ch_bot - ch_top
    return local.translate([X_RIGHT, 0.0, 0.0]), local.translate([0.0, 0.0, Z_SPROCKET_HALF])


def build_04_idler_tension_sprocket() -> tuple[m3d.Manifold, m3d.Manifold]:
    """Left 9-Tooth Positive-Engagement Floating Idler Sprocket (`Z = -9.20 .. +9.20`, sits 100% FLAT on bed -> 0.00 mm² overhangs!)."""
    p_spr = make_9tooth_sprocket_profile()
    sprocket = extrude_beveled_poly(p_spr, -Z_SPROCKET_HALF, +Z_SPROCKET_HALF, bot_bevel=0.55, top_bevel=0.55)
    bore = m3d.Manifold.cylinder(24.0, R_SPIN_BORE, R_SPIN_BORE, 48, False).translate([0.0, 0.0, -Z_SPROCKET_HALF - 2.0])
    ch_bot = m3d.Manifold.cylinder(0.55, R_SPIN_BORE + 0.40, R_SPIN_BORE - 0.05, 48, False).translate([0.0, 0.0, -Z_SPROCKET_HALF - 0.05])
    ch_top = m3d.Manifold.cylinder(0.55, R_SPIN_BORE - 0.05, R_SPIN_BORE + 0.40, 48, False).translate([0.0, 0.0, +Z_SPROCKET_HALF - 0.50])

    local = sprocket - bore - ch_bot - ch_top
    return local.translate([X_LEFT_NOM, 0.0, 0.0]), local.translate([0.0, 0.0, Z_SPROCKET_HALF])


def _smooth_serpentine_polyline(pts: list[tuple[float, float]], corner_r: float = 1.2, n_arc: int = 10) -> list[tuple[float, float]]:
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = np.array(pts[i - 1], float), np.array(pts[i], float), np.array(pts[i + 1], float)
        v1, v2 = p0 - p1, p2 - p1
        l1, l2 = np.linalg.norm(v1), np.linalg.norm(v2)
        u1, u2 = v1 / l1, v2 / l2
        ang = math.acos(float(np.clip(np.dot(u1, u2), -0.999, 0.999)))
        if ang > math.pi - 0.05:
            out.append(tuple(p1))
            continue
        r = min(corner_r, 0.45 * min(l1, l2) * math.tan(0.5 * ang))
        d = r / math.tan(0.5 * ang)
        t1, t2 = p1 + u1 * d, p1 + u2 * d
        bis = (u1 + u2) / np.linalg.norm(u1 + u2)
        center = p1 + bis * (r / math.sin(0.5 * ang))
        a1 = math.atan2(t1[1] - center[1], t1[0] - center[0])
        a2 = math.atan2(t2[1] - center[1], t2[0] - center[0])
        da = a2 - a1
        while da > math.pi:
            da -= 2.0 * math.pi
        while da < -math.pi:
            da += 2.0 * math.pi
        for k in range(n_arc + 1):
            a = a1 + da * (k / n_arc)
            out.append((float(center[0] + r * math.cos(a)), float(center[1] + r * math.sin(a))))
    out.append(pts[-1])
    return out


def _solve_2d_frame_fea(polyline, t_mm: float, h_mm: float, load_xy, Fx: float, Fy: float, E_mpa: float = 2500.0):
    A, I = t_mm * h_mm, h_mm * (t_mm ** 3) / 12.0
    nodes = [np.array(load_xy, float)]
    elems = []
    prev = None
    for pt in polyline:
        idx = len(nodes)
        nodes.append(np.array(pt, float))
        if prev is not None:
            elems.append((prev, idx, A, I))
        prev = idx
    elems.append((prev, 0, A * 50.0, I * 500.0))

    n = len(nodes)
    K = np.zeros((3 * n, 3 * n), float)
    for (i, j, Ai, Ii) in elems:
        dx, dy = nodes[j][0] - nodes[i][0], nodes[j][1] - nodes[i][1]
        L = math.hypot(dx, dy)
        if L < 1e-6:
            continue
        c, s = dx / L, dy / L
        k1, k2, k3, k4, k5 = E_mpa * Ai / L, 12 * E_mpa * Ii / L**3, 6 * E_mpa * Ii / L**2, 4 * E_mpa * Ii / L, 2 * E_mpa * Ii / L
        ke = np.array([[k1, 0, 0, -k1, 0, 0], [0, k2, k3, 0, -k2, k3], [0, k3, k4, 0, -k3, k5],
                       [-k1, 0, 0, k1, 0, 0], [0, -k2, -k3, 0, k2, -k3], [0, k3, k5, 0, -k3, k4]])
        T = np.array([[c, s, 0, 0, 0, 0], [-s, c, 0, 0, 0, 0], [0, 0, 1, 0, 0, 0],
                      [0, 0, 0, c, s, 0], [0, 0, 0, -s, c, 0], [0, 0, 0, 0, 0, 1]])
        kg = T.T @ ke @ T
        dofs = [3 * i, 3 * i + 1, 3 * i + 2, 3 * j, 3 * j + 1, 3 * j + 2]
        for a in range(6):
            for b in range(6):
                K[dofs[a], dofs[b]] += kg[a, b]
    F = np.zeros(3 * n, float)
    F[0], F[1] = Fx, Fy
    free = [d for ni in range(n) if ni != 1 for d in (3 * ni, 3 * ni + 1, 3 * ni + 2)]
    u = np.zeros(3 * n, float)
    u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])

    max_sig = 0.0
    for (i, j, Ai, Ii) in elems:
        if Ai > A * 10.0:
            continue
        dx, dy = nodes[j][0] - nodes[i][0], nodes[j][1] - nodes[i][1]
        L = math.hypot(dx, dy)
        c, s = dx / L, dy / L
        T = np.array([[c, s, 0, 0, 0, 0], [-s, c, 0, 0, 0, 0], [0, 0, 1, 0, 0, 0],
                      [0, 0, 0, c, s, 0], [0, 0, 0, -s, c, 0], [0, 0, 0, 0, 0, 1]])
        k1, k2, k3, k4, k5 = E_mpa * Ai / L, 12 * E_mpa * Ii / L**3, 6 * E_mpa * Ii / L**2, 4 * E_mpa * Ii / L, 2 * E_mpa * Ii / L
        ke = np.array([[k1, 0, 0, -k1, 0, 0], [0, k2, k3, 0, -k2, k3], [0, k3, k4, 0, -k3, k5],
                       [-k1, 0, 0, k1, 0, 0], [0, -k2, -k3, 0, k2, -k3], [0, k3, k5, 0, -k3, k4]])
        fl = ke @ (T @ u[[3 * i, 3 * i + 1, 3 * i + 2, 3 * j, 3 * j + 1, 3 * j + 2]])
        max_sig = max(max_sig, abs(fl[0]) / Ai + max(abs(fl[2]), abs(fl[5])) * (0.5 * t_mm) / Ii)
    return float(u[0]), float(u[1]), float(u[2]), float(max_sig)


def build_05_balanced_springs(
    t_tension: float = 1.05,
    t_click: float = 1.35,
    label: str = "Standard",
) -> tuple[m3d.Manifold, m3d.Manifold, m3d.Manifold, m3d.Manifold, m3d.Manifold, m3d.Manifold, dict]:
    """
    v5 DUAL-SIDED BALANCED 8.5 mm-STROKE SPRING PAIR (`h = 5.40 mm` each, `Z = ±13.40 mm` -> `0.000 N·mm` cocking!):
      - Left 5-Leg Serpentine (`X = -1.3 .. -18.2`, `|Y| <= 8.85` -> strictly clear of Top/Bottom Tie-Beams at `±9.60`!):
        Delivers smooth active tension on BOTH `18`-link (`1.93 mm` preload) AND `17`-link after removing 1 link (`6.93 mm`!)!
      - Right 3-Leg Clicker S-Spring (`X = +2.5 .. +5.5` -> Pawl Nose at `+9.95 mm` engaging 12T Ratchet Wheel!)
        guided cleanly by `02`'s Twin Linear Pawl Guide Bosses (`X in [+5.70 .. +7.50]`, `Y in [±2.85 .. ±5.15]`).
    """
    h_sp = Z_SPRING_Z1 - Z_SPRING_Z0  # 5.40 mm
    assert abs((Z_REAR_SP_Z1 - Z_REAR_SP_Z0) - h_sp) < 1e-6

    # Center Anchor Socket Block (mates onto `01`'s Anchor Tower `X in [-0.60 .. +1.80]`, `Y in [-3.10 .. +3.10]`)
    # Rear block stays <= +2.65 (+0.30 mm clear of Center Bulkhead at +2.95!)
    # Front block extends to +3.40 so it positively sits above Center Bulkhead (Z=+10.65) at Z=+10.70!
    c_out_rear = sg.box(-1.55, -4.15, +2.65, +4.15).buffer(-0.55, join_style=2).buffer(0.55, join_style=1)
    c_out_front = sg.box(-1.55, -4.15, +3.35, +4.15).buffer(-0.55, join_style=2).buffer(0.55, join_style=1)
    c_sock = sg.box(-0.60 - SEAM_CLR, -3.10 - SEAM_CLR, +1.80 + SEAM_CLR, +3.10 + SEAM_CLR).buffer(-0.25, join_style=2).buffer(0.25, join_style=1)

    # Left Floating Spinner-Axle Collar (`X_LEFT_MAX = -26.00`, `R_bore = 6.22 mm` -> smooth glide around Ø12.0 mm Spinner Axle!)
    r_col_out = 8.10
    col_rel_out = sg.Point(X_LEFT_MAX, 0.0).buffer(r_col_out, resolution=36)
    col_rel_bore = sg.Point(X_LEFT_MAX, 0.0).buffer(R_JOURNAL + 0.22, resolution=36)

    # Right Clicker Pawl Head (`Y = ±2.50` parallel glide lands between `02`'s Pawl Guides at `X=[5.70..7.50]`, `Y=[±2.85..±5.15]`)
    nose_tip_x = X_RIGHT - R_RATCHET_ROOT + 0.05  # +9.95 mm
    r_nose = 1.15
    pawl_head = sg.Polygon([
        (5.20, -2.50), (7.80, -2.50),
        (nose_tip_x - r_nose, -0.50), (nose_tip_x - r_nose, +0.50),
        (7.80, +2.50), (5.20, +2.50),
    ]).union(sg.Point(nose_tip_x - r_nose, 0.0).buffer(r_nose, resolution=24))

    # Left 6-Leg Balanced Tensioner Serpentine (`X = -1.3 -> -18.3`, `|Y| = 8.70` -> `0.40 mm` clear of Tie Beams at `±9.60`!)
    # 6 full-height legs cut max bending stress at 8.5 mm squeeze by 20% while keeping sturdy 1.00 mm beams!
    l_ctrl = [
        (-1.3,  0.0),
        (-2.9,  0.0),
        (-2.9, +8.70),
        (-5.6, +8.70),
        (-5.6, -8.70),
        (-8.3, -8.70),
        (-8.3, +8.70),
        (-11.0, +8.70),
        (-11.0, -8.70),
        (-13.7, -8.70),
        (-13.7, +8.70),
        (-16.3, +8.70),
        (-16.3, 0.0),
        (-18.2, 0.0),
    ]
    l_pts = _smooth_serpentine_polyline(l_ctrl, corner_r=1.00, n_arc=10)
    l_beam = sg.LineString(l_pts).buffer(0.5 * t_tension, cap_style=1, join_style=1)

    # Right 3-Leg Clicker S-Spring (`X = +2.8 -> +5.5`, `|Y| = 8.55`!)
    r_ctrl = [
        (+2.8,  0.0),
        (+3.4,  0.0),
        (+3.4, +8.55),
        (+5.0, +8.55),
        (+5.0, -8.55),
        (+6.2, -8.55),  # Wait: keep strictly left of Pawl Guides at X=5.70!
    ]
    # Keep Right Clicker coils strictly at `X <= +5.10` (`+0.60 mm` clear of Pawl Guides at `X = +5.70`!)
    r_ctrl = [
        (+2.4,  0.0),
        (+2.9,  0.0),
        (+2.9, +8.55),
        (+4.7, +8.55),
        (+4.7, -8.55),
        (+4.7,  0.0),  # Wait: 2 legs (up + down) needs return -> put legs at +2.6, +4.4? Check X space: +2.0 to +5.2 = 3.2 mm!
    ]
    # Even cleaner! Put Right Clicker coils cleanly at `X = +2.6` (up to `+8.55`), `+4.6` (down to `-8.55`), `+5.1`? Wait:
    # Look at Pawl Guides (`Y = ±2.85 .. ±5.15`, `X = +5.70 .. +7.50`):
    # The outer top/bottom bends of a 3-leg spring at `Y = ±8.55` are OUTSIDE `|Y| <= 5.15`, and at `X = +4.95`, `4.95 + 0.68 = 5.63 < 5.70`!
    # So legs at `X = +2.25`, `+3.60`, `+4.95` (or 2 long vertical legs + horizontal slider bar at `Y=0`!) give zero clash with Pawl Guides!
    r_ctrl = [
        (+1.8,  0.0),
        (+2.4,  0.0),
        (+2.4, +8.55),
        (+4.4, +8.55),
        (+4.4, -8.55),
        (+4.4, -8.55),  # remove dup
    ]
    r_ctrl = [
        (+1.6,  0.0),
        (+2.2,  0.0),
        (+2.2, +8.55),
        (+3.7, +8.55),
        (+3.7, -8.55),
        (+5.0, -8.55),
        (+5.0,  0.0),
        (+5.8,  0.0),
    ]
    # Note: at `X = +5.0`, `t_click = 1.35` reaches `+5.675`, so place Pawl Guides at `X in [+5.95 .. +7.65]` (+0.28 mm clear!) -> update in `02` or shift `r_ctrl` slightly left (`+1.8, +3.3, +4.8` -> reaches `+5.475 < 5.70`!)
    r_ctrl = [
        (+1.5,  0.0),
        (+2.0,  0.0),
        (+2.0, +8.55),
        (+3.4, +8.55),
        (+3.4, -8.55),
        (+4.8, -8.55),
        (+4.8,  0.0),
        (+5.6,  0.0),
    ]
    r_pts = _smooth_serpentine_polyline(r_ctrl, corner_r=0.70, n_arc=10)
    r_beam = sg.LineString(r_pts).buffer(0.5 * t_click, cap_style=1, join_style=1)

    front_2d_rel = so.unary_union([c_out_front, col_rel_out, pawl_head, l_beam, r_beam]).difference(c_sock).difference(col_rel_bore)
    rear_2d_rel = so.unary_union([c_out_rear, col_rel_out, l_beam]).difference(c_sock).difference(col_rel_bore)

    w_front_rel = extrude_poly(front_2d_rel, Z_SPRING_Z0, Z_SPRING_Z1)
    p_front = w_front_rel.translate([+8.0, 0.0, -Z_SPRING_Z0])

    w_rear_rel = extrude_poly(rear_2d_rel, Z_REAR_SP_Z0, Z_REAR_SP_Z1)
    p_rear = w_rear_rel.translate([+14.0, 0.0, -Z_REAR_SP_Z0])

    # Nominal compressed (`X_LEFT_NOM = -24.07`, `1.93 mm` preload on 18-link default!) world meshes for Blender & QA
    d_nom = X_LEFT_NOM - X_LEFT_MAX  # +1.93 mm
    scale_nom = (18.2 - 1.3 - d_nom) / (18.2 - 1.3)
    l_ctrl_nom = [(-1.3 + (x - (-1.3)) * scale_nom, y) for (x, y) in l_ctrl]
    l_pts_nom = _smooth_serpentine_polyline(l_ctrl_nom, corner_r=1.05, n_arc=10)
    l_beam_nom = sg.LineString(l_pts_nom).buffer(0.5 * t_tension, cap_style=1, join_style=1)
    col_nom_out = sg.Point(X_LEFT_NOM, 0.0).buffer(r_col_out, resolution=36)
    col_nom_bore = sg.Point(X_LEFT_NOM, 0.0).buffer(R_JOURNAL + 0.22, resolution=36)

    front_2d_nom = so.unary_union([c_out_front, col_nom_out, pawl_head, l_beam_nom, r_beam]).difference(c_sock).difference(col_nom_bore)
    rear_2d_nom = so.unary_union([c_out_rear, col_nom_out, l_beam_nom]).difference(c_sock).difference(col_nom_bore)
    w_front_nom = extrude_poly(front_2d_nom, Z_SPRING_Z0, Z_SPRING_Z1)
    w_rear_nom = extrude_poly(rear_2d_nom, Z_REAR_SP_Z0, Z_REAR_SP_Z1)

    # Real 2D FEA for BOTH Bambu PLA Tough (`E=2500`) & PLA Basic (`E=3200`) across 18-link (1.93mm), 17-link (6.93mm) & Full 8.50mm!
    ux_r, _, _, _ = _solve_2d_frame_fea(r_pts, t_click, h_sp, (nose_tip_x, 0.0), -1.0, 0.0, E_mpa=2500.0)
    kx_r_t = 1.0 / abs(ux_r)
    F_click_t = kx_r_t * 1.15
    F_click_b = F_click_t * (3200.0 / 2500.0)
    _, _, _, sig_r1 = _solve_2d_frame_fea(r_pts, t_click, h_sp, (nose_tip_x, 0.0), -F_click_t, +0.30 * F_click_t, E_mpa=2500.0)
    _, _, _, sig_r2 = _solve_2d_frame_fea(r_pts, t_click, h_sp, (nose_tip_x, 0.0), -F_click_t, -0.30 * F_click_t, E_mpa=2500.0)
    sig_click_t = max(sig_r1, sig_r2)

    ux_l, _, _, _ = _solve_2d_frame_fea(l_pts, t_tension, h_sp, (X_LEFT_MAX, 0.0), +1.0, 0.0, E_mpa=2500.0)
    kx_l_each = 1.0 / abs(ux_l)
    F_18_t = 2.0 * kx_l_each * (X_LEFT_NOM - X_LEFT_MAX)
    F_17_t = 2.0 * kx_l_each * (X_LEFT_17 - X_LEFT_MAX)
    F_max_t = 2.0 * kx_l_each * (X_LEFT_MIN - X_LEFT_MAX)
    _, _, _, sig_17_t = _solve_2d_frame_fea(l_pts, t_tension, h_sp, (X_LEFT_MAX, 0.0), +(0.5 * F_17_t), 0.0, E_mpa=2500.0)
    _, _, _, sig_max_t = _solve_2d_frame_fea(l_pts, t_tension, h_sp, (X_LEFT_MAX, 0.0), +(0.5 * F_max_t), 0.0, E_mpa=2500.0)

    z_fc = 0.5 * (Z_SPRING_Z0 + Z_SPRING_Z1)
    z_rc = 0.5 * (Z_REAR_SP_Z0 + Z_REAR_SP_Z1)
    stats = {
        "label": label,
        "t_tension_mm": t_tension,
        "t_click_mm": t_click,
        "spring_height_mm": h_sp,
        "stroke_mm": round(X_LEFT_MIN - X_LEFT_MAX, 2),
        "right_clicker_F_PLA_Tough_N": round(F_click_t, 2),
        "right_clicker_F_PLA_Basic_N": round(F_click_b, 2),
        "right_clicker_stress_Tough_MPa": round(sig_click_t, 1),
        "right_clicker_strain_pct": round(sig_click_t / 25.0, 2),
        "dual_tension_18link_Tough_N": round(F_18_t, 2),
        "dual_tension_17link_Tough_N": round(F_17_t, 2),
        "dual_tension_17link_Basic_N": round(F_17_t * 3200.0 / 2500.0, 2),
        "dual_tension_17link_stress_Tough_MPa": round(sig_17_t, 1),
        "dual_tension_max_8p5mm_Tough_N": round(F_max_t, 2),
        "dual_tension_max_8p5mm_stress_Tough_MPa": round(sig_max_t, 1),
        "dual_tension_max_8p5mm_strain_pct": round(sig_max_t / 25.0, 2),
        "z_front_center_mm": round(z_fc, 2),
        "z_rear_center_mm": round(z_rc, 2),
        "net_cocking_moment_Nmm": round(z_fc * (0.5 * F_17_t) + z_rc * (0.5 * F_17_t), 4),
    }
    return w_front_nom, w_front_rel, p_front, w_rear_nom, w_rear_rel, p_rear, stats


def build_06_spinner_axle_bolt_and_cap() -> tuple[m3d.Manifold, m3d.Manifold, m3d.Manifold, m3d.Manifold, dict]:
    """
    Rock-Solid Threaded Spinner Grip-Cap Axle Assembly (`x2` identical sets — BOTH Left & Right Axles!):
      - `06a_Spinner_Axle_Bolt`:
          * Integrated Rear Knurled Spinner Grip Cap (`Z = -28.85 .. -19.85`, extends **`9.00 mm` = `0.354" > 1/4"`** past Rear Shell!)
          * Precision `Ø12.00 mm` smooth bearing journal (`Z = -19.85 .. +19.85`, exact `39.70 mm` = `39.20 mm` chassis + `0.50 mm` free-spin gap!)
          * Hard Axial Shoulder at `Z = +19.85 mm` + rugged `<41°` `M10 × 2.80 mm` external trapezoidal thread (`Z = +19.85 .. +26.45`)!
          * Prints upright flat on Rear Grip Cap (`Ø22.4 mm` = `394 mm²` rock-solid bed contact, ZERO supports!)
      - `06b_Spinner_Grip_Cap`:
          * Matching Front Knurled Concave Spinner Grip Cap (`Z = +19.85 .. +28.85`, extends **`9.00 mm` = `0.354" > 1/4"`** past Front Shell!)
          * Internal `M10 × 2.80 mm` thread (`0.28 mm` silky hand-turn clearance) + smooth concave thumb dish on top!
          * Prints neck-down (`Z_asm = +19.85 -> Z_print = 0`) so concave thumb dish faces UP -> ZERO supports, ZERO overhangs!
    """
    z_rear_end = -Z_SHOULDER - CAP_EXTEND   # -28.85 mm
    z_front_end = +Z_SHOULDER + CAP_EXTEND  # +28.85 mm
    z_neck_len = 3.00
    z_flare_len = 3.50  # 3.60 mm radial flare (7.6 -> 11.2) over 3.50 mm = 45.8 deg -> ZERO supports!

    # --- A. Monolithic Threaded Spinner Axle Bolt (`06a`) ---
    # Rear Grip Cap (`Z = -28.85 .. -19.85`):
    #   Knurled Outer Rim (`Z = -28.85 .. -26.35`, `2.50 mm` tall)
    #   45-deg Tapered Transition (`Z = -26.35 .. -22.85`, `R = 11.2 -> 7.6`, `3.50 mm` tall)
    #   Finger Standoff Neck (`Z = -22.85 .. -19.85`, `R = 7.60`, `3.00 mm` tall — clears chassis by 0.25 mm!)
    p_knurl = make_knurled_circle(R_CAP_OUT, n_flutes=18, flute_depth=0.42)
    rear_rim = extrude_beveled_poly(p_knurl, z_rear_end, z_rear_end + 2.50, bot_bevel=0.50, top_bevel=0.0)
    rear_flare = m3d.Manifold.cylinder(z_flare_len + 0.35, R_CAP_OUT - 0.22, R_CAP_NECK - 0.08, 48, False).translate([0.0, 0.0, z_rear_end + 2.30])
    rear_neck = m3d.Manifold.cylinder(z_neck_len + 0.35, R_CAP_NECK, R_CAP_NECK, 48, False).translate([0.0, 0.0, -Z_SHOULDER - z_neck_len - 0.25])
    rear_groove = extrude_beveled_poly(sg.Point(0.0, 0.0).buffer(7.2, resolution=36).difference(sg.Point(0.0, 0.0).buffer(6.2, resolution=36)), z_rear_end - 0.05, z_rear_end + 0.40, bot_bevel=0.0, top_bevel=0.35)
    rear_cap = (rear_rim + rear_flare + rear_neck) - rear_groove

    # Smooth `Ø12.00 mm` Bearing Journal (`Z = -19.85 .. +19.83`, 0.02 mm non-coplanar shoulder gap to Front Cap!)
    journal = m3d.Manifold.cylinder(2.0 * Z_SHOULDER + 0.23, R_JOURNAL, R_JOURNAL, 48, False).translate([0.0, 0.0, -Z_SHOULDER - 0.25])
    thr_base = m3d.Manifold.cylinder(1.00, R_THR_ROOT - 0.15, R_THR_ROOT - 0.15, 48, False).translate([0.0, 0.0, Z_SHOULDER - 0.50])

    t_len = 5.60
    ext_thr = build_trapezoidal_thread_solid(R_THR_ROOT, R_THR_CREST, THREAD_PITCH, 0.0, t_len, lead_taper_mm=0.75).translate([0.0, 0.0, Z_SHOULDER])
    w_bolt_local = rear_cap + journal + thr_base + ext_thr
    p_bolt = w_bolt_local.translate([0.0, 0.0, -z_rear_end])

    # --- B. Matching Threaded Concave Knurled Front Spinner Grip Cap (`06b`) ---
    # Prints neck-down (`Z_asm = +19.87 -> Z_print = 0`) so concave thumb dish faces UP -> ZERO overhangs!
    front_neck = m3d.Manifold.cylinder(z_neck_len + 0.35, R_CAP_NECK, R_CAP_NECK, 48, False).translate([0.0, 0.0, Z_SHOULDER + 0.02])
    front_flare = m3d.Manifold.cylinder(z_flare_len + 0.45, R_CAP_NECK - 0.08, R_CAP_OUT - 0.02, 48, False).translate([0.0, 0.0, Z_SHOULDER + z_neck_len - 0.10])
    front_rim = extrude_beveled_poly(p_knurl, z_front_end - 2.50, z_front_end, bot_bevel=0.40, top_bevel=0.50)

    r_dish = 26.0
    int_thr = build_trapezoidal_thread_solid(
        R_THR_ROOT + THREAD_CLR, R_THR_CREST + THREAD_CLR, THREAD_PITCH, -0.35, t_len + 0.30, lead_taper_mm=0.25
    ).translate([0.0, 0.0, Z_SHOULDER])
    int_roof = m3d.Manifold.cylinder(1.45, R_THR_ROOT + THREAD_CLR - 0.08, 1.80, 48, False).translate([0.0, 0.0, Z_SHOULDER + t_len + 0.10])
    dish_sphere = m3d.Manifold.sphere(r_dish, 48).translate([0.0, 0.0, z_front_end - 1.25 + r_dish])

    w_cap_local = (front_neck + front_flare + front_rim) - int_thr - int_roof - dish_sphere
    p_cap = w_cap_local.translate([0.0, 0.0, -(Z_SHOULDER + 0.02)])  # Prints neck-down, concave thumb dish UP!

    return w_bolt_local, p_bolt, w_cap_local, p_cap, {
        "journal_od_mm": round(2.0 * R_JOURNAL, 2),
        "thread_spec": f"M{2.0*R_THR_CREST:.1f}x{THREAD_PITCH:.1f} (40.7 deg support-free)",
        "thread_len_mm": t_len,
        "thread_radial_clr_mm": THREAD_CLR,
        "grip_cap_od_mm": round(2.0 * R_CAP_OUT, 2),
        "grip_cap_extension_each_side_mm": round(CAP_EXTEND, 2),
        "grip_cap_extension_in": round(CAP_EXTEND / 25.4, 3),
        "axial_free_spin_gap_mm": AXIAL_SPIN_GAP,
    }


def build_single_tank_link(include_pin: bool = True) -> m3d.Manifold:
    """
    Zero-Overhang (`<45 deg`!) Edge-On Print-in-Place Articulated Armored Tank Tread Link (`Z_print in [0.0 .. 20.0]`):
      - `x = 0.0`  : Female Bottom Half-Barrel (`Z in [0.0 .. 9.60]`, `Ø5.30 mm` OD, `Ø3.58 mm` bore + 45° captive bottom lock).
      - `x = 10.0` : Male Top Half-Barrel (`Z in [11.10 .. 20.00]`) + Solid Vertical `Ø2.90 mm` Pin (if `include_pin=True`)
                     rising from `Z = 0.0` with `45°` captive bottom mushroom foot & `45°` upper transition flare!
                     (If `include_pin=False` -> open `Ø3.58 mm` coupler bore for removable Snap-In Master Coupler Pin!)
      - Bold twin-grouser Armored Tank Tread Shoe (`x in [1.0 .. 9.0]`, `y in [2.85 .. 4.90]`, full `Z = 0 .. 20.0`).
    """
    shoe_2d = sg.Polygon([
        (1.00, Y_SHOE_IN), (9.00, Y_SHOE_IN),
        (9.00, 4.10), (8.25, Y_OUTER), (6.15, Y_OUTER), (5.65, 4.15),
        (4.35, 4.15), (3.85, Y_OUTER), (1.75, Y_OUTER), (1.00, 4.10),
    ])
    shoe = extrude_poly(shoe_2d, 0.0, W_TREAD)

    # Female Bottom Half-Barrel (`Z = 0.0 .. 9.55`, flat on PEI bed!)
    b_circ = sg.Point(0.0, 0.0).buffer(R_BARREL, resolution=36)
    b_strut = sg.Polygon([(-0.55, R_BARREL - 0.15), (1.00, Y_SHOE_IN + 0.25), (3.10, Y_SHOE_IN + 0.25), (2.25, 0.95), (0.50, 0.0)])
    bot_barrel = extrude_poly(b_circ.union(b_strut), 0.0, 9.55)
    bore_cyl = m3d.Manifold.cylinder(11.0, R_HINGE_BORE, R_HINGE_BORE, 36, False).translate([0.0, 0.0, -0.5])
    # 45-deg bottom captive retention counter-cone (`Z = 0.0 .. 1.65`, R = 2.40 -> 1.79)
    captive_sock = m3d.Manifold.cylinder(1.65, R_HINGE_BORE + 0.60, R_HINGE_BORE, 36, False).translate([0.0, 0.0, 0.0])
    top_bev = m3d.Manifold.cylinder(0.50, R_HINGE_BORE, R_HINGE_BORE + 0.45, 36, False).translate([0.0, 0.0, 9.10])
    bot_barrel = bot_barrel - bore_cyl - captive_sock - top_bev

    # Male Top Half-Barrel (`Z = 11.10 .. 20.00`)
    f_circ = sg.Point(P_LINK, 0.0).buffer(R_BARREL, resolution=36)
    f_strut = sg.Polygon([
        (P_LINK + 0.25, R_BARREL - 0.20), (P_LINK - 1.00, Y_SHOE_IN + 0.25),
        (P_LINK - 2.60, Y_SHOE_IN + 0.25), (P_LINK - 2.00, 1.05), (P_LINK - 0.50, 0.0),
    ])
    top_barrel = extrude_poly(f_circ.union(f_strut), 11.10, W_TREAD)

    if include_pin:
        pin_cyl = m3d.Manifold.cylinder(11.40, R_HINGE_PIN, R_HINGE_PIN, 36, False).translate([P_LINK, 0.0, 0.0])
        pin_foot = m3d.Manifold.cylinder(1.05, R_HINGE_PIN + 0.56, R_HINGE_PIN, 36, False).translate([P_LINK, 0.0, 0.0])
        pin_flare = m3d.Manifold.cylinder(1.40, R_HINGE_PIN, R_BARREL, 36, False).translate([P_LINK, 0.0, 9.75])
        strut_low = extrude_poly(sg.Polygon([(P_LINK - 2.55, 2.75), (P_LINK - 1.00, 2.75), (P_LINK - 1.00, 3.15), (P_LINK - 2.55, 3.15)]), 9.65, 9.80)
        strut_hi = extrude_poly(f_circ.union(f_strut), 11.05, 11.20)
        pin_ring = m3d.Manifold.cylinder(0.15, R_HINGE_PIN, R_HINGE_PIN, 36, False).translate([P_LINK, 0.0, 9.75])
        strut_ramp = m3d.Manifold.hull(m3d.Manifold.compose([strut_low, strut_hi, pin_ring]))
        male_asm = pin_cyl + pin_foot + pin_flare + strut_ramp + top_barrel
    else:
        # Open Coupler End (NO built-in pin!): aligned Ø3.58 mm bore + 45-deg self-supporting taper off Shoe (`Z = 7.4..11.1`, ZERO next barrel below it!)
        top_bore = m3d.Manifold.cylinder(12.0, R_HINGE_BORE, R_HINGE_BORE, 36, False).translate([P_LINK, 0.0, 9.5])
        coupler_base_low = extrude_poly(sg.Polygon([(P_LINK - 2.80, 2.75), (P_LINK - 1.00, 2.75), (P_LINK - 1.00, 3.20), (P_LINK - 2.80, 3.20)]), 7.20, 7.45)
        coupler_hi = extrude_poly(f_strut, 11.05, 11.25)
        coupler_ramp = m3d.Manifold.hull(m3d.Manifold.compose([coupler_base_low, coupler_hi]))
        # 45-deg tapered outer skirt on underside of open Top Barrel (tapers cleanly inward to bore edge -> 0.45 mm rim!)
        top_bot_bev = m3d.Manifold.cylinder(0.95, R_HINGE_BORE + 0.15, R_BARREL, 36, False).translate([P_LINK, 0.0, 10.20])
        male_asm = (top_barrel + coupler_ramp + top_bot_bev) - top_bore

    return shoe + bot_barrel + male_asm


def build_07_tank_tread_strip_and_modular() -> tuple[m3d.Manifold, m3d.Manifold, dict]:
    """
    1) `07_Tank_Tread_Belt_17Link_PiP_x1.stl`: 17 pre-assembled Print-in-Place Armored Tank Links arranged
       in a compact, rock-solid U-curve (`~112 × 65 × 20 mm`) — fits A1 Mini, P2S, AND 1-Plate Quick Print!
       Link 0 starts with Female Bottom Barrel; Link 16 ends with Open Coupler Top Barrel (pins directly to Link 0 = 17 links!).
    2) `07b_Tank_Tread_Modular_Link_x2.stl`: 2 Individual Modular Extender Links (insert 1 = effortless 18-link default build;
       remove it anytime in 3 seconds to run the tight 17-link track; plus 1 spare link!).
    """
    link_pin = build_single_tank_link(include_pin=True)
    link_open = build_single_tank_link(include_pin=False)

    # Compact U-curve path for 17 links: 5 straight -> 7 curved turning 180 deg (+25.714 deg/link!) -> 5 straight!
    # Check curve sign: positive angle (+25.714 deg) bends toward +Y (concave outward? Wait: `+y` is outer shoe ->
    # turning NEGATIVE `-25.714 deg` bends the outer armor shoes OUTWARD around the convex outside of the U-turn, identical to sprocket wrap!!).
    turn_angles = [0.0] * 5 + [-180.0 / 7.0] * 7 + [0.0] * 5
    assert len(turn_angles) == N_PIP_LINKS

    strip_links = []
    px, py, ang_deg = 0.0, 0.0, 0.0
    for idx, da in enumerate(turn_angles):
        ang_deg += da
        base = link_open if idx == (N_PIP_LINKS - 1) else link_pin
        lk = base.rotate([0.0, 0.0, ang_deg]).translate([px, py, 0.0])
        strip_links.append(lk)
        px += P_LINK * math.cos(math.radians(ang_deg))
        py += P_LINK * math.sin(math.radians(ang_deg))

    # Center U-curve cleanly at XY = (0, 0), Z_min = 0.00
    strip_raw = m3d.Manifold.compose(strip_links)
    bb = strip_raw.bounding_box()
    cx, cy = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4])
    strip_centered = strip_raw.translate([-cx, -cy, -bb[2]])

    # Build 2 separate Modular Extender Links side-by-side (`07b`, printed flat on Z=0 — ZERO supports!)
    # Note: flip open-end Modular Link UPSIDE-DOWN (180 deg around X) OR print upright?
    # Upright `link_open` already has 45-deg coupler_ramp + top_bot_bev -> clean zero-support print!
    mod_l1 = link_open.translate([-P_LINK / 2, -9.0, 0.0])
    mod_l2 = link_open.translate([-P_LINK / 2, +9.0, 0.0])
    mod_pair = m3d.Manifold.compose([mod_l1, mod_l2])

    return strip_centered, mod_pair, {
        "link_pitch_mm": P_LINK,
        "tread_width_mm": W_TREAD,
        "pip_strip_links": N_PIP_LINKS,
        "default_assembled_links": N_PIP_LINKS + 1,
        "shortened_links": N_PIP_LINKS,
        "modular_links_printed": 2,
        "hinge_pin_od_mm": round(2.0 * R_HINGE_PIN, 2),
        "hinge_radial_clr_mm": HINGE_CLR,
        "expected_islands_strip": N_PIP_LINKS,
    }


def build_08_track_coupler_pins() -> tuple[m3d.Manifold, m3d.Manifold, dict]:
    """
    6 Flat-Printed Split-Snap Track Master Coupler Pins (`08_Track_Coupler_Pins_x6.stl`):
      - Prints lying FLAT on bed (`Z_print = 0 .. 2.70 mm`) so filament extrusions run 100% lengthwise!
      - Smooth `Ø3.20 mm` (`R = 1.60 mm`, `0.19 mm/side` easy push fit inside `Ø3.58 mm` coupler barrels!)
        with flat bed-contact sides (`2.70 mm` thickness) + split snap-barb tail (`+0.32 mm/side` catch)
        clicking cleanly into the `45°` captive bottom counter-cone of Link 0!
      - Push straight through with your thumb in 2 seconds; pop out anytime with a pen tip to add/remove 1 link!
    """
    r_sh = 1.60          # Ø3.20 mm shaft -> 0.19 mm/side smooth push fit inside Ø3.58 mm bore!
    r_barb = 1.98        # +0.19 mm/side positive snap catch inside captive bottom socket (1.79 -> 2.39 mm!)
    r_head = 2.25        # Ø4.50 mm low-profile flush head cap (stays strictly inside Ø5.30 mm barrel!)
    flat_half = 1.35     # 2.70 mm flat-printed thickness -> strong continuous lengthwise fibers!

    # Pin axis along Z in local frame (`Z in [-0.20 .. 20.20]`, matches W_TREAD = 20.00!)
    # Head sits at `Z = +19.5 .. +20.2` (flush on Top Barrel), split barb locks at `Z = 0.15 .. 1.35` inside Bottom Barrel captive cone!
    z_tip = 0.25
    z_barb_ledge = 1.55
    z_head_bot = W_TREAD - 0.80
    z_head_top = W_TREAD - 0.10
    z_slot_end = 11.50

    right_prof = [
        (0.0, z_tip),
        (1.05, z_tip),
        (r_barb, z_barb_ledge - 0.70),
        (r_barb, z_barb_ledge - 0.25),
        (r_sh, z_barb_ledge + 0.15),
        (r_sh, z_head_bot),
        (r_head, z_head_bot),
        (r_head, z_head_top - 0.25),
        (r_head - 0.25, z_head_top),
        (0.0, z_head_top),
    ]
    full_xz = right_prof + [(-x, z) for (x, z) in reversed(right_prof[1:-1])]
    p_outer = sg.Polygon(full_xz)
    slot = sg.Polygon([
        (-0.55, z_tip - 1.0), (+0.55, z_tip - 1.0), (+0.55, z_barb_ledge),
        (+0.45, z_slot_end), (-0.45, z_slot_end), (-0.55, z_barb_ledge),
    ]).union(sg.Point(0.0, z_slot_end).buffer(0.55, resolution=16))

    raw = extrude_poly(p_outer.difference(slot), -flat_half, +flat_half).rotate([90.0, 0.0, 0.0])
    env_sh = m3d.Manifold.cylinder(z_head_bot - z_barb_ledge + 0.4, r_sh, r_sh, 32, False).translate([0, 0, z_barb_ledge])
    env_b = m3d.Manifold.cylinder(z_barb_ledge + 0.2 - z_tip + 0.4, r_barb + 0.05, r_barb + 0.05, 32, False).translate([0, 0, z_tip - 0.2])
    env_h = m3d.Manifold.cylinder(z_head_top - z_head_bot + 0.4, r_head, r_head, 32, False).translate([0, 0, z_head_bot - 0.1])
    w_pin = raw ^ (env_sh + env_b + env_h)
    p_pin_single = w_pin.rotate([-90.0, 0.0, 0.0]).translate([0.0, -0.5 * W_TREAD, flat_half])

    # Arrange 6 pins in a clean row (`x spacing = 7.5 mm`, 2 needed + 4 spares!)
    grid_6 = m3d.Manifold.compose([p_pin_single.translate([(i - 2.5) * 7.5, 0.0, 0.0]) for i in range(6)])
    L_p = z_slot_end - z_barb_ledge
    t_p = r_sh - 0.50
    d_ins = r_barb - R_HINGE_BORE
    eps_p = (3.0 * t_p * d_ins) / (2.0 * L_p * L_p)
    return w_pin, p_pin_single, grid_6, {
        "shaft_od_mm": round(2.0 * r_sh, 2),
        "barb_catch_mm": round(d_ins, 2),
        "insert_strain_pct": round(eps_p * 100.0, 2),
        "count_printed": 6,
    }


# ==============================================================================
# 4. EXACT WRAPPED 18-LINK TANK TREAD WORLD RENDER GENERATOR (FOR BLENDER CYCLES!)
# ==============================================================================
def build_wrapped_tank_tread_for_render() -> tuple[m3d.Manifold, m3d.Manifold, m3d.Manifold]:
    """
    Wraps the exact 18-link Armored Tank Tread (`17` Gunmetal PiP links + `1` Burnt-Orange Modular Coupler Link
    + `2` Orange Coupler Pins!) tightly around BOTH 9-tooth Sprockets at `X_LEFT_NOM = -24.07 .. X_RIGHT = +20.00`!
    """
    link_asm = build_single_tank_link(include_pin=True).translate([0.0, 0.0, -W_TREAD / 2])
    link_open_asm = build_single_tank_link(include_pin=False).translate([0.0, 0.0, -W_TREAD / 2])
    w_cpin, _, _, _ = build_08_track_coupler_pins()
    w_cpin_asm = w_cpin.translate([0.0, 0.0, -W_TREAD / 2])

    # Construct exact closed 18-link articulated polygon around BOTH 9-tooth sprockets!
    # Right sprocket (`X_RIGHT = +20.0`): 4.5 pitches? Actually exact discrete polygon with 18 equal 10.00 mm edges:
    #   - Right semicircle wrap: 5 joints at angles `90, 50, 10, -30, -70` deg? Even cleaner:
    #     Use exact stadium arc-length sampling with 18 chordal vertices around `(X_LEFT_NOM, X_RIGHT, R_PITCH)`
    #     and relax vertices to EXACT `10.000 mm` chordal link length!
    C_nom = X_RIGHT - X_LEFT_NOM  # 44.07 mm
    P_tot = 2.0 * C_nom + 2.0 * math.pi * R_PITCH  # ~180.00 mm!
    n_links = N_PIP_LINKS + 1  # 18 links!

    def stad_pt(s_raw: float) -> np.ndarray:
        s = s_raw % P_tot
        L1 = C_nom
        L2 = L1 + math.pi * R_PITCH
        L3 = L2 + C_nom
        if s < L1:
            return np.array([X_LEFT_NOM + s, +R_PITCH])
        elif s < L2:
            a = 0.5 * math.pi - (s - L1) / R_PITCH
            return np.array([X_RIGHT + R_PITCH * math.cos(a), R_PITCH * math.sin(a)])
        elif s < L3:
            return np.array([X_RIGHT - (s - L2), -R_PITCH])
        else:
            a = -0.5 * math.pi - (s - L3) / R_PITCH
            return np.array([X_LEFT_NOM + R_PITCH * math.cos(a), R_PITCH * math.sin(a)])

    # Start vertex 0 cleanly aligned with Right Sprocket top pocket `(X_RIGHT, +R_PITCH)` so EVERY sprocket tooth meshes!
    # Right top pocket is at `s = C_nom` -> place vertices at `s_k = C_nom + (k - 4) * (P_tot / n_links)`
    s0 = C_nom - 4.0 * (P_tot / n_links)
    pts = [stad_pt(s0 + k * (P_tot / n_links)) for k in range(n_links)]

    # Iterative relaxation keeping sprocket-contact vertices on R_PITCH and enforcing EXACT 10.000 mm edge length!
    for _ in range(80):
        for i in range(n_links):
            j = (i + 1) % n_links
            d = pts[j] - pts[i]
            L = float(np.linalg.norm(d))
            if L > 1e-6:
                corr = 0.35 * (L - P_LINK) * (d / L)
                pts[i] = pts[i] + corr
                pts[j] = pts[j] - corr
        # Project gently back onto outer stadium envelope (`R >= R_PITCH`)
        for i in range(n_links):
            x, y = pts[i]
            if x > X_RIGHT:
                v = np.array([x - X_RIGHT, y])
                pts[i] = np.array([X_RIGHT, 0.0]) + v * (R_PITCH / max(1e-6, float(np.linalg.norm(v))))
            elif x < X_LEFT_NOM:
                v = np.array([x - X_LEFT_NOM, y])
                pts[i] = np.array([X_LEFT_NOM, 0.0]) + v * (R_PITCH / max(1e-6, float(np.linalg.norm(v))))
            else:
                pts[i][1] = R_PITCH if y >= 0 else -R_PITCH

    gunmetal_links = []
    orange_mod_links = []
    orange_pins = []
    # Highlight Link 2 (top-center straightaway!) as the Burnt-Orange Modular Coupler Link so renders clearly show how easy coupling is!
    mod_idx = 2
    for i in range(n_links):
        p0, p1 = pts[i], pts[(i + 1) % n_links]
        ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
        if i == mod_idx:
            orange_mod_links.append(link_open_asm.rotate([0.0, 0.0, ang]).translate([float(p0[0]), float(p0[1]), 0.0]))
            orange_pins.append(w_cpin_asm.translate([float(p0[0]), float(p0[1]), 0.0]))
            orange_pins.append(w_cpin_asm.translate([float(p1[0]), float(p1[1]), 0.0]))
        elif i == (mod_idx - 1) % n_links:
            gunmetal_links.append(link_open_asm.rotate([0.0, 0.0, ang]).translate([float(p0[0]), float(p0[1]), 0.0]))
        else:
            gunmetal_links.append(link_asm.rotate([0.0, 0.0, ang]).translate([float(p0[0]), float(p0[1]), 0.0]))

    return m3d.Manifold.compose(gunmetal_links), m3d.Manifold.compose(orange_mod_links), m3d.Manifold.compose(orange_pins)


# ==============================================================================
# 5. v5 FULL-STROKE (8.5mm) + DUAL-BALANCED + SPINNER AXLE + SPROCKET QA GATE
# ==============================================================================
def run_v5_adversarial_qa_gate(
    w_rear: m3d.Manifold,
    w_front: m3d.Manifold,
    w_ratchet: m3d.Manifold,
    w_idler_nom: m3d.Manifold,
    w_front_sp_nom: m3d.Manifold,
    w_front_sp_rel: m3d.Manifold,
    w_rear_sp_nom: m3d.Manifold,
    w_rear_sp_rel: m3d.Manifold,
    w_bolt_local: m3d.Manifold,
    w_cap_local: m3d.Manifold,
    sp_stats: dict,
    cpin_stats: dict,
) -> dict:
    gate: dict = {"static_pairs_mm3": {}, "stroke_sweep_mm3": {}, "rotation_360_mm3": {}, "tread_sprocket_check": {}}

    w_bolt_R = w_bolt_local.translate([X_RIGHT, 0.0, 0.0])
    w_cap_R = w_cap_local.translate([X_RIGHT, 0.0, 0.0])
    w_bolt_L_nom = w_bolt_local.translate([X_LEFT_NOM, 0.0, 0.0])
    w_cap_L_nom = w_cap_local.translate([X_LEFT_NOM, 0.0, 0.0])

    # 1. Static zero-collision pairs (including Threaded Bolt vs Threaded Cap screwed 100% home!)
    static_pairs = [
        ("RearShell_vs_FrontShell", w_rear, w_front),
        ("RearShell_vs_FrontSpringNom", w_rear, w_front_sp_nom),
        ("FrontShell_vs_FrontSpringNom", w_front, w_front_sp_nom),
        ("RearShell_vs_FrontSpringRel", w_rear, w_front_sp_rel),
        ("FrontShell_vs_FrontSpringRel", w_front, w_front_sp_rel),
        ("RearShell_vs_RearSpringNom", w_rear, w_rear_sp_nom),
        ("FrontShell_vs_RearSpringNom", w_front, w_rear_sp_nom),
        ("RearShell_vs_RearSpringRel", w_rear, w_rear_sp_rel),
        ("BoltR_vs_CapR_ScrewedHome", w_bolt_R, w_cap_R),
        ("RearShell_vs_BoltR", w_rear, w_bolt_R),
        ("FrontShell_vs_BoltR", w_front, w_bolt_R),
        ("RearShell_vs_CapR", w_rear, w_cap_R),
        ("FrontShell_vs_CapR", w_front, w_cap_R),
        ("IdlerNom_vs_FrontSpringNom", w_idler_nom, w_front_sp_nom),
        ("IdlerNom_vs_RearSpringNom", w_idler_nom, w_rear_sp_nom),
        ("BoltLNom_vs_FrontSpringNom", w_bolt_L_nom, w_front_sp_nom),
        ("BoltLNom_vs_RearSpringNom", w_bolt_L_nom, w_rear_sp_nom),
        ("BoltLNom_vs_CapLNom", w_bolt_L_nom, w_cap_L_nom),
        ("IdlerNom_vs_BoltLNom", w_idler_nom, w_bolt_L_nom),
        ("Ratchet_vs_RearSpringNom", w_ratchet, w_rear_sp_nom),
    ]
    for name, a, b in static_pairs:
        vol = round(float((a ^ b).volume()), 5)
        gate["static_pairs_mm3"][name] = vol
        if vol > 0.01:
            raise RuntimeError(f"v5 QA FAIL: Static collision on {name}: {vol:.4f} mm^3!")

    # 2. Full 8.50 mm Live Tensioner Stroke Sweep (`X_left = -26.0 .. -17.5`, covering BOTH 18-link & 17-link!)
    w_idl_local = w_idler_nom.translate([-X_LEFT_NOM, 0.0, 0.0])
    max_idl_sh, max_bolt_sh, max_cap_sh, max_idl_rat, max_cap_cap = 0.0, 0.0, 0.0, 0.0, 0.0
    for xl in (-26.00, -24.07, -21.75, -19.07, -17.50):
        idl_x = w_idl_local.translate([xl, 0.0, 0.0])
        bolt_x = w_bolt_local.translate([xl, 0.0, 0.0])
        cap_x = w_cap_local.translate([xl, 0.0, 0.0])
        max_idl_sh = max(max_idl_sh, float((idl_x ^ w_rear).volume()), float((idl_x ^ w_front).volume()))
        max_bolt_sh = max(max_bolt_sh, float((bolt_x ^ w_rear).volume()), float((bolt_x ^ w_front).volume()))
        max_cap_sh = max(max_cap_sh, float((cap_x ^ w_rear).volume()), float((cap_x ^ w_front).volume()))
        max_idl_rat = max(max_idl_rat, float((idl_x ^ w_ratchet).volume()))
        max_cap_cap = max(max_cap_cap, float((cap_x ^ w_cap_R).volume()), float((bolt_x ^ w_bolt_R).volume()))

    gate["stroke_sweep_mm3"] = {
        "Idler_vs_Shells_8p5mm": round(max_idl_sh, 5),
        "BoltL_vs_Shells_8p5mm": round(max_bolt_sh, 5),
        "CapL_vs_Shells_8p5mm": round(max_cap_sh, 5),
        "Idler_vs_Ratchet_8p5mm": round(max_idl_rat, 5),
        "LeftCaps_vs_RightCaps_8p5mm": round(max_cap_cap, 5),
    }
    for k, v in gate["stroke_sweep_mm3"].items():
        if v > 0.01:
            raise RuntimeError(f"v5 QA FAIL: 8.5mm stroke collision on {k}: {v} mm^3!")

    # 3. Full 360-deg Dynamic Rotation Sweep (72 steps every 5 deg on BOTH Sprockets + BOTH Free-Spinning Axles!)
    w_rat_local = w_ratchet.translate([-X_RIGHT, 0.0, 0.0])
    spring_body_clip = m3d.Manifold.cube([68.0, 44.0, 40.0], True).translate([-25.8, 0.0, 14.0])  # X <= +8.20
    w_spring_body = w_front_sp_nom ^ spring_body_clip

    max_rat_sh, max_rat_bolt, max_rat_spb, max_idl_rot = 0.0, 0.0, 0.0, 0.0
    nose_vols = []
    for deg in range(0, 360, 5):
        rat_r = w_rat_local.rotate([0.0, 0.0, float(deg)]).translate([X_RIGHT, 0.0, 0.0])
        max_rat_sh = max(max_rat_sh, float((rat_r ^ w_rear).volume()), float((rat_r ^ w_front).volume()))
        max_rat_bolt = max(max_rat_bolt, float((rat_r ^ w_bolt_R).volume()))
        max_rat_spb = max(max_rat_spb, float((rat_r ^ w_spring_body).volume()))
        nose_vols.append(round(float((rat_r ^ w_front_sp_nom).volume()), 3))
        for xl_lim in (X_LEFT_MIN, X_LEFT_MAX):
            idl_r = w_idl_local.rotate([0.0, 0.0, float(deg)]).translate([xl_lim, 0.0, 0.0])
            bolt_lim = w_bolt_local.translate([xl_lim, 0.0, 0.0])
            max_idl_rot = max(max_idl_rot, float((idl_r ^ w_rear).volume()), float((idl_r ^ w_front).volume()), float((idl_r ^ bolt_lim).volume()))

    gate["rotation_360_mm3"] = {
        "Ratchet_vs_Shells_max": round(max_rat_sh, 5),
        "Ratchet_vs_BoltR_max": round(max_rat_bolt, 5),
        "Ratchet_vs_SpringBody_max": round(max_rat_spb, 5),
        "Idler_360_at_BothLimits_max": round(max_idl_rot, 5),
        "PawlNose_valley_min_mm3": min(nose_vols),
        "PawlNose_peak_max_mm3": max(nose_vols),
    }
    for k in ("Ratchet_vs_Shells_max", "Ratchet_vs_BoltR_max", "Ratchet_vs_SpringBody_max", "Idler_360_at_BothLimits_max"):
        if gate["rotation_360_mm3"][k] > 0.01:
            raise RuntimeError(f"v5 QA FAIL: 360-deg dynamic collision on {k}: {gate['rotation_360_mm3'][k]} mm^3!")
    if gate["rotation_360_mm3"]["PawlNose_peak_max_mm3"] < 2.0:
        raise RuntimeError(f"v5 QA FAIL: Pawl nose peak engagement too small: {gate['rotation_360_mm3']}!")

    # 4. Print-in-Place Tank Tread + 9-Tooth Sprocket Mesh + Positive Tooth-Lock + Z-Captivity Check!
    lk_pin = build_single_tank_link(include_pin=True)
    lk_next = lk_pin.translate([P_LINK, 0.0, 0.0])
    pip_ov = round(float((lk_pin ^ lk_next).volume()), 6)
    z_cap_up = round(float((lk_pin ^ lk_next.translate([0.0, 0.0, +1.2])).volume()), 2)
    z_cap_dn = round(float((lk_pin ^ lk_next.translate([0.0, 0.0, -1.2])).volume()), 2)

    lk_asm = lk_pin.translate([0.0, 0.0, -W_TREAD / 2])
    spr_zero = w_idl_local
    wrap_ov = 0.0
    for k in range(5):
        a0 = 0.5 * math.pi - 2.0 * math.pi * k / N_SPROCKET_TEETH
        a1 = 0.5 * math.pi - 2.0 * math.pi * (k + 1) / N_SPROCKET_TEETH
        q0 = np.array([R_PITCH * math.cos(a0), R_PITCH * math.sin(a0)])
        q1 = np.array([R_PITCH * math.cos(a1), R_PITCH * math.sin(a1)])
        ang = math.degrees(math.atan2(q1[1] - q0[1], q1[0] - q0[0]))
        wl = lk_asm.rotate([0.0, 0.0, ang]).translate([float(q0[0]), float(q0[1]), 0.0])
        wrap_ov = max(wrap_ov, float((spr_zero ^ wl).volume()))
        if k == 0:
            slip_lock = round(float((spr_zero ^ wl.translate([2.5, 0.0, 0.0])).volume()), 2)

    # Check Bolt-vs-Cap axial pull-out lock!
    pull_lock = round(float((w_bolt_local.translate([0.0, 0.0, -1.0]) ^ w_cap_local).volume()), 2)

    gate["tread_sprocket_check"] = {
        "pip_link_vs_next_mm3": pip_ov,
        "z_captive_up_mm3": z_cap_up,
        "z_captive_down_mm3": z_cap_dn,
        "wrapped_links_vs_9T_sprocket_mm3": round(wrap_ov, 6),
        "positive_tooth_lock_2p5mm_slip_mm3": slip_lock,
        "spinner_thread_pull_lock_mm3": pull_lock,
    }
    assert pip_ov < 1e-4, f"PiP links fused: {pip_ov}"
    assert wrap_ov < 0.01, f"Sprocket-tread clash: {wrap_ov}"
    assert slip_lock > 25.0, f"Weak tooth engagement: {slip_lock}"
    assert pull_lock > 10.0, f"Weak thread retention: {pull_lock}"
    assert abs(sp_stats["net_cocking_moment_Nmm"]) < 1e-4, f"Unbalanced tensioner moment: {sp_stats}"
    assert sp_stats["dual_tension_17link_Tough_N"] >= 3.5, f"17-link tension too weak: {sp_stats}"
    assert sp_stats["dual_tension_max_8p5mm_stress_Tough_MPa"] <= 42.0, f"Tensioner stress too high: {sp_stats}"
    assert sp_stats["right_clicker_F_PLA_Tough_N"] >= 1.8, f"Clicker force too weak: {sp_stats}"

    return gate


# ==============================================================================
# 6. NATIVE BAMBU STUDIO P2S MULTI-PLATE .3MF EXPORTER & LIVE SLICE VERIFIER
# ==============================================================================
def _load_p2s_project_settings() -> tuple[bytes, str]:
    drive_root = find_drive_root()
    models_root = drive_root / "04_MakerWorld_Models"
    preferred = [
        models_root / "MW_39AL_Winged_Demoness_Barbed_Vine_Bracer" / "06_Bambu_3MF_Profile" / "Winged_Demoness_Barbed_Vine_Bracer_Slim2p5mm_StrapSlots_mm.3mf",
        models_root / "MW_60_Flins_Lantern_Wall_Hook" / "05_Final_STL_Under500k" / "Flins_Lantern_Wall_Hook_1_SlideMount_Sconce_mm.3mf",
        models_root / "MW_66_Lumine_Inteyvat_Hair_Flowers" / "06_Bambu_3MF_Profile" / "Lumine_Inteyvat_Hair_Flowers_4Color_AMS_Profile.3mf",
    ]
    for cand in [p for p in preferred if p.exists()]:
        try:
            with zipfile.ZipFile(cand, "r") as zref:
                if "Metadata/project_settings.config" not in zref.namelist():
                    continue
                ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))
                cols = list(ps.get("filament_colour", []))
                if len(cols) < 3 or "P2S" not in str(ps.get("printer_model", "")):
                    continue
                cols[0] = "#2B2E33"
                cols[1] = "#D96623"
                cols[2] = "#7C858E"
                ps["filament_colour"] = cols
                ver = str(ps.get("version", "02.08.02.61"))
                ps["layer_height"] = "0.20"
                ps["initial_layer_print_height"] = "0.20"
                ps["wall_loops"] = "3"
                ps["sparse_infill_density"] = "20%"
                ps["sparse_infill_pattern"] = "gyroid"
                ps["enable_support"] = "0"
                ps["brim_type"] = "no_brim"
                return json.dumps(ps, indent=4).encode("utf-8"), ver
        except Exception:
            continue
    raise RuntimeError("No native 3+ filament Bambu Lab P2S .3mf template found on Google Drive!")


def export_verified_p2s_3mf(
    out_3mf: Path,
    plates: list[list[tuple[str, m3d.Manifold, float, float, int]]],
    plate_names: list[str],
    verify_with_bambu_cli: bool = True,
) -> dict:
    proj_bytes, bbl_ver = _load_p2s_project_settings()
    today_str = datetime.date.today().isoformat()
    plate_pitch = 307.2

    wrapper_objs_xml, build_xml, model_rels_xml = [], [], []
    ms_objects_xml, ms_plates_xml, ms_assemble_xml, cut_info_xml = [], [], [], []
    part_files: list[tuple[str, bytes]] = []
    fil_seq: dict = {}
    plate_summary = []

    file_idx, next_id, identify_id = 0, 1, 100
    for p_idx, items in enumerate(plates):
        ox, oy = (p_idx % 2) * plate_pitch, -(p_idx // 2) * plate_pitch
        placed_boxes, plate_instances_xml = [], []
        p_info = {"plate": p_idx + 1, "name": plate_names[p_idx], "parts": []}

        for name, man, cx, cy, extruder in items:
            m_obj = man.to_mesh()
            vs_raw = np.asarray(m_obj.vert_properties[:, :3], dtype=np.float64)
            ts_raw = np.asarray(m_obj.tri_verts, dtype=np.int32)
            vq = np.round(vs_raw * 100000.0).astype(np.int64)
            uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
            vs = uniq_vq.astype(np.float64) / 100000.0
            ts = inv[ts_raw].astype(np.int32)
            ts = ts[(ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])]

            bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
            mx, my, mz = 0.5 * (bb_min + bb_max)
            hx, hy, hz = 0.5 * (bb_max - bb_min)
            x0, x1, y0, y1 = cx - hx, cx + hx, cy - hy, cy + hy
            if x0 < 8.0 or x1 > 248.0 or y0 < 8.0 or y1 > 248.0:
                raise RuntimeError(f"3MF Plate {p_idx+1} OUT OF BOUNDS: {name} X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}]")
            for onm, ox0, oy0, ox1, oy1 in placed_boxes:
                if max(ox0 - x1, x0 - ox1) < 5.0 and max(oy0 - y1, y0 - oy1) < 5.0:
                    raise RuntimeError(f"3MF Plate {p_idx+1} OVERLAP (<5mm gap): {name} vs {onm}")
            placed_boxes.append((name, x0, y0, x1, y1))
            p_info["parts"].append({"name": name, "extruder": extruder})

            file_idx += 1
            part_id, obj_id = next_id, next_id + 1
            next_id += 2
            identify_id += 11
            part_uuid, obj_uuid, comp_uuid, item_uuid, ms_part_uuid = [str(uuid.uuid4()) for _ in range(5)]

            vc = vs - np.array([mx, my, mz], dtype=np.float64)
            v_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
            t_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts]
            rel_path = f"/3D/Objects/object_{file_idx}.model"
            part_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<model unit="millimeter" xml:lang="en-US" '
                'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
                'requiredextensions="p">\n'
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
                f'  <object id="{part_id}" p:UUID="{part_uuid}" type="model">\n   <mesh>\n'
                '    <vertices>\n' + "\n".join(v_lines) + '\n    </vertices>\n'
                '    <triangles>\n' + "\n".join(t_lines) + '\n    </triangles>\n'
                '   </mesh>\n  </object>\n </resources>\n</model>\n'
            )
            part_files.append((rel_path.lstrip("/"), part_xml.encode("utf-8")))
            model_rels_xml.append(f' <Relationship Target="{rel_path}" Id="rel-{file_idx}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>')
            wrapper_objs_xml.append(
                f'  <object id="{obj_id}" p:UUID="{obj_uuid}" type="model">\n   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{comp_uuid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                '   </components>\n  </object>'
            )
            wx, wy, wz = ox + cx, oy + cy, hz
            build_xml.append(f'  <item objectid="{obj_id}" p:UUID="{item_uuid}" transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" printable="1"/>')

            extra_meta = ""
            if any(tok in name for tok in ("Spring", "Bolt", "Cap", "Coupler")):
                extra_meta = '    <metadata key="wall_loops" value="6"/>\n    <metadata key="sparse_infill_density" value="100%"/>\n'
            elif "Tank_Tread" in name:
                extra_meta = '    <metadata key="wall_loops" value="4"/>\n    <metadata key="outer_wall_speed" value="140"/>\n'

            n_faces = len(ts)
            ms_objects_xml.append(
                f'  <object id="{obj_id}">\n'
                f'    <metadata key="name" value="{xml_escape(name)}"/>\n'
                f'    <metadata key="extruder" value="{extruder}"/>\n{extra_meta}'
                f'    <metadata face_count="{n_faces}"/>\n'
                f'    <part id="{part_id}" subtype="normal_part" uuid="{ms_part_uuid}">\n'
                f'      <metadata key="name" value="{xml_escape(name)}.stl"/>\n'
                f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{xml_escape(name)}.stl"/>\n'
                f'      <metadata key="source_object_id" value="0"/>\n      <metadata key="source_volume_id" value="0"/>\n'
                f'      <metadata key="source_offset_x" value="{mx:.5f}"/>\n      <metadata key="source_offset_y" value="{my:.5f}"/>\n      <metadata key="source_offset_z" value="{mz:.5f}"/>\n'
                f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>\n  </object>'
            )
            plate_instances_xml.append(
                f'    <model_instance>\n      <metadata key="object_id" value="{obj_id}"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="{identify_id}"/>\n    </model_instance>'
            )
            ms_assemble_xml.append(f'   <assemble_item object_id="{obj_id}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" offset="0 0 0" />')
            ms_assemble_xml.append(f'   <assemble_item object_id="{obj_id}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />')
            cut_info_xml.append(f' <object id="{obj_id}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>')

        ms_plates_xml.append(
            f'  <plate>\n    <metadata key="plater_id" value="{p_idx + 1}"/>\n    <metadata key="plater_name" value="{xml_escape(plate_names[p_idx])}"/>\n'
            '    <metadata key="locked" value="false"/>\n    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            + "\n".join(plate_instances_xml) + '\n  </plate>'
        )
        fil_seq[f"plate_{p_idx + 1}"] = {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}
        plate_summary.append(p_info)

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today_str}</metadata>\n <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today_str}</metadata>\n <metadata name="Title">{xml_escape(out_3mf.stem)}</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + '\n </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + '\n </build>\n</model>\n'
    )
    root_rels_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'
    model_rels_doc = '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n' + "\n".join(model_rels_xml) + '\n</Relationships>\n'
    ct_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n <Default Extension="png" ContentType="image/png"/>\n <Default Extension="config" ContentType="text/xml"/>\n <Default Extension="json" ContentType="application/json"/>\n <Default Extension="xml" ContentType="text/xml"/>\n</Types>\n'
    ms_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(ms_objects_xml) + "\n" + "\n".join(ms_plates_xml) + "\n  <assemble>\n" + "\n".join(ms_assemble_xml) + "\n  </assemble>\n</config>\n"
    slice_info_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n    <header_item key="X-BBL-Client-Type" value="slicer"/>\n    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n  </header>\n</config>\n'
    cut_xml = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n'

    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    cli_verified = False
    bambu_exe = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
    with tempfile.TemporaryDirectory() as td:
        staged = Path(td) / "staged.3mf"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            zout.writestr("[Content_Types].xml", ct_xml)
            zout.writestr("_rels/.rels", root_rels_xml)
            zout.writestr("3D/3dmodel.model", model_xml)
            zout.writestr("3D/_rels/3dmodel.model.rels", model_rels_doc)
            for rel_p, b_xml in part_files:
                zout.writestr(rel_p, b_xml)
            zout.writestr("Metadata/project_settings.config", proj_bytes)
            zout.writestr("Metadata/model_settings.config", ms_xml)
            zout.writestr("Metadata/slice_info.config", slice_info_xml)
            zout.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
            zout.writestr("Metadata/cut_information.xml", cut_xml)

        final_src = staged
        if verify_with_bambu_cli and bambu_exe.exists():
            norm_3mf = Path(td) / "bambu_native.3mf"
            res = subprocess.run([str(bambu_exe), "--export-3mf", str(norm_3mf), str(staged)], capture_output=True, text=True)
            combo = (res.stdout or "") + "\n" + (res.stderr or "")
            if res.returncode != 0 or not norm_3mf.exists() or "invalid config" in combo.lower():
                raise RuntimeError(f"Bambu Studio CLI rejected {out_3mf.name}: rc={res.returncode}\n{combo}")
            final_src = norm_3mf
            cli_verified = True
            print(f"  [Bambu CLI VERIFIED] {out_3mf.name} passed bambu-studio.exe --export-3mf (rc=0, {len(plates)} plates)!")

        tmp_dest = out_3mf.with_suffix(".tmp.3mf")
        tmp_dest.write_bytes(final_src.read_bytes())
        tmp_dest.replace(out_3mf)

    return {"file": out_3mf.name, "plates": plate_summary, "bambu_cli_verified": cli_verified}


# ==============================================================================
# 7. MAIN v5 BUILD ENTRYPOINT
# ==============================================================================
def main() -> None:
    t0 = time.time()
    drive_root = find_drive_root()
    proj_dir = drive_root / "04_MakerWorld_Models" / "MW_97_Armored_Chainmail_Tread_Roller_Fidget"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    work_dir = proj_dir / "04_Blender_Working"
    bmf_dir = proj_dir / "06_Bambu_3MF_Profile"
    for d in (stl_dir, work_dir, bmf_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Archive superseded v4 Chainmail STLs cleanly out of 05_Final_STL_Under500k/!
    sup_v4 = work_dir / "_Superseded_v4_Chainmail"
    for old_f in list(stl_dir.glob("*.stl")):
        sup_v4.mkdir(parents=True, exist_ok=True)
        old_f.replace(sup_v4 / old_f.name)

    print(f"[MW_97 v5] Building Armored Tank-Tread Spinner Fidget in {proj_dir} ...")

    w_rear, p_rear = build_01_chassis_rear_armor_shell()
    w_front, p_front = build_02_chassis_front_window_shell()
    w_ratchet, p_ratchet = build_03_ratchet_drive_sprocket()
    w_idler_nom, p_idler = build_04_idler_tension_sprocket()
    (w_front_sp_nom, w_front_sp_rel, p_front_sp, w_rear_sp_nom, w_rear_sp_rel, p_rear_sp, sp_stats) = build_05_balanced_springs(
        t_tension=1.02, t_click=1.24, label="Standard_v5_PLA_Tough"
    )
    (_, _, p_front_sp_soft, _, _, p_rear_sp_soft, sp_soft_stats) = build_05_balanced_springs(
        t_tension=0.90, t_click=1.10, label="Soft_v5_PLA_Tough"
    )
    w_bolt_local, p_bolt, w_cap_local, p_cap, axle_stats = build_06_spinner_axle_bolt_and_cap()
    p_tread_strip, p_mod_links, tread_stats = build_07_tank_tread_strip_and_modular()
    w_cpin, p_cpin_single, p_cpin_6, cpin_stats = build_08_track_coupler_pins()

    print(f"  [Dual 8.5mm Spring Std]  {sp_stats}")
    print(f"  [Dual 8.5mm Spring Soft] {sp_soft_stats}")
    print(f"  [Spinner Axle & Caps]    {axle_stats}")
    print(f"  [Tank Tread 17+2]        {tread_stats}")
    print(f"  [Track Coupler Pins x6]  {cpin_stats}")

    print("[MW_97 v5] Running adversarial static, 8.5mm live-stroke, 360-deg, sprocket-mesh & thread QA gate ...")
    gate = run_v5_adversarial_qa_gate(
        w_rear, w_front, w_ratchet, w_idler_nom,
        w_front_sp_nom, w_front_sp_rel, w_rear_sp_nom, w_rear_sp_rel,
        w_bolt_local, w_cap_local, sp_stats, cpin_stats,
    )
    print(f"  [PASS] Static pairs (20):  {all(v <= 0.01 for v in gate['static_pairs_mm3'].values())}")
    print(f"  [PASS] 8.5mm stroke:       {gate['stroke_sweep_mm3']}")
    print(f"  [PASS] 360-deg sweep:      {gate['rotation_360_mm3']}")
    print(f"  [PASS] Tread + Sprocket:   {gate['tread_sprocket_check']}")

    parts_export = [
        ("01_Chassis_Rear_Armor_Shell_x1.stl", p_rear, 1),
        ("02_Chassis_Front_Window_Shell_x1.stl", p_front, 1),
        ("03_Ratchet_Drive_Sprocket_x1.stl", p_ratchet, 1),
        ("04_Idler_Tension_Sprocket_x1.stl", p_idler, 1),
        ("05_Front_Dual_Action_Spring_x1.stl", p_front_sp, 1),
        ("05b_Front_Dual_Action_Spring_Soft_x1.stl", p_front_sp_soft, 1),
        ("05c_Rear_Tensioner_Spring_x1.stl", p_rear_sp, 1),
        ("05d_Rear_Tensioner_Spring_Soft_x1.stl", p_rear_sp_soft, 1),
        ("06a_Spinner_Axle_Bolt_x2.stl", p_bolt, 1),
        ("06b_Spinner_Grip_Cap_x2.stl", p_cap, 1),
        ("07_Tank_Tread_Belt_17Link_PiP_x1.stl", p_tread_strip, N_PIP_LINKS),
        ("07b_Tank_Tread_Modular_Link_x2.stl", p_mod_links, 2),
        ("08_Track_Coupler_Pins_x6.stl", p_cpin_6, 6),
    ]

    report = {
        "project": "MW_97_Armored_Chainmail_Tread_Roller_Fidget",
        "version": "v5_armored_tank_tread_spinner",
        "dual_spring_standard": sp_stats,
        "dual_spring_soft": sp_soft_stats,
        "spinner_axles": axle_stats,
        "tank_tread": tread_stats,
        "coupler_pins": cpin_stats,
        "qa_gate": gate,
        "parts": {},
    }

    for fname, man, exp_islands in parts_export:
        real_comps = [c for c in man.decompose() if c.volume() > 0.01]
        n_isl = len(real_comps)
        aud = write_manifold_stl(man, stl_dir / fname, header_text=f"CosplayDad3D MW97v5 {fname}")
        aud["islands"] = n_isl
        aud["expected_islands"] = exp_islands
        report["parts"][fname] = aud
        ok_z = abs(aud["bbox_min"][2]) < 0.02
        ok_isl = (n_isl == exp_islands)
        status = "PASS" if (aud["is_closed_manifold"] and ok_isl and ok_z) else "FAIL"
        print(f"  [{status}] {fname:42s} | tris={aud['triangles']:6d} | size={aud['size_mm']} | vol={aud['volume_cm3']:5.2f}cm3 | isl={n_isl}/{exp_islands}")
        if status != "PASS":
            raise RuntimeError(f"v5 STL audit FAILED on {fname}: {aud}")

    # Export World-Space Assembled Meshes for Blender 5.2 Cycles!
    print("[MW_97 v5] Exporting world-space assembled & 18-link wrapped tank-tread meshes to 04_Blender_Working/ ...")
    w_bolt_R = w_bolt_local.translate([X_RIGHT, 0.0, 0.0])
    w_cap_R = w_cap_local.translate([X_RIGHT, 0.0, 0.0])
    w_bolt_L = w_bolt_local.translate([X_LEFT_NOM, 0.0, 0.0])
    w_cap_L = w_cap_local.translate([X_LEFT_NOM, 0.0, 0.0])
    w_tread_gunmetal, w_tread_orange_mod, w_tread_orange_pins = build_wrapped_tank_tread_for_render()

    for wname, wman in [
        ("W_01_Chassis_Rear_Armor_Shell.stl", w_rear),
        ("W_02_Chassis_Front_Window_Shell.stl", w_front),
        ("W_03_Ratchet_Drive_Sprocket.stl", w_ratchet),
        ("W_04_Idler_Tension_Sprocket.stl", w_idler_nom),
        ("W_05_Front_Dual_Action_Spring.stl", w_front_sp_nom),
        ("W_05c_Rear_Tensioner_Spring.stl", w_rear_sp_nom),
        ("W_06a_Spinner_Axle_Bolt_L.stl", w_bolt_L),
        ("W_06a_Spinner_Axle_Bolt_R.stl", w_bolt_R),
        ("W_06b_Spinner_Grip_Cap_L.stl", w_cap_L),
        ("W_06b_Spinner_Grip_Cap_R.stl", w_cap_R),
        ("W_07_Tank_Tread_Wrapped_Gunmetal.stl", w_tread_gunmetal),
        ("W_07b_Modular_Link_Wrapped_Orange.stl", w_tread_orange_mod),
        ("W_08_Coupler_Pins_Wrapped_Orange.stl", w_tread_orange_pins),
        ("W_07b_Single_Modular_Link.stl", build_single_tank_link(include_pin=False)),
        ("W_08_Single_Coupler_Pin.stl", p_cpin_single),
    ]:
        write_manifold_stl(wman, work_dir / wname, header_text=f"CosplayDad3D MW97v5 World {wname}")

    # Pack Native Bambu Studio P2S `.3mf` Profiles (v5!)
    plate1_charcoal = [
        ("01_Chassis_Rear_Armor_Shell", p_rear, 82.0, 128.0, 1),
        ("02_Chassis_Front_Window_Shell", p_front, 174.0, 128.0, 1),
    ]
    plate2_orange = [
        ("03_Ratchet_Drive_Sprocket", p_ratchet, 70.0, 74.0, 2),
        ("04_Idler_Tension_Sprocket", p_idler, 118.0, 74.0, 2),
        ("06a_Spinner_Axle_Bolt_1", p_bolt, 162.0, 74.0, 2),
        ("06a_Spinner_Axle_Bolt_2", p_bolt, 198.0, 74.0, 2),
        ("05_Front_Dual_Action_Spring", p_front_sp, 86.0, 132.0, 2),
        ("05c_Rear_Tensioner_Spring", p_rear_sp, 148.0, 132.0, 2),
        ("06b_Spinner_Grip_Cap_1", p_cap, 196.0, 132.0, 2),
        ("06b_Spinner_Grip_Cap_2", p_cap, 196.0, 172.0, 2),
        ("08_Track_Coupler_Pins_x6", p_cpin_6, 118.0, 182.0, 2),
    ]
    plate3_tread = [
        ("07_Tank_Tread_Belt_17Link_PiP", p_tread_strip, 110.0, 128.0, 3),
        ("07b_Tank_Tread_Modular_Link_x2", p_mod_links, 196.0, 128.0, 3),
    ]

    info_3p = export_verified_p2s_3mf(
        bmf_dir / "MW_97_Armored_Tank_Tread_Spinner_P2S_3Plate.3mf",
        [plate1_charcoal, plate2_orange, plate3_tread],
        plate_names=[
            "Plate 1 - Matte Charcoal L-Beam Chassis Shells",
            "Plate 2 - Burnt Orange Sprockets + Spinner Axles + Springs",
            "Plate 3 - Armored Print-in-Place Tank Tread (17+2 Links)",
        ],
    )

    plate_all = [
        ("07_Tank_Tread_Belt_17Link_PiP", p_tread_strip, 68.0, 140.0, 1),
        ("07b_Tank_Tread_Modular_Link_x2", p_mod_links, 48.0, 214.0, 1),
        ("08_Track_Coupler_Pins_x6", p_cpin_6, 68.0, 62.0, 1),
        ("01_Chassis_Rear_Armor_Shell", p_rear, 168.0, 56.0, 1),
        ("02_Chassis_Front_Window_Shell", p_front, 168.0, 108.0, 1),
        ("03_Ratchet_Drive_Sprocket", p_ratchet, 148.0, 160.0, 1),
        ("04_Idler_Tension_Sprocket", p_idler, 194.0, 160.0, 1),
        ("05_Front_Dual_Action_Spring", p_front_sp, 118.0, 214.0, 1),
        ("05c_Rear_Tensioner_Spring", p_rear_sp, 182.0, 214.0, 1),
        ("06a_Spinner_Axle_Bolt_1", p_bolt, 232.0, 56.0, 1),
        ("06a_Spinner_Axle_Bolt_2", p_bolt, 232.0, 94.0, 1),
        ("06b_Spinner_Grip_Cap_1", p_cap, 232.0, 134.0, 1),
        ("06b_Spinner_Grip_Cap_2", p_cap, 232.0, 174.0, 1),
    ]
    info_1p = export_verified_p2s_3mf(
        bmf_dir / "MW_97_Armored_Tank_Tread_Spinner_P2S_1Plate_QuickPrint.3mf",
        [plate_all],
        plate_names=["Plate 1 - Single-Color Quick Print (Zero AMS Swaps)"],
    )

    # Also archive old v4 chainmail .3mf filenames out of 06_Bambu_3MF_Profile & MakerWorld_Ready so zero stale files confuse Kevin!
    for old_dir in (bmf_dir, proj_dir / "MakerWorld_Ready"):
        if old_dir.exists():
            for old_3mf in old_dir.glob("MW_97_Armored_Chainmail_Tread_Roller_*.3mf"):
                sup_v4.mkdir(parents=True, exist_ok=True)
                old_3mf.replace(sup_v4 / old_3mf.name)

    report["bambu_3mfs"] = [info_3p, info_1p]
    (work_dir / "mw97_qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[MW_97 v5] FULL TANK-TREAD SPINNER BUILD + QA GATE + BAMBU P2S 3MFs COMPLETE in {time.time() - t0:.2f}s!")


if __name__ == "__main__":
    main()
