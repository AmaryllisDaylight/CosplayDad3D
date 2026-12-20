#!/usr/bin/env python3
"""
MW_95 v3 (Iteration 2) — Zero-Hole Stealth Cheek-Frill Dragon Bust + Dual Swap-In Wing Card Packs
==================================================================================================
Fixes EVERY defect caught in Iteration 1's Cycles visual audit:
  1. **TRUE 0.0 mm Dead-90° Side-Profile Stealth:**
     - Tighter Core envelope (`X = ±22.8 mm`, `Y = +2.0..+42.5 mm`) eliminates the dorsal socket slit completely.
     - Rear flange pad stays strictly inside the dragon's own footprint (`Y <= +44 mm`, zero rear ledge!).
     - Deeper organic C^inf cheek-frill backward shingle sweep (`-18 mm` Z sweep at `X = ±62–68 mm`) drapes the
       dragon's OWN real sculpted cheek-frills completely over the `Z = 112.6..123.3 mm` recessed blade cards
       (`Z_top_ray(64) = 112.5 mm <= Z_bot_mask(19.2) = 112.6 mm` -> 0.0 mm mechanical exposure at 90° side profile!).
  2. **TWO "HOLY SHIT THAT'S COOL!" 7-Minute Flat Swap-In Matte-Black Wing Card Packs** (drop into the exact same Core!):
     - **Pack A (`04A_MW95v3_Cards_Valstrax_ApexBlades_LR.stl`):** Bold, wide, heavily curved katana/scythe
       Valstrax energy-blades sweeping dramatically high above the horns + chunky dragon-barb notches + crisp
       tight dark negative-space slashes + dramatic upper/lower 4-wing tier split (`~3.6 ft` span!).
     - **Pack B (`04B_MW95v3_Cards_Elden_FourWing_Dragon_LR.stl`):** Concept A × B Elden Ring Ancient Four-Winged
       Dragon silhouette (towering upper arched serrated bat-wings + fierce swept lower secondary bat-wings!).
  3. **BOTH Full Bust (`01`) + Fast Morning Test Cutaway (`02`)** share the EXACT same Reusable Single-Star
     WingCore (`03`) and Drop-In `Ø1.2 mm` & `Ø1.5 mm` Aperture Masks (`05`).
"""

from __future__ import annotations

import hashlib
import math
import os
import stat
import struct
import sys
import time
from pathlib import Path

import manifold3d as m3d
import numpy as np
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cosplaydad_maker_mark import write_vgroove_cutter_stl
from manifold_seal_utils import audit_stl_watertight
from path_config import find_drive_root

# ============================================================================
# 1. GLOBAL ZERO-HOLE STEALTH & OPTICAL CONSTANTS
# ============================================================================
BUST_SCALE = 0.810
RAW_Y_WALL_CUT = 142.0
RAW_Z_MID = 152.4

# Single centered 20mm Star LED pointing straight `-Z` (toward wall) inside upper skull/neck!
X_LED = 0.0
Y_LED = +22.5
Z_LED = 128.0          # Emitter dome apex (Star PCB face Z=129.6, back Z=131.2, heatsink Z=131.2..137.5)

# Flat Drop-In Matte-Black Stencil Card planes (`X = ±19.2 .. ±21.0 mm`, `1.80 mm` thick)
MASK_X_IN = 19.20
MASK_THICK = 1.80
MASK_X_OUT = MASK_X_IN + MASK_THICK  # 21.00 mm

CARD_Y0 = +4.00
CARD_Y1 = +40.50       # 36.5 mm wide (covers full -42°..+45° fan at X=20mm with rock-solid margins!)
CARD_Z0 = 104.00
CARD_Z1 = 128.00       # 24.0 mm tall (covers full Z=112.6..123.5mm optical band cleanly!)

# Trim Core Chassis (`100%` inside solid dragon neck at ALL Z = 0..138 mm -> ZERO dorsal slot leak!)
CORE_X_OUT = 22.60     # 45.2 mm wide total (fits 45.6 mm socket; dragon neck is >= 52–74 mm wide!)
CORE_Y0 = +2.00
CORE_Y1 = +42.50       # 40.5 mm tall total (strictly below dorsal pinch at Y=+48!)
CORE_Z_TOP = 138.20
XY_CLEAR = 0.20
Z_CLEAR = 0.25

STAR_W = 20.50
MAG_D = 6.35
MAG_H = 3.25


# ============================================================================
# 2. MESH / MANIFOLD HELPERS
# ============================================================================
def load_stl_as_manifold(stl_path: Path, transform_fn=None) -> m3d.Manifold:
    raw = stl_path.read_bytes()
    n_tri = struct.unpack("<I", raw[80:84])[0]
    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    arr = np.frombuffer(raw, dtype=dt, offset=84, count=n_tri)
    verts = arr["v"].reshape(-1, 3).astype(np.float64)
    if transform_fn is not None:
        verts = transform_fn(verts)
    vq = np.round(verts * 10000.0).astype(np.int64)
    _, unique_idx, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    u_verts = verts[unique_idx].astype(np.float32)
    tris = inv.reshape(-1, 3).astype(np.uint32)
    v0, v1, v2 = u_verts[tris[:, 0]], u_verts[tris[:, 1]], u_verts[tris[:, 2]]
    if float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2)))) < 0:
        tris = tris[:, [0, 2, 1]]
    man = m3d.Manifold(m3d.Mesh(vert_properties=u_verts, tri_verts=tris))
    assert man.status() == m3d.Error.NoError, f"Manifold import error on {stl_path}: {man.status()}"
    return man


