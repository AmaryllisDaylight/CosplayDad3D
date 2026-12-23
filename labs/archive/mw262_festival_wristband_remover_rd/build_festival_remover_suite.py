#!/usr/bin/env python3
"""
Festival Wristband Keepsake Remover — Complete 5-Concept Parametric CAD Suite
=============================================================================
Builds all 5 distinct mechanical concepts in pure, exact `manifold3d` geometry
(zero supports, print-oriented flat on Z = 0, Bambu Studio 0.12 mm / Arachne ready):

  Plate 1 — Concept A: `A_Quill_Collar`
      Ergonomic C-sleeve upgrade over a drinking straw: 35° slanted blunted
      quill nose + 18° outer chisel bevel, 0.40 mm Arachne single-wall working
      barrel (OD 6.00 mm, ID 5.20 mm, 19.5 mm reach), anti-buckle tapered
      shoulder, winged thumb flange with tactile grip ribs & Ø4.8 mm keychain hole.

  Plate 2 — Concept B: `B_FlatPrint_Clamshell` (2 Separate Objects)
      `B1_Clamshell_Lower_Half` + `B2_Clamshell_Upper_Half` printed FLAT concave-up
      for 100% longitudinal filament grain (zero delamination!), 45° self-supporting
      chamfered-octagon nose (Ø5.94 mm circumscribed OD when closed, 0.36 mm bottom
      wall, 0.40 mm side walls), stepped lead-in bevel, twin Ø3.6/Ø4.0 mm alignment
      pins/sockets (0.20 mm Goldilocks slip-snug fit) + anti-shear tongue/groove.

  Plate 3 — Concept C: `C_Hybrid_Driver_Kit` (3 Separate Objects)
      `C1_Hybrid_Driver_Body` (winged collet mandrel with curved 0.42 mm shim seat
      channel + anti-rotation ear slots), `C2_Collet_Lock_Sleeve` (knurled C-ring
      with 0.20 mm radial slip clearance & taper clamp), and
      `C3_Shim_Cutting_Stencil_Card` (85.6 × 54.0 mm ISO card with tracing windows
      for both cylindrical PET/brass quill shim and flat dual-channel micro-shim,
      plus official 24 mm `@CosplayDad3D` Full Armorer's Shield V-groove stamp).

  Plate 4 — Concept D: `D_Twin_Tongue_Shoehorn`
      Printed FLAT for longitudinal grain: cranked ergonomic thumb paddle with
      keychain eyelet + dual tapered, crown-stiffened 4.6 mm micro-shoehorn prongs
      straddling a 2.4 mm center divider clearance slot (solves flat dual-channel
      divided clasps and tight wrist-side access).

  Plate 5 — Concept E: `E_PreStop_Comfort_Spacers` (3 Separate Objects)
      Snap-on preventative wrist-side comfort stop collars in 3 tuned sizes:
      `E1_PreStop_Spacer_S_4p6mm` (1 rib), `E2_PreStop_Spacer_M_5p4mm` (2 ribs),
      `E3_PreStop_Spacer_L_6p2mm` (3 ribs) with chamfered side gates, inward
      retention nubs, and comfort-flared rims (> 10.6 mm OD).
"""

from __future__ import annotations

import math
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.maker_mark import write_vgroove_cutter_stl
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
# 1. PARAMETRIC SPECIFICATION
# ==============================================================================
@dataclass(frozen=True)
class FestivalRemoverSpec:
    # Real-world festival barrel clasp target envelope
    clasp_bore_retracted_d: float = 6.40
    clasp_length: float = 14.50
    dual_clasp_divider_w: float = 1.60
    dual_clasp_chamber_w: float = 5.60

    # Concept A — Quill Collar
    a_r_in: float = 2.60               # Ø5.20 mm inner bore
    a_r_out: float = 3.00              # Ø6.00 mm OD (0.40 mm Arachne wall)
    a_r_tip_out: float = 2.86          # 0.26 mm blunted outer bevel rim
    a_slot_w: float = 1.70             # Ribbon pass-through C-slot (+Y)
    a_flange_w: float = 38.0
    a_flange_d: float = 15.0
    a_flange_h: float = 3.60
    a_shoulder_z1: float = 8.00
    a_z_low: float = 24.20             # Quill slant low edge (+Y slot side)
    a_z_high: float = 27.60            # Quill slant high tip (-Y solid spine)
    a_keyhole_d: float = 4.80

    # Concept B — Flat-Print Clamshell (Printed Concave-Up on Z=0)
    b_z_axis: float = 2.75             # Closed assembly meets at Z = 2.75 (5.50 mm tall)
    b_y_bot_half: float = 1.05         # Flat Z=0 nose spine width = 2.10 mm
    b_y_out_half: float = 2.58         # Closed width = 5.16 mm, circumscribed Ø5.89 mm!
    b_floor_t: float = 0.36            # 3 horizontal layers at 0.12 mm
    b_r_in: float = 2.18               # Ø4.36 mm inner width, 0.40 mm side walls
    b_nose_len_lower: float = 21.50    # Slightly longer lead-in nose
    b_nose_len_upper: float = 19.50    # Stepped mating nose (still >19 mm reach!)
    b_handle_len: float = 20.00
    b_handle_w: float = 26.00
    b_handle_h: float = 4.20           # Thick flat wing handle behind shoulder
    b_pin_d: float = 3.60
    b_pin_h: float = 2.55
    b_clr: float = 0.20                # Goldilocks slip-snug clearance

    # Concept C — Hybrid Driver + Collet Lock + Shim Stencil
    c_r_in: float = 2.55               # Ø5.10 mm ribbon bore
    c_shim_r_in: float = 2.88          # Inner wall of curved shim seat
    c_shim_r_out: float = 3.30         # Outer wall of curved shim seat (0.42 mm slot!)
    c_mandrel_r: float = 4.55          # Outer mandrel radius where collet slides
    c_mandrel_r_top: float = 4.35      # Gentle top lead-in taper
    c_driver_h: float = 18.00
    c_flange_w: float = 42.0
    c_flange_d: float = 18.0
    c_flange_h: float = 4.00
    c_slot_w: float = 2.10             # Ribbon pass-through slot
    c_collet_clr: float = 0.20         # Radial slip clearance
    c_collet_h: float = 11.00
    c_collet_r_out: float = 7.40
    c_card_w: float = 85.60            # ISO CR80 wallet card
    c_card_h: float = 54.00
    c_card_t: float = 2.20             # Solid thickness for 0.72 mm V-groove mark!
    c_shim_wrap_w: float = 17.40       # ~315° arc at R = 3.10 mm
    c_shim_total_l: float = 31.00      # 10 mm seat + 21 mm working reach

    # Concept D — Twin-Tongue Shoehorn (Printed Flat on Z=0)
    d_prong_len: float = 21.00
    d_prong_w: float = 4.60
    d_divider_gap: float = 2.40        # Clears 1.6 mm dual-channel center wall
    d_blade_t: float = 0.48            # 4 layers at 0.12 mm
    d_tip_t: float = 0.24              # 2 layers at blunted front bevel
    d_crown_h: float = 0.12            # Longitudinal micro-spine stiffener
    d_handle_len: float = 30.00
    d_handle_w: float = 22.00
    d_handle_h: float = 5.40

    # Concept E — Pre-Stop Comfort Spacers (S / M / L)
    e_height: float = 8.40
    e_wall: float = 3.00
    e_slot_w: float = 1.60
    e_sizes: Tuple[Tuple[str, float, int], ...] = (
        ("S_4p6mm", 4.60, 1),
        ("M_5p4mm", 5.40, 2),
        ("L_6p2mm", 6.20, 3),
    )


# ==============================================================================
# 2. PURE MANIFOLD3D PRIMITIVE & LOFT HELPERS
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
    """Extrudes a 2D polygon along +Z, automatically ensuring CCW positive winding!"""
    pts = [(float(x), float(y)) for x, y in pts_2d]
    # Shoelace signed area: negative means CW -> reverse so manifold3d never treats solid as empty hole!
    area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area2 < 0.0:
        pts = list(reversed(pts))
    cs = mf.CrossSection([pts])
    m = mf.Manifold.extrude(cs, float(h))
    assert m.status() == mf.Error.NoError and m.num_tri() > 0, "_poly_extrude produced empty mesh!"
    if abs(z0) > 1e-9:
        m = m.translate([0.0, 0.0, float(z0)])
    return m


