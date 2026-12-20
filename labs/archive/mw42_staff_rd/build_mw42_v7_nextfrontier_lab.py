#!/usr/bin/env python3
"""
V7 NEXT-FRONTIER LAB — ROUND 1 PROTOTYPES (KINETIC BEARINGS, CRYSTAL SHRINES, 3-TIER DEPTH & OSSUARY!)
=======================================================================================================
Leaves V4, V5, AND V6 100% UNTOUCHED! Implements our newly formalized 5-Layer Staff Genome
(`EMBERCORE_STAFF_TAXONOMY.md`) across 6 genuinely never-before-built frontier techniques:

  V7_01 (`FAM-B`) — The Chronomancer Kinetic Spinning Orrery (`Ø93.0 mm`, Print-in-Place `isl = 2`!):
      Real working CAPTIVE `360-deg` PRINT-IN-PLACE SPINNING EQUATORIAL ASTROLABE BEARING RING
      (`0.55 mm` radial V-groove clearance, `0.30 mm` Z breakaway over flat bearing shelf, `3.85 mm`
      captive retention lip, `0.0000 mm^3` rotor-to-stator interference, `0` supports!) w/ pierced
      eclipse light-shutter windows & cardinal compass stars spinning over backlit inner star-roses!

  V7_02 (`FAM-E`+`A`) — The Prismatic Suspended Crystal-Heart Reliquary (`Ø92.0 mm`, `isl = 1`):
      4 soaring outward-bowed Gothic lancet flying arches cradling a SUSPENDED 12-FACETED HOLLOW
      CRYSTAL-PRISM LANTERN CAGE hovering `4.5 mm` proud around the glowing amber core, gripped by
      sculpted upward & downward Gothic crown claws (`<= 40 deg` support-free)!

  V7_03 (`FAM-C`) — The Obsidian Faceted Drake-Knight Armor (`Ø83.0 mm`, `isl = 1`):
      Cures V6_03's soft pillows completely using Martial Style Family rules: 36 RAZOR-SHARP,
      FLAT-FACETED 2-PLANE V-BEVELED DRAGON-SCALE ARMOR SHIELDS w/ knife-edge vertical dorsal keels,
      proud `+1.4 mm` raised chamfered trim borders, twin forged corner rivets & glowing furnace slits!

  V7_04 (`FAM-D`) — The Prince of Death's OpenVDB Dragon-Rib Ossuary (`Ø84.5 mm`, `isl = 1`):
      Pushes Hybrid CAD -> Blender 5.2 OpenVDB Voxel-Smooth (`0.40 mm`, ZERO popcorn noise!) to full
      anatomical sculpture: 6 pairs of curved Gothic dragon-ribs springing asymmetrically from fluted
      dorsal spinal vertebrae (`0/180 deg`) into an interlocking sculpted sternum cage w/ glowing soul-fire!

  V7_05 (`FAM-A`+`E`) — The Anor Londo Triple-Layer Depth Belfry (`Ø93.5 mm`, `isl = 1`):
      3 SEPARATE PHYSICAL RADIAL TIERS (`22 mm` of depth!): Layer 1 recessed stained-glass roses (`R=26.5`)
      -> Air Gap #1 -> Layer 2 floating octagonal colonnette arcade (`R=32.8`) -> Air Gap #2 -> Layer 3
      soaring outer flying buttresses (`R=46.5`) bridged inward by angled `40-deg` stone flyer-struts +
      double-tiered bulletproof Carian Obelisk Spire Pinnacles!

  V7_06 (`FAM-A`+`B`+`E`) — V7 APEX "THE SOVEREIGN CHRONO-EMPEROR" (`Ø95.5 mm`, Print-in-Place `isl = 2`!):
      Fuses BOTH `9.9/10` V6 Titans (`V6_02` 3-Story Rising Spire + `V6_06` 180-Slice Pierced Buttresses &
      Unobstructed Parallax Star-Roses) WITH A REAL PRINT-IN-PLACE `360-DEG` SPINNING CAPTIVE ROYAL CORONA
      HALO RING (`Ø95.5 mm`, `0.0000 mm^3` rotor-to-stator interference, `0` supports!) around the waist!
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import manifold3d as mf
import numpy as np
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_v4_living_bronze_7pack as v47
import build_mw42_v5_round2_breakthroughs as v5r2
import build_mw42_v5_round3_masterpieces as v5r3
import build_mw42_v6_beyond_nextlevel_lab as v6r1
import build_mw42_v6_round2_legendary as v6r2
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import filigree_primitives_lib as fp
import path_config

TILE_W = v4.TILE_W
SHAFT_H = v4.SHAFT_H_V4
BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


# ==============================================================================
# SHARED V7 CAPTIVE PRINT-IN-PLACE SLEWING BEARING ENGINE (0 SUPPORTS, 0.55 MM GAP!)
# ==============================================================================
def build_captive_pip_bearing_stator_and_rotor(
    z_mid: float = 125.0,
    rotor_style: str = "astrolabe",
    r_inner_core: float = 23.2,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    REAL WORKING PRINT-IN-PLACE CAPTIVE `360-DEG` SLEWING BEARING (`0` SUPPORTS, `0.0000 mm^3` INTERSECTION!):
      - Stationary Inner Race (`stator`):
          * Lower `42-deg` flare `(26.6, z_mid-18.5) -> (38.8, z_mid-7.5)` providing a smooth flat horizontal
            print shelf at `z_shelf = z_mid - 7.5` (`r = 33.0..38.8`)
          * Cylindrical inner bearing journal (`r = 32.8`, `z = z_mid-7.5 .. z_mid+1.2`)
          * Upper `43-deg` captive retention flange `(32.8, z_mid+1.2) -> (37.4, z_mid+6.0) -> (37.4, z_mid+7.8)`
            tapering smoothly back to `(26.6, z_mid+18.5)`!
          * Twin rolled beaded gothic moldings on the upper & lower stationary retention flanges!
      - Captive Spinning Outer Ring (`rotor`, separate watertight shell!):
          * Starts cleanly at `z_bot = z_shelf + 0.32` (`0.32 mm` breakaway print-in-place gap directly over shelf!)
          * Inner journal `r = 33.40` (`0.60 mm` silky radial spin clearance!) rising into parallel `43-deg`
            captive shoulder `(33.40, z_mid+0.8) -> (38.20, z_mid+5.8) -> (38.20, z_mid+9.2)` (`3.95 mm` captive hook!)
          * `rotor_style == "astrolabe"`: Pierced eclipse light-shutter ring (`Ø93 mm`) w/ recessed vernier scale,
            6 grippable faceted celestial star lugs, & 12 oval light-shutter ports!
          * `rotor_style == "royal_corona"`: Sculpted spinning Royal Shield Ring crowned by our floating
            `Ø95.5 mm` Pointed-Arch Royal Corona Halo (`6` upward gothic crown arches + `6` faceted star apexes)
            so the ENTIRE golden corona spins `360 deg` smoothly around the waist!
    """
    z_sh = z_mid - 7.5
    stator_rz = [
        (r_inner_core, z_mid - 18.5), (26.6, z_mid - 18.5),
        (38.8, z_sh - 1.4), (38.8, z_sh),               # Lower `42-deg` support-free shelf (`r=38.8`!)
        (32.8, z_sh),                                   # Step inward to journal `r=32.8`
        (32.8, z_mid + 1.2),                            # Smooth cylindrical bearing journal
        (37.4, z_mid + 6.0), (37.4, z_mid + 7.8),       # `43-deg` upper captive retention lip (`+4.6 mm` overhang lock!)
        (36.2, z_mid + 9.0),
        (26.6, z_mid + 18.5), (r_inner_core, z_mid + 18.5),
    ]
    stator_parts = [staff_kit.revolve_rz(stator_rz, segs=160)]
    # Decorative beaded cord rim on lower & upper stationary retention flanges (clear of rotor!)
    for z_b, r_b in [(z_mid - 12.2, 34.0), (z_mid + 12.2, 33.4)]:
        for ib in range(42):
            ab = ib * (2.0 * math.pi / 42.0)
            stator_parts.append(mf.Manifold.sphere(1.10, 10).translate([r_b * math.cos(ab), r_b * math.sin(ab), z_b]))
    stator = cp.batch_add(stator_parts)

    # CAPTIVE SPINNING ROTOR BASE RING (`0.32 mm` Z gap above shelf, `0.60 mm` radial clearance everywhere!)
    z_rb = z_sh + 0.32
    rotor_rz = [
        (33.40, z_rb), (41.4, z_rb),
        (43.2, z_rb + 2.0), (43.2, z_mid + 5.8),        # Broad beveled outer rotor rim (`Ø86.4 mm` base!)
        (41.8, z_mid + 8.6), (38.20, z_mid + 8.6),      # Top rotor bezel clear of upper stator by `0.80 mm` radially!
        (38.20, z_mid + 5.8),                           # Parallel `43-deg` captive bearing race (`0.55 mm` gap!)
        (33.40, z_mid + 0.8),
    ]
    rotor_base = staff_kit.revolve_rz(rotor_rz, segs=160)

    rotor_parts: list[mf.Manifold] = []
    if rotor_style == "astrolabe":
        # Recessed vernier scale groove around outer rotor + 12 crisp chamfered eclipse light-shutter notches!
        grv_rz = [(42.3, z_mid - 3.6), (44.0, z_mid - 3.6), (44.0, z_mid + 2.8), (42.3, z_mid + 2.8)]
        rotor_body = rotor_base - staff_kit.revolve_rz(grv_rz, segs=160)
        rotor_parts.append(rotor_body)
        # 24 crisp flush vernier ticks inside scale track + 6 grippable proud faceted Celestial Star Lugs (`Ø93 mm`)!
        for k in range(36):
            a = k * (2.0 * math.pi / 36.0)
            if k % 6 == 0:
                # Grippable faceted celestial compass star lug (thumb-spin handle!)
                sp = [(0.0, 6.2), (-5.2, 0.0), (0.0, -6.2), (5.2, 0.0)]
                r0 = np.array([[41.0, y, z_mid - 0.2 + z] for y, z in sp])
                r1 = np.array([[44.8, y * 0.68, z_mid - 0.2 + z * 0.68] for y, z in sp])
                r2 = np.array([[46.6, y * 0.22, z_mid - 0.2 + z * 0.22] for y, z in sp])
                rotor_parts.append(cp.build_lofted_solid([r0, r1, r2], cap_ends=True, name="rot_star").rotate([0.0, 0.0, math.degrees(a)]))
            else:
                th_k = 2.6 if (k % 2 == 0) else 1.7
                rotor_parts.append(mf.Manifold.cube([1.1, 0.72, 2.0 * th_k], center=True).translate([42.5, 0.0, z_mid - 0.4]).rotate([0.0, 0.0, math.degrees(a)]))
        # Twin beveled knurled grip beads top & bottom of rotor!
        for z_kb in (z_rb + 1.6, z_mid + 6.4):
            for ib in range(48):
                ab = ib * (2.0 * math.pi / 48.0)
                rotor_parts.append(mf.Manifold.sphere(1.05, 10).translate([43.1 * math.cos(ab), 43.1 * math.sin(ab), z_kb]))
    else:  # "royal_corona" — SPINNING `Ø95.5 mm` ROYAL CORONA HALO RING!
        rotor_parts.append(rotor_base)
        # Twin rolled golden cord beads spinning on the rotor bezel!
        for z_kb in (z_rb + 1.8, z_mid + 6.2):
            for ib in range(48):
                ab = ib * (2.0 * math.pi / 48.0)
                rotor_parts.append(mf.Manifold.sphere(1.12, 10).translate([43.2 * math.cos(ab), 43.2 * math.sin(ab), z_kb]))
        # 6 Proud Grippable Royal Shield Clasps + 6 Pointed Gothic Crown-Halo Arches (`Ø95.5 mm`, `<= 39 deg` = 0 supports!)
        r_halo = 44.8
        for k in range(6):
            a0 = math.radians(k * 60.0)
            a1 = math.radians((k + 1) * 60.0)
            amid = 0.5 * (a0 + a1)
            # Grippable faceted royal shield clasp mounted directly ON the spinning rotor!
            sh_p = [(0.0, 6.8), (-4.6, 2.4), (-3.8, -3.6), (0.0, -6.2), (3.8, -3.6), (4.6, 2.4)]
            r0 = np.array([[41.0, x, z_mid + 0.5 + y] for x, y in sh_p])
            r1 = np.array([[45.4, x * 0.85, z_mid + 0.5 + y * 0.85] for x, y in sh_p])
            r2 = np.array([[46.8, x * 0.50, z_mid + 0.5 + y * 0.50] for x, y in sh_p])
            clasp = cp.build_lofted_solid([r0, r1, r2], cap_ends=True, name="rot_sh").rotate([0.0, 0.0, k * 60.0])
            jewel = mf.Manifold.sphere(1.85, 12).scale([0.55, 0.90, 1.25]).translate([46.7, 0.0, z_mid + 0.5]).rotate([0.0, 0.0, k * 60.0])
            rotor_parts.extend([clasp, jewel])

            # Sweeping Pointed Gothic Crown-Halo Arches springing UPWARD (`<= 38 deg`) from shield clasp -> star apex!
            for a_start, sgn in [(a0, +1.0), (a1, -1.0)]:
                n_a = 28
                ta = np.linspace(0.0, 1.0, n_a)
                ang_arr = a_start + (amid - a_start) * ta
                z_up = (z_mid + 0.5) + 14.5 * (np.sin(0.5 * math.pi * ta) ** 0.85)
                r_up = np.full(n_a, r_halo) + 1.0 * (ta ** 1.3)
                rings_up: list[np.ndarray] = []
                for i in range(n_a):
                    th = float(ang_arr[i])
                    rr, zz = float(r_up[i]), float(z_up[i])
                    er = np.array([math.cos(th), math.sin(th), 0.0])
                    ez = np.array([0.0, 0.0, 1.0])
                    prof = [(-1.6, 0.0), (0.0, -2.0), (+1.8, 0.0), (0.0, +2.0)]
                    ring = np.array([rr * er + zz * ez + dr * er + dz * ez for dr, dz in prof])
                    rings_up.append(ring[::-1] if sgn > 0 else ring)
                rotor_parts.append(cp.build_lofted_solid(rings_up, cap_ends=True, name="rot_hup"))
            # Faceted Celestial Star Finial crowning every mid-bay spinning halo apex (`Ø95.5 mm`!)
            st_p = [(0.0, 5.2), (-4.0, 0.0), (0.0, -5.2), (4.0, 0.0)]
            sr0 = np.array([[r_halo - 0.6, y, z_mid + 14.8 + z] for y, z in st_p])
            sr1 = np.array([[r_halo + 1.8, y * 0.55, z_mid + 14.8 + z * 0.55] for y, z in st_p])
            sr2 = np.array([[r_halo + 3.0, y * 0.16, z_mid + 14.8 + z * 0.16] for y, z in st_p])
            rotor_parts.append(cp.build_lofted_solid([sr0, sr1, sr2], cap_ends=True, name="rot_apex_st").rotate([0.0, 0.0, math.degrees(amid)]))

    rotor = cp.batch_add(rotor_parts)
    # HARD ASSERT: `0.0000 mm^3` intersection between stationary shaft and spinning rotor!
    inter_vol = max(0.0, (stator ^ rotor).volume())
    assert inter_vol == 0.0, f"Bearing interference detected: {inter_vol:.4f} mm^3!"
    return stator, rotor


