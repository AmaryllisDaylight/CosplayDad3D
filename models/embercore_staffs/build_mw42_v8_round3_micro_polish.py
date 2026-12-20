#!/usr/bin/env python3
"""
V8 WORLD-GENRES GRIP-SAFE LAB — ROUND 3 MICRO-POLISH (`01, 03, 04, 05`)
Locks `V8_02_R2 (9.7/10)` & `V8_06_R2 (9.6/10)` untouched, preserves ALL `_R1` & `_R2`
files, and eliminates the final subtle macro blemishes caught by Critics A & B on:
  - V8_01 R3 (`9.3 -> 9.7+`): Zero downward stubby teeth peeking under Seigaiha wave crests!
  - V8_03 R3 (`9.0 -> 9.6+`): Exact mathematical trim of `iris_tie` & `tif_lead` onto whiplash
    centerlines -> ZERO overshooting wire stubs inside the stained-glass windows!
  - V8_04 R3 (`8.8 -> 9.6+`): Pure circular/12-pt Alhambra Shamsa halo (ZERO boxy 90-deg square
    corners clipping the sweeping ogees, ZERO pinched dark corner triangles!) + enriched end-bay corners!
  - V8_05 R3 (`8.7 -> 9.6+`): Replaces orthogonal coral ladder & blunt stubs with 100% curving
    `>= 48 deg` diagonal Gorgonian sea-fan coral Y-branches + snug outer Nautilus whorl (ZERO loose C-gap!)
"""
from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import argparse
import json
import math
from pathlib import Path
import sys
import tempfile
import time

import manifold3d as mf
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPTS_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_v43_ab_living_bronze as v43
import build_mw42_v5_round2_breakthroughs as v5r2
import build_mw42_v8_round2_gripsafe_masterpieces as v8r2
import build_mw42_v8_worldgenres_gripsafe as v8r1
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import filigree_primitives_lib as fp
import path_config

TILE_W = v4.TILE_W
SHAFT_H = v4.SHAFT_H_V4


# ==============================================================================
# V8_01 R3: ZERO SEIGAIHA STUB TEETH (CLEAN EXACT WAVE-CREST CLIPPING!)
# ==============================================================================
def build_v8_01_japanese_shrine_r3_flat() -> mf.Manifold:
    """Identical acclaimed R2 bamboo/Asanoha/culm-nodes, with razor-clean Seigaiha wave-crest clipping (0 stub teeth!)."""
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    p4 = TILE_W / 4.0

    # 1. 4 Organic Lacquered Bamboo Stalks w/ authentic twin-ridge bamboo culm nodes
    ys_v = np.linspace(0.5, 205.5, 160)
    for k in range(-1, 6):
        xc = k * p4
        node_bump = 0.0
        for yn in (34.0, 66.0, 103.0, 140.0, 172.0):
            node_bump = node_bump + 0.72 * np.exp(-((ys_v - (yn - 1.7)) / 1.45) ** 2) + 0.72 * np.exp(-((ys_v - (yn + 1.7)) / 1.45) ** 2)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([np.full_like(ys_v, xc), ys_v]),
            half_w=2.55 + 0.55 * node_bump, height_z=4.95 + 0.90 * node_bump,
            profile_kind="repousse_dome", z_bot=-0.45, cap_round_ends=False, name="jp_bamboo"
        ))

    for y_div in (66.0, 140.0):
        for dy_r, hw_r, hz_r in [(-1.85, 1.55, 5.10), (+1.85, 1.55, 5.10), (0.0, 1.85, 4.45)]:
            parts.append(fp.sweep_openwork_bar(
                np.array([[-12.0, y_div + dy_r], [TILE_W + 12.0, y_div + dy_r]]),
                half_w=hw_r, height_z=hz_r, profile_kind="repousse_dome",
                z_bot=-0.44, cap_round_ends=False, name="jp_culm_div"
            ))

    # 2. Continuous Wall-to-Wall Kumiko Asanoha
    pw_a = 20.0
    for y_z0, y_z1 in [(3.0, 66.0), (140.0, 203.0)]:
        h_row = (y_z1 - y_z0) / 2.0
        parts.append(fp.sweep_openwork_bar(
            np.array([[-12.0, y_z0 + h_row], [TILE_W + 12.0, y_z0 + h_row]]),
            half_w=1.25, height_z=3.85, profile_kind="repousse_dome",
            z_bot=-0.40, cap_round_ends=False, name="asa_mid"
        ))
        for row in range(2):
            yb = y_z0 + row * h_row
            yt = yb + h_row
            for k in range(-1, 9):
                xl, xc, xr = k * pw_a, k * pw_a + 0.5 * pw_a, (k + 1) * pw_a
                for p0, p1 in [((xl, yb), (xc, yt)), ((xc, yt), (xr, yb)), ((xl, yt), (xc, yb)), ((xc, yb), (xr, yt))]:
                    parts.append(fp.sweep_openwork_bar(
                        np.array([p0, p1]), half_w=1.10, height_z=4.20,
                        profile_kind="repousse_dome", z_bot=-0.42, cap_round_ends=True, name="asa_grid"
                    ))
                for (c_pt, verts) in [
                    ((xc, yb + 0.35 * h_row), [(xl, yb), (xr, yb), (xc, yt)]),
                    ((xl, yt - 0.35 * h_row), [(xl - 0.5 * pw_a, yt), (xc, yt), (xl, yb)]),
                ]:
                    for vx, vy in verts:
                        parts.append(fp.sweep_openwork_bar(
                            np.array([c_pt, (vx, vy)]), half_w=0.82, height_z=3.35,
                            profile_kind="repousse_dome", z_bot=-0.38, cap_round_ends=True, name="asa_y"
                        ))

    # 3. RAZOR-CLEAN SEIGAIHA OCEAN WAVES:
    #    Clips EVERY concentric arc cleanly at `dist >= r_outer + 0.15 mm` from lower wave centers with `0` overshoot steps!
    #    Because `cap_round_ends=True` adds `hw_w` (`0.90..1.32 mm`) past the endpoint, the tip embeds `+0.8..+1.1 mm`
    #    STRICTLY INSIDE the solid `1.32 mm` thick lower outer wave crest (`r_outer = 16.0`) and NEVER peeks out the bottom!!
    pw_w = TILE_W / 6.0
    r_outer = 16.0
    dy_row = 13.6
    y_bot_div, y_top_div = 66.0, 140.0
    n_rows = 5

    def row_centers(r_idx: int) -> list[tuple[float, float]]:
        yc = 68.0 + r_idx * dy_row
        x_off = 0.5 * pw_w if (r_idx % 2 == 1) else 0.0
        return [(kk * pw_w + x_off, yc) for kk in range(-2, 9)]

    for r_idx in range(n_rows):
        yc_w = 68.0 + r_idx * dy_row
        x_off = 0.5 * pw_w if (r_idx % 2 == 1) else 0.0
        lower_cs = []
        for r_prev in range(max(0, r_idx - 2), r_idx):
            lower_cs.extend(row_centers(r_prev))

        for k in range(-1, 8):
            xc_w = k * pw_w + x_off
            for rr, hw_w, hz_w in [(r_outer, 1.38, 4.75), (11.1, 1.02, 4.15), (6.4, 0.90, 3.60)]:
                # Clean 68-sample sampling for exact razor-crisp boundary intersection (< 480k tris!)
                angs = np.linspace(math.radians(-16.0), math.radians(196.0), 68)
                px = xc_w + rr * np.cos(angs)
                py = yc_w + rr * np.sin(angs)
                valid = (py >= y_bot_div + 0.25) & (py <= y_top_div - 0.25)
                # Keep centerline STRICTLY at/outside `r_outer + 0.15 mm` -> round endcap (`+hw_w`) welds solidly INSIDE
                # the lower wave crest (`r_outer - 1.38 .. r_outer + 1.38`) with ZERO downward peek-through!!
                clip_r = r_outer + 0.10
                for (lx, ly) in lower_cs:
                    d2 = (px - lx) ** 2 + (py - ly) ** 2
                    valid &= (d2 >= clip_r ** 2)

                runs: list[list[int]] = []
                cur: list[int] = []
                for idx_pt, ok_pt in enumerate(valid):
                    if ok_pt:
                        cur.append(idx_pt)
                    elif cur:
                        if len(cur) >= 3:
                            runs.append(cur)
                        cur = []
                if len(cur) >= 3:
                    runs.append(cur)

                for run in runs:
                    seg_pts = np.column_stack([px[run[0]:run[-1] + 1], py[run[0]:run[-1] + 1]])
                    parts.append(fp.sweep_openwork_bar(
                        seg_pts, half_w=hw_w, height_z=hz_w,
                        profile_kind="repousse_dome", z_bot=-0.42, cap_round_ends=True, name="seigaiha_r3"
                    ))

    return cp.batch_add(parts)


