#!/usr/bin/env python3
"""
CanForge Upcycled-Container & Industrial Terrain Primitives (`cosplaydad.cad.parts.canforge_primitives`)
========================================================================================================
Graduated @CosplayDad3D parametric primitives for upcycling everyday household cylinders
(Caliber-66: US 12 oz Coke / EU 330 ml / 16 oz Monster & Tallboy cans; Caliber-76: Pringles & #300
soup tins) into grimdark 28mm-32mm tabletop terrain:

  - Compliant 12-rib friction bores (`build_compliant_can_bore_with_ribs`, `build_vaulted_cap_bore_cutter`)
  - Universal magnetic CanLock bridge/pipe docking bus (`build_canlock_dock_port`)
  - Support-free rectangular stanchion guardrails (`build_industrial_stanchion_guardrail`),
    split-collar tension clamps (`build_split_clamp_flange_pair`), hold-down cleats
    (`build_bolted_base_anchor_lugs`), spoked turbine hatches (`build_spoked_turbine_hatch`),
    closed 3-hoop safety-cage industrial ladders (`build_support_free_industrial_ladder`),
    pocketed I-beam corbels (`build_corbel_gusset_bracket`), and stepped buttresses
    (`build_stepped_buttress_pier`).

Zero imports from `labs/` or `cosplaydad.labs.autolab` (strict CAD layer purity).
"""

from __future__ import annotations

import math
from typing import List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.scatter_primitives import build_spoked_valve_wheel
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    extrude_xz_profile,
    extrude_yz_profile,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import support_free_hex_bolt

# ==============================================================================
# Core Container Constants (mm)
# ==============================================================================
CAN66_BORE_R = 33.45       # Ø66.9 mm nominal bore (clears 66.04 mm Coke/330ml/Tallboy)
CAN66_RIB_TIP_R = 32.85    # 12 compliant friction crush-ribs grip 65.2-66.6 mm cans firmly
CAN76_BORE_R = 38.45       # Ø76.9 mm nominal bore (clears 76.0-76.2 mm Pringles/#300 Soup)
CAN76_RIB_TIP_R = 37.85    # 12 compliant friction crush-ribs

MAGNET_R = 3.15            # Ø6.3 mm slip fit for 6x2 mm N52 disc magnet
MAGNET_H = 2.35


# ==============================================================================
# 1. Precision Polygons, Lofts & Compliant Container Bore Systems
# ==============================================================================
def regular_polygon_ring(r_circum: float, n_sides: int, z: float, rot_deg: float = 0.0) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.radians(rot_deg)
    return np.stack([r_circum * np.cos(ang), r_circum * np.sin(ang), np.full(n_sides, z)], axis=1)


def octagonal_frustum(
    r_bot: float,
    r_top: float,
    z0: float,
    z1: float,
    rot_deg: float = 22.5,
    n_sides: int = 8,
) -> mf.Manifold:
    return loft_rings_manifold(
        [regular_polygon_ring(r_bot, n_sides, z0, rot_deg), regular_polygon_ring(r_top, n_sides, z1, rot_deg)],
        cap_start=True,
        cap_end=True,
    )


def stepped_octagonal_hull(
    profile_rz: Sequence[Tuple[float, float]],
    rot_deg: float = 22.5,
    n_sides: int = 8,
) -> mf.Manifold:
    return loft_rings_manifold([regular_polygon_ring(r, n_sides, z, rot_deg) for r, z in profile_rz], cap_start=True, cap_end=True)


def stepped_cylinder_hull(profile_rz: Sequence[Tuple[float, float]], segs: int = 48) -> mf.Manifold:
    return loft_rings_manifold([regular_polygon_ring(r, segs, z, 0.0) for r, z in profile_rz], cap_start=True, cap_end=True)


def double_bevel_box(
    dx: float,
    dy: float,
    dz: float,
    ch_bot: float = 1.4,
    ch_top: float = 1.0,
) -> mf.Manifold:
    """Support-free elevated boss/pad centered in XY on [0, dz] with 45-deg bottom & top chamfers."""
    hx, hy = dx * 0.5, dy * 0.5
    cb = min(ch_bot, dz * 0.42, hx * 0.6, hy * 0.6)
    ct = min(ch_top, dz * 0.42, hx * 0.6, hy * 0.6)

    def _rect(ax: float, ay: float, z: float) -> np.ndarray:
        return np.asarray([(-ax, -ay, z), (ax, -ay, z), (ax, ay, z), (-ax, ay, z)], dtype=np.float64)

    return loft_rings_manifold(
        [_rect(hx - cb, hy - cb, 0.0), _rect(hx, hy, cb), _rect(hx, hy, dz - ct), _rect(hx - ct, hy - ct, dz)],
        cap_start=True,
        cap_end=True,
    )


def build_compliant_can_bore_with_ribs(
    bore_r: float,
    rib_tip_r: float,
    z_start: float,
    z_end: float,
    n_ribs: int = 12,
    rib_w_mm: float = 1.6,
    lead_in_z: float = 2.6,
    lead_in_top: bool = True,
    lead_in_bot: bool = False,
) -> Tuple[mf.Manifold, mf.Manifold]:
    pts: List[Tuple[float, float]] = []
    if lead_in_bot:
        pts.append((bore_r + lead_in_z * 0.75, z_start - 0.1))
        pts.append((bore_r, z_start + lead_in_z))
    else:
        pts.append((bore_r, z_start - 0.1))
    if lead_in_top:
        pts.append((bore_r, z_end - lead_in_z))
        pts.append((bore_r + lead_in_z * 0.75, z_end + 0.1))
    else:
        pts.append((bore_r, z_end + 0.1))
    cutter = stepped_cylinder_hull(pts, segs=64)

    rib_z0 = z_start + (lead_in_z + 0.6 if lead_in_bot else 0.8)
    rib_z1 = z_end - (lead_in_z + 0.6 if lead_in_top else 0.8)
    ribs: List[mf.Manifold] = []
    if rib_z1 - rib_z0 > 4.0:
        taper = min(2.2, (rib_z1 - rib_z0) * 0.22)
        rx_out = bore_r + 1.2
        rx_in = rib_tip_r
        hw = rib_w_mm * 0.5

        def _rib_ring(r_inner: float, z_v: float) -> np.ndarray:
            return np.asarray([
                (rx_out, -hw, z_v),
                (rx_out, hw, z_v),
                (r_inner, hw * 0.38, z_v),
                (r_inner, -hw * 0.38, z_v),
            ], dtype=np.float64)

        base_rib = loft_rings_manifold([
            _rib_ring(bore_r + 0.05, rib_z0),
            _rib_ring(rx_in, rib_z0 + taper),
            _rib_ring(rx_in, rib_z1 - taper),
            _rib_ring(bore_r + 0.05, rib_z1),
        ], cap_start=True, cap_end=True)

        for i in range(n_ribs):
            ribs.append(base_rib.rotate([0.0, 0.0, i * (360.0 / n_ribs) + 15.0]))

    return cutter, batch_union(ribs) if ribs else mf.Manifold()


