#!/usr/bin/env python3
"""
7-Round Programmatic Cosplay Shield Development Engine (`dev_rounds_engine.py`)
===============================================================================
Iteratively pushes zero-Tripo programmatic shield sculpting across 7 visually-audited
rounds (`R01 -> R07`), benchmarking 4 wildly contrasting shield archetypes simultaneously:
  - B1 vs C01: Gothic Cathedral Reliquary Kite Shield (compound kite dome / pierced rose / vault ribs)
  - B2 vs C02: Norse Runic Knotwork Viking Round Shield (spherical dome / 3D Darboux braid / runes / fluted boss)
  - B3 vs C03: Aether Clockwork Astrolabe Buckler (8-lobe scalloped dome / involute gears / tourbillon armillary)
  - B4 vs C04: Abyssal Ossuary Bone & Coral Carapace (asymmetric dome / volumetric SDF coral / curved ribcage)

Every round directly answers the ruthless visual critique of the previous round!
"""

from __future__ import annotations

import math
from typing import Callable, Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import clockwork_horology as ch
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import gothic_cathedral as gc
from cosplaydad.cad.libs import norse_knotwork as nk
from cosplaydad.cad.libs import organic_morphogenesis as om
from cosplaydad.cad.libs import scifi_mecha as sm
from cosplaydad.cad.libs import steampunk_clockwork as sp
import shield_geometry as sg


# ==============================================================================
# ROUND 01 (BASELINE FOUNDATION): Compound 3D Curved Hulls, Basic Rims & Bosses
# ==============================================================================
def build_b1_cathedral_r01() -> mf.Manifold:
    """R01 Baseline for C01 Gothic Cathedral Reliquary Kite Shield."""
    outline = sg.outline_gothic_kite(half_w=210.0, top_h=245.0, bot_h=345.0, crown_peak=34.0, shoulder_z=155.0)
    surf = sg.ShieldSurface(rx=220.0, rz=330.0, dome_x=48.0, dome_z=22.0, keel_depth=14.0, keel_softness=18.0, v_center=-20.0)

    hull = surf.build_curved_hull(outline, thickness_mm=11.0, front_bevel_xy=2.5, front_bevel_h=2.2, max_edge=12.0)
    rim = surf.build_conformal_rim_band(outline, rim_width=22.0, out_flare=2.5, h_back=-12.0, h_front=6.0, stepped=False, max_edge=9.0)

    # Simple R01 central octagonal boss + basic cross ribs
    boss_flat = sg.revolve_profile_rz(
        [(0.0, -8.0), (74.0, -8.0), (74.0, 5.0), (62.0, 14.0), (35.0, 22.0), (0.0, 26.0)], segs=8
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, 24.0, 0.0])
    boss = surf.warp_flat(boss_flat, max_edge=6.0)

    rib_v = surf.sweep_curve_on_surface(
        np.column_stack([np.zeros(28), np.linspace(-325.0, 260.0, 28)]), 3.0, half_w=7.5, half_h=5.0, profile="gothic_keel"
    )
    rib_h = surf.sweep_curve_on_surface(
        np.column_stack([np.linspace(-195.0, 195.0, 28), np.full(28, 24.0)]), 3.0, half_w=7.0, half_h=4.8, profile="gothic_keel"
    )
    return sg.batch_union([hull, rim, boss, rib_v, rib_h])


def build_b2_norse_r01() -> mf.Manifold:
    """R01 Baseline for C02 Norse Runic Knotwork Viking Round Shield."""
    outline = sg.outline_round(radius=250.0, segs=112)
    surf = sg.ShieldSurface(rx=250.0, rz=250.0, dome_x=34.0, dome_z=34.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=10.5, front_bevel_xy=2.5, front_bevel_h=2.0, max_edge=12.0)
    rim = surf.build_conformal_rim_band(outline, rim_width=18.0, out_flare=2.5, h_back=-11.5, h_front=5.5, stepped=False, max_edge=9.0)

    # Plain spherical Viking umbo dome (no flutes, no braid, no runes yet)
    boss_flat = sg.revolve_profile_rz(
        [(0.0, -8.0), (78.0, -8.0), (78.0, 4.5), (58.0, 6.0), (54.0, 18.0), (42.0, 32.0), (22.0, 42.0), (0.0, 45.0)],
        segs=48,
    )
    boss = surf.warp_flat(boss_flat, max_edge=6.0)
    # Two plain concentric divider rings
    ths = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    r1 = surf.sweep_curve_on_surface(np.column_stack([125.0 * np.cos(ths), 125.0 * np.sin(ths)]), 2.5, 4.5, 3.2, profile="round", closed_loop=True)
    r2 = surf.sweep_curve_on_surface(np.column_stack([182.0 * np.cos(ths), 182.0 * np.sin(ths)]), 2.5, 4.5, 3.2, profile="round", closed_loop=True)
    return sg.batch_union([hull, rim, boss, r1, r2])


def build_b3_clockwork_r01() -> mf.Manifold:
    """R01 Baseline for C03 Aether Clockwork Astrolabe Buckler."""
    outline = sg.outline_scalloped_buckler(radius=215.0, lobes=8, lobe_amp=14.0, cusp_power=1.2, segs=160)
    surf = sg.ShieldSurface(rx=215.0, rz=215.0, dome_x=38.0, dome_z=38.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=10.5, front_bevel_xy=2.5, front_bevel_h=2.2, max_edge=10.0)
    rim = surf.build_conformal_rim_band(outline, rim_width=22.0, out_flare=2.0, h_back=-11.5, h_front=6.5, stepped=True, max_edge=8.0)

    # Simple R01 stepped mechanical center hub + 4 straight cross spokes
    hub_flat = sg.revolve_profile_rz(
        [(0.0, -8.0), (68.0, -8.0), (68.0, 6.0), (54.0, 12.0), (42.0, 24.0), (24.0, 34.0), (0.0, 38.0)], segs=48
    )
    hub = surf.warp_flat(hub_flat, max_edge=6.0)
    spokes = []
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        ar = math.radians(ang_deg)
        rs = np.linspace(52.0, 196.0, 20)
        spokes.append(
            surf.sweep_curve_on_surface(np.column_stack([rs * math.cos(ar), rs * math.sin(ar)]), 4.0, 8.0, 4.5, profile="cnc_chamfer")
        )
    return sg.batch_union([hull, rim, hub, *spokes])


def build_b4_abyssal_r01() -> mf.Manifold:
    """R01 Baseline for C04 Abyssal Ossuary Bone & Coral Carapace Shield."""
    outline = sg.outline_abyssal_carapace(half_w=200.0, top_h=275.0, bot_h=320.0, n_seg=32)
    surf = sg.ShieldSurface(rx=210.0, rz=310.0, dome_x=46.0, dome_z=28.0, keel_depth=10.0, keel_softness=28.0, v_center=-15.0)

    hull = surf.build_curved_hull(outline, thickness_mm=11.0, front_bevel_xy=3.0, front_bevel_h=2.5, max_edge=12.0)
    rim = surf.build_conformal_rim_band(outline, rim_width=18.0, out_flare=2.5, h_back=-12.0, h_front=5.5, stepped=False, max_edge=9.0)

    # Simple R01 central bone oval dome + 2 basic swept ribs
    boss_flat = sg.revolve_profile_rz(
        [(0.0, -8.0), (62.0, -8.0), (58.0, 8.0), (44.0, 24.0), (22.0, 36.0), (0.0, 40.0)],
        segs=40, scale_x=0.88, scale_y=1.18,
    ).translate([0.0, 10.0, 0.0])
    boss = surf.warp_flat(boss_flat, max_edge=6.0)

    rib1 = surf.sweep_curve_on_surface(
        sg.sample_bezier_2d([-24.0, 255.0], [-4.0, 120.0], [8.0, -80.0], [-20.0, -300.0], 32),
        5.0, half_w=9.5, half_h=7.0, profile="bone_rib",
    )
    rib2 = surf.sweep_curve_on_surface(
        sg.sample_bezier_2d([-160.0, 95.0], [-75.0, 45.0], [75.0, 55.0], [175.0, 110.0], 28),
        4.5, half_w=7.5, half_h=5.5, profile="bone_rib",
    )
    return sg.batch_union([hull, rim, boss, rib1, rib2])


# ==============================================================================
# ROUND 02: ARCHITECTURAL RIM CRAFT, CROWNS/HORNS/CLAMPS & STRUCTURAL SKELETONS
# (Directly answers every single R01 visual critique + smooth zero-banding hulls!)
# ==============================================================================
def build_b1_cathedral_r02() -> mf.Manifold:
    """
    R02 Upgrade for C01 Cathedral Reliquary Kite:
      - Isotropic zero-banding compound kite hull + stepped Gothic spire crown pinnacle
        flanked by twin octagonal cathedral turrets & shoulder buttress cleats!
      - Deeply stepped 2-tier architectural outer rim + recessed gothic field bays +
        radiating vaulted cathedral mullions & pointed lancet arch ribs!
      - Crisp 2-tier chamfered octagonal reliquary bezel housing a recessed circular rose well!
    """
    outline = sg.outline_gothic_kite(half_w=212.0, top_h=245.0, bot_h=345.0, crown_peak=42.0, shoulder_z=155.0)
    surf = sg.ShieldSurface(rx=225.0, rz=345.0, dome_x=50.0, dome_z=24.0, keel_depth=15.0, keel_softness=16.0, v_center=-20.0)

    hull = surf.build_curved_hull(outline, thickness_mm=12.0, front_bevel_xy=2.8, front_bevel_h=2.4, max_edge=10.0)
    # Carve clean recessed inner cathedral field (`4.2 mm` deep) inside the rim so architectural ribs pop!
    cs_inner = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-32.0, mf.JoinType.Miter)
    inner_poly = cs_inner.to_polygons()[0]
    field_cut = surf.carve_smooth_recess_bay(inner_poly, depth_mm=4.2, bevel_out=3.2, bevel_h=3.2)
    hull = hull - field_cut

    rim = surf.build_conformal_rim_band(outline, rim_width=28.0, out_flare=3.5, h_back=-13.0, h_front=8.5, stepped=True, max_edge=7.5)

    parts: List[mf.Manifold] = [hull, rim]

    # 1. Crowned Gothic Spire Pinnacle (`v = 272..362`) + Twin Flanking Cathedral Turrets (`u = ±96`)!
    def _gothic_spire_flat(h_spire: float, base_r: float, crock_n: int = 3) -> mf.Manifold:
        # Turned octagonal stepped spire lying along +V (vertical in flat UV plane), thick in H!
        rz = [
            (0.0, 0.0), (base_r * 1.15, 0.0), (base_r * 1.15, h_spire * 0.14),
            (base_r * 0.85, h_spire * 0.18), (base_r * 0.92, h_spire * 0.34),
            (base_r * 0.68, h_spire * 0.42), (base_r * 0.42, h_spire * 0.72),
            (base_r * 0.22, h_spire * 0.88), (0.0, h_spire),
        ]
        sp_m = sg.revolve_profile_rz(rz, segs=8, scale_x=1.0, scale_y=0.68)
        # Rotate +Z spire axis -> +V (Y in flat space) so it projects upward from shield crown!
        sp_m = sp_m.rotate([-90.0, 0.0, 0.0])
        # Add crisp lateral gothic crocket buds along spire flanks
        crocks = [sp_m]
        for k in range(crock_n):
            frac = 0.28 + k * 0.20
            yy = frac * h_spire
            rr = base_r * (0.90 - 0.62 * frac)
            bud = sg.revolve_profile_rz([(0.0, 0.0), (rr * 0.42, 4.0), (0.0, 12.0)], segs=6)
            crocks.append(bud.rotate([0.0, 90.0, 0.0]).translate([rr * 0.65, yy, 0.0]))
            crocks.append(bud.rotate([0.0, -90.0, 0.0]).translate([-rr * 0.65, yy, 0.0]))
        return sg.batch_union(crocks)

    main_spire = _gothic_spire_flat(92.0, 22.0, crock_n=3).translate([0.0, 268.0, -1.5])
    side_turret_r = _gothic_spire_flat(58.0, 14.5, crock_n=2).translate([98.0, 232.0, -1.5])
    side_turret_l = sg.mirror_x(side_turret_r)
    # Stepped shoulder buttress cleats & pointed bottom spear finial!
    sh_r = sg.revolve_profile_rz([(0.0, 0.0), (14.0, 0.0), (12.0, 14.0), (6.0, 26.0), (0.0, 32.0)], segs=8, scale_y=0.65)
    sh_r = sh_r.rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, 18.0]).translate([204.0, 165.0, -2.0])
    bot_fin = _gothic_spire_flat(46.0, 15.0, crock_n=1).rotate([0.0, 0.0, 180.0]).translate([0.0, -332.0, -1.5])
    parts.append(surf.warp_flat(sg.batch_union([main_spire, side_turret_r, side_turret_l, sh_r, sg.mirror_x(sh_r), bot_fin]), max_edge=5.0))

    # 2. Radiating Gothic Vault Ribs, Central Keel Spine & Pointed Lancet Hood Arches!
    vc = 26.0  # Hero rose center height
    # Bold vertical keel spine running crown -> rose -> tip
    parts.append(surf.sweep_curve_on_surface(
        np.column_stack([np.zeros(40), np.linspace(-330.0, 275.0, 40)]), 2.0, half_w=9.5, half_h=8.5, profile="gothic_keel"
    ))
    # Horizontal shoulder transom rib + 4 diagonal vault ribs radiating cleanly from rose hub
    for p_end in (
        (-192.0, 26.0), (192.0, 26.0),
        (-182.0, 165.0), (182.0, 165.0),
        (-145.0, -155.0), (145.0, -155.0),
        (-82.0, -255.0), (82.0, -255.0),
    ):
        uv_r = np.column_stack([np.linspace(0.0, p_end[0], 22), np.linspace(vc, p_end[1], 22)])
        parts.append(surf.sweep_curve_on_surface(uv_r, 1.5, half_w=6.2, half_h=6.8, profile="gothic_keel"))

    # Twin pointed Gothic Lancet Arch Ribs framing the upper-left & upper-right heraldic bays!
    for sx in (-1.0, 1.0):
        a1 = sg.sample_bezier_2d([sx * 18.0, 118.0], [sx * 44.0, 215.0], [sx * 105.0, 232.0], [sx * 158.0, 162.0], 26)
        a2 = sg.sample_bezier_2d([sx * 158.0, 162.0], [sx * 172.0, 105.0], [sx * 168.0, 48.0], [sx * 155.0, 26.0], 18)
        parts.append(surf.sweep_curve_on_surface(a1, 2.0, half_w=5.5, half_h=6.5, profile="gothic_keel"))
        parts.append(surf.sweep_curve_on_surface(a2, 2.0, half_w=5.5, half_h=6.5, profile="gothic_keel"))
        # Lower swept gothic pointed lancet tracery rib mirroring the kite taper
        b1 = sg.sample_bezier_2d([sx * 145.0, 10.0], [sx * 142.0, -88.0], [sx * 94.0, -195.0], [sx * 16.0, -295.0], 26)
        parts.append(surf.sweep_curve_on_surface(b1, 2.0, half_w=5.2, half_h=6.0, profile="gothic_keel"))

    # 3. Crisp 2-Tier Chamfered Octagonal Reliquary Rose Bezel + Deep Circular Well + 8 Primary Mullions!
    bez_oct = sg.revolve_profile_rz(
        [
            (62.0, -6.0), (96.0, -6.0), (96.0, 9.5), (90.0, 14.5),
            (84.0, 14.5), (84.0, 19.0), (76.0, 22.0), (66.0, 22.0),
            (62.0, 14.0), (62.0, -6.0),
        ],
        segs=8,
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, vc, 0.0])
    # Dark recessed backing plate inside rose well + 8 crisp primary architectural spokes + center faceted keystone!
    rose_back = sg.revolve_profile_rz([(0.0, -8.0), (68.0, -8.0), (68.0, 2.0), (0.0, 2.0)], segs=32).translate([0.0, vc, 0.0])
    rose_spokes: List[mf.Manifold] = [bez_oct, rose_back]
    for k in range(8):
        ang = math.radians(k * 45.0)
        bar = mf.Manifold.cube([64.0, 6.2, 11.0], center=True).translate([32.0, 0.0, 8.5]).rotate([0.0, 0.0, k * 45.0]).translate([0.0, vc, 0.0])
        rose_spokes.append(bar)
    # Central faceted cathedral keystone boss
    keystone = sg.revolve_profile_rz([(0.0, 0.0), (22.0, 0.0), (22.0, 14.0), (14.0, 24.0), (0.0, 29.0)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, vc, 0.0])
    rose_spokes.append(keystone)
    parts.append(surf.warp_flat(sg.batch_union(rose_spokes), max_edge=5.0))

    # Rivets along the outer stepped Gothic rim!
    rim_poly = sg.resample_closed_polygon(mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-12.0, mf.JoinType.Miter).to_polygons()[0], max_step=6.0)
    idx_riv = np.linspace(0, len(rim_poly) - 1, 24, endpoint=False).astype(int)
    parts.append(sg.build_rivet_course_on_surface(surf, rim_poly[idx_riv], h_base=8.0, rivet_r=4.2, rivet_h=3.6, style="pyramid"))

    return sg.batch_union(parts)


def build_b2_norse_r02() -> mf.Manifold:
    """
    R02 Upgrade for C02 Norse Runic Viking Round:
      - Isotropic zero-banding spherical dome hull (`R = 250 mm`)!
      - Forged stepped iron rim binding + 8 heavy tapered riveted Viking rim staple clamps!
      - Exact 3-zone concentric dish: raised chamfered rune band (`R = 192..230`),
        deeply recessed middle knotwork trough (`R = 112..184`, `4.5 mm` deep), and inner plank field!
      - Faceted 8-ribbed conical Viking iron umbo + riveted flange + 4 radiating anchor straps!
    """
    outline = sg.outline_round(radius=250.0, segs=128)
    surf = sg.ShieldSurface(rx=250.0, rz=250.0, dome_x=38.0, dome_z=38.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=12.0, front_bevel_xy=2.5, front_bevel_h=2.2, max_edge=10.0)

    # Carve deep smooth recessed middle knotwork trough (`R = 114..186 mm`, `4.6 mm` deep!)
    outer_t = sg.outline_round(186.0, 96)
    inner_t = sg.outline_round(114.0, 72)
    cs_trough = mf.CrossSection([sg.ensure_ccw_2d(outer_t)]) - mf.CrossSection([sg.ensure_ccw_2d(inner_t)])
    trough_flat = mf.Manifold.extrude(cs_trough, 20.0).translate([0.0, 0.0, -4.6])
    # Intersect trough cutter with smooth curved sheet so trough floor has zero banding!
    t_sheet = surf.build_smooth_dome_sheet(-200.0, 200.0, -200.0, 200.0, h_back=-4.6, h_front=14.0, nu=48, nv=48)
    hull = hull - (t_sheet ^ surf.warp_flat(trough_flat, max_edge=7.0))

    # Stepped forged iron perimeter rim + 8 bold riveted Viking rim staple clamps!
    rim = surf.build_conformal_rim_band(outline, rim_width=20.0, out_flare=3.5, h_back=-13.5, h_front=8.5, stepped=True, max_edge=7.5)
    clamps = sg.build_rim_staple_clamps(
        surf, outline, n_clamps=8, clamp_w=24.0, clamp_in=34.0, h_front=10.5, h_back=-15.0, phase_deg=22.5
    )

    # Crisp raised concentric divider rings framing the rune band & knotwork trough!
    ths = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    ring_out = surf.sweep_curve_on_surface(np.column_stack([228.0 * np.cos(ths), 228.0 * np.sin(ths)]), 4.2, 5.2, 4.4, profile="gothic_keel", closed_loop=True)
    ring_mid = surf.sweep_curve_on_surface(np.column_stack([189.0 * np.cos(ths), 189.0 * np.sin(ths)]), 3.8, 5.8, 4.8, profile="gothic_keel", closed_loop=True)
    ring_in = surf.sweep_curve_on_surface(np.column_stack([112.0 * np.cos(ths), 112.0 * np.sin(ths)]), 3.8, 5.5, 4.6, profile="gothic_keel", closed_loop=True)

    # Subtle raised outer chamfered rune track shelf (`R = 192..226`, `+2.0 mm` proud ready for R03 Elder Futhark runes!)
    cs_rune = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(226.0, 96))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(192.0, 96))])
    rune_sheet = surf.build_smooth_dome_sheet(-240.0, 240.0, -240.0, 240.0, h_back=-3.0, h_front=2.4, nu=48, nv=48)
    rune_shelf = rune_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_rune, 16.0).translate([0.0, 0.0, -5.0]), max_edge=7.0)

    # Fluted 8-ribbed Viking iron umbo boss + 8 flange rivets + 4 cardinal forged iron anchor straps!
    boss = sg.build_fluted_viking_boss(
        surf, u0=0.0, v0=0.0, flange_r=82.0, dome_r=58.0, dome_h=50.0, n_flutes=8, n_rivets=8, spike_tip=True
    )
    straps: List[mf.Manifold] = []
    for k in range(4):
        ang = math.radians(k * 90.0)
        rs = np.linspace(74.0, 114.0, 10)
        uv_s = np.column_stack([rs * math.cos(ang), rs * math.sin(ang)])
        straps.append(surf.sweep_curve_on_surface(uv_s, 3.6, half_w=9.0, half_h=4.0, profile="cnc_chamfer"))
        straps.append(sg.build_rivet_course_on_surface(surf, [(98.0 * math.cos(ang), 98.0 * math.sin(ang))], h_base=6.8, rivet_r=4.2, rivet_h=3.4))

    return sg.batch_union([hull, rim, clamps, ring_out, ring_mid, ring_in, rune_shelf, boss, *straps])


def build_b3_clockwork_r02() -> mf.Manifold:
    """
    R02 Upgrade for C03 Aether Clockwork Astrolabe Buckler:
      - Razor-crisp 8-lobed scalloped astrolabe outer bezel + recessed vernier degree groove +
        8 hex-bolted lobe clamp brackets + 4 cardinal protruding turned winding-crown knobs!
      - Deep 7.5 mm recessed circular mechanical cavity spanned by an 8-spoke skeletonized
        watchmaker retaining bridge + concentric bolted tension ring!
      - Multi-tiered CNC planetary core housing with gear-tooth ring, 4 escapement cage pillars,
        elevated balance-wheel halo ring & turned central axle cap!
    """
    outline = sg.outline_scalloped_buckler(radius=216.0, lobes=8, lobe_amp=14.0, cusp_power=0.85, segs=192)
    surf = sg.ShieldSurface(rx=218.0, rz=218.0, dome_x=40.0, dome_z=40.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=13.5, front_bevel_xy=2.4, front_bevel_h=2.4, max_edge=9.0)
    # Carve deep 7.8 mm smooth recessed circular mechanical gear basin (`R = 166 mm`)!
    basin_cut = surf.carve_smooth_recess_bay(sg.outline_round(166.0, 96), depth_mm=7.8, bevel_out=3.5, bevel_h=3.5)
    # Also carve crisp perimeter vernier degree track (`R = 175..187 mm`, `2.2 mm` deep)
    cs_v = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(187.0, 112))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(175.0, 112))])
    v_sheet = surf.build_smooth_dome_sheet(-200.0, 200.0, -200.0, 200.0, h_back=-2.2, h_front=14.0, nu=44, nv=44)
    vernier_cut = v_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_v, 18.0).translate([0.0, 0.0, -4.0]), max_edge=7.0)
    hull = sg.batch_diff(hull, [basin_cut, vernier_cut])

    rim = surf.build_conformal_rim_band(outline, rim_width=24.0, out_flare=2.5, h_back=-14.5, h_front=8.5, stepped=True, max_edge=7.0)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. Crisp stepped concentric inner astrolabe bezel ring framing the deep gear cavity (`R = 164..176 mm`)
    ths = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([168.0 * np.cos(ths), 168.0 * np.sin(ths)]), 5.2, 6.2, 5.2, profile="cnc_chamfer", closed_loop=True))
    # 24 crisp radial vernier tick bars lining the recessed vernier groove!
    ticks: List[mf.Manifold] = []
    for k in range(24):
        ang = k * 15.0
        w_t = 3.2 if (k % 3 == 0) else 1.8
        t_bar = mf.Manifold.cube([12.0, w_t, 5.2], center=True).translate([181.0, 0.0, 0.6]).rotate([0.0, 0.0, ang])
        ticks.append(t_bar)
    parts.append(surf.warp_flat(sg.batch_union(ticks), max_edge=0.0))

    # 2. 8 Bolted Lobe Clamp Brackets + 4 Cardinal Turned Winding-Crown Rim Bosses!
    lobe_bolts: List[Tuple[float, float]] = []
    crowns: List[mf.Manifold] = []
    for k in range(8):
        ang_deg = k * 45.0
        ar = math.radians(ang_deg)
        lobe_bolts.append((198.0 * math.cos(ar), 198.0 * math.sin(ar)))
        # Stepped brass clamp lug spanning lobe crest
        lug = mf.Manifold.cube([26.0, 20.0, 14.0], center=True).translate([196.0, 0.0, 3.5]).rotate([0.0, 0.0, ang_deg])
        crowns.append(lug)
        if k % 2 == 0:
            # Protruding turned horology winding crown at the 4 cardinal compass points!
            kn = sg.revolve_profile_rz(
                [(0.0, 0.0), (11.5, 0.0), (13.0, 8.0), (9.5, 13.0), (15.5, 19.0), (15.5, 25.0), (11.0, 29.0), (0.0, 31.0)],
                segs=16,
            ).rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, ang_deg]).translate([208.0 * math.cos(ar), 208.0 * math.sin(ar), -1.0])
            crowns.append(kn)
    parts.append(surf.warp_flat(sg.batch_union(crowns), max_edge=5.0))
    parts.append(sg.build_rivet_course_on_surface(surf, lobe_bolts, h_base=10.5, rivet_r=5.2, rivet_h=4.2, style="hex_bolt"))

    # 3. 8-Spoke Skeletonized Watchmaker Retaining Bridge + Bolted Mid Tension Ring (`R = 114 mm`)!
    parts.append(surf.sweep_curve_on_surface(np.column_stack([114.0 * np.cos(ths), 114.0 * np.sin(ths)]), 4.0, 7.5, 5.0, profile="cnc_chamfer", closed_loop=True))
    bridge_bolts: List[Tuple[float, float]] = []
    for k in range(8):
        ar = math.radians(k * 45.0)
        is_card = (k % 2 == 0)
        rs = np.linspace(56.0, 168.0, 18)
        hw = 9.5 if is_card else 6.0
        hh = 5.2 if is_card else 3.8
        h_elv = 5.5 if is_card else 2.2
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs * math.cos(ar), rs * math.sin(ar)]), h_elv, hw, hh, profile="cnc_chamfer"))
        bridge_bolts.append((114.0 * math.cos(ar), 114.0 * math.sin(ar)))
    parts.append(sg.build_rivet_course_on_surface(surf, bridge_bolts, h_base=8.8, rivet_r=4.6, rivet_h=3.6, style="hex_bolt"))

    # 4. Multi-Tiered CNC Planetary Core Housing + Elevated Open Escapement Cage Halo!
    hub_base = sg.revolve_profile_rz(
        [
            (0.0, -10.0), (70.0, -10.0), (70.0, 7.0), (63.0, 11.5),
            (54.0, 11.5), (54.0, 18.0), (44.0, 22.0), (24.0, 22.0),
            (18.0, 32.0), (14.0, 42.0), (8.0, 46.0), (0.0, 48.0),
        ],
        segs=64,
    )
    # Open elevated balance-wheel ring (`R = 42 mm`, `h = 32 mm`) held by 4 diagonal arched watchmaker pillars!
    halo = sg.revolve_profile_rz(
        [(36.0, 28.0), (46.0, 28.0), (48.0, 31.5), (46.0, 35.0), (36.0, 35.0), (34.0, 31.5)], segs=64
    )
    pillars = [hub_base, halo]
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        p_pts = sg.sample_bezier_3d(
            [56.0 * math.cos(ar), 56.0 * math.sin(ar), 10.0],
            [54.0 * math.cos(ar), 54.0 * math.sin(ar), 24.0],
            [44.0 * math.cos(ar), 44.0 * math.sin(ar), 31.5],
            [16.0 * math.cos(ar), 16.0 * math.sin(ar), 33.5], 16,
        )
        # Sweep pillar in flat space
        rings = []
        sec = sg._sweep_section_2d("cnc_chamfer")
        for i in range(len(p_pts)):
            tv = p_pts[min(i + 1, 15)] - p_pts[max(i - 1, 0)]
            tv /= max(float(np.linalg.norm(tv)), 1e-9)
            bv = np.cross(np.array([0.0, 0.0, 1.0]), tv)
            bv = bv / max(float(np.linalg.norm(bv)), 1e-9) if float(np.linalg.norm(bv)) > 1e-6 else np.array([1.0, 0.0, 0.0])
            nv = np.cross(tv, bv)
            nv /= max(float(np.linalg.norm(nv)), 1e-9)
            rings.append(p_pts[i][None, :] + (sec[:, 0:1] * 3.8) * bv[None, :] + (sec[:, 1:2] * 3.6) * nv[None, :])
        pillars.append(sg.loft_rings_manifold(rings, cap_ends=True, name=f"esc_pil_{k}"))
    parts.append(surf.warp_flat(sg.batch_union(pillars), max_edge=4.5))

    return sg.batch_union(parts)


def build_b4_abyssal_r02() -> mf.Manifold:
    """
    R02 Upgrade for C04 Abyssal Bone & Coral Carapace:
      - Aggressive asymmetric horned carapace silhouette: soaring swept upper dorsal bone-horn
        crest (`+105mm`), sweeping hooked lower tail-fang (`-72mm`), & 10 barbed lateral chitin spikes!
      - Deeply carved dark inner bio-cavity (`6.0 mm` deep) bridged by 12 sweeping articulated
        curved skeletal dragon-ribs radiating out into the perimeter thorns!
      - True mathematical Logarithmic Ammonite Spiral Boss (`2.35` turns + 24 chamber septa ridges!)
        nestled inside an armored organic bone collar!
    """
    outline = sg.outline_abyssal_carapace(half_w=202.0, top_h=270.0, bot_h=305.0, n_seg=36)
    surf = sg.ShieldSurface(rx=218.0, rz=320.0, dome_x=52.0, dome_z=30.0, keel_depth=12.0, keel_softness=26.0, v_center=-10.0)

    hull = surf.build_curved_hull(outline, thickness_mm=12.5, front_bevel_xy=3.2, front_bevel_h=2.8, max_edge=10.0)
    # Carve deep organic recessed inner basin (`6.0 mm` deep) so the skeletal ribcage stands in bold 3D relief!
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-32.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=6.0, bevel_out=5.0, bevel_h=4.0)

    rim = surf.build_conformal_rim_band(outline, rim_width=22.0, out_flare=3.5, h_back=-13.5, h_front=8.0, stepped=False, max_edge=8.0)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. Aggressive Swept Upper Bone-Horn Crest, Opposing Counter-Horn, Lower Hooked Tail-Fang & 10 Lateral Spikes!
    horn_specs = [
        # (p0, p1, p2, p3, hw0, hw1, h_curve)
        # Main soaring upper-right curved dorsal bone horn!
        ([18.0, 252.0], [72.0, 292.0], [116.0, 336.0], [92.0, 388.0], 17.0, 2.2, 6.0),
        # Secondary opposing upper-left swept talon horn
        ([-34.0, 254.0], [-92.0, 286.0], [-138.0, 316.0], [-152.0, 354.0], 14.5, 2.0, 5.0),
        # Aggressive swept lower curved tail-fang hook!
        ([-18.0, -285.0], [-52.0, -335.0], [-88.0, -365.0], [-112.0, -342.0], 16.0, 2.2, 5.5),
        # Lower right counter-barb
        ([24.0, -250.0], [64.0, -286.0], [88.0, -312.0], [78.0, -336.0], 10.5, 1.8, 4.0),
        # 5 Swept right-flank mandible chitin spines
        ([178.0, 165.0], [218.0, 194.0], [244.0, 224.0], [238.0, 256.0], 11.5, 1.8, 4.0),
        ([194.0, 72.0], [236.0, 92.0], [262.0, 118.0], [258.0, 146.0], 11.0, 1.8, 3.8),
        ([192.0, -24.0], [232.0, -14.0], [256.0, 6.0], [254.0, 28.0], 10.5, 1.8, 3.6),
        ([166.0, -118.0], [206.0, -118.0], [230.0, -104.0], [232.0, -84.0], 10.0, 1.8, 3.5),
        ([112.0, -196.0], [148.0, -206.0], [174.0, -202.0], [184.0, -186.0], 9.5, 1.8, 3.5),
        # 5 Swept left-flank opposing carapace barbs
        ([-164.0, 175.0], [-206.0, 206.0], [-234.0, 234.0], [-228.0, 264.0], 11.0, 1.8, 4.0),
        ([-172.0, 74.0], [-216.0, 92.0], [-242.0, 114.0], [-238.0, 138.0], 10.5, 1.8, 3.8),
        ([-188.0, -28.0], [-228.0, -24.0], [-252.0, -12.0], [-248.0, 8.0], 10.5, 1.8, 3.6),
        ([-166.0, -126.0], [-204.0, -138.0], [-228.0, -134.0], [-232.0, -116.0], 10.0, 1.8, 3.5),
        ([-114.0, -208.0], [-148.0, -228.0], [-174.0, -234.0], [-182.0, -218.0], 9.5, 1.8, 3.5),
    ]
    for p0, p1, p2, p3, hw0, hw1, h_c in horn_specs:
        uv_h = sg.sample_bezier_2d(p0, p1, p2, p3, 22)
        ts = np.linspace(0.0, 1.0, 22)
        hw = hw0 * ((1.0 - ts) ** 1.15) + hw1 * ts
        hh = (hw0 * 0.85) * ((1.0 - ts) ** 1.15) + hw1 * ts
        hs = h_c * (1.0 - 0.55 * ts) + 4.5 * np.sin(math.pi * ts)
        parts.append(surf.sweep_curve_on_surface(uv_h, hs, half_w=hw, half_h=hh, profile="bone_rib"))

    # 2. Articulated Organic Ribcage Exoskeleton — 12 Swept Curved Dragon-Ribs + Knotted Dorsal Spine!
    u0, v0 = -4.0, 14.0
    # Sinuous dorsal spine running from upper horn root -> ammonite boss -> lower tail hook
    sp_uv = sg.sample_bezier_2d([6.0, 260.0], [16.0, 120.0], [-18.0, -90.0], [-20.0, -295.0], 42)
    ts_s = np.linspace(0.0, 1.0, 42)
    # Vertebral osteoderm wave along the dorsal spine!
    sp_hw = 10.5 + 3.2 * np.sin(ts_s * 11.0 * math.pi) ** 2
    sp_hh = 9.0 + 3.5 * np.sin(ts_s * 11.0 * math.pi) ** 2
    parts.append(surf.sweep_curve_on_surface(sp_uv, 5.0, half_w=sp_hw, half_h=sp_hh, profile="bone_rib"))

    # 12 Curved radiating dragon-ribs arching high (`h` peaking +12mm!) across the deep recessed cavity!
    rib_targets = [
        (178.0, 165.0), (194.0, 72.0), (192.0, -24.0), (166.0, -118.0), (112.0, -196.0), (36.0, -248.0),
        (-164.0, 175.0), (-172.0, 74.0), (-188.0, -28.0), (-166.0, -126.0), (-114.0, -208.0), (-46.0, 245.0),
    ]
    for tx, ty in rib_targets:
        ang = math.atan2(ty - v0, tx - u0)
        # Organic curved rib control points bowing dynamically around the spiral vortex!
        r_len = math.hypot(tx - u0, ty - v0)
        p_a = [u0 + 42.0 * math.cos(ang), v0 + 42.0 * math.sin(ang)]
        p_b = [u0 + 0.42 * r_len * math.cos(ang + 0.22), v0 + 0.42 * r_len * math.sin(ang + 0.22)]
        p_c = [u0 + 0.76 * r_len * math.cos(ang + 0.10), v0 + 0.76 * r_len * math.sin(ang + 0.10)]
        uv_r = sg.sample_bezier_2d(p_a, p_b, p_c, [tx, ty], 26)
        ts_r = np.linspace(0.0, 1.0, 26)
        # Rib arches proud over the dark recessed bio-basin, creating real 3D ribcage shadow parallax!
        h_rib = 3.5 + 8.5 * np.sin(math.pi * ts_r) + 1.8 * np.sin(ts_r * 5.0 * math.pi) ** 2
        hw_rib = 9.0 * (1.0 - 0.42 * ts_r) + 1.6 * np.sin(ts_r * 5.0 * math.pi) ** 2
        parts.append(surf.sweep_curve_on_surface(uv_r, h_rib, half_w=hw_rib, half_h=hw_rib * 0.92, profile="bone_rib"))

    # 3. Sculpted Mathematical Logarithmic Ammonite Spiral Boss (`2.35` turns + 24 chamber septa!)
    parts.append(
        sg.build_ammonite_spiral_boss(
            surf, u0=u0, v0=v0, turns=2.35, r_start=5.5, r_end=68.0, h_peak=48.0, n_septa=24
        )
    )
    return sg.batch_union(parts)