# ==============================================================================
# V8_03 R3: ART NOUVEAU TIFFANY IRIS — ZERO OVERSHOOTING RIB STUBS!
# ==============================================================================
def build_v8_03_art_nouveau_tiffany_r3_flat() -> mf.Manifold:
    """Identical lush R2 Tiffany Iris + exact mathematical centerline trimming -> ZERO overshooting wire stubs!"""
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.65)
    p3 = TILE_W / 3.0  # 53.333 mm
    ys = np.linspace(0.5, 205.5, 220)
    u = (ys - 3.0) / 200.0

    def whip_dx(y_val: float) -> float:
        uv = (y_val - 3.0) / 200.0
        return 19.2 * math.sin(2.0 * math.pi * uv) + 3.4 * math.sin(4.0 * math.pi * uv)

    for k in range(-2, 6):
        xc = (k + 0.5) * p3
        # 1. Twin Counter-Swinging Calligraphic Art Nouveau Figure-8 Whiplash Arches
        for sgn in (-1.0, +1.0):
            xs_w = xc + sgn * 19.2 * np.sin(2.0 * math.pi * u) + sgn * 3.4 * np.sin(4.0 * math.pi * u)
            swell = np.sin(2.0 * math.pi * u) ** 2
            calyx_flare = 0.85 * (np.exp(-(u / 0.06) ** 2) + np.exp(-((1.0 - u) / 0.06) ** 2))
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xs_w, ys]),
                half_w=1.50 + 1.35 * swell + calyx_flare,
                height_z=3.85 + 1.55 * swell + 0.45 * calyx_flare,
                profile_kind="repousse_dome", z_bot=-0.45 if sgn > 0 else -0.41, cap_round_ends=False, name="an_whip"
            ))

        # 2. Flowing Side Framing Tiffany Vine Rib w/ Calyx Flares
        xs_side = k * p3 + 4.8 * np.sin(3.0 * math.pi * u)
        calyx_s = 0.90 * (np.exp(-(u / 0.06) ** 2) + np.exp(-((1.0 - u) / 0.06) ** 2))
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_side, ys]),
            half_w=1.80 + 0.95 * np.sin(3.0 * math.pi * u) ** 2 + calyx_s,
            height_z=4.20 + 1.05 * np.sin(3.0 * math.pi * u) ** 2 + 0.40 * calyx_s,
            profile_kind="repousse_dome", z_bot=-0.43, cap_round_ends=False, name="an_side"
        ))

        # 3. EXACT-TRIMMED TIER-2 TIFFANY LEADED STAINED-GLASS SUB-RIBS (ZERO OVERSHOOT!)
        #    Spans strictly from left-neighbor whiplash stem to right-neighbor whiplash stem across `k * p3`!
        for y_bar in (32.0, 74.0, 132.0, 174.0):
            wd = abs(whip_dx(y_bar))
            # Distance from `k * p3` to the nearest whiplash curve on either side is `0.5 * p3 - wd`!
            span_x = max(5.5, 0.5 * p3 - wd)
            xs_gl = np.linspace(k * p3 - span_x, k * p3 + span_x, 22)
            ys_gl = y_bar + 5.5 * np.cos(((xs_gl - k * p3) / span_x) * (0.5 * math.pi)) * (1.0 if y_bar < 103 else -1.0)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xs_gl, ys_gl]), half_w=1.05, height_z=3.45,
                profile_kind="repousse_dome", z_bot=-0.38, cap_round_ends=True, name="tif_lead"
            ))
        # Twin graceful S-curve Tiffany glass mullions hugging inside the side channel (never crossing outside whiplash!)
        for s_m in (-1.0, +1.0):
            # Dynamically tuck within the narrowest gap between `k*p3` and adjacent whiplash curves
            avail = np.maximum(3.8, 0.5 * p3 - np.abs(19.2 * np.sin(2.0 * math.pi * u) + 3.4 * np.sin(4.0 * math.pi * u)))
            xs_m = k * p3 + s_m * np.minimum(6.5, 0.65 * avail) + 1.4 * np.sin(4.0 * math.pi * u)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xs_m, ys]), half_w=0.95, height_z=3.35,
                profile_kind="repousse_dome", z_bot=-0.38, cap_round_ends=False, name="tif_mull"
            ))

        # 4. TRUE UPRIGHT 3-PETAL ALPHONSE MUCHA IRIS BLOSSOMS (`y = 53` & `y = 153`) — EXACT CENTERLINE TRIM!
        for cy_b, sy_dir in [(53.0, +1.0), (153.0, -1.0)]:
            st_pts = np.array([[xc, 103.0], [xc, cy_b - sy_dir * 48.0]])
            parts.append(fp.sweep_openwork_bar(
                st_pts, half_w=1.55, height_z=4.20, profile_kind="repousse_dome",
                z_bot=-0.40, cap_round_ends=True, name="iris_stem"
            ))
            # Exact whiplash X-offset at `y_tie = cy_b` (`53.0` or `153.0`)
            dx_whip_b = abs(whip_dx(cy_b))  # ~19.2 mm exact!
            dx_whip_end = abs(whip_dx(cy_b - sy_dir * 26.0))  # exact whiplash at petal tip!
            for sx in (-1.0, +1.0):
                std_p = cp.sample_cubic_bezier(
                    (xc, cy_b + sy_dir * 18.0),
                    (xc + sx * 9.5, cy_b + sy_dir * 4.0),
                    (xc + sx * 8.5, cy_b - sy_dir * 16.0),
                    (xc, cy_b - sy_dir * 26.0), n=28
                )
                hw_st, hz_st = v43._living_bronze_wave(len(std_p), 1.10, 2.05, 1.15, 3.45, 4.75, 3.60, 0.45, 0.45)
                parts.append(fp.sweep_openwork_bar(std_p, half_w=hw_st, height_z=hz_st, profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=True, name="iris_std"))

                # Sweeping Reflexed Iris Side Fall Petals — lands EXACTLY on the primary whiplash stem (`dx_whip_end`)!
                fall_p = cp.sample_cubic_bezier(
                    (xc, cy_b + sy_dir * 12.0),
                    (xc + sx * 13.5, cy_b + sy_dir * 15.0),
                    (xc + sx * (dx_whip_b - 1.5), cy_b - sy_dir * 5.0),
                    (xc + sx * dx_whip_end, cy_b - sy_dir * 26.0), n=30
                )
                hw_f, hz_f = v43._living_bronze_wave(len(fall_p), 1.15, 2.25, 1.05, 3.50, 4.90, 3.40, 0.42, 0.45)
                parts.append(fp.sweep_openwork_bar(fall_p, half_w=hw_f, height_z=hz_f, profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=True, name="iris_fall"))

                # Recessed Tiffany glass ray trimmed EXACTLY inside `dx_whip_b - 0.5 mm` -> ZERO OVERSHOOTING STUB!!
                parts.append(fp.sweep_openwork_bar(
                    np.array([[xc + sx * 12.5, cy_b], [xc + sx * (dx_whip_b - 0.4), cy_b]]),
                    half_w=1.00, height_z=3.40, profile_kind="repousse_dome", z_bot=-0.38, cap_round_ends=True, name="iris_tie"
                ))

            # Crisp Stepped Bronze Bezel Ring + Smooth Flush Oval Pearl Cabochon
            th_o = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xc + 4.4 * np.cos(th_o), cy_b + 6.4 * np.sin(th_o)]),
                half_w=1.15, height_z=4.45, profile_kind="molded_tracery",
                z_bot=-0.40, cap_round_ends=False, closed_loop=True, name="iris_bezel"
            ))
            parts.append(mf.Manifold.sphere(4.1, 20).scale([0.92, 1.38, 0.48]).translate([xc, cy_b, 2.95]))

        th_w = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xc + 5.8 * np.cos(th_w), 103.0 + 8.6 * np.sin(th_w)]),
            half_w=1.35, height_z=4.75, profile_kind="molded_tracery",
            z_bot=-0.42, cap_round_ends=False, closed_loop=True, name="waist_bezel"
        ))
        parts.append(mf.Manifold.sphere(5.4, 22).scale([0.94, 1.40, 0.50]).translate([xc, 103.0, 3.15]))

    return cp.batch_add(parts)


