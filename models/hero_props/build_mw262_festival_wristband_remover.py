#!/usr/bin/env python3
"""
MW_262 — Festival Wristband Keepsake Remover (2-Tool Max-Strength Suite)
========================================================================
Canonical production recipe for `@CosplayDad3D` (`MW_262`):
Builds ONLY the two proven high-reliability concepts, engineered for MAXIMUM
FDM structural strength, zero supports, zero brim, and 0.0000 mm³ clash:

  Tool 1 (`MW262_1_Quill_Collar`):
    - Upgraded 1-piece straw-style ergonomic C-sleeve
    - Smooth 10-ring concave stress-relief neck fillet (eliminates root snap!)
    - 0.44 mm Arachne single-wall barrel (OD 6.04 mm, ID 5.16 mm, 19.2 mm reach)
    - 35° slanted blunted quill nose + 18° outer chisel bevel (lifts 1 tooth at a time)
    - Flex-free 4.2 mm winged thumb flange, flared 45° V-mouth entry, Ø4.8 mm keyhole

  Tool 2 (`MW262_2A_Clamshell_Lower_Half` + `MW262_2B_Clamshell_Upper_Half`):
    - Strongest possible pure-FDM design: BOTH halves print FLAT concave-up so
      100% of extruded filaments run longitudinally down the working nose!
    - Exact 3-layer 0.40 mm longitudinal floor (`0.16 mm` 1st layer + `2 × 0.12 mm`)
    - 0.44 mm longitudinal side walls, 45° self-supporting bottom bevel (0% overhang),
      closed circumscribed OD = 5.98 mm (clears Ø6.40 mm retracted festival clasp bore)
    - Smooth curved shoulder transition + 4 root-filleted tapered alignment pins
      (Ø3.60 mm -> Ø4.00 mm through-sockets, 0.20 mm/side Goldilocks fit)
    - Coaxial dual rear Ø4.2 mm keychain holes that lock both halves together on a ring!

  3-Plate Max-Strength Native Bambu Studio `.3mf` (`02.08.02.61` CLI-verified):
    - Plate 1: Concept 1 Only (`MW262_1_Quill_Collar`)
    - Plate 2: Concept 2 Only (`MW262_2A` + `MW262_2B`)
    - Plate 3: Combo Plate (`MW262_1` + `MW262_2A` + `MW262_2B` together!)
    - Max-strength overrides baked into project + objects:
        `layer_height = 0.12`, `initial_layer_print_height = 0.16`, `wall_loops = 6`,
        `sparse_infill_density = 100%`, `sparse_infill_pattern = rectilinear`,
        `infill_direction = 0`, `top_shell_layers = 8`, `bottom_shell_layers = 8`,
        `wall_generator = arachne`, `detect_thin_wall = 1`, `outer_wall_speed = 50`,
        `inner_wall_speed = 70`, `seam_position = aligned`, `enable_support = 0`,
        `brim_type = no_brim`.
"""

from __future__ import annotations

import datetime
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

import manifold3d as mf
import numpy as np
from scipy.spatial import cKDTree
import trimesh

from cosplaydad.cad import mesh_qa, plate_audit
from cosplaydad.cad.parts.mechanisms import (
    apply_mat4,
    batch_union,
    mat4_rot_axis,
    mat4_translate,
)
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_drive_root, find_workspace_root


# ==============================================================================
# 1. PARAMETRIC SPECIFICATION (MAX-STRENGTH EDITION)
# ==============================================================================
@dataclass(frozen=True)
class MW262Spec:
    mw_id: str = "MW_262"
    folder_name: str = "MW_262_Festival_Wristband_Keepsake_Remover"
    title: str = "Festival Wristband Keepsake Remover — 2-Tool Max-Strength Kit"

    # Real-world festival barrel clasp gauge
    clasp_bore_retracted_d: float = 6.40
    clasp_length: float = 14.50

    # --- Tool 1: Quill Collar (Max-Strength Upright C-Sleeve) ---
    a_r_in: float = 2.58               # Ø5.16 mm inner ribbon bore
    a_r_out: float = 3.02              # Ø6.04 mm OD -> 0.44 mm solid Arachne single wall!
    a_r_tip_out: float = 2.86          # 0.28 mm blunted chisel tip edge
    a_slot_w: float = 1.70             # Front ribbon entry C-slot (+Y)
    a_flange_w: float = 40.00          # Beefy flex-free thumb wings
    a_flange_d: float = 16.00
    a_flange_h: float = 4.20           # Thickened from 3.6 -> 4.2 mm for zero hand flex
    a_fillet_z0: float = 3.40
    a_fillet_z1: float = 8.80          # 5.4 mm smooth concave stress-relief neck fillet!
    a_fillet_r0: float = 5.60
    a_z_low: float = 24.60             # Slanted quill low side (+Y slot)
    a_z_high: float = 28.00            # Slanted quill high peak (-Y solid spine, 19.2 mm reach!)
    a_keyhole_d: float = 4.80

    # --- Tool 2: Flat-Print Clamshell (Max-Strength Longitudinal Grain!) ---
    b_z_axis: float = 2.80             # Split plane Z = 2.80 (5.60 mm closed thickness)
    b_y_bot_half: float = 1.05         # Flat Z=0 nose spine width = 2.10 mm
    b_y_out_half: float = 2.58         # Closed width = 5.16 mm, circumscribed Ø5.98 mm!
    b_floor_t: float = 0.40            # Exact 3 longitudinal layers (0.16 + 0.12 + 0.12 mm)!
    b_r_in: float = 2.14               # Ø4.28 mm inner width, 0.44 mm solid side walls!
    b_nose_len_lower: float = 21.50    # Stepped lead-in shoehorn lower nose
    b_nose_len_upper: float = 19.50    # Mating upper nose
    b_handle_len: float = 24.00        # Extended handle for coaxial rear keychain eyelets!
    b_handle_w: float = 26.00
    b_pin_d: float = 3.60              # Reinforced tapered alignment pins
    b_pin_h: float = 2.55
    b_pin_fillet: float = 0.35         # Base stress-relief gusset fillet on pins!
    b_clr: float = 0.20                # Goldilocks slip-snug clearance (Ø4.00 mm socket)
    b_keyhole_d: float = 4.20          # Coaxial rear keyring lock holes!


