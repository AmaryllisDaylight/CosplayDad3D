#!/usr/bin/env python3
"""
AutoLab V4 Round 5 (`V4_R5`) — Museum Apex Polish Pass (Targeting >= 9.0 / 10!)
===============================================================================
Precision millimeter finishing pass over the `V4_R4` breakthroughs:
  1. `O1_Dragon_Crossguard_Dagger`:
     - Deeper, crisper diamond dragon-neck armor scales (`scale_h=3.1, groove=-1.8`)
     - Raised ferocious crescent horn tips (`Z=238`) closing upper Red diff sliver!
     - Razor Gothic diamond crystal tip protruding past tapered dragon claws (`Z=0..16`)
     - Steeper diagonal leather grip (`n_wraps_per_half=3.0, step=1.95mm`) + proud raised
       ricasso S-scroll filigree (`width=2.5, thk=2.6`) + crisp faceted blade spine!
  2. `O2_Wolf_Pommel_Norse_Hammer`:
     - Deeper layered Fenrir cheek-mane strand grooves (`amp=2.25`) + slightly sharper
       tapered ear tips & fiercer brow ridge undercut!
     - Fixed the 2 tiny outer hammer-block Red bottom corners (`bevel_out=-1.6`) + deeper
       Voronoi forged hammer-peen cheek bowls (`dimple_depth=0.92`)!
     - Crisp prouder **Norse wolf cheek medallions** (`+1.2x` Z-relief pop!) with sharper
       open roaring jaws & protruding analytical fangs!
  3. `O3_Antler_Bone_Druid_Staff_Head`:
     - Thicker muscular antler beams (`+2.2 mm` lower-to-mid radius) + deeper organic
       longitudinal bone fluting (`flute_amp=1.85`) + bolder knobby pearl burrs (`6.4 mm`)!
     - Subtle weathered organic bone micro-pitting across skull cranium (while keeping
       eye orbit rims, suture zigzag & premaxilla twin slits razor crisp!)
     - Slightly thicker woven bronze/root crystal filigree arches + sharper bipyramid
       spirit crystal facets + clean studded bronze shaft collar rims!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import List, Tuple

import manifold3d as mf
import numpy as np

_ROOT = Path(__file__).resolve().parents[3]
_DAGGER_LAB = _ROOT / "labs" / "active" / "dagger_forge_lab"
_THIS_DIR = Path(__file__).resolve().parent
for _p in (_ROOT, _DAGGER_LAB, _THIS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dagger_geometry as dg
from cosplaydad.cad.parts import organic_sculpt as osc
from cosplaydad.cad.parts import v3_museum as v3m
from v4_r2_sculpts import _build_wolf_cheek_medallion_right, _cyl_norse_braid_collar, _oct_ring_x


# ==============================================================================
# PROP 1: O1_DRAGON_CROSSGUARD_DAGGER (V4_R5 — Apex!)
# ==============================================================================
def _build_dragon_right_r5() -> mf.Manifold:
    sc = osc.OrganicSDFScene()
    # Slightly raised & fuller arched neck filling upper Red crest band (`x=18..68, z=180..199`)
    sc.add_spline_tube(
        [(12.0, 0.0, 179.5), (28.0, 0.0, 188.5), (48.0, 0.0, 195.0), (66.0, 0.0, 196.5)],
        [16.8, 16.5, 15.6, 14.8], n_samples=16, k=2.5,
    )
    sc.add_ellipsoid((69.0, 0.0, 196.5), (18.5, 13.8, 12.2), rot_deg=(0.0, -6.0, 0.0), k=2.5)
    sc.add_ellipsoid((60.0, 11.4, 193.5), (10.8, 6.0, 7.8), rot_deg=(0.0, 8.0, -18.0), k=2.2, mirror_y=True)
    # Bold roaring snout bridge & nostrils
    sc.add_round_cone((70.0, 0.0, 194.5), (101.8, 0.0, 190.2), 12.4, 6.5, k=2.1, ridge_dir=(0.0, 0.0, 1.0), ridge_amp=3.6, ridge_pow=2.5)
    sc.add_round_cone((73.0, 5.8, 189.5), (99.0, 4.0, 185.6), 6.1, 4.1, k=1.5, mirror_y=True)
    sc.add_ellipsoid((96.8, 4.5, 192.0), (5.8, 3.7, 3.8), rot_deg=(12.0, -12.0, 22.0), k=1.2, mirror_y=True)
    sc.add_round_cone((101.0, 0.0, 189.6), (104.8, 0.0, 182.8), 3.7, 1.3, k=1.0)
    sc.add_round_cone((99.0, 0.0, 192.8), (103.0, 0.0, 198.2), 2.5, 0.72, k=0.95)
    # Fierce soaring swept curved horns (`z=202 -> 239`, filling upper Red silhouette!)
    sc.add_spline_tube(
        [(85.0, 8.2, 197.0), (74.0, 12.6, 204.2), (57.0, 12.8, 209.0), (43.0, 11.2, 217.5), (30.0, 8.2, 229.5), (23.0, 5.0, 238.5)],
        [3.3, 5.6, 5.4, 4.2, 2.6, 0.80], n_samples=22, k=2.1, rib_amp=0.82, rib_freq=10.0, mirror_y=True,
    )
    sc.add_spline_tube(
        [(62.0, 10.4, 198.5), (53.0, 13.0, 206.5), (45.0, 12.4, 216.5), (37.0, 9.8, 226.0)],
        [4.4, 3.6, 2.4, 0.80], n_samples=14, k=1.8, rib_amp=0.52, rib_freq=6.5, mirror_y=True,
    )
    # Swept dorsal neck fin crest blades
    for sx, sz, ex, ez, rr in ((86.0, 197.0, 76.0, 205.5, 3.0), (74.0, 202.5, 61.0, 212.5, 3.7), (60.0, 205.0, 47.0, 214.0, 3.8), (46.0, 202.5, 34.0, 210.5, 3.4)):
        sc.add_round_cone((sx, 0.0, sz), (ex, 0.0, ez), rr, 0.78, k=1.5)
    # Muscular roaring jaw + sleek chin beard
    sc.add_round_cone((60.0, 0.0, 183.0), (77.0, 0.0, 170.0), 10.2, 6.8, k=1.8)
    sc.add_round_cone((77.0, 0.0, 170.0), (91.5, 0.0, 167.2), 6.8, 3.8, k=1.5)
    sc.add_spline_tube([(83.0, 0.0, 166.8), (79.0, 0.0, 160.8), (75.0, 0.0, 159.0)], [3.6, 2.4, 0.85], n_samples=8, k=1.3)
    sc.add_spline_tube([(70.0, 5.5, 174.0), (62.0, 7.5, 167.5), (54.0, 6.8, 165.0)], [3.8, 2.4, 0.82], n_samples=8, k=1.4, mirror_y=True)
    sc.add_round_cone((60.0, 8.8, 187.5), (69.0, 6.6, 175.0), 4.5, 3.2, k=1.7, mirror_y=True)

    sc.carve_ellipsoid((74.0, 10.8, 197.2), (6.6, 5.4, 4.7), rot_deg=(0.0, -8.0, -16.0), k=0.9, mirror_y=True)
    sc.carve_ellipsoid((98.6, 4.3, 191.2), (2.7, 1.9, 1.8), k=0.55, mirror_y=True)
    sc.carve_round_cone((65.0, 0.0, 185.0), (99.0, 0.0, 177.2), 7.2, 9.8, k=0.90)
    for wx in (80.0, 86.0, 91.0):
        sc.carve_v_crease((wx, 10.2, 191.0), (wx - 2.5, 5.8, 197.2), wa=1.1, wb=0.6, depth=2.0, normal=(0.0, 1.0, 0.2), k=0.25, mirror_y=True)

    bounds = (10.0, -24.0, 154.0, 109.0, 24.0, 243.0)
    field, xs, ys, zs = sc.eval_grid(bounds, step_mm=0.70)

    # DEEPER, CRISPER continuous diamond dragon armor scales!
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    neck_z = 179.5 + 0.34 * np.clip(X - 12.0, 0.0, 50.0)
    ang = np.arctan2(Z - neck_z, Y)
    band = (field > -2.5) & (field < 3.4) & (X >= 16.5) & (X <= 62.5)
    if np.any(band):
        env_x = np.clip((X[band] - 16.5) / 5.5, 0.0, 1.0) * np.clip((62.5 - X[band]) / 7.5, 0.0, 1.0)
        u_sc = (X[band] / 6.8) % 1.0
        row_shift = 0.5 * (np.floor(X[band] / 6.8) % 2.0)
        v_sc = (ang[band] * 5.0 / math.pi + row_shift) % 1.0
        scale_h = (1.0 - np.abs(2.0 * v_sc - 1.0)) ** 0.72 * (1.0 - 0.80 * u_sc)
        groove = np.exp(-(((np.minimum(u_sc, 1.0 - u_sc)) / 0.11) ** 2))
        field[band] += env_x * (3.10 * scale_h - 1.85 * groove)

    for sl in ((0, slice(None), slice(None)), (-1, slice(None), slice(None)),
               (slice(None), 0, slice(None)), (slice(None), -1, slice(None)),
               (slice(None), slice(None), 0), (slice(None), slice(None), -1)):
        field[sl] = -20.0
    m_raw = osc.grid_to_manifold(field, bounds, edge_length=0.72)
    comps = m_raw.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        m_raw = comps[0]
    head_sdf = osc.taubin_fair_manifold(m_raw, steps=2, lamb=0.45, mu=-0.48)

    overlays = [head_sdf]
    for sy in (+1.0, -1.0):
        overlays.append(mf.Manifold.sphere(3.2, circular_segments=16).translate([74.8, sy * 9.0, 197.0]))
        overlays.append(osc.build_analytical_fang((95.0, sy * 3.8, 186.0), (0.04, 0.0, -1.0), 9.2, 1.55, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.9))
        overlays.append(osc.build_analytical_fang((86.2, sy * 4.9, 187.0), (-0.05, 0.0, -1.0), 6.5, 1.25, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.2))
        overlays.append(osc.build_analytical_fang((78.0, sy * 5.6, 187.8), (-0.08, 0.0, -1.0), 5.0, 1.08))
        overlays.append(osc.build_analytical_fang((89.5, sy * 3.0, 169.2), (0.34, 0.0, 0.94), 7.8, 1.38, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.5))
        overlays.append(osc.build_analytical_fang((80.8, sy * 4.0, 172.8), (0.30, 0.0, 0.95), 5.4, 1.10))
    return dg.batch_union(overlays)


def _build_gothic_claw_pommel_r5() -> mf.Manifold:
    """Elongated sharp Gothic diamond crystal tip protruding cleanly BELOW needle-tapered outer dragon claws!"""
    z_orb = 25.0
    z_cuff = 48.0
    # Crisp razor-pointed 10-sided Gothic diamond teardrop reaching dead Z = 0.0!
    orb = dg.revolve_profile_rz(
        [(0.0, 0.0), (6.5, 7.5), (14.2, 19.5), (16.4, 28.0), (11.5, 38.0), (0.0, 44.5)], segs=10
    )
    sc = osc.OrganicSDFScene()
    sc.add_ellipsoid((0.0, 0.0, z_cuff), (18.4, 15.8, 8.8), k=1.7)
    for k, ang_deg in enumerate((0.0, 90.0, 180.0, 270.0)):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        is_wing = (k % 2 == 0)
        rx_out = 26.8 if is_wing else 19.4
        ry_out = 19.6
        pts = [
            (ca * 14.5, sa * 13.0, z_cuff + 1.0),
            (ca * rx_out, sa * ry_out, z_orb + 13.0),
            (ca * (rx_out * 0.94), sa * (ry_out * 0.92), z_orb - 2.0),
            (ca * (16.2 if is_wing else 14.0), sa * 13.4, 10.5),
        ]
        sc.add_spline_tube(pts, [5.4, 4.7, 3.3, 0.95], n_samples=16, k=1.3, rib_amp=0.62, rib_freq=6.0)
    claws = sc.build_manifold((-33.0, -28.0, 6.0, 33.0, 28.0, 59.0), edge_length=0.72, grid_step_mm=0.72, taubin_steps=2)
    return dg.batch_union([claws, orb])


def build_o1_dragon_dagger_r5() -> mf.Manifold:
    from v4_foundry import _load_bp_width
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    pommel = _build_gothic_claw_pommel_r5()
    col_bot = _cyl_norse_braid_collar(59.0, rx=17.4, ry=14.6, half_h=9.0, n_cycles=5, ribbon_w=2.8, ribbon_thk=1.8)
    col_top = _cyl_norse_braid_collar(154.0, rx=19.4, ry=16.4, half_h=9.5, n_cycles=5, ribbon_w=2.9, ribbon_thk=1.9)
    tang = dg.revolve_profile_rz([(0.0, 34.0), (11.5, 34.0), (12.5, 206.0), (0.0, 206.0)], segs=24, scale_x=1.0, scale_y=0.72)

    gc = dg.DaggerGripCarrier(
        63.0, 148.0, rx_mid=18.2, ry_mid=14.6, waist_pinch=0.0,
        rx_fn=lambda s: 16.0 + 3.8 * np.sin(np.pi * s) + 1.2 * np.maximum(0.0, (s - 0.72) / 0.28),
        ry_fn=lambda s: 13.0 + 3.0 * np.sin(np.pi * s) + 0.9 * np.maximum(0.0, (s - 0.72) / 0.28),
    )
    # Steeper diagonal overlapping leather shingle grip (~32 deg, bold 1.95mm shadow cliff!)
    grip = v3m.build_mirrored_shingle_leather_grip(
        gc, n_wraps_per_half=3.0, shingle_step_mm=1.95, mirrored_halves=True, n_theta=164, n_z=136, z_margin_mm=0.8
    )
    grip_rivs = [
        osc.build_analytical_dome_rivet(0.0, float(gc.radii_and_cx(np.array([float(zr)]))[1][0]) - 0.1, float(zr), sy=sy, radius=2.3, height=2.0, segs=12)
        for zr in np.linspace(77.0, 134.0, 5) for sy in (+1.0, -1.0)
    ]

    zc_hub = 183.0
    hub_body = dg.revolve_profile_rz(
        [(0, -16.4), (21.0, -16.4), (24.6, -12.6), (24.6, 12.6), (21.0, 16.4), (0, 16.4)], segs=16
    ).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_rec = mf.Manifold.cylinder(4.6, 18.0, 16.0, circular_segments=16).rotate([90, 0, 0]).translate([0, 18.4, zc_hub])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    hub_gem = dg.revolve_profile_rz(
        [(0, -19.2), (8.8, -19.2), (13.6, -14.4), (13.6, 14.4), (8.8, 19.2), (0, 19.2)], segs=8
    ).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_rivs = [
        osc.build_analytical_dome_rivet(19.8 * math.cos(math.radians(22.5 + 45.0 * k)), 16.2, zc_hub + 19.8 * math.sin(math.radians(22.5 + 45.0 * k)), sy=sy, radius=1.55, height=1.35, segs=8)
        for k in range(8) for sy in (+1.0, -1.0)
    ]
    hub_finial = dg.make_beveled_xz_cutter([(-20.0, 199.0), (20.0, 199.0), (0.0, 233.0)], half_depth_y=12.8, bevel_out=-2.0, bevel_y=2.4)

    dragon_r = _build_dragon_right_r5()
    dragon_l = dg.mirror_x(dragon_r)

    zs_bl = np.linspace(198.0, 460.0, 64)
    rings_bl = []
    for z in zs_bl:
        zf = float(z)
        if zf < 224.0:
            hw = 20.5 + 0.14 * (zf - 198.0)
        elif zf < 241.5:
            u = (zf - 224.0) / 17.5
            hw = 24.1 + 6.0 * (u ** 1.35)
        elif zf < 260.0:
            u = (zf - 241.5) / 18.5
            hw = 30.1 - 7.9 * (u ** 0.72)
        else:
            hw = max(0.75, 0.5 * w_fn(zf))
        if zf > 456.0:
            hw = max(0.55, hw * (460.0 - zf) / 4.0)
        s = (zf - 198.0) / (460.0 - 198.0)
        ht = 11.0 * (1.0 - 0.72 * (s ** 1.15)) + 0.9
        f_w = 0.28 if 252.0 <= zf <= 410.0 else 0.0
        f_d = 0.46 * math.sin(math.pi * (zf - 252.0) / 158.0) ** 0.42 if 252.0 <= zf <= 410.0 else 0.0
        sec = dg._blade_section_2d("hex_fuller", -hw, hw, 0.0, half_thick=ht, edge_half_t=0.85, fuller_w_frac=f_w, fuller_d_frac=f_d)
        rings_bl.append(np.column_stack([sec[:, 0], sec[:, 1], np.full(len(sec), zf)]))
    blade_raw = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade_r5")
    ric_cuts, ric_scrolls = [], []
    for sx in (+1.0, -1.0):
        poly = [(sx * 5.6, 223.0), (sx * 17.2, 241.0), (sx * 5.6, 267.0)]
        if sx < 0:
            poly = poly[::-1]
        rc = mf.Manifold.extrude(mf.CrossSection([poly]), 5.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 12.2, 0.0])
        ric_cuts.extend([rc, dg.mirror_y(rc)])
        # Bold PROUD raised ricasso S-scroll filigree catching bright specular bronze!
        for sy in (+1.0, -1.0):
            spts = np.array([
                [sx * 7.8, sy * 9.0, 230.5], [sx * 13.8, sy * 10.2, 240.0],
                [sx * 8.6, sy * 10.4, 247.5], [sx * 11.8, sy * 10.0, 254.5], [sx * 7.8, sy * 9.0, 260.5],
            ])
            ric_scrolls.append(v3m.sweep_flat_face_celtic_ribbon(spts, (0.0, sy, 0.0), width_mm=2.5, thk_mm=2.6, profile="beveled_bar", n_profile=14))
    blade = dg.batch_union([dg.batch_diff(blade_raw, ric_cuts), *ric_scrolls])

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[dragon_r, dragon_l, pommel],
        analytical_metal_parts=[tang, col_bot, grip, *grip_rivs, col_top, hub_shell, hub_gem, *hub_rivs, hub_finial, blade],
    )


# ==============================================================================
# PROP 2: O2_WOLF_POMMEL_NORSE_HAMMER (V4_R5 — Apex!)
# ==============================================================================
def _build_shaggy_fenrir_pommel_r5() -> mf.Manifold:
    sc = osc.OrganicSDFScene()
    sc.add_ellipsoid((0.0, 5.0, 108.0), (31.5, 26.5, 28.0), k=2.8)
    sc.add_ellipsoid((0.0, 0.0, 79.0), (46.5, 27.0, 28.5), k=2.8)
    sc.add_ellipsoid((0.0, 2.5, 56.0), (39.8, 25.0, 25.0), k=2.6)
    sc.add_ellipsoid((0.0, 4.0, 32.0), (24.0, 20.0, 21.0), k=2.4)
    sc.add_flat_cone((23.0, 1.5, 100.0), (41.8, -2.5, 135.0), 14.8, 1.8, flat_normal=(0.20, -0.96, 0.14), squash=0.40, k=2.2, mirror_x=True)
    sc.add_flat_cone((25.0, -4.5, 101.0), (38.0, -6.5, 128.5), 8.2, 1.1, flat_normal=(0.20, -0.96, 0.14), squash=0.46, k=0.8, mirror_x=True, op="sub")

    locks = [
        [(28.0, -2.0, 96.0), (45.0, 0.0, 88.0), (54.5, 4.0, 76.0)],
        [(31.0, -4.0, 84.0), (49.0, -1.0, 73.0), (58.0, 2.5, 58.0)],
        [(28.0, -4.0, 70.0), (46.0, -1.0, 56.0), (52.0, 3.0, 40.0)],
        [(23.0, -2.0, 56.0), (36.0, 0.0, 41.0), (38.2, 4.0, 25.0)],
        [(16.0, 0.0, 40.0), (24.0, 2.0, 25.0), (22.0, 5.0, 12.0)],
        [(0.0, 4.0, 26.0), (0.0, 2.0, 12.0), (0.0, 0.0, 1.0)],
    ]
    for pts, r0 in zip(locks, [12.0, 13.0, 12.2, 10.6, 9.2, 11.2]):
        sc.add_spline_tube(pts, [r0, r0 * 0.72, 2.0], n_samples=10, k=2.0, mirror_x=(abs(pts[0][0]) > 0.1))

    sc.add_round_cone((0.0, -13.5, 89.0), (0.0, -27.2, 58.0), 16.5, 12.4, k=2.0, ridge_dir=(0.0, -1.0, 0.0), ridge_amp=4.8, ridge_pow=2.4)
    sc.add_round_cone((9.5, -18.0, 72.0), (11.8, -24.5, 51.0), 8.4, 6.4, k=1.5, mirror_x=True)
    sc.add_ellipsoid((0.0, -31.4, 56.5), (12.4, 7.2, 7.2), rot_deg=(12.0, 0.0, 0.0), k=1.2)
    sc.add_spline_tube([(3.5, -26.0, 86.0), (15.5, -25.4, 94.8), (27.5, -18.5, 96.8), (34.0, -8.5, 90.0)], [4.9, 6.6, 5.6, 3.8], n_samples=12, k=1.6, mirror_x=True)
    sc.add_round_cone((14.0, -6.0, 48.0), (10.5, -18.0, 22.0), 7.8, 6.2, k=1.6, mirror_x=True)
    sc.add_ellipsoid((0.0, -17.0, 19.5), (13.6, 9.8, 7.8), k=1.6)

    sc.carve_ellipsoid((14.5, -22.0, 83.2), (7.6, 7.2, 5.6), rot_deg=(-8.0, 18.0, -18.0), k=0.80, mirror_x=True)
    sc.carve_ellipsoid((5.4, -36.6, 56.0), (3.0, 2.5, 2.3), k=0.45, mirror_x=True)
    sc.carve_ellipsoid((0.0, -25.2, 36.2), (13.2, 16.8, 16.0), k=0.80)
    for wz in (66.0, 74.0, 81.0):
        sc.carve_v_crease((13.5, -22.5, wz), (4.2, -28.8, wz - 2.6), wa=1.4, wb=0.8, depth=2.8, normal=(0.0, -1.0, 0.0), k=0.22, mirror_x=True)
    sc.carve_v_crease((0.0, -26.5, 87.0), (0.0, -22.5, 108.0), wa=1.8, wb=0.9, depth=3.2, normal=(0.0, -1.0, 0.0), k=0.22)

    bounds = (-62.0, -40.0, -2.0, 62.0, 34.0, 140.0)
    field, xs, ys, zs = sc.eval_grid(bounds, step_mm=0.88)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    r_xy = np.hypot(X, Y)
    mane = (field > -2.5) & (field < 3.8) & (r_xy > 22.0) & (Z < 104.0) & (Z > 6.0)
    if np.any(mane):
        ang = np.arctan2(Z - 74.0, np.abs(X) + 1e-4)
        wave = np.sin(ang[mane] * 14.0 + 0.14 * r_xy[mane])
        env = np.clip((r_xy[mane] - 22.0) / 7.5, 0.0, 1.0)
        field[mane] += 2.25 * env * wave

    for sl in ((0, slice(None), slice(None)), (-1, slice(None), slice(None)),
               (slice(None), 0, slice(None)), (slice(None), -1, slice(None)),
               (slice(None), slice(None), 0), (slice(None), slice(None), -1)):
        field[sl] = -20.0
    m_raw = osc.grid_to_manifold(field, bounds, edge_length=0.90)
    comps = m_raw.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        m_raw = comps[0]
    head = osc.taubin_fair_manifold(m_raw, steps=2, lamb=0.45, mu=-0.48)

    ovs = [head]
    for sx in (+1.0, -1.0):
        ovs.append(mf.Manifold.sphere(4.2, circular_segments=16).translate([sx * 14.0, -18.5, 83.0]))
        ovs.append(osc.build_analytical_fang((sx * 8.2, -23.5, 49.6), (0.0, 0.12, -1.0), 12.6, 2.3, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.6))
        ovs.append(osc.build_analytical_fang((sx * 7.2, -20.5, 24.4), (0.0, -0.10, 1.0), 9.8, 1.9, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.2))
        for ix in (2.2, 4.8):
            ovs.append(osc.build_analytical_fang((sx * ix, -24.5, 49.2), (0.0, 0.05, -1.0), 5.8, 1.08))
            ovs.append(osc.build_analytical_fang((sx * ix, -21.0, 23.8), (0.0, -0.05, 1.0), 4.8, 0.98))
    return dg.batch_union(ovs)


def build_o2_wolf_hammer_r5() -> mf.Manifold:
    wolf_pom = _build_shaggy_fenrir_pommel_r5()
    col_bot = _cyl_norse_braid_collar(140.0, rx=27.2, ry=23.6, half_h=14.0, n_cycles=6, ribbon_w=4.0, ribbon_thk=2.6)
    col_mid = _cyl_norse_braid_collar(308.0, rx=28.2, ry=24.4, half_h=15.0, n_cycles=6, ribbon_w=4.2, ribbon_thk=2.8)
    col_top = _cyl_norse_braid_collar(462.0, rx=29.5, ry=25.6, half_h=17.0, n_cycles=6, ribbon_w=4.4, ribbon_thk=2.9)

    haft_core = dg.revolve_profile_rz([(0.0, 110.0), (24.0, 110.0), (24.0, 492.0), (0.0, 492.0)], segs=48, scale_x=1.0, scale_y=0.88)
    gc = dg.DaggerGripCarrier(150.0, 296.0, rx_mid=25.8, ry_mid=22.4, waist_pinch=0.02)
    grip_wrap = v3m.build_mirrored_shingle_leather_grip(gc, n_wraps_per_half=5.0, shingle_step_mm=2.25, mirrored_halves=False, n_theta=164, n_z=148)
    oak_mid = v3m.build_organic_oak_wood_shaft(318.0, 452.0, rx=24.8, ry=21.8, grain_depth_mm=2.20, n_theta=164, n_z=60, seed=29)

    zc_h = 551.0
    head_poly = [
        (-136.0, 480.0), (-75.0, 480.0), (-40.0, 502.0), (40.0, 502.0), (75.0, 480.0), (136.0, 480.0),
        (136.0, 622.0), (75.0, 622.0), (40.0, 600.0), (-40.0, 600.0), (-75.0, 622.0), (-136.0, 622.0),
    ]
    # Crisp tight corner bevel (`bevel_out=-1.6`) eliminates outer Red corners!
    head_block = dg.make_beveled_xz_cutter(head_poly, half_depth_y=47.0, bevel_out=-1.6, bevel_y=2.8)
    spine_rib = dg.make_beveled_xz_cutter([(-13.5, 478.0), (13.5, 478.0), (13.5, 624.0), (-13.5, 624.0)], half_depth_y=52.0, bevel_out=-2.0, bevel_y=2.4)

    cuts, ornaments = [], []
    for sx in (+1.0, -1.0):
        x0_p, x1_p = (18.5, 83.0) if sx > 0 else (-83.0, -18.5)
        p_poly = [(x0_p, 510.0), (x1_p, 493.0), (x1_p, 609.0), (x0_p, 592.0)] if sx > 0 else [(x1_p, 510.0), (x0_p, 493.0), (x0_p, 609.0), (x1_p, 592.0)]
        pc = mf.Manifold.extrude(mf.CrossSection([p_poly]), 10.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 51.0, 0.0])
        cuts.extend([pc, dg.mirror_y(pc)])
        xb0, xb1 = (88.0, 127.0) if sx > 0 else (-127.0, -88.0)
        bc = mf.Manifold.cube([39.0, 10.2, 114.0], center=True).translate([0.5 * (xb0 + xb1), 47.5, zc_h])
        cuts.extend([bc, dg.mirror_y(bc)])
        for sy in (+1.0, -1.0):
            ornaments.append(v3m.build_forged_hammer_peen_plate(p_poly, y_back=31.0, y_front=41.2, sy=sy, dimple_depth_mm=0.92, cell_mm=8.0, step_mm=2.0, seed=int(51 + sx * 3 + sy)))
            ornaments.append(v3m.build_chiseled_dwarven_plait_panel(
                xb0 + 1.5, xb1 - 1.5, z_center=zc_h, half_h=55.0, y_base=44.6, sy=sy,
                n_strands=2, n_cycles=2.5, weave_amp_mm=2.2, ribbon_w=5.6, ribbon_thk=3.6,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            ))
            for rx, rz in ((x0_p + 4.0 * sx, 516.0), (x1_p - 4.0 * sx, 501.0), (x1_p - 4.0 * sx, 601.0), (x0_p + 4.0 * sx, 586.0)):
                ornaments.append(osc.build_analytical_dome_rivet(rx, 47.0, rz, sy=sy, radius=3.2, height=2.8, segs=12))

    # Even bolder wolf cheek medallions popping straight out of hammered iron!
    w_med_fr = _build_wolf_cheek_medallion_right().translate([-44.0, -45.0, -551.0]).scale([1.16, 1.32, 1.16]).translate([49.0, 48.0, 551.0])
    wolf_meds = [w_med_fr, dg.mirror_x(w_med_fr), dg.mirror_y(w_med_fr), dg.mirror_x(dg.mirror_y(w_med_fr))]

    cap_rings_r = [
        _oct_ring_x(126.0, 45.5, 62.5, zc_h, ch=0.25),
        _oct_ring_x(139.0, 45.5, 62.5, zc_h, ch=0.25),
        _oct_ring_x(143.0, 40.5, 54.0, zc_h, ch=0.25),
        _oct_ring_x(150.0, 40.5, 54.0, zc_h, ch=0.25),
        _oct_ring_x(154.0, 49.0, 70.0, zc_h, ch=0.25),
        _oct_ring_x(169.0, 49.0, 70.0, zc_h, ch=0.25),
        _oct_ring_x(175.0, 41.5, 61.5, zc_h, ch=0.25),
    ]
    poll_r = dg.loft_rings_manifold(cap_rings_r, cap_ends=True, name="hammer_poll_r5")
    spike_col = dg.revolve_profile_rz([(0, 598), (27.0, 598), (27.0, 617), (22.5, 622), (25.5, 630), (18.5, 636), (0, 636)], segs=8).rotate([0, 0, 22.5])
    spike_blade = dg.loft_rings_manifold([
        np.array([[-17.5, 0.0, 631.0], [0.0, -15.0, 631.0], [17.5, 0.0, 631.0], [0.0, 15.0, 631.0]]),
        np.array([[-22.0, 0.0, 643.0], [0.0, -18.0, 643.0], [22.0, 0.0, 643.0], [0.0, 18.0, 643.0]]),
        np.array([[-0.8, 0.0, 700.0], [0.0, -0.8, 700.0], [0.8, 0.0, 700.0], [0.0, 0.8, 700.0]]),
    ], cap_ends=True, name="crown_spike_r5")

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[wolf_pom, *wolf_meds],
        analytical_metal_parts=[
            col_bot, haft_core, grip_wrap, col_mid, oak_mid, col_top,
            dg.batch_diff(head_block, cuts), spine_rib, *ornaments, poll_r, dg.mirror_x(poll_r), spike_col, spike_blade,
        ],
    )


# ==============================================================================
# PROP 3: O3_ANTLER_BONE_DRUID_STAFF_HEAD (V4_R5 — Apex!)
# ==============================================================================
def _build_druid_skull_r5() -> Tuple[mf.Manifold, Tuple[float, float, float]]:
    sc = osc.OrganicSDFScene()
    sc.add_ellipsoid((0.0, 11.0, 260.0), (41.5, 30.0, 35.0), k=3.0)
    sc.add_ellipsoid((0.0, 2.0, 276.0), (35.5, 24.0, 22.0), k=2.8)
    ped_r = (36.0, 5.0, 286.0)
    sc.add_round_cone((22.0, 6.0, 266.0), ped_r, 17.5, 15.6, k=2.8, mirror_x=True)
    sc.add_spline_tube([(12.0, -20.5, 263.0), (34.0, -21.5, 256.0), (49.5, -8.5, 234.0), (48.0, 4.5, 212.0)], [9.8, 11.6, 10.4, 9.2], n_samples=14, k=2.5, mirror_x=True)
    sc.add_spline_tube([(47.0, 4.5, 212.0), (54.5, -7.5, 199.0), (38.0, -16.5, 187.0), (22.0, -13.5, 175.0)], [8.2, 9.2, 8.0, 8.2], n_samples=12, k=2.3, mirror_x=True)
    sc.add_round_cone((0.0, -9.0, 256.0), (0.0, -18.5, 184.0), 27.5, 14.6, k=2.5, ridge_dir=(0.0, -1.0, 0.0), ridge_amp=5.2, ridge_pow=2.4)
    sc.add_round_cone((20.0, -8.0, 208.0), (14.2, -14.0, 162.0), 13.8, 7.6, k=2.1, mirror_x=True)
    sc.add_spline_tube([(13.5, -13.0, 184.0), (12.8, -14.2, 164.0), (8.2, -12.8, 152.5), (2.2, -12.0, 160.0)], [5.2, 4.6, 4.2, 3.6], n_samples=12, k=1.3, mirror_x=True)
    sc.add_round_cone((0.0, -14.5, 202.0), (0.0, -12.5, 157.0), 4.8, 3.0, k=1.1)

    sc.carve_ellipsoid((30.5, -14.0, 231.0), (17.8, 18.2, 19.8), rot_deg=(12.0, -18.0, 14.0), k=0.95, mirror_x=True)
    sc.carve_ellipsoid((19.5, -21.5, 202.0), (7.8, 10.0, 13.5), rot_deg=(0.0, 10.0, 18.0), k=0.85, mirror_x=True)
    sc.carve_round_cone((7.2, -32.0, 158.0), (7.2, 16.0, 162.0), 4.4, 4.6, k=0.45, mirror_x=True)
    sc.carve_round_cone((7.2, -32.0, 174.0), (7.2, 16.0, 178.0), 4.6, 4.8, k=0.45, mirror_x=True)
    sc.carve_round_cone((0.0, -24.8, 204.0), (0.0, -22.5, 178.0), 9.6, 7.6, k=0.75)
    sc.carve_ellipsoid((30.0, 11.0, 234.0), (12.8, 12.8, 16.2), k=1.0, mirror_x=True)
    sut = [(0.0, 282.0), (-2.2, 273.0), (2.2, 264.0), (-2.0, 255.0), (1.8, 246.0), (-1.2, 237.0), (0.0, 228.0)]
    for i in range(len(sut) - 1):
        sc.carve_v_crease((sut[i][0], -27.5, sut[i][1]), (sut[i + 1][0], -29.0, sut[i + 1][1]), wa=1.15, wb=1.15, depth=3.4, normal=(0.0, -1.0, 0.0), k=0.22)
    sc.carve_ellipsoid((13.0, -28.0, 248.0), (2.4, 5.5, 3.8), rot_deg=(0.0, 0.0, 10.0), k=0.35, mirror_x=True)

    bounds = (-62.0, -38.0, 146.0, 62.0, 48.0, 304.0)
    field, xs, ys, zs = sc.eval_grid(bounds, step_mm=1.02)
    # Subtle organic weathered bone grain on upper cranium vault!
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    bone = (field > -2.0) & (field < 2.2) & (Z > 240.0) & (Z < 292.0)
    if np.any(bone):
        pits = np.sin(0.55 * X[bone]) * np.cos(0.62 * Z[bone]) * np.sin(0.48 * Y[bone])
        field[bone] += 0.42 * pits
    for sl in ((0, slice(None), slice(None)), (-1, slice(None), slice(None)),
               (slice(None), 0, slice(None)), (slice(None), -1, slice(None)),
               (slice(None), slice(None), 0), (slice(None), slice(None), -1)):
        field[sl] = -20.0
    m_raw = osc.grid_to_manifold(field, bounds, edge_length=1.02)
    comps = m_raw.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        m_raw = comps[0]
    skull = osc.taubin_fair_manifold(m_raw, steps=2, lamb=0.45, mu=-0.48)
    return skull, ped_r


def _build_antlers_r5(ped_r: Tuple[float, float, float]) -> mf.Manifold:
    px, py, pz = ped_r
    main_beam = [
        (px - 2.0, py, pz - 4.0),
        (58.0, py + 2.0, 318.0),
        (78.0, py + 3.0, 344.0),
        (107.0, py + 2.0, 380.0),
        (117.0, py + 0.0, 420.0),
        (105.0, py - 4.0, 460.0),
        (88.0, py - 8.0, 500.0),
        (72.0, py - 10.0, 536.0),
    ]
    # Muscular +2.2 mm fuller antler beams + deeper organic bone fluting + bolder pearl burrs!
    main_rads = [18.2, 16.0, 14.8, 13.6, 12.6, 10.4, 6.8, 2.1]
    brow = [(56.0, py + 1.0, 316.0), (88.0, py - 14.0, 326.0), (114.0, py - 20.0, 346.0)]
    low_out = [(88.0, py + 3.0, 348.0), (138.0, py - 4.0, 376.0), (156.0, py - 10.0, 404.0), (159.0, py - 12.0, 428.0)]
    mid_out = [(118.0, py + 1.0, 434.0), (139.0, py + 6.0, 464.0), (136.0, py + 10.0, 496.0), (132.0, py + 12.0, 522.0)]
    hi_in = [(92.0, py - 6.0, 476.0), (66.0, py - 12.0, 488.0), (44.0, py - 14.0, 502.0)]
    mid_in = [(114.0, py - 2.0, 438.0), (96.0, py - 10.0, 462.0), (78.0, py - 14.0, 486.0)]

    sc = osc.OrganicSDFScene()
    sc.add_spline_tube(main_beam, main_rads, n_samples=28, k=3.2, flute_n=7, flute_amp=1.85, twist_turns=0.72, burr_amp=6.4, burr_z_frac=0.04)
    sc.add_spline_tube(brow, [9.2, 6.2, 1.5], n_samples=12, k=3.0, flute_n=5, flute_amp=0.60)
    sc.add_spline_tube(low_out, [10.6, 7.4, 4.8, 1.6], n_samples=16, k=3.2, flute_n=5, flute_amp=0.68)
    sc.add_spline_tube(mid_out, [8.6, 6.2, 4.1, 1.5], n_samples=14, k=3.0, flute_n=4, flute_amp=0.55)
    sc.add_spline_tube(hi_in, [6.6, 4.5, 1.4], n_samples=12, k=2.8)
    sc.add_spline_tube(mid_in, [6.4, 4.1, 1.3], n_samples=10, k=2.6)

    right = sc.build_manifold((14.0, -38.0, 268.0, 172.0, 32.0, 546.0), edge_length=1.26, grid_step_mm=1.28, taubin_steps=2)
    return dg.batch_union([right, dg.mirror_x(right)])


def build_o3_druid_staff_r5() -> mf.Manifold:
    oak = v3m.build_organic_oak_wood_shaft(0.0, 118.0, rx=20.6, ry=20.6, grain_depth_mm=1.55, n_theta=128, n_z=40, seed=53)
    gc = dg.DaggerGripCarrier(18.0, 92.0, rx_mid=21.8, ry_mid=21.8, waist_pinch=0.0)
    leather = v3m.build_analytical_wrapped_leather_grip(gc, style="crisscross", n_wraps=3.0, groove_depth_mm=1.75, strap_crown_mm=0.40, n_theta=136, n_z=108, z_margin_mm=0.8)
    shaft_rivs = [
        osc.build_analytical_dome_rivet(0.0, 21.8, zr, sy=sy, radius=2.2, height=1.9, segs=12)
        for zr in (36.0, 62.0, 82.0) for sy in (+1.0, -1.0)
    ]

    cuff = dg.revolve_profile_rz([
        (0.0, 92.0), (26.5, 92.0), (30.2, 96.0), (30.2, 102.5), (27.0, 106.0),
        (27.0, 134.0), (30.4, 137.5), (30.4, 146.0), (26.0, 149.5), (0.0, 149.5),
    ], segs=48)
    cuff_straps = []
    for k in range(4):
        ang = math.radians(45.0 + 90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        st = mf.Manifold.cube([9.5, 6.2, 54.0], center=True).translate([0.0, 27.6, 120.0]).rotate([0.0, 0.0, math.degrees(ang)])
        cuff_straps.append(st)
        for zr in (99.0, 120.0, 141.0):
            cuff_straps.append(mf.Manifold.sphere(2.5, circular_segments=10).translate([ca * 31.2, sa * 31.2, zr]))

    arm_pts_r = [(14.0, 0.0, 142.0), (30.0, 0.0, 166.0), (50.0, 0.0, 184.0), (51.0, 0.0, 209.0)]
    cradle_r = osc.sweep_ribbed_tapered_tube(arm_pts_r, [8.8, 7.2, 6.0, 4.3], n_samples=16, n_circ=12)
    cradle_mid = dg.revolve_profile_rz([(0, 142), (20.0, 142), (16.5, 168), (11.5, 182), (0, 182)], segs=24)

    skull, ped_r = _build_druid_skull_r5()
    antlers = _build_antlers_r5(ped_r)

    crystal = dg.revolve_profile_rz(
        [(0.0, 336.0), (14.5, 354.0), (19.0, 368.0), (19.0, 396.0), (13.2, 410.0), (0.0, 424.0)], segs=8
    ).rotate([0.0, 0.0, 22.5])

    struts = []
    arch_curves = [
        [(16.0, -2.5, 376.0), (42.0, -5.0, 378.0), (66.0, -2.0, 362.0), (88.0, 2.0, 350.0)],
        [(15.0, 3.5, 360.0), (34.0, 5.5, 360.0), (46.0, 3.0, 338.0), (58.0, 2.0, 314.0)],
        [(28.0, 0.0, 376.0), (46.0, -3.5, 356.0), (74.0, 1.5, 344.0)],
    ]
    for pts in arch_curves:
        st = osc.sweep_ribbed_tapered_tube(pts, [2.7, 3.0, 2.8, 3.6][:len(pts)], n_samples=16, n_circ=10)
        struts.extend([st, dg.mirror_x(st)])
    for sgn in (+1.0, -1.0):
        struts.append(osc.sweep_ribbed_tapered_tube(
            [(-19.8, -2.0, 366.0), (-6.0, -20.0, 376.0 if sgn > 0 else 360.0), (13.0, -14.2, 384.0 if sgn > 0 else 356.0),
             (19.8, 2.0, 372.0), (6.0, 20.0, 360.0 if sgn > 0 else 380.0), (-19.8, -2.0, 366.0)],
            [2.3] * 6, n_samples=22, n_circ=10,
        ))

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[skull, antlers],
        analytical_metal_parts=[oak, leather, *shaft_rivs, cuff, *cuff_straps, cradle_r, dg.mirror_x(cradle_r), cradle_mid, crystal, *struts],
    )
