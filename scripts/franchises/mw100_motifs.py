#!/usr/bin/env python3
"""
MW_100 Genshin Accessories — Rich Parametric 3D Sculpt Motif & Body-Contour Library
====================================================================================
Extends `genshin_hardware_primitives.py` with 25+ museum-grade, watertight 2-manifold
sculptural motifs (all 100% pure Python + `manifold3d`, ZERO Tripo 3D, ZERO Visions,
ZERO clear parts!) plus exact `MW_99`-style body-contour warps (head/hat/face/neck/
chest/hip/wrist/thigh/finger/shoe) and standardized zero-support cosplay mounts.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_flins_accessories_pilot import _ccw_symmetric_poly
from build_mw100_c001_flins import _offset_closed_poly_inward
from build_mw100_c002_varesa import (
    _extrude_ccw_poly,
    _heart_poly,
    make_diamond_tunnel_box,
    warp_cylinder_x,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_click_in_clip_slot,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    build_click_in_collar_pinch_clip,
    build_sculpted_ribbon_mm,
    clip_flat_back,
    make_beveled_frame_ring,
    make_faceted_kite_gem,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    mirror_x_union,
    smoothstep,
    union_all,
    warp_to_head_dome,
)


def _ensure_ccw(pts: np.ndarray) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    if float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) < 0.0:
        arr = arr[::-1].copy()
    return arr


def _beveled_slab_from_poly(
    outer_xy: np.ndarray,
    bevel_in: float = 2.4,
    z_lip: float = 1.8,
    z_top: float = 5.0,
    recess_in: float | None = None,
    z_recess: float | None = None,
    name: str = "slab",
) -> mf.Manifold:
    outer = _ensure_ccw(outer_xy)
    ridge = _offset_closed_poly_inward(outer, bevel_in)
    c = outer.mean(axis=0)
    if recess_in is not None and z_recess is not None:
        inner = _offset_closed_poly_inward(outer, recess_in)
        m = make_prism_from_rings(
            [outer, outer, ridge, inner],
            [-0.8, z_lip, z_top, z_recess],
            close_bot_pt=[float(c[0]), float(c[1]), -0.8],
            close_top_pt=[float(c[0]), float(c[1]), float(z_recess + 0.1)],
            name=name,
        )
    else:
        m = make_prism_from_rings(
            [outer, outer, ridge],
            [-0.8, z_lip, z_top],
            close_bot_pt=[float(c[0]), float(c[1]), -0.8],
            close_top_pt=[float(c[0]), float(c[1]), float(z_top + 0.1)],
            name=name,
        )
    return clip_flat_back(m, z_min=0.0)


def _open_beveled_frame_from_poly(
    outer_xy: np.ndarray,
    frame_w: float = 3.6,
    z_lip: float = 1.6,
    z_ridge: float = 4.6,
    name: str = "frame",
) -> mf.Manifold:
    outer = _ensure_ccw(outer_xy)
    ridge = _offset_closed_poly_inward(outer, 0.5 * frame_w)
    inner = _offset_closed_poly_inward(outer, frame_w)
    return clip_flat_back(
        make_beveled_frame_ring(outer, ridge, inner, z_base=-0.8, z_outer_lip=z_lip, z_ridge=z_ridge, z_inner_lip=z_lip, name=name),
        z_min=0.0,
    )


def _star_poly(n_points: int, r_outer: float, r_inner: float, rot_deg: float = 90.0) -> np.ndarray:
    pts = []
    for k in range(2 * n_points):
        ang = math.radians(rot_deg + k * 180.0 / n_points)
        r = r_outer if (k % 2 == 0) else r_inner
        pts.append((r * math.cos(ang), r * math.sin(ang)))
    return _ensure_ccw(np.asarray(pts))


def _teardrop_poly(w_half: float, h_top: float, h_bot: float, n: int = 36) -> np.ndarray:
    """Elegant faceted/smooth Gothic teardrop silhouette (pointed top +h_top, rounded belly -h_bot)."""
    t = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    # Parametric teardrop: x = sin(t)*(1-cos(t))/2 scaled, y = cos(t)
    # Use clean algebraic teardrop pointing UP (+Y):
    x = w_half * np.sin(t) * (0.58 + 0.42 * np.cos(t * 0.5))
    # Simpler exact symmetric teardrop via half-angle sweep
    pts = [(0.0, h_top)]
    for ang in np.linspace(0.08, math.pi - 0.08, n // 2):
        # ang=0 -> top point, ang=pi -> bottom rounded tip
        s = ang / math.pi
        rad = w_half * (math.sin(ang) ** 0.85) * (0.35 + 0.88 * (s ** 0.55))
        y = h_top - (h_top + h_bot) * (0.5 * (1.0 - math.cos(ang)))
        pts.append((-rad, y))
    pts.append((0.0, -h_bot))
    for ang in reversed(np.linspace(0.08, math.pi - 0.08, n // 2)):
        s = ang / math.pi
        rad = w_half * (math.sin(ang) ** 0.85) * (0.35 + 0.88 * (s ** 0.55))
        y = h_top - (h_top + h_bot) * (0.5 * (1.0 - math.cos(ang)))
        pts.append((rad, y))
    return _ensure_ccw(np.asarray(pts))


def _rosette_petal_poly(n_petals: int, r_max: float, r_notch: float, n_per_petal: int = 8) -> np.ndarray:
    pts = []
    tot = n_petals * n_per_petal
    for k in range(tot):
        th = 2.0 * math.pi * k / tot
        # Raised petal lobe profile: abs(sin(n*th/2))
        wave = abs(math.sin(0.5 * n_petals * th)) ** 0.58
        r = r_notch + (r_max - r_notch) * wave
        pts.append((r * math.cos(th), r * math.sin(th)))
    return _ensure_ccw(np.asarray(pts))


# ===========================================================================
# HIGH-LEVEL SCULPTURAL MOTIF GENERATORS (All Watertight & Cosplay-Ready!)
# ===========================================================================
def motif_teardrop_brooch(
    w_mm: float = 34.0,
    h_mm: float = 54.0,
    z_top: float = 6.2,
    crown_wings: bool = True,
    top_eyelet: bool = False,
    mount: str = "magnet_stitch",
) -> mf.Manifold:
    """Ornate Fontaine/Royal teardrop bezel brooch with proud faceted teardrop gem & optional V-wings."""
    hw = 0.5 * w_mm
    ht = 0.56 * h_mm
    hb = 0.44 * h_mm
    outer = _teardrop_poly(hw, ht, hb, n=32)
    c = outer.mean(axis=0, keepdims=True)
    ridge = c + 0.80 * (outer - c)
    inner = c + 0.62 * (outer - c)
    base = clip_flat_back(
        make_prism_from_rings(
            [outer, outer, ridge, inner],
            [-0.8, 1.8, z_top - 1.0, 3.1],
            close_bot_pt=[float(c[0, 0]), float(c[0, 1]), -0.8],
            close_top_pt=[float(c[0, 0]), float(c[0, 1]), 3.2],
            name="td_base",
        ),
        z_min=0.0,
    )
    gem, groove = make_faceted_kite_gem(
        cx=0.0, cy=-0.06 * h_mm, rx=0.38 * hw, ry_top=0.42 * ht, ry_bot=0.40 * hb,
        z_base=0.0, z_girdle=z_top - 1.8, z_peak=z_top, groove_pad=0.50, groove_floor=2.65, name="td_gem"
    )
    base_parts = [base]
    if crown_wings:
        wing_o = _ccw_symmetric_poly([
            (0.0, ht + 0.14 * h_mm),
            (0.28 * hw, ht - 0.04 * h_mm),
            (0.88 * hw, ht + 0.04 * h_mm),
            (0.52 * hw, ht - 0.18 * h_mm),
            (0.0, ht - 0.24 * h_mm),
        ])
        base_parts.append(_beveled_slab_from_poly(wing_o, bevel_in=1.6, z_lip=1.8, z_top=z_top - 0.8, name="td_wings"))
    if top_eyelet:
        top_y = (ht + 0.12 * h_mm) if crown_wings else ht
        base_parts.append(make_jump_ring_eyelet(0.0, top_y + 1.8, outer_r=3.8, hole_r=1.7, z_base=-0.4, z_top=3.4))
        base_parts.append(mf.Manifold.cube([4.4, 5.6, 3.4], center=True).translate([0.0, top_y - 0.6, 1.7]))
    body = clip_flat_back(((union_all(base_parts) - groove) + gem), z_min=0.0)
    return apply_standard_mount(body, mount, w_mm, h_mm, cy_hint=-0.05 * h_mm)


def motif_starburst_brooch(
    dia_mm: float = 44.0,
    n_points: int = 8,
    z_top: float = 6.2,
    bottom_spike: bool = True,
    hollow_center: bool = False,
    mount: str = "magnet",
) -> mf.Manifold:
    """Crisp faceted starburst / compass brooch (4, 5, 6, or 8 points) with raised center jewel."""
    r_out = 0.5 * dia_mm
    r_in = 0.44 * r_out
    poly = _star_poly(n_points, r_out, r_in)
    if hollow_center:
        body = _open_beveled_frame_from_poly(poly, frame_w=max(3.2, 0.16 * r_out), z_lip=1.6, z_ridge=z_top, name="star_open")
    else:
        base = _beveled_slab_from_poly(poly, bevel_in=min(2.6, 0.16 * r_out), z_lip=1.8, z_top=z_top - 0.8, name="star_base")
        gem, groove = make_faceted_kite_gem(
            0.0, 0.0, rx=0.26 * r_out, ry_top=0.26 * r_out, ry_bot=0.26 * r_out,
            z_base=0.0, z_girdle=z_top - 1.8, z_peak=z_top + 0.6, groove_pad=0.5, groove_floor=2.2, name="star_gem"
        )
        body = ((base - groove) + gem)
    if bottom_spike:
        sp = _ccw_symmetric_poly([(0.0, -0.4 * r_out), (0.16 * r_out, -0.75 * r_out), (0.0, -1.35 * r_out)])
        body = body + _beveled_slab_from_poly(sp, bevel_in=1.2, z_lip=1.6, z_top=z_top - 1.2, name="star_spike")
    body = clip_flat_back(body, z_min=0.0)
    return apply_standard_mount(body, mount, dia_mm, dia_mm)


def motif_gothic_cross_brooch(
    w_mm: float = 54.0,
    h_mm: float = 68.0,
    z_top: float = 7.2,
    mount: str = "brooch_magnet",
) -> mf.Manifold:
    """Flared 4-blade Gothic/Harbinger cross brooch (e.g., Arlecchino chest cross) with 4 recessed blade gems."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    # Sharp concave-flared 4-blade cross polygon (16 vertices CCW)
    outer = _ccw_symmetric_poly([
        (0.0, hh),
        (0.24 * hw, 0.55 * hh),
        (0.20 * hw, 0.22 * hh),
        (0.58 * hw, 0.28 * hh),
        (hw, 0.05 * hh),
        (0.56 * hw, -0.22 * hh),
        (0.22 * hw, -0.22 * hh),
        (0.28 * hw, -0.58 * hh),
        (0.0, -hh),
    ])
    c = outer.mean(axis=0, keepdims=True)
    ridge = c + 0.82 * (outer - c)
    inner = c + 0.64 * (outer - c)
    base = clip_flat_back(
        make_prism_from_rings(
            [outer, outer, ridge, inner],
            [-0.8, 2.0, z_top - 1.0, 3.4],
            close_bot_pt=[0.0, 0.0, -0.8],
            close_top_pt=[0.0, 0.0, 3.5],
            name="cross_base",
        ),
        z_min=0.0,
    )
    gem_c, grv_c = make_faceted_kite_gem(0.0, 0.0, rx=0.18 * hw, ry_top=0.18 * hh, ry_bot=0.18 * hh, z_base=0.0, z_girdle=4.4, z_peak=z_top + 0.4, groove_pad=0.55, groove_floor=2.4)
    # 4 blade inlay diamonds
    gems = [gem_c]
    grooves = [grv_c]
    for gx, gy, rx, ry in [
        (0.0, 0.50 * hh, 0.11 * hw, 0.20 * hh),
        (0.0, -0.50 * hh, 0.11 * hw, 0.20 * hh),
        (0.54 * hw, 0.0, 0.20 * hw, 0.11 * hh),
        (-0.54 * hw, 0.0, 0.20 * hw, 0.11 * hh),
    ]:
        g, v = make_faceted_kite_gem(gx, gy, rx=rx, ry_top=ry, ry_bot=ry, z_base=0.0, z_girdle=4.0, z_peak=z_top - 0.4, groove_pad=0.45, groove_floor=2.4)
        gems.append(g)
        grooves.append(v)
    body = clip_flat_back((base - union_all(grooves)) + union_all(gems), z_min=0.0)
    return apply_standard_mount(body, mount, w_mm, h_mm)


