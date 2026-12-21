#!/usr/bin/env python3
"""
7-Round Programmatic Cosplay Sword Development Engine (`dev_rounds_engine.py`)
==============================================================================
Iteratively pushes zero-Tripo programmatic sword sculpting across 7 visually-audited
rounds (`R01 -> R07`), benchmarking 4 radically contrasting sword archetypes simultaneously:
  - B1 vs C01: Gothic Cathedral Reliquary Two-Handed Greatsword (1,140 mm | architectural / pierced / twin fuller)
  - B2 vs C03: Clockwork Astrolabe Swept-Hilt Rapier            (1,045 mm | 3D space-frame cage / horology gears)
  - B3 vs C04: Shogun Imperial Kumiko & Dragon-Scale Katana     (1,020 mm | true curved sori spine / shinogi / tsuka-maki)
  - B4 vs C05: Abyssal Ossuary Bone & Coral Recurve Warblade    (1,085 mm | volumetric SDF level_set + post-Taubin)

Every round builds cleanly on the ruthless visual critique of the previous round, distilling
every breakthrough into reusable full-scale sword CAD modules for the final 10-Sword Forge!
"""

from __future__ import annotations

import math
from typing import Dict

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import clockwork_horology as ck
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import norse_knotwork as nk
from cosplaydad.cad.libs import steampunk_clockwork as sp
import sword_geometry as sg


# ==============================================================================
# ROUND 01 (BASELINE FOUNDATION): True Sword Proportions & Clean Multi-Zone Lofts
# ==============================================================================
def build_b1_cathedral_r01() -> mf.Manifold:
    """R01 Baseline for C01 Gothic Cathedral Reliquary Greatsword (~1,140 mm)."""
    # Pommel Z=0..56, Two-handed grip Z=54..294, Guard Z=294..332, Blade Z=325..1140
    pom = sg.revolve_profile_rz(
        [(0.0, 0.0), (5.5, 6.0), (19.0, 22.0), (16.5, 36.0), (20.5, 48.0), (14.5, 58.0), (0.0, 58.0)],
        segs=8, scale_x=1.08, scale_y=0.86,
    )
    grip_c = sg.SwordGripCarrier(54.0, 296.0, rx_mid=17.5, ry_mid=13.0, waist_pinch=0.14)
    grip = grip_c.build_core_manifold(n_theta=64, n_z=48, flute_count=8, flute_depth=1.1)

    pts_r = sg.sample_bezier_3d([0.0, 0.0, 312.0], [36.0, 0.0, 308.0], [78.0, 0.0, 316.0], [116.0, 0.0, 336.0], n=32)
    arm_r = sg.sweep_3d_sculpted_arm(
        pts_r, half_w=np.linspace(11.0, 4.5, 32), half_h=np.linspace(10.5, 5.0, 32),
        profile="forged_octagonal", taper_tip=True,
    )
    guard_hub = mf.Manifold.cylinder(30.0, 22.0, 22.0, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([0.0, 15.0, 312.0])
    guard = sg.batch_union([arm_r, sg.mirror_x(arm_r), guard_hub])

    def blade_prof(u: float):
        w = 32.0 * (1.0 - 0.88 * (u ** 1.38))
        ht = 8.4 * (1.0 - 0.62 * (u ** 1.12))
        fw = 0.28 if (0.08 < u < 0.72) else 0.0
        fd = 0.30 * math.sin(math.pi * (u - 0.08) / 0.64) if (0.08 < u < 0.72) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(324.0, 816.0, blade_prof, section_kind="diamond", n_steps=112)
    return sg.batch_union([pom, grip, guard, blade])


def build_b2_clockwork_rapier_r01() -> mf.Manifold:
    """R01 Baseline for C03 Clockwork Astrolabe Swept-Hilt Rapier (~1,045 mm)."""
    pom_ring = mf.Manifold.cylinder(9.0, 22.0, 22.0, circular_segments=48) - mf.Manifold.cylinder(12.0, 16.0, 16.0, circular_segments=48).translate([0.0, 0.0, -1.5])
    pom = pom_ring.rotate([90.0, 0.0, 0.0]).translate([0.0, 4.5, 24.0])
    pom_neck = sg.revolve_profile_rz([(0.0, 42.0), (14.0, 42.0), (16.0, 56.0), (0.0, 56.0)], segs=48)

    grip_c = sg.SwordGripCarrier(54.0, 198.0, rx_mid=15.0, ry_mid=13.5, waist_pinch=0.10)
    grip = grip_c.build_core_manifold(n_theta=64, n_z=48, rib_count=10, rib_depth=0.7)

    # Basic astrolabe ring + simple knuckle-bow + straight crossbar
    z_gc = 216.0
    g_ring = (mf.Manifold.cylinder(11.0, 44.0, 44.0, circular_segments=64) - mf.Manifold.cylinder(14.0, 36.0, 36.0, circular_segments=64).translate([0.0, 0.0, -1.5])).rotate([90.0, 0.0, 0.0]).translate([0.0, 5.5, z_gc])
    g_hub = mf.Manifold.cylinder(18.0, 18.0, 18.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 9.0, z_gc])
    g_bar = mf.Manifold.cube([164.0, 12.0, 10.0], center=True).translate([0.0, 0.0, z_gc])
    kb_pts = sg.sample_bezier_3d([46.0, 0.0, z_gc], [78.0, 0.0, 174.0], [72.0, 0.0, 90.0], [18.0, 0.0, 34.0], n=36)
    kb = sg.sweep_3d_sculpted_arm(kb_pts, 4.2, 4.5, profile="forged_octagonal")
    guard = sg.batch_union([g_ring, g_hub, g_bar, kb])

    def rapier_prof(u: float):
        w = 17.5 * (1.0 - 0.86 * (u ** 0.90))
        ht = 7.4 * (1.0 - 0.62 * (u ** 0.92))
        fw = 0.32 if (0.06 < u < 0.74) else 0.0
        fd = 0.28 if (0.06 < u < 0.74) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(224.0, 820.0, rapier_prof, section_kind="diamond", n_steps=112)
    return sg.batch_union([pom, pom_neck, grip, guard, blade])


def build_b3_kumiko_katana_r01() -> mf.Manifold:
    """R01 Baseline for C04 Shogun Imperial Kumiko & Dragon Katana (~1,025 mm, true sori curve!)."""
    # Slightly curved Japanese tsuka Z=0..268
    grip_c = sg.SwordGripCarrier(
        8.0, 268.0, rx_mid=18.2, ry_mid=12.4, waist_pinch=0.06,
        curve_x_fn=lambda s: 6.5 * ((1.0 - s) ** 1.6),
    )
    grip = grip_c.build_core_manifold(n_theta=64, n_z=56, rib_count=12, rib_depth=0.95)
    kashira = sg.build_oval_ferrule_collar(10.0, 18.0, 18.6, 12.8, style="japanese_fuchi", cx_offset=6.5)
    fuchi = sg.build_oval_ferrule_collar(262.0, 16.0, 19.0, 13.2, style="japanese_fuchi", cx_offset=0.0)

    # Simple flat oval tsuba baseline + basic habaki
    tsuba = mf.Manifold.cylinder(8.0, 44.0, 44.0, circular_segments=64).scale([1.0, 0.92, 1.0]).translate([0.0, 0.0, 270.0])
    habaki = sg.build_sculpted_habaki(276.0, height=32.0, x_edge=-17.5, x_spine=16.5, half_thick=7.8)

    # True arc-length curved Katana sori blade (`Z = 288..1025`)!
    us_c = np.linspace(0.0, 1.0, 120)
    # Graceful sori curve bending cleanly toward spine (+X) by 34 mm!
    z_line = 288.0 + 736.0 * us_c
    x_line = 34.0 * (us_c ** 1.85)
    cline = np.column_stack([x_line, z_line])

    def katana_prof(u: float):
        # Classic katana width taper + kissaki point sweep in final 10%
        if u < 0.88:
            w_ed = 17.5 * (1.0 - 0.24 * (u / 0.88))
            w_sp = 15.5 * (1.0 - 0.24 * (u / 0.88))
        else:
            t = (u - 0.88) / 0.12
            w_ed = 13.3 * (1.0 - 0.92 * (t ** 1.35))
            w_sp = 11.8 * (1.0 - 0.82 * (t ** 1.65))
        ht = 6.8 * (1.0 - 0.50 * (u ** 1.15))
        return -w_ed, +w_sp, +0.28 * w_sp, ht, 0.0, 0.0

    blade = sg.build_curved_spine_blade(cline, katana_prof, section_kind="katana_shinogi")
    return sg.batch_union([kashira, grip, fuchi, tsuba, habaki, blade])


def build_b4_abyssal_bone_r01() -> mf.Manifold:
    """R01 Baseline for C05 Abyssal Ossuary Bone & Coral Recurve Warblade (~1,085 mm)."""
    pom = mf.Manifold.sphere(22.0, circular_segments=28).scale([1.15, 0.85, 1.35]).translate([0.0, 0.0, 26.0])
    grip_c = sg.SwordGripCarrier(
        42.0, 268.0, rx_mid=16.5, ry_mid=13.2, waist_pinch=0.14,
        curve_x_fn=lambda s: 12.0 * np.sin(math.pi * s),
    )
    grip = grip_c.build_core_manifold(n_theta=64, n_z=56, rib_count=9, rib_depth=1.8)

    pts_l = sg.sample_bezier_3d([0.0, 0.0, 276.0], [-42.0, 0.0, 286.0], [-82.0, 0.0, 314.0], [-74.0, 0.0, 362.0], n=32)
    pts_r = sg.sample_bezier_3d([0.0, 0.0, 276.0], [40.0, 0.0, 270.0], [84.0, 0.0, 294.0], [92.0, 0.0, 342.0], n=32)
    g_l = sg.sweep_3d_sculpted_arm(pts_l, np.linspace(13.0, 3.6, 32), np.linspace(11.5, 3.2, 32), profile="round", taper_tip=True)
    g_r = sg.sweep_3d_sculpted_arm(pts_r, np.linspace(13.0, 3.6, 32), np.linspace(11.5, 3.2, 32), profile="round", taper_tip=True)
    guard = sg.batch_union([g_l, g_r])

    def recurve_prof(u: float):
        cx = 22.0 * math.sin(1.45 * math.pi * u) * (1.0 - 0.35 * u)
        w = 34.0 * (1.0 - 0.88 * (u ** 1.25)) * (1.0 + 0.16 * math.sin(math.pi * u))
        ht = 8.4 * (1.0 - 0.58 * (u ** 1.1))
        return cx - w, cx + w, cx, ht, 0.0, 0.0

    blade = sg.build_sculpted_blade(276.0, 810.0, recurve_prof, section_kind="hollow_ground", n_steps=116)
    return sg.batch_union([pom, grip, guard, blade])


# ==============================================================================
# ROUND 02: MONUMENTAL SWORD CROSSGUARD ARCHITECTURE, HERO POMMELS & TRUE CRAFT
# (Directly answers every single R01 visual critic defect across B1..B4!)
# ==============================================================================
def build_b1_cathedral_r02() -> mf.Manifold:
    """
    R02 Upgrade for C01 Cathedral Reliquary Greatsword:
      - Towering Openwork Cathedral Reliquary Spire Pommel (76 mm tall, 4 crocketed buttress ribs!)
      - Two-handed waisted fluted gothic grip + central beaded annulet + stepped cathedral ferrules
      - Monumental Gothic Bridge Crossguard (268 mm span!): upper/lower cornice beams, pierced
        pointed-lancet colonnades (3 lancets/side), stepped buttress end-blocks w/ crocket finials,
        deep octagonal reliquary hub housing an 8-petal cusped Gothic Rose Window on BOTH faces!
      - Flared Gothic ricasso chappe/langet & stepped parrying shoulders -> broad hollow-ground blade!
    """
    pom = sg.build_cathedral_spire_pommel(z_top=78.0, base_rx=24.0, base_ry=19.0, openwork=True)

    grip_c = sg.SwordGripCarrier(74.0, 304.0, rx_mid=17.4, ry_mid=13.0, waist_pinch=0.14)
    grip = grip_c.build_core_manifold(n_theta=88, n_z=64, flute_count=12, flute_depth=1.45)
    f_bot = sg.build_oval_ferrule_collar(81.0, 14.0, 18.0, 13.8, style="cathedral_stepped")
    f_mid = sg.build_oval_ferrule_collar(189.0, 11.0, 18.2, 13.8, style="beaded_molding")
    f_top = sg.build_oval_ferrule_collar(297.0, 15.0, 19.2, 14.8, style="cathedral_stepped")

    # Monumental Architectural Gothic Bridge Crossguard (Z_c = 320, span = 272 mm!)
    z_gc = 320.0
    u_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc + 14.5], [40.0, 0.0, z_gc + 13.5], [84.0, 0.0, z_gc + 16.0], [116.0, 0.0, z_gc + 21.0], n=36)
    l_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc - 14.5], [40.0, 0.0, z_gc - 13.0], [84.0, 0.0, z_gc - 10.0], [116.0, 0.0, z_gc - 2.0], n=36)
    u_beam = sg.sweep_3d_sculpted_arm(u_pts, np.linspace(5.2, 3.8, 36), np.linspace(11.0, 6.8, 36), profile="gothic_keel")
    l_beam = sg.sweep_3d_sculpted_arm(l_pts, np.linspace(5.2, 3.8, 36), np.linspace(11.0, 6.8, 36), profile="gothic_keel")

    # Pierced recessed Gothic lancet arcade web plate (3 pointed lancets per wing!)
    wing_poly = [(22.0, z_gc - 13.5), (114.0, z_gc - 2.5), (114.0, z_gc + 20.5), (22.0, z_gc + 13.5)]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 10.5).rotate([90.0, 0.0, 0.0]).translate([0.0, 5.25, 0.0])
    lancet_cuts = []
    for xc, hw, zb, zt in ((44.0, 6.8, z_gc - 8.2, z_gc + 9.5), (69.0, 6.8, z_gc - 6.0, z_gc + 11.8), (94.0, 6.0, z_gc - 3.2, z_gc + 14.5)):
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb), (xc + hw, zb + 0.52 * (zt - zb)),
            (xc + hw * 0.55, zb + 0.82 * (zt - zb)), (xc, zt),
            (xc - hw * 0.55, zb + 0.82 * (zt - zb)), (xc - hw, zb + 0.52 * (zt - zb)),
        ]
        lancet_cuts.append(sg.make_beveled_xz_cutter(arc_pts, half_depth_y=12.0, bevel_out=1.2, bevel_y=2.2))
    wing_web = sg.batch_diff(wing_web, lancet_cuts)

    # Stepped buttress terminal turret + outward fleur finial + vertical mini-spire pinnacle!
    end_cap = mf.Manifold.cube([10.5, 18.0, 29.0], center=True).translate([117.0, 0.0, z_gc + 9.5])
    fleur_tip = sg.revolve_profile_rz(
        [(0.0, 0.0), (9.0, 3.0), (5.8, 8.0), (9.5, 12.5), (3.0, 19.5), (0.0, 23.0)], segs=8, scale_x=0.85, scale_y=1.15
    ).rotate([0.0, 90.0, 0.0]).translate([119.0, 0.0, z_gc + 9.5])
    turret_pin = sg.revolve_profile_rz([(0.0, 0.0), (6.0, 0.0), (4.6, 12.0), (2.2, 22.0), (0.0, 28.0)], segs=8).translate([116.0, 0.0, z_gc + 22.0])
    wing_r = sg.batch_union([u_beam, l_beam, wing_web, end_cap, fleur_tip, turret_pin])

    # Deep Octagonal Reliquary Center Hub housing an 8-petal cusped Gothic Rose Window on BOTH ±Y faces!
    hub_shell = sg.revolve_profile_rz(
        [(0.0, -14.5), (24.0, -14.5), (28.5, -10.5), (28.5, 10.5), (24.0, 14.5), (0.0, 14.5)], segs=8
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=21.5, z_t1=6.2, z_t2=4.5, z_t3=3.2)
    rose_bilat = sg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=10.6, mirror_both_sides=True)

    # Stepped Gothic ricasso chappe/langet shielding the broad blade root!
    langet = sg.revolve_profile_rz(
        [(0.0, 336.0), (29.5, 336.0), (25.0, 352.0), (15.5, 370.0), (0.0, 378.0)],
        segs=8, scale_x=1.22, scale_y=0.58,
    )
    guard = sg.batch_union([wing_r, sg.mirror_x(wing_r), hub_shell, rose_bilat, langet])

    # Broad Hollow-Ground Cathedral Greatsword Blade w/ Flared Parrying Shoulders (`Z = 342..1148`)!
    def blade_prof(u: float):
        if u < 0.08:
            # Stepped fortified ricasso flaring into crisp parrying shoulders!
            w = 27.5 + 8.5 * ((u / 0.08) ** 2.2)
        else:
            t = (u - 0.08) / 0.92
            w = 35.5 * (1.0 - 0.90 * (t ** 1.32))
        ht = 9.2 * (1.0 - 0.64 * (u ** 1.08))
        fw = 0.30 if (0.10 < u < 0.76) else 0.0
        fd = 0.38 * (math.sin(math.pi * (u - 0.10) / 0.66) ** 0.65) if (0.10 < u < 0.76) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(342.0, 806.0, blade_prof, section_kind="hollow_ground", n_steps=124, hollow_k=0.44)
    return sg.batch_union([pom, grip, f_bot, f_mid, f_top, guard, blade])