# ==============================================================================
# 2. EXACT MANIFOLD3D PRIMITIVES & LOFT HELPERS
# ==============================================================================
def _box(sx: float, sy: float, sz: float, center: Tuple[float, float, float] = (0.0, 0.0, 0.0)) -> mf.Manifold:
    b = mf.Manifold.cube([float(sx), float(sy), float(sz)], center=True)
    if center != (0.0, 0.0, 0.0):
        b = b.translate([float(center[0]), float(center[1]), float(center[2])])
    return b


def _cyl(r_bot: float, r_top: float, h: float, segs: int = 72, z0: float = 0.0) -> mf.Manifold:
    c = mf.Manifold.cylinder(float(h), float(r_bot), float(r_top), circular_segments=int(segs), center=False)
    if abs(z0) > 1e-9:
        c = c.translate([0.0, 0.0, float(z0)])
    return c


def _poly_extrude(pts_2d: Sequence[Tuple[float, float]], h: float, z0: float = 0.0) -> mf.Manifold:
    """Extrudes a 2D polygon along +Z with automatic CCW shoelace winding guard."""
    pts = [(float(x), float(y)) for x, y in pts_2d]
    area2 = sum(
        pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
        for i in range(len(pts))
    )
    if area2 < 0.0:
        pts = list(reversed(pts))
    m = mf.Manifold.extrude(mf.CrossSection([pts]), float(h))
    assert m.status() == mf.Error.NoError and m.num_tri() > 0, "_poly_extrude produced empty mesh!"
    if abs(z0) > 1e-9:
        m = m.translate([0.0, 0.0, float(z0)])
    return m


def _stadium_pts(w: float, d: float, segs: int = 36) -> List[Tuple[float, float]]:
    r = 0.5 * d
    hs = max(0.0, 0.5 * (w - d))
    pts: List[Tuple[float, float]] = []
    for i in range(segs + 1):
        th = -0.5 * math.pi + math.pi * (i / segs)
        pts.append((hs + r * math.cos(th), r * math.sin(th)))
    for i in range(segs + 1):
        th = 0.5 * math.pi + math.pi * (i / segs)
        pts.append((-hs + r * math.cos(th), r * math.sin(th)))
    return pts


def _rounded_rect_pts(w: float, h: float, r: float, segs_corner: int = 12) -> List[Tuple[float, float]]:
    r = min(r, 0.49 * min(w, h))
    hx = 0.5 * w - r
    hy = 0.5 * h - r
    pts: List[Tuple[float, float]] = []
    for cx, cy, a0, a1 in (
        (hx, -hy, -0.5 * math.pi, 0.0),
        (hx, hy, 0.0, 0.5 * math.pi),
        (-hx, hy, 0.5 * math.pi, math.pi),
        (-hx, -hy, math.pi, 1.5 * math.pi),
    ):
        for i in range(segs_corner + 1):
            th = a0 + (a1 - a0) * (i / segs_corner)
            pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    return pts


def _loft_closed_rings(rings_xy: Sequence[Sequence[Tuple[float, float]]], zs: Sequence[float]) -> mf.Manifold:
    k = len(rings_xy)
    n = len(rings_xy[0])
    verts: List[List[float]] = []
    for ring, z in zip(rings_xy, zs):
        for x, y in ring:
            verts.append([float(x), float(y), float(z)])
    bot_c = np.mean(np.asarray(rings_xy[0], dtype=np.float64), axis=0)
    top_c = np.mean(np.asarray(rings_xy[-1], dtype=np.float64), axis=0)
    i_bot = len(verts)
    verts.append([float(bot_c[0]), float(bot_c[1]), float(zs[0])])
    i_top = len(verts)
    verts.append([float(top_c[0]), float(top_c[1]), float(zs[-1])])

    tris: List[List[int]] = []
    for r in range(k - 1):
        o0, o1 = r * n, (r + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris.append([o0 + i, o0 + j, o1 + j])
            tris.append([o0 + i, o1 + j, o1 + i])
    for i in range(n):
        j = (i + 1) % n
        tris.append([i_bot, j, i])
    o_top = (k - 1) * n
    for i in range(n):
        j = (i + 1) % n
        tris.append([i_top, o_top + i, o_top + j])

    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(verts, dtype=np.float32),
            tri_verts=np.asarray(tris, dtype=np.uint32),
        )
    )
    assert m.status() == mf.Error.NoError and m.num_tri() > 0, f"_loft_closed_rings failed: {m.status()}"
    if m.volume() < 0:
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(verts, dtype=np.float32),
                tri_verts=np.asarray([[a, c, b] for a, b, c in tris], dtype=np.uint32),
            )
        )
    return m


def _loft_x_sections(sections_yz: Sequence[Sequence[Tuple[float, float]]], xs: Sequence[float]) -> mf.Manifold:
    k = len(sections_yz)
    n = len(sections_yz[0])
    verts: List[List[float]] = []
    for sec, x in zip(sections_yz, xs):
        for y, z in sec:
            verts.append([float(x), float(y), float(z)])
    c0 = np.mean(np.asarray(sections_yz[0], dtype=np.float64), axis=0)
    c1 = np.mean(np.asarray(sections_yz[-1], dtype=np.float64), axis=0)
    i_c0 = len(verts)
    verts.append([float(xs[0]), float(c0[0]), float(c0[1])])
    i_c1 = len(verts)
    verts.append([float(xs[-1]), float(c1[0]), float(c1[1])])

    tris: List[List[int]] = []
    for r in range(k - 1):
        o0, o1 = r * n, (r + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris.append([o0 + i, o0 + j, o1 + j])
            tris.append([o0 + i, o1 + j, o1 + i])
    for i in range(n):
        j = (i + 1) % n
        tris.append([i_c0, j, i])
    o_last = (k - 1) * n
    for i in range(n):
        j = (i + 1) % n
        tris.append([i_c1, o_last + i, o_last + j])

    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(verts, dtype=np.float32),
            tri_verts=np.asarray(tris, dtype=np.uint32),
        )
    )
    assert m.status() == mf.Error.NoError and m.num_tri() > 0, f"_loft_x_sections failed: {m.status()}"
    if m.volume() < 0:
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(verts, dtype=np.float32),
                tri_verts=np.asarray([[a, c, b] for a, b, c in tris], dtype=np.uint32),
            )
        )
    return m