def motif_ship_wheel_medallion(dia_mm: float = 68.0, n_spokes: int = 6, z_top: float = 6.4, mount: str = "brooch_magnet") -> mf.Manifold:
    """Navia's iconic 6-spoke Gold Ship's Helm medallion with outer bevel ring, turned spoke handles & center hub."""
    r_hub = 0.22 * dia_mm
    r_in = 0.31 * dia_mm
    r_out = 0.41 * dia_mm
    r_tip = 0.50 * dia_mm
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    ring = make_beveled_frame_ring(
        np.column_stack([r_out * ca, r_out * sa]),
        np.column_stack([0.5 * (r_out + r_in) * ca, 0.5 * (r_out + r_in) * sa]),
        np.column_stack([r_in * ca, r_in * sa]),
        z_base=-0.5, z_outer_lip=2.0, z_ridge=z_top, z_inner_lip=2.0, name="wheel_ring",
    )
    # Central raised beveled boss hub
    hub = make_prism_from_rings(
        [np.column_stack([r_hub * ca, r_hub * sa]), np.column_stack([r_hub * ca, r_hub * sa]), np.column_stack([0.72 * r_hub * ca, 0.72 * r_hub * sa])],
        [-0.5, 2.4, z_top + 0.4],
        close_bot_pt=[0.0, 0.0, -0.5], close_top_pt=[0.0, 0.0, z_top + 0.6], name="wheel_hub",
    )
    parts = [ring, hub]
    for k in range(n_spokes):
        deg = k * 360.0 / n_spokes
        # Spoke bar from hub -> outer rim + flared turned helm handle sticking past rim!
        sp_poly = _ccw_symmetric_poly([
            (0.0, r_tip),
            (2.9, r_tip - 2.2),
            (1.9, r_out + 1.5),
            (2.5, r_out - 2.0),
            (2.4, 0.0),
        ])
        sp = _beveled_slab_from_poly(sp_poly, bevel_in=0.9, z_lip=1.8, z_top=z_top - 0.6, name="spoke").rotate([0.0, 0.0, deg])
        parts.append(sp)
    body = clip_flat_back(union_all(parts), z_min=0.0)
    return apply_standard_mount(body, mount, dia_mm, dia_mm)