def build_b2_clockwork_rapier_r02() -> mf.Manifold:
    """
    R02 Upgrade for C03 Clockwork Astrolabe Swept-Hilt Rapier:
      - High-Res 3D Openwork Gyroscope Armillary Sphere Pommel w/ Internal Involute Gear!
      - Tapered spiral-fluted rapier grip w/ stepped CNC brass ferrules (kills Michelin-Man rings!)
      - TRUE 3D MULTI-BAR SWEPT-HILT ASTROLABE GUARD (~104 mm 3D Y-depth cupping the hand!):
          * Double-beveled circular Astrolabe housing + planetary involute spur gear + twin satellites
          * 3D-bowed swept knuckle-bow curving cleanly out in +X/+Y into the pommel neck
          * Twin 3D-bowed oval side-rings cupping ±Y + pas d'ane finger rings cradling a geared ricasso!
          * Tapered scrolled S-quillons with turned watch-crown finials!
      - Slender hexagonal triple-fuller needle rapier blade (`Z = 248..1055`)!
    """
    pom = sg.build_armillary_sphere_pommel(z_center=34.0, outer_r=25.0, z_neck_top=70.0)

    grip_c = sg.SwordGripCarrier(68.0, 206.0, rx_mid=14.8, ry_mid=13.2, waist_pinch=0.16)
    grip = grip_c.build_core_manifold(n_theta=96, n_z=64, flute_count=12, flute_depth=1.05, flute_twist_deg=240.0)
    f_bot = sg.build_oval_ferrule_collar(75.0, 14.0, 16.0, 14.5, style="cnc_chamfer")
    f_top = sg.build_oval_ferrule_collar(199.0, 15.0, 16.8, 15.2, style="cnc_chamfer")

    # TRUE 3D Swept-Hilt Astrolabe Guard (`Z_gc = 226`)
    z_gc = 226.0
    ths = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    pts_outer = np.column_stack([42.0 * np.cos(ths), np.zeros(96), z_gc + 42.0 * np.sin(ths)])
    outer_bezel = sg.sweep_3d_sculpted_arm(pts_outer, 4.6, 6.2, profile="cnc_hex", closed_loop=True)
    pts_inner = np.column_stack([31.0 * np.cos(ths), np.zeros(96), z_gc + 31.0 * np.sin(ths)])
    inner_bezel = sg.sweep_3d_sculpted_arm(pts_inner, 2.2, 4.0, profile="cnc_hex", closed_loop=True)

    # Planetary Involute Spur Gear + twin flanking satellite gears inside astrolabe!
    main_gear = sg.build_involute_gear_xz(0.0, z_gc, module=2.15, n_teeth=20, half_thick_y=4.4, n_spokes=6, rim_width=3.2, hub_r=6.8)
    sat_r = sg.build_involute_gear_xz(29.5, z_gc, module=1.45, n_teeth=12, half_thick_y=3.6, n_spokes=4, rim_width=2.2, hub_r=3.8)
    spine_z = mf.Manifold.cube([10.5, 4.4, 86.0], center=True).translate([0.0, 0.0, z_gc])

    # S-Scrolled Quillons sweeping outward to ±112 mm with turned watch-crown finials!
    q_pts_r = sg.sample_bezier_3d([38.0, 0.0, z_gc], [66.0, 0.0, z_gc + 2.0], [92.0, 0.0, z_gc + 14.0], [108.0, 0.0, z_gc + 28.0], 28)
    q_pts_l = sg.sample_bezier_3d([-38.0, 0.0, z_gc], [-66.0, 0.0, z_gc - 2.0], [-92.0, 0.0, z_gc - 14.0], [-108.0, 0.0, z_gc - 28.0], 28)
    q_r = sg.sweep_3d_sculpted_arm(q_pts_r, np.linspace(5.2, 2.8, 28), np.linspace(5.4, 3.0, 28), profile="cnc_hex")
    q_l = sg.sweep_3d_sculpted_arm(q_pts_l, np.linspace(5.2, 2.8, 28), np.linspace(5.4, 3.0, 28), profile="cnc_hex")
    q_cap_r = sg.revolve_profile_rz([(0.0, 0.0), (4.5, 2.0), (7.5, 6.0), (5.2, 10.5), (0.0, 14.0)], segs=24).rotate([0.0, 42.0, 0.0]).translate([106.0, 0.0, z_gc + 26.0])
    q_cap_l = sg.revolve_profile_rz([(0.0, 0.0), (4.5, 2.0), (7.5, 6.0), (5.2, 10.5), (0.0, 14.0)], segs=24).rotate([0.0, -138.0, 0.0]).translate([-106.0, 0.0, z_gc - 26.0])

    # Sweeping 3D Knuckle-Bow curving from +X quillon smoothly into pommel neck (`Z = 60`)!
    kb_pts = sg.sample_bezier_3d([46.0, 0.0, z_gc], [94.0, 6.0, 184.0], [88.0, 4.0, 102.0], [16.0, 0.0, 62.0], 48)
    kb = sg.sweep_3d_sculpted_arm(kb_pts, np.linspace(4.2, 3.4, 48), np.linspace(5.2, 4.2, 48), profile="gothic_keel")

    # TRUE 3D-BOWED SWEPT-HILT SIDE RINGS (curving boldly outward in ±Y by 46 mm to cup the hand!)
    t_sr = np.linspace(0.0, math.pi, 44)
    # Primary sweeping outer 3D hand-cup ring on +Y side (and mirrored smaller counter-guard on -Y!)
    sr1_pts = np.column_stack([
        -38.0 * np.cos(t_sr) + 18.0 * np.sin(t_sr),
        +48.0 * np.sin(t_sr),
        z_gc - 12.0 + 26.0 * np.cos(t_sr) * 0.45 + 14.0 * np.sin(t_sr),
    ])
    sr2_pts = np.column_stack([
        +12.0 + 58.0 * np.sin(t_sr),
        +38.0 * np.sin(t_sr),
        120.0 + 104.0 * (t_sr / math.pi),
    ])
    sr_back = np.column_stack([
        -34.0 * np.cos(t_sr),
        -32.0 * np.sin(t_sr),
        z_gc - 4.0 + 10.0 * np.sin(t_sr),
    ])
    swept_bars = [
        sg.sweep_3d_sculpted_arm(sr1_pts, 3.4, 4.2, profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(sr2_pts, 3.0, 3.8, profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(sr_back, 3.0, 3.6, profile="gothic_keel"),
    ]

    # Pas d'ane twin finger-guard arches flanking the geared ricasso (`Z = 226..278`)!
    pda_pts = sg.sample_bezier_3d([16.0, 0.0, z_gc + 4.0], [34.0, 4.0, z_gc + 24.0], [32.0, 4.0, z_gc + 50.0], [11.0, 0.0, z_gc + 56.0], 28)
    pda_r = sg.sweep_3d_sculpted_arm(pda_pts, 2.8, 3.6, profile="cnc_hex")

    # Stepped geared ricasso collar bridging hub -> slender rapier blade
    ric_col = sg.revolve_profile_rz([(0.0, 260.0), (16.5, 260.0), (19.0, 272.0), (15.5, 286.0), (12.0, 294.0), (0.0, 294.0)], segs=36, scale_x=1.22, scale_y=0.72)

    guard = sg.batch_union([
        outer_bezel, inner_bezel, main_gear, sat_r, sg.mirror_x(sat_r), spine_z,
        q_r, q_l, q_cap_r, q_cap_l, kb, *swept_bars, pda_r, sg.mirror_x(pda_r), ric_col,
    ])

    def rapier_prof(u: float):
        if u < 0.06:
            w = 18.0
        else:
            t = (u - 0.06) / 0.94
            w = 17.5 * (1.0 - 0.87 * (t ** 0.95))
        ht = 7.6 * (1.0 - 0.62 * (u ** 0.94))
        fw = 0.42 if (0.06 < u < 0.72) else 0.0
        fd = 0.34 * math.sin(math.pi * (u - 0.06) / 0.66) if (0.06 < u < 0.72) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(262.0, 792.0, rapier_prof, section_kind="triple_fuller_rapier", n_steps=124)
    return sg.batch_union([pom, grip, f_bot, f_top, guard, blade])


def build_b3_kumiko_katana_r02() -> mf.Manifold:
    """
    R02 Upgrade for C04 Shogun Imperial Kumiko & Dragon Katana:
      - Authentic Pierced Japanese `Asanoha` Kumiko Tsuba (96x88 mm open lattice + mimi rim + seppa!)
      - Authentic 3D Diamond `Tsuka-Maki` Ito-Wrap Curved Oval Grip over pebble `samegawa` + `menuki`!
      - Matched stepped Japanese `fuchi` & `kashira` caps + sculpted tapered `habaki`!
      - True Curved `sori` Katana blade w/ `shinogi` ridge, recessed `bo-hi` blood groove & crisp `kissaki`!
    """
    grip_c = sg.SwordGripCarrier(
        10.0, 274.0, rx_mid=18.2, ry_mid=12.4, waist_pinch=0.07,
        curve_x_fn=lambda s: 7.5 * ((1.0 - s) ** 1.65),
    )
    grip = sg.build_tsuka_maki_grip(grip_c, n_diamonds=13, tape_w=5.6, tape_thk=2.6, add_menuki=True)
    kashira = sg.build_oval_ferrule_collar(11.0, 20.0, 19.0, 13.2, style="japanese_fuchi", cx_offset=7.5)
    fuchi = sg.build_oval_ferrule_collar(266.0, 18.0, 19.6, 13.6, style="japanese_fuchi", cx_offset=0.0)

    tsuba = sg.build_kumiko_tsuba(z_center=279.0, outer_rx=48.0, outer_ry=44.0, thick_z=8.8, n_petals=8, style="asanoha")
    habaki = sg.build_sculpted_habaki(284.0, height=34.0, x_edge=-18.5, x_spine=17.5, half_thick=8.2)

    # True arc-length curved Katana sori blade (`Z = 294..1030`) with recessed bo-hi fuller & yokote kissaki!
    us_c = np.linspace(0.0, 1.0, 136)
    z_line = 294.0 + 736.0 * us_c
    x_line = 38.0 * (us_c ** 1.85)
    cline = np.column_stack([x_line, z_line])

    def katana_prof(u: float):
        if u < 0.87:
            w_ed = 18.2 * (1.0 - 0.22 * (u / 0.87))
            w_sp = 16.0 * (1.0 - 0.22 * (u / 0.87))
        else:
            # Crisp Japanese yokote -> fukura curved kissaki point!
            t = (u - 0.87) / 0.13
            w_ed = 14.2 * (1.0 - 0.92 * (t ** 1.32))
            w_sp = 12.5 * (1.0 - 0.84 * (t ** 1.85))
        ht = 7.2 * (1.0 - 0.48 * (u ** 1.12))
        # Authentic recessed Japanese bo-hi blood groove stopping cleanly right before yokote!
        fw = 0.24 if (0.04 < u < 0.83) else 0.0
        fd = 0.44 * (math.sin(math.pi * (u - 0.04) / 0.79) ** 0.32) if (0.04 < u < 0.83) else 0.0
        return -w_ed, +w_sp, +0.26 * w_sp, ht, fw, fd

    blade = sg.build_curved_spine_blade(cline, katana_prof, section_kind="katana_shinogi")
    return sg.batch_union([kashira, grip, fuchi, tsuba, habaki, blade])


def build_b4_abyssal_bone_r02() -> mf.Manifold:
    """
    R02 Upgrade for C05 Abyssal Ossuary Bone & Coral Recurve Warblade:
      - Volumetric SDF `smax` Smooth-Webbed Bone Skeleton Hilt + Fenestrated Ribcage Crossguard
        framing 2 LARGE OPEN MARROW WINDOWS + curved tail-vertebra claw pommel!
      - Post-Taubin razor curved bone horns + stacked anatomical vertebral dorsal processes on grip!
      - Aggressive Graduated Dorsal Bone-Rib Spine Serrations marching along the heavy recurve blade
        + deep hollow-ground fuller & 2 beveled marrow fenestrations!
    """
    curves = []
    s_g = np.linspace(0.0, 1.0, 48)
    z_g = 48.0 + s_g * 224.0
    cx_g = 9.0 * np.sin(math.pi * s_g) + 4.0 * (1.0 - s_g)
    r_g = 12.8 + 2.8 * np.cos(14.0 * math.pi * s_g) + 2.4 * ((2.0 * s_g - 1.0) ** 2)
    curves.append((np.column_stack([cx_g, np.zeros_like(z_g), z_g]), r_g))

    # Commanding hooked bone-claw pommel root (`Z = 8..56`)
    p_m = sg.sample_bezier_3d([4.0, 0.0, 56.0], [-4.0, 0.0, 34.0], [-24.0, 0.0, 18.0], [-48.0, 0.0, 8.0], 16)
    curves.append((p_m, np.linspace(14.5, 5.4, 16)))

    # Fenestrated Jaw/Ribcage Crossguard enclosing 2 large clean open marrow windows (`Z = 248..348`)!
    g_r_top = sg.sample_bezier_3d([6.0, 0.0, 286.0], [42.0, 0.0, 296.0], [74.0, 0.0, 322.0], [92.0, 0.0, 352.0], 16)
    g_r_bot = sg.sample_bezier_3d([8.0, 0.0, 250.0], [44.0, 0.0, 260.0], [72.0, 0.0, 284.0], [82.0, 0.0, 318.0], 16)
    g_l_top = sg.sample_bezier_3d([-6.0, 0.0, 282.0], [-40.0, 0.0, 278.0], [-72.0, 0.0, 288.0], [-88.0, 0.0, 312.0], 16)
    g_l_bot = sg.sample_bezier_3d([-8.0, 0.0, 250.0], [-38.0, 0.0, 252.0], [-64.0, 0.0, 264.0], [-76.0, 0.0, 286.0], 16)
    g_hub = np.array([[-16.0, 0.0, 276.0], [0.0, 0.0, 282.0], [16.0, 0.0, 288.0]])
    curves.extend([
        (g_r_top, np.linspace(15.5, 6.2, 16)),
        (g_r_bot, np.linspace(10.0, 5.8, 16)),
        (g_l_top, np.linspace(15.0, 6.0, 16)),
        (g_l_bot, np.linspace(9.5, 5.6, 16)),
        (g_hub, np.array([17.0, 19.5, 17.5])),
    ])

    windows = [(48.0, 0.0, 285.0, 10.5, 28.0, 13.5), (-44.0, 0.0, 272.0, 9.5, 28.0, 10.5)]
    organic_core = sg.build_smax_organic_skeleton(
        curves, blend_k=8.5, pores_xyzr=windows, pore_k=2.4,
        flute_amp=0.0, edge_length=1.65, taubin_steps=12, max_tris=120_000,
    )

    # Post-Taubin Razor Bone Horns, Vertebral Processes & Blade-Root Rib Clasps!
    crisp_parts: list[mf.Manifold] = []
    horn_specs = [
        (sg.sample_bezier_3d([68.0, 0.0, 314.0], [96.0, 0.0, 344.0], [108.0, 0.0, 382.0], [96.0, 0.0, 418.0], 26), 8.2, 0.85),
        (sg.sample_bezier_3d([74.0, 0.0, 298.0], [102.0, 0.0, 312.0], [118.0, 0.0, 330.0], [126.0, 0.0, 352.0], 20), 5.6, 0.85),
        (sg.sample_bezier_3d([-70.0, 0.0, 286.0], [-94.0, 0.0, 304.0], [-108.0, 0.0, 330.0], [-102.0, 0.0, 362.0], 24), 7.8, 0.85),
        # Hooked fang pommel extension (`Z = 0..20`)
        (sg.sample_bezier_3d([-24.0, 0.0, 18.0], [-46.0, 0.0, 10.0], [-66.0, 0.0, 4.0], [-82.0, 0.0, 12.0], 24), 7.4, 0.90),
    ]
    for pts_h, r0, r1 in horn_specs:
        nh = len(pts_h)
        crisp_parts.append(sg.sweep_3d_sculpted_arm(pts_h, np.linspace(r0, r1, nh), np.linspace(r0 * 0.90, r1, nh), profile="gothic_keel"))

    # 7 protruding anatomical vertebral spinous crests along the grip!
    for k in range(7):
        sk = 0.12 + k * 0.13
        zk = 48.0 + sk * 224.0
        cxk = 9.0 * math.sin(math.pi * sk) + 4.0 * (1.0 - sk)
        vp = sg.sample_bezier_3d([cxk + 7.0, 0.0, zk - 7.0], [cxk + 18.5, 0.0, zk - 1.0], [cxk + 23.0, 0.0, zk + 5.0], [cxk + 15.0, 0.0, zk + 12.0], 16)
        crisp_parts.append(sg.sweep_3d_sculpted_arm(vp, np.linspace(4.4, 0.9, 16), np.linspace(5.4, 1.0, 16), profile="gothic_keel"))

    # Sweeping Recurve Warblade (`Z = 278..1094`) + 10 Graduated Dorsal Bone-Rib Spine Serrations!
    z_bl0, bl_len = 278.0, 816.0

    def _cx_w(u: float):
        cx = 26.0 * math.sin(1.22 * math.pi * u) - 18.0 * (u ** 1.85)
        w = 38.0 * (1.0 - 0.88 * (u ** 1.24)) * (1.0 + 0.16 * math.sin(math.pi * u))
        return cx, w

    def bone_blade_prof(u: float):
        cx, w = _cx_w(u)
        ht = 9.6 * (1.0 - 0.58 * (u ** 1.06))
        fw = 0.34 if (0.08 < u < 0.82) else 0.0
        fd = 0.48 * (math.sin(math.pi * (u - 0.08) / 0.74) ** 0.55) if (0.08 < u < 0.82) else 0.0
        return cx - w, cx + w, cx + 0.24 * w, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, bone_blade_prof, section_kind="hollow_ground", n_steps=136, hollow_k=0.46)

    # 10 Graduated Upward-Sweeping Dorsal Bone-Rib Thorns marching along the blade spine!
    for idx_t, u_t in enumerate(np.linspace(0.11, 0.68, 10)):
        sc = 1.25 - 0.075 * idx_t
        cx_t, w_t = _cx_w(float(u_t))
        z_t = z_bl0 + float(u_t) * bl_len
        x_root = cx_t + w_t * 0.66
        t_pts = sg.sample_bezier_3d(
            [x_root - 5.0, 0.0, z_t - 6.0 * sc],
            [x_root + 10.0 * sc, 0.0, z_t + 4.0 * sc],
            [x_root + 20.0 * sc, 0.0, z_t + 14.0 * sc],
            [x_root + 25.0 * sc, 0.0, z_t + 28.0 * sc],
            18,
        )
        crisp_parts.append(sg.sweep_3d_sculpted_arm(t_pts, np.linspace(5.2 * sc, 0.75, 18), np.linspace(4.2 * sc, 0.75, 18), profile="gothic_keel"))

    # 2 Beveled Marrow Fenestration Cutouts in the broad lower blade forte!
    fen_cuts = []
    for u_f, dz_f, hw_f in ((0.18, 32.0, 6.2), (0.31, 24.0, 4.6)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.08 * wf
        poly_f = [(xc, zf - dz_f), (xc + hw_f, zf - 0.25 * dz_f), (xc + hw_f * 0.72, zf + 0.45 * dz_f),
                  (xc, zf + dz_f), (xc - hw_f * 0.72, zf + 0.45 * dz_f), (xc - hw_f, zf - 0.25 * dz_f)]
        fen_cuts.append(sg.make_beveled_xz_cutter(poly_f, half_depth_y=16.0, bevel_out=1.5, bevel_y=1.8))
    blade = sg.batch_diff(blade, fen_cuts)

    return sg.batch_union([organic_core, *crisp_parts, blade])


# ==============================================================================
# ROUND 03: EMBERCORE GRIP MASTERY, SWEPT ARCHED GUARDS & ANTI-METABALL OSTEOLOGY
# (Directly crushes every single R02 visual critic defect across B1..B4!)
# ==============================================================================
def build_b1_cathedral_r03() -> mf.Manifold:
    """
    R03 Major Upgrade for C01 Cathedral Reliquary Greatsword:
      - Kills ruler-straight Lego guard + traffic-cone spikes -> Sweeping Compound Gothic Arch
        Crossguard w/ dramatic lower flying-buttress under-struts bracing down to the upper grip
        ferrule, flared sculpted cathedral trefoil quillon finials, & deep recessed 3-tier rose hub!
      - Kills anemic narrow blade -> Broad authoritative greatsword (+30% wider, `86 mm` base!),
        late taper (`u > 0.80`), stepped Gothic arched rain-guard collar, & crisp deep fuller!
      - Kills dowel grip & cramped pommel -> Beefed-up Clustered Gothic Colonnette two-handed grip
        (`build_clustered_colonnette_grip`) + monumental `96 mm` Openwork Cathedral Lantern Pommel!
    """
    # 1. Monumental 96 mm Tall Openwork Cathedral Reliquary Spire Pommel (`Z = 0..96`)!
    pom = sg.build_cathedral_spire_pommel(z_top=96.0, base_rx=28.5, base_ry=22.5, openwork=True)

    # 2. Beefed-Up Two-Handed Clustered Cathedral Colonnette Grip (`Z = 90..318`, `rx = 20.5 mm`!)
    grip_c = sg.SwordGripCarrier(90.0, 318.0, rx_mid=20.4, ry_mid=15.4, waist_pinch=0.14)
    grip = sg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=3.1, twist_deg=0.0, n_annulets=1)
    f_bot = sg.build_oval_ferrule_collar(98.0, 16.0, 21.8, 16.8, style="cathedral_stepped")
    f_top = sg.build_oval_ferrule_collar(310.0, 17.0, 22.8, 17.6, style="cathedral_stepped")

    # 3. Sweeping Compound-Arch Gothic Flying-Buttress Crossguard (`Z_c = 336`, `span = 310 mm`!)
    z_gc = 336.0
    # Gracefully arched gull-wing upper & lower cornice rails sweeping upward toward blade!
    u_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc + 17.0], [42.0, 0.0, z_gc + 12.0], [92.0, 0.0, z_gc + 24.0], [132.0, 0.0, z_gc + 46.0], n=40)
    l_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc - 17.0], [42.0, 0.0, z_gc - 14.0], [94.0, 0.0, z_gc + 2.0], [134.0, 0.0, z_gc + 24.0], n=40)
    u_beam = sg.sweep_3d_sculpted_arm(u_pts, np.linspace(5.6, 3.6, 40), np.linspace(12.2, 6.8, 40), profile="gothic_keel")
    l_beam = sg.sweep_3d_sculpted_arm(l_pts, np.linspace(5.6, 3.6, 40), np.linspace(12.2, 6.8, 40), profile="gothic_keel")

    # Sweeping LOWER FLYING-BUTTRESS STRUT bracing from upper grip ferrule (`Z = 286`) out to mid-wing (`X = 76`)!
    fb_pts = sg.sample_bezier_3d([16.0, 0.0, 286.0], [34.0, 0.0, 294.0], [58.0, 0.0, 306.0], [78.0, 0.0, z_gc - 5.0], n=28)
    fb_strut = sg.sweep_3d_sculpted_arm(fb_pts, np.linspace(4.2, 2.8, 28), np.linspace(7.2, 4.8, 28), profile="gothic_keel")

    # Curved arched pierced lancet web plate spanning between curved upper & lower rails!
    # Sample exact inner boundary polygon following u_pts & l_pts cleanly!
    poly_w = [(float(p[0]), float(p[2])) for p in l_pts[6:]] + [(float(p[0]), float(p[2])) for p in u_pts[6:][::-1]]
    wing_web = mf.Manifold.extrude(mf.CrossSection([poly_w]), 10.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 5.1, 0.0])
    lancet_cuts = []
    for idx_l in (13, 21, 29):
        p_lo = l_pts[idx_l]
        p_hi = u_pts[idx_l]
        xc = 0.5 * (float(p_lo[0]) + float(p_hi[0]))
        zb = float(p_lo[2]) + 4.2
        zt = float(p_hi[2]) - 3.6
        hw = 7.4 if idx_l < 25 else 5.8
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb), (xc + hw, zb + 0.50 * (zt - zb)),
            (xc + hw * 0.55, zb + 0.80 * (zt - zb)), (xc, zt),
            (xc - hw * 0.55, zb + 0.80 * (zt - zb)), (xc - hw, zb + 0.50 * (zt - zb)),
        ]
        lancet_cuts.append(sg.make_beveled_xz_cutter(arc_pts, half_depth_y=12.0, bevel_out=1.4, bevel_y=2.2))
    wing_web = sg.batch_diff(wing_web, lancet_cuts)

    # Flared Sculpted Gothic Quillon Finial (sweeping tangentially outward along wing angle — NO traffic cones!)
    fin_main = sg.sample_bezier_3d([128.0, 0.0, z_gc + 35.0], [142.0, 0.0, z_gc + 43.0], [150.0, 0.0, z_gc + 52.0], [156.0, 0.0, z_gc + 62.0], 18)
    fin_up = sg.sample_bezier_3d([124.0, 0.0, z_gc + 42.0], [130.0, 0.0, z_gc + 54.0], [128.0, 0.0, z_gc + 66.0], [122.0, 0.0, z_gc + 74.0], 16)
    fin_dn = sg.sample_bezier_3d([126.0, 0.0, z_gc + 24.0], [138.0, 0.0, z_gc + 20.0], [146.0, 0.0, z_gc + 14.0], [150.0, 0.0, z_gc + 6.0], 16)
    quillon_fleur = sg.batch_union([
        sg.sweep_3d_sculpted_arm(fin_main, np.linspace(7.8, 0.9, 18), np.linspace(8.2, 0.9, 18), profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(fin_up, np.linspace(4.6, 0.8, 16), np.linspace(5.2, 0.8, 16), profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(fin_dn, np.linspace(4.6, 0.8, 16), np.linspace(5.2, 0.8, 16), profile="gothic_keel"),
    ])
    wing_r = sg.batch_union([u_beam, l_beam, fb_strut, wing_web, quillon_fleur])

    # Deep Stepped Octagonal Reliquary Center Hub w/ Recessed Cavity + Proud 3-Tier 8-Petal Rose Window!
    hub_shell = sg.revolve_profile_rz(
        [(0.0, -17.5), (27.0, -17.5), (32.5, -13.0), (32.5, 13.0), (27.0, 17.5), (0.0, 17.5)], segs=8
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    # Carve recessed shadow cavity inside BOTH hub faces so the 3-tier rose window floats with dramatic relief!
    rec_cav = mf.Manifold.cylinder(6.5, 24.0, 22.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 18.0, z_gc])
    hub_shell = sg.batch_diff(hub_shell, [rec_cav, sg.mirror_y(rec_cav)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=23.5, z_t1=7.5, z_t2=5.4, z_t3=3.8)
    rose_bilat = sg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=11.4, mirror_both_sides=True)

    # Sculpted Arched Gothic Rain-Guard Collar / Stepped Chappe wrapping the broad blade root (`Z = 352..406`)!
    chappe_poly = [(-45.0, 348.0), (45.0, 348.0), (42.0, 368.0), (24.0, 396.0), (0.0, 412.0), (-24.0, 396.0), (-42.0, 368.0)]
    chappe = sg.make_beveled_xz_cutter(chappe_poly, half_depth_y=14.0, bevel_out=-3.2, bevel_y=9.8)
    guard = sg.batch_union([wing_r, sg.mirror_x(wing_r), hub_shell, rose_bilat, chappe])

    # 4. Broad Authoritative Cathedral Greatsword Blade (`86 mm` wide forte, late taper `u > 0.78`, deep crisp fuller!)
    def blade_prof(u: float):
        if u < 0.09:
            # Stepped broad cathedral ricasso flaring cleanly into parrying shoulders!
            w = 38.5 + 5.5 * ((u / 0.09) ** 2.0)
        elif u < 0.78:
            # Authoritative slow medieval taper (stays broad & imposing across 78% of blade!)
            t = (u - 0.09) / 0.69
            w = 44.0 * (1.0 - 0.34 * (t ** 1.08))
        else:
            # Crisp late spear-point diamond convergence in final 22%!
            t = (u - 0.78) / 0.22
            w = 29.0 * (1.0 - 0.94 * (t ** 1.24))
        ht = 10.6 * (1.0 - 0.58 * (u ** 1.12))
        fw = 0.32 if (0.08 < u < 0.76) else 0.0
        fd = 0.44 * (math.sin(math.pi * (u - 0.08) / 0.68) ** 0.48) if (0.08 < u < 0.76) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(354.0, 816.0, blade_prof, section_kind="hollow_ground", n_steps=136, hollow_k=0.46)
    return sg.batch_union([pom, grip, f_bot, f_top, guard, blade])


def build_b2_clockwork_rapier_r03() -> mf.Manifold:
    """
    R03 Major Upgrade for C03 Clockwork Astrolabe Swept-Hilt Rapier:
      - Enlarged +35% 3D Armillary Sphere Pommel (`outer_r = 32 mm`) w/ sharp cardinal finials!
      - Kills chunky licorice grip -> Sleek waisted fine-wire spiral-wrapped rapier grip + Breguet coin-edge ferrules!
      - Kills kinked wire-tube guard -> Variable-width chamfered forged ribbon knuckle-bow & S-quillons
        merging tangentially into BOTH top guard hub AND lower pommel turret!
      - Dedicated Bolted Horological Ricasso Yoke separating blade shoulders cleanly from the recessed
        multi-plane (`Y = ±3..9 mm`) Swiss curved-spoke Astrolabe gear cavity + 3D tourbillon bridge!
    """
    # 1. Enlarged Monumental 3D Gyroscope Armillary Sphere Pommel w/ Cardinal Finials (`Z = 0..84`)!
    pom_core = sg.build_armillary_sphere_pommel(z_center=40.0, outer_r=31.0, z_neck_top=84.0)
    # 4 crisp cardinal astrolabe compass spikes radiating off the pommel sphere!
    card_spikes = []
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        ar = math.radians(ang_deg)
        sp_p = sg.revolve_profile_rz([(0.0, 28.0), (4.8, 28.0), (2.4, 36.0), (0.0, 42.0)], segs=8)
        card_spikes.append(sp_p.rotate([0.0, 90.0, ang_deg]).translate([0.0, 0.0, 40.0]))
    pom = sg.batch_union([pom_core, *card_spikes])

    # 2. Fine Multi-Strand Spiral Wire-Wrapped Oval Rapier Grip + Breguet Coin-Edge Collars (`Z = 80..216`)!
    grip_c = sg.SwordGripCarrier(80.0, 216.0, rx_mid=15.6, ry_mid=13.4, waist_pinch=0.16)
    grip_core = grip_c.build_core_manifold(n_theta=96, n_z=64, flute_count=20, flute_depth=0.45, flute_twist_deg=260.0)
    ts_w = np.linspace(0.0, 1.0, 148)
    zs_w = 90.0 + ts_w * 116.0
    env_w = np.minimum(1.0, np.minimum(ts_w, 1.0 - ts_w) / 0.05)
    wires = []
    for k in range(4):
        ths_k = (2.0 * math.pi * k / 4.0) + 2.0 * math.pi * 2.5 * ts_w
        pts_k = grip_c.eval_xyz(ths_k, zs_w, 0.72 * env_w)
        wires.append(sg.sweep_3d_sculpted_arm(pts_k, 1.15 * (0.4 + 0.6 * env_w), 1.15 * (0.4 + 0.6 * env_w), profile="round", ref_normal=(0.0, 0.0, 1.0)))
    # Knurled Breguet coin-edge brass collars at top & bottom of grip
    collars = []
    for zc, hh in ((87.0, 15.0), (209.0, 16.0)):
        rx, ry, _ = grip_c.radii_and_cx(np.array([zc]))
        rx0, ry0 = float(rx[0]) + 1.5, float(ry[0]) + 1.5
        cc = sg.SwordGripCarrier(zc - 0.5 * hh, zc + 0.5 * hh, rx_mid=rx0 * 1.08, ry_mid=ry0 * 1.08, waist_pinch=0.04)
        collars.append(cc.build_core_manifold(n_theta=112, n_z=16, flute_count=28, flute_depth=0.85))
        collars.append(sg.build_oval_ferrule_collar(zc - 0.40 * hh, 4.0, rx0 * 1.08, ry0 * 1.08, style="cnc_chamfer", segs=84))
        collars.append(sg.build_oval_ferrule_collar(zc + 0.40 * hh, 4.0, rx0 * 1.08, ry0 * 1.08, style="cnc_chamfer", segs=84))

    # 3. True Multi-Plane 3D Astrolabe + Tapered Forged-Ribbon Swept-Hilt + Dedicated Ricasso Yoke (`Z_gc = 240`)!
    z_gc = 240.0
    ths = np.linspace(0.0, 2.0 * math.pi, 128, endpoint=False)
    # 3-Tier Stepped Astrolabe Bezel (deep 3D watchmaker case: outer ±8.5 mm, mid ±5.8 mm, inner ±3.5 mm!)
    outer_bezel = sg.sweep_3d_sculpted_arm(np.column_stack([46.0 * np.cos(ths), np.zeros(128), z_gc + 46.0 * np.sin(ths)]), 5.0, 8.2, profile="cnc_hex", closed_loop=True)
    mid_bezel = sg.sweep_3d_sculpted_arm(np.column_stack([36.5 * np.cos(ths), np.zeros(128), z_gc + 36.5 * np.sin(ths)]), 2.4, 5.2, profile="cnc_hex", closed_loop=True)

    # 12 Cardinal Hour-Marker Studs + Countersunk Bezel Hex Screws
    bezel_acc = []
    for k in range(12):
        ang = math.radians(k * 30.0)
        p0 = [34.5 * math.cos(ang), 0.0, z_gc + 34.5 * math.sin(ang)]
        p1 = [47.5 * math.cos(ang), 0.0, z_gc + 47.5 * math.sin(ang)]
        bezel_acc.append(sg.sweep_3d_sculpted_arm(np.array([p0, 0.5 * (np.array(p0) + np.array(p1)), p1]), 1.7, 3.8, profile="cnc_hex"))
        if k % 3 != 0:
            bezel_acc.append(sg.build_cnc_hex_bolt_xz(46.0 * math.cos(ang), z_gc + 46.0 * math.sin(ang), 8.2, r_head=2.8, depth=1.8))

    # Multi-Plane Offset Swiss Horology Gear Train (`Y` stepped cleanly at ±3.6, ±6.0, ±8.8 mm!)
    swiss_flat = ck.make_swiss_curved_spoke_gear_flat(
        cx=0.0, cy=0.0, module=1.95, n_teeth=22, z_bot=-0.25, z_top=3.6,
        n_spokes=5, rim_width=3.0, hub_r=6.4, hub_z_extra=1.2, corbel_lower_teeth=0.0,
    ).scale([1.0 / ck.XC, 1.0, 1.0])
    swiss_main = sg.orient_xy_relief_to_xz_bilateral(swiss_flat, 0.0, z_gc, y_offset=0.0, mirror_both_sides=True)
    coax_pinion = sg.build_involute_gear_xz(0.0, z_gc, module=1.50, n_teeth=12, half_thick_y=6.2, n_spokes=0, rim_width=2.2, hub_r=5.2)
    sat_r = sg.build_involute_gear_xz(29.5, z_gc, module=1.40, n_teeth=12, half_thick_y=5.2, n_spokes=4, rim_width=2.0, hub_r=4.0, phase_rad=0.25)
    # Proud 3D Arched Tourbillon Balance Bridge spanning cleanly across the front & back of the gear cavity (`Y = ±8.6 mm`)!
    tb_pts = sg.sample_bezier_3d([-45.0, 7.6, z_gc], [-20.0, 9.2, z_gc + 10.5], [20.0, 9.2, z_gc - 10.5], [45.0, 7.6, z_gc], 44)
    tb_hw = 3.4 + 2.0 * np.exp(-((np.linspace(-1.0, 1.0, 44) / 0.32) ** 2))
    tb_arm = sg.sweep_3d_sculpted_arm(tb_pts, tb_hw, np.full(44, 2.2), profile="cnc_hex")
    chaton_c = sg.revolve_profile_rz([(0.0, -10.8), (5.0, -10.8), (7.2, -8.5), (8.6, -6.5), (8.6, 6.5), (7.2, 8.5), (5.0, 10.8), (0.0, 10.8)], segs=36).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])
    spine_z = mf.Manifold.cube([11.5, 4.2, 96.0], center=True).translate([0.0, 0.0, z_gc])

    # Variable-Profile Tapered Forged-Ribbon S-Quillons & Smooth Tangent Knuckle-Bow (ZERO kinks!)
    ts_q = np.linspace(0.0, 1.0, 36)
    q_pts_r = sg.sample_bezier_3d([42.0, 0.0, z_gc], [74.0, 0.0, z_gc + 3.0], [104.0, 0.0, z_gc + 18.0], [120.0, 0.0, z_gc + 38.0], 36)
    q_pts_l = sg.sample_bezier_3d([-42.0, 0.0, z_gc], [-74.0, 0.0, z_gc - 3.0], [-104.0, 0.0, z_gc - 18.0], [-120.0, 0.0, z_gc - 38.0], 36)
    q_hw = 6.2 * (1.0 - 0.56 * ts_q) + 1.4 * np.exp(-((ts_q - 0.88) / 0.10) ** 2)
    q_hh = 4.6 * (1.0 - 0.45 * ts_q)
    q_r = sg.sweep_3d_sculpted_arm(q_pts_r, q_hw, q_hh, profile="gothic_keel")
    q_l = sg.sweep_3d_sculpted_arm(q_pts_l, q_hw, q_hh, profile="gothic_keel")
    # Turned fluted watch-crown finials at both quillon tips
    q_fin_r = sg.revolve_profile_rz([(0.0, 0.0), (5.5, 2.5), (8.4, 7.0), (5.8, 12.0), (0.0, 16.5)], segs=24).rotate([0.0, 48.0, 0.0]).translate([118.0, 0.0, z_gc + 36.0])
    q_fin_l = sg.revolve_profile_rz([(0.0, 0.0), (5.5, 2.5), (8.4, 7.0), (5.8, 12.0), (0.0, 16.5)], segs=24).rotate([0.0, -132.0, 0.0]).translate([-118.0, 0.0, z_gc - 36.0])

    # Smooth sweeping leaf-tapered forged-ribbon Knuckle-Bow entering the pommel turret tangentially (`Z = 76`)!
    ts_k = np.linspace(0.0, 1.0, 56)
    kb_pts = sg.sample_bezier_3d([46.0, 0.0, z_gc - 4.0], [98.0, 10.0, 200.0], [92.0, 8.0, 106.0], [14.0, 0.0, 76.0], 56)
    kb_hw = 3.2 + 2.6 * np.sin(math.pi * ts_k)
    kb_hh = 4.8 + 1.8 * np.sin(math.pi * ts_k)
    kb = sg.sweep_3d_sculpted_arm(kb_pts, kb_hw, kb_hh, profile="gothic_keel")

    # 3D-Bowed Ribbon Hand-Cup Side Rings (sweeping smoothly out in ±Y by 46 mm!)
    t_sr = np.linspace(0.0, math.pi, 48)
    sr1_pts = np.column_stack([-42.0 * np.cos(t_sr) + 18.0 * np.sin(t_sr), +48.0 * np.sin(t_sr), z_gc - 12.0 + 18.0 * np.sin(t_sr)])
    sr2_pts = np.column_stack([24.0 + 48.0 * np.sin(t_sr), +36.0 * np.sin(t_sr), 130.0 + 106.0 * (t_sr / math.pi)])
    sr_back = np.column_stack([-38.0 * np.cos(t_sr), -34.0 * np.sin(t_sr), z_gc - 4.0 + 12.0 * np.sin(t_sr)])
    swept_bars = [
        sg.sweep_3d_sculpted_arm(sr1_pts, 2.8 + 1.8 * np.sin(t_sr), 4.6, profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(sr2_pts, 2.5 + 1.4 * np.sin(t_sr), 4.0, profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(sr_back, 2.5 + 1.4 * np.sin(t_sr), 4.0, profile="gothic_keel"),
    ]

    # DEDICATED BOLTED HOROLOGICAL RICASSO YOKE + PAS D'ANE FINGER LOOPS (`Z = 278..330`)!
    yoke_poly = [(-30.0, 276.0), (-18.0, 282.0), (0.0, 284.0), (18.0, 282.0), (30.0, 276.0), (26.0, 304.0), (18.0, 326.0), (-18.0, 326.0), (-26.0, 304.0)]
    yoke = sg.make_beveled_xz_cutter(yoke_poly, half_depth_y=11.4, bevel_out=-2.4, bevel_y=8.4)
    yoke_bolts = [sg.build_cnc_hex_bolt_xz(xb, zb, 11.4, r_head=3.0, depth=1.8) for xb, zb in ((-16.0, 294.0), (16.0, 294.0), (-13.0, 314.0), (13.0, 314.0))]
    pda_pts = sg.sample_bezier_3d([20.0, 0.0, z_gc + 8.0], [42.0, 6.0, z_gc + 32.0], [38.0, 5.0, z_gc + 68.0], [16.0, 0.0, 322.0], 32)
    pda_r = sg.sweep_3d_sculpted_arm(pda_pts, 3.0, 4.2, profile="cnc_hex")

    guard = sg.batch_union([
        outer_bezel, mid_bezel, *bezel_acc, swiss_main, coax_pinion, sat_r, sg.mirror_x(sat_r),
        tb_arm, sg.mirror_y(tb_arm), chaton_c, spine_z,
        q_r, q_l, q_fin_r, q_fin_l, kb, *swept_bars, yoke, *yoke_bolts, pda_r, sg.mirror_x(pda_r),
    ])

    # 4. Slender Hexagonal Triple-Fuller Needle Rapier Blade w/ Skeletonized Forte Slots (`Z = 310..1075`)!
    def rapier_prof(u: float):
        if u < 0.05:
            w = 19.5
        else:
            t = (u - 0.05) / 0.95
            w = 18.8 * (1.0 - 0.87 * (t ** 0.94))
        ht = 8.4 * (1.0 - 0.62 * (u ** 0.94))
        fw = 0.44 if (0.05 < u < 0.72) else 0.0
        fd = 0.38 * math.sin(math.pi * (u - 0.05) / 0.67) if (0.05 < u < 0.72) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(310.0, 765.0, rapier_prof, section_kind="triple_fuller_rapier", n_steps=128)
    return sg.batch_union([pom, grip_core, *wires, *collars, guard, blade])


def build_b3_kumiko_katana_r03() -> mf.Manifold:
    """
    R03 Major Upgrade for C04 Shogun Imperial Kumiko & Dragon Katana:
      - Kills garden-hose coils -> FLUSH-CONFORMAL Darboux flat-ribbon diamond `Tsuka-Maki`
        over an authentic `rikko`-waisted oval `samegawa` rayskin core + sculpted `menuki`!
      - Substantial 12.6 mm Thick Cast/Carved `Asanoha` Kumiko Tsuba w/ raised `mimi` rim,
        cardinal chrysanthemum bosses, recessed crisp 2-tier lattice & twin fluted `seppa`!
      - Prominent Sloped-Wedge Tapered `Habaki` (`36 mm` tall) + distinct curved `fuchi` & `kashira`!
      - Crisp geometric `yokote` / `kissaki` tip bevel break + razor `shinogi` ridge & `bo-hi` fuller!
    """
    # Authentic `rikko`-waisted gently curved Japanese oval tsuka (`Z = 14..280`)!
    grip_c = sg.SwordGripCarrier(
        14.0, 280.0, rx_mid=18.8, ry_mid=12.2, waist_pinch=0.14,
        curve_x_fn=lambda s: 8.5 * ((1.0 - s) ** 1.65),
    )
    grip = sg.build_tsuka_maki_grip(grip_c, n_diamonds=13, tape_w=7.8, tape_thk=1.50, add_menuki=True)
    # Sculpted domed `kashira` pommel cap (`Z = 0..24`) & stepped `fuchi` collar (`Z = 264..284`)!
    kashira = sg.revolve_profile_rz(
        [(0.0, 0.0), (0.68, 1.5), (0.94, 5.5), (1.06, 11.0), (1.06, 20.0), (0.98, 24.0), (0.0, 24.0)],
        segs=64, scale_x=19.6, scale_y=13.0, z_offset=0.0,
    ).translate([8.5, 0.0, 0.0])
    fuchi = sg.build_oval_ferrule_collar(273.0, 20.0, 20.0, 13.4, style="japanese_fuchi", segs=64, cx_offset=0.0)

    # Substantial 12.6 mm Thick Pierced Asanoha Kumiko Tsuba + twin beaded seppa spacers!
    tsuba = sg.build_kumiko_tsuba(z_center=290.0, outer_rx=51.0, outer_ry=47.0, thick_z=12.6, n_petals=8, style="asanoha")
    habaki = sg.build_sculpted_habaki(297.0, height=38.0, x_edge=-19.5, x_spine=18.0, half_thick=9.0)

    # True Curved `sori` Katana Blade (`Z = 310..1045`) w/ crisp `yokote` bevel break & recessed `bo-hi`!
    us_c = np.linspace(0.0, 1.0, 152)
    z_line = 310.0 + 735.0 * us_c
    x_line = 42.0 * (us_c ** 1.85)
    cline = np.column_stack([x_line, z_line])

    def katana_prof(u: float):
        if u < 0.875:
            w_ed = 18.8 * (1.0 - 0.20 * (u / 0.875))
            w_sp = 16.4 * (1.0 - 0.20 * (u / 0.875))
            # Crisp shinogi ridge sitting cleanly at +24% toward spine
            x_r = +0.24 * w_sp
            ht = 7.6 * (1.0 - 0.44 * (u ** 1.08))
        else:
            # Sharp geometric YOKOTE transition into the Fukura curved Kissaki point!
            t = (u - 0.875) / 0.125
            w_ed = 15.0 * (1.0 - 0.93 * (t ** 1.38))
            w_sp = 13.1 * (1.0 - 0.86 * (t ** 1.90))
            # Subtle sharp yokote facet pinch right at u = 0.875!
            x_r = +0.24 * w_sp * (1.0 - 0.45 * t)
            ht = 4.5 * (1.0 - 0.56 * (t ** 1.15))
        fw = 0.26 if (0.04 < u < 0.84) else 0.0
        fd = 0.48 * (math.sin(math.pi * (u - 0.04) / 0.80) ** 0.28) if (0.04 < u < 0.84) else 0.0
        return -w_ed, +w_sp, x_r, ht, fw, fd

    blade = sg.build_curved_spine_blade(cline, katana_prof, section_kind="katana_shinogi", edge_half_t=0.95)
    return sg.batch_union([kashira, grip, fuchi, tsuba, habaki, blade])


def build_b4_abyssal_bone_r03() -> mf.Manifold:
    """
    R03 Major Upgrade for C05 Abyssal Ossuary Bone & Coral Recurve Warblade:
      - Kills balloon-mask metaball guard -> Slim recessed SDF webbed marrow core (`blend_k = 5.4`),
        heavily armored post-Taubin with RAZOR-FACETED OSTEOLOGICAL BROW RIDGES, 3-tier sweeping
        asymmetric ribcage horns, central faceted bone skull-crest, & paired bone-rib forte clasps!
      - Kills rubber-worm grip -> 7 True Articulated Octagonal/Bilobed Vertebrae segments with
        flared articular flanges & protruding lateral transverse processes + jointed fang-claw pommel!
      - Kills wispy fins -> MASSIVE 2.2x Articulated Dorsal Bone-Rib Spine Array rooted deeply
        into the blade back + serrated lower ricasso choil teeth & deep marrow fuller!
    """
    # STAGE 1: Slim Recessed Organic Webbed Bone Marrow Core (NO puffy balloon cheeks!)
    curves = []
    s_g = np.linspace(0.0, 1.0, 44)
    z_g = 56.0 + s_g * 218.0
    cx_g = 9.0 * np.sin(math.pi * s_g) + 4.0 * (1.0 - s_g)
    curves.append((np.column_stack([cx_g, np.zeros_like(z_g), z_g]), np.full_like(z_g, 11.4)))

    # Slim webbed ribcage guard arches enclosing 2 dramatic angular marrow openings!
    g_r_top = sg.sample_bezier_3d([6.0, 0.0, 286.0], [46.0, 0.0, 298.0], [82.0, 0.0, 326.0], [102.0, 0.0, 362.0], 16)
    g_r_bot = sg.sample_bezier_3d([8.0, 0.0, 250.0], [46.0, 0.0, 260.0], [74.0, 0.0, 284.0], [86.0, 0.0, 322.0], 16)
    g_l_top = sg.sample_bezier_3d([-6.0, 0.0, 284.0], [-42.0, 0.0, 280.0], [-76.0, 0.0, 294.0], [-96.0, 0.0, 324.0], 16)
    g_l_bot = sg.sample_bezier_3d([-8.0, 0.0, 252.0], [-40.0, 0.0, 254.0], [-66.0, 0.0, 266.0], [-80.0, 0.0, 292.0], 16)
    g_hub = np.array([[-14.0, 0.0, 276.0], [0.0, 0.0, 284.0], [14.0, 0.0, 290.0]])
    curves.extend([
        (g_r_top, np.linspace(11.5, 4.8, 16)), (g_r_bot, np.linspace(7.8, 4.6, 16)),
        (g_l_top, np.linspace(11.0, 4.8, 16)), (g_l_bot, np.linspace(7.6, 4.6, 16)),
        (g_hub, np.array([13.0, 15.2, 13.5])),
    ])
    windows = [(52.0, 0.0, 288.0, 13.5, 28.0, 16.0), (-48.0, 0.0, 274.0, 12.0, 28.0, 13.0)]
    organic_core = sg.build_smax_organic_skeleton(
        curves, blend_k=5.4, pores_xyzr=windows, pore_k=1.8,
        flute_amp=0.0, edge_length=1.65, taubin_steps=10, max_tris=95_000,
    )

    # STAGE 2: Post-Taubin RAZOR-FACETED OSTEOLOGY (Crushes balloon smoothness completely!)
    crisp_parts: list[mf.Manifold] = []

    # A. Articulated Octagonal/Bilobed Vertebrae Grip Segments (`7` stacked bone vertebrae w/ lateral processes!)
    for k in range(7):
        sk = 0.08 + k * 0.14
        zk = 56.0 + sk * 218.0
        cxk = 9.0 * math.sin(math.pi * sk) + 4.0 * (1.0 - sk)
        # Flared hourglass bone vertebra centrum (wide crisp rim flanges, pinched center waist!)
        vert = sg.revolve_profile_rz(
            [(0.0, -13.5), (15.5, -13.5), (17.5, -9.0), (12.8, 0.0), (17.5, 9.0), (15.5, 13.5), (0.0, 13.5)],
            segs=8, scale_x=1.18, scale_y=0.92, z_offset=zk,
        ).rotate([0.0, 0.0, 22.5]).translate([cxk, 0.0, 0.0])
        # Protruding dorsal spinous blade-process on +X AND paired lateral transverse wing-nubs on ±Y!
        sp_pts = sg.sample_bezier_3d([cxk + 8.0, 0.0, zk - 6.0], [cxk + 22.0, 0.0, zk - 1.0], [cxk + 28.0, 0.0, zk + 6.0], [cxk + 18.0, 0.0, zk + 14.0], 16)
        spinous = sg.sweep_3d_sculpted_arm(sp_pts, np.linspace(5.2, 0.9, 16), np.linspace(5.6, 0.9, 16), profile="gothic_keel")
        tr_r = sg.sweep_3d_sculpted_arm(np.array([[cxk, 8.0, zk], [cxk - 2.0, 18.5, zk - 2.0], [cxk - 4.0, 21.5, zk - 6.0]]), np.linspace(4.2, 1.2, 3), np.linspace(4.0, 1.2, 3), profile="gothic_keel")
        crisp_parts.extend([vert, spinous, tr_r, sg.mirror_y(tr_r)])

    # B. Jointed Knuckle-Socket Hooked Bone-Claw Pommel (`Z = 0..64`, razor dorsal keel!)
    knuckle = sg.revolve_profile_rz([(0.0, 38.0), (19.0, 44.0), (22.5, 52.0), (18.0, 62.0), (0.0, 64.0)], segs=8, scale_x=1.18, scale_y=0.96).translate([4.0, 0.0, 0.0])
    claw_main = sg.sample_bezier_3d([6.0, 0.0, 52.0], [-14.0, 0.0, 26.0], [-48.0, 0.0, 4.0], [-88.0, 0.0, 20.0], 30)
    claw_spur = sg.sample_bezier_3d([8.0, 0.0, 46.0], [22.0, 0.0, 28.0], [26.0, 0.0, 12.0], [16.0, 0.0, 2.0], 18)
    crisp_parts.extend([
        knuckle,
        sg.sweep_3d_sculpted_arm(claw_main, np.linspace(13.5, 1.1, 30), np.linspace(11.5, 1.0, 30), profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(claw_spur, np.linspace(7.5, 0.9, 18), np.linspace(6.8, 0.9, 18), profile="gothic_keel"),
    ])

    # C. Razor-Creased Osteological Guard Armor (Brow Ridges, 3-Tier Ribcage Horns & Skull Crest Hub!)
    hub_crest = sg.revolve_profile_rz([(0.0, -21.0), (16.0, -18.0), (23.0, -9.0), (23.0, 9.0), (16.0, 18.0), (0.0, 21.0)], segs=6, scale_x=1.18, scale_y=1.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 282.0])
    crisp_parts.append(hub_crest)
    horn_specs = [
        # Right primary sweeping ribcage antler-horn (`+X -> +Z` up to `Z = 444`)
        (sg.sample_bezier_3d([12.0, 0.0, 290.0], [66.0, 0.0, 314.0], [116.0, 0.0, 368.0], [112.0, 0.0, 444.0], 32), 10.5, 0.95),
        # Right secondary mid-spur & downward bone fang
        (sg.sample_bezier_3d([62.0, 0.0, 308.0], [104.0, 0.0, 322.0], [134.0, 0.0, 344.0], [148.0, 0.0, 374.0], 22), 7.2, 0.85),
        (sg.sample_bezier_3d([54.0, 0.0, 266.0], [84.0, 0.0, 264.0], [108.0, 0.0, 254.0], [122.0, 0.0, 236.0], 20), 6.4, 0.85),
        # Left sweeping counter-antler horn + lower bone fang
        (sg.sample_bezier_3d([-12.0, 0.0, 286.0], [-62.0, 0.0, 290.0], [-110.0, 0.0, 324.0], [-114.0, 0.0, 384.0], 30), 10.0, 0.95),
        (sg.sample_bezier_3d([-54.0, 0.0, 264.0], [-82.0, 0.0, 258.0], [-104.0, 0.0, 246.0], [-116.0, 0.0, 228.0], 20), 6.2, 0.85),
    ]
    for pts_h, r0, r1 in horn_specs:
        nh = len(pts_h)
        crisp_parts.append(sg.sweep_3d_sculpted_arm(pts_h, np.linspace(r0, r1, nh), np.linspace(r0 * 0.86, r1, nh), profile="gothic_keel"))

    # Twin paired razor bone-rib clasps gripping the lower blade forte on BOTH ±Y faces!
    for sy in (+1.0, -1.0):
        r1 = sg.sample_bezier_3d([12.0, sy * 14.5, 286.0], [28.0, sy * 14.0, 336.0], [34.0, sy * 9.5, 390.0], [32.0, sy * 2.5, 438.0], 26)
        r2 = sg.sample_bezier_3d([-10.0, sy * 14.0, 284.0], [-20.0, sy * 12.8, 326.0], [-14.0, sy * 8.0, 368.0], [-2.0, sy * 2.5, 404.0], 24)
        crisp_parts.append(sg.sweep_3d_sculpted_arm(r1, np.linspace(5.8, 0.9, 26), np.linspace(4.8, 0.85, 26), profile="gothic_keel"))
        crisp_parts.append(sg.sweep_3d_sculpted_arm(r2, np.linspace(5.2, 0.9, 24), np.linspace(4.4, 0.85, 24), profile="gothic_keel"))

    # STAGE 3: Heavy Recurve Abyssal Warblade + MASSIVE 2.2x Articulated Dorsal Bone-Rib Spine Array (`Z = 282..1100`)!
    z_bl0, bl_len = 282.0, 818.0

    def _cx_w(u: float):
        cx = 28.0 * math.sin(1.22 * math.pi * u) - 20.0 * (u ** 1.82)
        w = 42.0 * (1.0 - 0.88 * (u ** 1.24)) * (1.0 + 0.18 * math.sin(math.pi * u))
        return cx, w

    def bone_blade_prof(u: float):
        cx, w = _cx_w(u)
        ht = 10.4 * (1.0 - 0.56 * (u ** 1.05))
        fw = 0.36 if (0.07 < u < 0.84) else 0.0
        fd = 0.52 * (math.sin(math.pi * (u - 0.07) / 0.77) ** 0.48) if (0.07 < u < 0.84) else 0.0
        return cx - w, cx + w, cx + 0.26 * w, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, bone_blade_prof, section_kind="hollow_ground", n_steps=144, hollow_k=0.48)

    # 12 MASSIVE Articulated Dorsal Bone-Ribs rooted deeply across the back cheek of the blade (`2.2x` bold scale!)
    for idx_t, u_t in enumerate(np.linspace(0.11, 0.74, 12)):
        sc = 1.48 - 0.078 * idx_t
        cx_t, w_t = _cx_w(float(u_t))
        z_t = z_bl0 + float(u_t) * bl_len
        x_root = cx_t + w_t * 0.45
        t_pts = sg.sample_bezier_3d(
            [x_root - 6.0, 0.0, z_t - 10.0 * sc],
            [x_root + 16.0 * sc, 0.0, z_t + 6.0 * sc],
            [x_root + 32.0 * sc, 0.0, z_t + 22.0 * sc],
            [x_root + 38.0 * sc, 0.0, z_t + 46.0 * sc],
            20,
        )
        crisp_parts.append(sg.sweep_3d_sculpted_arm(t_pts, np.linspace(7.8 * sc, 0.95, 20), np.linspace(6.4 * sc, 0.90, 20), profile="gothic_keel"))

    # Serrated Ricasso Choil Teeth + 2 Beveled Marrow Fenestrations!
    cuts = []
    for u_f, dz_f, hw_f in ((0.18, 34.0, 6.8), (0.31, 26.0, 5.2)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.08 * wf
        poly_f = [(xc, zf - dz_f), (xc + hw_f, zf - 0.25 * dz_f), (xc + hw_f * 0.72, zf + 0.45 * dz_f),
                  (xc, zf + dz_f), (xc - hw_f * 0.72, zf + 0.45 * dz_f), (xc - hw_f, zf - 0.25 * dz_f)]
        cuts.append(sg.make_beveled_xz_cutter(poly_f, half_depth_y=16.0, bevel_out=1.6, bevel_y=1.9))
    # 3 wicked V-serration notches carved cleanly along the lower cutting edge choil!
    for u_n in (0.09, 0.13, 0.17):
        cxn, wn = _cx_w(u_n)
        zn = z_bl0 + u_n * bl_len
        x_ed = cxn - wn
        cuts.append(sg.make_beveled_xz_cutter([(x_ed - 6.0, zn - 6.0), (x_ed + 9.0, zn), (x_ed - 6.0, zn + 6.0)], half_depth_y=16.0, bevel_out=1.2, bevel_y=1.4))
    blade = sg.batch_diff(blade, cuts)

    return sg.batch_union([organic_core, *crisp_parts, blade])


# ==============================================================================
# ROUND 04: LONG-BLADE SCULPTURAL MASTERY, CLEAN INTERFACES & ARCHITECTURAL WEIGHT
# (Surgical response to every R03 visual critic callout across B1..B4!)
# ==============================================================================
def build_b1_cathedral_r04() -> mf.Manifold:
    """
    R04 Major Upgrade for C01 Cathedral Reliquary Greatsword (`7.8+/10` target!):
      - Heavy Multi-Tiered Octagonal Cathedral Belfry Lantern Pommel (`104 mm` tall, `Ø66 mm` stepped
        plinths, 4 heavy colonnette piers + pointed lancet bays + spire counterweight — kills garlic bulb!)
      - Seated Flying-Buttress Struts anchored cleanly into dedicated stepped collar capitals!
      - Framed Beveled Gothic Lancet Tracery inside the arched guard + clean integrated trefoil capitals
        (kills loose poking twigs!) + razor-beveled architectural Gothic gable hood (kills puffy chappe!).
      - COMMANDING BROAD GREATSWORD BLADE (`106 mm` stepped Gothic parrying wings -> `80 mm` wide blade!)
        w/ Pierced Gothic Trefoil Lancet Forte Window (`Z = 408..500`) + crisp twin parallel fullers!
    """
    # 1. HEAVY MULTI-TIERED OCTAGONAL CATHEDRAL BELFRY LANTERN POMMEL (`Z = 0..104`, `Ø66 mm`!)
    pom_parts: list[mf.Manifold] = []
    # Lower stepped cathedral plinth + heavy faceted spire counterweight finial (`Z = 0..42`)
    pom_parts.append(sg.revolve_profile_rz(
        [(0.0, 0.0), (5.5, 8.0), (14.0, 18.0), (27.0, 28.0), (31.0, 34.0), (26.5, 42.0), (0.0, 42.0)],
        segs=8, scale_x=1.08, scale_y=0.92,
    ).rotate([0.0, 0.0, 22.5]))
    # Upper stepped belfry cornice capital seating cleanly into grip (`Z = 82..108`)
    pom_parts.append(sg.revolve_profile_rz(
        [(0.0, 80.0), (28.0, 80.0), (33.0, 86.0), (30.0, 92.0), (25.5, 98.0), (21.5, 108.0), (0.0, 108.0)],
        segs=8, scale_x=1.08, scale_y=0.92,
    ).rotate([0.0, 0.0, 22.5]))
    # Slim recessed central reliquary core (`R=11 mm`) framed by 4 heavy gothic piers + 4 pointed lancet gables!
    pom_parts.append(sg.revolve_profile_rz([(0.0, 38.0), (12.0, 38.0), (12.0, 84.0), (0.0, 84.0)], segs=8).rotate([0.0, 0.0, 22.5]))
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        sx, sy = math.cos(ang), math.sin(ang)
        p_pts = np.array([[sx * 25.0 * 1.08, sy * 25.0 * 0.92, 36.0], [sx * 26.5 * 1.08, sy * 26.5 * 0.92, 60.0], [sx * 26.0 * 1.08, sy * 26.0 * 0.92, 84.0]])
        pom_parts.append(sg.sweep_3d_sculpted_arm(p_pts, 5.2, 5.2, profile="gothic_keel"))
        # Pointed gothic arch connecting adjacent piers around the open belfry lantern!
        a_next = math.radians((k + 1) * 90.0 + 45.0)
        a_mid = math.radians(k * 90.0 + 90.0)
        p0 = [25.5 * 1.08 * math.cos(ang), 25.5 * 0.92 * math.sin(ang), 66.0]
        p1 = [25.5 * 1.08 * math.cos(a_next), 25.5 * 0.92 * math.sin(a_next), 66.0]
        pm = [25.0 * 1.08 * math.cos(a_mid), 25.0 * 0.92 * math.sin(a_mid), 81.0]
        pom_parts.append(sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d(p0, [0.5 * (p0[0] + pm[0]), 0.5 * (p0[1] + pm[1]), 75.0], pm, pm, 10), 3.0, 3.0, profile="gothic_keel"))
        pom_parts.append(sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d(p1, [0.5 * (p1[0] + pm[0]), 0.5 * (p1[1] + pm[1]), 75.0], pm, pm, 10), 3.0, 3.0, profile="gothic_keel"))
    pom = sg.batch_union(pom_parts)

    # 2. Substantial Two-Handed Clustered Cathedral Colonnette Grip (`Z = 102..330`, `rx = 22.0 mm`!)
    grip_c = sg.SwordGripCarrier(102.0, 330.0, rx_mid=21.8, ry_mid=16.4, waist_pinch=0.14)
    grip = sg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=3.3, twist_deg=0.0, n_annulets=1)
    f_bot = sg.build_oval_ferrule_collar(110.0, 17.0, 23.4, 18.0, style="cathedral_stepped")
    # Dedicated seated buttress-anchor collar at Z = 286 + upper capital at Z = 322 (zero raw strut collision!)
    f_but = sg.build_oval_ferrule_collar(286.0, 13.0, 23.0, 17.8, style="cathedral_stepped")
    f_top = sg.build_oval_ferrule_collar(322.0, 17.0, 24.4, 18.8, style="cathedral_stepped")

    # 3. Framed Architectural Gothic Crossguard w/ Seated Flying Buttresses & Integrated Trefoil Capitals (`Z_c = 348`)!
    z_gc = 348.0
    u_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc + 18.0], [44.0, 0.0, z_gc + 13.0], [96.0, 0.0, z_gc + 26.0], [136.0, 0.0, z_gc + 46.0], n=42)
    l_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc - 18.0], [44.0, 0.0, z_gc - 15.0], [98.0, 0.0, z_gc + 2.0], [138.0, 0.0, z_gc + 22.0], n=42)
    u_beam = sg.sweep_3d_sculpted_arm(u_pts, np.linspace(6.2, 4.4, 42), np.linspace(13.2, 7.6, 42), profile="gothic_keel")
    l_beam = sg.sweep_3d_sculpted_arm(l_pts, np.linspace(6.2, 4.4, 42), np.linspace(13.2, 7.6, 42), profile="gothic_keel")

    # Seated flying-buttress arch anchored cleanly into `f_but` collar -> stepped under-wing plinth (`X = 82`)!
    fb_pts = sg.sample_bezier_3d([19.0, 0.0, 286.0], [42.0, 0.0, 294.0], [66.0, 0.0, 310.0], [82.0, 0.0, z_gc - 4.0], n=28)
    fb_strut = sg.sweep_3d_sculpted_arm(fb_pts, np.linspace(4.6, 3.2, 28), np.linspace(8.2, 5.6, 28), profile="gothic_keel")
    fb_cap = mf.Manifold.cube([11.0, 14.5, 11.0], center=True).translate([82.0, 0.0, z_gc - 3.0])

    # Pierced Recessed Lancet Web + PROUD STEPPED BEVELED INTERIOR LANCET FRAMES!
    poly_w = [(float(p[0]), float(p[2])) for p in l_pts[6:]] + [(float(p[0]), float(p[2])) for p in u_pts[6:][::-1]]
    wing_web = mf.Manifold.extrude(mf.CrossSection([poly_w]), 10.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 5.3, 0.0])
    lancet_cuts, lancet_frames = [], []
    for idx_l in (13, 22, 31):
        p_lo, p_hi = l_pts[idx_l], u_pts[idx_l]
        xc = 0.5 * (float(p_lo[0]) + float(p_hi[0]))
        zb, zt = float(p_lo[2]) + 4.4, float(p_hi[2]) - 4.0
        hw = 7.6 if idx_l < 26 else 6.0
        arc_pts = [(xc - hw, zb), (xc + hw, zb), (xc + hw, zb + 0.52 * (zt - zb)), (xc + hw * 0.55, zb + 0.80 * (zt - zb)), (xc, zt), (xc - hw * 0.55, zb + 0.80 * (zt - zb)), (xc - hw, zb + 0.52 * (zt - zb))]
        lancet_cuts.append(sg.make_beveled_xz_cutter(arc_pts, half_depth_y=13.0, bevel_out=1.6, bevel_y=2.2))
        # Proud Gothic arch frame molding outlining every pierced lancet!
        f_loop = np.array([[px, 0.0, pz] for px, pz in arc_pts])
        lancet_frames.append(sg.sweep_3d_sculpted_arm(f_loop, 1.85, 6.8, profile="gothic_keel", closed_loop=True))
    wing_web = sg.batch_diff(wing_web, lancet_cuts)

    # Integrated Sculpted Gothic Quillon Capital & Swept Spear-Finial (ZERO dangling twigs!)
    q_cap = sg.revolve_profile_rz([(0.0, 0.0), (14.5, 0.0), (16.5, 6.0), (11.5, 11.0), (16.0, 17.0), (9.0, 26.0), (0.0, 36.0)], segs=8, scale_x=0.72, scale_y=1.18).rotate([0.0, 62.0, 0.0]).translate([132.0, 0.0, z_gc + 32.0])
    wing_r = sg.batch_union([u_beam, l_beam, fb_strut, fb_cap, wing_web, *lancet_frames, q_cap])

    # Deep Octagonal Reliquary Center Hub + 3-Tier 8-Petal Rose Window
    hub_shell = sg.revolve_profile_rz([(0.0, -18.5), (28.0, -18.5), (34.0, -13.5), (34.0, 13.5), (28.0, 18.5), (0.0, 18.5)], segs=8).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    rec_cav = mf.Manifold.cylinder(7.0, 25.0, 23.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 19.0, z_gc])
    hub_shell = sg.batch_diff(hub_shell, [rec_cav, sg.mirror_y(rec_cav)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=24.5, z_t1=7.8, z_t2=5.6, z_t3=3.9)
    rose_bilat = sg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=11.8, mirror_both_sides=True)

    # Crisp Faceted Architectural Gothic Gable Collar (replaces puffy chappe!)
    g_pts_r = sg.sample_bezier_3d([46.0, 0.0, 366.0], [32.0, 0.0, 392.0], [16.0, 0.0, 412.0], [0.0, 0.0, 424.0], 20)
    gable_r = sg.sweep_3d_sculpted_arm(g_pts_r, np.linspace(6.2, 4.4, 20), np.linspace(13.5, 11.5, 20), profile="gothic_keel")
    gable_web = sg.make_beveled_xz_cutter([(-44.0, 362.0), (44.0, 362.0), (30.0, 394.0), (0.0, 420.0), (-30.0, 394.0)], half_depth_y=11.0, bevel_out=-2.2, bevel_y=8.5)
    guard = sg.batch_union([wing_r, sg.mirror_x(wing_r), hub_shell, rose_bilat, gable_r, sg.mirror_x(gable_r), gable_web])

    # 4. COMMANDING BROAD GREATSWORD BLADE w/ Flared Stepped Gothic Parrying Shoulders + Pierced Forte Window + Twin Fullers!
    z_bl0, bl_len = 366.0, 814.0

    def greatsword_prof(u: float):
        if u < 0.075:
            # Stepped fortified Cathedral ricasso (`±38 mm`)
            w = 38.0
        elif u < 0.135:
            # FLARED STEPPED GOTHIC PARRYING SHOULDERS (`±54 mm = 108 mm` wide!) then crisp step back in!
            t = (u - 0.075) / 0.060
            w = 38.0 + 16.0 * (math.sin(math.pi * t) ** 0.72)
        elif u < 0.80:
            # Broad authoritative greatsword blade body (`±42 -> ±30 mm`)
            t = (u - 0.135) / 0.665
            w = 42.0 * (1.0 - 0.30 * (t ** 1.06))
        else:
            # Crisp late spear-point diamond convergence!
            t = (u - 0.80) / 0.20
            w = 29.4 * (1.0 - 0.94 * (t ** 1.25))
        ht = 11.2 * (1.0 - 0.56 * (u ** 1.08))
        # Twin crisp architectural fullers starting cleanly above the pierced Gothic forte window!
        fw = 0.44 if (0.20 < u < 0.78) else 0.0
        fd = 0.44 * (math.sin(math.pi * (u - 0.20) / 0.58) ** 0.36) if (0.20 < u < 0.78) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, greatsword_prof, section_kind="hollow_ground", n_steps=160, hollow_k=0.52, twin_fuller=True)
    # Pierced Gothic Trefoil Lancet Reliquary Window right at the forte (`Z = 434..518`) framed by proud ribs!
    win_cut, win_frame = sg.build_pierced_gothic_blade_window(z_bot=434.0, z_top=518.0, half_w=10.5, blade_half_thick=9.8, cusp_trefoil=True)
    blade = sg.batch_union([blade - win_cut, win_frame])
    return sg.batch_union([pom, grip, f_bot, f_but, f_top, guard, blade])


