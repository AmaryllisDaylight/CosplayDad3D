#!/usr/bin/env python3
"""
Phase 3.6 / V4.3 A/B "Living Bronze" Lab (MW_01 Dynamic Width & 3D Height Relief)
=================================================================================
Builds BOTH A/B candidates on the locked V4.2 250.00 mm / 23 mm 160-seg turned collar chassis:

  - Option B (`MW42_V43B_Crisp_Cage_Living_Interior_250mm.stl`):
      Crisp straight architectural `6.9 mm` braided diamond exoskeleton + ENLARGED `MW_01`-grade
      living-bronze interior scrollwork (`3.4:1` width swell `1.6 -> 5.7 mm`, `2.8 mm` 3D radial
      height surge `3.0 -> 5.85 mm` with beveled `forged_gothic` dorsal ridge, sweeping tapered
      acanthus flame-spurs, raised jewel curl buds, and proud `6.05 mm` binding clasps!).

  - Option A (`MW42_V43A_Full_Living_Armor_Ogee_250mm.stl`):
      FULL `MW_01` Living Armor — adds gently OGEE-BOWED (`+-2.6 mm` Gothic flame-shield curve,
      <= 41 deg overhang = 0 supports!) AND VARIABLE-DIAMETER / VARIABLE-HEIGHT braided cables
      (`5.9 mm -> 7.7 mm` muscular diameter swell & `5.75 -> 7.15 mm` 3D radial arch surge across
      every diamond belly, tucking sleekly underneath proud `7.35 mm` forged riveted iron clasps!)
      paired with the exact same enlarged `MW_01` living-bronze interior scrollwork!

Both are verified: `open=0, nm=0, deg=0, flip=0, isl=1`, `0.0000 mm^3` collision against all 5
live MW_42 hardware STLs (`233 mm` Diffuser, Bottom/Top Spider A, Bottom/Top Bayonets), exact
cross-section strength (`min_xsec`), and true 3D geometric open light percentage!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys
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
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import filigree_primitives_lib as fp
import path_config

TILE_W = v4.TILE_W
SHAFT_H_V4 = v4.SHAFT_H_V4


# ==============================================================================
# 1. NEW VARIABLE-RADIUS 3D LOFTED HELICAL ROPE ALONG ANY CURVED 2D PATH!
# ==============================================================================
def sweep_variable_3d_rod(
    pts_xyz: np.ndarray,
    half_w_arr: np.ndarray,
    half_h_arr: np.ndarray,
    n_arc: int = 14,
    name: str = "var_rod",
) -> mf.Manifold:
    """Loft a smooth variable-radius oval/circular rod along an arbitrary 3D curve."""
    pts = np.asarray(pts_xyz, dtype=np.float64)
    n = len(pts)
    hw = np.broadcast_to(np.asarray(half_w_arr, dtype=np.float64), (n,))
    hh = np.broadcast_to(np.asarray(half_h_arr, dtype=np.float64), (n,))

    # Smooth tangents
    tang = np.zeros_like(pts)
    tang[0] = pts[1] - pts[0]
    tang[-1] = pts[-1] - pts[-2]
    tang[1:-1] = pts[2:] - pts[:-2]
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)

    # Z-aligned reference frame (zero twist across XY-dominant curves!)
    up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    angs = np.linspace(0.0, 2.0 * math.pi, n_arc, endpoint=False)
    ca = np.cos(angs)
    sa = np.sin(angs)

    rings: list[np.ndarray] = []
    for i in range(n):
        t = tang[i]
        b = np.cross(up, t)
        bl = float(np.linalg.norm(b))
        if bl < 1e-6:
            b = np.array([1.0, 0.0, 0.0], dtype=np.float64)
        else:
            b /= bl
        u = np.cross(t, b)
        u /= max(float(np.linalg.norm(u)), 1e-9)

        ring = pts[i][None, :] + (hw[i] * ca)[:, None] * b[None, :] + (hh[i] * sa)[:, None] * u[None, :]
        rings.append(ring)

    return cp.build_lofted_solid(rings, cap_ends=True, name=name)


def build_curved_variable_3strand_rope_bar(
    pts_xy: np.ndarray,
    rope_r_arr: np.ndarray,
    z_top_arr: np.ndarray,
    pitch: float = 14.8,
    z_bot: float = -0.45,
) -> mf.Manifold:
    """
    Upgraded `MW_01` Living-Armor 3-strand braided steel cable:
      - Follows ANY smooth curved 2D path `pts_xy` (e.g., Gothic ogee flame-shield bows!)
      - Supports smoothly varying cable radius `rope_r_arr` AND 3D radial arch surge `z_top_arr`!
      - Strictly enforces `z_strand_min >= +0.45 mm` at every station (ZERO `Z=0` grazing!)
    """
    pts = np.asarray(pts_xy, dtype=np.float64)
    n = len(pts)
    rr = np.broadcast_to(np.asarray(rope_r_arr, dtype=np.float64), (n,))
    zt = np.broadcast_to(np.asarray(z_top_arr, dtype=np.float64), (n,))

    # Cumulative arc length along curved path
    diffs = np.diff(pts, axis=0)
    seg_l = np.hypot(diffs[:, 0], diffs[:, 1])
    s = np.concatenate([[0.0], np.cumsum(seg_l)])

    # Local 2D tangent & normal along path
    tang = np.zeros_like(pts)
    tang[0] = pts[1] - pts[0]
    tang[-1] = pts[-1] - pts[-2]
    tang[1:-1] = pts[2:] - pts[:-2]
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
    nrm = np.column_stack([-tang[:, 1], tang[:, 0]])

    parts: list[mf.Manifold] = [
        fp.sweep_openwork_bar(
            pts, half_w=rr * 0.84, height_z=zt * 0.64,
            profile_kind="repousse_dome", z_bot=z_bot, cap_round_ends=False, name="var_rope_core"
        )
    ]

    th = (s / pitch) * 2.0 * math.pi
    r_orb = rr * 0.44
    r_strand = rr * 0.48
    # Guarantee all 3 helical strands stay strictly ABOVE Z >= +0.45 mm at EVERY station!
    z_center = np.maximum(zt - r_orb - r_strand, r_orb + r_strand + 0.45)

    for k in range(3):
        phi = k * (2.0 * math.pi / 3.0)
        lat_off = r_orb * np.cos(th + phi)
        z_off = z_center + r_orb * np.sin(th + phi)
        xy_k = pts + lat_off[:, None] * nrm
        parts.append(sweep_variable_3d_rod(
            np.column_stack([xy_k, z_off]),
            half_w_arr=r_strand, half_h_arr=r_strand * 0.94, n_arc=12, name=f"var_rope_s{k}"
        ))
    return cp.batch_add(parts)


# ==============================================================================
# 2. MW_01 "LIVING BRONZE" SCULPTURAL WIDTH + 3D HEIGHT WAVE PROFILES!
# ==============================================================================
def _living_bronze_wave(
    n: int,
    w_root: float, w_belly: float, w_tip: float,
    z_root: float, z_peak: float, z_tip: float,
    belly_pos: float = 0.36,
    peak_pos: float = 0.38,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Coupled calligraphic width (`3:1+` swell!) AND 3D radial height surge (`2.5-3.0 mm` wave!):
      - Starts tucked & crisp at binding collar (`w_root`, `z_root`)
      - Surges BOLDLY wide AND tall into a gleaming forged gothic shoulder crest (`w_belly`, `z_peak`)
      - Whips sharply narrow AND dives into shadowed amber glow at the spiral eye (`w_tip`, `z_tip`)!
    """
    t = np.linspace(0.0, 1.0, n)

    def _smooth_swell(v0: float, vp: float, v1: float, tp: float) -> np.ndarray:
        out = np.empty_like(t)
        m = t <= tp
        u1 = t[m] / max(tp, 1e-6)
        out[m] = v0 + (vp - v0) * (np.sin(u1 * (0.5 * math.pi)) ** 1.15)
        u2 = (t[~m] - tp) / max(1.0 - tp, 1e-6)
        out[~m] = v1 + (vp - v1) * (np.cos(u2 * (0.5 * math.pi)) ** 1.35)
        return out

    return _smooth_swell(w_root, w_belly, w_tip, belly_pos), _smooth_swell(z_root, z_peak, z_tip, peak_pos)