# ==============================================================================
# ROUND 03: CONFORMAL EMBERCORE STAFF TECHNIQUE TRANSFER!
#   - B1: `filigree_primitives` 3-Tier Cusped Cathedral Rose + Pointed Lancet Bays + 3-Gable Crown
#   - B2: `norse_knotwork` 3D Over-Under Darboux Braid + 24 Elder Futhark Runes + Helical Ropes
#   - B3: `steampunk_clockwork` + `clockwork_horology` Multi-Plane Involute Gear Train + Curved-Spoke Balance Wheel
#   - B4: `organic_morphogenesis` Volumetric SDF Trabecular Coral Lattice + Articulated Barnacle/Chitin Ribs
# ==============================================================================
def build_b1_cathedral_r03() -> mf.Manifold:
    """
    R03 Breakthrough for C01 Cathedral Reliquary Kite:
      - Transfers `filigree_primitives.build_cusped_8petal_rose_window` + 16-foil outer rose tracery
        + faceted 8-pt starburst core directly onto the curved kite dome (`3-tier Z parallax`)!
      - Populates ALL bays with conformal pointed Gothic lancet arch traceries, quatrefoil oculi,
        slim secondary mullions & a sunken repeating gothic-diamond perimeter border frieze!
      - Replaces tiny picket crown with a soaring 3-Gable Cathedral Pinnacle Crest with pierced
        lancet window cutout, flying-buttress shoulders, and crocket spires!
    """
    outline = sg.outline_gothic_kite(half_w=212.0, top_h=245.0, bot_h=345.0, crown_peak=42.0, shoulder_z=155.0)
    surf = sg.ShieldSurface(rx=225.0, rz=345.0, dome_x=50.0, dome_z=24.0, keel_depth=15.0, keel_softness=16.0, v_center=-20.0)
    vc = 26.0

    hull = surf.build_curved_hull(outline, thickness_mm=13.0, front_bevel_xy=2.8, front_bevel_h=2.4, max_edge=10.0)
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-32.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=5.2, bevel_out=3.2, bevel_h=3.2)

    rim = surf.build_conformal_rim_band(outline, rim_width=30.0, out_flare=3.5, h_back=-13.8, h_front=9.2, stepped=True, max_edge=7.5)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. Soaring 3-Gable Architectural Cathedral Pinnacle Crown w/ Pierced Lancet Arch & Crockets!
    def _gothic_spire_flat(h_spire: float, base_r: float, crock_n: int = 4) -> mf.Manifold:
        rz = [
            (0.0, 0.0), (base_r * 1.15, 0.0), (base_r * 1.15, h_spire * 0.14),
            (base_r * 0.84, h_spire * 0.18), (base_r * 0.90, h_spire * 0.34),
            (base_r * 0.65, h_spire * 0.42), (base_r * 0.38, h_spire * 0.72),
            (base_r * 0.20, h_spire * 0.88), (0.0, h_spire),
        ]
        sp_m = sg.revolve_profile_rz(rz, segs=8, scale_x=1.0, scale_y=0.68).rotate([-90.0, 0.0, 0.0])
        crocks = [sp_m]
        for k in range(crock_n):
            frac = 0.24 + k * 0.16
            yy = frac * h_spire
            rr = base_r * (0.90 - 0.62 * frac)
            bud = sg.revolve_profile_rz([(0.0, 0.0), (rr * 0.44, 4.0), (0.0, 12.5)], segs=6)
            crocks.append(bud.rotate([0.0, 90.0, 0.0]).translate([rr * 0.62, yy, 0.0]))
            crocks.append(bud.rotate([0.0, -90.0, 0.0]).translate([-rr * 0.62, yy, 0.0]))
        return sg.batch_union(crocks)

    # Central Cathedral Pediment Gable (`u = -62..+62`, `v = 250..346`) pierced by a pointed lancet arch!
    gable_poly = [(-64.0, 248.0), (64.0, 248.0), (54.0, 294.0), (0.0, 352.0), (-54.0, 294.0)]
    gable_body = mf.Manifold.extrude(mf.CrossSection([gable_poly]), 18.0).translate([0.0, 0.0, -10.0])
    # Pointed lancet window piercing cleanly through the cathedral gable!
    gl_cut = mf.Manifold.extrude(
        mf.CrossSection([[(-16.0, 266.0), (16.0, 266.0), (16.0, 296.0), (9.0, 314.0), (0.0, 326.0), (-9.0, 314.0), (-16.0, 296.0)]]),
        28.0,
    ).translate([0.0, 0.0, -14.0])
    gable_body = gable_body - gl_cut
    # Bold stepped gable cornice moldings framing the triangular cathedral roof!
    gc_r = sg.sample_bezier_2d([62.0, 250.0], [42.0, 300.0], [20.0, 330.0], [0.0, 356.0], 20)
    gc_l = gc_r.copy(); gc_l[:, 0] *= -1.0
    parts.append(surf.sweep_curve_on_surface(gc_r, 6.0, half_w=7.5, half_h=7.0, profile="gothic_keel"))
    parts.append(surf.sweep_curve_on_surface(gc_l, 6.0, half_w=7.5, half_h=7.0, profile="gothic_keel"))

    main_spire = _gothic_spire_flat(74.0, 20.0, crock_n=3).translate([0.0, 316.0, -1.0])
    tur_in_r = _gothic_spire_flat(68.0, 14.5, crock_n=3).translate([62.0, 256.0, -1.5])
    tur_out_r = _gothic_spire_flat(54.0, 13.0, crock_n=2).translate([128.0, 224.0, -1.5])
    sh_r = _gothic_spire_flat(40.0, 12.5, crock_n=1).rotate([0.0, 0.0, -48.0]).translate([196.0, 170.0, -1.5])
    bot_fin = _gothic_spire_flat(42.0, 15.0, crock_n=2).rotate([0.0, 0.0, 180.0]).translate([0.0, -334.0, -1.5])
    crown_flat = sg.batch_union([
        gable_body, main_spire,
        tur_in_r, sg.mirror_x(tur_in_r),
        tur_out_r, sg.mirror_x(tur_out_r),
        sh_r, sg.mirror_x(sh_r), bot_fin,
    ])
    parts.append(surf.warp_flat(crown_flat, max_edge=5.0))

    # 2. Primary Gothic Vault Ribs + Triple-Roll Fluted Central Keel Spine!
    parts.append(surf.sweep_curve_on_surface(
        np.column_stack([np.zeros(44), np.linspace(-334.0, 290.0, 44)]), 2.5, half_w=10.5, half_h=9.0, profile="gothic_keel"
    ))
    for p_end in (
        (-192.0, vc), (192.0, vc),
        (-182.0, 165.0), (182.0, 165.0),
        (-112.0, 226.0), (112.0, 226.0),
        (-152.0, -145.0), (152.0, -145.0),
        (-86.0, -252.0), (86.0, -252.0),
    ):
        uv_r = np.column_stack([np.linspace(0.0, p_end[0], 24), np.linspace(vc, p_end[1], 24)])
        parts.append(surf.sweep_curve_on_surface(uv_r, 1.5, half_w=6.2, half_h=6.8, profile="gothic_keel"))

    # 3. CONFORMAL EMBERCORE GOTHIC LANCET ARCHES & PIERCED QUATREFOILS INSIDE EVERY BAY!
    tracery_flat: List[mf.Manifold] = []
    # Upper-left & upper-right double Gothic lancet arcades (`x = ±56..±152, y = 44..186`)!
    for sx in (-1.0, 1.0):
        # Outer sweeping gothic pointed arch rib in upper bay
        arch_u = fp.build_pointed_openwork_arch(
            x_left=sx * 44.0 if sx > 0 else sx * 154.0,
            x_right=sx * 154.0 if sx > 0 else sx * 44.0,
            y_spring=64.0, y_apex=186.0,
            p1_xy=(sx * 54.0, 126.0), p2_xy=(sx * 76.0, 164.0),
            half_w=4.4, height_z=5.6, z_bot=-6.5,
        )
        tracery_flat.append(arch_u)
        # Inner twin sub-lancet mullions + pointed trefoil quatrefoil oculus tucked inside the arch!
        for x_off in (sx * 82.0, sx * 124.0):
            mull = mf.Manifold.cube([4.4, 108.0, 9.5], center=True).translate([x_off, 102.0, -0.8])
            tracery_flat.append(mull)
        tracery_flat.append(
            fp.build_pierced_quatrefoil_medallion(sx * 102.0, 148.0, outer_r=22.0, z_outer=5.6, z_foils=4.0).translate([0.0, 0.0, -1.5])
        )
        # Lower swept gothic pointed lancet bays (`y = -18..-220`) w/ inverted gothic arch & quatrefoil!
        arch_l = fp.build_pointed_openwork_arch(
            x_left=sx * 24.0 if sx > 0 else sx * 138.0,
            x_right=sx * 138.0 if sx > 0 else sx * 24.0,
            y_spring=14.0, y_apex=168.0,
            p1_xy=(sx * 38.0, 88.0), p2_xy=(sx * 64.0, 138.0),
            half_w=4.2, height_z=5.4, z_bot=-6.5,
        ).mirror([0.0, 1.0, 0.0]).translate([0.0, -18.0, 0.0])
        tracery_flat.append(arch_l)
        tracery_flat.append(
            fp.build_pierced_quatrefoil_medallion(sx * 78.0, -92.0, outer_r=22.0, z_outer=5.4, z_foils=3.8).translate([0.0, 0.0, -1.5])
        )
        # Lower spear-bay trefoil medallion near kite tip
        tracery_flat.append(
            fp.build_pierced_quatrefoil_medallion(sx * 44.0, -196.0, outer_r=15.0, z_outer=5.0, z_foils=3.6).translate([0.0, 0.0, -1.5])
        )
    # Upper central gothic fleur-de-lis crest between crown & rose window (`y = 148..236`)!
    fleur_top = fp.build_openwork_fleur_de_lis_v2(0.0, 186.0, span_h=84.0, span_w=64.0, z_t1=6.5, z_t2=4.5)
    # Lower central gothic fleur spear finial above tip (`y = -240..-130`)!
    fleur_bot = fp.build_openwork_fleur_de_lis_v2(0.0, -210.0, span_h=92.0, span_w=54.0, z_t1=6.2, z_t2=4.4).mirror([0.0, 1.0, 0.0]).translate([0.0, -420.0, 0.0])
    tracery_flat.extend([fleur_top, fleur_bot])
    parts.append(surf.warp_flat(sg.batch_union(tracery_flat), max_edge=4.5))

    # 4. CONFORMAL 3-TIER CUSPED CATHEDRAL ROSE WINDOW RELIQUARY BOSS (`R = 94 mm` octagonal bezel)!
    bez_oct = sg.revolve_profile_rz(
        [
            (66.0, -8.0), (96.0, -8.0), (96.0, 10.5), (90.0, 16.0),
            (84.0, 16.0), (84.0, 21.0), (76.0, 24.5), (68.0, 24.5),
            (66.0, 16.0), (66.0, -8.0),
        ],
        segs=8,
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, vc, 0.0])
    # Dark recessed stone backing disk inside rose well (`h = -1.5`) so 3-tier rose leaps out in raking bronze!
    rose_back = sg.revolve_profile_rz([(0.0, -8.0), (70.0, -8.0), (70.0, 0.5), (0.0, 0.5)], segs=48).translate([0.0, vc, 0.0])
    # Genuine EmberCore `build_cusped_8petal_rose_window` scaled up cleanly to `R = 67 mm` w/ 3-tier relief!
    rose_fil = fp.build_cusped_8petal_rose_window(0.0, vc, outer_r=67.0, z_t1=17.5, z_t2=12.5, z_t3=8.2)
    # Central 3D faceted 8-point Cathedral Starburst Keystone crowning the center of the rose!
    star_hub = cp.build_faceted_8pt_starburst(0.0, vc, z_floor=8.0, r_card=28.0, r_diag=19.0, r_in=8.5, peak_h=17.0, edge_h=4.5)
    parts.append(surf.warp_flat(sg.batch_union([bez_oct, rose_back, rose_fil, star_hub]), max_edge=3.8))

    # 5. Repeating Gothic Diamond Relief Course & Pyramid Rivets along the Stepped Outer Border!
    rim_poly = sg.resample_closed_polygon(mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-14.0, mf.JoinType.Miter).to_polygons()[0], max_step=6.0)
    idx_riv = np.linspace(0, len(rim_poly) - 1, 32, endpoint=False).astype(int)
    parts.append(sg.build_rivet_course_on_surface(surf, rim_poly[idx_riv], h_base=8.8, rivet_r=4.6, rivet_h=3.8, style="pyramid"))

    return sg.batch_union(parts)


def build_b2_norse_r03() -> mf.Manifold:
    """
    R03 Breakthrough for C02 Norse Runic Viking Round:
      - Transfers our `norse_knotwork` V13 & `celtic_knotwork_weave` techniques onto a spherical dome!
      - TRUE 3D OVER-UNDER CIRCULAR DARBOUX BRAID RING (`3` intertwined double-grooved serpent strands,
        `12` waves, sinusoidal `over_amp=3.4mm`) filling the recessed middle knotwork trough!
      - ALL 24 CRISP BEVELED ELDER FUTHARK RUNES (`FEHU..OTHALA`, `+5.6mm` proud) circling the outer band!
      - TRIPLE HELICAL TWISTED VIKING ROPE MOLDINGS framing the rune ring & inner collar!
      - Fuller forged hemispherical 8-facet Viking iron umbo + scalloped riveted flange + beveled clamps!
    """
    outline = sg.outline_round(radius=250.0, segs=128)
    surf = sg.ShieldSurface(rx=250.0, rz=250.0, dome_x=40.0, dome_z=40.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=12.5, front_bevel_xy=2.6, front_bevel_h=2.4, max_edge=9.5)
    # Carve deep smooth middle knotwork trough (`R = 112..186 mm`, `4.8 mm` deep!)
    cs_trough = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(186.0, 96))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(112.0, 72))])
    t_sheet = surf.build_smooth_dome_sheet(-200.0, 200.0, -200.0, 200.0, h_back=-4.8, h_front=14.0, nu=48, nv=48)
    hull = hull - (t_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_trough, 20.0).translate([0.0, 0.0, -5.0]), max_edge=7.0))

    rim = surf.build_conformal_rim_band(outline, rim_width=20.0, out_flare=3.5, h_back=-13.8, h_front=9.0, stepped=True, max_edge=7.5)
    clamps = sg.build_rim_staple_clamps(
        surf, outline, n_clamps=8, clamp_w=24.0, clamp_in=34.0, h_front=11.0, h_back=-15.0, phase_deg=22.5
    )

    # 1. TRUE 3D OVER-UNDER NORSE SERPENT DARBOUX BRAID FILLING THE RECESSED MIDDLE TROUGH (`R = 116..182 mm`)!
    braid_main = sg.build_circular_darboux_braid_ring(
        surf, u0=0.0, v0=0.0, r_mid=149.0, band_amp=23.0, n_waves=12, n_strands=3,
        h_base=1.6, over_amp=3.4, ribbon_hw=6.6, ribbon_hh=3.0, profile="double_grooved",
    )
    # Secondary counter-woven thin silver-wire serpent tendril locking outer & inner crests cleanly!
    braid_sub = sg.build_circular_darboux_braid_ring(
        surf, u0=0.0, v0=0.0, r_mid=149.0, band_amp=13.5, n_waves=12, n_strands=2,
        h_base=0.6, over_amp=2.6, ribbon_hw=3.8, ribbon_hh=2.2, profile="gothic_keel",
    )

    # 2. ALL 22 ELDER FUTHARK RUNES RADIALLY MAPPED ON THE OUTER CHAMFERED RUNE BAND (`R = 208 mm`)!
    all_runes = list(nk.ELDER_FUTHARK.keys())
    runes_ring = sg.build_elder_futhark_ring_on_surface(
        surf, all_runes, r_ring=208.0, rune_h=24.0, rune_w=13.5, stroke_r=1.85, h_bot=-1.5, h_top=5.4
    )

    # 3. TRIPLE HELICAL TWISTED VIKING ROPE MOLDINGS framing outer rim (`R=228`), inner rune border (`R=188`), & boss collar (`R=111`)!
    ths = np.linspace(0.0, 2.0 * math.pi, 144, endpoint=False)
    rope_out = sg.build_twisted_rope_on_curve(surf, np.column_stack([229.0 * np.cos(ths), 229.0 * np.sin(ths)]), h_base=4.2, n_twists=54, strand_r=3.1, helix_r=2.1)
    rope_mid = sg.build_twisted_rope_on_curve(surf, np.column_stack([188.0 * np.cos(ths), 188.0 * np.sin(ths)]), h_base=4.0, n_twists=46, strand_r=3.1, helix_r=2.1)
    rope_in = sg.build_twisted_rope_on_curve(surf, np.column_stack([111.0 * np.cos(ths), 111.0 * np.sin(ths)]), h_base=4.0, n_twists=30, strand_r=3.0, helix_r=2.0)

    # 4. Fuller Forged Hemispherical 8-Faceted Viking Umbo (softer authentic dome, crisp flange & 8 rivets!)
    boss_dome = sg.revolve_profile_rz(
        [
            (0.0, -10.0), (86.0, -10.0), (86.0, 4.5), (81.0, 7.8),
            (65.0, 8.2), (62.0, 12.5), (60.0, 22.0), (52.0, 35.0),
            (38.0, 45.5), (18.0, 52.0), (7.5, 55.5), (0.0, 58.0),
        ],
        segs=8,  # Authentic forged 8-facet conical-hemispherical iron umbo!
    ).rotate([0.0, 0.0, 22.5])
    # Smooth turned collar rim & 8 proud iron rivets pinning the umbo flange
    boss_collar = sg.revolve_profile_rz([(60.0, -8.0), (88.0, -8.0), (88.0, 5.0), (82.0, 8.2), (62.0, 8.2), (60.0, 4.0)], segs=64)
    # 4 forged iron radiating boss-straps + twin rivets tying umbo -> inner rope ring!
    straps: List[mf.Manifold] = []
    for k in range(8):
        ang = math.radians(k * 45.0)
        riv = sg.revolve_profile_rz([(0.0, 0.0), (5.2, 0.0), (4.8, 8.5), (3.0, 11.8), (0.0, 12.6)], segs=16)
        straps.append(riv.translate([74.5 * math.cos(ang), 74.5 * math.sin(ang), 0.0]))
        if k % 2 == 0:
            st = mf.Manifold.cube([34.0, 14.0, 7.2], center=True).translate([94.0, 0.0, 3.2]).rotate([0.0, 0.0, k * 45.0])
            straps.append(st)
            straps.append(riv.translate([98.0 * math.cos(ang), 98.0 * math.sin(ang), 0.0]))
    boss = surf.warp_flat(sg.batch_union([boss_dome, boss_collar, *straps]), max_edge=4.5)

    return sg.batch_union([hull, rim, clamps, braid_main, braid_sub, runes_ring, rope_out, rope_mid, rope_in, boss])


def build_b3_clockwork_r03() -> mf.Manifold:
    """
    R03 Breakthrough for C03 Aether Clockwork Astrolabe Buckler:
      - Transfers `steampunk_clockwork` & `clockwork_horology` directly onto the curved buckler dome!
      - MULTI-PLANE EXPOSED INVOLUTE GEAR TRAIN (`3` distinct Z-planes inside the deep 9mm basin!):
          * Plane 1 (`h=-7.2..-2.5`): Giant 36T coaxial sun gear + 4 large meshing 22T outer planetary
            spoked gears + 4 coiled Archimedean mainspring barrels!
          * Plane 2 (`h=-3.0..+1.6`): 8 Swiss curved-S-spoke horology balance/train wheels + bearing caps!
          * Plane 3 (`h=+3.5..+9.5`): Arched skeletonized watchmaker retaining bridge & bolted tension ring!
      - OPEN-WORKED CENTRAL TOURBILLON ESCAPEMENT: Curved 5-S-spoke balance wheel, visible central
        coiled hairspring spiral, elevated double-bolted arched bridge bar & jewel axle cap!
      - 72-DIVISION VERNIER DEGREE BEZEL + Heavy bolted industrial cardinal trunnion clamps!
    """
    outline = sg.outline_scalloped_buckler(radius=216.0, lobes=8, lobe_amp=14.0, cusp_power=0.85, segs=192)
    surf = sg.ShieldSurface(rx=218.0, rz=218.0, dome_x=40.0, dome_z=40.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=14.5, front_bevel_xy=2.4, front_bevel_h=2.4, max_edge=9.0)
    # Deep 9.0 mm mechanical gear basin (`R = 166 mm`) + recessed vernier track (`R = 175..189 mm`)!
    basin_cut = surf.carve_smooth_recess_bay(sg.outline_round(166.0, 96), depth_mm=9.0, bevel_out=3.5, bevel_h=3.5)
    cs_v = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(189.0, 112))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(175.0, 112))])
    v_sheet = surf.build_smooth_dome_sheet(-200.0, 200.0, -200.0, 200.0, h_back=-2.4, h_front=14.0, nu=44, nv=44)
    vernier_cut = v_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_v, 18.0).translate([0.0, 0.0, -4.0]), max_edge=7.0)
    hull = sg.batch_diff(hull, [basin_cut, vernier_cut])

    rim = surf.build_conformal_rim_band(outline, rim_width=24.0, out_flare=2.5, h_back=-15.2, h_front=9.0, stepped=True, max_edge=7.0)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. Precision 72-Division Vernier Degree Dial Ring + Inner Stepped Astrolabe Bezel (`R = 166 mm`)!
    ths = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([168.0 * np.cos(ths), 168.0 * np.sin(ths)]), 5.5, 6.4, 5.4, profile="cnc_chamfer", closed_loop=True))
    ticks: List[mf.Manifold] = []
    for k in range(72):
        ang = k * 5.0
        if k % 6 == 0:
            ln, wt, ht = 13.0, 3.0, 5.6
        elif k % 3 == 0:
            ln, wt, ht = 10.0, 2.1, 4.4
        else:
            ln, wt, ht = 7.0, 1.35, 3.4
        ticks.append(mf.Manifold.cube([ln, wt, ht], center=True).translate([181.5, 0.0, -0.4]).rotate([0.0, 0.0, ang]))
    parts.append(surf.warp_flat(sg.batch_union(ticks), max_edge=0.0))

    # 2. Heavy Bolted Industrial Trunnion Clamps (4 Cardinal) + 8 Lobe Hex-Bolt Brackets!
    lobe_bolts: List[Tuple[float, float]] = []
    trunnions: List[mf.Manifold] = []
    for k in range(8):
        ang_deg = k * 45.0
        ar = math.radians(ang_deg)
        lobe_bolts.append((198.0 * math.cos(ar), 198.0 * math.sin(ar)))
        # Stepped chamfered perimeter clamp flange
        lug = mf.Manifold.cube([26.0, 22.0, 14.5], center=True).translate([196.0, 0.0, 3.8]).rotate([0.0, 0.0, ang_deg])
        trunnions.append(lug)
        if k % 2 == 0:
            # Heavy stepped industrial cardinal trunnion bracket + winding crown + twin flanking flange bolts!
            tr_box = mf.Manifold.cube([36.0, 38.0, 18.0], center=True).translate([204.0, 0.0, 3.5]).rotate([0.0, 0.0, ang_deg])
            kn = sg.revolve_profile_rz(
                [(0.0, 0.0), (11.5, 0.0), (13.0, 7.0), (9.5, 11.0), (15.5, 16.0), (15.5, 22.0), (11.0, 26.0), (0.0, 28.0)],
                segs=16,
            ).rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, ang_deg]).translate([216.0 * math.cos(ar), 216.0 * math.sin(ar), -1.0])
            trunnions.extend([tr_box, kn])
            # Twin side bolts on trunnion ears
            for s_off in (-13.0, 13.0):
                bx = 200.0 * math.cos(ar) - s_off * math.sin(ar)
                by = 200.0 * math.sin(ar) + s_off * math.cos(ar)
                lobe_bolts.append((bx, by))
    parts.append(surf.warp_flat(sg.batch_union(trunnions), max_edge=5.0))
    parts.append(sg.build_rivet_course_on_surface(surf, lobe_bolts, h_base=11.5, rivet_r=4.6, rivet_h=3.8, style="hex_bolt"))

    # 3. MULTI-PLANE EXPOSED INVOLUTE GEAR TRAIN (PLANES 1 & 2 INSIDE THE 9mm DEEP BASIN)!
    gears_flat: List[mf.Manifold] = []
    # Plane 1a: Giant central 36-tooth coaxial sun wheel (`R_pitch = 68.4 mm`, `h = -9.5..-2.8`)
    gears_flat.append(
        sp.make_involute_spur_gear_flat(
            0.0, 0.0, module=3.8, n_teeth=36, z_bot=-10.2, z_top=-2.6,
            n_spokes=6, rim_width=7.5, hub_r=18.0, hub_z_extra=2.0, x_comp=1.0,
        )
    )
    # Plane 1b: 4 Large Meshing Outer Planetary Involute Spur Gears (`R_pitch = 38.0 mm`, at `R = 106.4 mm`, diagonals!)
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        cx, cy = 106.4 * math.cos(ar), 106.4 * math.sin(ar)
        gears_flat.append(
            sp.make_involute_spur_gear_flat(
                cx, cy, module=3.8, n_teeth=20, z_bot=-10.2, z_top=-2.6,
                n_spokes=5, rim_width=6.2, hub_r=10.5, hub_z_extra=2.8, phase_rad=0.16, x_comp=1.0,
            )
        )
        # Bearing axle boss rising cleanly up to the retaining bridge
        gears_flat.append(mf.Manifold.cylinder(14.0, 6.2, 5.2, circular_segments=20).translate([cx, cy, -10.0]))

    # Plane 1c: 4 Coiled Archimedean Mainspring Barrels nestled in the 4 cardinal quadrants (`R = 122 mm`)!
    for k in range(4):
        ar = math.radians(k * 90.0)
        cx, cy = 122.0 * math.cos(ar), 122.0 * math.sin(ar)
        barrel = ch.make_archimedean_mainspring_barrel_flat(
            0.0, 0.0, r_barrel_out=32.0, n_teeth=28, n_turns=2.35, z_bot=-10.0, z_top=-1.4, phase_rad=k * 0.4
        ).translate([cx, cy, 0.0])
        gears_flat.append(barrel)

    # Plane 2: 8 Swiss Curved-S-Spoke Horology Wheels staggered at mid-height (`h = -4.0..+2.0`, `R = 136` & `R = 82`)!
    for k in range(8):
        ar = math.radians(k * 45.0 + 22.5)
        cx, cy = 126.0 * math.cos(ar), 126.0 * math.sin(ar)
        sw = ch.make_swiss_curved_spoke_gear_flat(
            cx, cy, module=2.45, n_teeth=24, z_bot=-10.0, z_top=1.8,
            n_spokes=5, spoke_curve_rad=0.62, rim_width=4.6, hub_r=7.5, hub_z_extra=2.4,
            chamfer=0.8, corbel_lower_teeth=0.0,
        )
        gears_flat.append(sw)
        # Small meshing intermediate pinion gear (`R = 82 mm`)!
        px, py = 80.0 * math.cos(ar), 80.0 * math.sin(ar)
        pin = sp.make_involute_spur_gear_flat(
            px, py, module=2.45, n_teeth=14, z_bot=-10.0, z_top=2.2,
            n_spokes=4, rim_width=3.6, hub_r=5.2, hub_z_extra=2.0, phase_rad=0.22, x_comp=1.0,
        )
        gears_flat.append(pin)

    parts.append(surf.warp_flat(sg.batch_union(gears_flat), max_edge=4.5))

    # 4. Plane 3: Elevated Arched Watchmaker Skeleton Bridge (`h = +5.2..+9.5`) Floating Cleanly OVER the Gear Train!
    # Concentric bolted tension ring (`R = 108 mm`, elevated clear above Plane 1 & 2 gears!)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([108.0 * np.cos(ths), 108.0 * np.sin(ths)]), 6.2, 6.2, 3.6, profile="cnc_chamfer", closed_loop=True))
    bridge_bolts: List[Tuple[float, float]] = []
    for k in range(4):
        ar = math.radians(k * 90.0)
        rs = np.linspace(54.0, 168.0, 20)
        # Arch bridge smoothly over the mainspring barrels so real daylight/shadow sits underneath!
        ts_b = np.linspace(0.0, 1.0, 20)
        h_arc = 5.5 + 3.2 * np.sin(math.pi * ts_b)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs * math.cos(ar), rs * math.sin(ar)]), h_arc, 9.2, 3.8, profile="cnc_chamfer"))
        bridge_bolts.extend([(108.0 * math.cos(ar), 108.0 * math.sin(ar)), (158.0 * math.cos(ar), 158.0 * math.sin(ar))])
        # Diagonal secondary tie-struts anchored cleanly onto the planetary gear axles!
        ad = math.radians(k * 90.0 + 45.0)
        rs_d = np.linspace(54.0, 166.0, 18)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs_d * math.cos(ad), rs_d * math.sin(ad)]), 5.8, 5.2, 3.2, profile="cnc_chamfer"))
        bridge_bolts.append((108.0 * math.cos(ad), 108.0 * math.sin(ad)))
    parts.append(sg.build_rivet_course_on_surface(surf, bridge_bolts, h_base=9.4, rivet_r=4.6, rivet_h=3.6, style="hex_bolt"))

    # 5. OPEN-WORKED CENTRAL TOURBILLON ESCAPEMENT & CURVED-SPOKE BALANCE WHEEL HUB!
    hub_well = sg.revolve_profile_rz(
        [(48.0, -10.0), (68.0, -10.0), (68.0, 8.0), (62.0, 14.0), (54.0, 14.0), (52.0, 22.0), (46.0, 22.0), (46.0, -10.0)],
        segs=64,
    )
    # Recessed inner dark watch-plate floor (`h = 2.0`) supporting a visible coiled hairspring (`h = 2..12`)!
    hub_floor = sg.revolve_profile_rz([(0.0, -10.0), (52.0, -10.0), (52.0, 2.0), (0.0, 2.0)], segs=48)
    hairspring = ch.make_archimedean_mainspring_barrel_flat(
        0.0, 0.0, r_barrel_out=42.0, n_teeth=32, n_turns=2.8, z_bot=0.0, z_top=12.5
    )
    # Open curved 5-S-spoke balance wheel elevated proudly at `h = 18..27`!
    bal_wheel = ch.make_swiss_curved_spoke_gear_flat(
        0.0, 0.0, module=2.4, n_teeth=36, z_bot=18.0, z_top=26.5,
        n_spokes=5, spoke_curve_rad=0.68, rim_width=6.2, hub_r=11.0, hub_z_extra=4.0,
        chamfer=0.9, corbel_lower_teeth=0.0,
    )
    # Arched double-bolted Swiss Tourbillon Cock Bridge spanning over the balance wheel (`h = 28..38`)!
    t_pts = sg.sample_bezier_3d([-56.0, 0.0, 14.0], [-42.0, 0.0, 34.0], [42.0, 0.0, 34.0], [56.0, 0.0, 14.0], 28)
    t_rings = []
    sec_c = sg._sweep_section_2d("cnc_chamfer")
    for i in range(len(t_pts)):
        tv = t_pts[min(i + 1, 27)] - t_pts[max(i - 1, 0)]
        tv /= max(float(np.linalg.norm(tv)), 1e-9)
        bv = np.array([0.0, 1.0, 0.0])
        nv = np.cross(tv, bv)
        nv /= max(float(np.linalg.norm(nv)), 1e-9)
        w_t = 6.2 + 5.0 * math.exp(-((i - 13.5) / 5.0) ** 2)
        t_rings.append(t_pts[i][None, :] + (sec_c[:, 0:1] * w_t) * bv[None, :] + (sec_c[:, 1:2] * 4.2) * nv[None, :])
    t_bridge = sg.loft_rings_manifold(t_rings, cap_ends=True, name="tourbillon_bridge")
    # Faceted jewel chaton axle cap at very apex (`h = 38..45`)
    axle = sg.revolve_profile_rz([(0.0, 0.0), (8.5, 0.0), (8.5, 36.0), (11.0, 38.0), (7.5, 43.0), (0.0, 45.0)], segs=24)
    parts.append(surf.warp_flat(sg.batch_union([hub_well, hub_floor, hairspring, bal_wheel, t_bridge, axle]), max_edge=4.0))

    return sg.batch_union(parts)