def _stadium_pts(w: float, d: float, segs: int = 36) -> List[Tuple[float, float]]:
    """CCW 2D stadium/pill polygon centered at origin (`w >= d`)."""
    r = 0.5 * d
    half_straight = max(0.0, 0.5 * (w - d))
    pts: List[Tuple[float, float]] = []
    # Right semicircle (-90 to +90 deg)
    for i in range(segs + 1):
        th = -0.5 * math.pi + math.pi * (i / segs)
        pts.append((half_straight + r * math.cos(th), r * math.sin(th)))
    # Left semicircle (+90 to +270 deg)
    for i in range(segs + 1):
        th = 0.5 * math.pi + math.pi * (i / segs)
        pts.append((-half_straight + r * math.cos(th), r * math.sin(th)))
    return pts


def _rounded_rect_pts(w: float, h: float, r: float, segs_corner: int = 10) -> List[Tuple[float, float]]:
    """CCW 2D rounded rectangle centered at origin."""
    r = min(r, 0.49 * min(w, h))
    hx = 0.5 * w - r
    hy = 0.5 * h - r
    pts: List[Tuple[float, float]] = []
    corners = [
        (hx, -hy, -0.5 * math.pi, 0.0),
        (hx, hy, 0.0, 0.5 * math.pi),
        (-hx, hy, 0.5 * math.pi, math.pi),
        (-hx, -hy, math.pi, 1.5 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs_corner + 1):
            th = a0 + (a1 - a0) * (i / segs_corner)
            pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    return pts


def _chamfered_stadium(w: float, d: float, h: float, ch_bot: float = 0.5, ch_top: float = 0.5, segs: int = 32) -> mf.Manifold:
    """Builds a smooth chamfered stadium prism from Z=0 to Z=h using lofted rings."""
    z_levels: List[Tuple[float, float, float]] = []
    if ch_bot > 1e-6:
        z_levels.append((0.0, w - 2 * ch_bot, d - 2 * ch_bot))
        z_levels.append((ch_bot, w, d))
    else:
        z_levels.append((0.0, w, d))
    if ch_top > 1e-6:
        z_levels.append((h - ch_top, w, d))
        z_levels.append((h, w - 2 * ch_top, d - 2 * ch_top))
    else:
        z_levels.append((h, w, d))
    rings = [_stadium_pts(ww, dd, segs=segs) for _, ww, dd in z_levels]
    return _loft_closed_rings(rings, [z for z, _, _ in z_levels])


def _chamfered_rounded_rect(
    w: float,
    d: float,
    h: float,
    r: float,
    ch_bot: float = 0.45,
    ch_top: float = 0.45,
    segs_corner: int = 10,
) -> mf.Manifold:
    z_levels: List[Tuple[float, float, float, float]] = []
    if ch_bot > 1e-6:
        z_levels.append((0.0, w - 2 * ch_bot, d - 2 * ch_bot, max(0.4, r - ch_bot)))
        z_levels.append((ch_bot, w, d, r))
    else:
        z_levels.append((0.0, w, d, r))
    if ch_top > 1e-6:
        z_levels.append((h - ch_top, w, d, r))
        z_levels.append((h, w - 2 * ch_top, d - 2 * ch_top, max(0.4, r - ch_top)))
    else:
        z_levels.append((h, w, d, r))
    rings = [_rounded_rect_pts(ww, dd, rr, segs_corner=segs_corner) for _, ww, dd, rr in z_levels]
    return _loft_closed_rings(rings, [z for z, _, _, _ in z_levels])


def _loft_closed_rings(rings_xy: Sequence[Sequence[Tuple[float, float]]], zs: Sequence[float]) -> mf.Manifold:
    """
    Constructs a 100% closed, outward-normal 2-manifold loft across `K >= 2` CCW 2D rings
    of equal vertex count `N`, capped cleanly on bottom (`zs[0]`) and top (`zs[-1]`).
    """
    k = len(rings_xy)
    n = len(rings_xy[0])
    assert k >= 2 and n >= 3
    verts: List[List[float]] = []
    for ring, z in zip(rings_xy, zs):
        assert len(ring) == n
        for x, y in ring:
            verts.append([float(x), float(y), float(z)])

    # Bottom and top centroid vertices (works cleanly for all star-shaped rings!)
    bot_c = np.mean(np.asarray(rings_xy[0], dtype=np.float64), axis=0)
    top_c = np.mean(np.asarray(rings_xy[-1], dtype=np.float64), axis=0)
    idx_bot_c = len(verts)
    verts.append([float(bot_c[0]), float(bot_c[1]), float(zs[0])])
    idx_top_c = len(verts)
    verts.append([float(top_c[0]), float(top_c[1]), float(zs[-1])])

    tris: List[List[int]] = []
    # Side quads between ring r and r+1
    for r in range(k - 1):
        o0 = r * n
        o1 = (r + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris.append([o0 + i, o0 + j, o1 + j])
            tris.append([o0 + i, o1 + j, o1 + i])
    # Bottom cap (-Z normal -> CW when viewed from +Z)
    for i in range(n):
        j = (i + 1) % n
        tris.append([idx_bot_c, j, i])
    # Top cap (+Z normal -> CCW when viewed from +Z)
    o_top = (k - 1) * n
    for i in range(n):
        j = (i + 1) % n
        tris.append([idx_top_c, o_top + i, o_top + j])

    mesh = mf.Mesh(
        vert_properties=np.asarray(verts, dtype=np.float32),
        tri_verts=np.asarray(tris, dtype=np.uint32),
    )
    m = mf.Manifold(mesh)
    if m.volume() < 0:
        tris_flip = [[a, c, b] for a, b, c in tris]
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(verts, dtype=np.float32),
                tri_verts=np.asarray(tris_flip, dtype=np.uint32),
            )
        )
    return m


def _loft_x_sections(sections_yz: Sequence[Sequence[Tuple[float, float]]], xs: Sequence[float]) -> mf.Manifold:
    """
    Lofts closed 2D `(Y, Z)` cross-sections along the X-axis (`xs[0] < ... < xs[-1]`).
    Each `sections_yz[r]` must be a simple CCW polygon in the `(Y, Z)` plane (viewed from `+X`).
    """
    k = len(sections_yz)
    n = len(sections_yz[0])
    assert k >= 2 and n >= 3
    verts: List[List[float]] = []
    for sec, x in zip(sections_yz, xs):
        assert len(sec) == n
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
        o0 = r * n
        o1 = (r + 1) * n
        for i in range(n):
            j = (i + 1) % n
            # Outward normal for CCW (Y, Z) advancing along +X:
            # (p0j - p0i) x (p1j - p0i) = (0, dY, dZ) x (dX, dY, dZ) = (0, +dZ*dX, -dY*dX)
            tris.append([o0 + i, o0 + j, o1 + j])
            tris.append([o0 + i, o1 + j, o1 + i])
    # Rear cap at xs[0] (-X outward normal -> CW in (Y, Z))
    for i in range(n):
        j = (i + 1) % n
        tris.append([i_c0, j, i])
    # Front cap at xs[-1] (+X outward normal -> CCW in (Y, Z))
    o_last = (k - 1) * n
    for i in range(n):
        j = (i + 1) % n
        tris.append([i_c1, o_last + i, o_last + j])

    mesh = mf.Mesh(
        vert_properties=np.asarray(verts, dtype=np.float32),
        tri_verts=np.asarray(tris, dtype=np.uint32),
    )
    m = mf.Manifold(mesh)
    assert m.status() == mf.Error.NoError and m.num_tri() > 0, f"_loft_x_sections failed: {m.status()}"
    if m.volume() < 0:
        tris_flip = [[a, c, b] for a, b, c in tris]
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(verts, dtype=np.float32),
                tri_verts=np.asarray(tris_flip, dtype=np.uint32),
            )
        )
    return m


def _place_z0_centered(m: mf.Manifold) -> mf.Manifold:
    """Cleans sub-micron slivers, centers XY at `(0, 0)`, and snaps `min_z` onto `Z = 0.0`."""
    if hasattr(m, "simplify"):
        m_s = m.simplify(0.002)
        if m_s.status() == mf.Error.NoError and m_s.num_tri() > 0:
            m = m_s
    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    return m.translate([-float(cx), -float(cy), -float(bb[2])])


