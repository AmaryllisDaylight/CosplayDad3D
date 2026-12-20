#!/usr/bin/env python3
"""
EmberCore Non-Tripo Openwork Filigree Primitives Library — V3 Museum-Grade Engine
=================================================================================
Pure-analytical `manifold3d` + `numpy` CAD engine for FLAT-BACKED (`Z = 0.0`), 3-TIER
PIERCED OPENWORK METALWORK FILIGREE PANELS (`160.0 x 100.0 mm`, `42-50%` backlit LED
aperture, `open=0`, `non-manifold=0`, `islands=1`, ZERO supports on FDM!).

V3 Hard-Won Fixes Baked Permanently Into Every Primitive:
  1. ZERO Coplanar `Z = 0` Booleans: All rails & sweeps extend to `z_bot = -0.35..-0.45`
     before `clip_openwork_panel` slices cleanly at `Z = 0.0` (eliminates Z=0 skin artifacts!).
  2. Low-Profile Beveled Concave Cushion Clasps (`z_max = z_top + 0.25`, ZERO volcano chimneys!).
  3. Smooth Forged Botanical Leaves (`build_smooth_botanical_leaf` — ZERO dino-spike wedges!)
     + Tapered Calligraphic Fleur Finials (`build_tapered_fleur_finial` — zero leaves in gothic/Celtic!).
  4. Wedge-Free 8-Petal Continuous Trefoil-Cusped Gothic Rose Windows + 144-pt Quatrefoils!
  5. Optional Chamfered Vertical Side Stiles (`add_side_stiles`) for flat gallery test prints
     (toggle `False` when wrapping 360° seamlessly onto cylindrical staff sleeves!).
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import blitz_cad_qa as qa
import cap_primitives_lib as cp

PANEL_W = 160.0
PANEL_H = 100.0


# ==============================================================================
# 1. FLAT-BACKED (SLICED CLEANLY AT Z = 0) 3-TIER OPENWORK SWEEP KERNEL
# ==============================================================================
def _openwork_profile(profile_kind: str, hw: float, z_top: float, z_bot: float = -0.35) -> list[tuple[float, float]]:
    """
    `z_top` is the ABSOLUTE top Z height above the Z = 0 backplane (NEVER `z_bot + hz`!).
    Every cross-section extends cleanly down to `z_bot < 0` so `clip_openwork_panel`
    cuts a 100% coplanar-free razor-clean bottom face at `Z = 0.0`!
    """
    hz = max(z_top, 0.5)
    zb_eff = max(z_bot, 0.0)
    dh = max(hz - zb_eff, 0.25)
    def zl(f: float) -> float:
        return zb_eff + dh * f

    if profile_kind == "bark_vine":
        return [
            (-hw * 1.00, z_bot), (+hw * 1.00, z_bot),
            (+hw * 0.96, zl(0.42)), (+hw * 0.78, zl(0.82)),
            (+hw * 0.56, zl(0.90)), (+hw * 0.36, zl(0.72)),
            (+hw * 0.20, zl(0.96)), (0.0,        zl(1.00)),
            (-hw * 0.20, zl(0.96)), (-hw * 0.36, zl(0.72)),
            (-hw * 0.56, zl(0.90)), (-hw * 0.78, zl(0.82)),
            (-hw * 0.96, zl(0.42)),
        ]
    elif profile_kind == "triple_celtic":
        return [
            (-hw * 1.00, z_bot), (+hw * 1.00, z_bot),
            (+hw * 0.98, zl(0.62)), (+hw * 0.74, zl(0.95)),
            (+hw * 0.48, zl(0.93)), (+hw * 0.34, zl(0.64)),
            (+hw * 0.18, zl(0.96)), (0.0,        zl(1.00)),
            (-hw * 0.18, zl(0.96)), (-hw * 0.34, zl(0.64)),
            (-hw * 0.48, zl(0.93)), (-hw * 0.74, zl(0.95)),
            (-hw * 0.98, zl(0.62)),
        ]
    elif profile_kind == "molded_tracery":
        return [
            (-hw * 1.00, z_bot), (+hw * 1.00, z_bot),
            (+hw * 0.98, zl(0.46)), (+hw * 0.68, zl(0.64)),
            (+hw * 0.46, zl(0.66)), (+hw * 0.28, zl(0.94)),
            (0.0,        zl(1.00)), (-hw * 0.28, zl(0.94)),
            (-hw * 0.46, zl(0.66)), (-hw * 0.68, zl(0.64)),
            (-hw * 0.98, zl(0.46)),
        ]
    elif profile_kind == "repousse_dome":
        return [
            (-hw * 1.00, z_bot), (+hw * 1.00, z_bot),
            (+hw * 0.98, zl(0.36)), (+hw * 0.86, zl(0.70)),
            (+hw * 0.60, zl(0.91)), (+hw * 0.28, zl(0.98)),
            (0.0,        zl(1.00)), (-hw * 0.28, zl(0.98)),
            (-hw * 0.60, zl(0.91)), (-hw * 0.86, zl(0.70)),
            (-hw * 0.98, zl(0.36)),
        ]
    else:  # "forged_gothic"
        return [
            (-hw * 1.00, z_bot), (+hw * 1.00, z_bot),
            (+hw * 0.98, zl(0.50)), (+hw * 0.62, zl(0.74)),
            (+hw * 0.26, zl(0.90)), (0.0,        zl(1.00)),
            (-hw * 0.26, zl(0.90)), (-hw * 0.62, zl(0.74)),
            (-hw * 0.98, zl(0.50)),
        ]


def sweep_openwork_bar(
    pts_xy: np.ndarray,
    half_w: np.ndarray | float,
    height_z: np.ndarray | float,
    profile_kind: str = "forged_gothic",
    z_bot: float = -0.35,
    cap_round_ends: bool = True,
    closed_loop: bool = False,
    name: str = "ow_bar",
) -> mf.Manifold:
    """`height_z` is ALWAYS absolute top Z height above `Z = 0` — impossible to accidentally double-add `z_bot`!"""
    pts = np.asarray(pts_xy, dtype=np.float64)
    n = len(pts)
    hw_arr = np.broadcast_to(np.asarray(half_w, dtype=np.float64), (n,)).copy()
    hz_arr = np.broadcast_to(np.asarray(height_z, dtype=np.float64), (n,)).copy()

    if cap_round_ends and not closed_loop and n >= 4:
        t0 = pts[1] - pts[0]; t0 /= max(float(np.linalg.norm(t0)), 1e-9)
        t1 = pts[-1] - pts[-2]; t1 /= max(float(np.linalg.norm(t1)), 1e-9)
        cap_angles = [math.radians(22), math.radians(45), math.radians(66), math.radians(82)]
        pre_pts, pre_hw, pre_hz = [], [], []
        for a in reversed(cap_angles):
            pre_pts.append(pts[0] - (hw_arr[0] * math.sin(a)) * t0)
            pre_hw.append(hw_arr[0] * math.cos(a))
            pre_hz.append(hz_arr[0] * (0.58 + 0.42 * math.cos(a)))
        post_pts, post_hw, post_hz = [], [], []
        for a in cap_angles:
            post_pts.append(pts[-1] + (hw_arr[-1] * math.sin(a)) * t1)
            post_hw.append(hw_arr[-1] * math.cos(a))
            post_hz.append(hz_arr[-1] * (0.58 + 0.42 * math.cos(a)))
        pts = np.vstack([pre_pts, pts, post_pts])
        hw_arr = np.concatenate([pre_hw, hw_arr, post_hw])
        hz_arr = np.concatenate([pre_hz, hz_arr, post_hz])
        n = len(pts)

    if closed_loop:
        tang = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    else:
        tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)

    rings: list[np.ndarray] = []
    for i in range(n):
        tx, ty = float(tang[i, 0]), float(tang[i, 1])
        bx, by = -ty, tx
        prof = _openwork_profile(profile_kind, float(hw_arr[i]), float(hz_arr[i]), z_bot=z_bot)
        ring = np.empty((len(prof), 3), dtype=np.float64)
        px, py = float(pts[i, 0]), float(pts[i, 1])
        for j, (ob, oz) in enumerate(prof):
            ring[j, 0] = px + ob * bx
            ring[j, 1] = py + ob * by
            ring[j, 2] = oz
        rings.append(ring)

    return cp.build_lofted_solid(rings, cap_ends=not closed_loop, closed_loop=closed_loop, name=name)


def build_flatbacked_3strand_rope_bar(
    p0: tuple[float, float],
    p1: tuple[float, float],
    rope_r: float = 2.45,
    pitch: float = 11.0,
    z_top: float = 5.00,
    z_bot: float = -0.36,
) -> mf.Manifold:
    v = np.asarray(p1, dtype=np.float64) - np.asarray(p0, dtype=np.float64)
    L = float(np.linalg.norm(v))
    u_dir = v / max(L, 1e-9)
    n_dir = np.array([-u_dir[1], u_dir[0]])

    core_pts = np.vstack([np.asarray(p0), 0.5 * (np.asarray(p0) + np.asarray(p1)), np.asarray(p1)])
    parts: list[mf.Manifold] = [
        sweep_openwork_bar(core_pts, half_w=rope_r * 0.84, height_z=z_top * 0.64, profile_kind="repousse_dome",
                           z_bot=z_bot, cap_round_ends=False, name="rope_core")
    ]
    n_cycles = L / pitch
    n_pts = max(44, int(round(n_cycles * 36))) + 1
    s = np.linspace(0.0, L, n_pts)
    th = (s / pitch) * 2.0 * math.pi
    r_orb = rope_r * 0.44
    r_strand = rope_r * 0.48
    # Keep all 3 helical strands strictly ABOVE Z >= 0.45 mm so ONLY clean 90-deg rope_core walls cross Z = 0!
    z_center = max(z_top - r_orb - r_strand, r_orb + r_strand + 0.45)

    for k in range(3):
        phi = k * (2.0 * math.pi / 3.0)
        lat_off = r_orb * np.cos(th + phi)
        z_off = z_center + r_orb * np.sin(th + phi)
        xy = np.asarray(p0)[None, :] + s[:, None] * u_dir[None, :] + lat_off[:, None] * n_dir[None, :]
        parts.append(cp.sweep_3d_rod_z_aligned(np.column_stack([xy, z_off]), half_w=r_strand, half_h=r_strand * 0.94, n_arc=14, name=f"rope_s{k}"))
    return cp.batch_add(parts)


# ==============================================================================
# 2. MATCHING TOP/BOTTOM STRUCTURAL RAILS + OPTIONAL VERTICAL SHOWCASE STILES
# ==============================================================================
def build_openwork_frame_rails(
    tile_h: float = PANEL_H,
    rail_h: float = 8.5,
    z_top: float = 4.90,
    style: str = "beaded",
    with_side_stiles: bool = True,
    stile_w: float = 2.8,
) -> mf.Manifold:
    parts: list[mf.Manifold] = []
    zb = -0.45  # Strictly below Z = 0 so clip_openwork_panel cuts a clean coplanar-free bottom face!

    def mirror_rail(bot_prof_yz: list[tuple[float, float]]) -> list[mf.Manifold]:
        m_bot = cp.build_extruded_molding(bot_prof_yz, x0=-8.0, x1=PANEL_W + 8.0)
        top_prof = [(tile_h - y, z) for (y, z) in bot_prof_yz]
        m_top = cp.build_extruded_molding(top_prof, x0=-8.0, x1=PANEL_W + 8.0)
        return [m_bot, m_top]

    if style == "pearled":
        p = [
            (0.0, zb), (rail_h, zb), (rail_h, 4.10), (rail_h - 0.8, 4.75), (rail_h - 2.0, 4.75),
            (rail_h - 2.3, 3.00), (rail_h - 5.3, 3.00),
            (rail_h - 5.6, 4.45), (1.0, 4.45), (0.0, 3.55),
        ]
        parts.extend(mirror_rail(p))
        y_p = rail_h - 3.8
        parts.append(cp.build_pearl_milgrain_row(y_center=y_p, z_floor=3.00, bead_dia=1.85, pitch_x=2.50))
        parts.append(cp.build_pearl_milgrain_row(y_center=tile_h - y_p, z_floor=3.00, bead_dia=1.85, pitch_x=2.50))
    elif style == "cathedral_stepped":
        p = [
            (0.0, zb), (rail_h, zb), (rail_h, 3.60), (rail_h - 1.2, 4.45), (rail_h - 2.8, 4.45),
            (rail_h - 3.2, 3.85), (rail_h - 4.0, 4.95), (rail_h - 5.8, 4.95),
            (2.2, 4.30), (1.6, 5.15), (0.5, 5.15), (0.0, 4.15),
        ]
        parts.extend(mirror_rail(p))
    elif style == "astrolabe_vernier":
        p = [
            (0.0, zb), (rail_h, zb), (rail_h, 4.65), (rail_h - 1.1, 4.65),
            (rail_h - 1.3, 3.40), (rail_h - 5.1, 3.40),
            (rail_h - 5.4, 4.80), (1.0, 4.80), (0.0, 3.75),
        ]
        parts.extend(mirror_rail(p))
        n_tk = 64
        pt = PANEL_W / n_tk
        for i in range(-1, n_tk + 2):
            xt = i * pt
            is_maj = (i % 4 == 0)
            tk_len = 2.85 if is_maj else 1.75
            hw_t = 0.36 if is_maj else 0.28
            parts.append(sweep_openwork_bar(
                np.array([[xt, rail_h - 5.0], [xt, rail_h - 5.0 + tk_len]]),
                half_w=hw_t, height_z=4.30, profile_kind="repousse_dome", z_bot=2.8, cap_round_ends=True, name="vt_b"
            ))
            parts.append(sweep_openwork_bar(
                np.array([[xt, tile_h - (rail_h - 5.0)], [xt, tile_h - (rail_h - 5.0 + tk_len)]]),
                half_w=hw_t, height_z=4.30, profile_kind="repousse_dome", z_bot=2.8, cap_round_ends=True, name="vt_t"
            ))
    elif style == "armor_chamfer":
        p = [
            (0.0, zb), (rail_h, zb), (rail_h, 3.60), (rail_h - 1.3, 4.85),
            (rail_h - 4.4, 4.85), (rail_h - 5.2, 4.15), (1.4, 4.70), (0.0, 3.60),
        ]
        parts.extend(mirror_rail(p))
        for k in range(4):
            xr = (k + 0.5) * 40.0
            for yr in (rail_h * 0.50, tile_h - rail_h * 0.50):
                hx = [(-7.2, 0.0), (-5.2, 2.2), (5.2, 2.2), (7.2, 0.0), (5.2, -2.2), (-5.2, -2.2)]
                r0 = np.array([[xr + x, yr + y, 3.6] for x, y in hx])
                r1 = np.array([[xr + x, yr + y, 5.05] for x, y in hx])
                r2 = np.array([[xr + x * 0.84, yr + y * 0.72, 5.55] for x, y in hx])
                parts.append(cp.build_lofted_solid([r0, r1, r2], cap_ends=True, name="hex_plaque"))
                for dxr in (-3.6, +3.6):
                    parts.append(mf.Manifold.sphere(0.85, 12).scale([1.0, 1.0, 0.72]).translate([xr + dxr, yr, 5.45]))
    else:  # "beaded"
        p = [(0.0, zb), (rail_h, zb), (rail_h, 3.45)]
        cp.add_rolled_bead(p, y_center=rail_h - 1.35, z_base=3.75, r_bead=1.10, n_arc=12, reverse=True)
        p.extend([(rail_h - 2.6, 3.55), (3.4, 3.55)])
        cp.add_rolled_bead(p, y_center=2.1, z_base=3.85, r_bead=1.05, n_arc=12, reverse=True)
        p.extend([(0.9, 3.70), (0.0, 3.10)])
        parts.extend(mirror_rail(p))

    if with_side_stiles:
        # Clean chamfered left & right vertical framing stiles (`-0.08 mm` below rail peak prevents coplanar corner nm!)
        for xs_pos in (stile_w * 0.5, PANEL_W - stile_w * 0.5):
            parts.append(sweep_openwork_bar(
                np.array([[xs_pos, 1.0], [xs_pos, tile_h - 1.0]]),
                half_w=stile_w * 0.55, height_z=z_top - 0.08, profile_kind="molded_tracery",
                z_bot=-0.42, cap_round_ends=False, name="side_stile"
            ))

    return cp.batch_add(parts)


# ==============================================================================
# 3. MUSEUM-GRADE V3 HERO OPENWORK MOTIFS
# ==============================================================================
def build_smooth_botanical_leaf(
    base_xy: tuple[float, float],
    tip_xy: tuple[float, float],
    max_hw: float = 3.1,
    height_z: float = 2.80,
    curve_bend: float = 0.0,
) -> mf.Manifold:
    """
    Silky-Smooth Lost-Wax Lanceolate Botanical Leaf (ZERO jagged sawblade / pinecone teeth!):
    Graceful curved silhouette with crisp central midrib arris and gently curved bevel cheeks!
    """
    p0 = np.asarray(base_xy, dtype=np.float64)
    p3 = np.asarray(tip_xy, dtype=np.float64)
    v = p3 - p0
    L = max(float(np.linalg.norm(v)), 1e-6)
    n_perp = np.array([-v[1], v[0]]) / L
    p1 = p0 + 0.33 * v + curve_bend * n_perp
    p2 = p0 + 0.68 * v + curve_bend * 0.65 * n_perp
    pts = cp.sample_cubic_bezier(p0, p1, p2, p3, n=28)
    ts = np.linspace(0.0, 1.0, len(pts))
    hw = 0.42 + (max_hw - 0.42) * (np.sin(ts * math.pi) ** 0.78) * (1.12 - 0.34 * ts)
    hz = height_z * (0.72 + 0.28 * np.sin(ts * math.pi))
    return sweep_openwork_bar(pts, half_w=hw, height_z=hz, profile_kind="forged_gothic",
                              z_bot=-0.32, cap_round_ends=True, name="smooth_leaf")


def build_tapered_fleur_finial(
    base_xy: tuple[float, float],
    tip_xy: tuple[float, float],
    max_hw: float = 1.95,
    height_z: float = 2.95,
) -> mf.Manifold:
    """Crisp knightly Gothic diamond-lance finial (replaces leaves in architectural & braided panels!)."""
    p0 = np.asarray(base_xy, dtype=np.float64)
    p3 = np.asarray(tip_xy, dtype=np.float64)
    pts = np.linspace(p0, p3, 22)
    ts = np.linspace(0.0, 1.0, 22)
    # Slender stem swelling softly into a faceted Gothic diamond bud tapering to a crisp tip!
    hw = 0.75 + (max_hw - 0.75) * (np.sin(ts * math.pi) ** 0.85) * (0.65 + 0.55 * ts)
    hz = height_z * (0.82 + 0.18 * np.sin(ts * math.pi))
    return sweep_openwork_bar(pts, half_w=hw, height_z=hz, profile_kind="forged_gothic",
                              z_bot=-0.32, cap_round_ends=True, name="fleur_finial")


def build_pointed_openwork_arch(
    x_left: float,
    x_right: float,
    y_spring: float,
    y_apex: float,
    p1_xy: tuple[float, float],
    p2_xy: tuple[float, float],
    half_w: float = 1.65,
    height_z: float = 4.65,
    profile_kind: str = "molded_tracery",
    z_bot: float = -0.36,
    n_half: int = 48,
    name: str = "gothic_arch",
) -> mf.Manifold:
    """
    ZERO-FOLD MITER-CLIPPED POINTED GOTHIC OPENWORK ARCH:
    Sweeps left & right half-arches independently past the apex `xc`, miter-clips cleanly
    on `x = xc` (`±0.004 mm` overlap), and unions -> razor-crisp Gothic point with ZERO
    apex self-intersection and ZERO Z=0 boolean parity flips!
    """
    xc = 0.5 * (x_left + x_right)
    half_span = 0.5 * (x_right - x_left)
    p0 = np.array([x_left, y_spring], dtype=np.float64)
    p3 = np.array([xc, y_apex], dtype=np.float64)
    la = cp.sample_cubic_bezier(p0, p1_xy, p2_xy, p3, n=n_half)
    t_tip = la[-1] - la[-2]
    t_tip /= max(float(np.linalg.norm(t_tip)), 1e-9)
    ext = max(half_w * 1.4, 2.2)
    la_ext = np.vstack([la, p3 + t_tip * (0.5 * ext), p3 + t_tip * ext])
    ra_ext = la_ext.copy()
    ra_ext[:, 0] = 2.0 * xc - ra_ext[:, 0]
    ra_ext = ra_ext[::-1]

    ml = sweep_openwork_bar(la_ext, half_w=half_w, height_z=height_z, profile_kind=profile_kind,
                            z_bot=z_bot, cap_round_ends=False, name=f"{name}_l")
    mr = sweep_openwork_bar(ra_ext, half_w=half_w, height_z=height_z, profile_kind=profile_kind,
                            z_bot=z_bot - 0.02, cap_round_ends=False, name=f"{name}_r")
    pad_x = max(half_w * 2.5, 6.0)
    y_lo = min(y_spring, y_apex, float(p1_xy[1]), float(p2_xy[1])) - 30.0
    y_hi = max(y_spring, y_apex, float(p1_xy[1]), float(p2_xy[1])) + 30.0
    y_span = max(y_hi - y_lo, 160.0)
    cut_l = mf.Manifold.cube([half_span + pad_x + 0.006, y_span, 30.0], center=False).translate([x_left - pad_x, y_lo, -5.0])
    cut_r = mf.Manifold.cube([half_span + pad_x + 0.006, y_span, 30.0], center=False).translate([xc - 0.006, y_lo, -5.0])
    return (ml ^ cut_l) + (mr ^ cut_r)


def build_sharp_batwing_cusp(
    base_xy: tuple[float, float],
    tip_xy: tuple[float, float],
    root_hw: float = 1.65,
    tip_hw: float = 0.16,
    height_z: float = 3.20,
    tip_z: float = 0.70,
    curve_bend: float = 0.0,
    n_pts: int = 28,
) -> mf.Manifold:
    """
    RAZOR-SHARP CONCAVE-SWEPT GOTHIC BATWING CUSP / DRAGON TALON:
    Tapers smoothly in BOTH width (`-> 0.16 mm`) AND dorsal ridge height (`-> 0.70 mm`)
    to a crisp pyramidal talon point — NEVER a blunt thumb nub OR flat chopped rectangle!
    """
    p0 = np.asarray(base_xy, dtype=np.float64)
    p3 = np.asarray(tip_xy, dtype=np.float64)
    v = p3 - p0
    L = max(float(np.linalg.norm(v)), 1e-6)
    n_perp = np.array([-v[1], v[0]]) / L
    p1 = p0 + 0.36 * v + curve_bend * n_perp
    p2 = p0 + 0.72 * v + curve_bend * 0.55 * n_perp
    pts = cp.sample_cubic_bezier(p0, p1, p2, p3, n=n_pts)
    ts = np.linspace(0.0, 1.0, len(pts))
    # Concave hyperbolic width taper + sharp dorsal ridge dive over final 35% to razor talon tip!
    hw = tip_hw + (root_hw - tip_hw) * ((1.0 - ts) ** 1.42)
    hz = tip_z + (height_z - tip_z) * ((1.0 - ts ** 1.85) ** 0.78)
    return sweep_openwork_bar(pts, half_w=hw, height_z=hz, profile_kind="forged_gothic",
                              z_bot=-0.34, cap_round_ends=False, name="sharp_cusp")


def build_scroll_volute_bar(
    p_start: tuple[float, float],
    theta0_deg: float,
    arc_len: float,
    total_turn_deg: float = 340.0,
    curv_pow: float = 1.38,
    sign: float = 1.0,
    root_hw: float = 1.65,
    tip_hw: float = 0.44,
    z_root: float = 3.65,
    z_tip: float = 2.45,
    profile_kind: str = "repousse_dome",
    n: int = 68,
) -> mf.Manifold:
    """
    True continuous Art-Nouveau / Elven Clothoid-Spiral Volute (`260°-380°` calligraphic curl!):
    ZERO blunt drumstick cylinder knobs — tapers smoothly from bold forged root down to a
    graceful `0.44 mm` curled finial tip!
    """
    pts = cp.build_clothoid_c_scroll(
        p_start=p_start, theta0_deg=theta0_deg, arc_len=arc_len,
        total_turn_deg=total_turn_deg, curv_pow=curv_pow, sign=sign, n=n
    )
    ts = np.linspace(0.0, 1.0, len(pts))
    belly = np.exp(-((ts - 0.22) / 0.20) ** 2)
    hw = tip_hw + (root_hw - tip_hw) * ((1.0 - ts) ** 1.25) + 0.16 * belly
    hz = (z_tip * 0.72) + (z_root - z_tip * 0.72) * ((1.0 - ts ** 1.25) ** 0.85)
    return sweep_openwork_bar(pts, half_w=hw, height_z=hz, profile_kind=profile_kind,
                              z_bot=-0.32, cap_round_ends=True, name="scroll_volute")


def build_hooked_briar_thorn(
    base_xy: tuple[float, float],
    angle_deg: float,
    length: float = 5.0,
    bend_sign: float = 1.0,
    height_z: float = 2.85,
) -> mf.Manifold:
    """Razor-swept forward-flaring curved gothic thorn / batwing fang (`0.5 mm` crisp tip!)."""
    p0 = np.asarray(base_xy, dtype=np.float64)
    a = math.radians(angle_deg)
    d = np.array([math.cos(a), math.sin(a)])
    n = np.array([-d[1], d[0]]) * bend_sign
    pts = cp.sample_cubic_bezier(p0, p0 + 0.42 * length * d, p0 + 0.78 * length * d + 0.28 * length * n,
                                 p0 + 0.96 * length * d + 0.54 * length * n, n=18)
    ts = np.linspace(0.0, 1.0, len(pts))
    hw = 1.40 * ((1.0 - ts) ** 1.25) + 0.28
    hz = height_z * (1.0 - 0.28 * ts)
    return sweep_openwork_bar(pts, half_w=hw, height_z=hz, profile_kind="forged_gothic",
                              z_bot=-0.32, cap_round_ends=True, name="thorn")


def build_concave_cushion_clasp(
    xc: float,
    yc: float,
    half_span: float = 6.2,
    waist_in: float = 1.25,
    z_top: float = 5.45,
    rivet_r: float = 1.50,
) -> mf.Manifold:
    """
    LOW-PROFILE Sculpted Concave-Waisted Gothic Cushion Clasp (ZERO volcano smokestack!!):
      - 4 concave curved walls cradling incoming diagonal ropes cleanly
      - `45°` beveled top plate (`z_top = 5.45 mm`, ONLY `+0.45 mm` proud of ropes!)
      - Solid closed center with a low `0.25 mm` raised bezel lip + gleaming domed rivet!
    """
    pts: list[tuple[float, float]] = []
    c = half_span * 0.80
    corners = [(c, c), (-c, c), (-c, -c), (c, -c)]
    for i in range(4):
        p0 = np.array(corners[i])
        p2 = np.array(corners[(i + 1) % 4])
        mid = 0.5 * (p0 + p2)
        in_dir = -mid / max(float(np.linalg.norm(mid)), 1e-9)
        p1 = mid + in_dir * (waist_in * 1.45)
        for t in np.linspace(0.0, 1.0, 9, endpoint=False):
            pt = ((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + (t ** 2) * p2
            pts.append((float(pt[0]), float(pt[1])))

    r0 = np.array([[xc + x, yc + y, -0.38] for x, y in pts])
    r1 = np.array([[xc + x, yc + y, z_top * 0.72] for x, y in pts])
    r2 = np.array([[xc + x * 0.82, yc + y * 0.82, z_top] for x, y in pts])
    plate = cp.build_lofted_solid([r0, r1, r2], cap_ends=True, name="cushion_clasp")
    # Low subtle chamfered bezel ring sitting ONLY +0.24 mm above `z_top` (absolute Z = z_top + 0.24!)
    th_r = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    rim_ring = sweep_openwork_bar(
        np.column_stack([xc + (half_span * 0.46) * np.cos(th_r), yc + (half_span * 0.46) * np.sin(th_r)]),
        half_w=0.58, height_z=z_top + 0.24, profile_kind="forged_gothic",
        z_bot=z_top - 0.65, cap_round_ends=False, closed_loop=True, name="clasp_rim"
    )
    rivet = mf.Manifold.sphere(rivet_r, 18).scale([1.0, 1.0, 0.55]).translate([xc, yc, z_top + 0.05])
    return plate + rim_ring + rivet


def build_3rib_curved_collar(
    xc: float,
    yc: float,
    half_len: float = 5.4,
    z_top: float = 5.40,
    vertical: bool = False,
) -> mf.Manifold:
    """Sculpted wrap-around 3-ribbed curved armor collar (absolute top `z_top`!)."""
    parts: list[mf.Manifold] = []
    for idx, off in enumerate((-1.45, 0.0, +1.45)):
        ts = np.linspace(-1.0, 1.0, 15)
        hw_r = 0.78 if idx == 1 else 0.58
        hz_r = (z_top + (0.25 if idx == 1 else 0.0)) - 0.50 * (ts ** 2)
        if vertical:
            pts = np.column_stack([np.full_like(ts, xc + off), yc + half_len * ts])
        else:
            pts = np.column_stack([xc + half_len * ts, np.full_like(ts, yc + off)])
        parts.append(sweep_openwork_bar(
            pts, half_w=hw_r, height_z=hz_r, profile_kind="repousse_dome",
            z_bot=-0.34, cap_round_ends=True, name=f"collar_r{idx}"
        ))
    return cp.batch_add(parts)


def build_open_octagonal_portal(
    xc: float,
    yc: float,
    outer_flat_od: float = 25.0,
    wall_w: float = 3.8,
    z_top: float = 4.85,
) -> tuple[mf.Manifold, mf.Manifold]:
    r_out = (0.5 * outer_flat_od) / math.cos(math.pi / 8.0)
    r_in = (0.5 * (outer_flat_od - 2.0 * wall_w)) / math.cos(math.pi / 8.0)
    angs = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0

    def oct_pts(r: float) -> list[tuple[float, float]]:
        return [(xc + r * math.cos(a), yc + r * math.sin(a)) for a in angs]

    o0 = np.array([[x, y, -0.40] for x, y in oct_pts(r_out)])
    o1 = np.array([[x, y, z_top * 0.56] for x, y in oct_pts(r_out)])
    o2 = np.array([[x, y, z_top] for x, y in oct_pts(r_out - 1.15)])
    outer = cp.build_lofted_solid([o0, o1, o2], cap_ends=True, name="oct_out")

    i0 = np.array([[x, y, -1.5] for x, y in oct_pts(r_in)])
    i1 = np.array([[x, y, z_top * 0.52] for x, y in oct_pts(r_in)])
    i2 = np.array([[x, y, z_top + 2.5] for x, y in oct_pts(r_in + 1.20)])
    cut = cp.build_lofted_solid([i0, i1, i2], cap_ends=True, name="oct_cut")
    frame = outer - cut

    c0 = np.array([[x, y, -2.0] for x, y in oct_pts(r_in + 0.55)])
    c1 = np.array([[x, y, 12.0] for x, y in oct_pts(r_in + 0.55)])
    clear_prism = cp.build_lofted_solid([c0, c1], cap_ends=True, name="oct_clear")

    r_riv = 0.5 * (r_out - 0.55 + r_in + 0.55)
    parts = [frame]
    for k in range(4):
        a = k * (0.5 * math.pi) + math.pi / 4.0
        parts.append(mf.Manifold.sphere(0.95, 14).scale([1.0, 1.0, 0.72]).translate(
            [xc + r_riv * math.cos(a), yc + r_riv * math.sin(a), z_top - 0.10]
        ))
    return cp.batch_add(parts), clear_prism


def build_faceted_4pt_star_boss(
    xc: float,
    yc: float,
    r_card: float = 9.2,
    r_in: float = 3.5,
    z_peak: float = 5.65,
    z_edge: float = 3.25,
) -> mf.Manifold:
    pts = []
    for i in range(8):
        a = i * (math.pi / 4.0)
        r = r_card if i % 2 == 0 else r_in
        pts.append((r * math.cos(a), r * math.sin(a)))
    verts = [[xc + x, yc + y, -0.38] for x, y in pts]
    verts += [[xc + x, yc + y, z_edge * (1.15 if i % 2 == 1 else 0.85)] for i, (x, y) in enumerate(pts)]
    verts.append([xc, yc, -0.38])
    verts.append([xc, yc, z_peak])
    tris = []
    for i in range(8):
        inxt = (i + 1) % 8
        tris.append((i, inxt, 8 + inxt))
        tris.append((i, 8 + inxt, 8 + i))
        tris.append((16, inxt, i))
        tris.append((17, 8 + i, 8 + inxt))
    return qa.verts_tris_to_manifold(np.asarray(verts, dtype=np.float64), np.asarray(tris, dtype=np.int64), name="star4_boss")


def build_pierced_quatrefoil_medallion(
    xc: float,
    yc: float,
    outer_r: float = 4.8,
    z_outer: float = 3.75,
    z_foils: float = 2.85,
) -> mf.Manifold:
    """High-resolution (`36` pts/lobe = `144` pts) crisp framed 4-lobe Gothic pierced quatrefoil medallion!"""
    parts: list[mf.Manifold] = []
    th = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    parts.append(sweep_openwork_bar(
        np.column_stack([xc + outer_r * np.cos(th), yc + outer_r * np.sin(th)]),
        half_w=0.88, height_z=z_outer, profile_kind="forged_gothic",
        z_bot=-0.34, cap_round_ends=False, closed_loop=True, name="qmed_ring"
    ))
    r_lobe = outer_r * 0.45
    d_off = outer_r * 0.46
    for k in range(4):
        ba = k * (0.5 * math.pi)
        lx = xc + d_off * math.cos(ba)
        ly = yc + d_off * math.sin(ba)
        aa = np.linspace(ba - math.radians(102), ba + math.radians(102), 36)
        parts.append(sweep_openwork_bar(
            np.column_stack([lx + r_lobe * np.cos(aa), ly + r_lobe * np.sin(aa)]),
            half_w=0.68, height_z=z_foils, profile_kind="forged_gothic",
            z_bot=-0.30, cap_round_ends=False, name="qmed_foil"
        ))
    return cp.batch_add(parts)


def build_cusped_8petal_rose_window(
    xc: float,
    yc: float,
    outer_r: float = 18.0,
    z_t1: float = 4.95,
    z_t2: float = 3.55,
    z_t3: float = 2.75,
) -> mf.Manifold:
    """
    V4 ZERO-SELF-INTERSECTION HIGH-GOTHIC 8-PETAL TREFOIL CATHEDRAL ROSE WINDOW:
      - ZERO 180-deg hairpin bends (completely eliminates Z=0 parity slab artifacts!!).
      - ZERO outer-rim shark-tooth wedges (top Gothic head blends flush into inner bezel wall!).
      - Each of the 8 petals is built from 4 independent smooth non-folding arcs:
        Left lower foil + Right lower foil + Left/Right pointed Gothic trefoil arch head
        meeting cleanly at `r = outer_r * 0.92` inside the outer molded bezel!
    """
    parts: list[mf.Manifold] = []
    th = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    parts.append(sweep_openwork_bar(
        np.column_stack([xc + outer_r * np.cos(th), yc + outer_r * np.sin(th)]),
        half_w=1.65, height_z=z_t1, profile_kind="molded_tracery",
        z_bot=-0.38, cap_round_ends=False, closed_loop=True, name="rose_outer"
    ))
    r_hub = outer_r * 0.27
    parts.append(build_pierced_quatrefoil_medallion(xc, yc, outer_r=r_hub, z_outer=z_t2 + 0.15, z_foils=z_t3))

    def pol(r_val: float, ang_val: float) -> tuple[float, float]:
        return (xc + r_val * math.cos(ang_val), yc + r_val * math.sin(ang_val))

    for k in range(8):
        a0 = k * (math.pi / 4.0)
        a1 = (k + 1) * (math.pi / 4.0)
        amid = 0.5 * (a0 + a1)
        r_s = np.linspace(r_hub, outer_r, 8)
        parts.append(sweep_openwork_bar(
            np.column_stack([xc + r_s * np.cos(a0), yc + r_s * np.sin(a0)]),
            half_w=0.88, height_z=z_t2, profile_kind="forged_gothic",
            z_bot=-0.34, cap_round_ends=False, name="rose_spoke"
        ))
        # Separate smooth convex foil arcs (ZERO hairpin reversal -> ZERO self-intersection!)
        c_ang_off = 0.205  # radians from spoke to inward cusp (~11.7 deg inside 45 deg petal)
        p_cusp_l = pol(outer_r * 0.67, a0 + c_ang_off)
        p_cusp_r = pol(outer_r * 0.67, a1 - c_ang_off)
        p_apex   = pol(outer_r * 0.95, amid)  # Buries flush inside outer_r=18.0 bezel (inner wall = 0.908*outer_r!)

        # 1. Left & Right lower convex foil cheeks (spoke -> inward cusp)
        foil_l = cp.sample_cubic_bezier(
            pol(outer_r * 0.56, a0), pol(outer_r * 0.68, a0 + 0.04),
            pol(outer_r * 0.72, a0 + 0.14), p_cusp_l, n=16
        )
        foil_r = cp.sample_cubic_bezier(
            pol(outer_r * 0.56, a1), pol(outer_r * 0.68, a1 - 0.04),
            pol(outer_r * 0.72, a1 - 0.14), p_cusp_r, n=16
        )
        # 2. Left & Right upper pointed Gothic arch ribs (inward cusp -> bezel apex, swept SEPARATELY!)
        head_l = cp.sample_cubic_bezier(
            p_cusp_l, pol(outer_r * 0.80, a0 + 0.19),
            pol(outer_r * 0.91, amid - 0.09), p_apex, n=18
        )
        head_r = cp.sample_cubic_bezier(
            p_cusp_r, pol(outer_r * 0.80, a1 - 0.19),
            pol(outer_r * 0.91, amid + 0.09), p_apex, n=18
        )
        for seg_idx, seg_pts in enumerate((foil_l, foil_r, head_l, head_r)):
            parts.append(sweep_openwork_bar(
                seg_pts, half_w=0.76, height_z=z_t3 + 0.18, profile_kind="forged_gothic",
                z_bot=-0.30 - 0.01 * seg_idx, cap_round_ends=True, name=f"rose_p{k}_{seg_idx}"
            ))
    return cp.batch_add(parts)


def build_openwork_fleur_de_lis_v2(
    xc: float,
    yc: float,
    span_h: float = 70.0,
    span_w: float = 50.0,
    z_t1: float = 5.00,
    z_t2: float = 3.75,
) -> mf.Manifold:
    """V3 Hero Fleur-de-Lis (wider lateral calligraphic horn-petals + 3-rib oval collar + tight calyx!)."""
    parts: list[mf.Manifold] = []
    y_cinch = yc - 0.08 * span_h

    tc = np.linspace(0.0, 1.0, 40)
    ys = (yc - 0.30 * span_h) + (0.78 * span_h) * tc
    hw = 0.65 + 3.65 * (np.sin(tc * math.pi) ** 0.74) * (1.14 - 0.34 * tc)
    hz = z_t1 * (0.78 + 0.22 * np.sin(tc * math.pi))
    parts.append(sweep_openwork_bar(
        np.column_stack([np.full_like(ys, xc), ys]), half_w=hw, height_z=hz,
        profile_kind="forged_gothic", z_bot=-0.36, cap_round_ends=True, name="fdl_spear"
    ))
    parts.append(build_3rib_curved_collar(xc=xc, yc=y_cinch, half_len=6.2, z_top=z_t1 + 0.42, vertical=False))

    for sgn in (-1.0, +1.0):
        a1 = cp.sample_cubic_bezier(
            (xc + sgn * 1.5, y_cinch + 1.4),
            (xc + sgn * 7.8, yc + 0.35 * span_h),
            (xc + sgn * 0.56 * span_w, yc + 0.25 * span_h),
            (xc + sgn * 0.47 * span_w, yc - 0.08 * span_h), n=30
        )
        a2 = cp.sample_cubic_bezier(
            (xc + sgn * 0.47 * span_w, yc - 0.08 * span_h),
            (xc + sgn * 0.38 * span_w, yc - 0.22 * span_h),
            (xc + sgn * 0.21 * span_w, yc - 0.14 * span_h),
            (xc + sgn * 0.29 * span_w, yc - 0.01 * span_h), n=20
        )
        horn = np.vstack([a1[:-1], a2])
        for _ in range(2):
            sm = horn.copy(); sm[1:-1] = 0.25 * horn[:-2] + 0.50 * horn[1:-1] + 0.25 * horn[2:]; horn = sm
        th = np.linspace(0.0, 1.0, len(horn))
        belly = np.exp(-((th - 0.36) / 0.26) ** 2)
        hw_h = 1.05 + 0.85 * (1.0 - th) + 1.55 * belly
        hz_h = z_t2 * (0.85 + 0.25 * belly - 0.15 * th)
        parts.append(sweep_openwork_bar(
            horn, half_w=hw_h, height_z=hz_h, profile_kind="forged_gothic",
            z_bot=-0.34, cap_round_ends=True, name="fdl_horn"
        ))
        cal = cp.sample_cubic_bezier(
            (xc + sgn * 1.2, y_cinch - 1.6),
            (xc + sgn * 5.8, y_cinch - 4.5),
            (xc + sgn * 7.5, y_cinch - 11.5),
            (xc + sgn * 4.2, y_cinch - 12.2), n=20
        )
        tcal = np.linspace(0.0, 1.0, len(cal))
        hw_c = 1.75 * (1.0 - 0.55 * (tcal ** 1.1)) + 0.45 * np.sin(tcal * math.pi)
        parts.append(sweep_openwork_bar(
            cal, half_w=hw_c, height_z=z_t2 * 0.92, profile_kind="forged_gothic",
            z_bot=-0.32, cap_round_ends=True, name="fdl_calyx"
        ))

    return cp.batch_add(parts)


def clip_openwork_panel(solid: mf.Manifold, tile_w: float = PANEL_W, tile_h: float = PANEL_H, x_shift: float = 0.019) -> tuple[mf.Manifold, int]:
    box = mf.Manifold.cube([tile_w, tile_h, 24.0], center=False).translate([x_shift, 0.0, 0.0])
    clipped = solid ^ box
    real_parts = [p for p in clipped.decompose() if p.volume() > 0.5]
    n_real = len(real_parts)
    merged = cp.batch_add(real_parts) if real_parts else clipped
    return qa.ground_manifold(merged, center_xy=True), n_real


def estimate_open_aperture_pct(stl_path: Path, tile_w: float = PANEL_W, tile_h: float = PANEL_H) -> float:
    import trimesh
    tm = trimesh.load(str(stl_path), process=False)
    bot_mask = (tm.face_normals[:, 2] < -0.95) & (tm.triangles_center[:, 2] < 0.08)
    solid_area = float(tm.area_faces[bot_mask].sum())
    return max(0.0, 100.0 * (1.0 - solid_area / (tile_w * tile_h)))