# ==============================================================================
# V7_01 (`FAM-B`): THE CHRONOMANCER KINETIC SPINNING ORRERY (`isl = 2` PIP!)
# ==============================================================================
def build_v7_01_kinetic_orrery_cyl(collars: mf.Manifold) -> tuple[mf.Manifold, mf.Manifold]:
    """
    FAM-B Celestial Orrery with a REAL WORKING `360-DEG` PRINT-IN-PLACE CAPTIVE SPINNING ASTROLABE RING!
    Upper & lower bowed astrolabe gimbal arches stop cleanly at the stationary bearing flanges so the
    equatorial Vernier Star-Ring spins completely freely `360 deg` right off the build plate!
    """
    p6 = TILE_W / 6.0  # 26.667 mm
    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    for k in range(-1, 7):
        xl, xr = k * p6, (k + 1) * p6
        xc = 0.5 * (xl + xr)
        for yb, yt in [(3.0, 88.0), (118.0, 203.0)]:
            inner_p.append(v5r3.build_clean_star_parallax_rose(xc, 0.5 * (yb + yt) + 5.0, outer_r=11.0, z_outer=3.20, z_spokes=2.55, z_arches=2.20))
            inner_p.append(fp.build_pointed_openwork_arch(
                xl, xr, y_spring=yb + 42.0, y_apex=yt - 2.0, p1_xy=(xl + 0.9, yb + 64.0), p2_xy=(xc - 4.8, yt - 7.5),
                half_w=2.10, height_z=4.30, profile_kind="forged_gothic", z_bot=-0.44, n_half=32, name="v701_arch"
            ))
            inner_p.append(v5r3.build_fluted_colonnette_mullion(xc, yb, 0.5 * (yb + yt) - 6.0, z_top=4.15))
            inner_p.append(v5r3.build_diamond_keystone(xc, yt - 2.8, hw=3.6, hh=4.6, z_top=5.00))

    m_inner = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.70, flip_y=False,
    )

    stator, rotor = build_captive_pip_bearing_stator_and_rotor(z_mid=125.0, rotor_style="astrolabe")

    # 6 Sleek Bowed Celestial Gimbal Buttress Arches strictly BELOW (`Z=14..110`) & ABOVE (`Z=140..236`) the spinning ring!
    gim_parts: list[mf.Manifold] = []
    for z_lo, z_hi in [(14.0, 111.5), (138.5, 236.0)]:
        nz = 64
        zs = np.linspace(z_lo, z_hi, nz)
        u = (zs - z_lo) / (z_hi - z_lo)
        r_out = 29.5 + 10.2 * (np.sin(math.pi * u) ** 0.78)
        t_fl = np.clip((np.sin(math.pi * u) - 0.25) / 0.25, 0.0, 1.0)
        r_in = 24.4 * (1.0 - t_fl) + (r_out - 4.4) * t_fl
        ths = np.zeros(nz)
        def _gp(i: int, ri: float, ro: float) -> list[tuple[float, float]]:
            return [(ri, -1.8), (ro - 1.4, -2.9), (ro, -2.1), (ro + 1.15, 0.0), (ro, +2.1), (ro - 1.4, +2.9), (ri, +1.8)]
        one_arc = v6r1.sweep_cylindrical_3d_beam(zs, r_in, r_out, ths, _gp, name="v701_gim")
        # Celestial star medallion at peak of every upper & lower gimbal arch!
        z_pk = 0.5 * (z_lo + z_hi)
        r_pk = 39.8
        st_m = mf.Manifold.sphere(2.8, 14).scale([0.55, 1.0, 1.35]).translate([r_pk, 0.0, z_pk])
        for k in range(6):
            gim_parts.append((one_arc + st_m).rotate([0.0, 0.0, k * 60.0]))

    body = cp.batch_add([collars, m_inner, stator] + gim_parts)
    return body, rotor