def motif_fleur_de_lis_brooch(w_mm: float = 46.0, h_mm: float = 58.0, z_top: float = 6.8, mount: str = "brooch_magnet") -> mf.Manifold:
    """Fontaine royal fleur-de-lis crest brooch (Neuvillette / Clorinde / Furina) with stepped diamond backplate."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    # Diamond base plaque
    dia_o = np.array([[0, hh], [-hw * 0.85, 0], [0, -hh], [hw * 0.85, 0]], dtype=np.float64)
    base = _beveled_slab_from_poly(dia_o, bevel_in=3.0, z_lip=1.8, z_top=4.6, recess_in=5.5, z_recess=3.0, name="fleur_base")
    # Center sculpted fleur lance petal
    c_L = [(0.0, 0.92 * hh), (-0.18 * hw, 0.45 * hh), (-0.12 * hw, 0.0), (-0.20 * hw, -0.35 * hh), (0.0, -0.82 * hh)]
    c_R = [(-x, y) for (x, y) in c_L]
    center = build_sculpted_ribbon_mm(c_L, c_R, lambda s, u, w: 3.0 + (z_top - 2.6) * (1.0 - np.abs(2.0 * u - 1.0)) ** 0.8, n_s=48, n_u=22, z_base=0.0, name="fleur_c")
    # Sweeping side scroll petals (mirrored!)
    p_L = [(0.05 * hw, -0.15 * hh), (0.45 * hw, 0.15 * hh), (0.95 * hw, 0.25 * hh), (0.85 * hw, -0.18 * hh)]
    p_R = [(0.05 * hw, -0.35 * hh), (0.38 * hw, -0.08 * hh), (0.68 * hw, 0.02 * hh), (0.65 * hw, -0.22 * hh)]
    petals = mirror_x_union(build_sculpted_ribbon_mm(p_L, p_R, lambda s, u, w: 3.0 + (z_top - 3.0) * (1.0 - np.abs(2.0 * u - 1.0)) ** 0.85, n_s=40, n_u=20, z_base=0.0, name="fleur_p"))
    # Horizontal cross-band + raised center jewel
    bar = mf.Manifold.cube([0.55 * w_mm, 4.6, z_top - 1.4], center=True).translate([0.0, -0.18 * hh, 0.5 * (z_top - 1.4)])
    gem, groove = make_faceted_kite_gem(0.0, 0.12 * hh, rx=0.16 * hw, ry_top=0.22 * hh, ry_bot=0.22 * hh, z_base=0.0, z_girdle=4.4, z_peak=z_top + 0.6, groove_pad=0.5, groove_floor=2.4)
    body = clip_flat_back(((base + center + petals + bar) - groove) + gem, z_min=0.0)
    return apply_standard_mount(body, mount, w_mm, h_mm)


def motif_pleated_fan_crest(w_mm: float = 82.0, h_mm: float = 54.0, n_ribs: int = 7, z_top: float = 6.0, bottom_medallion: bool = True, mount: str = "brooch_magnet") -> mf.Manifold:
    """Inazuma pleated metallic fan crest (Raiden Shogun / Yae Miko / Ayaka) with raised ribs & optional medallion."""
    r_out = 0.72 * h_mm
    r_in = 0.14 * h_mm
    span_deg = 128.0
    ang_s = math.radians(90.0 - 0.5 * span_deg)
    ang_e = math.radians(90.0 + 0.5 * span_deg)
    pts = []
    for a in np.linspace(ang_s, ang_e, 28):
        pts.append((r_out * math.cos(a), r_out * math.sin(a) - 0.15 * h_mm))
    for a in reversed(np.linspace(ang_s, ang_e, 16)):
        pts.append((r_in * math.cos(a), r_in * math.sin(a) - 0.15 * h_mm))
    fan_base = _beveled_slab_from_poly(np.asarray(pts), bevel_in=2.4, z_lip=1.8, z_top=z_top - 1.4, name="fan_base")
    parts = [fan_base]
    # Raised radial fan pleat ribs
    for k in range(n_ribs):
        a = ang_s + (ang_e - ang_s) * k / max(n_ribs - 1, 1)
        ca, sa = math.cos(a), math.sin(a)
        nx, ny = -sa, ca
        y0_off = -0.15 * h_mm
        p0 = np.array([r_in * ca, r_in * sa + y0_off])
        p1 = np.array([(r_out - 1.5) * ca, (r_out - 1.5) * sa + y0_off])
        hw = 1.6
        rib_poly = np.array([p0 - hw * np.array([nx, ny]), p1 - hw * 0.7 * np.array([nx, ny]), p1 + hw * 0.7 * np.array([nx, ny]), p0 + hw * np.array([nx, ny])])
        parts.append(_beveled_slab_from_poly(rib_poly, bevel_in=0.7, z_lip=2.2, z_top=z_top, name="fan_rib"))
    if bottom_medallion:
        # Circular Inazuma kamon / mitsudomoe medallion boss at pivot!
        med_r = 0.25 * h_mm
        ang_c = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
        med_xy = np.column_stack([med_r * np.cos(ang_c), med_r * np.sin(ang_c) - 0.18 * h_mm])
        parts.append(_beveled_slab_from_poly(med_xy, bevel_in=2.4, z_lip=2.2, z_top=z_top + 0.6, recess_in=4.4, z_recess=3.6, name="fan_med"))
        # 3 raised comma/tomoe beads inside medallion!
        for k in range(3):
            ta = math.radians(90.0 + k * 120.0)
            cx = 0.46 * med_r * math.cos(ta)
            cy = 0.46 * med_r * math.sin(ta) - 0.18 * h_mm
            parts.append(mf.Manifold.sphere(2.8, circular_segments=18).translate([cx, cy, z_top - 1.2]))
    body = clip_flat_back(union_all(parts), z_min=0.0)
    return apply_standard_mount(body, mount, w_mm, h_mm, cy_hint=0.05 * h_mm)


def motif_rosette_flower_clasp(dia_mm: float = 36.0, n_petals: int = 5, z_top: float = 5.6, mount: str = "magnet_stitch") -> mf.Manifold:
    """Crisp faceted 5-petal sakura/plum or 6-petal rosette clasp (Hu Tao / Ayaka / Yae / Raiden)."""
    outer = _rosette_petal_poly(n_petals, 0.5 * dia_mm, 0.26 * dia_mm, n_per_petal=8)
    base = _beveled_slab_from_poly(outer, bevel_in=min(2.2, 0.12 * dia_mm), z_lip=1.8, z_top=z_top - 0.6, name="rosette")
    boss = mf.Manifold.cylinder(z_top + 0.4, 0.17 * dia_mm, 0.12 * dia_mm, circular_segments=28)
    body = clip_flat_back(base + boss, z_min=0.0)
    return apply_standard_mount(body, mount, dia_mm, dia_mm)


def motif_crescent_moon_pendant(dia_mm: float = 42.0, z_top: float = 5.4, center_star: bool = True, top_eyelet: bool = True, mount: str = "none") -> mf.Manifold:
    """Crescent moon cradle pendant with optional central faceted 4-point star drop (Columbina / Citlali / Mona)."""
    r_out = 0.5 * dia_mm
    r_in = 0.36 * dia_mm
    c_out = mf.Manifold.cylinder(z_top, r_out, r_out * 0.94, circular_segments=48)
    c_cut = mf.Manifold.cylinder(z_top + 4.0, r_in, r_in, circular_segments=48).translate([0.0, 0.22 * r_out, -1.0])
    cresc = c_out - c_cut
    parts = [cresc]
    if center_star:
        st = _beveled_slab_from_poly(_star_poly(4, 0.28 * dia_mm, 0.11 * dia_mm), bevel_in=1.2, z_lip=1.8, z_top=z_top + 0.4, name="moon_star").translate([0.0, -0.02 * dia_mm, 0.0])
        bridge = mf.Manifold.cube([3.2, 0.32 * dia_mm, 3.0], center=True).translate([0.0, -0.25 * dia_mm, 1.5])
        parts.extend([st, bridge])
    if top_eyelet:
        # Attach eyelet cleanly at the thick bottom or left/right horn? Attach at top center bridge if center_star, else bottom-cradle outer arc!
        if center_star:
            parts.append(make_jump_ring_eyelet(0.0, 0.34 * dia_mm, outer_r=3.8, hole_r=1.7, z_base=-0.4, z_top=3.4))
            parts.append(mf.Manifold.cube([4.2, 6.0, 3.4], center=True).translate([0.0, 0.24 * dia_mm, 1.7]))
        else:
            parts.append(make_jump_ring_eyelet(0.0, -r_out - 1.6, outer_r=3.8, hole_r=1.7, z_base=-0.4, z_top=3.4))
            parts.append(mf.Manifold.cube([4.4, 5.2, 3.4], center=True).translate([0.0, -r_out + 0.8, 1.7]))
    body = clip_flat_back(union_all(parts), z_min=0.0)
    return apply_standard_mount(body, mount, dia_mm, dia_mm)


def motif_curved_crown_tiara(
    arc_w_mm: float = 152.0,
    h_mm: float = 52.0,
    radius_mm: float = 84.0,
    n_arches: int = 5,
    spires_with_balls: bool = True,
    with_rig: bool = True,
) -> mf.Manifold:
    """
    MW_99-Style Curved Head/Hat Crown Filigree Arch (Furina top-hat crown, Yae shrine crown,
    Nahida leaf crown, Nilou dance tiara, Ayaka kabuto crest)!
    Wraps seamlessly onto `radius_mm` via `warp_cylinder_x(..., max_edge_mm=2.5)` with
    optional hidden rear `MW_66` hair-clip/pin bridges (`10.40 x 2.55 mm` pre-slotted!).
    """
    half_w = 0.5 * arc_w_mm
    band_h = 9.5
    # Base band subdivided cleanly along X
    pts_band = []
    for xv in np.linspace(-half_w, half_w, 40):
        pts_band.append((float(xv), 0.0))
    for xv in np.linspace(half_w, -half_w, 40):
        pts_band.append((float(xv), band_h))
    parts = [_extrude_ccw_poly(np.asarray(pts_band), height=4.4, z0=0.0)]

    # Openwork Gothic arches + towering center & side spires!
    pitch = arc_w_mm / n_arches
    for i in range(n_arches):
        xc = -half_w + (i + 0.5) * pitch
        dist_center = abs(i - 0.5 * (n_arches - 1)) / max(0.5 * (n_arches - 1), 1.0)
        arch_h = h_mm * (1.0 - 0.34 * dist_center)
        hw_a = 0.48 * pitch
        a_out = np.array([
            [xc - hw_a, band_h - 1.5],
            [xc - 0.72 * hw_a, band_h + 0.52 * arch_h],
            [xc, band_h + arch_h],
            [xc + 0.72 * hw_a, band_h + 0.52 * arch_h],
            [xc + hw_a, band_h - 1.5],
        ], dtype=np.float64)
        parts.append(_open_beveled_frame_from_poly(a_out, frame_w=4.2, z_lip=2.0, z_ridge=5.4, name="crown_arch"))
        if spires_with_balls:
            parts.append(mf.Manifold.sphere(3.2 if dist_center < 0.1 else 2.5, circular_segments=20).translate([xc, band_h + arch_h + 1.5, 2.8]))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    if with_rig:
        # 3 hidden underside MW_66 clip/bobby-pin bridges (center + left/right anti-wobble!)
        b_c = make_diamond_tunnel_box(10.4, 2.55, 8.0, wall=2.0, base_embed=2.0, axis="y").translate([0.0, 5.0, 0.0])
        b_r = make_diamond_tunnel_box(10.4, 2.55, 8.0, wall=2.0, base_embed=2.0, axis="y").translate([0.62 * half_w, 5.0, 0.0])
        b_l = b_r.mirror([1.0, 0.0, 0.0])
        flat = flat + b_c + b_r + b_l
    return warp_cylinder_x(flat, radius_mm=radius_mm, max_edge_mm=2.5)


def motif_curved_cuff_or_pauldron(
    arc_w_mm: float = 110.0,
    h_mm: float = 58.0,
    radius_mm: float = 52.0,
    pointed_arch: bool = True,
    with_strap_bridges: bool = True,
) -> mf.Manifold:
    """
    MW_99-Style Curved Cuff, Thigh Arch, Shoulder Pauldron, Hip Tasset, or Shin Greave!
    Wraps cleanly onto limb/shoulder radius with crisp raised gold border trim and
    pre-slotted hidden underside webbing/elastic strap bridges!
    """
    hw, hh = 0.5 * arc_w_mm, 0.5 * h_mm
    if pointed_arch:
        outer = _ccw_symmetric_poly([
            (0.0, hh + 0.18 * h_mm),
            (0.45 * hw, hh),
            (hw, 0.45 * hh),
            (0.92 * hw, -hh),
            (0.0, -hh - 0.12 * h_mm),
        ])
    else:
        outer = _ccw_symmetric_poly([(0.0, hh), (hw, 0.85 * hh), (0.94 * hw, -0.85 * hh), (0.0, -hh)])
    plate = _beveled_slab_from_poly(outer, bevel_in=3.8, z_lip=2.2, z_top=5.8, recess_in=6.8, z_recess=4.0, name="cuff_plate")
    gem, groove = make_faceted_kite_gem(0.0, 0.0, rx=0.14 * hw, ry_top=0.26 * hh, ry_bot=0.26 * hh, z_base=0.0, z_girdle=4.6, z_peak=6.6, groove_pad=0.6, groove_floor=2.8)
    flat = clip_flat_back(((plate - groove) + gem), z_min=0.0)
    if with_strap_bridges:
        sw = min(21.6, 0.55 * h_mm)
        br_r = make_diamond_tunnel_box(sw, 3.4, 8.5, wall=2.2, base_embed=2.2, axis="x").translate([0.64 * hw, 0.0, 0.0])
        br_l = br_r.mirror([1.0, 0.0, 0.0])
        flat = flat + br_r + br_l
    return warp_cylinder_x(flat, radius_mm=radius_mm, max_edge_mm=2.5)


def motif_curved_side_mask(
    arc_w_mm: float = 108.0,
    h_mm: float = 76.0,
    radius_mm: float = 78.0,
    with_rig: bool = True,
) -> mf.Manifold:
    """
    MW_99-Style Curved Side-Head Fatui / Kitsune Mask (e.g., Tartaglia Childe mask!)
    fitted to adult temple/crown radius with sculpted brow ridges, recessed eyes, and hidden MW_66 clip tunnels!
    """
    hw, hh = 0.5 * arc_w_mm, 0.5 * h_mm
    outer = _ccw_symmetric_poly([
        (0.0, hh),
        (0.32 * hw, 0.72 * hh),
        (0.82 * hw, 0.92 * hh),  # swept fox/harbinger ears!
        (hw, 0.25 * hh),
        (0.84 * hw, -0.45 * hh),
        (0.45 * hw, -0.82 * hh),
        (0.0, -hh),
    ])
    shell = _beveled_slab_from_poly(outer, bevel_in=4.0, z_lip=2.2, z_top=6.4, recess_in=7.5, z_recess=4.6, name="mask_shell")
    # Sculpted nose/forehead crest + recessed cat-eye slits
    nose_L = [(0.0, 0.78 * hh), (-5.5, 0.18 * hh), (-4.0, -0.35 * hh), (0.0, -0.82 * hh)]
    nose = build_sculpted_ribbon_mm(nose_L, [(-x, y) for x, y in nose_L], lambda s, u, w: 4.0 + 3.8 * (1.0 - np.abs(2 * u - 1)) ** 0.8, n_s=44, n_u=22, z_base=0.0, name="mask_nose")
    eye_r = _extrude_ccw_poly(np.array([[10.0, 4.0], [26.0, 14.0], [34.0, 5.0], [18.0, -5.0]]), height=12.0, z0=2.4)
    flat = clip_flat_back((shell + nose) - mirror_x_union(eye_r), z_min=0.0)
    if with_rig:
        b1 = make_diamond_tunnel_box(10.4, 2.55, 9.0, wall=2.2, base_embed=2.2, axis="y").translate([0.0, 12.0, 0.0])
        b2 = make_diamond_tunnel_box(10.4, 2.55, 9.0, wall=2.2, base_embed=2.2, axis="y").translate([0.0, -18.0, 0.0])
        flat = flat + b1 + b2
    return warp_cylinder_x(flat, radius_mm=radius_mm, max_edge_mm=2.5)


def motif_curved_sunglasses_visor(arc_w_mm: float = 148.0, h_mm: float = 48.0, radius_mm: float = 80.0, flame_wings: bool = True, with_rig: bool = True) -> mf.Manifold:
    """MW_99-Style Curved Visor / Sunglasses Frame (Mavuika flame glasses, Xilonen DJ shades, Kinich pixel visor)."""
    hw, hh = 0.5 * arc_w_mm, 0.5 * h_mm
    outer = _ccw_symmetric_poly([
        (0.0, 0.42 * hh),
        (0.35 * hw, 0.72 * hh),
        (0.85 * hw, 0.98 * hh if flame_wings else 0.72 * hh),
        (hw, 0.30 * hh),
        (0.82 * hw, -0.78 * hh),
        (0.32 * hw, -0.82 * hh),
        (0.14 * hw, -0.35 * hh),
        (0.0, -0.15 * hh),
    ])
    frame = _beveled_slab_from_poly(outer, bevel_in=2.6, z_lip=2.0, z_top=5.6, name="visor_shell")
    # Open cat-eye / shield lens windows at IPD=64 mm (X=±32 mm)
    lens_r = np.array([[13.5, 4.0], [26.0, 12.0], [52.0, 13.0], [56.0, -5.0], [42.0, -13.0], [18.0, -10.0]], dtype=np.float64)
    flat = clip_flat_back(frame - mirror_x_union(_extrude_ccw_poly(lens_r, height=14.0, z0=-2.0)), z_min=0.0)
    if with_rig:
        br_r = make_diamond_tunnel_box(12.0, 3.0, 8.0, wall=2.2, base_embed=2.2, axis="x").translate([0.82 * hw, 4.0, 0.0])
        flat = flat + br_r + br_r.mirror([1.0, 0.0, 0.0])
    return warp_cylinder_x(flat, radius_mm=radius_mm, max_edge_mm=2.5)


def motif_collar_tip_spear(w_mm: float = 28.0, h_mm: float = 34.0, with_clip_slot: bool = True) -> mf.Manifold:
    """Universal sharp Gothic/Formal Collar Tip with optional hidden click-in pinch clip tunnel."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    outer = _ccw_symmetric_poly([(0.0, 0.25 * hh), (0.35 * hw, 0.12 * hh), (hw, 0.36 * hh), (0.64 * hw, -0.30 * hh), (0.0, -hh)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.2, z_lip=1.8, z_top=4.8, recess_in=4.2, z_recess=3.0, name="ct_base")
    sp_L = [(0.0, -0.92 * hh), (-2.6, -0.15 * hh), (-1.4, 0.52 * hh), (-3.2, 0.78 * hh), (0.0, hh)]
    spine = build_sculpted_ribbon_mm(sp_L, [(-x, y) for x, y in sp_L], lambda s, u, w: 2.2 + 2.8 * (1.0 - np.abs(2 * u - 1)) ** 0.85, n_s=48, n_u=20, z_base=-0.5, name="ct_spine")
    body = clip_flat_back(base + spine, z_min=0.0)
    if with_clip_slot:
        body = apply_click_in_clip_slot(body, cx=0.0, cy=-0.38 * hh, tang_w=5.4, tang_h=2.0, slot_depth_y=8.2, z_floor=1.10, open_dir="+y")
    return body