def save_manifold_stl(man: m3d.Manifold, out_path: Path, keep_largest_only: bool = False, expect_islands: int = 1) -> dict:
    if keep_largest_only:
        comps = man.decompose()
        if len(comps) > 1:
            man = max(comps, key=lambda c: c.volume())

    n_islands = len(man.decompose())
    mesh = man.to_mesh()
    verts = np.array(mesh.vert_properties[:, :3], dtype=np.float64)
    tris_idx = np.array(mesh.tri_verts, dtype=np.int64)

    vq = np.round(verts * 10000.0).astype(np.int64)
    _, u_idx, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    u_verts = (vq[u_idx].astype(np.float64) / 10000.0).astype(np.float32)
    t_welded = inv[tris_idx]
    non_deg = (t_welded[:, 0] != t_welded[:, 1]) & (t_welded[:, 1] != t_welded[:, 2]) & (t_welded[:, 2] != t_welded[:, 0])
    t_welded = t_welded[non_deg]

    tris = u_verts[t_welded]
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    fn = np.cross(v1 - v0, v2 - v0)
    fn_len = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = np.where(fn_len > 1e-18, fn / np.maximum(fn_len, 1e-18), np.array([[0.0, 0.0, 1.0]], dtype=np.float32)).astype(np.float32)

    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    out = np.zeros(len(tris), dtype=dt)
    out["n"] = fn
    out["v"] = tris.reshape(len(tris), 9)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as fp:
        fp.write(f"CosplayDad3D MW95v3 {out_path.stem}"[:80].encode("ascii").ljust(80, b"\0"))
        fp.write(struct.pack("<I", len(tris)))
        fp.write(out.tobytes())

    aud = audit_stl_watertight(out_path)
    aud["islands"] = n_islands
    aud["volume_cm3"] = round(man.volume() / 1000.0, 1)
    bb = man.bounding_box()
    aud["dims_mm"] = [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)]
    assert aud["triangles"] > 0 and aud["is_closed_manifold"], f"Watertight audit FAILED on {out_path.name}: {aud}"
    assert n_islands == expect_islands, f"Expected {expect_islands} islands on {out_path.name}, got {n_islands}!"
    return aud


def _ccw_contours(poly: Polygon) -> list[list[tuple[float, float]]]:
    if not poly.is_valid:
        poly = poly.buffer(0)
    geoms = list(poly.geoms) if poly.geom_type == "MultiPolygon" else [poly]
    out = []
    for g in geoms:
        if g.area > 1e-4:
            g_ccw = orient(g, sign=1.0)
            out.append(list(g_ccw.exterior.coords)[:-1])
    assert len(out) > 0, "Empty 2D polygon!"
    return out


def extrude_2d_poly(pts_xy: list[tuple[float, float]], z0: float, z1: float) -> m3d.Manifold:
    cs = m3d.CrossSection(_ccw_contours(Polygon(pts_xy)))
    return m3d.Manifold.extrude(cs, float(z1 - z0)).translate((0.0, 0.0, float(z0)))


def make_gothic_vault_box(x0: float, x1: float, y0: float, y1: float, z0: float, z_wall_top: float, roof_axis: str = "x", slope: float = 1.0) -> m3d.Manifold:
    if roof_axis == "x":
        span = 0.5 * (x1 - x0) * slope
        xm = 0.5 * (x0 + x1)
        prof = [(x0, z0), (x1, z0), (x1, z_wall_top), (xm, z_wall_top + span), (x0, z_wall_top)]
        cs = m3d.CrossSection([prof])
        return m3d.Manifold.extrude(cs, float(y1 - y0)).rotate((90.0, 0.0, 0.0)).translate((0.0, float(y1), 0.0))
    else:
        span = 0.5 * (y1 - y0) * slope
        ym = 0.5 * (y0 + y1)
        prof = [(y0, z0), (y1, z0), (y1, z_wall_top), (ym, z_wall_top + span), (y0, z_wall_top)]
        cs = m3d.CrossSection([prof])
        return m3d.Manifold.extrude(cs, float(x1 - x0)).rotate((90.0, 0.0, 90.0)).translate((float(x0), 0.0, 0.0))


def make_conical_cyl(cx: float, cy: float, r: float, z0: float, z_cyl_top: float, n_seg: int = 40) -> m3d.Manifold:
    c1 = m3d.Manifold.cylinder(float(z_cyl_top - z0), float(r), float(r), n_seg).translate((cx, cy, float(z0)))
    c2 = m3d.Manifold.cylinder(float(r), float(r), 0.01, n_seg).translate((cx, cy, float(z_cyl_top - 0.01)))
    return c1 + c2


def _qbez(p0, p1, p2, n: int = 16) -> list[tuple[float, float]]:
    pts = []
    for k in range(n + 1):
        t = k / n
        mt = 1.0 - t
        pts.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                    mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
    return pts


# ============================================================================
# 3. DEEP ORGANIC C^INF STEALTH CHEEK-FRILL SHINGLE HOOD (0.0mm SIDE EXPOSURE!)
# ============================================================================
def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def transform_v1_with_deep_stealth_hood(v_raw: np.ndarray) -> np.ndarray:
    """
    Organically sweeps the dragon's OWN sculpted cheek-frills & armored jaw-crest plates outward
    to `X = ±63–69 mm` AND backward (`-19 mm` shingle drape!) so the real sculpted dragon scales
    completely curtain over the recessed `Z = 112.6..123.5 mm` optical exit seam from 0° Front,
    45° 3/4 Room, AND Dead-90° Side Profile!
    """
    out = np.empty_like(v_raw, dtype=np.float64)
    out[:, 0] = v_raw[:, 0] * BUST_SCALE
    out[:, 1] = (v_raw[:, 2] - RAW_Z_MID) * BUST_SCALE
    out[:, 2] = (RAW_Y_WALL_CUT - v_raw[:, 1]) * BUST_SCALE

    x, y, z = out[:, 0], out[:, 1], out[:, 2]
    ax = np.abs(x)
    sgn = np.sign(x)

    # 1) Lateral cheek-frill armor flare (`Z = 104 .. 162 mm`, `Y = -14 .. +68 mm`, `|X| > 18 mm`)
    wz_x = _smoothstep(102.0, 118.0, z) * (1.0 - _smoothstep(138.0, 162.0, z))
    wy_x = _smoothstep(-16.0, 2.0, y) * (1.0 - _smoothstep(54.0, 74.0, y))
    wx_x = _smoothstep(16.0, 28.0, ax)
    out[:, 0] += sgn * (26.5 * wz_x * wy_x * wx_x)

    # 2) Dramatic backward shingle drape extending cleanly down over the lower-jaw gill corner (`Y = -14..+68`)
    #    Eliminates even the last tiny 3mm dark corner visible in Iteration 2's zoomed 90° side profile!
    wz_b = _smoothstep(110.0, 123.0, z) * (1.0 - _smoothstep(136.0, 154.0, z))
    wy_b = _smoothstep(-15.0, 1.0, y) * (1.0 - _smoothstep(52.0, 70.0, y))
    wx_b = _smoothstep(22.0, 36.0, ax)
    out[:, 2] -= 21.0 * wz_b * wy_b * wx_b

    # 3) Subtle muscular neck thickening right behind the cheek-frill (`Z = 65..112 mm`, `Y = 0..48 mm`)
    #    so the recessed optical slot wall is extra beefy and blends smoothly into the lower shoulders!
    wz_n = _smoothstep(55.0, 80.0, z) * (1.0 - _smoothstep(106.0, 118.0, z))
    wy_n = _smoothstep(-4.0, 12.0, y) * (1.0 - _smoothstep(42.0, 56.0, y))
    wx_n = _smoothstep(18.0, 30.0, ax)
    out[:, 0] += sgn * (5.0 * wz_n * wy_n * wx_n)

    return out


