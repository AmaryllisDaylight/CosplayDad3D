#!/usr/bin/env python3
"""
Expo FoldForge Kit `E10` — Foldable Sewer Sluice Overpass (Cycle 4)
===================================================================
3-Panel 90-deg U-Shaped Urban Storm-Sewer Sluice Overpass (`~173 x 101 x 91.5 mm`, 1.89:1 squat concept ratio!):
  Cycle 4 — BattleForge v5 ZBrush Damage & Edge Erosion + All 5 C3 Critic Fixes:
    1. [Chunky Varied Dressed Ashlar Masonry (Grazing-Light Pop!)]:
         - Replaced wide-bevel pillow stones with custom asymmetric crisp-faced dressed ashlar
           (`0.38 mm` sharp top/left/right mortar bevels + `40.5 deg` FDM-safe bottom bevel, bold
           per-block depth variation `0.90..1.72 mm`, subtle per-block course jitter & varied widths)
           across front facade, outer bays, piers, parapets, side walls, and radial voussoirs!
    2. [Clean Arch-to-Cornice Clearance (Panel 6 Macro Fix)]:
         - Lowered culvert crown (`ARCH_SPRING_Z=19.5`, `ARCH_APEX_Z=51.5`, keystone top `60.6 mm`)
           giving a FULL unbroken `7.6 mm` masonry course beneath the `Z=68.2 mm` bridge cornice
           (zero pinched sliver seam!), and refined cornice slab joints to shallow dressed bevels.
    3. [Tailored BattleForge v5 ZBrush Damage (`run_battleforge_panel`)]:
         - Flat-planed `TrimDynamic` corner chipping (`surface_relief=0.04` -> zero noisy static!),
           crisp concave `ShellCraterSpec` blasts, `AutocannonBurstSpec` parapet scars, and
           branching `CrackSpec` fissures across piers & flanks — strictly protecting hinges,
           culvert/hatch bays, pipes & flat decks (`0.000 mm^3` clash!).
         - Plus crisp angular spalling on rear parapet piers & voussoirs, cracked outer cobblestone
           paver edges, and subtle shrapnel-dented cast-iron pipe collars!
    4. [Deeper Deck Drain Grates, Smooth 24-Seg Pipe Elbows & Coffered Deck Underside (Panel 2)]:
         - Upgraded all 3 roadway storm drain grates to crisp `1.20 mm`-deep square-walled slotted
           iron troughs (`>= 73 mm` inscribed flat base!).
         - Smoothed both 90-deg cast-iron pipe elbows (`n_seg=24`, `n_ring=32` -> zero faceting!).
         - Added 6 recessed `40-deg` coffered stone vault bays & transverse ceiling ribs across the
           bridge deck underside (visible in Panel 2!) while preserving dead-flat `Z=0` PEI contact
           and the upright `28 mm` `COSPLAY / DAD 3D` Armorer's Shield!
    5. [Interlocking Stowed-Deck Folded Travel Kinematics (Panel 4)]:
         - The Drop-Lock v2 cobblestone deck stows upright directly behind the folded Left Wing
           (`Y = 37.4..45.8 mm`) with its rear stone parapet hooking neatly FORWARD over the
           `76.2 mm` folded side wings (`Z = 76.9..84.0 mm`, `0.000 mm^3` clash!) — visually
           accounting for ALL parts in a compact `54.8 mm` travel brick with ZERO open arch gap!
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    CrackSpec,
    ShellCraterSpec,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
)
from cosplaydad.cad.parts.terrain_primitives import (
    support_free_hex_bolt,
)

from expo_12_common import (
    build_corbel_with_boss,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
    build_hidden_interior_pip_hinge,
    clean_nonempty_islands,
    clip_halfplane_2d,
    compute_hinge_knuckle_wall_mm,
    ensure_shield_upright,
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

KIT_ID = "E10"
SLUG = "e10_sewer_sluice_overpass"
TITLE = "Foldable Sewer Sluice Overpass"
GENRE = "Urban"
COLOR_HEX = "#75736C"
EXPECTED_BALCONY_Z = 76.2

# Core architectural dimensions (mm) — squat wide concept silhouette (~173 x 101 x 91.5 mm!)
W_HALF = 84.0           # Center wall outer X = [-84 .. +84]
WING_LEN = 93.4         # Side wings span Y = [0 .. 93.4] -> stowed deck parapet hooks cleanly above 76.2 mm folded wings!
WALL_T = 7.4            # Core wall thickness
Y_EXT = 0.0
Y_INT = WALL_T          # +7.40
X_INT = W_HALF - WALL_T # +76.60

DECK_THICK = 8.40
DECK_SEAT_Z = EXPECTED_BALCONY_Z - DECK_THICK   # 67.80 mm
CORBEL_TOP_Z = DECK_SEAT_Z - 0.10               # 67.70 mm
PARAPET_TOP_Z = 88.2                            # Squat concept parapet (+12.0 mm above roadway!)
POST_TOP_Z = 91.5                               # Bold stepped pier capstones (+3.3 mm above coping!)

# Hidden interior PIP hinge parameters (PLA Tough+ safe: knuckle wall = 1.647 mm >= 1.48 mm!)
R_SHAFT = 4.65
R_BAND = 4.92
R_PIN_BASE = 2.40
R_PIN_TIP = 0.55
CONE_H = 2.75
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_CLR = R_SHAFT + RADIAL_CLR                    # 5.15 mm
HINGE_H = 65.5                                  # Top cap <= 66.8 mm -> 1.0 mm BELOW deck seat!
HINGE_KNUCKLES = 7

# Hinge coordinates (100% hidden inside vault — octagonal architectural barrels!)
HX_R, HY_R = +73.2, +12.2                       # Inside front-right orthogonal corner!
HX_L, HY_L = -73.2, +23.8                       # Offset-jog 23.8 mm down Left Wing behind pilaster joint!
RIGHT_SEAM_GAP = 0.26                           # Tight hairline orthogonal mortar-joint seam behind Center Wall!
LEFT_SEAM_GAP = 0.32

# Center storm-sewer sluice culvert arch (clean full stone course below Z=68.2 cornice!)
ARCH_HW = 35.0
ARCH_SPRING_Z = 19.5
ARCH_APEX_Z = 51.5

# Ashlar coursing & cleanly aligned rectangular stone-framed side inspection hatches!
COURSE_H = 6.4
HATCH_W = 18.4
HATCH_Z0 = 16.6
HATCH_Z1 = 35.8                                 # Exact 3 courses tall (19.2 mm)!
HATCH_TOP_CH = 2.4
# Positioned so BOTH folded hatches clear the culvert arch cleanly even at -38 deg view angle!
HATCH_U_RIGHT = 35.5
HATCH_U_LEFT = 52.0


# ==============================================================================
# 1. Chunky Asymmetric-Bevel Dressed Ashlar & Realistic Stone Spalling Builders
# ==============================================================================
def _crisp_stone_y(
    x0: float, x1: float, z0: float, z1: float,
    y_surface: float, proud_mm: float,
    outward_sign: float = -1.0,
    anchor_mm: float = 1.2,
) -> mf.Manifold:
    """
    Cycle 4 Chunky Dressed Ashlar Stone Block (40.5 deg FDM-safe bottom + razor-sharp 0.38 mm
    top/side bevels!): eliminates the soft wide-halo pillow-tile look so grazing light catches
    bold, flat-faced, chunky stone blocks with deep 1.2-1.5 mm mortar shadow grooves!
    """
    dx, dz = x1 - x0, z1 - z0
    if dx <= 0.9 or dz <= 0.9 or proud_mm <= 0.08:
        return mf.Manifold()
    bv_bot = min(proud_mm * 1.15, dz * 0.44)    # Strictly <= 41 deg FDM bottom overhang!
    bv_top = min(0.38, dz * 0.16)               # Razor-sharp crisp top mortar shadow edge!
    bv_x = min(0.40, dx * 0.16)                 # Razor-sharp crisp side mortar joints!
    y_in = y_surface - outward_sign * anchor_mm
    y_out = y_surface + outward_sign * proud_mm
    r_in = np.asarray([[x0, y_in, z0], [x1, y_in, z0], [x1, y_in, z1], [x0, y_in, z1]], dtype=np.float64)
    r_srf = np.asarray([[x0, y_surface, z0], [x1, y_surface, z0], [x1, y_surface, z1], [x0, y_surface, z1]], dtype=np.float64)
    r_out = np.asarray([
        [x0 + bv_x, y_out, z0 + bv_bot],
        [x1 - bv_x, y_out, z0 + bv_bot],
        [x1 - bv_x, y_out, z1 - bv_top],
        [x0 + bv_x, y_out, z1 - bv_top],
    ], dtype=np.float64)
    return loft_rings_manifold([r_in, r_srf, r_out], cap_start=True, cap_end=True)


def _crisp_stone_x(
    y0: float, y1: float, z0: float, z1: float,
    x_surface: float, proud_mm: float,
    outward_sign: float = 1.0,
    anchor_mm: float = 1.2,
) -> mf.Manifold:
    """Chunky dressed ashlar stone block on an X-normal corner return (`<= 41 deg` bottom)."""
    dy, dz = y1 - y0, z1 - z0
    if dy <= 0.9 or dz <= 0.9 or proud_mm <= 0.08:
        return mf.Manifold()
    bv_bot = min(proud_mm * 1.15, dz * 0.44)
    bv_top = min(0.38, dz * 0.16)
    bv_y = min(0.38, dy * 0.16)
    x_in = x_surface - outward_sign * anchor_mm
    x_out = x_surface + outward_sign * proud_mm
    r_in = np.asarray([[x_in, y0, z0], [x_in, y1, z0], [x_in, y1, z1], [x_in, y0, z1]], dtype=np.float64)
    r_srf = np.asarray([[x_surface, y0, z0], [x_surface, y1, z0], [x_surface, y1, z1], [x_surface, y0, z1]], dtype=np.float64)
    r_out = np.asarray([
        [x_out, y0 + bv_y, z0 + bv_bot],
        [x_out, y1 - bv_y, z0 + bv_bot],
        [x_out, y1 - bv_y, z1 - bv_top],
        [x_out, y0 + bv_y, z1 - bv_top],
    ], dtype=np.float64)
    return loft_rings_manifold([r_in, r_srf, r_out], cap_start=True, cap_end=True)


def _build_chunky_ashlar_facade(
    x0: float, x1: float, z0: float, z1: float,
    y_surface: float,
    outward_sign: float = -1.0,
    course_h: float = COURSE_H,
    block_w: float = 12.6,
    relief_min: float = 0.90,
    relief_max: float = 1.72,
    mortar_mm: float = 1.15,
    seed: int = 10,
) -> mf.Manifold:
    """
    Chunky varied hand-dressed running-bond ashlar facade matching the concept art:
    Bold per-block depth variation (`0.90..1.72 mm`), sharp `0.38 mm` top/side mortar bevels,
    `40.5 deg` support-free lower bevels, and organic per-block width rhythm!
    """
    rng = np.random.default_rng(seed)
    blocks: List[mf.Manifold] = []
    z = z0
    row = 0
    while z < z1 - 0.8:
        bh = min(course_h, z1 - z)
        if bh < 2.6:
            break
        offset = (block_w * 0.52) if (row % 2 == 1) else 0.0
        x = x0 - offset
        while x < x1 - 0.8:
            bw = block_w * float(rng.uniform(0.72, 1.32))
            bx0 = max(x0, x + mortar_mm * 0.5)
            bx1 = min(x1, x + bw - mortar_mm * 0.5)
            if bx1 - bx0 >= 3.2:
                # Subtle organic per-block depth + vertical settle variation
                pr = float(rng.uniform(relief_min, relief_max))
                if float(rng.random()) < 0.18:
                    pr = min(relief_max + 0.14, pr + 0.18)
                dz_j = float(rng.uniform(-0.14, 0.14))
                bz0 = max(z0, z + mortar_mm * 0.42 + dz_j)
                bz1 = min(z1, z + bh - mortar_mm * 0.52 + dz_j)
                if bz1 - bz0 >= 2.4:
                    blocks.append(_crisp_stone_y(bx0, bx1, bz0, bz1, y_surface, pr, outward_sign=outward_sign, anchor_mm=1.1))
            x += bw
        z += course_h
        row += 1
    return batch_union(blocks) if blocks else mf.Manifold()


def _sluice_arch_pts_xz(
    half_w: float,
    spring_z: float,
    apex_z: float,
    z_bottom: float = -1.0,
    n_arc: int = 26,
) -> List[Tuple[float, float]]:
    """Broad rounded urban storm-sewer barrel arch in XZ matching concept art."""
    rise = max(half_w * 0.72, apex_z - spring_z)
    pts: List[Tuple[float, float]] = [(-half_w, z_bottom), (+half_w, z_bottom)]
    for i in range(n_arc + 1):
        a = math.pi * (i / float(n_arc))
        x = half_w * math.cos(a)
        s = math.sin(a)
        z = spring_z + rise * (0.88 * s + 0.12 * (s ** 3))
        pts.append((float(x), float(z)))
    return ensure_ccw(pts)


def _rect_hatch_pts_xz(
    half_w: float,
    z0: float,
    z1: float,
    top_ch: float = HATCH_TOP_CH,
) -> List[Tuple[float, float]]:
    """Clean rectangular sewer inspection portal with subtle 45-deg upper corners."""
    c = min(top_ch, half_w * 0.35, (z1 - z0) * 0.25)
    return ensure_ccw([
        (-half_w, z0),
        (+half_w, z0),
        (+half_w, z1 - c),
        (+half_w - c, z1),
        (-half_w + c, z1),
        (-half_w, z1 - c),
    ])


def _stone_spall_chip_wedge(
    center: Tuple[float, float, float],
    inward_dir: Tuple[float, float, float],
    width_mm: float = 4.6,
    height_mm: float = 4.2,
    depth_mm: float = 2.0,
    seed: int = 1,
) -> mf.Manifold:
    """Crisp flat-planed rock-cleavage stone spall cutter (`<= 39 deg` gravity-safe upper brow!)."""
    rng = np.random.default_rng(seed)
    c = np.asarray(center, dtype=np.float64)
    n = np.asarray(inward_dir, dtype=np.float64)
    n /= max(1e-9, float(np.linalg.norm(n)))
    z_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    if abs(float(np.dot(n, z_up))) > 0.9:
        z_up = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    u = np.cross(z_up, n); u /= max(1e-9, float(np.linalg.norm(u)))
    w = np.cross(n, u); w /= max(1e-9, float(np.linalg.norm(w)))
    if w[2] < 0.0:
        w, u = -w, -u

    n_s = 6
    angs = np.sort(np.linspace(0.0, 2.0 * math.pi, n_s, endpoint=False) + rng.uniform(-0.18, 0.18, n_s))
    rads = rng.uniform(0.75, 1.18, n_s)
    hw, hh = width_mm * 0.5, height_mm * 0.5
    z_ap = 0.28 * hh

    def _ring(t_in: float, dn: float) -> np.ndarray:
        pts_2d = [
            ((1.0 - t_in) * hw * float(r) * math.cos(float(a)),
             t_in * z_ap + (1.0 - t_in) * hh * float(r) * math.sin(float(a)))
            for a, r in zip(angs, rads)
        ]
        ccw = ensure_ccw(pts_2d)
        if float(np.dot(np.cross(u, w), n)) < 0.0:
            ccw = list(reversed(ccw))
        return np.asarray([c + pu * u + pw * w + dn * n for pu, pw in ccw], dtype=np.float64)

    return loft_rings_manifold([
        _ring(-0.08, -2.5),
        _ring(0.00, 0.05),
        _ring(0.45, depth_mm * 0.55),
        _ring(0.90, depth_mm),
    ], cap_start=True, cap_end=True)


def _stepped_corner_spall_cluster(
    cx: float, cy: float, cz: float,
    inward_dir: Tuple[float, float, float],
    scale: float = 1.0,
    seed: int = 10,
) -> List[mf.Manifold]:
    """2 overlapping stepped limestone spall facets (authentic weathered stone chip cluster!)."""
    rng = np.random.default_rng(seed)
    return [
        _stone_spall_chip_wedge((cx, cy, cz), inward_dir, 5.2 * scale, 4.6 * scale, 2.2 * scale, seed=seed),
        _stone_spall_chip_wedge(
            (cx + float(rng.uniform(-2.2, 2.2)) * scale, cy, cz + float(rng.uniform(-1.6, 1.8)) * scale),
            inward_dir, 3.6 * scale, 3.4 * scale, 1.6 * scale, seed=seed + 7,
        ),
    ]


def _interior_ashlar_v_cuts_y(
    x0: float, x1: float, z0: float, z1: float,
    y_surface: float,
    course_h: float = 6.6,
    block_w: float = 14.2,
    depth_mm: float = 0.78,
    exclude_rect_xz: Tuple[float, float, float, float] | None = None,
    seed: int = 301,
) -> List[mf.Manifold]:
    """Deep, bold running-bond interior tunnel stone masonry V-grooves (`<= 37 deg` support-free!)."""
    rng = np.random.default_rng(seed)
    cuts: List[mf.Manifold] = []
    # 0.78 mm deep x 1.08 mm half-h -> atan(0.78 / 1.08) = 35.8 deg -> 0.0% overhang + bold Panel 2 shadow depth!
    v_h = ensure_ccw([(y_surface + 0.25, -1.08), (y_surface - depth_mm, 0.0), (y_surface + 0.25, +1.08)])
    v_v_xy = ensure_ccw([(-0.78, y_surface + 0.25), (0.0, y_surface - depth_mm), (+0.78, y_surface + 0.25)])

    zs = list(np.arange(z0, z1 + 0.1, course_h))
    for zc in zs:
        if exclude_rect_xz is not None:
            ex0, ex1, ez0, ez1 = exclude_rect_xz
            if ez0 - 0.5 <= zc <= ez1 + 0.5:
                if ex0 - x0 > 1.5:
                    cuts.append(extrude_yz_profile(v_h, x0, ex0).translate([0.0, 0.0, float(zc)]))
                if x1 - ex1 > 1.5:
                    cuts.append(extrude_yz_profile(v_h, ex1, x1).translate([0.0, 0.0, float(zc)]))
                continue
        cuts.append(extrude_yz_profile(v_h, x0, x1).translate([0.0, 0.0, float(zc)]))

    for r_idx in range(len(zs) - 1):
        za, zb = float(zs[r_idx]), float(zs[r_idx + 1])
        gx = x0 + 5.5 + (block_w * 0.50 if r_idx % 2 == 1 else 0.0)
        while gx < x1 - 4.0:
            skip = False
            if exclude_rect_xz is not None:
                ex0, ex1, ez0, ez1 = exclude_rect_xz
                if (ex0 - 1.2 <= gx <= ex1 + 1.2) and (zb > ez0 - 0.5 and za < ez1 + 0.5):
                    skip = True
            if not skip:
                cuts.append(mf.Manifold.extrude(mf.CrossSection([v_v_xy]), zb - za).translate([gx, 0.0, za]))
            gx += float(block_w * rng.uniform(0.84, 1.18))
    return cuts


def _build_sluice_voussoir_ring(
    half_w: float,
    spring_z: float,
    apex_z: float,
    y_front: float,
    ring_w: float = 7.4,
    proud_mm: float = 3.05,
    n_voussoirs: int = 15,
    seed: int = 101,
) -> mf.Manifold:
    """
    Bold proud radial beveled stone voussoir arch surround (`3.05 mm` proud, keystone `4.20 mm`!)
    with FULL vertical masonry clearance beneath the Z=68.2 bridge cornice + crisp spall chips!
    """
    rng = np.random.default_rng(seed)
    parts: List[mf.Manifold] = []

    zj = 0.0
    step_j = 6.2
    while zj < spring_z - 0.8:
        zh = min(step_j - 0.95, spring_z - zj)
        if zh >= 2.4:
            for side in (-1.0, +1.0):
                p_val = proud_mm * float(rng.uniform(0.82, 1.12))
                xa = side * half_w
                xb = side * (half_w + ring_w * 0.94)
                parts.append(
                    _crisp_stone_y(
                        min(xa, xb), max(xa, xb), zj, zj + zh,
                        y_front, p_val, outward_sign=-1.0, anchor_mm=2.2,
                    )
                )
        zj += step_j

    in_raw = _sluice_arch_pts_xz(half_w, spring_z, apex_z, z_bottom=0.0, n_arc=30)
    out_raw = _sluice_arch_pts_xz(half_w + ring_w, spring_z, apex_z + ring_w * 0.98, z_bottom=0.0, n_arc=30)

    def _arc_chain(pts: List[Tuple[float, float]]) -> np.ndarray:
        hi = [p for p in pts if p[1] >= spring_z - 0.2]
        hi.sort(key=lambda p: math.atan2(p[1] - spring_z, p[0]))
        return np.asarray(hi, dtype=np.float64)

    c_in = _arc_chain(in_raw)
    c_out = _arc_chain(out_raw)

    def _interp_chain(chain: np.ndarray, t: float) -> Tuple[float, float]:
        seg = np.linalg.norm(np.diff(chain, axis=0), axis=1)
        cum = np.concatenate([[0.0], np.cumsum(seg)])
        tot = max(1e-6, float(cum[-1]))
        s = float(np.clip(t, 0.0, 1.0)) * tot
        idx = int(np.searchsorted(cum, s, side="right")) - 1
        idx = max(0, min(len(chain) - 2, idx))
        u = (s - cum[idx]) / max(1e-6, cum[idx + 1] - cum[idx])
        p = chain[idx] * (1.0 - u) + chain[idx + 1] * u
        return (float(p[0]), float(p[1]))

    gap_u = 0.012
    for i in range(n_voussoirs):
        u0 = i / float(n_voussoirs) + gap_u
        u1 = (i + 1) / float(n_voussoirs) - gap_u
        is_key = (i == n_voussoirs // 2)
        p_in0 = _interp_chain(c_in, u0)
        p_in1 = _interp_chain(c_in, u1)
        p_out0 = _interp_chain(c_out, u0)
        p_out1 = _interp_chain(c_out, u1)
        if is_key:
            p_out0 = (p_out0[0] * 1.15, p_out0[1] + 1.7)
            p_out1 = (p_out1[0] * 1.15, p_out1[1] + 1.7)
            pr = proud_mm + 1.15
        else:
            pr = proud_mm * (1.16 if i % 2 == 0 else 0.80) * float(rng.uniform(0.93, 1.07))

        poly = ensure_ccw([p_in0, p_in1, p_out1, p_out0])
        cx = sum(p[0] for p in poly) / 4.0
        cz = sum(p[1] for p in poly) / 4.0
        bv = 0.44
        poly_out: List[Tuple[float, float]] = []
        for px, pz in poly:
            dx, dz = px - cx, pz - cz
            ln = max(1e-5, math.hypot(dx, dz))
            poly_out.append((px - dx / ln * bv, pz - dz / ln * bv))
        r_emb = np.asarray([[px, y_front + 2.2, pz] for px, pz in poly], dtype=np.float64)
        r_srf = np.asarray([[px, y_front, pz] for px, pz in poly], dtype=np.float64)
        r_out = np.asarray([[px, y_front - pr, pz] for px, pz in poly_out], dtype=np.float64)
        parts.append(loft_rings_manifold([r_emb, r_srf, r_out], cap_start=True, cap_end=True))

    ring = batch_union(parts)
    spalls = [
        _stone_spall_chip_wedge((-26.0, y_front - proud_mm, 47.0), (0.0, 1.0, 0.0), 4.8, 3.8, 1.8, seed=seed + 51),
        _stone_spall_chip_wedge((+17.0, y_front - proud_mm, 54.0), (0.0, 1.0, 0.0), 4.4, 3.6, 1.7, seed=seed + 52),
        _stone_spall_chip_wedge((+33.0, y_front - proud_mm, 34.0), (0.0, 1.0, 0.0), 4.2, 3.4, 1.5, seed=seed + 53),
    ]
    return batch_diff(ring, spalls)


def _build_stepped_sluice_pier(cx: float, y_front: float, seed: int = 201) -> mf.Manifold:
    """
    Heavy squat concept-matched weathered ashlar stone buttress pier flanking the culvert arch:
      - Chunky varied dressed ashlar courses (`_crisp_stone_y`) + bold plinth & capstone spalling!
    """
    rng = np.random.default_rng(seed)
    parts: List[mf.Manifold] = []

    pl_w = 19.0
    pl_d = 6.0
    r0 = np.asarray([[cx - pl_w * 0.5, y_front + 2.2, 0.0], [cx + pl_w * 0.5, y_front + 2.2, 0.0],
                     [cx + pl_w * 0.5, y_front - pl_d, 0.0], [cx - pl_w * 0.5, y_front - pl_d, 0.0]], dtype=np.float64)
    r1 = r0.copy(); r1[:, 2] = 9.0
    r2 = np.asarray([[cx - 8.2, y_front + 2.2, 12.6], [cx + 8.2, y_front + 2.2, 12.6],
                     [cx + 8.2, y_front - 4.2, 12.6], [cx - 8.2, y_front - 4.2, 12.6]], dtype=np.float64)
    plinth = loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True)

    spall_cuts: List[mf.Manifold] = []
    if cx > 0:
        spall_cuts.extend(_stepped_corner_spall_cluster(cx + pl_w * 0.42, y_front - pl_d + 0.3, 8.8, (-0.35, 0.90, -0.25), scale=1.18, seed=seed + 1))
        spall_cuts.append(_stone_spall_chip_wedge((cx - 4.2, y_front - pl_d, 4.6), (0.0, 1.0, 0.0), 4.6, 3.8, 1.6, seed=seed + 9))
    else:
        spall_cuts.extend(_stepped_corner_spall_cluster(cx - pl_w * 0.42, y_front - pl_d + 0.3, 6.2, (+0.35, 0.90, -0.20), scale=1.08, seed=seed + 2))
    parts.append(batch_diff(plinth, spall_cuts))

    # Lower shaft core + chunky varied dressed ashlar stones!
    sh_w = 16.0
    sh_d = 4.2
    parts.append(box_xyz(cx - sh_w * 0.5, cx + sh_w * 0.5, y_front - sh_d + 0.6, y_front + 2.2, 11.5, 43.6))
    z = 12.8
    row = 0
    while z < 42.6:
        bh = min(COURSE_H, 43.0 - z)
        if bh < 2.6:
            break
        if row % 2 == 0:
            splits = [(-sh_w * 0.5 + 0.3, +sh_w * 0.5 - 0.3)]
        else:
            mid = float(rng.uniform(-1.8, 1.8))
            splits = [(-sh_w * 0.5 + 0.3, mid - 0.60), (mid + 0.60, +sh_w * 0.5 - 0.3)]
        for xa, xb in splits:
            pr = 0.95 + float(rng.uniform(0.0, 0.68))
            parts.append(_crisp_stone_y(cx + xa, cx + xb, z + 0.40, z + bh - 0.48, y_front - sh_d + 0.6, pr, outward_sign=-1.0, anchor_mm=1.2))
        z += COURSE_H
        row += 1

    # Bold 40-deg sloped stone drip-weathering shoulder (Z = 42.8 .. 50.4 mm)
    wb = np.asarray([[cx - 8.0, y_front + 2.2, 41.2], [cx + 8.0, y_front + 2.2, 41.2],
                     [cx + 8.0, y_front - 4.1, 41.2], [cx - 8.0, y_front - 4.1, 41.2]], dtype=np.float64)
    w0 = np.asarray([[cx - 8.9, y_front + 2.2, 42.8], [cx + 8.9, y_front + 2.2, 42.8],
                     [cx + 8.9, y_front - 5.3, 42.8], [cx - 8.9, y_front - 5.3, 42.8]], dtype=np.float64)
    w1 = w0.copy(); w1[:, 2] = 44.8
    w2 = np.asarray([[cx - 7.8, y_front + 2.2, 50.4], [cx + 7.8, y_front + 2.2, 50.4],
                     [cx + 7.8, y_front - 2.6, 50.4], [cx - 7.8, y_front - 2.6, 50.4]], dtype=np.float64)
    weathering = loft_rings_manifold([wb, w0, w1, w2], cap_start=True, cap_end=True)
    if cx < 0:
        weathering = batch_diff(weathering, _stepped_corner_spall_cluster(cx + 7.6, y_front - 4.8, 44.6, (-0.4, 0.85, -0.3), scale=0.90, seed=seed + 22))
    else:
        weathering = batch_diff(weathering, [_stone_spall_chip_wedge((cx - 7.5, y_front - 4.6, 44.8), (+0.4, 0.85, -0.3), 3.8, 3.4, 1.6, seed=seed + 23)])
    parts.append(weathering)

    # Upper pier neck (Z = 50.0 .. 76.2 mm) + varied dressed ashlar courses
    # Stands slightly prouder (`3.3 mm`) than the `3.0 mm` cornice so cornice terminates cleanly INTO pier!
    parts.append(box_xyz(cx - 7.8, cx + 7.8, y_front - 3.3, y_front + 2.2, 49.6, 76.5))
    for i_n, zn in enumerate((51.0, 57.4, 63.8)):
        parts.append(_crisp_stone_y(cx - 7.6, cx + 7.6, zn, zn + 5.2, y_front - 3.3, 0.85 + 0.22 * (i_n % 2), outward_sign=-1.0, anchor_mm=1.0))

    # Molded pier belt-band wrapping seamlessly around the cornice line (Z = 68.4 .. 76.3 -> ZERO cornice cut across pier!)
    pb_b = np.asarray([[cx - 7.8, y_front + 2.2, 68.4], [cx + 7.8, y_front + 2.2, 68.4],
                       [cx + 7.8, y_front - 3.3, 68.4], [cx - 7.8, y_front - 3.3, 68.4]], dtype=np.float64)
    pb_m1 = np.asarray([[cx - 8.6, y_front + 2.2, 71.8], [cx + 8.6, y_front + 2.2, 71.8],
                        [cx + 8.6, y_front - 4.2, 71.8], [cx - 8.6, y_front - 4.2, 71.8]], dtype=np.float64)
    pb_m2 = pb_m1.copy(); pb_m2[:, 2] = 75.6
    pb_t = np.asarray([[cx - 8.0, y_front + 2.2, 76.4], [cx + 8.0, y_front + 2.2, 76.4],
                       [cx + 8.0, y_front - 3.4, 76.4], [cx - 8.0, y_front - 3.4, 76.4]], dtype=np.float64)
    parts.append(loft_rings_manifold([pb_b, pb_m1, pb_m2, pb_t], cap_start=True, cap_end=True))

    # Squat Parapet Pier Post & Projecting Beveled Capstone (Z = 76.2 .. 91.5 mm)
    post_y1 = Y_INT + 0.30
    parts.append(box_xyz(cx - 8.0, cx + 8.0, y_front - 3.3, post_y1, 75.8, POST_TOP_Z - 3.6))
    for i_p, zn in enumerate((77.0, 82.6)):
        parts.append(_crisp_stone_y(cx - 7.8, cx + 7.8, zn, zn + 4.4, y_front - 3.3, 0.85 + 0.20 * (i_p % 2), outward_sign=-1.0, anchor_mm=1.0))

    c_bot = np.asarray([[cx - 8.0, post_y1, POST_TOP_Z - 4.6], [cx + 8.0, post_y1, POST_TOP_Z - 4.6],
                        [cx + 8.0, y_front - 3.3, POST_TOP_Z - 4.6], [cx - 8.0, y_front - 3.3, POST_TOP_Z - 4.6]], dtype=np.float64)
    c_mid = np.asarray([[cx - 9.7, post_y1 + 0.3, POST_TOP_Z - 2.4], [cx + 9.7, post_y1 + 0.3, POST_TOP_Z - 2.4],
                        [cx + 9.7, y_front - 4.8, POST_TOP_Z - 2.4], [cx - 9.7, y_front - 4.8, POST_TOP_Z - 2.4]], dtype=np.float64)
    c_top = np.asarray([[cx - 9.7, post_y1 + 0.3, POST_TOP_Z - 0.7], [cx + 9.7, post_y1 + 0.3, POST_TOP_Z - 0.7],
                        [cx + 9.7, y_front - 4.8, POST_TOP_Z - 0.7], [cx - 9.7, y_front - 4.8, POST_TOP_Z - 0.7]], dtype=np.float64)
    c_cap = np.asarray([[cx - 8.8, post_y1 - 0.3, POST_TOP_Z], [cx + 8.8, post_y1 - 0.3, POST_TOP_Z],
                        [cx + 8.8, y_front - 4.0, POST_TOP_Z], [cx - 8.8, y_front - 4.0, POST_TOP_Z]], dtype=np.float64)
    cap = loft_rings_manifold([c_bot, c_mid, c_top, c_cap], cap_start=True, cap_end=True)
    if cx > 0:
        cap = batch_diff(cap, _stepped_corner_spall_cluster(cx - 8.6, y_front - 4.2, POST_TOP_Z - 1.2, (+0.4, 0.85, -0.3), scale=0.85, seed=seed + 33))
    else:
        cap = batch_diff(cap, [_stone_spall_chip_wedge((cx + 8.4, y_front - 4.1, POST_TOP_Z - 1.3), (-0.4, 0.85, -0.3), 3.6, 3.0, 1.4, seed=seed + 34)])
    parts.append(cap)

    return batch_union(parts)


def _build_cast_iron_drain_pipe(cx: float, y_front: float, dent_side: int = 0) -> mf.Manifold:
    """
    Cycle 5 Stout Industrial Cast-Iron Drainage Pipe Outlet matching concept art proportions:
      - Thickened stout barrel (`r_pipe = 4.15 mm` -> `8.3 mm` dia!), chunky 8-bolt flange collars
        (`r_fl = 5.75 mm`), heavy 8-bolt wall-entry flange (`r_wall = 6.15 mm`), buttery-smooth
        28-segment x 36-ring 90-deg swept elbow + 40-deg saddle bracket!
      - Strictly exterior (`y <= +2.1 mm` inside `7.4 mm` wall core -> ZERO interior protrusion!)
    """
    r_pipe = 4.15
    r_fl = 5.75
    y_pipe = y_front - 5.10
    z_elbow0 = 26.2
    y_bend_c = y_front + 1.00
    R_bend = y_bend_c - y_pipe  # 6.10 mm
    z_wall_c = z_elbow0 + R_bend  # 32.3 mm
    parts: List[mf.Manifold] = []

    parts.append(mf.Manifold.cylinder(2.20, r_fl + 0.25, r_fl + 0.25, 36).translate([cx, y_pipe, 0.0]))
    parts.append(mf.Manifold.cylinder(0.95, r_fl + 0.25, r_pipe + 0.40, 36).translate([cx, y_pipe, 2.15]))
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        bx = cx + (r_pipe + 1.05) * math.cos(ang)
        by = y_pipe + (r_pipe + 1.05) * math.sin(ang)
        parts.append(support_free_hex_bolt(r_base=0.66, proud_mm=0.45, axis="+Z", anchor_mm=0.80).translate([bx, by, 2.20]))

    parts.append(mf.Manifold.cylinder(z_elbow0 + 0.4, r_pipe, r_pipe, 36).translate([cx, y_pipe, 0.0]))
    parts.append(box_xyz(cx - 2.4, cx + 2.4, y_pipe, y_front + 1.8, 0.0, z_elbow0))

    zm = 22.0
    parts.append(mf.Manifold.cylinder(2.15, r_pipe - 0.1, r_fl, 36).translate([cx, y_pipe, zm - 2.05]))
    parts.append(mf.Manifold.cylinder(2.10, r_fl, r_fl, 36).translate([cx, y_pipe, zm]))
    parts.append(mf.Manifold.cylinder(1.10, r_fl, r_pipe - 0.1, 36).translate([cx, y_pipe, zm + 2.05]))
    for k in range(8):
        ang = math.radians(k * 45.0)
        bx = cx + (r_pipe + 1.00) * math.cos(ang)
        by = y_pipe + (r_pipe + 1.00) * math.sin(ang)
        parts.append(support_free_hex_bolt(r_base=0.62, proud_mm=0.42, axis="+Z", anchor_mm=0.80).translate([bx, by, zm + 2.05]))

    # High-res 28-segment x 36-ring buttery-smooth stout cast-iron 90-deg swept elbow!
    n_seg = 28
    n_ring = 36
    ang_ring = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)
    rings: List[np.ndarray] = []
    for i in range(n_seg + 1):
        th = (math.pi * 0.5) * (i / float(n_seg))
        cy_s = y_bend_c - R_bend * math.cos(th)
        cz_s = z_elbow0 + R_bend * math.sin(th)
        ny_r, nz_r = -math.cos(th), math.sin(th)
        pts = [[cx + r_pipe * math.cos(a), cy_s + r_pipe * math.sin(a) * ny_r, cz_s + r_pipe * math.sin(a) * nz_r] for a in ang_ring]
        rings.append(np.asarray(pts, dtype=np.float64))
    ring_in = rings[-1].copy()
    ring_in[:, 1] = y_front + 2.0
    rings.append(ring_in)
    parts.append(loft_rings_manifold(rings, cap_start=True, cap_end=True))

    saddle_yz = ensure_ccw([
        (y_front + 1.8, z_elbow0 - 4.4),
        (y_pipe + 0.4, z_elbow0 - 4.4),
        (y_pipe + 0.4, z_elbow0 + 1.2),
        (y_front + 0.4, z_wall_c - 0.5),
        (y_front + 1.8, z_wall_c + 2.2),
    ])
    parts.append(extrude_yz_profile(saddle_yz, cx - r_pipe * 0.94, cx + r_pipe * 0.94))

    w_fl_r = 6.15
    parts.append(
        support_free_hex_bolt(r_base=w_fl_r, proud_mm=1.85, axis="-Y", anchor_mm=2.0, sides=32)
        .translate([cx, y_front, z_wall_c])
    )
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        bx = cx + (r_pipe + 1.15) * math.cos(ang)
        bz = z_wall_c + (r_pipe + 1.15) * math.sin(ang)
        parts.append(support_free_hex_bolt(r_base=0.64, proud_mm=0.52, axis="-Y", anchor_mm=0.95).translate([bx, y_front - 1.32, bz]))

    pipe = clamp_z0_flat(batch_union(parts))
    if dent_side > 0:
        dent = _stone_spall_chip_wedge((cx + 3.4, y_pipe - r_fl + 0.5, zm + 1.3), (-0.5, 0.85, -0.2), 3.4, 2.5, 1.15, seed=411)
        pipe = pipe - dent
    elif dent_side < 0:
        dent = _stone_spall_chip_wedge((cx - 3.8, y_front - 1.3, z_wall_c + 4.0), (+0.4, 0.85, -0.3), 3.2, 2.8, 1.1, seed=412)
        pipe = pipe - dent
    return pipe ^ box_xyz(cx - 9.0, cx + 9.0, y_front - 13.0, y_front + 2.1, -0.5, 48.0)


# ==============================================================================
# 2. Custom Print-Flat Removable Shutters (0.0% Overhang, 1 Island!)
# ==============================================================================
def _build_floodgate_grate_shutter() -> Tuple[mf.Manifold, mf.Manifold]:
    """Chunky Removable Print-Flat Barred Forged-Iron Storm Sewer Floodgate Shutter."""
    clr = 0.46
    hw = ARCH_HW - clr
    spr = ARCH_SPRING_Z - clr * 0.5
    apex = ARCH_APEX_Z - clr * 1.15
    depth = 4.2

    outer_poly = _sluice_arch_pts_xz(hw, spr, apex, z_bottom=0.0, n_arc=26)
    inner_poly = _sluice_arch_pts_xz(hw - 3.4, spr, apex - 3.4, z_bottom=4.8, n_arc=24)

    rim_out = mf.Manifold.extrude(mf.CrossSection([outer_poly]), depth)
    rim_in = mf.Manifold.extrude(mf.CrossSection([inner_poly]), depth + 2.0).translate([0.0, 0.0, -1.0])
    rim = rim_out - rim_in

    bars: List[mf.Manifold] = [rim]
    bar_w = 2.85
    bar_d = 4.00

    xs_v = np.linspace(-hw + 6.4, hw - 6.4, 8)
    for xv in xs_v:
        bars.append(box_xyz(float(xv) - bar_w * 0.5, float(xv) + bar_w * 0.5, 0.0, apex, 0.0, bar_d))

    ys_h = [5.4, 13.0, 20.6, 28.2, 35.8, 43.2]
    for yh in ys_h:
        bars.append(box_xyz(-hw, hw, yh - bar_w * 0.5, yh + bar_w * 0.5, 0.0, bar_d))

    clamps: List[mf.Manifold] = []
    for xv in xs_v:
        for yh in ys_h:
            clamps.append(
                chamfered_z_prism(4.10, 4.10, 1.35, ch_xy=0.45, ch_top=0.42)
                .translate([float(xv), yh, bar_d - 0.35])
            )

    clip_arch = mf.Manifold.extrude(mf.CrossSection([outer_poly]), depth + 2.5)
    gate_raw = batch_union(bars + clamps) ^ clip_arch

    tooth_cuts: List[mf.Manifold] = []
    for i in range(len(xs_v) - 1):
        xa = float(xs_v[i]) + bar_w * 0.5 + 0.1
        xb = float(xs_v[i + 1]) - bar_w * 0.5 - 0.1
        if xb - xa > 1.2:
            tooth_cuts.append(box_xyz(xa, xb, -0.5, 3.8, -0.5, depth + 2.5))
    for sx in (-1.0, +1.0):
        kx = sx * (hw - 1.60)
        tooth_cuts.append(box_xyz(kx - 0.44, kx + 0.44, 3.4, 14.5, -0.5, depth + 2.5))

    flat_m = keep_main_island(clamp_z0_flat(batch_diff(gate_raw, tooth_cuts)))
    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, depth, 0.0])
    return flat_centered, upright_m


def _build_cast_iron_inspection_hatch_shutter() -> Tuple[mf.Manifold, mf.Manifold]:
    """Flush-Seated Riveted Cast-Iron Municipal Sewer Inspection Hatch (`ov52 <= 0.25%`, `1 island`)."""
    clr = 0.40
    hw = HATCH_W * 0.5 - clr
    hh = (HATCH_Z1 - HATCH_Z0) - 2.0 * clr
    depth = 6.6

    poly = _rect_hatch_pts_xz(hw, 0.0, hh, top_ch=max(1.2, HATCH_TOP_CH - 0.35))
    base = mf.Manifold.extrude(mf.CrossSection([poly]), depth)

    adds: List[mf.Manifold] = []
    grooves: List[mf.Manifold] = []
    cuts: List[mf.Manifold] = []

    rim_in_poly = _rect_hatch_pts_xz(hw - 2.4, 2.4, hh - 2.4, top_ch=1.0)
    rim = mf.Manifold.extrude(mf.CrossSection([poly]), 0.95).translate([0.0, 0.0, depth - 0.10]) - (
        mf.Manifold.extrude(mf.CrossSection([rim_in_poly]), 1.6).translate([0.0, 0.0, depth - 0.25])
    )
    adds.append(rim)

    for y_sl in (4.8, 9.2, 13.6):
        sl_w = (hw - 2.8) * 1.92
        grooves.append(
            extrude_yz_profile([(-0.44, 0.35), (0.0, -0.58), (0.44, 0.35)], -sl_w * 0.5, sl_w * 0.5)
            .translate([0.0, y_sl - 1.0, depth])
        )
        adds.append(chamfered_z_prism(sl_w, 1.85, 0.88, ch_xy=0.22, ch_top=0.24).translate([0.0, y_sl + 0.15, depth - 0.20]))

    adds.append(chamfered_z_prism(2.5, hh - 4.2, 1.15, ch_xy=0.30, ch_top=0.30).translate([0.0, hh * 0.50, depth - 0.20]))
    adds.append(support_free_hex_bolt(r_base=2.25, proud_mm=0.95, axis="+Z", anchor_mm=0.9, sides=8).translate([0.0, hh * 0.50, depth + 0.85]))

    for bx, by in [(-hw + 1.3, 1.6), (+hw - 1.3, 1.6), (-hw + 1.3, hh * 0.50), (+hw - 1.3, hh * 0.50), (-hw + 2.4, hh - 1.4), (+hw - 2.4, hh - 1.4)]:
        adds.append(support_free_hex_bolt(r_base=0.62, proud_mm=0.40, axis="+Z", anchor_mm=0.8).translate([bx, by, depth + 0.80]))

    for sx in (-1.0, +1.0):
        kx = sx * (hw - 1.25)
        cuts.append(box_xyz(kx - 0.38, kx + 0.38, 2.8, hh - 4.6, -0.5, depth + 2.5))
    cuts.append(box_xyz(-2.6, +2.6, -0.6, 1.5, depth - 0.75, depth + 2.5))

    clip_m = mf.Manifold.extrude(mf.CrossSection([poly]), depth + 3.0).translate([0.0, 0.0, -0.5])
    body_g = batch_diff(base, grooves)
    flat_m = batch_union([body_g, batch_union(adds) ^ clip_m])
    flat_m = keep_main_island(clamp_z0_flat(batch_diff(flat_m, cuts)))

    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, depth, 0.0])
    return flat_centered, upright_m


# ==============================================================================
# 3. Wall Panel Builders (Center Sluice Facade + Left & Right Abutment Wings)
# ==============================================================================
def _build_center_sluice_wall(seed: int = 4001) -> mf.Manifold:
    """Build Center Sewer Sluice Facade with chunky varied dressed ashlar & full arch-cornice clearance."""
    parts: List[mf.Manifold] = []

    parts.append(box_xyz(-W_HALF, +W_HALF, Y_EXT, Y_INT, 0.0, PARAPET_TOP_Z - 2.2))

    # Stepped base plinth wrapping front (-Y) AND outer end corners (±X)
    pl_x = W_HALF + 1.85
    pl_bot = np.asarray([[-pl_x, Y_INT, 0.0], [+pl_x, Y_INT, 0.0], [+pl_x, Y_EXT - 2.1, 0.0], [-pl_x, Y_EXT - 2.1, 0.0]], dtype=np.float64)
    pl_mid = pl_bot.copy(); pl_mid[:, 2] = 7.4
    pl_top = np.asarray([[-W_HALF, Y_INT, 10.2], [+W_HALF, Y_INT, 10.2], [+W_HALF, Y_EXT, 10.2], [-W_HALF, Y_EXT, 10.2]], dtype=np.float64)
    parts.append(loft_rings_manifold([pl_bot, pl_mid, pl_top], cap_start=True, cap_end=True))

    # Interior tunnel base water-line plinth step
    ip_b = np.asarray([[-W_HALF + 18.0, Y_INT - 0.5, 0.0], [W_HALF - 18.0, Y_INT - 0.5, 0.0],
                       [W_HALF - 18.0, Y_INT + 0.55, 0.0], [-W_HALF + 18.0, Y_INT + 0.55, 0.0]], dtype=np.float64)
    ip_m = ip_b.copy(); ip_m[:, 2] = 6.8
    ip_t = np.asarray([[-W_HALF + 18.0, Y_INT - 0.5, 8.2], [W_HALF - 18.0, Y_INT - 0.5, 8.2],
                       [W_HALF - 18.0, Y_INT, 8.2], [-W_HALF + 18.0, Y_INT, 8.2]], dtype=np.float64)
    parts.append(loft_rings_manifold([ip_b, ip_m, ip_t], cap_start=True, cap_end=True))

    # Chunky varied dressed running-bond ashlar across front facade (`Z = 10.2 .. 68.2` & parapet `76.4 .. 85.4`)!
    ashlar_lo = _build_chunky_ashlar_facade(
        -W_HALF + 0.3, +W_HALF - 0.3, 10.2, 68.2, Y_EXT,
        outward_sign=-1.0, course_h=COURSE_H, block_w=12.6,
        relief_min=0.92, relief_max=1.70, mortar_mm=1.18, seed=seed + 10,
    )
    arch_clear = extrude_xz_profile(
        _sluice_arch_pts_xz(ARCH_HW + 6.9, ARCH_SPRING_Z, ARCH_APEX_Z + 7.1, z_bottom=-1.0, n_arc=26),
        Y_EXT - 5.0, Y_INT + 3.0,
    )
    parts.append(ashlar_lo - arch_clear)

    ashlar_par = _build_chunky_ashlar_facade(
        -W_HALF + 0.3, +W_HALF - 0.3, 76.2, PARAPET_TOP_Z - 2.6, Y_EXT,
        outward_sign=-1.0, course_h=4.7, block_w=12.4,
        relief_min=0.82, relief_max=1.35, mortar_mm=1.15, seed=seed + 14,
    )
    parts.append(ashlar_par)

    # Matching chunky side-return ashlar quoins on outer ±X ends (`y = 0.0..7.2`)!
    z_q = 10.2
    q_row = 0
    while z_q < 68.0:
        qh = min(COURSE_H, 68.4 - z_q)
        if qh >= 2.6:
            for sx in (-1.0, +1.0):
                pr_q = 1.52 if q_row % 2 == 0 else 1.08
                parts.append(_crisp_stone_x(0.3, Y_INT - 0.3, z_q + 0.42, z_q + qh - 0.50, sx * W_HALF, proud_mm=pr_q, outward_sign=sx, anchor_mm=1.4))
        z_q += COURSE_H
        q_row += 1

    # Interior parapet ashlar (strictly `y <= Y_INT + 0.45`)
    ashlar_par_in = _build_chunky_ashlar_facade(
        -W_HALF + 1.0, +W_HALF - 1.0, 76.4, PARAPET_TOP_Z - 2.6, Y_INT,
        outward_sign=+1.0, course_h=4.8, block_w=12.6,
        relief_min=0.38, relief_max=0.45, mortar_mm=1.15, seed=seed + 12,
    )
    parts.append(ashlar_par_in)

    # Bold Front & Side-Wrap Roadway Bridge Cornice (`Z = 68.2 .. 76.3`, 3.0 mm projection — terminates cleanly into proud piers!)
    sc_x = W_HALF + 2.55
    sc_b = np.asarray([[-W_HALF, Y_INT, 68.2], [+W_HALF, Y_INT, 68.2], [+W_HALF, Y_EXT, 68.2], [-W_HALF, Y_EXT, 68.2]], dtype=np.float64)
    sc_m0 = np.asarray([[-W_HALF - 1.1, Y_INT, 70.0], [+W_HALF + 1.1, Y_INT, 70.0], [+W_HALF + 1.1, Y_EXT - 1.4, 70.0], [-W_HALF - 1.1, Y_EXT - 1.4, 70.0]], dtype=np.float64)
    sc_m1 = np.asarray([[-sc_x, Y_INT, 72.1], [+sc_x, Y_INT, 72.1], [+sc_x, Y_EXT - 3.0, 72.1], [-sc_x, Y_EXT - 3.0, 72.1]], dtype=np.float64)
    sc_m2 = sc_m1.copy(); sc_m2[:, 2] = 75.5
    sc_t = np.asarray([[-W_HALF - 1.5, Y_INT, 76.3], [+W_HALF + 1.5, Y_INT, 76.3], [+W_HALF + 1.5, Y_EXT - 1.9, 76.3], [-W_HALF - 1.5, Y_EXT - 1.9, 76.3]], dtype=np.float64)
    parts.append(loft_rings_manifold([sc_b, sc_m0, sc_m1, sc_m2, sc_t], cap_start=True, cap_end=True))

    # Straight Stepped Front Parapet Coping Slabs (`2.4 mm` proud, 40-deg under-bevel!)
    cp_b = np.asarray([[-W_HALF, Y_INT, PARAPET_TOP_Z - 4.2], [+W_HALF, Y_INT, PARAPET_TOP_Z - 4.2], [+W_HALF, Y_EXT, PARAPET_TOP_Z - 4.2], [-W_HALF, Y_EXT, PARAPET_TOP_Z - 4.2]], dtype=np.float64)
    cp_m1 = np.asarray([[-W_HALF - 1.2, Y_INT + 0.45, PARAPET_TOP_Z - 1.8], [+W_HALF + 1.2, Y_INT + 0.45, PARAPET_TOP_Z - 1.8], [+W_HALF + 1.2, Y_EXT - 2.4, PARAPET_TOP_Z - 1.8], [-W_HALF - 1.2, Y_EXT - 2.4, PARAPET_TOP_Z - 1.8]], dtype=np.float64)
    cp_m2 = cp_m1.copy(); cp_m2[:, 2] = PARAPET_TOP_Z - 0.5
    cp_t = np.asarray([[-W_HALF - 0.4, Y_INT, PARAPET_TOP_Z], [+W_HALF + 0.4, Y_INT, PARAPET_TOP_Z], [+W_HALF + 0.4, Y_EXT - 1.6, PARAPET_TOP_Z], [-W_HALF - 0.4, Y_EXT - 1.6, PARAPET_TOP_Z]], dtype=np.float64)
    parts.append(loft_rings_manifold([cp_b, cp_m1, cp_m2, cp_t], cap_start=True, cap_end=True))

    # Unbroken Monolithic End Corner Parapet Posts at X = ±78.0 mm (continuous cornice band!)
    for sx in (-1.0, +1.0):
        px0 = -W_HALF if sx < 0 else (W_HALF - 12.0)
        px1 = (-W_HALF + 12.0) if sx < 0 else W_HALF
        ep_b = np.asarray([[px0, Y_INT, 75.8], [px1, Y_INT, 75.8], [px1, Y_EXT - 2.2, 75.8], [px0, Y_EXT - 2.2, 75.8]], dtype=np.float64)
        ep_m = np.asarray([[px0, Y_INT + 0.35, POST_TOP_Z - 4.4], [px1, Y_INT + 0.35, POST_TOP_Z - 4.4], [px1, Y_EXT - 2.2, POST_TOP_Z - 4.4], [px0, Y_EXT - 2.2, POST_TOP_Z - 4.4]], dtype=np.float64)
        ep_c1 = np.asarray([[px0 - 1.4, Y_INT + 0.45, POST_TOP_Z - 2.2], [px1 + 1.4, Y_INT + 0.45, POST_TOP_Z - 2.2], [px1 + 1.4, Y_EXT - 3.6, POST_TOP_Z - 2.2], [px0 - 1.4, Y_EXT - 3.6, POST_TOP_Z - 2.2]], dtype=np.float64)
        ep_c2 = ep_c1.copy(); ep_c2[:, 2] = POST_TOP_Z - 0.6
        ep_t = np.asarray([[px0 - 0.5, Y_INT - 0.1, POST_TOP_Z], [px1 + 0.5, Y_INT - 0.1, POST_TOP_Z], [px1 + 0.5, Y_EXT - 2.7, POST_TOP_Z], [px0 - 0.5, Y_EXT - 2.7, POST_TOP_Z]], dtype=np.float64)
        parts.append(loft_rings_manifold([ep_b, ep_m, ep_c1, ep_c2, ep_t], cap_start=True, cap_end=True))

    # Prouder Radial Stone Voussoir Arch Surround + Keystone (3.05 mm proud, 7.6 mm below cornice!)
    parts.append(_build_sluice_voussoir_ring(ARCH_HW, ARCH_SPRING_Z, ARCH_APEX_Z, Y_EXT, ring_w=7.4, proud_mm=3.05, n_voussoirs=15, seed=seed + 20))

    # Twin Heavy Stepped Ashlar Buttress Piers (cx = ±51.0 mm)
    parts.append(_build_stepped_sluice_pier(-51.0, Y_EXT, seed=seed + 31))
    parts.append(_build_stepped_sluice_pier(+51.0, Y_EXT, seed=seed + 32))

    # Twin Stout Industrial Flanged Cast-Iron Drainage Pipes (cx = ±70.2 mm — strictly exterior!)
    parts.append(_build_cast_iron_drain_pipe(-70.2, Y_EXT, dent_side=-1))
    parts.append(_build_cast_iron_drain_pipe(+70.2, Y_EXT, dent_side=+1))

    wall_raw = batch_union(parts)

    # Carve Culvert Arch + Deep Running-Bond Interior Masonry + Dressed Cornice/Coping Joints
    # + Crisp Flat-Planed Chisel-Cut Spalls on Upper Cornice & Parapet Coping (ZERO muddy BattleForge blur!)
    cuts: List[mf.Manifold] = [
        extrude_xz_profile(
            _sluice_arch_pts_xz(ARCH_HW, ARCH_SPRING_Z, ARCH_APEX_Z, z_bottom=-2.0, n_arc=26),
            Y_EXT - 8.0, Y_INT + 4.0,
        ),
    ]
    cuts.extend(_interior_ashlar_v_cuts_y(-W_HALF + 8.0, +W_HALF - 8.0, 9.0, 62.0, Y_INT, course_h=6.6, block_w=14.2, depth_mm=0.78, seed=seed + 40))

    cp_v = [(-0.38, 0.28), (0.0, -0.52), (0.38, 0.28)]
    for cx_j in (-66.0, -34.0, -18.0, 0.0, +18.0, +34.0, +66.0):
        cuts.append(extrude_xz_profile(cp_v, Y_EXT - 3.6, Y_INT + 1.0).translate([cx_j, 0.0, PARAPET_TOP_Z]))
    corn_v = ensure_ccw([(-0.40, Y_EXT - 3.30), (0.0, Y_EXT - 2.55), (+0.40, Y_EXT - 3.30)])
    for cx_j in (-66.0, -32.0, -16.0, 0.0, +16.0, +32.0, +66.0):
        cuts.append(mf.Manifold.extrude(mf.CrossSection([corn_v]), 4.2).translate([cx_j, 0.0, 71.8]))

    # Razor-crisp faceted chisel-cut stone chips along upper cornice & parapet coping (replaces muddy C4 erosion!)
    cuts.extend(_stepped_corner_spall_cluster(-22.0, Y_EXT - 2.2, PARAPET_TOP_Z - 1.1, (0.0, 0.90, -0.40), scale=0.95, seed=seed + 71))
    cuts.append(_stone_spall_chip_wedge((+14.5, Y_EXT - 2.9, 73.6), (0.0, 1.0, 0.0), 5.0, 3.4, 1.65, seed=seed + 72))
    cuts.append(_stone_spall_chip_wedge((-9.0, Y_EXT - 2.9, 72.4), (0.0, 0.95, +0.25), 4.2, 3.0, 1.45, seed=seed + 73))
    cuts.append(_stone_spall_chip_wedge((+26.0, Y_EXT - 1.8, 81.2), (0.0, 1.0, 0.0), 4.8, 3.6, 1.55, seed=seed + 74))

    return clamp_z0_flat(batch_diff(wall_raw, cuts))


def _build_local_abutment_wing(
    u_start: float,
    hatch_u: float,
    seed: int = 4101,
) -> mf.Manifold:
    """Build one flanking bridge abutment wall with chunky varied ashlar & flush dressed hatch frame."""
    parts: List[mf.Manifold] = []

    parts.append(box_xyz(u_start, WING_LEN, Y_EXT, Y_INT, 0.0, EXPECTED_BALCONY_Z))

    # Stepped exterior base plinth
    pl_b = np.asarray([[u_start, Y_INT, 0.0], [WING_LEN, Y_INT, 0.0], [WING_LEN, Y_EXT - 1.85, 0.0], [u_start, Y_EXT - 1.85, 0.0]], dtype=np.float64)
    pl_m = pl_b.copy(); pl_m[:, 2] = 7.4
    pl_t = np.asarray([[u_start, Y_INT, 10.2], [WING_LEN, Y_INT, 10.2], [WING_LEN, Y_EXT, 10.2], [u_start, Y_EXT, 10.2]], dtype=np.float64)
    parts.append(loft_rings_manifold([pl_b, pl_m, pl_t], cap_start=True, cap_end=True))

    # Interior tunnel base water-line plinth step
    u_pl_in0 = max(u_start + 1.0, 29.5)
    ip_b = np.asarray([[u_pl_in0, Y_INT - 0.5, 0.0], [WING_LEN - 0.5, Y_INT - 0.5, 0.0],
                       [WING_LEN - 0.5, Y_INT + 0.55, 0.0], [u_pl_in0, Y_INT + 0.55, 0.0]], dtype=np.float64)
    ip_m = ip_b.copy(); ip_m[:, 2] = 6.8
    ip_t = np.asarray([[u_pl_in0, Y_INT - 0.5, 8.2], [WING_LEN - 0.5, Y_INT - 0.5, 8.2],
                       [WING_LEN - 0.5, Y_INT, 8.2], [u_pl_in0, Y_INT, 8.2]], dtype=np.float64)
    parts.append(loft_rings_manifold([ip_b, ip_m, ip_t], cap_start=True, cap_end=True))

    # Chunky varied dressed running-bond ashlar split cleanly at `u = HY_L = 23.8`!
    u_split = HY_L
    if u_split - 0.5 - u_start >= 6.0:
        ash_a = _build_chunky_ashlar_facade(
            u_start + 0.2, u_split - 0.45, 10.2, 68.2, Y_EXT,
            outward_sign=-1.0, course_h=COURSE_H, block_w=12.4,
            relief_min=0.92, relief_max=1.68, mortar_mm=1.18, seed=seed + 5,
        )
        parts.append(ash_a)

    ash_b = _build_chunky_ashlar_facade(
        u_split + 0.45, WING_LEN - 0.3, 10.2, 68.2, Y_EXT,
        outward_sign=-1.0, course_h=COURSE_H, block_w=12.4,
        relief_min=0.92, relief_max=1.72, mortar_mm=1.18, seed=seed + 15,
    )

    # Clear ashlar strictly on rectangular dressed stone surround boundary
    hx0, hx1 = hatch_u - HATCH_W * 0.5, hatch_u + HATCH_W * 0.5
    sur_x0, sur_x1 = hx0 - 3.0, hx1 + 3.0
    sur_z0, sur_z1 = HATCH_Z0 - 3.2, HATCH_Z1 + 3.6
    ash_b = ash_b - box_xyz(sur_x0 - 0.3, sur_x1 + 0.3, Y_EXT - 5.0, Y_INT + 3.0, sur_z0 - 0.2, sur_z1 + 0.2)
    parts.append(ash_b)

    # Flush dressed stone rectangular hatch surround
    parts.append(_crisp_stone_y(sur_x0, sur_x1, sur_z0, HATCH_Z0, Y_EXT, 1.55, outward_sign=-1.0, anchor_mm=1.6))
    parts.append(_crisp_stone_y(sur_x0, sur_x1, HATCH_Z1, sur_z1, Y_EXT, 1.60, outward_sign=-1.0, anchor_mm=1.6))
    parts.append(_crisp_stone_y(sur_x0, hx0, HATCH_Z0 + 0.35, HATCH_Z1 - 0.35, Y_EXT, 1.45, outward_sign=-1.0, anchor_mm=1.6))
    parts.append(_crisp_stone_y(hx1, sur_x1, HATCH_Z0 + 0.35, HATCH_Z1 - 0.35, Y_EXT, 1.45, outward_sign=-1.0, anchor_mm=1.6))

    # Rear end stepped corner quoin pilaster
    z_q = 10.2
    q_row = 0
    while z_q < 68.2:
        qh = min(COURSE_H, 68.4 - z_q)
        if qh >= 2.6:
            qw = 10.8 if q_row % 2 == 0 else 7.8
            parts.append(_crisp_stone_y(WING_LEN - qw, WING_LEN, z_q + 0.40, z_q + qh - 0.48, Y_EXT, 1.55 + (0.15 if q_row % 2 == 0 else 0.0), outward_sign=-1.0, anchor_mm=1.4))
        z_q += COURSE_H
        q_row += 1

    # Bold Upper Horizontal Belt Cornice matching Center Wall (`Z = 68.2 .. 76.2 mm`, `2.55 mm` projection!)
    sc_b = np.asarray([[u_start, Y_INT, 68.2], [WING_LEN, Y_INT, 68.2], [WING_LEN, Y_EXT, 68.2], [u_start, Y_EXT, 68.2]], dtype=np.float64)
    sc_m0 = np.asarray([[u_start, Y_INT, 70.0], [WING_LEN, Y_INT, 70.0], [WING_LEN, Y_EXT - 1.2, 70.0], [u_start, Y_EXT - 1.2, 70.0]], dtype=np.float64)
    sc_m1 = np.asarray([[u_start, Y_INT, 72.1], [WING_LEN, Y_INT, 72.1], [WING_LEN, Y_EXT - 2.55, 72.1], [u_start, Y_EXT - 2.55, 72.1]], dtype=np.float64)
    sc_m2 = sc_m1.copy(); sc_m2[:, 2] = 75.5
    sc_t = np.asarray([[u_start, Y_INT, 76.2], [WING_LEN, Y_INT, 76.2], [WING_LEN, Y_EXT - 1.5, 76.2], [u_start, Y_EXT - 1.5, 76.2]], dtype=np.float64)
    parts.append(loft_rings_manifold([sc_b, sc_m0, sc_m1, sc_m2, sc_t], cap_start=True, cap_end=True))

    wall_raw = batch_union(parts)

    cuts: List[mf.Manifold] = [
        extrude_xz_profile(
            _rect_hatch_pts_xz(HATCH_W * 0.5, HATCH_Z0, HATCH_Z1),
            Y_EXT - 6.0, Y_INT + 4.0,
        ).translate([hatch_u, 0.0, 0.0]),
    ]
    v_h_fr = ensure_ccw([(Y_INT + 0.25, -0.75), (Y_INT - 0.50, 0.0), (Y_INT + 0.25, +0.75)])
    v_v_fr = ensure_ccw([(-0.60, Y_INT + 0.25), (0.0, Y_INT - 0.50), (+0.60, Y_INT + 0.25)])
    ic_x0, ic_x1 = hx0 - 2.2, hx1 + 2.2
    ic_z0, ic_z1 = HATCH_Z0 - 2.2, HATCH_Z1 + 2.4
    cuts.append(extrude_yz_profile(v_h_fr, ic_x0, ic_x1).translate([0.0, 0.0, ic_z0]))
    cuts.append(extrude_yz_profile(v_h_fr, ic_x0, ic_x1).translate([0.0, 0.0, ic_z1]))
    cuts.append(mf.Manifold.extrude(mf.CrossSection([v_v_fr]), ic_z1 - ic_z0).translate([ic_x0, 0.0, ic_z0]))
    cuts.append(mf.Manifold.extrude(mf.CrossSection([v_v_fr]), ic_z1 - ic_z0).translate([ic_x1, 0.0, ic_z0]))

    cuts.extend(
        _interior_ashlar_v_cuts_y(
            max(u_start + 3.0, 18.0), WING_LEN - 2.0, 9.0, 62.0, Y_INT,
            course_h=6.6, block_w=13.8, depth_mm=0.78,
            exclude_rect_xz=(ic_x0, ic_x1, ic_z0, ic_z1),
            seed=seed + 40,
        )
    )
    # Recessed architectural blind-arch tunnel panel in rear interior bay (u = 66..85, Z = 16..50, 40-deg sloped top -> 0% ov!)
    n_u0, n_u1 = 68.0, 84.0
    n_z0, n_z1 = 16.0, 48.0
    n_d = 1.15
    n_sf = n_d * 1.20
    n_r_out = np.asarray([[n_u0, Y_INT + 0.6, n_z0], [n_u1, Y_INT + 0.6, n_z0], [n_u1, Y_INT + 0.6, n_z1 - 4.0],
                          [n_u1 - 4.0, Y_INT + 0.6, n_z1], [n_u0 + 4.0, Y_INT + 0.6, n_z1], [n_u0, Y_INT + 0.6, n_z1 - 4.0]], dtype=np.float64)
    n_r_in = np.asarray([[n_u0 + 1.0, Y_INT - n_d, n_z0 + 1.0], [n_u1 - 1.0, Y_INT - n_d, n_z0 + 1.0], [n_u1 - 1.0, Y_INT - n_d, n_z1 - 4.0 - n_sf],
                         [n_u1 - 4.5, Y_INT - n_d, n_z1 - n_sf], [n_u0 + 4.5, Y_INT - n_d, n_z1 - n_sf], [n_u0 + 1.0, Y_INT - n_d, n_z1 - 4.0 - n_sf]], dtype=np.float64)
    cuts.append(loft_rings_manifold([n_r_in, n_r_out], cap_start=True, cap_end=True))

    v_end = ensure_ccw([(WING_LEN + 0.25, -0.75), (WING_LEN - 0.55, 0.0), (WING_LEN + 0.25, +0.75)])
    for ze in np.arange(10.2, 68.0, COURSE_H):
        cuts.append(extrude_xz_profile(v_end, Y_EXT - 0.5, Y_INT + 0.5).translate([0.0, 0.0, float(ze)]))

    # Shallow dressed cornice block joints symmetrically aligned to fold seam (`u=7.57`, `u=23.8`) & spacing!
    corn_v = ensure_ccw([(-0.40, Y_EXT - 2.85), (0.0, Y_EXT - 2.10), (+0.40, Y_EXT - 2.85)])
    for cu in (23.8, 40.0, 56.0, 72.0, 86.0):
        if cu > u_start + 1.0 and cu < WING_LEN - 3.0:
            cuts.append(mf.Manifold.extrude(mf.CrossSection([corn_v]), 4.2).translate([float(cu), 0.0, 71.8]))

    return clamp_z0_flat(batch_diff(wall_raw, cuts))


# ==============================================================================
# 4. Drop-Lock v2 Weathered Cobblestone Deck + Coffered Underside + Rear Parapet
# ==============================================================================
def _build_cobblestone_bridge_deck(seed: int = 4201) -> mf.Manifold:
    """
    Cycle 4 Upgraded Drop-Lock v2 Cobblestone Roadway Deck (`Z = 67.80 -> 76.20 mm`):
      - Deeper crisp `1.20 mm` square-walled cast-iron storm drain grates (central square grill +
        dual flanking slatted drain trenches -> bold dark shadow read while keeping `>= 73 mm` base!)
      - Cracked weathered cobblestone paver edges along curbs & flanks!
      - Architectural `40-deg` coffered stone vault ceiling ribs carved into the `Z=0` underside
        (visible in Panel 2!) while preserving `> 68%` dead-flat PEI contact & upright `28 mm` Shield!
      - Chunky varied dressed ashlar rear stone parapet + stepped BattleForge corner spalling on
        both rear pier capstones!
      - Exact `par_y0 - y_front = 76.90 mm > 76.20 mm` so the deck hooks neatly OVER the folded
        side wings in Panel 4 with `0.000 mm^3` clash!
    """
    x_lim = X_INT - 0.55       # 76.05 mm
    y_front = Y_INT + 0.90     # 8.30 mm
    y_rear = WING_LEN - 0.20   # 92.00 mm
    par_y0 = y_rear - 6.80     # 85.20 mm -> `par_y0 - y_front = 76.90 > 76.20 mm` for stowed travel lock!
    t = DECK_THICK             # 8.40 mm
    ch = 1.2

    deck_poly = ensure_ccw([
        (-x_lim + ch, y_front),
        (+x_lim - ch, y_front),
        (+x_lim, y_front + ch),
        (+x_lim, y_rear - ch),
        (+x_lim - ch, y_rear),
        (-x_lim + ch, y_rear),
        (-x_lim, y_rear - ch),
        (-x_lim, y_front + ch),
    ])
    cs_deck = mf.CrossSection([deck_poly])
    slab = batch_union([
        mf.Manifold.extrude(cs_deck, t - 0.50),
        mf.Manifold.extrude(cs_deck.offset(-0.50), 0.55).translate([0.0, 0.0, t - 0.55]),
    ])

    cuts: List[mf.Manifold] = []
    vp = [(-0.40, 0.22), (0.0, -0.92), (0.40, 0.22)]
    curb_v = [(-0.48, 0.24), (0.0, -1.02), (0.48, 0.24)]
    y_road_lo = y_front + 3.2
    y_road_hi = par_y0 - 3.2

    cuts.append(extrude_yz_profile(curb_v, -x_lim - 1.0, x_lim + 1.0).translate([0.0, y_road_lo, t]))
    cuts.append(extrude_yz_profile(curb_v, -x_lim - 1.0, x_lim + 1.0).translate([0.0, y_road_hi, t]))

    y_rows = list(np.arange(y_road_lo + 7.2, y_road_hi - 3.6, 7.2))
    for gy in y_rows:
        cuts.append(extrude_yz_profile(vp, -x_lim - 1.0, x_lim + 1.0).translate([0.0, float(gy), t]))

    all_y = [y_road_lo] + y_rows + [y_road_hi]
    rng = np.random.default_rng(seed)
    for r_idx in range(len(all_y) - 1):
        ya, yb = float(all_y[r_idx]), float(all_y[r_idx + 1])
        gx = -x_lim + 5.5 + (6.2 if r_idx % 2 == 1 else 0.0)
        while gx < x_lim - 4.5:
            cuts.append(extrude_xz_profile(vp, ya - 0.2, yb + 0.2).translate([gx, 0.0, t]))
            gx += float(rng.uniform(11.0, 14.2))

    for gx in np.arange(-x_lim + 10.0, x_lim - 5.0, 13.0):
        cuts.append(extrude_xz_profile(vp, y_front - 0.5, y_road_lo + 0.2).translate([float(gx), 0.0, t]))
        cuts.append(extrude_xz_profile(vp, y_road_hi - 0.2, par_y0 + 0.5).translate([float(gx), 0.0, t]))

    # Subtle outer-curb paver edge chips (removed long camera-collinear diagonal cracks that read as a vertical spike in Panel 2!)
    cuts.append(_stone_spall_chip_wedge((-x_lim, 36.0, t - 0.3), (+0.85, 0.0, -0.50), 4.6, 3.0, 1.5, seed=seed + 91))
    cuts.append(_stone_spall_chip_wedge((+x_lim, 56.0, t - 0.3), (-0.85, 0.0, -0.50), 4.6, 3.0, 1.5, seed=seed + 92))
    cuts.append(_stone_spall_chip_wedge((-58.0, y_road_lo, t), (0.0, +0.3, -0.95), 4.2, 3.4, 0.95, seed=seed + 93))
    cuts.append(_stone_spall_chip_wedge((+61.0, y_road_hi, t), (0.0, -0.3, -0.95), 4.0, 3.2, 0.95, seed=seed + 94))

    # Deeper, crisper square-walled recessed cast-iron roadway storm drain grates (1.20 mm deep slots!)
    def _add_deep_slotted_grate(cx: float, cy: float, wx: float, wy: float, n_slots: int, cross_bar: bool = False) -> None:
        tr_d = 1.20
        cuts.append(box_xyz(cx - wx * 0.5, cx + wx * 0.5, cy - wy * 0.5 - 0.45, cy - wy * 0.5 + 0.45, t - tr_d, t + 0.6))
        cuts.append(box_xyz(cx - wx * 0.5, cx + wx * 0.5, cy + wy * 0.5 - 0.45, cy + wy * 0.5 + 0.45, t - tr_d, t + 0.6))
        cuts.append(box_xyz(cx - wx * 0.5 - 0.45, cx - wx * 0.5 + 0.45, cy - wy * 0.5, cy + wy * 0.5, t - tr_d, t + 0.6))
        cuts.append(box_xyz(cx + wx * 0.5 - 0.45, cx + wx * 0.5 + 0.45, cy - wy * 0.5, cy + wy * 0.5, t - tr_d, t + 0.6))
        for sx in np.linspace(cx - wx * 0.36, cx + wx * 0.36, n_slots):
            cuts.append(box_xyz(float(sx) - 0.58, float(sx) + 0.58, cy - wy * 0.36, cy + wy * 0.36, t - tr_d, t + 0.6))
        if cross_bar:
            cuts.append(box_xyz(cx - wx * 0.38, cx + wx * 0.38, cy - 0.52, cy + 0.52, t - tr_d * 0.90, t + 0.6))

    _add_deep_slotted_grate(0.0, 29.0, 18.6, 15.0, 6, cross_bar=True)
    _add_deep_slotted_grate(-43.0, 69.0, 17.6, 9.0, 6, cross_bar=False)
    _add_deep_slotted_grate(+43.0, 69.0, 17.6, 9.0, 6, cross_bar=False)

    slab_paved = batch_diff(slab, cuts)

    # Clean Stepped Rear Stone Parapet Wall with chunky dressed ashlar & BattleForge pier spalling!
    par_y1 = y_rear
    par_z1 = PARAPET_TOP_Z - DECK_SEAT_Z         # 20.40 mm
    post_z1 = POST_TOP_Z - DECK_SEAT_Z           # 23.70 mm
    par_parts: List[mf.Manifold] = [
        box_xyz(-x_lim + 1.2, +x_lim - 1.2, par_y0, par_y1, t - 1.0, par_z1 - 2.0),
        _build_chunky_ashlar_facade(
            -x_lim + 1.4, +x_lim - 1.4, t + 0.3, par_z1 - 2.4, par_y0,
            outward_sign=-1.0, course_h=4.9, block_w=12.4, relief_min=0.72, relief_max=1.22, mortar_mm=1.18, seed=seed + 30,
        ),
        _build_chunky_ashlar_facade(
            -x_lim + 1.4, +x_lim - 1.4, t + 0.3, par_z1 - 2.4, par_y1,
            outward_sign=+1.0, course_h=4.9, block_w=12.4, relief_min=0.65, relief_max=1.08, mortar_mm=1.18, seed=seed + 35,
        ),
    ]

    # Deeper 40-deg beveled stone coping along rear parapet (subtle roadway lip + bold rear overhang so stowed cap clears 76.2!)
    rc_b = np.asarray([[-x_lim + 1.2, par_y0, par_z1 - 3.6], [x_lim - 1.2, par_y0, par_z1 - 3.6],
                       [x_lim - 1.2, par_y1, par_z1 - 3.6], [-x_lim + 1.2, par_y1, par_z1 - 3.6]], dtype=np.float64)
    rc_m1 = np.asarray([[-x_lim + 0.5, par_y0 - 0.85, par_z1 - 1.8], [x_lim - 0.5, par_y0 - 0.85, par_z1 - 1.8],
                        [x_lim - 0.5, par_y1 + 1.35, par_z1 - 1.8], [-x_lim + 0.5, par_y1 + 1.35, par_z1 - 1.8]], dtype=np.float64)
    rc_m2 = rc_m1.copy(); rc_m2[:, 2] = par_z1 - 0.5
    rc_t = np.asarray([[-x_lim + 1.0, par_y0 - 0.35, par_z1], [x_lim - 1.0, par_y0 - 0.35, par_z1],
                       [x_lim - 1.0, par_y1 + 0.75, par_z1], [-x_lim + 1.0, par_y1 + 0.75, par_z1]], dtype=np.float64)
    par_parts.append(loft_rings_manifold([rc_b, rc_m1, rc_m2, rc_t], cap_start=True, cap_end=True))

    # Twin square rear parapet pier capstones (cx = ±45.0 mm) with sharp angular BattleForge spalling!
    for px in (-45.0, +45.0):
        pw = 15.8
        p_core = box_xyz(px - pw * 0.5, px + pw * 0.5, par_y0 - 0.75, par_y1 + 0.85, t - 1.0, post_z1 - 3.4)
        pb = np.asarray([[px - pw * 0.5, par_y0 - 0.75, post_z1 - 4.2], [px + pw * 0.5, par_y0 - 0.75, post_z1 - 4.2],
                         [px + pw * 0.5, par_y1 + 0.85, post_z1 - 4.2], [px - pw * 0.5, par_y1 + 0.85, post_z1 - 4.2]], dtype=np.float64)
        pm1 = np.asarray([[px - pw * 0.5 - 1.4, par_y0 - 1.20, post_z1 - 2.1], [px + pw * 0.5 + 1.4, par_y0 - 1.20, post_z1 - 2.1],
                          [px + pw * 0.5 + 1.4, par_y1 + 1.90, post_z1 - 2.1], [px - pw * 0.5 - 1.4, par_y1 + 1.90, post_z1 - 2.1]], dtype=np.float64)
        pm2 = pm1.copy(); pm2[:, 2] = post_z1 - 0.6
        pt = np.asarray([[px - pw * 0.5 - 0.5, par_y0 - 0.65, post_z1], [px + pw * 0.5 + 0.5, par_y0 - 0.65, post_z1],
                         [px + pw * 0.5 + 0.5, par_y1 + 1.25, post_z1], [px - pw * 0.5 - 0.5, par_y1 + 1.25, post_z1]], dtype=np.float64)
        pier_m = batch_union([p_core, loft_rings_manifold([pb, pm1, pm2, pt], cap_start=True, cap_end=True)])
        if px < 0:
            pier_m = batch_diff(pier_m, _stepped_corner_spall_cluster(px + pw * 0.52, par_y0 - 1.0, post_z1 - 1.2, (-0.45, 0.80, -0.35), scale=0.90, seed=seed + 61))
        else:
            pier_m = batch_diff(pier_m, _stepped_corner_spall_cluster(px - pw * 0.52, par_y1 + 1.4, post_z1 - 1.4, (+0.45, -0.80, -0.35), scale=0.85, seed=seed + 62))
        par_parts.append(pier_m)

    par_asm = batch_union(par_parts)
    cp_v = [(-0.38, 0.28), (0.0, -0.52), (0.38, 0.28)]
    par_joints = [
        extrude_xz_profile(cp_v, par_y0 - 2.0, par_y1 + 2.2).translate([cx_j, 0.0, par_z1])
        for cx_j in (-62.0, -24.0, 0.0, +24.0, +62.0)
    ]
    par_joints.append(_stone_spall_chip_wedge((+14.0, par_y0 - 0.8, par_z1 - 0.8), (0.0, 0.85, -0.45), 4.4, 3.0, 1.5, seed=seed + 81))
    par_joints.append(_stone_spall_chip_wedge((-18.0, par_y1 + 1.1, par_z1 - 1.2), (0.0, -0.85, -0.45), 4.0, 2.8, 1.4, seed=seed + 82))
    par_asm = batch_diff(par_asm, par_joints)

    deck_full = batch_union([slab_paved, par_asm])

    # Architectural 40-deg GABLED Stone Vault Ceiling Ribs on Deck Z=0 Underside + Visible Rear Bridge Soffit Arches!
    #   a) 12 interior gabled stone ceiling vault channels (`39.1 deg` -> 0.00% overhang!)
    #   b) 6 sculpted `39 deg` gabled rear bridge soffit vault arches opening right onto `y = y_rear`
    #      so Panel 2 immediately showcases bold transverse stone bridge vault ribs beneath the roadway deck!
    coffer_cuts: List[mf.Manifold] = []
    rib_hw = 3.60
    rib_d = 4.30
    for cx_r in (-58.0, -45.0, -32.0, +32.0, +45.0, +58.0):
        for (cy0, cy1) in [(24.0, 46.0), (52.0, 74.0)]:
            r_b = np.asarray([
                [cx_r - rib_hw, cy0, -0.4], [cx_r + rib_hw, cy0, -0.4],
                [cx_r + rib_hw, cy1, -0.4], [cx_r - rib_hw, cy1, -0.4],
            ], dtype=np.float64)
            r_t = np.asarray([
                [cx_r - 0.12, cy0 + rib_hw * 0.95, rib_d], [cx_r + 0.12, cy0 + rib_hw * 0.95, rib_d],
                [cx_r + 0.12, cy1 - rib_hw * 0.95, rib_d], [cx_r - 0.12, cy1 - rib_hw * 0.95, rib_d],
            ], dtype=np.float64)
            coffer_cuts.append(loft_rings_manifold([r_b, r_t], cap_start=True, cap_end=True))

    # 6 rhythmic 39-deg gabled stone bridge-vault soffit arches right along the visible rear underside beam (`y = 77..y_rear+1`)!
    # Cleanly flanks the central finger-lift cove (`x = [-12..+12]`) and both rear Drop-Lock sockets (`x = ±72.2`)!
    arch_hw = 4.20
    arch_h = 4.90   # atan(4.08 / 4.90) = 39.8 deg -> 0.00% overhang, leaves 3.5 mm solid bridge beam above!
    for cx_a in (-56.0, -39.0, -22.0, +22.0, +39.0, +56.0):
        a_xz = ensure_ccw([
            (cx_a - arch_hw, -0.4), (cx_a + arch_hw, -0.4),
            (cx_a + arch_hw, 0.4), (cx_a + 0.12, arch_h),
            (cx_a - 0.12, arch_h), (cx_a - arch_hw, 0.4),
        ])
        coffer_cuts.append(extrude_xz_profile(a_xz, 78.0, y_rear + 1.5))

    # Drop-Lock v2 Drafted Gravity Sockets (4x) + Underside 40-deg Finger-Lift Cove!
    sock = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=2.4,
        top_len_mm=6.4, top_wid_mm=1.2,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.40, extra_top_mm=0.55,
    )
    bot_cuts = coffer_cuts + [
        sock.translate([-51.0, +12.00, 0.0]),
        sock.translate([+51.0, +12.00, 0.0]),
        sock.rotate([0.0, 0.0, 90.0]).translate([-72.20, +70.0, 0.0]),
        sock.rotate([0.0, 0.0, -90.0]).translate([+72.20, +66.0, 0.0]),
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.6).translate([0.0, y_rear, 0.0]),
    ]
    deck_clean = keep_main_island(clamp_z0_flat(batch_diff(deck_full, bot_cuts)))
    deck_clean = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck_clean, 0.0, 48.0, 28.0, 0.92)))
    return deck_clean


# ==============================================================================
# 5. Main Expo-12 Kit Assembly (`build_expo_kit`)
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )

    # 1. Build chunky architectural 3 panels
    raw_center = _build_center_sluice_wall(seed=4001)
    raw_left_loc = _build_local_abutment_wing(u_start=0.0, hatch_u=HATCH_U_LEFT, seed=4101)
    raw_right_loc = _build_local_abutment_wing(u_start=Y_INT + RIGHT_SEAM_GAP, hatch_u=HATCH_U_RIGHT, seed=4151)

    # 2. Cycle 4 Tailored BattleForge v5 ZBrush Damage (`run_battleforge_panel`):
    #    - Crisp flat-planed `TrimDynamic` corner chipping + bold concave craters + autocannon burst
    #      + branching `Orb_Cracks` strictly on masonry piers/spandrels/flanks!
    #    - `surface_relief_mm=0.04` & `exposed_brick_strength=0.0` keep ashlar blocks razor-clean!
    #    - Strict `exclude_boxes` + post-sculpt clipping protect pipes, arch, hatches, hinges & seams!
    culvert_recut = extrude_xz_profile(
        _sluice_arch_pts_xz(ARCH_HW, ARCH_SPRING_Z, ARCH_APEX_Z, z_bottom=-2.0, n_arc=26),
        Y_EXT - 8.0, Y_INT + 4.0,
    )
    hatch_cut_L = extrude_xz_profile(
        _rect_hatch_pts_xz(HATCH_W * 0.5, HATCH_Z0, HATCH_Z1),
        Y_EXT - 6.0, Y_INT + 4.0,
    ).translate([HATCH_U_LEFT, 0.0, 0.0])
    hatch_cut_R = extrude_xz_profile(
        _rect_hatch_pts_xz(HATCH_W * 0.5, HATCH_Z0, HATCH_Z1),
        Y_EXT - 6.0, Y_INT + 4.0,
    ).translate([HATCH_U_RIGHT, 0.0, 0.0])

    raw_center, _ = run_battleforge_panel(
        raw_center,
        preset="gothic_stone",
        intensity=0.82,
        craters=[
            ShellCraterSpec(center=(-51.0, -4.6, 28.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.4, depth_mm=2.4, n_cracks=2, crack_len_mm=13.0, seed=5011),
            ShellCraterSpec(center=(+51.0, -4.6, 36.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.2, depth_mm=2.3, n_cracks=2, crack_len_mm=12.0, seed=5012),
        ],
        bursts=[
            AutocannonBurstSpec(start=(-56.0, -4.6, 20.0), end=(-46.0, -4.6, 15.0), inward_normal=(0.0, 1.0, 0.0), count=3, radius_mm=2.1, depth_mm=1.6, seed=5021),
        ],
        explicit_cracks=[
            CrackSpec(start=(+52.0, -4.8, 30.0), end=(+54.0, -4.8, 15.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.8, depth_mm=1.7, branches=1, seed=5031),
            CrackSpec(start=(-49.5, -4.8, 22.0), end=(-52.5, -4.8, 12.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.7, depth_mm=1.6, branches=1, seed=5032),
        ],
        exclude_boxes=(
            (-W_HALF - 4.0, -W_HALF + 22.0, -14.0, 12.0, 0.0, 96.0),     # Protect stout left pipe + left corner!
            (+W_HALF - 22.0, +W_HALF + 4.0, -14.0, 12.0, 0.0, 96.0),     # Protect stout right pipe + right corner!
            (-ARCH_HW - 8.2, +ARCH_HW + 8.2, -6.0, 10.0, 0.0, ARCH_APEX_Z + 8.2),  # Protect proud voussoirs & arch!
            (-W_HALF - 4.0, +W_HALF + 4.0, -8.0, 12.0, 67.4, 96.0),      # Protect upper cornice & parapet (crisp CSG chisel chips ONLY -> ZERO muddy Panel 6 erosion!)
            (-W_HALF, +W_HALF, Y_INT - 1.5, Y_INT + 3.0, 0.0, 96.0),     # Keep deep interior tunnel masonry crisp!
        ),
        y_int_limit=Y_INT + 0.48,
        edge_chip_depth_mm=1.60,
        edge_chip_cell_mm=10.4,
        surface_relief_mm=0.03,
        exposed_brick_strength=0.0,
        sculpt_edge_mm=0.86,
        target_tris=124_000,
        seed=5000,
    )
    raw_center = (raw_center ^ box_xyz(-W_HALF - 2.6, +W_HALF + 2.6, -13.0, Y_INT + 0.55, 0.0, POST_TOP_Z + 1.0)) - culvert_recut

    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc,
        preset="gothic_stone",
        intensity=0.75,
        craters=[
            ShellCraterSpec(center=(35.0, -1.6, 52.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.2, depth_mm=2.2, n_cracks=2, crack_len_mm=12.0, seed=4111),
            ShellCraterSpec(center=(74.0, -1.6, 36.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.0, depth_mm=2.1, n_cracks=2, crack_len_mm=11.0, seed=4112),
        ],
        exclude_boxes=(
            (-2.0, 31.0, -5.0, 12.0, 0.0, 82.0),                          # Protect front corner + H_L seam!
            (HATCH_U_LEFT - 14.5, HATCH_U_LEFT + 14.5, -5.0, 11.0, HATCH_Z0 - 5.0, HATCH_Z1 + 5.5),
            (-2.0, WING_LEN + 2.0, -5.0, 12.0, 67.4, 82.0),               # Keep side cornice razor-crisp!
            (-2.0, WING_LEN + 2.0, Y_INT - 2.0, Y_INT + 3.0, 0.0, 82.0), # Keep deep interior masonry & blind arch crisp!
        ),
        y_int_limit=Y_INT + 0.45,
        edge_chip_depth_mm=1.50,
        edge_chip_cell_mm=10.8,
        surface_relief_mm=0.03,
        exposed_brick_strength=0.0,
        sculpt_edge_mm=0.90,
        target_tris=98_000,
        seed=5100,
    )
    raw_left_loc = (raw_left_loc ^ box_xyz(-0.5, WING_LEN + 0.5, -4.0, Y_INT + 0.55, 0.0, EXPECTED_BALCONY_Z + 0.5)) - hatch_cut_L

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc,
        preset="gothic_stone",
        intensity=0.75,
        craters=[
            ShellCraterSpec(center=(58.0, -1.6, 50.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.2, depth_mm=2.2, n_cracks=2, crack_len_mm=12.0, seed=5161),
            ShellCraterSpec(center=(74.0, -1.6, 28.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.8, depth_mm=2.1, n_cracks=2, crack_len_mm=11.0, seed=5162),
        ],
        exclude_boxes=(
            (-2.0, 22.0, -5.0, 12.0, 0.0, 82.0),                          # Protect orthogonal seam + H_R!
            (HATCH_U_RIGHT - 14.5, HATCH_U_RIGHT + 14.5, -5.0, 11.0, HATCH_Z0 - 5.0, HATCH_Z1 + 5.5),
            (-2.0, WING_LEN + 2.0, -5.0, 12.0, 67.4, 82.0),               # Keep side cornice razor-crisp!
            (-2.0, WING_LEN + 2.0, Y_INT - 2.0, Y_INT + 3.0, 0.0, 82.0), # Keep deep interior masonry & blind arch crisp!
        ),
        y_int_limit=Y_INT + 0.45,
        edge_chip_depth_mm=1.50,
        edge_chip_cell_mm=10.8,
        surface_relief_mm=0.03,
        exposed_brick_strength=0.0,
        sculpt_edge_mm=0.90,
        target_tris=98_000,
        seed=5150,
    )
    raw_right_loc = (raw_right_loc ^ box_xyz(Y_INT + RIGHT_SEAM_GAP - 0.01, WING_LEN + 0.5, -4.0, Y_INT + 0.55, 0.0, EXPECTED_BALCONY_Z + 0.5)) - hatch_cut_R

    # 3. Attach Support-Free <= 39 deg Drop-Lock v2 Corbel Piers + Drafted Gravity Bosses!
    raw_center = batch_union([
        raw_center,
        build_corbel_with_boss(-59.0, -43.0, Y_INT, 13.60, CORBEL_TOP_Z, -51.0, 12.00, boss_len=8.8, boss_wid=2.4),
        build_corbel_with_boss(+43.0, +59.0, Y_INT, 13.60, CORBEL_TOP_Z, +51.0, 12.00, boss_len=8.8, boss_wid=2.4),
    ])
    raw_left_loc = batch_union([
        raw_left_loc,
        build_corbel_with_boss(62.0, 78.0, Y_INT, 13.40, CORBEL_TOP_Z, 70.0, 11.80, boss_len=8.8, boss_wid=2.4),
    ])
    raw_right_loc = batch_union([
        raw_right_loc,
        build_corbel_with_boss(58.0, 74.0, Y_INT, 13.40, CORBEL_TOP_Z, 66.0, 11.80, boss_len=8.8, boss_wid=2.4),
    ])

    # 4. Transform Left & Right Wings into Deployed 90-deg U-Bay World Coordinates!
    raw_left = raw_left_loc.mirror([0.0, 1.0, 0.0]).rotate([0.0, 0.0, +90.0]).translate([-W_HALF, 0.0, 0.0])
    raw_right = raw_right_loc.rotate([0.0, 0.0, +90.0]).translate([+W_HALF, 0.0, 0.0])

    # 5. HIDDEN INTERIOR HINGE ASSEMBLY + POSITIVE DEPLOYMENT STOP DETENT LEDGES!
    left_stub = clip_halfplane_2d(raw_left, 0.0, HY_L - LEFT_SEAM_GAP, 0.0, -1.0)
    raw_left_mov = clip_halfplane_2d(raw_left, 0.0, HY_L + LEFT_SEAM_GAP, 0.0, +1.0)
    raw_center_cut = batch_union([raw_center, left_stub])
    raw_right_cut = raw_right

    stop_r = box_xyz(X_INT - 3.6, X_INT - 0.40, Y_INT - 1.0, Y_INT + 0.05, 65.8, CORBEL_TOP_Z)
    stop_l = box_xyz(-X_INT + 0.40, -X_INT + 3.6, HY_L - LEFT_SEAM_GAP - 2.6, HY_L - LEFT_SEAM_GAP, 65.8, CORBEL_TOP_Z)
    raw_center_cut = batch_union([raw_center_cut, stop_r, stop_l])

    cyl_L = mf.Manifold.cylinder(HINGE_H + 4.0, R_CLR, R_CLR, 36).translate([HX_L, HY_L, -2.0])
    cyl_R = mf.Manifold.cylinder(HINGE_H + 4.0, R_CLR, R_CLR, 36).translate([HX_R, HY_R, -2.0])
    raw_center_cut = batch_diff(raw_center_cut, [cyl_L, cyl_R])
    raw_left_mov = raw_left_mov - cyl_L
    raw_right_cut = raw_right_cut - cyl_R

    hLc, hLw = build_hidden_interior_pip_hinge(
        HX_L, HY_L,
        total_h_mm=HINGE_H, n_knuckles=HINGE_KNUCKLES,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-145.0, even_arm_len_mm=11.0, even_arm_half_w_mm=3.5,
        even_clip_planes=[(0.0, HY_L - LEFT_SEAM_GAP, 0.0, -1.0), (-W_HALF + 1.8, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=+145.0, odd_arm_len_mm=11.0, odd_arm_half_w_mm=3.5,
        odd_clip_planes=[(0.0, HY_L + LEFT_SEAM_GAP, 0.0, +1.0), (-W_HALF + 1.8, 0.0, +1.0, 0.0)],
        style="gothic", top_cap=True,
    )
    hRc, hRw = build_hidden_interior_pip_hinge(
        HX_R, HY_R,
        total_h_mm=HINGE_H, n_knuckles=HINGE_KNUCKLES,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-95.0, even_arm_len_mm=11.5, even_arm_half_w_mm=3.2,
        even_clip_planes=[(X_INT - 0.36, 0.0, -1.0, 0.0), (0.0, Y_EXT + 1.8, 0.0, +1.0), (0.0, HY_R - 0.25, 0.0, -1.0)],
        odd_arm_angle_deg=+10.0, odd_arm_len_mm=11.5, odd_arm_half_w_mm=3.2,
        odd_clip_planes=[(0.0, Y_INT + RIGHT_SEAM_GAP, 0.0, +1.0), (W_HALF - 1.8, 0.0, -1.0, 0.0), (HX_R + 0.25, 0.0, +1.0, 0.0)],
        style="gothic", top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_mov, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_cut, hRw])))
    walls_pip = clean_nonempty_islands(batch_union([left_wing, center_wall, right_wing]), min_vol=1.0)

    # 6. Build Drop-Lock v2 Cobblestone Bridge Deck (w/ Coffered Underside, Deep Grates & Shield)!
    deck = _build_cobblestone_bridge_deck(seed=4201)
    deck_seated = deck.translate([0.0, 0.0, DECK_SEAT_Z])

    # 7. Build 3 Custom Print-Flat Removable Shutters
    sh_gate_flat, sh_gate_up = _build_floodgate_grate_shutter()
    sh_hatch_flat, sh_hatch_up = _build_cast_iron_inspection_hatch_shutter()

    sh_gate_seat = sh_gate_up.translate([0.0, Y_EXT + 3.2, 0.45])
    sh_hatchL_seat = (
        sh_hatch_up.translate([HATCH_U_LEFT, Y_EXT + 0.35, HATCH_Z0 + 0.40])
        .mirror([0.0, 1.0, 0.0])
        .rotate([0.0, 0.0, +90.0])
        .translate([-W_HALF, 0.0, 0.0])
    )
    sh_hatchR_seat = (
        sh_hatch_up.translate([HATCH_U_RIGHT, Y_EXT + 0.35, HATCH_Z0 + 0.40])
        .rotate([0.0, 0.0, +90.0])
        .translate([+W_HALF, 0.0, 0.0])
    )

    # 8. Mandatory 10-Step Sequential 3-Layer Inward Fold Verification (Right +90 CCW, then Left -90 CW OVER Right!)
    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_wing, HX_L, HY_L, -90.0 * t_l),
            center_wall,
            rotate_around_z(right_wing, HX_R, HY_R, +90.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )

    # 9. Mandatory 25-Step Continuous +Z Vertical Extraction Sweep!
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, walls_pip, max_dz_mm=160.0)

    # 10. Shutter Seated Clash Check (0.000000 mm^3!)
    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_gate_seat, sh_hatchL_seat, sh_hatchR_seat)
    )

    # 11. Complete Interlocking Folded Travel State (Panel 4):
    #     Folded 3 walls (`Y = -9.1 .. +36.4`, wings `Z <= 76.2`) + Stowed Bridge Deck hooked neatly
    #     behind Left Wing (`Y = 38.0 .. 46.4`, rear stone parapet capping OVER folded wings at
    #     `Z = 76.9 .. 84.0`, `0.000 mm^3` clash -> ZERO unaccounted deck & ZERO arch gap!)
    lw_fold = rotate_around_z(left_wing, HX_L, HY_L, -90.0)
    rw_fold = rotate_around_z(right_wing, HX_R, HY_R, +90.0)
    walls_folded = batch_union([lw_fold, center_wall, rw_fold])
    wfb = walls_folded.bounding_box()
    deck_stowed = deck.rotate([+90.0, 0.0, 0.0]).translate([0.0, float(wfb[4]) + DECK_THICK + 1.2, -(Y_INT + 0.90)])
    # Verify stowed deck clears folded walls strictly by 0.000000 mm^3!
    stow_clash = 0.0 if (deck_stowed ^ walls_folded).is_empty() else abs(float((deck_stowed ^ walls_folded).volume()))
    max_fold_clash = round(max(max_fold_clash, stow_clash), 6)

    folded_m = batch_union([walls_folded, deck_stowed])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    showcase_m = batch_union([walls_pip, deck_seated, sh_gate_seat, sh_hatchL_seat, sh_hatchR_seat])
    open_shutters_m = batch_union([
        walls_pip, deck_seated,
        sh_gate_flat.translate([0.0, -44.0, 0.0]),
        sh_hatch_flat.translate([+W_HALF + 22.0, HATCH_U_RIGHT, 0.0]),
        sh_hatch_flat.translate([-W_HALF - 22.0, HATCH_U_LEFT, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": EXPECTED_BALCONY_Z,
        "hero_azim_deg": 36.0,
        "rear_azim_deg": -144.0,
        "front_azim_deg": 0.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e10_hinged_walls": walls_pip,
            "e10_cobblestone_deck": deck,
            "e10_shutter_floodgate": sh_gate_flat,
            "e10_shutter_hatchL": sh_hatch_flat,
            "e10_shutter_hatchR": sh_hatch_flat,
        },
        "pip_keys": ("e10_hinged_walls",),
        "floor_keys": ("e10_cobblestone_deck",),
        "shutter_keys": ("e10_shutter_floodgate", "e10_shutter_hatchL", "e10_shutter_hatchR"),
        "kinematics": {
            "max_fold_clash_mm3": max_fold_clash,
            "fold_sweep": fold_sweep,
            "folded_thickness_mm": folded_thick,
            "ext_pass": ext_pass,
            "max_ext_clash_mm3": max_ext_clash,
            "ext_sweep_sample": {k: ext_sweep[k] for k in list(ext_sweep)[:8]},
            "shutter_clash_mm3": round(sh_clash, 6),
            "knuckle_wall_mm": knuckle_wall_mm,
            "hinge_cone_deg": cone_deg,
        },
    }
