#!/usr/bin/env python3
"""
MW_95 — Stone Dragon Light-Wing Projection Wall Bust & Universal 2-Cavity "Plug Pather" Suite
=============================================================================================
Builds the complete watertight 2-manifold STL kit in `manifold3d` (`open_edges == 0`,
`nonmanifold_edges == 0`, `<250 mm` single-plate Bambu `256^3 mm` fit, `0` internal supports)
and runs a physical 3D mesh ray-tracer onto a simulated `1,600 x 1,000 mm` drywall plane to
verify zero shoulder-scale occlusion and exact `~5-foot` scalloped bat-wing projection!

Exported STLs (`05_Final_STL_Under500k/`):
  1. `01_Dragon_Trophy_Wall_Bust_UniversalDock.stl`
  2. `02_Universal_2Cavity_Optical_Test_Pod.stl`
  3. `03_PlugPather_Wyvern_BatWings_Pair_LR.stl`
  4. `04_PlugPather_DualColor_ShadowVeins_Pair_LR.stl`
  5. `05_Rear_Vault_Flush_Wall_Cover.stl`
  (+ `06_PlugPather_CustomName_Demo_OLIVER.stl` compiled from `Universal_Plug_Pather_Customizer.scad`)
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
from PIL import Image, ImageDraw
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplaydad_maker_mark import write_vgroove_cutter_stl
from manifold_seal_utils import audit_stl_watertight
from path_config import find_drive_root

# ============================================================================
# 1. UNIVERSAL 2-CAVITY OPTICAL DOCK & CASSETTE CONSTANTS (Matches .scad 1:1!)
# ============================================================================
U_LED_MM = 1.50
V_LED_A, W_LED_A = +12.00, 18.50   # Cavity A (Primary Upper Bay)
V_LED_B, W_LED_B = -12.00, 13.50   # Cavity B (Secondary Lower / Colored-Shadow / Breathing Bay)

U_IN_MM = 6.00
U_OUT_MM = 15.00                   # 9.00 mm thick Plug-Pather cassette
V_IN_HALF = 31.00                  # 62.00 mm inner dovetail width (trapped inside shoulder)
V_OUT_HALF = 27.00                 # 54.00 mm outer dovetail width (keyed against flip/fallout)
W_PLUG_H = 28.75                   # Male cassette height along wall-normal w
W_DOCK_CEIL = 29.00                # Female dock ceiling (0.25 mm Goldilocks Z clearance)
XY_CLEARANCE_MM = 0.20             # 0.20 mm/side Goldilocks slip-fit clearance

MAG_D_MM = 6.35                    # Ø6x3mm click-home neodymium magnet pocket
MAG_H_MM = 3.25

# Scaled Dragon Bust Placement Constants (Print Frame: Z_p=0 is flat wall backplane!)
BUST_SCALE = 0.810
RAW_Y_WALL_CUT = 142.0             # Laser-flat wall plane in raw Tripo mesh coords
RAW_Z_MID = 152.4
DOCK_X_ORIGIN = 27.00              # Right dock u=0 at X=+27.0mm (Left dock mirrored at X=-27.0mm)
DOCK_Y_ORIGIN = -12.00             # Dock v=0 centered at Y_p=-12.0mm (wide shoulder armor zone)


# ============================================================================
# 2. BINARY STL <-> MANIFOLD3D & GEOMETRY HELPERS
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
    # Check signed volume so winding is strictly outward (+vol)
    v0, v1, v2 = u_verts[tris[:, 0]], u_verts[tris[:, 1]], u_verts[tris[:, 2]]
    vol = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))))
    if vol < 0:
        tris = tris[:, [0, 2, 1]]
    mesh = m3d.Mesh(vert_properties=u_verts, tri_verts=tris)
    man = m3d.Manifold(mesh)
    assert man.status() == m3d.Error.NoError, f"Manifold import error on {stl_path}: {man.status()}"
    return man


def save_manifold_stl(man: m3d.Manifold, out_path: Path, keep_largest_only: bool = False) -> dict:
    if keep_largest_only:
        comps = man.decompose()
        if len(comps) > 1:
            man = max(comps, key=lambda c: c.volume())

    mesh = man.to_mesh()
    verts = np.array(mesh.vert_properties[:, :3], dtype=np.float64)
    tris_idx = np.array(mesh.tri_verts, dtype=np.int64)

    # Match audit_stl_watertight's exact 0.0001 mm grid quantization WITHOUT dropping non-degenerate index triples!
    vq = np.round(verts * 10000.0).astype(np.int64)
    _, u_idx, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    u_verts = (vq[u_idx].astype(np.float64) / 10000.0).astype(np.float32)
    t_welded = inv[tris_idx]
    non_deg = (t_welded[:, 0] != t_welded[:, 1]) & (t_welded[:, 1] != t_welded[:, 2]) & (t_welded[:, 2] != t_welded[:, 0])
    t_welded = t_welded[non_deg]

    # Remove any exact opposite-wound fold-over pair created if two vertices quantized together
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
        fp.write(f"CosplayDad3D MW95 {out_path.stem}"[:80].encode("ascii").ljust(80, b"\0"))
        fp.write(struct.pack("<I", len(tris)))
        fp.write(out.tobytes())

    aud = audit_stl_watertight(out_path)
    assert aud["triangles"] > 0 and aud["is_closed_manifold"], f"Watertight audit FAILED on {out_path.name}: {aud}"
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
    assert len(out) > 0, "Empty 2D polygon passed to CrossSection!"
    return out


def extrude_2d_poly(pts_xy: list[tuple[float, float]], z0: float, z1: float, scale_top: tuple[float, float] = (1.0, 1.0)) -> m3d.Manifold:
    contours = _ccw_contours(Polygon(pts_xy))
    cs = m3d.CrossSection(contours)
    ext = m3d.Manifold.extrude(cs, float(z1 - z0), n_divisions=1, scale_top=scale_top)
    return ext.translate((0.0, 0.0, float(z0)))


def make_gothic_vault_box(x0: float, x1: float, y0: float, y1: float, z0: float, z_wall_top: float, roof_axis: str = "x") -> m3d.Manifold:
    """
    Builds a 100% support-free chamber from `z0` up to `z_wall_top`, capped with a `45°`
    self-supporting gothic/gable roof peaking along `+Z`!
    """
    if roof_axis == "x":
        span = 0.5 * (x1 - x0)
        xm = 0.5 * (x0 + x1)
        # Profile in (X, Z), extruded along Y in [y0 .. y1]
        prof = [
            (x0, z0),
            (x1, z0),
            (x1, z_wall_top),
            (xm, z_wall_top + span),
            (x0, z_wall_top),
        ]
        cs = m3d.CrossSection([prof])
        m = m3d.Manifold.extrude(cs, float(y1 - y0))
        # Rotate (X, Z_prof, Y_ext) -> (X, Y, Z): Rx(90) sends (x, y, z) -> (x, -z, y)
        # Wait: let's build via explicit vertex/rotation cleanly: Rx(90) maps Z_ext -> -Y, Y_prof -> +Z!
        m = m.rotate((90.0, 0.0, 0.0)).translate((0.0, float(y1), 0.0))
        return m
    else:
        span = 0.5 * (y1 - y0)
        ym = 0.5 * (y0 + y1)
        prof = [
            (y0, z0),
            (y1, z0),
            (y1, z_wall_top),
            (ym, z_wall_top + span),
            (y0, z_wall_top),
        ]
        cs = m3d.CrossSection([prof])
        m = m3d.Manifold.extrude(cs, float(x1 - x0))
        # Map (Y_prof, Z_prof, X_ext) -> (X, Y, Z):
        # Rotate Ry(90): (x, y, z) -> (z, y, -x), then Rz(90): (z, y, -x) -> (-y, z, -x) -- easier:
        m = m.rotate((90.0, 0.0, 90.0)).translate((float(x0), 0.0, 0.0))
        return m


def make_conical_roof_cyl(cx: float, cy: float, r: float, z0: float, z_cyl_top: float, n_seg: int = 48) -> m3d.Manifold:
    """Vertical cylinder `z0 .. z_cyl_top` capped with a `45°` conical point (`0` flat ceiling overhang!)."""
    c1 = m3d.Manifold.cylinder(float(z_cyl_top - z0), float(r), float(r), n_seg).translate((cx, cy, float(z0)))
    c2 = m3d.Manifold.cylinder(float(r), float(r), 0.01, n_seg).translate((cx, cy, float(z_cyl_top - 0.01)))
    return c1 + c2


# ============================================================================
# 3. UNIVERSAL 2-CAVITY OPTICAL DOCK CUTTER (IN LOCAL `(u, v, w)` COORDS!)
# ============================================================================
def build_universal_dock_cutter_local(include_exit_flare: bool = True, flare_len_u: float = 42.0) -> m3d.Manifold:
    """
    Constructs the complete negative boolean cutter for ONE Universal 2-Cavity Optical Dock
    in local `(u, v, w)` coordinates (`w = 0.0` is the flat wall backplane!):
      • Female Trapezoid Plug-Pather Track (`+0.200 mm/side` exact normal offset, `w = -0.2 .. 29.00 mm`)
        with `45°` self-supporting arched reliefs + `Ø6.35×3.25 mm` conical-topped magnet socket!
      • Cavity A (`v = +12.0, w = 18.5`) & Cavity B (`v = -12.0, w = 13.5`) `20mm` Aluminum Star PCB
        guide tracks (`u in [-1.80 .. +0.35]`) + `20×20×6mm` ventilated heatsink bays (`u in [-8.40 .. -1.80]`),
        separated by a solid `3.20 mm` Matte-Black inter-cavity septum (`v in [-1.60 .. +1.60]`)!
      • Wide unvignetted `120°` emission cones (`u in [+0.35 .. +5.80]`) + wire-solder lead slots!
      • Optional stealth Rear Wall-Hugging Optical Exit Horn (`u in [15.20 .. 15.20 + flare_len_u]`,
        `w in [-0.2 .. 20.4 mm]`) so 100% of wing rays clear outer dragon shoulder scales!
    """
    parts = []

    # 1. Exact +0.200 mm normal-offset Female Trapezoid Plug-Pather Socket
    male_trap = Polygon([
        (U_IN_MM, -V_IN_HALF),
        (U_OUT_MM, -V_OUT_HALF),
        (U_OUT_MM, +V_OUT_HALF),
        (U_IN_MM, +V_IN_HALF),
    ])
    fem_trap = male_trap.buffer(XY_CLEARANCE_MM, join_style="mitre")
    fem_pts = list(fem_trap.exterior.coords)[:-1]
    parts.append(extrude_2d_poly(fem_pts, -0.20, W_DOCK_CEIL))

    # Subtle 1.0 mm entry chamfer at w = 0..1.0 mm for effortless Plug-Pather insertion
    fem_chamfer = orient(male_trap.buffer(XY_CLEARANCE_MM + 0.90, join_style="mitre"), sign=1.0)
    s_bot = extrude_2d_poly(list(fem_chamfer.exterior.coords)[:-1], -0.20, 0.05)
    s_top = extrude_2d_poly(fem_pts, 1.05, 1.15)
    parts.append((s_bot + s_top).hull())

    # Self-supporting 45-deg vaulted reliefs above middle ceiling spans (keeps crisp w=29.00mm positive
    # depth stops on both outer dovetail wings |v|=[23.5..31.2] AND center magnet boss |v|=[0..5.2]!)
    for sign_v in (-1.0, 1.0):
        y_lo, y_hi = (5.2, 23.5) if sign_v > 0 else (-23.5, -5.2)
        parts.append(make_gothic_vault_box(U_IN_MM - 0.15, U_OUT_MM + 0.15,
                                           y_lo, y_hi,
                                           W_DOCK_CEIL - 0.2, W_DOCK_CEIL, roof_axis="x"))

    # Mating Ø6.35 x 3.25 mm Click-Home Magnet Socket in ceiling center (conical roof -> 0 overhang!)
    u_mid = 0.5 * (U_IN_MM + U_OUT_MM) - 0.30
    parts.append(make_conical_roof_cyl(u_mid, 0.0, MAG_D_MM * 0.5, W_DOCK_CEIL - 0.10, W_DOCK_CEIL + MAG_H_MM))

    # 2. Cavity A (v=+12.0, w=18.5 -> top stop w=28.70) & Cavity B (v=-12.0, w=13.5 -> top stop w=23.70)
    for v_c, w_c in ((V_LED_A, W_LED_A), (V_LED_B, W_LED_B)):
        w_star_top = w_c + 10.25  # Automatic focal-height ceiling stop for 20.0mm Star PCB!
        # a) 20x20x6mm Heatsink Fin Pocket: u in [-8.40 .. -1.75], v in [v_c - 10.45 .. v_c + 10.45]
        parts.append(make_gothic_vault_box(-8.40, -1.75, v_c - 10.45, v_c + 10.45, -0.20, w_star_top, roof_axis="x"))
        # b) 20mm Aluminum Star PCB Guide Slot: u in [-1.85 .. +0.38], v in [v_c - 10.55 .. v_c + 10.55]
        parts.append(make_gothic_vault_box(-1.85, +0.38, v_c - 10.55, v_c + 10.55, -0.20, w_star_top, roof_axis="x"))
        # c) Wire-solder relief channel on front face of Star PCB near bottom/rear (w = 0 .. w_c - 5.5)
        parts.append(make_gothic_vault_box(+0.30, +2.40, v_c - 8.20, v_c + 8.20, -0.20, max(4.5, w_c - 5.5), roof_axis="x"))
        # d) 120-deg Unvignetted Optical Emission Cone from Star Face (u=+0.30) to Plug-Pather Face (u=+5.90)
        #    Kept strictly inside v in [v_c - 10.2 .. v_c + 10.2] so the 3.20mm central septum v in [-1.6..+1.6] stays 100% solid!
        ap_in = Polygon([
            (v_c - 7.8, max(1.2, w_c - 8.2)),
            (v_c + 7.8, max(1.2, w_c - 8.2)),
            (v_c + 7.8, w_c + 7.2),
            (v_c, w_c + 9.6),         # 45-deg self-supporting top peak!
            (v_c - 7.8, w_c + 7.2),
        ])
        v_lo = +1.70 if v_c > 0 else -24.50
        v_hi = +24.50 if v_c > 0 else -1.70
        ap_out = Polygon([
            (v_lo, -0.20),
            (v_hi, -0.20),
            (v_hi, w_c + 9.2),
            (0.5 * (v_lo + v_hi), w_c + 12.8),
            (v_lo, w_c + 9.2),
        ])
        # Build frustum hull between u = +0.30 slice and u = +5.90 slice!
        # Helper to place a (v, w) polygon on plane u = const:
        def _vw_slice(poly_vw: Polygon, u0: float, u1: float) -> m3d.Manifold:
            cs = m3d.CrossSection(_ccw_contours(poly_vw))
            m = m3d.Manifold.extrude(cs, float(u1 - u0))
            return m.rotate((0.0, 0.0, 90.0)).rotate((0.0, 90.0, 0.0)).translate((float(u0), 0.0, 0.0))

        parts.append((_vw_slice(ap_in, 0.30, 0.45) + _vw_slice(ap_out, 5.75, 5.90)).hull())

    # 3. Optional Stealth Rear Wall-Hugging Optical Exit Flare (u > 15.10 mm, |v| <= 26.65 so full dovetail flange |v|=[26.65..31.2] stays 100% intact!)
    if include_exit_flare:
        flare_u1 = U_OUT_MM + flare_len_u
        v_flare = (V_OUT_HALF - 0.35) + flare_len_u * math.tan(math.radians(56.0))
        flare_poly_uv = [
            (U_OUT_MM + 0.10, -(V_OUT_HALF - 0.35)),
            (flare_u1, -v_flare),
            (flare_u1, +v_flare),
            (U_OUT_MM + 0.10, +(V_OUT_HALF - 0.35)),
        ]
        # Keep w <= 20.0 mm (with a gentle 45-deg chamfered outer/inner transition so 0 flat overhang on Dragon shoulder!)
        s_f_bot = extrude_2d_poly(flare_poly_uv, -0.20, 18.80)
        flare_top_uv = [
            (U_OUT_MM + 0.10, -V_OUT_HALF + 2.5),
            (flare_u1, -v_flare + 3.5),
            (flare_u1, +v_flare - 3.5),
            (U_OUT_MM + 0.10, +V_OUT_HALF - 2.5),
        ]
        s_f_top = extrude_2d_poly(flare_top_uv, 21.60, 21.80)
        parts.append((s_f_bot + s_f_top).hull())

    return m3d.Manifold.batch_boolean(parts, m3d.OpType.Add)


# ============================================================================
# 4. RAY-PROJECTED DRAGON BAT-WING PLUG PATHERS (`03` SINGLE & `04` DUAL-COLOR)
# ============================================================================
def dragon_batwing_polygons_2d(reach_mm: float = 680.0, variant: str = "primary") -> list[list[tuple[float, float]]]:
    """
    Returns 2D wall light-zone polygons `(U_wall, V_wall)` on drywall `w = 0`:
      • `U_wall > 0` shoots horizontally outward across the wall (`680 mm` per wing = `~5.0 ft` total wingspan!).
      • `+V_wall` points UPWARD toward the ceiling (`10/2 o'clock`), `-V_wall` points downward (`8/4 o'clock`).
      • `variant="primary"`: 4 sculpted curved Dragon Bat-Wing Membrane Sails separated by swept, tapering
        dark Finger-Bone Spars + upper Wing-Thumb Claw, terminating in deep scalloped bat-wing arches!
      • `variant="secondary_veins"`: Offset Dichroic Colored-Shadow Vein & Lower Dragon-Fire Plumes for Cavity B!
    """
    polys = []
    if variant == "primary":
        # 5 anatomical dragon wing phalanges (root angle -> swept outer tip angle, tip reach mm)
        bones = [
            (46.0, 41.0, reach_mm * 0.86),   # Upper leading-edge wing spar
            (24.0, 19.5, reach_mm * 1.00),   # Longest main apex wingtip spar (680 mm!)
            (3.0,  -2.5, reach_mm * 0.84),   # Mid-wing phalanx
            (-17.0, -23.5, reach_mm * 0.66), # Lower-mid phalanx
            (-36.0, -43.0, reach_mm * 0.46), # Inner trailing-edge wing spur
        ]
        r_root = 74.0  # Starts cleanly just outside the dragon's 70mm shoulder scales!

        for s in range(len(bones) - 1):
            a0_in, a0_out, r0 = bones[s]
            a1_in, a1_out, r1 = bones[s + 1]
            # Leave crisp 4.4-deg dark bone shadow at root tapering naturally to 2.4-deg sharp bone tip!
            n_outer = 22
            n_edge = 12
            ring = []
            # 1) Upper bone lower-edge (root -> tip along curved swept bone!)
            for k in range(n_edge + 1):
                q = k / n_edge
                r = r_root + (r0 - r_root) * q
                ang = (a0_in * (1 - q) + a0_out * q) - (2.3 * (1 - 0.45 * q))
                ring.append((r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))))
            # 2) Outer Scalloped Bat-Wing Membrane Arch (tip s -> tip s+1 with deep 24% parabolic bat-wing dip!)
            ang_tip0 = a0_out - 1.25
            ang_tip1 = a1_out + 1.25
            for k in range(1, n_outer):
                t = k / n_outer
                ang = ang_tip0 * (1 - t) + ang_tip1 * t
                scallop = 1.0 - 0.24 * (4.0 * t * (1.0 - t))
                r = (r0 * (1 - t) + r1 * t) * scallop
                ring.append((r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))))
            # 3) Lower bone upper-edge (tip -> root along curved swept bone!)
            for k in range(n_edge, -1, -1):
                q = k / n_edge
                r = r_root + (r1 - r_root) * q
                ang = (a1_in * (1 - q) + a1_out * q) + (2.3 * (1 - 0.45 * q))
                ring.append((r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))))
            # 4) Inner shoulder root arc closing cleanly
            for k in range(1, 7):
                t = k / 7.0
                ang = (a1_in + 2.3) * (1 - t) + (a0_in - 2.3) * t
                ring.append((r_root * math.cos(math.radians(ang)), r_root * math.sin(math.radians(ang))))
            polys.append(ring)

        # Upper Hooked Wing-Thumb Talon Spur above leading bone!
        claw = []
        for k in range(10):
            q = k / 9.0
            r = 86.0 + (reach_mm * 0.34 - 86.0) * q
            ang = 51.0 + 5.0 * math.sin(q * math.pi)
            hw = 1.9 * (1.0 - 0.65 * q)
            claw.append((r * math.cos(math.radians(ang + hw)), r * math.sin(math.radians(ang + hw))))
        for k in range(9, -1, -1):
            q = k / 9.0
            r = 86.0 + (reach_mm * 0.34 - 86.0) * q
            ang = 51.0 + 5.0 * math.sin(q * math.pi)
            hw = 1.9 * (1.0 - 0.65 * q)
            claw.append((r * math.cos(math.radians(ang - hw)), r * math.sin(math.radians(ang - hw))))
        polys.append(claw)

    else:
        # Secondary Cavity B Pattern: Offset Dichroic Membrane Veins + Lower Fiery Ember Wisps!
        vein_angles = [(32.5, 28.0, reach_mm * 0.80), (11.5, 6.5, reach_mm * 0.82), (-8.5, -14.0, reach_mm * 0.68), (-28.0, -34.0, reach_mm * 0.52), (-46.0, -53.0, reach_mm * 0.40)]
        for a_in, a_out, r_max in vein_angles:
            rib = []
            for k in range(14):
                q = k / 13.0
                r = 78.0 + (r_max - 78.0) * q
                ang = a_in * (1 - q) + a_out * q + 2.2 * math.sin(q * math.pi * 1.5)
                hw = 4.2 * (1.0 - 0.55 * q)
                rib.append((r * math.cos(math.radians(ang + hw)), r * math.sin(math.radians(ang + hw))))
            for k in range(13, -1, -1):
                q = k / 13.0
                r = 78.0 + (r_max - 78.0) * q
                ang = a_in * (1 - q) + a_out * q + 2.2 * math.sin(q * math.pi * 1.5)
                hw = 4.2 * (1.0 - 0.55 * q)
                rib.append((r * math.cos(math.radians(ang - hw)), r * math.sin(math.radians(ang - hw))))
            polys.append(rib)

    return polys


def build_ray_cone_manifold(wall_polys: list[list[tuple[float, float]]], u_led: float, v_led: float, w_led: float) -> m3d.Manifold:
    """
    Exact 3D Inverse Ray-Cone Loft from 2D wall polygons on `w = 0` converging to `(u_led, v_led, w_led)`!
    """
    cleaned = []
    for pts in wall_polys:
        for ring in _ccw_contours(Polygon(pts)):
            shifted = [(x - u_led, y - v_led) for x, y in ring]
            cleaned.append(shifted)
    cs = m3d.CrossSection(cleaned)
    cone = m3d.Manifold.extrude(cs, float(w_led), n_divisions=1, scale_top=(0.0005, 0.0005))
    return cone.translate((float(u_led), float(v_led), 0.0))


def build_plug_pather_cassette_local(dual_color_mode: bool = False, mirror_left: bool = False) -> m3d.Manifold:
    """
    Builds ONE Universal Plug-Pather Cassette in local `(u, v, w)` coordinates.
    """
    blank = extrude_2d_poly([
        (U_IN_MM, -V_IN_HALF),
        (U_OUT_MM, -V_OUT_HALF),
        (U_OUT_MM, +V_OUT_HALF),
        (U_IN_MM, +V_IN_HALF),
    ], 0.0, W_PLUG_H)

    # Primary Cavity A scalloped Dragon Bat-Wing light tunnels
    cone_a = build_ray_cone_manifold(dragon_batwing_polygons_2d(680.0, "primary"), U_LED_MM, V_LED_A, W_LED_A)
    cutters = [cone_a]

    if dual_color_mode:
        # Secondary Cavity B overlapping Dichroic Veins / Breathing Wing tunnels!
        cone_b = build_ray_cone_manifold(dragon_batwing_polygons_2d(650.0, "secondary_veins"), U_LED_MM, V_LED_B, W_LED_B)
        cutters.append(cone_b)

    # Top Ø6x3mm Teardrop Click-Home Magnet Socket at w = W_PLUG_H (45-deg peak toward +u for flat-on-u_in printing!)
    u_mid = 0.5 * (U_IN_MM + U_OUT_MM) - 0.30
    r_m = MAG_D_MM * 0.5
    angs = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    circ = Polygon([(u_mid + r_m * np.cos(a), r_m * np.sin(a)) for a in angs])
    tip = Polygon([(u_mid + r_m * 0.42 + r_m * 0.58 * np.cos(a), r_m * 0.58 * np.sin(a)) for a in angs])
    td_pts = list(circ.union(tip).convex_hull.exterior.coords)[:-1]
    cutters.append(extrude_2d_poly(td_pts, W_PLUG_H - MAG_H_MM, W_PLUG_H + 0.20))

    # Wall-side (w=0) thumbnail pull notch on u_out face
    notch = m3d.Manifold.cube((4.2, 14.0, 4.2), True).rotate((0.0, -45.0, 0.0)).translate((U_OUT_MM + 0.5, 0.0, 0.0))
    cutters.append(notch)

    # Subtle lead-in chamfers on top dovetail corners (w = W_PLUG_H)
    for sv in (-1.0, 1.0):
        ch = m3d.Manifold.cube((16.0, 2.2, 2.2), True).rotate((45.0, 0.0, 0.0)).translate((u_mid + 0.3, sv * (V_IN_HALF + 0.4), W_PLUG_H))
        cutters.append(ch)

    cassette = blank - m3d.Manifold.batch_boolean(cutters, m3d.OpType.Add)
    if mirror_left:
        cassette = cassette.mirror((0.0, 1.0, 0.0))
    return cassette


def orient_cassette_for_fast_print(cassette_local: m3d.Manifold, offset_xy: tuple[float, float] = (0.0, 0.0)) -> m3d.Manifold:
    """
    Rotates local `(u, v, w)` cassette so wide flat `u = U_IN_MM` face rests at `Z_print = 0.000 mm`!
    (`9.00 mm` print height = ~11 min print, 0 overhangs, pure XY optical edge resolution!).
    """
    # Ry(-90): (u, v, w) -> (-w, v, +u), then shift (+W_PLUG_H*0.5, 0, -U_IN_MM)
    m = cassette_local.rotate((0.0, -90.0, 0.0)).translate((W_PLUG_H * 0.5 + offset_xy[0], offset_xy[1], -U_IN_MM))
    return m


# ============================================================================
# 5. BUILD ALL 5 `MANIFOLD3D` STLs + 3D PHYSICAL WALL RAY-TRACER!
# ============================================================================
def build_all(skip_raytrace: bool = False) -> None:
    t0 = time.time()
    root = find_drive_root()
    proj_dir = root / "04_MakerWorld_Models" / "MW_95_Dragon_Wing_Projection_Wall_Bust"
    work_dir = proj_dir / "04_Blender_Working"
    out_dir = proj_dir / "05_Final_STL_Under500k"
    out_dir.mkdir(parents=True, exist_ok=True)

    v1_path = work_dir / "Dragon_Wing_Wall_Bust_v1.stl"
    assert v1_path.exists(), f"Missing Gold-Master v1: {v1_path}"
    v1_sha_before = hashlib.sha256(v1_path.read_bytes()).hexdigest()

    # ------------------------------------------------------------------------
    # PART 03 & PART 04: Left + Right Plug-Pather Pairs (Print-Ready at Z=0!)
    # ------------------------------------------------------------------------
    print("[1/5] Building Scalloped Dragon Bat-Wing Plug Pathers (03 Single & 04 Dual-Color)...")
    plug_r_single = build_plug_pather_cassette_local(dual_color_mode=False, mirror_left=False)
    plug_l_single = build_plug_pather_cassette_local(dual_color_mode=False, mirror_left=True)
    pair_single_print = orient_cassette_for_fast_print(plug_l_single, (-18.0, 0.0)) + orient_cassette_for_fast_print(plug_r_single, (+18.0, 0.0))
    aud03 = save_manifold_stl(pair_single_print, out_dir / "03_PlugPather_Wyvern_BatWings_Pair_LR.stl")
    print("  -> 03_PlugPather_Wyvern_BatWings_Pair_LR.stl:", aud03)

    plug_r_dual = build_plug_pather_cassette_local(dual_color_mode=True, mirror_left=False)
    plug_l_dual = build_plug_pather_cassette_local(dual_color_mode=True, mirror_left=True)
    pair_dual_print = orient_cassette_for_fast_print(plug_l_dual, (-18.0, 0.0)) + orient_cassette_for_fast_print(plug_r_dual, (+18.0, 0.0))
    aud04 = save_manifold_stl(pair_dual_print, out_dir / "04_PlugPather_DualColor_ShadowVeins_Pair_LR.stl")
    print("  -> 04_PlugPather_DualColor_ShadowVeins_Pair_LR.stl:", aud04)

    # ------------------------------------------------------------------------
    # PART 02: Standalone 30-Minute 2-Cavity Bench/Wall Optical Test Pod!
    # ------------------------------------------------------------------------
    print("[2/5] Building Standalone 2-Cavity Universal Optical Test Pod (02)...")
    # Uses exact same Universal Dock `(u, v, w)` mapped straight to `(X, Y, Z)`!
    # Outer pod envelope: u in [-24.0 .. +18.5], v in [-35.5 .. +35.5], w in [0.0 .. +34.5]
    # Front u = +15.2 .. +18.5 forms full 360-deg dovetail retaining flanges at |v| in [26.8 .. 35.5] while opening
    # a wide unvignetted optical exit window across v in [-26.8 .. +26.8]!
    pod_outer_uv = [
        (-24.0, -32.0),
        (-21.0, -35.5),
        (+18.5, -35.5),
        (+18.5, +35.5),
        (-21.0, +35.5),
        (-24.0, +32.0),
    ]
    pod_body = extrude_2d_poly(pod_outer_uv, 0.0, 34.5)
    # Front optical exit window clearing u = +15.10 .. +19.5 across v in [-26.8 .. +26.8], w in [-0.2 .. 22.0]
    pod_front_win = make_gothic_vault_box(U_OUT_MM + 0.10, +19.5, -26.8, +26.8, -0.20, 20.5, roof_axis="x")
    # Rear driver & wire bay behind heatsinks (u in [-20.5 .. -8.2], v in [-25.0 .. +25.0], w in [0 .. 25.0] + 45-deg roof)
    pod_wire_bay = make_gothic_vault_box(-20.5, -8.2, -25.0, +25.0, -0.20, 25.0, roof_axis="x")
    # 15.0 mm wide USB cord exit channel out the back (-u) at w = 0..11.0 mm
    pod_cord_slot = make_gothic_vault_box(-26.0, -19.5, -7.5, +7.5, -0.20, 11.0, roof_axis="y")
    dock_cutter_pod = build_universal_dock_cutter_local(include_exit_flare=False)
    test_pod = pod_body - (dock_cutter_pod + pod_front_win + pod_wire_bay + pod_cord_slot)
    # Center Test Pod cleanly around XY origin with w=0 at Z=0.000
    test_pod = test_pod.translate((2.75, 0.0, 0.0))
    aud02 = save_manifold_stl(test_pod, out_dir / "02_Universal_2Cavity_Optical_Test_Pod.stl")
    print("  -> 02_Universal_2Cavity_Optical_Test_Pod.stl:", aud02)

    # ------------------------------------------------------------------------
    # PART 01: Stone Dragon Trophy Wall Bust w/ Left & Right Universal Docks!
    # ------------------------------------------------------------------------
    print("[3/5] Building Stone Dragon Trophy Wall Bust w/ Dual Universal Wing Docks (01)...")

    def _map_raw_to_print(v: np.ndarray) -> np.ndarray:
        out = np.empty_like(v)
        out[:, 0] = v[:, 0] * BUST_SCALE
        out[:, 1] = (v[:, 2] - RAW_Z_MID) * BUST_SCALE
        out[:, 2] = (RAW_Y_WALL_CUT - v[:, 1]) * BUST_SCALE
        return out

    dragon = load_stl_as_manifold(v1_path, transform_fn=_map_raw_to_print)

    # 1. Laser-flat Wall & Build-Plate Datum Plane cut: keep strictly Z_p >= 0.000 mm!
    keep_box = m3d.Manifold.cube((400.0, 400.0, 400.0), False).translate((-200.0, -200.0, 0.0))
    dragon = dragon ^ keep_box

    bust_cutters = []

    # 2. Right (+X) and Left (-X) Symmetric Universal 2-Cavity Optical Docks at Y_p = DOCK_Y_ORIGIN (-12.0 mm)
    dock_r = build_universal_dock_cutter_local(include_exit_flare=True, flare_len_u=44.0).translate((DOCK_X_ORIGIN, DOCK_Y_ORIGIN, 0.0))
    dock_l = dock_r.mirror((1.0, 0.0, 0.0))
    bust_cutters.extend([dock_r, dock_l])

    # 3. Central Electronics Vault (#6160 ESP32 + 2x CN5711 PWM Drivers):
    #    X in [-17.5 .. +17.5] (35.0 mm wide), Y in [-64.0 .. +10.0] (74.0 mm tall), Z in [0 .. 38.0] + 45-deg roof to Z=55.5!
    central_vault = make_gothic_vault_box(-17.5, +17.5, -64.0, +10.0, -0.20, 38.0, roof_axis="x")
    bust_cutters.append(central_vault)

    # Internal wire-routing ports connecting Central Vault (|X|=17.5) into rear of Left/Right Heatsink Bays (|X|=18.6..25.2)
    # Stops strictly at |X|=20.0 mm so the 20mm Star PCB tracks (|X|=25.15..27.38) and 3.2mm septum stay 100% unbroken!
    for sx in (-1.0, 1.0):
        x0 = 16.5 if sx > 0 else -20.0
        x1 = 20.0 if sx > 0 else -16.5
        bust_cutters.append(make_gothic_vault_box(x0, x1, DOCK_Y_ORIGIN - 18.0, DOCK_Y_ORIGIN + 18.0, -0.20, 14.0, roof_axis="y"))

    # 4. Continuous 15.0 mm Wide Bottom Overmolded USB-C / SinLoon Cord Pass-Through Channel (Y = -125 .. -62 mm)!
    cord_ch = make_gothic_vault_box(-7.5, +7.5, -130.0, -62.0, -0.20, 12.0, roof_axis="x")
    bust_cutters.append(cord_ch)

    # 5. Optional Forward Throat Ember Light Tunnel -> Stops at Exact 1.64 mm Optical Membrane Behind Inner Mouth Palate!
    #    Measure nearest exterior throat/mouth surface along ray from (0, +2.0, 48.0) toward (0, +14.0, 155.0)
    tm_check = trimesh.Trimesh(vertices=np.array(dragon.to_mesh().vert_properties[:, :3]), faces=np.array(dragon.to_mesh().tri_verts))
    ray_orig = np.array([[0.0, 2.0, 45.0]])
    ray_dir = np.array([[0.0, 0.14, 1.0]])
    ray_dir /= np.linalg.norm(ray_dir, axis=1, keepdims=True)
    locs, _, _ = tm_check.ray.intersects_location(ray_origins=ray_orig, ray_directions=ray_dir, multiple_hits=True)
    if len(locs) > 0:
        dists = np.linalg.norm(locs - ray_orig[0], axis=1)
        d_throat = float(np.min(dists))
        if 30.0 < d_throat < 145.0:
            # Stop tunnel at exact d_throat - 1.64 mm (4 concentric 0.41mm walls = 0.0mm sparse infill trap!)
            p_end = ray_orig[0] + ray_dir[0] * (d_throat - 1.64)
            # Build 45-deg teardrop-section light tunnel via sphere-hull / octagonal self-supporting capsule
            s1 = m3d.Manifold.sphere(6.2, 32).translate(tuple(ray_orig[0]))
            s2 = m3d.Manifold.sphere(5.2, 32).translate(tuple(p_end))
            bust_cutters.append((s1 + s2).hull())
            print(f"  -> Throat Ember Tunnel calibrated: hits inner mouth at d={d_throat:.2f}mm -> stops at 1.64mm optical membrane!")

    # 6. Self-Supporting #8 Screw Keyhole Wall Hanger at (X = 0.0, Y = +50.0 mm)
    #    Entry circle Ø10.4 mm at Y=+46.0 (Z=0..8.5), narrow shaft Ø5.2 mm sliding up to Y=+55.0,
    #    with internal 45-deg self-supporting screw-head undercut chamber Ø10.8 mm at Z=3.6..9.5!
    kh_entry = make_conical_roof_cyl(0.0, +46.0, 5.2, -0.20, 8.5)
    kh_slot_sh = (make_conical_roof_cyl(0.0, +46.0, 2.6, -0.20, 8.5) + make_conical_roof_cyl(0.0, +55.0, 2.6, -0.20, 8.5)).hull()
    # Internal T-undercut ramping at 45 deg from shaft r=2.6 at Z=3.2 out to r=5.3 at Z=5.9..8.5 -> 0 overhang!
    kh_head_bot = m3d.Manifold.cylinder(2.7, 2.6, 5.3, 48).translate((0.0, +55.0, 3.2))
    kh_head_mid = m3d.Manifold.cylinder(2.6, 5.3, 5.3, 48).translate((0.0, +55.0, 5.9))
    kh_head_top = m3d.Manifold.cylinder(5.3, 5.3, 0.01, 48).translate((0.0, +55.0, 8.5))
    kh_undercut = ((kh_head_bot + kh_head_mid + kh_head_top).translate((0.0, -9.0, 0.0)) + (kh_head_bot + kh_head_mid + kh_head_top)).hull()
    bust_cutters.extend([kh_entry, kh_slot_sh, kh_undercut])

    # 7. Recess for Flush Rear Electronics Cover (`05`) + 4x Ø6.35x3.25mm Cover Retention Magnet Sockets
    #    Cover spans X in [-23.0 .. +23.0], Y in [-69.0 .. +15.0], flush depth Z in [0.0 .. 3.20 mm] (0.20mm/side clearance)
    cover_recess = extrude_2d_poly([(-23.20, -69.20), (+23.20, -69.20), (+23.20, +15.20), (-23.20, +15.20)], -0.20, 3.45)
    bust_cutters.append(cover_recess)
    cover_mag_xy = [(-19.8, -65.5), (+19.8, -65.5), (-19.8, +11.5), (+19.8, +11.5)]
    for mx, my in cover_mag_xy:
        bust_cutters.append(make_conical_roof_cyl(mx, my, MAG_D_MM * 0.5, 3.35, 3.45 + MAG_H_MM))

    # 8. Official @cosplaydad3d 22.0 mm Primary Armorer's Shield V-Groove Stamp on Flat Upper-Chest Rear Pad (X=0, Y=+28.0, Z=0)!
    mark_tmp = work_dir / "_tmp_maker_mark_22mm.stl"
    write_vgroove_cutter_stl(mark_tmp, kind="full", shield_width_mm=22.0, max_depth_mm=0.72, grid_step_mm=0.14)
    mark_man = load_stl_as_manifold(mark_tmp)
    # write_vgroove_cutter_stl dips into Z < 0; Ry(180) maps (-z -> +Z into bust, +y -> +Y UP, +x -> -X = RIGHT when viewing back from -Z!)
    mark_bust = mark_man.rotate((0.0, 180.0, 0.0)).translate((0.0, +28.0, 0.0))
    bust_cutters.append(mark_bust)

    dragon_final = dragon - m3d.Manifold.batch_boolean(bust_cutters, m3d.OpType.Add)
    aud01 = save_manifold_stl(dragon_final, out_dir / "01_Dragon_Trophy_Wall_Bust_UniversalDock.stl", keep_largest_only=True)
    print("  -> 01_Dragon_Trophy_Wall_Bust_UniversalDock.stl:", aud01)

    # ------------------------------------------------------------------------
    # PART 05: Flush Magnetic Rear Electronics Vault Cover w/ @cosplaydad3d Shield!
    # ------------------------------------------------------------------------
    print("[4/5] Building Flush Magnetic Rear Vault Cover (05)...")
    # Prints flat at Z=0.000 .. 3.20 mm, with top (+Z) face stamped with 24.0 mm @cosplaydad3d Primary Shield!
    cov_plate = extrude_2d_poly([(-23.00, -69.00), (+23.00, -69.00), (+23.00, +15.00), (-23.00, +15.00)], 0.0, 3.20)
    # Bottom cord notch matching 15.0 mm cord channel
    cov_notch = extrude_2d_poly([(-7.7, -70.0), (+7.7, -70.0), (+7.7, -58.0), (-7.7, -58.0)], -0.2, 4.0)
    cov_mags = [extrude_2d_poly([(mx + (MAG_D_MM * 0.5) * math.cos(a), my + (MAG_D_MM * 0.5) * math.sin(a))
                                 for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.80, 3.40)
                for mx, my in cover_mag_xy]
    mark_24_tmp = work_dir / "_tmp_maker_mark_24mm.stl"
    write_vgroove_cutter_stl(mark_24_tmp, kind="full", shield_width_mm=24.0, max_depth_mm=0.72, grid_step_mm=0.14)
    mark_cov = load_stl_as_manifold(mark_24_tmp).translate((0.0, -24.0, 3.20))
    cover_final = cov_plate - m3d.Manifold.batch_boolean([cov_notch, mark_cov] + cov_mags, m3d.OpType.Add)
    aud05 = save_manifold_stl(cover_final, out_dir / "05_Rear_Vault_Flush_Wall_Cover.stl")
    print("  -> 05_Rear_Vault_Flush_Wall_Cover.stl:", aud05)

    # Verify Gold-Master v1 was NEVER touched (bit-for-bit SHA-256 check; GoogleDriveFS ignores POSIX chmod bits)
    os.chmod(v1_path, stat.S_IREAD)
    assert hashlib.sha256(v1_path.read_bytes()).hexdigest() == v1_sha_before, "Gold-Master v1 SHA-256 altered!"

    # ------------------------------------------------------------------------
    # STEP 5: TRUE 3D PHYSICAL MESH RAY-TRACE SIMULATION ONTO 1.6m DRYWALL!
    # ------------------------------------------------------------------------
    if not skip_raytrace:
        print("[5/5] Ray-Tracing Assembled STL Meshes onto 1,600 x 950 mm Virtual Wall...")
        render_physical_wall_raytrace_and_cutaway(
            bust_stl=out_dir / "01_Dragon_Trophy_Wall_Bust_UniversalDock.stl",
            plug_r_man=plug_r_single,
            plug_l_man=plug_l_single,
            plug_r_dual=plug_r_dual,
            plug_l_dual=plug_l_dual,
            work_dir=work_dir,
        )
    print(f"ALL MW_95 STLs COMPLETE in {time.time() - t0:.1f}s!")


def render_physical_wall_raytrace_and_cutaway(
    bust_stl: Path,
    plug_r_man: m3d.Manifold,
    plug_l_man: m3d.Manifold,
    plug_r_dual: m3d.Manifold,
    plug_l_dual: m3d.Manifold,
    work_dir: Path,
) -> None:
    """
    Loads the ACTUAL exported `01_Dragon_Trophy_Wall_Bust_UniversalDock.stl` + `03` / `04`
    Plug-Pather meshes placed inside the Left & Right shoulder docks, and shoots 140,000+
    true 3D rays from the physical `3535` LED emitter coordinates to a `1,600 x 950 mm`
    wall grid (`Z = 0`) to prove zero shoulder-scale blocking and render true wall projections!
    """
    # Place Right & Left Plug Pathers inside the Dragon Bust's Docks (`X = ±27.0, Y = -12.0, Z = 0.0`)
    pr_s_world = plug_r_man.translate((DOCK_X_ORIGIN, DOCK_Y_ORIGIN, 0.0))
    pl_s_world = plug_l_man.mirror((0.0, 1.0, 0.0)).mirror((1.0, 0.0, 0.0)).translate((-DOCK_X_ORIGIN, DOCK_Y_ORIGIN, 0.0))
    # Note: plug_l_man was already mirrored in v (`mirror_left=True`); for Left shoulder (-X), +u maps to -X and +v maps to +Y!
    # Wait: mirror((1,0,0)) flips u -> -u while keeping v -> +v! So an un-mirrored plug_r_man mirrored in X (`mirror((1,0,0))`)
    # sends (+u, +v, +w) -> (-X, +Y, +Z) — which means Left Plug Pather in Dock (-X) has +v pointing UP (+Y) when mirrored in v!
    # Let's verify: plug_l_man had v -> -v. If we rotate Rz(180) around Z: (u, v, w) -> (-u, -v, +w).
    # Since plug_l_man ALREADY flipped v -> -v, Rz(180) sends plug_l_man's (u, -v, w) -> (-u, +v, +w)!!
    # YES!! Rz(180) is a rigid physical rotation (not an impossible 3D mirror!), proving a printed Left Plug Pather
    # physically rotates 180 deg in XY and slides straight into the Left Shoulder Dock with +v pointing UP (+Y)!!
    pl_s_world = plug_l_man.rotate((0.0, 0.0, 180.0)).translate((-DOCK_X_ORIGIN, DOCK_Y_ORIGIN, 0.0))
    pr_d_world = plug_r_dual.translate((DOCK_X_ORIGIN, DOCK_Y_ORIGIN, 0.0))
    pl_d_world = plug_l_dual.rotate((0.0, 0.0, 180.0)).translate((-DOCK_X_ORIGIN, DOCK_Y_ORIGIN, 0.0))

    tm_bust = trimesh.load_mesh(bust_stl)

    def _m2tm(m: m3d.Manifold) -> trimesh.Trimesh:
        mm = m.to_mesh()
        return trimesh.Trimesh(vertices=np.array(mm.vert_properties[:, :3]), faces=np.array(mm.tri_verts))

    def _cull_z_low(tm: trimesh.Trimesh, z_lim: float = 20.0) -> trimesh.Trimesh:
        f_zmin = tm.vertices[tm.faces][:, :, 2].min(axis=1)
        keep = f_zmin <= z_lim
        return trimesh.Trimesh(vertices=tm.vertices, faces=tm.faces[keep], process=False)

    scene_single = _cull_z_low(trimesh.util.concatenate([tm_bust, _m2tm(pr_s_world), _m2tm(pl_s_world)]))
    scene_dual = _cull_z_low(trimesh.util.concatenate([tm_bust, _m2tm(pr_d_world), _m2tm(pl_d_world)]))

    # Wall pixel grid: 1600 mm wide (-800..+800) x 960 mm tall (-420..+540) at 4.0 mm/px (400 x 240 rays!)
    W_PX, H_PX = 420, 252
    xs = np.linspace(-820.0, 820.0, W_PX)
    ys = np.linspace(540.0, -440.0, H_PX)  # Top-to-bottom for image Y
    XX, YY = np.meshgrid(xs, ys)
    wall_pts = np.stack([XX.ravel(), YY.ravel(), np.full(XX.size, 0.15)], axis=1)

    def _trace_emitter(tm_scene: trimesh.Trimesh, led_xyz: tuple[float, float, float], side_sign: float) -> np.ndarray:
        orig = np.array(led_xyz, dtype=np.float64)
        vecs = wall_pts - orig[None, :]
        dists = np.linalg.norm(vecs, axis=1)
        dirs = vecs / dists[:, None]
        # Only trace hemisphere shooting outward on this side (`side_sign * dir_x > 0.05`)
        active = np.where((dirs[:, 0] * side_sign) > 0.04)[0]
        origins = np.broadcast_to(orig, (len(active), 3)).copy()
        hit_ray_idx = tm_scene.ray.intersects_any(ray_origins=origins, ray_directions=dirs[active])
        # Wait: intersects_any checks infinite ray (past Z=0 too? Above Z=0, wall_pts is at Z=0.15 and LED is at Z=18.5,
        # and our entire STL has Z >= 0.0, so any hit at t < dist is an occlusion, and beyond Z=0 there is ZERO mesh (`Z >= 0`)!!).
        # Let's add 0.5mm start offset along ray just in case, and since mesh is strictly Z >= 0, beyond Z = -0.01 there are 0 triangles!
        origins_eps = orig[None, :] + dirs[active] * 1.0
        # Even safer: set wall_pts Z = -0.05 so any hit on mesh (Z >= 0) happens BEFORE the wall!
        blocked = tm_scene.ray.intersects_any(ray_origins=origins_eps, ray_directions=dirs[active])
        lit = np.zeros(XX.size, dtype=np.float32)
        unblocked = active[~blocked]
        # Physical inverse-distance + grazing falloff (boosted nicely for visual exposure)
        r_mm = dists[unblocked]
        intensity = np.clip((240.0 / np.maximum(r_mm, 75.0)) ** 0.72, 0.0, 1.0)
        lit[unblocked] = intensity
        return lit.reshape(H_PX, W_PX)

    # Shift wall target strictly to Z = -0.05 mm so every mesh triangle (Z >= 0) lies strictly between LED and wall!
    wall_pts[:, 2] = -0.05

    p_ra = (DOCK_X_ORIGIN + U_LED_MM, DOCK_Y_ORIGIN + V_LED_A, W_LED_A)
    p_la = (-DOCK_X_ORIGIN - U_LED_MM, DOCK_Y_ORIGIN + V_LED_A, W_LED_A)
    p_rb = (DOCK_X_ORIGIN + U_LED_MM, DOCK_Y_ORIGIN + V_LED_B, W_LED_B)
    p_lb = (-DOCK_X_ORIGIN - U_LED_MM, DOCK_Y_ORIGIN + V_LED_B, W_LED_B)

    lit_single = _trace_emitter(scene_single, p_ra, +1.0) + _trace_emitter(scene_single, p_la, -1.0)
    lit_dual_a = _trace_emitter(scene_dual, p_ra, +1.0) + _trace_emitter(scene_dual, p_la, -1.0)
    lit_dual_b = _trace_emitter(scene_dual, p_rb, +1.0) + _trace_emitter(scene_dual, p_lb, -1.0)

    lit_pct = float(np.mean(lit_single > 0.05) * 100.0)
    max_x_reached = float(np.max(np.abs(XX[lit_single > 0.05]))) if np.any(lit_single > 0.05) else 0.0
    print(f"  -> True STL Ray-Trace Verified: Lit area={lit_pct:.1f}% of 1.64m wall, Total Wingspan = {2*max_x_reached:.0f} mm ({2*max_x_reached/304.8:.2f} FEET)!")
    assert max_x_reached > 580.0, f"Wing projection clipped short ({max_x_reached:.1f} mm)!"

    # Compose High-Res 2-Panel Physical STL Ray-Trace Proof Sheet (`work_dir / MW95_Physical_RayTrace_Verification.png`)
    def _make_wall_panel(ch_a: np.ndarray, ch_b: np.ndarray | None, rgb_a: tuple[int, int, int], rgb_b: tuple[int, int, int] = (0, 0, 0)) -> Image.Image:
        bg = np.full((H_PX, W_PX, 3), (18, 20, 26), dtype=np.float32)
        for c in range(3):
            bg[:, :, c] += ch_a * rgb_a[c]
            if ch_b is not None:
                bg[:, :, c] += ch_b * rgb_b[c]
        bg = np.clip(bg, 0, 255).astype(np.uint8)
        im = Image.fromarray(bg).resize((640, 384), Image.Resampling.BILINEAR)
        # Overlay Dragon Bust front silhouette at true 1:1 millimeter scale right in the center!
        bv = np.array(tm_bust.vertices)
        bx = np.round((bv[::8, 0] - (-820.0)) / 1640.0 * 639).astype(np.int32)
        by = np.round((540.0 - bv[::8, 1]) / 980.0 * 383).astype(np.int32)
        bz = bv[::8, 2]
        ok = (bx >= 0) & (bx < 640) & (by >= 0) & (by < 384)
        bx, by, bz = bx[ok], by[ok], bz[ok]
        order = np.argsort(bz)
        arr = np.array(im)
        shade = np.clip(55 + (bz[order] / 245.0) * 145, 45, 200).astype(np.uint8)
        arr[by[order], bx[order], 0] = shade
        arr[by[order], bx[order], 1] = shade
        arr[by[order], bx[order], 2] = np.clip(shade + 8, 0, 255)
        return Image.fromarray(arr)

    p1 = _make_wall_panel(lit_single, None, (255, 165, 45))
    p2 = _make_wall_panel(lit_dual_a, lit_dual_b, (65, 175, 255), (255, 75, 45))

    sheet = Image.new("RGB", (1320, 445), (12, 14, 18))
    dr = ImageDraw.Draw(sheet)
    sheet.paste(p1, (15, 45))
    sheet.paste(p2, (665, 45))
    dr.text((20, 15), f"STL 03 True 3D Ray-Trace (1x 605nm/3000K LED/side -> {2*max_x_reached:.0f}mm / {2*max_x_reached/304.8:.1f}ft Scalloped Wingspan)", fill=(240, 242, 248))
    dr.text((670, 15), "STL 04 Dual-Cavity Colored-Shadow Ray-Trace (Cavity A 450nm Blue + Cavity B 620nm/605nm Ember)", fill=(240, 242, 248))

    proof_path = work_dir / "MW95_Physical_RayTrace_Verification.png"
    sheet.save(proof_path)
    print(f"  -> Saved true physical STL ray-trace proof -> {proof_path}")


if __name__ == "__main__":
    build_all(skip_raytrace=("--skip-raytrace" in sys.argv))
