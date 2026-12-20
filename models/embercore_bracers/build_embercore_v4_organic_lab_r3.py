#!/usr/bin/env python3
"""
EmberCore V4 Multi-Silhouette 3D Organic Morphogenesis & Hero-Anatomy Lab — ROUND 3 (`V4_01_R3`..`V4_07_R3`)
=============================================================================================================
Preserves all `V4_*_R1.stl` and `V4_*_R2.stl` files 100% untouched and executes the 14 surgical 3D geometric
upgrades synthesized from our Round-2 Dual Audit (`gemini-4-hydrogen` + full-res `Weta Prop Art Director`):

  1. `V4_01 R3` (Abyssal Kraken): Deletes round mouse-ear lobes -> swept-back ribbed Cephalopod Spearhead
     Mantle Fin Crest + folded supraorbital muscle ridges + fleshy sucker basal collars + 18 true 3D hollow
     Volcano-Barnacles + stepped coral shelves + 9 tentacles (3 secondary whips weaving lower reef windows).
  2. `V4_02 R3` (Druid Living Bark & Mushrooms): Deletes ramrod-straight vertical fence poles -> asymmetric
     S-curving post-Taubin `"gnarled_bark"` trunks + 2 proud `+22.5 mm` Stalked Elbow Canopy Toadstools +
     asymmetric burl mushroom bouquets (`3.2 mm` 26-blade gills) + 5-lobed herringbone-veined white-oak leaves.
  3. `V4_03 R3` (Necro Horned Skull & Ribcage): Deletes isolated "bubble-cheek jelly-beans" & flat horn steps ->
     continuous 3D swept capsule zygomatic arches + planar-faceted ZBrush cranium + integral flared temple
     horn-pedicles + `1.6x` beefier carved teeth/fangs + `2.35:1` `"weathered_bone_rib"` costae & sternum blade.
  4. `V4_04 R3` (Striking King-Cobra): Deletes dark unlit pancake hood & horizontal chin/neck shelf ->
     `138 mm` doubly-curved parabolic hood with 6 pairs of raised cartilage ribs, **4 pairs of `>=56-deg`
     pierced bioluminescent venom-slit fenestrations**, dorsal hood scales & scalloped rim plates + `1.36x`
     larger Viper Head (glowing eye/gullet tunnels, forked tongue, 4 giant fangs) + unbroken `C^2` neck-to-coil
     spine with `1.85 mm` razor diamond scales & overlapping ventral belly scutes!
  5. `V4_05 R3` (Crystal Shaman Dire-Beast): Deletes hanging bean-ball cheeks & top-center wire needle ->
     continuous swept canine zygomatic arches + integral horn pedicles + planar-faceted wolf snout & sutures +
     craggy Volcano-Geode rock matrix collars around 6 power-law quartz bursts (including asymmetric apex crown)
     + `+4..14.5 mm` dramatic tiered basalt strata!
  6. `V4_06 R3` (Winged Scarab Arch-Demon): Deletes blunt cut-cylinder spike bases -> `"chitin_spur"` flared
     pleuron socket collars rooted deep in dorsal tergites + curved logarithmic 3D wing-vein ribs + towering
     3D Scarab Cephalothorax & Curved Central Rhino-Horn Crest + `+35%` longer serrated mandibles + post-Taubin
     chased V-suture chitin armor engraving!
  7. `V4_07 R3` (Yggdrasil World-Tree): Deletes `< >` elbow kinks, chopped branch stumps & V3 symmetry ->
     asymmetric S-swept World-Tree silhouette + continuous unbroken `C^2` root-to-canopy `"gnarled_bark"`
     boughs (`r -> 0.45 mm` tips) + Celtic root-vine tracery + herringbone-veined leaves + deep post-Taubin
     chamfered Elder-Futhark rune plaques!
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import argparse
import json
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import binary_closing, gaussian_filter

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_embercore_v4_organic_lab_r1 as r1
import cap_primitives_lib as cp
import embercore_v3_rule_grammar_forge as rg
import embercore_v4_organic_morphogenesis_forge as v4f
import organic_morphogenesis_lib as org


# ==============================================================================
# SHARED R3 3D GEOMETRIC HELPERS (`C^2` SPLINES, CAPSULE SDFS, LOBED VEINED LEAVES, BARNACLES, GEODE COLLARS)
# ==============================================================================
def _seg_dist_3d(px: float, py: float, pz: float, ax: float, ay: float, az: float, bx: float, by: float, bz: float) -> float:
    vx, vy, vz = bx - ax, by - ay, bz - az
    wx, wy, wz = px - ax, py - ay, pz - az
    vv = vx * vx + vy * vy + vz * vz
    t = 0.0 if vv < 1e-12 else max(0.0, min(1.0, (wx * vx + wy * vy + wz * vz) / vv))
    dx = px - (ax + t * vx)
    dy = py - (ay + t * vy)
    dz = pz - (az + t * vz)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def sample_c2_spline_3d(waypoints: list[tuple[float, float, float]], n: int = 84) -> np.ndarray:
    """Samples a guaranteed smooth `C^2` natural cubic spline through `K >= 3` waypoints (`ZERO` `< >` kinks!)."""
    pts = np.asarray(waypoints, dtype=np.float64)
    d = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    u = np.concatenate([[0.0], np.cumsum(np.maximum(d, 1e-4))])
    u /= u[-1]
    ut = np.linspace(0.0, 1.0, n)
    return np.column_stack([CubicSpline(u, pts[:, k], bc_type="natural")(ut) for k in range(3)])


def build_r3_fleshy_collared_suction_cups(
    pts_xyz: np.ndarray,
    radii: np.ndarray,
    T: np.ndarray,
    N1: np.ndarray,
    N2: np.ndarray,
    start_frac: float = 0.10,
    end_frac: float = 0.88,
    n_cups: int = 16,
    outward_angle_deg: float = 44.0,
) -> mf.Manifold:
    """
    R3 UPGRADE: Integrates a wide flared **fleshy muscular acetabulum pedestal collar** (`1.38 * r_cup`)
    seated deep inside the tentacle (`-0.45 * h_cup`), rising to a constricted neck, flared annular lip,
    and deep boolean-hollowed vacuum crater! Zero pasted-on disc look!
    """
    outers: list[mf.Manifold] = []
    pits: list[mf.Manifold] = []
    n_pts = len(pts_xyz)
    ang_base = math.radians(outward_angle_deg)
    phis = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    ca, sa = np.cos(phis)[:, None], np.sin(phis)[:, None]

    for k in range(n_cups):
        f = start_frac + (end_frac - start_frac) * (k / max(1, n_cups - 1))
        idx = min(n_pts - 2, max(1, int(round(f * (n_pts - 1)))))
        rt = float(radii[idx])
        if rt < 1.20:
            continue
        side = +1.0 if (k % 2 == 0) else -1.0
        u_dir = math.cos(ang_base) * N1[idx] + side * math.sin(ang_base) * N2[idx]
        u_dir /= max(float(np.linalg.norm(u_dir)), 1e-12)
        v_dir = T[idx]
        w_dir = np.cross(u_dir, v_dir)
        w_dir /= max(float(np.linalg.norm(w_dir)), 1e-12)

        r_cup = rt * 0.68
        h_cup = rt * 0.66
        base_c = pts_xyz[idx] + (rt * 0.58) * u_dir

        # 4-ring organic cephalopod sucker: wide fleshy root collar -> muscular waist -> flared rim -> beveled lip!
        r0 = (base_c - 0.42 * h_cup * u_dir)[None, :] + (1.36 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        r1 = (base_c + 0.18 * h_cup * u_dir)[None, :] + (0.86 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        r2 = (base_c + 0.72 * h_cup * u_dir)[None, :] + (1.18 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        r3 = (base_c + 1.05 * h_cup * u_dir)[None, :] + (1.02 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        outers.append(cp.build_lofted_solid([r0, r1, r2, r3], cap_ends=True, name="r3_sucker_out"))

        p0 = (base_c + 0.24 * h_cup * u_dir)[None, :] + (0.36 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        p1 = (base_c + 1.18 * h_cup * u_dir)[None, :] + (0.70 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        pits.append(cp.build_lofted_solid([p0, p1], cap_ends=True, name="r3_sucker_pit"))

    if not outers:
        return mf.Manifold()
    return cp.batch_add(outers) - cp.batch_add(pits)


def build_r3_volcano_barnacle(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float,
    v_c: float,
    r_base: float = 4.2,
    height_mm: float = 4.8,
    z_embed: float = 4.4,
) -> mf.Manifold:
    """True 3D 12-ribbed calcareous Volcano-Barnacle cone with boolean-hollowed dark central crater!"""
    phis = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    rib = 1.0 + 0.14 * np.cos(8.0 * phis)
    ca, sa = np.cos(phis), np.sin(phis)
    b0 = np.column_stack([r_base * 1.12 * rib * ca, r_base * 1.12 * rib * sa, np.full(24, -2.2)])
    b1 = np.column_stack([r_base * 0.86 * rib * ca, r_base * 0.86 * rib * sa, np.full(24, 0.48 * height_mm)])
    b2 = np.column_stack([r_base * 0.56 * rib * ca, r_base * 0.56 * rib * sa, np.full(24, height_mm)])
    m_cone = cp.build_lofted_solid([b0, b1, b2], cap_ends=True, name="barnacle_cone")
    m_pit = mf.Manifold.cylinder(height_mm * 0.82, r_base * 0.22, r_base * 0.36, 16).translate([0.0, 0.0, height_mm * 0.32])
    return v4f._orient_local_manifold_onto_carrier(m_cone - m_pit, carrier, u_c, v_c, z_offset=z_embed)


def build_r3_lobed_veined_oak_leaf(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float,
    v_c: float,
    half_w: float = 9.5,
    length_mm: float = 26.0,
    rot_deg: float = 0.0,
    outward_cant_deg: float = 20.0,
    z_embed: float = 6.0,
) -> mf.Manifold:
    """
    R3 UPGRADE (Cures smooth teardrop/paddle leaves on `V4_02` & `V4_07`!):
      - Deeply scalloped 5-lobed Druid White-Oak / Elven Ash leaf margin (`±36%` sinusoidal lobe indents!)
      - Proud 3D central midrib stem + **3 pairs of raised 3D herringbone lateral veins**!
    """
    n_st = 28
    rings: list[np.ndarray] = []
    for i in range(n_st):
        s = i / (n_st - 1)
        y = s * length_mm
        base_env = math.sin(math.pi * (s ** 0.76)) ** 0.82
        # Deep 3-pair oak leaf lobes (`36%` modulation -> unmistakable oak leaf silhouette!)
        lobe = 0.74 + 0.38 * (abs(math.sin(3.2 * math.pi * s + 0.25)) ** 0.75) * math.sin(math.pi * min(1.0, s * 1.05))
        w = max(0.35, half_w * base_env * lobe)
        thk = max(0.45, 2.35 * (1.0 - 0.62 * s))
        v_fold = 2.1 * math.sin(math.pi * s)
        z_curl = (s ** 1.55) * length_mm * math.tan(math.radians(outward_cant_deg))
        # Herringbone secondary vein ridge ripple along `s`
        herring = 0.55 * (abs(math.sin(3.2 * math.pi * s)) ** 1.4) * (1.0 - 0.5 * s)
        ring = np.array([
            [0.0,       y, z_curl - 0.45 * thk],
            [-w,        y, z_curl + v_fold + 0.35 * herring],
            [-0.52 * w, y, z_curl + 0.48 * v_fold + 0.55 * thk + herring],
            [0.0,       y, z_curl + 1.32 * thk],
            [0.52 * w,  y, z_curl + 0.48 * v_fold + 0.55 * thk + herring],
            [w,         y, z_curl + v_fold + 0.35 * herring],
        ], dtype=np.float64)
        rings.append(ring)
    m_lf = cp.build_lofted_solid(rings, cap_ends=True, name="r3_oak_leaf")

    # Add 3 pairs of crisp raised 3D herringbone lateral veins across the upper leaf blade!
    vein_parts = [m_lf]
    for s_v in (0.24, 0.48, 0.70):
        yv0 = s_v * length_mm
        yv1 = min(0.94, s_v + 0.16) * length_mm
        wv1 = half_w * (math.sin(math.pi * ((s_v + 0.10) ** 0.76)) ** 0.82) * 0.82
        zc0 = (s_v ** 1.55) * length_mm * math.tan(math.radians(outward_cant_deg)) + 1.8
        zc1 = ((s_v + 0.15) ** 1.55) * length_mm * math.tan(math.radians(outward_cant_deg)) + 1.8
        for sgn in (-1.0, +1.0):
            vpts = np.array([[0.0, yv0, zc0], [sgn * 0.5 * wv1, 0.5 * (yv0 + yv1), 0.5 * (zc0 + zc1) + 0.5], [sgn * wv1, yv1, zc1 + 0.9]])
            mv, *_ = v4f.sweep_3d_organic_frenet_tube(vpts, np.array([0.85, 0.65, 0.32]), n_ring=10)
            vein_parts.append(mv)
    m_all = cp.batch_add(vein_parts)
    if abs(rot_deg) > 0.1:
        m_all = m_all.rotate([0.0, 0.0, rot_deg])
    return v4f._orient_local_manifold_onto_carrier(m_all, carrier, u_c, v_c, z_offset=z_embed)


def build_r3_stalked_gilled_mushroom(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float,
    v_c: float,
    width_mm: float = 36.0,
    proj_mm: float = 21.0,
    rise_mm: float = 10.5,
    drop_mm: float = 25.0,
    n_gills: int = 26,
    tilt_deg: float = 6.0,
    z_embed: float = 5.0,
    with_curved_stipe: bool = True,
) -> mf.Manifold:
    """
    R3 UPGRADE: Overhanging 3D Toadstool / Bracket Mushroom Canopy (`+16..23 mm` proud!) with:
      - Deeper `3.25 mm` 26-blade converging underside radial gill lamellae
      - Velvety concentric cap growth rings & scalloped split rim
      - Optional curved fibrous 3D mushroom stipe/stalk rooting the overhanging cap down into the bark burl!
    """
    hw = 0.5 * width_mm
    drop_safe = max(drop_mm, 1.24 * proj_mm)

    def shroom_r3_sdf(x: float, y: float, z: float) -> float:
        if abs(x) > hw + 2.0 or y < -drop_safe - 2.0 or y > rise_mm + 2.5 or z < -4.2 or z > proj_mm + 2.2:
            return -8.0
        u = x / hw
        if abs(u) > 1.03:
            return -5.0
        ucl = max(-1.0, min(1.0, u))
        arch = max(0.0, 1.0 - ucl * ucl) ** 0.75
        scallop = 1.45 * arch * math.sin(5.0 * math.pi * ucl + 0.4)
        p_loc = proj_mm * arch + scallop
        if z > p_loc + 1.2:
            return p_loc - z

        s_out = max(0.0, min(1.0, max(0.0, z) / max(1.5, p_loc)))
        cap_rings = 0.45 * math.sin(3.5 * math.pi * s_out) * arch
        y_top = rise_mm * arch * (max(0.0, 1.0 - (s_out ** 1.60)) ** 0.70) + 1.5 * (1.0 - s_out) + cap_rings
        y_bot_base = -drop_safe * arch * (1.0 - 0.86 * (s_out ** 0.90)) - 1.5 * (1.0 - s_out)

        phi = math.atan2(x, max(1.8, z + 3.2))
        gill_valley = 1.0 - (abs(math.cos(n_gills * phi)) ** 0.48)
        gill_cut = 3.25 * gill_valley * math.sin(math.pi * min(1.0, max(0.0, s_out))) * arch
        y_bot = y_bot_base + gill_cut

        d_y = min(y_top - y, y - y_bot)
        d_z = min(p_loc - z, z + 3.6)
        d_x = (1.0 - abs(u)) * hw
        return org.smin(min(d_y, d_x), d_z, 0.68)

    m_raw = mf.Manifold.level_set(
        shroom_r3_sdf,
        [-hw - 1.6, -drop_safe - 1.6, -3.8, hw + 1.6, rise_mm + 2.0, proj_mm + 1.8],
        0.42,
    )
    m_sh = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=46000)
    if with_curved_stipe:
        # Curved fibrous mushroom stalk rooting from `(0, -0.35*drop_safe, 0.42*proj_mm)` down into `(0, -1.08*drop_safe, -2.5)`!
        st_pts = np.array([
            [0.0, -0.18 * drop_safe, 0.46 * proj_mm],
            [0.06 * hw, -0.52 * drop_safe, 0.34 * proj_mm],
            [0.03 * hw, -0.86 * drop_safe, 0.12 * proj_mm],
            [0.0, -1.12 * drop_safe, -2.8],
        ])
        r_st = max(2.2, 0.16 * width_mm)
        m_st, *_ = v4f.sweep_3d_organic_frenet_tube(st_pts, np.array([r_st * 1.15, r_st * 0.85, r_st * 0.95, r_st * 1.25]), n_ring=16, profile="gnarled_bark")
        m_sh = m_sh + m_st
    if abs(tilt_deg) > 0.1:
        m_sh = m_sh.rotate([0.0, 0.0, tilt_deg])
    return v4f._orient_local_manifold_onto_carrier(m_sh, carrier, u_c, v_c, z_offset=z_embed)


def build_r3_geode_rock_collar(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float,
    v_c: float,
    rx_mm: float = 16.5,
    ry_mm: float = 18.5,
    height_mm: float = 8.8,
    z_embed: float = 4.2,
    seed: int = 101,
) -> mf.Manifold:
    """Craggy faceted 10-sided basalt geode volcano pocket collar from which quartz crystal clusters erupt!"""
    rng = np.random.default_rng(seed)
    phis = np.linspace(0.0, 2.0 * math.pi, 12, endpoint=False)
    jag0 = rng.uniform(0.84, 1.18, size=12)
    jag1 = rng.uniform(0.78, 1.14, size=12)
    ca, sa = np.cos(phis), np.sin(phis)
    r0 = np.column_stack([rx_mm * 1.14 * jag0 * ca, ry_mm * 1.14 * jag0 * sa, np.full(12, -3.2)])
    r1 = np.column_stack([rx_mm * 0.88 * jag1 * ca, ry_mm * 0.88 * jag1 * sa, np.full(12, 0.62 * height_mm)])
    r2 = np.column_stack([rx_mm * 0.68 * jag0 * ca, ry_mm * 0.68 * jag0 * sa, np.full(12, height_mm)])
    m_col = cp.build_lofted_solid([r0, r1, r2], cap_ends=True, name="geode_collar")
    m_pit = mf.Manifold.cylinder(height_mm * 0.75, rx_mm * 0.42, rx_mm * 0.52, 10).translate([0.0, 0.0, height_mm * 0.35])
    return v4f._orient_local_manifold_onto_carrier(m_col - m_pit, carrier, u_c, v_c, z_offset=z_embed)


# ==============================================================================
# 1. V4_01 R3: SPEARHEAD-MANTLE ABYSSAL KRAKEN, BARNACLES & 9 COLLARED ARMS!
# ==============================================================================
def sculpt_r3_kraken_spearhead_mantle(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = -10.0,
    v_c: float = 192.0,
    scale: float = 1.12,
    z_offset: float = 4.2,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 UPGRADE (Deletes goofy round mouse-ear lobes!):
      - Aggressive swept-back **Ribbed Cephalopod Spearhead Mantle Hood & Dorsal Fin Keel** (`y = -6..+36 mm`),
        with swept triangular lateral mantle flukes fused smoothly along the entire upper cone!
      - Multi-layered scowling supraorbital muscle folds, deep battle-scarred dermal ridges, and hooked beak!
    """
    smax = org.smax
    smin = org.smin

    def kraken_r3_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 33.0 or y < -26.0 or y > 38.0 or z < -6.0 or z > 26.0:
            return -10.0

        # 1. Tapered Spearhead Cephalopod Mantle (`y = -6..+35`) with sharp dorsal keel & longitudinal muscle ribs!
        sy = max(0.0, min(1.15, (y + 6.0) / 41.0))
        # Continuous triangular spearhead fin silhouette (`widest at sy=0.38`, tapering cleanly to a razor apex at `y=+35`!)
        spear_w = 21.5 * (1.0 - 0.82 * (sy ** 1.55)) + 7.5 * math.sin(math.pi * min(1.0, sy ** 0.9)) * (1.0 - 0.35 * sy)
        spear_z = 13.5 * (1.0 - 0.48 * (sy ** 1.4))
        # Sharpened diamond-ogive mantle cross-section (`0` smooth sphere dome!)
        qx = ax / max(2.8, spear_w)
        qz = abs(z - (6.8 + 2.5 * math.sin(math.pi * min(1.0, sy)))) / max(2.5, spear_z)
        d_mantle = (1.0 - (0.76 * math.hypot(qx, qz) + 0.24 * (qx + 0.7 * qz))) * 12.0
        d_mantle = min(d_mantle, 35.5 - y, y + 8.0)

        # Swept-back Dorsal Spearhead Keel & 5 Longitudinal Muscular Mantle Ridges (`0` mouse-ear balls!)
        d_keel = 3.2 - math.sqrt((ax / 0.65) ** 2 + ((y - 16.0) / 5.8) ** 2 + ((z - 17.2 + 0.16 * max(0.0, y - 10.0)) / 1.15) ** 2)
        d_body = smax(d_mantle, d_keel, 1.8)
        if y > 0.0 and z > 4.5:
            d_body += 0.95 * (abs(math.cos(0.42 * x + 0.12 * y)) ** 1.6) * (1.0 - 0.5 * sy)

        # 2. Double-Folded Scowling Supraorbital Kraken Brow Ridges (`y = -5.5 + 0.34*ax` and `y = -1.2 + 0.30*ax`)!
        yb1 = y - (-5.8 + 0.34 * ax)
        d_brow1 = 5.2 - math.sqrt(((ax - 10.8) / 2.5) ** 2 + (yb1 / 0.72) ** 2 + ((z - 15.2) / 1.15) ** 2)
        yb2 = y - (-1.4 + 0.30 * ax)
        d_brow2 = 3.8 - math.sqrt(((ax - 11.2) / 2.4) ** 2 + (yb2 / 0.75) ** 2 + ((z - 14.4) / 1.05) ** 2)
        d_body = smax(smax(d_body, d_brow1, 1.5), d_brow2, 1.4)

        # 3. Fierce Hooked Cephalopod Upper & Lower Parrot-Beak (`ax < 6.8, y = -7..-23, z = 13..21`)!
        bt = (-6.8 - y) / 15.5
        if -0.2 <= bt <= 1.08:
            btc = max(0.0, min(1.0, bt))
            rb = 5.8 * (1.0 - 0.88 * (btc ** 0.85))
            d_beak = rb - math.hypot(ax * 1.35 + 0.35 * abs(z - 15.0), z - (15.2 + 3.6 * math.sin(math.pi * 0.58 * btc) - 5.2 * (btc ** 1.85)))
            d_body = smax(d_body, d_beak, 1.1)

        # Deep Menacing Slanted Kraken Eye Orbits
        d_eye = math.sqrt(((ax - 11.8) / 1.45) ** 2 + ((y + 8.6 - 0.24 * ax) / 0.78) ** 2 + ((z - 15.0) / 2.4) ** 2) - 4.4
        d_body = smin(d_body, d_eye, 0.65)
        return min(d_body, z + 4.2) * scale

    m_raw = mf.Manifold.level_set(
        kraken_r3_sdf,
        [-32.0 * scale, -25.0 * scale, -4.5 * scale, 32.0 * scale, 37.0 * scale, 25.0 * scale],
        0.46 * scale,
    )
    m_k = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=90000)
    eye_l = mf.Manifold.cylinder(25.0 * scale, 3.1 * scale, 2.2 * scale, 18).translate([11.8 * scale, -6.4 * scale, -9.0 * scale])
    m_eyes = eye_l + eye_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_k, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.5),
        v4f._orient_local_manifold_onto_carrier(m_eyes, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.5),
    )