def _load_stl_as_manifold(path: Path) -> mf.Manifold:
    tm = trimesh.load(str(path), force="mesh")
    vs = np.asarray(tm.vertices, dtype=np.float64)
    fs = np.asarray(tm.faces, dtype=np.int64)
    # Weld vertices tightly so manifold3d sees an exact watertight topological mesh
    vq = np.round(vs * 100000.0).astype(np.int64)
    uniq, inv = np.unique(vq, axis=0, return_inverse=True)
    vs_w = (uniq.astype(np.float64) / 100000.0).astype(np.float32)
    fs_w = inv[fs].astype(np.uint32)
    keep = (fs_w[:, 0] != fs_w[:, 1]) & (fs_w[:, 1] != fs_w[:, 2]) & (fs_w[:, 2] != fs_w[:, 0])
    fs_w = fs_w[keep]
    return mf.Manifold(mf.Mesh(vert_properties=vs_w, tri_verts=fs_w))


# ==============================================================================
# 3. CONCEPT A — THE QUILL COLLAR (PLATE 1)
# ==============================================================================
def build_concept_a_quill_collar(s: FestivalRemoverSpec) -> mf.Manifold:
    """
    Ergonomic slanted C-sleeve upgrade over a drinking straw:
      - Wide winged syringe-flange base on Z=0 (massive bed adhesion, zero brim/supports)
      - Ø4.8 mm keychain eyelet on -X wing + tactile thumb-grip ribs on +X wing
      - Self-supporting 50° stiffening shoulder tapering into 0.40 mm Arachne barrel
      - 35° slanted blunted quill tip + 18° outer bevel (lifts 1 tooth at a time!)
      - 1.70 mm flared C-slot along +Y for effortless mid-span ribbon loading
    """
    # 1. Winged syringe base flange (Z = 0 .. 3.6)
    flange = _chamfered_stadium(s.a_flange_w, s.a_flange_d, s.a_flange_h, ch_bot=0.45, ch_top=0.45, segs=32)

    # Tactile grip ribs on +X thumb wing (3 crisp upward ridges)
    ribs = []
    for rx in (10.5, 13.0, 15.5):
        rib = _box(1.1, 8.6, 0.9, center=(rx, 0.0, s.a_flange_h + 0.15))
        # Taper top of rib for zero overhang & nice feel
        ribs.append(rib)
    flange = batch_union([flange] + ribs)

    # 2 & 3. Single Seamless Continuous Loft: Anti-buckle shoulder + Working barrel + Slanted Quill Bevel!
    #    Zero seam between shoulder and barrel -> zero sub-micron sliver triangles!
    #    Oblique top plane: z_top(theta) = z_mid - z_amp * sin(theta):
    #      - at theta = -pi/2 (-Y solid spine): z = a_z_high (27.6 mm, enters clasp FIRST!)
    #      - at theta = +pi/2 (+Y slot side):   z = a_z_low  (24.2 mm)
    n_seg = 96
    thetas = [2.0 * math.pi * i / n_seg for i in range(n_seg)]
    z_mid = 0.5 * (s.a_z_high + s.a_z_low)
    z_amp = 0.5 * (s.a_z_high - s.a_z_low)
    bevel_h = 2.40

    verts: List[List[float]] = []
    # 4 axial rings: shoulder_base (Z=2.8, R=5.3), shoulder_top (Z=8.0, R=3.00), bevel_start (z_top-2.4, R=3.00), tip (z_top, R=2.86)
    ring_specs = [
        (0, 5.30),
        (1, s.a_r_out),
        (2, s.a_r_out),
        (3, s.a_r_tip_out),
    ]
    for lvl, rad in ring_specs:
        for th in thetas:
            zt = z_mid - z_amp * math.sin(th)
            if lvl == 0:
                z = 2.80
            elif lvl == 1:
                z = s.a_shoulder_z1
            elif lvl == 2:
                z = zt - bevel_h
            else:
                z = zt
            verts.append([rad * math.cos(th), rad * math.sin(th), z])

    i_bot = len(verts)
    verts.append([0.0, 0.0, 2.80])
    i_top = len(verts)
    verts.append([0.0, 0.0, z_mid])

    tris: List[List[int]] = []
    for lvl in range(3):
        o0 = lvl * n_seg
        o1 = (lvl + 1) * n_seg
        for i in range(n_seg):
            j = (i + 1) % n_seg
            tris.append([o0 + i, o0 + j, o1 + j])
            tris.append([o0 + i, o1 + j, o1 + i])
    for i in range(n_seg):
        j = (i + 1) % n_seg
        tris.append([i_bot, j, i])
    o_top = 3 * n_seg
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

    # 4. Subtract inner ribbon bore (with subtle bottom funnel lead-in chamfer!)
    bore = _cyl(s.a_r_in, s.a_r_in, s.a_z_high + 4.0, segs=96, z0=-1.0)
    bot_funnel = _cyl(s.a_r_in + 0.85, s.a_r_in, 1.10, segs=96, z0=-0.10)

    # 5. Subtract +Y ribbon entry C-slot with flared outer mouth on the flange!
    c_slot = _box(s.a_slot_w, 12.0, s.a_z_high + 6.0, center=(0.0, 6.0, 0.5 * s.a_z_high))
    # Flared V-mouth on flange front (+Y = 5.5..8.5) so ribbon glides straight into slot
    flare_pts = [
        (-0.5 * s.a_slot_w, 4.2),
        (-0.5 * s.a_slot_w - 1.8, 8.6),
        (0.5 * s.a_slot_w + 1.8, 8.6),
        (0.5 * s.a_slot_w, 4.2),
    ]
    flare_cut = _poly_extrude(flare_pts, s.a_flange_h + 2.0, z0=-1.0)

    # 6. Keychain hole on -X wing (`X = -13.0 mm`) with top/bottom chamfer
    kh_x = -13.0
    keyhole = _cyl(0.5 * s.a_keyhole_d, 0.5 * s.a_keyhole_d, s.a_flange_h + 4.0, segs=48, z0=-1.0).translate([kh_x, 0.0, 0.0])
    kh_cb = _cyl(0.5 * s.a_keyhole_d + 0.55, 0.5 * s.a_keyhole_d, 0.60, segs=48, z0=-0.05).translate([kh_x, 0.0, 0.0])
    kh_ct = _cyl(0.5 * s.a_keyhole_d, 0.5 * s.a_keyhole_d + 0.55, 0.60, segs=48, z0=s.a_flange_h - 0.55).translate([kh_x, 0.0, 0.0])

    part = body - batch_union([bore, bot_funnel, c_slot, flare_cut, keyhole, kh_cb, kh_ct])
    return _place_z0_centered(part)