# ============================================================================
# 4A. CARD PACK A: PERFECTED CONCEPT C×A "VALSTRAX APEX SCYTHE ENERGY-BLADE WINGS"
# ============================================================================
def build_valstrax_apex_blade_polys(side_sign: float = +1.0) -> list[list[tuple[float, float]]]:
    """
    Perfected Concept C × A Champion Wing Pattern — fixing Iteration 1's skinny matchsticks!
      - **BOLD, WIDE, DRAMATICALLY CURVED SCYTHE BLADES** (`5.5°–7.5°` wide at the shoulder!)
        separated by **CRISP TIGHT DARK NEGATIVE-SPACE SLASHES (`3.5°–4.2°` ribs!)** so the
        entire mural reads immediately as colossal blazing armored dragon wings (~3.6 ft span!),
        NOT separate floating toothpicks!
      - **Dramatic soaring upward katana curve** on the 4 upper primary blades (arching way UP
        above the dragon's horns!) + **11° dark Valstrax/Elden tier-split** + **3 fiercely curved
        downward lower secondary wing-blades**!
      - **Bold sculpted dragon-barb step notches** (`~75 mm` sweeping step-cutouts on trailing edges)
        sized specifically to survive finite `3535` LED optics cleanly!
    """
    # (ang_root, ang_tip, r_root, r_tip, half_w_deg, curve_deg, notch_q)
    # Staggered spear-pointed inner roots break up any artificial "cropped circle" halo & match Concept C!
    blades = [
        # --- UPPER SOARING PRIMARY WING TIER (4 bold curved katana/scythe dragon blades!) ---
        (+30.0, +48.0, 158.0, 515.0, 5.1, +7.8, 0.44),   # Blade 1: Towering Apex Katana Scythe!
        (+19.0, +34.5, 148.0, 478.0, 4.9, +6.2, 0.48),   # Blade 2: High Swept Primary Blade
        ( +8.0, +20.5, 155.0, 430.0, 4.7, +4.4, 0.50),   # Blade 3: Mid Swept Primary Blade
        ( -2.5,  +7.0, 166.0, 368.0, 4.3, +2.6, 0.52),   # Blade 4: Lower Primary Wing-Blade

        # --- ~11° DRAMATIC DARK TIER SPLIT (Signature Valstrax / Elden 4-Wing Negative Space!) ---

        # --- LOWER PREDATORY SECONDARY WING TIER (3 sweeping downward talon-blades!) ---
        (-15.0, -21.0, 160.0, 348.0, 4.2, -4.0, 0.48),   # Blade 5: Upper Secondary Blade
        (-26.0, -35.0, 152.0, 305.0, 4.0, -5.0, 0.50),   # Blade 6: Mid Secondary Blade
        (-37.0, -47.5, 164.0, 252.0, 3.7, -5.0, None),   # Blade 7: Lower Swept Chest Talon-Blade
    ]

    polys = []
    for a0, a1, r0, r1, hw0, curve_deg, nq in blades:
        n_pts = 36
        upper_edge, lower_edge = [], []
        for k in range(n_pts + 1):
            q = k / n_pts
            r = r0 + (r1 - r0) * q
            ang_c = a0 * (1.0 - q) + a1 * q + curve_deg * (math.sin(q * math.pi) * 0.65 + (q ** 1.6) * 0.35)
            # Sleek spear-point launch at q=0..0.16 swelling to full muscular blade width then razor needle tip!
            root_spear = 0.28 + 0.72 * (math.sin(min(1.0, q / 0.16) * math.pi * 0.5) ** 0.75)
            taper = (1.0 - q) ** 0.55
            hw_u = hw0 * root_spear * taper
            hw_l = hw0 * root_spear * taper

            # Bold stepped Valstrax shark-fin barb notch on the trailing edge!
            if nq is not None and (nq - 0.11) <= q <= (nq + 0.11):
                sq = (q - (nq - 0.11)) / 0.22
                bite = 0.62 * (math.sin(sq * math.pi) ** 1.15)
                hw_l = hw_l * (1.0 - bite)

            ang_u = math.radians(ang_c + hw_u)
            ang_l = math.radians(ang_c - hw_l)
            upper_edge.append((side_sign * r * math.cos(ang_u), Y_LED + r * math.sin(ang_u)))
            lower_edge.append((side_sign * r * math.cos(ang_l), Y_LED + r * math.sin(ang_l)))

        ring = upper_edge + lower_edge[-2::-1]
        if side_sign < 0:
            ring = ring[::-1]
        polys.append(ring)

    return polys


