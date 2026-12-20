#!/usr/bin/env python3
"""
V6 BEYOND-NEXT-LEVEL LAB — ROUND 1 PROTOTYPES (6 NEVER-BEFORE-TRIED CAD & SCULPT TECHNIQUES!)
==============================================================================================
Leaves V4 (`V4_Living_Bronze_250mm_7Pack/`) AND V5 (`V5_NextLevel_Techniques_Lab/`) 100% UNTOUCHED!
Saves ALL V6 STLs & QA JSONs into `05_Final_STL_Under500k/V6_Beyond_NextLevel_Lab/` and renders into
`V6_Beyond_NextLevel_Lab/Pictures/`.

Every prototype locks to the standardized MW_42 `250.00 mm` chassis (`Ø48 mm` bore, dual `Ø51.60x12 mm`
4-keyway sockets, `0.0000 mm^3` collision on all 5 live hardware cores/connectors, `0` supports upright!):

  V6_01 — Godslayer Twisted Helical Buttresses (`Ø82.5 mm`):
          6 `60-deg`-twisted 128-step Frenet-swept helical cruciform flying buttresses w/ beveled gothic
          piercings + recessed parallax star-roses in helical bays + twisted royal shield waist!
  V6_02 — Carian Imperial Rising Spire (`Ø86.0 mm`):
          Asymmetric 3-story Gothic bell-tower architecture: flared lower buttresses -> 6 floating upward
          crocket spire pinnacles -> dramatically pinched `Ø64 mm` triforium gallery -> soaring `Ø86 mm`
          upper cathedral crown vault with rising spire finials!
  V6_03 — Drake-Knight Articulated Furnace Plate (`Ø79.5 mm`):
          6 stacked overlapping scalloped 3D dragon-plate armor lames (`<= 39 deg` support-free bevels!)
          with molten backlit ember vents pouring fire between armor seams + 4 riveted vertical spine straps!
  V6_04 — Elden Celestial Armillary Orrery (`Ø85.0 mm`):
          True 3D steep-inclined (`54-deg` = `<= 36 deg` from vertical, 0 supports!) floating orbital
          armillary gyroscope rings hovering `9-14 mm` proud outside a recessed crescent-moon & compass-star
          inner nocturnal cage, anchored by 4 sweeping arched gimbal brackets!
  V6_05 — Erdtree OpenVDB Sculpted Root-Ossuary (`Ø75.5 mm`):
          TRUE HYBRID PROCEDURAL-CAD -> BLENDER 5.2 OPENVDB VOXEL-SMOOTH ZBRUSH SCULPT -> MANIFOLD3D
          PRECISION SOCKET BOOLEAN! Melts gnarled 240-deg spiral Erdtree roots + osteon bone arches +
          grasping collar talons into 100% continuous organic saddles (ZERO step ledges, ZERO marble balls!).
  V6_06 — V6 APEX "THE SOVEREIGN OVERLORD" (`Ø86.5 mm` — BEYOND 9.8/10 SHOWSTOPPER!):
          Fuses 6 sweeping `45-deg`-twisted pierced-Damascus flying buttresses + rising upper crocket
          pinnacles + CENTERPIECE FLOATING EQUATORIAL TWIN-CROSSED ARMILLARY HALO (`Ø86.5 mm`!) +
          compact royal beaded shield-clasp waist + unobstructed recessed 8-petal parallax star-roses!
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
from scipy.spatial import Voronoi, cKDTree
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
import build_mw42_v43_ab_living_bronze as v43
import build_mw42_v4_living_bronze_7pack as v47
import build_mw42_v5_round2_breakthroughs as v5r2
import build_mw42_v5_round3_masterpieces as v5r3
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import filigree_primitives_lib as fp
import path_config

TILE_W = v4.TILE_W
SHAFT_H = v4.SHAFT_H_V4
BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


# ==============================================================================
# SHARED V6 3D ANALYTIC SWEEP KERNELS (HELICAL T-BEAMS, PINNACLES, ORBITAL RINGS!)
# ==============================================================================
def sweep_cylindrical_3d_beam(
    z_arr: np.ndarray,
    r_in_arr: np.ndarray,
    r_out_arr: np.ndarray,
    theta_arr: np.ndarray,
    profile_rw_fn,
    name: str = "cyl_beam",
) -> mf.Manifold:
    """
    128-Step Razor-Smooth Analytic 3D Cylindrical/Helical Beam Loft!
    At each sample `i`, `profile_rw_fn(i, r_in, r_out)` returns CCW list of `(r_val, tang_w)` pairs
    in the local `(e_r, e_theta)` radial-tangential frame at `(theta[i], z[i])`.
    ZERO boolean wobble, ZERO self-intersection, 100% watertight solid!
    """
    rings: list[np.ndarray] = []
    n = len(z_arr)
    for i in range(n):
        th = float(theta_arr[i])
        zv = float(z_arr[i])
        er = np.array([math.cos(th), math.sin(th), 0.0])
        et = np.array([-math.sin(th), math.cos(th), 0.0])
        prof = profile_rw_fn(i, float(r_in_arr[i]), float(r_out_arr[i]))
        ring = np.empty((len(prof), 3), dtype=np.float64)
        for j, (rv, tv) in enumerate(prof):
            ring[j] = rv * er + tv * et + np.array([0.0, 0.0, zv])
        rings.append(ring)
    return cp.build_lofted_solid(rings, cap_ends=True, name=name)


def build_helical_cruciform_buttress(
    twist_deg: float = 60.0,
    z0: float = 13.5,
    z1: float = 236.5,
    r_peak: float = 40.4,
    with_pinnacles: bool = False,
    with_rivets: bool = True,
    with_web_piercings: bool = True,
) -> mf.Manifold:
    """
    TRUE 3D 128-STEP HELICALLY TWISTED CRUCIFORM FLYING BUTTRESS (`Ø82+ mm`!):
      - Sweeps a stepped gothic T-beam (chamfered structural web + 6.6 mm outer flange + razor dorsal crest)
        along a smooth dual-ogee radial envelope while spiraling `twist_deg` smoothly around Z!
      - Cuts crisp 45-deg beveled helical Gothic lancet windows right through the twisted structural web!
      - Optionally sprouts upward-pointing support-free Gothic crocket pinnacles (`<= 38 deg`) at upper shoulder!
    """
    n = 128
    zs = np.linspace(z0, z1, n)
    u = (zs - z0) / (z1 - z0)  # 0..1
    # Smooth symmetric dual-ogee radial curve (flares to r_peak at u=0.24 & u=0.76, graceful waist dip at u=0.50)
    # Using smooth C-infinity Fourier-like arch profile:
    arch = np.sin(math.pi * u) ** 0.72
    waist_dip = 1.0 - 0.16 * np.exp(-((u - 0.50) / 0.13) ** 2)
    r_out = 28.8 + (r_peak - 28.8) * arch * waist_dip
    r_in = np.full(n, 24.4)
    thetas = np.radians(twist_deg * (u - 0.5))

    def _web_prof(i: int, ri: float, ro: float) -> list[tuple[float, float]]:
        # Pure CCW rectangle in (r, tang_w): radial web `3.8 mm` thick
        return [(ri, -1.9), (ro - 1.2, -1.9), (ro - 1.2, +1.9), (ri, +1.9)]

    def _flange_prof(i: int, ri: float, ro: float) -> list[tuple[float, float]]:
        # Stepped 3-tier Gothic Cruciform T-Flange + Razor Sword-Crest Spine (`+1.35 mm` proud!)
        r_fl_in = max(ri + 1.0, ro - 3.9)
        r_sh = ro - 1.8
        r_sp = ro + 1.35
        return [
            (r_fl_in, -2.1),
            (r_sh,    -3.3),
            (ro,      -3.1),
            (ro + 0.35, -1.35),
            (r_sp,    -0.55),
            (r_sp,    +0.55),
            (ro + 0.35, +1.35),
            (ro,      +3.1),
            (r_sh,    +3.3),
            (r_fl_in, +2.1),
        ]

    web = sweep_cylindrical_3d_beam(zs, r_in, r_out, thetas, _web_prof, name="hbutt_web")
    flange = sweep_cylindrical_3d_beam(zs, r_in, r_out, thetas, _flange_prof, name="hbutt_flange")

    # Cut clean 45-deg beveled helical lancet windows right through the twisted web (lower & upper bays)!
    if with_web_piercings:
        cutters: list[mf.Manifold] = []
        for u_lo, u_hi in [(0.13, 0.39), (0.61, 0.87)]:
            # Sweep a pointed diamond-lancet cutter following the EXACT helical twist `thetas(u)`!
            nc = 36
            uc = np.linspace(u_lo, u_hi, nc)
            zc = z0 + uc * (z1 - z0)
            thc = np.radians(twist_deg * (uc - 0.5))
            tc = (uc - u_lo) / (u_hi - u_lo)  # 0..1 inside lancet
            # Pointed gothic lancet radial width tapering cleanly to 0.2 mm tips -> 100% support-free!
            w_rad = np.sin(tc * math.pi) ** 0.78
            r_mid_c = 28.0 + 3.0 * (np.sin(math.pi * uc) ** 0.72)
            r_lo_c = r_mid_c - 2.65 * w_rad - 0.15
            r_hi_c = r_mid_c + 2.65 * w_rad + 0.15

            def _cut_prof(i: int, rl: float, rh: float) -> list[tuple[float, float]]:
                # Double-beveled hourglass cutter so window reveals catch 45-deg amber light on BOTH cheeks!
                dr_ch = 0.85
                return [
                    (rl - dr_ch, -3.4), (rh + dr_ch, -3.4),
                    (rh, -1.15), (rh, +1.15),
                    (rh + dr_ch, +3.4), (rl - dr_ch, +3.4),
                    (rl, +1.15), (rl, -1.15),
                ]
            # Wait: build convex loft (outer mouth -> inner neck -> outer mouth) via 2 clean overlapping prisms!
            def _cut_core(i: int, rl: float, rh: float) -> list[tuple[float, float]]:
                return [(rl, -3.6), (rh, -3.6), (rh, +3.6), (rl, +3.6)]
            def _cut_ch_pos(i: int, rl: float, rh: float) -> list[tuple[float, float]]:
                return [(rl - 0.85, +1.10), (rh + 0.85, +1.10), (rh + 0.85, +3.6), (rl - 0.85, +3.6)]
            def _cut_ch_neg(i: int, rl: float, rh: float) -> list[tuple[float, float]]:
                return [(rl - 0.85, -3.6), (rh + 0.85, -3.6), (rh + 0.85, -1.10), (rl - 0.85, -1.10)]

            cutters.append(sweep_cylindrical_3d_beam(zc, r_lo_c, r_hi_c, thc, _cut_core, name="hcut_c"))
            # 45-deg chamfered mouths on both cheeks via 2-step sloped trapezoid!
            def _cut_trap_pos(i: int, rl: float, rh: float) -> list[tuple[float, float]]:
                return [(rl, +1.05), (rh, +1.05), (rh + 1.05, +2.35), (rl - 1.05, +2.35)]
            def _cut_trap_neg(i: int, rl: float, rh: float) -> list[tuple[float, float]]:
                return [(rl - 1.05, -2.35), (rh + 1.05, -2.35), (rh, -1.05), (rl, -1.05)]
            cutters.append(sweep_cylindrical_3d_beam(zc, r_lo_c, r_hi_c, thc, _cut_trap_pos, name="hcut_tp"))
            cutters.append(sweep_cylindrical_3d_beam(zc, r_lo_c, r_hi_c, thc, _cut_trap_neg, name="hcut_tn"))
        web = web - cp.batch_add(cutters)

    parts = [web, flange]

    # Forged domed armor rivets pinned neatly along the proud helical outer T-flange!
    if with_rivets:
        for idx in np.linspace(10, n - 11, 10, dtype=int):
            zz = float(zs[idx])
            if abs(zz - 125.0) < 12.5:
                continue
            rr = float(r_out[idx])
            th = float(thetas[idx])
            er = np.array([math.cos(th), math.sin(th), 0.0])
            et = np.array([-math.sin(th), math.cos(th), 0.0])
            for st in (-2.25, +2.25):
                pos = (rr + 0.05) * er + st * et + np.array([0.0, 0.0, zz])
                parts.append(mf.Manifold.sphere(1.28, 12).translate(pos.tolist()))

    # Upward-Reaching Support-Free Gothic Crocket Spire Pinnacle (`<= 35 deg`, razor pyramidal spire!)
    if with_pinnacles:
        for u_pin in (0.78,):
            idx = int(u_pin * (n - 1))
            rr = float(r_out[idx]) + 0.6
            zz = float(zs[idx])
            th = float(thetas[idx])
            pin_h = 26.0
            # Tapered 4-sided Gothic octagonal spire perched right on top of the proud flying shoulder!
            spire = (
                mf.Manifold.cylinder(11.0, 2.2, 3.8, 8)
                + mf.Manifold.cylinder(pin_h, 3.8, 0.45, 8).translate([0.0, 0.0, 11.0])
            ).translate([rr, 0.0, zz - 8.0]).rotate([0.0, 0.0, math.degrees(th)])
            parts.append(spire)

    return cp.batch_add(parts)


def build_tilted_armillary_ring(
    r_center: float = 39.2,
    ring_thick_r: float = 3.6,
    ring_height_z: float = 6.2,
    tilt_from_horiz_deg: float = 54.0,
    z_center: float = 125.0,
    yaw_deg: float = 0.0,
    with_piercings: bool = True,
    with_ticks: bool = True,
    segs: int = 120,
) -> mf.Manifold:
    """
    TRUE 3D STEEP-INCLINED SELF-SUPPORTING ARMILLARY GYROSCOPE RING (`0` SUPPORTS UPRIGHT!):
      - `tilt_from_horiz_deg >= 52 deg` guarantees max overhang from vertical is `<= 38 deg`!
      - Sculpted beveled octagonal/diamond ring cross-section catching sharp golden highlights
      - Optional chamfered celestial diamond piercings + raised vernier degree tick notches!
    """
    # Revolve crisp beveled armillary band in horizontal XY plane (`Z = -h/2 .. +h/2`), then tilt cleanly!
    ri = r_center - 0.5 * ring_thick_r
    ro = r_center + 0.5 * ring_thick_r
    hh = 0.5 * ring_height_z
    prof_rz = [
        (ri, -hh * 0.65),
        (ri + 0.85, -hh),
        (ro - 1.10, -hh),
        (ro, -hh * 0.45),
        (ro + 0.85, 0.0),       # Proud central outer equatorial sword-ridge!
        (ro, +hh * 0.45),
        (ro - 1.10, +hh),
        (ri + 0.85, +hh),
        (ri, +hh * 0.65),
    ]
    ring = staff_kit.revolve_rz(prof_rz, segs=segs)

    if with_piercings:
        # 12 crisp chamfered diamond windows pierced radially right around the orbital ring!
        cuts: list[mf.Manifold] = []
        n_w = 12
        for k in range(n_w):
            a = k * (2.0 * math.pi / n_w)
            # Diamond prism pointing radially outward along +X, then rotated to `a`
            d_pts = [(0.0, 2.0), (-3.8, 0.0), (0.0, -2.0), (3.8, 0.0)]
            r0 = np.array([[ri - 3.0, y, z] for y, z in d_pts])
            r1 = np.array([[ro + 3.5, y * 1.15, z * 1.15] for y, z in d_pts])
            cuts.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="arm_w").rotate([0.0, 0.0, math.degrees(a)]))
        ring = ring - cp.batch_add(cuts)

    parts = [ring]
    if with_ticks:
        # 24 crisp vernier astronomer degree studs/beads & 4 cardinal faceted star bosses around the ring!
        for k in range(24):
            a = k * (2.0 * math.pi / 24.0) + (math.pi / 24.0)
            if k % 6 == 0:
                # Cardinal proud faceted celestial diamond boss
                bp = [(0.0, 3.6), (-3.6, 0.0), (0.0, -3.6), (3.6, 0.0)]
                br0 = np.array([[ro - 1.5, y, z] for y, z in bp])
                br1 = np.array([[ro + 1.8, y * 0.55, z * 0.55] for y, z in bp])
                br2 = np.array([[ro + 2.6, y * 0.15, z * 0.15] for y, z in bp])
                parts.append(cp.build_lofted_solid([br0, br1, br2], cap_ends=True, name="arm_star").rotate([0.0, 0.0, math.degrees(a)]))
            else:
                parts.append(
                    mf.Manifold.sphere(1.05, 10).scale([0.75, 0.85, 1.35]).translate([ro + 0.55, 0.0, 0.0]).rotate([0.0, 0.0, math.degrees(a)])
                )

    full_ring = cp.batch_add(parts)
    # Tilt steeply around Y (`tilt_from_horiz_deg`), then rotate to `yaw_deg` around Z and move to `z_center`!
    return full_ring.rotate([0.0, tilt_from_horiz_deg, 0.0]).rotate([0.0, 0.0, yaw_deg]).translate([0.0, 0.0, z_center])


# ==============================================================================
# V6_01: GODSLAYER TWISTED HELICAL FLYING BUTTRESSES (`Ø82.5 mm`, 60-DEG TWIST!)
# ==============================================================================
def build_v6_01_godslayer_twisted_buttresses_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    60-Degree Spiraling Cruciform Flying Buttresses + Phase-Locked Helical Gothic Bays & Parallax Roses!
    ZERO straight vertical bars — the entire cathedral twists like forged living lightning!
    """
    p6 = TILE_W / 6.0  # 26.667 mm
    # Notice: 60 deg around TILE_W=160 mm equals EXACTLY `160 * (60/360) = +26.667 mm` (= +1 bay pitch!) over Z = 13.5..236.5!
    # So across the inner flat window `y in 0..206` (`Z = 22..228`, span 206 mm vs 223 mm), the helical drift is:
    # dx(y) = (206 / 223) * 26.667 * ((y - 103) / 206) = +24.634 * ((y - 103) / 206)!
    twist_deg = 60.0
    dx_per_y = (TILE_W * (twist_deg / 360.0)) / (236.5 - 13.5)

    def hx(x_mid: float, yv: float | np.ndarray) -> float | np.ndarray:
        return x_mid + dx_per_y * (yv - 103.0)

    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    for k in range(-2, 8):
        x_bay_mid = (k + 0.5) * p6
        for yb, yt in [(3.0, 96.0), (110.0, 203.0)]:
            ym_rose = yb + 55.0
            xc_rose = float(hx(x_bay_mid, ym_rose))
            # 1. Deep Recessed Clean 8-Petal Parallax Star-Rose dead-center inside the spiraling bay!
            inner_p.append(v5r3.build_clean_star_parallax_rose(
                xc=xc_rose, yc=ym_rose, outer_r=11.0, z_outer=2.95, z_spokes=2.38, z_arches=2.05
            ))
            # 2. Sweeping Helical-Sheared Pointed Gothic Lancet Vault framing the rose cleanly!
            ts = np.linspace(0.0, 1.0, 32)
            # Left & right arch ribs sheared smoothly along `hx()` so they spring right out of the twisted buttress roots!
            for sx in (-1.0, +1.0):
                p0 = (x_bay_mid + sx * 0.5 * p6, yb + 48.0)
                p1 = (x_bay_mid + sx * (0.5 * p6 - 1.2), yb + 70.0)
                p2 = (x_bay_mid + sx * 5.0, yt - 8.0)
                p3 = (x_bay_mid, yt - 2.0)
                arc = cp.sample_cubic_bezier(p0, p1, p2, p3, n=32)
                arc[:, 0] = hx(arc[:, 0], arc[:, 1])
                inner_p.append(fp.sweep_openwork_bar(
                    arc, half_w=2.15, height_z=4.45, profile_kind="forged_gothic",
                    z_bot=-0.44 if sx > 0 else -0.40, cap_round_ends=True, name="v601_harch"
                ))
            # Keystone at apex
            inner_p.append(v5r3.build_diamond_keystone(float(hx(x_bay_mid, yt - 3.0)), yt - 3.0, hw=3.7, hh=5.0, z_top=5.20))

            # 3. Spiraling central mullion colonnette carrying the rose down to the plinth + lower sub-arch!
            ys_m = np.linspace(yb, yb + 44.0, 24)
            inner_p.append(fp.sweep_openwork_bar(
                np.column_stack([hx(x_bay_mid, ys_m), ys_m]), half_w=1.85, height_z=4.20,
                profile_kind="molded_tracery", z_bot=-0.42, cap_round_ends=False, name="v601_hmull"
            ))
            for sx in (-1.0, +1.0):
                sub_arc = cp.sample_cubic_bezier(
                    (x_bay_mid + sx * 0.5 * p6, yb + 14.0),
                    (x_bay_mid + sx * (0.5 * p6 - 1.2), yb + 26.0),
                    (x_bay_mid + sx * 5.0, yb + 34.5),
                    (x_bay_mid, yb + 38.0), n=24
                )
                sub_arc[:, 0] = hx(sub_arc[:, 0], sub_arc[:, 1])
                inner_p.append(fp.sweep_openwork_bar(
                    sub_arc, half_w=1.80, height_z=3.85, profile_kind="forged_gothic",
                    z_bot=-0.40 if sx > 0 else -0.36, cap_round_ends=True, name="v601_hsub"
                ))

    m_cage = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.75, flip_y=False,
    )

    waist = v5r3.build_royal_sovereign_waist_belt(with_hammer_frieze=True)
    one_fin = build_helical_cruciform_buttress(twist_deg=twist_deg, r_peak=40.5, with_pinnacles=False, with_rivets=True)

    parts = [collars, m_cage, waist]
    for k in range(6):
        parts.append(one_fin.rotate([0.0, 0.0, k * 60.0]))
    return cp.batch_add(parts)