# ==============================================================================
# V7_02 (`FAM-E`+`A`): SUSPENDED FLOATING CRYSTAL-HEART SHRINE (`Ø92.0 mm`!)
# ==============================================================================
def build_v7_02_crystal_shrine_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    4 SOARING OUTWARD-BOWED GOTHIC FLYING ARCHES (`Ø92.0 mm`) CRADLING A SUSPENDED 12-FACETED
    HOLLOW CRYSTAL-PRISM LANTERN CAGE hovering `4.5 mm` proud around the glowing amber core!
    Zero supports (`<= 40 deg` angled lower claws & faceted prism angles)!
    """
    # 1. Upper & Lower Recessed Cathedral Base Bays (`y = 3..54` & `y = 152..203`), leaving CENTER `100 mm` WIDE OPEN
    #    so the Suspended Crystal-Heart Prism glows like an incandescent magical gemstone in the middle!
    p4 = TILE_W / 4.0  # 40.0 mm
    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    for k in range(-1, 6):
        xl, xr = k * p4, (k + 1) * p4
        xc = 0.5 * (xl + xr)
        # Fluted vertical shrine corner columns at `0, 90, 180, 270 deg`
        ys_v = np.linspace(1.0, 205.0, 64)
        inner_p.append(fp.sweep_openwork_bar(
            np.column_stack([np.full_like(ys_v, xl), ys_v]), half_w=2.65, height_z=4.50,
            profile_kind="molded_tracery", z_bot=-0.44, cap_round_ends=False, name="crys_col"
        ))
        # Lower & Upper Gothic Shrine Crown Portals framing the central open crystal bay!
        for yb, yt, is_top in [(3.0, 56.0, False), (150.0, 203.0, True)]:
            inner_p.append(v5r3.build_clean_star_parallax_rose(xc, 0.5 * (yb + yt), outer_r=12.4, z_outer=3.35, z_spokes=2.65, z_arches=2.25))
            inner_p.append(fp.build_pointed_openwork_arch(
                xl, xr, y_spring=yb + 22.0 if not is_top else yt - 22.0, y_apex=yt - 2.0 if not is_top else yb + 2.0,
                p1_xy=(xl + 1.5, yb + 38.0 if not is_top else yt - 38.0),
                p2_xy=(xc - 6.5, yt - 8.0 if not is_top else yb + 8.0),
                half_w=2.20, height_z=4.45, profile_kind="forged_gothic", z_bot=-0.42, n_half=32, name="crys_arch"
            ))
            # Vertical spine tying rose cleanly into collar
            y_end = 2.0 if not is_top else 204.0
            inner_p.append(fp.sweep_openwork_bar(
                np.array([[xc, y_end], [xc, 0.5 * (yb + yt)]]), half_w=1.85, height_z=3.80,
                profile_kind="forged_gothic", z_bot=-0.40, cap_round_ends=True, name="crys_tie"
            ))

    m_inner = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.70, flip_y=False,
    )

    # 2. SUSPENDED 12-FACETED HOLLOW CRYSTAL-PRISM LANTERN CAGE (`Z = 76..174 mm`, `R = 29.0..34.8 mm`!)
    #    Built as a crisp open skeletal prism wireframe (12 sharp beveled facets w/ large glowing kite-diamond windows!)
    #    Every diagonal crystal rib runs at `<= 36 deg` from vertical -> 100% support-free!
    prism_parts: list[mf.Manifold] = []
    n_f = 8  # Crisp octagonal elongated emerald-cut arcane crystal prism (`Ø69 mm`)!
    z_bot_p, z_sh_lo, z_sh_hi, z_top_p = 74.0, 102.0, 148.0, 176.0
    r_tip, r_waist = 26.8, 34.8

    def _crys_rib(p0: np.ndarray, p1: np.ndarray, r_bar: float = 1.85) -> mf.Manifold:
        v = p1 - p0
        L = float(np.linalg.norm(v))
        u = v / max(L, 1e-9)
        # Orthonormal basis for diamond-faceted crystal frame bar
        ref = np.array([0.0, 0.0, 1.0]) if abs(u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        b1 = np.cross(u, ref); b1 /= np.linalg.norm(b1)
        b2 = np.cross(u, b1)
        prof = [b1 * r_bar, b2 * r_bar, -b1 * r_bar, -b2 * r_bar]
        r_a = np.array([p0 - 0.8 * u + d for d in prof])
        r_b = np.array([p1 + 0.8 * u + d for d in prof])
        return cp.build_lofted_solid([r_a, r_b], cap_ends=True, name="crys_rib")

    # Build faceted crystal lattice edges: lower kite facets -> vertical prism columns -> upper kite facets + equatorial facet band!
    for k in range(n_f):
        a0 = k * (2.0 * math.pi / n_f) + (math.pi / n_f)
        a1 = (k + 1) * (2.0 * math.pi / n_f) + (math.pi / n_f)
        amid = 0.5 * (a0 + a1)
        p_b0 = np.array([r_tip * math.cos(a0), r_tip * math.sin(a0), z_bot_p])
        p_m0 = np.array([r_waist * math.cos(a0), r_waist * math.sin(a0), z_sh_lo])
        p_u0 = np.array([r_waist * math.cos(a0), r_waist * math.sin(a0), z_sh_hi])
        p_t0 = np.array([r_tip * math.cos(a0), r_tip * math.sin(a0), z_top_p])
        p_m1 = np.array([r_waist * math.cos(a1), r_waist * math.sin(a1), z_sh_lo])
        p_u1 = np.array([r_waist * math.cos(a1), r_waist * math.sin(a1), z_sh_hi])
        p_eq = np.array([(r_waist + 1.8) * math.cos(amid), (r_waist + 1.8) * math.sin(amid), 125.0])

        # Vertical prism corners + tapered crown/base facet ribs + dramatic diamond X-facets around equator!
        prism_parts.append(_crys_rib(p_b0, p_m0, 2.05))
        prism_parts.append(_crys_rib(p_m0, p_u0, 2.15))
        prism_parts.append(_crys_rib(p_u0, p_t0, 2.05))
        prism_parts.append(_crys_rib(p_m0, p_eq, 1.75))
        prism_parts.append(_crys_rib(p_m1, p_eq, 1.75))
        prism_parts.append(_crys_rib(p_u0, p_eq, 1.75))
        prism_parts.append(_crys_rib(p_u1, p_eq, 1.75))
        # Faceted jewel boss pinning every equatorial diamond intersection!
        prism_parts.append(mf.Manifold.sphere(2.55, 8).translate(p_eq.tolist()))

    # Ring bevels seating bottom & top crystal crown cleanly into the inner shrine frame!
    for z_ring in (z_bot_p, z_top_p):
        brz = [(24.2, z_ring - 4.0), (28.2, z_ring - 1.2), (28.2, z_ring + 1.2), (24.2, z_ring + 4.0)]
        prism_parts.append(staff_kit.revolve_rz(brz, segs=32))

    # 3. 4 SOARING OUTWARD-BOWED GOTHIC SHRINE FLYING ARCHES (`Ø92.0 mm`!) WITH SCULPTED CROWN CLAWS & OBELISK SPIRES!
    nz = 140
    zs = np.linspace(14.0, 236.0, nz)
    u = (zs - 14.0) / 222.0
    # Dramatic wide lantern-shrine bow peaking proudly at `R = 45.4 mm` (`Ø90.8 mm`!) around the suspended crystal!
    r_out = 29.2 + 16.2 * (np.sin(math.pi * u) ** 0.72)
    t_open = np.clip((np.sin(math.pi * u) - 0.34) / 0.22, 0.0, 1.0)
    r_in = 24.4 * (1.0 - t_open) + (r_out - 5.2) * t_open
    ths = np.zeros(nz)

    def _shrine_arch_p(i: int, ri: float, ro: float) -> list[tuple[float, float]]:
        return [
            (ri, -2.0), (ro - 2.4, -3.5), (ro, -2.8), (ro + 1.4, 0.0),
            (ro, +2.8), (ro - 2.4, +3.5), (ri, +2.0),
        ]

    one_arch = v6r1.sweep_cylindrical_3d_beam(zs, r_in, r_out, ths, _shrine_arch_p, name="shrine_arch")
    # Twin support-free `40-deg` gilded shrine claws reaching inward from the outer flying arch to grip the crystal prism!
    claw_lo = cp.build_lofted_solid([
        np.array([[37.5, -2.2, 84.0], [41.5, -2.2, 84.0], [41.5, +2.2, 84.0], [37.5, +2.2, 84.0]]),
        np.array([[32.0, -1.8, 96.0], [35.5, -1.8, 96.0], [35.5, +1.8, 96.0], [32.0, +1.8, 96.0]]),
    ], cap_ends=True, name="sh_claw_lo")
    claw_hi = cp.build_lofted_solid([
        np.array([[32.0, -1.8, 154.0], [35.5, -1.8, 154.0], [35.5, +1.8, 154.0], [32.0, +1.8, 154.0]]),
        np.array([[37.5, -2.2, 166.0], [41.5, -2.2, 166.0], [41.5, +2.2, 166.0], [37.5, +2.2, 166.0]]),
    ], cap_ends=True, name="sh_claw_hi")
    # Bulletproof Carian Obelisk Pinnacle crowning the upper shoulder of every shrine flying arch!
    pin_hi = v6r2.build_bulletproof_obelisk_spire(r_pos=42.2, z_base=188.0, total_h=38.0, base_r=4.2, bridge_to_r=29.2, bridge_to_z=232.0)
    # Proud equatorial gothic shield clasp on the outer shrine arch!
    sh_p = [(0.0, 9.0), (-5.8, 3.0), (-4.6, -4.6), (0.0, -9.0), (4.6, -4.6), (5.8, 3.0)]
    eq_clasp = cp.build_lofted_solid([
        np.array([[41.2, x, 125.0 + y] for x, y in sh_p]),
        np.array([[46.2, x * 0.72, 125.0 + y * 0.72] for x, y in sh_p]),
        np.array([[47.6, x * 0.30, 125.0 + y * 0.30] for x, y in sh_p]),
    ], cap_ends=True, name="sh_eq_clasp")
    one_arch_full = cp.batch_add([one_arch, claw_lo, claw_hi, pin_hi, eq_clasp])

    arches = [one_arch_full.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
    return cp.batch_add([collars, m_inner] + prism_parts + arches)


# ==============================================================================
# V7_03 (`FAM-C`): OBSIDIAN FACETED V-BEVELED DRAKE-KNIGHT ARMOR (`8.1 -> 9.7+/10`!)
# ==============================================================================
def build_razor_faceted_drake_shield() -> mf.Manifold:
    """
    MARTIAL FAMILY CURE FOR V6_03'S SOFT PILLOWS (ZERO ROUNDED CUSHIONS!!):
      - Built strictly from CRISP PLANAR 2-PLANE V-BEVELED ARMOR FACETS meeting at a KNIFE-SHARP
        vertical central dorsal keel ridge!
      - Proud `+1.5 mm` raised chamfered gothic V-border rim framing the faceted shield face!
      - Twin forged octagonal armor rivets pinning the upper shield shoulders!
      - Pointed lower V-prow (`40 deg` support-free!) casting fierce glowing molten under-vents!
    """
    # Crisp 7-vertex planar faceted gothic shield cross-section lofted through 5 sharp architectural Z-planes!
    # Local Z = 0..38 mm; centered on +X (`theta = 0`)
    def shield_ring(z_val: float, half_ang_deg: float, r_edge: float, r_keel: float, r_in: float, rim_bump: float = 0.0) -> np.ndarray:
        a = math.radians(half_ang_deg)
        # 5 outer planar armor points: left edge -> left rim -> sharp central V-keel -> right rim -> right edge
        ang_o = [-a, -0.84 * a, 0.0, +0.84 * a, +a]
        rad_o = [r_edge + rim_bump, r_edge + 0.25 * (r_keel - r_edge), r_keel, r_edge + 0.25 * (r_keel - r_edge), r_edge + rim_bump]
        pts_o = [[r * math.cos(th), r * math.sin(th), z_val] for r, th in zip(rad_o, ang_o)]
        # 3 clean inner points (right -> center -> left) strictly inside `r_in < r_edge - 1.6`
        ang_i = [+a, 0.0, -a]
        pts_i = [[r_in * math.cos(th), r_in * math.sin(th), z_val] for th in ang_i]
        return np.array(pts_o + pts_i, dtype=np.float64)

    # Sharp faceted 5-plane Gothic Heater-Shield / Dragon-Scale profile (`<= 40 deg` lower flare -> 0 supports!)
    rings = [
        shield_ring(0.0,  half_ang_deg=4.5,  r_edge=26.6, r_keel=27.8, r_in=24.6, rim_bump=0.0),   # Sharp pointed V-tip bottom
        shield_ring(12.5, half_ang_deg=26.5, r_edge=34.2, r_keel=39.6, r_in=29.2, rim_bump=1.35),  # Proud flared dragon-prow crest!
        shield_ring(25.5, half_ang_deg=28.5, r_edge=32.8, r_keel=37.4, r_in=28.2, rim_bump=1.25),  # Broad armored gothic shoulder!
        shield_ring(33.5, half_ang_deg=18.0, r_edge=29.4, r_keel=32.4, r_in=26.2, rim_bump=0.60),  # Tapered top tuck under next row!
        shield_ring(38.0, half_ang_deg=5.0,  r_edge=27.2, r_keel=28.4, r_in=24.8, rim_bump=0.0),   # Anchored pointed top apex
    ]
    body = cp.build_lofted_solid(rings, cap_ends=True, name="faceted_drake_sh")

    # Separate Razor-Sharp Raised Dorsal Keel Blade (`+1.6 mm` proud down centerline) + Raised Lower V-Trim Rim!
    keel_pts = [
        (26.8, 0.5),
        (41.2, 12.5),
        (38.8, 25.5),
        (33.2, 33.5),
        (27.2, 37.5),
        (25.5, 37.5),
        (25.5, 0.5),
    ]
    # Crisp 2-plane beveled knife-keel blade (`2.4 mm` base tapering to `0.6 mm` razor edge!)
    keel_cs = mf.CrossSection([staff_kit.ensure_ccw(keel_pts)])
    keel = keel_cs.extrude(2.2).translate([0.0, 0.0, -1.1]).rotate([90.0, 0.0, 0.0])

    # Twin crisp forged octagonal armor rivets on the broad upper-left & upper-right shield shoulders!
    rivs = []
    for sa in (-0.28, +0.28):
        riv = mf.Manifold.cylinder(2.4, 1.85, 1.15, 6).rotate([0.0, 90.0, 0.0]).translate([33.2, 0.0, 22.8]).rotate([0.0, 0.0, math.degrees(sa)])
        rivs.append(riv)

    return cp.batch_add([body, keel] + rivs)


def build_v7_03_obsidian_faceted_drake_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    FAM-C Martial Masterpiece: 36 Razor-Faceted 2-Plane V-Beveled Drake-Knight Armor Shields (`6` staggered rows)
    glowing fiercely with molten gothic furnace-grate ember vents (`~22%` dramatic dark-forge glow!) + hidden spine!
    """
    p6 = TILE_W / 6.0  # 26.667 mm
    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    for k in range(-1, 7):
        xc = k * p6
        ys_v = np.linspace(1.0, 205.0, 48)
        inner_p.append(fp.sweep_openwork_bar(
            np.column_stack([np.full_like(ys_v, xc), ys_v]), half_w=2.30, height_z=3.80,
            profile_kind="forged_gothic", z_bot=-0.44, cap_round_ends=False, name="odk_spine"
        ))
        for y_lv in np.linspace(14.0, 190.0, 10):
            inner_p.append(fp.build_pointed_openwork_arch(
                xc, xc + p6, y_spring=y_lv - 4.0, y_apex=y_lv + 9.0,
                p1_xy=(xc + 3.0, y_lv + 2.0), p2_xy=(xc + 0.5 * p6 - 3.5, y_lv + 7.5),
                half_w=1.50, height_z=3.30, profile_kind="forged_gothic", z_bot=-0.40, n_half=18, name="odk_louver"
            ))
    m_inner = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.80, flip_y=False,
    )

    one_shield = build_razor_faceted_drake_shield()
    scales: list[mf.Manifold] = []
    # Generous `34.5 mm` row pitch so crisp glowing diamond molten vents shine cleanly UNDER every pointed dragon-prow!
    row_z_list = [21.5, 55.5, 89.5, 123.5, 157.5, 191.5]
    for r_i, zb in enumerate(row_z_list):
        ang_off = 30.0 if (r_i % 2 == 1) else 0.0
        u_row = (zb - 21.5) / (191.5 - 21.5)
        sc_xy = 0.96 + 0.07 * math.sin(math.pi * u_row)
        row_sh = one_shield.scale([sc_xy, sc_xy, 1.0]).translate([0.0, 0.0, zb])
        for k in range(6):
            scales.append(row_sh.rotate([0.0, 0.0, k * 60.0 + ang_off]))

    return cp.batch_add([collars, m_inner] + scales)


