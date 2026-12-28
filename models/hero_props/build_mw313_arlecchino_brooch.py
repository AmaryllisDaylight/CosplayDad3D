#!/usr/bin/env python3
"""
MW_313 — Arlecchino Chest Center Brooch (Genshin Impact) | Exact C2 (180-Deg) Symmetry
=======================================================================================
AutoLab Parametric 3D CAD Sculptor (100% analytical `manifold3d` spline lofts + faceted
jewelry prisms + grounded asymmetric rolled gothic bezels + Tier-3 overlapping forged
flame plates + zero-support rounded-capsule 32.5 mm bar-pin bay & 4 stitch tunnels).

Canonical Symmetry (Verified across Cults3D `silvveri`, MakerWorld `IMlambo`, & official art):
  - EXACT C2 (`180-degree rotational`) symmetry around `(0, 0)`:
      * Upper-Right wide flame wing  <-- rot180 --> Lower-Left wide flame wing
      * Lower-Right steep flame tail <-- rot180 --> Upper-Left steep flame tail
      * North 4-facet spearhead      <-- rot180 --> South 4-facet spearhead
      * East 4-facet spearhead       <-- rot180 --> West 4-facet spearhead
  - Crisp 4-pointed faceted crimson center diamond gem (`<>`) inside a sculpted 4-point
    gothic star bezel collar with a `0.65 mm` recessed jeweler paint-border seam.
  - Scale: ~121 mm tall x ~113 mm wide (~4.75 in tall, teen/adult cosplay scale).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.labs.autolab import AutoLabSession

REPO_ROOT = find_workspace_root()
if str(REPO_ROOT / "scripts" / "franchises") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts" / "franchises"))
from genshin_hardware_primitives import (
    apply_recessed_stitch_tunnel,
    build_sculpted_ribbon_mm,
    clip_flat_back,
    make_prism_from_rings,
    manifold_from_verts_tris,
    smoothstep,
    union_all,
)

MW_DIR = find_drive_root() / "04_MakerWorld_Models" / "MW_313_Genshin_Arlecchino_Chest_Brooch"
AUTOLAB_DIR = MW_DIR / "AutoLab"
CONCEPT_IMG = AUTOLAB_DIR / "01_concept_C2_symmetric_0deg.png"

REF_CX = 111.0
REF_CY = 105.0
# Exact C2 vertical span: dy = [-86.5 .. +86.5] -> 173.0 px total height!
REF_SPAN_PX = 173.0


def make_scaler(target_h_mm: float = 121.0):
    scale = float(target_h_mm) / REF_SPAN_PX

    def p2m(px_x: float, px_y: float) -> Tuple[float, float]:
        return ((float(px_x) - REF_CX) * scale, (REF_CY - float(px_y)) * scale)

    def pts_p2m(pts_px: Sequence[Tuple[float, float]]) -> np.ndarray:
        return np.asarray([p2m(x, y) for (x, y) in pts_px], dtype=np.float64)

    return scale, p2m, pts_p2m


def ensure_ccw(pts: np.ndarray) -> np.ndarray:
    pts = np.asarray(pts, dtype=np.float64)
    x, y = pts[:, 0], pts[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return pts[::-1].copy() if area2 < 0.0 else pts


def subdivide_polygon(pts: np.ndarray, n_sub: int = 8) -> np.ndarray:
    pts = np.asarray(pts, dtype=np.float64)
    out = []
    N = len(pts)
    for i in range(N):
        p0 = pts[i]
        p1 = pts[(i + 1) % N]
        for k in range(n_sub):
            t = k / float(n_sub)
            out.append((1.0 - t) * p0 + t * p1)
    return np.asarray(out, dtype=np.float64)


# ---------------------------------------------------------------------------
# 1. Sleek Rounded-Capsule 45-Deg Chamfered 32.5 mm Bar-Pin Bay
# ---------------------------------------------------------------------------
def make_capsule_ring(half_len: float, half_w: float, n_arc: int = 10) -> np.ndarray:
    r = max(0.35, float(half_w))
    c_off = max(0.25, float(half_len) - r)
    pts = []
    for a in np.linspace(-0.5 * math.pi, 0.5 * math.pi, n_arc):
        pts.append([c_off + r * math.cos(a), r * math.sin(a)])
    for t in (0.33, 0.67):
        pts.append([c_off * (1.0 - 2.0 * t), r])
    for a in np.linspace(0.5 * math.pi, 1.5 * math.pi, n_arc):
        pts.append([-c_off + r * math.cos(a), r * math.sin(a)])
    for t in (0.33, 0.67):
        pts.append([-c_off * (1.0 - 2.0 * t), -r])
    return ensure_ccw(np.asarray(pts, dtype=np.float64))


def apply_sleek_capsule_pin_bay(
    m: mf.Manifold,
    cx: float,
    cy: float,
    length: float = 32.5,
    width: float = 5.6,
    wall_depth: float = 1.55,
    roof_rise: float = 1.30,
    entry_chamfer: float = 0.40,
) -> mf.Manifold:
    hw = 0.5 * width
    hl = 0.5 * length
    r_cham = make_capsule_ring(hl + entry_chamfer, hw + entry_chamfer)
    r_wall = make_capsule_ring(hl, hw)
    r_top = make_capsule_ring(max(1.2, hl - roof_rise), max(0.45, hw - roof_rise))
    z_top = wall_depth + roof_rise
    bay = make_prism_from_rings(
        rings_xy=[r_cham, r_cham, r_wall, r_wall, r_top],
        rings_z=[-0.4, 0.0, entry_chamfer, wall_depth, z_top],
        close_bot_pt=[0.0, 0.0, -0.4],
        close_top_pt=[0.0, 0.0, z_top],
        name="sleek_capsule_pin_bay",
    )
    return m - bay.translate([cx, cy, 0.0])


# ---------------------------------------------------------------------------
# 2. Rolled Multi-Ring Gothic Bezel Frame
# ---------------------------------------------------------------------------
def make_rolled_bezel_ring(
    rings_xy: List[np.ndarray],
    rings_z: List[np.ndarray | float],
    name: str = "rolled_bezel",
) -> mf.Manifold:
    K = len(rings_xy)
    N = len(rings_xy[0])
    z_arrs = [
        np.full(N, float(z), dtype=np.float64) if np.ndim(z) == 0 else np.asarray(z, dtype=np.float64)
        for z in rings_z
    ]
    verts = np.zeros((N * K, 3), dtype=np.float64)
    for k in range(N):
        b = k * K
        for p in range(K):
            verts[b + p, 0] = rings_xy[p][k, 0]
            verts[b + p, 1] = rings_xy[p][k, 1]
            verts[b + p, 2] = z_arrs[p][k]

    tris = []
    for k in range(N):
        kn = (k + 1) % N
        b0 = k * K
        b1 = kn * K
        for p in range(K):
            pn = (p + 1) % K
            v00, v01 = b0 + p, b0 + pn
            v10, v11 = b1 + p, b1 + pn
            tris.append((v00, v10, v11))
            tris.append((v00, v11, v01))

    return manifold_from_verts_tris(verts, np.asarray(tris), name=name)


# ---------------------------------------------------------------------------
# 3. Soaring High-Crown 4-Facet Cardinal Gothic Spearheads
# ---------------------------------------------------------------------------
def make_soaring_faceted_spearhead(
    tip_px: Tuple[float, float],
    sh_a_px: Tuple[float, float],
    sh_b_px: Tuple[float, float],
    inner_px: Tuple[float, float],
    p2m,
    z_base: float = 0.0,
    z_rim_bot: float = 3.1,
    z_rim_step: float = 5.4,
    z_girdle: float = 7.6,
    z_peak: float = 14.6,
    z_tip: float = 3.5,
    z_inner_top: float = 6.0,
    rim_inset_frac: float = 0.095,
    n_edge_sub: int = 10,
    name: str = "cardinal_spearhead",
) -> mf.Manifold:
    p_tip = np.asarray(p2m(*tip_px), dtype=np.float64)
    p_a = np.asarray(p2m(*sh_a_px), dtype=np.float64)
    p_b = np.asarray(p2m(*sh_b_px), dtype=np.float64)
    p_in = np.asarray(p2m(*inner_px), dtype=np.float64)
    p_mid = 0.5 * (p_a + p_b)
    ring4_outer = ensure_ccw(np.vstack([p_tip, p_a, p_in, p_b]))

    def _interp_z_on_sub(z_t: float, z_sh: float, z_i: float) -> np.ndarray:
        z4 = np.zeros(4, dtype=np.float64)
        for idx, pt in enumerate(ring4_outer):
            if np.linalg.norm(pt - p_tip) < 1e-4:
                z4[idx] = z_t
            elif np.linalg.norm(pt - p_in) < 1e-4:
                z4[idx] = z_i
            else:
                z4[idx] = z_sh
        out = []
        for i in range(4):
            za, zb = z4[i], z4[(i + 1) % 4]
            for k in range(n_edge_sub):
                t = k / float(n_edge_sub)
                out.append((1.0 - t) * za + t * zb)
        return np.asarray(out, dtype=np.float64)

    def _inset_sub(frac_sh: float, frac_ends: float) -> np.ndarray:
        r4 = np.zeros_like(ring4_outer)
        for idx, pt in enumerate(ring4_outer):
            is_end = (np.linalg.norm(pt - p_tip) < 1e-4) or (np.linalg.norm(pt - p_in) < 1e-4)
            f = frac_ends if is_end else frac_sh
            r4[idx] = p_mid + (1.0 - f) * (pt - p_mid)
        return subdivide_polygon(r4, n_sub=n_edge_sub)

    ring_base = subdivide_polygon(ring4_outer, n_sub=n_edge_sub)
    ring_draft = _inset_sub(0.042, 0.020)
    ring_rim_in = _inset_sub(rim_inset_frac, rim_inset_frac * 0.65)
    ring_facet_start = _inset_sub(rim_inset_frac + 0.045, (rim_inset_frac + 0.045) * 0.68)
    ring_facet_mid = _inset_sub(0.55, 0.55)

    N_tot = len(ring_base)
    z_gird_arr = _interp_z_on_sub(z_tip + 0.85, z_girdle, z_inner_top + 0.85)
    z_mid_arr = 0.5 * (z_gird_arr + z_peak)

    return make_prism_from_rings(
        rings_xy=[ring_base, ring_base, ring_draft, ring_rim_in, ring_facet_start, ring_facet_mid],
        rings_z=[
            np.full(N_tot, z_base),
            _interp_z_on_sub(z_tip - 0.8, z_rim_bot, z_inner_top - 1.5),
            _interp_z_on_sub(z_tip, z_rim_step, z_inner_top),
            _interp_z_on_sub(z_tip - 0.15, z_rim_step - 0.35, z_inner_top - 0.25),
            z_gird_arr,
            z_mid_arr,
        ],
        close_bot_pt=[float(p_mid[0]), float(p_mid[1]), z_base],
        close_top_pt=[float(p_mid[0]), float(p_mid[1]), z_peak],
        name=name,
    )


# ---------------------------------------------------------------------------
# 4. Grounded Asymmetric Rolled Gothic Bezels + Plump Marquise Cabochons
# ---------------------------------------------------------------------------
def make_asymmetric_rolled_marquise_gem(
    p_inner_px: Tuple[float, float],
    p_outer_px: Tuple[float, float],
    half_width_px: float,
    scale: float,
    p2m,
    outer_arch_side: float = 1.0,
    z_bezel_base: float = 0.0,
    z_bezel_outer: float = 7.6,
    z_bezel_crown: float = 12.0,
    bezel_wall_mm: float = 2.05,
    seam_w_mm: float = 0.65,
    seam_floor_z: float = 7.8,
    z_gem_girdle: float = 9.6,
    z_gem_peak: float = 15.2,
    n_u: int = 44,
    n_rings: int = 12,
    asymmetry_bulge: float = 0.05,
    name: str = "marquise_gem",
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    p0 = np.asarray(p2m(*p_inner_px), dtype=np.float64)
    p1 = np.asarray(p2m(*p_outer_px), dtype=np.float64)
    center = 0.5 * (p0 + p1)
    axis = p1 - p0
    half_len = 0.5 * float(np.linalg.norm(axis))
    u_hat = axis / max(1e-9, 2.0 * half_len)
    v_hat = np.array([-u_hat[1], u_hat[0]], dtype=np.float64)
    hw = float(half_width_px) * scale

    t = np.linspace(0.0, 2.0 * math.pi, n_u, endpoint=False)
    ct = np.cos(t)
    st = np.sin(t)
    bulge = 1.0 + asymmetry_bulge * ct

    def _mring(rad_l: float, rad_w: float) -> np.ndarray:
        lx = rad_l * ct
        ly = rad_w * np.sign(st) * (np.abs(st) ** 1.16) * bulge
        return ensure_ccw(center[None, :] + lx[:, None] * u_hat[None, :] + ly[:, None] * v_hat[None, :])

    base_ring = _mring(half_len, hw)
    rings_xy = [base_ring, center[None, :] + 0.965 * (base_ring - center[None, :])]
    rings_z = [z_bezel_base, z_gem_girdle]
    dome_h = z_gem_peak - z_gem_girdle
    for k in range(1, n_rings):
        frac = k / float(n_rings)
        ang = frac * (0.5 * math.pi)
        r_s = max(0.055, math.cos(ang)) * 0.965
        z_k = z_gem_girdle + dome_h * (math.sin(ang) ** 0.82)
        rings_xy.append(center[None, :] + r_s * (base_ring - center[None, :]))
        rings_z.append(z_k)

    gem = make_prism_from_rings(
        rings_xy=rings_xy,
        rings_z=rings_z,
        close_bot_pt=[float(center[0]), float(center[1]), z_bezel_base],
        close_top_pt=[float(center[0]), float(center[1]), z_gem_peak],
        name=name,
    )

    ring_g_bot = _mring(half_len + 0.20 * seam_w_mm, hw + 0.20 * seam_w_mm)
    ring_g_mid = _mring(half_len + 1.02 * seam_w_mm, hw + 1.02 * seam_w_mm)
    ring_g_top = _mring(half_len + 1.22 * seam_w_mm, hw + 1.22 * seam_w_mm)
    groove = make_prism_from_rings(
        rings_xy=[ring_g_bot, ring_g_mid, ring_g_top],
        rings_z=[seam_floor_z, z_bezel_crown + 1.6, z_gem_peak + 4.0],
        close_bot_pt=[float(center[0]), float(center[1]), seam_floor_z],
        close_top_pt=[float(center[0]), float(center[1]), z_gem_peak + 4.0],
        name=f"{name}_seam",
    )

    r_in_bot = _mring(half_len + 0.20 * seam_w_mm, hw + 0.20 * seam_w_mm)
    r_in_lip = _mring(half_len + 0.92 * seam_w_mm, hw + 0.92 * seam_w_mm)
    r_cr_in = _mring(half_len + seam_w_mm + 0.26 * bezel_wall_mm, hw + seam_w_mm + 0.26 * bezel_wall_mm)
    r_cr_pk = _mring(half_len + seam_w_mm + 0.52 * bezel_wall_mm, hw + seam_w_mm + 0.52 * bezel_wall_mm)
    r_cr_out = _mring(half_len + seam_w_mm + 0.80 * bezel_wall_mm, hw + seam_w_mm + 0.80 * bezel_wall_mm)
    r_out_lip = _mring(half_len + seam_w_mm + 1.04 * bezel_wall_mm, hw + seam_w_mm + 1.00 * bezel_wall_mm)

    rel_u = (r_cr_pk - center[None, :]) @ u_hat / max(half_len, 1.0)
    rel_v = (r_cr_pk - center[None, :]) @ v_hat / max(hw, 1.0)
    arch_boost = 1.0 + 0.14 * np.clip(outer_arch_side * rel_v, 0.0, 1.0)
    tip_blend = 1.0 - 0.10 * np.clip((rel_u - 0.35) / 0.65, 0.0, 1.0)
    zc = z_bezel_crown * arch_boost * tip_blend

    bezel = make_rolled_bezel_ring(
        rings_xy=[r_out_lip, r_out_lip, r_cr_out, r_cr_pk, r_cr_in, r_in_lip, r_in_bot],
        rings_z=[
            z_bezel_base,
            z_bezel_outer,
            zc - 0.95,
            zc,
            zc - 0.55,
            seam_floor_z + 1.1,
            z_bezel_base,
        ],
        name=f"{name}_rolled_bezel",
    )
    return bezel, gem, groove


# ---------------------------------------------------------------------------
# 5. Canonical 4-Pointed Faceted Crimson Center Diamond Hub (Matches silvveri & Official Art!)
# ---------------------------------------------------------------------------
def make_center_star_diamond_hub(
    gem_rx: float = 4.2,
    gem_ry: float = 4.6,
    bezel_pad: float = 2.05,
    z_bezel_crown: float = 13.4,
    z_gem_girdle: float = 12.6,
    z_gem_peak: float = 17.4,
    seam_w_mm: float = 0.65,
    seam_floor_z: float = 9.2,
    n_seg: int = 40,
    sharp_star: bool = False,
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build Arlecchino's canonical 4-pointed faceted crimson cushion/star diamond (`<>`)
    seated cleanly inside a sculpted 4-pointed gothic dark-metal bezel collar + crisp
    `0.65 mm` paint-border V-seam!
    """
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)

    # Superellipse exponent p = 1.30 -> crisp 4-pointed faceted gothic diamond/lozenge (`<>`)
    # with subtly rounded-convex cheeks (zero harsh pixel corners, super authentic to Arlecchino!)
    def _star_ring(rx: float, ry: float, p_exp: float = 1.28) -> np.ndarray:
        x = rx * np.sign(ca) * (np.abs(ca) ** p_exp)
        y = ry * np.sign(sa) * (np.abs(sa) ** p_exp)
        return ensure_ccw(np.column_stack([x, y]))

    # 1. Faceted 4-point crimson center diamond star (`<>`) — razor-crisp tight gothic calyx!
    p_gem = 1.62 if sharp_star else 1.32
    r_g0 = _star_ring(gem_rx, gem_ry, p_exp=p_gem)
    r_g1 = _star_ring(gem_rx * 0.96, gem_ry * 0.96, p_exp=p_gem)
    r_g2 = _star_ring(gem_rx * 0.50, gem_ry * 0.50, p_exp=p_gem + 0.08)
    r_table = _star_ring(gem_rx * 0.10, gem_ry * 0.10, p_exp=p_gem + 0.08)
    gem = make_prism_from_rings(
        rings_xy=[r_g0, r_g1, r_g2, r_table],
        rings_z=[0.0, z_gem_girdle, z_gem_girdle + 0.58 * (z_gem_peak - z_gem_girdle), z_gem_peak],
        close_bot_pt=[0.0, 0.0, 0.0],
        close_top_pt=[0.0, 0.0, z_gem_peak + 0.30],
        name="center_diamond_ruby",
    )

    # 2. Refined `0.55 mm` jeweler paint-border V-seam hugging the tight 4-point star outline
    groove = make_prism_from_rings(
        rings_xy=[
            _star_ring(gem_rx + 0.16 * seam_w_mm, gem_ry + 0.16 * seam_w_mm, p_exp=p_gem - 0.02),
            _star_ring(gem_rx + 1.00 * seam_w_mm, gem_ry + 1.00 * seam_w_mm, p_exp=p_gem - 0.05),
            _star_ring(gem_rx + 1.20 * seam_w_mm, gem_ry + 1.20 * seam_w_mm, p_exp=p_gem - 0.05),
        ],
        rings_z=[seam_floor_z, z_bezel_crown + 1.8, z_gem_peak + 4.0],
        close_bot_pt=[0.0, 0.0, seam_floor_z],
        close_top_pt=[0.0, 0.0, z_gem_peak + 4.0],
        name="center_diamond_seam",
    )

    # 3. Ultra-sleek razor-tapered 4-pointed star bezel collar (NO chunky cushion pillow!)
    p_bz = 1.56 if sharp_star else 1.22
    r_in = _star_ring(gem_rx + 0.16 * seam_w_mm, gem_ry + 0.16 * seam_w_mm, p_exp=p_gem - 0.02)
    r_lip = _star_ring(gem_rx + 0.90 * seam_w_mm, gem_ry + 0.90 * seam_w_mm, p_exp=p_gem - 0.05)
    r_ci = _star_ring(gem_rx + seam_w_mm + 0.25 * bezel_pad, gem_ry + seam_w_mm + 0.25 * bezel_pad, p_exp=p_bz)
    r_cp = _star_ring(gem_rx + seam_w_mm + 0.52 * bezel_pad, gem_ry + seam_w_mm + 0.52 * bezel_pad, p_exp=p_bz - 0.03)
    r_co = _star_ring(gem_rx + seam_w_mm + 0.80 * bezel_pad, gem_ry + seam_w_mm + 0.80 * bezel_pad, p_exp=p_bz - 0.06)
    r_out = _star_ring(gem_rx + seam_w_mm + 1.06 * bezel_pad, gem_ry + seam_w_mm + 1.06 * bezel_pad, p_exp=p_bz - 0.08)

    bezel = make_rolled_bezel_ring(
        rings_xy=[r_out, r_out, r_co, r_cp, r_ci, r_lip, r_in],
        rings_z=[0.0, z_bezel_crown - 3.6, z_bezel_crown - 0.9, z_bezel_crown, z_bezel_crown - 0.6, seam_floor_z + 1.1, 0.0],
        name="center_star_bezel",
    )
    return bezel, gem, groove


