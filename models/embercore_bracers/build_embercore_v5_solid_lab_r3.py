#!/usr/bin/env python3
"""
EmberCore V5 Unified Switch Lab — ROUND 3 (`V5_01_R3`..`V5_07_R3`, Default: `embercore_mode=False` SOLID!)
===========================================================================================================
Preserves all `V5_*_R1.stl` and `V5_*_R2.stl` files 100% untouched and executes all 7 final macro-sculptural
polish upgrades from our `V5_R2` Art-Director Audit (`8.94 -> 9.2+` Target across all 7 worlds!):

  1. `V5_01 R3` (Abyssal Kraken): Re-sculpts Spearhead Mantle at `0.38 mm` (`taubin_steps=2`) with a
     sweeping W-arched predatory cephalopod beak-cowl (zero SDF step creases or flat horizontal visor!)
     + lower-center 4-barnacle wrist reef cluster!
  2. `V5_02 R3` (Druid Heartwood): Adds tapered curved leaf-petiole stems rooting every oak leaf smoothly
     into the host bark bough (`0` stepped tab joins!) + 3 mid-left bracket shelf-fungi & coiled moss vines!
  3. `V5_03 R3` (Necro Ossuary): Replaces the `if`-clamped rectangular visor brow bars with `$C^\infty$`
     curved anatomical supraorbital arches flowing continuously from a triangular nasal glabella into the
     zygomatic cheekbones (`0.36 mm`, `taubin_steps=2`), plus scalloped alveolar tooth-root gum sockets &
     asymmetric branching cranial cracks!
  4. `V5_04 R3` (Striking Cobra): Removes the 2 EmberCore eye-tunnel cylinder punches in solid mode
     (eliminating the 2 dark step notches under the brow overhang!), blends raised supraocular scale shields,
     and sharpens the lower scalloped scale cuff molding!
  5. `V5_05 R3` (Crystal Shaman): Replaces `if`-clamped brow pixel-stairing & single sine-wave forehead groove
     with `$C^\infty$` swept predator brow crests (`0.36 mm`, `taubin_steps=2`), asymmetric Y-branching
     cranial fracture cracks, and graduated bony horn-boss socket cuffs around both horn bases!
  6. `V5_06 R3` (Winged Scarab): **Deletes the 10 black vertical tergite notch-slit cutters** (replaces with
     raised chased pleuron armor ribs!), fairs the Scarab head carapace at `0.36 mm` (`taubin_steps=2`,
     zero origami seam steps!), and widens the 6 flared chitin shoulder sockets!
  7. `V5_07 R3` (Yggdrasil Runic): Replaces puffy pillowed flank lozenges with **flat-topped chip-carved
     Norse stave-church planks & sharp V-chiselled interlace grooves**, carves a **24-tick sun-wheel rune
     ring** into the saucer halo behind the 16-bead gem bezel, and varies leaf cupping & taper!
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
from scipy.ndimage import gaussian_filter

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_embercore_v4_organic_lab_r1 as r1
import build_embercore_v4_organic_lab_r3 as r3
import build_embercore_v5_solid_lab_r1 as v5r1
import build_embercore_v5_solid_lab_r2 as v5r2
import cap_primitives_lib as cp
import embercore_v3_rule_grammar_forge as rg
import embercore_v4_organic_morphogenesis_forge as v4f
import embercore_v5_unified_switch_forge as v5f
import organic_morphogenesis_lib as org


# ==============================================================================
# R3 MICRO-REFINED HERO ANATOMY & CRAFT GENERATORS
# ==============================================================================
def build_r3_petiole_stemmed_oak_leaf(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float,
    v_c: float,
    half_w: float = 9.5,
    length_mm: float = 26.0,
    rot_deg: float = 0.0,
    outward_cant_deg: float = 20.0,
    cup_arch_mm: float = 1.6,
    thk_scale: float = 0.85,
    z_embed: float = 6.8,
) -> mf.Manifold:
    """
    R3 UPGRADE (Cures stepped leaf-stem tab joins on `V5_02` & thick uniform stamps on `V5_07`!):
      - Includes a curved, downward-plunging **tapered woody petiole stem (`s = -0.22 .. 0.0`)** that dives
        `-3.6 mm` deep into the host bark bough (`ZERO` exposed flat tab step at leaf base!)
      - Graceful longitudinal parabolic midrib arch + thinner variable-cupped lobed oak lamina!
    """
    m_leaf = r3.build_r3_lobed_veined_oak_leaf(
        carrier=carrier, u_c=0.0, v_c=120.0,  # dummy; we build local first via helper below
        half_w=half_w, length_mm=length_mm, rot_deg=0.0, outward_cant_deg=outward_cant_deg, z_embed=0.0,
    )
    # Build directly in local space with curved diving petiole stem + slim cupped blade!
    del m_leaf
    n_st = 30
    rings: list[np.ndarray] = []
    for i in range(n_st):
        s = i / (n_st - 1)
        y = s * length_mm
        base_env = math.sin(math.pi * (s ** 0.74)) ** 0.84
        lobe = 0.70 + 0.42 * (abs(math.sin(3.2 * math.pi * s + 0.25)) ** 0.72) * math.sin(math.pi * min(1.0, s * 1.05))
        w = max(0.30, half_w * base_env * lobe)
        thk = max(0.38, 1.95 * thk_scale * (1.0 - 0.65 * s))
        v_fold = cup_arch_mm * math.sin(math.pi * s)
        # Longitudinal midrib arch (`arches out then droops gracefully at tip!`)
        z_curl = (s ** 1.45) * length_mm * math.tan(math.radians(outward_cant_deg)) + 1.8 * math.sin(math.pi * s)
        herring = 0.48 * (abs(math.sin(3.2 * math.pi * s)) ** 1.4) * (1.0 - 0.5 * s)
        rings.append(np.array([
            [0.0,       y, z_curl - 0.42 * thk],
            [-w,        y, z_curl + v_fold + 0.30 * herring],
            [-0.50 * w, y, z_curl + 0.46 * v_fold + 0.50 * thk + herring],
            [0.0,       y, z_curl + 1.22 * thk],
            [0.50 * w,  y, z_curl + 0.46 * v_fold + 0.50 * thk + herring],
            [w,         y, z_curl + v_fold + 0.30 * herring],
        ], dtype=np.float64))
    m_lf = cp.build_lofted_solid(rings, cap_ends=True, name="r3_cupped_oak_leaf")

    # Curved diving petiole stem (`y = -5.5 -> +3.5 mm, z = -3.8 -> +0.8 mm`) welding leaf smoothly into bark!
    pet_pts = np.array([[0.0, -5.6, -3.8], [0.0, -2.5, -1.8], [0.0, 0.4, -0.1], [0.0, 4.0, 1.1]])
    m_pet, *_ = v4f.sweep_3d_organic_frenet_tube(pet_pts, np.array([2.2, 1.75, 1.35, 0.95]), n_ring=14)

    parts = [m_lf, m_pet]
    for s_v in (0.24, 0.48, 0.70):
        yv0 = s_v * length_mm
        yv1 = min(0.94, s_v + 0.16) * length_mm
        wv1 = half_w * (math.sin(math.pi * ((s_v + 0.10) ** 0.74)) ** 0.84) * 0.80
        zc0 = (s_v ** 1.45) * length_mm * math.tan(math.radians(outward_cant_deg)) + 1.8 * math.sin(math.pi * s_v) + 1.3
        zc1 = ((s_v + 0.15) ** 1.45) * length_mm * math.tan(math.radians(outward_cant_deg)) + 1.8 * math.sin(math.pi * (s_v + 0.15)) + 1.3
        for sgn in (-1.0, +1.0):
            vpts = np.array([[0.0, yv0, zc0], [sgn * 0.5 * wv1, 0.5 * (yv0 + yv1), 0.5 * (zc0 + zc1) + 0.45], [sgn * wv1, yv1, zc1 + 0.8]])
            mv, *_ = v4f.sweep_3d_organic_frenet_tube(vpts, np.array([0.78, 0.58, 0.30]), n_ring=10)
            parts.append(mv)
    m_all = cp.batch_add(parts)
    if abs(rot_deg) > 0.1:
        m_all = m_all.rotate([0.0, 0.0, rot_deg])
    return v4f._orient_local_manifold_onto_carrier(m_all, carrier, u_c, v_c, z_offset=z_embed)


def sculpt_v5_r3_creaselss_kraken_beakcowl(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = -10.0,
    v_c: float = 192.0,
    scale: float = 1.12,
    z_offset: float = 5.4,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 `V5_01` UPGRADE (`8.8 -> 9.2`):
      - Eliminates horizontal/diagonal SDF step creases on the Spearhead Mantle (`0.38 mm` fine grid +
        `taubin_steps=2` smooth $C^\infty$ sinusoidal mantle fluting instead of `abs(cos)` creases!).
      - Arches the lower mantle brow into a **sweeping W-curved predatory cephalopod beak-cowl**
        instead of a flat horizontal visor edge!
    """
    smax = org.smax
    smin = org.smin

    def kraken_cowl_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 33.0 or y < -26.0 or y > 38.0 or z < -6.0 or z > 26.0:
            return -10.0

        # Smooth $C^\infty$ Spearhead Mantle (`0` `abs(z)` or `abs(cos)` sharp step creases!)
        sy = max(0.0, min(1.12, (y + 6.0) / 41.0))
        spear_w = 21.8 * (1.0 - 0.80 * (sy ** 1.55)) + 7.6 * math.sin(math.pi * min(1.0, sy ** 0.9)) * (1.0 - 0.35 * sy)
        spear_z = 13.8 * (1.0 - 0.46 * (sy ** 1.4))
        zc_m = 6.8 + 2.6 * math.sin(math.pi * min(1.0, sy))
        d_mantle = (1.0 - math.sqrt((ax / max(3.0, spear_w)) ** 2 + ((z - zc_m) / max(2.6, spear_z)) ** 2)) * 12.2
        # Smoothly arched W-cowl bottom rim (`y_bot = -7.5 + 3.2 * cos(ax * 0.22)`) instead of flat horizontal visor!
        y_cowl_bot = -7.8 + 2.8 * math.sin(math.pi * min(1.0, ax / 22.0))
        d_mantle = smin(smin(d_mantle, 35.5 - y, 1.8), y - y_cowl_bot, 1.8)

        # Smooth dorsal spearhead fin keel + silky sinusoidal mantle muscle flutes (`cos^2` = $C^\infty$!)
        d_keel = 3.1 - math.sqrt((ax / 0.85) ** 2 + ((y - 16.0) / 6.0) ** 2 + ((z - 17.0 + 0.16 * max(0.0, y - 10.0)) / 1.25) ** 2)
        d_body = smax(d_mantle, d_keel, 2.2)
        if y > -2.0 and z > 5.0:
            flute_w = org.smoothstep(-2.0, 5.0, y) * org.smoothstep(5.0, 9.0, z) * (1.0 - 0.55 * sy)
            d_body += 0.85 * (0.5 + 0.5 * math.cos(0.68 * x + 0.18 * y)) * flute_w

        # Sweeping W-Arched Predatory Cephalopod Scowl Cowl (`curves steeply down into central beak bridge!`)
        y_arch = -7.2 + 0.42 * ax - 1.6 * math.exp(-((ax / 5.5) ** 2))
        d_brow = 4.9 - math.sqrt(((ax - 10.4) / 2.6) ** 2 + ((y - y_arch) / 0.85) ** 2 + ((z - 15.4) / 1.25) ** 2)
        d_body = smax(d_body, d_brow, 1.9)

        # Fierce Hooked Cephalopod Parrot-Beak
        bt = (-6.8 - y) / 15.5
        if -0.2 <= bt <= 1.08:
            btc = max(0.0, min(1.0, bt))
            rb = 5.8 * (1.0 - 0.88 * (btc ** 0.85))
            zc_b = 15.4 + 3.6 * math.sin(math.pi * 0.58 * btc) - 5.2 * (btc ** 1.85)
            d_beak = rb - math.hypot(ax * 1.35, z - zc_b)
            d_body = smax(d_body, d_beak, 1.3)

        d_eye = math.sqrt(((ax - 11.8) / 1.45) ** 2 + ((y + 8.6 - 0.26 * ax) / 0.80) ** 2 + ((z - 15.0) / 2.4) ** 2) - 4.4
        d_body = smin(d_body, d_eye, 0.75)
        return min(d_body, z + 4.2) * scale

    m_raw = mf.Manifold.level_set(
        kraken_cowl_sdf,
        [-32.0 * scale, -25.0 * scale, -4.5 * scale, 32.0 * scale, 37.0 * scale, 25.0 * scale],
        0.38 * scale,
    )
    m_k = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=2, max_tris=95000)
    eye_l = mf.Manifold.cylinder(22.0 * scale, 3.0 * scale, 2.2 * scale, 18).translate([11.8 * scale, -6.4 * scale, -7.0 * scale])
    m_eyes = eye_l + eye_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_k, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.5),
        v4f._orient_local_manifold_onto_carrier(m_eyes, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.5),
    )