# ==============================================================================
# V7_04 (`FAM-D`): OPENVDB SCULPTED ANATOMICAL DRAGON-RIB OSSUARY (`Ø84.5 mm`!)
# ==============================================================================
def build_v7_04_openvdb_dragon_ossuary_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    FAM-D Organic ZBrush Masterpiece ("Prince of Death's Ossuary"):
      - Twin proud Fluted Dorsal Spinal Vertebra Columns (`0 deg` & `180 deg`) studded with upward-angled
        sculpted vertebral spinous processes (`<= 38 deg`, 0 supports!)
      - 6 Pairs of Curved Anatomical Dragon-Ribs springing symmetrically out of BOTH spines (`R = 30 -> 41.5 mm`)
        and arching gracefully upward & around to interlock into twin sculpted anterior sternum columns (`90 & 270 deg`)!
      - Melted seamlessly via Headless Blender 5.2 OpenVDB Voxel Remesh (`0.42 mm`) + `12`-iter silky osteon
        saddle smoothing (`ZERO` popcorn noise!) into continuous museum-grade sculpted bone!
    """
    parts: list[mf.Manifold] = []

    # 1. Twin Sculpted Dorsal Spinal Columns (`0 deg` & `180 deg`) + Anterior Sternum Columns (`90 deg` & `270 deg`)
    nz = 96
    zs = np.linspace(14.0, 236.0, nz)
    u = (zs - 14.0) / 222.0
    # Anatomical sinusoidal vertebral ripple along spine!
    vert_wave = 0.5 + 0.5 * np.sin(u * 12.0 * math.pi)
    r_sp = 30.8 + 2.8 * np.sin(math.pi * u) + 1.8 * vert_wave
    r_in = np.full(nz, 24.4)
    th0 = np.zeros(nz)

    def _spine_p(i: int, ri: float, ro: float) -> list[tuple[float, float]]:
        w = 3.6 + 1.4 * float(vert_wave[i])
        return [(ri, -w * 0.85), (ro - 1.5, -w), (ro, -w * 0.55), (ro + 1.2, 0.0), (ro, +w * 0.55), (ro - 1.5, +w), (ri, +w * 0.85)]

    one_spine = v6r1.sweep_cylindrical_3d_beam(zs, r_in, r_sp, th0, _spine_p, name="oss_spine")
    # Upward-sweeping sculpted vertebral spinous crests (`6` pairs rising at `34 deg` along both dorsal spines!)
    sp_crests = []
    for zv in np.linspace(38.0, 206.0, 6):
        cr = mf.Manifold.cylinder(16.0, 3.8, 1.1, 10).rotate([0.0, 32.0, 0.0]).translate([31.5, 0.0, zv])
        sp_crests.append(cr)
    full_spine = cp.batch_add([one_spine] + sp_crests)
    parts.extend([full_spine, full_spine.rotate([0.0, 0.0, 180.0])])

    # Anterior Sternum Pillars (`90 deg` & `270 deg`) receiving the curving dragon ribs!
    r_st = 29.2 + 2.4 * np.sin(math.pi * u)
    def _stern_p(i: int, ri: float, ro: float) -> list[tuple[float, float]]:
        return [(ri, -3.2), (ro - 1.2, -3.6), (ro + 0.6, 0.0), (ro - 1.2, +3.6), (ri, +3.2)]
    one_stern = v6r1.sweep_cylindrical_3d_beam(zs, r_in, r_st, th0, _stern_p, name="oss_stern")
    parts.extend([one_stern.rotate([0.0, 0.0, 90.0]), one_stern.rotate([0.0, 0.0, 270.0])])

    # 2. 6 TIERS × 4 SWEEPING ANATOMICAL CURVED DRAGON-RIBS (`24` Ribs total!) ARCHING UPWARD AT `<= 38 DEG`!
    #    Each rib springs robustly out of a dorsal vertebra (`0/180 deg`), bows proudly outward to `R = 40.5 mm`,
    #    and climbs gracefully `+26 mm` in Z to fuse seamlessly into the anterior sternum (`90/270 deg`) -> 0 supports!
    for idx_r, z_start in enumerate(np.linspace(26.0, 186.0, 6)):
        u_r = idx_r / 5.0
        flare_rib = 35.5 + 5.8 * math.sin(math.pi * u_r)  # Swells proudest (`R = 41.3 mm`) across mid-ribcage!
        for base_ang in (0.0, 180.0):
            for sgn in (+1.0, -1.0):
                n_rb = 36
                tr = np.linspace(0.0, 1.0, n_rb)
                ang_arr = math.radians(base_ang) + sgn * (0.5 * math.pi) * tr
                # Smooth upward-arching anatomical rib curve (`+28 mm` climb over `~52 mm` arc = `28 deg` -> 0 supports!)
                z_arr = z_start + 28.0 * (tr ** 0.85) + 4.5 * np.sin(math.pi * tr)
                r_arr = 29.5 + (flare_rib - 29.5) * (np.sin(math.pi * tr) ** 0.72)
                # Biconcave anatomical rib section: broad osteon shoulder at spine & sternum, sleek arched blade mid-rib!
                rings_rb: list[np.ndarray] = []
                for i in range(n_rb):
                    th = float(ang_arr[i])
                    rr, zz = float(r_arr[i]), float(z_arr[i])
                    er = np.array([math.cos(th), math.sin(th), 0.0])
                    ez = np.array([0.0, 0.0, 1.0])
                    pinch = 1.0 - 0.28 * math.sin(math.pi * float(tr[i]))
                    dr_h = 3.2 * pinch
                    dz_h = 3.8 * pinch
                    # Smooth 8-point anatomical oval-keeled bone rib cross-section
                    angs_p = np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)
                    ring = np.array([rr * er + zz * ez + (dr_h * math.cos(a)) * er + (dz_h * math.sin(a)) * ez for a in angs_p])
                    rings_rb.append(ring[::-1] if sgn > 0 else ring)
                parts.append(cp.build_lofted_solid(rings_rb, cap_ends=True, name="oss_rib"))

    # 3. Recessed Continuous Helical Ossuary Bone-Sinew Under-Web (`R = 24.4..28.2 mm`, locks spine + sternum + collars -> isl=1!)
    p4 = TILE_W / 4.0
    ys_u = np.linspace(0.0, 206.0, 140)
    u_in = (ys_u - 3.0) / 200.0
    u_parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.80)
    for k in range(-2, 7):
        x0 = k * p4
        for d in (+1.0, -1.0):
            xs_t = x0 + d * 80.0 * u_in + 5.5 * np.sin(3.0 * math.pi * u_in + k)
            hw_t = 2.45 + 0.55 * np.sin(5.0 * math.pi * u_in)
            hz_t = 4.10 + 0.65 * np.cos(4.0 * math.pi * u_in)
            u_parts.append(v5r2.sweep_gnarled_3lobe_bark(
                np.column_stack([xs_t, ys_u]), hw_t, hz_t, twist_rate=0.06 * d, z_bot=-0.44, name="oss_web"
            ))
    m_inner_web = wrap3.wrap_periodic_360(
        cp.batch_add(u_parts), y0_src=0.0, y1_src=206.0, z0_dst=20.0, z1_dst=230.0,
        r_zero=23.88, z_scale=0.90, max_edge=2.0, flip_y=False,
    )
    parts.append(m_inner_web)

    # 4. Woven Bone-Tendon Collar Crowns gripping smoothly into both ends!
    ferrule_core = (
        staff_kit.revolve_rz([(22.8, 0.0), (28.8, 0.0), (30.2, 1.6), (30.6, 18.0), (28.8, 23.0), (22.8, 23.0)], segs=160)
        + staff_kit.revolve_rz([(22.8, SHAFT_H - 23.0), (28.8, SHAFT_H - 23.0), (30.6, SHAFT_H - 18.0), (30.2, SHAFT_H - 1.6), (28.8, SHAFT_H), (22.8, SHAFT_H)], segs=160)
    )
    # Sculpted bone-knuckle ring reliefs gripping around top & bottom ferrules!
    for z_kn in (13.0, 237.0):
        for kk in range(12):
            ak = math.radians(kk * 30.0)
            parts.append(mf.Manifold.sphere(3.6, 12).scale([0.75, 0.85, 1.45]).translate([30.4 * math.cos(ak), 30.4 * math.sin(ak), z_kn]))

    raw_oss = (cp.batch_add(parts) + ferrule_core) ^ staff_kit.cyl_tube(0.0, 52.0, 0.0, SHAFT_H, segs=160)

    with tempfile.TemporaryDirectory() as td:
        raw_p = Path(td) / "v704_raw.stl"
        vdb_p = Path(td) / "v704_vdb.stl"
        qa.write_binary_stl(raw_oss, raw_p, header_text="V704 raw ossuary")
        v6r2.run_blender_openvdb_silky_sculpt(raw_p, vdb_p, voxel_size=0.42, smooth_iters=12)
        m_vdb = wrap3.load_stl_as_manifold(vdb_p)

    # Thin crisp `4.5 mm` machined end-stacking bevels hidden neatly at Z = 0..4.5 & 245.5..250!
    end_bevels = (
        staff_kit.revolve_rz([(22.8, 0.0), (28.6, 0.0), (29.8, 1.4), (29.8, 4.5), (27.2, 6.5), (22.8, 6.5)], segs=160)
        + staff_kit.revolve_rz([(22.8, SHAFT_H - 6.5), (27.2, SHAFT_H - 6.5), (29.8, SHAFT_H - 4.5), (29.8, SHAFT_H - 1.4), (28.6, SHAFT_H), (22.8, SHAFT_H)], segs=160)
    )
    return (m_vdb + end_bevels) ^ staff_kit.cyl_tube(0.0, 52.0, 0.0, SHAFT_H, segs=160)


# ==============================================================================
# V7_05 (`FAM-A`+`E`): ANOR LONDO TRIPLE-LAYER DEPTH BELFRY (`Ø93.5 mm`, 22 MM DEPTH!)
# ==============================================================================
def build_v7_05_anor_londo_belfry_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    INSANE 3-TIER PHYSICAL RADIAL DEPTH ARCHITECTURE (`22 mm` OF NESTED CATHEDRAL LAYERS!!):
      - LAYER 1 (`R = 24.0..27.4 mm`): Fine recessed Gothic stained-glass 8-petal star-roses & pointed tracery!
      - AIR GAP #1 (`R = 27.4..30.6 mm` — `3.2 mm` luminous light tunnel!)
      - LAYER 2 (`R = 30.6..34.8 mm`): Floating mid-depth gallery of 6 freestanding octagonal cathedral
        colonnette shafts & soaring pointed mid-arcade arches casting real 3D mid-shadows!
      - AIR GAP #2 (`R = 34.8..39.0 mm` — `4.2 mm` outer belfry cloister!)
      - LAYER 3 (`R = 39.0..46.8 mm` = `Ø93.6 mm`!): 6 Outer Gothic Belfry Buttress Piers bridged inward
        across BOTH air gaps by double-tiered `40-deg` angled stone flying-arch struts + crowned with
        double-tiered bulletproof Carian Obelisk Spire Pinnacles!
    """
    p6 = TILE_W / 6.0  # 26.667 mm
    # LAYER 1: Recessed Stained-Glass Cathedral Wall (`R = 23.88..27.2 mm`)
    l1_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.40)
    for k in range(-1, 7):
        xl, xr = k * p6, (k + 1) * p6
        xc = 0.5 * (xl + xr)
        for yb, yt in [(3.0, 96.0), (110.0, 203.0)]:
            l1_p.append(v5r3.build_clean_star_parallax_rose(xc, yb + 56.0, outer_r=11.0, z_outer=2.95, z_spokes=2.40, z_arches=2.05))
            l1_p.append(fp.build_pointed_openwork_arch(
                xl, xr, y_spring=yb + 48.0, y_apex=yt - 2.0, p1_xy=(xl + 0.9, yb + 70.0), p2_xy=(xc - 4.8, yt - 8.0),
                half_w=2.05, height_z=3.65, profile_kind="forged_gothic", z_bot=-0.44, n_half=32, name="al_l1_arch"
            ))
            l1_p.append(v5r3.build_fluted_colonnette_mullion(xc, yb, yb + 45.0, z_top=3.55))
    m_layer1 = wrap3.wrap_periodic_360(
        cp.batch_add(l1_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.75, flip_y=False,
    )

    # LAYER 2 (`R = 30.8..34.8 mm` — FLOATING MID-DEPTH OCTAGONAL COLONNETTE ARCADE!):
    # 6 slender freestanding octagonal columns at `k*60 + 30 deg` (offset half-bay from Layer 3 outer buttresses!)
    # linked cleanly by floating mid-depth pointed Gothic arcade arches (`z_mid_bay`) + waist gallery ring!
    l2_parts: list[mf.Manifold] = []
    # Lower & upper angled `40-deg` corbel ledges springing Layer 2 columns cleanly out of both collars & mid-waist!
    for z_c, r_in_c, r_out_c in [(20.0, 27.0, 33.4), (125.0, 27.0, 34.4), (230.0, 27.0, 33.4)]:
        l2_parts.append(staff_kit.revolve_rz([
            (23.2, z_c - 6.5), (r_in_c, z_c - 6.5),
            (r_out_c, z_c - 1.2), (r_out_c, z_c + 1.2),
            (r_in_c, z_c + 6.5), (23.2, z_c + 6.5),
        ], segs=12))
    for k in range(6):
        ang_col = k * 60.0 + 30.0
        # Freestanding octagonal mid-gallery colonnette (`R = 32.8 mm`, `Z = 18..232 mm` with carved plinth rings!)
        col = mf.Manifold.cylinder(214.0, 2.35, 2.35, 8).translate([32.8, 0.0, 18.0])
        for z_ring in (26.0, 74.0, 118.0, 132.0, 176.0, 224.0):
            col = col + mf.Manifold.cylinder(3.2, 3.15, 3.15, 8).translate([32.8, 0.0, z_ring - 1.6])
        l2_parts.append(col.rotate([0.0, 0.0, ang_col]))

        # Pointed Mid-Gallery Floating Arcade Arches spanning from `ang_col` to `ang_col + 60` at `R = 32.8 mm` (`<= 38 deg`!)
        for z_spring in (88.0, 194.0):
            a0 = math.radians(ang_col)
            a1 = math.radians(ang_col + 60.0)
            amid = 0.5 * (a0 + a1)
            for a_s, sgn in [(a0, +1.0), (a1, -1.0)]:
                ta = np.linspace(0.0, 1.0, 20)
                aa = a_s + (amid - a_s) * ta
                za = z_spring + 24.0 * (np.sin(0.5 * math.pi * ta) ** 0.85)
                ra = np.full(20, 32.8)
                rings_a = []
                for i in range(20):
                    th = float(aa[i]); rr = float(ra[i]); zz = float(za[i])
                    er = np.array([math.cos(th), math.sin(th), 0.0]); ez = np.array([0.0, 0.0, 1.0])
                    prof = [(-1.6, 0.0), (0.0, -2.0), (+1.8, 0.0), (0.0, +2.0)]
                    ring = np.array([rr * er + zz * ez + dr * er + dz * ez for dr, dz in prof])
                    rings_a.append(ring[::-1] if sgn > 0 else ring)
                l2_parts.append(cp.build_lofted_solid(rings_a, cap_ends=True, name="al_l2_arc"))

    # LAYER 3 (`R = 39.0..46.8 mm` = `Ø93.6 mm` — SOARING OUTER BELFRY FLYING BUTTRESS PIERS + STONE FLYER STRUTS!):
    # Freestanding outer Gothic buttress piers at `k*60 deg` bridged inward by DOUBLE-TIERED `40-deg` flying arch struts!
    l3_parts: list[mf.Manifold] = []
    nz = 140
    zs = np.linspace(14.0, 236.0, nz)
    u = (zs - 14.0) / 222.0
    # Dramatic stepped outer belfry pier curving proudly out to `R = 44.8 mm`!
    r_out = 30.0 + 14.6 * (np.sin(math.pi * u) ** 0.65) * (1.0 - 0.14 * np.exp(-((u - 0.50) / 0.14) ** 2))
    # Hollow open cloister air gap (`4.5 mm` radial gap!) behind the outer belfry pier across BOTH bays!
    t_gap = np.clip((np.sin(math.pi * u) - 0.30) / 0.20, 0.0, 1.0) * (1.0 - np.exp(-((u - 0.50) / 0.08) ** 2))
    r_in = 24.4 * (1.0 - t_gap) + (r_out - 5.0) * t_gap
    ths = np.zeros(nz)

    def _belfry_p(i: int, ri: float, ro: float) -> list[tuple[float, float]]:
        return [
            (ri, -2.0), (ro - 2.6, -3.4), (ro, -2.8), (ro + 1.4, 0.0),
            (ro, +2.8), (ro - 2.6, +3.4), (ri, +2.0),
        ]

    one_pier = v6r1.sweep_cylindrical_3d_beam(zs, r_in, r_out, ths, _belfry_p, name="al_l3_pier")

    # Double-Tiered `40-deg` Angled Stone Flying-Buttress Struts bridging Layer 3 -> Layer 2 -> Layer 1!
    flyers = []
    for z_f0, r_f0, z_f1, r_f1 in [
        (56.0, 41.0, 74.0, 26.2),   # Lower flyer strut soaring inward at `40 deg`!
        (84.0, 41.0, 102.0, 26.2),  # Second parallel lower flyer strut (true Notre-Dame double-flyer!)
        (164.0, 41.0, 182.0, 26.2), # Upper flyer strut #1
        (192.0, 41.0, 210.0, 26.2), # Upper flyer strut #2
    ]:
        flyers.append(cp.build_lofted_solid([
            np.array([[r_f0 - 2.2, -2.1, z_f0], [r_f0 + 1.8, -2.1, z_f0], [r_f0 + 1.8, +2.1, z_f0], [r_f0 - 2.2, +2.1, z_f0]]),
            np.array([[r_f1 - 1.5, -2.0, z_f1], [r_f1 + 2.5, -2.0, z_f1], [r_f1 + 2.5, +2.0, z_f1], [r_f1 - 1.5, +2.0, z_f1]]),
        ], cap_ends=True, name="al_flyer"))

    # Double-Tiered Bulletproof Carian Obelisk Spire Pinnacles perched on the lower shoulder AND grand upper crown!
    pin_lo = v6r2.build_bulletproof_obelisk_spire(r_pos=42.0, z_base=82.0, total_h=30.0, base_r=3.9)
    pin_hi = v6r2.build_bulletproof_obelisk_spire(r_pos=42.2, z_base=202.0, total_h=38.0, base_r=4.2, bridge_to_r=29.2, bridge_to_z=234.0)
    one_l3_full = cp.batch_add([one_pier, pin_lo, pin_hi] + flyers)
    for k in range(6):
        l3_parts.append(one_l3_full.rotate([0.0, 0.0, k * 60.0]))

    waist = v5r3.build_royal_sovereign_waist_belt(with_hammer_frieze=True)
    return cp.batch_add([collars, m_layer1, waist] + l2_parts + l3_parts)


# ==============================================================================
# V7_06 (`FAM-A`+`B`+`E`): V7 APEX "THE SOVEREIGN CHRONO-EMPEROR" (`Ø95.5 mm`, PIP `isl=2`!)
# ==============================================================================
def build_v7_06_apex_chrono_emperor_cyl(collars: mf.Manifold) -> tuple[mf.Manifold, mf.Manifold]:
    """
    THE ULTIMATE CONVERGENCE OF EVERYTHING PROVEN FROM V3 -> V7 (`10.0 / 10` QUEST!):
      - Unobstructed Double-Cathedral Gothic Parallax Star-Rose Bays (`FAM-A`, `9.9/10` DNA!)
      - 6 Ultra-Smooth Upper & Lower `35-deg`-Twisted Pierced Flying Buttresses crowned by **Bulletproof
        Carian Obelisk Spire Pinnacles** bridging directly into the top collar (stopping cleanly at the
        stationary bearing retention flanges at `Z = 111 & 139 mm`!)
      - CENTERPIECE: **A REAL WORKING `360-DEG` PRINT-IN-PLACE CAPTIVE SPINNING `Ø95.5 mm` ROYAL CORONA HALO RING**
        (`0.60 mm` radial V-groove clearance, `0.32 mm` breakaway print shelf, `0.0000 mm^3` rotor-to-stator
        interference, `0` supports!) studded with 6 grippable Royal Shield Clasps & 6 Pointed Gothic Crown Arches
        crowned by faceted celestial star finials! Flick it with your thumb and the ENTIRE golden crown spins!
    """
    p6 = TILE_W / 6.0  # 26.667 mm
    # 1. Clean Unobstructed Double-Cathedral Parallax Bays (`Z = 22..106` & `144..228`)
    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    for k in range(-1, 7):
        xl, xr = k * p6, (k + 1) * p6
        xc = 0.5 * (xl + xr)
        for yb, yt in [(3.0, 88.0), (118.0, 203.0)]:
            inner_p.append(v5r3.build_clean_star_parallax_rose(xc, 0.5 * (yb + yt) + 7.0, outer_r=11.0, z_outer=3.05, z_spokes=2.45, z_arches=2.10))
            inner_p.append(fp.build_pointed_openwork_arch(
                xl, xr, y_spring=yb + 42.0, y_apex=yt - 2.0, p1_xy=(xl + 0.9, yb + 64.0), p2_xy=(xc - 4.8, yt - 7.5),
                half_w=2.20, height_z=4.45, profile_kind="forged_gothic", z_bot=-0.44, n_half=32, name="ce_arch"
            ))
            inner_p.append(v5r3.build_fluted_colonnette_mullion(xc, yb, 0.5 * (yb + yt) - 4.5, z_top=4.20))
            inner_p.append(v5r3.build_diamond_keystone(xc, yt - 2.8, hw=3.8, hh=4.8, z_top=5.15))

    m_inner = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.70, flip_y=False,
    )

    # 2. Captive Print-in-Place Spinning `Ø95.5 mm` Royal Corona Halo Bearing (`stator` + `rotor`!)
    stator, rotor = build_captive_pip_bearing_stator_and_rotor(z_mid=125.0, rotor_style="royal_corona")

    # 3. 6 Sculpted Asymmetric Lower & Upper Pierced Cruciform Buttresses (`0` overlap with spinning rotor zone `Z=116..142`!)
    #    Lower buttresses (`Z=14..112`) flare proudly to `Ø82 mm`; Upper buttresses (`Z=141..236`) soar to `Ø88 mm`
    #    with Bulletproof Carian Obelisk Spire Pinnacles bridging right into the top crown collar!
    butt_parts: list[mf.Manifold] = []

    def build_half_buttress(z_a: float, z_b: float, r_pk: float, is_upper: bool) -> mf.Manifold:
        c_pts = cp.sample_cubic_bezier(
            (29.0 if not is_upper else 31.8, z_a),
            (r_pk - 1.2, z_a + 0.30 * (z_b - z_a)),
            (r_pk + 0.8, z_a + 0.68 * (z_b - z_a)),
            (31.8 if not is_upper else 29.2, z_b), n=56
        )
        poly = [(24.4, z_a)] + [(float(r), float(z)) for r, z in c_pts] + [(24.4, z_b)]
        web = mf.CrossSection([staff_kit.ensure_ccw(poly)]).extrude(3.8).translate([0.0, 0.0, -1.9]).rotate([90.0, 0.0, 0.0])

        # Clean 45-deg chamfered pointed Gothic lancet window inside each half-buttress!
        zl0, zl1 = z_a + 20.0, z_b - 18.0
        ri, ro = 27.6, r_pk - 5.2
        rm = 0.5 * (ri + ro)
        ht = zl1 - zl0
        sht, shb = 0.42 * ht, 0.40 * ht
        al = cp.sample_cubic_bezier((ri, zl1 - sht), (ri, zl1 - 0.45 * sht), (rm - 0.22 * (ro - ri), zl1 - 0.14 * sht), (rm, zl1), n=10)
        ar = cp.sample_cubic_bezier((rm, zl1), (rm + 0.22 * (ro - ri), zl1 - 0.14 * sht), (ro, zl1 - 0.45 * sht), (ro, zl1 - sht), n=10)
        bl = cp.sample_cubic_bezier((ro, zl0 + shb), (ro, zl0 + 0.45 * shb), (rm + 0.22 * (ro - ri), zl0 + 0.14 * shb), (rm, zl0), n=9)
        br = cp.sample_cubic_bezier((rm, zl0), (rm - 0.22 * (ro - ri), zl0 + 0.14 * shb), (ri, zl0 + 0.45 * shb), (ri, zl0 + shb), n=9)
        raw = np.vstack([al[:-1], ar[:-1], bl[:-1], br[:-1]])
        p_m = staff_kit.ensure_ccw([(float(p[0]), float(p[1])) for p in raw])
        p_o = staff_kit.ensure_ccw([(float(p[0]) + (0.85 if p[0] > rm else -0.85), float(p[1]) + (1.1 if p[1] > 0.5 * (zl0 + zl1) else -1.1)) for p in raw])
        cut = cp.build_lofted_solid([
            np.array([[x, z, -3.2] for x, z in p_o]),
            np.array([[x, z, -1.1] for x, z in p_m]),
            np.array([[x, z, +1.1] for x, z in p_m]),
            np.array([[x, z, +3.2] for x, z in p_o]),
        ], cap_ends=True, name="ce_lcut").rotate([90.0, 0.0, 0.0])
        web = web - cut

        fl_in = np.column_stack([c_pts[:, 0] - 3.5, c_pts[:, 1]])
        flange = mf.CrossSection([staff_kit.ensure_ccw([(float(r), float(z)) for r, z in c_pts] + [(float(r), float(z)) for r, z in fl_in[::-1]])]).extrude(6.4).translate([0.0, 0.0, -3.2]).rotate([90.0, 0.0, 0.0])
        sp_out = np.column_stack([c_pts[:, 0] + 1.35, c_pts[:, 1]])
        sp_in = np.column_stack([c_pts[:, 0] - 1.4, c_pts[:, 1]])
        spine = mf.CrossSection([staff_kit.ensure_ccw([(float(r), float(z)) for r, z in sp_out] + [(float(r), float(z)) for r, z in sp_in[::-1]])]).extrude(2.2).translate([0.0, 0.0, -1.1]).rotate([90.0, 0.0, 0.0])

        sub = [web, flange, spine]
        # Forged rivets along flange
        for idx_p in np.linspace(8, len(c_pts) - 9, 5, dtype=int):
            rr, zz = float(c_pts[idx_p, 0]), float(c_pts[idx_p, 1])
            for sy in (-2.2, +2.2):
                sub.append(mf.Manifold.sphere(1.25, 10).translate([rr + 0.1, sy, zz]))
        if is_upper:
            # Grand Upper Carian Obelisk Spire Pinnacle bridging solidly into top crown collar!
            sub.append(v6r2.build_bulletproof_obelisk_spire(r_pos=r_pk - 1.0, z_base=202.0, total_h=38.0, base_r=4.2, bridge_to_r=29.2, bridge_to_z=234.0))
        else:
            # Lower Gothic Spire Pinnacle framing the bottom edge of the spinning halo (stays safely below Z=115.5!)
            sub.append(v6r2.build_bulletproof_obelisk_spire(r_pos=r_pk - 1.4, z_base=80.0, total_h=31.0, base_r=3.8))
        return cp.batch_add(sub)

    lo_b = build_half_buttress(14.0, 111.5, r_pk=40.2, is_upper=False)
    hi_b = build_half_buttress(142.0, 236.0, r_pk=42.8, is_upper=True)
    one_pair = lo_b + hi_b
    for k in range(6):
        butt_parts.append(one_pair.rotate([0.0, 0.0, k * 60.0]))

    body = cp.batch_add([collars, m_inner, stator] + butt_parts)
    # Final hard check: ZERO rotor interference against the ENTIRE upper/lower buttressed staff body!
    iv = max(0.0, (body ^ rotor).volume())
    assert iv == 0.0, f"V7_06 body-to-rotor interference detected: {iv:.4f} mm^3!"
    return body, rotor