def build_vaulted_cap_bore_cutter(
    bore_r: float,
    z_skirt_bot: float,
    z_stop_ledge: float,
    z_vault_top: float,
    top_hole_r: float = 9.0,
) -> mf.Manifold:
    """Support-free <= 43 deg vaulted interior cone for Top Crowns (CF02 & CF04)."""
    r_ledge = bore_r - 2.6
    dz = max(2.0, z_vault_top - z_stop_ledge)
    min_r_top = max(top_hole_r, r_ledge - dz * 0.94)
    profile = [
        (bore_r + 1.4, z_skirt_bot - 0.1),
        (bore_r, z_skirt_bot + 2.0),
        (bore_r, z_stop_ledge),
        (r_ledge, z_stop_ledge + 2.8),
        (min_r_top, z_vault_top + 0.2),
    ]
    return stepped_cylinder_hull(profile, segs=64)


# ==============================================================================
# 2. Bolted Armor Patches, Collar Clamps, Hold-Down Cleats & Turbine Hatch
# ==============================================================================
def build_bolted_armor_patch(
    width_y: float = 18.0,
    height_z: float = 14.0,
    thick_x: float = 2.0,
    n_bolts_y: int = 3,
    n_bolts_z: int = 2,
) -> mf.Manifold:
    """Chamfered bolted steel armor patch plate facing +X (45-deg bottom/top bevels -> 0% overhang)."""
    ch = min(1.5, thick_x * 0.72)
    pts_xz = [(-1.5, 0.0), (thick_x - ch, 0.0), (thick_x, ch), (thick_x, height_z - ch), (thick_x - ch, height_z), (-1.5, height_z)]
    plate = extrude_xz_profile(pts_xz, -width_y * 0.5, width_y * 0.5)
    inner = box_xyz(thick_x - 0.85, thick_x + 1.0, -width_y * 0.5 + 3.0, width_y * 0.5 - 3.0, 2.8, height_z - 2.8)
    plate = plate - inner

    adds: List[mf.Manifold] = [plate]
    b = support_free_hex_bolt(r_base=0.95, proud_mm=0.85, axis="+X")
    ys = np.linspace(-width_y * 0.5 + 1.6, width_y * 0.5 - 1.6, max(2, n_bolts_y))
    zs = np.linspace(1.7, height_z - 1.7, max(2, n_bolts_z))
    for by in ys:
        for bz in zs:
            adds.append(b.translate([thick_x, float(by), float(bz)]))
    return batch_union(adds)


def build_collar_locking_lugs(
    r_inner: float,
    r_outer: float,
    z_base: float,
    height_z: float = 4.2,
    n_lugs: int = 8,
    lug_w_mm: float = 8.5,
    rot_offset_deg: float = 22.5,
) -> mf.Manifold:
    adds: List[mf.Manifold] = []
    dr = max(2.0, r_outer - r_inner)
    lug_proto = chamfered_z_prism(dr + 1.6, lug_w_mm, height_z, ch_xy=1.0, ch_top=0.9).translate([r_inner + dr * 0.5, 0.0, z_base])
    bolt_proto = support_free_hex_bolt(r_base=1.15, proud_mm=0.95, axis="+Z").translate([r_inner + dr * 0.55, 0.0, z_base + height_z - 0.1])
    for i in range(n_lugs):
        ang = i * (360.0 / n_lugs) + rot_offset_deg
        adds.append(lug_proto.rotate([0.0, 0.0, ang]))
        adds.append(bolt_proto.rotate([0.0, 0.0, ang]))
    return batch_union(adds)


def build_bolted_base_anchor_lugs(
    r_skirt: float,
    n_lugs: int = 8,
    lug_len: float = 6.5,
    lug_w: float = 9.0,
    lug_h: float = 5.4,
    rot_offset_deg: float = 22.5,
) -> mf.Manifold:
    """Radial bolted pressure-vessel hold-down anchor cleats grounded flat on Z=0 (for CF10/CF01/CF03)."""
    adds: List[mf.Manifold] = []
    lug = chamfered_z_prism(lug_len + 2.5, lug_w, lug_h, ch_xy=1.2, ch_top=1.0).translate([r_skirt + lug_len * 0.5 - 1.2, 0.0, 0.0])
    # Central stiffening rib rising cleanly back into the skirt
    rib = extrude_xz_profile(
        [(r_skirt - 2.0, 0.0), (r_skirt + lug_len - 1.0, 0.0), (r_skirt + lug_len - 2.2, lug_h + 1.2), (r_skirt - 2.0, lug_h + 4.5)],
        -1.5, 1.5,
    )
    bolt = support_free_hex_bolt(r_base=1.2, proud_mm=0.95, axis="+Z").translate([r_skirt + lug_len * 0.55, 0.0, lug_h - 0.1])
    unit = batch_union([lug, rib, bolt])
    for i in range(n_lugs):
        adds.append(unit.rotate([0.0, 0.0, i * (360.0 / n_lugs) + rot_offset_deg]))
    return batch_union(adds)


def build_split_clamp_flange_pair(
    r_collar: float,
    z_bot: float,
    height_z: float = 8.5,
    angles_deg: Sequence[float] = (45.0, 225.0),
) -> mf.Manifold:
    """Authentic bolted industrial split-collar tension clamp flanges (45-deg bottom taper -> 0% overhang!)."""
    adds: List[mf.Manifold] = []
    for ang in angles_deg:
        # Twin parallel clamp ears separated by a 1.6 mm tension split gap + cross-bolt heads!
        ear_a = double_bevel_box(6.2, 3.4, height_z, ch_bot=1.8, ch_top=1.0).translate([r_collar + 2.0, -2.5, z_bot])
        ear_b = double_bevel_box(6.2, 3.4, height_z, ch_bot=1.8, ch_top=1.0).translate([r_collar + 2.0, 2.5, z_bot])
        bolt_a = support_free_hex_bolt(r_base=1.15, proud_mm=1.0, axis="+Y").translate([r_collar + 2.8, 4.2, z_bot + height_z * 0.5])
        bolt_b = support_free_hex_bolt(r_base=1.15, proud_mm=1.0, axis="-Y").translate([r_collar + 2.8, -4.2, z_bot + height_z * 0.5])
        adds.append(batch_union([ear_a, ear_b, bolt_a, bolt_b]).rotate([0.0, 0.0, ang]))
    return batch_union(adds)