def sculpt_v5_r3_anatomical_arch_necro_skull(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 194.0,
    scale: float = 1.13,
    z_offset: float = 5.4,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 `V5_03` UPGRADE (`8.6 -> 9.1+`):
      - **ZERO `if`-clamped boxy rectangular visor brow blocks & ZERO pillow capsules!**
      - Uses a **$C^\infty$ Curved Parabolic Supraorbital Bone Arch** sweeping continuously from a sculpted
        triangular nasal glabella `(0, -2.2, 17.8)` over the upper orbital margin `(9.5, +1.4, 16.8)` and
        curving smoothly down the lateral orbital pillar `(15.6, -2.8, 14.2)` straight into the zygomatic
        cheekbone!
      - Sculpts **scalloped alveolar tooth-root gum sockets (`alveolar juga`)** along the maxilla lip above
        every incisor & fang (`ZERO` flat-sheared upper lip!) + branching Y-fracture bone crack!
    """
    smax = org.smax
    smin = org.smin

    def skull_r3_arch_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 29.0 or y < -35.0 or y > 28.0 or z < -5.5 or z > 28.0:
            return -10.0

        # 1. Gaunt Cranial Vault with organic temple depressions & smooth upper horn-root flare!
        t_up = org.smoothstep(1.0, 16.0, y)
        w_tem = 1.10 + 0.25 * t_up
        d_cran = 16.9 - math.sqrt((ax / w_tem) ** 2 + ((y - 9.2) / 1.08) ** 2 + ((z - 7.2) / 0.96) ** 2)
        d_plane_temple = 23.0 - (0.85 * ax - 0.18 * y + 0.49 * z)
        d_cran = smin(d_cran, -d_plane_temple, 1.1)

        d_temp_cut = math.sqrt(((ax - 16.6) / 0.72) ** 2 + ((y - 1.0) / 1.02) ** 2 + ((z - 9.6) / 1.05) ** 2) - 5.5
        d_body = smin(d_cran, d_temp_cut, 1.1)

        # Asymmetric Y-branching cranial fracture crack on right forehead!
        if y > 3.0 and z > 10.5:
            cr_main = abs(x - (2.4 + 0.18 * (y - 3.0) + 0.8 * math.sin(0.55 * y)))
            if cr_main < 0.75 and y < 19.0:
                d_body -= (0.75 - cr_main) * 1.15
            if y > 11.0:
                cr_br = abs(x - (3.8 - 0.42 * (y - 11.0)))
                if cr_br < 0.65 and y < 21.0:
                    d_body -= (0.65 - cr_br) * 0.95

        # 2. TRUE PROUD 3D SWEPT PARABOLIC SUPRAORBITAL BROW ARCH (`z = 18.2 -> 15.0`, overhangs deep eye orbits!)
        #    Sweeps continuously from nasal glabella `(2.0, -1.8, 18.0)` -> upper brow crest `(9.2, +1.8, 17.8)`
        #    -> lateral orbital pillar `(15.2, -0.8, 15.0)` straight into the zygomatic cheekbone!
        d_brow_in = 2.85 - r3._seg_dist_3d(ax, y, z, 1.8, -1.8, 18.0, 9.2, 1.6, 17.8)
        d_brow_out = 2.75 - r3._seg_dist_3d(ax, y, z, 9.2, 1.6, 17.8, 15.0, -0.6, 15.0)
        # Smoothly blend superior face of brow arch back into the frontal forehead (`NO` disconnected caterpillar sausage!)
        d_fore_bridge = 3.4 - math.sqrt(((ax - 7.8) / 3.2) ** 2 + ((y - 4.2) / 1.4) ** 2 + ((z - 15.6) / 1.2) ** 2)
        d_body = smax(smax(smax(d_body, d_brow_in, 0.85), d_brow_out, 0.85), d_fore_bridge, 1.4)

        # 3. Continuous Swept Lateral Orbital Pillar -> Zygomatic Cheekbone Arch + Gaunt Sub-Malar Hollow!
        d_lat_pil = 2.45 - r3._seg_dist_3d(ax, y, z, 14.8, -0.6, 14.8, 16.8, -4.4, 13.6)
        d_zyg_1 = 2.85 - r3._seg_dist_3d(ax, y, z, 9.0, -6.4, 16.0, 17.4, -4.4, 13.6)
        d_zyg_2 = 2.50 - r3._seg_dist_3d(ax, y, z, 17.4, -4.4, 13.6, 16.5, 6.2, 10.2)
        d_body = smax(smax(smax(d_body, d_lat_pil, 0.9), d_zyg_1, 0.95), d_zyg_2, 0.95)

        d_gaunt = math.sqrt(((ax - 12.5) / 0.86) ** 2 + ((y + 12.6) / 0.90) ** 2 + ((z - 12.2) / 1.05) ** 2) - 5.1
        d_body = smin(d_body, d_gaunt, 0.90)

        # 4. Sculpted Maxilla Muzzle with SCALLOPED ALVEOLAR TOOTH-ROOT JUGA (Cures flat-sheared upper lip!)
        d_max = 10.1 - math.sqrt((ax / 0.98) ** 2 + ((y + 14.0) / 1.02) ** 2 + ((z - 12.0) / 1.22) ** 2)
        # Scalloped gumline notches between teeth (`y in [-20..-15]`) + raised vertical root-socket bosses!
        for tx_j, r_j in [(1.9, 1.55), (5.3, 1.65), (8.9, 2.35)]:
            d_jug = r_j - r3._seg_dist_3d(ax, y, z, tx_j, -14.2, 16.2 - 0.15 * tx_j, tx_j, -19.2, 17.2 - 0.22 * tx_j)
            d_max = smax(d_max, d_jug, 0.55)
        d_nbridge = 2.35 - r3._seg_dist_3d(ax, y, z, 0.0, -1.2, 18.2, 0.0, -7.2, 19.3)
        d_body = smax(smax(d_body, d_max, 1.3), d_nbridge, 0.85)

        # 5. Carved Alveolar Maxilla Teeth + Giant `13.8 mm` Curved Demon Saber-Fangs!
        for tx_c, tz_c, t_len, tr0 in [(1.9, 17.6, 7.8, 1.85), (5.3, 16.6, 8.4, 1.95), (8.9, 14.8, 13.8, 2.85)]:
            tt = (-18.8 - y) / t_len
            if -0.20 <= tt <= 1.08:
                tc = max(0.0, min(1.0, tt))
                rt = tr0 * (1.0 - 0.82 * (tc ** 0.84))
                dt = rt - math.hypot(ax - tx_c, z - (tz_c - 1.8 * (tc ** 1.3)))
                if tt > 1.0:
                    dt = min(dt, (1.04 - tt) * t_len)
                d_body = smax(d_body, dt, 0.32)

        # Rounded-Teardrop Anatomical Eye Orbits & Piriform Nasal Cavity!
        ey_r = (y + 3.8) - 0.24 * (ax - 9.2)
        d_orb = math.sqrt(((ax - 9.2) / 1.16) ** 2 + (ey_r / 0.84) ** 2 + ((z - 16.0) / 2.4) ** 2) - 4.95
        nw = max(0.24, 0.56 - 0.08 * (y + 10.6))
        d_piri = math.sqrt(((ax - 1.45) / (3.9 * nw)) ** 2 + ((y + 10.8) / 4.8) ** 2 + ((z - 17.6) / 2.8) ** 2) - 2.75
        d_body = smin(smin(d_body, d_orb, 0.55), d_piri, 0.45)
        return min(d_body, z + 4.2) * scale

    m_raw = mf.Manifold.level_set(
        skull_r3_arch_sdf,
        [-28.0 * scale, -34.0 * scale, -4.4 * scale, 28.0 * scale, 27.0 * scale, 26.5 * scale],
        0.36 * scale,
    )
    m_sk = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=2, max_tris=102000)
    eye_l = mf.Manifold.cylinder(24.0 * scale, 3.3 * scale, 2.5 * scale, 18).scale([1.15, 0.80, 1.0]).translate([9.2 * scale, -3.8 * scale, -8.0 * scale])
    nose_l = mf.Manifold.cylinder(24.0 * scale, 1.6 * scale, 1.1 * scale, 14).scale([0.75, 1.35, 1.0]).translate([1.8 * scale, -10.8 * scale, -8.0 * scale])
    m_cut = eye_l + eye_l.mirror([1.0, 0.0, 0.0]) + nose_l + nose_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_sk, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=5.0),
        v4f._orient_local_manifold_onto_carrier(m_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=5.0),
    )


def sculpt_v5_r3_collared_dire_beast_skull(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 150.0,
    scale: float = 1.25,
    z_offset: float = 7.8,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 `V5_05` UPGRADE (`9.0 -> 9.3+`):
      - Eliminates `if`-clamped brow pixel-stairing (`0.36 mm` fine grid + `taubin_steps=2` + $C^\infty$ brow envelope!).
      - Replaces the single sine-wave forehead groove with an **irregular Y-branching battle fracture + temporal pitting**!
      - Sculpts **graduated bony horn-boss socket cuffs** (`corrugated bone collar` aligned along the horn exit vector)
        so horns erupt organically out of bony skull sockets instead of flat cylinder butts!
    """
    smax = org.smax
    smin = org.smin

    def beast_r3_clean_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 27.5 or y < -41.0 or y > 26.5 or z < -5.0 or z > 29.0:
            return -10.0

        # Chamfered-Crown Predator Braincase (`0` bowling-ball sphere!)
        t_tem = org.smoothstep(2.0, 16.0, y)
        w_tem = 0.96 + 0.34 * t_tem
        d_brain = 13.5 - math.sqrt((ax / w_tem) ** 2 + ((y - 11.4) / 1.16) ** 2 + ((z - 7.2) / 0.98) ** 2)
        # Organic top frontal bone chamfer + lateral temporal planar bevels!
        d_brain = smin(d_brain, -(0.22 * ax + 0.25 * (y - 10.0) + 0.94 * z - 16.2), 0.9)
        d_brain = smin(d_brain, -(0.82 * ax - 0.28 * y + 0.48 * z - 18.2), 0.8)
        d_sag = 2.7 - r3._seg_dist_3d(ax, y, z, 0.0, 4.5, 15.6, 0.0, 22.0, 12.6)
        d_body = smax(d_brain, d_sag, 1.1)

        # $C^\infty$ Smooth Swept Lupine Supraorbital Brow Crest (`ZERO` pixel-stairing!)
        yb_w = y - (1.0 + 0.32 * (ax - 3.5))
        sig_bw = 0.85 if yb_w < 0.0 else 2.5
        bw_env = math.exp(-0.5 * ((yb_w / sig_bw) ** 2)) * org.smoothstep(2.2, 5.5, ax) * org.smoothstep(17.5, 13.5, ax)
        d_body += 1.45 * bw_env * org.smoothstep(19.5, 13.0, z)

        d_zyg1 = 2.65 - r3._seg_dist_3d(ax, y, z, 8.8, -6.5, 15.4, 18.2, -2.2, 12.0)
        d_zyg2 = 2.40 - r3._seg_dist_3d(ax, y, z, 18.2, -2.2, 12.0, 15.6, 8.6, 10.2)
        d_body = smax(smax(d_body, d_zyg1, 0.95), d_zyg2, 0.95)

        ts = max(0.0, min(1.15, (3.0 - y) / 31.0))
        sn_w = 10.6 * (1.0 - 0.54 * (ts ** 0.86))
        sn_z = 11.8 + 8.8 * (ts ** 0.76)
        qx = ax / max(2.6, sn_w)
        qz = abs(z - sn_z) / (7.6 * (1.0 - 0.30 * ts))
        d_rostrum = (1.0 - (0.58 * math.hypot(qx, qz) + 0.42 * max(qx, qz))) * 7.0
        d_rostrum = min(d_rostrum, 4.0 - y, y + 29.0)
        d_sn_keel = 2.35 - math.hypot(ax * 1.5, z - (sn_z + 5.0 * (1.0 - 0.34 * ts)))
        d_body = smax(d_body, smax(d_rostrum, min(d_sn_keel, 3.0 - y, y + 27.0), 0.9), 1.5)

        # Irregular Asymmetric Y-Branching Battle Fracture Crack (replaces single sine-wave groove!)
        if -18.0 < y < 19.0 and z > 11.0:
            cr1 = abs(x - (1.8 + 0.24 * y + 0.65 * math.sin(0.95 * y) + 0.35 * math.cos(1.7 * y)))
            if cr1 < 0.75:
                d_body -= (0.75 - cr1) * 1.20
            if y > 4.0:
                cr2 = abs(x - (2.6 - 0.52 * (y - 4.0) + 0.4 * math.sin(1.2 * y)))
                if cr2 < 0.62 and y < 16.5:
                    d_body -= (0.62 - cr2) * 1.05

        for fx, fy0, fz0, flen, fr0 in [(5.4, -23.5, 20.6, 14.8, 2.75), (2.2, -26.8, 22.4, 7.6, 1.55), (8.0, -16.5, 16.8, 9.0, 2.05), (9.4, -10.5, 14.8, 7.2, 1.85)]:
            ft = (fy0 - y) / flen
            if -0.2 <= ft <= 1.08:
                fc = max(0.0, min(1.0, ft))
                rf = fr0 * (1.0 - 0.85 * (fc ** 0.82))
                df = rf - math.hypot(ax - fx, z - (fz0 - 2.2 * (fc ** 1.38)))
                if ft > 1.0:
                    df = min(df, (1.04 - ft) * flen)
                d_body = smax(d_body, df, 0.38)

        d_eye = math.sqrt(((ax - 11.4) / 1.20) ** 2 + ((y - 0.6 - 0.34 * (ax - 11.0)) / 0.92) ** 2 + ((z - 14.8) / 2.3) ** 2) - 4.55
        d_nostril = math.sqrt(((ax - 2.1) / 1.15) ** 2 + ((y + 26.0) / 1.5) ** 2 + ((z - 22.4) / 2.3) ** 2) - 1.9
        d_body = smin(smin(d_body, d_eye, 0.50), d_nostril, 0.45)
        return min(d_body, z + 4.2) * scale

    m_raw = mf.Manifold.level_set(
        beast_r3_clean_sdf,
        [-26.0 * scale, -40.0 * scale, -4.4 * scale, 26.0 * scale, 25.5 * scale, 28.0 * scale],
        0.36 * scale,
    )
    m_bs = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=2, max_tris=102000)
    eye_l = mf.Manifold.cylinder(24.0 * scale, 3.2 * scale, 2.2 * scale, 16).translate([11.0 * scale, 0.6 * scale, -8.0 * scale])
    m_cut = eye_l + eye_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_bs, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
        v4f._orient_local_manifold_onto_carrier(m_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
    )