# ---------------------------------------------------------------------------
# 6. Two-Tier Overlapping Forged Gothic Plume Blade Profiles
# ---------------------------------------------------------------------------
def make_under_blade_profile(
    z_hub: float = 9.0,
    z_mid: float = 8.2,
    z_tip: float = 3.5,
    ridge_u_start: float = 0.50,
    ridge_u_end: float = 0.45,
):
    def _profile(s: float, u: np.ndarray, w: float) -> np.ndarray:
        z_crest = (
            z_hub * (1.0 - smoothstep(0.0, 0.45, s))
            + z_mid * (smoothstep(0.0, 0.32, s) - smoothstep(0.54, 0.96, s))
            + z_tip * smoothstep(0.56, 1.0, s)
        )
        z_edge = 3.0 * (1.0 - smoothstep(0.30, 1.0, s)) + 1.80 * smoothstep(0.30, 1.0, s)
        u_r = ridge_u_start + (ridge_u_end - ridge_u_start) * smoothstep(0.15, 0.95, s)
        left_t = np.clip(u / max(u_r, 1e-4), 0.0, 1.0)
        right_t = np.clip((1.0 - u) / max(1.0 - u_r, 1e-4), 0.0, 1.0)
        ridge_t = np.where(u <= u_r, left_t, right_t)
        return np.maximum(1.65, z_edge + (z_crest - z_edge) * (ridge_t ** 0.78))

    return _profile


