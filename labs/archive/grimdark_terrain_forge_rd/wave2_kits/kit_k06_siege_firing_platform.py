#!/usr/bin/env python3
"""
Wave 2 Kit K06 — Brutalist Concrete Siege Firing Platform (`kit_k06_siege_firing_platform.py`)
==============================================================================================
Round 2 Sculptural Convergence Build — 100% original, IP-safe, MakerWorld-Exclusive-ready
Brutalist Cast-Ferrocrete Siege Artillery & Heavy-Weapons Firing Platform built strictly on
`manifold3d` via the `@CosplayDad3D` AutoLab Grimdark Terrain SDK.

Key Engineering & Sculptural Standards (A1 Mini <= 170 mm, 0/0/0/1 Single Island, <= 42 deg Support-Free):
  - Footprint ~154 x 146 x 57.5 mm (fits Bambu A1 Mini with generous clearance)
  - Exact elevated firing deck at **Z = 34.000 mm** (`KIT_REGISTRY["K06"].expected_balcony_z_mm`)
  - Dead-flat unobstructed central artillery turntable & full-coverage coffered waffle ferrocrete
    deck achieving **>= 74 mm inscribed circular base diameter** (`fits_50mm = True`, holds 60 mm+
    Heavy Weapons Teams & field artillery guns with zero base wobble!)
  - Full-surface board-formed concrete shuttering seams, paired 42-deg formwork tie-rod dimples,
    horizontal molding drip reveals, and asymmetric flak craters + stepped concrete edge spalling
    across BOTH lower battered bastion walls AND upper parapet merlons/buttresses
  - Heroic Front-Center Bolted Armored Storm-Louver Shutter (`support_free_armored_louver_bank` +
    sloped armored visor slit, 4 corner barrel hinges, drop-bolt latches & hex bolts)
  - Multi-tier organic Front-Right Artillery Shell Crater with grounded bent/twisted steel rebar
    pressed flush against the fractured concrete backing + shattered concrete slab talus to Z = 0
  - Heroic 28–32mm infantry-scale Left (`-X`) Recessed Armored Bunker Blast Door (`24 x 28 mm`
    frame, `build_armored_blast_door` double-leaf core, 4 barrel hinges, spoked 41-deg conical-hub
    locking wheel, sloped armored lintel hood & 2-step threshold apron)
  - Battle-blasted Right (`+X`) Parapet Breach with jagged terraced concrete fracture ends packed
    with 18 sculpted 28mm pinched-ear gravity-slumped burlap sandbags (ZERO thin antenna/rebar spikes!)
  - Realistic **7-step (8 x 4.25 mm equal risers!)** Rear (`+Y`) Infantry Access Staircase climbing
    smoothly from Z = 0 directly onto the exact Z = 34.000 mm deck with seamless flush buttressed
    cheek walls, recessed anti-slip tread nosings, rear breaker hatch, rear louver vent & rubble
  - Detailed corner-tucked deck props (bolted front-left ammo locker, rear-left stacked crates &
    ribbed fuel drum, chunky low horizontal steel ordnance cradle with 3 rimmed ogive shells, and
    detailed front-right bolted fire-control & munitions chest) all strictly clear of the weapon pad
  - Official 26 mm Primary Armorer's Shield (`COSPLAY / DAD 3D`) embedded via vectorized 45-deg
    SDF cutter (`embed_underside_foundry_shield`) on the dead-flat Z = 0 underside
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    build_rubble_talus_mound,
    chamfered_z_prism,
    clamp_z0_flat,
    embed_underside_foundry_shield,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import (
    beveled_x_plate,
    beveled_y_plate,
    build_armored_blast_door,
    build_crate_or_barrel_prop,
    support_free_armored_louver_bank,
    support_free_barrel_hinge,
    support_free_hex_bolt,
)


# ==============================================================================
# Configuration
# ==============================================================================
@dataclass
class SiegeFiringPlatformConfig:
    # Base plinth half-extents (with buttresses & 7-step rear stairs -> ~154 x 147 x 57.5 mm)
    plinth_hx_mm: float = 73.5
    plinth_hy_mm: float = 59.5
    deck_hx_mm: float = 69.5
    deck_hy_mm: float = 54.5
    corner_ch_front_mm: float = 21.0
    corner_ch_rear_mm: float = 11.0
    # Vertical architecture
    plinth_h_mm: float = 6.8
    deck_z_mm: float = 34.0               # EXACT KIT_REGISTRY["K06"] balcony height!
    parapet_h_mm: float = 23.5            # Total height = 57.5 mm
    parapet_thick_mm: float = 10.2
    rear_parapet_h_mm: float = 13.5       # Low rear flank cheeks = 47.5 mm
    # Realistic 7-step rear access staircase (+Y): 8 equal 4.25 mm risers = exact 34.00 mm!
    stair_clear_w_mm: float = 36.0
    stair_cheek_t_mm: float = 6.8
    stair_n_steps: int = 7                # Tops: 4.25, 8.5, 12.75, 17.0, 21.25, 25.5, 29.75 -> 34.0!
    stair_tread_mm: float = 4.9           # 7 * 4.9 = 34.3 mm run -> Y_bot = 73.3 mm
    stair_top_y_mm: float = 39.0          # Unobstructed deck Y span [-44.3, +39.0] = 83.3 mm!
    # Deck turntable center
    pad_cx_mm: float = 0.0
    pad_cy_mm: float = -3.0
    embed_foundry_mark: bool = True
    seed: int = 606

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# Reusable Support-Free <= 42 deg Brutalist Concrete & Sandbag Primitives
# ==============================================================================
def _bastion_ring(
    hx: float,
    hy: float,
    ch_front: float,
    ch_rear: float,
    z: float,
) -> np.ndarray:
    """CCW 8-vertex brutalist chamfered fortress polygon at height `z`."""
    cf = min(ch_front, hx * 0.44, hy * 0.44)
    cr = min(ch_rear, hx * 0.44, hy * 0.44)
    return np.asarray(
        [
            (-hx + cf, -hy, z),
            (hx - cf, -hy, z),
            (hx, -hy + cf, z),
            (hx, hy - cr, z),
            (hx - cr, hy, z),
            (-hx + cr, hy, z),
            (-hx, hy - cr, z),
            (-hx, -hy + cf, z),
        ],
        dtype=np.float64,
    )


def _wall_y_at_z(cfg: SiegeFiringPlatformConfig, z: float, sign: float = -1.0) -> float:
    """Exact battered exterior Y coordinate of main bunker hull at height z."""
    if z <= 4.2:
        hy = cfg.plinth_hy_mm
    elif z <= cfg.plinth_h_mm:
        t = (z - 4.2) / max(1e-4, cfg.plinth_h_mm - 4.2)
        hy = cfg.plinth_hy_mm - 2.6 * t
    elif z <= 28.5:
        t = (z - cfg.plinth_h_mm) / max(1e-4, 28.5 - cfg.plinth_h_mm)
        hy0 = cfg.plinth_hy_mm - 2.6
        hy1 = cfg.deck_hy_mm - 2.3
        hy = hy0 + t * (hy1 - hy0)
    elif z <= 31.2:
        t = (z - 28.5) / 2.7
        hy = (cfg.deck_hy_mm - 2.3) + t * 2.3
    else:
        hy = cfg.deck_hy_mm
    return sign * hy


def _wall_x_at_z(cfg: SiegeFiringPlatformConfig, z: float, sign: float = -1.0) -> float:
    """Exact battered exterior X coordinate of main bunker hull at height z."""
    if z <= 4.2:
        hx = cfg.plinth_hx_mm
    elif z <= cfg.plinth_h_mm:
        t = (z - 4.2) / max(1e-4, cfg.plinth_h_mm - 4.2)
        hx = cfg.plinth_hx_mm - 2.6 * t
    elif z <= 28.5:
        t = (z - cfg.plinth_h_mm) / max(1e-4, 28.5 - cfg.plinth_h_mm)
        hx0 = cfg.plinth_hx_mm - 2.6
        hx1 = cfg.deck_hx_mm - 2.3
        hx = hx0 + t * (hx1 - hx0)
    elif z <= 31.2:
        t = (z - 28.5) / 2.7
        hx = (cfg.deck_hx_mm - 2.3) + t * 2.3
    else:
        hx = cfg.deck_hx_mm
    return sign * hx


def _support_free_h_groove_ywall(
    x0: float,
    x1: float,
    y_surface: float,
    z_center: float,
    depth_mm: float = 0.85,
    half_h_mm: float = 0.95,
    outward_sign: float = -1.0,
) -> mf.Manifold:
    """True 40-deg board-formed horizontal V-groove cutter on a Y-normal wall (ZERO >45 deg overhang!)."""
    out_pad = 0.45
    # Slope dy/dz strictly <= 1/1.18 (~40.3 deg) across the ENTIRE cutter depth so boolean wall face is <= 40.3 deg!
    slope = max(1.18, half_h_mm / max(0.15, depth_mm))
    hh_out = (depth_mm + out_pad) * slope
    y_out = y_surface + outward_sign * out_pad
    y_in = y_surface - outward_sign * depth_mm
    pts_yz = [(y_out, z_center - hh_out), (y_out, z_center + hh_out), (y_in, z_center)]
    return extrude_yz_profile(pts_yz, x0, x1)


def _support_free_h_groove_xwall(
    y0: float,
    y1: float,
    x_surface: float,
    z_center: float,
    depth_mm: float = 0.85,
    half_h_mm: float = 0.95,
    outward_sign: float = -1.0,
) -> mf.Manifold:
    """True 40-deg board-formed horizontal V-groove cutter on an X-normal wall (ZERO >45 deg overhang!)."""
    out_pad = 0.45
    slope = max(1.18, half_h_mm / max(0.15, depth_mm))
    hh_out = (depth_mm + out_pad) * slope
    x_out = x_surface + outward_sign * out_pad
    x_in = x_surface - outward_sign * depth_mm
    pts_xz = [(x_out, z_center - hh_out), (x_out, z_center + hh_out), (x_in, z_center)]
    return extrude_xz_profile(pts_xz, y0, y1)


def _vertical_v_groove_ywall(
    x_center: float,
    z0: float,
    z1: float,
    y_surface: float,
    depth_mm: float = 0.85,
    half_w_mm: float = 0.85,
    outward_sign: float = -1.0,
) -> mf.Manifold:
    """Vertical concrete shuttering panel expansion V-groove on a Y-normal wall (0% overhang!)."""
    y_out = y_surface + outward_sign * 1.8
    y_in = y_surface - outward_sign * depth_mm
    pts_xy = [(x_center - half_w_mm, y_out), (x_center + half_w_mm, y_out), (x_center, y_in)]
    return mf.Manifold.extrude(mf.CrossSection([pts_xy]), z1 - z0).translate([0.0, 0.0, z0])


def _vertical_v_groove_xwall(
    y_center: float,
    z0: float,
    z1: float,
    x_surface: float,
    depth_mm: float = 0.85,
    half_w_mm: float = 0.85,
    outward_sign: float = -1.0,
) -> mf.Manifold:
    """Vertical concrete shuttering panel expansion V-groove on an X-normal wall (0% overhang!)."""
    x_out = x_surface + outward_sign * 1.8
    x_in = x_surface - outward_sign * depth_mm
    pts_xy = [(x_out, y_center - half_w_mm), (x_out, y_center + half_w_mm), (x_in, y_center)]
    return mf.Manifold.extrude(mf.CrossSection([pts_xy]), z1 - z0).translate([0.0, 0.0, z0])


def _support_free_tie_rod_pocket(
    depth_mm: float = 1.65,
    radius_mm: float = 2.05,
    axis: str = "-Y",
) -> mf.Manifold:
    """Bold beveled concrete formwork tie-rod dimple with 41-deg pointed top crown (2.5x sharper clay read, ZERO overhang!)."""
    r = radius_mm
    d = depth_mm
    prof_xz = [
        (0.0, -r * 1.05),
        (r * 0.86, -r * 0.45),
        (r * 0.86, r * 0.35),
        (0.0, r * 1.25),
        (-r * 0.86, r * 0.35),
        (-r * 0.86, -r * 0.45),
    ]
    r_out = np.asarray([(x, -1.8, z) for x, z in prof_xz], dtype=np.float64)
    r_surf = np.asarray([(x, 0.0, z) for x, z in prof_xz], dtype=np.float64)
    r_in = np.asarray([(x * 0.36, d, z * 0.36 - d * 0.25) for x, z in prof_xz], dtype=np.float64)
    cut = loft_rings_manifold([r_out, r_surf, r_in], cap_start=True, cap_end=True)
    if axis == "-Y":
        return cut
    if axis == "+Y":
        return cut.rotate([0.0, 0.0, 180.0])
    if axis == "-X":
        return cut.rotate([0.0, 0.0, -90.0])
    if axis == "+X":
        return cut.rotate([0.0, 0.0, 90.0])
    return cut


def _support_free_flak_crater(
    radius_mm: float = 2.6,
    depth_mm: float = 1.5,
    axis: str = "-Y",
    seed: int = 1,
) -> mf.Manifold:
    """
    Asymmetric jagged artillery shrapnel / flak impact crater cutter on any vertical/battered wall.
    Strictly <= 42 deg sloped upper roof so EVERY crater prints 100% support-free!
    """
    rng = np.random.default_rng(seed)
    n_pts = 9
    angs = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    pts_xz: List[Tuple[float, float]] = []
    for ang in angs:
        rm = radius_mm * float(rng.uniform(0.72, 1.24))
        px = rm * math.cos(ang)
        pz = rm * math.sin(ang) * (1.18 if math.sin(ang) > 0 else 0.92)
        pts_xz.append((px, pz))
    r_out = np.asarray([(x, -2.0, z) for x, z in pts_xz], dtype=np.float64)
    r_surf = np.asarray([(x, 0.0, z) for x, z in pts_xz], dtype=np.float64)
    # Shift apex downward inside cavity so top facet slopes <= 42 deg!
    r_in = np.asarray([(x * 0.30, depth_mm, z * 0.28 - depth_mm * 0.42) for x, z in pts_xz], dtype=np.float64)
    cut = loft_rings_manifold([r_out, r_surf, r_in], cap_start=True, cap_end=True)
    if axis == "-Y":
        return cut
    if axis == "+Y":
        return cut.rotate([0.0, 0.0, 180.0])
    if axis == "-X":
        return cut.rotate([0.0, 0.0, -90.0])
    if axis == "+X":
        return cut.rotate([0.0, 0.0, 90.0])
    return cut


def _concrete_edge_spall_cutter(
    w: float,
    d: float,
    h: float,
    seed: int = 1,
) -> mf.Manifold:
    """
    Scalloped asymmetric top-edge concrete chip/spall cutter (removes clean CAD chamfers along
    parapet rims and embrasure lips with organic jagged rock facets; 0% overhang!).
    """
    rng = np.random.default_rng(seed)
    hw, hd = w * 0.5, d * 0.5
    # Irregular bottom trough widening cleanly upward into open air -> 0% overhang!
    bot = np.asarray([
        [-hw * float(rng.uniform(0.35, 0.55)), -hd * 0.45, 0.0],
        [hw * float(rng.uniform(0.35, 0.55)), -hd * 0.38, 0.0],
        [hw * float(rng.uniform(0.28, 0.48)), hd * 0.42, 0.0],
        [-hw * float(rng.uniform(0.28, 0.48)), hd * 0.36, 0.0],
    ], dtype=np.float64)
    mid = np.asarray([
        [-hw * float(rng.uniform(0.82, 1.02)), -hd * 0.92, h * 0.52],
        [hw * float(rng.uniform(0.82, 1.02)), -hd * 0.85, h * 0.48],
        [hw * float(rng.uniform(0.78, 0.98)), hd * 0.90, h * 0.55],
        [-hw * float(rng.uniform(0.78, 0.98)), hd * 0.84, h * 0.50],
    ], dtype=np.float64)
    top = np.asarray([
        [-hw * 1.35, -hd * 1.35, h + 2.5],
        [hw * 1.35, -hd * 1.35, h + 2.5],
        [hw * 1.35, hd * 1.35, h + 2.5],
        [-hw * 1.35, hd * 1.35, h + 2.5],
    ], dtype=np.float64)
    return loft_rings_manifold([bot, mid, top], cap_start=True, cap_end=True)


def _build_sculpted_28mm_sandbag(
    length: float = 10.6,
    width: float = 6.2,
    height: float = 3.7,
    slump_sag: float = 0.25,
    seed: int = 1,
) -> mf.Manifold:
    """
    Promotable Candidate Primitive — True 28mm Heroic-Scale Pinched-Ear Slumped Burlap Sandbag!
    Fixes the "bloated sausage" look of generic oval bags:
      - Authentic compact 28mm scale (~10.5 x 6.2 x 3.7 mm)
      - Gravity-compressed flat-bottomed belly (widest near base with <= 42 deg lower shoulder ->
        ZERO dark overhang gaps between stacked courses!)
      - Pinched stitched burlap end-ears (flattened flared corner ears at t=0 and t=1)
      - Subtle central cloth-fold crease & asymmetric organic bulge so drybrushing pops!
    """
    rng = np.random.default_rng(seed)
    n_sec = 13
    rings: List[np.ndarray] = []
    # Cross-section profile: wide flat base (y in [-0.46w, +0.46w], z=0) -> 42-deg lower shoulder ->
    # gravity-flattened pillow crown (subtle central seam dip!)
    u_prof = np.linspace(0.0, math.pi, 12)
    asym = float(rng.uniform(-0.08, 0.08))
    ear_flare = float(rng.uniform(0.95, 1.12))

    for i in range(n_sec):
        t = i / float(n_sec - 1)  # 0..1 along X
        x = (t - 0.5) * length
        # End-ear pinch profile: ends flare slightly flat (stitched corners), pinch inward at t=0.14/0.86,
        # then swell into gravity-slumped burlap pillow body!
        dist_end = min(t, 1.0 - t)
        if dist_end < 0.09:
            # Flat pinched stitched burlap corner ear (bolder drybrush catch!)
            w_fac = 0.62 * ear_flare
            h_fac = 0.22 + 0.12 * (dist_end / 0.09)
        elif dist_end < 0.20:
            # Sharper neck cinch just inside stitched ear
            u = (dist_end - 0.09) / 0.11
            w_fac = 0.62 * ear_flare + (0.84 - 0.62 * ear_flare) * u
            h_fac = 0.34 + 0.46 * u
        else:
            # Swollen slumped burlap body with crisp cloth-fold crease dip!
            body_s = math.sin(((t - 0.12) / 0.76) * math.pi)
            crease = 1.0 - 0.13 * math.exp(-((t - 0.5 - asym) / 0.10) ** 2)
            w_fac = (0.84 + 0.18 * max(0.0, body_s)) * float(rng.uniform(0.96, 1.04))
            h_fac = (0.78 + 0.24 * max(0.0, body_s)) * crease

        w_loc = width * w_fac
        h_loc = height * h_fac
        z_sag = -slump_sag * math.sin(t * math.pi)
        # Wide flat bottom footprint -> zero overhangs & tight interlocking weight compression!
        pts: List[Tuple[float, float, float]] = [
            (x, -w_loc * 0.45, 0.0),
            (x, w_loc * 0.45, 0.0),
        ]
        for ang in u_prof:
            # Superellipse-like flattened pillow crown (more rectangular-slumped than round sausage!)
            ca = math.cos(ang)
            sa = math.sin(ang)
            py = w_loc * 0.50 * math.copysign(abs(ca) ** 0.85, ca)
            pz = max(0.28, h_loc * 0.22 + h_loc * 0.78 * (sa ** 0.72) + z_sag)
            pts.append((x, py, pz))
        rings.append(np.asarray(pts, dtype=np.float64))

    return clamp_z0_flat(loft_rings_manifold(rings, cap_start=True, cap_end=True))


def _build_bastion_buttress(
    width: float = 12.6,
    proj_bot: float = 8.4,
    proj_top: float = 5.4,
    height: float = 34.0,
    extend_parapet_h: float = 0.0,
    with_niche: bool = True,
    seed: int = 1,
) -> mf.Manifold:
    """
    Heavy stepped brutalist ferrocrete bastion buttress pier (faces -Y, rear anchor +Y).
    R2 upgraded with board-formed concrete panel grooves, molded drip reveal under cornice,
    chamfered armor niche with proud sill & keystone bolt, and subtle upper edge weathering!
    """
    hw = width * 0.5
    y_back = 7.4

    def _trapezoid_ring(w_half: float, y_front: float, ch: float, z: float) -> np.ndarray:
        c = min(ch, w_half * 0.42)
        return np.asarray(
            [
                (-w_half + c, y_front, z),
                (w_half - c, y_front, z),
                (w_half, y_front + c, z),
                (w_half, y_back, z),
                (-w_half, y_back, z),
                (-w_half, y_front + c, z),
            ],
            dtype=np.float64,
        )

    rings = [
        _trapezoid_ring(hw + 1.6, -(proj_bot + 1.5), 2.2, 0.0),
        _trapezoid_ring(hw + 1.6, -(proj_bot + 1.5), 2.2, 4.6),
        _trapezoid_ring(hw + 0.3, -proj_bot, 1.8, 7.6),
        _trapezoid_ring(hw - 0.6, -proj_top, 1.6, 27.6),
        # Crisp molded drip-channel neck before cornice flare!
        _trapezoid_ring(hw - 1.1, -(proj_top - 0.5), 1.5, 28.6),
        _trapezoid_ring(hw + 0.6, -(proj_top + 1.8), 1.8, 31.3),
        _trapezoid_ring(hw + 0.6, -(proj_top + 1.8), 1.8, height),
    ]
    pier = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    parts: List[mf.Manifold] = [pier]
    if extend_parapet_h > 1.0:
        ph = extend_parapet_h
        p_rings = [
            _trapezoid_ring(hw - 0.1, -(proj_top + 0.7), 1.6, height - 0.5),
            _trapezoid_ring(hw - 0.1, -(proj_top + 0.7), 1.6, height + ph - 3.6),
            # Crisp 42-deg stepped coping cap on parapet pilaster!
            _trapezoid_ring(hw + 0.5, -(proj_top + 1.2), 1.7, height + ph - 2.6),
            _trapezoid_ring(hw + 0.5, -(proj_top + 1.2), 1.7, height + ph - 1.6),
            _trapezoid_ring(hw - 1.1, -(proj_top - 0.3), 1.4, height + ph),
        ]
        parts.append(loft_rings_manifold(p_rings, cap_start=True, cap_end=True))

    solid = batch_union(parts)
    cuts: List[mf.Manifold] = []

    # Authentic poured-ferrocrete lift seams (wider non-masonry spacing) + vertical shuttering joint + tie-rods!
    for z_gr in (17.2, 26.8):
        t = (z_gr - 7.6) / 20.0
        yf = -(proj_bot + t * (proj_top - proj_bot))
        cuts.append(_support_free_h_groove_ywall(-hw - 2.5, hw + 2.5, yf, z_gr, depth_mm=0.75, half_h_mm=0.80, outward_sign=-1.0))
        cuts.append(_support_free_h_groove_xwall(-proj_bot - 2.5, 4.0, -hw, z_gr, depth_mm=0.70, half_h_mm=0.80, outward_sign=-1.0))
        cuts.append(_support_free_h_groove_xwall(-proj_bot - 2.5, 4.0, hw, z_gr, depth_mm=0.70, half_h_mm=0.80, outward_sign=+1.0))

    if extend_parapet_h > 8.0:
        for z_gr in (height + 9.2, height + 18.2):
            if z_gr < height + extend_parapet_h - 3.2:
                cuts.append(_support_free_h_groove_ywall(-hw - 2.5, hw + 2.5, -(proj_top + 0.7), z_gr, depth_mm=0.82, half_h_mm=0.88, outward_sign=-1.0))
                cuts.append(_support_free_h_groove_xwall(-proj_top - 2.5, 4.0, -hw, z_gr, depth_mm=0.78, half_h_mm=0.88, outward_sign=-1.0))
                cuts.append(_support_free_h_groove_xwall(-proj_top - 2.5, 4.0, hw, z_gr, depth_mm=0.78, half_h_mm=0.88, outward_sign=+1.0))
        # Paired prominent tie-rod formwork dimples on upper parapet pier face!
        for sx_t in (-hw * 0.42, hw * 0.42):
            cuts.append(_support_free_tie_rod_pocket(1.55, 1.85, "-Y").translate([sx_t, -(proj_top + 0.7), height + 13.6]))

    if with_niche:
        nw = min(width * 0.44, 5.4)
        hnw = nw * 0.5
        nz0, nz_spring, nz_apex = 9.4, 21.8, 25.8
        niche_xz = [(-hnw, nz0), (hnw, nz0), (hnw, nz_spring), (0.0, nz_apex), (-hnw, nz_spring)]
        y_mid = -(proj_bot * 0.45 + proj_top * 0.55)
        cuts.append(extrude_xz_profile(niche_xz, y_mid - 4.5, y_mid + 2.2))

    # Crisp asymmetric flak craters & stepped coping spall chips on bastion piers!
    if extend_parapet_h > 10.0:
        sign_s = 1.0 if (seed % 2 == 0) else -1.0
        cuts.append(
            _support_free_flak_crater(radius_mm=2.5, depth_mm=1.65, axis="-Y", seed=seed + 31)
            .translate([hw * 0.30 * sign_s, -(proj_top + 0.7), height + (6.8 if seed % 2 == 0 else 15.2)])
        )
        cuts.append(
            _concrete_edge_spall_cutter(w=6.2, d=5.0, h=3.6, seed=seed + 41)
            .translate([hw * 0.42 * sign_s, -(proj_top + 0.2), height + extend_parapet_h - 3.3])
        )

    solid = batch_diff(solid, cuts)

    if with_niche:
        nw = min(width * 0.44, 5.4)
        hnw = nw * 0.5
        sill = beveled_y_plate(
            -hnw - 0.9, hnw + 0.9, 7.9, 10.2,
            y_surface=-proj_bot * 0.86 - proj_top * 0.14, proud_mm=1.2, outward_sign=-1.0, anchor_mm=2.6,
        )
        bolt_top = support_free_hex_bolt(r_base=1.05, proud_mm=0.58, axis="-Y", anchor_mm=1.6).translate([0.0, -(proj_top + 1.75), height - 1.5])
        solid = batch_union([solid, sill, bolt_top])

    return solid


# ==============================================================================
# 1. Core Battered Ferrocrete Bastion Hull + Buttresses + Front Shutter + Organic Crater
# ==============================================================================
def _build_battered_hull_and_front(cfg: SiegeFiringPlatformConfig) -> mf.Manifold:
    """
    Build the monolithic battered ferrocrete hull (`Z = 0 .. 34.000 mm`) with:
      - Full board-formed concrete panel seams & vertical shuttering joints + paired tie-rod pockets
      - Crisp molded cornice drip-channel reveal at Z = 28.4 mm
      - Heroic Front-Center Bolted Armored Storm-Louver Shutter (`support_free_armored_louver_bank`
        + recessed armored visor slit, 4 corner barrel hinges, drop-bolt latches & hex bolts!)
      - Multi-tier organic Front-Right Artillery Shell Crater with grounded bent rebar (ZERO air gaps!)
        + angular shattered concrete slab debris spilling flush to Z = 0!
      - 10 stepped brutalist buttress piers (Left flank widened cleanly for heroic blast door!)
    """
    phx, phy = cfg.plinth_hx_mm, cfg.plinth_hy_mm
    dhx, dhy = cfg.deck_hx_mm, cfg.deck_hy_mm
    cf, cr = cfg.corner_ch_front_mm, cfg.corner_ch_rear_mm
    dz = cfg.deck_z_mm

    hull_rings = [
        _bastion_ring(phx, phy, cf + 1.6, cr + 1.2, 0.0),
        _bastion_ring(phx, phy, cf + 1.6, cr + 1.2, 4.2),
        _bastion_ring(phx - 2.6, phy - 2.6, cf + 0.8, cr + 0.6, cfg.plinth_h_mm),
        _bastion_ring(dhx - 2.3, dhy - 2.3, cf - 0.8, cr - 0.4, 27.7),
        # Crisp 0.6 mm molded drip-reveal tuck before 40-deg upper deck cornice flare!
        _bastion_ring(dhx - 2.9, dhy - 2.9, cf - 1.0, cr - 0.5, 28.6),
        _bastion_ring(dhx, dhy, cf, cr, 31.5),       # 41.5-deg cornice flare!
        _bastion_ring(dhx, dhy, cf, cr, dz),         # Exact Z = 34.000 mm!
    ]
    hull = loft_rings_manifold(hull_rings, cap_start=True, cap_end=True)

    wall_cuts: List[mf.Manifold] = []

    # --- A. Authentic Cast-Ferrocrete Board-Forming Pour Lifts, Vertical Plank Joints & Bold Tie-Rods ---
    # Wider non-masonry pour lifts (`Z = 12.8, 23.2`) + dense vertical wooden board-form seams -> true poured concrete!
    for zs in (12.8, 23.2):
        yf = _wall_y_at_z(cfg, zs, sign=-1.0)
        yb = _wall_y_at_z(cfg, zs, sign=+1.0)
        xl = _wall_x_at_z(cfg, zs, sign=-1.0)
        xr = _wall_x_at_z(cfg, zs, sign=+1.0)
        wall_cuts.append(_support_free_h_groove_ywall(-dhx + cf - 2.0, dhx - cf + 2.0, yf, zs, depth_mm=0.92, half_h_mm=0.98, outward_sign=-1.0))
        wall_cuts.append(_support_free_h_groove_ywall(-dhx + cr, -22.5, yb, zs, depth_mm=0.92, half_h_mm=0.98, outward_sign=+1.0))
        wall_cuts.append(_support_free_h_groove_ywall(22.5, dhx - cr, yb, zs, depth_mm=0.92, half_h_mm=0.98, outward_sign=+1.0))
        wall_cuts.append(_support_free_h_groove_xwall(-dhy + cf - 2.0, dhy - cr, xl, zs, depth_mm=0.92, half_h_mm=0.98, outward_sign=-1.0))
        wall_cuts.append(_support_free_h_groove_xwall(-dhy + cf - 2.0, dhy - cr, xr, zs, depth_mm=0.92, half_h_mm=0.98, outward_sign=+1.0))

    # Vertical wooden formwork plank seams (authentic brutalist bunker board-forming!)
    yf_mid = _wall_y_at_z(cfg, 18.0, sign=-1.0)
    yb_mid = _wall_y_at_z(cfg, 18.0, sign=+1.0)
    xl_mid = _wall_x_at_z(cfg, 18.0, sign=-1.0)
    xr_mid = _wall_x_at_z(cfg, 18.0, sign=+1.0)
    for vx in (-47.0, -39.5, -32.0, 32.0, 39.5, 47.0):
        wall_cuts.append(_vertical_v_groove_ywall(vx, 7.0, 28.0, yf_mid, depth_mm=0.85, half_w_mm=0.82, outward_sign=-1.0))
    for vx in (-58.0, -51.0, -28.0, 28.0, 51.0, 58.0):
        wall_cuts.append(_vertical_v_groove_ywall(vx, 7.0, 28.0, yb_mid, depth_mm=0.85, half_w_mm=0.82, outward_sign=+1.0))
    for vy in (-34.5, -27.5, 29.0, 36.5):
        wall_cuts.append(_vertical_v_groove_xwall(vy, 7.0, 28.0, xl_mid, depth_mm=0.85, half_w_mm=0.82, outward_sign=-1.0))
        wall_cuts.append(_vertical_v_groove_xwall(vy, 7.0, 28.0, xr_mid, depth_mm=0.85, half_w_mm=0.82, outward_sign=+1.0))

    # Bold paired formwork tie-rod dimples (2.05 mm dia x 1.65 mm deep -> unmistakable tabletop read!)
    for tx in (-43.2, -35.8, 35.8, 43.2):
        for tz in (10.0, 17.8, 25.4):
            wall_cuts.append(_support_free_tie_rod_pocket(1.65, 2.05, "-Y").translate([tx, _wall_y_at_z(cfg, tz, -1.0), tz]))
    for tx in (-55.0, -28.5, 28.5, 55.0):
        for tz in (10.5, 18.2, 25.4):
            wall_cuts.append(_support_free_tie_rod_pocket(1.65, 2.05, "+Y").translate([tx, _wall_y_at_z(cfg, tz, +1.0), tz]))
    for ty in (-31.5, 33.0):
        for tz in (10.2, 18.0, 25.4):
            wall_cuts.append(_support_free_tie_rod_pocket(1.65, 2.05, "-X").translate([_wall_x_at_z(cfg, tz, -1.0), ty, tz]))
            wall_cuts.append(_support_free_tie_rod_pocket(1.65, 2.05, "+X").translate([_wall_x_at_z(cfg, tz, +1.0), ty, tz]))

    # Clustered aggregate flak craters on front-left & right-side lower concrete bays
    for fx, fz, fr, sd in (
        (-46.5, 24.5, 2.9, 11),
        (-31.5, 25.2, 2.2, 12),
        (-45.8, 14.5, 2.5, 13),
    ):
        wall_cuts.append(_support_free_flak_crater(fr, 1.65, "-Y", seed=sd).translate([fx, _wall_y_at_z(cfg, fz, -1.0), fz]))
    for fy, fz, fr, sd in ((34.5, 21.0, 3.0, 21), (31.0, 13.8, 2.3, 22), (-30.0, 17.5, 2.8, 23)):
        wall_cuts.append(_support_free_flak_crater(fr, 1.70, "+X", seed=sd).translate([_wall_x_at_z(cfg, fz, +1.0), fy, fz]))

    hull = batch_diff(hull, wall_cuts)

    # --- C. Heroic Front-Center Bolted Armored Storm-Louver Shutter (-Y, X in [-16, +16]) ---
    # Project housing proudly flush with plinth toe (`yf_sh_out = -(phy - 1.2) = -58.3`) AND carve
    # louver & visor cavities AFTER unioning into hull so the battered wall NEVER fills the cavity!
    yf_sh_out = -(phy - 1.2)
    sh_rings = [
        np.asarray([[-15.6, yf_sh_out, 5.2], [15.6, yf_sh_out, 5.2], [15.6, yf_sh_out + 12.5, 5.2], [-15.6, yf_sh_out + 12.5, 5.2]]),
        np.asarray([[-15.6, yf_sh_out, 25.8], [15.6, yf_sh_out, 25.8], [15.6, yf_sh_out + 12.5, 25.8], [-15.6, yf_sh_out + 12.5, 25.8]]),
        np.asarray([[-14.2, yf_sh_out + 3.2, 29.2], [14.2, yf_sh_out + 3.2, 29.2], [14.2, yf_sh_out + 12.5, 29.2], [-14.2, yf_sh_out + 12.5, 29.2]]),
    ]
    shutter_base = loft_rings_manifold(sh_rings, cap_start=True, cap_end=True)
    # 41-deg chamfered armored lower apron foot tying shutter cleanly down into plinth at Z = 0!
    shutter_foot = loft_rings_manifold(
        [
            np.asarray([[-16.4, -(phy + 0.2), 0.0], [16.4, -(phy + 0.2), 0.0], [16.4, yf_sh_out + 12.5, 0.0], [-16.4, yf_sh_out + 12.5, 0.0]]),
            np.asarray([[-16.4, -(phy + 0.2), 4.0], [16.4, -(phy + 0.2), 4.0], [16.4, yf_sh_out + 12.5, 4.0], [-16.4, yf_sh_out + 12.5, 4.0]]),
            np.asarray([[-15.6, yf_sh_out, 5.8], [15.6, yf_sh_out, 5.8], [15.6, yf_sh_out + 12.5, 5.8], [-15.6, yf_sh_out + 12.5, 5.8]]),
        ],
        cap_start=True, cap_end=True,
    )
    # Union shutter housing into hull FIRST, then subtract louver + visor cavities cleanly!
    hull = batch_union([hull, shutter_base, shutter_foot])

    # Carve recessed armored louver bay + insert 4 crisp 41-deg sloped steel storm-louver blades!
    fl_cav, fl_fins = support_free_armored_louver_bank(
        width_y=23.2, height_z=13.2, recess_depth_x=3.8, fin_proud_x=3.0, n_fins=4, outward_sign=1.0
    )
    # Rotate -90 deg around Z so +X louver faces -Y front!
    fl_cav = fl_cav.rotate([0.0, 0.0, -90.0]).translate([0.0, yf_sh_out, 7.6])
    fl_fins = fl_fins.rotate([0.0, 0.0, -90.0]).translate([0.0, yf_sh_out, 7.6])

    # Recessed narrow horizontal armored observation / rangefinder visor slit above louvers (Z = 21.8..24.4)
    # 41-deg sloped inner ceiling -> ZERO bridge overhang!
    v_cut = loft_rings_manifold(
        [
            np.asarray([[-10.2, yf_sh_out - 2.2, 21.8], [10.2, yf_sh_out - 2.2, 21.8], [9.2, yf_sh_out - 2.2, 24.4], [-9.2, yf_sh_out - 2.2, 24.4]]),
            np.asarray([[-9.4, yf_sh_out + 2.6, 22.0], [9.4, yf_sh_out + 2.6, 22.0], [7.8, yf_sh_out + 2.6, 22.4], [-7.8, yf_sh_out + 2.6, 22.4]]),
        ],
        cap_start=True, cap_end=True,
    )
    hull = batch_diff(hull, [fl_cav, v_cut])

    shutter_parts: List[mf.Manifold] = [fl_fins]
    # Center vertical armored mullion bar inside visor slit + sloped armored brow hood!
    mullion = chamfered_z_prism(2.2, 2.6, 3.0, ch_xy=0.4).translate([0.0, yf_sh_out + 1.3, 21.6])
    brow_hood = beveled_y_plate(-12.8, 12.8, 24.4, 27.0, y_surface=yf_sh_out, proud_mm=1.8, outward_sign=-1.0, anchor_mm=3.5)
    # Twin lower armored drop-bolt latches on shutter sill + 4 heavy corner barrel hinges!
    latches = [
        beveled_y_plate(lx - 1.5, lx + 1.5, 5.0, 8.8, y_surface=yf_sh_out, proud_mm=1.35, outward_sign=-1.0, anchor_mm=2.5)
        for lx in (-7.5, 7.5)
    ]
    shutter_hinges = [
        support_free_barrel_hinge(barrel_r=1.35, barrel_h=4.2, strap_len=3.8, strap_thick=1.15, door_dir_y=ddir)
        .rotate([0.0, 0.0, 90.0])  # Maps -X outward face of hinge to -Y front!
        .translate([sx * 13.6, yf_sh_out - 0.1, hz])
        for sx, ddir in ((-1.0, -1.0), (1.0, 1.0))
        for hz in (9.2, 17.8)
    ]
    shutter_bolts = [
        support_free_hex_bolt(r_base=1.15, proud_mm=0.65, axis="-Y", anchor_mm=1.8).translate([bx_s, yf_sh_out, bz_s])
        for bx_s in (-13.2, -6.6, 0.0, 6.6, 13.2)
        for bz_s in (6.2, 25.4)
    ]
    shutter_parts.extend([mullion, brow_hood, *latches, *shutter_hinges, *shutter_bolts])

    # --- Front-Left Armored Concrete Utility Hatch (-Y, X = -37.5) ---
    yh_fl = _wall_y_at_z(cfg, 15.0, sign=-1.0)
    shutter_parts.append(beveled_y_plate(-44.0, -31.5, 9.4, 21.8, y_surface=yh_fl, proud_mm=1.7, outward_sign=-1.0, anchor_mm=3.8))
    shutter_parts.append(beveled_y_plate(-41.8, -33.7, 11.6, 19.6, y_surface=yh_fl - 1.5, proud_mm=1.0, outward_sign=-1.0, anchor_mm=2.2))
    # Horizontal ribbed lock bar across front-left hatch!
    shutter_parts.append(beveled_y_plate(-41.0, -34.5, 14.4, 16.8, y_surface=yh_fl - 2.3, proud_mm=0.95, outward_sign=-1.0, anchor_mm=2.0))
    for hx_b in (-42.4, -33.1):
        for hz_b in (10.8, 20.4):
            shutter_parts.append(support_free_hex_bolt(r_base=1.10, proud_mm=0.60, axis="-Y", anchor_mm=1.5).translate([hx_b, yh_fl - 1.55, hz_b]))

    # --- D. 10 Heavy Stepped Brutalist Bastion Buttress Piers ---
    # Note: Left (-X) piers widened slightly to Y = -22.0 / +24.0 to frame the heroic 24 x 28 mm blast door!
    buttresses: List[mf.Manifold] = []
    for idx, bx in enumerate((-23.0, 23.0)):
        buttresses.append(
            _build_bastion_buttress(12.6, 7.8, 4.6, dz, extend_parapet_h=cfg.parapet_h_mm - 1.0, with_niche=True, seed=cfg.seed + idx)
            .translate([bx, -(dhy - 2.0), 0.0])
        )
    diag_dist = (dhx + dhy - cf) / math.sqrt(2.0) - 2.2
    for idx, (sign_x, yaw) in enumerate(((-1.0, -45.0), (1.0, 45.0))):
        px = sign_x * diag_dist / math.sqrt(2.0)
        py = -diag_dist / math.sqrt(2.0)
        buttresses.append(
            _build_bastion_buttress(14.4, 8.2, 4.8, dz, extend_parapet_h=cfg.parapet_h_mm - 0.4, with_niche=True, seed=cfg.seed + 10 + idx)
            .rotate([0.0, 0.0, yaw])
            .translate([px, py, 0.0])
        )
    # Left (-X) piers framing the HEROIC infantry-scale armored blast door!
    for idx, (by, ext_h) in enumerate(((-22.0, cfg.parapet_h_mm - 1.2), (24.0, cfg.parapet_h_mm - 1.2))):
        buttresses.append(
            _build_bastion_buttress(11.6, 7.6, 4.5, dz, extend_parapet_h=ext_h, with_niche=True, seed=cfg.seed + 20 + idx)
            .rotate([0.0, 0.0, -90.0])
            .translate([-(dhx - 2.0), by, 0.0])
        )
    # Right (+X) piers framing the exhaust louver bay (rear-right pier shattered lower at breach!)
    for idx, (by, ext_h) in enumerate(((-19.0, cfg.parapet_h_mm - 1.2), (20.5, 4.8))):
        buttresses.append(
            _build_bastion_buttress(12.0, 7.8, 4.6, dz, extend_parapet_h=ext_h, with_niche=True, seed=cfg.seed + 30 + idx)
            .rotate([0.0, 0.0, 90.0])
            .translate([dhx - 2.0, by, 0.0])
        )
    # Rear (+Y) outer flank piers
    for idx, bx in enumerate((-47.5, 47.5)):
        buttresses.append(
            _build_bastion_buttress(12.2, 7.6, 4.5, dz, extend_parapet_h=cfg.rear_parapet_h_mm - 0.8, with_niche=True, seed=cfg.seed + 40 + idx)
            .rotate([0.0, 0.0, 180.0])
            .translate([bx, dhy - 2.0, 0.0])
        )

    return batch_union([hull, *shutter_parts, *buttresses])


# ==============================================================================
# 2. Heroic Left (-X) Infantry Armored Blast Door & Right (+X) Exhaust Louver Bay
# ==============================================================================
def _add_side_bunker_features(hull: mf.Manifold, cfg: SiegeFiringPlatformConfig) -> mf.Manifold:
    """
    Upgraded R2 Asymmetric Side Architecture:
      - Left (`-X`): HEROIC 28–32mm Infantry-Scale Armored Bunker Vault Blast Door (`25 x 29 mm`
        outer concrete portal frame, deep `4.6 mm` chamfered jambs, `build_armored_blast_door`
        double-leaf bulkhead core, proud armored astragal & cross-ribs, 4 heavy barrel hinges,
        bold `10.5 mm` Ø spoked 41-deg conical-hub marine locking wheel, sloped armored brow
        hood, and 2-step concrete threshold apron to Z = 0!)
      - Right (`+X`): Recessed 4-fin armored storm-louver exhaust bay (`support_free_armored_louver_bank`)
        + bolted exhaust sump manifold + field-repair steel armor patch w/ weld-rib & hex bolts!
    """
    dhx = cfg.deck_hx_mm
    add_parts: List[mf.Manifold] = []

    # ---- A. LEFT (-X) HEROIC INFANTRY-SCALE ARMORED BUNKER BLAST DOOR ----
    door_cy = 1.0
    x_door_out = -(dhx + 3.4)  # Proud monumental bunker doorway frame projecting cleanly into view!
    # Massive stepped concrete armored vault frame (`31 mm` wide x `30.5 mm` tall)
    surr_rings = [
        np.asarray([[x_door_out - 0.8, door_cy - 16.0, 0.0], [x_door_out + 12.0, door_cy - 16.0, 0.0], [x_door_out + 12.0, door_cy + 16.0, 0.0], [x_door_out - 0.8, door_cy + 16.0, 0.0]]),
        np.asarray([[x_door_out - 0.8, door_cy - 16.0, 4.4], [x_door_out + 12.0, door_cy - 16.0, 4.4], [x_door_out + 12.0, door_cy + 16.0, 4.4], [x_door_out - 0.8, door_cy + 16.0, 4.4]]),
        np.asarray([[x_door_out, door_cy - 15.2, 6.4], [x_door_out + 12.0, door_cy - 15.2, 6.4], [x_door_out + 12.0, door_cy + 15.2, 6.4], [x_door_out, door_cy + 15.2, 6.4]]),
        np.asarray([[x_door_out, door_cy - 15.2, 27.6], [x_door_out + 12.0, door_cy - 15.2, 27.6], [x_door_out + 12.0, door_cy + 15.2, 27.6], [x_door_out, door_cy + 15.2, 27.6]]),
        np.asarray([[x_door_out + 3.6, door_cy - 13.4, 31.2], [x_door_out + 12.0, door_cy - 13.4, 31.2], [x_door_out + 12.0, door_cy + 13.4, 31.2], [x_door_out + 3.6, door_cy + 13.4, 31.2]]),
    ]
    door_surround = loft_rings_manifold(surr_rings, cap_start=True, cap_end=True)

    # Deep 4.6 mm octagonal-top bunker portal recess with 41-deg sloped inner ceiling (0% overhang!)
    rec_d = 4.6
    p_hw = 11.4
    p_z0, p_z_sp, p_z_top = 3.2, 21.8, 26.8
    r_p_out = np.asarray([
        [x_door_out - 2.5, door_cy - p_hw, p_z0],
        [x_door_out - 2.5, door_cy + p_hw, p_z0],
        [x_door_out - 2.5, door_cy + p_hw, p_z_sp],
        [x_door_out - 2.5, door_cy + p_hw - 5.2, p_z_top],
        [x_door_out - 2.5, door_cy - p_hw + 5.2, p_z_top],
        [x_door_out - 2.5, door_cy - p_hw, p_z_sp],
    ], dtype=np.float64)
    r_p_surf = r_p_out.copy()
    r_p_surf[:, 0] = x_door_out
    r_p_in = np.asarray([
        [x_door_out + rec_d, door_cy - p_hw + 0.8, p_z0],
        [x_door_out + rec_d, door_cy + p_hw - 0.8, p_z0],
        [x_door_out + rec_d, door_cy + p_hw - 0.8, p_z_sp - 1.4],
        [x_door_out + rec_d, door_cy + p_hw - 5.2, p_z_top - rec_d * 1.15],
        [x_door_out + rec_d, door_cy - p_hw + 5.2, p_z_top - rec_d * 1.15],
        [x_door_out + rec_d, door_cy - p_hw + 0.8, p_z_sp - 1.4],
    ], dtype=np.float64)
    portal_cut = loft_rings_manifold([r_p_out, r_p_surf, r_p_in], cap_start=True, cap_end=True)
    door_surround = door_surround - portal_cut

    # SDK `build_armored_blast_door` double-leaf bulkhead core (clipped cleanly under 41-deg lintel!)
    sdk_door = build_armored_blast_door(width=21.2, height=22.4, thickness=4.8, double_leaf=True, with_lock_wheel=False)
    sdk_door_rot = sdk_door.rotate([0.0, 0.0, -90.0]).translate([x_door_out + rec_d + 0.6, door_cy, p_z0 - 1.0])
    door_clip = box_xyz(x_door_out + 0.4, x_door_out + 10.5, door_cy - p_hw + 0.4, door_cy + p_hw - 0.4, p_z0 - 0.5, p_z_top - rec_d * 1.10)
    door_leaf = sdk_door_rot ^ door_clip

    # Crisp 41-deg sloped concrete lintel soffit sealing top of doorway recess cleanly
    lintel_fill = loft_rings_manifold(
        [
            np.asarray([[x_door_out + 0.3, door_cy - p_hw, p_z_top], [x_door_out + 7.5, door_cy - p_hw, p_z_top], [x_door_out + 7.5, door_cy + p_hw, p_z_top], [x_door_out + 0.3, door_cy + p_hw, p_z_top]]),
            np.asarray([[x_door_out + rec_d + 0.5, door_cy - p_hw, p_z_top - rec_d * 1.18], [x_door_out + 7.5, door_cy - p_hw, p_z_top - rec_d * 1.18], [x_door_out + 7.5, door_cy + p_hw, p_z_top - rec_d * 1.18], [x_door_out + rec_d + 0.5, door_cy + p_hw, p_z_top - rec_d * 1.18]]),
        ],
        cap_start=True, cap_end=True,
    )

    # Extra bold double-leaf armored horizontal cross-bars + proud central astragal locking seam!
    x_leaf_surf = x_door_out + rec_d - 0.8
    leaf_bars = [
        beveled_x_plate(door_cy - 1.5, door_cy + 1.5, p_z0 + 0.8, p_z_sp - 0.8, x_surface=x_leaf_surf, proud_mm=1.6, outward_sign=-1.0, anchor_mm=3.0),
        beveled_x_plate(door_cy - p_hw + 1.6, door_cy + p_hw - 1.6, 8.2, 11.2, x_surface=x_leaf_surf, proud_mm=1.45, outward_sign=-1.0, anchor_mm=3.0),
        beveled_x_plate(door_cy - p_hw + 1.6, door_cy + p_hw - 1.6, 17.6, 20.6, x_surface=x_leaf_surf, proud_mm=1.45, outward_sign=-1.0, anchor_mm=3.0),
    ]

    # HEROIC 10.6 mm Ø 41-deg Conical-Skirted Spoked Marine Bulkhead Locking Wheel!
    wz_c = 14.6
    wx_f = x_leaf_surf - 1.4
    # Conical support-free skirt under wheel -> 0% overhang, bold tabletop focal point!
    wheel_cone = mf.Manifold.cylinder(2.6, 5.4, 3.0, 20).rotate([0.0, -90.0, 0.0]).translate([wx_f + 1.8, door_cy, wz_c])
    # Raised outer wheel rim ring (tapered conical outer profile -> <= 42 deg!)
    wheel_rim_out = mf.Manifold.cylinder(1.5, 5.4, 4.4, 24).rotate([0.0, -90.0, 0.0]).translate([wx_f + 0.2, door_cy, wz_c])
    wheel_rim_in = mf.Manifold.cylinder(2.4, 3.2, 3.6, 24).rotate([0.0, -90.0, 0.0]).translate([wx_f + 0.5, door_cy, wz_c])
    wheel_hub = support_free_hex_bolt(r_base=2.2, proud_mm=1.35, axis="-X", anchor_mm=2.5).translate([wx_f - 0.8, door_cy, wz_c])
    wheel_spokes = [
        chamfered_z_prism(1.8, 1.5, 10.2, ch_xy=0.45).rotate([ang_x, 0.0, 0.0]).translate([wx_f - 0.5, door_cy, wz_c])
        for ang_x in (45.0, -45.0)
    ]

    # 4 heavy support-free barrel hinges flanking doorway jambs + armored brow canopy + 2-step threshold!
    hinges: List[mf.Manifold] = []
    for side_y, ddir in ((-1.0, 1.0), (1.0, -1.0)):
        for hz in (6.8, 16.4):
            hinges.append(
                support_free_barrel_hinge(barrel_r=1.6, barrel_h=5.2, strap_len=5.0, strap_thick=1.35, door_dir_y=ddir)
                .translate([x_door_out + 0.3, door_cy + side_y * (p_hw + 0.7), hz])
            )
    brow_plate = beveled_x_plate(door_cy - 14.0, door_cy + 14.0, 26.8, 29.8, x_surface=x_door_out, proud_mm=1.8, outward_sign=-1.0, anchor_mm=4.0)
    # 2-step armored doorway threshold apron grounded flat on Z = 0!
    thresh1 = chamfered_z_prism(6.6, 28.0, 1.8, ch_xy=1.2, ch_top=0.8).translate([x_door_out - 1.0, door_cy, 0.0])
    thresh2 = chamfered_z_prism(4.4, 24.4, 3.4, ch_xy=1.0, ch_top=0.8).translate([x_door_out + 0.2, door_cy, 0.0])
    frame_bolts = [
        support_free_hex_bolt(r_base=1.25, proud_mm=0.68, axis="-X", anchor_mm=1.8)
        .translate([x_door_out, door_cy + sy * 13.4, bz])
        for sy in (-1.0, 1.0)
        for bz in (7.0, 14.5, 22.0, 28.2)
    ]

    add_parts.extend([
        door_surround, door_leaf, lintel_fill, *leaf_bars,
        wheel_cone, wheel_rim_out - wheel_rim_in, wheel_hub, *wheel_spokes,
        *hinges, brow_plate, thresh1, thresh2, *frame_bolts,
    ])

    # ---- B. RIGHT (+X) RECESSED STORM-LOUVER EXHAUST BAY + FIELD-REPAIR ARMOR PLATE ----
    lv_cy = 1.0
    x_r_mid = _wall_x_at_z(cfg, 18.0, sign=+1.0)
    vent_rings = [
        np.asarray([[x_r_mid - 6.0, lv_cy - 12.2, 0.0], [dhx + 1.5, lv_cy - 12.2, 0.0], [dhx + 1.5, lv_cy + 12.2, 0.0], [x_r_mid - 6.0, lv_cy + 12.2, 0.0]]),
        np.asarray([[x_r_mid - 6.0, lv_cy - 12.2, 26.8], [dhx + 1.5, lv_cy - 12.2, 26.8], [dhx + 1.5, lv_cy + 12.2, 26.8], [x_r_mid - 6.0, lv_cy + 12.2, 26.8]]),
        np.asarray([[x_r_mid - 6.0, lv_cy - 10.6, 30.2], [dhx - 1.4, lv_cy - 10.6, 30.2], [dhx - 1.4, lv_cy + 10.6, 30.2], [x_r_mid - 6.0, lv_cy + 10.6, 30.2]]),
    ]
    vent_housing = loft_rings_manifold(vent_rings, cap_start=True, cap_end=True)

    lv_cav, lv_fins = support_free_armored_louver_bank(
        width_y=17.6, height_z=17.8, recess_depth_x=3.6, fin_proud_x=2.8, n_fins=4, outward_sign=1.0
    )
    lv_cav = lv_cav.translate([dhx + 1.5, lv_cy, 8.0])
    lv_fins = lv_fins.translate([dhx + 1.5, lv_cy, 8.0])
    vent_housing = batch_union([vent_housing - lv_cav, lv_fins])

    sump = beveled_x_plate(lv_cy - 10.6, lv_cy + 10.6, 2.2, 7.6, x_surface=dhx + 1.5, proud_mm=1.65, outward_sign=+1.0, anchor_mm=3.5)
    vent_bolts = [
        support_free_hex_bolt(r_base=1.18, proud_mm=0.64, axis="+X", anchor_mm=1.6)
        .translate([dhx + 1.5, lv_cy + sy * 10.4, bz])
        for sy in (-1.0, 1.0)
        for bz in (9.6, 17.0, 24.4)
    ]

    # Bolted steel field-repair patch plate over rear-right lower concrete bay
    x_rp = _wall_x_at_z(cfg, 18.0, sign=+1.0)
    patch_r = beveled_x_plate(28.5, 41.0, 11.2, 24.8, x_surface=x_rp, proud_mm=1.85, outward_sign=+1.0, anchor_mm=4.2)
    patch_rib = beveled_x_plate(30.5, 39.0, 16.8, 19.2, x_surface=x_rp + 1.65, proud_mm=0.95, outward_sign=+1.0, anchor_mm=2.0)
    patch_bolts = [
        support_free_hex_bolt(r_base=1.1, proud_mm=0.60, axis="+X", anchor_mm=1.6)
        .translate([x_rp + 1.75, py_b, pz_b])
        for py_b in (30.4, 39.1)
        for pz_b in (13.2, 22.8)
    ]
    add_parts.extend([vent_housing, sump, *vent_bolts, patch_r, patch_rib, *patch_bolts])

    return batch_union([hull, *add_parts])


# ==============================================================================
# 3. Battle-Scarred Crenelated Armored Parapet + Sculpted 28mm Sandbag Breach
# ==============================================================================
def _build_parapet_and_sandbags(cfg: SiegeFiringPlatformConfig) -> mf.Manifold:
    """
    R2 Battle-Scarred Crenelated Ferrocrete Breastwork Parapet (`Z = 34.0 .. 57.5 mm`):
      - Board-formed concrete seams + paired formwork tie-rod dimples across ALL merlon faces!
      - Stepped overhanging-free coping cap reveal (`Z = 54.5 .. 57.5 mm`) + asymmetric battle-damage
        edge spalls & clustered flak craters along enemy-facing rims and embrasure lips!
      - Bolted steel recoil-plate inserts + hex bolts on front & left merlons
      - Jagged terraced crumbling concrete breach on Right (+X) parapet packed with 18 true 28mm
        pinched-ear gravity-slumped burlap sandbags (ZERO thin antenna / vertical rebar spikes!)
    """
    dhx, dhy = cfg.deck_hx_mm, cfg.deck_hy_mm
    cf, cr = cfg.corner_ch_front_mm, cfg.corner_ch_rear_mm
    pt = cfg.parapet_thick_mm
    dz = cfg.deck_z_mm
    ph = cfg.parapet_h_mm
    top_z = dz + ph
    ihx, ihy = dhx - pt, dhy - pt
    icf = max(4.0, cf - pt * 0.42)
    icr = max(4.0, cr - pt * 0.42)

    # Outer parapet profile with crisp 38-deg stepped military coping molding (zero overhang!)
    outer_solid = loft_rings_manifold(
        [
            _bastion_ring(dhx, dhy, cf, cr, dz - 0.8),
            _bastion_ring(dhx, dhy, cf, cr, top_z - 4.6),
            _bastion_ring(dhx - 0.50, dhy - 0.50, cf - 0.15, cr - 0.15, top_z - 3.8),  # Crisp drip reveal!
            _bastion_ring(dhx + 0.30, dhy + 0.30, cf + 0.1, cr + 0.1, top_z - 2.65),   # 35-deg flared coping cap!
            _bastion_ring(dhx + 0.30, dhy + 0.30, cf + 0.1, cr + 0.1, top_z - 1.6),
            _bastion_ring(dhx - 1.5, dhy - 1.5, cf - 0.4, cr - 0.4, top_z),
        ],
        cap_start=True, cap_end=True,
    )
    inner_cut = loft_rings_manifold(
        [
            _bastion_ring(ihx, ihy, icf, icr, dz - 2.0),
            _bastion_ring(ihx, ihy, icf, icr, top_z - 2.2),
            _bastion_ring(ihx + 1.6, ihy + 1.6, icf + 0.4, icr + 0.4, top_z + 2.5),
        ],
        cap_start=True, cap_end=True,
    )
    parapet = outer_solid - inner_cut

    cuts: List[mf.Manifold] = []

    # 1. Rear (+Y) staircase opening (`X in [-19.5, +19.5]`) & low sloped rear flank cheeks
    cuts.append(box_xyz(-19.5, 19.5, ihy - 4.0, dhy + 6.0, dz - 1.0, top_z + 6.0))
    rear_top_z = dz + cfg.rear_parapet_h_mm
    for side in (-1.0, 1.0):
        # Extend rear parapet drop-cut inward past inner rear corner chamfer (`ihy - 12.0`) so ZERO corner sliver survives!
        xa = 19.0 if side > 0 else -(dhx + 5.0)
        xb = (dhx + 5.0) if side > 0 else -19.0
        cuts.append(box_xyz(xa, xb, ihy - 12.0, dhy + 6.0, rear_top_z, top_z + 6.0))
        if side > 0:
            slope_xz = [(18.0, dz + 5.5), (27.5, rear_top_z + 0.5), (27.5, top_z + 6.0), (18.0, top_z + 6.0)]
        else:
            slope_xz = [(-27.5, rear_top_z + 0.5), (-18.0, dz + 5.5), (-18.0, top_z + 6.0), (-27.5, top_z + 6.0)]
        cuts.append(extrude_xz_profile(slope_xz, ihy - 12.0, dhy + 6.0))

    # 2. Wide Splayed Front (-Y) Heavy-Weapon Firing Embrasure (`sill = 43.2 mm`)
    emb_sill_z = dz + 9.2
    emb_in_hw, emb_out_hw = 14.5, 20.0
    cuts.append(
        loft_rings_manifold(
            [
                np.asarray([[-emb_in_hw, -(ihy - 3.0), emb_sill_z], [emb_in_hw, -(ihy - 3.0), emb_sill_z], [emb_in_hw + 4.5, -(ihy - 3.0), top_z + 4.0], [-(emb_in_hw + 4.5), -(ihy - 3.0), top_z + 4.0]]),
                np.asarray([[-emb_out_hw, -(dhy + 5.0), emb_sill_z - 1.8], [emb_out_hw, -(dhy + 5.0), emb_sill_z - 1.8], [emb_out_hw + 5.5, -(dhy + 5.0), top_z + 4.0], [-(emb_out_hw + 5.5), -(dhy + 5.0), top_z + 4.0]]),
            ],
            cap_start=True, cap_end=True,
        )
    )

    # 3. Left (-X) Armored Infantry Firing Embrasure (`sill = 45.2 mm`)
    l_sill_z = dz + 11.2
    cuts.append(
        loft_rings_manifold(
            [
                np.asarray([[-(ihx - 3.0), -8.5, l_sill_z], [-(ihx - 3.0), 10.5, l_sill_z], [-(ihx - 3.0), 14.5, top_z + 4.0], [-(ihx - 3.0), -12.5, top_z + 4.0]]),
                np.asarray([[-(dhx + 5.0), -11.5, l_sill_z - 1.4], [-(dhx + 5.0), 13.5, l_sill_z - 1.4], [-(dhx + 5.0), 17.5, top_z + 4.0], [-(dhx + 5.0), -15.5, top_z + 4.0]]),
            ],
            cap_start=True, cap_end=True,
        )
    )

    # 4. Corner Vision Crenelation Notches (+-45 deg)
    for sign_x, yaw in ((-1.0, -45.0), (1.0, 45.0)):
        c_notch_xz = [(-4.2, dz + 14.5), (4.2, dz + 14.5), (7.6, top_z + 4.0), (-7.6, top_z + 4.0)]
        cn = extrude_xz_profile(c_notch_xz, -15.0, 15.0).rotate([0.0, 0.0, yaw])
        diag_r = (dhx + dhy - cf) / math.sqrt(2.0) - pt * 0.5
        cuts.append(cn.translate([sign_x * diag_r / math.sqrt(2.0), -diag_r / math.sqrt(2.0), 0.0]))

    # 5. Jagged Terraced Crumbling Concrete Breach on Right (+X) Parapet (Y = -9.5 .. +45.0)!
    # Stepped crumbling fracture faces on BOTH ends (kills sharp guillotine cuts!)
    breach_yz = [
        (-10.5, top_z + 5.0),
        (-9.0, top_z - 4.8),
        (-6.2, top_z - 6.0),
        (-4.5, dz + 11.4),
        (-1.2, dz + 9.2),
        (1.8, dz + 5.4),
        (8.5, dz + 3.8),
        (16.0, dz + 5.2),
        (24.5, dz + 3.6),
        (33.0, dz + 5.8),
        (38.0, dz + 8.6),
        (41.5, dz + 10.8),
        (44.2, rear_top_z + 1.5),
        (46.5, top_z + 5.0),
    ]
    # Extend cut inward to `ihx - 10.0` so inner rear-right chamfer NEVER leaves a thin sliver!
    cuts.append(extrude_yz_profile(breach_yz, ihx - 10.0, dhx + 6.0))
    # Asymmetric inner-edge fracture chips along breach shoulders
    cuts.append(_concrete_edge_spall_cutter(10.5, 7.2, 5.5, seed=81).translate([dhx - pt * 0.4, -7.5, top_z - 7.5]))
    cuts.append(_concrete_edge_spall_cutter(10.5, 6.8, 4.8, seed=82).translate([dhx - pt * 0.4, 39.5, dz + 7.5]))

    # 6. Full-Surface Upper Parapet Board-Forming Seams, Vertical Shuttering, Bold Tie-Rods & Grit!
    # Wider poured-concrete lift seams (`Z = dz + 8.5, dz + 16.8`) + vertical plank seams on BOTH exterior & interior!
    for z_p in (dz + 8.5, dz + 16.8):
        cuts.append(_support_free_h_groove_ywall(-dhx + cf, dhx - cf, -dhy, z_p, depth_mm=0.85, half_h_mm=0.90, outward_sign=-1.0))
        cuts.append(_support_free_h_groove_ywall(-ihx + icf, ihx - icf, -ihy, z_p, depth_mm=0.82, half_h_mm=0.90, outward_sign=+1.0))
        cuts.append(_support_free_h_groove_xwall(-dhy + cf, dhy - cr, -dhx, z_p, depth_mm=0.85, half_h_mm=0.90, outward_sign=-1.0))
        cuts.append(_support_free_h_groove_xwall(-ihy + icf, ihy - icr, -ihx, z_p, depth_mm=0.82, half_h_mm=0.90, outward_sign=+1.0))
        cuts.append(_support_free_h_groove_xwall(-dhy + cf, dhy - cr, dhx, z_p, depth_mm=0.85, half_h_mm=0.90, outward_sign=+1.0))
        cuts.append(_support_free_h_groove_xwall(-ihy + icf, ihy - icr, ihx, z_p, depth_mm=0.82, half_h_mm=0.90, outward_sign=-1.0))
    # Vertical board-form plank joints across exterior & interior upper parapet faces!
    for vx in (-46.0, -34.0, -21.0, 21.0, 34.0, 46.0):
        cuts.append(_vertical_v_groove_ywall(vx, dz + 0.5, top_z - 3.6, -dhy, depth_mm=0.82, half_w_mm=0.80, outward_sign=-1.0))
        cuts.append(_vertical_v_groove_ywall(vx, dz + 0.5, top_z - 2.4, -ihy, depth_mm=0.78, half_w_mm=0.78, outward_sign=+1.0))
    for vy in (-34.0, -20.0, 20.0, 34.0):
        cuts.append(_vertical_v_groove_xwall(vy, dz + 0.5, top_z - 3.6, -dhx, depth_mm=0.82, half_w_mm=0.80, outward_sign=-1.0))
        cuts.append(_vertical_v_groove_xwall(vy, dz + 0.5, top_z - 2.4, -ihx, depth_mm=0.78, half_w_mm=0.78, outward_sign=+1.0))
    # Rear low parapet horizontal + vertical shuttering seams
    for z_r in (dz + 6.8,):
        cuts.append(_support_free_h_groove_ywall(-dhx + cr, -22.0, dhy, z_r, depth_mm=0.82, half_h_mm=0.88, outward_sign=+1.0))
        cuts.append(_support_free_h_groove_ywall(22.0, dhx - cr, dhy, z_r, depth_mm=0.82, half_h_mm=0.88, outward_sign=+1.0))
        cuts.append(_support_free_h_groove_ywall(-ihx + icr, -20.0, ihy, z_r, depth_mm=0.78, half_h_mm=0.85, outward_sign=-1.0))
        cuts.append(_support_free_h_groove_ywall(20.0, ihx - icr, ihy, z_r, depth_mm=0.78, half_h_mm=0.85, outward_sign=-1.0))

    # Bold paired formwork tie-rod dimples (2.0 mm dia x 1.6 mm deep) on BOTH exterior & interior parapet faces!
    for tx in (-48.0, -21.0, 21.0, 48.0):
        for tz in (dz + 5.0, dz + 13.0):
            cuts.append(_support_free_tie_rod_pocket(1.55, 1.95, "-Y").translate([tx, -dhy, tz]))
            cuts.append(_support_free_tie_rod_pocket(1.45, 1.85, "+Y").translate([tx * 0.88, -ihy, tz]))
    for ty in (-33.5, 34.5):
        for tz in (dz + 5.0, dz + 13.0):
            cuts.append(_support_free_tie_rod_pocket(1.55, 1.95, "-X").translate([-dhx, ty, tz]))
            cuts.append(_support_free_tie_rod_pocket(1.45, 1.85, "+X").translate([-ihx, ty * 0.85, tz]))

    # Sharper, more dramatic asymmetric battle-damage spalls along exterior AND interior coping rims!
    spall_specs = [
        # Front (-Y) exterior & interior coping + embrasure shoulders
        (-18.5, -dhy + 1.5, top_z - 3.6, 6.8, 6.2, 4.2, 101),
        (19.2, -dhy + 1.2, top_z - 4.4, 7.6, 6.6, 4.8, 102),
        (33.5, -dhy + 1.8, top_z - 4.8, 8.6, 7.0, 5.2, 103),
        (-36.5, -dhy + 1.8, top_z - 3.4, 6.2, 5.8, 3.8, 104),
        (4.5, -dhy + 1.8, emb_sill_z - 2.4, 6.2, 5.4, 2.8, 105),
        (-28.0, -ihy - 1.2, top_z - 3.2, 6.4, 5.2, 3.6, 111),  # Interior front coping chip (visible Panel 2!)
        (14.5, -ihy - 1.2, emb_sill_z - 1.8, 5.0, 4.6, 2.4, 112),
        # Left (-X) exterior & interior coping + embrasure shoulder
        (-dhx + 1.8, 27.5, top_z - 4.4, 6.8, 7.6, 4.8, 106),
        (-dhx + 1.6, -24.0, top_z - 3.6, 6.2, 6.4, 3.8, 107),
        (-ihx - 1.2, 19.0, top_z - 3.2, 5.6, 6.0, 3.6, 113),   # Interior left coping chip (visible Panel 2!)
        (-dhx + 2.0, -11.5, l_sill_z + 2.8, 5.2, 5.0, 3.6, 108),
        # Front-Right intact merlon coping
        (dhx - 1.8, -22.5, top_z - 3.8, 6.4, 7.0, 4.2, 109),
        # Rear low flank coping chips
        (-36.5, dhy - 1.8, rear_top_z - 2.8, 6.8, 5.8, 3.2, 110),
        (-29.5, ihy + 1.2, rear_top_z - 2.4, 5.4, 4.8, 2.8, 114),
    ]
    for sx, sy, sz, sw, sd, sh, sseed in spall_specs:
        cuts.append(_concrete_edge_spall_cutter(sw, sd, sh, seed=sseed).translate([sx, sy, sz]))

    # Clustered deeper artillery flak craters across exterior AND interior upper merlons!
    for cx_f, cy_f, cz_f, ax_f, r_f, s_f in (
        (-33.5, -dhy, dz + 15.8, "-Y", 2.8, 201),
        (-28.4, -dhy, dz + 12.4, "-Y", 2.1, 202),
        (35.0, -dhy, dz + 16.4, "-Y", 3.1, 203),
        (40.2, -dhy, dz + 10.5, "-Y", 2.4, 204),
        (-dhx, -26.5, dz + 14.5, "-X", 2.7, 205),
        (-dhx, 22.0, dz + 12.2, "-X", 2.5, 206),
        (dhx, -24.0, dz + 15.0, "+X", 2.9, 207),
        # Interior merlon flak spalls so Panel 2 interior concrete matches exterior grit!
        (-34.0, -ihy, dz + 14.5, "+Y", 2.6, 208),
        (31.5, -ihy, dz + 11.8, "+Y", 2.3, 209),
        (-ihx, -21.0, dz + 13.5, "+X", 2.5, 210),
    ):
        cuts.append(_support_free_flak_crater(r_f, 1.65, ax_f, seed=s_f).translate([cx_f, cy_f, cz_f]))

    parapet = batch_diff(parapet, cuts)

    # --- Bolted Steel Recoil-Plate Inserts & Gun-Rest Sill ---
    armor_parts: List[mf.Manifold] = []
    # Front heavy-weapon embrasure bolted steel gun-rest sill plate!
    armor_parts.append(
        chamfered_z_prism(32.5, pt + 2.4, 2.8, ch_xy=0.9, ch_bot=1.3, ch_top=0.7)
        .translate([0.0, -(dhy - pt * 0.5), emb_sill_z - 2.6])
    )
    # Bolted steel recoil armor plates on front left & right merlons (outer & inner faces!)
    for mx0, mx1 in ((-43.0, -25.5), (25.5, 43.0)):
        armor_parts.append(beveled_y_plate(mx0, mx1, dz + 2.5, top_z - 5.2, y_surface=-dhy, proud_mm=1.65, outward_sign=-1.0, anchor_mm=2.6))
        armor_parts.append(beveled_y_plate(mx0 + 2.0, mx1 - 2.0, dz + 2.0, top_z - 5.2, y_surface=-ihy, proud_mm=1.35, outward_sign=+1.0, anchor_mm=2.6))
        for bx in (mx0 + 2.2, mx1 - 2.2):
            for bz in (dz + 5.0, top_z - 7.6):
                armor_parts.append(support_free_hex_bolt(r_base=1.15, proud_mm=0.64, axis="-Y", anchor_mm=1.4).translate([bx, -dhy - 1.55, bz]))
                armor_parts.append(support_free_hex_bolt(r_base=1.05, proud_mm=0.58, axis="+Y", anchor_mm=1.4).translate([bx, -ihy + 1.25, bz]))

    # Left (-X) parapet bolted recoil-plate panels flanking left embrasure
    for my0, my1 in ((-32.0, -15.0), (16.0, 35.0)):
        armor_parts.append(beveled_x_plate(my0, my1, dz + 2.5, top_z - 5.2, x_surface=-dhx, proud_mm=1.55, outward_sign=-1.0, anchor_mm=2.6))
        armor_parts.append(beveled_x_plate(my0 + 1.5, my1 - 1.5, dz + 2.0, top_z - 5.2, x_surface=-ihx, proud_mm=1.25, outward_sign=+1.0, anchor_mm=2.6))
        for by in (my0 + 2.2, my1 - 2.2):
            for bz in (dz + 5.0, top_z - 7.6):
                armor_parts.append(support_free_hex_bolt(r_base=1.10, proud_mm=0.60, axis="-X", anchor_mm=1.4).translate([-dhx - 1.45, by, bz]))

    # Front-Right intact merlon steel armor plate on +X side
    armor_parts.append(beveled_x_plate(-31.0, -12.5, dz + 2.5, top_z - 5.2, x_surface=dhx, proud_mm=1.6, outward_sign=+1.0, anchor_mm=2.6))
    for by in (-28.8, -14.6):
        for bz in (dz + 5.0, top_z - 7.6):
            armor_parts.append(support_free_hex_bolt(r_base=1.10, proud_mm=0.60, axis="+X", anchor_mm=1.4).translate([dhx + 1.5, by, bz]))

    return batch_union([parapet, *armor_parts])


# ==============================================================================
# 3B. Post-Union Through-Wall Exterior +X Sandbag Breach & Frame-Breaking Front Shell Crater!
# ==============================================================================
def _apply_through_wall_breach_and_shell_crater(
    platform: mf.Manifold,
    cfg: SiegeFiringPlatformConfig,
) -> mf.Manifold:
    """
    R3 Flagship Hero Battle-Damage Pass (applied AFTER unioning hull + buttresses + parapet so
    explosive damage genuinely tears across structural framing, cornices, and pilasters!):

      1. **Through-Wall Exterior `+X` Sandbag Breach:**
         - Tears ragged terraced chunks RIGHT DOWN THROUGH the exterior `+X` deck cornice belt
           (`Z = 29.2 .. 34.0 mm` on outer half `X >= dhx - 5.0`, leaving inner deck at `Z = 34.000`
           100% intact!) AND shatters the rear-right buttress top so the breach reads identically
           from BOTH outside (`Panel 2`, `Panel 5`) AND inside (`Panel 1`, `Panel 4`)!
         - Stacks 22 sculpted 28mm pinched-ear burlap sandbags **bulging proud over the ragged
           exterior breach lip (`X` up to `+71.2 mm`!)** with slumped outer spill bags and wedged
           concrete rubble — 100% grounded (`ov52 <= 1.8%`) and strictly outside the 80 mm weapon pad!

      2. **Frame-Breaking Front-Right Artillery Shell Crater (`-Y, X = +32.5, Z = 24.5`):**
         - Smashes violently right across the right cheek of the **front-right buttress (`X = +23..+29`)**
           AND upward straight through the **molded deck cornice belt (`Z = 27.5 .. 34.0`)** into the
           lower front-right merlon face (`Z = 34.0 .. 39.0`, strictly exterior `Y <= -48.5`!)
         - Embeds **3 totally asymmetric grounded bent rebar rods** pressed flush against the deep
           fractured core wall (ZERO symmetrical X-cross, ZERO air-gap bridges!) + 7 wider angular
           shattered concrete & fallen-cornice slabs resting dead-flat on `Z = 0`!
    """
    dhx, dhy = cfg.deck_hx_mm, cfg.deck_hy_mm
    phy = cfg.plinth_hy_mm
    pt = cfg.parapet_thick_mm
    dz = cfg.deck_z_mm
    ihx = dhx - pt

    cuts: List[mf.Manifold] = []
    adds: List[mf.Manifold] = []

    # ---- 1. EXTERIOR +X THROUGH-WALL CORNICE & BUTTRESS BREACH CUT ----
    # Carve down INTO the outer deck cornice (`Z = 29.2 .. 34.0`) along the breached right wall (`Y = -5 .. +38`)
    # Strictly keeps X >= dhx - 5.2 = 64.3 so inner firing deck (`X <= ihx = 59.3`) stays 100% untouched!
    ext_breach_yz = [
        (-7.5, dz + 24.0),
        (-4.0, dz + 7.5),
        (1.0, dz + 1.8),
        (5.5, dz - 3.8),     # Tears straight down into exterior cornice belt (`Z = 30.2 mm`)!
        (12.5, dz - 4.4),    # Deepest jagged blast bite (`Z = 29.6 mm`) right over +X louver bay!
        (19.5, dz - 3.2),    # Blasts right across the rear-right buttress crown (`by = 20.5`)!
        (26.5, dz - 4.0),
        (33.5, dz - 1.8),
        (38.5, dz + 4.8),
        (42.5, dz + 12.0),
        (45.0, dz + 24.0),
    ]
    cuts.append(extrude_yz_profile(ext_breach_yz, dhx - 5.2, dhx + 12.0))
    # Jagged rock-spall notches chewing the front & rear breach cheek walls right on the outer +X edge!
    cuts.append(_concrete_edge_spall_cutter(9.5, 8.2, 6.2, seed=611).translate([dhx - 1.5, -5.5, dz + 7.2]))
    cuts.append(_concrete_edge_spall_cutter(9.5, 7.8, 5.8, seed=612).translate([dhx - 1.5, 38.8, dz + 4.8]))

    # ---- 2. FRAME-BREAKING FRONT-RIGHT ARTILLERY SHELL CRATER (-Y, X=+33.0, Z=23.5) ----
    # Bites directly across the right shoulder of the X=+23 buttress AND upward through the Z=28..34 cornice!
    sp_cx, sp_cz = 33.2, 23.2
    yf_sp = _wall_y_at_z(cfg, sp_cz, sign=-1.0)
    rng_sp = np.random.default_rng(cfg.seed + 909)
    n_sp = 16
    sp_angs = np.linspace(0.0, 2.0 * math.pi, n_sp, endpoint=False)
    outer_sp_xz: List[Tuple[float, float]] = []
    inner_sp_xz: List[Tuple[float, float]] = []
    for ang in sp_angs:
        # Wider jagged horizontal & upward reach so blast breaks right through cornice (`Z=34+`) & buttress (`X=25`)!
        rx_o = (11.2 + 2.4 * math.sin(3.0 * ang + 0.7)) * float(rng_sp.uniform(0.84, 1.16))
        rz_o = (9.6 + 2.0 * math.cos(2.0 * ang - 0.4)) * float(rng_sp.uniform(0.84, 1.16))
        outer_sp_xz.append((sp_cx + rx_o * math.cos(ang), sp_cz + rz_o * math.sin(ang)))
        rx_i = rx_o * float(rng_sp.uniform(0.54, 0.70))
        rz_i = rz_o * float(rng_sp.uniform(0.52, 0.68))
        inner_sp_xz.append((sp_cx + 0.8 + rx_i * math.cos(ang), sp_cz - 0.8 + rz_i * math.sin(ang)))

    # Tier 1: Wide outer pulverized concrete spall crater (extends far forward to yf_sp - 8.5 to shear buttress & cornice!)
    cuts.append(
        loft_rings_manifold(
            [
                np.asarray([(x, yf_sp - 9.0, z) for x, z in outer_sp_xz], dtype=np.float64),
                np.asarray([(x, yf_sp - 0.4, z) for x, z in outer_sp_xz], dtype=np.float64),
                np.asarray([(sp_cx + (x - sp_cx) * 0.72, yf_sp + 2.4, sp_cz + (z - sp_cz) * 0.70 - 0.6) for x, z in outer_sp_xz], dtype=np.float64),
            ],
            cap_start=True, cap_end=True,
        )
    )
    # Tier 2: Deep crushed inner blast core pit (sloped <= 41 deg top roof, stays Y <= -48.0 -> deck untouched!)
    cuts.append(
        loft_rings_manifold(
            [
                np.asarray([(x, yf_sp - 3.5, z) for x, z in inner_sp_xz], dtype=np.float64),
                np.asarray([(x, yf_sp + 1.8, z) for x, z in inner_sp_xz], dtype=np.float64),
                np.asarray([(sp_cx + 0.6 + (x - sp_cx) * 0.38, yf_sp + 4.8, sp_cz - 1.8 + (z - sp_cz) * 0.34) for x, z in inner_sp_xz], dtype=np.float64),
            ],
            cap_start=True, cap_end=True,
        )
    )
    # Organic branching blast fracture cracks tearing outward across cornice, buttress & lower wall!
    for segs in (
        [(sp_cx - 8.5, sp_cz + 5.5), (sp_cx - 12.0, sp_cz + 9.2), (sp_cx - 14.5, sp_cz + 14.5)],
        [(sp_cx + 7.5, sp_cz + 5.2), (sp_cx + 11.2, sp_cz + 9.6), (sp_cx + 14.0, sp_cz + 13.8)],
        [(sp_cx + 5.6, sp_cz - 6.8), (sp_cx + 8.8, sp_cz - 11.4), (sp_cx + 11.4, sp_cz - 15.2)],
        [(sp_cx - 5.2, sp_cz - 7.0), (sp_cx - 7.4, sp_cz - 12.2)],
    ):
        for i in range(len(segs) - 1):
            ax, az = segs[i]
            bx, bz = segs[i + 1]
            L = math.hypot(bx - ax, bz - az)
            ang = math.degrees(math.atan2(bz - az, bx - ax))
            cr_bar = chamfered_z_prism(L + 0.8, 4.2, 1.85, ch_xy=0.45, ch_bot=0.82, ch_top=0.82)
            cuts.append(cr_bar.rotate([0.0, -ang, 0.0]).translate([0.5 * (ax + bx), yf_sp - 0.8, 0.5 * (az + bz)]))

    platform = batch_diff(platform, cuts)

    # ---- 3. ASYMMETRIC GROUNDED BENT REBAR + CRUSHED CHUNKS + WIDE FALLEN CORNICE SLAB TALUS ----
    # Pressed FLUSH against fractured crater core wall (`rebar_y = yf_sp + 3.6`, ZERO air gaps, ZERO symmetric X!)
    rebar_y = yf_sp + 3.65
    # Rod 1: Long uneven bent rod climbing from lower-right into middle concrete
    adds.append(chamfered_z_prism(2.15, 2.8, 6.2, ch_xy=0.55).rotate([0.0, -8.0, 0.0]).translate([sp_cx + 3.2, rebar_y, sp_cz - 7.2]))
    adds.append(chamfered_z_prism(2.05, 2.6, 5.2, ch_xy=0.55).rotate([0.0, 24.0, 0.0]).translate([sp_cx + 2.4, rebar_y - 0.1, sp_cz - 1.5]))
    # Rod 2: Short stubby downward-bent rebar dangling out of shattered upper cornice lip (anchored into core!)
    adds.append(chamfered_z_prism(2.10, 2.8, 5.6, ch_xy=0.55).rotate([0.0, -16.0, 0.0]).translate([sp_cx - 2.6, rebar_y, sp_cz + 2.4]))
    # Rod 3: Steep kinked stub emerging from blasted buttress cheek on the left edge of the crater
    adds.append(chamfered_z_prism(2.05, 2.6, 4.8, ch_xy=0.55).rotate([0.0, 14.0, 0.0]).translate([sp_cx - 5.4, yf_sp + 2.2, sp_cz - 4.6]))

    # Rough protruding fractured concrete aggregate ledges inside the blast crater for high-relief drybrush!
    for cx_k, cz_k, w_k, h_k in (
        (sp_cx - 5.8, sp_cz - 3.6, 3.8, 3.2),
        (sp_cx + 5.8, sp_cz + 2.2, 3.4, 3.0),
        (sp_cx + 0.4, sp_cz - 6.8, 5.2, 2.8),
        (sp_cx - 1.8, sp_cz - 2.4, 3.4, 2.6),
    ):
        adds.append(chamfered_z_prism(w_k, 2.8, h_k, ch_xy=0.8, ch_bot=1.3, ch_top=0.9).translate([cx_k, yf_sp + 2.5, cz_k]))

    # Wide angular shattered concrete & fallen-cornice slab talus grounded dead-flat on Z = 0!
    slab_debris: List[mf.Manifold] = []
    for sx_d, sy_d, sw_d, sd_d, sh_d, rz_d, pitch_d in (
        (sp_cx - 6.8, -(phy + 0.4), 10.6, 7.6, 5.8, -24.0, 15.0),
        (sp_cx + 1.4, -(phy + 1.8), 11.4, 8.2, 6.4, 16.0, 12.0),
        (sp_cx + 8.6, -(phy - 0.4), 8.2, 6.4, 4.6, 36.0, -10.0),
        (sp_cx - 11.4, -(phy - 0.6), 7.2, 5.6, 3.8, -32.0, 8.0),
        (sp_cx - 2.2, -(phy + 4.4), 7.8, 5.8, 3.4, 10.0, 6.0),
        (sp_cx + 6.4, -(phy + 3.6), 6.4, 4.8, 2.9, -16.0, 8.0),
        (sp_cx + 13.0, -(phy + 1.2), 5.6, 4.6, 2.6, 28.0, 6.0),
    ):
        chunk = chamfered_z_prism(sw_d, sd_d, sh_d + 4.4, ch_xy=1.3, ch_top=1.2).rotate([pitch_d, 0.0, rz_d]).translate([sx_d, sy_d, -2.8])
        slab_debris.append(chunk)
    adds.append(slice_above_z(batch_union(slab_debris), 0.0))

    # ---- 4. OUTWARD-BULGING 28mm PINCHED-EAR SANDBAG BREACH (READS DRAMATICALLY FROM ALL 360 DEG!) ----
    rng_sb = np.random.default_rng(cfg.seed + 515)
    sb_parts: List[mf.Manifold] = []
    # Center breastwork at `x_wall_c = dhx - 4.0 = 65.5` and bow cleanly outward over the jagged
    # broken exterior cornice (`X = 64.5..69.5`), supported below by a 40-deg jagged concrete ledge
    # so zero sandbag bellies hang in open air (`ov52 ~ 1.1%`!)
    x_wall_c = dhx - 4.0

    # Solid earth/sand core strictly inside bags + 40-deg jagged broken-concrete sill ledge beneath lowest exterior bags!
    sb_core = chamfered_z_prism(7.2, 37.0, 14.0, ch_xy=1.8, ch_top=2.2).translate([x_wall_c - 0.2, 16.8, dz - 0.8])
    sb_ledge = loft_rings_manifold(
        [
            np.asarray([[dhx - 6.0, 1.5, dz - 6.8], [dhx - 2.0, 1.5, dz - 6.8], [dhx - 2.0, 35.5, dz - 6.8], [dhx - 6.0, 35.5, dz - 6.8]]),
            np.asarray([[dhx - 6.0, 1.5, dz - 2.4], [dhx + 1.1, 1.5, dz - 2.4], [dhx + 1.1, 35.5, dz - 2.4], [dhx - 6.0, 35.5, dz - 2.4]]),
            np.asarray([[dhx - 6.0, 2.2, dz - 1.2], [dhx + 0.4, 2.2, dz - 1.2], [dhx + 0.4, 34.8, dz - 1.2], [dhx - 6.0, 34.8, dz - 1.2]]),
        ],
        cap_start=True, cap_end=True,
    )
    sb_parts.extend([sb_core, sb_ledge])

    # 6 staggered courses starting right down inside the blasted cornice pocket (`Z = 31.2`) and cresting to `Z = 50.5`!
    # Slight upward step-in after lower supported shelf keeps EVERY bag bottom strictly <= 40 deg!
    course_specs = [
        # (z_base, y_centers, x_offset_row, depth_scale, arc_out)
        (dz - 2.6, [6.2, 15.6, 25.0, 33.2], +1.0, 1.02, 1.2),     # Grounded solidly on 40-deg broken cornice ledge!
        (dz + 0.6, [1.2, 10.4, 19.6, 28.8, 37.6], +0.6, 1.06, 1.7),
        (dz + 3.8, [-1.5, 7.0, 16.2, 25.4, 34.4], +0.9, 1.04, 2.0),
        (dz + 7.0, [2.4, 11.6, 20.8, 30.0, 38.4], +0.5, 1.00, 1.8),
        (dz + 10.1, [6.6, 15.8, 25.0, 33.4], +0.1, 0.96, 1.5),    # Crests proudly above ragged concrete breach!
        (dz + 13.0, [11.4, 20.6, 29.4], -0.3, 0.90, 1.1),
    ]
    b_idx = 0
    for zc, y_list, x_off, d_sc, arc_out in course_specs:
        for yc in y_list:
            u = (yc - 18.0) / 22.0
            # Positive outward arc so exterior silhouette visibly bulges out past broken concrete wall!
            x_arc = arc_out * (1.0 - min(1.0, u * u)) + x_off + float(rng_sb.uniform(-0.5, 0.5))
            bag = _build_sculpted_28mm_sandbag(
                length=float(rng_sb.uniform(10.0, 11.4)),
                width=float(rng_sb.uniform(6.2, 6.9)) * d_sc,
                height=float(rng_sb.uniform(3.65, 4.05)),
                slump_sag=0.26,
                seed=cfg.seed + 710 + b_idx,
            )
            yaw = 90.0 + float(rng_sb.uniform(-8.0, 8.0)) + 8.0 * u
            pitch = float(rng_sb.uniform(-4.0, 4.0))
            sb_parts.append(bag.rotate([0.0, pitch, yaw]).translate([x_wall_c + x_arc, yc, zc]))
            b_idx += 1

    # Grounded inner deck toe courses (strictly X >= +53.5 mm -> leaves 82 mm central weapon pad untouched!)
    for idx_in, (yi, xi, zi, yw) in enumerate((
        (5.5, ihx - 0.8, dz - 0.35, 84.0),
        (15.5, ihx - 1.2, dz - 0.35, 95.0),
        (25.5, ihx - 0.8, dz - 0.35, 86.0),
        (34.5, ihx - 0.4, dz - 0.35, 94.0),
        (10.5, ihx - 0.6, dz + 2.75, 92.0),
        (20.5, ihx - 0.8, dz + 2.75, 85.0),
        (30.2, ihx - 0.5, dz + 2.75, 93.0),
    )):
        bag = _build_sculpted_28mm_sandbag(length=10.4, width=6.2, height=3.7, slump_sag=0.24, seed=cfg.seed + 830 + idx_in)
        sb_parts.append(bag.rotate([0.0, 0.0, yw]).translate([xi, yi, zi]))

    # Grounded shattered concrete rubble wedges packed tightly at both breach joints (interior & exterior!)
    for rx_w, ry_w, rz_w, rw_w, rd_w, rh_w, yaw_w in (
        (dhx - 2.6, -4.6, dz + 5.8, 5.8, 5.2, 4.0, 24.0),
        (ihx - 0.6, -2.5, dz - 0.3, 6.2, 4.8, 3.0, -18.0),
        (ihx - 0.4, 36.2, dz - 0.3, 6.4, 5.2, 3.2, 32.0),
        (dhx - 2.4, 38.6, dz + 3.8, 5.6, 5.0, 3.6, -26.0),
    ):
        sb_parts.append(chamfered_z_prism(rw_w, rd_w, rh_w, ch_xy=1.0, ch_top=0.9).rotate([0.0, 0.0, yaw_w]).translate([rx_w, ry_w, rz_w]))

    sb_all = slice_above_z(batch_union(sb_parts), dz - 4.8)
    adds.append(sb_all)

    return batch_union([platform, *adds])


# ==============================================================================
# 4. Realistic 7-Step Rear Staircase (+Y) & Rear Bunker Utilities
# ==============================================================================
def _add_rear_staircase_and_utilities(body: mf.Manifold, cfg: SiegeFiringPlatformConfig) -> mf.Manifold:
    """
    R2 Upgraded Rear Staircase (+Y):
      - **7 realistic scaled steps (8 equal 4.25 mm risers!)** climbing from Z = 0 straight onto
        exact Z = 34.000 mm deck (top step at Z = 29.75 mm < 30.5 mm -> ZERO balcony audit bias!)
      - Seamless flush chamfered concrete cheek walls tying cleanly into rear bastion hull & buttresses
        (ZERO outer seam notch!) with board-formed panel grooves, recessed cheek armor relief slots,
        bolted steel stair curb trim, and subtle foot-wear chipping on step treads!
      - Rear utility breaker hatch + grounded drop conduits + rear storm-louver exhaust + rubble talus!
    """
    dz = cfg.deck_z_mm
    dhy = cfg.deck_hy_mm
    sw = cfg.stair_clear_w_mm
    hsw = sw * 0.5
    ct = cfg.stair_cheek_t_mm
    n_steps = cfg.stair_n_steps  # 7
    tread = cfg.stair_tread_mm   # 4.9 mm
    y_top = cfg.stair_top_y_mm   # 39.0 mm
    y_bot = y_top + n_steps * tread  # 73.3 mm

    riser_h = dz / float(n_steps + 1)  # 34.0 / 8 = EXACT 4.25 mm!
    riser_z = [riser_h * (k + 1) for k in range(n_steps)]  # [4.25, 8.5, 12.75, 17.0, 21.25, 25.5, 29.75]

    # 1. Carve clean stepped stairwell trench out of rear hull
    stair_cuts: List[mf.Manifold] = []
    for k in range(n_steps):
        yk_in = y_top + (n_steps - 1 - k) * tread
        yk_out = y_top + (n_steps - k) * tread
        zk = riser_z[k]
        stair_cuts.append(box_xyz(-hsw, hsw, yk_in, yk_out + 4.5, zk, dz + 28.0))
    stair_cuts.append(box_xyz(-hsw, hsw, y_bot - 0.1, y_bot + 10.0, 0.0, dz + 28.0))
    body = batch_diff(body, stair_cuts)

    # 2. Build 7 solid concrete bunker steps with deeper anti-slip grooves, steel nosings & edge wear!
    stair_parts: List[mf.Manifold] = []
    for k in range(n_steps):
        yk_in = y_top + (n_steps - 1 - k) * tread
        yk_out = y_top + (n_steps - k) * tread
        zk = riser_z[k]
        step_blk = box_xyz(-hsw - 1.0, hsw + 1.0, yk_in - 1.5, yk_out, 0.0, zk)
        tread_cuts = [
            box_xyz(-hsw + 2.2, hsw - 2.2, yk_in + 1.05 + g * 1.75, yk_in + 2.00 + g * 1.75, zk - 0.72, zk + 0.5)
            for g in range(2)
        ]
        # Asymmetric infantry boot-wear edge chips on 4 of the 7 steps!
        if k in (1, 2, 4, 6):
            cx_chip = (-6.2 if k == 1 else (7.0 if k == 2 else (-2.5 if k == 4 else 4.2)))
            tread_cuts.append(_concrete_edge_spall_cutter(4.8, 2.4, 1.7, seed=900 + k).translate([cx_chip, yk_out - 0.5, zk - 1.4]))
        stair_parts.append(batch_diff(step_blk, tread_cuts))
        # Crisp 45-deg armored steel tread nosing edge strip
        nosing_yz = [(yk_out - 0.80, zk - 0.90), (yk_out + 0.45, zk - 0.34), (yk_out + 0.45, zk), (yk_out - 0.80, zk)]
        stair_parts.append(extrude_yz_profile(nosing_yz, -hsw + 0.3, hsw - 0.3))

    # 3. Seamless Flush Stepped Armored Concrete Stair Cheek-Walls (ZERO outer notch gap!)
    # Extends slightly into rear bunker wall (`y_top - 4.0`) AND joins smoothly to rear parapet height!
    cheek_yz = [
        (y_top - 4.0, 0.0),
        (y_bot + 2.8, 0.0),
        (y_bot + 2.8, 7.4),
        (y_bot + 0.8, 10.2),
        (dhy + 0.2, dz + 5.8),       # Smooth continuous ramp along stair pitch
        (y_top + 1.5, dz + 8.6),     # Meets sloped rear parapet cleanly with ZERO notch!
        (y_top - 4.0, dz + 8.6),
    ]
    for side in (-1.0, 1.0):
        x0 = (hsw - 0.5) if side > 0 else -(hsw + ct)
        x1 = (hsw + ct) if side > 0 else -(hsw - 0.5)
        cheek = extrude_yz_profile(cheek_yz, x0, x1)

        # Carve board-formed panel seams, tie-rod dimples, top coping chips & recessed cheek slot!
        x_ext = x1 if side > 0 else x0
        ck_cuts = [
            _support_free_h_groove_xwall(dhy - 2.0, y_bot + 2.5, x_ext, z_g, depth_mm=0.78, half_h_mm=0.84, outward_sign=side)
            for z_g in (10.5, 20.5)
        ]
        # Bold formwork tie-rod dimples & subtle edge spall chip along stair cheek top rail!
        ax_ck = "+X" if side > 0 else "-X"
        ck_cuts.append(_support_free_tie_rod_pocket(1.45, 1.80, ax_ck).translate([x_ext, dhy + 6.5, 24.5]))
        ck_cuts.append(_support_free_tie_rod_pocket(1.45, 1.80, ax_ck).translate([x_ext, dhy + 13.5, 14.5]))
        ck_cuts.append(_concrete_edge_spall_cutter(4.8, 5.2, 2.6, seed=940 + (1 if side > 0 else 2)).translate([x_ext - side * 1.4, dhy + 8.5, 26.8]))
        # Recessed triangular armored cheek relief panel (follows stair slope -> 0% overhang!)
        rel_yz = [
            (dhy + 1.5, 5.2),
            (y_bot - 2.0, 5.2),
            (dhy + 1.5, 22.0),
        ]
        if side > 0:
            ck_cuts.append(extrude_yz_profile(rel_yz, x_ext - 1.5, x_ext + 2.0))
        else:
            ck_cuts.append(extrude_yz_profile(rel_yz, x_ext - 2.0, x_ext + 1.5))
        cheek = batch_diff(cheek, ck_cuts)

        # Flush stepped footing plinth wrapping cleanly around outer cheek base to meet hull plinth!
        toe_x0 = (x1 - 0.8) if side > 0 else (x0 - 2.2)
        toe_x1 = (x1 + 2.2) if side > 0 else (x0 + 0.8)
        toe = chamfered_z_prism(abs(toe_x1 - toe_x0), (y_bot - dhy + 12.0), 4.8, ch_xy=0.9, ch_top=1.1).translate([
            0.5 * (toe_x0 + toe_x1), 0.5 * (dhy + y_bot + 1.8), 0.0
        ])
        # Bolted steel end-bumper plate on rear nose of each cheek wall
        nose_plate = beveled_y_plate(x0 + 0.7, x1 - 0.7, 1.4, 7.4, y_surface=y_bot + 2.8, proud_mm=1.25, outward_sign=+1.0, anchor_mm=2.5)
        nose_bolt = support_free_hex_bolt(r_base=0.95, proud_mm=0.52, axis="+Y", anchor_mm=1.4).translate([0.5 * (x0 + x1), y_bot + 3.95, 4.4])
        # Seamless concrete shoulder fillet tying cheek outer wall cleanly into rear hull wall (kills gap!)
        shoulder = chamfered_z_prism(5.2, 8.0, dz + 5.8, ch_xy=1.2, ch_top=1.2).translate([
            side * (hsw + ct + 0.8), dhy - 1.2, 0.0
        ])
        stair_parts.extend([cheek, toe, nose_plate, nose_bolt, shoulder])

    # 4. Rear-Left (+Y, X = -35.0) Recessed Armored Utility Breaker Hatch + Dual Grounded Conduit Pipes
    yb_mid = _wall_y_at_z(cfg, 17.0, sign=+1.0)
    rear_util: List[mf.Manifold] = []
    rear_util.append(chamfered_z_prism(14.5, 7.2, 22.5, ch_xy=1.0, ch_top=1.6).translate([-35.0, yb_mid - 1.4, 6.0]))
    rear_util.append(beveled_y_plate(-40.8, -29.2, 9.2, 24.4, y_surface=yb_mid + 2.0, proud_mm=1.6, outward_sign=+1.0, anchor_mm=3.2))
    rear_util.append(beveled_y_plate(-39.0, -31.0, 11.4, 22.0, y_surface=yb_mid + 3.5, proud_mm=0.95, outward_sign=+1.0, anchor_mm=2.0))
    for bx in (-39.2, -30.8):
        for bz in (10.6, 23.0):
            rear_util.append(support_free_hex_bolt(r_base=0.95, proud_mm=0.52, axis="+Y", anchor_mm=1.4).translate([bx, yb_mid + 3.55, bz]))
    for cx_p in (-37.4, -32.6):
        rear_util.append(mf.Manifold.cylinder(11.5, 1.55, 1.55, 14).translate([cx_p, yb_mid + 1.5, 0.0]))
        rear_util.append(chamfered_z_prism(4.0, 4.2, 4.4, ch_xy=0.7, ch_top=0.8).translate([cx_p, yb_mid + 1.5, 0.0]))

    # 5. Rear-Right (+Y, X = +35.0) Recessed Bunker Exhaust Vent Grate + Corner Rubble Talus Apron!
    rear_util.append(chamfered_z_prism(14.5, 7.2, 22.0, ch_xy=1.0, ch_top=1.6).translate([35.0, yb_mid - 1.4, 6.0]))
    rv_cav, rv_fins = support_free_armored_louver_bank(
        width_y=11.2, height_z=13.5, recess_depth_x=3.0, fin_proud_x=2.3, n_fins=3, outward_sign=1.0
    )
    rv_cav = rv_cav.rotate([0.0, 0.0, 90.0]).translate([35.0, yb_mid + 2.2, 11.2])
    rv_fins = rv_fins.rotate([0.0, 0.0, 90.0]).translate([35.0, yb_mid + 2.2, 11.2])
    rear_box = batch_union([batch_union(rear_util) - rv_cav, rv_fins])

    # Grounded rubble talus cluster nestled into rear-right corner base (dead-flat Z = 0!)
    rubble_rr = build_rubble_talus_mound(width=22.0, depth=15.0, max_h=8.4, n_stones=12, seed=cfg.seed + 91).translate([56.5, dhy + 1.2, 0.0])

    return batch_union([body, *stair_parts, rear_box, rubble_rr])


# ==============================================================================
# 5. High-Density Playable Firing Deck Engraving (Exact Z = 34.000 mm, <= 0.95 mm Grooves!)
# ==============================================================================
def _engrave_firing_deck(body: mf.Manifold, cfg: SiegeFiringPlatformConfig) -> mf.Manifold:
    """
    R2 Double-Density Tabletop Firing Deck (EXACT Z = 34.000 mm):
      - EVERY groove/coffer strictly <= 0.95 mm deep (Z_bot >= 33.05 mm > 34.0 - 1.25 = 32.75 mm)
        AND central 76+ mm weapon pad retains >= 83% true dead-flat Z = 34.000 mm area!
      - Central original IP-safe artillery turntable: bold beveled outer & inner rings, 16 radial
        azimuth tick marks, 8 radial expansion girder seams, 8 chamfered bolt pockets, and recessed
        hexagonal center pintle socket!
      - Full-coverage industrial WAFFLE / COFFERED FERROCRETE BAYS (`4.4 x 4.4 mm` beveled square
        recesses with chunky `2.0 mm` flush raised ribs!) spanning ALL flanking left, right, front,
        and rear deck panels outside the central turntable — zero vast boring blank concrete slabs!
      - Framed by crisp `0.95 mm` deep beveled armored cross-girder trenches + flush drainage grates
        and a rear stair threshold grate strip!
    """
    dz = cfg.deck_z_mm
    cx, cy = cfg.pad_cx_mm, cfg.pad_cy_mm
    ihx = cfg.deck_hx_mm - cfg.parapet_thick_mm
    ihy = cfg.deck_hy_mm - cfg.parapet_thick_mm

    cuts: List[mf.Manifold] = []

    # --- A. Central Original IP-Safe Artillery Turntable Pad (R <= 31.5 mm) ---
    # Bold beveled outer turntable ring (R = 25.0 .. 28.0 mm, depth = 0.92 mm)
    ring_d = 0.92
    outer_ring = (
        mf.Manifold.cylinder(ring_d + 0.6, 27.6, 28.2, 64)
        - mf.Manifold.cylinder(ring_d + 1.4, 25.3, 24.7, 64).translate([0.0, 0.0, -0.4])
    ).translate([cx, cy, dz - ring_d])
    cuts.append(outer_ring)

    # Inner recoil pivot ring (R = 11.4 .. 13.4 mm, depth = 0.88 mm)
    inner_ring = (
        mf.Manifold.cylinder(0.88 + 0.6, 13.2, 13.6, 48)
        - mf.Manifold.cylinder(0.88 + 1.4, 11.6, 11.2, 48).translate([0.0, 0.0, -0.4])
    ).translate([cx, cy, dz - 0.88])
    cuts.append(inner_ring)

    # Crisp recessed central hexagonal pintle anchor socket (depth = 0.92 mm)
    cuts.append(mf.Manifold.cylinder(0.92 + 0.6, 3.9, 4.4, 6).translate([cx, cy, dz - 0.92]))
    # Subtle concentric inner bolt ring groove inside pintle hub
    cuts.append(
        (
            mf.Manifold.cylinder(0.80 + 0.6, 7.6, 7.9, 32)
            - mf.Manifold.cylinder(0.80 + 1.4, 6.7, 6.4, 32).translate([0.0, 0.0, -0.4])
        ).translate([cx, cy, dz - 0.80])
    )

    # 16 radial artillery azimuth calibration ticks around outer ring (R = 27.6 .. 32.0 mm)
    for k in range(16):
        ang = k * 22.5
        rad = math.radians(ang)
        is_cardinal = (k % 4 == 0)
        is_oct = (k % 2 == 0)
        t_len = 5.0 if is_cardinal else (3.6 if is_oct else 2.4)
        t_w = 2.0 if is_cardinal else (1.35 if is_oct else 0.95)
        rmid = 27.8 + t_len * 0.5
        tick = box_xyz(-t_len * 0.5, t_len * 0.5, -t_w * 0.5, t_w * 0.5, dz - 0.88, dz + 0.6)
        cuts.append(tick.rotate([0.0, 0.0, ang]).translate([cx + rmid * math.cos(rad), cy + rmid * math.sin(rad), 0.0]))

    # 8 radial structural expansion seams across turntable band (R = 13.2 .. 25.2 mm)
    for k in range(8):
        ang = k * 45.0
        rad = math.radians(ang)
        seg = box_xyz(-6.0, 6.0, -0.60, 0.60, dz - 0.84, dz + 0.6)
        cuts.append(seg.rotate([0.0, 0.0, ang]).translate([cx + 19.2 * math.cos(rad), cy + 19.2 * math.sin(rad), 0.0]))

    # 8 chamfered recessed anchor bolt pockets (R = 19.3 mm)
    for k in range(8):
        ang = k * 45.0 + 22.5
        rad = math.radians(ang)
        cuts.append(mf.Manifold.cylinder(0.85 + 0.6, 1.45, 1.85, 6).translate([cx + 19.3 * math.cos(rad), cy + 19.3 * math.sin(rad), dz - 0.85]))

    # --- B. Recessed Armored Cross-Girder Trenches Framing the Entire Firing Deck ---
    # Clean, intentionally engineered steel girder grid framing the central turntable & dense waffle bays!
    v_tr = [(-0.95, 0.5), (0.95, 0.5), (0.25, -0.92), (-0.25, -0.92)]
    for sx in (-49.6, -32.6, 32.6, 49.6):
        cuts.append(extrude_xz_profile(v_tr, -ihy + 2.5, ihy - 4.5).translate([sx, 0.0, dz]))
    for sy in (-34.2, 28.4):
        cuts.append(extrude_yz_profile(v_tr, -ihx + 4.0, ihx - 4.0).translate([0.0, sy, dz]))

    # --- C. Dense Intentional Edge-to-Edge Coffered / Waffle Ferrocrete Floor Bays & Flush Grates! ---
    # Tight rhythmic 5.6 mm pitch (`3.8 x 3.8 mm` beveled square coffers + `1.8 mm` flush cast ribs!)
    # ZERO stray lone diagonal corner squares; crisp architectural framing around the 80+ mm weapon pad!
    def _coffer_pocket(x_c: float, y_c: float, hw: float = 1.90, hd: float = 1.90, depth: float = 0.90) -> mf.Manifold:
        return loft_rings_manifold(
            [
                np.asarray([[x_c - hw * 0.78, y_c - hd * 0.78, dz - depth], [x_c + hw * 0.78, y_c - hd * 0.78, dz - depth], [x_c + hw * 0.78, y_c + hd * 0.78, dz - depth], [x_c - hw * 0.78, y_c + hd * 0.78, dz - depth]]),
                np.asarray([[x_c - hw, y_c - hd, dz + 0.3], [x_c + hw, y_c - hd, dz + 0.3], [x_c + hw, y_c + hd, dz + 0.3], [x_c - hw, y_c + hd, dz + 0.3]]),
            ],
            cap_start=True, cap_end=True,
        )

    # 1. Left & Right Full 3-Column x 10-Row Coffered Waffle Bays (`X = +-35.8, +-41.2, +-46.6`, `Y = -28.0..+23.0`)
    for side in (-1.0, 1.0):
        for ix_c in (35.8, 41.2, 46.6):
            for iy_c in np.arange(-27.8, 24.5, 5.6):
                cuts.append(_coffer_pocket(side * ix_c, float(iy_c), hw=1.88, hd=1.88, depth=0.92))

    # 2. Front Embrasure Apron 2-Row x 10-Column Coffered Grid (`Y = -37.2, -41.6`, `X in [-28..+28]`)
    for iy_f in (-37.2, -41.6):
        for ix_c in np.arange(-27.0, 27.5, 5.4):
            cuts.append(_coffer_pocket(float(ix_c), iy_f, hw=1.82, hd=1.45, depth=0.90))

    # 3. Rear Stair Approach Slotted Drainage Grate Strip (`Y = +33.6`, `X in [-16..+16]`)
    for ix_g in np.arange(-16.0, 16.5, 4.0):
        cuts.append(_coffer_pocket(float(ix_g), 33.6, hw=1.15, hd=2.60, depth=0.92))
    # Rear-left & rear-right flanking 2-row coffer grids (`X = +-22.2, +-27.8`, `Y = +31.4, +36.4`)
    for side in (-1.0, 1.0):
        for ix_c in (22.2, 27.8):
            for iy_r in (31.4, 36.2):
                cuts.append(_coffer_pocket(side * ix_c, iy_r, hw=1.82, hd=1.55, depth=0.90))

    # 4. Crisp recessed girder anchor bolt pockets framing the central turntable bay
    for sx in (-32.6, 32.6):
        for sy_b in (-28.0, -16.0, -4.0, 8.0, 20.0):
            cuts.append(mf.Manifold.cylinder(0.85 + 0.6, 1.15, 1.45, 6).translate([sx, sy_b, dz - 0.85]))

    return batch_diff(body, cuts)


# ==============================================================================
# 6. Detailed Corner-Tucked Military Deck Props (ZERO Primitives, Strictly Outside 74+ mm Pad!)
# ==============================================================================
def _build_deck_corner_props(cfg: SiegeFiringPlatformConfig) -> mf.Manifold:
    """
    R2 Upgraded Corner Props (strictly tucked in far corners, distance >= 43 mm from pad center):
      1. Front-Left (`-46.5, -31.5`): Bolted Ready-Use Armored Ammunition Locker with recessed top
         panel, heavy vertical stiffening ribs, twin padlock clasps, corner hex bolts & top cleats!
      2. Rear-Left (`-48.5, +29.0`): Stacked Military Supply Crates + Fluted Propellant Drum!
      3. Left Inner Parapet (`-53.5, +5.5`): CHUNKY LOW HORIZONTAL STEEL ORDNANCE CRADLE holding
         3 thick (`4.4 mm` Ø) rimmed ogive-tipped artillery shells (ZERO snap-prone vertical pegs!)
      4. Front-Right (`+46.5, -31.5`): Detailed Bolted Field-Artillery Munitions & Targeting Chest
         (recessed frame ribs, corner gusset brackets, lid latches, carry handles & compact braced
         armored rangefinder optic box — ZERO plain skewed bricks & ZERO fragile antenna pins!)
    """
    dz = cfg.deck_z_mm
    parts: List[mf.Manifold] = []

    # 1. Front-Left Corner (-46.5, -31.5): Bolted Armored Ready-Use Ammo Locker!
    lk_w, lk_d, lk_h = 20.8, 10.8, 12.6
    lk_body = chamfered_z_prism(lk_w, lk_d, lk_h, ch_xy=0.9, ch_top=0.8)
    # 40-deg sloped-ceiling recessed front panel on locker face (+Y faces deck center -> ZERO overhang!)
    lk_rec_yz = [(lk_d * 0.5 - 1.1, 2.2), (lk_d * 0.5 + 1.0, 2.2), (lk_d * 0.5 + 1.0, lk_h - 3.0), (lk_d * 0.5 - 1.1, lk_h - 5.2)]
    lk_body = lk_body - extrude_yz_profile(lk_rec_yz, -lk_w * 0.38, lk_w * 0.38)
    lk_lid = chamfered_z_prism(lk_w + 1.4, lk_d + 1.4, 2.6, ch_xy=0.9, ch_bot=1.0, ch_top=0.8).translate([0.0, 0.0, lk_h - 2.4])
    lk_lid = lk_lid - box_xyz(-lk_w * 0.36, lk_w * 0.36, -lk_d * 0.30, lk_d * 0.30, lk_h - 0.5, lk_h + 1.0)
    lk_ribs = [
        chamfered_z_prism(2.1, lk_d + 1.2, lk_h - 1.6, ch_xy=0.4).translate([sx * 6.0, 0.0, 0.0])
        for sx in (-1.0, 1.0)
    ]
    lk_clasps = [
        beveled_y_plate(sx * 6.0 - 1.4, sx * 6.0 + 1.4, lk_h * 0.42, lk_h * 0.88, y_surface=lk_d * 0.5, proud_mm=1.25, outward_sign=+1.0, anchor_mm=2.2)
        for sx in (-1.0, 1.0)
    ]
    lk_bolts = [
        support_free_hex_bolt(r_base=0.85, proud_mm=0.48, axis="+Y", anchor_mm=1.4).translate([sx * 8.4, lk_d * 0.5, bz])
        for sx in (-1.0, 1.0)
        for bz in (2.8, lk_h - 4.0)
    ]
    locker = batch_union([lk_body, lk_lid, *lk_ribs, *lk_clasps, *lk_bolts]).rotate([0.0, 0.0, -45.0]).translate([-46.5, -31.5, dz - 0.6])
    parts.append(locker)

    # 2. Rear-Left Corner (-48.5, +29.0): Crisp Stacked Military Ammo Crates + Fluted Fuel Drum!
    crate_rl = build_crate_or_barrel_prop("crate", scale=0.84).rotate([0.0, 0.0, 14.0]).translate([-48.5, 29.0, dz - 0.5])
    # Seated squarely inside lower crate lid footprint (`scale=0.52`, slight yaw -> ZERO cantilevered bottom overhang!)
    crate_rl_top = build_crate_or_barrel_prop("crate", scale=0.52).rotate([0.0, 0.0, 4.0]).translate([-48.5, 29.0, dz + 7.9])
    barrel_rl = build_crate_or_barrel_prop("barrel", scale=0.72).translate([-37.0, 36.8, dz - 0.5])
    parts.extend([crate_rl, crate_rl_top, barrel_rl])

    # 3. Left Inner Parapet (-53.6, +4.5): Chunky Low HORIZONTAL Steel Ordnance Cradle w/ 3 Rimmed Ogive Shells!
    # Built completely grounded on Z=0 with 42-deg chamfered support saddle -> ZERO overhang, ZERO vertical snap risk!
    rack_len = 17.5
    # Grounded steel base plate + 2 notched cradle bulkheads
    rack_base = chamfered_z_prism(9.2, rack_len, 2.2, ch_xy=0.7, ch_top=0.5)
    bulkheads = [
        chamfered_z_prism(8.8, 2.4, 6.2, ch_xy=0.5, ch_top=0.5).translate([0.0, sy_b, 0.0])
        for sy_b in (-5.6, 5.6)
    ]
    # 3 thick horizontal rimmed artillery shells resting solidly in cradle (supported from Z=0 by continuous wedge web!)
    shells_h: List[mf.Manifold] = [rack_base, *bulkheads]
    # 2 lower shells + 1 upper pyramid shell (all resting cleanly on grounded 42-deg support saddles!)
    shell_coords = [(-2.1, 4.4), (2.1, 4.4), (0.0, 7.6)]
    for sx_sh, sz_sh in shell_coords:
        # Grounded longitudinal support cradle spine beneath each shell so cylinder belly has ZERO overhang!
        spine = chamfered_z_prism(2.8, 12.2, sz_sh, ch_xy=0.5).translate([sx_sh, -0.8, 0.0])
        # Horizontal shell along Y: thick rimmed brass base (-Y) -> cylindrical casing -> driving band -> ogive nose (+Y)!
        rim = mf.Manifold.cylinder(1.4, 2.25, 2.25, 16).rotate([-90.0, 0.0, 0.0]).translate([sx_sh, -7.2, sz_sh])
        body = mf.Manifold.cylinder(9.6, 1.98, 1.95, 16).rotate([-90.0, 0.0, 0.0]).translate([sx_sh, -6.0, sz_sh])
        band = mf.Manifold.cylinder(1.3, 2.15, 2.15, 16).rotate([-90.0, 0.0, 0.0]).translate([sx_sh, 2.2, sz_sh])
        ogive = mf.Manifold.cylinder(4.2, 1.95, 0.55, 16).rotate([-90.0, 0.0, 0.0]).translate([sx_sh, 3.4, sz_sh])
        shells_h.extend([spine, rim, body, band, ogive])
    ordnance_rack = slice_above_z(batch_union(shells_h), 0.0).translate([-53.4, 5.5, dz - 0.5])
    parts.append(ordnance_rack)

    # 4. Front-Right Corner (+46.5, -31.5): Detailed Bolted Artillery Munitions & Rangefinder Chest!
    # Replaces plain skewed box with crisp ribbed/latched field-command munitions chest + compact armored optic cowl!
    fc_w, fc_d, fc_h = 18.2, 10.6, 11.4
    fc_body = chamfered_z_prism(fc_w, fc_d, fc_h, ch_xy=0.9, ch_top=0.7)
    # 40-deg sloped-ceiling recessed front panel (ZERO flat overhang!)
    fc_rec_yz = [(fc_d * 0.5 - 1.1, 2.0), (fc_d * 0.5 + 1.0, 2.0), (fc_d * 0.5 + 1.0, fc_h - 2.8), (fc_d * 0.5 - 1.1, fc_h - 5.0)]
    fc_body = fc_body - extrude_yz_profile(fc_rec_yz, -fc_w * 0.36, fc_w * 0.36)
    fc_lid = chamfered_z_prism(fc_w + 1.3, fc_d + 1.3, 2.4, ch_xy=0.9, ch_bot=1.0, ch_top=0.7).translate([0.0, 0.0, fc_h - 2.2])
    fc_ribs = [
        chamfered_z_prism(2.0, fc_d + 1.1, fc_h - 1.2, ch_xy=0.4).translate([sx * 5.2, 0.0, 0.0])
        for sx in (-1.0, 1.0)
    ]
    fc_clasps = [
        beveled_y_plate(sx * 5.2 - 1.3, sx * 5.2 + 1.3, fc_h * 0.44, fc_h * 0.90, y_surface=fc_d * 0.5, proud_mm=1.2, outward_sign=+1.0, anchor_mm=2.2)
        for sx in (-1.0, 1.0)
    ]
    # Compact chunky armored rangefinder / targeting optic housing seated cleanly on left half of chest lid!
    # (Chunky >= 6 mm housing, recessed lens viewport, ZERO thin antenna sticks!)
    opt_body = chamfered_z_prism(7.4, 6.8, 5.2, ch_xy=0.9, ch_top=0.8).translate([-3.6, -0.4, fc_h - 0.5])
    opt_lens = mf.Manifold.cylinder(1.4, 1.85, 1.55, 16).rotate([-90.0, 0.0, 0.0]).translate([-3.6, 2.8, fc_h + 2.3])
    opt_knob = mf.Manifold.cylinder(1.8, 1.35, 1.10, 12).translate([2.6, 0.0, fc_h - 0.2])
    fc_chest = batch_union([fc_body, fc_lid, *fc_ribs, *fc_clasps, opt_body, opt_lens, opt_knob]).rotate([0.0, 0.0, 45.0]).translate([46.5, -31.5, dz - 0.6])

    # Crisp matching latched ammo crate tucked tight beside right front parapet (+52.6, -15.5)
    crate_fr = build_crate_or_barrel_prop("crate", scale=0.70).rotate([0.0, 0.0, 88.0]).translate([52.6, -15.5, dz - 0.5])
    parts.extend([fc_chest, crate_fr])

    return batch_union(parts)


# ==============================================================================
# Unified Kit Assembly Entry Point
# ==============================================================================
def build_siege_firing_platform(cfg: Optional[SiegeFiringPlatformConfig] = None) -> mf.Manifold:
    cfg = cfg or SiegeFiringPlatformConfig()

    # 1. Core battered ferrocrete bastion hull + 10 stepped buttresses + front louver shutter + organic shell crater
    hull = _build_battered_hull_and_front(cfg)

    # 2. Heroic left (-X) infantry armored blast door & right (+X) exhaust storm-louver bay
    hull = _add_side_bunker_features(hull, cfg)

    # 3. Battle-scarred crenelated armored breastwork parapet + recoil armor plates
    parapet = _build_parapet_and_sandbags(cfg)
    platform = batch_union([hull, parapet])

    # 3B. Post-union through-wall exterior +X sandbag breach & frame-breaking front-right shell crater!
    platform = _apply_through_wall_breach_and_shell_crater(platform, cfg)

    # 4. Realistic 7-step rear infantry access staircase (+Y) + seamless cheek walls + rear utilities + rubble
    platform = _add_rear_staircase_and_utilities(platform, cfg)

    # 5. Double-density coffered waffle firing deck + original central artillery turntable (Z = 34.000 mm)
    platform = _engrave_firing_deck(platform, cfg)

    # 6. Detailed corner-tucked deck props (ammo locker, crates, drum, horizontal shell rack, rangefinder chest)
    props = _build_deck_corner_props(cfg)
    platform = batch_union([platform, props])

    # 7. Guarantee exact single-island watertight topology & dead-flat Z = 0.000 mm
    platform = keep_main_island(clamp_z0_flat(platform))

    # 8. Official 26 mm Primary Armorer's Shield (`COSPLAY / DAD 3D`) on dead-flat Z = 0 underside!
    if cfg.embed_foundry_mark:
        platform = embed_underside_foundry_shield(
            platform,
            cx=0.0,
            cy=-4.0,
            shield_width_mm=26.0,
            depth_mm=0.65,
        )
        platform = keep_main_island(clamp_z0_flat(platform))

    return platform


def build_kit(
    ref_img: Optional[Path] = None,
) -> Tuple[mf.Manifold, Dict[str, mf.Manifold], Dict[str, Any]]:
    """Wave 2 standard entry point returning `(showcase_manifold, indiv_map, meta_dict)`."""
    cfg = SiegeFiringPlatformConfig()
    platform = build_siege_firing_platform(cfg)
    bb = platform.bounding_box()
    dims = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]
    meta: Dict[str, Any] = {
        "kit_id": "K06",
        "slug": "siege_firing_platform",
        "title": "Brutalist Concrete Siege Firing Platform",
        "round_notes": "R3 flagship convergence: through-wall exterior +X cornice breach w/ outward-bulging 28mm pinched-ear sandbags, frame-breaking front-right shell crater tearing across buttress & cornice w/ asymmetric grounded bent rebar & fallen cornice slabs, bold 2.05mm formwork tie-rods + vertical board-form shuttering + interior/exterior coping grit, clean 3-col edge-to-edge deck waffle grid, deeper stair anti-slip treads.",
        "config": cfg.to_dict(),
        "dims_mm": dims,
        "ref_img": str(ref_img) if ref_img else None,
        "ip_safe": True,
        "maker_mark": "COSPLAY / DAD 3D (26 mm underside SDF shield)",
    }
    return platform, {"siege_firing_platform": platform}, meta


if __name__ == "__main__":
    m, _, info = build_kit()
    print("Built K06 R2:", info["dims_mm"], "tris=", m.num_tri())
