#!/usr/bin/env python3
"""
AutoLab V4 Arcane Botanical — Round 9 Final Polish & Dual-Tier Weta Confirmation (`run_r9_final.py`)
=====================================================================================================
Fixes:
  1. `P1_StaffHead R9`: Shared-frame export (NO Z-shift bug!) grounding cast-bronze Celtic
     ferrule EXACTLY at `Z=0..65.4 mm` beneath ZBrush-smooth `smax` SDF bog-wood roots (`bark_amp=1.35`,
     `edge_length=1.25` for crisp ancient bark furrows!) + Voronoi-fractured emerald quartz cluster!
  2. `P2_ElvenLantern R9`: `R8` curved embossed ogee heart-leaf dome tightened slightly + taller
     open pierced Gothic skirt arches + wider graceful flat S-scroll volutes + 3-lobed ivy + crisp
     ice-blue Voronoi briolette crystal!
  3. `P3_AstralScepter R9`: Eliminates `c_tri` 3-o-clock chevron optical notch 100% (solid beveled
     triangular chevron shields w/ shallow 1.2mm recessed inlay + rivets!), slightly wider exact-fit
     outer halo (`r_outer_mid=76.5`), turned baluster pedestal + incised rune drum + 48-bead milgrain,
     twin-rail lyre crescent, 8 collared spokes, & soaring concave-waisted spearhead spire!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw, ImageFont

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from build_props import BUILDERS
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
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept, export_manifold_stl
from cosplaydad.labs.autolab.mesh_io import _write_binary_stl

from botanical_render import render_botanical_batch
from judge_and_gallery import make_blind_ab


def _export_in_shared_frame(m: mf.Manifold, out_path: Path, keep_largest: bool = False) -> Path:
    """Export manifold in EXACT current world coordinates (ZERO Z re-centering drift!)."""
    if keep_largest:
        comps = m.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: c.volume(), reverse=True)
            m = comps[0]
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    p0, p1, p2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    areas2 = np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    good = (tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0]) & (areas2 > 1e-10)
    _write_binary_stl(verts, tris[good], out_path)
    return out_path


def build_p1_r9() -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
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

    strands: List[Dict[str, object]] = [
        {"ctrl_pts": [(-13,-11,60),(-21,-8,88),(-39,5,124),(-56,14,162),(-46,12,202),(-39,-5,238),(-40,-9,270),(-21,-4,300)],
         "ctrl_radii": [11.0,9.8,8.8,9.2,6.8,5.2,3.8,1.8], "seed": 1.1},
        {"ctrl_pts": [(-39,-5,228),(-50,-11,246),(-58,-17,264),(-50,-13,282)],
         "ctrl_radii": [4.8,3.6,2.4,1.3], "seed": 2.3},
        {"ctrl_pts": [(13,11,60),(22,13,90),(41,5,128),(58,-11,166),(48,-17,208),(41,-5,244),(36,7,278),(20,3,320)],
         "ctrl_radii": [11.2,10.0,9.0,9.6,7.2,5.4,3.9,1.8], "seed": 3.7},
        {"ctrl_pts": [(41,-5,234),(52,-13,252),(59,-19,270),(53,-15,288)],
         "ctrl_radii": [4.9,3.7,2.5,1.3], "seed": 4.9},
        {"ctrl_pts": [(-9,-20,60),(-18,-25,84),(-23,-29,114),(-6,-34,144),(18,-32,174),(23,-19,208)],
         "ctrl_radii": [8.6,7.6,6.8,5.8,4.3,1.8], "seed": 5.5},
        {"ctrl_pts": [(9,-20,60),(19,-24,86),(24,-27,116),(5,-36,146),(-19,-31,180),(-22,-17,214)],
         "ctrl_radii": [8.4,7.4,6.6,5.6,4.2,1.8], "seed": 6.8},
        {"ctrl_pts": [(-14,19,60),(-23,29,98),(-34,37,148),(-28,33,198),(-14,25,242)],
         "ctrl_radii": [9.6,8.6,7.4,5.2,2.2], "seed": 7.4},
        {"ctrl_pts": [(14,19,60),(24,29,98),(35,35,150),(28,31,202),(15,23,248)],
         "ctrl_radii": [9.6,8.6,7.4,5.2,2.2], "seed": 8.2},
        {"ctrl_pts": [(0,22,60),(8,30,92),(-5,36,134),(9,30,178),(2,22,222)],
         "ctrl_radii": [8.8,7.6,6.8,5.2,2.6], "seed": 9.9},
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
        strands, blend_k=3.2, edge_length=1.25, taubin_iters=2,
        bark_amp=1.35, bark_freq=7.5, z_clip_min=57.5,
    )
    roots_sdf = batch_diff(roots_sdf, [mf.Manifold.cylinder(82.0, 8.0, 8.0, 32).translate([0.0, 0.0, -2.0])])
    return roots_sdf, collar, crystal, diffuser


def build_p2_r9() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    parts: List[mf.Manifold] = []
    n_sides = 6
    finial_bot = build_revolved_profile([
        (0.4, 0.0), (5.8, 22.0), (9.0, 27.0), (5.2, 30.8),
        (4.8, 35.8), (12.0, 40.5), (13.4, 43.0), (0.5, 43.0),
    ], n_seg=6)
    parts.append(finial_bot)

    lotus_cup = build_lotus_cup_cradle(z_base=40.0, z_rim=78.0, r_base=11.5, r_rim=37.5, n_petals=6, petal_thickness=4.0, petal_flare_deg=18.5, add_inner_tier=True)
    lotus_core = build_revolved_profile([(9.5, 39.0), (24.0, 50.0), (31.5, 64.0), (29.0, 71.0), (14.0, 71.0)], n_seg=72)
    parts.extend([lotus_cup, lotus_core])

    for k in range(n_sides):
        ang = (2.0 * math.pi * k / n_sides) + math.pi / n_sides
        deg = math.degrees(ang)
        s_pts_u = [(22.0, 0.0, 47.0), (34.0, 0.0, 48.0), (43.5, 0.0, 58.0), (41.0, 0.0, 68.5), (35.0, 0.0, 66.0)]
        parts.append(transform_manifold(build_wide_beveled_crescent_arm(s_pts_u, widths_xz=[6.2, 4.8, 3.8, 2.8, 2.0], thicknesses_y=[3.8, 3.2, 2.6, 2.2, 1.8], bevel_frac=0.30, n_samples=24), rz_deg=deg))
        parts.append(transform_manifold(mf.Manifold.sphere(1.9, 14).translate([35.0, 0.0, 66.0]), rz_deg=deg))
        s_pts_l = [(10.0, 0.0, 40.0), (18.2, 0.0, 34.5), (22.0, 0.0, 25.0), (17.5, 0.0, 21.0)]
        parts.append(transform_manifold(build_wide_beveled_crescent_arm(s_pts_l, widths_xz=[5.0, 3.8, 2.9, 1.8], thicknesses_y=[3.2, 2.6, 2.0, 1.6], bevel_frac=0.30, n_samples=20), rz_deg=deg))
        parts.append(transform_manifold(mf.Manifold.sphere(1.55, 12).translate([17.5, 0.0, 21.0]), rz_deg=deg))

    parts.append(build_revolved_profile([(25.0,62.0),(31.8,62.0),(34.2,66.0),(32.4,71.5),(26.0,71.5)], n_seg=72))
    ivy_3 = build_three_lobed_ivy_leaf(length=14.4, width=13.8, thickness=1.9, cup_depth=1.35, n_u=16, n_v=12)

    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_next = 2.0 * math.pi * (k + 1) / n_sides
        ang_mid = 0.5 * (ang + ang_next)
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca
        rib_pts = [(28.5*ca,28.5*sa,64),(37.5*ca,37.5*sa,96),(47*ca,47*sa,134),(56.0*ca,56.0*sa,168),(62.5*ca,62.5*sa,192.0)]
        parts.append(build_vine_keel_tube(rib_pts, [3.4,3.0,2.8,3.2,4.2], n_samples=34, n_theta=16, twist_deg=0.0, keel_amp=0.22))

        vine_pts, vine_rads = [], []
        for s in np.linspace(0.0, 1.0, 24):
            r_c = 28.5 + (60.0 - 28.5) * (s ** 0.88)
            z_c = 64.0 + (188.0 - 64.0) * s
            swirl = 2.2 * math.sin(s * math.pi * 4.0)
            rad_off = 1.9 * math.cos(s * math.pi * 4.0)
            vine_pts.append(((r_c + rad_off) * ca + swirl * ta, (r_c + rad_off) * sa + swirl * tb, z_c))
            vine_rads.append(1.70 - 0.55 * s)
        parts.append(build_vine_keel_tube(vine_pts, vine_rads, n_samples=38, n_theta=12, twist_deg=90.0, keel_amp=0.10))

        for l_s, side_s in ((0.28, 1.0), (0.50, -1.0), (0.68, 1.0)):
            r_c = 28.5 + (60.0 - 28.5) * (l_s ** 0.88)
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

    eaves_brim = build_revolved_profile([
        (51.0, 183.0), (75.5, 186.2), (76.2, 189.2), (69.5, 193.2),
        (56.5, 196.2), (49.0, 189.0), (49.0, 183.0),
    ], n_seg=6)
    parts.append(eaves_brim)
    parts.append(_build_seamless_embossed_leaf_dome(z_rim=189.0, z_apex=244.0, r_rim=61.5, r_apex=10.5, wall_mm=4.8, n_ribs=6, scallop_drop=8.5))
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
    assert len(major) == 1, f"P2_R9 has {len(major)} major islands!"
    return body, None, crystal, diffuser


def _build_solid_beveled_chevron(r_outer_mid: float, angle_deg: float) -> mf.Manifold:
    """SOLID beveled triangular chevron arrowhead clasp (NO deep notch cutout!) w/ proud dome rivets!"""
    outer = loft_closed_rings([
        np.array([(9.2, -7.2, -11.5), (9.2, 7.2, -11.5), (9.2, 7.2, 11.5), (9.2, -7.2, 11.5)]),
        np.array([(-7.8, -7.8, -10.2), (-7.8, 7.8, -10.2), (-7.8, 7.8, 10.2), (-7.8, -7.8, 10.2)]),
        np.array([(-21.0, -3.2, -0.6), (-21.0, 3.2, -0.6), (-21.0, 3.2, 0.6), (-21.0, -3.2, 0.6)]),
    ], cap_start=True, cap_end=True)
    # Shallow proud raised inner chevron emblem + rivets (ZERO notched ring illusion!)
    emblem = loft_closed_rings([
        np.array([(-3.5, -8.8, -5.2), (-3.5, 8.8, -5.2), (-3.5, 8.8, 5.2), (-3.5, -8.8, 5.2)]),
        np.array([(-13.5, -8.2, -0.5), (-13.5, 8.2, -0.5), (-13.5, 8.2, 0.5), (-13.5, -8.2, 0.5)]),
    ], cap_start=True, cap_end=True)
    r1 = mf.Manifold.sphere(1.9, 14).translate([2.0, -7.8, 0.0])
    r2 = mf.Manifold.sphere(1.9, 14).translate([2.0, 7.8, 0.0])
    clasp = batch_union([outer, emblem, r1, r2])
    th = math.radians(angle_deg)
    return transform_manifold(clasp, ry_deg=-angle_deg, translate=(r_outer_mid * math.cos(th), 0.0, r_outer_mid * math.sin(th)))


def build_p3_r9() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    z_c = 188.0
    r_outer_mid = 76.5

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

    for sx in (-1.0, 1.0):
        arm_hi = [(sx*10,0,76),(sx*38,0,86),(sx*71,0,112),(sx*92,0,144),(sx*100,0,162),(sx*105,0,164)]
        parts.append(build_wide_beveled_crescent_arm(arm_hi, widths_xz=[7.0, 6.2, 5.4, 4.6, 3.6, 2.4], thicknesses_y=[6.8, 6.2, 5.4, 4.6, 3.8, 2.8], bevel_frac=0.30))
        arm_lo = [(sx*10,0,66),(sx*40,0,76),(sx*75,0,104),(sx*97,0,139),(sx*104,0,158),(sx*109,0,163)]
        parts.append(build_wide_beveled_crescent_arm(arm_lo, widths_xz=[5.8, 5.0, 4.4, 3.8, 3.0, 2.0], thicknesses_y=[5.6, 5.0, 4.4, 3.8, 3.2, 2.4], bevel_frac=0.30))
        for px, pz0, pz1 in ((39, 76, 86), (73, 104, 112), (94, 139, 144)):
            parts.append(build_trunnion_pin((sx*px, 0, pz0), (sx*px, 0, pz1), r_start=2.0, r_end=2.0, add_collar=False))
        parts.append(mf.Manifold.cube([6.5, 4.2, 3.6], center=True).translate([sx*107.0, 0.0, 163.5]))
        th_b = math.radians(-135.0 if sx < 0 else -45.0)
        parts.append(build_trunnion_pin((sx*71.0, 0.0, 112.0), (r_outer_mid*math.cos(th_b), 0.0, z_c+r_outer_mid*math.sin(th_b)), r_start=3.0, r_end=2.6, add_collar=True))
        parts.append(build_trunnion_pin((sx*11.5, 0.0, 88.0), (sx*44.0, 0.0, 88.0), r_start=2.6, r_end=2.4, add_collar=False))

    ring_outer = build_engraved_astral_ring(
        r_mid=r_outer_mid, width_rad=15.0, thickness_y=12.6, bevel_mm=1.8,
        n_seg=192, engrave_runes=True, n_runes=32, rune_depth=1.25, rune_width=1.40,
        cardinal_bosses=0, outer_groove=True,
    )
    for deg_c in (0.0, 90.0, 180.0, 270.0):
        ring_outer = batch_union([ring_outer, _build_solid_beveled_chevron(r_outer_mid, deg_c)])
    for deg_d in (45.0, 135.0, 225.0, 315.0):
        th = math.radians(deg_d)
        strap = mf.Manifold.cube([17.4, 14.8, 9.6], center=True)
        r1 = mf.Manifold.sphere(2.1, 16).translate([0.0, -7.4, 0.0])
        r2 = mf.Manifold.sphere(2.1, 16).translate([0.0, 7.4, 0.0])
        ring_outer = batch_union([ring_outer, transform_manifold(batch_union([strap, r1, r2]), ry_deg=-deg_d, translate=(r_outer_mid*math.cos(th), 0.0, r_outer_mid*math.sin(th)))])
    parts.append(ring_outer.translate([0.0, 0.0, z_c]))
    parts.append(build_trunnion_pin((0.0, 0.0, 92.0), (0.0, 0.0, z_c - r_outer_mid + 4.0), r_start=5.2, r_end=4.2, add_collar=True))

    r_mid2, r2_rot = 49.0, (0.0, 0.0, 62.0)
    parts.append(transform_manifold(
        build_engraved_astral_ring(r_mid=r_mid2, width_rad=9.6, thickness_y=8.4, bevel_mm=1.35, n_seg=160, engrave_runes=True, n_runes=20, rune_depth=1.05, rune_width=1.25, cardinal_bosses=0, outer_groove=True),
        rx_deg=r2_rot[0], ry_deg=r2_rot[1], rz_deg=r2_rot[2], translate=(0.0, 0.0, z_c),
    ))
    r_in3, r3_rot = 46.0, (70.0, -20.0, 0.0)
    parts.append(transform_manifold(
        build_engraved_astral_ring(r_mid=r_in3, width_rad=9.0, thickness_y=7.8, bevel_mm=1.25, n_seg=144, engrave_runes=True, n_runes=18, rune_depth=1.00, rune_width=1.20, cardinal_bosses=0, outer_groove=True),
        rx_deg=r3_rot[0], ry_deg=r3_rot[1], rz_deg=r3_rot[2], translate=(0.0, 0.0, z_c),
    ))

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

    c_raw = build_faceted_arcane_crystal("astral_octahedron", radius=19.0, height=60.0, n_sides=8, seed=9.0)
    crystal = c_raw.translate([0.0, 0.0, z_c - 30.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=6.8, bottom_cut_z=5.0).translate([0.0, 0.0, z_c - 30.0])
    parts.append(build_trunnion_pin((0.0, 0.0, z_c - r_outer_mid + 3.0), (0.0, 0.0, z_c - 22.0), r_start=2.2, r_end=1.25, add_collar=True))
    parts.append(build_trunnion_pin((0.0, 0.0, z_c + r_outer_mid - 3.0), (0.0, 0.0, z_c + 22.0), r_start=2.2, r_end=1.25, add_collar=True))

    z_top = z_c + r_outer_mid + 4.0
    s_rings = [
        np.array([(-9.2,0.0,z_top-4.0),(0.0,-5.0,z_top-4.0),(9.2,0.0,z_top-4.0),(0.0,5.0,z_top-4.0)]),
        np.array([(-5.2,0.0,z_top+10.0),(0.0,-3.8,z_top+10.0),(5.2,0.0,z_top+10.0),(0.0,3.8,z_top+10.0)]),
        np.array([(-6.8,0.0,z_top+18.0),(0.0,-4.4,z_top+18.0),(6.8,0.0,z_top+18.0),(0.0,4.4,z_top+18.0)]),
        np.array([(-3.2,0.0,z_top+38.0),(0.0,-2.0,z_top+38.0),(3.2,0.0,z_top+38.0),(0.0,2.0,z_top+38.0)]),
    ]
    main_spire = loft_closed_rings(s_rings, cap_start=True, cap_end=True, end_center=np.array([0.0, 0.0, 334.0]))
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
    assert len(major) == 1, f"P3_R9 has {len(major)} major islands!"
    return body, None, crystal, diffuser


BUILDERS_R9 = {
    "P1_StaffHead": build_p1_r9,
    "P2_ElvenLantern": build_p2_r9,
    "P3_AstralScepter": build_p3_r9,
}


def main() -> None:
    round_tag = "R9"
    champs = {"P1_StaffHead": "R7", "P2_ElvenLantern": "R5", "P3_AstralScepter": "R4"}
    hero_az_map = {"P1_StaffHead": -12.0, "P2_ElvenLantern": -2.0, "P3_AstralScepter": -4.0}
    suite_dir = find_drive_root() / "06_Parametric_Suites" / "17_AutoLab_V4_Arcane_Botanical"
    round_dir = suite_dir / "rounds" / round_tag
    round_dir.mkdir(parents=True, exist_ok=True)
    concept_dir = suite_dir / "concepts"

    report: Dict[str, object] = {}
    render_jobs: List[Dict[str, object]] = []

    for aid, fn in BUILDERS_R9.items():
        spec = BUILDERS[aid]
        t0 = time.time()
        print(f"\n=== [{aid} | {round_tag}] Building CAD... ===")
        primary_m, collar_m, crys_m, diff_m = fn()
        combined_body_m = batch_union([primary_m, collar_m]) if collar_m is not None else primary_m
        full_m = batch_union([combined_body_m, crys_m])
        bb = full_m.bounding_box()
        cx, cy, dz = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4]), -bb[2]

        # Translate ALL sub-parts identically in ONE shared world frame (ZERO drift!)
        primary_m = primary_m.translate([-cx, -cy, dz])
        if collar_m is not None:
            collar_m = collar_m.translate([-cx, -cy, dz])
        combined_body_m = combined_body_m.translate([-cx, -cy, dz])
        crys_m = crys_m.translate([-cx, -cy, dz])
        diff_m = diff_m.translate([-cx, -cy, dz])
        full_m = full_m.translate([-cx, -cy, dz])

        prefix = round_dir / f"{aid}_{round_tag}"
        body_stl = prefix.with_name(f"{prefix.name}_Body.stl")
        crys_stl = prefix.with_name(f"{prefix.name}_Crystal.stl")
        diff_stl = prefix.with_name(f"{prefix.name}_Diffuser_1p64mm.stl")
        full_stl = prefix.with_name(f"{prefix.name}_FullCV.stl")
        render_body_stl = body_stl
        collar_stl = None

        export_manifold_stl(combined_body_m, body_stl, keep_largest_island=True, max_tris=340_000, ground_z=True)
        if collar_m is not None:
            roots_stl = prefix.with_name(f"{prefix.name}_RootsOnly.stl")
            collar_stl = prefix.with_name(f"{prefix.name}_CollarBronze.stl")
            _export_in_shared_frame(primary_m, roots_stl, keep_largest=True)
            _export_in_shared_frame(collar_m, collar_stl, keep_largest=True)
            render_body_stl = roots_stl
            print(f"  [SHARED FRAME CHECK] roots Z={[round(x,1) for x in primary_m.bounding_box()[2::3]]}, collar Z={[round(x,1) for x in collar_m.bounding_box()[2::3]]}, crys Z={[round(x,1) for x in crys_m.bounding_box()[2::3]]}")
        _export_in_shared_frame(crys_m, crys_stl, keep_largest=True)
        _export_in_shared_frame(diff_m, diff_stl, keep_largest=True)
        export_manifold_stl(full_m, full_stl, keep_largest_island=True, max_tris=345_000, ground_z=True)

        qa_body = audit_prop_stl(body_stl, height_range_mm=(250.0, 420.0), max_width_mm=280.0, min_depth_mm=16.0)
        qa_crys = audit_prop_stl(crys_stl, height_range_mm=(30.0, 260.0), max_width_mm=120.0, min_depth_mm=12.0)
        qa_diff = audit_prop_stl(diff_stl, height_range_mm=(20.0, 260.0), max_width_mm=120.0, min_depth_mm=10.0)

        concept_img = concept_dir / f"{aid}_Concept.jpg"
        diff_img = prefix.with_name(f"{prefix.name}_CVDiff.png")
        cv = compare_stl_to_concept(stl_path=full_stl, concept_img_path=concept_img, out_diff_img=diff_img)
        dt_s = round(time.time() - t0, 1)
        print(
            f"  CAD {dt_s}s | BodyQA={qa_body['qa_pass']} (tris={qa_body['triangles']}, isl={qa_body['islands']}, "
            f"open={qa_body['open_edges']}, dims={qa_body['dims_mm']}) | Diff1.64QA={qa_diff['qa_pass']} "
            f"| Sil-IoU={cv.get('silhouette_iou'):.1f}% | Outer-IoU={cv.get('outer_envelope_iou'):.1f}% "
            f"| Void={cv.get('void_match_score'):.1f}% | Chamfer={cv.get('chamfer_dist_pct'):.2f}%"
        )
        report[aid] = {
            "round": round_tag, "build_s": dt_s,
            "body_stl": str(body_stl), "crystal_stl": str(crys_stl),
            "diffuser_stl": str(diff_stl), "full_stl": str(full_stl),
            "diff_img": str(diff_img), "concept_img": str(concept_img),
            "qa_body": qa_body, "qa_crystal": qa_crys, "qa_diffuser": qa_diff, "cv": cv,
        }
        render_jobs.append({
            "body_stl": str(render_body_stl),
            "collar_stl": str(collar_stl) if collar_stl else None,
            "crystal_stl": str(crys_stl),
            "out_prefix": str(prefix),
            "hero_material": spec["hero_material"], "crystal_material": spec["crystal_material"],
            "hero_az": hero_az_map[aid],
            "macro_z_lo": spec["macro_z_lo"], "macro_z_hi": spec["macro_z_hi"],
            "macro_az": spec["macro_az"], "macro_el": spec["macro_el"],
            "split_angle_deg": 48.0 if aid == "P1_StaffHead" else spec["split_angle_deg"],
            "render_standalone": True, "render_clay4": True, "concept_img": str(concept_img),
        })

    print("\n=== Launching GPU-locked Blender Cycles/OPTIX R9 batch (44 samples, Shared Frame + Solid Chevrons!) ===")
    t_r0 = time.time()
    render_botanical_batch(render_jobs, samples=44)
    print(f"=== Render batch complete in {time.time() - t_r0:.1f}s ===")
    (round_dir / f"metrics_{round_tag}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    def fit(im, w, h, bg=(14, 17, 23)):
        im = im.convert("RGB")
        sc = min(w / im.width, h / im.height)
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        t = Image.new("RGB", (w, h), bg)
        t.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), ((w - nw) // 2, (h - nh) // 2))
        return t

    sheet = Image.new("RGB", (2200, 1620), (12, 15, 21))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 18)
    except Exception:
        f = ImageFont.load_default()
    for i, aid in enumerate(BUILDERS_R9.keys()):
        y0 = 10 + i * 535
        d.text((14, y0), f"{aid} — R9  (Concept | Audit3P: Hero/Clay/Macro | 4-View Clay | CV Mass Diff)", fill=(246, 222, 150), font=f)
        sheet.paste(fit(Image.open(concept_dir / f"{aid}_Concept.jpg"), 360, 495), (12, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_R9_Audit3P.png"), 980, 495), (382, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_R9_Clay4View.png"), 420, 495), (1372, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_R9_CVDiff.png"), 390, 495), (1802, y0 + 26))
    board_p = round_dir / "R9_InspectionBoard.png"
    sheet.save(board_p, quality=92)
    print("R9 BOARD:", board_p)

    for idx, (aid, ch) in enumerate(champs.items()):
        ab = make_blind_ab(aid, ch, "R9", seed=909 + idx * 53)
        print("BLIND_AB", aid, f"{ch}_vs_R9", ab["sheet"], ab["key"])


if __name__ == "__main__":
    main()
