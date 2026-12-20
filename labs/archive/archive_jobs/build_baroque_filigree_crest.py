#!/usr/bin/env python3
"""
Parametric Sculpted 3D Relief Builder — Baroque Diamond Filigree Crest (v3)
===========================================================================
Builds a 100% bilaterally symmetric, dead-flat-back, watertight 2-manifold STL
(180.0 mm wide) matching the baroque diamond & scroll filigree reference concept.

v3 Master Sculpt Refinements:
  - Single-Surface Seamless Slit-to-Flute Scroll Arm:
      One unbroken C^2 spline ribbon runs from the crown arch all the way around
      the grand C-hook to the inward-curled tip; its concave flute valley dips
      smoothly below Z=0 along the upper arch (so the Z>=0 flat-back clip opens
      a naturally beveled, tapered through-slit!) and climbs organically into the
      sweeping concave flute channel around the entire outer C-hook with ZERO
      merge steps, ZERO seams, and velvety continuous curvature!
  - Sculpted Twin Acanthus Wing Blades with crisp upper shadow valley, proud
    swept keel ridge, rounded bevel margins, and central Y-valley between roots
  - Deeper crisp recessed V-grooves framing both 4-facet pyramidal diamond gems
  - Sharp 4-facet kite-diamond top spear finial cleanly meeting the upper arch
  - Verified 0 open / 0 non-manifold / 0 degenerate / 1 island / dead-flat Z=0 back
"""

import os
import sys
import math
import time
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
import manifold3d as mf
import trimesh

# ---------------------------------------------------------------------------
# Coordinate system & exact reference pixel-to-mm calibration
# ---------------------------------------------------------------------------
TARGET_WIDTH_MM = 180.0
REF_HALF_WIDTH_PX = 387.5
SCALE = TARGET_WIDTH_MM / (2.0 * REF_HALF_WIDTH_PX)  # 0.23225806 mm/px
Y_CENTER_PX = 554.5


def px_to_mm(pts_px):
    pts = np.asarray(pts_px, dtype=np.float64)
    out = np.empty_like(pts)
    out[..., 0] = pts[..., 0] * SCALE
    out[..., 1] = (Y_CENTER_PX - pts[..., 1]) * SCALE
    return out


def mm_to_px(pts_mm):
    pts = np.asarray(pts_mm, dtype=np.float64)
    out = np.empty_like(pts)
    out[..., 0] = pts[..., 0] / SCALE
    out[..., 1] = Y_CENTER_PX - pts[..., 1] / SCALE
    return out


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def eval_spline_paired(pts_a, pts_b, n_s=160):
    A = np.asarray(pts_a, dtype=np.float64)
    B = np.asarray(pts_b, dtype=np.float64)
    assert len(A) == len(B), f"Paired curves mismatch: {len(A)} vs {len(B)}"
    mid = 0.5 * (A + B)
    diffs = np.diff(mid, axis=0)
    seg_len = np.hypot(diffs[:, 0], diffs[:, 1])
    t_ctrl = np.concatenate([[0.0], np.cumsum(seg_len)])
    t_ctrl /= t_ctrl[-1]

    cs_ax = CubicSpline(t_ctrl, A[:, 0], bc_type="natural")
    cs_ay = CubicSpline(t_ctrl, A[:, 1], bc_type="natural")
    cs_bx = CubicSpline(t_ctrl, B[:, 0], bc_type="natural")
    cs_by = CubicSpline(t_ctrl, B[:, 1], bc_type="natural")

    s_vals = np.linspace(0.0, 1.0, n_s)
    PA = np.column_stack([cs_ax(s_vals), cs_ay(s_vals)])
    PB = np.column_stack([cs_bx(s_vals), cs_by(s_vals)])
    return s_vals, PA, PB


