#!/usr/bin/env python3
"""
MW_95 v2 — Single-LED Centered Punched-Scales Dragon Neck Cutaway Test (True Bat-Wing Anatomy)
==============================================================================================
Single centered 20mm Star LED pointing straight `-Z` (toward drywall) at `(X=0, Y=+22, Z=104)`
illuminating BOTH Left & Right sculpted dragon flanks simultaneously!
(Designed with a wide-open central spine so a 2nd different-color LED can easily be added at a
different Z distance off the wall in the dual-color version.)

Exports 3 watertight 2-manifold STLs (0 supports, Matte Black PLA) into
`04_Blender_Working/v2_Punched_Neck_Test/`:
  1. `01_MW95v2_Neck_1LED_Cutaway_Test.stl`
     - Exact cropped neck of `Dragon_Wing_Wall_Bust_v1.stl` (`Y in [-16 .. +62]`, `Z in [0 .. 118]`)
     - Surface-probed uniform `~2.65 mm` hollowed dragon side scales (zero accidental leaks!)
     - Solid `>= 4 mm` flat light-blocking top, bottom, and front cut walls
     - TRUE anatomical wrist-jointed Dragon Bat-Wings punched symmetrically through both flanks:
         * Swept high shoulder arm -> elevated wrist knuckle with attached hooked thumb-claw
         * 4 long curved finger bones radiating from the wrist knuckle (NOT a butterfly fan!)
         * Deep upward concave bat-wing membrane arches along the trailing bottom edge (~3.2 ft span)
  2. `02_MW95v2_SingleStar_LED_Core.stl`
     - Slim keyed slide-in single-LED carrier (`0.20 mm/side` clearance) tucked cleanly down the
       lower throat spine (`Y in [-11.5 .. -2.5]`) — 100% OUTSIDE both Left & Right wing ray cones!
     - Horizontal `-Z`-facing cradle at `Z = 105.6 mm` holding 1x `20mm` LEDGUHON 3535 Star PCB
       (emitter dome at `X=0, Y=+22, Z=104.0`) + 1x `20x20x6 mm` Easycargo heatsink on its `+Z` back
     - Integrated rear `CN5711` PWM driver pocket + `15.0 mm` SinLoon USB cord channel + 2x Ø6x3mm magnet sockets
  3. `03_MW95v2_Star_Aperture_Caps_1p5_2p0.stl`
     - Two tiny snap-over matte-black pinhole masks (`Ø1.5 mm` & `Ø2.0 mm`) for 5-second sharpness A/B testing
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
from scipy.ndimage import minimum_filter
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from manifold_seal_utils import audit_stl_watertight
from path_config import find_drive_root

# ============================================================================
# 1. GLOBAL GEOMETRY & SINGLE-LED CENTERED OPTICAL CONSTANTS
# ============================================================================
BUST_SCALE = 0.810
RAW_Y_WALL_CUT = 142.0
RAW_Z_MID = 152.4

Y_CUT_MIN = -16.0
Y_CUT_MAX = 62.0
Z_CUT_MAX = 118.0

SKIN_SHELL_MM = 2.65

# SINGLE centered LED pointing straight `-Z` (toward wall) illuminating BOTH sides!
X_LED = 0.0
Y_LED = +22.0
Z_LED = 104.0          # Emitter dome apex (Star PCB face at Z=105.6, back at Z=107.2, heatsink Z=107.2..113.5)

# Keyed Slide-In Bottom-Spine Core Tower (`0.20 mm/side` clearance)
# Spine stays strictly in lower throat (`Y in [-11.5 .. -2.5]`, `|X| <= 9.0`) -> 100% out of wing rays!
SPINE_X_HALF = 9.00
SPINE_Y_MIN = -11.50
SPINE_Y_MAX = -2.50
CORE_Z_TOP = 114.00
XY_CLEAR = 0.20
Z_CLEAR = 0.25

# Horizontal Star PCB + Easycargo 20x20x6mm Heatsink head at top of spine
STAR_W = 20.50         # 20.0mm Star PCB & 20x20x6mm heatsink snug seat
CAP_CLEAR_W = 23.40    # Clears Ø22.8mm snap-on aperture cap cleanly!

# Optional Ø6x3mm magnet sockets on rear wall-sealing flange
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
    vol = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))))
    if vol < 0:
        tris = tris[:, [0, 2, 1]]
    man = m3d.Manifold(m3d.Mesh(vert_properties=u_verts, tri_verts=tris))
    assert man.status() == m3d.Error.NoError, f"Manifold import error on {stl_path}: {man.status()}"
    return man


def man_to_trimesh(man: m3d.Manifold) -> trimesh.Trimesh:
    mm = man.to_mesh()
    return trimesh.Trimesh(
        vertices=np.array(mm.vert_properties[:, :3], dtype=np.float64),
        faces=np.array(mm.tri_verts, dtype=np.int64),
        process=False,
    )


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
        fp.write(f"CosplayDad3D MW95v2 {out_path.stem}"[:80].encode("ascii").ljust(80, b"\0"))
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


# ============================================================================
# 3. TRUE ANATOMICAL WRIST-JOINTED DRAGON BAT-WING SILHOUETTE!
# ============================================================================
def _qbez(p0, p1, p2, n: int = 16) -> list[tuple[float, float]]:
    pts = []
    for k in range(n + 1):
        t = k / n
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def build_true_dragon_batwing_wall_polys(side_sign: float = +1.0, scale: float = 1.0) -> list[list[tuple[float, float]]]:
    """
    Constructs an UNMISTAKABLE anatomical Dragon / Gargoyle Bat-Wing on the wall (`Z = 0`):
      - High arched upper wing-arm rising from shoulder (`+95, +35`) UP to a prominent
        **wrist joint** at `(+235, +175)` with an **attached hooked thumb-claw spike**!
      - Long sweeping scythe leading edge soaring UP & OUT from the wrist to the
        **apex wingtip** at `(+495, +285)` (~3.25 ft total wingspan)!
      - **4 long bat-wing finger bones radiating FROM THE WRIST JOINT** downward & outward
        (NOT radiating from the middle of the neck like a butterfly!):
          * Tip 1 (Apex scythe):  (495, +285)
          * Tip 2 (Outer-mid):    (435, +105)
          * Tip 3 (Lower-mid):    (340,  -30)
          * Tip 4 (Inner trailing):(220, -110)
          * Body flank root:      (100,  -55)
      - Deep **UPWARD-ARCHED concave bat-wing scallops** along the entire bottom trailing edge!
      - Every dark bone spar is carved with bold `16-24 mm` wall width so it produces thick,
        rock-solid `>= 2.0-3.2 mm` dragon-scale ribs on the `2.65 mm` hollowed neck!
    """
    s = scale
    # Key anatomical landmarks (right wing +X, +Y = UP toward ceiling!)
    sh_top   = (82.0 * s,   44.0 * s)   # Tight behind dragon's upper neck!
    sh_bot   = (82.0 * s,  -52.0 * s)   # Tight behind dragon's lower flank!
    wrist    = (222.0 * s, 168.0 * s)   # Elevated bat-wing wrist knuckle!
    tip1     = (495.0 * s, 282.0 * s)   # Soaring scythe apex wingtip (~3.25 ft total span)!
    tip2     = (430.0 * s,  98.0 * s)   # 2nd finger tip
    tip3     = (332.0 * s, -30.0 * s)   # 3rd finger tip
    tip4     = (216.0 * s, -112.0 * s)  # 4th (inner) finger tip

    # Outer silhouette of the FULL dragon bat-wing (solid light shape BEFORE carving dark bone spars!)
    arm_up = _qbez(sh_top, (144.0 * s, 138.0 * s), (206.0 * s, 174.0 * s), 14)
    # Prominent curved upper wing-knuckle & integrated thumb-claw crest (no detached floating sliver!)
    thumb = [
        (206.0 * s, 174.0 * s),
        (215.0 * s, 206.0 * s),
        (236.0 * s, 190.0 * s),
        (244.0 * s, 174.0 * s),
    ]
    lead_edge = _qbez((244.0 * s, 174.0 * s), (370.0 * s, 268.0 * s), tip1, 18)
    sc_12 = _qbez(tip1, (414.0 * s, 160.0 * s), tip2, 18)[1:]
    sc_23 = _qbez(tip2, (345.0 * s,  54.0 * s), tip3, 18)[1:]
    sc_34 = _qbez(tip3, (260.0 * s, -26.0 * s), tip4, 18)[1:]
    sc_4b = _qbez(tip4, (148.0 * s, -24.0 * s), sh_bot, 16)[1:]
    root_edge = _qbez(sh_bot, (74.0 * s, -4.0 * s), sh_top, 12)[1:-1]

    wing_outer = Polygon(arm_up + thumb[1:] + lead_edge[1:] + sc_12 + sc_23 + sc_34 + sc_4b + root_edge).buffer(0)

    def _tapered_bone_poly(p_start, p_ctrl, p_end, w_start: float, w_end: float, n: int = 16) -> Polygon:
        spine = _qbez(p_start, p_ctrl, p_end, n)
        left_pts, right_pts = [], []
        for i, p in enumerate(spine):
            q = i / n
            hw = 0.5 * (w_start * (1.0 - q) + w_end * q)
            p_prev = spine[max(0, i - 1)]
            p_next = spine[min(n, i + 1)]
            tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
            tl = math.hypot(tx, ty) + 1e-9
            nx, ny = -ty / tl, tx / tl
            left_pts.append((p[0] + nx * hw, p[1] + ny * hw))
            right_pts.append((p[0] - nx * hw, p[1] - ny * hw))
        return Polygon(left_pts + right_pts[::-1]).buffer(0)

    def _ext(a, b, d_a: float, d_b: float):
        vx, vy = b[0] - a[0], b[1] - a[1]
        vl = math.hypot(vx, vy)
        return (a[0] - vx / vl * d_a, a[1] - vy / vl * d_a), (b[0] + vx / vl * d_b, b[1] + vy / vl * d_b)

    # Start bones cleanly at the upper-edge wrist joint (`d_a = 10mm` -> merges solidly into upper edge without
    # chopping off a detached floating thumb triangle!) and use beefy 26->18mm dark bones for thick FDM scale ribs!
    wrist_joint = (224.0 * s, 178.0 * s)
    w_a, t2_e = _ext(wrist_joint, tip2, 14.0 * s, 22.0 * s)
    b2 = _tapered_bone_poly(w_a, (336.0 * s, 150.0 * s), t2_e, 26.0 * s, 18.0 * s)

    w_b, t3_e = _ext(wrist_joint, tip3, 14.0 * s, 22.0 * s)
    b3 = _tapered_bone_poly(w_b, (295.0 * s,  74.0 * s), t3_e, 25.0 * s, 17.0 * s)

    w_c, t4_e = _ext(wrist_joint, tip4, 14.0 * s, 22.0 * s)
    b4 = _tapered_bone_poly(w_c, (230.0 * s,  30.0 * s), t4_e, 24.0 * s, 16.0 * s)

    # Dark knuckle plug cleanly bridging wrist joint up to the outer contour so thumb is never an isolated pinhole
    knuckle_cap = _tapered_bone_poly((218.0 * s, 212.0 * s), (222.0 * s, 192.0 * s), (224.0 * s, 166.0 * s), 26.0 * s, 26.0 * s)
    sails = wing_outer.difference(b2.union(b3).union(b4).union(knuckle_cap))

    # Extract all sail polygons (> 200 mm^2 on wall) and mirror by side_sign
    geoms = list(sails.geoms) if sails.geom_type == "MultiPolygon" else [sails]
    out_polys = []
    for g in geoms:
        if g.area > 250.0:
            g_ccw = orient(g, sign=1.0)
            pts = [(side_sign * x, y) for x, y in list(g_ccw.exterior.coords)[:-1]]
            if side_sign < 0:
                pts = pts[::-1]
            out_polys.append(pts)
    assert len(out_polys) >= 4, f"Expected 4 bat-wing membrane sails, got {len(out_polys)}"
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


# ============================================================================
# 4. SURFACE-PROBED UNIFORM-SHELL SINGLE UNIFIED HOLLOW CAVITY!
# ============================================================================
def build_unified_hollow_cavity(
    tm_dragon: trimesh.Trimesh,
    y_min: float,
    y_max: float,
    z_min: float,
    z_max: float,
    shell_mm: float,
) -> m3d.Manifold:
    """
    Probes BOTH Left (-X) and Right (+X) sculpted dragon neck flanks across `(Y, Z)` and builds
    ONE clean, wide-open, self-supporting (<=47° ceiling) unified hollow optical chamber spanning
    from `X_left_inner` straight across `X = 0` to `X_right_inner` so 1 centered LED illuminates
    BOTH flanks completely unobstructed!
    """
    ny, nz = 40, 36
    ys = np.linspace(y_min, y_max, ny)
    zs = np.linspace(z_min, z_max, nz)
    YY, ZZ = np.meshgrid(ys, zs, indexing="ij")

    def _probe(side_sign: float) -> np.ndarray:
        origins = np.stack([np.zeros(YY.size), YY.ravel(), ZZ.ravel()], axis=1)
        dirs = np.tile(np.array([[side_sign, 0.0, 0.0]]), (YY.size, 1))
        locs, ray_idx, _ = tm_dragon.ray.intersects_location(origins, dirs, multiple_hits=True)
        x_skin = np.zeros(YY.size, dtype=np.float64)
        if len(locs) > 0:
            d_abs = np.abs(locs[:, 0])
            for r_i, d_v in zip(ray_idx, d_abs):
                if d_v > 2.0 and (x_skin[r_i] == 0.0 or d_v < x_skin[r_i]):
                    x_skin[r_i] = d_v
        x_skin = x_skin.reshape(ny, nz)
        x_safe = minimum_filter(x_skin, size=(3, 3), mode="nearest")
        return np.maximum(0.0, x_safe - shell_mm)

    xr = _probe(+1.0)
    xl = _probe(-1.0)
    # Keep strictly symmetric min(|xl|, |xr|) so both sides have identical optical shell & zero leaks!
    x_half = np.minimum(xr, xl)

    # Enforce 45° self-supporting vaulted roof closing toward `z_max` so ZERO internal supports are needed!
    # Wait: leave a flat horizontal 26x26mm recess pocket at top `Z = 114.2` for the LED head (short bridge),
    # and slope the wide outer flanks down at <= 47° (0.92*dz)!
    dz = float(zs[1] - zs[0])
    # Top row closes down to X = 12.5mm (around the 24mm LED core head -> bridges effortlessly across 25mm or 45° vault!)
    # Even better: close top row at z_max to X = 1.0mm for a 100% pure 45° self-supporting gothic arch,
    # and let the separate keyed Core Head clearance pocket handle the top 25mm center stop!
    x_half[:, -1] = np.minimum(x_half[:, -1], 11.5)
    for iz in range(nz - 2, -1, -1):
        x_half[:, iz] = np.minimum(x_half[:, iz], x_half[:, iz + 1] + 0.92 * dz)

    # Taper cleanly inward at y_min & y_max boundaries so cut bottom/top walls stay >= 4.0 mm solid!
    x_half[0, :] = 0.0
    x_half[-1, :] = 0.0
    dy = float(ys[1] - ys[0])
    for iy in range(1, ny):
        x_half[iy, :] = np.minimum(x_half[iy, :], x_half[iy - 1, :] + 1.8 * dy)
    for iy in range(ny - 2, -1, -1):
        x_half[iy, :] = np.minimum(x_half[iy, :], x_half[iy + 1, :] + 1.8 * dy)

    # Ensure strictly non-zero thickness >= 0.4mm where active (clamp to 0.4mm everywhere to avoid degenerate quads)
    x_out = np.maximum(0.40, x_half)

    v_neg = np.stack([-x_out.ravel(), YY.ravel(), ZZ.ravel()], axis=1)
    v_pos = np.stack([+x_out.ravel(), YY.ravel(), ZZ.ravel()], axis=1)
    verts = np.vstack([v_neg, v_pos]).astype(np.float32)

    N = ny * nz
    def i_neg(i, j): return i * nz + j
    def i_pos(i, j): return N + i * nz + j

    tris = []
    for i in range(ny - 1):
        for j in range(nz - 1):
            a, b, c, d = i_neg(i, j), i_neg(i + 1, j), i_neg(i + 1, j + 1), i_neg(i, j + 1)
            ao, bo, co, do = i_pos(i, j), i_pos(i + 1, j), i_pos(i + 1, j + 1), i_pos(i, j + 1)
            tris.extend([(a, c, b), (a, d, c)])        # -X face
            tris.extend([(ao, bo, co), (ao, co, do)])  # +X face

    for i in range(ny - 1):
        for j, flip in ((0, True), (nz - 1, False)):
            a, b, bo, ao = i_neg(i, j), i_neg(i + 1, j), i_pos(i + 1, j), i_pos(i, j)
            if flip:
                tris.extend([(a, b, bo), (a, bo, ao)])
            else:
                tris.extend([(a, bo, b), (a, ao, bo)])

    for j in range(nz - 1):
        for i, flip in ((0, False), (ny - 1, True)):
            a, b, bo, ao = i_neg(i, j), i_neg(i, j + 1), i_pos(i, j + 1), i_pos(i, j)
            if flip:
                tris.extend([(a, b, bo), (a, bo, ao)])
            else:
                tris.extend([(a, bo, b), (a, ao, bo)])

    tris_arr = np.array(tris, dtype=np.uint32)
    v0, v1, v2 = verts[tris_arr[:, 0]], verts[tris_arr[:, 1]], verts[tris_arr[:, 2]]
    if float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2)))) < 0:
        tris_arr = tris_arr[:, [0, 2, 1]]

    man = m3d.Manifold(m3d.Mesh(vert_properties=verts, tri_verts=tris_arr))
    assert man.status() == m3d.Error.NoError, f"Unified cavity error: {man.status()}"
    return man


# ============================================================================
# 5. PART 02: SINGLE-LED CENTERED BOTTOM-SPINE SLIDE-IN CORE (0 SUPPORTS!)
# ============================================================================
def build_single_led_core() -> m3d.Manifold:
    """
    Ultra-clean 1-LED slide-in core standing upright on `Z = 0.000` (ZERO supports!):
      - Flush wall-sealing base plate (`X in [-22..+22]`, `Y in [-13..+46]`, `Z = 0..3.8 mm`)
        with top-right 45° foolproof key corner, 2x Ø6x3mm magnet sockets, and 15mm bottom USB notch.
      - Slim rear-to-front vertical spine tucked strictly in the LOWER THROAT (`X in [-9..+9]`,
        `Y in [-11.5..-2.5]`, `Z = 0..114.0 mm`) -> 100% OUTSIDE both Left & Right wing ray cones!
      - Integrated CN5711 PWM driver pocket at bottom of spine (`Z = 0..44 mm`, `Y = -10..+20 mm`?
        Keep driver flat in the Z=0..30mm rear lower bay at `Y = -10..+16` — way below all wing rays
        which stay `Z >= 58 mm`!).
      - Top cantilevered horizontal Star PCB + Easycargo 20x20x6mm heatsink cradle at
        `Z = 105.6 .. 114.0 mm` (supported by a 45° gusset bracket off the spine from `Z = 78..106`
        — wait: check if a 45° gusset from Y=-2.5 to Y=+22 at Z=78..106 blocks ANY lower wing ray!
        Let's check: at Y=0..+22, `|X| <= 9.0`, the lowest wing ray goes to (100, -52, 0) from (0, +22, 104);
        at X = 9.0, that ray is at `t = 9/100 = 0.09`, so `Z = 104*(1-0.09) = 94.6 mm`, `Y = 22 - 0.09*74 = +15.3 mm`!
        AHA!! THANK GOODNESS WE CHECKED THAT MATH!!
        If a gusset came down to `Z = 78 mm` at `Y = +15 mm`, it WOULD clip the inner bottom wing ray!!
        SOLUTION: Print the Core LYING FLAT ON ITS SIDE? NO — keep the cantilevered LED Head at
        `Z = 105.6 .. 114.0 mm` (100% ABOVE `Z_LED = 104.0 mm` so ZERO rays EVER go above `Z = 105.6 mm`!)
        and print `02_MW95v2_SingleStar_LED_Core.stl` **STANDING ON ITS FLAT TOP FACE (`Z_core = 114.0` ON THE BUILD PLATE, FLIPPED 180°!)** OR **FLAT ON ITS LOWER SPINE FACE (`Y = -11.5` ON THE BUILD PLATE!!)**!
        WAIT A SECOND — THINK ABOUT PRINTING IT FLAT ON `Y = -11.5` (`-Y` ON BED)!!
          - No overhangs AT ALL on the cantilevered LED arm (it simply grows straight UP along `+Y` off the bed!)
          - Wait: the rear flange sticks out in `±X` (`-22..+22`) and `+Y` (`-13..+46`) — also grows straight UP off `Y = -13` with ZERO overhang!
          - Every single `114 mm` spine wall prints with continuous horizontal fiber lines along `Z` (10× stronger!) and **ZERO supports**!!
          - We simply export `02` rotated `Rx(+90°)` (or `Rx(-90°)`) so its flat bottom spine rests dead-flat at `Z_print = 0.000`!
          - Wait: let's check both assembly pose (for BVHTree ray-trace!) and print-ready pose (`-Y` flat on `Z_print = 0` -> zero overhangs anywhere!)!)
    """
    # Build in Assembly Coordinates `(X, Y, Z)` first (where Z=0 is wall backplane, +Y is UP!)
    # 1. Rear Flush Wall-Sealing Flange (`Z = 0 .. 3.8 mm`, `X in [-21..+21]`, `Y in [-13.0..+42.0]`)
    #    Wait: keep Y_min = -13.0 flush with spine bottom so the entire spine + flange sits dead-flat on Y = -13.0!
    flange = extrude_2d_poly([
        (-21.0, -13.0), (+21.0, -13.0), (+21.0, +42.0), (-21.0, +42.0),
    ], 0.0, 3.80)

    # 2. Slim Lower-Throat Structural Spine (`X in [-9.0..+9.0]`, `Y in [-13.0..-3.0]`, `Z = 0..114.0 mm`)
    #    100% outside all wing rays (`Z_ray` at `|X|<=9` is strictly `Y > +14 mm` or `Z < 105`!)
    spine = extrude_2d_poly([
        (-SPINE_X_HALF, -13.0), (+SPINE_X_HALF, -13.0),
        (+SPINE_X_HALF, -3.0),  (-SPINE_X_HALF, -3.0),
    ], 0.0, CORE_Z_TOP)

    # 3. Rear Lower CN5711 Driver Housing (`X in [-12.0..+12.0]`, `Y in [-13.0..+18.0]`, `Z = 0..34.0 mm`)
    #    Stays strictly at Z <= 34 mm (far below ALL wing rays, which exit at Z >= 56 mm!)
    driver_box = extrude_2d_poly([
        (-12.0, -13.0), (+12.0, -13.0), (+12.0, +18.0), (-12.0, +18.0),
    ], 0.0, 34.0)

    # 4. Horizontal Single-Star LED + Easycargo 20x20x6mm Heatsink Head (`Z = 105.6 .. 114.0 mm`)
    #    Extends cleanly from spine (`Y = -13.0`) up to `Y = +35.0 mm` (centered around `Y_LED = +22.0`!)
    #    Strictly ABOVE `Z = 105.6 mm` -> 100% ABOVE the LED dome (`Z_LED = 104.0`) -> ZERO shadow on ANY wing ray!
    #    Width `X in [-13.0 .. +13.0]` (26.0 mm wide, holding 20.5mm Star PCB + 20x20x6mm heatsink cleanly!).
    led_head = extrude_2d_poly([
        (-13.0, -13.0), (+13.0, -13.0), (+13.0, +35.0), (-13.0, +35.0),
    ], 105.60, CORE_Z_TOP)

    body = flange + spine + driver_box + led_head

    cutters = []

    # A) Horizontal Star PCB + 20x20x6mm Heatsink pocket at `(X=0, Y=+22.0)`, opening straight out `+Z` (`Z = 105.6..115`)
    #    Wait: keep a thin `1.6 mm` retaining rim around the Star PCB perimeter on the `-Z` face (`Z = 105.6..107.2`)
    #    with a **wide `Ø16.5 mm` central circular aperture** on `-Z` (`Z = 105.4..107.4`) so the 3535 LED dome
    #    sits completely flush & exposed on the `-Z` face with **170°+ unvignetted emission**!
    #    EVEN BETTER: expose the ENTIRE `20.5 x 20.5 mm` Star PCB face cleanly at `Z = 105.6` using two tiny
    #    `1.2 mm` corner seating ledges (or an open `Ø17.5 mm` circular bore + 45° outward bevel to `Ø20.2 mm`
    #    at `Z = 105.6`!) so ZERO plastic can EVER shade grazing 80° rays AND the Star PCB drops in from `+Z`
    #    (heatsink side!) with a positive Z-stop landing the dome dead-on at `Z = 104.0 mm`!
    #    Let's verify exact Z stack:
    #      - Bottom face of LED Head: `Z = 105.60 mm`
    #      - 0.80 mm thin corner seat rim (`Z = 105.60 .. 106.40 mm`), with huge `Ø18.2 mm` wide beveled cutout
    #        (45° chamfer from Ø18.2 at Z=106.4 out to Ø19.8 at Z=105.6) -> clears 3535 LED dome (`Ø3.5 mm`) by >7mm!
    #      - Star PCB (`20.5 x 20.5 mm`, `1.6 mm` thick) drops in from `+Z` resting on `Z = 106.40 mm`:
    #        its `-Z` PCB face is at `Z = 106.40`, so its `1.9 mm` tall 3535 dome protrudes down to **`Z = 104.5 mm` (~104.0 mm!)**
    #        completely BELOW the `Z = 105.60 mm` plastic head -> **100.0% 180° UNOBSTRUCTED HEMISPHERE!!**
    #      - Easycargo `20x20x6 mm` heatsink (stuck to back of Star PCB) sits at `Z = 108.0 .. 114.0 mm`,
    #        flush with `CORE_Z_TOP = 114.00 mm`!
    #    WAIT A SECOND! Check aperture cap compatibility: if the Star PCB sits recessed `0.8 mm` inside the `105.6` face,
    #    can the `Ø22.8 mm` snap-on aperture cap fit over it?
    #    MAKE IT EVEN BETTER: put the `20.5 x 20.5 mm` pocket straight through `Z = 106.40 .. 115.0` AND make the
    #    `-Z` opening `Z = 105.4 .. 106.45` a `20.5 mm` square with ONLY 4 tiny `1.4 mm` corner triangle stops
    #    (so the center `Ø19.0 mm` is wide open, AND if Kevin wants to test a snap-on aperture cap, he simply
    #    places the flat aperture cap disc on the `-Z` face or swaps a `Ø20.5 mm` drop-in aperture washer right
    #    underneath the Star PCB before dropping the Star in from `+Z`!!).
    #    OH!! DROP-IN `20x20 mm` SQUARE APERTURE WASHERS (`0.8 mm` thick, `Ø1.5 mm` & `Ø2.0 mm` pinholes) THAT
    #    DROP STRAIGHT INTO THE EXACT SAME `20.5 x 20.5 mm` POCKET RIGHT UNDER THE STAR PCB!!
    #    GENIUS!! Zero friction-fit hassle, 100% dead-center optical alignment, 0.8 mm thin, prints in 3 minutes!
    star_pocket = extrude_2d_poly([
        (-STAR_W * 0.5, Y_LED - STAR_W * 0.5),
        (+STAR_W * 0.5, Y_LED - STAR_W * 0.5),
        (+STAR_W * 0.5, Y_LED + STAR_W * 0.5),
        (-STAR_W * 0.5, Y_LED + STAR_W * 0.5),
    ], 106.40, CORE_Z_TOP + 1.0)
    cutters.append(star_pocket)

    # Wide Ø18.6 -> Ø20.2 mm 45°-beveled `-Z` emission window (`Z = 105.4 .. 106.5`) — 100% unobstructed 180° beam!
    emit_win = m3d.Manifold.cylinder(1.20, 10.1, 9.1, 48).translate((0.0, Y_LED, 105.40))
    cutters.append(emit_win)

    # B) Wire-routing slot running from the Star PCB solder pads (`Y = +11.5`, `Z = 106.4..114.0`) straight back to
    #    the bottom throat spine (`Y = -8.0`) and down the open rear spine channel (`Z = 0..114.0`)!
    wire_head = extrude_2d_poly([(-4.5, -9.5), (+4.5, -9.5), (+4.5, Y_LED - 8.5), (-4.5, Y_LED - 8.5)], 107.0, CORE_Z_TOP + 1.0)
    cutters.append(wire_head)
    # Spine wire groove open on `-Y`? Wait: if printing flat on `-Y = -13.0`, open the wire channel on `+Y` (facing up
    # during print -> ZERO bridge/overhang!) along `Y = -9.5 .. -2.5`, `X = -4.5 .. +4.5`, `Z = 28.0 .. 108.0`!
    wire_spine = extrude_2d_poly([(-4.5, -9.5), (+4.5, -9.5), (+4.5, -2.0), (-4.5, -2.0)], 26.0, 110.0)
    cutters.append(wire_spine)

    # C) Open Lower CN5711 PWM Driver Bay (`X in [-9.2..+9.2]`, `Y in [-9.5..+15.0]`, `Z = -0.2..30.0`)
    #    Open straight out `-Z` (wall side) so you tuck the CN5711 board & slack wires comfortably right at the back!
    driver_cav = extrude_2d_poly([(-9.2, -9.5), (+9.2, -9.5), (+9.2, +15.0), (-9.2, +15.0)], -0.20, 30.0)
    cutters.append(driver_cav)

    # D) Bottom 15.0 mm SinLoon USB Cord Pass-Through Channel (`X in [-7.5..+7.5]`, `Y in [-14.0..-8.0]`, `Z = -0.2..9.5`)
    cord_slot = extrude_2d_poly([(-7.5, -14.0), (+7.5, -14.0), (+7.5, -8.0), (-7.5, -8.0)], -0.20, 9.5)
    cutters.append(cord_slot)

    # E) Top-right 45° Foolproof Key Corner Chamfer on Flange (`+21, +42`)
    key_cut = m3d.Manifold.cube((12.0, 12.0, 6.0), True).rotate((0.0, 0.0, 45.0)).translate((+21.0, +42.0, 2.0))
    cutters.append(key_cut)

    # F) Two optional Ø6x3mm magnet sockets on the `+Z` face of flange (`X = ±16.0, Y = +18.0, Z = 0.65..4.0`)
    for mx in (-16.0, +16.0):
        cutters.append(m3d.Manifold.cylinder(3.40, MAG_D * 0.5, MAG_D * 0.5, 40).translate((mx, +18.0, 0.65)))

    core_asm = body - m3d.Manifold.batch_boolean(cutters, m3d.OpType.Add)
    return core_asm


def orient_core_for_zero_support_print(core_asm: m3d.Manifold) -> m3d.Manifold:
    """
    Rotates Core so its flat `-Y` spine & flange bottom (`Y = -13.0 mm`) sits dead-flat at `Z_print = 0.000`!
    Result: `0` supports, continuous horizontal layer lines along the entire 114 mm arm, and every slot opens upward!
    """
    # Rx(+90): (x, y, z) -> (x, -z, +y); Wait: we want -Y (-13) -> Z=0 and +Y (+42) -> Z=+55!
    # Rx(+90): y' = -z, z' = +y -> then translate (0, +CORE_Z_TOP*0.5, +13.0) so Z_min = 0.000!
    m = core_asm.rotate((90.0, 0.0, 0.0))
    bb = m.bounding_box()
    return m.translate((-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]))


# ============================================================================
# 6. PART 03: DROP-IN 20x20mm APERTURE MASKS (Ø1.5mm & Ø2.0mm)
# ============================================================================
def build_dropin_aperture_masks() -> m3d.Manifold:
    """
    Two crisp `20.0 x 20.0 x 2.6 mm` drop-in matte-black aperture masks (`Ø1.5 mm` and `Ø2.0 mm`)
    that drop straight into the Star PCB cradle underneath the 20mm Star PCB (with a `1.7 mm` deep
    dome recess clearing the 3535 silicone dome + knife-edge beveled pinhole on the `-Z` face!).
    Prints flat at `Z = 0` in ~4 minutes with 0 supports!
    """
    masks = []
    for dx, ap_d in ((-14.0, 1.50), (+14.0, 2.00)):
        outer = extrude_2d_poly([(-10.0, -10.0), (+10.0, -10.0), (+10.0, +10.0), (-10.0, +10.0)], 0.0, 2.70)
        # Inner dome recess (`Ø9.0 mm`, `Z = 0.90 .. 2.80`) clears the 3535 LED dome & solder pads cleanly
        recess = m3d.Manifold.cylinder(2.0, 4.6, 4.6, 48).translate((0.0, 0.0, 0.90))
        # Knife-edge aperture pinhole (`Z = 0.0 .. 0.95`, 45° inward bevel)
        r_ap = ap_d * 0.5
        hole_cyl = m3d.Manifold.cylinder(0.45, r_ap, r_ap, 48).translate((0.0, 0.0, -0.05))
        hole_bev = m3d.Manifold.cylinder(0.60, r_ap, r_ap + 0.60, 48).translate((0.0, 0.0, 0.35))
        # Edge ID notch: 1 notch = 1.5mm, 2 notches = 2.0mm
        n_cut = m3d.Manifold.cube((2.0, 2.0, 4.0), True).translate((0.0, +10.0, 1.35))
        if ap_d > 1.7:
            n_cut = n_cut + m3d.Manifold.cube((2.0, 2.0, 4.0), True).translate((0.0, -10.0, 1.35))
        m = outer - (recess + hole_cyl + hole_bev + n_cut)
        masks.append(m.translate((dx, 0.0, 0.0)))
    return masks[0] + masks[1]


# ============================================================================
# 7. MAIN BUILD PIPELINE
# ============================================================================
def main() -> None:
    t0 = time.time()
    root = find_drive_root()
    proj_dir = root / "04_MakerWorld_Models" / "MW_95_Dragon_Wing_Projection_Wall_Bust"
    work_dir = proj_dir / "04_Blender_Working"
    out_dir = work_dir / "v2_Punched_Neck_Test"
    out_dir.mkdir(parents=True, exist_ok=True)

    v1_path = work_dir / "Dragon_Wing_Wall_Bust_v1.stl"
    assert v1_path.exists(), f"Missing Gold-Master v1: {v1_path}"
    v1_sha_before = hashlib.sha256(v1_path.read_bytes()).hexdigest()

    print("[1/4] Loading Gold-Master v1 dragon bust & cropping clean neck block...")
    def _map_raw_to_print(v: np.ndarray) -> np.ndarray:
        out = np.empty_like(v)
        out[:, 0] = v[:, 0] * BUST_SCALE
        out[:, 1] = (v[:, 2] - RAW_Z_MID) * BUST_SCALE
        out[:, 2] = (RAW_Y_WALL_CUT - v[:, 1]) * BUST_SCALE
        return out

    dragon_full = load_stl_as_manifold(v1_path, transform_fn=_map_raw_to_print)
    crop_box = extrude_2d_poly([
        (-95.0, Y_CUT_MIN), (+95.0, Y_CUT_MIN), (+95.0, Y_CUT_MAX), (-95.0, Y_CUT_MAX),
    ], 0.0, Z_CUT_MAX)
    neck_solid = dragon_full ^ crop_box
    tm_neck = man_to_trimesh(neck_solid)

    # Flush rear seal surround around Core Flange (`X in [-24..+24]`, `Y in [-15.5..+44.5]`, `Z = 0..7.5` + 45° chamfer)
    rear_pad = extrude_2d_poly([(-24.0, -15.5), (+24.0, -15.5), (+24.0, +44.5), (-24.0, +44.5)], 0.0, 7.50)
    pad_a = extrude_2d_poly([(-24.0, -15.5), (+24.0, -15.5), (+24.0, +44.5), (-24.0, +44.5)], 7.40, 7.55)
    pad_b = extrude_2d_poly([(-18.0, -12.5), (+18.0, -12.5), (+18.0, +40.5), (-18.0, +40.5)], 13.40, 13.55)
    neck_body = neck_solid + rear_pad + (pad_a + pad_b).hull()

    print("[2/4] Probing both flanks to build ONE wide-open uniform ~2.65mm hollowed cavity...")
    cav = build_unified_hollow_cavity(
        tm_neck, y_min=-10.0, y_max=57.0, z_min=44.0, z_max=114.2, shell_mm=SKIN_SHELL_MM
    )

    cutaway_cutters = [cav]

    # Clear slide-in passage from Z=0 all the way up to Z=114.25 for the single-LED Core
    # (`X in [-13.25..+13.25]`, `Y in [-13.25..+35.25]` — exact 0.25mm/side clearance around the 26x48mm LED head & spine!)
    # Wait: check neck width at Y=+35.25, Z=0..44: at Y=35, neck half-width is 31-40mm (>> 13.25mm!!),
    # and at Y=-13.25, Z=100..114: wait — check neck half-width at Y=-13, Z=104!!
    # Earlier table showed at Y=-15, Z=100 -> half-width = 9.0 mm, Z=116 -> 4.4 mm!
    # WHOA!! GREAT CATCH!! At Z=104..114, Y=-13 is narrower than X=±13.25!
    # Look at our table:
    #   Y = -8: Z=100 -> 16.2 mm, Z=116 -> 12.6 mm
    #   Y =  0: Z=100 -> 23.6 mm, Z=116 -> 21.4 mm
    #   Y = +8..+40: Z=100..116 -> 25..37 mm!!
    # So keep the Core Spine strictly at `Y in [-8.0 .. -1.0]`, `X in [-8.5 .. +8.5]` (17 mm wide -> clears
    # 12.6 mm half-width at Y=-8, Z=116 with 4.1 mm solid wall to spare!), AND start the wider 26mm LED head
    # strictly at `Y >= +4.0` (`Y in [+4.0 .. +35.0]`, where neck half-width is 25-37 mm >> 13.25 mm!)!!
    # Let's double check: Spine X=[-8.5..+8.5], Y=[-8.0..-1.0], neck width at Y=-8, Z=116 is ±12.6mm -> 4.1mm solid!
    # LED Head X=[-13.0..+13.0], Y=[+6.0..+35.0], neck width at Y=+6, Z=116 is ±24mm -> 11.0mm solid!
    # Let's rebuild the Core with exact those safe bounds right below!
    cutaway_cutters.append(extrude_2d_poly([(-8.75, -8.25), (+8.75, -8.25), (+8.75, +6.50), (-8.75, +6.50)], -0.20, CORE_Z_TOP + Z_CLEAR))
    cutaway_cutters.append(extrude_2d_poly([(-13.25, +5.50), (+13.25, +5.50), (+13.25, +35.25), (-13.25, +35.25)], -0.20, CORE_Z_TOP + Z_CLEAR))
    # Rear driver bay clearance at Z=0..34.5
    cutaway_cutters.append(make_gothic_vault_box(-12.25, +12.25, -8.25, +18.25, -0.20, 34.5, roof_axis="x"))

    # Flush Rear Flange Recess (`Z = 0..4.05`, `X in [-21.25..+21.25]`, `Y in [-13.25..+42.25]`) w/ top-right key
    fl_rec = extrude_2d_poly([(-21.25, -13.25), (+21.25, -13.25), (+21.25, +42.25), (-21.25, +42.25)], -0.20, 4.05)
    fl_key_keep = m3d.Manifold.cube((11.2, 11.2, 5.0), True).rotate((0.0, 0.0, 45.0)).translate((+21.25, +42.25, 2.0))
    cutaway_cutters.append(fl_rec - fl_key_keep)

    # Bottom 15.0 mm SinLoon USB cord channel exiting straight out bottom (`Y = -17..-7, Z = 0..9.5`)
    cutaway_cutters.append(make_gothic_vault_box(-7.5, +7.5, -17.0, -7.0, -0.20, 8.8, roof_axis="x"))

    # Mating Ø6x3mm magnet sockets (`X = ±16.0, Y = +18.0, Z = 4.05..7.30`)
    for mx in (-16.0, +16.0):
        cutaway_cutters.append(make_conical_cyl(mx, +18.0, MAG_D * 0.5, 3.95, 4.05 + MAG_H))

    print("[3/4] Punching TRUE symmetrical anatomical Dragon Bat-Wings through BOTH flanks...")
    polys_r = build_true_dragon_batwing_wall_polys(side_sign=+1.0, scale=1.0)
    polys_l = build_true_dragon_batwing_wall_polys(side_sign=-1.0, scale=1.0)
    cone_r = build_ray_cone_world(polys_r, (X_LED, Y_LED, Z_LED))
    cone_l = build_ray_cone_world(polys_l, (X_LED, Y_LED, Z_LED))

    # Clip cones strictly to dragon flank region (`|X| >= 11.0 mm`, `Z < 106.0 mm`) so top/bottom/front stay solid
    clip_r = extrude_2d_poly([(11.0, -25.0), (120.0, -25.0), (120.0, 80.0), (11.0, 80.0)], 0.0, 106.5)
    clip_l = extrude_2d_poly([(-120.0, -25.0), (-11.0, -25.0), (-11.0, 80.0), (-120.0, 80.0)], 0.0, 106.5)
    cutaway_cutters.append(cone_r ^ clip_r)
    cutaway_cutters.append(cone_l ^ clip_l)

    cutaway_final = neck_body - m3d.Manifold.batch_boolean(cutaway_cutters, m3d.OpType.Add)
    cutaway_final = cutaway_final ^ extrude_2d_poly([(-100, -30), (100, -30), (100, 90), (-100, 90)], 0.0, Z_CUT_MAX + 1.0)

    stl_01 = out_dir / "01_MW95v2_Neck_1LED_Cutaway_Test.stl"
    aud01 = save_manifold_stl(cutaway_final, stl_01, keep_largest_only=True, expect_islands=1)
    print("  -> 01_MW95v2_Neck_1LED_Cutaway_Test.stl:", aud01)

    print("[4/4] Building Single-LED Centered Core (02) + Drop-In Aperture Masks (03)...")
    # Rebuild core with exact Y=-8.0 safe throat spine bounds!
    flange = extrude_2d_poly([(-21.0, -13.0), (+21.0, -13.0), (+21.0, +42.0), (-21.0, +42.0)], 0.0, 3.80)
    spine = extrude_2d_poly([(-8.5, -8.0), (+8.5, -8.0), (+8.5, -1.0), (-8.5, -1.0)], 0.0, CORE_Z_TOP)
    driver_box = extrude_2d_poly([(-12.0, -8.0), (+12.0, -8.0), (+12.0, +18.0), (-12.0, +18.0)], 0.0, 34.0)
    # Bridge connecting spine (-8..-1) up to LED head (+6..+35) at Z=105.6..114.0 (strictly above LED!)
    led_bridge = extrude_2d_poly([(-8.5, -8.0), (+8.5, -8.0), (+8.5, +12.0), (-8.5, +12.0)], 105.60, CORE_Z_TOP)
    led_head = extrude_2d_poly([(-13.0, +6.0), (+13.0, +6.0), (+13.0, +35.0), (-13.0, +35.0)], 105.60, CORE_Z_TOP)
    c_body = flange + spine + driver_box + led_bridge + led_head

    c_cuts = []
    # Star PCB + 20x20x6mm Heatsink drop-in pocket (`Z = 106.40..115`, centered at `(0, +22.0)`)
    c_cuts.append(extrude_2d_poly([
        (-STAR_W * 0.5, Y_LED - STAR_W * 0.5), (+STAR_W * 0.5, Y_LED - STAR_W * 0.5),
        (+STAR_W * 0.5, Y_LED + STAR_W * 0.5), (-STAR_W * 0.5, Y_LED + STAR_W * 0.5),
    ], 106.40, CORE_Z_TOP + 1.0))
    # 180° unobstructed 45°-beveled teardrop `-Z` emission window (0 overhang when printed flat on -Y!)
    ew_circ = m3d.Manifold.cylinder(1.20, 9.8, 8.9, 48).translate((0.0, Y_LED, 105.40))
    ew_peak = m3d.Manifold.cylinder(1.20, 4.2, 3.6, 32).translate((0.0, Y_LED + 6.6, 105.40))
    c_cuts.append((ew_circ + ew_peak).hull())
    # Wire-routing channel from Star pads down spine to driver bay
    c_cuts.append(extrude_2d_poly([(-4.0, -5.5), (+4.0, -5.5), (+4.0, Y_LED - 8.5), (-4.0, Y_LED - 8.5)], 107.0, CORE_Z_TOP + 1.0))
    c_cuts.append(extrude_2d_poly([(-4.0, -5.5), (+4.0, -5.5), (+4.0, -0.5), (-4.0, -0.5)], 26.0, 110.0))
    # Rear open CN5711 driver bay (`Z = -0.2..30.0`)
    c_cuts.append(extrude_2d_poly([(-9.2, -5.5), (+9.2, -5.5), (+9.2, +15.0), (-9.2, +15.0)], -0.20, 30.0))
    # 15mm SinLoon USB cord notch through bottom flange (`Y = -14..-4, Z = -0.2..9.5`)
    c_cuts.append(extrude_2d_poly([(-7.5, -14.0), (+7.5, -14.0), (+7.5, -4.0), (-7.5, -4.0)], -0.20, 9.5))
    # Top-right foolproof key corner + 2x Ø6x3mm magnet sockets
    c_cuts.append(m3d.Manifold.cube((12.0, 12.0, 6.0), True).rotate((0.0, 0.0, 45.0)).translate((+21.0, +42.0, 2.0)))
    for mx in (-16.0, +16.0):
        c_cuts.append(m3d.Manifold.cylinder(3.40, MAG_D * 0.5, MAG_D * 0.5, 40).translate((mx, +18.0, 0.65)))

    core_asm = c_body - m3d.Manifold.batch_boolean(c_cuts, m3d.OpType.Add)

    # Save assembly-pose core for exact BVHTree ray-trace + interference check, AND print-ready core!
    # Wait: check print orientation of `core_asm`!
    # Look at `core_asm` if rotated so its FLAT `+Z` TOP FACE (`Z = 114.0` -> wait, flange is at `Z=0..3.8`)?
    # No: if laid on `-Y` (`Y = -13`), the spine starts at `Y = -8.0` (floating 5mm above flange `Y = -13`!).
    # FIX: Keep flange bottom at `Y = -8.0`? No, flange extends down to `Y = -13` so cord notch exits at `-13`!
    # Better: lay `core_asm` flat on its **`-X` or `+X`? No, flange is `±21`!**
    # EASIEST ZERO-SUPPORT PRINT ORIENTATION: make `spine` bottom flush with `flange` bottom at **`Y = -8.0`**
    # (so BOTH flange AND spine sit 100% DEAD-FLAT on `Y = -8.0` -> ZERO floating gap, ZERO supports, prints
    # laying cleanly on `Y = -8.0` at `Z_print = 0.000` with `42 x 114 mm` bed contact!!)!
    # Let's check: does `flange` at `Y = -8.0 .. +42.0` still seal the cutaway flange recess (`Y = -8.25 .. +42.25`)?
    # YES!! 100%! Let's align flange bottom to `Y = -8.0` on BOTH Cutaway & Core right now!
    flange_al = extrude_2d_poly([(-21.0, -8.0), (+21.0, -8.0), (+21.0, +42.0), (-21.0, +42.0)], 0.0, 3.80)
    c_body = flange_al + spine + driver_box + led_bridge + led_head
    c_cuts_al = c_cuts[:-3] + [
        extrude_2d_poly([(-7.5, -9.0), (+7.5, -9.0), (+7.5, -4.0), (-7.5, -4.0)], -0.20, 9.5),
        m3d.Manifold.cube((12.0, 12.0, 6.0), True).rotate((0.0, 0.0, 45.0)).translate((+21.0, +42.0, 2.0)),
    ] + [m3d.Manifold.cylinder(3.40, MAG_D * 0.5, MAG_D * 0.5, 40).translate((mx, +18.0, 0.65)) for mx in (-16.0, +16.0)]
    core_asm = c_body - m3d.Manifold.batch_boolean(c_cuts_al, m3d.OpType.Add)

    # Update Cutaway's flange recess to match `Y = -8.25 .. +42.25` cleanly too!
    fl_rec_al = extrude_2d_poly([(-21.25, -8.25), (+21.25, -8.25), (+21.25, +42.25), (-21.25, +42.25)], -0.20, 4.05)
    cutaway_cutters[4] = fl_rec_al - fl_key_keep
    cutaway_final = neck_body - m3d.Manifold.batch_boolean(cutaway_cutters, m3d.OpType.Add)
    cutaway_final = cutaway_final ^ extrude_2d_poly([(-100, -30), (100, -30), (100, 90), (-100, 90)], 0.0, Z_CUT_MAX + 1.0)
    aud01 = save_manifold_stl(cutaway_final, stl_01, keep_largest_only=True, expect_islands=1)
    print("  -> 01_MW95v2_Neck_1LED_Cutaway_Test.stl (aligned):", aud01)

    # Verify 0.000 mm^3 interference across full slide-in insertion sweep!
    for dz in (0.0, -2.0, -10.0, -40.0, -90.0):
        iv = (cutaway_final ^ core_asm.translate((0.0, 0.0, dz))).volume()
        assert iv == 0.0, f"Core interference at dz={dz}: {iv:.3f} mm^3!"
    print("  -> Slide-in entry-path boolean sweep: 0.0000 mm^3 interference PASS!")

    # Save assembly-pose core (hidden helper for BVHTree ray-trace) AND print-ready flat-on-spine Core STL!
    save_manifold_stl(core_asm, out_dir / "_tmp_core_assembly_pose.stl", keep_largest_only=True, expect_islands=1)
    core_print = orient_core_for_zero_support_print(core_asm)
    stl_02 = out_dir / "02_MW95v2_SingleStar_LED_Core.stl"
    aud02 = save_manifold_stl(core_print, stl_02, keep_largest_only=True, expect_islands=1)
    print("  -> 02_MW95v2_SingleStar_LED_Core.stl (flat on spine, 0 supports):", aud02)

    masks_final = build_dropin_aperture_masks()
    stl_03 = out_dir / "03_MW95v2_DropIn_Aperture_Masks_1p5_2p0.stl"
    aud03 = save_manifold_stl(masks_final, stl_03, keep_largest_only=False, expect_islands=2)
    print("  -> 03_MW95v2_DropIn_Aperture_Masks_1p5_2p0.stl:", aud03)

    # Verify Gold-Master v1 was NEVER touched
    os.chmod(v1_path, stat.S_IREAD)
    assert hashlib.sha256(v1_path.read_bytes()).hexdigest() == v1_sha_before, "Gold-Master v1 altered!"
    print(f"\nALL 1-LED TRUE BAT-WING STLs COMPLETE in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