def motif_belt_buckle_frame(w_mm: float = 52.0, h_mm: float = 36.0, style: str = "rect", z_top: float = 5.4) -> mf.Manifold:
    """Crisp beveled belt / garter / harness buckle (rect, diamond, hex, infinity_x, or clover)."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if style == "diamond":
        outer = np.array([[0, hh], [-hw, 0], [0, -hh], [hw, 0]], dtype=np.float64)
        return _open_beveled_frame_from_poly(outer, frame_w=min(5.2, 0.24 * hh), z_lip=1.8, z_ridge=z_top, name="bkl_dia")
    if style == "hex":
        outer = np.array([[-0.65 * hw, hh], [-hw, 0], [-0.65 * hw, -hh], [0.65 * hw, -hh], [hw, 0], [0.65 * hw, hh]], dtype=np.float64)
        return _open_beveled_frame_from_poly(outer, frame_w=min(5.2, 0.24 * hh), z_lip=1.8, z_ridge=z_top, name="bkl_hex")
    if style == "infinity_x":
        def _dr(cx):
            o = np.array([[cx, hh], [cx - 0.55 * hw, 0], [cx, -hh], [cx + 0.55 * hw, 0]], dtype=np.float64)
            return _open_beveled_frame_from_poly(o, frame_w=4.4, z_lip=1.8, z_ridge=z_top, name="bkl_inf")
        return clip_flat_back(_dr(-0.42 * hw) + _dr(0.42 * hw), z_min=0.0)
    # Default: sharp beveled rectangular buckle with center crossbar!
    outer = np.array([[-hw, hh], [-hw, -hh], [hw, -hh], [hw, hh]], dtype=np.float64)
    fr = _open_beveled_frame_from_poly(outer, frame_w=min(5.0, 0.24 * min(w_mm, h_mm)), z_lip=1.8, z_ridge=z_top, name="bkl_rect")
    bar = mf.Manifold.cube([4.4, h_mm - 2.0, z_top - 0.8], center=True).translate([0.0, 0.0, 0.5 * (z_top - 0.8)])
    return clip_flat_back(fr + bar, z_min=0.0)


def motif_hairpin_stick(length_mm: float = 148.0, finial_style: str = "cloud", finial_w: float = 26.0) -> mf.Manifold:
    """Traditional Liyue / Inazuma rigid hairpin stick with sculpted trefoil cloud, star, or feather finial (0 supports!)."""
    # Tapered beveled shaft from Y = -0.68*L (tip) up to Y = +0.20*L (collar)
    y_bot = -0.68 * length_mm
    y_col = 0.20 * length_mm
    sh_L = [(0.0, y_bot), (-1.6, y_bot + 18.0), (-2.8, 0.0), (-3.2, y_col), (-2.6, y_col + 0.38 * finial_w)]
    shaft = build_sculpted_ribbon_mm(sh_L, [(-x, y) for x, y in sh_L], lambda s, u, w: 1.6 + 2.8 * (1.0 - np.abs(2 * u - 1)) ** 0.8, n_s=60, n_u=18, z_base=-0.4, min_tip_w_mm=1.2, name="hp_shaft")
    if finial_style == "star":
        fin = _beveled_slab_from_poly(_star_poly(4, 0.55 * finial_w, 0.24 * finial_w), bevel_in=1.6, z_lip=1.8, z_top=5.2).translate([0.0, y_col + 0.35 * finial_w, 0.0])
    elif finial_style == "rosette":
        fin = motif_rosette_flower_clasp(finial_w, n_petals=5, z_top=5.2, mount="none").translate([0.0, y_col + 0.35 * finial_w, 0.0])
    else:
        # Sculpted Liyue trefoil cloud finial!
        c1 = mf.Manifold.cylinder(5.0, 0.36 * finial_w, 0.28 * finial_w, circular_segments=28).translate([0.0, y_col + 0.42 * finial_w, 0.0])
        c2 = mf.Manifold.cylinder(4.6, 0.28 * finial_w, 0.21 * finial_w, circular_segments=28).translate([0.26 * finial_w, y_col + 0.22 * finial_w, 0.0])
        c3 = c2.mirror([1.0, 0.0, 0.0])
        fin = c1 + c2 + c3
    lug = make_jump_ring_eyelet(0.22 * finial_w, y_col + 0.14 * finial_w, outer_r=3.6, hole_r=1.6, z_base=-0.4, z_top=3.2)
    return clip_flat_back(shaft + fin + lug, z_min=0.0)


def motif_faceted_stud_or_button(dia_mm: float = 24.0, shape: str = "diamond", z_top: float = 5.0, mount: str = "stitch") -> mf.Manifold:
    """Compact beveled stud, lapel boss, or embossed cuff button (diamond, triangle, square, round, heart, clover, maple)."""
    r = 0.5 * dia_mm
    if shape == "triangle":
        poly = np.array([[0.0, r], [-0.92 * r, -0.78 * r], [0.92 * r, -0.78 * r]], dtype=np.float64)
    elif shape == "square":
        poly = np.array([[-0.88 * r, 0.88 * r], [-0.88 * r, -0.88 * r], [0.88 * r, -0.88 * r], [0.88 * r, 0.88 * r]], dtype=np.float64)
    elif shape == "round":
        ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        poly = np.column_stack([r * np.cos(ang), r * np.sin(ang)])
    elif shape == "heart":
        poly = _heart_poly(r, r * 0.95, n_pts=40)
    elif shape == "clover":
        poly = _rosette_petal_poly(4, r, 0.34 * r, n_per_petal=8)
    elif shape == "maple":
        poly = _star_poly(7, r, 0.44 * r)
    else:
        poly = np.array([[0.0, r * 1.15], [-r * 0.85, 0.0], [0.0, -r * 1.15], [r * 0.85, 0.0]], dtype=np.float64)
    body = _beveled_slab_from_poly(poly, bevel_in=min(2.2, 0.20 * r), z_lip=1.6, z_top=z_top, name=f"stud_{shape}")
    return apply_standard_mount(body, mount, dia_mm, dia_mm)


def motif_ring_or_bangle(inner_dia_mm: float = 18.5, height_mm: float = 10.0, wall_mm: float = 2.2, open_gap_mm: float = 3.5, claw_tip: bool = False) -> mf.Manifold:
    """Ergonomic finger ring, knuckle armor band, or wrist bangle with comfortable open sizing gap (0 supports!)."""
    r_in = 0.5 * inner_dia_mm
    r_out = r_in + wall_mm
    c = min(0.8, 0.32 * wall_mm)
    prof = np.array([
        [r_in + c, 0.0], [r_out - c, 0.0], [r_out, c], [r_out, height_mm - c],
        [r_out - c, height_mm], [r_in + c, height_mm], [r_in, height_mm - c], [r_in, c],
    ], dtype=np.float64)
    ring = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=52)
    if open_gap_mm > 0.0:
        gap = mf.Manifold.cube([open_gap_mm, r_out + 4.0, height_mm + 4.0], center=False).translate([-0.5 * open_gap_mm, -(r_out + 4.0), -2.0])
        ring = ring - gap
    if claw_tip:
        # Add pointed gothic finger-armor claw peak on front +Y side!
        tip = mf.Manifold.cylinder(height_mm * 0.65, wall_mm * 1.1, 0.5, circular_segments=12).translate([0.0, r_out - 0.5, height_mm])
        ring = ring + tip
    return clip_flat_back(ring, z_min=0.0)


def motif_pendant_drop(w_mm: float = 24.0, h_mm: float = 46.0, style: str = "spear", z_top: float = 5.4) -> mf.Manifold:
    """Articulated hanging pendant drop / earring / tassel plate with reinforced top jump-ring eyelet."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if style == "fan":
        outer = _ccw_symmetric_poly([(0.0, hh), (0.35 * hw, 0.65 * hh), (hw, -0.55 * hh), (0.55 * hw, -hh), (0.0, -0.88 * hh)])
    elif style == "diamond":
        outer = np.array([[0, hh], [-hw, 0], [0, -hh], [hw, 0]], dtype=np.float64)
    else:
        outer = _ccw_symmetric_poly([(0.0, 0.72 * hh), (hw, 0.85 * hh), (0.62 * hw, 0.0), (0.0, -hh)])
    slab = _beveled_slab_from_poly(outer, bevel_in=min(2.2, 0.22 * hw), z_lip=1.6, z_top=z_top, name="drop_slab")
    top_anchor_y = (0.72 * hh) if style == "spear" else (0.94 * hh)
    lug = make_jump_ring_eyelet(0.0, top_anchor_y + 2.0, outer_r=3.6, hole_r=1.65, z_base=-0.4, z_top=3.2)
    gus = mf.Manifold.cube([4.4, 5.2, 3.2], center=True).translate([0.0, top_anchor_y - 0.4, 1.6])
    return clip_flat_back(slab + gus + lug, z_min=0.0)