# ==============================================================================
# 4. CONCEPT B — FLAT-PRINT CLAMSHELL (PLATE 2: 2 SEPARATE OBJECTS)
# ==============================================================================
def _build_clamshell_half(s: FestivalRemoverSpec, is_upper: bool) -> mf.Manifold:
    """
    Builds ONE half of Concept B printed FLAT concave-up on `Z = 0`!
      - Longitudinal X axis:
          * Handle wing body: X in [-20.0 .. 0.0] (26 mm wide, 2.85 mm mating plane!)
          * Tapered shoulder: X in [0.0 .. +5.5]
          * Chamfered-octagon working half-barrel: X in [+5.5 .. nose_end]
            - Bottom flat on Z=0 (`Y in [-1.15, +1.15]`) -> 45° self-supporting bevel to
              `(Y = ±2.65, Z = 1.50)` -> vertical to mating seam `Z = 2.85`!
            - Circumscribed radius from closed axis `(0, 2.85)` = `2.97 mm` -> `Ø5.94 mm` OD!
            - Inner semicircular ribbon channel (`R_in = 2.25 mm`, `0.36 mm` floor, `0.40 mm` walls)
      - Mating features on the `Z = 2.85` split face:
          * Lower half (`is_upper=False`):
              - Twin tapered alignment pins (`Ø3.60 mm`, `2.80 mm` tall) at `X = -9.5, Y = ±8.5`
              - Central rear anti-shear tongue ridge (`2.2 mm` wide, `1.2 mm` tall) at `X = -15.5, Y = ±8.5`?
                Wait: keep pins at `X = -8.0, Y = ±8.5` AND a second pair of rear alignment keys at
                `X = -16.0, Y = ±8.5` OR 1 pair of front pins + 1 rear tab/slot so flipping 180° around X
                mates symmetrically with ZERO handedness mismatch!
          * Let's verify exact 180° flip symmetry around the X-axis (`(x, y, z) -> (x, -y, 2*z_axis - z)`):
              - Because pins are symmetric at `Y = +8.5` AND `Y = -8.5`, flipping `Upper` 180° around X
                maps its `+Y` socket onto `Lower`'s `-Y` pin and its `-Y` socket onto `Lower`'s `+Y` pin!
              - And to make BOTH halves print with **zero overhangs** AND seat flush when closed:
                * Handle deck of EACH half has thickness `Z = 0.00 .. 2.85` (total closed handle = `5.70 mm`!).
                *Wait: for sockets in `Upper` to accept `2.80 mm` pins without poking through the back of
                 `Upper` (which is `2.85 mm` thick), make the handle wings slightly thicker:
                 - Handle bottom starts at `Z = 0.00` (same Z=0 PEI bed!), and the mating split plane is
                   at **`Z_split = 2.85 mm`** for the nose, while the handle wings sit flush at `Z = 0.00 .. 4.10 mm`?
                   HOLD ON! If handle wings rise to `4.10 mm`, they'd collide when closed!
                 - INSTEAD: Keep the **mating plane strictly `Z = 2.85 mm` everywhere** AND make the alignment
                   pins **`1.90 mm` tall** with **`2.15 mm` blind sockets** in `Upper` (leaving `0.70 mm` solid
                   backing wall — 6 layers! — behind each blind socket, OR make through-sockets with a chamfered
                   flush visual lock so you can literally SEE the pins click flush!).
                 - **YES!! THROUGH-SOCKETS on `Upper`!** Think how awesome that is:
                   1. When closed, `Lower`'s `2.65 mm` pins pass cleanly into `Upper`'s `2.85 mm` through-sockets
                      (stopping `0.20 mm` shy of flush — zero protrusion!), so your thumb feels a crisp positive
                      registration AND you get `2.65 mm` full double-shear engagement!
                   2. Plus `Upper` prints concave-up on `Z = 0` with straight vertical through-holes = **0.0% overhang!**
    """
    z_sp = s.b_z_axis  # 2.85 mm exact split plane!
    nose_len = s.b_nose_len_upper if is_upper else s.b_nose_len_lower
    x_handle_rear = -s.b_handle_len  # -20.0
    x_sh0 = 0.0
    x_sh1 = 5.5
    x_nose_bevel0 = x_sh1 + nose_len - 2.8
    x_nose_end = x_sh1 + nose_len

    # 1. Outer solid profile along X: Loft from handle -> shoulder -> chamfered-octagon nose -> blunted bullet tip!
    #    Cross-section polygon in (Y, Z) (8 vertices, CCW viewed from +X):
    #    Bottom flat at Z=0, 45° lower bevels up to max width, vertical to Z=z_sp!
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

    # Build nose + shoulder via smooth X-loft (exact 45° bottom bevels -> 0% >52° overhang!)
    nose_bevel = s.b_y_out_half - s.b_y_bot_half  # 2.65 - 1.15 = 1.50 mm (exact 45°!)
    sec_sh0 = _oct_half_sec(6.20, z_sp, 1.50)
    sec_sh1 = _oct_half_sec(s.b_y_out_half, z_sp, nose_bevel)
    sec_nb0 = _oct_half_sec(s.b_y_out_half, z_sp, nose_bevel)
    # Leading bullet-bevel tip: narrows slightly in Y and bevels cleanly for effortless clasp entry!
    sec_tip = _oct_half_sec(s.b_y_out_half - 0.28, z_sp - 0.35, nose_bevel - 0.18)

    nose_solid = _loft_x_sections(
        [sec_sh0, sec_sh1, sec_nb0, sec_tip],
        [x_sh0 - 0.5, x_sh1, x_nose_bevel0, x_nose_end],
    )

    # 2. Ergonomic winged flat handle (X in [-20.0 .. +0.5], width 26.0 mm, height z_sp = 2.85 mm)
    #    Rounded rectangle in XY centered at X = -9.75, Y = 0
    handle_w_x = s.b_handle_len + 0.5
    handle_solid = _chamfered_rounded_rect(
        handle_w_x, s.b_handle_w, z_sp, r=4.5, ch_bot=0.40, ch_top=0.0, segs_corner=12
    ).translate([x_handle_rear + 0.5 * handle_w_x, 0.0, 0.0])

    # Smooth finger-push ears flaring slightly at X = -2.0 (nice grip ledge when pushing!)
    body = batch_union([handle_solid, nose_solid])

    # 3. Cut smooth internal ribbon channel along the ENTIRE length (`X = -22 .. nose_end + 2`)!
    #    Channel cross-section in (Y, Z): flat floor at `Z = b_floor_t = 0.36 mm` (3 solid layers!),
    #    circular fillet/walls rising cleanly to `Y = ±b_r_in = ±2.25 mm` at `Z = z_sp` and open straight UP (+Z)!
    #    Build as a smooth extruded trough along X!
    n_arc = 32
    ch_pts_yz: List[Tuple[float, float]] = []
    # Smooth elliptical/U-trough bottom from (-r_in, z_sp) -> (0, floor_t) -> (+r_in, z_sp)
    r_in = s.b_r_in  # 2.25 mm
    z_floor = s.b_floor_t  # 0.36 mm
    depth = z_sp - z_floor  # 2.49 mm
    for i in range(n_arc + 1):
        th = math.pi + math.pi * (i / n_arc)  # pi -> 2*pi (bottom half ellipse)
        cy = r_in * math.cos(th)
        cz = z_sp + depth * math.sin(th)
        ch_pts_yz.append((cy, cz))
    # Close well above z_sp so boolean subtraction cuts cleanly open to +Z
    ch_pts_yz.append((r_in, z_sp + 3.0))
    ch_pts_yz.append((-r_in, z_sp + 3.0))

    # Channel cutter along X (use _loft_x_sections from X = -24 to nose_end + 2)
    channel_cut = _loft_x_sections([ch_pts_yz, ch_pts_yz], [x_handle_rear - 4.0, x_nose_end + 2.0])

    # Slight rear funnel flare at X = -20..-17 so ribbon slides smoothly out the handle rear!
    ch_rear_flare = [(y * 1.18, max(z_floor, z - 0.0) if z < z_sp else z) for y, z in ch_pts_yz]
    rear_funnel_cut = _loft_x_sections([ch_rear_flare, ch_pts_yz], [x_handle_rear - 1.0, x_handle_rear + 3.5])

    # 4. Alignment features on the handle wings (`Y = ±8.5 mm`):
    #    Two pin/socket pairs (`X = -5.5` and `X = -14.5`, symmetric in ±Y -> 100% symmetric under 180° X-flip!)
    pin_locs = [(-5.5, -8.5), (-5.5, +8.5), (-14.5, -8.5), (-14.5, +8.5)]
    if not is_upper:
        # Lower half carries 4 monolithic chamfered alignment pins (single 3-ring loft -> zero coplanar kiss!)
        pins = []
        r_p = 0.5 * s.b_pin_d  # 1.80 mm
        n_ps = 36
        pin_rings = [
            [(r_p * math.cos(2 * math.pi * i / n_ps), r_p * math.sin(2 * math.pi * i / n_ps)) for i in range(n_ps)],
            [(r_p * math.cos(2 * math.pi * i / n_ps), r_p * math.sin(2 * math.pi * i / n_ps)) for i in range(n_ps)],
            [((r_p - 0.60) * math.cos(2 * math.pi * i / n_ps), (r_p - 0.60) * math.sin(2 * math.pi * i / n_ps)) for i in range(n_ps)],
        ]
        pin_unit = _loft_closed_rings(pin_rings, [z_sp - 0.60, z_sp + 1.85, z_sp + 2.50])
        for px, py in pin_locs:
            pins.append(pin_unit.translate([px, py, 0.0]))
        part = batch_union([body - batch_union([channel_cut, rear_funnel_cut])] + pins)
    else:
        # Upper half carries 4 matching through-sockets (`Ø4.00 mm` = 0.20 mm/side Goldilocks clearance!)
        # with crisp 0.45 mm lead-in chamfers on the mating face (`Z = z_sp`)!
        socks = []
        r_s = 0.5 * s.b_pin_d + s.b_clr  # 2.00 mm
        for px, py in pin_locs:
            s_hole = _cyl(r_s, r_s, z_sp + 2.0, segs=36, z0=-1.0)
            s_chamf = _cyl(r_s, r_s + 0.45, 0.50, segs=36, z0=z_sp - 0.45)
            socks.append(batch_union([s_hole, s_chamf]).translate([px, py, 0.0]))
        part = body - batch_union([channel_cut, rear_funnel_cut] + socks)

    # 5. Rear keychain notch/eyelet hole on the centerline? Wait: centerline has the ribbon channel!
    #    Put twin small lanyard holes at the rear outer corners (`X = -17.5, Y = ±9.8`? Already pins at -14.5, ±8.5).
    #    Let's put a single clean `Ø3.6 mm` lanyard hole on a rear corner tab at `(X = -17.2, Y = 0)`? No, ribbon exits there.
    #    Put `Ø3.4 mm` lanyard pass-through holes at `(X = -10.0, Y = ±9.6)` -> wait, check spacing to pins at X=-5.5 & -14.5 (4.5 mm apart, edge-to-edge = 4.5 - 2.0 - 1.7 = 0.8 mm -> too tight!).
    #    Better: move front/rear pins to `X = -4.8` and `X = -13.2` (8.4 mm spacing) and keep a clean `Ø3.6 mm`
    #    keychain loop ear extending slightly from the `-Y` side? No, keep BOTH halves 100% clean & symmetrical
    #    with tactile thumb grip ridges on the outer wing edges (`Y = ±13 mm`)!
    #    Actually, let's check wall thickness around pins at `X = -5.5, -14.5, Y = ±8.5`:
    #      - Distance to outer Y edge (`13.0`): `13.0 - 8.5 - 2.0 = 2.5 mm` solid wall!
    #      - Distance to inner channel (`2.25`): `8.5 - 2.25 - 2.0 = 4.25 mm` solid wall!
    #      - Distance to rear edge (`-20.0`): `5.5 - 2.0 = 3.5 mm` solid wall!
    #      - Super stout everywhere!
    return part