# ---------------------------------------------------------------------------
# Core Primitive 1: Closed Watertight Boundary-to-Boundary Sculpted Loft
# ---------------------------------------------------------------------------
def build_sculpted_ribbon(
    L_px,
    R_px,
    profile_fn,
    n_s=160,
    n_u=56,
    z_base=-2.5,
    min_tip_w_mm=0.46,
    draft_inset=0.012,
    uniform_u=False,
    name="ribbon",
):
    L_mm = px_to_mm(L_px)
    R_mm = px_to_mm(R_px)
    s_vals, PL, PR = eval_spline_paired(L_mm, R_mm, n_s=n_s)

    vec = PR - PL
    w_arr = np.hypot(vec[:, 0], vec[:, 1])
    for i in range(n_s):
        if w_arr[i] < min_tip_w_mm:
            j = i
            while j < n_s - 1 and w_arr[j] < 0.05:
                j += 1
            if w_arr[j] < 0.05:
                j = i
                while j > 0 and w_arr[j] < 0.05:
                    j -= 1
            d = vec[j] / (w_arr[j] + 1e-12)
            mid = 0.5 * (PL[i] + PR[i])
            PL[i] = mid - 0.5 * min_tip_w_mm * d
            PR[i] = mid + 0.5 * min_tip_w_mm * d
            vec[i] = PR[i] - PL[i]
            w_arr[i] = min_tip_w_mm

    if uniform_u:
        # Blend uniform + gentle edge clustering so interior flute/slit walls have high resolution!
        u_lin = np.linspace(0.0, 1.0, n_u)
        u_cos = 0.5 * (1.0 - np.cos(u_lin * math.pi))
        u_top = 0.65 * u_lin + 0.35 * u_cos
    else:
        theta = np.linspace(0.0, math.pi, n_u)
        u_top = 0.5 * (1.0 - np.cos(theta))
    u_top_drafted = draft_inset + (1.0 - 2.0 * draft_inset) * u_top

    K = n_u + 2
    verts = np.zeros((n_s * K, 3), dtype=np.float64)

    for i in range(n_s):
        s = s_vals[i]
        w = w_arr[i]
        pL = PL[i]
        pR = PR[i]
        z_top = np.asarray(profile_fn(s, u_top, w), dtype=np.float64)
        # Guarantee strictly positive interior clearance above z_base so ribbon is always manifold
        z_top = np.maximum(z_top, z_base + 0.45)

        base = i * K
        verts[base, 0:2] = pL
        verts[base, 2] = z_base
        verts[base + 1 : base + 1 + n_u, 0] = (1.0 - u_top_drafted) * pL[0] + u_top_drafted * pR[0]
        verts[base + 1 : base + 1 + n_u, 1] = (1.0 - u_top_drafted) * pL[1] + u_top_drafted * pR[1]
        verts[base + 1 : base + 1 + n_u, 2] = z_top
        verts[base + K - 1, 0:2] = pR
        verts[base + K - 1, 2] = z_base

    tris = []
    for i in range(n_s - 1):
        b0 = i * K
        b1 = (i + 1) * K
        for k in range(K):
            kn = (k + 1) % K
            v00 = b0 + k
            v01 = b0 + kn
            v10 = b1 + k
            v11 = b1 + kn
            tris.append((v00, v10, v11))
            tris.append((v00, v11, v01))

    c_start_idx = len(verts)
    c_start = np.array([0.5 * (PL[0, 0] + PR[0, 0]), 0.5 * (PL[0, 1] + PR[0, 1]), z_base + 0.18])
    c_end_idx = c_start_idx + 1
    c_end = np.array([0.5 * (PL[-1, 0] + PR[-1, 0]), 0.5 * (PL[-1, 1] + PR[-1, 1]), z_base + 0.18])
    verts = np.vstack([verts, c_start, c_end])

    b0 = 0
    for k in range(K):
        kn = (k + 1) % K
        tris.append((c_start_idx, b0 + k, b0 + kn))
    be = (n_s - 1) * K
    for k in range(K):
        kn = (k + 1) % K
        tris.append((c_end_idx, be + kn, be + k))

    tris = np.asarray(tris, dtype=np.int32)
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    signed_vol = np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6.0
    if signed_vol < 0:
        tris = tris[:, [0, 2, 1]]
        signed_vol = -signed_vol

    solid = mf.Manifold(
        mf.Mesh(vert_properties=verts.astype(np.float32), tri_verts=tris.astype(np.uint32))
    )
    if solid.status() != mf.Error.NoError:
        raise RuntimeError(f"Component '{name}' failed manifold check: {solid.status()} (vol={signed_vol:.2f})")
    return solid, PL, PR


# ---------------------------------------------------------------------------
# Core Primitive 2: Exact Faceted Jewelry Solids
# ---------------------------------------------------------------------------
def make_prism_from_rings(rings_xy, rings_z, close_top_pt=None, close_bot_pt=None, name="ring_solid"):
    n_rings = len(rings_xy)
    N = len(rings_xy[0])
    verts = []
    for r_xy, r_z in zip(rings_xy, rings_z):
        r_xy = np.asarray(r_xy, dtype=np.float64)
        z_col = np.full(N, float(r_z)) if np.ndim(r_z) == 0 else np.asarray(r_z, dtype=np.float64)
        for k in range(N):
            verts.append([r_xy[k, 0], r_xy[k, 1], z_col[k]])

    tris = []
    for r in range(n_rings - 1):
        b0 = r * N
        b1 = (r + 1) * N
        for k in range(N):
            kn = (k + 1) % N
            tris.append((b0 + k, b0 + kn, b1 + kn))
            tris.append((b0 + k, b1 + kn, b1 + k))

    bot_idx = len(verts)
    if close_bot_pt is None:
        c = np.mean(rings_xy[0], axis=0)
        verts.append([c[0], c[1], float(np.mean(rings_z[0]))])
    else:
        verts.append(list(close_bot_pt))
    for k in range(N):
        kn = (k + 1) % N
        tris.append((bot_idx, kn, k))

    top_idx = len(verts)
    last_b = (n_rings - 1) * N
    if close_top_pt is None:
        c = np.mean(rings_xy[-1], axis=0)
        verts.append([c[0], c[1], float(np.mean(rings_z[-1]))])
    else:
        verts.append(list(close_top_pt))
    for k in range(N):
        kn = (k + 1) % N
        tris.append((top_idx, last_b + k, last_b + kn))

    verts = np.asarray(verts, dtype=np.float64)
    tris = np.asarray(tris, dtype=np.int32)
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    signed_vol = np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6.0
    if signed_vol < 0:
        tris = tris[:, [0, 2, 1]]

    solid = mf.Manifold(
        mf.Mesh(vert_properties=verts.astype(np.float32), tri_verts=tris.astype(np.uint32))
    )
    if solid.status() != mf.Error.NoError:
        raise RuntimeError(f"Ring solid '{name}' failed manifold check: {solid.status()}")
    return solid


def make_beveled_diamond_bezel(
    outer_px,
    ridge_px,
    groove_px,
    z_base=-1.6,
    z_skirt=2.6,
    z_ridge=10.8,
    z_groove=4.6,
    corner_chamfer=0.028,
    name="bezel",
):
    def expand_chamfered_quad(pts_mm, frac):
        if frac <= 0:
            return pts_mm
        out = []
        for i in range(4):
            p_prev = pts_mm[(i - 1) % 4]
            p_curr = pts_mm[i]
            p_next = pts_mm[(i + 1) % 4]
            out.append(p_curr + frac * (p_prev - p_curr))
            out.append(p_curr + frac * (p_next - p_curr))
        return np.asarray(out, dtype=np.float64)

    o_mm = expand_chamfered_quad(px_to_mm(outer_px), corner_chamfer)
    r_mm = expand_chamfered_quad(px_to_mm(ridge_px), corner_chamfer * 0.65)
    g_mm = expand_chamfered_quad(px_to_mm(groove_px), corner_chamfer * 0.45)

    c_mm = np.mean(o_mm, axis=0)
    o_base = c_mm + 1.008 * (o_mm - c_mm)

    zr = np.full(len(r_mm), float(z_ridge)) if np.ndim(z_ridge) == 0 else np.repeat(np.asarray(z_ridge, dtype=np.float64), 2 if corner_chamfer > 0 else 1)
    zs = np.full(len(o_mm), float(z_skirt)) if np.ndim(z_skirt) == 0 else np.repeat(np.asarray(z_skirt, dtype=np.float64), 2 if corner_chamfer > 0 else 1)

    return make_prism_from_rings(
        [o_base, o_mm, r_mm, g_mm],
        [z_base, zs, zr, z_groove],
        close_top_pt=[float(np.mean(g_mm[:, 0])), float(np.mean(g_mm[:, 1])), float(z_groove) - 0.15],
        close_bot_pt=[float(np.mean(o_base[:, 0])), float(np.mean(o_base[:, 1])), float(z_base)],
        name=name,
    )


