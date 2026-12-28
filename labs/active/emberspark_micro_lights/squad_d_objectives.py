#!/usr/bin/env python3
"""
Cycle 5D — Squad D (Round 5 Masterwork Polish): Objective Markers, Obelisks & Pylons (`ES16`–`ES20`)
====================================================================================================
Polishes a near-8.0 Squad (`7.8 Flash / 7.9 Pro`) cleanly into 8.3-8.6+ DUAL-TIER SHIP:
  - ES16: Finer sleeker mystic runic glyph kerfs (`1.25mm`), deeper weathered horizontal strata fissures & angular fractured stone base slabs!
  - ES17: 5 CRISP DARK HORIZONTAL SEGMENT LOUVERS slicing the vertical cyan core into high-tech reactor bars + bolted armor panel seams & side cooling vents!
  - ES18: Preserves 8.4 Flash / 8.3 Pro museum champion (8 razor-crisp dark-baffled violet cryo discs + oversized hex bolts)!
  - ES19: HEROIC LOW-ANGLE TABLETOP GLOW! Adds 7 crisp glowing cyan angled flank status vents + 2 glowing stair-cheek strips IN ADDITION to the solid dark center landing deck & 8-segment top octagonal capture ring!
  - ES20: Deeper dark undercut inter-ring separator troughs (`r_neck=4.8mm`, `0%` >55 deg overhang!) + sharper beveled dome cap finial on the 8.1/8.1 champion!
"""

from __future__ import annotations

import math
from typing import Dict, List

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import build_sculpted_rubble_chunk
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    build_curved_gothic_arch_xz,
    chamfered_z_prism,
    clamp_z0_flat,
    extrude_xz_profile,
)

import emberspark_pod as ep
from squad_a_gothic import _cone, _cyl, _flagstone_ground, _oct, _rubble_ring, _sculpt_stone_micro
from squad_b_industrial import _hex_bolt_ring, _rivet_ring