def build_b2_clockwork_rapier_r04() -> mf.Manifold:
    """
    R04 Major Upgrade for C03 Clockwork Astrolabe Swept-Hilt Rapier (`8.0+/10` target!):
      - KILLS quillon slicing through gear face -> S-quillons terminate cleanly at the OUTER astrolabe
        bezel (`R=46`), leaving the recessed multi-plane Swiss tourbillon clockwork 100% UNOBSTRUCTED,
        backed by an engineered rear spider chassis & bridged cleanly across the front by a stepped
        central watchmaker balance-cock bridge w/ jewel chaton!
      - Stepped tapered brass grip-neck collar bridging the twisted grip cleanly into the astrolabe!
      - Wide beveled leaf-tapered Baroque swept-hilt ribbons cradling a SECONDARY ESCAPEMENT GEAR
        tucked cleanly inside the lower knuckle loop!
      - Crisp stepped square ricasso + razor-faceted diamond/hex rapier blade w/ skeletonized forte slots!
    """
    # 1. Substantial 3D Gyroscope Armillary Pommel w/ Stepped Cardinal Collar Sockets (`Z = 0..88`)!
    def _hr_ring(rm: float, hw: float, hh: float) -> mf.Manifold:
        ths = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
        return sg.sweep_3d_sculpted_arm(np.column_stack([rm * np.cos(ths), np.zeros(112), rm * np.sin(ths)]), hw, hh, profile="cnc_hex", ref_normal=(0.0, 1.0, 0.0), closed_loop=True)

    zc_p, or_p = 42.0, 31.0
    pom_cage = sg.batch_union([
        _hr_ring(or_p, 4.0, 3.8),
        _hr_ring(or_p - 3.2, 3.0, 2.9).rotate([0.0, 0.0, 56.0]),
        _hr_ring(or_p - 3.2, 3.0, 2.9).rotate([0.0, 0.0, -56.0]),
        _hr_ring(or_p - 5.0, 2.8, 2.6).rotate([90.0, 0.0, 0.0]).rotate([18.0, -14.0, 0.0]),
        mf.Manifold.sphere(or_p * 0.42, circular_segments=36),
        mf.Manifold.cylinder(or_p * 2.15, 3.4, 3.4, circular_segments=24).translate([0.0, 0.0, -or_p * 1.05]),
    ]).translate([0.0, 0.0, zc_p])
    pom_gear = sg.build_involute_gear_xz(0.0, zc_p, module=1.65, n_teeth=16, half_thick_y=3.4, n_spokes=5, rim_width=2.6, hub_r=5.8)
    pom_fin = sg.revolve_profile_rz([(0.0, 0.0), (2.4, 3.0), (6.8, 7.5), (3.4, 11.0), (8.5, 14.5), (0.0, 14.5)], segs=48)
    pom_neck = sg.revolve_profile_rz([(0.0, 69.0), (11.0, 69.0), (14.5, 74.0), (12.0, 78.5), (17.5, 83.0), (19.5, 88.0), (17.5, 92.0), (0.0, 92.0)], segs=64)
    card_spikes = []
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        sp_p = sg.revolve_profile_rz([(0.0, 27.5), (6.5, 27.5), (7.5, 31.5), (4.5, 35.0), (2.0, 41.0), (0.0, 45.0)], segs=12)
        card_spikes.append(sp_p.rotate([0.0, 90.0, ang_deg]).translate([0.0, 0.0, zc_p]))
    pom = sg.batch_union([pom_cage, pom_gear, pom_fin, pom_neck, *card_spikes])

    # 2. Fine Spiral Brass-Wire Rapier Grip + Stepped Tapered Grip-to-Bezel Neck Collar (`Z = 88..218`)!
    grip_c = sg.SwordGripCarrier(88.0, 212.0, rx_mid=15.8, ry_mid=13.6, waist_pinch=0.16)
    grip_core = grip_c.build_core_manifold(n_theta=96, n_z=64, flute_count=24, flute_depth=0.45, flute_twist_deg=280.0)
    ts_w = np.linspace(0.0, 1.0, 152)
    zs_w = 98.0 + ts_w * 104.0
    env_w = np.minimum(1.0, np.minimum(ts_w, 1.0 - ts_w) / 0.05)
    wires = []
    for k in range(5):
        ths_k = (2.0 * math.pi * k / 5.0) + 2.0 * math.pi * 2.5 * ts_w
        pts_k = grip_c.eval_xyz(ths_k, zs_w, 0.72 * env_w)
        wires.append(sg.sweep_3d_sculpted_arm(pts_k, 1.1 * (0.4 + 0.6 * env_w), 1.1 * (0.4 + 0.6 * env_w), profile="round", ref_normal=(0.0, 0.0, 1.0)))
    # Crisp knurled Breguet collars + engineered tapered brass bezel-pedestal collar (`Z = 198..216` -> zero blunt collision!)
    f_bot = sg.build_oval_ferrule_collar(94.0, 14.0, 17.4, 15.2, style="cnc_chamfer", segs=84)
    f_top_neck = sg.revolve_profile_rz([(0.0, 196.0), (17.5, 196.0), (19.5, 202.0), (14.5, 209.0), (18.0, 216.0), (22.0, 222.0), (0.0, 222.0)], segs=64, scale_x=1.12, scale_y=0.86)

    # 3. 100% UNOBSTRUCTED 3D Multi-Plane Astrolabe + Wide Beveled Swept-Hilt Ribbons + Secondary Escapement Gear!
    z_gc = 258.0
    ths = np.linspace(0.0, 2.0 * math.pi, 144, endpoint=False)
    outer_bezel = sg.sweep_3d_sculpted_arm(np.column_stack([48.0 * np.cos(ths), np.zeros(144), z_gc + 48.0 * np.sin(ths)]), 5.4, 8.8, profile="cnc_hex", closed_loop=True)
    mid_bezel = sg.sweep_3d_sculpted_arm(np.column_stack([38.0 * np.cos(ths), np.zeros(144), z_gc + 38.0 * np.sin(ths)]), 2.4, 5.4, profile="cnc_hex", closed_loop=True)
    bezel_acc = []
    for k in range(12):
        ang = math.radians(k * 30.0)
        p0 = [36.0 * math.cos(ang), 0.0, z_gc + 36.0 * math.sin(ang)]
        p1 = [49.5 * math.cos(ang), 0.0, z_gc + 49.5 * math.sin(ang)]
        bezel_acc.append(sg.sweep_3d_sculpted_arm(np.array([p0, 0.5 * (np.array(p0) + np.array(p1)), p1]), 1.8, 4.0, profile="cnc_hex"))
        if k % 3 != 0:
            bezel_acc.append(sg.build_cnc_hex_bolt_xz(48.0 * math.cos(ang), z_gc + 48.0 * math.sin(ang), 8.8, r_head=3.0, depth=1.8))

    # UNOBSTRUCTED Swiss Curved-Spoke Gear Train (ZERO bar slicing across front!)
    # Structural chassis sits strictly recessed at central Y = ±1.6 mm behind the proud gears!
    rear_spider = sg.batch_union([
        mf.Manifold.cube([94.0, 3.0, 7.5], center=True).translate([0.0, 0.0, z_gc]),
        mf.Manifold.cube([9.0, 3.0, 96.0], center=True).translate([0.0, 0.0, z_gc]),
    ])
    swiss_flat = ck.make_swiss_curved_spoke_gear_flat(
        cx=0.0, cy=0.0, module=2.05, n_teeth=22, z_bot=-0.25, z_top=4.6,
        n_spokes=5, rim_width=3.2, hub_r=6.8, hub_z_extra=1.2, corbel_lower_teeth=0.0,
    ).scale([1.0 / ck.XC, 1.0, 1.0])
    swiss_main = sg.orient_xy_relief_to_xz_bilateral(swiss_flat, 0.0, z_gc, y_offset=0.0, mirror_both_sides=True)
    coax_pinion = sg.build_involute_gear_xz(0.0, z_gc, module=1.55, n_teeth=12, half_thick_y=7.0, n_spokes=0, rim_width=2.4, hub_r=5.5)
    sat_r = sg.build_involute_gear_xz(30.5, z_gc, module=1.45, n_teeth=12, half_thick_y=5.8, n_spokes=4, rim_width=2.1, hub_r=4.2, phase_rad=0.25)
    sat_diag = sg.build_involute_gear_xz(-19.5, z_gc + 21.5, module=1.28, n_teeth=11, half_thick_y=5.0, n_spokes=4, rim_width=1.9, hub_r=3.4)
    sat_diag2 = sg.build_involute_gear_xz(+19.5, z_gc - 21.5, module=1.28, n_teeth=11, half_thick_y=5.0, n_spokes=4, rim_width=1.9, hub_r=3.4)
    # Proud arched horological Balance-Cock Bridge arching CLEANLY OVER the gears at Y = ±8.8 mm!
    tb_pts = sg.sample_bezier_3d([-47.0, 7.6, z_gc], [-22.0, 10.2, z_gc + 12.0], [22.0, 10.2, z_gc - 12.0], [47.0, 7.6, z_gc], 44)
    tb_hw = 3.6 + 2.2 * np.exp(-((np.linspace(-1.0, 1.0, 44) / 0.30) ** 2))
    tb_arm = sg.sweep_3d_sculpted_arm(tb_pts, tb_hw, np.full(44, 2.4), profile="cnc_hex")
    chaton_c = sg.revolve_profile_rz([(0.0, -11.8), (5.4, -11.8), (7.8, -9.2), (9.4, -6.8), (9.4, 6.8), (7.8, 9.2), (5.4, 11.8), (0.0, 11.8)], segs=36).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])

    # Tapered Forged-Ribbon S-Quillons starting CLEANLY at OUTER BEZEL (`X = ±46`, ZERO gear collision!)
    ts_q = np.linspace(0.0, 1.0, 36)
    q_pts_r = sg.sample_bezier_3d([46.0, 0.0, z_gc], [78.0, 0.0, z_gc + 4.0], [108.0, 0.0, z_gc + 20.0], [126.0, 0.0, z_gc + 44.0], 36)
    q_pts_l = sg.sample_bezier_3d([-46.0, 0.0, z_gc], [-78.0, 0.0, z_gc - 4.0], [-108.0, 0.0, z_gc - 20.0], [-126.0, 0.0, z_gc - 44.0], 36)
    q_hw = 7.4 * (1.0 - 0.56 * ts_q) + 1.6 * np.exp(-((ts_q - 0.88) / 0.10) ** 2)
    q_hh = 5.4 * (1.0 - 0.42 * ts_q)
    q_r = sg.sweep_3d_sculpted_arm(q_pts_r, q_hw, q_hh, profile="gothic_keel")
    q_l = sg.sweep_3d_sculpted_arm(q_pts_l, q_hw, q_hh, profile="gothic_keel")
    q_fin_r = sg.revolve_profile_rz([(0.0, 0.0), (6.0, 2.5), (9.4, 7.5), (6.4, 13.0), (0.0, 18.0)], segs=24).rotate([0.0, 48.0, 0.0]).translate([124.0, 0.0, z_gc + 42.0])
    q_fin_l = sg.revolve_profile_rz([(0.0, 0.0), (6.0, 2.5), (9.4, 7.5), (6.4, 13.0), (0.0, 18.0)], segs=24).rotate([0.0, -132.0, 0.0]).translate([-124.0, 0.0, z_gc - 42.0])

    # WIDE BEVELED BAROQUE SWEPT-HILT RIBBONS + SECONDARY ESCAPEMENT GEAR NESTLED INSIDE LOWER KNUCKLE LOOP!
    ts_k = np.linspace(0.0, 1.0, 56)
    kb_pts = sg.sample_bezier_3d([48.0, 0.0, z_gc - 2.0], [108.0, 10.0, 212.0], [100.0, 8.0, 114.0], [16.0, 0.0, 84.0], 56)
    kb = sg.sweep_3d_sculpted_arm(kb_pts, 4.2 + 3.4 * np.sin(math.pi * ts_k), 5.4 + 2.4 * np.sin(math.pi * ts_k), profile="gothic_keel")
    # Secondary inner scroll rib branching off knuckle-bow to cradle a secondary ESCAPEMENT GEAR (`(72, 4, 168)`)!
    sec_pts = sg.sample_bezier_3d([44.0, 2.0, 232.0], [72.0, 8.0, 206.0], [76.0, 8.0, 152.0], [52.0, 4.0, 118.0], 36)
    sec_rib = sg.sweep_3d_sculpted_arm(sec_pts, 3.2 + 1.8 * np.sin(np.linspace(0, math.pi, 36)), 4.6, profile="gothic_keel")
    sec_ring = sg.sweep_3d_sculpted_arm(
        np.column_stack([76.0 + 18.0 * np.cos(np.linspace(0, 2 * math.pi, 56, endpoint=False)), np.full(56, 6.0), 172.0 + 18.0 * np.sin(np.linspace(0, 2 * math.pi, 56, endpoint=False))]),
        2.8, 3.6, profile="cnc_hex", closed_loop=True,
    )
    sec_gear = sg.build_involute_gear_xz(76.0, 172.0, module=1.18, n_teeth=12, half_thick_y=3.2, n_spokes=4, rim_width=1.8, hub_r=3.4).translate([0.0, 6.0, 0.0])

    # Sweeping 3D Hand-Cup Side Rings bowing generously in ±Y (`±50 mm`) as wide beveled Baroque ribbons!
    t_sr = np.linspace(0.0, math.pi, 52)
    sr1_pts = np.column_stack([-44.0 * np.cos(t_sr) + 18.0 * np.sin(t_sr), +52.0 * np.sin(t_sr), z_gc - 10.0 + 18.0 * np.sin(t_sr)])
    sr_back = np.column_stack([-40.0 * np.cos(t_sr), -36.0 * np.sin(t_sr), z_gc - 4.0 + 12.0 * np.sin(t_sr)])
    swept_bars = [
        sg.sweep_3d_sculpted_arm(sr1_pts, 3.6 + 2.4 * np.sin(t_sr), 5.6, profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(sr_back, 3.2 + 1.8 * np.sin(t_sr), 4.6, profile="gothic_keel"),
    ]

    # Stepped Square Bolted Ricasso Yoke + Pas d'Ane Finger Arches (`Z = 296..356`)!
    yoke_poly = [(-32.0, 294.0), (-20.0, 300.0), (0.0, 302.0), (20.0, 300.0), (32.0, 294.0), (26.0, 326.0), (19.0, 352.0), (-19.0, 352.0), (-26.0, 326.0)]
    yoke = sg.make_beveled_xz_cutter(yoke_poly, half_depth_y=11.8, bevel_out=-2.4, bevel_y=8.8)
    yoke_bolts = [sg.build_cnc_hex_bolt_xz(xb, zb, 11.8, r_head=3.0, depth=1.8) for xb, zb in ((-16.0, 314.0), (16.0, 314.0), (-13.0, 336.0), (13.0, 336.0))]
    pda_pts = sg.sample_bezier_3d([22.0, 0.0, z_gc + 10.0], [46.0, 8.0, z_gc + 38.0], [40.0, 6.0, z_gc + 76.0], [18.0, 0.0, 346.0], 32)
    pda_r = sg.sweep_3d_sculpted_arm(pda_pts, 3.6, 4.8, profile="cnc_hex")

    guard = sg.batch_union([
        outer_bezel, mid_bezel, *bezel_acc, rear_spider, swiss_main, coax_pinion,
        sat_r, sg.mirror_x(sat_r), sat_diag, sat_diag2, tb_arm, sg.mirror_y(tb_arm), chaton_c,
        q_r, q_l, q_fin_r, q_fin_l, kb, sec_rib, sec_ring, sec_gear, *swept_bars,
        yoke, *yoke_bolts, pda_r, sg.mirror_x(pda_r),
    ])

    # 4. RAZOR-CRISP STEPPED SQUARE RICASSO -> SHARP HOLLOW-DIAMOND RAPIER BLADE w/ Skeletonized Forte Slots!
    def rapier_prof(u: float):
        if u < 0.065:
            # Distinct crisp rectangular/hexagonal ricasso seat (`±19.5 mm`)
            w = 19.5
            ht = 9.2
            return -w, +w, 0.0, ht, 0.0, 0.0
        t = (u - 0.065) / 0.935
        w = 18.0 * (1.0 - 0.87 * (t ** 0.92))
        ht = 8.8 * (1.0 - 0.62 * (t ** 0.94))
        fw = 0.42 if (0.04 < t < 0.72) else 0.0
        fd = 0.42 * (math.sin(math.pi * (t - 0.04) / 0.68) ** 0.42) if (0.04 < t < 0.72) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(334.0, 756.0, rapier_prof, section_kind="hollow_ground", n_steps=136, edge_half_t=0.95, hollow_k=0.52)
    # 3 graduated crisp beveled skeletonized horological forte slots above the ricasso!
    slots = sg.build_skeletonized_slot_cutters([
        (0.0, 384.0, 444.0, 3.6), (0.0, 456.0, 508.0, 2.8), (0.0, 520.0, 560.0, 2.0),
    ], half_depth_y=14.0, bevel_out=1.55)
    blade = blade - slots
    return sg.batch_union([pom, grip_core, *wires, f_bot, f_top_neck, guard, blade])


def build_b3_kumiko_katana_r04() -> mf.Manifold:
    """
    R04 Major Upgrade for C04 Shogun Imperial Kumiko & Dragon Katana (`7.8+/10` target!):
      - KILLS hockey-puck occlusion -> Slim 7.2 mm Open-Through Ceremonial `Asanoha` Kumiko Tsuba
        (`112 x 104 mm`!) w/ proud star joinery bars, scalloped perimeter bosses & stepped `seppa`!
      - True Flattened-Oval Hourglass `Rikko`-Waisted Tsuka (`1.77:1` aspect ratio, `waist_pinch = 0.22`)
        w/ crisp Darboux diamond `tsuka-ito` wrap + Kumiko-trimmed sculpted `fuchi` & `kashira`!
      - Tall Prominent Angled Wedge `Habaki` (`44 mm` tall!) clearly visible above `seppa` stack!
      - Crisp geometric `yokote` ridge line separating the `bo-hi` blade body from the `kissaki` tip!
    """
    # 1. Authentic Flattened-Oval `Rikko`-Waisted Gently Curved Japanese Tsuka (`Z = 16..284`)!
    grip_c = sg.SwordGripCarrier(
        16.0, 284.0, rx_mid=20.0, ry_mid=11.4, waist_pinch=0.22,
        curve_x_fn=lambda s: 9.5 * ((1.0 - s) ** 1.65),
    )
    grip = sg.build_tsuka_maki_grip(grip_c, n_diamonds=13, tape_w=7.6, tape_thk=1.65, add_menuki=True)

    # Decorated Sculpted `Kashira` Pommel Cap (`Z = 0..26`) & `Fuchi` Collar (`Z = 266..288`) w/ twisted rope trim!
    kashira_body = sg.revolve_profile_rz(
        [(0.0, 0.0), (0.70, 2.0), (0.98, 6.5), (1.08, 12.0), (1.08, 22.0), (0.98, 26.0), (0.0, 26.0)],
        segs=72, scale_x=21.2, scale_y=12.4, z_offset=0.0,
    ).translate([9.5, 0.0, 0.0])
    kashira_rope = sg.build_oval_twisted_rope_ring(20.0, 21.8, 12.8, n_twists=22, strand_r=1.35, cx_offset=9.5)
    fuchi_body = sg.build_oval_ferrule_collar(276.0, 22.0, 21.6, 12.8, style="japanese_fuchi", segs=72, cx_offset=0.0)
    fuchi_rope = sg.build_oval_twisted_rope_ring(268.0, 22.0, 13.0, n_twists=22, strand_r=1.35, cx_offset=0.0)

    # 2. Slim 7.2 mm Open-Pierced Ceremonial `Asanoha` Kumiko Tsuba (`112x104 mm` — ZERO hockey-puck!)
    tsuba = sg.build_kumiko_tsuba(z_center=294.0, outer_rx=56.0, outer_ry=52.0, thick_z=7.2, n_petals=8, style="asanoha")

    # 3. Prominent Tall Sloped-Wedge Japanese `Habaki` (`44 mm` tall rising boldly above `seppa`!)
    habaki = sg.build_sculpted_habaki(299.0, height=44.0, x_edge=-20.5, x_spine=18.5, half_thick=9.4)
    # Crisp horizontal `machi` goldsmith collar bead at base of habaki
    habaki_bead = sg.build_oval_ferrule_collar(302.5, 4.6, 20.6, 10.6, style="beaded_molding", segs=64)

    # 4. True Curved `sori` Katana Blade (`Z = 332..1068`) w/ Razor `shinogi`, Deep `bo-hi`, & Sharp `yokote`!
    us_c = np.linspace(0.0, 1.0, 168)
    z_line = 332.0 + 736.0 * us_c
    x_line = 46.0 * (us_c ** 1.85)
    cline = np.column_stack([x_line, z_line])

    def katana_prof(u: float):
        if u < 0.875:
            w_ed = 19.2 * (1.0 - 0.19 * (u / 0.875))
            w_sp = 16.6 * (1.0 - 0.19 * (u / 0.875))
            x_r = +0.26 * w_sp
            ht = 7.8 * (1.0 - 0.42 * (u ** 1.08))
        else:
            t = (u - 0.875) / 0.125
            w_ed = 15.5 * (1.0 - 0.93 * (t ** 1.38))
            w_sp = 13.4 * (1.0 - 0.86 * (t ** 1.92))
            # Crisp Yokote shoulder facet step transitioning cleanly into Kissaki!
            x_r = +0.26 * w_sp * (1.0 - 0.55 * (t ** 0.75))
            ht = 4.55 * (1.0 - 0.58 * (t ** 1.15))
        fw = 0.28 if (0.03 < u < 0.845) else 0.0
        fd = 0.52 * (math.sin(math.pi * (u - 0.03) / 0.815) ** 0.24) if (0.03 < u < 0.845) else 0.0
        return -w_ed, +w_sp, x_r, ht, fw, fd

    blade = sg.build_curved_spine_blade(cline, katana_prof, section_kind="katana_shinogi", edge_half_t=0.92)
    return sg.batch_union([kashira_body, kashira_rope, grip, fuchi_body, fuchi_rope, tsuba, habaki, habaki_bead, blade])


def build_b4_abyssal_bone_r04() -> mf.Manifold:
    """
    R04 Major Upgrade for C05 Abyssal Ossuary Bone & Coral Recurve Warblade (`7.6+/10` target!):
      - KILLS paper-thin comb tines & guard collision -> 10 HEAVY SCULPTED ARTICULATED BONE-RIB PLATES
        (`>= 2.6 mm` printable blunted claw tips!) emerging from a CONTINUOUS FUSED DORSAL BONE SPINE
        starting cleanly at `u = 0.20` (100% clear of the guard horns!).
      - KILLS faceted center cube & vertical noodle horns -> Unified Continuous Organic Horned-Skull /
        Sacral Bone Crest Crossguard w/ clean chamfered oval eye-fenestrations & sculpted zygomatic brow ridges!
      - Broadens the forward heavy cleaver/falchion belly + deep sculpted marrow fuller (kills sloppy cutouts!)
      - Continuous organic curved bone-claw pommel (kills crude octagon block & stray stub!).
    """
    # STAGE 1: Unified Organic Horned-Skull / Sacral Bone Guard & Spine Core (`smax` webbed bone!)
    curves = []
    s_g = np.linspace(0.0, 1.0, 40)
    z_g = 58.0 + s_g * 222.0
    cx_g = 8.0 * np.sin(math.pi * s_g) + 3.0 * (1.0 - s_g)
    curves.append((np.column_stack([cx_g, np.zeros_like(z_g), z_g]), np.full_like(z_g, 11.8)))

    # Smooth organic sacral skull-arch crossguard (`Z = 252..354`) enclosing 2 clean chamfered eye sockets!
    g_r_top = sg.sample_bezier_3d([4.0, 0.0, 294.0], [46.0, 0.0, 304.0], [82.0, 0.0, 326.0], [104.0, 0.0, 356.0], 16)
    g_r_bot = sg.sample_bezier_3d([6.0, 0.0, 256.0], [46.0, 0.0, 266.0], [74.0, 0.0, 286.0], [88.0, 0.0, 318.0], 16)
    g_l_top = sg.sample_bezier_3d([-4.0, 0.0, 290.0], [-44.0, 0.0, 286.0], [-78.0, 0.0, 298.0], [-98.0, 0.0, 324.0], 16)
    g_l_bot = sg.sample_bezier_3d([-6.0, 0.0, 256.0], [-42.0, 0.0, 258.0], [-68.0, 0.0, 270.0], [-82.0, 0.0, 294.0], 16)
    # Sculpted organic nasal/sacral central bone bridge rising smoothly into the blade root (kills raw cube!)
    g_skull = sg.sample_bezier_3d([0.0, 0.0, 256.0], [0.0, 0.0, 280.0], [0.0, 0.0, 304.0], [0.0, 0.0, 328.0], 12)
    curves.extend([
        (g_r_top, np.linspace(12.2, 5.8, 16)), (g_r_bot, np.linspace(8.2, 5.2, 16)),
        (g_l_top, np.linspace(11.8, 5.6, 16)), (g_l_bot, np.linspace(8.0, 5.0, 16)),
        (g_skull, np.linspace(15.5, 11.0, 12)),
    ])
    # Clean bold oval eye-fenestrations punched smoothly through the webbed sacral wing arches!
    windows = [(52.0, 0.0, 292.0, 12.5, 30.0, 14.5), (-48.0, 0.0, 278.0, 11.5, 30.0, 12.0)]
    organic_core = sg.build_smax_organic_skeleton(
        curves, blend_k=5.8, pores_xyzr=windows, pore_k=2.0,
        flute_amp=0.0, edge_length=1.60, taubin_steps=10, max_tris=95_000,
    )

    # STAGE 2: Post-Taubin Razor Osteology (Vertebrae Grip, Swept Brow Ridges, Unified Claw Pommel!)
    crisp_parts: list[mf.Manifold] = []

    # 7 Articulated Sculpted Vertebrae along grip (`Z = 66..268`)
    for k in range(7):
        sk = 0.06 + k * 0.145
        zk = 58.0 + sk * 222.0
        cxk = 8.0 * math.sin(math.pi * sk) + 3.0 * (1.0 - sk)
        vert = sg.revolve_profile_rz(
            [(0.0, -13.0), (15.8, -13.0), (17.8, -8.5), (12.8, 0.0), (17.8, 8.5), (15.8, 13.0), (0.0, 13.0)],
            segs=8, scale_x=1.16, scale_y=0.92, z_offset=zk,
        ).rotate([0.0, 0.0, 22.5]).translate([cxk, 0.0, 0.0])
        sp_pts = sg.sample_bezier_3d([cxk + 8.0, 0.0, zk - 6.0], [cxk + 22.0, 0.0, zk - 1.0], [cxk + 28.0, 0.0, zk + 6.0], [cxk + 18.0, 0.0, zk + 14.0], 16)
        spinous = sg.sweep_3d_sculpted_arm(sp_pts, np.linspace(5.2, 1.3, 16), np.linspace(5.4, 1.3, 16), profile="gothic_keel")
        crisp_parts.extend([vert, spinous])

    # Single Commanding Sweeping Curved Tail-Vertebra Claw Pommel (`Z = 0..64`, ZERO crude octagon or stray stub!)
    claw_pts = sg.sample_bezier_3d([4.0, 0.0, 64.0], [-4.0, 0.0, 34.0], [-36.0, 0.0, 6.0], [-82.0, 0.0, 24.0], 36)
    crisp_parts.append(sg.sweep_3d_sculpted_arm(claw_pts, np.linspace(15.5, 1.8, 36), np.linspace(13.5, 1.6, 36), profile="gothic_keel"))

    # Crisp Zygomatic Brow Ridges & Sweeping Horned Antler Guard Arms (ZERO vertical noodle clutter!)
    horn_specs = [
        # Right primary sweeping horn (`+X` sweeps cleanly OUTWARD away from blade spine!)
        (sg.sample_bezier_3d([10.0, 0.0, 296.0], [66.0, 0.0, 316.0], [116.0, 0.0, 354.0], [134.0, 0.0, 412.0], 32), 11.0, 1.6),
        # Right lower counter-fang
        (sg.sample_bezier_3d([54.0, 0.0, 268.0], [88.0, 0.0, 264.0], [114.0, 0.0, 250.0], [128.0, 0.0, 226.0], 22), 7.0, 1.5),
        # Left sweeping counter-antler horn
        (sg.sample_bezier_3d([-10.0, 0.0, 290.0], [-64.0, 0.0, 294.0], [-110.0, 0.0, 326.0], [-122.0, 0.0, 378.0], 30), 10.6, 1.6),
        # Left lower counter-fang
        (sg.sample_bezier_3d([-52.0, 0.0, 264.0], [-84.0, 0.0, 258.0], [-108.0, 0.0, 244.0], [-118.0, 0.0, 222.0], 22), 6.8, 1.5),
    ]
    for pts_h, r0, r1 in horn_specs:
        nh = len(pts_h)
        crisp_parts.append(sg.sweep_3d_sculpted_arm(pts_h, np.linspace(r0, r1, nh), np.linspace(r0 * 0.88, r1, nh), profile="gothic_keel"))

    # Clean Zygomatic Brow Ridge framing the central sacral skull bridge on BOTH ±Y faces!
    for sy in (+1.0, -1.0):
        brow = sg.sample_bezier_3d([-48.0, sy * 10.5, 292.0], [-18.0, sy * 15.5, 312.0], [18.0, sy * 15.5, 316.0], [52.0, sy * 10.5, 304.0], 28)
        crisp_parts.append(sg.sweep_3d_sculpted_arm(brow, 3.6 + 2.4 * np.sin(np.linspace(0, math.pi, 28)), 4.2, profile="gothic_keel"))

    # STAGE 3: BROAD HEAVY FALCHION/CLEAVER WARBLADE + FUSED DORSAL BONE SPINE + 10 HEAVY RIB PLATES!
    z_bl0, bl_len = 290.0, 816.0

    def _cx_w(u: float):
        # Sweeping forward-bellied dark-fantasy falchion/reaver curve!
        cx = 24.0 * math.sin(1.18 * math.pi * u) - 16.0 * (u ** 1.85)
        # Dramatic broad cleaver belly swelling outward across mid-upper blade (`u = 0.30..0.78`)!
        belly = 1.0 + 0.30 * (math.sin(math.pi * (u ** 0.85)) ** 1.3)
        w = 43.0 * (1.0 - 0.88 * (u ** 1.48)) * belly
        return cx, w

    def cleaver_prof(u: float):
        cx, w = _cx_w(u)
        ht = 10.8 * (1.0 - 0.56 * (u ** 1.08))
        # Deep crisp marrow fuller along the broad blade cheek!
        fw = 0.38 if (0.08 < u < 0.84) else 0.0
        fd = 0.52 * (math.sin(math.pi * (u - 0.08) / 0.76) ** 0.42) if (0.08 < u < 0.84) else 0.0
        return cx - w * 1.15, cx + w * 0.85, cx + 0.16 * w, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, cleaver_prof, section_kind="hollow_ground", n_steps=148, hollow_k=0.50)

    # CONTINUOUS FUSED DORSAL BONE-SPINE RIDGE running along the entire back of the blade (`u = 0.05..0.84`)!
    us_sp = np.linspace(0.05, 0.84, 72)
    sp_spine_pts = []
    for u in us_sp:
        cx, w = _cx_w(float(u))
        sp_spine_pts.append([cx + w * 0.72, 0.0, z_bl0 + float(u) * bl_len])
    crisp_parts.append(sg.sweep_3d_sculpted_arm(np.asarray(sp_spine_pts), np.linspace(8.2, 3.2, 72), np.linspace(9.4, 3.6, 72), profile="gothic_keel"))

    # 10 HEAVY, SCULPTED ARTICULATED BONE-RIB PLATES (`>= 2.6 mm` tips, starting CLEANLY at `u = 0.20` — ZERO guard collision!)
    for idx_t, u_t in enumerate(np.linspace(0.20, 0.76, 10)):
        sc = 1.42 - 0.085 * idx_t
        cx_t, w_t = _cx_w(float(u_t))
        z_t = z_bl0 + float(u_t) * bl_len
        x_root = cx_t + w_t * 0.58
        t_pts = sg.sample_bezier_3d(
            [x_root - 6.0, 0.0, z_t - 12.0 * sc],
            [x_root + 14.0 * sc, 0.0, z_t + 6.0 * sc],
            [x_root + 26.0 * sc, 0.0, z_t + 22.0 * sc],
            [x_root + 30.0 * sc, 0.0, z_t + 44.0 * sc],
            20,
        )
        # Thick sculpted rib-claw fin (`11.0 mm` socket root -> `2.2 mm` sturdy printable curved tip!)
        crisp_parts.append(sg.sweep_3d_sculpted_arm(t_pts, np.linspace(9.5 * sc, 1.55, 20), np.linspace(7.8 * sc, 1.45, 20), profile="gothic_keel"))

    # Crisp aggressive serrated ricasso choil notches along lower cutting edge (clean, zero ragged holes!)
    choil_cuts = []
    for u_n in (0.10, 0.145, 0.19):
        cxn, wn = _cx_w(u_n)
        zn = z_bl0 + u_n * bl_len
        x_ed = cxn - wn * 1.15
        choil_cuts.append(sg.make_beveled_xz_cutter([(x_ed - 8.0, zn - 7.5), (x_ed + 11.5, zn), (x_ed - 8.0, zn + 7.5)], half_depth_y=16.0, bevel_out=1.4, bevel_y=1.6))
    blade = sg.batch_diff(blade, choil_cuts)

    return sg.batch_union([organic_core, *crisp_parts, blade])