def make_faceted_diamond_gem(girdle_px, apex_px, z_base=3.8, z_girdle=6.8, z_apex=13.6, name="gem"):
    g_mm = px_to_mm(girdle_px)
    ap_mm = px_to_mm(np.array([apex_px]))[0]
    c_mm = np.mean(g_mm, axis=0)
    g_seat = c_mm + 1.03 * (g_mm - c_mm)
    return make_prism_from_rings(
        [g_seat, g_mm],
        [z_base, z_girdle],
        close_top_pt=[ap_mm[0], ap_mm[1], z_apex],
        close_bot_pt=[c_mm[0], c_mm[1], z_base],
        name=name,
    )


def make_domed_bead(center_px, rx_px, ry_px, z_base=-2.1, z_foot=2.0, z_peak=7.6, n_ang=48, n_rad=18, name="bead"):
    c_mm = px_to_mm(np.array([center_px]))[0]
    rx = rx_px * SCALE
    ry = ry_px * SCALE
    ang = np.linspace(0.0, 2.0 * math.pi, n_ang, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)

    rings_xy = [
        np.column_stack([c_mm[0] + rx * 1.01 * ca, c_mm[1] + ry * 1.01 * sa]),
        np.column_stack([c_mm[0] + rx * ca, c_mm[1] + ry * sa]),
    ]
    rings_z = [z_base, z_foot]
    for k in range(1, n_rad):
        frac = k / float(n_rad)
        r_scale = math.cos(frac * math.pi * 0.5)
        h_scale = math.sin(frac * math.pi * 0.5) ** 0.82
        rings_xy.append(np.column_stack([c_mm[0] + rx * r_scale * ca, c_mm[1] + ry * r_scale * sa]))
        rings_z.append(z_foot + (z_peak - z_foot) * h_scale)

    return make_prism_from_rings(
        rings_xy,
        rings_z,
        close_top_pt=[c_mm[0], c_mm[1], z_peak],
        close_bot_pt=[c_mm[0], c_mm[1], z_base],
        name=name,
    )


# ---------------------------------------------------------------------------
# Sculpted Cross-Section Profiles
# ---------------------------------------------------------------------------
def prof_baroque_rib(z_foot, z_peak_fn, ridge_u=0.5, power=0.68, sharpness=0.18):
    def fn(s, u, w_mm):
        zp = z_peak_fn(s) if callable(z_peak_fn) else z_peak_fn
        zf = z_foot(s) if callable(z_foot) else z_foot
        ru = ridge_u(s) if callable(ridge_u) else ridge_u
        d = np.where(u <= ru, (ru - u) / max(ru, 1e-4), (u - ru) / max(1.0 - ru, 1e-4))
        d = np.clip(d, 0.0, 1.0)
        dome = np.power(np.maximum(0.0, 1.0 - d * d), power)
        gable = 1.0 - d
        h = (1.0 - sharpness) * dome + sharpness * gable
        return zf + (zp - zf) * h
    return fn


def prof_acanthus_blade(z_foot_L, z_foot_R, z_peak_fn, ridge_u_fn):
    """
    Lush sculpted acanthus wing blade: soft rounded upper/lower edges rising steeply
    into a sweeping prominent central keel ridge, catching dramatic curved highlights
    with ZERO harsh vertical cliff steps!
    """
    def fn(s, u, w_mm):
        zp = z_peak_fn(s) if callable(z_peak_fn) else z_peak_fn
        zfL = z_foot_L(s) if callable(z_foot_L) else z_foot_L
        zfR = z_foot_R(s) if callable(z_foot_R) else z_foot_R
        ru = ridge_u_fn(s) if callable(ridge_u_fn) else ridge_u_fn
        is_left = u <= ru
        d = np.where(is_left, (ru - u) / max(ru, 1e-4), (u - ru) / max(1.0 - ru, 1e-4))
        d = np.clip(d, 0.0, 1.0)
        # Soft micro-radius along keel crest so light catches a sleek specular ribbon
        d_k = np.sqrt(d * d + 0.0028) - math.sqrt(0.0028)
        d_k /= (math.sqrt(1.0 + 0.0028) - math.sqrt(0.0028))
        # Blend curved baroque arch (1 - d^2)^0.72 with crisp swept keel (1 - d)^1.15
        # Upper half (is_left) is slightly fuller/rounder; lower half has sleek sweeping bevel!
        h_upper = 0.58 * np.power(np.maximum(0.0, 1.0 - d * d), 0.70) + 0.42 * np.power(np.maximum(0.0, 1.0 - d_k), 1.05)
        h_lower = 0.44 * np.power(np.maximum(0.0, 1.0 - d * d), 0.65) + 0.56 * np.power(np.maximum(0.0, 1.0 - d_k), 1.18)
        h = np.where(is_left, h_upper, h_lower)
        zf = np.where(is_left, zfL, zfR)
        return zf + (zp - zf) * h
    return fn