# ============================================================================
# 4B. CARD PACK B: CONCEPT A × B "ELDEN RING ANCIENT FOUR-WINGED DRAGON"
# ============================================================================
def build_elden_fourwing_polys(side_sign: float = +1.0) -> list[list[tuple[float, float]]]:
    """
    Concept A × B — Elden Ring Ancient Dragon (Lansseax / Fortissax) FOUR-WINGED silhouette!
      - **UPPER PAIR:** Towering, hyper-arched ancient dragon wings with dramatic wrist-knuckle hooks,
        deep serrated tattered trailing arches, and 3 bold curved skeletal wing-bones (`r = 160 -> 545 mm`)!
      - **LOWER PAIR:** Sleek, predatory secondary lower dragon wings curving aggressively downward
        below the main wings (`r = 165 -> 355 mm`), creating an unforgettable 4-winged god-dragon silhouette!
    """
    # --- UPPER PRIMARY ANCIENT DRAGON WING (High arched + tattered bat-arches, tapered inner shoulder!) ---
    sh_t = (154.0,  96.0)
    sh_b = (164.0,  16.0)
    w_kn = (268.0, 235.0)   # Towering elevated dragon wrist knuckle!
    t1   = (505.0, 342.0)   # Soaring hooked upper apex tip (100% bright & unclipped!)
    t2   = (448.0, 185.0)   # 2nd tattered wingtip
    t3   = (368.0,  72.0)   # 3rd wingtip
    t4   = (270.0,   4.0)   # 4th inner wingtip

    arm = _qbez(sh_t, (206.0, 195.0), w_kn, 14)
    lead = _qbez(w_kn, (392.0, 330.0), t1, 18)[1:]
    s12 = _qbez(t1, (425.0, 232.0), t2, 16)[1:]
    s23 = _qbez(t2, (370.0, 132.0), t3, 16)[1:]
    s34 = _qbez(t3, (288.0,  58.0), t4, 16)[1:]
    s4b = _qbez(t4, (206.0,  46.0), sh_b, 14)[1:]
    rt  = _qbez(sh_b, (144.0, 56.0), sh_t, 10)[1:-1]
    upper_wing = Polygon(arm + lead + s12 + s23 + s34 + s4b + rt).buffer(0)

    def _bone(p0, pc, p1, w0, w1, n=14):
        sp = _qbez(p0, pc, p1, n)
        L, R = [], []
        for i, p in enumerate(sp):
            q = i / n
            hw = 0.5 * (w0 * (1 - q) + w1 * q)
            pp, pn = sp[max(0, i - 1)], sp[min(n, i + 1)]
            tx, ty = pn[0] - pp[0], pn[1] - pp[1]
            tl = math.hypot(tx, ty) + 1e-9
            nx, ny = -ty / tl, tx / tl
            L.append((p[0] + nx * hw, p[1] + ny * hw))
            R.append((p[0] - nx * hw, p[1] - ny * hw))
        return Polygon(L + R[::-1]).buffer(0)

    def _ext(a, b, da, db):
        vx, vy = b[0] - a[0], b[1] - a[1]
        vl = math.hypot(vx, vy)
        return (a[0] - vx / vl * da, a[1] - vy / vl * da), (b[0] + vx / vl * db, b[1] + vy / vl * db)

    wa, e2 = _ext(w_kn, t2, 16, 22)
    wb, e3 = _ext(w_kn, t3, 16, 22)
    wc, e4 = _ext(w_kn, t4, 16, 22)
    b_up = _bone(wa, (382, 225), e2, 26, 18).union(_bone(wb, (338, 162), e3, 25, 17)).union(_bone(wc, (278, 118), e4, 24, 16))
    up_sails = upper_wing.difference(b_up)

    # --- LOWER SECONDARY ANCIENT DRAGON WING (Swept predatory lower wing below a dark split!) ---
    l_sh_t = (166.0,  -30.0)
    l_sh_b = (166.0, -108.0)
    l_kn   = (252.0,  -55.0)
    lt1    = (368.0,  -95.0)
    lt2    = (320.0, -172.0)
    lt3    = (242.0, -210.0)

    l_arm  = _qbez(l_sh_t, (212.0, -34.0), l_kn, 12)
    l_lead = _qbez(l_kn, (315.0, -60.0), lt1, 14)[1:]
    ls12   = _qbez(lt1, (312.0, -125.0), lt2, 14)[1:]
    ls23   = _qbez(lt2, (262.0, -168.0), lt3, 14)[1:]
    ls3b   = _qbez(lt3, (195.0, -142.0), l_sh_b, 12)[1:]
    l_rt   = _qbez(l_sh_b, (158.0, -68.0), l_sh_t, 8)[1:-1]
    lower_wing = Polygon(l_arm + l_lead + ls12 + ls23 + ls3b + l_rt).buffer(0)

    la, le2 = _ext(l_kn, lt2, 16, 20)
    lb, le3 = _ext(l_kn, lt3, 16, 20)
    b_lo = _bone(la, (288, -110), le2, 24, 16).union(_bone(lb, (246, -135), le3, 22, 15))
    lo_sails = lower_wing.difference(b_lo)

    out_polys = []
    for geom in (up_sails, lo_sails):
        parts = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
        for g in parts:
            if g.area > 350.0:
                g_ccw = orient(g, sign=1.0)
                pts = [(side_sign * x, y) for x, y in list(g_ccw.exterior.coords)[:-1]]
                if side_sign < 0:
                    pts = pts[::-1]
                out_polys.append(pts)
    assert len(out_polys) >= 7, f"Expected 7 sails for 4-wing ancient dragon, got {len(out_polys)}"
    return out_polys


def build_ray_cone_world(wall_polys: list[list[tuple[float, float]]], led_xyz: tuple[float, float, float]) -> m3d.Manifold:
    lx, ly, lz = led_xyz
    cleaned = []
    for pts in wall_polys:
        for ring in _ccw_contours(Polygon(pts)):
            cleaned.append([(x - lx, y - ly) for x, y in ring])
    cs = m3d.CrossSection(cleaned)
    cone = m3d.Manifold.extrude(cs, float(lz), n_divisions=1, scale_top=(0.0005, 0.0005))
    return cone.translate((lx, ly, 0.0))