# ==============================================================================
# ROUND 05: 3-LAYER PARALLAX, ARCHITECTURAL GOTHIC PEDIMENT, UNOBSTRUCTED DIAL,
#           ENGRAVED HABAKI & CORTICAL POROUS BONE OSTEOLOGY (`8.0–8.4+/10`!)
# ==============================================================================
def build_b1_cathedral_r05() -> mf.Manifold:
    """
    R05 Overhaul for C01 Cathedral Reliquary Greatsword (Directly answers ALL 4 R04 defects!):
      - KILLS blobby scalloped ricasso & weak almond hole -> Concave-swept razor architectural
        Gothic parrying shoulders (`Pariershaken`) framing a DEEP RECESSED (`3.2 mm`!) Lancet Bay
        with crisp vertical Gothic stone mullions & a miniature recessed trefoil rose insert!
      - Builds the signature TOWERING SHARP TRIANGULAR GOTHIC PEDIMENT / SPIRE GABLE with crisp
        crocket ridges soaring cleanly above the 8-petal Rose Window onto the ricasso!
      - Deletes the rogue floating lower wire loop -> Heavy solid arched cathedral corbel brackets
        + miniature gothic spire pinnacles crowning the upper cornice of both guard wings!
      - Widens blade chord +14% (`96 mm` broad greatsword!) w/ crisp flat-bottomed fuller & replaces
        beaded center grip ring with a sharp stepped octagonal Gothic collar!
    """
    pom_parts: list[mf.Manifold] = []
    pom_parts.append(sg.revolve_profile_rz(
        [(0.0, 0.0), (5.5, 8.5), (15.0, 19.0), (28.5, 29.0), (32.5, 35.0), (27.5, 43.0), (0.0, 43.0)],
        segs=8, scale_x=1.08, scale_y=0.92,
    ).rotate([0.0, 0.0, 22.5]))
    pom_parts.append(sg.revolve_profile_rz(
        [(0.0, 82.0), (29.0, 82.0), (34.5, 88.0), (31.0, 94.0), (26.5, 100.0), (22.5, 110.0), (0.0, 110.0)],
        segs=8, scale_x=1.08, scale_y=0.92,
    ).rotate([0.0, 0.0, 22.5]))
    pom_parts.append(sg.revolve_profile_rz([(0.0, 38.0), (13.0, 38.0), (13.0, 86.0), (0.0, 86.0)], segs=8).rotate([0.0, 0.0, 22.5]))
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        sx, sy = math.cos(ang), math.sin(ang)
        p_pts = np.array([[sx * 26.0 * 1.08, sy * 26.0 * 0.92, 36.0], [sx * 27.5 * 1.08, sy * 27.5 * 0.92, 62.0], [sx * 27.0 * 1.08, sy * 27.0 * 0.92, 86.0]])
        pom_parts.append(sg.sweep_3d_sculpted_arm(p_pts, 5.4, 5.4, profile="gothic_keel"))
        a_next = math.radians((k + 1) * 90.0 + 45.0)
        a_mid = math.radians(k * 90.0 + 90.0)
        p0 = [26.5 * 1.08 * math.cos(ang), 26.5 * 0.92 * math.sin(ang), 68.0]
        p1 = [26.5 * 1.08 * math.cos(a_next), 26.5 * 0.92 * math.sin(a_next), 68.0]
        pm = [26.0 * 1.08 * math.cos(a_mid), 26.0 * 0.92 * math.sin(a_mid), 83.0]
        pom_parts.append(sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d(p0, [0.5 * (p0[0] + pm[0]), 0.5 * (p0[1] + pm[1]), 77.0], pm, pm, 10), 3.2, 3.2, profile="gothic_keel"))
        pom_parts.append(sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d(p1, [0.5 * (p1[0] + pm[0]), 0.5 * (p1[1] + pm[1]), 77.0], pm, pm, 10), 3.2, 3.2, profile="gothic_keel"))
    pom = sg.batch_union(pom_parts)

    grip_c = sg.SwordGripCarrier(104.0, 332.0, rx_mid=22.4, ry_mid=16.8, waist_pinch=0.14)
    grip = sg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=3.4, twist_deg=0.0, n_annulets=0)
    f_bot = sg.build_oval_ferrule_collar(112.0, 18.0, 24.0, 18.4, style="cathedral_stepped", segs=8)
    f_mid = sg.build_oval_ferrule_collar(218.0, 16.0, 24.2, 18.6, style="cathedral_stepped", segs=8)
    f_top = sg.build_oval_ferrule_collar(322.0, 20.0, 25.4, 19.6, style="cathedral_stepped", segs=8)

    z_gc = 348.0
    u_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc + 19.0], [46.0, 0.0, z_gc + 15.0], [98.0, 0.0, z_gc + 24.0], [140.0, 0.0, z_gc + 38.0], n=42)
    l_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc - 19.0], [46.0, 0.0, z_gc - 16.0], [100.0, 0.0, z_gc - 2.0], [142.0, 0.0, z_gc + 14.0], n=42)
    u_beam = sg.sweep_3d_sculpted_arm(u_pts, np.linspace(6.6, 4.6, 42), np.linspace(14.0, 8.2, 42), profile="gothic_keel")
    l_beam = sg.sweep_3d_sculpted_arm(l_pts, np.linspace(6.6, 4.6, 42), np.linspace(14.0, 8.2, 42), profile="gothic_keel")

    # Solid Arched Cathedral Corbel Brackets anchoring the inner wing underside cleanly into `f_top` (kills dangling wire!)
    corbel_poly = [(18.0, 310.0), (58.0, z_gc - 14.0), (58.0, z_gc - 2.0), (18.0, z_gc - 4.0)]
    corbel_cut = mf.Manifold.cylinder(28.0, 20.0, 20.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([44.0, 14.0, 308.0])
    corbel = mf.Manifold.extrude(mf.CrossSection([corbel_poly]), 14.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 7.0, 0.0]) - corbel_cut

    poly_w = [(float(p[0]), float(p[2])) for p in l_pts[6:]] + [(float(p[0]), float(p[2])) for p in u_pts[6:][::-1]]
    wing_web = mf.Manifold.extrude(mf.CrossSection([poly_w]), 11.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 5.7, 0.0])
    lancet_cuts, lancet_frames, pinnacles = [], [], []
    for idx_l in (13, 22, 31):
        p_lo, p_hi = l_pts[idx_l], u_pts[idx_l]
        xc = 0.5 * (float(p_lo[0]) + float(p_hi[0]))
        zb, zt = float(p_lo[2]) + 4.0, float(p_hi[2]) - 3.8
        hw = 7.8 if idx_l < 26 else 6.2
        arc_pts = [(xc - hw, zb), (xc + hw, zb), (xc + hw, zb + 0.50 * (zt - zb)), (xc + hw * 0.55, zb + 0.80 * (zt - zb)), (xc, zt), (xc - hw * 0.55, zb + 0.80 * (zt - zb)), (xc - hw, zb + 0.50 * (zt - zb))]
        lancet_cuts.append(sg.make_beveled_xz_cutter(arc_pts, half_depth_y=14.0, bevel_out=1.8, bevel_y=2.4))
        f_loop = np.array([[px, 0.0, pz] for px, pz in arc_pts])
        lancet_frames.append(sg.sweep_3d_sculpted_arm(f_loop, 2.0, 7.4, profile="gothic_keel", closed_loop=True))
    for idx_p, h_pin in ((17, 22.0), (26, 20.0), (36, 26.0)):
        pp = u_pts[idx_p]
        pin = sg.revolve_profile_rz([(0.0, 0.0), (5.8, 0.0), (6.4, 4.0), (4.6, 8.0), (3.2, h_pin * 0.72), (0.0, h_pin)], segs=8).translate([float(pp[0]), 0.0, float(pp[2]) + 1.5])
        pinnacles.append(pin)
    wing_web = sg.batch_diff(wing_web, lancet_cuts)

    q_cap = sg.revolve_profile_rz([(0.0, 0.0), (15.5, 0.0), (17.5, 6.5), (12.0, 12.0), (16.8, 18.0), (9.5, 27.0), (0.0, 38.0)], segs=8, scale_x=0.72, scale_y=1.18).rotate([0.0, 68.0, 0.0]).translate([136.0, 0.0, z_gc + 26.0])
    wing_r = sg.batch_union([u_beam, l_beam, corbel, wing_web, *lancet_frames, *pinnacles, q_cap])

    hub_shell = sg.revolve_profile_rz([(0.0, -19.5), (29.0, -19.5), (35.0, -14.0), (35.0, 14.0), (29.0, 19.5), (0.0, 19.5)], segs=8).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    rec_cav = mf.Manifold.cylinder(7.5, 26.0, 24.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 20.0, z_gc])
    hub_shell = sg.batch_diff(hub_shell, [rec_cav, sg.mirror_y(rec_cav)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=25.5, z_t1=8.2, z_t2=5.8, z_t3=4.0)
    rose_bilat = sg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=12.4, mirror_both_sides=True)

    # TOWERING SHARP TRIANGULAR GOTHIC PEDIMENT / SPIRE GABLE w/ Crocket Ridges rising above the Rose (`Z = 368..454`)!
    ped_poly = [(-40.0, 366.0), (40.0, 366.0), (26.0, 404.0), (0.0, 448.0), (-26.0, 404.0)]
    ped_web = sg.make_beveled_xz_cutter(ped_poly, half_depth_y=13.4, bevel_out=-2.8, bevel_y=9.8)
    g_pts_r = sg.sample_bezier_3d([42.0, 0.0, 366.0], [28.0, 0.0, 400.0], [14.0, 0.0, 430.0], [0.0, 0.0, 456.0], 24)
    gable_r = sg.sweep_3d_sculpted_arm(g_pts_r, np.linspace(6.2, 3.6, 24), np.linspace(15.2, 12.0, 24), profile="gothic_keel")
    crockets = [sg.revolve_profile_rz([(0.0, 0.0), (5.2, 0.0), (3.0, 10.0), (0.0, 18.0)], segs=8).translate([0.0, 0.0, 452.0])]
    for frac in (0.28, 0.56, 0.80):
        pc = g_pts_r[int(frac * 23)]
        ck_r = sg.revolve_profile_rz([(0.0, 0.0), (4.2, 0.0), (2.2, 6.0), (0.0, 10.0)], segs=6).rotate([0.0, 48.0, 0.0]).translate([float(pc[0]) + 1.5, 0.0, float(pc[2])])
        crockets.extend([ck_r, sg.mirror_x(ck_r)])
    guard = sg.batch_union([wing_r, sg.mirror_x(wing_r), hub_shell, rose_bilat, ped_web, gable_r, sg.mirror_x(gable_r), *crockets])

    # Broad Authoritative Greatsword Blade (`96 mm` chord!) + Concave Architectural Shoulders + Deep Recessed Lancet Bay!
    z_bl0, bl_len = 368.0, 822.0

    def greatsword_prof(u: float):
        if u < 0.095:
            w = 42.0
        elif u < 0.130:
            t = (u - 0.095) / 0.035
            w = 42.0 + 16.0 * (t ** 1.45)
        elif u < 0.145:
            t = (u - 0.130) / 0.015
            w = 58.0 - 10.0 * t
        elif u < 0.80:
            t = (u - 0.145) / 0.655
            w = 48.0 * (1.0 - 0.29 * (t ** 1.06))
        else:
            t = (u - 0.80) / 0.20
            w = 34.0 * (1.0 - 0.94 * (t ** 1.24))
        ht = 11.8 * (1.0 - 0.54 * (u ** 1.08))
        fw = 0.34 if (0.24 < u < 0.78) else 0.0
        fd = 0.48 * (math.sin(math.pi * (u - 0.24) / 0.54) ** 0.30) if (0.24 < u < 0.78) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, greatsword_prof, section_kind="hex_fuller", n_steps=180, edge_half_t=1.05)

    # DEEP RECESSED (`3.4 mm` deep on BOTH faces, SOLID spine core!) Gothic Lancet Bay (`Z = 454..552`)
    zb_r, zt_r, hw_r = 454.0, 552.0, 14.5
    bay_poly = [(0.0, zb_r), (hw_r, zb_r + 12.0), (hw_r, zt_r - 28.0), (hw_r * 0.58, zt_r - 10.0), (0.0, zt_r), (-hw_r * 0.58, zt_r - 10.0), (-hw_r, zt_r - 28.0), (-hw_r, zb_r + 12.0)]
    bay_rec_pos = mf.Manifold.extrude(mf.CrossSection([bay_poly]), 8.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 13.8, 0.0])
    blade = sg.batch_diff(blade, [bay_rec_pos, sg.mirror_y(bay_rec_pos)])
    bay_loop = np.array([[px, 0.0, pz] for px, pz in bay_poly])
    bay_frame = sg.sweep_3d_sculpted_arm(bay_loop, 2.2, 11.4, profile="gothic_keel", closed_loop=True)
    mull_r = sg.sweep_3d_sculpted_arm(np.array([[5.4, 0.0, zb_r + 4.0], [5.4, 0.0, zt_r - 28.0]]), 1.5, 9.2, profile="gothic_keel")
    mini_rose = sg.orient_xy_relief_to_xz_bilateral(fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=9.6, z_outer=3.2, z_foils=2.4), 0.0, zt_r - 24.0, y_offset=6.8, mirror_both_sides=True)
    blade = sg.batch_union([blade, bay_frame, mull_r, sg.mirror_x(mull_r), mini_rose])

    return sg.batch_union([pom, grip, f_bot, f_mid, f_top, guard, blade])