def build_sculpted_fleur_blade_3d(
    p0: tuple[float, float],
    p1: tuple[float, float],
    w_neck: float = 1.25,
    w_belly: float = 2.65,
    w_tip: float = 0.65,
    z_neck: float = 3.90,
    z_peak: float = 5.75,
    z_tip: float = 3.30,
) -> mf.Manifold:
    """3D faceted Gothic spear-lance that swells wide & rises to a gleaming central dorsal peak!"""
    n = 30
    ts = np.linspace(0.0, 1.0, n)
    pts = np.column_stack([
        p0[0] + (p1[0] - p0[0]) * ts,
        p0[1] + (p1[1] - p0[1]) * ts,
    ])
    hw, hz = _living_bronze_wave(n, w_neck, w_belly, w_tip, z_neck, z_peak, z_tip, belly_pos=0.42, peak_pos=0.44)
    return fp.sweep_openwork_bar(
        pts, half_w=hw, height_z=hz, profile_kind="forged_gothic",
        z_bot=-0.42, cap_round_ends=True, name="fleur_blade_3d"
    )


def build_living_bronze_lattice(living_ogee_cage: bool) -> mf.Manifold:
    """
    Build the 206.0 mm periodic armored lattice (`Z = 22..228 mm`):
      - `living_ogee_cage=False` -> **Option B** (Crisp Straight Armored Braids + Enlarged Living-Bronze Interior)
      - `living_ogee_cage=True`  -> **Option A** (Ogee-Bowed Variable-Diameter Swelling Braids + Enlarged Living-Bronze Interior)
    """
    pitch = TILE_W / 3.0  # 53.333 mm
    y_bot, y_top = 3.0, 203.0
    y_q1, y_mid, y_q3 = 53.0, 103.0, 153.0

    parts: list[mf.Manifold] = []

    # 1. Clean Anchor Rails strictly buried inside turned 23 mm collars (Z=22..24 & 226..228)
    for y_r0, y_r1 in [(-1.0, 3.6), (202.4, 207.0)]:
        parts.append(cp.build_extruded_molding(
            [(y_r0, -0.50), (y_r1, -0.50), (y_r1, 3.80), (y_r0, 3.80)], x0=-12.0, x1=TILE_W + 12.0
        ))

    # 2. TIER 1: OUTER ARMORED 3-STRAND BRAIDED DIAMOND CAGE (Option B Straight vs Option A Living Ogee!)
    if not living_ogee_cage:
        # OPTION B: Crisp architectural straight 6.9 mm braided steel cables (V4.2 champion armor cage!)
        for k in range(-3, 7):
            x_start = k * pitch
            parts.append(fp.build_flatbacked_3strand_rope_bar(
                (x_start - 3.0, y_bot - 5.6),
                (x_start + 2.0 * pitch + 3.0, y_top + 5.6),
                rope_r=3.45, pitch=14.6, z_top=6.65, z_bot=-0.45,
            ))
            parts.append(fp.build_flatbacked_3strand_rope_bar(
                (x_start + 3.0, y_bot - 5.6),
                (x_start - 2.0 * pitch - 3.0, y_top + 5.6),
                rope_r=3.45, pitch=14.6, z_top=6.65, z_bot=-0.45,
            ))
        clasp_z = 6.95
    else:
        # OPTION A: FULL MW_01 LIVING ARMOR — Gothic Ogee-Bowed (+-2.6 mm flame-shield curve, <=41 deg!)
        #           + Muscular Variable Diameter (`5.9 -> 7.7 mm`) + 3D Radial Arch Surge (`5.8 -> 7.25 mm`)!
        ys_c = np.linspace(y_bot - 5.6, y_top + 5.6, 260)
        u = (ys_c - y_bot) / 50.0  # Crossings sit at EXACT integers u = 0, 1, 2, 3, 4!
        # Smooth muscular swell midway between every pair of X-clasps (`sin^2(pi*u)` = 0 at clasps, 1 at arch belly!)
        swell = np.sin(math.pi * u) ** 2
        rr_arr = 2.95 + 0.90 * swell        # 5.90 mm sleek waist entering clasp -> 7.70 mm muscular armored belly!
        zt_arr = 5.80 + 1.45 * swell        # 5.80 mm dipping under clasp -> 7.25 mm proud arched crest!
        ogee_bow = 2.60                     # Graceful Gothic flame-shield curve (max overhang = 40.7 deg -> 0 supports!)

        for k in range(-3, 7):
            x_start = k * pitch
            for direction in (+1.0, -1.0):
                xs_c = x_start + direction * u * (0.5 * pitch) - ogee_bow * direction * np.sin(2.0 * math.pi * u)
                parts.append(build_curved_variable_3strand_rope_bar(
                    np.column_stack([xs_c, ys_c]),
                    rope_r_arr=rr_arr, z_top_arr=zt_arr, pitch=14.8, z_bot=-0.45,
                ))
        clasp_z = 7.20  # Proud forged iron cuff visually clamping the 5.80 mm tucked cable waists!

    # 3. TIER 1B: Heavy Forged Riveted Cushion Clasps ONLY at the 12 Interior X-Crossings!
    for k in range(-1, 5):
        for yx in (y_q1, y_q3):
            parts.append(fp.build_concave_cushion_clasp(
                (k + 0.5) * pitch, yx, half_span=8.4, waist_in=1.55, z_top=clasp_z, rivet_r=1.85
            ))
        parts.append(fp.build_concave_cushion_clasp(
            k * pitch, y_mid, half_span=8.4, waist_in=1.55, z_top=clasp_z, rivet_r=1.85
        ))

    # 4. TIER 2 & 3: ENLARGED MW_01 "LIVING BRONZE" SCULPTURAL SCROLLWORK IN ALL 9 FULL DIAMONDS!
    #    - Open luminous amber diamond center preserved at `(cx, cy)` (~43-47% geo open -> ~58-64% glow!)
    #    - Enlarged ~40% bolder sculpted acanthus scrolls (`half_w`: 1.25 -> 2.75 -> 0.80 mm = 3.4:1 taper!)
    #    - True 2.8 mm 3D radial height wave (`height_z`: 3.85 -> 5.90 -> 2.95 mm!) w/ crisp `forged_gothic` ridge!
    #    - Tangential razor-tapered acanthus flame-spurs peeling off the outer bends!
    #    - Raised sculpted bronze jewel bud at every curl eye!
    full_diamond_centers: list[tuple[float, float]] = []
    for k in range(-1, 5):
        full_diamond_centers.append(((k + 0.5) * pitch, y_mid))
        full_diamond_centers.append((k * pitch, y_q1))
        full_diamond_centers.append((k * pitch, y_q3))

    # Subtle outer anchor reach (Option A's ogee waist flares +2.4 mm wider around cy +- 12!)
    w_boost = 1.4 if living_ogee_cage else 0.0

    for cx, cy in full_diamond_centers:
        for sy in (+1.0, -1.0):
            y_band = cy + sy * 19.8

            # (a) Proud Domed Forged Iron Binding Clasp (`z_top = 6.05 mm` — scrolls visibly dive UNDER it!)
            parts.append(v4.build_clean_forged_band_collar(cx, y_band, half_w=5.0, half_h=2.05, z_top=6.05))
            # Crisp central raised rivet stud on the binding collar
            parts.append(mf.Manifold.sphere(1.20, 14).scale([1.0, 1.0, 0.55]).translate([cx, y_band, 6.05]))

            # (b) Sculpted 3D Variable-Height Gothic Fleur-Blade tying binding clasp to X-clasp!
            parts.append(build_sculpted_fleur_blade_3d(
                (cx, y_band + sy * 1.0), (cx, cy + sy * 43.0),
                w_neck=1.30, w_belly=2.60, w_tip=0.70,
                z_neck=3.95, z_peak=5.75, z_tip=3.35,
            ))

            # (c) ENLARGED MW_01 LIVING-BRONZE BAROQUE VOLUTES (LEFT & RIGHT)
            for sx in (-1.0, +1.0):
                # (i) HERO UPPER SWEEPING ACANTHUS VOLUTE:
                #     Exits binding clasp tucked low (`3.85 mm`, `2.5 mm` wide) -> SURGES boldly out & UP to
                #     `5.85 mm` wide x `5.90 mm` tall gleaming gothic crest -> whips down to `1.6 mm` wide x `2.95 mm` eye!
                u1 = cp.sample_cubic_bezier(
                    (cx + sx * 1.5, y_band + sy * 0.6),
                    (cx + sx * 10.8, y_band + sy * 1.8),
                    (cx + sx * (19.0 + 0.5 * w_boost), y_band + sy * 10.2),
                    (cx + sx * 12.2, y_band + sy * 18.8),
                    n=26,
                )
                u2 = cp.sample_cubic_bezier(
                    (cx + sx * 12.2, y_band + sy * 18.8),
                    (cx + sx * 6.4, y_band + sy * 22.0),
                    (cx + sx * 4.8, y_band + sy * 12.2),
                    (cx + sx * 10.2, y_band + sy * 11.4),
                    n=18,
                )
                uf = np.vstack([u1[:-1], u2])
                hw_u, hz_u = _living_bronze_wave(
                    len(uf),
                    w_root=1.30, w_belly=2.75, w_tip=0.78,
                    z_root=3.85, z_peak=5.90, z_tip=2.95,
                    belly_pos=0.35, peak_pos=0.37,
                )
                parts.append(fp.sweep_openwork_bar(
                    uf, half_w=hw_u, height_z=hz_u, profile_kind="forged_gothic",
                    z_bot=-0.42, cap_round_ends=True, name="v43_hero_volute"
                ))
                # Raised forged jewel bud finishing the tucked spiral eye cleanly!
                parts.append(mf.Manifold.sphere(1.35, 14).scale([1.0, 1.0, 0.72]).translate(
                    [float(uf[-1, 0]), float(uf[-1, 1]), 3.35]
                ))

                # Sweeping Razor-Tapered MW_01 Acanthus Flame-Spur peeling tangentially off the outer shoulder crest!
                p_anc = (float(u1[14, 0]), float(u1[14, 1]))
                p_spur_tip = (cx + sx * 10.8, cy + sy * 39.2)
                parts.append(fp.build_sharp_batwing_cusp(
                    p_anc, p_spur_tip, root_hw=1.80, tip_hw=0.22,
                    height_z=5.35, tip_z=1.10, curve_bend=-sx * sy * 2.2, n_pts=20
                ))

                # (ii) LOWER HEART-FRAMING LIVING-BRONZE C-ARCH:
                #      Swells boldly outward to kiss the braided diamond waist (`5.2 mm` wide x `5.45 mm` tall!),
                #      then tapers sharply & dives (`1.5 mm` wide x `2.80 mm` low!) framing the glowing amber heart!
                l1 = cp.sample_cubic_bezier(
                    (cx + sx * 1.5, y_band - sy * 0.6),
                    (cx + sx * 11.0, y_band - sy * 2.2),
                    (cx + sx * (22.2 + w_boost), cy + sy * 7.8),
                    (cx + sx * (17.6 + 0.5 * w_boost), cy + sy * 2.6),
                    n=24,
                )
                l2 = cp.sample_cubic_bezier(
                    (cx + sx * (17.6 + 0.5 * w_boost), cy + sy * 2.6),
                    (cx + sx * 12.6, cy + sy * 1.0),
                    (cx + sx * 10.2, cy + sy * 8.4),
                    (cx + sx * 14.6, cy + sy * 9.8),
                    n=16,
                )
                lf = np.vstack([l1[:-1], l2])
                hw_l, hz_l = _living_bronze_wave(
                    len(lf),
                    w_root=1.25, w_belly=2.55, w_tip=0.76,
                    z_root=3.80, z_peak=5.55, z_tip=2.85,
                    belly_pos=0.38, peak_pos=0.40,
                )
                parts.append(fp.sweep_openwork_bar(
                    lf, half_w=hw_l, height_z=hz_l, profile_kind="forged_gothic",
                    z_bot=-0.40, cap_round_ends=True, name="v43_heart_arch"
                ))
                parts.append(mf.Manifold.sphere(1.25, 14).scale([1.0, 1.0, 0.72]).translate(
                    [float(lf[-1, 0]), float(lf[-1, 1]), 3.25]
                ))

    # 5. ENLARGED LIVING-BRONZE HALF-DIAMONDS AT TOP & BOTTOM COLLARS (`6` bays: `y = 3..53` & `153..203`)!
    for k in range(-1, 5):
        cx = (k + 0.5) * pitch
        for y_rail, sgn in [(y_bot, +1.0), (y_top, -1.0)]:
            y_b = y_rail + sgn * 17.5
            # Sculpted 3D fleur-blade anchored into collar rail & X-clasp
            parts.append(build_sculpted_fleur_blade_3d(
                (cx, y_rail), (cx, y_rail + sgn * 44.0),
                w_neck=1.40, w_belly=2.55, w_tip=0.72,
                z_neck=4.00, z_peak=5.65, z_tip=3.35,
            ))
            parts.append(v4.build_clean_forged_band_collar(cx, y_b, half_w=5.0, half_h=2.00, z_top=6.00))
            parts.append(mf.Manifold.sphere(1.18, 14).scale([1.0, 1.0, 0.55]).translate([cx, y_b, 6.00]))

            for sx in (-1.0, +1.0):
                h1 = cp.sample_cubic_bezier(
                    (cx + sx * 1.5, y_b),
                    (cx + sx * 11.4, y_b + sgn * 2.2),
                    (cx + sx * (20.4 + 0.5 * w_boost), y_rail + sgn * 13.8),
                    (cx + sx * 16.5, y_rail + sgn * 5.0),
                    n=24,
                )
                h2 = cp.sample_cubic_bezier(
                    (cx + sx * 16.5, y_rail + sgn * 5.0),
                    (cx + sx * 12.2, y_rail + sgn * 2.6),
                    (cx + sx * 8.4, y_rail + sgn * 9.0),
                    (cx + sx * 12.6, y_rail + sgn * 11.0),
                    n=16,
                )
                hf = np.vstack([h1[:-1], h2])
                hw_h, hz_h = _living_bronze_wave(
                    len(hf),
                    w_root=1.30, w_belly=2.65, w_tip=0.78,
                    z_root=3.85, z_peak=5.75, z_tip=2.95,
                    belly_pos=0.36, peak_pos=0.38,
                )
                parts.append(fp.sweep_openwork_bar(
                    hf, half_w=hw_h, height_z=hz_h, profile_kind="forged_gothic",
                    z_bot=-0.42, cap_round_ends=True, name="v43_half_volute"
                ))
                parts.append(mf.Manifold.sphere(1.30, 14).scale([1.0, 1.0, 0.72]).translate(
                    [float(hf[-1, 0]), float(hf[-1, 1]), 3.35]
                ))
                # Sweeping acanthus flame-spur rising cleanly toward the upper X-clasp!
                p_anc_h = (float(h1[12, 0]), float(h1[12, 1]))
                p_tip_h = (cx + sx * 9.5, y_rail + sgn * 37.5)
                parts.append(fp.build_sharp_batwing_cusp(
                    p_anc_h, p_tip_h, root_hw=1.70, tip_hw=0.22,
                    height_z=5.20, tip_z=1.05, curve_bend=-sx * sgn * 2.0, n_pts=20
                ))

    return cp.batch_add(parts)


