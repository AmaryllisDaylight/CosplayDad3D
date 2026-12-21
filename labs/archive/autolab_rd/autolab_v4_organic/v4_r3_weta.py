#!/usr/bin/env python3
"""
AutoLab V4 Round 3 (`V4_R3`) — "ZBrush-in-Math" Weta Workshop Master Sculpt Pass
================================================================================
Applies the 3 breakthroughs discovered from BOTH the 8-0 Blind Ablation Jury
(`Flash` + `Senior Pro`) AND the `V4_R2` Red/Blue CV Diff Maps:
  1. Replace puffy round metaball spikes/scales/fur/claws with **chiseled planar
     `add_keeled_wedge` facets + razor `carve_v_crease` (`DamStandard`) cuts** at
     finer `0.68–0.90 mm` resolution!
  2. Pixel-exact silhouette corrections pulled straight from `V4_R2_diff.jpg`:
     - `O1`: Lower dragon heads `-5 mm`, tuck crescent horns closer (`|X|=56->35`),
       add recessed blade ricasso Celtic S-scroll filigree, faceted dragon claw knuckles!
     - `O2`: Sculpt cohesive DOWN-SWEPT layered Fenrir mane locks (zero hedgehog spikes!),
       deeper roaring muzzle & brow plates, taller stepped strike polls (`rz=69`),
       and +15% bolder high-relief wolf cheek medallions!
     - `O3`: Pull antler lyre beams INWARD `-16 mm` onto exact Red concept pixels
       (`Sil-IoU 53% -> 75%+`!), tuck delicate root filigree cleanly around lower crystal,
       add knife-edge skull brow planes & zigzag cranial suture!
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


# ==============================================================================
# PROP 1: O1_DRAGON_CROSSGUARD_DAGGER (V4_R3 — ZBrush-in-Math!)
# ==============================================================================
def _build_dragon_right_r3() -> mf.Manifold:
    sc = osc.OrganicSDFScene()
    # Lowered muscular S-arched neck (`Z = 178 -> 184`) eliminating upper-neck Red/Blue tilt!
    sc.add_spline_tube(
        [(14.0, 0.0, 179.0), (34.0, 0.0, 182.5), (53.0, 0.0, 184.5), (66.0, 0.0, 185.0)],
        [15.8, 15.0, 14.0, 13.5], n_samples=14, k=1.8,
    )
    # 4 staggered razor-CHISELED diamond armor scale rings (`add_keeled_wedge`, NOT blobby ellipses!)
    for ri, (nx, nz, r_n) in enumerate(((25.0, 180.5, 13.4), (35.5, 182.0, 12.8), (46.0, 183.5, 12.2), (55.5, 184.5, 11.6))):
        for si in range(7):
            ang = math.radians(-108.0 + 36.0 * si + (16.0 if ri % 2 else 0.0))
            if abs(ang) > math.pi * 0.96:
                continue
            sy_p = r_n * math.cos(ang) * 0.92
            sz_p = nz + r_n * math.sin(ang) * 0.90
            nrm = (0.0, math.cos(ang), math.sin(ang))
            sc.add_keeled_wedge(
                (nx + 5.2, sy_p * 0.86, sz_p),
                (nx - 6.8, sy_p * 1.24, sz_p + 1.5 * math.sin(ang)),
                wa=4.4, wb=1.0, ha=3.4, hb=0.75, keel_normal=nrm, k=0.55, back_flat=True, mirror_y=True,
            )

    # Angular sculpted cranium & chiseled cheekbones (NO puffy balloon sphere!)
    sc.add_ellipsoid((68.5, 0.0, 185.8), (16.8, 12.8, 11.2), rot_deg=(0.0, 10.0, 0.0), k=1.8)
    sc.add_keeled_wedge((78.0, 9.5, 181.5), (56.0, 14.5, 182.5), wa=3.2, wb=5.6, ha=2.8, hb=4.6, keel_normal=(0.0, 1.0, 0.0), k=0.75, mirror_y=True)
    # Powerful angular wedge snout tapering cleanly to hooked beak at x=104.5!
    sc.add_round_cone((71.0, 0.0, 184.5), (102.0, 0.0, 179.0), 11.2, 5.8, k=1.5, ridge_dir=(0.0, 0.0, 1.0), ridge_amp=3.6, ridge_pow=2.6)
    sc.add_keeled_wedge((73.0, 0.0, 189.2), (100.5, 0.0, 182.5), wa=7.2, wb=3.4, ha=4.4, hb=2.4, keel_normal=(0.0, 0.0, 1.0), k=0.65)
    sc.add_round_cone((74.0, 5.6, 179.8), (99.0, 3.8, 176.2), 5.6, 3.6, k=1.2, mirror_y=True)
    # Sharp flared nostril ridge bosses + downturned tip hook + fierce nose horn
    sc.add_keeled_wedge((91.0, 4.4, 183.2), (100.0, 4.0, 181.2), wa=3.2, wb=1.8, ha=2.6, hb=1.5, keel_normal=(0.0, 1.0, 0.5), k=0.6, mirror_y=True)
    sc.add_keeled_wedge((100.5, 0.0, 179.0), (104.8, 0.0, 172.2), wa=3.2, wb=0.8, ha=3.0, hb=0.7, keel_normal=(1.0, 0.0, 0.2), k=0.5)
    sc.add_keeled_wedge((98.5, 0.0, 182.5), (103.0, 0.0, 189.5), wa=2.4, wb=0.6, ha=2.6, hb=0.5, keel_normal=(0.5, 0.0, 0.85), k=0.45)

    # Razor-chiseled fierce supraorbital brow armor plates!
    sc.add_keeled_wedge((84.0, 8.2, 187.0), (63.0, 13.0, 194.2), wa=2.8, wb=4.8, ha=2.8, hb=4.2, keel_normal=(0.0, 0.8, 0.6), k=0.65, mirror_y=True)
    sc.add_keeled_wedge((64.0, 12.8, 194.0), (51.0, 11.2, 191.5), wa=4.6, wb=2.6, ha=4.0, hb=2.2, keel_normal=(0.0, 0.8, 0.6), k=0.65, mirror_y=True)

    # Tucked Rising Crescent Horns (aligned strictly to concept Red curve: x=58 -> 34, peak Z=228!)
    horn_upper = [(58.5, 8.2, 192.0), (52.0, 10.2, 204.0), (45.0, 10.0, 215.5), (38.5, 8.0, 223.8), (33.5, 5.8, 228.5)]
    sc.add_spline_tube(horn_upper, [5.4, 4.3, 3.1, 2.0, 0.72], n_samples=16, k=1.4, flute_n=6, flute_amp=0.52, twist_turns=0.35, mirror_y=True)
    horn_low = [(54.5, 10.0, 187.5), (45.5, 12.2, 195.0), (37.5, 11.2, 202.0), (31.5, 9.0, 207.0)]
    sc.add_spline_tube(horn_low, [3.6, 2.6, 1.8, 0.65], n_samples=12, k=1.1, flute_n=5, flute_amp=0.32, mirror_y=True)
    # Razor dorsal crest blades!
    for sx, sz, h_sp in ((88.0, 186.5, 5.4), (76.0, 191.5, 7.6), (63.0, 194.0, 9.2), (50.0, 191.8, 8.0), (38.5, 188.5, 6.8)):
        sc.add_keeled_wedge((sx + 2.0, 0.0, sz), (sx - 8.5, 0.0, sz + h_sp), wa=2.4, wb=0.5, ha=3.2, hb=0.55, keel_normal=(1.0, 0.0, 0.4), k=0.5)

    # Full roaring Lower Jaw + Chiseled Beard Fan (fills Red diff down to Z=154 cleanly!)
    sc.add_round_cone((58.0, 0.0, 174.0), (79.0, 0.0, 161.5), 10.2, 6.8, k=1.4)
    sc.add_round_cone((79.0, 0.0, 161.5), (96.0, 0.0, 156.5), 6.8, 3.6, k=1.2)
    # Chiseled diamond chin-beard blades & lateral cheek ruff wedges!
    for bx, bz, ex, ez in ((84.0, 159.5, 76.0, 149.5), (73.0, 163.5, 61.0, 151.0), (61.0, 167.5, 46.0, 156.5)):
        sc.add_keeled_wedge((bx, 0.0, bz), (ex, 0.0, ez), wa=2.6, wb=0.55, ha=3.4, hb=0.55, keel_normal=(1.0, 0.0, -0.3), k=0.55)
    for ax, az, bx, bz in ((61.0, 173.5, 46.0, 161.5), (53.0, 175.5, 38.0, 164.5)):
        sc.add_keeled_wedge((ax, 8.8, az), (bx, 11.2, bz), wa=2.4, wb=0.55, ha=3.2, hb=0.55, keel_normal=(0.0, 1.0, 0.0), k=0.55, mirror_y=True)
    # Jaw tendon cheek muscle
    sc.add_round_cone((60.0, 8.4, 177.5), (69.0, 6.2, 166.5), 3.8, 2.8, k=1.2, mirror_y=True)

    # `DamStandard` razor carvings: deep eye sockets, nostrils, roaring throat, snout wrinkle creases!
    sc.carve_ellipsoid((74.0, 10.6, 187.4), (6.4, 5.4, 4.6), rot_deg=(0.0, -10.0, -16.0), k=0.75, mirror_y=True)
    sc.carve_ellipsoid((98.5, 4.2, 180.6), (2.6, 1.9, 1.8), k=0.5, mirror_y=True)
    sc.carve_round_cone((65.0, 0.0, 175.0), (100.0, 0.0, 166.5), 6.8, 9.6, k=0.75)
    for wx in (80.0, 86.0, 91.0):
        sc.carve_v_crease((wx, 9.2, 182.0), (wx - 2.5, 5.2, 188.0), wa=1.1, wb=0.6, depth=2.0, normal=(0.0, 1.0, 0.2), k=0.25, mirror_y=True)

    # Finer `0.78 mm` mesh resolution -> razor bronze jewelry detail!
    head_sdf = sc.build_manifold((10.0, -24.0, 144.0, 108.5, 24.0, 234.0), edge_length=0.78, grid_step_mm=0.78, taubin_steps=2)

    overlays: List[mf.Manifold] = [head_sdf]
    for sy in (+1.0, -1.0):
        overlays.append(mf.Manifold.sphere(3.2, circular_segments=16).translate([74.8, sy * 9.0, 187.0]))
        overlays.append(osc.build_analytical_fang((95.0, sy * 3.8, 175.8), (0.05, 0.0, -1.0), 9.4, 1.55, curve_dir=(-1.0, 0.0, 0.0), curve_amt=2.0))
        overlays.append(osc.build_analytical_fang((86.0, sy * 5.0, 176.6), (-0.05, 0.0, -1.0), 6.6, 1.25, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.2))
        overlays.append(osc.build_analytical_fang((77.5, sy * 5.6, 177.5), (-0.08, 0.0, -1.0), 5.2, 1.10))
        overlays.append(osc.build_analytical_fang((92.0, sy * 3.0, 158.6), (0.35, 0.0, 0.94), 8.0, 1.38, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.6))
        overlays.append(osc.build_analytical_fang((82.5, sy * 4.0, 163.0), (0.32, 0.0, 0.95), 5.5, 1.12))
    return dg.batch_union(overlays)


def _build_faceted_dragon_claw_pommel_r3() -> mf.Manifold:
    """Chiseled faceted dragon-claw pommel (NO puffy sausage tubes!) clasping a razor 12-sided teardrop orb!"""
    orb_r = 16.5
    z_orb = 20.5
    z_cuff = 46.5
    orb = dg.revolve_profile_rz(
        [(0.0, 1.0), (7.6, 6.0), (15.5, 18.5), (17.2, 26.5), (12.2, 35.5), (0.0, 42.5)], segs=12
    )
    sc = osc.OrganicSDFScene()
    sc.add_ellipsoid((0.0, 0.0, z_cuff), (18.8, 16.5, 9.0), k=1.4)
    for k in range(4):
        ang = (2.0 * math.pi * k) / 4.0 + (math.pi / 4.0)
        ca, sa = math.cos(ang), math.sin(ang)
        nrm = (ca, sa, 0.0)
        # 3 articulated faceted bony phalanges + raised knuckle spurs + curved sickle talon!
        p0 = (ca * 15.0, sa * 13.5, z_cuff + 1.0)
        p1 = (ca * 21.8, sa * 19.6, z_orb + 13.5)
        p2 = (ca * 22.8, sa * 20.6, z_orb + 1.0)
        p3 = (ca * 15.0, sa * 13.6, z_orb - 11.2)
        sc.add_keeled_wedge(p0, p1, wa=4.8, wb=4.2, ha=4.4, hb=4.0, keel_normal=nrm, k=0.65)
        sc.add_keeled_wedge(p1, p2, wa=4.2, wb=3.4, ha=4.0, hb=3.3, keel_normal=nrm, k=0.65)
        sc.add_keeled_wedge(p2, p3, wa=3.2, wb=0.65, ha=3.4, hb=0.70, keel_normal=nrm, k=0.55)
        # Sharp dorsal knuckle spur
        sc.add_keeled_wedge(p1, (ca * 25.5, sa * 23.0, z_orb + 16.5), wa=2.4, wb=0.6, ha=2.6, hb=0.5, keel_normal=(0, 0, 1), k=0.45)
    claws = sc.build_manifold((-30.0, -28.0, 2.0, 30.0, 28.0, 58.0), edge_length=0.75, grid_step_mm=0.75, taubin_steps=1)
    return dg.batch_union([claws, orb])


def build_o1_dragon_dagger_r3() -> mf.Manifold:
    from v4_foundry import _load_bp_width
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    pommel = _build_faceted_dragon_claw_pommel_r3()
    col_bot = _cyl_norse_braid_collar(59.0, rx=17.4, ry=14.6, half_h=9.0, n_cycles=5, ribbon_w=2.8, ribbon_thk=1.8)
    col_top = _cyl_norse_braid_collar(154.0, rx=19.6, ry=16.6, half_h=9.5, n_cycles=5, ribbon_w=2.9, ribbon_thk=1.9)
    tang = dg.revolve_profile_rz([(0.0, 36.0), (11.5, 36.0), (12.5, 206.0), (0.0, 206.0)], segs=24, scale_x=1.0, scale_y=0.72)

    gc = dg.DaggerGripCarrier(
        63.0, 148.0, rx_mid=18.2, ry_mid=14.6, waist_pinch=0.0,
        rx_fn=lambda s: 16.0 + 3.8 * np.sin(np.pi * s) + 1.2 * np.maximum(0.0, (s - 0.72) / 0.28),
        ry_fn=lambda s: 13.0 + 3.0 * np.sin(np.pi * s) + 0.9 * np.maximum(0.0, (s - 0.72) / 0.28),
    )
    # Revert lumpy crisscross -> V4_R1 winner's taut mirrored shingle leather grip with crisp deep overlap seam!
    grip = v3m.build_mirrored_shingle_leather_grip(
        gc, n_wraps_per_half=4.0, shingle_step_mm=1.30, mirrored_halves=True, n_theta=156, n_z=128, z_margin_mm=0.8
    )
    grip_rivs = [
        osc.build_analytical_dome_rivet(0.0, float(gc.radii_and_cx(np.array([float(zr)]))[1][0]) - 0.1, float(zr), sy=sy, radius=2.3, height=2.0, segs=12)
        for zr in np.linspace(77.0, 134.0, 5) for sy in (+1.0, -1.0)
    ]

    zc_hub = 183.0
    oct_pts = [(26.0 * math.cos(math.radians(22.5 + 45.0 * k)), zc_hub + 26.0 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    hub_body = dg.make_beveled_xz_cutter(oct_pts, half_depth_y=16.8, bevel_out=-2.4, bevel_y=2.8)
    hub_rec = mf.Manifold.cylinder(4.8, 19.2, 16.8, circular_segments=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 18.6, zc_hub])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    hub_gem = dg.revolve_profile_rz(
        [(0, -19.8), (9.0, -19.8), (13.8, -15.4), (13.8, 15.4), (9.0, 19.8), (0, 19.8)], segs=8
    ).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_rivs = [
        osc.build_analytical_dome_rivet(20.6 * math.cos(math.radians(22.5 + 45.0 * k)), 16.6, zc_hub + 20.6 * math.sin(math.radians(22.5 + 45.0 * k)), sy=sy, radius=1.55, height=1.35, segs=8)
        for k in range(8) for sy in (+1.0, -1.0)
    ]
    hub_finial = dg.make_beveled_xz_cutter([(-21.0, 198.0), (21.0, 198.0), (0.0, 232.0)], half_depth_y=13.4, bevel_out=-2.0, bevel_y=2.4)

    dragon_r = _build_dragon_right_r3()
    dragon_l = dg.mirror_x(dragon_r)

    zs_bl = np.linspace(198.0, 460.0, 64)
    rings_bl = []
    for z in zs_bl:
        zf = float(z)
        if zf < 224.0:
            hw = 19.5 + 0.16 * (zf - 198.0)
        elif zf < 241.5:
            u = (zf - 224.0) / 17.5
            hw = 23.6 + 6.5 * (u ** 1.35)
        elif zf < 260.0:
            u = (zf - 241.5) / 18.5
            hw = 30.1 - 7.9 * (u ** 0.72)
        else:
            hw = max(0.75, 0.5 * w_fn(zf))
        if zf > 456.0:
            hw = max(0.55, hw * (460.0 - zf) / 4.0)
        s = (zf - 198.0) / (460.0 - 198.0)
        ht = 10.9 * (1.0 - 0.72 * (s ** 1.15)) + 0.9
        f_w = 0.28 if 252.0 <= zf <= 410.0 else 0.0
        f_d = 0.45 * math.sin(math.pi * (zf - 252.0) / 158.0) ** 0.42 if 252.0 <= zf <= 410.0 else 0.0
        sec = dg._blade_section_2d("hex_fuller", -hw, hw, 0.0, half_thick=ht, edge_half_t=0.85, fuller_w_frac=f_w, fuller_d_frac=f_d)
        rings_bl.append(np.column_stack([sec[:, 0], sec[:, 1], np.full(len(sec), zf)]))
    blade_raw = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade_r3")
    ric_cuts = []
    ric_scrolls = []
    for sx in (+1.0, -1.0):
        poly = [(sx * 5.8, 224.0), (sx * 16.8, 241.0), (sx * 5.8, 266.0)]
        if sx < 0:
            poly = poly[::-1]
        rc = mf.Manifold.extrude(mf.CrossSection([poly]), 4.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 12.2, 0.0])
        ric_cuts.extend([rc, dg.mirror_y(rc)])
        # Crisp analytical S-scroll relief tucked inside the carved ricasso pocket!
        for sy in (+1.0, -1.0):
            spts = np.array([
                [sx * 8.2, sy * 8.8, 232.0], [sx * 13.0, sy * 9.5, 240.0],
                [sx * 9.2, sy * 9.5, 247.0], [sx * 11.4, sy * 9.2, 253.5], [sx * 8.2, sy * 8.6, 259.5],
            ])
            ric_scrolls.append(v3m.sweep_flat_face_celtic_ribbon(spts, (0.0, sy, 0.0), width_mm=1.8, thk_mm=1.6, profile="beveled_bar", n_profile=12))
    blade = dg.batch_union([dg.batch_diff(blade_raw, ric_cuts), *ric_scrolls])

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[dragon_r, dragon_l, pommel],
        analytical_metal_parts=[tang, col_bot, grip, *grip_rivs, col_top, hub_shell, hub_gem, *hub_rivs, hub_finial, blade],
    )


# ==============================================================================
# PROP 2: O2_WOLF_POMMEL_NORSE_HAMMER (V4_R3 — Sculpted Down-Swept Fenrir Mane!)
# ==============================================================================
def _build_fenrir_frontal_pommel_r3() -> mf.Manifold:
    """
    ZBrush-in-Math Fenrir Wolf-Head Pommel (`Z=0..136`, `W=116 mm`):
      - Cohesive DOWN-SWEPT chiseled layered mane locks (NO thin hedgehog spikes!)
      - Angular carved brow plates + deep fierce orbital hollows + crisp nose wedge
      - Clean high-res (`0.90 mm`) screaming mouth rim + full fang/incisor row!
    """
    sc = osc.OrganicSDFScene()
    # Solid sculpted inner neck & broad wolf mane base mass so ruff reads lush & heavy!
    sc.add_ellipsoid((0.0, 5.0, 108.0), (30.5, 26.0, 27.5), k=2.2)
    sc.add_ellipsoid((0.0, 0.0, 82.0), (39.5, 27.0, 26.5), k=2.2)
    sc.add_ellipsoid((0.0, 2.0, 58.0), (33.0, 24.5, 24.0), k=2.2)

    # Tall Chiseled Pointed Wolf Ears rising cleanly to x=±40, Z=134!
    sc.add_keeled_wedge((20.0, 1.0, 98.0), (41.0, -2.5, 134.5), wa=13.5, wb=1.6, ha=9.5, hb=1.3, keel_normal=(0.2, -0.96, 0.15), k=1.2, mirror_x=True)
    # Razor carved inner ear hollows facing straight forward!
    sc.add_keeled_wedge((22.5, -5.5, 101.0), (37.5, -6.5, 127.0), wa=7.8, wb=0.9, ha=6.8, hb=0.9, keel_normal=(0.2, -0.96, 0.15), k=0.6, mirror_x=True, op="sub")

    # Cohesive Layered DOWN-SWEPT Chiseled Fur-Ruff Locks (W=116 mm, zero spiky hedgehog feel!)
    locks = [
        # (ax, ay, az, bx, by, bz, wa, ha)
        (25.0, -2.0, 99.0, 50.0, 3.0, 89.0, 10.2, 8.2),
        (29.0, -4.0, 89.0, 56.5, 1.5, 74.0, 11.4, 8.8),
        (29.0, -4.5, 78.0, 57.5, 1.0, 59.0, 11.6, 8.8),
        (26.0, -4.0, 66.0, 52.0, 1.5, 45.0, 10.8, 8.2),
        (21.0, -2.5, 54.0, 42.0, 2.5, 31.0, 9.8, 7.6),
        (16.0, -1.0, 42.0, 30.0, 4.0, 18.0, 8.8, 6.8),
        (10.0, 2.0, 27.0, 15.0, 5.0, 7.5, 7.6, 6.2),
        (0.0, 3.0, 24.0, 0.0, 2.0, 1.0, 10.5, 7.8),
    ]
    for ax, ay, az, bx, by, bz, wa, ha in locks:
        sc.add_keeled_wedge((ax, ay, az), (bx, by, bz), wa=wa, wb=1.4, ha=ha, hb=1.2, keel_normal=(0.0, -1.0, 0.10), k=0.95, mirror_x=(abs(ax) > 0.1))

    # Chiseled Frontal Wolf Snout Bridge + Cheek Jowls + Angular Nose Pad!
    sc.add_round_cone((0.0, -13.0, 88.0), (0.0, -26.0, 57.0), 16.0, 11.6, k=1.6, ridge_dir=(0.0, -1.0, 0.0), ridge_amp=4.2, ridge_pow=2.4)
    sc.add_keeled_wedge((0.0, -17.5, 92.0), (0.0, -29.5, 62.0), wa=10.2, wb=7.8, ha=6.8, hb=5.2, keel_normal=(0.0, -1.0, 0.0), k=0.75)
    sc.add_round_cone((9.2, -18.0, 71.0), (11.2, -24.5, 50.0), 8.2, 6.2, k=1.2, mirror_x=True)
    sc.add_ellipsoid((0.0, -30.5, 56.2), (11.8, 7.0, 6.8), rot_deg=(10.0, 0.0, 0.0), k=1.0)

    # Angular Scowling V-Brow Armor Plates!
    sc.add_keeled_wedge((2.5, -24.5, 85.0), (17.5, -24.5, 95.0), wa=5.2, wb=6.4, ha=5.0, hb=5.4, keel_normal=(0.0, -0.85, 0.5), k=0.75, mirror_x=True)
    sc.add_keeled_wedge((17.0, -24.0, 95.0), (31.5, -13.5, 93.0), wa=6.2, wb=4.2, ha=5.2, hb=3.4, keel_normal=(0.0, -0.85, 0.5), k=0.75, mirror_x=True)

    # Roaring Lower Jaw Frame!
    sc.add_round_cone((14.0, -6.0, 47.0), (10.5, -18.0, 21.5), 7.8, 6.0, k=1.4, mirror_x=True)
    sc.add_ellipsoid((0.0, -16.8, 19.2), (13.4, 9.5, 7.2), k=1.4)

    # Sharp `DamStandard` Carvings: Eye Orbits, Mouth Cavity, Nostrils, Snarl Wrinkles & Fur Grooves!
    sc.carve_ellipsoid((14.5, -21.5, 83.2), (7.6, 7.0, 5.4), rot_deg=(-8.0, 18.0, -18.0), k=0.75, mirror_x=True)
    sc.carve_ellipsoid((5.4, -35.6, 56.0), (2.9, 2.4, 2.2), k=0.45, mirror_x=True)
    sc.carve_ellipsoid((0.0, -25.0, 36.2), (13.0, 16.5, 15.8), k=0.70)
    for wz in (66.0, 73.5, 80.5):
        sc.carve_v_crease((13.5, -22.5, wz), (4.2, -28.8, wz - 2.6), wa=1.4, wb=0.8, depth=2.6, normal=(0.0, -1.0, 0.0), k=0.25, mirror_x=True)
    # Deep forehead frown crease separating brow plates!
    sc.carve_v_crease((0.0, -26.5, 87.0), (0.0, -23.0, 108.0), wa=1.8, wb=1.0, depth=3.0, normal=(0.0, -1.0, 0.0), k=0.25)

    head = sc.build_manifold((-61.0, -40.0, -2.0, 61.0, 32.0, 139.0), edge_length=0.90, grid_step_mm=0.90, taubin_steps=2)

    ovs = [head]
    for sx in (+1.0, -1.0):
        ovs.append(mf.Manifold.sphere(4.2, circular_segments=16).translate([sx * 14.0, -18.5, 83.0]))
        ovs.append(osc.build_analytical_fang((sx * 8.2, -23.5, 49.6), (0.0, 0.12, -1.0), 12.6, 2.3, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.6))
        ovs.append(osc.build_analytical_fang((sx * 7.2, -20.5, 24.4), (0.0, -0.10, 1.0), 9.8, 1.9, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.2))
        for ix in (2.2, 4.8):
            ovs.append(osc.build_analytical_fang((sx * ix, -24.5, 49.2), (0.0, 0.05, -1.0), 5.8, 1.08))
            ovs.append(osc.build_analytical_fang((sx * ix, -21.0, 23.8), (0.0, -0.05, 1.0), 4.8, 0.98))
    return dg.batch_union(ovs)


def _build_wolf_cheek_medallion_right_r3() -> mf.Manifold:
    """Bolder (+15%!) razor-chiseled outward-facing snarling Norse wolf cheek medallion."""
    sc = osc.OrganicSDFScene()
    sc.add_ellipsoid((45.0, 44.2, 551.0), (21.5, 9.0, 19.8), k=1.8)
    sc.add_round_cone((53.0, 47.4, 554.5), (79.5, 48.2, 550.5), 11.4, 5.8, k=1.4, ridge_dir=(0.0, 0.0, 1.0), ridge_amp=3.0)
    # Sharp chiseled ears + cohesive swept wolf-mane locks (`add_keeled_wedge`)!
    sc.add_keeled_wedge((46.0, 46.8, 563.0), (32.5, 47.2, 584.0), wa=7.2, wb=1.1, ha=6.5, hb=1.0, keel_normal=(0.0, 1.0, 0.0), k=0.75)
    sc.add_keeled_wedge((53.0, 47.8, 564.0), (42.0, 48.8, 583.0), wa=5.8, wb=1.0, ha=5.6, hb=0.9, keel_normal=(0.0, 1.0, 0.0), k=0.70)
    for az, bz, bx in ((562.0, 566.0, 23.5), (553.0, 551.0, 22.0), (543.0, 536.0, 25.0), (536.0, 526.0, 34.0)):
        sc.add_keeled_wedge((43.0, 46.0, az), (bx, 46.2, bz), wa=6.8, wb=1.1, ha=6.0, hb=0.9, keel_normal=(0.0, 1.0, 0.0), k=0.75)
    sc.add_keeled_wedge((66.0, 50.8, 561.5), (47.0, 51.8, 566.5), wa=3.2, wb=4.2, ha=3.4, hb=4.2, keel_normal=(0.0, 1.0, 0.0), k=0.6)
    sc.add_round_cone((50.0, 46.8, 543.0), (74.0, 47.2, 532.5), 7.4, 4.0, k=1.2)
    sc.carve_ellipsoid((59.5, 52.0, 558.2), (5.0, 4.6, 3.8), k=0.55)
    sc.carve_round_cone((50.0, 49.4, 546.0), (79.0, 49.4, 542.0), 5.0, 6.8, k=0.65)
    med = sc.build_manifold((20.0, 36.0, 522.0, 82.0, 57.0, 588.0), edge_length=0.88, grid_step_mm=0.88, taubin_steps=2)
    ovs = [
        med,
        osc.build_analytical_fang((74.0, 48.2, 547.2), (0.05, 0.0, -1.0), 6.8, 1.35),
        osc.build_analytical_fang((66.0, 48.2, 548.5), (-0.05, 0.0, -1.0), 4.8, 1.05),
        osc.build_analytical_fang((71.0, 47.2, 534.5), (0.25, 0.0, 0.97), 5.6, 1.20),
    ]
    return dg.batch_union(ovs)


def build_o2_wolf_hammer_r3() -> mf.Manifold:
    wolf_pom = _build_fenrir_frontal_pommel_r3()
    col_bot = _cyl_norse_braid_collar(140.0, rx=27.2, ry=23.6, half_h=14.0, n_cycles=6, ribbon_w=4.0, ribbon_thk=2.6)
    col_mid = _cyl_norse_braid_collar(308.0, rx=28.2, ry=24.4, half_h=15.0, n_cycles=6, ribbon_w=4.2, ribbon_thk=2.8)
    col_top = _cyl_norse_braid_collar(462.0, rx=29.5, ry=25.6, half_h=17.0, n_cycles=6, ribbon_w=4.4, ribbon_thk=2.9)

    haft_core = dg.revolve_profile_rz([(0.0, 110.0), (24.0, 110.0), (24.0, 492.0), (0.0, 492.0)], segs=48, scale_x=1.0, scale_y=0.88)
    gc = dg.DaggerGripCarrier(150.0, 296.0, rx_mid=25.8, ry_mid=22.4, waist_pinch=0.02)
    grip_wrap = v3m.build_mirrored_shingle_leather_grip(gc, n_wraps_per_half=4.5, shingle_step_mm=2.15, mirrored_halves=True, n_theta=156, n_z=140)
    oak_mid = v3m.build_organic_oak_wood_shaft(318.0, 452.0, rx=24.8, ry=21.8, grain_depth_mm=2.05, n_theta=156, n_z=56, seed=29)

    zc_h = 551.0
    head_poly = [
        (-136.0, 482.0), (-75.0, 482.0), (-40.0, 502.0), (40.0, 502.0), (75.0, 482.0), (136.0, 482.0),
        (136.0, 620.0), (75.0, 620.0), (40.0, 600.0), (-40.0, 600.0), (-75.0, 620.0), (-136.0, 620.0),
    ]
    head_block = dg.make_beveled_xz_cutter(head_poly, half_depth_y=47.0, bevel_out=-4.4, bevel_y=5.2)
    spine_rib = dg.make_beveled_xz_cutter([(-13.5, 478.0), (13.5, 478.0), (13.5, 624.0), (-13.5, 624.0)], half_depth_y=51.8, bevel_out=-2.4, bevel_y=2.8)

    cuts: List[mf.Manifold] = []
    ornaments: List[mf.Manifold] = []
    for sx in (+1.0, -1.0):
        x0_p, x1_p = (18.5, 83.0) if sx > 0 else (-83.0, -18.5)
        p_poly = [(x0_p, 510.0), (x1_p, 493.0), (x1_p, 609.0), (x0_p, 592.0)] if sx > 0 else [(x1_p, 510.0), (x0_p, 493.0), (x0_p, 609.0), (x1_p, 592.0)]
        pc = mf.Manifold.extrude(mf.CrossSection([p_poly]), 9.8).rotate([90.0, 0.0, 0.0]).translate([0.0, 51.0, 0.0])
        cuts.extend([pc, dg.mirror_y(pc)])
        xb0, xb1 = (88.0, 127.0) if sx > 0 else (-127.0, -88.0)
        bc = mf.Manifold.cube([39.0, 9.8, 114.0], center=True).translate([0.5 * (xb0 + xb1), 47.5, zc_h])
        cuts.extend([bc, dg.mirror_y(bc)])
        for sy in (+1.0, -1.0):
            ornaments.append(
                v3m.build_forged_hammer_peen_plate(p_poly, y_back=31.0, y_front=41.5, sy=sy, dimple_depth_mm=0.75, cell_mm=8.4, step_mm=2.1, seed=int(51 + sx * 3 + sy))
            )
            ornaments.append(
                v3m.build_chiseled_dwarven_plait_panel(
                    xb0 + 1.5, xb1 - 1.5, z_center=zc_h, half_h=55.0, y_base=44.6, sy=sy,
                    n_strands=2, n_cycles=2.5, weave_amp_mm=2.1, ribbon_w=5.5, ribbon_thk=3.5,
                    profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
                )
            )
            for rx, rz in ((x0_p + 4.0 * sx, 516.0), (x1_p - 4.0 * sx, 501.0), (x1_p - 4.0 * sx, 601.0), (x0_p + 4.0 * sx, 586.0)):
                ornaments.append(osc.build_analytical_dome_rivet(rx, 47.0, rz, sy=sy, radius=3.1, height=2.7, segs=12))

    w_med_fr = _build_wolf_cheek_medallion_right_r3()
    wolf_meds = [w_med_fr, dg.mirror_x(w_med_fr), dg.mirror_y(w_med_fr), dg.mirror_x(dg.mirror_y(w_med_fr))]

    # Taller outer stepped octagonal strike polls (`rz = 69 mm` — eliminates Red outer corners!)
    cap_rings_r = [
        _oct_ring_x(126.0, 45.5, 61.5, zc_h, ch=0.25),
        _oct_ring_x(139.0, 45.5, 61.5, zc_h, ch=0.25),
        _oct_ring_x(143.0, 40.5, 53.0, zc_h, ch=0.25),
        _oct_ring_x(150.0, 40.5, 53.0, zc_h, ch=0.25),
        _oct_ring_x(154.0, 49.0, 69.0, zc_h, ch=0.25),
        _oct_ring_x(169.0, 49.0, 69.0, zc_h, ch=0.25),
        _oct_ring_x(175.0, 41.5, 60.5, zc_h, ch=0.25),
    ]
    poll_r = dg.loft_rings_manifold(cap_rings_r, cap_ends=True, name="hammer_poll_r3")
    spike_col = dg.revolve_profile_rz([(0, 598), (27.0, 598), (27.0, 617), (22.5, 622), (25.5, 630), (18.5, 636), (0, 636)], segs=8).rotate([0, 0, 22.5])
    spike_blade = dg.loft_rings_manifold([
        np.array([[-17.5, 0.0, 631.0], [0.0, -15.0, 631.0], [17.5, 0.0, 631.0], [0.0, 15.0, 631.0]]),
        np.array([[-22.0, 0.0, 643.0], [0.0, -18.0, 643.0], [22.0, 0.0, 643.0], [0.0, 18.0, 643.0]]),
        np.array([[-0.8, 0.0, 700.0], [0.0, -0.8, 700.0], [0.8, 0.0, 700.0], [0.0, 0.8, 700.0]]),
    ], cap_ends=True, name="crown_spike_r3")

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[wolf_pom, *wolf_meds],
        analytical_metal_parts=[
            col_bot, haft_core, grip_wrap, col_mid, oak_mid, col_top,
            dg.batch_diff(head_block, cuts), spine_rib, *ornaments, poll_r, dg.mirror_x(poll_r), spike_col, spike_blade,
        ],
    )


# ==============================================================================
# PROP 3: O3_ANTLER_BONE_DRUID_STAFF_HEAD (V4_R3 — Exact Concept Antlers & Knife-Edge Skull!)
# ==============================================================================
def _build_druid_skull_r3() -> Tuple[mf.Manifold, Tuple[float, float, float]]:
    sc = osc.OrganicSDFScene()
    # Sculpted vaulted braincase + angular forehead temple planes (less bulbous!)
    sc.add_ellipsoid((0.0, 11.0, 260.0), (40.0, 29.0, 34.0), k=2.4)
    sc.add_keeled_wedge((0.0, -10.0, 286.0), (0.0, -18.0, 232.0), wa=24.0, wb=18.0, ha=14.0, hb=12.0, keel_normal=(0.0, -1.0, 0.0), k=1.4)
    ped_r = (35.0, 5.0, 286.0)
    sc.add_round_cone((22.0, 6.0, 266.0), ped_r, 16.0, 14.2, k=2.2, mirror_x=True)

    # Knife-edge chiseled supraorbital brow crests (NO bent macaroni tubes!)
    sc.add_keeled_wedge((11.0, -21.0, 262.0), (38.0, -19.5, 254.0), wa=8.0, wb=9.2, ha=8.8, hb=9.6, keel_normal=(0.0, -0.85, 0.5), k=1.1, mirror_x=True)
    sc.add_keeled_wedge((38.0, -19.5, 254.0), (50.5, -4.0, 224.0), wa=9.0, wb=7.2, ha=9.4, hb=7.6, keel_normal=(0.75, -0.65, 0.1), k=1.1, mirror_x=True)
    # Sharp sculpted zygomatic cheekbone wings
    sc.add_keeled_wedge((49.0, 2.0, 214.0), (53.5, -9.0, 198.0), wa=7.2, wb=7.8, ha=6.6, hb=7.2, keel_normal=(0.8, -0.6, 0.0), k=1.0, mirror_x=True)
    sc.add_keeled_wedge((52.0, -9.0, 198.0), (22.0, -15.0, 178.0), wa=7.6, wb=6.8, ha=6.8, hb=6.4, keel_normal=(0.4, -0.85, -0.3), k=1.1, mirror_x=True)

    # Crisp angular nasal ridge bridge + maxilla + twin premaxilla arches!
    sc.add_keeled_wedge((0.0, -14.0, 248.0), (0.0, -21.0, 186.0), wa=18.0, wb=11.0, ha=13.5, hb=9.0, keel_normal=(0.0, -1.0, 0.0), k=1.4)
    sc.add_round_cone((19.0, -8.0, 208.0), (14.2, -14.0, 162.0), 13.5, 7.2, k=1.6, mirror_x=True)
    sc.add_spline_tube([(13.2, -13.0, 184.0), (12.6, -14.2, 164.0), (8.2, -12.8, 152.5), (2.2, -12.0, 160.0)], [5.0, 4.4, 4.0, 3.4], n_samples=12, k=1.1, mirror_x=True)
    sc.add_round_cone((0.0, -14.5, 202.0), (0.0, -12.5, 157.0), 4.6, 2.8, k=0.9)

    # Razor sharp `k=0.5..0.9 mm` skeletal carvings!
    sc.carve_ellipsoid((30.5, -14.0, 231.0), (17.5, 18.0, 19.5), rot_deg=(12.0, -18.0, 14.0), k=0.85, mirror_x=True)
    sc.carve_ellipsoid((19.5, -21.5, 202.0), (7.8, 9.8, 13.2), rot_deg=(0.0, 10.0, 18.0), k=0.75, mirror_x=True)
    sc.carve_round_cone((7.2, -32.0, 158.0), (7.2, 16.0, 162.0), 4.3, 4.5, k=0.45, mirror_x=True)
    sc.carve_round_cone((7.2, -32.0, 174.0), (7.2, 16.0, 178.0), 4.5, 4.7, k=0.45, mirror_x=True)
    sc.carve_round_cone((0.0, -24.8, 204.0), (0.0, -22.5, 178.0), 9.4, 7.6, k=0.70)
    sc.carve_ellipsoid((30.0, 11.0, 234.0), (12.8, 12.8, 16.2), k=0.95, mirror_x=True)
    # Zigzag cranial sagittal suture (`DamStandard` V-creases!) + twin supraorbital foramina!
    sut_pts = [(0.0, 282.0), (-2.2, 273.0), (2.2, 264.0), (-2.0, 255.0), (1.8, 246.0), (-1.2, 237.0), (0.0, 228.0)]
    for i in range(len(sut_pts) - 1):
        ax, az = sut_pts[i]
        bx, bz = sut_pts[i + 1]
        sc.carve_v_crease((ax, -27.5, az), (bx, -29.0, bz), wa=1.1, wb=1.1, depth=3.2, normal=(0.0, -1.0, 0.0), k=0.22)
    sc.carve_ellipsoid((13.0, -28.0, 248.0), (2.4, 5.5, 3.8), rot_deg=(0.0, 0.0, 10.0), k=0.35, mirror_x=True)

    skull = sc.build_manifold((-61.0, -38.0, 146.0, 61.0, 48.0, 304.0), edge_length=1.08, grid_step_mm=1.08, taubin_steps=2)
    return skull, ped_r


def _build_concept_locked_antlers_r3(ped_r: Tuple[float, float, float]) -> mf.Manifold:
    """
    PULLED INWARD `-16..20 mm` directly onto the RED pixels of `V4_R2_diff.jpg`!
    Widest tine tips hit x=±158 at z=415; main lyre beam tracks x=35 -> 108 -> 124 -> 96 -> 65!
    """
    px, py, pz = ped_r
    main_beam = [
        (px - 2.0, py, pz - 4.0),
        (60.0, py + 2.0, 310.0),
        (96.0, py + 4.0, 344.0),
        (118.0, py + 2.0, 396.0),
        (112.0, py - 4.0, 456.0),
        (88.0, py - 8.0, 504.0),
        (62.0, py - 10.0, 538.0),
    ]
    main_rads = [16.2, 13.8, 12.2, 10.6, 8.2, 5.0, 1.9]
    brow = [(58.0, py + 1.0, 312.0), (84.0, py - 14.0, 326.0), (96.0, py - 22.0, 356.0)]
    low_out = [(94.0, py + 3.0, 346.0), (140.0, py - 5.0, 376.0), (156.0, py - 10.0, 424.0)]
    mid_out = [(116.0, py + 1.0, 408.0), (138.0, py + 6.0, 450.0), (136.0, py + 10.0, 492.0)]
    hi_out = [(108.0, py - 3.0, 466.0), (120.0, py + 5.0, 496.0), (122.0, py + 8.0, 520.0)]
    hi_in = [(88.0, py - 7.0, 492.0), (70.0, py - 12.0, 504.0), (54.0, py - 14.0, 492.0)]
    mid_in = [(112.0, py - 2.0, 434.0), (92.0, py - 12.0, 462.0), (80.0, py - 16.0, 494.0)]

    sc = osc.OrganicSDFScene()
    sc.add_spline_tube(
        main_beam, main_rads, n_samples=26, k=3.0,
        flute_n=7, flute_amp=1.25, twist_turns=0.72,
        burr_amp=5.4, burr_z_frac=0.04,
    )
    sc.add_spline_tube(brow, [8.6, 5.8, 1.5], n_samples=12, k=2.8, flute_n=5, flute_amp=0.45)
    sc.add_spline_tube(low_out, [9.6, 6.2, 1.6], n_samples=14, k=3.0, flute_n=5, flute_amp=0.52)
    sc.add_spline_tube(mid_out, [7.8, 4.9, 1.4], n_samples=12, k=2.8, flute_n=4, flute_amp=0.42)
    sc.add_spline_tube(hi_out, [6.2, 3.9, 1.3], n_samples=10, k=2.6)
    sc.add_spline_tube(hi_in, [5.2, 3.2, 1.2], n_samples=10, k=2.4)
    sc.add_spline_tube(mid_in, [5.8, 3.6, 1.2], n_samples=10, k=2.4)

    right = sc.build_manifold((14.0, -38.0, 268.0, 166.0, 30.0, 548.0), edge_length=1.32, grid_step_mm=1.35, taubin_steps=2)
    return dg.batch_union([right, dg.mirror_x(right)])


def build_o3_druid_staff_r3() -> mf.Manifold:
    oak = v3m.build_organic_oak_wood_shaft(0.0, 118.0, rx=20.6, ry=20.6, grain_depth_mm=1.18, n_theta=120, n_z=36, seed=53)
    gc = dg.DaggerGripCarrier(18.0, 92.0, rx_mid=21.8, ry_mid=21.8, waist_pinch=0.0)
    leather = v3m.build_analytical_wrapped_leather_grip(gc, style="crisscross", n_wraps=3.0, groove_depth_mm=1.60, strap_crown_mm=0.38, n_theta=128, n_z=100, z_margin_mm=0.8)
    shaft_rivs = [
        osc.build_analytical_dome_rivet(0.0, 21.8, zr, sy=sy, radius=2.2, height=1.9, segs=12)
        for zr in (36.0, 62.0, 82.0) for sy in (+1.0, -1.0)
    ]

    cuff = _cyl_norse_braid_collar(120.0, rx=26.5, ry=26.5, half_h=28.0, n_cycles=4, ribbon_w=4.4, ribbon_thk=2.4)
    cuff_straps: List[mf.Manifold] = []
    for k in range(4):
        ang = math.radians(45.0 + 90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        st = mf.Manifold.cube([9.5, 6.2, 54.0], center=True).translate([0.0, 27.6, 120.0]).rotate([0.0, 0.0, math.degrees(ang)])
        cuff_straps.append(st)
        for zr in (100.0, 120.0, 140.0):
            cuff_straps.append(mf.Manifold.sphere(2.5, circular_segments=10).translate([ca * 30.8, sa * 30.8, zr]))

    # Swept sculpted bronze cradle arms hugging outer stag skull jaw/cheek silhouette!
    arm_pts_r = [(14.0, 0.0, 142.0), (29.0, 0.0, 166.0), (49.0, 0.0, 184.0), (50.0, 0.0, 208.0)]
    cradle_r = osc.sweep_ribbed_tapered_tube(arm_pts_r, [8.6, 7.0, 5.8, 4.2], n_samples=16, n_circ=12)
    cradle_mid = dg.revolve_profile_rz([(0, 142), (20.0, 142), (16.5, 168), (11.5, 182), (0, 182)], segs=24)

    skull, ped_r = _build_druid_skull_r3()
    antlers = _build_concept_locked_antlers_r3(ped_r)

    # Tall Faceted Spirit Crystal (`Z=328..416`) silhouetted cleanly against open sky above delicate tucked arches!
    crystal = dg.revolve_profile_rz(
        [(0.0, 326.0), (14.2, 344.0), (21.0, 360.0), (21.0, 388.0), (13.8, 404.0), (0.0, 418.0)], segs=8
    ).rotate([0.0, 0.0, 22.5])

    struts: List[mf.Manifold] = []
    # Delicate tucked Gothic/Druid root filigree ONLY bridging lower crystal waist -> inner antler bases!
    arch_curves = [
        [(16.0, -3.0, 366.0), (42.0, -5.0, 364.0), (68.0, -2.0, 346.0), (92.0, 2.0, 338.0)],
        [(15.0, 4.0, 352.0), (38.0, 6.0, 350.0), (50.0, 3.0, 328.0), (58.0, 2.0, 306.0)],
    ]
    for pts in arch_curves:
        st = osc.sweep_ribbed_tapered_tube(pts, [2.2, 2.5, 2.4, 3.2], n_samples=16, n_circ=10)
        struts.extend([st, dg.mirror_x(st)])
    for sgn in (+1.0, -1.0):
        struts.append(osc.sweep_ribbed_tapered_tube(
            [(-21.8, -2.0, 356.0), (-6.0, -22.2, 366.0 if sgn > 0 else 350.0), (14.0, -15.5, 376.0 if sgn > 0 else 348.0),
             (21.8, 2.0, 364.0), (6.0, 22.2, 352.0 if sgn > 0 else 372.0), (-21.8, -2.0, 356.0)],
            [1.9] * 6, n_samples=22, n_circ=10,
        ))

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[skull, antlers],
        analytical_metal_parts=[oak, leather, *shaft_rivs, cuff, *cuff_straps, cradle_r, dg.mirror_x(cradle_r), cradle_mid, crystal, *struts],
    )