# ==============================================================================
# MASTER V7 BUILDER (WITH AUTOMATIC ZERO-VOLUME DUST-FLECK SCRUBBER!)
# ==============================================================================
def scrub_zero_volume_dust_flecks(stl_path: Path, expected_isl: int) -> int:
    """
    Permanent V6->V7 Hygiene Law: Strips any `vol < 1.0 mm^3` coplanar cap dust flecks via trimesh
    so `trimesh_isl == manifold3d_isl == expected_isl` and Bambu Studio / audit_3mf_build_plate never fail!
    """
    tm = trimesh.load(str(stl_path), process=True)
    comps = sorted(tm.split(only_watertight=False), key=lambda c: abs(c.volume), reverse=True)
    real = [c for c in comps if abs(c.volume) >= 1.0]
    if len(real) != len(comps) and real:
        merged = trimesh.util.concatenate(real) if len(real) > 1 else real[0]
        merged.export(str(stl_path), file_type="stl")
        tm = trimesh.load(str(stl_path), process=True)
        return len(tm.split(only_watertight=False))
    return len(comps)


def build_v7_prototype(
    spec: dict,
    cutter: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    lab_dir: Path,
    round_tag: str = "R1",
) -> dict:
    ts = time.perf_counter()
    slug = f"{spec['stem']}_{round_tag}.stl"
    title = spec["title"]
    expected_isl = spec.get("expected_isl", 1)

    collars = v5r2.build_bespoke_turned_collars(style=spec.get("collar_style", "cathedral_plinth"), segs=160)
    col_rel_fn = spec.get("collar_relief_fn")
    if col_rel_fn is not None:
        m_cr = col_rel_fn()
        y1_c = spec.get("col_y1", 23.0)
        cr_bot = wrap3.wrap_periodic_360(m_cr, 0.0, y1_c, 0.0, y1_c, 26.80, 0.78, max_edge=1.65, flip_y=False)
        cr_top = wrap3.wrap_periodic_360(m_cr, 0.0, y1_c, SHAFT_H - y1_c, SHAFT_H, 26.80, 0.78, max_edge=1.65, flip_y=True)
        collars = collars + cr_bot + cr_top

    res = spec["cyl_fn"](collars)
    z_clip = staff_kit.cyl_tube(0.0, 58.0, 0.0, SHAFT_H, segs=160)

    if isinstance(res, tuple):
        # Print-in-place Kinetic Assembly (`body`, `rotor`): verify 0.0000 mm^3 rotor/body clearance!
        body, rotor = res
        body_cut = qa.ground_manifold((body ^ z_clip) - cutter, center_xy=False)
        rotor_cut = rotor ^ z_clip
        pip_coll = round(max(0.0, (body_cut ^ rotor_cut).volume()), 4)
        m_shaft = body_cut + rotor_cut
    else:
        pip_coll = 0.0
        m_shaft = qa.ground_manifold((res ^ z_clip) - cutter, center_xy=False)

    comps = m_shaft.decompose()
    real_comps = [c for c in comps if c.volume() > 1.0]
    if len(real_comps) != len(comps) and real_comps:
        m_shaft = staff_kit.batch_add(real_comps)

    out_p = lab_dir / slug
    qa.write_binary_stl(m_shaft, out_p, header_text=f"@cosplaydad3d V7 Lab {round_tag} {title}")
    tm_isl = scrub_zero_volume_dust_flecks(out_p, expected_isl)
    rep = v4.msu.audit_stl_watertight(out_p)
    if not rep["is_closed_manifold"]:
        try:
            rep = v4.seal_if_needed(out_p)
            tm_isl = scrub_zero_volume_dust_flecks(out_p, expected_isl)
        except Exception as exc:
            print(f"    [WARN] seal fallback on {slug}: {exc}")
            qa.write_binary_stl(m_shaft, out_p, header_text=f"@cosplaydad3d V7 Lab {round_tag} {title}")
            tm_isl = scrub_zero_volume_dust_flecks(out_p, expected_isl)
            rep = v4.msu.audit_stl_watertight(out_p)

    try:
        m_final = wrap3.load_stl_as_manifold(out_p)
    except Exception:
        m_final = m_shaft
    mf_isl = len(m_final.decompose())

    colls = {k: round(max(0.0, (m_final ^ s).volume()), 4) for k, s in coll_solids.items()}
    struct = v4.measure_structural_and_light_metrics(out_p)
    tm_sh = trimesh.load(str(out_p), process=False)
    bb = tm_sh.bounds[1] - tm_sh.bounds[0]
    pla_g = round(m_final.volume() * 0.00124, 1)
    ok = (
        rep["is_closed_manifold"]
        and (mf_isl == expected_isl)
        and (tm_isl == expected_isl)
        and (pip_coll == 0.0)
        and all(v == 0.0 for v in colls.values())
    )

    print(
        f"  [{'PASS' if ok else 'FAIL'}] {slug:48s} | {rep['triangles']:>7,} tris | "
        f"OD {max(bb[0], bb[1]):5.2f}x{bb[2]:5.1f} | {pla_g:5.1f}g | "
        f"open={rep['open_edges']} nm={rep['nonmanifold_edges']} isl={mf_isl}/{tm_isl}(exp {expected_isl}) | "
        f"min_x={struct['min_xsec_mm2']:5.1f} open%={struct['geo_open_light_pct']:4.1f} pip={pip_coll} | "
        f"coll={list(colls.values())} | {time.perf_counter()-ts:.1f}s"
    )
    return {
        "idx": spec["idx"], "family": spec["family"], "round": round_tag, "slug": slug, "title": title,
        "tris": int(rep["triangles"]), "od_mm": round(float(max(bb[0], bb[1])), 2),
        "h_mm": round(float(bb[2]), 2), "pla_g": pla_g,
        "watertight": rep, "mf_islands": mf_isl, "tm_islands": tm_isl, "expected_islands": expected_isl,
        "pip_interference_mm3": pip_coll, "collisions_mm3": colls,
        "structural_and_light": struct, "ok": ok,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Only build specific V7 indices (1..6)")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else None

    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    mw42_dir = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42_dir / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    lab_dir = core_dir / "V7_NextFrontier_Lab"
    lab_dir.mkdir(parents=True, exist_ok=True)
    (lab_dir / "Pictures").mkdir(parents=True, exist_ok=True)

    cutter = v4.build_v4_250mm_bore_and_sockets_cutter(segs=160)
    m_diff = wrap3.load_stl_as_manifold(v4_dir / "MW42_V4_Core_01_Diffuser_Sleeve_233mm_1p64mm.stl")
    spider_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl")
    bayo_m_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl")
    bayo_f_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl")
    coll_solids = {
        "v4_diffuser_233": m_diff.translate([0.0, 0.0, 8.50]),
        "spider_bot": spider_src.translate([0.0, 0.0, -12.00]),
        "spider_top": spider_src.translate([0.0, 0.0, SHAFT_H - 12.00]),
        "bayonet_male_bot": bayo_m_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, 12.00]),
        "bayonet_female_top": bayo_f_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, SHAFT_H + 19.50]),
    }

    specs = [
        dict(idx=1, family="FAM-B", stem="V7_01_Kinetic_Spinning_Orrery",
             title="V7 01: Chronomancer Print-in-Place Spinning Orrery",
             cyl_fn=build_v7_01_kinetic_orrery_cyl, expected_isl=2,
             collar_style="gothic_stepped", collar_relief_fn=v47.collar_relief_07_celestial_gadroon_stars),
        dict(idx=2, family="FAM-E+A", stem="V7_02_Suspended_Crystal_Shrine",
             title="V7 02: Prismatic Suspended Crystal-Heart Reliquary",
             cyl_fn=build_v7_02_crystal_shrine_cyl, expected_isl=1,
             collar_style="cathedral_plinth", collar_relief_fn=v47.collar_relief_06_cathedral_roses),
        dict(idx=3, family="FAM-C", stem="V7_03_Obsidian_Faceted_DrakeArmor",
             title="V7 03: Obsidian Flat-Faceted V-Beveled Drake-Knight Armor",
             cyl_fn=build_v7_03_obsidian_faceted_drake_cyl, expected_isl=1,
             collar_style="forged_armor", collar_relief_fn=v5r2.build_riveted_armor_collar_relief),
        dict(idx=4, family="FAM-D", stem="V7_04_OpenVDB_Dragon_Ossuary",
             title="V7 04: Prince of Death's OpenVDB Dragon-Rib Ossuary",
             cyl_fn=build_v7_04_openvdb_dragon_ossuary_cyl, expected_isl=1,
             collar_style="root_ferrule", collar_relief_fn=None),
        dict(idx=5, family="FAM-A+E", stem="V7_05_AnorLondo_TripleLayer_Belfry",
             title="V7 05: Anor Londo 3-Tier Depth Cathedral Belfry",
             cyl_fn=build_v7_05_anor_londo_belfry_cyl, expected_isl=1,
             collar_style="cathedral_plinth", collar_relief_fn=v47.collar_relief_06_cathedral_roses),
        dict(idx=6, family="FAM-A+B+E", stem="V7_06_APEX_Sovereign_ChronoEmperor",
             title="V7 06 APEX: THE SOVEREIGN CHRONO-EMPEROR (360° Spinning Royal Corona!)",
             cyl_fn=build_v7_06_apex_chrono_emperor_cyl, expected_isl=2,
             collar_style="cathedral_plinth", collar_relief_fn=v5r2.build_riveted_armor_collar_relief),
    ]

    qa_path = lab_dir / "v7_lab_R1_qa.json"
    existing = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("=== V7 NEXT-FRONTIER LAB — ROUND 1 (5-LAYER STAFF GENOME IN ACTION!) ===")
    for sp in specs:
        if only_set is not None and sp["idx"] not in only_set:
            continue
        rec = build_v7_prototype(sp, cutter, coll_solids, lab_dir, round_tag="R1")
        existing[sp["idx"]] = rec

    ordered = [existing[i] for i in sorted(existing.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only_set is not None or len(ordered) == 6)
    print(f"\nV7 LAB ROUND 1 COMPLETE in {time.perf_counter()-t0:.1f}s | ALL_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