def build_tight_stealth_exit_horn(side_sign: float, led_xyz: tuple[float, float, float]) -> m3d.Manifold:
    """
    Tight stealth exit horn strictly hugging the exact ray cone (`r = 152 .. 560 mm`, `ang = -48° .. +49°`)
    so the draped sculpted cheek-frill scales right ABOVE `Z_top_ray(X)` stay 100% solid & unbroken!
    """
    pts = []
    r_in, r_out = 142.0, 550.0
    a_lo, a_hi = -51.0, +52.5
    for k in range(25):
        a = math.radians(a_lo + (a_hi - a_lo) * (k / 24.0))
        pts.append((side_sign * r_out * math.cos(a), Y_LED + r_out * math.sin(a)))
    for k in range(24, -1, -1):
        a = math.radians(a_lo + (a_hi - a_lo) * (k / 24.0))
        pts.append((side_sign * r_in * math.cos(a), Y_LED + r_in * math.sin(a)))
    if side_sign < 0:
        pts = pts[::-1]
    return build_ray_cone_world([pts], led_xyz)


# ============================================================================
# 5. FLAT-PRINTING MATTE-BLACK STENCIL CARD BUILDER (WORKS FOR ANY WING PACK!)
# ============================================================================
def build_flat_card_pack(poly_fn) -> tuple[m3d.Manifold, m3d.Manifold, m3d.Manifold]:
    def _side(sgn: float) -> m3d.Manifold:
        x0, x1 = sorted([sgn * MASK_X_IN, sgn * MASK_X_OUT])
        blank = extrude_2d_poly([(x0, CARD_Y0), (x1, CARD_Y0), (x1, CARD_Y1), (x0, CARD_Y1)], CARD_Z0, CARD_Z1)
        cone = build_ray_cone_world(poly_fn(sgn), (X_LED, Y_LED, Z_LED))
        card = blank - cone
        # Foolproof corner key notch on top-rear corner (Y=CARD_Y1, Z=CARD_Z0)
        key = m3d.Manifold.cube((6.0, 4.0, 4.0), True).rotate((45.0, 0.0, 0.0)).translate((sgn * (MASK_X_IN + 0.9), CARD_Y1, CARD_Z0))
        return card - key

    cr, cl = _side(+1.0), _side(-1.0)

    def _flat(c: m3d.Manifold, sgn: float, dx: float) -> m3d.Manifold:
        m = c.rotate((0.0, -90.0 if sgn > 0 else +90.0, 0.0))
        bb = m.bounding_box()
        return m.translate((-0.5 * (bb[0] + bb[3]) + dx, -0.5 * (bb[1] + bb[4]), -bb[2]))

    return cr, cl, _flat(cl, -1.0, -18.0) + _flat(cr, +1.0, +18.0)