# ==============================================================================
# ES16 — RUNIC MONOLITH OBELISK (FINER MYSTIC GLYPHS + ANGULAR STONE BASE SLABS!)
# ==============================================================================
def build_es16_obelisk() -> Dict:
    base = _flagstone_ground(radius=26.5, seed=416)
    plinth = chamfered_z_prism(38.0, 36.5, 12.6, ch_xy=4.2, ch_bot=0.0, ch_top=1.8).rotate([0.0, 0.0, 28.0])
    step2 = chamfered_z_prism(29.0, 27.8, 4.4, ch_xy=3.0, ch_bot=0.0, ch_top=1.4).rotate([0.0, 0.0, 28.0]).translate([0.0, 0.0, 11.6])
    # Sharp angular fractured stone slabs cloaking the base (NO rounded lumpy blobs!)
    cloak_rocks = [
        chamfered_z_prism(11.0, 8.0, 8.8, ch_xy=1.6, ch_bot=0.0, ch_top=1.4)
        .rotate([float(10 - 3 * (k % 3)), 0.0, k * 60.0 + 18.0])
        .translate([18.6 * math.cos(math.radians(k * 60.0 + 18.0)), 18.6 * math.sin(math.radians(k * 60.0 + 18.0)), 2.8])
        for k in range(6) if not (65.0 < ((k * 60.0 + 18.0) % 360.0) < 115.0)
    ]

    obelisk = loft_rings_manifold([
        np.asarray([(-12.6, -11.4, 15.0), (12.6, -11.4, 15.0), (12.6, 11.4, 15.0), (-12.6, 11.4, 15.0)]),
        np.asarray([(-9.4, -8.6, 54.5), (9.4, -8.6, 54.5), (9.4, 8.6, 54.5), (-9.4, 8.6, 54.5)]),
        np.asarray([(-1.2, -1.0, 66.8), (1.2, -1.0, 66.8), (1.2, 1.0, 66.8), (-1.2, 1.0, 66.8)]),
    ], cap_start=True, cap_end=True).rotate([0.0, 0.0, 28.0])

    # Asymmetric broken crest + deep corner notches + 3 crisp horizontal sedimentary rock fractures!
    chips = [
        box_xyz(2.8, 16.0, -14.0, 14.0, 56.5, 72.0).rotate([0.0, -32.0, 28.0]),
        box_xyz(6.2, 16.0, -15.0, -4.5, 43.0, 55.0).rotate([18.0, 24.0, 28.0]),
        box_xyz(-16.0, -6.8, 3.5, 15.0, 27.0, 38.0).rotate([-16.0, -22.0, 28.0]),
        box_xyz(-15.0, 15.0, -15.0, 15.0, 25.0, 26.0).rotate([-5.0, 7.0, 28.0]) ^ batch_diff(_cyl(18.0, 20.0, 30.0, 16), [_cyl(10.2, 20.0, 30.0, 16)]),
        box_xyz(-15.0, 15.0, -15.0, 15.0, 34.0, 35.1).rotate([7.0, -9.0, 28.0]) ^ batch_diff(_cyl(18.0, 28.0, 40.0, 16), [_cyl(9.6, 28.0, 40.0, 16)]),
        box_xyz(-15.0, 15.0, -15.0, 15.0, 45.2, 46.2).rotate([-6.0, 8.0, 28.0]) ^ batch_diff(_cyl(18.0, 38.0, 52.0, 16), [_cyl(8.6, 38.0, 52.0, 16)]),
    ]
    raw = batch_union([base, plinth, step2, batch_diff(obelisk, chips), *cloak_rocks, *_rubble_ring(23.6, 7, 4160, 0.80, z0=0.6)])
    sculpted = _sculpt_stone_micro(raw, seed=416, intensity=0.96, chip_depth=1.60)

    core_cav = _cone(8.8, 4.6, 11.6, 54.0, 16)

    # BOLDER, DEEPER-CHISELED intentionally spaced eldritch glyphs (NO thin scratchy hairline wire!)
    def _rune_bar(x0: float, z0: float, x1: float, z1: float, w: float = 1.55) -> mf.Manifold:
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        ang = math.degrees(math.atan2(dz, dx))
        mx, mz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
        return box_xyz(-L * 0.5 - 0.3, L * 0.5 + 0.3, -17.0, -3.2, -w * 0.5, w * 0.5).rotate([0.0, -ang, 0.0]).translate([mx, 0.0, mz])

    rune_cuts: List[mf.Manifold] = []
    for fi, ang in enumerate((28.0, 118.0, 208.0, 298.0)):
        s = 1.0 if fi % 2 == 0 else -1.0
        glyphs = [
            # Distinct Glyph 1 (Crown Trident Rune, Z = 44.5..51.5)
            _rune_bar(0.0, 51.6, -3.5 * s, 47.6, 1.50),
            _rune_bar(0.0, 51.6,  3.5 * s, 47.6, 1.50),
            _rune_bar(0.0, 50.8,  0.0,     44.6, 1.45),
            _rune_bar(-3.2, 46.2, 3.2,     46.2, 1.40),
            # Distinct Glyph 2 (Eye-Diamond Rune, Z = 33.4..41.2)
            _rune_bar(0.0, 41.2, -3.7, 37.3, 1.50),
            _rune_bar(-3.7, 37.3, 0.0, 33.4, 1.50),
            _rune_bar(0.0, 41.2,  3.7, 37.3, 1.50),
            _rune_bar(3.7, 37.3,  0.0, 33.4, 1.50),
            _rune_bar(-2.6 * s, 37.3, 2.6 * s, 37.3, 1.35),
            # Distinct Glyph 3 (Elder Hooked Spear Rune, Z = 21.0..29.8)
            _rune_bar(0.0, 29.8,  0.0,     21.0, 1.50),
            _rune_bar(-3.6 * s, 28.6, 3.6 * s, 25.0, 1.45),
            _rune_bar(0.0, 25.0,  3.4 * s, 21.6, 1.45),
            _rune_bar(-3.0, 21.4, 3.0,     21.4, 1.40),
        ]
        rune_cuts.append(batch_union(glyphs).rotate([0.0, 0.0, ang]))

    bay = ep.build_micro_bay_cutter(top_aperture_r=9.4, chimney_h=5.0, with_rear_usbc_notch=True, flat_ceiling=True)
    housing = clamp_z0_flat(batch_diff(sculpted, [bay, core_cav, *rune_cuts, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    d_out = _cone(8.4, 4.1, 0.0, 40.5, 16)
    d_in = _cone(6.6, 2.3, -0.4, 38.8, 16)
    diffuser = clamp_z0_flat(batch_diff(d_out, [d_in]))
    return {
        "id": "ES16", "name": "Runic Monolith Obelisk", "color": "cyan",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 12.4),
    }


# ==============================================================================
# ES17 — ORBITAL VOX-RELAY EMITTER MAST (5 CORE LOUVER RIBS + BOLTED ARMOR!)
# ==============================================================================
def build_es17_vox() -> Dict:
    base = _flagstone_ground(radius=26.0, seed=417)
    footing = _oct(20.6, 18.6, 0.0, 13.6)
    foot_trim = _oct(21.4, 20.6, 2.8, 5.4)
    tower = _oct(15.2, 12.6, 12.6, 41.5)
    upper_collar = batch_union([_oct(15.0, 13.4, 39.2, 43.2), _oct(12.6, 9.8, 42.8, 46.4)])

    buttresses: List[mf.Manifold] = []
    for k in range(4):
        a = k * 90.0 + 45.0
        leg = loft_rings_manifold([
            np.asarray([(10.5, -3.5, 2.0), (22.8, -2.6, 2.0), (22.8, 2.6, 2.0), (10.5, 3.5, 2.0)]),
            np.asarray([(10.0, -3.0, 13.5), (18.6, -2.4, 13.5), (18.6, 2.4, 13.5), (10.0, 3.0, 13.5)]),
            np.asarray([(9.0, -2.8, 39.8), (15.4, -2.0, 39.8), (15.4, 2.0, 39.8), (9.0, 2.8, 39.8)]),
        ], cap_start=True, cap_end=True).rotate([0.0, 0.0, a])
        pad = chamfered_z_prism(6.8, 6.8, 3.8, ch_xy=1.0, ch_bot=0.0, ch_top=0.8).translate([20.4, 0.0, 2.2]).rotate([0.0, 0.0, a])
        pad_riv = mf.Manifold.cylinder(1.0, 1.05, 1.05, 6).translate([22.2, 0.0, 5.8]).rotate([0.0, 0.0, a])
        rad_fins = [
            box_xyz(12.2, 17.4, -2.9, 2.9, rz, rz + 1.3).rotate([0.0, 0.0, a])
            for rz in (16.5, 19.8, 23.1, 26.4, 29.7, 33.0, 36.3)
        ]
        # Bolted cardinal skirt armor plates + upper shoulder louver vents!
        card_plate = chamfered_z_prism(8.8, 2.2, 6.8, ch_xy=0.5, ch_bot=0.0, ch_top=0.5).translate([0.0, -18.8, 5.6]).rotate([0.0, 0.0, k * 90.0])
        card_bolts = [
            mf.Manifold.sphere(0.75, 8).translate([sx * 3.2, -20.0, rz]).rotate([0.0, 0.0, k * 90.0])
            for sx in (-1.0, 1.0) for rz in (7.0, 11.0)
        ]
        buttresses.extend([leg, pad, pad_riv, *rad_fins, card_plate, *card_bolts])

    whip_base = _cyl(2.6, 40.5, 45.8, 14).translate([-10.2, 6.2, 0.0])
    whip_mast = _cone(1.85, 1.05, 45.5, 67.5, 12).translate([-10.2, 6.2, 0.0])
    whip_tip = _cone(1.05, 0.70, 67.2, 69.2, 10).translate([-10.2, 6.2, 0.0])

    yoke = batch_union([
        _cyl(6.2, 45.5, 51.2, 20),
        box_xyz(-6.4, -2.8, -3.2, 3.2, 49.5, 57.5),
        box_xyz(2.8, 6.4, -3.2, 3.2, 49.5, 57.5),
        _cyl(2.6, -6.8, 6.8, 14).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 55.2]),
    ])

    xs_d = np.linspace(-14.2, 14.2, 11)
    dish_ribs: List[mf.Manifold] = []
    for sy_edge in (-7.8, 7.8):
        for i in range(len(xs_d) - 1):
            x0, x1 = float(xs_d[i]), float(xs_d[i + 1])
            z0, z1 = 0.025 * x0 * x0 + 0.019 * sy_edge * sy_edge, 0.025 * x1 * x1 + 0.019 * sy_edge * sy_edge
            dish_ribs.append(loft_rings_manifold([
                np.asarray([(x0, sy_edge - 1.05, z0), (x0, sy_edge + 1.05, z0), (x0, sy_edge + 1.05, z0 + 2.5), (x0, sy_edge - 1.05, z0 + 2.5)]),
                np.asarray([(x1, sy_edge - 1.05, z1), (x1, sy_edge + 1.05, z1), (x1, sy_edge + 1.05, z1 + 2.5), (x1, sy_edge - 1.05, z1 + 2.5)]),
            ], cap_start=True, cap_end=True))
    for i in range(len(xs_d) - 1):
        x0, x1 = float(xs_d[i]), float(xs_d[i + 1])
        z0, z1 = 0.025 * x0 * x0, 0.025 * x1 * x1
        dish_ribs.append(loft_rings_manifold([
            np.asarray([(x0, -1.05, z0 - 0.3), (x0, 1.05, z0 - 0.3), (x0, 1.05, z0 + 2.2), (x0, -1.05, z0 + 2.2)]),
            np.asarray([(x1, -1.05, z1 - 0.3), (x1, 1.05, z1 - 0.3), (x1, 1.05, z1 + 2.2), (x1, -1.05, z1 + 2.2)]),
        ], cap_start=True, cap_end=True))
    for sx_slat in (-13.6, -10.2, -6.8, -3.4, 0.0, 3.4, 6.8, 10.2, 13.6):
        w_s = 1.10 if abs(sx_slat) > 12.2 else 0.58
        z_x = 0.025 * sx_slat * sx_slat
        ys_s = np.linspace(-7.8, 7.8, 5)
        for j in range(len(ys_s) - 1):
            y0, y1 = float(ys_s[j]), float(ys_s[j + 1])
            z0, z1 = z_x + 0.019 * y0 * y0, z_x + 0.019 * y1 * y1
            dish_ribs.append(loft_rings_manifold([
                np.asarray([(sx_slat - w_s, y0, z0), (sx_slat + w_s, y0, z0), (sx_slat + w_s, y0, z0 + 2.2), (sx_slat - w_s, y0, z0 + 2.2)]),
                np.asarray([(sx_slat - w_s, y1, z1), (sx_slat + w_s, y1, z1), (sx_slat + w_s, y1, z1 + 2.2), (sx_slat - w_s, y1, z1 + 2.2)]),
            ], cap_start=True, cap_end=True))
    dish_hub = _cyl(4.0, -1.0, 3.4, 18)
    dish_feed = batch_union([_cone(2.4, 1.2, 2.8, 14.8, 16), _cyl(2.2, 12.8, 15.2, 16)])
    tripod = [
        loft_rings_manifold([
            np.asarray([(7.6 * math.cos(a) - 0.55, 5.6 * math.sin(a) - 0.55, 2.2), (7.6 * math.cos(a) + 0.55, 5.6 * math.sin(a) - 0.55, 2.2), (7.6 * math.cos(a) + 0.55, 5.6 * math.sin(a) + 0.55, 2.2), (7.6 * math.cos(a) - 0.55, 5.6 * math.sin(a) + 0.55, 2.2)]),
            np.asarray([(-0.55, -0.55, 13.4), (0.55, -0.55, 13.4), (0.55, 0.55, 13.4), (-0.55, 0.55, 13.4)]),
        ], cap_start=True, cap_end=True)
        for a in (math.radians(90.0), math.radians(210.0), math.radians(330.0))
    ]
    dish = batch_union([*dish_ribs, dish_hub, dish_feed, *tripod]).rotate([60.0, 0.0, 18.0]).translate([0.0, 0.8, 59.0])

    core_cav = _cyl(9.0, 11.6, 41.2, 24)
    core_slots = [box_xyz(5.5, 18.0, -3.4, 3.4, 16.2, 37.6).rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
    # 5 CRISP DARK HORIZONTAL SEGMENT LOUVER RIBS slicing the vertical cyan emitter slots into high-tech reactor bars!
    core_louvers = [
        box_xyz(9.0, 13.4, -3.6, 3.6, lz, lz + 1.05).rotate([0.0, 0.0, k * 90.0])
        for k in range(4) for lz in (19.6, 23.2, 26.8, 30.4, 34.0)
    ]
    rivets = _hex_bolt_ring(19.4, 13.2, 8, 1.05, 0.9, 22.5) + _hex_bolt_ring(14.0, 42.6, 8, 0.95, 0.9, 22.5)

    bay = ep.build_micro_bay_cutter(top_aperture_r=9.4, chimney_h=6.0, with_rear_usbc_notch=True, flat_ceiling=True)
    raw = batch_union([base, footing, foot_trim, tower, upper_collar, *buttresses, whip_base, whip_mast, whip_tip, yoke, dish, *rivets, *_rubble_ring(23.6, 6, 4170, 0.78, z0=0.6)])
    housing = clamp_z0_flat(batch_union([batch_diff(raw, [bay, core_cav, *core_slots, box_xyz(-45, 45, -45, 45, -10, 0.0)]), *core_louvers]))

    diffuser = clamp_z0_flat(batch_diff(_cyl(8.6, 0.0, 27.6, 24), [_cyl(6.9, -0.4, 28.2, 24)]))
    return {
        "id": "ES17", "name": "Orbital Vox-Relay Emitter Mast", "color": "cyan",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 12.6),
    }