def _chamfered_stadium(w: float, d: float, h: float, ch_bot: float = 0.45, ch_top: float = 0.45, segs: int = 36) -> mf.Manifold:
    lvls: List[Tuple[float, float, float]] = []
    if ch_bot > 1e-6:
        lvls += [(0.0, w - 2 * ch_bot, d - 2 * ch_bot), (ch_bot, w, d)]
    else:
        lvls.append((0.0, w, d))
    if ch_top > 1e-6:
        lvls += [(h - ch_top, w, d), (h, w - 2 * ch_top, d - 2 * ch_top)]
    else:
        lvls.append((h, w, d))
    return _loft_closed_rings([_stadium_pts(ww, dd, segs=segs) for _, ww, dd in lvls], [z for z, _, _ in lvls])


def _chamfered_rounded_rect(w: float, d: float, h: float, r: float, ch_bot: float = 0.40, ch_top: float = 0.0, segs_corner: int = 12) -> mf.Manifold:
    lvls: List[Tuple[float, float, float, float]] = []
    if ch_bot > 1e-6:
        lvls += [(0.0, w - 2 * ch_bot, d - 2 * ch_bot, max(0.4, r - ch_bot)), (ch_bot, w, d, r)]
    else:
        lvls.append((0.0, w, d, r))
    if ch_top > 1e-6:
        lvls += [(h - ch_top, w, d, r), (h, w - 2 * ch_top, d - 2 * ch_top, max(0.4, r - ch_top))]
    else:
        lvls.append((h, w, d, r))
    return _loft_closed_rings([_rounded_rect_pts(ww, dd, rr, segs_corner=segs_corner) for _, ww, dd, rr in lvls], [z for z, _, _, _ in lvls])


def _write_clean_binary_stl(m: mf.Manifold, out_path: Path) -> None:
    """Exports exact 0.0005 mm quantized binary STL with 0 degenerate tris & 0 non-manifold edges."""
    if hasattr(m, "simplify"):
        m_s = m.simplify(0.002)
        if m_s.status() == mf.Error.NoError and m_s.num_tri() > 0:
            m = m_s
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    vq = np.round(verts * 2000.0).astype(np.int64)
    uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
    verts_q = uniq_vq.astype(np.float64) / 2000.0
    t_q = inv[tris]
    keep = (t_q[:, 0] != t_q[:, 1]) & (t_q[:, 1] != t_q[:, 2]) & (t_q[:, 2] != t_q[:, 0])
    t_q = t_q[keep]

    tri_v = verts_q[t_q]
    fn = np.cross(tri_v[:, 1] - tri_v[:, 0], tri_v[:, 2] - tri_v[:, 0])
    fn_l = np.linalg.norm(fn, axis=1, keepdims=True)
    valid_a = fn_l[:, 0] > 1e-10
    tri_v = tri_v[valid_a]
    fn = (fn[valid_a] / fn_l[valid_a]).astype(np.float32)

    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    arr = np.zeros(len(tri_v), dtype=dt)
    arr["n"] = fn
    arr["v"] = tri_v.astype(np.float32).reshape(len(tri_v), 9)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as fp:
        fp.write(b"CosplayDad3D MW_262 Max-Strength STL".ljust(80, b"\0"))
        fp.write(struct.pack("<I", len(tri_v)))
        fp.write(arr.tobytes())


# ==============================================================================
# 3. TOOL 1 — MAX-STRENGTH QUILL COLLAR (CONCEPT 1)
# ==============================================================================
def build_tool1_quill_collar(s: MW262Spec) -> mf.Manifold:
    """
    Max-Strength Quill Collar:
      - 4.2 mm thick flex-free winged thumb flange (Z0 ~470 mm²)
      - 10-ring smooth concave quarter-circle stress-relief neck fillet (eliminates
        vertical-layer snap concentration at the base of the 0.44 mm barrel!)
      - Seamless single-loft barrel + 35° slanted blunted quill bevel (19.2 mm reach)
      - Flared 45° V-mouth front C-slot + Ø4.8 mm chamfered keychain hole
    """
    flange = _chamfered_stadium(s.a_flange_w, s.a_flange_d, s.a_flange_h, ch_bot=0.45, ch_top=0.45, segs=36)
    # 3 crisp tactile thumb traction ribs on +X wing
    ribs = [_box(1.15, 9.2, 0.90, center=(rx, 0.0, s.a_flange_h + 0.15)) for rx in (11.0, 13.6, 16.2)]
    flange = batch_union([flange] + ribs)

    # Seamless single loft: 10-station concave neck fillet + straight barrel + oblique 18° bevel quill!
    n_seg = 96
    thetas = [2.0 * math.pi * i / n_seg for i in range(n_seg)]
    z_mid = 0.5 * (s.a_z_high + s.a_z_low)
    z_amp = 0.5 * (s.a_z_high - s.a_z_low)
    bevel_h = 2.40

    # Build 10 smooth concave fillet stations from (z0=3.4, r0=5.6) smoothly tangent to (z1=8.8, r1=3.02)!
    n_fil = 9
    fil_specs: List[Tuple[float, float]] = []
    for k in range(n_fil + 1):
        u = k / n_fil  # 0 -> 1
        # Concave quarter-ellipse blend: steep near flange, smoothly tangent to vertical cylinder at u=1!
        z_k = s.a_fillet_z0 + (s.a_fillet_z1 - s.a_fillet_z0) * u
        r_k = s.a_r_out + (s.a_fillet_r0 - s.a_r_out) * ((1.0 - u) ** 2.15)
        fil_specs.append((z_k, r_k))

    verts: List[List[float]] = []
    # Fillet rings (flat horizontal Z)
    for z_k, r_k in fil_specs:
        for th in thetas:
            verts.append([r_k * math.cos(th), r_k * math.sin(th), z_k])
    # Oblique bevel start ring & blunted quill tip ring
    for is_tip in (False, True):
        rad = s.a_r_tip_out if is_tip else s.a_r_out
        for th in thetas:
            zt = z_mid - z_amp * math.sin(th)
            verts.append([rad * math.cos(th), rad * math.sin(th), zt if is_tip else (zt - bevel_h)])

    n_rings = len(fil_specs) + 2
    i_bot = len(verts)
    verts.append([0.0, 0.0, s.a_fillet_z0])
    i_top = len(verts)
    verts.append([0.0, 0.0, z_mid])

    tris: List[List[int]] = []
    for lvl in range(n_rings - 1):
        o0, o1 = lvl * n_seg, (lvl + 1) * n_seg
        for i in range(n_seg):
            j = (i + 1) % n_seg
            tris.append([o0 + i, o0 + j, o1 + j])
            tris.append([o0 + i, o1 + j, o1 + i])
    for i in range(n_seg):
        j = (i + 1) % n_seg
        tris.append([i_bot, j, i])
    o_top = (n_rings - 1) * n_seg
    for i in range(n_seg):
        j = (i + 1) % n_seg
        tris.append([i_top, o_top + i, o_top + j])

    barrel_outer = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(verts, dtype=np.float32),
            tri_verts=np.asarray(tris, dtype=np.uint32),
        )
    )
    body = batch_union([flange, barrel_outer])

    # Inner ribbon bore + smooth bottom lead-in funnel
    bore = _cyl(s.a_r_in, s.a_r_in, s.a_z_high + 4.0, segs=96, z0=-1.0)
    bot_funnel = _cyl(s.a_r_in + 0.90, s.a_r_in, 1.15, segs=96, z0=-0.10)

    # Front +Y C-slot + 45° flared V-mouth on flange (auto-CCW!)
    c_slot = _box(s.a_slot_w, 12.0, s.a_z_high + 6.0, center=(0.0, 6.0, 0.5 * s.a_z_high))
    flare_pts = [
        (-0.5 * s.a_slot_w, 4.4),
        (0.5 * s.a_slot_w, 4.4),
        (0.5 * s.a_slot_w + 2.1, 9.2),
        (-0.5 * s.a_slot_w - 2.1, 9.2),
    ]
    flare_cut = _poly_extrude(flare_pts, s.a_flange_h + 2.0, z0=-1.0)

    # Keychain hole on -X wing (`X = -14.0`) with top/bottom chamfers
    kh_x = -14.0
    r_kh = 0.5 * s.a_keyhole_d
    kh = _cyl(r_kh, r_kh, s.a_flange_h + 4.0, segs=48, z0=-1.0).translate([kh_x, 0.0, 0.0])
    kh_cb = _cyl(r_kh + 0.55, r_kh, 0.60, segs=48, z0=-0.05).translate([kh_x, 0.0, 0.0])
    kh_ct = _cyl(r_kh, r_kh + 0.55, 0.60, segs=48, z0=s.a_flange_h - 0.55).translate([kh_x, 0.0, 0.0])

    part = body - batch_union([bore, bot_funnel, c_slot, flare_cut, kh, kh_cb, kh_ct])
    bb = part.bounding_box()
    return part.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