def build_spoked_turbine_hatch(
    r_outer: float = 23.0,
    r_hole: float = 10.5,
    z_deck: float = 35.0,
    n_spokes: int = 8,
    with_center_hub: bool = False,
) -> mf.Manifold:
    """Detailed armored radial turbine/hatch medallion replacing plain center donuts on CF02, CF04, CF10."""
    adds: List[mf.Manifold] = []
    bezel = stepped_cylinder_hull([
        (r_outer + 1.2, z_deck - 0.6),
        (r_outer + 0.8, z_deck + 2.4),
        (r_outer - 1.2, z_deck + 3.6),
        (r_outer - 3.6, z_deck + 3.6),
    ], segs=36)
    inner_cut = mf.Manifold.cylinder(6.0, r_outer - 4.2, r_outer - 4.2, 36).translate([0.0, 0.0, z_deck - 1.0])
    adds.append(bezel - inner_cut)

    inner_ring = stepped_cylinder_hull([
        (r_hole + 4.0, z_deck - 0.5),
        (r_hole + 3.8, z_deck + 2.8),
        (r_hole + 2.4, z_deck + 3.8),
    ], segs=32) - mf.Manifold.cylinder(6.0, r_hole, r_hole, 32).translate([0.0, 0.0, z_deck - 1.0])
    adds.append(inner_ring)

    span_r = (r_outer - 2.6) - (r_hole + 2.0)
    mid_r = 0.5 * ((r_outer - 2.6) + (r_hole + 2.0))
    for i in range(n_spokes):
        ang = i * (360.0 / n_spokes)
        adds.append(chamfered_z_prism(span_r + 2.4, 2.8, 2.8, ch_xy=0.45, ch_top=0.55).translate([mid_r, 0.0, z_deck + 0.6]).rotate([0.0, 0.0, ang]))
        adds.append(chamfered_z_prism(3.6, 4.6, 4.0, ch_xy=0.6, ch_top=0.6).translate([r_outer - 0.4, 0.0, z_deck - 0.2]).rotate([0.0, 0.0, ang]))

    adds.append(build_radial_rivet_ring(r_outer - 2.2, z_deck + 3.5, n=n_spokes * 2, rivet_r=0.95, rivet_h=0.8, axis="z", rot_offset_deg=180.0 / n_spokes))

    if with_center_hub:
        hub = stepped_cylinder_hull([
            (r_hole + 0.8, z_deck - 0.5),
            (r_hole + 0.5, z_deck + 2.6),
            (r_hole - 1.2, z_deck + 3.8),
        ], segs=24)
        adds.append(hub)
        adds.append(build_radial_rivet_ring(r_hole - 2.4, z_deck + 3.7, n=6, rivet_r=0.85, rivet_h=0.7, axis="z"))

    return batch_union(adds)


# ==============================================================================
# 3. Heavy Stepped Buttresses & Deeply Pocketed I-Beam Corbel Brackets
# ==============================================================================
def build_stepped_buttress_pier(
    depth_x: float = 24.0,
    width_y: float = 17.0,
    height_z: float = 35.0,
    top_depth_x: float = 9.0,
) -> mf.Manifold:
    pts_xz = [
        (-5.0, 0.0),
        (depth_x, 0.0),
        (depth_x, height_z * 0.24),
        (depth_x * 0.80, height_z * 0.34),
        (depth_x * 0.76, height_z * 0.56),
        (depth_x * 0.54, height_z * 0.68),
        (top_depth_x + 2.4, height_z * 0.90),
        (top_depth_x, height_z),
        (-5.0, height_z),
    ]
    core = extrude_xz_profile(pts_xz, -width_y * 0.5, width_y * 0.5)

    pocket_pts = [
        (3.5, height_z * 0.16),
        (depth_x * 0.70, height_z * 0.16),
        (depth_x * 0.54, height_z * 0.50),
        (top_depth_x * 0.75 + 2.0, height_z * 0.74),
        (3.5, height_z * 0.64),
    ]
    p_left = extrude_xz_profile(pocket_pts, width_y * 0.5 - 2.8, width_y * 0.5 + 1.0)
    p_right = extrude_xz_profile(pocket_pts, -width_y * 0.5 - 1.0, -width_y * 0.5 + 2.8)
    core = batch_diff(core, [p_left, p_right])

    spine_pts = [
        (-2.0, 0.0),
        (depth_x + 2.4, 0.0),
        (depth_x + 2.0, height_z * 0.22),
        (depth_x * 0.82 + 2.0, height_z * 0.36),
        (depth_x * 0.78 + 1.6, height_z * 0.55),
        (top_depth_x + 2.0, height_z * 0.92),
        (top_depth_x - 0.6, height_z + 1.0),
        (-2.0, height_z + 1.0),
    ]
    spine = extrude_xz_profile(spine_pts, -width_y * 0.24, width_y * 0.24)
    toe = chamfered_z_prism(depth_x + 6.5, width_y + 4.4, 5.2, ch_xy=1.8, ch_top=1.4).translate([depth_x * 0.5 - 1.0, 0.0, 0.0])
    tie_plate = double_bevel_box(depth_x * 0.86, width_y + 2.4, 4.4, ch_bot=1.5, ch_top=1.0).translate([depth_x * 0.42, 0.0, height_z * 0.44])

    parts = [core, spine, toe, tie_plate]
    for sy in (-1.0, 1.0):
        ax = "+Y" if sy > 0 else "-Y"
        for bx, bz in [
            (depth_x * 0.86, height_z * 0.12),
            (depth_x * 0.68, height_z * 0.46),
            (top_depth_x * 0.85, height_z * 0.84),
        ]:
            parts.append(support_free_hex_bolt(r_base=1.4, proud_mm=1.1, axis=ax).translate([bx, sy * (width_y * 0.5), bz]))
        parts.append(support_free_hex_bolt(r_base=1.35, proud_mm=1.1, axis="+Z").translate([depth_x + 0.5, sy * (width_y * 0.42), 5.1]))

    return slice_above_z(batch_union(parts), 0.0)


