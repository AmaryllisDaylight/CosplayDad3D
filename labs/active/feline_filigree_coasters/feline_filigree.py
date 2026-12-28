"""
Reusable Parametric Cat-Butt Filigree ("Feline Filigree") CAD Engine
===================================================================
100% pure-Python analytical 3D SDF + structured Manifold3D generator inspired by
@CosplayDad3D's MW_19 Cat Butt Filigree Christmas Ornament.

Designed for reuse across the entire "Stealth Feline Filigree" MakerWorld series:
  - Radial coaster border rings (flat Z relief, zero wobble, drip-catching channels)
  - Cylindrical collar friezes (46-deg upward overhang-clamped, 0.0% supports!)
  - Linear architectural border strips (picture frames, wall plates, trays)

All meshes are constructed as guaranteed-closed 0/0/0/1 manifolds with embedded
Primary Armorer's Shield (`COSPLAY / DAD 3D`) via `cosplaydad.cad.dfam`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Tuple

import manifold3d as mf
import numpy as np
from scipy.ndimage import gaussian_filter

from cosplaydad.cad import dfam


# ---------------------------------------------------------------------------
# 1. Analytical 2D SDF & Sculpted Organic Relief Primitives
# ---------------------------------------------------------------------------

def _smin(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    """Polynomial smooth minimum (organic clay blend)."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1.0 - h) + a * h - k * h * (1.0 - h)


def _smax(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    """Polynomial smooth maximum."""
    return -_smin(-a, -b, k)


def _sd_capsule(
    u: np.ndarray,
    v: np.ndarray,
    ax: float,
    ay: float,
    bx: float,
    by: float,
    r0: float,
    r1: Optional[float] = None,
) -> np.ndarray:
    """Exact 2D (optionally tapered) capsule signed distance."""
    if r1 is None:
        r1 = r0
    pax = u - ax
    pay = v - ay
    bax = bx - ax
    bay = by - ay
    denom = bax * bax + bay * bay + 1e-12
    t = np.clip((pax * bax + pay * bay) / denom, 0.0, 1.0)
    dx = pax - bax * t
    dy = pay - bay * t
    r = r0 * (1.0 - t) + r1 * t
    return np.hypot(dx, dy) - r


def _sd_ellipse(
    u: np.ndarray,
    v: np.ndarray,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
) -> np.ndarray:
    """Singularity-free smooth signed distance to axis-aligned ellipse."""
    dx = (u - cx) / rx
    dy = (v - cy) / ry
    # Regularized denominator eliminates the 0/0 star-pinch singularity at (cx, cy)!
    k0 = np.sqrt(dx * dx + dy * dy + 1e-4)
    k1 = np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2 + (1e-4 / (min(rx, ry) ** 2)))
    return k0 * (k0 - 1.0) / k1


def _cubic_bezier(
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    p3: Tuple[float, float],
    n: int = 28,
) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    p0a, p1a, p2a, p3a = map(lambda p: np.asarray(p, dtype=np.float64), (p0, p1, p2, p3))
    return (
        ((1.0 - t) ** 3) * p0a
        + 3.0 * ((1.0 - t) ** 2) * t * p1a
        + 3.0 * (1.0 - t) * (t ** 2) * p2a
        + (t ** 3) * p3a
    )