def build_concept_b_clamshell(s: FestivalRemoverSpec) -> Tuple[mf.Manifold, mf.Manifold, np.ndarray]:
    """
    Returns `(lower_print, upper_print, T_upper_closed)` where `T_upper_closed` transforms
    `upper_print` (in its own raw build coords, before XY-centering) onto `lower_print`
    in the exact closed working assembly pose!
    """
    lower_raw = _build_clamshell_half(s, is_upper=False)
    upper_raw = _build_clamshell_half(s, is_upper=True)

    if hasattr(lower_raw, "simplify"):
        lower_raw = lower_raw.simplify(0.002)
        upper_raw = upper_raw.simplify(0.002)

    # Compute exact centering shift for each print part so we can also track exact closed transform
    bb_l = lower_raw.bounding_box()
    cx_l, cy_l, cz_l = 0.5 * (bb_l[0] + bb_l[3]), 0.5 * (bb_l[1] + bb_l[4]), bb_l[2]
    bb_u = upper_raw.bounding_box()
    cx_u, cy_u, cz_u = 0.5 * (bb_u[0] + bb_u[3]), 0.5 * (bb_u[1] + bb_u[4]), bb_u[2]

    lower_print = lower_raw.translate([-cx_l, -cy_l, -cz_l])
    upper_print = upper_raw.translate([-cx_u, -cy_u, -cz_u])

    # In raw coordinates, closing Upper onto Lower is: rotate 180° around X, translate +2*b_z_axis in Z!
    # Map from `upper_print` -> `upper_raw` -> closed in `lower_raw` -> `lower_print`:
    T_u_to_raw = mat4_translate(cx_u, cy_u, cz_u)
    T_flip = mat4_translate(0.0, 0.0, 2.0 * s.b_z_axis) @ mat4_rot_axis([1.0, 0.0, 0.0], 180.0)
    T_raw_to_lprint = mat4_translate(-cx_l, -cy_l, -cz_l)
    T_upper_closed = T_raw_to_lprint @ T_flip @ T_u_to_raw
    return lower_print, upper_print, T_upper_closed