def build_b4_abyssal_r03() -> mf.Manifold:
    """
    R03 Breakthrough for C04 Abyssal Bone & Coral Carapace:
      - KILLS THE SMOOTH PLATTER! Transfers EmberCore V9/V10 Volumetric SDF `level_set()`
        Trabecular Bone-Coral Webbing (`build_volumetric_coral_web_on_surface`) filling the entire
        deep recessed carapace cavity with organically rounded porous coral fenestrations!
      - Upgrades all 12 sweeping curved skeletal dragon-ribs with crisp vertebral osteoderm crests,
        flared organic root-tendon fillets fusing cleanly into the central Ammonite spiral boss!
      - Replaces smooth kite border with irregular undulating bone-carapace rim encrusted with
        cratered volcanic barnacle clusters + deeply growth-ringed fluted asymmetric tusks!
    """
    outline = sg.outline_abyssal_carapace(half_w=202.0, top_h=270.0, bot_h=305.0, n_seg=36)
    surf = sg.ShieldSurface(rx=218.0, rz=320.0, dome_x=52.0, dome_z=30.0, keel_depth=12.0, keel_softness=26.0, v_center=-10.0)
    u0, v0 = -4.0, 14.0

    hull = surf.build_curved_hull(outline, thickness_mm=13.0, front_bevel_xy=3.4, front_bevel_h=3.0, max_edge=10.0)
    # Deep 7.0 mm recessed dark cavity beneath the volumetric coral webbing (`h = -7.0`)!
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-26.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=7.0, bevel_out=5.0, bevel_h=4.0)

    # 1. VOLUMETRIC SDF POROUS TRABECULAR CORAL LATTICE (KILLS SMOOTH METAL PLATTER!)
    coral_web = sg.build_volumetric_coral_web_on_surface(
        surf, outline, inset_mm=22.0, h_bot=-8.2, h_top=3.2, n_cells=92, wall_half_w=4.4, seed=404
    )

    # 2. Irregular Organic Serrated Bone Exoskeleton Rim (replaces smooth uniform kite band!)
    poly_rim = sg.resample_closed_polygon(outline, max_step=9.0)
    ts_p = np.linspace(0.0, 1.0, len(poly_rim), endpoint=False)
    # Undulating organic bone thickness & height along the perimeter!
    hw_rim = 13.5 + 4.8 * np.sin(ts_p * 14.0 * 2.0 * math.pi) + 2.4 * np.cos(ts_p * 9.0 * 2.0 * math.pi)
    hh_rim = 11.5 + 3.2 * np.sin(ts_p * 14.0 * 2.0 * math.pi + 0.5)
    rim_org = surf.sweep_curve_on_surface(poly_rim, h_vals=1.8, half_w=hw_rim, half_h=hh_rim, profile="bone_rib", closed_loop=True)

    parts: List[mf.Manifold] = [hull, coral_web, rim_org]

    # 3. Growth-Ringed Fluted Asymmetric Bone Tusks & Serrated Lateral Carapace Mandible Spines!
    horn_specs = [
        ([18.0, 252.0], [72.0, 294.0], [118.0, 342.0], [92.0, 396.0], 19.0, 2.5, 7.0, 7),
        ([-34.0, 254.0], [-94.0, 288.0], [-142.0, 320.0], [-156.0, 360.0], 16.0, 2.2, 6.0, 6),
        ([-18.0, -285.0], [-54.0, -338.0], [-92.0, -370.0], [-116.0, -346.0], 17.5, 2.5, 6.5, 6),
        ([24.0, -250.0], [66.0, -288.0], [90.0, -316.0], [80.0, -342.0], 11.5, 2.0, 4.5, 4),
        ([178.0, 165.0], [220.0, 196.0], [248.0, 228.0], [242.0, 260.0], 12.5, 2.0, 4.5, 4),
        ([194.0, 72.0], [238.0, 94.0], [266.0, 122.0], [262.0, 150.0], 12.0, 2.0, 4.2, 4),
        ([192.0, -24.0], [234.0, -14.0], [260.0, 8.0], [258.0, 32.0], 11.5, 2.0, 4.0, 4),
        ([166.0, -118.0], [208.0, -118.0], [234.0, -104.0], [236.0, -82.0], 11.0, 2.0, 3.8, 4),
        ([112.0, -196.0], [150.0, -206.0], [176.0, -202.0], [188.0, -184.0], 10.5, 2.0, 3.8, 3),
        ([-164.0, 175.0], [-208.0, 208.0], [-238.0, 238.0], [-232.0, 268.0], 12.0, 2.0, 4.5, 4),
        ([-172.0, 74.0], [-218.0, 94.0], [-246.0, 118.0], [-242.0, 142.0], 11.5, 2.0, 4.2, 4),
        ([-188.0, -28.0], [-230.0, -24.0], [-256.0, -10.0], [-252.0, 12.0], 11.5, 2.0, 4.0, 4),
        ([-166.0, -126.0], [-206.0, -138.0], [-232.0, -134.0], [-236.0, -114.0], 11.0, 2.0, 3.8, 4),
        ([-114.0, -208.0], [-150.0, -228.0], [-178.0, -234.0], [-186.0, -216.0], 10.5, 2.0, 3.8, 3),
    ]
    for p0, p1, p2, p3, hw0, hw1, h_c, n_rings in horn_specs:
        uv_h = sg.sample_bezier_2d(p0, p1, p2, p3, 28)
        ts = np.linspace(0.0, 1.0, 28)
        # Authentic bone-tusk growth rings modulating radius cleanly along the tusk!
        ring_mod = 1.0 + 0.16 * np.sin(ts * n_rings * 2.0 * math.pi) * (1.0 - 0.65 * ts)
        hw = (hw0 * ((1.0 - ts) ** 1.12) + hw1 * ts) * ring_mod
        hh = ((hw0 * 0.88) * ((1.0 - ts) ** 1.12) + hw1 * ts) * ring_mod
        hs = h_c * (1.0 - 0.50 * ts) + 5.0 * np.sin(math.pi * ts)
        parts.append(surf.sweep_curve_on_surface(uv_h, hs, half_w=hw, half_h=hh, profile="bone_rib"))

    # 4. Articulated Skeletal Dragon-Ribcage + Vertebral Dorsal Spine + Root-Webbing Tendons!
    sp_uv = sg.sample_bezier_2d([6.0, 260.0], [16.0, 120.0], [-18.0, -90.0], [-20.0, -295.0], 54)
    ts_s = np.linspace(0.0, 1.0, 54)
    sp_hw = 10.5 + 4.2 * (np.sin(ts_s * 12.0 * math.pi) ** 2)
    sp_hh = 9.5 + 4.8 * (np.sin(ts_s * 12.0 * math.pi) ** 2)
    parts.append(surf.sweep_curve_on_surface(sp_uv, 6.0, half_w=sp_hw, half_h=sp_hh, profile="bone_rib"))

    rib_targets = [
        (178.0, 165.0), (194.0, 72.0), (192.0, -24.0), (166.0, -118.0), (112.0, -196.0), (36.0, -248.0),
        (-164.0, 175.0), (-172.0, 74.0), (-188.0, -28.0), (-166.0, -126.0), (-114.0, -208.0), (-46.0, 245.0),
    ]
    barnacle_sites: List[Tuple[float, float, float]] = []
    for r_i, (tx, ty) in enumerate(rib_targets):
        ang = math.atan2(ty - v0, tx - u0)
        r_len = math.hypot(tx - u0, ty - v0)
        # Flared anatomical root anchor starting inside the spiral collar
        p_a = [u0 + 38.0 * math.cos(ang), v0 + 38.0 * math.sin(ang)]
        p_b = [u0 + 0.40 * r_len * math.cos(ang + 0.20), v0 + 0.40 * r_len * math.sin(ang + 0.20)]
        p_c = [u0 + 0.74 * r_len * math.cos(ang + 0.08), v0 + 0.74 * r_len * math.sin(ang + 0.08)]
        uv_r = sg.sample_bezier_2d(p_a, p_b, p_c, [tx, ty], 32)
        ts_r = np.linspace(0.0, 1.0, 32)
        # Flared root tendon + osteoderm vertebral knobs arching high (`+14mm`) over porous coral!
        root_flare = 1.0 + 0.48 * np.exp(-((ts_r) / 0.16) ** 2)
        knobs = 2.4 * (np.sin(ts_r * 6.0 * math.pi) ** 2)
        h_rib = 4.2 + 9.5 * np.sin(math.pi * ts_r) + knobs * 0.8
        hw_rib = (8.4 * (1.0 - 0.36 * ts_r) * root_flare) + knobs * 0.6
        parts.append(surf.sweep_curve_on_surface(uv_r, h_rib, half_w=hw_rib, half_h=hw_rib * 0.90, profile="bone_rib"))
        # Add clustered volcanic barnacles encrusting the rim-rib junctions!
        barnacle_sites.append((tx * 0.93, ty * 0.93, 9.5 + (r_i % 3) * 2.2))
        barnacle_sites.append((tx * 0.87 + 12.0 * math.sin(ang), ty * 0.87 - 12.0 * math.cos(ang), 6.2))
        barnacle_sites.append((tx * 0.95 - 11.0 * math.sin(ang), ty * 0.95 + 11.0 * math.cos(ang), 5.4))

    parts.append(sg.build_barnacle_cluster_on_surface(surf, barnacle_sites, h_base=3.0))

    # 5. Sculpted Mathematical Logarithmic Ammonite Spiral Boss (`2.4` turns + 26 chamber septa!)
    parts.append(
        sg.build_ammonite_spiral_boss(
            surf, u0=u0, v0=v0, turns=2.40, r_start=5.5, r_end=72.0, h_peak=50.0, n_septa=26
        )
    )
    return sg.batch_union(parts)


# ==============================================================================
# ROUND 04: GOLDEN SHIELD RELIEF SCALE (`8-16 mm`), DEEP SHADOW CAVITIES,
#           ZERO-COLLISION TRACERY, WOOD PLANKS, HAMMER-PEEN & TAUBIN ORGANIC!
# (Directly answers every single R03 critic finding + fixes B4 nm=1 -> 0 & weight!)
# ==============================================================================
CYL_X_FIX = 1.0 / 0.8903773040106032  # Restores exact 1:1 circularity on `clockwork_horology` flat gears!


def build_b1_cathedral_r04() -> mf.Manifold:
    """
    R04 Master Upgrade for C01 Cathedral Reliquary Kite:
      - ZERO-COLLISION BOUNDED ARCHITECTURAL BAYS (completely eliminates stray colliding arches!)
      - Deeply recessed (`7.5 mm`) fluted vertical Gothic Lancet Nave panels across the lower 60%
        framed by tall chamfered buttress mullions (`+11 mm` proud) w/ pointed gothic arch heads!
      - True 3-Bay Stepped Gothic Cathedral Crown Facade w/ pierced lancet alcoves & flanking piers!
      - Multi-Depth 3-Tier Cathedral Rose Window (`18 mm` shadow depth, inner 12-petal trefoil ring +
        outer 8-petal cusped rose + faceted starburst keystone + corbel docking capitals)!
      - Slimmed shell (`~1280g` print mass instead of `1801g`!).
    """
    outline = sg.outline_gothic_kite(half_w=212.0, top_h=245.0, bot_h=345.0, crown_peak=42.0, shoulder_z=155.0)
    surf = sg.ShieldSurface(rx=225.0, rz=345.0, dome_x=50.0, dome_z=24.0, keel_depth=15.0, keel_softness=16.0, v_center=-20.0)
    vc = 34.0

    # Leaner 10.5mm base hull + deep 6.2mm recessed cathedral field -> crisp shadows & lighter print weight!
    hull = surf.build_curved_hull(outline, thickness_mm=10.5, front_bevel_xy=2.6, front_bevel_h=2.4, max_edge=10.0)
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-28.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=6.2, bevel_out=3.0, bevel_h=3.0)

    # Carve deep central rose shadow well (`R = 68 mm`, `8.0 mm` deep down to `h = -8.0` -> dramatic depth!)
    hull = hull - surf.carve_smooth_recess_bay(
        [(68.0 * math.cos(t), vc + 68.0 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64, endpoint=False)],
        depth_mm=7.2, bevel_out=2.0, bevel_h=2.0,
    )

    rim = surf.build_conformal_rim_band(outline, rim_width=28.0, out_flare=3.5, h_back=-11.5, h_front=10.5, stepped=True, max_edge=7.5)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. TRUE 3-BAY STEPPED CATHEDRAL CROWN FACADE w/ PIERCED LANCET ALCOVES & CROCKET SPIRES!
    def _gothic_spire_flat(h_spire: float, base_r: float, crock_n: int = 3) -> mf.Manifold:
        rz = [
            (0.0, 0.0), (base_r * 1.15, 0.0), (base_r * 1.15, h_spire * 0.14),
            (base_r * 0.84, h_spire * 0.18), (base_r * 0.90, h_spire * 0.34),
            (base_r * 0.65, h_spire * 0.42), (base_r * 0.38, h_spire * 0.72),
            (base_r * 0.20, h_spire * 0.88), (0.0, h_spire),
        ]
        sp_m = sg.revolve_profile_rz(rz, segs=8, scale_x=1.0, scale_y=0.68).rotate([-90.0, 0.0, 0.0])
        crocks = [sp_m]
        for k in range(crock_n):
            frac = 0.24 + k * 0.17
            yy = frac * h_spire
            rr = base_r * (0.90 - 0.62 * frac)
            bud = sg.revolve_profile_rz([(0.0, 0.0), (rr * 0.46, 4.0), (0.0, 12.5)], segs=6)
            crocks.append(bud.rotate([0.0, 90.0, 0.0]).translate([rr * 0.62, yy, 0.0]))
            crocks.append(bud.rotate([0.0, -90.0, 0.0]).translate([-rr * 0.62, yy, 0.0]))
        return sg.batch_union(crocks)

    # Central Cathedral Gable + Twin Flanking Side-Gables pierced with clean pointed lancet windows!
    gable_main = mf.Manifold.extrude(mf.CrossSection([[(-66.0, 232.0), (66.0, 232.0), (58.0, 290.0), (0.0, 348.0), (-58.0, 290.0)]]), 19.0).translate([0.0, 0.0, -9.5])
    # Side stepped cathedral gable wings (`x = 58..146`)
    gable_side_r = mf.Manifold.extrude(mf.CrossSection([[(54.0, 205.0), (148.0, 185.0), (138.0, 238.0), (96.0, 274.0), (54.0, 245.0)]]), 17.0).translate([0.0, 0.0, -9.0])
    gable_all = sg.batch_union([gable_main, gable_side_r, sg.mirror_x(gable_side_r)])
    # Carve 3 crisp pointed lancet windows cleanly through the 3 cathedral gables!
    lancet_cuts = []
    for xc, yb, yt, hw in ((0.0, 250.0, 320.0, 17.0), (96.0, 212.0, 256.0, 13.0), (-96.0, 212.0, 256.0, 13.0)):
        ym = yb + 0.56 * (yt - yb)
        lc = mf.Manifold.extrude(
            mf.CrossSection([[(xc - hw, yb), (xc + hw, yb), (xc + hw, ym), (xc + hw * 0.55, yt - 10.0), (xc, yt), (xc - hw * 0.55, yt - 10.0), (xc - hw, ym)]]),
            30.0,
        ).translate([0.0, 0.0, -15.0])
        lancet_cuts.append(lc)
    gable_all = sg.batch_diff(gable_all, lancet_cuts)

    # Bold stepped roof-rake moldings framing main & side gables
    for pts_r in (
        sg.sample_bezier_2d([64.0, 242.0], [44.0, 296.0], [20.0, 328.0], [0.0, 352.0], 18),
        sg.sample_bezier_2d([56.0, 244.0], [74.0, 260.0], [88.0, 270.0], [96.0, 278.0], 14),
        sg.sample_bezier_2d([96.0, 278.0], [116.0, 262.0], [132.0, 246.0], [144.0, 232.0], 14),
    ):
        parts.append(surf.sweep_curve_on_surface(pts_r, 8.0, half_w=7.2, half_h=6.8, profile="gothic_keel"))
        pts_l = pts_r.copy(); pts_l[:, 0] *= -1.0
        parts.append(surf.sweep_curve_on_surface(pts_l, 8.0, half_w=7.2, half_h=6.8, profile="gothic_keel"))

    main_spire = _gothic_spire_flat(72.0, 20.0, crock_n=3).translate([0.0, 316.0, 0.0])
    pier_in_r = _gothic_spire_flat(86.0, 14.5, crock_n=3).translate([62.0, 232.0, 0.0])
    pier_mid_r = _gothic_spire_flat(62.0, 13.5, crock_n=2).translate([144.0, 202.0, 0.0])
    sh_r = _gothic_spire_flat(42.0, 12.5, crock_n=1).rotate([0.0, 0.0, -48.0]).translate([196.0, 168.0, 0.0])
    bot_fin = _gothic_spire_flat(44.0, 15.0, crock_n=2).rotate([0.0, 0.0, 180.0]).translate([0.0, -334.0, 0.0])
    parts.append(surf.warp_flat(sg.batch_union([
        gable_all, main_spire, pier_in_r, sg.mirror_x(pier_in_r), pier_mid_r, sg.mirror_x(pier_mid_r),
        sh_r, sg.mirror_x(sh_r), bot_fin,
    ]), max_edge=5.0))

    # 2. CLEAN ZERO-COLLISION GOTHIC ARCHITECTURAL RIBS + FLUTED VERTICAL LANCET NAVE!
    # Vertical central keel spine (broken cleanly at the rose window `v = vc ± 84` so zero overlap!)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([np.zeros(24), np.linspace(vc + 84.0, 248.0, 24)]), 4.0, 10.5, 9.5, profile="gothic_keel"))
    parts.append(surf.sweep_curve_on_surface(np.column_stack([np.zeros(32), np.linspace(-332.0, vc - 84.0, 32)]), 4.0, 10.5, 9.5, profile="gothic_keel"))
    # Horizontal shoulder transom dividing Upper Triforium Bays from Lower Lancet Nave (`v = vc`, outside rose!)
    for sx in (-1.0, 1.0):
        parts.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(sx * 86.0, sx * 190.0, 16), np.full(16, vc)]), 4.0, 8.2, 8.0, profile="gothic_keel"))

    # LOWER NAVE: 6 Tall Conformal Vertical Gothic Lancet Panels bounded strictly inside `v < vc - 8`!
    # Mullion X positions: `u = ±44, ±92, ±140` running down cleanly to the exact kite inner contour!
    def _kite_lower_v(u_abs: float) -> float:
        # Exact inner lower kite boundary approximation matching `outline_gothic_kite` offset -28mm
        t = min(1.0, u_abs / 184.0)
        return -314.0 + 340.0 * (t ** 1.38)

    nave_flat: List[mf.Manifold] = []
    # Vertical fluted Gothic nave mullions (`u = ±46, ±96, ±144`) stopping cleanly at the rose bezel or transom!
    for ux in (-142.0, -94.0, -46.0, 46.0, 94.0, 142.0):
        v_bot = _kite_lower_v(abs(ux))
        # Top of vertical mullion docks cleanly into horizontal transom `vc` OR outer bezel radius `R=92`!
        if abs(ux) < 88.0:
            v_top = vc - math.sqrt(max(92.0 * 92.0 - ux * ux, 100.0))
        else:
            v_top = vc - 2.0
        if v_top > v_bot + 26.0:
            uv_m = np.column_stack([np.full(22, ux), np.linspace(v_bot, v_top, 22)])
            parts.append(surf.sweep_curve_on_surface(uv_m, 2.5, half_w=5.8, half_h=7.8, profile="gothic_keel"))
            # Stepped Gothic corbel capital at top docking point!
            cap_c = sg.revolve_profile_rz([(0.0, -5.0), (8.5, -5.0), (9.5, 4.0), (7.5, 8.5), (0.0, 9.0)], segs=6).translate([ux, v_top, 0.0])
            nave_flat.append(cap_c)

    # Strictly bay-bounded Pointed Gothic Lancet Arch Heads inside each of the 6 lower vertical bays!
    bay_pairs = [(4.0, 44.0), (48.0, 92.0), (96.0, 140.0)]
    for sx in (-1.0, 1.0):
        for x0, x1 in bay_pairs:
            xl, xr = (sx * x0, sx * x1) if sx > 0 else (sx * x1, sx * x0)
            xm = 0.5 * (xl + xr)
            bw = 0.5 * (xr - xl)
            v_b = _kite_lower_v(max(abs(xl), abs(xr))) + 10.0
            v_t = (vc - math.sqrt(max(94.0 * 94.0 - xm * xm, 100.0)) - 6.0) if abs(xm) < 88.0 else (vc - 10.0)
            if v_t > v_b + 55.0:
                y_spr = v_t - bw * 1.45
                arch_b = fp.build_pointed_openwork_arch(
                    x_left=xl + 2.0, x_right=xr - 2.0, y_spring=y_spr, y_apex=v_t,
                    p1_xy=(xl + 3.0, y_spr + bw * 0.55), p2_xy=(xl + bw * 0.45, v_t - bw * 0.35),
                    half_w=3.2, height_z=5.6, z_bot=-7.0,
                )
                nave_flat.append(arch_b)
                # Recessed slim trefoil quatrefoil neatly centered inside the pointed bay!
                if bw > 16.0:
                    nave_flat.append(
                        fp.build_pierced_quatrefoil_medallion(xm, y_spr - bw * 0.25, outer_r=bw * 0.62, z_outer=4.8, z_foils=3.2).translate([0.0, 0.0, -2.5])
                    )

        # UPPER TRIFORIUM BAYS (`v = vc + 8 .. 215`, strictly bounded outside rose bezel!):
        for x0, x1, v_top_u in ((92.0, 146.0, 194.0), (146.0, 182.0, 162.0)):
            xl, xr = (sx * x0, sx * x1) if sx > 0 else (sx * x1, sx * x0)
            xm = 0.5 * (xl + xr)
            bw = 0.5 * (xr - xl)
            # Vertical upper colonnette
            uv_u = np.column_stack([np.full(16, sx * x0), np.linspace(vc, v_top_u + 16.0, 16)])
            parts.append(surf.sweep_curve_on_surface(uv_u, 2.5, half_w=5.5, half_h=7.2, profile="gothic_keel"))
            # Bounded pointed lancet arch head
            y_spu = v_top_u - bw * 1.4
            nave_flat.append(
                fp.build_pointed_openwork_arch(
                    x_left=xl + 2.0, x_right=xr - 2.0, y_spring=y_spu, y_apex=v_top_u,
                    p1_xy=(xl + 3.0, y_spu + bw * 0.55), p2_xy=(xl + bw * 0.45, v_top_u - bw * 0.35),
                    half_w=3.2, height_z=5.6, z_bot=-7.0,
                )
            )
            # Twin upper trefoil oculi
            nave_flat.append(
                fp.build_pierced_quatrefoil_medallion(xm, vc + 56.0, outer_r=min(bw * 0.68, 17.0), z_outer=5.0, z_foils=3.4).translate([0.0, 0.0, -2.5])
            )
    # Upper central fleur-de-lis crest neatly framed between rose top (`v=128`) & gable base (`v=234`)!
    nave_flat.append(fp.build_openwork_fleur_de_lis_v2(0.0, 182.0, span_h=88.0, span_w=68.0, z_t1=7.2, z_t2=4.8))
    parts.append(surf.warp_flat(sg.batch_union(nave_flat), max_edge=4.5))

    # 3. MULTI-DEPTH 3-TIER CATHEDRAL ROSE WINDOW RELIQUARY BOSS (`18 mm` TOTAL RELIEF DEPTH!)
    bez_oct = sg.revolve_profile_rz(
        [
            (66.0, -9.0), (98.0, -9.0), (98.0, 11.5), (91.0, 17.5),
            (84.0, 17.5), (84.0, 23.0), (76.0, 26.5), (68.0, 26.5),
            (66.0, 16.0), (66.0, -9.0),
        ],
        segs=8,
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, vc, 0.0])
    # Layer 1 (Deep recessed `h=-6..+7`): 12-petal radial stained-glass inner stone tracery ring!
    inner_rose: List[mf.Manifold] = []
    for k in range(12):
        ang = math.radians(k * 30.0)
        # 12 delicate recessed quatrefoil ring petals tucked 7mm behind outer rose!
        inner_rose.append(
            fp.build_pierced_quatrefoil_medallion(
                48.0 * math.cos(ang), vc + 48.0 * math.sin(ang), outer_r=11.5, z_outer=7.5, z_foils=5.5
            ).translate([0.0, 0.0, -2.0])
        )
    # Layer 2 (Mid-high `h=+3..+19`): Proud 8-petal cusped Gothic Rose Window!
    rose_fil = fp.build_cusped_8petal_rose_window(0.0, vc, outer_r=68.0, z_t1=19.5, z_t2=14.2, z_t3=9.5)
    # Layer 3 (Apex `h=+16..+34`): Crisp 3D faceted 8-point Cathedral Starburst Keystone!
    star_hub = cp.build_faceted_8pt_starburst(0.0, vc, z_floor=11.0, r_card=30.0, r_diag=20.0, r_in=9.0, peak_h=21.0, edge_h=5.0)
    # 8 corner gothic buttress bosses crowning each octagon vertex!
    oct_studs = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        oct_studs.append(
            sg.revolve_profile_rz([(0.0, 10.0), (6.5, 10.0), (5.5, 21.0), (0.0, 26.0)], segs=4)
            .translate([84.0 * math.cos(ang), vc + 84.0 * math.sin(ang), 0.0])
        )
    parts.append(surf.warp_flat(sg.batch_union([bez_oct, *inner_rose, rose_fil, star_hub, *oct_studs]), max_edge=4.0))

    # 4. Crisp Pyramid Rivets & Gothic Border Studs along outer stepped rim
    rim_poly = sg.resample_closed_polygon(mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-14.0, mf.JoinType.Miter).to_polygons()[0], max_step=6.0)
    idx_riv = np.linspace(0, len(rim_poly) - 1, 36, endpoint=False).astype(int)
    parts.append(sg.build_rivet_course_on_surface(surf, rim_poly[idx_riv], h_base=10.2, rivet_r=4.6, rivet_h=4.0, style="pyramid"))

    return sg.batch_union(parts)


def build_b2_norse_r04() -> mf.Manifold:
    """
    R04 Master Upgrade for C02 Norse Runic Viking Round:
      - BOLD SHIELD-SCALE `+15 mm` UNDERCUT 3D OVER-UNDER BORRE/URNES KNOTWORK BAND (`ribbon_hw=10.5`,
        `over_amp=4.6`, trough `-6.8 mm` deep -> dramatic sculptural shadows in bronze & clay!)
      - AUTHENTIC BEVELED VERTICAL OAK TIMBER PLANK SEAMS (`7` V-grooves carved cleanly into base disc!)
      - BLACKSMITH HAMMER-PEENED FORGED IRON UMBO (`56` organic peen facets across a fuller 16-seg
        forged Viking dome + scalloped 8-lobe riveted flange!)
      - 8 SEGMENTED LAP-JOINTED IRON RIM PLATES w/ bold high-contrast chiseled Elder Futhark runes
        & chunky helical twisted-rope borders!
    """
    outline = sg.outline_round(radius=250.0, segs=128)
    surf = sg.ShieldSurface(rx=250.0, rz=250.0, dome_x=40.0, dome_z=40.0, keel_depth=0.0)

    # Leaner 11.0 mm wooden-plank hull (`~1420g` instead of `1879g`!)
    hull = surf.build_curved_hull(outline, thickness_mm=11.0, front_bevel_xy=2.6, front_bevel_h=2.4, max_edge=9.5)

    # 1. AUTHENTIC BEVELED VERTICAL OAK TIMBER PLANK V-SEAMS (`7` vertical plank grooves across the face!)
    plank_cut = sg.build_wood_plank_grooves_cutter(
        surf, u_positions=[-168.0, -112.0, -56.0, 0.0, 56.0, 112.0, 168.0],
        v_min=-245.0, v_max=245.0, groove_w=3.4, groove_depth=3.0,
    )
    # Deep `6.5 mm` recessed dark middle knotwork trough (`R = 112..184 mm`) so Borre knotwork leaps out!
    cs_trough = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(184.0, 96))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(112.0, 72))])
    t_sheet = surf.build_smooth_dome_sheet(-200.0, 200.0, -200.0, 200.0, h_back=-6.2, h_front=14.0, nu=48, nv=48)
    trough_cut = t_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_trough, 22.0).translate([0.0, 0.0, -7.0]), max_edge=7.0)
    hull = sg.batch_diff(hull, [plank_cut, trough_cut])

    # 2. HEAVY SEGMENTED LAP-JOINTED IRON RIM PLATES + 8 CHAMFERED RIVETED CLAMPS!
    rim = surf.build_conformal_rim_band(outline, rim_width=20.0, out_flare=3.5, h_back=-12.2, h_front=10.5, stepped=True, max_edge=7.5)
    clamps = sg.build_rim_staple_clamps(
        surf, outline, n_clamps=8, clamp_w=26.0, clamp_in=46.0, h_front=13.5, h_back=-13.8, phase_deg=22.5
    )

    # 3. BOLD SHIELD-SCALE CHUNKY 3D OVER-UNDER BORRE/URNES KNOTWORK (`15+ mm` PEAK-TO-TROUGH DEPTH!)
    # Primary 3-strand wide double-grooved serpent braid (`h = -2.8 .. +9.8` over `-6.2` trough floor!)
    braid_main = sg.build_circular_darboux_braid_ring(
        surf, u0=0.0, v0=0.0, r_mid=148.0, band_amp=22.0, n_waves=10, n_strands=3,
        h_base=1.8, over_amp=4.6, ribbon_hw=10.2, ribbon_hh=4.2, profile="double_grooved",
    )
    # Interlacing counter-phase Borre ring-knot medallions seated around the braid crossings!
    knots_flat: List[mf.Manifold] = []
    for k in range(10):
        ang = math.radians(k * 36.0 + 18.0)
        cx, cy = 148.0 * math.cos(ang), 148.0 * math.sin(ang)
        # Bold forged ring-knot clasp collar woven cleanly into every wave apex!
        ring_k = sg.revolve_profile_rz([(11.0, -5.0), (18.5, -5.0), (19.5, 5.5), (15.0, 8.8), (11.0, 5.5)], segs=24).translate([cx, cy, 0.0])
        knots_flat.append(ring_k)
    braid_rings = surf.warp_flat(sg.batch_union(knots_flat), max_edge=4.0)

    # 4. 16 BOLD CHISELED ELDER FUTHARK RUNES cleanly spaced inside the 8 segmented rim-plate bays (`2` per bay!)
    hero_16_runes = [
        "FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "KENAZ", "GEBO", "WUNJO",
        "HAGALAZ", "ISA", "ALGIZ", "SOWILO", "TIWAZ", "BERKANO", "MANNAZ", "OTHALA",
    ]
    # Place 2 runes cleanly centered inside each of the 8 plate sectors (`±10 deg` around sector midpoint, zero clamp collision!)
    rune_parts: List[mf.Manifold] = []
    for s_i in range(8):
        mid_deg = s_i * 45.0
        for sub_i, d_off in enumerate((-10.5, +10.5)):
            r_name = hero_16_runes[s_i * 2 + sub_i]
            ang_d = 90.0 - (mid_deg + d_off)
            ar = math.radians(ang_d)
            rn = nk.make_elder_futhark_rune_flat(
                r_name, cx=0.0, cy=0.0, height=25.0, width=14.5,
                half_w=2.55, z_bot=-2.0, z_top=7.4,
            )
            rn = rn.rotate([0.0, 0.0, ang_d - 90.0]).translate([208.0 * math.cos(ar), 208.0 * math.sin(ar), 0.0])
            rune_parts.append(rn)
    runes_ring = surf.warp_flat(sg.batch_union(rune_parts), max_edge=4.0)

    # 5. CHUNKY TRIPLE HELICAL TWISTED VIKING ROPE MOLDINGS (`Ø9 mm`!) framing every concentric zone cleanly!
    ths = np.linspace(0.0, 2.0 * math.pi, 160, endpoint=False)
    rope_out = sg.build_twisted_rope_on_curve(surf, np.column_stack([229.0 * np.cos(ths), 229.0 * np.sin(ths)]), h_base=5.2, n_twists=46, strand_r=4.2, helix_r=2.8)
    rope_mid = sg.build_twisted_rope_on_curve(surf, np.column_stack([186.0 * np.cos(ths), 186.0 * np.sin(ths)]), h_base=5.2, n_twists=38, strand_r=4.2, helix_r=2.8)
    rope_in = sg.build_twisted_rope_on_curve(surf, np.column_stack([110.0 * np.cos(ths), 110.0 * np.sin(ths)]), h_base=5.0, n_twists=24, strand_r=4.0, helix_r=2.6)

    # 6. BLACKSMITH HAMMER-PEENED FORGED IRON UMBO + SCALLOPED RIVETED FLANGE!
    boss_dome = sg.revolve_profile_rz(
        [
            (0.0, -10.0), (84.0, -10.0), (84.0, 5.0), (79.0, 8.8),
            (64.0, 9.2), (62.0, 15.0), (58.0, 26.0), (49.0, 38.5),
            (35.0, 48.0), (16.0, 54.5), (0.0, 57.0),
        ],
        segs=48,  # Smooth forged iron dome ready for authentic blacksmith hammer-peen faceting!
    )
    # Carve 48 organic blacksmith peen-hammer dimples across the iron dome bowl!
    rng = np.random.default_rng(702)
    peen_cuts: List[mf.Manifold] = []
    r_p_sph = 28.0
    base_ps = mf.Manifold.sphere(r_p_sph, circular_segments=12)
    for ring_r, ring_h, n_d in ((48.0, 31.0, 18), (32.0, 44.0, 14), (16.0, 52.0, 8)):
        for k in range(n_d):
            ang = 2.0 * math.pi * (k + rng.uniform(-0.18, 0.18)) / n_d
            rr = ring_r * rng.uniform(0.92, 1.08)
            # Outward dome surface normal approx: radial + upward
            nx, ny, nz = math.cos(ang) * (rr / 62.0), math.sin(ang) * (rr / 62.0), 0.85
            nl = math.hypot(nx, ny, nz)
            nx, ny, nz = nx / nl, ny / nl, nz / nl
            depth = rng.uniform(1.1, 1.8)
            cx = rr * math.cos(ang) + (r_p_sph - depth) * nx
            cy = rr * math.sin(ang) + (r_p_sph - depth) * ny
            cz = ring_h + (r_p_sph - depth) * nz
            peen_cuts.append(base_ps.translate([cx, cy, cz]))
    boss_dome = sg.batch_diff(boss_dome, peen_cuts)

    # Scalloped 8-lobe iron collar flange + 8 chunky dome rivets + 4 cardinal anchor straps!
    flange_pts = sg.outline_scalloped_buckler(radius=88.0, lobes=8, lobe_amp=8.0, cusp_power=0.8, segs=128)
    flange_m = mf.Manifold.extrude(mf.CrossSection([flange_pts]), 14.0).translate([0.0, 0.0, -5.5])
    riv_parts: List[mf.Manifold] = [boss_dome, flange_m]
    for k in range(8):
        ang = math.radians(k * 45.0)
        riv = sg.revolve_profile_rz([(0.0, 0.0), (5.8, 0.0), (5.2, 9.2), (3.2, 12.8), (0.0, 13.8)], segs=16)
        riv_parts.append(riv.translate([74.5 * math.cos(ang), 74.5 * math.sin(ang), 0.0]))
        if k % 2 == 0:
            st = mf.Manifold.cube([34.0, 16.0, 8.4], center=True).translate([94.0, 0.0, 3.8]).rotate([0.0, 0.0, k * 45.0])
            riv_parts.extend([st, riv.translate([98.0 * math.cos(ang), 98.0 * math.sin(ang), 0.0])])
    boss = surf.warp_flat(sg.batch_union(riv_parts), max_edge=4.5)

    return sg.batch_union([hull, rim, clamps, braid_main, braid_rings, runes_ring, rope_out, rope_mid, rope_in, boss])