def motif_cord_aglet(dia_mm: float = 10.0, height_mm: float = 22.0) -> mf.Manifold:
    """Tapered cord end-cap / tassel ferrule with internal knot retention chamber (0 supports!)."""
    r = 0.5 * dia_mm
    prof = np.array([
        [0.64 * r, 0.0], [r, 0.0], [1.06 * r, 2.0], [0.92 * r, 3.2],
        [0.78 * r, height_mm - 3.5], [0.86 * r, height_mm - 2.0], [0.70 * r, height_mm],
        [0.46 * r, height_mm], [0.46 * r, 8.0], [0.64 * r, 6.0],
    ], dtype=np.float64)
    prof = _ensure_ccw(prof)
    return clip_flat_back(mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=36), z_min=0.0)


def motif_dice_pendant(size_mm: float = 24.0) -> mf.Manifold:
    """Yelan's iconic beveled 6-sided casino dice necklace pendant with recessed pips + top bail eyelet!"""
    s = size_mm
    cube = mf.Manifold.cube([s, s, s], center=True)
    # Chamfered bevel shell via intersection with scaled octahedron/rotated cubes!
    b = 0.86 * s
    cham = mf.Manifold.sphere(0.84 * s, circular_segments=24)
    die = (cube ^ cham).translate([0.0, 0.0, 0.5 * s])
    # Carve iconic recessed pips on top (+Z) and 4 sides!
    r_p = 0.095 * s
    o = 0.25 * s
    pips = []
    # Top face: 4 corner pips (leaving solid center pad for top bail!)
    for px, py in [(-o, -o), (o, -o), (-o, o), (o, o)]:
        pips.append(mf.Manifold.sphere(r_p, circular_segments=14).translate([px, py, s + 0.1]))
    # Front/back/left/right side pips
    for py, pz in [(0, 0.5 * s), (-o, 0.5 * s - o), (o, 0.5 * s + o)]:
        pips.append(mf.Manifold.sphere(r_p, circular_segments=14).translate([0.5 * s + 0.1, py, pz]))
        pips.append(mf.Manifold.sphere(r_p, circular_segments=14).translate([-0.5 * s - 0.1, py, pz]))
    for px, pz in [(-o, 0.5 * s - o), (o, 0.5 * s - o), (-o, 0.5 * s + o), (o, 0.5 * s + o)]:
        pips.append(mf.Manifold.sphere(r_p, circular_segments=14).translate([px, 0.5 * s + 0.1, pz]))
        pips.append(mf.Manifold.sphere(r_p, circular_segments=14).translate([px, -0.5 * s - 0.1, pz]))
    die = die - union_all(pips)
    # Top jump-ring bail loop anchored into solid plinth pad!
    plinth = mf.Manifold.cylinder(2.6, 3.8, 3.0, circular_segments=24).translate([0.0, 0.0, s - 1.4])
    bail = make_jump_ring_eyelet(0.0, 0.0, outer_r=4.2, hole_r=1.9, z_base=-2.0, z_top=2.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, s + 1.8])
    return clip_flat_back(die + plinth + bail, z_min=0.0)