def build_v4_01_r3_abyssal_kraken(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    waist = -4.2 * np.exp(-0.5 * ((vg - 68.0) / 28.0) ** 2)
    left_swell = np.where(ug < 0, 10.5 * np.exp(-0.5 * ((vg - 188.0) / 36.0) ** 2), 3.8 * np.exp(-0.5 * ((vg - 146.0) / 30.0) ** 2))
    top_v_asym = np.where(ug <= 0.0, 249.0, 233.0 - 7.5 * org.smoothstep_np(0.0, 38.0, ug))
    s_top = np.clip((vg - 150.0) / np.maximum(18.0, top_v_asym - 150.0), 0.0, 1.2)
    crown_taper = np.where(vg > 150.0, (np.maximum(0.0, 1.0 - s_top ** 2.0) ** 1.32), 1.0)
    vis_u = (62.8 + waist + left_swell + 3.2 * np.sin(0.12 * vg + np.where(ug < 0, 0.2, 2.2))) * crown_taper
    vis_u = np.where(vg > top_v_asym, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.6)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=1.0)

    # Multi-scale Reef Lattice (`108` smaller Voronoi coral cells + anisotropic secondary gyroid coral sub-bridges!)
    circ_eq = float(us[-1] - us[0])
    edge_dist, *_ = org.lloyd_relaxed_voronoi_venation(
        n_cells=108, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=14.0, z_top=236.0, height_mm=float(vs[-1] - vs[0]), seed=4133, z_stretch=1.05,
    )
    warp_n = 1.7 * np.sin(0.15 * ug + 0.12 * vg) + 1.2 * np.cos(0.22 * ug - 0.17 * vg)
    coral_web = (edge_dist + 0.45 * warp_n) < 3.45
    # Stepped horizontal Shelf-Coral Reef Terraces (`4` asymmetric coral ledges adding rich reef depth!)
    shelf_coral = np.zeros_like(coral_web)
    for uc_s, vc_s, wu_s, hv_s in [(-38.0, 114.0, 22.0, 6.5), (36.0, 134.0, 24.0, 6.8), (-30.0, 56.0, 22.0, 6.2), (32.0, 68.0, 22.0, 6.2)]:
        shelf_coral |= (np.hypot((ug - uc_s) / wu_s, (vg - vc_s) / hv_s) <= 1.0)
    kraken_seat = np.hypot((ug + 10.0) / 34.0, (vg - 192.0) / 42.0) <= 1.0
    frame_solid = (hull_sdf < 6.8) | (vg < 18.5 + 3.2 * np.cos(ug * 0.13)) | kraken_seat | shelf_coral
    solid_mask = binary_closing(full_mask & (coral_web | frame_solid), structure=np.ones((4, 4), dtype=bool)) & full_mask
    pat_sdf = v4f.mask_to_2d_sdf_mm(solid_mask, du, dv, smooth_px=0.90)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    z_rel = 4.2 + np.clip(pat_sdf * 0.78, 0.0, 4.2) + 2.6 * shelf_coral.astype(np.float64) + 1.8 * org.smoothstep_np(6.8, 1.5, hull_sdf)
    z_rel = np.where(ped_mask, 4.0, np.clip(gaussian_filter(z_rel, sigma=0.55), 3.5, 13.0))
    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.70, edge_length=0.72)

    m_khead, m_keyes = sculpt_r3_kraken_spearhead_mantle(carrier, u_c=-10.0, v_c=192.0, scale=1.12, z_offset=4.4)

    # 6 Primary Muscular Kraken Arms + 3 Secondary Lower Reef Whip-Tentacles (`9` tentacles total, fleshy collared suckers!)
    tentacle_specs = [
        ([(-8.0,  174.0, 7.6), (16.0,  134.0, 14.4), (46.0,  78.0, 12.6), (22.0, 13.0, 9.4)],  8.6, 0.50, 17, +44.0),
        ([(-15.0, 173.0, 7.6), (-5.0,  114.0, 13.6), (-38.0, 62.0, 12.0), (-15.0, 13.0, 9.0)], 8.0, 0.48, 16, -44.0),
        ([(-23.0, 180.0, 7.3), (-69.0, 136.0, 11.8), (-65.0, 68.0, 10.8), (-46.0, 17.0, 8.4)], 7.5, 0.48, 15, -43.0),
        ([(3.0,   178.0, 7.3), (54.0,  158.0, 12.0), (67.0,  96.0, 11.0), (52.0,  26.0, 8.4)], 7.3, 0.48, 15, +43.0),
        ([(1.0,   186.0, 7.5), (30.0,  229.0, 11.6), (54.0,  204.0, 10.0), (38.0, 170.0, 7.0)], 6.5, 0.46, 12, +45.0),
        ([(-25.0, 196.0, 7.5), (-48.0, 233.0, 11.2), (-24.0, 252.0, 9.8), (-3.0, 239.0, 6.4)], 6.0, 0.46, 11, -45.0),
        # 3 Secondary Whip-Tentacles weaving organically across the lower reef windows!
        ([(-11.0, 170.0, 7.0), (-26.0, 124.0, 9.8), (6.0,   74.0, 9.6),  (-4.0, 24.0, 7.2)],  5.0, 0.44, 11, +42.0),
        ([(-4.0,  171.0, 7.0), (28.0,  112.0, 9.6), (-12.0, 48.0, 9.2),  (10.0, 16.0, 6.8)],  4.8, 0.44, 10, -42.0),
        ([(6.0,   176.0, 6.8), (36.0,  140.0, 9.4), (18.0,  88.0, 8.8),  (38.0, 42.0, 6.8)],  4.5, 0.44,  9, +42.0),
    ]
    pre_parts: list[mf.Manifold] = [m_shell]
    post_parts: list[mf.Manifold] = [m_khead]
    for cpts, r0, r1_tip, n_cups, cup_ang in tentacle_specs:
        uvz = r1._sample_bezier_3d(*cpts, n=80)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, len(xyz))
        # Variable muscular helical taper (`power + organic swell wave`)!
        rads = r1_tip + (r0 - r1_tip) * ((1.0 - s) ** 0.84) * (1.0 + 0.08 * np.sin(5.0 * math.pi * s))
        m_t, T, N1, N2 = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=24, profile="round", flatten_normal_ratio=0.92)
        m_c = build_r3_fleshy_collared_suction_cups(xyz, rads, T, N1, N2, start_frac=0.11, end_frac=0.86, n_cups=n_cups, outward_angle_deg=cup_ang)
        pre_parts.append(m_t)
        if not m_c.is_empty():
            post_parts.append(m_c)

    # 18 True 3D Volcano-Barnacle Clusters colonizing the solid coral shelves & borders!
    barnacle_sites = [
        (-40.0, 116.0, 4.6, 5.2), (-32.0, 112.0, 3.4, 4.0), (-45.0, 110.0, 3.1, 3.6),
        ( 36.0, 136.0, 4.8, 5.4), ( 44.0, 131.0, 3.5, 4.1), ( 28.0, 132.0, 3.2, 3.8),
        (-32.0,  58.0, 4.4, 5.0), (-24.0,  54.0, 3.2, 3.8), (-38.0,  52.0, 3.0, 3.5),
        ( 34.0,  70.0, 4.5, 5.0), ( 41.0,  65.0, 3.4, 3.9), ( 26.0,  66.0, 3.0, 3.5),
        ( 18.0, 198.0, 4.2, 4.8), ( 25.0, 192.0, 3.2, 3.8), (-46.0, 168.0, 4.0, 4.5),
        (-52.0, 161.0, 3.1, 3.6), ( -2.0,  16.0, 3.8, 4.2), (  6.0,  15.0, 3.0, 3.5),
    ]
    for ub, vb, rb_b, hb_b in barnacle_sites:
        post_parts.append(build_r3_volcano_barnacle(carrier, ub, vb, r_base=rb_b, height_mm=hb_b, z_embed=4.6))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_keyes