def build_b3_clockwork_r04() -> mf.Manifold:
    """
    R04 Master Upgrade for C03 Aether Clockwork Astrolabe Buckler:
      - 100% CIRCULAR-CORRECTED SWISS HOROLOGY WHEELS (`scale([CYL_X_FIX, 1, 1])`!)
      - TRUE DEEP 13 mm MULTI-TIER PIERCED GEAR CHAMBER: 8 through-pierced shadow sector windows
        inside the deep recessed backplate (`h = -13.0`), stratifying gears cleanly across 3 distinct
        Z-planes (`Plane 1: -12..-6`, `Plane 2: -4..+2`, `Plane 3: +7..+13`) with strict radial clearance!
      - SKELETONIZED OPEN-WORKED PLANETARY CENTER HUB (kills solid dome!): deep dark open central
        void, visible hairspring, elevated open curved 5-S-spoke balance wheel, crossed bolted
        tourbillon cock bridges & faceted jewel chaton axle!
      - CRISP ENGRAVED 72-DIVISION BEZEL GRADUATION + heavy counterbored bolted cardinal trunnions!
    """
    outline = sg.outline_scalloped_buckler(radius=216.0, lobes=8, lobe_amp=14.0, cusp_power=0.85, segs=192)
    surf = sg.ShieldSurface(rx=218.0, rz=218.0, dome_x=42.0, dome_z=42.0, keel_depth=0.0)

    # Thick sculptural bezel rim (`16.5 mm`), carved down `12.5 mm` deep in center for dramatic gear cavern!
    hull = surf.build_curved_hull(outline, thickness_mm=16.5, front_bevel_xy=2.5, front_bevel_h=2.4, max_edge=9.0)
    basin_cut = surf.carve_smooth_recess_bay(sg.outline_round(166.0, 96), depth_mm=12.2, bevel_out=3.5, bevel_h=3.5)
    # Recessed vernier degree track (`R = 175..190`, `3.0 mm` deep)
    cs_v = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(190.0, 112))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(175.0, 112))])
    v_sheet = surf.build_smooth_dome_sheet(-200.0, 200.0, -200.0, 200.0, h_back=-3.0, h_front=14.0, nu=44, nv=44)
    vernier_cut = v_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_v, 18.0).translate([0.0, 0.0, -4.5]), max_edge=7.0)

    # Carve 8 true THROUGH-PIERCED shadow sector windows inside the recessed chamber floor (`R = 76..148`)
    # (leaving sturdy radial back-webs so the shield stays 100% rigid while light passes cleanly behind gears!)
    win_cuts: List[mf.Manifold] = []
    for k in range(8):
        a0 = math.radians(k * 45.0 + 10.0)
        a1 = math.radians(k * 45.0 + 35.0)
        ths_w = np.linspace(a0, a1, 10)
        poly_w = [(78.0 * math.cos(t), 78.0 * math.sin(t)) for t in ths_w] + [(146.0 * math.cos(t), 146.0 * math.sin(t)) for t in ths_w[::-1]]
        win_cuts.append(surf.make_conformal_cutter(poly_w, h_bot=-26.0, h_top=4.0, bevel_out=1.2, bevel_h=1.5, max_edge=8.0))
    hull = sg.batch_diff(hull, [basin_cut, vernier_cut, *win_cuts])

    rim = surf.build_conformal_rim_band(outline, rim_width=24.0, out_flare=2.5, h_back=-17.0, h_front=10.0, stepped=True, max_edge=7.0)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. Precision 72-Division Vernier Degree Dial + Inner Stepped Astrolabe Bezel (`R = 166`)!
    ths = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([168.0 * np.cos(ths), 168.0 * np.sin(ths)]), 6.5, 6.4, 5.8, profile="cnc_chamfer", closed_loop=True))
    ticks: List[mf.Manifold] = []
    for k in range(72):
        ang = k * 5.0
        if k % 6 == 0:
            ln, wt, ht = 14.0, 3.2, 6.2
        elif k % 3 == 0:
            ln, wt, ht = 10.5, 2.2, 4.8
        else:
            ln, wt, ht = 7.5, 1.45, 3.6
        ticks.append(mf.Manifold.cube([ln, wt, ht], center=True).translate([182.0, 0.0, -0.4]).rotate([0.0, 0.0, ang]))
    parts.append(surf.warp_flat(sg.batch_union(ticks), max_edge=0.0))

    # 2. Heavy Bolted Industrial Cardinal Trunnion Clamps + 8 Counterbored Lobe Brackets!
    lobe_bolts: List[Tuple[float, float]] = []
    trunnions: List[mf.Manifold] = []
    for k in range(8):
        ang_deg = k * 45.0
        ar = math.radians(ang_deg)
        lobe_bolts.append((198.0 * math.cos(ar), 198.0 * math.sin(ar)))
        lug = mf.Manifold.cube([26.0, 22.0, 15.5], center=True).translate([196.0, 0.0, 4.5]).rotate([0.0, 0.0, ang_deg])
        trunnions.append(lug)
        if k % 2 == 0:
            tr_box = mf.Manifold.cube([38.0, 42.0, 19.5], center=True).translate([204.0, 0.0, 4.5]).rotate([0.0, 0.0, ang_deg])
            kn = sg.revolve_profile_rz(
                [(0.0, 0.0), (11.5, 0.0), (13.2, 7.0), (9.5, 11.0), (16.0, 16.0), (16.0, 22.5), (11.5, 26.5), (0.0, 28.5)],
                segs=16,
            ).rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, ang_deg]).translate([216.0 * math.cos(ar), 216.0 * math.sin(ar), -1.0])
            trunnions.extend([tr_box, kn])
            for s_off in (-14.0, 14.0):
                lobe_bolts.append((200.0 * math.cos(ar) - s_off * math.sin(ar), 200.0 * math.sin(ar) + s_off * math.cos(ar)))
    parts.append(surf.warp_flat(sg.batch_union(trunnions), max_edge=5.0))
    parts.append(sg.build_rivet_course_on_surface(surf, lobe_bolts, h_base=12.8, rivet_r=4.8, rivet_h=4.0, style="hex_bolt"))

    # 3. STRICTLY STRATIFIED 3-PLANE INVOLUTE GEAR TRAIN (ZERO BEZEL CRASHING, 100% CIRCULAR!)
    gears_flat: List[mf.Manifold] = []
    # Plane 1 (Deepest `h = -14.0..-6.0`): Giant 36T coaxial sun gear (`R=68.4`) + 4 large 20T planetary gears (`R=38`, `R_c=106.4`, clear of `R=164`!)
    gears_flat.append(
        sp.make_involute_spur_gear_flat(
            0.0, 0.0, module=3.8, n_teeth=36, z_bot=-14.5, z_top=-5.8,
            n_spokes=6, rim_width=7.5, hub_r=18.0, hub_z_extra=2.5, x_comp=1.0,
        )
    )
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        cx, cy = 106.4 * math.cos(ar), 106.4 * math.sin(ar)
        gears_flat.append(
            sp.make_involute_spur_gear_flat(
                cx, cy, module=3.8, n_teeth=20, z_bot=-14.5, z_top=-5.8,
                n_spokes=5, rim_width=6.2, hub_r=11.0, hub_z_extra=3.2, phase_rad=0.16, x_comp=1.0,
            )
        )
        # Tall brass bearing column rising cleanly from backplate up to the Plane 3 bridge (`h = -15..+9`)!
        gears_flat.append(mf.Manifold.cylinder(24.0, 6.8, 5.8, circular_segments=20).translate([cx, cy, -15.0]))

        # Cardinal mainspring barrels (`R=34`, centered at `R=116`, strictly inside `R=152 < 164`!)
        ac = math.radians(k * 90.0)
        mx, my = 114.0 * math.cos(ac), 114.0 * math.sin(ac)
        barrel = ch.make_archimedean_mainspring_barrel_flat(
            0.0, 0.0, r_barrel_out=32.0, n_teeth=28, n_turns=2.35, z_bot=-14.5, z_top=-4.5, phase_rad=k * 0.4
        ).scale([CYL_X_FIX, 1.0, 1.0]).translate([mx, my, 0.0])
        gears_flat.append(barrel)
        gears_flat.append(mf.Manifold.cylinder(24.0, 6.5, 5.5, circular_segments=20).translate([mx, my, -15.0]))

    # Plane 2 (Mid-air `h = -4.2..+2.2`, `6mm` shadow gap above Plane 1!): 4 Crisp 100%-Circular Swiss Curved-S-Spoke Idler Wheels (`R=32`, centered at `R=116` on diagonals) + 4 inner pinions (`R=82`)!
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        cx, cy = 106.4 * math.cos(ar), 106.4 * math.sin(ar)
        # Coaxial stepped curved-spoke Swiss wheel mounted directly onto the diagonal planetary axle!
        sw = ch.make_swiss_curved_spoke_gear_flat(
            0.0, 0.0, module=2.45, n_teeth=24, z_bot=-3.6, z_top=2.2,
            n_spokes=5, spoke_curve_rad=0.65, rim_width=4.8, hub_r=8.0, hub_z_extra=2.5,
            chamfer=0.8, corbel_lower_teeth=0.0,
        ).scale([CYL_X_FIX, 1.0, 1.0]).translate([cx, cy, 0.0])
        gears_flat.append(sw)
        # Meshing cardinal upper pinion mounted on mainspring axle (`R=114`)!
        ac = math.radians(k * 90.0)
        px, py = 114.0 * math.cos(ac), 114.0 * math.sin(ac)
        pin = sp.make_involute_spur_gear_flat(
            px, py, module=2.6, n_teeth=16, z_bot=-3.2, z_top=2.6,
            n_spokes=4, rim_width=4.2, hub_r=6.8, hub_z_extra=2.2, phase_rad=0.22, x_comp=1.0,
        )
        gears_flat.append(pin)

    parts.append(surf.warp_flat(sg.batch_union(gears_flat), max_edge=4.5))

    # 4. Plane 3: Elevated Stepped Cruciform Retaining Bridge + Bolted Vernier Ring (`h = +7.5..+13.5`) Floating High OVER Gears!
    parts.append(surf.sweep_curve_on_surface(np.column_stack([110.0 * np.cos(ths), 110.0 * np.sin(ths)]), 8.5, 7.2, 4.2, profile="cnc_chamfer", closed_loop=True))
    bridge_bolts: List[Tuple[float, float]] = []
    for k in range(4):
        ar = math.radians(k * 90.0)
        rs = np.linspace(54.0, 168.0, 20)
        ts_b = np.linspace(0.0, 1.0, 20)
        h_arc = 7.8 + 4.0 * np.sin(math.pi * ts_b)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs * math.cos(ar), rs * math.sin(ar)]), h_arc, 10.5, 4.4, profile="cnc_chamfer"))
        bridge_bolts.extend([(110.0 * math.cos(ar), 110.0 * math.sin(ar)), (158.0 * math.cos(ar), 158.0 * math.sin(ar))])
        ad = math.radians(k * 90.0 + 45.0)
        rs_d = np.linspace(54.0, 166.0, 18)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs_d * math.cos(ad), rs_d * math.sin(ad)]), 7.8, 5.8, 3.6, profile="cnc_chamfer"))
        bridge_bolts.append((106.4 * math.cos(ad), 106.4 * math.sin(ad)))
    parts.append(sg.build_rivet_course_on_surface(surf, bridge_bolts, h_base=12.4, rivet_r=4.8, rivet_h=3.8, style="hex_bolt"))

    # 5. SKELETONIZED OPEN-WORKED PLANETARY CENTER HUB (`h = -12..+48`, ZERO SOLID DOME!)
    hub_bezel = sg.revolve_profile_rz(
        [
            (48.0, -14.0), (70.0, -14.0), (70.0, 9.5), (64.0, 16.0),
            (56.0, 16.0), (54.0, 24.0), (48.0, 24.0), (48.0, -14.0),
        ],
        segs=64,
    )
    # Visible dark-shadowed coiled hairspring deep inside the open central well (`h = -10..+6`)!
    hairspring = ch.make_archimedean_mainspring_barrel_flat(
        0.0, 0.0, r_barrel_out=40.0, n_teeth=32, n_turns=2.8, z_bot=-11.0, z_top=6.5
    ).scale([CYL_X_FIX, 1.0, 1.0])
    # Open 100%-circular 5-S-spoke balance wheel suspended in mid-air (`h = +16..+26`, clear daylight underneath!)
    bal_wheel = ch.make_swiss_curved_spoke_gear_flat(
        0.0, 0.0, module=2.4, n_teeth=36, z_bot=16.0, z_top=26.0,
        n_spokes=5, spoke_curve_rad=0.72, rim_width=6.0, hub_r=11.0, hub_z_extra=4.0,
        chamfer=0.9, corbel_lower_teeth=0.0,
    ).scale([CYL_X_FIX, 1.0, 1.0])
    # Crossed twin arched Swiss Tourbillon Cock Bridges (`0°` & `90°`, `h = +28..+42`) w/ counterbored bolts!
    def _arch_cock(rot_deg: float) -> mf.Manifold:
        t_pts = sg.sample_bezier_3d([-58.0, 0.0, 15.0], [-42.0, 0.0, 38.0], [42.0, 0.0, 38.0], [58.0, 0.0, 15.0], 28)
        t_rings = []
        sec_c = sg._sweep_section_2d("cnc_chamfer")
        for i in range(len(t_pts)):
            tv = t_pts[min(i + 1, 27)] - t_pts[max(i - 1, 0)]
            tv /= max(float(np.linalg.norm(tv)), 1e-9)
            bv = np.array([0.0, 1.0, 0.0])
            nv = np.cross(tv, bv)
            nv /= max(float(np.linalg.norm(nv)), 1e-9)
            w_t = 6.2 + 5.5 * math.exp(-((i - 13.5) / 4.8) ** 2)
            t_rings.append(t_pts[i][None, :] + (sec_c[:, 0:1] * w_t) * bv[None, :] + (sec_c[:, 1:2] * 4.4) * nv[None, :])
        return sg.loft_rings_manifold(t_rings, cap_ends=True, name="cock_bridge").rotate([0.0, 0.0, rot_deg])

    axle = sg.revolve_profile_rz([(0.0, -12.0), (8.8, -12.0), (8.8, 38.0), (12.0, 40.5), (8.0, 46.5), (0.0, 49.0)], segs=24)
    parts.append(surf.warp_flat(sg.batch_union([hub_bezel, hairspring, bal_wheel, _arch_cock(0.0), _arch_cock(90.0), axle]), max_edge=4.0))

    return sg.batch_union(parts)


def build_b4_abyssal_r04() -> mf.Manifold:
    """
    R04 Master Upgrade for C04 Abyssal Bone & Coral Carapace:
      - TWO-STAGE PRE/POST-TAUBIN ORGANIC FORGE (`open=0 nm=0`, mass cut `2137g -> ~1300g`!):
        * Stage 1: Thin hollowed carapace (`8.8 mm`) + TRUE THROUGH-PIERCED ORGANIC CORAL FENESTRATIONS
          + wide-pore volumetric SDF trabecular bone-coral web (`n_cells=58, wall_half_w=3.2`) +
          irregular organic bone rim -> smoothed together via `taubin_fair_manifold()` so every rib-to-web
          junction melts organically like ZBrush fossilized skeleton!
        * Stage 2 (Razor-Crisp Post-Taubin Hero Anatomy): Layered segmented chitin shoulder plates &
          overlapping armored horns (kills uniform glued spikes!), dorsal vertebral bone ribs w/ sharp
          osteoderm crests, carved suture-grooved Ammonite spiral boss, & rich asymmetric volcanic barnacle clusters!
    """
    outline = sg.outline_abyssal_carapace(half_w=202.0, top_h=270.0, bot_h=305.0, n_seg=36)
    surf = sg.ShieldSurface(rx=218.0, rz=320.0, dome_x=52.0, dome_z=30.0, keel_depth=12.0, keel_softness=26.0, v_center=-10.0)
    u0, v0 = -4.0, 14.0

    # Leaner 9.0 mm hull (`~1300g` instead of `2137g`!) + deep recessed cavity + 10 organic porous through-fenestrations!
    hull = surf.build_curved_hull(outline, thickness_mm=9.0, front_bevel_xy=3.0, front_bevel_h=2.8, max_edge=10.0)
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-26.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=4.6, bevel_out=5.0, bevel_h=3.6)

    # Carve 10 organic teardrop/oval THROUGH-WINDOWS in the deepest valleys between primary ribs so light
    # passes directly through our volumetric trabecular coral webbing!
    pore_cuts: List[mf.Manifold] = []
    pore_specs = [
        (98.0, 132.0, 32.0, 22.0, 28.0), (122.0, 32.0, 36.0, 22.0, -8.0),
        (106.0, -68.0, 34.0, 22.0, -32.0), (68.0, -155.0, 28.0, 18.0, -52.0),
        (-92.0, 138.0, 32.0, 22.0, -28.0), (-116.0, 32.0, 34.0, 22.0, 10.0),
        (-104.0, -72.0, 34.0, 22.0, 34.0), (-64.0, -162.0, 28.0, 18.0, 52.0),
        (26.0, 185.0, 26.0, 18.0, 78.0), (-26.0, -218.0, 24.0, 16.0, 85.0),
    ]
    ths_o = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    for px, py, rx_p, ry_p, rot_d in pore_specs:
        ar = math.radians(rot_d)
        ca, sa = math.cos(ar), math.sin(ar)
        pts_p = [(px + rx_p * math.cos(t) * ca - ry_p * math.sin(t) * sa, py + rx_p * math.cos(t) * sa + ry_p * math.sin(t) * ca) for t in ths_o]
        pore_cuts.append(surf.make_conformal_cutter(pts_p, h_bot=-18.0, h_top=6.0, bevel_out=3.0, bevel_h=3.0, max_edge=7.0))
    hull = sg.batch_diff(hull, pore_cuts)

    # Wide-pore organic volumetric SDF trabecular coral webbing (`n_cells=58, wall_half_w=3.4` -> 60% porous sponge cavities!)
    coral_web = sg.build_volumetric_coral_web_on_surface(
        surf, outline, inset_mm=20.0, h_bot=-7.2, h_top=4.0, n_cells=58, wall_half_w=3.4, seed=408
    )

    # Organic irregular undulating bone carapace rim
    poly_rim = sg.resample_closed_polygon(outline, max_step=9.0)
    ts_p = np.linspace(0.0, 1.0, len(poly_rim), endpoint=False)
    hw_rim = 14.5 + 5.2 * np.sin(ts_p * 14.0 * 2.0 * math.pi) + 2.8 * np.cos(ts_p * 7.0 * 2.0 * math.pi)
    hh_rim = 11.0 + 3.4 * np.sin(ts_p * 14.0 * 2.0 * math.pi + 0.5)
    rim_org = surf.sweep_curve_on_surface(poly_rim, h_vals=2.0, half_w=hw_rim, half_h=hh_rim, profile="bone_rib", closed_loop=True)

    # STAGE 1 TAUBIN FAIRING: fuse hull + coral web + organic rim into one silky biological carapace host!
    organic_host = sg.taubin_fair_manifold(sg.batch_union([hull, coral_web, rim_org]), steps=6, lam=0.42, mu=-0.44)

    # STAGE 2 (POST-TAUBIN RAZOR-CRISP HERO ANATOMY):
    hero_parts: List[mf.Manifold] = [organic_host]

    # 1. Segmented Overlapping Chitin Tusks & Armored Carapace Horn Plates (kills smooth glued spikes!)
    horn_specs = [
        ([18.0, 248.0], [72.0, 292.0], [116.0, 338.0], [90.0, 392.0], 21.0, 2.6, 8.0, 7),
        ([-34.0, 250.0], [-92.0, 286.0], [-140.0, 318.0], [-152.0, 356.0], 17.5, 2.4, 7.0, 6),
        ([-18.0, -280.0], [-54.0, -334.0], [-92.0, -366.0], [-116.0, -342.0], 19.0, 2.6, 7.5, 6),
        ([24.0, -246.0], [66.0, -284.0], [90.0, -312.0], [80.0, -338.0], 12.5, 2.2, 5.0, 4),
        ([174.0, 165.0], [216.0, 196.0], [244.0, 226.0], [238.0, 258.0], 14.0, 2.2, 5.0, 4),
        ([190.0, 72.0], [234.0, 94.0], [262.0, 120.0], [258.0, 148.0], 13.5, 2.2, 4.8, 4),
        ([188.0, -24.0], [230.0, -14.0], [256.0, 8.0], [254.0, 32.0], 13.0, 2.2, 4.5, 4),
        ([162.0, -118.0], [204.0, -118.0], [230.0, -104.0], [232.0, -82.0], 12.0, 2.2, 4.2, 4),
        ([108.0, -194.0], [146.0, -204.0], [172.0, -200.0], [184.0, -182.0], 11.5, 2.2, 4.0, 3),
        ([-160.0, 175.0], [-204.0, 208.0], [-234.0, 236.0], [-228.0, 266.0], 13.5, 2.2, 5.0, 4),
        ([-168.0, 74.0], [-214.0, 94.0], [-242.0, 116.0], [-238.0, 140.0], 13.0, 2.2, 4.8, 4),
        ([-184.0, -28.0], [-226.0, -24.0], [-252.0, -10.0], [-248.0, 12.0], 13.0, 2.2, 4.5, 4),
        ([-162.0, -126.0], [-202.0, -138.0], [-228.0, -134.0], [-232.0, -114.0], 12.0, 2.2, 4.2, 4),
        ([-110.0, -206.0], [-146.0, -226.0], [-174.0, -232.0], [-182.0, -214.0], 11.5, 2.2, 4.0, 3),
    ]
    for p0, p1, p2, p3, hw0, hw1, h_c, n_rings in horn_specs:
        uv_h = sg.sample_bezier_2d(p0, p1, p2, p3, 32)
        ts = np.linspace(0.0, 1.0, 32)
        # Sawtooth overlapping chitin armor step plates (sharp shoulder ridges stepping down toward tip!)
        saw = (ts * n_rings) % 1.0
        step_mod = 1.0 + 0.24 * (1.0 - saw) * (1.0 - 0.65 * ts)
        hw = (hw0 * ((1.0 - ts) ** 1.12) + hw1 * ts) * step_mod
        hh = ((hw0 * 0.88) * ((1.0 - ts) ** 1.12) + hw1 * ts) * step_mod
        hs = h_c * (1.0 - 0.48 * ts) + 5.5 * np.sin(math.pi * ts)
        hero_parts.append(surf.sweep_curve_on_surface(uv_h, hs, half_w=hw, half_h=hh, profile="gothic_keel"))

    # 2. Razor-Keeled Articulated Dragon-Ribcage + Vertebral Dorsal Spine + Asymmetric Barnacle Clusters!
    sp_uv = sg.sample_bezier_2d([6.0, 256.0], [16.0, 120.0], [-18.0, -90.0], [-20.0, -290.0], 56)
    ts_s = np.linspace(0.0, 1.0, 56)
    sp_hw = 11.0 + 5.2 * (np.sin(ts_s * 12.0 * math.pi) ** 2)
    sp_hh = 10.5 + 5.8 * (np.sin(ts_s * 12.0 * math.pi) ** 2)
    hero_parts.append(surf.sweep_curve_on_surface(sp_uv, 6.5, half_w=sp_hw, half_h=sp_hh, profile="gothic_keel"))

    rib_targets = [
        (174.0, 165.0), (190.0, 72.0), (188.0, -24.0), (162.0, -118.0), (108.0, -194.0), (36.0, -244.0),
        (-160.0, 175.0), (-168.0, 74.0), (-184.0, -28.0), (-162.0, -126.0), (-110.0, -206.0), (-46.0, 242.0),
    ]
    barnacle_sites: List[Tuple[float, float, float]] = []
    for r_i, (tx, ty) in enumerate(rib_targets):
        ang = math.atan2(ty - v0, tx - u0)
        r_len = math.hypot(tx - u0, ty - v0)
        p_a = [u0 + 38.0 * math.cos(ang), v0 + 38.0 * math.sin(ang)]
        p_b = [u0 + 0.40 * r_len * math.cos(ang + 0.20), v0 + 0.40 * r_len * math.sin(ang + 0.20)]
        p_c = [u0 + 0.74 * r_len * math.cos(ang + 0.08), v0 + 0.74 * r_len * math.sin(ang + 0.08)]
        uv_r = sg.sample_bezier_2d(p_a, p_b, p_c, [tx, ty], 34)
        ts_r = np.linspace(0.0, 1.0, 34)
        root_flare = 1.0 + 0.52 * np.exp(-((ts_r) / 0.16) ** 2)
        knobs = 3.2 * (np.sin(ts_r * 6.0 * math.pi) ** 2)
        h_rib = 4.5 + 10.5 * np.sin(math.pi * ts_r) + knobs * 0.8
        hw_rib = (8.8 * (1.0 - 0.36 * ts_r) * root_flare) + knobs * 0.65
        hero_parts.append(surf.sweep_curve_on_surface(uv_r, h_rib, half_w=hw_rib, half_h=hw_rib * 0.92, profile="gothic_keel"))
        # Rich asymmetric volcano-barnacle clusters encrusting rim junctions & inner collar!
        barnacle_sites.append((tx * 0.91, ty * 0.91, 11.0 + (r_i % 3) * 2.5))
        barnacle_sites.append((tx * 0.84 + 14.0 * math.sin(ang), ty * 0.84 - 14.0 * math.cos(ang), 7.5))
        barnacle_sites.append((tx * 0.94 - 13.0 * math.sin(ang), ty * 0.94 + 13.0 * math.cos(ang), 6.2))
        if r_i % 2 == 0:
            barnacle_sites.append((u0 + 76.0 * math.cos(ang + 0.18), v0 + 76.0 * math.sin(ang + 0.18), 8.2))
    hero_parts.append(sg.build_barnacle_cluster_on_surface(surf, barnacle_sites, h_base=3.5))

    # 3. Sculpted Suture-Ribbed Logarithmic Ammonite Spiral Boss (`2.45` turns + 30 sharp chamber septa!)
    hero_parts.append(
        sg.build_ammonite_spiral_boss(
            surf, u0=u0, v0=v0, turns=2.45, r_start=5.0, r_end=74.0, h_peak=54.0, n_septa=30
        )
    )
    return sg.batch_union(hero_parts)


# ==============================================================================
# ROUND 05: HERO CENTERPIECE SCULPTURE, MULTI-TIER PARALLAX & HARMONY OVERHAUL
# (Kills every R04 macro defect: proud 3-tier Rose, flat beveled Norse strapwork +
#  spun iron umbo, open-heart Tourbillon + sleek saddle clamps, spiral-swept Leviathan carapace!)
# ==============================================================================
def build_b1_cathedral_r05() -> mf.Manifold:
    """
    R05 Hero Overhaul for C01 Cathedral Reliquary Kite:
      - PROUD 3-TIER HERO ROSE WINDOW brought forward cleanly in Z (`h = +6..+26` inside a
        refined stepped double-beveled octagonal cornice `h = +20`, ZERO dark moat burying!).
      - TRUE CATHEDRAL CROWN & STEPPED BUTTRESS PIERS (kills cheap shoulder pin-thorns!):
        proper stepped octagonal Gothic buttress shafts with plinths, capitals & crocketed spires
        flanking a taller 3-lancet cathedral gable + bold forged armor spear finial at bottom tip!
      - CLEAN LAYERED LANCET BAYS with pointed trefoil arch heads, stepped mullion capitals/plinths
        docking smoothly into the octagon & rim, and carved vertical fluted stone-ashlar relief!
    """
    outline = sg.outline_gothic_kite(half_w=212.0, top_h=245.0, bot_h=345.0, crown_peak=42.0, shoulder_z=155.0)
    surf = sg.ShieldSurface(rx=225.0, rz=345.0, dome_x=50.0, dome_z=24.0, keel_depth=15.0, keel_softness=16.0, v_center=-20.0)
    vc = 36.0

    hull = surf.build_curved_hull(outline, thickness_mm=10.5, front_bevel_xy=2.6, front_bevel_h=2.4, max_edge=10.0)
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-28.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=5.6, bevel_out=3.0, bevel_h=2.8)
    # Recessed rose shadow backing (`h = -4.2`, not overly deep so inner rose lights up cleanly!)
    hull = hull - surf.carve_smooth_recess_bay(
        [(70.0 * math.cos(t), vc + 70.0 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64, endpoint=False)],
        depth_mm=5.0, bevel_out=2.0, bevel_h=2.0,
    )

    rim = surf.build_conformal_rim_band(outline, rim_width=28.0, out_flare=3.5, h_back=-11.5, h_front=10.0, stepped=True, max_edge=7.5)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. TRUE ARCHITECTURAL CATHEDRAL CROWN & STEPPED OCTAGONAL BUTTRESS SHAFTS (ZERO PIN-THORNS!)
    def _cathedral_buttress_pinnacle(shaft_h: float, spire_h: float, rad: float, crock_n: int = 3) -> mf.Manifold:
        # Proper stepped Gothic buttress shaft + molded capital + crocketed octagonal pinnacle spire!
        rz = [
            (0.0, 0.0), (rad * 1.25, 0.0), (rad * 1.25, shaft_h * 0.22),
            (rad * 1.02, shaft_h * 0.26), (rad * 1.02, shaft_h * 0.78),
            (rad * 1.28, shaft_h * 0.86), (rad * 1.28, shaft_h),
            (rad * 0.96, shaft_h + spire_h * 0.06),
            (rad * 0.72, shaft_h + spire_h * 0.34),
            (rad * 0.42, shaft_h + spire_h * 0.68),
            (rad * 0.16, shaft_h + spire_h * 0.90),
            (0.0, shaft_h + spire_h),
        ]
        sp_m = sg.revolve_profile_rz(rz, segs=8, scale_x=1.0, scale_y=0.72).rotate([-90.0, 0.0, 0.0])
        crocks = [sp_m]
        for k in range(crock_n):
            frac = 0.22 + k * 0.22
            yy = shaft_h + frac * spire_h
            rr = rad * (0.86 - 0.60 * frac)
            bud = sg.revolve_profile_rz([(0.0, 0.0), (rr * 0.44, 3.5), (0.0, 10.5)], segs=6)
            crocks.append(bud.rotate([0.0, 90.0, 0.0]).translate([rr * 0.64, yy, 0.0]))
            crocks.append(bud.rotate([0.0, -90.0, 0.0]).translate([-rr * 0.64, yy, 0.0]))
        return sg.batch_union(crocks)

    # Tall 3-Lancet Central Cathedral Gable + Stepped Flanking Buttress Wings (clean, solid architectural masonry!)
    gable_main = mf.Manifold.extrude(mf.CrossSection([[(-68.0, 224.0), (68.0, 224.0), (62.0, 294.0), (0.0, 356.0), (-62.0, 294.0)]]), 19.0).translate([0.0, 0.0, -9.5])
    gable_side_r = mf.Manifold.extrude(mf.CrossSection([[(56.0, 198.0), (154.0, 180.0), (144.0, 236.0), (102.0, 274.0), (56.0, 246.0)]]), 17.5).translate([0.0, 0.0, -9.0])
    gable_all = sg.batch_union([gable_main, gable_side_r, sg.mirror_x(gable_side_r)])
    # Carve 3 slender Gothic lancets inside the main gable + 1 each in side gables = true 5-lancet cathedral facade!
    lancet_cuts = []
    for xc, yb, yt, hw in (
        (0.0, 244.0, 326.0, 13.0), (-30.0, 244.0, 294.0, 9.5), (30.0, 244.0, 294.0, 9.5),
        (102.0, 206.0, 254.0, 12.0), (-102.0, 206.0, 254.0, 12.0),
    ):
        ym = yb + 0.58 * (yt - yb)
        lc = mf.Manifold.extrude(
            mf.CrossSection([[(xc - hw, yb), (xc + hw, yb), (xc + hw, ym), (xc + hw * 0.55, yt - 9.0), (xc, yt), (xc - hw * 0.55, yt - 9.0), (xc - hw, ym)]]),
            30.0,
        ).translate([0.0, 0.0, -15.0])
        lancet_cuts.append(lc)
    gable_all = sg.batch_diff(gable_all, lancet_cuts)

    # Crisp gable roof-rake moldings + stepped stone-cornice stringcourse!
    for pts_r in (
        sg.sample_bezier_2d([64.0, 246.0], [44.0, 300.0], [20.0, 334.0], [0.0, 358.0], 18),
        sg.sample_bezier_2d([58.0, 246.0], [78.0, 264.0], [92.0, 272.0], [102.0, 278.0], 14),
        sg.sample_bezier_2d([102.0, 278.0], [122.0, 262.0], [136.0, 246.0], [150.0, 230.0], 14),
    ):
        parts.append(surf.sweep_curve_on_surface(pts_r, 8.2, half_w=7.0, half_h=6.8, profile="gothic_keel"))
        pts_l = pts_r.copy(); pts_l[:, 0] *= -1.0
        parts.append(surf.sweep_curve_on_surface(pts_l, 8.2, half_w=7.0, half_h=6.8, profile="gothic_keel"))

    # Proper stepped cathedral buttress shafts + pinnacles (replaces tiny shoulder pins!)
    main_spire = _cathedral_buttress_pinnacle(22.0, 62.0, 18.0, crock_n=3).translate([0.0, 326.0, 0.5])
    pier_in_r = _cathedral_buttress_pinnacle(52.0, 56.0, 14.0, crock_n=3).translate([62.0, 212.0, 0.5])
    pier_out_r = _cathedral_buttress_pinnacle(46.0, 44.0, 13.0, crock_n=2).translate([148.0, 184.0, 0.5])
    # Sculpted armored shoulder corner gusset (NOT a needle thorn!) + forged gothic lance-point bottom finial!
    sh_gus_r = sg.revolve_profile_rz([(0.0, -8.0), (18.0, -8.0), (20.0, 6.0), (14.0, 13.0), (0.0, 15.0)], segs=6).translate([202.0, 158.0, 0.0])
    bot_fin = _cathedral_buttress_pinnacle(16.0, 48.0, 16.5, crock_n=2).rotate([0.0, 0.0, 180.0]).translate([0.0, -328.0, 0.0])
    parts.append(surf.warp_flat(sg.batch_union([
        gable_all, main_spire, pier_in_r, sg.mirror_x(pier_in_r),
        pier_out_r, sg.mirror_x(pier_out_r), sh_gus_r, sg.mirror_x(sh_gus_r), bot_fin,
    ]), max_edge=5.0))

    # 2. CLEAN ARCHITECTURAL RIBS, STEPPED PLINTH JOINERY & FLUTED VERTICAL LANCET BAYS!
    parts.append(surf.sweep_curve_on_surface(np.column_stack([np.zeros(24), np.linspace(vc + 90.0, 240.0, 24)]), 4.2, 11.0, 9.5, profile="gothic_keel"))
    parts.append(surf.sweep_curve_on_surface(np.column_stack([np.zeros(32), np.linspace(-330.0, vc - 90.0, 32)]), 4.2, 11.0, 9.5, profile="gothic_keel"))
    for sx in (-1.0, 1.0):
        parts.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(sx * 92.0, sx * 190.0, 16), np.full(16, vc)]), 4.2, 8.6, 8.2, profile="gothic_keel"))

    def _kite_lower_v(u_abs: float) -> float:
        t = min(1.0, u_abs / 184.0)
        return -314.0 + 340.0 * (t ** 1.38)

    nave_flat: List[mf.Manifold] = []
    # Vertical cathedral mullions with proper stepped corbel capitals at top AND plinth boots at bottom!
    for ux in (-142.0, -94.0, -46.0, 46.0, 94.0, 142.0):
        v_bot = _kite_lower_v(abs(ux))
        v_top = (vc - math.sqrt(max(95.0 * 95.0 - ux * ux, 100.0))) if abs(ux) < 90.0 else (vc - 2.0)
        if v_top > v_bot + 26.0:
            uv_m = np.column_stack([np.full(22, ux), np.linspace(v_bot, v_top, 22)])
            parts.append(surf.sweep_curve_on_surface(uv_m, 2.8, half_w=6.2, half_h=8.0, profile="gothic_keel"))
            # Stepped top capital + bottom plinth boot (kills abrupt bar joins!)
            for vz_end in (v_top, v_bot + 6.0):
                nave_flat.append(sg.revolve_profile_rz([(0.0, -5.0), (10.5, -5.0), (11.5, 4.5), (8.5, 9.5), (0.0, 10.5)], segs=6).translate([ux, vz_end, 0.0]))

    # Strictly bounded pointed Gothic lancet arches + subtle dressed-stone vertical bay flutes + quatrefoils!
    bay_pairs = [(5.0, 44.0), (48.0, 92.0), (96.0, 140.0)]
    for sx in (-1.0, 1.0):
        for x0, x1 in bay_pairs:
            xl, xr = (sx * x0, sx * x1) if sx > 0 else (sx * x1, sx * x0)
            xm = 0.5 * (xl + xr)
            bw = 0.5 * (xr - xl)
            v_b = _kite_lower_v(max(abs(xl), abs(xr))) + 12.0
            v_t = (vc - math.sqrt(max(97.0 * 97.0 - xm * xm, 100.0)) - 6.0) if abs(xm) < 90.0 else (vc - 10.0)
            if v_t > v_b + 55.0:
                y_spr = v_t - bw * 1.48
                # Bold pointed gothic arch head framing the bay
                nave_flat.append(
                    fp.build_pointed_openwork_arch(
                        x_left=xl + 2.5, x_right=xr - 2.5, y_spring=y_spr, y_apex=v_t,
                        p1_xy=(xl + 3.5, y_spr + bw * 0.58), p2_xy=(xl + bw * 0.45, v_t - bw * 0.34),
                        half_w=3.8, height_z=7.4, z_bot=-6.5,
                    )
                )
                # Central slim sub-mullion spine splitting each lancet bay into twin dressed-stone gothic flutes!
                sub_h = max(y_spr - v_b - 18.0, 20.0)
                nave_flat.append(mf.Manifold.cube([3.2, sub_h, 5.4], center=True).translate([xm, v_b + 0.5 * sub_h + 6.0, -1.8]))
                if bw > 15.0:
                    nave_flat.append(
                        fp.build_pierced_quatrefoil_medallion(xm, y_spr - bw * 0.22, outer_r=bw * 0.64, z_outer=6.8, z_foils=4.8).translate([0.0, 0.0, -1.5])
                    )

        # Upper flanking Gothic triforium arcades cleanly bounded outside the rose bezel
        for x0, x1, v_top_u in ((94.0, 146.0, 186.0), (146.0, 184.0, 156.0)):
            xl, xr = (sx * x0, sx * x1) if sx > 0 else (sx * x1, sx * x0)
            xm = 0.5 * (xl + xr)
            bw = 0.5 * (xr - xl)
            uv_u = np.column_stack([np.full(16, sx * x0), np.linspace(vc, v_top_u + 14.0, 16)])
            parts.append(surf.sweep_curve_on_surface(uv_u, 2.8, half_w=5.8, half_h=7.4, profile="gothic_keel"))
            y_spu = v_top_u - bw * 1.4
            nave_flat.append(
                fp.build_pointed_openwork_arch(
                    x_left=xl + 2.5, x_right=xr - 2.5, y_spring=y_spu, y_apex=v_top_u,
                    p1_xy=(xl + 3.5, y_spu + bw * 0.55), p2_xy=(xl + bw * 0.45, v_top_u - bw * 0.35),
                    half_w=3.6, height_z=7.2, z_bot=-6.5,
                )
            )
            nave_flat.append(
                fp.build_pierced_quatrefoil_medallion(xm, vc + 52.0, outer_r=min(bw * 0.66, 16.5), z_outer=6.8, z_foils=4.8).translate([0.0, 0.0, -1.5])
            )
    nave_flat.append(fp.build_openwork_fleur_de_lis_v2(0.0, 178.0, span_h=82.0, span_w=64.0, z_t1=8.2, z_t2=5.8))
    parts.append(surf.warp_flat(sg.batch_union(nave_flat), max_edge=4.5))

    # 3. PROUD 3-TIER HERO CATHEDRAL ROSE WINDOW (BROUGHT FORWARD IN Z SO LIGHT CATCHES EVERY PETAL!)
    # Double-beveled stepped octagonal cornice (`h = +19.5` max — NEVER overshadowing the proud `+24 mm` rose!)
    bez_oct = sg.revolve_profile_rz(
        [
            (69.0, -8.0), (102.0, -8.0), (102.0, 10.5), (95.0, 16.0),
            (88.0, 16.0), (88.0, 20.5), (80.0, 23.0), (72.0, 21.5),
            (69.0, 14.0), (69.0, -8.0),
        ],
        segs=8,
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, vc, 0.0])
    # Tier 1 (`h = +6..+15`): 12-petal carved outer ring of trefoil quatrefoils sitting proud inside the bezel!
    t1_petals: List[mf.Manifold] = []
    for k in range(12):
        ang = math.radians(k * 30.0)
        t1_petals.append(
            fp.build_pierced_quatrefoil_medallion(
                52.0 * math.cos(ang), vc + 52.0 * math.sin(ang), outer_r=13.5, z_outer=15.0, z_foils=11.5
            )
        )
    # Tier 2 (`h = +10..+23.5`): Proud sculpted 8-petal cusped Gothic Cathedral Rose Window (`outer_r = 71`)!
    rose_fil = fp.build_cusped_8petal_rose_window(0.0, vc, outer_r=71.0, z_t1=23.5, z_t2=18.2, z_t3=13.5)
    # Inner chamfered stone halo ring highlighting the central rosette (`R = 36 mm`, `h = 22.5`)
    inner_halo = sg.revolve_profile_rz([(31.0, 10.0), (39.0, 10.0), (39.0, 21.0), (35.0, 24.5), (31.0, 21.0)], segs=48).translate([0.0, vc, 0.0])
    # Tier 3 (`h = +16..+36`): Proud 3D faceted 8-point Cathedral Starburst Keystone Boss!
    star_hub = cp.build_faceted_8pt_starburst(0.0, vc, z_floor=15.0, r_card=33.0, r_diag=22.0, r_in=9.5, peak_h=22.0, edge_h=6.5)
    oct_studs = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        oct_studs.append(
            sg.revolve_profile_rz([(0.0, 10.0), (7.5, 10.0), (6.5, 22.0), (0.0, 27.5)], segs=4)
            .translate([87.0 * math.cos(ang), vc + 87.0 * math.sin(ang), 0.0])
        )
    parts.append(surf.warp_flat(sg.batch_union([bez_oct, *t1_petals, rose_fil, inner_halo, star_hub, *oct_studs]), max_edge=4.0))

    rim_poly = sg.resample_closed_polygon(mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-14.0, mf.JoinType.Miter).to_polygons()[0], max_step=6.0)
    idx_riv = np.linspace(0, len(rim_poly) - 1, 36, endpoint=False).astype(int)
    parts.append(sg.build_rivet_course_on_surface(surf, rim_poly[idx_riv], h_base=9.8, rivet_r=4.6, rivet_h=3.8, style="pyramid"))

    return sg.batch_union(parts)