def motif_shoe_toe_chevron(w_mm: float = 44.0, h_mm: float = 38.0, radius_mm: float = 34.0) -> mf.Manifold:
    """Curved shoe-toe V-chevron metallic appliqué (Ningguang / Neuvillette / Furina / Navia)."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    outer = _ccw_symmetric_poly([(0.0, -0.15 * hh), (0.68 * hw, hh), (hw, 0.72 * hh), (0.0, -hh)])
    flat = _beveled_slab_from_poly(outer, bevel_in=2.0, z_lip=1.6, z_top=4.2, name="shoe_chev")
    return warp_cylinder_x(flat, radius_mm=radius_mm, max_edge_mm=2.2)


def motif_headphones_earpiece(dia_mm: float = 54.0, z_top: float = 18.0) -> mf.Manifold:
    """Alhaitham's iconic sculpted geometric acoustic ear-cup / headphone housing (2x L/R)."""
    r = 0.5 * dia_mm
    ang = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    oct_o = np.column_stack([r * np.cos(ang), r * np.sin(ang)])
    oct_m = np.column_stack([0.82 * r * np.cos(ang), 0.82 * r * np.sin(ang)])
    oct_i = np.column_stack([0.52 * r * np.cos(ang), 0.52 * r * np.sin(ang)])
    cup = make_prism_from_rings([oct_o, oct_o, oct_m, oct_i], [0.0, 6.0, z_top - 3.5, z_top], close_bot_pt=[0, 0, 0], close_top_pt=[0, 0, z_top], name="hp_cup")
    # Recessed emerald accent ring on outer shell + headband clip slot!
    gem, groove = make_faceted_kite_gem(0.0, 0.0, rx=0.22 * r, ry_top=0.34 * r, ry_bot=0.34 * r, z_base=6.0, z_girdle=z_top - 1.5, z_peak=z_top + 1.8, groove_pad=0.8, groove_floor=z_top - 3.0)
    body = clip_flat_back(((cup - groove) + gem), z_min=0.0)
    # Recessed ear-cup hollow cavity on Z=0 back for featherweight comfort over ear!
    cav = mf.Manifold.cylinder(9.0, 0.68 * r, 0.58 * r, circular_segments=32).translate([0.0, 0.0, -0.4])
    return body - cav