def _sd_bezier_tube(
    u: np.ndarray,
    v: np.ndarray,
    pts: np.ndarray,
    r_start: float,
    r_end: float,
    tip_bulb: float = 0.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Return (signed_dist, local_radius) for a smooth tapered Bezier curve."""
    n_seg = len(pts) - 1
    best_d = np.full_like(u, 1e9, dtype=np.float64)
    best_r = np.full_like(u, r_start, dtype=np.float64)
    for i in range(n_seg):
        t0 = i / n_seg
        t1 = (i + 1) / n_seg
        r0 = r_start * (1.0 - t0) + r_end * t0
        r1 = r_start * (1.0 - t1) + r_end * t1
        if tip_bulb > 0.0 and i >= n_seg - 4:
            # Smoothly blend tip bulb over the final 4 segments (zero step ring!)
            b0 = max(0.0, (i - (n_seg - 4)) / 4.0)
            b1 = max(0.0, (i + 1 - (n_seg - 4)) / 4.0)
            r0 += tip_bulb * (b0 * b0 * (3.0 - 2.0 * b0))
            r1 += tip_bulb * (b1 * b1 * (3.0 - 2.0 * b1))
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        pax = u - ax
        pay = v - ay
        bax = bx - ax
        bay = by - ay
        denom = bax * bax + bay * bay + 1e-12
        t = np.clip((pax * bax + pay * bay) / denom, 0.0, 1.0)
        dist = np.hypot(pax - bax * t, pay - bay * t)
        rad = r0 * (1.0 - t) + r1 * t
        sd = dist - rad
        mask = sd < best_d
        best_d = np.where(mask, sd, best_d)
        best_r = np.where(mask, rad, best_r)
    return best_d, best_r


@dataclass
class CatButtMotifSpec:
    """Tunable anatomical proportions of the MW_19 / Concept-1 sculpted cat butt."""
    # Body scale inside normalized tile u in [-0.5, 0.5], v in [0.0, 1.0]
    width_scale: float = 0.94        # fills ~84-90% of tile width shoulder-to-shoulder
    rump_cy: float = 0.415           # vertical center of plump rump
    rump_rx: float = 0.345           # rump half-width
    rump_ry: float = 0.215           # rump half-height
    upper_taper_y: float = 0.530     # teardrop/pear upper-back blend into tail root
    upper_taper_rx: float = 0.235
    upper_taper_ry: float = 0.145
    cheek_dx: float = 0.145          # left/right cheek fullness centers
    cheek_cy: float = 0.375
    cheek_r: float = 0.185
    leg_top_x: float = 0.205
    leg_top_y: float = 0.340
    leg_bot_x: float = 0.235
    leg_bot_y: float = 0.105
    leg_r_top: float = 0.125
    leg_r_bot: float = 0.105
    paw_dx: float = 0.245
    paw_y: float = 0.088
    paw_rx: float = 0.122
    paw_ry: float = 0.068
    arch_cut_rx: float = 0.115       # crisp inverted-U gap between hind legs
    arch_cut_y: float = 0.065
    arch_cut_ry: float = 0.185
    # Raised S-curved baroque tail (p0 -> p1 -> p2 -> p3)
    tail_p0: Tuple[float, float] = (0.00, 0.505)
    tail_p1: Tuple[float, float] = (-0.09, 0.675)
    tail_p2: Tuple[float, float] = (0.04, 0.895)
    tail_p3: Tuple[float, float] = (0.255, 0.865)
    tail_r_start: float = 0.088
    tail_r_end: float = 0.066
    tail_tip_bulb: float = 0.010
    # Crisp V-carved 'x' dimple centered right below tail root
    x_cy: float = 0.425
    x_arm_half: float = 0.072        # half-length of each diagonal arm (in u units)
    x_aspect_yx: float = 1.28        # tile H/W aspect ratio so 'x' arms stay true 45-deg square!
    x_groove_hw: float = 0.036       # half-width of V-groove at surface
    x_depth_frac: float = 0.44       # fraction of local rump height carved down
    # Sculptural dome softness & bulbous haunch fullness
    body_bevel_w: float = 0.125      # smooth clay cushion transition width
    cheek_puff_boost: float = 0.10   # 3D pillowy haunch dome puffiness
    inner_cleft_depth: float = 0.12  # subtle lower vertical crease (keep tiny for smooth pear rump!)
    fillet_skirt_w: float = 0.022    # base fillet width around silhouette
    tail_proud_ratio: float = 1.04   # tail crest relative to rump peak
    flat_crown_cap: float = 0.96     # legacy optional cap (unused when flatten_crown=False)
    tail_mirror: bool = False        # optionally flip tail S-curve left/right
    round_cheeks_3d: bool = False    # True = true unclipped 3D spherical butt cheeks (zero flat plateau!)


def eval_cat_butt_relief(
    u: np.ndarray,
    v: np.ndarray,
    spec: CatButtMotifSpec = CatButtMotifSpec(),
    *,
    flatten_crown: bool = False,
) -> np.ndarray:
    """
    Evaluate normalized sculpted 3D relief height in [0.0, ~1.04] over tile
    coordinates u in [-0.5, 0.5], v in [0.0, 1.0].

    Zero discontinuities, pillowy organic haunches, tubular raised S-tail,
    crisp inverted-U leg arch, and V-carved 'x' dimple.
    """
    uu = (-u if spec.tail_mirror else u) / max(spec.width_scale, 0.2)
    vv = v

    # 1. Plump pear/teardrop-shaped rump + soft haunch fullness + smooth upper shoulder taper into tail
    d_rump = _sd_ellipse(uu, vv, 0.0, spec.rump_cy, spec.rump_rx, spec.rump_ry)
    d_cheek_l = np.hypot(uu + spec.cheek_dx, (vv - spec.cheek_cy) * 1.05) - spec.cheek_r
    d_cheek_r = np.hypot(uu - spec.cheek_dx, (vv - spec.cheek_cy) * 1.05) - spec.cheek_r
    d_upper = _sd_ellipse(uu, vv, 0.0, spec.upper_taper_y, spec.upper_taper_rx, spec.upper_taper_ry)
    d_torso = _smin(d_rump, _smin(d_cheek_l, d_cheek_r, 0.085), 0.075)
    d_torso = _smin(d_torso, d_upper, 0.085)

    # 2. Two graceful tapered feline hind legs + cute rounded paws
    d_leg_l = _sd_capsule(
        uu, vv,
        -spec.leg_top_x, spec.leg_top_y,
        -spec.leg_bot_x, spec.leg_bot_y,
        spec.leg_r_top, spec.leg_r_bot,
    )
    d_leg_r = _sd_capsule(
        uu, vv,
        spec.leg_top_x, spec.leg_top_y,
        spec.leg_bot_x, spec.leg_bot_y,
        spec.leg_r_top, spec.leg_r_bot,
    )
    d_paw_l = _sd_ellipse(uu, vv, -spec.paw_dx, spec.paw_y, spec.paw_rx, spec.paw_ry)
    d_paw_r = _sd_ellipse(uu, vv, spec.paw_dx, spec.paw_y, spec.paw_rx, spec.paw_ry)
    d_legs = np.minimum(_smin(d_leg_l, d_paw_l, 0.040), _smin(d_leg_r, d_paw_r, 0.040))

    # Smooth union of torso and legs
    d_body = _smin(d_torso, d_legs, 0.055)

    # Crisp sleek inverted-U arch strictly between the hind legs
    d_arch = _sd_ellipse(uu, vv, 0.0, spec.arch_cut_y, spec.arch_cut_rx, spec.arch_cut_ry)
    d_body = _smax(d_body, -d_arch, 0.022)

    # 3. Convert body SDF to velvety 3D relief dome
    s_in = np.maximum(-d_body, 0.0)
    fw = max(spec.fillet_skirt_w, 1e-4)
    fillet = np.clip(1.0 - np.maximum(d_body, 0.0) / fw, 0.0, 1.0) ** 2 * 0.03

    if spec.round_cheeks_3d:
        # TRUE UNCLIPPED 3D SPHERICAL / ELLIPSOIDAL BUTT CHEEKS (ZERO flat top plateau!)
        # Crisp sculptural perimeter rise (body_bevel_w ~0.11-0.14 -> bold shadows on legs/flanks)
        # topped by full unclipped spherical twin butt cheeks bulging smoothly from 0.55 -> 1.00!
        t_wide = np.clip(s_in / max(spec.body_bevel_w, 0.10), 0.0, 1.0)
        h_pillow = np.sqrt(np.clip(1.0 - (1.0 - t_wide) ** 2, 0.0, 1.0))

        # True 3D spherical cheek domes (left cheek + right cheek + soft upper-rump arch)
        def _ellipsoid_dome(cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
            r2 = ((uu - cx) / rx) ** 2 + ((vv - cy) / ry) ** 2
            base = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
            return base * _smoothstep(1.0, 0.72, r2)

        # Twin plump butt cheeks positioned cleanly below & beside the 'x' dimple
        cheek_l = _ellipsoid_dome(-spec.cheek_dx, spec.cheek_cy, 0.275, 0.220)
        cheek_r = _ellipsoid_dome(+spec.cheek_dx, spec.cheek_cy, 0.275, 0.220)
        cheeks_pair = _smax(cheek_l, cheek_r, 0.24)
        upper_rump = _ellipsoid_dome(0.0, spec.rump_cy + 0.055, spec.rump_rx * 0.90, spec.rump_ry * 0.95)
        cheeks_3d = _smax(cheeks_pair, upper_rump * 0.88, 0.20)

        # Gentle sculptural gluteal crease strictly between the lower cheeks
        cleft_gluteal = np.exp(-((uu / 0.068) ** 2 + ((vv - (spec.cheek_cy - 0.065)) / 0.095) ** 2))

        # Bold legs & paws (0.76..1.00) cast crisp deep shadows while cheeks bulge even prouder above them!
        leg_depth = 0.76 + 0.24 * _smoothstep(0.05, 0.30, vv)
        body_inside = _smoothstep(0.0, 0.11, s_in)

        # Combine bold sculpted body base + true 3D spherical cheek domes — ZERO hard np.clip flattening!
        h_base = 0.04 + 0.52 * h_pillow * leg_depth
        h_cheeks = body_inside * (spec.cheek_puff_boost * cheeks_3d - spec.inner_cleft_depth * cleft_gluteal)
        h_body = np.where(d_body < 0.0, np.maximum(0.04, h_base + h_cheeks), fillet)

        # Smoothly normalize peak into [0, 1.0] via analytic scaling (never flat-clip!)
        norm_denom = 0.56 + spec.cheek_puff_boost
        h_body = h_body / max(norm_denom, 1e-6)
    else:
        # Smooth ellipsoidal-tanh blend (R1-R6 legacy mode)
        t_edge = np.clip(s_in / spec.body_bevel_w, 0.0, 1.0)
        h_edge = np.sqrt(np.clip(1.0 - (1.0 - t_edge) ** 2, 0.0, 1.0))
        h_smooth = np.tanh(s_in / (spec.body_bevel_w * 0.85))
        w_blend = _smoothstep(0.0, spec.body_bevel_w * 1.15, s_in)
        h_dome = (1.0 - w_blend) * h_edge + w_blend * (0.86 + 0.14 * h_smooth)
        h_body = np.where(d_body < 0.0, 0.04 + 0.88 * h_dome, fillet)

        rump_crown = np.exp(-((uu / (spec.rump_rx * 0.85)) ** 2 + ((vv - (spec.rump_cy - 0.01)) / (spec.rump_ry * 0.90)) ** 2))
        cheek_puff_l = np.exp(-(((uu + spec.cheek_dx) / 0.18) ** 2 + ((vv - spec.cheek_cy) / 0.17) ** 2))
        cheek_puff_r = np.exp(-(((uu - spec.cheek_dx) / 0.18) ** 2 + ((vv - spec.cheek_cy) / 0.17) ** 2))
        inner_cleft = np.exp(-((uu / 0.045) ** 2 + ((vv - (spec.arch_cut_y + spec.arch_cut_ry + 0.03)) / 0.065) ** 2))
        leg_taper = np.clip(0.80 + 0.20 * ((vv - 0.04) / 0.28), 0.80, 1.0)
        body_mask = np.clip(-d_body / 0.055, 0.0, 1.0)
        h_body = h_body * leg_taper + body_mask * (
            spec.cheek_puff_boost * rump_crown
            + (0.35 * spec.cheek_puff_boost) * (cheek_puff_l + cheek_puff_r)
            - spec.inner_cleft_depth * inner_cleft
        )
        h_body = np.clip(h_body, 0.0, 1.05)

    # 4. Graceful raised S-curved tubular tail (merges organically out of upper teardrop back!)
    tail_pts = _cubic_bezier(spec.tail_p0, spec.tail_p1, spec.tail_p2, spec.tail_p3, n=40)
    d_tail, r_tail = _sd_bezier_tube(
        uu, vv, tail_pts,
        r_start=spec.tail_r_start,
        r_end=spec.tail_r_end,
        tip_bulb=spec.tail_tip_bulb,
    )
    # True rounded tubular cross-section for the tail (smooth C1 profile)
    r_frac = np.clip((d_tail + r_tail) / np.maximum(r_tail, 1e-6), 0.0, 1.35)
    t_tube = np.sqrt(np.clip(1.0 - np.minimum(r_frac, 1.0) ** 2, 0.0, 1.0))
    tail_fillet = np.clip(1.0 - np.maximum(d_tail, 0.0) / fw, 0.0, 1.0) ** 2 * 0.04
    # Tail rises organically out of pear top and tapers slightly gentler in Z toward top curl
    tail_lift = 0.90 - 0.08 * np.clip((vv - 0.72) / 0.25, 0.0, 1.0)
    h_tail = np.where(d_tail < 0.0, 0.04 + (spec.tail_proud_ratio - 0.04) * t_tube * tail_lift, tail_fillet)

    # Velvety smooth union so the rump narrows seamlessly into the raised tail stem
    h = _smax(h_body, h_tail, 0.085)

    # Optional subtle crown leveling (ONLY in legacy mode; round_cheeks_3d keeps full round domes!)
    if flatten_crown and not spec.round_cheeks_3d:
        cap = spec.flat_crown_cap
        # Smoothly cap peaks at `cap` (min(h, cap)!) so mugs rest dead-flat while channels stay deep!
        h = _smin(h, np.full_like(h, cap), 0.06)

    # 5. Delicate, crisp true-45-deg square V-carved 'x' dimple tucked cleanly on the smooth plump rump
    ax = spec.x_arm_half * 0.70710678
    ay = ax / max(spec.x_aspect_yx, 0.4)
    cy = spec.x_cy
    # Evaluate distance in aspect-normalized metric coordinates so arms have uniform groove width!
    vv_scaled = (vv - cy) * spec.x_aspect_yx
    d_arm1 = _sd_capsule(uu, vv_scaled, -ax, -ax, ax, ax, 0.0)
    d_arm2 = _sd_capsule(uu, vv_scaled, -ax, ax, ax, -ax, 0.0)
    d_x = np.minimum(d_arm1, d_arm2)
    v_cut = np.clip(1.0 - d_x / spec.x_groove_hw, 0.0, 1.0)
    center_dot = np.clip(1.0 - np.hypot(uu, vv_scaled) / (spec.x_groove_hw * 1.05), 0.0, 1.0) * 0.12
    x_carve = np.clip(v_cut + center_dot, 0.0, 1.0) * (spec.x_depth_frac * np.clip(h, 0.0, 1.0))
    h = np.maximum(0.0, h - x_carve)

    return h


# ---------------------------------------------------------------------------
# 2. Structured Watertight Manifold Mesh Helpers
# ---------------------------------------------------------------------------

def _manifold_from_vf(verts: np.ndarray, faces: np.ndarray) -> mf.Manifold:
    """Create a guaranteed outward-oriented Manifold3D object from V/F arrays."""
    v = np.ascontiguousarray(verts, dtype=np.float32)
    f = np.ascontiguousarray(faces, dtype=np.uint32)
    # Compute signed volume to enforce positive outward CCW orientation
    v0 = v[f[:, 0]].astype(np.float64)
    v1 = v[f[:, 1]].astype(np.float64)
    v2 = v[f[:, 2]].astype(np.float64)
    signed_vol6 = np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2)))
    if signed_vol6 < 0.0:
        f = np.ascontiguousarray(f[:, [0, 2, 1]], dtype=np.uint32)
    mesh = mf.Mesh(vert_properties=v, tri_verts=f)
    m = mf.Manifold(mesh)
    if m.status() != mf.Error.NoError:
        raise RuntimeError(f"Manifold construction failed: {m.status()}")
    return m


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# 3. Concept 1 Coaster Builder — Stealth Modern Fluted & Collar-Ring Coaster
# ---------------------------------------------------------------------------

@dataclass
class CoasterSpec:
    outer_radius_mm: float = 50.0          # 100.0 mm OD universal mug coaster
    total_height_mm: float = 6.2           # sleek substantial stone-like feel
    bottom_chamfer_mm: float = 0.7         # zero elephant's foot, effortless stacking
    # Radial zones (R in mm)
    r_center_flat: float = 27.2            # smooth satin center mug plateau
    r_inner_bead_in: float = 27.6          # crisp inner architectural framing bead
    r_inner_bead_out: float = 29.8
    r_cat_in: float = 30.4                 # cat-butt filigree annular channel
    r_cat_out: float = 45.0                # 14.6 mm radial cat height
    r_outer_rim_in: float = 45.6           # crisp outer condensation-catching lip
    # Z elevations (mm from flat PEI Z=0)
    z_center_basin: float = 4.6            # clean recessed flat center
    z_inner_bead: float = 5.65             # co-planar with cat-butt crowns -> zero mug wobble!
    z_channel_floor: float = 3.65          # deep recessed channel for shadows & drips
    cat_relief_mm: float = 2.05            # cat peaks hit 3.65 + 2.0 = 5.65 mm (flush w/ inner bead!)
    z_outer_rim: float = 6.2               # +0.55 mm gentle outer drip lip
    # Motif layout
    n_cats: int = 22                       # 22 plump cats shoulder-to-shoulder
    samples_per_cat_u: int = 38            # ~0.30 mm angular resolution
    radial_samples_cat: int = 62           # ~0.23 mm radial resolution
    # Optional smoothing sigma (lower = crisper carved relief)
    smooth_sigma: float = 0.55
    add_foundry_mark: bool = True
    foundry_shield_w_mm: float = 24.0
    foundry_depth_mm: float = 0.18         # Strictly < 0.20mm Layer 1: crisp PEI stamp on L1, 100% closed before L2 (ZERO Bambu warnings at any layer height!)


def build_stealth_coaster(
    spec: CoasterSpec = CoasterSpec(),
    motif: CatButtMotifSpec = CatButtMotifSpec(),
) -> mf.Manifold:
    """
    Build a 100% watertight, support-free Stealth Modern Cat-Butt Filigree Coaster.
    Paws point outward (wider arc) and raised S-tails sweep inward (tighter arc),
    so the cats on the front edge facing you stand right-side up — matching Concept 1.
    """
    n_th = spec.n_cats * spec.samples_per_cat_u
    thetas = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)

    # Construct non-uniform radial profile with concentrated resolution across the cat ring
    r_segs = [
        np.linspace(1.5, spec.r_center_flat - 0.6, 5, endpoint=False),
        np.linspace(spec.r_center_flat - 0.6, spec.r_inner_bead_in, 3, endpoint=False),
        np.linspace(spec.r_inner_bead_in, spec.r_inner_bead_out, 8, endpoint=False),
        np.linspace(spec.r_inner_bead_out, spec.r_cat_in, 4, endpoint=False),
        np.linspace(spec.r_cat_in, spec.r_cat_out, spec.radial_samples_cat, endpoint=False),
        np.linspace(spec.r_cat_out, spec.r_outer_rim_in, 4, endpoint=False),
        np.linspace(spec.r_outer_rim_in, spec.outer_radius_mm - 0.7, 8, endpoint=False),
        np.array([
            spec.outer_radius_mm - 0.35,
            spec.outer_radius_mm - 0.10,
            spec.outer_radius_mm,
        ]),
    ]
    rs = np.concatenate(r_segs)
    n_r = len(rs)

    # Evaluate base radial Z profile (smooth architectural moldings)
    z_base = np.full_like(rs, spec.z_channel_floor)
    # 1. Center flat satin basin
    m_center = rs <= spec.r_inner_bead_in
    z_base = np.where(m_center, spec.z_center_basin, z_base)
    # Smooth fillet from center basin up to inner bead
    t_in_up = _smoothstep(spec.r_center_flat - 0.5, spec.r_inner_bead_in + 0.55, rs)
    t_in_dn = 1.0 - _smoothstep(spec.r_inner_bead_out - 0.55, spec.r_cat_in + 0.15, rs)
    inner_bead_profile = t_in_up * t_in_dn
    z_base = np.where(
        (rs >= spec.r_center_flat - 0.5) & (rs <= spec.r_cat_in + 0.15),
        spec.z_channel_floor
        + (spec.z_center_basin - spec.z_channel_floor) * (1.0 - _smoothstep(spec.r_inner_bead_in, spec.r_inner_bead_out, rs))
        + (spec.z_inner_bead - spec.z_channel_floor) * inner_bead_profile
        - (spec.z_center_basin - spec.z_channel_floor) * inner_bead_profile * (1.0 - _smoothstep(spec.r_inner_bead_in, spec.r_inner_bead_out, rs)),
        z_base,
    )
    # Cleaner exact piecewise base profile (avoid double-counting):
    z_base = np.full_like(rs, spec.z_channel_floor)
    for idx, r in enumerate(rs):
        if r <= spec.r_center_flat:
            z_base[idx] = spec.z_center_basin
        elif r < spec.r_inner_bead_in + 0.45:
            t = (r - spec.r_center_flat) / (spec.r_inner_bead_in + 0.45 - spec.r_center_flat)
            t = t * t * (3.0 - 2.0 * t)
            z_base[idx] = spec.z_center_basin + (spec.z_inner_bead - spec.z_center_basin) * t
        elif r <= spec.r_inner_bead_out - 0.45:
            z_base[idx] = spec.z_inner_bead
        elif r < spec.r_cat_in:
            t = (r - (spec.r_inner_bead_out - 0.45)) / (spec.r_cat_in - (spec.r_inner_bead_out - 0.45))
            t = t * t * (3.0 - 2.0 * t)
            z_base[idx] = spec.z_inner_bead + (spec.z_channel_floor - spec.z_inner_bead) * t
        elif r <= spec.r_cat_out:
            z_base[idx] = spec.z_channel_floor
        elif r < spec.r_outer_rim_in + 0.65:
            t = (r - spec.r_cat_out) / (spec.r_outer_rim_in + 0.65 - spec.r_cat_out)
            t = t * t * (3.0 - 2.0 * t)
            z_base[idx] = spec.z_channel_floor + (spec.z_outer_rim - spec.z_channel_floor) * t
        elif r <= spec.outer_radius_mm - 0.75:
            z_base[idx] = spec.z_outer_rim
        else:
            # Smooth rounded outer lip chamfer down to vertical side wall
            t = (r - (spec.outer_radius_mm - 0.75)) / 0.75
            z_base[idx] = spec.z_outer_rim - 0.65 * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))

    # Evaluate 2D grid (n_th, n_r) for top surface
    TH, RR = np.meshgrid(thetas, rs, indexing="ij")
    ZZ = np.broadcast_to(z_base[None, :], TH.shape).copy()

    # Map cat-butt ring: paws at r_cat_out (v=0), curled S-tails toward r_cat_in (v=1)
    cat_mask = (RR >= spec.r_cat_in) & (RR <= spec.r_cat_out)
    sector = 2.0 * math.pi / spec.n_cats
    u_local = ((TH % sector) / sector) - 0.5  # in [-0.5, 0.5]
    v_local = (spec.r_cat_out - RR) / (spec.r_cat_out - spec.r_cat_in)  # 0 at outer rim, 1 at inner bead

    # Subtle radial perspective compensation so hips & tails feel naturally proportioned on polar arc
    r_ref = 0.5 * (spec.r_cat_in + spec.r_cat_out)
    u_metric = u_local * (RR / r_ref)

    h_cat = eval_cat_butt_relief(u_metric, v_local, spec=motif, flatten_crown=True)
    # Softly fade strictly to zero right at channel boundaries so relief sits cleanly inside channel
    edge_fade = _smoothstep(0.0, 0.035, v_local) * _smoothstep(1.0, 0.965, v_local)
    h_cat = np.where(cat_mask, h_cat * edge_fade, 0.0)
    # Gentle micro-smoothing removes grid aliasing while keeping relief & 'x' razor-crisp
    if spec.smooth_sigma > 0.0:
        h_cat = gaussian_filter(h_cat, sigma=(spec.smooth_sigma, spec.smooth_sigma), mode=("wrap", "nearest"))
    ZZ += h_cat * spec.cat_relief_mm

    # Assemble closed solid vertices:
    #   [0]                         : top center vertex (0, 0, z_center_basin)
    #   [1 .. 1 + n_th * n_r - 1]   : top polar surface rings (ring 0..n_r-1)
    #   outer vertical wall ring at Z = bottom_chamfer_mm (radius = outer_radius_mm)
    #   bottom chamfer edge ring at Z = 0.0 (radius = outer_radius_mm - bottom_chamfer_mm)
    #   bottom center vertex (0, 0, 0.0)
    verts_list = []
    # 0: top center
    verts_list.append(np.array([[0.0, 0.0, spec.z_center_basin]], dtype=np.float64))

    # Top surface rings: shape (n_th, n_r, 3) -> flatten row-major (i * n_r + j)
    X_top = RR * np.cos(TH)
    Y_top = RR * np.sin(TH)
    V_top = np.stack([X_top, Y_top, ZZ], axis=-1).reshape(-1, 3)
    top_start = 1
    verts_list.append(V_top)

    # Outer side bottom-chamfer upper ring (Z = bottom_chamfer_mm, R = outer_radius_mm)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    side_ring_start = top_start + n_th * n_r
    V_side = np.stack([
        spec.outer_radius_mm * cos_t,
        spec.outer_radius_mm * sin_t,
        np.full(n_th, spec.bottom_chamfer_mm),
    ], axis=-1)
    verts_list.append(V_side)

    # Bottom flat perimeter ring (Z = 0.0, R = outer_radius_mm - bottom_chamfer_mm)
    bot_ring_start = side_ring_start + n_th
    r_bot = spec.outer_radius_mm - spec.bottom_chamfer_mm
    V_bot_ring = np.stack([r_bot * cos_t, r_bot * sin_t, np.zeros(n_th)], axis=-1)
    verts_list.append(V_bot_ring)

    # Bottom center vertex
    bot_center_idx = bot_ring_start + n_th
    verts_list.append(np.array([[0.0, 0.0, 0.0]], dtype=np.float64))

    V = np.vstack(verts_list)

    # Build outward CCW triangles (vectorized!)
    faces_list = []
    i_idx = np.arange(n_th, dtype=np.uint32)
    i_nxt = (i_idx + 1) % n_th

    # Top center fan -> ring 0 (normal +Z: 0, ring0[i], ring0[i+1])
    f_top_fan = np.stack([
        np.zeros(n_th, dtype=np.uint32),
        top_start + i_idx * n_r,
        top_start + i_nxt * n_r,
    ], axis=-1)
    faces_list.append(f_top_fan)

    # Top grid quads (ring j to j+1)
    ii = np.repeat(i_idx, n_r - 1)
    ii_n = np.repeat(i_nxt, n_r - 1)
    jj = np.tile(np.arange(n_r - 1, dtype=np.uint32), n_th)
    p00 = top_start + ii * n_r + jj
    p10 = top_start + ii_n * n_r + jj
    p01 = top_start + ii * n_r + (jj + 1)
    p11 = top_start + ii_n * n_r + (jj + 1)
    # Outward +Z: (p00, p01, p11) and (p00, p11, p10)
    faces_list.append(np.stack([p00, p01, p11], axis=-1))
    faces_list.append(np.stack([p00, p11, p10], axis=-1))

    # Outer rim last ring -> side_ring (normal +R)
    top_outer_i = top_start + i_idx * n_r + (n_r - 1)
    top_outer_n = top_start + i_nxt * n_r + (n_r - 1)
    side_i = side_ring_start + i_idx
    side_n = side_ring_start + i_nxt
    faces_list.append(np.stack([top_outer_i, side_i, side_n], axis=-1))
    faces_list.append(np.stack([top_outer_i, side_n, top_outer_n], axis=-1))

    # Bottom chamfer: side_ring -> bot_ring
    bot_i = bot_ring_start + i_idx
    bot_n = bot_ring_start + i_nxt
    faces_list.append(np.stack([side_i, bot_i, bot_n], axis=-1))
    faces_list.append(np.stack([side_i, bot_n, side_n], axis=-1))

    # Bottom flat disk fan (normal -Z: bot_center, bot_n, bot_i)
    f_bot_fan = np.stack([
        np.full(n_th, bot_center_idx, dtype=np.uint32),
        bot_n,
        bot_i,
    ], axis=-1)
    faces_list.append(f_bot_fan)

    F = np.vstack(faces_list)
    m = _manifold_from_vf(V, F)

    if spec.add_foundry_mark:
        m = dfam.print_assembly.apply_foundry_mark_to_flat_face(
            m,
            center_xyz=(0.0, 0.0, 0.0),
            face_normal="-z",
            shield_width_mm=spec.foundry_shield_w_mm,
            max_depth_mm=spec.foundry_depth_mm,
            grid_step_mm=0.16,
        )

    return m


# ---------------------------------------------------------------------------
# 4. Concept 1 Caddy Builder — Fluted Architectural Cylinder + Cat-Butt Collar
# ---------------------------------------------------------------------------

@dataclass
class CaddySpec:
    inner_radius_mm: float = 51.3          # 102.6 mm ID (+1.3 mm radial clearance on 100 mm coaster!)
    wall_base_radius_mm: float = 55.6      # 4.3 mm solid structural wall
    floor_thickness_mm: float = 4.4        # sturdy weighted base
    total_height_mm: float = 46.0          # holds 6 coasters (37.2 mm) + 4.4 mm floor + 4.4 mm lip!
    bottom_chamfer_mm: float = 1.6         # clean base bevel
    # Architectural vertical flutes (lower section)
    flute_z_bot: float = 2.0
    flute_z_top: float = 26.8
    base_plinth_z_top: float = 2.6         # clean smooth architectural foot collar below flutes
    n_flutes: int = 72                     # crisp Scandinavian architectural flutes
    flute_depth_mm: float = 1.05           # raised flute crest radius = wall_base + flute_depth
    flute_sharpness: float = 0.72          # lower = fuller reeds with crisper shadow troughs
    # Stepped horizontal belt molding between flutes and frieze
    belt_z_bot: float = 26.8
    belt_z_top: float = 28.4
    belt_protrude_mm: float = 1.35
    # Upper cat-butt frieze collar band
    frieze_z_bot: float = 28.6
    frieze_z_top: float = 42.2             # 13.6 mm frieze height
    frieze_recess_mm: float = 0.0          # recessed background channel behind cats for deep shadow!
    frieze_relief_mm: float = 2.15         # lush sculpted relief, overhang-clamped -> 0% supports!
    n_frieze_cats: int = 26                # integer intact cats wrapping the solid arc (ZERO sliced cats!)
    max_overhang_deg: float = 46.0         # hard mathematical guarantee for support-free printing
    smooth_sigma: float = 0.55             # micro-smoothing sigma
    # Top crown rim
    crown_z_bot: float = 42.2
    crown_protrude_mm: float = 2.15        # flush with frieze peaks for luxury architectural line
    # Front U-shaped finger thumb slot (centered at -Y, theta = -pi/2)
    slot_width_mm: float = 26.0            # generous thumb width
    slot_bottom_z_mm: float = 10.0         # reaches right down to bottom coaster
    slot_frame_width_mm: float = 3.2       # continuous raised U-border framing the thumb cutout!
    slot_top_flare_mm: float = 2.5         # gentle rounded top corner flare on U-slot
    # Mesh resolution
    n_theta: int = 720                     # 0.5-deg angular step (~0.48 mm)
    n_z_outer: int = 160                   # ~0.28 mm vertical step across frieze
    add_foundry_mark: bool = True
    foundry_shield_w_mm: float = 26.0
    foundry_depth_mm: float = 0.18         # Strictly < 0.20mm Layer 1: crisp PEI stamp on L1, 100% closed before L2 (ZERO Bambu warnings at any layer height!)


def _enforce_upward_overhang_limit(
    r_grid: np.ndarray,
    z_coords: np.ndarray,
    max_overhang_deg: float = 46.0,
) -> np.ndarray:
    """
    Scan upward in Z and clamp dr/dz <= tan(max_overhang_deg) so every outward
    step (flute start, belt molding, cat paws, leg arch, tail underside, crown
    lip) ramps out at <= max_overhang_deg from vertical -> 0.0% overhang fails!
    """
    out = r_grid.copy()
    tan_lim = math.tan(math.radians(max_overhang_deg))
    for j in range(1, len(z_coords)):
        dz = z_coords[j] - z_coords[j - 1]
        if dz > 0.0:
            out[:, j] = np.minimum(out[:, j], out[:, j - 1] + dz * tan_lim)
    return out


def build_stealth_caddy(
    spec: CaddySpec = CaddySpec(),
    motif: CatButtMotifSpec = CatButtMotifSpec(),
) -> mf.Manifold:
    """
    Build a 100% watertight, support-free Stealth Modern Fluted & Cat-Butt
    Collar-Frieze Coaster Caddy matching Concept 1:
      - Vertically fluted lower architectural body
      - Stepped horizontal belt molding
      - Continuous standing cat-butt frieze band with ZERO sliced cats at slot
      - Smooth crown rim flowing continuously down around the front U-thumb slot
      - Recessed COSPLAY / DAD 3D Foundry Shield on the flat Z=0 underside
    """
    n_th = spec.n_theta
    thetas = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)

    # Compute angular span of the front U-slot + its raised U-frame border (centered at theta = -pi/2)
    r_mid = spec.wall_base_radius_mm + 1.0
    slot_half_w = 0.5 * spec.slot_width_mm
    slot_frame_outer_hw = slot_half_w + spec.slot_frame_width_mm
    # Exact half-angle of the framed front slot in radians
    slot_frame_half_ang = math.asin(min(0.95, (slot_frame_outer_hw + 1.6) / r_mid))

    # Build vertical Z profile nodes (concentrated on frieze & moldings)
    z_segs = [
        np.array([0.0, 0.4, 0.8, 1.2, spec.bottom_chamfer_mm]),
        np.linspace(spec.bottom_chamfer_mm + 0.4, spec.flute_z_top, 28, endpoint=False),
        np.linspace(spec.flute_z_top, spec.belt_z_top, 10, endpoint=False),
        np.linspace(spec.belt_z_top, spec.frieze_z_bot, 4, endpoint=False),
        np.linspace(spec.frieze_z_bot, spec.frieze_z_top, 104, endpoint=False),
        np.linspace(spec.frieze_z_top, spec.total_height_mm - 0.9, 14, endpoint=False),
        np.array([
            spec.total_height_mm - 0.55,
            spec.total_height_mm - 0.25,
            spec.total_height_mm,
        ]),
    ]
    zs = np.unique(np.concatenate(z_segs))
    n_z = len(zs)

    TH, ZZ = np.meshgrid(thetas, zs, indexing="ij")

    # Signed angular offset from front center (-pi/2), wrapped to [-pi, pi]
    dth_front = (TH + 0.5 * math.pi + math.pi) % (2.0 * math.pi) - math.pi
    abs_dth = np.abs(dth_front)

    # Start outer radius at clean base cylinder
    RR = np.full_like(TH, spec.wall_base_radius_mm, dtype=np.float64)

    # 1. Bottom base bevel (Z in [0, bottom_chamfer_mm]) + clean smooth architectural base foot plinth
    base_mask = ZZ < spec.bottom_chamfer_mm
    RR = np.where(
        base_mask,
        spec.wall_base_radius_mm - (spec.bottom_chamfer_mm - ZZ),
        RR,
    )
    plinth_env = _smoothstep(spec.bottom_chamfer_mm - 0.1, spec.bottom_chamfer_mm + 0.35, ZZ) * (
        1.0 - _smoothstep(spec.base_plinth_z_top - 0.25, spec.base_plinth_z_top + 0.35, ZZ)
    )
    RR = np.maximum(RR, spec.wall_base_radius_mm + 0.55 * plinth_env)

    # 2. Lower vertical architectural flutes (smoothly stop outside the U-slot frame!)
    # Compute smooth horizontal distance to the U-slot cutout silhouette in cylindrical unrolled coords (s, z)
    s_front = dth_front * r_mid  # arc distance from front center in mm
    u_slot_arc_center_z = spec.slot_bottom_z_mm + slot_half_w
    # Signed distance to U-slot interior cutout in (s, z)
    d_to_slot = np.where(
        ZZ >= u_slot_arc_center_z,
        np.abs(s_front) - slot_half_w,
        np.hypot(s_front, ZZ - u_slot_arc_center_z) - slot_half_w,
    )

    # Flutes mask: inside flute Z-band (cleanly above base plinth) and outside U-slot raised border
    flute_start = max(spec.flute_z_bot, spec.base_plinth_z_top + 0.3)
    flute_z_env = _smoothstep(flute_start - 0.2, flute_start + 0.7, ZZ) * (
        1.0 - _smoothstep(spec.flute_z_top - 0.7, spec.flute_z_top + 0.05, ZZ)
    )
    outside_slot_frame = _smoothstep(spec.slot_frame_width_mm + 0.6, spec.slot_frame_width_mm + 1.8, d_to_slot)
    # Crisp rounded vertical ribs (classic Scandinavian fluting: sharp grooves, pillowy convex reeds)
    flute_wave = np.power(0.5 + 0.5 * np.cos(spec.n_flutes * dth_front), spec.flute_sharpness)
    RR += spec.flute_depth_mm * flute_wave * flute_z_env * outside_slot_frame

    # 3. Horizontal stepped belt molding (dividing flutes from cat-butt frieze)
    belt_env = _smoothstep(spec.belt_z_bot - 0.45, spec.belt_z_bot + 0.25, ZZ) * (
        1.0 - _smoothstep(spec.belt_z_top - 0.25, spec.belt_z_top + 0.20, ZZ)
    )
    RR = np.maximum(RR, spec.wall_base_radius_mm + spec.belt_protrude_mm * belt_env * outside_slot_frame)

    # 4. Upper sculpted Cat-Butt Frieze Band (ZERO sliced cats at the U-slot!)
    frieze_arc = 2.0 * math.pi - 2.0 * slot_frame_half_ang
    # Map angle starting right after the right edge of the U-slot frame around the back to the left edge
    ang_from_start = (dth_front - slot_frame_half_ang) % (2.0 * math.pi)
    in_frieze_arc = ang_from_start <= frieze_arc
    in_frieze_z = (ZZ >= spec.frieze_z_bot) & (ZZ <= spec.frieze_z_top)

    # Optional recessed frieze channel behind the cats for dramatic carved stone shadow depth!
    # Starts gently above frieze_z_bot so the cornice shelf physically supports the cat paws!
    if spec.frieze_recess_mm > 0.0:
        recess_z = _smoothstep(spec.frieze_z_bot + 0.15, spec.frieze_z_bot + 0.65, ZZ) * (
            1.0 - _smoothstep(spec.frieze_z_top - 0.50, spec.frieze_z_top + 0.05, ZZ)
        )
        RR -= spec.frieze_recess_mm * recess_z * outside_slot_frame

    cat_ang = frieze_arc / spec.n_frieze_cats
    u_frieze = ((ang_from_start % cat_ang) / cat_ang) - 0.5
    v_frieze = (ZZ - spec.frieze_z_bot) / (spec.frieze_z_top - spec.frieze_z_bot)

    h_frieze = eval_cat_butt_relief(u_frieze, v_frieze, spec=motif, flatten_crown=False)
    # Fade cleanly right at the arc ends & Z edges so the first/last cats sit intact beside the U-frame
    arc_end_margin = 0.010  # radians (~0.55 mm clean margin)
    arc_fade = _smoothstep(0.0, arc_end_margin, ang_from_start) * _smoothstep(frieze_arc, frieze_arc - arc_end_margin, ang_from_start)
    z_frieze_fade = _smoothstep(0.0, 0.02, v_frieze) * _smoothstep(1.0, 0.97, v_frieze)
    h_frieze = np.where(in_frieze_arc & in_frieze_z, h_frieze * arc_fade * z_frieze_fade, 0.0)
    if spec.smooth_sigma > 0.0:
        h_frieze = gaussian_filter(h_frieze, sigma=(spec.smooth_sigma, spec.smooth_sigma), mode=("wrap", "nearest"))
    frieze_bg_r = spec.wall_base_radius_mm - spec.frieze_recess_mm
    RR = np.maximum(RR, frieze_bg_r + spec.frieze_relief_mm * h_frieze)

    # 5. Architectural Top Crown Rim (flows seamlessly into the U-slot frame border!)
    crown_env = _smoothstep(spec.crown_z_bot - 0.6, spec.crown_z_bot + 1.2, ZZ)
    crown_r = spec.wall_base_radius_mm + spec.crown_protrude_mm * crown_env
    # Gentle rounded top chamfer right at the top rim edge (last 0.9 mm)
    top_t = np.clip((ZZ - (spec.total_height_mm - 0.85)) / 0.85, 0.0, 1.0)
    crown_r -= 0.75 * (1.0 - np.sqrt(np.clip(1.0 - top_t * top_t, 0.0, 1.0)))
    RR = np.maximum(RR, crown_r)

    # 6. Continuous Raised U-Slot Frame Molding (matches Concept 1!)
    # Smooth proud collar tracing d_to_slot in [-1.5, slot_frame_width_mm]
    u_frame_env = 1.0 - _smoothstep(spec.slot_frame_width_mm - 0.9, spec.slot_frame_width_mm + 0.5, d_to_slot)
    u_frame_r = spec.wall_base_radius_mm + spec.crown_protrude_mm * u_frame_env * _smoothstep(spec.bottom_chamfer_mm, spec.bottom_chamfer_mm + 1.5, ZZ)
    RR = np.maximum(RR, u_frame_r)

    # 7. HARD MATHEMATICAL DfAM OVERHANG GUARANTEE (<= 46 deg everywhere on outer wall!)
    RR = _enforce_upward_overhang_limit(RR, zs, max_overhang_deg=spec.max_overhang_deg)

    # Construct closed hollow cup solid (outer wall + smooth rounded top rim + straight inner cavity + flat bottom)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    # Inner profile goes from top rim down to interior floor, then to center (0, 0, floor_thickness)
    # Rings ordered continuously from bottom center -> outer base -> outer wall -> top rim -> inner wall -> interior floor center
    r_in = spec.inner_radius_mm
    z_top = spec.total_height_mm
    z_flr = spec.floor_thickness_mm

    # Build a single profile grid of rings (n_th, n_prof) so the entire cup is ONE closed manifold!
    # Ring sequence:
    #   0 .. n_z - 1         : outer wall (z = zs[0..n_z-1], r = RR[:, j])
    #   top rim inner bevel  : (r_in + 1.8, z_top), (r_in + 0.65, z_top), (r_in, z_top - 0.65)
    #   inner cavity wall    : (r_in, z_flr + 1.2), (r_in - 1.0, z_flr)  [1.0 mm interior floor fillet]
    inner_rings_rz = [
        (r_in + 1.6, z_top),
        (r_in + 0.55, z_top - 0.12),
        (r_in, z_top - 0.70),
        (r_in, z_flr + 1.0),
        (r_in - 1.0, z_flr),
    ]
    n_in = len(inner_rings_rz)
    n_prof = n_z + n_in

    R_all = np.zeros((n_th, n_prof), dtype=np.float64)
    Z_all = np.zeros((n_th, n_prof), dtype=np.float64)
    R_all[:, :n_z] = RR
    Z_all[:, :n_z] = ZZ
    for k, (rk, zk) in enumerate(inner_rings_rz):
        R_all[:, n_z + k] = rk
        Z_all[:, n_z + k] = zk

    X_all = R_all * cos_t[:, None]
    Y_all = R_all * sin_t[:, None]
    V_rings = np.stack([X_all, Y_all, Z_all], axis=-1).reshape(-1, 3)

    # Vertices:
    #   0                      : bottom center (0, 0, 0)
    #   1 .. 1 + n_th*n_prof-1 : profile rings
    #   last                   : interior floor center (0, 0, z_flr)
    v_bot_center = np.array([[0.0, 0.0, 0.0]], dtype=np.float64)
    v_flr_center = np.array([[0.0, 0.0, z_flr]], dtype=np.float64)
    V = np.vstack([v_bot_center, V_rings, v_flr_center])
    ring_start = 1
    flr_center_idx = ring_start + n_th * n_prof

    i_idx = np.arange(n_th, dtype=np.uint32)
    i_nxt = (i_idx + 1) % n_th

    faces_list = []
    # Bottom disk fan (normal -Z: 0, ring0[i+1], ring0[i])
    faces_list.append(np.stack([
        np.zeros(n_th, dtype=np.uint32),
        ring_start + i_nxt * n_prof,
        ring_start + i_idx * n_prof,
    ], axis=-1))

    # Continuous profile quads from ring j -> j+1
    ii = np.repeat(i_idx, n_prof - 1)
    ii_n = np.repeat(i_nxt, n_prof - 1)
    jj = np.tile(np.arange(n_prof - 1, dtype=np.uint32), n_th)
    p00 = ring_start + ii * n_prof + jj
    p10 = ring_start + ii_n * n_prof + jj
    p01 = ring_start + ii * n_prof + (jj + 1)
    p11 = ring_start + ii_n * n_prof + (jj + 1)
    # Going UP the outer wall (j -> j+1), outward normal is +R: (p00, p10, p11) & (p00, p11, p01)
    faces_list.append(np.stack([p00, p10, p11], axis=-1))
    faces_list.append(np.stack([p00, p11, p01], axis=-1))

    # Interior floor disk fan (normal +Z: flr_center, last_ring[i], last_ring[i+1])
    last_i = ring_start + i_idx * n_prof + (n_prof - 1)
    last_n = ring_start + i_nxt * n_prof + (n_prof - 1)
    faces_list.append(np.stack([
        np.full(n_th, flr_center_idx, dtype=np.uint32),
        last_i,
        last_n,
    ], axis=-1))

    F = np.vstack(faces_list)
    cup = _manifold_from_vf(V, F)

    # 8. Boolean-subtract the clean front U-shaped thumb cutout (with subtle edge-relieving top flare!)
    # Oriented along -Y (cutting from Y = -30 to Y = -75)
    # Build 2D U-profile in (X, Z) with semicircle bottom at Z = slot_bottom_z + slot_half_w
    u_cx = 0.0
    u_cz = spec.slot_bottom_z_mm + slot_half_w
    n_arc = 36
    ang_arc = np.linspace(math.pi, 2.0 * math.pi, n_arc)
    pts_u = []
    # Left top flare (gentle rounded top corner so fingers never catch a sharp corner!)
    flare = spec.slot_top_flare_mm
    pts_u.append((-slot_half_w - flare, z_top + 4.0))
    pts_u.append((-slot_half_w - flare, z_top + 0.1))
    for k in range(1, 9):
        a = 0.5 * math.pi * (k / 8.0)
        pts_u.append((
            -slot_half_w - flare + flare * math.sin(a),
            z_top - flare + flare * math.cos(a),
        ))
    # Bottom U semicircle
    for a in ang_arc:
        pts_u.append((u_cx + slot_half_w * math.cos(a), u_cz + slot_half_w * math.sin(a)))
    # Right top flare
    for k in range(0, 8):
        a = 0.5 * math.pi * (k / 8.0)
        pts_u.append((
            slot_half_w + flare - flare * math.cos(a),
            z_top - flare + flare * math.sin(a),
        ))
    pts_u.append((slot_half_w + flare, z_top + 0.1))
    pts_u.append((slot_half_w + flare, z_top + 4.0))

    u_poly = mf.CrossSection([pts_u])
    # Extrude along +Z (depth 42 mm), then rotate so extrusion runs along -Y across the front wall
    u_cutter = mf.Manifold.extrude(u_poly, 42.0)
    # Rotate +90 around X maps (X, Y_2d=Z_target, Z_ext) -> (X, -Z_ext, Y_2d=Z_target)!
    u_cutter = u_cutter.rotate([90.0, 0.0, 0.0]).translate([0.0, -34.0, 0.0])
    cup = cup - u_cutter

    # 9. Embed Primary Armorer's Shield (`COSPLAY / DAD 3D`) on the flat Z=0 underside
    if spec.add_foundry_mark:
        cup = dfam.print_assembly.apply_foundry_mark_to_flat_face(
            cup,
            center_xyz=(0.0, 0.0, 0.0),
            face_normal="-z",
            shield_width_mm=spec.foundry_shield_w_mm,
            max_depth_mm=spec.foundry_depth_mm,
            grid_step_mm=0.16,
        )

    return cup


# ---------------------------------------------------------------------------
# 5. Composite Display Scene Assembly (Matches Concept 1 Hero Composition!)
# ---------------------------------------------------------------------------

def build_showcase_assembly(
    coaster: mf.Manifold,
    caddy: mf.Manifold,
    coaster_h_mm: float = 6.2,
    caddy_floor_mm: float = 4.4,
    n_stacked: int = 5,
) -> mf.Manifold:
    """
    Assemble a non-printing showcase scene matching Concept 1's hero composition:
      - Foreground-left: 1 Coaster lying flat at (-68, -22, 0)
      - Background-right: Caddy at (+56, +12, 0) holding `n_stacked` coasters inside!
    Used strictly for AutoLab studio comparison renders against Concept 1.
    """
    parts = [
        coaster.translate([-68.0, -24.0, 0.0]),
        caddy.translate([54.0, 12.0, 0.0]),
    ]
    for i in range(n_stacked):
        # Tiny 0.12 mm visual gap between stacked coasters so every coaster rim reads cleanly
        z_i = caddy_floor_mm + 0.05 + i * (coaster_h_mm + 0.08)
        parts.append(coaster.translate([54.0, 12.0, z_i]))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)