# ==============================================================================
# 4. TOOL 2 — MAX-STRENGTH FLAT-PRINT CLAMSHELL (CONCEPT 2: 2 SEPARATE HALVES)
# ==============================================================================
def _build_clamshell_half(s: MW262Spec, is_upper: bool) -> mf.Manifold:
    """
    Max-Strength Flat-Print Clamshell Half (Printed Concave-Up on Z = 0):
      - 100% longitudinal filament grain along X (zero layer-line bending failure!)
      - Exact 3-layer 0.40 mm longitudinal nose floor + 0.44 mm longitudinal side walls
      - Smooth 6-station curved shoulder stress-relief transition into handle wings
      - Closed circumscribed OD = 5.98 mm (clears Ø6.40 mm retracted festival clasp)
      - 4 root-filleted tapered alignment pins (Lower) mating into Ø4.00 mm chamfered
        through-sockets (Upper) with 0.20 mm/side Goldilocks slip-snug fit
      - Coaxial dual rear Ø4.2 mm keychain lock holes (keeps both halves clipped together!)
    """
    z_sp = s.b_z_axis  # 2.80 mm
    nose_len = s.b_nose_len_upper if is_upper else s.b_nose_len_lower
    x_rear = -s.b_handle_len  # -24.0
    x_sh0 = -0.5
    x_sh1 = 6.2
    x_bevel0 = x_sh1 + nose_len - 2.8
    x_end = x_sh1 + nose_len

    def _oct_half_sec(y_out: float, z_top: float, bevel: float) -> List[Tuple[float, float]]:
        yb = max(0.35, y_out - bevel)
        zb = min(z_top - 0.15, bevel)
        return [
            (-yb, 0.0),
            (yb, 0.0),
            (y_out, zb),
            (y_out, z_top),
            (-y_out, z_top),
            (-y_out, zb),
        ]

    # Smooth 6-station concave shoulder flare -> straight nose -> bullet bevel tip!
    nose_bevel = s.b_y_out_half - s.b_y_bot_half  # 2.58 - 1.05 = 1.53 mm (45°!)
    xs_loft: List[float] = []
    secs_loft: List[List[Tuple[float, float]]] = []
    n_sh = 5
    for k in range(n_sh + 1):
        u = k / n_sh
        xk = x_sh0 + (x_sh1 - x_sh0) * u
        yk = s.b_y_out_half + (6.80 - s.b_y_out_half) * ((1.0 - u) ** 2.1)
        xs_loft.append(xk)
        secs_loft.append(_oct_half_sec(yk, z_sp, nose_bevel))
    xs_loft.extend([x_bevel0, x_end])
    secs_loft.extend([
        _oct_half_sec(s.b_y_out_half, z_sp, nose_bevel),
        _oct_half_sec(s.b_y_out_half - 0.28, z_sp - 0.35, nose_bevel - 0.18),
    ])
    nose_solid = _loft_x_sections(secs_loft, xs_loft)

    # Ergonomic winged handle (`X in [-24.0 .. +0.5]`, `Y in [-13 .. +13]`, `Z in [0 .. 2.80]`)
    hw_x = s.b_handle_len + 0.5
    handle_solid = _chamfered_rounded_rect(hw_x, s.b_handle_w, z_sp, r=4.8, ch_bot=0.40, ch_top=0.0, segs_corner=12)
    handle_solid = handle_solid.translate([x_rear + 0.5 * hw_x, 0.0, 0.0])

    # Subtle side grip serrations along outer Y = ±13.0 edges for rock-solid pinch!
    grip_bumps = []
    for gx in (-4.5, -8.0, -11.5, -15.0):
        for sy in (-1.0, +1.0):
            grip_bumps.append(
                _cyl(0.65, 0.65, z_sp - 0.45, segs=16, z0=0.40).translate([gx, sy * (0.5 * s.b_handle_w - 0.25), 0.0])
            )
    body = batch_union([handle_solid, nose_solid] + grip_bumps)

    # Smooth internal elliptical/U-trough ribbon channel (`Z_floor = 0.40 mm`, `R_in = 2.14 mm`)
    n_arc = 32
    r_in = s.b_r_in
    z_floor = s.b_floor_t
    depth = z_sp - z_floor
    ch_pts_yz: List[Tuple[float, float]] = []
    for i in range(n_arc + 1):
        th = math.pi + math.pi * (i / n_arc)
        ch_pts_yz.append((r_in * math.cos(th), z_sp + depth * math.sin(th)))
    ch_pts_yz.extend([(r_in, z_sp + 3.0), (-r_in, z_sp + 3.0)])
    channel_cut = _loft_x_sections([ch_pts_yz, ch_pts_yz], [x_rear - 4.0, x_end + 2.0])

    # Rear exit funnel flare so ribbon slides smoothly out the handle rear
    ch_flare = [(y * 1.20, z) for y, z in ch_pts_yz]
    rear_funnel = _loft_x_sections([ch_flare, ch_pts_yz], [x_rear - 1.0, x_rear + 3.8])

    # Coaxial rear keychain lock holes (`X = -19.8, Y = ±8.6`, Ø4.20 mm) — symmetric under 180° X-flip!
    r_kh = 0.5 * s.b_keyhole_d
    kh_cuts = []
    for py in (-8.6, +8.6):
        kh_cuts.append(_cyl(r_kh, r_kh, z_sp + 3.0, segs=36, z0=-1.0).translate([-19.8, py, 0.0]))
        kh_cuts.append(_cyl(r_kh + 0.40, r_kh, 0.45, segs=36, z0=-0.05).translate([-19.8, py, 0.0]))

    # 4 Alignment Pins / Sockets (`X = -5.2` and `X = -13.2`, `Y = ±8.6`) — symmetric under 180° X-flip!
    pin_locs = [(-5.2, -8.6), (-5.2, +8.6), (-13.2, -8.6), (-13.2, +8.6)]
    if not is_upper:
        # Root-filleted monolithic alignment pins (`0.35 mm` 45° base stress-relief gusset!)
        r_p = 0.5 * s.b_pin_d  # 1.80 mm
        f_r = s.b_pin_fillet   # 0.35 mm
        n_ps = 36
        # 5-ring profile: embedded root -> gusset base -> straight shaft -> tip taper
        prof = [
            (z_sp - 0.60, r_p + f_r),
            (z_sp, r_p + f_r),
            (z_sp + f_r, r_p),
            (z_sp + 1.90, r_p),
            (z_sp + s.b_pin_h, r_p - 0.60),
        ]
        p_rings = [
            [(rad * math.cos(2 * math.pi * i / n_ps), rad * math.sin(2 * math.pi * i / n_ps)) for i in range(n_ps)]
            for _, rad in prof
        ]
        pin_unit = _loft_closed_rings(p_rings, [z for z, _ in prof])
        pins = [pin_unit.translate([px, py, 0.0]) for px, py in pin_locs]
        part = batch_union([body - batch_union([channel_cut, rear_funnel] + kh_cuts)] + pins)
    else:
        # Matching Ø4.00 mm through-sockets with 0.60 mm mating-face chamfer (clears pin root gusset!)
        r_s = 0.5 * s.b_pin_d + s.b_clr  # 2.00 mm
        socks = []
        for px, py in pin_locs:
            s_hole = _cyl(r_s, r_s, z_sp + 2.0, segs=36, z0=-1.0)
            s_ch = _cyl(r_s, r_s + 0.60, 0.65, segs=36, z0=z_sp - 0.60)
            s_ch_bot = _cyl(r_s + 0.30, r_s, 0.35, segs=36, z0=-0.05)
            socks.append(batch_union([s_hole, s_ch, s_ch_bot]).translate([px, py, 0.0]))
        part = body - batch_union([channel_cut, rear_funnel] + kh_cuts + socks)

    return part