def build_corbel_gusset_bracket(
    r_inner: float,
    r_outer: float,
    z_bot: float,
    z_top: float,
    thickness_y: float = 6.2,
    open_truss: bool = True,
) -> mf.Manifold:
    """
    v4 Deeply pocketed / open-truss I-beam corbel bracket (`<= 43 deg` underside, blunted outer nose,
    deeply recessed I-beam web channels for dramatic shadow lines, & side bolt heads!).
    """
    dr = max(1.0, r_outer - r_inner)
    eff_z_bot = min(z_bot, z_top - dr / 0.90 - 2.4)

    # Blunted, chamfered outer nose (avoids fragile sharp outer tip!)
    flange_pts = [
        (r_inner - 2.5, eff_z_bot),
        (r_inner + 2.6, eff_z_bot),
        (r_outer - 1.2, z_top - 4.2),
        (r_outer, z_top - 2.4),
        (r_outer, z_top),
        (r_inner - 2.5, z_top),
    ]
    body = extrude_xz_profile(flange_pts, -thickness_y * 0.5, thickness_y * 0.5)

    span_r = r_outer - r_inner
    span_z = z_top - eff_z_bot
    if span_r >= 10.5 and span_z >= 14.0:
        x_lo = r_inner + 3.2
        x_hi = r_outer - 4.8
        if x_hi - x_lo >= 4.5:
            x_mid = 0.5 * (x_lo + x_hi)
            half_w = 0.5 * (x_hi - x_lo)
            z_apex = z_top - 3.4
            z_shoulder = z_apex - half_w * 1.06
            z_low = eff_z_bot + 6.8
            if z_shoulder > z_low + 1.8:
                peaked_pts = [(x_lo, z_low), (x_hi, z_shoulder), (x_mid, z_apex), (x_lo, z_shoulder)]
                if open_truss and span_r >= 16.0:
                    body = body - extrude_xz_profile(peaked_pts, -thickness_y * 0.65, thickness_y * 0.65)
                else:
                    # Deep 2.0 mm I-beam web recess on BOTH sides!
                    p1 = extrude_xz_profile(peaked_pts, thickness_y * 0.5 - 2.0, thickness_y * 0.5 + 1.0)
                    p2 = extrude_xz_profile(peaked_pts, -thickness_y * 0.5 - 1.0, -thickness_y * 0.5 + 2.0)
                    body = batch_diff(body, [p1, p2])

    adds = [body]
    for sy in (-1.0, 1.0):
        ax = "+Y" if sy > 0 else "-Y"
        adds.append(support_free_hex_bolt(r_base=1.1, proud_mm=0.85, axis=ax).translate([r_outer - 2.8, sy * (thickness_y * 0.5), z_top - 2.0]))
    return batch_union(adds)


# ==============================================================================
# 4. Recessed Armored Louver Vents & Smooth 20-Seg 90° Flanged Elbow Pipes
# ==============================================================================
def build_recessed_louver_panel(
    width_y: float = 16.0,
    height_z: float = 12.0,
    depth_x: float = 4.2,
    n_slats: int = 4,
) -> mf.Manifold:
    frame = double_bevel_box(depth_x, width_y, height_z, ch_bot=1.3, ch_top=1.0).translate([depth_x * 0.5, 0.0, 0.0])
    bay = box_xyz(depth_x - 2.8, depth_x + 1.0, -width_y * 0.5 + 2.4, width_y * 0.5 - 2.4, 2.2, height_z - 2.2)
    frame = frame - bay

    adds: List[mf.Manifold] = [frame]
    usable_h = height_z - 5.2
    step = usable_h / max(1, n_slats)
    for i in range(n_slats):
        zl = 2.6 + i * step
        slat_xz = [
            (depth_x - 3.0, zl),
            (depth_x - 0.3, zl),
            (depth_x - 0.3, zl + step * 0.42),
            (depth_x - 2.4, zl + step * 0.85),
            (depth_x - 3.0, zl + step * 0.85),
        ]
        adds.append(extrude_xz_profile(slat_xz, -width_y * 0.5 + 2.2, width_y * 0.5 - 2.2))

    b = support_free_hex_bolt(r_base=0.95, proud_mm=0.8, axis="+X")
    for sy in (-1.0, 1.0):
        for bz in (1.4, height_z - 1.4):
            adds.append(b.translate([depth_x, sy * (width_y * 0.5 - 1.4), bz]))
    return batch_union(adds)


