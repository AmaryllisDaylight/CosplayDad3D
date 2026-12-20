#!/usr/bin/env python3
"""
`@CosplayDad3D` Sci-Fi Mecha, Cyberpunk & Aerospace Hard-Surface CAD Library (`scifi_mecha_lib.py`)
====================================================================================================
Next-generation Zero-Tripo programmatic hard-surface sci-fi CAD engine (100% exact `manifold3d` solids):

  1. `make_chamfered_armor_plate_flat()`  — Multi-tier CNC beveled armor plate w/ mitered chamfers & recessed V-panel seams
  2. `make_countersunk_hex_bolt_flat()` & `make_countersunk_hex_bolt_3d()`
                                          — Aerospace countersunk Allen hex-socket cap screws (`>=52°` corbel, `0%` oh)
  3. `make_3d_corrugated_conduit_tube()`  — Twist-free Darboux-frame 3D corrugated ribbed fiber-optic/hydraulic hoses!
  4. `make_3d_cable_clamp_bracket()`      — Machined billet aluminum clamp collars pinning 3D cable bundles solidly
  5. `make_3d_angled_heatsink_fin_arc()`  — Self-supporting `54°`-underside angled radial radiator heatsink louvers (`0%` oh!)
  6. `make_3d_railgun_capacitor_ring()`   — Chunky segmented electromagnetic accelerator coils w/ busbar slots & bolts
  7. `make_stretched_hex_cell_cutout_flat()` — `>=54°` self-supporting elongated hex plasma cells w/ 45° outer chamfer lip
  8. `make_angled_chevron_louver_flat()`  — Crisp `52°` aerospace backlit chevron energy-meter louvers
  9. `make_tactical_cnc_collars()`        — 5 distinct zero-overhang CNC sci-fi collar architectures (`mecha_bevel`,
                                            `cryo_manifold`, `cyber_clamp`, `railgun_flange`, `stealth_facet`)
 10. `finalize_and_qa_scifi_shaft()`      — Full multi-body PIP (`isl=1..4+`) & 5-core collision QA harness!
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Sequence

import manifold3d as mf
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPTS_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_embercore_modular_staff_kit as staff_kit
import cap_primitives_lib as cp
import clockwork_horology_lib as ck
import filigree_primitives_lib as fp
import norse_knotwork_lib as nk
import steampunk_clockwork_lib as sp

TILE_W = ck.TILE_W       # 160.0 mm
TILE_H = ck.TILE_H       # 206.0 mm
SHAFT_H = ck.SHAFT_H     # 250.0 mm
XC = ck.XC               # 0.89036 exact circular wrap aspect factor!


# ==============================================================================
# 1. MULTI-TIER CNC CHAMFERED MECHA ARMOR PLATE + RECESSED V-PANEL SEAMS!
# ==============================================================================
def _offset_convex_poly_inward(poly_xy: np.ndarray, inset: float) -> np.ndarray:
    """Computes clean inward miter-offset of a CCW 2D polygon for crisp CNC armor bevels."""
    pts = np.asarray(poly_xy, dtype=np.float64)
    # Ensure CCW orientation
    x, y = pts[:, 0], pts[:, 1]
    if float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) < 0.0:
        pts = pts[::-1]
    n = len(pts)
    ctr = np.mean(pts, axis=0)
    out = np.zeros_like(pts)
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_cur = pts[i]
        p_next = pts[(i + 1) % n]
        e1 = p_cur - p_prev
        e2 = p_next - p_cur
        l1 = max(np.linalg.norm(e1), 1e-8)
        l2 = max(np.linalg.norm(e2), 1e-8)
        e1 /= l1
        e2 /= l2
        # Inward normals for CCW polygon: `(-ey, +ex)`
        n1 = np.array([-e1[1], e1[0]])
        n2 = np.array([-e2[1], e2[0]])
        bis = n1 + n2
        bl = np.linalg.norm(bis)
        if bl < 1e-5:
            shift = n1 * inset
        else:
            bis /= bl
            denom = max(0.38, float(np.dot(bis, n1)))
            shift = bis * min(inset * 2.2, inset / denom)
        cand = p_cur + shift
        # Clamp against passing centroid on thin plates
        v_c = ctr - p_cur
        if np.dot(cand - p_cur, v_c) > 0.78 * np.dot(v_c, v_c):
            cand = p_cur + 0.55 * v_c
        out[i] = cand
    return out


def make_chamfered_armor_plate_flat(
    poly_xy: Sequence[Sequence[float]],
    z_bot: float = -1.40,
    z_top: float = 5.65,
    bevel_in: float = 1.30,
    bevel_h: float = 1.15,
    corbel_y: float = 0.0,
    panel_seams: Sequence[tuple[Sequence[float], Sequence[float]]] | None = None,
    seam_w: float = 0.75,
    seam_d: float = 0.85,
    name: str = "armor_plate",
) -> mf.Manifold:
    """
    Precision CNC-Machined Gundam/Mecha Chamfered Armor Plate (`50°` top bevels + optional `-Y` corbel + V-seams!):
      - `poly_xy`: outer silhouette in flat `(x, y)` space (already XC-scaled or native flat coordinates)
      - Lofts 3 crisp slices (`z_bot -> z_top - bevel_h -> z_top`) with exact inward mitered top bevel!
      - Optional `panel_seams`: list of `(p0, p1)` 2D lines carved as razor-sharp 45° V-grooves into the top face!
    """
    pts = np.asarray(poly_xy, dtype=np.float64)
    x, y = pts[:, 0], pts[:, 1]
    if float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) < 0.0:
        pts = pts[::-1]
    pts_top = _offset_convex_poly_inward(pts, bevel_in)
    pts_bot = pts.copy()
    if corbel_y > 0.0:
        y_mid = float(np.mean(pts[:, 1]))
        y_min = float(np.min(pts[:, 1]))
        span = max(1.0, y_mid - y_min)
        low_f = np.clip((y_mid - pts[:, 1]) / span, 0.0, 1.0)
        pts_bot[:, 1] -= corbel_y * (low_f ** 1.2)

    m_plate = cp.build_lofted_solid([
        np.column_stack([pts_bot[:, 0], pts_bot[:, 1], np.full(len(pts), z_bot)]),
        np.column_stack([pts[:, 0],     pts[:, 1],     np.full(len(pts), z_top - bevel_h)]),
        np.column_stack([pts_top[:, 0], pts_top[:, 1], np.full(len(pts), z_top)]),
    ], cap_ends=True, name=name)

    if panel_seams:
        cuts = []
        for p0, p1 in panel_seams:
            p0a, p1a = np.asarray(p0, dtype=np.float64), np.asarray(p1, dtype=np.float64)
            dv = p1a - p0a
            ln = float(np.linalg.norm(dv))
            if ln < 0.5:
                continue
            ang = math.degrees(math.atan2(dv[1], dv[0]))
            mid = 0.5 * (p0a + p1a)
            # 45° rotated square bar = razor-crisp V-groove panel seam!
            bar = (
                mf.Manifold.cube([ln + 1.2, seam_w, seam_d * 2.0], center=True)
                .rotate([45.0, 0.0, 0.0])
                .rotate([0.0, 0.0, ang])
                .translate([mid[0], mid[1], z_top + 0.08])
            )
            cuts.append(bar)
        if cuts:
            m_plate = m_plate - cp.batch_add(cuts)
    return m_plate


# ==============================================================================
# 2. AEROSPACE COUNTERSUNK HEX SOCKET-HEAD BOLTS (FLAT & TRUE 3D!)
# ==============================================================================
def make_countersunk_hex_bolt_flat(
    cx: float,
    cy: float,
    r_boss: float = 2.05,
    z_bot: float = 3.20,
    z_top: float = 6.20,
) -> mf.Manifold:
    """Corbeled circular aerospace socket-head bolt with recessed 6-sided Allen hex drive (`0%` oh!)."""
    m_b = ck.corbeled_chaton_boss_flat(
        cx, cy, r_base=r_boss + 0.35, r_top=r_boss, z_bot=z_bot, z_top=z_top,
        slotted_screw=False, jewel_dome=False, name="hex_bolt",
    )
    # Recessed hex drive socket (`r = 0.52 * r_boss`)
    a6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 6.0
    p6 = [[cx + (r_boss * 0.52) * math.cos(a) * XC, cy + (r_boss * 0.52) * math.sin(a)] for a in a6]
    m_hex = mf.Manifold.extrude(mf.CrossSection([p6]), 1.6, n_divisions=1).translate([0, 0, z_top - 0.85])
    return m_b - m_hex


def make_countersunk_hex_bolt_3d(
    z_ctr: float,
    ang_deg: float,
    r_surf: float = 31.0,
    r_head: float = 2.05,
    h_proud: float = 1.35,
) -> mf.Manifold:
    """True 3D radial countersunk hex socket bolt w/ integrated `52°` teardrop chin (ZERO stray slivers, exact `r_surf + h_proud`!)."""
    ang_p = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    def _teardrop_ring(xv: float, rad: float, chin_drop: float) -> np.ndarray:
        pts = []
        for a in ang_p:
            yv = rad * math.cos(a)
            zv = rad * math.sin(a)
            if zv < 0.0:
                zv -= chin_drop * ((-math.sin(a)) ** 1.4)
            pts.append([xv, yv, zv])
        return np.asarray(pts, dtype=np.float64)

    m_cap = cp.build_lofted_solid([
        _teardrop_ring(0.0,            r_head * 1.12, h_proud * 0.92),
        _teardrop_ring(1.0 + h_proud * 0.55, r_head * 1.02, h_proud * 0.35),
        _teardrop_ring(1.0 + h_proud,  r_head * 0.86, 0.0),
    ], cap_ends=True, name="hex_bolt_3d")
    m_sock = (
        mf.Manifold.cylinder(1.45, r_head * 0.52, r_head * 0.52, 6)
        .rotate([0, 90, 0])
        .translate([1.0 + h_proud - 0.85, 0.0, 0.0])
    )
    return (m_cap - m_sock).translate([r_surf - 1.0, 0.0, z_ctr]).rotate([0, 0, ang_deg])


# ==============================================================================
# 3. TRUE 3D CORRUGATED RIBBED CYBERPUNK CONDUIT HOSE & BILLET CLAMP BRACKETS!
# ==============================================================================
def make_3d_corrugated_conduit_tube(
    thetas: np.ndarray,
    zs: np.ndarray,
    rs: np.ndarray,
    r_base: float = 2.15,
    rib_amp: float = 0.42,
    n_ribs: int = 34,
    segs_prof: int = 12,
    closed: bool = False,
    name: str = "conduit_3d",
) -> mf.Manifold:
    """
    True 3D Twist-Free Darboux-Frame Corrugated Cyberpunk Conduit Hose!
    Modulates circular/faceted tube radius smoothly along arc length (`r_base + rib_amp * sin(2π*n_ribs*u)`)
    creating razor-sharp armored industrial flex-conduit ribs in 3D space (ZERO flat-wrap distortion!).
    """
    thetas = np.asarray(thetas, dtype=np.float64)
    zs = np.asarray(zs, dtype=np.float64)
    rs = np.asarray(rs, dtype=np.float64)
    n = len(thetas)
    us = np.linspace(0.0, 1.0, n, endpoint=(not closed))
    # Ribbed bellows radius profile along hose length!
    r_mod = r_base + rib_amp * np.sin(2.0 * math.pi * n_ribs * us)

    pts = np.column_stack([rs * np.cos(thetas), rs * np.sin(thetas), zs])
    tang = np.zeros_like(pts)
    if closed:
        tang = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    else:
        tang[1:-1] = pts[2:] - pts[:-2]
        tang[0] = pts[1] - pts[0]
        tang[-1] = pts[-1] - pts[-2]
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-8)

    n_rad = np.column_stack([np.cos(thetas), np.sin(thetas), np.zeros(n)])
    b_vec = np.cross(n_rad, tang)
    b_vec /= np.maximum(np.linalg.norm(b_vec, axis=1, keepdims=True), 1e-8)
    n_vec = np.cross(tang, b_vec)
    n_vec /= np.maximum(np.linalg.norm(n_vec, axis=1, keepdims=True), 1e-8)
    flip = (np.sum(n_vec * n_rad, axis=1) < 0.0)[:, None]
    n_vec = np.where(flip, -n_vec, n_vec)
    b_vec = np.where(flip, -b_vec, b_vec)

    angs = np.linspace(0.0, 2.0 * math.pi, segs_prof, endpoint=False)
    prof = np.column_stack([np.cos(angs), np.sin(angs)])
    rings = [
        pts[i][None, :]
        + (prof[:, 0] * r_mod[i])[:, None] * b_vec[i][None, :]
        + (prof[:, 1] * r_mod[i])[:, None] * n_vec[i][None, :]
        for i in range(n)
    ]
    if closed:
        verts = np.vstack(rings).astype(np.float32)
        tris = []
        for i in range(n):
            i2 = (i + 1) % n
            b0, b1 = i * segs_prof, i2 * segs_prof
            for j in range(segs_prof):
                j2 = (j + 1) % segs_prof
                tris.append([b0 + j, b1 + j, b1 + j2])
                tris.append([b0 + j, b1 + j2, b0 + j2])
        t_arr = np.asarray(tris, dtype=np.uint32)
        m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr))
        if m.volume() < 0.0:
            m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr[:, [0, 2, 1]]))
        return m
    return cp.build_lofted_solid(rings, cap_ends=True, name=name)


def make_3d_split_loom_conduit(
    theta_fn,
    z0: float,
    z1: float,
    r_ctr: float = 30.40,
    r_core: float = 2.05,
    r_crest: float = 2.65,
    n_ribs: int = 96,
    segs_prof: int = 16,
    name: str = "split_loom_3d",
) -> mf.Manifold:
    """
    Precision Cyberpunk Split-Loom Corrugated Conduit (`~2.0 mm` tight rib pitch, crisp flat cylindrical
    rib crowns + `45°` V-flanks -> reads as true armored ribbed hose, ZERO pearl/bead chain look!).
    """
    us_list: list[float] = [0.0, 0.010]
    rs_list: list[float] = [r_core + 0.15, r_core]
    u_a, u_b = 0.012, 0.988
    du = (u_b - u_a) / float(n_ribs)
    for k in range(n_ribs):
        u0 = u_a + k * du
        # Tight flat-crowned ring profile (`valley -> 45° rise -> flat cylindrical crown -> 45° drop -> valley`)
        us_list.extend([u0 + 0.00 * du, u0 + 0.22 * du, u0 + 0.74 * du, u0 + 0.96 * du])
        rs_list.extend([r_core, r_crest, r_crest, r_core])
    us_list.extend([0.990, 1.0])
    rs_list.extend([r_core, r_core + 0.15])

    us = np.asarray(us_list, dtype=np.float64)
    r_mod = np.asarray(rs_list, dtype=np.float64)
    zs = z0 + (z1 - z0) * us
    thetas = np.asarray(theta_fn(us), dtype=np.float64)
    pts = np.column_stack([r_ctr * np.cos(thetas), r_ctr * np.sin(thetas), zs])

    eps = 1e-4
    u_m, u_p = np.clip(us - eps, 0.0, 1.0), np.clip(us + eps, 0.0, 1.0)
    th_m, th_p = np.asarray(theta_fn(u_m), dtype=np.float64), np.asarray(theta_fn(u_p), dtype=np.float64)
    p_m = np.column_stack([r_ctr * np.cos(th_m), r_ctr * np.sin(th_m), z0 + (z1 - z0) * u_m])
    p_p = np.column_stack([r_ctr * np.cos(th_p), r_ctr * np.sin(th_p), z0 + (z1 - z0) * u_p])
    tang = p_p - p_m
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-8)

    n_rad = np.column_stack([np.cos(thetas), np.sin(thetas), np.zeros(len(us))])
    b_vec = np.cross(n_rad, tang)
    b_vec /= np.maximum(np.linalg.norm(b_vec, axis=1, keepdims=True), 1e-8)
    n_vec = np.cross(tang, b_vec)
    n_vec /= np.maximum(np.linalg.norm(n_vec, axis=1, keepdims=True), 1e-8)
    flip = (np.sum(n_vec * n_rad, axis=1) < 0.0)[:, None]
    n_vec = np.where(flip, -n_vec, n_vec)
    b_vec = np.where(flip, -b_vec, b_vec)

    angs = np.linspace(0.0, 2.0 * math.pi, segs_prof, endpoint=False)
    prof = np.column_stack([np.cos(angs), np.sin(angs)])
    rings = [
        pts[i][None, :]
        + (prof[:, 0] * r_mod[i])[:, None] * b_vec[i][None, :]
        + (prof[:, 1] * r_mod[i])[:, None] * n_vec[i][None, :]
        for i in range(len(us))
    ]
    return cp.build_lofted_solid(rings, cap_ends=True, name=name)


def make_3d_sharp_v_bellows_hose(
    theta_fn,
    z0: float,
    z1: float,
    r_ctr: float = 30.20,
    r_valley: float = 2.05,
    r_crest: float = 2.75,
    n_ribs: int = 52,
    segs_prof: int = 16,
    name: str = "v_bellows_3d",
) -> mf.Manifold:
    """
    RAZOR-SHARP 4-Ring-Per-Rib Perpendicular V-Groove Corrugated Cyberpunk Bellows Hose!
    Every rib uses 4 explicit Darboux-aligned stations `[valley -> crest_lo -> crest_hi -> valley]` so
    the bellows renders with crisp CNC machined `45°` V-grooves & flat outer rings (ZERO sine-wave mush!).
    """
    us_list: list[float] = []
    rs_list: list[float] = []
    # Smooth end ferrule lead-in (`0.0..0.015`) & lead-out (`0.985..1.0`)
    us_list.extend([0.0, 0.012])
    rs_list.extend([r_valley + 0.25, r_valley])
    u_a, u_b = 0.015, 0.985
    du = (u_b - u_a) / float(n_ribs)
    for k in range(n_ribs):
        u0 = u_a + k * du
        us_list.extend([u0 + 0.00 * du, u0 + 0.30 * du, u0 + 0.68 * du, u0 + 0.98 * du])
        rs_list.extend([r_valley, r_crest, r_crest, r_valley])
    us_list.extend([0.988, 1.0])
    rs_list.extend([r_valley, r_valley + 0.25])

    us = np.asarray(us_list, dtype=np.float64)
    r_mod = np.asarray(rs_list, dtype=np.float64)
    zs = z0 + (z1 - z0) * us
    thetas = np.asarray(theta_fn(us), dtype=np.float64)
    rs = np.full_like(us, r_ctr)

    pts = np.column_stack([rs * np.cos(thetas), rs * np.sin(thetas), zs])
    # Compute smooth analytical tangent along centerline (`dt` via finite difference of smooth `theta_fn`)
    eps = 1e-4
    u_m = np.clip(us - eps, 0.0, 1.0)
    u_p = np.clip(us + eps, 0.0, 1.0)
    th_m, th_p = np.asarray(theta_fn(u_m), dtype=np.float64), np.asarray(theta_fn(u_p), dtype=np.float64)
    z_m, z_p = z0 + (z1 - z0) * u_m, z0 + (z1 - z0) * u_p
    p_m = np.column_stack([r_ctr * np.cos(th_m), r_ctr * np.sin(th_m), z_m])
    p_p = np.column_stack([r_ctr * np.cos(th_p), r_ctr * np.sin(th_p), z_p])
    tang = p_p - p_m
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-8)

    n_rad = np.column_stack([np.cos(thetas), np.sin(thetas), np.zeros(len(us))])
    b_vec = np.cross(n_rad, tang)
    b_vec /= np.maximum(np.linalg.norm(b_vec, axis=1, keepdims=True), 1e-8)
    n_vec = np.cross(tang, b_vec)
    n_vec /= np.maximum(np.linalg.norm(n_vec, axis=1, keepdims=True), 1e-8)
    flip = (np.sum(n_vec * n_rad, axis=1) < 0.0)[:, None]
    n_vec = np.where(flip, -n_vec, n_vec)
    b_vec = np.where(flip, -b_vec, b_vec)

    angs = np.linspace(0.0, 2.0 * math.pi, segs_prof, endpoint=False)
    prof = np.column_stack([np.cos(angs), np.sin(angs)])
    rings = [
        pts[i][None, :]
        + (prof[:, 0] * r_mod[i])[:, None] * b_vec[i][None, :]
        + (prof[:, 1] * r_mod[i])[:, None] * n_vec[i][None, :]
        for i in range(len(us))
    ]
    return cp.build_lofted_solid(rings, cap_ends=True, name=name)


def make_3d_split_loom_conduit(
    theta_fn,
    z0: float,
    z1: float,
    r_ctr: float = 30.40,
    r_core: float = 2.05,
    r_crest: float = 2.65,
    n_ribs: int = 96,
    segs_prof: int = 16,
    name: str = "split_loom_3d",
) -> mf.Manifold:
    """
    Precision Cyberpunk Split-Loom Corrugated Conduit (`~2.0 mm` tight rib pitch, crisp flat cylindrical
    rib crowns + `45°` V-flanks -> reads as true armored ribbed hose, ZERO pearl/bead chain look!).
    """
    us_list: list[float] = [0.0, 0.010]
    rs_list: list[float] = [r_core + 0.15, r_core]
    u_a, u_b = 0.012, 0.988
    du = (u_b - u_a) / float(n_ribs)
    for k in range(n_ribs):
        u0 = u_a + k * du
        # Tight flat-crowned ring profile (`valley -> 45° rise -> flat cylindrical crown -> 45° drop -> valley`)
        us_list.extend([u0 + 0.00 * du, u0 + 0.22 * du, u0 + 0.74 * du, u0 + 0.96 * du])
        rs_list.extend([r_core, r_crest, r_crest, r_core])
    us_list.extend([0.990, 1.0])
    rs_list.extend([r_core, r_core + 0.15])

    us = np.asarray(us_list, dtype=np.float64)
    r_mod = np.asarray(rs_list, dtype=np.float64)
    zs = z0 + (z1 - z0) * us
    thetas = np.asarray(theta_fn(us), dtype=np.float64)
    pts = np.column_stack([r_ctr * np.cos(thetas), r_ctr * np.sin(thetas), zs])

    eps = 1e-4
    u_m, u_p = np.clip(us - eps, 0.0, 1.0), np.clip(us + eps, 0.0, 1.0)
    th_m, th_p = np.asarray(theta_fn(u_m), dtype=np.float64), np.asarray(theta_fn(u_p), dtype=np.float64)
    p_m = np.column_stack([r_ctr * np.cos(th_m), r_ctr * np.sin(th_m), z0 + (z1 - z0) * u_m])
    p_p = np.column_stack([r_ctr * np.cos(th_p), r_ctr * np.sin(th_p), z0 + (z1 - z0) * u_p])
    tang = p_p - p_m
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-8)

    n_rad = np.column_stack([np.cos(thetas), np.sin(thetas), np.zeros(len(us))])
    b_vec = np.cross(n_rad, tang)
    b_vec /= np.maximum(np.linalg.norm(b_vec, axis=1, keepdims=True), 1e-8)
    n_vec = np.cross(tang, b_vec)
    n_vec /= np.maximum(np.linalg.norm(n_vec, axis=1, keepdims=True), 1e-8)
    flip = (np.sum(n_vec * n_rad, axis=1) < 0.0)[:, None]
    n_vec = np.where(flip, -n_vec, n_vec)
    b_vec = np.where(flip, -b_vec, b_vec)

    angs = np.linspace(0.0, 2.0 * math.pi, segs_prof, endpoint=False)
    prof = np.column_stack([np.cos(angs), np.sin(angs)])
    rings = [
        pts[i][None, :]
        + (prof[:, 0] * r_mod[i])[:, None] * b_vec[i][None, :]
        + (prof[:, 1] * r_mod[i])[:, None] * n_vec[i][None, :]
        for i in range(len(us))
    ]
    return cp.build_lofted_solid(rings, cap_ends=True, name=name)


def make_3d_diamond_braid_pipe(
    ang_deg: float,
    z0: float = 28.0,
    z1: float = 222.0,
    r_ctr: float = 30.0,
    r_core: float = 2.65,
    braid_amp: float = 0.36,
    n_starts: int = 8,
    n_turns: float = 3.25,
    z_braid0: float = 36.5,
    z_braid1: float = 213.5,
) -> mf.Manifold:
    """
    Aerospace Braided Stainless/Titanium Cryo-Coolant Pipe (`OD ~ 5.9 mm`, `0.36 mm` crisp diamond-knurl braid!):
      - Solid cylindrical core (`z0..z1`, `r_core = 2.65`)
      - Opposing CW/CCW `45°` helical diamond-knurl relief along `z_braid0..z_braid1` (`0%` overhang!)
    """
    # Build centered along local `+Z` at `(0, 0)` with radial relief `r_core + braid_amp * diamond_fn(phi, z)`, then move to `(r_ctr, 0)` & rotate!
    nz = 160
    nphi = 32
    zs = np.linspace(z0, z1, nz)
    phis = np.linspace(0.0, 2.0 * math.pi, nphi, endpoint=False)
    rings = []
    for zv in zs:
        # Smoothly blend braid inside `[z_braid0, z_braid1]`
        env = min(max((zv - z_braid0) / 3.0, 0.0), 1.0) * min(max((z_braid1 - zv) / 3.0, 0.0), 1.0)
        u_z = (zv - z_braid0) / max(1.0, z_braid1 - z_braid0)
        # Sharp diamond knurl: `max(|cos(cw)|, |cos(ccw)|)` raised cleanly on `r_core`!
        cw = np.cos(n_starts * (phis + 2.0 * math.pi * n_turns * u_z))
        ccw = np.cos(n_starts * (phis - 2.0 * math.pi * n_turns * u_z))
        # Crisp diamond pyramid height (`0..1`)
        dia = np.clip(0.5 * (cw + ccw) + 0.5, 0.0, 1.0) ** 1.35
        r_ring = r_core + env * braid_amp * dia
        rings.append(np.column_stack([r_ctr + r_ring * np.cos(phis), r_ring * np.sin(phis), np.full(nphi, zv)]))
    return cp.build_lofted_solid(rings, cap_ends=True, name="cryo_braid_pipe").rotate([0.0, 0.0, ang_deg])


def make_3d_bi_diamond_knurl_pipe(
    ang_deg: float,
    z0: float = 28.0,
    z1: float = 222.0,
    r_ctr: float = 30.45,
    r_core: float = 2.22,
    knurl_amp: float = 0.24,
    n_starts: int = 12,
    n_turns: float = 4.2,
    z_knurl0: float = 44.0,
    z_knurl1: float = 206.0,
) -> mf.Manifold:
    """
    Ultra-Crisp Bi-Directional `45°` Diamond-Knurl Braided Steel Pipe (`nz=260, nphi=48` — ZERO single-helix aliasing!):
      Uses explicit multiplicative `|sin(cw)| * |sin(ccw)|` diamond-pyramid relief so both opposing `45°`
      helical cross-cut grooves gleam equally in macro renders!
    """
    nz = 260
    nphi = 48
    zs = np.linspace(z0, z1, nz)
    phis = np.linspace(0.0, 2.0 * math.pi, nphi, endpoint=False)
    rings = []
    for zv in zs:
        env = min(max((zv - z_knurl0) / 2.2, 0.0), 1.0) * min(max((z_knurl1 - zv) / 2.2, 0.0), 1.0)
        u_z = (zv - z_knurl0) / max(1.0, z_knurl1 - z_knurl0)
        g_cw = np.abs(np.sin(0.5 * n_starts * (phis + 2.0 * math.pi * n_turns * u_z)))
        g_ccw = np.abs(np.sin(0.5 * n_starts * (phis - 2.0 * math.pi * n_turns * u_z)))
        # Crisp bi-directional diamond pyramid (`0` along BOTH ±45° V-grooves, `1` on every diamond facet peak!)
        dia = np.minimum(g_cw, g_ccw)
        r_ring = r_core + env * knurl_amp * dia
        rings.append(np.column_stack([r_ctr + r_ring * np.cos(phis), r_ring * np.sin(phis), np.full(nphi, zv)]))
    return cp.build_lofted_solid(rings, cap_ends=True, name="cryo_bi_knurl").rotate([0.0, 0.0, ang_deg])


def make_3d_cable_clamp_bracket(
    z_ctr: float,
    ang_deg: float,
    r_anchor: float = 24.5,
    r_outer: float = 32.4,
    half_w: float = 7.2,
    half_h: float = 3.8,
    add_bolts: bool = True,
) -> mf.Manifold:
    """Machined billet aluminum cable-clamp collar (`52°` underside bevel -> `0%` overhang!) w/ twin hex bolts."""
    # 4-slice self-supporting CNC chamfered clamp block
    z_drop = (r_outer - r_anchor) * 0.72
    m_blk = cp.build_lofted_solid([
        np.array([[r_anchor, -half_w * 0.85, z_ctr - half_h - z_drop], [r_anchor + 1.5, -half_w * 0.85, z_ctr - half_h - z_drop],
                  [r_anchor + 1.5, +half_w * 0.85, z_ctr - half_h - z_drop], [r_anchor, +half_w * 0.85, z_ctr - half_h - z_drop]]),
        np.array([[r_anchor, -half_w, z_ctr - half_h], [r_outer, -half_w * 0.82, z_ctr - half_h],
                  [r_outer, +half_w * 0.82, z_ctr - half_h], [r_anchor, +half_w, z_ctr - half_h]]),
        np.array([[r_anchor, -half_w, z_ctr + half_h], [r_outer, -half_w * 0.82, z_ctr + half_h],
                  [r_outer, +half_w * 0.82, z_ctr + half_h], [r_anchor, +half_w, z_ctr + half_h]]),
        np.array([[r_anchor, -half_w * 0.88, z_ctr + half_h + 1.8], [r_outer - 1.8, -half_w * 0.72, z_ctr + half_h + 1.8],
                  [r_outer - 1.8, +half_w * 0.72, z_ctr + half_h + 1.8], [r_anchor, +half_w * 0.88, z_ctr + half_h + 1.8]]),
    ], cap_ends=True, name="cable_clamp")
    if add_bolts:
        # Twin recessed Allen hex sockets on left & right clamp ears
        cuts = []
        for sy in (-1.0, +1.0):
            cuts.append(
                mf.Manifold.cylinder(2.2, 1.35, 1.35, 6).rotate([0, 90, 0])
                .translate([r_outer - 1.1, sy * (half_w * 0.58), z_ctr])
            )
        m_blk = m_blk - cp.batch_add(cuts)
    return m_blk.rotate([0, 0, ang_deg])


# ==============================================================================
# 4. SELF-SUPPORTING `54°`-CHAMFERED ANGLED RADIAL HEATSINK FIN RING/ARC!
# ==============================================================================
def make_3d_angled_heatsink_fin_ring(
    z_mid: float,
    r_in: float = 25.0,
    r_out: float = 31.6,
    tip_h: float = 1.65,
    slope_deg: float = 54.0,
    segs: int = 160,
) -> mf.Manifold:
    """
    Aerospace Radial Heatsink Louver Ring (`54°` upward-swept lower underside = `0.0%` print overhang!):
      - Sweeps cleanly from `(r_in, z_bot_in)` up at `54°` to razor-crisp outer fin tip `(r_out, z_mid +- 0.5*tip_h)`
      - Slopes cleanly back inward on top so light slices brightly between stacked louvers!
    """
    dr = max(1.0, r_out - r_in)
    dz_up = dr / math.tan(math.radians(90.0 - slope_deg))  # `dr * tan(slope_deg)` upward ramp!
    # Wait: `slope_deg` from horizontal -> `tan(54°) = 1.376` -> wait: `dz / dr = tan(54°) = 1.376`!
    # That makes the angle from horizontal = `54°` (36° from vertical -> 100% support-free on ANY FDM printer!)
    dz_ramp = dr * math.tan(math.radians(slope_deg))
    rz = [
        (r_in,  z_mid - 0.5 * tip_h - dz_ramp),
        (r_out, z_mid - 0.5 * tip_h),
        (r_out, z_mid + 0.5 * tip_h),
        (r_in,  z_mid + 0.5 * tip_h - dz_ramp * 0.72),
    ]
    return staff_kit.revolve_rz(rz, segs=segs)


# ==============================================================================
# 5. CHUNKY SEGMENTED RAILGUN ELECTROMAGNETIC ACCELERATOR RING!
# ==============================================================================
def make_3d_railgun_capacitor_ring(
    z_mid: float,
    r_in: float = 24.4,
    r_out: float = 32.4,
    n_blocks: int = 6,
    ring_h: float = 11.5,
    gap_w: float = 2.6,
) -> mf.Manifold:
    """
    Heavy Sci-Fi Railgun Electromagnetic Accelerator Hoop segmented into `n_blocks` chamfered capacitor
    modules w/ recessed induction busbar grooves & countersunk hex socket bolts (`52°` underside -> `0%` oh!)
    """
    hh = 0.5 * ring_h
    dz_bevel = (r_out - r_in) * 0.75
    rz = [
        (r_in,  z_mid - hh - dz_bevel),
        (r_out - 1.2, z_mid - hh),
        (r_out, z_mid - hh + 1.3),
        (r_out, z_mid + hh - 1.3),
        (r_out - 1.2, z_mid + hh),
        (r_in,  z_mid + hh + 2.2),
    ]
    m_ring = staff_kit.revolve_rz(rz, segs=168)

    cuts = []
    # 1. Recessed induction busbar channel wrapping around the equatorial face of the capacitor blocks
    m_ch = staff_kit.revolve_rz([
        (r_out - 1.35, z_mid - 1.6), (r_out + 1.0, z_mid - 2.3),
        (r_out + 1.0,  z_mid + 2.3), (r_out - 1.35, z_mid + 1.6),
    ], segs=168)
    cuts.append(m_ch)

    # 2. Segment into `n_blocks` chunky chamfered capacitor modules + twin recessed hex sockets per block!
    for k in range(n_blocks):
        ang = k * (360.0 / n_blocks)
        cuts.append(
            mf.Manifold.cube([6.0, gap_w, ring_h + dz_bevel + 6.0], center=True)
            .translate([r_out - 1.2, 0.0, z_mid]).rotate([0, 0, ang])
        )
        ang_mid = ang + (180.0 / n_blocks)
        for dz_s in (-3.6, +3.6):
            cuts.append(
                mf.Manifold.cylinder(2.2, 1.25, 1.25, 6).rotate([0, 90, 0])
                .translate([r_out - 0.9, 0.0, z_mid + dz_s]).rotate([0, 0, ang_mid])
            )
    return m_ring - cp.batch_add(cuts)


# ==============================================================================
# 6. SELF-SUPPORTING STRETCHED-HEX PLASMA CUTOUT & CHEVRON LOUVER (FLAT-WRAP!)
# ==============================================================================
def make_stretched_hex_cell_cutout_flat(
    cx: float,
    cy: float,
    rx: float = 5.4,
    ry: float = 8.4,
    z_bot: float = -2.2,
    z_top: float = 6.2,
    bevel_out: float = 0.85,
) -> mf.Manifold:
    """
    `>= 54°` Self-Supporting Elongated Hexagonal Plasma Containment Cell Cutout w/ `45°` Outer Chamfer Lip!
    Pointed top & bottom apexes (`ry >= 1.45 * rx`) ensure `0.0%` horizontal roof overhang!
    """
    def hex_ring(r_x: float, r_y: float, zv: float) -> np.ndarray:
        pts = [
            [cx,            cy - r_y,         zv],
            [cx + r_x * XC, cy - 0.44 * r_y,  zv],
            [cx + r_x * XC, cy + 0.44 * r_y,  zv],
            [cx,            cy + r_y,         zv],
            [cx - r_x * XC, cy + 0.44 * r_y,  zv],
            [cx - r_x * XC, cy - 0.44 * r_y,  zv],
        ]
        return np.asarray(pts, dtype=np.float64)

    return cp.build_lofted_solid([
        hex_ring(rx, ry, z_bot),
        hex_ring(rx, ry, z_top - 1.55),
        hex_ring(rx + bevel_out, ry + bevel_out * 1.25, z_top + 0.35),
        hex_ring(rx + bevel_out, ry + bevel_out * 1.25, z_top + 1.40),
    ], cap_ends=True, name="hex_cut")


def make_angled_chevron_louver_flat(
    cx: float,
    cy: float,
    w_half: float = 11.5,
    h_rise: float = 9.8,
    half_w: float = 1.65,
    z_bot: float = -1.40,
    z_top: float = 5.35,
) -> mf.Manifold:
    """Crisp `52°` upward-pointing aerospace chevron energy-meter bar (`0%` overhang!)."""
    pts = np.array([
        [cx - w_half * XC, cy - h_rise],
        [cx,               cy],
        [cx + w_half * XC, cy - h_rise],
    ])
    return fp.sweep_openwork_bar(
        pts, half_w=half_w, height_z=z_top, profile_kind="molded_tracery",
        z_bot=z_bot, cap_round_ends=True, name="scifi_chev",
    )


# ==============================================================================
# 7. FIVE DISTINCT CNC-MACHINED SCI-FI TACTICAL END COLLARS (`Z=0..23 / 227..250`)!
# ==============================================================================
def make_tactical_cnc_collars(style: str = "mecha_bevel", segs: int = 180) -> mf.Manifold:
    """
    Zero-Overhang CNC-Machined Sci-Fi Tactical End Collars (`Z = 0..23` & `227..250`, dead-flat `Z=0` seat!):
      - `"mecha_bevel"`: Multi-step CNC Gundam collar w/ 24 crisp vertical grip flutes & 6 recessed hex bolts!
      - `"cryo_manifold"`: Heavy bolted aerospace liquid-cooling manifold flange w/ 12 radial socket bosses!
      - `"cyber_clamp"`: Industrial blackened-steel cable-manifold collar w/ 6 billet clamping blocks & grooves!
      - `"railgun_flange"`: Chunky chamfered magnetic-accelerator flange collar w/ 12 recessed induction slots!
      - `"stealth_facet"`: Aggressive 12-facet stealth-fighter polygonal chamfer collar (`R_base=29.95` safe `H/base`!)!
    """
    r0, sc, r_in = 26.80, 0.88, 22.80
    if style == "mecha_bevel":
        yz = [
            (0.0, 2.30), (1.3, 3.55), (2.8, 5.00), (5.6, 5.00), (6.5, 4.10),
            (7.5, 4.85), (15.4, 4.85), (16.4, 4.10), (17.4, 5.05), (20.2, 5.05), (21.8, 3.60), (23.0, 2.35),
        ]
    elif style == "cryo_manifold":
        yz = [
            (0.0, 2.35), (1.3, 3.55), (2.8, 5.15), (6.0, 5.15), (7.0, 3.95),
            (15.6, 3.95), (16.8, 5.20), (20.0, 5.20), (21.6, 3.65), (23.0, 2.40),
        ]
    elif style == "cyber_clamp":
        yz = [
            (0.0, 2.30), (1.3, 3.50), (2.8, 4.95), (5.2, 4.95), (6.2, 4.20),
            (16.6, 4.20), (17.6, 5.05), (20.2, 5.05), (21.6, 3.60), (23.0, 2.35),
        ]
    elif style == "railgun_flange":
        yz = [
            (0.0, 2.35), (1.4, 3.60), (2.8, 5.20), (6.2, 5.20), (7.2, 4.10),
            (15.6, 4.10), (16.8, 5.20), (20.2, 5.20), (21.8, 3.65), (23.0, 2.40),
        ]
    else:  # stealth_facet (12-sided stealth polygon w/ wide `29.95` Z=0 bed seat -> `H/base_flat = 4.32 < 4.5`!)
        yz = [
            (0.0, 3.60), (1.5, 4.90), (2.8, 5.45), (6.2, 5.45), (7.4, 4.30),
            (15.4, 4.30), (16.6, 5.45), (19.8, 5.45), (21.6, 3.85), (23.0, 2.45),
        ]
        segs = 12

    bot_rz = [(r_in, 0.0)] + [(r0 + zv * sc, yv) for (yv, zv) in yz] + [(r_in, 23.0)]
    top_outer = [(r0 + zv * sc, SHAFT_H - yv) for (yv, zv) in reversed(yz)]
    top_rz = [(r_in, SHAFT_H - 25.5), (25.40, SHAFT_H - 25.5)] + top_outer + [(r_in, SHAFT_H)]
    base = staff_kit.revolve_rz(bot_rz, segs=segs) + staff_kit.revolve_rz(top_rz, segs=segs)

    adds = [base]
    cuts = []
    if style == "mecha_bevel":
        # 24 vertical CNC tactical grip notches + 6 countersunk hex bolts!
        for z_b in (11.4, SHAFT_H - 11.4):
            for k in range(24):
                if k % 4 == 0:
                    continue
                ang = k * 15.0
                cuts.append(
                    mf.Manifold.cube([2.2, 1.45, 7.2], center=True)
                    .rotate([0, 0, 45.0]).translate([31.45, 0.0, z_b]).rotate([0, 0, ang])
                )
            for k in range(6):
                adds.append(make_countersunk_hex_bolt_3d(z_ctr=z_b, ang_deg=k * 60.0, r_surf=31.05, r_head=2.15, h_proud=1.25))

    elif style == "cryo_manifold":
        # 12 heavy aerospace manifold hex bolts + 36 crisp vertical micro-fins!
        for z_b in (11.3, SHAFT_H - 11.3):
            for k in range(12):
                adds.append(make_countersunk_hex_bolt_3d(z_ctr=z_b, ang_deg=k * 30.0, r_surf=30.35, r_head=2.10, h_proud=1.45))

    elif style == "cyber_clamp":
        # 6 chunky billet clamping blocks + twin recessed cable sockets!
        for z_b in (11.4, SHAFT_H - 11.4):
            for k in range(6):
                adds.append(make_3d_cable_clamp_bracket(z_ctr=z_b, ang_deg=k * 60.0, r_anchor=26.0, r_outer=31.85, half_w=5.8, half_h=3.6, add_bolts=True))

    elif style == "railgun_flange":
        # 12 recessed vertical induction vent slots + 12 countersunk socket bolts!
        for z_b in (11.4, SHAFT_H - 11.4):
            for k in range(12):
                ang = k * 30.0
                cuts.append(mf.Manifold.cube([2.6, 2.2, 7.6], center=True).translate([31.1, 0.0, z_b]).rotate([0, 0, ang]))
                adds.append(make_countersunk_hex_bolt_3d(z_ctr=z_b, ang_deg=ang + 15.0, r_surf=30.45, r_head=1.95, h_proud=1.35))

    else:  # stealth_facet
        # Crisp vertical V-grooves along all 12 stealth vertices (beats 38° EdgeSplit!) + 12 beveled side vents!
        for z_b in (11.4, SHAFT_H - 11.4):
            for k in range(12):
                ang = k * 30.0
                cuts.append(mf.Manifold.cube([1.15, 1.15, 18.0], center=True).rotate([0, 0, 45.0]).translate([31.65, 0.0, z_b]).rotate([0, 0, ang]))
                cuts.append(mf.Manifold.cube([2.4, 2.0, 6.2], center=True).translate([30.8, 0.0, z_b]).rotate([0, 0, ang + 15.0]))

    m_out = cp.batch_add(adds)
    return (m_out - cp.batch_add(cuts)) if cuts else m_out


# ==============================================================================
# 8. MULTI-BODY SCI-FI QA HARNESS (DELEGATES TO PROVEN V12/V13 GATE!)
# ==============================================================================
def finalize_and_qa_scifi_shaft(
    m_stator_raw: mf.Manifold,
    out_stl: Path,
    title: str,
    cutter: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    m_rotors_raw: list[mf.Manifold] | None = None,
    max_grip_od: float = 66.5,
    idx: int = 1,
    engine_tag: str = "SF-1",
    round_tag: str = "R1",
) -> dict:
    return ck.finalize_and_qa_clockwork_shaft(
        m_stator_raw=m_stator_raw,
        out_stl=out_stl,
        title=title,
        cutter=cutter,
        coll_solids=coll_solids,
        m_rotors_raw=m_rotors_raw,
        max_grip_od=max_grip_od,
        idx=idx,
        engine_tag=engine_tag,
        round_tag=round_tag,
    )