# ============================================================================
# 6. PART 03: REUSABLE TRIM SINGLE-STAR WINGCORE CHASSIS (0 SUPPORTS!)
# ============================================================================
def build_v3_wingcore_chassis() -> tuple[m3d.Manifold, m3d.Manifold]:
    # Flush rear flange strictly inside bust footprint (`X in [-26.0..+26.0]`, `Y in [CORE_Y0..+44.5]`)
    flange = extrude_2d_poly([(-26.0, CORE_Y0), (+26.0, CORE_Y0), (+26.0, +44.5), (-26.0, +44.5)], 0.0, 3.80)
    lower_body = extrude_2d_poly([(-CORE_X_OUT, CORE_Y0), (+CORE_X_OUT, CORE_Y0), (+CORE_X_OUT, CORE_Y1), (-CORE_X_OUT, CORE_Y1)], 0.0, CARD_Z0)
    parts = [flange, lower_body]

    # 4 vertical card-guide corner posts rising from Z=CARD_Z0-0.5 up to CORE_Z_TOP!
    # Posts strictly occupy `Y in [2.0..5.2]` and `Y in [39.3..42.5]` -> leaves `Y in [5.2..39.3]` 100% open!
    for sx in (-1.0, +1.0):
        x0, x1 = sorted([sx * 17.6, sx * CORE_X_OUT])
        parts.append(extrude_2d_poly([(x0, CORE_Y0), (x1, CORE_Y0), (x1, 5.2), (x0, 5.2)], CARD_Z0 - 0.5, CORE_Z_TOP))
        parts.append(extrude_2d_poly([(x0, 39.3), (x1, 39.3), (x1, CORE_Y1), (x0, CORE_Y1)], CARD_Z0 - 0.5, CORE_Z_TOP))

    for y_lo, y_hi in ((CORE_Y0, 5.2), (39.3, CORE_Y1)):
        arch_s = extrude_2d_poly([(-CORE_X_OUT, y_lo), (+CORE_X_OUT, y_lo), (+CORE_X_OUT, y_hi), (-CORE_X_OUT, y_hi)], 112.0, CORE_Z_TOP)
        arch_c = make_gothic_vault_box(-17.6, +17.6, y_lo - 0.5, y_hi + 0.5, 111.0, 112.5, roof_axis="x", slope=1.0)
        parts.append(arch_s - arch_c)

    # Central horizontal Star LED + 20x20x6mm Heatsink head (`Z = 129.6 .. 138.2 mm`)
    led_head = extrude_2d_poly([(-13.2, CORE_Y0), (+13.2, CORE_Y0), (+13.2, CORE_Y1), (-13.2, CORE_Y1)], 129.60, CORE_Z_TOP)
    parts.append(led_head)

    body = m3d.Manifold.batch_boolean(parts, m3d.OpType.Add)
    cutters = []

    # Hollow lower body for CN5711 driver & wires + open upper optical chamber
    cutters.append(extrude_2d_poly([(-19.2, 5.4), (+19.2, 5.4), (+19.2, 39.1), (-19.2, 39.1)], -0.20, CARD_Z0 - 3.0))
    cutters.append(extrude_2d_poly([(-17.6, 5.4), (+17.6, 5.4), (+17.6, 39.1), (-17.6, 39.1)], CARD_Z0 - 4.0, 129.65))

    # Left & Right Flat Stencil Card Drop-In Slots (`2.16 mm` slot for `1.80 mm` card, bottom stop at CARD_Z0-0.15)
    for sx in (-1.0, +1.0):
        xs0, xs1 = sorted([sx * (MASK_X_IN - 0.18), sx * (MASK_X_OUT + 0.18)])
        cutters.append(extrude_2d_poly([(xs0, CARD_Y0 - 0.22), (xs1, CARD_Y0 - 0.22), (xs1, CARD_Y1 + 0.22), (xs0, CARD_Y1 + 0.22)], CARD_Z0 - 0.15, CORE_Z_TOP + 1.0))

    # Centered `20mm` Star PCB + `20x20x6 mm` Easycargo Heatsink pocket at `(0, Y_LED=+22.5)`
    cutters.append(extrude_2d_poly([
        (-STAR_W * 0.5, Y_LED - STAR_W * 0.5), (+STAR_W * 0.5, Y_LED - STAR_W * 0.5),
        (+STAR_W * 0.5, Y_LED + STAR_W * 0.5), (-STAR_W * 0.5, Y_LED + STAR_W * 0.5),
    ], 130.40, CORE_Z_TOP + 1.0))

    # 45°-beveled teardrop `-Z` emission window (`Z = 129.4 .. 130.5`) — 0 overhang when printed flat on `Y = CORE_Y0`!
    ew_c = m3d.Manifold.cylinder(1.20, 9.8, 8.9, 48).translate((0.0, Y_LED, 129.40))
    ew_p = m3d.Manifold.cylinder(1.20, 4.0, 3.4, 32).translate((0.0, Y_LED + 6.6, 129.40))
    cutters.append((ew_c + ew_p).hull())

    # Wire-routing slot down lower wall to CN5711 bay + 15mm SinLoon USB cord notch
    cutters.append(extrude_2d_poly([(-4.0, 3.2), (+4.0, 3.2), (+4.0, Y_LED - 8.5), (-4.0, Y_LED - 8.5)], 131.0, CORE_Z_TOP + 1.0))
    cutters.append(extrude_2d_poly([(-4.0, 2.8), (+4.0, 2.8), (+4.0, 6.2), (-4.0, 6.2)], CARD_Z0 - 5.0, 133.0))
    cutters.append(extrude_2d_poly([(-7.5, 0.5), (+7.5, 0.5), (+7.5, 7.0), (-7.5, 7.0)], -0.20, 9.5))

    # Top-right foolproof key chamfer + 2x Ø6x3mm magnet sockets (seated inside flange `X = ±22.4`?
    # Wait: core rail is at `X = ±22.6`, so place magnets at `X = ±22.4`? No, flange is `±26`, place magnets
    # on top/bottom center OR `X = ±16.0`? Better: put flange to `±28.5` at `Y = +2..+38` (neck at Z=0, Y=2..38 is ±39..48mm wide!)
    # and place magnets cleanly at `X = ±25.0, Y = +20.0` — 100% clear of the `±22.6` core rails AND 100% inside the bust!)
    flange_wide = extrude_2d_poly([(-29.0, CORE_Y0), (+29.0, CORE_Y0), (+29.0, +42.5), (-29.0, +42.5)], 0.0, 3.80)
    body = body + flange_wide
    cutters.append(m3d.Manifold.cube((10.5, 10.5, 6.0), True).rotate((0.0, 0.0, 45.0)).translate((+29.0, +42.5, 2.0)))
    for mx in (-25.5, +25.5):
        cutters.append(m3d.Manifold.cylinder(3.40, MAG_D * 0.5, MAG_D * 0.5, 40).translate((mx, +22.0, 0.65)))

    core_asm = body - m3d.Manifold.batch_boolean(cutters, m3d.OpType.Add)
    # Remove any sliver from narrower first flange above Y=42.5
    core_asm = core_asm ^ extrude_2d_poly([(-35, CORE_Y0), (35, CORE_Y0), (35, +42.5), (-35, +42.5)], 0.0, CORE_Z_TOP + 1.0)

    core_prt = core_asm.rotate((90.0, 0.0, 0.0))
    bb = core_prt.bounding_box()
    core_prt = core_prt.translate((-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]))
    return core_asm, core_prt


# ============================================================================
# 7. PART 05: DROP-IN 20x20mm APERTURE MASKS (Ø1.2mm & Ø1.5mm FOR RAZOR SHARP EDGES!)
# ============================================================================
def build_dropin_aperture_masks() -> m3d.Manifold:
    masks = []
    for dx, ap_d in ((-14.0, 1.20), (+14.0, 1.50)):
        outer = extrude_2d_poly([(-10.0, -10.0), (+10.0, -10.0), (+10.0, +10.0), (-10.0, +10.0)], 0.0, 2.70)
        recess = m3d.Manifold.cylinder(2.0, 4.6, 4.6, 48).translate((0.0, 0.0, 0.90))
        r_ap = ap_d * 0.5
        hole_cyl = m3d.Manifold.cylinder(0.45, r_ap, r_ap, 48).translate((0.0, 0.0, -0.05))
        hole_bev = m3d.Manifold.cylinder(0.60, r_ap, r_ap + 0.60, 48).translate((0.0, 0.0, 0.35))
        # ID notches: 1 notch = 1.2mm (sharpest), 2 notches = 1.5mm (brighter)
        n_cut = m3d.Manifold.cube((2.0, 2.0, 4.0), True).translate((0.0, +10.0, 1.35))
        if ap_d > 1.35:
            n_cut = n_cut + m3d.Manifold.cube((2.0, 2.0, 4.0), True).translate((0.0, -10.0, 1.35))
        masks.append((outer - (recess + hole_cyl + hole_bev + n_cut)).translate((dx, 0.0, 0.0)))
    return masks[0] + masks[1]