def build_b2_norse_r05() -> mf.Manifold:
    """
    R05 Hero Overhaul for C02 Norse Runic Viking Round:
      - KILLS BLOATED SAUSAGE TUBES! Crisp flat-topped, 45-deg beveled Norse/Borre strapwork
        (`profile="flat_bevel_strap"`, `R = 114..166 mm` = 45..66% radius) with generous open
        breathing room showcasing the vertical beveled oak timber planks underneath!
      - KILLS DISCO-BALL UMBO! Classic spun-and-4-fluted forged steel Viking domed umbo (`segs=64`,
        clean silky forged curves + 4 subtle forged cross-ridges, ZERO golf-ball dimples!) seated on
        a wide unobstructed beveled collar pinned by 8 bold dome iron rivets!
      - DOUBLE-WIDTH OUTER RUNE BAND (`R = 176..228 mm` = 70..91% radius!) with 20 tall, crisp
        flat-faced Elder Futhark runes (`28 mm` tall) + slender refined twisted-wire fillets +
        8 heavy beveled segmented iron rim clamp plates!
    """
    outline = sg.outline_round(radius=250.0, segs=128)
    surf = sg.ShieldSurface(rx=250.0, rz=250.0, dome_x=40.0, dome_z=40.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=11.0, front_bevel_xy=2.6, front_bevel_h=2.4, max_edge=9.5)

    # 1. AUTHENTIC VERTICAL BEVELED OAK TIMBER PLANK V-SEAMS (`7` wide planks visible across the field!)
    plank_cut = sg.build_wood_plank_grooves_cutter(
        surf, u_positions=[-174.0, -116.0, -58.0, 0.0, 58.0, 116.0, 174.0],
        v_min=-246.0, v_max=246.0, groove_w=3.6, groove_depth=3.2,
    )
    # Recessed dark knotwork channel strictly constrained to `R = 112..168 mm` (`45-67%` radius -> leaves clean timber rest zone inside!)
    cs_trough = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(168.0, 96))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(112.0, 72))])
    t_sheet = surf.build_smooth_dome_sheet(-185.0, 185.0, -185.0, 185.0, h_back=-4.2, h_front=14.0, nu=48, nv=48)
    trough_cut = t_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_trough, 20.0).translate([0.0, 0.0, -5.0]), max_edge=7.0)
    hull = sg.batch_diff(hull, [plank_cut, trough_cut])

    # 2. HEAVY SEGMENTED IRON RIM + 8 BEVELED FORGE-RIVETED RIM CLAMP PLATES!
    rim = surf.build_conformal_rim_band(outline, rim_width=20.0, out_flare=3.5, h_back=-12.0, h_front=9.5, stepped=True, max_edge=7.5)
    clamps = sg.build_rim_staple_clamps(
        surf, outline, n_clamps=8, clamp_w=24.0, clamp_in=32.0, h_front=12.5, h_back=-13.5, phase_deg=22.5
    )

    # 3. CRISP FLAT-TOPPED BEVELED NORSE STRAPWORK WEAVE (`R = 116..164 mm`, ZERO SAUSAGE BLOAT!)
    # True flat-beveled trapezoidal Jelling/Borre ribbons (`ribbon_hw=6.8`, `ribbon_hh=2.3`, `over_amp=2.4`)
    # leaving generous dark open apertures showing the recessed timber planks between crossings!
    braid_main = sg.build_circular_darboux_braid_ring(
        surf, u0=0.0, v0=0.0, r_mid=140.0, band_amp=18.5, n_waves=10, n_strands=3,
        h_base=0.6, over_amp=2.6, ribbon_hw=6.8, ribbon_hh=2.3, profile="flat_bevel_strap",
    )

    # 4. DOUBLE-WIDTH BOLD ELDER FUTHARK RUNE BAND (`R = 176..226 mm` = 70..90% radius, UNCROWDED!)
    # Place 16 crisp, tall (`30 mm`), bold flat-topped Elder Futhark runes (`2` per sector between the 8 clamps!)
    hero_16_runes = [
        "FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "KENAZ", "GEBO", "WUNJO",
        "HAGALAZ", "ISA", "ALGIZ", "SOWILO", "TIWAZ", "BERKANO", "MANNAZ", "OTHALA",
    ]
    rune_parts: List[mf.Manifold] = []
    for s_i in range(8):
        mid_deg = s_i * 45.0
        for sub_i, d_off in enumerate((-10.5, +10.5)):
            r_name = hero_16_runes[s_i * 2 + sub_i]
            ang_d = 90.0 - (mid_deg + d_off)
            ar = math.radians(ang_d)
            rn = nk.make_elder_futhark_rune_flat(
                r_name, cx=0.0, cy=0.0, height=31.0, width=17.5,
                half_w=2.75, z_bot=-1.8, z_top=6.4,
            )
            rn = rn.rotate([0.0, 0.0, ang_d - 90.0]).translate([200.0 * math.cos(ar), 200.0 * math.sin(ar), 0.0])
            rune_parts.append(rn)
    runes_ring = surf.warp_flat(sg.batch_union(rune_parts), max_edge=4.0)

    # 5. SLENDER REFINED HELICAL WIRE BORDER RINGS (`strand_r=2.5` -> crisp jewelry scale, ZERO crowding!)
    ths = np.linspace(0.0, 2.0 * math.pi, 160, endpoint=False)
    rope_out = sg.build_twisted_rope_on_curve(surf, np.column_stack([226.0 * np.cos(ths), 226.0 * np.sin(ths)]), h_base=3.4, n_twists=62, strand_r=2.6, helix_r=1.6)
    rope_mid = sg.build_twisted_rope_on_curve(surf, np.column_stack([171.0 * np.cos(ths), 171.0 * np.sin(ths)]), h_base=3.4, n_twists=48, strand_r=2.6, helix_r=1.6)
    rope_in = sg.build_twisted_rope_on_curve(surf, np.column_stack([110.0 * np.cos(ths), 110.0 * np.sin(ths)]), h_base=3.2, n_twists=32, strand_r=2.5, helix_r=1.5)

    # 6. CLASSIC FORGED SPUN/4-FLUTED VIKING STEEL UMBO + WIDE UNOBSTRUCTED RIVETED FLANGE!
    # Clean spun hemispherical-conical forged dome (`segs=64` — kills disco-ball dimples!)
    boss_dome = sg.revolve_profile_rz(
        [
            (0.0, -10.0), (88.0, -10.0), (88.0, 4.0), (83.0, 7.6),
            (64.0, 8.2), (61.0, 12.0), (59.0, 21.0), (52.0, 34.0),
            (38.0, 45.5), (18.0, 53.5), (6.0, 57.0), (0.0, 58.5),
        ],
        segs=64,
    )
    # 4 subtle crisp hand-forged cardinal crown ribs rising cleanly along the umbo dome (`gothic_keel`)
    boss_parts: List[mf.Manifold] = [boss_dome]
    for k in range(4):
        ang = math.radians(k * 90.0)
        ts = np.linspace(0.0, 1.0, 20)
        rs = 60.0 * (1.0 - 0.90 * ts)
        hs = 10.0 + 48.0 * np.sin(0.5 * math.pi * ts) ** 0.85 + 2.4 * np.sin(math.pi * ts)
        pts_rib = np.column_stack([rs * np.cos(ang), rs * np.sin(ang), hs])
        rings = []
        sec = sg._sweep_section_2d("gothic_keel")
        for i in range(len(pts_rib)):
            tv = pts_rib[min(i + 1, 19)] - pts_rib[max(i - 1, 0)]
            tv /= max(float(np.linalg.norm(tv)), 1e-9)
            bv = np.array([-math.sin(ang), math.cos(ang), 0.0])
            nv = np.cross(tv, bv)
            nv /= max(float(np.linalg.norm(nv)), 1e-9)
            w_r = 4.2 * (1.0 - 0.55 * ts[i])
            h_r = 2.8 * (1.0 - 0.45 * ts[i])
            rings.append(pts_rib[i][None, :] + (sec[:, 0:1] * w_r) * bv[None, :] + (sec[:, 1:2] * h_r) * nv[None, :])
        boss_parts.append(sg.loft_rings_manifold(rings, cap_ends=True, name=f"umbo_seam_{k}"))

    # Wide unobstructed beveled flange with 8 crisp domed iron rivets (leaving clean `R = 88..108` timber rest zone!)
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        riv = sg.revolve_profile_rz([(0.0, 0.0), (5.6, 0.0), (5.0, 8.6), (3.2, 12.2), (0.0, 13.2)], segs=16)
        boss_parts.append(riv.translate([75.5 * math.cos(ang), 75.5 * math.sin(ang), 0.0]))
    boss = surf.warp_flat(sg.batch_union(boss_parts), max_edge=4.5)

    return sg.batch_union([hull, rim, clamps, braid_main, runes_ring, rope_out, rope_mid, rope_in, boss])


def build_b3_clockwork_r05() -> mf.Manifold:
    """
    R05 Hero Overhaul for C03 Aether Clockwork Astrolabe Buckler:
      - HERO CHRONOMETER / TOURBILLON CENTERPIECE (`R = 0..76 mm`, WIDE OPEN, ZERO CLUNKY '+' BAR!):
        recessed precision escapement gear ring -> PROUD elevated bright 5-S-spoke curved balance
        wheel (`R = 58 mm`) front-and-center -> visible central hairspring -> slender pierced
        tapered watchmaker cock bridge w/ jewel bearing caps & stepped dial pinnacle!
      - SLEEK CHAMFERED INSTRUMENT SADDLE CLAMPS (kills 4 pipe-fitting plumbing stubs!) hugging
        the scalloped 8-lobe astrolabe rim cleanly with countersunk hex bolts & stepped gussets!
      - RAZOR-CRISP DIAL ENGRAVING (72-div vernier ticks + concentric stepped bezel grooves +
        flush perimeter rivets) & clean 3-plane staggered gear parallax!
    """
    outline = sg.outline_scalloped_buckler(radius=216.0, lobes=8, lobe_amp=14.0, cusp_power=0.85, segs=192)
    surf = sg.ShieldSurface(rx=218.0, rz=218.0, dome_x=42.0, dome_z=42.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=16.5, front_bevel_xy=2.5, front_bevel_h=2.4, max_edge=9.0)
    basin_cut = surf.carve_smooth_recess_bay(sg.outline_round(166.0, 96), depth_mm=12.4, bevel_out=3.5, bevel_h=3.5)
    # Double concentric engraved dial bezel grooves (`R = 174..188` & `R = 194..199`)!
    cs_v1 = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(189.0, 112))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(174.0, 112))])
    v_sheet = surf.build_smooth_dome_sheet(-205.0, 205.0, -205.0, 205.0, h_back=-3.2, h_front=14.0, nu=44, nv=44)
    vernier_cut = v_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_v1, 18.0).translate([0.0, 0.0, -4.5]), max_edge=7.0)

    # 8 Clean pierced shadow sector windows inside the deep recessed gear basin (`R = 80..148`)
    win_cuts: List[mf.Manifold] = []
    for k in range(8):
        a0 = math.radians(k * 45.0 + 9.0)
        a1 = math.radians(k * 45.0 + 36.0)
        ths_w = np.linspace(a0, a1, 10)
        poly_w = [(80.0 * math.cos(t), 80.0 * math.sin(t)) for t in ths_w] + [(148.0 * math.cos(t), 148.0 * math.sin(t)) for t in ths_w[::-1]]
        win_cuts.append(surf.make_conformal_cutter(poly_w, h_bot=-26.0, h_top=4.0, bevel_out=1.2, bevel_h=1.5, max_edge=8.0))
    hull = sg.batch_diff(hull, [basin_cut, vernier_cut, *win_cuts])

    rim = surf.build_conformal_rim_band(outline, rim_width=24.0, out_flare=2.5, h_back=-17.0, h_front=10.5, stepped=True, max_edge=7.0)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. Crisp Stepped Inner Astrolabe Bezel + 72-Division Precision Vernier Dial Ticks!
    ths = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([168.0 * np.cos(ths), 168.0 * np.sin(ths)]), 6.8, 6.2, 5.8, profile="cnc_chamfer", closed_loop=True))
    ticks: List[mf.Manifold] = []
    for k in range(72):
        ang = k * 5.0
        if k % 6 == 0:
            ln, wt, ht = 15.0, 3.4, 6.8
        elif k % 3 == 0:
            ln, wt, ht = 11.0, 2.4, 5.2
        else:
            ln, wt, ht = 7.8, 1.5, 3.8
        ticks.append(mf.Manifold.cube([ln, wt, ht], center=True).translate([181.5, 0.0, 0.4]).rotate([0.0, 0.0, ang]))
    parts.append(surf.warp_flat(sg.batch_union(ticks), max_edge=0.0))

    # 2. SLEEK CHAMFERED INSTRUMENT SADDLE CLAMPS (KILLS 4 PIPE-STUB PLUMBING LUGS!)
    saddle_bolts: List[Tuple[float, float]] = []
    saddles: List[mf.Manifold] = []
    for k in range(8):
        ang_deg = k * 45.0
        ar = math.radians(ang_deg)
        is_card = (k % 2 == 0)
        # Sleek beveled trapezoid saddle hugging the scalloped rim smoothly (ZERO protruding pipe stubs!)
        w_out = 26.0 if is_card else 17.0
        w_in = 18.0 if is_card else 12.0
        r_out = 221.0 if is_card else 214.0
        r_in = 172.0 if is_card else 188.0
        h_s = 13.5 if is_card else 11.2
        s_poly = [(r_in, -w_in), (r_out, -w_out * 0.72), (r_out + 4.0, -w_out * 0.35), (r_out + 4.0, w_out * 0.35), (r_out, w_out * 0.72), (r_in, w_in)]
        cs_s = mf.CrossSection([sg.ensure_ccw_2d(s_poly)])
        s_main = mf.Manifold.extrude(cs_s, h_s + 14.0).translate([0.0, 0.0, -14.0])
        cs_top = cs_s.offset(-2.8, mf.JoinType.Miter)
        if not cs_top.is_empty():
            s_main = s_main + mf.Manifold.extrude(cs_top, 3.2).translate([0.0, 0.0, h_s - 0.8])
        saddles.append(s_main.rotate([0.0, 0.0, ang_deg]))
        if is_card:
            for s_off in (-11.0, 11.0):
                saddle_bolts.append((198.0 * math.cos(ar) - s_off * math.sin(ar), 198.0 * math.sin(ar) + s_off * math.cos(ar)))
            saddle_bolts.append((182.0 * math.cos(ar), 182.0 * math.sin(ar)))
        else:
            saddle_bolts.append((200.0 * math.cos(ar), 200.0 * math.sin(ar)))
    parts.append(surf.warp_flat(sg.batch_union(saddles), max_edge=5.0))
    parts.append(sg.build_rivet_course_on_surface(surf, saddle_bolts, h_base=13.0, rivet_r=4.2, rivet_h=3.6, style="hex_bolt"))

    # 3. 3-PLANE STAGGERED INVOLUTE GEAR TRAIN (PLANES 1 & 2, 100% CIRCULAR!)
    gears_flat: List[mf.Manifold] = []
    # Plane 1 (`h = -14.5..-6.2`): Giant central 36T sun wheel + 4 outer 20T planetary wheels + 4 coiled mainsprings!
    gears_flat.append(
        sp.make_involute_spur_gear_flat(0.0, 0.0, module=3.8, n_teeth=36, z_bot=-14.5, z_top=-6.2, n_spokes=6, rim_width=7.5, hub_r=18.0, x_comp=1.0)
    )
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        cx, cy = 106.4 * math.cos(ar), 106.4 * math.sin(ar)
        gears_flat.append(
            sp.make_involute_spur_gear_flat(cx, cy, module=3.8, n_teeth=20, z_bot=-14.5, z_top=-6.2, n_spokes=5, rim_width=6.2, hub_r=11.0, phase_rad=0.16, x_comp=1.0)
        )
        gears_flat.append(mf.Manifold.cylinder(24.0, 6.8, 5.8, circular_segments=20).translate([cx, cy, -15.0]))
        ac = math.radians(k * 90.0)
        mx, my = 114.0 * math.cos(ac), 114.0 * math.sin(ac)
        barrel = ch.make_archimedean_mainspring_barrel_flat(0.0, 0.0, r_barrel_out=32.0, n_teeth=28, n_turns=2.35, z_bot=-14.5, z_top=-5.0, phase_rad=k * 0.4).scale([CYL_X_FIX, 1.0, 1.0]).translate([mx, my, 0.0])
        gears_flat.append(barrel)
        gears_flat.append(mf.Manifold.cylinder(24.0, 6.5, 5.5, circular_segments=20).translate([mx, my, -15.0]))
    # Plane 2 (`h = -3.8..+2.8`): 4 Swiss curved-S-spoke wheels + 4 upper pinions cleanly elevated above Plane 1!
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        cx, cy = 106.4 * math.cos(ar), 106.4 * math.sin(ar)
        sw = ch.make_swiss_curved_spoke_gear_flat(0.0, 0.0, module=2.45, n_teeth=24, z_bot=-3.8, z_top=2.8, n_spokes=5, spoke_curve_rad=0.68, rim_width=4.8, hub_r=8.0, hub_z_extra=2.5, chamfer=0.8, corbel_lower_teeth=0.0).scale([CYL_X_FIX, 1.0, 1.0]).translate([cx, cy, 0.0])
        gears_flat.append(sw)
        ac = math.radians(k * 90.0)
        px, py = 114.0 * math.cos(ac), 114.0 * math.sin(ac)
        gears_flat.append(sp.make_involute_spur_gear_flat(px, py, module=2.6, n_teeth=16, z_bot=-3.2, z_top=3.2, n_spokes=4, rim_width=4.2, hub_r=6.8, hub_z_extra=2.2, phase_rad=0.22, x_comp=1.0))
    parts.append(surf.warp_flat(sg.batch_union(gears_flat), max_edge=4.5))

    # 4. Plane 3: Slender Tapered Outer Retaining Bridges (STOPPING AT THE CENTRAL HUB BEZEL `R = 76`, NEVER COVERING THE TOURBILLON!)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([112.0 * np.cos(ths), 112.0 * np.sin(ths)]), 8.5, 6.4, 4.0, profile="cnc_chamfer", closed_loop=True))
    bridge_bolts: List[Tuple[float, float]] = []
    for k in range(4):
        ar = math.radians(k * 90.0)
        rs = np.linspace(74.0, 168.0, 18)
        ts_b = np.linspace(0.0, 1.0, 18)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs * math.cos(ar), rs * math.sin(ar)]), 8.0 + 3.5 * np.sin(math.pi * ts_b), 8.2, 4.2, profile="cnc_chamfer"))
        bridge_bolts.extend([(112.0 * math.cos(ar), 112.0 * math.sin(ar)), (158.0 * math.cos(ar), 158.0 * math.sin(ar))])
        ad = math.radians(k * 90.0 + 45.0)
        rs_d = np.linspace(74.0, 166.0, 16)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs_d * math.cos(ad), rs_d * math.sin(ad)]), 7.8, 5.0, 3.4, profile="cnc_chamfer"))
        bridge_bolts.append((106.4 * math.cos(ad), 106.4 * math.sin(ad)))
    parts.append(sg.build_rivet_course_on_surface(surf, bridge_bolts, h_base=12.2, rivet_r=4.6, rivet_h=3.6, style="hex_bolt"))

    # 5. WIDE-OPEN HERO CHRONOMETER / TOURBILLON CENTERPIECE (`R = 0..78 mm`, GLEAMING FRONT & CENTER!)
    hub_bezel = sg.revolve_profile_rz(
        [
            (60.0, -14.0), (80.0, -14.0), (80.0, 10.0), (74.0, 17.5),
            (66.0, 17.5), (64.0, 23.5), (58.0, 23.5), (58.0, -14.0),
        ],
        segs=72,
    )
    # 12 crisp radial chapter-ring hour markers lining the upper chronometer bezel!
    chap_marks = [hub_bezel]
    for k in range(12):
        ang = k * 30.0
        chap_marks.append(mf.Manifold.cube([9.0, 2.8 if (k % 3 == 0) else 1.8, 4.5], center=True).translate([68.5, 0.0, 19.5]).rotate([0.0, 0.0, ang]))
    # Layer A (Deep `h = -10..+8`): Coaxial recessed golden escapement ring gear + visible coiled hairspring!
    hairspring = ch.make_archimedean_mainspring_barrel_flat(0.0, 0.0, r_barrel_out=52.0, n_teeth=36, n_turns=3.0, z_bot=-10.0, z_top=8.5).scale([CYL_X_FIX, 1.0, 1.0])
    # Layer B (Proud Hero `h = +16..+28` — COMPLETELY UNOBSTRUCTED!): Large gleaming 5-S-spoke curved Swiss Tourbillon Balance Wheel (`R = 56 mm`!)
    bal_wheel = ch.make_swiss_curved_spoke_gear_flat(
        0.0, 0.0, module=2.95, n_teeth=36, z_bot=16.5, z_top=27.5,
        n_spokes=5, spoke_curve_rad=0.75, rim_width=6.8, hub_r=14.0, hub_z_extra=4.5,
        chamfer=1.0, corbel_lower_teeth=0.0,
    ).scale([CYL_X_FIX, 1.0, 1.0])
    # Layer C (Slender elegant single-axis Swiss Tourbillon Cock Bridge curving gracefully across `X` — NEVER hiding the spokes!)
    t_pts = sg.sample_bezier_3d([-68.0, 0.0, 18.0], [-48.0, 0.0, 38.0], [48.0, 0.0, 38.0], [68.0, 0.0, 18.0], 28)
    t_rings = []
    sec_c = sg._sweep_section_2d("cnc_chamfer")
    for i in range(len(t_pts)):
        tv = t_pts[min(i + 1, 27)] - t_pts[max(i - 1, 0)]
        tv /= max(float(np.linalg.norm(tv)), 1e-9)
        bv = np.array([0.0, 1.0, 0.0])
        nv = np.cross(tv, bv)
        nv /= max(float(np.linalg.norm(nv)), 1e-9)
        # Elegant wasp-waisted watchmaker bridge: narrow arms (`3.6 mm`), flared central jewel chaton boss (`11 mm`)!
        w_t = 3.6 + 8.0 * math.exp(-((i - 13.5) / 3.4) ** 2)
        t_rings.append(t_pts[i][None, :] + (sec_c[:, 0:1] * w_t) * bv[None, :] + (sec_c[:, 1:2] * 3.8) * nv[None, :])
    t_bridge = sg.loft_rings_manifold(t_rings, cap_ends=True, name="slender_tourbillon_bridge")
    # Stepped multi-ring faceted jewel chaton axle cap crowning the tourbillon!
    axle = sg.revolve_profile_rz([(0.0, -12.0), (10.0, -12.0), (10.0, 36.0), (14.5, 38.0), (11.5, 43.0), (6.5, 47.0), (0.0, 49.0)], segs=24)
    # 2 precision bridge foot screws at `X = ±64`
    for sx in (-64.0, 64.0):
        chap_marks.append(sg.revolve_profile_rz([(0.0, 10.0), (5.5, 10.0), (5.5, 24.0), (4.0, 26.5), (0.0, 26.5)], segs=6).translate([sx, 0.0, 0.0]))
    parts.append(surf.warp_flat(sg.batch_union([*chap_marks, hairspring, bal_wheel, t_bridge, axle]), max_edge=4.0))

    return sg.batch_union(parts)