def prof_seamless_slit_and_fluted_scroll():
    """
    MASTER SINGLE-SURFACE SCROLL ARM PROFILE (u=0 inner arch/hollow -> u=1 outer rim):
      - One single unbroken C^2 spline ribbon sweeps from the crown arch all the way
        around the grand C-hook to the curled tip!
      - Along s in [0.055, 0.345] (the elongated openwork slit region):
          * u in [0.0, ~0.58]: bold sculpted LOWER arch rib (peaking around u=0.28, Z ~ 8.6..9.6 mm)
          * u in [~0.72, 1.0]: graceful sculpted UPPER arch rib (peaking around u=0.86, Z ~ 7.8..8.8 mm)
          * u around u_slit(s) ~ 0.645: smooth sculpted bevel walls drop cleanly BELOW Z=0 (to Z=-2.4 mm),
            so the final Z>=0 flat-back clip opens a razor-clean, naturally beveled, tapered through-slit!
      - Past s = 0.345 (where the slit closes organically at dx ~ 244, y ~ 409):
          * The slit trough smoothly climbs ABOVE Z=0 (rising smoothly from 0 -> 7.0 -> 7.6 mm)
            to become the EXACT sweeping CONCAVE FLUTE CHANNEL around the entire grand C-hook!
          * Inner broad baroque swell peaks smoothly around u = 0.34 (Z ~ 11.2 mm)
          * Outer proud rim lip peaks smoothly around u = 0.87 (Z ~ 10.6 mm)
      - Near the inward-curled hook tip (s = 0.84..1.0):
          * Flute gently heals into a unified sculpted curved horn tip (Z ~ 5.2 mm)!
    """
    def fn(s, u, w_mm):
        zf = 2.0 - 0.85 * smoothstep(0.82, 1.0, s)

        # Position of the slit / concave flute center along u (0=inner, 1=outer):
        # Starts around u=0.635 near crown arch, drifts smoothly to u=0.675 around the big C-hook
        u_val = 0.635 + 0.045 * smoothstep(0.15, 0.55, s)

        # Slit openness envelope along s:
        #   Opens cleanly right outside crown arch (s=0.025) through s=0.365 (dx ~ 246)
        slit_env = smoothstep(0.022, 0.085, s) * (1.0 - smoothstep(0.285, 0.372, s))
        # Wider crisp through-slit opening (~2.3-2.6 mm clear white daylight pass-through!)
        hw_slit = 0.010 + 0.132 * np.power(slit_env, 0.68)

        # --- 1. Build the TWO distinct rounded-baroque crests on either side of u_val ---
        # Left (inner) domain: u in [0, u_in_edge] where u_in_edge = u_val - 0.65*hw_slit when slit open
        # Outer (right) domain: u in [u_out_edge, 1]
        # To make the transition from TWO separate ribs (slit open) to ONE fluted broad scroll (slit closed)
        # 100% C^inf smooth with ZERO jumps:
        # Compute height of Inner Rib (peaking at u_in ~ 0.31) and Outer Rib (peaking at u_out ~ 0.85)
        u_in_pk = 0.29 + 0.05 * smoothstep(0.25, 0.55, s)
        u_out_pk = 0.845 + 0.025 * smoothstep(0.25, 0.55, s)

        # Overall peak Z heights for inner crest and outer rim crest along s:
        z_in_pk = (
            8.8
            + 2.6 * smoothstep(0.16, 0.50, s) * (1.0 - 0.18 * smoothstep(0.68, 0.88, s))
            - 6.4 * smoothstep(0.76, 1.0, s)
        )
        z_out_pk = (
            8.0
            + 2.7 * smoothstep(0.22, 0.52, s) * (1.0 - 0.18 * smoothstep(0.70, 0.90, s))
            - 5.8 * smoothstep(0.76, 1.0, s)
        )

        # Smooth sub-ribbon arched profiles for inner lobe [0 .. u_val] and outer lobe [u_val .. 1]
        # Inner lobe normalized coord in [0, 1] across [0, u_val]
        t_in = np.clip(u / u_val, 0.0, 1.0)
        d_in = np.where(
            t_in <= (u_in_pk / u_val),
            ((u_in_pk / u_val) - t_in) / (u_in_pk / u_val),
            (t_in - (u_in_pk / u_val)) / (1.0 - (u_in_pk / u_val)),
        )
        d_in = np.clip(d_in, 0.0, 1.0)
        lobe_in = 0.80 * np.power(np.maximum(0.0, 1.0 - d_in * d_in), 0.64) + 0.20 * (1.0 - d_in)

        # Outer lobe normalized coord in [0, 1] across [u_val, 1]
        t_out = np.clip((u - u_val) / (1.0 - u_val), 0.0, 1.0)
        u_out_rel = (u_out_pk - u_val) / (1.0 - u_val)
        d_out = np.where(
            t_out <= u_out_rel,
            (u_out_rel - t_out) / u_out_rel,
            (t_out - u_out_rel) / (1.0 - u_out_rel),
        )
        d_out = np.clip(d_out, 0.0, 1.0)
        lobe_out = 0.80 * np.power(np.maximum(0.0, 1.0 - d_out * d_out), 0.64) + 0.20 * (1.0 - d_out)

        # --- 2. Floor elevation right along the flute valley u = u_val ---
        # Along the slit (s in 0.05..0.35): drops cleanly to Z = -2.4 mm (opening through Z=0!)
        # At s < 0.045 (anchored behind crown arch): solid ~6.6 mm
        # Past s = 0.35 (around grand C-hook): smoothly rises into concave flute floor Z ~ 7.3..7.9 mm!
        # Past s = 0.82 (curled tip): heals smoothly up toward unified tip crest!
        z_flute_solid = (
            6.8
            + 1.1 * smoothstep(0.32, 0.56, s) * (1.0 - 0.25 * smoothstep(0.72, 0.90, s))
            - 2.6 * smoothstep(0.80, 1.0, s)
        )
        # In the slit zone, drop the valley floor cleanly below Z = 0!
        # Use a wide, smooth super-Gaussian dip centered at u_val when slit_env > 0
        z_valley_center = z_flute_solid * (1.0 - slit_env) + (-2.6) * slit_env

        # Combine inner & outer lobes cleanly across u_val, resting on top of the valley elevation!
        # Right near u = u_val, smoothly transition between inner crest -> valley floor -> outer crest:
        is_inner = u <= u_val
        # When slit is open, tighten each lobe inward by hw_slit so both inner & outer ribs have
        # plump symmetrical rounded cross-sections with crisp open air between them!
        u_in_right = u_val - 0.55 * hw_slit
        u_out_left = u_val + 0.55 * hw_slit

        # Recompute sculpted inner rib on [0, u_in_right] and outer rib on [u_out_left, 1]
        in_peak = 0.50 * u_in_right
        di = np.where(u <= in_peak, (in_peak - u) / max(in_peak, 1e-4), (u - in_peak) / max(u_in_right - in_peak, 1e-4))
        di = np.clip(di, 0.0, 1.0)
        h_rib_in = 0.78 * np.power(np.maximum(0.0, 1.0 - di * di), 0.62) + 0.22 * (1.0 - di)
        # Outside [0, u_in_right], h_rib_in is 0
        h_rib_in = np.where(u <= u_in_right, h_rib_in, 0.0)

        out_peak = u_out_left + 0.52 * (1.0 - u_out_left)
        do = np.where(u <= out_peak, (out_peak - u) / max(out_peak - u_out_left, 1e-4), (u - out_peak) / max(1.0 - out_peak, 1e-4))
        do = np.clip(do, 0.0, 1.0)
        h_rib_out = 0.78 * np.power(np.maximum(0.0, 1.0 - do * do), 0.62) + 0.22 * (1.0 - do)
        h_rib_out = np.where(u >= u_out_left, h_rib_out, 0.0)

        # Two-rib slit profile (valid when slit_env is active; dips sharply to -3.4 mm in [u_in_right, u_out_left])
        # Steep clean sculpted slit walls so crisp daylight shines straight through the entire slit!
        gap_dist = np.abs(u - u_val) / max(0.64 * hw_slit, 1e-4)
        z_slit_base = np.where(
            (u > in_peak) & (u < out_peak),
            -3.4 + (zf + 3.4) * smoothstep(0.76, 1.06, gap_dist),
            zf,
        )
        z_two_ribs = z_slit_base + (z_in_pk - zf) * h_rib_in + (z_out_pk - zf) * h_rib_out

        # Solid fluted C-hook profile (used smoothly where slit is closed: s >= 0.36 or s <= 0.02!)
        # Velvety-smooth concave U-flute between bold inner crest and raised outer rim lip!
        flute_heal = smoothstep(0.80, 0.96, s)  # heals into single crisp horn crest at the tip
        edge_env = np.power(np.maximum(0.0, 4.0 * u * (1.0 - u)), 0.48)
        z_body_in = zf + (z_in_pk - zf) * lobe_in
        z_body_out = zf + (z_out_pk - zf) * lobe_out
        z_twin = np.where(is_inner, z_body_in, z_body_out)
        valley_bell = np.exp(-0.5 * np.power((u - u_val) / 0.135, 2))
        z_fluted = np.maximum(z_twin, zf + (z_flute_solid - zf) * np.minimum(1.0, edge_env * 1.45))
        z_fluted = z_fluted * (1.0 - 0.28 * valley_bell * (1.0 - flute_heal)) + z_flute_solid * (0.28 * valley_bell * (1.0 - flute_heal))
        d_tip = np.abs(u - 0.50) / 0.50
        z_tip_single = zf + (0.5 * (z_in_pk + z_out_pk) - zf) * (0.78 * np.power(np.maximum(0.0, 1.0 - d_tip * d_tip), 0.65) + 0.22 * (1.0 - d_tip))
        z_solid_hook = (1.0 - flute_heal) * z_fluted + flute_heal * z_tip_single

        # Master seamless blend between two-rib slit section and continuous fluted C-hook!
        w_slit_mode = smoothstep(0.015, 0.055, s) * (1.0 - smoothstep(0.30, 0.42, s))
        return w_slit_mode * z_two_ribs + (1.0 - w_slit_mode) * z_solid_hook
    return fn