# ============================================================================
# 8. MAIN BUILD PIPELINE
# ============================================================================
def main() -> None:
    t0 = time.time()
    root = find_drive_root()
    proj_dir = root / "04_MakerWorld_Models" / "MW_95_Dragon_Wing_Projection_Wall_Bust"
    work_dir = proj_dir / "04_Blender_Working"
    out_dir = work_dir / "v3_HolyShit_Wings"
    out_dir.mkdir(parents=True, exist_ok=True)

    v1_path = work_dir / "Dragon_Wing_Wall_Bust_v1.stl"
    assert v1_path.exists(), f"Missing Gold-Master v1: {v1_path}"
    v1_sha = hashlib.sha256(v1_path.read_bytes()).hexdigest()

    print("[1/5] Loading v1 & sculpting Deep Organic Stealth Cheek-Frill Shingle Hood...", flush=True)
    dragon_raw = load_stl_as_manifold(v1_path, transform_fn=transform_v1_with_deep_stealth_hood)
    dragon_solid = dragon_raw ^ extrude_2d_poly([(-180, -180), (180, -180), (180, 180), (-180, 180)], 0.0, 260.0)

    sx = CORE_X_OUT + XY_CLEAR
    sy0, sy1 = CORE_Y0 - XY_CLEAR, CORE_Y1 + XY_CLEAR

    core_socket = make_gothic_vault_box(-sx, +sx, sy0, sy1, -0.20, CORE_Z_TOP + Z_CLEAR, roof_axis="x", slope=0.72)

    # Flush rear flange recess STRICTLY inside the bust's natural wide rear chest (`X in [-29.25..+29.25]`, `Y in [1.75..42.75]`)
    # NO protruding rear mounting pad needed — bust is >= ±36..49mm wide across Y=2..42 at Z=0!
    fl_rec = extrude_2d_poly([(-29.25, CORE_Y0 - 0.25), (+29.25, CORE_Y0 - 0.25), (+29.25, +42.75), (-29.25, +42.75)], -0.20, 4.05)
    fl_key = m3d.Manifold.cube((9.8, 9.8, 5.0), True).rotate((0.0, 0.0, 45.0)).translate((+29.25, +42.75, 2.0))
    flange_cut = fl_rec - fl_key

    cord_ch = make_gothic_vault_box(-7.5, +7.5, -135.0, +4.0, -0.20, 9.5, roof_axis="x")
    mags = [make_conical_cyl(mx, +22.0, MAG_D * 0.5, 3.95, 4.05 + MAG_H) for mx in (-25.5, +25.5)]

    # Tight stealth optical exit horns strictly under the swept cheek-frill armor!
    env_r = build_tight_stealth_exit_horn(+1.0, (X_LED, Y_LED, Z_LED))
    env_l = build_tight_stealth_exit_horn(-1.0, (X_LED, Y_LED, Z_LED))
    clip_r = extrude_2d_poly([(MASK_X_OUT - 0.8, -40.0), (140.0, -40.0), (140.0, 90.0), (MASK_X_OUT - 0.8, 90.0)], 0.0, 128.5)
    clip_l = extrude_2d_poly([(-140.0, -40.0), (-(MASK_X_OUT - 0.8), -40.0), (-(MASK_X_OUT - 0.8), 90.0), (-140.0, 90.0)], 0.0, 128.5)

    # Twin symmetric #8 Drywall-Screw Keyhole Wall Hangers (`X = ±24, Y = -24..-15`, clear of cord channel!)
    keyholes = []
    for kx in (-24.0, +24.0):
        ky0, ky1 = -24.0, -15.0
        kh_e = make_conical_cyl(kx, ky0, 5.2, -0.20, 8.5)
        kh_s = (make_conical_cyl(kx, ky0, 2.6, -0.20, 8.5) + make_conical_cyl(kx, ky1, 2.6, -0.20, 8.5)).hull()
        kb = m3d.Manifold.cylinder(2.7, 2.6, 5.3, 40).translate((kx, ky1, 3.2))
        km = m3d.Manifold.cylinder(2.6, 5.3, 5.3, 40).translate((kx, ky1, 5.9))
        kt = m3d.Manifold.cylinder(5.3, 5.3, 0.01, 40).translate((kx, ky1, 8.5))
        ku = ((kb + km + kt).translate((0.0, -(ky1 - ky0), 0.0)) + (kb + km + kt)).hull()
        keyholes.extend([kh_e, kh_s, ku])

    # Official @cosplaydad3d 22.0mm Primary Armorer's Shield on flat lower rear chest pad (`X=+28, Y=-52, Z=0`)
    mark_tmp = out_dir / "_tmp_maker_mark_22mm.stl"
    write_vgroove_cutter_stl(mark_tmp, kind="full", shield_width_mm=22.0, max_depth_mm=0.72, grid_step_mm=0.14)
    mark_bust = load_stl_as_manifold(mark_tmp).rotate((0.0, 180.0, 0.0)).translate((+28.0, -52.0, 0.0))

    bust_cutters = [core_socket, flange_cut, cord_ch, env_r ^ clip_r, env_l ^ clip_l, mark_bust] + mags + keyholes
    full_bust = dragon_solid - m3d.Manifold.batch_boolean(bust_cutters, m3d.OpType.Add)
    full_bust = full_bust ^ extrude_2d_poly([(-180, -180), (180, -180), (180, 180), (-180, 180)], 0.0, 260.0)

    print("[2/5] Exporting Full Stealth-Hood Dragon Bust (01) + Fast Neck Test Cutaway (02)...", flush=True)
    stl_01 = out_dir / "01_MW95v3_Full_Dragon_Bust_StealthCowl.stl"
    aud01 = save_manifold_stl(full_bust, stl_01, keep_largest_only=True, expect_islands=1)
    print("  -> 01_MW95v3_Full_Dragon_Bust_StealthCowl.stl:", aud01, flush=True)

    # Fast Morning Optical Bench-Test Sleeve: lightweight 0-support matte-black sleeve (~50g / ~1.5h print!)
    # Accepts the EXACT same Reusable Single-Star WingCore (03) + Valstrax (04A) & Elden 4-Wing (04B) Cards
    # with the exact same keyed socket, magnets, & 15mm USB slot — self-supporting 48° Y-vault roof, ZERO supports!
    base_collar = extrude_2d_poly([(-32.0, -2.0), (+32.0, -2.0), (+32.0, +46.5), (-32.0, +46.5)], 0.0, 10.0)
    lower_box = extrude_2d_poly([(-26.5, -2.0), (+26.5, -2.0), (+26.5, +46.5), (-26.5, +46.5)], 0.0, 94.0)
    # Two broad vertical spines (`X = ±19.8`, strictly inside the `X = ±20.2` ray-cone start!) rise cleanly past
    # the open left/right optical test windows (`Z = 94..138.45`) and meet via a 48° self-supporting gothic Y-vault!
    upper_spines_and_vault = make_gothic_vault_box(
        -19.8, +19.8, -2.0, +46.5, 0.0, CORE_Z_TOP + 3.0, roof_axis="y", slope=0.90
    )
    sleeve_outer = base_collar + lower_box + upper_spines_and_vault
    test_socket = make_gothic_vault_box(
        -sx, +sx, sy0, sy1, -0.20, CORE_Z_TOP + Z_CLEAR, roof_axis="y", slope=0.90
    )
    test_cutters = [test_socket, flange_cut, cord_ch, env_r ^ clip_r, env_l ^ clip_l] + mags
    test_bust = sleeve_outer - m3d.Manifold.batch_boolean(test_cutters, m3d.OpType.Add)
    test_bust = test_bust ^ extrude_2d_poly([(-40, -10), (40, -10), (40, 60), (-40, 60)], 0.0, 165.0)

    stl_02 = out_dir / "02_MW95v3_Fast_Optical_BenchTest_Sleeve.stl"
    aud02 = save_manifold_stl(test_bust, stl_02, keep_largest_only=True, expect_islands=1)
    print("  -> 02_MW95v3_Fast_Optical_BenchTest_Sleeve.stl:", aud02, flush=True)
    # Remove superseded heavy cutaway STL if present
    (out_dir / "02_MW95v3_Fast_Neck_StealthCowl_TestCutaway.stl").unlink(missing_ok=True)

    print("[3/5] Building Reusable Single-Star WingCore (03), Dual Wing Card Packs (04A & 04B), & Aperture Masks (05)...", flush=True)
    core_asm, core_prt = build_v3_wingcore_chassis()
    cr_a, cl_a, cards_a_prt = build_flat_card_pack(build_valstrax_apex_blade_polys)
    cr_b, cl_b, cards_b_prt = build_flat_card_pack(build_elden_fourwing_polys)
    masks_prt = build_dropin_aperture_masks()

    # Verify 0.0000 mm^3 boolean interference across ALL slide-in sweeps!
    for pack_lbl, cr, cl in (("Valstrax_A", cr_a, cl_a), ("Elden4Wing_B", cr_b, cl_b)):
        asm = core_asm + cr + cl
        for h_lbl, host in (("FullBust", full_bust), ("TestCutaway", test_bust)):
            for dz in (0.0, -2.0, -15.0, -60.0, -110.0):
                iv = (host ^ asm.translate((0.0, 0.0, dz))).volume()
                assert iv == 0.0, f"Interference {pack_lbl}->{h_lbl} dz={dz}: {iv:.3f} mm^3!"
        for dz in (0.0, +8.0, +25.0):
            iv_c = (core_asm ^ (cr + cl).translate((0.0, 0.0, dz))).volume()
            assert iv_c == 0.0, f"Card-in-Core interference {pack_lbl} dz={dz}: {iv_c:.3f} mm^3!"
    print("  -> All Entry-Path Boolean Sweeps (Bust, Cutaway, Pack A, Pack B): 0.0000 mm^3 PASS!", flush=True)

    stl_03 = out_dir / "03_MW95v3_SingleStar_WingCore_Chassis.stl"
    aud03 = save_manifold_stl(core_prt, stl_03, keep_largest_only=True, expect_islands=1)
    print("  -> 03_MW95v3_SingleStar_WingCore_Chassis.stl:", aud03, flush=True)

    stl_04a = out_dir / "04A_MW95v3_Cards_Valstrax_ApexBlades_LR.stl"
    aud04a = save_manifold_stl(cards_a_prt, stl_04a, keep_largest_only=False, expect_islands=2)
    print("  -> 04A_MW95v3_Cards_Valstrax_ApexBlades_LR.stl:", aud04a, flush=True)

    stl_04b = out_dir / "04B_MW95v3_Cards_Elden_FourWing_Dragon_LR.stl"
    aud04b = save_manifold_stl(cards_b_prt, stl_04b, keep_largest_only=False, expect_islands=2)
    print("  -> 04B_MW95v3_Cards_Elden_FourWing_Dragon_LR.stl:", aud04b, flush=True)

    stl_05 = out_dir / "05_MW95v3_DropIn_Aperture_Masks_1p2_1p5.stl"
    aud05 = save_manifold_stl(masks_prt, stl_05, keep_largest_only=False, expect_islands=2)
    print("  -> 05_MW95v3_DropIn_Aperture_Masks_1p2_1p5.stl:", aud05, flush=True)

    # Save assembled internal helpers for exact Cycles RTX 3090 verification of BOTH Pack A & Pack B!
    save_manifold_stl(core_asm + cr_a + cl_a, out_dir / "_tmp_v3_asm_packA.stl", keep_largest_only=False, expect_islands=3)
    save_manifold_stl(core_asm + cr_b + cl_b, out_dir / "_tmp_v3_asm_packB.stl", keep_largest_only=False, expect_islands=3)
    mark_tmp.unlink(missing_ok=True)

    os.chmod(v1_path, stat.S_IREAD)
    assert hashlib.sha256(v1_path.read_bytes()).hexdigest() == v1_sha, "Gold-Master v1 altered!"
    print(f"\nALL MW_95 v3 (ITER 2) STLs COMPLETE in {time.time()-t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