def motif_bell_ornament(dia_mm: float = 28.0, height_mm: float = 30.0) -> mf.Manifold:
    """Hollow sculpted cosplay bell (Ganyu neck bell, Wanderer hat bell, Shenhe / Klee bells) printing upright with 0 supports!"""
    r = 0.5 * dia_mm
    h_bell = height_mm - 5.5
    prof = np.array([
        [0.72 * r, 0.0],
        [r, 0.0],
        [1.04 * r, 2.2],
        [0.92 * r, 0.36 * h_bell],
        [0.78 * r, 0.72 * h_bell],
        [0.44 * r, 0.94 * h_bell],
        [0.0, h_bell],
        [0.0, h_bell - 3.6],
        [0.36 * r, 0.80 * h_bell],
        [0.64 * r, 0.45 * h_bell],
        [0.72 * r, 2.4],
    ], dtype=np.float64)
    prof = _ensure_ccw(prof)
    dome = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=44)
    # Raised waist molding band around the bell
    band = mf.Manifold.cylinder(2.6, 0.96 * r, 0.96 * r, circular_segments=44).translate([0.0, 0.0, 0.34 * h_bell])
    inner_clear = mf.Manifold.cylinder(0.65 * h_bell, 0.66 * r, 0.45 * r, circular_segments=36).translate([0.0, 0.0, -0.5])
    # Top jump-ring bail loop (thickened so zero supports needed & single-island solid!)
    bail = make_jump_ring_eyelet(0.0, 0.0, outer_r=4.6, hole_r=2.0, z_base=-2.2, z_top=2.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, h_bell + 2.2])
    cap = mf.Manifold.cylinder(3.2, 0.34 * r, 0.24 * r, circular_segments=28).translate([0.0, 0.0, h_bell - 1.4])
    return clip_flat_back(((dome + band) - inner_clear) + cap + bail, z_min=0.0)


def motif_key_or_dagger_charm(length_mm: float = 58.0, head_w_mm: float = 22.0, style: str = "key", z_top: float = 5.2) -> mf.Manifold:
    """Ornate cosplay key / sword-crest / zipper-pull charm (Kaveh, Alhaitham, Mavuika, Eula, Wriothesley)."""
    y_top = 0.50 * length_mm
    y_bot = -0.50 * length_mm
    sh_L = [(0.0, y_bot), (-2.2, y_bot + 7.0), (-2.4, 0.16 * length_mm), (-3.0, 0.28 * length_mm)]
    shaft = build_sculpted_ribbon_mm(sh_L, [(-x, y) for x, y in sh_L], lambda s, u, w: 1.8 + (z_top - 1.8) * (1.0 - np.abs(2 * u - 1)) ** 0.85, n_s=44, n_u=16, z_base=-0.4, min_tip_w_mm=1.2, name="key_shaft")
    # Ornate diamond bow head
    hw = 0.5 * head_w_mm
    head_y = 0.34 * length_mm
    head_poly = np.array([[0.0, head_y + hw], [-hw, head_y], [0.0, head_y - hw], [hw, head_y]], dtype=np.float64)
    head = _open_beveled_frame_from_poly(head_poly, frame_w=min(4.2, 0.36 * hw), z_lip=1.8, z_ridge=z_top, name="key_bow")
    if style == "key":
        # Two crisp key teeth on +X side near bottom!
        t1 = mf.Manifold.cube([8.0, 4.2, z_top - 1.0], center=False).translate([0.5, y_bot + 7.5, 0.0])
        t2 = mf.Manifold.cube([6.0, 3.8, z_top - 1.0], center=False).translate([0.5, y_bot + 14.5, 0.0])
        extra = t1 + t2
    else:
        # Crossguard for dagger/sword badge!
        extra = mf.Manifold.cube([head_w_mm * 0.95, 4.4, z_top - 0.6], center=True).translate([0.0, 0.12 * length_mm, 0.5 * (z_top - 0.6)])
    lug = make_jump_ring_eyelet(0.0, head_y + hw + 1.6, outer_r=3.6, hole_r=1.6, z_base=-0.4, z_top=3.2)
    return clip_flat_back(shaft + head + extra + lug, z_min=0.0)


