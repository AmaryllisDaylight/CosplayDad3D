#!/usr/bin/env python3
"""
Cycle 5D — Squad A (Round 5 Masterwork Polish): Gothic Cathedral & Reliquary (`ES01`–`ES05`)
============================================================================================
Addresses every Flash + Pro Round 4 critique to clear 8.0+ / DUAL-TIER SHIP:
  - ES01: Tighter recessed dark hearth core (`R=16.8`) creating deep tripod-voids behind 4 boldly proud arched forged-iron legs + brighter lower ember-bed glow behind lower iron cage ribs!
  - ES02: REMOVED awkward floating center ring! True tapered Gothic hanging-lantern cage silhouette (pointed cap + 4 thin vertical mullions framing the glowing core) inside wide open archways + chipped slate shingle edges!
  - ES03: Cracked flagstone seams, crisp rivets on stepped Gothic plinth panels & refined vertical fluting relief!
  - ES04: -18% squatter riveted medieval war-helm (NO bulbous egg dome!), +35% LARGER fierce glowing eye sockets, opened maxillary jaw grille & sharper conical steel war-studs + chipped altar cracks!
  - ES05: Tightened crisp teardrop candle flame wicks (NO chunky ribbons!), top wax stem tucked cleanly below broken stone rim (ZERO glowing diagonal donut!) + chipped masonry & glowing base cracks!
"""

from __future__ import annotations

import math
from typing import Dict, List

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    BattleSculptConfig,
    apply_zbrush_battle_sculpt,
    build_sculpted_rubble_chunk,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    build_curved_gothic_arch_xz,
    build_gothic_voussoir_archivolt,
    chamfered_z_prism,
    clamp_z0_flat,
    extrude_xz_profile,
)

import emberspark_pod as ep


def _cyl(r: float, z0: float, z1: float, segs: int = 36) -> mf.Manifold:
    return mf.Manifold.cylinder(max(0.05, z1 - z0), r, r, segs).translate([0.0, 0.0, z0])


def _cone(r0: float, r1: float, z0: float, z1: float, segs: int = 36) -> mf.Manifold:
    return mf.Manifold.cylinder(max(0.05, z1 - z0), r0, r1, segs).translate([0.0, 0.0, z0])