def make_overlay_fold_profile(
    z_peak_start: float = 12.0,
    z_peak_mid: float = 12.6,
    z_peak_tip: float = 4.2,
    z_skirt_base: float = 5.2,
    ridge_u: float = 0.35,
):
    def _profile(s: float, u: np.ndarray, w: float) -> np.ndarray:
        env_in = smoothstep(0.0, 0.14, s)
        env_out = 1.0 - smoothstep(0.52, 1.0, s)
        z_crest = (
            (z_skirt_base + (z_peak_start - z_skirt_base) * env_in) * (1.0 - smoothstep(0.10, 0.40, s))
            + z_peak_mid * (smoothstep(0.10, 0.35, s) * env_out)
            + z_peak_tip * smoothstep(0.54, 1.0, s)
        )
        z_edge = z_skirt_base * (1.0 - smoothstep(0.38, 1.0, s)) + 2.2 * smoothstep(0.38, 1.0, s)
        left_t = np.clip(u / max(ridge_u, 1e-4), 0.0, 1.0)
        right_t = np.clip((1.0 - u) / max(1.0 - ridge_u, 1e-4), 0.0, 1.0)
        ridge_t = np.where(u <= ridge_u, left_t, right_t)
        arch = z_edge + (z_crest - z_edge) * (ridge_t ** 0.68)
        keel = 1.15 * smoothstep(0.08, 0.28, s) * (1.0 - smoothstep(0.84, 1.0, s)) * np.exp(-((u - ridge_u) / 0.085) ** 2)
        return np.maximum(2.0, arch + keel)

    return _profile


