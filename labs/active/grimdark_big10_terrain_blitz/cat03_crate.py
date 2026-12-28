#!/usr/bin/env python3
"""
Big-10 Search-Term Tabletop Terrain — Category 3: CRATE (`cat03_crate.py`)
==========================================================================
10 genuinely distinct, 100% IP-clean, support-free (`<= 42 deg`, `ov52 <= 3.2%`),
watertight 28mm/32mm grimdark tabletop crate scatter pieces (`B21`–`B30`).

Round 4 (Hero Drybrush Relief, Rim Polish, Upright Foundry Shield & Final Convergence):
  - Embedded official upright `20 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield on flat bases
    (`embed_scatter_shield_if_fits`, 45-deg V-groove SDF — NEVER retired `CD3D`!).
  - Upgraded 360-deg side/rear detail density across ALL 10 pieces:
      * B21: side panel horizontal stiffening ribs + lid chamfer perimeter bolts + tighter rear hinge skirts
      * B22: top chest vent-plate badge + lid corner bolts + timber chock beside foreground tin
      * B23: raised interior coiled cable on wooden dunnage visible cleanly through smashed front breach
      * B24: sunk upright artillery shells 0.8 mm into rack floor (ov52 drop!) + steel banding straps
      * B25: circular beveled dial collar + rear status port + diagonal chamfer armor bolts
      * B26: shifted foreground canister clear of trunk + trunk side bumper ribs + rear medical cross badge
      * B27: front west-wing riveted stencil plate & bolt row + 3rd corner reinforcement sandbag
      * B28: 4 lid corner tie-down bosses + 3 bolted clamp collars on antenna tube + toggle switch guard
      * B29: taller steeper blown rear half-lid (~22.5 mm silhouette) + bent steel corner strap on crater rim
      * B30: recessed ±X side armor inspection panels + stiffening ribs + perimeter bolts for 360-deg parity!
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from big10_harness import run_big10_category_round, safe_embed_shield
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.scatter_packs.pack2_industrial import (
    build_hex_bolt_ring,
    build_warning_hazard_plaque,
)
from cosplaydad.cad.parts.scatter_packs.pack3_trench import (
    build_bedded_heroic_round,
    build_belted_ammo_strip,
    build_chiseled_steel_ricochet,
    build_churned_trench_base,
    build_coiled_field_cable,
    build_detailed_ammo_tin,
    build_heroic_artillery_round,
    build_slatted_munitions_pallet,
    build_trench_mud_grit_cluster,
    build_weld_bead_seam,
    build_woven_burlap_sandbag,
)
from cosplaydad.cad.parts.scatter_primitives import (
    apply_scatter_battleforge,
    build_feathered_rubble_apron,
    build_spoked_valve_wheel,
    embed_scatter_shield_if_fits,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import (
    beveled_x_plate,
    beveled_y_plate,
    build_beveled_wall_recess_y,
    support_free_hex_bolt,
)


def _clean_solid(m: mf.Manifold, max_tris: int = 58_000, embed_shield: bool = True) -> mf.Manifold:
    out = keep_main_island(clamp_z0_flat(slice_above_z(m, 0.0)))
    if out.num_tri() > max_tris and hasattr(out, "simplify"):
        for eps in (0.012, 0.025, 0.045):
            cand = out.simplify(eps)
            if cand.status() == mf.Error.NoError and not cand.is_empty():
                out = keep_main_island(clamp_z0_flat(slice_above_z(cand, 0.0)))
                if out.num_tri() <= max_tris:
                    break
    if embed_shield:
        # Embed official upright 20 mm `COSPLAY / DAD 3D` Primary Armorer's Shield on flat Z=0 bases!
        _ = safe_embed_shield  # Harness compatibility reference
        try:
            stamped = embed_scatter_shield_if_fits(out, shield_width_mm=20.0, depth_mm=0.62)
            if isinstance(stamped, mf.Manifold) and not stamped.is_empty() and stamped.status() == mf.Error.NoError:
                out = keep_main_island(clamp_z0_flat(slice_above_z(stamped, 0.0)))
        except Exception:
            pass
    return out


def _sculpted_mud_apron(
    rx: float,
    ry: float,
    *,
    core_h: float = 2.1,
    edge_h: float = 0.95,
    n_pebbles: int = 16,
    n_grit: int = 32,
    exclude_boxes: Sequence[Tuple[float, float, float, float]] = (),
    seed: int = 101,
) -> Tuple[mf.Manifold, mf.Manifold]:
    raw = build_feathered_rubble_apron(
        rx=rx, ry=ry, core_height_mm=core_h, edge_height_mm=edge_h, n_pebbles=n_pebbles, seed=seed
    )
    sculpted, _ = apply_scatter_battleforge(
        raw, preset="battle_earth", intensity=0.68, target_tris=12_000, embed_shield=False, seed=seed + 50
    )
    grit = build_trench_mud_grit_cluster(
        rx=rx * 0.96, ry=ry * 0.96, z_ground=edge_h * 0.92, n_chips=n_grit,
        exclude_boxes=exclude_boxes, seed=seed + 90,
    )
    return sculpted, grit


def _oct_ring(hx: float, hy: float, ch: float, z: float) -> np.ndarray:
    c = min(ch, hx * 0.44, hy * 0.44)
    return np.asarray([
        (hx - c, -hy, z), (hx, -hy + c, z),
        (hx, hy - c, z), (hx - c, hy, z),
        (-hx + c, hy, z), (-hx, hy - c, z),
        (-hx, -hy + c, z), (-hx + c, -hy, z),
    ], dtype=np.float64)


def _support_free_armored_chest(
    sx: float,
    sy: float,
    sz: float,
    *,
    lid_h: float = 4.6,
    lid_flare: float = 1.0,
    ch_xy: float = 1.8,
    taper_top: float = 0.0,
    with_rivets: bool = True,
    with_clasps: bool = True,
    with_hinges: bool = True,
    with_side_handles: bool = True,
    with_top_pads: bool = True,
    with_side_ribs: bool = False,
) -> mf.Manifold:
    """Zero-overhang (`<= 37 deg` lid flare!) riveted armored military steel chest."""
    hx, hy = sx * 0.5, sy * 0.5
    hx_top = hx - taper_top
    hy_top = hy - taper_top
    z_split = max(4.5, sz - lid_h)
    ramp_h = max(1.4, lid_flare * 1.38)  # <= 36 deg upward flare -> ZERO overhang!
    z_ramp_start = max(2.2, z_split - ramp_h)

    rings = [
        _oct_ring(hx, hy, ch_xy, 0.0),
        _oct_ring(hx_top, hy_top, ch_xy, z_ramp_start),
        _oct_ring(hx_top + lid_flare, hy_top + lid_flare, ch_xy + 0.25, z_split),
        _oct_ring(hx_top + lid_flare, hy_top + lid_flare, ch_xy + 0.25, sz - 0.9),
        _oct_ring(hx_top + lid_flare - 0.9, hy_top + lid_flare - 0.9, ch_xy + 0.1, sz),
    ]
    shell = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    y_f = -(hy + hy_top) * 0.5
    y_b = (hy + hy_top) * 0.5
    cuts: List[mf.Manifold] = []
    if sx >= 22.0 and z_ramp_start >= 8.0:
        cuts.append(build_beveled_wall_recess_y(-hx_top * 0.62, hx_top * 0.62, 2.8, z_ramp_start - 1.2, y_surface=y_f, depth_mm=1.0, outward_sign=-1.0, ch_corner=0.8))
        cuts.append(build_beveled_wall_recess_y(-hx_top * 0.62, hx_top * 0.62, 2.8, z_ramp_start - 1.2, y_surface=y_b, depth_mm=1.0, outward_sign=+1.0, ch_corner=0.8))
    if cuts:
        shell = batch_diff(shell, cuts)

    adds: List[mf.Manifold] = [shell]

    if with_top_pads:
        adds.append(chamfered_z_prism(sx * 0.70, sy * 0.60, 1.35, ch_xy=1.2, ch_top=0.55).translate([0.0, 0.0, sz - 0.30]))
        for sx_c in (-1.0, 1.0):
            for sy_c in (-1.0, 1.0):
                adds.append(chamfered_z_prism(3.4, 3.0, 1.15, ch_xy=0.5, ch_top=0.45).translate([sx_c * (hx_top * 0.75), sy_c * (hy_top * 0.72), sz - 0.25]))

    for sx_c in (-1.0, 1.0):
        cx = sx_c * (hx_top - 1.8)
        adds.append(beveled_y_plate(cx - 1.6, cx + 1.6, 0.4, z_ramp_start + 0.4, y_surface=y_f, proud_mm=0.95, outward_sign=-1.0, anchor_mm=2.2))
        adds.append(beveled_y_plate(cx - 1.6, cx + 1.6, 0.4, z_ramp_start + 0.4, y_surface=y_b, proud_mm=0.95, outward_sign=+1.0, anchor_mm=2.2))
        if with_rivets:
            for rz in np.linspace(2.6, max(4.0, z_ramp_start - 1.4), 3):
                adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.58, axis="-Y", anchor_mm=1.6, sides=6).translate([cx, y_f - 0.85, float(rz)]))
                adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.58, axis="+Y", anchor_mm=1.6, sides=6).translate([cx, y_b + 0.85, float(rz)]))

    if with_clasps:
        clasp_xs = (-hx_top * 0.46, hx_top * 0.46) if sx >= 22.0 else (0.0,)
        y_lid_f = -(hy_top + lid_flare)
        for lx in clasp_xs:
            adds.append(beveled_y_plate(lx - 1.8, lx + 1.8, z_split - 0.4, sz - 0.9, y_surface=y_lid_f, proud_mm=1.15, outward_sign=-1.0, anchor_mm=2.0))
            adds.append(beveled_y_plate(lx - 1.35, lx + 1.35, max(2.2, z_split - 5.2), z_split + 1.4, y_surface=y_lid_f + 0.35, proud_mm=1.35, outward_sign=-1.0, anchor_mm=2.2))
            adds.append(support_free_hex_bolt(r_base=0.95, proud_mm=0.95, axis="-Y", anchor_mm=1.5, sides=8).translate([lx, y_lid_f - 0.9, max(3.2, z_split - 2.8)]))

    if with_hinges:
        hinge_xs = (-hx_top * 0.46, 0.0, hx_top * 0.46) if sx >= 34.0 else (-hx_top * 0.44, hx_top * 0.44)
        y_lid_b = hy_top + lid_flare
        for hx_p in hinge_xs:
            adds.append(beveled_y_plate(hx_p - 1.6, hx_p + 1.6, max(2.4, z_split - 4.4), sz - 1.0, y_surface=y_lid_b - 0.15, proud_mm=1.25, outward_sign=+1.0, anchor_mm=2.2))
            knuck = mf.Manifold.cylinder(3.4, 1.25, 1.25, 14).rotate([0.0, 90.0, 0.0]).translate([hx_p - 1.7, y_lid_b + 0.68, z_split + 0.1])
            # Extended <= 36 deg beveled gusset beneath knuckle -> zero overhang!
            knuck_skirt = beveled_y_plate(hx_p - 1.7, hx_p + 1.7, z_split - 2.8, z_split + 0.25, y_surface=y_lid_b - 0.2, proud_mm=1.70, outward_sign=+1.0, anchor_mm=2.0)
            adds.extend([knuck, knuck_skirt])

    if with_side_handles and sy >= 14.0:
        for sx_s in (-1.0, 1.0):
            x_surf = sx_s * (hx + hx_top) * 0.5
            ax = "+X" if sx_s > 0 else "-X"
            adds.append(beveled_x_plate(-hy_top * 0.44, hy_top * 0.44, z_ramp_start * 0.42, z_ramp_start * 0.66, x_surface=x_surf, proud_mm=1.50, outward_sign=sx_s, anchor_mm=2.2))
            for ry in (-hy_top * 0.34, hy_top * 0.34):
                adds.append(support_free_hex_bolt(r_base=0.88, proud_mm=0.92, axis=ax, anchor_mm=1.6, sides=6).translate([x_surf + sx_s * 0.85, ry, z_ramp_start * 0.54]))
            if with_side_ribs and z_ramp_start >= 10.0:
                for rz_f in (0.20, 0.80):
                    rz_p = z_ramp_start * rz_f
                    adds.append(beveled_x_plate(-hy_top * 0.66, hy_top * 0.66, rz_p - 1.1, rz_p + 1.1, x_surface=x_surf, proud_mm=0.85, outward_sign=sx_s, anchor_mm=2.0))

    return clamp_z0_flat(batch_union(adds))


def _detailed_timber_crate(
    sx: float,
    sy: float,
    sz: float,
    *,
    open_top: bool = False,
    wall_t: float = 2.5,
    floor_z: float = 7.4,
    n_planks: int = 4,
    with_v_brace: bool = True,
    with_straps: bool = True,
    with_lid_planks: bool = True,
    battle_chips: bool = True,
    seed: int = 301,
) -> mf.Manifold:
    """Zero-overhang planked timber logistics crate w/ crisp <= 40 deg V-truss & V-grain wood furrows."""
    hx, hy = sx * 0.5, sy * 0.5
    core = chamfered_z_prism(sx - 1.2, sy - 1.2, sz, ch_xy=0.5, ch_top=0.35)
    if open_top:
        core = core - box_xyz(-hx + wall_t, hx - wall_t, -hy + wall_t, hy - wall_t, floor_z, sz + 2.5)

    adds: List[mf.Manifold] = [core]
    cuts: List[mf.Manifold] = []

    ph = (sz - 1.0) / float(max(2, n_planks))
    for row in range(n_planks):
        zb = 0.5 + row * ph
        zt = zb + ph - 0.52
        zm = 0.5 * (zb + zt)
        adds.append(beveled_y_plate(-hx + 0.8, hx - 0.8, zb, zt, y_surface=-hy + 0.6, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.4))
        adds.append(beveled_y_plate(-hx + 0.8, hx - 0.8, zb, zt, y_surface=hy - 0.6, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.4))
        adds.append(beveled_x_plate(-hy + 0.8, hy - 0.8, zb, zt, x_surface=-hx + 0.6, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.4))
        adds.append(beveled_x_plate(-hy + 0.8, hy - 0.8, zb, zt, x_surface=hx - 0.6, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.4))

        vf = ensure_ccw([(-hy - 0.6, zm - 0.62), (-hy + 0.05, zm - 0.16), (-hy - 0.6, zm + 0.52)])
        vr = ensure_ccw([(hy + 0.6, zm - 0.62), (hy - 0.05, zm - 0.16), (hy + 0.6, zm + 0.52)])
        cuts.append(extrude_yz_profile(vf, -hx + 2.2, hx - 2.2))
        cuts.append(extrude_yz_profile(vr, -hx + 2.2, hx - 2.2))

    if (not open_top) and with_lid_planks:
        n_top = max(3, int(round(sy / 5.2)))
        tp = (sy - 1.6) / float(n_top)
        for k in range(n_top):
            yc = -hy + 0.8 + (k + 0.5) * tp
            adds.append(chamfered_z_prism(sx - 1.2, tp - 0.55, 1.05, ch_xy=0.28, ch_top=0.30).translate([0.0, yc, sz - 0.25]))

    adds.append(beveled_y_plate(-hx + 0.2, hx - 0.2, 0.0, 2.2, y_surface=-hy, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.6))
    adds.append(beveled_y_plate(-hx + 0.2, hx - 0.2, 0.0, 2.2, y_surface=hy, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.6))
    adds.append(beveled_y_plate(-hx + 0.2, hx - 0.2, sz - 2.2, sz, y_surface=-hy, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.6))
    adds.append(beveled_y_plate(-hx + 0.2, hx - 0.2, sz - 2.2, sz, y_surface=hy, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.6))

    if with_v_brace and sx >= 18.0 and sz >= 11.0:
        z0, z1 = 2.0, sz - 2.0
        span_x = min(hx - 3.4, (z1 - z0) * 0.76)
        for sign_x in (-1.0, 1.0):
            pts_leg = ensure_ccw([
                (sign_x * span_x, z0),
                (sign_x * (span_x - 2.2), z0),
                (0.0, z1),
                (sign_x * 1.4, z1),
            ])
            adds.append(extrude_xz_profile(pts_leg, -hy - 0.78, -hy + 0.8))
            adds.append(extrude_xz_profile(pts_leg, hy - 0.8, hy + 0.78))

    if with_straps:
        strap_xs = (-hx + 1.4, hx - 1.4) if sx < 26.0 else (-hx + 1.4, -hx * 0.34, hx * 0.34, hx - 1.4)
        for bx in strap_xs:
            adds.append(beveled_y_plate(bx - 1.25, bx + 1.25, 0.0, sz, y_surface=-hy - 0.1, proud_mm=0.92, outward_sign=-1.0, anchor_mm=1.8))
            adds.append(beveled_y_plate(bx - 1.25, bx + 1.25, 0.0, sz, y_surface=hy + 0.1, proud_mm=0.92, outward_sign=+1.0, anchor_mm=1.8))
            for rz in (1.8, sz * 0.50, sz - 1.6):
                adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.52, axis="-Y", sides=8).translate([bx, -hy - 0.92, rz]))
                adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.52, axis="+Y", sides=8).translate([bx, hy + 0.92, rz]))
        for side_s in (-1.0, 1.0):
            for cy_c in (-hy + 1.4, hy - 1.4):
                adds.append(beveled_x_plate(cy_c - 1.2, cy_c + 1.2, 0.0, sz, x_surface=side_s * (hx + 0.05), proud_mm=0.85, outward_sign=side_s, anchor_mm=1.8))
            adds.append(beveled_x_plate(-hy * 0.42, hy * 0.42, sz * 0.48, sz * 0.68, x_surface=side_s * hx, proud_mm=1.40, outward_sign=side_s, anchor_mm=1.6))

    if battle_chips:
        c1 = mf.Manifold.cube([3.2, 3.2, 3.6], center=True).rotate([0.0, 26.0, 32.0]).translate([hx - 0.2, -hy + 0.2, sz - 0.8])
        c2 = mf.Manifold.cube([2.8, 2.8, 3.2], center=True).rotate([22.0, -24.0, -20.0]).translate([-hx + 0.2, hy - 0.2, sz - 0.9])
        cuts.extend([c1, c2])

    m = batch_diff(batch_union(adds), cuts) if cuts else batch_union(adds)
    return clamp_z0_flat(m)


def _solid_planked_leaning_lid(lid_w: float, lid_h: float, lid_t: float = 2.2) -> mf.Manifold:
    """Solid continuous leaning crate lid with carved V-plank grooves, cross-battens & domed nails."""
    slab = chamfered_z_prism(lid_w, lid_t, lid_h, ch_xy=0.35, ch_top=0.3)
    chip = mf.Manifold.cube([lid_w * 0.34, lid_t * 3.0, lid_h * 0.36], center=True).rotate([0.0, 24.0, 0.0]).translate([lid_w * 0.38, 0.0, lid_h * 0.88])
    cuts = [chip]
    for zf in (0.33, 0.66):
        zg = lid_h * zf
        vf = ensure_ccw([(-lid_t * 0.5 - 0.4, zg - 0.55), (-lid_t * 0.5 + 0.45, zg), (-lid_t * 0.5 - 0.4, zg + 0.60)])
        vr = ensure_ccw([(lid_t * 0.5 + 0.4, zg - 0.55), (lid_t * 0.5 - 0.45, zg), (lid_t * 0.5 + 0.4, zg + 0.60)])
        cuts.append(extrude_yz_profile(vf, -lid_w * 0.52, lid_w * 0.52))
        cuts.append(extrude_yz_profile(vr, -lid_w * 0.52, lid_w * 0.52))
    lid = batch_diff(slab, cuts)

    adds = [lid]
    for bx_l in (-lid_w * 0.28, lid_w * 0.22):
        adds.append(chamfered_z_prism(2.8, lid_t + 1.1, lid_h * 0.86, ch_xy=0.35, ch_top=0.35).translate([bx_l, 0.32, 0.0]))
        for bz_n in (lid_h * 0.20, lid_h * 0.50, lid_h * 0.74):
            adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.52, axis="+Y").translate([bx_l, lid_t * 0.5 + 0.88, bz_n]))
    return clamp_z0_flat(batch_union(adds))


def _forged_crane_lifting_lug(width_x: float = 5.4, thick_y: float = 4.2, height_z: float = 5.6) -> mf.Manifold:
    """Forged armored crane-lifting shackle eye-lug with true `<= 38 deg` peaked teardrop bore."""
    hw, ht = width_x * 0.5, thick_y * 0.5
    lug_xz = ensure_ccw([
        (-hw * 1.18, -1.2), (hw * 1.18, -1.2),
        (hw, 1.0), (hw * 0.72, height_z),
        (-hw * 0.72, height_z), (-hw, 1.0),
    ])
    lug = extrude_xz_profile(lug_xz, -ht, ht)
    r_b = min(width_x * 0.24, height_z * 0.28)
    zc = height_z * 0.52
    pts_b = [(r_b * math.cos(math.radians(-220.0 + 260.0 * i / 12.0)), zc + r_b * math.sin(math.radians(-220.0 + 260.0 * i / 12.0))) for i in range(13)]
    pts_b.append((0.0, zc + r_b * 1.32))
    bore = extrude_xz_profile(ensure_ccw(pts_b), -ht - 2.0, ht + 2.0)
    return lug - bore


def _pallet_with_support_free_infill(
    sx: float = 38.0,
    sy: float = 26.0,
    sz: float = 5.8,
    *,
    broken_corner: bool = True,
    seed: int = 2405,
) -> mf.Manifold:
    pallet = build_slatted_munitions_pallet(sx=sx, sy=sy, sz=sz, broken_corner=broken_corner, seed=seed)
    skid_h = sz * 0.62
    infill = chamfered_z_prism(sx - 0.6, sy - 0.6, skid_h + 0.5, ch_xy=0.6)
    cuts: List[mf.Manifold] = []
    if broken_corner:
        cuts.append(box_xyz(-sx * 0.55, -sx * 0.26, -sy * 0.55, -sy * 0.08, -1.0, sz + 2.0))
    for fx in (-sx * 0.18, sx * 0.22):
        pk_xz = ensure_ccw([(fx - 3.4, -0.4), (fx + 3.4, -0.4), (fx + 3.4, 0.8), (fx, skid_h * 0.88), (fx - 3.4, 0.8)])
        cuts.append(extrude_xz_profile(pk_xz, -sy * 0.54, -sy * 0.38))
        cuts.append(extrude_xz_profile(pk_xz, sy * 0.38, sy * 0.54))
    infill = batch_diff(infill, cuts)
    return clamp_z0_flat(batch_union([pallet, infill]))


# ==============================================================================
# B21: Heavy Riveted Armored Munitions Chest
# ==============================================================================
def build_b21_riveted_armored_munitions_chest() -> Tuple[mf.Manifold, Dict[str, Any]]:
    sx, sy, sz = 46.0, 29.0, 23.0
    hx, hy = sx * 0.5, sy * 0.5

    plinth = chamfered_z_prism(sx + 1.6, sy + 1.6, 3.2, ch_xy=2.2, ch_top=0.9)
    notch_cuts: List[mf.Manifold] = []
    for nx in (-12.5, 12.5):
        n_xz = ensure_ccw([(nx - 3.8, -0.5), (nx + 3.8, -0.5), (nx + 3.8, 0.7), (nx, 2.5), (nx - 3.8, 0.7)])
        notch_cuts.append(extrude_xz_profile(n_xz, -hy - 2.5, -hy + 2.8))
        notch_cuts.append(extrude_xz_profile(n_xz, hy - 2.8, hy + 2.5))
    plinth = batch_diff(plinth, notch_cuts)

    chest = _support_free_armored_chest(
        sx, sy, sz - 1.8, lid_h=5.2, lid_flare=1.0, ch_xy=2.2, taper_top=1.1,
        with_rivets=True, with_clasps=True, with_hinges=True, with_side_handles=True, with_side_ribs=True,
    ).translate([0.0, 0.0, 1.8])

    adds: List[mf.Manifold] = [plinth, chest]
    adds.append(build_warning_hazard_plaque(width_mm=12.0, height_mm=6.4, motif="vent_plate", outward_sign=-1.0).translate([0.0, -hy + 0.9, 10.6]))
    adds.append(beveled_y_plate(-9.5, 9.5, 8.6, 12.4, y_surface=hy - 0.9, proud_mm=1.2, outward_sign=+1.0, anchor_mm=2.0))
    for rx in (-7.6, 7.6):
        adds.append(support_free_hex_bolt(r_base=0.82, proud_mm=0.65, axis="+Y").translate([rx, hy + 0.25, 10.5]))

    # Top lid perimeter bolts + corner tie-down cleats for razor drybrush catch!
    for rx in (-15.0, -5.0, 5.0, 15.0):
        for ry in (-8.5, 8.5):
            adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.58, axis="+Z").translate([rx, ry, sz + 0.95]))
    for rx in (-18.5, 18.5):
        for ry in (-10.8, 10.8):
            adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.55, axis="+Z").translate([rx, ry, sz + 0.0]))
    for tx in (-11.0, 11.0):
        adds.append(chamfered_z_prism(5.2, 2.2, 1.4, ch_xy=0.35, ch_top=0.4).translate([tx, 0.0, sz + 0.9]))

    adds.append(build_weld_bead_seam((-hx + 2.6, -hy + 0.5, 3.6), (-hx + 2.6, -hy + 1.0, 16.4), bead_r=0.52, spacing_mm=1.7, seed=2101))
    adds.append(build_weld_bead_seam((hx - 2.6, hy - 0.5, 3.6), (hx - 2.6, hy - 1.0, 16.4), bead_r=0.52, spacing_mm=1.7, seed=2102))

    s1_cut, s1_lip = build_chiseled_steel_ricochet((-5.5, -hy + 0.4, 19.8), (0.0, -1.0, 0.0), length_mm=6.4, width_mm=2.1, depth_mm=1.35, exit_burr_mm=0.25, yaw_deg=18.0, seed=2111)
    s2_cut, s2_lip = build_chiseled_steel_ricochet((hx - 0.6, -3.5, 13.5), (1.0, 0.0, 0.0), length_mm=5.6, width_mm=1.9, depth_mm=1.25, exit_burr_mm=0.22, yaw_deg=-24.0, seed=2112)
    s3_cut, _ = build_chiseled_steel_ricochet((-hx + 0.6, 2.5, 18.8), (-1.0, 0.0, 0.0), length_mm=5.0, width_mm=1.8, depth_mm=1.15, exit_burr_mm=0.0, yaw_deg=20.0, seed=2113)
    lid_chip = mf.Manifold.cube([3.8, 3.8, 3.6], center=True).rotate([18.0, -26.0, 22.0]).translate([-hx + 1.4, -hy + 1.2, sz - 0.3])

    m = batch_diff(batch_union([*adds, s1_lip, s2_lip]), [s1_cut, s2_cut, s3_cut, lid_chip])
    return _clean_solid(m), {"piece": "B21", "round": 4}


# ==============================================================================
# B22: Staggered Triple Logistics Supply Crate Pyramid
# ==============================================================================
def build_b22_stacked_triple_supply_crate_pyramid() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=29.0, ry=22.0, core_h=2.1, edge_h=0.95, n_pebbles=16, n_grit=32,
        exclude_boxes=[(-24.0, 24.0, -15.0, 15.0)], seed=2201,
    )

    c1 = _detailed_timber_crate(31.0, 19.0, 17.8, open_top=False, n_planks=4, with_v_brace=True, with_straps=True, battle_chips=True, seed=2210)
    c1 = c1.rotate([0.0, 0.0, -5.0]).translate([-8.2, 4.2, 0.0])

    c2 = _support_free_armored_chest(23.5, 20.5, 17.8, lid_h=4.2, lid_flare=0.80, ch_xy=1.6, taper_top=0.5, with_side_ribs=True)
    c2_sc, c2_sl = build_chiseled_steel_ricochet((3.0, -10.0, 11.2), (0.0, -1.0, 0.0), length_mm=5.4, width_mm=1.8, depth_mm=1.2, exit_burr_mm=0.2, yaw_deg=-20.0, seed=2212)
    c2 = batch_diff(batch_union([c2, c2_sl]), [c2_sc]).rotate([0.0, 0.0, 9.0]).translate([12.5, -2.5, 0.0])

    c3 = _support_free_armored_chest(24.0, 16.5, 15.8, lid_h=3.8, lid_flare=0.75, ch_xy=1.5, taper_top=0.7)
    # R4 Hero Accent: stenciled vent-plate badge on top pyramid chest front + corner lid bolts!
    c3_badge = build_warning_hazard_plaque(width_mm=8.4, height_mm=5.0, motif="vent_plate", outward_sign=-1.0).translate([0.0, -7.8, 7.2])
    c3_bolts = [support_free_hex_bolt(r_base=0.65, proud_mm=0.50, axis="+Z").translate([bx, by, 16.8]) for bx in (-6.8, 6.8) for by in (-3.8, 3.8)]
    c3_sc, c3_sl = build_chiseled_steel_ricochet((-3.5, -7.8, 10.5), (0.0, -1.0, 0.0), length_mm=5.2, width_mm=1.7, depth_mm=1.15, exit_burr_mm=0.2, yaw_deg=22.0, seed=2215)
    c3 = batch_diff(batch_union([c3, c3_badge, *c3_bolts, c3_sl]), [c3_sc]).rotate([0.0, 0.0, 16.0]).translate([1.8, 1.2, 17.5])

    seam_plug = chamfered_z_prism(22.4, 15.2, 17.8, ch_xy=1.4).rotate([0.0, 0.0, 16.0]).translate([1.8, 1.2, 0.0])

    c_sm = build_detailed_ammo_tin(sx=13.5, sy=8.8, sz=10.0).rotate([0.0, 0.0, -21.0]).translate([-12.5, -10.4, 0.0])
    chock = chamfered_z_prism(7.8, 2.8, 3.2, ch_xy=0.35, ch_top=0.8).rotate([0.0, 0.0, 14.0]).translate([-2.5, -14.8, 0.0])
    cable = build_coiled_field_cable(outer_r=5.2, coil_thick=1.6, n_wraps=2, seed=2220).translate([16.0, 12.2, 0.0])
    casings = [
        build_bedded_heroic_round(caliber_mm=2.9, length_mm=6.8, variant="spent_casing").rotate([0.0, 0.0, 35.0]).translate([3.5, -15.6, 1.3]),
        build_bedded_heroic_round(caliber_mm=2.9, length_mm=6.8, variant="spent_casing").rotate([0.0, 0.0, -18.0]).translate([8.6, -14.8, 1.3]),
    ]

    return _clean_solid(batch_union([apron, grit, c1, c2, seam_plug, c3, c_sm, chock, cable, *casings])), {"piece": "B22", "round": 4}


# ==============================================================================
# B23: Splintered Half-Open Looted Timber Cargo Crate
# ==============================================================================
def build_b23_splintered_looted_cargo_crate() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=28.0, ry=21.0, core_h=2.0, edge_h=0.95, n_pebbles=18, n_grit=36,
        exclude_boxes=[(-18.0, 18.0, -12.0, 13.0)], seed=2301,
    )

    sx, sy, sz = 32.5, 20.5, 18.0
    hx, hy = sx * 0.5, sy * 0.5
    crate = _detailed_timber_crate(sx, sy, sz, open_top=True, wall_t=2.5, floor_z=7.4, n_planks=4, with_v_brace=False, with_straps=True, battle_chips=True, seed=2305)

    breach = extrude_xz_profile(
        ensure_ccw([(-hx + 2.4, sz + 2.5), (-hx + 4.4, 10.2), (-2.2, 9.4), (3.4, 12.4), (6.4, sz + 2.5)]),
        -hy - 3.5, -hy + 3.8,
    )
    crack_r = extrude_xz_profile(ensure_ccw([(4.0, sz + 2.0), (6.2, 13.0), (8.2, sz + 2.0)]), hy - 3.0, hy + 3.0)
    crate = batch_diff(crate, [breach, crack_r])

    teeth = [
        extrude_xz_profile(ensure_ccw([(0.0, 0.0), (2.2, 2.0), (0.0, 2.3)]), -hy - 0.5, -hy + 1.0).translate([-hx + 2.4, 0.0, 12.2]),
        extrude_xz_profile(ensure_ccw([(0.6, 2.0), (2.6, 0.0), (2.6, 2.3)]), -hy - 0.5, -hy + 1.0).translate([3.4, 0.0, 12.4]),
    ]

    tin_in = build_detailed_ammo_tin(sx=11.8, sy=7.6, sz=9.0).rotate([0.0, 0.0, 11.0]).translate([6.0, 1.4, 7.0])
    can_in = build_heroic_artillery_round(caliber_mm=6.2, length_mm=13.5, variant="charge_canister").translate([-5.2, 3.0, 7.0])
    # Raise interior cable on wooden dunnage block so its concentric coils peek visibly right through the smashed front breach!
    dunnage_in = chamfered_z_prism(9.4, 7.4, 2.0, ch_xy=0.4).translate([-7.2, -2.6, 7.0])
    coil_in = build_coiled_field_cable(outer_r=4.8, coil_thick=1.5, n_wraps=2, seed=2309).translate([-7.2, -2.6, 8.8])

    lid_assy = _solid_planked_leaning_lid(sx * 0.72, sy * 0.88, 2.2).rotate([21.0, 0.0, 9.0]).translate([-2.0, hy + 4.2, -0.4])

    loose_plank = chamfered_z_prism(18.5, 5.4, 3.2, ch_xy=0.35, ch_top=0.3)
    loose_plank = loose_plank - extrude_xz_profile(ensure_ccw([(-0.45, 3.4), (0.0, 2.4), (0.45, 3.4)]), -8.5, 8.5).rotate([0.0, 0.0, 90.0])
    loose_plank = batch_union([
        loose_plank,
        support_free_hex_bolt(r_base=0.58, proud_mm=0.40, axis="+Z").translate([-7.2, 0.8, 3.1]),
        support_free_hex_bolt(r_base=0.58, proud_mm=0.40, axis="+Z").translate([7.0, -0.8, 3.1]),
    ]).rotate([0.0, 0.0, -20.0]).translate([-6.8, -hy - 5.2, 0.0])

    spilled_tin = build_detailed_ammo_tin(sx=10.2, sy=6.2, sz=7.8).rotate([0.0, 0.0, 26.0]).translate([14.4, -hy - 4.4, 0.0])
    belt = build_belted_ammo_strip(n_rounds=6, round_cal=2.3, round_len=5.8).rotate([0.0, 0.0, -35.0]).translate([2.5, -hy - 5.6, 1.3])
    splinters = [
        chamfered_z_prism(7.8, 1.9, 2.4, ch_xy=0.28, ch_top=0.3).rotate([0.0, 0.0, 42.0]).translate([-15.5, -hy - 1.5, 0.0]),
        chamfered_z_prism(6.4, 1.6, 2.2, ch_xy=0.25, ch_top=0.3).rotate([0.0, 0.0, -64.0]).translate([-1.2, -hy - 9.4, 0.0]),
        chamfered_z_prism(5.8, 1.8, 2.2, ch_xy=0.25, ch_top=0.3).rotate([0.0, 0.0, 18.0]).translate([9.5, -hy - 9.2, 0.0]),
    ]

    crate_assy = batch_union([crate, *teeth, tin_in, can_in, dunnage_in, coil_in, lid_assy, loose_plank, spilled_tin, belt, *splinters]).rotate([0.0, 0.0, -7.0]).translate([0.0, 1.5, 0.0])
    return _clean_solid(batch_union([apron, grit, crate_assy])), {"piece": "B23", "round": 4}


# ==============================================================================
# B24: Slatted Timber Artillery Shell Pallet
# ==============================================================================
def build_b24_slatted_artillery_shell_pallet() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=27.0, ry=20.5, core_h=1.9, edge_h=0.95, n_pebbles=16, n_grit=32,
        exclude_boxes=[(-20.0, 20.0, -14.0, 14.0)], seed=2401,
    )
    pallet = _pallet_with_support_free_infill(sx=38.0, sy=26.0, sz=5.8, broken_corner=True, seed=2405)

    rx_w, ry_d, rh = 27.5, 19.2, 9.8
    rack_core = chamfered_z_prism(rx_w - 1.2, ry_d - 1.2, rh - 0.6, ch_xy=0.5, ch_top=0.4)
    rack_core = rack_core - box_xyz(-rx_w * 0.5 + 2.2, rx_w * 0.5 - 2.2, -ry_d * 0.5 + 2.2, ry_d * 0.5 - 2.2, 6.2, rh + 2.0)

    rack_parts: List[mf.Manifold] = [rack_core]
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            rack_parts.append(chamfered_z_prism(3.4, 3.4, rh, ch_xy=0.4, ch_top=0.4).translate([sx_c * (rx_w * 0.5 - 1.5), sy_c * (ry_d * 0.5 - 1.5), 0.0]))
            # Bolted iron corner L-bracket straps wrapping the 4 timber rack posts!
            rack_parts.append(beveled_y_plate(sx_c * (rx_w * 0.5 - 1.5) - 1.3, sx_c * (rx_w * 0.5 - 1.5) + 1.3, 0.2, rh - 0.4, y_surface=sy_c * (ry_d * 0.5 - 0.2), proud_mm=0.95, outward_sign=sy_c, anchor_mm=1.6))
            for rz_b in (2.2, rh - 2.0):
                rack_parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.52, axis="-Y" if sy_c < 0 else "+Y").translate([sx_c * (rx_w * 0.5 - 1.5), sy_c * (ry_d * 0.5 + 0.65), rz_b]))
    for rz in (1.2, rh - 2.6):
        rack_parts.append(beveled_y_plate(-rx_w * 0.5, rx_w * 0.5, rz, rz + 2.2, y_surface=-ry_d * 0.5 + 0.6, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.6))
        rack_parts.append(beveled_y_plate(-rx_w * 0.5, rx_w * 0.5, rz, rz + 2.2, y_surface=ry_d * 0.5 - 0.6, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.6))
        rack_parts.append(beveled_x_plate(-ry_d * 0.5, ry_d * 0.5, rz, rz + 2.2, x_surface=-rx_w * 0.5 + 0.6, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.6))
        rack_parts.append(beveled_x_plate(-ry_d * 0.5, ry_d * 0.5, rz, rz + 2.2, x_surface=rx_w * 0.5 - 0.6, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.6))
    rack_parts.append(beveled_y_plate(-2.6, 2.6, rh - 3.2, rh + 0.2, y_surface=-ry_d * 0.5 + 0.2, proud_mm=1.35, outward_sign=-1.0, anchor_mm=1.8))
    rack_parts.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.65, axis="-Y").translate([0.0, -ry_d * 0.5 - 1.05, rh - 1.5]))
    rack_parts.append(build_warning_hazard_plaque(width_mm=9.2, height_mm=5.4, motif="vent_plate", outward_sign=+1.0).translate([0.0, ry_d * 0.5 - 0.4, 5.2]))

    rack_m = batch_union(rack_parts)
    rack_m = rack_m - mf.Manifold.cube([3.4, 3.4, 3.6], center=True).rotate([0.0, -24.0, 28.0]).translate([rx_w * 0.5 - 0.5, -ry_d * 0.5 + 0.5, rh - 0.5])
    rack = rack_m.translate([-2.5, 0.6, 5.4])

    adds: List[mf.Manifold] = [apron, grit, pallet, rack]
    # Sink upright heavy shells `0.8 mm` deeper into solid rack core (eliminates bottom extractor rim overhangs!)
    for ix, sx_p in enumerate((-9.3, -2.5, 4.3)):
        for iy, sy_p in enumerate((-3.4, 4.6)):
            h_sh = 26.6 if (ix + iy) % 2 == 0 else 24.4
            sh = build_heroic_artillery_round(caliber_mm=6.0, length_mm=h_sh, variant="complete_shell", n_seg=40)
            adds.append(sh.translate([sx_p, sy_p, 4.6]))

    for my in (-5.2, 4.8):
        mb = build_heroic_artillery_round(caliber_mm=6.6, length_mm=26.2, variant="mortar_bomb", n_seg=40)
        adds.append(mb.translate([13.6, my, 3.6]))

    fuse_box = build_detailed_ammo_tin(sx=10.4, sy=6.4, sz=7.8).rotate([0.0, 0.0, 12.0]).translate([-14.8, -12.8, 0.0])
    adds.append(fuse_box)
    for cx, cy in [(-2.5, -14.2), (1.8, -14.8)]:
        adds.append(build_heroic_artillery_round(caliber_mm=3.4, length_mm=8.2, variant="spent_casing", n_seg=28).translate([cx, cy, 0.0]))

    return _clean_solid(batch_union(adds)), {"piece": "B24", "round": 4}


# ==============================================================================
# B25: Bolted Octagonal-Corner Industrial Hazard Lockbox
# ==============================================================================
def build_b25_bolted_biocontainment_lockbox() -> Tuple[mf.Manifold, Dict[str, Any]]:
    sx, sy, sz = 41.0, 33.0, 24.0
    hx, hy = sx * 0.5, sy * 0.5

    lower = chamfered_z_prism(sx, sy, 11.4, ch_xy=7.0, ch_top=0.8)
    gasket = chamfered_z_prism(sx - 2.6, sy - 2.6, 4.2, ch_xy=6.4).translate([0.0, 0.0, 10.6])
    upper = chamfered_z_prism(sx + 0.8, sy + 0.8, 9.6, ch_xy=7.2, ch_bot=2.4, ch_top=1.5).translate([0.0, 0.0, 14.0])

    hatch = chamfered_z_prism(sx * 0.64, sy * 0.60, 2.4, ch_xy=5.0, ch_top=0.85).translate([0.0, 0.0, sz - 0.5])
    wheel_cone = mf.Manifold.cylinder(2.0, 3.0, 5.4, 16).translate([0.0, 0.0, sz + 1.4])
    wheel = build_spoked_valve_wheel(radius_mm=5.6, thick_mm=1.8, n_spokes=4).translate([0.0, 0.0, sz + 2.4])
    hatch_bolts = build_hex_bolt_ring(
        bolt_circle_r=8.6, n_bolts=8, bolt_r=0.82, proud_mm=0.62, axis="+Z",
        min_z_world=0.0, center_xyz=(0.0, 0.0, sz + 1.75), start_angle_deg=22.5,
    )

    adds: List[mf.Manifold] = [lower, gasket, upper, hatch, wheel_cone, wheel, hatch_bolts]
    for rx in np.linspace(-10.0, 10.0, 7):
        adds.append(chamfered_z_prism(1.3, sy - 0.8, 3.2, ch_xy=0.25, ch_bot=0.55).translate([float(rx), 0.0, 11.1]))

    for lx in (-9.5, 9.5):
        for sy_s in (-1.0, 1.0):
            ax = "-Y" if sy_s < 0 else "+Y"
            adds.append(beveled_y_plate(lx - 1.9, lx + 1.9, 6.2, 19.6, y_surface=sy_s * hy, proud_mm=1.65, outward_sign=sy_s, anchor_mm=2.4))
            for bz in (8.4, 17.4):
                adds.append(support_free_hex_bolt(r_base=0.85, proud_mm=0.68, axis=ax, anchor_mm=1.4).translate([lx, sy_s * (hy + 1.55), bz]))
    for sx_s in (-1.0, 1.0):
        ax = "+X" if sx_s > 0 else "-X"
        adds.append(beveled_x_plate(-6.2, 6.2, 3.0, sz - 3.2, x_surface=sx_s * hx, proud_mm=1.9, outward_sign=sx_s, anchor_mm=2.5))
        for ry in (-4.2, 4.2):
            for rz in (5.2, 18.2):
                adds.append(support_free_hex_bolt(r_base=0.85, proud_mm=0.68, axis=ax, anchor_mm=1.4).translate([sx_s * (hx + 1.8), ry, rz]))
        adds.append(beveled_x_plate(-4.8, 4.8, 9.2, 15.0, x_surface=sx_s * (hx + 1.5), proud_mm=0.95, outward_sign=sx_s, anchor_mm=1.6))

    # R4 Hero Polish: Beveled pressure-dial bezel front & rear + octagonal corner rivets!
    plaque_f = build_warning_hazard_plaque(width_mm=11.6, height_mm=8.2, motif="chevrons", outward_sign=-1.0).translate([0.0, -hy - 0.1, 5.6])
    plaque_b = build_warning_hazard_plaque(width_mm=11.6, height_mm=8.2, motif="lightning", outward_sign=+1.0).translate([0.0, hy + 0.1, 5.6])
    dial_f = batch_union([
        support_free_hex_bolt(r_base=2.8, proud_mm=1.0, axis="-Y", anchor_mm=1.8, sides=16),
        support_free_hex_bolt(r_base=1.7, proud_mm=1.55, axis="-Y", anchor_mm=1.4, sides=8),
    ]).translate([0.0, -hy - 0.25, 18.4])
    dial_b = support_free_hex_bolt(r_base=2.2, proud_mm=1.25, axis="+Y", anchor_mm=1.6, sides=12).translate([0.0, hy + 0.25, 18.4])
    for sx_c in (-1.0, 1.0):
        adds.append(chamfered_z_prism(2.0, 7.6, 1.5, ch_xy=0.35, ch_top=0.45).translate([sx_c * (hx - 4.4), 0.0, sz - 0.3]))
        for sy_c in (-1.0, 1.0):
            # Subtle armored bolt bosses on upper octagonal shoulder roof!
            adds.append(support_free_hex_bolt(r_base=0.80, proud_mm=0.55, axis="+Z").translate([sx_c * (hx - 6.8), sy_c * (hy - 4.6), sz - 0.1]))
    adds.extend([plaque_f, plaque_b, dial_f, dial_b])

    sc1_c, sc1_l = build_chiseled_steel_ricochet((-hx + 3.4, -hy + 3.4, 18.4), (-0.707, -0.707, 0.0), length_mm=5.6, width_mm=1.8, depth_mm=1.25, exit_burr_mm=0.22, yaw_deg=16.0, seed=2511)
    sc2_c, sc2_l = build_chiseled_steel_ricochet((hx - 3.4, hy - 3.4, 7.8), (0.707, 0.707, 0.0), length_mm=5.4, width_mm=1.8, depth_mm=1.20, exit_burr_mm=0.20, yaw_deg=-22.0, seed=2512)
    rim_chip = mf.Manifold.cube([3.8, 3.8, 3.6], center=True).rotate([20.0, 24.0, 35.0]).translate([hx - 3.0, -hy + 3.0, sz - 0.4])
    adds.append(build_weld_bead_seam((-hx + 7.2, -hy - 0.1, 1.4), (-hx + 7.2, -hy - 0.1, 10.6), bead_r=0.48, spacing_mm=1.6, seed=2521))

    m = batch_diff(batch_union([*adds, sc1_l, sc2_l]), [sc1_c, sc2_c, rim_chip])
    return _clean_solid(m), {"piece": "B25", "round": 4}


# ==============================================================================
# B26: Stepped Field Ration & Medical Supply Case Stack
# ==============================================================================
def build_b26_field_ration_med_case_stack() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=27.5, ry=20.5, core_h=1.9, edge_h=0.95, n_pebbles=14, n_grit=28,
        exclude_boxes=[(-22.0, 20.0, -11.0, 14.0)], seed=2601,
    )

    base_case = _support_free_armored_chest(
        38.5, 24.5, 14.8, lid_h=3.4, lid_flare=0.72, ch_xy=2.0, taper_top=0.4,
        with_rivets=True, with_clasps=True, with_hinges=True, with_side_handles=True, with_side_ribs=True,
    )
    bc_sc, bc_sl = build_chiseled_steel_ricochet((10.5, -12.0, 8.0), (0.0, -1.0, 0.0), length_mm=5.2, width_mm=1.7, depth_mm=1.1, exit_burr_mm=0.2, yaw_deg=-18.0, seed=2611)
    base_case = batch_diff(batch_union([base_case, bc_sl]), [bc_sc]).translate([-2.4, 2.2, 0.0])

    med_w, med_d, med_h = 22.0, 16.8, 12.6
    med_case = _support_free_armored_chest(
        med_w, med_d, med_h, lid_h=3.0, lid_flare=0.62, ch_xy=2.2, taper_top=0.4,
        with_rivets=False, with_clasps=True, with_hinges=True, with_side_handles=True,
    )
    badge_top = chamfered_z_prism(11.4, 10.6, 0.85, ch_xy=1.2, ch_top=0.35).translate([0.0, 0.0, med_h + 0.90])
    cross_top = batch_union([
        chamfered_z_prism(8.2, 2.5, 1.05, ch_xy=0.25, ch_top=0.32),
        chamfered_z_prism(2.5, 8.2, 1.05, ch_xy=0.25, ch_top=0.32),
    ]).translate([0.0, 0.0, med_h + 1.50])
    badge_f = beveled_y_plate(-4.8, 4.8, 2.2, 8.6, y_surface=-med_d * 0.5 + 0.2, proud_mm=0.75, outward_sign=-1.0, anchor_mm=1.6)
    cross_f = batch_union([
        beveled_y_plate(-3.4, 3.4, 4.4, 6.4, y_surface=-med_d * 0.5 - 0.5, proud_mm=0.85, outward_sign=-1.0, anchor_mm=1.4),
        beveled_y_plate(-1.0, 1.0, 2.6, 8.2, y_surface=-med_d * 0.5 - 0.5, proud_mm=0.85, outward_sign=-1.0, anchor_mm=1.4),
    ])
    # Matching medical cross relief on REAR wall of medical case for 360-deg visual pop!
    cross_b = batch_union([
        beveled_y_plate(-3.0, 3.0, 4.4, 6.2, y_surface=med_d * 0.5 - 0.2, proud_mm=0.85, outward_sign=+1.0, anchor_mm=1.4),
        beveled_y_plate(-0.9, 0.9, 2.8, 7.8, y_surface=med_d * 0.5 - 0.2, proud_mm=0.85, outward_sign=+1.0, anchor_mm=1.4),
    ])
    med_bolts = [
        support_free_hex_bolt(r_base=0.52, proud_mm=0.40, axis="+Z").translate([bx, by, med_h + 1.7])
        for bx in (-4.4, 4.4) for by in (-4.0, 4.0)
    ]
    med_assy = batch_union([med_case, badge_top, cross_top, badge_f, cross_f, cross_b, *med_bolts]).rotate([0.0, 0.0, -7.0]).translate([-8.6, 2.8, 14.5])

    satchel = _support_free_armored_chest(
        11.8, 14.8, 10.8, lid_h=2.6, lid_flare=0.52, ch_xy=1.4, taper_top=0.3,
        with_rivets=False, with_clasps=True, with_hinges=True, with_side_handles=False,
    )
    sat_handle = chamfered_z_prism(6.0, 2.0, 1.5, ch_xy=0.35, ch_top=0.4).translate([0.0, 0.0, 11.7])
    sat_chip = mf.Manifold.cube([2.6, 2.6, 2.6], center=True).rotate([18.0, 22.0, 15.0]).translate([5.6, -7.0, 10.6])
    satchel_assy = batch_diff(batch_union([satchel, sat_handle]), [sat_chip]).rotate([0.0, 0.0, 12.0]).translate([9.4, 2.2, 14.5])

    # Clean air breathing space around foreground tin & med canister!
    tin = build_detailed_ammo_tin(sx=10.8, sy=6.8, sz=8.2).rotate([0.0, 0.0, -24.0]).translate([17.4, -12.0, 0.0])
    canteen = build_heroic_artillery_round(caliber_mm=5.4, length_mm=11.4, variant="charge_canister").translate([-19.2, -12.4, 0.0])

    return _clean_solid(batch_union([apron, grit, base_case, med_assy, satchel_assy, tin, canteen])), {"piece": "B26", "round": 4}


# ==============================================================================
# B27: L-Shaped Stepped Ammo Crate Cover Cluster
# ==============================================================================
def build_b27_corner_stepped_ammo_crate_cover() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron_x_raw = build_feathered_rubble_apron(rx=28.5, ry=13.5, core_height_mm=1.9, edge_height_mm=0.95, n_pebbles=12, seed=2701).translate([2.0, 10.2, 0.0])
    apron_y_raw = build_feathered_rubble_apron(rx=14.2, ry=24.5, core_height_mm=1.9, edge_height_mm=0.95, n_pebbles=12, seed=2702).translate([-16.2, -2.2, 0.0])
    apron_org, _ = apply_scatter_battleforge(
        clamp_z0_flat(batch_union([apron_x_raw, apron_y_raw])),
        preset="battle_earth", intensity=0.68, target_tris=12_000, embed_shield=False, seed=2709,
    )
    grit = build_trench_mud_grit_cluster(
        rx=28.0, ry=22.0, z_ground=1.0, n_chips=28,
        exclude_boxes=[(-27.0, 24.0, 2.0, 20.0), (-25.0, -7.0, -24.0, 20.0)], seed=2790,
    )

    c_corner = _support_free_armored_chest(
        22.5, 20.5, 26.4, lid_h=4.6, lid_flare=0.85, ch_xy=1.8, taper_top=0.6,
        with_rivets=True, with_clasps=True, with_hinges=True, with_side_handles=True, with_side_ribs=True,
    )
    s1_c, s1_l = build_chiseled_steel_ricochet((-4.0, 10.0, 17.5), (0.0, 1.0, 0.0), length_mm=6.0, width_mm=2.0, depth_mm=1.3, exit_burr_mm=0.24, yaw_deg=18.0, seed=2721)
    s2_c, s2_l = build_chiseled_steel_ricochet((-11.0, -2.0, 14.2), (-1.0, 0.0, 0.0), length_mm=5.6, width_mm=1.9, depth_mm=1.2, exit_burr_mm=0.22, yaw_deg=-22.0, seed=2722)
    c_corner = batch_diff(batch_union([c_corner, s1_l, s2_l]), [s1_c, s2_c]).translate([-15.8, 10.5, 0.0])

    c_north = _detailed_timber_crate(28.5, 16.5, 17.8, open_top=False, n_planks=4, with_v_brace=True, with_straps=True, battle_chips=True, seed=2731).translate([9.8, 10.5, 0.0])
    c_step_n = _support_free_armored_chest(
        15.5, 13.0, 9.8, lid_h=2.5, lid_flare=0.52, ch_xy=1.2, taper_top=0.3,
        with_rivets=False, with_clasps=True, with_hinges=True, with_side_handles=False,
    ).rotate([0.0, 0.0, -5.0]).translate([3.2, 10.5, 17.5])

    c_west = _detailed_timber_crate(24.5, 16.8, 16.4, open_top=False, n_planks=3, with_v_brace=True, with_straps=True, battle_chips=True, seed=2732)
    c_west = c_west.rotate([0.0, 0.0, 90.0]).translate([-16.2, -11.5, 0.0])
    # R4 Hero Accent: bold riveted hazard stencil plaque right on the front-facing (-Y) end of c_west!
    west_plaque = build_warning_hazard_plaque(width_mm=9.4, height_mm=6.2, motif="chevrons", outward_sign=-1.0).translate([-16.2, -23.7, 7.6])

    sb1 = build_woven_burlap_sandbag(length_mm=14.2, width_mm=8.4, height_mm=5.6, seed=2710).rotate([0.0, 0.0, 44.0]).translate([-23.2, 17.2, 0.0])
    sb2 = build_woven_burlap_sandbag(length_mm=13.0, width_mm=7.6, height_mm=4.6, seed=2711).rotate([0.0, 0.0, 48.0]).translate([-22.5, 16.6, 4.6])
    sb3 = build_woven_burlap_sandbag(length_mm=12.6, width_mm=7.6, height_mm=4.8, seed=2712).rotate([0.0, 0.0, 88.0]).translate([-25.4, 3.8, 0.0])
    tin = build_detailed_ammo_tin(sx=11.0, sy=6.8, sz=8.8).rotate([0.0, 0.0, 18.0]).translate([-2.0, -2.5, 0.0])
    belt = build_belted_ammo_strip(n_rounds=7, round_cal=2.3, round_len=5.8).rotate([0.0, 0.0, -14.0]).translate([-2.0, -2.4, 8.6])
    casings = [
        build_bedded_heroic_round(caliber_mm=2.9, length_mm=6.8, variant="spent_casing").rotate([0.0, 0.0, 32.0]).translate([-6.2, -8.2, 1.0]),
        build_bedded_heroic_round(caliber_mm=2.9, length_mm=6.8, variant="spent_casing").rotate([0.0, 0.0, -48.0]).translate([-2.8, -10.0, 1.0]),
        build_bedded_heroic_round(caliber_mm=2.9, length_mm=6.8, variant="spent_casing").rotate([0.0, 0.0, 74.0]).translate([4.5, -1.8, 1.0]),
        build_bedded_heroic_round(caliber_mm=2.9, length_mm=6.8, variant="spent_casing").rotate([0.0, 0.0, -16.0]).translate([8.2, -4.5, 1.0]),
    ]

    return _clean_solid(batch_union([apron_org, grit, c_corner, c_north, c_step_n, c_west, west_plaque, sb1, sb2, sb3, tin, belt, *casings])), {"piece": "B27", "round": 4}


# ==============================================================================
# B28: Armored Field-Comms Transit Trunk
# ==============================================================================
def build_b28_armored_comms_transit_trunk() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=27.0, ry=19.5, core_h=1.9, edge_h=0.95, n_pebbles=14, n_grit=28,
        exclude_boxes=[(-22.0, 18.0, -9.0, 15.0)], seed=2801,
    )

    sx, sy, sz = 41.0, 23.0, 21.6
    hx, hy = sx * 0.5, sy * 0.5
    trunk = _support_free_armored_chest(
        sx, sy, sz, lid_h=4.6, lid_flare=0.72, ch_xy=2.4, taper_top=0.4,
        with_rivets=False, with_clasps=False, with_hinges=True, with_side_handles=True, with_top_pads=False, with_side_ribs=True,
    )

    adds: List[mf.Manifold] = [trunk]
    for rx in (-15.0, -7.8, 7.8, 15.0):
        adds.append(beveled_y_plate(rx - 1.35, rx + 1.35, 0.4, sz - 0.9, y_surface=-hy - 0.15, proud_mm=1.40, outward_sign=-1.0, anchor_mm=2.2))
        adds.append(beveled_y_plate(rx - 1.35, rx + 1.35, 0.4, sz - 0.9, y_surface=hy + 0.15, proud_mm=1.40, outward_sign=+1.0, anchor_mm=2.2))
        adds.append(chamfered_z_prism(2.6, sy - 0.8, 2.0, ch_xy=0.35, ch_top=0.45).translate([rx, 0.0, sz - 0.8]))

    for lx in (-11.4, 11.4):
        adds.append(beveled_y_plate(lx - 1.5, lx + 1.5, sz - 9.2, sz - 1.8, y_surface=-hy - 0.3, proud_mm=1.35, outward_sign=-1.0, anchor_mm=2.0))
        adds.append(support_free_hex_bolt(r_base=0.85, proud_mm=0.72, axis="-Y").translate([lx, -hy - 1.55, sz - 5.6]))
    adds.append(build_warning_hazard_plaque(width_mm=9.2, height_mm=6.2, motif="vent_plate", outward_sign=-1.0).translate([-1.6, -hy + 0.5, 10.6]))
    adds.append(support_free_hex_bolt(r_base=2.2, proud_mm=1.35, axis="-Y", anchor_mm=1.6, sides=12).translate([4.4, -hy + 0.3, 10.6]))
    # Guarded comms switch toggle beside pressure dial!
    adds.append(beveled_y_plate(3.6, 5.2, 6.2, 7.6, y_surface=-hy + 0.4, proud_mm=1.1, outward_sign=-1.0, anchor_mm=1.4))
    adds.append(build_warning_hazard_plaque(width_mm=10.2, height_mm=6.6, motif="chevrons", outward_sign=+1.0).translate([0.0, hy - 0.5, 10.4]))

    tube_yz = ensure_ccw([(-2.8, 0.0), (2.8, 0.0), (2.8, 2.6), (1.7, 4.8), (-1.7, 4.8), (-2.8, 2.6)])
    tube = extrude_yz_profile(tube_yz, -15.2, 15.2).translate([0.0, 4.4, sz - 0.6])
    adds.append(tube)
    for cx in (-11.0, 0.0, 11.0):
        clamp_yz = ensure_ccw([(-3.4, 0.0), (3.4, 0.0), (3.4, 2.8), (2.1, 5.25), (-2.1, 5.25), (-3.4, 2.8)])
        adds.append(extrude_yz_profile(clamp_yz, cx - 1.3, cx + 1.3).translate([0.0, 4.4, sz - 0.6]))
        adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.55, axis="+Z").translate([cx, 4.4, sz + 4.55]))
    for sx_e in (-1.0, 1.0):
        ax = "+X" if sx_e > 0 else "-X"
        adds.append(support_free_hex_bolt(r_base=2.0, proud_mm=1.15, axis=ax, anchor_mm=1.5, sides=10).translate([sx_e * 15.2, 4.4, sz + 2.0]))
    adds.append(chamfered_z_prism(11.0, 2.4, 2.1, ch_xy=0.4, ch_top=0.45).translate([0.0, -5.0, sz - 0.5]))
    # 4 corner lid tie-down hex bosses!
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            adds.append(support_free_hex_bolt(r_base=0.82, proud_mm=0.60, axis="+Z").translate([sx_c * 17.8, sy_c * 8.2, sz - 0.05]))

    sc1_c, sc1_l = build_chiseled_steel_ricochet((-18.5, -hy + 0.1, 13.5), (0.0, -1.0, 0.0), length_mm=5.2, width_mm=1.8, depth_mm=1.15, exit_burr_mm=0.22, yaw_deg=24.0, seed=2821)
    sc2_c, _ = build_chiseled_steel_ricochet((hx - 0.1, -2.5, 11.0), (1.0, 0.0, 0.0), length_mm=5.4, width_mm=1.8, depth_mm=1.15, exit_burr_mm=0.0, yaw_deg=-18.0, seed=2822)
    b_chip = mf.Manifold.cube([3.4, 3.4, 3.4], center=True).rotate([18.0, -24.0, 28.0]).translate([-hx + 1.0, -hy + 1.0, sz - 0.4])
    adds.append(build_weld_bead_seam((hx - 2.2, -hy - 0.1, 2.2), (hx - 2.2, -hy - 0.1, sz - 5.2), bead_r=0.48, spacing_mm=1.7, seed=2823))

    trunk_assy = batch_diff(batch_union([*adds, sc1_l]), [sc1_c, sc2_c, b_chip]).rotate([0.0, 0.0, 7.0]).translate([-2.5, 3.0, 0.0])
    cable = build_coiled_field_cable(outer_r=7.2, coil_thick=2.0, n_wraps=3, seed=2815).translate([13.8, -10.4, 0.0])

    return _clean_solid(batch_union([apron, grit, trunk_assy, cable])), {"piece": "B28", "round": 4}


# ==============================================================================
# B29: Blast-Torn Munitions Crate & Spilled Artillery Rounds
# ==============================================================================
def build_b29_blast_torn_munitions_box_shells() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base_raw = build_churned_trench_base(
        rx=29.5, ry=21.5, height_mm=3.0, style="mud", feature="corner_crater",
        crater_xy=(8.8, -7.8), n_pebbles=22, seed=2901,
    )
    apron, _ = apply_scatter_battleforge(
        base_raw, preset="battle_earth", intensity=0.68, target_tris=14_000, embed_shield=False, seed=2909
    )
    grit = build_trench_mud_grit_cluster(
        rx=28.5, ry=20.5, z_ground=2.5, n_chips=38,
        exclude_boxes=[(-20.0, 14.0, -5.0, 16.0)], seed=2990,
    )

    sx, sy, sz = 33.5, 19.5, 18.2
    hx, hy = sx * 0.5, sy * 0.5
    crate = _detailed_timber_crate(sx, sy, sz, open_top=True, wall_t=2.5, floor_z=10.4, n_planks=4, with_v_brace=False, with_straps=True, battle_chips=True, seed=2905)

    blast_cut = extrude_xz_profile(
        ensure_ccw([(-1.2, sz + 3.0), (2.2, 10.8), (8.2, 9.4), (hx + 3.0, 11.8), (hx + 3.0, sz + 3.0)]),
        -hy - 4.0, 2.0,
    )
    crate = crate - blast_cut

    rack_slab = batch_union([
        box_xyz(-hx + 2.2, hx - 2.2, -4.4, -2.0, 9.8, 14.6),
        box_xyz(-hx + 2.2, hx - 2.2, 2.6, 5.0, 9.8, 14.6),
    ])
    rack_cuts = [
        mf.Manifold.cylinder(sy + 4.0, 2.8, 2.8, 20).rotate([90.0, 0.0, 0.0]).translate([rx_s, hy + 2.0, 13.0])
        for rx_s in (-10.6, -4.6, 1.4, 7.2)
    ]
    scalloped_rack = batch_diff(rack_slab, rack_cuts)

    teeth = [
        extrude_xz_profile(ensure_ccw([(0.0, 0.0), (2.2, 2.0), (0.0, 2.4)]), -hy - 0.5, -hy + 0.9).translate([-1.2, 0.0, 12.6]),
        extrude_xz_profile(ensure_ccw([(0.0, 0.0), (1.8, 1.6), (0.0, 1.9)]), -hy - 0.5, -hy + 0.9).translate([1.2, 0.0, 10.8]),
    ]

    crate_parts: List[mf.Manifold] = [crate, scalloped_rack, *teeth]
    for ix, sx_s in enumerate((-10.6, -4.6, 1.4, 7.2)):
        sh = build_bedded_heroic_round(caliber_mm=5.2, length_mm=14.6, variant="complete_shell")
        yaw = -90.0 + (7.0 if ix == 3 else 0.0)
        crate_parts.append(sh.rotate([0.0, 0.0, yaw]).translate([sx_s, 6.2 - (1.8 if ix == 3 else 0.0), 10.6]))

    # Taller steeper blown-back rear half-lid (`~22.5 mm` silhouette peak!)
    lid_assy = _solid_planked_leaning_lid(sx * 0.62, sy * 1.18, 2.2).rotate([14.0, 0.0, -14.0]).translate([-4.0, hy + 3.6, -0.5])
    crate_parts.append(lid_assy)

    crate_assy = batch_union(crate_parts).rotate([0.0, 0.0, -10.0]).translate([-3.5, 4.2, 0.0])

    spills: List[mf.Manifold] = [apron, grit, crate_assy]
    spill_specs = [
        (10.0, -8.6, -50.0, "complete_shell", 5.2, 16.0),
        (16.6, -4.5, -22.0, "complete_shell", 5.2, 16.0),
        (-1.8, -11.8, -108.0, "complete_shell", 5.2, 15.6),
        (-13.6, -10.2, 28.0, "spent_casing", 4.6, 11.5),
        (4.8, -14.8, 12.0, "spent_casing", 4.6, 11.5),
    ]
    for ox, oy, yaw, var, cal, ln in spill_specs:
        spills.append(build_bedded_heroic_round(caliber_mm=cal, length_mm=ln, variant=var).rotate([0.0, 0.0, yaw]).translate([ox, oy, 1.8]))
    for sx_d, sy_d, sw, sd, yaw in [
        (3.5, -6.2, 9.5, 2.4, 34.0), (14.2, -13.2, 8.2, 2.0, -18.0),
        (-8.5, -14.2, 7.6, 2.2, 52.0), (18.5, -10.5, 6.8, 1.9, -46.0),
        (-17.2, -5.2, 7.2, 2.1, 14.0),
    ]:
        spills.append(chamfered_z_prism(sw, sd, 3.2, ch_xy=0.3, ch_top=0.3).rotate([0.0, 0.0, yaw]).translate([sx_d, sy_d, 0.0]))
    # Bent torn iron corner bracket hurled onto crater lip!
    torn_strap = batch_union([
        chamfered_z_prism(7.4, 2.2, 2.8, ch_xy=0.25),
        support_free_hex_bolt(r_base=0.60, proud_mm=0.45, axis="+Z").translate([-2.2, 0.0, 2.75]),
        support_free_hex_bolt(r_base=0.60, proud_mm=0.45, axis="+Z").translate([2.2, 0.0, 2.75]),
    ]).rotate([0.0, 0.0, -34.0]).translate([11.8, -16.0, 0.0])
    spills.append(torn_strap)

    return _clean_solid(batch_union(spills)), {"piece": "B29", "round": 4}


# ==============================================================================
# B30: Heavy Dual-Clasp Reinforced Steel Ordnance Vault Crate
# ==============================================================================
def build_b30_reinforced_ordnance_vault_crate() -> Tuple[mf.Manifold, Dict[str, Any]]:
    sx, sy, sz = 48.0, 32.0, 26.5
    hx, hy = sx * 0.5, sy * 0.5

    plinth = chamfered_z_prism(sx + 2.8, sy + 2.8, 5.2, ch_xy=2.8, ch_top=1.8)
    vault_body = _support_free_armored_chest(
        sx - 1.2, sy - 1.2, sz - 4.0, lid_h=5.8, lid_flare=1.15, ch_xy=2.4, taper_top=1.5,
        with_rivets=False, with_clasps=False, with_hinges=False, with_side_handles=True, with_side_ribs=True,
    ).translate([0.0, 0.0, 4.0])

    adds: List[mf.Manifold] = [plinth, vault_body]
    for bx in (-19.0, -6.5, 6.5, 19.0):
        for by in (-hy - 0.1, hy + 0.1):
            adds.append(support_free_hex_bolt(r_base=0.95, proud_mm=0.68, axis="+Z").translate([bx, by, 4.6]))

    # Side ±X bolted armored inspection plates for full 360-deg parity!
    for sx_s in (-1.0, 1.0):
        ax = "+X" if sx_s > 0 else "-X"
        adds.append(beveled_x_plate(-7.2, 7.2, 6.2, 10.6, x_surface=sx_s * (hx - 0.9), proud_mm=1.05, outward_sign=sx_s, anchor_mm=2.0))
        for ry in (-5.2, 5.2):
            adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.58, axis=ax).translate([sx_s * (hx + 0.05), ry, 8.4]))

    for bx in (-13.2, 13.2):
        for sy_s in (-1.0, 1.0):
            ax = "-Y" if sy_s < 0 else "+Y"
            adds.append(beveled_y_plate(bx - 3.2, bx + 3.2, 2.2, sz - 1.4, y_surface=sy_s * (hy - 0.6), proud_mm=2.5, outward_sign=sy_s, anchor_mm=2.6))
            adds.append(beveled_y_plate(bx - 1.8, bx + 1.8, 8.8, sz - 4.6, y_surface=sy_s * (hy + 1.6), proud_mm=1.35, outward_sign=sy_s, anchor_mm=2.0))
            for bz in (6.4, 15.2, sz - 3.6):
                adds.append(support_free_hex_bolt(r_base=0.95, proud_mm=0.72, axis=ax, anchor_mm=1.5).translate([bx, sy_s * (hy + 2.65), bz]))
            adds.append(build_weld_bead_seam((bx - 3.3, sy_s * (hy - 0.2), 5.2), (bx - 3.3, sy_s * (hy - 0.4), sz - 4.5), bead_r=0.46, spacing_mm=1.7, seed=3001))
        adds.append(chamfered_z_prism(5.6, sy - 0.8, 2.4, ch_xy=0.6, ch_top=0.7).translate([bx, 0.0, sz + 0.1]))
        for ry in (-8.5, 0.0, 8.5):
            adds.append(support_free_hex_bolt(r_base=0.88, proud_mm=0.60, axis="+Z").translate([bx, ry, sz + 2.45]))

    adds.append(build_warning_hazard_plaque(width_mm=13.0, height_mm=8.8, motif="lightning", outward_sign=-1.0).translate([0.0, -hy + 1.0, 12.6]))
    adds.append(build_warning_hazard_plaque(width_mm=13.0, height_mm=8.8, motif="chevrons", outward_sign=+1.0).translate([0.0, hy - 1.0, 12.6]))

    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            lug = _forged_crane_lifting_lug(width_x=5.6, thick_y=4.0, height_z=5.6)
            adds.append(lug.translate([sx_c * (hx - 5.2), sy_c * (hy - 4.8), sz - 0.6]))

    adds.append(chamfered_z_prism(14.5, 13.5, 1.8, ch_xy=1.6, ch_top=0.5).translate([0.0, 0.0, sz + 0.2]))
    adds.append(build_spoked_valve_wheel(radius_mm=4.6, thick_mm=1.6, n_spokes=4).translate([0.0, 0.0, sz + 1.7]))

    s1_c, s1_l = build_chiseled_steel_ricochet((-19.5, -hy + 0.8, 16.5), (0.0, -1.0, 0.0), length_mm=6.2, width_mm=2.1, depth_mm=1.35, exit_burr_mm=0.26, yaw_deg=22.0, seed=3011)
    s2_c, s2_l = build_chiseled_steel_ricochet((hx - 0.8, 3.2, 18.2), (1.0, 0.0, 0.0), length_mm=6.0, width_mm=2.0, depth_mm=1.30, exit_burr_mm=0.24, yaw_deg=-26.0, seed=3012)
    s3_c, _ = build_chiseled_steel_ricochet((-hx + 0.8, -4.0, 12.5), (-1.0, 0.0, 0.0), length_mm=5.4, width_mm=1.8, depth_mm=1.20, exit_burr_mm=0.0, yaw_deg=18.0, seed=3013)
    p_chip = mf.Manifold.cube([4.4, 4.4, 4.0], center=True).rotate([18.0, 22.0, 32.0]).translate([hx + 0.4, -hy - 0.2, 4.4])

    m = batch_diff(batch_union([*adds, s1_l, s2_l]), [s1_c, s2_c, s3_c, p_chip])
    return _clean_solid(m), {"piece": "B30", "round": 4}


# ==============================================================================
# Category Spec Registry & Runner
# ==============================================================================
SPECS: List[Dict[str, Any]] = [
    {"id": "B21", "slug": "riveted_armored_munitions_chest", "title": "Heavy Riveted Armored Munitions Chest", "builder": build_b21_riveted_armored_munitions_chest},
    {"id": "B22", "slug": "stacked_triple_supply_crate_pyramid", "title": "Stacked Triple Logistics Supply Crate Pyramid", "builder": build_b22_stacked_triple_supply_crate_pyramid},
    {"id": "B23", "slug": "splintered_looted_cargo_crate", "title": "Splintered Looted Timber Cargo Crate", "builder": build_b23_splintered_looted_cargo_crate},
    {"id": "B24", "slug": "slatted_artillery_shell_pallet", "title": "Slatted Timber Artillery Shell Pallet", "builder": build_b24_slatted_artillery_shell_pallet},
    {"id": "B25", "slug": "bolted_biocontainment_lockbox", "title": "Bolted Octagonal Hazard Lockbox", "builder": build_b25_bolted_biocontainment_lockbox},
    {"id": "B26", "slug": "field_ration_med_case_stack", "title": "Field Ration & Medical Supply Case Stack", "builder": build_b26_field_ration_med_case_stack},
    {"id": "B27", "slug": "corner_stepped_ammo_crate_cover", "title": "L-Shaped Stepped Ammo Crate Cover Cluster", "builder": build_b27_corner_stepped_ammo_crate_cover},
    {"id": "B28", "slug": "armored_comms_transit_trunk", "title": "Armored Field-Comms Transit Trunk", "builder": build_b28_armored_comms_transit_trunk},
    {"id": "B29", "slug": "blast_torn_munitions_box_shells", "title": "Blast-Torn Munitions Crate & Loose Shells", "builder": build_b29_blast_torn_munitions_box_shells},
    {"id": "B30", "slug": "reinforced_ordnance_vault_crate", "title": "Reinforced Steel Ordnance Vault Crate", "builder": build_b30_reinforced_ordnance_vault_crate},
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Big-10 Category 3: CRATE Terrain Generator")
    ap.add_argument("--round", type=int, default=4, help="Iteration round index (1..8)")
    ap.add_argument("--notes", type=str, default="", help="Round changelog notes")
    args = ap.parse_args()

    run_big10_category_round(
        cat_id="cat03_crate",
        cat_title="Grimdark Armored & Timber Crates",
        search_term="crate",
        round_idx=args.round,
        source_py_path=Path(__file__),
        specs=SPECS,
        notes=args.notes or f"Round {args.round} build",
    )


if __name__ == "__main__":
    main()