# ---------------------------------------------------------------------------
# Assemble the Full Baroque Diamond Filigree Crest (v3)
# ---------------------------------------------------------------------------
def build_crest():
    t0 = time.time()

    # =======================================================================
    # 1. CENTRAL AXIS PIECES (Symmetric across X=0, staggered z_base)
    # =======================================================================
    # 1A. Top Spear / Kite Diamond Finial — PURE 4-FACET KITE DIAMOND (razor-crisp vertical & midline ridges!)
    top_outer = np.array([
        [0.0, 348.0],
        [-37.5, 405.0],
        [0.0, 449.0],
        [37.5, 405.0],
    ])
    top_outer_mm = px_to_mm(top_outer)
    top_c = np.mean(top_outer_mm, axis=0)
    top_base_mm = top_c + 1.008 * (top_outer_mm - top_c)
    top_skirt_z = np.array([1.8, 3.0, 7.2, 3.0])
    top_apex_mm = px_to_mm(np.array([[0.0, 405.0]]))[0]
    m_top_spear = make_prism_from_rings(
        [top_base_mm, top_outer_mm],
        [-1.35, top_skirt_z],
        close_top_pt=[top_apex_mm[0], top_apex_mm[1], 12.9],
        close_bot_pt=[top_c[0], top_c[1], -1.35],
        name="top_spear_finial",
    )

    # 1B. Central Diamond Bezel Frame (deeper recessed V-groove for dramatic shadow contrast!)
    m_center_bezel = make_beveled_diamond_bezel(
        outer_px=[[0.0, 424.0], [-64.0, 502.0], [0.0, 598.0], [64.0, 502.0]],
        ridge_px=[[0.0, 438.0], [-51.0, 502.0], [0.0, 583.0], [51.0, 502.0]],
        groove_px=[[0.0, 450.0], [-38.5, 502.0], [0.0, 557.0], [38.5, 502.0]],
        z_base=-1.55,
        z_skirt=[4.2, 2.8, 3.2, 2.8],
        z_ridge=[10.9, 10.9, 9.8, 10.9],
        z_groove=4.6,
        corner_chamfer=0.028,
        name="center_diamond_bezel",
    )

    # 1C. Central Hero 4-Facet Diamond Gem (razor-crisp facets rising proud out of deep setting groove!)
    m_center_gem = make_faceted_diamond_gem(
        girdle_px=[[0.0, 452.5], [-36.0, 502.5], [0.0, 554.0], [36.0, 502.5]],
        apex_px=[0.0, 502.5],
        z_base=3.8,
        z_girdle=6.9,
        z_apex=13.7,
        name="center_diamond_gem",
    )

    # 1D. Central Lower Stem & Concave Waist Bridge (with recessed central Y-valley between wing roots!)
    stem_L = np.array([
        [-15.0, 580.0],
        [-24.0, 622.0],
        [-27.0, 656.0],
        [-28.5, 674.0],
        [-38.5, 700.0],
    ])
    stem_R = np.column_stack([-stem_L[:, 0], stem_L[:, 1]])
    m_lower_stem, _, _ = build_sculpted_ribbon(
        stem_L,
        stem_R,
        profile_fn=lambda s, u, w: (
            # Gently recessed central Y-channel between s=0.10..0.55 so twin wing roots pop boldly on either side!
            2.4
            + (6.0 - 0.4 * math.sin(s * math.pi)) * np.power(np.maximum(0.0, 4.0 * u * (1.0 - u)), 0.55)
            - 1.35 * smoothstep(0.0, 0.25, s) * (1.0 - smoothstep(0.50, 0.85, s)) * np.exp(-0.5 * np.power((u - 0.5) / 0.16, 2))
        ),
        n_s=64,
        n_u=38,
        z_base=-1.75,
        name="lower_central_stem",
    )

    # 1E. Bottom Dagger Bezel Frame (deep crisp recessed V-groove, sleek tapered dagger point!)
    m_bottom_bezel = make_beveled_diamond_bezel(
        outer_px=[[0.0, 652.0], [-42.5, 704.0], [0.0, 761.0], [42.5, 704.0]],
        ridge_px=[[0.0, 666.0], [-32.0, 706.0], [0.0, 748.5], [32.0, 706.0]],
        groove_px=[[0.0, 678.0], [-21.5, 707.0], [0.0, 738.0], [21.5, 707.0]],
        z_base=-1.95,
        z_skirt=[3.4, 2.3, 1.5, 2.3],
        z_ridge=[9.0, 9.0, 7.2, 9.0],
        z_groove=4.4,
        corner_chamfer=0.030,
        name="bottom_diamond_bezel",
    )

    # 1F. Bottom 4-Facet Diamond Gem
    m_bottom_gem = make_faceted_diamond_gem(
        girdle_px=[[0.0, 680.0], [-19.5, 707.0], [0.0, 735.5], [19.5, 707.0]],
        apex_px=[0.0, 707.0],
        z_base=3.7,
        z_girdle=6.1,
        z_apex=10.8,
        name="bottom_diamond_gem",
    )

    # =======================================================================
    # 2. RIGHT-HALF SCULPTED FILIGREE (+X)
    # =======================================================================
    right_parts = []

    # 2A. Upper Crown Arch — Upper Scallop Lobe
    arch1_outer = np.array([
        [14.0, 411.5],
        [40.0, 417.0],
        [64.0, 431.0],
        [81.5, 451.0],
        [93.0, 476.0],
    ])
    arch1_inner = np.array([
        [14.0, 435.5],
        [36.0, 441.5],
        [54.0, 455.0],
        [64.5, 472.5],
        [68.0, 490.0],
    ])
    m_arch1, _, _ = build_sculpted_ribbon(
        arch1_inner,
        arch1_outer,
        profile_fn=prof_baroque_rib(
            z_foot=2.2,
            z_peak_fn=lambda s: 7.7 - 0.3 * s,
            ridge_u=0.52,
            power=0.68,
            sharpness=0.16,
        ),
        n_s=84,
        n_u=40,
        z_base=-2.15,
        name="crown_arch_upper",
    )
    right_parts.append(m_arch1)

    # 2B. Upper Crown Arch — Lower Scallop Lobe
    arch2_outer = np.array([
        [84.0, 470.0],
        [108.0, 481.5],
        [127.0, 502.0],
        [139.0, 526.0],
        [146.0, 556.0],
    ])
    arch2_inner = np.array([
        [66.0, 487.5],
        [84.0, 494.5],
        [98.0, 509.5],
        [105.0, 528.5],
        [105.0, 558.0],
    ])
    m_arch2, _, _ = build_sculpted_ribbon(
        arch2_inner,
        arch2_outer,
        profile_fn=prof_baroque_rib(
            z_foot=2.2,
            z_peak_fn=lambda s: 8.1 + 0.3 * math.sin(s * math.pi),
            ridge_u=0.50,
            power=0.68,
            sharpness=0.18,
        ),
        n_s=84,
        n_u=40,
        z_base=-2.35,
        name="crown_arch_lower",
    )
    right_parts.append(m_arch2)

    # 2C. Delicate Inner Volute Curl Stem + Coiled Bead
    vol_outer = np.array([
        [2.0, 608.0],
        [15.0, 574.0],
        [33.0, 543.0],
        [52.5, 520.0],
        [72.5, 510.5],
        [89.5, 517.5],
        [96.5, 533.0],
        [92.0, 547.5],
        [80.0, 553.0],
    ])
    vol_inner = np.array([
        [18.0, 616.0],
        [30.0, 586.0],
        [45.5, 556.5],
        [60.5, 535.5],
        [73.5, 527.5],
        [81.5, 531.0],
        [82.5, 539.5],
        [77.0, 543.0],
        [70.0, 540.0],
    ])
    m_vol_stem, _, _ = build_sculpted_ribbon(
        vol_inner,
        vol_outer,
        profile_fn=prof_baroque_rib(
            z_foot=2.0,
            z_peak_fn=lambda s: 6.5 + 0.9 * smoothstep(0.3, 0.9, s),
            ridge_u=0.52,
            power=0.68,
            sharpness=0.14,
        ),
        n_s=120,
        n_u=36,
        z_base=-2.55,
        name="volute_curl_stem",
    )
    right_parts.append(m_vol_stem)

    m_vol_eye = make_domed_bead(
        center_px=[78.5, 538.5],
        rx_px=12.0,
        ry_px=11.5,
        z_base=-2.75,
        z_foot=2.0,
        z_peak=7.7,
        name="volute_eye_bead",
    )
    right_parts.append(m_vol_eye)

    # 2D. Twin Swept Lower Acanthus Wing Blade — MAIN PROUD BLADE (soft sculpted margins + bold keel!)
    wing_top = np.array([
        [4.0, 614.0],
        [24.0, 591.0],
        [50.0, 569.0],
        [82.0, 553.0],
        [118.0, 544.0],
        [154.0, 542.5],
        [183.0, 551.5],
        [205.5, 574.0],
    ])
    wing_bot = np.array([
        [6.0, 675.0],
        [25.0, 649.0],
        [49.0, 619.5],
        [82.0, 595.5],
        [118.0, 580.5],
        [155.0, 573.0],
        [184.0, 571.5],
        [205.5, 574.0],
    ])
    m_wing_main, _, _ = build_sculpted_ribbon(
        wing_top,
        wing_bot,
        profile_fn=prof_acanthus_blade(
            z_foot_L=lambda s: 2.3 - 1.15 * smoothstep(0.45, 1.0, s),
            z_foot_R=lambda s: 2.1 - 1.00 * smoothstep(0.45, 1.0, s),
            z_peak_fn=lambda s: (
                8.9
                + 2.7 * math.sin(math.pow(s, 0.78) * math.pi * 0.85) * (1.0 - 0.34 * smoothstep(0.62, 1.0, s))
                - 5.9 * smoothstep(0.70, 1.0, s)
            ),
            ridge_u_fn=lambda s: 0.43 - 0.08 * math.sin(s * math.pi),
        ),
        n_s=150,
        n_u=52,
        z_base=-2.95,
        min_tip_w_mm=0.46,
        name="swept_wing_blade_main",
    )
    right_parts.append(m_wing_main)

    # 2E. Sculpted Upper Acanthus Fold / Collar (blends smoothly back into wing blade before sharp tip!)
    fold_top = np.array([
        [52.0, 563.0],
        [82.0, 545.5],
        [114.0, 537.5],
        [144.0, 536.8],
        [170.0, 545.0],
        [186.0, 555.5],
    ])
    fold_bot = np.array([
        [60.0, 574.0],
        [90.0, 559.0],
        [122.0, 550.5],
        [150.0, 548.5],
        [172.0, 552.5],
        [186.0, 558.0],
    ])
    m_wing_fold, _, _ = build_sculpted_ribbon(
        fold_top,
        fold_bot,
        profile_fn=prof_baroque_rib(
            z_foot=lambda s: 2.3 - 1.2 * smoothstep(0.55, 1.0, s),
            z_peak_fn=lambda s: 8.3 + 1.5 * math.sin(s * math.pi) - 6.0 * smoothstep(0.52, 1.0, s),
            ridge_u=0.40,
            power=0.66,
            sharpness=0.18,
        ),
        n_s=96,
        n_u=34,
        z_base=-3.15,
        min_tip_w_mm=0.46,
        name="swept_wing_upper_fold",
    )
    right_parts.append(m_wing_fold)

    # 2F. MASTER SINGLE-SURFACE OUTER SCROLL ARM (Slit + Grand Fluted C-Hook in ONE seamless solid!)
    # Runs continuously from crown arch (90,478)/(143,552) all the way around (387.5,478) -> (317,551) -> (271,502)!
    # Note: z_base = -4.6 mm so the slit trough at Z = -2.6 mm stays cleanly inside the solid prior to Z>=0 clip!
    scroll_outer = np.array([
        [92.0, 478.0],
        [126.0, 439.0],
        [165.0, 406.5],
        [210.0, 386.5],
        [258.0, 379.0],
        [306.0, 384.0],
        [348.0, 404.0],
        [377.0, 437.5],
        [387.5, 478.0],   # exact rightmost extreme -> 180.00 mm wide!
        [378.0, 515.5],
        [352.0, 541.5],
        [317.0, 551.0],
        [287.0, 541.0],
        [273.5, 521.0],
        [271.0, 502.0],
    ])
    scroll_inner = np.array([
        [143.0, 550.0],
        [164.0, 512.0],
        [192.0, 480.0],
        [225.0, 457.5],
        [260.0, 446.0],
        [292.0, 446.5],
        [318.0, 459.0],
        [333.5, 478.0],
        [336.5, 494.0],
        [328.0, 508.5],
        [312.0, 514.5],
        [295.0, 514.5],
        [282.5, 510.5],
        [275.5, 506.0],
        [271.0, 502.0],
    ])
    m_scroll_master, _, _ = build_sculpted_ribbon(
        scroll_inner,
        scroll_outer,
        profile_fn=prof_seamless_slit_and_fluted_scroll(),
        n_s=280,
        n_u=96,
        z_base=-5.2,
        min_tip_w_mm=0.46,
        uniform_u=True,
        name="outer_scroll_master_seamless",
    )
    right_parts.append(m_scroll_master)

    # =======================================================================
    # 3. EXACT MANIFOLD3D BOOLEAN UNION + BILATERAL MIRROR + FLAT BACK CLIP
    # =======================================================================
    print("Unioning right-half filigree components...")
    m_right = mf.Manifold.batch_boolean(right_parts, mf.OpType.Add)
    print(f"  Right half: {m_right.num_tri():,} tris, vol={m_right.volume():.1f} mm^3, genus={m_right.genus()}")

    m_left = m_right.mirror([1.0, 0.0, 0.0])

    print("Unioning full symmetric crest assembly...")
    all_parts = [
        m_top_spear,
        m_center_bezel,
        m_center_gem,
        m_lower_stem,
        m_bottom_bezel,
        m_bottom_gem,
        m_right,
        m_left,
    ]
    m_full = mf.Manifold.batch_boolean(all_parts, mf.OpType.Add)

    # Dead-flat back slice at Z = 0.0 — also cleanly opens the beveled through-slits!
    clip_box = mf.Manifold.cube([300.0, 200.0, 60.0], center=True).translate([0.0, 0.0, 30.0])
    m_final = m_full ^ clip_box

    # Verify exact overall width -> fine-scale to EXACTLY 180.00 mm
    bb = m_final.bounding_box()
    cur_w = bb[3] - bb[0]
    if abs(cur_w - TARGET_WIDTH_MM) > 0.01:
        sf = TARGET_WIDTH_MM / cur_w
        print(f"  Fine-scaling by {sf:.6f} ({cur_w:.3f} -> {TARGET_WIDTH_MM:.3f} mm)")
        m_final = m_final.scale([sf, sf, sf])
        bb = m_final.bounding_box()

    cx = 0.5 * (bb[0] + bb[3])
    m_final = m_final.translate([-cx, 0.0, -bb[2]])
    bb = m_final.bounding_box()

    elapsed = time.time() - t0
    print(f"\nBuilt watertight Baroque Diamond Filigree Crest (v3) in {elapsed:.2f}s!")
    print(f"  Triangles:   {m_final.num_tri():,}")
    print(f"  Volume:      {m_final.volume():.1f} mm^3 ({m_final.volume()/1000.0:.2f} cm^3, ~{m_final.volume()*0.00124*0.45:.1f} g PLA @ 15% infill)")
    print(f"  BBox (mm):   X=[{bb[0]:.2f}, {bb[3]:.2f}] ({bb[3]-bb[0]:.2f} mm), "
          f"Y=[{bb[1]:.2f}, {bb[4]:.2f}] ({bb[4]-bb[1]:.2f} mm), "
          f"Z=[{bb[2]:.2f}, {bb[5]:.2f}] ({bb[5]-bb[2]:.2f} mm)")
    print(f"  Status:      {m_final.status()}, Genus={m_final.genus()}")
    return m_final