def build_tool2_clamshell(s: MW262Spec) -> Tuple[mf.Manifold, mf.Manifold, np.ndarray]:
    low_raw = _build_clamshell_half(s, is_upper=False)
    up_raw = _build_clamshell_half(s, is_upper=True)

    bb_l = low_raw.bounding_box()
    cx_l, cy_l, cz_l = 0.5 * (bb_l[0] + bb_l[3]), 0.5 * (bb_l[1] + bb_l[4]), bb_l[2]
    bb_u = up_raw.bounding_box()
    cx_u, cy_u, cz_u = 0.5 * (bb_u[0] + bb_u[3]), 0.5 * (bb_u[1] + bb_u[4]), bb_u[2]

    low_p = low_raw.translate([-cx_l, -cy_l, -cz_l])
    up_p = up_raw.translate([-cx_u, -cy_u, -cz_u])

    T_u_to_raw = mat4_translate(cx_u, cy_u, cz_u)
    T_flip = mat4_translate(0.0, 0.0, 2.0 * s.b_z_axis) @ mat4_rot_axis([1.0, 0.0, 0.0], 180.0)
    T_raw_to_l = mat4_translate(-cx_l, -cy_l, -cz_l)
    T_closed = T_raw_to_l @ T_flip @ T_u_to_raw
    return low_p, up_p, T_closed


# ==============================================================================
# 5. GEOMETRY, WATERTIGHTNESS & VIRTUAL CLASP FIT AUDIT
# ==============================================================================
def _manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(mesh.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mesh.tri_verts, dtype=np.int64),
        process=False,
    )


def _z_slice_pts(tm: trimesh.Trimesh, z_val: float) -> np.ndarray:
    tris = tm.vertices[tm.faces]
    z0, z1, z2 = tris[:, 0, 2], tris[:, 1, 2], tris[:, 2, 2]
    hit = tris[(np.minimum(np.minimum(z0, z1), z2) <= z_val) & (np.maximum(np.maximum(z0, z1), z2) >= z_val)]
    if len(hit) == 0:
        return np.zeros((0, 2), dtype=np.float64)
    pts = []
    for i0, i1 in ((0, 1), (1, 2), (2, 0)):
        a, b = hit[:, i0, :], hit[:, i1, :]
        dz = b[:, 2] - a[:, 2]
        cross = ((a[:, 2] <= z_val) & (z_val <= b[:, 2])) | ((b[:, 2] <= z_val) & (z_val <= a[:, 2]))
        valid = cross & (np.abs(dz) > 1e-9)
        if np.any(valid):
            u = ((z_val - a[valid, 2]) / dz[valid])[:, None]
            pts.append(a[valid, :2] + u * (b[valid, :2] - a[valid, :2]))
    return np.concatenate(pts, axis=0) if pts else np.zeros((0, 2), dtype=np.float64)


