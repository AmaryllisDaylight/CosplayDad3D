#!/usr/bin/env python3
"""
AutoLab V4 Arcane Botanical — Round 8 ZBrush-SDF + Multi-Material Breakthrough (`build_props_r8.py`)
====================================================================================================
  1. `P1_StaffHead`: TRUE smooth-union (`smax`, `k=3.6 mm`) volumetric SDF ancient bog-wood roots
     (ZERO intersecting pipe seams! Organic webbed fork crotches! Continuous helical bark ridges!)
     + **Separate Cast-Bronze Flowing-Celtic Hourglass Ferrule** (`collar_stl`, `32/38 mm` EmberCore!)
     + Voronoi-fractured deep emerald quartz cluster!
  2. `P2_ElvenLantern`: Fuses **R5's blind-winning curved bell/ogee embossed heart-leaf dome**
     (ZERO flat pyramid!) + crisp raised frame borders & clean pierced Gothic skirt cutouts
     + **R7's lush 12-petal lotus basin, tapered flat S-scroll ribbons, 3-lobed ivy leaves,
     continuous Gothic cusp tracery, single clean bail ring, swollen fluted lotus-bud finial**,
     & cool moonlight inner bounce (`led_mult=0.012`)!
  3. `P3_AstralScepter`: Thick solid **8.3 mm+ bronze web** double-beveled jewel-channel outer halo
     (ZERO clipping/thin rune web!), smooth turned baluster pedestal (ZERO triangular skirt notches!),
     4 inward-pointing triangular cardinal chevron clasps, 4 diagonal riveted straps,
     8 collared radial tension spokes + spherical gimbal bearings, twin-rail crescent cradle,
     soaring concave-waisted 4-point Gothic spearhead, & royal-amethyst inner gimbal bounce!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from build_props_r5 import _build_seamless_embossed_leaf_dome
from cosplaydad.cad.parts.arcane_botanical import (
    _RUNE_GLYPHS,
    _make_v_groove_bar_3d,
    batch_diff,
    batch_union,
    build_embercore_socket_collar,
    build_engraved_astral_ring,
    build_faceted_arcane_crystal,
    build_flowing_celtic_sleeve,
    build_lotus_cup_cradle,
    build_milgrain_beaded_ring,
    build_revolved_profile,
    build_sdf_gnarled_root_cluster,
    build_suspension_bail_ring,
    build_three_lobed_ivy_leaf,
    build_trunnion_pin,
    build_vine_keel_tube,
    build_wide_beveled_crescent_arm,
    closest_point_on_ring,
    loft_closed_rings,
    make_hollow_diffuser_shell,
    place_leaf_along_tangent,
    transform_manifold,
)


def build_p1_r8() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    """Returns `(wood_roots_only, separate_bronze_collar, crystal_solid, diffuser_1p64)`.
    Note: `run_r8.py` exports `Body.stl = union(wood_roots, collar)` for single-piece QA,
    while passing `Roots.stl` + `Collar.stl` to Cycles for rich dual-material Hero rendering!
    """
    outer_prof = [
        (27.0, 0.0), (29.2, 2.8), (28.0, 6.2), (24.0, 10.6),
        (20.6, 15.8), (20.2, 31.0), (20.8, 46.8), (25.2, 53.0),
        (28.8, 56.8), (28.8, 62.2), (26.6, 65.4), (20.5, 65.4),
    ]
    collar = build_embercore_socket_collar(
        outer_profile_rz=outer_prof, bore_d_bottom_mm=38.30, bore_d_upper_mm=32.30,
        wire_bore_d_mm=16.0, step_z=24.0,
        add_rivets=[(27.0, 7.6, 1.15, 24), (26.8, 52.0, 1.15, 24)],
        n_seg=128,
    )
    collar = batch_union([collar, build_flowing_celtic_sleeve(r_inner_pocket=20.5, z0=14.5, z1=47.5, n_repeats=4, strap_w=3.2, strap_t=2.1)])
    collar = batch_diff(collar, [mf.Manifold.cylinder(72.0, 8.0, 8.0, 32).translate([0.0, 0.0, -2.0])])

    hero_c = build_faceted_arcane_crystal("hex_prism_spire", radius=25.5, height=166.0, n_sides=6, seed=4.2, asymmetry=0.14, bottom_taper_frac=0.22, top_taper_frac=0.29)
    sh1 = transform_manifold(build_faceted_arcane_crystal("hex_prism_spire", radius=9.8, height=62.0, n_sides=6, seed=11.4, asymmetry=0.16), rx_deg=18.0, ry_deg=-22.0, translate=(-11.5, -8.5, 12.0))
    sh2 = transform_manifold(build_faceted_arcane_crystal("hex_prism_spire", radius=8.6, height=54.0, n_sides=6, seed=19.2, asymmetry=0.15), rx_deg=-16.0, ry_deg=24.0, translate=(12.5, 8.5, 14.0))
    c_raw = batch_union([hero_c, sh1, sh2])
    crystal = transform_manifold(c_raw, rz_deg=22.0, translate=(0.0, 0.0, 122.0))
    diffuser = make_hollow_diffuser_shell(hero_c, wall_mm=1.64, led_entry_bore_r=10.5, bottom_cut_z=12.0)
    diffuser = transform_manifold(diffuser, rz_deg=22.0, translate=(0.0, 0.0, 122.0))

    # TRUE Smooth-Union SDF Gnarled Ancient Bog-Wood Roots (ZERO intersecting pipe creases!)
    strands: List[Dict[str, object]] = [
        {"ctrl_pts": [(-13,-11,60),(-21,-8,88),(-39,5,124),(-56,14,162),(-46,12,202),(-39,-5,238),(-40,-9,270),(-21,-4,300)],
         "ctrl_radii": [11.0,9.8,8.8,9.2,6.8,5.2,3.8,1.8], "seed": 1.1},
        {"ctrl_pts": [(-39,-5,228),(-50,-11,246),(-58,-17,264),(-50,-13,282)],
         "ctrl_radii": [4.8,3.6,2.4,1.3], "seed": 2.3},
        {"ctrl_pts": [(13,11,60),(22,13,90),(41,5,128),(58,-11,166),(48,-17,208),(41,-5,244),(36,7,278),(20,3,320)],
         "ctrl_radii": [11.2,10.0,9.0,9.6,7.2,5.4,3.9,1.8], "seed": 3.7},
        {"ctrl_pts": [(41,-5,234),(52,-13,252),(59,-19,270),(53,-15,288)],
         "ctrl_radii": [4.9,3.7,2.5,1.3], "seed": 4.9},
        # Front curving intertwined root basket leaving open lower diamond void (`Z = 92..126 mm`)
        {"ctrl_pts": [(-9,-20,60),(-18,-25,84),(-23,-29,114),(-6,-34,144),(18,-32,174),(23,-19,208)],
         "ctrl_radii": [8.6,7.6,6.8,5.8,4.3,1.8], "seed": 5.5},
        {"ctrl_pts": [(9,-20,60),(19,-24,86),(24,-27,116),(5,-36,146),(-19,-31,180),(-22,-17,214)],
         "ctrl_radii": [8.4,7.4,6.6,5.6,4.2,1.8], "seed": 6.8},
        # Deep rear 360-deg roots
        {"ctrl_pts": [(-14,19,60),(-23,29,98),(-34,37,148),(-28,33,198),(-14,25,242)],
         "ctrl_radii": [9.6,8.6,7.4,5.2,2.2], "seed": 7.4},
        {"ctrl_pts": [(14,19,60),(24,29,98),(35,35,150),(28,31,202),(15,23,248)],
         "ctrl_radii": [9.6,8.6,7.4,5.2,2.2], "seed": 8.2},
        {"ctrl_pts": [(0,22,60),(8,30,92),(-5,36,134),(9,30,178),(2,22,222)],
         "ctrl_radii": [8.8,7.6,6.8,5.2,2.6], "seed": 9.9},
        # Collar-grip gnarled root buttresses flowing organically into bronze collar lip
        {"ctrl_pts": [(-19,-16,58),(-24,-18,70),(-26,-12,88),(-33,-4,116)],
         "ctrl_radii": [7.2,7.0,6.2,5.2], "seed": 14.2},
        {"ctrl_pts": [(19,16,58),(24,18,70),(26,12,88),(35,4,118)],
         "ctrl_radii": [7.2,7.0,6.2,5.2], "seed": 15.6},
        {"ctrl_pts": [(-15,-14,60),(0,-17,74),(15,-14,60)],
         "ctrl_radii": [7.6,7.8,7.6], "seed": 18.5},
        {"ctrl_pts": [(-26,-4,132),(-18,20,134),(0,25,136),(18,20,134),(26,-4,132)],
         "ctrl_radii": [5.4,5.0,5.8,5.0,5.4], "seed": 11.7},
    ]
    roots_sdf = build_sdf_gnarled_root_cluster(
        strands, blend_k=3.6, edge_length=1.45, taubin_iters=3,
        bark_amp=1.05, bark_freq=7.0, z_clip_min=57.5,
    )
    # Punch inner wire bore cleanly through roots bottom
    roots_sdf = batch_diff(roots_sdf, [mf.Manifold.cylinder(82.0, 8.0, 8.0, 32).translate([0.0, 0.0, -2.0])])
    return roots_sdf, collar, crystal, diffuser


def build_p2_r8() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    """Fuses R5 blind-winning curved bell/ogee embossed heart-leaf dome + R7 clean botanical cage!"""
    parts: List[mf.Manifold] = []
    n_sides = 6

    finial_bot = build_revolved_profile([
        (0.4, 0.0), (5.8, 22.0), (9.0, 27.0), (5.2, 30.8),
        (4.8, 35.8), (12.0, 40.5), (13.4, 43.0), (0.5, 43.0),
    ], n_seg=6)
    parts.append(finial_bot)

    lotus_cup = build_lotus_cup_cradle(
        z_base=40.0, z_rim=78.0, r_base=11.5, r_rim=37.5,
        n_petals=6, petal_thickness=4.0, petal_flare_deg=18.5, add_inner_tier=True,
    )
    lotus_core = build_revolved_profile([(9.5, 39.0), (24.0, 50.0), (31.5, 64.0), (29.0, 71.0), (14.0, 71.0)], n_seg=72)
    parts.extend([lotus_cup, lotus_core])

    for k in range(n_sides):
        ang = (2.0 * math.pi * k / n_sides) + math.pi / n_sides
        deg = math.degrees(ang)
        s_pts_u = [(22.0, 0.0, 47.0), (33.0, 0.0, 49.0), (40.0, 0.0, 59.0), (37.8, 0.0, 68.0), (33.0, 0.0, 66.0)]
        parts.append(transform_manifold(build_wide_beveled_crescent_arm(s_pts_u, widths_xz=[6.2, 4.8, 3.8, 2.8, 2.0], thicknesses_y=[3.8, 3.2, 2.6, 2.2, 1.8], bevel_frac=0.30, n_samples=24), rz_deg=deg))
        parts.append(transform_manifold(mf.Manifold.sphere(1.85, 14).translate([33.0, 0.0, 66.0]), rz_deg=deg))
        s_pts_l = [(10.0, 0.0, 40.0), (17.2, 0.0, 35.0), (20.4, 0.0, 26.0), (16.5, 0.0, 22.0)]
        parts.append(transform_manifold(build_wide_beveled_crescent_arm(s_pts_l, widths_xz=[5.0, 3.8, 2.9, 1.8], thicknesses_y=[3.2, 2.6, 2.0, 1.6], bevel_frac=0.30, n_samples=20), rz_deg=deg))
        parts.append(transform_manifold(mf.Manifold.sphere(1.5, 12).translate([16.5, 0.0, 22.0]), rz_deg=deg))

    parts.append(build_revolved_profile([(25.0,62.0),(31.8,62.0),(34.2,66.0),(32.4,71.5),(26.0,71.5)], n_seg=72))
    ivy_3 = build_three_lobed_ivy_leaf(length=14.4, width=13.8, thickness=1.9, cup_depth=1.35, n_u=16, n_v=12)

    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_next = 2.0 * math.pi * (k + 1) / n_sides
        ang_mid = 0.5 * (ang + ang_next)
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca
        rib_pts = [(28.5*ca,28.5*sa,64),(37.5*ca,37.5*sa,96),(47*ca,47*sa,134),(56.5*ca,56.5*sa,168),(64.0*ca,64.0*sa,192.0)]
        parts.append(build_vine_keel_tube(rib_pts, [3.4,3.0,2.8,3.2,4.2], n_samples=34, n_theta=16, twist_deg=0.0, keel_amp=0.22))

        vine_pts, vine_rads = [], []
        for s in np.linspace(0.0, 1.0, 24):
            r_c = 28.5 + (61.5 - 28.5) * (s ** 0.88)
            z_c = 64.0 + (188.0 - 64.0) * s
            swirl = 2.2 * math.sin(s * math.pi * 4.0)
            rad_off = 1.9 * math.cos(s * math.pi * 4.0)
            vine_pts.append(((r_c + rad_off) * ca + swirl * ta, (r_c + rad_off) * sa + swirl * tb, z_c))
            vine_rads.append(1.70 - 0.55 * s)
        parts.append(build_vine_keel_tube(vine_pts, vine_rads, n_samples=38, n_theta=12, twist_deg=90.0, keel_amp=0.10))

        # Tuck 3-lobed ivy leaves gracefully INWARD along ribs (clean outer silhouette!)
        for l_s, side_s in ((0.28, 1.0), (0.50, -1.0), (0.68, 1.0)):
            r_c = 28.5 + (61.5 - 28.5) * (l_s ** 0.88)
            z_c = 64.0 + (188.0 - 64.0) * l_s
            dir_l = (-0.28 * ca + side_s * 0.88 * ta, -0.28 * sa + side_s * 0.88 * tb, 0.36)
            parts.append(place_leaf_along_tangent(ivy_3, (r_c * ca, r_c * sa, z_c), dir_l, roll_deg=18.0 * side_s))

        for a_end in (ang, ang_next):
            a_q = a_end + (ang_mid - a_end) * 0.42
            a_c = a_end + (ang_mid - a_end) * 0.72
            parts.append(build_vine_keel_tube([
                (50.5 * math.cos(a_end), 50.5 * math.sin(a_end), 146.0),
                (55.5 * math.cos(a_q), 55.5 * math.sin(a_q), 169.0),
                (54.0 * math.cos(a_c), 54.0 * math.sin(a_c), 180.0),
                (53.5 * math.cos(ang_mid), 53.5 * math.sin(ang_mid), 187.0),
            ], [2.4, 2.2, 2.0, 2.3], n_samples=20, n_theta=12, twist_deg=0.0, keel_amp=0.18))
            parts.append(build_vine_keel_tube([
                (52.0 * math.cos(a_end), 52.0 * math.sin(a_end), 168.0),
                (54.0 * math.cos(a_q), 54.0 * math.sin(a_q), 175.0),
                (53.5 * math.cos(ang_mid), 53.5 * math.sin(ang_mid), 185.0),
            ], [1.6, 1.5, 1.5], n_samples=16, n_theta=10, twist_deg=0.0, keel_amp=0.12))

        low_arch = [
            (29.0 * math.cos(ang), 29.0 * math.sin(ang), 68.0),
            (37.0 * math.cos(ang_mid), 37.0 * math.sin(ang_mid), 90.0),
            (29.0 * math.cos(ang_next), 29.0 * math.sin(ang_next), 68.0),
        ]
        parts.append(build_vine_keel_tube(low_arch, [1.85, 1.55, 1.85], n_samples=18, n_theta=12, twist_deg=0.0, keel_amp=0.12))

    # Crisp flared pagoda eaves cornice brim + R5's BLIND-WINNING curved ogee embossed heart-leaf dome!
    eaves_brim = build_revolved_profile([
        (51.0, 183.0), (77.5, 186.2), (78.4, 189.2), (71.5, 193.2),
        (57.5, 196.2), (49.0, 189.0), (49.0, 183.0),
    ], n_seg=6)
    parts.append(eaves_brim)
    parts.append(_build_seamless_embossed_leaf_dome(z_rim=189.0, z_apex=244.0, r_rim=64.5, r_apex=10.5, wall_mm=4.8, n_ribs=6, scallop_drop=8.5))
    parts.append(mf.Manifold.cylinder(10.0, 14.5, 10.5, 32).translate([0.0, 0.0, 236.0]))

    bud = build_revolved_profile([
        (13.5, 240.0), (14.2, 242.5), (9.0, 246.5), (12.8, 253.5),
        (13.6, 259.5), (10.2, 266.5), (4.6, 272.5), (6.0, 274.5), (3.4, 276.5), (0.5, 276.5),
    ], n_seg=64)
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(build_vine_keel_tube([
            (8.5*ca, 8.5*sa, 247.5), (13.4*ca, 13.4*sa, 256.0), (11.2*ca, 11.2*sa, 265.0), (4.5*ca, 4.5*sa, 272.0)
        ], [2.2, 2.5, 1.9, 1.0], n_samples=16, n_theta=10, twist_deg=0.0, keel_amp=0.22))
    bail = build_suspension_bail_ring(r_major=10.2, r_minor=2.1, z_center=284.5, n_major=64, n_minor=20)
    parts.extend([bud, bail])

    c_raw = build_faceted_arcane_crystal("moon_briolette", radius=17.4, height=74.0, n_sides=12, seed=3.1)
    crystal = c_raw.translate([0.0, 0.0, 100.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=6.8, bottom_cut_z=6.0).translate([0.0, 0.0, 100.0])
    parts.append(build_trunnion_pin((0.0, 0.0, 244.0), (0.0, 0.0, 170.0), r_start=1.6, r_end=1.1, add_collar=True))

    body = batch_union(parts)
    major = [x for x in body.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P2_R8 has {len(major)} major islands!"
    return body, None, crystal, diffuser


def _build_cardinal_chevron_clasp(r_outer_mid: float, angle_deg: float) -> mf.Manifold:
    outer = loft_closed_rings([
        np.array([(8.8, -7.2, -11.5), (8.8, 7.2, -11.5), (8.8, 7.2, 11.5), (8.8, -7.2, 11.5)]),
        np.array([(-8.0, -7.5, -9.8), (-8.0, 7.5, -9.8), (-8.0, 7.5, 9.8), (-8.0, -7.5, 9.8)]),
        np.array([(-21.0, -3.2, -0.6), (-21.0, 3.2, -0.6), (-21.0, 3.2, 0.6), (-21.0, -3.2, 0.6)]),
    ], cap_start=True, cap_end=True)
    cuts = []
    for ys in (-1.0, 1.0):
        cuts.append(loft_closed_rings([
            np.array([(-4.5, ys * 8.6, -5.2), (-4.5, ys * 8.6, 5.2), (-14.5, ys * 8.6, 0.0)]),
            np.array([(-4.5, ys * 4.8, -5.2), (-4.5, ys * 4.8, 5.2), (-14.5, ys * 4.8, 0.0)]),
        ], cap_start=True, cap_end=True))
    clasp = batch_diff(outer, cuts)
    th = math.radians(angle_deg)
    return transform_manifold(clasp, ry_deg=-angle_deg, translate=(r_outer_mid * math.cos(th), 0.0, r_outer_mid * math.sin(th)))


def build_p3_r8() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    z_c = 188.0
    r_outer_mid = 74.0

    # 1. Smooth Turned-and-Stepped Baluster Pedestal (NO octagonal skirt triangle notches!)
    ped = build_embercore_socket_collar(
        outer_profile_rz=[
            (27.0, 0.0), (29.4, 2.8), (27.6, 6.8), (21.2, 13.5),
            (20.6, 25.0), (24.4, 30.0), (29.4, 34.5), (26.5, 36.5),
        ],
        bore_d_bottom_mm=38.30, bore_d_upper_mm=32.30, wire_bore_d_mm=15.0, step_z=24.0, n_seg=96,
    )
    drum_outer = build_revolved_profile([
        (26.5, 34.5), (30.2, 37.2), (28.2, 40.0), (28.0, 56.5), (30.2, 59.5), (26.8, 65.5), (16.8, 65.5),
    ], n_seg=144)
    rune_cuts = []
    for idx in range(16):
        th = 2.0 * math.pi * idx / 16
        rad_d = np.array([math.cos(th), math.sin(th), 0.0])
        tan_d = np.array([-math.sin(th), math.cos(th), 0.0])
        z_d = np.array([0.0, 0.0, 1.0])
        fc = rad_d * 28.0 + z_d * 48.2
        for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
            rune_cuts.append(_make_v_groove_bar_3d(fc + tan_d * (u0 * 6.0) + z_d * (v0 * 10.2), fc + tan_d * (u1 * 6.0) + z_d * (v1 * 10.2), rad_d, width_mm=1.10, depth_mm=1.35))
    drum_outer = batch_diff(drum_outer, rune_cuts)
    drum_outer = batch_diff(drum_outer, [mf.Manifold.cylinder(72.0, 16.15, 16.15, 64).translate([0, 0, -2.0])])
    drum_beads = batch_union([build_milgrain_beaded_ring(29.4, 38.0, 0.90, 48), build_milgrain_beaded_ring(29.6, 58.8, 0.90, 48)])
    neck = build_revolved_profile([
        (17.5, 63.0), (14.0, 74.0), (10.5, 88.0), (13.0, 94.0), (10.5, 100.0), (0.5, 100.0),
    ], n_seg=64)
    parts: List[mf.Manifold] = [ped, drum_outer, drum_beads, neck]

    # 2. Airy Twin-Rail Ribbon Crescent Cradle w/ Serif Horns & Angled Braces
    for sx in (-1.0, 1.0):
        arm_hi = [(sx*10,0,76),(sx*38,0,86),(sx*70,0,112),(sx*90,0,144),(sx*98,0,162),(sx*103,0,164)]
        parts.append(build_wide_beveled_crescent_arm(arm_hi, widths_xz=[7.0, 6.2, 5.4, 4.6, 3.6, 2.4], thicknesses_y=[6.8, 6.2, 5.4, 4.6, 3.8, 2.8], bevel_frac=0.30))
        arm_lo = [(sx*10,0,66),(sx*40,0,76),(sx*74,0,104),(sx*95,0,139),(sx*102,0,158),(sx*107,0,163)]
        parts.append(build_wide_beveled_crescent_arm(arm_lo, widths_xz=[5.8, 5.0, 4.4, 3.8, 3.0, 2.0], thicknesses_y=[5.6, 5.0, 4.4, 3.8, 3.2, 2.4], bevel_frac=0.30))
        for px, pz0, pz1 in ((39, 76, 86), (72, 104, 112), (92, 139, 144)):
            parts.append(build_trunnion_pin((sx*px, 0, pz0), (sx*px, 0, pz1), r_start=2.0, r_end=2.0, add_collar=False))
        parts.append(mf.Manifold.cube([6.5, 4.2, 3.6], center=True).translate([sx*105.0, 0.0, 163.5]))
        th_b = math.radians(-135.0 if sx < 0 else -45.0)
        parts.append(build_trunnion_pin((sx*70.0, 0.0, 112.0), (r_outer_mid*math.cos(th_b), 0.0, z_c+r_outer_mid*math.sin(th_b)), r_start=3.0, r_end=2.6, add_collar=True))
        parts.append(build_trunnion_pin((sx*11.5, 0.0, 88.0), (sx*44.0, 0.0, 88.0), r_start=2.6, r_end=2.4, add_collar=False))

    # 3. Ring 1 — Ultra-Clean Solid-Core (`8.3 mm` web!) Double-Beveled Outer Halo
    ring_outer = build_engraved_astral_ring(
        r_mid=r_outer_mid, width_rad=14.8, thickness_y=12.6, bevel_mm=1.8,
        n_seg=192, engrave_runes=True, n_runes=32, rune_depth=1.25, rune_width=1.40,
        cardinal_bosses=0, outer_groove=True,
    )
    for deg_c in (0.0, 90.0, 180.0, 270.0):
        ring_outer = batch_union([ring_outer, _build_cardinal_chevron_clasp(r_outer_mid, deg_c)])
    for deg_d in (45.0, 135.0, 225.0, 315.0):
        th = math.radians(deg_d)
        strap = mf.Manifold.cube([17.2, 14.8, 9.4], center=True)
        r1 = mf.Manifold.sphere(2.1, 16).translate([0.0, -7.4, 0.0])
        r2 = mf.Manifold.sphere(2.1, 16).translate([0.0, 7.4, 0.0])
        ring_outer = batch_union([ring_outer, transform_manifold(batch_union([strap, r1, r2]), ry_deg=-deg_d, translate=(r_outer_mid*math.cos(th), 0.0, r_outer_mid*math.sin(th)))])
    parts.append(ring_outer.translate([0.0, 0.0, z_c]))
    parts.append(build_trunnion_pin((0.0, 0.0, 92.0), (0.0, 0.0, z_c - r_outer_mid + 4.0), r_start=5.2, r_end=4.2, add_collar=True))

    # 4. Slender Solid-Core Inner Armillary Rings (`thickness_y=8.4/7.8`!)
    r_mid2, r2_rot = 48.0, (0.0, 0.0, 62.0)
    parts.append(transform_manifold(
        build_engraved_astral_ring(r_mid=r_mid2, width_rad=9.4, thickness_y=8.4, bevel_mm=1.35, n_seg=160, engrave_runes=True, n_runes=20, rune_depth=1.05, rune_width=1.25, cardinal_bosses=0, outer_groove=True),
        rx_deg=r2_rot[0], ry_deg=r2_rot[1], rz_deg=r2_rot[2], translate=(0.0, 0.0, z_c),
    ))
    r_in3, r3_rot = 45.0, (70.0, -20.0, 0.0)
    parts.append(transform_manifold(
        build_engraved_astral_ring(r_mid=r_in3, width_rad=8.8, thickness_y=7.8, bevel_mm=1.25, n_seg=144, engrave_runes=True, n_runes=18, rune_depth=1.00, rune_width=1.20, cardinal_bosses=0, outer_groove=True),
        rx_deg=r3_rot[0], ry_deg=r3_rot[1], rz_deg=r3_rot[2], translate=(0.0, 0.0, z_c),
    ))

    # 5. ALL 8 Ultra-Slender Collared Radial Tension Spokes + Stepped Gimbal Bearing Hubs
    for k in range(8):
        th = math.radians(45.0 * k)
        p_out = (r_outer_mid * math.cos(th), 0.0, z_c + r_outer_mid * math.sin(th))
        p2, d2 = closest_point_on_ring(p_out, r_mid2, r2_rot[0], r2_rot[1], r2_rot[2], center=(0.0, 0.0, z_c))
        p3, d3 = closest_point_on_ring(p_out, r_in3, r3_rot[0], r3_rot[1], r3_rot[2], center=(0.0, 0.0, z_c))
        target = (p2 if d2 <= d3 else p3) if k in (0, 2, 4, 6) else (p3 if k in (1, 5) else p2)
        parts.append(build_trunnion_pin(p_out, target, r_start=2.4, r_end=1.9, add_collar=True))
        parts.append(mf.Manifold.sphere(4.1 if k % 2 == 0 else 3.4, 16).translate(target.tolist()))
        parts.append(mf.Manifold.sphere(3.2, 14).translate([(r_outer_mid - 7.8)*math.cos(th), 0.0, z_c + (r_outer_mid - 7.8)*math.sin(th)]))
    for th_s in (0.0, math.pi):
        p_probe = (r_mid2 * math.cos(th_s) * math.cos(math.radians(r2_rot[2])), r_mid2 * math.cos(th_s) * math.sin(math.radians(r2_rot[2])), z_c + r_mid2 * math.sin(th_s))
        p_on3, _ = closest_point_on_ring(p_probe, r_in3, r3_rot[0], r3_rot[1], r3_rot[2], center=(0.0, 0.0, z_c))
        parts.append(build_trunnion_pin(p_probe, p_on3, r_start=2.3, r_end=2.1, add_collar=True))

    # 6. Royal-Amethyst Bipyramid Crystal (DEAD-CENTER @ z_c!)
    c_raw = build_faceted_arcane_crystal("astral_octahedron", radius=18.5, height=58.0, n_sides=8, seed=9.0)
    crystal = c_raw.translate([0.0, 0.0, z_c - 29.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=6.8, bottom_cut_z=5.0).translate([0.0, 0.0, z_c - 29.0])
    parts.append(build_trunnion_pin((0.0, 0.0, z_c - r_outer_mid + 3.0), (0.0, 0.0, z_c - 22.0), r_start=2.2, r_end=1.25, add_collar=True))
    parts.append(build_trunnion_pin((0.0, 0.0, z_c + r_outer_mid - 3.0), (0.0, 0.0, z_c + 22.0), r_start=2.2, r_end=1.25, add_collar=True))

    # 7. Soaring Concave-Waisted 4-Point Gothic Spearhead Finial
    z_top = z_c + r_outer_mid + 4.0
    s_rings = [
        np.array([(-9.2,0.0,z_top-4.0),(0.0,-5.0,z_top-4.0),(9.2,0.0,z_top-4.0),(0.0,5.0,z_top-4.0)]),
        np.array([(-5.2,0.0,z_top+10.0),(0.0,-3.8,z_top+10.0),(5.2,0.0,z_top+10.0),(0.0,3.8,z_top+10.0)]),
        np.array([(-6.8,0.0,z_top+18.0),(0.0,-4.4,z_top+18.0),(6.8,0.0,z_top+18.0),(0.0,4.4,z_top+18.0)]),
        np.array([(-3.2,0.0,z_top+38.0),(0.0,-2.0,z_top+38.0),(3.2,0.0,z_top+38.0),(0.0,2.0,z_top+38.0)]),
    ]
    main_spire = loft_closed_rings(s_rings, cap_start=True, cap_end=True, end_center=np.array([0.0, 0.0, 330.0]))
    wx = 25.0
    wing_l = loft_closed_rings([
        np.array([(0,-4.4,z_top+17),(0,0,z_top+24.5),(0,4.4,z_top+17),(0,0,z_top+9.5)]),
        np.array([(-(wx-3),-1.6,z_top+17),(-(wx-3),0,z_top+19.2),(-(wx-3),1.6,z_top+17),(-(wx-3),0,z_top+14.8)]),
    ], cap_start=True, cap_end=True, end_center=np.array([-wx, 0.0, z_top + 17.0]))
    wing_r = loft_closed_rings([
        np.array([(0,-4.4,z_top+17),(0,0,z_top+24.5),(0,4.4,z_top+17),(0,0,z_top+9.5)]),
        np.array([(wx-3,-1.6,z_top+17),(wx-3,0,z_top+19.2),(wx-3,1.6,z_top+17),(wx-3,0,z_top+14.8)]),
    ], cap_start=True, cap_end=True, end_center=np.array([wx, 0.0, z_top + 17.0]))
    parts.extend([main_spire, wing_l, wing_r])

    body = batch_union(parts)
    body = batch_diff(body, [mf.Manifold.cylinder(72.0, 7.5, 7.5, 32).translate([0.0, 0.0, -2.0])])
    major = [x for x in body.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P3_R8 has {len(major)} major islands!"
    return body, None, crystal, diffuser


BUILDERS_R8 = {
    "P1_StaffHead": build_p1_r8,
    "P2_ElvenLantern": build_p2_r8,
    "P3_AstralScepter": build_p3_r8,
}