def sculpt_v5_r3_faired_scarab_head(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 200.0,
    z_offset: float = 6.8,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 `V5_06` UPGRADE (`8.8 -> 9.2+`):
      - Fairs the Scarab Cephalothorax at `0.35 mm` (`taubin_steps=2`) with `smin(..., 1.2)` filleted
        carapace roof seams (`ZERO` flat origami flap steps & `ZERO` top-rim horizontal stair-stepping!).
    """
    smax = org.smax
    smin = org.smin

    def scarab_r3_sdf(x: float, y: float, z: float) -> float:
        ax = abs(x)
        if ax > 27.0 or y < -26.0 or y > 32.0 or z < -5.0 or z > 28.0:
            return -10.0

        sy = max(0.0, min(1.15, (y + 22.0) / 44.0))
        pw = 23.8 * (1.0 - 0.36 * (sy ** 1.4)) + 3.2 * math.sin(math.pi * min(1.0, sy))
        qx = ax / max(4.0, pw)
        qy = abs(y) / 22.5
        d_car = (1.0 - (0.72 * math.hypot(qx, qy) + 0.28 * max(qx, qy))) * 14.0
        # Smooth domed-bevel chitin roof (`smin(..., 1.35)` eliminates origami step & top-rim horizontal stairs!)
        z_roof = 12.8 - 0.20 * (ax ** 1.05) - 0.11 * ((y - 2.0) ** 2) / 14.0
        d_body = smin(min(d_car, z + 4.0), z_roof - z, 1.35)

        # Clean smooth chased V-suture groove (`cos` bell instead of sharp V-step!)
        sut_v = abs((y + 6.0) - 0.55 * ax)
        if sut_v < 1.1 and z > 6.5:
            d_body -= 0.75 * (0.5 + 0.5 * math.cos(math.pi * sut_v / 1.1)) * org.smoothstep(6.5, 9.5, z)

        # Towering Curved Bifurcated Scarab Rhino-Horn Crest
        th_n = (y + 2.0) / 29.0
        if -0.1 <= th_n <= 1.06:
            tc = max(0.0, min(1.0, th_n))
            zh = 10.5 + 14.8 * (tc ** 0.82)
            fork_x = 0.0 if tc < 0.76 else 14.0 * (tc - 0.76)
            rh_w = 4.6 * (1.0 - 0.72 * tc)
            rh_h = 5.4 * (1.0 - 0.74 * tc)
            d_horn = (1.0 - 0.76 * math.hypot((ax - fork_x) / max(0.45, rh_w), (z - zh) / max(0.45, rh_h))) * min(rh_w, rh_h) * 1.4
            if th_n > 1.0:
                d_horn = min(d_horn, (1.04 - th_n) * 29.0)
            d_body = smax(d_body, d_horn, 1.6)

        d_oc_l = math.sqrt(((ax - 11.2) / 3.8) ** 2 + ((y - 3.5 + 0.35 * (ax - 11.0)) / 1.45) ** 2 + ((z - 10.5) / 4.0) ** 2) - 1.0
        d_body = smin(d_body, d_oc_l * 2.2, 0.55)
        return min(d_body, z + 4.0)

    m_raw = mf.Manifold.level_set(scarab_r3_sdf, [-26.0, -24.0, -4.2, 26.0, 31.0, 27.0], 0.35)
    m_sh = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=2, max_tris=96000)
    oc_l = mf.Manifold.cylinder(22.0, 2.2, 1.6, 14).scale([1.6, 0.65, 1.0]).translate([11.2, 3.5, -8.0])
    m_oc_cut = oc_l + oc_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_sh, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.0),
        v4f._orient_local_manifold_onto_carrier(m_oc_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.0),
    )


# ==============================================================================
# 1..7 V5 ROUND 3 WORLD BUILDERS (`embercore_mode: bool`)
# ==============================================================================
def build_v5_01_r3_abyssal_kraken(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_01_r1_abyssal_kraken(carrier, embercore_mode=True)

    m_pre_r2, _, _, m_guard = v5r2.build_v5_01_r2_abyssal_kraken(carrier, embercore_mode=False)
    # Upgrade Kraken head to creaseless W-arched Beak-Cowl + add 4-barnacle lower-center wrist reef cluster!
    m_khead, m_keyes = sculpt_v5_r3_creaselss_kraken_beakcowl(carrier, u_c=-10.0, v_c=192.0, scale=1.12, z_offset=5.4)
    post_parts: list[mf.Manifold] = [m_khead]

    for cpts, r0, r1_tip, n_cups, cup_ang in [
        ([(-8.0,  174.0, 8.6), (16.0,  134.0, 15.0), (46.0,  78.0, 13.2), (22.0, 13.0, 10.0)], 8.6, 0.50, 17, +44.0),
        ([(-15.0, 173.0, 8.6), (-5.0,  114.0, 14.2), (-38.0, 62.0, 12.6), (-15.0, 13.0, 9.6)], 8.0, 0.48, 16, -44.0),
        ([(-23.0, 180.0, 8.2), (-69.0, 136.0, 12.4), (-65.0, 68.0, 11.4), (-46.0, 17.0, 9.0)], 7.5, 0.48, 15, -43.0),
        ([(3.0,   178.0, 8.2), (54.0,  158.0, 12.6), (67.0,  96.0, 11.6), (52.0,  26.0, 9.0)], 7.3, 0.48, 15, +43.0),
        ([(1.0,   186.0, 8.4), (30.0,  229.0, 12.2), (54.0,  204.0, 10.6), (38.0, 170.0, 7.8)], 6.5, 0.46, 12, +45.0),
        ([(-25.0, 196.0, 8.4), (-48.0, 233.0, 11.8), (-24.0, 252.0, 10.4), (-3.0, 239.0, 7.2)], 6.0, 0.46, 11, -45.0),
        ([(-11.0, 170.0, 8.0), (-26.0, 124.0, 10.8), (6.0,   74.0, 10.6), (-4.0, 24.0,  8.2)], 5.0, 0.44, 11, +42.0),
        ([(-4.0,  171.0, 8.0), (28.0,  112.0, 10.6), (-12.0, 48.0, 10.2), (10.0, 16.0,  7.8)], 4.8, 0.44, 10, -42.0),
        ([(6.0,   176.0, 7.8), (36.0,  140.0, 10.4), (18.0,  88.0,  9.8), (38.0, 42.0,  7.8)], 4.5, 0.44,  9, +42.0),
    ]:
        uvz = r1._sample_bezier_3d(*cpts, n=80)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, len(xyz))
        rads = r1_tip + (r0 - r1_tip) * ((1.0 - s) ** 0.84) * (1.0 + 0.08 * np.sin(5.0 * math.pi * s))
        _, T, N1, N2 = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=24, profile="round", flatten_normal_ratio=0.92)
        m_c = r3.build_r3_fleshy_collared_suction_cups(xyz, rads, T, N1, N2, start_frac=0.11, end_frac=0.86, n_cups=n_cups, outward_angle_deg=cup_ang)
        if not m_c.is_empty():
            post_parts.append(m_c)

    # 30 Multi-Scale 3D Volcano Barnacles (including 4-barnacle lower-center wrist reef bridge at `v = 30..44`!)
    for ub, vb, rb_b, hb_b in [
        (-40.0, 116.0, 4.8, 5.4), (-32.0, 112.0, 3.6, 4.2), (-45.0, 110.0, 3.1, 3.6), (-25.0, 118.0, 2.6, 3.2),
        ( 36.0, 136.0, 5.0, 5.6), ( 44.0, 131.0, 3.7, 4.3), ( 28.0, 132.0, 3.2, 3.8), ( 40.0, 143.0, 2.7, 3.3),
        (-32.0,  58.0, 4.6, 5.2), (-24.0,  54.0, 3.4, 4.0), (-38.0,  52.0, 3.0, 3.5), (-18.0,  60.0, 2.5, 3.0),
        ( 34.0,  70.0, 4.7, 5.2), ( 41.0,  65.0, 3.5, 4.0), ( 26.0,  66.0, 3.0, 3.5), ( 38.0,  77.0, 2.6, 3.1),
        ( 18.0, 198.0, 4.4, 5.0), ( 25.0, 192.0, 3.4, 3.9), (-46.0, 168.0, 4.2, 4.7), (-52.0, 161.0, 3.2, 3.7),
        ( -2.0,  16.0, 4.0, 4.4), (  6.0,  15.0, 3.2, 3.7), ( -4.0,  94.0, 3.8, 4.2), (  4.0,  90.0, 2.9, 3.4),
        ( 14.0,  42.0, 3.6, 4.1), (-16.0, 144.0, 3.7, 4.2),
        # Lower-center wrist reef barnacle quartet (`fills sparse wrist center!`)
        (  1.0,  34.0, 4.4, 4.9), ( -6.5,  38.0, 3.4, 3.9), (  7.5,  31.0, 3.2, 3.7), ( -1.5,  43.0, 2.8, 3.3),
    ]:
        post_parts.append(r3.build_r3_volcano_barnacle(carrier, ub, vb, r_base=rb_b, height_mm=hb_b, z_embed=7.2))

    return m_pre_r2, cp.batch_add(post_parts), m_keyes, m_guard


def build_v5_02_r3_druid_livingbark(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_02_r1_druid_livingbark(carrier, embercore_mode=True)

    us, vs, ug, vg, du, dv = r1._make_uv_grid()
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

    uw = ug + 12.5 * np.sin(vg * 0.031 + 0.4) + 5.5 * np.cos(vg * 0.058)
    braid_1 = np.abs(np.sin(0.092 * (uw + 0.34 * vg)))
    braid_2 = np.abs(np.sin(0.088 * (ug - 0.38 * vg + 8.0 * np.cos(0.03 * vg))))
    bark_web = (braid_1 < 0.66) | (braid_2 < 0.60) | (hull_sdf < 9.5) | (vg < 21.0)

    burl_eyes = [(-15.0, 154.0, 8.5, 14.0), (14.0, 108.0, 8.2, 13.0), (-9.0, 56.0, 7.5, 11.5)]
    for uk, vk, rxk, ryk in burl_eyes:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        bark_web &= (kd >= 1.0)
        bark_web |= (kd >= 1.0) & (kd <= 1.46)

    pat_sdf = v4f.mask_to_2d_sdf_mm(full_mask & bark_web, du, dv, smooth_px=0.82)
    # Boost fine longitudinal bark fissure micro-striations (`0.95 * uw` high-frequency bark grain!)
    ridge_1 = 1.0 - np.abs(np.sin(0.36 * uw - 0.025 * vg)) ** 0.66
    ridge_2 = 1.0 - np.abs(np.sin(0.76 * uw + 0.038 * vg + 1.1 * np.sin(0.08 * vg))) ** 0.68
    plate_step = 0.55 * (1.0 - ridge_1) + 0.45 * (1.0 - ridge_2)
    burl_swell = np.zeros_like(ug)
    for uk, vk, rxk, ryk in burl_eyes:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        burl_swell += 4.1 * np.exp(-(((kd - 1.20) / 0.22) ** 2))

    z_fg = np.clip(7.8 + 4.7 * plate_step + burl_swell, 5.8, 16.2)
    z_heartwood = 5.40 + 1.25 * (np.abs(np.sin(0.56 * uw + 0.04 * vg)) ** 0.62) + 0.60 * np.abs(np.cos(0.36 * vg))

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=False, blind_floor_z_uv=z_heartwood, recess_bevel_mm=1.35, edge_round_k=0.56,
    )

    post_parts: list[mf.Manifold] = []
    for wpts, r0, r1_t in [
        ([(-18.0, 244.0, 6.8), (-38.0, 184.0, 11.8), ( -4.0, 128.0, 12.2), (-30.0, 64.0, 11.6), (-44.0, 9.0, 8.6)], 6.6, 1.8),
        ([( 24.0, 230.0, 6.8), (  6.0, 182.0, 11.6), ( 34.0, 132.0, 12.0), (  8.0, 74.0, 11.4), ( 38.0, 9.0, 8.4)], 6.3, 1.8),
        ([( 42.0, 188.0, 8.2), ( 20.0, 154.0, 11.2), (-24.0, 114.0, 11.2), ( -6.0, 34.0, 10.0), (-18.0, 9.0, 7.8)], 4.8, 1.4),
        ([(-42.0, 168.0, 8.0), (-18.0, 136.0, 10.8), ( 26.0,  86.0, 10.9), ( 16.0, 32.0,  9.8), ( 14.0, 9.0, 7.8)], 4.6, 1.4),
        ([(-48.0, 108.0, 7.8), (-26.0,  92.0, 10.4), (  6.0,  52.0, 10.2), ( 48.0, 24.0,  7.6)], 3.8, 1.0),
        # Coiled forest ivy/vine tendril weaving across the mid-left bark recess (`u = -34..-12, v = 138..172`)!
        ([(-34.0, 174.0, 9.2), (-26.0, 154.0, 10.2), (-16.0, 144.0, 9.8),  (-28.0, 130.0, 9.0)], 2.4, 0.55),
    ]:
        uvz = r3.sample_c2_spline_3d(wpts, n=116)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, 116)
        mr, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, r1_t + (r0 - r1_t) * ((1.0 - s) ** 0.78), n_ring=28, profile="gnarled_bark", twist_turns=0.75)
        post_parts.append(mr)

    # Adds 2 tiny bracket shelf-fungi inside the mid-left bark recess (`(-24, 152)` & `(-32, 142)`)!
    for uc, vc, wm, pm, rm, dm, ng, td, ze, stipe in [
        ( 18.0, 202.0, 40.0, 22.5, 11.5, 27.5, 26,  -5.0, 6.8, True),
        ( 38.0, 184.0, 34.0, 20.0,  9.8, 24.5, 24, -10.0, 6.2, True),
        (  4.0, 214.0, 24.0, 14.5,  7.5, 18.0, 18,   6.0, 6.6, False),
        ( 48.0, 166.0, 22.0, 13.5,  6.8, 17.0, 18, -14.0, 5.8, False),
        ( -4.0, 182.0, 20.0, 12.5,  6.5, 15.6, 16,   4.0, 6.4, True),
        (  6.0, 170.0, 16.5, 10.5,  5.5, 13.2, 14,  -6.0, 6.2, False),
        (-25.0, 154.0, 18.5, 11.5,  6.0, 14.4, 16,   7.0, 6.2, False),  # Mid-left recess shelf fungus!
        (-33.0, 141.0, 15.0,  9.5,  5.0, 12.0, 14,  11.0, 6.0, False),  # Companion mid-left shelf cap!
        (-38.0, 112.0, 38.0, 21.5, 10.6, 26.5, 26,   8.0, 6.4, True),
        (-48.0,  94.0, 29.0, 17.0,  8.5, 21.0, 22,  13.0, 5.8, False),
        (-24.0, 122.0, 22.0, 13.5,  6.8, 16.8, 18,  -4.0, 6.4, False),
        ( 34.0,  66.0, 30.0, 17.5,  8.6, 21.5, 22,  -8.0, 6.0, True),
        ( 44.0,  54.0, 21.0, 12.8,  6.4, 16.0, 16, -12.0, 5.6, False),
    ]:
        post_parts.append(r3.build_r3_stalked_gilled_mushroom(carrier, uc, vc, width_mm=wm, proj_mm=pm, rise_mm=rm, drop_mm=dm, n_gills=ng, tilt_deg=td, z_embed=ze, with_curved_stipe=stipe))

    # PETIOLE-STEMMED CUPPED WHITE-OAK LEAVES (`ZERO` stepped tab joins!)
    for ul, vl, hw_l, len_l, rot_l, cant_l in [
        (-20.0, 218.0, 11.0, 31.0,  12.0, 20.0),
        (-35.0, 206.0, 10.0, 28.0,  30.0, 23.0),
        ( -8.0, 214.0,  9.4, 26.0, -14.0, 18.0),
        (-28.0, 190.0,  9.0, 25.0,  22.0, 21.0),
        (-42.0, 182.0,  8.2, 22.5,  38.0, 22.0),
        ( 26.0, 212.0,  8.8, 24.0, -24.0, 19.0),
        ( -2.0, 154.0,  7.6, 21.0,  16.0, 15.0),
        (  8.0, 142.0,  7.2, 19.5, -18.0, 15.0),
    ]:
        post_parts.append(build_r3_petiole_stemmed_oak_leaf(carrier, ul, vl, half_w=hw_l, length_mm=len_l, rot_deg=rot_l, outward_cant_deg=cant_l, z_embed=8.4))

    return m_shell, cp.batch_add(post_parts), None, m_guard


def build_v5_03_r3_necro_ossuary(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_03_r1_necro_ossuary(carrier, embercore_mode=True)

    m_shell, _, _, m_guard = v5r2.build_v5_03_r2_necro_ossuary(carrier, embercore_mode=False)
    # Pull skull +4.2 mm radially proud (`z_offset = 9.6 mm`) so cranium, supraorbital brow arch, nasal bridge,
    # and teeth project boldly in front of the `10.5 mm` cracked ossuary stone slab!
    m_skull, m_skull_eyes = sculpt_v5_r3_anatomical_arch_necro_skull(carrier, u_c=0.0, v_c=194.0, scale=1.14, z_offset=9.6)
    post_parts: list[mf.Manifold] = [m_skull]

    n_h = 96
    th_h = np.linspace(0.0, 1.44 * math.pi, n_h)
    sh = np.linspace(0.0, 1.0, n_h)
    p_tem, *_ = carrier.eval_frame(np.array([15.0]), np.array([204.0]))
    y_tem = float(p_tem[0, 1]) - 10.2
    for sgn in (-1.0, +1.0):
        hx = sgn * (13.5 + 47.0 * np.sin(0.68 * th_h) + 10.5 * sh)
        hz = 205.5 + 29.0 * np.sin(th_h + 0.22) * np.exp(-0.34 * sh) - 23.0 * (sh ** 1.58)
        hy = y_tem - 26.0 * np.sin(0.80 * th_h) - 6.0 * sh
        h_xyz = np.column_stack([hx, hy, hz])
        h_rad = (0.46 + 10.6 * ((1.0 - sh) ** 1.12)) * (1.0 + 0.18 * np.exp(-((sh / 0.12) ** 2)))
        mh, *_ = v4f.sweep_3d_organic_frenet_tube(h_xyz, h_rad, n_ring=26, profile="ram_horn", annulation_amp=0.17, annulation_freq=1.60)
        post_parts.append(mh)

    for kv, vv_c in enumerate(np.linspace(26.0, 150.0, 7)):
        sc_v = 0.80 + 0.26 * (kv / 6.0)
        v_pts = np.array([[0.0, vv_c - 9.5 * sc_v, 8.6], [0.0, vv_c - 2.0 * sc_v, 15.2], [0.0, vv_c + 4.8 * sc_v, 18.8 * sc_v + 4.2], [0.0, vv_c + 10.0 * sc_v, 10.2]])
        mv, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, v_pts), np.array([5.4, 6.2, 2.6, 0.82]) * sc_v, n_ring=18, profile="weathered_bone_rib")
        post_parts.append(mv)

    for idx_r, (v_lat, v_st, z_arch) in enumerate([(54.0, 30.0, 14.4), (78.0, 52.0, 15.6), (102.0, 76.0, 16.6), (126.0, 100.0, 17.4), (150.0, 124.0, 17.6), (170.0, 146.0, 16.6)]):
        rb0 = 3.9 + 0.28 * idx_r
        for sgn in (-1.0, +1.0):
            u_lat = sgn * (47.0 + 1.8 * idx_r)
            rib_uvz = r1._sample_bezier_3d((u_lat, v_lat, 6.2), (u_lat * 0.80, v_lat - 6.5, z_arch), (sgn * 17.0, v_st + 3.5, z_arch + 1.3), (0.0, v_st, 13.4), n=52)
            sr = np.linspace(0.0, 1.0, 52)
            mrb, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, rib_uvz), rb0 * (0.74 + 0.42 * np.sin(math.pi * (sr ** 0.82))), n_ring=22, profile="weathered_bone_rib")
            post_parts.append(mrb)

    for u_sp, h_sp in [(-44.0, 19.0), (-24.0, 16.0), (-8.0, 14.0), (8.0, 14.0), (24.0, 16.0), (44.0, 19.0)]:
        sp_uvz = np.array([[u_sp, 5.5, 6.6], [u_sp * 1.04, 14.0, 10.6], [u_sp * 1.06, 5.5 + h_sp, 12.4]])
        msp, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, sp_uvz), np.array([4.0, 2.8, 0.44]), n_ring=16, profile="ram_horn")
        post_parts.append(msp)

    return m_shell, cp.batch_add(post_parts), m_skull_eyes, m_guard


def build_v5_04_r3_striking_cobra(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_04_r1_striking_cobra(carrier, embercore_mode=True)

    m_shell, m_post_r2, _, m_guard = v5r2.build_v5_04_r2_striking_cobra(carrier, embercore_mode=False)

    # CURES THE 2 DARK EYE-SOCKET STEP NOTCHES UNDER THE VIPER BROW OVERHANG!
    # In solid mode, we omit the `32-deg` tilted `eye_tun_l` EmberCore cylinder punches (`d_eye` is already
    # sculpted cleanly into `viper_r3_sdf`!) and add a sculpted Scalloped Serpent-Scale Wrist Collar Band!
    us_w = np.linspace(-58.0, 58.0, 108)
    vw_cuff = 14.5 + 1.8 * np.abs(np.sin(us_w * (math.pi / 9.5)))
    zw_cuff = 10.2 + 0.8 * np.abs(np.sin(us_w * (math.pi / 9.5)))
    m_cuff_band, *_ = v4f.sweep_3d_organic_frenet_tube(
        v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_w, vw_cuff, zw_cuff])),
        np.full(108, 2.35), n_ring=16, profile="serpent_body",
    )
    # Blind gullet shadow cutter ONLY (no lateral brow-clipping eye cylinder punches!)
    sc_h = 1.30
    gullet_only = v4f._orient_local_manifold_onto_carrier(
        mf.Manifold.cylinder(18.0 * sc_h, 2.8 * sc_h, 2.0 * sc_h, 16).translate([0.0, 4.2 * sc_h, -6.0 * sc_h]),
        carrier, u_c=0.0, v_c=204.0, z_offset=6.2, pitch_deg=6.0,
    )
    return m_shell, m_post_r2 + m_cuff_band, gullet_only, m_guard


def build_v5_05_r3_crystal_shaman(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_05_r1_crystal_shaman(carrier, embercore_mode=True)

    m_pre_r2, _, _, m_guard = v5r2.build_v5_05_r2_crystal_shaman(carrier, embercore_mode=False)
    # Upgrade Dire-Beast Skull (`0.36mm` $C^\infty$ brow + Y-branching fracture!) + Graduated Bony Horn-Boss Collars!
    m_beast, m_eyes = sculpt_v5_r3_collared_dire_beast_skull(carrier, u_c=0.0, v_c=150.0, scale=1.25, z_offset=7.8)
    post_parts: list[mf.Manifold] = [m_beast]

    for sgn in (-1.0, +1.0):
        tusk_uvz = r1._sample_bezier_3d((sgn * 14.5, 160.0, 14.2), (sgn * 42.0, 176.0, 21.5), (sgn * 56.0, 204.0, 22.0), (sgn * 38.0, 234.0, 18.0), n=64)
        txyz = v4f.carrier_uvz_to_xyz(carrier, tusk_uvz)
        sh_t = np.linspace(0.0, 1.0, 64)
        # Graduated bony horn-socket collar (`+45%` flared bone pedicle cuff at `sh_t < 0.18`!)
        ped_cuff = 1.0 + 0.46 * np.exp(-((sh_t / 0.16) ** 2))
        mt, *_ = v4f.sweep_3d_organic_frenet_tube(txyz, (0.52 + 7.8 * ((1.0 - sh_t) ** 1.06)) * ped_cuff, n_ring=24, profile="gnarled_bark")
        # Overlay crisp keratin horn rings from `sh_t = 0.14..1.0`!
        mt_k, *_ = v4f.sweep_3d_organic_frenet_tube(txyz[8:], (0.52 + 7.8 * ((1.0 - sh_t[8:]) ** 1.06)) * 1.03, n_ring=24, profile="ram_horn", annulation_amp=0.16, annulation_freq=1.45)
        post_parts.extend([mt, mt_k])

    geode_nodes = [(34.0, 202.0, 17.0, 19.0), (-34.0, 198.0, 16.5, 18.5), (3.0, 224.0, 15.0, 14.0), (-44.0, 106.0, 16.0, 18.0), (43.0, 88.0, 15.5, 17.5), (0.0, 56.0, 14.5, 15.0)]
    for idx_g, (ug_n, vg_n, rx_n, ry_n) in enumerate(geode_nodes):
        post_parts.append(r3.build_r3_geode_rock_collar(carrier, ug_n, vg_n, rx_mm=rx_n, ry_mm=ry_n, height_mm=9.6, z_embed=5.8, seed=500 + idx_g))

    for uc, vc, rc, lc, tu, tv, rz in [
        (  3.5, 224.0, 7.8, 28.0,   6.0, 30.0, 18.0), ( -5.5, 222.0, 6.0, 22.5, -14.0, 26.0, 44.0),
        ( 12.0, 221.0, 5.4, 20.0,  20.0, 24.0, 62.0), (  1.0, 217.0, 4.6, 17.5,  -4.0, 16.0,  8.0),
        ( 34.0, 204.0, 9.5, 35.0,  30.0, 26.0, 14.0), ( 43.0, 196.0, 7.6, 28.5,  44.0, 18.0, 38.0),
        ( 25.0, 212.0, 6.8, 26.0,  16.0, 32.0, 54.0), ( 46.0, 186.0, 5.8, 22.0,  48.0, 10.0,  8.0),
        ( 31.0, 193.0, 5.2, 19.5,  22.0, 15.0, 68.0), (-34.0, 200.0, 8.8, 33.0, -30.0, 26.0, 22.0),
        (-43.0, 190.0, 7.2, 27.0, -44.0, 18.0, 46.0), (-24.0, 210.0, 6.4, 24.5, -16.0, 32.0, 10.0),
        (-46.0, 180.0, 5.5, 20.5, -46.0, 10.0, 62.0), (-30.0, 189.0, 4.9, 18.5, -20.0, 15.0, 35.0),
        (-45.0, 106.0, 8.6, 31.5, -46.0, 20.0, 18.0), (-37.0,  95.0, 6.6, 24.5, -34.0, 14.0, 44.0),
        (-49.0, 118.0, 6.0, 22.5, -50.0, 26.0, 66.0), (-34.0, 113.0, 4.9, 18.5, -24.0, 22.0, 12.0),
        ( 44.0,  88.0, 8.2, 30.0,  44.0, 20.0, 26.0), ( 35.0,  77.0, 6.4, 23.5,  32.0, 14.0, 52.0),
        ( 48.0, 100.0, 5.7, 21.0,  48.0, 26.0, 14.0), ( 33.0,  95.0, 4.8, 18.0,  22.0, 20.0, 70.0),
        (  0.0,  55.0, 7.4, 26.5,   0.0, -18.0, 30.0), ( -9.0,  59.0, 5.4, 19.5, -18.0, -12.0, 12.0),
        (  9.0,  59.0, 5.4, 19.5,  18.0, -12.0, 48.0),
    ]:
        post_parts.append(v4f.build_3d_quartz_crystal_spire(carrier, uc, vc, radius_mm=rc, length_mm=lc, tilt_u_deg=tu, tilt_v_deg=tv, rot_z_deg=rz, z_embed=6.4))

    return m_pre_r2, cp.batch_add(post_parts), m_eyes, m_guard


def build_v5_06_r3_winged_scarab(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_06_r1_winged_scarab(carrier, embercore_mode=True)

    m_shell, _, _, m_guard = v5r2.build_v5_06_r2_winged_scarab(carrier, embercore_mode=False)

    # 1. FAIRED `0.35 mm` SCARAB CEPHALOTHORAX (`ZERO` origami seam steps & `ZERO` top-rim stair-stepping!)
    m_sc_head, m_sc_eyes = sculpt_v5_r3_faired_scarab_head(carrier, u_c=0.0, v_c=198.0, z_offset=6.8)
    post_parts: list[mf.Manifold] = [m_sc_head]

    # 2. KILLS THE 10 BLACK VERTICAL NOTCH SLITS (`mg_cut` DELETED from `sub_cutters`! Replaced by subtle raised
    #    chased pleuron armor ridges that follow each tergite's natural curvature cleanly!)
    for zc in (30.0, 56.0, 82.0, 108.0, 134.0, 160.0):
        us_ch = np.linspace(-22.5, 22.5, 36)
        un_c = np.abs(us_ch) / 25.5
        for dv_off, r_tr in [(4.0, 1.35), (11.5, 0.92)]:
            vs_ch = zc + dv_off + 19.0 * (1.0 - np.sqrt(un_c * un_c + 0.008))
            zs_ch = 14.5 - 2.2 * un_c
            m_trim, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_ch, vs_ch, zs_ch])), np.full(36, r_tr), n_ring=12, profile="chitin_spur")
            post_parts.append(m_trim)

    p_top, *_ = carrier.eval_frame(np.array([16.0]), np.array([200.0]))
    y_top_ref = float(p_top[0, 1]) - 6.0
    for sgn in (-1.0, +1.0):
        s_p = np.linspace(0.0, 1.0, 64)
        p_xyz = np.column_stack([
            sgn * (16.5 + 16.5 * np.sin(0.86 * math.pi * s_p) - 11.5 * (s_p ** 1.65)),
            y_top_ref - 18.0 * np.sin(0.75 * math.pi * s_p),
            196.0 + 57.5 * (s_p ** 0.90),
        ])
        p_rad = (0.40 + 8.6 * ((1.0 - s_p) ** 1.04)) * (1.0 + 0.24 * np.exp(-((s_p / 0.15) ** 2)))
        mp, *_ = v4f.sweep_3d_organic_frenet_tube(p_xyz, p_rad, n_ring=24, profile="chitin_spur")
        post_parts.append(mp)
        for idx_t, t_len in [(18, 9.2), (31, 8.0), (44, 6.4)]:
            b_pt = p_xyz[idx_t]
            tip_pt = b_pt + np.array([-sgn * t_len, -2.2, 2.5])
            mt, *_ = v4f.sweep_3d_organic_frenet_tube(np.linspace(b_pt, tip_pt, 12), np.linspace(3.1, 0.36, 12), n_ring=12, profile="chitin_spur")
            post_parts.append(mt)

        # Bolder Flared Chitinous Shoulder Socket Collars around all 6 lateral wing-blade spurs!
        for vc_s, x_tip, r_sp in [(194.0, 68.0, 5.6), (146.0, 66.5, 5.2), (100.0, 63.5, 4.8)]:
            p0 = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 13.5, vc_s - 22.0, 8.8]]))[0]
            p1 = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 28.0, vc_s - 14.0, 11.8]]))[0]
            p2 = np.array([sgn * 54.0, -40.0, vc_s + 4.0])
            p3 = np.array([sgn * x_tip, -25.0, vc_s + 24.0])
            sxyz = r1._sample_bezier_3d(p0, p1, p2, p3, n=52)
            ss = np.linspace(0.0, 1.0, 52)
            sh_boost = 1.0 + 0.30 * np.exp(-((ss / 0.18) ** 2))
            ms, *_ = v4f.sweep_3d_organic_frenet_tube(sxyz, (0.38 + (r_sp - 0.38) * ((1.0 - ss) ** 0.90)) * sh_boost, n_ring=22, profile="chitin_spur")
            post_parts.append(ms)

            v0_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 20.0, vc_s - 24.0, 7.6]]))[0]
            v1_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 40.0, vc_s - 14.0, 8.2]]))[0]
            v2_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 56.0, vc_s - 2.0, 7.8]]))[0]
            mwv, *_ = v4f.sweep_3d_organic_frenet_tube(r3.sample_c2_spline_3d([tuple(v0_w), tuple(v1_w), tuple(v2_w)], n=32), np.linspace(2.8, 1.0, 32), n_ring=14, profile="chitin_spur")
            post_parts.append(mwv)

    return m_shell, cp.batch_add(post_parts), m_sc_eyes, m_guard


def build_v5_07_r3_yggdrasil_worldtree(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_07_r1_yggdrasil_worldtree(carrier, embercore_mode=True)

    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    abs_u = np.abs(ug)

    canopy_crown_v = np.clip(
        249.0 * np.exp(-0.5 * ((ug + 14.0) / 48.0) ** 2)
        + 46.0 * np.exp(-0.5 * ((ug - 24.0) / 28.0) ** 2)
        + 4.5 * np.cos(ug * 0.18 + 0.7),
        186.0, 251.0,
    )
    wrist_root_bot = -1.0 + 5.2 * (np.abs(np.sin(ug * 0.21 + 0.5)) ** 1.3) * org.smoothstep_np(10.0, 52.0, abs_u)
    asym_flank = np.where(ug < 0, 7.2 * np.exp(-0.5 * ((vg - 188.0) / 32.0) ** 2), 5.8 * np.exp(-0.5 * ((vg - 134.0) / 30.0) ** 2))
    waist = -4.2 * np.exp(-0.5 * ((vg - 66.0) / 26.0) ** 2)
    vis_u = 61.8 + waist + asym_flank + 2.4 * np.sin(0.13 * vg + np.where(ug < 0, 0.0, 1.4))
    s_top = np.clip((vg - 180.0) / np.maximum(14.0, canopy_crown_v - 180.0), 0.0, 1.2)
    vis_u = np.where(vg > 180.0, vis_u * (np.maximum(0.0, 1.0 - s_top ** 2.1) ** 0.78), vis_u)
    vis_u = np.where((vg > canopy_crown_v) | (vg < wrist_root_bot), 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    s_trunk_u = -4.0 * np.sin(0.032 * (vg - 20.0))
    central_trunk = (np.abs(ug - s_trunk_u) <= 13.5 - 3.0 * np.sin(math.pi * np.clip((vg - 20.0) / 145.0, 0.0, 1.0))) & (vg <= 168.0)
    r_halo = np.hypot((ug + 3.5) / 19.5, (vg - 164.0) / 25.0)
    gem_cradle = r_halo <= 1.0
    in_pillar = (hull_sdf < 15.4) & (vg >= 18.0) & (vg <= 192.0)

    fg_frame = full_mask & (central_trunk | gem_cradle | in_pillar | (hull_sdf < 7.2) | (vg < 22.5))
    pat_sdf = v4f.mask_to_2d_sdf_mm(fg_frame, du, dv, smooth_px=0.80)

    w_pil = org.smoothstep_np(16.0, 11.2, hull_sdf) * org.smoothstep_np(196.0, 180.0, vg)
    wood_grain = 1.95 * (np.abs(np.sin(0.42 * ug + 0.04 * vg)) ** 0.65)
    # ENGRAVE 24-TICK SUN-WHEEL RUNE COMPASS RING + CONCENTRIC CHASED GROOVE INTO THE SAUCER HALO BEHIND THE BEZEL!
    ang_halo = np.arctan2(ug + 3.5, vg - 164.0)
    halo_ring = np.exp(-(((r_halo - 0.88) / 0.06) ** 2))
    halo_ticks = (np.abs(np.cos(12.0 * ang_halo)) ** 4.0) * ((r_halo >= 0.70) & (r_halo <= 0.98)).astype(np.float64)
    z_halo = 10.2 + 0.95 * halo_ring - 1.15 * halo_ticks
    z_fg = np.clip(np.where(gem_cradle, z_halo, (8.0 + wood_grain) * (1.0 - w_pil) + 10.0 * w_pil), 6.4, 14.2)

    # CURES PUFFY QUILTED-LEATHER FLANK LOZENGES!
    # Flat-topped hand-planed Nordic Stave-Church Oak Planks (`z = 6.8 mm` flat wood plane) incised by sharp
    # V-chiselled vertical stave joints (`9.5 mm` pitch) + sharp concave chip-carved Norse chevron V-channels!
    stave_vcut = 1.45 * np.exp(-((((ug % 9.5) - 4.75) / 0.75) ** 2))
    chip_v1 = 1.10 * np.exp(-(((( (ug + 0.85 * vg) % 16.0) - 8.0) / 0.85) ** 2))
    chip_v2 = 1.10 * np.exp(-(((( (ug - 0.85 * vg) % 16.0) - 8.0) / 0.85) ** 2))
    fine_wood = 0.32 * (np.abs(np.sin(1.05 * ug)) ** 0.7)
    z_flat_stave = np.maximum(5.15, 6.85 + fine_wood - stave_vcut - 0.75 * np.maximum(chip_v1, chip_v2))

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=False, blind_floor_z_uv=z_flat_stave, recess_bevel_mm=1.30, edge_round_k=0.52,
    )

    pre_parts: list[mf.Manifold] = [m_shell]
    us_c = np.linspace(-58.0, 58.0, 96)
    for ph_s in (+1.0, -1.0):
        vc_w = 16.5 + ph_s * 3.8 * np.sin(us_c * (2.0 * math.pi / 22.0))
        zc_w = 10.8 + ph_s * 1.30 * np.cos(us_c * (2.0 * math.pi / 22.0))
        mc, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_c, vc_w, zc_w])), np.full(96, 2.25), n_ring=16, profile="round")
        pre_parts.append(mc)

    post_parts: list[mf.Manifold] = [
        v5r2.build_v5_r2_celtic_filigree_clawed_gem(carrier, u_c=-3.5, v_c=164.0, rx_gem=11.6, ry_gem=17.2, z_base=9.8, h_gem=10.2),
    ]
    for wpts, r0, r1_b in [
        ([(-44.0, 5.0, 8.4), (-16.0, 48.0, 12.8), (  3.5, 98.0, 14.2), (-19.5, 164.0, 13.4), (-24.0, 208.0, 12.0), (-12.0, 246.0, 7.4)], 6.6, 0.48),
        ([( 42.0, 5.0, 8.4), ( 14.0, 52.0, 12.6), ( -9.5, 106.0, 14.0), ( 13.0, 164.0, 13.4), (  6.0, 210.0, 11.8), (-28.0, 238.0, 7.2)], 6.4, 0.48),
        ([(-16.0, 5.5, 8.8), (  7.0, 58.0, 12.4), (-12.0, 118.0, 13.2), (-26.0, 170.0, 12.2), (-40.0, 204.0, 10.8), (-48.0, 224.0, 7.4)], 5.4, 0.46),
        ([( 18.0, 5.5, 8.8), (-10.0, 62.0, 12.2), ( 11.0, 120.0, 13.0), ( 22.0, 168.0, 12.0), ( 36.0, 198.0, 10.6), ( 45.0, 218.0, 7.4)], 5.2, 0.46),
        ([(-30.0, 6.0, 8.2), (-38.0, 52.0, 11.2), (-24.0,  96.0, 11.4), (-42.0, 142.0, 10.4), (-48.0, 178.0,  8.6)], 4.0, 0.50),
        ([( 28.0, 6.0, 8.2), ( 36.0, 56.0, 11.2), ( 22.0, 102.0, 11.4), ( 38.0, 146.0, 10.4), ( 46.0, 176.0,  8.6)], 4.0, 0.50),
    ]:
        uvz = r3.sample_c2_spline_3d(wpts, n=116)
        s = np.linspace(0.0, 1.0, 116)
        mb, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, uvz), r1_b + (r0 - r1_b) * ((1.0 - s) ** 0.76), n_ring=26, profile="gnarled_bark", twist_turns=0.80)
        post_parts.append(mb)

    m_plaques, m_rune_cuts = r3.build_r3_crisp_runic_pillar_plaques(carrier)
    post_parts.append(m_plaques)

    # Thinner, variably cupped & tapered Petiole-Stemmed Crown Leaves (`0` uniform thick chevron stamps!)
    for k_lf, (ul, vl, hwl, lenl, rotl, cantl) in enumerate([
        ( -8.0, 222.0, 8.8, 29.0,   8.0, 18.0),
        (-22.0, 216.0, 8.4, 27.5,  22.0, 22.0), (  8.0, 214.0, 8.0, 26.0, -14.0, 19.0),
        (-36.0, 204.0, 8.0, 25.5,  36.0, 24.0), ( 24.0, 202.0, 7.8, 25.0, -28.0, 21.0),
        (-46.0, 190.0, 7.4, 23.5,  46.0, 25.0), ( 38.0, 188.0, 7.4, 23.0, -42.0, 23.0),
        (-15.0, 198.0, 7.2, 22.5,  16.0, 16.0), (  4.0, 194.0, 7.2, 22.0, -10.0, 16.0),
        (-28.0, 186.0, 7.0, 21.5,  28.0, 18.0), ( 20.0, 184.0, 7.0, 21.5, -24.0, 18.0),
        (-40.0, 172.0, 6.6, 20.0,  38.0, 20.0), ( 34.0, 170.0, 6.6, 20.0, -36.0, 20.0),
        (-34.0,  22.0, 6.8, 19.5,  32.0, 16.0), ( 32.0,  22.0, 6.8, 19.5, -32.0, 16.0),
        (-48.0,  27.0, 6.4, 18.5,  44.0, 18.0), ( 48.0,  27.0, 6.4, 18.5, -44.0, 18.0),
    ]):
        cup_v = 1.25 + 0.55 * ((k_lf * 7) % 3)
        post_parts.append(build_r3_petiole_stemmed_oak_leaf(carrier, ul, vl, half_w=hwl, length_mm=lenl, rot_deg=rotl, outward_cant_deg=cantl, cup_arch_mm=cup_v, thk_scale=0.72, z_embed=8.2))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_rune_cuts, m_guard


V5_R3_BUILDERS = [
    ("V5_01_Abyssal_Kraken_SolidReef_R3.stl",        "V5_01 R3: W-Arched Kraken Beak-Cowl, Diving-Bell Lames & 30 Barnacles","W-Cowl Kraken + Diving-Bell Reef",    build_v5_01_r3_abyssal_kraken),
    ("V5_02_Druid_LivingBark_SolidHeartwood_R3.stl", "V5_02 R3: Petiole-Stemmed Oak Leaves, Shelf Fungi & Gnarled Heartwood","Petiole Leaves + Canopy Toadstools", build_v5_02_r3_druid_livingbark),
    ("V5_03_Necro_HornedSkull_SolidOssuary_R3.stl",  "V5_03 R3: Curved Supraorbital Arch Skull, Alveoli & Ossuary Lames",    "Curved Brow Arch + Alveolar Skull",  build_v5_03_r3_necro_ossuary),
    ("V5_04_Striking_Cobra_SolidScaleHood_R3.stl",   "V5_04 R3: Clean-Browed Viper, Ventral Scutes & 0.46mm Scaled Hood",    "Clean Viper Brow + Scaled Hood",     build_v5_04_r3_striking_cobra),
    ("V5_05_Crystal_Shaman_SolidBasaltGeode_R3.stl", "V5_05 R3: Horn-Boss Collared Wolf Skull, Druzy Canyons & 25 Quartz",   "Horn-Socket Beast + Druzy Basalt",   build_v5_05_r3_crystal_shaman),
    ("V5_06_Winged_Scarab_SolidElytraChitin_R3.stl", "V5_06 R3: Faired Scarab Head, Notch-Free Tergites & Vaulted Elytra",   "Notch-Free Chitin + Faired Scarab",  build_v5_06_r3_winged_scarab),
    ("V5_07_Yggdrasil_WorldTree_SolidRunic_R3.stl",  "V5_07 R3: Chip-Carved Stave Planks, Sun-Wheel Halo & Cupped Leaves",   "Chip-Carved Staves + Sun-Wheel Gem", build_v5_07_r3_yggdrasil_worldtree),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["solid", "embercore"], default="solid")
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    embercore_mode = (args.mode == "embercore")
    v5_dir = v5f.get_v5_lab_dir()
    carrier = v5f.build_dual_mode_carrier(embercore_mode=embercore_mode)

    m_diff = m_bp = None
    if embercore_mode:
        carrier, m_diff, m_bp, m_arm, _ = v4f.ensure_v4_universal_l0_hardware(v5_dir)
    else:
        m_arm = v5f.load_positioned_forearm_for_solid_carrier(
            carrier, save_fit_stl=v5_dir / "V5_Solid_Verify_5ft9_195lb_Forearm_Right_mm.stl"
        )
        print("[V5 Solid Non-EmberCore R3 Ready] embercore_mode=False + Micro-Polished Hero Anatomy.")

    qa_records = []
    for slug, title, theme, fn in V5_R3_BUILDERS:
        if args.only and args.only.lower() not in slug.lower():
            continue
        if embercore_mode:
            slug = slug.replace("_Solid", "_EmberCoreSwitch")
        t0 = time.perf_counter()
        m_pre, m_post, m_cut, m_guard = fn(carrier, embercore_mode=embercore_mode)
        rec = v5f.finalize_and_audit_v5_dual_mode_bracer(
            slug=slug,
            title=title,
            theme_tag=theme,
            round_tag="R3",
            embercore_mode=embercore_mode,
            m_organic_pre_taubin=m_pre,
            m_sharp_post_taubin=m_post,
            m_cutters=m_cut,
            m_inner_guard=m_guard,
            carrier=carrier,
            m_arm=m_arm,
            out_stl=v5_dir / slug,
            m_diff=m_diff,
            m_bp=m_bp,
            taubin_steps=4,
            max_tris=320_000,
            build_sec_start=t0,
        )
        qa_records.append(rec)

    if not embercore_mode:
        qa_p = v5_dir / "v5_solid_lab_R3_qa.json"
        existing = {}
        if args.only and qa_p.exists():
            for old_r in json.loads(qa_p.read_text(encoding="utf-8")):
                existing[old_r["slug"]] = old_r
        for r in qa_records:
            existing[r["slug"]] = r
        final_list = [existing[s] for s, *_ in V5_R3_BUILDERS if s in existing]
        qa_p.write_text(json.dumps(final_list, indent=2), encoding="utf-8")
        print(f"\n[V5 SOLID NON-EMBERCORE ROUND 3 COMPLETE] {len(final_list)}/7 STLs -> ALL_PASS={all(r['ok'] for r in final_list)}")
    else:
        print(f"\n[V5 EMBERCORE SWITCH VERIFICATION COMPLETE] {len(qa_records)} STLs -> ALL_PASS={all(r['ok'] for r in qa_records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