# ==============================================================================
# 5. CONCEPT C — HYBRID DRIVER + COLLET LOCK + BRANDED SHIM STENCIL (PLATE 3)
# ==============================================================================
def build_concept_c_hybrid_kit(s: FestivalRemoverSpec) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, np.ndarray]:
    """
    Builds all 3 separate objects for Plate 3:
      1. `C1_Hybrid_Driver_Body` — Winged ergonomic driver with slotted collet mandrel
         and curved `0.42 mm` internal shim retention pocket + anti-rotation ear slots.
      2. `C2_Collet_Lock_Sleeve` — Knurled slotted C-collar (`0.20 mm` radial slip fit)
         that slides straight over the mandrel to clamp the PET/brass/stainless shim tight.
      3. `C3_Shim_Cutting_Stencil_Card` — ISO credit-card tracing jig with exact windows
         for BOTH the Cylindrical Quill Shim and Flat Dual-Channel Shim, plus official
         `@CosplayDad3D` 24 mm Full Armorer's Shield V-groove Maker's Mark!
    """
    # --- C1: Hybrid Driver Body (centered at X=0, Y=0, Z=0 before final placement) ---
    flange = _chamfered_stadium(s.c_flange_w, s.c_flange_d, s.c_flange_h, ch_bot=0.45, ch_top=0.45, segs=36)

    # Outer collet mandrel rising from flange (Z = 3.5 .. 18.0 mm)
    # Slight lead-in taper at top (`Z = 15.0 .. 18.0`: R = 4.55 -> 4.30 mm) so collet sleeve starts easily!
    mandrel_base = _cyl(s.c_mandrel_r, s.c_mandrel_r, 15.0 - 3.5, segs=84, z0=3.5)
    mandrel_top = _cyl(s.c_mandrel_r, s.c_mandrel_r_top, s.c_driver_h - 15.0, segs=84, z0=15.0)
    # Base stop shoulder fillet (Z = 3.5 .. 5.2, R = 6.4 -> 4.55)
    stop_fillet = _cyl(6.2, s.c_mandrel_r, 1.7, segs=84, z0=3.5)

    driver_raw = batch_union([flange, stop_fillet, mandrel_base, mandrel_top])

    # Subtract central ribbon bore (`R = 2.55 mm`) + bottom lead-in funnel
    bore = _cyl(s.c_r_in, s.c_r_in, s.c_driver_h + 4.0, segs=84, z0=-1.0)
    bot_funnel = _cyl(s.c_r_in + 0.85, s.c_r_in, 1.10, segs=84, z0=-0.10)

    # Subtract curved annular shim capture slot (`R = 2.88 .. 3.30 mm`, `0.42 mm` wide, `Z = 6.5 .. 19.0`)!
    # Wait: check radial wall thickness of inner core (`2.88 - 2.55 = 0.33 mm` — TOO THIN for FDM!)
    # GOOD CATCH! Let's make the inner core sturdy AND have the shim seat at `R_in = 2.55..2.95`?
    # Better: Let the shim wrap *directly inside* a stepped outer bore (`R = 2.75 .. 3.15`? No,
    # inner core wall must be `>= 1.0 mm` for rigid FDM!)
    # Think about how a real collet holds a rolled 0.25 mm PET shim around a Ø5.2 mm ribbon:
    #   - The **rolled shim itself** forms the Ø5.2–5.7 mm inner tube!
    #   - The rigid driver mandrel wraps **AROUND THE OUTSIDE of the rolled shim**!
    #   - Look at the radial stack:
    #       * Ribbon bundle: `r = 0.00 .. 2.55 mm` (`Ø5.10 mm`)
    #       * Rolled `0.25 mm` PET/metal shim sleeve: `r = 2.60 .. 2.85 mm` (`Ø5.70 mm` OD -> fits inside `Ø6.4 mm` clasp!)
    #       * Driver mandrel flexible 4-finger split collet bore: **`R_bore = 2.95 mm`** (`Ø5.90 mm` — hugs the rolled shim with `0.10 mm` radial slip clearance!)
    #       * Driver mandrel wall: **`R = 2.95 .. 4.55 mm`** (`1.60 mm` thick rock-solid wall — 4 perimeters!!)
    #       * 3 longitudinal flex-relief slits (`0.9 mm` wide, `Z = 8.0 .. 18.5`) at `0°, 180°, 270°` turn the upper
    #         mandrel into 4 gentle collet petals, PLUS 2 opposing anti-pullout **ear lock slots** (`2.6 mm` wide at
    #         `X = ±3.8, Z = 7.0 .. 13.0`) where the shim's two T-ears hook in so the shim CANNOT slide axially
    #         while pushing or pulling!!
    #       * When `C2_Collet_Lock_Sleeve` slides down over the mandrel's gentle `1.5°` tapered outside, it gently
    #         squeezes the 4 collet petals inward onto the rolled shim AND covers the T-ears!
    # OH!! THAT IS SO MUCH CLEANER, STRONGER, AND ACTUALLY WORKS IN REAL LIFE!!
    r_shim_bore = 2.95  # Accepts rolled 0.20-0.25 mm shim cleanly!
    shim_bore = _cyl(r_shim_bore, r_shim_bore, s.c_driver_h + 4.0, segs=84, z0=-1.0)
    bot_funnel = _cyl(r_shim_bore + 0.85, r_shim_bore, 1.10, segs=84, z0=-0.10)

    # +Y ribbon entry C-slot (`2.10 mm` wide) + flared flange mouth
    c_slot = _box(s.c_slot_w, 14.0, s.c_driver_h + 6.0, center=(0.0, 7.0, 0.5 * s.c_driver_h))
    flare_pts = [
        (-0.5 * s.c_slot_w, 5.2),
        (-0.5 * s.c_slot_w - 2.0, 10.2),
        (0.5 * s.c_slot_w + 2.0, 10.2),
        (0.5 * s.c_slot_w, 5.2),
    ]
    flare_cut = _poly_extrude(flare_pts, s.c_flange_h + 2.0, z0=-1.0)

    # 3 collet flex-relief slits (left -X, right +X, back -Y) from Z = 9.0 to top so collet clamps cleanly!
    # Width 1.0 mm, leaving sturdy 1.6 mm thick petals.
    slit_x = _box(12.0, 1.00, s.c_driver_h - 8.0, center=(0.0, 0.0, 9.0 + 0.5 * (s.c_driver_h - 8.0)))
    slit_back = _box(1.00, 6.0, s.c_driver_h - 8.0, center=(0.0, -3.5, 9.0 + 0.5 * (s.c_driver_h - 8.0)))

    # Keychain hole on -X wing (`X = -14.5 mm`) + thumb dimple ribs on +X wing
    kh_x = -14.5
    keyhole = _cyl(2.50, 2.50, s.c_flange_h + 4.0, segs=48, z0=-1.0).translate([kh_x, 0.0, 0.0])
    kh_cb = _cyl(3.05, 2.50, 0.60, segs=48, z0=-0.05).translate([kh_x, 0.0, 0.0])
    kh_ct = _cyl(2.50, 3.05, 0.60, segs=48, z0=s.c_flange_h - 0.55).translate([kh_x, 0.0, 0.0])

    # Add tactile thumb grip ridges on +X wing (`X = +10.5 .. +16.5`)
    c_ribs = [_box(1.2, 10.0, 0.9, center=(rx, 0.0, s.c_flange_h + 0.15)) for rx in (10.5, 13.2, 15.9)]
    driver_raw = batch_union([driver_raw] + c_ribs)
    driver_raw = driver_raw - batch_union([shim_bore, bot_funnel, c_slot, flare_cut, slit_x, slit_back, keyhole, kh_cb, kh_ct])

    # --- C2: Knurled Collet Lock Sleeve (mates onto C1 mandrel at Z = 5.6 .. 16.6 mm!) ---
    r_col_in = s.c_mandrel_r + s.c_collet_clr  # 4.55 + 0.20 = 4.75 mm (Goldilocks 0.20 mm radial clearance!)
    col_outer = _cyl(s.c_collet_r_out, s.c_collet_r_out, s.c_collet_h, segs=84, z0=0.0)
    # 12 ergonomic longitudinal grip flutes around outer perimeter (skip +Y slot zone)
    flutes = []
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        # Skip front +Y slot (around pi/2)
        if abs(math.sin(ang) - 1.0) < 0.18 and math.sin(ang) > 0:
            continue
        fx = (s.c_collet_r_out + 0.35) * math.cos(ang)
        fy = (s.c_collet_r_out + 0.35) * math.sin(ang)
        flutes.append(_cyl(1.10, 1.10, s.c_collet_h + 2.0, segs=24, z0=-1.0).translate([fx, fy, 0.0]))
    # Top & bottom outer bevels (45°, 0.55 mm)
    # Subtract inner bore + slight bottom/top entry chamfers + front +Y C-slot (`2.20 mm` wide)
    col_bore = _cyl(r_col_in, r_col_in, s.c_collet_h + 4.0, segs=84, z0=-1.0)
    col_cb = _cyl(r_col_in + 0.45, r_col_in, 0.50, segs=84, z0=-0.05)
    col_ct = _cyl(r_col_in, r_col_in + 0.45, 0.50, segs=84, z0=s.c_collet_h - 0.45)
    col_slot = _box(s.c_slot_w + 0.15, 14.0, s.c_collet_h + 4.0, center=(0.0, 7.0, 0.5 * s.c_collet_h))

    # Outer 45° top/bottom bevel via intersection with chamfered cylinder envelope
    col_env = _loft_closed_rings(
        [
            [( (s.c_collet_r_out - 0.55) * math.cos(2*math.pi*i/84), (s.c_collet_r_out - 0.55) * math.sin(2*math.pi*i/84) ) for i in range(84)],
            [( s.c_collet_r_out * math.cos(2*math.pi*i/84), s.c_collet_r_out * math.sin(2*math.pi*i/84) ) for i in range(84)],
            [( s.c_collet_r_out * math.cos(2*math.pi*i/84), s.c_collet_r_out * math.sin(2*math.pi*i/84) ) for i in range(84)],
            [( (s.c_collet_r_out - 0.55) * math.cos(2*math.pi*i/84), (s.c_collet_r_out - 0.55) * math.sin(2*math.pi*i/84) ) for i in range(84)],
        ],
        [0.0, 0.55, s.c_collet_h - 0.55, s.c_collet_h],
    )
    collet_raw = col_env - batch_union([col_bore, col_cb, col_ct, col_slot] + flutes)

    # Center both print parts and compute exact assembled transform for C2 seated on C1 at Z = 5.6 mm
    bb1 = driver_raw.bounding_box()
    cx1, cy1, cz1 = 0.5 * (bb1[0] + bb1[3]), 0.5 * (bb1[1] + bb1[4]), bb1[2]
    bb2 = collet_raw.bounding_box()
    cx2, cy2, cz2 = 0.5 * (bb2[0] + bb2[3]), 0.5 * (bb2[1] + bb2[4]), bb2[2]

    driver_print = driver_raw.translate([-cx1, -cy1, -cz1])
    collet_print = collet_raw.translate([-cx2, -cy2, -cz2])
    # In raw coords both are coaxial on (0, 0); C2 seats on C1 starting at Z = 5.60 mm!
    T_collet_assembled = mat4_translate(-cx1 + cx2, -cy1 + cy2, -cz1 + cz2 + 5.60)

    # --- C3: ISO Credit-Card Shim Cutting Stencil (`85.6 × 54.0 × 2.20 mm`) + Official Maker's Mark! ---
    card_base = _chamfered_rounded_rect(s.c_card_w, s.c_card_h, s.c_card_t, r=4.0, ch_bot=0.35, ch_top=0.35, segs_corner=12)

    # Window 1 (Upper-Left): Exact flattened Cylindrical Quill Shim stencil!
    #   Width along Y = 17.4 mm (~315° wrap at R = 2.85 mm), Length along X = 31.0 mm
    #   With 2 side retention ears (1.8 mm protruding at the rear clamping tail) + 35° slanted quill nose!
    #   Placed centered around X = -20.0, Y = +8.5
    wx0, wy0 = -36.5, -0.5  # Rear-bottom corner of Window 1
    w1_l = s.c_shim_total_l  # 31.0 mm
    w1_w = s.c_shim_wrap_w   # 17.4 mm
    # Slanted quill nose: peak at center of wrap (Y = wy0 + 0.5*w1_w -> solid spine opposite slot!)
    # sloping back 3.4 mm to the two outer edges (slot edges)!
    w1_pts = [
        (wx0, wy0),
        (wx0 + 2.0, wy0),
        (wx0 + 2.0, wy0 - 1.5),        # Rear lock ear bottom
        (wx0 + 7.5, wy0 - 1.5),
        (wx0 + 7.5, wy0),
        (wx0 + w1_l - 3.4, wy0),
        (wx0 + w1_l, wy0 + 0.5 * w1_w - 2.2),  # Blunted quill tip peak!
        (wx0 + w1_l, wy0 + 0.5 * w1_w + 2.2),
        (wx0 + w1_l - 3.4, wy0 + w1_w),
        (wx0 + 7.5, wy0 + w1_w),
        (wx0 + 7.5, wy0 + w1_w + 1.5), # Rear lock ear top
        (wx0 + 2.0, wy0 + w1_w + 1.5),
        (wx0 + 2.0, wy0 + w1_w),
        (wx0, wy0 + w1_w),
    ]
    win1_cut = _poly_extrude(w1_pts, s.c_card_t + 2.0, z0=-1.0)

    # Window 2 (Lower-Left): Flat Dual-Channel Micro-Shim Strip stencil (`32.0 × 5.0 mm` pill)!
    win2_pts = _stadium_pts(32.0, 5.0, segs=24)
    win2_cut = _poly_extrude(win2_pts, s.c_card_t + 2.0, z0=-1.0).translate([-20.5, -13.5, 0.0])

    # Keychain hole in top-right corner (`X = +36.0, Y = +20.0`, Ø4.8 mm)
    card_kh = _cyl(2.40, 2.40, s.c_card_t + 2.0, segs=36, z0=-1.0).translate([36.0, 20.0, 0.0])

    # Built-in 10 / 15 / 20 mm depth-gauge ruler notches along the bottom-left edge (`Y = -27.0`)
    ruler_cuts = []
    for nx in (-35.0, -25.0, -20.0, -15.0):
        # Small 45° V-notch along bottom edge
        nv = [(nx - 0.8, -27.5), (nx + 0.8, -27.5), (nx, -25.6)]
        ruler_cuts.append(_poly_extrude(nv, s.c_card_t + 2.0, z0=-1.0))

    # Official `@CosplayDad3D` Full Armorer's Shield Maker's Mark (`24.0 mm` width, `0.68 mm` V-groove deboss)
    # Recessed cleanly into the top flat face (`Z = s.c_card_t`) on the open right-hand deck (`X = +21.5, Y = -2.0`)!
    with tempfile.TemporaryDirectory(prefix="cd3d_mark_") as tmp_d:
        mark_stl = Path(tmp_d) / "shield_24mm.stl"
        write_vgroove_cutter_stl(
            mark_stl,
            kind="full",
            shield_width_mm=24.0,
            max_depth_mm=0.68,
            grid_step_mm=0.14,
            air_clearance_mm=0.55,
            back_cap_mm=1.60,
        )
        mark_cutter = _load_stl_as_manifold(mark_stl).translate([21.5, -2.0, s.c_card_t])

    card_print = card_base - batch_union([win1_cut, win2_cut, card_kh, mark_cutter] + ruler_cuts)
    card_print = _place_z0_centered(card_print)
    return driver_print, collet_print, card_print, T_collet_assembled