# ==============================================================================
# V6_02: CARIAN IMPERIAL RISING SPIRE (`Ø86.0 mm` — 3-STORY ASYMMETRIC CATHEDRAL!)
# ==============================================================================
def build_v6_02_carian_imperial_spire_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    ASYMMETRIC 3-STORY GOTHIC BELL-TOWER ARCHITECTURE (ZERO SYMMETRIC BARREL REPETITION!):
      - Story 1 (Z = 14..94 mm): Flared lower anchor buttresses (`Ø80 mm`) crowned by 6 PROUD UPWARD-REACHING
        OCTAGONAL GOTHIC CROCKET SPIRE PINNACLES (`Z = 82..112 mm`, `<= 35 deg`, 0 supports!)
      - Story 2 (Z = 88..154 mm): Dramatic PINCHED CHOIR TRIFORIUM GALLERY (`Ø64 mm` recessed waist!) framed by
        twin stepped cornice moldings, double-lancet windows & pierced quatrefoil oculi!
      - Story 3 (Z = 150..236 mm): Soaring WIDE UPPER CATHEDRAL CROWN VAULT (`Ø86.0 mm`!) with 6 grand arched
        pierced flying buttresses crowned by 6 razor-sharp upward spire finials!
    """
    p6 = TILE_W / 6.0  # 26.667 mm
    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)

    # 3 Asymmetric Vertical Architectural Stories inside `y = 3..203` (`Z = 22..228`):
    # Story 1: y = 3..64 | Story 2 (Choir Triforium): y = 72..130 | Story 3 (Grand Crown): y = 138..203
    for k in range(-1, 7):
        xl, xr = k * p6, (k + 1) * p6
        xc = 0.5 * (xl + xr)

        # STORY 1 (`y = 3..64`): Sturdy pointed base gothic lancets + quatrefoil
        inner_p.append(fp.build_pointed_openwork_arch(
            xl, xr, y_spring=32.0, y_apex=63.0, p1_xy=(xl + 1.0, 48.0), p2_xy=(xc - 4.8, 59.0),
            half_w=2.15, height_z=4.35, profile_kind="forged_gothic", z_bot=-0.44, n_half=30, name="s1_arch"
        ))
        inner_p.append(fp.build_pierced_quatrefoil_medallion(xc, 44.0, outer_r=6.8, z_outer=3.95, z_foils=2.95))
        inner_p.append(v5r3.build_fluted_colonnette_mullion(xc, 3.0, 37.5, z_top=4.15))

        # STORY 2 (`y = 72..130` — Pinched Choir Gallery): Twin tall narrow double-lancets + central star-hub rose!
        inner_p.append(v5r3.build_clean_star_parallax_rose(xc, 102.0, outer_r=10.6, z_outer=3.20, z_spokes=2.55, z_arches=2.20))
        inner_p.append(fp.build_pointed_openwork_arch(
            xl, xr, y_spring=100.0, y_apex=129.0, p1_xy=(xl + 1.0, 114.0), p2_xy=(xc - 4.8, 125.0),
            half_w=2.00, height_z=4.20, profile_kind="forged_gothic", z_bot=-0.42, n_half=28, name="s2_arch"
        ))
        inner_p.append(v5r3.build_fluted_colonnette_mullion(xc, 72.0, 91.5, z_top=4.05))
        inner_p.append(v5r3.build_diamond_keystone(xc, 128.5, hw=3.4, hh=4.4, z_top=4.90))

        # STORY 3 (`y = 138..203` — Grand Soaring Crown): Tall cathedral rose + towering soaring lancet arch!
        inner_p.append(v5r3.build_clean_star_parallax_rose(xc, 174.0, outer_r=11.4, z_outer=3.15, z_spokes=2.50, z_arches=2.15))
        inner_p.append(fp.build_pointed_openwork_arch(
            xl, xr, y_spring=168.0, y_apex=201.5, p1_xy=(xl + 0.9, 184.0), p2_xy=(xc - 4.8, 196.5),
            half_w=2.25, height_z=4.55, profile_kind="forged_gothic", z_bot=-0.44, n_half=32, name="s3_arch"
        ))
        inner_p.append(v5r3.build_fluted_colonnette_mullion(xc, 138.0, 163.0, z_top=4.25))
        inner_p.append(v5r3.build_diamond_keystone(xc, 200.5, hw=3.8, hh=5.0, z_top=5.25))

    m_inner = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.75, flip_y=False,
    )

    # Twin Asymmetric Gothic Story Cornice Belts (`Z = 86..96 mm` & `Z = 152..162 mm`) framing the pinched choir waist!
    belts: list[mf.Manifold] = []
    for zc_b, r_out_b in [(90.0, 32.8), (156.0, 33.8)]:
        brz = [
            (23.2, zc_b - 5.5), (26.6, zc_b - 5.5),
            (r_out_b - 1.2, zc_b - 1.8), (r_out_b, zc_b - 0.8),
            (r_out_b, zc_b + 0.8), (r_out_b - 1.2, zc_b + 1.8),
            (26.6, zc_b + 5.5), (23.2, zc_b + 5.5),
        ]
        belts.append(staff_kit.revolve_rz(brz, segs=160))
        for ib in range(48):
            ab = ib * (2.0 * math.pi / 48.0)
            belts.append(mf.Manifold.sphere(1.15, 10).translate([r_out_b * math.cos(ab), r_out_b * math.sin(ab), zc_b]))

    # ASYMMETRIC 3-STORY FLYING BUTTRESS WITH RISING CROCKET PINNACLES!
    def build_spire_buttress_fin() -> mf.Manifold:
        # Story 1: Bold flared pedestal buttress (`Z = 14..92`, R -> 39.2)
        c1 = cp.sample_cubic_bezier((29.0, 14.0), (36.5, 28.0), (39.5, 52.0), (38.8, 86.0), n=32)
        # Story 2: Dramatic pinched waist pilaster (`Z = 86..156`, R recedes inward to 31.2 -> breathtaking hourglass!)
        c2 = cp.sample_cubic_bezier((32.4, 92.0), (31.0, 112.0), (31.0, 134.0), (32.8, 154.0), n=24)
        # Story 3: GRAND SOARING UPPER CATHEDRAL CROWN BUTTRESS (`Z = 154..236`, flares proudly to R = 42.4 = Ø84.8 mm!)
        c3 = cp.sample_cubic_bezier((32.8, 154.0), (41.0, 174.0), (43.2, 198.0), (39.5, 224.0), n=34)
        c4 = np.array([[39.5, 224.0], [34.5, 232.0], [29.4, 236.5]])
        outer_pts = np.vstack([c1, c2, c3[1:], c4[1:]])
        fin_poly = [(24.4, 14.0)] + [(float(r), float(z)) for r, z in outer_pts] + [(24.4, 236.5)]

        web = mf.CrossSection([staff_kit.ensure_ccw(fin_poly)]).extrude(3.8).translate([0.0, 0.0, -1.9]).rotate([90.0, 0.0, 0.0])

        # Cut crisp pointed Gothic lancet windows inside BOTH Story 1 pedestal AND Story 3 grand crown!
        def lancet_cut(z0: float, z1: float, ri: float, ro: float) -> mf.Manifold:
            rm = 0.5 * (ri + ro)
            ht = z1 - z0
            sht, shb = 0.42 * ht, 0.40 * ht
            al = cp.sample_cubic_bezier((ri, z1 - sht), (ri, z1 - 0.45 * sht), (rm - 0.22 * (ro - ri), z1 - 0.14 * sht), (rm, z1), n=8)
            ar = cp.sample_cubic_bezier((rm, z1), (rm + 0.22 * (ro - ri), z1 - 0.14 * sht), (ro, z1 - 0.45 * sht), (ro, z1 - sht), n=8)
            bl = cp.sample_cubic_bezier((ro, z0 + shb), (ro, z0 + 0.45 * shb), (rm + 0.22 * (ro - ri), z0 + 0.14 * shb), (rm, z0), n=7)
            br = cp.sample_cubic_bezier((rm, z0), (rm - 0.22 * (ro - ri), z0 + 0.14 * shb), (ri, z0 + 0.45 * shb), (ri, z0 + shb), n=7)
            p_m = staff_kit.ensure_ccw([(float(p[0]), float(p[1])) for p in np.vstack([al[:-1], ar[:-1], bl[:-1], br[:-1]])])
            p_o = staff_kit.ensure_ccw([(float(p[0]) + (0.85 if p[0] > rm else -0.85), float(p[1]) + (1.1 if p[1] > 0.5 * (z0 + z1) else -1.1)) for p in np.vstack([al[:-1], ar[:-1], bl[:-1], br[:-1]])])
            return cp.build_lofted_solid([
                np.array([[x, z, -3.2] for x, z in p_o]),
                np.array([[x, z, -1.1] for x, z in p_m]),
                np.array([[x, z, +1.1] for x, z in p_m]),
                np.array([[x, z, +3.2] for x, z in p_o]),
            ], cap_ends=True, name="sp_cut").rotate([90.0, 0.0, 0.0])

        web = web - (lancet_cut(34.0, 76.0, 27.6, 33.8) + lancet_cut(166.0, 214.0, 27.8, 36.2))

        # Outer Cruciform T-Flange & Razor Sword-Crest Spine along the 3-story profile!
        fl_in = np.column_stack([outer_pts[:, 0] - 3.4, outer_pts[:, 1]])
        fl_poly = [(float(r), float(z)) for r, z in outer_pts] + [(float(r), float(z)) for r, z in fl_in[::-1]]
        flange = mf.CrossSection([staff_kit.ensure_ccw(fl_poly)]).extrude(6.2).translate([0.0, 0.0, -3.1]).rotate([90.0, 0.0, 0.0])

        sp_out = np.column_stack([outer_pts[:, 0] + 1.25, outer_pts[:, 1]])
        sp_in = np.column_stack([outer_pts[:, 0] - 1.4, outer_pts[:, 1]])
        sp_poly = [(float(r), float(z)) for r, z in sp_out] + [(float(r), float(z)) for r, z in sp_in[::-1]]
        spine = mf.CrossSection([staff_kit.ensure_ccw(sp_poly)]).extrude(2.2).translate([0.0, 0.0, -1.1]).rotate([90.0, 0.0, 0.0])

        # SOARING UPWARD-POINTING OCTAGONAL GOTHIC CROCKET SPIRE PINNACLES!
        # 1. Lower-Story Pinnacle rising proudly at R = 37.8, Z = 82..114 mm (floating freely beside the pinched choir gallery!)
        pin_low = (
            mf.Manifold.cylinder(8.0, 2.2, 3.8, 8)
            + mf.Manifold.cylinder(26.0, 3.8, 0.45, 8).translate([0.0, 0.0, 8.0])
            + mf.Manifold.sphere(1.15, 10).translate([0.0, 0.0, 34.0])
        ).translate([37.4, 0.0, 80.0])
        # 2. Grand Upper-Story Crown Pinnacle rising proudly at R = 40.4, Z = 208..242 mm (never exceeding Z = 248!)
        pin_hi = (
            mf.Manifold.cylinder(8.0, 2.4, 4.0, 8)
            + mf.Manifold.cylinder(24.0, 4.0, 0.48, 8).translate([0.0, 0.0, 8.0])
            + mf.Manifold.sphere(1.20, 10).translate([0.0, 0.0, 32.0])
        ).translate([40.0, 0.0, 208.0])

        # Mini carved side crocket buds stepping up each pinnacle (cathedral spire detail!)
        crockets = []
        for zp, rp in [(92.0, 37.4), (99.0, 37.4), (220.0, 40.0), (227.0, 40.0)]:
            for ang_c in (0.0, 90.0, 180.0, 270.0):
                ar = math.radians(ang_c)
                crockets.append(
                    mf.Manifold.cylinder(4.2, 1.35, 0.35, 6).rotate([0.0, 24.0, ang_c]).translate([rp + 2.4 * math.cos(ar), 2.4 * math.sin(ar), zp])
                )

        return cp.batch_add([web, flange, spine, pin_low, pin_hi] + crockets)

    one_spire = build_spire_buttress_fin()
    parts = [collars, m_inner] + belts + [one_spire.rotate([0.0, 0.0, k * 60.0]) for k in range(6)]
    return cp.batch_add(parts)


# ==============================================================================
# V6_03: DRAKE-KNIGHT ARTICULATED FURNACE PLATE (`Ø79.5 mm` — OVERLAPPING LAMES!)
# ==============================================================================
def build_v6_03_drakeknight_furnace_plate_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    6 STACKED OVERLAPPING 3D DRAGON-PLATE ARMOR LAMES WITH MOLTEN BACKLIT EMBER VENTS!
      - Every lame is a sculpted 4-cusped Gothic dragon-plate flaring outward at `<= 39 deg` (0 supports!)
        to `Ø79.5 mm` with proud central dorsal dragon-keel ridges & forged armor rivets!
      - Between every armor plate, warm golden fire pours through deep recessed gothic furnace vents!
      - 4 Proud Vertical Riveted Armor Spine-Straps lock all 6 overlapping lames into a bombproof shaft!
    """
    # 1. Inner Recessed Gothic Furnace-Grille Cage (`R = 24.0..27.4 mm`) peeking through every armor seam!
    p4 = TILE_W / 4.0  # 40.0 mm
    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.20)
    ys = np.linspace(0.5, 205.5, 160)
    u = (ys - 3.0) / 34.0
    for k in range(-3, 8):
        x0 = k * p4
        for d in (+1.0, -1.0):
            xs = x0 + d * u * (0.5 * p4)
            inner_p.append(fp.sweep_openwork_bar(
                np.column_stack([xs, ys]), half_w=2.05, height_z=3.65,
                profile_kind="forged_gothic", z_bot=-0.44 if d > 0 else -0.40, cap_round_ends=False, name="dk_grille"
            ))
    m_inner = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.80, flip_y=False,
    )

    # 2. 6 STACKED SCULPTED OVERLAPPING 3D DRAGON-SCALLOP ARMOR LAMES (`Z = 24..226 mm`, pitch 33.5 mm!)
    lame_parts: list[mf.Manifold] = []
    n_th = 128
    th_grid = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    # 4 proud Gothic dragon-prow chevron cusps (`cos(4*theta)`) with crisp faceted ridge crests!
    cusp4 = np.abs(np.cos(2.0 * th_grid)) ** 1.35  # 0 at 45,135,225,315 -> sharp peaked 1.0 at 0,90,180,270!
    cusp_notch = 1.0 - cusp4

    def build_single_armor_lame(z_base: float, r_flare: float, lame_h: float = 23.0, rot_deg: float = 0.0) -> mf.Manifold:
        """
        Sculpted 3D Dragon-Plate Armor Lame (`<= 39 deg` support-free lower bevel, overhanging scalloped rim,
        deep molten ember vent cutout underneath, raised forged border lip!).
        """
        # 6-ring lofted 3D contoured armor skirt with undulating Z-scallop & radial dragon-keel flare!
        # Lower edge rises gently at cardinal prows (`+4.0 mm` arch vent opening!) & dips between ribs,
        # while outer armor crest flares proudly outward by `+4.8 mm` at cardinal dragon keels!
        z_arch_bot = z_base + 4.2 * cusp_notch  # Molten gothic arch vent peeking cleanly under every lame!
        z_arch_top = z_base + lame_h + 6.5 * cusp4  # Soaring pointed gothic dragon-prow crest!

        r_in_ring = np.full(n_th, 25.4)
        r_mid_flare = (r_flare - 2.6) + 3.6 * cusp4
        r_peak_flare = r_flare + 4.4 * cusp4
        r_top_tuck = 26.8 + 2.8 * cusp4

        def make_ring(r_arr: np.ndarray, z_arr: np.ndarray) -> np.ndarray:
            return np.column_stack([r_arr * np.cos(th_grid), r_arr * np.sin(th_grid), z_arr])

        # Closed hollow armor collar shell (inner wall -> bottom bevel -> outer flared armor face -> top bevel -> inner wall!)
        # Build cleanly as SOLID outer flared lame minus inner bore cylinder (`R = 25.6`, later trimmed cleanly by main bore!)
        outer_solid = cp.build_lofted_solid([
            make_ring(r_in_ring, z_arch_bot),
            make_ring(r_mid_flare, z_arch_bot + 0.38 * (z_arch_top - z_arch_bot)),
            make_ring(r_peak_flare, z_arch_bot + 0.56 * (z_arch_top - z_arch_bot)),
            make_ring(r_peak_flare - 0.6, z_arch_bot + 0.68 * (z_arch_top - z_arch_bot)),
            make_ring(r_top_tuck, z_arch_top),
            make_ring(r_in_ring, z_arch_top + 0.04),
        ], cap_ends=True, name="armor_lame_out")
        # Carve out inner bore of lame (`R = 26.2 mm` so glowing vent light shines freely inside!)
        lame_hollow = outer_solid - staff_kit.cyl_tube(0.0, 26.2, z_base - 5.0, z_base + lame_h + 15.0, segs=96)

        # Add 4 proud sculpted forged dorsal dragon-keel spines + 8 domed armor rivets along the lame rim!
        sub = [lame_hollow]
        for k in range(4):
            a = k * (math.pi / 2.0)
            # Crisp proud forged dorsal blade crest running up the dragon prow
            kp = [
                (26.2, z_base + 1.5),
                (r_flare + 5.6, z_base + 0.56 * (lame_h + 6.5)),
                (r_flare + 4.8, z_base + 0.72 * (lame_h + 6.5)),
                (28.5, z_base + lame_h + 7.2),
                (26.2, z_base + lame_h + 7.2),
            ]
            keel = mf.CrossSection([staff_kit.ensure_ccw(kp)]).extrude(2.8).translate([0.0, 0.0, -1.4]).rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, math.degrees(a)])
            sub.append(keel)
            # Twin forged armor rivets flanking each dragon keel!
            for da in (-0.28, +0.28):
                ra = a + da
                rr_r = (r_flare + 1.4)
                zr_r = z_base + 0.58 * lame_h
                sub.append(mf.Manifold.sphere(1.45, 12).translate([rr_r * math.cos(ra), rr_r * math.sin(ra), zr_r]))

        res = cp.batch_add(sub)
        return res.rotate([0.0, 0.0, rot_deg]) if rot_deg != 0.0 else res

    # Stack 6 overlapping articulated lames with subtle anatomical swell (widest at center chest, sleeker near collars!)
    lame_configs = [
        (26.0, 33.2, 22.0,  0.0),
        (58.5, 34.4, 23.0, 45.0),
        (92.0, 35.4, 24.0,  0.0),
        (126.5, 35.4, 24.0, 45.0),
        (161.0, 34.4, 23.0,  0.0),
        (194.5, 33.2, 22.0, 45.0),
    ]
    for zb, rf, lh, rdeg in lame_configs:
        lame_parts.append(build_single_armor_lame(zb, rf, lh, rot_deg=rdeg))

    # 3. 4 Proud Vertical Riveted Armor Spine-Straps (`0, 90, 180, 270 deg`) locking all 6 articulated lames solid!
    strap_z = np.linspace(14.0, 236.0, 80)
    strap_u = (strap_z - 14.0) / 222.0
    strap_ro = 31.8 + 2.2 * np.sin(math.pi * strap_u)
    strap_ri = np.full_like(strap_z, 24.4)
    strap_th = np.zeros_like(strap_z)

    def _strap_prof(i: int, ri: float, ro: float) -> list[tuple[float, float]]:
        return [(ri, -3.4), (ro - 1.2, -3.4), (ro, -2.0), (ro + 0.9, 0.0), (ro, +2.0), (ro - 1.2, +3.4), (ri, +3.4)]

    one_strap = sweep_cylindrical_3d_beam(strap_z, strap_ri, strap_ro, strap_th, _strap_prof, name="dk_strap")
    straps = [one_strap.rotate([0.0, 0.0, k * 90.0 + 45.0]) for k in range(4)]

    return cp.batch_add([collars, m_inner] + lame_parts + straps)