def build_and_verify_variant(
    slug: str,
    title: str,
    living_ogee_cage: bool,
    collars: mf.Manifold,
    plait_bot: mf.Manifold,
    plait_top: mf.Manifold,
    cutter: mf.Manifold,
    z_clip: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    out_stl_dir: Path,
) -> dict:
    ts = time.perf_counter()
    m_fil_flat = build_living_bronze_lattice(living_ogee_cage=living_ogee_cage)
    fil_cyl = wrap3.wrap_periodic_360(
        m_fil_flat, y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.55, z_scale=0.92, max_edge=2.3, flip_y=False,
    )
    combined = (collars + plait_bot + plait_top + fil_cyl) ^ z_clip
    m_shaft = qa.ground_manifold(combined - cutter, center_xy=True)

    comps = m_shaft.decompose()
    real_comps = [c for c in comps if c.volume() > 1.0]
    if len(real_comps) != len(comps) and real_comps:
        m_shaft = staff_kit.batch_add(real_comps)

    out_p = out_stl_dir / slug
    qa.write_binary_stl(m_shaft, out_p, header_text=f"@cosplaydad3d {title}")
    rep = v4.seal_if_needed(out_p)
    m_final = wrap3.load_stl_as_manifold(out_p)
    isl = len(m_final.decompose())

    colls = {k: round((m_final ^ s).volume(), 4) for k, s in coll_solids.items()}
    struct = v4.measure_structural_and_light_metrics(out_p)
    tm_sh = trimesh.load(str(out_p), process=False)
    bb = tm_sh.bounds[1] - tm_sh.bounds[0]
    pla_g = round(m_final.volume() * 0.00124, 1)
    ok = rep["is_closed_manifold"] and (isl == 1) and all(v == 0.0 for v in colls.values())

    print(
        f"  [{'PASS' if ok else 'FAIL'}] {slug:48s} | {rep['triangles']:>7,} tris | "
        f"OD {max(bb[0], bb[1]):5.2f} x {bb[2]:5.1f} | {pla_g:5.1f}g | "
        f"open={rep['open_edges']} nm={rep['nonmanifold_edges']} deg={rep['degenerate_tris']} "
        f"flip={rep['flipped_edges']} isl={isl} | coll={list(colls.values())} | {time.perf_counter()-ts:.1f}s"
    )
    print(f"         STRUCT & LIGHT: {json.dumps(struct)}")
    return {
        "slug": slug, "title": title, "living_ogee_cage": living_ogee_cage,
        "tris": int(rep["triangles"]), "od_mm": round(float(max(bb[0], bb[1])), 2),
        "h_mm": round(float(bb[2]), 2), "pla_g": pla_g,
        "watertight": rep, "islands": isl, "collisions_mm3": colls,
        "structural_and_light": struct, "ok": ok,
    }