def build_b2_clockwork_rapier_r05() -> mf.Manifold:
    """
    R05 Overhaul for C03 Clockwork Astrolabe Swept-Hilt Rapier (Directly answers ALL 4 R04 defects!):
      - KILLS mustache bar slicing across front of watch dial -> Front chronometer dial is 100%
        UNOBSTRUCTED 3-LAYER PARALLAX (solid recessed radial-engraved backplate + 4 interlocking
        fine-tooth watchmaker gears + stepped coin-notched outer bezel)!
      - Straight precision-turned horizontal quillons w/ knurled watch-winder finials seated cleanly
        BEHIND the unobstructed watch bezel plane!
      - KILLS clunky 4-rivet steam-valve clamp & generic pill-slots -> Slender Tapered Clockwork
        Filigree Ricasso Cage flowing seamlessly into a RAZOR-CRISP DIAMOND-SECTION RAPIER BLADE!
      - KILLS chunky pyramid spikes on armillary pommel -> Clean intersecting precision meridian rings
        + sleek turned terminal spire + parallel baroque scrollwork along the swept knuckle-bow!
    """
    def _hr_ring(rm: float, hw: float, hh: float) -> mf.Manifold:
        ths = np.linspace(0.0, 2.0 * math.pi, 120, endpoint=False)
        return sg.sweep_3d_sculpted_arm(np.column_stack([rm * np.cos(ths), np.zeros(120), rm * np.sin(ths)]), hw, hh, profile="cnc_hex", ref_normal=(0.0, 1.0, 0.0), closed_loop=True)

    zc_p, or_p = 44.0, 30.0
    pom_cage = sg.batch_union([
        _hr_ring(or_p, 3.6, 3.6),
        _hr_ring(or_p - 2.8, 2.8, 2.8).rotate([0.0, 0.0, 60.0]),
        _hr_ring(or_p - 2.8, 2.8, 2.8).rotate([0.0, 0.0, -60.0]),
        _hr_ring(or_p - 4.2, 2.6, 2.4).rotate([90.0, 0.0, 0.0]).rotate([16.0, -12.0, 0.0]),
        mf.Manifold.sphere(or_p * 0.40, circular_segments=40),
        mf.Manifold.cylinder(or_p * 2.15, 3.2, 3.2, circular_segments=24).translate([0.0, 0.0, -or_p * 1.05]),
    ]).translate([0.0, 0.0, zc_p])
    pom_gear = sg.build_involute_gear_xz(0.0, zc_p, module=1.60, n_teeth=16, half_thick_y=3.2, n_spokes=5, rim_width=2.4, hub_r=5.4)
    pom_fin = sg.revolve_profile_rz([(0.0, 0.0), (1.8, 4.0), (5.8, 9.5), (3.0, 13.5), (7.8, 17.5), (0.0, 17.5)], segs=48)
    pom_neck = sg.revolve_profile_rz([(0.0, 70.0), (10.5, 70.0), (14.0, 75.0), (11.5, 79.5), (17.0, 84.5), (19.0, 89.0), (17.0, 94.0), (0.0, 94.0)], segs=64)
    pom = sg.batch_union([pom_cage, pom_gear, pom_fin, pom_neck])

    grip_c = sg.SwordGripCarrier(90.0, 212.0, rx_mid=15.4, ry_mid=13.2, waist_pinch=0.16)
    grip_core = grip_c.build_core_manifold(n_theta=96, n_z=64, flute_count=24, flute_depth=0.42, flute_twist_deg=280.0)
    ts_w = np.linspace(0.0, 1.0, 152)
    zs_w = 100.0 + ts_w * 102.0
    env_w = np.minimum(1.0, np.minimum(ts_w, 1.0 - ts_w) / 0.05)
    wires = []
    for k in range(5):
        ths_k = (2.0 * math.pi * k / 5.0) + 2.0 * math.pi * 2.5 * ts_w
        pts_k = grip_c.eval_xyz(ths_k, zs_w, 0.72 * env_w)
        wires.append(sg.sweep_3d_sculpted_arm(pts_k, 1.05 * (0.4 + 0.6 * env_w), 1.05 * (0.4 + 0.6 * env_w), profile="round", ref_normal=(0.0, 0.0, 1.0)))
    f_bot = sg.build_oval_ferrule_collar(96.0, 14.0, 17.0, 14.8, style="cnc_chamfer", segs=84)
    f_top_neck = sg.revolve_profile_rz([(0.0, 196.0), (17.0, 196.0), (19.2, 202.0), (14.0, 209.0), (17.5, 216.0), (21.5, 224.0), (0.0, 224.0)], segs=64, scale_x=1.12, scale_y=0.86)

    z_gc = 262.0
    ths = np.linspace(0.0, 2.0 * math.pi, 144, endpoint=False)
    backplate = mf.Manifold.cylinder(4.4, 44.0, 44.0, circular_segments=96).rotate([90.0, 0.0, 0.0]).translate([0.0, 2.2, z_gc])
    ticks = []
    for k in range(24):
        a = 2.0 * math.pi * k / 24.0
        r0 = 33.5 if (k % 2 == 0) else 36.5
        p0 = [r0 * math.cos(a), 0.0, z_gc + r0 * math.sin(a)]
        p1 = [42.0 * math.cos(a), 0.0, z_gc + 42.0 * math.sin(a)]
        ticks.append(sg.sweep_3d_sculpted_arm(np.array([p0, 0.5 * (np.array(p0) + np.array(p1)), p1]), 1.1 if (k % 2 == 0) else 0.7, 3.6, profile="cnc_hex"))

    swiss_flat = ck.make_swiss_curved_spoke_gear_flat(
        cx=0.0, cy=0.0, module=1.88, n_teeth=24, z_bot=-0.25, z_top=5.4,
        n_spokes=6, rim_width=2.8, hub_r=6.4, hub_z_extra=1.2, corbel_lower_teeth=0.0,
    ).scale([1.0 / ck.XC, 1.0, 1.0])
    swiss_main = sg.orient_xy_relief_to_xz_bilateral(swiss_flat, 0.0, z_gc, y_offset=0.0, mirror_both_sides=True)
    coax_pinion = sg.build_involute_gear_xz(0.0, z_gc, module=1.45, n_teeth=14, half_thick_y=7.6, n_spokes=0, rim_width=2.2, hub_r=5.2)
    sat_1 = sg.build_involute_gear_xz(26.5, z_gc + 6.0, module=1.25, n_teeth=14, half_thick_y=6.4, n_spokes=5, rim_width=1.8, hub_r=3.8, phase_rad=0.20)
    sat_2 = sg.build_involute_gear_xz(-24.5, z_gc - 11.0, module=1.25, n_teeth=14, half_thick_y=6.4, n_spokes=5, rim_width=1.8, hub_r=3.8)
    sat_3 = sg.build_involute_gear_xz(-14.5, z_gc + 23.0, module=1.10, n_teeth=12, half_thick_y=5.8, n_spokes=4, rim_width=1.6, hub_r=3.0)
    chaton_c = sg.revolve_profile_rz([(0.0, -9.8), (4.6, -9.8), (6.6, -7.8), (8.0, -5.8), (8.0, 5.8), (6.6, 7.8), (4.6, 9.8), (0.0, 9.8)], segs=36).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])

    outer_bezel = sg.sweep_3d_sculpted_arm(np.column_stack([47.0 * np.cos(ths), np.zeros(144), z_gc + 47.0 * np.sin(ths)]), 5.2, 9.4, profile="cnc_hex", closed_loop=True)
    inner_step = sg.sweep_3d_sculpted_arm(np.column_stack([40.0 * np.cos(ths), np.zeros(144), z_gc + 40.0 * np.sin(ths)]), 2.2, 7.2, profile="cnc_hex", closed_loop=True)
    bezel_notches = []
    for k in range(36):
        a = 2.0 * math.pi * k / 36.0
        bezel_notches.append(mf.Manifold.cylinder(19.0, 1.35, 1.35, circular_segments=8).rotate([90.0, 0.0, 0.0]).translate([52.0 * math.cos(a), 9.5, z_gc + 52.0 * math.sin(a)]))

    q_rod_r = sg.revolve_profile_rz(
        [(0.0, 44.0), (6.8, 44.0), (8.2, 52.0), (5.4, 58.0), (4.6, 108.0), (7.6, 114.0), (7.6, 126.0), (5.4, 130.0), (2.4, 136.0), (0.0, 140.0)],
        segs=48,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_gc])
    q_flutes_r = sp.make_involute_spur_gear_flat(0.0, 0.0, module=0.95, n_teeth=18, z_bot=0.0, z_top=11.5, n_spokes=0, hollow_spokes=False, x_comp=1.0).rotate([0.0, 90.0, 0.0]).translate([114.2, 0.0, z_gc])
    q_r = sg.batch_union([q_rod_r, q_flutes_r])

    ts_k = np.linspace(0.0, 1.0, 56)
    kb_pts = sg.sample_bezier_3d([48.0, 0.0, z_gc - 2.0], [108.0, 10.0, 214.0], [100.0, 8.0, 116.0], [16.0, 0.0, 84.0], 56)
    kb = sg.sweep_3d_sculpted_arm(kb_pts, 4.0 + 3.0 * np.sin(math.pi * ts_k), 5.2 + 2.0 * np.sin(math.pi * ts_k), profile="gothic_keel")
    kb_in_pts = sg.sample_bezier_3d([46.0, 4.0, z_gc - 12.0], [88.0, 9.0, 206.0], [82.0, 7.0, 128.0], [34.0, 2.0, 94.0], 48)
    kb_in = sg.sweep_3d_sculpted_arm(kb_in_pts, 2.6 + 1.6 * np.sin(np.linspace(0, math.pi, 48)), 3.8, profile="gothic_keel")
    sec_ring = sg.sweep_3d_sculpted_arm(
        np.column_stack([76.0 + 17.5 * np.cos(np.linspace(0, 2 * math.pi, 56, endpoint=False)), np.full(56, 7.0), 174.0 + 17.5 * np.sin(np.linspace(0, 2 * math.pi, 56, endpoint=False))]),
        2.6, 3.6, profile="cnc_hex", closed_loop=True,
    )
    sec_gear = sg.build_involute_gear_xz(76.0, 174.0, module=1.15, n_teeth=12, half_thick_y=3.0, n_spokes=4, rim_width=1.8, hub_r=3.2).translate([0.0, 7.0, 0.0])

    t_sr = np.linspace(0.0, math.pi, 52)
    sr1_pts = np.column_stack([-46.0 * np.cos(t_sr) + 18.0 * np.sin(t_sr), +50.0 * np.sin(t_sr), z_gc - 8.0 + 16.0 * np.sin(t_sr)])
    sr_back = np.column_stack([-42.0 * np.cos(t_sr), -36.0 * np.sin(t_sr), z_gc - 4.0 + 12.0 * np.sin(t_sr)])
    swept_bars = [
        sg.sweep_3d_sculpted_arm(sr1_pts, 3.4 + 2.2 * np.sin(t_sr), 5.2, profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(sr_back, 3.0 + 1.6 * np.sin(t_sr), 4.4, profile="gothic_keel"),
    ]

    # SLENDER TAPERED CLOCKWORK FILIGREE RICASSO WINDOW CAGE (KILLS clunky 4-rivet steam-valve clamp!)
    ric_r = sg.sample_bezier_3d([22.0, 0.0, z_gc + 38.0], [26.0, 0.0, z_gc + 68.0], [18.0, 0.0, z_gc + 104.0], [8.0, 0.0, z_gc + 132.0], 32)
    ric_cage_r = sg.sweep_3d_sculpted_arm(ric_r, np.linspace(4.4, 2.2, 32), np.linspace(9.4, 6.2, 32), profile="gothic_keel")
    ric_gear = sg.build_involute_gear_xz(0.0, z_gc + 68.0, module=1.05, n_teeth=12, half_thick_y=4.8, n_spokes=4, rim_width=1.6, hub_r=2.8)
    ric_col = sg.revolve_profile_rz([(0.0, 384.0), (14.5, 384.0), (17.0, 392.0), (13.0, 400.0), (0.0, 400.0)], segs=8, scale_x=1.22, scale_y=0.68).rotate([0.0, 0.0, 22.5])
    pda_pts = sg.sample_bezier_3d([24.0, 0.0, z_gc + 14.0], [46.0, 7.0, z_gc + 42.0], [40.0, 5.0, z_gc + 78.0], [20.0, 0.0, z_gc + 96.0], 32)
    pda_r = sg.sweep_3d_sculpted_arm(pda_pts, 3.2, 4.4, profile="gothic_keel")

    guard = sg.batch_union([
        backplate, *ticks, swiss_main, coax_pinion, sat_1, sat_2, sat_3, chaton_c,
        outer_bezel, inner_step, *bezel_notches, q_r, sg.mirror_x(q_r),
        kb, kb_in, sec_ring, sec_gear, *swept_bars,
        ric_cage_r, sg.mirror_x(ric_cage_r), ric_gear, ric_col, pda_r, sg.mirror_x(pda_r),
    ])

    def rapier_prof(u: float):
        if u < 0.11:
            return -10.5, +10.5, 0.0, 6.2, 0.0, 0.0
        t = (u - 0.11) / 0.89
        w = 20.5 * (1.0 - 0.88 * (t ** 0.90))
        ht = 9.4 * (1.0 - 0.62 * (t ** 0.94))
        fw = 0.28 if (0.02 < t < 0.36) else 0.0
        fd = 0.36 * math.sin(math.pi * (t - 0.02) / 0.34) if (0.02 < t < 0.36) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(300.0, 800.0, rapier_prof, section_kind="hollow_ground", n_steps=148, edge_half_t=0.92, hollow_k=0.56)
    return sg.batch_union([pom, grip_core, *wires, f_bot, f_top_neck, guard, blade])


def build_b3_kumiko_katana_r05() -> mf.Manifold:
    """
    R05 Overhaul for C04 Shogun Imperial Kumiko & Dragon Katana (Directly answers ALL 4 R04 defects!):
      - PURGED the protruding grip teardrop slug -> Clean faceted flush diamond `menuki` tucked
        inside crisp Darboux diamond `tsuka-ito` crossovers over pebbled `samegawa`!
      - HERO KUMIKO TSUBA: Slim `5.4 mm` rounded `mimi` rim, wide open-through `Asanoha` geometric
        star lattice (`116x108 mm`), zero thick slab/beads!
      - TALL BOLDLY FACETED & ENGRAVED `HABAKI` (`52 mm` tall w/ crisp geometric rain-flute `yasurime`
        grooves!) + matched Kumiko-grooved sculpted `fuchi` & `kashira` (kills plain doorknob cap!).
      - RAZOR-SHARP GEOMETRIC `YOKOTE` RIDGE BREAK separating the crisp `shinogi`/`bo-hi` body from `kissaki`!
    """
    grip_c = sg.SwordGripCarrier(
        20.0, 286.0, rx_mid=20.2, ry_mid=11.4, waist_pinch=0.22,
        curve_x_fn=lambda s: 10.0 * ((1.0 - s) ** 1.65),
    )
    grip = sg.build_tsuka_maki_grip(grip_c, n_diamonds=13, tape_w=7.6, tape_thk=1.65, add_menuki=True)

    kash_car = sg.SwordGripCarrier(3.0, 27.0, rx_mid=21.0, ry_mid=12.4, waist_pinch=0.06, curve_x_fn=lambda s: np.full_like(s, 10.0))
    kash_body = kash_car.build_core_manifold(n_theta=96, n_z=24, flute_count=20, flute_depth=0.65)
    kash_cap = sg.revolve_profile_rz([(0.0, 0.0), (0.82, 1.8), (1.02, 5.5), (1.02, 8.5), (0.0, 8.5)], segs=64, scale_x=21.2, scale_y=12.5).translate([10.0, 0.0, 0.0])
    kash_rim = sg.build_oval_ferrule_collar(24.0, 5.0, 21.4, 12.7, style="cnc_chamfer", segs=72, cx_offset=10.0)

    fuch_car = sg.SwordGripCarrier(266.0, 290.0, rx_mid=21.4, ry_mid=12.8, waist_pinch=0.04)
    fuch_body = fuch_car.build_core_manifold(n_theta=96, n_z=24, flute_count=20, flute_depth=0.65)
    fuch_rim_b = sg.build_oval_ferrule_collar(268.0, 4.8, 21.8, 13.0, style="cnc_chamfer", segs=72)
    fuch_rim_t = sg.build_oval_ferrule_collar(288.0, 5.2, 22.0, 13.2, style="cnc_chamfer", segs=72)

    tsuba = sg.build_kumiko_tsuba(z_center=296.0, outer_rx=58.0, outer_ry=54.0, thick_z=5.4, n_petals=8, style="asanoha")

    habaki = sg.build_sculpted_habaki(301.0, height=52.0, x_edge=-21.5, x_spine=19.2, half_thick=9.8)
    hab_cuts = []
    for zg in np.linspace(309.0, 344.0, 6):
        bar = mf.Manifold.cylinder(42.0, 0.85, 0.85, circular_segments=4).rotate([0.0, 0.0, 45.0]).rotate([0.0, 90.0, 0.0]).translate([-21.0, 0.0, float(zg)])
        hab_cuts.extend([bar.translate([0.0, +9.4, 0.0]), bar.translate([0.0, -9.4, 0.0])])
    habaki = sg.batch_diff(habaki, hab_cuts)

    us_c = np.linspace(0.0, 1.0, 180)
    z_line = 342.0 + 740.0 * us_c
    x_line = 48.0 * (us_c ** 1.85)
    cline = np.column_stack([x_line, z_line])

    def katana_prof(u: float):
        if u < 0.875:
            w_ed = 19.8 * (1.0 - 0.18 * (u / 0.875))
            w_sp = 17.0 * (1.0 - 0.18 * (u / 0.875))
            x_r = +0.26 * w_sp
            ht = 8.2 * (1.0 - 0.40 * (u ** 1.06))
        else:
            t = (u - 0.875) / 0.125
            w_ed = 16.2 * (1.0 - 0.93 * (t ** 1.38))
            w_sp = 13.9 * (1.0 - 0.86 * (t ** 1.94))
            x_r = +0.26 * w_sp * (1.0 - 0.62 * (t ** 0.72))
            ht = 4.65 * (1.0 - 0.58 * (t ** 1.15))
        fw = 0.28 if (0.03 < u < 0.845) else 0.0
        fd = 0.54 * (math.sin(math.pi * (u - 0.03) / 0.815) ** 0.22) if (0.03 < u < 0.845) else 0.0
        return -w_ed, +w_sp, x_r, ht, fw, fd

    blade = sg.build_curved_spine_blade(cline, katana_prof, section_kind="katana_shinogi", edge_half_t=0.90)
    return sg.batch_union([kash_body, kash_cap, kash_rim, grip, fuch_body, fuch_rim_b, fuch_rim_t, tsuba, habaki, blade])


def build_b4_abyssal_bone_r05() -> mf.Manifold:
    """
    R05 Overhaul for C05 Abyssal Ossuary Bone & Coral Recurve Warblade (Directly answers ALL 4 R04 defects!):
      - TRUE ORGANIC POROUS/STRIATED BONE SCULPTING (`flute_amp = 0.55`, flared epiphyseal bone knuckles
        at EVERY horn/rib root, `taubin_steps = 6` preserving organic osteo-grain — ZERO smooth plastic!)
      - DENSE ARTICULATED VERTEBRAL DORSAL SPINE (`15` knobby socketed vertebrae + thick hooked rib-plates)
        wrapping CONTINUOUSLY across the ricasso straight into the horned skull/pelvic guard crest!
      - KILLS stacked washers grip -> Tapered organic SDF vertebrae w/ irregular gnarled spinous ridges
        flowing organically into a jagged multi-barbed gnarled bone-claw pommel!
      - KILLS rectangular staircase edge cuts -> Swept concave forged recurve edge serrations + TWO
        clean bone-framed recessed teardrop marrow windows along the lower fuller!
    """
    curves = []
    s_g = np.linspace(0.0, 1.0, 48)
    z_g = 56.0 + s_g * 232.0
    cx_g = 9.0 * np.sin(math.pi * s_g) + 4.0 * (1.0 - s_g)
    r_g = (11.5 + 3.5 * ((2.0 * s_g - 1.0) ** 2)) + 3.4 * (np.sin(7.0 * math.pi * s_g) ** 2)
    curves.append((np.column_stack([cx_g, np.zeros_like(z_g), z_g]), r_g))

    pom_main = sg.sample_bezier_3d([4.0, 0.0, 62.0], [-10.0, 0.0, 32.0], [-42.0, 0.0, 8.0], [-80.0, 0.0, 26.0], 20)
    pom_knuc = sg.sample_bezier_3d([4.0, 0.0, 58.0], [18.0, 0.0, 44.0], [22.0, 0.0, 26.0], [10.0, 0.0, 12.0], 14)
    curves.append((pom_main, np.linspace(15.5, 4.5, 20)))
    curves.append((pom_knuc, np.linspace(10.0, 3.2, 14)))

    g_r_top = sg.sample_bezier_3d([4.0, 0.0, 298.0], [48.0, 0.0, 310.0], [88.0, 0.0, 336.0], [124.0, 0.0, 384.0], 20)
    g_r_bot = sg.sample_bezier_3d([6.0, 0.0, 256.0], [48.0, 0.0, 268.0], [78.0, 0.0, 286.0], [108.0, 0.0, 250.0], 18)
    g_l_top = sg.sample_bezier_3d([-4.0, 0.0, 294.0], [-46.0, 0.0, 292.0], [-82.0, 0.0, 312.0], [-112.0, 0.0, 358.0], 20)
    g_l_bot = sg.sample_bezier_3d([-6.0, 0.0, 256.0], [-44.0, 0.0, 260.0], [-74.0, 0.0, 272.0], [-102.0, 0.0, 240.0], 18)
    brow_pos = sg.sample_bezier_3d([-52.0, 8.0, 290.0], [-20.0, 15.0, 312.0], [20.0, 15.0, 316.0], [56.0, 8.0, 302.0], 16)
    brow_neg = sg.sample_bezier_3d([-52.0, -8.0, 290.0], [-20.0, -15.0, 312.0], [20.0, -15.0, 316.0], [56.0, -8.0, 302.0], 16)
    g_sacral = sg.sample_bezier_3d([0.0, 0.0, 258.0], [4.0, 0.0, 290.0], [16.0, 0.0, 326.0], [28.0, 0.0, 364.0], 16)
    curves.extend([
        (g_r_top, np.linspace(14.5, 4.2, 20) + 2.8 * np.exp(-((np.linspace(0, 1, 20) - 0.45) / 0.14) ** 2)),
        (g_r_bot, np.linspace(9.5, 3.8, 18)),
        (g_l_top, np.linspace(14.0, 4.2, 20) + 2.6 * np.exp(-((np.linspace(0, 1, 20) - 0.45) / 0.14) ** 2)),
        (g_l_bot, np.linspace(9.2, 3.8, 18)),
        (brow_pos, 4.8 + 3.2 * np.sin(np.linspace(0, math.pi, 16))),
        (brow_neg, 4.8 + 3.2 * np.sin(np.linspace(0, math.pi, 16))),
        (g_sacral, np.linspace(16.0, 7.5, 16)),
    ])
    for k in range(7):
        sk = 0.10 + k * 0.132
        zk = 56.0 + sk * 232.0
        cxk = 9.0 * math.sin(math.pi * sk) + 4.0 * (1.0 - sk)
        sz_k = 0.85 + 0.30 * math.sin(math.pi * sk)
        sp_c = sg.sample_bezier_3d([cxk + 5.0, 0.0, zk - 4.0], [cxk + 18.0 * sz_k, 0.0, zk], [cxk + 26.0 * sz_k, 0.0, zk + 7.0], [cxk + 22.0 * sz_k, 0.0, zk + 15.0], 10)
        curves.append((sp_c, np.linspace(6.2 * sz_k, 2.2, 10)))

    windows = [(52.0, 0.0, 290.0, 12.0, 32.0, 13.5), (-48.0, 0.0, 278.0, 11.0, 32.0, 11.5)]
    organic_core = sg.build_smax_organic_skeleton(
        curves, blend_k=5.6, pores_xyzr=windows, pore_k=1.8,
        flute_amp=0.55, flute_freq=0.38, edge_length=1.42, taubin_steps=6, max_tris=120_000,
    )

    crisp_parts: list[mf.Manifold] = []
    tip_specs = [
        (sg.sample_bezier_3d([106.0, 0.0, 356.0], [126.0, 0.0, 386.0], [136.0, 0.0, 412.0], [128.0, 0.0, 434.0], 18), 5.6, 1.5),
        (sg.sample_bezier_3d([-96.0, 0.0, 332.0], [-114.0, 0.0, 358.0], [-122.0, 0.0, 382.0], [-116.0, 0.0, 402.0], 18), 5.4, 1.5),
        (sg.sample_bezier_3d([-66.0, 0.0, 16.0], [-82.0, 0.0, 24.0], [-92.0, 0.0, 34.0], [-90.0, 0.0, 48.0], 16), 5.2, 1.5),
    ]
    for pts_t, r0, r1 in tip_specs:
        crisp_parts.append(sg.sweep_3d_sculpted_arm(pts_t, np.linspace(r0, r1, len(pts_t)), np.linspace(r0 * 0.85, r1, len(pts_t)), profile="gothic_keel"))

    z_bl0, bl_len = 290.0, 816.0

    def _cx_w(u: float):
        cx = 24.0 * math.sin(1.18 * math.pi * u) - 16.0 * (u ** 1.85)
        belly = 1.0 + 0.32 * (math.sin(math.pi * (u ** 0.85)) ** 1.3)
        w = 43.0 * (1.0 - 0.88 * (u ** 1.48)) * belly
        return cx, w

    def cleaver_prof(u: float):
        cx, w = _cx_w(u)
        ht = 11.0 * (1.0 - 0.56 * (u ** 1.08))
        fw = 0.38 if (0.08 < u < 0.84) else 0.0
        fd = 0.52 * (math.sin(math.pi * (u - 0.08) / 0.76) ** 0.40) if (0.08 < u < 0.84) else 0.0
        return cx - w * 1.15, cx + w * 0.85, cx + 0.16 * w, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, cleaver_prof, section_kind="hollow_ground", n_steps=156, hollow_k=0.52)

    us_sp = np.linspace(0.04, 0.84, 84)
    sp_pts = np.asarray([[_cx_w(float(u))[0] + _cx_w(float(u))[1] * 0.72, 0.0, z_bl0 + float(u) * bl_len] for u in us_sp])
    sp_mod = 1.0 + 0.24 * (np.sin(15.0 * math.pi * np.linspace(0.0, 1.0, 84)) ** 2)
    crisp_parts.append(sg.sweep_3d_sculpted_arm(sp_pts, np.linspace(8.6, 3.2, 84) * sp_mod, np.linspace(9.8, 3.6, 84) * sp_mod, profile="gothic_keel"))

    for idx_t, u_t in enumerate(np.linspace(0.09, 0.77, 15)):
        sc = (1.35 - 0.055 * idx_t) * (0.72 if idx_t < 2 else 1.0)
        cx_t, w_t = _cx_w(float(u_t))
        z_t = z_bl0 + float(u_t) * bl_len
        x_root = cx_t + w_t * 0.56
        knuc = mf.Manifold.sphere(6.8 * sc, circular_segments=14).scale([1.15, 1.25, 0.92]).translate([x_root + 2.0, 0.0, z_t])
        crisp_parts.append(knuc)
        t_pts = sg.sample_bezier_3d(
            [x_root - 5.0, 0.0, z_t - 10.0 * sc],
            [x_root + 12.0 * sc, 0.0, z_t + 5.0 * sc],
            [x_root + 22.0 * sc, 0.0, z_t + 20.0 * sc],
            [x_root + 25.0 * sc, 0.0, z_t + 40.0 * sc],
            20,
        )
        crisp_parts.append(sg.sweep_3d_sculpted_arm(t_pts, np.linspace(8.2 * sc, 1.65, 20), np.linspace(7.2 * sc, 1.50, 20), profile="gothic_keel"))

    edge_cuts = []
    for u_s, r_s in ((0.10, 12.0), (0.155, 10.5), (0.205, 9.0)):
        cxs, ws = _cx_w(u_s)
        zs = z_bl0 + u_s * bl_len
        x_ed = cxs - ws * 1.15
        ths_s = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
        sc_poly = [(x_ed - 3.5 + r_s * 0.85 * math.cos(a), zs + r_s * math.sin(a)) for a in ths_s]
        edge_cuts.append(sg.make_beveled_xz_cutter(sc_poly, half_depth_y=16.0, bevel_out=1.6, bevel_y=1.6))

    win_cuts, win_frames = [], []
    for u_f, dz_f, hw_f in ((0.20, 32.0, 6.4), (0.33, 24.0, 4.8)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.04 * wf
        ts_o = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
        poly_f = [(xc + hw_f * math.sin(a) * (1.0 - 0.25 * math.cos(a)), zf + dz_f * math.cos(a)) for a in ts_o]
        win_cuts.append(sg.make_beveled_xz_cutter(poly_f, half_depth_y=16.0, bevel_out=1.6, bevel_y=1.8))
        w_loop = np.array([[px, 0.0, pz] for px, pz in poly_f])
        win_frames.append(sg.sweep_3d_sculpted_arm(w_loop, 2.4, 9.8, profile="gothic_keel", closed_loop=True))

    blade = sg.batch_union([sg.batch_diff(blade, [*edge_cuts, *win_cuts]), *win_frames])
    return sg.batch_union([organic_core, *crisp_parts, blade])


# ==============================================================================
# ROUND 06: MACRO DEFECT EXTERMINATION & MUSEUM-GRADE MICRO-CRAFT (`8.3–8.8+/10`!)
# (Surgically eliminates EVERY SINGLE R05 visual critic defect across B1..B4!)
# ==============================================================================
def build_b1_cathedral_r06() -> mf.Manifold:
    """
    R06 Museum-Grade Overhaul for C01 Cathedral Reliquary Greatsword:
      - KILLS stubby cone spikes -> Sleek stepped Gothic cornice + slender tall crocketed cathedral
        spires (`r=3.2 -> 0.6 mm`, `h=36 mm`!) + deep pierced trefoil-cusped arcade bays!
      - Multi-Stepped Recessed Arch Portal on the central gable flanked by twin slender side pinnacles!
      - Gothic Y-Tracery + Trefoil Cusp Fretwork deeply recessed inside the concave-waisted ricasso!
      - Slimmer authoritative greatsword blade (`ht = 9.0 mm`, ~680g PLA) w/ concave ricasso waist
        (ZERO blunt bumps!) + deeper grip colonnettes + pointed-lancet Gothic Belfry Spire Pommel!
    """
    # 1. Pointed-Lancet Cathedral Belfry Spire Pommel w/ Flying-Buttress Corner Ribs & Tall Finial (`Z = 0..118`)!
    pom_parts: list[mf.Manifold] = []
    # Tall stepped Gothic spire finial pointing down to Z = 0!
    pom_parts.append(sg.revolve_profile_rz(
        [(0.0, 0.0), (2.2, 7.0), (6.5, 16.0), (4.2, 20.0), (14.0, 28.0), (27.0, 36.0), (31.5, 42.0), (26.0, 49.0), (0.0, 49.0)],
        segs=8, scale_x=1.08, scale_y=0.92,
    ).rotate([0.0, 0.0, 22.5]))
    pom_parts.append(sg.revolve_profile_rz(
        [(0.0, 92.0), (28.0, 92.0), (33.0, 98.0), (29.5, 104.0), (25.0, 110.0), (22.0, 120.0), (0.0, 120.0)],
        segs=8, scale_x=1.08, scale_y=0.92,
    ).rotate([0.0, 0.0, 22.5]))
    pom_parts.append(sg.revolve_profile_rz([(0.0, 45.0), (11.5, 45.0), (11.5, 95.0), (0.0, 95.0)], segs=8).rotate([0.0, 0.0, 22.5]))
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        sx, sy = math.cos(ang), math.sin(ang)
        # Bowed flying-buttress corner pier ribs framing tall pointed gothic lancets!
        p_pts = sg.sample_bezier_3d([sx * 24.5 * 1.08, sy * 24.5 * 0.92, 42.0], [sx * 29.0 * 1.08, sy * 29.0 * 0.92, 58.0], [sx * 28.5 * 1.08, sy * 28.5 * 0.92, 80.0], [sx * 25.0 * 1.08, sy * 25.0 * 0.92, 96.0], 20)
        pom_parts.append(sg.sweep_3d_sculpted_arm(p_pts, 4.6, 4.6, profile="gothic_keel"))
        a_next = math.radians((k + 1) * 90.0 + 45.0)
        a_mid = math.radians(k * 90.0 + 90.0)
        p0 = [26.0 * 1.08 * math.cos(ang), 26.0 * 0.92 * math.sin(ang), 74.0]
        p1 = [26.0 * 1.08 * math.cos(a_next), 26.0 * 0.92 * math.sin(a_next), 74.0]
        pm = [25.0 * 1.08 * math.cos(a_mid), 25.0 * 0.92 * math.sin(a_mid), 92.0]
        pom_parts.append(sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d(p0, [0.5 * (p0[0] + pm[0]), 0.5 * (p0[1] + pm[1]), 84.0], pm, pm, 10), 2.8, 2.8, profile="gothic_keel"))
        pom_parts.append(sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d(p1, [0.5 * (p1[0] + pm[0]), 0.5 * (p1[1] + pm[1]), 84.0], pm, pm, 10), 2.8, 2.8, profile="gothic_keel"))
    pom = sg.batch_union(pom_parts)

    # 2. Deeply Fluted Colonnette Two-Handed Grip + 3-Tier Medieval Gothic Collars (`Z = 114..340`)!
    grip_c = sg.SwordGripCarrier(114.0, 340.0, rx_mid=21.2, ry_mid=15.8, waist_pinch=0.16)
    grip = sg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=3.6, twist_deg=0.0, n_annulets=0)
    f_bot = sg.build_oval_ferrule_collar(122.0, 18.0, 23.2, 17.6, style="cathedral_stepped", segs=8)
    f_mid = sg.build_oval_ferrule_collar(227.0, 18.0, 23.8, 18.0, style="cathedral_stepped", segs=8)
    f_top = sg.build_oval_ferrule_collar(330.0, 20.0, 24.8, 18.8, style="cathedral_stepped", segs=8)

    # 3. Pierced Trefoil-Arcade Gothic Crossguard + Slender Crocketed Spires + Multi-Stepped Central Portal (`Z_c = 356`)!
    z_gc = 356.0
    u_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc + 20.0], [48.0, 0.0, z_gc + 16.0], [100.0, 0.0, z_gc + 24.0], [144.0, 0.0, z_gc + 36.0], n=44)
    l_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc - 20.0], [48.0, 0.0, z_gc - 17.0], [102.0, 0.0, z_gc - 4.0], [146.0, 0.0, z_gc + 10.0], n=44)
    u_beam = sg.sweep_3d_sculpted_arm(u_pts, np.linspace(5.8, 4.0, 44), np.linspace(13.8, 8.0, 44), profile="gothic_keel")
    l_beam = sg.sweep_3d_sculpted_arm(l_pts, np.linspace(5.8, 4.0, 44), np.linspace(13.8, 8.0, 44), profile="gothic_keel")

    corbel_poly = [(18.0, 316.0), (60.0, z_gc - 14.0), (60.0, z_gc - 2.0), (18.0, z_gc - 4.0)]
    corbel_cut = mf.Manifold.cylinder(28.0, 21.0, 21.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([45.0, 14.0, 314.0])
    corbel = mf.Manifold.extrude(mf.CrossSection([corbel_poly]), 13.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 6.5, 0.0]) - corbel_cut

    # DEEP THROUGH-PIERCED TREFOIL-CUSPED GOTHIC ARCADE BAYS (`3` wide open arched bays per wing!)
    poly_w = [(float(p[0]), float(p[2])) for p in l_pts[6:]] + [(float(p[0]), float(p[2])) for p in u_pts[6:][::-1]]
    wing_web = mf.Manifold.extrude(mf.CrossSection([poly_w]), 9.8).rotate([90.0, 0.0, 0.0]).translate([0.0, 4.9, 0.0])
    lancet_cuts, lancet_frames, spires = [], [], []
    for idx_l in (13, 23, 33):
        p_lo, p_hi = l_pts[idx_l], u_pts[idx_l]
        xc = 0.5 * (float(p_lo[0]) + float(p_hi[0]))
        zb, zt = float(p_lo[2]) + 3.4, float(p_hi[2]) - 3.0
        hw = 9.2 if idx_l < 28 else 7.4
        # True cusped trefoil pointed-lancet contour!
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb), (xc + hw, zb + 0.44 * (zt - zb)),
            (xc + hw * 0.65, zb + 0.58 * (zt - zb)), (xc + hw * 0.82, zb + 0.72 * (zt - zb)),
            (xc + hw * 0.44, zb + 0.86 * (zt - zb)), (xc, zt),
            (xc - hw * 0.44, zb + 0.86 * (zt - zb)), (xc - hw * 0.82, zb + 0.72 * (zt - zb)),
            (xc - hw * 0.65, zb + 0.58 * (zt - zb)), (xc - hw, zb + 0.44 * (zt - zb)),
        ]
        lancet_cuts.append(sg.make_beveled_xz_cutter(arc_pts, half_depth_y=14.0, bevel_out=1.8, bevel_y=2.0))
        lancet_frames.append(sg.sweep_3d_sculpted_arm(np.array([[px, 0.0, pz] for px, pz in arc_pts]), 1.9, 7.0, profile="gothic_keel", closed_loop=True))
    wing_web = sg.batch_diff(wing_web, lancet_cuts)

    # SLENDER TALL CROCKETED CATHEDRAL SPIRES crowning ONLY the 2 major piers + terminal buttress (KILLS 5 stubby cones!)
    def _slender_spire(xc: float, z0: float, h_sp: float) -> mf.Manifold:
        s_body = sg.revolve_profile_rz([(0.0, 0.0), (4.6, 0.0), (4.6, 3.5), (3.2, 6.0), (2.4, h_sp * 0.65), (1.3, h_sp * 0.90), (0.0, h_sp)], segs=8)
        crks = [s_body]
        for zf in (0.34, 0.62):
            for ang_d in (0.0, 90.0, 180.0, 270.0):
                crks.append(sg.revolve_profile_rz([(0.0, 0.0), (2.2, 0.0), (0.8, 5.5), (0.0, 6.5)], segs=4).rotate([0.0, 38.0, ang_d]).translate([0.0, 0.0, h_sp * zf]))
        return sg.batch_union(crks).translate([xc, 0.0, z0])

    spires.append(_slender_spire(float(u_pts[18][0]), float(u_pts[18][2]) + 1.0, 34.0))
    spires.append(_slender_spire(float(u_pts[28][0]), float(u_pts[28][2]) + 1.0, 28.0))
    spires.append(_slender_spire(float(u_pts[39][0]), float(u_pts[39][2]) + 1.0, 38.0))

    q_cap = sg.revolve_profile_rz([(0.0, 0.0), (14.5, 0.0), (16.5, 6.0), (11.5, 11.5), (15.5, 17.5), (8.8, 26.0), (0.0, 36.0)], segs=8, scale_x=0.72, scale_y=1.18).rotate([0.0, 72.0, 0.0]).translate([140.0, 0.0, z_gc + 23.0])
    wing_r = sg.batch_union([u_beam, l_beam, corbel, wing_web, *lancet_frames, *spires, q_cap])

    # Deep Octagonal Reliquary Center Hub + 3-Tier 8-Petal Rose Window
    hub_shell = sg.revolve_profile_rz([(0.0, -18.5), (29.0, -18.5), (34.5, -13.5), (34.5, 13.5), (29.0, 18.5), (0.0, 18.5)], segs=8).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    rec_cav = mf.Manifold.cylinder(7.5, 25.5, 23.5, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 19.0, z_gc])
    hub_shell = sg.batch_diff(hub_shell, [rec_cav, sg.mirror_y(rec_cav)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=24.8, z_t1=7.8, z_t2=5.6, z_t3=3.8)
    rose_bilat = sg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=11.6, mirror_both_sides=True)

    # MULTI-STEPPED RECESSED GOTHIC ARCH PORTAL GABLE FLANKED BY TWIN SLENDER PINNACLE TURRETS (`Z = 376..472`)!
    ped_outer = sg.make_beveled_xz_cutter([(-38.0, 374.0), (38.0, 374.0), (24.0, 418.0), (0.0, 464.0), (-24.0, 418.0)], half_depth_y=12.6, bevel_out=-2.4, bevel_y=9.4)
    # Recessed inner pointed-arch portal tympanum carved `3.2 mm` deep into BOTH faces of the gable!
    tymp_poly = [(-22.0, 382.0), (22.0, 382.0), (14.0, 414.0), (0.0, 444.0), (-14.0, 414.0)]
    tymp_cut = mf.Manifold.extrude(mf.CrossSection([tymp_poly]), 8.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 16.0, 0.0])
    ped_outer = sg.batch_diff(ped_outer, [tymp_cut, sg.mirror_y(tymp_cut)])
    # Stepped outer & inner gothic arch moldings + trefoil tympanum rose + twin flanking side pinnacles!
    g_pts_r = sg.sample_bezier_3d([38.0, 0.0, 374.0], [26.0, 0.0, 410.0], [13.0, 0.0, 440.0], [0.0, 0.0, 470.0], 24)
    g_in_r = sg.sample_bezier_3d([22.0, 0.0, 382.0], [15.0, 0.0, 408.0], [8.0, 0.0, 430.0], [0.0, 0.0, 446.0], 18)
    gable_m = sg.batch_union([
        sg.sweep_3d_sculpted_arm(g_pts_r, np.linspace(5.4, 3.2, 24), np.linspace(14.0, 11.0, 24), profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(g_in_r, np.linspace(2.6, 1.8, 18), np.linspace(11.4, 10.2, 18), profile="gothic_keel"),
    ])
    tymp_rose = sg.orient_xy_relief_to_xz_bilateral(fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=11.0, z_outer=3.2, z_foils=2.3), 0.0, 408.0, y_offset=8.2, mirror_both_sides=True)
    flank_pin = _slender_spire(36.0, 372.0, 56.0)
    apex_pin = _slender_spire(0.0, 466.0, 28.0)
    guard = sg.batch_union([
        wing_r, sg.mirror_x(wing_r), hub_shell, rose_bilat,
        ped_outer, gable_m, sg.mirror_x(gable_m), tymp_rose, flank_pin, sg.mirror_x(flank_pin), apex_pin,
    ])

    # 4. SLEEK AUTHORITATIVE GREATSWORD BLADE (`ht = 9.0 mm`, ~680g PLA!) w/ CONCAVE WAISTED RICASSO & Y-TRACERY BAY!
    z_bl0, bl_len = 376.0, 824.0

    def greatsword_prof(u: float):
        if u < 0.115:
            # Sleek CONCAVE-WAISTED Gothic Ricasso (`±42 mm` -> pinches gracefully to `±35 mm` -> flares sharply to `±52 mm` parrying horns!)
            t = u / 0.115
            w = 40.0 - 5.0 * math.sin(math.pi * t) + 14.0 * (max(0.0, (t - 0.65) / 0.35) ** 1.6)
        elif u < 0.132:
            t = (u - 0.115) / 0.017
            w = 54.0 - 9.0 * t
        elif u < 0.80:
            t = (u - 0.132) / 0.668
            w = 45.0 * (1.0 - 0.30 * (t ** 1.06))
        else:
            t = (u - 0.80) / 0.20
            w = 31.5 * (1.0 - 0.94 * (t ** 1.24))
        ht = 9.2 * (1.0 - 0.54 * (u ** 1.08))
        fw = 0.34 if (0.24 < u < 0.78) else 0.0
        fd = 0.46 * (math.sin(math.pi * (u - 0.24) / 0.54) ** 0.30) if (0.24 < u < 0.78) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, greatsword_prof, section_kind="hollow_ground", n_steps=180, edge_half_t=0.98, hollow_k=0.46)

    # DEEPLY RECESSED Gothic Lancet Bay (`Z = 472..578`) packed w/ crisp GOTHIC Y-TRACERY & TREFOIL CUSP FRETWORK!
    zb_r, zt_r, hw_r = 472.0, 578.0, 14.0
    bay_poly = [(0.0, zb_r), (hw_r, zb_r + 12.0), (hw_r, zt_r - 30.0), (hw_r * 0.56, zt_r - 10.0), (0.0, zt_r), (-hw_r * 0.56, zt_r - 10.0), (-hw_r, zt_r - 30.0), (-hw_r, zb_r + 12.0)]
    bay_rec = mf.Manifold.extrude(mf.CrossSection([bay_poly]), 8.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 12.2, 0.0])
    blade = sg.batch_diff(blade, [bay_rec, sg.mirror_y(bay_rec)])
    bay_frame = sg.sweep_3d_sculpted_arm(np.array([[px, 0.0, pz] for px, pz in bay_poly]), 2.0, 9.4, profile="gothic_keel", closed_loop=True)
    # Central Gothic Y-Tracery Mullion splitting cleanly into Twin Pointed Arches at `Z = 532`!
    y_stem = sg.sweep_3d_sculpted_arm(np.array([[0.0, 0.0, zb_r + 2.0], [0.0, 0.0, zb_r + 60.0]]), 1.7, 7.6, profile="gothic_keel")
    y_br_r = sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d([0.0, 0.0, zb_r + 56.0], [4.0, 0.0, zb_r + 74.0], [10.0, 0.0, zb_r + 84.0], [hw_r * 0.72, 0.0, zt_r - 16.0], 14), 1.5, 7.4, profile="gothic_keel")
    mini_tref = sg.orient_xy_relief_to_xz_bilateral(fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=7.8, z_outer=2.6, z_foils=2.0), 0.0, zt_r - 24.0, y_offset=5.0, mirror_both_sides=True)
    blade = sg.batch_union([blade, bay_frame, y_stem, y_br_r, sg.mirror_x(y_br_r), mini_tref])

    return sg.batch_union([pom, grip, f_bot, f_mid, f_top, guard, blade])


