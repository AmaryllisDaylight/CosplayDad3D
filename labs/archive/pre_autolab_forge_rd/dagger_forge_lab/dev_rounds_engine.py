#!/usr/bin/env python3
"""
7-Round Programmatic Cosplay Dagger Development Engine (`dev_rounds_engine.py`)
===============================================================================
Iteratively pushes zero-Tripo programmatic dagger sculpting across 7 visually-audited
rounds (`R01 -> R07`), benchmarking 4 wildly contrasting concept archetypes simultaneously:
  - B1 vs C01: Gothic Cathedral Reliquary Dagger (architectural / pierced / buttresses)
  - B2 vs C03: Norse Runic Knotwork Seax (asymmetric single-edge / Darboux weave / runes)
  - B3 vs C05: Clockwork Astrolabe Stiletto (horology / involute gears / skeletonized / armillary)
  - B4 vs C07: Abyssal Ossuary Bone & Coral (volumetric SDF level_set + Taubin organic fusion)

Every round builds cleanly on the ruthless visual critique of the previous round, promoting
each breakthrough directly into reusable weapon CAD modules for the final 10-Dagger Forge!
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import gothic_cathedral as gc
from cosplaydad.cad.libs import norse_knotwork as nk
from cosplaydad.cad.libs import organic_morphogenesis as om
from cosplaydad.cad.libs import steampunk_clockwork as sp
import dagger_geometry as dg


# ==============================================================================
# ROUND 01 (BASELINE FOUNDATION): Clean Multi-Zone Weapon Lofts & Basic Silhouettes
# ==============================================================================
def build_b1_cathedral_r01() -> mf.Manifold:
    """R01 Baseline for C01 Gothic Cathedral Reliquary Dagger."""
    # Pommel Z=0..34, Grip Z=34..148, Guard Z=148..174, Blade Z=174..390
    pom = dg.revolve_profile_rz(
        [(0.0, 0.0), (4.5, 4.0), (14.0, 14.0), (12.0, 22.0), (15.0, 29.0), (11.0, 35.0), (0.0, 35.0)],
        segs=8, scale_x=1.05, scale_y=0.85,
    )
    grip_c = dg.DaggerGripCarrier(33.0, 150.0, rx_mid=14.5, ry_mid=11.0, waist_pinch=0.10)
    grip = grip_c.build_core_manifold(n_theta=64, n_z=40, flute_count=8, flute_depth=0.9)

    # Simple R01 crossguard bar + central block
    pts_r = dg.sample_bezier_3d([0.0, 0.0, 160.0], [22.0, 0.0, 158.0], [45.0, 0.0, 164.0], [64.0, 0.0, 176.0], n=28)
    arm_r = dg.sweep_3d_sculpted_arm(
        pts_r, half_w=np.linspace(8.0, 3.5, 28), half_h=np.linspace(7.5, 4.0, 28),
        profile="forged_octagonal", taper_tip=True,
    )
    guard_hub = mf.Manifold.cylinder(24.0, 16.0, 16.0, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([0.0, 12.0, 161.0])
    guard = dg.batch_union([arm_r, dg.mirror_x(arm_r), guard_hub])

    def blade_prof(u: float):
        w = 21.5 * (1.0 - 0.88 * (u ** 1.35))
        ht = 6.2 * (1.0 - 0.62 * (u ** 1.1))
        fw = 0.28 if (0.10 < u < 0.72) else 0.0
        fd = 0.30 * math.sin(math.pi * (u - 0.10) / 0.62) if (0.10 < u < 0.72) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(168.0, 222.0, blade_prof, section_kind="diamond", n_steps=80)
    return dg.batch_union([pom, grip, guard, blade])


def build_b2_norse_seax_r01() -> mf.Manifold:
    """R01 Baseline for C03 Norse Runic Knotwork Seax."""
    # Trilobate Viking pommel (basic R01)
    pom_base = dg.revolve_profile_rz(
        [(0.0, 18.0), (19.0, 18.0), (21.0, 24.0), (15.0, 32.0), (0.0, 32.0)],
        segs=48, scale_x=1.20, scale_y=0.72,
    )
    lobe_c = mf.Manifold.sphere(13.0, circular_segments=24).scale([0.95, 0.68, 1.35]).translate([0.0, 0.0, 14.0])
    lobe_s = mf.Manifold.sphere(9.5, circular_segments=20).scale([0.90, 0.65, 1.15]).translate([14.0, 0.0, 16.5])
    pom = dg.batch_union([pom_base, lobe_c, lobe_s, dg.mirror_x(lobe_s)])

    grip_c = dg.DaggerGripCarrier(30.0, 148.0, rx_mid=15.8, ry_mid=11.4, waist_pinch=0.08)
    grip = grip_c.build_core_manifold(n_theta=64, n_z=40)

    # Arched Viking horn-sweep guard
    pts_g = dg.sample_bezier_3d([0.0, 0.0, 156.0], [18.0, 0.0, 155.0], [36.0, 0.0, 160.0], [48.0, 0.0, 168.0], n=24)
    g_r = dg.sweep_3d_sculpted_arm(pts_g, np.linspace(10.0, 5.0, 24), np.linspace(11.0, 6.5, 24), profile="forged_octagonal")
    guard = dg.batch_union([g_r, dg.mirror_x(g_r)])

    # Broken-back single-edge Seax blade (cutting edge on -X, straight spine breaking at u=0.62 on +X)
    def seax_prof(u: float):
        # Cutting edge gently curves up near tip
        x_cut = -17.5 + 3.0 * (u ** 1.8) + (14.5 * ((u - 0.62) / 0.38) ** 1.4 if u > 0.62 else 0.0)
        # Dorsal spine slightly rises then breaks straight down to tip!
        if u <= 0.62:
            x_sp = 15.5 + 3.5 * (u / 0.62)
        else:
            t = (u - 0.62) / 0.38
            x_sp = 19.0 * (1.0 - t) + (x_cut + 1.8) * t
        x_ridge = x_sp - 0.30 * (x_sp - x_cut)
        ht = 5.6 * (1.0 - 0.50 * (u ** 1.3))
        return x_cut, x_sp, x_ridge, ht, 0.0, 0.0

    blade = dg.build_sculpted_blade(160.0, 224.0, seax_prof, section_kind="single_edge_seax", n_steps=84)
    return dg.batch_union([pom, grip, guard, blade])


def build_b3_clockwork_stiletto_r01() -> mf.Manifold:
    """R01 Baseline for C05 Clockwork Astrolabe Tourbillon Stiletto."""
    # Simple ring pommel
    pom_ring = mf.Manifold.cylinder(6.0, 17.0, 17.0, circular_segments=48) - mf.Manifold.cylinder(8.0, 12.0, 12.0, circular_segments=48).translate([0.0, 0.0, -1.0])
    pom = pom_ring.rotate([90.0, 0.0, 0.0]).translate([0.0, 3.0, 19.0])
    pom_neck = dg.revolve_profile_rz([(0.0, 32.0), (11.0, 32.0), (12.5, 42.0), (0.0, 42.0)], segs=48)

    grip_c = dg.DaggerGripCarrier(40.0, 154.0, rx_mid=13.2, ry_mid=12.4, waist_pinch=0.06)
    grip = grip_c.build_core_manifold(n_theta=64, n_z=40, rib_count=10, rib_depth=0.55)

    # Circular astrolabe guard ring + basic cross bar
    g_ring = (mf.Manifold.cylinder(9.0, 34.0, 34.0, circular_segments=64) - mf.Manifold.cylinder(12.0, 27.0, 27.0, circular_segments=64).translate([0.0, 0.0, -1.5]))
    g_ring = g_ring.rotate([90.0, 0.0, 0.0]).translate([0.0, 4.5, 166.0])
    g_hub = mf.Manifold.cylinder(14.0, 14.0, 14.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 7.0, 166.0])
    g_bar = mf.Manifold.cube([74.0, 10.0, 8.0], center=True).translate([0.0, 0.0, 166.0])
    guard = dg.batch_union([g_ring, g_hub, g_bar])

    # Slender needle stiletto blade
    def stiletto_prof(u: float):
        w = 13.5 * (1.0 - 0.90 * (u ** 0.85))
        ht = 6.2 * (1.0 - 0.65 * (u ** 0.9))
        fw = 0.34 if (0.08 < u < 0.78) else 0.0
        fd = 0.28 if (0.08 < u < 0.78) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(168.0, 236.0, stiletto_prof, section_kind="diamond", n_steps=84)
    return dg.batch_union([pom, pom_neck, grip, guard, blade])


def build_b4_abyssal_bone_r01() -> mf.Manifold:
    """R01 Baseline for C07 Abyssal Ossuary Bone & Coral Ritual Dagger."""
    # Basic R01: simple organic-curved blade + segmented bone grip + basic swept bone horns
    pom = mf.Manifold.sphere(15.0, circular_segments=28).scale([1.15, 0.85, 1.35]).translate([0.0, 0.0, 18.0])
    grip_c = dg.DaggerGripCarrier(
        28.0, 148.0, rx_mid=14.0, ry_mid=11.5, waist_pinch=0.14,
        curve_x_fn=lambda s: 5.5 * np.sin(math.pi * s),
    )
    grip = grip_c.build_core_manifold(n_theta=64, n_z=48, rib_count=7, rib_depth=1.4)

    pts_l = dg.sample_bezier_3d([0.0, 0.0, 154.0], [-22.0, 0.0, 162.0], [-42.0, 0.0, 180.0], [-36.0, 0.0, 206.0], n=28)
    pts_r = dg.sample_bezier_3d([0.0, 0.0, 154.0], [20.0, 0.0, 150.0], [44.0, 0.0, 164.0], [48.0, 0.0, 188.0], n=28)
    g_l = dg.sweep_3d_sculpted_arm(pts_l, np.linspace(9.5, 2.8, 28), np.linspace(8.5, 2.5, 28), profile="round", taper_tip=True)
    g_r = dg.sweep_3d_sculpted_arm(pts_r, np.linspace(9.5, 2.8, 28), np.linspace(8.5, 2.5, 28), profile="round", taper_tip=True)
    guard = dg.batch_union([g_l, g_r])

    def sinuous_prof(u: float):
        cx = 11.0 * math.sin(1.85 * math.pi * u) * (1.0 - 0.55 * u)
        w = 19.5 * (1.0 - 0.88 * (u ** 1.25)) * (1.0 + 0.14 * math.sin(math.pi * u))
        ht = 5.8 * (1.0 - 0.58 * (u ** 1.1))
        return cx - w, cx + w, cx, ht, 0.0, 0.0

    blade = dg.build_sculpted_blade(154.0, 232.0, sinuous_prof, section_kind="hollow_ground", n_steps=96)
    return dg.batch_union([pom, grip, guard, blade])


# ==============================================================================
# ROUND 02: FORGED CROSSGUARD ARCHITECTURE, SWEPT 3D QUILLONS & HERO POMMELS
# (Directly answers every single R01 visual critic defect across B1..B4!)
# ==============================================================================
def build_b1_cathedral_r02() -> mf.Manifold:
    """
    R02 Upgrade for C01 Cathedral Reliquary:
      - Towering openwork Gothic Spire & Reliquary Lantern Pommel (52mm tall, crocketed ribs!)
      - Waisted octagonal fluted column grip + mid-grip annulet collar + stepped cathedral ferrules
      - Wide architectural Gothic Bridge Crossguard: stepped upper/lower cornice rails, pierced
        miniature lancet-arch colonnades on BOTH wings, stepped buttress end-caps w/ fleur finials,
        and a deep octagonal reliquary hub housing an 8-petal cusped cathedral rose medallion!
      - Stepped ricasso bolster seating the faceted hollow-ground diamond blade!
    """
    # 1. Towering Openwork Cathedral Spire Pommel (Z = 0..52)
    pom = dg.build_cathedral_spire_pommel(z_top=52.0, base_rx=16.5, base_ry=12.8, openwork=True)

    # 2. Fluted Gothic Column Grip + Stepped Architectural Ferrules + Mid-Annulet (Z = 50..164)
    grip_c = dg.DaggerGripCarrier(50.0, 164.0, rx_mid=14.4, ry_mid=10.8, waist_pinch=0.14)
    grip = grip_c.build_core_manifold(n_theta=80, n_z=56, flute_count=12, flute_depth=1.35)
    f_bot = dg.build_oval_ferrule_collar(55.0, 11.0, 14.8, 11.4, style="cathedral_stepped")
    f_mid = dg.build_oval_ferrule_collar(107.0, 7.5, 14.8, 11.2, style="beaded_molding")
    f_top = dg.build_oval_ferrule_collar(159.0, 11.5, 15.6, 12.2, style="cathedral_stepped")

    # 3. Architectural Gothic Bridge Crossguard w/ Pierced Lancet Colonnades & Rose Hub (Z = 160..192)
    z_gc = 175.0
    # Upper & lower architectural cornice beams sweeping gracefully outward to X = ±66 mm
    u_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc + 9.5], [22.0, 0.0, z_gc + 9.0], [46.0, 0.0, z_gc + 10.5], [64.0, 0.0, z_gc + 13.0], n=32)
    l_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc - 9.5], [22.0, 0.0, z_gc - 8.5], [46.0, 0.0, z_gc - 6.5], [64.0, 0.0, z_gc - 2.0], n=32)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(3.8, 2.8, 32), np.linspace(8.2, 5.2, 32), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(3.8, 2.8, 32), np.linspace(8.2, 5.2, 32), profile="gothic_keel")

    # Pierced recessed web plate between upper & lower cornice beams, carved with 3 pointed Gothic lancets per side!
    wing_poly = [
        (14.0, z_gc - 9.0), (62.0, z_gc - 2.0), (62.0, z_gc + 12.5), (14.0, z_gc + 9.0),
    ]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 8.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 4.1, 0.0])
    lancet_cuts = []
    for xc, hw, zb, zt in ((26.0, 4.0, z_gc - 5.2, z_gc + 6.2), (39.5, 4.0, z_gc - 3.8, z_gc + 7.2), (52.0, 3.6, z_gc - 1.8, z_gc + 8.5)):
        # Steep pointed lancet cutout contour
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.52 * (zt - zb)),
            (xc + hw * 0.55, zb + 0.82 * (zt - zb)),
            (xc, zt),
            (xc - hw * 0.55, zb + 0.82 * (zt - zb)),
            (xc - hw, zb + 0.52 * (zt - zb)),
        ]
        lancet_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=8.0, bevel_out=0.85, bevel_y=1.6))
    wing_web = dg.batch_diff(wing_web, lancet_cuts)

    # Stepped gothic terminal buttress cap + pointed fleur finial at X = 64..76
    end_cap = mf.Manifold.cube([6.5, 13.5, 19.5], center=True).translate([64.5, 0.0, z_gc + 5.5])
    fleur_tip = dg.revolve_profile_rz(
        [(0.0, 0.0), (6.5, 2.0), (4.2, 5.5), (7.0, 8.5), (2.2, 13.0), (0.0, 15.5)], segs=8, scale_x=0.85, scale_y=1.15
    ).rotate([0.0, 90.0, 0.0]).translate([66.0, 0.0, z_gc + 5.5])
    wing_r = dg.batch_union([u_beam, l_beam, wing_web, end_cap, fleur_tip])

    # Central octagonal reliquary bezel housing an 8-petal cusped Gothic Rose Window on BOTH faces!
    hub_shell = dg.revolve_profile_rz(
        [(0.0, -10.5), (16.5, -10.5), (19.5, -7.8), (19.5, 7.8), (16.5, 10.5), (0.0, 10.5)],
        segs=8,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=15.0, z_t1=4.8, z_t2=3.5, z_t3=2.6)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=7.4, mirror_both_sides=True)
    # Recessed dark backing behind rose on both faces so rose pops!
    hub_core = dg.batch_union([hub_shell, rose_bilat])

    # Stepped Gothic ricasso chappe/langet shielding the blade root (Z = 186..206)
    langet = dg.revolve_profile_rz(
        [(0.0, 185.0), (19.5, 185.0), (16.0, 194.0), (9.5, 204.0), (0.0, 208.0)],
        segs=8, scale_x=1.22, scale_y=0.58,
    )
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, langet])

    # 4. Broad Hollow-Ground Diamond Cathedral Blade w/ Stepped Ricasso & Fuller (Z = 188..408)
    def blade_prof(u: float):
        if u < 0.08:
            w = 18.5 + 4.5 * (u / 0.08)
        else:
            t = (u - 0.08) / 0.92
            w = 23.0 * (1.0 - 0.90 * (t ** 1.32))
        ht = 6.6 * (1.0 - 0.64 * (u ** 1.08))
        fw = 0.28 if (0.12 < u < 0.76) else 0.0
        fd = 0.34 * math.sin(math.pi * (u - 0.12) / 0.64) if (0.12 < u < 0.76) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(188.0, 220.0, blade_prof, section_kind="hollow_ground", n_steps=92)
    return dg.batch_union([pom, grip, f_bot, f_mid, f_top, guard, blade])


def build_b2_norse_seax_r02() -> mf.Manifold:
    """
    R02 Upgrade for C03 Norse Runic Seax:
      - Authentic Flared 5-Lobe Viking Boat-Cap Pommel w/ radial vertical forged ribs!
      - Barrelled ergonomic oval grip + heavy flared bronze bolster ferrules
      - Tapered curved Viking Boat/Saddle Guard w/ raised triangular/shield Triquetra boss hub!
      - Broken-back Norse Seax blade w/ stepped ricasso choil & recessed dorsal spine fuller!
    """
    pom = dg.build_trilobe_viking_pommel(z_top=40.0, width_x=54.0, thick_y=24.0)

    grip_c = dg.DaggerGripCarrier(38.0, 152.0, rx_mid=16.2, ry_mid=11.6, waist_pinch=0.14)
    grip = grip_c.build_core_manifold(n_theta=80, n_z=48)
    f_bot = dg.build_oval_ferrule_collar(44.0, 11.5, 16.2, 11.8, style="beaded_molding")
    f_top = dg.build_oval_ferrule_collar(146.5, 12.0, 17.0, 12.6, style="beaded_molding")

    # Sculpted curved Norse bronze boat-guard (thickest at center, tapering cleanly in X & Y to swept blunt ends!)
    z_gc = 158.0
    pts_g = dg.sample_bezier_3d([0.0, 0.0, z_gc], [18.0, 0.0, z_gc + 1.0], [38.0, 0.0, z_gc + 5.0], [50.0, 0.0, z_gc + 11.0], n=32)
    ts = np.linspace(0.0, 1.0, 32)
    hw_g = 10.5 * (1.0 - 0.56 * (ts ** 1.15))
    hh_g = 13.5 * (1.0 - 0.45 * (ts ** 1.10))
    g_arm = dg.sweep_3d_sculpted_arm(pts_g, hw_g, hh_g, profile="forged_octagonal", taper_tip=False)
    # Rounded forged terminal cap on each end
    g_cap = mf.Manifold.sphere(6.2, circular_segments=20).scale([0.85, 1.12, 0.85]).translate([50.0, 0.0, z_gc + 11.0])
    # Central raised Viking shield/triangular boss housing + real 3D over-under Triquetra emblem!
    hub_shield = dg.revolve_profile_rz(
        [(0.0, -14.5), (15.5, -14.5), (18.5, -11.5), (18.5, 11.5), (15.5, 14.5), (0.0, 14.5)],
        segs=32, scale_x=1.12, scale_y=0.92,
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc + 1.5])
    triq_flat = nk.make_over_under_triquetra_flat(
        cx=0.0, cy=0.0, radius=11.5, z_mid=2.2, z_amp=0.95, half_w=1.45, half_thick=1.15, include_ring=True
    )
    triq_bilat = dg.orient_xy_relief_to_xz_bilateral(triq_flat, 0.0, z_gc + 1.5, y_offset=12.6, mirror_both_sides=True)
    guard = dg.batch_union([g_arm, g_cap, dg.mirror_x(g_arm), dg.mirror_x(g_cap), hub_shield, triq_bilat])

    # Broken-back Norse Seax blade with stepped ricasso choil + recessed spine fuller channel!
    def seax_prof(u: float):
        # Stepped ricasso choil at u < 0.07 (narrower heel before edge drops down!)
        if u < 0.07:
            x_cut = -13.5 - 4.8 * (u / 0.07) ** 3.0
        elif u <= 0.62:
            t = (u - 0.07) / 0.55
            x_cut = -18.3 + 2.2 * (t ** 1.6)
        else:
            t = (u - 0.62) / 0.38
            x_cut = -16.1 + 17.5 * (t ** 1.38)
        if u <= 0.62:
            x_sp = 15.2 + 4.0 * (u / 0.62)
        else:
            t = (u - 0.62) / 0.38
            x_sp = 19.2 * (1.0 - t) + (x_cut + 2.0) * t
        x_ridge = x_sp - 0.32 * (x_sp - x_cut)
        ht = 6.0 * (1.0 - 0.52 * (u ** 1.25))
        fw = 0.24 if (0.10 < u < 0.62) else 0.0
        fd = 0.28 * math.sin(math.pi * (u - 0.10) / 0.52) if (0.10 < u < 0.62) else 0.0
        return x_cut, x_sp, x_ridge, ht, fw, fd

    blade = dg.build_sculpted_blade(164.0, 226.0, seax_prof, section_kind="single_edge_seax", n_steps=96)
    return dg.batch_union([pom, grip, f_bot, f_top, guard, blade])


def build_b3_clockwork_stiletto_r02() -> mf.Manifold:
    """
    R02 Upgrade for C05 Clockwork Astrolabe Stiletto:
      - True 3D Openwork Armillary Sphere / Gyroscope Pommel (3 intersecting meridian rings + orb + drop finial!)
      - Stepped mechanical turret collar & flared riveted brass grip ferrules
      - Wide Multi-Tiered Astrolabe Crossguard (~108mm span!): stepped beveled outer bezel ring,
        internal involute planetary gear ring + interlocking spur gear, AND 4 cardinal turned
        winding-crown crosshair quillons!
      - Stepped geared ricasso collar transitioning into slender hollow-ground needle stiletto!
    """
    pom = dg.build_armillary_sphere_pommel(z_center=25.0, outer_r=18.5, z_neck_top=52.0)

    grip_c = dg.DaggerGripCarrier(50.0, 160.0, rx_mid=13.4, ry_mid=12.4, waist_pinch=0.08)
    grip = grip_c.build_core_manifold(n_theta=80, n_z=56, rib_count=10, rib_depth=0.75)
    f_bot = dg.build_oval_ferrule_collar(55.5, 10.5, 14.2, 13.4, style="cnc_chamfer")
    f_top = dg.build_oval_ferrule_collar(154.5, 11.5, 14.8, 13.8, style="cnc_chamfer")

    # Multi-tiered beveled Astrolabe Crossguard centered at Z = 178
    z_gc = 178.0
    # Outer beveled ring (R = 26..33 mm)
    ths = np.linspace(0.0, 2.0 * math.pi, 80, endpoint=False)
    pts_outer = np.column_stack([30.5 * np.cos(ths), np.zeros(80), z_gc + 30.5 * np.sin(ths)])
    outer_bezel = dg.sweep_3d_sculpted_arm(pts_outer, 4.2, 5.2, profile="forged_octagonal", closed_loop=True)
    # Inner concentric stepped bezel ring (R = 20.5 mm)
    pts_inner = np.column_stack([20.0 * np.cos(ths), np.zeros(80), z_gc + 20.0 * np.sin(ths)])
    inner_bezel = dg.sweep_3d_sculpted_arm(pts_inner, 2.2, 3.6, profile="cnc_hex", closed_loop=True)

    # Real Involute Planetary Spur Gear seated inside the astrolabe ring + 2 satellite micro-gears!
    main_gear = dg.build_involute_gear_xz(0.0, z_gc, module=1.65, n_teeth=18, half_thick_y=4.0, n_spokes=6, rim_width=2.6, hub_r=5.2)
    sat_g_r = dg.build_involute_gear_xz(22.5, z_gc, module=1.15, n_teeth=12, half_thick_y=3.0, n_spokes=4, rim_width=1.8, hub_r=2.8)
    sat_g_l = dg.mirror_x(sat_g_r)

    # 4 Cardinal protruding turned winding-crown crosshair quillons (making full span ~110mm!)
    q_side = dg.revolve_profile_rz(
        [
            (0.0, 24.0), (5.5, 24.0), (6.2, 29.0), (4.6, 33.0), (5.2, 37.0),
            (7.4, 42.0), (7.8, 46.0), (5.5, 49.5), (3.6, 52.5), (0.0, 55.0),
        ],
        segs=24,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_gc])
    # Top & bottom axial bridge struts tying grip -> astrolabe -> ricasso solidly
    ax_bar = mf.Manifold.cylinder(68.0, 6.2, 6.2, circular_segments=24).translate([0.0, 0.0, z_gc - 34.0])
    # Stepped geared ricasso collar above the astrolabe ring (`Z = 205..222`)
    ricasso_col = dg.revolve_profile_rz(
        [
            (0.0, 204.0), (12.5, 204.0), (14.8, 208.0), (14.8, 212.0),
            (11.0, 215.0), (12.8, 218.5), (9.5, 223.0), (0.0, 223.0),
        ],
        segs=8, scale_x=1.22, scale_y=0.78,
    )
    guard = dg.batch_union([outer_bezel, inner_bezel, main_gear, sat_g_r, sat_g_l, q_side, dg.mirror_x(q_side), ax_bar, ricasso_col])

    # Slender needle stiletto blade rising from stepped ricasso (`Z = 216..420`)
    def stiletto_prof(u: float):
        if u < 0.06:
            w = 13.5 * (1.0 - 0.10 * (u / 0.06))
        else:
            t = (u - 0.06) / 0.94
            w = 12.2 * (1.0 - 0.90 * (t ** 0.84))
        ht = 6.2 * (1.0 - 0.66 * (u ** 0.90))
        fw = 0.34 if (0.08 < u < 0.78) else 0.0
        fd = 0.32 if (0.08 < u < 0.78) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(216.0, 204.0, stiletto_prof, section_kind="hollow_ground", n_steps=92)
    return dg.batch_union([pom, grip, f_bot, f_top, guard, blade])


def build_b4_abyssal_bone_r02() -> mf.Manifold:
    """
    R02 Upgrade for C07 Abyssal Bone & Coral:
      - Flared backward-swept 3-prong bone-root spur pommel curving opposite blade tip!
      - Articulated skeletal vertebral grip with angled spinous knuckle ridges & finger scallops!
      - Asymmetric multi-branching calcified bone-coral crossguard: central thoracic ribcage hub
        + sweeping antlered dorsal bone limb + hooked knuckle-guard branch + secondary rib struts
        bridging guard-to-grip and lower ricasso!
      - Swept claw/scimitar hollow-ground blade with organic dorsal bone spurs creeping up spine!
    """
    # 1. Backward-swept 3-prong root-tendril bone spur pommel (`Z = 0..42`)
    p_main = dg.sample_bezier_3d([4.0, 0.0, 42.0], [2.0, 0.0, 26.0], [-14.0, 0.0, 15.0], [-28.0, 0.0, 6.0], n=28)
    p_sub1 = dg.sample_bezier_3d([-4.0, 0.0, 24.0], [-10.0, 4.0, 14.0], [-12.0, 5.0, 6.0], [-14.0, 3.0, 0.0], n=22)
    p_sub2 = dg.sample_bezier_3d([2.0, 0.0, 32.0], [10.0, -2.0, 22.0], [16.0, -3.0, 14.0], [20.0, 0.0, 8.0], n=22)
    pom = dg.batch_union([
        dg.sweep_3d_sculpted_arm(p_main, np.linspace(11.5, 2.2, 28), np.linspace(9.5, 2.0, 28), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_sub1, np.linspace(6.5, 1.8, 22), np.linspace(5.5, 1.6, 22), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_sub2, np.linspace(6.0, 1.8, 22), np.linspace(5.0, 1.6, 22), profile="blade_fin", taper_tip=True),
    ])

    # 2. Curved Vertebral Skeletal Grip (`Z = 36..154`) with finger scallops & sculpted bone knuckles
    grip_c = dg.DaggerGripCarrier(
        36.0, 154.0, rx_mid=13.5, ry_mid=10.6, waist_pinch=0.12,
        curve_x_fn=lambda s: 6.5 * np.sin(math.pi * s) + 3.0 * (1.0 - s),
    )
    grip = grip_c.build_core_manifold(n_theta=72, n_z=64, flute_count=6, flute_depth=1.1, rib_count=5, rib_depth=1.6)
    # Add sculpted vertebral spinous bone ridges protruding on the inner/outer spine curves
    knuckles = []
    for k in range(5):
        s = 0.16 + k * 0.17
        zk = 36.0 + s * 118.0
        cxk = 6.5 * math.sin(math.pi * s) + 3.0 * (1.0 - s)
        # Angled dorsal bone fin
        k_pts = dg.sample_bezier_3d(
            [cxk + 8.0, 0.0, zk - 4.0], [cxk + 14.5, 0.0, zk - 1.0],
            [cxk + 16.5, 0.0, zk + 3.0], [cxk + 12.0, 0.0, zk + 8.0], n=16,
        )
        knuckles.append(dg.sweep_3d_sculpted_arm(k_pts, np.linspace(3.5, 1.4, 16), np.linspace(4.5, 1.8, 16), profile="blade_fin", taper_tip=True))

    # 3. Asymmetric Multi-Branching Calcified Bone-Coral Crossguard (`Z = 148..218`)
    # Primary sweeping upper antler-coral limb on the dorsal spine side (+X)
    c_up_main = dg.sample_bezier_3d([2.0, 0.0, 156.0], [20.0, 0.0, 160.0], [42.0, 0.0, 178.0], [50.0, 0.0, 212.0], n=32)
    c_up_fork = dg.sample_bezier_3d([28.0, 0.0, 168.0], [42.0, 2.0, 174.0], [56.0, 1.0, 184.0], [64.0, 0.0, 198.0], n=24)
    c_up_brace = dg.sample_bezier_3d([10.0, 0.0, 140.0], [22.0, 0.0, 148.0], [32.0, 0.0, 158.0], [36.0, 0.0, 172.0], n=20)
    # Asymmetric lower knuckle-guard curving bone talon on cutting side (-X)
    c_dn_main = dg.sample_bezier_3d([-2.0, 0.0, 156.0], [-22.0, 0.0, 150.0], [-42.0, 0.0, 152.0], [-52.0, 0.0, 170.0], n=32)
    c_dn_hook = dg.sample_bezier_3d([-24.0, 0.0, 152.0], [-36.0, 0.0, 142.0], [-42.0, 0.0, 132.0], [-38.0, 0.0, 122.0], n=24)
    # Clasping ricasso bone-rib talons wrapping both faces of the blade root!
    c_clasp_r = dg.sample_bezier_3d([4.0, 7.5, 156.0], [10.0, 8.5, 176.0], [16.0, 6.5, 196.0], [19.0, 3.0, 214.0], n=24)
    c_clasp_l = dg.sample_bezier_3d([-4.0, 7.5, 156.0], [-10.0, 8.0, 172.0], [-12.0, 5.5, 186.0], [-10.0, 2.5, 198.0], n=24)

    guard_parts = [
        dg.sweep_3d_sculpted_arm(c_up_main, np.linspace(10.5, 2.4, 32), np.linspace(11.0, 2.5, 32), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_up_fork, np.linspace(6.2, 1.8, 24), np.linspace(6.0, 1.8, 24), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_up_brace, np.linspace(5.2, 2.4, 20), np.linspace(5.0, 2.4, 20), profile="forged_octagonal"),
        dg.sweep_3d_sculpted_arm(c_dn_main, np.linspace(10.0, 2.4, 32), np.linspace(10.5, 2.4, 32), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_dn_hook, np.linspace(6.0, 1.8, 24), np.linspace(5.8, 1.8, 24), profile="blade_fin", taper_tip=True),
    ]
    clasp_pos = dg.batch_union([
        dg.sweep_3d_sculpted_arm(c_clasp_r, np.linspace(4.5, 1.4, 24), np.linspace(3.8, 1.2, 24), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_clasp_l, np.linspace(4.0, 1.3, 24), np.linspace(3.5, 1.2, 24), profile="blade_fin", taper_tip=True),
    ])
    guard = dg.batch_union(guard_parts + [clasp_pos, dg.mirror_y(clasp_pos)])

    # 4. Aggressive Swept Claw/Scimitar Blade (`Z = 156..392`)
    def abyssal_prof(u: float):
        # Sweeping claw curve arching gently toward -X cutting belly, then hooking forward near tip
        cx = 14.0 * math.sin(1.25 * math.pi * u) - 18.0 * (u ** 2.1)
        w = 21.0 * (1.0 - 0.89 * (u ** 1.28)) * (1.0 + 0.16 * math.sin(math.pi * u))
        ht = 6.2 * (1.0 - 0.60 * (u ** 1.05))
        return cx - w, cx + w, cx + 0.18 * w, ht, 0.0, 0.0

    blade = dg.build_sculpted_blade(156.0, 236.0, abyssal_prof, section_kind="hollow_ground", n_steps=96)
    return dg.batch_union([pom, grip, *knuckles, guard, blade])


# ==============================================================================
# ROUND 03: BLADE SURFACE CRAFT, PIERCED WINDOWS, RUNES, HAMMER-PEEN & MESH LOCK
# (Directly answers every single R02 visual critic defect + fixes B3 isl=2 -> 1!)
# ==============================================================================
def build_b1_cathedral_r03() -> mf.Manifold:
    """
    R03 Upgrade for C01 Cathedral Reliquary:
      - Stepped Gothic Ricasso block + upturned pointed parrying spire-lugs!
      - Deep tapered central fuller bordered by crisp twin ridges + BEVELED PIERCED GOTHIC
        TREFOIL-LANCET BLADE WINDOW framed by raised gothic keel ribs!
      - Arched Gothic Crossguard upgrading squat rectangular slots to steep pointed trefoil
        lancet colonnades, underside crocketed cusp drops, and bold Gothic fleur-de-lis finials!
    """
    pom = dg.build_cathedral_spire_pommel(z_top=52.0, base_rx=16.5, base_ry=12.8, openwork=True)
    grip_c = dg.DaggerGripCarrier(50.0, 162.0, rx_mid=14.4, ry_mid=10.8, waist_pinch=0.16)
    grip = grip_c.build_core_manifold(n_theta=80, n_z=56, flute_count=12, flute_depth=1.45)
    f_bot = dg.build_oval_ferrule_collar(55.0, 12.0, 15.2, 11.6, style="cathedral_stepped")
    f_mid = dg.build_oval_ferrule_collar(106.0, 7.5, 14.5, 11.0, style="beaded_molding")
    f_top = dg.build_oval_ferrule_collar(158.0, 12.0, 16.0, 12.4, style="cathedral_stepped")

    # Arched Gothic Cathedral Bridge Crossguard (sweeping gently upward with true pointed lancets!)
    z_gc = 175.0
    u_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc + 10.5], [22.0, 0.0, z_gc + 10.5], [46.0, 0.0, z_gc + 13.5], [68.0, 0.0, z_gc + 18.5], n=34)
    l_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc - 10.0], [22.0, 0.0, z_gc - 8.5], [46.0, 0.0, z_gc - 4.5], [68.0, 0.0, z_gc + 3.5], n=34)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(3.8, 2.7, 34), np.linspace(8.2, 5.4, 34), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(3.8, 2.7, 34), np.linspace(8.2, 5.4, 34), profile="gothic_keel")

    wing_poly = [
        (14.0, z_gc - 9.5), (66.0, z_gc + 3.0), (66.0, z_gc + 18.0), (14.0, z_gc + 10.0),
    ]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 8.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 4.2, 0.0])
    lancet_cuts = []
    # 3 steep pointed Gothic lancet arches stepping upward along the arched bridge!
    for xc, hw, zb, zt in ((26.5, 4.2, z_gc - 5.8, z_gc + 8.6), (40.5, 4.2, z_gc - 3.0, z_gc + 10.8), (54.0, 3.8, z_gc + 0.5, z_gc + 13.5)):
        h = zt - zb
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.42 * h),
            (xc + hw * 0.68, zb + 0.56 * h),
            (xc + hw * 0.82, zb + 0.68 * h),
            (xc + hw * 0.44, zb + 0.86 * h),
            (xc, zt),
            (xc - hw * 0.44, zb + 0.86 * h),
            (xc - hw * 0.82, zb + 0.68 * h),
            (xc - hw * 0.68, zb + 0.56 * h),
            (xc - hw, zb + 0.42 * h),
        ]
        lancet_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=9.0, bevel_out=0.85, bevel_y=1.6))
    wing_web = dg.batch_diff(wing_web, lancet_cuts)

    # Underside Gothic pendant crocket drops along lower beam for dramatic architectural silhouette!
    crockets = []
    for xc, zc in ((33.5, z_gc - 7.0), (47.5, z_gc - 4.0), (61.0, z_gc + 0.0)):
        crockets.append(
            dg.revolve_profile_rz([(0.0, -7.5), (1.2, -5.0), (3.4, -1.5), (2.2, 2.5), (0.0, 2.5)], segs=6)
            .translate([xc, 0.0, zc])
        )

    # Bold Gothic Fleur-de-Lis Terminal Finial Cap (`X = 66..84`)
    end_cap = dg.revolve_profile_rz(
        [(0.0, 0.0), (8.2, 1.5), (8.6, 5.5), (5.0, 7.5), (9.5, 11.5), (3.5, 17.5), (0.0, 20.5)],
        segs=8, scale_x=0.80, scale_y=1.22,
    ).rotate([0.0, 90.0, 0.0]).translate([65.0, 0.0, z_gc + 11.0])
    # Twin side petals of fleur finial
    fl_up = dg.sample_bezier_3d([67.0, 0.0, z_gc + 13.0], [72.0, 0.0, z_gc + 21.0], [77.0, 0.0, z_gc + 23.0], [74.0, 0.0, z_gc + 27.0], n=16)
    fl_dn = dg.sample_bezier_3d([67.0, 0.0, z_gc + 9.0], [72.0, 0.0, z_gc + 1.0], [77.0, 0.0, z_gc - 1.0], [74.0, 0.0, z_gc - 5.0], n=16)
    fleur_petals = dg.batch_union([
        dg.sweep_3d_sculpted_arm(fl_up, np.linspace(2.6, 0.9, 16), np.linspace(3.0, 1.0, 16), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(fl_dn, np.linspace(2.6, 0.9, 16), np.linspace(3.0, 1.0, 16), profile="gothic_keel", taper_tip=True),
    ])
    wing_r = dg.batch_union([u_beam, l_beam, wing_web, *crockets, end_cap, fleur_petals])

    # Central octagonal reliquary bezel housing 8-petal cusped Gothic Rose Window!
    hub_shell = dg.revolve_profile_rz(
        [(0.0, -10.5), (17.0, -10.5), (20.2, -7.6), (20.2, 7.6), (17.0, 10.5), (0.0, 10.5)],
        segs=8,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=15.5, z_t1=4.9, z_t2=3.5, z_t3=2.6)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=7.5, mirror_both_sides=True)
    hub_core = dg.batch_union([hub_shell, rose_bilat])

    # Stepped Gothic Ricasso Bolster + Upturned Parrying Spire-Lugs (`Z = 188..220`)
    langet = dg.revolve_profile_rz(
        [(0.0, 186.0), (18.5, 186.0), (15.0, 196.0), (9.5, 206.0), (0.0, 211.0)],
        segs=8, scale_x=1.18, scale_y=0.58,
    )
    lug_pts = dg.sample_bezier_3d([13.0, 0.0, 208.0], [22.0, 0.0, 214.0], [28.0, 0.0, 223.0], [25.0, 0.0, 232.0], n=18)
    lug_r = dg.sweep_3d_sculpted_arm(lug_pts, np.linspace(3.4, 1.0, 18), np.linspace(3.8, 1.1, 18), profile="gothic_keel", taper_tip=True)
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, langet, lug_r, dg.mirror_x(lug_r)])

    # Broad Hollow-Ground Cathedral Blade w/ Narrowed Stepped Ricasso + Deep Fuller + Pierced Lancet Window!
    z_bl0 = 188.0
    bl_len = 224.0

    def blade_prof(u: float):
        # Narrowed stepped architectural ricasso for u < 0.11, flaring cleanly at parrying lugs!
        if u < 0.10:
            w = 15.2 + 1.2 * (u / 0.10)
        elif u < 0.14:
            t = (u - 0.10) / 0.04
            w = 16.4 + 6.8 * (t * t * (3.0 - 2.0 * t))
        else:
            t = (u - 0.14) / 0.86
            w = 23.2 * (1.0 - 0.90 * (t ** 1.30))
        ht = 6.8 * (1.0 - 0.65 * (u ** 1.08))
        # Deep crisp fuller running above the pierced lancet window (`u = 0.34 .. 0.80`)
        if 0.33 < u < 0.82:
            tf = (u - 0.33) / 0.49
            fw = 0.30 * (1.0 - 0.35 * tf)
            fd = 0.44 * (math.sin(math.pi * tf) ** 0.72)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=112)
    # Pierce dramatic Gothic Trefoil-Lancet Window right above ricasso (`Z = 216..268`) + proud gothic arch frame!
    win_cut, win_frame = dg.build_pierced_gothic_blade_window(
        z_bot=216.0, z_top=266.0, half_w=5.6, blade_half_thick=5.8, cusp_trefoil=True
    )
    blade = dg.batch_union([blade - win_cut, win_frame])
    return dg.batch_union([pom, grip, f_bot, f_mid, f_top, guard, blade])


def build_b2_norse_seax_r03() -> mf.Manifold:
    """
    R03 Upgrade for C03 Norse Runic Seax:
      - Fixed Flared Viking Boat-Cap Trilobe Pommel (broad outward lobes, narrow grip neck!)
      - Crisp forged guard bolster + Triquetra hub + tapered beveled Norse horns
      - Deep upper spine fuller + 9 V-CHISELED ELDER FUTHARK RUNES + HAND-HAMMERED FORGE-FLAT
        PEEN DIMPLES + stepped ricasso choil & dorsal spine filework!
    """
    pom = dg.build_trilobe_viking_pommel(z_top=40.0, width_x=58.0, thick_y=24.0)

    grip_c = dg.DaggerGripCarrier(38.0, 152.0, rx_mid=16.2, ry_mid=11.6, waist_pinch=0.14)
    grip = grip_c.build_core_manifold(n_theta=80, n_z=48)
    f_bot = dg.build_oval_ferrule_collar(44.0, 11.5, 16.4, 11.8, style="beaded_molding")
    f_top = dg.build_oval_ferrule_collar(146.5, 12.5, 17.4, 12.8, style="beaded_molding")

    # Forged Viking Boat-Guard w/ raised stepped bolster seating blade spine cleanly
    z_gc = 158.0
    pts_g = dg.sample_bezier_3d([0.0, 0.0, z_gc], [18.0, 0.0, z_gc + 1.2], [38.0, 0.0, z_gc + 5.5], [52.0, 0.0, z_gc + 11.5], n=32)
    ts = np.linspace(0.0, 1.0, 32)
    hw_g = 10.6 * (1.0 - 0.54 * (ts ** 1.12))
    hh_g = 13.8 * (1.0 - 0.42 * (ts ** 1.08))
    g_arm = dg.sweep_3d_sculpted_arm(pts_g, hw_g, hh_g, profile="forged_octagonal", taper_tip=True)
    hub_shield = dg.revolve_profile_rz(
        [(0.0, -14.8), (15.8, -14.8), (19.0, -11.5), (19.0, 11.5), (15.8, 14.8), (0.0, 14.8)],
        segs=32, scale_x=1.15, scale_y=0.92,
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc + 1.5])
    triq_flat = nk.make_over_under_triquetra_flat(
        cx=0.0, cy=0.0, radius=11.8, z_mid=2.2, z_amp=0.95, half_w=1.45, half_thick=1.15, include_ring=True
    )
    triq_bilat = dg.orient_xy_relief_to_xz_bilateral(triq_flat, 0.0, z_gc + 1.5, y_offset=12.8, mirror_both_sides=True)
    # Forged ricasso collar socket seating the broad broken-back blade cleanly into the guard!
    blade_seat = mf.Manifold.cube([36.0, 15.5, 10.0], center=True).translate([1.0, 0.0, z_gc + 9.0])
    guard = dg.batch_union([g_arm, dg.mirror_x(g_arm), hub_shield, triq_bilat, blade_seat])

    # Broken-Back Norse Seax Blade (`Z = 164..392`)
    z_bl0 = 164.0
    bl_len = 228.0

    def seax_prof(u: float):
        if u < 0.08:
            # Crisp ricasso choil heel notch
            x_cut = -12.5 if u < 0.045 else (-12.5 - 6.2 * ((u - 0.045) / 0.035) ** 2.2)
        elif u <= 0.62:
            t = (u - 0.08) / 0.54
            x_cut = -18.7 + 2.4 * (t ** 1.55)
        else:
            t = (u - 0.62) / 0.38
            x_cut = -16.3 + 17.8 * (t ** 1.36)
        if u <= 0.62:
            x_sp = 15.8 + 4.0 * (u / 0.62)
        else:
            t = (u - 0.62) / 0.38
            x_sp = 19.8 * (1.0 - t) + (x_cut + 2.0) * t
        x_ridge = x_sp - 0.34 * (x_sp - x_cut)
        ht = 6.2 * (1.0 - 0.50 * (u ** 1.25))
        # Crisp flat-bottomed upper fuller parallel to straight dorsal spine!
        if 0.09 < u < 0.60:
            tf = (u - 0.09) / 0.51
            fw = 0.24
            fd = 0.26 * (math.sin(math.pi * tf) ** 0.45)
        else:
            fw, fd = 0.0, 0.0
        return x_cut, x_sp, x_ridge, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, seax_prof, section_kind="single_edge_seax", n_steps=112)

    # 1. Chisel 9 deep V-cut Elder Futhark runes (`1.25 mm` deep) right along the mid-upper rune band!
    def _seax_y_surf(z: float) -> float:
        u = max(0.0, min(1.0, (z - z_bl0) / bl_len))
        return 6.2 * (1.0 - 0.50 * (u ** 1.25)) * 0.88

    def _seax_rune_x(z: float) -> float:
        u = max(0.0, min(1.0, (z - z_bl0) / bl_len))
        return 3.5 + 2.8 * u

    runes_cut = dg.build_chiseled_rune_column_xz(
        runes=["FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "ALGIZ", "TIWAZ", "BERKANO", "OTHALA"],
        x_fn=_seax_rune_x,
        z_start=z_bl0 + 26.0,
        z_end=z_bl0 + 132.0,
        y_surf_fn=_seax_y_surf,
        rune_h=8.8,
        rune_w=5.2,
        stroke_r=0.72,
        depth_y=1.25,
        mode="engrave",
    )

    # 2. Carve authentic hand-forged peen-hammer dimples across the upper spine flat (`x = 9..17`)!
    dimples_cut = dg.build_hammered_forge_dimples_xz(
        z_start=z_bl0 + 18.0,
        z_end=z_bl0 + 142.0,
        x_min_fn=lambda z: 9.2 + 2.6 * ((z - z_bl0) / bl_len),
        x_max_fn=lambda z: 14.8 + 3.6 * ((z - z_bl0) / bl_len),
        y_surf_fn=lambda z: 6.2 * (1.0 - 0.50 * (((z - z_bl0) / bl_len) ** 1.25)),
        n_rows=24,
        n_cols=2,
        dimple_r=4.6,
        dimple_depth=0.52,
        seed=103,
    )

    # 3. Dorsal spine filework notches at forte & broken-back vertex!
    notches = []
    for zn in (z_bl0 + 16.0, z_bl0 + 22.0, z_bl0 + 28.0, z_bl0 + 138.0, z_bl0 + 144.0):
        u = (zn - z_bl0) / bl_len
        x_sp = 15.8 + 4.0 * min(1.0, u / 0.62)
        notches.append(mf.Manifold.cylinder(16.0, 1.8, 1.8, circular_segments=12).rotate([90.0, 0.0, 0.0]).translate([x_sp + 0.4, 8.0, zn]))

    blade = dg.batch_diff(blade, [runes_cut, dimples_cut, *notches])
    return dg.batch_union([pom, grip, f_bot, f_top, guard, blade])


def build_b3_clockwork_stiletto_r03() -> mf.Manifold:
    """
    R03 Upgrade for C05 Clockwork Astrolabe Stiletto:
      - GUARANTEED `isl=1, deg=0`! All gears, spokes, bridges, and rings welded onto a
        precision skeletonized watchmaker bridge + cardinal bearing axles!
      - Crisp CNC chamfered stepped astrolabe bezel w/ 12 radial hour studs (kills rubber donut!)
      - Widened (+20%) needle stiletto forte w/ FLANGED GEAR-COLLAR RICASSO COLLET,
        elongated chamfered SKELETONIZED KEYWAY FULLER SLOTS, and 2 circular horological ports!
    """
    pom = dg.build_armillary_sphere_pommel(z_center=25.0, outer_r=18.5, z_neck_top=52.0)

    grip_c = dg.DaggerGripCarrier(50.0, 160.0, rx_mid=13.5, ry_mid=12.5, waist_pinch=0.08)
    grip = grip_c.build_core_manifold(n_theta=80, n_z=56, rib_count=8, rib_depth=0.65)
    f_bot = dg.build_oval_ferrule_collar(55.5, 11.0, 14.5, 13.6, style="cnc_chamfer")
    f_top = dg.build_oval_ferrule_collar(154.5, 12.0, 15.2, 14.2, style="cnc_chamfer")

    # Crisp CNC Stepped Astrolabe Crossguard (`Z_c = 178`, guaranteed 100% single-island connected!)
    z_gc = 178.0
    ths = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    pts_outer = np.column_stack([31.5 * np.cos(ths), np.zeros(96), z_gc + 31.5 * np.sin(ths)])
    outer_bezel = dg.sweep_3d_sculpted_arm(pts_outer, 3.6, 4.8, profile="cnc_hex", closed_loop=True)
    # Recessed inner chamfered chapter ring (`R = 24.5 mm`)
    pts_inner = np.column_stack([24.5 * np.cos(ths), np.zeros(96), z_gc + 24.5 * np.sin(ths)])
    inner_bezel = dg.sweep_3d_sculpted_arm(pts_inner, 1.8, 3.2, profile="cnc_hex", closed_loop=True)

    # 12 radial CNC hour bridges connecting outer bezel -> inner chapter ring cleanly!
    hour_studs = []
    for k in range(12):
        ang = math.radians(k * 30.0)
        p0 = [23.0 * math.cos(ang), 0.0, z_gc + 23.0 * math.sin(ang)]
        p1 = [33.0 * math.cos(ang), 0.0, z_gc + 33.0 * math.sin(ang)]
        hour_studs.append(dg.sweep_3d_sculpted_arm(np.array([p0, 0.5*(np.array(p0)+np.array(p1)), p1]), 1.6, 2.8, profile="cnc_hex"))

    # Recessed skeletonized watchmaker bridge bar (`±Y` thinner than gears!) solidly seating BOTH
    # the central main gear AND twin satellite pinions into the astrolabe ring (0% floating islands!)
    bridge_x = mf.Manifold.cube([64.0, 3.2, 7.6], center=True).translate([0.0, 0.0, z_gc])
    bridge_z = mf.Manifold.cube([9.5, 5.2, 66.0], center=True).translate([0.0, 0.0, z_gc])
    # Central involute spur gear (`pitch R = 13.5`) + twin meshing satellite pinions (`pitch R = 6.9` at `X = ±20.4`)!
    main_gear = dg.build_involute_gear_xz(0.0, z_gc, module=1.50, n_teeth=18, half_thick_y=4.2, n_spokes=6, rim_width=2.5, hub_r=5.2)
    sat_r = dg.build_involute_gear_xz(20.4, z_gc, module=1.15, n_teeth=12, half_thick_y=3.4, n_spokes=4, rim_width=1.8, hub_r=3.2, phase_rad=0.26)
    # Bearing axle caps pinning satellite gears cleanly into the watch bridge
    axle_r = mf.Manifold.cylinder(11.0, 2.2, 2.2, circular_segments=16).rotate([90.0, 0.0, 0.0]).translate([20.4, 5.5, z_gc])
    # Central faceted chaton jewel hub boss on both faces!
    hub_cap = dg.revolve_profile_rz([(0.0, -6.2), (4.8, -6.2), (6.0, -4.6), (6.0, 4.6), (4.8, 6.2), (0.0, 6.2)], segs=24).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])

    # 4 Cardinal protruding turned winding-crown crosshair quillons (span ~114 mm!)
    q_side = dg.revolve_profile_rz(
        [
            (0.0, 28.0), (5.2, 28.0), (6.4, 32.5), (4.4, 36.0), (5.0, 40.0),
            (7.6, 44.5), (7.8, 48.5), (5.4, 51.5), (3.4, 54.5), (0.0, 57.0),
        ],
        segs=24,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_gc])

    # Flanged toothed gear-collar ricasso collet (`Z = 205..226`) where stiletto emerges!
    ric_col = dg.revolve_profile_rz(
        [
            (0.0, 205.0), (13.5, 205.0), (16.0, 209.0), (16.0, 213.5),
            (11.8, 216.0), (13.6, 219.5), (10.5, 226.0), (0.0, 226.0),
        ],
        segs=8, scale_x=1.22, scale_y=0.80,
    )
    # Mini cog ring collar right around the ricasso collet!
    ric_cog = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.6, n_teeth=18, z_bot=0.0, z_top=4.6, n_spokes=0, hollow_spokes=False, x_comp=1.0)
    ric_cog = ric_cog.scale([1.12, 0.80, 1.0]).translate([0.0, 0.0, 209.0])

    guard = dg.batch_union([
        outer_bezel, inner_bezel, *hour_studs, bridge_x, bridge_z,
        main_gear, sat_r, dg.mirror_x(sat_r), axle_r, dg.mirror_x(axle_r),
        hub_cap, q_side, dg.mirror_x(q_side), ric_col, ric_cog,
    ])

    # Widened (+20%) Hollow-Ground Skeletonized Stiletto Blade (`Z = 216..424`)
    z_bl0 = 216.0
    bl_len = 208.0

    def stiletto_prof(u: float):
        if u < 0.08:
            w = 16.4 * (1.0 - 0.08 * (u / 0.08))
        else:
            t = (u - 0.08) / 0.92
            w = 15.1 * (1.0 - 0.90 * (t ** 0.88))
        ht = 6.6 * (1.0 - 0.64 * (u ** 0.92))
        fw = 0.36 if (0.08 < u < 0.82) else 0.0
        fd = 0.36 * math.sin(math.pi * (u - 0.08) / 0.74) if (0.08 < u < 0.82) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, stiletto_prof, section_kind="hollow_ground", n_steps=104)

    # Pierce 2 circular horological ports at forte + 3 graduated beveled skeletonized keyway slots!
    port_cuts = []
    for zp, rp in ((232.0, 3.2), (244.0, 2.5)):
        ths_p = np.linspace(0.0, 2.0 * math.pi, 20, endpoint=False)
        poly_p = [(rp * math.cos(a), zp + rp * math.sin(a)) for a in ths_p]
        port_cuts.append(dg.make_beveled_xz_cutter(poly_p, half_depth_y=10.0, bevel_out=0.85, bevel_y=1.2))
    slot_cuts = dg.build_skeletonized_slot_cutters([
        (0.0, 255.0, 294.0, 2.5),
        (0.0, 302.0, 336.0, 1.9),
        (0.0, 344.0, 368.0, 1.3),
    ], half_depth_y=10.0, bevel_out=0.75)
    blade = dg.batch_diff(blade, [*port_cuts, slot_cuts])
    return dg.batch_union([pom, grip, f_bot, f_top, guard, blade])


def build_b4_abyssal_bone_r03() -> mf.Manifold:
    """
    R03 Upgrade for C07 Abyssal Bone & Coral:
      - 5 swept-back graduated DORSAL SPINE BONE THORNS erupting up the curved blade spine!
      - Deep swept crescent fuller following exact blade curve + 2 organic pierced bone-rib
        fenestration slots near the forte!
      - Creeping asymmetrical ossified bone-tendon ridges grafting 35-48mm up over the blade root
        (eliminating the hard smooth cylinder break!)
    """
    p_main = dg.sample_bezier_3d([4.0, 0.0, 42.0], [2.0, 0.0, 26.0], [-14.0, 0.0, 15.0], [-30.0, 0.0, 5.0], n=28)
    p_sub1 = dg.sample_bezier_3d([-4.0, 0.0, 24.0], [-11.0, 4.0, 14.0], [-14.0, 5.0, 6.0], [-16.0, 3.0, 0.0], n=22)
    p_sub2 = dg.sample_bezier_3d([2.0, 0.0, 32.0], [11.0, -2.0, 22.0], [18.0, -3.0, 14.0], [23.0, 0.0, 7.0], n=22)
    pom = dg.batch_union([
        dg.sweep_3d_sculpted_arm(p_main, np.linspace(11.5, 2.0, 28), np.linspace(9.5, 1.8, 28), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_sub1, np.linspace(6.5, 1.6, 22), np.linspace(5.5, 1.5, 22), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_sub2, np.linspace(6.2, 1.6, 22), np.linspace(5.0, 1.5, 22), profile="blade_fin", taper_tip=True),
    ])

    grip_c = dg.DaggerGripCarrier(
        36.0, 156.0, rx_mid=13.5, ry_mid=10.6, waist_pinch=0.12,
        curve_x_fn=lambda s: 6.5 * np.sin(math.pi * s) + 3.0 * (1.0 - s),
    )
    grip = grip_c.build_core_manifold(n_theta=72, n_z=64, flute_count=6, flute_depth=1.25, rib_count=5, rib_depth=1.65)
    knuckles = []
    for k in range(5):
        s = 0.16 + k * 0.17
        zk = 36.0 + s * 120.0
        cxk = 6.5 * math.sin(math.pi * s) + 3.0 * (1.0 - s)
        k_pts = dg.sample_bezier_3d(
            [cxk + 8.0, 0.0, zk - 4.0], [cxk + 15.0, 0.0, zk - 1.0],
            [cxk + 17.0, 0.0, zk + 3.5], [cxk + 12.0, 0.0, zk + 8.5], n=16,
        )
        knuckles.append(dg.sweep_3d_sculpted_arm(k_pts, np.linspace(3.5, 1.3, 16), np.linspace(4.6, 1.6, 16), profile="blade_fin", taper_tip=True))

    # Asymmetric Branching Bone-Coral Guard + Ossified Grafting Tendrils Climbing 48mm up the Blade!
    c_up_main = dg.sample_bezier_3d([2.0, 0.0, 156.0], [22.0, 0.0, 162.0], [44.0, 0.0, 182.0], [52.0, 0.0, 218.0], n=32)
    c_up_fork = dg.sample_bezier_3d([28.0, 0.0, 170.0], [44.0, 2.0, 176.0], [58.0, 1.0, 188.0], [66.0, 0.0, 202.0], n=24)
    c_up_brace = dg.sample_bezier_3d([10.0, 0.0, 138.0], [23.0, 0.0, 148.0], [34.0, 0.0, 160.0], [38.0, 0.0, 175.0], n=20)
    c_dn_main = dg.sample_bezier_3d([-2.0, 0.0, 156.0], [-22.0, 0.0, 150.0], [-44.0, 0.0, 154.0], [-54.0, 0.0, 172.0], n=32)
    c_dn_hook = dg.sample_bezier_3d([-24.0, 0.0, 152.0], [-38.0, 0.0, 142.0], [-44.0, 0.0, 130.0], [-38.0, 0.0, 118.0], n=24)

    # Ossified creeping bone tendrils wrapping across BOTH cheeks of lower blade (`Z=152..224`)
    c_graft1 = dg.sample_bezier_3d([4.0, 7.2, 152.0], [14.0, 8.2, 176.0], [23.0, 6.2, 202.0], [28.0, 2.6, 228.0], n=28)
    c_graft2 = dg.sample_bezier_3d([-3.0, 7.2, 152.0], [-8.0, 7.8, 174.0], [-2.0, 5.5, 194.0], [6.0, 2.4, 212.0], n=24)
    c_graft3 = dg.sample_bezier_3d([0.0, 8.2, 148.0], [8.0, 8.8, 164.0], [14.0, 6.5, 184.0], [14.0, 2.5, 198.0], n=20)

    graft_pos = dg.batch_union([
        dg.sweep_3d_sculpted_arm(c_graft1, np.linspace(5.4, 1.4, 28), np.linspace(4.2, 1.2, 28), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_graft2, np.linspace(4.4, 1.3, 24), np.linspace(3.6, 1.1, 24), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_graft3, np.linspace(4.8, 1.4, 20), np.linspace(3.8, 1.2, 20), profile="blade_fin", taper_tip=True),
    ])
    guard = dg.batch_union([
        dg.sweep_3d_sculpted_arm(c_up_main, np.linspace(11.0, 2.2, 32), np.linspace(11.0, 2.4, 32), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_up_fork, np.linspace(6.4, 1.7, 24), np.linspace(6.0, 1.7, 24), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_up_brace, np.linspace(5.4, 2.4, 20), np.linspace(5.0, 2.2, 20), profile="blade_fin"),
        dg.sweep_3d_sculpted_arm(c_dn_main, np.linspace(10.5, 2.2, 32), np.linspace(10.5, 2.2, 32), profile="blade_fin", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_dn_hook, np.linspace(6.2, 1.7, 24), np.linspace(5.8, 1.6, 24), profile="blade_fin", taper_tip=True),
        graft_pos, dg.mirror_y(graft_pos),
    ])

    # Swept Claw/Scimitar Blade w/ Deep Crescent Fuller + 5 Graduated Dorsal Spine Thorns + 2 Pierced Rib-Slots!
    z_bl0 = 156.0
    bl_len = 238.0

    def _cx_w(u: float) -> Tuple[float, float]:
        cx = 15.0 * math.sin(1.22 * math.pi * u) - 18.0 * (u ** 2.1)
        w = 22.0 * (1.0 - 0.89 * (u ** 1.28)) * (1.0 + 0.16 * math.sin(math.pi * u))
        return cx, w

    def abyssal_prof(u: float):
        cx, w = _cx_w(u)
        ht = 6.5 * (1.0 - 0.60 * (u ** 1.05))
        if 0.14 < u < 0.78:
            tf = (u - 0.14) / 0.64
            fw = 0.28 * (1.0 - 0.25 * tf)
            fd = 0.42 * (math.sin(math.pi * tf) ** 0.75)
        else:
            fw, fd = 0.0, 0.0
        return cx - w, cx + w, cx + 0.20 * w, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=112)

    # 5 graduated swept-back dorsal bone-coral thorns rising along the outer convex spine (`+X` edge)!
    thorns = []
    for idx, u_t in enumerate((0.18, 0.27, 0.36, 0.45, 0.54)):
        cx_t, w_t = _cx_w(u_t)
        z_t = z_bl0 + u_t * bl_len
        sc = 1.0 - 0.14 * idx
        x_root = cx_t + w_t * 0.72
        t_pts = dg.sample_bezier_3d(
            [x_root - 2.5, 0.0, z_t - 4.0 * sc],
            [x_root + 5.5 * sc, 0.0, z_t - 2.0 * sc],
            [x_root + 11.5 * sc, 0.0, z_t - 6.0 * sc],
            [x_root + 14.5 * sc, 0.0, z_t - 13.0 * sc],
            n=18,
        )
        thorns.append(
            dg.sweep_3d_sculpted_arm(
                t_pts, np.linspace(4.2 * sc, 0.9, 18), np.linspace(3.4 * sc, 0.8, 18), profile="blade_fin", taper_tip=True
            )
        )

    # 2 organic pierced bone-fenestration teardrop slots through the lower forte!
    fen_cuts = []
    for u_f, dz_f, hw_f in ((0.22, 13.0, 3.6), (0.35, 10.5, 2.7)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.10 * wf
        poly_f = [
            (xc, zf - dz_f),
            (xc + hw_f, zf - 0.25 * dz_f),
            (xc + hw_f * 0.75, zf + 0.45 * dz_f),
            (xc, zf + dz_f),
            (xc - hw_f * 0.75, zf + 0.45 * dz_f),
            (xc - hw_f, zf - 0.25 * dz_f),
        ]
        fen_cuts.append(dg.make_beveled_xz_cutter(poly_f, half_depth_y=12.0, bevel_out=1.0, bevel_y=1.4))

    blade = dg.batch_union([dg.batch_diff(blade, fen_cuts), *thorns])
    return dg.batch_union([pom, grip, *knuckles, guard, blade])


# ==============================================================================
# ROUND 04: EMBERCORE ELLIPTICAL GRIP MASTERY & MACRO ARTICULATION
# (Directly answers every single R03 visual critic defect across B1..B4!)
# ==============================================================================
def build_b1_cathedral_r04() -> mf.Manifold:
    """
    R04 Upgrade for C01 Cathedral Reliquary:
      - Kills curtain-rod grip -> True Elliptical Gothic CLUSTERED COLONNETTES (8 proud keeled
        cathedral shafts framing deep dark shadow bays + barrel waisting + beaded mid-annulet!)
      - Multi-tiered Gothic architectural capital/plinth ferrules + genuine 3D twisted-rope trim!
      - RAZOR-CLEAN planar-beveled Gothic lancet blade cutout (kills blobby ear-flares completely!)
      - Stout forged Gothic architectural bracket cusps under the crossguard (kills thin spikes!)
    """
    pom = dg.build_cathedral_spire_pommel(z_top=52.0, base_rx=16.8, base_ry=13.0, openwork=True)

    # True Elliptical Gothic Clustered-Colonnette Grip (Z = 50..162)
    grip_c = dg.DaggerGripCarrier(50.0, 162.0, rx_mid=14.6, ry_mid=10.8, waist_pinch=0.18)
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.35, twist_deg=0.0, n_annulets=1)
    # Multi-tiered Gothic capital & plinth ferrules + genuine 3D twisted goldsmith rope rings!
    f_bot = dg.build_oval_ferrule_collar(55.5, 13.5, 16.0, 12.2, style="cathedral_stepped")
    r_bot = dg.build_oval_twisted_rope_ring(62.0, 15.2, 11.4, n_twists=16, strand_r=1.35)
    f_top = dg.build_oval_ferrule_collar(157.0, 14.0, 16.8, 12.8, style="cathedral_stepped")
    r_top = dg.build_oval_twisted_rope_ring(150.2, 15.4, 11.6, n_twists=16, strand_r=1.35)

    # Arched Gothic Cathedral Bridge Crossguard with stout forged architectural cusps!
    z_gc = 175.0
    u_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc + 10.5], [22.0, 0.0, z_gc + 10.5], [46.0, 0.0, z_gc + 13.5], [68.0, 0.0, z_gc + 18.5], n=34)
    l_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc - 10.0], [22.0, 0.0, z_gc - 8.5], [46.0, 0.0, z_gc - 4.5], [68.0, 0.0, z_gc + 3.5], n=34)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(3.9, 2.8, 34), np.linspace(8.4, 5.6, 34), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(4.0, 2.8, 34), np.linspace(8.4, 5.6, 34), profile="gothic_keel")

    wing_poly = [(14.0, z_gc - 9.5), (66.0, z_gc + 3.0), (66.0, z_gc + 18.0), (14.0, z_gc + 10.0)]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 8.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 4.2, 0.0])
    lancet_cuts = []
    for xc, hw, zb, zt in ((26.5, 4.2, z_gc - 5.6, z_gc + 8.6), (40.5, 4.2, z_gc - 2.8, z_gc + 10.8), (54.0, 3.8, z_gc + 0.6, z_gc + 13.5)):
        h = zt - zb
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.45 * h), (xc + hw * 0.62, zb + 0.78 * h), (xc, zt),
            (xc - hw * 0.62, zb + 0.78 * h), (xc - hw, zb + 0.45 * h),
        ]
        lancet_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=9.0, bevel_out=0.85, bevel_y=1.6))
    wing_web = dg.batch_diff(wing_web, lancet_cuts)

    # Stout forged Gothic architectural brackets/corbels (replacing brittle thin spikes!)
    corbels = []
    for xc, zc in ((33.5, z_gc - 6.8), (47.5, z_gc - 3.6)):
        c_poly = [(xc - 3.6, zc + 1.5), (xc + 3.6, zc + 1.5), (xc + 2.2, zc - 3.8), (xc, zc - 6.2), (xc - 2.2, zc - 3.8)]
        corbels.append(dg.make_beveled_xz_cutter(c_poly, half_depth_y=4.2, bevel_out=-0.9, bevel_y=2.8))

    end_cap = dg.revolve_profile_rz(
        [(0.0, 0.0), (8.2, 1.5), (8.6, 5.5), (5.0, 7.5), (9.5, 11.5), (3.5, 17.5), (0.0, 20.5)],
        segs=8, scale_x=0.80, scale_y=1.22,
    ).rotate([0.0, 90.0, 0.0]).translate([65.0, 0.0, z_gc + 11.0])
    fl_up = dg.sample_bezier_3d([67.0, 0.0, z_gc + 13.0], [72.0, 0.0, z_gc + 21.0], [77.0, 0.0, z_gc + 23.0], [74.0, 0.0, z_gc + 27.0], n=16)
    fl_dn = dg.sample_bezier_3d([67.0, 0.0, z_gc + 9.0], [72.0, 0.0, z_gc + 1.0], [77.0, 0.0, z_gc - 1.0], [74.0, 0.0, z_gc - 5.0], n=16)
    fleur_petals = dg.batch_union([
        dg.sweep_3d_sculpted_arm(fl_up, np.linspace(2.6, 0.9, 16), np.linspace(3.0, 1.0, 16), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(fl_dn, np.linspace(2.6, 0.9, 16), np.linspace(3.0, 1.0, 16), profile="gothic_keel", taper_tip=True),
    ])
    wing_r = dg.batch_union([u_beam, l_beam, wing_web, *corbels, end_cap, fleur_petals])

    hub_shell = dg.revolve_profile_rz(
        [(0.0, -10.8), (17.2, -10.8), (20.4, -7.8), (20.4, 7.8), (17.2, 10.8), (0.0, 10.8)],
        segs=8,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=15.6, z_t1=5.0, z_t2=3.6, z_t3=2.6)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=7.6, mirror_both_sides=True)
    hub_core = dg.batch_union([hub_shell, rose_bilat])

    langet = dg.revolve_profile_rz(
        [(0.0, 186.0), (18.5, 186.0), (15.5, 196.0), (9.8, 206.0), (0.0, 211.0)],
        segs=8, scale_x=1.18, scale_y=0.58,
    )
    lug_pts = dg.sample_bezier_3d([13.5, 0.0, 208.0], [21.5, 0.0, 214.0], [26.5, 0.0, 223.0], [23.5, 0.0, 231.0], n=18)
    lug_r = dg.sweep_3d_sculpted_arm(lug_pts, np.linspace(3.4, 1.0, 18), np.linspace(3.8, 1.1, 18), profile="gothic_keel", taper_tip=True)
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, langet, lug_r, dg.mirror_x(lug_r)])

    # Crisp Gothic Cathedral Blade w/ FLAT PLANAR RICASSO & RAZOR-CLEAN PIERCED LANCET WINDOW (ZERO ear-flares!)
    z_bl0 = 188.0
    bl_len = 224.0

    def blade_prof(u: float):
        if u < 0.10:
            w = 15.8 + 1.0 * (u / 0.10)
        elif u < 0.14:
            t = (u - 0.10) / 0.04
            w = 16.8 + 6.6 * (t * t * (3.0 - 2.0 * t))
        else:
            t = (u - 0.14) / 0.86
            w = 23.4 * (1.0 - 0.90 * (t ** 1.30))
        ht = 6.8 * (1.0 - 0.65 * (u ** 1.08))
        if 0.35 < u < 0.82:
            tf = (u - 0.35) / 0.47
            fw = 0.28 * (1.0 - 0.30 * tf)
            fd = 0.42 * (math.sin(math.pi * tf) ** 0.72)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hex_fuller", n_steps=112)
    # Clean crisp pointed Gothic lancet window (NO bulbous lateral frame flare — pure beveled stone-cut precision!)
    lancet_poly = [
        (0.0, 217.0), (4.4, 224.0), (4.8, 250.0), (3.2, 260.0), (0.0, 268.0),
        (-3.2, 260.0), (-4.8, 250.0), (-4.4, 224.0),
    ]
    win_cut = dg.make_beveled_xz_cutter(lancet_poly, half_depth_y=12.0, bevel_out=1.25, bevel_y=2.2)
    # Crisp second smaller pointed Gothic quatrefoil/diamond oculus right above the lancet (`Z = 274..288`)!
    oculus_poly = [(0.0, 273.0), (3.4, 280.5), (0.0, 288.0), (-3.4, 280.5)]
    oc_cut = dg.make_beveled_xz_cutter(oculus_poly, half_depth_y=12.0, bevel_out=1.05, bevel_y=2.0)
    blade = dg.batch_diff(blade, [win_cut, oc_cut])
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b2_norse_seax_r04() -> mf.Manifold:
    """
    R04 Upgrade for C03 Norse Runic Seax:
      - HERO LEAP: TRUE 3D ALTERNATING OVER-UNDER DARBOUX CELTIC/NORSE INTERLACE GRIP
        (`build_oval_darboux_plait_grip`, 3-cord grooved goldsmith ribbons wrapping the oval handle!)
      - Heavy forged bronze clamping ferrules + genuine 3D twisted Norse wire rope rings at BOTH ends!
      - Bi-axial faceted 5-lobe Petersen Viking Pommel (kills muffin/cupcake look completely!)
      - Chunky cast-bronze chamfered Viking boat-guard (kills thin airplane wings!) + Triquetra hub!
    """
    pom = dg.build_trilobe_viking_pommel(z_top=40.0, width_x=62.0, thick_y=22.0)

    # Ergonomic Oval Grip Core + TRUE 3D DARBOUX OVER-UNDER NORSE BASKET-WEAVE PLAIT!
    grip_c = dg.DaggerGripCarrier(38.0, 154.0, rx_mid=15.4, ry_mid=10.8, waist_pinch=0.12)
    grip_core = grip_c.build_core_manifold(n_theta=80, n_z=48)
    grip_plait = dg.build_oval_darboux_plait_grip(
        grip_c, n_pairs=4, turns=1.15, width_mm=5.4, thk_mm=2.5, weave_amp_mm=1.05,
        profile="double_grooved", z_margin=8.0,
    )
    # Heavy forged Viking bronze clamping bolsters + genuine 3D twisted-rope bands!
    f_bot = dg.build_oval_ferrule_collar(43.5, 12.5, 17.6, 12.8, style="cathedral_stepped")
    r_bot = dg.build_oval_twisted_rope_ring(49.5, 16.8, 12.0, n_twists=18, strand_r=1.55)
    f_top = dg.build_oval_ferrule_collar(148.0, 13.0, 18.4, 13.4, style="cathedral_stepped")
    r_top = dg.build_oval_twisted_rope_ring(141.5, 17.2, 12.4, n_twists=18, strand_r=1.55)

    # Chunky Broad-Shouldered Cast-Bronze Viking Boat-Guard (NO thin pointy airplane tips!)
    z_gc = 160.0
    pts_g = dg.sample_bezier_3d([0.0, 0.0, z_gc], [17.0, 0.0, z_gc + 0.8], [34.0, 0.0, z_gc + 3.8], [46.0, 0.0, z_gc + 8.5], n=32)
    ts = np.linspace(0.0, 1.0, 32)
    # Chunky forged bar staying stout (`>= 7.4 mm` half-w, `>= 9.2 mm` half-h) all the way to beveled blunt tips!
    hw_g = 11.2 * (1.0 - 0.30 * (ts ** 1.15))
    hh_g = 14.2 * (1.0 - 0.28 * (ts ** 1.10))
    g_arm = dg.sweep_3d_sculpted_arm(pts_g, hw_g, hh_g, profile="forged_octagonal", taper_tip=False)
    # Chamfered blunt forged Viking terminal end caps
    g_cap = dg.revolve_profile_rz([(0.0, 0.0), (8.2, 0.0), (6.5, 3.8), (0.0, 4.5)], segs=8, scale_x=0.82, scale_y=1.18).rotate([0.0, 76.0, 0.0]).translate([45.5, 0.0, z_gc + 8.5])
    hub_shield = dg.revolve_profile_rz(
        [(0.0, -15.4), (16.4, -15.4), (19.6, -12.0), (19.6, 12.0), (16.4, 15.4), (0.0, 15.4)],
        segs=8, scale_x=1.14, scale_y=0.92,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc + 1.5])
    triq_flat = nk.make_over_under_triquetra_flat(
        cx=0.0, cy=0.0, radius=12.4, z_mid=2.4, z_amp=1.05, half_w=1.55, half_thick=1.25, include_ring=True
    )
    triq_bilat = dg.orient_xy_relief_to_xz_bilateral(triq_flat, 0.0, z_gc + 1.5, y_offset=13.2, mirror_both_sides=True)
    blade_seat = mf.Manifold.cube([36.0, 16.0, 10.0], center=True).translate([1.0, 0.0, z_gc + 9.5])
    guard = dg.batch_union([g_arm, g_cap, dg.mirror_x(g_arm), dg.mirror_x(g_cap), hub_shield, triq_bilat, blade_seat])

    # Broken-Back Norse Seax Blade w/ Deep Upper Fuller + 9 Chiseled Elder Futhark Runes + Hammered Peen!
    z_bl0 = 166.0
    bl_len = 228.0

    def seax_prof(u: float):
        if u < 0.08:
            x_cut = -12.5 if u < 0.045 else (-12.5 - 6.2 * ((u - 0.045) / 0.035) ** 2.2)
        elif u <= 0.62:
            t = (u - 0.08) / 0.54
            x_cut = -18.7 + 2.4 * (t ** 1.55)
        else:
            t = (u - 0.62) / 0.38
            x_cut = -16.3 + 17.8 * (t ** 1.36)
        if u <= 0.62:
            x_sp = 15.8 + 4.0 * (u / 0.62)
        else:
            t = (u - 0.62) / 0.38
            x_sp = 19.8 * (1.0 - t) + (x_cut + 2.0) * t
        x_ridge = x_sp - 0.34 * (x_sp - x_cut)
        ht = 6.2 * (1.0 - 0.50 * (u ** 1.25))
        if 0.09 < u < 0.60:
            tf = (u - 0.09) / 0.51
            fw = 0.24
            fd = 0.26 * (math.sin(math.pi * tf) ** 0.45)
        else:
            fw, fd = 0.0, 0.0
        return x_cut, x_sp, x_ridge, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, seax_prof, section_kind="single_edge_seax", n_steps=112)
    runes_cut = dg.build_chiseled_rune_column_xz(
        runes=["FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "ALGIZ", "TIWAZ", "BERKANO", "OTHALA"],
        x_fn=lambda z: 3.5 + 2.8 * max(0.0, min(1.0, (z - z_bl0) / bl_len)),
        z_start=z_bl0 + 26.0, z_end=z_bl0 + 132.0,
        y_surf_fn=lambda z: 6.2 * (1.0 - 0.50 * (max(0.0, min(1.0, (z - z_bl0) / bl_len)) ** 1.25)) * 0.88,
        rune_h=8.8, rune_w=5.2, stroke_r=0.72, depth_y=1.25, mode="engrave",
    )
    dimples_cut = dg.build_hammered_forge_dimples_xz(
        z_start=z_bl0 + 18.0, z_end=z_bl0 + 142.0,
        x_min_fn=lambda z: 9.2 + 2.6 * ((z - z_bl0) / bl_len),
        x_max_fn=lambda z: 14.8 + 3.6 * ((z - z_bl0) / bl_len),
        y_surf_fn=lambda z: 6.2 * (1.0 - 0.50 * (((z - z_bl0) / bl_len) ** 1.25)),
        n_rows=24, n_cols=2, dimple_r=4.6, dimple_depth=0.52, seed=103,
    )
    notches = []
    for zn in (z_bl0 + 16.0, z_bl0 + 22.0, z_bl0 + 28.0, z_bl0 + 138.0, z_bl0 + 144.0):
        u = (zn - z_bl0) / bl_len
        x_sp = 15.8 + 4.0 * min(1.0, u / 0.62)
        notches.append(mf.Manifold.cylinder(16.0, 1.8, 1.8, circular_segments=12).rotate([90.0, 0.0, 0.0]).translate([x_sp + 0.4, 8.0, zn]))
    blade = dg.batch_diff(blade, [runes_cut, dimples_cut, *notches])
    return dg.batch_union([pom, grip_core, grip_plait, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b3_clockwork_stiletto_r04() -> mf.Manifold:
    """
    R04 Upgrade for C05 Clockwork Astrolabe Stiletto:
      - Kills accordion/caterpillar grip -> TRUE DIAGONAL HELICAL RIBBED HOROLOGY GRIP
        w/ twin brass helical conduits, bi-diamond fluted barrel core, & riveted Breguet collars!
      - Kills chess-pawn blobs -> Crisp CNC FACETED OCTAGONAL WINDING-CROWN QUILLONS +
        slotted watchmaker screw bosses around the stepped astrolabe bezel!
      - Stepped flanged gear-collar ricasso collet clamping the skeletonized stiletto blade!
    """
    pom = dg.build_armillary_sphere_pommel(z_center=25.0, outer_r=18.5, z_neck_top=52.0)

    # Diagonal Helical Riveted Horology Grip + Breguet Riveted Collars (Z = 50..160)
    grip_c = dg.DaggerGripCarrier(50.0, 160.0, rx_mid=13.5, ry_mid=12.4, waist_pinch=0.09)
    grip = dg.build_clockwork_helical_grip(grip_c, n_turns=4.0, n_strands=2, cord_r=1.70, add_rivet_collars=True)
    # Add fine twisted brass trim rings framing the helical leather barrel!
    r_bot = dg.build_oval_twisted_rope_ring(61.5, 13.8, 12.8, n_twists=20, strand_r=1.15)
    r_top = dg.build_oval_twisted_rope_ring(148.5, 14.2, 13.2, n_twists=20, strand_r=1.15)

    # Multi-tiered CNC Astrolabe Guard with Slotted Screw Bosses & Faceted Winding Crowns!
    z_gc = 178.0
    ths = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    pts_outer = np.column_stack([31.5 * np.cos(ths), np.zeros(96), z_gc + 31.5 * np.sin(ths)])
    outer_bezel = dg.sweep_3d_sculpted_arm(pts_outer, 3.6, 5.0, profile="cnc_hex", closed_loop=True)
    pts_inner = np.column_stack([24.5 * np.cos(ths), np.zeros(96), z_gc + 24.5 * np.sin(ths)])
    inner_bezel = dg.sweep_3d_sculpted_arm(pts_inner, 1.8, 3.2, profile="cnc_hex", closed_loop=True)

    # 12 radial hour bridges + 8 proud chamfered watchmaker screw bosses around the outer bezel!
    hour_studs = []
    screw_bosses = []
    for k in range(12):
        ang = math.radians(k * 30.0)
        p0 = [23.0 * math.cos(ang), 0.0, z_gc + 23.0 * math.sin(ang)]
        p1 = [33.0 * math.cos(ang), 0.0, z_gc + 33.0 * math.sin(ang)]
        hour_studs.append(dg.sweep_3d_sculpted_arm(np.array([p0, 0.5*(np.array(p0)+np.array(p1)), p1]), 1.6, 2.8, profile="cnc_hex"))
        if k % 3 != 0:  # 8 non-cardinal dial positions get watchmaker slotted screw heads!
            sx, sz = 31.5 * math.cos(ang), z_gc + 31.5 * math.sin(ang)
            sc_head = mf.Manifold.cylinder(11.4, 2.4, 2.4, circular_segments=8).rotate([90.0, 0.0, 0.0]).translate([sx, 5.7, sz])
            screw_bosses.append(sc_head)

    bridge_x = mf.Manifold.cube([64.0, 3.2, 7.6], center=True).translate([0.0, 0.0, z_gc])
    bridge_z = mf.Manifold.cube([9.5, 5.2, 66.0], center=True).translate([0.0, 0.0, z_gc])
    main_gear = dg.build_involute_gear_xz(0.0, z_gc, module=1.50, n_teeth=18, half_thick_y=4.2, n_spokes=6, rim_width=2.5, hub_r=5.2)
    sat_r = dg.build_involute_gear_xz(20.4, z_gc, module=1.15, n_teeth=12, half_thick_y=3.4, n_spokes=4, rim_width=1.8, hub_r=3.2, phase_rad=0.26)
    axle_r = mf.Manifold.cylinder(11.4, 2.4, 2.4, circular_segments=8).rotate([90.0, 0.0, 0.0]).translate([20.4, 5.7, z_gc])
    hub_cap = dg.revolve_profile_rz([(0.0, -6.5), (5.0, -6.5), (6.4, -4.8), (6.4, 4.8), (5.0, 6.5), (0.0, 6.5)], segs=8).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])

    # Crisp Faceted Octagonal Winding-Crown Quillons w/ Knurled Gear Collar (kills chess-pawn blobs!)
    q_side = dg.revolve_profile_rz(
        [
            (0.0, 28.0), (5.4, 28.0), (7.2, 31.0), (4.6, 34.0), (4.6, 39.0),
            (8.2, 41.5), (8.2, 46.5), (5.2, 49.0), (2.2, 54.5), (0.0, 57.5),
        ],
        segs=8,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_gc])
    q_cog = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.25, n_teeth=14, z_bot=0.0, z_top=4.6, n_spokes=0, hollow_spokes=False, x_comp=1.0)
    q_cog_r = q_cog.rotate([0.0, 90.0, 0.0]).translate([41.6, 0.0, z_gc])

    ric_col = dg.revolve_profile_rz(
        [
            (0.0, 205.0), (14.2, 205.0), (16.5, 209.0), (16.5, 213.5),
            (12.2, 216.0), (14.0, 219.5), (10.8, 226.0), (0.0, 226.0),
        ],
        segs=8, scale_x=1.24, scale_y=0.80,
    )
    ric_cog = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.6, n_teeth=18, z_bot=0.0, z_top=4.6, n_spokes=0, hollow_spokes=False, x_comp=1.0)
    ric_cog = ric_cog.scale([1.14, 0.80, 1.0]).translate([0.0, 0.0, 209.0])

    guard = dg.batch_union([
        outer_bezel, inner_bezel, *hour_studs, *screw_bosses, bridge_x, bridge_z,
        main_gear, sat_r, dg.mirror_x(sat_r), axle_r, dg.mirror_x(axle_r),
        hub_cap, q_side, dg.mirror_x(q_side), q_cog_r, dg.mirror_x(q_cog_r), ric_col, ric_cog,
    ])

    z_bl0 = 216.0
    bl_len = 208.0

    def stiletto_prof(u: float):
        if u < 0.08:
            w = 16.4 * (1.0 - 0.08 * (u / 0.08))
        else:
            t = (u - 0.08) / 0.92
            w = 15.1 * (1.0 - 0.90 * (t ** 0.88))
        ht = 6.6 * (1.0 - 0.64 * (u ** 0.92))
        fw = 0.36 if (0.08 < u < 0.82) else 0.0
        fd = 0.36 * math.sin(math.pi * (u - 0.08) / 0.74) if (0.08 < u < 0.82) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, stiletto_prof, section_kind="hollow_ground", n_steps=104)
    port_cuts = []
    for zp, rp in ((232.0, 3.2), (244.0, 2.5)):
        ths_p = np.linspace(0.0, 2.0 * math.pi, 20, endpoint=False)
        poly_p = [(rp * math.cos(a), zp + rp * math.sin(a)) for a in ths_p]
        port_cuts.append(dg.make_beveled_xz_cutter(poly_p, half_depth_y=10.0, bevel_out=0.85, bevel_y=1.2))
    slot_cuts = dg.build_skeletonized_slot_cutters([
        (0.0, 255.0, 294.0, 2.5),
        (0.0, 302.0, 336.0, 1.9),
        (0.0, 344.0, 368.0, 1.3),
    ], half_depth_y=10.0, bevel_out=0.75)
    blade = dg.batch_diff(blade, [*port_cuts, slot_cuts])
    return dg.batch_union([pom, grip, r_bot, r_top, guard, blade])


def build_b4_abyssal_bone_r04() -> mf.Manifold:
    """
    R04 Upgrade for C07 Abyssal Bone & Coral:
      - Kills smooth bicycle-handle grip -> Articulated ANATOMICAL VERTEBRA & BRAIDED TENDON GRIP
        (sculpted vertebral bone rings + 6 braided longitudinal sinew/tendon cords wrapping the curved
        handle + recessed marrow pockets!)
      - Continuous flared ribbed bone crossguard & sacral pommel base (precursor before R05's full
        volumetric SDF `level_set` + `smax` + Taubin smooth organic morphogenesis leap!)
    """
    # Flared Sacral Bone-Crest Pommel (`Z = 0..44`) with ribbed organic flutes
    p_main = dg.sample_bezier_3d([4.0, 0.0, 44.0], [1.0, 0.0, 26.0], [-14.0, 0.0, 14.0], [-30.0, 0.0, 4.0], n=32)
    p_sub1 = dg.sample_bezier_3d([-4.0, 0.0, 26.0], [-12.0, 4.5, 14.0], [-15.0, 5.5, 6.0], [-17.0, 3.0, 0.0], n=24)
    p_sub2 = dg.sample_bezier_3d([3.0, 0.0, 34.0], [12.0, -2.5, 22.0], [19.0, -3.5, 14.0], [24.0, 0.0, 7.0], n=24)
    p_web = dg.sample_bezier_3d([-18.0, 0.0, 12.0], [-4.0, 0.0, 22.0], [8.0, 0.0, 24.0], [14.0, 0.0, 15.0], n=24)
    pom = dg.batch_union([
        dg.sweep_3d_sculpted_arm(p_main, np.linspace(12.5, 2.2, 32), np.linspace(10.0, 2.0, 32), profile="fluted_rib", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_sub1, np.linspace(6.8, 1.6, 24), np.linspace(5.8, 1.5, 24), profile="fluted_rib", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_sub2, np.linspace(6.4, 1.6, 24), np.linspace(5.2, 1.5, 24), profile="fluted_rib", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_web, np.linspace(4.5, 3.5, 24), np.linspace(4.2, 3.2, 24), profile="fluted_rib"),
    ])

    # Articulated Vertebral & Braided Tendon Grip (`Z = 36..158`)
    grip_c = dg.DaggerGripCarrier(
        36.0, 158.0, rx_mid=13.2, ry_mid=10.2, waist_pinch=0.14,
        curve_x_fn=lambda s: 6.5 * np.sin(math.pi * s) + 3.0 * (1.0 - s),
    )
    grip_core = grip_c.build_core_manifold(n_theta=80, n_z=68, flute_count=8, flute_depth=1.35, rib_count=5, rib_depth=1.2)
    # 6 braided longitudinal sinew/tendon cords undulating organically from pommel into guard!
    ts_t = np.linspace(0.0, 1.0, 72)
    zs_t = 38.0 + ts_t * 120.0
    tendons = []
    for k in range(6):
        th0 = 2.0 * math.pi * k / 6.0
        # Slight organic helical meander + swelling muscle-belly width!
        ths_k = th0 + 0.35 * np.sin(2.5 * math.pi * ts_t + k) + 0.55 * ts_t * (1.0 if k % 2 == 0 else -1.0)
        pts_k = grip_c.eval_xyz(ths_k, zs_t, 0.75 + 0.55 * np.sin(5.0 * math.pi * ts_t + k))
        hw_k = 2.1 + 0.75 * np.sin(5.0 * math.pi * ts_t + k)
        tendons.append(dg.sweep_3d_sculpted_arm(pts_k, hw_k, hw_k * 0.85, profile="fluted_rib", ref_normal=(0.0, 0.0, 1.0)))
    # 5 sculpted angled vertebral knuckle-collar rings wrapping around the tendon shaft!
    vert_rings = []
    for k in range(5):
        s = 0.14 + k * 0.18
        zk = 36.0 + s * 122.0
        th_v = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
        # Vertebral crest swells sharply at dorsal +X side (`cos(th) > 0`) and pinches at finger valleys!
        r_v = 1.0 + 3.8 * (np.maximum(0.0, np.cos(th_v)) ** 2.2) + 1.4 * np.abs(np.sin(th_v))
        z_v = zk + 2.8 * np.cos(th_v)
        pts_v = grip_c.eval_xyz(th_v, z_v, r_v)
        vert_rings.append(dg.sweep_3d_sculpted_arm(pts_v, 2.6, 2.4, profile="blade_fin", ref_normal=(0.0, 0.0, 1.0), closed_loop=True))

    # Fluted Branching Bone-Coral Guard + Grafting Tendrils
    c_up_main = dg.sample_bezier_3d([2.0, 0.0, 156.0], [22.0, 0.0, 162.0], [44.0, 0.0, 182.0], [52.0, 0.0, 218.0], n=32)
    c_up_fork = dg.sample_bezier_3d([28.0, 0.0, 170.0], [44.0, 2.0, 176.0], [58.0, 1.0, 188.0], [66.0, 0.0, 202.0], n=24)
    c_up_brace = dg.sample_bezier_3d([10.0, 0.0, 138.0], [23.0, 0.0, 148.0], [34.0, 0.0, 160.0], [38.0, 0.0, 175.0], n=20)
    c_dn_main = dg.sample_bezier_3d([-2.0, 0.0, 156.0], [-22.0, 0.0, 150.0], [-44.0, 0.0, 154.0], [-54.0, 0.0, 172.0], n=32)
    c_dn_hook = dg.sample_bezier_3d([-24.0, 0.0, 152.0], [-38.0, 0.0, 142.0], [-44.0, 0.0, 130.0], [-38.0, 0.0, 118.0], n=24)
    c_graft1 = dg.sample_bezier_3d([4.0, 7.2, 152.0], [14.0, 8.2, 176.0], [23.0, 6.2, 202.0], [28.0, 2.6, 228.0], n=28)
    c_graft2 = dg.sample_bezier_3d([-3.0, 7.2, 152.0], [-8.0, 7.8, 174.0], [-2.0, 5.5, 194.0], [6.0, 2.4, 212.0], n=24)

    graft_pos = dg.batch_union([
        dg.sweep_3d_sculpted_arm(c_graft1, np.linspace(5.4, 1.4, 28), np.linspace(4.2, 1.2, 28), profile="fluted_rib", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_graft2, np.linspace(4.4, 1.3, 24), np.linspace(3.6, 1.1, 24), profile="fluted_rib", taper_tip=True),
    ])
    guard = dg.batch_union([
        dg.sweep_3d_sculpted_arm(c_up_main, np.linspace(11.0, 2.2, 32), np.linspace(11.0, 2.4, 32), profile="fluted_rib", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_up_fork, np.linspace(6.4, 1.7, 24), np.linspace(6.0, 1.7, 24), profile="fluted_rib", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_up_brace, np.linspace(5.4, 2.4, 20), np.linspace(5.0, 2.2, 20), profile="fluted_rib"),
        dg.sweep_3d_sculpted_arm(c_dn_main, np.linspace(10.5, 2.2, 32), np.linspace(10.5, 2.2, 32), profile="fluted_rib", taper_tip=True),
        dg.sweep_3d_sculpted_arm(c_dn_hook, np.linspace(6.2, 1.7, 24), np.linspace(5.8, 1.6, 24), profile="fluted_rib", taper_tip=True),
        graft_pos, dg.mirror_y(graft_pos),
    ])

    z_bl0 = 156.0
    bl_len = 238.0

    def _cx_w(u: float) -> Tuple[float, float]:
        cx = 15.0 * math.sin(1.22 * math.pi * u) - 18.0 * (u ** 2.1)
        w = 22.0 * (1.0 - 0.89 * (u ** 1.28)) * (1.0 + 0.16 * math.sin(math.pi * u))
        return cx, w

    def abyssal_prof(u: float):
        cx, w = _cx_w(u)
        ht = 6.5 * (1.0 - 0.60 * (u ** 1.05))
        if 0.14 < u < 0.78:
            tf = (u - 0.14) / 0.64
            fw = 0.28 * (1.0 - 0.25 * tf)
            fd = 0.42 * (math.sin(math.pi * tf) ** 0.75)
        else:
            fw, fd = 0.0, 0.0
        return cx - w, cx + w, cx + 0.20 * w, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=112)
    thorns = []
    for idx, u_t in enumerate((0.18, 0.27, 0.36, 0.45, 0.54)):
        cx_t, w_t = _cx_w(u_t)
        z_t = z_bl0 + u_t * bl_len
        sc = 1.0 - 0.14 * idx
        x_root = cx_t + w_t * 0.72
        t_pts = dg.sample_bezier_3d(
            [x_root - 2.5, 0.0, z_t - 4.0 * sc], [x_root + 5.5 * sc, 0.0, z_t - 2.0 * sc],
            [x_root + 11.5 * sc, 0.0, z_t - 6.0 * sc], [x_root + 14.5 * sc, 0.0, z_t - 13.0 * sc], n=18,
        )
        thorns.append(dg.sweep_3d_sculpted_arm(t_pts, np.linspace(4.2 * sc, 0.9, 18), np.linspace(3.4 * sc, 0.8, 18), profile="blade_fin", taper_tip=True))

    fen_cuts = []
    for u_f, dz_f, hw_f in ((0.22, 13.0, 3.6), (0.35, 10.5, 2.7)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.10 * wf
        poly_f = [(xc, zf - dz_f), (xc + hw_f, zf - 0.25 * dz_f), (xc + hw_f * 0.75, zf + 0.45 * dz_f),
                  (xc, zf + dz_f), (xc - hw_f * 0.75, zf + 0.45 * dz_f), (xc - hw_f, zf - 0.25 * dz_f)]
        fen_cuts.append(dg.make_beveled_xz_cutter(poly_f, half_depth_y=12.0, bevel_out=1.0, bevel_y=1.4))

    blade = dg.batch_union([dg.batch_diff(blade, fen_cuts), *thorns])
    return dg.batch_union([pom, grip_core, *tendons, *vert_rings, guard, blade])


# ==============================================================================
# ROUND 05: HYBRID VOLUMETRIC ORGANIC SDF (`level_set` + `smax` + TAUBIN FAIRING)
# & ARTISANAL SURFACE MASTERY (Directly answers every single R04 visual critique!)
# ==============================================================================
def build_b1_cathedral_r05() -> mf.Manifold:
    """
    R05 Upgrade for C01 Cathedral Reliquary:
      - Sleekened 242mm hollow-ground cathedral blade (kills short squat spear look!)
      - Narrow, razor-slender Gothic pointed-lancet blade aperture (`hw=3.1mm`) seated inside a
        deep twin-ridged recessed fuller (kills wide bottle-opener cutout!)
      - Heavy multi-tiered Gothic Cathedral Vault Spire Pommel (beefy stepped corner flying
        buttresses + recessed pointed gables — kills spindly wire cage!)
      - Dramatic hourglass-waisted clustered-colonnette grip (`waist_pinch=0.24`)
      - 3-tier recessed Gothic arcade crossguard bridge (clean chamfered top cornice, ZERO spiky
        crenellations!) + enlarged multi-tier 8-petal rose window hub!
    """
    # 1. Heavy Multi-Tiered Gothic Reliquary Vault Spire Pommel (`Z = 0..56`, beefy masonry ribs!)
    pom_parts: list[mf.Manifold] = []
    # Stepped octagonal gothic cornice capital (`Z = 42..58`)
    pom_parts.append(
        dg.revolve_profile_rz(
            [
                (0.0, 41.0), (15.5, 41.0), (19.0, 44.5), (17.5, 47.5),
                (20.5, 50.5), (17.2, 53.5), (14.5, 58.0), (0.0, 58.0),
            ],
            segs=8, scale_x=1.08, scale_y=0.84,
        ).rotate([0.0, 0.0, 22.5])
    )
    # Recessed inner faceted reliquary spire core
    pom_parts.append(
        dg.revolve_profile_rz(
            [
                (0.0, 0.0), (1.8, 3.0), (7.8, 15.0), (10.5, 26.0),
                (9.2, 38.0), (14.0, 44.0), (0.0, 44.0),
            ],
            segs=8, scale_x=1.06, scale_y=0.84,
        ).rotate([0.0, 0.0, 22.5])
    )
    # 4 Heavy stepped cathedral flying-buttress ribs (thick forged masonry, NOT spindly wire!)
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        ang = math.radians(ang_deg)
        sx, sy = math.cos(ang), math.sin(ang)
        r_sc = 18.0 if abs(sx) > 0.5 else 14.2
        pts = dg.sample_bezier_3d(
            [sx * r_sc * 1.02, sy * r_sc * 1.02, 46.0],
            [sx * r_sc * 1.24, sy * r_sc * 1.24, 33.0],
            [sx * r_sc * 0.78, sy * r_sc * 0.78, 16.0],
            [sx * 2.4, sy * 2.4, 2.5],
            n=30,
        )
        pom_parts.append(
            dg.sweep_3d_sculpted_arm(
                pts, np.linspace(4.4, 2.0, 30), np.linspace(4.2, 1.8, 30),
                profile="gothic_keel", ref_normal=(-sy, sx, 0.0),
            )
        )
        # Stepped buttress pinnacle shoulder at u=0.35
        pin = dg.revolve_profile_rz([(0.0, 0.0), (3.8, 2.5), (3.2, 9.5), (0.0, 13.5)], segs=6)
        pom_parts.append(pin.rotate([0.0, 180.0, 0.0]).translate([sx * r_sc * 1.12, sy * r_sc * 1.12, 35.0]))
    # Steep Gothic pointed arch crown gables bridging all 4 buttress bays cleanly!
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        a0, a1, am = math.radians(ang_deg - 45.0), math.radians(ang_deg + 45.0), math.radians(ang_deg)
        p0 = [18.2 * math.cos(a0), 14.4 * math.sin(a0), 36.0]
        p1 = [18.2 * math.cos(a1), 14.4 * math.sin(a1), 36.0]
        pm = [15.5 * math.cos(am), 12.2 * math.sin(am), 24.0]
        arc1 = dg.sample_bezier_3d(p0, [0.5*(p0[0]+pm[0]), 0.5*(p0[1]+pm[1]), 34.0], pm, pm, n=14)
        arc2 = dg.sample_bezier_3d(p1, [0.5*(p1[0]+pm[0]), 0.5*(p1[1]+pm[1]), 34.0], pm, pm, n=14)
        pom_parts.append(dg.sweep_3d_sculpted_arm(arc1, 2.8, 2.6, profile="gothic_keel"))
        pom_parts.append(dg.sweep_3d_sculpted_arm(arc2, 2.8, 2.6, profile="gothic_keel"))
    pom_parts.append(dg.revolve_profile_rz([(0.0, 0.0), (3.8, 4.5), (2.4, 10.0), (0.0, 10.0)], segs=8))
    pom = dg.batch_union(pom_parts)

    # 2. Dramatic Hourglass-Waisted Gothic Clustered-Colonnette Grip (`Z = 54..166`)
    grip_c = dg.DaggerGripCarrier(
        54.0, 166.0, rx_mid=13.2, ry_mid=9.8, waist_pinch=0.0,
        rx_fn=lambda s: 13.0 + 3.6 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 9.8 + 2.8 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.30, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(59.0, 13.5, 16.4, 12.6, style="cathedral_stepped")
    r_bot = dg.build_oval_twisted_rope_ring(66.0, 15.2, 11.4, n_twists=16, strand_r=1.30)
    f_top = dg.build_oval_ferrule_collar(161.0, 14.0, 17.2, 13.2, style="cathedral_stepped")
    r_top = dg.build_oval_twisted_rope_ring(154.0, 15.6, 11.8, n_twists=16, strand_r=1.30)

    # 3. 3-Tier Recessed Architectural Gothic Bridge Crossguard (`Z_c = 178`, CLEAN cornice — zero spiky top teeth!)
    z_gc = 178.0
    # Outer architectural upper & lower stepped cornice rails
    u_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc + 11.5], [24.0, 0.0, z_gc + 11.5], [48.0, 0.0, z_gc + 13.5], [68.0, 0.0, z_gc + 16.5], n=34)
    l_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc - 10.5], [24.0, 0.0, z_gc - 9.0], [48.0, 0.0, z_gc - 5.5], [68.0, 0.0, z_gc + 1.0], n=34)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(4.0, 3.0, 34), np.linspace(9.4, 6.2, 34), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(4.0, 3.0, 34), np.linspace(9.4, 6.2, 34), profile="gothic_keel")

    # Tier-2 recessed stone arcade web (`Y = ±5.0 mm` recessed inside `±9.4 mm` outer cornice = real 3D architectural parallax!)
    wing_poly = [(15.0, z_gc - 10.0), (66.5, z_gc + 0.5), (66.5, z_gc + 16.0), (15.0, z_gc + 11.0)]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 10.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 5.0, 0.0])
    # Carve 3 deep pointed Gothic lancet arcade bays WITH proud intervening cathedral colonnette mullions!
    lancet_cuts = []
    mullions = []
    for xc, hw, zb, zt in ((27.5, 4.3, z_gc - 6.2, z_gc + 8.8), (41.0, 4.2, z_gc - 3.8, z_gc + 10.6), (54.0, 3.8, z_gc - 0.8, z_gc + 12.6)):
        h = zt - zb
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.44 * h), (xc + hw * 0.62, zb + 0.78 * h), (xc, zt),
            (xc - hw * 0.62, zb + 0.78 * h), (xc - hw, zb + 0.44 * h),
        ]
        lancet_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=12.0, bevel_out=1.0, bevel_y=2.2))
    # Proud vertical gothic colonnette piers separating the pierced lancets!
    for xm, zb_m, zt_m in ((34.2, z_gc - 8.0, z_gc + 11.5), (47.5, z_gc - 5.5, z_gc + 13.0), (60.8, z_gc - 2.0, z_gc + 15.0)):
        m_pts = np.array([[xm, 0.0, zb_m], [xm, 0.0, 0.5*(zb_m+zt_m)], [xm, 0.0, zt_m]])
        mullions.append(dg.sweep_3d_sculpted_arm(m_pts, 1.9, 6.8, profile="gothic_keel"))
    wing_web = dg.batch_union([dg.batch_diff(wing_web, lancet_cuts), *mullions])

    # Stepped buttress terminal cap + clean forged Gothic finial pinnacle (`X = 66..84`)
    end_cap = dg.revolve_profile_rz(
        [(0.0, 0.0), (8.6, 1.2), (8.8, 5.2), (5.5, 7.2), (9.0, 10.8), (3.4, 16.5), (0.0, 19.5)],
        segs=8, scale_x=0.82, scale_y=1.18,
    ).rotate([0.0, 90.0, 0.0]).translate([65.5, 0.0, z_gc + 8.8])
    wing_r = dg.batch_union([u_beam, l_beam, wing_web, end_cap])

    # Enlarged 3-tier Reliquary Rose-Window Hub (`R = 22.5 mm` octagonal stepped bezel!)
    hub_outer = dg.revolve_profile_rz(
        [(0.0, -12.0), (19.0, -12.0), (22.6, -8.5), (22.6, 8.5), (19.0, 12.0), (0.0, 12.0)],
        segs=8,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    # Carve deep circular recessed rose chamber (`Y = ±8.2..12.5`) so 8-petal rose floats in deep shadow!
    hub_recess = mf.Manifold.cylinder(4.8, 17.5, 16.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 12.6, z_gc])
    hub_shell = dg.batch_diff(hub_outer, [hub_recess, dg.mirror_y(hub_recess)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=17.0, z_t1=5.2, z_t2=3.7, z_t3=2.6)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=6.8, mirror_both_sides=True)
    hub_core = dg.batch_union([hub_shell, rose_bilat])

    # Stepped Gothic Ricasso Bolster + Sleek Swept Parrying Spurs
    langet = dg.revolve_profile_rz(
        [(0.0, 190.0), (19.0, 190.0), (15.5, 200.0), (9.5, 211.0), (0.0, 217.0)],
        segs=8, scale_x=1.18, scale_y=0.56,
    )
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, langet])

    # 4. Sleek 238mm Hollow-Ground Diamond Cathedral Blade w/ RAZOR-SLENDER Gothic Lancet Window!
    z_bl0 = 192.0
    bl_len = 238.0

    def blade_prof(u: float):
        if u < 0.09:
            w = 15.6 + 1.2 * (u / 0.09)
        elif u < 0.13:
            t = (u - 0.09) / 0.04
            w = 16.8 + 5.6 * (t * t * (3.0 - 2.0 * t))
        else:
            t = (u - 0.13) / 0.87
            # Sleek tapered dagger silhouette (stays refined and lethal!)
            w = 22.4 * (1.0 - 0.91 * (t ** 1.18))
        ht = 6.8 * (1.0 - 0.65 * (u ** 1.05))
        if 0.10 < u < 0.80:
            tf = (u - 0.10) / 0.70
            fw = 0.28 * (1.0 - 0.25 * tf)
            fd = 0.44 * (math.sin(math.pi * tf) ** 0.65)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=116)
    # Slender needle-pointed Gothic lancet cutout (`half_w = 3.1 mm`, tall `50 mm`!) + tiny upper trefoil diamond!
    lancet_poly = [
        (0.0, 222.0), (2.9, 228.0), (3.1, 258.0), (2.2, 267.0), (0.0, 274.0),
        (-2.2, 267.0), (-3.1, 258.0), (-2.9, 228.0),
    ]
    win_cut = dg.make_beveled_xz_cutter(lancet_poly, half_depth_y=12.0, bevel_out=1.15, bevel_y=1.6)
    oc_poly = [(0.0, 280.0), (2.4, 286.5), (0.0, 293.0), (-2.4, 286.5)]
    oc_cut = dg.make_beveled_xz_cutter(oc_poly, half_depth_y=12.0, bevel_out=0.95, bevel_y=1.4)
    blade = dg.batch_diff(blade, [win_cut, oc_cut])
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b2_norse_seax_r05() -> mf.Manifold:
    """
    R05 Upgrade for C03 Norse Runic Seax:
      - VOLUMETRIC SDF + TAUBIN CUSHIONED 5-LOBE PETERSEN VIKING POMMEL (thick, rounded,
        cast-bronze warrior lobes separated by twisted silver divider wires — ZERO sharp gear teeth!)
      - Graceful arched Viking bronze boat-guard inlaid with 3D NORSE OVER-UNDER KNOTWORK RIBBONS
        spanning BOTH quillon arms + proud central Triquetra medallion!
      - Fitted sculpted forged bronze clamping ferrules framing the 3D Darboux basket-weave grip!
      - +15% WIDER heavy broken-back Norse Seax blade w/ crisp bevel ridge, deeper recessed runic
        fuller track, bold V-chiseled Elder Futhark runes, & rich hand-forged hammer-peen spine flat!
    """
    # 1. Volumetric SDF + Taubin Cushioned Cast-Bronze Petersen 5-Lobe Viking Pommel (`Z = 0..42`)
    # Build 5 overlapping soft-blended capsule-domes + arched lower boat-bar via `smax` SDF!
    pom_curves = [
        # Arched lower pommel boat bar (`Z ~ 33..37`)
        (dg.sample_bezier_3d([-30.0, 0.0, 35.0], [-14.0, 0.0, 30.0], [14.0, 0.0, 30.0], [30.0, 0.0, 35.0], 18), np.full(18, 6.2)),
        # Central tall cushioned lobe (`X=0, Z=8..31`)
        (np.array([[0.0, 0.0, 8.5], [0.0, 0.0, 19.0], [0.0, 0.0, 30.5]]), np.array([8.8, 10.2, 9.6])),
        # Twin mid shoulder lobes (`X=±14.5, Z=13.5..31`)
        (np.array([[14.5, 0.0, 13.5], [13.8, 0.0, 22.0], [13.0, 0.0, 31.0]]), np.array([7.0, 8.2, 7.6])),
        (np.array([[-14.5, 0.0, 13.5], [-13.8, 0.0, 22.0], [-13.0, 0.0, 31.0]]), np.array([7.0, 8.2, 7.6])),
        # Twin outer cheek ear lobes (`X=±25.5, Z=21..33`)
        (np.array([[25.5, 0.0, 21.5], [24.2, 0.0, 28.0], [23.0, 0.0, 33.5]]), np.array([5.6, 6.5, 6.2])),
        (np.array([[-25.5, 0.0, 21.5], [-24.2, 0.0, 28.0], [-23.0, 0.0, 33.5]]), np.array([5.6, 6.5, 6.2])),
    ]
    pom_sdf = dg.build_smax_organic_skeleton(
        pom_curves, blend_k=3.2, flute_amp=0.0, edge_length=1.10, taubin_steps=12, max_tris=45_000
    ).scale([1.0, 0.86, 1.0])
    # Crisp forged silver/bronze wire dividers seated cleanly in the valleys between the cushioned lobes!
    pom_wires = []
    for x_sep, z_low in ((8.8, 11.5), (20.2, 18.5)):
        pts_w = dg.sample_bezier_3d(
            [x_sep, -9.2, 31.0], [x_sep + 0.5, 0.0, z_low], [x_sep + 0.5, 0.0, z_low], [x_sep, +9.2, 31.0], n=22
        )
        w = dg.sweep_3d_sculpted_arm(pts_w, 1.35, 1.35, profile="round", ref_normal=(1.0, 0.0, 0.0))
        pom_wires.extend([w, dg.mirror_x(w)])
    pom_neck = dg.revolve_profile_rz([(0.0, 30.0), (17.0, 30.0), (15.5, 42.0), (0.0, 42.0)], segs=48, scale_x=1.18, scale_y=0.76)
    pom = dg.batch_union([pom_sdf, *pom_wires, pom_neck])

    # 2. Ergonomic Oval Darboux Over-Under Norse Knotwork Grip + Sleek Fitted Bronze Ferrules (`Z = 39..154`)
    grip_c = dg.DaggerGripCarrier(39.0, 154.0, rx_mid=15.6, ry_mid=11.0, waist_pinch=0.13)
    grip_core = grip_c.build_core_manifold(n_theta=80, n_z=48)
    grip_plait = dg.build_oval_darboux_plait_grip(
        grip_c, n_pairs=4, turns=1.18, width_mm=5.4, thk_mm=2.55, weave_amp_mm=1.08,
        profile="double_grooved", z_margin=7.5,
    )
    # Sleek fitted bronze clamping ferrules + 1 crisp twisted rope trim each (kills cluttered stacked rings!)
    f_bot = dg.revolve_profile_rz(
        [(0.0, 38.0), (18.4, 38.0), (17.8, 43.0), (16.4, 47.5), (0.0, 47.5)],
        segs=64, scale_x=1.06, scale_y=0.76,
    )
    r_bot = dg.build_oval_twisted_rope_ring(47.2, 16.5, 11.8, n_twists=20, strand_r=1.35)
    f_top = dg.revolve_profile_rz(
        [(0.0, 146.0), (16.8, 146.0), (18.6, 151.0), (19.6, 157.0), (0.0, 157.0)],
        segs=64, scale_x=1.06, scale_y=0.76,
    )
    r_top = dg.build_oval_twisted_rope_ring(146.2, 16.9, 12.1, n_twists=20, strand_r=1.35)

    # 3. Gracefully Arched Viking Bronze Guard INLAID WITH 3D NORSE KNOTWORK ON BOTH QUILLONS!
    z_gc = 161.0
    pts_g = dg.sample_bezier_3d([0.0, 0.0, z_gc], [18.0, 0.0, z_gc + 1.5], [38.0, 0.0, z_gc + 6.0], [51.0, 0.0, z_gc + 12.0], n=36)
    ts = np.linspace(0.0, 1.0, 36)
    hw_g = 11.5 * (1.0 - 0.34 * (ts ** 1.15))
    hh_g = 13.8 * (1.0 - 0.30 * (ts ** 1.10))
    g_arm = dg.sweep_3d_sculpted_arm(pts_g, hw_g, hh_g, profile="forged_octagonal", taper_tip=False)
    g_cap = dg.revolve_profile_rz([(0.0, 0.0), (8.2, 0.0), (6.5, 4.0), (0.0, 4.8)], segs=8, scale_x=0.82, scale_y=1.18).rotate([0.0, 72.0, 0.0]).translate([50.5, 0.0, z_gc + 12.0])

    # Sculpted twin-strand Jellinge figure-8 Norse braid proud along BOTH faces (±Y) of each quillon arm!
    q_us = np.linspace(0.28, 0.90, 44)
    q_pts_mid = np.array([np.interp(q_us, ts, pts_g[:, c]) for c in range(3)]).T
    q_braids = []
    for ph in (0.0, math.pi):
        # Sinusoidal over-under braid riding across the front face (+Y) of the right quillon!
        z_osc = 3.2 * np.sin(3.0 * math.pi * (q_us - 0.28) / 0.62 + ph)
        y_osc = 10.6 * (1.0 - 0.26 * q_us) + 1.35 * np.cos(3.0 * math.pi * (q_us - 0.28) / 0.62 + ph)
        b_pts = np.column_stack([q_pts_mid[:, 0], y_osc, q_pts_mid[:, 2] + z_osc])
        b_r = dg.sweep_3d_sculpted_arm(b_pts, 1.45, 1.35, profile="forged_octagonal", ref_normal=(0.0, 1.0, 0.0))
        q_braids.append(dg.mirror_xy_quad(b_r))

    hub_shield = dg.revolve_profile_rz(
        [(0.0, -15.4), (16.4, -15.4), (19.6, -12.0), (19.6, 12.0), (16.4, 15.4), (0.0, 15.4)],
        segs=8, scale_x=1.14, scale_y=0.92,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc + 1.5])
    triq_flat = nk.make_over_under_triquetra_flat(
        cx=0.0, cy=0.0, radius=12.6, z_mid=2.5, z_amp=1.08, half_w=1.58, half_thick=1.28, include_ring=True
    )
    triq_bilat = dg.orient_xy_relief_to_xz_bilateral(triq_flat, 0.0, z_gc + 1.5, y_offset=13.2, mirror_both_sides=True)
    blade_seat = mf.Manifold.cube([41.0, 16.5, 10.0], center=True).translate([1.5, 0.0, z_gc + 9.5])
    guard = dg.batch_union([g_arm, g_cap, dg.mirror_x(g_arm), dg.mirror_x(g_cap), *q_braids, hub_shield, triq_bilat, blade_seat])

    # 4. +15% WIDER Heavy Broken-Back Norse Seax Blade (`Z = 166..396`) w/ Deep Runic Fuller & Hammered Spine!
    z_bl0 = 166.0
    bl_len = 230.0

    def seax_prof(u: float):
        if u < 0.08:
            x_cut = -14.2 if u < 0.045 else (-14.2 - 7.2 * ((u - 0.045) / 0.035) ** 2.2)
        elif u <= 0.62:
            t = (u - 0.08) / 0.54
            x_cut = -21.4 + 2.6 * (t ** 1.55)
        else:
            t = (u - 0.62) / 0.38
            x_cut = -18.8 + 20.6 * (t ** 1.36)
        if u <= 0.62:
            x_sp = 18.2 + 4.4 * (u / 0.62)
        else:
            t = (u - 0.62) / 0.38
            x_sp = 22.6 * (1.0 - t) + (x_cut + 2.2) * t
        x_ridge = x_sp - 0.38 * (x_sp - x_cut)
        ht = 6.6 * (1.0 - 0.50 * (u ** 1.25))
        if 0.08 < u < 0.61:
            tf = (u - 0.08) / 0.53
            fw = 0.26
            fd = 0.36 * (math.sin(math.pi * tf) ** 0.38)
        else:
            fw, fd = 0.0, 0.0
        return x_cut, x_sp, x_ridge, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, seax_prof, section_kind="single_edge_seax", n_steps=116)
    runes_cut = dg.build_chiseled_rune_column_xz(
        runes=["FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "ALGIZ", "TIWAZ", "BERKANO", "OTHALA"],
        x_fn=lambda z: 4.4 + 3.0 * max(0.0, min(1.0, (z - z_bl0) / bl_len)),
        z_start=z_bl0 + 25.0, z_end=z_bl0 + 135.0,
        y_surf_fn=lambda z: 6.6 * (1.0 - 0.50 * (max(0.0, min(1.0, (z - z_bl0) / bl_len)) ** 1.25)) * 0.78,
        rune_h=9.4, rune_w=5.6, stroke_r=0.78, depth_y=1.35, mode="engrave",
    )
    dimples_cut = dg.build_hammered_forge_dimples_xz(
        z_start=z_bl0 + 16.0, z_end=z_bl0 + 146.0,
        x_min_fn=lambda z: 10.6 + 2.8 * ((z - z_bl0) / bl_len),
        x_max_fn=lambda z: 17.5 + 3.8 * ((z - z_bl0) / bl_len),
        y_surf_fn=lambda z: 6.6 * (1.0 - 0.50 * (((z - z_bl0) / bl_len) ** 1.25)),
        n_rows=28, n_cols=3, dimple_r=4.2, dimple_depth=0.62, seed=105,
    )
    notches = []
    for zn in (z_bl0 + 16.0, z_bl0 + 22.0, z_bl0 + 28.0, z_bl0 + 140.0, z_bl0 + 146.0):
        u = (zn - z_bl0) / bl_len
        x_sp = 18.2 + 4.4 * min(1.0, u / 0.62)
        notches.append(mf.Manifold.cylinder(16.0, 1.9, 1.9, circular_segments=12).rotate([90.0, 0.0, 0.0]).translate([x_sp + 0.4, 8.0, zn]))
    blade = dg.batch_diff(blade, [runes_cut, dimples_cut, *notches])
    return dg.batch_union([pom, grip_core, grip_plait, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b3_clockwork_stiletto_r05() -> mf.Manifold:
    """
    R05 Upgrade for C05 Clockwork Astrolabe Stiletto:
      - Kills barber-pole coil grip -> PILLOWED LEATHER BARREL GRIP BOUND BY FLAT CHAMFERED
        DIAGONAL BRASS STRAPS studded with crisp miniature domed brass rivets!
      - Precision-thinned haute-horology armillary sphere rings + sleeker winding-crown finials!
      - Fuller, crisp-faceted hollow-ground stiletto blade w/ STEPPED MACHINED FULLER CHANNEL
        framing the circular lightening ports & skeletonized spine slots!
      - First-stage layered horology bridge plate + jewel chatons inside the astrolabe ring!
    """
    from cosplaydad.cad.libs.celtic_knotwork_weave import sweep_darboux_celtic_ribbon

    # 1. Refined Precision Armillary Sphere Pommel (sleeker rings!)
    pom = dg.build_armillary_sphere_pommel(z_center=25.0, outer_r=19.0, z_neck_top=52.0)

    # 2. Pillowed Leather Barrel Grip Bound by FLAT Chamfered Diagonal Brass Straps + Micro-Rivets!
    grip_c = dg.DaggerGripCarrier(50.0, 160.0, rx_mid=13.8, ry_mid=12.4, waist_pinch=0.14)
    # Soft pillowed leather core between straps
    grip_core = grip_c.build_core_manifold(n_theta=88, n_z=64)
    # Flat-faced `beveled_bar` diagonal brass retaining straps (ZERO bulbous barber-pole coils!)
    ts_s = np.linspace(0.0, 1.0, 110)
    zs_s = 58.0 + ts_s * 94.0
    env_s = np.minimum(1.0, np.minimum(ts_s, 1.0 - ts_s) / 0.05)
    straps = []
    rivets = []
    for k in range(2):
        ph = math.pi * k
        us_k = ph + 2.0 * math.pi * 2.5 * ts_s
        pts_uvz = np.column_stack([us_k, zs_s, 0.30 * env_s])
        straps.append(
            sweep_darboux_celtic_ribbon(
                pts_uvz, grip_c, width_mm=4.4, thk_mm=1.55, profile="stitched_brigandine", closed=False, n_profile=20
            )
        )
        # Miniature domed brass rivets seated cleanly along the diagonal brass strap!
        for t_r in np.linspace(0.08, 0.92, 11):
            ur = ph + 2.0 * math.pi * 2.5 * t_r
            zr = 58.0 + t_r * 94.0
            p_r = grip_c.eval_xyz(np.array([ur]), np.array([zr]), 1.05)[0]
            rivets.append(mf.Manifold.sphere(1.05, circular_segments=10).translate(p_r.tolist()))

    # Precision-machined Breguet watchmaker collars w/ micro-rivet rings at BOTH ends!
    collars = []
    for zc, hh in ((55.0, 11.0), (155.0, 11.5)):
        rx, ry, _ = grip_c.radii_and_cx(np.array([zc]))
        rx0, ry0 = float(rx[0]) + 0.8, float(ry[0]) + 0.8
        collars.append(dg.build_oval_ferrule_collar(zc, hh, rx0, ry0, style="cnc_chamfer"))
        for j in range(14):
            a = 2.0 * math.pi * j / 14.0
            collars.append(mf.Manifold.sphere(1.15, circular_segments=10).translate([rx0 * 1.13 * math.cos(a), ry0 * 1.13 * math.sin(a), zc]))

    # 3. Layered Horology Astrolabe Guard (`Z_c = 179`, crisp multi-Z watch bridges & jewel chatons!)
    z_gc = 179.0
    ths = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    pts_outer = np.column_stack([32.0 * np.cos(ths), np.zeros(96), z_gc + 32.0 * np.sin(ths)])
    outer_bezel = dg.sweep_3d_sculpted_arm(pts_outer, 3.2, 4.8, profile="cnc_hex", closed_loop=True)
    pts_inner = np.column_stack([25.2 * np.cos(ths), np.zeros(96), z_gc + 25.2 * np.sin(ths)])
    inner_bezel = dg.sweep_3d_sculpted_arm(pts_inner, 1.5, 3.0, profile="cnc_hex", closed_loop=True)

    hour_studs = []
    screw_bosses = []
    for k in range(12):
        ang = math.radians(k * 30.0)
        p0 = [23.8 * math.cos(ang), 0.0, z_gc + 23.8 * math.sin(ang)]
        p1 = [33.2 * math.cos(ang), 0.0, z_gc + 33.2 * math.sin(ang)]
        hour_studs.append(dg.sweep_3d_sculpted_arm(np.array([p0, 0.5*(np.array(p0)+np.array(p1)), p1]), 1.4, 2.6, profile="cnc_hex"))
        if k % 3 != 0:
            sx, sz = 32.0 * math.cos(ang), z_gc + 32.0 * math.sin(ang)
            screw_bosses.append(mf.Manifold.cylinder(11.0, 2.1, 2.1, circular_segments=8).rotate([90.0, 0.0, 0.0]).translate([sx, 5.5, sz]))

    # Offset multi-Z parallax inside the astrolabe:
    # Layer 0 (center Y=±1.8): recessed main planetary gear (`teeth=20`)
    # Layer 1 (Y=±3.8): proud twin meshing satellite pinions + co-axial central pinion
    # Layer 2 (Y=±5.6): sculpted curved Swiss watchmaker bridge bar spanning X=-30..+30 w/ raised jewel chatons!
    main_gear = dg.build_involute_gear_xz(0.0, z_gc, module=1.42, n_teeth=20, half_thick_y=2.6, n_spokes=6, rim_width=2.3, hub_r=4.6)
    coax_pinion = dg.build_involute_gear_xz(0.0, z_gc, module=1.10, n_teeth=12, half_thick_y=4.4, n_spokes=0, rim_width=1.8, hub_r=4.0)
    sat_r = dg.build_involute_gear_xz(20.6, z_gc, module=1.08, n_teeth=12, half_thick_y=3.8, n_spokes=4, rim_width=1.6, hub_r=3.0, phase_rad=0.25)

    # Sculpted curved Swiss balance bridge sweeping proudly OVER the gear plane on BOTH ±Y faces!
    br_pts = dg.sample_bezier_3d([-31.0, 5.2, z_gc], [-14.0, 5.8, z_gc + 6.5], [14.0, 5.8, z_gc - 6.5], [31.0, 5.2, z_gc], n=32)
    br_arm = dg.sweep_3d_sculpted_arm(br_pts, np.linspace(2.6, 2.6, 32), np.linspace(1.6, 1.6, 32), profile="cnc_hex")
    # Vertical structural axle spine behind gears tying grip -> hub -> ricasso cleanly
    spine_z = mf.Manifold.cube([8.6, 3.8, 68.0], center=True).translate([0.0, 0.0, z_gc])
    bridge_x_back = mf.Manifold.cube([64.0, 2.2, 6.0], center=True).translate([0.0, 0.0, z_gc])
    # Raised jewel chaton bearing caps at hub & satellite centers!
    chaton_c = dg.revolve_profile_rz([(0.0, -7.2), (4.6, -7.2), (6.0, -5.2), (6.0, 5.2), (4.6, 7.2), (0.0, 7.2)], segs=24).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])
    chaton_s = dg.revolve_profile_rz([(0.0, -6.2), (2.4, -6.2), (3.4, -4.6), (3.4, 4.6), (2.4, 6.2), (0.0, 6.2)], segs=16).rotate([90.0, 0.0, 0.0]).translate([20.6, 0.0, z_gc])

    # Sleeker CNC Faceted Winding-Crown Quillons
    q_side = dg.revolve_profile_rz(
        [
            (0.0, 29.0), (4.6, 29.0), (6.2, 32.0), (3.8, 35.0), (3.8, 41.0),
            (6.8, 43.0), (6.8, 47.0), (4.2, 49.5), (1.8, 55.0), (0.0, 58.0),
        ],
        segs=8,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_gc])
    q_cog = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.15, n_teeth=14, z_bot=0.0, z_top=4.0, n_spokes=0, hollow_spokes=False, x_comp=1.0)
    q_cog_r = q_cog.rotate([0.0, 90.0, 0.0]).translate([43.0, 0.0, z_gc])

    ric_col = dg.revolve_profile_rz(
        [
            (0.0, 206.0), (14.4, 206.0), (16.8, 210.0), (16.8, 214.0),
            (12.6, 216.5), (14.4, 220.0), (11.5, 227.0), (0.0, 227.0),
        ],
        segs=8, scale_x=1.24, scale_y=0.78,
    )
    ric_cog = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.6, n_teeth=18, z_bot=0.0, z_top=4.6, n_spokes=0, hollow_spokes=False, x_comp=1.0)
    ric_cog = ric_cog.scale([1.15, 0.78, 1.0]).translate([0.0, 0.0, 210.0])

    guard = dg.batch_union([
        outer_bezel, inner_bezel, *hour_studs, *screw_bosses,
        spine_z, bridge_x_back, main_gear, coax_pinion, sat_r, dg.mirror_x(sat_r),
        br_arm, dg.mirror_y(br_arm), chaton_c, chaton_s, dg.mirror_x(chaton_s),
        q_side, dg.mirror_x(q_side), q_cog_r, dg.mirror_x(q_cog_r), ric_col, ric_cog,
    ])

    # 4. Fuller Hollow-Ground Stiletto Blade w/ Stepped Machined Fuller Channel Framing Ports & Slots!
    z_bl0 = 216.0
    bl_len = 212.0

    def stiletto_prof(u: float):
        if u < 0.08:
            w = 18.2 * (1.0 - 0.06 * (u / 0.08))
        else:
            t = (u - 0.08) / 0.92
            w = 17.1 * (1.0 - 0.90 * (t ** 1.06))
        ht = 6.8 * (1.0 - 0.64 * (u ** 0.95))
        # Crisp stepped recessed machined channel down the center framing ALL ports & slots!
        if 0.06 < u < 0.84:
            tf = (u - 0.06) / 0.78
            fw = 0.42 * (1.0 - 0.25 * tf)
            fd = 0.40 * (math.sin(math.pi * tf) ** 0.40)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, stiletto_prof, section_kind="hex_fuller", n_steps=112)
    port_cuts = []
    for zp, rp in ((234.0, 3.3), (247.0, 2.7), (258.0, 2.1)):
        ths_p = np.linspace(0.0, 2.0 * math.pi, 22, endpoint=False)
        poly_p = [(rp * math.cos(a), zp + rp * math.sin(a)) for a in ths_p]
        port_cuts.append(dg.make_beveled_xz_cutter(poly_p, half_depth_y=10.0, bevel_out=0.85, bevel_y=1.2))
    slot_cuts = dg.build_skeletonized_slot_cutters([
        (0.0, 267.0, 306.0, 2.4),
        (0.0, 314.0, 348.0, 1.8),
        (0.0, 356.0, 380.0, 1.25),
    ], half_depth_y=10.0, bevel_out=0.75)
    blade = dg.batch_diff(blade, [*port_cuts, slot_cuts])
    return dg.batch_union([pom, grip_core, *straps, *rivets, *collars, guard, blade])


def build_b4_abyssal_bone_r05() -> mf.Manifold:
    """
    R05 MASSIVE BREAKTHROUGH for C07 Abyssal Bone & Coral:
      - COMPLETE VOLUMETRIC ORGANIC MORPHOGENESIS (`level_set` + `smax(k=6.8 mm)` webbed cartilage
        fillets + 16 trabecular bone-lace fenestration pores via `smin` + osteo-striation texture +
        16-step Taubin fairing!) covering the ENTIRE Pommel + Vertebral Grip + Knuckle-Bone Antler
        Crossguard + Ossified Ricasso Clasping Talons!
      - ZERO intersecting CSG tubes, ZERO plastic C-rings, ZERO hard collar breaks!
      - TWO-STAGE FAIR-THEN-UNION LAW: Razor-sharp faceted hollow-ground curved claw blade with
        deep swept bone-fuller ridges & irregular swept predatory dorsal spines unioned cleanly into
        the Taubin-faired calcified bone talons!
    """
    # 1. Construct the Continuous 3D Organic Bone-Coral Skeleton Curves + Variable Radii!
    curves = []

    # (a) Curved Anatomical Vertebral Spine Shaft (`Z = 28..162`) with bulbous condyles & pinched waists!
    s_g = np.linspace(0.0, 1.0, 44)
    z_g = 28.0 + s_g * 134.0
    cx_g = 7.5 * np.sin(math.pi * s_g) + 3.5 * (1.0 - s_g)
    # 5 anatomical vertebral condyle swells + pinched finger waists!
    r_g = 9.2 + 2.4 * np.cos(10.0 * math.pi * s_g) + 2.5 * ((2.0 * s_g - 1.0) ** 2)
    curves.append((np.column_stack([cx_g, np.zeros_like(z_g), z_g]), r_g))

    # (b) Asymmetric Vertebral Spinous Knuckles protruding off dorsal (+X) curve!
    for k in range(5):
        sk = 0.14 + k * 0.18
        zk = 28.0 + sk * 134.0
        cxk = 7.5 * math.sin(math.pi * sk) + 3.5 * (1.0 - sk)
        kp = dg.sample_bezier_3d([cxk + 4.0, 0.0, zk - 3.0], [cxk + 12.0, 0.0, zk], [cxk + 16.0, 0.0, zk + 4.0], [cxk + 11.5, 0.0, zk + 8.0], 8)
        curves.append((kp, np.linspace(4.4, 2.0, 8)))

    # (c) Flared Backward-Swept Multi-Prong Sacral Root-Tendril Pommel (`Z = 0..42`)
    p_m = dg.sample_bezier_3d([4.0, 0.0, 40.0], [0.0, 0.0, 24.0], [-15.0, 0.0, 12.0], [-33.0, 0.0, 3.0], 14)
    p_s1 = dg.sample_bezier_3d([-5.0, 0.0, 22.0], [-12.0, 4.2, 13.0], [-15.0, 4.5, 5.5], [-18.0, 2.0, 0.5], 10)
    p_s2 = dg.sample_bezier_3d([3.0, 0.0, 32.0], [13.0, -2.5, 22.0], [20.0, -3.0, 14.0], [26.0, 0.0, 6.5], 10)
    p_b1 = dg.sample_bezier_3d([-16.0, 0.0, 14.0], [-4.0, 0.0, 26.0], [8.0, 0.0, 27.0], [16.0, 0.0, 18.0], 10)
    curves.extend([
        (p_m, np.linspace(9.5, 2.2, 14)),
        (p_s1, np.linspace(5.5, 1.8, 10)),
        (p_s2, np.linspace(5.8, 1.9, 10)),
        (p_b1, np.linspace(4.8, 4.0, 10)),
    ])

    # (d) Thick Gnarled Asymmetric Antler-Coral Crossguard Mass (`Z = 142..226`, sweeping higher on +X spine side!)
    g_up1 = dg.sample_bezier_3d([2.0, 0.0, 158.0], [22.0, 0.0, 162.0], [45.0, 0.0, 184.0], [54.0, 0.0, 224.0], 16)
    g_up2 = dg.sample_bezier_3d([24.0, 0.0, 168.0], [42.0, 2.0, 175.0], [58.0, 1.0, 188.0], [68.0, 0.0, 206.0], 12)
    g_up3 = dg.sample_bezier_3d([8.0, 0.0, 138.0], [24.0, 0.0, 148.0], [36.0, 0.0, 162.0], [42.0, 0.0, 180.0], 12)
    g_up4 = dg.sample_bezier_3d([16.0, 0.0, 172.0], [30.0, 0.0, 188.0], [38.0, 0.0, 204.0], [46.0, 0.0, 214.0], 10)
    g_dn1 = dg.sample_bezier_3d([-2.0, 0.0, 158.0], [-22.0, 0.0, 152.0], [-44.0, 0.0, 156.0], [-56.0, 0.0, 176.0], 16)
    g_dn2 = dg.sample_bezier_3d([-22.0, 0.0, 154.0], [-36.0, 0.0, 144.0], [-44.0, 0.0, 132.0], [-40.0, 0.0, 118.0], 12)
    g_dn3 = dg.sample_bezier_3d([-12.0, 0.0, 142.0], [-26.0, 0.0, 146.0], [-36.0, 0.0, 154.0], [-44.0, 0.0, 162.0], 10)
    # Thick thoracic ribcage central hub wrapping ricasso
    g_hub = np.array([[-12.0, 0.0, 160.0], [0.0, 0.0, 164.0], [14.0, 0.0, 168.0]])
    curves.extend([
        (g_up1, np.linspace(11.5, 2.4, 16)),
        (g_up2, np.linspace(7.2, 2.0, 12)),
        (g_up3, np.linspace(6.5, 4.2, 12)),
        (g_up4, np.linspace(5.4, 2.8, 10)),
        (g_dn1, np.linspace(10.8, 2.4, 16)),
        (g_dn2, np.linspace(6.8, 2.0, 12)),
        (g_dn3, np.linspace(5.8, 3.8, 10)),
        (g_hub, np.array([10.5, 12.2, 10.8])),
    ])

    # (e) Creeping Ossified Coral-Root Talons Clasping BOTH Cheeks (±Y) of the Lower Blade Forte (`Z = 158..236`)!
    for sy in (+1.0, -1.0):
        cl1 = dg.sample_bezier_3d([5.0, sy * 6.5, 158.0], [16.0, sy * 7.5, 180.0], [26.0, sy * 5.8, 206.0], [31.0, sy * 2.2, 234.0], 12)
        cl2 = dg.sample_bezier_3d([-4.0, sy * 6.5, 158.0], [-10.0, sy * 7.0, 178.0], [-4.0, sy * 4.8, 196.0], [5.0, sy * 2.0, 214.0], 10)
        curves.append((cl1, np.linspace(5.4, 1.7, 12)))
        curves.append((cl2, np.linspace(4.6, 1.6, 10)))

    # (f) Organic Trabecular Bone-Lace Fenestration Pores carved smoothly through the webbed guard & grip recesses!
    pores = [
        # Through-pierced coral/bone windows in the thick webbed guard wings!
        (24.0, 0.0, 162.0, 4.6, 16.0, 5.4),
        (36.0, 0.0, 176.0, 3.8, 16.0, 4.8),
        (28.0, 0.0, 186.0, 3.4, 16.0, 4.4),
        (-24.0, 0.0, 152.0, 4.2, 16.0, 4.8),
        (-34.0, 0.0, 146.0, 3.4, 16.0, 4.2),
        # Subtle recessed marrow cavities along front/back sides of grip (`±Y`)!
        (5.5, 10.2, 72.0, 3.4, 3.8, 6.2),
        (5.5, -10.2, 72.0, 3.4, 3.8, 6.2),
        (7.2, 10.0, 108.0, 3.4, 3.8, 6.4),
        (7.2, -10.0, 108.0, 3.4, 3.8, 6.4),
        # Sacral pommel fenestration pore
        (-4.0, 0.0, 22.0, 3.6, 14.0, 4.2),
    ]

    organic_hilt = dg.build_smax_organic_skeleton(
        curves, blend_k=6.8, pores_xyzr=pores, pore_k=2.0,
        flute_amp=0.52, flute_freq=0.42, edge_length=1.22, taubin_steps=16, max_tris=130_000,
    )

    # 2. Razor-Crisp Faceted Curved Claw/Scimitar Blade (`Z = 158..398`) — Fair-Then-Union Law!
    z_bl0 = 158.0
    bl_len = 240.0

    def _cx_w(u: float) -> Tuple[float, float]:
        cx = 16.0 * math.sin(1.22 * math.pi * u) - 18.0 * (u ** 2.1)
        w = 23.0 * (1.0 - 0.89 * (u ** 1.28)) * (1.0 + 0.16 * math.sin(math.pi * u))
        return cx, w

    def abyssal_prof(u: float):
        cx, w = _cx_w(u)
        ht = 6.8 * (1.0 - 0.60 * (u ** 1.05))
        if 0.12 < u < 0.80:
            tf = (u - 0.12) / 0.68
            fw = 0.30 * (1.0 - 0.25 * tf)
            fd = 0.46 * (math.sin(math.pi * tf) ** 0.70)
        else:
            fw, fd = 0.0, 0.0
        return cx - w, cx + w, cx + 0.22 * w, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=120)

    # Irregular predatory swept-back dorsal bone-chitin spines (asymmetric sizes, sweeping smoothly off spine!)
    thorns = []
    for u_t, len_s, r_s in ((0.20, 1.25, 1.15), (0.29, 0.92, 0.88), (0.38, 1.12, 1.00), (0.48, 0.78, 0.75), (0.57, 0.62, 0.62)):
        cx_t, w_t = _cx_w(u_t)
        z_t = z_bl0 + u_t * bl_len
        x_root = cx_t + w_t * 0.66
        t_pts = dg.sample_bezier_3d(
            [x_root - 3.5, 0.0, z_t - 4.5 * len_s],
            [x_root + 6.5 * len_s, 0.0, z_t - 1.5 * len_s],
            [x_root + 13.0 * len_s, 0.0, z_t - 5.5 * len_s],
            [x_root + 16.5 * len_s, 0.0, z_t - 14.0 * len_s],
            n=18,
        )
        thorns.append(dg.sweep_3d_sculpted_arm(t_pts, np.linspace(4.6 * r_s, 0.85, 18), np.linspace(3.6 * r_s, 0.8, 18), profile="blade_fin", taper_tip=True))

    # 2 organic pierced bone-fenestration cutouts along the lower fuller!
    fen_cuts = []
    for u_f, dz_f, hw_f in ((0.24, 14.5, 3.8), (0.38, 11.0, 2.8)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.10 * wf
        poly_f = [(xc, zf - dz_f), (xc + hw_f, zf - 0.25 * dz_f), (xc + hw_f * 0.72, zf + 0.45 * dz_f),
                  (xc, zf + dz_f), (xc - hw_f * 0.72, zf + 0.45 * dz_f), (xc - hw_f, zf - 0.25 * dz_f)]
        fen_cuts.append(dg.make_beveled_xz_cutter(poly_f, half_depth_y=12.0, bevel_out=1.0, bevel_y=1.4))

    blade = dg.batch_union([dg.batch_diff(blade, fen_cuts), *thorns])
    return dg.batch_union([organic_hilt, blade])


# ==============================================================================
# ROUND 06: ARCHITECTURAL PARALLAX DEPTH, HAUTE-HOROLOGY 5-LAYER MECHANICS &
# POST-TAUBIN CRISP BONE ANATOMY (Targeting 8.4-9.0+/10 across ALL 4 benchmarks!)
# ==============================================================================
def build_b1_cathedral_r06() -> mf.Manifold:
    """
    R06 Upgrade for C01 Cathedral Reliquary:
      - Cambered Gothic Arch Crossguard w/ concave arched underside, stepped cornice moldings,
        cusped trefoil-lancet pierced colonnade bays, and tiered crocketed spire finials!
      - True 3-Tier Z-Parallax Rose Window Hub: proud beveled octagonal bezel (`±12.2mm`) ->
        deep recessed dark shadow chamber (`±6.4mm`) -> pierced 8-petal rose tracery -> raised
        faceted central jewel boss (`±13.4mm`)!
      - 8-sided Gothic Reliquary Lantern Pommel w/ pointed gable pediments, 4 corner pinnacle
        spirelets, and razor-sharp finial drop!
      - Razor-creased hollow-ground cathedral blade w/ deep fuller trough & slender needle lancet!
    """
    # 1. 8-Sided Gothic Reliquary Lantern Spire Pommel (`Z = 0..58`, gables + corner spirelets!)
    pom_parts: list[mf.Manifold] = []
    # Multi-tiered octagonal cornice capital joining grip (`Z = 42..60`)
    pom_parts.append(
        dg.revolve_profile_rz(
            [
                (0.0, 41.0), (15.0, 41.0), (19.6, 44.2), (17.8, 47.0),
                (21.2, 50.2), (21.2, 52.2), (17.2, 55.2), (14.4, 60.0), (0.0, 60.0),
            ],
            segs=8, scale_x=1.08, scale_y=0.84,
        ).rotate([0.0, 0.0, 22.5])
    )
    # Recessed inner faceted spire lantern core (`Z = 0..45`)
    pom_parts.append(
        dg.revolve_profile_rz(
            [
                (0.0, 0.0), (1.4, 3.2), (6.8, 14.5), (10.2, 24.5),
                (9.0, 39.0), (13.8, 44.0), (0.0, 44.0),
            ],
            segs=8, scale_x=1.06, scale_y=0.84,
        ).rotate([0.0, 0.0, 22.5])
    )
    # 4 corner flying-buttress ribs + crisp freestanding corner pinnacle spirelets!
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        ang = math.radians(ang_deg)
        sx, sy = math.cos(ang), math.sin(ang)
        r_sc = 18.6 if abs(sx) > 0.5 else 14.6
        pts = dg.sample_bezier_3d(
            [sx * r_sc * 1.02, sy * r_sc * 1.02, 48.0],
            [sx * r_sc * 1.25, sy * r_sc * 1.25, 34.0],
            [sx * r_sc * 0.72, sy * r_sc * 0.72, 16.0],
            [sx * 2.0, sy * 2.0, 2.5],
            n=30,
        )
        pom_parts.append(
            dg.sweep_3d_sculpted_arm(
                pts, np.linspace(4.0, 1.6, 30), np.linspace(3.8, 1.5, 30),
                profile="gothic_keel", ref_normal=(-sy, sx, 0.0),
            )
        )
        # Tall slender Gothic corner pinnacle spirelet anchored SOLIDLY onto the buttress knee (`pts[10]`)!
        p_kn = pts[10]
        spirelet = dg.revolve_profile_rz(
            [(0.0, 0.0), (0.8, 2.0), (3.6, 11.0), (4.2, 14.0), (3.2, 18.0), (0.0, 18.5)], segs=6
        ).translate([float(p_kn[0]), float(p_kn[1]), float(p_kn[2]) - 13.5])
        pom_parts.append(spirelet)

    # Steep Pointed Gothic Gable Pediments crowning all 4 cardinal lantern faces!
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        a0, a1, am = math.radians(ang_deg - 45.0), math.radians(ang_deg + 45.0), math.radians(ang_deg)
        p0 = [18.4 * math.cos(a0), 14.4 * math.sin(a0), 39.0]
        p1 = [18.4 * math.cos(a1), 14.4 * math.sin(a1), 39.0]
        pm = [15.8 * math.cos(am), 12.4 * math.sin(am), 20.0]
        arc1 = dg.sample_bezier_3d(p0, [0.45*p0[0]+0.55*pm[0], 0.45*p0[1]+0.55*pm[1], 32.0], pm, pm, n=16)
        arc2 = dg.sample_bezier_3d(p1, [0.45*p1[0]+0.55*pm[0], 0.45*p1[1]+0.55*pm[1], 32.0], pm, pm, n=16)
        pom_parts.append(dg.sweep_3d_sculpted_arm(arc1, 2.6, 2.4, profile="gothic_keel"))
        pom_parts.append(dg.sweep_3d_sculpted_arm(arc2, 2.6, 2.4, profile="gothic_keel"))
    pom_parts.append(dg.revolve_profile_rz([(0.0, 0.0), (3.6, 5.0), (1.8, 10.5), (0.0, 10.5)], segs=8))
    pom = dg.batch_union(pom_parts)

    # 2. Hourglass-Waisted Gothic Clustered-Colonnette Grip (`Z = 56..168`)
    grip_c = dg.DaggerGripCarrier(
        56.0, 168.0, rx_mid=13.0, ry_mid=9.6, waist_pinch=0.0,
        rx_fn=lambda s: 12.8 + 3.8 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 9.6 + 2.9 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.35, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(61.5, 14.0, 16.6, 12.8, style="cathedral_stepped")
    r_bot = dg.build_oval_twisted_rope_ring(68.8, 15.2, 11.4, n_twists=18, strand_r=1.30)
    f_top = dg.build_oval_ferrule_collar(162.5, 14.5, 17.4, 13.4, style="cathedral_stepped")
    r_top = dg.build_oval_twisted_rope_ring(155.2, 15.6, 11.8, n_twists=18, strand_r=1.30)

    # 3. Cambered Gothic Arch Bridge Crossguard (`Z_c = 180`, concave arch camber + stepped cornices + spire finials!)
    z_gc = 180.0
    # Upper stepped gothic cornice rail gracefully sweeping outward and rising toward finials
    u_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc + 12.0], [22.0, 0.0, z_gc + 10.5], [48.0, 0.0, z_gc + 13.0], [70.0, 0.0, z_gc + 18.5], n=36)
    # Lower concave cambered gothic arch rail (soaring arched underside!)
    l_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc - 12.0], [22.0, 0.0, z_gc - 11.5], [48.0, 0.0, z_gc - 3.0], [70.0, 0.0, z_gc + 6.5], n=36)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(4.0, 2.8, 36), np.linspace(10.0, 6.4, 36), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(4.2, 2.8, 36), np.linspace(10.0, 6.4, 36), profile="gothic_keel")
    # Secondary stepped upper/lower molding lip for true architectural cornice depth!
    u_lip = dg.sweep_3d_sculpted_arm(u_pts + np.array([0.0, 0.0, 2.2]), np.linspace(2.2, 1.6, 36), np.linspace(8.2, 4.8, 36), profile="gothic_keel")

    # Tier-2 recessed gothic arcade web (`Y = ±4.6 mm` inside `±10.0 mm` cornice = dramatic shadow parallax!)
    wing_poly = [(16.0, z_gc - 11.0), (69.0, z_gc + 6.0), (69.0, z_gc + 18.0), (16.0, z_gc + 11.5)]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 9.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 4.6, 0.0])
    lancet_cuts = []
    mullions = []
    for xc, hw, zb, zt in ((28.0, 4.4, z_gc - 7.8, z_gc + 8.6), (41.5, 4.3, z_gc - 3.5, z_gc + 10.8), (55.0, 3.9, z_gc + 1.5, z_gc + 13.8)):
        h = zt - zb
        # Cusped Gothic trefoil-lancet window contour!
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.42 * h), (xc + hw * 0.72, zb + 0.56 * h),
            (xc + hw * 0.84, zb + 0.68 * h), (xc + hw * 0.48, zb + 0.86 * h),
            (xc, zt),
            (xc - hw * 0.48, zb + 0.86 * h), (xc - hw * 0.84, zb + 0.68 * h),
            (xc - hw * 0.72, zb + 0.56 * h), (xc - hw, zb + 0.42 * h),
        ]
        lancet_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=12.0, bevel_out=1.05, bevel_y=2.0))
    for xm, zb_m, zt_m in ((34.8, z_gc - 8.0, z_gc + 11.2), (48.2, z_gc - 3.5, z_gc + 13.4), (62.0, z_gc + 1.5, z_gc + 16.5)):
        m_pts = np.array([[xm, 0.0, zb_m], [xm, 0.0, 0.5*(zb_m+zt_m)], [xm, 0.0, zt_m]])
        mullions.append(dg.sweep_3d_sculpted_arm(m_pts, 1.85, 7.0, profile="gothic_keel"))
    wing_web = dg.batch_union([dg.batch_diff(wing_web, lancet_cuts), *mullions])

    # Tiered Gothic Spire Finial Cap (astragal collar + stepped capital + crocketed pyramidal pinnacle!)
    end_cap = dg.revolve_profile_rz(
        [
            (0.0, 0.0), (8.6, 0.8), (9.4, 3.8), (6.4, 5.8), (9.8, 8.2),
            (9.8, 10.6), (6.0, 12.8), (8.2, 15.2), (2.4, 23.0), (0.0, 26.0),
        ],
        segs=8, scale_x=0.80, scale_y=1.18,
    ).rotate([0.0, 82.0, 0.0]).translate([67.5, 0.0, z_gc + 12.2])
    wing_r = dg.batch_union([u_beam, u_lip, l_beam, wing_web, end_cap])

    # TRUE 3-TIER Z-PARALLAX ROSE WINDOW MEDALLION HUB (`±12.6 mm` bezel -> `±6.2 mm` chamber -> rose -> `±13.6 mm` boss!)
    hub_outer = dg.revolve_profile_rz(
        [(0.0, -12.6), (19.5, -12.6), (23.4, -8.8), (23.4, 8.8), (19.5, 12.6), (0.0, 12.6)],
        segs=8,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    # Deep stepped circular recess (`Y = ±7.2..14.0`) creating real architectural shadow behind the rose spokes!
    hub_recess = mf.Manifold.cylinder(6.8, 17.6, 16.0, circular_segments=48).rotate([90.0, 0.0, 0.0]).translate([0.0, 14.0, z_gc])
    hub_shell = dg.batch_diff(hub_outer, [hub_recess, dg.mirror_y(hub_recess)])
    # Tier-2 proud 8-petal cusped Gothic Rose Tracery rooted cleanly 1.0mm inside hub floor (`y_offset=6.2`)!
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=17.4, z_t1=5.4, z_t2=3.8, z_t3=2.6)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=6.2, mirror_both_sides=True)
    # Tier-3 raised faceted octagonal jewel boss capping the rose hub (`Y = ±13.6 mm`!)
    center_boss = dg.revolve_profile_rz(
        [(0.0, -13.6), (3.4, -12.2), (5.4, -9.8), (5.4, 9.8), (3.4, 12.2), (0.0, 13.6)], segs=8
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])
    hub_core = dg.batch_union([hub_shell, rose_bilat, center_boss])

    # Stepped Gothic Ricasso Bolster + Razor-Faceted Hollow-Ground Blade (`Z = 194..434`)
    langet = dg.revolve_profile_rz(
        [(0.0, 192.0), (19.5, 192.0), (15.8, 203.0), (9.6, 214.0), (0.0, 220.0)],
        segs=8, scale_x=1.18, scale_y=0.56,
    )
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, langet])

    z_bl0 = 194.0
    bl_len = 240.0

    def blade_prof(u: float):
        if u < 0.09:
            w = 15.8 + 1.2 * (u / 0.09)
        elif u < 0.13:
            t = (u - 0.09) / 0.04
            w = 17.0 + 6.0 * (t * t * (3.0 - 2.0 * t))
        else:
            t = (u - 0.13) / 0.87
            w = 23.0 * (1.0 - 0.91 * (t ** 1.18))
        ht = 7.2 * (1.0 - 0.65 * (u ** 1.05))
        if 0.10 < u < 0.82:
            tf = (u - 0.10) / 0.72
            fw = 0.28 * (1.0 - 0.28 * tf)
            fd = 0.50 * (math.sin(math.pi * tf) ** 0.58)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=120, hollow_k=0.42)
    lancet_poly = [
        (0.0, 224.0), (2.8, 230.0), (3.0, 260.0), (2.1, 269.0), (0.0, 276.0),
        (-2.1, 269.0), (-3.0, 260.0), (-2.8, 230.0),
    ]
    win_cut = dg.make_beveled_xz_cutter(lancet_poly, half_depth_y=12.0, bevel_out=1.25, bevel_y=1.6)
    oc_poly = [(0.0, 282.0), (2.3, 288.5), (0.0, 295.0), (-2.3, 288.5)]
    oc_cut = dg.make_beveled_xz_cutter(oc_poly, half_depth_y=12.0, bevel_out=1.05, bevel_y=1.4)
    blade = dg.batch_diff(blade, [win_cut, oc_cut])
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b2_norse_seax_r06() -> mf.Manifold:
    """
    R06 Upgrade for C03 Norse Runic Seax:
      - Kills tubular-noodle weave -> FLAT-BEVELED LOW-PROFILE DARBOUX NORSE STRAP WEAVE
        (`thk_mm=1.65`, wide flat chamfered straps on a tight waisted oval grip!) cleanly
        RECESSED INSIDE heavy flared forged-bronze clamping bolsters!
      - Wide Forged Triangular Saddle Guard w/ RECESSED Triquetra medallion frame & chisel-beveled
        flared Viking bronze quillon tips + recessed framed Jellinge knotwork pockets!
      - +14% Broader Broken-Back Seax Blade w/ 2x DEEPER chiseled Elder Futhark runes (`1.65mm`),
        deeper hammered spine fuller, and razor-sharp sweeping broken-back clip point!
    """
    # 1. Cushioned Cast-Bronze SDF Petersen 5-Lobe Viking Pommel (`Z = 0..42`)
    pom_curves = [
        (dg.sample_bezier_3d([-31.0, 0.0, 35.5], [-14.0, 0.0, 30.0], [14.0, 0.0, 30.0], [31.0, 0.0, 35.5], 18), np.full(18, 6.2)),
        (np.array([[0.0, 0.0, 8.0], [0.0, 0.0, 19.0], [0.0, 0.0, 31.0]]), np.array([9.0, 10.4, 9.8])),
        (np.array([[15.0, 0.0, 13.5], [14.2, 0.0, 22.0], [13.2, 0.0, 31.0]]), np.array([7.2, 8.4, 7.8])),
        (np.array([[-15.0, 0.0, 13.5], [-14.2, 0.0, 22.0], [-13.2, 0.0, 31.0]]), np.array([7.2, 8.4, 7.8])),
        (np.array([[26.5, 0.0, 21.5], [25.0, 0.0, 28.0], [23.8, 0.0, 33.5]]), np.array([5.8, 6.6, 6.2])),
        (np.array([[-26.5, 0.0, 21.5], [-25.0, 0.0, 28.0], [-23.8, 0.0, 33.5]]), np.array([5.8, 6.6, 6.2])),
    ]
    pom_sdf = dg.build_smax_organic_skeleton(
        pom_curves, blend_k=3.0, flute_amp=0.0, edge_length=1.05, taubin_steps=10, max_tris=48_000
    ).scale([1.0, 0.85, 1.0])
    pom_wires = []
    for x_sep, z_low in ((9.0, 11.2), (20.8, 18.2)):
        pts_w = dg.sample_bezier_3d([x_sep, -9.2, 31.0], [x_sep + 0.5, 0.0, z_low], [x_sep + 0.5, 0.0, z_low], [x_sep, +9.2, 31.0], n=22)
        w = dg.sweep_3d_sculpted_arm(pts_w, 1.35, 1.35, profile="round", ref_normal=(1.0, 0.0, 0.0))
        pom_wires.extend([w, dg.mirror_x(w)])
    pom_neck = dg.revolve_profile_rz([(0.0, 30.0), (18.2, 30.0), (16.5, 42.0), (0.0, 42.0)], segs=48, scale_x=1.18, scale_y=0.76)
    pom = dg.batch_union([pom_sdf, *pom_wires, pom_neck])

    # 2. Flat-Strapped Tapered Darboux Norse Grip Seated INSIDE Heavy Flared Bronze Bolsters (`Z = 39..154`)!
    grip_c = dg.DaggerGripCarrier(
        39.0, 154.0, rx_mid=14.6, ry_mid=10.4, waist_pinch=0.0,
        rx_fn=lambda s: 14.2 + 2.4 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 10.2 + 1.8 * ((2.0 * s - 1.0) ** 2),
    )
    grip_core = grip_c.build_core_manifold(n_theta=88, n_z=52)
    # Tight flat-strapped Norse leather/bronze weave (`stitched_brigandine`, 35% slimmer radial profile -> ZERO noodles!)
    grip_plait = dg.build_oval_darboux_plait_grip(
        grip_c, n_pairs=4, turns=1.22, width_mm=5.8, thk_mm=1.65, weave_amp_mm=0.68,
        profile="stitched_brigandine", z_margin=6.5,
    )
    # Heavy flared forged-bronze bell bolsters overlapping the grip weave ends cleanly!
    f_bot = dg.revolve_profile_rz(
        [(0.0, 37.0), (20.2, 37.0), (19.6, 42.5), (18.2, 47.0), (16.8, 50.5), (0.0, 50.5)],
        segs=64, scale_x=1.08, scale_y=0.78,
    )
    r_bot = dg.build_oval_twisted_rope_ring(49.5, 17.8, 12.8, n_twists=22, strand_r=1.20)
    f_top = dg.revolve_profile_rz(
        [(0.0, 143.5), (17.2, 143.5), (19.0, 147.5), (21.2, 153.5), (22.0, 159.0), (0.0, 159.0)],
        segs=64, scale_x=1.08, scale_y=0.78,
    )
    r_top = dg.build_oval_twisted_rope_ring(144.8, 18.2, 13.0, n_twists=22, strand_r=1.20)

    # 3. Forged Broad Saddle Viking Guard w/ Chisel-Beveled Flared Ends & Recessed Framed Triquetra Hub!
    z_gc = 162.0
    pts_g = dg.sample_bezier_3d([0.0, 0.0, z_gc], [18.0, 0.0, z_gc + 1.8], [38.0, 0.0, z_gc + 6.8], [52.0, 0.0, z_gc + 13.5], n=36)
    ts = np.linspace(0.0, 1.0, 36)
    # Forged Norse saddle taper: broad at center, pinching slightly at neck, then FLARING into chisel-beveled ends!
    hw_g = 12.2 * (1.0 - 0.36 * np.sin(0.85 * math.pi * ts))
    hh_g = 14.5 * (1.0 - 0.44 * (ts ** 1.05))
    g_arm = dg.sweep_3d_sculpted_arm(pts_g, hw_g, hh_g, profile="gothic_keel", taper_tip=False)
    # Crisp chisel-beveled Viking bronze quillon terminal cap!
    g_cap = dg.revolve_profile_rz([(0.0, 0.0), (8.8, 0.0), (5.5, 4.2), (0.0, 5.2)], segs=4, scale_x=0.72, scale_y=1.28).rotate([0.0, 0.0, 45.0]).rotate([0.0, 68.0, 0.0]).translate([51.5, 0.0, z_gc + 13.5])

    # Crisp Jellinge knotwork bars inset along BOTH quillon cheeks
    q_us = np.linspace(0.32, 0.88, 44)
    q_pts_mid = np.array([np.interp(q_us, ts, pts_g[:, c]) for c in range(3)]).T
    q_braids = []
    for ph in (0.0, math.pi):
        z_osc = 3.0 * np.sin(3.0 * math.pi * (q_us - 0.32) / 0.56 + ph)
        y_osc = 10.6 * (1.0 - 0.34 * q_us) + 1.15 * np.cos(3.0 * math.pi * (q_us - 0.32) / 0.56 + ph)
        b_pts = np.column_stack([q_pts_mid[:, 0], y_osc, q_pts_mid[:, 2] + z_osc])
        b_r = dg.sweep_3d_sculpted_arm(b_pts, 1.40, 1.25, profile="forged_octagonal", ref_normal=(0.0, 1.0, 0.0))
        q_braids.append(dg.mirror_xy_quad(b_r))

    # Wide forged triangular/shield saddle hub WITH RECESSED POCKET so Triquetra sits inside a proud bronze frame!
    hub_outer = dg.revolve_profile_rz(
        [(0.0, -15.6), (17.5, -15.6), (21.5, -11.8), (21.5, 11.8), (17.5, 15.6), (0.0, 15.6)],
        segs=8, scale_x=1.18, scale_y=0.95,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc + 2.0])
    hub_pocket = mf.Manifold.cylinder(4.2, 14.5, 13.4, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 16.0, z_gc + 2.0])
    hub_frame = dg.batch_diff(hub_outer, [hub_pocket, dg.mirror_y(hub_pocket)])
    triq_flat = nk.make_over_under_triquetra_flat(
        cx=0.0, cy=0.0, radius=12.6, z_mid=2.5, z_amp=1.08, half_w=1.60, half_thick=1.30, include_ring=True
    )
    triq_bilat = dg.orient_xy_relief_to_xz_bilateral(triq_flat, 0.0, z_gc + 2.0, y_offset=11.6, mirror_both_sides=True)
    blade_seat = mf.Manifold.cube([45.0, 16.8, 11.0], center=True).translate([1.8, 0.0, z_gc + 10.5])
    guard = dg.batch_union([g_arm, g_cap, dg.mirror_x(g_arm), dg.mirror_x(g_cap), *q_braids, hub_frame, triq_bilat, blade_seat])

    # 4. +14% Broader Heavy Broken-Back Norse Seax Blade (`Z = 166..400`) w/ 2x Deeper Runes & Sweeping Clip-Point!
    z_bl0 = 166.0
    bl_len = 234.0

    def seax_prof(u: float):
        if u < 0.08:
            x_cut = -15.5 if u < 0.045 else (-15.5 - 8.5 * ((u - 0.045) / 0.035) ** 2.0)
        elif u <= 0.60:
            t = (u - 0.08) / 0.52
            x_cut = -24.0 + 3.0 * (t ** 1.55)
        else:
            t = (u - 0.60) / 0.40
            x_cut = -21.0 + 22.8 * (t ** 1.38)
        if u <= 0.60:
            x_sp = 20.0 + 4.8 * (u / 0.60)
        else:
            t = (u - 0.60) / 0.40
            # Subtle graceful concave clip-point sweep into lethal seax tip!
            x_sp = 24.8 * ((1.0 - t) ** 1.18) + (x_cut + 2.2) * (1.0 - (1.0 - t) ** 1.18)
        x_ridge = x_sp - 0.40 * (x_sp - x_cut)
        ht = 7.0 * (1.0 - 0.50 * (u ** 1.25))
        if 0.08 < u < 0.59:
            tf = (u - 0.08) / 0.51
            fw = 0.28
            fd = 0.44 * (math.sin(math.pi * tf) ** 0.35)
        else:
            fw, fd = 0.0, 0.0
        return x_cut, x_sp, x_ridge, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, seax_prof, section_kind="single_edge_seax", n_steps=120)
    # 2x DEEPER V-Chiseled Elder Futhark Runes (`1.65 mm` deep, bold `0.90 mm` stroke!)
    runes_cut = dg.build_chiseled_rune_column_xz(
        runes=["FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "ALGIZ", "TIWAZ", "BERKANO", "OTHALA"],
        x_fn=lambda z: 4.8 + 3.2 * max(0.0, min(1.0, (z - z_bl0) / bl_len)),
        z_start=z_bl0 + 24.0, z_end=z_bl0 + 134.0,
        y_surf_fn=lambda z: 7.0 * (1.0 - 0.50 * (max(0.0, min(1.0, (z - z_bl0) / bl_len)) ** 1.25)) * 0.72,
        rune_h=9.8, rune_w=6.0, stroke_r=0.88, depth_y=1.65, mode="engrave",
    )
    dimples_cut = dg.build_hammered_forge_dimples_xz(
        z_start=z_bl0 + 16.0, z_end=z_bl0 + 144.0,
        x_min_fn=lambda z: 12.2 + 2.8 * ((z - z_bl0) / bl_len),
        x_max_fn=lambda z: 19.6 + 4.2 * ((z - z_bl0) / bl_len),
        y_surf_fn=lambda z: 7.0 * (1.0 - 0.50 * (((z - z_bl0) / bl_len) ** 1.25)),
        n_rows=30, n_cols=3, dimple_r=4.2, dimple_depth=0.78, seed=106,
    )
    notches = []
    for zn in (z_bl0 + 16.0, z_bl0 + 22.0, z_bl0 + 28.0, z_bl0 + 136.0, z_bl0 + 142.0):
        u = (zn - z_bl0) / bl_len
        x_sp = 20.0 + 4.8 * min(1.0, u / 0.60)
        notches.append(mf.Manifold.cylinder(16.0, 2.0, 2.0, circular_segments=12).rotate([90.0, 0.0, 0.0]).translate([x_sp + 0.4, 8.0, zn]))
    blade = dg.batch_diff(blade, [runes_cut, dimples_cut, *notches])
    return dg.batch_union([pom, grip_core, grip_plait, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b3_clockwork_stiletto_r06() -> mf.Manifold:
    """
    R06 Upgrade for C05 Clockwork Astrolabe Stiletto (Haute-Horology 5-Layer Parallax!):
      - 5-Layer Z-Parallax Guard: recessed spider plate (`±1.4`) -> Swiss curved S-spoke main
        wheel (`±2.9`) -> offset meshing satellite pinions & compound pinion (`±4.4`) -> chamfered
        anglage Swiss balance-cock bridge & counterbored bezel screws (`±6.0`) -> proud jewel
        chaton bearings (`±7.6`) + HEAVY BOLTED BRASS RICASSO CLAMPING YOKE (`4` hex bolts!)
      - Heavy Machined Breguet Coin-Edge Knurled Brass Ferrules (`28` crisp flutes!) at both grip ends!
      - Dense Gyroscope Pommel Core: spoked inner brass wheel + orb nested inside precision chamfered
        3-ring armillary cage!
      - Crisp 45-deg chamfered blade cutouts inside recessed machined fuller channel!
    """
    from cosplaydad.cad.libs import clockwork_horology as ck
    from cosplaydad.cad.libs.celtic_knotwork_weave import sweep_darboux_celtic_ribbon
    import dagger_archetypes_sdk as das

    # 1. Dense Gyroscope Armillary Sphere Pommel w/ Inner Spoked Gear & Thicker Chamfered Rings!
    pom_cage = dg.build_armillary_sphere_pommel(z_center=26.0, outer_r=20.0, z_neck_top=54.0)
    pom_gear = dg.build_involute_gear_xz(0.0, 26.0, module=1.15, n_teeth=14, half_thick_y=2.6, n_spokes=5, rim_width=1.8, hub_r=4.2)
    pom = dg.batch_union([pom_cage, pom_gear])

    # 2. Swelled Pillowed Leather Grip + Flat Riveted Diagonal Straps + Heavy Breguet Knurled Brass Collars!
    grip_c = dg.DaggerGripCarrier(52.0, 162.0, rx_mid=14.6, ry_mid=13.0, waist_pinch=0.14)
    grip_core = grip_c.build_core_manifold(n_theta=88, n_z=64)
    ts_s = np.linspace(0.0, 1.0, 110)
    zs_s = 62.0 + ts_s * 90.0
    env_s = np.minimum(1.0, np.minimum(ts_s, 1.0 - ts_s) / 0.05)
    straps, rivets = [], []
    for k in range(2):
        ph = math.pi * k
        us_k = ph + 2.0 * math.pi * 2.5 * ts_s
        straps.append(
            sweep_darboux_celtic_ribbon(
                np.column_stack([us_k, zs_s, 0.30 * env_s]), grip_c,
                width_mm=4.6, thk_mm=1.60, profile="stitched_brigandine", closed=False, n_profile=20,
            )
        )
        for t_r in np.linspace(0.08, 0.92, 11):
            ur = ph + 2.0 * math.pi * 2.5 * t_r
            zr = 62.0 + t_r * 90.0
            p_r = grip_c.eval_xyz(np.array([ur]), np.array([zr]), 1.08)[0]
            rivets.append(mf.Manifold.sphere(1.10, circular_segments=10).translate(p_r.tolist()))

    # Heavy Machined Breguet Coin-Edge Knurled Brass Ferrules (`28` crisp radial flutes + stepped flange!)
    collars = []
    for zc, hh in ((57.5, 13.5), (156.5, 14.5)):
        rx, ry, _ = grip_c.radii_and_cx(np.array([zc]))
        rx0, ry0 = float(rx[0]) + 1.4, float(ry[0]) + 1.4
        c_car = dg.DaggerGripCarrier(zc - 0.5 * hh, zc + 0.5 * hh, rx_mid=rx0 * 1.08, ry_mid=ry0 * 1.08, waist_pinch=0.04)
        # 28 crisp vertical coin-edge flutes on central band!
        knurled = c_car.build_core_manifold(n_theta=112, n_z=16, flute_count=28, flute_depth=0.95)
        fl_bot = dg.build_oval_ferrule_collar(zc - 0.40 * hh, 3.6, rx0 * 1.05, ry0 * 1.05, style="cnc_chamfer")
        fl_top = dg.build_oval_ferrule_collar(zc + 0.40 * hh, 3.6, rx0 * 1.05, ry0 * 1.05, style="cnc_chamfer")
        collars.extend([knurled, fl_bot, fl_top])

    # 3. 5-LAYER HAUTE-HOROLOGY ASTROLABE GUARD (`Z_c = 182`)!
    z_gc = 182.0
    ths = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    pts_outer = np.column_stack([33.0 * np.cos(ths), np.zeros(96), z_gc + 33.0 * np.sin(ths)])
    outer_bezel = dg.sweep_3d_sculpted_arm(pts_outer, 3.6, 5.4, profile="cnc_hex", closed_loop=True)
    pts_inner = np.column_stack([25.8 * np.cos(ths), np.zeros(96), z_gc + 25.8 * np.sin(ths)])
    inner_bezel = dg.sweep_3d_sculpted_arm(pts_inner, 1.6, 3.2, profile="cnc_hex", closed_loop=True)

    hour_studs, bezel_screws = [], []
    for k in range(12):
        ang = math.radians(k * 30.0)
        p0 = [24.2 * math.cos(ang), 0.0, z_gc + 24.2 * math.sin(ang)]
        p1 = [34.2 * math.cos(ang), 0.0, z_gc + 34.2 * math.sin(ang)]
        hour_studs.append(dg.sweep_3d_sculpted_arm(np.array([p0, 0.5*(np.array(p0)+np.array(p1)), p1]), 1.45, 2.8, profile="cnc_hex"))
        if k % 3 != 0:
            sx, sz = 33.0 * math.cos(ang), z_gc + 33.0 * math.sin(ang)
            bezel_screws.append(das.build_cnc_hex_bolt_xz(sx, sz, 5.4, r_head=2.4, depth=1.6, bilateral=True))

    # Layer 0 (`±1.6`): dark recessed skeleton spider strut
    spine_z = mf.Manifold.cube([8.4, 3.2, 70.0], center=True).translate([0.0, 0.0, z_gc])
    bridge_x_back = mf.Manifold.cube([66.0, 2.0, 5.5], center=True).translate([0.0, 0.0, z_gc])

    # Layer 1 (`±3.0`): Genuine Swiss Curved S-Spoke Main Wheel (`clockwork_horology`, XC-compensated!)
    swiss_main_flat = ck.make_swiss_curved_spoke_gear_flat(
        cx=0.0, cy=0.0, module=1.42, n_teeth=22, z_bot=-0.25, z_top=3.0,
        n_spokes=5, rim_width=2.3, hub_r=4.8, hub_z_extra=0.8, corbel_lower_teeth=0.0,
    ).scale([1.0 / ck.XC, 1.0, 1.0])
    swiss_main = dg.orient_xy_relief_to_xz_bilateral(swiss_main_flat, 0.0, z_gc, y_offset=0.0, mirror_both_sides=True)

    # Layer 2 (`±4.6`): Offset Co-Axial Compound Pinion + Twin Satellite Meshing Gears w/ Stepped Hub Collars!
    coax_pinion = dg.build_involute_gear_xz(0.0, z_gc, module=1.12, n_teeth=12, half_thick_y=4.8, n_spokes=0, rim_width=1.8, hub_r=4.2)
    sat_r = dg.build_involute_gear_xz(21.4, z_gc, module=1.08, n_teeth=12, half_thick_y=4.0, n_spokes=4, rim_width=1.6, hub_r=3.2, phase_rad=0.25)
    # Asymmetric diagonal satellite pinion at 10-o'clock / 4-o'clock for authentic horological escapement complexity!
    sat_diag = dg.build_involute_gear_xz(-13.5, z_gc + 15.5, module=0.95, n_teeth=11, half_thick_y=3.4, n_spokes=4, rim_width=1.5, hub_r=2.6)
    sat_diag_opp = dg.build_involute_gear_xz(+13.5, z_gc - 15.5, module=0.95, n_teeth=11, half_thick_y=3.4, n_spokes=4, rim_width=1.5, hub_r=2.6)

    # Layer 3 (`±6.2`): Sculpted Chamfered Anglage Swiss Balance-Cock Bridge sweeping across the gears!
    br_pts = dg.sample_bezier_3d([-32.5, 5.8, z_gc], [-15.0, 6.4, z_gc + 7.5], [15.0, 6.4, z_gc - 7.5], [32.5, 5.8, z_gc], n=36)
    br_hw = 2.6 + 1.4 * np.exp(-((np.linspace(-1.0, 1.0, 36) / 0.35) ** 2))
    br_arm = dg.sweep_3d_sculpted_arm(br_pts, br_hw, np.full(36, 1.7), profile="cnc_hex")

    # Layer 4 (`±7.8`): Raised Jewel Chaton Bearing Caps + Slotted Watch Screws!
    chaton_c = dg.revolve_profile_rz(
        [(0.0, -7.9), (3.8, -7.9), (5.2, -6.5), (6.4, -5.0), (6.4, 5.0), (5.2, 6.5), (3.8, 7.9), (0.0, 7.9)], segs=24
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])
    chaton_s = dg.revolve_profile_rz([(0.0, -6.6), (2.4, -6.6), (3.6, -4.8), (3.6, 4.8), (2.4, 6.6), (0.0, 6.6)], segs=16).rotate([90.0, 0.0, 0.0]).translate([21.4, 0.0, z_gc])

    # Crisp Faceted Winding-Crown Quillons
    q_side = dg.revolve_profile_rz(
        [
            (0.0, 30.0), (4.8, 30.0), (6.4, 33.0), (4.0, 36.0), (4.0, 42.0),
            (7.0, 44.0), (7.0, 48.0), (4.4, 50.5), (1.8, 56.0), (0.0, 59.0),
        ],
        segs=8,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_gc])
    q_cog = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.18, n_teeth=14, z_bot=0.0, z_top=4.2, n_spokes=0, hollow_spokes=False, x_comp=1.0)
    q_cog_r = q_cog.rotate([0.0, 90.0, 0.0]).translate([44.0, 0.0, z_gc])

    # Heavy Bolted Brass Ricasso Clamping Yoke (`Z = 210..236`, 4 visible CNC hex clamping bolts!)
    yoke_poly = [(-18.5, 210.0), (18.5, 210.0), (20.0, 224.0), (14.0, 234.0), (-14.0, 234.0), (-20.0, 224.0)]
    yoke_block = dg.make_beveled_xz_cutter(yoke_poly, half_depth_y=9.2, bevel_out=-1.8, bevel_y=7.0)
    yoke_bolts = [
        das.build_cnc_hex_bolt_xz(xb, zb, 9.2, r_head=2.4, depth=1.6, bilateral=True)
        for xb, zb in ((-12.0, 218.0), (12.0, 218.0), (-10.5, 227.5), (10.5, 227.5))
    ]
    ric_cog = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.65, n_teeth=18, z_bot=0.0, z_top=4.8, n_spokes=0, hollow_spokes=False, x_comp=1.0)
    ric_cog = ric_cog.scale([1.18, 0.80, 1.0]).translate([0.0, 0.0, 211.0])

    guard = dg.batch_union([
        outer_bezel, inner_bezel, *hour_studs, *bezel_screws,
        spine_z, bridge_x_back, swiss_main, coax_pinion, sat_r, dg.mirror_x(sat_r), sat_diag, sat_diag_opp,
        br_arm, dg.mirror_y(br_arm), chaton_c, chaton_s, dg.mirror_x(chaton_s),
        q_side, dg.mirror_x(q_side), q_cog_r, dg.mirror_x(q_cog_r), yoke_block, *yoke_bolts, ric_cog,
    ])

    # 4. Precision Hollow-Ground Stiletto Blade w/ Deep 45-Deg Chamfered Ports & Slots (`Z = 218..432`)!
    z_bl0 = 218.0
    bl_len = 214.0

    def stiletto_prof(u: float):
        if u < 0.08:
            w = 18.8 * (1.0 - 0.06 * (u / 0.08))
        else:
            t = (u - 0.08) / 0.92
            w = 17.6 * (1.0 - 0.90 * (t ** 1.06))
        ht = 7.0 * (1.0 - 0.64 * (u ** 0.95))
        if 0.07 < u < 0.84:
            tf = (u - 0.07) / 0.77
            fw = 0.42 * (1.0 - 0.25 * tf)
            fd = 0.42 * (math.sin(math.pi * tf) ** 0.38)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, stiletto_prof, section_kind="hex_fuller", n_steps=116)
    port_cuts = []
    for zp, rp in ((242.0, 3.2), (255.0, 2.6), (266.0, 2.0)):
        ths_p = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
        poly_p = [(rp * math.cos(a), zp + rp * math.sin(a)) for a in ths_p]
        port_cuts.append(dg.make_beveled_xz_cutter(poly_p, half_depth_y=12.0, bevel_out=1.40, bevel_y=1.3))
    slot_cuts = dg.build_skeletonized_slot_cutters([
        (0.0, 275.0, 314.0, 2.3),
        (0.0, 322.0, 356.0, 1.75),
        (0.0, 364.0, 388.0, 1.20),
    ], half_depth_y=12.0, bevel_out=1.25)
    blade = dg.batch_diff(blade, [*port_cuts, slot_cuts])
    return dg.batch_union([pom, grip_core, *straps, *rivets, *collars, guard, blade])


def build_b4_abyssal_bone_r06() -> mf.Manifold:
    """
    R06 MASSIVE UPGRADE for C07 Abyssal Bone & Coral (Kills Melted Wax & Swiss Cheese!):
      - TWO-STAGE HYBRID ANATOMY:
        * Stage 1 (Volumetric SDF `smax` w/ LIGHT `taubin_steps=5` + `edge_length=1.08mm`):
          Builds organic webbed ossified crotch fillets AND **ELONGATED SLIT MARROW
          FENESTRATIONS** (kills circular Swiss-cheese drill holes!).
        * Stage 2 (Post-Taubin Razor-Crisp Anatomical Overlays!):
          Unions **needle-tapered bone talons (`tip -> 0.55 mm`, kills blunt fingertips!)**,
          **crisp stacked vertebral spinous crests**, **taut longitudinal sinew/tendon cords**,
          and **distinct overlapping jagged socketed bone rib-plates** clasping a razor-faceted
          hollow-ground curved claw blade!
    """
    # STAGE 1: Tight, High-Fidelity Volumetric SDF Webbed Core (`taubin_steps=5`, NO wax melting!)
    curves = []
    s_g = np.linspace(0.0, 1.0, 48)
    z_g = 30.0 + s_g * 132.0
    cx_g = 7.5 * np.sin(math.pi * s_g) + 3.5 * (1.0 - s_g)
    r_g = 8.4 + 2.2 * np.cos(10.0 * math.pi * s_g) + 2.2 * ((2.0 * s_g - 1.0) ** 2)
    curves.append((np.column_stack([cx_g, np.zeros_like(z_g), z_g]), r_g))

    # Gnarled webbed base of pommel & asymmetric reef-bone crossguard (roots ONLY — needle tips added crisp in Stage 2!)
    p_m = dg.sample_bezier_3d([4.0, 0.0, 40.0], [0.0, 0.0, 26.0], [-12.0, 0.0, 15.0], [-24.0, 0.0, 9.0], 12)
    p_s2 = dg.sample_bezier_3d([3.0, 0.0, 34.0], [12.0, -1.5, 24.0], [18.0, -1.5, 16.0], [21.0, 0.0, 11.0], 10)
    g_up1 = dg.sample_bezier_3d([2.0, 0.0, 158.0], [22.0, 0.0, 162.0], [42.0, 0.0, 182.0], [48.0, 0.0, 206.0], 14)
    g_up2 = dg.sample_bezier_3d([24.0, 0.0, 168.0], [40.0, 1.5, 174.0], [52.0, 0.8, 184.0], [58.0, 0.0, 194.0], 10)
    g_up3 = dg.sample_bezier_3d([8.0, 0.0, 138.0], [23.0, 0.0, 148.0], [34.0, 0.0, 162.0], [40.0, 0.0, 178.0], 10)
    g_dn1 = dg.sample_bezier_3d([-2.0, 0.0, 158.0], [-22.0, 0.0, 152.0], [-40.0, 0.0, 156.0], [-48.0, 0.0, 168.0], 14)
    g_dn2 = dg.sample_bezier_3d([-22.0, 0.0, 154.0], [-34.0, 0.0, 144.0], [-40.0, 0.0, 134.0], [-37.0, 0.0, 124.0], 10)
    g_hub = np.array([[-11.0, 0.0, 160.0], [0.0, 0.0, 164.0], [13.0, 0.0, 168.0]])
    curves.extend([
        (p_m, np.linspace(9.2, 3.6, 12)),
        (p_s2, np.linspace(5.6, 2.8, 10)),
        (g_up1, np.linspace(11.0, 4.0, 14)),
        (g_up2, np.linspace(6.8, 3.0, 10)),
        (g_up3, np.linspace(6.2, 4.0, 10)),
        (g_dn1, np.linspace(10.2, 3.8, 14)),
        (g_dn2, np.linspace(6.4, 3.0, 10)),
        (g_hub, np.array([10.0, 11.4, 10.4])),
    ])

    # ELONGATED SLIT MARROW FENESTRATIONS (thin stretched organic slits aligned along bone growth — ZERO round Swiss cheese!)
    slit_pores = [
        (24.0, 0.0, 163.0, 2.4, 16.0, 8.8),
        (36.0, 0.0, 178.0, 2.0, 16.0, 7.4),
        (-24.0, 0.0, 152.0, 5.8, 16.0, 2.2),
        (-33.0, 0.0, 146.0, 2.0, 16.0, 5.2),
        # Longitudinal marrow grooves recessed into grip flanks
        (5.5, 9.2, 74.0, 2.0, 3.2, 13.5),
        (5.5, -9.2, 74.0, 2.0, 3.2, 13.5),
        (7.2, 9.0, 112.0, 2.0, 3.2, 13.5),
        (7.2, -9.0, 112.0, 2.0, 3.2, 13.5),
    ]
    organic_core = dg.build_smax_organic_skeleton(
        curves, blend_k=5.8, pores_xyzr=slit_pores, pore_k=1.4,
        flute_amp=0.68, flute_freq=0.62, edge_length=1.10, taubin_steps=5, max_tris=145_000,
    )

    # STAGE 2 (POST-TAUBIN RAZOR-CRISP ANATOMICAL OVERLAYS — Kills melted wax & blunt fingertips!)
    crisp_parts: list[mf.Manifold] = []

    # (a) Needle-Sharp Tapered Bone Talons emerging cleanly out of EVERY SDF guard & pommel branch (`tip -> 0.55 mm`!)
    talon_specs = [
        # Upper dorsal antler main talon & fork talon
        (dg.sample_bezier_3d([34.0, 0.0, 174.0], [46.0, 0.0, 192.0], [54.0, 0.0, 214.0], [56.0, 0.0, 238.0], 26), 5.6, 0.55),
        (dg.sample_bezier_3d([44.0, 0.0, 176.0], [56.0, 0.8, 188.0], [66.0, 0.4, 200.0], [74.0, 0.0, 216.0], 22), 4.2, 0.55),
        # Lower ventral knuckle talon & hook talon
        (dg.sample_bezier_3d([-36.0, 0.0, 154.0], [-48.0, 0.0, 162.0], [-56.0, 0.0, 174.0], [-62.0, 0.0, 190.0], 24), 5.2, 0.55),
        (dg.sample_bezier_3d([-30.0, 0.0, 146.0], [-40.0, 0.0, 136.0], [-44.0, 0.0, 122.0], [-36.0, 0.0, 108.0], 22), 4.2, 0.55),
        # Pommel swept needle bone spurs
        (dg.sample_bezier_3d([-12.0, 0.0, 16.0], [-22.0, 0.0, 10.0], [-32.0, 0.0, 5.0], [-40.0, 0.0, 1.0], 22), 5.4, 0.55),
        (dg.sample_bezier_3d([-4.0, 0.0, 22.0], [-12.0, 3.8, 12.0], [-16.0, 4.2, 5.0], [-19.0, 1.8, 0.0], 18), 3.6, 0.55),
        (dg.sample_bezier_3d([12.0, 0.0, 22.0], [20.0, -2.0, 14.0], [26.0, -1.5, 8.0], [31.0, 0.0, 3.0], 18), 3.8, 0.55),
    ]
    for pts_t, r0, r1 in talon_specs:
        n_t = len(pts_t)
        crisp_parts.append(
            dg.sweep_3d_sculpted_arm(pts_t, np.linspace(r0, r1, n_t), np.linspace(r0 * 0.85, r1, n_t), profile="gothic_keel", taper_tip=False)
        )

    # (b) Crisp Stacked Vertebral Spinous Knuckle Crests + Taut Longitudinal Sinew Cords down the Grip!
    grip_c = dg.DaggerGripCarrier(
        32.0, 158.0, rx_mid=9.8, ry_mid=8.8, waist_pinch=0.08,
        curve_x_fn=lambda s: 7.5 * np.sin(math.pi * s) + 3.5 * (1.0 - s),
    )
    for k in range(5):
        sk = 0.14 + k * 0.18
        zk = 32.0 + sk * 126.0
        cxk = 7.5 * math.sin(math.pi * sk) + 3.5 * (1.0 - sk)
        # Sharp razor-keeled vertebral dorsal fin ridge!
        vp = dg.sample_bezier_3d([cxk + 5.0, 0.0, zk - 5.0], [cxk + 13.5, 0.0, zk - 1.0], [cxk + 17.5, 0.0, zk + 3.5], [cxk + 12.0, 0.0, zk + 9.5], 16)
        crisp_parts.append(dg.sweep_3d_sculpted_arm(vp, np.linspace(3.4, 0.7, 16), np.linspace(4.2, 0.8, 16), profile="gothic_keel"))
    # 6 taut longitudinal fibrous tendon cords spanning pommel -> guard cleanly!
    ts_s = np.linspace(0.0, 1.0, 64)
    zs_s = 34.0 + ts_s * 124.0
    for k in range(6):
        th0 = 2.0 * math.pi * k / 6.0 + 0.25
        ths_k = th0 + 0.18 * np.sin(3.0 * math.pi * ts_s + k)
        pts_k = grip_c.eval_xyz(ths_k, zs_s, 0.85 + 0.65 * np.cos(10.0 * math.pi * ts_s))
        crisp_parts.append(dg.sweep_3d_sculpted_arm(pts_k, 1.45, 1.35, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0)))

    # (c) Crisp Overlapping Jagged Socketed Rib-Spines Clasping BOTH Cheeks of the Lower Blade Forte!
    for sy in (+1.0, -1.0):
        # 3 distinct separated sharp rib-claws fanning over the lower blade root (kills blobby mass!)
        r1 = dg.sample_bezier_3d([6.0, sy * 7.8, 156.0], [16.0, sy * 8.4, 180.0], [26.0, sy * 6.0, 208.0], [32.0, sy * 1.8, 236.0], 24)
        r2 = dg.sample_bezier_3d([0.0, sy * 8.5, 158.0], [6.0, sy * 8.2, 180.0], [12.0, sy * 5.6, 202.0], [16.0, sy * 1.6, 222.0], 22)
        r3 = dg.sample_bezier_3d([-6.0, sy * 7.6, 156.0], [-12.0, sy * 7.2, 176.0], [-8.0, sy * 4.8, 194.0], [-2.0, sy * 1.6, 208.0], 20)
        crisp_parts.append(dg.sweep_3d_sculpted_arm(r1, np.linspace(3.4, 0.65, 24), np.linspace(2.8, 0.6, 24), profile="gothic_keel"))
        crisp_parts.append(dg.sweep_3d_sculpted_arm(r2, np.linspace(3.0, 0.65, 22), np.linspace(2.6, 0.6, 22), profile="gothic_keel"))
        crisp_parts.append(dg.sweep_3d_sculpted_arm(r3, np.linspace(2.8, 0.65, 20), np.linspace(2.4, 0.6, 20), profile="gothic_keel"))

    # STAGE 3: Razor-Beveled Hollow-Ground Curved Claw Blade w/ Deep Twin Bone-Fuller & Sharp Predatory Spines!
    z_bl0 = 158.0
    bl_len = 242.0

    def _cx_w(u: float) -> Tuple[float, float]:
        cx = 16.5 * math.sin(1.22 * math.pi * u) - 19.0 * (u ** 2.1)
        w = 23.8 * (1.0 - 0.89 * (u ** 1.28)) * (1.0 + 0.16 * math.sin(math.pi * u))
        return cx, w

    def abyssal_prof(u: float):
        cx, w = _cx_w(u)
        ht = 7.2 * (1.0 - 0.60 * (u ** 1.05))
        if 0.12 < u < 0.82:
            tf = (u - 0.12) / 0.70
            fw = 0.32 * (1.0 - 0.25 * tf)
            fd = 0.50 * (math.sin(math.pi * tf) ** 0.65)
        else:
            fw, fd = 0.0, 0.0
        return cx - w, cx + w, cx + 0.24 * w, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=124, hollow_k=0.44)
    # Sharp needle-tipped predatory dorsal spines rising asymmetrically along the spine
    for u_t, len_s, r_s in ((0.22, 1.30, 1.10), (0.31, 0.90, 0.82), (0.40, 1.15, 0.96), (0.50, 0.76, 0.72), (0.59, 0.58, 0.58)):
        cx_t, w_t = _cx_w(u_t)
        z_t = z_bl0 + u_t * bl_len
        x_root = cx_t + w_t * 0.66
        t_pts = dg.sample_bezier_3d(
            [x_root - 3.5, 0.0, z_t - 4.5 * len_s], [x_root + 7.5 * len_s, 0.0, z_t - 1.0 * len_s],
            [x_root + 14.5 * len_s, 0.0, z_t - 5.5 * len_s], [x_root + 19.0 * len_s, 0.0, z_t - 15.0 * len_s], 20,
        )
        crisp_parts.append(dg.sweep_3d_sculpted_arm(t_pts, np.linspace(4.2 * r_s, 0.55, 20), np.linspace(3.4 * r_s, 0.55, 20), profile="gothic_keel"))

    # Elongated bone-slit fenestrations through lower blade fuller
    fen_cuts = []
    for u_f, dz_f, hw_f in ((0.24, 15.5, 3.0), (0.39, 11.5, 2.2)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.10 * wf
        poly_f = [(xc, zf - dz_f), (xc + hw_f, zf - 0.25 * dz_f), (xc + hw_f * 0.72, zf + 0.45 * dz_f),
                  (xc, zf + dz_f), (xc - hw_f * 0.72, zf + 0.45 * dz_f), (xc - hw_f, zf - 0.25 * dz_f)]
        fen_cuts.append(dg.make_beveled_xz_cutter(poly_f, half_depth_y=12.0, bevel_out=1.15, bevel_y=1.4))

    blade = dg.batch_diff(blade, fen_cuts)
    return dg.batch_union([organic_core, *crisp_parts, blade])


# ==============================================================================
# ROUND 07: COLLECTOR-PROP LOCK (`8.8–9.2+/10` TARGET ACROSS ALL 4 BENCHMARKS!)
# (Surgical precision execution of EVERY single R06 final micro-polish fix!)
# ==============================================================================
def build_b1_cathedral_r07() -> mf.Manifold:
    """
    R07 Collector-Prop Lock for C01 Cathedral Reliquary:
      - Re-proportioned authoritative silhouette: guard narrowed `186.5 -> ~150 mm` (`pass=True`!)
        AND blade shoulder/ricasso widened `+24%` (`27.6 mm` shoulder) with stepped Gothic arch bolster!
      - Proper 17mm flared Gothic Quatrefoil / Fleur-de-Lis Quillon Finials (kills chopped block ends!)
      - High-res `segs=96` smooth collars + crenellated beaded Gothic crown ring crowning the spire pommel!
    """
    # 1. 8-Sided Gothic Reliquary Lantern Spire Pommel + Crenellated Beaded Crown Ring (`Z = 0..60`)
    pom_parts: list[mf.Manifold] = []
    pom_parts.append(
        dg.revolve_profile_rz(
            [
                (0.0, 41.0), (15.0, 41.0), (19.6, 44.2), (17.8, 47.0),
                (21.2, 50.2), (21.2, 52.6), (17.4, 55.6), (14.8, 60.5), (0.0, 60.5),
            ],
            segs=96, scale_x=1.08, scale_y=0.84,
        )
    )
    # Beaded Gothic crenellated crown ring right at pommel-to-grip collar (`Z = 52.5`)!
    pom_parts.append(dg.build_oval_twisted_rope_ring(52.5, 19.6, 15.2, n_twists=24, strand_r=1.35))
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        pom_parts.append(
            mf.Manifold.cube([3.2, 3.2, 4.2], center=True)
            .rotate([0.0, 0.0, math.degrees(ang)])
            .translate([20.2 * math.cos(ang), 15.8 * math.sin(ang), 49.5])
        )
    pom_parts.append(
        dg.revolve_profile_rz(
            [(0.0, 0.0), (1.4, 3.2), (6.8, 14.5), (10.2, 24.5), (9.0, 39.0), (13.8, 44.0), (0.0, 44.0)],
            segs=8, scale_x=1.06, scale_y=0.84,
        ).rotate([0.0, 0.0, 22.5])
    )
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        ang = math.radians(ang_deg)
        sx, sy = math.cos(ang), math.sin(ang)
        r_sc = 18.6 if abs(sx) > 0.5 else 14.6
        pts = dg.sample_bezier_3d(
            [sx * r_sc * 1.02, sy * r_sc * 1.02, 48.0],
            [sx * r_sc * 1.25, sy * r_sc * 1.25, 34.0],
            [sx * r_sc * 0.72, sy * r_sc * 0.72, 16.0],
            [sx * 2.0, sy * 2.0, 2.5], n=32,
        )
        pom_parts.append(
            dg.sweep_3d_sculpted_arm(
                pts, np.linspace(4.0, 1.6, 32), np.linspace(3.8, 1.5, 32),
                profile="gothic_keel", ref_normal=(-sy, sx, 0.0),
            )
        )
        p_kn = pts[10]
        pom_parts.append(
            dg.revolve_profile_rz([(0.0, 0.0), (0.8, 2.0), (3.6, 11.0), (4.2, 14.0), (3.2, 18.0), (0.0, 18.5)], segs=6)
            .translate([float(p_kn[0]), float(p_kn[1]), float(p_kn[2]) - 13.5])
        )
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        a0, a1, am = math.radians(ang_deg - 45.0), math.radians(ang_deg + 45.0), math.radians(ang_deg)
        p0 = [18.4 * math.cos(a0), 14.4 * math.sin(a0), 39.0]
        p1 = [18.4 * math.cos(a1), 14.4 * math.sin(a1), 39.0]
        pm = [15.8 * math.cos(am), 12.4 * math.sin(am), 20.0]
        arc1 = dg.sample_bezier_3d(p0, [0.45*p0[0]+0.55*pm[0], 0.45*p0[1]+0.55*pm[1], 32.0], pm, pm, n=16)
        arc2 = dg.sample_bezier_3d(p1, [0.45*p1[0]+0.55*pm[0], 0.45*p1[1]+0.55*pm[1], 32.0], pm, pm, n=16)
        pom_parts.append(dg.sweep_3d_sculpted_arm(arc1, 2.6, 2.4, profile="gothic_keel"))
        pom_parts.append(dg.sweep_3d_sculpted_arm(arc2, 2.6, 2.4, profile="gothic_keel"))
    pom_parts.append(dg.revolve_profile_rz([(0.0, 0.0), (3.6, 5.0), (1.8, 10.5), (0.0, 10.5)], segs=8))
    pom = dg.batch_union(pom_parts)

    # 2. Hourglass-Waisted Gothic Clustered-Colonnette Grip + High-Res `segs=96` Collars (`Z = 56..168`)
    grip_c = dg.DaggerGripCarrier(
        56.0, 168.0, rx_mid=13.4, ry_mid=10.0, waist_pinch=0.0,
        rx_fn=lambda s: 13.2 + 3.8 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 9.8 + 2.9 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.38, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(61.5, 14.0, 16.8, 12.8, style="cathedral_stepped", segs=96)
    r_bot = dg.build_oval_twisted_rope_ring(68.8, 15.4, 11.6, n_twists=20, strand_r=1.30)
    f_top = dg.build_oval_ferrule_collar(162.5, 14.5, 17.8, 13.6, style="cathedral_stepped", segs=96)
    r_top = dg.build_oval_twisted_rope_ring(155.2, 15.8, 12.0, n_twists=20, strand_r=1.30)

    # 3. Re-Proportioned Cambered Gothic Crossguard (`~150 mm` total span!) w/ Flared Quatrefoil Finials!
    z_gc = 180.0
    # Narrowed from 70mm -> 56mm wing root so total guard with 18mm quatrefoil finials hits exact `~150 mm`!
    u_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc + 12.0], [18.0, 0.0, z_gc + 10.5], [38.0, 0.0, z_gc + 12.5], [56.0, 0.0, z_gc + 16.8], n=36)
    l_pts = dg.sample_bezier_3d([0.0, 0.0, z_gc - 12.0], [18.0, 0.0, z_gc - 11.0], [38.0, 0.0, z_gc - 3.5], [56.0, 0.0, z_gc + 4.8], n=36)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(4.0, 2.8, 36), np.linspace(10.0, 6.4, 36), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(4.2, 2.8, 36), np.linspace(10.0, 6.4, 36), profile="gothic_keel")
    u_lip = dg.sweep_3d_sculpted_arm(u_pts + np.array([0.0, 0.0, 2.2]), np.linspace(2.2, 1.6, 36), np.linspace(8.2, 4.8, 36), profile="gothic_keel")

    wing_poly = [(16.0, z_gc - 11.0), (55.5, z_gc + 4.5), (55.5, z_gc + 16.5), (16.0, z_gc + 11.5)]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 9.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 4.6, 0.0])
    lancet_cuts, mullions = [], []
    for xc, hw, zb, zt in ((26.8, 4.3, z_gc - 7.8, z_gc + 8.6), (38.8, 4.1, z_gc - 4.0, z_gc + 10.6), (49.5, 3.6, z_gc + 0.4, z_gc + 12.8)):
        h = zt - zb
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.42 * h), (xc + hw * 0.72, zb + 0.56 * h),
            (xc + hw * 0.84, zb + 0.68 * h), (xc + hw * 0.48, zb + 0.86 * h), (xc, zt),
            (xc - hw * 0.48, zb + 0.86 * h), (xc - hw * 0.84, zb + 0.68 * h),
            (xc - hw * 0.72, zb + 0.56 * h), (xc - hw, zb + 0.42 * h),
        ]
        lancet_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=12.0, bevel_out=1.05, bevel_y=2.0))
    for xm, zb_m, zt_m in ((32.8, z_gc - 8.0, z_gc + 11.2), (44.2, z_gc - 3.8, z_gc + 13.0)):
        m_pts = np.array([[xm, 0.0, zb_m], [xm, 0.0, 0.5*(zb_m+zt_m)], [xm, 0.0, zt_m]])
        mullions.append(dg.sweep_3d_sculpted_arm(m_pts, 1.85, 7.0, profile="gothic_keel"))
    wing_web = dg.batch_union([dg.batch_diff(wing_web, lancet_cuts), *mullions])

    # Flared 18mm Tall Gothic Quatrefoil / Fleur-de-Lis Quillon Finial (kills chopped block end!)
    z_fin = z_gc + 10.8
    fin_collar = dg.revolve_profile_rz(
        [(0.0, 0.0), (8.2, 0.8), (8.8, 3.2), (5.8, 5.2), (7.6, 8.2), (3.0, 15.5), (0.0, 19.5)],
        segs=8, scale_x=0.78, scale_y=1.18,
    ).rotate([0.0, 82.0, 0.0]).translate([55.0, 0.0, z_fin])
    # Sweeping upper & lower fleur-de-lis finial petals framing the spear tip!
    p_up = dg.sample_bezier_3d([57.0, 0.0, z_fin + 3.0], [62.0, 0.0, z_fin + 12.0], [67.0, 0.0, z_fin + 15.0], [63.5, 0.0, z_fin + 19.5], 20)
    p_dn = dg.sample_bezier_3d([57.0, 0.0, z_fin - 3.0], [62.0, 0.0, z_fin - 11.5], [66.5, 0.0, z_fin - 14.0], [63.0, 0.0, z_fin - 18.0], 20)
    q_med = fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=6.8, z_outer=5.6, z_foils=4.2)
    q_fin = dg.orient_xy_relief_to_xz_bilateral(q_med, 62.5, z_fin + 1.0, y_offset=0.0, mirror_both_sides=True)
    fin_petals = dg.batch_union([
        dg.sweep_3d_sculpted_arm(p_up, np.linspace(3.0, 0.8, 20), np.linspace(3.6, 0.9, 20), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_dn, np.linspace(3.0, 0.8, 20), np.linspace(3.6, 0.9, 20), profile="gothic_keel", taper_tip=True),
        q_fin,
    ])
    wing_r = dg.batch_union([u_beam, u_lip, l_beam, wing_web, fin_collar, fin_petals])

    # 3-Tier Deep Z-Parallax Rose Window Hub (`segs=96` smooth inner recess!)
    hub_outer = dg.revolve_profile_rz(
        [(0.0, -12.6), (19.5, -12.6), (23.4, -8.8), (23.4, 8.8), (19.5, 12.6), (0.0, 12.6)], segs=8,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    hub_recess = mf.Manifold.cylinder(6.8, 17.6, 16.0, circular_segments=72).rotate([90.0, 0.0, 0.0]).translate([0.0, 14.0, z_gc])
    hub_shell = dg.batch_diff(hub_outer, [hub_recess, dg.mirror_y(hub_recess)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=17.4, z_t1=5.4, z_t2=3.8, z_t3=2.6)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=6.2, mirror_both_sides=True)
    center_boss = dg.revolve_profile_rz(
        [(0.0, -13.8), (3.4, -12.4), (5.5, -9.8), (5.5, 9.8), (3.4, 12.4), (0.0, 13.8)], segs=8
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])
    hub_core = dg.batch_union([hub_shell, rose_bilat, center_boss])

    # Broad Stepped Beveled Gothic Arch Ricasso Chappe bridging rose hub into wider blade!
    langet = dg.revolve_profile_rz(
        [(0.0, 192.0), (23.5, 192.0), (20.5, 204.0), (13.0, 216.0), (0.0, 223.0)],
        segs=8, scale_x=1.22, scale_y=0.52,
    )
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, langet])

    # 4. Authoritative +24% Wider Gothic Cinquedea/Dirk Hollow-Ground Blade (`Z = 194..434`)!
    z_bl0 = 194.0
    bl_len = 240.0

    def blade_prof(u: float):
        if u < 0.08:
            w = 20.5 + 2.2 * (u / 0.08)
        elif u < 0.13:
            t = (u - 0.08) / 0.05
            w = 22.7 + 5.3 * (t * t * (3.0 - 2.0 * t))
        else:
            t = (u - 0.13) / 0.87
            # Authoritative broad-shouldered Gothic taper (`28.0 mm` half-w -> razor point!)
            w = 28.0 * (1.0 - 0.92 * (t ** 1.15))
        ht = 7.4 * (1.0 - 0.65 * (u ** 1.05))
        if 0.10 < u < 0.84:
            tf = (u - 0.10) / 0.74
            fw = 0.28 * (1.0 - 0.28 * tf)
            fd = 0.52 * (math.sin(math.pi * tf) ** 0.56)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=124, hollow_k=0.44)
    lancet_poly = [
        (0.0, 226.0), (3.4, 232.0), (3.6, 264.0), (2.5, 274.0), (0.0, 282.0),
        (-2.5, 274.0), (-3.6, 264.0), (-3.4, 232.0),
    ]
    win_cut = dg.make_beveled_xz_cutter(lancet_poly, half_depth_y=12.0, bevel_out=1.35, bevel_y=1.6)
    oc_poly = [(0.0, 288.0), (2.7, 295.0), (0.0, 302.0), (-2.7, 295.0)]
    oc_cut = dg.make_beveled_xz_cutter(oc_poly, half_depth_y=12.0, bevel_out=1.10, bevel_y=1.4)
    blade = dg.batch_diff(blade, [win_cut, oc_cut])
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b2_norse_seax_r07() -> mf.Manifold:
    """
    R07 Collector-Prop Lock for C03 Norse Runic Seax:
      - Kills sphere-cluster bear-paw pommel -> SLEEK ARCHED WEDGE-SECTION 5-LOBED MIGRATION-ERA
        VIKING BOAT-CAP POMMEL w/ crisp deep inlaid silver-wire channel dividers!
      - Kills jagged spine-edge artifact -> Hammer-peen dimples clamped strictly >= 3.5 mm INSIDE
        the spine edge so the outer spine silhouette is 100% RAZOR-TRUE!
      - Kills hooked scimitar tip -> AUTHENTIC STRAIGHT-SPINE BROKEN-BACK SEAX CLIP-POINT + +15%
        wider stocky Norse warrior blade belly!
    """
    # 1. Authentic Migration-Era Arched Wedge-Section 5-Lobed Viking Boat-Cap Pommel (`Z = 0..42`)!
    # Built as ONE continuous sculpted broad arched wedge dome carved with 4 crisp vertical divider grooves!
    pom_parts: list[mf.Manifold] = []
    # Lower arched bronze pommel-guard boat bar (`Z = 31..39`, span `64 mm`)
    pts_pbar = dg.sample_bezier_3d([-33.0, 0.0, 36.5], [-15.0, 0.0, 32.0], [15.0, 0.0, 32.0], [33.0, 0.0, 36.5], 40)
    us_p = np.linspace(-1.0, 1.0, 40)
    pom_parts.append(
        dg.sweep_3d_sculpted_arm(
            pts_pbar, 4.4 * (1.0 - 0.25 * us_p**2), 11.4 * (1.0 - 0.28 * us_p**2), profile="forged_octagonal"
        )
    )
    # Continuous arched cocked-hat wedge crown (`Z = 0..33`), lofted along X from `-31 -> +31`!
    xs_cap = np.linspace(-30.5, 30.5, 65)
    cap_rings = []
    for xv in xs_cap:
        u = xv / 30.5  # -1..+1
        au = abs(u)
        # Smooth Migration-era cocked-hat arch silhouette + gentle 5-lobe crown scallops (NO spheres!)
        arch = math.sqrt(max(0.02, 1.0 - 0.92 * (u * u)))
        # Subtle crisp stepped lobe heights: center crown (au<0.28), mid lobes (0.34..0.64), outer ears (0.70..1.0)
        lobe_notch = (
            1.6 * math.exp(-(((au - 0.30) / 0.045) ** 2))
            + 1.8 * math.exp(-(((au - 0.67) / 0.045) ** 2))
        )
        z_bot = 32.5 - 32.0 * (arch ** 0.85) + lobe_notch * 2.2
        z_top_c = 34.5 + 3.0 * (u * u)
        hy_base = 11.2 * (0.45 + 0.55 * arch)
        hy_mid = hy_base * 0.82
        hy_crest = max(1.2, 2.4 * arch)
        # Clean 8-point faceted wedge cross-section in YZ plane!
        zm = z_bot + 0.55 * (z_top_c - z_bot)
        ring = np.array([
            [xv, 0.0, z_bot],
            [xv, +hy_crest, z_bot + 1.2],
            [xv, +hy_mid, zm],
            [xv, +hy_base, z_top_c - 1.5],
            [xv, 0.0, z_top_c],
            [xv, -hy_base, z_top_c - 1.5],
            [xv, -hy_mid, zm],
            [xv, -hy_crest, z_bot + 1.2],
        ], dtype=np.float64)
        cap_rings.append(ring)
    cap_body = dg.loft_rings_manifold(cap_rings, cap_ends=True, name="viking_boat_cap")

    # Carve crisp deep divider V-grooves & inlaid twisted silver wires at the 4 lobe seams (`x = ±9.2, ±20.4`)!
    pom_wires = []
    for x_sep, u_s in ((9.2, 0.30), (20.4, 0.67)):
        arch_s = math.sqrt(max(0.05, 1.0 - 0.92 * u_s * u_s))
        z_low = 32.5 - 31.5 * (arch_s ** 0.85) + 2.2
        hy_s = 11.2 * (0.45 + 0.55 * arch_s)
        pts_w = dg.sample_bezier_3d(
            [x_sep, -hy_s * 0.96, 33.5], [x_sep, -hy_s * 0.82, z_low + 4.0],
            [x_sep, +hy_s * 0.82, z_low + 4.0], [x_sep, +hy_s * 0.96, 33.5], n=24
        )
        # Push crest cleanly down to `z_low`
        pts_w[:, 2] = z_low + (33.5 - z_low) * (np.linspace(-1.0, 1.0, 24) ** 2)
        w = dg.sweep_3d_sculpted_arm(pts_w, 1.45, 1.45, profile="round", ref_normal=(1.0, 0.0, 0.0))
        pom_wires.extend([w, dg.mirror_x(w)])
    pom_neck = dg.revolve_profile_rz([(0.0, 31.0), (18.4, 31.0), (16.8, 42.5), (0.0, 42.5)], segs=72, scale_x=1.18, scale_y=0.76)
    pom = dg.batch_union([*pom_parts, cap_body, *pom_wires, pom_neck])

    # 2. Flat-Strapped Recessed Darboux Norse Grip Seated INSIDE Heavy Flared Bronze Bolsters (`Z = 39..154`)
    grip_c = dg.DaggerGripCarrier(
        39.0, 154.0, rx_mid=14.6, ry_mid=10.4, waist_pinch=0.0,
        rx_fn=lambda s: 14.2 + 2.4 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 10.2 + 1.8 * ((2.0 * s - 1.0) ** 2),
    )
    grip_core = grip_c.build_core_manifold(n_theta=96, n_z=56)
    grip_plait = dg.build_oval_darboux_plait_grip(
        grip_c, n_pairs=4, turns=1.22, width_mm=5.8, thk_mm=1.65, weave_amp_mm=0.68,
        profile="stitched_brigandine", z_margin=6.5,
    )
    f_bot = dg.revolve_profile_rz(
        [(0.0, 37.0), (20.4, 37.0), (19.6, 42.5), (18.2, 47.0), (16.8, 50.5), (0.0, 50.5)],
        segs=84, scale_x=1.08, scale_y=0.78,
    )
    r_bot = dg.build_oval_twisted_rope_ring(49.5, 17.8, 12.8, n_twists=22, strand_r=1.20)
    f_top = dg.revolve_profile_rz(
        [(0.0, 143.5), (17.2, 143.5), (19.0, 147.5), (21.2, 153.5), (22.0, 159.0), (0.0, 159.0)],
        segs=84, scale_x=1.08, scale_y=0.78,
    )
    r_top = dg.build_oval_twisted_rope_ring(144.8, 18.2, 13.0, n_twists=22, strand_r=1.20)

    # 3. Forged Broad Saddle Viking Guard w/ Chisel-Beveled Flared Ends & Recessed Framed Triquetra Hub!
    z_gc = 162.0
    pts_g = dg.sample_bezier_3d([0.0, 0.0, z_gc], [18.0, 0.0, z_gc + 1.8], [38.0, 0.0, z_gc + 6.8], [52.0, 0.0, z_gc + 13.5], n=36)
    ts = np.linspace(0.0, 1.0, 36)
    hw_g = 12.2 * (1.0 - 0.36 * np.sin(0.85 * math.pi * ts))
    hh_g = 14.5 * (1.0 - 0.44 * (ts ** 1.05))
    g_arm = dg.sweep_3d_sculpted_arm(pts_g, hw_g, hh_g, profile="gothic_keel", taper_tip=False)
    g_cap = dg.revolve_profile_rz([(0.0, 0.0), (8.8, 0.0), (5.5, 4.2), (0.0, 5.2)], segs=4, scale_x=0.72, scale_y=1.28).rotate([0.0, 0.0, 45.0]).rotate([0.0, 68.0, 0.0]).translate([51.5, 0.0, z_gc + 13.5])

    q_us = np.linspace(0.32, 0.88, 44)
    q_pts_mid = np.array([np.interp(q_us, ts, pts_g[:, c]) for c in range(3)]).T
    q_braids = []
    for ph in (0.0, math.pi):
        z_osc = 3.0 * np.sin(3.0 * math.pi * (q_us - 0.32) / 0.56 + ph)
        y_osc = 10.6 * (1.0 - 0.34 * q_us) + 1.15 * np.cos(3.0 * math.pi * (q_us - 0.32) / 0.56 + ph)
        b_pts = np.column_stack([q_pts_mid[:, 0], y_osc, q_pts_mid[:, 2] + z_osc])
        b_r = dg.sweep_3d_sculpted_arm(b_pts, 1.40, 1.25, profile="forged_octagonal", ref_normal=(0.0, 1.0, 0.0))
        q_braids.append(dg.mirror_xy_quad(b_r))

    hub_outer = dg.revolve_profile_rz(
        [(0.0, -15.6), (17.5, -15.6), (21.5, -11.8), (21.5, 11.8), (17.5, 15.6), (0.0, 15.6)],
        segs=8, scale_x=1.18, scale_y=0.95,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc + 2.0])
    hub_pocket = mf.Manifold.cylinder(4.2, 14.5, 13.4, circular_segments=48).rotate([90.0, 0.0, 0.0]).translate([0.0, 16.0, z_gc + 2.0])
    hub_frame = dg.batch_diff(hub_outer, [hub_pocket, dg.mirror_y(hub_pocket)])
    triq_flat = nk.make_over_under_triquetra_flat(
        cx=0.0, cy=0.0, radius=12.6, z_mid=2.5, z_amp=1.08, half_w=1.60, half_thick=1.30, include_ring=True
    )
    triq_bilat = dg.orient_xy_relief_to_xz_bilateral(triq_flat, 0.0, z_gc + 2.0, y_offset=11.6, mirror_both_sides=True)
    blade_seat = mf.Manifold.cube([48.0, 16.8, 11.0], center=True).translate([1.2, 0.0, z_gc + 10.5])
    guard = dg.batch_union([g_arm, g_cap, dg.mirror_x(g_arm), dg.mirror_x(g_cap), *q_braids, hub_frame, triq_bilat, blade_seat])

    # 4. AUTHENTIC STRAIGHT-SPINE BROKEN-BACK SEAX BLADE (`Z = 166..400`, RAZOR-CLEAN SPINE EDGE!)
    z_bl0 = 166.0
    bl_len = 234.0

    def seax_prof(u: float):
        # Broad stocky cutting edge rising gently straight toward centered tip (NO hooked scimitar curve!)
        if u < 0.07:
            x_cut = -16.5 if u < 0.04 else (-16.5 - 9.5 * ((u - 0.04) / 0.03) ** 2.0)
        elif u <= 0.64:
            t = (u - 0.07) / 0.57
            x_cut = -26.0 + 4.5 * (t ** 1.35)
        else:
            t = (u - 0.64) / 0.36
            x_cut = -21.5 + 16.5 * (t ** 1.15)  # Ends cleanly around X = -5.0
        # Classic dead-straight dorsal spine (`+21.5 -> +23.5`) breaking sharply at u=0.64 straight down to tip!
        if u <= 0.64:
            x_sp = 21.5 + 2.0 * (u / 0.64)
        else:
            t = (u - 0.64) / 0.36
            x_sp = 23.5 * (1.0 - t) + (-3.0) * t
        x_ridge = x_sp - 0.42 * (x_sp - x_cut)
        ht = 7.2 * (1.0 - 0.50 * (u ** 1.25))
        if 0.08 < u < 0.60:
            tf = (u - 0.08) / 0.52
            fw = 0.28
            fd = 0.46 * (math.sin(math.pi * tf) ** 0.34)
        else:
            fw, fd = 0.0, 0.0
        return x_cut, x_sp, x_ridge, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, seax_prof, section_kind="single_edge_seax", n_steps=124)
    # Deep crisp V-chiseled Elder Futhark runes right inside the recessed fuller track
    runes_cut = dg.build_chiseled_rune_column_xz(
        runes=["FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "ALGIZ", "TIWAZ", "BERKANO", "OTHALA"],
        x_fn=lambda z: 3.4 + 2.2 * max(0.0, min(1.0, (z - z_bl0) / bl_len)),
        z_start=z_bl0 + 24.0, z_end=z_bl0 + 138.0,
        y_surf_fn=lambda z: 7.2 * (1.0 - 0.50 * (max(0.0, min(1.0, (z - z_bl0) / bl_len)) ** 1.25)) * 0.72,
        rune_h=9.8, rune_w=6.0, stroke_r=0.88, depth_y=1.68, mode="engrave",
    )
    # Surgical hammer-peen dimples STRICTLY >= 4.2 mm INSIDE the straight spine edge (100% razor-clean spine!)
    dimples_cut = dg.build_hammered_forge_dimples_xz(
        z_start=z_bl0 + 18.0, z_end=z_bl0 + 142.0,
        x_min_fn=lambda z: 11.2 + 1.0 * ((z - z_bl0) / bl_len),
        x_max_fn=lambda z: 16.5 + 1.2 * ((z - z_bl0) / bl_len),
        y_surf_fn=lambda z: 7.2 * (1.0 - 0.50 * (((z - z_bl0) / bl_len) ** 1.25)),
        n_rows=26, n_cols=2, dimple_r=3.6, dimple_depth=0.58, seed=107,
    )
    # 3 crisp clean chamfered V-filework notches ONLY on the lower third of the spine!
    notches = []
    for zn in (z_bl0 + 18.0, z_bl0 + 25.0, z_bl0 + 32.0):
        u = (zn - z_bl0) / bl_len
        x_sp = 21.5 + 2.0 * (u / 0.64)
        notches.append(mf.Manifold.cylinder(16.0, 1.5, 1.5, circular_segments=4).rotate([0.0, 0.0, 45.0]).rotate([90.0, 0.0, 0.0]).translate([x_sp + 0.5, 8.0, zn]))
    blade = dg.batch_diff(blade, [runes_cut, dimples_cut, *notches])
    return dg.batch_union([pom, grip_core, grip_plait, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b3_clockwork_stiletto_r07() -> mf.Manifold:
    """
    R07 Collector-Prop Lock for C05 Clockwork Astrolabe Stiletto (`9.2+/10` target!):
      - Kills lathe-cone quillon pins -> STEPPED WATCH-CROWN LUGS (fluted gear watch-crown
        cylinder cradled by twin chamfered bracket cheeks flaring tangentially off the bezel!)
      - Curved lower skirt on bolted ricasso yoke flowing tangentially into circular astrolabe!
      - Crisp overlapping-edge helical leather wrap separated by proud `0.85 mm` round brass wire!
      - High-res `segs=144` bezel & armillary hoops (`~110k+ tris`) — zero chord faceting!
    """
    from cosplaydad.cad.libs import clockwork_horology as ck
    from cosplaydad.cad.libs.celtic_knotwork_weave import sweep_darboux_celtic_ribbon
    import dagger_archetypes_sdk as das

    # 1. High-Res `segs=128` Dense Gyroscope Armillary Sphere Pommel w/ Inner Spoked Brass Wheel!
    pom_parts: list[mf.Manifold] = []
    zc_p, or_p = 26.0, 20.0

    def _hr_ring(r_m: float, hw: float, hh: float) -> mf.Manifold:
        ths = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
        pts = np.column_stack([r_m * np.cos(ths), np.zeros(112), r_m * np.sin(ths)])
        return dg.sweep_3d_sculpted_arm(pts, hw, hh, profile="cnc_hex", ref_normal=(0.0, 1.0, 0.0), closed_loop=True)

    cage = dg.batch_union([
        _hr_ring(or_p, 2.3, 2.3),
        _hr_ring(or_p - 2.0, 1.85, 1.85).rotate([0.0, 0.0, 56.0]),
        _hr_ring(or_p - 2.0, 1.85, 1.85).rotate([0.0, 0.0, -56.0]),
        _hr_ring(or_p - 3.4, 1.8, 1.7).rotate([90.0, 0.0, 0.0]).rotate([18.0, -14.0, 0.0]),
        mf.Manifold.sphere(or_p * 0.42, circular_segments=40),
        mf.Manifold.cylinder(or_p * 2.15, 2.3, 2.3, circular_segments=24).translate([0.0, 0.0, -or_p * 1.05]),
    ]).translate([0.0, 0.0, zc_p])
    pom_gear = dg.build_involute_gear_xz(0.0, zc_p, module=1.15, n_teeth=14, half_thick_y=2.6, n_spokes=5, rim_width=1.8, hub_r=4.2)
    finial = dg.revolve_profile_rz([(0.0, 0.0), (1.8, 2.0), (4.8, 4.8), (2.4, 7.6), (6.0, 9.2), (0.0, 9.2)], segs=48)
    neck = dg.revolve_profile_rz(
        [(0.0, 42.5), (7.8, 42.5), (9.8, 45.5), (8.2, 48.0), (12.8, 50.5), (15.4, 53.0), (14.0, 56.5), (0.0, 56.5)], segs=72
    )
    pom = dg.batch_union([cage, pom_gear, finial, neck])

    # 2. Crisp Overlapping Helical Leather Wrap + Proud `0.85 mm` Round Brass Wire Seam + Breguet Collars!
    grip_c = dg.DaggerGripCarrier(52.0, 162.0, rx_mid=14.6, ry_mid=13.0, waist_pinch=0.14)
    grip_core = grip_c.build_core_manifold(n_theta=112, n_z=72)
    ts_s = np.linspace(0.0, 1.0, 140)
    zs_s = 63.0 + ts_s * 88.0
    env_s = np.minimum(1.0, np.minimum(ts_s, 1.0 - ts_s) / 0.05)
    straps, wires, rivets = [], [], []
    for k in range(2):
        ph = math.pi * k
        us_k = ph + 2.0 * math.pi * 2.5 * ts_s
        # Crisp flat-beveled leather strap ribbon (`beveled_bar`!)
        straps.append(
            sweep_darboux_celtic_ribbon(
                np.column_stack([us_k, zs_s, 0.28 * env_s]), grip_c,
                width_mm=5.4, thk_mm=1.45, profile="beveled_bar", closed=False, n_profile=20,
            )
        )
        # Proud crisp `0.90 mm` round brass wire running right along the seam edge between wraps!
        pts_wire = grip_c.eval_xyz(us_k + 0.42, zs_s, 0.85 * env_s)
        wires.append(dg.sweep_3d_sculpted_arm(pts_wire, 0.90 * (0.4 + 0.6 * env_s), 0.90 * (0.4 + 0.6 * env_s), profile="round", ref_normal=(0.0, 0.0, 1.0)))
        for t_r in np.linspace(0.08, 0.92, 11):
            ur = ph + 2.0 * math.pi * 2.5 * t_r
            zr = 63.0 + t_r * 88.0
            p_r = grip_c.eval_xyz(np.array([ur]), np.array([zr]), 1.05)[0]
            rivets.append(mf.Manifold.sphere(1.05, circular_segments=12).translate(p_r.tolist()))

    collars = []
    for zc, hh in ((57.5, 13.5), (156.5, 14.5)):
        rx, ry, _ = grip_c.radii_and_cx(np.array([zc]))
        rx0, ry0 = float(rx[0]) + 1.4, float(ry[0]) + 1.4
        c_car = dg.DaggerGripCarrier(zc - 0.5 * hh, zc + 0.5 * hh, rx_mid=rx0 * 1.08, ry_mid=ry0 * 1.08, waist_pinch=0.04)
        knurled = c_car.build_core_manifold(n_theta=128, n_z=18, flute_count=32, flute_depth=0.95)
        fl_bot = dg.build_oval_ferrule_collar(zc - 0.40 * hh, 3.6, rx0 * 1.06, ry0 * 1.06, style="cnc_chamfer", segs=96)
        fl_top = dg.build_oval_ferrule_collar(zc + 0.40 * hh, 3.6, rx0 * 1.06, ry0 * 1.06, style="cnc_chamfer", segs=96)
        collars.extend([knurled, fl_bot, fl_top])

    # 3. High-Res `segs=144` 5-Layer Haute-Horology Astrolabe Guard w/ Stepped Watch-Crown Lugs!
    z_gc = 182.0
    ths = np.linspace(0.0, 2.0 * math.pi, 144, endpoint=False)
    pts_outer = np.column_stack([33.0 * np.cos(ths), np.zeros(144), z_gc + 33.0 * np.sin(ths)])
    outer_bezel = dg.sweep_3d_sculpted_arm(pts_outer, 3.6, 5.4, profile="cnc_hex", closed_loop=True)
    pts_inner = np.column_stack([25.8 * np.cos(ths), np.zeros(144), z_gc + 25.8 * np.sin(ths)])
    inner_bezel = dg.sweep_3d_sculpted_arm(pts_inner, 1.6, 3.2, profile="cnc_hex", closed_loop=True)

    hour_studs, bezel_screws = [], []
    for k in range(12):
        ang = math.radians(k * 30.0)
        p0 = [24.2 * math.cos(ang), 0.0, z_gc + 24.2 * math.sin(ang)]
        p1 = [34.2 * math.cos(ang), 0.0, z_gc + 34.2 * math.sin(ang)]
        hour_studs.append(dg.sweep_3d_sculpted_arm(np.array([p0, 0.5*(np.array(p0)+np.array(p1)), p1]), 1.45, 2.8, profile="cnc_hex"))
        if k % 3 != 0:
            sx, sz = 33.0 * math.cos(ang), z_gc + 33.0 * math.sin(ang)
            bezel_screws.append(das.build_cnc_hex_bolt_xz(sx, sz, 5.4, r_head=2.4, depth=1.6, bilateral=True))

    spine_z = mf.Manifold.cube([8.4, 3.2, 70.0], center=True).translate([0.0, 0.0, z_gc])
    bridge_x_back = mf.Manifold.cube([66.0, 2.0, 5.5], center=True).translate([0.0, 0.0, z_gc])
    swiss_main_flat = ck.make_swiss_curved_spoke_gear_flat(
        cx=0.0, cy=0.0, module=1.42, n_teeth=22, z_bot=-0.25, z_top=3.0,
        n_spokes=5, rim_width=2.3, hub_r=4.8, hub_z_extra=0.8, corbel_lower_teeth=0.0,
    ).scale([1.0 / ck.XC, 1.0, 1.0])
    swiss_main = dg.orient_xy_relief_to_xz_bilateral(swiss_main_flat, 0.0, z_gc, y_offset=0.0, mirror_both_sides=True)
    coax_pinion = dg.build_involute_gear_xz(0.0, z_gc, module=1.12, n_teeth=12, half_thick_y=4.8, n_spokes=0, rim_width=1.8, hub_r=4.2)
    sat_r = dg.build_involute_gear_xz(21.4, z_gc, module=1.08, n_teeth=12, half_thick_y=4.0, n_spokes=4, rim_width=1.6, hub_r=3.2, phase_rad=0.25)
    sat_diag = dg.build_involute_gear_xz(-13.5, z_gc + 15.5, module=0.95, n_teeth=11, half_thick_y=3.4, n_spokes=4, rim_width=1.5, hub_r=2.6)
    sat_diag_opp = dg.build_involute_gear_xz(+13.5, z_gc - 15.5, module=0.95, n_teeth=11, half_thick_y=3.4, n_spokes=4, rim_width=1.5, hub_r=2.6)

    br_pts = dg.sample_bezier_3d([-32.5, 5.8, z_gc], [-15.0, 6.4, z_gc + 7.5], [15.0, 6.4, z_gc - 7.5], [32.5, 5.8, z_gc], n=40)
    br_hw = 2.6 + 1.4 * np.exp(-((np.linspace(-1.0, 1.0, 40) / 0.35) ** 2))
    br_arm = dg.sweep_3d_sculpted_arm(br_pts, br_hw, np.full(40, 1.7), profile="cnc_hex")
    chaton_c = dg.revolve_profile_rz(
        [(0.0, -7.9), (3.8, -7.9), (5.2, -6.5), (6.4, -5.0), (6.4, 5.0), (5.2, 6.5), (3.8, 7.9), (0.0, 7.9)], segs=36
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])
    chaton_s = dg.revolve_profile_rz([(0.0, -6.6), (2.4, -6.6), (3.6, -4.8), (3.6, 4.8), (2.4, 6.6), (0.0, 6.6)], segs=24).rotate([90.0, 0.0, 0.0]).translate([21.4, 0.0, z_gc])

    # STEPPED WATCH-CROWN LUGS (fluted watch crown + twin chamfered tangential guard-cheek brackets! Kills cone pins!)
    crown_core = dg.revolve_profile_rz(
        [(0.0, 29.0), (5.2, 29.0), (6.2, 34.0), (4.6, 36.5), (7.4, 38.5), (7.4, 46.5), (5.4, 49.0), (3.4, 51.5), (0.0, 53.0)],
        segs=48,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_gc])
    # Fluted watch-crown gear band (`18` sharp winding-crown flutes!)
    crown_flutes = sp.make_involute_spur_gear_flat(0.0, 0.0, module=0.92, n_teeth=18, z_bot=0.0, z_top=7.6, n_spokes=0, hollow_spokes=False, x_comp=1.0)
    crown_flutes = crown_flutes.rotate([0.0, 90.0, 0.0]).translate([38.8, 0.0, z_gc])
    # Twin chamfered tangential lug-guard cheeks cradling the crown from the astrolabe rim!
    lug_up = dg.sample_bezier_3d([29.0, 0.0, z_gc + 14.5], [34.5, 0.0, z_gc + 10.5], [39.0, 0.0, z_gc + 8.5], [44.5, 0.0, z_gc + 7.5], 16)
    lug_dn = dg.sample_bezier_3d([29.0, 0.0, z_gc - 14.5], [34.5, 0.0, z_gc - 10.5], [39.0, 0.0, z_gc - 8.5], [44.5, 0.0, z_gc - 7.5], 16)
    lug_cheeks = dg.batch_union([
        dg.sweep_3d_sculpted_arm(lug_up, np.linspace(3.2, 2.0, 16), np.linspace(4.4, 3.0, 16), profile="cnc_hex"),
        dg.sweep_3d_sculpted_arm(lug_dn, np.linspace(3.2, 2.0, 16), np.linspace(4.4, 3.0, 16), profile="cnc_hex"),
    ])
    q_r = dg.batch_union([crown_core, crown_flutes, lug_cheeks])

    # Tangentially Curved Bolted Brass Ricasso Yoke hugging the astrolabe bezel cleanly (kills boxy corners!)
    yoke_poly = [
        (-22.5, 206.5), (-13.0, 211.0), (0.0, 212.5), (13.0, 211.0), (22.5, 206.5),
        (19.5, 222.0), (13.5, 234.5), (-13.5, 234.5), (-19.5, 222.0),
    ]
    yoke_block = dg.make_beveled_xz_cutter(yoke_poly, half_depth_y=9.2, bevel_out=-1.9, bevel_y=6.8)
    yoke_bolts = [
        das.build_cnc_hex_bolt_xz(xb, zb, 9.2, r_head=2.4, depth=1.6, bilateral=True)
        for xb, zb in ((-12.0, 218.5), (12.0, 218.5), (-10.2, 228.0), (10.2, 228.0))
    ]
    ric_cog = sp.make_involute_spur_gear_flat(0.0, 0.0, module=1.65, n_teeth=18, z_bot=0.0, z_top=4.8, n_spokes=0, hollow_spokes=False, x_comp=1.0)
    ric_cog = ric_cog.scale([1.18, 0.80, 1.0]).translate([0.0, 0.0, 211.5])

    guard = dg.batch_union([
        outer_bezel, inner_bezel, *hour_studs, *bezel_screws,
        spine_z, bridge_x_back, swiss_main, coax_pinion, sat_r, dg.mirror_x(sat_r), sat_diag, sat_diag_opp,
        br_arm, dg.mirror_y(br_arm), chaton_c, chaton_s, dg.mirror_x(chaton_s),
        q_r, dg.mirror_x(q_r), yoke_block, *yoke_bolts, ric_cog,
    ])

    # 4. Precision Stepped-Channel Hollow-Ground Stiletto Blade (`Z = 218..432`)
    z_bl0 = 218.0
    bl_len = 214.0

    def stiletto_prof(u: float):
        if u < 0.08:
            w = 19.0 * (1.0 - 0.06 * (u / 0.08))
        else:
            t = (u - 0.08) / 0.92
            w = 17.8 * (1.0 - 0.90 * (t ** 1.06))
        ht = 7.2 * (1.0 - 0.64 * (u ** 0.95))
        if 0.07 < u < 0.84:
            tf = (u - 0.07) / 0.77
            fw = 0.44 * (1.0 - 0.25 * tf)
            fd = 0.44 * (math.sin(math.pi * tf) ** 0.36)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, stiletto_prof, section_kind="hex_fuller", n_steps=124)
    port_cuts = []
    for zp, rp in ((243.0, 3.2), (256.0, 2.6), (267.0, 2.0)):
        ths_p = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
        poly_p = [(rp * math.cos(a), zp + rp * math.sin(a)) for a in ths_p]
        port_cuts.append(dg.make_beveled_xz_cutter(poly_p, half_depth_y=12.0, bevel_out=1.55, bevel_y=1.2))
    slot_cuts = dg.build_skeletonized_slot_cutters([
        (0.0, 276.0, 315.0, 2.3), (0.0, 323.0, 357.0, 1.75), (0.0, 365.0, 389.0, 1.20),
    ], half_depth_y=12.0, bevel_out=1.45)
    blade = dg.batch_diff(blade, [*port_cuts, slot_cuts])
    return dg.batch_union([pom, grip_core, *straps, *wires, *rivets, *collars, guard, blade])


def build_b4_abyssal_bone_r07() -> mf.Manifold:
    """
    R07 Collector-Prop Lock for C07 Abyssal Bone & Coral (`8.8–9.0/10` target!):
      - Kills bramble-chaos guard -> DISCIPLINED SCULPTED JAW/PELVIC BONE ARCH CROSSGUARD:
        2 bold sweeping paired coral-antler horns framing 2 LARGE CLEAN OPEN MARROW WINDOWS!
      - Kills voxel dimple noise -> `flute_amp=0.0` + `taubin_steps=12` silk-smooth bone core,
        THEN post-Taubin razor anatomical carinae ridges, stacked vertebral crests, & needle talons!
      - Deepened sculptural 3D Y-volume (`~38 mm` thick!) + cohesive thrust-axis alignment +
        ONE commanding curved bone-fang tail-vertebra pommel!
    """
    # STAGE 1: Silky-Smooth Webbed Anatomical SDF Bone Core (`flute_amp=0.0`, `taubin_steps=12` -> ZERO dimple noise!)
    curves = []
    s_g = np.linspace(0.0, 1.0, 48)
    z_g = 34.0 + s_g * 128.0
    # Tighter cohesive ergonomic curve closer to thrust axis!
    cx_g = 5.5 * np.sin(math.pi * s_g) + 2.0 * (1.0 - s_g)
    r_g = 9.8 + 2.2 * np.cos(10.0 * math.pi * s_g) + 2.0 * ((2.0 * s_g - 1.0) ** 2)
    curves.append((np.column_stack([cx_g, np.zeros_like(z_g), z_g]), r_g))

    # Commanding single curved bone-fang pommel root (`Z = 6..40`)
    p_m = dg.sample_bezier_3d([2.0, 0.0, 40.0], [-2.0, 0.0, 26.0], [-14.0, 0.0, 16.0], [-26.0, 0.0, 10.0], 14)
    curves.append((p_m, np.linspace(11.0, 4.2, 14)))

    # Disciplined Sculpted Pelvic/Jaw Bone Crossguard with 2 LARGE CLEAN OPEN MARROW WINDOWS (`Z = 142..208`)!
    # Upper bone-arch loop enclosing large right marrow window:
    g_r_top = dg.sample_bezier_3d([4.0, 0.0, 166.0], [22.0, 0.0, 174.0], [38.0, 0.0, 190.0], [46.0, 0.0, 206.0], 14)
    g_r_bot = dg.sample_bezier_3d([6.0, 0.0, 140.0], [24.0, 0.0, 148.0], [38.0, 0.0, 164.0], [42.0, 0.0, 184.0], 14)
    # Lower bone-arch loop enclosing clean left marrow window:
    g_l_top = dg.sample_bezier_3d([-4.0, 0.0, 164.0], [-22.0, 0.0, 162.0], [-38.0, 0.0, 168.0], [-46.0, 0.0, 180.0], 14)
    g_l_bot = dg.sample_bezier_3d([-6.0, 0.0, 142.0], [-22.0, 0.0, 144.0], [-34.0, 0.0, 152.0], [-40.0, 0.0, 164.0], 14)
    # Thick thoracic bone central socket (`Y` thickened to ~36mm for real 3D sculptural mass!)
    g_hub = np.array([[-10.0, 0.0, 160.0], [0.0, 0.0, 164.0], [10.0, 0.0, 168.0]])
    curves.extend([
        (g_r_top, np.linspace(11.5, 4.6, 14)),
        (g_r_bot, np.linspace(7.2, 4.4, 14)),
        (g_l_top, np.linspace(11.0, 4.4, 14)),
        (g_l_bot, np.linspace(7.0, 4.2, 14)),
        (g_hub, np.array([12.5, 14.2, 12.8])),
    ])

    # Clean large open marrow windows right inside BOTH arched bone wings!
    clean_windows = [
        (25.0, 0.0, 164.0, 5.8, 22.0, 8.2),
        (-24.0, 0.0, 156.0, 5.4, 22.0, 6.2),
    ]
    organic_core = dg.build_smax_organic_skeleton(
        curves, blend_k=6.4, pores_xyzr=clean_windows, pore_k=1.8,
        flute_amp=0.0, flute_freq=0.0, edge_length=1.08, taubin_steps=12, max_tris=140_000,
    )

    # STAGE 2: Post-Taubin Razor-Crisp Anatomical Bone Carinae, Paired Horns & Rib Socket!
    crisp_parts: list[mf.Manifold] = []
    # Commanding paired razor-tapered bone horns + single sweeping tail-fang pommel (`tip -> 0.55 mm`)!
    horn_specs = [
        # Right sweeping dorsal horn (`+X` sweeps cleanly upward parallel to blade curve!)
        (dg.sample_bezier_3d([34.0, 0.0, 182.0], [48.0, 0.0, 200.0], [54.0, 0.0, 220.0], [48.0, 0.0, 240.0], 26), 6.2, 0.60),
        # Right lower secondary spur
        (dg.sample_bezier_3d([38.0, 0.0, 174.0], [52.0, 0.0, 182.0], [60.0, 0.0, 192.0], [64.0, 0.0, 204.0], 20), 4.0, 0.60),
        # Left sweeping ventral counter-horn
        (dg.sample_bezier_3d([-36.0, 0.0, 164.0], [-48.0, 0.0, 174.0], [-56.0, 0.0, 188.0], [-54.0, 0.0, 206.0], 24), 5.8, 0.60),
        # Single commanding curved tail-vertebra fang pommel (`Z = 0..16`)
        (dg.sample_bezier_3d([-14.0, 0.0, 16.0], [-25.0, 0.0, 10.0], [-36.0, 0.0, 5.0], [-44.0, 0.0, 0.5], 24), 5.8, 0.65),
    ]
    for pts_h, r0, r1 in horn_specs:
        nh = len(pts_h)
        crisp_parts.append(
            dg.sweep_3d_sculpted_arm(pts_h, np.linspace(r0, r1, nh), np.linspace(r0 * 0.90, r1, nh), profile="gothic_keel")
        )

    # Crisp anatomical vertebral spinous crests + clean longitudinal bone striations (`carinae`) down the grip!
    grip_c = dg.DaggerGripCarrier(
        36.0, 158.0, rx_mid=11.0, ry_mid=10.6, waist_pinch=0.06,
        curve_x_fn=lambda s: 5.5 * np.sin(math.pi * s) + 2.0 * (1.0 - s),
    )
    for k in range(5):
        sk = 0.14 + k * 0.18
        zk = 36.0 + sk * 122.0
        cxk = 5.5 * math.sin(math.pi * sk) + 2.0 * (1.0 - sk)
        vp = dg.sample_bezier_3d([cxk + 5.0, 0.0, zk - 5.0], [cxk + 13.5, 0.0, zk - 1.0], [cxk + 17.0, 0.0, zk + 3.5], [cxk + 11.5, 0.0, zk + 9.0], 16)
        crisp_parts.append(dg.sweep_3d_sculpted_arm(vp, np.linspace(3.4, 0.7, 16), np.linspace(4.4, 0.8, 16), profile="gothic_keel"))
    ts_s = np.linspace(0.0, 1.0, 64)
    zs_s = 38.0 + ts_s * 120.0
    for k in range(8):
        th0 = 2.0 * math.pi * k / 8.0
        pts_k = grip_c.eval_xyz(np.full_like(ts_s, th0) + 0.12 * np.sin(2.0 * math.pi * ts_s + k), zs_s, 0.75 + 0.45 * np.cos(10.0 * math.pi * ts_s))
        crisp_parts.append(dg.sweep_3d_sculpted_arm(pts_k, 1.35, 1.25, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0)))

    # Clean symmetrical paired bone-rib clasps socketing the blade root on BOTH ±Y faces (zero bramble clutter!)
    for sy in (+1.0, -1.0):
        r1 = dg.sample_bezier_3d([6.0, sy * 9.5, 160.0], [14.0, sy * 9.2, 184.0], [18.0, sy * 6.0, 210.0], [19.0, sy * 1.8, 234.0], 24)
        r2 = dg.sample_bezier_3d([-5.0, sy * 9.2, 160.0], [-10.0, sy * 8.4, 180.0], [-7.0, sy * 5.2, 200.0], [-1.0, sy * 1.8, 216.0], 22)
        crisp_parts.append(dg.sweep_3d_sculpted_arm(r1, np.linspace(3.8, 0.7, 24), np.linspace(3.2, 0.65, 24), profile="gothic_keel"))
        crisp_parts.append(dg.sweep_3d_sculpted_arm(r2, np.linspace(3.4, 0.7, 22), np.linspace(2.9, 0.65, 22), profile="gothic_keel"))

    # STAGE 3: Cohesively Aligned Sweeping Claw Blade (`Z = 160..404`, tip pulled cleanly toward thrust axis!)
    z_bl0 = 160.0
    bl_len = 244.0

    def _cx_w(u: float) -> Tuple[float, float]:
        # Cohesive balanced S-flow (stays centered around thrust axis instead of flying way off-axis!)
        cx = 13.0 * math.sin(1.28 * math.pi * u) - 8.5 * (u ** 1.9)
        w = 24.5 * (1.0 - 0.89 * (u ** 1.25)) * (1.0 + 0.15 * math.sin(math.pi * u))
        return cx, w

    def abyssal_prof(u: float):
        cx, w = _cx_w(u)
        ht = 7.4 * (1.0 - 0.60 * (u ** 1.05))
        if 0.12 < u < 0.82:
            tf = (u - 0.12) / 0.70
            fw = 0.32 * (1.0 - 0.25 * tf)
            fd = 0.50 * (math.sin(math.pi * tf) ** 0.65)
        else:
            fw, fd = 0.0, 0.0
        return cx - w, cx + w, cx + 0.24 * w, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=128, hollow_k=0.45)
    # 4 clean graduated swept dorsal bone spines integrated along the spine
    for u_t, len_s, r_s in ((0.24, 1.25, 1.05), (0.34, 0.96, 0.86), (0.44, 0.82, 0.76), (0.54, 0.62, 0.60)):
        cx_t, w_t = _cx_w(u_t)
        z_t = z_bl0 + u_t * bl_len
        x_root = cx_t + w_t * 0.68
        t_pts = dg.sample_bezier_3d(
            [x_root - 3.5, 0.0, z_t - 4.5 * len_s], [x_root + 7.5 * len_s, 0.0, z_t - 1.0 * len_s],
            [x_root + 14.0 * len_s, 0.0, z_t - 5.5 * len_s], [x_root + 18.0 * len_s, 0.0, z_t - 14.5 * len_s], 20,
        )
        crisp_parts.append(dg.sweep_3d_sculpted_arm(t_pts, np.linspace(4.0 * r_s, 0.55, 20), np.linspace(3.2 * r_s, 0.55, 20), profile="gothic_keel"))

    fen_cuts = []
    for u_f, dz_f, hw_f in ((0.24, 15.5, 3.0), (0.39, 11.5, 2.2)):
        cxf, wf = _cx_w(u_f)
        zf = z_bl0 + u_f * bl_len
        xc = cxf + 0.10 * wf
        poly_f = [(xc, zf - dz_f), (xc + hw_f, zf - 0.25 * dz_f), (xc + hw_f * 0.72, zf + 0.45 * dz_f),
                  (xc, zf + dz_f), (xc - hw_f * 0.72, zf + 0.45 * dz_f), (xc - hw_f, zf - 0.25 * dz_f)]
        fen_cuts.append(dg.make_beveled_xz_cutter(poly_f, half_depth_y=12.0, bevel_out=1.20, bevel_y=1.4))

    blade = dg.batch_diff(blade, fen_cuts)
    return dg.batch_union([organic_core, *crisp_parts, blade])


ROUND_BUILDERS: Dict[str, Dict[str, callable]] = {
    "R01": {
        "B1_Cathedral": build_b1_cathedral_r01,
        "B2_NorseSeax": build_b2_norse_seax_r01,
        "B3_Clockwork": build_b3_clockwork_stiletto_r01,
        "B4_AbyssalBone": build_b4_abyssal_bone_r01,
    },
    "R02": {
        "B1_Cathedral": build_b1_cathedral_r02,
        "B2_NorseSeax": build_b2_norse_seax_r02,
        "B3_Clockwork": build_b3_clockwork_stiletto_r02,
        "B4_AbyssalBone": build_b4_abyssal_bone_r02,
    },
    "R03": {
        "B1_Cathedral": build_b1_cathedral_r03,
        "B2_NorseSeax": build_b2_norse_seax_r03,
        "B3_Clockwork": build_b3_clockwork_stiletto_r03,
        "B4_AbyssalBone": build_b4_abyssal_bone_r03,
    },
    "R04": {
        "B1_Cathedral": build_b1_cathedral_r04,
        "B2_NorseSeax": build_b2_norse_seax_r04,
        "B3_Clockwork": build_b3_clockwork_stiletto_r04,
        "B4_AbyssalBone": build_b4_abyssal_bone_r04,
    },
    "R05": {
        "B1_Cathedral": build_b1_cathedral_r05,
        "B2_NorseSeax": build_b2_norse_seax_r05,
        "B3_Clockwork": build_b3_clockwork_stiletto_r05,
        "B4_AbyssalBone": build_b4_abyssal_bone_r05,
    },
    "R06": {
        "B1_Cathedral": build_b1_cathedral_r06,
        "B2_NorseSeax": build_b2_norse_seax_r06,
        "B3_Clockwork": build_b3_clockwork_stiletto_r06,
        "B4_AbyssalBone": build_b4_abyssal_bone_r06,
    },
    "R07": {
        "B1_Cathedral": build_b1_cathedral_r07,
        "B2_NorseSeax": build_b2_norse_seax_r07,
        "B3_Clockwork": build_b3_clockwork_stiletto_r07,
        "B4_AbyssalBone": build_b4_abyssal_bone_r07,
    },
}