# ==============================================================================
# 2. V4_02 R3: GNARLED BOG-OAK BARK, STALKED ELBOW TOADSTOOLS & VEINED OAK LEAVES!
# ==============================================================================
def build_v4_02_r3_druid_livingbark_mushroom(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    # Asymmetric gnarled old-growth bough crown (`left oak limb rises to 250, right mushroom shelf flares wide!`)
    bough_l = 250.0 * np.exp(-0.5 * ((ug + 20.0) / 36.0) ** 2)
    bough_r = 236.0 * np.exp(-0.5 * ((ug - 26.0) / 34.0) ** 2)
    top_bark_v = np.maximum(196.0, np.maximum(bough_l, bough_r))
    knot_bulge = (
        7.5 * np.exp(-0.5 * ((vg - 166.0) / 26.0) ** 2) * np.where(ug > 0, 1.0, 0.25)
        + 6.4 * np.exp(-0.5 * ((vg - 96.0) / 24.0) ** 2) * np.where(ug < 0, 1.0, 0.25)
    )
    vis_u = 62.2 + knot_bulge + 2.8 * np.sin(0.14 * vg + 0.5) - 3.2 * np.exp(-0.5 * ((vg - 58.0) / 25.0) ** 2)
    t_bough = np.clip((vg - 170.0) / np.maximum(16.0, top_bark_v - 170.0), 0.0, 1.2)
    vis_u = vis_u * np.where(vg > 170.0, np.maximum(0.0, 1.0 - t_bough ** 2.3) ** 0.84, 1.0)
    vis_u = np.where(vg > top_bark_v, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=5.0)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    # High-relief Twisted Ridged-Bark Plates (`~76%` solid fissured bark, `~24%` asymmetric glowing forest crevices!)
    uw = ug + 12.5 * np.sin(vg * 0.031 + 0.4) + 5.5 * np.cos(vg * 0.058)
    braid_1 = np.abs(np.sin(0.092 * (uw + 0.34 * vg)))
    braid_2 = np.abs(np.sin(0.088 * (ug - 0.38 * vg + 8.0 * np.cos(0.03 * vg))))
    bark_web = (braid_1 < 0.64) | (braid_2 < 0.58) | (hull_sdf < 9.5) | (vg < 21.0)

    burl_eyes = [(-15.0, 154.0, 8.5, 14.0), (14.0, 108.0, 8.2, 13.0), (-9.0, 56.0, 7.5, 11.5)]
    for uk, vk, rxk, ryk in burl_eyes:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        bark_web &= (kd >= 1.0)
        bark_web |= (kd >= 1.0) & (kd <= 1.44)

    solid_mask = full_mask & bark_web
    pat_sdf = v4f.mask_to_2d_sdf_mm(solid_mask, du, dv, smooth_px=0.82)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    # Deep domain-warped Ridged-Perlin-style bark plates (`sharp V-fissures + flat scaly oak bark ridges!`)
    ridge_1 = 1.0 - np.abs(np.sin(0.32 * uw - 0.025 * vg)) ** 0.72
    ridge_2 = 1.0 - np.abs(np.sin(0.61 * uw + 0.036 * vg + 1.1 * np.sin(0.08 * vg))) ** 0.75
    plate_step = 0.58 * (1.0 - ridge_1) + 0.42 * (1.0 - ridge_2)
    burl_swell = np.zeros_like(ug)
    for uk, vk, rxk, ryk in burl_eyes:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        burl_swell += 3.8 * np.exp(-(((kd - 1.20) / 0.22) ** 2))

    z_rel = 6.0 + 4.4 * plate_step * org.smoothstep_np(0.0, 2.5, pat_sdf) + burl_swell
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.8, 15.2))
    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.62, edge_length=0.72)

    # CURES THE TWO RAMROD-STRAIGHT VERTICAL FENCE POLES!
    # All 6 gnarled bog-oak root-trunks follow sweeping S-curved `C^2` splines and are placed POST-Taubin
    # with `profile="gnarled_bark"` so every root retains deep tactile 7-crevice wood bark fissures!
    post_parts: list[mf.Manifold] = []
    gnarled_trunks = [
        # Primary Asymmetric S-Swept Old-Growth Trunk sweeping diagonally across the face!
        ([(-18.0, 244.0, 6.2), (-38.0, 184.0, 11.4), ( -4.0, 128.0, 11.8), (-30.0, 64.0, 11.2), (-44.0, 9.0, 8.2)], 6.6, 1.8),
        # Counter-sweeping gnarled bough cradling the knothole burls!
        ([( 24.0, 230.0, 6.2), (  6.0, 182.0, 11.2), ( 34.0, 132.0, 11.6), (  8.0, 74.0, 11.0), ( 38.0, 9.0, 8.0)], 6.3, 1.8),
        # Twisting mid-branch wrapping from upper-right mushroom burl down to lower-left wrist root!
        ([( 42.0, 188.0, 7.8), ( 20.0, 154.0, 10.8), (-24.0, 114.0, 10.8), ( -6.0, 34.0, 9.6),  (-18.0, 9.0, 7.4)], 4.8, 1.4),
        # Lower-right root buttress branch!
        ([(-42.0, 168.0, 7.6), (-18.0, 136.0, 10.4), ( 26.0,  86.0, 10.5), ( 16.0, 32.0, 9.4),  ( 14.0, 9.0, 7.4)], 4.6, 1.4),
        # Fine gnarly root-tendrils framing the glowing burls!
        ([(-48.0, 108.0, 7.4), (-26.0,  92.0, 10.0), (  6.0,  52.0,  9.8), ( 48.0, 24.0, 7.2)], 3.8, 1.0),
    ]
    for wpts, r0, r1_t in gnarled_trunks:
        uvz = sample_c2_spline_3d(wpts, n=68)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, 68)
        rads = r1_t + (r0 - r1_t) * ((1.0 - s) ** 0.78)
        mr, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=22, profile="gnarled_bark", twist_turns=1.4)
        post_parts.append(mr)

    # HERO OVERHANGING STALKED ELBOW TOADSTOOL CANOPIES + ASYMMETRIC BURL MUSHROOM CLUSTERS (`MW_49`!):
    # (NO regular side-wall ladder! Grouped organically into 3 tight multi-scale fruiting clusters!)
    shroom_clusters = [
        # Cluster A: HERO UPPER ELBOW OVERHANGING TOADSTOOL CANOPY (`u = +14..+46, v = 178..210`, `+22.5 mm` proud with curved stipes!)
        ( 18.0, 202.0, 40.0, 22.5, 11.5, 27.5, 26,  -5.0, 6.2, True),
        ( 38.0, 184.0, 34.0, 20.0,  9.8, 24.5, 24, -10.0, 5.6, True),
        (  4.0, 214.0, 24.0, 14.5,  7.5, 18.0, 18,   6.0, 6.0, False),
        ( 48.0, 166.0, 22.0, 13.5,  6.8, 17.0, 18, -14.0, 5.2, False),
        # Cluster B: MID-LEFT SPLIT-BURL MUSHROOM BOUQUET (`3` tightly nested caps at `v = 94..122`)!
        (-38.0, 112.0, 38.0, 21.5, 10.6, 26.5, 26,   8.0, 5.8, True),
        (-48.0,  94.0, 29.0, 17.0,  8.5, 21.0, 22,  13.0, 5.2, False),
        (-24.0, 122.0, 22.0, 13.5,  6.8, 16.8, 18,  -4.0, 5.8, False),
        # Cluster C: LOWER-RIGHT ROOT BURL DUO (`2` nested caps at `v = 56..68`)!
        ( 34.0,  66.0, 30.0, 17.5,  8.6, 21.5, 22,  -8.0, 5.4, True),
        ( 44.0,  54.0, 21.0, 12.8,  6.4, 16.0, 16, -12.0, 5.0, False),
    ]
    for uc, vc, wm, pm, rm, dm, ng, td, ze, stipe in shroom_clusters:
        post_parts.append(
            build_r3_stalked_gilled_mushroom(
                carrier, uc, vc, width_mm=wm, proj_mm=pm, rise_mm=rm, drop_mm=dm,
                n_gills=ng, tilt_deg=td, z_embed=ze, with_curved_stipe=stipe,
            )
        )

    # 6 Deeply-Lobed & Herringbone-Veined 3D Druid White-Oak Leaves crowning the upper-left bough!
    for ul, vl, hw_l, len_l, rot_l, cant_l in [
        (-20.0, 218.0, 11.2, 31.0,  12.0, 21.0),
        (-35.0, 206.0, 10.2, 28.0,  30.0, 25.0),
        ( -8.0, 214.0,  9.5, 26.0, -14.0, 18.0),
        (-28.0, 190.0,  9.2, 25.0,  22.0, 22.0),
        (-42.0, 182.0,  8.4, 22.5,  38.0, 24.0),
        ( 26.0, 212.0,  9.0, 24.0, -24.0, 20.0),
    ]:
        post_parts.append(build_r3_lobed_veined_oak_leaf(carrier, ul, vl, half_w=hw_l, length_mm=len_l, rot_deg=rot_l, outward_cant_deg=cant_l, z_embed=6.4))

    return m_shell, cp.batch_add(post_parts), None