def build_b4_abyssal_r05() -> mf.Manifold:
    """
    R05 Hero Overhaul for C04 Abyssal Bone & Coral Carapace:
      - KILLS THE "BICYCLE WHEEL / SEA-URCHIN" SPIKES COMPLETELY!
      - THICK CONTINUOUS ARMORED CHITIN CARAPACE RIM + OVERLAPPING SEGMENTED SHOULDER PLATES
        retaining ONLY C04's dramatic asymmetric silhouette hooks (swept upper-right horn crest,
        opposing upper-left brow tusk, curved lower tail-fang + 2 integrated shoulder spurs)!
      - DOMINANT RIBBED NAUTILUS / AMMONITE HERO CORE (`r_end = 94 mm` = 34% shield width!!,
        `34` razor-crisp transverse chamber septa ridges!) with 8 MEATY ASYMMETRICAL CHITIN
        TENDRIL-RIBS SWEEPING TANGENTIALLY OUT OF THE SPIRAL WHORL (zero radial wheel-spokes!)!
      - TRUE MULTI-SCALE ORGANIC TRABECULAR ALVEOLI CORAL WEBBING (irregular bone-marrow
        cavities Taubin-faired seamlessly into the thick carapace + clustered volcanic barnacles!)
    """
    outline = sg.outline_abyssal_carapace(half_w=204.0, top_h=274.0, bot_h=308.0, n_seg=40)
    surf = sg.ShieldSurface(rx=220.0, rz=324.0, dome_x=54.0, dome_z=32.0, keel_depth=12.0, keel_softness=28.0, v_center=-10.0)
    u0, v0 = -8.0, -8.0  # Lower-center dominant Ammonite focal anchor driving asymmetric upward flow!

    # Thick continuous armored carapace base (`10.0 mm`) carved cleanly inside the broad rim (`inset = 36 mm`)
    hull = surf.build_curved_hull(outline, thickness_mm=10.0, front_bevel_xy=3.4, front_bevel_h=3.0, max_edge=10.0)
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-36.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=5.4, bevel_out=6.0, bevel_h=4.0)

    # Irregular asymmetric multi-scale organic alveoli through-cavities (NO symmetric radial pie wedges!)
    pore_cuts: List[mf.Manifold] = []
    pore_specs = [
        (82.0, 158.0, 28.0, 18.0, 38.0), (126.0, 74.0, 34.0, 19.0, 14.0),
        (114.0, -48.0, 30.0, 17.0, -24.0), (54.0, -162.0, 24.0, 14.0, -54.0),
        (-96.0, 152.0, 26.0, 17.0, -32.0), (-124.0, 42.0, 32.0, 18.0, 22.0),
        (-92.0, -118.0, 28.0, 16.0, 42.0), (-12.0, 192.0, 22.0, 15.0, 82.0),
    ]
    ths_o = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    for px, py, rx_p, ry_p, rot_d in pore_specs:
        ar = math.radians(rot_d)
        ca, sa = math.cos(ar), math.sin(ar)
        pts_p = [(px + rx_p * math.cos(t) * ca - ry_p * math.sin(t) * sa, py + rx_p * math.cos(t) * sa + ry_p * math.sin(t) * ca) for t in ths_o]
        pore_cuts.append(surf.make_conformal_cutter(pts_p, h_bot=-18.0, h_top=6.0, bevel_out=3.5, bevel_h=3.2, max_edge=7.0))
    hull = sg.batch_diff(hull, pore_cuts)

    # Multi-scale trabecular marrow/coral webbing (`n_cells=64`, variable organic struts)
    coral_web = sg.build_volumetric_coral_web_on_surface(
        surf, outline, inset_mm=28.0, h_bot=-7.8, h_top=4.5, n_cells=64, wall_half_w=3.6, seed=509
    )

    # THICK CONTINUOUS ARMORED BONE-CHITIN CARAPACE RIM (`hw ~ 19-25 mm`, sculpted ridges, ZERO urchin sticks!)
    poly_rim = sg.resample_closed_polygon(outline, max_step=9.0)
    ts_p = np.linspace(0.0, 1.0, len(poly_rim), endpoint=False)
    hw_rim = 19.5 + 5.5 * np.sin(ts_p * 8.0 * 2.0 * math.pi) + 2.8 * np.cos(ts_p * 5.0 * 2.0 * math.pi)
    hh_rim = 12.5 + 3.2 * np.sin(ts_p * 8.0 * 2.0 * math.pi + 0.6)
    rim_org = surf.sweep_curve_on_surface(poly_rim, h_vals=2.8, half_w=hw_rim, half_h=hh_rim, profile="bone_rib", closed_loop=True)

    # STAGE 1 TAUBIN FAIRING: fuse hull + porous trabecular alveoli + thick bone rim into a seamless fossilized shell!
    organic_host = sg.taubin_fair_manifold(sg.batch_union([hull, coral_web, rim_org]), steps=7, lam=0.44, mu=-0.46)

    # STAGE 2 (POST-TAUBIN RAZOR-CRISP HERO LEVIATHAN ANATOMY):
    hero_parts: List[mf.Manifold] = [organic_host]

    # 1. ONLY C04'S ICONIC ASYMMETRIC SILHOUETTE HORNS + OVERLAPPING CHITIN SHOULDER PLATES (ZERO RADIAL WHEEL SPIKES!)
    hero_horns = [
        # Soaring main upper-right curved dorsal bone horn crest!
        ([12.0, 246.0], [72.0, 294.0], [124.0, 344.0], [92.0, 396.0], 25.0, 3.0, 10.0, 8),
        # Opposing curved upper-left brow tusk
        ([-40.0, 246.0], [-102.0, 282.0], [-148.0, 316.0], [-156.0, 356.0], 20.0, 2.8, 8.5, 6),
        # Menacing hooked lower tail-fang keel!
        ([-18.0, -280.0], [-58.0, -334.0], [-98.0, -366.0], [-122.0, -338.0], 22.0, 3.0, 9.0, 7),
        # Subtle integrated right-shoulder & left-hip curved carapace flanges (blended tightly along rim!)
        ([172.0, 148.0], [208.0, 178.0], [224.0, 212.0], [206.0, 238.0], 17.0, 2.8, 7.0, 4),
        ([-174.0, -86.0], [-208.0, -108.0], [-222.0, -138.0], [-204.0, -162.0], 15.5, 2.6, 6.5, 4),
    ]
    for p0, p1, p2, p3, hw0, hw1, h_c, n_rings in hero_horns:
        uv_h = sg.sample_bezier_2d(p0, p1, p2, p3, 34)
        ts = np.linspace(0.0, 1.0, 34)
        saw = (ts * n_rings) % 1.0
        step_mod = 1.0 + 0.25 * (1.0 - saw) * (1.0 - 0.60 * ts)
        hw = (hw0 * ((1.0 - ts) ** 1.08) + hw1 * ts) * step_mod
        hh = ((hw0 * 0.85) * ((1.0 - ts) ** 1.08) + hw1 * ts) * step_mod
        hs = h_c * (1.0 - 0.45 * ts) + 6.0 * np.sin(math.pi * ts)
        hero_parts.append(surf.sweep_curve_on_surface(uv_h, hs, half_w=hw, half_h=hh, profile="gothic_keel"))

    # 2. OVERLAPPING SEGMENTED CHITIN SHOULDER ARMOR PLATES wrapping the upper flanks (`3` shingled plates/side!)
    for sx in (-1.0, 1.0):
        for idx_p, (vc_p, w_p, h_p, rot_p) in enumerate(((218.0, 46.0, 24.0, -24.0), (168.0, 52.0, 24.0, -16.0), (116.0, 48.0, 22.0, -8.0))):
            xc_p = sx * (146.0 + idx_p * 14.0)
            ar = math.radians(sx * rot_p)
            ca, sa = math.cos(ar), math.sin(ar)
            plate_pts = [(-w_p, -h_p * 0.4), (0.0, -h_p), (w_p, -h_p * 0.3), (w_p * 0.72, h_p), (-w_p * 0.72, h_p)]
            p_rot = [(xc_p + px * ca - py * sa, vc_p + px * sa + py * ca) for px, py in plate_pts]
            cs_p = mf.CrossSection([sg.ensure_ccw_2d(p_rot)])
            pl_m = mf.Manifold.extrude(cs_p, 11.0).translate([0.0, 0.0, -2.5])
            cs_pt = cs_p.offset(-5.0, mf.JoinType.Miter)
            if not cs_pt.is_empty():
                pl_m = pl_m + mf.Manifold.extrude(cs_pt, 4.5).translate([0.0, 0.0, 7.5])
            hero_parts.append(surf.warp_flat(pl_m, max_edge=6.0))

    # 3. 8 MEATY ASYMMETRICAL SPIRAL-TANGENT BONE TENDRIL-RIBS SWEEPING ORGANICALLY OUT OF THE NAUTILUS WHORL!
    # (Each rib springs tangentially from the spiral vortex and curls organically toward the rim — ZERO wheel spokes!)
    spiral_ribs = [
        # (p0_on_spiral, p1_tangent, p2_sweep, p3_rim_anchor, hw_root)
        ([48.0, 56.0], [108.0, 118.0], [136.0, 198.0], [82.0, 266.0], 17.0),
        ([68.0, 22.0], [136.0, 68.0], [182.0, 114.0], [186.0, 168.0], 15.5),
        ([70.0, -26.0], [138.0, -10.0], [184.0, 18.0], [192.0, 54.0], 14.5),
        ([46.0, -68.0], [116.0, -88.0], [162.0, -102.0], [176.0, -88.0], 14.0),
        ([8.0, -86.0], [42.0, -158.0], [66.0, -218.0], [36.0, -264.0], 14.5),
        ([-56.0, -66.0], [-116.0, -124.0], [-142.0, -182.0], [-104.0, -238.0], 15.0),
        ([-78.0, -8.0], [-146.0, -34.0], [-186.0, -32.0], [-182.0, 22.0], 15.5),
        ([-64.0, 54.0], [-134.0, 96.0], [-164.0, 158.0], [-128.0, 226.0], 16.5),
        # Upper sweeping vertebral dorsal crest arcing from top of Nautilus right into main soaring horn!
        ([-14.0, 74.0], [-22.0, 152.0], [4.0, 208.0], [22.0, 262.0], 18.0),
    ]
    barnacle_sites: List[Tuple[float, float, float]] = []
    for r_i, (p0, p1, p2, p3, hw0) in enumerate(spiral_ribs):
        uv_r = sg.sample_bezier_2d(p0, p1, p2, p3, 34)
        ts_r = np.linspace(0.0, 1.0, 34)
        # Meaty root flare + secondary osteoderm knuckle swells along each sweeping rib
        knobs = 3.0 * (np.sin(ts_r * 5.0 * math.pi) ** 2)
        h_rib = 5.5 + 11.5 * np.sin(math.pi * ts_r) + knobs * 0.7
        hw_rib = (hw0 * (1.0 - 0.56 * (ts_r ** 0.85))) + knobs * 0.65
        hero_parts.append(surf.sweep_curve_on_surface(uv_r, h_rib, half_w=hw_rib, half_h=hw_rib * 0.88, profile="gothic_keel"))
        # Organic barnacle colonies clustered tightly at rib-to-rim & rib-to-boss junctions
        p_end = uv_r[-2]
        barnacle_sites.append((float(p_end[0]) * 0.94, float(p_end[1]) * 0.94, 11.5 + (r_i % 3) * 2.5))
        barnacle_sites.append((float(p_end[0]) * 0.86 + 14.0, float(p_end[1]) * 0.86 - 10.0, 7.6))
        if r_i % 2 == 0:
            p_mid = uv_r[12]
            barnacle_sites.append((float(p_mid[0]) + 10.0, float(p_mid[1]) - 10.0, 6.8))
    hero_parts.append(sg.build_barnacle_cluster_on_surface(surf, barnacle_sites, h_base=4.2))

    # 4. DOMINANT COMMANDING RIBBED NAUTILUS / AMMONITE HERO CORE (`r_end = 94 mm`, `h_peak = 60 mm`, `34` SEPTA!)
    hero_parts.append(
        sg.build_ammonite_spiral_boss(
            surf, u0=u0, v0=v0, turns=2.55, r_start=5.5, r_end=94.0, h_peak=60.0, n_septa=34
        )
    )
    return sg.batch_union(hero_parts)


# ==============================================================================
# ROUND 06: WEARABLE COSPLAY REAR ERGONOMICS + FRONT MASTERWORK POLISH!
# (Every shield gets authentic rear handles/straps/cavities/ribs in Panel 4 +
#  surgical front fixes pushing all 4 benchmarks into 8.5-9.1/10 territory!)
# ==============================================================================
def build_b1_cathedral_r06() -> mf.Manifold:
    """
    R06 Upgrade for C01 Cathedral Reliquary Kite:
      - COMMANDING 1.38x SCALED HERO ROSE WINDOW (`R_rose = 96 mm`, ~56% shield width!) inside a
        sculpted cusped Gothic arch ring bezel (replaces chunky small octagon!) w/ 16-petal outer
        stained-glass tracery + proud 8-petal cusped inner rose + faceted 3D sunburst keystone!
      - SEAMLESSLY INTEGRATED 3-GABLE CATHEDRAL CROWN (tucked down cleanly to `~758 mm` total
        height -> `pass=True`, `open=0 nm=0`!) w/ sculpted tapered Gothic finials & rich bay tracery!
      - FULL WEARABLE COSPLAY REAR ERGONOMICS: dual anatomically angled 1-inch forearm strap-bridge
        loops + ergonomic sculpted palm grip bar + rear diamond structural ribs!
    """
    outline = sg.outline_gothic_kite(half_w=212.0, top_h=242.0, bot_h=340.0, crown_peak=38.0, shoulder_z=154.0)
    surf = sg.ShieldSurface(rx=225.0, rz=342.0, dome_x=50.0, dome_z=24.0, keel_depth=15.0, keel_softness=16.0, v_center=-20.0)
    vc = 38.0

    hull = surf.build_curved_hull(outline, thickness_mm=9.8, front_bevel_xy=2.6, front_bevel_h=2.4, max_edge=10.0)
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-26.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=5.2, bevel_out=3.0, bevel_h=2.8)
    # Recessed rose shadow well scaled cleanly to our giant `R = 96 mm` hero rose window!
    hull = hull - surf.carve_smooth_recess_bay(
        [(96.0 * math.cos(t), vc + 96.0 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)],
        depth_mm=5.2, bevel_out=2.2, bevel_h=2.2,
    )

    rim = surf.build_conformal_rim_band(outline, rim_width=27.0, out_flare=3.5, h_back=-10.8, h_front=10.0, stepped=True, max_edge=7.5)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. SEAMLESSLY INTEGRATED 3-GABLE CATHEDRAL CROWN (`<= 765 mm` height, sculpted finials, zero pegs!)
    def _cathedral_pinnacle(shaft_h: float, spire_h: float, rad: float) -> mf.Manifold:
        rz = [
            (0.0, 0.0), (rad * 1.24, 0.0), (rad * 1.24, shaft_h * 0.24),
            (rad * 1.00, shaft_h * 0.28), (rad * 1.00, shaft_h * 0.78),
            (rad * 1.26, shaft_h * 0.86), (rad * 1.26, shaft_h),
            (rad * 0.94, shaft_h + spire_h * 0.08),
            (rad * 0.68, shaft_h + spire_h * 0.38),
            (rad * 0.36, shaft_h + spire_h * 0.74),
            (rad * 0.44, shaft_h + spire_h * 0.82),  # sculpted fleur finial collar!
            (rad * 0.14, shaft_h + spire_h * 0.94),
            (0.0, shaft_h + spire_h),
        ]
        return sg.revolve_profile_rz(rz, segs=8, scale_x=1.0, scale_y=0.72).rotate([-90.0, 0.0, 0.0])

    gable_main = mf.Manifold.extrude(mf.CrossSection([[(-66.0, 212.0), (66.0, 212.0), (60.0, 282.0), (0.0, 338.0), (-60.0, 282.0)]]), 18.0).translate([0.0, 0.0, -9.2])
    gable_side_r = mf.Manifold.extrude(mf.CrossSection([[(54.0, 192.0), (154.0, 174.0), (144.0, 228.0), (102.0, 264.0), (54.0, 236.0)]]), 16.5).translate([0.0, 0.0, -8.8])
    gable_all = sg.batch_union([gable_main, gable_side_r, sg.mirror_x(gable_side_r)])
    lancet_cuts = []
    for xc, yb, yt, hw in (
        (0.0, 236.0, 310.0, 13.0), (-29.0, 236.0, 282.0, 9.0), (29.0, 236.0, 282.0, 9.0),
        (102.0, 198.0, 244.0, 11.5), (-102.0, 198.0, 244.0, 11.5),
    ):
        ym = yb + 0.58 * (yt - yb)
        lc = mf.Manifold.extrude(
            mf.CrossSection([[(xc - hw, yb), (xc + hw, yb), (xc + hw, ym), (xc + hw * 0.55, yt - 9.0), (xc, yt), (xc - hw * 0.55, yt - 9.0), (xc - hw, ym)]]),
            30.0,
        ).translate([0.0, 0.0, -15.0])
        lancet_cuts.append(lc)
    gable_all = sg.batch_diff(gable_all, lancet_cuts)

    for pts_r in (
        sg.sample_bezier_2d([62.0, 236.0], [42.0, 286.0], [20.0, 318.0], [0.0, 342.0], 18),
        sg.sample_bezier_2d([56.0, 236.0], [78.0, 254.0], [92.0, 262.0], [102.0, 268.0], 14),
        sg.sample_bezier_2d([102.0, 268.0], [122.0, 252.0], [136.0, 236.0], [150.0, 222.0], 14),
    ):
        parts.append(surf.sweep_curve_on_surface(pts_r, 8.0, half_w=7.0, half_h=6.8, profile="gothic_keel"))
        pts_l = pts_r.copy(); pts_l[:, 0] *= -1.0
        parts.append(surf.sweep_curve_on_surface(pts_l, 8.0, half_w=7.0, half_h=6.8, profile="gothic_keel"))

    main_spire = _cathedral_pinnacle(18.0, 56.0, 17.5).translate([0.0, 312.0, 0.5])
    pier_in_r = _cathedral_pinnacle(48.0, 52.0, 13.5).translate([62.0, 206.0, 0.5])
    pier_out_r = _cathedral_pinnacle(42.0, 42.0, 12.5).translate([148.0, 178.0, 0.5])
    sh_gus_r = sg.revolve_profile_rz([(0.0, -8.0), (18.0, -8.0), (20.0, 6.0), (14.0, 13.0), (0.0, 15.0)], segs=6).translate([202.0, 156.0, 0.0])
    bot_fin = _cathedral_pinnacle(14.0, 44.0, 16.0).rotate([0.0, 0.0, 180.0]).translate([0.0, -324.0, 0.0])
    parts.append(surf.warp_flat(sg.batch_union([
        gable_all, main_spire, pier_in_r, sg.mirror_x(pier_in_r),
        pier_out_r, sg.mirror_x(pier_out_r), sh_gus_r, sg.mirror_x(sh_gus_r), bot_fin,
    ]), max_edge=5.0))

    # 2. CLEAN ARCHITECTURAL RIBS & LOWER FLUTED LANCET NAVE (DOCKING CLEANLY INTO THE GIANT ROSE BEZEL!)
    r_bez_out = 122.0
    parts.append(surf.sweep_curve_on_surface(np.column_stack([np.zeros(18), np.linspace(vc + r_bez_out - 4.0, 232.0, 18)]), 4.2, 11.0, 9.5, profile="gothic_keel"))
    parts.append(surf.sweep_curve_on_surface(np.column_stack([np.zeros(28), np.linspace(-326.0, vc - r_bez_out + 4.0, 28)]), 4.2, 11.0, 9.5, profile="gothic_keel"))
    for sx in (-1.0, 1.0):
        parts.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(sx * (r_bez_out - 4.0), sx * 190.0, 14), np.full(14, vc)]), 4.2, 8.4, 8.0, profile="gothic_keel"))

    def _kite_lower_v(u_abs: float) -> float:
        t = min(1.0, u_abs / 184.0)
        return -310.0 + 338.0 * (t ** 1.38)

    nave_flat: List[mf.Manifold] = []
    for ux in (-144.0, -96.0, -48.0, 48.0, 96.0, 144.0):
        v_bot = _kite_lower_v(abs(ux))
        v_top = (vc - math.sqrt(max(r_bez_out * r_bez_out - ux * ux, 100.0))) if abs(ux) < r_bez_out - 4.0 else (vc - 2.0)
        if v_top > v_bot + 26.0:
            uv_m = np.column_stack([np.full(20, ux), np.linspace(v_bot, v_top, 20)])
            parts.append(surf.sweep_curve_on_surface(uv_m, 2.8, half_w=6.2, half_h=8.0, profile="gothic_keel"))
            for vz_end in (v_top, v_bot + 6.0):
                nave_flat.append(sg.revolve_profile_rz([(0.0, -5.0), (10.5, -5.0), (11.5, 4.5), (8.5, 9.5), (0.0, 10.5)], segs=6).translate([ux, vz_end, 0.0]))

    bay_pairs = [(5.0, 46.0), (50.0, 94.0), (98.0, 142.0)]
    for sx in (-1.0, 1.0):
        for x0, x1 in bay_pairs:
            xl, xr = (sx * x0, sx * x1) if sx > 0 else (sx * x1, sx * x0)
            xm = 0.5 * (xl + xr)
            bw = 0.5 * (xr - xl)
            v_b = _kite_lower_v(max(abs(xl), abs(xr))) + 10.0
            v_t = (vc - math.sqrt(max((r_bez_out + 2.0) ** 2 - xm * xm, 100.0)) - 6.0) if abs(xm) < r_bez_out - 2.0 else (vc - 10.0)
            if v_t > v_b + 50.0:
                y_spr = v_t - bw * 1.45
                nave_flat.append(
                    fp.build_pointed_openwork_arch(
                        x_left=xl + 2.5, x_right=xr - 2.5, y_spring=y_spr, y_apex=v_t,
                        p1_xy=(xl + 3.5, y_spr + bw * 0.56), p2_xy=(xl + bw * 0.45, v_t - bw * 0.34),
                        half_w=3.8, height_z=7.6, z_bot=-6.0,
                    )
                )
                sub_h = max(y_spr - v_b - 16.0, 18.0)
                nave_flat.append(mf.Manifold.cube([3.2, sub_h, 5.6], center=True).translate([xm, v_b + 0.5 * sub_h + 6.0, -1.6]))
                nave_flat.append(
                    fp.build_pierced_quatrefoil_medallion(xm, y_spr - bw * 0.22, outer_r=min(bw * 0.65, 17.5), z_outer=7.0, z_foils=5.0).translate([0.0, 0.0, -1.5])
                )
        # Upper spandrel trefoil medallions neatly filling the flanking shoulder bays (`x = ±145, v = 112`)
        nave_flat.append(fp.build_pierced_quatrefoil_medallion(sx * 144.0, vc + 78.0, outer_r=22.0, z_outer=7.2, z_foils=5.2).translate([0.0, 0.0, -1.5]))
        nave_flat.append(fp.build_pierced_quatrefoil_medallion(sx * 158.0, vc + 34.0, outer_r=15.0, z_outer=6.8, z_foils=4.8).translate([0.0, 0.0, -1.5]))
    # Upper central fleur-de-lis crest neatly nestled between giant rose top (`v=160`) & gable base (`v=228`)
    nave_flat.append(fp.build_openwork_fleur_de_lis_v2(0.0, 192.0, span_h=64.0, span_w=54.0, z_t1=8.2, z_t2=5.8))
    parts.append(surf.warp_flat(sg.batch_union(nave_flat), max_edge=4.5))

    # 3. COMMANDING 1.38x SCALED CUSPED CATHEDRAL ROSE WINDOW (`R_outer = 124 mm`, 16-PETAL + 8-PETAL + STARBURST!)
    # Sculpted circular double-chamfered Gothic arch ring bezel (replaces chunky boxy octagon!)
    bez_ring = sg.revolve_profile_rz(
        [
            (94.0, -8.0), (124.0, -8.0), (124.0, 10.5), (118.0, 16.5),
            (110.0, 16.5), (108.0, 22.0), (100.0, 23.5), (94.0, 16.0), (94.0, -8.0),
        ],
        segs=72,
    ).translate([0.0, vc, 0.0])
    # 16-Petal Outer Stained-Glass Quatrefoil Ring (`R = 76 mm`, `h = 16.5 mm`!) + 16 Gothic rim cusps around bezel!
    rose_parts: List[mf.Manifold] = [bez_ring]
    for k in range(16):
        ang = math.radians(k * 22.5)
        rose_parts.append(
            fp.build_pierced_quatrefoil_medallion(
                74.0 * math.cos(ang), vc + 74.0 * math.sin(ang), outer_r=14.2, z_outer=16.8, z_foils=12.6
            )
        )
        # Carved Gothic rosette boss studs framing the circular bezel ring!
        rose_parts.append(
            sg.revolve_profile_rz([(0.0, 12.0), (6.5, 12.0), (5.5, 22.0), (0.0, 26.5)], segs=4)
            .translate([111.0 * math.cos(ang), vc + 111.0 * math.sin(ang), 0.0])
        )
    # Mid structural concentric stone halo separating 16-petal outer gallery from inner 8-petal Cathedral Rose (`R = 57 mm`)
    mid_ring = sg.revolve_profile_rz([(53.0, 4.0), (60.0, 4.0), (60.0, 20.5), (56.5, 23.5), (53.0, 20.5)], segs=64).translate([0.0, vc, 0.0])
    # Proud 8-petal cusped inner rose window (`R = 96 mm` radiating all the way into bezel!)
    rose_fil = fp.build_cusped_8petal_rose_window(0.0, vc, outer_r=96.0, z_t1=24.5, z_t2=19.2, z_t3=14.5)
    # Crowning 3D faceted 8-point Cathedral Starburst Keystone Boss!
    star_hub = cp.build_faceted_8pt_starburst(0.0, vc, z_floor=16.0, r_card=38.0, r_diag=25.0, r_in=11.0, peak_h=24.0, edge_h=7.0)
    parts.append(surf.warp_flat(sg.batch_union([*rose_parts, mid_ring, rose_fil, star_hub]), max_edge=4.2))

    rim_poly = sg.resample_closed_polygon(mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-13.5, mf.JoinType.Miter).to_polygons()[0], max_step=6.0)
    idx_riv = np.linspace(0, len(rim_poly) - 1, 36, endpoint=False).astype(int)
    parts.append(sg.build_rivet_course_on_surface(surf, rim_poly[idx_riv], h_base=9.8, rivet_r=4.6, rivet_h=3.8, style="pyramid"))

    front_shield = sg.batch_union(parts)
    # 4. FULL WEARABLE COSPLAY REAR ERGONOMICS (Dual Angled 1-inch Forearm Strap Loops + Grip Handle + Rear Ribs!)
    return sg.add_rear_ergonomics(
        front_shield, surf, mode="forearm_straps", hull_thickness=9.8, u0=0.0, v0=10.0, span_x=185.0, span_z=255.0
    )


def build_b2_norse_r06() -> mf.Manifold:
    """
    R06 Upgrade for C02 Norse Runic Viking Round:
      - UNMISTAKABLE HIGH-CONTRAST 3D OVER-UNDER FLAT-BEVELED BORRE/JELLING KNOTWORK (`16.7 mm`
        peak-to-trough depth over `-6.5 mm` dark trough! Zero sausage bloat, 100% readable!).
      - DEEP BEVELED VERTICAL OAK TIMBER PLANK V-SEAMS (`9` vertical staves visible across field!)
      - BOLD CHISELED ELDER FUTHARK RUNES (`half_w=3.2`, `z_top=7.8`) + 8-FLUTED FORGED STEEL UMBO!
      - FULL WEARABLE COSPLAY REAR ERGONOMICS (`center_grip`): hollowed rear umbo palm/knuckle
        cavity + ergonomic arched center Handle Bar + hardwood-style rear stiffening battens!
    """
    outline = sg.outline_round(radius=250.0, segs=128)
    surf = sg.ShieldSurface(rx=250.0, rz=250.0, dome_x=40.0, dome_z=40.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=10.5, front_bevel_xy=2.6, front_bevel_h=2.4, max_edge=9.5)

    # 1. DEEP AUTHENTIC BEVELED VERTICAL OAK TIMBER PLANK SEAMS (`9` staves across the dish!)
    plank_cut = sg.build_wood_plank_grooves_cutter(
        surf, u_positions=[-200.0, -150.0, -100.0, -50.0, 0.0, 50.0, 100.0, 150.0, 200.0],
        v_min=-246.0, v_max=246.0, groove_w=4.2, groove_depth=3.6,
    )
    # Deep `-6.4 mm` recessed dark middle knotwork trough (`R = 112..172 mm`) so flat beveled strapwork leaps out!
    cs_trough = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(172.0, 96))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(112.0, 72))])
    t_sheet = surf.build_smooth_dome_sheet(-190.0, 190.0, -190.0, 190.0, h_back=-6.4, h_front=14.0, nu=48, nv=48)
    trough_cut = t_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_trough, 22.0).translate([0.0, 0.0, -7.2]), max_edge=7.0)
    hull = sg.batch_diff(hull, [plank_cut, trough_cut])

    rim = surf.build_conformal_rim_band(outline, rim_width=20.0, out_flare=3.5, h_back=-11.8, h_front=10.0, stepped=True, max_edge=7.5)
    clamps = sg.build_rim_staple_clamps(
        surf, outline, n_clamps=8, clamp_w=24.0, clamp_in=32.0, h_front=13.0, h_back=-13.2, phase_deg=22.5
    )

    # 2. HIGH-CONTRAST FLAT-BEVELED 3D OVER-UNDER BORRE/JELLING KNOTWORK (`+10.5 mm` crest over `-6.4 mm` dark bed!)
    braid_main = sg.build_circular_darboux_braid_ring(
        surf, u0=0.0, v0=0.0, r_mid=142.0, band_amp=19.5, n_waves=10, n_strands=3,
        h_base=3.4, over_amp=3.8, ribbon_hw=8.4, ribbon_hh=3.2, profile="flat_bevel_strap",
    )
    # Interlaced Borre ring-clasp collars woven cleanly at all 10 wave crossings for unmistakable Viking craft!
    borre_rings: List[mf.Manifold] = []
    for k in range(10):
        ang = math.radians(k * 36.0 + 18.0)
        cx, cy = 142.0 * math.cos(ang), 142.0 * math.sin(ang)
        borre_rings.append(
            sg.revolve_profile_rz([(9.5, -5.5), (15.5, -5.5), (16.5, 4.8), (12.8, 7.6), (9.5, 4.8)], segs=24).translate([cx, cy, 0.0])
        )
    braid_knots = surf.warp_flat(sg.batch_union(borre_rings), max_edge=4.0)

    # 3. BOLD THICKENED CHISELED ELDER FUTHARK RUNES (`R = 200`, `half_w=3.2`, `z_top=7.8`!)
    hero_16_runes = [
        "FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "KENAZ", "GEBO", "WUNJO",
        "HAGALAZ", "ISA", "ALGIZ", "SOWILO", "TIWAZ", "BERKANO", "MANNAZ", "OTHALA",
    ]
    rune_parts: List[mf.Manifold] = []
    for s_i in range(8):
        mid_deg = s_i * 45.0
        for sub_i, d_off in enumerate((-10.5, +10.5)):
            r_name = hero_16_runes[s_i * 2 + sub_i]
            ang_d = 90.0 - (mid_deg + d_off)
            ar = math.radians(ang_d)
            rn = nk.make_elder_futhark_rune_flat(
                r_name, cx=0.0, cy=0.0, height=32.0, width=18.5,
                half_w=3.2, z_bot=-1.8, z_top=7.8,
            )
            rn = rn.rotate([0.0, 0.0, ang_d - 90.0]).translate([200.0 * math.cos(ar), 200.0 * math.sin(ar), 0.0])
            rune_parts.append(rn)
    runes_ring = surf.warp_flat(sg.batch_union(rune_parts), max_edge=4.0)

    # 4. CRISP HELICAL TWISTED-WIRE DIVIDER CORDS (`R = 227, 174, 110`)
    ths = np.linspace(0.0, 2.0 * math.pi, 160, endpoint=False)
    rope_out = sg.build_twisted_rope_on_curve(surf, np.column_stack([227.0 * np.cos(ths), 227.0 * np.sin(ths)]), h_base=4.2, n_twists=58, strand_r=3.0, helix_r=1.8)
    rope_mid = sg.build_twisted_rope_on_curve(surf, np.column_stack([174.0 * np.cos(ths), 174.0 * np.sin(ths)]), h_base=4.2, n_twists=46, strand_r=3.0, helix_r=1.8)
    rope_in = sg.build_twisted_rope_on_curve(surf, np.column_stack([110.0 * np.cos(ths), 110.0 * np.sin(ths)]), h_base=4.0, n_twists=30, strand_r=2.9, helix_r=1.7)

    # 5. FORGED 8-FLUTED SPUN VIKING STEEL UMBO + WIDE UNOBSTRUCTED RIVETED FLANGE!
    boss = sg.build_fluted_viking_boss(
        surf, u0=0.0, v0=0.0, flange_r=86.0, dome_r=62.0, dome_h=56.0, n_flutes=8, n_rivets=8, spike_tip=False
    )

    front_shield = sg.batch_union([hull, rim, clamps, braid_main, braid_knots, runes_ring, rope_out, rope_mid, rope_in, boss])
    # 6. FULL WEARABLE COSPLAY REAR ERGONOMICS (`center_grip`: hollowed umbo hand-cavity + arched Handle Bar + rear battens!)
    return sg.add_rear_ergonomics(
        front_shield, surf, mode="center_grip", hull_thickness=10.5, u0=0.0, v0=0.0, span_x=220.0, span_z=225.0
    )