def build_90deg_flanged_elbow_pipe(
    bend_r: float = 14.0,
    pipe_r: float = 4.6,
    z_center: float = 16.0,
    straight_a: float = 6.0,
    straight_b: float = 6.0,
    grounded_to_z0: bool = True,
) -> mf.Manifold:
    n_seg = 20
    pts: List[Tuple[float, float, float]] = [(0.0, 0.0, 0.0), (straight_a, 0.0, 0.0)]
    cx, cy = straight_a, bend_r
    for i in range(1, n_seg + 1):
        t = i / n_seg
        phi = -math.pi * 0.5 + t * math.pi * 0.5
        pts.append((cx + bend_r * math.cos(phi), cy + bend_r * math.sin(phi), phi + math.pi * 0.5))
    pts.append((cx + bend_r, cy + straight_b, math.pi * 0.5))

    ring_ang = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False) + math.pi / 16.0
    rings: List[np.ndarray] = []
    for px, py, tang in pts:
        nx, ny = -math.sin(tang), math.cos(tang)
        ring = np.zeros((16, 3), dtype=np.float64)
        for k, a in enumerate(ring_ang):
            ca, sa = math.cos(float(a)), math.sin(float(a))
            ring[k, 0] = px + pipe_r * ca * nx
            ring[k, 1] = py + pipe_r * ca * ny
            ring[k, 2] = z_center + pipe_r * sa
        rings.append(ring)

    pipe = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    adds: List[mf.Manifold] = [pipe]

    for idx_f in (1, len(pts) // 2, len(pts) - 2):
        px, py, tang = pts[idx_f]
        fl = mf.Manifold.cylinder(3.4, pipe_r + 2.3, pipe_r + 2.3, 8).rotate([0.0, 90.0, 0.0]).translate([-1.7, 0.0, 0.0])
        adds.append(fl.rotate([0.0, 0.0, math.degrees(tang)]).translate([px, py, z_center]))

    if grounded_to_z0 and z_center > 2.0:
        half_w = pipe_r * 0.54
        top_w = pipe_r * 0.94
        z_mid = max(0.0, z_center - pipe_r * 0.92)
        z_grip = z_center - pipe_r * 0.12
        outer_base, inner_base, outer_top, inner_top = [], [], [], []
        for px, py, tang in pts:
            nx, ny = -math.sin(tang), math.cos(tang)
            outer_base.append((px + half_w * nx, py + half_w * ny))
            inner_base.append((px - half_w * nx, py - half_w * ny))
            outer_top.append((px + top_w * nx, py + top_w * ny))
            inner_top.append((px - top_w * nx, py - top_w * ny))
        poly_base = outer_base + list(reversed(inner_base))
        poly_top = outer_top + list(reversed(inner_top))
        adds.append(loft_rings_manifold([
            np.asarray([(x, y, 0.0) for x, y in poly_base], dtype=np.float64),
            np.asarray([(x, y, z_mid) for x, y in poly_base], dtype=np.float64),
            np.asarray([(x, y, z_grip) for x, y in poly_top], dtype=np.float64),
        ], cap_start=True, cap_end=True))

    return slice_above_z(batch_union(adds), 0.0)


# ==============================================================================
# 5. Universal CanLock Bridge/Pipe Docking Bus
# ==============================================================================
def build_canlock_dock_port(
    r_mount: float,
    z_deck: float,
    z_support_bot: float,
    port_w: float = 30.0,
    protrusion: float = 10.5,
) -> Tuple[mf.Manifold, mf.Manifold]:
    dz_needed = protrusion / 0.88 + 5.5
    z0 = min(z_support_bot, z_deck - dz_needed)
    pts_xz = [
        (r_mount - 4.5, z0),
        (r_mount + 1.0, z0),
        (r_mount + protrusion, z_deck - 5.8),
        (r_mount + protrusion, z_deck),
        (r_mount - 4.5, z_deck),
    ]
    body = extrude_xz_profile(pts_xz, -port_w * 0.5, port_w * 0.5)

    adds: List[mf.Manifold] = [body]
    for sy in (-1.0, 1.0):
        g_pts = [
            (r_mount - 3.5, z0 - 4.0),
            (r_mount + 1.5, z0 - 4.0),
            (r_mount + protrusion - 0.8, z_deck - 5.2),
            (r_mount + protrusion - 0.8, z_deck - 1.0),
            (r_mount - 3.5, z_deck - 1.0),
        ]
        adds.append(extrude_xz_profile(g_pts, sy * (port_w * 0.5 - 3.6) if sy > 0 else -port_w * 0.5, sy * port_w * 0.5 if sy > 0 else -(port_w * 0.5 - 3.6)))
        ear = chamfered_z_prism(protrusion + 2.0, 4.4, 5.2, ch_xy=0.7, ch_top=0.8).translate([r_mount + protrusion * 0.45, sy * (port_w * 0.5 - 2.2), z_deck - 0.5])
        adds.append(ear)
        ax = "+Y" if sy > 0 else "-Y"
        adds.append(support_free_hex_bolt(r_base=1.1, proud_mm=0.9, axis=ax).translate([r_mount + protrusion * 0.55, sy * (port_w * 0.5), z_deck - 2.5]))

    slot_cut = box_xyz(r_mount + 1.2, r_mount + protrusion + 1.5, -8.2, 8.2, z_deck - 2.6, z_deck + 1.2)
    mag_cut = mf.Manifold.cylinder(MAGNET_H + 0.6, MAGNET_R, MAGNET_R, 32).translate([r_mount + protrusion * 0.52, 0.0, z_deck - 2.6 - MAGNET_H])
    return batch_union(adds), batch_union([slot_cut, mag_cut])


# ==============================================================================
# 6. Diamond Tread, Rivet Rings & v4 RECTANGULAR Industrial Stanchion Guardrails!
# ==============================================================================
def build_diamond_tread_plate_rect(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_top: float,
    pitch: float = 6.8,
    rib_h: float = 0.68,
    rib_w: float = 1.1,
) -> mf.Manifold:
    dx, dy = x1 - x0, y1 - y0
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    span = math.hypot(dx, dy) + pitch * 2.0
    n = int(span / pitch) + 2
    bars: List[mf.Manifold] = []
    bar_proto = chamfered_z_prism(span, rib_w, rib_h + 0.4, ch_xy=0.0, ch_top=0.35).translate([0.0, 0.0, z_top - 0.4])
    for ang in (45.0, -45.0):
        ca, sa = math.cos(math.radians(ang + 90.0)), math.sin(math.radians(ang + 90.0))
        b_rot = bar_proto.rotate([0.0, 0.0, ang])
        for i in range(-n // 2, n // 2 + 1):
            off = i * pitch
            bars.append(b_rot.translate([cx + ca * off, cy + sa * off, 0.0]))
    grid = batch_union(bars)
    clip = box_xyz(x0, x1, y0, y1, z_top - 1.0, z_top + rib_h + 1.0)
    return grid ^ clip


def build_diamond_tread_annulus(
    r_inner: float,
    r_outer: float,
    z_top: float,
    pitch: float = 6.8,
    rib_h: float = 0.68,
) -> mf.Manifold:
    grid = build_diamond_tread_plate_rect(-r_outer, r_outer, -r_outer, r_outer, z_top, pitch=pitch, rib_h=rib_h)
    outer_c = mf.Manifold.cylinder(rib_h + 2.0, r_outer, r_outer, 48).translate([0.0, 0.0, z_top - 1.0])
    inner_c = mf.Manifold.cylinder(rib_h + 2.4, r_inner, r_inner, 48).translate([0.0, 0.0, z_top - 1.2])
    return grid ^ (outer_c - inner_c)


def build_radial_rivet_ring(
    r: float,
    z: float,
    n: int = 24,
    rivet_r: float = 1.25,
    rivet_h: float = 1.0,
    axis: str = "z",
    rot_offset_deg: float = 0.0,
) -> mf.Manifold:
    rivets: List[mf.Manifold] = []
    if axis == "z":
        proto = support_free_hex_bolt(r_base=rivet_r, proud_mm=rivet_h, axis="+Z")
        for i in range(n):
            a = math.radians(i * (360.0 / n) + rot_offset_deg)
            rivets.append(proto.translate([r * math.cos(a), r * math.sin(a), z]))
    else:
        proto = support_free_hex_bolt(r_base=rivet_r, proud_mm=rivet_h, axis="+X")
        for i in range(n):
            deg = i * (360.0 / n) + rot_offset_deg
            a = math.radians(deg)
            rivets.append(proto.rotate([0.0, 0.0, deg]).translate([r * math.cos(a), r * math.sin(a), z]))
    return batch_union(rivets)


def build_industrial_stanchion_guardrail(
    p0_xy: Tuple[float, float],
    p1_xy: Tuple[float, float],
    z_base: float,
    height_z: float = 13.0,
    thick_mm: float = 2.4,
) -> mf.Manifold:
    """
    v4 TRUE RECTANGULAR INDUSTRIAL STANCHION GUARDRAIL (replaces Cycle 3 sawtooth triangles!):
      - Low steel kick-plate toe curb (`2.8 mm`)
      - Slender vertical stanchion posts spaced every ~9.5-11.5 mm
      - Clean rectangular-chamfered open window bays with small `2.2 mm` 45-degree corner knee-gussets
        so the flat top rail micro-bridge is ONLY `~3.8 mm` wide (prints effortlessly on any FDM printer
        with ~0% sag and reads visually as authentic open rectangular pipe-and-stanchion industrial railings!).
    """
    x0, y0 = p0_xy
    x1, y1 = p1_xy
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ang_deg = math.degrees(math.atan2(dy, dx))
    if L < 4.0:
        return mf.Manifold()

    hw = thick_mm * 0.5
    curb_h = 2.8
    top_bar_h = 2.4
    n_sub = max(2, int(round(L / 10.5)))
    sub_L = L / n_sub
    post_w = 2.2

    panel = box_xyz(0.0, L, -hw, hw, -0.5, height_z)
    cuts: List[mf.Manifold] = []
    for k in range(n_sub):
        ax0 = k * sub_L + post_w * 0.5
        ax1 = (k + 1) * sub_L - post_w * 0.5
        w_bay = ax1 - ax0
        if w_bay > 2.2:
            # Clean rectangular industrial stanchion bay with <= 43 deg vaulted top bar (zero overhang!)
            mid_x = 0.5 * (ax0 + ax1)
            half_w = 0.5 * w_bay
            z_apex = height_z - top_bar_h + 0.5
            # Keep vertical side posts straight up to z_shoulder, then 43-deg arch to mid_x -> reads rectangular, prints 0% overhang!
            z_shoulder = max(curb_h + 1.5, z_apex - half_w * 0.96)
            pts_xz = [
                (ax0, curb_h),
                (ax1, curb_h),
                (ax1, z_shoulder),
                (mid_x, z_apex),
                (ax0, z_shoulder),
            ]
            cuts.append(extrude_xz_profile(pts_xz, -hw - 1.5, hw + 1.5))

    rail = batch_diff(panel, cuts)
    adds: List[mf.Manifold] = [rail]
    # Proud chamfered stanchion posts + bolted kick-curb base shoes
    for k in range(n_sub + 1):
        px = k * sub_L
        adds.append(chamfered_z_prism(post_w + 0.5, thick_mm + 0.8, height_z + 0.6, ch_xy=0.35, ch_top=0.45).translate([px, 0.0, -0.5]))
    adds.append(chamfered_z_prism(L + 0.4, thick_mm + 0.8, curb_h + 0.5, ch_xy=0.3, ch_top=0.35).translate([L * 0.5, 0.0, -0.5]))

    bay = batch_union(adds)
    return bay.rotate([0.0, 0.0, ang_deg]).translate([x0, y0, z_base])


# ==============================================================================
# 7. v4 High-Detail Submarine Bulkhead Door & Bold Closed 3-Hoop Cage Ladder
# ==============================================================================
def build_armored_bulkhead_door_module(
    width_y: float = 28.0,
    height_z: float = 36.0,
    depth_x: float = 8.5,
    with_brow_visor: bool = True,
    with_wheel: bool = True,
) -> mf.Manifold:
    """
    v4 High-detail grimdark submarine/industrial blast bulkhead facing +X:
      - Triple-knuckle sculpted barrel hinges + 4 corner locking dog-clamps + 16 dense hex rivets!
      - Multi-panel beveled armored door leaf + central recessed spoked locking wheel!
      - Overhanging 45-degree armored canopy visor hood!
    """
    frame_outer = chamfered_z_prism(depth_x, width_y, height_z, ch_xy=2.6, ch_top=1.6).translate([depth_x * 0.5, 0.0, 0.0])
    frame_step = chamfered_z_prism(depth_x - 2.2, width_y + 3.4, height_z - 1.5, ch_xy=1.4, ch_top=1.1).translate([(depth_x - 2.2) * 0.5, 0.0, 0.0])
    frame = batch_union([frame_outer, frame_step])

    dw = width_y - 7.4
    dh = height_z - 6.2
    cham = 4.8
    pts_yz = [
        (-dw * 0.5, 2.4),
        (dw * 0.5, 2.4),
        (dw * 0.5, dh - cham),
        (dw * 0.5 - cham, dh),
        (-dw * 0.5 + cham, dh),
        (-dw * 0.5, dh - cham),
    ]
    frame = frame - extrude_yz_profile(pts_yz, depth_x - 5.0, depth_x + 2.5)

    adds: List[mf.Manifold] = [frame]
    door_x = depth_x - 5.0

    # Stepped multi-panel armored door leaf with deep horizontal & vertical stiffening coffers!
    adds.append(box_xyz(door_x - 1.2, door_x + 1.4, -dw * 0.47, dw * 0.47, 2.4, dh - 0.5))
    adds.append(double_bevel_box(2.2, dw * 0.72, dh * 0.24, ch_bot=0.9, ch_top=0.9).translate([door_x + 1.6, 0.0, dh * 0.08]))
    adds.append(double_bevel_box(2.2, dw * 0.64, dh * 0.22, ch_bot=0.9, ch_top=0.9).translate([door_x + 1.6, 0.0, dh * 0.68]))
    for z_bar in (dh * 0.34, dh * 0.66):
        bar_pts = [(door_x, z_bar - 1.6), (door_x + 2.9, z_bar - 0.7), (door_x + 2.9, z_bar + 0.7), (door_x, z_bar + 1.6)]
        adds.append(extrude_xz_profile(bar_pts, -dw * 0.44, dw * 0.44))
    adds.append(chamfered_z_prism(2.4, 3.0, dh - 5.2, ch_xy=0.5, ch_top=0.5).translate([door_x + 1.4, 0.0, 3.4]))

    # Heavy triple-knuckle barrel hinges on left edge (45-deg bottom taper!)
    for hz in (dh * 0.26, dh * 0.74):
        hinge = stepped_cylinder_hull([
            (0.8, hz - 4.6), (2.7, hz - 2.8), (2.7, hz - 1.4),
            (2.0, hz - 1.0), (2.7, hz - 0.6), (2.7, hz + 0.6),
            (2.0, hz + 1.0), (2.7, hz + 1.4), (2.7, hz + 2.8), (1.0, hz + 4.2),
        ], segs=12)
        adds.append(hinge.translate([depth_x, -dw * 0.5 - 0.9, 0.0]))

    # 4 heavy corner & side locking dog-clamps (both right edge & top-left/bottom-left corners!)
    for lz in (dh * 0.20, dh * 0.42, dh * 0.64, dh * 0.84):
        adds.append(double_bevel_box(3.6, 3.6, 4.0, ch_bot=1.1, ch_top=0.9).translate([depth_x - 0.1, dw * 0.5 + 0.4, lz - 2.0]))

    # Dense perimeter hex rivets around frame jambs & lintel (16 bolts!)
    bolt = support_free_hex_bolt(r_base=1.15, proud_mm=1.0, axis="+X")
    for sy in (-1.0, 1.0):
        for bz in np.linspace(4.0, height_z - 4.2, 7):
            adds.append(bolt.translate([depth_x, sy * (width_y * 0.5 - 1.8), float(bz)]))
    for by in (-width_y * 0.28, 0.0, width_y * 0.28):
        adds.append(bolt.translate([depth_x, by, height_z - 2.6]))

    if with_wheel:
        wz = dh * 0.50
        boss = stepped_cylinder_hull([(2.2, 0.0), (5.2, 2.4), (4.6, 3.6)], segs=16).rotate([0.0, 90.0, 0.0]).translate([door_x + 0.6, 0.0, wz])
        wheel = build_spoked_valve_wheel(radius_mm=6.4, thick_mm=2.4, n_spokes=4).rotate([0.0, 90.0, 0.0]).translate([door_x + 4.0, 0.0, wz])
        w_prop = extrude_xz_profile(
            [(door_x, wz - 9.6), (door_x + 4.4, wz - 5.4), (door_x + 4.4, wz - 3.2), (door_x, wz - 3.2)],
            -1.7, 1.7,
        )
        adds.extend([boss, wheel, w_prop])

    if with_brow_visor:
        visor_pts = [
            (0.0, height_z - 7.5),
            (depth_x, height_z - 7.5),
            (depth_x + 6.5, height_z - 0.8),
            (depth_x + 6.5, height_z + 2.8),
            (depth_x + 2.2, height_z + 4.6),
            (0.0, height_z + 4.6),
        ]
        adds.append(extrude_xz_profile(visor_pts, -width_y * 0.5 - 2.4, width_y * 0.5 + 2.4))
        for sy in (-1.0, 1.0):
            vg = extrude_xz_profile(
                [(depth_x - 1.0, height_z - 12.0), (depth_x + 6.0, height_z - 1.2), (depth_x + 6.0, height_z + 1.8), (depth_x - 1.0, height_z + 1.8)],
                sy * (width_y * 0.5 - 0.5) if sy > 0 else -(width_y * 0.5 + 2.4),
                sy * (width_y * 0.5 + 2.4) if sy > 0 else -(width_y * 0.5 - 0.5),
            )
            adds.append(vg)

    return slice_above_z(batch_union(adds), 0.0)


def build_grounded_side_pipe_stub(
    length_x: float = 18.5,
    pipe_r: float = 5.5,
    z_center: float = 13.0,
) -> mf.Manifold:
    pipe = mf.Manifold.cylinder(length_x, pipe_r, pipe_r, 16).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_center])
    flanges: List[mf.Manifold] = [pipe]
    for fx in (2.8, length_x - 3.0):
        fl = mf.Manifold.cylinder(3.2, pipe_r + 2.8, pipe_r + 2.8, 8).rotate([0.0, 90.0, 0.0]).translate([fx, 0.0, z_center])
        flanges.append(fl)
        for b_ang in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5):
            ba = math.radians(b_ang)
            flanges.append(
                support_free_hex_bolt(r_base=0.88, proud_mm=0.85, axis="+X").translate(
                    [fx + 3.2, (pipe_r + 1.6) * math.cos(ba), z_center + (pipe_r + 1.6) * math.sin(ba)]
                )
            )
    bore = mf.Manifold.cylinder(6.5, pipe_r - 1.9, pipe_r - 1.9, 16).rotate([0.0, 90.0, 0.0]).translate([length_x - 4.8, 0.0, z_center])
    saddle = extrude_xz_profile(
        [(0.0, 0.0), (length_x - 1.0, 0.0), (length_x - 1.0, z_center - pipe_r * 0.35), (0.0, z_center - pipe_r * 0.35)],
        -pipe_r * 0.65, pipe_r * 0.65,
    )
    wing_yz = [
        (-pipe_r * 0.94, z_center - pipe_r * 0.25),
        (pipe_r * 0.94, z_center - pipe_r * 0.25),
        (pipe_r * 0.54, max(0.0, z_center - pipe_r * 0.96)),
        (-pipe_r * 0.54, max(0.0, z_center - pipe_r * 0.96)),
    ]
    wing = extrude_yz_profile(wing_yz, 0.5, length_x - 0.8)
    return slice_above_z(batch_union(flanges + [saddle, wing]) - bore, 0.0)