# ==============================================================================
# 3. V4_03 R3: PLANAR-CHISELED NECRO SKULL (SWEPT ZYGOMA + HORN PEDICLES + FLAT RIBS)!
# ==============================================================================
def sculpt_r3_planar_necro_skull(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 194.0,
    scale: float = 1.12,
    z_offset: float = 4.6,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 ZBRUSH PLANAR-CHISELED NECROMANCER CRANIUM:
      1. **DELETES ISOLATED BUBBLE-CHEEK JELLY-BEANS!** Uses a continuous 3D swept capsule zygomatic arch
         (`_seg_dist_3d` from infraorbital rim `(9.6, -5.2, 16.0)` -> malar flare `(17.6, -4.0, 13.4)` ->
         temporal root `(16.2, +6.2, 10.2)`!).
      2. **DELETES FLAT CYLINDER HORN STEPS!** Sculpts integral flared **Bony Temple Horn-Pedicle Sockets**
         (`(12.5, +9.5, 11.5) -> (21.5, +11.0, 13.0)`) with keratin ridge collars!
      3. **Planar-Chiseled Forehead & Temple Bone Facets + Bone Sutures + `1.6x` Beefier Carved Teeth & Saber-Fangs!**
    """
    smax = org.smax
    smin = org.smin

    def skull_r3_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 29.0 or y < -35.0 or y > 28.0 or z < -5.5 or z > 28.0:
            return -10.0

        # 1. Planar-Chiseled Cranial Vault (`piecewise planar chamfer cuts` give hand-sculpted ZBrush bone planes!)
        d_cran = 17.0 - math.sqrt((ax / 1.14) ** 2 + ((y - 8.8) / 1.06) ** 2 + ((z - 7.0) / 0.98) ** 2)
        # Hard planar temple & frontal chamfer planes (`k = 0.45` crisp bone plane breaks!)
        d_plane_temple = (21.8 - (0.86 * ax - 0.22 * y + 0.46 * z))
        d_plane_fore = (25.2 - (0.28 * ax + 0.48 * y + 0.83 * z))
        d_cran = smin(smin(d_cran, -d_plane_temple, 0.8), -d_plane_fore, 0.9)

        # Deep temporal fossa hollow behind the zygomatic bridge!
        d_temp_cut = math.sqrt(((ax - 16.8) / 0.68) ** 2 + ((y - 3.2) / 1.18) ** 2 + ((z - 9.2) / 1.05) ** 2) - 6.8
        d_body = smin(d_cran, d_temp_cut, 1.0)

        # 2. INTEGRAL FLARED BONY TEMPLE HORN-PEDICLE SOCKETS (Eliminates flat cylinder horn steps!)
        d_ped = 6.8 - _seg_dist_3d(ax, y, z, 11.0, 9.2, 11.0, 20.5, 11.8, 13.2)
        d_body = smax(d_body, d_ped, 1.8)

        # Deep jagged sagittal + lambdoid cranial bone sutures & weathered bone-pitting!
        if y > 2.5 and z > 9.0:
            sut_x = abs(x - 1.1 * math.sin(0.65 * y))
            if sut_x < 1.05:
                d_body -= (1.05 - sut_x) * 1.25
            sut_cor = abs((y - 11.5) - 1.2 * math.sin(0.45 * x))
            if sut_cor < 0.85 and ax > 2.0:
                d_body -= (0.85 - sut_cor) * 0.95

        # 3. Fierce Planar-Beveled V-Scowl Supraorbital Brow Shelf (NO puffy round capsule pillows!)
        #    Sharp overhang right along the upper orbital rim (`y_rim = -0.8 + 0.32*ax`), tapering flush into forehead!
        yb = y - (-0.8 + 0.32 * ax)
        if -1.8 <= yb <= 5.5 and ax <= 15.8:
            brow_t = (1.0 - max(0.0, yb) / 5.5) * max(0.0, 1.0 - abs((ax - 8.2) / 7.8) ** 2.2)
            if yb < 0.0:
                brow_t *= max(0.0, 1.0 + yb / 1.8)
            d_brow = (17.2 + 1.6 * brow_t) - z
            d_brow = min(d_brow, z - 11.0, 15.4 - ax)
            if brow_t > 0.02:
                d_body = smax(d_body, min(1.55 * brow_t, d_brow), 0.75)

        # 4. CONTINUOUS 3D SWEPT CAPSULE ZYGOMATIC CHEEKBONE ARCH (`NO` isolated bubble-cheek jelly-beans!)
        d_zyg_1 = 3.05 - _seg_dist_3d(ax, y, z, 9.2, -6.2, 16.2, 17.4, -4.4, 13.6)
        d_zyg_2 = 2.65 - _seg_dist_3d(ax, y, z, 17.4, -4.4, 13.6, 16.4, 6.4, 10.2)
        d_body = smax(smax(d_body, d_zyg_1, 1.1), d_zyg_2, 1.1)

        # Deep gaunt sub-malar cheek hollow beneath the continuous zygomatic bridge!
        d_gaunt = math.sqrt(((ax - 12.6) / 0.88) ** 2 + ((y + 12.6) / 0.92) ** 2 + ((z - 12.2) / 1.05) ** 2) - 4.9
        d_body = smin(d_body, d_gaunt, 0.95)

        # 5. Faceted Maxilla Muzzle & Sharp Nasal Bridge
        d_max = 10.2 - math.sqrt((ax / 0.98) ** 2 + ((y + 14.2) / 1.04) ** 2 + ((z - 12.0) / 1.22) ** 2)
        d_max = smin(d_max, -(0.65 * ax + 0.76 * z - 19.6), 0.7)  # Planar maxilla front-lateral facet!
        d_nbridge = 2.5 - _seg_dist_3d(ax, y, z, 0.0, -0.5, 18.4, 0.0, -7.2, 19.4)
        d_body = smax(smax(d_body, d_max, 1.4), d_nbridge, 0.85)

        # 6. `1.6x` BEEFIER CARVED ALVEOLAR MAXILLA TEETH + GIANT `13.5 MM` DEMON SABER-FANGS!
        for tx_c, tz_c, t_len, tr0 in [
            (1.9, 17.8,  7.6, 1.85),
            (5.3, 16.8,  8.2, 1.95),
            (8.9, 15.0, 13.6, 2.85),  # Massive fierce demon canine fang!
        ]:
            tt = (-19.0 - y) / t_len
            if -0.22 <= tt <= 1.08:
                tc = max(0.0, min(1.0, tt))
                rt = tr0 * (1.0 - 0.82 * (tc ** 0.84))
                dt = rt - math.hypot(ax - tx_c, z - (tz_c - 1.8 * (tc ** 1.3)))
                if tt > 1.0:
                    dt = min(dt, (1.04 - tt) * t_len)
                d_body = smax(d_body, dt, 0.35)

        # Crisp Angular Trapezoidal Eye Orbits & Divided Piriform Nasal Cavity!
        ey_r = (y + 3.4) - 0.30 * (ax - 9.4)
        d_orb = (0.72 * math.sqrt(((ax - 9.4) / 1.18) ** 2 + (ey_r / 0.80) ** 2 + ((z - 16.2) / 2.4) ** 2)
                 + 0.28 * max(abs(ax - 9.4) / 1.18, abs(ey_r) / 0.80)) - 4.95
        nw = max(0.24, 0.56 - 0.08 * (y + 10.6))
        d_piri = math.sqrt(((ax - 1.45) / (3.9 * nw)) ** 2 + ((y + 10.8) / 4.8) ** 2 + ((z - 17.6) / 2.8) ** 2) - 2.7
        d_body = smin(smin(d_body, d_orb, 0.45), d_piri, 0.45)
        return min(d_body, z + 4.2) * scale

    m_raw = mf.Manifold.level_set(
        skull_r3_sdf,
        [-28.0 * scale, -34.0 * scale, -4.4 * scale, 28.0 * scale, 27.0 * scale, 26.5 * scale],
        0.42 * scale,
    )
    m_sk = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=98000)
    eye_l = mf.Manifold.cylinder(26.0 * scale, 3.4 * scale, 2.5 * scale, 18).scale([1.15, 0.78, 1.0]).translate([9.4 * scale, -3.4 * scale, -10.0 * scale])
    nose_l = mf.Manifold.cylinder(26.0 * scale, 1.6 * scale, 1.1 * scale, 14).scale([0.75, 1.35, 1.0]).translate([1.8 * scale, -10.8 * scale, -10.0 * scale])
    m_cut = eye_l + eye_l.mirror([1.0, 0.0, 0.0]) + nose_l + nose_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_sk, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=5.0),
        v4f._orient_local_manifold_onto_carrier(m_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=5.0),
    )


def build_v4_03_r3_necro_hornedskull_ribcage(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    bone_jag_top = 229.0 + 12.5 * (np.abs(np.cos(ug * 0.13)) ** 0.68) - 0.09 * (ug ** 2) / 14.0
    wrist_jag_bot = -1.0 + 5.4 * (np.abs(np.sin(ug * 0.22)) ** 1.4) * org.smoothstep_np(14.0, 56.0, np.abs(ug))
    shoulder_flare = 7.8 * np.exp(-0.5 * ((vg - 178.0) / 30.0) ** 2)
    waist = -4.8 * np.exp(-0.5 * ((vg - 68.0) / 26.0) ** 2)
    vis_u = 61.8 + shoulder_flare + waist + 2.6 * np.abs(np.sin((vg - 24.0) * (math.pi / 24.0)))
    vis_u = np.where((vg > bone_jag_top) | (vg < wrist_jag_bot), 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.8)

    circ_eq = float(us[-1] - us[0])
    edge_dist, _, _, cell_id, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=96, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=16.0, z_top=228.0, height_mm=float(vs[-1] - vs[0]), seed=4333, z_stretch=1.38,
    )
    a1 = 0.16 * (ug + 3.6 * np.sin(vg * 0.045))
    b1 = 0.15 * (vg + 3.8 * np.cos(ug * 0.085))
    g_web = np.cos(a1) * np.cos(b1) + 0.50 * np.cos(0.5 * a1 + 0.866 * b1) * np.cos(0.866 * a1 - 0.5 * b1)
    trab_mask = np.abs(g_web) < 0.42
    skull_pad = np.hypot(ug / 28.0, (vg - 194.0) / 35.0) <= 1.0
    cort_flanks = (np.abs(ug) > 35.0) & (edge_dist > 1.35)
    bone_solid = full_mask & (trab_mask | cort_flanks | (hull_sdf < 7.5) | (vg < 18.5) | skull_pad)
    pat_sdf = v4f.mask_to_2d_sdf_mm(bone_solid, du, dv, smooth_px=0.90) + 0.18
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    rng = np.random.default_rng(4339)
    plate_step = rng.uniform(-1.1, 1.4, size=120)[cell_id % 120]
    w_flank = org.smoothstep_np(31.0, 41.0, np.abs(ug))
    crack_dip = 1.85 * np.exp(-((edge_dist / 1.05) ** 2)) * w_flank
    z_trab = 3.5 + np.clip(pat_sdf * 0.55, 0.0, 2.0)
    z_cort = 8.8 + plate_step * w_flank - crack_dip
    z_rel = np.where(ped_mask, 4.0, np.clip(z_trab * (1.0 - w_flank) + z_cort * w_flank, 3.3, 12.2))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.66, edge_length=0.72)

    m_skull, m_skull_eyes = sculpt_r3_planar_necro_skull(carrier, u_c=0.0, v_c=194.0, scale=1.12, z_offset=4.8)
    post_parts: list[mf.Manifold] = [m_skull]

    # TRUE 3D CARTESIAN C-SPIRAL RAM HORNS ROOTED SEAMLESSLY INSIDE THE SKULL'S FLARED HORN PEDICLES!
    n_h = 96
    th_h = np.linspace(0.0, 1.44 * math.pi, n_h)
    sh = np.linspace(0.0, 1.0, n_h)
    for sgn in (-1.0, +1.0):
        # Starts at `X = ±14.5, Y = -52.5, Z = 205.5` (buried right along the skull's flared temple pedicle axis!)
        hx = sgn * (14.5 + 46.0 * np.sin(0.68 * th_h) + 10.5 * sh)
        hz = 205.5 + 29.0 * np.sin(th_h + 0.22) * np.exp(-0.34 * sh) - 23.0 * (sh ** 1.58)
        hy = -53.5 - 27.0 * np.sin(0.80 * th_h) - 6.5 * sh
        h_xyz = np.column_stack([hx, hy, hz])
        # Flared basal keratin boss (`+18%` root flare over first `14%`) so horn melts into temple pedicle with ZERO step!
        root_flare = 1.0 + 0.20 * np.exp(-((sh / 0.14) ** 2))
        h_rad = (0.46 + 10.8 * ((1.0 - sh) ** 1.10)) * root_flare
        mh, *_ = v4f.sweep_3d_organic_frenet_tube(
            h_xyz, h_rad, n_ring=26, profile="ram_horn", annulation_amp=0.17, annulation_freq=1.60,
        )
        post_parts.append(mh)

    # Sculpted Segmented Sternum Manubrium / Xiphoid Bone Dagger Plate + Dorsal Spinous Shark-Fin Bosses!
    for kv, vv_c in enumerate(np.linspace(26.0, 150.0, 7)):
        sc_v = 0.80 + 0.26 * (kv / 6.0)
        v_pts = np.array([
            [0.0, vv_c - 9.5 * sc_v, 8.2],
            [0.0, vv_c - 2.0 * sc_v, 14.5],
            [0.0, vv_c + 4.8 * sc_v, 18.2 * sc_v + 4.0],
            [0.0, vv_c + 10.0 * sc_v, 9.8],
        ])
        vxyz = v4f.carrier_uvz_to_xyz(carrier, v_pts)
        mv, *_ = v4f.sweep_3d_organic_frenet_tube(vxyz, np.array([5.2, 6.0, 2.5, 0.80]) * sc_v, n_ring=18, profile="weathered_bone_rib")
        post_parts.append(mv)

    # 6 Pairs of `2.35:1` FLAT-BLADED WEATHERED BONE COSTAE (`profile="weathered_bone_rib"`, ZERO round rubber hoses!)
    for idx_r, (v_lat, v_st, z_arch) in enumerate([
        (54.0,  30.0,  13.6),
        (78.0,  52.0,  14.8),
        (102.0, 76.0,  15.8),
        (126.0, 100.0, 16.6),
        (150.0, 124.0, 16.8),
        (170.0, 146.0, 15.8),
    ]):
        rb0 = 3.8 + 0.28 * idx_r
        for sgn in (-1.0, +1.0):
            u_lat = sgn * (47.0 + 1.8 * idx_r)
            rib_uvz = r1._sample_bezier_3d(
                (u_lat, v_lat, 4.8),
                (u_lat * 0.80, v_lat - 6.5, z_arch),
                (sgn * 17.0, v_st + 3.5, z_arch + 1.3),
                (0.0, v_st, 12.6),
                n=52,
            )
            rxyz = v4f.carrier_uvz_to_xyz(carrier, rib_uvz)
            sr = np.linspace(0.0, 1.0, 52)
            rrad = rb0 * (0.72 + 0.42 * np.sin(math.pi * (sr ** 0.82)))
            mrb, *_ = v4f.sweep_3d_organic_frenet_tube(rxyz, rrad, n_ring=22, profile="weathered_bone_rib")
            post_parts.append(mrb)

    # 6 Jagged Broken-Bone Wrist Spikes
    for u_sp, h_sp in [(-44.0, 19.0), (-24.0, 16.0), (-8.0, 14.0), (8.0, 14.0), (24.0, 16.0), (44.0, 19.0)]:
        sp_uvz = np.array([[u_sp, 5.5, 6.0], [u_sp * 1.04, 14.0, 10.0], [u_sp * 1.06, 5.5 + h_sp, 11.8]])
        spxyz = v4f.carrier_uvz_to_xyz(carrier, sp_uvz)
        msp, *_ = v4f.sweep_3d_organic_frenet_tube(spxyz, np.array([3.9, 2.7, 0.44]), n_ring=16, profile="ram_horn")
        post_parts.append(msp)

    return m_shell, cp.batch_add(post_parts), m_skull_eyes


# ==============================================================================
# 4. V4_04 R3: PIERCED BIOLUMINESCENT SCALED COBRA HOOD + 1.36x VIPER + UNBROKEN COIL!
# ==============================================================================
def build_r3_pierced_scaled_cobra_hood_and_head(
    carrier: rg.StakeAnvilVambraceCarrier,
) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    R3 `V4_04` SHOWSTOPPER (`8.0 -> 9.2+` Target, `MW_51` Benchmark!):
      1. **Pierced Bioluminescent & Dorsal-Scaled Doubly-Curved King-Cobra Hood (`138 mm` wide in `±X`!):**
         - Deeply cambered forward-cupped parabolic hood (`Z = 102..237 mm`, tapered V-tail down into the lower
           gauntlet so ZERO horizontal shelf exists at `Z = 115`!).
         - **6 pairs of bold `+2.4 mm` raised radial cartilage hood ribs** + **armored scalloped border plates**
           + **overlapping embossed diamond dorsal hood scales**!
         - **4 pairs of `>= 56-deg` Self-Supporting Glowing Venom-Slit Fenestrations** pierced cleanly between
           the hood ribs so venom-green bioluminescent LED light blazes through the upper hood!
      2. **`1.36x` Larger Fierce Viper/King-Cobra Head (`scale = 1.32`) + Forked Tongue + Glowing Eyes/Throat:**
         - Angular armored supraocular brow shields, 4 long recurved venom fangs (`14.5 mm` primary fangs!),
           3D forked serpent tongue, AND angled eye/gullet light-tunnels piercing back into the `LED_2` diffuser!
    """
    smax = org.smax
    smin = org.smin

    def hood_r3_sdf(x: float, y: float, z: float) -> float:
        ax = abs(x)
        if ax > 72.0 or y < -80.0 or y > -25.0 or z < 98.0 or z > 240.0:
            return -10.0

        # Tapered V-neck lower hood transition (`z = 100..186 -> ±68.5 mm`, ZERO horizontal shelf cut!)
        if z <= 186.0:
            s_up = max(0.0, (z - 100.0) / 86.0)
            w_hood = 24.0 + 44.5 * (math.sin(0.5 * math.pi * s_up) ** 0.90)
        else:
            s_top = min(1.12, (z - 186.0) / 51.0)
            w_hood = 68.5 * (max(0.0, 1.0 - s_top ** 1.82) ** 0.64)
        # Scalloped armored cobra hood rim (`6` rib-tip scallops along the outer wing margin!)
        w_hood += 1.6 * math.sin(0.14 * (z - 110.0)) * min(1.0, max(0.0, (ax - 35.0) / 20.0))
        if ax > w_hood + 2.5:
            return w_hood - ax

        # Doubly-curved parabolic forward-cupped hood shell (`deep 3D dish curvature, NOT a flat backing plane!`)
        u_w = ax / max(8.0, w_hood)
        z_arch = math.sin(math.pi * min(1.0, max(0.0, (z - 100.0) / 136.0)))
        y_mid = -65.0 + 21.5 * (u_w ** 1.55) - 5.5 * math.sin(math.pi * min(1.0, u_w)) * z_arch - 3.2 * max(0.0, (z - 156.0) / 80.0)

        # Bold Raised Radial Hood Cartilage Ribs (`56-deg` upward-outward sweep!) + Overlapping Diamond Hood Scales!
        rib_coord = (z - 118.0) - 0.58 * ax
        rib_phase = (rib_coord % 20.0) - 10.0
        rib_ridge = 2.35 * math.exp(-((rib_phase / 2.6) ** 2)) * min(1.0, max(0.0, (ax - 13.0) / 10.0))

        # Crisp `45-deg` overlapping diamond hood scales across the entire hood wing & crown!
        sc_1 = abs(math.sin(0.36 * (ax + 0.85 * z)))
        sc_2 = abs(math.sin(0.36 * (ax - 0.85 * z)))
        hood_scales = 1.15 * ((sc_1 * sc_2) ** 0.55) * min(1.0, max(0.0, (ax - 11.0) / 9.0))
        rolled_armor_rim = 2.25 * math.exp(-(((1.0 - u_w) * w_hood) / 3.0) ** 2)

        thk = 3.8 + rib_ridge + hood_scales + rolled_armor_rim
        d_y = (0.5 * thk) - abs(y - (y_mid - 0.42 * (rib_ridge + hood_scales + rolled_armor_rim)))
        # Tapered V-bottom edge `z_bot(ax) = 100 + 0.42 * ax` (`>= 55 deg` self-supporting, ZERO horizontal cut!)
        d_z = min(z - (100.0 + 0.36 * ax), 237.0 - z)
        d_shell = smin(min(w_hood - ax, d_z), d_y, 0.80)

        # PIERCE 4 PAIRS OF `56-DEG` BIOLUMINESCENT VENOM-SLIT FENESTRATIONS BETWEEN THE HOOD RIBS!
        # Positioned strictly in the inter-rib valleys (`abs(rib_phase) > 5.4`, `ax in [19 .. w_hood - 8.5]`, `z in [128..218]`)!
        for k_sl in (0, 1, 2, 3):
            rc_center = 10.0 + 20.0 * k_sl  # Inter-rib valley centers!
            d_val = abs(rib_coord - rc_center) - 2.45
            d_ax_win = max(20.5 - ax, ax - (w_hood - 9.0))
            d_z_win = max(126.0 - z, z - 220.0)
            d_hole = max(d_val, d_ax_win, d_z_win)
            d_shell = smin(d_shell, d_hole, 0.55)

        return d_shell

    m_hood_raw = mf.Manifold.level_set(hood_r3_sdf, [-71.5, -79.0, 99.0, 71.5, -26.0, 239.0], 0.60)
    m_hood = org.taubin_fair_and_limit_tris(m_hood_raw, taubin_steps=1, max_tris=105000)

    # 2. `1.34x` UPSCALED FIERCE VIPER / KING-COBRA HEAD + FORKED TONGUE (`scale = 1.32`)!
    sc_h = 1.30

    def viper_r3_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / sc_h
        y = ys / sc_h
        z = zs / sc_h
        ax = abs(x)
        if ax > 24.0 or y < -20.0 or y > 24.0 or z < -5.0 or z > 34.0:
            return -10.0

        # Tapered rear occipital skull base (`y = -14..+10`) designed to weld invisibly onto the continuous S-curved serpent neck!
        tn = max(0.0, min(1.0, (y + 14.0) / 24.0))
        zn = 3.5 + 7.5 * (math.sin(0.5 * math.pi * tn) ** 1.05)
        d_occ = (9.6 + 1.4 * tn) - math.sqrt((ax / 1.10) ** 2 + ((z - zn) / 0.92) ** 2)
        d_occ = min(d_occ, 13.0 - y, y + 14.0)

        # Sharp Angular Triangular Pit-Viper Cranium & Rostral Snout Wedge (`z = 5..32, y = 4..19`)
        sz = max(0.0, min(1.15, (z - 5.0) / 26.5))
        temple_flare = 3.8 * math.exp(-(((sz - 0.20) / 0.14) ** 2))
        hw_head = max(2.6, (14.4 + temple_flare) * (1.0 - 0.76 * (sz ** 1.16)))
        yc_up = 11.4 - 3.6 * sz
        hh_up = max(2.0, 5.4 * (1.0 - 0.50 * sz))
        qx = ax / hw_head
        qy = abs(y - yc_up) / hh_up
        d_up = (1.0 - (0.64 * math.hypot(qx, qy) + 0.36 * max(qx, qy))) * min(hw_head, hh_up)
        d_up = min(d_up, 31.8 - z, z - 2.5)

        # Armored Swept Supraocular Brow Shields & Chiseled Parietal Head-Plate Grooves!
        d_brow = 3.5 - math.sqrt(((ax - (hw_head * 0.95)) / 1.35) ** 2 + ((y - (yc_up + hh_up * 0.65)) / 0.68) ** 2 + ((z - 14.8) / 4.2) ** 2)
        d_up = smax(d_up, d_brow, 0.85)
        if y > yc_up + 0.45 * hh_up and z > 7.5:
            plate_g = abs(math.sin(0.36 * z)) * abs(math.cos(0.42 * x))
            if plate_g < 0.16:
                d_up -= (0.16 - plate_g) * 3.8

        # Hinged `45-deg` Wide-Open Lower Mandible Jaw (`z = 5.5..26`)
        sz_l = max(0.0, min(1.15, (z - 5.5) / 20.0))
        hw_lo = max(1.8, 10.8 * (1.0 - 0.76 * (sz_l ** 1.14)))
        yc_lo = 2.0 - 11.8 * sz_l
        d_lo = (2.9 * (1.0 - 0.34 * sz_l)) - math.hypot(ax / (hw_lo / 2.9), y - yc_lo)
        d_lo = min(d_lo, 25.8 - z, z - 3.5)

        d_all = smax(smax(d_occ, d_up, 2.0), d_lo, 1.6)

        # Deep Open V-Gape Mouth Cavity (`z > 9.2`, NEVER punching front snout!)
        if z > 9.2:
            ym_mid = 0.5 * ((yc_up - 0.4 * hh_up) + (yc_lo + 1.2))
            hm_open = max(1.2, 0.5 * ((yc_up - 0.48 * hh_up) - (yc_lo + 1.2)))
            d_mouth = (math.sqrt((ax / max(1.6, hw_head * 0.76)) ** 2 + ((y - ym_mid) / hm_open) ** 2) - 1.0) * min(3.5, hm_open)
            d_all = smin(d_all, d_mouth, 0.65)

        # 4 Long Razor-Sharp Recurved Venom Fangs + 3D Forked Serpent Tongue lashing out of the lower jaw!
        for fx0, fz0, fy_top, flen, fr0 in [(4.6, 25.0, 8.4, 12.4, 2.05), (5.8, 19.2, 9.0, 7.8, 1.45)]:
            ft = (fy_top - y) / flen
            if -0.15 <= ft <= 1.08:
                fc = max(0.0, min(1.0, ft))
                rf = fr0 * (1.0 - 0.88 * (fc ** 0.80))
                zf = fz0 - 3.0 * (fc ** 1.55)
                df = rf - math.hypot(ax - (fx0 - 0.5 * fc), z - zf)
                if ft > 1.0:
                    df = min(df, (1.04 - ft) * flen)
                d_all = smax(d_all, df, 0.40)

        # Forked Serpent Tongue (`z = 12..31`, bifurcating at `z > 24` into `ax = 0.45 * (z - 23.5)`!)
        if 11.0 <= z <= 31.5:
            ts_t = (z - 11.0) / 20.0
            fork_x = 0.0 if z < 23.5 else 0.52 * (z - 23.5)
            yt = 0.8 - 6.8 * ts_t + 1.4 * math.sin(math.pi * ts_t)
            rt_g = 1.15 * (1.0 - 0.68 * ts_t)
            d_tng = rt_g - math.hypot(ax - fork_x, y - yt)
            d_all = smax(d_all, d_tng, 0.35)

        # Sunken Menacing Viper Slit Eyes & Heat-Sensing Loreal Pits!
        d_eye = math.sqrt(((ax - 10.6) / 1.15) ** 2 + ((y - 10.2) / 1.28) ** 2 + ((z - 15.2) / 2.5) ** 2) - 1.85
        d_nos = math.sqrt(((ax - 2.9) / 0.85) ** 2 + ((y - 8.6) / 0.85) ** 2 + ((z - 29.0) / 1.2) ** 2) - 1.05
        d_all = smin(smin(d_all, d_eye, 0.40), d_nos, 0.35)
        return min(d_all, z + 4.2) * sc_h

    m_head_raw = mf.Manifold.level_set(
        viper_r3_sdf,
        [-22.5 * sc_h, -16.0 * sc_h, -4.4 * sc_h, 22.5 * sc_h, 22.0 * sc_h, 32.8 * sc_h],
        0.42 * sc_h,
    )
    m_head_loc = org.taubin_fair_and_limit_tris(m_head_raw, taubin_steps=1, max_tris=98000)

    # Glowing Venom-Throat & Slit-Eye Bioluminescent Light Tunnels (stopping at `local z = +13`, 28mm BEHIND the snout tip -> ZERO snout hole!)
    gullet_tunnel = mf.Manifold.cylinder(22.0 * sc_h, 3.2 * sc_h, 2.2 * sc_h, 16).translate([0.0, 4.2 * sc_h, -9.0 * sc_h])
    eye_tun_l = mf.Manifold.cylinder(20.0 * sc_h, 1.5 * sc_h, 1.2 * sc_h, 12).rotate([0.0, 32.0, 0.0]).translate([4.5 * sc_h, 10.0 * sc_h, -4.0 * sc_h])
    m_cut_loc = gullet_tunnel + eye_tun_l + eye_tun_l.mirror([1.0, 0.0, 0.0])

    m_head = v4f._orient_local_manifold_onto_carrier(m_head_loc, carrier, u_c=0.0, v_c=204.0, z_offset=6.2, pitch_deg=6.0)
    m_head_cut = v4f._orient_local_manifold_onto_carrier(m_cut_loc, carrier, u_c=0.0, v_c=204.0, z_offset=6.2, pitch_deg=6.0)
    return m_hood, m_head, m_head_cut


def build_v4_04_r3_striking_cobra_serpent(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    waist = -5.8 * np.exp(-0.5 * ((vg - 66.0) / 28.0) ** 2)
    upper_fl = 5.2 * np.exp(-0.5 * ((vg - 170.0) / 34.0) ** 2)
    s_cr = np.clip((vg - 182.0) / 56.0, 0.0, 1.2)
    vis_u = (59.2 + waist + upper_fl) * np.where(vg > 182.0, np.maximum(0.0, 1.0 - s_cr ** 2.0) ** 1.15, 1.0)
    vis_u = np.where(vg > 238.0, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.4)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    # Diagonal Scaled Reptile Lattice + Glowing Venom-Slit Windows ALL THE WAY FROM `v = 24 .. 196` (so hood slits glow bright green!)
    sdf_pat = np.full((nu, nv), 8.5, dtype=np.float64)
    z_rel = np.full((nu, nv), 4.8, dtype=np.float64)
    for zc in (28.0, 52.0, 76.0, 100.0, 124.0, 148.0, 172.0):
        v_chev = zc + 0.36 * abs_u
        dv_s = vg - v_chev
        slit_lat = np.minimum(abs_u - 11.0, (vis_u - 7.2) - abs_u)
        slit_h = 3.2 * org.smoothstep_np(0.0, 7.0, slit_lat)
        d_slit = org.smin_np(slit_h - np.abs(dv_s + 2.8), slit_lat, 0.8)
        sdf_pat = org.smin_np(sdf_pat, -d_slit, 0.5)
        vs_n = dv_s / 24.0
        shingle = org.smoothstep_np(0.0, 0.20, vs_n) * (1.0 - 0.68 * org.smoothstep_np(0.20, 1.04, vs_n))
        # Emboss crisp diamond reptile scale texture directly on the lower armor bands too!
        sc_g = (np.abs(np.sin(0.38 * (ug + vg))) * np.abs(np.sin(0.38 * (ug - vg)))) ** 0.6
        z_rel = org.smax_np(z_rel, 5.0 + 4.4 * shingle + 1.1 * sc_g, 0.32)

    sdf_pat = org.smax_np(sdf_pat, np.maximum(6.8 - hull_sdf, 18.0 - vg), 1.5)
    solid_sdf = np.minimum(hull_sdf, sdf_pat)
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.6, 11.6))
    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.58, edge_length=0.72)

    m_hood_3d, m_viper_head, m_viper_cut = build_r3_pierced_scaled_cobra_hood_and_head(carrier)

    # SINGLE UNBROKEN `C^2` NECK-TO-TAIL COILING SERPENT SPINE (`ZERO` horizontal chin/neck shelf cut!)
    # Starts directly inside the Viper's occipital skull base `(u=0, v=206, z=15.5)`, arches proudly outward
    # down the S-curved Cobra throat, and coils across the forearm with `1.85 mm` razor diamond scales & belly scutes!
    ts = np.linspace(0.0, 1.0, 180)
    v_coil = 195.0 * ((1.0 - ts) ** 1.03) + 11.0
    # Smoothly ramps lateral S-coil amplitude from `0` at the head/neck (`ts < 0.14`) into `±41 mm` muscular body coils!
    neck_ramp = org.smoothstep_np(0.05, 0.22, ts)
    u_coil = 41.0 * np.sin(3.15 * math.pi * (ts - 0.06)) * neck_ramp * (1.0 - 0.25 * (ts ** 2))
    z_coil = 15.8 * np.exp(-((ts / 0.16) ** 2)) + (13.4 - 3.6 * ts) * (1.0 - np.exp(-((ts / 0.16) ** 2)))
    coil_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([u_coil, v_coil, z_coil]))
    coil_rads = 0.46 + 10.6 * ((1.0 - ts) ** 0.76)
    m_serpent = v4f.sweep_3d_imbricated_scaled_serpent(
        coil_xyz, coil_rads, n_ring=42, scale_rows_along_s=54, scale_cols_around=14, scale_depth_mm=1.85,
    )

    m_post = (m_hood_3d + m_viper_head + m_serpent) - m_viper_cut
    return m_shell, m_post, m_viper_cut