# ---------------------------------------------------------------------------
# 7. Exact C2 (180-Deg Rotational) Symmetric Brooch Assembly
# ---------------------------------------------------------------------------
def build_mw313_c2_brooch(params: Dict[str, Any] | None = None) -> mf.Manifold:
    cfg = {
        "target_h_mm": 121.0,
        "hub_bezel_z": 13.8,
        "hub_gem_girdle_z": 13.4,
        "hub_gem_peak_z": 18.6,
        "spike_rim_bot_z": 3.4,
        "spike_rim_step_z": 6.4,
        "spike_girdle_z": 8.8,
        "spike_peak_z": 16.6,
        "spike_rim_inset": 0.085,
        "bezel_outer_z": 7.4,
        "bezel_crown_z": 12.6,
        "bezel_wall_mm": 1.85,
        "seam_w_mm": 0.58,
        "seam_floor_z": 8.6,
        "gem_girdle_z": 10.6,
        "gem_peak_z": 16.8,
        "under_hub_z": 8.2,
        "under_mid_z": 7.4,
        "under_tip_z": 3.4,
        "overlay_start_z": 13.6,
        "overlay_mid_z": 14.4,
        "overlay_tip_z": 4.4,
        "include_rear_mounts": True,
        "pin_len_mm": 32.5,
        "pin_w_mm": 5.6,
        "pin_wall_depth_mm": 1.55,
        "pin_roof_rise_mm": 1.30,
        "extra_barb_fold": False,  # Removed per Flash+Pro joint critique (caused harsh diagonal kink!)
        "sharp_center_star": True,
        "r2_contour_lock": True,
    }
    if params:
        cfg.update(params)

    scale, p2m, pts_p2m = make_scaler(cfg["target_h_mm"])

    # -----------------------------------------------------------------------
    # BUILD ONLY THE MASTER RIGHT HALF (UR Wide Wing + LR Steep Tail + N Spike + E Spike)
    # THEN GENERATE THE EXACT OPPOSITE HALF BY `.rotate([0.0, 0.0, 180.0])`!!
    # GUARANTEES 100.0000% MATHEMATICAL C2 (180-DEG) ROTATIONAL SYMMETRY!!
    # -----------------------------------------------------------------------

    # 1. UPPER-RIGHT WIDE FLAME WING (rot180 -> Lower-Left wide flame wing!)
    r2_lock = bool(cfg.get("r2_contour_lock", False))
    ur_L_px = [
        (110.2, 97.2),
        (115.2, 87.5),
        (122.2, 76.4),
        (131.6, 65.5),
        (143.2, 56.6),
        (157.0, 50.8 if r2_lock else 51.0),
        (171.6, 45.8 if r2_lock else 46.2),
        (183.5, 40.8 if r2_lock else 41.6),
        (191.8, 36.6 if r2_lock else 37.5),
    ]
    ur_R_px = [
        (115.5, 105.0),
        (125.0, 102.2),
        (136.5, 97.0),
        (147.8, 88.2),
        (157.0, 76.5),
        (166.8, 69.5),
        (176.8, 60.8),
        (185.2, 49.5 if r2_lock else 50.0),
        (191.8, 36.6 if r2_lock else 37.5),
    ]
    petal_ur = build_sculpted_ribbon_mm(
        pts_p2m(ur_L_px), pts_p2m(ur_R_px),
        make_under_blade_profile(cfg["under_hub_z"], cfg["under_mid_z"], cfg["under_tip_z"], 0.50, 0.58),
        n_s=112, n_u=36, z_base=-1.0, draft_inset=0.045, name="petal_ur",
    )

    ur_ov_L_px = [
        (124.5, 76.5),
        (134.0, 66.2),
        (145.5, 57.5),
        (158.8, 52.0),
        (172.5, 47.0),
        (183.8, 42.2),
        (190.2, 38.4),
    ]
    ur_ov_R_px = [
        (131.5, 81.5),
        (142.5, 73.5),
        (153.5, 65.5),
        (164.5, 60.2),
        (175.0, 54.8),
        (184.2, 47.2),
        (190.2, 38.4),
    ]
    # Smooth continuous S-swept flowing Tier-3 gothic wing crests (ZERO harsh diagonal step/kink!)
    # Blended gracefully across full petal sweep (`z_skirt_base = 6.2 mm` matching under-blade!)
    overlay_ur = build_sculpted_ribbon_mm(
        pts_p2m(ur_ov_L_px), pts_p2m(ur_ov_R_px),
        make_overlay_fold_profile(cfg["overlay_start_z"] - 0.6, cfg["overlay_mid_z"] - 0.4, cfg["overlay_tip_z"] + 0.2, z_skirt_base=6.0, ridge_u=0.38),
        n_s=96, n_u=32, z_base=-0.5, draft_inset=0.05, name="overlay_ur",
    )

    # 2. LOWER-RIGHT STEEP CASCADING FLAME TAIL (rot180 -> Upper-Left steep flame tail!)
    lr_L_px = [
        (115.8, 106.8),
        (127.8, 111.0),
        (141.5, 119.5),
        (151.5, 130.0),
        (159.3, 140.0),
        (164.5, 150.0),
        (169.5, 161.0),
        (175.8, 173.5),
        (182.8, 183.0),
        (190.5, 191.0),
    ]
    lr_R_px = [
        (112.4, 113.5),
        (117.0, 127.5),
        (123.8, 140.0),
        (133.2, 148.0),
        (142.4, 155.0),
        (145.8, 162.0),
        (151.0, 168.0),
        (158.0, 174.5),
        (166.0, 181.5),
        (190.5, 191.0),
    ]
    petal_lr = build_sculpted_ribbon_mm(
        pts_p2m(lr_L_px), pts_p2m(lr_R_px),
        make_under_blade_profile(cfg["under_hub_z"], cfg["under_mid_z"] + 0.3, cfg["under_tip_z"], 0.48, 0.56),
        n_s=120, n_u=36, z_base=-1.0, draft_inset=0.045, name="petal_lr",
    )

    lr_ov_L_px = [
        (140.0, 120.5),
        (150.5, 131.5),
        (158.5, 142.0),
        (164.0, 152.0),
        (169.2, 163.0),
        (176.2, 175.0),
        (187.5, 188.5),
    ]
    lr_ov_R_px = [
        (133.5, 126.0),
        (142.5, 138.0),
        (149.8, 149.0),
        (155.0, 159.5),
        (161.0, 169.5),
        (170.5, 179.0),
        (187.5, 188.5),
    ]
    overlay_lr = build_sculpted_ribbon_mm(
        pts_p2m(lr_ov_L_px), pts_p2m(lr_ov_R_px),
        make_overlay_fold_profile(cfg["overlay_start_z"] - 0.2, cfg["overlay_mid_z"] + 0.0, cfg["overlay_tip_z"] + 0.4, z_skirt_base=6.2, ridge_u=0.36),
        n_s=104, n_u=32, z_base=-0.5, draft_inset=0.05, name="overlay_lr",
    )

    extra_folds = []
    if cfg.get("extra_barb_fold", False):
        # Boldly stepped secondary feathered gothic plume barb (+4.2 mm step above Tier-2 under-blade!)
        ur_barb_L = [(146.0, 86.5), (156.0, 75.5), (166.5, 67.8), (176.5, 59.5), (185.0, 49.0)]
        ur_barb_R = [(141.0, 81.5), (151.5, 70.5), (162.0, 63.0), (173.0, 55.0), (185.0, 49.0)]
        extra_folds.append(build_sculpted_ribbon_mm(
            pts_p2m(ur_barb_L), pts_p2m(ur_barb_R),
            make_overlay_fold_profile(11.4, 12.0, 4.2, z_skirt_base=4.6, ridge_u=0.45),
            n_s=64, n_u=24, z_base=-0.5, draft_inset=0.05, name="ur_barb",
        ))
        lr_barb_L = [(138.8, 150.2), (146.5, 160.8), (153.5, 169.5), (163.0, 178.0), (176.5, 185.0)]
        lr_barb_R = [(144.2, 146.0), (151.8, 156.5), (159.0, 165.8), (168.0, 174.5), (176.5, 185.0)]
        extra_folds.append(build_sculpted_ribbon_mm(
            pts_p2m(lr_barb_L), pts_p2m(lr_barb_R),
            make_overlay_fold_profile(11.6, 12.4, 4.2, z_skirt_base=4.6, ridge_u=0.55),
            n_s=64, n_u=24, z_base=-0.5, draft_inset=0.05, name="lr_barb",
        ))

    # 3. RIGHT-HALF MARQUISE RUBY GEMS + GROUNDED ASYMMETRIC ROLLED BEZELS
    bz_ur, gem_ur, grv_ur = make_asymmetric_rolled_marquise_gem(
        p_inner_px=(120.0, 96.0),
        p_outer_px=(151.8, 74.0),
        half_width_px=5.35,
        scale=scale,
        p2m=p2m,
        outer_arch_side=+1.0,
        z_bezel_outer=cfg["bezel_outer_z"],
        z_bezel_crown=cfg["bezel_crown_z"],
        bezel_wall_mm=cfg["bezel_wall_mm"],
        seam_w_mm=cfg["seam_w_mm"],
        seam_floor_z=cfg["seam_floor_z"],
        z_gem_girdle=cfg["gem_girdle_z"],
        z_gem_peak=cfg["gem_peak_z"],
        asymmetry_bulge=0.06,
        name="ruby_ur",
    )
    bz_lr, gem_lr, grv_lr = make_asymmetric_rolled_marquise_gem(
        p_inner_px=(117.4, 112.4),
        p_outer_px=(141.6, 145.6) if r2_lock else (142.8, 146.6),
        half_width_px=5.75 if r2_lock else 6.20,
        scale=scale,
        p2m=p2m,
        outer_arch_side=+1.0,
        z_bezel_outer=cfg["bezel_outer_z"],
        z_bezel_crown=cfg["bezel_crown_z"],
        bezel_wall_mm=1.72 if r2_lock else cfg["bezel_wall_mm"],
        seam_w_mm=cfg["seam_w_mm"],
        seam_floor_z=cfg["seam_floor_z"],
        z_gem_girdle=cfg["gem_girdle_z"],
        z_gem_peak=cfg["gem_peak_z"],
        asymmetry_bulge=0.05,
        name="ruby_lr",
    )

    # 4. MASTER NORTH & EAST SOARING 4-FACET CARDINAL SPEARHEADS (rot180 -> exact South & West!)
    spike_n = make_soaring_faceted_spearhead(
        tip_px=(111.0, 31.5),
        sh_a_px=(100.6, 70.0),
        sh_b_px=(121.4, 70.0),
        inner_px=(111.0, 96.5),
        p2m=p2m,
        z_rim_bot=cfg["spike_rim_bot_z"],
        z_rim_step=cfg["spike_rim_step_z"],
        z_girdle=cfg["spike_girdle_z"],
        z_peak=cfg["spike_peak_z"],
        rim_inset_frac=cfg["spike_rim_inset"],
        name="spike_north",
    )
    # Match exact C2 concept E/W vertical alignment & close small crotch notches!
    ew_dy = 0.90 if r2_lock else 0.0
    spike_e = make_soaring_faceted_spearhead(
        tip_px=(188.8, 105.0 + ew_dy),
        sh_a_px=(149.8, 94.5 + ew_dy),
        sh_b_px=(149.8, 115.5 + ew_dy),
        inner_px=(128.8 if r2_lock else 131.0, 105.0 + ew_dy),
        p2m=p2m,
        z_rim_bot=cfg["spike_rim_bot_z"],
        z_rim_step=cfg["spike_rim_step_z"],
        z_girdle=cfg["spike_girdle_z"],
        z_peak=cfg["spike_peak_z"] - 0.30,
        rim_inset_frac=cfg["spike_rim_inset"],
        name="spike_east",
    )

    # 5. DEEPLY RECESSED SYMMETRIC SHADOW HUB BRIDGES (centered cleanly on X=0, Y=0!)
    ew_L_px = [(82.0, 101.6), (96.0, 101.2), (111.0, 100.4), (126.0, 101.2), (140.0, 101.6)]
    ew_R_px = [(82.0, 108.4), (96.0, 108.8), (111.0, 109.6), (126.0, 108.8), (140.0, 108.4)]
    def _ew_prof(s: float, u: np.ndarray, w: float) -> np.ndarray:
        ridge = 1.0 - np.abs(2.0 * u - 1.0)
        return 4.0 + 0.90 * (ridge ** 0.80)

    ew_bridge = build_sculpted_ribbon_mm(
        pts_p2m(ew_L_px), pts_p2m(ew_R_px), _ew_prof, n_s=40, n_u=16, z_base=-1.0, name="ew_bridge"
    )

    ns_L_px = [(106.5, 74.0), (105.0, 92.0), (105.0, 118.0), (106.5, 136.0)]
    ns_R_px = [(115.5, 74.0), (117.0, 92.0), (117.0, 118.0), (115.5, 136.0)]
    def _ns_prof(s: float, u: np.ndarray, w: float) -> np.ndarray:
        ridge = 1.0 - np.abs(2.0 * u - 1.0)
        return 3.2 + 1.00 * (ridge ** 0.85)

    ns_bridge = build_sculpted_ribbon_mm(
        pts_p2m(ns_L_px), pts_p2m(ns_R_px), _ns_prof, n_s=36, n_u=16, z_base=-1.0, name="ns_bridge"
    )

    # Assemble right half & generate EXACT 180-degree rotated twin!
    dark_half = union_all([petal_ur, overlay_ur, petal_lr, overlay_lr, *extra_folds, bz_ur, bz_lr])
    dark_half_rot = dark_half.rotate([0.0, 0.0, 180.0])

    grooves_half = union_all([grv_ur, grv_lr])
    grooves_all = grooves_half + grooves_half.rotate([0.0, 0.0, 180.0])

    rubies_half = union_all([gem_ur, gem_lr])
    rubies_all = rubies_half + rubies_half.rotate([0.0, 0.0, 180.0])

    spikes_half = union_all([spike_n, spike_e])
    spikes_all = spikes_half + spikes_half.rotate([0.0, 0.0, 180.0])

    # Assemble dark body + bridges, carve ruby seams, add rubies & soaring spikes
    dark_body = union_all([dark_half, dark_half_rot, ew_bridge, ns_bridge]) - grooves_all

    # Sleek tight 4-pointed faceted crimson center star calyx (NO chunky cushion collar!)
    center_bezel, center_gem, center_groove = make_center_star_diamond_hub(
        gem_rx=3.65,
        gem_ry=4.05,
        bezel_pad=1.05,
        z_bezel_crown=cfg["hub_bezel_z"],
        z_gem_girdle=cfg["hub_gem_girdle_z"],
        z_gem_peak=cfg["hub_gem_peak_z"],
        seam_w_mm=0.55,
        seam_floor_z=9.8,
        sharp_star=bool(cfg.get("sharp_center_star", False)),
    )

    assembled = union_all([dark_body, rubies_all, spikes_all, center_bezel])
    assembled = (assembled - center_groove) + center_gem

    solid = clip_flat_back(assembled, z_min=0.0)

    # -----------------------------------------------------------------------
    # HIDDEN ZERO-BREAKTHROUGH C2-SYMMETRIC REAR ATTACHMENT HARDWARE
    #   1. Centered sleek rounded-capsule 32.5 mm horizontal brooch bar-pin bay
    #      at `(0.0, 0.0)` (45-deg roof, `z_top = 2.85 mm`, `>= 1.75 mm` solid ceiling!)
    #   2. 4 C2-symmetric recessed zero-support sew-in stitch tunnels nestled under
    #      all 4 thick ruby domes (`z >= 14.5 mm` above every tunnel!)
    # -----------------------------------------------------------------------
    if cfg.get("include_rear_mounts", True):
        solid = apply_sleek_capsule_pin_bay(
            solid,
            cx=0.0,
            cy=0.0,
            length=cfg["pin_len_mm"],
            width=cfg["pin_w_mm"],
            wall_depth=cfg["pin_wall_depth_mm"],
            roof_rise=cfg["pin_roof_rise_mm"],
            entry_chamfer=0.40,
        )
        # Right-half ruby stitch centers, mirrored by exact 180-deg rotation `(-x, -y)`!
        ur_sx, ur_sy = p2m(135.5, 85.0)
        lr_sx, lr_sy = p2m(130.0, 129.8)
        for sx, sy in [(ur_sx, ur_sy), (-ur_sx, -ur_sy), (lr_sx, lr_sy), (-lr_sx, -lr_sy)]:
            solid = apply_recessed_stitch_tunnel(
                solid,
                cx=sx,
                cy=sy,
                bar_width=3.6,
                bar_thick=1.45,
                tunnel_w=2.5,
                tunnel_h=1.60,
                pocket_len=3.0,
                axis="x",
            )

    return solid