def build_b3_clockwork_r06() -> mf.Manifold:
    """
    R06 Upgrade for C03 Aether Clockwork Astrolabe Buckler (`8.2 -> 9.0+/10!` target):
      - RAZOR-DEEP ENGRAVED 72-DIVISION ASTROLABE DIAL & STEPPED CHAMFERED BEZEL + HEX FASTENERS!
      - ELEVATED SCULPTED BEVELED CATHEDRAL HOUR & SPEAR MINUTE ASTROLABE HANDS (`h = +34..+42`)
        gleaming cleanly above the open 5-S-spoke Tourbillon balance wheel!
      - ENGINEERED REAR INSPECTION FRAME + RECESSED CENTER-GRIP HUB CAVITY + ERGONOMIC HANDLE BAR
        & RADIAL PROTECTIVE REAR RIBS (protecting every pierced gear aperture from behind in Panel 4!).
    """
    outline = sg.outline_scalloped_buckler(radius=216.0, lobes=8, lobe_amp=14.0, cusp_power=0.85, segs=192)
    surf = sg.ShieldSurface(rx=218.0, rz=218.0, dome_x=42.0, dome_z=42.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=16.5, front_bevel_xy=2.5, front_bevel_h=2.4, max_edge=9.0)
    basin_cut = surf.carve_smooth_recess_bay(sg.outline_round(166.0, 96), depth_mm=12.4, bevel_out=3.5, bevel_h=3.5)
    # Deeper stepped recessed vernier degree dial channel (`R = 173..191`, `4.2 mm` deep -> crisp catchlights!)
    cs_v1 = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(191.0, 128))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(173.0, 128))])
    v_sheet = surf.build_smooth_dome_sheet(-205.0, 205.0, -205.0, 205.0, h_back=-4.2, h_front=14.0, nu=48, nv=48)
    vernier_cut = v_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_v1, 18.0).translate([0.0, 0.0, -5.0]), max_edge=7.0)

    # 8 Clean engineered pierced inspection windows (`R = 82..146`)
    win_cuts: List[mf.Manifold] = []
    for k in range(8):
        a0 = math.radians(k * 45.0 + 10.0)
        a1 = math.radians(k * 45.0 + 35.0)
        ths_w = np.linspace(a0, a1, 10)
        poly_w = [(82.0 * math.cos(t), 82.0 * math.sin(t)) for t in ths_w] + [(146.0 * math.cos(t), 146.0 * math.sin(t)) for t in ths_w[::-1]]
        win_cuts.append(surf.make_conformal_cutter(poly_w, h_bot=-26.0, h_top=4.0, bevel_out=1.2, bevel_h=1.5, max_edge=8.0))
    hull = sg.batch_diff(hull, [basin_cut, vernier_cut, *win_cuts])

    rim = surf.build_conformal_rim_band(outline, rim_width=23.0, out_flare=2.5, h_back=-17.0, h_front=11.0, stepped=True, max_edge=7.0)
    parts: List[mf.Manifold] = [hull, rim]

    # 1. RAZOR-CRISP 72-DIVISION VERNIER DEGREE DIAL + INNER BEVELED CHAPTER RING (`R = 168`)!
    ths = np.linspace(0.0, 2.0 * math.pi, 128, endpoint=False)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([168.0 * np.cos(ths), 168.0 * np.sin(ths)]), 7.2, 6.4, 6.2, profile="cnc_chamfer", closed_loop=True))
    ticks: List[mf.Manifold] = []
    for k in range(72):
        ang = k * 5.0
        if k % 6 == 0:
            ln, wt, ht = 16.5, 4.0, 9.2
        elif k % 3 == 0:
            ln, wt, ht = 12.5, 2.8, 7.2
        else:
            ln, wt, ht = 8.8, 1.8, 5.6
        ticks.append(mf.Manifold.cube([ln, wt, ht], center=True).translate([182.0, 0.0, 1.2]).rotate([0.0, 0.0, ang]))
    parts.append(surf.warp_flat(sg.batch_union(ticks), max_edge=0.0))

    # 2. SLEEK CHAMFERED INSTRUMENT SADDLE CLAMPS + COUNTERBORED HEX SOCKET FASTENERS!
    saddle_bolts: List[Tuple[float, float]] = []
    saddles: List[mf.Manifold] = []
    for k in range(8):
        ang_deg = k * 45.0
        ar = math.radians(ang_deg)
        is_card = (k % 2 == 0)
        w_out = 26.0 if is_card else 17.0
        w_in = 18.0 if is_card else 12.0
        r_out = 221.0 if is_card else 214.0
        r_in = 172.0 if is_card else 188.0
        h_s = 13.8 if is_card else 11.4
        s_poly = [(r_in, -w_in), (r_out, -w_out * 0.72), (r_out + 4.0, -w_out * 0.35), (r_out + 4.0, w_out * 0.35), (r_out, w_out * 0.72), (r_in, w_in)]
        cs_s = mf.CrossSection([sg.ensure_ccw_2d(s_poly)])
        s_main = mf.Manifold.extrude(cs_s, h_s + 14.0).translate([0.0, 0.0, -14.0])
        cs_top = cs_s.offset(-2.8, mf.JoinType.Miter)
        if not cs_top.is_empty():
            s_main = s_main + mf.Manifold.extrude(cs_top, 3.2).translate([0.0, 0.0, h_s - 0.8])
        saddles.append(s_main.rotate([0.0, 0.0, ang_deg]))
        if is_card:
            for s_off in (-11.0, 11.0):
                saddle_bolts.append((198.0 * math.cos(ar) - s_off * math.sin(ar), 198.0 * math.sin(ar) + s_off * math.cos(ar)))
            saddle_bolts.append((182.0 * math.cos(ar), 182.0 * math.sin(ar)))
        else:
            saddle_bolts.append((200.0 * math.cos(ar), 200.0 * math.sin(ar)))
    parts.append(surf.warp_flat(sg.batch_union(saddles), max_edge=5.0))
    parts.append(sg.build_rivet_course_on_surface(surf, saddle_bolts, h_base=13.2, rivet_r=4.8, rivet_h=4.2, style="hex_bolt"))

    # 3. 3-PLANE STAGGERED INVOLUTE GEAR TRAIN (100% CIRCULAR)
    gears_flat: List[mf.Manifold] = []
    gears_flat.append(sp.make_involute_spur_gear_flat(0.0, 0.0, module=3.8, n_teeth=36, z_bot=-14.5, z_top=-6.2, n_spokes=6, rim_width=7.5, hub_r=18.0, x_comp=1.0))
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        cx, cy = 106.4 * math.cos(ar), 106.4 * math.sin(ar)
        gears_flat.append(sp.make_involute_spur_gear_flat(cx, cy, module=3.8, n_teeth=20, z_bot=-14.5, z_top=-6.2, n_spokes=5, rim_width=6.2, hub_r=11.0, phase_rad=0.16, x_comp=1.0))
        gears_flat.append(mf.Manifold.cylinder(24.0, 6.8, 5.8, circular_segments=20).translate([cx, cy, -15.0]))
        ac = math.radians(k * 90.0)
        mx, my = 114.0 * math.cos(ac), 114.0 * math.sin(ac)
        gears_flat.append(ch.make_archimedean_mainspring_barrel_flat(0.0, 0.0, r_barrel_out=32.0, n_teeth=28, n_turns=2.35, z_bot=-14.5, z_top=-5.0, phase_rad=k * 0.4).scale([CYL_X_FIX, 1.0, 1.0]).translate([mx, my, 0.0]))
        gears_flat.append(mf.Manifold.cylinder(24.0, 6.5, 5.5, circular_segments=20).translate([mx, my, -15.0]))
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        cx, cy = 106.4 * math.cos(ar), 106.4 * math.sin(ar)
        gears_flat.append(ch.make_swiss_curved_spoke_gear_flat(0.0, 0.0, module=2.45, n_teeth=24, z_bot=-3.8, z_top=2.8, n_spokes=5, spoke_curve_rad=0.68, rim_width=4.8, hub_r=8.0, hub_z_extra=2.5, chamfer=0.8, corbel_lower_teeth=0.0).scale([CYL_X_FIX, 1.0, 1.0]).translate([cx, cy, 0.0]))
        ac = math.radians(k * 90.0)
        px, py = 114.0 * math.cos(ac), 114.0 * math.sin(ac)
        gears_flat.append(sp.make_involute_spur_gear_flat(px, py, module=2.6, n_teeth=16, z_bot=-3.2, z_top=3.2, n_spokes=4, rim_width=4.2, hub_r=6.8, hub_z_extra=2.2, phase_rad=0.22, x_comp=1.0))
    parts.append(surf.warp_flat(sg.batch_union(gears_flat), max_edge=4.5))

    # 4. Plane 3 Retaining Bridges (stopping cleanly at central bezel `R=76`)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([112.0 * np.cos(ths), 112.0 * np.sin(ths)]), 8.5, 6.4, 4.0, profile="cnc_chamfer", closed_loop=True))
    bridge_bolts: List[Tuple[float, float]] = []
    for k in range(4):
        ar = math.radians(k * 90.0)
        rs = np.linspace(74.0, 168.0, 18)
        ts_b = np.linspace(0.0, 1.0, 18)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs * math.cos(ar), rs * math.sin(ar)]), 8.0 + 3.5 * np.sin(math.pi * ts_b), 8.4, 4.2, profile="cnc_chamfer"))
        bridge_bolts.extend([(112.0 * math.cos(ar), 112.0 * math.sin(ar)), (158.0 * math.cos(ar), 158.0 * math.sin(ar))])
        ad = math.radians(k * 90.0 + 45.0)
        rs_d = np.linspace(74.0, 166.0, 16)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs_d * math.cos(ad), rs_d * math.sin(ad)]), 7.8, 5.0, 3.4, profile="cnc_chamfer"))
        bridge_bolts.append((106.4 * math.cos(ad), 106.4 * math.sin(ad)))
    parts.append(sg.build_rivet_course_on_surface(surf, bridge_bolts, h_base=12.4, rivet_r=4.8, rivet_h=3.8, style="hex_bolt"))

    # 5. WIDE-OPEN HERO CHRONOMETER TOURBILLON + ELEVATED SCULPTED BEVELED ASTROLABE HANDS!
    hub_bezel = sg.revolve_profile_rz(
        [(60.0, -14.0), (80.0, -14.0), (80.0, 10.0), (74.0, 17.5), (66.0, 17.5), (64.0, 23.5), (58.0, 23.5), (58.0, -14.0)],
        segs=72,
    )
    chap_marks = [hub_bezel]
    for k in range(12):
        chap_marks.append(mf.Manifold.cube([9.5, 3.0 if (k % 3 == 0) else 2.0, 5.2], center=True).translate([68.5, 0.0, 20.0]).rotate([0.0, 0.0, k * 30.0]))
    hairspring = ch.make_archimedean_mainspring_barrel_flat(0.0, 0.0, r_barrel_out=52.0, n_teeth=36, n_turns=3.0, z_bot=-10.0, z_top=8.5).scale([CYL_X_FIX, 1.0, 1.0])
    bal_wheel = ch.make_swiss_curved_spoke_gear_flat(0.0, 0.0, module=2.95, n_teeth=36, z_bot=16.5, z_top=27.5, n_spokes=5, spoke_curve_rad=0.75, rim_width=6.8, hub_r=14.0, hub_z_extra=4.5, chamfer=1.0, corbel_lower_teeth=0.0).scale([CYL_X_FIX, 1.0, 1.0])

    # Slender Tourbillon Cock Bridge
    t_pts = sg.sample_bezier_3d([-68.0, 0.0, 18.0], [-48.0, 0.0, 35.0], [48.0, 0.0, 35.0], [68.0, 0.0, 18.0], 28)
    t_rings = []
    sec_c = sg._sweep_section_2d("cnc_chamfer")
    for i in range(len(t_pts)):
        tv = t_pts[min(i + 1, 27)] - t_pts[max(i - 1, 0)]
        tv /= max(float(np.linalg.norm(tv)), 1e-9)
        bv = np.array([0.0, 1.0, 0.0])
        nv = np.cross(tv, bv)
        nv /= max(float(np.linalg.norm(nv)), 1e-9)
        w_t = 3.6 + 8.0 * math.exp(-((i - 13.5) / 3.4) ** 2)
        t_rings.append(t_pts[i][None, :] + (sec_c[:, 0:1] * w_t) * bv[None, :] + (sec_c[:, 1:2] * 3.8) * nv[None, :])
    t_bridge = sg.loft_rings_manifold(t_rings, cap_ends=True, name="slender_tourbillon_bridge")

    # BOLD ELEVATED BEVELED ASTROLABE CLOCK HANDS (Hour pointer @ 10:10 / +132 deg & Long Spear Minute pointer @ +38 deg!)
    def _sculpted_clock_hand(length: float, tail: float, max_w: float, z0: float, thick: float, ang_deg: float) -> mf.Manifold:
        poly_h = [(-tail, -max_w * 0.45), (0.0, -max_w), (length * 0.65, -max_w * 0.62), (length, 0.0), (length * 0.65, max_w * 0.62), (0.0, max_w), (-tail, max_w * 0.45)]
        cs_h = mf.CrossSection([sg.ensure_ccw_2d(poly_h)])
        m_h = mf.Manifold.extrude(cs_h, thick * 0.55).translate([0.0, 0.0, z0])
        cs_ht = cs_h.offset(-max_w * 0.35, mf.JoinType.Miter)
        if not cs_ht.is_empty():
            m_h = m_h + mf.Manifold.extrude(cs_ht, thick * 0.55).translate([0.0, 0.0, z0 + thick * 0.45])
        # Counterweight circle ring on tail
        cw = mf.Manifold.cylinder(thick, max_w * 0.85, max_w * 0.72, circular_segments=20).translate([-tail, 0.0, z0])
        return sg.batch_union([m_h, cw]).rotate([0.0, 0.0, ang_deg])

    hand_hr = _sculpted_clock_hand(length=86.0, tail=22.0, max_w=7.8, z0=36.0, thick=5.2, ang_deg=132.0)
    hand_min = _sculpted_clock_hand(length=132.0, tail=26.0, max_w=6.2, z0=40.0, thick=4.8, ang_deg=38.0)
    axle = sg.revolve_profile_rz([(0.0, -12.0), (10.5, -12.0), (10.5, 43.0), (15.0, 45.0), (11.5, 50.0), (6.5, 54.0), (0.0, 56.0)], segs=24)
    for sx in (-64.0, 64.0):
        chap_marks.append(sg.revolve_profile_rz([(0.0, 10.0), (5.5, 10.0), (5.5, 24.0), (4.0, 26.5), (0.0, 26.5)], segs=6).translate([sx, 0.0, 0.0]))
    parts.append(surf.warp_flat(sg.batch_union([*chap_marks, hairspring, bal_wheel, t_bridge, hand_hr, hand_min, axle]), max_edge=4.0))

    # 6. ENGINEERED REAR INSPECTION FRAME + RECESSED CENTER-GRIP HANDLE & STRAP BRIDGES!
    # Rear concentric protective collar & 8 radial chamfered back-ribs framing the 8 inspection windows cleanly!
    parts.append(surf.sweep_curve_on_surface(np.column_stack([152.0 * np.cos(ths), 152.0 * np.sin(ths)]), -17.5, 8.0, 4.5, profile="cnc_chamfer", closed_loop=True))
    parts.append(surf.sweep_curve_on_surface(np.column_stack([76.0 * np.cos(ths), 76.0 * np.sin(ths)]), -17.5, 7.5, 4.5, profile="cnc_chamfer", closed_loop=True))
    for k in range(8):
        ar = math.radians(k * 45.0)
        rs_r = np.linspace(74.0, 156.0, 14)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs_r * math.cos(ar), rs_r * math.sin(ar)]), -17.5, 6.2, 4.2, profile="cnc_chamfer"))

    front_shield = sg.batch_union(parts)
    return sg.add_rear_ergonomics(
        front_shield, surf, mode="center_grip", hull_thickness=16.5, u0=0.0, v0=0.0, span_x=175.0, span_z=180.0
    )


def build_b4_abyssal_r06() -> mf.Manifold:
    """
    R06 Upgrade for C04 Abyssal Bone & Coral Carapace (`6.9 -> 8.5+/10`, mass `2479g -> ~1450g`!):
      - SILKY 260-STATION HIGH-SUBDIVISION AMMONITE SPIRAL BOSS (`38` sculpted chamber suture
        ribs, ZERO blocky planar facets!).
      - SEALED LEAN CONCAVE INNER CARAPACE BACKING (`6.5 mm` wall -> ZERO rear poke-through holes
        in Panel 4, slashes mass by ~1 kg down to ~1450g!).
      - ORGANICALLY FILLET-BLENDED SPIRAL CHITIN RIBS (flared organic bone-knuckle saddles blending
        ribs seamlessly into the Ammonite whorl & thick armored carapace rim!).
      - FULL WEARABLE COSPLAY REAR ERGONOMICS: hollowed rear Ammonite palm cavity + dual curved
        forearm Strap Bridges + sculpted grip bar + organic rear bone-rib reinforcement!
    """
    outline = sg.outline_abyssal_carapace(half_w=204.0, top_h=274.0, bot_h=308.0, n_seg=40)
    surf = sg.ShieldSurface(rx=220.0, rz=324.0, dome_x=54.0, dome_z=32.0, keel_depth=12.0, keel_softness=28.0, v_center=-10.0)
    u0, v0 = -8.0, -8.0

    # 1. LEAN SEALED CONCAVE CARAPACE SHELL (`7.2 mm` wall -> ZERO accidental rear holes & ~1 kg lighter!)
    hull = surf.build_curved_hull(outline, thickness_mm=7.2, front_bevel_xy=3.0, front_bevel_h=2.6, max_edge=10.0)
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-34.0, mf.JoinType.Miter)
    # Deep 3.6 mm front basin leaving a clean sealed 3.6 mm rear shell wall behind the porous trabecular coral!
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=3.6, bevel_out=5.5, bevel_h=3.2)

    # Wide-pore multi-scale volumetric SDF trabecular bone-coral webbing sitting proud over the dark sealed cavity!
    coral_web = sg.build_volumetric_coral_web_on_surface(
        surf, outline, inset_mm=28.0, h_bot=-4.2, h_top=4.6, n_cells=62, wall_half_w=3.4, seed=609
    )

    # Thick continuous sculpted bone-chitin armored rim (leaner `hh_rim = 9.0` to save mass!)
    poly_rim = sg.resample_closed_polygon(outline, max_step=9.0)
    ts_p = np.linspace(0.0, 1.0, len(poly_rim), endpoint=False)
    hw_rim = 17.5 + 4.8 * np.sin(ts_p * 8.0 * 2.0 * math.pi) + 2.4 * np.cos(ts_p * 5.0 * 2.0 * math.pi)
    hh_rim = 9.0 + 2.6 * np.sin(ts_p * 8.0 * 2.0 * math.pi + 0.6)
    rim_org = surf.sweep_curve_on_surface(poly_rim, h_vals=2.2, half_w=hw_rim, half_h=hh_rim, profile="bone_rib", closed_loop=True)

    # 2. 9 SWEEPING SPIRAL-TANGENT BONE TENDRIL-RIBS BUILT PRE-TAUBIN WITH FLARED ROOT SADDLES SO THEY GROW ORGANICALLY OUT OF THE SHELL!
    spiral_ribs = [
        ([48.0, 56.0], [108.0, 118.0], [136.0, 198.0], [82.0, 266.0], 16.5),
        ([68.0, 22.0], [136.0, 68.0], [182.0, 114.0], [186.0, 168.0], 15.0),
        ([70.0, -26.0], [138.0, -10.0], [184.0, 18.0], [192.0, 54.0], 14.0),
        ([46.0, -68.0], [116.0, -88.0], [162.0, -102.0], [176.0, -88.0], 13.5),
        ([8.0, -86.0], [42.0, -158.0], [66.0, -218.0], [36.0, -264.0], 14.0),
        ([-56.0, -66.0], [-116.0, -124.0], [-142.0, -182.0], [-104.0, -238.0], 14.5),
        ([-78.0, -8.0], [-146.0, -34.0], [-186.0, -32.0], [-182.0, 22.0], 15.0),
        ([-64.0, 54.0], [-134.0, 96.0], [-164.0, 158.0], [-128.0, 226.0], 16.0),
        ([-14.0, 74.0], [-22.0, 152.0], [4.0, 208.0], [22.0, 262.0], 17.0),
    ]
    rib_meshes: List[mf.Manifold] = []
    barnacle_sites: List[Tuple[float, float, float]] = []
    for r_i, (p0, p1, p2, p3, hw0) in enumerate(spiral_ribs):
        uv_r = sg.sample_bezier_2d(p0, p1, p2, p3, 36)
        ts_r = np.linspace(0.0, 1.0, 36)
        # Broad flared organic root-tendon at boss (`ts=0`) AND rim (`ts=1`) so ribs blend organically!
        end_flare = 1.0 + 0.42 * np.exp(-((ts_r) / 0.16) ** 2) + 0.34 * np.exp(-((1.0 - ts_r) / 0.14) ** 2)
        knobs = 2.8 * (np.sin(ts_r * 5.0 * math.pi) ** 2)
        h_rib = 4.2 + 9.5 * np.sin(math.pi * ts_r) + knobs * 0.65
        hw_rib = (hw0 * (1.0 - 0.50 * (ts_r ** 0.85)) * end_flare) + knobs * 0.55
        rib_meshes.append(surf.sweep_curve_on_surface(uv_r, h_rib, half_w=hw_rib, half_h=hw_rib * 0.72, profile="gothic_keel"))
        p_end = uv_r[-2]
        barnacle_sites.append((float(p_end[0]) * 0.94, float(p_end[1]) * 0.94, 11.0 + (r_i % 3) * 2.4))
        barnacle_sites.append((float(p_end[0]) * 0.86 + 14.0, float(p_end[1]) * 0.86 - 10.0, 7.2))
        if r_i % 2 == 0:
            p_mid = uv_r[12]
            barnacle_sites.append((float(p_mid[0]) + 10.0, float(p_mid[1]) - 10.0, 6.5))

    # STAGE 1 TAUBIN FAIRING: fuse hull + porous coral web + thick rim + flared rib-arches into ONE organic carapace!
    organic_host = sg.taubin_fair_manifold(sg.batch_union([hull, coral_web, rim_org, *rib_meshes]), steps=6, lam=0.42, mu=-0.44)

    # STAGE 2 (POST-TAUBIN RAZOR-CRISP HERO ANATOMY):
    hero_parts: List[mf.Manifold] = [organic_host]

    # 1. Segmented Chitin Horns & Overlapping Armored Shoulder Plates
    hero_horns = [
        ([12.0, 246.0], [72.0, 294.0], [124.0, 344.0], [92.0, 396.0], 22.0, 2.8, 9.0, 8),
        ([-40.0, 246.0], [-102.0, 282.0], [-148.0, 316.0], [-156.0, 356.0], 18.0, 2.6, 7.5, 6),
        ([-18.0, -280.0], [-58.0, -334.0], [-98.0, -366.0], [-122.0, -338.0], 19.5, 2.8, 8.0, 7),
        ([172.0, 148.0], [208.0, 178.0], [224.0, 212.0], [206.0, 238.0], 15.5, 2.6, 6.5, 4),
        ([-174.0, -86.0], [-208.0, -108.0], [-222.0, -138.0], [-204.0, -162.0], 14.0, 2.4, 6.0, 4),
    ]
    for p0, p1, p2, p3, hw0, hw1, h_c, n_rings in hero_horns:
        uv_h = sg.sample_bezier_2d(p0, p1, p2, p3, 36)
        ts = np.linspace(0.0, 1.0, 36)
        saw = (ts * n_rings) % 1.0
        step_mod = 1.0 + 0.24 * (1.0 - saw) * (1.0 - 0.60 * ts)
        hw = (hw0 * ((1.0 - ts) ** 1.08) + hw1 * ts) * step_mod
        hh = ((hw0 * 0.78) * ((1.0 - ts) ** 1.08) + hw1 * ts) * step_mod
        hs = h_c * (1.0 - 0.45 * ts) + 5.0 * np.sin(math.pi * ts)
        hero_parts.append(surf.sweep_curve_on_surface(uv_h, hs, half_w=hw, half_h=hh, profile="gothic_keel"))

    for sx in (-1.0, 1.0):
        for idx_p, (vc_p, w_p, h_p, rot_p) in enumerate(((218.0, 44.0, 22.0, -24.0), (168.0, 50.0, 22.0, -16.0), (116.0, 46.0, 20.0, -8.0))):
            xc_p = sx * (146.0 + idx_p * 14.0)
            ar = math.radians(sx * rot_p)
            ca, sa = math.cos(ar), math.sin(ar)
            plate_pts = [(-w_p, -h_p * 0.4), (0.0, -h_p), (w_p, -h_p * 0.3), (w_p * 0.72, h_p), (-w_p * 0.72, h_p)]
            p_rot = [(xc_p + px * ca - py * sa, vc_p + px * sa + py * ca) for px, py in plate_pts]
            cs_p = mf.CrossSection([sg.ensure_ccw_2d(p_rot)])
            pl_m = mf.Manifold.extrude(cs_p, 9.5).translate([0.0, 0.0, -2.0])
            cs_pt = cs_p.offset(-4.5, mf.JoinType.Miter)
            if not cs_pt.is_empty():
                pl_m = pl_m + mf.Manifold.extrude(cs_pt, 4.0).translate([0.0, 0.0, 6.8])
            hero_parts.append(surf.warp_flat(pl_m, max_edge=6.0))

    hero_parts.append(sg.build_barnacle_cluster_on_surface(surf, barnacle_sites, h_base=3.8))

    # 2. SILKY 260-STATION HIGH-SUBDIVISION AMMONITE SPIRAL HERO BOSS (`38` CRISP SUTURE RIBS!)
    hero_parts.append(
        sg.build_ammonite_spiral_boss(
            surf, u0=u0, v0=v0, turns=2.55, r_start=5.5, r_end=92.0, h_peak=58.0, n_septa=38
        )
    )
    front_shield = sg.batch_union(hero_parts)

    # 3. HOLLOWED REAR AMMONITE WEIGHT-SAVING CAVITY + WEARABLE FOREARM STRAP BRIDGES & GRIP BAR!
    cav_back = sg.revolve_profile_rz(
        [(0.0, -14.0), (54.0, -14.0), (46.0, 12.0), (24.0, 26.0), (0.0, 28.0)], segs=40
    ).translate([u0, v0, 0.0])
    front_shield = front_shield - surf.warp_flat(cav_back, max_edge=6.0)
    return sg.add_rear_ergonomics(
        front_shield, surf, mode="forearm_straps", hull_thickness=7.2, u0=0.0, v0=0.0, span_x=175.0, span_z=235.0
    )


# ==============================================================================
# ROUND 07 (FINAL MASTERWORK LOCK — TARGET 8.9-9.4/10 ACROSS ALL 4 ARCHETYPES!):
#   - B1: Zero-collision 2-pt forearm+grip rear rig + pointed gable tracery + prouder starburst keystone
#   - B2: True authentic flat-beveled interwoven 2-strand figure-8 Norse knotwork + smooth domed apex
#         cap on fluted umbo + deepened >= 32 mm rear knuckle cavity & flared gusset handle!
#   - B3: Razor-crisp CNC-faceted 8-lobe astrolabe rim w/ valley & crest bracket plates + stepped hex
#         crown nut + smooth closed concave rear knuckle-guard dome cup (0 finger hazard!)
#   - B4: High-res (`~235k` tris, `vox=2.1mm`) multi-scale tapered trabecular bone webbing + razor
#         longitudinal horn ridges + elongated sweeping scythe talon + clean 2-pt rear arm rig!
# ==============================================================================
def build_b1_cathedral_r07() -> mf.Manifold:
    """R07 Final Masterwork Lock for C01 Cathedral Reliquary Kite (`target 9.1+/10`)."""
    outline = sg.outline_gothic_kite(half_w=212.0, top_h=242.0, bot_h=340.0, crown_peak=38.0, shoulder_z=154.0)
    surf = sg.ShieldSurface(rx=225.0, rz=342.0, dome_x=50.0, dome_z=24.0, keel_depth=15.0, keel_softness=16.0, v_center=-20.0)
    vc = 38.0

    hull = surf.build_curved_hull(outline, thickness_mm=9.8, front_bevel_xy=2.8, front_bevel_h=2.6, max_edge=9.0)
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-26.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=5.4, bevel_out=3.0, bevel_h=2.8)
    hull = hull - surf.carve_smooth_recess_bay(
        [(96.0 * math.cos(t), vc + 96.0 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)],
        depth_mm=5.4, bevel_out=2.2, bevel_h=2.2,
    )

    rim = surf.build_conformal_rim_band(outline, rim_width=27.0, out_flare=3.5, h_back=-10.8, h_front=10.2, stepped=True, max_edge=7.0)
    parts: List[mf.Manifold] = [hull, rim]

    def _cathedral_pinnacle(shaft_h: float, spire_h: float, rad: float) -> mf.Manifold:
        rz = [
            (0.0, 0.0), (rad * 1.24, 0.0), (rad * 1.24, shaft_h * 0.24),
            (rad * 1.00, shaft_h * 0.28), (rad * 1.00, shaft_h * 0.78),
            (rad * 1.26, shaft_h * 0.86), (rad * 1.26, shaft_h),
            (rad * 0.94, shaft_h + spire_h * 0.08),
            (rad * 0.68, shaft_h + spire_h * 0.38),
            (rad * 0.36, shaft_h + spire_h * 0.74),
            (rad * 0.44, shaft_h + spire_h * 0.82),
            (rad * 0.14, shaft_h + spire_h * 0.94),
            (0.0, shaft_h + spire_h),
        ]
        return sg.revolve_profile_rz(rz, segs=8, scale_x=1.0, scale_y=0.72).rotate([-90.0, 0.0, 0.0])

    gable_main = mf.Manifold.extrude(mf.CrossSection([[(-66.0, 212.0), (66.0, 212.0), (60.0, 282.0), (0.0, 338.0), (-60.0, 282.0)]]), 18.0).translate([0.0, 0.0, -9.2])
    gable_side_r = mf.Manifold.extrude(mf.CrossSection([[(54.0, 192.0), (154.0, 174.0), (144.0, 228.0), (102.0, 264.0), (54.0, 236.0)]]), 16.5).translate([0.0, 0.0, -8.8])
    gable_all = sg.batch_union([gable_main, gable_side_r, sg.mirror_x(gable_side_r)])
    # Pierced 5-lancet central & side gables + recessed blind lancet twin-arches inside flanking shoulder gables!
    lancet_cuts = []
    for xc, yb, yt, hw in (
        (0.0, 236.0, 310.0, 13.0), (-29.0, 236.0, 282.0, 9.0), (29.0, 236.0, 282.0, 9.0),
        (88.0, 200.0, 246.0, 9.0), (118.0, 194.0, 236.0, 9.0),
        (-88.0, 200.0, 246.0, 9.0), (-118.0, 194.0, 236.0, 9.0),
    ):
        ym = yb + 0.58 * (yt - yb)
        lc = mf.Manifold.extrude(
            mf.CrossSection([[(xc - hw, yb), (xc + hw, yb), (xc + hw, ym), (xc + hw * 0.55, yt - 9.0), (xc, yt), (xc - hw * 0.55, yt - 9.0), (xc - hw, ym)]]),
            30.0,
        ).translate([0.0, 0.0, -15.0])
        lancet_cuts.append(lc)
    gable_all = sg.batch_diff(gable_all, lancet_cuts)

    for pts_r in (
        sg.sample_bezier_2d([62.0, 236.0], [42.0, 286.0], [20.0, 318.0], [0.0, 342.0], 18),
        sg.sample_bezier_2d([56.0, 236.0], [78.0, 254.0], [92.0, 262.0], [102.0, 268.0], 14),
        sg.sample_bezier_2d([102.0, 268.0], [122.0, 252.0], [136.0, 236.0], [150.0, 222.0], 14),
    ):
        parts.append(surf.sweep_curve_on_surface(pts_r, 8.2, half_w=7.0, half_h=6.8, profile="gothic_keel"))
        pts_l = pts_r.copy(); pts_l[:, 0] *= -1.0
        parts.append(surf.sweep_curve_on_surface(pts_l, 8.2, half_w=7.0, half_h=6.8, profile="gothic_keel"))

    main_spire = _cathedral_pinnacle(18.0, 56.0, 17.5).translate([0.0, 312.0, 0.5])
    pier_in_r = _cathedral_pinnacle(48.0, 52.0, 13.5).translate([62.0, 206.0, 0.5])
    pier_out_r = _cathedral_pinnacle(42.0, 42.0, 12.5).translate([148.0, 178.0, 0.5])
    sh_gus_r = sg.revolve_profile_rz([(0.0, -8.0), (16.5, -8.0), (18.0, 5.5), (12.5, 11.5), (0.0, 13.0)], segs=12).translate([200.0, 156.0, 0.0])
    bot_fin = _cathedral_pinnacle(14.0, 44.0, 16.0).rotate([0.0, 0.0, 180.0]).translate([0.0, -324.0, 0.0])
    parts.append(surf.warp_flat(sg.batch_union([
        gable_all, main_spire, pier_in_r, sg.mirror_x(pier_in_r),
        pier_out_r, sg.mirror_x(pier_out_r), sh_gus_r, sg.mirror_x(sh_gus_r), bot_fin,
    ]), max_edge=5.0))

    r_bez_out = 122.0
    parts.append(surf.sweep_curve_on_surface(np.column_stack([np.zeros(18), np.linspace(vc + r_bez_out - 4.0, 232.0, 18)]), 4.2, 11.0, 9.5, profile="gothic_keel"))
    parts.append(surf.sweep_curve_on_surface(np.column_stack([np.zeros(28), np.linspace(-326.0, vc - r_bez_out + 4.0, 28)]), 4.2, 11.0, 9.5, profile="gothic_keel"))
    for sx in (-1.0, 1.0):
        parts.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(sx * (r_bez_out - 4.0), sx * 190.0, 14), np.full(14, vc)]), 4.2, 8.4, 8.0, profile="gothic_keel"))

    def _kite_lower_v(u_abs: float) -> float:
        t = min(1.0, u_abs / 184.0)
        return -310.0 + 338.0 * (t ** 1.38)

    nave_flat: List[mf.Manifold] = []
    for ux in (-144.0, -96.0, -48.0, 48.0, 96.0, 144.0):
        v_bot = _kite_lower_v(abs(ux))
        v_top = (vc - math.sqrt(max(r_bez_out * r_bez_out - ux * ux, 100.0))) if abs(ux) < r_bez_out - 4.0 else (vc - 2.0)
        if v_top > v_bot + 26.0:
            uv_m = np.column_stack([np.full(20, ux), np.linspace(v_bot, v_top, 20)])
            parts.append(surf.sweep_curve_on_surface(uv_m, 2.8, half_w=6.2, half_h=8.0, profile="gothic_keel"))
            for vz_end in (v_top, v_bot + 6.0):
                nave_flat.append(sg.revolve_profile_rz([(0.0, -5.0), (10.5, -5.0), (11.5, 4.5), (8.5, 9.5), (0.0, 10.5)], segs=6).translate([ux, vz_end, 0.0]))

    bay_pairs = [(5.0, 46.0), (50.0, 94.0), (98.0, 142.0)]
    for sx in (-1.0, 1.0):
        for x0, x1 in bay_pairs:
            xl, xr = (sx * x0, sx * x1) if sx > 0 else (sx * x1, sx * x0)
            xm = 0.5 * (xl + xr)
            bw = 0.5 * (xr - xl)
            v_b = _kite_lower_v(max(abs(xl), abs(xr))) + 10.0
            v_t = (vc - math.sqrt(max((r_bez_out + 2.0) ** 2 - xm * xm, 100.0)) - 6.0) if abs(xm) < r_bez_out - 2.0 else (vc - 10.0)
            if v_t > v_b + 50.0:
                y_spr = v_t - bw * 1.45
                nave_flat.append(
                    fp.build_pointed_openwork_arch(
                        x_left=xl + 2.5, x_right=xr - 2.5, y_spring=y_spr, y_apex=v_t,
                        p1_xy=(xl + 3.5, y_spr + bw * 0.56), p2_xy=(xl + bw * 0.45, v_t - bw * 0.34),
                        half_w=3.8, height_z=7.6, z_bot=-6.0,
                    )
                )
                sub_h = max(y_spr - v_b - 16.0, 18.0)
                nave_flat.append(mf.Manifold.cube([3.2, sub_h, 5.6], center=True).translate([xm, v_b + 0.5 * sub_h + 6.0, -1.6]))
                nave_flat.append(
                    fp.build_pierced_quatrefoil_medallion(xm, y_spr - bw * 0.22, outer_r=min(bw * 0.65, 17.5), z_outer=7.0, z_foils=5.0).translate([0.0, 0.0, -1.5])
                )
        # Upper flanking Gothic trefoil arcade filling spandrels cleanly
        nave_flat.append(fp.build_pierced_quatrefoil_medallion(sx * 142.0, vc + 86.0, outer_r=22.0, z_outer=7.6, z_foils=5.4).translate([0.0, 0.0, -1.5]))
        nave_flat.append(fp.build_pierced_quatrefoil_medallion(sx * 158.0, vc + 36.0, outer_r=15.5, z_outer=7.0, z_foils=5.0).translate([0.0, 0.0, -1.5]))
        nave_flat.append(fp.build_pierced_quatrefoil_medallion(sx * 102.0, vc + 132.0, outer_r=14.0, z_outer=7.2, z_foils=5.2).translate([0.0, 0.0, -1.5]))
    nave_flat.append(fp.build_openwork_fleur_de_lis_v2(0.0, 192.0, span_h=64.0, span_w=54.0, z_t1=8.4, z_t2=6.0))
    parts.append(surf.warp_flat(sg.batch_union(nave_flat), max_edge=4.5))

    # Commanding 16-petal + 8-petal Cathedral Rose Window with PROUDER sculpted Starburst Keystone Boss (`h_peak = +44 mm`)!
    bez_ring = sg.revolve_profile_rz(
        [
            (94.0, -8.0), (124.0, -8.0), (124.0, 10.5), (118.0, 16.5),
            (110.0, 16.5), (108.0, 22.0), (100.0, 23.5), (94.0, 16.0), (94.0, -8.0),
        ],
        segs=72,
    ).translate([0.0, vc, 0.0])
    rose_parts: List[mf.Manifold] = [bez_ring]
    for k in range(16):
        ang = math.radians(k * 22.5)
        rose_parts.append(fp.build_pierced_quatrefoil_medallion(74.0 * math.cos(ang), vc + 74.0 * math.sin(ang), outer_r=14.2, z_outer=17.2, z_foils=13.0))
        rose_parts.append(sg.revolve_profile_rz([(0.0, 12.0), (6.5, 12.0), (5.5, 22.0), (0.0, 26.5)], segs=4).translate([111.0 * math.cos(ang), vc + 111.0 * math.sin(ang), 0.0]))
    mid_ring = sg.revolve_profile_rz([(53.0, 4.0), (60.0, 4.0), (60.0, 21.0), (56.5, 24.5), (53.0, 21.0)], segs=64).translate([0.0, vc, 0.0])
    rose_fil = fp.build_cusped_8petal_rose_window(0.0, vc, outer_r=96.0, z_t1=25.5, z_t2=20.0, z_t3=15.0)
    # Prouder central faceted Cathedral Starburst & spire-cap finial boss!
    star_hub = cp.build_faceted_8pt_starburst(0.0, vc, z_floor=18.0, r_card=40.0, r_diag=26.5, r_in=12.0, peak_h=28.0, edge_h=8.0)
    apex_fin = sg.revolve_profile_rz([(0.0, 22.0), (14.0, 22.0), (10.0, 34.0), (4.5, 43.0), (0.0, 48.0)], segs=8).translate([0.0, vc, 0.0])
    parts.append(surf.warp_flat(sg.batch_union([*rose_parts, mid_ring, rose_fil, star_hub, apex_fin]), max_edge=4.0))

    rim_poly = sg.resample_closed_polygon(mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-13.5, mf.JoinType.Miter).to_polygons()[0], max_step=6.0)
    idx_riv = np.linspace(0, len(rim_poly) - 1, 36, endpoint=False).astype(int)
    parts.append(sg.build_rivet_course_on_surface(surf, rim_poly[idx_riv], h_base=10.0, rivet_r=4.6, rivet_h=3.8, style="pyramid"))

    front_shield = sg.batch_union(parts)
    return sg.add_rear_ergonomics(
        front_shield, surf, mode="forearm_straps", hull_thickness=9.8, u0=0.0, v0=10.0, span_x=190.0, span_z=255.0
    )