# ==============================================================================
# V6_04: ELDEN CELESTIAL ARMILLARY ORRERY (`Ø85.0 mm` — 3D FLOATING GYROSCOPE!)
# ==============================================================================
def build_v6_04_celestial_orrery_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    TRUE 3D FLOATING STEEP-INCLINED ARMILLARY GYROSCOPE CAGE (`Ø85.0 mm`, `0` SUPPORTS!):
      - Inner Recessed Celestial Star-Map Cage (`R = 24..27.4 mm`): pierced compass stars, crescent moons,
        and delicate astrolabe meridians glowing warm amber!
      - Outer Floating 3D Tilted Orbital Rings (`R = 39.2 mm`, `±54 deg` steep tilt -> `<= 36 deg` from
        vertical = 100% support-free!) hovering `10-14 mm` proud in mid-air!
      - 4 Sweeping Arched Celestial Gimbal Brackets tying the floating gyroscope cleanly to the collars!
    """
    # 1. Inner Recessed Celestial Star-Map Cage (reusing refined V4.4 Style 07 Astrolabe lattice recessed at `R = 24..27.4`!)
    p4 = TILE_W / 4.0  # 40.0 mm
    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.40)
    for k in range(-1, 6):
        xc = (k + 0.5) * p4
        # Vertical astrolabe meridian rail at k*p4
        ys_v = np.linspace(1.0, 205.0, 48)
        inner_p.append(fp.sweep_openwork_bar(
            np.column_stack([np.full_like(ys_v, k * p4), ys_v]), half_w=2.10, height_z=3.75,
            profile_kind="molded_tracery", z_bot=-0.44, cap_round_ends=False, name="orr_merid"
        ))
        # Recessed Celestial Compass Roses (`y = 53, 103, 153`) inside each bay!
        for cy, rr in [(53.0, 12.2), (103.0, 14.5), (153.0, 12.2)]:
            inner_p.append(v5r3.build_clean_star_parallax_rose(xc, cy, outer_r=rr, z_outer=3.30, z_spokes=2.60, z_arches=2.25))
            # Sweeping diagonal ecliptic ribs anchoring stars cleanly to meridian bars
            for sx in (-1.0, +1.0):
                for sy in (-1.0, +1.0):
                    pts_d = np.array([[xc + sx * rr * 0.72, cy + sy * rr * 0.72], [xc + sx * 0.5 * p4, cy + sy * 25.0]])
                    inner_p.append(fp.sweep_openwork_bar(
                        pts_d, half_w=1.45, height_z=3.15, profile_kind="forged_gothic",
                        z_bot=-0.40, cap_round_ends=True, name="orr_diag"
                    ))

    m_inner = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.75, flip_y=False,
    )

    # 2. TRUE 3D FLOATING STEEP-INCLINED ARMILLARY ORBITAL RINGS (`54-deg` tilt -> `<= 36 deg` from vertical!)
    #    3 Intersecting Great Celestial Rings (`0 deg`, `120 deg`, `240 deg` yaw) forming a breathtaking 3D gyroscope orb!
    orb_rings = [
        build_tilted_armillary_ring(r_center=39.2, ring_thick_r=3.6, ring_height_z=6.2, tilt_from_horiz_deg=54.0, z_center=125.0, yaw_deg=0.0),
        build_tilted_armillary_ring(r_center=39.2, ring_thick_r=3.6, ring_height_z=6.2, tilt_from_horiz_deg=54.0, z_center=125.0, yaw_deg=120.0),
        build_tilted_armillary_ring(r_center=39.2, ring_thick_r=3.6, ring_height_z=6.2, tilt_from_horiz_deg=54.0, z_center=125.0, yaw_deg=240.0),
    ]
    # Secondary Delicate Inner Equatorial Ecliptic Ring (`R = 35.0 mm`, `60-deg` steep tilt, counter-yaw!)
    orb_rings.append(
        build_tilted_armillary_ring(r_center=35.2, ring_thick_r=2.8, ring_height_z=4.8, tilt_from_horiz_deg=60.0, z_center=125.0, yaw_deg=60.0, with_piercings=False)
    )

    # 3. 3 Sweeping Arched Meridian Gimbal Cradles (`0, 120, 240 deg`) anchoring the floating 3D gyroscope solidly to BOTH collars!
    gz = np.linspace(14.0, 236.0, 108)
    gu = (gz - 14.0) / 222.0
    # Smooth elliptical cradle arch hugging `R = 29.0` at collars -> swelling out to `R = 39.2 mm` right through the floating rings!
    gr_out = 29.0 + 10.6 * (np.sin(math.pi * gu) ** 0.82)
    gr_in = np.where(np.abs(gz - 125.0) < 76.0, gr_out - 4.4, 24.4)
    # Smoothly blend gr_in back into the shaft near collars (`Z < 48` and `Z > 202`) so gimbal arches FLOAT cleanly over the inner star-cage!
    t_float = np.clip((np.sin(math.pi * gu) - 0.30) / 0.25, 0.0, 1.0)
    gr_in = 24.4 * (1.0 - t_float) + (gr_out - 4.2) * t_float
    gth = np.zeros_like(gz)

    def _gimbal_prof(i: int, ri: float, ro: float) -> list[tuple[float, float]]:
        return [
            (ri, -1.8), (ro - 1.4, -2.9), (ro, -2.2), (ro + 1.1, 0.0),
            (ro, +2.2), (ro - 1.4, +2.9), (ri, +1.8),
        ]

    one_gimbal = sweep_cylindrical_3d_beam(gz, gr_in, gr_out, gth, _gimbal_prof, name="orr_gimbal")
    # Add 2 radial anchor struts at Z = 54 & Z = 196 (`40 deg` angled support-free brackets) locking gimbal into inner cage!
    br_bot = cp.build_lofted_solid([
        np.array([[24.4, -2.0, 44.0], [27.5, -2.0, 44.0], [27.5, +2.0, 44.0], [24.4, +2.0, 44.0]]),
        np.array([[34.2, -2.0, 56.0], [37.4, -2.0, 56.0], [37.4, +2.0, 56.0], [34.2, +2.0, 56.0]]),
    ], cap_ends=True, name="gim_b")
    br_top = cp.build_lofted_solid([
        np.array([[34.2, -2.0, 194.0], [37.4, -2.0, 194.0], [37.4, +2.0, 194.0], [34.2, +2.0, 194.0]]),
        np.array([[24.4, -2.0, 206.0], [27.5, -2.0, 206.0], [27.5, +2.0, 206.0], [24.4, +2.0, 206.0]]),
    ], cap_ends=True, name="gim_t")
    # Central Equatorial Gimbal Pier tying floating rings cleanly to inner meridian at Z = 125!
    br_mid = mf.Manifold.cylinder(15.0, 3.2, 2.6, 8).rotate([0.0, 90.0, 0.0]).translate([24.5, 0.0, 125.0])
    one_gimbal_full = one_gimbal + br_bot + br_top + br_mid

    gimbals = [one_gimbal_full.rotate([0.0, 0.0, k * 120.0]) for k in range(3)]
    return cp.batch_add([collars, m_inner] + orb_rings + gimbals)


# ==============================================================================
# V6_05: ERDTREE OPENVDB SCULPTED ROOT-OSSUARY (`Ø75.5 mm` — TRUE ZBRUSH ORGANIC!)
# ==============================================================================
def run_blender_openvdb_organic_smooth(raw_stl: Path, out_stl: Path, voxel_size: float = 0.44, smooth_iters: int = 16) -> None:
    """
    Runs headless Blender 5.2 OpenVDB Voxel Remesh + Laplacian Organic Saddle Smoothing + Fine Bark-Crevice
    Sculpting on the raw organic root/bone cage -> melts 100% of CAD branch ledges & junctions into
    silky ZBrush-sculpted organic tendons in ~4 seconds!
    """
    script = f"""
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=r"{raw_stl}")
obj = bpy.context.active_object