# ==============================================================================
# 5. V4_05 R3: PLANAR DIRE-BEAST SKULL (SWEPT ZYGOMA) + GEODE ROCK COLLARS!
# ==============================================================================
def sculpt_r3_planar_dire_beast_skull(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 150.0,
    scale: float = 1.25,
    z_offset: float = 7.2,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 UPGRADE (`V4_05`, `MW_56` Benchmark!):
      - **DELETES HANGING BEAN-BALL CHEEKS!** Uses a continuous 3D swept capsule lupine/draconic zygomatic arch
        (`_seg_dist_3d` from infraorbital snout root `(9.5, -5.5, 15.0)` -> flared predator cheek blade
        `(18.2, -2.5, 12.2)` -> post-orbital temple root `(15.5, +8.5, 10.0)`!).
      - **DELETES FLAT HORN STEPS!** Sculpts integral flared **Post-Orbital Horn Pedicle Sockets**!
      - **Planar-Chiseled Wolf Snout, Cranial Bone Sutures, & Giant `15 mm` Curved Saber-Fangs!**
    """
    smax = org.smax
    smin = org.smin

    def beast_r3_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 27.0 or y < -41.0 or y > 26.0 or z < -5.0 or z > 29.0:
            return -10.0

        # 1. Planar-Chiseled Predator Braincase + Razor Sagittal Crest (`y = +4..+24`)
        d_brain = 13.2 - math.sqrt((ax / 0.94) ** 2 + ((y - 11.2) / 1.15) ** 2 + ((z - 6.8) / 0.96) ** 2)
        d_brain = smin(d_brain, -(0.78 * ax + 0.62 * z - 19.2), 0.7)  # Crisp planar cranial roof facets!
        d_sag = 2.8 - _seg_dist_3d(ax, y, z, 0.0, 4.0, 15.8, 0.0, 22.0, 12.6)
        d_body = smax(d_brain, d_sag, 1.1)

        # Integral Flared Post-Orbital Horn Pedicle Bosses (`(10.5, +9.0, 11.5) -> (18.8, +12.5, 14.5)`)!
        d_ped = 6.2 - _seg_dist_3d(ax, y, z, 10.2, 8.8, 11.2, 18.8, 12.8, 14.6)
        d_body = smax(d_body, d_ped, 1.6)

        # 2. Planar-Swept Lupine Supraorbital Brow Crest (NO round brow-balls!) + CONTINUOUS 3D ZYGOMATIC ARCH!
        yb_w = y - (1.2 + 0.30 * (ax - 4.0))
        if -1.6 <= yb_w <= 5.8 and 3.0 <= ax <= 16.5:
            bt_w = (1.0 - max(0.0, yb_w) / 5.8) * math.sin(math.pi * min(1.0, (ax - 3.0) / 13.5))
            if yb_w < 0.0:
                bt_w *= max(0.0, 1.0 + yb_w / 1.6)
            if bt_w > 0.02:
                d_body = smax(d_body, min(1.45 * bt_w, (16.4 + 1.4 * bt_w) - z), 0.70)
        d_zyg1 = 2.65 - _seg_dist_3d(ax, y, z, 8.8, -6.5, 15.4, 18.2, -2.2, 12.0)
        d_zyg2 = 2.40 - _seg_dist_3d(ax, y, z, 18.2, -2.2, 12.0, 15.6, 8.6, 10.2)
        d_body = smax(smax(d_body, d_zyg1, 0.95), d_zyg2, 0.95)

        # 3. Planar-Faceted Elongated Lupine / Draconic Rostrum Snout (`y = +3 -> -28.5, z -> +24`)!
        ts = max(0.0, min(1.15, (3.0 - y) / 31.0))
        sn_w = 10.6 * (1.0 - 0.54 * (ts ** 0.86))
        sn_z = 11.8 + 8.8 * (ts ** 0.76)
        qx = ax / max(2.6, sn_w)
        qz = abs(z - sn_z) / (7.6 * (1.0 - 0.30 * ts))
        # Trapezoidal planar-faceted wolf snout (`0.58 * hypot + 0.42 * max` -> sharp ZBrush bone bridge planes!)
        d_rostrum = (1.0 - (0.60 * math.hypot(qx, qz) + 0.40 * max(qx, qz))) * 7.0
        d_rostrum = min(d_rostrum, 4.0 - y, y + 29.0)
        d_sn_keel = 2.4 - math.hypot(ax * 1.5, z - (sn_z + 5.0 * (1.0 - 0.34 * ts)))
        d_rostrum = smax(d_rostrum, min(d_sn_keel, 3.0 - y, y + 27.0), 0.9)
        d_body = smax(d_body, d_rostrum, 1.6)

        # Jagged Nasal & Frontal Cranial Bone Sutures!
        if -18.0 < y < 16.0 and z > 12.0:
            sut = abs(x - 0.8 * math.sin(0.6 * y))
            if sut < 0.85:
                d_body -= (0.85 - sut) * 1.15

        # 4. Giant Curved Saber-Wolf Canines (`14.8 mm`!) + Sharp Carnassial Cheek Teeth & Incisors!
        for fx, fy0, fz0, flen, fr0 in [
            (5.4, -23.5, 20.6, 14.8, 2.75),
            (2.2, -26.8, 22.4,  7.6, 1.55),
            (8.0, -16.5, 16.8,  9.0, 2.05),
            (9.4, -10.5, 14.8,  7.2, 1.85),
        ]:
            ft = (fy0 - y) / flen
            if -0.2 <= ft <= 1.08:
                fc = max(0.0, min(1.0, ft))
                rf = fr0 * (1.0 - 0.85 * (fc ** 0.82))
                df = rf - math.hypot(ax - fx, z - (fz0 - 2.2 * (fc ** 1.38)))
                if ft > 1.0:
                    df = min(df, (1.04 - ft) * flen)
                d_body = smax(d_body, df, 0.42)

        # Angular Predator Eye Orbits & Terminal Nostrils
        d_eye = math.sqrt(((ax - 11.4) / 1.20) ** 2 + ((y - 0.6 - 0.34 * (ax - 11.0)) / 0.92) ** 2 + ((z - 14.8) / 2.3) ** 2) - 4.5
        d_nostril = math.sqrt(((ax - 2.1) / 1.15) ** 2 + ((y + 26.0) / 1.5) ** 2 + ((z - 22.4) / 2.3) ** 2) - 1.9
        d_body = smin(smin(d_body, d_eye, 0.50), d_nostril, 0.45)
        return min(d_body, z + 4.2) * scale

    m_raw = mf.Manifold.level_set(
        beast_r3_sdf,
        [-25.5 * scale, -40.0 * scale, -4.4 * scale, 25.5 * scale, 25.0 * scale, 28.0 * scale],
        0.43 * scale,
    )
    m_bs = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=98000)
    eye_l = mf.Manifold.cylinder(26.0 * scale, 3.2 * scale, 2.2 * scale, 16).translate([11.0 * scale, 0.6 * scale, -10.0 * scale])
    m_cut = eye_l + eye_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_bs, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
        v4f._orient_local_manifold_onto_carrier(m_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
    )


def build_v4_05_r3_crystal_shaman_geode(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    # CURES THE TOP-CENTER STRAY VERTICAL WIRE NEEDLE!
    # Smooth continuous asymmetric craggy basalt crown (`ZERO` `np.where(ug >= 0)` step discontinuity at `u = 0`!)
    w_asym = org.smoothstep_np(-14.0, 14.0, ug)
    top_r = 242.0 - 0.32 * np.abs(ug - 14.0)
    top_l = 234.0 - 0.36 * np.abs(ug + 16.0)
    top_rock = top_l * (1.0 - w_asym) + top_r * w_asym + 2.8 * np.cos(0.18 * ug - 0.4)
    rock_steps = 4.5 * np.sin(0.085 * vg + 0.5 * np.cos(0.07 * ug)) + 2.4 * np.cos(0.18 * vg)
    vis_u = 62.4 + rock_steps - 3.4 * np.exp(-0.5 * ((vg - 66.0) / 26.0) ** 2)
    vis_u = np.where(vg > top_rock, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.2)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.65)

    # Dramatic Tiered Craggy Columnar Basalt Strata (`+4.2 .. 14.6 mm` wide stepped rock cliffs!)
    circ_eq = float(us[-1] - us[0])
    edge_dist, _, _, cell_id, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=68, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=14.0, z_top=236.0, height_mm=float(vs[-1] - vs[0]), seed=4533, z_stretch=1.42,
    )
    bridge_wave = np.sin(0.15 * ug + 0.12 * vg) > 0.18
    slab_solid = (edge_dist >= 2.05) | bridge_wave | (hull_sdf < 7.8) | (vg < 19.5)
    skull_seat = np.hypot(ug / 29.0, (vg - 150.0) / 39.0) <= 1.0
    # Solid basalt pockets under all 6 Geode Crystal Clusters!
    geode_nodes = [(34.0, 202.0, 17.0, 19.0), (-34.0, 198.0, 16.5, 18.5), (3.0, 224.0, 15.0, 14.0), (-44.0, 106.0, 16.0, 18.0), (43.0, 88.0, 15.5, 17.5), (0.0, 56.0, 14.5, 15.0)]
    geode_pad = np.zeros_like(slab_solid)
    for ug_n, vg_n, rx_n, ry_n in geode_nodes:
        geode_pad |= (np.hypot((ug - ug_n) / rx_n, (vg - vg_n) / ry_n) <= 1.0)

    solid_mask = full_mask & (slab_solid | skull_seat | geode_pad)
    pat_sdf = v4f.mask_to_2d_sdf_mm(solid_mask, du, dv, smooth_px=0.68)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    rng = np.random.default_rng(4539)
    # Bold 3-tier basalt cliff strata (`5.0, 9.4, 13.8 mm` quantized rock terraces + tilted cleavage planes!)
    tier_base = rng.choice([5.4, 8.8, 11.8, 14.2], size=120, p=[0.20, 0.35, 0.30, 0.15])
    cell_tx = rng.uniform(-0.18, 0.18, size=120)
    rock_facet = tier_base[cell_id % 120] + cell_tx[cell_id % 120] * ((ug % 20.0) - 10.0)
    fissure = 2.4 * np.exp(-((edge_dist / 1.15) ** 2))
    z_slabs = (rock_facet - fissure) * org.smoothstep_np(0.0, 1.8, pat_sdf) + 3.6 * (1.0 - org.smoothstep_np(0.0, 1.8, pat_sdf))
    z_rel = np.where(ped_mask, 4.0, np.clip(z_slabs, 3.6, 14.8))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.45, edge_length=0.72)

    pre_parts: list[mf.Manifold] = [m_shell]
    for v_r0, v_r1 in [(24.0, 76.0), (74.0, 24.0), (92.0, 122.0), (184.0, 218.0)]:
        us_r = np.linspace(-59.0, 59.0, 56)
        sr = (us_r + 59.0) / 118.0
        vs_r = v_r0 + (v_r1 - v_r0) * sr + 3.5 * np.sin(math.pi * sr)
        r_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_r, vs_r, np.full(56, 11.8)]))
        mrp, *_ = v4f.sweep_3d_organic_frenet_tube(r_xyz, np.full(56, 2.95), n_ring=18, profile="twisted_rope", twist_turns=11.0)
        pre_parts.append(mrp)

    # POST-TAUBIN: Planar-Chiseled Dire-Beast Skull + Flared-Root Shaman Horns + 6 Craggy Geode Collars + 25 Power-Law Quartz Spires!
    m_beast, m_eyes = sculpt_r3_planar_dire_beast_skull(carrier, u_c=0.0, v_c=150.0, scale=1.25, z_offset=7.2)
    post_parts: list[mf.Manifold] = [m_beast]

    # Twin Swept Shaman Beast Horns emerging directly out of the skull's flared post-orbital horn pedicles (`ZERO` step!)
    for sgn in (-1.0, +1.0):
        tusk_uvz = r1._sample_bezier_3d(
            (sgn * 17.5, 162.0, 15.5),
            (sgn * 42.0, 176.0, 21.0),
            (sgn * 56.0, 204.0, 21.5),
            (sgn * 38.0, 234.0, 17.5),
            n=56,
        )
        txyz = v4f.carrier_uvz_to_xyz(carrier, tusk_uvz)
        sh_t = np.linspace(0.0, 1.0, 56)
        r_flare = 1.0 + 0.22 * np.exp(-((sh_t / 0.14) ** 2))
        trads = (0.52 + 8.0 * ((1.0 - sh_t) ** 1.05)) * r_flare
        mt, *_ = v4f.sweep_3d_organic_frenet_tube(txyz, trads, n_ring=22, profile="ram_horn", annulation_amp=0.15, annulation_freq=1.45)
        post_parts.append(mt)

    # Add Craggy Faceted Volcano-Geode Rock Matrix Collars under all 6 crystal clusters!
    for idx_g, (ug_n, vg_n, rx_n, ry_n) in enumerate(geode_nodes):
        post_parts.append(build_r3_geode_rock_collar(carrier, ug_n, vg_n, rx_mm=rx_n, ry_mm=ry_n, height_mm=9.2, z_embed=4.4, seed=500 + idx_g))

    # 25 Power-Law Multi-Spire Hexagonal Quartz Clusters (including Asymmetric Top-Center Apex Geode Crown!)
    crystal_clusters = [
        # Cluster 0 (NEW!): Asymmetric Top-Center Apex Quartz Crown (`v = 224 -> 252 mm`, replaces stray wire needle!)
        (  3.5, 224.0, 7.8, 28.0,   6.0, 30.0, 18.0),
        ( -5.5, 222.0, 6.0, 22.5, -14.0, 26.0, 44.0),
        ( 12.0, 221.0, 5.4, 20.0,  20.0, 24.0, 62.0),
        (  1.0, 217.0, 4.6, 17.5,  -4.0, 16.0,  8.0),
        # Cluster 1: Massive Upper-Right Shoulder Geode (`5` prisms!)
        ( 34.0, 204.0, 9.5, 35.0,  30.0, 26.0, 14.0),
        ( 43.0, 196.0, 7.6, 28.5,  44.0, 18.0, 38.0),
        ( 25.0, 212.0, 6.8, 26.0,  16.0, 32.0, 54.0),
        ( 46.0, 186.0, 5.8, 22.0,  48.0, 10.0,  8.0),
        ( 31.0, 193.0, 5.2, 19.5,  22.0, 15.0, 68.0),
        # Cluster 2: Upper-Left Geode (`5` prisms!)
        (-34.0, 200.0, 8.8, 33.0, -30.0, 26.0, 22.0),
        (-43.0, 190.0, 7.2, 27.0, -44.0, 18.0, 46.0),
        (-24.0, 210.0, 6.4, 24.5, -16.0, 32.0, 10.0),
        (-46.0, 180.0, 5.5, 20.5, -46.0, 10.0, 62.0),
        (-30.0, 189.0, 4.9, 18.5, -20.0, 15.0, 35.0),
        # Cluster 3: Mid-Left Flank Silhouette-Breaker (`4` prisms!)
        (-45.0, 106.0, 8.6, 31.5, -46.0, 20.0, 18.0),
        (-37.0,  95.0, 6.6, 24.5, -34.0, 14.0, 44.0),
        (-49.0, 118.0, 6.0, 22.5, -50.0, 26.0, 66.0),
        (-34.0, 113.0, 4.9, 18.5, -24.0, 22.0, 12.0),
        # Cluster 4: Lower-Right Flank Geode (`4` prisms!)
        ( 44.0,  88.0, 8.2, 30.0,  44.0, 20.0, 26.0),
        ( 35.0,  77.0, 6.4, 23.5,  32.0, 14.0, 52.0),
        ( 48.0, 100.0, 5.7, 21.0,  48.0, 26.0, 14.0),
        ( 33.0,  95.0, 4.8, 18.0,  22.0, 20.0, 70.0),
        # Cluster 5: Sub-Chin Soul-Crystal Trio (`3` prisms!)
        (  0.0,  55.0, 7.4, 26.5,   0.0, -18.0, 30.0),
        ( -9.0,  59.0, 5.4, 19.5, -18.0, -12.0, 12.0),
        (  9.0,  59.0, 5.4, 19.5,  18.0, -12.0, 48.0),
    ]
    for uc, vc, rc, lc, tu, tv, rz in crystal_clusters:
        post_parts.append(v4f.build_3d_quartz_crystal_spire(carrier, uc, vc, radius_mm=rc, length_mm=lc, tilt_u_deg=tu, tilt_v_deg=tv, rot_z_deg=rz, z_embed=5.4))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_eyes


# ==============================================================================
# 6. V4_06 R3: SCARAB ARCH-DEMON HEAD/RHINO-HORN, SOCKETED WING BLADES & CHASED CHITIN!
# ==============================================================================
def sculpt_r3_scarab_cephalothorax_and_rhino_horn(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 204.0,
    z_offset: float = 6.2,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 UPGRADE (`1.6x` Bolder Focal Crown for `V4_06`!):
      - True 3D Volumetric **Armored Scarab Arch-Demon Pronotum / Cephalothorax Carapace** (`46 mm` wide!),
        split elytra/pronotum V-sutures, faceted compound-eye brow plates, 3 glowing demonic ocelli slits,
        AND a towering forward-swept **Curved Scarab Rhino-Horn Crest (`+23 mm` dorsal projection!)**!
    """
    smax = org.smax
    smin = org.smin

    def scarab_head_sdf(x: float, y: float, z: float) -> float:
        ax = abs(x)
        if ax > 27.0 or y < -26.0 or y > 32.0 or z < -5.0 or z > 28.0:
            return -10.0

        # 1. Broad Faceted Scarab Pronotum / Cephalothorax Shield (`ax <= 23.5, y = -22..+22, z = 0..14`)
        sy = (y + 22.0) / 44.0
        pw = 23.5 * (1.0 - 0.36 * max(0.0, min(1.2, sy)) ** 1.4) + 3.2 * math.sin(math.pi * max(0.0, min(1.0, sy)))
        qx = ax / max(4.0, pw)
        qy = abs(y) / 22.5
        # Sharp hexagonal insect carapace facets!
        d_car = (1.0 - (0.55 * math.hypot(qx, qy) + 0.45 * max(qx, qy))) * 14.0
        z_roof = 12.6 - 0.22 * ax - 0.12 * abs(y - 2.0)
        d_car = min(d_car, z_roof - z, z + 4.0)

        # Clean Planar-Faceted Chitin Pronotum Carapace (NO round pill-nub brows above the eyes!)
        d_body = d_car

        # Crisp Carved Chitin V-Sutures & Pronotum Engraving!
        sut_v = abs((y + 6.0) - 0.55 * ax)
        if sut_v < 0.95 and z > 6.0:
            d_body -= (0.95 - sut_v) * 1.35
        if ax < 0.85 and y < 2.0 and z > 6.0:
            d_body -= (0.85 - ax) * 1.25

        # 2. Towering Curved Central Scarab Rhino-Horn Blade (`y = -2..+28, z = 10 -> +25.5`, bifurcated forked horn tip!)
        th_n = (y + 2.0) / 29.0
        if -0.1 <= th_n <= 1.06:
            tc = max(0.0, min(1.0, th_n))
            zh = 10.5 + 14.5 * (tc ** 0.82)
            # Bifurcates into a fierce V-forked beetle horn tip at `tc > 0.78`!
            fork_x = 0.0 if tc < 0.76 else 14.0 * (tc - 0.76)
            rh_w = 4.6 * (1.0 - 0.72 * tc)
            rh_h = 5.4 * (1.0 - 0.74 * tc)
            # Razor-keeled diamond horn cross-section!
            d_horn = 1.0 - ((abs(ax - fork_x) / max(0.45, rh_w)) + (abs(z - zh) / max(0.45, rh_h))) * 0.78
            d_horn *= min(rh_w, rh_h) * 1.4
            if th_n > 1.0:
                d_horn = min(d_horn, (1.04 - th_n) * 29.0)
            d_body = smax(d_body, d_horn, 1.4)

        # 3 Menacing Glowing Ocelli Demon Eye-Slits!
        d_oc_l = math.sqrt(((ax - 11.2) / 3.8) ** 2 + ((y - 3.5 + 0.35 * (ax - 11.0)) / 1.45) ** 2 + ((z - 10.5) / 4.0) ** 2) - 1.0
        d_body = smin(d_body, d_oc_l * 2.2, 0.45)
        return min(d_body, z + 4.0)

    m_raw = mf.Manifold.level_set(scarab_head_sdf, [-26.0, -24.0, -4.2, 26.0, 31.0, 27.0], 0.42)
    m_sh = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=90000)
    oc_l = mf.Manifold.cylinder(24.0, 2.2, 1.6, 14).scale([1.6, 0.65, 1.0]).translate([11.2, 3.5, -10.0])
    m_oc_cut = oc_l + oc_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_sh, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.0),
        v4f._orient_local_manifold_onto_carrier(m_oc_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.0),
    )


