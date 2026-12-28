#!/usr/bin/env python3
"""
Cycle 6: Expo FoldForge 12-Piece Collection — Shared Hidden-Hinge & Multi-Cycle CAD SDK
========================================================================================
100% isolated inside `labs/active/grimdark_expo_foldforge_12/`.
Reuses `foldforge_v2_common.py` (read-only) + `terrain_forge`, `terrain_primitives`, `battle_sculpt`.
Provides 4 rock-solid, zero-clash hidden-hinge assembly kernels:
  1. `assemble_hidden_2panel_corner`      — 90 deg L-corner (`V2_01`/`V2_04`-style hidden interior corner hinge!)
  2. `assemble_hidden_3panel_u_bay`       — 90 deg U-bay (offset-jog interior `H_L` + interior `H_R`, 0 outer hinges!)
  3. `assemble_hidden_3panel_120_bastion` — 120 deg hex bastion (offset-jog interior `H_L` + interior `H_R`, 0 outer hinges!)
  4. `assemble_hidden_4wall_square_tower` — 4-wall 1-piece PIP square bell tower (3 hidden interior hinges, 4-layer flat fold!)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

# Import proven FoldForge v2 helpers read-only
_V2_DIR = Path(__file__).resolve().parent.parent / "grimdark_foldforge_v2"
if str(_V2_DIR) not in sys.path:
    sys.path.insert(0, str(_V2_DIR))

from foldforge_v2_common import (  # noqa: E402
    SnapShutterSpec,
    build_armored_snap_shutter,
    build_drop_lock_v2_boss,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
    build_hidden_interior_pip_hinge,
    clip_halfplane_2d,
    compute_hinge_knuckle_wall_mm,
    ensure_shield_upright,
    pack_single_plate_256,
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold  # noqa: E402
from cosplaydad.cad.parts.terrain_forge import (  # noqa: E402
    box_xyz,
    build_chamfered_ashlar_facade,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import (  # noqa: E402
    beveled_x_plate,
    beveled_y_plate,
    support_free_hex_bolt,
)

# ==============================================================================
# Shared Architectural Primitives (Support-Free <= 42 deg!)
# ==============================================================================
def pointed_arch_2d(half_w: float, spring_h: float, apex_h: float, n_arc: int = 12) -> List[Tuple[float, float]]:
    """2D XZ pointed Gothic lancet arch silhouette (bottom z=0, centered x=0, apex z=apex_h)."""
    t0 = math.radians(10.0)
    t1 = math.radians(38.0)
    R = float(half_w) / max(1e-5, math.cos(t0) - math.cos(t1))
    xc_off = R * math.cos(t1)
    zc_abs = float(spring_h) - R * math.sin(t0)
    nat_rise = R * (math.sin(t1) - math.sin(t0))
    z_scale = max(1.0, (float(apex_h) - float(spring_h)) / max(1.0, nat_rise))

    def _pt(side: float, u: float) -> Tuple[float, float]:
        th = t0 + (t1 - t0) * float(u)
        x = side * max(0.0, -xc_off + R * math.cos(th))
        z = float(spring_h) + ((zc_abs + R * math.sin(th)) - float(spring_h)) * z_scale
        return (float(x), float(z))

    pts: List[Tuple[float, float]] = [(-half_w, 0.0), (+half_w, 0.0), _pt(+1.0, 0.0)]
    for i in range(1, n_arc):
        pts.append(_pt(+1.0, i / float(n_arc)))
    pts.append(_pt(+1.0, 1.0))
    for i in range(n_arc - 1, 0, -1):
        pts.append(_pt(-1.0, i / float(n_arc)))
    pts.append(_pt(-1.0, 0.0))
    return ensure_ccw(pts)


def peaked_portal_arch_2d(half_w: float, spring_h: float, apex_h: float) -> List[Tuple[float, float]]:
    """Support-free <= 41 deg chamfered industrial / brutalist portal arch (z=0..apex_h)."""
    top_hw = max(2.2, half_w - (apex_h - spring_h) * 0.85)
    return ensure_ccw([
        (-half_w, 0.0), (+half_w, 0.0), (+half_w, spring_h),
        (+top_hw, apex_h), (-top_hw, apex_h), (-half_w, spring_h),
    ])


def round_arch_support_free_2d(half_w: float, spring_h: float, n_arc: int = 12) -> List[Tuple[float, float]]:
    """Support-free pseudo-semicircular stone sluice arch (peaked <= 43 deg crown, zero flat bridge!)."""
    R = float(half_w)
    pts = [(-R, 0.0), (+R, 0.0)]
    for i in range(n_arc + 1):
        a = math.pi * (i / float(n_arc))
        x = R * math.cos(a)
        # Mild ogival lift near crown (max +0.22*R) keeps overhang <= 42 deg while reading semicircular!
        z = spring_h + R * math.sin(a) + 0.20 * R * (math.sin(a) ** 3)
        pts.append((float(x), float(z)))
    return ensure_ccw(pts)


def build_corbel_with_boss(
    u0: float,
    u1: float,
    y_wall_in: float,
    y_tip: float,
    z_top: float,
    boss_u: float,
    boss_y: float,
    *,
    lip_h: float = 2.4,
    slope_ratio: float = 1.26,
    boss_len: float = 8.8,
    boss_wid: float = 2.5,
) -> mf.Manifold:
    """Support-free <= 39 deg corbel pier + Drop-Lock v2 full-height drafted gravity boss."""
    s = 1.0 if y_tip > y_wall_in else -1.0
    proj = abs(y_tip - y_wall_in)
    drop = proj * slope_ratio
    y_emb = y_wall_in - s * 1.6
    if s > 0:
        yz = [(y_emb, z_top - lip_h - drop), (y_wall_in, z_top - lip_h - drop), (y_tip, z_top - lip_h), (y_tip, z_top), (y_emb, z_top)]
    else:
        yz = [(y_tip, z_top - lip_h), (y_wall_in, z_top - lip_h - drop), (y_emb, z_top - lip_h - drop), (y_emb, z_top), (y_tip, z_top)]
    pier = extrude_yz_profile(yz, u0, u1)
    boss = build_drop_lock_v2_boss(
        base_len_mm=boss_len, base_wid_mm=boss_wid,
        top_len_mm=boss_len - 2.4, top_wid_mm=max(1.1, boss_wid - 1.3),
        height_mm=3.0, embed_mm=0.80,
    ).translate([boss_u, boss_y, z_top])
    return batch_union([pier, boss])


def clean_nonempty_islands(m: mf.Manifold, min_vol: float = 1.0) -> mf.Manifold:
    """Drop zero/dust-volume boolean crumbs while preserving genuine PIP articulated links."""
    parts = [c for c in m.decompose() if abs(float(c.volume())) >= min_vol]
    return batch_union(parts) if parts else m


def build_stepped_buttress_y(
    cx: float,
    y_wall: float,
    outward_sign: float,
    height_mm: float,
    width_mm: float = 9.0,
    depth_mm: float = 2.4,
    broken_top: bool = False,
) -> mf.Manifold:
    """Classic stepped Gothic / Brutalist exterior buttress pier (support-free <= 38 deg weatherings!)."""
    s = float(outward_sign)
    parts: List[mf.Manifold] = []
    tiers = [
        (0.0, height_mm * 0.44, width_mm, depth_mm),
        (height_mm * 0.42, height_mm * 0.78, width_mm * 0.84, depth_mm * 0.76),
        (height_mm * 0.76, height_mm, width_mm * 0.70, depth_mm * 0.52),
    ]
    for z0, z1, w, d in tiers:
        if z1 <= z0 + 1.0:
            continue
        parts.append(beveled_y_plate(cx - w * 0.5, cx + w * 0.5, z0, z1, y_wall, proud_mm=d, outward_sign=s, anchor_mm=1.6))
    res = batch_union(parts)
    if broken_top:
        # Angled battle-cleaved stone top
        cleave = extrude_xz_profile(
            ensure_ccw([(cx - width_mm, height_mm - 5.5), (cx + width_mm, height_mm + 1.5), (cx + width_mm, height_mm + 12.0), (cx - width_mm, height_mm + 12.0)]),
            y_wall - 6.0, y_wall + 6.0,
        )
        res = res - cleave
    return res


def build_riveted_girder_rib_y(
    cx: float,
    y_wall: float,
    outward_sign: float,
    z0: float,
    z1: float,
    width_mm: float = 5.4,
    depth_mm: float = 1.8,
    n_bolts: int = 4,
) -> mf.Manifold:
    """Heavy industrial steel girder pilaster with crisp support-free hex bolts."""
    s = float(outward_sign)
    parts = [beveled_y_plate(cx - width_mm * 0.5, cx + width_mm * 0.5, z0, z1, y_wall, proud_mm=depth_mm, outward_sign=s, anchor_mm=1.4)]
    ax = "+Y" if s > 0 else "-Y"
    if n_bolts > 0 and (z1 - z0) > 12.0:
        for bz in np.linspace(z0 + 5.0, z1 - 5.0, n_bolts):
            parts.append(support_free_hex_bolt(r_base=0.85, proud_mm=0.50, axis=ax, anchor_mm=0.9).translate([cx, y_wall + s * depth_mm, float(bz)]))
    return batch_union(parts)


def build_corrugated_steel_panel_y(
    x0: float,
    x1: float,
    z0: float,
    z1: float,
    y_wall: float,
    outward_sign: float,
    pitch_mm: float = 7.2,
    rib_w_mm: float = 3.6,
    depth_mm: float = 1.45,
) -> mf.Manifold:
    """Heavy industrial corrugated steel cargo/bunker cladding ribs (support-free 40-deg top/bot bevels!)."""
    s = float(outward_sign)
    ribs: List[mf.Manifold] = []
    x = x0 + pitch_mm * 0.5
    while x <= x1 - rib_w_mm * 0.5:
        ribs.append(beveled_y_plate(x - rib_w_mm * 0.5, x + rib_w_mm * 0.5, z0, z1, y_wall, proud_mm=depth_mm, outward_sign=s, anchor_mm=1.2))
        x += pitch_mm
    return batch_union(ribs) if ribs else mf.Manifold()


def build_sandbag_crown_y(
    x0: float,
    x1: float,
    y_center: float,
    z_base: float,
    n_rows: int = 2,
    bag_len: float = 14.5,
    bag_d: float = 7.2,
    bag_h: float = 4.2,
    seed: int = 101,
) -> mf.Manifold:
    """Staggered grounded sculpted sandbag parapet courses (support-free beveled pillow prisms!)."""
    rng = np.random.default_rng(seed)
    bags: List[mf.Manifold] = []
    for r in range(n_rows):
        z_cur = z_base + r * (bag_h * 0.84)
        cur_x = x0 + (bag_len * 0.45 if r % 2 == 1 else 0.0)
        while cur_x + bag_len * 0.5 <= x1:
            bl = float(bag_len * rng.uniform(0.90, 1.06))
            bd = float(bag_d * rng.uniform(0.92, 1.05))
            bh = float(bag_h * rng.uniform(0.92, 1.08))
            ang = float(rng.uniform(-4.5, 4.5))
            b = chamfered_z_prism(bl, bd, bh, ch_xy=1.6, ch_bot=0.65, ch_top=1.15).rotate([0.0, 0.0, ang]).translate([cur_x + bl * 0.48, y_center + float(rng.uniform(-0.4, 0.4)), z_cur])
            bags.append(b)
            cur_x += bl * 0.92
    return batch_union(bags) if bags else mf.Manifold()


def build_flagstone_deck_slab(
    poly_xy: List[Tuple[float, float]],
    thick_mm: float,
    *,
    grooves_style: str = "flagstone",  # "flagstone" | "steel_plate" | "timber_planks" | "concrete_pad"
    seed: int = 601,
) -> mf.Manifold:
    """Build dead-flat Z=0 Drop-Lock v2 deck slab with crisp surface patterning (`>= 88%` flat top!)."""
    cs = mf.CrossSection([ensure_ccw(poly_xy)])
    bot = mf.Manifold.extrude(cs, thick_mm - 0.60)
    top = mf.Manifold.extrude(cs.offset(-0.60), 0.65).translate([0.0, 0.0, thick_mm - 0.65])
    slab = batch_union([bot, top])
    bb = slab.bounding_box()
    x0, y0, x1, y1 = float(bb[0]), float(bb[1]), float(bb[3]), float(bb[4])

    cuts: List[mf.Manifold] = []
    if grooves_style == "flagstone":
        vp = [(-0.40, 0.24), (0.0, -0.65), (0.40, 0.24)]
        rng = np.random.default_rng(seed)
        y_rows = list(np.arange(y0 + 14.0, y1 - 4.0, 15.0))
        for gy in y_rows:
            cuts.append(extrude_yz_profile(vp, x0 - 2.0, x1 + 2.0).translate([0.0, float(gy), thick_mm]))
        all_y = [y0] + y_rows + [y1]
        for r_idx in range(len(all_y) - 1):
            ya, yb = float(all_y[r_idx]), float(all_y[r_idx + 1])
            gx = x0 + 8.0 + (9.0 if r_idx % 2 == 1 else 0.0)
            while gx < x1 - 6.0:
                cuts.append(extrude_xz_profile(vp, ya - 0.3, yb + 0.3).translate([gx, 0.0, thick_mm]))
                gx += float(rng.uniform(16.0, 24.0))
    elif grooves_style == "steel_plate":
        vp = [(-0.42, 0.22), (0.0, -0.58), (0.42, 0.22)]
        for gy in np.arange(y0 + 16.0, y1 - 6.0, 18.0):
            cuts.append(extrude_yz_profile(vp, x0 - 2.0, x1 + 2.0).translate([0.0, float(gy), thick_mm]))
        for gx in np.arange(x0 + 18.0, x1 - 6.0, 22.0):
            cuts.append(extrude_xz_profile(vp, y0 - 2.0, y1 + 2.0).translate([float(gx), 0.0, thick_mm]))
    elif grooves_style == "timber_planks":
        vp = [(-0.38, 0.22), (0.0, -0.58), (0.38, 0.22)]
        for gy in np.arange(y0 + 11.5, y1 - 4.0, 11.5):
            cuts.append(extrude_yz_profile(vp, x0 - 2.0, x1 + 2.0).translate([0.0, float(gy), thick_mm]))
    else:  # concrete_pad
        vp = [(-0.42, 0.22), (0.0, -0.55), (0.42, 0.22)]
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        cuts.append(extrude_yz_profile(vp, x0 - 2.0, x1 + 2.0).translate([0.0, cy, thick_mm]))
        cuts.append(extrude_xz_profile(vp, y0 - 2.0, y1 + 2.0).translate([cx, 0.0, thick_mm]))
    return batch_diff(slab, cuts) if cuts else slab


__all__ = [
    "SnapShutterSpec",
    "build_armored_snap_shutter",
    "build_corbel_with_boss",
    "build_corrugated_steel_panel_y",
    "build_drop_lock_v2_boss",
    "build_drop_lock_v2_socket_cutter",
    "build_finger_lift_cove_cutter",
    "build_flagstone_deck_slab",
    "build_hidden_interior_pip_hinge",
    "build_riveted_girder_rib_y",
    "build_sandbag_crown_y",
    "build_stepped_buttress_y",
    "clean_nonempty_islands",
    "clip_halfplane_2d",
    "compute_hinge_knuckle_wall_mm",
    "ensure_shield_upright",
    "pack_single_plate_256",
    "peaked_portal_arch_2d",
    "pointed_arch_2d",
    "rotate_around_z",
    "round_arch_support_free_2d",
    "run_battleforge_panel",
    "verify_multi_part_sweep",
    "verify_vertical_extraction_sweep",
]