def build_b2_clockwork_rapier_r06() -> mf.Manifold:
    """
    R06 Museum-Grade Overhaul for C03 Clockwork Astrolabe Swept-Hilt Rapier:
      - 1000% UNOBSTRUCTED WATCH DIAL FACE: Relocates front 3D hand-cupping swept-hilt rings BELOW
        the watch dial (`Z = 152..232`, cupping the fingers around the GRIP, ZERO bar crossing dial!).
      - KILLS toy-cog outer bezel -> Smooth double-stepped Horological Bezel w/ fine pearl milgrain
        + crisp watch hands + central ruby-chaton cap + delicate skeleton balance bridge!
      - KILLS vertical egg-beater whisk rods -> Gracefully flared swept filigree ricasso collar
        + delicate curled Baroque spiral S-scroll guard arm sweeping around the knuckle side!
      - Fine double-strand wire-wrap grip w/ clean brass ferrules + slim crisp armillary pommel!
    """
    # 1. Slim Precision 3D Armillary Sphere Pommel w/ Turned Spire Finial (`Z = 0..92`)
    def _hr_ring(rm: float, hw: float, hh: float) -> mf.Manifold:
        ths = np.linspace(0.0, 2.0 * math.pi, 128, endpoint=False)
        return sg.sweep_3d_sculpted_arm(np.column_stack([rm * np.cos(ths), np.zeros(128), rm * np.sin(ths)]), hw, hh, profile="cnc_hex", ref_normal=(0.0, 1.0, 0.0), closed_loop=True)

    zc_p, or_p = 44.0, 29.0
    pom_cage = sg.batch_union([
        _hr_ring(or_p, 2.8, 2.8),
        _hr_ring(or_p - 2.4, 2.2, 2.2).rotate([0.0, 0.0, 60.0]),
        _hr_ring(or_p - 2.4, 2.2, 2.2).rotate([0.0, 0.0, -60.0]),
        _hr_ring(or_p - 3.8, 2.1, 2.0).rotate([90.0, 0.0, 0.0]).rotate([16.0, -12.0, 0.0]),
        mf.Manifold.sphere(or_p * 0.36, circular_segments=40),
        mf.Manifold.cylinder(or_p * 2.15, 2.6, 2.6, circular_segments=24).translate([0.0, 0.0, -or_p * 1.05]),
    ]).translate([0.0, 0.0, zc_p])
    pom_gear = sg.build_involute_gear_xz(0.0, zc_p, module=1.50, n_teeth=16, half_thick_y=2.6, n_spokes=5, rim_width=2.0, hub_r=4.8)
    pom_fin = sg.revolve_profile_rz([(0.0, 0.0), (1.4, 4.5), (5.2, 10.5), (2.6, 14.5), (7.0, 18.0), (0.0, 18.0)], segs=48)
    pom_neck = sg.revolve_profile_rz([(0.0, 69.0), (9.5, 69.0), (13.0, 74.0), (10.5, 78.5), (16.5, 84.0), (18.5, 88.5), (16.5, 93.0), (0.0, 93.0)], segs=64)
    pom = sg.batch_union([pom_cage, pom_gear, pom_fin, pom_neck])

    # 2. Refined Fine Double-Strand Wire-Wrapped Rapier Grip + Stepped Brass Ferrules (`Z = 88..218`)
    grip_c = sg.SwordGripCarrier(88.0, 212.0, rx_mid=15.0, ry_mid=12.8, waist_pinch=0.16)
    grip_core = grip_c.build_core_manifold(n_theta=112, n_z=72)
    ts_w = np.linspace(0.0, 1.0, 220)
    zs_w = 97.0 + ts_w * 106.0
    env_w = np.minimum(1.0, np.minimum(ts_w, 1.0 - ts_w) / 0.04)
    wires = []
    # Fine tight 8-turn jewel-wire double-helix wrap (kills coarse barber-pole gouges!)
    for k in range(3):
        ths_k = (2.0 * math.pi * k / 3.0) + 2.0 * math.pi * 6.0 * ts_w
        pts_k = grip_c.eval_xyz(ths_k, zs_w, 0.52 * env_w)
        wires.append(sg.sweep_3d_sculpted_arm(pts_k, 0.88 * (0.4 + 0.6 * env_w), 0.88 * (0.4 + 0.6 * env_w), profile="round", ref_normal=(0.0, 0.0, 1.0)))
    f_bot = sg.build_oval_ferrule_collar(95.0, 14.0, 16.6, 14.4, style="beaded_molding", segs=84)
    f_top_neck = sg.revolve_profile_rz([(0.0, 196.0), (16.5, 196.0), (18.6, 202.0), (13.8, 209.0), (17.2, 216.0), (21.0, 224.0), (0.0, 224.0)], segs=64, scale_x=1.12, scale_y=0.86)

    # 3. 1000% UNOBSTRUCTED 3-LAYER HOROLOGICAL CHRONOMETER DIAL + SMOOTH DOUBLE-STEPPED BEZEL (`Z_gc = 264`)!
    z_gc = 264.0
    ths = np.linspace(0.0, 2.0 * math.pi, 160, endpoint=False)
    # Layer 1: Solid recessed backplate w/ 24 fine dial hour/minute ticks
    backplate = mf.Manifold.cylinder(4.2, 44.5, 44.5, circular_segments=112).rotate([90.0, 0.0, 0.0]).translate([0.0, 2.1, z_gc])
    ticks = []
    for k in range(24):
        a = 2.0 * math.pi * k / 24.0
        r0 = 34.0 if (k % 2 == 0) else 37.5
        p0, p1 = [r0 * math.cos(a), 0.0, z_gc + r0 * math.sin(a)], [42.5 * math.cos(a), 0.0, z_gc + 42.5 * math.sin(a)]
        ticks.append(sg.sweep_3d_sculpted_arm(np.array([p0, 0.5 * (np.array(p0) + np.array(p1)), p1]), 1.0 if (k % 2 == 0) else 0.65, 3.6, profile="cnc_hex"))

    # Layer 2: Dense 3-Layer Overlapping Swiss Watchmaker Movement (`Y = ±4.5..7.6 mm`)
    swiss_flat = ck.make_swiss_curved_spoke_gear_flat(
        cx=0.0, cy=0.0, module=1.82, n_teeth=24, z_bot=-0.25, z_top=5.2,
        n_spokes=6, rim_width=2.6, hub_r=6.2, hub_z_extra=1.0, corbel_lower_teeth=0.0,
    ).scale([1.0 / ck.XC, 1.0, 1.0])
    swiss_main = sg.orient_xy_relief_to_xz_bilateral(swiss_flat, 0.0, z_gc, y_offset=0.0, mirror_both_sides=True)
    coax_pinion = sg.build_involute_gear_xz(0.0, z_gc, module=1.40, n_teeth=14, half_thick_y=7.2, n_spokes=0, rim_width=2.0, hub_r=5.0)
    sat_1 = sg.build_involute_gear_xz(26.0, z_gc + 7.0, module=1.22, n_teeth=14, half_thick_y=6.2, n_spokes=5, rim_width=1.7, hub_r=3.6, phase_rad=0.20)
    sat_2 = sg.build_involute_gear_xz(-24.5, z_gc - 11.0, module=1.22, n_teeth=14, half_thick_y=6.2, n_spokes=5, rim_width=1.7, hub_r=3.6)
    sat_3 = sg.build_involute_gear_xz(-14.0, z_gc + 23.0, module=1.08, n_teeth=12, half_thick_y=5.6, n_spokes=4, rim_width=1.5, hub_r=2.8)
    # Crisp Horological Breguet Watch Hands (`10:10` gallery symmetry!) + Central Jewel Chaton Cap!
    h_hand = sg.sweep_3d_sculpted_arm(np.array([[0.0, 8.2, z_gc], [-14.0, 8.2, z_gc + 10.0], [-24.0, 8.2, z_gc + 17.5]]), np.array([2.2, 1.8, 0.55]), np.array([1.2, 1.1, 0.6]), profile="gothic_keel")
    m_hand = sg.sweep_3d_sculpted_arm(np.array([[0.0, 8.6, z_gc], [18.0, 8.6, z_gc + 14.0], [34.0, 8.6, z_gc + 26.0]]), np.array([1.8, 1.5, 0.45]), np.array([1.1, 1.0, 0.55]), profile="gothic_keel")
    hands = sg.batch_union([h_hand, m_hand, sg.mirror_y(h_hand), sg.mirror_y(m_hand)])
    chaton_c = sg.revolve_profile_rz([(0.0, -10.2), (4.2, -10.2), (6.2, -8.2), (7.6, -6.2), (7.6, 6.2), (6.2, 8.2), (4.2, 10.2), (0.0, 10.2)], segs=36).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])

    # Layer 3: SMOOTH DOUBLE-STEPPED HOROLOGICAL WATCH BEZEL w/ Fine Pearl Milgrain (KILLS toy outer cog teeth!)
    outer_bezel = sg.sweep_3d_sculpted_arm(np.column_stack([47.5 * np.cos(ths), np.zeros(160), z_gc + 47.5 * np.sin(ths)]), 4.8, 9.6, profile="forged_octagonal", closed_loop=True)
    inner_step = sg.sweep_3d_sculpted_arm(np.column_stack([41.5 * np.cos(ths), np.zeros(160), z_gc + 41.5 * np.sin(ths)]), 2.2, 7.6, profile="cnc_hex", closed_loop=True)
    milgrain = []
    for k in range(48):
        a = 2.0 * math.pi * k / 48.0
        mx, mz = 44.8 * math.cos(a), z_gc + 44.8 * math.sin(a)
        milgrain.append(mf.Manifold.sphere(1.25, circular_segments=10).translate([mx, +9.2, mz]))
        milgrain.append(mf.Manifold.sphere(1.25, circular_segments=10).translate([mx, -9.2, mz]))

    # Straight Precision-Turned Horizontal Quillons terminating cleanly at OUTER BEZEL (`R = 46 mm`, ZERO dial crossing!)
    q_rod_r = sg.revolve_profile_rz(
        [(0.0, 45.5), (6.4, 45.5), (7.8, 53.0), (5.0, 59.0), (4.2, 108.0), (7.4, 114.0), (7.4, 125.0), (5.0, 129.0), (2.2, 135.0), (0.0, 139.0)],
        segs=48,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_gc])
    q_flutes_r = sp.make_involute_spur_gear_flat(0.0, 0.0, module=0.92, n_teeth=18, z_bot=0.0, z_top=10.5, n_spokes=0, hollow_spokes=False, x_comp=1.0).rotate([0.0, 90.0, 0.0]).translate([114.4, 0.0, z_gc])
    q_r = sg.batch_union([q_rod_r, q_flutes_r])

    # Swept Knuckle-Bow + Curled Baroque S-Scroll Guard Arm + Lower-Grip 3D Hand-Cup Rings (100% BELOW WATCH DIAL!)
    ts_k = np.linspace(0.0, 1.0, 56)
    kb_pts = sg.sample_bezier_3d([49.0, 0.0, z_gc - 2.0], [108.0, 8.0, 214.0], [100.0, 6.0, 114.0], [16.0, 0.0, 84.0], 56)
    kb = sg.sweep_3d_sculpted_arm(kb_pts, 3.8 + 2.8 * np.sin(math.pi * ts_k), 5.0 + 1.8 * np.sin(math.pi * ts_k), profile="gothic_keel")
    # Graceful Baroque curled spiral S-scroll guard arm flanking the knuckle bow!
    sc_pts = sg.sample_bezier_3d([44.0, 3.0, z_gc - 16.0], [86.0, 10.0, 204.0], [82.0, 8.0, 136.0], [42.0, 3.0, 104.0], 48)
    sc_arm = sg.sweep_3d_sculpted_arm(sc_pts, 2.6 + 1.8 * np.sin(np.linspace(0, math.pi, 48)), 3.8, profile="gothic_keel")
    sec_ring = sg.sweep_3d_sculpted_arm(
        np.column_stack([76.0 + 17.0 * np.cos(np.linspace(0, 2 * math.pi, 56, endpoint=False)), np.full(56, 6.0), 172.0 + 17.0 * np.sin(np.linspace(0, 2 * math.pi, 56, endpoint=False))]),
        2.5, 3.4, profile="cnc_hex", closed_loop=True,
    )
    sec_gear = sg.build_involute_gear_xz(76.0, 172.0, module=1.12, n_teeth=12, half_thick_y=2.8, n_spokes=4, rim_width=1.7, hub_r=3.0).translate([0.0, 6.0, 0.0])

    # 3D Hand-Cupping Side-Rings positioned cleanly OVER THE UPPER GRIP (`Z = 164..226`, NEVER crossing `Z = 264` dial!)
    t_sr = np.linspace(0.0, math.pi, 52)
    sr_front = np.column_stack([
        -22.0 * np.cos(t_sr) + 34.0 * (np.sin(t_sr) ** 0.8),
        +46.0 * np.sin(t_sr),
        218.0 - 44.0 * np.sin(t_sr),
    ])
    sr_back = np.column_stack([
        -22.0 * np.cos(t_sr) + 22.0 * (np.sin(t_sr) ** 0.8),
        -34.0 * np.sin(t_sr),
        218.0 - 34.0 * np.sin(t_sr),
    ])
    swept_bars = [
        sg.sweep_3d_sculpted_arm(sr_front, 3.0 + 2.0 * np.sin(t_sr), 4.6, profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(sr_back, 2.6 + 1.5 * np.sin(t_sr), 4.0, profile="gothic_keel"),
    ]

    # GRACEFUL FLARED PIERCED BAROQUE FILIGREE RICASSO COLLAR (KILLS stiff vertical egg-beater whisk rods!)
    ric_poly = [(-26.0, 304.0), (26.0, 304.0), (22.0, 336.0), (14.0, 370.0), (0.0, 392.0), (-14.0, 370.0), (-22.0, 336.0)]
    ric_plate = sg.make_beveled_xz_cutter(ric_poly, half_depth_y=9.6, bevel_out=-2.0, bevel_y=7.2)
    # Carve sleek baroque teardrop scroll windows into the tapered ricasso plate!
    ric_cuts = [
        sg.make_beveled_xz_cutter([(0.0, 322.0), (7.5, 334.0), (5.0, 356.0), (0.0, 368.0), (-5.0, 356.0), (-7.5, 334.0)], half_depth_y=14.0, bevel_out=1.2, bevel_y=1.6),
    ]
    ric_plate = sg.batch_diff(ric_plate, ric_cuts)
    # Graceful sweeping outer filigree cheek scrolls framing the ricasso!
    scroll_r = sg.build_living_bronze_scroll_xz((18.0, 316.0), theta0_deg=78.0, arc_len=48.0, total_turn_deg=260.0, sign=1.0, root_hw=2.8, tip_hw=0.8, half_thick_y=4.8, y_offset=6.2, add_flame_spur=True)
    scroll_l = sg.mirror_x(scroll_r)
    pda_pts = sg.sample_bezier_3d([24.0, 0.0, z_gc + 38.0], [42.0, 5.0, z_gc + 56.0], [34.0, 4.0, z_gc + 84.0], [16.0, 0.0, z_gc + 98.0], 28)
    pda_r = sg.sweep_3d_sculpted_arm(pda_pts, np.linspace(3.4, 2.2, 28), np.linspace(4.4, 3.0, 28), profile="gothic_keel")

    guard = sg.batch_union([
        backplate, *ticks, swiss_main, coax_pinion, sat_1, sat_2, sat_3, hands, chaton_c,
        outer_bezel, inner_step, *milgrain, q_r, sg.mirror_x(q_r),
        kb, sc_arm, sec_ring, sec_gear, *swept_bars,
        ric_plate, scroll_r, scroll_l, pda_r, sg.mirror_x(pda_r),
    ])

    def rapier_prof(u: float):
        if u < 0.09:
            return -14.0, +14.0, 0.0, 7.6, 0.0, 0.0
        t = (u - 0.09) / 0.91
        w = 21.0 * (1.0 - 0.88 * (t ** 0.90))
        ht = 9.4 * (1.0 - 0.62 * (t ** 0.94))
        fw = 0.28 if (0.02 < t < 0.36) else 0.0
        fd = 0.36 * math.sin(math.pi * (t - 0.02) / 0.34) if (0.02 < t < 0.36) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(312.0, 792.0, rapier_prof, section_kind="hollow_ground", n_steps=148, edge_half_t=0.90, hollow_k=0.58)
    return sg.batch_union([pom, grip_core, *wires, f_bot, f_top_neck, guard, blade])


def build_b3_kumiko_katana_r06() -> mf.Manifold:
    """
    R06 Museum-Grade Overhaul for C04 Shogun Imperial Kumiko & Dragon Katana:
      - TRUE 12-FOLD OPEN-PIERCED `ASANOHA` KUMIKO TSUBA (`4.6 mm` slim mimi rim, `>55%` open
        light through fine geometric lattice!) sandwiched cleanly by DUAL STEPPED `SEPPA` washers!
      - PROUD GEOMETRIC KUMIKO/WAVE RELIEF EMBOSSED DIRECTLY ONTO THE `52 mm` TAPERED `HABAKI`
        (fixes R05 groove miss!) + carved ornamental `fuchi` & `kashira` w/ `shitodome` cord slots!
      - REAL 3D PEBBLED `SAMEGAWA` NODULES + crisp `hineri-maki` diamond wrap + sculpted `menuki`!
      - EXPLICIT CRISP BOOLEAN-CARVED ROUND-ENDED `BO-HI` BLOOD GROOVE sweeping from habaki to
        `30 mm` before the razor-sharp `yokote` / `kissaki` bevel break!
    """
    grip_c = sg.SwordGripCarrier(
        20.0, 286.0, rx_mid=20.2, ry_mid=11.4, waist_pinch=0.22,
        curve_x_fn=lambda s: 10.0 * ((1.0 - s) ** 1.65),
    )
    grip = sg.build_tsuka_maki_grip(grip_c, n_diamonds=13, tape_w=7.4, tape_thk=1.65, add_menuki=True)

    # CARVED ORNAMENTAL `KASHIRA` (w/ `shitodome` cord-slot trim!) & `FUCHI` (KILLS vertical knurling!)
    kash_body = sg.revolve_profile_rz([(0.0, 0.0), (0.82, 2.2), (1.04, 6.5), (1.06, 22.0), (0.98, 26.0), (0.0, 26.0)], segs=72, scale_x=21.2, scale_y=12.4).translate([10.0, 0.0, 0.0])
    kash_band = sg.build_oval_twisted_rope_ring(14.0, 22.2, 13.0, n_twists=24, strand_r=1.30, cx_offset=10.0)
    # Twin brass `shitodome` cord-eyelets flanking ±Y cheeks of the kashira!
    shito = sg.revolve_profile_rz([(0.0, 0.0), (4.2, 0.0), (4.8, 1.8), (3.2, 3.2), (0.0, 3.2)], segs=24, scale_x=1.45, scale_y=0.75).rotate([90.0, 0.0, 0.0]).translate([10.0, 12.6, 13.0])
    kashira = sg.batch_union([kash_body, kash_band, shito, sg.mirror_y(shito)])

    fuch_body = sg.revolve_profile_rz([(0.0, 264.0), (0.98, 264.0), (1.08, 267.0), (1.08, 287.0), (0.98, 290.0), (0.0, 290.0)], segs=72, scale_x=21.6, scale_y=12.8)
    fuch_band = sg.build_oval_twisted_rope_ring(277.0, 22.8, 13.6, n_twists=24, strand_r=1.35)
    fuch_rim_b = sg.build_oval_ferrule_collar(266.0, 4.2, 22.2, 13.2, style="cnc_chamfer", segs=72)
    fuch_rim_t = sg.build_oval_ferrule_collar(288.0, 4.4, 22.4, 13.4, style="cnc_chamfer", segs=72)
    fuchi = sg.batch_union([fuch_body, fuch_band, fuch_rim_b, fuch_rim_t])

    # 2. TRUE 12-FOLD OPEN-PIERCED `ASANOHA` KUMIKO TSUBA + DUAL STEPPED `SEPPA` (`118x110 mm`)!
    tsuba = sg.build_kumiko_tsuba(z_center=296.0, outer_rx=59.0, outer_ry=55.0, thick_z=4.6, n_petals=12, style="asanoha")

    # 3. TALL `52 mm` FACETED `HABAKI` W/ PROUD GEOMETRIC KUMIKO CHEVRON RELIEF BANDS (ZERO missed grooves!)
    hab_core = sg.build_sculpted_habaki(301.5, height=52.0, x_edge=-21.5, x_spine=19.2, half_thick=9.8)
    # Emboss crisp raised geometric diamond-chevron bands cleanly flush across BOTH ±Y faces of the tapered habaki!
    hab_reliefs = []
    for iz, zb in enumerate((310.0, 323.0, 336.0)):
        s_h = (zb - 301.5) / 52.0
        y_f = 9.8 * (1.0 - 0.22 * (s_h ** 0.92))
        # Crisp raised chevron zig-zag rib sweeping cleanly across the habaki cheek (`x = -14..+14`)!
        z_pts = np.array([[-13.0, y_f - 0.6, zb], [-6.5, y_f + 0.8, zb + 4.5], [0.0, y_f + 1.0, zb], [6.5, y_f + 0.8, zb + 4.5], [13.0, y_f - 0.6, zb]])
        r_bar = sg.sweep_3d_sculpted_arm(z_pts, 1.35, 1.25, profile="gothic_keel")
        hab_reliefs.extend([r_bar, sg.mirror_y(r_bar)])
    # Crisp raised top & bottom habaki collar moldings
    for zb_m, r_sc in ((304.5, 1.04), (349.5, 0.89)):
        hab_reliefs.append(sg.build_oval_ferrule_collar(zb_m, 3.6, 20.5 * r_sc, 9.8 * r_sc, style="cnc_chamfer", segs=64))
    habaki = sg.batch_union([hab_core, *hab_reliefs])

    # 4. True Curved `sori` Katana Blade (`Z = 342..1084`) + EXPLICIT BOOLEAN-CARVED ROUND-ENDED `BO-HI` FULLER!
    us_c = np.linspace(0.0, 1.0, 184)
    z_line = 342.0 + 742.0 * us_c
    x_line = 48.0 * (us_c ** 1.85)
    cline = np.column_stack([x_line, z_line])

    def katana_prof(u: float):
        if u < 0.875:
            w_ed = 19.8 * (1.0 - 0.18 * (u / 0.875))
            w_sp = 17.0 * (1.0 - 0.18 * (u / 0.875))
            x_r = +0.26 * w_sp
            ht = 8.4 * (1.0 - 0.40 * (u ** 1.06))
        else:
            t = (u - 0.875) / 0.125
            w_ed = 16.2 * (1.0 - 0.93 * (t ** 1.38))
            w_sp = 13.9 * (1.0 - 0.86 * (t ** 1.94))
            x_r = +0.26 * w_sp * (1.0 - 0.65 * (t ** 0.70))
            ht = 4.7 * (1.0 - 0.58 * (t ** 1.15))
        return -w_ed, +w_sp, x_r, ht, 0.0, 0.0

    blade = sg.build_curved_spine_blade(cline, katana_prof, section_kind="katana_shinogi", edge_half_t=0.90)

    # EXPLICIT CRISP BOOLEAN-CARVED ROUND-ENDED `BO-HI` BLOOD GROOVE sweeping cleanly along exact `sori` spine (`u = 0.01..0.835`)!
    us_bh = np.linspace(0.01, 0.835, 96)
    bh_pts = []
    bh_r = []
    for u in us_bh:
        z_u = 342.0 + 742.0 * float(u)
        x_u = 48.0 * (float(u) ** 1.85)
        w_sp = 17.0 * (1.0 - 0.18 * (float(u) / 0.875))
        ht_u = 8.4 * (1.0 - 0.40 * (float(u) ** 1.06))
        # Position bo-hi cleanly on the flat shinogi-ji cheek between ridge & dorsal spine!
        x_bh = x_u + 0.62 * w_sp
        # Round-ended runout taper at very end (`u > 0.81`)
        r_end = 1.0 - 0.72 * max(0.0, (float(u) - 0.81) / 0.025)
        bh_pts.append([x_bh, ht_u + 1.1, z_u])
        bh_r.append(3.2 * r_end)
    bh_cut_pos = sg.sweep_3d_sculpted_arm(np.asarray(bh_pts), np.asarray(bh_r) * 1.15, np.asarray(bh_r) * 0.95, profile="round")
    blade = sg.batch_diff(blade, [bh_cut_pos, sg.mirror_y(bh_cut_pos)])

    return sg.batch_union([kashira, grip, fuchi, tsuba, habaki, blade])


def build_b4_abyssal_bone_r06() -> mf.Manifold:
    """
    R06 Museum-Grade Overhaul for C05 Abyssal Ossuary Bone & Coral Recurve Warblade:
      - KILLS melted-wax SDF blob completely -> 100% RAZOR-SCULPTED FACETED OSTEOLOGY (`0` voxel melt!):
      - HEAVY FENESTRATED PELVIC/SKULL BONE ARCH CROSSGUARD (`276 mm` span!) with TWO BOLD ENCLOSED
        CHAMFERED EYE-SOCKET FENESTRATIONS, furrowed brow ridges, longitudinal carved cortical bone
        striations, heavy upturned cranial horns & lower tusks!
      - 20 DRAMATIC LONG SEPARATED CURVED DORSAL BONE RIB-CLAWS (`32–52 mm` true free reach past the
        blade spine!) arcing fiercely from a segmented vertebral ridge + 3-rib bone shroud clamping ricasso!
      - 8 TRUE INTERLOCKING ARTICULATED ANATOMICAL VERTEBRAE (concave faceted hourglass spool + sharp
        left/right transverse spurs + dorsal spinous spur + recessed dark joint neck) -> chiseled fang pommel!
    """
    parts: list[mf.Manifold] = []

    # 1. TRUE INTERLOCKING ARTICULATED VERTEBRAE GRIP (`8` distinct anatomical vertebrae, `Z = 54..282`)!
    def _grip_cx(s: float) -> float:
        return 10.0 * math.sin(math.pi * s) + 4.0 * (1.0 - s)

    # Recessed dark intervertebral spinal cord core linking all 8 vertebrae cleanly
    s_core = np.linspace(0.0, 1.0, 40)
    core_pts = np.column_stack([np.array([_grip_cx(float(s)) for s in s_core]), np.zeros(40), 50.0 + s_core * 238.0])
    parts.append(sg.sweep_3d_sculpted_arm(core_pts, 9.6, 8.8, profile="forged_octagonal"))

    for k in range(8):
        sk = (k + 0.5) / 8.0
        zk = 56.0 + sk * 224.0
        cxk = _grip_cx(sk)
        # Graduated scale (stouter near guard & pommel, ergonomic waist in mid-grip!)
        sc_v = 0.88 + 0.24 * ((2.0 * sk - 1.0) ** 2)
        # Concave faceted hourglass vertebral centrum spool w/ crisp flared epiphyseal rims & cortical flutes!
        v_car = sg.SwordGripCarrier(zk - 11.5, zk + 11.5, rx_mid=15.0 * sc_v, ry_mid=12.6 * sc_v, waist_pinch=-0.26, curve_x_fn=lambda s, c=cxk: np.full_like(s, c))
        vert_body = v_car.build_core_manifold(n_theta=64, n_z=18, flute_count=12, flute_depth=0.95)
        # Sharp dorsal spinous fin process sweeping back-up on `+X`
        sp_pts = sg.sample_bezier_3d([cxk + 8.0 * sc_v, 0.0, zk - 5.0], [cxk + 22.0 * sc_v, 0.0, zk - 1.0], [cxk + 29.0 * sc_v, 0.0, zk + 5.0], [cxk + 20.0 * sc_v, 0.0, zk + 12.0], 14)
        spinous = sg.sweep_3d_sculpted_arm(sp_pts, np.linspace(4.8 * sc_v, 1.4, 14), np.linspace(4.6 * sc_v, 1.3, 14), profile="gothic_keel")
        # Paired sharp lateral transverse wing spurs protruding cleanly on `±Y`!
        tr_r = sg.sweep_3d_sculpted_arm(np.array([[cxk, 9.0 * sc_v, zk], [cxk - 3.0, 19.5 * sc_v, zk - 2.0], [cxk - 6.0, 23.5 * sc_v, zk - 6.0]]), np.array([4.4, 2.8, 1.3]) * sc_v, np.array([4.0, 2.6, 1.2]) * sc_v, profile="gothic_keel")
        parts.extend([vert_body, spinous, tr_r, sg.mirror_y(tr_r)])

    # 2. CHISELED FACETED BONE-HORN CLAW POMMEL w/ Longitudinal Cortical Ridges (`Z = 0..64`)!
    p_pts = sg.sample_bezier_3d([4.0, 0.0, 64.0], [-6.0, 0.0, 32.0], [-42.0, 0.0, 4.0], [-88.0, 0.0, 28.0], 36)
    parts.append(sg.sweep_3d_sculpted_arm(p_pts, np.linspace(16.0, 2.0, 36), np.linspace(14.0, 1.8, 36), profile="fluted_rib"))
    # Secondary jagged calcaneus heel-claw spur pointing down-back!
    p_spur = sg.sample_bezier_3d([6.0, 0.0, 56.0], [22.0, 0.0, 42.0], [28.0, 0.0, 24.0], [18.0, 0.0, 8.0], 20)
    parts.append(sg.sweep_3d_sculpted_arm(p_spur, np.linspace(9.0, 1.6, 20), np.linspace(8.0, 1.5, 20), profile="gothic_keel"))

    # 3. HEAVY FENESTRATED SKULL / PELVIC BONE ARCH CROSSGUARD PLATE (`Z = 252..374`, `284 mm` span!)
    # Sculpted broad winged cranial arch plate enclosing TWO CRISP CHAMFERED EYE-SOCKET FENESTRATIONS!
    arch_poly = [
        (0.0, 254.0), (54.0, 256.0), (108.0, 276.0), (126.0, 316.0), (106.0, 344.0),
        (58.0, 328.0), (26.0, 336.0), (0.0, 348.0),
        (-26.0, 336.0), (-58.0, 324.0), (-104.0, 336.0), (-122.0, 308.0), (-102.0, 270.0), (-54.0, 256.0),
    ]
    arch_plate = sg.make_beveled_xz_cutter(arch_poly, half_depth_y=15.5, bevel_out=-3.6, bevel_y=10.5)
    # TWO BOLD ENCLOSED CHAMFERED EYE-SOCKET FENESTRATIONS punched cleanly inside the heavy bone arch!
    eye_cuts, eye_rims = [], []
    for cx_e, cz_e, rx_e, rz_e, tilt in ((62.0, 294.0, 22.0, 14.5, 16.0), (-60.0, 290.0, 20.5, 13.5, -14.0)):
        ths_e = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        e_poly = [(cx_e + rx_e * math.cos(a) * ct - rz_e * math.sin(a) * st, cz_e + rx_e * math.cos(a) * st + rz_e * math.sin(a) * ct) for a in ths_e]
        eye_cuts.append(sg.make_beveled_xz_cutter(e_poly, half_depth_y=20.0, bevel_out=2.6, bevel_y=2.8))
        # Proud furrowed osteological orbital rim ridge framing each eye socket!
        eye_rims.append(sg.sweep_3d_sculpted_arm(np.array([[px, 0.0, pz] for px, pz in e_poly]), 4.4, 15.8, profile="fluted_rib", closed_loop=True))
    arch_plate = sg.batch_diff(arch_plate, eye_cuts)
    parts.extend([arch_plate, *eye_rims])

    # Furrowed Cranial Nasal Crest & Fluted Heavy Upturned Horns + Lower Bone Tusks (`fluted_rib` cortical ridges!)
    nasal = sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d([0.0, 0.0, 256.0], [0.0, 4.0, 294.0], [0.0, 2.0, 336.0], [0.0, 0.0, 368.0], 22), np.linspace(14.0, 5.0, 22), np.linspace(17.5, 9.0, 22), profile="fluted_rib")
    parts.extend([nasal, sg.mirror_y(nasal)])
    horn_specs = [
        # Massive fluted upturned right & left cranial horns sweeping cleanly OUTSIDE blade zone!
        (sg.sample_bezier_3d([72.0, 0.0, 314.0], [116.0, 0.0, 342.0], [142.0, 0.0, 384.0], [134.0, 0.0, 444.0], 32), 13.0, 2.0),
        (sg.sample_bezier_3d([-70.0, 0.0, 308.0], [-112.0, 0.0, 334.0], [-136.0, 0.0, 374.0], [-128.0, 0.0, 424.0], 30), 12.5, 2.0),
        # Heavy downward bone tusks framing the lower guard silhouette
        (sg.sample_bezier_3d([84.0, 0.0, 272.0], [116.0, 0.0, 260.0], [134.0, 0.0, 240.0], [126.0, 0.0, 212.0], 22), 9.2, 1.8),
        (sg.sample_bezier_3d([-82.0, 0.0, 268.0], [-112.0, 0.0, 256.0], [-128.0, 0.0, 236.0], [-120.0, 0.0, 210.0], 22), 8.8, 1.8),
    ]
    for pts_h, r0, r1 in horn_specs:
        parts.append(sg.sweep_3d_sculpted_arm(pts_h, np.linspace(r0, r1, len(pts_h)), np.linspace(r0 * 0.90, r1, len(pts_h)), profile="fluted_rib"))

    # 3-Rib Sculpted Bone Shroud clamping cleanly over BOTH `±Y` cheeks of the blade ricasso (`Z = 310..420`)!
    for sy in (+1.0, -1.0):
        for r_off, z_end, x_end in ((10.0, 422.0, 34.0), (-2.0, 396.0, 12.0), (-14.0, 376.0, -12.0)):
            r_sh = sg.sample_bezier_3d([r_off, sy * 15.5, 308.0], [r_off + 8.0, sy * 14.0, 344.0], [x_end, sy * 10.5, z_end - 22.0], [x_end, sy * 4.0, z_end], 20)
            parts.append(sg.sweep_3d_sculpted_arm(r_sh, np.linspace(5.4, 1.4, 20), np.linspace(4.2, 1.2, 20), profile="fluted_rib"))

    # 4. HEAVY RECURVED WARBLADE + SEGMENTED VERTEBRAL SPINE + 20 LONG SEPARATED DORSAL RIB-CLAWS (`32–52 mm` REACH!)
    z_bl0, bl_len = 294.0, 814.0

    def _cx_w(u: float):
        cx = 22.0 * math.sin(1.16 * math.pi * u) - 16.0 * (u ** 1.85)
        belly = 1.0 + 0.34 * (math.sin(math.pi * (u ** 0.85)) ** 1.3)
        w = 43.0 * (1.0 - 0.88 * (u ** 1.48)) * belly
        return cx, w

    def cleaver_prof(u: float):
        cx, w = _cx_w(u)
        ht = 10.8 * (1.0 - 0.56 * (u ** 1.08))
        fw = 0.38 if (0.08 < u < 0.84) else 0.0
        fd = 0.54 * (math.sin(math.pi * (u - 0.08) / 0.76) ** 0.38) if (0.08 < u < 0.84) else 0.0
        return cx - w * 1.15, cx + w * 0.85, cx + 0.14 * w, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, cleaver_prof, section_kind="hollow_ground", n_steps=160, hollow_k=0.54)

    # Segmented Vertebral Spine Ridge along exact outer dorsal edge (`x_spine = cx + 0.85*w`)!
    us_sp = np.linspace(0.05, 0.84, 96)
    sp_pts = np.asarray([[_cx_w(float(u))[0] + _cx_w(float(u))[1] * 0.80, 0.0, z_bl0 + float(u) * bl_len] for u in us_sp])
    sp_mod = 1.0 + 0.28 * (np.sin(20.0 * math.pi * np.linspace(0.0, 1.0, 96)) ** 2)
    parts.append(sg.sweep_3d_sculpted_arm(sp_pts, np.linspace(7.8, 3.0, 96) * sp_mod, np.linspace(9.4, 3.6, 96) * sp_mod, profile="fluted_rib"))

    # 20 DRAMATIC SEPARATED CURVED BONE RIB-CLAWS projecting `32–52 mm` FREE PAST THE SPINE EDGE (`x_edge = cx + 0.85*w`)!
    for idx_t, u_t in enumerate(np.linspace(0.14, 0.80, 20)):
        sc = 1.28 - 0.044 * idx_t
        cx_t, w_t = _cx_w(float(u_t))
        z_t = z_bl0 + float(u_t) * bl_len
        # Start rooted solidly at spine edge (`0.78*w`) and sweep `34..52 mm` FREE OUTWARD beyond `0.85*w`!
        x_sp = cx_t + w_t * 0.78
        # Faceted bone socket knuckle at rib root
        parts.append(sg.revolve_profile_rz([(0.0, -5.5 * sc), (6.5 * sc, -3.5 * sc), (7.6 * sc, 0.0), (6.5 * sc, 3.5 * sc), (0.0, 5.5 * sc)], segs=8).translate([x_sp, 0.0, z_t]))
        t_pts = sg.sample_bezier_3d(
            [x_sp - 4.0, 0.0, z_t - 6.0 * sc],
            [x_sp + 16.0 * sc, 0.0, z_t + 6.0 * sc],
            [x_sp + 34.0 * sc, 0.0, z_t + 18.0 * sc],
            [x_sp + 44.0 * sc, 0.0, z_t + 36.0 * sc],
            20,
        )
        parts.append(sg.sweep_3d_sculpted_arm(t_pts, np.linspace(6.6 * sc, 1.45, 20), np.linspace(5.6 * sc, 1.35, 20), profile="fluted_rib"))

    # Swept Concave Forged Edge Scallops + 2 Crisp Bone-Framed Teardrop Ricasso Windows!
    edge_cuts, win_cuts, win_frames = [], [], []
    for u_s, r_s in ((0.11, 13.0), (0.165, 11.0), (0.215, 9.5)):
        cxs, ws = _cx_w(u_s)
        zs = z_bl0 + u_s * bl_len
        x_ed = cxs - ws * 1.15
        ths_s = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
        edge_cuts.append(sg.make_beveled_xz_cutter([(x_ed - 3.5 + r_s * 0.85 * math.cos(a), zs + r_s * math.sin(a)) for a in ths_s], half_depth_y=16.0, bevel_out=1.6, bevel_y=1.6))
    for u_f, dz_f, hw_f in ((0.21, 34.0, 6.8), (0.34, 25.0, 5.2)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.04 * wf
        ts_o = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
        poly_f = [(xc + hw_f * math.sin(a) * (1.0 - 0.25 * math.cos(a)), zf + dz_f * math.cos(a)) for a in ts_o]
        win_cuts.append(sg.make_beveled_xz_cutter(poly_f, half_depth_y=16.0, bevel_out=1.6, bevel_y=1.8))
        win_frames.append(sg.sweep_3d_sculpted_arm(np.array([[px, 0.0, pz] for px, pz in poly_f]), 2.4, 9.8, profile="fluted_rib", closed_loop=True))

    blade = sg.batch_union([sg.batch_diff(blade, [*edge_cuts, *win_cuts]), *win_frames])
    return sg.batch_union([*parts, blade])


# ==============================================================================
# ROUND 07: GRAND FINALE COLLECTOR-PROP LOCK (`8.6–9.2+/10` TARGET ACROSS B1..B4!)
# ==============================================================================
def build_b1_cathedral_r07() -> mf.Manifold:
    """
    R07 Collector-Prop Lock for C01 Cathedral Reliquary Greatsword:
      - DELETED ALL 6 unrequested picket/candle spires!
      - Graceful UPWARD-SWEEPING CONCAVE CRESCENT ARCH crossguard (`+34 mm` vertical sweep!) with
        deep through-pierced trefoil arcade bays, integrated subtle chamfered crocket nodes, & flared
        Gothic fleur quillon capitals!
      - Lowered & FUSED Gothic Y-Tracery ricasso bay seating directly behind the multi-stepped
        central Gothic gable portal, framed by a smooth concave ogee ricasso waist (zero abrupt step!).
      - Tiered cathedral crown collar capping the openwork lantern-cage pommel!
    """
    # 1. Openwork Cathedral Belfry Lantern Pommel + Tiered Octagonal Crown Collar (`Z = 0..124`)!
    pom_parts: list[mf.Manifold] = []
    pom_parts.append(sg.revolve_profile_rz(
        [(0.0, 0.0), (2.2, 7.5), (6.5, 16.5), (4.2, 20.5), (14.5, 29.0), (27.5, 37.0), (32.0, 43.0), (26.5, 50.0), (0.0, 50.0)],
        segs=8, scale_x=1.08, scale_y=0.92,
    ).rotate([0.0, 0.0, 22.5]))
    # Tiered cathedral crown collar above lantern transitioning gracefully into grip (`Z = 92..126`)!
    pom_parts.append(sg.revolve_profile_rz(
        [(0.0, 92.0), (28.5, 92.0), (33.5, 98.0), (29.0, 103.0), (31.5, 107.0), (26.0, 113.0), (22.0, 126.0), (0.0, 126.0)],
        segs=8, scale_x=1.08, scale_y=0.92,
    ).rotate([0.0, 0.0, 22.5]))
    pom_parts.append(sg.revolve_profile_rz([(0.0, 46.0), (11.5, 46.0), (11.5, 96.0), (0.0, 96.0)], segs=8).rotate([0.0, 0.0, 22.5]))
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        sx, sy = math.cos(ang), math.sin(ang)
        p_pts = sg.sample_bezier_3d([sx * 24.5 * 1.08, sy * 24.5 * 0.92, 43.0], [sx * 29.0 * 1.08, sy * 29.0 * 0.92, 60.0], [sx * 28.5 * 1.08, sy * 28.5 * 0.92, 82.0], [sx * 25.0 * 1.08, sy * 25.0 * 0.92, 97.0], 20)
        pom_parts.append(sg.sweep_3d_sculpted_arm(p_pts, 4.6, 4.6, profile="gothic_keel"))
        a_next, a_mid = math.radians((k + 1) * 90.0 + 45.0), math.radians(k * 90.0 + 90.0)
        p0 = [26.0 * 1.08 * math.cos(ang), 26.0 * 0.92 * math.sin(ang), 75.0]
        p1 = [26.0 * 1.08 * math.cos(a_next), 26.0 * 0.92 * math.sin(a_next), 75.0]
        pm = [25.0 * 1.08 * math.cos(a_mid), 25.0 * 0.92 * math.sin(a_mid), 92.0]
        pom_parts.append(sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d(p0, [0.5 * (p0[0] + pm[0]), 0.5 * (p0[1] + pm[1]), 85.0], pm, pm, 10), 2.8, 2.8, profile="gothic_keel"))
        pom_parts.append(sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d(p1, [0.5 * (p1[0] + pm[0]), 0.5 * (p1[1] + pm[1]), 85.0], pm, pm, 10), 2.8, 2.8, profile="gothic_keel"))
    pom = sg.batch_union(pom_parts)

    # 2. Deeply Fluted Colonnette Two-Handed Grip + Stepped Octagonal Collars (`Z = 120..344`)
    grip_c = sg.SwordGripCarrier(120.0, 344.0, rx_mid=21.0, ry_mid=15.6, waist_pinch=0.16)
    grip = sg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=3.6, twist_deg=0.0, n_annulets=0)
    f_bot = sg.build_oval_ferrule_collar(128.0, 18.0, 23.0, 17.4, style="cathedral_stepped", segs=8)
    f_mid = sg.build_oval_ferrule_collar(232.0, 18.0, 23.4, 17.8, style="cathedral_stepped", segs=8)
    f_top = sg.build_oval_ferrule_collar(334.0, 20.0, 24.6, 18.8, style="cathedral_stepped", segs=8)

    # 3. UPWARD-SWEEPING CONCAVE CRESCENT ARCH GOTHIC CROSSGUARD (ZERO picket spikes! Deep pierced arcade!)
    z_gc = 360.0
    # Dramatic graceful concave upward sweep (`+40 mm` vertical lift toward quillon fleur tips!)
    u_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc + 17.0], [46.0, 0.0, z_gc + 14.0], [102.0, 0.0, z_gc + 32.0], [148.0, 0.0, z_gc + 62.0], n=48)
    l_pts = sg.sample_bezier_3d([0.0, 0.0, z_gc - 17.0], [46.0, 0.0, z_gc - 14.0], [104.0, 0.0, z_gc + 6.0], [150.0, 0.0, z_gc + 40.0], n=48)
    u_beam = sg.sweep_3d_sculpted_arm(u_pts, np.linspace(5.4, 3.6, 48), np.linspace(13.2, 7.6, 48), profile="gothic_keel")
    l_beam = sg.sweep_3d_sculpted_arm(l_pts, np.linspace(5.4, 3.6, 48), np.linspace(13.2, 7.6, 48), profile="gothic_keel")

    corbel_poly = [(18.0, 320.0), (58.0, z_gc - 12.0), (58.0, z_gc - 2.0), (18.0, z_gc - 4.0)]
    corbel_cut = mf.Manifold.cylinder(28.0, 21.0, 21.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([44.0, 14.0, 318.0])
    corbel = mf.Manifold.extrude(mf.CrossSection([corbel_poly]), 12.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 6.3, 0.0]) - corbel_cut

    # Light sculpted pierced trefoil gallery arcade (`3` generous open-through arches!)
    poly_w = [(float(p[0]), float(p[2])) for p in l_pts[6:]] + [(float(p[0]), float(p[2])) for p in u_pts[6:][::-1]]
    wing_web = mf.Manifold.extrude(mf.CrossSection([poly_w]), 8.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 4.2, 0.0])
    lancet_cuts, lancet_frames = [], []
    for idx_l in (14, 25, 36):
        p_lo, p_hi = l_pts[idx_l], u_pts[idx_l]
        xc = 0.5 * (float(p_lo[0]) + float(p_hi[0]))
        zb, zt = float(p_lo[2]) + 2.8, float(p_hi[2]) - 2.6
        hw = 9.8 if idx_l < 30 else 8.0
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb), (xc + hw, zb + 0.44 * (zt - zb)),
            (xc + hw * 0.65, zb + 0.58 * (zt - zb)), (xc + hw * 0.82, zb + 0.72 * (zt - zb)),
            (xc + hw * 0.44, zb + 0.86 * (zt - zb)), (xc, zt),
            (xc - hw * 0.44, zb + 0.86 * (zt - zb)), (xc - hw * 0.82, zb + 0.72 * (zt - zb)),
            (xc - hw * 0.65, zb + 0.58 * (zt - zb)), (xc - hw, zb + 0.44 * (zt - zb)),
        ]
        lancet_cuts.append(sg.make_beveled_xz_cutter(arc_pts, half_depth_y=14.0, bevel_out=1.8, bevel_y=1.8))
        lancet_frames.append(sg.sweep_3d_sculpted_arm(np.array([[px, 0.0, pz] for px, pz in arc_pts]), 1.75, 6.4, profile="gothic_keel", closed_loop=True))
    wing_web = sg.batch_diff(wing_web, lancet_cuts)

    # Subtle integrated chamfered gothic crocket nodes along the swept arch + flared Gothic fleur quillon finial!
    crock_nodes = []
    for idx_n in (19, 30):
        pn = u_pts[idx_n]
        crock_nodes.append(sg.revolve_profile_rz([(0.0, 0.0), (4.6, 0.0), (5.2, 3.2), (2.4, 7.5), (0.0, 9.5)], segs=8).rotate([0.0, -24.0, 0.0]).translate([float(pn[0]), 0.0, float(pn[2]) - 1.0]))
    q_cap = sg.revolve_profile_rz([(0.0, 0.0), (14.5, 0.0), (16.5, 6.0), (11.5, 11.5), (16.0, 17.5), (8.8, 26.5), (0.0, 38.0)], segs=8, scale_x=0.72, scale_y=1.18).rotate([0.0, 56.0, 0.0]).translate([144.0, 0.0, z_gc + 49.0])
    wing_r = sg.batch_union([u_beam, l_beam, corbel, wing_web, *lancet_frames, *crock_nodes, q_cap])

    # Deep Octagonal Reliquary Center Hub + Crisp 8-Petal Rose Window
    hub_shell = sg.revolve_profile_rz([(0.0, -18.5), (29.0, -18.5), (34.5, -13.5), (34.5, 13.5), (29.0, 18.5), (0.0, 18.5)], segs=8).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    rec_cav = mf.Manifold.cylinder(7.5, 25.5, 23.5, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 19.0, z_gc])
    hub_shell = sg.batch_diff(hub_shell, [rec_cav, sg.mirror_y(rec_cav)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=24.8, z_t1=7.8, z_t2=5.6, z_t3=3.8)
    rose_bilat = sg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=11.6, mirror_both_sides=True)

    # Multi-Stepped Central Gothic Gable Portal seamlessly FUSED into the lowered Ricasso Tracery (`Z = 378..466`)!
    ped_outer = sg.make_beveled_xz_cutter([(-38.0, 376.0), (38.0, 376.0), (24.0, 414.0), (0.0, 452.0), (-24.0, 414.0)], half_depth_y=12.4, bevel_out=-2.4, bevel_y=9.2)
    tymp_poly = [(-22.0, 384.0), (22.0, 384.0), (14.0, 412.0), (0.0, 438.0), (-14.0, 412.0)]
    tymp_cut = mf.Manifold.extrude(mf.CrossSection([tymp_poly]), 8.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 16.0, 0.0])
    ped_outer = sg.batch_diff(ped_outer, [tymp_cut, sg.mirror_y(tymp_cut)])
    g_pts_r = sg.sample_bezier_3d([38.0, 0.0, 376.0], [26.0, 0.0, 408.0], [13.0, 0.0, 434.0], [0.0, 0.0, 456.0], 24)
    g_in_r = sg.sample_bezier_3d([22.0, 0.0, 384.0], [15.0, 0.0, 408.0], [8.0, 0.0, 426.0], [0.0, 0.0, 440.0], 18)
    gable_m = sg.batch_union([
        sg.sweep_3d_sculpted_arm(g_pts_r, np.linspace(5.2, 3.0, 24), np.linspace(13.8, 10.6, 24), profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(g_in_r, np.linspace(2.4, 1.7, 18), np.linspace(11.2, 9.8, 18), profile="gothic_keel"),
    ])
    tymp_rose = sg.orient_xy_relief_to_xz_bilateral(fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=10.5, z_outer=3.0, z_foils=2.2), 0.0, 406.0, y_offset=8.0, mirror_both_sides=True)
    guard = sg.batch_union([wing_r, sg.mirror_x(wing_r), hub_shell, rose_bilat, ped_outer, gable_m, sg.mirror_x(gable_m), tymp_rose])

    # 4. SLEEK OGEE-WAISTED GREATSWORD BLADE + CONTINUOUSLY FUSED RICASSO TRACERY BAY (`Z = 380..1204`)!
    z_bl0, bl_len = 380.0, 824.0

    def greatsword_prof(u: float):
        if u < 0.145:
            # Smooth continuous S-ogee concave waisted ricasso -> flared Gothic parrying curve (ZERO abrupt step!)
            t = u / 0.145
            # Graceful inward waist around t=0.42, swelling smoothly into elegant shoulder crest around t=0.84, blending seamlessly to 45mm!
            w = 43.0 - 7.5 * math.sin(math.pi * min(1.0, t / 0.72)) + 10.5 * math.exp(-((t - 0.84) / 0.14) ** 2)
        elif u < 0.80:
            t = (u - 0.145) / 0.655
            w = 44.5 * (1.0 - 0.30 * (t ** 1.06))
        else:
            t = (u - 0.80) / 0.20
            w = 31.1 * (1.0 - 0.94 * (t ** 1.24))
        ht = 9.0 * (1.0 - 0.54 * (u ** 1.08))
        fw = 0.34 if (0.21 < u < 0.78) else 0.0
        fd = 0.46 * (math.sin(math.pi * (u - 0.21) / 0.57) ** 0.30) if (0.21 < u < 0.78) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, greatsword_prof, section_kind="hollow_ground", n_steps=188, edge_half_t=0.96, hollow_k=0.46)

    # LOWERED & FUSED Gothic Y-Tracery Lancet Bay (`Z = 428..542`) seating DIRECTLY into the central gable peak!
    zb_r, zt_r, hw_r = 428.0, 542.0, 14.0
    bay_poly = [(0.0, zb_r), (hw_r, zb_r + 12.0), (hw_r, zt_r - 30.0), (hw_r * 0.56, zt_r - 10.0), (0.0, zt_r), (-hw_r * 0.56, zt_r - 10.0), (-hw_r, zt_r - 30.0), (-hw_r, zb_r + 12.0)]
    bay_rec = mf.Manifold.extrude(mf.CrossSection([bay_poly]), 8.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 12.0, 0.0])
    blade = sg.batch_diff(blade, [bay_rec, sg.mirror_y(bay_rec)])
    bay_frame = sg.sweep_3d_sculpted_arm(np.array([[px, 0.0, pz] for px, pz in bay_poly]), 2.0, 9.2, profile="gothic_keel", closed_loop=True)
    y_stem = sg.sweep_3d_sculpted_arm(np.array([[0.0, 0.0, zb_r + 2.0], [0.0, 0.0, zb_r + 68.0]]), 1.7, 7.6, profile="gothic_keel")
    y_br_r = sg.sweep_3d_sculpted_arm(sg.sample_bezier_3d([0.0, 0.0, zb_r + 64.0], [4.0, 0.0, zb_r + 82.0], [10.0, 0.0, zb_r + 92.0], [hw_r * 0.72, 0.0, zt_r - 16.0], 14), 1.5, 7.4, profile="gothic_keel")
    mini_tref = sg.orient_xy_relief_to_xz_bilateral(fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=7.8, z_outer=2.6, z_foils=2.0), 0.0, zt_r - 24.0, y_offset=4.9, mirror_both_sides=True)
    blade = sg.batch_union([blade, bay_frame, y_stem, y_br_r, sg.mirror_x(y_br_r), mini_tref])

    return sg.batch_union([pom, grip, f_bot, f_mid, f_top, guard, blade])