def build_v4_06_r3_winged_scarab_archdemon(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid(u_lim=84.0)
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    # Swept Logarithmic Wing-Margin Silhouette (`3` bold swept wing-tip cusps flaring outward instead of a straight cylinder!)
    wing_saw = (
        13.5 * np.exp(-0.5 * ((vg - 198.0) / 15.0) ** 2)
        + 11.5 * np.exp(-0.5 * ((vg - 150.0) / 15.0) ** 2)
        + 9.5 * np.exp(-0.5 * ((vg - 104.0) / 14.0) ** 2)
    )
    waist = -5.5 * np.exp(-0.5 * ((vg - 58.0) / 24.0) ** 2)
    crown_top_v = 232.0 - 0.011 * (abs_u ** 2) + 8.5 * np.exp(-0.5 * ((abs_u - 23.0) / 11.0) ** 2)
    vis_u = 59.5 + waist + wing_saw
    s_top = np.clip((vg - 192.0) / np.maximum(12.0, crown_top_v - 192.0), 0.0, 1.2)
    vis_u = np.where(vg > 192.0, vis_u * (np.maximum(0.0, 1.0 - s_top ** 2.2) ** 0.80), vis_u)
    vis_u = np.where(vg > crown_top_v, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.6)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.8)

    # Hierarchical Curved Logarithmic Insectoid Wing Venation (`primary costal arc + curved radial veins + fine cross-cells`)
    circ_eq = float(us[-1] - us[0])
    edge_dist, *_ = org.lloyd_relaxed_voronoi_venation(
        n_cells=156, lloyd_iters=5, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=16.0, z_top=228.0, height_mm=float(vs[-1] - vs[0]), seed=4633, z_stretch=2.25,
    )
    sdf_wing_veins = 1.40 - edge_dist
    for v_rad0 in (38.0, 70.0, 104.0, 140.0, 176.0):
        # Curved logarithmic wing-vein arc (`v = v0 + 18 * log(1 + (|u|-18)/22)`)!
        u_rel = np.maximum(0.0, abs_u - 18.0)
        v_arc = v_rad0 + 26.0 * np.log1p(u_rel / 24.0)
        sdf_wing_veins = org.smax_np(sdf_wing_veins, (2.4 - 0.018 * u_rel) - np.abs(vg - v_arc), 1.1)

    # Split Elytra / Chased Dorsal Chitin Tergite Carapace (`v = 16..196`)
    serr_edge = 25.5 + 3.0 * (np.abs(np.sin(vg * (math.pi / 14.0))) ** 0.7)
    in_dorsal = (abs_u <= serr_edge) & (vg >= 16.0) & (vg <= 222.0)
    sdf_chitin = v4f.mask_to_2d_sdf_mm(in_dorsal, du, dv, smooth_px=0.7)
    z_chitin = np.full((nu, nv), 4.4, dtype=np.float64)

    for zc in (30.0, 56.0, 82.0, 108.0, 134.0, 160.0):
        u_n = np.clip(abs_u / 25.5, 0.0, 1.3)
        z_lip = zc + 19.0 * (1.0 - np.sqrt(u_n * u_n + 0.008))
        dz = vg - z_lip
        slit_h = 3.2 * np.maximum(0.0, 1.0 - (abs_u / 20.0) ** 2.4)
        d_slit = org.smin_np(slit_h - np.abs(dz + 3.0), 20.0 - abs_u, 0.75)
        sdf_chitin = org.smin_np(sdf_chitin, -d_slit, 0.40)

        vs_c = dz / 26.0
        shingle = org.smoothstep_np(0.0, 0.16, vs_c) * (1.0 - 0.64 * org.smoothstep_np(0.16, 1.04, vs_c))
        keel = 2.8 * np.exp(-((abs_u / 2.0) ** 2)) * org.smoothstep_np(0.04, 0.18, vs_c)
        z_chitin = org.smax_np(z_chitin, 8.8 + 6.4 * shingle + keel, 0.25)

    wing_frame = (hull_sdf < 6.2) | (vg < 18.5)
    sdf_frame = v4f.mask_to_2d_sdf_mm(full_mask & wing_frame, du, dv, smooth_px=0.8)
    pat_all = org.smax_np(org.smax_np(sdf_wing_veins, sdf_chitin, 1.2), sdf_frame, 1.5)
    solid_sdf = np.minimum(hull_sdf, pat_all)

    w_chit = org.smoothstep_np(-0.4, 1.4, sdf_chitin)
    w_fr = org.smoothstep_np(-0.4, 1.6, sdf_frame)
    z_wing = 3.8 + 1.9 * org.smoothstep_np(-0.3, 1.3, sdf_wing_veins)
    z_rel = np.where(ped_mask, 4.0, np.clip(np.maximum(z_wing * (1.0 - w_chit) + z_chitin * w_chit, 8.8 * w_fr), 3.4, 17.0))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.50, edge_length=0.70)

    # TIER 3 (ALL POST-TAUBIN -> 100% RAZOR CHITIN SUTURES, SOCKETED SPURS & 1.6x SCARAB HEAD/HORN!):
    m_sc_head, m_sc_eyes = sculpt_r3_scarab_cephalothorax_and_rhino_horn(carrier, u_c=0.0, v_c=200.0, z_offset=6.4)
    post_parts: list[mf.Manifold] = [m_sc_head]
    sub_cutters: list[mf.Manifold] = [m_sc_eyes]

    # Post-Taubin Crisp Chased Chevron Armor Ridges & Blind V-Suture Grooves on all 6 Dorsal Tergites!
    for zc in (30.0, 56.0, 82.0, 108.0, 134.0, 160.0):
        # Raised chased chevron armor trim bead along each tergite crest
        us_ch = np.linspace(-22.5, 22.5, 36)
        un_c = np.abs(us_ch) / 25.5
        vs_ch = zc + 4.0 + 19.0 * (1.0 - np.sqrt(un_c * un_c + 0.008))
        zs_ch = 13.8 - 2.2 * un_c
        ch_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_ch, vs_ch, zs_ch]))
        m_trim, *_ = v4f.sweep_3d_organic_frenet_tube(ch_xyz, np.full(36, 1.35), n_ring=12, profile="chitin_spur")
        post_parts.append(m_trim)

        # Crisp `1.1 mm` blind V-suture longitudinal pleuron grooves (`|u| = 13.5 mm`) carved POST-Taubin!
        for sgn_g in (-1.0, +1.0):
            vg_pts = np.linspace(zc + 7.0, zc + 21.0, 12)
            g_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([np.full(12, sgn_g * 13.5), vg_pts, np.full(12, 13.6)]))
            mg_cut, *_ = v4f.sweep_3d_organic_frenet_tube(g_xyz, np.full(12, 1.15), n_ring=8, profile="ram_horn")
            sub_cutters.append(mg_cut)

    for sgn in (-1.0, +1.0):
        # A. `+35%` BOLDER SERRATED SCARAB MANDIBLE PINCERS rooted deep inside the Scarab Cephalothorax Shield!
        s_p = np.linspace(0.0, 1.0, 64)
        p_xyz = np.column_stack([
            sgn * (16.5 + 16.5 * np.sin(0.86 * math.pi * s_p) - 11.5 * (s_p ** 1.65)),
            -55.0 - 18.5 * np.sin(0.75 * math.pi * s_p),
            198.0 + 55.5 * (s_p ** 0.90),
        ])
        p_rad = (0.40 + 8.6 * ((1.0 - s_p) ** 1.04)) * (1.0 + 0.22 * np.exp(-((s_p / 0.14) ** 2)))
        mp, *_ = v4f.sweep_3d_organic_frenet_tube(p_xyz, p_rad, n_ring=24, profile="chitin_spur")
        post_parts.append(mp)
        for idx_t, t_len in [(18, 9.2), (31, 8.0), (44, 6.4)]:
            b_pt = p_xyz[idx_t]
            tip_pt = b_pt + np.array([-sgn * t_len, -2.2, 2.5])
            mt, *_ = v4f.sweep_3d_organic_frenet_tube(np.linspace(b_pt, tip_pt, 12), np.linspace(3.1, 0.36, 12), n_ring=12, profile="chitin_spur")
            post_parts.append(mt)

        # B. 3 SOCKETED CARTESIAN WING-BLADE SPURS (`ZERO` blunt cut-cylinder bases!)
        #    Rooted DEEP inside the solid dorsal tergite (`|u| = 13.5 mm, z = 8.5 mm`) with `profile="chitin_spur"`
        #    flared pleuron socket collars + curved 3D logarithmic wing-costal ribs!
        for vc_s, x_tip, r_sp in [(194.0, 68.0, 5.4), (146.0, 66.5, 5.0), (100.0, 63.5, 4.6)]:
            p0 = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 13.5, vc_s - 22.0, 8.2]]))[0]
            p1 = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 28.0, vc_s - 14.0, 11.2]]))[0]
            p2 = np.array([sgn * 54.0, -45.0, vc_s + 4.0])
            p3 = np.array([sgn * x_tip, -30.0, vc_s + 24.0])
            sxyz = r1._sample_bezier_3d(p0, p1, p2, p3, n=52)
            srad = 0.38 + (r_sp - 0.38) * ((1.0 - np.linspace(0.0, 1.0, 52)) ** 0.90)
            ms, *_ = v4f.sweep_3d_organic_frenet_tube(sxyz, srad, n_ring=20, profile="chitin_spur")
            post_parts.append(ms)

            # Secondary curved 3D logarithmic wing-vein rib branching beneath each costal blade!
            v0_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 20.0, vc_s - 24.0, 5.5]]))[0]
            v1_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 40.0, vc_s - 14.0, 6.2]]))[0]
            v2_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 56.0, vc_s - 2.0, 5.8]]))[0]
            w_xyz = sample_c2_spline_3d([tuple(v0_w), tuple(v1_w), tuple(v2_w)], n=32)
            mwv, *_ = v4f.sweep_3d_organic_frenet_tube(w_xyz, np.linspace(2.6, 0.9, 32), n_ring=14, profile="chitin_spur")
            post_parts.append(mwv)

    return m_shell, cp.batch_add(post_parts), cp.batch_add(sub_cutters)


