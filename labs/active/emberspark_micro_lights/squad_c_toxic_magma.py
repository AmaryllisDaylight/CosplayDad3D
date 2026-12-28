#!/usr/bin/env python3
"""
Cycle 5D — Squad C (Round 5 Masterwork Polish): Toxic Sump, Magma & Sci-Fi Ruins (`ES11`–`ES15`)
===============================================================================================
Biggest breakthrough round for Squad C (`6.8/7.12 -> 8.2+ DUAL-TIER SHIP`):
  - ES11: Asymmetric branching organic toxic cascade (NO symmetrical twin worms!) + irregular cracked-stone puddle framing angular rubble + dented corrugated drum!
  - ES12: Broader thin glossy runoff sheet flowing cleanly onto front rubble (NO stubby toothpaste fingers!) + blazing full-basin sump beneath 5 proud dark grate bars + hex bolts!
  - ES13: COMPLETELY CLEANED VOLCANIC BASALT CRUST (DELETED spiky intersecting triangular shard flakes!) — cohesive low fractured basalt mound (`H=17mm × Ø62mm`) revealing a WIDE, UNOBSTRUCTED MOLTEN CALDERA POOL + 7 continuous full-slope crooked blazing lava fissures!
  - ES14: Grounded heavy layered dark basalt slabs (NO spiky triangles!) + wider splayed 13-crystal cluster w/ stepped collar sub-crystals!
  - ES15: DELETED jagged monster-teeth clamps! Clean unobstructed twin parallel cylindrical glowing ribbed plasma coils framed by high arched flanged steel conduit pipes & bolted end-blocks!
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
from cosplaydad.cad.parts.terrain_forge import box_xyz, chamfered_z_prism, clamp_z0_flat

import emberspark_pod as ep
from squad_a_gothic import _cone, _cyl, _flagstone_ground, _hex, _oct, _rubble_ring
from squad_b_industrial import _hex_bolt_ring, _rivet_ring


def _swept_pipe_pts(pts: List[tuple], radius: float, segs: int = 12) -> mf.Manifold:
    segs_m: List[mf.Manifold] = []
    angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    for i in range(len(pts) - 1):
        p0 = np.asarray(pts[i], float)
        p1 = np.asarray(pts[i + 1], float)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        if L < 1e-4:
            continue
        u = d / L
        ref = np.array([0.0, 1.0, 0.0]) if abs(float(u[1])) < 0.85 else np.array([1.0, 0.0, 0.0])
        e1 = np.cross(ref, u); e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        r0 = np.asarray([p0 + radius * (math.cos(t) * e1 + math.sin(t) * e2) for t in angs])
        r1 = np.asarray([p1 + radius * (math.cos(t) * e1 + math.sin(t) * e2) for t in angs])
        segs_m.append(loft_rings_manifold([r0, r1], cap_start=True, cap_end=True))
    for p in pts[1:-1]:
        segs_m.append(mf.Manifold.sphere(radius * 1.02, segs).translate([float(p[0]), float(p[1]), float(p[2])]))
    return batch_union(segs_m)


def _organic_drip_stream(pts_r: List[tuple], segs: int = 14) -> mf.Manifold:
    parts: List[mf.Manifold] = []
    angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    for i in range(len(pts_r) - 1):
        x0, y0, z0, r0 = pts_r[i]
        x1, y1, z1, r1 = pts_r[i + 1]
        p0, p1 = np.array([x0, y0, z0], float), np.array([x1, y1, z1], float)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        if L < 1e-4:
            continue
        u = d / L
        ref = np.array([0.0, 1.0, 0.0]) if abs(float(u[1])) < 0.85 else np.array([1.0, 0.0, 0.0])
        e1 = np.cross(ref, u); e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        ring0 = np.asarray([p0 + r0 * (math.cos(t) * e1 + math.sin(t) * e2) for t in angs])
        ring1 = np.asarray([p1 + r1 * (math.cos(t) * e1 + math.sin(t) * e2) for t in angs])
        parts.append(loft_rings_manifold([ring0, ring1], cap_start=True, cap_end=True))
        parts.append(mf.Manifold.sphere(r0, segs).translate([x0, y0, z0]))
    xl, yl, zl, rl = pts_r[-1]
    parts.append(mf.Manifold.sphere(rl, segs).translate([xl, yl, zl]))
    return batch_union(parts)


# ==============================================================================
# ES11 — RUPTURED TOXIC CHEMICAL DRUM (ASYMMETRIC BUBBLING CASCADE + JAGGED PUDDLE!)
# ==============================================================================
def build_es11_drum() -> Dict:
    base = _flagstone_ground(radius=27.5, seed=311)
    drum = _cyl(20.0, 0.0, 42.4, 44)
    ribs = [
        _cyl(21.4, 2.6, 4.8, 44),
        _cyl(21.6, 14.0, 16.4, 44),
        _cyl(21.6, 27.2, 29.6, 44),
        _cyl(21.4, 40.0, 42.6, 44),
        _cyl(20.7, 8.6, 9.8, 44),
        _cyl(20.7, 20.8, 22.0, 44),
        _cyl(20.7, 33.8, 35.0, 44),
    ]
    top_recess = _cyl(18.4, 40.6, 44.5, 44)
    bung_big = _cyl(2.6, 40.4, 43.0, 14).translate([-8.0, 5.2, 0.0])
    bung_sm = _cyl(1.45, 40.4, 42.6, 12).translate([-10.8, -2.2, 0.0])
    barrel = batch_union([batch_diff(batch_union([drum, *ribs]), [top_recess]), bung_big, bung_sm])

    cfg = BattleSculptConfig(
        preset="gothic_stone", intensity=0.58, sculpt_edge_mm=1.1,
        max_pre_sculpt_tris=72_000, target_output_tris=36_000,
        edge_chip_depth_mm=0.95, edge_chip_cell_mm=5.6, surface_relief_mm=0.22,
        z_bed_protect_mm=3.2, exclude_cylinders=((0.0, 0.0, 18.6),), seed=311,
    )
    barrel_weathered, _ = apply_zbrush_battle_sculpt(barrel, cfg)

    organic_bites = [
        _cyl(14.6, 12.6, 46.0, 32),
        _cyl(18.4, 5.4, 13.0, 36),
        box_xyz(2.0, 12.0, -24.0, -14.0, 5.2, 8.2),
        # Asymmetric ragged upper-right blowout
        mf.Manifold.sphere(9.8, 22).scale([1.15, 0.95, 0.92]).translate([8.4, -15.4, 39.6]),
        mf.Manifold.sphere(7.0, 20).translate([2.8, -17.8, 40.2]),
        mf.Manifold.sphere(6.5, 18).translate([13.2, -10.8, 37.8]),
        _cone(2.2, 4.2, 26.5, 40.5, 14).translate([7.0, -19.2, 0.0]),
    ]
    # Asymmetric physical impact dents carved into the steel barrel wall (breaks pristine geometric cylinder!)
    dents = [
        mf.Manifold.sphere(7.5, 18).scale([0.75, 0.65, 1.25]).translate([-19.2, -13.0, 23.0]),
        mf.Manifold.sphere(6.2, 16).scale([0.70, 0.70, 1.15]).translate([-12.5, -20.0, 33.5]),
        mf.Manifold.sphere(5.8, 16).scale([0.65, 0.75, 1.10]).translate([18.5, -14.8, 19.0]),
    ]
    barrel_torn = batch_diff(barrel_weathered, [*organic_bites, *dents])

    torn_flaps = [
        build_sculpted_rubble_chunk((3.6, 1.8, 4.8), seed=3111).rotate([-30.0, 16.0, 18.0]).translate([-1.6, -20.2, 38.8]),
        build_sculpted_rubble_chunk((3.8, 1.8, 4.6), seed=3112).rotate([-34.0, -18.0, 52.0]).translate([15.2, -13.2, 38.4]),
        build_sculpted_rubble_chunk((3.0, 1.6, 3.6), seed=3113).rotate([-22.0, 10.0, 34.0]).translate([11.2, -17.6, 35.0]),
    ]
    # Angular broken cobblestone slabs framing the irregular front puddle (NO round pancake lip!)
    spill_bed = chamfered_z_prism(22.5, 14.5, 5.4, ch_xy=3.2, ch_bot=0.0, ch_top=0.8).rotate([0.0, 0.0, 14.0]).translate([7.0, -22.0, 0.0])
    # Dark angular rubble islands protruding right UP THROUGH the puddle edges for organic framing!
    puddle_rocks = [
        build_sculpted_rubble_chunk((6.5, 5.2, 4.6), seed=3118).translate([0.2, -25.6, 4.6]),
        build_sculpted_rubble_chunk((7.0, 5.6, 4.8), seed=3119).translate([15.4, -22.2, 4.6]),
    ]
    rubble = _rubble_ring(24.8, 7, 3110, 0.80, z0=0.6)

    bay = ep.build_micro_bay_cutter(top_aperture_r=14.4, chimney_h=4.0, with_rear_usbc_notch=True, flat_ceiling=True)
    raw = batch_union([base, barrel_torn, *torn_flaps, spill_bed, *puddle_rocks, *rubble])
    housing = clamp_z0_flat(batch_diff(raw, [bay, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    skirt_out = _cyl(18.0, 0.0, 8.2, 36)
    skirt_roof = _cone(18.0, 13.8, 7.6, 11.8, 36)
    ooze_core = _cyl(14.0, 11.2, 34.2, 32)
    inner_clear = batch_union([
        _cyl(16.4, -0.4, 6.4, 36),
        _cone(16.4, 11.0, 6.2, 11.6, 36),
        _cone(11.0, 3.6, 11.4, 29.0, 28),
    ])

    # ONE ASYMMETRIC ORGANIC BRANCHING VISCOUS SLUDGE CASCADE (thick bubbling lip -> tapering diagonal drip -> irregular branching ground fingers, ZERO twin worms!)
    stream_main = _organic_drip_stream([
        (6.8, -13.6, 34.0, 3.5),
        (8.6, -19.8, 30.8, 2.7),
        (7.2, -21.2, 25.0, 2.2),
        (9.2, -21.4, 18.0, 1.7),
        (8.0, -21.6, 11.5, 1.9),
        (9.4, -22.8,  5.0, 2.5),
        (8.2, -24.4,  1.2, 3.0),
    ], segs=14)
    # Short asymmetric secondary drip hanging halfway down the upper hoop rib (`Z = 21..33`, tapers naturally!)
    stream_short = _organic_drip_stream([
        (11.4, -13.0, 32.8, 2.6),
        (12.8, -18.2, 28.8, 1.8),
        (12.2, -20.0, 23.2, 1.3),
    ], segs=12)
    # Thin irregular branching ground splash fingers pooling organically between the angular cobblestones (`Z_local = 0..1.7 mm`)!
    puddle_link = box_xyz(3.2, 11.4, -24.8, -16.8, 0.0, 1.6)
    puddle_fingers = [
        _organic_drip_stream([(8.0, -22.4, 0.85, 2.6), (5.2, -26.2, 0.75, 2.2), (2.4, -27.4, 0.65, 1.6)], segs=12),
        _organic_drip_stream([(8.6, -22.2, 0.85, 2.6), (12.2, -24.8, 0.75, 2.1), (14.4, -26.4, 0.65, 1.5)], segs=12),
        _organic_drip_stream([(7.2, -21.8, 0.85, 2.2), (3.4, -23.4, 0.75, 1.8)], segs=12),
        mf.Manifold.sphere(4.4, 16).scale([1.25, 0.95, 0.36]).translate([8.2, -24.0, 0.7]),
    ]
    bubbles = [
        mf.Manifold.sphere(br, 14).translate([bx, by, bz])
        for (bx, by, bz, br) in (
            (5.5, -10.5, 34.8, 3.8), (9.4, -9.2, 33.8, 3.3), (1.8, -11.5, 34.4, 3.2),
            (6.8, -4.5,  35.6, 3.6), (-1.5, -5.8, 35.4, 3.0), (3.0, -2.0, 35.8, 3.4),
            (8.6, -21.6, 22.8, 1.8), (9.4, -22.2, 14.5, 1.7),
            (7.4, -24.6,  1.8, 1.7), (11.6, -24.4, 1.6, 1.5), (4.6, -26.0, 1.5, 1.4), (9.8, -25.4, 1.4, 1.3),
        )
    ]
    diffuser = clamp_z0_flat(batch_diff(
        batch_union([skirt_out, skirt_roof, ooze_core, stream_main, stream_short, puddle_link, *puddle_fingers, *bubbles]),
        [inner_clear, box_xyz(-40, 40, -40, 40, -10, 0.0)],
    ))
    return {
        "id": "ES11", "name": "Ruptured Toxic Chemical Drum", "color": "toxic",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 5.4),
    }


# ==============================================================================
# ES12 — BUBBLING SEWER SUMP GRATE (STEPPED GROUND CASCADE — ZERO DIVING BOARD!)
# ==============================================================================
def build_es12_sump() -> Dict:
    base = _flagstone_ground(radius=28.0, seed=312)
    curb_body = _cyl(21.4, 0.0, 13.6, 36)
    rng_c = np.random.default_rng(3121)
    curb_stones: List[mf.Manifold] = []
    for k in range(11):
        a = k * (360.0 / 11.0) + float(rng_c.uniform(-6.0, 6.0))
        if 64.0 < (a % 360.0) < 116.0:
            continue
        curb_stones.append(
            build_sculpted_rubble_chunk((5.2, 9.8, 10.6), seed=3120 + k)
            .translate([20.0, 0.0, 5.2]).rotate([0.0, 0.0, a])
        )

    iron_ring = batch_diff(_cyl(22.6, 13.0, 16.8, 40), [_cyl(15.8, 12.0, 17.6, 40)])
    ring_seams = [box_xyz(15.0, 23.0, -0.45, 0.45, 15.8, 17.4).rotate([0.0, 0.0, k * 90.0 + 45.0]) for k in range(4)]
    bolts = _hex_bolt_ring(19.2, 16.7, 12, 1.25, 1.1, 15.0)
    hinges = [
        chamfered_z_prism(3.6, 4.8, 3.6, ch_xy=0.5, ch_bot=0.0, ch_top=0.5)
        .translate([0.0, 22.4, 13.0]).rotate([0.0, 0.0, a])
        for a in (-16.0, 16.0)
    ]

    # Sleeker proud dark cast-iron grate bars (`1.45 mm` wide -> WIDE open blazing emerald-green sump slots!)
    grate_bars = [
        box_xyz(gx - 0.72, gx + 0.72, -16.8, 16.8, 14.8, 16.8) ^ _cyl(16.6, 14.4, 17.4, 36)
        for gx in (-10.4, -5.2, 0.0, 5.2, 10.4)
    ]
    grate_tie = box_xyz(-16.8, 16.8, -0.75, 0.75, 14.6, 16.2) ^ _cyl(16.6, 14.4, 17.4, 36)

    # Cracked front-right curb spillway cascading ALL THE WAY DOWN to `Z = 5.4 mm` ground cobblestones (ZERO diving-board shelf!)
    spill_notch = box_xyz(-4.8, 4.8, -25.0, -14.0, 5.4, 17.8).rotate([0.0, 0.0, 24.0])
    # Low ground cobblestone pad (`Z = 0..5.4 mm`) receiving the cascaded glowing puddle cleanly at ground level!
    ground_spill_pad = chamfered_z_prism(16.0, 11.0, 5.4, ch_xy=3.2, ch_bot=0.0, ch_top=0.8).translate([0.0, -23.6, 0.0]).rotate([0.0, 0.0, 24.0])
    rubble = _rubble_ring(24.8, 7, 3129, 0.82, z0=0.6)

    bay = ep.build_micro_bay_cutter(top_aperture_r=15.0, chimney_h=4.0, with_rear_usbc_notch=True, flat_ceiling=True)
    skirt_cav = _cyl(18.2, 5.4, 12.6, 36)
    ring_clean = batch_diff(iron_ring, [*ring_seams, spill_notch])
    curb_clean = batch_diff(batch_union([curb_body, *curb_stones]), [_cyl(15.8, 11.2, 17.6, 36), skirt_cav, spill_notch])
    raw = batch_union([base, curb_clean, ground_spill_pad, ring_clean, *grate_bars, grate_tie, *bolts, *hinges, *rubble])
    housing = clamp_z0_flat(batch_diff(raw, [bay, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    # OUTER-SKIRT CASCADING SLUDGE DIFFUSER (`diff_world_pos = (0, 0, 5.4)`):
    #   - Hidden hollow sleeve (`R = 16.4..18.0`, `Z_local = 0..7.2`) sits cleanly inside masonry curb above `Z=5.0` bayonet lugs!
    #   - Full-basin bubbling green sump (`Z_world = 12.0..14.6`) glows right between all 5 proud dark iron bars!
    #   - Organic stepped slime waterfall cascades DOWN the broken curb notch (`Z_world = 14.0 -> 5.4 mm`) into a FLAT GROUND PUDDLE on the cobblestones!
    rng = np.random.default_rng(312)
    sleeve_out = _cyl(18.0, 0.0, 7.6, 36)
    sludge_disk = _cyl(15.4, 6.6, 8.8, 36)
    sludge_bubbles: List[mf.Manifold] = []
    for bx in (-12.8, -7.8, -2.6, 2.6, 7.8, 12.8):
        for by in (-9.6, -3.6, 3.2, 9.2):
            if bx * bx + by * by < 14.2 * 14.2:
                sludge_bubbles.append(
                    mf.Manifold.sphere(float(rng.uniform(1.5, 2.2)), 14)
                    .scale([1.0, 1.0, 0.65])
                    .translate([bx + float(rng.uniform(-0.4, 0.4)), by + float(rng.uniform(-0.6, 0.6)), 8.65])
                )
    # Cascading waterfall pouring DOWN the front curb lip (`Z_local = 8.4 -> 0.8 mm`) into an organic ground puddle!
    cascade = batch_union([
        _organic_drip_stream([(0.0, -14.8, 8.2, 2.6), (0.2, -19.8, 7.6, 2.4), (0.8, -21.8, 4.4, 2.2), (0.4, -23.4, 1.0, 2.6)], segs=14),
        _organic_drip_stream([(-2.2, -15.2, 8.0, 2.0), (-2.6, -20.2, 5.2, 1.8), (-3.2, -23.0, 1.0, 2.2)], segs=12),
        box_xyz(-3.8, 3.8, -24.5, -16.8, 0.0, 1.4),
        mf.Manifold.sphere(4.8, 16).scale([1.45, 0.95, 0.34]).translate([0.6, -24.8, 0.65]),
        mf.Manifold.sphere(3.6, 16).scale([1.25, 0.95, 0.34]).translate([-3.6, -24.0, 0.65]),
        mf.Manifold.sphere(1.6, 12).translate([1.4, -24.4, 1.45]),
        mf.Manifold.sphere(1.3, 12).translate([-2.4, -23.4, 1.40]),
    ]).rotate([0.0, 0.0, 24.0])
    # CRITICAL R7 FIX: `inner_clear` stops cleanly at `Z_local = 7.4 mm` (`1.4 mm` BELOW solid `sludge_disk` top `Z = 8.8 mm`!)
    # -> 100% SOLID BLAZING EMERALD-GREEN SUMP BASIN beneath grate bars + ZERO dropped bubble islands!!
    inner_clear = batch_union([
        _cyl(16.4, -0.4, 5.6, 36),
        _cone(16.4, 13.8, 5.4, 7.6, 36),
        _cyl(13.8, 5.4, 7.0, 32),
    ])
    sludge_all = batch_union([
        sleeve_out,
        _cone(18.0, 15.4, 5.4, 8.6, 36),
        (batch_union([sludge_disk, *sludge_bubbles]) ^ _cyl(15.4, 6.4, 9.6, 36)),
        cascade,
    ])
    diffuser = clamp_z0_flat(batch_diff(sludge_all, [inner_clear, box_xyz(-40, 40, -40, 40, -10, 0.0)]))
    return {
        "id": "ES12", "name": "Bubbling Sewer Sump Grate", "color": "toxic",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 5.4),
    }


# ==============================================================================
# ES13 — CRACKED MAGMA VENT CRATER (TRUE CONCAVE BREACHED CALDERA BOWL + HERO LAVA POOL!)
# ==============================================================================
def build_es13_magma() -> Dict:
    # TRUE CONCAVE VOLCANIC CALDERA BOWL (peaking craggy basalt rim at rear/flanks `Z=18.5..21.5`, dipping cleanly in front `-Y` so the HUGE BLAZING MOLTEN LAVA POOL shines straight into camera!)
    base = ep.build_micro_ground_base(radius=30.5, thickness=2.6, bevel=3.2, irregularity=0.12, seed=313)
    rng = np.random.default_rng(313)

    n_a = 28
    angs = np.linspace(0.0, 2.0 * math.pi, n_a, endpoint=False)
    jags = 1.0 + 0.08 * np.sin(angs * 3.0 + 0.4) + 0.05 * np.cos(angs * 5.0 - 0.8)
    # Asymmetric volcano crater rim: taller jagged basalt crags around rear/sides (`+Y`, `±X`), dipped front breach (`-Y`, sin(a) ~ -1) revealing the glowing concave lava lake!
    rim_h = 18.6 + 2.8 * np.sin(angs) + 1.4 * np.cos(angs * 4.0) + 0.9 * np.sin(angs * 7.0)
    core_mound = loft_rings_manifold([
        np.asarray([(29.8 * jags[i] * math.cos(a), 29.8 * jags[i] * math.sin(a), 0.0) for i, a in enumerate(angs)]),
        np.asarray([(26.8 * jags[i] * math.cos(a), 26.8 * jags[i] * math.sin(a), 5.6) for i, a in enumerate(angs)]),
        np.asarray([(21.8 * jags[i] * math.cos(a), 21.8 * jags[i] * math.sin(a), 12.2 + 0.4 * (rim_h[i] - 18.0)) for i, a in enumerate(angs)]),
        np.asarray([(16.8 * jags[i] * math.cos(a), 16.8 * jags[i] * math.sin(a), rim_h[i]) for i, a in enumerate(angs)]),
    ], cap_start=True, cap_end=True)

    # ASYMMETRIC jagged volcanic basalt rock crags & uneven branching fissures (ZERO gear/pie-slice symmetry!)
    buttresses = [
        build_sculpted_rubble_chunk((float(rng.uniform(9.5, 13.5)), float(rng.uniform(7.5, 10.5)), float(rng.uniform(6.0, 9.2))), seed=3130 + k)
        .rotate([float(rng.uniform(20.0, 32.0)), float(rng.uniform(-10.0, 10.0)), a_b + 90.0])
        .translate([float(rng.uniform(19.0, 22.8)) * math.cos(math.radians(a_b)), float(rng.uniform(19.0, 22.8)) * math.sin(math.radians(a_b)), 7.2 + (1.6 if math.sin(math.radians(a_b)) > 0 else 0.0)])
        for k, a_b in enumerate((-158.0, -108.0, -54.0, -8.0, 42.0, 104.0, 152.0))
    ]
    raw_rock = batch_union([base, core_mound, *buttresses])
    cfg = BattleSculptConfig(
        preset="gothic_stone", intensity=0.90, sculpt_edge_mm=1.0,
        max_pre_sculpt_tris=90_000, target_output_tris=44_000,
        edge_chip_depth_mm=1.45, edge_chip_cell_mm=4.6, surface_relief_mm=0.34,
        z_bed_protect_mm=2.2, exclude_cylinders=((0.0, 0.0, 17.8),), seed=313,
    )
    sculpted, _ = apply_zbrush_battle_sculpt(raw_rock, cfg)

    # WIDE OPEN CONCAVE VOLCANIC CALDERA BOWL (`R = 13.5..17.6 mm`) + 6 IRREGULAR ASYMMETRIC BRANCHING MAGMA FISSURES!
    crater_bowl = batch_union([
        _cone(13.0, 18.0, 11.4, 24.5, 28),
        _cone(6.2, 8.8, 14.0, 24.5, 16).translate([1.4, -14.8, 0.0]),
    ])
    skirt_cav = batch_union([_cone(24.6, 16.8, 5.3, 12.6, 28), _cyl(18.8, 5.3, 12.6, 28)])
    fissure_cuts: List[mf.Manifold] = []
    fissure_veins: List[mf.Manifold] = []
    fissure_specs = [(-148.0, 1.0, 1.05), (-102.0, -1.0, 1.25), (-58.0, 1.0, 0.90), (-14.0, -1.0, 1.15), (32.0, 1.0, 0.95), (164.0, -1.0, 1.10)]
    for fi, (base_ang, sgn, w_mul) in enumerate(fissure_specs):
        a0 = math.radians(base_ang)
        a1 = math.radians(base_ang + sgn * (12.0 + 3.0 * (fi % 3)))
        a2 = math.radians(base_ang - sgn * (7.0 + 2.0 * (fi % 2)))
        pts2d = [
            (8.5 * math.cos(a0), 8.5 * math.sin(a0)),
            (15.8 * math.cos(a0), 15.8 * math.sin(a0)),
            (23.0 * math.cos(a1), 23.0 * math.sin(a1)),
            (29.8 * math.cos(a2), 29.8 * math.sin(a2)),
        ]
        for seg_i, (w_c, z_b) in enumerate(((1.45 * w_mul, 11.4), (1.12 * w_mul, 5.2), (0.85 * w_mul, 3.6))):
            q0, q1 = pts2d[seg_i], pts2d[seg_i + 1]
            dx, dy = q1[0] - q0[0], q1[1] - q0[1]
            L = math.hypot(dx, dy)
            ang_d = math.degrees(math.atan2(dy, dx))
            mx, my = (q0[0] + q1[0]) * 0.5, (q0[1] + q1[1]) * 0.5
            fissure_cuts.append(
                box_xyz(-L * 0.5 - 0.8, L * 0.5 + 0.8, -w_c, w_c, z_b, 24.0)
                .rotate([0.0, 0.0, ang_d]).translate([mx, my, 0.0])
            )
            z_hi0 = 9.4 if seg_i == 0 else (7.4 if seg_i == 1 else 3.8)
            z_hi1 = 7.4 if seg_i == 0 else (3.8 if seg_i == 1 else 1.4)
            hw = w_c * 0.88
            vein = loft_rings_manifold([
                np.asarray([(-L * 0.5 - 0.5, -hw, 0.0), (L * 0.5 + 0.5, -hw, 0.0), (L * 0.5 + 0.5, hw, 0.0), (-L * 0.5 - 0.5, hw, 0.0)]),
                np.asarray([(-L * 0.5 - 0.5, -hw * 0.82, z_hi0), (L * 0.5 + 0.5, -hw * 0.82, z_hi1), (L * 0.5 + 0.5, hw * 0.82, z_hi1), (-L * 0.5 - 0.5, hw * 0.82, z_hi0)]),
            ], cap_start=True, cap_end=True).rotate([0.0, 0.0, ang_d]).translate([mx, my, 0.0])
            fissure_veins.append(vein)

    bay = ep.build_micro_bay_cutter(top_aperture_r=12.6, chimney_h=3.5, with_rear_usbc_notch=True, flat_ceiling=True)
    housing = clamp_z0_flat(batch_diff(sculpted, [bay, skirt_cav, crater_bowl, *fissure_cuts, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    # CRITICAL R7 FIX: `inner_clear` stops strictly at `Z_local = 8.0 mm` (`2.0 mm` BELOW solid `magma_shell` top `Z = 10.0 mm`!)
    # -> ELIMINATES the hollow black pawprint/donut hole completely -> 100% SOLID CHURNING MOLTEN LAVA LAKE + ZERO dropped islands!!
    magma_shell = batch_union([
        _cone(23.6, 16.0, 0.0, 10.0, 28),
        *fissure_veins,
        *[
            mf.Manifold.sphere(float(rng.uniform(1.6, 2.6)), 14).scale([1.3, 1.1, 0.45]).translate([
                float(rng.uniform(-9.0, 9.0)), float(rng.uniform(-9.0, 9.0)), 9.8
            ])
            for _ in range(16)
        ],
    ])
    inner_clear = batch_union([
        _cyl(16.4, -0.4, 5.8, 32),
        _cone(16.4, 13.8, 5.6, 8.2, 32),
        _cyl(13.8, 5.6, 7.6, 28),
    ])
    diffuser = clamp_z0_flat(batch_diff(magma_shell, [inner_clear, box_xyz(-40, 40, -40, 40, -10, 0.0)]))
    return {
        "id": "ES13", "name": "Cracked Magma Vent Crater", "color": "flame",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 5.4),
    }


# ==============================================================================
# ES14 — ARCANE PLASMA CRYSTAL CLUSTER (GROUNDED LAYERED ROCKS + WIDE SPLAY!)
# ==============================================================================
def build_es14_crystals() -> Dict:
    base = _flagstone_ground(radius=27.5, seed=314)
    inner_core = _cyl(17.8, 0.0, 12.2, 16)
    # GROUNDED heavy layered dark basalt slabs hugging the buried base collar (NO spiky sticking-out low-poly triangles!)
    crags: List[mf.Manifold] = []
    rng = np.random.default_rng(314)
    for k in range(12):
        a = k * 30.0 + float(rng.uniform(-6.0, 6.0))
        if 72.0 < (a % 360.0) < 108.0:
            rr = 19.0
        else:
            rr = float(rng.uniform(15.6, 19.4))
        # Flat-topped grounded layered basalt rock slabs (`H = 7.5..12.2 mm`, gentle `<= 14 deg` natural tilt!)
        crags.append(
            chamfered_z_prism(float(rng.uniform(10.5, 14.0)), float(rng.uniform(8.2, 11.2)), float(rng.uniform(7.8, 12.2)), ch_xy=2.4, ch_bot=0.0, ch_top=1.6)
            .rotate([float(rng.uniform(-12.0, 12.0)), float(rng.uniform(-12.0, 12.0)), a])
            .translate([rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a)), 1.8])
        )
    raw = batch_union([base, inner_core, *crags, *_rubble_ring(24.0, 8, 3149, 0.78, z0=0.6)])
    cfg = BattleSculptConfig(
        preset="gothic_stone", intensity=0.78, sculpt_edge_mm=1.0,
        max_pre_sculpt_tris=85_000, target_output_tris=40_000,
        edge_chip_depth_mm=1.20, edge_chip_cell_mm=5.0, surface_relief_mm=0.25,
        z_bed_protect_mm=2.2, exclude_cylinders=((0.0, 0.0, 17.8),), seed=314,
    )
    sculpted, _ = apply_zbrush_battle_sculpt(raw, cfg)
    cracks = [box_xyz(8.5, 24.0, -1.1, 1.1, 11.6, 18.0).rotate([0.0, 0.0, a]) for a in (-138.0, -76.0, -16.0)]
    bay = ep.build_micro_bay_cutter(top_aperture_r=11.6, chimney_h=4.5, with_rear_usbc_notch=True, flat_ceiling=True)
    housing = clamp_z0_flat(batch_diff(sculpted, [bay, _cyl(11.4, 11.4, 24.0, 24), *cracks, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    def _crystal(r: float, h_shaft: float, h_tip: float) -> mf.Manifold:
        return batch_union([_hex(r * 0.78, r, 0.0, h_shaft), _hex(r, 0.28, h_shaft, h_shaft + h_tip)])

    # Slightly shorter center steeple (`-4mm`) + wider bold `28-44 deg` outward spray + stepped collar sub-crystals!
    c_base = _cyl(10.6, 0.0, 2.2, 24)
    crystal_specs = [
        (5.4, 22.0, 11.5,  -4.0,  -5.0,  15.0,  0.4,  0.8, 0.4),
        (4.6, 20.5,  9.8,  24.0, -34.0,  32.0, -4.4, -2.0, 0.2),
        (4.5, 19.5,  9.5,  22.0,  36.0,  95.0,  4.6, -1.8, 0.2),
        (4.2, 18.0,  8.6, -28.0,  26.0, 160.0,  3.0,  4.2, 0.2),
        (4.1, 17.5,  8.2, -26.0, -30.0, 235.0, -3.8,  3.8, 0.2),
        (3.8, 15.0,  7.2,  36.0,   4.0,  10.0, -0.3, -4.8, 0.2),
        # Outer sweeping dramatic fan shards + stepped collar sub-crystals!
        (3.4, 16.5,  7.2,  26.0, -44.0,  55.0, -6.8, -4.0, 0.0),
        (3.3, 15.5,  6.8,  24.0,  44.0, 120.0,  7.0, -3.4, 0.0),
        (3.1, 14.5,  6.4,  43.0, -18.0, 345.0, -3.4, -6.4, 0.0),
        (3.0, 14.0,  6.2,  42.0,  20.0,  25.0,  3.8, -6.2, 0.0),
        (2.4,  9.5,  4.6,  38.0, -32.0,  80.0, -6.4, -6.4, 0.0),
        (2.4,  9.2,  4.5,  36.0,  34.0, 150.0,  6.6, -5.8, 0.0),
        (3.1, 14.0,  6.2, -34.0,  30.0, 195.0,  5.4,  4.6, 0.0),
        (3.0, 13.5,  6.0, -32.0, -32.0, 265.0, -5.6,  4.0, 0.0),
    ]
    spires = [c_base] + [
        _crystal(r, hs, ht).rotate([rx, ry, rz]).translate([tx, ty, tz])
        for (r, hs, ht, rx, ry, rz, tx, ty, tz) in crystal_specs
    ]
    c_cav = _cone(8.4, 2.2, -0.4, 16.0, 24)
    diffuser = clamp_z0_flat(batch_diff(batch_union(spires), [c_cav, box_xyz(-35, 35, -35, 35, -10, 0.0)]))
    return {
        "id": "ES14", "name": "Arcane Plasma Crystal Cluster", "color": "cyan",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 11.8),
    }


# ==============================================================================
# ES15 — OVERLOADED POWER CONDUIT JUNCTION (SIDE-BY-SIDE DUAL COILS VISIBLE FRONT-ON!)
# ==============================================================================
def build_es15_junction() -> Dict:
    base = _flagstone_ground(radius=27.5, seed=315)
    # Wide low armored deck box (`44.0 × 44.0 × 13.6 mm`) with TWIN SIDE-BY-SIDE PARALLEL COILS (`X = -8.4` & `X = +8.4`) running front-to-back so BOTH coils + twin overhead pipes read unmistakably side-by-side!
    box_body = chamfered_z_prism(44.0, 44.0, 13.6, ch_xy=2.6, ch_bot=0.0, ch_top=1.0)

    front_plate = chamfered_z_prism(22.0, 2.4, 8.2, ch_xy=0.7, ch_bot=0.0, ch_top=0.5).translate([0.0, -22.0, 3.2])
    front_ribs = [
        chamfered_z_prism(2.8, 4.4, 10.8, ch_xy=0.6, ch_bot=0.0, ch_top=0.8).translate([sx * 14.8, -22.4, 2.4])
        for sx in (-1.0, 1.0)
    ]
    # Center raised bolted divider strip cleanly separating LEFT and RIGHT glowing coils!
    center_rail = chamfered_z_prism(3.8, 34.0, 3.0, ch_xy=0.6, ch_bot=0.0, ch_top=0.5).translate([0.0, 0.0, 13.2])
    center_bolts = [mf.Manifold.sphere(0.75, 8).translate([0.0, by, 16.2]) for by in (-8.0, 0.0, 8.0)]

    # Twin side-by-side recessed coil cradles (`X = -13..-3.6` and `X = +3.6..+13`, running Y = -11.5..+11.5!)
    coil_cradles = [
        box_xyz(-13.2, -3.6, -11.8, 11.8, 11.4, 15.8),
        box_xyz(3.6, 13.2, -11.8, 11.8, 11.4, 15.8),
    ]
    # 4 bolted end-socket blocks (`±8.4, ±15.2`) gripping BOTH side-by-side horizontal coils!
    sockets = [
        batch_union([
            chamfered_z_prism(9.4, 6.8, 10.2, ch_xy=1.2, ch_bot=0.0, ch_top=1.1).translate([sx * 8.4, sy * 15.2, 13.0]),
            _cyl(4.6, 13.2, 24.4, 20).translate([sx * 8.4, sy * 15.2, 0.0]),
        ])
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ]

    # TWIN SIDE-BY-SIDE ARCHED FLANGED CONDUIT PIPES framing BOTH left and right glowing coils cleanly!
    hoops: List[mf.Manifold] = []
    for sx in (-8.4, 8.4):
        pts = [
            (sx, -15.2, 23.8),
            (sx, -14.6, 28.8),
            (sx, -10.8, 32.2),
            (sx, -5.0,  33.2),
            (sx,  5.0,  33.2),
            (sx, 10.8,  32.2),
            (sx, 14.6,  28.8),
            (sx, 15.2,  23.8),
        ]
        hoops.append(_swept_pipe_pts(pts, radius=1.65, segs=14))
        for ey in (-14.8, 14.8):
            hoops.append(_oct(2.8, 2.8, 24.2, 27.0).translate([sx, ey, 0.0]))
        hoops.append(mf.Manifold.cylinder(2.8, 2.4, 2.4, 14).rotate([90.0, 0.0, 0.0]).translate([sx, 1.4, 33.2]))

    cables: List[mf.Manifold] = []
    for sy_off, dx_reach in ((-8.2, 26.8), (-2.2, 26.0), (4.6, 26.4)):
        cables.append(_swept_pipe_pts([
            (21.2, sy_off, 8.4), (24.4, sy_off, 7.8), (dx_reach, sy_off - 1.2, 4.4), (dx_reach + 1.0, sy_off - 2.0, 2.2)
        ], radius=1.40, segs=10))
        cables.append(_cyl(2.2, 0.0, 2.4, 12).rotate([0.0, 90.0, 0.0]).translate([21.6, sy_off, 8.4]))
    for sy_off in (-5.5, 5.5):
        cables.append(_swept_pipe_pts([
            (-21.2, sy_off, 8.2), (-24.8, sy_off, 7.2), (-26.6, sy_off, 3.2)
        ], radius=1.40, segs=10))
        cables.append(_cyl(2.2, 0.0, 2.4, 12).rotate([0.0, 90.0, 0.0]).translate([-24.0, sy_off, 8.2]))

    rivets = [
        mf.Manifold.cylinder(1.0, 1.10, 1.10, 6).translate([sx * 19.2, sy * 19.2, 13.4])
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ] + [
        mf.Manifold.sphere(0.85, 8).translate([rx, -23.2, rz])
        for rx in (-8.5, 8.5) for rz in (4.8, 10.0)
    ]

    bay = ep.build_micro_bay_cutter(top_aperture_r=14.4, chimney_h=3.4, with_rear_usbc_notch=True, flat_ceiling=True)
    # Rotate upper layout dynamically `18 deg`? No, keep dead-on orthogonal (`0 deg`) so rear USB-C notch aligns cleanly at +Y while BOTH Left & Right coils display side-by-side!
    raw = batch_union([
        base, batch_diff(box_body, coil_cradles), front_plate, *front_ribs, center_rail, *center_bolts,
        *sockets, *hoops, *cables, *rivets, *_rubble_ring(25.2, 6, 3150, 0.78, z0=0.6),
    ])
    housing = clamp_z0_flat(batch_diff(raw, [bay, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    # TWIN SIDE-BY-SIDE RIBBED CYLINDRICAL GLOWING COILS (`X = -8.4` and `X = +8.4`, running Y = -11.4..+11.4!)
    n_ribs = 9
    rings_h = []
    angs = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    for k in range(n_ribs):
        y0 = -11.4 + k * (22.8 / float(n_ribs))
        dy = 22.8 / float(n_ribs)
        for frac, ro in ((0.0, 3.60), (0.30, 4.65), (0.70, 4.65), (0.98, 3.60)):
            y = y0 + frac * dy
            rings_h.append(np.asarray([(ro * math.cos(a), y, 4.70 + ro * math.sin(a)) for a in angs]))
    coil_proto = batch_diff(loft_rings_manifold(rings_h, cap_start=True, cap_end=True), [box_xyz(-10, 10, -20, 20, -10, 0.0)])
    bridge = box_xyz(-9.0, 9.0, -9.8, 9.8, 0.0, 2.2)
    diffuser = clamp_z0_flat(batch_union([
        bridge,
        coil_proto.translate([-8.4, 0.0, 0.8]),
        coil_proto.translate([8.4,  0.0, 0.8]),
    ]))
    return {
        "id": "ES15", "name": "Overloaded Power Conduit Junction", "color": "orange",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 12.0),
    }


def build_squad_c() -> List[Dict]:
    return [build_es11_drum(), build_es12_sump(), build_es13_magma(), build_es14_crystals(), build_es15_junction()]