# 1. OpenVDB Voxel Remesh (`voxel_size={voxel_size} mm`) — melts ALL hard CAD intersections into 1 solid SDF volume!
rem = obj.modifiers.new("VDB", "REMESH")
rem.mode = "VOXEL"
rem.voxel_size = {voxel_size}
rem.adaptivity = 0.08
rem.use_smooth_shade = True

# 2. Organic Hyperbolic Saddle Smoothing (`iterations={smooth_iters}`) — creates silky ZBrush osteon/root webbing!
sm = obj.modifiers.new("OrgSmooth", "SMOOTH")
sm.factor = 0.50
sm.iterations = {smooth_iters}

# 3. Subtle Organic Bark/Bone Micro-Crevice Displacement (Cloud/Musgrave procedural relief, zero mechanical faceting!)
tex = bpy.data.textures.new("BarkGrain", type="WOOD")
tex.wood_type = "RINGNOISE"
tex.noise_scale = 2.6
tex.turbulence = 4.2
disp = obj.modifiers.new("BarkDisp", "DISPLACE")
disp.texture = tex
disp.texture_coords = "OBJECT"
disp.strength = 0.72
disp.mid_level = 0.50

# 4. Final micro-polish smooth (3 iters) + clean decimate to ~260k tris
sm2 = obj.modifiers.new("Polish", "SMOOTH")
sm2.factor = 0.35
sm2.iterations = 3