def run_geometry_audit(
    s: MW262Spec,
    parts: Dict[str, mf.Manifold],
    stl_paths: Dict[str, Path],
    T_b_closed: np.ndarray,
) -> Dict[str, Any]:
    part_reps = []
    mech_checks = []
    all_ok = True

    print("\n--- [AUDIT 1] Watertightness, Bed Adhesion & Zero-Support Check ---")
    for nm, m in parts.items():
        wt = mesh_qa.audit_stl_watertight(stl_paths[nm])
        tm = _manifold_to_trimesh(m)
        bb = m.bounding_box()
        ext = [float(bb[3] - bb[0]), float(bb[4] - bb[1]), float(bb[5] - bb[2])]
        min_z = float(bb[2])
        isl = len(m.decompose())
        fv_z = tm.vertices[tm.faces, 2]
        fn = tm.face_normals
        areas = tm.area_faces
        bed_mask = (np.max(fv_z, axis=1) <= min_z + 0.25) & (fn[:, 2] < -0.95)
        z0_area = float(np.sum(areas[bed_mask]))
        low_v = tm.vertices[tm.vertices[:, 2] <= min_z + 0.30]
        bx = float(low_v[:, 0].max() - low_v[:, 0].min()) if len(low_v) >= 2 else 0.0
        by = float(low_v[:, 1].max() - low_v[:, 1].min()) if len(low_v) >= 2 else 0.0
        tip_ratio = float(ext[2] / max(min(bx, by), 0.1))
        oh_mask = (fn[:, 2] < -0.788) & (fv_z.mean(axis=1) > min_z + 0.30)
        oh_pct = 100.0 * float(np.sum(areas[oh_mask])) / max(float(np.sum(areas)), 1e-6)

        fails = []
        if not wt["is_closed_manifold"]:
            fails.append(f"NON-MANIFOLD: {wt}")
        if isl != 1:
            fails.append(f"ISLANDS={isl}")
        if min_z > 0.05:
            fails.append(f"FLOATING min_z={min_z:.3f}")
        if z0_area < 25.0:
            fails.append(f"LOW Z0={z0_area:.1f}")
        if ext[2] > 12.0 and tip_ratio > 4.5:
            fails.append(f"TIP_RATIO={tip_ratio:.2f}")
        if oh_pct > 18.0:
            fails.append(f"OVERHANG={oh_pct:.1f}%")
        ok = len(fails) == 0
        if not ok:
            all_ok = False
        print(
            f"  [{'PASS' if ok else 'FAIL'}] {nm:30s} | {ext[0]:4.1f}x{ext[1]:4.1f}x{ext[2]:4.1f}mm | "
            f"Z0={z0_area:5.1f}mm2 | oh={oh_pct:3.1f}% | isl={isl} | wt={wt['is_closed_manifold']}"
        )
        part_reps.append({
            "name": nm,
            "passed": ok,
            "failures": fails,
            "bbox_mm": [round(x, 2) for x in ext],
            "volume_mm3": round(float(m.volume()), 2),
            "triangles": int(wt["triangles"]),
            "watertight": bool(wt["is_closed_manifold"]),
            "islands": int(isl),
            "z0_area_mm2": round(z0_area, 1),
            "overhang_pct": round(oh_pct, 2),
        })

    print("\n--- [AUDIT 2] Mechanical Clearances & Virtual Festival Clasp Fit ---")
    v_clasp = (
        mf.Manifold.cylinder(s.clasp_length, 5.30, 5.30, 72, False)
        - mf.Manifold.cylinder(s.clasp_length + 2.0, 0.5 * s.clasp_bore_retracted_d, 0.5 * s.clasp_bore_retracted_d, 72, False).translate([0.0, 0.0, -1.0])
    )

    def _rec(name: str, ok: bool, detail: str):
        nonlocal all_ok
        if not ok:
            all_ok = False
        mech_checks.append({"check": name, "passed": bool(ok), "detail": detail})
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    # Tool 1: Barrel OD, ID, wall, reach & Virtual Clasp fit
    m_a = parts["MW262_1_Quill_Collar"]
    tm_a = _manifold_to_trimesh(m_a)
    pa15 = _z_slice_pts(tm_a, 15.0)
    cx_a = 0.5 * float(pa15[:, 0].min() + pa15[:, 0].max())
    r_est = 0.5 * float(pa15[:, 0].max() - pa15[:, 0].min())
    cy_a = float(pa15[:, 1].min()) + r_est
    rads_a = np.sqrt((pa15[:, 0] - cx_a) ** 2 + (pa15[:, 1] - cy_a) ** 2)
    r_in_a, r_out_a = float(np.percentile(rads_a, 2)), float(np.percentile(rads_a, 98))
    wall_a = r_out_a - r_in_a
    clash_a = float((m_a ^ v_clasp.translate([cx_a, cy_a, 9.5])).volume())
    reach_a = float(m_a.bounding_box()[5]) - s.a_fillet_z1
    _rec(
        "Tool 1 Quill Collar Fit",
        (2 * r_out_a <= 6.12) and (2 * r_in_a >= 5.05) and (0.40 <= wall_a <= 0.48) and (clash_a < 1e-4) and (reach_a >= 19.0),
        f"OD={2*r_out_a:.2f}mm, ID={2*r_in_a:.2f}mm, wall={wall_a:.2f}mm, reach={reach_a:.1f}mm, clasp_clash={clash_a:.5f}mm3",
    )

    # Tool 2: Closed assembly clash, pin clearance, 3-layer floor, circumscribed OD & Virtual Clasp fit
    m_b1 = parts["MW262_2A_Clamshell_Lower_Half"]
    m_b2 = parts["MW262_2B_Clamshell_Upper_Half"]
    m_b2_cl = apply_mat4(m_b2, T_b_closed)
    clash_b = float((m_b1 ^ m_b2_cl).volume())
    _rec("Tool 2 Clamshell Zero-Clash (2A vs 2B Closed)", clash_b < 1e-4, f"clash={clash_b:.5f}mm3")

    b_union = m_b1 + m_b2_cl
    tm_bu = _manifold_to_trimesh(b_union)
    bb_b1 = m_b1.bounding_box()
    x_mid = float(bb_b1[3]) - 9.0
    sec_u = tm_bu.section(plane_origin=[x_mid, 0.0, 0.0], plane_normal=[1.0, 0.0, 0.0])
    vu = sec_u.vertices
    yc_b = 0.5 * float(vu[:, 1].min() + vu[:, 1].max())
    zc_b = 0.5 * float(vu[:, 2].min() + vu[:, 2].max())
    od_b = 2.0 * float(np.sqrt((vu[:, 1] - yc_b) ** 2 + (vu[:, 2] - zc_b) ** 2).max())

    tm_b1 = _manifold_to_trimesh(m_b1)
    sec_1 = tm_b1.section(plane_origin=[x_mid, 0.0, 0.0], plane_normal=[1.0, 0.0, 0.0])
    v1 = sec_1.vertices
    mid_z = v1[np.abs(v1[:, 1] - yc_b) < 0.85, 2]
    floor_b = float(mid_z[mid_z > 0.10].min() - v1[:, 2].min())

    # Pin-in-socket radial clearance at Z = 4.0 mm (straight pin section above 0.35 mm root gusset!)
    p_pins = _z_slice_pts(tm_b1, 4.0)
    p_socks = _z_slice_pts(_manifold_to_trimesh(m_b2_cl), 4.0)
    dists, _ = cKDTree(p_socks).query(p_pins, k=1)
    pin_clr = float(np.percentile(dists, 5))

    v_clasp_x = v_clasp.rotate([0.0, 90.0, 0.0]).translate([float(bb_b1[3]) - 17.0, yc_b, zc_b])
    clash_b_clasp = float((b_union ^ v_clasp_x).volume())
    _rec(
        "Tool 2 Clamshell Nose OD, 3-Layer Floor, Pin Fit & Clasp Clearance",
        (od_b <= 6.08) and (0.38 <= floor_b <= 0.43) and (0.16 <= pin_clr <= 0.24) and (clash_b_clasp < 1e-4),
        f"circ_OD={od_b:.2f}mm, floor={floor_b:.2f}mm (3 layers!), pin_clr={pin_clr:.3f}mm, clasp_clash={clash_b_clasp:.5f}mm3",
    )

    return {"passed": all_ok, "parts": part_reps, "mechanical_checks": mech_checks}