def build_support_free_industrial_ladder(
    height_z: float = 70.0,
    width_y: float = 17.5,
    rung_pitch: float = 8.2,
    rail_r: float = 2.0,
    with_upper_cage: bool = True,
) -> mf.Manifold:
    """
    v4 BOLD Industrial Cage Ladder with thick closed 3-hoop pitched circular safety cage,
    3 chunky vertical cage guard bars, ribbed grip rungs, and wide diamond-grated mid-landing!
    """
    adds: List[mf.Manifold] = []
    adds.append(box_xyz(-5.0, -1.5, -width_y * 0.5 - 1.4, width_y * 0.5 + 1.4, 0.0, height_z))

    for sy in (-1.0, 1.0):
        ry = sy * (width_y * 0.5 - rail_r)
        adds.append(mf.Manifold.cylinder(height_z + 2.8, rail_r, rail_r, 12).translate([0.6, ry, 0.0]))
        for sz in (3.0, height_z * 0.35, height_z * 0.68, height_z - 4.0):
            adds.append(extrude_xz_profile(
                [(-5.2, max(0.0, sz - 5.2)), (1.4, sz), (1.4, sz + 3.4), (-5.2, sz + 3.4)],
                ry - rail_r * 0.92, ry + rail_r * 0.92,
            ))

    # Crisp diamond-beveled ribbed rungs
    z_r = 5.8
    while z_r <= height_z - 3.2:
        rung = extrude_xz_profile(
            [(-0.9, z_r), (0.6, z_r - 1.4), (2.0, z_r), (2.0, z_r + 1.3), (-0.9, z_r + 1.3)],
            -width_y * 0.5 + 1.4, width_y * 0.5 - 1.4,
        )
        adds.append(rung)
        for sy in (-1.0, 1.0):
            haunch_yz = [
                (sy * (width_y * 0.5 - 1.4), z_r - 4.2),
                (sy * (width_y * 0.5 - 4.8), z_r - 0.8),
                (sy * (width_y * 0.5 - 1.4), z_r - 0.8),
            ]
            adds.append(extrude_yz_profile(haunch_yz, -0.9, 2.0))
        z_r += rung_pitch

    # Bold cantilevered diamond-grated mid-height landing platform (Z = 20 mm)
    land_z = 20.0
    cage_r = width_y * 0.62
    if height_z > 36.0:
        land_deck = extrude_xz_profile(
            [(-4.5, land_z - 12.5), (1.2, land_z - 12.5), (cage_r + 3.2, land_z - 2.5), (cage_r + 3.2, land_z), (-4.5, land_z)],
            -width_y * 0.5 - 1.8, width_y * 0.5 + 1.8,
        )
        tread = build_diamond_tread_plate_rect(1.4, cage_r + 2.4, -width_y * 0.5 - 1.0, width_y * 0.5 + 1.0, land_z, pitch=4.2, rib_h=0.62)
        adds.extend([land_deck, tread])

    # BOLD 3-HOOP CLOSED SAFETY CAGE + 3 thick vertical cage straps rising cleanly from the grated landing!
    if with_upper_cage and height_z >= 52.0:
        for ang_deg in (-52.0, 0.0, 52.0):
            cx = 1.2 + cage_r * math.cos(math.radians(ang_deg))
            cy = cage_r * math.sin(math.radians(ang_deg))
            adds.append(mf.Manifold.cylinder(height_z - land_z + 2.5, 1.65, 1.65, 10).translate([cx, cy, land_z - 2.0]))

        arc_len_half = 0.5 * math.pi * cage_r
        dz_climb = arc_len_half * 0.96
        for hz in (land_z + 19.0, land_z + 34.5, height_z - 0.5):
            n_arc = 16
            for side in (-1.0, 1.0):
                rings: List[np.ndarray] = []
                for k in range(n_arc + 1):
                    t = k / n_arc
                    ang = math.radians(side * 90.0 * (1.0 - t))
                    px = 1.2 + cage_r * math.cos(ang)
                    py = cage_r * math.sin(ang)
                    pz = hz - dz_climb * (1.0 - t)
                    ca, sa = math.cos(ang), math.sin(ang)
                    hr, hv = 1.4, 1.7
                    rings.append(np.asarray([
                        (px, py, pz - hv),
                        (px + hr * ca, py + hr * sa, pz),
                        (px, py, pz + hv),
                        (px - hr * ca, py - hr * sa, pz),
                    ], dtype=np.float64))
                if side < 0:
                    rings = list(reversed(rings))
                adds.append(loft_rings_manifold(rings, cap_start=True, cap_end=True))

    return slice_above_z(batch_union(adds), 0.0)