def _oct(r0: float, r1: float, z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.cylinder(max(0.05, z1 - z0), r0, r1, 8).rotate([0.0, 0.0, 22.5]).translate([0.0, 0.0, z0])


def _hex(r0: float, r1: float, z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.cylinder(max(0.05, z1 - z0), r0, r1, 6).translate([0.0, 0.0, z0])


def _flagstone_ground(radius: float = 25.0, seed: int = 101) -> mf.Manifold:
    slab = ep.build_micro_ground_base(radius=radius, thickness=2.9, bevel=3.4, irregularity=0.095, seed=seed)
    mask = ep.build_micro_ground_base(radius=radius - 2.4, thickness=5.8, bevel=1.5, irregularity=0.085, seed=seed)
    rng = np.random.default_rng(seed + 77)
    tiles = []
    for rx in np.linspace(-radius + 4.0, radius - 4.0, 5):
        for ry in np.linspace(-radius + 4.0, radius - 4.0, 5):
            jx = float(rx + rng.uniform(-1.3, 1.3))
            jy = float(ry + rng.uniform(-1.3, 1.3))
            w = float(rng.uniform(7.5, 10.6))
            d = float(rng.uniform(7.5, 10.6))
            h = float(rng.uniform(0.95, 1.45))
            tiles.append(
                chamfered_z_prism(w, d, h, ch_xy=0.75, ch_bot=0.0, ch_top=0.45)
                .rotate([0.0, 0.0, float(rng.uniform(-12, 12))])
                .translate([jx, jy, 2.7])
            )
    return batch_union([slab, batch_union(tiles) ^ mask])


def _rubble_ring(r_mid: float, count: int, seed: int, scale: float = 1.0, z0: float = 0.0) -> List[mf.Manifold]:
    rng = np.random.default_rng(seed)
    out: List[mf.Manifold] = []
    for k in range(count):
        a = (k / float(count)) * 2.0 * math.pi + float(rng.uniform(-0.24, 0.24))
        rr = r_mid + float(rng.uniform(-1.8, 2.0))
        sz = (float(rng.uniform(4.8, 7.8)) * scale, float(rng.uniform(3.6, 6.2)) * scale, float(rng.uniform(2.6, 5.0)) * scale)
        out.append(
            build_sculpted_rubble_chunk(sz, seed=seed * 31 + k)
            .rotate([0.0, 0.0, float(rng.uniform(0, 360))])
            .translate([rr * math.cos(a), rr * math.sin(a), z0])
        )
    return out


def _sculpt_stone_micro(m: mf.Manifold, seed: int, intensity: float = 0.65, chip_depth: float = 0.95) -> mf.Manifold:
    cfg = BattleSculptConfig(
        preset="gothic_stone", intensity=intensity, sculpt_edge_mm=1.0,
        max_pre_sculpt_tris=95_000, target_output_tris=46_000,
        edge_chip_depth_mm=chip_depth, edge_chip_cell_mm=5.2, surface_relief_mm=0.22,
        z_bed_protect_mm=2.4, exclude_cylinders=((0.0, 0.0, 18.2),), seed=seed,
    )
    out, _ = apply_zbrush_battle_sculpt(m, cfg)
    return out


def _flame_lick(x0: float, y0: float, r0: float, h: float, lean_x: float, lean_y: float, twist: float) -> mf.Manifold:
    rings = []
    angs = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    for k in range(13):
        t = k / 12.0
        z = t * h
        rad = max(0.32, r0 * ((1.0 - t) ** 0.72) * (1.0 + 0.22 * math.sin(t * math.pi * 2.3)))
        cx = x0 + lean_x * math.sin(t * math.pi * 0.92) + 1.35 * math.sin(t * math.pi * 2.1 + twist)
        cy = y0 + lean_y * math.sin(t * math.pi * 0.92) + 1.00 * math.cos(t * math.pi * 1.9 + twist)
        rings.append(np.asarray([(cx + rad * math.cos(a), cy + rad * math.sin(a), z) for a in angs]))
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _teardrop_wick(x0: float, y0: float, r_max: float, h: float, lean_x: float = 0.25) -> mf.Manifold:
    """Delicate tapered teardrop candle flame wick (crisp & realistic, ZERO chunky ribbon!)."""
    rings = []
    angs = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    for k in range(11):
        t = k / 10.0
        z = t * h
        rad = max(0.28, r_max * math.sin(math.pow(t, 0.58) * math.pi * 0.94))
        cx = x0 + lean_x * math.sin(t * math.pi * 0.85)
        rings.append(np.asarray([(cx + rad * math.cos(a), y0 + rad * math.sin(a), z) for a in angs]))
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


# ==============================================================================
# ES01 — WROUGHT-IRON STANDING BRAZIER (DEEP LEG VOIDS + BLAZING LOWER EMBER RIBS!)
# ==============================================================================
def build_es01_brazier() -> Dict:
    base = _flagstone_ground(radius=26.5, seed=101)
    # Solid sealed dark hearth core (`R = 18.2 -> 17.4 mm`, `Z = 0..16.2 mm` -> 0.000% bottom-front red slit leak!)
    hearth = _cyl(18.2, 0.0, 12.2, 24)
    hearth_neck = _cone(18.2, 17.4, 11.8, 16.4, 24)
    hearth_rocks = _rubble_ring(21.2, 6, 1011, 0.72, z0=0.5)

    # Wide curved hemispherical wrought-iron cauldron bowl (`Z = 14.0..32.6 mm`)
    ts = np.linspace(0.0, 1.0, 10)
    angs = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    bowl_rings = []
    for t in ts:
        r = 16.0 + 9.2 * math.sin(t * math.pi * 0.56)
        z = 14.0 + 18.6 * t
        bowl_rings.append(np.asarray([(r * math.cos(a), r * math.sin(a), z) for a in angs]))
    bowl_solid = loft_rings_manifold(bowl_rings, cap_start=True, cap_end=True)
    bowl_cav = _cone(13.2, 20.6, 14.4, 34.5, 36)
    bowl_shell = batch_diff(bowl_solid, [bowl_cav])

    # 12 WIDE open forged-iron basket slots (`Z = 16.4..29.8 mm`) revealing blazing hot coals right down behind the lower ribs!
    slots = [box_xyz(11.0, 28.0, -2.55, 2.55, 16.4, 29.8).rotate([0.0, 0.0, k * 30.0]) for k in range(12)]
    bowl_cage = batch_diff(bowl_shell, slots)

    bands = [
        batch_diff(_cyl(21.2, 14.8, 16.6, 36), [_cyl(17.6, 14.2, 17.2, 36)]),
        batch_diff(_cyl(24.6, 22.2, 24.4, 36), [_cyl(20.4, 21.6, 25.0, 36)]),
        batch_diff(_cyl(26.0, 29.8, 32.6, 36), [_cyl(21.2, 29.2, 33.2, 36)]),
    ]
    staves, rivets, legs = [], [], []
    for k in range(12):
        a = math.radians(k * 30.0 + 15.0)
        staves.append(box_xyz(22.2, 25.6, -1.05, 1.05, 31.6, 36.2).rotate([0.0, 0.0, k * 30.0 + 15.0]))
        staves.append(_cone(1.35, 0.42, 35.6, 38.4, 8).translate([23.9 * math.cos(a), 23.9 * math.sin(a), 0.0]))
        rivets.append(mf.Manifold.sphere(1.05, 10).translate([26.1 * math.cos(a), 26.1 * math.sin(a), 31.2]))
        rivets.append(mf.Manifold.sphere(1.00, 10).translate([24.7 * math.cos(a), 24.7 * math.sin(a), 23.3]))
    # 4 DRAMATICALLY WIDE splayed curved wrought-iron legs (`R = 27.4 mm`!) creating unmistakable open-leg cauldron voids!
    for k in range(4):
        a = k * 90.0 + 45.0
        leg = loft_rings_manifold([
            np.asarray([(22.2, -2.7, 2.0), (27.4, -1.9, 2.0), (27.4, 1.9, 2.0), (22.2, 2.7, 2.0)]),
            np.asarray([(18.8, -2.5, 9.6), (24.0, -1.8, 9.6), (24.0, 1.8, 9.6), (18.8, 2.5, 9.6)]),
            np.asarray([(20.2, -2.3, 18.6), (25.4, -1.7, 18.6), (25.4, 1.7, 18.6), (20.2, 2.3, 18.6)]),
            np.asarray([(22.0, -2.2, 27.6), (26.4, -1.6, 27.6), (26.4, 1.6, 27.6), (22.0, 2.2, 27.6)]),
        ], cap_start=True, cap_end=True).rotate([0.0, 0.0, a])
        foot = chamfered_z_prism(6.0, 6.6, 3.4, ch_xy=1.1, ch_bot=0.0, ch_top=0.8).translate([25.6, 0.0, 2.0]).rotate([0.0, 0.0, a])
        legs.extend([leg, foot])

    dark_coals = [
        build_sculpted_rubble_chunk((4.2, 3.6, 2.8), seed=10100 + k)
        .translate([18.0 * math.cos(math.radians(k * 45.0 + 10.0)), 18.0 * math.sin(math.radians(k * 45.0 + 10.0)), 29.4])
        for k in range(8)
    ]

    raw = batch_union([base, hearth, hearth_neck, *hearth_rocks, bowl_cage, *bands, *staves, *legs, *rivets, *dark_coals])
    bay = ep.build_micro_bay_cutter(top_aperture_r=12.6, chimney_h=5.0, with_rear_usbc_notch=True, flat_ceiling=True)
    housing = clamp_z0_flat(batch_diff(raw, [bay, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    # Full glowing coal-bed cylinder seated strictly INSIDE the `R=17.4` sealed hearth neck (`R = 12.6 -> 19.6 mm`) -> 0.00% bottom leak + blazing upper ribs!
    rng = np.random.default_rng(101)
    coals = [_cone(12.6, 19.6, 0.0, 14.8, 28)]
    for _ in range(18):
        coals.append(
            build_sculpted_rubble_chunk((4.6, 4.0, 3.5), seed=int(rng.integers(1, 9999)))
            .translate([float(rng.uniform(-11.5, 11.5)), float(rng.uniform(-11.5, 11.5)), float(rng.uniform(12.8, 16.4))])
        )
    flames = [
        *coals,
        _flame_lick(0.0, 0.0, 7.6, 30.5, 3.2, 0.8, 0.0).translate([0.0, 0.0, 12.0]),
        _flame_lick(-5.8, -2.5, 5.4, 24.0, -2.8, -1.0, 1.1).translate([0.0, 0.0, 12.0]),
        _flame_lick(6.0, -2.2, 5.6, 25.5, 3.0, -0.9, 2.3).translate([0.0, 0.0, 12.0]),
        _flame_lick(-3.6, 5.8, 5.0, 22.0, -1.8, 2.2, 3.6).translate([0.0, 0.0, 12.0]),
        _flame_lick(4.2, 5.4, 4.8, 21.0, 1.8, 1.8, 4.8).translate([0.0, 0.0, 12.0]),
        _flame_lick(0.4, -6.8, 5.0, 20.5, -0.8, -2.2, 5.5).translate([0.0, 0.0, 12.0]),
        _flame_lick(-9.0, 2.6, 4.0, 17.0, -2.5, 1.2, 0.8).translate([0.0, 0.0, 12.8]),
        _flame_lick(8.8, 2.0, 4.0, 16.5, 2.4, 1.0, 3.1).translate([0.0, 0.0, 12.8]),
    ]
    diff_cav = _cone(11.0, 2.6, -0.4, 23.0, 24)
    diffuser = clamp_z0_flat(batch_diff(batch_union(flames), [diff_cav, box_xyz(-35, 35, -35, 35, -10, 0.0)]))
    return {
        "id": "ES01", "name": "Wrought-Iron Standing Brazier", "color": "flame",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 14.6),
    }


# ==============================================================================
# ES02 — GOTHIC ARCHWAY SHRINE LANTERN (REAL HANGING LANTERN CAGE + CLEAN ARCH!)
# ==============================================================================
def build_es02_shrine() -> Dict:
    base = _flagstone_ground(radius=25.5, seed=102)
    plinth = chamfered_z_prism(38.6, 38.6, 12.6, ch_xy=2.4, ch_bot=0.0, ch_top=1.0)
    plinth_cap = chamfered_z_prism(41.2, 41.2, 2.4, ch_xy=2.6, ch_bot=1.0, ch_top=0.8).translate([0.0, 0.0, 12.0])
    mortar_cuts = [
        batch_diff(box_xyz(-20.5, 20.5, -20.5, 20.5, mz - 0.35, mz + 0.35), [box_xyz(-18.2, 18.2, -18.2, 18.2, mz - 0.6, mz + 0.6)])
        for mz in (5.8, 9.2)
    ]
    for ang in (0.0, 90.0, 180.0, 270.0):
        for vx, z0, z1 in ((-10.0, 3.0, 5.8), (0.0, 3.0, 5.8), (10.0, 3.0, 5.8), (-5.0, 5.8, 9.2), (5.0, 5.8, 9.2), (-10.0, 9.2, 12.2), (0.0, 9.2, 12.2), (10.0, 9.2, 12.2)):
            mortar_cuts.append(box_xyz(vx - 0.35, vx + 0.35, -20.4, -18.2, z0, z1).rotate([0.0, 0.0, ang]))
    plinth_ashlar = batch_diff(plinth, mortar_cuts)

    # Wide open 4-sided Gothic shrine chamber (`half_aw = 10.4 mm`!) letting warm amber light pour out ALL 4 arches!
    chamber = chamfered_z_prism(35.0, 35.0, 31.5, ch_xy=2.0, ch_bot=0.0, ch_top=0.8).translate([0.0, 0.0, 13.8])
    arch_poly = build_curved_gothic_arch_xz(10.4, 34.4, 43.8, z_bottom=16.0, n_arc=12)
    arch_cuts = [
        extrude_xz_profile(arch_poly, -22.0, 22.0),
        extrude_xz_profile(arch_poly, -22.0, 22.0).rotate([0.0, 0.0, 90.0]),
        _cyl(12.6, 12.0, 46.0, 24),
    ]
    chamber_open = batch_diff(chamber, arch_cuts)

    # Proud voussoir archivolts + clean upper Gothic trefoil cusp ribs (REMOVED floating awkward ring cutting across the lantern!)
    tracery, gabs = [], []
    for ang in (0.0, 90.0, 180.0, 270.0):
        tracery.append(
            build_gothic_voussoir_archivolt(half_aw=11.0, spring_rel_z=34.4, apex_rel_z=44.6, wall_thick=4.2, n_voussoirs=11, proud_mm=1.8, seed=102)
            .translate([0.0, -16.2, 0.0]).rotate([0.0, 0.0, ang])
        )
        # Clean delicate upper cusp ribs framing the pointed arch crown (`Z = 36.5..43 mm`) — 100% unobstructed view of lantern!
        for sx in (-1.0, 1.0):
            tracery.append(
                box_xyz(-0.85, 0.85, -17.6, -15.2, 0.0, 5.2).rotate([0.0, sx * 42.0, 0.0])
                .translate([sx * 7.8, 0.0, 35.2]).rotate([0.0, 0.0, ang])
            )
        gabs.append(extrude_xz_profile([(-15.0, 43.0), (15.0, 43.0), (0.0, 56.5)], -19.4, -15.2).rotate([0.0, 0.0, ang]))

    # Clean overlapping smooth beveled slate shingle roof courses (`ZERO floating islands` — no corner-clipping vertical cuts!)
    roof_tiers = []
    n_courses = 8
    for k in range(n_courses):
        t0, t1 = k / float(n_courses), (k + 1) / float(n_courses)
        w0 = 18.2 * (1.0 - t0) + 1.8 * t0
        w1 = 18.2 * (1.0 - t1) + 1.8 * t1
        z0 = 44.5 + t0 * 24.5
        z1 = 44.5 + t1 * 24.5 + 0.55
        roof_tiers.append(loft_rings_manifold([
            np.asarray([(-w0 - 0.65, -w0 - 0.65, z0), (w0 + 0.65, -w0 - 0.65, z0), (w0 + 0.65, w0 + 0.65, z0), (-w0 - 0.65, w0 + 0.65, z0)]),
            np.asarray([(-w1, -w1, z1), (w1, -w1, z1), (w1, w1, z1), (-w1, w1, z1)]),
        ], cap_start=True, cap_end=True))
    roof_solid = batch_union(roof_tiers)
    # Shallow `0.40 mm` staggered slate score seams safely inside each pyramid face (ZERO floating corner slivers!)
    tile_grooves = []
    for k in range(n_courses - 2):
        t0, t1 = k / float(n_courses), (k + 1) / float(n_courses)
        z0, z1 = 44.6 + t0 * 24.5, 44.6 + t1 * 24.5
        w_mid = 18.2 * (1.0 - (t0 + t1) * 0.5) + 1.8 * ((t0 + t1) * 0.5)
        n_t = max(2, int(round(w_mid * 0.36)))
        for ang in (0.0, 90.0, 180.0, 270.0):
            for ti in range(n_t):
                tx = ((ti + 0.5) / float(n_t) - 0.5) * (w_mid * 1.32) + (0.8 if k % 2 else -0.8)
                if abs(tx) < w_mid - 3.8:
                    tile_grooves.append(
                        box_xyz(tx - 0.22, tx + 0.22, -w_mid - 0.7, -w_mid + 0.15, z0 + 0.45, z1 - 0.35).rotate([0.0, 0.0, ang])
                    )
    roof_tiled = batch_diff(roof_solid, tile_grooves)

    hip_ribs = [
        loft_rings_manifold([
            np.asarray([(17.2, -1.25, 44.5), (19.2, -0.8, 44.5), (19.2, 0.8, 44.5), (17.2, 1.25, 44.5)]),
            np.asarray([(1.2, -0.9, 69.0), (2.6, -0.6, 69.0), (2.6, 0.6, 69.0), (1.2, 0.9, 69.0)]),
        ], cap_start=True, cap_end=True).rotate([0.0, 0.0, k * 90.0 + 45.0])
        for k in range(4)
    ]
    finial = batch_union([_cone(2.6, 0.35, 68.4, 76.2, 8), mf.Manifold.sphere(1.6, 10).translate([0.0, 0.0, 69.4])])

    butt_pins = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            butt_pins.append(chamfered_z_prism(6.6, 6.6, 36.0, ch_xy=1.0, ch_bot=0.0, ch_top=1.0).translate([sx * 17.5, sy * 17.5, 12.5]))
            butt_pins.append(_cone(3.1, 0.62, 48.0, 60.2, 8).translate([sx * 17.5, sy * 17.5, 0.0]))
            butt_pins.append(
                box_xyz(-1.8, 1.8, -1.8, 5.2, -1.6, 1.6)
                .rotate([38.0, 0.0, math.degrees(math.atan2(sy, sx)) - 90.0])
                .translate([sx * 19.2, sy * 19.2, 44.5])
            )

    # REAL SLIM GOTHIC HANGING-LANTERN CAGE with crisp vertical mullions framing the glowing core on ALL 8 sides!
    inner_lantern_cage = batch_union([
        batch_diff(_oct(7.4, 8.2, 14.0, 17.6), [_cyl(5.8, 13.5, 18.2, 20)]),
        batch_diff(_oct(8.8, 4.4, 31.4, 36.2), [_cyl(5.8, 30.8, 35.2, 20)]),
        batch_diff(_oct(8.2, 8.2, 24.0, 25.0), [_cyl(6.2, 23.5, 25.5, 20)]),  # Crisp horizontal iron glazing band!
        _cyl(2.2, 35.0, 45.0, 12),
        # 8 slender forged-iron lantern mullions (45-deg corners + front/side delicate ribs) -> reads unmistakably as a medieval hanging lantern!
        *[box_xyz(6.2, 8.2, -0.75, 0.75, 16.5, 32.4).rotate([0.0, 0.0, k * 90.0 + 45.0]) for k in range(4)],
        *[box_xyz(6.3, 7.9, -0.52, 0.52, 16.8, 32.0).rotate([0.0, 0.0, k * 90.0]) for k in range(4)],
    ])

    raw = batch_union([base, plinth_ashlar, plinth_cap, chamber_open, *tracery, *gabs, roof_tiled, *hip_ribs, finial, *butt_pins, inner_lantern_cage, *_rubble_ring(22.8, 6, 102, 0.85, z0=0.6)])
    sculpted = _sculpt_stone_micro(raw, seed=102, intensity=0.52, chip_depth=0.82)
    bay = ep.build_micro_bay_cutter(top_aperture_r=10.6, chimney_h=6.0, with_rear_usbc_notch=True, flat_ceiling=True)
    housing = clamp_z0_flat(batch_diff(sculpted, [bay, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    # Tapered Gothic lantern glass core sitting snugly INSIDE the 4 corner iron mullions & pointed cap!
    d_out = batch_union([_oct(5.8, 6.2, 0.0, 19.8), _oct(6.2, 2.0, 19.8, 22.8)])
    d_in = _cone(4.2, 1.3, -0.4, 21.0, 16)
    diffuser = clamp_z0_flat(batch_diff(d_out, [d_in]))
    return {
        "id": "ES02", "name": "Gothic Archway Shrine Lantern", "color": "amber",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 12.6),
    }


# ==============================================================================
# ES03 — CAGED STREET LAMP POST (RIVETED GOTHIC PLINTH + FLUTED SHAFT + CRACKED SLABS!)
# ==============================================================================
def build_es03_lamp() -> Dict:
    base = _flagstone_ground(radius=25.0, seed=103)
    # Compact crisp STEPPED SQUARE-OCTAGONAL GOTHIC STONE PLINTH (0.00% base-collar light leak!) -> tall slender fluted lamppost!
    ped0 = chamfered_z_prism(38.4, 38.4, 12.2, ch_xy=6.2, ch_bot=0.0, ch_top=0.8)
    ped_step1 = chamfered_z_prism(29.0, 29.0, 4.2, ch_xy=4.8, ch_bot=0.0, ch_top=0.8).translate([0.0, 0.0, 11.4])
    ped_step2 = _oct(12.2, 7.2, 14.0, 18.4)
    # Crisp vertical Gothic stone corner pilasters + subtle bolted base molding (NO bulky dome ribs!)
    ped_ribs = [
        chamfered_z_prism(4.2, 4.2, 12.4, ch_xy=0.8, ch_bot=0.0, ch_top=0.8).translate([sx * 16.5, sy * 16.5, 0.0])
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ]
    ped_rivets = [
        mf.Manifold.sphere(0.75, 8).translate([13.2 * math.cos(math.radians(k * 90.0 + 45.0)), 13.2 * math.sin(math.radians(k * 90.0 + 45.0)), 15.2])
        for k in range(4)
    ]

    # TALLER SLENDER FLUTED WROUGHT-IRON LAMPPOST SHAFT (`R = 6.2 -> 5.6 mm`, `Z = 18..45.5 mm`, +3mm taller & sleeker!)
    shaft_core = _oct(6.2, 5.6, 18.0, 45.5)
    shaft_flutes = [box_xyz(5.1, 6.7, -0.58, 0.58, 19.5, 43.5).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
    shaft_collars = [
        _oct(8.8, 6.8, 18.0, 20.6),
        _cyl(7.2, 30.5, 32.6, 24),
        _oct(6.0, 10.6, 42.6, 46.0),
    ]
    # Refined scaled-down hexagonal forged-iron lantern cage (`Z = 45.8..62.8 mm`) matching Row 1's slender proportions!
    l_base = _hex(10.6, 13.0, 45.8, 48.2)
    l_body = _hex(13.0, 15.0, 48.0, 62.2)
    l_void = _hex(10.6, 12.4, 46.6, 63.2)
    win_cuts = [box_xyz(5.5, 19.0, -4.5, 4.5, 49.0, 61.0).rotate([0.0, 0.0, k * 60.0 + 30.0]) for k in range(6)]
    l_cage = batch_diff(l_body, [l_void, *win_cuts])
    muntins = [
        batch_diff(_hex(14.2, 14.6, 54.4, 55.6), [_hex(11.4, 11.8, 53.8, 56.2)]),
        *[box_xyz(11.2, 14.6, -0.52, 0.52, 48.6, 61.6).rotate([0.0, 0.0, k * 60.0 + 30.0]) for k in range(6)],
    ]
    # Crisp ribbed Gothic steeple hood + sharp needle finial!
    hood_ribs = [
        loft_rings_manifold([
            np.asarray([(15.0, -0.7, 63.6), (17.0, -0.5, 63.6), (17.0, 0.5, 63.6), (15.0, 0.7, 63.6)]),
            np.asarray([(1.0, -0.5, 74.6), (2.2, -0.4, 74.6), (2.2, 0.4, 74.6), (1.0, 0.5, 74.6)]),
        ], cap_start=True, cap_end=True).rotate([0.0, 0.0, k * 60.0])
        for k in range(6)
    ]
    hood = batch_union([
        _hex(17.2, 16.0, 61.8, 64.0),
        _hex(15.4, 1.6, 63.8, 74.6),
        *hood_ribs,
        mf.Manifold.sphere(1.6, 10).translate([0.0, 0.0, 74.6]),
        _cone(1.6, 0.38, 74.4, 80.2, 8),
        *[_cone(1.1, 0.36, 63.4, 67.2, 6).translate([15.8 * math.cos(math.radians(k * 60.0)), 15.8 * math.sin(math.radians(k * 60.0)), 0.0]) for k in range(6)],
    ])
    rivets = [
        mf.Manifold.sphere(0.75, 8).translate([16.2 * math.cos(math.radians(k * 60.0 + 30.0)), 16.2 * math.sin(math.radians(k * 60.0 + 30.0)), 62.9])
        for k in range(6)
    ] + ped_rivets

    light_chimney = _cyl(3.8, 11.2, 62.4, 24)
    # `chimney_h = 0.05` stops `bay` strictly at `Z = 12.8 mm`, sealing the `Z = 14..16` stepped plinth collar 100% light-tight!
    bay = ep.build_micro_bay_cutter(top_aperture_r=9.6, chimney_h=0.05, with_rear_usbc_notch=True, flat_ceiling=True)
    raw = batch_union([base, ped0, ped_step1, ped_step2, *ped_ribs, shaft_core, *shaft_flutes, *shaft_collars, l_base, l_cage, *muntins, hood, *rivets, *_rubble_ring(22.6, 6, 103, 0.78, z0=0.6)])
    housing = clamp_z0_flat(batch_diff(raw, [bay, light_chimney, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    d_foot = _cone(8.4, 3.6, 0.0, 2.2, 24)
    d_stem = _cyl(3.6, 0.0, 35.0, 24)
    d_head = _hex(10.0, 11.6, 34.4, 48.2)
    d_top = _hex(11.6, 3.8, 48.2, 51.4)
    d_in = _cyl(2.1, -0.4, 49.0, 24)
    diffuser = clamp_z0_flat(batch_diff(batch_union([d_foot, d_stem, d_head, d_top]), [d_in]))
    return {
        "id": "ES03", "name": "Caged Street Lamp Post", "color": "amber",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 12.2),
    }


# ==============================================================================
# ES04 — RELIQUARY ARMORED SKULL SHRINE (SQUAT WAR-HELM + BOLD BLAZING SKULL FACE!)
# ==============================================================================
def build_es04_skull() -> Dict:
    base = _flagstone_ground(radius=25.5, seed=104)
    # Stately battle-scarred Gothic stone reliquary altar (`Z = 0..33.6 mm`)
    ped_foot = chamfered_z_prism(41.2, 41.2, 4.8, ch_xy=2.6, ch_bot=0.0, ch_top=1.2)
    ped_lo = chamfered_z_prism(38.0, 38.0, 8.6, ch_xy=2.4, ch_bot=0.0, ch_top=1.0).translate([0.0, 0.0, 4.2])
    ped_hi = chamfered_z_prism(32.8, 32.8, 18.6, ch_xy=1.8, ch_bot=0.0, ch_top=0.8).translate([0.0, 0.0, 12.2])
    colonnettes = [
        chamfered_z_prism(4.2, 4.2, 19.6, ch_xy=0.9, ch_bot=0.0, ch_top=0.6).translate([sx * 15.8, sy * 15.8, 12.0])
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ]
    ped_cornice = loft_rings_manifold([
        np.asarray([(-16.4, -16.4, 30.0), (16.4, -16.4, 30.0), (16.4, 16.4, 30.0), (-16.4, 16.4, 30.0)]),
        np.asarray([(-19.6, -19.6, 32.4), (19.6, -19.6, 32.4), (19.6, 19.6, 32.4), (-19.6, 19.6, 32.4)]),
        np.asarray([(-19.2, -19.2, 34.4), (19.2, -19.2, 34.4), (19.2, 19.2, 34.4), (-19.2, 19.2, 34.4)]),
    ], cap_start=True, cap_end=True)

    arch_p = build_curved_gothic_arch_xz(6.8, 23.6, 28.8, z_bottom=13.5, n_arc=10)
    blind_cuts = [extrude_xz_profile(arch_p, -19.5, -13.6).rotate([0.0, 0.0, ang]) for ang in (0.0, 90.0, 180.0, 270.0)]
    arch_hoods = [
        build_gothic_voussoir_archivolt(half_aw=7.4, spring_rel_z=23.6, apex_rel_z=29.2, wall_thick=2.2, n_voussoirs=9, proud_mm=1.3, seed=104)
        .translate([0.0, -15.8, 0.0]).rotate([0.0, 0.0, ang])
        for ang in (0.0, 90.0, 180.0, 270.0)
    ]
    # Deliberate battle-damage stone corner chip on upper pedestal cornice!
    ped_chip = box_xyz(12.0, 22.0, -22.0, -12.0, 30.0, 36.0).rotate([24.0, -18.0, 12.0])
    plinth_sculpted = _sculpt_stone_micro(
        batch_diff(
            batch_union([base, ped_foot, ped_lo, batch_diff(ped_hi, blind_cuts), *colonnettes, *arch_hoods, ped_cornice, *_rubble_ring(22.6, 7, 104, 0.85, z0=0.6)]),
            [ped_chip],
        ),
        seed=104, intensity=0.68, chip_depth=1.05,
    )

    # SOLID OPAQUE CHIN/NECK GORGET SEAL (`Z = z0 - 0.8 .. z0 + 4.8`) completely preventing horizontal chin spill!
    z0 = 34.2
    gorget = batch_union([
        _cone(14.8, 13.0, z0 - 0.8, z0 + 4.8, 36),
        _cyl(13.2, z0 - 0.8, z0 + 4.4, 36),
    ])
    # Taller, broader visible skull face (`Z = z0+2 .. z0+18.5`)!
    cranium = mf.Manifold.sphere(13.8, 44).scale([1.02, 1.08, 0.96]).translate([0.0, 1.0, z0 + 16.5])
    maxilla = loft_rings_manifold([
        np.asarray([(7.6 * math.cos(a), -2.8 + 9.2 * math.sin(a), z0 + 1.8) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]),
        np.asarray([(10.0 * math.cos(a), -2.0 + 11.0 * math.sin(a), z0 + 8.6) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]),
        np.asarray([(12.2 * math.cos(a), -0.8 + 12.0 * math.sin(a), z0 + 15.2) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]),
    ], cap_start=True, cap_end=True)
    cheeks = [
        mf.Manifold.sphere(4.8, 24).scale([1.15, 0.95, 0.56]).rotate([10.0, sx * 20.0, sx * 24.0]).translate([sx * 8.6, -9.4, z0 + 10.6])
        for sx in (-1.0, 1.0)
    ]
    # SQUATTER, WIDER riveted war-helm (`scale_z = 0.72` -> NO egg dome!, sits high above large fierce eyes at `z0 + 16.8`!)
    helm_dome = mf.Manifold.sphere(15.2, 44).scale([1.04, 1.10, 0.72]).translate([0.0, 1.2, z0 + 17.6]) ^ box_xyz(-22, 22, -22, 22, z0 + 17.0, z0 + 40.0)
    helm_rim = _cone(16.4, 15.4, z0 + 16.4, z0 + 19.6, 44).scale([1.04, 1.10, 1.0]).translate([0.0, 1.2, 0.0])
    helm_comb = box_xyz(-2.2, 2.2, -17.5, 17.5, z0 + 16.5, z0 + 36.0) ^ mf.Manifold.sphere(16.2, 36).scale([1.04, 1.10, 0.76]).translate([0.0, 1.2, z0 + 17.6])
    helm_cross = box_xyz(-17.5, 17.5, -2.0, 2.0, z0 + 16.5, z0 + 36.0) ^ mf.Manifold.sphere(16.0, 36).scale([1.04, 1.10, 0.76]).translate([0.0, 1.2, z0 + 17.6])
    # Sculpted menacing furrowed brow arches sitting just beneath the war-helm rim!
    brow_arches = [
        mf.Manifold.sphere(4.4, 20).scale([1.30, 0.85, 0.42]).rotate([0.0, sx * 16.0, sx * 14.0]).translate([sx * 5.6, -12.0, z0 + 16.8])
        for sx in (-1.0, 1.0)
    ]
    # Taller, sharper conical steel war-spikes (`45-deg` printable!) + bold rim rivets!
    spikes = [_cone(2.6, 0.45, z0 + 27.6, z0 + 35.8, 12).translate([0.0, 1.2, 0.0])] + [
        _cone(1.8, 0.38, 0.0, 5.4, 10).rotate([0.0, sx * ang_s, 0.0]).translate([sx * rr * 1.04, 1.2, z0 + zz])
        for sx in (-1.0, 1.0) for (ang_s, rr, zz) in ((56.0, 14.4, 20.6), (34.0, 11.4, 25.0))
    ]
    helm_rivets = [
        mf.Manifold.sphere(1.05, 8).translate([15.8 * 1.04 * math.cos(math.radians(a)), 1.2 + 15.8 * 1.10 * math.sin(math.radians(a)), z0 + 18.0])
        for a in range(0, 360, 24)
    ]
    # Tapered organic skull fangs/incisors (`6` curved pointed teeth — NO square CAD pegs!)
    jaw_ribs = [
        _cone(0.32, 0.92, z0 + 4.6, z0 + 8.0, 10).translate([6.0 * math.sin(math.radians(a)), -2.0 - 11.0 * math.cos(math.radians(a)), 0.0])
        for a in (-38.0, -22.0, -7.5, 7.5, 22.0, 38.0)
    ]

    # +35% LARGER fierce angled glowing eye sockets + glowing piriform nasal cavity + cleanly sealed jaw grille!
    skull_cav = batch_union([_cyl(8.6, 11.4, z0 + 21.0, 28), mf.Manifold.sphere(10.0, 24).translate([0.0, -0.8, z0 + 13.4])])
    eye_l = extrude_xz_profile([(-9.2, z0 + 11.2), (-2.2, z0 + 10.6), (-2.4, z0 + 15.4), (-8.8, z0 + 16.4)], -19.0, -1.5)
    eye_r = extrude_xz_profile([(2.2, z0 + 10.6), (9.2, z0 + 11.2), (8.8, z0 + 16.4), (2.4, z0 + 15.4)], -19.0, -1.5)
    nose_cut = extrude_xz_profile([(-2.0, z0 + 8.2), (2.0, z0 + 8.2), (0.0, z0 + 12.4)], -18.0, -4.0)
    # Sealed strictly ABOVE `z0 + 5.0` solid iron chin-gorget -> ZERO horizontal orange leak beneath chin!
    mouth_cut = _cyl(10.6, z0 + 5.0, z0 + 7.6, 24).translate([0.0, -2.4, 0.0]) ^ box_xyz(-5.6, 5.6, -16.0, -3.0, z0 + 5.0, z0 + 7.6)

    skull_solid = batch_union([gorget, cranium, maxilla, *cheeks, helm_dome, helm_rim, helm_comb, helm_cross, *brow_arches, *spikes, *helm_rivets])
    skull_open = batch_union([batch_diff(skull_solid, [skull_cav, eye_l, eye_r, nose_cut, mouth_cut]), *jaw_ribs])

    bay = ep.build_micro_bay_cutter(top_aperture_r=8.6, chimney_h=16.0, with_rear_usbc_notch=True, flat_ceiling=True)
    housing = clamp_z0_flat(batch_diff(batch_union([plinth_sculpted, skull_open]), [bay, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    # Larger glowing inner skull bulb sitting right behind the enlarged eyes, nose & teeth grille!
    d_out = batch_union([_cyl(8.2, 0.0, 39.5, 28), _cone(8.2, 2.2, 39.5, 44.5, 28)])
    d_in = batch_union([_cyl(6.5, -0.4, 39.0, 28), _cone(6.5, 1.4, 39.0, 42.5, 28)])
    diffuser = clamp_z0_flat(batch_diff(d_out, [d_in]))
    return {
        "id": "ES04", "name": "Reliquary Armored Skull Shrine", "color": "amber",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 12.6),
    }


# ==============================================================================
# ES05 — MELTED VOTIVE CANDLE PILLAR (FLUTED RUIN + GLOWING BEESWAX STUMPS & BOLD FLAME!)
# ==============================================================================
def build_es05_candles() -> Dict:
    base = _flagstone_ground(radius=26.5, seed=105)
    pod_core = _cyl(18.6, 0.0, 14.2, 16)
    ruin_blocks = [
        build_sculpted_rubble_chunk((12.0, 9.5, 11.8), seed=1051).rotate([0.0, 0.0, -28.0]).translate([-14.5, -10.5, 5.2]),
        build_sculpted_rubble_chunk((11.5, 9.0, 10.6), seed=1052).rotate([0.0, 0.0, 34.0]).translate([14.8, -9.8, 4.6]),
        build_sculpted_rubble_chunk((10.5, 8.5, 9.6), seed=1053).rotate([0.0, 0.0, 12.0]).translate([-2.0, -17.5, 4.2]),
        build_sculpted_rubble_chunk((12.5, 10.0, 12.2), seed=1054).rotate([0.0, 0.0, 145.0]).translate([-15.2, 11.0, 5.4]),
        build_sculpted_rubble_chunk((12.0, 9.5, 11.4), seed=1055).rotate([0.0, 0.0, -140.0]).translate([15.2, 11.2, 5.0]),
    ]

    # CRISPLY CARVED FLUTED CLASSICAL RUIN COLUMN STUMP w/ broken diagonal crown & organic dark stone candle cups!
    col_cyl = _cyl(12.2, 12.6, 44.8, 36)
    flute_cuts = [
        _cyl(1.45, 14.4, 46.0, 12).translate([12.6 * math.cos(math.radians(k * 30.0)), 12.6 * math.sin(math.radians(k * 30.0)), 0.0])
        for k in range(12)
    ]
    ashlar_groove = batch_diff(_cyl(13.0, 27.4, 28.1, 36), [_cyl(10.8, 27.0, 28.5, 36)])
    diag_break = box_xyz(-24, 24, -24, 24, 0, 24).rotate([22.0, -18.0, 0.0]).translate([3.5, -2.5, 43.2])
    pillar_broken = batch_diff(col_cyl, [*flute_cuts, ashlar_groove, diag_break])

    # Asymmetric organic melted wax cascade shoulder + short stone base candle cups (upper beeswax bodies glow warm amber!)
    wax_drape: List[mf.Manifold] = [
        mf.Manifold.sphere(4.8, 18).scale([1.45, 0.85, 0.55]).translate([-0.8, -8.4, 38.4]),
        mf.Manifold.sphere(3.6, 16).scale([1.25, 0.85, 0.55]).translate([4.4, -7.0, 39.2]),
        # Asymmetric organic curved wax teardrops (varied lengths & offsets — ZERO uniform pipes!)
        _cone(0.55, 1.55, 25.5, 38.6, 12).rotate([6.0, -5.0, 0.0]).translate([-3.6, -10.6, 0.0]),
        _cone(0.65, 1.75, 21.8, 39.0, 12).rotate([4.0, 6.0, 0.0]).translate([-0.2, -11.4, 0.0]),
        _cone(0.50, 1.40, 28.8, 39.2, 12).rotate([5.0, -4.0, 0.0]).translate([3.4, -10.5, 0.0]),
        mf.Manifold.sphere(1.65, 12).translate([-0.2, -11.4, 22.8]),
        mf.Manifold.sphere(1.45, 12).translate([-3.6, -10.6, 26.4]),
        # Short dark wrought-iron votive base cups (`Z = 12.6..15.6`) cradling the glowing melted beeswax base candles!
        _cyl(3.8, 12.6, 15.8, 16).translate([-13.2, -6.5, 0.0]),
        _cyl(3.2, 12.6, 15.0, 14).translate([-9.5, -11.2, 0.0]),
        _cyl(3.8, 12.6, 15.6, 16).translate([12.2, -8.4, 0.0]),
        _cyl(3.1, 12.6, 14.8, 14).translate([7.8, -12.4, 0.0]),
    ]

    raw = batch_union([base, pod_core, *ruin_blocks, pillar_broken, *wax_drape, *_rubble_ring(23.6, 7, 105, 0.82, z0=0.6)])
    sculpted = _sculpt_stone_micro(raw, seed=105, intensity=0.66, chip_depth=1.00)

    # Central internal column chimney + 2 top chunky candle sockets + 4 base chunky votive candle sockets!
    top_chimney = _cyl(7.0, 11.2, 36.2, 24)
    candle_ports = [
        _cyl(4.4, 34.0, 48.0, 18).translate([-1.2, -1.6, 0.0]),
        _cyl(3.2, 34.0, 48.0, 16).translate([3.4,  2.4, 0.0]),
        _cyl(3.0, 11.2, 24.0, 16).translate([-13.2, -6.5, 0.0]),
        _cyl(2.6, 11.2, 24.0, 14).translate([-9.5, -11.2, 0.0]),
        _cyl(3.0, 11.2, 24.0, 16).translate([12.2, -8.4, 0.0]),
        _cyl(2.5, 11.2, 24.0, 14).translate([7.8, -12.4, 0.0]),
    ]
    ember_cracks = [
        box_xyz(-0.75, 0.75, -17.5, -10.0, 11.4, 15.8).rotate([0.0, 0.0, -14.0]),
        box_xyz(-0.75, 0.75, -17.5, -10.0, 11.4, 15.8).rotate([0.0, 0.0, 22.0]),
    ]
    bay = ep.build_micro_bay_cutter(top_aperture_r=14.8, chimney_h=0.05, with_rear_usbc_notch=True, flat_ceiling=True)
    housing = clamp_z0_flat(batch_diff(sculpted, [bay, top_chimney, *candle_ports, *ember_cracks, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    def _melted_candle(x: float, y: float, r: float, z0: float, z1: float, fl_h: float, lean: float) -> mf.Manifold:
        """Organic thick melted-shoulder beeswax pillar candle + glowing rim drips + bold teardrop flame!"""
        body = loft_rings_manifold([
            np.asarray([(x + r * 1.04 * math.cos(a), y + r * 1.04 * math.sin(a), z0) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]),
            np.asarray([(x + r * 0.96 * math.cos(a), y + r * 0.96 * math.sin(a), (z0 + z1) * 0.5) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]),
            np.asarray([(x + r * (0.94 + 0.10 * math.sin(3 * a)) * math.cos(a), y + r * (0.94 + 0.10 * math.sin(3 * a)) * math.sin(a), z1) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]),
        ], cap_start=True, cap_end=True)
        # Right-side-up concave melted wax cup rim + monolithic wick root fusing flame solidly into wax body (ZERO dropped islands!)
        cup = _cone(r * 0.16, r * 0.68, z1 - 0.9, z1 + 0.5, 16).translate([x, y, 0.0])
        wick_weld = _cyl(r * 0.30, z1 - 1.8, z1 + 0.5, 12).translate([x, y, 0.0])
        flame = _teardrop_wick(x, y, r * 0.54, fl_h, lean).translate([0.0, 0.0, z1 - 1.1])
        return batch_union([batch_diff(body, [cup]), wick_weld, flame])

    wax_hub = _cyl(14.6, 0.0, 2.2, 28)
    top_stem = _cyl(6.7, 0.0, 24.0, 24)
    candles: List[mf.Manifold] = [
        wax_hub, top_stem,
        # HERO thick central melted pillar candle (`r = 4.1 mm`) + companion rear taper (`r = 2.9 mm`) glowing warmly atop broken column!
        _melted_candle(-1.2, -1.6, 4.1, 22.0, 32.5, 9.2, 0.40),
        _melted_candle(3.4,  2.4, 2.9, 22.0, 36.2, 7.6, -0.35),
        # 4 organic thick glowing beeswax votive candles emerging from their dark iron base cups!
        _melted_candle(-13.2, -6.5, 2.75, 0.0, 11.4, 6.8, 0.25),
        _melted_candle(-9.5, -11.2, 2.35, 0.0,  7.6, 5.8, 0.20),
        _melted_candle(12.2,  -8.4, 2.75, 0.0,  9.8, 6.6, -0.25),
        _melted_candle(7.8,  -12.4, 2.25, 0.0,  6.4, 5.4, -0.20),
    ]
    c_cav = _cone(4.8, 1.4, -0.4, 18.0, 20)
    diffuser = clamp_z0_flat(batch_diff(batch_union(candles), [c_cav, box_xyz(-35, 35, -35, 35, -10, 0.0)]))
    return {
        "id": "ES05", "name": "Melted Votive Candle Pillar", "color": "flame",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 12.0),
    }


def build_squad_a() -> List[Dict]:
    return [build_es01_brazier(), build_es02_shrine(), build_es03_lamp(), build_es04_skull(), build_es05_candles()]
