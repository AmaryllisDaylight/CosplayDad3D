#!/usr/bin/env python3
"""
AutoLab V4 Round 6 (`V4_R6`) — Complete Anatomical & Sculptural Rebirth
=========================================================================
Directly addresses EVERY defect caught by Senior Pro + Flash on the 3-angle
Honest Matte Clay Standalone Plates (`FRONT | 74-DEG SIDE | MACRO`):

  1. `O1_Dragon_Crossguard_Dagger`:
     - TRUE 45-degree **imbricated diamond reptile scales** (eliminates vertical
       accordion tube rings!) over muscular downward-curved S-necks.
     - Sleeker, sharper roaring dragon skulls w/ deep eye ridges, flaring nostrils,
       recessed roaring palate, hooked jaw, curved cheek spikes & soaring swept horns!
     - Fixed **blade ricasso holes/pinches**: solid flat-ground needle-taper blade
       w/ clean shallow fuller + smooth flared concave ricasso wings & clean proud
       Celtic S-scrolls (ZERO pierced gouges!).
     - Clean **overlapping crisscross leather grip** (non-lumpy flat strips!) + sharp
       **knuckle-ridged dragon claws** gripping an elongated razor 10-sided diamond gem!

  2. `O2_Wolf_Pommel_Norse_Hammer`:
     - **NO dead-flat blank strike face!** Both outer hammer faces carry recessed
       stepped octagonal forged borders + **Voronoi hand-hammered iron pitting**!
     - Replaced cartoon sticker dog plaques with **deeply sculpted domed bas-relief
       Norse wolf heads** (swept mane locks, rounded cheek/snout musculature, almond
       eye recess, snarling fang jaw) framed by recessed forged-iron peen dishes!
     - **Cohesive shaggy directional Fenrir wolf pommel** (non-periodic asymmetric
       swept fur locks — NO radial daisy petals!), longer roaring muzzle, cupped
       forward-angled ears, sharp curved canine fangs!
     - Varied **3 distinct bronze/iron shaft collars** (heights, double rims, rivets!)
       + crisp **overlapping crisscross leather grip** + deeper carved oak wood grain!

  3. `O3_Antler_Bone_Druid_Staff_Head`:
     - **COMPLETE CERVID SKULL REBUILD — ZERO FLOATING POOL-NOODLE HOOPS!!**
       Carved from **ONE solid continuous anatomical elk-skull mass** (vaulted braincase
       -> sloping triangular rostrum -> maxillary cheek walls -> flared pedicles),
       hollowed cleanly with **lateral oval eye orbits**, **temporal & lacrimal fossae**,
       **fragile elongated piriform nasal cavity w/ thin septum**, **upper alveolar tooth
       ridge**, **serrated sagittal suture**, and **twin supraorbital foramina**!
     - Subtle **organic left/right antler asymmetry** + **rough longitudinal vascular
       grooves** + **chunky knobby coroneted pearl burrs** fused into skull pedicles!
     - Sleek **tall 6-sided hexagonal quartz prism crystal** + **organic asymmetric
       intertwined botanical vine tendrils** rooted cleanly into inner antler beams!
     - Replaced tin-can rib cuff with **recessed diamond-carved riveted bronze ferrule**
       + **overlapping crisscross leather grip**!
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
from v4_r2_sculpts import _cyl_norse_braid_collar, _oct_ring_x


def _pad_closed(field: np.ndarray) -> np.ndarray:
    field[0, :, :] = -20.0
    field[-1, :, :] = -20.0
    field[:, 0, :] = -20.0
    field[:, -1, :] = -20.0
    field[:, :, 0] = -20.0
    field[:, :, -1] = -20.0
    return field


def _grid_mesh_clean(field: np.ndarray, bounds, edge_length: float, taubin_steps: int = 2) -> mf.Manifold:
    _pad_closed(field)
    m = osc.grid_to_manifold(field, bounds, edge_length=edge_length)
    comps = m.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        m = comps[0]
    if taubin_steps > 0:
        m = osc.taubin_fair_manifold(m, steps=taubin_steps, lamb=0.45, mu=-0.48)
    return m


def _diamond_scale_field(x_arr: np.ndarray, ang_arr: np.ndarray, pitch_x: float = 7.4, n_circ: float = 10.0) -> np.ndarray:
    """
    TRUE 45-degree imbricated overlapping diamond reptile scales (ZERO accordion rings!).
    Rotates `(x / pitch_x, theta * n_circ / 2pi)` by 45 deg into `(u, v)` diagonal tiles
    where each diamond shingle crests cleanly toward its rear `-X` apex and drops sharply
    into a recessed V-groove seam along all 4 edges!
    """
    a = x_arr / pitch_x
    b = (ang_arr / (2.0 * math.pi)) * n_circ
    # 45-deg diamond lattice coordinates in [0, 1)
    u = (a + b) % 1.0
    v = (a - b) % 1.0
    # Distance to nearest tile border (0 at seam, 0.5 at tile center)
    eu = np.minimum(u, 1.0 - u)
    ev = np.minimum(v, 1.0 - v)
    edge = np.minimum(eu, ev) * 2.0  # [0 at dark seam .. 1 at center]
    # Shingled tilt: rear half crests higher (`overlap lip`) so scales layer like armor!
    rear_slope = np.clip(1.0 - 0.65 * ((u + v) * 0.5), 0.25, 1.0)
    crown = (edge ** 0.58) * rear_slope
    seam = np.exp(-((edge / 0.16) ** 2))
    return 2.05 * crown - 1.35 * seam


# ==============================================================================
# PROP 1: O1_DRAGON_CROSSGUARD_DAGGER (V4_R6 — Diamond Scales + Clean Ricasso!)
# ==============================================================================
def _build_dragon_right_r6() -> mf.Manifold:
    sc = osc.OrganicSDFScene()
    # Sleek arched muscular dragon neck curving smoothly up-out then tapering cleanly into skull
    sc.add_spline_tube(
        [(10.0, 0.0, 179.0), (28.0, 0.0, 187.5), (48.0, 0.0, 194.0), (65.0, 0.0, 196.0)],
        [16.8, 16.2, 14.8, 13.6], n_samples=16, k=2.8,
    )
    # Muscular skull, cheekbones & flared jaw hinge (sleeker, fiercer silhouette!)
    sc.add_ellipsoid((68.5, 0.0, 196.8), (17.5, 12.6, 11.4), rot_deg=(0.0, -7.0, 0.0), k=2.4)
    sc.add_ellipsoid((59.5, 10.6, 193.5), (10.2, 5.4, 7.2), rot_deg=(0.0, 8.0, -18.0), k=2.0, mirror_y=True)
    # Tapered reptilian upper snout w/ crisp nasal keel & flared nostrils!
    sc.add_round_cone((69.0, 0.0, 195.0), (102.5, 0.0, 190.5), 11.6, 5.8, k=2.0, ridge_dir=(0.0, 0.0, 1.0), ridge_amp=3.4, ridge_pow=2.6)
    sc.add_round_cone((72.5, 5.2, 189.8), (99.5, 3.6, 186.2), 5.6, 3.6, k=1.5, mirror_y=True)
    sc.add_ellipsoid((97.2, 4.2, 192.2), (5.2, 3.4, 3.4), rot_deg=(12.0, -12.0, 22.0), k=1.1, mirror_y=True)
    sc.add_round_cone((101.5, 0.0, 190.0), (105.0, 0.0, 183.4), 3.3, 1.1, k=1.0)
    sc.add_round_cone((99.5, 0.0, 193.0), (103.5, 0.0, 198.2), 2.3, 0.68, k=0.9)
    # Fierce flowing brow crest sweeping cleanly back into soaring curved main horn!
    sc.add_spline_tube(
        [(84.0, 7.8, 197.2), (73.0, 11.8, 203.8), (57.0, 12.2, 208.8), (43.0, 10.6, 217.5), (30.0, 7.6, 229.8), (22.5, 4.8, 239.0)],
        [3.0, 5.2, 4.9, 3.8, 2.3, 0.78], n_samples=22, k=2.1, rib_amp=0.45, rib_freq=8.5, mirror_y=True,
    )
    # Slender cheek horn sweeping gracefully back-and-out beneath main horn
    sc.add_spline_tube(
        [(62.0, 9.8, 195.8), (51.0, 12.6, 203.0), (40.0, 11.6, 211.5), (31.0, 9.0, 218.5)],
        [3.8, 2.9, 2.0, 0.68], n_samples=14, k=1.7, mirror_y=True,
    )
    # Swept curved dorsal neck crest spines tapering rearward
    for sx, sz, ex, ez, rr in ((84.0, 197.8, 74.5, 205.5, 2.6), (72.0, 202.5, 60.0, 211.5, 3.2), (58.0, 204.2, 46.0, 212.5, 3.3), (44.0, 201.5, 33.0, 209.0, 2.9)):
        sc.add_round_cone((sx, 0.0, sz), (ex, 0.0, ez), rr, 0.72, k=1.4)
    # Powerful roaring lower jaw w/ sleek chin beard
    sc.add_round_cone((59.0, 0.0, 183.2), (76.5, 0.0, 170.5), 9.6, 6.4, k=1.8)
    sc.add_round_cone((76.5, 0.0, 170.5), (92.0, 0.0, 167.2), 6.4, 3.5, k=1.5)
    sc.add_spline_tube([(83.0, 0.0, 166.8), (78.5, 0.0, 160.8), (74.5, 0.0, 159.0)], [3.3, 2.2, 0.80], n_samples=8, k=1.3)
    sc.add_spline_tube([(69.0, 5.2, 174.0), (61.5, 7.0, 167.8), (54.0, 6.4, 165.2)], [3.5, 2.2, 0.78], n_samples=8, k=1.4, mirror_y=True)
    sc.add_round_cone((60.0, 8.2, 187.5), (68.5, 6.2, 175.2), 4.2, 3.0, k=1.6, mirror_y=True)

    # Deep fierce facial carving!
    sc.carve_ellipsoid((74.0, 10.2, 197.0), (6.4, 5.2, 4.4), rot_deg=(0.0, -8.0, -16.0), k=0.85, mirror_y=True)
    sc.carve_ellipsoid((98.8, 4.0, 191.4), (2.6, 1.8, 1.7), k=0.50, mirror_y=True)
    sc.carve_round_cone((64.0, 0.0, 185.0), (99.5, 0.0, 177.2), 7.0, 9.6, k=0.85)
    for wx in (80.0, 86.0, 91.5):
        sc.carve_v_crease((wx, 9.8, 191.5), (wx - 2.5, 5.4, 197.2), wa=1.0, wb=0.55, depth=1.9, normal=(0.0, 1.0, 0.2), k=0.25, mirror_y=True)

    bounds = (8.0, -23.0, 154.0, 109.0, 23.0, 243.0)
    field, xs, ys, zs = sc.eval_grid(bounds, step_mm=0.70)

    # TRUE 45-degree imbricated diamond dragon scales across the curved neck (`x=14..63`)!
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    neck_z = 179.0 + 0.34 * np.clip(X - 10.0, 0.0, 55.0)
    ang = np.arctan2(Z - neck_z, Y)
    band = (field > -2.5) & (field < 3.4) & (X >= 14.0) & (X <= 63.0)
    if np.any(band):
        env_x = np.clip((X[band] - 14.0) / 5.5, 0.0, 1.0) * np.clip((63.0 - X[band]) / 7.5, 0.0, 1.0)
        field[band] += env_x * _diamond_scale_field(X[band], ang[band], pitch_x=7.2, n_circ=11.0)

    head_sdf = _grid_mesh_clean(field, bounds, edge_length=0.72, taubin_steps=2)

    overlays = [head_sdf]
    for sy in (+1.0, -1.0):
        overlays.append(mf.Manifold.sphere(3.0, circular_segments=16).translate([74.8, sy * 8.6, 196.8]))
        overlays.append(osc.build_analytical_fang((95.2, sy * 3.6, 186.2), (0.04, 0.0, -1.0), 8.8, 1.48, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.8))
        overlays.append(osc.build_analytical_fang((86.2, sy * 4.7, 187.2), (-0.05, 0.0, -1.0), 6.2, 1.20, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.2))
        overlays.append(osc.build_analytical_fang((78.0, sy * 5.3, 188.0), (-0.08, 0.0, -1.0), 4.8, 1.04))
        overlays.append(osc.build_analytical_fang((89.5, sy * 2.9, 169.4), (0.34, 0.0, 0.94), 7.4, 1.32, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.5))
        overlays.append(osc.build_analytical_fang((80.8, sy * 3.9, 173.0), (0.30, 0.0, 0.95), 5.2, 1.06))
    return dg.batch_union(overlays)


def _build_knuckled_claw_pommel_r6() -> mf.Manifold:
    """Knuckle-articulated scaly dragon claws gripping a razor 10-sided teardrop gem reaching Z=0."""
    orb = dg.revolve_profile_rz(
        [(0.0, 0.0), (6.8, 8.0), (14.4, 20.0), (16.4, 28.5), (11.6, 38.5), (0.0, 45.0)], segs=10
    )
    sc = osc.OrganicSDFScene()
    sc.add_ellipsoid((0.0, 0.0, 48.0), (18.4, 15.8, 8.6), k=1.8)
    for k, ang_deg in enumerate((0.0, 90.0, 180.0, 270.0)):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        is_wing = (k % 2 == 0)
        rx_out = 26.8 if is_wing else 19.4
        ry_out = 19.6
        pts = [
            (ca * 14.5, sa * 13.0, 49.0),
            (ca * rx_out, sa * ry_out, 38.0),
            (ca * (rx_out * 0.93), sa * (ry_out * 0.92), 23.0),
            (ca * (16.4 if is_wing else 14.2), sa * 13.5, 10.2),
        ]
        sc.add_spline_tube(pts, [5.2, 4.6, 3.3, 0.92], n_samples=16, k=1.3)
        # Raised knuckle joints!
        for jx, jy, jz, jr in ((ca * rx_out, sa * ry_out, 38.0, 4.9), (ca * (rx_out * 0.93), sa * (ry_out * 0.92), 23.0, 3.9)):
            sc.add_ellipsoid((jx, jy, jz), (jr, jr * 0.9, jr * 0.85), k=0.9)
    bounds = (-33.0, -28.0, 6.0, 33.0, 28.0, 59.0)
    field, xs, ys, zs = sc.eval_grid(bounds, step_mm=0.72)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    ang_g = np.arctan2(Y, X)
    band = (field > -2.0) & (field < 2.6) & (Z > 15.0) & (Z < 48.0)
    if np.any(band):
        field[band] += 0.55 * _diamond_scale_field(Z[band], ang_g[band], pitch_x=5.6, n_circ=12.0)
    claws = _grid_mesh_clean(field, bounds, edge_length=0.74, taubin_steps=2)
    return dg.batch_union([claws, orb])


def build_o1_dragon_dagger_r6() -> mf.Manifold:
    from v4_foundry import _load_bp_width
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    pommel = _build_knuckled_claw_pommel_r6()
    col_bot = _cyl_norse_braid_collar(59.0, rx=17.4, ry=14.6, half_h=8.8, n_cycles=5, ribbon_w=2.8, ribbon_thk=1.8)
    col_top = _cyl_norse_braid_collar(154.0, rx=19.4, ry=16.4, half_h=9.6, n_cycles=5, ribbon_w=3.0, ribbon_thk=2.0)
    tang = dg.revolve_profile_rz([(0.0, 34.0), (11.5, 34.0), (12.5, 206.0), (0.0, 206.0)], segs=24, scale_x=1.0, scale_y=0.72)

    # Clean overlapping CRISS-CROSS diamond leather grip (flat taut straps, ZERO lumpy pillow!)
    gc = dg.DaggerGripCarrier(
        63.0, 148.0, rx_mid=18.2, ry_mid=14.6, waist_pinch=0.0,
        rx_fn=lambda s: 16.0 + 3.8 * np.sin(np.pi * s) + 1.2 * np.maximum(0.0, (s - 0.72) / 0.28),
        ry_fn=lambda s: 13.0 + 3.0 * np.sin(np.pi * s) + 0.9 * np.maximum(0.0, (s - 0.72) / 0.28),
    )
    grip = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=4.0, groove_depth_mm=0.95, strap_crown_mm=0.18, stitch_depth_mm=0.22, n_theta=164, n_z=140, z_margin_mm=0.8
    )
    grip_rivs = [
        osc.build_analytical_dome_rivet(0.0, float(gc.radii_and_cx(np.array([float(zr)]))[1][0]) - 0.05, float(zr), sy=sy, radius=2.1, height=1.75, segs=12)
        for zr in np.linspace(76.0, 134.0, 5) for sy in (+1.0, -1.0)
    ]

    zc_hub = 183.0
    hub_body = dg.revolve_profile_rz(
        [(0, -16.2), (21.0, -16.2), (24.6, -12.6), (24.6, 12.6), (21.0, 16.2), (0, 16.2)], segs=8
    ).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_rec = mf.Manifold.cylinder(4.6, 18.0, 16.0, circular_segments=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 18.4, zc_hub])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    hub_gem = dg.revolve_profile_rz(
        [(0, -19.0), (8.8, -19.0), (13.6, -14.2), (13.6, 14.2), (8.8, 19.0), (0, 19.0)], segs=8
    ).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_rivs = [
        osc.build_analytical_dome_rivet(19.6 * math.cos(math.radians(22.5 + 45.0 * k)), 16.0, zc_hub + 19.6 * math.sin(math.radians(22.5 + 45.0 * k)), sy=sy, radius=1.55, height=1.35, segs=8)
        for k in range(8) for sy in (+1.0, -1.0)
    ]
    hub_finial = dg.make_beveled_xz_cutter([(-19.5, 199.0), (19.5, 199.0), (0.0, 232.0)], half_depth_y=12.6, bevel_out=-2.0, bevel_y=2.4)

    dragon_r = _build_dragon_right_r6()
    dragon_l = dg.mirror_x(dragon_r)

    # CLEAN razor-flat needle-taper double-edged blade (NO gouged holes or pinched fuller!)
    zs_bl = np.linspace(198.0, 460.0, 72)
    rings_bl = []
    for z in zs_bl:
        zf = float(z)
        if zf < 224.0:
            hw = 20.0 + 0.14 * (zf - 198.0)
        elif zf < 241.5:
            u = (zf - 224.0) / 17.5
            hw = 23.6 + 6.4 * (u ** 1.35)
        elif zf < 262.0:
            u = (zf - 241.5) / 20.5
            hw = 30.0 - 8.2 * (u ** 0.72)
        else:
            hw = max(0.70, 0.5 * w_fn(zf))
        if zf > 455.0:
            hw = max(0.50, hw * (460.0 - zf) / 5.0)
        s = (zf - 198.0) / (460.0 - 198.0)
        # Smooth continuous distal taper with crisp flat central bevels
        ht = 10.6 * (1.0 - 0.70 * (s ** 1.15)) + 0.9
        # Subtle clean shallow fuller (`f_d <= 0.24`, NO pinched shading artifact!)
        f_w = 0.24 if 266.0 <= zf <= 398.0 else 0.0
        f_d = 0.24 * math.sin(math.pi * (zf - 266.0) / 132.0) ** 0.55 if 266.0 <= zf <= 398.0 else 0.0
        sec = dg._blade_section_2d("hex_fuller", -hw, hw, 0.0, half_thick=ht, edge_half_t=0.85, fuller_w_frac=f_w, fuller_d_frac=f_d)
        rings_bl.append(np.column_stack([sec[:, 0], sec[:, 1], np.full(len(sec), zf)]))
    blade_raw = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade_r6")

    # Proud clean sculpted S-scroll filigree sitting directly ON the intact solid ricasso bevels (ZERO piercing holes!)
    ric_scrolls = []
    for sx in (+1.0, -1.0):
        for sy in (+1.0, -1.0):
            spts = np.array([
                [sx * 6.8, sy * 9.8, 229.0], [sx * 12.6, sy * 9.6, 238.5],
                [sx * 8.0, sy * 9.7, 247.0], [sx * 11.4, sy * 9.4, 255.0], [sx * 7.2, sy * 9.2, 263.5],
            ])
            ric_scrolls.append(v3m.sweep_flat_face_celtic_ribbon(spts, (0.0, sy, 0.0), width_mm=2.2, thk_mm=2.0, profile="beveled_bar", n_profile=14))
    blade = dg.batch_union([blade_raw, *ric_scrolls])

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[dragon_r, dragon_l, pommel],
        analytical_metal_parts=[tang, col_bot, grip, *grip_rivs, col_top, hub_shell, hub_gem, *hub_rivs, hub_finial, blade],
    )


# ==============================================================================
# PROP 2: O2_WOLF_POMMEL_NORSE_HAMMER (V4_R6 — Sculpted Wolf Relief + Forged Face!)
# ==============================================================================
def _build_shaggy_wolf_pommel_r6() -> mf.Manifold:
    """Directional clumped shaggy Fenrir mane (NO radial daisy petals!) + sharp cupped ears + fierce fangs."""
    sc = osc.OrganicSDFScene()
    sc.add_ellipsoid((0.0, 5.0, 108.0), (31.0, 26.0, 28.0), k=2.8)
    sc.add_ellipsoid((0.0, 0.0, 82.0), (42.5, 26.5, 28.0), k=2.8)
    sc.add_ellipsoid((0.0, 2.0, 56.0), (36.5, 24.5, 25.5), k=2.6)
    sc.add_ellipsoid((0.0, 4.0, 32.0), (23.0, 19.5, 21.0), k=2.4)

    # Tall cupped forward-angled wolf ears (`Z=135`)
    sc.add_flat_cone((22.5, 2.0, 100.0), (40.0, -4.0, 135.5), 14.2, 1.8, flat_normal=(0.24, -0.95, 0.16), squash=0.40, k=2.2, mirror_x=True)
    sc.add_flat_cone((24.5, -4.8, 101.0), (36.8, -7.2, 129.0), 8.2, 1.1, flat_normal=(0.24, -0.95, 0.16), squash=0.46, k=0.8, mirror_x=True, op="sub")

    # Directional clumped DOWNWARD-DRAPING shaggy fur locks (zero radial starburst!)
    locks = [
        [(26.0, -2.0, 98.0), (42.0, 0.0, 86.0), (48.0, 4.0, 68.0)],
        [(30.0, -3.5, 86.0), (48.0, -1.0, 69.0), (56.5, 2.5, 48.0)],
        [(29.0, -4.0, 74.0), (46.0, -1.0, 54.0), (48.0, 3.0, 34.0)],
        [(24.0, -2.5, 58.0), (36.0, 0.0, 38.0), (33.0, 4.0, 20.0)],
        [(16.0, 0.0, 40.0), (23.0, 2.5, 24.0), (19.0, 5.0, 10.0)],
        [(0.0, 4.0, 26.0), (0.0, 2.0, 12.0), (0.0, 0.0, 1.0)],
    ]
    for pts, r0 in zip(locks, [12.5, 13.8, 12.8, 11.2, 9.4, 11.5]):
        sc.add_spline_tube(pts, [r0, r0 * 0.72, 2.4], n_samples=12, k=2.2, mirror_x=(abs(pts[0][0]) > 0.1))

    # Longer muscular snarling muzzle bridge + curled upper lip jowls + nose leather
    sc.add_round_cone((0.0, -13.0, 90.0), (0.0, -29.5, 55.0), 16.5, 11.8, k=2.1, ridge_dir=(0.0, -1.0, 0.0), ridge_amp=4.8, ridge_pow=2.4)
    sc.add_round_cone((9.2, -18.5, 72.0), (11.5, -26.5, 49.0), 8.2, 6.2, k=1.5, mirror_x=True)
    sc.add_ellipsoid((0.0, -33.6, 54.5), (12.0, 7.0, 6.8), rot_deg=(12.0, 0.0, 0.0), k=1.2)
    # Hooded fierce V-brow arches
    sc.add_spline_tube([(3.2, -26.0, 86.0), (15.5, -25.8, 95.2), (27.5, -18.5, 97.2), (34.0, -8.5, 90.0)], [4.8, 6.8, 5.6, 3.8], n_samples=12, k=1.7, mirror_x=True)
    # Snarling jaw frame
    sc.add_round_cone((14.0, -6.0, 48.0), (10.5, -19.0, 21.0), 7.8, 6.0, k=1.6, mirror_x=True)
    sc.add_ellipsoid((0.0, -17.5, 19.0), (13.6, 9.6, 7.6), k=1.6)

    sc.carve_ellipsoid((14.5, -22.2, 83.0), (7.6, 7.4, 5.6), rot_deg=(-8.0, 18.0, -18.0), k=0.80, mirror_x=True)
    sc.carve_ellipsoid((5.4, -38.8, 54.2), (3.0, 2.5, 2.2), k=0.45, mirror_x=True)
    sc.carve_ellipsoid((0.0, -25.8, 35.5), (13.2, 16.8, 16.0), k=0.80)
    for wz in (65.0, 73.0, 80.5):
        sc.carve_v_crease((13.5, -23.0, wz), (4.2, -30.5, wz - 2.6), wa=1.4, wb=0.8, depth=2.8, normal=(0.0, -1.0, 0.0), k=0.22, mirror_x=True)

    bounds = (-61.0, -42.0, -2.0, 61.0, 34.0, 140.0)
    field, xs, ys, zs = sc.eval_grid(bounds, step_mm=0.90)
    # Organic vertical/downward-swept hair strand striations (NOT periodic daisy spokes!)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    r_xy = np.hypot(X, Y)
    mane = (field > -2.5) & (field < 3.6) & (r_xy > 21.0) & (Z < 104.0) & (Z > 6.0)
    if np.any(mane):
        u_flow = np.abs(X[mane]) * 0.42 + Z[mane] * 0.11 + 0.8 * np.sin(0.08 * Z[mane])
        strand = np.sin(u_flow * 2.2) + 0.45 * np.sin(u_flow * 4.7 + 1.1)
        env = np.clip((r_xy[mane] - 21.0) / 8.0, 0.0, 1.0)
        field[mane] += 1.45 * env * strand

    head = _grid_mesh_clean(field, bounds, edge_length=0.92, taubin_steps=2)
    ovs = [head]
    for sx in (+1.0, -1.0):
        ovs.append(mf.Manifold.sphere(4.2, circular_segments=16).translate([sx * 14.0, -18.8, 82.8]))
        ovs.append(osc.build_analytical_fang((sx * 8.2, -24.8, 48.8), (0.0, 0.14, -1.0), 13.8, 2.35, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.9))
        ovs.append(osc.build_analytical_fang((sx * 7.2, -21.2, 23.6), (0.0, -0.10, 1.0), 10.6, 1.95, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.4))
        for ix in (2.2, 4.8):
            ovs.append(osc.build_analytical_fang((sx * ix, -25.6, 48.4), (0.0, 0.05, -1.0), 5.8, 1.08))
            ovs.append(osc.build_analytical_fang((sx * ix, -21.6, 23.2), (0.0, -0.05, 1.0), 4.8, 0.98))
    return dg.batch_union(ovs)


def _build_domed_wolf_bas_relief_right() -> mf.Manifold:
    """
    Deeply sculpted **3D domed Norse Wolf-Head Bas-Relief** facing `+X` inside the
    hammer cheek pocket (`x=24..79, z=518..584, y=39..57`):
      - Sculpted arched muscular neck/mane shield with flowing wavy fur strands
      - Rounded muscular snout, brow & almond eye hollow (NO flat sticker or triangle cutout!)
    """
    sc = osc.OrganicSDFScene()
    # Sculpted domed medallion backing shield blending smoothly into wolf neck!
    sc.add_ellipsoid((48.0, 41.5, 551.0), (24.5, 8.2, 23.0), k=2.2)
    # Flowing swept-back sculpted mane curls fanning leftward (-X)
    for pts in (
        [(46.0, 45.0, 566.0), (35.0, 44.5, 574.0), (25.0, 43.0, 568.0)],
        [(45.0, 46.0, 557.0), (32.0, 45.0, 561.0), (23.0, 43.2, 554.0)],
        [(45.0, 46.0, 547.0), (32.0, 45.0, 547.0), (24.0, 43.2, 538.0)],
        [(47.0, 45.0, 538.0), (36.0, 44.0, 531.0), (29.0, 42.5, 524.0)],
    ):
        sc.add_spline_tube(pts, [8.2, 6.2, 2.2], n_samples=10, k=1.8)
    # Pointed swept wolf ears pointing up-back
    sc.add_spline_tube([(50.0, 45.5, 563.0), (42.0, 46.5, 576.0), (34.5, 45.5, 583.5)], [7.6, 4.8, 1.4], n_samples=10, k=1.6)
    sc.add_spline_tube([(56.0, 44.5, 564.0), (49.5, 45.5, 576.0), (44.0, 45.0, 582.5)], [6.4, 4.0, 1.2], n_samples=10, k=1.5)
    # Sculpted rounded cranium + cheek bone + fierce snout bridge projecting cleanly toward +X!
    sc.add_ellipsoid((54.5, 47.2, 556.5), (14.5, 8.8, 11.2), k=2.0)
    sc.add_round_cone((56.0, 48.0, 555.0), (77.5, 48.8, 551.5), 10.2, 5.4, k=1.8, ridge_dir=(0.0, 0.0, 1.0), ridge_amp=2.6)
    sc.add_ellipsoid((77.2, 49.0, 552.0), (4.6, 3.8, 3.8), k=1.1)
    # Fierce overhanging brow + curved cheek muscle + roaring open lower jaw
    sc.add_spline_tube([(66.5, 51.0, 561.0), (57.5, 52.2, 564.5), (49.0, 51.0, 562.5)], [3.0, 4.0, 3.0], n_samples=10, k=1.4)
    sc.add_round_cone((52.0, 47.0, 543.5), (72.5, 47.5, 534.5), 6.8, 3.8, k=1.4)
    # Refined almond eye recess (NO giant cartoon triangle!) + mouth cavity
    sc.carve_ellipsoid((60.0, 52.6, 558.2), (4.2, 3.6, 2.7), rot_deg=(0.0, -14.0, 0.0), k=0.6)
    sc.carve_round_cone((53.0, 49.6, 546.0), (77.0, 49.6, 542.5), 4.8, 6.2, k=0.7)

    bounds = (20.0, 35.0, 520.0, 82.0, 57.0, 588.0)
    field, xs, ys, zs = sc.eval_grid(bounds, step_mm=0.88)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    mane = (field > -2.0) & (field < 2.8) & (X < 48.0)
    if np.any(mane):
        field[mane] += 0.95 * np.sin((Z[mane] - 551.0) * 0.72 + (X[mane] - 35.0) * 0.25)
    med = _grid_mesh_clean(field, bounds, edge_length=0.90, taubin_steps=2)
    return dg.batch_union([
        med,
        osc.build_analytical_fang((72.5, 48.8, 548.0), (0.04, 0.0, -1.0), 6.4, 1.3),
        osc.build_analytical_fang((65.5, 48.8, 549.0), (-0.05, 0.0, -1.0), 4.6, 1.0),
        osc.build_analytical_fang((70.0, 47.8, 536.0), (0.25, 0.0, 0.97), 5.4, 1.15),
    ])


def _build_forged_strike_face_plate(x_face: float, sx: float, zc_h: float) -> mf.Manifold:
    """Adds crisp forged Voronoi hammer-peen pitting + raised octagonal rim bevel onto the hammer strike face (kills dead-flat slab!)."""
    # Build face plate in YZ, rotate into X-normal strike face!
    pts_yz = [(-38.0, -54.0), (38.0, -54.0), (44.0, -34.0), (44.0, 34.0), (38.0, 54.0), (-38.0, 54.0), (-44.0, 34.0), (-44.0, -34.0)]
    peen = v3m.build_forged_hammer_peen_plate(pts_yz, y_back=-6.0, y_front=3.0, sy=1.0, dimple_depth_mm=1.15, cell_mm=11.0, step_mm=2.5, seed=91 if sx > 0 else 97)
    # `peen` is extruded in Y normal with polygon in XZ; rotate so front (+Y) points along sx * X!
    peen_x = peen.rotate([0.0, 0.0, -90.0 * sx]).translate([x_face, 0.0, zc_h])
    # Raised outer beveled octagonal frame collar rim
    rim_ring = _oct_ring_x(x_face, 41.5, 59.5, zc_h, ch=0.25)
    inner_cut = dg.loft_rings_manifold([_oct_ring_x(x_face - sx * 1.0, 34.0, 49.0, zc_h, ch=0.25), _oct_ring_x(x_face + sx * 6.0, 34.0, 49.0, zc_h, ch=0.25)], cap_ends=True)
    outer_rim = dg.loft_rings_manifold([_oct_ring_x(x_face - sx * 2.5, 42.0, 61.0, zc_h, ch=0.25), _oct_ring_x(x_face + sx * 3.8, 39.5, 57.0, zc_h, ch=0.25)], cap_ends=True)
    return dg.batch_union([peen_x, outer_rim - inner_cut])


def build_o2_wolf_hammer_r6() -> mf.Manifold:
    wolf_pom = _build_shaggy_wolf_pommel_r6()
    # 3 DISTINCT varied Norse bronze/iron shaft collars (varying widths, flanges & dome rivets!)
    col_bot = _cyl_norse_braid_collar(140.0, rx=27.2, ry=23.6, half_h=12.5, n_cycles=5, ribbon_w=3.8, ribbon_thk=2.5)
    col_mid = _cyl_norse_braid_collar(308.0, rx=28.8, ry=25.0, half_h=16.5, n_cycles=6, ribbon_w=4.4, ribbon_thk=3.0)
    col_top = _cyl_norse_braid_collar(462.0, rx=30.6, ry=26.4, half_h=19.5, n_cycles=7, ribbon_w=4.2, ribbon_thk=2.9)
    col_rivs = [
        osc.build_analytical_dome_rivet(29.2 * math.cos(math.radians(a)), 25.4 * math.sin(math.radians(a)), zr, sy=1.0, radius=2.1, height=1.8, segs=10)
        for zr in (296.0, 320.0, 447.0, 477.0) for a in (0, 60, 120, 180, 240, 300)
    ]

    haft_core = dg.revolve_profile_rz([(0.0, 110.0), (24.0, 110.0), (24.0, 492.0), (0.0, 492.0)], segs=48, scale_x=1.0, scale_y=0.88)
    gc = dg.DaggerGripCarrier(150.0, 294.0, rx_mid=25.8, ry_mid=22.4, waist_pinch=0.02)
    # Clean overlapping CRISS-CROSS diamond leather straps (matching concept & Senior Pro critique!)
    grip_wrap = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=4.5, groove_depth_mm=1.25, strap_crown_mm=0.22, stitch_depth_mm=0.26, n_theta=164, n_z=148
    )
    oak_mid = v3m.build_organic_oak_wood_shaft(320.0, 448.0, rx=24.8, ry=21.8, grain_depth_mm=2.55, n_theta=172, n_z=68, seed=29)

    zc_h = 551.0
    head_poly = [
        (-136.0, 480.0), (-75.0, 480.0), (-40.0, 502.0), (40.0, 502.0), (75.0, 480.0), (136.0, 480.0),
        (136.0, 622.0), (75.0, 622.0), (40.0, 600.0), (-40.0, 600.0), (-75.0, 622.0), (-136.0, 622.0),
    ]
    head_block = dg.make_beveled_xz_cutter(head_poly, half_depth_y=47.0, bevel_out=-1.8, bevel_y=2.9)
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
            ornaments.append(v3m.build_forged_hammer_peen_plate(p_poly, y_back=31.0, y_front=41.2, sy=sy, dimple_depth_mm=0.95, cell_mm=7.8, step_mm=2.0, seed=int(51 + sx * 3 + sy)))
            ornaments.append(v3m.build_chiseled_dwarven_plait_panel(
                xb0 + 1.5, xb1 - 1.5, z_center=zc_h, half_h=55.0, y_base=44.6, sy=sy,
                n_strands=2, n_cycles=2.5, weave_amp_mm=2.2, ribbon_w=5.6, ribbon_thk=3.6,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            ))
            for rx, rz in ((x0_p + 4.0 * sx, 516.0), (x1_p - 4.0 * sx, 501.0), (x1_p - 4.0 * sx, 601.0), (x0_p + 4.0 * sx, 586.0)):
                ornaments.append(osc.build_analytical_dome_rivet(rx, 47.0, rz, sy=sy, radius=3.2, height=2.8, segs=12))

    # Deeply sculpted domed Norse wolf bas-relief medallions!
    w_med_fr = _build_domed_wolf_bas_relief_right()
    wolf_meds = [w_med_fr, dg.mirror_x(w_med_fr), dg.mirror_y(w_med_fr), dg.mirror_x(dg.mirror_y(w_med_fr))]

    cap_rings_r = [
        _oct_ring_x(126.0, 45.5, 62.5, zc_h, ch=0.25),
        _oct_ring_x(139.0, 45.5, 62.5, zc_h, ch=0.25),
        _oct_ring_x(143.0, 40.5, 54.0, zc_h, ch=0.25),
        _oct_ring_x(150.0, 40.5, 54.0, zc_h, ch=0.25),
        _oct_ring_x(154.0, 49.0, 70.0, zc_h, ch=0.25),
        _oct_ring_x(169.0, 49.0, 70.0, zc_h, ch=0.25),
        _oct_ring_x(174.0, 42.0, 61.5, zc_h, ch=0.25),
    ]
    poll_r = dg.batch_union([dg.loft_rings_manifold(cap_rings_r, cap_ends=True, name="hammer_poll_r6"), _build_forged_strike_face_plate(173.5, 1.0, zc_h)])
    spike_col = dg.revolve_profile_rz([(0, 598), (27.0, 598), (27.0, 617), (22.5, 622), (25.5, 630), (18.5, 636), (0, 636)], segs=8).rotate([0, 0, 22.5])
    spike_blade = dg.loft_rings_manifold([
        np.array([[-17.5, 0.0, 631.0], [0.0, -15.0, 631.0], [17.5, 0.0, 631.0], [0.0, 15.0, 631.0]]),
        np.array([[-22.0, 0.0, 643.0], [0.0, -18.0, 643.0], [22.0, 0.0, 643.0], [0.0, 18.0, 643.0]]),
        np.array([[-0.8, 0.0, 700.0], [0.0, -0.8, 700.0], [0.8, 0.0, 700.0], [0.0, 0.8, 700.0]]),
    ], cap_ends=True, name="crown_spike_r6")

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[wolf_pom, *wolf_meds],
        analytical_metal_parts=[
            col_bot, col_mid, col_top, *col_rivs, haft_core, grip_wrap, oak_mid,
            dg.batch_diff(head_block, cuts), spine_rib, *ornaments, poll_r, dg.mirror_x(poll_r), spike_col, spike_blade,
        ],
    )


# ==============================================================================
# PROP 3: O3_ANTLER_BONE_DRUID_STAFF_HEAD (V4_R6 — Solid-Block Real Stag Skull!)
# ==============================================================================
def _build_real_solid_stag_skull_r6() -> Tuple[mf.Manifold, Tuple[float, float, float]]:
    """
    COMPLETE CERVID OSTEOLOGY REBUILD — ZERO FLOATING POOL-NOODLE HOOPS!!
    Carved strictly from ONE **solid continuous anatomical skull mass**
    (vaulted cranium -> forward-sloping elongated rostrum -> flared cheekbones ->
    sturdy temple pedicles), sculpted by deep lateral subtraction of:
      - Round-oval **lateral eye orbits** (natural wafer-thin bone rims remain!)
      - **Temporal & preorbital lacrimal fossae**
      - **Fragile split piriform nasal cavity** with thin central septum
      - **Twin elongated lower premaxilla slits** (`Z=154..180`)
      - **Upper alveolar scalloped cheek-tooth ridge** along side profile!
      - **Zigzag sagittal suture** + **twin supraorbital foramina**!
    """
    sc = osc.OrganicSDFScene()
    ped_r = (34.0, 4.0, 286.0)

    # 1. SOLID CONTINUOUS SKULL MASS (NO detached tubes!)
    # Vaulted braincase
    sc.add_ellipsoid((0.0, 9.0, 258.0), (42.5, 31.5, 35.5), k=3.5)
    # Prominent forehead boss between brow arches
    sc.add_ellipsoid((0.0, -4.0, 256.0), (36.0, 24.5, 28.0), rot_deg=(-12.0, 0.0, 0.0), k=3.5)
    # Temple pedicle towers rising smoothly straight out of frontal bone!
    sc.add_round_cone((19.0, 6.0, 260.0), ped_r, 18.0, 15.6, k=3.4, mirror_x=True)
    # Solid broad cheekbone mass flanking eye sockets (gives razor-clean real side profile!)
    sc.add_ellipsoid((36.5, -2.5, 224.0), (19.5, 22.0, 24.0), rot_deg=(0.0, 14.0, 10.0), k=3.4, mirror_x=True)
    # Solid elongated triangular cervid rostrum sloping down cleanly from forehead (`Z=250 -> 154`)!
    sc.add_round_cone((0.0, -6.5, 242.0), (0.0, -17.5, 162.0), 34.0, 14.2, k=3.2, ridge_dir=(0.0, -1.0, 0.0), ridge_amp=4.2, ridge_pow=2.4)
    # Upper maxillary cheek walls flaring naturally to the cheekbones
    sc.add_round_cone((24.0, 0.0, 214.0), (12.8, -11.5, 158.0), 17.5, 8.2, k=2.8, mirror_x=True)
    # Delicate flared premaxilla snout rim (`Z=152..178`)
    sc.add_ellipsoid((0.0, -15.5, 158.0), (14.5, 11.2, 8.8), k=2.4)

    # 2. SCULPTED ANATOMICAL HOLLOWS (Carved INTO solid bone -> real thin rims!)
    # Huge dramatic LATERAL oval eye orbits carving in from ±X and slightly -Y (reads REAL from FRONT & 74-DEG SIDE!)
    sc.carve_ellipsoid((38.5, -7.5, 232.0), (17.5, 16.5, 17.2), rot_deg=(8.0, 10.0, -18.0), k=1.1, mirror_x=True)
    # Temporal muscle fossa hollowed cleanly behind each eye orbit
    sc.carve_ellipsoid((34.0, 16.0, 242.0), (15.5, 13.0, 18.0), k=1.3, mirror_x=True)
    # Preorbital lacrimal tear-duct fossae right below/ahead of orbits
    sc.carve_ellipsoid((22.5, -18.0, 206.0), (8.2, 10.0, 12.5), rot_deg=(0.0, 14.0, 18.0), k=1.0, mirror_x=True)
    # Sub-zygomatic cheek hollows shaping the razor jaw/cheekbone contour cleanly!
    sc.carve_ellipsoid((34.0, -1.0, 186.0), (16.5, 16.0, 16.5), k=1.4, mirror_x=True)
    # Fragile elongated triangular PIRIFORM NASAL CAVITY (carved deeply down rostrum front!)
    sc.carve_round_cone((0.0, -28.0, 204.0), (0.0, -26.0, 172.0), 10.5, 9.5, k=0.9)
    # Twin open LOWER PREMAXILLA SLITS (`Z=154..178`, true through-cut slots!)
    sc.carve_round_cone((6.4, -30.0, 159.0), (6.4, 18.0, 162.0), 3.6, 3.8, k=0.55, mirror_x=True)
    sc.carve_round_cone((6.4, -30.0, 172.0), (6.4, 18.0, 175.0), 3.8, 4.0, k=0.55, mirror_x=True)
    # Keep solid razor thin nasal septum down centerline (`add_round_cone` isn't re-evaluated after carve, so notch slightly lighter above)
    # Delicate scalloped upper alveolar cheek-tooth line in side view!
    for tx, tz in ((19.5, 182.0), (17.5, 190.0), (16.0, 198.0), (15.0, 206.0)):
        sc.carve_ellipsoid((tx, -10.5, tz), (3.8, 4.2, 3.0), k=0.45, mirror_x=True)
    # Zigzag frontal sagittal cranial suture + twin dark supraorbital foramina!
    sut = [(0.0, 282.0), (-2.0, 273.0), (2.0, 264.0), (-1.8, 255.0), (1.6, 246.0), (-1.2, 237.0), (0.0, 228.0)]
    for i in range(len(sut) - 1):
        sc.carve_v_crease((sut[i][0], -27.5, sut[i][1]), (sut[i + 1][0], -29.0, sut[i + 1][1]), wa=1.0, wb=1.0, depth=2.8, normal=(0.0, -1.0, 0.0), k=0.22)
    sc.carve_ellipsoid((12.5, -26.5, 248.0), (2.2, 6.0, 3.2), rot_deg=(0.0, 0.0, 10.0), k=0.35, mirror_x=True)

    bounds = (-62.0, -38.0, 146.0, 62.0, 48.0, 304.0)
    field, xs, ys, zs = sc.eval_grid(bounds, step_mm=1.05)
    # Gentle aged bone micro-relief (0.28 mm, guarantees zero decimation pinholes!)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    bone = (field > -1.8) & (field < 2.2) & (Z > 240.0) & (Z < 290.0)
    if np.any(bone):
        field[bone] += 0.28 * np.sin(0.55 * X[bone]) * np.cos(0.62 * Z[bone]) * np.sin(0.48 * Y[bone])
    skull = _grid_mesh_clean(field, bounds, edge_length=1.05, taubin_steps=2)
    return skull, ped_r


def _build_antler_side_r6(ped_r: Tuple[float, float, float], mir_sign: float) -> mf.Manifold:
    """Organic slightly asymmetric stag antler with chunky pearled coronet burr & longitudinal vascular grooves!"""
    px, py, pz = ped_r
    dz_asym = 0.0 if mir_sign > 0 else 7.5
    dx_asym = 0.0 if mir_sign > 0 else -4.0

    def _p(x, y, z):
        return (mir_sign * (x + dx_asym * max(0.0, (z - 340.0) / 200.0)), y, z + dz_asym * max(0.0, (z - 340.0) / 200.0))

    main_beam = [
        _p(px - 2.0, py, pz - 4.0),
        _p(58.0, py + 2.0, 318.0),
        _p(78.0, py + 3.0, 344.0),
        _p(107.0, py + 2.0, 380.0),
        _p(117.0, py + 0.0, 420.0),
        _p(105.0, py - 4.0, 460.0),
        _p(88.0, py - 8.0, 500.0),
        _p(72.0, py - 10.0, 536.0),
    ]
    main_rads = [18.4, 16.0, 14.8, 13.6, 12.4, 10.2, 6.6, 2.0]
    brow = [_p(56.0, py + 1.0, 316.0), _p(88.0, py - 14.0, 326.0), _p(114.0, py - 20.0, 346.0)]
    low_out = [_p(88.0, py + 3.0, 348.0), _p(138.0, py - 4.0, 376.0), _p(156.0, py - 10.0, 404.0), _p(159.0, py - 12.0, 428.0)]
    mid_out = [_p(118.0, py + 1.0, 434.0), _p(139.0, py + 6.0, 464.0), _p(136.0, py + 10.0, 496.0), _p(132.0, py + 12.0, 522.0)]
    hi_in = [_p(92.0, py - 6.0, 476.0), _p(66.0, py - 12.0, 488.0), _p(44.0, py - 14.0, 502.0)]
    mid_in = [_p(114.0, py - 2.0, 438.0), _p(96.0, py - 10.0, 462.0), _p(78.0, py - 14.0, 486.0)]

    sc = osc.OrganicSDFScene()
    sc.add_spline_tube(main_beam, main_rads, n_samples=28, k=3.2, flute_n=8, flute_amp=1.95, twist_turns=0.72 * mir_sign, burr_amp=7.4, burr_z_frac=0.04)
    sc.add_spline_tube(brow, [9.2, 6.2, 1.5], n_samples=12, k=3.0, flute_n=5, flute_amp=0.60)
    sc.add_spline_tube(low_out, [10.6, 7.4, 4.8, 1.6], n_samples=16, k=3.2, flute_n=5, flute_amp=0.68)
    sc.add_spline_tube(mid_out, [8.6, 6.2, 4.1, 1.5], n_samples=14, k=3.0, flute_n=4, flute_amp=0.55)
    sc.add_spline_tube(hi_in, [6.6, 4.5, 1.4], n_samples=12, k=2.8)
    sc.add_spline_tube(mid_in, [6.4, 4.1, 1.3], n_samples=10, k=2.6)
    x0 = 12.0 if mir_sign > 0 else -174.0
    x1 = 174.0 if mir_sign > 0 else -12.0
    return sc.build_manifold((x0, -38.0, 268.0, x1, 34.0, 556.0), edge_length=1.28, grid_step_mm=1.30, taubin_steps=2)


def build_o3_druid_staff_r6() -> mf.Manifold:
    oak = v3m.build_organic_oak_wood_shaft(0.0, 118.0, rx=20.6, ry=20.6, grain_depth_mm=1.95, n_theta=140, n_z=48, seed=53)
    gc = dg.DaggerGripCarrier(18.0, 92.0, rx_mid=21.8, ry_mid=21.8, waist_pinch=0.0)
    # Clean overlapping CRISS-CROSS diamond leather grip!
    leather = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=3.5, groove_depth_mm=1.18, strap_crown_mm=0.22, stitch_depth_mm=0.24, n_theta=148, n_z=120, z_margin_mm=0.8
    )
    shaft_rivs = [
        osc.build_analytical_dome_rivet(0.0, 21.8, zr, sy=sy, radius=2.1, height=1.75, segs=12)
        for zr in (36.0, 62.0, 82.0) for sy in (+1.0, -1.0)
    ]

    # Carved Norse/Druid diamond-braid riveted bronze ferrule cuff (replaces tin-can rib cuff!)
    cuff = _cyl_norse_braid_collar(120.0, rx=26.6, ry=26.6, half_h=28.0, n_cycles=6, ribbon_w=4.4, ribbon_thk=2.6)
    cuff_rivs = [
        osc.build_analytical_dome_rivet(29.8 * math.cos(math.radians(a)), 29.8 * math.sin(math.radians(a)), zr, sy=1.0, radius=2.3, height=1.9, segs=10)
        for zr in (98.0, 142.0) for a in (0, 60, 120, 180, 240, 300)
    ]
    arm_pts_r = [(14.0, 0.0, 142.0), (29.0, 0.0, 166.0), (49.0, 0.0, 184.0), (50.0, 0.0, 208.0)]
    cradle_r = osc.sweep_ribbed_tapered_tube(arm_pts_r, [8.6, 7.0, 5.8, 4.2], n_samples=16, n_circ=12)
    cradle_mid = dg.revolve_profile_rz([(0, 142), (20.0, 142), (16.5, 168), (11.5, 182), (0, 182)], segs=24)

    skull, ped_r = _build_real_solid_stag_skull_r6()
    antlers = dg.batch_union([_build_antler_side_r6(ped_r, +1.0), _build_antler_side_r6(ped_r, -1.0)])

    # Sleek tall razor-faceted 6-sided hexagonal quartz emerald prism (`z=334..424`!)
    crystal = dg.revolve_profile_rz(
        [(0.0, 330.0), (14.2, 352.0), (15.6, 362.0), (15.6, 398.0), (13.8, 408.0), (0.0, 428.0)], segs=6
    )

    # Organic tapering botanical vine tendrils rooted firmly into inner antler beams!
    vines = []
    vine_curves = [
        [(13.0, -4.0, 378.0), (36.0, -7.0, 378.0), (62.0, -3.0, 360.0), (92.0, 2.0, 344.0)],
        [(12.0, 4.0, 358.0), (32.0, 6.0, 354.0), (46.0, 3.0, 332.0), (56.0, 2.0, 310.0)],
        [(-13.0, 3.0, 374.0), (-36.0, 6.0, 372.0), (-64.0, 2.0, 356.0), (-94.0, 2.0, 346.0)],
        [(-12.0, -4.0, 356.0), (-34.0, -6.0, 350.0), (-48.0, -2.0, 330.0), (-58.0, 2.0, 310.0)],
    ]
    for pts in vine_curves:
        vines.append(osc.sweep_ribbed_tapered_tube(pts, [2.0, 2.8, 3.2, 4.6], n_samples=18, n_circ=10))
    # Asymmetric organic spiral root cradle hugging the hexagonal crystal facets!
    vines.append(osc.sweep_ribbed_tapered_tube(
        [(-16.2, -3.0, 358.0), (-4.0, -16.8, 372.0), (13.0, -11.0, 384.0), (16.4, 3.0, 372.0), (4.0, 16.8, 356.0), (-16.2, -3.0, 358.0)],
        [2.2, 2.4, 2.0, 2.3, 2.5, 2.2], n_samples=24, n_circ=10,
    ))

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[skull, antlers],
        analytical_metal_parts=[oak, leather, *shaft_rivs, cuff, *cuff_rivs, cradle_r, dg.mirror_x(cradle_r), cradle_mid, crystal, *vines],
    )