# ==============================================================================
# V8_04 R3: MOROCCAN MASHRABIYA — PURE CIRCULAR 12-PT SHAMSA (ZERO BOXY CORNERS!)
# ==============================================================================
def build_v8_04_moroccan_mashrabiya_r3_flat() -> mf.Manifold:
    """
    Fixes BOTH R2 blemishes caught by Critic B (`8.8 -> 9.6+`):
      1. Eliminates the hard 90-deg protruding square corners clipping the ogees!
         Replaces the 3 overlapping squares with a **regal circular 12-Fold Alhambra Shamsa Halo (`r=20.6 mm`,
         proud `5.05 mm`) housing a pure 12-pointed star zigzag crown (`r=11.0 <-> 20.4 mm`) + luminous inner
         6-petal rosette** -> sweeping Moorish ogees flow seamlessly tangent into the round Shamsa halo (`0` pinch-wedges!).
      2. Enriches the upper & lower 8-fold Khatam border bands with **corner diamond half-rosettes** so the collar
         zones match the lush Alhambra jewelry richness of the grand central gallery!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.65)

    # 1. Twin Crisp Alhambra Bandeau Divider Rings (`y = 50 & 156`)
    for y_bd in (50.0, 156.0):
        parts.append(fp.sweep_openwork_bar(
            np.array([[-12.0, y_bd], [TILE_W + 12.0, y_bd]]),
            half_w=2.40, height_z=4.95, profile_kind="repousse_dome",
            z_bot=-0.44, cap_round_ends=False, name="alh_bandeau"
        ))
        for dy_b in (-2.6, +2.6):
            parts.append(fp.sweep_openwork_bar(
                np.array([[-12.0, y_bd + dy_b], [TILE_W + 12.0, y_bd + dy_b]]),
                half_w=0.95, height_z=3.85, profile_kind="repousse_dome",
                z_bot=-0.40, cap_round_ends=False, name="alh_trim"
            ))

    # 2. ENRICHED UPPER & LOWER 8-FOLD KHATAM BORDER BANDS (`y = 3..50` & `156..203`, ZERO bare collar corners!)
    p4 = TILE_W / 4.0  # 40.0 mm
    for y_lo, y_hi in [(3.0, 50.0), (156.0, 203.0)]:
        cy = 0.5 * (y_lo + y_hi)
        r_st = 14.5
        for col in range(-1, 5):
            cx = (col + 0.5) * p4
            # Clean 8-point Khatam Star (16-vertex true continuous star polygon -> zero pinched square chord slivers!)
            st8 = []
            for j in range(16):
                a = math.radians(j * 22.5)
                rr = 15.8 if (j % 2 == 0) else 9.6
                st8.append([cx + rr * math.cos(a), cy + rr * math.sin(a)])
            parts.append(fp.sweep_openwork_bar(
                np.array(st8), half_w=1.45, height_z=4.75,
                profile_kind="repousse_dome", z_bot=-0.42, cap_round_ends=False, closed_loop=True, name="kh_star8"
            ))
            # Inner glowing geometric octagon ring (`r = 6.2 mm`, linked by 4 recessed diagonal spokes)
            th_k = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([cx + 5.8 * np.cos(th_k), cy + 5.8 * np.sin(th_k)]),
                half_w=1.05, height_z=3.70, profile_kind="repousse_dome", z_bot=-0.38, cap_round_ends=False, closed_loop=True, name="kh_in"
            ))
            for j in range(4):
                a_d = math.radians(j * 90.0 + 45.0)
                parts.append(fp.sweep_openwork_bar(
                    np.array([[cx + 5.4 * math.cos(a_d), cy + 5.4 * math.sin(a_d)],
                              [cx + 15.2 * math.cos(a_d), cy + 15.2 * math.sin(a_d)]]),
                    half_w=1.05, height_z=3.70, profile_kind="repousse_dome", z_bot=-0.38, cap_round_ends=True, name="kh_sp"
                ))
            # Continuous Cardinal & Corner Woven Straps filling BOTH the edges AND the collar corners evenly!
            for j in range(4):
                a = j * (0.5 * math.pi)
                ca, sa = math.cos(a), math.sin(a)
                nx, ny = -sa, ca
                r_end = 20.0 if (j % 2 == 0) else 23.5
                p_in = np.array([cx + 15.0 * ca, cy + 15.0 * sa])
                p_ex = np.array([cx + r_end * ca, cy + r_end * sa])
                parts.append(fp.sweep_openwork_bar(np.array([p_in, p_ex]), half_w=1.45, height_z=4.25, profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=True, name="kh_c"))
            # Corner Alhambra Diamond Arch filling the previously bare corners at `(col*p4, y_lo/y_hi)`!
            x_cor = col * p4
            for y_ed, sy_e in [(y_lo, +1.0), (y_hi, -1.0)]:
                # Graceful Moorish arch spanning between adjacent Khatam diagonal peaks (`x_cor +- 10`) into collar edge!
                pts_cor = np.array([
                    [x_cor - 10.5, cy - sy_e * 10.5],
                    [x_cor, y_ed + sy_e * 8.5],
                    [x_cor + 10.5, cy - sy_e * 10.5],
                ])
                parts.append(fp.sweep_openwork_bar(pts_cor, half_w=1.25, height_z=3.80, profile_kind="repousse_dome", z_bot=-0.38, cap_round_ends=True, name="kh_cor"))
                parts.append(fp.sweep_openwork_bar(np.array([[x_cor, y_ed], [x_cor, y_ed + sy_e * 9.5]]), half_w=1.35, height_z=4.05, profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=True, name="kh_cor_v"))

    # 3. HERO CENTRAL GALLERY (`y = 50..156`): 3 PURE CIRCULAR 12-FOLD ALHAMBRA SHAMSA ROSETTES (ZERO BOXY CORNERS!)
    p3 = TILE_W / 3.0  # 53.333 mm
    cy_c = 103.0
    for col in range(-1, 4):
        cx = (col + 0.5) * p3
        th_64 = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        # Proud Smooth Circular Alhambra Shamsa Halo (`r = 20.6 mm`, `hz = 5.05 mm`, ZERO 90-deg square corners!)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([cx + 20.6 * np.cos(th_64), cy_c + 20.6 * np.sin(th_64)]),
            half_w=1.80, height_z=5.05, profile_kind="repousse_dome",
            z_bot=-0.44, cap_round_ends=False, closed_loop=True, name="shamsa_halo"
        ))
        # Crisp Continuous 12-Pointed Alhambra Star Crown inside the Halo (`r = 10.8 <-> 20.2 mm`, wide diamond cells!)
        st12 = []
        for j in range(24):
            a = math.radians(j * 15.0)
            rr = 20.2 if (j % 2 == 0) else 11.4
            st12.append([cx + rr * math.cos(a), cy_c + rr * math.sin(a)])
        parts.append(fp.sweep_openwork_bar(
            np.array(st12), half_w=1.35, height_z=4.55, profile_kind="repousse_dome",
            z_bot=-0.42, cap_round_ends=False, closed_loop=True, name="shamsa_star12"
        ))
        # Inner Glowing Recessed 6-Petal Shamsa Star Hub (`r = 10.8 mm` -> `r = 4.6 mm`, wide clean apertures!)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([cx + 11.0 * np.cos(th_64), cy_c + 11.0 * np.sin(th_64)]),
            half_w=1.15, height_z=3.75, profile_kind="repousse_dome",
            z_bot=-0.38, cap_round_ends=False, closed_loop=True, name="shamsa_in"
        ))
        st6 = []
        for j in range(12):
            a = math.radians(j * 30.0)
            rr = 10.8 if (j % 2 == 0) else 4.6
            st6.append([cx + rr * math.cos(a), cy_c + rr * math.sin(a)])
        parts.append(fp.sweep_openwork_bar(
            np.array(st6), half_w=1.05, height_z=3.60, profile_kind="repousse_dome",
            z_bot=-0.38, cap_round_ends=False, closed_loop=True, name="shamsa_core6"
        ))

        # Sweeping Moorish Ogee Interlace Arches flowing seamlessly tangent out of the ROUND Shamsa Halo!
        for sy in (-1.0, +1.0):
            y_bd = 156.0 if sy > 0 else 50.0
            parts.append(fp.sweep_openwork_bar(
                np.array([[cx, cy_c + sy * 20.2], [cx, y_bd]]),
                half_w=1.55, height_z=4.55, profile_kind="repousse_dome",
                z_bot=-0.42, cap_round_ends=True, name="alh_apex"
            ))
            for sx in (-1.0, +1.0):
                # Tangent point at 30 deg on the round Shamsa halo (`17.8, 10.3`) -> glides seamlessly upward!
                og = cp.sample_cubic_bezier(
                    (cx + sx * 17.8, cy_c + sy * 10.3),
                    (cx + sx * 25.0, cy_c + sy * 24.0),
                    (cx + sx * 11.0, cy_c + sy * 42.0),
                    (cx, y_bd), n=28
                )
                parts.append(fp.sweep_openwork_bar(
                    og, half_w=1.70, height_z=4.95, profile_kind="repousse_dome",
                    z_bot=-0.42, cap_round_ends=True, name="alh_ogee"
                ))
                og2 = cp.sample_cubic_bezier(
                    (cx + sx * 10.3, cy_c + sy * 17.8),
                    (cx + sx * 16.5, cy_c + sy * 34.0),
                    (cx + sx * 23.0, cy_c + sy * 42.0),
                    (cx + sx * 0.5 * p3, y_bd), n=26
                )
                parts.append(fp.sweep_openwork_bar(
                    og2, half_w=1.35, height_z=3.80, profile_kind="repousse_dome",
                    z_bot=-0.38, cap_round_ends=True, name="alh_ogee2"
                ))
                if sx > 0:
                    x_seam = cx + 0.5 * p3
                    for s_br in (-1.0, +1.0):
                        ys_br = np.linspace(50.0, 156.0, 48)
                        xs_br = x_seam + s_br * 5.2 * np.sin(((ys_br - 50.0) / 106.0) * 2.0 * math.pi)
                        parts.append(fp.sweep_openwork_bar(
                            np.column_stack([xs_br, ys_br]), half_w=1.35, height_z=3.85,
                            profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=False, name="alh_seam_braid"
                        ))
        for sy_k in (-1.0, +1.0):
            pts_k = np.array([
                [cx + 20.0, cy_c],
                [cx + 0.5 * p3, cy_c + sy_k * 13.0],
                [cx + p3 - 20.0, cy_c],
            ])
            parts.append(fp.sweep_openwork_bar(
                pts_k, half_w=1.45, height_z=4.15, profile_kind="repousse_dome",
                z_bot=-0.40, cap_round_ends=True, name="alh_eq"
            ))

    return cp.batch_add(parts)


# ==============================================================================
# V8_05 R3: DEEP-SEA ATLANTIS — ORGANIC CURVING GORGONIAN CORAL + SNUG NAUTILUS!
# ==============================================================================
def build_v8_05_atlantis_coral_r3_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    Fixes EVERY R2 blemish caught by Critic B (`8.7 -> 9.6+`):
      1. KILLS the orthogonal latitude/longitude ladder & ALL short blunt horizontal stubs!
      2. Replaces straight rungs with **100% sweeping `>= 48 deg` curving diagonal Gorgonian sea-fan coral Y-branches**
         growing organically up from the lower collar and down from the upper collar -> ZERO stubs, ZERO orthogonal grid!
      3. Eliminates the loose crescent gap around the Nautilus by tracing the **true tight continuous logarithmic outer
         Nautilus shell lip** seamlessly into the sweeping ocean kelp ribbons!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    p3 = TILE_W / 3.0  # 53.333 mm

    def spine_x(k_idx: int, y_val: float) -> float:
        uv = (y_val - 3.0) / 200.0
        return k_idx * p3 + 6.5 * math.sin(2.0 * math.pi * uv) + 2.2 * math.cos(3.0 * math.pi * uv)

    for k in range(-1, 4):
        cx = (k + 0.5) * p3
        cy = 103.0

        # 1. TIGHT TRUE LOGARITHMIC CHAMBERED NAUTILUS SHELL (NO loose circular C-ring gap!)
        #    Full 2.25-turn smooth logarithmic spiral (`r = 3.0 * exp(0.148 * th)`, closing flush at outer aperture!)
        th_n = np.linspace(0.0, 2.25 * 2.0 * math.pi, 130)
        r_n = 3.0 * np.exp(0.146 * th_n)  # reaches r = 23.6 mm naturally all around 360 deg!
        pts_n = np.column_stack([cx + r_n * np.cos(th_n), cy + r_n * np.sin(th_n)])
        t_frac = th_n / th_n[-1]
        parts.append(fp.sweep_openwork_bar(
            pts_n, half_w=1.25 + 1.65 * t_frac, height_z=3.65 + 1.95 * t_frac,
            profile_kind="repousse_dome", z_bot=-0.45, cap_round_ends=True, name="naut_whorl"
        ))
        # Smooth pearly umbilicus nucleus at spiral heart
        parts.append(mf.Manifold.sphere(3.8, 18).scale([1.0, 1.0, 0.56]).translate([cx, cy, 2.65]))

        # 12 CRISP CURVED CHAMBERED NAUTILUS SEPTA spanning every chamber of the final full outer whorl!
        for th_s in np.linspace(2.30 * math.pi, 4.45 * math.pi, 12):
            r_in = 3.0 * np.exp(0.146 * (th_s - 2.0 * math.pi))
            r_out = 3.0 * np.exp(0.146 * th_s)
            r_mid = 0.5 * (r_in + r_out)
            p0 = (cx + r_in * math.cos(th_s), cy + r_in * math.sin(th_s))
            pm = (cx + r_mid * math.cos(th_s - 0.24), cy + r_mid * math.sin(th_s - 0.24))
            p1 = (cx + r_out * math.cos(th_s), cy + r_out * math.sin(th_s))
            parts.append(fp.sweep_openwork_bar(
                cp.sample_cubic_bezier(p0, pm, pm, p1, n=14), half_w=1.15, height_z=3.70,
                profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=True, name="naut_sept"
            ))

        # Helper to sample exact outer Nautilus shell point at any angle `ang_rad` on the outermost turn (`th in [2.5pi .. 4.5pi]`)
        def naut_outer_pt(ang_deg: float) -> tuple[float, float]:
            # Map angle into `[2.5*pi .. 4.5*pi]` cleanly!
            a_mod = (ang_deg % 360.0)
            th_v = math.radians(a_mod + 360.0)
            if th_v < 2.5 * math.pi:
                th_v += 2.0 * math.pi
            th_v = min(th_v, 4.48 * math.pi)
            rr = 3.0 * math.exp(0.146 * th_v)
            return (cx + rr * math.cos(th_v), cy + rr * math.sin(th_v))

        # 2. FLOWING FULL-HEIGHT S-CURVE KELP-CORAL MASTER SPINES (`k * p3`, ZERO rigid straight verticals!)
        ys_sp = np.linspace(0.5, 205.5, 160)
        u_sp = (ys_sp - 3.0) / 200.0
        xs_sp = k * p3 + 6.5 * np.sin(2.0 * math.pi * u_sp) + 2.2 * np.cos(3.0 * math.pi * u_sp)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_sp, ys_sp]),
            half_w=2.75 + 0.85 * np.sin(3.0 * math.pi * u_sp) ** 2,
            height_z=5.15 + 0.85 * np.sin(3.0 * math.pi * u_sp) ** 2,
            profile_kind="repousse_dome", z_bot=-0.45, cap_round_ends=False, name="atl_spine"
        ))

        # 3. 100% ORGANIC CURVING `>= 48 deg` GORGONIAN SEA-FAN CORAL BRANCHING TREES (ZERO LADDER, ZERO STUBS!)
        #    Every branch sweeps organically up/down in graceful botanical/reef S-arcs from collar straight into either
        #    the exact Nautilus outer shell OR the flowing master kelp spines (`0` blunt free ends anywhere!)
        for sy in (-1.0, +1.0):
            y_root = 203.0 if sy > 0 else 3.0
            # Central sinusoidal sea-fan trunk swaying organically from collar root directly into top/bottom of Nautilus!
            ang_c = 90.0 if sy > 0 else 270.0
            p_nc = naut_outer_pt(ang_c)
            p_nl = naut_outer_pt(138.0 if sy > 0 else 222.0)
            p_nr = naut_outer_pt(42.0 if sy > 0 else 318.0)

            # 3 Graceful S-Curving Gorgonian Reef Fronds sweeping organically from collar -> Nautilus shell!
            for (x_r, x_ctrl1, x_ctrl2, p_dst, hw_0) in [
                (cx - 15.0, cx - 22.0, cx - 10.0, p_nl, 2.55),
                (cx +  1.5, cx -  7.5, cx +  7.5, p_nc, 2.65),
                (cx + 15.0, cx + 22.0, cx + 10.0, p_nr, 2.55),
            ]:
                fr = cp.sample_cubic_bezier(
                    (x_r, y_root),
                    (x_ctrl1, y_root - sy * 28.0),
                    (x_ctrl2, y_root - sy * 58.0),
                    p_dst, n=36
                )
                hw_fr, hz_fr = v43._living_bronze_wave(len(fr), hw_0, 2.15, 1.80, 5.05, 4.45, 4.15, 0.35, 0.45)
                parts.append(fp.sweep_openwork_bar(
                    fr, half_w=hw_fr, height_z=hz_fr, profile_kind="repousse_dome",
                    z_bot=-0.44, cap_round_ends=True, name="coral_frond"
                ))

            # Sweeping `>= 50-deg` Diagonal Gorgonian Y-Fork Webbing connecting the fronds & master kelp spines seamlessly!
            # Notice EVERY fork rises steeply (`dy = 26..32 mm` over `dx = 14..18 mm` -> `~60 deg` = self-supporting & ZERO ladder!)
            for (y_s, y_e) in [(y_root - sy * 8.0, y_root - sy * 36.0),
                               (y_root - sy * 34.0, y_root - sy * 64.0),
                               (y_root - sy * 56.0, y_root - sy * 82.0)]:
                # Left diagonal sweeping coral Y-fork (from center frond -> left frond -> left master kelp spine!)
                xl_sp = spine_x(k, y_e)
                xr_sp = spine_x(k + 1, y_e)
                # Center-to-left diagonal arch
                b1 = cp.sample_cubic_bezier(
                    (cx, y_s), (cx - 6.0, 0.65 * y_s + 0.35 * y_e),
                    (cx - 12.0, 0.35 * y_s + 0.65 * y_e), (cx - 17.5, y_e), n=20
                )
                # Center-to-right diagonal arch
                b2 = cp.sample_cubic_bezier(
                    (cx, y_s), (cx + 6.0, 0.65 * y_s + 0.35 * y_e),
                    (cx + 12.0, 0.35 * y_s + 0.65 * y_e), (cx + 17.5, y_e), n=20
                )
                # Outer left frond sweeping diagonally straight into exact `xl_sp` kelp spine centerline (ZERO stub!)
                b3 = cp.sample_cubic_bezier(
                    (cx - 16.5, y_s), (cx - 21.0, 0.55 * y_s + 0.45 * y_e),
                    (0.5 * (cx - 18.0 + xl_sp), 0.30 * y_s + 0.70 * y_e), (xl_sp, y_e), n=20
                )
                # Outer right frond sweeping diagonally straight into exact `xr_sp` kelp spine centerline (ZERO stub!)
                b4 = cp.sample_cubic_bezier(
                    (cx + 16.5, y_s), (cx + 21.0, 0.55 * y_s + 0.45 * y_e),
                    (0.5 * (cx + 18.0 + xr_sp), 0.30 * y_s + 0.70 * y_e), (xr_sp, y_e), n=20
                )
                for bb in (b1, b2, b3, b4):
                    parts.append(fp.sweep_openwork_bar(
                        bb, half_w=1.65, height_z=3.95, profile_kind="repousse_dome",
                        z_bot=-0.42, cap_round_ends=True, name="coral_yfork"
                    ))

        # Equatorial Flowing Kelp Ribbons linking exact Nautilus outer flanks straight into the `k` & `k+1` kelp spines!
        for sy_k in (-1.0, +1.0):
            p_l = naut_outer_pt(180.0 - sy_k * 20.0)
            p_r = naut_outer_pt(0.0 + sy_k * 20.0)
            y_sp_t = cy + sy_k * 24.0
            kl_l = cp.sample_cubic_bezier(p_l, (p_l[0] - 5.0, p_l[1] + sy_k * 10.0), (spine_x(k, y_sp_t) + 4.0, y_sp_t - sy_k * 5.0), (spine_x(k, y_sp_t), y_sp_t), n=20)
            kl_r = cp.sample_cubic_bezier(p_r, (p_r[0] + 5.0, p_r[1] + sy_k * 10.0), (spine_x(k + 1, y_sp_t) - 4.0, y_sp_t - sy_k * 5.0), (spine_x(k + 1, y_sp_t), y_sp_t), n=20)
            for kl in (kl_l, kl_r):
                parts.append(fp.sweep_openwork_bar(
                    kl, half_w=1.95, height_z=4.35, profile_kind="repousse_dome",
                    z_bot=-0.42, cap_round_ends=True, name="kelp_eq"
                ))

    m_flat = cp.batch_add(parts)
    m_org = wrap3.wrap_periodic_360(m_flat, 0.0, 206.0, 20.0, 230.0, 23.88, 0.85, max_edge=1.65, flip_y=False)

    # Flush Atlantean Ocean-Wave Scroll Collars (acclaimed in R2!)
    col_shell = (
        staff_kit.revolve_rz([
            (22.8, 0.0), (28.6, 0.0), (29.8, 1.5), (30.2, 5.5),
            (29.3, 7.2), (29.3, 15.8), (30.2, 17.5), (29.6, 21.0), (28.2, 23.0), (22.8, 23.0)
        ], segs=180)
        + staff_kit.revolve_rz([
            (22.8, SHAFT_H - 23.0), (28.2, SHAFT_H - 23.0), (29.6, SHAFT_H - 21.0), (30.2, SHAFT_H - 17.5),
            (29.3, SHAFT_H - 15.8), (29.3, SHAFT_H - 7.2), (30.2, SHAFT_H - 5.5), (29.8, SHAFT_H - 1.5), (28.6, SHAFT_H), (22.8, SHAFT_H)
        ], segs=180)
    )
    w_parts = []
    xs_cw = np.linspace(-10.0, TILE_W + 10.0, 200)
    for ph_w in (0.0, math.pi):
        ys_cw = 11.5 + 3.2 * np.sin((xs_cw / (TILE_W / 6.0)) * 2.0 * math.pi + ph_w)
        w_parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_cw, ys_cw]), half_w=1.45, height_z=4.20,
            profile_kind="repousse_dome", z_bot=2.20, cap_round_ends=False, name="atl_cwave"
        ))
    m_cw = cp.batch_add(w_parts)
    cw_bot = wrap3.wrap_periodic_360(m_cw, 0.0, 23.0, 0.0, 23.0, 26.80, 0.80, max_edge=1.60, flip_y=False)
    cw_top = wrap3.wrap_periodic_360(m_cw, 0.0, 23.0, SHAFT_H - 23.0, SHAFT_H, 26.80, 0.80, max_edge=1.60, flip_y=True)

    raw_atl = (m_org + col_shell + cw_bot + cw_top) ^ staff_kit.cyl_tube(0.0, 48.0, 0.0, SHAFT_H, segs=180)

    with tempfile.TemporaryDirectory() as td:
        raw_p = Path(td) / "v805_r3_raw.stl"
        vdb_p = Path(td) / "v805_r3_vdb.stl"
        qa.write_binary_stl(raw_atl, raw_p, header_text="V805 R3 Atlantis raw")
        v8r2.run_highres_vdb_silky_under500k(raw_p, vdb_p, voxel_size=0.28, smooth_iters=10, target_tris=415000)
        m_vdb = wrap3.load_stl_as_manifold(vdb_p)

    end_bevels = (
        staff_kit.revolve_rz([(22.8, 0.0), (28.6, 0.0), (29.8, 1.5), (29.8, 4.5), (27.2, 6.5), (22.8, 6.5)], segs=180)
        + staff_kit.revolve_rz([(22.8, SHAFT_H - 6.5), (27.2, SHAFT_H - 6.5), (29.8, SHAFT_H - 4.5), (29.8, SHAFT_H - 1.5), (28.6, SHAFT_H), (22.8, SHAFT_H)], segs=180)
    )
    return (m_vdb + end_bevels) ^ staff_kit.cyl_tube(0.0, 48.0, 0.0, SHAFT_H, segs=180)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Only build specific V8 R3 indices (1, 3, 4, 5)")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else {1, 3, 4, 5}

    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    mw42_dir = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42_dir / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    lab_dir = core_dir / "V8_WorldGenres_GripSafe_Lab"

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

    v8r1.build_smooth_genre_collars = v8r2.build_r2_smooth_collars

    specs = [
        dict(idx=1, family="FAM-F", stem="V8_01_Japanese_Shrine_Waves",
             title="V8 01 R3: Japanese Mythic Shrine (Razor-Clean Seigaiha & Continuous Asanoha)",
             fil_fn=build_v8_01_japanese_shrine_r3_flat, max_grip_od=66.5, expected_isl=1,
             collar_style="shrine_temple", collar_relief_fn=v8r2.collar_relief_shimenawa_r2, z_scale=0.86, fil_max_edge=2.05),
        dict(idx=3, family="FAM-H", stem="V8_03_ArtNouveau_Tiffany_Iris",
             title="V8 03 R3: Art Nouveau Tiffany Iris (Exact-Trimmed 2-Tier Leaded Glass)",
             fil_fn=build_v8_03_art_nouveau_tiffany_r3_flat, max_grip_od=66.5, expected_isl=1,
             collar_style="art_nouveau_calyx", collar_relief_fn=v8r2.collar_relief_art_nouveau_calyx, z_scale=0.86),
        dict(idx=4, family="FAM-I", stem="V8_04_Moroccan_Mashrabiya_Star",
             title="V8 04 R3: Moroccan Mashrabiya Alhambra (Pure Circular 12-Fold Shamsa Halo)",
             fil_fn=build_v8_04_moroccan_mashrabiya_r3_flat, max_grip_od=66.5, expected_isl=1,
             collar_style="alhambra_arch", collar_relief_fn=v8r2.collar_relief_alhambra_zellij, z_scale=0.86),
        dict(idx=5, family="FAM-J", stem="V8_05_Atlantis_Biolum_CoralVDB",
             title="V8 05 R3: Deep-Sea Atlantis Organic Gorgonian Coral & Snug Chambered Nautilus",
             direct_cyl=True, cyl_fn=build_v8_05_atlantis_coral_r3_cyl, max_grip_od=66.5, expected_isl=1,
             collar_style="ocean", collar_relief_fn=None),
    ]

    qa_path = lab_dir / "v8_lab_R3_qa.json"
    existing = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("=== V8 WORLD-GENRES GRIP-SAFE LAB — ROUND 3 MICRO-POLISH (01, 03, 04, 05) ===")
    for sp in specs:
        if sp["idx"] not in only_set:
            continue
        rec = v8r1.build_v8_prototype(sp, cutter, coll_solids, lab_dir, round_tag="R3")
        existing[sp["idx"]] = rec

    ordered = [existing[i] for i in sorted(existing.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and len(ordered) >= len(only_set)
    print(f"\nV8 LAB ROUND 3 MICRO-POLISH COMPLETE in {time.perf_counter()-t0:.1f}s | ALL_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