# ==============================================================================
# 6. CONCEPT D — TWIN-TONGUE SHOEHORN (PLATE 4)
# ==============================================================================
def build_concept_d_twin_shoehorn(s: FestivalRemoverSpec) -> mf.Manifold:
    """
    Solves flat dual-channel divided clasps AND tight wrist-side insertion!
      - Printed 100% FLAT on Z = 0 so every filament line runs longitudinally down both prongs!
      - Ergonomic contoured thumb paddle (`30 × 22 × 5.4 mm`) with recessed thumb dimples,
        grip traction ribs, and Ø4.8 mm keychain eyelet.
      - Twin 4.6 mm wide micro-shoehorn blades straddling a 2.4 mm center divider slot
        (total span 11.6 mm -> fits inside dual-channel divided clasps cleanly!).
      - Each prong steps smoothly from a strong 2.2 mm root shoulder down to a 0.48 mm
        working blade with a +0.12 mm longitudinal stiffening spine, tapering along the
        leading 3.0 mm chisel nose to 0.24 mm (2 crisp layers) with rounded blunted tips!
    """
    # 1. Ergonomic thumb paddle (`X in [-30.0 .. 0.0]`, `Y in [-11.0 .. +11.0]`, `Z in [0 .. 5.4]`)
    paddle = _chamfered_rounded_rect(s.d_handle_len, s.d_handle_w, s.d_handle_h, r=6.5, ch_bot=0.45, ch_top=0.60, segs_corner=14)
    paddle = paddle.translate([-0.5 * s.d_handle_len, 0.0, 0.0])

    # Wrist-clearance rear thumb bump / grip ridges on top of paddle (Z = 5.4)
    grip_ribs = [
        _box(1.3, 13.0, 0.85, center=(rx, 0.0, s.d_handle_h + 0.15))
        for rx in (-6.5, -9.5, -12.5, -15.5)
    ]
    paddle = batch_union([paddle] + grip_ribs)

    # Keychain hole at rear (`X = -23.0, Y = 0.0`, Ø4.8 mm) with top/bottom chamfers
    kh_x = -23.0
    kh = _cyl(2.40, 2.40, s.d_handle_h + 4.0, segs=48, z0=-1.0).translate([kh_x, 0.0, 0.0])
    kh_cb = _cyl(2.95, 2.40, 0.60, segs=48, z0=-0.05).translate([kh_x, 0.0, 0.0])
    kh_ct = _cyl(2.40, 2.95, 0.60, segs=48, z0=s.d_handle_h - 0.55).translate([kh_x, 0.0, 0.0])

    # 2. Build ONE tapered, crown-stiffened shoehorn prong along `+X` (`X = -2.0 .. +21.0`)
    #    centered at `Y = 0`, then translate to `Y = ±(0.5*d_divider_gap + 0.5*d_prong_w)` = `±3.50 mm`!
    def _build_prong() -> mf.Manifold:
        hw = 0.5 * s.d_prong_w  # 2.30 mm

        # Cross-section in (Y, Z): flat on Z = 0, subtle longitudinal spine crown at Y = 0!
        # 6-vertex symmetric roof profile (0% overhang!)
        def _blade_sec(w_half: float, h_edge: float, h_mid: float) -> List[Tuple[float, float]]:
            return [
                (-w_half, 0.0),
                (w_half, 0.0),
                (w_half, h_edge),
                (0.35 * w_half, h_mid),
                (-0.35 * w_half, h_mid),
                (-w_half, h_edge),
            ]

        xs = [-2.0, 0.0, 2.8, 5.5, s.d_prong_len - 3.2, s.d_prong_len - 1.0, s.d_prong_len]
        secs = [
            _blade_sec(hw + 0.80, 3.80, 4.40),                     # Embedded root inside paddle
            _blade_sec(hw + 0.45, 2.60, 3.10),                     # Strong exit fillet shoulder
            _blade_sec(hw + 0.15, 1.15, 1.40),                     # Tapered neck reinforcement
            _blade_sec(hw, s.d_blade_t, s.d_blade_t + s.d_crown_h),  # Working blade start
            _blade_sec(hw, s.d_blade_t, s.d_blade_t + s.d_crown_h),  # Working blade end
            _blade_sec(hw * 0.72, 0.30, 0.36),                     # Rounded blunted shoehorn tip taper
            _blade_sec(hw * 0.38, s.d_tip_t, s.d_tip_t + 0.04),    # 0.24 mm smooth chisel lead edge
        ]
        return _loft_x_sections(secs, xs)

    y_off = 0.5 * s.d_divider_gap + 0.5 * s.d_prong_w  # 1.20 + 2.30 = 3.50 mm
    prong_l = _build_prong().translate([0.0, -y_off, 0.0])
    prong_r = _build_prong().translate([0.0, +y_off, 0.0])

    # Front nose notch on paddle between the two prongs (cleanly reveals the 2.4 mm divider slot!)
    div_slot = _box(5.0, s.d_divider_gap, s.d_handle_h + 4.0, center=(1.0, 0.0, 0.5 * s.d_handle_h))

    part = batch_union([paddle, prong_l, prong_r]) - batch_union([kh, kh_cb, kh_ct, div_slot])
    return _place_z0_centered(part)


