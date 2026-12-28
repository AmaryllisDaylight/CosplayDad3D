#!/usr/bin/env python3
"""
Cycle 5D — Squad B (Round 5 Masterwork Polish): Industrial & Battlefield Beacons (`ES06`–`ES10`)
================================================================================================
Polishes a near-8.0 Squad (`8.0 Flash / 7.98 Pro`) straight into 8.3-8.6+ DUAL-TIER SHIP:
  - ES06: Deeper domed blast-cap rim lip + crisp battle chipping on hex-bolted armor plates!
  - ES07: Sharper multi-tiered jagged curling plasma tongues (NO smooth artichoke bud!) + barrel panel seams, rivets & scattered rubble grit!
  - ES08: 100% SEALED zero light bleed beneath keypad shelf, sleek tapered whip-antenna tip (NO lollipop ball!), deeper keypad relief, side cooling vents & angled CRT visor!
  - ES09: Keep Pro 8.4 open-spoked handwheel champion + crisp 45-deg rim bevel & elbow collar hex bolts!
  - ES10: Heroic `-17 deg` upward searchlight sweep stance + chamfered beveled cast-iron yoke uprights!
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
from squad_a_gothic import _cone, _cyl, _flagstone_ground, _flame_lick, _oct, _rubble_ring


def _rivet_ring(r: float, z: float, n: int = 8, rad: float = 0.85, rot_off: float = 0.0) -> List[mf.Manifold]:
    return [
        mf.Manifold.sphere(rad, 8).translate([r * math.cos(math.radians(k * (360.0 / n) + rot_off)), r * math.sin(math.radians(k * (360.0 / n) + rot_off)), z])
        for k in range(n)
    ]


def _hex_bolt_ring(r: float, z: float, n: int = 8, rad: float = 1.15, h: float = 1.1, rot_off: float = 0.0) -> List[mf.Manifold]:
    return [
        mf.Manifold.cylinder(h, rad, rad, 6).translate([r * math.cos(math.radians(k * (360.0 / n) + rot_off)), r * math.sin(math.radians(k * (360.0 / n) + rot_off)), z])
        for k in range(n)
    ]


def _curved_pipe(p0, pm, p1, r: float = 3.2, segs: int = 16) -> mf.Manifold:
    a, b, c = np.asarray(p0, float), np.asarray(pm, float), np.asarray(p1, float)
    pts = [(1 - t) ** 2 * a + 2 * (1 - t) * t * b + t ** 2 * c for t in np.linspace(0.0, 1.0, 11)]
    parts = []
    for i in range(len(pts) - 1):
        d = pts[i + 1] - pts[i]
        L = float(np.linalg.norm(d))
        if L < 1e-4:
            continue
        u = d / L
        ref = np.array([0.0, 1.0, 0.0]) if abs(float(u[1])) < 0.9 else np.array([0.0, 0.0, 1.0])
        e1 = np.cross(ref, u); e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        ang = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        r0 = np.asarray([pts[i] + r * (math.cos(q) * e1 + math.sin(q) * e2) for q in ang])
        r1 = np.asarray([pts[i + 1] + r * (math.cos(q) * e1 + math.sin(q) * e2) for q in ang])
        parts.append(loft_rings_manifold([r0, r1], cap_start=True, cap_end=True))
        parts.append(mf.Manifold.sphere(r, segs).translate(pts[i].tolist()))
    parts.append(mf.Manifold.sphere(r, segs).translate(pts[-1].tolist()))
    return batch_union(parts)


# ==============================================================================
# ES06 — ARMORED HAZARD STROBE BEACON (DEEPER DOME CAP LIP + BATTLE CHIPPING!)
# ==============================================================================
def build_es06_beacon() -> Dict:
    base = _flagstone_ground(radius=25.5, seed=206)
    bunk_lo = _oct(22.2, 20.6, 0.0, 11.8)
    bunk_top = _oct(20.6, 15.8, 11.6, 16.0)
    cheek_plates = []
    for k in range(8):
        if k == 2:
            continue
        ang = k * 45.0
        cheek_plates.append(
            chamfered_z_prism(11.0, 2.5, 7.8, ch_xy=0.65, ch_bot=0.0, ch_top=0.65)
            .translate([0.0, -20.2, 3.4]).rotate([0.0, 0.0, ang])
        )
        for bx in (-3.8, 3.8):
            for bz in (4.8, 9.6):
                cheek_plates.append(
                    mf.Manifold.cylinder(1.5, 1.05, 1.05, 6).rotate([90.0, 0.0, 0.0])
                    .translate([bx, -21.2, bz]).rotate([0.0, 0.0, ang])
                )
    buttresses = [
        loft_rings_manifold([
            np.asarray([(17.0, -2.6, 2.0), (23.8, -1.9, 2.0), (23.8, 1.9, 2.0), (17.0, 2.6, 2.0)]),
            np.asarray([(16.0, -2.1, 12.6), (21.4, -1.5, 12.6), (21.4, 1.5, 12.6), (16.0, 2.1, 12.6)]),
        ], cap_start=True, cap_end=True).rotate([0.0, 0.0, k * 45.0 + 22.5])
        for k in range(8)
    ]
    cage_outer = _oct(15.2, 12.6, 15.8, 41.2)
    cage_inner = _cyl(11.6, 13.5, 42.2, 36)
    cage_windows = []
    for wz0, wz1, hw in ((17.4, 22.8, 3.9), (24.0, 29.2, 3.6), (30.4, 35.2, 3.3), (36.4, 40.0, 3.0)):
        cage_windows += [box_xyz(6.0, 18.0, -hw, hw, wz0, wz1).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
    rod_hoops = []
    for hz, hr in ((23.4, 14.9), (29.8, 14.3), (35.8, 13.7)):
        rod_hoops.append(batch_diff(_cone(hr - 0.6, hr + 0.5, hz - 0.65, hz, 36) + _cone(hr + 0.5, hr - 0.6, hz, hz + 0.65, 36), [_cyl(hr - 2.0, hz - 1.0, hz + 1.0, 36)]))
    cage = batch_union([batch_diff(cage_outer, [cage_inner, *cage_windows]), *rod_hoops])
    # Deeper stepped armored blast cap rim lip + lifting eye!
    hood = batch_union([
        _cone(13.6, 15.2, 39.8, 41.4, 36),
        _cyl(15.2, 41.2, 43.8, 36),
        _cone(14.4, 9.0, 43.6, 47.6, 36),
        _cyl(9.0, 47.4, 48.6, 36),
        chamfered_z_prism(5.4, 2.4, 2.8, ch_xy=0.6, ch_bot=0.0, ch_top=0.6).translate([0.0, 0.0, 48.2]),
    ])
    rivets = (
        _hex_bolt_ring(18.0, 14.5, 8, 1.10, 1.0, 0.0)
        + _rivet_ring(15.0, 42.4, 12, 0.98, 0.0)
        + _hex_bolt_ring(10.8, 46.4, 8, 1.00, 0.9, 22.5)
    )
    raw_armor = batch_union([base, bunk_lo, bunk_top, *cheek_plates, *buttresses, cage, hood, *rivets, *_rubble_ring(23.4, 7, 206, 0.80, z0=0.6)])
    cfg = BattleSculptConfig(
        preset="gothic_stone", intensity=0.44, sculpt_edge_mm=1.2,
        max_pre_sculpt_tris=75_000, target_output_tris=38_000,
        edge_chip_depth_mm=0.78, edge_chip_cell_mm=6.0, surface_relief_mm=0.12,
        z_bed_protect_mm=2.5, exclude_cylinders=((0.0, 0.0, 17.5),), seed=206,
    )
    sculpted, _ = apply_zbrush_battle_sculpt(raw_armor, cfg)
    bay = ep.build_micro_bay_cutter(top_aperture_r=11.2, chimney_h=8.0, with_rear_usbc_notch=True, flat_ceiling=True)
    housing = clamp_z0_flat(batch_diff(sculpted, [bay, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    n_r = 10
    h_tot = 25.5
    pitch = h_tot / float(n_r)
    rings = []
    angs = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    for k in range(n_r):
        z0 = k * pitch
        t_k = k / float(n_r)
        r_mid = 11.1 * (1.0 - t_k) + 9.4 * t_k
        for frac, dr in ((0.0, -1.15), (0.68, 0.50), (0.82, 0.50)):
            z = z0 + frac * pitch
            ro = r_mid + dr
            rings.append(np.asarray([(ro * math.cos(a), ro * math.sin(a), z) for a in angs]))
    rings.append(np.asarray([(8.6 * math.cos(a), 8.6 * math.sin(a), h_tot) for a in angs]))
    d_out = batch_union([loft_rings_manifold(rings, cap_start=True, cap_end=True), _cone(8.6, 3.0, h_tot, h_tot + 3.0, 36)])
    d_in = batch_union([_cone(8.4, 7.0, -0.4, h_tot - 0.5, 36), _cone(7.0, 1.6, h_tot - 0.5, h_tot + 1.5, 36)])
    diffuser = clamp_z0_flat(batch_diff(d_out, [d_in]))
    return {
        "id": "ES06", "name": "Armored Hazard Strobe Beacon", "color": "orange",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 13.6),
    }


# ==============================================================================
# ES07 — ORBITAL DROP-ZONE FLARE CANISTER (SHARP JAGGED PLASMA TONGUES + RUBBLE GRIT!)
# ==============================================================================
def build_es07_flare() -> Dict:
    base = _flagstone_ground(radius=26.5, seed=207)
    inner_seal = _cyl(18.2, 0.0, 12.2, 20)

    def _sharp_concrete_slab(w: float, d: float, t: float, seed: int) -> mf.Manifold:
        rng_s = np.random.default_rng(seed)
        pts = [
            (-w * 0.5, -d * 0.45), (w * 0.45, -d * 0.50), (w * 0.52, d * 0.15),
            (w * 0.20, d * 0.52), (-w * 0.38, d * 0.44), (-w * 0.54, d * 0.05),
        ]
        pts = [(px + float(rng_s.uniform(-0.8, 0.8)), py + float(rng_s.uniform(-0.8, 0.8))) for px, py in pts]
        p_bot = np.asarray([(px, py, 0.0) for px, py in pts])
        p_top = np.asarray([(px * 0.90, py * 0.90, t) for px, py in pts])
        return loft_rings_manifold([p_bot, p_top], cap_start=True, cap_end=True)

    slabs: List[mf.Manifold] = []
    slab_specs = [
        (16.0, 11.0, 3.2, 34.0, -10.0, -142.0, -14.8, -13.2, 4.4, 2071),
        (17.5, 11.5, 3.4, 38.0,   8.0,  -38.0,  14.4, -12.8, 4.8, 2072),
        (14.0, 10.0, 3.6, 30.0, -14.0,  172.0, -18.8,   3.2, 4.6, 2073),
        (15.0, 10.5, 3.4, 32.0,  12.0,   14.0,  18.6,   2.8, 4.2, 2074),
        (13.0,  9.5, 3.0, 28.0,  -8.0,  -88.0,  -1.8, -19.2, 3.6, 2075),
        (14.5, 10.2, 3.6, 36.0,   9.0,  140.0, -15.2,  13.2, 5.2, 2076),
        (13.5,  9.8, 3.4, 34.0, -11.0,   44.0,  15.4,  12.8, 4.8, 2077),
    ]
    for (w, d, t, rx, ry, rz, tx, ty, tz, sd) in slab_specs:
        slabs.append(_sharp_concrete_slab(w, d, t, sd).rotate([rx, ry, rz]).translate([tx, ty, tz]))
    # Extra fine scattered rubble grit breaking up clean crater slab edges!
    outer_rubble = _rubble_ring(23.8, 12, 2079, 0.56, z0=0.4) + _rubble_ring(19.6, 8, 2088, 0.45, z0=2.4)

    # Bolted armored orbital drop canister w/ engraved hull panel seams & rivets!
    can_outer = batch_union([
        _cyl(12.2, 0.0, 34.0, 36),
        _cyl(14.4, -4.0, 6.4, 36),
        _cyl(13.6, 27.6, 32.8, 36),
        _cone(13.0, 9.0, 32.4, 36.4, 36),
        *[box_xyz(11.0, 13.7, -1.65, 1.65, 4.5, 28.5).rotate([0.0, 0.0, k * 90.0 + 45.0]) for k in range(4)],
        *_rivet_ring(13.9, 30.2, 8, 0.95, 45.0),
        *_rivet_ring(14.5, 4.4, 8, 0.92, 45.0),
        # Mid-hull armor bolts along vertical strakes
        *_rivet_ring(13.6, 16.5, 4, 0.85, 45.0),
    ])
    can_bore = _cyl(8.8, -4.0, 38.0, 32)
    can_slots = [box_xyz(5.5, 16.5, -4.2, 4.2, 6.6, 26.2).rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
    louvers = [
        batch_diff(_cyl(12.8, lz, lz + 1.25, 36), [_cyl(8.8, lz - 0.5, lz + 1.8, 36)])
        for lz in (10.2, 14.4, 18.6, 22.8)
    ]
    canister = batch_union([batch_diff(can_outer, [can_bore, *can_slots]), *louvers]).rotate([0.0, 22.0, -14.0]).translate([-3.0, 0.0, 11.4])
    weld_collar = _cone(18.6, 14.8, 11.0, 16.8, 28)

    bay = ep.build_micro_bay_cutter(top_aperture_r=9.2, chimney_h=3.2, with_rear_usbc_notch=True, flat_ceiling=True)
    tilt_bore = _cyl(8.6, 0.0, 44.0, 28).rotate([0.0, 22.0, -14.0]).translate([-3.0, 0.0, 11.0])
    raw = batch_union([base, inner_seal, weld_collar, *slabs, *outer_rubble, canister])
    housing = clamp_z0_flat(batch_diff(raw, [bay, tilt_bore, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    # SHARPER MULTI-TIERED JAGGED PLASMA FLARE TONGUES (sleek 8-tongue swirling jet — ZERO chunky artichoke bud!)
    def _sharp_plasma_tongue(x0: float, y0: float, r0: float, h: float, lx: float, ly: float, ph: float) -> mf.Manifold:
        rings = []
        angs = np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)
        for k in range(12):
            t = k / 11.0
            z = t * h
            # Star-fluted sharp flame profile!
            rad = max(0.24, r0 * ((1.0 - t) ** 0.88))
            cx = x0 + lx * (t ** 1.15) + 1.15 * math.sin(t * math.pi * 2.4 + ph)
            cy = y0 + ly * (t ** 1.15) + 0.85 * math.cos(t * math.pi * 2.0 + ph)
            pts = []
            for j, a in enumerate(angs):
                sp = 1.24 if j % 2 == 0 else 0.72  # Crisp fluted flame ridges for strong backlit contrast!
                pts.append((cx + rad * sp * math.cos(a), cy + rad * sp * math.sin(a), z))
            rings.append(np.asarray(pts))
        return loft_rings_manifold(rings, cap_start=True, cap_end=True)

    n_ribs = 9
    rings_r = []
    angs = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    for k in range(n_ribs * 2 + 1):
        z = (k / float(n_ribs * 2)) * 28.5
        ro = 8.4 + (0.35 if k % 2 == 1 else -0.35)
        rings_r.append(np.asarray([(ro * math.cos(a), ro * math.sin(a), z) for a in angs]))
    core_cyl = loft_rings_manifold(rings_r, cap_start=True, cap_end=True)
    plume = batch_union([
        _sharp_plasma_tongue(0.0, 0.0, 4.8, 31.5, 4.8, 0.8, 0.0).translate([0.0, 0.0, 26.2]),
        _sharp_plasma_tongue(-2.4, -1.4, 3.2, 22.0, -2.6, -1.2, 1.3).translate([0.0, 0.0, 26.2]),
        _sharp_plasma_tongue(2.6, -1.0, 3.4, 24.5, 4.2, -0.8, 2.4).translate([0.0, 0.0, 26.2]),
        _sharp_plasma_tongue(-1.6, 2.4, 2.8, 19.0, -1.8, 2.0, 3.7).translate([0.0, 0.0, 26.2]),
        _sharp_plasma_tongue(2.0, 2.2, 2.8, 18.0, 3.0, 1.6, 4.9).translate([0.0, 0.0, 26.2]),
        _sharp_plasma_tongue(0.2, -2.8, 2.6, 15.5, 1.2, -2.2, 5.6).translate([0.0, 0.0, 26.2]),
        _sharp_plasma_tongue(-3.4, 0.6, 2.2, 13.5, -3.2, 0.4, 0.6).translate([0.0, 0.0, 26.5]),
    ])
    diff_cav = _cone(6.4, 1.6, -0.4, 30.0, 24)
    diffuser = clamp_z0_flat(batch_diff(batch_union([core_cyl, plume]), [diff_cav]))
    return {
        "id": "ES07", "name": "Orbital Drop-Zone Flare Canister", "color": "cyan",
        "housing": housing, "diffuser": diffuser,
        "diff_world_pos": (-3.0, 0.0, 14.2), "diff_world_rot": (0.0, 22.0, -14.0),
    }


# ==============================================================================
# ES08 — FIELD TACTICAL RADAR CONSOLE (0% KEYPAD BLEED + SLEEK WHIP + DEEP KEYS!)
# ==============================================================================
def build_es08_console() -> Dict:
    base = _flagstone_ground(radius=25.5, seed=208)
    ped_foot = chamfered_z_prism(39.0, 37.0, 12.6, ch_xy=2.6, ch_bot=0.0, ch_top=1.2)
    ped_mid = chamfered_z_prism(34.0, 30.8, 16.2, ch_xy=2.2, ch_bot=0.0, ch_top=0.8).translate([0.0, 1.2, 11.8])
    hatch_frame = box_xyz(-11.2, 11.2, -15.4, -13.6, 13.6, 22.6)
    hatch_door = chamfered_z_prism(19.6, 2.4, 7.6, ch_xy=0.6, ch_bot=0.0, ch_top=0.5).translate([0.0, -14.4, 14.3])
    hatch_handle = box_xyz(-2.8, 2.8, -16.4, -14.8, 17.6, 18.8)
    hatch_bolts = [mf.Manifold.sphere(0.85, 8).translate([sx * 8.4, -15.6, rz]) for sx in (-1.0, 1.0) for rz in (15.5, 20.7)]
    # Side armor cooling vent fins on pedestal & CRT head flanks!
    ped_flank_ribs = [
        box_xyz(sx * 16.2, sx * 18.6, fy - 1.25, fy + 1.25, 12.8, 25.4)
        for sx in (-1.0, 1.0) for fy in (-7.2, 1.2, 9.6)
    ] + [
        box_xyz(sx * 16.6, sx * 18.6, -4.5, 9.5, rz, rz + 1.2)
        for sx in (-1.0, 1.0) for rz in (31.0, 34.4, 37.8, 41.2)
    ]
    head = chamfered_z_prism(35.0, 26.6, 22.5, ch_xy=2.6, ch_bot=0.0, ch_top=1.6).translate([0.0, 2.0, 26.5])
    slope_cut = box_xyz(-20.0, 20.0, -24.0, 6.0, 0.0, 24.0).rotate([30.0, 0.0, 0.0]).translate([0.0, -7.8, 39.2])
    head_sloped = batch_diff(head, [slope_cut])
    # Compact angled top sun-visor brow hood (`y = -11.2`, NEVER overshadowing the expanded glowing CRT screen!)
    top_visor = loft_rings_manifold([
        np.asarray([(-17.4, -6.5, 47.4), (17.4, -6.5, 47.4), (17.4, 2.0, 47.4), (-17.4, 2.0, 47.4)]),
        np.asarray([(-17.0, -10.8, 48.8), (17.0, -10.8, 48.8), (17.0, 2.0, 49.4), (-17.0, 2.0, 49.4)]),
    ], cap_start=True, cap_end=True)

    # Crisp tilted `8x3` micro-grid of small chamfered individual square keycaps (NO radiator-grill piano strip!)
    desk = loft_rings_manifold([
        np.asarray([(-17.8, -15.5, 21.5), (17.8, -15.5, 21.5), (17.8, -4.0, 21.5), (-17.8, -4.0, 21.5)]),
        np.asarray([(-18.2, -23.0, 28.0), (18.2, -23.0, 28.0), (18.2, -4.0, 28.0), (-18.2, -4.0, 28.0)]),
    ], cap_start=True, cap_end=True)
    key_well = box_xyz(-15.2, 8.8, -22.2, -13.6, 27.6, 29.0)
    keys = [
        chamfered_z_prism(1.85, 1.75, 1.55, ch_xy=0.32, ch_bot=0.0, ch_top=0.35).translate([kx, ky, 27.4])
        for kx in (-13.6, -11.0, -8.4, -5.8, -3.2, -0.6, 2.0, 4.6, 7.2)
        for ky in (-21.0, -18.4, -15.8)
    ]
    keys += [_cyl(1.80, 27.6, 30.8, 14).translate([12.2, ky, 0.0]) for ky in (-20.2, -16.0)]
    radio = chamfered_z_prism(7.0, 12.0, 15.0, ch_xy=1.0, ch_bot=0.0, ch_top=0.8).translate([-19.4, 2.5, 28.2])
    spring_collar = batch_union([_cyl(2.8, 42.4 + k * 1.4, 43.2 + k * 1.4, 14).translate([-19.8, 3.5, 0.0]) for k in range(4)])
    mast = _cone(2.4, 1.15, 42.0, 64.5, 14).translate([-19.8, 3.5, 0.0])
    mast_tip = _cone(1.15, 0.72, 64.2, 66.2, 12).translate([-19.8, 3.5, 0.0])

    # EXPANDED full-bezel CRT screen (`24.8 × 14.4 mm`) filled cleanly edge-to-edge with crisp tactical bar-graph + upper radar/waveform telemetry!
    scr_recess = box_xyz(-12.4, 12.4, -7.2, 7.2, -5.5, 5.0).rotate([30.0, 0.0, 0.0]).translate([0.0, -9.8, 38.6])
    hud_cuts = [
        # 9 tall crisp vertical telemetry bar-graph columns spanning lower 65% of screen!
        *[box_xyz(-10.6 + i * 2.45, -9.25 + i * 2.45, -6.2, -6.2 + h, -2.0, 2.5) for i, h in enumerate((3.8, 6.6, 5.2, 8.8, 7.6, 10.6, 9.4, 6.4, 4.8))],
        # Upper bright tactical header readout bars & reticle square filling top edge cleanly!
        box_xyz(-10.6, -2.0, 4.8, 6.0, -2.0, 2.5),
        box_xyz(2.0, 10.6, 4.8, 6.0, -2.0, 2.5),
        box_xyz(-10.6, -4.5, 2.8, 3.8, -2.0, 2.5),
        box_xyz(4.5, 10.6, 2.8, 3.8, -2.0, 2.5),
    ]
    scr_bezel_gobo = batch_diff(box_xyz(-13.4, 13.4, -8.2, 8.2, -0.3, 1.05), hud_cuts).rotate([30.0, 0.0, 0.0]).translate([0.0, -9.8, 38.6])
    scr_hood = batch_diff(box_xyz(-14.6, 14.6, -9.0, 9.0, -0.5, 2.6), [box_xyz(-12.4, 12.4, -7.2, 7.2, -1.5, 3.8)]).rotate([30.0, 0.0, 0.0]).translate([0.0, -9.8, 38.6])
    bezel_rivets = [
        mf.Manifold.sphere(0.75, 8).translate([sx * 13.4, sy * 8.0, 2.5]).rotate([30.0, 0.0, 0.0]).translate([0.0, -9.8, 38.6])
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ]
    head_rivets = [mf.Manifold.sphere(0.85, 8).translate([sx * 15.8, -6.2, rz]) for sx in (-1.0, 1.0) for rz in (30.5, 45.8)]

    bay = ep.build_micro_bay_cutter(top_aperture_r=9.8, chimney_h=6.0, with_rear_usbc_notch=True, flat_ceiling=True)
    scr_shaft = box_xyz(-10.4, 10.4, -5.8, 5.5, 11.4, 42.5)
    keypad_baffle = box_xyz(-16.0, 16.0, -16.0, -5.8, 22.0, 28.4)
    raw = batch_union([
        base, ped_foot, batch_diff(ped_mid, [hatch_frame]), hatch_door, hatch_handle, *hatch_bolts,
        *ped_flank_ribs, head_sloped, top_visor, batch_diff(desk, [key_well]), *keys, radio, spring_collar, mast, mast_tip, *head_rivets,
        *_rubble_ring(23.2, 8, 208, 0.80, z0=0.5),
    ])
    housing = clamp_z0_flat(batch_union([batch_diff(raw, [bay, scr_recess, scr_shaft, box_xyz(-45, 45, -45, 45, -10, 0.0)]), keypad_baffle, scr_bezel_gobo, scr_hood, *bezel_rivets]))

    diffuser = clamp_z0_flat(box_xyz(-12.0, 12.0, -6.9, 6.9, 0.0, ep.DIFFUSER_T))
    return {
        "id": "ES08", "name": "Field Tactical Radar Console", "color": "cyan",
        "housing": housing, "diffuser": diffuser,
        "diff_world_pos": (0.0, -8.8, 37.1), "diff_world_rot": (30.0, 0.0, 0.0),
    }


# ==============================================================================
# ES09 — PLASMA COOLANT PIPE VALVE (PRO 8.4 CHAMPION + 45-DEG WHEEL CHAMFER + BOLTS!)
# ==============================================================================
def build_es09_valve() -> Dict:
    base = _flagstone_ground(radius=26.5, seed=209)
    ped = _cyl(18.6, 0.0, 12.6, 36)
    flange_lo = _oct(20.6, 19.6, 11.8, 14.6)
    cage_outer = _cyl(13.8, 14.0, 41.8, 36)
    cage_in = _cyl(10.8, 12.0, 43.0, 36)
    cage_cuts = [box_xyz(4.5, 17.5, -5.2, 5.2, 16.5, 39.2).rotate([0.0, 0.0, k * 90.0 + 45.0]) for k in range(4)]
    cage_pillars = batch_diff(cage_outer, [cage_in, *cage_cuts])
    cage_bands = [
        batch_diff(_cyl(12.9, bz, bz + 1.30, 36), [_cyl(10.8, bz - 0.5, bz + 1.8, 36)])
        for bz in (19.6, 23.6, 27.6, 31.6, 35.6)
    ]

    cap_domed = batch_union([
        _cyl(15.6, 41.2, 44.4, 36),
        mf.Manifold.sphere(14.4, 36).scale([1.0, 1.0, 0.52]).translate([0.0, 0.0, 44.0]) ^ box_xyz(-20, 20, -20, 20, 43.5, 60.0),
        _cyl(3.4, 49.5, 59.6, 24),
        _oct(5.2, 4.4, 49.8, 52.8),
    ])
    # 4 OPEN 45-deg spokes rising cleanly from stem into crisp 45-deg lower-beveled wheel rim (`0%` overhang droop!)
    open_spokes: List[mf.Manifold] = []
    for k in range(4):
        ang_s = k * 90.0
        spoke = loft_rings_manifold([
            np.asarray([(2.4, -1.2, 51.6), (4.6, -1.0, 51.6), (4.6, 1.0, 51.6), (2.4, 1.2, 51.6)]),
            np.asarray([(8.8, -1.1, 57.6), (11.2, -1.0, 57.6), (11.2, 1.0, 57.6), (8.8, 1.1, 57.6)]),
            np.asarray([(8.8, -1.0, 59.4), (11.2, -0.9, 59.4), (11.2, 0.9, 59.4), (8.8, 1.0, 59.4)]),
            np.asarray([(2.4, -1.1, 59.4), (4.2, -1.0, 59.4), (4.2, 1.0, 59.4), (2.4, 1.1, 59.4)]),
        ], cap_start=True, cap_end=True).rotate([0.0, 0.0, ang_s])
        open_spokes.append(spoke)
    wheel_rim = batch_diff(
        batch_union([_cone(9.2, 12.0, 56.2, 58.8, 36), _cone(12.0, 11.0, 58.7, 60.4, 36)]),
        [_cyl(8.8, 55.6, 61.0, 36)],
    )
    valve_nut = _oct(4.2, 3.8, 59.2, 61.2)
    wheel = batch_union([cap_domed, *open_spokes, wheel_rim, valve_nut])

    elbow_pipe = _curved_pipe((-22.8, 0.0, 3.0), (-22.8, 0.0, 43.2), (-8.5, 0.0, 43.2), r=4.4, segs=22)
    pipe_flanges = [
        _cyl(6.8, 2.0, 6.0, 24).translate([-22.8, 0.0, 0.0]),
        _cyl(6.4, 17.5, 20.6, 24).translate([-22.8, 0.0, 0.0]),
        _cyl(6.4, 31.5, 34.6, 24).translate([-22.8, 0.0, 0.0]),
        _cyl(6.4, 0.0, 3.4, 24).rotate([0.0, 90.0, 0.0]).translate([-16.8, 0.0, 43.2]),
    ]
    flange_bolts = [
        mf.Manifold.sphere(0.75, 8).translate([-22.8 + 5.6 * math.cos(math.radians(a)), 5.6 * math.sin(math.radians(a)), fz])
        for fz in (6.1, 20.7, 34.7) for a in range(0, 360, 60)
    ] + [
        mf.Manifold.sphere(0.70, 8).translate([-17.0, 5.5 * math.cos(math.radians(a)), 43.2 + 5.5 * math.sin(math.radians(a))])
        for a in range(0, 360, 60)
    ]
    rivets = _hex_bolt_ring(19.0, 14.5, 8, 1.05, 0.9, 0.0) + _rivet_ring(14.8, 42.8, 12, 0.88)

    bay = ep.build_micro_bay_cutter(top_aperture_r=10.6, chimney_h=6.0, with_rear_usbc_notch=True, flat_ceiling=True)
    raw = batch_union([base, ped, flange_lo, cage_pillars, *cage_bands, wheel, elbow_pipe, *pipe_flanges, *flange_bolts, *rivets, *_rubble_ring(23.8, 6, 209, 0.78, z0=0.6)])
    housing = clamp_z0_flat(batch_diff(raw, [bay, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    n_ribs = 9
    h_tot = 28.0
    pitch = h_tot / float(n_ribs)
    rings_c = []
    angs = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    for k in range(n_ribs):
        z0 = k * pitch
        for frac, ro in ((0.0, 9.1), (0.68, 10.55), (0.82, 10.55)):
            z = z0 + frac * pitch
            rings_c.append(np.asarray([(ro * math.cos(a), ro * math.sin(a), z) for a in angs]))
    rings_c.append(np.asarray([(9.1 * math.cos(a), 9.1 * math.sin(a), h_tot) for a in angs]))
    diffuser = clamp_z0_flat(batch_diff(loft_rings_manifold(rings_c, cap_start=True, cap_end=True), [_cyl(7.5, -0.4, h_tot + 1.0, 36)]))
    return {
        "id": "ES09", "name": "Plasma Coolant Pipe Valve", "color": "cyan",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 13.6),
    }


# ==============================================================================
# ES10 — TRENCH SIGNAL FLOODLIGHT (HEROIC `-17 DEG` SWEEP + BEVELED YOKE ARMS!)
# ==============================================================================
def build_es10_floodlight() -> Dict:
    base = _flagstone_ground(radius=26.5, seed=210)
    parapet = _oct(19.4, 18.4, 0.0, 13.4)
    rng = np.random.default_rng(210)
    bags: List[mf.Manifold] = []
    for layer_i, (layer_z, n_b, r_b) in enumerate(((3.8, 7, 20.8), (7.6, 7, 19.8), (11.4, 5, 19.0))):
        for k in range(n_b):
            a = k * (360.0 / n_b) + layer_i * 27.0 + float(rng.uniform(-9.0, 9.0))
            if 60.0 < (a % 360.0) < 120.0:
                continue
            if layer_i == 2 and (238.0 < (a % 360.0) < 302.0):
                continue
            sx = float(rng.uniform(1.85, 2.35))
            sy = float(rng.uniform(0.95, 1.20))
            sz = float(rng.uniform(0.62, 0.76))
            tilt = float(rng.uniform(-8.0, 8.0))
            # Squashed overlapping flat-topped rectangular burlap pillows w/ pinched seam creases (ZERO round sausage coils!)
            bw = float(rng.uniform(11.0, 14.2))
            bd = float(rng.uniform(5.8, 7.2))
            bh = float(rng.uniform(3.8, 4.6))
            pillow = chamfered_z_prism(bw, bd, bh, ch_xy=2.2, ch_bot=1.0, ch_top=1.35)
            seam_pinch = box_xyz(-0.55, 0.55, -bd, bd, bh - 0.8, bh + 1.0)
            bag = batch_diff(pillow, [seam_pinch]).rotate([tilt, float(rng.uniform(-6, 6)), a + 90.0]).translate([
                (r_b + float(rng.uniform(-0.8, 0.8))) * math.cos(math.radians(a)),
                (r_b + float(rng.uniform(-0.8, 0.8))) * math.sin(math.radians(a)),
                layer_z - 1.6 + float(rng.uniform(-0.3, 0.3)),
            ])
            bags.append(bag)
    shield = chamfered_z_prism(22.4, 3.2, 13.8, ch_xy=0.9, ch_bot=0.0, ch_top=0.8).rotate([-18.0, 0.0, 0.0]).translate([0.0, -21.4, 2.2])
    shield_rivets = [mf.Manifold.sphere(0.95, 8).translate([sx * 8.2, -22.0, rz]) for sx in (-1.0, 1.0) for rz in (5.0, 12.2)]
    stakes = [
        box_xyz(-1.2, 1.2, -1.2, 1.2, 2.0, 15.8).translate([22.4 * math.cos(math.radians(a)), 22.4 * math.sin(math.radians(a)), 0.0])
        for a in (-145.0, -35.0, 18.0, 162.0)
    ]

    # Tapered beveled cast-iron yoke uprights (NO blocky rectangular bars!) + bolted circular trunnion drums!
    arm_l = loft_rings_manifold([
        np.asarray([(-17.8, -4.4, 13.0), (-12.8, -4.4, 13.0), (-12.8, 4.4, 13.0), (-17.8, 4.4, 13.0)]),
        np.asarray([(-17.4, -3.0, 34.8), (-13.6, -3.0, 34.8), (-13.6, 3.0, 34.8), (-17.4, 3.0, 34.8)]),
    ], cap_start=True, cap_end=True)
    arm_r = loft_rings_manifold([
        np.asarray([(12.8, -4.4, 13.0), (17.8, -4.4, 13.0), (17.8, 4.4, 13.0), (12.8, 4.4, 13.0)]),
        np.asarray([(13.6, -3.0, 34.8), (17.4, -3.0, 34.8), (17.4, 3.0, 34.8), (13.6, 3.0, 34.8)]),
    ], cap_start=True, cap_end=True)
    yoke = batch_union([
        _cyl(17.6, 11.2, 15.6, 32),
        _cone(17.6, 14.2, 15.4, 19.0, 32),
        arm_l, arm_r,
        box_xyz(-17.8, 17.8, -4.6, 4.6, 15.6, 19.4),
        _cyl(4.8, -19.8, -16.6, 20).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 32.8]),
        _cyl(4.8, 16.6, 19.8, 20).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 32.8]),
        _cyl(2.6, -20.8, 20.8, 16).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 32.8]),
    ])
    trunnion_bolts = [
        mf.Manifold.sphere(0.75, 8).translate([sx * 19.9, 3.2 * math.cos(math.radians(a)), 32.8 + 3.2 * math.sin(math.radians(a))])
        for sx in (-1.0, 1.0) for a in range(0, 360, 60)
    ]

    # Searchlight drum tilted `-17 deg` UPWARD (heroic sky-sweep stance!)
    drum_outer = mf.Manifold.cylinder(22.5, 13.4, 14.6, 36).rotate([90.0, 0.0, 0.0]).translate([0.0, 10.5, 0.0])
    drum_fins = [mf.Manifold.cylinder(1.5, 15.2, 15.2, 36).rotate([90.0, 0.0, 0.0]).translate([0.0, fy, 0.0]) for fy in (7.5, 3.5, -0.5, -4.5)]
    front_bezel = batch_diff(
        mf.Manifold.cylinder(4.2, 14.8, 13.6, 36).rotate([90.0, 0.0, 0.0]).translate([0.0, -10.0, 0.0]),
        [mf.Manifold.cylinder(6.0, 11.4, 10.4, 36).rotate([90.0, 0.0, 0.0]).translate([0.0, -9.2, 0.0])],
    )
    visor = batch_diff(
        mf.Manifold.cylinder(7.8, 15.2, 15.4, 36).rotate([90.0, 0.0, 0.0]).translate([0.0, -9.8, 0.0]),
        [mf.Manifold.cylinder(9.0, 13.0, 13.0, 36).rotate([90.0, 0.0, 0.0]).translate([0.0, -9.2, 0.0]), box_xyz(-20, 20, -22, 0, -20, 3.5)],
    )
    drum_cav = mf.Manifold.cylinder(20.0, 11.4, 11.4, 36).rotate([90.0, 0.0, 0.0]).translate([0.0, 6.0, 0.0])
    grill_bars = [
        box_xyz(gx - 0.62, gx + 0.62, -12.6, -9.6, -14.0, 14.0) ^ mf.Manifold.cylinder(24.0, 13.2, 13.2, 36).rotate([90.0, 0.0, 0.0]).translate([0.0, 10.0, 0.0])
        for gx in (-7.2, -3.6, 0.0, 3.6, 7.2)
    ] + [
        box_xyz(-13.2, 13.2, -12.6, -9.6, -0.65, 0.65) ^ mf.Manifold.cylinder(24.0, 13.2, 13.2, 36).rotate([90.0, 0.0, 0.0]).translate([0.0, 10.0, 0.0])
    ]
    lamp_head = batch_union([batch_diff(batch_union([drum_outer, *drum_fins, front_bezel, visor]), [drum_cav]), *grill_bars]).rotate([-17.0, 0.0, 0.0]).translate([0.0, 0.0, 32.8])

    chimney = _cyl(9.2, 11.0, 31.5, 24)
    bay = ep.build_micro_bay_cutter(top_aperture_r=11.0, chimney_h=4.0, with_rear_usbc_notch=True, flat_ceiling=True)
    raw = batch_union([base, parapet, *bags, shield, *shield_rivets, *stakes, yoke, *trunnion_bolts, lamp_head])
    housing = clamp_z0_flat(batch_diff(raw, [bay, chimney, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    diffuser = clamp_z0_flat(_cyl(11.1, 0.0, ep.DIFFUSER_T, 36))
    return {
        "id": "ES10", "name": "Trench Signal Floodlight", "color": "orange",
        "housing": housing, "diffuser": diffuser,
        "diff_world_pos": (0.0, -7.8, 30.4), "diff_world_rot": (73.0, 0.0, 0.0),
    }


def build_squad_b() -> List[Dict]:
    return [build_es06_beacon(), build_es07_flare(), build_es08_console(), build_es09_valve(), build_es10_floodlight()]