def export_round_stls(solid_bed: mf.Manifold, out_dir: Path, stem: str) -> Tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    bed_stl = out_dir / f"{stem}_bed.stl"
    disp_stl = out_dir / f"{stem}_display.stl"

    bb = solid_bed.bounding_box()
    cx, cy = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4])
    bed_centered = solid_bed.translate([-cx, -cy, -bb[2]])
    export_watertight_stl(bed_centered, bed_stl, keep_largest_island=False)

    disp = bed_centered.rotate([90.0, 0.0, 0.0])
    bb_d = disp.bounding_box()
    disp = disp.translate([
        -0.5 * (bb_d[0] + bb_d[3]),
        -0.5 * (bb_d[1] + bb_d[4]),
        -bb_d[2],
    ])
    export_watertight_stl(disp, disp_stl, keep_largest_island=False)
    return disp_stl, bed_stl


def run_round(
    round_id: str,
    params: Dict[str, Any] | None = None,
    record_as_baseline: bool = False,
    technique: str = "mw313_c2_symmetric_base_r1",
    hypothesis: str = "Exact C2 (180-deg rotational) symmetric MW_313 brooch with 4-point center diamond gem, Tier-3 overlapping flame plates & grounded rolled bezels",
    render_samples: int = 36,
) -> Dict[str, Any]:
    sess = AutoLabSession(
        session_dir=AUTOLAB_DIR,
        asset_id="MW_313_Arlecchino_Chest_Brooch",
        concept_img=CONCEPT_IMG,
        domain="organic",
        target_height_mm=121.0,
    )
    sess.extract_blueprint()
    rdir = sess.round_dir(round_id)
    solid_bed = build_mw313_c2_brooch(params)
    disp_stl, bed_stl = export_round_stls(solid_bed, rdir, f"MW_313_Arlecchino_Chest_Brooch_{round_id}")

    # Strictly lock orientation (`allow_mirror_x=False`) so C2 rotational handedness NEVER flips!
    metrics = sess.evaluate_round(
        round_id=round_id,
        stl_path=disp_stl,
        bed_stl_path=bed_stl,
        render_samples=render_samples,
        allow_mirror_x=False,
    )
    if record_as_baseline:
        sess.record_baseline(
            round_id=round_id,
            metrics=metrics,
            technique=technique,
            hypothesis=hypothesis,
        )
    print(json.dumps({
        "round_id": round_id,
        "dims_bed_mm": metrics["dfam"].get("dims_mm"),
        "est_pla_g": metrics["dfam"].get("est_pla_g"),
        "qa_pass": metrics["qa"].get("qa_pass"),
        "qa_issues": metrics["qa"].get("issues"),
        "islands": metrics["qa"].get("islands"),
        "triangles": metrics["qa"].get("triangles"),
        "cliff_area_pct": metrics["cliff_area_pct"],
        "dfam_pass": metrics["dfam"].get("qa_pass"),
        "overhang_gt55_pct": metrics["dfam"].get("overhang_gt55_pct"),
        "overhang_gt70_mm2": metrics["dfam"].get("overhang_gt70_mm2"),
        "silhouette_iou": metrics["silhouette_iou"],
        "outer_envelope_iou": metrics["outer_envelope_iou"],
        "chamfer_dist_pct": metrics["chamfer_dist_pct"],
        "composite_interior_score": metrics["composite_interior_score"],
        "edge_f1_pct": (metrics["interior"] or {}).get("edge_f1_pct"),
        "cavity_ncc_pct": (metrics["interior"] or {}).get("cavity_ncc_pct"),
        "bottleneck": metrics["bottleneck"],
        "audit_sheet": metrics["audit_sheet"],
        "diff_sil": metrics["diff_sil"],
        "diff_interior": metrics["diff_interior"],
    }, indent=2))
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R1_c2_base")
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--params-json", default="")
    args = ap.parse_args()
    p_dict = json.loads(args.params_json) if args.params_json else None
    run_round(args.round, params=p_dict, record_as_baseline=args.baseline, render_samples=args.samples)