def export_and_audit(m_solid, out_stl_path):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import manifold_seal_utils as msu

    mesh_mf = m_solid.to_mesh()
    verts = np.asarray(mesh_mf.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh_mf.tri_verts, dtype=np.int64)

    # Clean sub-micron vertex snap (0.0001 mm) to strip any float32-collapsed zero-area sliver tris
    # (dropping a collapsed (a,a,b) sliver stitches its two neighbors cleanly along (a,b)!)
    vq = np.round(verts * 10000.0).astype(np.int64)
    uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
    verts_clean = uniq_vq.astype(np.float64) / 10000.0
    faces_clean = inv[faces]
    valid = (
        (faces_clean[:, 0] != faces_clean[:, 1])
        & (faces_clean[:, 1] != faces_clean[:, 2])
        & (faces_clean[:, 2] != faces_clean[:, 0])
    )
    faces_clean = faces_clean[valid]

    tm = trimesh.Trimesh(vertices=verts_clean, faces=faces_clean, process=False)

    os.makedirs(os.path.dirname(out_stl_path), exist_ok=True)
    tm.export(out_stl_path)

    audit = msu.audit_stl_watertight(Path(out_stl_path))
    if audit["nonmanifold_edges"] > 0 and audit["open_edges"] == 0:
        print(f"  Resolving {audit['nonmanifold_edges']} float32 STL kissing edges via unpinch...")
        audit = msu.unpinch_stl_kissing_edges(Path(out_stl_path))

    tm_check = trimesh.load(out_stl_path, force="mesh")
    islands = len(tm_check.split(only_watertight=False))
    z_flat_mask = (tm_check.face_normals[:, 2] < -0.999) & (tm_check.triangles_center[:, 2] < 0.01)
    flat_area = float(np.sum(tm_check.area_faces[z_flat_mask]))

    print("\n=== STRICT STL WATERPROOF & PRINTABILITY AUDIT ===")
    print(f"  File:              {out_stl_path} ({os.path.getsize(out_stl_path)/1024/1024:.2f} MB)")
    print(f"  triangles:         {audit['triangles']:,}")
    print(f"  open_edges:        {audit['open_edges']}")
    print(f"  nonmanifold_edges: {audit['nonmanifold_edges']}")
    print(f"  degenerate_tris:   {audit['degenerate_tris']}")
    print(f"  flipped_edges:     {audit['flipped_edges']}")
    print(f"  is_closed_manifold:{audit['is_closed_manifold']}")
    print(f"  count_islands:     {islands}")
    print(f"  flat_back_area:    {flat_area:.1f} mm^2 ({int(z_flat_mask.sum()):,} bed-contact tris at Z=0)")
    assert audit["open_edges"] == 0, f"Open edges found: {audit['open_edges']}"
    assert audit["nonmanifold_edges"] == 0, f"Non-manifold edges found: {audit['nonmanifold_edges']}"
    assert audit["degenerate_tris"] == 0, f"Degenerate tris found: {audit['degenerate_tris']}"
    assert islands == 1, f"Expected 1 connected island, got {islands}"
    print("  [PASS] 100% Watertight 2-Manifold, Zero Open/Non-Manifold/Degenerate, Single Island, Dead-Flat Z=0 Back!")
    return tm_check


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import path_config
    drive_root = path_config.find_drive_root()
    out_stl = os.path.join(drive_root, "01_Inbox_Drop", "Baroque_Diamond_Filigree_Crest_180mm_FlatBack_mm.stl")

    m_solid = build_crest()
    export_and_audit(m_solid, out_stl)