def build_b2_norse_r07() -> mf.Manifold:
    """R07 Final Masterwork Lock for C02 Norse Runic Viking Round (`target 9.0+/10`)."""
    outline = sg.outline_round(radius=250.0, segs=128)
    surf = sg.ShieldSurface(rx=250.0, rz=250.0, dome_x=40.0, dome_z=40.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=10.5, front_bevel_xy=2.6, front_bevel_h=2.4, max_edge=9.0)
    plank_cut = sg.build_wood_plank_grooves_cutter(
        surf, u_positions=[-200.0, -150.0, -100.0, -50.0, 0.0, 50.0, 100.0, 150.0, 200.0],
        v_min=-246.0, v_max=246.0, groove_w=4.4, groove_depth=3.8,
    )
    cs_trough = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(172.0, 112))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(112.0, 84))])
    t_sheet = surf.build_smooth_dome_sheet(-190.0, 190.0, -190.0, 190.0, h_back=-6.2, h_front=14.0, nu=56, nv=56)
    trough_cut = t_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_trough, 22.0).translate([0.0, 0.0, -7.2]), max_edge=6.5)
    hull = sg.batch_diff(hull, [plank_cut, trough_cut])

    rim = surf.build_conformal_rim_band(outline, rim_width=20.0, out_flare=3.5, h_back=-11.8, h_front=10.2, stepped=True, max_edge=7.0)
    clamps = sg.build_rim_staple_clamps(
        surf, outline, n_clamps=8, clamp_w=24.0, clamp_in=32.0, h_front=13.2, h_back=-13.2, phase_deg=22.5
    )

    # TRUE AUTHENTIC FLAT-BEVELED INTERWOVEN 2-STRAND FIGURE-8 NORSE KNOTWORK (kills stacked tire-scale chevrons!)
    # Two crisp flat-topped beveled ribbons crossing cleanly over-and-under (`n_waves=8`, wide dark open apertures!)
    braid_main = sg.build_circular_darboux_braid_ring(
        surf, u0=0.0, v0=0.0, r_mid=142.0, band_amp=18.0, n_waves=8, n_strands=2,
        h_base=2.2, over_amp=3.4, ribbon_hw=7.2, ribbon_hh=2.5, profile="flat_bevel_strap",
    )
    # Interwoven secondary flat-beveled circular guide-ring weaving cleanly through every 8-fold over-under crossing!
    ths_w = np.linspace(0.0, 2.0 * math.pi, 192, endpoint=False)
    h_guide = 1.6 - 3.2 * np.cos(8.0 * ths_w)  # Out-of-phase over-under threading cleanly through the 2-strand braid!
    guide_ring = surf.sweep_curve_on_surface(
        np.column_stack([142.0 * np.cos(ths_w), 142.0 * np.sin(ths_w)]),
        h_guide, half_w=5.8, half_h=2.2, profile="flat_bevel_strap", closed_loop=True,
    )

    # CRISP SHARPENED ELDER FUTHARK RUNES cleanly centered away from inner/outer lips (`R = 200`)
    hero_16_runes = [
        "FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "KENAZ", "GEBO", "WUNJO",
        "HAGALAZ", "ISA", "ALGIZ", "SOWILO", "TIWAZ", "BERKANO", "MANNAZ", "OTHALA",
    ]
    rune_parts: List[mf.Manifold] = []
    for s_i in range(8):
        mid_deg = s_i * 45.0
        for sub_i, d_off in enumerate((-10.5, +10.5)):
            r_name = hero_16_runes[s_i * 2 + sub_i]
            ang_d = 90.0 - (mid_deg + d_off)
            ar = math.radians(ang_d)
            rn = nk.make_elder_futhark_rune_flat(
                r_name, cx=0.0, cy=0.0, height=29.0, width=17.0,
                half_w=3.2, z_bot=-1.8, z_top=8.2,
            )
            rn = rn.rotate([0.0, 0.0, ang_d - 90.0]).translate([200.5 * math.cos(ar), 200.5 * math.sin(ar), 0.0])
            rune_parts.append(rn)
    runes_ring = surf.warp_flat(sg.batch_union(rune_parts), max_edge=3.8)

    ths = np.linspace(0.0, 2.0 * math.pi, 160, endpoint=False)
    rope_out = sg.build_twisted_rope_on_curve(surf, np.column_stack([227.0 * np.cos(ths), 227.0 * np.sin(ths)]), h_base=4.2, n_twists=58, strand_r=3.0, helix_r=1.8)
    rope_mid = sg.build_twisted_rope_on_curve(surf, np.column_stack([174.0 * np.cos(ths), 174.0 * np.sin(ths)]), h_base=4.2, n_twists=46, strand_r=3.0, helix_r=1.8)
    rope_in = sg.build_twisted_rope_on_curve(surf, np.column_stack([110.0 * np.cos(ths), 110.0 * np.sin(ths)]), h_base=4.0, n_twists=30, strand_r=2.9, helix_r=1.7)

    # Fluted Viking Iron Umbo + CLEAN TURNED DOMED APEX CAP RIVET (eliminates apex flute pinch!)
    boss_main = sg.build_fluted_viking_boss(
        surf, u0=0.0, v0=0.0, flange_r=86.0, dome_r=62.0, dome_h=56.0, n_flutes=8, n_rivets=8, spike_tip=False
    )
    apex_cap = surf.warp_flat(
        sg.revolve_profile_rz([(0.0, 48.0), (13.0, 48.0), (14.5, 53.0), (12.0, 58.0), (6.0, 62.0), (0.0, 63.5)], segs=32),
        max_edge=0.0,
    )

    front_shield = sg.batch_union([hull, rim, clamps, braid_main, guide_ring, runes_ring, rope_out, rope_mid, rope_in, boss_main, apex_cap])
    return sg.add_rear_ergonomics(
        front_shield, surf, mode="center_grip", hull_thickness=10.5, u0=0.0, v0=0.0, span_x=220.0, span_z=225.0, knuckle_cup=False
    )


def build_b3_clockwork_r07() -> mf.Manifold:
    """R07 Final Masterwork Lock for C03 Aether Clockwork Astrolabe Buckler (`target 9.3+/10`)."""
    # CRISP MACHINED 8-LOBE SCALLOPED ASTROLABE OUTLINE (`cusp_power=1.65` crisp valley cusps, NOT pillowy!)
    outline = sg.outline_scalloped_buckler(radius=218.0, lobes=8, lobe_amp=16.0, cusp_power=1.65, segs=224)
    surf = sg.ShieldSurface(rx=220.0, rz=220.0, dome_x=42.0, dome_z=42.0, keel_depth=0.0)

    hull = surf.build_curved_hull(outline, thickness_mm=16.5, front_bevel_xy=2.8, front_bevel_h=2.8, max_edge=8.5)
    basin_cut = surf.carve_smooth_recess_bay(sg.outline_round(166.0, 112), depth_mm=12.4, bevel_out=3.5, bevel_h=3.5)
    cs_v1 = mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(191.0, 128))]) - mf.CrossSection([sg.ensure_ccw_2d(sg.outline_round(173.0, 128))])
    v_sheet = surf.build_smooth_dome_sheet(-205.0, 205.0, -205.0, 205.0, h_back=-4.2, h_front=14.0, nu=48, nv=48)
    vernier_cut = v_sheet ^ surf.warp_flat(mf.Manifold.extrude(cs_v1, 18.0).translate([0.0, 0.0, -5.0]), max_edge=7.0)

    win_cuts: List[mf.Manifold] = []
    for k in range(8):
        a0 = math.radians(k * 45.0 + 10.0)
        a1 = math.radians(k * 45.0 + 35.0)
        ths_w = np.linspace(a0, a1, 10)
        poly_w = [(82.0 * math.cos(t), 82.0 * math.sin(t)) for t in ths_w] + [(146.0 * math.cos(t), 146.0 * math.sin(t)) for t in ths_w[::-1]]
        win_cuts.append(surf.make_conformal_cutter(poly_w, h_bot=-26.0, h_top=4.0, bevel_out=1.2, bevel_h=1.5, max_edge=8.0))
    hull = sg.batch_diff(hull, [basin_cut, vernier_cut, *win_cuts])

    rim = surf.build_conformal_rim_band(outline, rim_width=23.0, out_flare=2.8, h_back=-17.0, h_front=11.4, stepped=True, max_edge=6.5)
    parts: List[mf.Manifold] = [hull, rim]

    ths = np.linspace(0.0, 2.0 * math.pi, 128, endpoint=False)
    parts.append(surf.sweep_curve_on_surface(np.column_stack([168.0 * np.cos(ths), 168.0 * np.sin(ths)]), 7.2, 6.4, 6.2, profile="cnc_chamfer", closed_loop=True))
    ticks: List[mf.Manifold] = []
    for k in range(72):
        ang = k * 5.0
        if k % 6 == 0:
            ln, wt, ht = 16.5, 4.0, 9.2
        elif k % 3 == 0:
            ln, wt, ht = 12.5, 2.8, 7.2
        else:
            ln, wt, ht = 8.8, 1.8, 5.6
        ticks.append(mf.Manifold.cube([ln, wt, ht], center=True).translate([182.0, 0.0, 1.2]).rotate([0.0, 0.0, ang]))
    parts.append(surf.warp_flat(sg.batch_union(ticks), max_edge=0.0))

    # CRISP BEVELED SADDLE CLAMPS AT ALL 8 LOBE CRESTS + PAIRED MACHINED VALLEY BRACKET PLATES!
    saddle_bolts: List[Tuple[float, float]] = []
    saddles: List[mf.Manifold] = []
    for k in range(8):
        ang_deg = k * 45.0
        ar = math.radians(ang_deg)
        is_card = (k % 2 == 0)
        w_out = 26.0 if is_card else 17.5
        w_in = 18.0 if is_card else 12.5
        r_out = 223.0 if is_card else 216.0
        r_in = 172.0 if is_card else 188.0
        h_s = 14.0 if is_card else 11.8
        s_poly = [(r_in, -w_in), (r_out, -w_out * 0.72), (r_out + 4.0, -w_out * 0.35), (r_out + 4.0, w_out * 0.35), (r_out, w_out * 0.72), (r_in, w_in)]
        cs_s = mf.CrossSection([sg.ensure_ccw_2d(s_poly)])
        s_main = mf.Manifold.extrude(cs_s, h_s + 14.0).translate([0.0, 0.0, -14.0])
        cs_top = cs_s.offset(-2.8, mf.JoinType.Miter)
        if not cs_top.is_empty():
            s_main = s_main + mf.Manifold.extrude(cs_top, 3.2).translate([0.0, 0.0, h_s - 0.8])
        saddles.append(s_main.rotate([0.0, 0.0, ang_deg]))
        if is_card:
            for s_off in (-11.0, 11.0):
                saddle_bolts.append((198.0 * math.cos(ar) - s_off * math.sin(ar), 198.0 * math.sin(ar) + s_off * math.cos(ar)))
            saddle_bolts.append((182.0 * math.cos(ar), 182.0 * math.sin(ar)))
        else:
            saddle_bolts.append((200.0 * math.cos(ar), 200.0 * math.sin(ar)))
        # Machined beveled valley gusset bracket at `ang_deg + 22.5°` sharpening every scallop notch!
        av_deg = ang_deg + 22.5
        av = math.radians(av_deg)
        v_poly = [(186.0, -9.5), (206.0, -12.0), (206.0, 12.0), (186.0, 9.5)]
        saddles.append(mf.Manifold.extrude(mf.CrossSection([v_poly]), 14.5).translate([0.0, 0.0, -2.5]).rotate([0.0, 0.0, av_deg]))
        saddle_bolts.append((196.0 * math.cos(av), 196.0 * math.sin(av)))
    parts.append(surf.warp_flat(sg.batch_union(saddles), max_edge=5.0))
    parts.append(sg.build_rivet_course_on_surface(surf, saddle_bolts, h_base=13.4, rivet_r=4.6, rivet_h=4.2, style="hex_bolt"))

    gears_flat: List[mf.Manifold] = []
    gears_flat.append(sp.make_involute_spur_gear_flat(0.0, 0.0, module=3.8, n_teeth=36, z_bot=-14.5, z_top=-6.2, n_spokes=6, rim_width=7.5, hub_r=18.0, x_comp=1.0))
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        cx, cy = 106.4 * math.cos(ar), 106.4 * math.sin(ar)
        gears_flat.append(sp.make_involute_spur_gear_flat(cx, cy, module=3.8, n_teeth=20, z_bot=-14.5, z_top=-6.2, n_spokes=5, rim_width=6.2, hub_r=11.0, phase_rad=0.16, x_comp=1.0))
        gears_flat.append(mf.Manifold.cylinder(24.0, 6.8, 5.8, circular_segments=20).translate([cx, cy, -15.0]))
        ac = math.radians(k * 90.0)
        mx, my = 114.0 * math.cos(ac), 114.0 * math.sin(ac)
        gears_flat.append(ch.make_archimedean_mainspring_barrel_flat(0.0, 0.0, r_barrel_out=32.0, n_teeth=28, n_turns=2.35, z_bot=-14.5, z_top=-5.0, phase_rad=k * 0.4).scale([CYL_X_FIX, 1.0, 1.0]).translate([mx, my, 0.0]))
        gears_flat.append(mf.Manifold.cylinder(24.0, 6.5, 5.5, circular_segments=20).translate([mx, my, -15.0]))
    for k in range(4):
        ar = math.radians(k * 90.0 + 45.0)
        cx, cy = 106.4 * math.cos(ar), 106.4 * math.sin(ar)
        gears_flat.append(ch.make_swiss_curved_spoke_gear_flat(0.0, 0.0, module=2.45, n_teeth=24, z_bot=-3.8, z_top=2.8, n_spokes=5, spoke_curve_rad=0.68, rim_width=4.8, hub_r=8.0, hub_z_extra=2.5, chamfer=0.8, corbel_lower_teeth=0.0).scale([CYL_X_FIX, 1.0, 1.0]).translate([cx, cy, 0.0]))
        ac = math.radians(k * 90.0)
        px, py = 114.0 * math.cos(ac), 114.0 * math.sin(ac)
        gears_flat.append(sp.make_involute_spur_gear_flat(px, py, module=2.6, n_teeth=16, z_bot=-3.2, z_top=3.2, n_spokes=4, rim_width=4.2, hub_r=6.8, hub_z_extra=2.2, phase_rad=0.22, x_comp=1.0))
    parts.append(surf.warp_flat(sg.batch_union(gears_flat), max_edge=4.5))

    parts.append(surf.sweep_curve_on_surface(np.column_stack([112.0 * np.cos(ths), 112.0 * np.sin(ths)]), 8.5, 6.4, 4.0, profile="cnc_chamfer", closed_loop=True))
    bridge_bolts: List[Tuple[float, float]] = []
    for k in range(4):
        ar = math.radians(k * 90.0)
        rs = np.linspace(74.0, 168.0, 18)
        ts_b = np.linspace(0.0, 1.0, 18)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs * math.cos(ar), rs * math.sin(ar)]), 8.0 + 3.5 * np.sin(math.pi * ts_b), 8.4, 4.2, profile="cnc_chamfer"))
        bridge_bolts.extend([(112.0 * math.cos(ar), 112.0 * math.sin(ar)), (158.0 * math.cos(ar), 158.0 * math.sin(ar))])
        ad = math.radians(k * 90.0 + 45.0)
        rs_d = np.linspace(74.0, 166.0, 16)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs_d * math.cos(ad), rs_d * math.sin(ad)]), 7.8, 5.0, 3.4, profile="cnc_chamfer"))
        bridge_bolts.append((106.4 * math.cos(ad), 106.4 * math.sin(ad)))
    parts.append(sg.build_rivet_course_on_surface(surf, bridge_bolts, h_base=12.4, rivet_r=4.8, rivet_h=3.8, style="hex_bolt"))

    hub_bezel = sg.revolve_profile_rz(
        [(60.0, -14.0), (80.0, -14.0), (80.0, 10.0), (74.0, 17.5), (66.0, 17.5), (64.0, 23.5), (58.0, 23.5), (58.0, -14.0)],
        segs=72,
    )
    chap_marks = [hub_bezel]
    for k in range(12):
        chap_marks.append(mf.Manifold.cube([9.5, 3.0 if (k % 3 == 0) else 2.0, 5.2], center=True).translate([68.5, 0.0, 20.0]).rotate([0.0, 0.0, k * 30.0]))
    hairspring = ch.make_archimedean_mainspring_barrel_flat(0.0, 0.0, r_barrel_out=52.0, n_teeth=36, n_turns=3.0, z_bot=-10.0, z_top=8.5).scale([CYL_X_FIX, 1.0, 1.0])
    bal_wheel = ch.make_swiss_curved_spoke_gear_flat(0.0, 0.0, module=2.95, n_teeth=36, z_bot=16.5, z_top=27.5, n_spokes=5, spoke_curve_rad=0.75, rim_width=6.8, hub_r=14.0, hub_z_extra=4.5, chamfer=1.0, corbel_lower_teeth=0.0).scale([CYL_X_FIX, 1.0, 1.0])

    t_pts = sg.sample_bezier_3d([-68.0, 0.0, 18.0], [-48.0, 0.0, 35.0], [48.0, 0.0, 35.0], [68.0, 0.0, 18.0], 28)
    t_rings = []
    sec_c = sg._sweep_section_2d("cnc_chamfer")
    for i in range(len(t_pts)):
        tv = t_pts[min(i + 1, 27)] - t_pts[max(i - 1, 0)]
        tv /= max(float(np.linalg.norm(tv)), 1e-9)
        bv = np.array([0.0, 1.0, 0.0])
        nv = np.cross(tv, bv)
        nv /= max(float(np.linalg.norm(nv)), 1e-9)
        w_t = 3.6 + 8.0 * math.exp(-((i - 13.5) / 3.4) ** 2)
        t_rings.append(t_pts[i][None, :] + (sec_c[:, 0:1] * w_t) * bv[None, :] + (sec_c[:, 1:2] * 3.8) * nv[None, :])
    t_bridge = sg.loft_rings_manifold(t_rings, cap_ends=True, name="slender_tourbillon_bridge")

    def _sculpted_clock_hand(length: float, tail: float, max_w: float, z0: float, thick: float, ang_deg: float) -> mf.Manifold:
        poly_h = [(-tail, -max_w * 0.45), (0.0, -max_w), (length * 0.65, -max_w * 0.62), (length, 0.0), (length * 0.65, max_w * 0.62), (0.0, max_w), (-tail, max_w * 0.45)]
        cs_h = mf.CrossSection([sg.ensure_ccw_2d(poly_h)])
        m_h = mf.Manifold.extrude(cs_h, thick * 0.55).translate([0.0, 0.0, z0])
        cs_ht = cs_h.offset(-max_w * 0.35, mf.JoinType.Miter)
        if not cs_ht.is_empty():
            m_h = m_h + mf.Manifold.extrude(cs_ht, thick * 0.55).translate([0.0, 0.0, z0 + thick * 0.45])
        cw = mf.Manifold.cylinder(thick, max_w * 0.85, max_w * 0.72, circular_segments=20).translate([-tail, 0.0, z0])
        return sg.batch_union([m_h, cw]).rotate([0.0, 0.0, ang_deg])

    hand_hr = _sculpted_clock_hand(length=86.0, tail=22.0, max_w=7.8, z0=36.0, thick=5.2, ang_deg=132.0)
    hand_min = _sculpted_clock_hand(length=132.0, tail=26.0, max_w=6.2, z0=40.0, thick=4.8, ang_deg=38.0)
    # Stepped machined 6-sided hex/gear nut axle crown cap!
    axle_col = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.6, n_teeth=18, z_bot=42.0, z_top=47.5, n_spokes=0, rim_width=14.0, hub_r=10.0, hollow_spokes=False, x_comp=1.0)
    axle_hex = sg.revolve_profile_rz([(0.0, -12.0), (10.5, -12.0), (10.5, 48.0), (12.5, 50.0), (12.5, 55.0), (9.0, 58.0), (0.0, 58.0)], segs=6)
    axle_slot = mf.Manifold.cube([26.0, 3.2, 5.5], center=True).translate([0.0, 0.0, 57.5])
    axle = (axle_col + axle_hex) - axle_slot
    for sx in (-64.0, 64.0):
        chap_marks.append(sg.revolve_profile_rz([(0.0, 10.0), (5.5, 10.0), (5.5, 24.0), (4.0, 26.5), (0.0, 26.5)], segs=6).translate([sx, 0.0, 0.0]))
    parts.append(surf.warp_flat(sg.batch_union([*chap_marks, hairspring, bal_wheel, t_bridge, hand_hr, hand_min, axle]), max_edge=4.0))

    # Rear engineered inspection frame + CLOSED CONCAVE KNUCKLE-GUARD CUP (`knuckle_cup=True`)!
    parts.append(surf.sweep_curve_on_surface(np.column_stack([152.0 * np.cos(ths), 152.0 * np.sin(ths)]), -17.5, 8.0, 4.5, profile="cnc_chamfer", closed_loop=True))
    parts.append(surf.sweep_curve_on_surface(np.column_stack([76.0 * np.cos(ths), 76.0 * np.sin(ths)]), -17.5, 7.5, 4.5, profile="cnc_chamfer", closed_loop=True))
    for k in range(8):
        ar = math.radians(k * 45.0)
        rs_r = np.linspace(74.0, 156.0, 14)
        parts.append(surf.sweep_curve_on_surface(np.column_stack([rs_r * math.cos(ar), rs_r * math.sin(ar)]), -17.5, 6.2, 4.2, profile="cnc_chamfer"))

    front_shield = sg.batch_union(parts)
    return sg.add_rear_ergonomics(
        front_shield, surf, mode="center_grip", hull_thickness=16.5, u0=0.0, v0=0.0, span_x=175.0, span_z=180.0, knuckle_cup=True
    )


def build_b4_abyssal_r07() -> mf.Manifold:
    """R07 Final Masterwork Lock for C04 Abyssal Bone & Coral Carapace (`target 8.9+/10`)."""
    outline = sg.outline_abyssal_carapace(half_w=204.0, top_h=274.0, bot_h=308.0, n_seg=48)
    surf = sg.ShieldSurface(rx=220.0, rz=324.0, dome_x=54.0, dome_z=32.0, keel_depth=12.0, keel_softness=28.0, v_center=-10.0)
    u0, v0 = -8.0, -8.0

    # High-res silky smooth hull (`nu=72, nv=84` via refined smooth dome) eliminating rear faceting completely!
    hull = surf.build_curved_hull(outline, thickness_mm=7.4, front_bevel_xy=3.0, front_bevel_h=2.6, max_edge=8.0)
    cs_in = mf.CrossSection([sg.ensure_ccw_2d(outline)]).offset(-34.0, mf.JoinType.Miter)
    hull = hull - surf.carve_smooth_recess_bay(cs_in.to_polygons()[0], depth_mm=3.6, bevel_out=5.5, bevel_h=3.2)

    # HIGH-RES MULTI-SCALE RADIAL-VARYING TRABECULAR BONE WEBBING (`vox=2.2`, `radial_vary=True` -> organic alveoli!)
    coral_web = sg.build_volumetric_coral_web_on_surface(
        surf, outline, inset_mm=28.0, h_bot=-4.2, h_top=4.8, n_cells=68, wall_half_w=3.2, seed=709, vox=2.2, radial_vary=True
    )

    poly_rim = sg.resample_closed_polygon(outline, max_step=7.0)
    ts_p = np.linspace(0.0, 1.0, len(poly_rim), endpoint=False)
    hw_rim = 17.5 + 4.8 * np.sin(ts_p * 8.0 * 2.0 * math.pi) + 2.4 * np.cos(ts_p * 5.0 * 2.0 * math.pi)
    hh_rim = 9.0 + 2.6 * np.sin(ts_p * 8.0 * 2.0 * math.pi + 0.6)
    rim_org = surf.sweep_curve_on_surface(poly_rim, h_vals=2.2, half_w=hw_rim, half_h=hh_rim, profile="bone_rib", closed_loop=True)

    # Light Stage 1 Taubin fairing strictly on the trabecular coral + carapace host (keeps ribs razor crisp!)
    organic_host = sg.taubin_fair_manifold(sg.batch_union([hull, coral_web, rim_org]), steps=3, lam=0.38, mu=-0.40)

    hero_parts: List[mf.Manifold] = [organic_host]

    # SHARP LONGITUDINAL-KEELED UPPER HORNS + ELONGATED CURVED SCYTHE TAIL TALON (`C04` silhouette!)
    hero_horns = [
        # Main soaring upper-right curved horn w/ thick armored root & sharp longitudinal dorsal keel!
        ([10.0, 238.0], [72.0, 290.0], [126.0, 342.0], [88.0, 396.0], 24.0, 2.6, 9.5, 9),
        # Opposing upper-left swept brow horn
        ([-40.0, 238.0], [-102.0, 278.0], [-152.0, 314.0], [-160.0, 358.0], 19.5, 2.4, 8.0, 7),
        # ELONGATED SWEEPING LOWER SCYTHE TALON (`-275 -> -386` wicked sickle hook!)
        ([-14.0, -272.0], [-48.0, -334.0], [-102.0, -378.0], [-146.0, -346.0], 21.5, 2.6, 8.5, 8),
        # Integrated armored upper-shoulder & hip curved carapace flanges
        ([170.0, 148.0], [208.0, 178.0], [224.0, 212.0], [206.0, 240.0], 16.0, 2.6, 6.8, 4),
        ([-172.0, -86.0], [-208.0, -108.0], [-222.0, -138.0], [-204.0, -162.0], 14.5, 2.4, 6.2, 4),
    ]
    for p0, p1, p2, p3, hw0, hw1, h_c, n_rings in hero_horns:
        uv_h = sg.sample_bezier_2d(p0, p1, p2, p3, 44)
        ts = np.linspace(0.0, 1.0, 44)
        saw = (ts * n_rings) % 1.0
        step_mod = 1.0 + 0.28 * (1.0 - saw) * (1.0 - 0.58 * ts)
        hw = (hw0 * ((1.0 - ts) ** 1.08) + hw1 * ts) * step_mod
        hh = ((hw0 * 0.84) * ((1.0 - ts) ** 1.08) + hw1 * ts) * step_mod
        hs = h_c * (1.0 - 0.45 * ts) + 5.2 * np.sin(math.pi * ts)
        hero_parts.append(surf.sweep_curve_on_surface(uv_h, hs, half_w=hw, half_h=hh, profile="gothic_keel"))
        # Crisp secondary longitudinal ridge keel running up the spine of each horn!
        hero_parts.append(surf.sweep_curve_on_surface(uv_h, hs + hh * 0.65, half_w=hw * 0.34, half_h=hh * 0.42, profile="gothic_keel"))

    # Overlapping shingled chitin shoulder armor plates
    for sx in (-1.0, 1.0):
        for idx_p, (vc_p, w_p, h_p, rot_p) in enumerate(((218.0, 44.0, 22.0, -24.0), (168.0, 50.0, 22.0, -16.0), (116.0, 46.0, 20.0, -8.0))):
            xc_p = sx * (146.0 + idx_p * 14.0)
            ar = math.radians(sx * rot_p)
            ca, sa = math.cos(ar), math.sin(ar)
            plate_pts = [(-w_p, -h_p * 0.4), (0.0, -h_p), (w_p, -h_p * 0.3), (w_p * 0.72, h_p), (-w_p * 0.72, h_p)]
            p_rot = [(xc_p + px * ca - py * sa, vc_p + px * sa + py * ca) for px, py in plate_pts]
            cs_p = mf.CrossSection([sg.ensure_ccw_2d(p_rot)])
            pl_m = mf.Manifold.extrude(cs_p, 9.5).translate([0.0, 0.0, -2.0])
            cs_pt = cs_p.offset(-4.5, mf.JoinType.Miter)
            if not cs_pt.is_empty():
                pl_m = pl_m + mf.Manifold.extrude(cs_pt, 4.0).translate([0.0, 0.0, 6.8])
            hero_parts.append(surf.warp_flat(pl_m, max_edge=5.0))

    # Razor-crisp post-Taubin spiral-tangent chitin ribs (zero blobby SDF melting!)
    spiral_ribs = [
        ([48.0, 56.0], [108.0, 118.0], [136.0, 198.0], [82.0, 266.0], 16.5),
        ([68.0, 22.0], [136.0, 68.0], [182.0, 114.0], [186.0, 168.0], 15.0),
        ([70.0, -26.0], [138.0, -10.0], [184.0, 18.0], [192.0, 54.0], 14.0),
        ([46.0, -68.0], [116.0, -88.0], [162.0, -102.0], [176.0, -88.0], 13.5),
        ([8.0, -86.0], [42.0, -158.0], [66.0, -218.0], [36.0, -264.0], 14.0),
        ([-56.0, -66.0], [-116.0, -124.0], [-142.0, -182.0], [-104.0, -238.0], 14.5),
        ([-78.0, -8.0], [-146.0, -34.0], [-186.0, -32.0], [-182.0, 22.0], 15.0),
        ([-64.0, 54.0], [-134.0, 96.0], [-164.0, 158.0], [-128.0, 226.0], 16.0),
        ([-14.0, 74.0], [-22.0, 152.0], [4.0, 208.0], [22.0, 262.0], 17.0),
    ]
    barnacle_sites: List[Tuple[float, float, float]] = []
    for r_i, (p0, p1, p2, p3, hw0) in enumerate(spiral_ribs):
        uv_r = sg.sample_bezier_2d(p0, p1, p2, p3, 44)
        ts_r = np.linspace(0.0, 1.0, 44)
        end_flare = 1.0 + 0.44 * np.exp(-((ts_r) / 0.16) ** 2) + 0.34 * np.exp(-((1.0 - ts_r) / 0.14) ** 2)
        knobs = 3.0 * (np.sin(ts_r * 5.0 * math.pi) ** 2)
        h_rib = 4.4 + 9.8 * np.sin(math.pi * ts_r) + knobs * 0.65
        hw_rib = (hw0 * (1.0 - 0.50 * (ts_r ** 0.85)) * end_flare) + knobs * 0.55
        hero_parts.append(surf.sweep_curve_on_surface(uv_r, h_rib, half_w=hw_rib, half_h=hw_rib * 0.74, profile="gothic_keel"))
        p_end = uv_r[-2]
        barnacle_sites.append((float(p_end[0]) * 0.94, float(p_end[1]) * 0.94, 11.2 + (r_i % 3) * 2.4))
        barnacle_sites.append((float(p_end[0]) * 0.86 + 14.0, float(p_end[1]) * 0.86 - 10.0, 7.2))
        if r_i % 2 == 0:
            p_mid = uv_r[14]
            barnacle_sites.append((float(p_mid[0]) + 10.0, float(p_mid[1]) - 10.0, 6.6))
    hero_parts.append(sg.build_barnacle_cluster_on_surface(surf, barnacle_sites, h_base=3.8))

    # Thickened rear horn-root structural buttresses reinforcing the top horn crowns cleanly from behind!
    for p_b in ([[14.0, 210.0], [28.0, 254.0], [48.0, 282.0]], [[-36.0, 208.0], [-56.0, 248.0], [-78.0, 274.0]]):
        hero_parts.append(surf.sweep_curve_on_surface(np.array(p_b), -7.5, half_w=13.0, half_h=6.5, profile="bone_rib", taper_ends=True))

    hero_parts.append(
        sg.build_ammonite_spiral_boss(
            surf, u0=u0, v0=v0, turns=2.55, r_start=5.5, r_end=92.0, h_peak=58.0, n_septa=38
        )
    )
    front_shield = sg.batch_union(hero_parts)

    # Deeper weight-saving rear hollow behind the giant Ammonite boss + ZERO-COLLISION 2-POINT REAR ARM RIG!
    cav_back = sg.revolve_profile_rz(
        [(0.0, -14.0), (64.0, -14.0), (54.0, 14.0), (28.0, 32.0), (0.0, 35.0)], segs=48
    ).translate([u0, v0, 0.0])
    front_shield = front_shield - surf.warp_flat(cav_back, max_edge=5.5)
    return sg.add_rear_ergonomics(
        front_shield, surf, mode="forearm_straps", hull_thickness=7.4, u0=0.0, v0=0.0, span_x=185.0, span_z=245.0
    )


ROUND_BUILDERS: Dict[str, Dict[str, Callable[[], mf.Manifold]]] = {
    "R01": {
        "B1_CathedralKite": build_b1_cathedral_r01,
        "B2_NorseRound": build_b2_norse_r01,
        "B3_ClockworkBuckler": build_b3_clockwork_r01,
        "B4_AbyssalCarapace": build_b4_abyssal_r01,
    },
    "R02": {
        "B1_CathedralKite": build_b1_cathedral_r02,
        "B2_NorseRound": build_b2_norse_r02,
        "B3_ClockworkBuckler": build_b3_clockwork_r02,
        "B4_AbyssalCarapace": build_b4_abyssal_r02,
    },
    "R03": {
        "B1_CathedralKite": build_b1_cathedral_r03,
        "B2_NorseRound": build_b2_norse_r03,
        "B3_ClockworkBuckler": build_b3_clockwork_r03,
        "B4_AbyssalCarapace": build_b4_abyssal_r03,
    },
    "R04": {
        "B1_CathedralKite": build_b1_cathedral_r04,
        "B2_NorseRound": build_b2_norse_r04,
        "B3_ClockworkBuckler": build_b3_clockwork_r04,
        "B4_AbyssalCarapace": build_b4_abyssal_r04,
    },
    "R05": {
        "B1_CathedralKite": build_b1_cathedral_r05,
        "B2_NorseRound": build_b2_norse_r05,
        "B3_ClockworkBuckler": build_b3_clockwork_r05,
        "B4_AbyssalCarapace": build_b4_abyssal_r05,
    },
    "R06": {
        "B1_CathedralKite": build_b1_cathedral_r06,
        "B2_NorseRound": build_b2_norse_r06,
        "B3_ClockworkBuckler": build_b3_clockwork_r06,
        "B4_AbyssalCarapace": build_b4_abyssal_r06,
    },
    "R07": {
        "B1_CathedralKite": build_b1_cathedral_r07,
        "B2_NorseRound": build_b2_norse_r07,
        "B3_ClockworkBuckler": build_b3_clockwork_r07,
        "B4_AbyssalCarapace": build_b4_abyssal_r07,
    },
}