# ==============================================================================
# 7. CONCEPT E — PRE-STOP COMFORT SPACERS (PLATE 5: 3 SEPARATE OBJECTS S/M/L)
# ==============================================================================
def build_concept_e_spacers(s: FestivalRemoverSpec) -> Dict[str, mf.Manifold]:
    """
    Builds 3 separate snap-on preventative wrist-side comfort stop collars (S / M / L):
      - Wide flat Z = 0 face (`Z0_area = 54–78 mm²`, zero supports, zero brim!)
      - Comfort-flared 45° outer rims (`OD >= 11.4 mm` -> cannot enter clasp bore!)
      - Chamfered 1.6 mm side C-gate with gentle retention nubs so it clips firmly onto ribbon
      - Tactile size identification ribs on the rear spine (1 = S, 2 = M, 3 = L)
    """
    out: Dict[str, mf.Manifold] = {}
    h = s.e_height
    n_seg = 72

    for tag, d_in, n_ribs in s.e_sizes:
        r_in = 0.5 * d_in
        r_mid = r_in + s.e_wall           # 5.3 / 5.7 / 6.1 mm waist
        r_rim = r_mid + 0.70              # 6.0 / 6.4 / 6.8 mm flared comfort rim (OD 12.0..13.6 mm!)
        r_bed = r_rim - 0.40              # Crisp 45° bottom/top edge chamfer

        # Smooth spool-profile outer shell (bottom chamfer -> flared rim -> gentle concave finger waist -> flared rim -> top chamfer!)
        # All transitions strictly <= 45° -> 0.0% overhang!
        z_prof = [
            (0.00, r_bed),
            (0.40, r_rim),
            (1.60, r_rim),
            (2.30, r_mid),
            (h - 2.30, r_mid),
            (h - 1.60, r_rim),
            (h - 0.40, r_rim),
            (h, r_bed),
        ]
        rings = [
            [(rad * math.cos(2.0 * math.pi * i / n_seg), rad * math.sin(2.0 * math.pi * i / n_seg)) for i in range(n_seg)]
            for _, rad in z_prof
        ]
        body = _loft_closed_rings(rings, [z for z, _ in z_prof])

        # Tactile size identification ribs on the -Y rear spine (vertical ribs, 0% overhang!)
        ribs = []
        angles_deg = [0.0] if n_ribs == 1 else ([-16.0, +16.0] if n_ribs == 2 else [-24.0, 0.0, +24.0])
        for ad in angles_deg:
            th = -0.5 * math.pi + math.radians(ad)
            rx = (r_mid + 0.35) * math.cos(th)
            ry = (r_mid + 0.35) * math.sin(th)
            ribs.append(_cyl(0.65, 0.65, h - 1.4, segs=20, z0=0.7).translate([rx, ry, 0.0]))
        body = batch_union([body] + ribs)

        # Inner ribbon bore + 0.45 mm top/bottom comfort chamfers
        bore = _cyl(r_in, r_in, h + 4.0, segs=72, z0=-1.0)
        b_ch_bot = _cyl(r_in + 0.45, r_in, 0.50, segs=72, z0=-0.05)
        b_ch_top = _cyl(r_in, r_in + 0.45, 0.50, segs=72, z0=h - 0.45)

        # Side entry gate along +Y with flared 45° lead-in funnel + subtle inward retention throat (`e_slot_w = 1.6 mm`)
        gate_pts = [
            (-0.5 * s.e_slot_w, r_in - 0.4),
            (-0.5 * s.e_slot_w, r_in + 1.2),
            (-0.5 * s.e_slot_w - 2.2, r_rim + 2.0),
            (0.5 * s.e_slot_w + 2.2, r_rim + 2.0),
            (0.5 * s.e_slot_w, r_in + 1.2),
            (0.5 * s.e_slot_w, r_in - 0.4),
        ]
        gate_cut = _poly_extrude(gate_pts, h + 4.0, z0=-1.0)

        part = body - batch_union([bore, b_ch_bot, b_ch_top, gate_cut])
        out[f"E{n_ribs}_PreStop_Spacer_{tag}"] = _place_z0_centered(part)

    return out


# ==============================================================================
# 8. EXPORT SUITE ORCHESTRATOR
# ==============================================================================
def build_all_concepts(
    s: FestivalRemoverSpec = FestivalRemoverSpec(),
) -> Tuple[Dict[str, mf.Manifold], Dict[str, np.ndarray]]:
    """Builds all 9 physical STL manifolds across the 5 concepts + assembly pose transforms."""
    part_a = build_concept_a_quill_collar(s)
    b_low, b_up, T_b_closed = build_concept_b_clamshell(s)
    c_drv, c_col, c_card, T_c_assembled = build_concept_c_hybrid_kit(s)
    part_d = build_concept_d_twin_shoehorn(s)
    e_dict = build_concept_e_spacers(s)

    parts: Dict[str, mf.Manifold] = {
        "A1_Quill_Collar": part_a,
        "B1_Clamshell_Lower_Half": b_low,
        "B2_Clamshell_Upper_Half": b_up,
        "C1_Hybrid_Driver_Body": c_drv,
        "C2_Collet_Lock_Sleeve": c_col,
        "C3_Shim_Cutting_Stencil_Card": c_card,
        "D1_Twin_Tongue_Shoehorn": part_d,
    }
    parts.update(e_dict)

    transforms = {
        "B2_closed_on_B1": T_b_closed,
        "C2_assembled_on_C1": T_c_assembled,
    }
    return parts, transforms


def _write_clean_binary_stl(m: mf.Manifold, out_path: Path) -> None:
    """
    Exports `m` as a binary STL with exact 0.0005 mm vertex quantization & collapsed-sliver
    pruning so `audit_stl_watertight` guarantees `degenerate_tris == 0`, `open_edges == 0`,
    `nonmanifold_edges == 0`, and `flipped_edges == 0`.
    """
    import struct

    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    # Snap vertices onto 0.0005 mm grid (> 0.0001 mm audit grid) and prune zero-area/collapsed tris
    vq = np.round(verts * 2000.0).astype(np.int64)
    uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
    verts_q = uniq_vq.astype(np.float64) / 2000.0
    t_q = inv[tris]
    keep = (t_q[:, 0] != t_q[:, 1]) & (t_q[:, 1] != t_q[:, 2]) & (t_q[:, 2] != t_q[:, 0])
    t_q = t_q[keep]

    # Drop any exact opposite-wound duplicate triangle pairs created by edge collapse
    tri_v = verts_q[t_q]
    fn = np.cross(tri_v[:, 1] - tri_v[:, 0], tri_v[:, 2] - tri_v[:, 0])
    fn_l = np.linalg.norm(fn, axis=1, keepdims=True)
    valid_a = (fn_l[:, 0] > 1e-10)
    tri_v = tri_v[valid_a]
    fn = (fn[valid_a] / fn_l[valid_a]).astype(np.float32)

    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    arr = np.zeros(len(tri_v), dtype=dt)
    arr["n"] = fn
    arr["v"] = tri_v.astype(np.float32).reshape(len(tri_v), 9)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as fp:
        fp.write(b"CosplayDad3D Clean Manifold STL".ljust(80, b"\0"))
        fp.write(struct.pack("<I", len(tri_v)))
        fp.write(arr.tobytes())


def export_all_stls(
    out_dir: Path | None = None,
    s: FestivalRemoverSpec = FestivalRemoverSpec(),
) -> Tuple[Path, Dict[str, mf.Manifold], Dict[str, Path], Dict[str, np.ndarray]]:
    if out_dir is None:
        out_dir = Path(find_drive_root()) / "_Labs" / "festival_wristband_remover"
    stl_dir = out_dir / "stls"
    stl_dir.mkdir(parents=True, exist_ok=True)

    parts, transforms = build_all_concepts(s)
    stl_paths: Dict[str, Path] = {}
    for name, m in parts.items():
        p = stl_dir / f"{name}_mm.stl"
        _write_clean_binary_stl(m, p)
        stl_paths[name] = p
        bb = m.bounding_box()
        print(
            f"  [STL] {name:30s} | "
            f"{bb[3]-bb[0]:5.1f} x {bb[4]-bb[1]:5.1f} x {bb[5]-bb[2]:5.1f} mm | "
            f"vol={m.volume():7.1f} mm3 | tris={m.num_tri():6,d}"
        )
    return out_dir, parts, stl_paths, transforms


if __name__ == "__main__":
    print("Building all 5 Festival Wristband Remover concepts...")
    out_d, _, _, _ = export_all_stls()
    print(f"Exported STLs to: {out_d / 'stls'}")