def build_b2_clockwork_rapier_r07() -> mf.Manifold:
    """
    R07 Collector-Prop Lock for C03 Clockwork Astrolabe Swept-Hilt Rapier (`9.0+/10` target!):
      - REPLACES pointed Gothic `Λ` hood -> TWO CONCENTRIC ELLIPTICAL ASTROLABE RINGS framing a
        delicate pierced horological filigree ricasso collar!
      - ADDS signature sweeping RIGHT-SIDE (`+X`) UPWARD C-SCROLL WHISKER springing cleanly from the
        bezel/quillon junction!
      - Thickens horizontal quillons into HEAVY TURNED HOROLOGICAL BALUSTER FINIALS!
      - Smooth tangential inner swept-hilt junction at upper grip ferrule (ZERO hairpin pinch!).
    """
    def _hr_ring(rm: float, hw: float, hh: float) -> mf.Manifold:
        ths = np.linspace(0.0, 2.0 * math.pi, 136, endpoint=False)
        return sg.sweep_3d_sculpted_arm(np.column_stack([rm * np.cos(ths), np.zeros(136), rm * np.sin(ths)]), hw, hh, profile="cnc_hex", ref_normal=(0.0, 1.0, 0.0), closed_loop=True)

    zc_p, or_p = 44.0, 29.0
    pom_cage = sg.batch_union([
        _hr_ring(or_p, 2.8, 2.8),
        _hr_ring(or_p - 2.4, 2.2, 2.2).rotate([0.0, 0.0, 60.0]),
        _hr_ring(or_p - 2.4, 2.2, 2.2).rotate([0.0, 0.0, -60.0]),
        _hr_ring(or_p - 3.8, 2.1, 2.0).rotate([90.0, 0.0, 0.0]).rotate([16.0, -12.0, 0.0]),
        mf.Manifold.sphere(or_p * 0.36, circular_segments=40),
        mf.Manifold.cylinder(or_p * 2.15, 2.6, 2.6, circular_segments=24).translate([0.0, 0.0, -or_p * 1.05]),
    ]).translate([0.0, 0.0, zc_p])
    pom_gear = sg.build_involute_gear_xz(0.0, zc_p, module=1.50, n_teeth=16, half_thick_y=2.6, n_spokes=5, rim_width=2.0, hub_r=4.8)
    pom_fin = sg.revolve_profile_rz([(0.0, 0.0), (1.4, 4.5), (5.2, 10.5), (2.6, 14.5), (7.0, 18.0), (0.0, 18.0)], segs=48)
    pom_neck = sg.revolve_profile_rz([(0.0, 69.0), (9.5, 69.0), (13.0, 74.0), (10.5, 78.5), (16.5, 84.0), (18.5, 88.5), (16.5, 93.0), (0.0, 93.0)], segs=64)
    pom = sg.batch_union([pom_cage, pom_gear, pom_fin, pom_neck])

    grip_c = sg.SwordGripCarrier(88.0, 212.0, rx_mid=15.0, ry_mid=12.8, waist_pinch=0.16)
    grip_core = grip_c.build_core_manifold(n_theta=112, n_z=72)
    ts_w = np.linspace(0.0, 1.0, 220)
    zs_w = 97.0 + ts_w * 106.0
    env_w = np.minimum(1.0, np.minimum(ts_w, 1.0 - ts_w) / 0.04)
    wires = []
    for k in range(3):
        ths_k = (2.0 * math.pi * k / 3.0) + 2.0 * math.pi * 6.0 * ts_w
        pts_k = grip_c.eval_xyz(ths_k, zs_w, 0.52 * env_w)
        wires.append(sg.sweep_3d_sculpted_arm(pts_k, 0.88 * (0.4 + 0.6 * env_w), 0.88 * (0.4 + 0.6 * env_w), profile="round", ref_normal=(0.0, 0.0, 1.0)))
    f_bot = sg.build_oval_ferrule_collar(95.0, 14.0, 16.6, 14.4, style="beaded_molding", segs=84)
    f_top_neck = sg.revolve_profile_rz([(0.0, 196.0), (16.5, 196.0), (18.6, 202.0), (13.8, 209.0), (17.2, 216.0), (21.0, 224.0), (0.0, 224.0)], segs=64, scale_x=1.12, scale_y=0.86)

    # 3-Layer Unobstructed Chronometer Watch Dial (`Z_gc = 264`)
    z_gc = 264.0
    ths = np.linspace(0.0, 2.0 * math.pi, 160, endpoint=False)
    backplate = mf.Manifold.cylinder(4.2, 44.5, 44.5, circular_segments=112).rotate([90.0, 0.0, 0.0]).translate([0.0, 2.1, z_gc])
    ticks = []
    for k in range(24):
        a = 2.0 * math.pi * k / 24.0
        r0 = 34.0 if (k % 2 == 0) else 37.5
        p0, p1 = [r0 * math.cos(a), 0.0, z_gc + r0 * math.sin(a)], [42.5 * math.cos(a), 0.0, z_gc + 42.5 * math.sin(a)]
        ticks.append(sg.sweep_3d_sculpted_arm(np.array([p0, 0.5 * (np.array(p0) + np.array(p1)), p1]), 1.0 if (k % 2 == 0) else 0.65, 3.6, profile="cnc_hex"))

    swiss_flat = ck.make_swiss_curved_spoke_gear_flat(cx=0.0, cy=0.0, module=1.82, n_teeth=24, z_bot=-0.25, z_top=5.2, n_spokes=6, rim_width=2.6, hub_r=6.2, hub_z_extra=1.0, corbel_lower_teeth=0.0).scale([1.0 / ck.XC, 1.0, 1.0])
    swiss_main = sg.orient_xy_relief_to_xz_bilateral(swiss_flat, 0.0, z_gc, y_offset=0.0, mirror_both_sides=True)
    coax_pinion = sg.build_involute_gear_xz(0.0, z_gc, module=1.40, n_teeth=14, half_thick_y=7.2, n_spokes=0, rim_width=2.0, hub_r=5.0)
    sat_1 = sg.build_involute_gear_xz(26.0, z_gc + 7.0, module=1.22, n_teeth=14, half_thick_y=6.2, n_spokes=5, rim_width=1.7, hub_r=3.6, phase_rad=0.20)
    sat_2 = sg.build_involute_gear_xz(-24.5, z_gc - 11.0, module=1.22, n_teeth=14, half_thick_y=6.2, n_spokes=5, rim_width=1.7, hub_r=3.6)
    sat_3 = sg.build_involute_gear_xz(-14.0, z_gc + 23.0, module=1.08, n_teeth=12, half_thick_y=5.6, n_spokes=4, rim_width=1.5, hub_r=2.8)
    h_hand = sg.sweep_3d_sculpted_arm(np.array([[0.0, 8.2, z_gc], [-14.0, 8.2, z_gc + 10.0], [-24.0, 8.2, z_gc + 17.5]]), np.array([2.2, 1.8, 0.55]), np.array([1.2, 1.1, 0.6]), profile="gothic_keel")
    m_hand = sg.sweep_3d_sculpted_arm(np.array([[0.0, 8.6, z_gc], [18.0, 8.6, z_gc + 14.0], [34.0, 8.6, z_gc + 26.0]]), np.array([1.8, 1.5, 0.45]), np.array([1.1, 1.0, 0.55]), profile="gothic_keel")
    hands = sg.batch_union([h_hand, m_hand, sg.mirror_y(h_hand), sg.mirror_y(m_hand)])
    chaton_c = sg.revolve_profile_rz([(0.0, -10.2), (4.2, -10.2), (6.2, -8.2), (7.6, -6.2), (7.6, 6.2), (6.2, 8.2), (4.2, 10.2), (0.0, 10.2)], segs=36).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])

    outer_bezel = sg.sweep_3d_sculpted_arm(np.column_stack([47.5 * np.cos(ths), np.zeros(160), z_gc + 47.5 * np.sin(ths)]), 4.8, 9.6, profile="forged_octagonal", closed_loop=True)
    inner_step = sg.sweep_3d_sculpted_arm(np.column_stack([41.5 * np.cos(ths), np.zeros(160), z_gc + 41.5 * np.sin(ths)]), 2.2, 7.6, profile="cnc_hex", closed_loop=True)
    milgrain = []
    for k in range(48):
        a = 2.0 * math.pi * k / 48.0
        mx, mz = 44.8 * math.cos(a), z_gc + 44.8 * math.sin(a)
        milgrain.append(mf.Manifold.sphere(1.25, circular_segments=10).translate([mx, +9.2, mz]))
        milgrain.append(mf.Manifold.sphere(1.25, circular_segments=10).translate([mx, -9.2, mz]))

    # HEAVY TURNED CLOCKWORK BALUSTER QUILLONS (stepped baluster urn finials replacing thin cone tips!)
    q_rod_r = sg.revolve_profile_rz(
        [(0.0, 45.5), (7.6, 45.5), (9.2, 53.0), (5.8, 60.0), (5.2, 104.0), (9.6, 111.0), (11.2, 118.0), (9.4, 125.0), (6.2, 130.0), (7.8, 134.0), (4.2, 139.0), (0.0, 144.0)],
        segs=56,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_gc])
    q_flutes_r = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.18, n_teeth=18, z_bot=0.0, z_top=12.5, n_spokes=0, hollow_spokes=False, x_comp=1.0).rotate([0.0, 90.0, 0.0]).translate([111.8, 0.0, z_gc])
    q_r = sg.batch_union([q_rod_r, q_flutes_r])

    # SIGNATURE ASYMMETRIC RIGHT-SIDE (`+X`) UPWARD SWEEPING C-SCROLL WHISKER springing off bezel/quillon!
    cscroll_pts = sg.sample_bezier_3d([54.0, 0.0, z_gc + 4.0], [108.0, 4.0, z_gc + 18.0], [122.0, 6.0, z_gc + 76.0], [80.0, 2.0, z_gc + 104.0], 44)
    cscroll_curl = sg.sample_bezier_3d([80.0, 2.0, z_gc + 104.0], [56.0, 0.0, z_gc + 110.0], [52.0, 0.0, z_gc + 90.0], [68.0, 0.0, z_gc + 84.0], 20)
    cscroll = sg.batch_union([
        sg.sweep_3d_sculpted_arm(cscroll_pts, np.linspace(5.2, 2.4, 44), np.linspace(6.2, 3.0, 44), profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(cscroll_curl, np.linspace(2.4, 1.4, 20), np.linspace(3.0, 1.8, 20), profile="gothic_keel"),
        mf.Manifold.sphere(4.2, circular_segments=16).translate([68.0, 0.0, z_gc + 84.0]),
    ])

    # Smooth Swept Knuckle-Bow + Tangential Secondary Guard Ribbon (ZERO tight hairpin pinch at grip collar!)
    ts_k = np.linspace(0.0, 1.0, 56)
    kb_pts = sg.sample_bezier_3d([50.0, 0.0, z_gc - 2.0], [112.0, 8.0, 214.0], [102.0, 6.0, 112.0], [15.0, 0.0, 82.0], 56)
    kb = sg.sweep_3d_sculpted_arm(kb_pts, 4.0 + 2.8 * np.sin(math.pi * ts_k), 5.2 + 1.8 * np.sin(math.pi * ts_k), profile="gothic_keel")
    sc_pts = sg.sample_bezier_3d([46.0, 3.0, z_gc - 18.0], [88.0, 10.0, 202.0], [80.0, 7.0, 128.0], [16.0, 0.0, 96.0], 48)
    sc_arm = sg.sweep_3d_sculpted_arm(sc_pts, 2.8 + 1.6 * np.sin(np.linspace(0, math.pi, 48)), 4.0, profile="gothic_keel")
    sec_ring = sg.sweep_3d_sculpted_arm(np.column_stack([78.0 + 17.0 * np.cos(np.linspace(0, 2 * math.pi, 56, endpoint=False)), np.full(56, 6.0), 172.0 + 17.0 * np.sin(np.linspace(0, 2 * math.pi, 56, endpoint=False))]), 2.5, 3.4, profile="cnc_hex", closed_loop=True)
    sec_gear = sg.build_involute_gear_xz(78.0, 172.0, module=1.12, n_teeth=12, half_thick_y=2.8, n_spokes=4, rim_width=1.7, hub_r=3.0).translate([0.0, 6.0, 0.0])

    # Smooth 3D Hand-Cup Rings anchored tangentially between outer knuckle-bow & lower grip ferrule (ZERO pinch!)
    t_sr = np.linspace(0.0, math.pi, 52)
    sr_front = np.column_stack([-16.0 * np.cos(t_sr) + 38.0 * (np.sin(t_sr) ** 0.8), +48.0 * np.sin(t_sr), 210.0 - 44.0 * np.sin(t_sr)])
    sr_back = np.column_stack([-16.0 * np.cos(t_sr) + 24.0 * (np.sin(t_sr) ** 0.8), -34.0 * np.sin(t_sr), 210.0 - 34.0 * np.sin(t_sr)])
    swept_bars = [
        sg.sweep_3d_sculpted_arm(sr_front, 3.0 + 2.0 * np.sin(t_sr), 4.6, profile="gothic_keel"),
        sg.sweep_3d_sculpted_arm(sr_back, 2.6 + 1.5 * np.sin(t_sr), 4.0, profile="gothic_keel"),
    ]

    # TWO CONCENTRIC ELLIPTICAL ASTROLABE RINGS CRADLING PIERCED FILIGREE RICASSO (KILLS Gothic `Λ` spire hood!)
    ths_e = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    ell_out = sg.sweep_3d_sculpted_arm(np.column_stack([31.0 * np.cos(ths_e), np.zeros(112), 344.0 + 38.0 * np.sin(ths_e)]), 3.4, 5.2, profile="cnc_hex", closed_loop=True)
    ell_in = sg.sweep_3d_sculpted_arm(np.column_stack([22.0 * np.cos(ths_e), np.zeros(112), 344.0 + 28.0 * np.sin(ths_e)]), 2.2, 4.0, profile="cnc_hex", closed_loop=True)
    ric_gear = sg.build_involute_gear_xz(0.0, 344.0, module=1.18, n_teeth=14, half_thick_y=5.2, n_spokes=5, rim_width=1.8, hub_r=3.6)
    ric_col = sg.revolve_profile_rz([(0.0, 376.0), (14.5, 376.0), (17.5, 383.0), (13.0, 392.0), (0.0, 392.0)], segs=48, scale_x=1.22, scale_y=0.68)

    guard = sg.batch_union([
        backplate, *ticks, swiss_main, coax_pinion, sat_1, sat_2, sat_3, hands, chaton_c,
        outer_bezel, inner_step, *milgrain, q_r, sg.mirror_x(q_r), cscroll,
        kb, sc_arm, sec_ring, sec_gear, *swept_bars, ell_out, ell_in, ric_gear, ric_col,
    ])

    def rapier_prof(u: float):
        if u < 0.08:
            return -12.0, +12.0, 0.0, 7.0, 0.0, 0.0
        t = (u - 0.08) / 0.92
        w = 21.0 * (1.0 - 0.88 * (t ** 0.90))
        ht = 9.4 * (1.0 - 0.62 * (t ** 0.94))
        fw = 0.28 if (0.02 < t < 0.36) else 0.0
        fd = 0.36 * math.sin(math.pi * (t - 0.02) / 0.34) if (0.02 < t < 0.36) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = sg.build_sculpted_blade(308.0, 796.0, rapier_prof, section_kind="hollow_ground", n_steps=152, edge_half_t=0.90, hollow_k=0.58)
    return sg.batch_union([pom, grip_core, *wires, f_bot, f_top_neck, guard, blade])


def build_b3_kumiko_katana_r07() -> mf.Manifold:
    """
    R07 Collector-Prop Lock for C04 Shogun Imperial Kumiko & Dragon Katana (`9.0+/10` target!):
      - CONTINUOUS CURVED `SORI` OVAL `RIKKO`-WAISTED TSUKA (`22 mm` sweeping hilt curve continuing
        the exact katana blade arc + `1.88:1` authentic flattened oval section!).
      - CLEAN, NOISE-FREE spaced `samegawa` Emperor's-pearl clusters + crisp beveled `hineri-maki`
        diamond silk wrap + raised Kumiko-diamond `menuki`!
      - BOLD PROUD `7.0 mm` DOUBLE-STEPPED KUMIKO TSUBA (`5.8 mm` proud star bars popping from 1m!)
        + matched enlarged oval-chamfered `kashira` & `fuchi` w/ brass `shitodome`!
    """
    # 1. TRUE CONTINUOUS-SORI CURVED & FLATTENED-OVAL `RIKKO` TSUKA (`22 mm` curve continuation!)
    grip_c = sg.SwordGripCarrier(
        22.0, 286.0, rx_mid=21.0, ry_mid=11.2, waist_pinch=0.22,
        curve_x_fn=lambda s: 22.0 * ((1.0 - s) ** 1.60),
    )
    grip = sg.build_tsuka_maki_grip(grip_c, n_diamonds=13, tape_w=7.4, tape_thk=1.80, add_menuki=True)

    # Enlarged Oval-Chamfered Matching `Kashira` Pommel Cap (`23.0x13.2 mm`, aligned to curved base `X = +22 mm`!)
    kash_body = sg.revolve_profile_rz([(0.0, 0.0), (0.86, 2.5), (1.05, 7.0), (1.08, 24.0), (1.00, 28.0), (0.0, 28.0)], segs=72, scale_x=22.4, scale_y=12.6).rotate([0.0, -7.0, 0.0]).translate([22.0, 0.0, 0.0])
    kash_band = sg.build_oval_twisted_rope_ring(15.0, 23.4, 13.2, n_twists=24, strand_r=1.35, cx_offset=21.2)
    shito = sg.revolve_profile_rz([(0.0, 0.0), (4.6, 0.0), (5.2, 2.0), (3.4, 3.6), (0.0, 3.6)], segs=24, scale_x=1.45, scale_y=0.75).rotate([90.0, 0.0, 0.0]).translate([21.5, 12.8, 14.0])
    kashira = sg.batch_union([kash_body, kash_band, shito, sg.mirror_y(shito)])

    fuch_body = sg.revolve_profile_rz([(0.0, 264.0), (0.98, 264.0), (1.08, 267.0), (1.08, 287.0), (0.98, 290.0), (0.0, 290.0)], segs=72, scale_x=22.2, scale_y=12.6)
    fuch_band = sg.build_oval_twisted_rope_ring(277.0, 23.4, 13.4, n_twists=24, strand_r=1.35)
    fuch_rim_b = sg.build_oval_ferrule_collar(266.0, 4.4, 22.8, 13.0, style="cnc_chamfer", segs=72)
    fuch_rim_t = sg.build_oval_ferrule_collar(288.0, 4.6, 23.0, 13.2, style="cnc_chamfer", segs=72)
    fuchi = sg.batch_union([fuch_body, fuch_band, fuch_rim_b, fuch_rim_t])

    # 2. BOLD PROUD `7.0 mm` DOUBLE-STEPPED 12-FOLD `ASANOHA` KUMIKO TSUBA (pops dramatically at 1m!)
    tsuba = sg.build_kumiko_tsuba(z_center=296.0, outer_rx=60.0, outer_ry=56.0, thick_z=7.0, n_petals=12, style="asanoha")

    # 3. Tall `52 mm` Faceted `Habaki` w/ Proud Geometric Kumiko Chevron Relief Bands
    hab_core = sg.build_sculpted_habaki(302.5, height=52.0, x_edge=-21.5, x_spine=19.2, half_thick=9.8)
    hab_reliefs = []
    for zb in (311.0, 324.0, 337.0):
        s_h = (zb - 302.5) / 52.0
        y_f = 9.8 * (1.0 - 0.22 * (s_h ** 0.92))
        z_pts = np.array([[-13.0, y_f - 0.6, zb], [-6.5, y_f + 1.0, zb + 4.8], [0.0, y_f + 1.2, zb], [6.5, y_f + 1.0, zb + 4.8], [13.0, y_f - 0.6, zb]])
        r_bar = sg.sweep_3d_sculpted_arm(z_pts, 1.45, 1.35, profile="gothic_keel")
        hab_reliefs.extend([r_bar, sg.mirror_y(r_bar)])
    for zb_m, r_sc in ((305.5, 1.04), (350.5, 0.89)):
        hab_reliefs.append(sg.build_oval_ferrule_collar(zb_m, 3.8, 20.5 * r_sc, 9.8 * r_sc, style="cnc_chamfer", segs=64))
    habaki = sg.batch_union([hab_core, *hab_reliefs])

    # 4. True Curved `sori` Katana Blade (`Z = 344..1086`) + Explicit Boolean Round-Ended `Bo-Hi` + Razor `Yokote`!
    us_c = np.linspace(0.0, 1.0, 192)
    z_line = 344.0 + 742.0 * us_c
    x_line = 50.0 * (us_c ** 1.85)
    cline = np.column_stack([x_line, z_line])

    def katana_prof(u: float):
        if u < 0.875:
            w_ed = 19.8 * (1.0 - 0.18 * (u / 0.875))
            w_sp = 17.0 * (1.0 - 0.18 * (u / 0.875))
            x_r = +0.26 * w_sp
            ht = 8.4 * (1.0 - 0.40 * (u ** 1.06))
        else:
            t = (u - 0.875) / 0.125
            w_ed = 16.2 * (1.0 - 0.93 * (t ** 1.38))
            w_sp = 13.9 * (1.0 - 0.86 * (t ** 1.94))
            x_r = +0.26 * w_sp * (1.0 - 0.65 * (t ** 0.70))
            ht = 4.7 * (1.0 - 0.58 * (t ** 1.15))
        return -w_ed, +w_sp, x_r, ht, 0.0, 0.0

    blade = sg.build_curved_spine_blade(cline, katana_prof, section_kind="katana_shinogi", edge_half_t=0.90)
    us_bh = np.linspace(0.01, 0.835, 96)
    bh_pts, bh_r = [], []
    for u in us_bh:
        z_u = 344.0 + 742.0 * float(u)
        x_u = 50.0 * (float(u) ** 1.85)
        w_sp = 17.0 * (1.0 - 0.18 * (float(u) / 0.875))
        ht_u = 8.4 * (1.0 - 0.40 * (float(u) ** 1.06))
        r_end = 1.0 - 0.72 * max(0.0, (float(u) - 0.81) / 0.025)
        bh_pts.append([x_u + 0.62 * w_sp, ht_u + 1.1, z_u])
        bh_r.append(3.2 * r_end)
    bh_cut = sg.sweep_3d_sculpted_arm(np.asarray(bh_pts), np.asarray(bh_r) * 1.15, np.asarray(bh_r) * 0.95, profile="round")
    blade = sg.batch_diff(blade, [bh_cut, sg.mirror_y(bh_cut)])

    return sg.batch_union([kashira, grip, fuchi, tsuba, habaki, blade])


def build_b4_abyssal_bone_r07() -> mf.Manifold:
    """
    R07 Collector-Prop Lock for C05 Abyssal Ossuary Bone & Coral Recurve Warblade (`8.6+/10` target!):
      - KILLS FLAT 2D HEX-PLATE GUARD COMPLETELY -> TRUE 3D CONTOURED ORGANIC BONE PELVIS / SKULL GUARD
        sculpted via multi-axis 3D SDF (`Y`-domed cranial brow crest + 3D arched zygomatic eye bridges +
        flared organic horn sockets, ZERO flat planar faces, `~155k tris`!).
      - DELETES colliding central needle spikes -> 2 clean interlocking curved bone rib-knuckles wrapping
        smoothly from the dorsal spine onto the ricasso collar!
      - 8 crisp articulated interlocking vertebrae + bulbous condyle joint collar & deeply fluted bone
        talon pommel!
      - 16 THICK, BOLDLY TAPERED, FLANGED DORSAL BONE RIBS (`10.5 -> 2.4 mm`) + irregular beveled battle notches!
    """
    # STAGE 1: TRUE 3D MULTI-AXIS SCULPTED ORGANIC BONE PELVIS / SKULL GUARD ONLY (`edge_length = 1.45`, ZERO flat faces!)
    g_curves = []
    # 3D domed central cranial/sacral bridge arching boldly forward in ±Y (`Y = ±15 mm`) & rising into ricasso!
    g_curves.append((sg.sample_bezier_3d([0.0, 0.0, 256.0], [0.0, 0.0, 290.0], [4.0, 0.0, 326.0], [16.0, 0.0, 356.0], 14), np.linspace(16.5, 9.0, 14)))
    for sy in (+1.0, -1.0):
        # Sweeping 3D curved orbital brow & zygomatic arches curving in X, Y, AND Z around the sunken eye sockets!
        brow_r = sg.sample_bezier_3d([4.0, sy * 14.0, 316.0], [46.0, sy * 15.0, 328.0], [92.0, sy * 9.0, 336.0], [122.0, sy * 2.0, 376.0], 18)
        zyg_r = sg.sample_bezier_3d([8.0, sy * 12.0, 260.0], [50.0, sy * 12.0, 264.0], [88.0, sy * 7.0, 282.0], [108.0, sy * 2.0, 320.0], 16)
        brow_l = sg.sample_bezier_3d([-4.0, sy * 14.0, 314.0], [-44.0, sy * 15.0, 320.0], [-88.0, sy * 9.0, 326.0], [-116.0, sy * 2.0, 360.0], 18)
        zyg_l = sg.sample_bezier_3d([-8.0, sy * 12.0, 260.0], [-48.0, sy * 12.0, 262.0], [-84.0, sy * 7.0, 278.0], [-102.0, sy * 2.0, 312.0], 16)
        g_curves.extend([
            (brow_r, np.linspace(9.5, 5.2, 18)), (zyg_r, np.linspace(8.2, 5.0, 16)),
            (brow_l, np.linspace(9.2, 5.0, 18)), (zyg_l, np.linspace(8.0, 4.8, 16)),
        ])
    # Organic flared lower tusk & upper horn roots integrated seamlessly with smooth bone fillets!
    g_curves.extend([
        (sg.sample_bezier_3d([86.0, 0.0, 274.0], [112.0, 0.0, 262.0], [128.0, 0.0, 244.0], [122.0, 0.0, 218.0], 14), np.linspace(11.0, 4.4, 14)),
        (sg.sample_bezier_3d([-84.0, 0.0, 270.0], [-108.0, 0.0, 258.0], [-122.0, 0.0, 240.0], [-116.0, 0.0, 216.0], 14), np.linspace(10.5, 4.2, 14)),
    ])
    # Sunken anatomical orbital foramen windows punched cleanly INSIDE the 3D brow/zygomatic bone rings!
    eye_pores = [(56.0, 0.0, 294.0, 14.5, 34.0, 14.0), (-54.0, 0.0, 290.0, 14.0, 34.0, 13.0)]
    pelvis_guard = sg.build_smax_organic_skeleton(
        g_curves, blend_k=6.8, pores_xyzr=eye_pores, pore_k=2.0,
        flute_amp=0.45, flute_freq=0.35, edge_length=1.42, taubin_steps=7, max_tris=95_000,
    )

    parts: list[mf.Manifold] = [pelvis_guard]

    # Fluted Razor Horn Extensions continuing organically out from the sculpted pelvis sockets!
    for pts_h, r0, r1 in (
        (sg.sample_bezier_3d([96.0, 0.0, 336.0], [126.0, 0.0, 368.0], [142.0, 0.0, 408.0], [132.0, 0.0, 452.0], 28), 10.5, 2.0),
        (sg.sample_bezier_3d([-92.0, 0.0, 326.0], [-120.0, 0.0, 356.0], [-136.0, 0.0, 392.0], [-126.0, 0.0, 430.0], 26), 10.0, 2.0),
    ):
        parts.append(sg.sweep_3d_sculpted_arm(pts_h, np.linspace(r0, r1, len(pts_h)), np.linspace(r0 * 0.88, r1, len(pts_h)), profile="fluted_rib"))

    # 2 CLEAN INTERLOCKING RIB-KNUCKLES wrapping smoothly from the dorsal spine onto the ricasso collar (ZERO colliding needles!)
    for sy in (+1.0, -1.0):
        rk1 = sg.sample_bezier_3d([12.0, sy * 15.0, 310.0], [26.0, sy * 13.0, 342.0], [34.0, sy * 9.0, 378.0], [36.0, sy * 3.5, 412.0], 20)
        parts.append(sg.sweep_3d_sculpted_arm(rk1, np.linspace(6.2, 2.0, 20), np.linspace(5.0, 1.8, 20), profile="fluted_rib"))

    # STAGE 2: 8 ARTICULATED INTERLOCKING VERTEBRAE + BULBOUS CONDYLE JOINT & FLUTED TALON POMMEL!
    def _grip_cx(s: float) -> float:
        return 10.0 * math.sin(math.pi * s) + 4.0 * (1.0 - s)

    s_core = np.linspace(0.0, 1.0, 40)
    core_pts = np.column_stack([np.array([_grip_cx(float(s)) for s in s_core]), np.zeros(40), 54.0 + s_core * 224.0])
    parts.append(sg.sweep_3d_sculpted_arm(core_pts, 9.6, 8.8, profile="forged_octagonal"))
    for k in range(8):
        sk = (k + 0.5) / 8.0
        zk = 58.0 + sk * 218.0
        cxk = _grip_cx(sk)
        sc_v = 0.88 + 0.24 * ((2.0 * sk - 1.0) ** 2)
        v_car = sg.SwordGripCarrier(zk - 11.2, zk + 11.2, rx_mid=15.2 * sc_v, ry_mid=12.8 * sc_v, waist_pinch=-0.26, curve_x_fn=lambda s, c=cxk: np.full_like(s, c))
        vert_body = v_car.build_core_manifold(n_theta=64, n_z=18, flute_count=12, flute_depth=0.95)
        sp_pts = sg.sample_bezier_3d([cxk + 8.0 * sc_v, 0.0, zk - 5.0], [cxk + 22.0 * sc_v, 0.0, zk - 1.0], [cxk + 29.0 * sc_v, 0.0, zk + 5.0], [cxk + 20.0 * sc_v, 0.0, zk + 12.0], 14)
        spinous = sg.sweep_3d_sculpted_arm(sp_pts, np.linspace(4.8 * sc_v, 1.4, 14), np.linspace(4.6 * sc_v, 1.3, 14), profile="gothic_keel")
        tr_r = sg.sweep_3d_sculpted_arm(np.array([[cxk, 9.0 * sc_v, zk], [cxk - 3.0, 19.5 * sc_v, zk - 2.0], [cxk - 6.0, 23.5 * sc_v, zk - 6.0]]), np.array([4.4, 2.8, 1.3]) * sc_v, np.array([4.0, 2.6, 1.2]) * sc_v, profile="gothic_keel")
        parts.extend([vert_body, spinous, tr_r, sg.mirror_y(tr_r)])

    # Bulbous Condyle Joint Collar (`2` twin knuckle lobes!) + Deeply Fluted Articulated Bone Talon Pommel!
    cond_r = mf.Manifold.sphere(14.5, circular_segments=24).scale([1.15, 0.95, 1.05]).translate([4.0, +8.5, 56.0])
    cond_l = sg.mirror_y(cond_r)
    p_pts = sg.sample_bezier_3d([4.0, 0.0, 60.0], [-10.0, 0.0, 28.0], [-48.0, 0.0, 4.0], [-92.0, 0.0, 30.0], 40)
    # Varied osteological ridge swelling along the talon!
    ts_p = np.linspace(0.0, 1.0, 40)
    p_hw = (16.5 * (1.0 - 0.86 * (ts_p ** 1.15))) * (1.0 + 0.14 * np.sin(5.0 * math.pi * ts_p))
    parts.extend([cond_r, cond_l, sg.sweep_3d_sculpted_arm(p_pts, p_hw, p_hw * 0.88, profile="fluted_rib")])
    p_spur = sg.sample_bezier_3d([8.0, 0.0, 54.0], [24.0, 0.0, 40.0], [30.0, 0.0, 22.0], [18.0, 0.0, 6.0], 20)
    parts.append(sg.sweep_3d_sculpted_arm(p_spur, np.linspace(9.5, 1.8, 20), np.linspace(8.2, 1.6, 20), profile="fluted_rib"))

    # STAGE 3: RECURVED CLEAVER WARBLADE + 16 THICK FLANGED TAPERED DORSAL BONE RIBS + IRREGULAR BATTLE NOTCHES!
    z_bl0, bl_len = 294.0, 814.0

    def _cx_w(u: float):
        cx = 22.0 * math.sin(1.16 * math.pi * u) - 16.0 * (u ** 1.85)
        belly = 1.0 + 0.34 * (math.sin(math.pi * (u ** 0.85)) ** 1.3)
        w = 43.0 * (1.0 - 0.88 * (u ** 1.48)) * belly
        return cx, w

    def cleaver_prof(u: float):
        cx, w = _cx_w(u)
        ht = 10.8 * (1.0 - 0.56 * (u ** 1.08))
        fw = 0.38 if (0.08 < u < 0.84) else 0.0
        fd = 0.54 * (math.sin(math.pi * (u - 0.08) / 0.76) ** 0.38) if (0.08 < u < 0.84) else 0.0
        return cx - w * 1.15, cx + w * 0.85, cx + 0.14 * w, ht, fw, fd

    blade = sg.build_sculpted_blade(z_bl0, bl_len, cleaver_prof, section_kind="hollow_ground", n_steps=164, hollow_k=0.54)

    us_sp = np.linspace(0.05, 0.84, 96)
    sp_pts = np.asarray([[_cx_w(float(u))[0] + _cx_w(float(u))[1] * 0.78, 0.0, z_bl0 + float(u) * bl_len] for u in us_sp])
    sp_mod = 1.0 + 0.30 * (np.sin(16.0 * math.pi * np.linspace(0.0, 1.0, 96)) ** 2)
    parts.append(sg.sweep_3d_sculpted_arm(sp_pts, np.linspace(9.0, 3.2, 96) * sp_mod, np.linspace(10.2, 3.8, 96) * sp_mod, profile="fluted_rib"))

    # 16 THICK, BOLDLY TAPERED, FLANGED DORSAL BONE RIBS (`10.2 mm` collared root -> `2.2 mm` organic talon tip!)
    for idx_t, u_t in enumerate(np.linspace(0.16, 0.80, 16)):
        sc = 1.35 * ((1.0 - idx_t / 19.0) ** 0.88)
        cx_t, w_t = _cx_w(float(u_t))
        z_t = z_bl0 + float(u_t) * bl_len
        x_sp = cx_t + w_t * 0.74
        # Wide sculpted bone socket collar wrapping cleanly around the spine root!
        collar = sg.revolve_profile_rz([(0.0, -7.2 * sc), (8.2 * sc, -4.5 * sc), (9.4 * sc, 0.0), (8.2 * sc, 4.5 * sc), (0.0, 7.2 * sc)], segs=12).scale([1.15, 1.05, 1.0]).translate([x_sp, 0.0, z_t])
        parts.append(collar)
        t_pts = sg.sample_bezier_3d(
            [x_sp - 4.0, 0.0, z_t - 7.0 * sc],
            [x_sp + 15.0 * sc, 0.0, z_t + 6.0 * sc],
            [x_sp + 32.0 * sc, 0.0, z_t + 18.0 * sc],
            [x_sp + 42.0 * sc, 0.0, z_t + 36.0 * sc],
            22,
        )
        parts.append(sg.sweep_3d_sculpted_arm(t_pts, np.linspace(8.8 * sc, 1.85, 22), np.linspace(7.2 * sc, 1.65, 22), profile="fluted_rib"))

    # IRREGULAR BEVELED BATTLE-WORN CHIPS (asymmetric angled V-notches instead of neat uniform circles!) + Twin Framed Windows!
    edge_cuts, win_cuts, win_frames = [], [], []
    for u_s, dz_dn, dz_up, depth_x in ((0.105, 14.0, 7.0, 15.0), (0.162, 6.5, 12.0, 11.5), (0.235, 10.0, 5.5, 8.5)):
        cxs, ws = _cx_w(u_s)
        zs = z_bl0 + u_s * bl_len
        x_ed = cxs - ws * 1.15
        edge_cuts.append(sg.make_beveled_xz_cutter([(x_ed - 9.0, zs - dz_dn), (x_ed + depth_x, zs - 1.5), (x_ed + depth_x * 0.55, zs + 2.5), (x_ed - 9.0, zs + dz_up)], half_depth_y=16.0, bevel_out=1.5, bevel_y=1.6))
    for u_f, dz_f, hw_f in ((0.21, 34.0, 6.8), (0.34, 25.0, 5.2)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.04 * wf
        ts_o = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
        poly_f = [(xc + hw_f * math.sin(a) * (1.0 - 0.25 * math.cos(a)), zf + dz_f * math.cos(a)) for a in ts_o]
        win_cuts.append(sg.make_beveled_xz_cutter(poly_f, half_depth_y=16.0, bevel_out=1.6, bevel_y=1.8))
        win_frames.append(sg.sweep_3d_sculpted_arm(np.array([[px, 0.0, pz] for px, pz in poly_f]), 2.6, 10.0, profile="fluted_rib", closed_loop=True))

    blade = sg.batch_union([sg.batch_diff(blade, [*edge_cuts, *win_cuts]), *win_frames])
    return sg.batch_union([*parts, blade])


ROUND_BUILDERS: Dict[str, Dict[str, callable]] = {
    "R01": {
        "B1_CathedralGreatsword": build_b1_cathedral_r01,
        "B2_ClockworkRapier": build_b2_clockwork_rapier_r01,
        "B3_KumikoKatana": build_b3_kumiko_katana_r01,
        "B4_AbyssalBoneWarblade": build_b4_abyssal_bone_r01,
    },
    "R02": {
        "B1_CathedralGreatsword": build_b1_cathedral_r02,
        "B2_ClockworkRapier": build_b2_clockwork_rapier_r02,
        "B3_KumikoKatana": build_b3_kumiko_katana_r02,
        "B4_AbyssalBoneWarblade": build_b4_abyssal_bone_r02,
    },
    "R03": {
        "B1_CathedralGreatsword": build_b1_cathedral_r03,
        "B2_ClockworkRapier": build_b2_clockwork_rapier_r03,
        "B3_KumikoKatana": build_b3_kumiko_katana_r03,
        "B4_AbyssalBoneWarblade": build_b4_abyssal_bone_r03,
    },
    "R04": {
        "B1_CathedralGreatsword": build_b1_cathedral_r04,
        "B2_ClockworkRapier": build_b2_clockwork_rapier_r04,
        "B3_KumikoKatana": build_b3_kumiko_katana_r04,
        "B4_AbyssalBoneWarblade": build_b4_abyssal_bone_r04,
    },
    "R05": {
        "B1_CathedralGreatsword": build_b1_cathedral_r05,
        "B2_ClockworkRapier": build_b2_clockwork_rapier_r05,
        "B3_KumikoKatana": build_b3_kumiko_katana_r05,
        "B4_AbyssalBoneWarblade": build_b4_abyssal_bone_r05,
    },
    "R06": {
        "B1_CathedralGreatsword": build_b1_cathedral_r06,
        "B2_ClockworkRapier": build_b2_clockwork_rapier_r06,
        "B3_KumikoKatana": build_b3_kumiko_katana_r06,
        "B4_AbyssalBoneWarblade": build_b4_abyssal_bone_r06,
    },
    "R07": {
        "B1_CathedralGreatsword": build_b1_cathedral_r07,
        "B2_ClockworkRapier": build_b2_clockwork_rapier_r07,
        "B3_KumikoKatana": build_b3_kumiko_katana_r07,
        "B4_AbyssalBoneWarblade": build_b4_abyssal_bone_r07,
    },
}