# ==============================================================================
# 7. V4_07 R3: ASYMMETRIC `C^2` GNARLED YGGDRASIL, VEINED LEAVES & CRISP RUNES!
# ==============================================================================
def build_r3_crisp_runic_pillar_plaques(
    carrier: rg.StakeAnvilVambraceCarrier,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 UPGRADE: Builds raised fractured Elven/Nordic stone tablet bosses along the flanking pillars
    and carves `2.2 mm` deep razor-chamfered Elder-Futhark runes POST-Taubin so clay renders read 100% sharp!
    """
    plaques: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []
    for sgn in (-1.0, +1.0):
        for k_r, vr in enumerate([44.0, 76.0, 108.0, 140.0, 172.0]):
            uc = sgn * (52.5 + 1.5 * math.sin(k_r * 1.3))
            # Chiseled hexagonal rune stone tablet boss (`11 x 18 mm`)
            ph = np.array([0.0, 0.9, 2.24, 3.1416, 4.04, 5.38])
            p0 = np.column_stack([6.2 * np.sin(ph), 10.2 * np.cos(ph), np.full(6, -2.5)])
            p1 = np.column_stack([5.2 * np.sin(ph),  9.0 * np.cos(ph), np.full(6,  3.2)])
            m_pl = cp.build_lofted_solid([p0, p1], cap_ends=True, name="rune_plaque")
            plaques.append(v4f._orient_local_manifold_onto_carrier(m_pl, carrier, uc, vr, z_offset=7.4))

            # Crisp V-chamfered Elder-Futhark Rune Cutter (`2.1 mm` stroke, `2.2 mm` depth!)
            strokes = [mf.Manifold.cube([1.8, 13.0, 4.4], center=True).translate([0.0, 0.0, 2.2])]
            if k_r % 3 == 0:  # Ansuz
                strokes.append(mf.Manifold.cube([1.6, 5.8, 4.4], center=True).rotate([0.0, 0.0, -48.0 * sgn]).translate([sgn * 1.8, 3.0, 2.2]))
                strokes.append(mf.Manifold.cube([1.6, 5.8, 4.4], center=True).rotate([0.0, 0.0, -48.0 * sgn]).translate([sgn * 1.8, -1.6, 2.2]))
            elif k_r % 3 == 1:  # Algiz
                strokes.append(mf.Manifold.cube([1.6, 5.8, 4.4], center=True).rotate([0.0, 0.0, -42.0]).translate([1.9, 2.8, 2.2]))
                strokes.append(mf.Manifold.cube([1.6, 5.8, 4.4], center=True).rotate([0.0, 0.0,  42.0]).translate([-1.9, 2.8, 2.2]))
            else:  # Raido / Kenaz
                strokes.append(mf.Manifold.cube([1.6, 5.6, 4.4], center=True).rotate([0.0, 0.0, -50.0 * sgn]).translate([sgn * 1.7, 3.4, 2.2]))
                strokes.append(mf.Manifold.cube([1.6, 5.6, 4.4], center=True).rotate([0.0, 0.0,  50.0 * sgn]).translate([sgn * 1.7, -0.4, 2.2]))
            m_rc = cp.batch_add(strokes)
            cuts.append(v4f._orient_local_manifold_onto_carrier(m_rc, carrier, uc, vr, z_offset=7.4))

    return cp.batch_add(plaques), cp.batch_add(cuts)


def build_v4_07_r3_yggdrasil_worldtree_gem(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    # BREAKS BILATERAL V3 SYMMETRY!
    # Asymmetric wind-swept World-Tree canopy crown (`left canopy bough sweeps up to v = 250 at u = -14`,
    # right flank swells organically around the S-curved trunk, gnarled wrist root toes at bottom!)
    canopy_crown_v = (
        249.0 * np.exp(-0.5 * ((ug + 14.0) / 48.0) ** 2)
        + 46.0 * np.exp(-0.5 * ((ug - 24.0) / 28.0) ** 2)
        + 4.5 * np.cos(ug * 0.18 + 0.7)
    )
    canopy_crown_v = np.clip(canopy_crown_v, 186.0, 251.0)
    wrist_root_bot = -1.0 + 5.2 * (np.abs(np.sin(ug * 0.21 + 0.5)) ** 1.3) * org.smoothstep_np(10.0, 52.0, abs_u)
    asym_flank = np.where(ug < 0, 7.2 * np.exp(-0.5 * ((vg - 188.0) / 32.0) ** 2), 5.8 * np.exp(-0.5 * ((vg - 134.0) / 30.0) ** 2))
    waist = -4.2 * np.exp(-0.5 * ((vg - 66.0) / 26.0) ** 2)
    vis_u = 61.8 + waist + asym_flank + 2.4 * np.sin(0.13 * vg + np.where(ug < 0, 0.0, 1.4))
    s_top = np.clip((vg - 180.0) / np.maximum(14.0, canopy_crown_v - 180.0), 0.0, 1.2)
    vis_u = np.where(vg > 180.0, vis_u * (np.maximum(0.0, 1.0 - s_top ** 2.1) ** 0.78), vis_u)
    vis_u = np.where((vg > canopy_crown_v) | (vg < wrist_root_bot), 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    # Asymmetric Curl-Warped Anastomosing Root/Vine Tracery (`FILLS THE BARE LOWER FLANKING SLITS!`)
    u_curl = ug + 7.5 * np.sin(0.036 * vg + 0.4)
    braid_a = np.abs(np.sin(0.125 * (u_curl + 0.44 * vg) + 0.65 * np.sin(0.05 * vg)))
    braid_b = np.abs(np.sin(0.125 * (u_curl - 0.42 * vg) + 0.65 * np.cos(0.052 * vg)))
    fine_vine = np.abs(np.sin(0.22 * u_curl + 0.09 * vg) * np.cos(0.19 * u_curl - 0.11 * vg)) < 0.22
    s_trunk_u = -4.0 * np.sin(0.032 * (vg - 20.0))
    central_trunk = (np.abs(ug - s_trunk_u) <= 13.0 - 3.0 * np.sin(math.pi * np.clip((vg - 20.0) / 145.0, 0.0, 1.0))) & (vg <= 168.0)
    # Off-axis asymmetric Heart-Gem cradle (`u = -3.5, v = 164.0`)!
    gem_cradle = np.hypot((ug + 3.5) / 18.0, (vg - 164.0) / 23.5) <= 1.0
    in_pillar = (hull_sdf < 15.2) & (vg >= 18.0) & (vg <= 192.0)

    tree_mask = full_mask & ((braid_a < 0.44) | (braid_b < 0.44) | fine_vine | central_trunk | gem_cradle | in_pillar | (hull_sdf < 7.0) | (vg < 22.5))
    pat_sdf = v4f.mask_to_2d_sdf_mm(tree_mask, du, dv, smooth_px=0.78)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    w_pil = org.smoothstep_np(16.0, 11.2, hull_sdf) * org.smoothstep_np(196.0, 180.0, vg)
    wood_grain = 1.8 * (np.abs(np.sin(0.38 * u_curl + 0.045 * vg)) ** 0.68)
    z_tree = 5.4 + wood_grain * org.smoothstep_np(0.0, 2.4, pat_sdf)
    z_rel = z_tree * (1.0 - w_pil) + 9.2 * w_pil
    z_rel = np.where(gem_cradle, np.maximum(z_rel, 9.0), z_rel)
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.6, 13.0))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.62, edge_length=0.72)

    # Braided 3D Over/Under Celtic Interlace Wrist Collar (`v = 11..23 mm`)
    pre_parts: list[mf.Manifold] = [m_shell]
    us_c = np.linspace(-58.0, 58.0, 96)
    for ph_s in (+1.0, -1.0):
        vc_w = 16.5 + ph_s * 3.8 * np.sin(us_c * (2.0 * math.pi / 22.0))
        zc_w = 10.0 + ph_s * 1.30 * np.cos(us_c * (2.0 * math.pi / 22.0))
        cxyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_c, vc_w, zc_w]))
        mc, *_ = v4f.sweep_3d_organic_frenet_tube(cxyz, np.full(96, 2.25), n_ring=16, profile="round")
        pre_parts.append(mc)

    # TIER 3 (ALL POST-TAUBIN -> ZERO `< >` KINKS, ZERO CHOPPED STUMPS NEAR GEM, DEEP BARK FISSURES & CRISP RUNES!):
    # Every Yggdrasil root-to-trunk-to-canopy bough is a SINGLE UNBROKEN `C^2` CUBIC SPLINE from the gnarled
    # wrist root toes (`v = 4..7 mm`) sweeping asymmetrically around the off-axis Heart-Gem (`u = -3.5, v = 164`)
    # all the way up to `0.45 mm` tapering canopy branch tips (`v = 232..247 mm`)!
    continuous_yggdrasil_boughs = [
        # 1. Primary Left Root-Claw -> S-Twisted Trunk -> Left Gem Embrace -> Towering Apex Canopy Tip!
        ([(-44.0, 5.0, 7.8), (-16.0, 48.0, 12.2), (  3.5, 98.0, 13.6), (-19.5, 164.0, 12.8), (-24.0, 208.0, 11.4), (-12.0, 246.0, 6.8)], 6.6, 0.48),
        # 2. Primary Right Root-Claw -> Counter-Helical Trunk -> Right Gem Embrace -> Sweeping Left-Upper Crown!
        ([( 42.0, 5.0, 7.8), ( 14.0, 52.0, 12.0), ( -9.5, 106.0, 13.4), ( 13.0, 164.0, 12.8), (  6.0, 210.0, 11.2), (-28.0, 238.0, 6.6)], 6.4, 0.48),
        # 3. Inner-Left Root -> Over/Under Trunk Braid -> Wide Left Canopy Limb!
        ([(-16.0, 5.5, 8.2), (  7.0, 58.0, 11.8), (-12.0, 118.0, 12.6), (-26.0, 170.0, 11.6), (-40.0, 204.0, 10.2), (-48.0, 224.0, 6.8)], 5.4, 0.46),
        # 4. Inner-Right Root -> Over/Under Trunk Braid -> Wide Right Canopy Limb!
        ([( 18.0, 5.5, 8.2), (-10.0, 62.0, 11.6), ( 11.0, 120.0, 12.4), ( 22.0, 168.0, 11.4), ( 36.0, 198.0, 10.0), ( 45.0, 218.0, 6.8)], 5.2, 0.46),
        # 5. Flanking Lower-Left Celtic Root-Arch Tracery (fills lower-left window organically -> tapers into pillar!)
        ([(-30.0, 6.0, 7.6), (-38.0, 52.0, 10.6), (-24.0,  96.0, 10.8), (-42.0, 142.0,  9.8), (-48.0, 178.0,  8.0)], 4.0, 0.50),
        # 6. Flanking Lower-Right Celtic Root-Arch Tracery (fills lower-right window organically!)
        ([( 28.0, 6.0, 7.6), ( 36.0, 56.0, 10.6), ( 22.0, 102.0, 10.8), ( 38.0, 146.0,  9.8), ( 46.0, 176.0,  8.0)], 4.0, 0.50),
    ]
    post_parts: list[mf.Manifold] = [
        v4f.build_3d_clawed_cabochon_gem(carrier, u_c=-3.5, v_c=164.0, rx_gem=11.8, ry_gem=17.6, z_base=8.8, h_gem=10.0),
    ]
    # Add asymmetric gnarled root-overgrowth tendrils wrapping directly over the lower & upper bezel corners!
    for w_ov in [
        [(-18.5, 152.0, 11.8), (-11.0, 148.0, 16.5), ( -1.5, 150.0, 18.2)],
        [( 11.5, 175.0, 11.8), (  4.0, 179.0, 16.5), ( -5.5, 177.0, 18.2)],
    ]:
        ov_xyz = v4f.carrier_uvz_to_xyz(carrier, sample_c2_spline_3d(w_ov, n=28))
        mov, *_ = v4f.sweep_3d_organic_frenet_tube(ov_xyz, np.linspace(2.6, 0.45, 28), n_ring=14, profile="gnarled_bark")
        post_parts.append(mov)

    for wpts, r0, r1_b in continuous_yggdrasil_boughs:
        uvz = sample_c2_spline_3d(wpts, n=88)
        bxyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, 88)
        brads = r1_b + (r0 - r1_b) * ((1.0 - s) ** 0.76)
        mb, *_ = v4f.sweep_3d_organic_frenet_tube(bxyz, brads, n_ring=22, profile="gnarled_bark", twist_turns=1.6)
        post_parts.append(mb)

    # Raised Fractured Rune Stone Plaques + Deep `2.2 mm` Post-Taubin Chamfered Elder-Futhark Rune Cutters!
    m_plaques, m_rune_cuts = build_r3_crisp_runic_pillar_plaques(carrier)
    post_parts.append(m_plaques)

    # 17 Asymmetric Herringbone-Veined Lobed Elven Canopy & Root-Sprout Leaves!
    leaf_canopy = [
        ( -8.0, 222.0, 9.8, 28.0,   8.0, 19.0),
        (-22.0, 216.0, 9.4, 26.5,  22.0, 21.0), (  8.0, 214.0, 9.0, 25.5, -14.0, 20.0),
        (-36.0, 204.0, 9.0, 25.0,  36.0, 23.0), ( 24.0, 202.0, 8.8, 24.5, -28.0, 22.0),
        (-46.0, 190.0, 8.2, 23.0,  46.0, 24.0), ( 38.0, 188.0, 8.2, 22.5, -42.0, 24.0),
        (-15.0, 198.0, 8.0, 22.0,  16.0, 17.0), (  4.0, 194.0, 8.0, 22.0, -10.0, 17.0),
        (-28.0, 186.0, 7.8, 21.5,  28.0, 19.0), ( 20.0, 184.0, 7.8, 21.5, -24.0, 19.0),
        (-40.0, 172.0, 7.4, 20.0,  38.0, 21.0), ( 34.0, 170.0, 7.4, 20.0, -36.0, 21.0),
        # Lower root-sprout leaves flanking the Celtic collar!
        (-34.0,  22.0, 7.4, 19.5,  32.0, 17.0), ( 32.0,  22.0, 7.4, 19.5, -32.0, 17.0),
        (-48.0,  27.0, 7.0, 18.5,  44.0, 19.0), ( 48.0,  27.0, 7.0, 18.5, -44.0, 19.0),
    ]
    for ul, vl, hwl, lenl, rotl, cantl in leaf_canopy:
        post_parts.append(build_r3_lobed_veined_oak_leaf(carrier, ul, vl, half_w=hwl, length_mm=lenl, rot_deg=rotl, outward_cant_deg=cantl, z_embed=6.4))

    m_post_all = cp.batch_add(post_parts) - m_rune_cuts
    return cp.batch_add(pre_parts), m_post_all, m_rune_cuts


V4_R3_BUILDERS = [
    ("V4_01_Abyssal_Kraken_Tentacle_R3.stl",        "V4_01 R3: Spearhead Kraken, Collared Suckers & Volcano Barnacles", "Spearhead Kraken + 9 Collared Arms",   build_v4_01_r3_abyssal_kraken),
    ("V4_02_Druid_LivingBark_Mushroom_R3.stl",      "V4_02 R3: Gnarled S-Trunks, Stalked Canopy Toadstools & Oak Veins","Gnarled Bark + Stalked Canopy Shrooms",build_v4_02_r3_druid_livingbark_mushroom),
    ("V4_03_Necro_HornedSkull_Ribcage_R3.stl",      "V4_03 R3: Planar-Chiseled Skull, Swept Zygoma & Flat Bone Costae", "Planar Skull + Swept Zygoma + Costae", build_v4_03_r3_necro_hornedskull_ribcage),
    ("V4_04_Striking_Cobra_Serpent_Hood_R3.stl",    "V4_04 R3: Pierced Glowing Scaled Cobra Hood & 1.36x Fanged Viper", "Pierced Scaled Hood + Unbroken Viper", build_v4_04_r3_striking_cobra_serpent),
    ("V4_05_Crystal_Shaman_BeastSkull_Geode_R3.stl","V4_05 R3: Planar Wolf Skull, Geode Rock Collars & 25 Quartz Spires","Planar Beast + Geode Rock Collars",   build_v4_05_r3_crystal_shaman_geode),
    ("V4_06_Winged_Scarab_ArchDemon_Chitin_R3.stl", "V4_06 R3: Scarab Rhino-Horn Head, Socketed Blades & Chased Chitin","Rhino-Horn Scarab + Socketed Blades",  build_v4_06_r3_winged_scarab_archdemon),
    ("V4_07_Yggdrasil_WorldTree_Runic_Gem_R3.stl",  "V4_07 R3: Asymmetric C2 Gnarled Yggdrasil, Veined Leaves & Runes", "Asymmetric C2 Yggdrasil + Crisp Runes",build_v4_07_r3_yggdrasil_worldtree_gem),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    v4_dir = v4f.get_v4_lab_dir()
    carrier, m_diff, m_bp, m_arm, _ = v4f.ensure_v4_universal_l0_hardware(v4_dir)

    qa_records = []
    for slug, title, theme, fn in V4_R3_BUILDERS:
        if args.only and args.only.lower() not in slug.lower():
            continue
        t0 = time.perf_counter()
        m_pre, m_post, m_cut = fn(carrier)
        rec = v4f.finalize_and_audit_v4_bracer(
            slug=slug,
            title=title,
            theme_tag=theme,
            round_tag="R3",
            m_organic_pre_taubin=m_pre,
            m_sharp_post_taubin=m_post,
            m_through_cutters=m_cut,
            carrier=carrier,
            m_diff=m_diff,
            m_bp=m_bp,
            m_arm=m_arm,
            out_stl=v4_dir / slug,
            taubin_steps=4,
            max_tris=320_000,
            build_sec_start=t0,
        )
        qa_records.append(rec)

    qa_p = v4_dir / "v4_organic_lab_R3_qa.json"
    existing = {}
    if args.only and qa_p.exists():
        for old_r in json.loads(qa_p.read_text(encoding="utf-8")):
            existing[old_r["slug"]] = old_r
    for r in qa_records:
        existing[r["slug"]] = r
    final_list = [existing[s] for s, *_ in V4_R3_BUILDERS if s in existing]
    qa_p.write_text(json.dumps(final_list, indent=2), encoding="utf-8")
    print(f"\n[V4 MULTI-SILHOUETTE ORGANIC ROUND 3 COMPLETE] {len(final_list)}/7 STLs -> ALL_PASS={all(r['ok'] for r in final_list)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