def main() -> int:
    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    mw42_dir = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42_dir / "05_Final_STL_Under500k"
    out_stl_dir = core_dir / "V4_Armored_250mm_Prototype"
    out_3mf_dir = mw42_dir / "06_Bambu_3MF_Profile"
    out_stl_dir.mkdir(parents=True, exist_ok=True)

    print("=== 1. Building Shared 160-Seg Turned Collars, Plaits, Socket Cutter & Loading Live Hardware ===")
    collars = v4.build_v4_revolved_collars_and_sleeves(segs=160)
    m_plait_flat = v4.build_v4_plait_only_flat()
    plait_bot = wrap3.wrap_periodic_360(
        m_plait_flat, y0_src=0.0, y1_src=23.0, z0_dst=0.0, z1_dst=23.0,
        r_zero=26.80, z_scale=0.78, max_edge=1.6, flip_y=False,
    )
    plait_top = wrap3.wrap_periodic_360(
        m_plait_flat, y0_src=0.0, y1_src=23.0, z0_dst=SHAFT_H_V4 - 23.0, z1_dst=SHAFT_H_V4,
        r_zero=26.80, z_scale=0.78, max_edge=1.6, flip_y=True,
    )
    z_clip = staff_kit.cyl_tube(0.0, 44.0, 0.0, SHAFT_H_V4, segs=160)
    cutter = v4.build_v4_250mm_bore_and_sockets_cutter(segs=160)

    # Load live MW_42 hardware for 5-way collision verification
    m_diff = wrap3.load_stl_as_manifold(out_stl_dir / "MW42_V4_Core_01_Diffuser_Sleeve_233mm_1p64mm.stl")
    spider_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl")
    bayo_m_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl")
    bayo_f_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl")
    coll_solids = {
        "v4_diffuser_233": m_diff.translate([0.0, 0.0, 8.50]),
        "spider_bot": spider_src.translate([0.0, 0.0, -12.00]),
        "spider_top": spider_src.translate([0.0, 0.0, SHAFT_H_V4 - 12.00]),
        "bayonet_male_bot": bayo_m_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, 12.00]),
        "bayonet_female_top": bayo_f_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, SHAFT_H_V4 + 19.50]),
    }

    print("\n=== 2. Building V4.3 A/B Living-Bronze Candidates ===")
    rec_b = build_and_verify_variant(
        slug="MW42_V43B_Crisp_Cage_Living_Interior_250mm.stl",
        title="Option B: Crisp Armored Cage + MW_01 Living Interior",
        living_ogee_cage=False,
        collars=collars, plait_bot=plait_bot, plait_top=plait_top,
        cutter=cutter, z_clip=z_clip, coll_solids=coll_solids, out_stl_dir=out_stl_dir,
    )
    rec_a = build_and_verify_variant(
        slug="MW42_V43A_Full_Living_Armor_Ogee_250mm.stl",
        title="Option A: Full MW_01 Living Armor (Ogee Swelling Braids + Living Interior)",
        living_ogee_cage=True,
        collars=collars, plait_bot=plait_bot, plait_top=plait_top,
        cutter=cutter, z_clip=z_clip, coll_solids=coll_solids, out_stl_dir=out_stl_dir,
    )

    (out_stl_dir / "v43_ab_qa.json").write_text(json.dumps([rec_b, rec_a], indent=2), encoding="utf-8")

    print("\n=== 3. Packing Ready-to-Print Bambu 256x256 mm .3mf Plates (Option B + Option A!) ===")
    pb = out_stl_dir / rec_b["slug"]
    pa = out_stl_dir / rec_a["slug"]
    p_3mf_ab = out_3mf_dir / "MW42_V43_AB_Living_Bronze_Comparison_2Pack_PLA_Tough.3mf"
    qa.package_multiobject_3mf(
        [pb, pa], p_3mf_ab,
        title="MW42 V4.3 A/B Living Bronze (1x Option B + 1x Option A, 250mm, 0 Supports)",
        plate_size_mm=256.0, padding_mm=24.0,
    )
    print(f"  Packed: {p_3mf_ab.name} ({p_3mf_ab.stat().st_size/(1024*1024):.1f} MB)")
    print(f"\nALL DONE in {time.perf_counter()-t0:.1f}s!")
    return 0 if (rec_b["ok"] and rec_a["ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