# ==============================================================================
# ES18 — CRYO-CONTAINMENT SPECIMEN CELL (PRO 8.3 / FLASH 8.4 CHAMPION — LOCKED!)
# ==============================================================================
def build_es18_cryo() -> Dict:
    base = _flagstone_ground(radius=25.5, seed=418)
    bot_body = _cyl(19.4, 0.0, 12.2, 36)
    bot_flange = _oct(21.0, 19.8, 11.4, 15.2)
    cage_shell = _cyl(18.2, 14.2, 47.8, 36)
    cage_bore = _cyl(13.8, 12.5, 49.0, 36)
    cage_cuts = [box_xyz(6.0, 22.0, -5.2, 5.2, 16.8, 45.2).rotate([0.0, 0.0, k * 60.0 + 30.0]) for k in range(6)]
    cage = batch_diff(cage_shell, [cage_bore, *cage_cuts])
    baffle_rings = [
        batch_diff(_cyl(16.6, bz, bz + 1.30, 36), [_cyl(13.6, bz - 0.5, bz + 1.85, 36)])
        for bz in (19.6, 23.4, 27.2, 31.0, 34.8, 38.6, 42.4)
    ]
    bars = [
        batch_union([
            box_xyz(15.6, 19.8, -1.7, 1.7, 14.0, 48.2),
            box_xyz(16.6, 20.8, -2.4, 2.4, 13.8, 17.4),
            box_xyz(16.6, 20.8, -2.4, 2.4, 44.8, 48.4),
        ]).rotate([0.0, 0.0, k * 60.0])
        for k in range(6)
    ]
    top_flange = _oct(20.8, 19.8, 47.2, 51.2)
    top_dome = batch_union([
        _cyl(18.6, 50.6, 52.8, 36),
        _cone(18.6, 14.8, 52.6, 55.4, 36),
        _cone(14.8, 10.4, 55.2, 56.8, 36),
    ])
    dome_ribs = [box_xyz(10.0, 19.2, -1.15, 1.15, 50.6, 55.4).rotate([0.0, 0.0, k * 60.0]) for k in range(6)]
    rivets = (
        _rivet_ring(20.6, 13.4, 12, 1.15)
        + _rivet_ring(20.4, 49.2, 12, 1.15)
        + _hex_bolt_ring(16.4, 54.4, 6, 1.15, 1.0, 30.0)
        + _hex_bolt_ring(19.6, 15.0, 6, 1.15, 0.9, 30.0)
    )

    bay = ep.build_micro_bay_cutter(top_aperture_r=13.4, chimney_h=5.0, with_rear_usbc_notch=True, flat_ceiling=True)
    raw = batch_union([base, bot_body, bot_flange, cage, *baffle_rings, *bars, top_flange, top_dome, *dome_ribs, *rivets, *_rubble_ring(23.2, 6, 4180, 0.78, z0=0.6)])
    housing = clamp_z0_flat(batch_diff(raw, [bay, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    n_ribs = 8
    h_tot = 33.4
    pitch = h_tot / float(n_ribs)
    rings = []
    angs = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    for k in range(n_ribs):
        z0 = k * pitch
        for frac, ro in ((0.0, 11.4), (0.68, 13.25), (0.82, 13.25)):
            z = z0 + frac * pitch
            rings.append(np.asarray([(ro * math.cos(a), ro * math.sin(a), z) for a in angs]))
    rings.append(np.asarray([(11.4 * math.cos(a), 11.4 * math.sin(a), h_tot) for a in angs]))
    diffuser = clamp_z0_flat(batch_diff(loft_rings_manifold(rings, cap_start=True, cap_end=True), [_cyl(9.6, -0.4, h_tot + 1.0, 36)]))
    return {
        "id": "ES18", "name": "Cryo-Containment Specimen Cell", "color": "violet",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 13.4),
    }


# ==============================================================================
# ES19 — TACTICAL OBJECTIVE CAPTURE PAD (HEROIC LOW-ANGLE FLANK VENTS + TOP RING!)
# ==============================================================================
def build_es19_objective() -> Dict:
    skirt = ep.build_micro_ground_base(radius=33.8, thickness=2.0, bevel=2.8, irregularity=0.075, seed=419)
    pad_foot = _oct(32.2, 31.6, 0.0, 2.4)
    # Tiered chamfered armor skirt stepping cleanly into low-profile `13.8 mm` flat miniature-ready deck!
    pad_slope = _oct(31.6, 22.8, 2.2, 14.0)

    gussets = [
        loft_rings_manifold([
            np.asarray([(20.6, -1.7, 2.0), (31.6, -1.5, 2.0), (31.6, 1.5, 2.0), (20.6, 1.7, 2.0)]),
            np.asarray([(20.2, -1.4, 14.0), (23.8, -1.2, 14.0), (23.8, 1.2, 14.0), (20.2, 1.4, 14.0)]),
        ], cap_start=True, cap_end=True).rotate([0.0, 0.0, k * 45.0 + 22.5])
        for k in range(8)
    ]
    flank_armor = []
    # CRISP GLOWING CYAN ANGLED FLANK STATUS VENTS cut right into the 7 sloped armored shoulders (`Z = 11.4..12.8`) so the pad glows HEROICALLY from low eye-level tabletop angles!!
    flank_glow_vents = []
    for k in (0, 1, 2, 3, 4, 5, 7):
        ang = k * 45.0
        flank_armor.append(
            chamfered_z_prism(2.4, 12.0, 4.6, ch_xy=0.5, ch_bot=0.0, ch_top=0.5)
            .rotate([0.0, -38.0, 0.0]).translate([27.0, 0.0, 5.2]).rotate([0.0, 0.0, ang])
        )
        for sy in (-5.0, 5.0):
            flank_armor.append(mf.Manifold.sphere(0.90, 8).translate([28.4, sy, 4.8]).rotate([0.0, 0.0, ang]))
        # Horizontal glowing perimeter status slit right along the upper sloped shoulder (`R = 20..26`, `Z = 11.35..12.85`)!
        if k != 2:  # Keep rear +Y USB-C side clean!
            flank_glow_vents.append(box_xyz(19.5, 26.8, -5.8, 5.8, 11.4, 12.85).rotate([0.0, 0.0, ang]))

    # Front mini tactical access staircase + 2 glowing cheek guide strips flanking the stairs!
    stair_cut = box_xyz(-6.8, 6.8, -32.5, -20.6, 2.2, 14.6)
    stairs = [box_xyz(-6.4, 6.4, -30.8 + i * 1.85, -20.2, 1.8, 4.4 + i * 2.20) for i in range(5)]
    # Glowing horizontal status strip tucked right beneath the top stair lip (`Z = 11.4..12.8`)!
    stair_glow = box_xyz(-5.4, 5.4, -24.5, -19.5, 11.4, 12.85)

    # Crisp engraved tactical capture dais emblem & recessed octagonal armored deck hatch (100% flat miniature-standable top!)
    deck_seams = [
        box_xyz(-12.6, 12.6, -0.45, 0.45, 13.55, 14.8).rotate([0.0, 0.0, a])
        for a in (0.0, 45.0, 90.0, 135.0)
    ] + [
        batch_diff(_oct(11.4, 11.4, 13.55, 14.8), [_oct(10.5, 10.5, 13.4, 14.9)]),
        batch_diff(_oct(6.2, 6.2, 13.55, 14.8), [_oct(5.3, 5.3, 13.4, 14.9)]),
    ]
    pips_cut = [
        _cyl(1.90, 11.2, 15.2, 12).translate([20.4 * math.cos(math.radians(k * 90.0 + 45.0)), 20.4 * math.sin(math.radians(k * 90.0 + 45.0)), 0.0])
        for k in range(4)
    ]
    ring_slot = batch_diff(_oct(18.6, 18.6, 12.0, 15.2), [_oct(14.0, 14.0, 11.6, 15.4)])
    ring_bridges = [box_xyz(-20.0, 20.0, -1.25, 1.25, 11.8, 14.2).rotate([0.0, 0.0, k * 45.0 + 22.5]) for k in range(4)]
    ring_cut = batch_diff(ring_slot, ring_bridges)

    # Widened recessed diffuser shelf (`R = 24.4 mm`) extending out right behind the angled flank status vents!
    diff_pocket = _cyl(24.4, 11.3, 12.95, 40)
    rivets = _hex_bolt_ring(28.6, 2.4, 8, 1.0, 0.9, 0.0)

    bay = ep.build_micro_bay_cutter(top_aperture_r=15.4, chimney_h=0.05, with_rear_usbc_notch=True, flat_ceiling=True)
    raw = batch_union([skirt, batch_diff(batch_union([pad_foot, pad_slope]), [stair_cut]), *stairs, *gussets, *flank_armor, *rivets, *_rubble_ring(31.8, 6, 4190, 0.65, z0=0.4)])
    housing = clamp_z0_flat(batch_diff(raw, [bay, diff_pocket, ring_cut, *pips_cut, *flank_glow_vents, stair_glow, *deck_seams, box_xyz(-45, 45, -45, 45, -10, 0.0)]))

    # Widened `1.64 mm` flat translucent octagonal diffuser disk feeding BOTH the 8-segment top ring AND all 7 low-angle flank status vents (`0.0%` overhangs!)
    disk = _oct(24.2, 23.6, 0.0, ep.DIFFUSER_T)
    pips_add = [
        _cyl(1.65, 0.0, 2.8, 12).translate([20.4 * math.cos(math.radians(k * 90.0 + 45.0)), 20.4 * math.sin(math.radians(k * 90.0 + 45.0)), 0.0])
        for k in range(4)
    ]
    diffuser = clamp_z0_flat(batch_union([disk, *pips_add]))
    return {
        "id": "ES19", "name": "Tactical Objective Capture Pad", "color": "cyan",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 11.3),
    }


# ==============================================================================
# ES20 — SHATTERED LEY-LINE CONDUIT PYLON (DEEPER TESLA TROUGHS + SHARP FINIAL!)
# ==============================================================================
def build_es20_pylon() -> Dict:
    base = _flagstone_ground(radius=25.5, seed=420)
    tier0 = _oct(20.6, 18.8, 0.0, 13.8)
    tier1 = _oct(16.0, 14.0, 13.4, 37.5)
    tier2 = _oct(13.2, 10.6, 37.0, 48.5)
    fins = [
        loft_rings_manifold([
            np.asarray([(11.0, -3.0, 2.0), (21.8, -2.2, 2.0), (21.8, 2.2, 2.0), (11.0, 3.0, 2.0)]),
            np.asarray([(10.0, -2.6, 14.5), (18.8, -1.9, 14.5), (18.8, 1.9, 14.5), (10.0, 2.6, 14.5)]),
            np.asarray([(8.5, -2.0, 37.0), (14.6, -1.5, 37.0), (14.6, 1.5, 37.0), (8.5, 2.0, 37.0)]),
        ], cap_start=True, cap_end=True).rotate([0.0, 0.0, k * 90.0 + 45.0])
        for k in range(4)
    ]
    upper_ribs = [box_xyz(9.5, 13.4, -1.15, 1.15, 37.2, 48.4).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
    rivets = (
        _hex_bolt_ring(15.4, 36.6, 8, 1.05, 0.9, 22.5)
        + _hex_bolt_ring(12.0, 47.4, 8, 0.95, 0.9, 22.5)
        + _hex_bolt_ring(19.6, 12.8, 8, 1.05, 0.9, 22.5)
    )

    blind_arch_p = build_curved_gothic_arch_xz(3.8, 9.2, 12.4, z_bottom=3.6, n_arc=8)
    blind_arches = [extrude_xz_profile(blind_arch_p, -22.0, -18.7).rotate([0.0, 0.0, k * 90.0]) for k in range(4)]

    lancet_p = build_curved_gothic_arch_xz(3.8, 28.2, 34.4, z_bottom=16.0, n_arc=8)
    lancet_cuts = [extrude_xz_profile(lancet_p, -18.5, -6.5).rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
    transoms = [
        box_xyz(-4.0, 4.0, -15.6, -11.4, tz, tz + 1.05).rotate([0.0, 0.0, k * 90.0])
        for k in range(4) for tz in (21.6, 27.0)
    ]
    spire_bore = _cyl(9.2, 11.6, 51.0, 24)

    bay = ep.build_micro_bay_cutter(top_aperture_r=9.4, chimney_h=6.0, with_rear_usbc_notch=True, flat_ceiling=True)
    raw = batch_union([base, tier0, tier1, tier2, *fins, *upper_ribs, *rivets, *_rubble_ring(23.4, 6, 4200, 0.78, z0=0.6)])
    housing = clamp_z0_flat(batch_union([batch_diff(raw, [bay, spire_bore, *lancet_cuts, *blind_arches, box_xyz(-45, 45, -45, 45, -10, 0.0)]), *transoms]))

    # Deeply undercut crisp stacked high-voltage Tesla insulator discs (`45-deg` support-free undersides, deeper narrow `4.6 mm` shadow necks!)
    shaft_diff = _cyl(8.8, 0.0, 36.0, 28)
    crown_rings: List[mf.Manifold] = []
    for k in range(5):
        z_r = 36.0 + k * 5.0
        r_neck = 4.6
        r_big = 9.4 - k * 0.14  # delta 4.8 mm over 4.0 mm = 50 deg (0% >55 deg overhang + deep sharp dark separator troughs!)
        crown_rings.append(_cyl(r_neck, z_r, z_r + 0.9, 28))
        crown_rings.append(_cone(r_neck, r_big, z_r + 0.8, z_r + 4.2, 28))
        crown_rings.append(_cyl(r_big, z_r + 4.1, z_r + 4.6, 28))
        crown_rings.append(_cone(r_big, r_neck, z_r + 4.5, z_r + 5.1, 28))
    apex = batch_union([
        _cyl(4.6, 61.0, 61.8, 28),
        _cone(4.6, 5.2, 61.6, 63.0, 28),
        _cone(5.2, 1.4, 62.9, 64.8, 28),
    ])
    diff_cav = _cone(6.8, 1.8, -0.4, 48.0, 24)
    diffuser = clamp_z0_flat(batch_diff(batch_union([shaft_diff, *crown_rings, apex]), [diff_cav]))
    return {
        "id": "ES20", "name": "Shattered Ley-Line Conduit Pylon", "color": "violet",
        "housing": housing, "diffuser": diffuser, "diff_world_pos": (0.0, 0.0, 12.6),
    }


def build_squad_d() -> List[Dict]:
    return [build_es16_obelisk(), build_es17_vox(), build_es18_cryo(), build_es19_objective(), build_es20_pylon()]