# ==============================================================================
# 8. Pointed Gothic-Industrial Arch Cutout & Double-Moulded Archivolt Frame
# ==============================================================================
def build_pointed_arch_cutter_x(
    x_min: float,
    x_max: float,
    width_y: float,
    z_bot: float,
    z_spring: float,
    z_apex: float,
) -> mf.Manifold:
    hw = width_y * 0.5
    pts_yz: List[Tuple[float, float]] = [(-hw, z_bot), (hw, z_bot), (hw, z_spring)]
    n_arc = 20
    for i in range(1, n_arc):
        t = i / n_arc
        y = hw * (math.cos(t * math.pi * 0.5) ** 1.18)
        z = z_spring + (z_apex - z_spring) * (math.sin(t * math.pi * 0.5) ** 0.86)
        pts_yz.append((y, z))
    pts_yz.append((0.0, z_apex))
    for i in range(n_arc - 1, 0, -1):
        t = i / n_arc
        y = -hw * (math.cos(t * math.pi * 0.5) ** 1.18)
        z = z_spring + (z_apex - z_spring) * (math.sin(t * math.pi * 0.5) ** 0.86)
        pts_yz.append((y, z))
    pts_yz.append((-hw, z_spring))
    return extrude_yz_profile(pts_yz, x_min, x_max)


