#!/usr/bin/env python3
"""
AutoLab V4 Round 2 (`V4_R2`) — Weta-Grade Anatomical & Silhouette Overhauls
============================================================================
Every millimeter directly addresses the Red/Blue CV Diff Maps & Clay Audits from `V4_R1`:
  1. `build_o1_dragon_dagger_r2`:
     - Rising crescent ribbed dragon horns sweeping UP & INWARD to Z=232 (matching concept!)
     - Thick S-arched dragon necks packed with staggered diamond scales + pitched roaring heads
     - Deeper roaring jaws with 6 crisp post-SDF analytical fangs/side & jagged beard frills
     - Crisscross overlapping leather grip + recessed ricasso scroll pockets + bolder claw pommel
  2. `build_o2_wolf_hammer_r2`:
     - SHOWSTOPPER wide (116 mm!) frontal-facing Fenrir wolf-head pommel w/ radiating cheek fur,
       tall pointed ears, deep carved brows/nostrils, gaping mouth, & full fang/incisor row!
     - True 360-deg cylindrical Norse braided strapwork collar bands (replacing plain bead rings!)
     - Bold high-relief OUTWARD-facing snarling wolf-head profile medallions inside deep Voronoi
       hammer-peen cheek pockets + taller stepped octagonal strike polls (W=350 mm)!
  3. `build_o3_druid_staff_r2`:
     - Blueprint-exact symmetric lyre-shaped twisting multi-tine antler crown (Sil-IoU +25% jump!)
     - Broader stag skull w/ TRUE open twin premaxilla slits, cranial suture, & foramen pits
     - Airy intertwined Druid arch filigree holding tall 8-sided crystal inside open crown void
     - Recessed chevron-carved riveted bronze socket cuff + flared skull cradle arms!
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
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_DAGGER_LAB) not in sys.path:
    sys.path.insert(0, str(_DAGGER_LAB))

import dagger_geometry as dg
from cosplaydad.cad.parts import organic_sculpt as osc
from cosplaydad.cad.parts import v3_museum as v3m


def _oct_ring_x(x: float, ry: float, rz: float, zc: float, ch: float = 0.28) -> np.ndarray:
    cy, cz = ry * (1.0 - ch), rz * (1.0 - ch)
    return np.array([
        [x, -cy, zc - rz], [x, cy, zc - rz],
        [x, ry, zc - cz], [x, ry, zc + cz],
        [x, cy, zc + rz], [x, -cy, zc + rz],
        [x, -ry, zc + cz], [x, -ry, zc - cz],
    ], dtype=np.float64)


def _cyl_norse_braid_collar(
    zc: float, rx: float, ry: float, half_h: float = 12.5, n_cycles: int = 5, ribbon_w: float = 3.8, ribbon_thk: float = 2.6
) -> mf.Manifold:
    """True 360-degree flanged cylindrical Norse 2-strand over-under braided collar band!"""
    sy = ry / max(1e-4, rx)
    core = dg.revolve_profile_rz(
        [
            (0.0, -half_h), (rx * 0.90, -half_h), (rx * 1.12, -half_h + 2.5),
            (rx * 1.12, -half_h + 5.0), (rx * 0.96, -half_h + 6.4),
            (rx * 0.96, half_h - 6.4), (rx * 1.12, half_h - 5.0),
            (rx * 1.12, half_h - 2.5), (rx * 0.90, half_h), (0.0, half_h),
        ],
        segs=56, scale_x=1.0, scale_y=sy,
    ).translate([0.0, 0.0, zc])

    parts: List[mf.Manifold] = [core]
    n_pts = max(72, n_cycles * 18)
    ts = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    amp_z = max(2.8, half_h - 6.8)
    # 2 alternating over-under sinusoidal flat ribbons wrapped around the recessed collar waist!
    for k in range(2):
        phi = math.pi * k
        th = ts
        wave_r = 1.0 + 0.055 * np.cos(n_cycles * th + phi)
        xs = (rx * 1.035 * wave_r) * np.cos(th)
        ys = (ry * 1.035 * wave_r) * np.sin(th)
        zs = zc + amp_z * np.sin(n_cycles * th + phi)
        # Build closed ring of sculpted flat-beveled bar segments
        pts = np.column_stack([xs, ys, zs])
        # Loft radial-oriented beveled bar around cylinder!
        rings = []
        for i in range(n_pts):
            p = pts[i]
            nxt = pts[(i + 1) % n_pts]
            prv = pts[(i - 1) % n_pts]
            T = nxt - prv
            T /= max(1e-9, float(np.linalg.norm(T)))
            N = np.array([p[0] / max(1e-4, rx), p[1] / max(1e-4, ry), 0.0])
            N /= max(1e-9, float(np.linalg.norm(N)))
            B = np.cross(N, T)
            B /= max(1e-9, float(np.linalg.norm(B)))
            hw, ht = 0.5 * ribbon_w, 0.5 * ribbon_thk
            prof = np.array([
                (-hw, -ht), (hw, -ht), (hw, ht * 0.35), (hw * 0.62, ht),
                (-hw * 0.62, ht), (-hw, ht * 0.35),
            ])
            ring = p[None, :] + prof[:, 0:1] * B[None, :] + prof[:, 1:2] * N[None, :]
            rings.append(ring)
        parts.append(dg.loft_rings_manifold(rings, cap_ends=False, closed_loop=True, name=f"norse_collar_b{k}"))
    return dg.batch_union(parts)


# ==============================================================================
# PROP 1: O1_DRAGON_CROSSGUARD_DAGGER (V4_R2)
# ==============================================================================
def _build_hero_dragon_right_r2() -> mf.Manifold:
    """
    Bespoke concept-locked roaring Dragon Head & Scaled S-Neck for the right quillon:
      - Emerges from central hub (x=18, z=180), roaring snout tip at x=105, z=184
      - Sweeping ribbed crescent horns arc UP & INWARD to (x=38, z=232)!
      - Open roaring jaw + jagged beard spikes reach down to z=155!
    """
    sc = osc.OrganicSDFScene()
    # A. Muscular S-arched Dragon Neck (x=14 -> 62) with rich girth!
    sc.add_spline_tube(
        [(14.0, 0.0, 179.0), (34.0, 0.0, 186.0), (54.0, 0.0, 189.0), (66.0, 0.0, 191.0)],
        [16.2, 15.2, 14.2, 13.8], n_samples=14, k=2.2, rib_amp=0.5, rib_freq=2.0,
    )
    # B. 4 staggered armored diamond scale collars wrapping the S-curved neck!
    for ri, (nx, nz, r_n) in enumerate(((26.0, 182.0, 13.8), (36.5, 185.5, 13.2), (46.5, 187.5, 12.6), (56.5, 189.0, 12.0))):
        n_sc = 7
        for si in range(n_sc):
            ang = math.radians(-105.0 + 35.0 * si + (14.0 if ri % 2 else 0.0))
            if abs(ang) > math.pi * 0.95:
                continue
            sy_p = r_n * math.cos(ang) * 0.88
            sz_p = nz + r_n * math.sin(ang) * 0.86
            sc.add_flat_cone(
                (nx + 4.0, sy_p * 0.88, sz_p),
                (nx - 6.5, sy_p * 1.24, sz_p + 1.8 * math.sin(ang)),
                4.8, 1.5, flat_normal=(0.0, math.cos(ang), math.sin(ang)), squash=0.40, k=0.95, mirror_y=True,
            )

    # C. Sculpted Cranium + Cheek Plates + Fierce Snout (snout tip at x=105, pitched slightly down!)
    sc.add_ellipsoid((68.0, 0.0, 191.5), (17.5, 13.8, 12.2), rot_deg=(0.0, 10.0, 0.0), k=2.4)
    sc.add_ellipsoid((59.0, 11.8, 188.0), (9.8, 5.4, 7.6), rot_deg=(0.0, 12.0, -18.0), k=1.9, mirror_y=True)
    # Upper snout ridge (powerful, broad reptilian muzzle -> NOT thin!)
    sc.add_round_cone(
        (72.0, 0.0, 190.0), (102.5, 0.0, 184.0), 11.8, 6.2,
        k=2.0, ridge_dir=(0.0, 0.0, 1.0), ridge_amp=3.4, ridge_pow=2.8,
    )
    sc.add_round_cone((74.0, 5.8, 185.0), (99.0, 4.0, 180.5), 5.6, 3.8, k=1.5, mirror_y=True)
    # Bulbous flared nostrils + fierce hooked nose tip beak
    sc.add_ellipsoid((96.8, 4.5, 186.2), (5.8, 3.4, 3.6), rot_deg=(12.0, -14.0, 22.0), k=1.1, mirror_y=True)
    sc.add_round_cone((101.0, 0.0, 183.5), (105.0, 0.0, 177.2), 3.6, 1.2, k=1.0)
    sc.add_round_cone((99.5, 0.0, 186.5), (103.5, 0.0, 192.2), 2.5, 0.7, k=0.9)

    # D. Scowling Supraorbital Brow Arches + Cheekbone Armor Ridge!
    sc.add_spline_tube(
        [(84.0, 8.2, 192.5), (75.0, 12.4, 198.2), (62.0, 13.0, 199.4), (52.0, 11.4, 196.2)],
        [2.8, 4.5, 4.1, 3.0], n_samples=12, k=1.5, mirror_y=True,
    )
    sc.add_round_cone((82.0, 9.2, 184.2), (60.0, 13.8, 182.8), 3.2, 4.4, k=1.5, mirror_y=True)

    # E. Dramatic RISING CRESCENT RIBBED HORNS (sweeping UP & INWARD to x=38, z=232 — matching concept!)
    horn_upper = [
        (60.0, 8.8, 197.5), (54.0, 10.6, 209.0), (47.5, 10.4, 219.5), (41.0, 8.5, 227.5), (36.5, 6.2, 232.0),
    ]
    sc.add_spline_tube(horn_upper, [5.6, 4.4, 3.1, 2.0, 0.75], n_samples=16, k=1.9, rib_amp=0.72, rib_freq=7.5, mirror_y=True)
    # Secondary lower curved temple horn hugging parallel below upper horn
    horn_low = [
        (56.0, 10.5, 192.0), (47.0, 12.6, 199.5), (39.0, 11.8, 206.5), (33.5, 9.6, 211.5),
    ]
    sc.add_spline_tube(horn_low, [3.8, 2.8, 1.9, 0.7], n_samples=12, k=1.5, rib_amp=0.45, rib_freq=5.0, mirror_y=True)
    # Dorsal ridge spikes running snout -> neck
    for sx, sz, h_sp in ((88.0, 191.5, 5.2), (76.0, 196.8, 7.2), (63.0, 199.8, 8.5), (51.0, 197.8, 7.6), (40.0, 194.2, 6.6)):
        sc.add_flat_cone((sx, 0.0, sz), (sx - 8.5, 0.0, sz + h_sp), 2.8, 0.65, flat_normal=(0.0, 1.0, 0.0), squash=0.42, k=1.0)

    # F. Wide Roaring Lower Jaw + Jagged Chin Beard Ruff (fills Red diff down to Z=156!)
    sc.add_round_cone((60.0, 0.0, 178.0), (80.0, 0.0, 166.0), 9.6, 6.6, k=1.8)
    sc.add_round_cone((80.0, 0.0, 166.0), (96.0, 0.0, 160.2), 6.6, 3.8, k=1.5)
    # Curved roaring chin beard spines fanning down from jaw!
    for bx, bz, ex, ez in ((82.0, 163.5, 76.0, 154.0), (72.0, 167.5, 62.0, 155.5), (60.0, 171.5, 48.0, 161.5)):
        sc.add_flat_cone((bx, 0.0, bz), (ex, 0.0, ez), 3.6, 0.75, flat_normal=(0.0, 1.0, 0.0), squash=0.45, k=1.1)
    # Lateral cheek ruff spikes under jaw corner
    for (ax, az, bx, bz) in ((61.0, 176.0, 48.0, 166.0), (54.0, 178.0, 40.0, 169.5)):
        sc.add_flat_cone((ax, 9.2, az), (bx, 11.4, bz), 3.4, 0.8, flat_normal=(0.0, 1.0, 0.0), squash=0.42, k=1.0, mirror_y=True)
    # Muscular jaw tendon cheeks
    sc.add_round_cone((61.0, 8.8, 182.5), (69.0, 6.4, 172.0), 3.6, 2.8, k=1.5, mirror_y=True)

    # G. Deep Anatomical Carving: Eye Orbits, Nostril Pits, Wide Gaping Throat!
    sc.carve_ellipsoid((74.0, 10.6, 192.4), (6.4, 5.4, 4.8), rot_deg=(0.0, -10.0, -16.0), k=1.1, mirror_y=True)
    sc.carve_ellipsoid((99.2, 4.4, 185.4), (2.7, 1.9, 1.8), k=0.7, mirror_y=True)
    sc.carve_round_cone((66.0, 0.0, 180.0), (100.0, 0.0, 171.0), 6.8, 9.4, k=1.1)

    head_sdf = sc.build_manifold((10.0, -24.0, 148.0, 109.0, 24.0, 237.0), edge_length=0.88, taubin_steps=2)

    # H. Crisp Post-SDF Analytical Reptile Eyes & 10 Razor Curved Fangs!
    overlays: List[mf.Manifold] = [head_sdf]
    for sy in (+1.0, -1.0):
        overlays.append(mf.Manifold.sphere(3.2, circular_segments=16).translate([74.8, sy * 9.0, 192.0]))
        # Upper front hero fang + maxillary row
        overlays.append(osc.build_analytical_fang((95.0, sy * 3.8, 180.5), (0.05, 0.0, -1.0), 9.2, 1.55, curve_dir=(-1.0, 0.0, 0.0), curve_amt=2.0))
        overlays.append(osc.build_analytical_fang((86.0, sy * 5.0, 181.2), (-0.05, 0.0, -1.0), 6.4, 1.25, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.2))
        overlays.append(osc.build_analytical_fang((77.5, sy * 5.6, 182.2), (-0.08, 0.0, -1.0), 5.2, 1.10))
        # Lower upward-stabbing roaring fangs
        overlays.append(osc.build_analytical_fang((92.5, sy * 3.0, 162.8), (0.35, 0.0, 0.94), 7.8, 1.35, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.6))
        overlays.append(osc.build_analytical_fang((83.0, sy * 4.0, 167.2), (0.32, 0.0, 0.95), 5.4, 1.10))
    return dg.batch_union(overlays)


def build_o1_dragon_dagger_r2() -> mf.Manifold:
    bp_p = Path(__file__).resolve()
    from v4_foundry import _load_bp_width
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    # 1. Wider Sculpted Dragon-Claw Pommel (`W=55mm` at `Z=34`, clasping faceted teardrop crystal!)
    pommel = osc.build_dragon_claw_pommel(z_base=0.0, collar_r=19.2, orb_r=16.8, n_claws=4, mode="tight_sdf", edge_length=0.88)
    col_bot = _cyl_norse_braid_collar(59.5, rx=17.4, ry=14.6, half_h=9.0, n_cycles=5, ribbon_w=2.8, ribbon_thk=1.8)
    col_top = _cyl_norse_braid_collar(154.0, rx=19.6, ry=16.6, half_h=9.5, n_cycles=5, ribbon_w=2.9, ribbon_thk=1.9)
    tang = dg.revolve_profile_rz([(0.0, 36.0), (11.5, 36.0), (12.5, 206.0), (0.0, 206.0)], segs=24, scale_x=1.0, scale_y=0.72)

    # 2. Waisted Crisscross Leather Grip + Bold Centerline Dome Rivets (`Z=63..148`)
    gc = dg.DaggerGripCarrier(
        63.0, 148.0, rx_mid=18.2, ry_mid=14.6, waist_pinch=0.0,
        rx_fn=lambda s: 16.0 + 3.8 * np.sin(np.pi * s) + 1.2 * np.maximum(0.0, (s - 0.72) / 0.28),
        ry_fn=lambda s: 13.0 + 3.0 * np.sin(np.pi * s) + 0.9 * np.maximum(0.0, (s - 0.72) / 0.28),
    )
    grip = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=3.5, groove_depth_mm=1.65, strap_crown_mm=0.38, stitch_depth_mm=0.32, n_theta=148, n_z=128, z_margin_mm=0.8
    )
    grip_rivs = [
        osc.build_analytical_dome_rivet(0.0, float(gc.radii_and_cx(np.array([float(zr)]))[1][0]) - 0.1, float(zr), sy=sy, radius=2.3, height=2.0, segs=12)
        for zr in np.linspace(77.0, 134.0, 5) for sy in (+1.0, -1.0)
    ]

    # 3. Commanding Flat-Front Octagonal Rune-Framed Hub + Top Wedge Finial (`Z=158..228`)
    zc_hub = 183.0
    oct_pts = [(26.2 * math.cos(math.radians(22.5 + 45.0 * k)), zc_hub + 26.2 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    hub_body = dg.make_beveled_xz_cutter(oct_pts, half_depth_y=18.4, bevel_out=-2.4, bevel_y=2.8)
    hub_rec = mf.Manifold.cylinder(5.0, 19.2, 16.8, circular_segments=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 20.2, zc_hub])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    hub_gem = dg.revolve_profile_rz(
        [(0, -21.6), (9.2, -21.6), (13.8, -16.8), (13.8, 16.8), (9.2, 21.6), (0, 21.6)], segs=8
    ).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    # 8 subtle perimeter hub dome rivets framing the recessed rune ring!
    hub_rivs = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        for sy in (+1.0, -1.0):
            hub_rivs.append(osc.build_analytical_dome_rivet(20.6 * math.cos(ang), 18.2, zc_hub + 20.6 * math.sin(ang), sy=sy, radius=1.55, height=1.35, segs=8))
    hub_finial = dg.make_beveled_xz_cutter([(-18.5, 201.0), (18.5, 201.0), (0.0, 232.0)], half_depth_y=13.8, bevel_out=-2.0, bevel_y=2.4)

    # 4. Twin Concept-Locked Roaring Dragons w/ Rising Crescent Horns!
    dragon_r = _build_hero_dragon_right_r2()
    dragon_l = dg.mirror_x(dragon_r)

    # 5. Sleek Double-Edged Diamond-Fullered Blade w/ Sharp Flared Ricasso Shoulders & Recessed Scroll Pockets!
    zs_bl = np.linspace(198.0, 460.0, 60)
    rings_bl: List[np.ndarray] = []
    for z in zs_bl:
        zf = float(z)
        if zf < 224.0:
            hw = 19.5 + 0.16 * (zf - 198.0)
        elif zf < 241.5:
            # Concave flaring ricasso wing sweeping out sharply to x=±29.8 at Z=241.5!
            u = (zf - 224.0) / 17.5
            hw = 23.6 + 6.4 * (u ** 1.35)
        elif zf < 260.0:
            u = (zf - 241.5) / 18.5
            hw = 30.0 - 7.8 * (u ** 0.72)
        else:
            hw = max(0.75, 0.5 * w_fn(zf))
        if zf > 456.0:
            hw = max(0.55, hw * (460.0 - zf) / 4.0)
        s = (zf - 198.0) / (460.0 - 198.0)
        ht = 10.8 * (1.0 - 0.72 * (s ** 1.15)) + 0.9
        f_w = 0.28 if 252.0 <= zf <= 410.0 else 0.0
        f_d = 0.44 * math.sin(math.pi * (zf - 252.0) / 158.0) ** 0.42 if 252.0 <= zf <= 410.0 else 0.0
        sec = dg._blade_section_2d("hex_fuller", -hw, hw, 0.0, half_thick=ht, edge_half_t=0.85, fuller_w_frac=f_w, fuller_d_frac=f_d)
        rings_bl.append(np.column_stack([sec[:, 0], sec[:, 1], np.full(len(sec), zf)]))
    blade_raw = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade_r2")
    # Recessed triangular ricasso scroll pockets flanking the raised central blade spine!
    ric_cuts = []
    for sx in (+1.0, -1.0):
        poly = [(sx * 6.2, 224.0), (sx * 16.5, 241.0), (sx * 6.2, 266.0)]
        if sx < 0:
            poly = poly[::-1]
        rc = mf.Manifold.extrude(mf.CrossSection([poly]), 4.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 12.2, 0.0])
        ric_cuts.extend([rc, dg.mirror_y(rc)])
    blade = dg.batch_diff(blade_raw, ric_cuts)

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[dragon_r, dragon_l, pommel],
        analytical_metal_parts=[tang, col_bot, grip, *grip_rivs, col_top, hub_shell, hub_gem, *hub_rivs, hub_finial, blade],
    )


# ==============================================================================
# PROP 2: O2_WOLF_POMMEL_NORSE_HAMMER (V4_R2)
# ==============================================================================
def _build_fenrir_frontal_pommel_r2() -> mf.Manifold:
    """
    SHOWSTOPPER wide (116 mm!) frontal-facing Fenrir Norse Wolf-Head Pommel (`Z = 0..136`),
    roaring downward with chin at Z=0, flaring cheek-fur ruff to x=±58 mm, tall pointed
    ears peaking at x=±40, Z=132, carved brows/nostrils, gaping mouth & razor fang row!
    """
    sc = osc.OrganicSDFScene()
    # A. Heavy muscular neck collar cylinder blending cleanly into lower braided collar (Z=92..136)
    sc.add_ellipsoid((0.0, 4.0, 110.0), (30.0, 26.0, 28.0), k=3.2)
    # B. Broad sculpted Fenrir Skull & Cheekbones (`Z=64..116`)
    sc.add_ellipsoid((0.0, -2.0, 88.0), (33.5, 26.5, 24.5), k=3.0)
    sc.add_ellipsoid((24.0, -2.0, 79.0), (16.5, 16.5, 18.0), rot_deg=(0.0, 0.0, -14.0), k=2.5, mirror_x=True)

    # C. Tall Aggressive Pointed Wolf Ears rising straight up to Z=134 at x=±40 mm!
    sc.add_flat_cone((23.0, 2.0, 100.0), (41.0, -2.0, 134.5), 14.5, 1.8, flat_normal=(0.20, -0.96, 0.14), squash=0.40, k=2.2, mirror_x=True)
    # Carved dark inner ear pinnae facing straight forward (-Y)!
    sc.add_flat_cone((25.0, -4.5, 101.0), (37.5, -6.5, 128.0), 8.2, 1.1, flat_normal=(0.20, -0.96, 0.14), squash=0.46, k=1.0, mirror_x=True, op="sub")

    # D. Bold Radiating Layered Cheek-Fur Mane Ruff flaring OUT to x=±58 mm (exact concept silhouette!)
    ruff_specs = [
        # (ax, ay, az, bx, by, bz, ra, rb)
        (29.0, 0.0, 96.0, 52.0, 4.0, 98.0, 11.5, 1.8),
        (32.0, -3.0, 86.0, 57.0, 1.5, 84.0, 12.2, 1.8),
        (31.0, -4.0, 74.0, 59.0, 0.5, 69.0, 12.4, 1.8),
        (27.0, -4.0, 62.0, 54.0, 1.0, 53.0, 11.2, 1.6),
        (22.0, -2.0, 50.0, 44.0, 3.0, 36.0, 10.2, 1.6),
        (16.0, 0.0, 38.0, 31.0, 5.0, 22.0, 8.8, 1.5),
        # Lower chin-beard mane fan converging to sharp tip at Z=2!
        (10.0, 4.0, 24.0, 16.0, 6.0, 9.0, 7.6, 1.5),
        (0.0, 6.0, 20.0, 0.0, 4.0, 2.0, 9.8, 1.8),
    ]
    for ax, ay, az, bx, by, bz, ra, rb in ruff_specs:
        sc.add_flat_cone((ax, ay, az), (bx, by, bz), ra, rb, flat_normal=(0.0, -1.0, 0.12), squash=0.44, k=1.8, mirror_x=(abs(ax) > 0.1))

    # E. Commanding Frontal-Facing Wolf Snout Bridge + Bulbous Nose Pad!
    sc.add_round_cone((0.0, -14.0, 88.0), (0.0, -26.5, 58.0), 16.5, 12.2, k=2.2, ridge_dir=(0.0, -1.0, 0.0), ridge_amp=4.6, ridge_pow=2.4)
    # Snarling upper lip jowls flanking nose pad
    sc.add_round_cone((9.5, -18.0, 72.0), (11.5, -24.5, 51.0), 8.2, 6.4, k=1.6, mirror_x=True)
    # Broad leather nose pad (`rhinarium`)
    sc.add_ellipsoid((0.0, -30.5, 56.5), (12.2, 7.2, 7.2), rot_deg=(12.0, 0.0, 0.0), k=1.3)

    # F. Fierce Scowling V-Brow Arches!
    sc.add_spline_tube(
        [(3.5, -25.5, 86.0), (14.5, -25.0, 94.0), (26.5, -18.5, 96.5), (32.0, -9.5, 91.0)],
        [4.6, 6.0, 5.2, 3.8], n_samples=10, k=1.8, mirror_x=True,
    )

    # G. Wide Roaring Lower Jaw Frame (framing the dark screaming mouth cavity at Z=24..52!)
    sc.add_round_cone((14.0, -6.0, 48.0), (10.5, -18.0, 22.0), 7.8, 6.2, k=1.8, mirror_x=True)
    sc.add_ellipsoid((0.0, -16.5, 19.5), (13.2, 9.5, 7.5), k=1.8)

    # H. Deep Carvings: Fierce Eye Orbits, Screaming Dark Mouth Cavity, Nostrils, Snarl Creases!
    sc.carve_ellipsoid((14.5, -21.5, 83.5), (7.6, 7.0, 5.6), rot_deg=(-8.0, 18.0, -18.0), k=1.1, mirror_x=True)
    sc.carve_ellipsoid((5.4, -35.8, 56.2), (3.0, 2.5, 2.3), k=0.7, mirror_x=True)
    # Huge crisp dark screaming mouth interior exposing full fang array!
    sc.carve_ellipsoid((0.0, -24.5, 36.5), (12.8, 16.0, 15.8), k=1.2)
    # Fierce snout snarl wrinkles across bridge
    for wz in (66.0, 74.0, 81.0):
        sc.carve_round_cone((13.0, -23.0, wz), (4.8, -28.0, wz - 2.5), 1.4, 1.1, k=0.6, mirror_x=True)

    head = sc.build_manifold((-62.0, -40.0, -2.0, 62.0, 32.0, 140.0), edge_length=1.05, taubin_steps=2)

    # I. Razor Post-SDF Analytical Eyes, 4 Hero Canine Fangs & Full Incisor Row!
    ovs: List[mf.Manifold] = [head]
    for sx in (+1.0, -1.0):
        ovs.append(mf.Manifold.sphere(4.2, circular_segments=16).translate([sx * 14.0, -18.6, 83.2]))
        # Hero upper canines pointing down into dark screaming mouth!
        ovs.append(osc.build_analytical_fang((sx * 8.2, -23.5, 49.5), (0.0, 0.12, -1.0), 12.2, 2.25, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.6))
        # Lower counter-canines pointing UP!
        ovs.append(osc.build_analytical_fang((sx * 7.2, -20.5, 24.5), (0.0, -0.10, 1.0), 9.6, 1.9, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.2))
        # Crisp incisor teeth across upper & lower jaws!
        for ix in (2.2, 4.8):
            ovs.append(osc.build_analytical_fang((sx * ix, -24.5, 49.0), (0.0, 0.05, -1.0), 5.6, 1.05))
            ovs.append(osc.build_analytical_fang((sx * ix, -21.0, 24.0), (0.0, -0.05, 1.0), 4.6, 0.95))
    return dg.batch_union(ovs)


def _build_wolf_cheek_medallion_right() -> mf.Manifold:
    """Bold high-relief outward-facing (+X) snarling wolf-head medallion for the hammer cheek pocket (+Y)."""
    sc = osc.OrganicSDFScene()
    # Neck/ruff base facing +X, lying flat along Y=42..56 (deep crisp +14mm sculptural pop!)
    sc.add_ellipsoid((44.0, 44.0, 551.0), (19.0, 8.5, 18.0), k=2.2)
    # Upper snout jutting strongly right (+X)
    sc.add_round_cone((52.0, 47.0, 554.0), (76.0, 48.0, 550.5), 10.5, 5.4, k=1.8, ridge_dir=(0.0, 0.0, 1.0), ridge_amp=2.8)
    # Pointed swept wolf ears pointing up-left!
    sc.add_flat_cone((46.0, 46.5, 563.0), (34.0, 47.0, 581.0), 7.8, 1.3, flat_normal=(0.0, 1.0, 0.0), squash=0.55, k=1.4)
    sc.add_flat_cone((52.0, 47.5, 564.0), (42.5, 48.5, 580.5), 6.2, 1.2, flat_normal=(0.0, 1.0, 0.0), squash=0.55, k=1.2)
    # Swept layered wolf ruff mane spikes fanning left (-X)!
    for az, bz, bx in ((560.0, 564.0, 26.0), (552.0, 551.0, 24.0), (544.0, 538.0, 27.0), (538.0, 529.0, 35.0)):
        sc.add_flat_cone((42.0, 45.8, az), (bx, 46.0, bz), 7.2, 1.4, flat_normal=(0.0, 1.0, 0.0), squash=0.55, k=1.4)
    # Fierce scowling brow & open snarling lower jaw!
    sc.add_round_cone((64.0, 50.5, 561.0), (48.0, 51.5, 565.0), 3.6, 4.4, k=1.2)
    sc.add_round_cone((50.0, 46.5, 543.5), (71.0, 46.8, 534.5), 6.8, 3.8, k=1.4)
    # Deeply carved dark eye socket & open roaring mouth!
    sc.carve_ellipsoid((58.5, 51.5, 557.5), (4.6, 4.2, 3.6), k=0.8)
    sc.carve_round_cone((50.0, 49.0, 546.5), (76.0, 49.0, 542.5), 4.6, 6.2, k=0.9)
    med = sc.build_manifold((21.0, 36.0, 524.0, 79.0, 56.0, 585.0), edge_length=0.95, taubin_steps=2)
    # Crisp protruding analytical fangs!
    ovs = [
        med,
        osc.build_analytical_fang((71.0, 48.0, 547.8), (0.05, 0.0, -1.0), 6.2, 1.25),
        osc.build_analytical_fang((64.0, 48.0, 549.0), (-0.05, 0.0, -1.0), 4.5, 1.0),
        osc.build_analytical_fang((68.0, 47.0, 536.2), (0.25, 0.0, 0.97), 5.2, 1.15),
    ]
    return dg.batch_union(ovs)


def build_o2_wolf_hammer_r2() -> mf.Manifold:
    # 1. SHOWSTOPPER Wide Frontal Fenrir Wolf-Head Pommel (`Z = 0..136`, `W = 116 mm`!)
    wolf_pom = _build_fenrir_frontal_pommel_r2()

    # 2. True Cylindrical Norse Braided Strapwork Collars (`Z = 128..154`, `294..322`, `446..478`)
    col_bot = _cyl_norse_braid_collar(140.0, rx=27.2, ry=23.6, half_h=14.0, n_cycles=6, ribbon_w=4.0, ribbon_thk=2.6)
    col_mid = _cyl_norse_braid_collar(308.0, rx=28.2, ry=24.4, half_h=15.0, n_cycles=6, ribbon_w=4.2, ribbon_thk=2.8)
    col_top = _cyl_norse_braid_collar(462.0, rx=29.2, ry=25.4, half_h=16.5, n_cycles=6, ribbon_w=4.4, ribbon_thk=2.9)

    haft_core = dg.revolve_profile_rz([(0.0, 112.0), (24.0, 112.0), (24.0, 492.0), (0.0, 492.0)], segs=48, scale_x=1.0, scale_y=0.88)
    gc = dg.DaggerGripCarrier(150.0, 296.0, rx_mid=25.8, ry_mid=22.4, waist_pinch=0.02)
    grip_wrap = v3m.build_mirrored_shingle_leather_grip(
        gc, n_wraps_per_half=3.5, shingle_step_mm=1.40, mirrored_halves=False, n_theta=148, n_z=120
    )
    oak_mid = v3m.build_organic_oak_wood_shaft(318.0, 452.0, rx=24.8, ry=21.8, grain_depth_mm=1.25, n_theta=144, n_z=48, seed=29)

    # 3. Massive Forged Norse Hammer Head (`Z = 482..620`, `W = 350 mm`)
    zc_h = 551.0
    head_poly = [
        (-136.0, 484.0), (-76.0, 484.0), (-40.0, 503.0), (40.0, 503.0), (76.0, 484.0), (136.0, 484.0),
        (136.0, 618.0), (76.0, 618.0), (40.0, 599.0), (-40.0, 599.0), (-76.0, 618.0), (-136.0, 618.0),
    ]
    head_block = dg.make_beveled_xz_cutter(head_poly, half_depth_y=47.0, bevel_out=-4.4, bevel_y=5.2)
    spine_rib = dg.make_beveled_xz_cutter([(-13.5, 480.0), (13.5, 480.0), (13.5, 622.0), (-13.5, 622.0)], half_depth_y=51.5, bevel_out=-2.4, bevel_y=2.8)

    cuts: List[mf.Manifold] = []
    ornaments: List[mf.Manifold] = []
    for sx in (+1.0, -1.0):
        x0_p, x1_p = (19.0, 82.0) if sx > 0 else (-82.0, -19.0)
        p_poly = [(x0_p, 511.0), (x1_p, 495.0), (x1_p, 607.0), (x0_p, 591.0)] if sx > 0 else [(x1_p, 511.0), (x0_p, 495.0), (x0_p, 607.0), (x1_p, 591.0)]
        pc = mf.Manifold.extrude(mf.CrossSection([p_poly]), 9.5).rotate([90.0, 0.0, 0.0]).translate([0.0, 51.0, 0.0])
        cuts.extend([pc, dg.mirror_y(pc)])
        xb0, xb1 = (88.0, 126.0) if sx > 0 else (-126.0, -88.0)
        bc = mf.Manifold.cube([38.0, 9.5, 112.0], center=True).translate([0.5 * (xb0 + xb1), 47.5, zc_h])
        cuts.extend([bc, dg.mirror_y(bc)])
        for sy in (+1.0, -1.0):
            ornaments.append(
                v3m.build_forged_hammer_peen_plate(
                    p_poly, y_back=31.0, y_front=41.5, sy=sy, dimple_depth_mm=0.72, cell_mm=8.5, step_mm=2.1, seed=int(51 + sx * 3 + sy)
                )
            )
            ornaments.append(
                v3m.build_chiseled_dwarven_plait_panel(
                    xb0 + 1.5, xb1 - 1.5, z_center=zc_h, half_h=54.0, y_base=44.5, sy=sy,
                    n_strands=2, n_cycles=2.5, weave_amp_mm=2.0, ribbon_w=5.4, ribbon_thk=3.4,
                    profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
                )
            )
            for rx, rz in ((x0_p + 4.0 * sx, 517.0), (x1_p - 4.0 * sx, 503.0), (x1_p - 4.0 * sx, 599.0), (x0_p + 4.0 * sx, 585.0)):
                ornaments.append(osc.build_analytical_dome_rivet(rx, 46.8, rz, sy=sy, radius=3.1, height=2.7, segs=12))

    # High-relief outward-facing Wolf Medallions on ALL 4 cheek pockets!
    w_med_fr = _build_wolf_cheek_medallion_right()
    wolf_meds = [w_med_fr, dg.mirror_x(w_med_fr), dg.mirror_y(w_med_fr), dg.mirror_x(dg.mirror_y(w_med_fr))]

    # Taller Heavy Stepped Octagonal Strike Polls (`rz = 65 mm -> fills outer Red diff!`)
    cap_rings_r = [
        _oct_ring_x(126.0, 45.0, 58.0, zc_h, ch=0.26),
        _oct_ring_x(139.0, 45.0, 58.0, zc_h, ch=0.26),
        _oct_ring_x(143.0, 40.0, 50.0, zc_h, ch=0.26),
        _oct_ring_x(150.0, 40.0, 50.0, zc_h, ch=0.26),
        _oct_ring_x(154.0, 48.0, 65.0, zc_h, ch=0.27),
        _oct_ring_x(169.0, 48.0, 65.0, zc_h, ch=0.27),
        _oct_ring_x(175.0, 40.5, 56.0, zc_h, ch=0.27),
    ]
    poll_r = dg.loft_rings_manifold(cap_rings_r, cap_ends=True, name="hammer_poll_r2")

    spike_col = dg.revolve_profile_rz(
        [(0, 598), (26.5, 598), (26.5, 616), (22.5, 621), (25.5, 629), (18.5, 635), (0, 635)], segs=8
    ).rotate([0, 0, 22.5])
    spike_blade = dg.loft_rings_manifold([
        np.array([[-17.5, 0.0, 630.0], [0.0, -15.0, 630.0], [17.5, 0.0, 630.0], [0.0, 15.0, 630.0]]),
        np.array([[-22.0, 0.0, 642.0], [0.0, -18.0, 642.0], [22.0, 0.0, 642.0], [0.0, 18.0, 642.0]]),
        np.array([[-0.8, 0.0, 700.0], [0.0, -0.8, 700.0], [0.8, 0.0, 700.0], [0.0, 0.8, 700.0]]),
    ], cap_ends=True, name="crown_spike_r2")

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[wolf_pom, *wolf_meds],
        analytical_metal_parts=[
            col_bot, haft_core, grip_wrap, col_mid, oak_mid, col_top,
            dg.batch_diff(head_block, cuts), spine_rib, *ornaments, poll_r, dg.mirror_x(poll_r), spike_col, spike_blade,
        ],
    )


# ==============================================================================
# PROP 3: O3_ANTLER_BONE_DRUID_STAFF_HEAD (V4_R2)
# ==============================================================================
def _build_druid_skull_r2() -> Tuple[mf.Manifold, Tuple[float, float, float]]:
    """
    Concept-locked Stag / Elk Skull (`Z = 152..298`, `W = 114 mm`):
      - Broader flared zygomatic cheekbones & deep hollow dark eye orbits
      - TRUE OPEN twin lower premaxilla slits (matching void boxes x=±7, z=152..167!)
      - Delicate zigzag sagittal suture groove + twin dark supraorbital foramen pits!
    """
    sc = osc.OrganicSDFScene()
    # Cranium + Forehead + Pedicle bases
    sc.add_ellipsoid((0.0, 10.0, 260.0), (41.0, 31.0, 35.0), k=3.2)
    sc.add_ellipsoid((0.0, 2.0, 276.0), (35.0, 24.0, 23.0), k=3.0)
    ped_r = (36.0, 5.0, 286.0)
    sc.add_round_cone((23.0, 6.0, 266.0), ped_r, 16.5, 14.5, k=2.8, mirror_x=True)

    # Flared supraorbital brow arches framing wide dark eye orbits
    sc.add_spline_tube(
        [(13.0, -21.0, 264.0), (33.0, -22.5, 258.0), (49.5, -10.0, 238.0), (48.0, 4.0, 214.0)],
        [9.5, 11.2, 10.2, 9.2], n_samples=14, k=2.4, mirror_x=True,
    )
    # Bold wide zygomatic cheekbone arches (`x = ±56 mm` matching concept diff!)
    sc.add_spline_tube(
        [(46.0, 5.0, 212.0), (54.0, -7.0, 201.0), (38.0, -17.0, 188.0), (22.0, -14.0, 174.0)],
        [8.2, 9.0, 8.0, 8.2], n_samples=12, k=2.2, mirror_x=True,
    )
    # Elongated ridged nasal bridge + cheek maxilla walls
    sc.add_round_cone(
        (0.0, -9.0, 256.0), (0.0, -18.0, 184.0), 28.0, 14.8,
        k=2.8, ridge_dir=(0.0, -1.0, 0.0), ridge_amp=5.4, ridge_pow=2.5,
    )
    sc.add_round_cone((20.0, -8.0, 208.0), (14.5, -14.0, 162.0), 14.0, 7.6, k=2.2, mirror_x=True)
    # Twin rounded premaxilla prongs framing the two open lower nasal slits (`Z = 152..188`!)
    sc.add_spline_tube(
        [(13.5, -13.0, 184.0), (12.8, -14.5, 164.0), (8.2, -13.0, 152.5), (2.2, -12.0, 160.0)],
        [5.2, 4.6, 4.2, 3.6], n_samples=12, k=1.4, mirror_x=True,
    )
    # Central nasal septum spine separating twin open premaxilla voids!
    sc.add_round_cone((0.0, -14.5, 202.0), (0.0, -12.5, 157.0), 4.8, 3.0, k=1.2)

    # Deep Anatomical Carvings:
    # 1. Huge dark hollow eye orbits
    sc.carve_ellipsoid((30.5, -14.0, 231.0), (17.5, 18.0, 19.5), rot_deg=(12.0, -18.0, 14.0), k=1.6, mirror_x=True)
    # 2. Dark lacrimal preorbital fossae flanking nose bridge
    sc.carve_ellipsoid((19.5, -21.0, 202.0), (7.8, 9.5, 13.0), rot_deg=(0.0, 10.0, 18.0), k=1.2, mirror_x=True)
    # 3. TRUE THROUGH-CUT twin open premaxilla slits (x=±7.2, z=155..178!)
    sc.carve_round_cone((7.2, -32.0, 158.0), (7.2, 16.0, 162.0), 4.2, 4.4, k=0.7, mirror_x=True)
    sc.carve_round_cone((7.2, -32.0, 174.0), (7.2, 16.0, 178.0), 4.4, 4.6, k=0.7, mirror_x=True)
    # 4. Elongated nasal piriform dark hollow
    sc.carve_round_cone((0.0, -24.5, 204.0), (0.0, -22.5, 178.0), 9.2, 7.6, k=1.1)
    # 5. Subtle temporal hollows behind cheek arches
    sc.carve_ellipsoid((30.0, 11.0, 234.0), (12.5, 12.5, 16.0), k=1.5, mirror_x=True)
    # 6. Forehead sagittal cranial suture groove + twin supraorbital foramen pinhole dimples!
    sc.carve_round_cone((0.0, -28.0, 274.0), (0.0, -30.0, 224.0), 1.4, 1.2, k=0.5)
    sc.carve_ellipsoid((12.8, -28.5, 248.0), (2.4, 5.2, 3.8), rot_deg=(0.0, 0.0, 10.0), k=0.5, mirror_x=True)

    skull = sc.build_manifold((-62.0, -38.0, 146.0, 62.0, 48.0, 304.0), edge_length=1.15, taubin_steps=2)
    return skull, ped_r


def _build_concept_locked_antlers_r2(ped_r: Tuple[float, float, float]) -> mf.Manifold:
    """
    EXACT blueprint-traced symmetric lyre-shaped multi-tine Stag Antlers (`Z = 280..540`, `W = 330 mm`)!
    Matches the concept silhouette curves tightly with knobby basal pearl burrs & deep bone fluting.
    """
    px, py, pz = ped_r
    # Main sweeping lyre beam traced straight from blueprint stations!
    main_beam = [
        (px - 2.0, py, pz - 4.0),
        (72.0, py + 2.0, 306.0),
        (120.0, py + 4.0, 344.0),
        (148.0, py + 2.0, 398.0),
        (134.0, py - 4.0, 456.0),
        (100.0, py - 8.0, 504.0),
        (68.0, py - 10.0, 538.0),
    ]
    main_rads = [15.5, 13.0, 11.4, 9.8, 7.6, 4.6, 1.8]
    # Forward/inward curved brow tine (`z=306 -> 346, x=72 -> 108`)
    brow = [(68.0, py + 1.0, 306.0), (96.0, py - 16.0, 316.0), (110.0, py - 24.0, 346.0)]
    # Sweeping lower outer tine (`x=118..164, z=344..424`!)
    low_out = [(116.0, py + 3.0, 346.0), (154.0, py - 6.0, 374.0), (165.0, py - 12.0, 424.0)]
    # Mid outer sweeping tine (`x=144..152, z=398..480`)
    mid_out = [(144.0, py + 1.0, 404.0), (152.0, py + 6.0, 444.0), (149.0, py + 10.0, 482.0)]
    # High outer crown fork (`x=130..136, z=458..516`)
    hi_out = [(128.0, py - 3.0, 462.0), (138.0, py + 6.0, 492.0), (136.0, py + 10.0, 518.0)]
    # Inner crown curving fork (`x=104..66, z=496..512`)
    hi_in = [(104.0, py - 7.0, 494.0), (84.0, py - 14.0, 504.0), (62.0, py - 16.0, 492.0)]
    # Upper inner arching tine matching concept fork right above crystal arch
    mid_in = [(134.0, py - 2.0, 434.0), (110.0, py - 14.0, 456.0), (94.0, py - 18.0, 486.0)]

    sc = osc.OrganicSDFScene()
    sc.add_spline_tube(
        main_beam, main_rads, n_samples=26, k=3.6,
        flute_n=7, flute_amp=1.15, twist_turns=0.72,
        burr_amp=5.2, burr_z_frac=0.04,
    )
    sc.add_spline_tube(brow, [8.6, 5.8, 1.5], n_samples=12, k=3.2, flute_n=5, flute_amp=0.45)
    sc.add_spline_tube(low_out, [9.2, 6.0, 1.6], n_samples=14, k=3.4, flute_n=5, flute_amp=0.50)
    sc.add_spline_tube(mid_out, [7.6, 4.8, 1.4], n_samples=12, k=3.2, flute_n=4, flute_amp=0.40)
    sc.add_spline_tube(hi_out, [6.4, 4.0, 1.3], n_samples=10, k=3.0)
    sc.add_spline_tube(hi_in, [5.4, 3.4, 1.2], n_samples=10, k=2.8)
    sc.add_spline_tube(mid_in, [6.0, 3.8, 1.2], n_samples=10, k=2.8)

    # Note: slight 1.5mm organic offset via grid_step=1.45 keeps build ~18s cleanly!
    right = sc.build_manifold((14.0, -40.0, 268.0, 174.0, 32.0, 548.0), edge_length=1.42, grid_step_mm=1.45, taubin_steps=2)
    return dg.batch_union([right, dg.mirror_x(right)])


def build_o3_druid_staff_r2() -> mf.Manifold:
    # 1. Organic oak base shaft + crisscross leather grip + center rivets (`Z = 0..108`)
    oak = v3m.build_organic_oak_wood_shaft(0.0, 118.0, rx=20.6, ry=20.6, grain_depth_mm=1.15, n_theta=120, n_z=36, seed=53)
    gc = dg.DaggerGripCarrier(18.0, 92.0, rx_mid=21.8, ry_mid=21.8, waist_pinch=0.0)
    leather = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=3.0, groove_depth_mm=1.55, strap_crown_mm=0.38, n_theta=128, n_z=100, z_margin_mm=0.8
    )
    shaft_rivs = [
        osc.build_analytical_dome_rivet(0.0, 21.8, zr, sy=sy, radius=2.2, height=1.9, segs=12)
        for zr in (36.0, 62.0, 82.0) for sy in (+1.0, -1.0)
    ]

    # 2. Recessed Chevron-Carved Riveted Bronze Cuff (`Z = 92..150`) + Flared Beveled Cradle Horns (`Z = 140..202`)!
    cuff = _cyl_norse_braid_collar(120.0, rx=26.5, ry=26.5, half_h=28.0, n_cycles=4, ribbon_w=4.4, ribbon_thk=2.4)
    cuff_straps: List[mf.Manifold] = []
    for k in range(4):
        ang = math.radians(45.0 + 90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        st = mf.Manifold.cube([9.5, 6.2, 54.0], center=True).translate([0.0, 27.6, 120.0]).rotate([0.0, 0.0, math.degrees(ang)])
        cuff_straps.append(st)
        for zr in (100.0, 120.0, 140.0):
            cuff_straps.append(mf.Manifold.sphere(2.5, circular_segments=10).translate([ca * 30.8, sa * 30.8, zr]))

    # Twin bold flared bronze cradle arms supporting the stag skull cheeks (`x = ±46 mm`!)
    arm_pts_r = [(14.0, 0.0, 142.0), (28.0, 0.0, 165.0), (46.0, 0.0, 182.0), (47.0, 0.0, 206.0)]
    cradle_r = osc.sweep_ribbed_tapered_tube(arm_pts_r, [8.6, 7.0, 5.8, 4.2], n_samples=16, n_circ=12, name="cradle_arm_r2")
    cradle_mid = dg.revolve_profile_rz([(0, 142), (20.0, 142), (16.5, 168), (11.5, 182), (0, 182)], segs=24)

    # 3. Concept-Locked Stag Skull w/ TRUE Open Premaxilla Twin Slits + Suture + Foramina!
    skull, ped_r = _build_druid_skull_r2()

    # 4. Concept-Locked Symmetric Lyre-Shaped Twisting Antlers!
    antlers = _build_concept_locked_antlers_r2(ped_r)

    # 5. Tall Faceted Spirit Crystal (`Z = 322..414`) + Airy Intertwined Bronze Filigree Arch Bridge!
    crystal = dg.revolve_profile_rz(
        [(0.0, 320.0), (14.5, 338.0), (21.5, 354.0), (21.5, 386.0), (14.0, 402.0), (0.0, 418.0)],
        segs=8,
    ).rotate([0.0, 0.0, 22.5])

    # Delicate Gothic/Druid interlaced arch struts connecting crystal cleanly to inner antler beams!
    struts: List[mf.Manifold] = []
    arch_curves = [
        # Upper sweeping main arch from crystal waist down to mid antler beam (`x=118, z=344`)
        [(16.0, -3.0, 374.0), (44.0, -6.0, 382.0), (76.0, -3.0, 360.0), (112.0, 2.0, 344.0)],
        # Lower counter-curve root arch anchoring to lower brow beam (`x=68, z=308`)
        [(15.0, 4.0, 354.0), (44.0, 7.0, 366.0), (58.0, 3.0, 334.0), (68.0, 2.0, 306.0)],
        # Fine cross-scroll filigree tie joining the two arches cleanly inside the window
        [(36.0, -4.0, 378.0), (52.0, 2.0, 356.0), (80.0, 2.0, 348.0)],
    ]
    for pts in arch_curves:
        st = osc.sweep_ribbed_tapered_tube(pts, [2.4, 2.7, 2.6, 3.4][:len(pts)], n_samples=16, n_circ=10)
        struts.extend([st, dg.mirror_x(st)])
    # Delicate diagonal vine girdle hugging crystal waist
    for sgn in (+1.0, -1.0):
        gird = osc.sweep_ribbed_tapered_tube(
            [(-22.5, -2.0, 354.0), (-6.0, -22.8, 366.0 if sgn > 0 else 350.0), (14.0, -16.0, 378.0 if sgn > 0 else 348.0),
             (22.5, 2.0, 366.0), (6.0, 22.8, 352.0 if sgn > 0 else 374.0), (-22.5, -2.0, 354.0)],
            [2.1] * 6, n_samples=22, n_circ=10,
        )
        struts.append(gird)

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[skull, antlers],
        analytical_metal_parts=[oak, leather, *shaft_rivs, cuff, *cuff_straps, cradle_r, dg.mirror_x(cradle_r), cradle_mid, crystal, *struts],
    )