bpy.context.view_layer.objects.active = obj
for m in list(obj.modifiers):
    bpy.ops.object.modifier_apply(modifier=m.name)

bpy.ops.wm.stl_export(filepath=r"{out_stl}", export_selected_objects=False, ascii_format=False)
"""
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(script)
        py_p = Path(tf.name)
    try:
        r = subprocess.run(
            [str(BLENDER_EXE), "--background", "--factory-startup", "--python", str(py_p)],
            capture_output=True, text=True, check=False,
        )
        if r.returncode != 0 or not out_stl.exists():
            raise RuntimeError(f"Blender OpenVDB failed (rc={r.returncode}): {r.stderr[-400:]}")
    finally:
        py_p.unlink(missing_ok=True)


def build_v6_05_erdtree_openvdb_ossuary_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    HYBRID PROCEDURAL-CAD -> BLENDER OPENVDB VOXEL-SMOOTH ZBRUSH SCULPT -> MANIFOLD3D SOCKET BOOLEAN!
      - Starts with gnarled 240-deg spiraling master Erdtree trunks flaring proudly out to `R = 37.5 mm`
        (`Ø75 mm` organic root bulges!) + S-curved Y-branches + grasping collar root crowns + recessed
        organic trabecular bone-web!
      - Melts ALL junctions cleanly via Blender 5.2 OpenVDB Voxel Remesh (`0.44 mm`) + `16`-iter saddle
        smoothing + subtle procedural wood-bark fluting -> ZERO step ledges, ZERO Tinkertoy balls!
      - Re-fuses with precision 160-segment turned inner collar seats so internal `MW_42` sockets are surgical!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=5.20)
    ys = np.linspace(0.0, 206.0, 180)
    u = (ys - 3.0) / 200.0
    p4 = TILE_W / 4.0  # 40.0 mm

    def trunk_x(k_idx: int, u_v: np.ndarray | float) -> np.ndarray | float:
        ph = k_idx * 1.25
        return k_idx * p4 + 106.67 * u_v + 8.0 * np.sin(2.0 * math.pi * u_v + ph) + 3.4 * np.cos(3.0 * math.pi * u_v - ph)

    def trunk_dx_dy(k_idx: int, u_v: float) -> float:
        ph = k_idx * 1.25
        return (106.67 + 8.0 * 2.0 * math.pi * math.cos(2.0 * math.pi * u_v + ph)
                - 3.4 * 3.0 * math.pi * math.sin(3.0 * math.pi * u_v - ph)) / 200.0

    # 1. Heavy Swelling Master Erdtree Trunks (flaring boldly to `z = 11.5 mm` -> `Ø74 mm` organic root bulges!)
    for k in range(-3, 8):
        xs = trunk_x(k, u)
        ph = k * 1.25
        # Dramatic organic hourglass/collar root flare + gnarly mid-trunk burl swells!
        root_flare = 3.2 * (np.exp(-((u - 0.04) / 0.12) ** 2) + np.exp(-((u - 0.96) / 0.12) ** 2))
        burl = 0.5 + 0.5 * np.sin(4.0 * math.pi * u + ph)
        hw = 3.80 + 1.85 * burl + 0.95 * root_flare
        hz = 7.40 + 2.65 * burl + 1.65 * root_flare
        parts.append(v5r2.sweep_gnarled_3lobe_bark(np.column_stack([xs, ys]), hw, hz, twist_rate=0.075, z_bot=-0.50, name="v605_trunk"))

        # 2. G1-Tangent S-Curved Organic Root Forks & Osteon Arches (will melt into silky ZBrush webbing via OpenVDB!)
        for u0, u1, nb_off in [(0.08, 0.34, +1), (0.30, 0.58, -1), (0.52, 0.80, +1), (0.72, 0.94, -1)]:
            y0, y1 = 3.0 + 200.0 * u0, 3.0 + 200.0 * u1
            p0 = np.array([float(trunk_x(k, u0)), y0])
            p3 = np.array([float(trunk_x(k + nb_off, u1)), y1])
            t0 = np.array([trunk_dx_dy(k, u0), 1.0]); t0 /= np.linalg.norm(t0)
            t3 = np.array([trunk_dx_dy(k + nb_off, u1), 1.0]); t3 /= np.linalg.norm(t3)
            span = float(np.linalg.norm(p3 - p0))
            br = cp.sample_cubic_bezier(tuple(p0), tuple(p0 + 0.40 * span * t0), tuple(p3 - 0.40 * span * t3), tuple(p3), n=30)
            # Thick flared root shoulders (`3.4 mm`) pinching sleekly to `2.0 mm` mid-span!
            hw_br, hz_br = v43._living_bronze_wave(len(br), 3.35, 1.95, 3.15, 6.80, 4.90, 6.60, 0.50, 0.50)
            parts.append(v5r2.sweep_gnarled_3lobe_bark(br, hw_br, hz_br, twist_rate=0.09, z_bot=-0.45, name="v605_fork"))

    # 3. Deep Recessed Inner Tendril Under-Web (`z = 3.8..4.6 mm`, drops glare cleanly into haunted ~42% light!)
    for k in range(-3, 8):
        x0 = (k + 0.5) * p4
        xs_u = x0 - 92.0 * u + 7.2 * np.sin(3.0 * math.pi * u + k * 0.9)
        hw_u = 2.35 + 0.65 * np.sin(5.0 * math.pi * u + k)
        hz_u = 3.85 + 0.75 * np.cos(4.0 * math.pi * u + k)
        parts.append(v5r2.sweep_gnarled_3lobe_bark(np.column_stack([xs_u, ys]), hw_u, hz_u, twist_rate=-0.09, z_bot=-0.44, name="v605_under"))

    m_flat = cp.batch_add(parts)
    m_org_cyl = wrap3.wrap_periodic_360(
        m_flat, y0_src=0.0, y1_src=206.0, z0_dst=16.0, z1_dst=234.0,
        r_zero=23.88, z_scale=0.92, max_edge=2.10, flip_y=False,
    )
    # Include organic root-crown collar sleeves right inside the OpenVDB smooth so roots grow CONTINUOUSLY out of the ferrules!
    raw_organic = (m_org_cyl + collars) ^ staff_kit.cyl_tube(0.0, 48.0, 0.0, SHAFT_H, segs=160)

    with tempfile.TemporaryDirectory() as td:
        raw_p = Path(td) / "v605_raw.stl"
        vdb_p = Path(td) / "v605_vdb.stl"
        qa.write_binary_stl(raw_organic, raw_p, header_text="V605 raw organic")
        run_blender_openvdb_organic_smooth(raw_p, vdb_p, voxel_size=0.45, smooth_iters=16)
        m_vdb = wrap3.load_stl_as_manifold(vdb_p)

    # Re-seat crisp turned `Z = 0..8 mm` & `Z = 242..250 mm` inner/end mating bevels so the 250.00 mm stacking seam is razor-true!
    end_bevels = (
        staff_kit.revolve_rz([(22.8, 0.0), (28.6, 0.0), (29.8, 1.4), (29.8, 7.5), (27.4, 9.5), (22.8, 9.5)], segs=160)
        + staff_kit.revolve_rz([(22.8, SHAFT_H - 9.5), (27.4, SHAFT_H - 9.5), (29.8, SHAFT_H - 7.5), (29.8, SHAFT_H - 1.4), (28.6, SHAFT_H), (22.8, SHAFT_H)], segs=160)
    )
    return (m_vdb + end_bevels) ^ staff_kit.cyl_tube(0.0, 48.0, 0.0, SHAFT_H, segs=160)


# ==============================================================================
# V6_06: V6 APEX "THE SOVEREIGN OVERLORD" (`Ø86.5 mm` — BEYOND 9.8/10 FLAGSHIP!)
# ==============================================================================
def build_v6_06_apex_sovereign_overlord_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    THE UNTHINKABLE V6 FLAGSHIP — BREAKS EVERY BARRIER AT ONCE WITH ZERO CLASHES:
      1. 6 Sweeping `45-deg`-Twisted Helical Cruciform Flying Buttresses (`Ø82.5 mm`) pierced with 45-deg
         chamfered Damascus windows, pinned with forged flange rivets, AND crowned by 6 UPWARD-SOARING
         OCTAGONAL GOTHIC CROCKET SPIRE PINNACLES!
      2. CENTERPIECE FLOATING EQUATORIAL TWIN-CROSSED ARMILLARY HALO (`Ø86.5 mm`!):
         2 steep-inclined (`52-deg`, `<= 38 deg` from vertical = ZERO supports!) beveled celestial halo rings
         orbiting cleanly around the Royal Beaded Shield-Clasp Waist (`Z = 90..160 mm`) with warm golden light
         cascading between the floating orbital halo, the twisted flying buttresses, and the inner rose cage!
      3. 6 Unobstructed Helical Double-Cathedral Parallax Bays framing crisp 8-petal Star-Boss Gothic Roses!
      4. Compact Royal Beaded Medallion Waist (`Z = 114.5..135.5 mm`) w/ Voronoi-hammered frieze & 6 Royal Shields!
    """
    p6 = TILE_W / 6.0  # 26.667 mm
    twist_deg = 45.0
    dx_per_y = (TILE_W * (twist_deg / 360.0)) / (236.5 - 13.5)

    def hx(x_mid: float, yv: float | np.ndarray) -> float | np.ndarray:
        return x_mid + dx_per_y * (yv - 103.0)

    # 1. Inner Recessed Unobstructed Helical Double-Cathedral Parallax Bays (`z = 2.95..4.55 mm`)
    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    for k in range(-2, 8):
        x_bay_mid = (k + 0.5) * p6
        for yb, yt in [(3.0, 96.0), (110.0, 203.0)]:
            ym_rose = yb + 55.0
            inner_p.append(v5r3.build_clean_star_parallax_rose(
                xc=float(hx(x_bay_mid, ym_rose)), yc=ym_rose, outer_r=11.1, z_outer=2.95, z_spokes=2.38, z_arches=2.05
            ))
            for sx in (-1.0, +1.0):
                arc = cp.sample_cubic_bezier(
                    (x_bay_mid + sx * 0.5 * p6, yb + 48.0),
                    (x_bay_mid + sx * (0.5 * p6 - 1.2), yb + 70.0),
                    (x_bay_mid + sx * 5.0, yt - 8.0),
                    (x_bay_mid, yt - 2.0), n=32
                )
                arc[:, 0] = hx(arc[:, 0], arc[:, 1])
                inner_p.append(fp.sweep_openwork_bar(
                    arc, half_w=2.20, height_z=4.50, profile_kind="forged_gothic",
                    z_bot=-0.44 if sx > 0 else -0.40, cap_round_ends=True, name="ovl_arch"
                ))
            inner_p.append(v5r3.build_diamond_keystone(float(hx(x_bay_mid, yt - 3.0)), yt - 3.0, hw=3.8, hh=5.1, z_top=5.25))
            ys_m = np.linspace(yb, yb + 44.0, 24)
            inner_p.append(fp.sweep_openwork_bar(
                np.column_stack([hx(x_bay_mid, ys_m), ys_m]), half_w=1.85, height_z=4.25,
                profile_kind="molded_tracery", z_bot=-0.42, cap_round_ends=False, name="ovl_mull"
            ))
            for sx in (-1.0, +1.0):
                sub_arc = cp.sample_cubic_bezier(
                    (x_bay_mid + sx * 0.5 * p6, yb + 14.0),
                    (x_bay_mid + sx * (0.5 * p6 - 1.2), yb + 26.0),
                    (x_bay_mid + sx * 5.0, yb + 34.5),
                    (x_bay_mid, yb + 38.0), n=24
                )
                sub_arc[:, 0] = hx(sub_arc[:, 0], sub_arc[:, 1])
                inner_p.append(fp.sweep_openwork_bar(
                    sub_arc, half_w=1.80, height_z=3.85, profile_kind="forged_gothic",
                    z_bot=-0.40 if sx > 0 else -0.36, cap_round_ends=True, name="ovl_sub"
                ))

    m_cage = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.90, max_edge=1.75, flip_y=False,
    )

    # 2. Royal Beaded Medallion Waist Belt (Voronoi-planished frieze + 6 Royal Shield Clasps!)
    waist = v5r3.build_royal_sovereign_waist_belt(with_hammer_frieze=True)

    # 3. 6 Sweeping `45-deg`-Twisted Pierced Flying Buttresses w/ Rising Gothic Crocket Spire Pinnacles!
    one_fin = build_helical_cruciform_buttress(
        twist_deg=twist_deg, r_peak=40.2, with_pinnacles=True, with_rivets=True, with_web_piercings=True
    )
    fins = [one_fin.rotate([0.0, 0.0, k * 60.0]) for k in range(6)]

    # 4. CENTERPIECE FLOATING EQUATORIAL TWIN-CROSSED ARMILLARY HALO (`Ø86.5 mm`, `52-deg` steep = 0 supports!)
    #    Anchored solidly right into the proud Royal Shield Clasps at `Z = 125 mm` & sweeping past the twisted buttresses!
    halo_1 = build_tilted_armillary_ring(
        r_center=40.6, ring_thick_r=3.2, ring_height_z=5.6, tilt_from_horiz_deg=52.0, z_center=125.0, yaw_deg=0.0
    )
    halo_2 = build_tilted_armillary_ring(
        r_center=40.6, ring_thick_r=3.2, ring_height_z=5.6, tilt_from_horiz_deg=52.0, z_center=125.0, yaw_deg=180.0
    )

    return cp.batch_add([collars, m_cage, waist, halo_1, halo_2] + fins)