def build_gothic_archivolt_frame_x(
    x_inner: float,
    x_outer: float,
    width_y: float,
    z_bot: float,
    z_spring: float,
    z_apex: float,
    trim_w: float = 3.2,
) -> mf.Manifold:
    outer1 = build_pointed_arch_cutter_x(x_inner, x_outer - 1.0, width_y + trim_w * 2.4, z_bot, z_spring, z_apex + trim_w * 1.45)
    outer2 = build_pointed_arch_cutter_x(x_inner, x_outer + 0.6, width_y + trim_w * 1.2, z_bot, z_spring, z_apex + trim_w * 0.72)
    inner = build_pointed_arch_cutter_x(x_inner - 1.0, x_outer + 1.5, width_y, z_bot - 0.5, z_spring, z_apex)
    keystone = double_bevel_box(x_outer - x_inner + 2.2, 5.8, 7.2, ch_bot=1.6, ch_top=1.0).translate([0.5 * (x_inner + x_outer) + 0.6, 0.0, z_apex - 1.0])
    return batch_union([(outer1 - inner), (outer2 - inner), keystone])


__all__ = [
    "CAN66_BORE_R",
    "CAN66_RIB_TIP_R",
    "CAN76_BORE_R",
    "CAN76_RIB_TIP_R",
    "MAGNET_H",
    "MAGNET_R",
    "build_90deg_flanged_elbow_pipe",
    "build_armored_bulkhead_door_module",
    "build_bolted_armor_patch",
    "build_bolted_base_anchor_lugs",
    "build_canlock_dock_port",
    "build_collar_locking_lugs",
    "build_compliant_can_bore_with_ribs",
    "build_corbel_gusset_bracket",
    "build_diamond_tread_annulus",
    "build_diamond_tread_plate_rect",
    "build_gothic_archivolt_frame_x",
    "build_grounded_side_pipe_stub",
    "build_industrial_stanchion_guardrail",
    "build_pointed_arch_cutter_x",
    "build_radial_rivet_ring",
    "build_recessed_louver_panel",
    "build_split_clamp_flange_pair",
    "build_spoked_turbine_hatch",
    "build_stepped_buttress_pier",
    "build_support_free_industrial_ladder",
    "build_vaulted_cap_bore_cutter",
    "double_bevel_box",
    "octagonal_frustum",
    "regular_polygon_ring",
    "stepped_cylinder_hull",
    "stepped_octagonal_hull",
]