def motif_feather_or_leaf_brooch(w_mm: float = 48.0, h_mm: float = 54.0, style: str = "maple", z_top: float = 5.6, mount: str = "brooch_magnet") -> mf.Manifold:
    """Sculpted beveled 5-point maple leaf (Kazuha) or swept feather/wing crest (Shenhe, Diluc, Chasca, Lyney, Wanderer)."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if style == "maple":
        outer = _ccw_symmetric_poly([
            (0.0, hh),
            (0.24 * hw, 0.52 * hh),
            (0.62 * hw, 0.66 * hh),
            (0.46 * hw, 0.24 * hh),
            (hw, 0.14 * hh),
            (0.56 * hw, -0.22 * hh),
            (0.76 * hw, -0.52 * hh),
            (0.22 * hw, -0.44 * hh),
            (0.10 * hw, -hh),
            (0.0, -hh),
        ])
    else:
        # Swept twin-plume feather crest!
        outer = _ccw_symmetric_poly([
            (0.0, hh),
            (0.32 * hw, 0.72 * hh),
            (0.86 * hw, 0.36 * hh),
            (0.64 * hw, 0.10 * hh),
            (hw, -0.18 * hh),
            (0.58 * hw, -0.54 * hh),
            (0.24 * hw, -0.82 * hh),
            (0.0, -hh),
        ])
    slab = _beveled_slab_from_poly(outer, bevel_in=min(2.6, 0.12 * hw), z_lip=1.8, z_top=z_top, name=f"leaf_{style}")
    # Sculpted center quill/vein ridge
    sp_L = [(0.0, -0.92 * hh), (-2.4, -0.20 * hh), (-2.0, 0.45 * hh), (0.0, 0.88 * hh)]
    spine = build_sculpted_ribbon_mm(sp_L, [(-x, y) for x, y in sp_L], lambda s, u, w: 2.2 + 3.2 * (1.0 - np.abs(2 * u - 1)) ** 0.85, n_s=44, n_u=16, z_base=-0.4, name="leaf_vein")
    body = clip_flat_back(slab + spine, z_min=0.0)
    return apply_standard_mount(body, mount, w_mm, h_mm, cy_hint=0.0)


def motif_chain_cuff_link(length_mm: float = 48.0, width_mm: float = 22.0, z_top: float = 6.2) -> mf.Manifold:
    """Heavy beveled industrial belt/harness link or cuff bar (Wriothesley, Mavuika, Xilonen, Kinich)."""
    hw, hh = 0.5 * length_mm, 0.5 * width_mm
    outer = np.array([
        [-0.75 * hw, hh], [-hw, 0.45 * hh], [-hw, -0.45 * hh], [-0.75 * hw, -hh],
        [0.75 * hw, -hh], [hw, -0.45 * hh], [hw, 0.45 * hh], [0.75 * hw, hh],
    ], dtype=np.float64)
    return _open_beveled_frame_from_poly(outer, frame_w=min(4.8, 0.36 * hh), z_lip=2.0, z_ridge=z_top, name="chain_link")


# ===========================================================================
# UNIVERSAL SAFE REAR-MOUNT STAMPING HELPER (0 Front Breakthrough!)
# ===========================================================================
def apply_standard_mount(body: mf.Manifold, mount: str, w_mm: float, h_mm: float, cy_hint: float = 0.0) -> mf.Manifold:
    if mount == "none" or not mount:
        return body
    bb = body.bounding_box()
    z_max = float(bb[5])
    if z_max < 3.6:
        return body
    if mount == "brooch_magnet":
        if w_mm >= 36.0:
            body = apply_brooch_pin_channel(body, cx=0.0, cy=cy_hint, length=min(28.0, w_mm * 0.56), width=5.4, depth=1.65)
        if z_max >= 5.0:
            body = apply_magnet_pocket(body, cx=0.0, cy=cy_hint, dia=8.2 if min(w_mm, h_mm) >= 34.0 else 6.2, depth=1.95)
    elif mount == "magnet_stitch":
        if z_max >= 4.8:
            body = apply_magnet_pocket(body, cx=0.0, cy=cy_hint + 0.08 * h_mm, dia=6.2, depth=1.85)
        if z_max >= 4.4 and h_mm >= 26.0:
            body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=cy_hint - 0.20 * h_mm, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    elif mount == "magnet":
        if z_max >= 4.8:
            body = apply_magnet_pocket(body, cx=0.0, cy=cy_hint, dia=8.2 if min(w_mm, h_mm) >= 34.0 else 6.2, depth=1.85)
    elif mount == "stitch":
        if z_max >= 4.2:
            body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=cy_hint, bar_width=2.6, bar_thick=1.10, tunnel_w=2.0, tunnel_h=1.20, pocket_len=1.7, axis="x")
    elif mount == "hair_clip":
        # MW_66 recessed alligator/bobby-pin/hair-fork clip tunnel!
        if z_max >= 5.2:
            if min(w_mm, h_mm) >= 52.0:
                body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=cy_hint, bar_width=7.6, bar_thick=1.25, tunnel_w=10.4, tunnel_h=2.30, pocket_len=4.2, axis="x")
            else:
                body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=cy_hint, bar_width=4.6, bar_thick=1.20, tunnel_w=6.8, tunnel_h=2.10, pocket_len=2.6, axis="x")
    return body


if __name__ == "__main__":
    # Smoke-test every motif!
    tests = [
        ("teardrop", motif_teardrop_brooch()),
        ("starburst", motif_starburst_brooch()),
        ("cross", motif_gothic_cross_brooch()),
        ("ship_wheel", motif_ship_wheel_medallion()),
        ("fleur", motif_fleur_de_lis_brooch()),
        ("fan", motif_pleated_fan_crest()),
        ("rosette", motif_rosette_flower_clasp()),
        ("crescent", motif_crescent_moon_pendant()),
        ("crown", motif_curved_crown_tiara()),
        ("cuff", motif_curved_cuff_or_pauldron()),
        ("side_mask", motif_curved_side_mask()),
        ("visor", motif_curved_sunglasses_visor()),
        ("collar_tip", motif_collar_tip_spear()),
        ("buckle", motif_belt_buckle_frame()),
        ("hairpin", motif_hairpin_stick()),
        ("stud", motif_faceted_stud_or_button()),
        ("ring", motif_ring_or_bangle()),
        ("drop", motif_pendant_drop()),
        ("aglet", motif_cord_aglet()),
        ("dice", motif_dice_pendant()),
        ("shoe_chev", motif_shoe_toe_chevron()),
        ("headphones", motif_headphones_earpiece()),
        ("bell", motif_bell_ornament()),
        ("key_charm", motif_key_or_dagger_charm(style="key")),
        ("dagger_charm", motif_key_or_dagger_charm(style="dagger")),
        ("maple_brooch", motif_feather_or_leaf_brooch(style="maple")),
        ("feather_brooch", motif_feather_or_leaf_brooch(style="feather")),
        ("chain_link", motif_chain_cuff_link()),
    ]
    for nm, m in tests:
        assert m.status() == mf.Error.NoError and m.num_tri() > 10, f"FAILED {nm}"
        comps = m.decompose()
        assert len(comps) == 1, f"ISLANDS FAILED {nm}: {len(comps)} components"
    print(f"ALL {len(tests)} GENSHIN MOTIF GENERATORS PASSED 100% SINGLE-ISLAND MANIFOLD SELF-TEST!")