# ==============================================================================
# MASTER V6 BUILDER & STRICT QA VERIFIER
# ==============================================================================
def build_v6_prototype(
    spec: dict,
    cutter: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    lab_dir: Path,
    round_tag: str = "R1",
) -> dict:
    ts = time.perf_counter()
    slug = f"{spec['stem']}_{round_tag}.stl"
    title = spec["title"]

    collars = v5r2.build_bespoke_turned_collars(style=spec.get("collar_style", "cathedral_plinth"), segs=160)
    col_rel_fn = spec.get("collar_relief_fn")
    if col_rel_fn is not None:
        m_cr = col_rel_fn()
        y1_c = spec.get("col_y1", 23.0)
        cr_bot = wrap3.wrap_periodic_360(m_cr, 0.0, y1_c, 0.0, y1_c, 26.80, 0.78, max_edge=1.65, flip_y=False)
        cr_top = wrap3.wrap_periodic_360(m_cr, 0.0, y1_c, SHAFT_H - y1_c, SHAFT_H, 26.80, 0.78, max_edge=1.65, flip_y=True)
        collars = collars + cr_bot + cr_top

    combined = spec["cyl_fn"](collars)
    combined = combined ^ staff_kit.cyl_tube(0.0, 56.0, 0.0, SHAFT_H, segs=160)

    m_shaft = qa.ground_manifold(combined - cutter, center_xy=False)
    comps = m_shaft.decompose()
    real_comps = [c for c in comps if c.volume() > 1.0]
    if len(real_comps) != len(comps) and real_comps:
        m_shaft = staff_kit.batch_add(real_comps)

    out_p = lab_dir / slug
    qa.write_binary_stl(m_shaft, out_p, header_text=f"@cosplaydad3d V6 Lab {round_tag} {title}")
    rep = v4.msu.audit_stl_watertight(out_p)
    if not rep["is_closed_manifold"]:
        try:
            rep = v4.seal_if_needed(out_p)
        except Exception as exc:
            print(f"    [WARN] seal fallback on {slug}: {exc}")
            qa.write_binary_stl(m_shaft, out_p, header_text=f"@cosplaydad3d V6 Lab {round_tag} {title}")
            rep = v4.msu.audit_stl_watertight(out_p)

    try:
        m_final = wrap3.load_stl_as_manifold(out_p)
    except Exception:
        m_final = m_shaft
    isl = len(m_final.decompose())

    colls = {k: round(max(0.0, (m_final ^ s).volume()), 4) for k, s in coll_solids.items()}
    struct = v4.measure_structural_and_light_metrics(out_p)
    tm_sh = trimesh.load(str(out_p), process=False)
    bb = tm_sh.bounds[1] - tm_sh.bounds[0]
    pla_g = round(m_final.volume() * 0.00124, 1)
    ok = rep["is_closed_manifold"] and (isl == 1) and all(v == 0.0 for v in colls.values())

    print(
        f"  [{'PASS' if ok else 'FAIL'}] {slug:48s} | {rep['triangles']:>7,} tris | "
        f"OD {max(bb[0], bb[1]):5.2f}x{bb[2]:5.1f} | {pla_g:5.1f}g | "
        f"open={rep['open_edges']} nm={rep['nonmanifold_edges']} isl={isl} | "
        f"min_x={struct['min_xsec_mm2']:5.1f} avg_x={struct['avg_xsec_mm2']:5.1f} open%={struct['geo_open_light_pct']:4.1f} | "
        f"coll={list(colls.values())} | {time.perf_counter()-ts:.1f}s"
    )
    return {
        "idx": spec["idx"], "round": round_tag, "slug": slug, "title": title,
        "tris": int(rep["triangles"]), "od_mm": round(float(max(bb[0], bb[1])), 2),
        "h_mm": round(float(bb[2]), 2), "pla_g": pla_g,
        "watertight": rep, "islands": isl, "collisions_mm3": colls,
        "structural_and_light": struct, "ok": ok,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Only build specific V6 tech indices (1..6)")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else None

    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    mw42_dir = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42_dir / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    lab_dir = core_dir / "V6_Beyond_NextLevel_Lab"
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
        dict(idx=1, stem="V6_01_Godslayer_Twisted_Buttresses", title="V6 01: Godslayer 60° Twisted Helical Buttresses",
             cyl_fn=build_v6_01_godslayer_twisted_buttresses_cyl, collar_style="cathedral_plinth",
             collar_relief_fn=v5r2.build_riveted_armor_collar_relief),
        dict(idx=2, stem="V6_02_Carian_Imperial_Spire", title="V6 02: Carian 3-Story Rising Cathedral Spire",
             cyl_fn=build_v6_02_carian_imperial_spire_cyl, collar_style="cathedral_plinth",
             collar_relief_fn=v47.collar_relief_06_cathedral_roses),
        dict(idx=3, stem="V6_03_DrakeKnight_Furnace_Plate", title="V6 03: Drake-Knight Overlapping Furnace Plate",
             cyl_fn=build_v6_03_drakeknight_furnace_plate_cyl, collar_style="forged_armor",
             collar_relief_fn=v5r2.build_riveted_armor_collar_relief),
        dict(idx=4, stem="V6_04_Elden_Celestial_Orrery", title="V6 04: Elden Celestial Floating Armillary Orrery",
             cyl_fn=build_v6_04_celestial_orrery_cyl, collar_style="gothic_stepped",
             collar_relief_fn=v47.collar_relief_07_celestial_gadroon_stars),
        dict(idx=5, stem="V6_05_Erdtree_Ossuary_OpenVDB", title="V6 05: Erdtree OpenVDB Sculpted Root-Ossuary",
             cyl_fn=build_v6_05_erdtree_openvdb_ossuary_cyl, collar_style="root_ferrule",
             collar_relief_fn=v5r2.build_root_claw_collar_relief, col_y1=27.0),
        dict(idx=6, stem="V6_06_APEX_Sovereign_Overlord", title="V6 06 APEX: THE SOVEREIGN OVERLORD (Twisted + Halo + Pinnacles!)",
             cyl_fn=build_v6_06_apex_sovereign_overlord_cyl, collar_style="cathedral_plinth",
             collar_relief_fn=v5r2.build_riveted_armor_collar_relief),
    ]

    qa_path = lab_dir / "v6_lab_R1_qa.json"
    existing = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("=== V6 BEYOND-NEXT-LEVEL LAB — ROUND 1 (6 NEVER-BEFORE-TRIED TECHNIQUES!) ===")
    for sp in specs:
        if only_set is not None and sp["idx"] not in only_set:
            continue
        rec = build_v6_prototype(sp, cutter, coll_solids, lab_dir, round_tag="R1")
        existing[sp["idx"]] = rec

    ordered = [existing[i] for i in sorted(existing.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only_set is not None or len(ordered) == 6)
    print(f"\nV6 LAB ROUND 1 COMPLETE in {time.perf_counter()-t0:.1f}s | ALL_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