# ==============================================================================
# 6. MAX-STRENGTH 3-PLATE NATIVE BAMBU `.3mf` PACKER + REAL CLI SLICER TELEMETRY
# ==============================================================================
def pack_max_strength_3plate_3mf(
    s: MW262Spec,
    stl_paths: Dict[str, Path],
    out_3mf: Path,
) -> Dict[str, Any]:
    """
    Packs a verified native Bambu Studio P2S 3-Plate `.3mf` with MAX-STRENGTH overrides:
      - Plate 1: Concept 1 Only (`MW262_1_Quill_Collar`)
      - Plate 2: Concept 2 Only (`MW262_2A` + `MW262_2B`)
      - Plate 3: Both Concepts Together (`MW262_1` + `MW262_2A` + `MW262_2B`)
    Then validates with `bambu-studio.exe --export-3mf` AND runs real `--slice 0`
    per-plate slicing to capture exact real Bambu Studio print times & filament grams!
    """
    fr_dir = find_workspace_root() / "scripts" / "franchises"
    if str(fr_dir) not in sys.path:
        sys.path.insert(0, str(fr_dir))
    import build_mw100_bambu_3mf as bm  # type: ignore

    # Verified Max-Strength per-object overrides (100% solid aligned longitudinal fibers!)
    max_str_ov = {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "6",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "alignedrectilinear",
        "infill_direction": "0",
        "top_shell_layers": "8",
        "bottom_shell_layers": "8",
        "wall_generator": "arachne",
        "detect_thin_wall": "1",
        "seam_position": "aligned",
    }

    c_teal = "#1F8A9C"
    c_amber = "#E8651A"

    plates_spec = [
        (
            "Plate 1 - Tool 1 Only (Quill Collar)",
            c_teal,
            1,
            [
                (stl_paths["MW262_1_Quill_Collar"], "MW262_1_Quill_Collar", 128.0, 128.0, max_str_ov, 1, c_teal),
            ],
        ),
        (
            "Plate 2 - Tool 2 Only (Flat-Print Clamshell)",
            c_amber,
            2,
            [
                (stl_paths["MW262_2A_Clamshell_Lower_Half"], "MW262_2A_Clamshell_Lower_Half", 128.0, 102.0, max_str_ov, 2, c_amber),
                (stl_paths["MW262_2B_Clamshell_Upper_Half"], "MW262_2B_Clamshell_Upper_Half", 128.0, 154.0, max_str_ov, 2, c_amber),
            ],
        ),
        (
            "Plate 3 - Combo (Both Tools Together)",
            c_teal,
            1,
            [
                (stl_paths["MW262_1_Quill_Collar"], "MW262_1_Quill_Collar", 128.0, 180.0, max_str_ov, 1, c_teal),
                (stl_paths["MW262_2A_Clamshell_Lower_Half"], "MW262_2A_Clamshell_Lower_Half", 128.0, 128.0, max_str_ov, 1, c_teal),
                (stl_paths["MW262_2B_Clamshell_Upper_Half"], "MW262_2B_Clamshell_Upper_Half", 128.0, 76.0, max_str_ov, 1, c_teal),
            ],
        ),
    ]

    # Patch project_settings template loader temporarily so global project defaults ALSO carry
    # Max-Strength settings (`initial_layer_print_height = "0.16"`, `wall_loops = "6"`, `100%` rectilinear, `0°`!)
    orig_loader = bm.load_bambu_p2s_settings_template

    def _max_str_template(filament_colors: list[str], any_supports: bool):
        raw_bytes, ver = orig_loader(filament_colors, any_supports)
        ps = json.loads(raw_bytes.decode("utf-8"))
        ps["layer_height"] = "0.12"
        ps["initial_layer_print_height"] = "0.16"
        ps["wall_loops"] = "6"
        ps["wall_generator"] = "arachne"
        ps["detect_thin_wall"] = "1"
        ps["ensure_vertical_shell_thickness"] = "enabled"
        ps["sparse_infill_density"] = "100%"
        ps["sparse_infill_pattern"] = "alignedrectilinear"
        ps["infill_direction"] = "0"
        ps["top_shell_layers"] = "8"
        ps["bottom_shell_layers"] = "8"
        ps["seam_position"] = "aligned"
        ps["outer_wall_speed"] = ["50", "50", "50"]
        ps["inner_wall_speed"] = ["70", "70", "70"]
        ps["enable_support"] = "0"
        ps["brim_type"] = "no_brim"
        return json.dumps(ps, indent=4).encode("utf-8"), ver

    bm.load_bambu_p2s_settings_template = _max_str_template
    try:
        summary = bm.build_native_multiplate_3mf(plates_spec, [c_teal, c_amber], out_3mf, s.title)
    finally:
        bm.load_bambu_p2s_settings_template = orig_loader

    # Verify real Bambu Studio CLI slicing (`--slice 0`) on this tiny 3-plate kit to extract EXACT
    # print times & filament grams per plate!
    bambu_bin = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
    slice_stats: Dict[int, Dict[str, Any]] = {}
    if bambu_bin.exists():
        with tempfile.TemporaryDirectory(prefix="mw262_slice_") as td:
            sliced_3mf = Path(td) / "sliced.3mf"
            res = subprocess.run(
                [str(bambu_bin), "--slice", "0", "--export-3mf", str(sliced_3mf), str(out_3mf)],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if res.returncode == 0 and sliced_3mf.exists():
                with zipfile.ZipFile(sliced_3mf, "r") as zs:
                    if "Metadata/slice_info.config" in zs.namelist():
                        si = ET.fromstring(zs.read("Metadata/slice_info.config"))
                        for pl in si.findall("plate"):
                            md = {m.attrib["key"]: m.attrib["value"] for m in pl.findall("metadata") if "key" in m.attrib}
                            pid = int(md.get("index", 0))
                            sec = int(float(md.get("prediction", 0) or 0))
                            w_g = float(md.get("weight", 0) or 0)
                            if w_g <= 0.0:
                                w_g = sum(float(f.attrib.get("used_g", 0) or 0) for f in pl.findall("filament"))
                            slice_stats[pid] = {
                                "print_time_sec": sec,
                                "print_time_str": f"{sec // 60} min" if sec < 3600 else f"{sec // 3600}h {(sec % 3600) // 60:02d}m",
                                "filament_g": round(w_g, 2),
                            }
                print(f"  [BAMBU CLI SLICE OK] Exact real slicer stats: {slice_stats}")
            else:
                print(f"  [WARN] Bambu CLI --slice 0 returned {res.returncode}: {(res.stderr or res.stdout)[:250]}")

    summary["real_slice_stats"] = slice_stats
    return summary


# ==============================================================================
# 7. MAIN ENTRYPOINT
# ==============================================================================
def main() -> int:
    s = MW262Spec()
    model_dir = Path(find_drive_root()) / "04_MakerWorld_Models" / s.folder_name
    stl_dir = model_dir / "05_Final_STL_Under500k"
    tmf_dir = model_dir / "06_Bambu_3MF_Profile"
    img_dir = model_dir / "02_Paint_And_Finish_Concepts"
    photo_dir = model_dir / "07_Real_Print_Photos"
    doc_dir = model_dir / "08_Build_Guide"
    for d in (stl_dir, tmf_dir, img_dir, photo_dir, doc_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("=" * 82)
    print(f"  BUILDING {s.mw_id}: {s.title}")
    print("=" * 82)

    m_t1 = build_tool1_quill_collar(s)
    m_t2a, m_t2b, T_b_closed = build_tool2_clamshell(s)

    parts = {
        "MW262_1_Quill_Collar": m_t1,
        "MW262_2A_Clamshell_Lower_Half": m_t2a,
        "MW262_2B_Clamshell_Upper_Half": m_t2b,
    }
    stl_paths: Dict[str, Path] = {}
    for nm, m in parts.items():
        p = stl_dir / f"{nm}_mm.stl"
        _write_clean_binary_stl(m, p)
        stl_paths[nm] = p
        bb = m.bounding_box()
        print(f"  [STL] {p.name:38s} | {bb[3]-bb[0]:4.1f}x{bb[4]-bb[1]:4.1f}x{bb[5]-bb[2]:4.1f}mm | vol={m.volume():6.1f}mm3")

    # Geometry & Virtual Clasp Fit Audit
    geom_rep = run_geometry_audit(s, parts, stl_paths, T_b_closed)
    if not geom_rep["passed"]:
        print("\n[FAIL] Geometry audit failed — halting before 3MF export!")
        return 1

    # Pack 3-Plate Max-Strength Native Bambu `.3mf` + Real Slicer Stats
    print("\n--- [3MF] Packing 3-Plate Max-Strength Native Bambu .3mf ---")
    tmf_path = tmf_dir / "MW_262_Festival_Wristband_Keepsake_Remover_3Plate_MaxStrength.3mf"
    pack_sum = pack_max_strength_3plate_3mf(s, stl_paths, tmf_path)

    # Mandatory 3D PEI Build-Plate Audit (`plate_audit.audit_3mf`)
    print("\n--- [PLATE AUDIT] Running Mandatory 3D PEI Build-Plate Audit ---")
    with acquire_blender_gpu_lock():
        plate_rep = plate_audit.audit_3mf(tmf_path, out_dir=tmf_dir)

    if not plate_rep.get("passed"):
        print(f"\n[FAIL] 3D Plate Audit failed: {plate_rep.get('failures')}")
        return 1

    # Save closed-assembly helper STL in temp / img_dir for rendering? Keep clean JSON report!
    qa_report = {
        "mw_id": s.mw_id,
        "title": s.title,
        "built_date": datetime.date.today().isoformat(),
        "overall_passed": bool(geom_rep["passed"] and plate_rep.get("passed")),
        "model_dir": str(model_dir),
        "threemf_path": str(tmf_path),
        "plate_audit_3d_jpg": plate_rep.get("visual_audit_sheet"),
        "max_strength_settings": {
            "layer_height_mm": 0.12,
            "initial_layer_height_mm": 0.16,
            "wall_loops": 6,
            "sparse_infill_density": "100%",
            "sparse_infill_pattern": "alignedrectilinear",
            "infill_direction_deg": 0,
            "top_bottom_shell_layers": 8,
            "wall_generator": "arachne",
            "detect_thin_wall": True,
            "outer_wall_speed_mms": 50,
            "inner_wall_speed_mms": 70,
            "supports": False,
            "brim": False,
        },
        "slicer_stats": pack_sum.get("real_slice_stats", {}),
        "geometry_audit": geom_rep,
        "plate_audit": plate_rep,
    }
    (model_dir / "QA_REPORT.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")

    # Export closed B2 transform for the companion Studio Render & Manual Generator
    (model_dir / "_build_meta.json").write_text(
        json.dumps({"T_b_closed": T_b_closed.tolist()}, indent=2),
        encoding="utf-8",
    )

    print("\n" + "=" * 82)
    print(f"  {s.mw_id} CAD + 3-PLATE MAX-STRENGTH .3mf PASSED (0 FAILURES!)")
    print(f"  3MF:   {tmf_path}")
    print(f"  AUDIT: {plate_rep.get('visual_audit_sheet')}")
    print("=" * 82)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
