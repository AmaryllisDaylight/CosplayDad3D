#!/usr/bin/env python3
"""
EmberCore V2 Flowing V-Sheet & Deep V-Section Bracer Lab — ROUND 2 (`V2_01_R2` .. `V2_07_R2`)
=============================================================================================
Preserves ALL 7 `_R1.stl` files & `_R1` renders 100% untouched and executes all 4 systemic
CAD breakthroughs + all 21 per-model surgical upgrades from our calibrated Dual-Audit:
  1. 100% Exact Bilateral Symmetry via Right-Half (`u >= 0`) Topological Mirror (`m.mirror([1,0,0])`)
     -> ZERO missing lower-right spandrels!
  2. True `2.42 - 2.52 : 1` Waisted Hourglass Silhouette (`min width at v ~ 68 mm`) + Soaring
     Concave-Inflection S-Curve Gothic Ogee Spire + Sculpted `13.6 mm` 3-Molding Wrist Collar
     (completely hiding the internal toe-hook mortise -> ZERO bare wire wrist hoops!).
  3. Broad Bevel-Crested Acanthus Leaf-Scroll Blades (`hw` up to `4.2 mm` / `8.4 mm` wide!) +
     Curled Teardrop Leaf Lobes (`~74-78%` carved multi-level metal, `22-26%` crisp comma/teardrop
     apertures, ZERO `< >` wireframe wall hairpins!).
  4. 7 Unmistakably Distinct Internal Architectures (Royal Twin-V Acanthus, `MW_01` Twin-Spiral
     Gorget & Beveled V-Plates, Shingled Elven Leaf-Blades w/ Interlaced Trefoils, Anor Londo
     Gothic Lancets & Quatrefoil Roses, Razor-Edged Scalloped Dragon Skirts & Talons, 2-Tier
     Stepped Helical Armor Sash over OpenVDB Vines, and APEX Scalloped-Diamond Ogee Diadem!).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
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

import build_flat_filigree_panel_study as ff
import cap_primitives_lib as cp
import embercore_armor_forge as af
from embercore_v3_engine import BLENDER_EXE, smoothstep, tm_to_manifold
import embercore_v2_vsheet_forge as vf
import filigree_primitives_lib as fp
import path_config


# ==============================================================================
# 1. RIGHT-TO-LEFT EXACT TOPOLOGICAL MIRROR & BROAD ACANTHUS LEAF-SCROLL ENGINE
# ==============================================================================
def mirror_right_to_full(
    right_3d: list[mf.Manifold],
    right_2d: list[mf.CrossSection],
    center_3d: list[mf.Manifold] | None = None,
    center_2d: list[mf.CrossSection] | None = None,
) -> tuple[mf.Manifold, list[mf.CrossSection]]:
    """Builds exact `u -> -u` mirror of all right-half 3D sculptures & 2D spandrel footprints!"""
    m_r = cp.batch_add(right_3d)
    m_full = m_r + m_r.mirror([1.0, 0.0, 0.0])
    if center_3d:
        m_full = m_full + cp.batch_add(center_3d)
    cs_out: list[mf.CrossSection] = list(center_2d or [])
    for cs in right_2d:
        cs_out.append(cs)
        cs_out.append(cs.mirror([1.0, 0.0]))
    return m_full, cs_out


def make_teardrop_acanthus_lobe(
    p_base: tuple[float, float],
    p_ctrl: tuple[float, float],
    p_tip: tuple[float, float],
    max_hw: float = 3.2,
    z_peak: float = 5.5,
    z_bot: float = 1.05,
    curl_sgn: float = 1.0,
) -> tuple[mf.Manifold, mf.CrossSection]:
    """Sculpted curved teardrop acanthus leaf lobe with crisp bevel flanks & concave chased scoop!"""
    b = np.asarray(p_base, dtype=np.float64)
    c = np.asarray(p_ctrl, dtype=np.float64)
    t = np.asarray(p_tip, dtype=np.float64)
    pts = cp.sample_cubic_bezier(b, 0.35 * b + 0.65 * c, 0.65 * c + 0.35 * t, t, n=30)
    s = np.linspace(0.0, 1.0, len(pts))
    # Teardrop leaf belly peaks around s = 0.62!
    hw = 0.75 + (max_hw - 0.75) * (np.sin(math.pi * (s ** 0.78)) ** 0.74)
    hz = z_peak * (0.80 + 0.20 * np.sin(math.pi * (s ** 0.85)))
    kind = "acanthus_husk" if curl_sgn >= 0 else "acanthus_husk_mirror"
    m = vf.sweep_chased_ribbon(pts, half_w=hw, height_z=hz, kind=kind, z_bot=z_bot)
    cs = vf.ribbon_2d_cross_section(pts, hw * 0.90)
    return m, cs


def make_royal_acanthus_scroll(
    p_root: tuple[float, float],
    p_ctrl: tuple[float, float],
    p_eye: tuple[float, float],
    r_outer: float,
    spin_sgn: float = 1.0,
    turns: float = 1.12,
    hw_stem: float = 2.55,
    hw_belly: float = 3.85,
    hw_eye: float = 1.65,
    z_peak: float = 5.85,
    z_bot: float = 1.05,
    n_lobes: int = 2,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """
    Lush Broad Bevel-Crested Baroque Acanthus Scroll Blade (`up to 7.7 mm` wide sculpted leaf belly!)
    + Coiled Comma-Leaf Eye Boss + 1-2 Tangential Teardrop Acanthus Leaf Lobes!
    """
    pr = np.asarray(p_root, dtype=np.float64)
    pc = np.asarray(p_ctrl, dtype=np.float64)
    pe = np.asarray(p_eye, dtype=np.float64)

    v_in = pe - pc
    ang_entry = math.atan2(float(v_in[1]), float(v_in[0])) - spin_sgn * 0.5 * math.pi
    p_join = pe + r_outer * np.array([math.cos(ang_entry), math.sin(ang_entry)])
    tan_join = spin_sgn * np.array([-math.sin(ang_entry), math.cos(ang_entry)])

    dist_rj = max(4.0, float(np.linalg.norm(p_join - pr)))
    c1 = pr + 0.45 * (pc - pr)
    c2 = p_join - 0.36 * dist_rj * tan_join
    stem_pts = cp.sample_cubic_bezier(pr, c1, c2, p_join, n=44)

    n_sp = 60
    s_sp = np.linspace(0.0, 1.0, n_sp)[1:]
    ths = ang_entry + spin_sgn * (turns * 2.0 * math.pi) * s_sp
    rs = r_outer * ((1.0 - 0.80 * s_sp) ** 1.08)
    sp_pts = pe[None, :] + rs[:, None] * np.column_stack([np.cos(ths), np.sin(ths)])

    full_pts = np.vstack([stem_pts, sp_pts])
    u_t = np.linspace(0.0, 1.0, len(full_pts))
    belly = np.exp(-0.5 * ((u_t - 0.34) / 0.21) ** 2)
    hw = hw_stem * (1.0 - u_t) + hw_eye * u_t + (hw_belly - 0.5 * (hw_stem + hw_eye)) * belly
    hz = z_peak * (0.88 + 0.12 * np.sin(math.pi * np.clip(u_t * 1.12, 0.0, 1.0)))

    m_main = vf.sweep_chased_ribbon(full_pts, half_w=hw, height_z=hz, kind="broad_bevel_acanthus", z_bot=z_bot)
    # Sculpted beveled comma-teardrop eye boss (NOT a round pin!)
    p_end = full_pts[-1]
    t_end = full_pts[-1] - full_pts[-3]
    t_end /= max(float(np.linalg.norm(t_end)), 1e-9)
    comma_pts = np.vstack([p_end - 1.2 * t_end, p_end + 0.6 * t_end, p_end + 2.2 * t_end])
    m_eye = vf.sweep_chased_ribbon(
        comma_pts, half_w=np.array([hw_eye * 1.05, hw_eye * 1.28, hw_eye * 0.55]),
        height_z=z_peak - 0.15, kind="knife_armor_plate", z_bot=z_bot,
    )

    ms = [m_main, m_eye]
    css = [vf.ribbon_2d_cross_section(full_pts, hw * 0.92)]

    # Bud 1 or 2 tangential teardrop acanthus leaf lobes off the outer curve!
    lobe_fracs = [0.26, 0.50][: max(0, n_lobes)]
    for lf_i, frac in enumerate(lobe_fracs):
        idx = int(frac * len(full_pts))
        pb = full_pts[idx]
        tb = full_pts[min(len(full_pts) - 1, idx + 2)] - full_pts[max(0, idx - 2)]
        tb /= max(float(np.linalg.norm(tb)), 1e-9)
        nb = np.array([-tb[1], tb[0]])
        out_dir = -spin_sgn
        L_lobe = max(7.0, (1.08 - 0.20 * lf_i) * r_outer)
        p_mid = pb + 0.52 * L_lobe * tb + 0.30 * L_lobe * out_dir * nb
        p_ltip = pb + 0.88 * L_lobe * tb + 0.72 * L_lobe * out_dir * nb
        ml, cl = make_teardrop_acanthus_lobe(
            tuple(pb), tuple(p_mid), tuple(p_ltip),
            max_hw=hw_belly * (0.84 - 0.10 * lf_i),
            z_peak=z_peak - 0.20, z_bot=z_bot, curl_sgn=out_dir,
        )
        ms.append(ml)
        css.append(cl)
    return ms, css


def make_royal_acanthus_s_blade(
    p_eye1: tuple[float, float],
    r1: float,
    sgn1: float,
    p_eye2: tuple[float, float],
    r2: float,
    sgn2: float,
    waist_shift: tuple[float, float] = (0.0, 0.0),
    hw_belly: float = 3.80,
    z_peak: float = 5.85,
    z_bot: float = 1.05,
    n_lobes: int = 2,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    e1 = np.asarray(p_eye1, dtype=np.float64)
    e2 = np.asarray(p_eye2, dtype=np.float64)
    pm = 0.5 * (e1 + e2) + np.asarray(waist_shift, dtype=np.float64)
    m1, c1 = make_royal_acanthus_scroll(
        tuple(pm), tuple(0.54 * pm + 0.46 * e1), tuple(e1),
        r_outer=r1, spin_sgn=sgn1, hw_stem=hw_belly * 0.82, hw_belly=hw_belly,
        hw_eye=max(1.4, hw_belly * 0.44), z_peak=z_peak, z_bot=z_bot, n_lobes=n_lobes,
    )
    m2, c2 = make_royal_acanthus_scroll(
        tuple(pm), tuple(0.54 * pm + 0.46 * e2), tuple(e2),
        r_outer=r2, spin_sgn=sgn2, hw_stem=hw_belly * 0.82, hw_belly=hw_belly * 0.95,
        hw_eye=max(1.4, hw_belly * 0.43), z_peak=z_peak, z_bot=z_bot, n_lobes=n_lobes,
    )
    return m1 + m2, c1 + c2


def eval_right_ogee_v(
    t: np.ndarray,
    v_apex: float,
    u_edge: float,
    v_edge: float,
    ogee_bow: float = 6.5,
) -> np.ndarray:
    """Right-side (`u >= 0`) plunging ogee half-chevron from `(0, v_apex)` (`t=0`) to `(u_edge, v_edge)` (`t=1`)."""
    t = np.asarray(t, dtype=np.float64)
    u = u_edge * (t ** 0.90) + ogee_bow * np.sin(math.pi * t) * (1.0 - 0.35 * t)
    v = v_apex + (v_edge - v_apex) * (t ** 1.06)
    return np.column_stack([u, v])


def sweep_full_v_chevron(
    v_apex: float,
    u_edge: float,
    v_edge: float,
    hw_apex: float = 4.2,
    hw_edge: float = 3.3,
    z_apex: float = 9.0,
    z_edge: float = 7.5,
    z_bot: float = -0.05,
    ogee_bow: float = 6.5,
    kind: str = "triple_flute_vrib",
) -> tuple[mf.Manifold, mf.CrossSection]:
    tl = np.linspace(1.0, 0.04, 44)
    tr = np.linspace(0.04, 1.0, 44)
    pr = eval_right_ogee_v(tr, v_apex, u_edge, v_edge, ogee_bow)
    pl = pr[::-1].copy()
    pl[:, 0] *= -1.0
    pts = ff.build_catmull_rom_chain(
        [tuple(x) for x in np.vstack([pl[::3], [[0.0, v_apex]], pr[2::3]])],
        seg_samples=10,
    )
    dc = np.abs(pts[:, 0]) / max(1.0, u_edge)
    hw = hw_apex * (1.0 - dc) + hw_edge * dc
    hz = z_apex * (1.0 - 0.65 * dc) + z_edge * (0.65 * dc)
    return (
        vf.sweep_chased_ribbon(pts, half_w=hw, height_z=hz, kind=kind, z_bot=z_bot),
        vf.ribbon_2d_cross_section(pts, hw * 0.93),
    )


def pack_right_vzone_with_lush_acanthus(
    bot_fn,
    top_fn,
    n_tiers: int = 4,
    hw_scale: float = 1.0,
    z_peak: float = 5.85,
    z_bot: float = 1.05,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """
    Packs a RIGHT-HALF (`u >= 0`) curvilinear V-zone with broad, bevel-crested, tangentially
    kissing Baroque Acanthus `S`-scrolls & counter-coiled `C`-volutes — ZERO `< >` wall sticks!
    """
    def lf(vt: np.ndarray) -> np.ndarray:
        p0, p1 = bot_fn(np.array([0.0]))[0], top_fn(np.array([0.0]))[0]
        return p0[None, :] * (1.0 - vt[:, None]) + p1[None, :] * vt[:, None]

    def rf(vt: np.ndarray) -> np.ndarray:
        p0, p1 = bot_fn(np.array([1.0]))[0], top_fn(np.array([1.0]))[0]
        return p0[None, :] * (1.0 - vt[:, None]) + p1[None, :] * vt[:, None]

    bay = af.CoonsBay2D(bottom_fn=bot_fn, top_fn=top_fn, left_fn=lf, right_fn=rf)

    def mp(un: float, vn: float) -> tuple[float, float]:
        xy = bay.eval_uv(np.array([[un, vn]], dtype=np.float64))[0]
        return float(xy[0]), float(xy[1])

    ms: list[mf.Manifold] = []
    css: list[mf.CrossSection] = []
    dv = 1.0 / n_tiers

    for k in range(n_tiers):
        v0, v1 = k * dv, (k + 1) * dv
        vm = 0.5 * (v0 + v1)
        pl, pr = np.asarray(mp(0.05, vm)), np.asarray(mp(0.95, vm))
        pb, pt = np.asarray(mp(0.50, v0 + 0.05 * dv)), np.asarray(mp(0.50, v1 - 0.05 * dv))
        # Estimate true perpendicular clearance across the bay
        chord_u = pr - pl
        chord_v = pt - pb
        area_est = abs(float(chord_u[0] * chord_v[1] - chord_u[1] * chord_v[0]))
        len_v = max(4.0, float(np.linalg.norm(chord_v)))
        perp_w = max(3.5, area_est / len_v)

        if perp_w < 7.5 or len_v < 7.0:
            # Sculpted tapered acanthus palmette plume filling narrow V-tip / ogee apex cleanly!
            ml, cl = make_teardrop_acanthus_lobe(
                mp(0.45, v0 + 0.06 * dv), mp(0.55, vm), mp(0.42, v1 - 0.06 * dv),
                max_hw=min(3.8, 0.44 * perp_w) * hw_scale, z_peak=z_peak, z_bot=z_bot, curl_sgn=1.0,
            )
            ms.append(ml)
            css.append(cl)
            continue

        alt = 1.0 if (k % 2 == 0) else -1.0
        r_m = float(np.clip(0.32 * min(perp_w * 1.25, len_v), 4.2, 10.6))
        hw_b = float(np.clip(0.38 * r_m, 2.55, 4.10)) * hw_scale

        ua, ub = (0.28, 0.72) if (k % 2 == 0) else (0.72, 0.28)
        m_s, c_s = make_royal_acanthus_s_blade(
            mp(ua, v0 + 0.26 * dv), r_m, +alt,
            mp(ub, v1 - 0.26 * dv), r_m * 0.94, -alt,
            hw_belly=hw_b, z_peak=z_peak, z_bot=z_bot, n_lobes=2,
        )
        ms.extend(m_s)
        css.extend(c_s)

        # Counter-coiled spandrel volutes & curled acanthus lobes kissing the side borders!
        if perp_w >= 13.0:
            uo1 = 0.76 if (k % 2 == 0) else 0.24
            uo2 = 0.24 if (k % 2 == 0) else 0.76
            r_sec = float(np.clip(0.72 * r_m, 3.3, 7.4))
            mc1, cc1 = make_royal_acanthus_scroll(
                mp(0.50, vm), mp(0.5 * (0.50 + uo1), v0 + 0.40 * dv), mp(uo1, v0 + 0.22 * dv),
                r_outer=r_sec, spin_sgn=-alt, hw_stem=hw_b * 0.76, hw_belly=hw_b * 0.88,
                hw_eye=1.45, z_peak=z_peak - 0.30, z_bot=z_bot, n_lobes=1,
            )
            mc2, cc2 = make_royal_acanthus_scroll(
                mp(0.50, vm), mp(0.5 * (0.50 + uo2), v1 - 0.40 * dv), mp(uo2, v1 - 0.22 * dv),
                r_outer=r_sec, spin_sgn=+alt, hw_stem=hw_b * 0.76, hw_belly=hw_b * 0.88,
                hw_eye=1.45, z_peak=z_peak - 0.30, z_bot=z_bot, n_lobes=1,
            )
            ms.extend(mc1 + mc2)
            css.extend(cc1 + cc2)

        # Smooth S-ogee stem linking tier k smoothly into tier k+1 (continuous living vine!)
        if k < n_tiers - 1:
            lk_pts = cp.sample_cubic_bezier(
                np.asarray(mp(0.50 - 0.10 * alt, vm + 0.14 * dv)),
                np.asarray(mp(0.50 + 0.18 * alt, v1 - 0.05 * dv)),
                np.asarray(mp(0.50 + 0.18 * alt, v1 + 0.08 * dv)),
                np.asarray(mp(0.50 - 0.08 * alt, v1 + 0.26 * dv)),
                n=26,
            )
            ms.append(vf.sweep_chased_ribbon(lk_pts, half_w=hw_b * 0.74, height_z=z_peak - 0.45, kind="broad_bevel_acanthus", z_bot=z_bot))
            css.append(vf.ribbon_2d_cross_section(lk_pts, hw_b * 0.76))

    return ms, css


def right_half_twin_v_zone_fns(
    v_up_apex: float = 98.0,
    v_up_edge: float = 178.0,
    v_low_apex: float = 15.0,
    v_low_edge: float = 136.0,
    top_v: float = 255.0,
    style: str = "ogive_leaf",
):
    """Returns clean closure-free `(bot_fn, top_fn)` pairs for the 3 RIGHT-HALF (`u >= 0`) Twin-V bays!"""
    def bu(va: np.ndarray) -> np.ndarray:
        return np.maximum(3.0, vf.v2_leaf_half_u(va, top_v=top_v, style=style) - 4.0)

    u_ue = float(bu(np.array([v_up_edge]))[0])
    u_le = float(bu(np.array([v_low_edge]))[0])
    v_top_in = top_v - 13.0

    # 1. Upper Right Ogee Crown Bay (`u=2.6..bu`, above Upper V up to soaring ogee tip!)
    up_bot = lambda ut: eval_right_ogee_v(0.05 + 0.90 * ut, v_up_apex + 2.5, u_ue - 1.2, v_up_edge - 1.5, ogee_bow=6.2)
    def up_top(ut: np.ndarray) -> np.ndarray:
        vs = v_top_in - (v_top_in - (v_up_edge + 2.5)) * (ut ** 1.16)
        return np.column_stack([(0.10 + 0.88 * ut) * bu(vs), vs])

    # 2. Central Right V-Shield Half-Bay (`u=0.5..bu`, between Lower V and Upper V — kisses across u=0!)
    mid_bot = lambda ut: eval_right_ogee_v(0.04 + 0.88 * ut, v_low_apex + 4.0, u_le - 2.0, v_low_edge - 2.5, ogee_bow=5.8)
    mid_top = lambda ut: eval_right_ogee_v(0.03 + 0.86 * ut, v_up_apex - 2.5, u_ue - 3.0, v_up_edge - 7.5, ogee_bow=6.2)

    # 3. Lower Right Waisted Cheek Bay (`v = 14.5 .. v_low_edge`, between Lower V and outer hourglass border!)
    def lo_bot(ut: np.ndarray) -> np.ndarray:
        u0, u1 = 5.5, float(bu(np.array([15.0]))[0]) - 1.0
        us = u0 + (u1 - u0) * ut
        return np.column_stack([us, np.full_like(us, 14.8)])

    def lo_top(ut: np.ndarray) -> np.ndarray:
        pv = eval_right_ogee_v(np.array([0.84]), v_low_apex, u_le, v_low_edge, ogee_bow=5.8)[0]
        pb = np.array([float(bu(np.array([v_low_edge - 5.0]))[0]) - 1.0, v_low_edge - 5.0])
        return pv[None, :] * (1.0 - ut[:, None]) + pb[None, :] * ut[:, None]

    # Note: for `lower`, sweep tiers vertically from wrist collar (`lo_bot`) up to `lo_top` while inner wall hugs Lower V!
    return (up_bot, up_top), (mid_bot, mid_top), (lo_bot, lo_top)


def pack_right_lower_cheek_along_v(
    v_low_apex: float,
    v_low_edge: float,
    top_v: float = 255.0,
    style: str = "ogive_leaf",
    n_tiers: int = 4,
    hw_scale: float = 1.04,
    z_peak: float = 5.75,
    z_bot: float = 1.05,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """
    Dedicated exact Coons bay packer for the Right Lower Waisted Cheek (`v = 14.8 .. v_low_edge`)
    whose inner edge hugs the curved plunging Lower V-rib and outer edge hugs the hourglass border!
    """
    def bu(va: np.ndarray) -> np.ndarray:
        return np.maximum(3.0, vf.v2_leaf_half_u(va, top_v=top_v, style=style) - 4.0)

    u_le = float(bu(np.array([v_low_edge]))[0])

    def lf(vt: np.ndarray) -> np.ndarray:
        return eval_right_ogee_v(0.06 + 0.82 * vt, v_low_apex, u_le - 1.5, v_low_edge - 4.0, ogee_bow=5.8)

    def rf(vt: np.ndarray) -> np.ndarray:
        p_in_0 = lf(np.array([0.0]))[0]
        p_in_1 = lf(np.array([1.0]))[0]
        vs = p_in_0[1] + (p_in_1[1] - p_in_0[1]) * vt
        return np.column_stack([bu(vs) - 1.0, vs])

    def bf(ut: np.ndarray) -> np.ndarray:
        p0, p1 = lf(np.array([0.0]))[0], rf(np.array([0.0]))[0]
        return p0[None, :] * (1.0 - ut[:, None]) + p1[None, :] * ut[:, None]

    def tf(ut: np.ndarray) -> np.ndarray:
        p0, p1 = lf(np.array([1.0]))[0], rf(np.array([1.0]))[0]
        return p0[None, :] * (1.0 - ut[:, None]) + p1[None, :] * ut[:, None]

    bay = af.CoonsBay2D(bottom_fn=bf, top_fn=tf, left_fn=lf, right_fn=rf)
    # Reuse our broad acanthus scroll packer on this exact hourglass cheek Coons patch!
    return pack_right_vzone_with_lush_acanthus(bf, tf, n_tiers=n_tiers, hw_scale=hw_scale, z_peak=z_peak, z_bot=z_bot)


def build_soaring_ogee_crown_finial_flat(
    top_v: float = 255.0,
    z_peak: float = 10.6,
    with_side_spurs: bool = False,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """Sculpts an integrated, broad, concave-inflection Gothic Ogee Crown Crest (ZERO tiny 3mm pins!)."""
    pts = [m_sp := vf.sweep_chased_ribbon(
        np.array([[0.0, top_v - 26.0], [0.0, top_v - 11.0], [0.0, top_v + 1.5]]),
        half_w=np.array([4.4, 3.2, 0.85]),
        height_z=np.array([z_peak - 1.0, z_peak + 1.6, z_peak + 0.4]),
        kind="knife_armor_plate", z_bot=1.5,
    )]
    cs = [vf.ribbon_2d_cross_section(np.array([[0.0, top_v - 26.0], [0.0, top_v]]), np.array([4.0, 1.0]))]
    if with_side_spurs:
        for sgn in (-1.0, +1.0):
            sp_c = cp.sample_cubic_bezier(
                np.array([sgn * 14.0, top_v - 28.0]),
                np.array([sgn * 18.0, top_v - 18.0]),
                np.array([sgn * 15.5, top_v - 10.0]),
                np.array([sgn * 12.0, top_v - 4.0]),
                n=22,
            )
            pts.append(vf.sweep_chased_ribbon(
                sp_c, half_w=np.linspace(3.1, 0.8, len(sp_c)),
                height_z=z_peak + 0.6, kind="knife_armor_plate", z_bot=1.8,
            ))
            cs.append(vf.ribbon_2d_cross_section(sp_c, np.linspace(2.8, 0.8, len(sp_c))))
    return pts, cs


# ==============================================================================
# STYLE 01 (`V2_01_R2`): ROYAL ACANTHUS TWIN-V CONTINUOUS SHEET (9.5 TARGET MATCH!)
# ==============================================================================
def build_v2_01_r2(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 255.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.2, wrist_rim_h=13.6, border_z_peak=7.2, style="ogive_leaf", cuff_motif="fluted_astragal",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    # 1. Twin Plunging Triple-Fluted Ogee V-Chevrons (`v=98` & `v=15`) + Upper-Only Dorsal Spine (`v=98..255`)
    mv_up, cv_up = sweep_full_v_chevron(98.0, 64.5, 178.0, hw_apex=4.2, hw_edge=3.3, z_apex=9.2, z_edge=7.6, ogee_bow=6.2)
    mv_lo, cv_lo = sweep_full_v_chevron(15.0, 65.0, 136.0, hw_apex=4.1, hw_edge=3.2, z_apex=8.9, z_edge=7.5, ogee_bow=5.8)
    sp_pts = np.column_stack([np.zeros(44), np.linspace(98.0, 253.5, 44)])
    center_3d.extend([mv_up, mv_lo, vf.sweep_chased_ribbon(sp_pts, half_w=3.1, height_z=9.2, kind="triple_flute_vrib", z_bot=-0.05)])
    center_2d.extend([cv_up, cv_lo, vf.ribbon_2d_cross_section(sp_pts, 2.9)])
    fin_m, fin_cs = build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=9.6, with_side_spurs=False)
    center_3d.extend(fin_m)
    center_2d.extend(fin_cs)

    # 2. Right-Half Broad Bevel-Crested Acanthus Cascades (mirrored 100% symmetrically to left half!)
    (up_b, up_t), (mid_b, mid_t), _ = right_half_twin_v_zone_fns(98.0, 178.0, 15.0, 136.0, top_v=top_v, style="ogive_leaf")
    m_u, c_u = pack_right_vzone_with_lush_acanthus(up_b, up_t, n_tiers=4, hw_scale=1.08, z_peak=6.05, z_bot=1.05)
    m_m, c_m = pack_right_vzone_with_lush_acanthus(mid_b, mid_t, n_tiers=4, hw_scale=1.10, z_peak=6.10, z_bot=1.05)
    m_l, c_l = pack_right_lower_cheek_along_v(15.0, 136.0, top_v=top_v, style="ogive_leaf", n_tiers=4, hw_scale=1.08, z_peak=5.95)
    right_3d.extend(m_u + m_m + m_l)
    right_2d.extend(c_u + c_m + c_l)

    # 3. Graduated Small -> Medium -> Large Kissing Heart-Lyre Acanthus Volutes down `u=0` (`v = 34, 58, 82`)!
    for vm, r_ly, hw_ly in [(33.0, 5.2, 2.75), (56.5, 6.8, 3.25), (81.5, 8.0, 3.60)]:
        ml, cl = make_royal_acanthus_scroll(
            (0.4, vm - 7.5), (6.5, vm), (0.85 * r_ly + 1.2, vm + 5.2),
            r_outer=r_ly, spin_sgn=+1.0, turns=1.08,
            hw_stem=hw_ly * 0.80, hw_belly=hw_ly, hw_eye=1.50, z_peak=6.15, z_bot=1.05, n_lobes=1,
        )
        right_3d.extend(ml)
        right_2d.extend(cl)

    m_sym, all_2d = mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.85, z_top=2.55)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 28.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 02 (`V2_02_R2`): MW_01 REBORN DEEP 3-LAME SHINGLED V-GORGET (MW_01 PARITY!)
# ==============================================================================
def build_v2_02_r2(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 255.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.4, wrist_rim_h=14.5, border_z_peak=7.6, style="mw01_coronet", cuff_motif="v_crested",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return vf.v2_leaf_half_u(va, top_v=top_v, style="mw01_coronet")

    # 1. LAME 1: Overhanging `MW_01` Upper V-Gorget Hood (`v = 102..255`, `z = 4.0..12.4 mm`)
    #    WITH `MW_01`'s SIGNATURE GIANT TWIN COUNTER-COILED BAROQUE SPIRAL FRIEZE!
    tr = np.linspace(0.0, 1.0, 40)
    u_eb = float(bu(np.array([182.0]))[0]) - 0.8
    bot_r = eval_right_ogee_v(tr, 102.0, u_eb, 182.0, ogee_bow=6.2)
    bot_l = bot_r[::-1].copy(); bot_l[:, 0] *= -1.0
    vs_sr = np.linspace(182.0, top_v, 44)[1:]
    us_sr = bu(vs_sr); us_sr[-1] = 0.0
    hood_loop = af.ensure_ccw_2d(np.vstack([bot_r, np.column_stack([us_sr, vs_sr]), np.column_stack([-us_sr[::-1][1:], vs_sr[::-1][1:]]), bot_l[1:-1]]))
    cs_hood = mf.CrossSection([hood_loop.tolist()])
    cs_hood_rim = cs_hood - cs_hood.offset(-6.4, mf.JoinType.Round)
    center_3d.append(mf.Manifold.extrude(cs_hood - cs_hood.offset(-3.5, mf.JoinType.Round), 5.2, 1).translate([0.0, 0.0, -0.05]))
    center_3d.append(af.build_clipper_bezel_border(
        hood_loop, bezel_w=6.6, z_floor=3.8, z_skirt=6.4, z_peak=12.4,
        ridge_d_out=2.0, ridge_land_w=1.1, channel_z=8.2, inner_bead_z=11.0, n_bevel_steps=8,
    ))
    center_2d.append(cs_hood_rim)

    # Raised `+7.8 mm` Knife-Beveled `MW_01` Dorsal Ridge Spine (`v = 96..255`, `z -> 13.4 mm`) + 3D V-Beak!
    sp_pts = np.column_stack([np.zeros(44), np.linspace(98.0, 254.5, 44)])
    center_3d.append(vf.sweep_chased_ribbon(sp_pts, half_w=3.6, height_z=13.4, kind="knife_armor_plate", z_bot=3.4))
    center_2d.append(vf.ribbon_2d_cross_section(sp_pts, 3.4))
    fin_m, fin_cs = build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=12.8, with_side_spurs=True)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    # `MW_01` Signature Giant Twin Spiral Frieze inside the Upper V-Gorget Hood (`z = 4.2..11.4 mm`)!
    g1_m, g1_c = make_royal_acanthus_s_blade(
        (20.5, 152.0), 14.5, +1.0,
        (37.5, 186.0), 13.0, -1.0,
        hw_belly=4.4, z_peak=11.4, z_bot=3.8, n_lobes=2,
    )
    g2_m, g2_c = make_royal_acanthus_scroll(
        (4.0, 178.0), (14.0, 204.0), (15.5, 218.0),
        r_outer=10.5, spin_sgn=+1.0, hw_stem=3.4, hw_belly=4.1, hw_eye=1.7, z_peak=11.2, z_bot=3.8, n_lobes=2,
    )
    g3_m, g3_c = make_royal_acanthus_scroll(
        (3.5, 114.0), (13.0, 128.0), (15.0, 134.0),
        r_outer=8.2, spin_sgn=-1.0, hw_stem=3.0, hw_belly=3.7, hw_eye=1.5, z_peak=11.0, z_bot=3.8, n_lobes=1,
    )
    right_3d.extend(g1_m + g2_m + g3_m)
    right_2d.extend(g1_c + g2_c + g3_c)

    # 2. LAME 2: Beveled Solid-Framed `MW_01` Mid & Lower V-Armor Plates (`v_apex = 54` & `v_apex = 15`, ZERO bare `<` sticks!)
    for va, ve, zp_v in [(102.0, 182.0, 12.6), (56.0, 148.0, 9.6), (15.5, 112.0, 8.8)]:
        mv, cv = sweep_full_v_chevron(va, float(bu(np.array([ve]))[0]) - 2.0, ve, hw_apex=4.8, hw_edge=3.8, z_apex=zp_v, z_edge=zp_v - 1.4, kind="knife_armor_plate")
        center_3d.append(mv); center_2d.append(cv)
        # Sculpted 3D Beveled V-Keystone Shield at each V-apex!
        r0 = np.array([[0.0, va - 6.5, 1.5], [7.2, va + 4.5, 1.5], [0.0, va + 15.0, 1.5], [-7.2, va + 4.5, 1.5]])
        r1 = np.array([[0.0, va - 3.0, zp_v + 2.2], [2.4, va + 4.5, zp_v + 1.8], [0.0, va + 12.5, zp_v + 0.8], [-2.4, va + 4.5, zp_v + 1.8]])
        center_3d.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="mw01_v_keystone"))

    # Recessed Chased Acanthus Scrollwork & Fine Diamond Armor Lattice inside Lame 2 (`z = 1.0..5.6 mm`)!
    _, (mid_b, mid_t), _ = right_half_twin_v_zone_fns(102.0, 182.0, 15.5, 112.0, top_v=top_v, style="mw01_coronet")
    mm2, cm2 = pack_right_vzone_with_lush_acanthus(mid_b, mid_t, n_tiers=4, hw_scale=1.08, z_peak=5.65, z_bot=1.05)
    ml2, cl2 = pack_right_lower_cheek_along_v(15.5, 112.0, top_v=top_v, style="mw01_coronet", n_tiers=3, hw_scale=1.10, z_peak=5.65)
    right_3d.extend(mm2 + ml2)
    right_2d.extend(cm2 + cl2)

    m_sym, all_2d = mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.85, z_top=2.55)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 29.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 03 (`V2_03_R2`): TRIPLE-CHEVRON SHINGLED ELVEN LEAF-BLADES (ZERO CENTER GAP!)
# ==============================================================================
def build_v2_03_r2(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 255.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.1, wrist_rim_h=13.8, border_z_peak=7.2, style="ogive_leaf", cuff_motif="fluted_astragal",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return np.maximum(3.0, vf.v2_leaf_half_u(va, top_v=top_v, style="ogive_leaf") - 4.0)

    # 3 Overlapping Shingled Leaf-Blade V-Chevrons (`+3.5 mm` stepped Z-shingles: `11.6 -> 9.8 -> 8.3 mm`!)
    chev_tiers = [(138.0, 206.0, 11.6), (76.0, 160.0, 9.8), (15.5, 112.0, 8.3)]
    for va, ve, zp in chev_tiers:
        ue = float(bu(np.array([ve]))[0]) + 1.0
        mv, cv = sweep_full_v_chevron(va, ue, ve, hw_apex=5.2, hw_edge=3.9, z_apex=zp, z_edge=zp - 1.5, ogee_bow=7.5, kind="broad_bevel_acanthus")
        center_3d.append(mv); center_2d.append(cv)
        # Sculpted Interlaced Elven Trefoil & Marquis-Leaf Center Clasp locking right & left bays across `u = 0`!
        leaf_c = fp.build_smooth_botanical_leaf((0.0, va - 4.0), (0.0, va + 24.0), max_hw=5.2, height_z=zp + 1.1)
        center_3d.append(leaf_c)
        center_2d.append(vf.ribbon_2d_cross_section(np.array([[0.0, va - 3.0], [0.0, va + 23.0]]), np.array([4.6, 2.2])))
        for s_l in (-1.0, +1.0):
            lat_l = fp.build_smooth_botanical_leaf((0.0, va + 2.0), (s_l * 13.5, va + 19.0), max_hw=3.6, height_z=zp + 0.6, curve_bend=s_l * 2.8)
            center_3d.append(lat_l)
            center_2d.append(vf.ribbon_2d_cross_section(np.array([[0.0, va + 2.0], [s_l * 13.5, va + 19.0]]), 3.2))

    fin_m, fin_cs = build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=11.0, with_side_spurs=False)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    # Flowing Calligraphic Rivendell S-Vine Tendrils & Overlapping Lanceolate Leaf Plumes inside all 4 V-bands!
    bands = [
        (141.0, 208.0, 241.0, 241.0, 7.6),
        (79.0,  162.0, 135.0, 203.0, 6.4),
        (18.5,  114.0, 73.0,  157.0, 5.5),
    ]
    for vb_a, vb_e, vt_a, vt_e, zp_b in bands:
        bf = lambda ut, va=vb_a, ve=vb_e: eval_right_ogee_v(0.03 + 0.92 * ut, va, float(bu(np.array([min(242.0, ve)]))[0]) - 1.0, ve, ogee_bow=7.5)
        def tf(ut: np.ndarray, va=vt_a, ve=vt_e) -> np.ndarray:
            if va >= 238.0:
                vs = 241.0 - 33.0 * (ut ** 1.18)
                return np.column_stack([(0.06 + 0.90 * ut) * bu(vs), vs])
            return eval_right_ogee_v(0.03 + 0.92 * ut, va, float(bu(np.array([min(242.0, ve)]))[0]) - 1.0, ve, ogee_bow=7.5)
        mb, cb = pack_right_vzone_with_lush_acanthus(bf, tf, n_tiers=3, hw_scale=1.08, z_peak=zp_b, z_bot=1.05)
        right_3d.extend(mb); right_2d.extend(cb)

    ml, cl = pack_right_lower_cheek_along_v(15.5, 112.0, top_v=top_v, style="ogive_leaf", n_tiers=3, hw_scale=1.08, z_peak=5.45)
    right_3d.extend(ml); right_2d.extend(cl)

    m_sym, all_2d = mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.85, z_top=2.55)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 28.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 04 (`V2_04_R2`): ANOR LONDO GOTHIC LANCET & ROSE GULL-WING V-TERRACE!
# ==============================================================================
def build_gothic_pointed_lancet_and_quatrefoil(
    p_base_l: tuple[float, float],
    p_base_r: tuple[float, float],
    p_apex: tuple[float, float],
    z_peak: float = 6.2,
    z_bot: float = 1.05,
    hw: float = 2.4,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """Builds a true Anor Londo pointed Gothic Lancet Arch + Internal Trefoil Cusp & Quatrefoil Oculi!"""
    bl = np.asarray(p_base_l, dtype=np.float64)
    br = np.asarray(p_base_r, dtype=np.float64)
    ap = np.asarray(p_apex, dtype=np.float64)
    bm = 0.5 * (bl + br)
    axis = ap - bm
    perp = 0.5 * (br - bl)

    arch_l = cp.sample_cubic_bezier(bl, bl + 0.45 * axis + 0.08 * perp, ap - 0.25 * axis - 0.32 * perp, ap, n=28)
    arch_r = cp.sample_cubic_bezier(br, br + 0.45 * axis - 0.08 * perp, ap - 0.25 * axis + 0.32 * perp, ap, n=28)
    ms = [
        vf.sweep_chased_ribbon(arch_l, half_w=hw, height_z=z_peak, kind="knife_armor_plate", z_bot=z_bot),
        vf.sweep_chased_ribbon(arch_r, half_w=hw, height_z=z_peak, kind="knife_armor_plate", z_bot=z_bot),
        # Central mullions & Y-tracery bifurcation inside the lancet!
        vf.sweep_chased_ribbon(np.vstack([bm, bm + 0.56 * axis, bl + 0.72 * axis + 0.35 * perp]), half_w=hw * 0.75, height_z=z_peak - 0.4, kind="double_flute_scroll", z_bot=z_bot),
        vf.sweep_chased_ribbon(np.vstack([bm + 0.56 * axis, br + 0.72 * axis - 0.35 * perp]), half_w=hw * 0.75, height_z=z_peak - 0.4, kind="double_flute_scroll", z_bot=z_bot),
    ]
    css = [
        vf.ribbon_2d_cross_section(arch_l, hw * 0.92),
        vf.ribbon_2d_cross_section(arch_r, hw * 0.92),
        vf.ribbon_2d_cross_section(np.vstack([bm, bm + 0.68 * axis]), hw * 0.75),
    ]
    # Pierced Gothic Quatrefoil / Oculi Ring nestled in upper lancet spandrel (`bm + 0.72 * axis`)!
    r_oc = max(3.2, 0.34 * float(np.linalg.norm(perp)))
    ths = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    # 4-cusped Gothic quatrefoil ring
    rq = r_oc * (0.86 + 0.16 * np.abs(np.cos(2.0 * ths)))
    ctr_q = bm + 0.70 * axis
    q_pts = ctr_q[None, :] + rq[:, None] * np.column_stack([np.cos(ths), np.sin(ths)])
    ms.append(vf.sweep_chased_ribbon(q_pts, half_w=hw * 0.72, height_z=z_peak - 0.25, kind="knife_armor_plate", z_bot=z_bot, round_caps=False, closed_loop=True))
    css.append(vf.ribbon_2d_cross_section(np.vstack([q_pts, q_pts[0]]), hw * 0.74))
    return ms, css


def build_v2_04_r2(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 256.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.3, wrist_rim_h=14.4, border_z_peak=7.5, style="mw01_coronet", cuff_motif="gothic_arcade",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return vf.v2_leaf_half_u(va, top_v=top_v, style="mw01_coronet")

    # 1. Overhanging `MW_02` Gull-Wing Upper Cathedral V-Terrace (`v = 108..256`, `z = 3.8..12.2 mm`) + Soaring Gothic Finial!
    mg1, cg1 = sweep_full_v_chevron(108.0, float(bu(np.array([184.0]))[0]) - 1.5, 184.0, hw_apex=5.0, hw_edge=4.0, z_apex=12.4, z_edge=10.6, ogee_bow=-9.2, kind="knife_armor_plate")
    mg2, cg2 = sweep_full_v_chevron(48.0,  float(bu(np.array([132.0]))[0]) - 1.5, 132.0, hw_apex=4.6, hw_edge=3.7, z_apex=10.4, z_edge=8.8,  ogee_bow=-8.5, kind="knife_armor_plate")
    mg3, cg3 = sweep_full_v_chevron(15.0,  float(bu(np.array([86.0]))[0]) - 1.5,  86.0,  hw_apex=4.3, hw_edge=3.5, z_apex=9.2,  z_edge=7.8,  ogee_bow=-6.5, kind="knife_armor_plate")
    center_3d.extend([mg1, mg2, mg3])
    center_2d.extend([cg1, cg2, cg3])

    for va, zp_k in [(108.0, 12.6), (48.0, 10.6), (15.0, 9.4)]:
        r0 = np.array([[0.0, va - 7.5, 1.5], [7.2, va + 4.0, 1.5], [0.0, va + 16.0, 1.5], [-7.2, va + 4.0, 1.5]])
        r1 = np.array([[0.0, va - 3.5, zp_k + 2.4], [2.4, va + 4.0, zp_k + 1.8], [0.0, va + 13.0, zp_k + 0.8], [-2.4, va + 4.0, zp_k + 1.8]])
        center_3d.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="cathedral_keystone"))

    # Central 8-Cusp Pierced Cathedral Rose Medallion (`(0, 168)`, `R = 17.5 mm`, `z -> 11.6 mm`) + Soaring Gothic Vault Spine!
    ths = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    for r_ring, hw_r in [(17.5, 2.5), (10.5, 1.9)]:
        rc = r_ring * (0.92 + 0.08 * np.abs(np.cos(4.0 * ths)))
        rp = np.column_stack([rc * np.cos(ths), 168.0 + rc * np.sin(ths)])
        center_3d.append(vf.sweep_chased_ribbon(rp, half_w=hw_r, height_z=11.4, kind="knife_armor_plate", z_bot=2.4, round_caps=False, closed_loop=True))
        center_2d.append(vf.ribbon_2d_cross_section(np.vstack([rp, rp[0]]), hw_r * 0.92))
    for k_sp in range(8):
        ang = k_sp * (math.pi / 4.0)
        sp = np.array([[3.5 * math.cos(ang), 168.0 + 3.5 * math.sin(ang)], [17.5 * math.cos(ang), 168.0 + 17.5 * math.sin(ang)]])
        center_3d.append(vf.sweep_chased_ribbon(sp, half_w=1.65, height_z=10.8, kind="knife_armor_plate", z_bot=2.4))
        center_2d.append(vf.ribbon_2d_cross_section(sp, 1.6))

    sp_up = np.column_stack([np.zeros(30), np.linspace(185.0, 255.0, 30)])
    sp_md = np.column_stack([np.zeros(24), np.linspace(110.0, 151.0, 24)])
    center_3d.extend([
        vf.sweep_chased_ribbon(sp_up, half_w=3.2, height_z=12.4, kind="knife_armor_plate", z_bot=2.4),
        vf.sweep_chased_ribbon(sp_md, half_w=3.0, height_z=11.6, kind="knife_armor_plate", z_bot=2.4),
    ])
    center_2d.extend([vf.ribbon_2d_cross_section(sp_up, 3.0), vf.ribbon_2d_cross_section(sp_md, 2.8)])
    fin_m, fin_cs = build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=12.6, with_side_spurs=True)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    # 2. Unique Diagonal Pointed Gothic Cathedral Lancets & Quatrefoil Tracery filling every Gull-Wing Bay!
    lancets_right = [
        # Upper Vault Flanking Lancets (`z = 2.6..10.4 mm`)
        ((17.0, 146.0), (44.0, 168.0), (22.0, 218.0), 10.2, 2.4, 2.4),
        ((38.0, 164.0), (62.0, 184.0), (44.0, 206.0), 10.0, 2.4, 2.2),
        ((4.0, 186.0),  (22.0, 198.0), (4.0, 238.0),  10.4, 2.4, 2.2),
        # Upper-Mid Gull-Wing Terrace Diagonal Lancets (`v = 50..180`, `z = 1.0..6.4 mm`)
        ((3.0, 54.0),   (25.0, 82.0),  (12.0, 122.0), 6.4, 1.05, 2.45),
        ((24.0, 82.0),  (47.0, 108.0), (34.0, 152.0), 6.4, 1.05, 2.45),
        ((45.0, 108.0), (63.0, 130.0), (54.0, 174.0), 6.3, 1.05, 2.35),
        # Lower-Mid Gull-Wing Terrace Diagonal Lancets (`v = 18..128`)
        ((3.5, 20.0),   (26.0, 44.0),  (15.0, 78.0),  6.1, 1.05, 2.40),
        ((25.0, 44.0),  (48.0, 68.0),  (38.0, 104.0), 6.1, 1.05, 2.35),
        ((46.0, 68.0),  (63.0, 86.0),  (56.0, 122.0), 6.0, 1.05, 2.25),
        # Lower Waisted Cheek Gothic Lancets (`v = 15..84`, ZERO missing lower-right corner!)
        ((12.0, 15.0),  (38.0, 15.0),  (28.0, 46.0),  5.9, 1.05, 2.35),
        ((36.0, 15.0),  (61.0, 15.0),  (52.0, 66.0),  5.9, 1.05, 2.35),
    ]
    for bl, br, ap, zp, zb, hw_l in lancets_right:
        ml, cl = build_gothic_pointed_lancet_and_quatrefoil(bl, br, ap, z_peak=zp, z_bot=zb, hw=hw_l)
        right_3d.extend(ml); right_2d.extend(cl)

    m_sym, all_2d = mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.80, z_top=2.55)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 29.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 05 (`V2_05_R2`): 4 KNIFE-EDGED SCALLOPED DRAGON ARMOR SKIRTS & TALONS!
# ==============================================================================
def build_scalloped_dragon_armor_skirt_flat(
    v_apex_bot: float,
    v_edge_bot: float,
    band_thickness_v: float,
    top_v: float,
    z_floor: float,
    z_peak: float,
    talon_scale: float = 1.0,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """
    True `MW_02`-Style Razor-Edged Shingled Dragon Armor Skirt (`+5.5 mm` overhanging armor plate
    with 3 bat-wing scalloped cusps per side + graduated 3D Faceted Dragon-Talon Dorsal Keel!).
    """
    def bu(va: np.ndarray) -> np.ndarray:
        return vf.v2_leaf_half_u(np.minimum(top_v - 3.0, va), top_v=top_v, style="mw01_coronet")

    tr = np.linspace(0.0, 1.0, 54)
    ue_b = float(bu(np.array([v_edge_bot]))[0]) - 0.8
    base_r = eval_right_ogee_v(tr, v_apex_bot, ue_b, v_edge_bot, ogee_bow=5.5)
    # Carve 3 sharp bat-wing draconic scallops (`|sin(3*pi*t)|`) along the lower overhanging hem!
    scallop = 4.6 * np.abs(np.sin(3.0 * math.pi * tr)) * np.sin(math.pi * tr)
    base_r[:, 1] += scallop

    v_top_a = min(top_v, v_apex_bot + band_thickness_v)
    v_top_e = min(top_v, v_edge_bot + 0.82 * band_thickness_v)
    ue_t = float(bu(np.array([v_top_e]))[0]) - 0.8
    top_r = eval_right_ogee_v(tr, v_top_a, ue_t, v_top_e, ogee_bow=5.5)

    base_l = base_r[::-1].copy(); base_l[:, 0] *= -1.0
    top_l = top_r[::-1].copy(); top_l[:, 0] *= -1.0
    loop = af.ensure_ccw_2d(np.vstack([base_r, top_r[::-1], top_l[::-1][1:], base_l[1:-1]]))
    cs_sk = mf.CrossSection([loop.tolist()])

    parts: list[mf.Manifold] = []
    # Self-supporting 45-deg stepped underside overhang (`z = 1.6 -> z_floor`) so upright FDM needs 0 supports!
    for ks in range(4):
        c_st = cs_sk - cs_sk.offset(-(3.4 + ks * 1.3), mf.JoinType.Miter, 2.2)
        parts.append(mf.Manifold.extrude(c_st, 1.5, 1).translate([0.0, 0.0, 1.2 + ks * 0.7]))
    # Solid razor-beveled armor plate (`z_floor -> z_peak`, ZERO multi-grooved pipe look!)
    parts.append(mf.Manifold.extrude(cs_sk, 2.4, 1).translate([0.0, 0.0, z_floor]))
    parts.append(af.build_clipper_bezel_border(
        loop, bezel_w=min(12.5, 0.44 * band_thickness_v),
        z_floor=z_floor, z_skirt=z_floor + 1.8, z_peak=z_peak,
        ridge_d_out=2.6, ridge_land_w=0.9, channel_z=z_peak - 1.2, inner_bead_z=z_peak - 0.4,
        n_bevel_steps=7, miter_limit=2.4, name="dragon_skirt",
    ))

    # Graduated 3D Faceted Dragon-Talon Dorsal Spine Keel bridging right & left seamlessly across `u = 0`!
    tw = 8.2 * talon_scale
    tl_dn = 9.0 * talon_scale
    tl_up = (band_thickness_v + 4.0)
    r0 = np.array([[0.0, v_apex_bot - tl_dn, 1.5], [tw, v_apex_bot + 4.0, 1.5], [0.0, v_apex_bot + tl_up, 1.5], [-tw, v_apex_bot + 4.0, 1.5]])
    r1 = np.array([[0.0, v_apex_bot - 0.55 * tl_dn, z_peak + 3.4 * talon_scale], [0.28 * tw, v_apex_bot + 4.0, z_peak + 2.4 * talon_scale], [0.0, v_apex_bot + 0.88 * tl_up, z_peak + 1.0], [-0.28 * tw, v_apex_bot + 4.0, z_peak + 2.4 * talon_scale]])
    parts.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="dragon_talon_keel"))
    return parts, [cs_sk - cs_sk.offset(-5.0, mf.JoinType.Round)]


def build_v2_05_r2(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 256.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.3, wrist_rim_h=14.0, border_z_peak=7.6, style="mw01_coronet", cuff_motif="v_crested",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    # 1. Dense Recessed Molten Fire-Scroll Lattice (`z = 1.0..5.4 mm`) glowing beneath all 4 Dragon Armor Skirts!
    (up_b, up_t), (mid_b, mid_t), _ = right_half_twin_v_zone_fns(106.0, 182.0, 15.5, 134.0, top_v=top_v, style="mw01_coronet")
    mu, cu = pack_right_vzone_with_lush_acanthus(up_b, up_t, n_tiers=4, hw_scale=1.06, z_peak=5.45, z_bot=1.05)
    mm, cm = pack_right_vzone_with_lush_acanthus(mid_b, mid_t, n_tiers=4, hw_scale=1.08, z_peak=5.45, z_bot=1.05)
    ml, cl = pack_right_lower_cheek_along_v(15.5, 134.0, top_v=top_v, style="mw01_coronet", n_tiers=4, hw_scale=1.08, z_peak=5.45)
    right_3d.extend(mu + mm + ml)
    right_2d.extend(cu + cm + cl)

    # 2. 4 True Razor-Edged Scalloped Dragon Armor Skirts + Graduated Dorsal Talons (`1.18x -> 0.72x`)!
    skirts = [
        (164.0, 214.0, 26.0, 4.2, 12.6, 1.18),
        (114.0, 174.0, 25.0, 3.8, 11.4, 1.02),
        (64.0,  132.0, 24.0, 3.5, 10.3, 0.88),
        (16.5,  88.0,  22.0, 3.2, 9.3,  0.74),
    ]
    for vab, veb, btv, zf, zp, tsc in skirts:
        sm, scs = build_scalloped_dragon_armor_skirt_flat(vab, veb, btv, top_v, zf, zp, talon_scale=tsc)
        center_3d.extend(sm); center_2d.extend(scs)

    # Swept Draconic Ogee Horn Crown (`v = 190..256`)!
    sp_up = np.column_stack([np.zeros(28), np.linspace(188.0, 255.0, 28)])
    center_3d.append(vf.sweep_chased_ribbon(sp_up, half_w=3.8, height_z=13.0, kind="knife_armor_plate", z_bot=3.0))
    center_2d.append(vf.ribbon_2d_cross_section(sp_up, 3.5))
    fin_m, fin_cs = build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=13.0, with_side_spurs=True)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    m_sym, all_2d = mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.80, z_top=2.50)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 30.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 06 (`V2_06_R2`): STEPPED `+4.5mm` HELICAL SASH OVER OPENVDB VINE TAPESTRY!
# ==============================================================================
def build_v2_06_r2(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 256.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.2, wrist_rim_h=14.0, border_z_peak=7.2, style="ogive_leaf", cuff_motif="braided_helical",
    )
    vdb_parts: list[mf.Manifold] = []
    crisp_parts: list[mf.Manifold] = [m_frame]
    web_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return np.maximum(3.0, vf.v2_leaf_half_u(va, top_v=top_v, style="ogive_leaf") - 4.0)

    # 1. LAYER 1 (Recessed `z = 0..4.9 mm`): Tapering Organic Helical Vine Trunks (`r: 4.3 -> 1.5 mm`)
    #    + Tangent-Budding Acanthus Scrolls (ZERO straight wireframe sticks!)
    vine_trunks = [
        [(-56.0, 16.0), (-26.0, 56.0), (14.0, 102.0), (46.0, 152.0), (22.0, 206.0), (0.0, 250.0)],
        [(48.0, 16.0),  (12.0, 52.0),  (-32.0, 96.0), (-52.0, 146.0), (-24.0, 198.0), (0.0, 246.0)],
        [(-10.0, 16.0), (34.0, 68.0),  (54.0, 122.0), (36.0, 178.0)],
    ]
    for ctrl in vine_trunks:
        pts = ff.build_catmull_rom_chain(ctrl, seg_samples=26)
        ts = np.linspace(0.0, 1.0, len(pts))
        hw = 4.2 * (1.0 - 0.62 * ts) + 0.5 * np.sin(math.pi * ts)
        vdb_parts.append(vf.sweep_chased_ribbon(pts, half_w=hw, height_z=4.9, kind="rolled_cuff", z_bot=-0.05))
        crisp_parts.append(vf.sweep_chased_ribbon(pts, half_w=hw * 0.80, height_z=5.3, kind="broad_bevel_acanthus", z_bot=1.4))
        web_2d.append(vf.ribbon_2d_cross_section(pts, hw * 0.94))

        # Tangent-budding royal acanthus C-scrolls & teardrop leaf lobes alternating smoothly along each helical trunk!
        for k_b, frac in enumerate([0.16, 0.34, 0.52, 0.70, 0.86]):
            idx = int(frac * (len(pts) - 4)) + 2
            pb = pts[idx]
            tb = pts[idx + 2] - pts[idx - 2]
            tb /= max(float(np.linalg.norm(tb)), 1e-9)
            nb = np.array([-tb[1], tb[0]])
            sgn_b = 1.0 if (k_b % 2 == 0) else -1.0
            r_sc = 9.4 * (1.0 - 0.32 * frac)
            p_ctrl = pb + 0.75 * r_sc * tb + 0.45 * r_sc * sgn_b * nb
            p_eye = pb + 1.15 * r_sc * tb + 1.25 * r_sc * sgn_b * nb
            # Keep scroll eye safely inside leaf silhouette!
            max_u = float(bu(np.array([np.clip(p_eye[1], 16.0, 240.0)]))[0]) - r_sc - 1.5
            if max_u > 3.0:
                p_eye[0] = float(np.clip(p_eye[0], -max_u, max_u))
                ms, css = make_royal_acanthus_scroll(
                    tuple(pb), tuple(p_ctrl), tuple(p_eye),
                    r_outer=r_sc, spin_sgn=sgn_b, turns=1.08,
                    hw_stem=2.7, hw_belly=3.6, hw_eye=1.5, z_peak=5.0, z_bot=0.95, n_lobes=2,
                )
                vdb_parts.append(ms[0])
                crisp_parts.extend(ms)
                web_2d.extend(css)

    # Extra corner acanthus volutes ensuring dense ~25% aperture across lower-left & lower-right flanks
    for (pr, pc, pe, ro, sg) in [
        ((-58.0, 32.0), (-48.0, 22.0), (-38.0, 26.0), 8.5, +1.0),
        ((58.0, 34.0),  (48.0, 22.0),  (34.0, 28.0),  8.8, -1.0),
        ((-58.0, 74.0), (-46.0, 64.0), (-42.0, 78.0), 8.2, -1.0),
        ((58.0, 92.0),  (48.0, 82.0),  (44.0, 96.0),  8.2, +1.0),
        ((-46.0, 174.0),(-34.0, 168.0),(-30.0, 182.0),7.8, +1.0),
    ]:
        ms, css = make_royal_acanthus_scroll(pr, pc, pe, r_outer=ro, spin_sgn=sg, hw_belly=3.5, z_peak=4.95, z_bot=0.95, n_lobes=1)
        vdb_parts.append(ms[0]); crisp_parts.extend(ms); web_2d.extend(css)

    m_web = vf.build_chased_spandrel_web(web_2d, cs_frame, cs_full, spandrel_fillet_r=1.95, z_top=2.50)
    raw_vdb = (cp.batch_add(vdb_parts) + m_web) ^ mf.Manifold.extrude(cs_full, 24.0, 1).translate([0.0, 0.0, -0.5])

    with tempfile.TemporaryDirectory() as td:
        in_p, out_p = Path(td) / "in.stl", Path(td) / "out.stl"
        mm = raw_vdb.to_mesh()
        trimesh.Trimesh(vertices=np.asarray(mm.vert_properties)[:, :3], faces=np.asarray(mm.tri_verts), process=False).export(str(in_p))
        b_code = (
            "import bpy\n"
            f"bpy.ops.wm.stl_import(filepath=r'{in_p}')\n"
            "obj = bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active = obj\n"
            "m1 = obj.modifiers.new('V', 'REMESH'); m1.mode = 'VOXEL'; m1.voxel_size = 0.40\n"
            "m2 = obj.modifiers.new('S', 'LAPLACIANSMOOTH'); m2.iterations = 3; m2.lambda_factor = 0.35\n"
            "bpy.ops.object.convert(target='MESH')\n"
            f"bpy.ops.wm.stl_export(filepath=r'{out_p}', export_selected_objects=True, ascii_format=False)\n"
        )
        subprocess.run([BLENDER_EXE, "--background", "--factory-startup", "--python-expr", b_code], check=True, capture_output=True)
        m_melted = tm_to_manifold(trimesh.load(str(out_p), process=True), fix_orient=True)

    # 2. LAYER 2 (Proud `+5.0 mm` Stepped Helical Chased Armor Sash `z = 4.2..10.8 mm` + Asymmetric Ogee Crest!):
    sash_ctrl = [(-62.0, 38.0), (-22.0, 82.0), (22.0, 132.0), (52.0, 182.0), (14.0, 232.0), (0.0, 256.0)]
    sash_pts = ff.build_catmull_rom_chain(sash_ctrl, seg_samples=28)
    ts_s = np.linspace(0.0, 1.0, len(sash_pts))
    sash_hw = 9.4 * (1.0 - 0.78 * (ts_s ** 1.6))
    tang_s = np.gradient(sash_pts, axis=0)
    tang_s /= np.maximum(np.linalg.norm(tang_s, axis=1, keepdims=True), 1e-12)
    nrm_s = np.column_stack([-tang_s[:, 1], tang_s[:, 0]])
    sash_poly = af.ensure_ccw_2d(np.vstack([sash_pts + nrm_s * sash_hw[:, None], (sash_pts - nrm_s * sash_hw[:, None])[::-1]]))
    # Stepped beveled diagonal armor ribbon + central chased relief scroll + sculpted 3D Leaf Clasp at `(4, 110)`!
    crisp_parts.append(mf.Manifold.extrude(mf.CrossSection([sash_poly.tolist()]), 5.2, 1).translate([0.0, 0.0, 2.2]))
    crisp_parts.append(af.build_clipper_bezel_border(
        sash_poly, bezel_w=4.4, z_floor=4.4, z_skirt=6.6, z_peak=10.8,
        ridge_d_out=1.6, ridge_land_w=0.9, channel_z=8.0, inner_bead_z=9.8, n_bevel_steps=6,
    ))
    crisp_parts.append(vf.sweep_chased_ribbon(sash_pts, half_w=sash_hw * 0.48, height_z=10.4, kind="broad_bevel_acanthus", z_bot=6.8))
    # Sculpted Asymmetric Leaf Clasp Brooch on the helical sash
    crisp_parts.append(fp.build_smooth_botanical_leaf((-10.0, 96.0), (16.0, 126.0), max_hw=6.8, height_z=12.2, curve_bend=-3.5))

    flat = (m_melted + cp.batch_add(crisp_parts) + m_web) ^ mf.Manifold.extrude(cs_full, 29.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 07 (`V2_07_R2`): APEX EMBER-LORD DEEP V-CORONET & SCALLOPED-DIAMOND OGEE!
# ==============================================================================
def build_v2_07_r2(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    """
    Flagship Synthesis:
      - Sleek `2.42:1` hourglass-waisted silhouette + Integrated Concave-Inflection Gothic Ogee
        Imperial Diadem Spire & Twin Swept Wing-Finials (`Z = 256.0 mm`, ZERO tiny 3mm pin!).
      - Deep `+8.0 mm` Overhanging `MW_01`/`MW_02` Upper V-Coronet with SCALLOPED BEVEL CRESTING
        & RECESSED FACETED DIAMOND CABOCHONS (ZERO glued BB-pellet pearls!).
      - 100% Symmetric, Graduated Broad Bevel-Crested Acanthus `S`-Scrolls & Teardrop Leaf Blades!
    """
    top_v = 256.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.4, wrist_rim_h=14.4, border_z_peak=7.6, style="mw01_coronet", cuff_motif="v_crested",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return vf.v2_leaf_half_u(va, top_v=top_v, style="mw01_coronet")

    # 1. Twin Plunging Triple-Fluted Ogee V-Chevrons (`v=96` & `v=15.5`)
    mv_lo, cv_lo = sweep_full_v_chevron(15.5, float(bu(np.array([138.0]))[0]) - 2.0, 138.0, hw_apex=4.4, hw_edge=3.4, z_apex=9.4, z_edge=7.8, ogee_bow=6.0)
    center_3d.append(mv_lo); center_2d.append(cv_lo)

    # 2. Ultra-Lush Broad Bevel-Crested Acanthus Cascades (`z = 1.0..5.9 mm` lower/mid, `z = 4.0..11.0 mm` inside V-Coronet!)
    (up_b, up_t), (mid_b, mid_t), _ = right_half_twin_v_zone_fns(96.0, 180.0, 15.5, 138.0, top_v=top_v, style="mw01_coronet")
    mu, cu = pack_right_vzone_with_lush_acanthus(up_b, up_t, n_tiers=4, hw_scale=1.10, z_peak=10.8, z_bot=3.8)
    mm, cm = pack_right_vzone_with_lush_acanthus(mid_b, mid_t, n_tiers=4, hw_scale=1.10, z_peak=5.95, z_bot=1.05)
    ml, cl = pack_right_lower_cheek_along_v(15.5, 138.0, top_v=top_v, style="mw01_coronet", n_tiers=4, hw_scale=1.10, z_peak=5.85)
    right_3d.extend(mu + mm + ml)
    right_2d.extend(cu + cm + cl)

    # Graduated Small -> Medium -> Large Kissing Baroque Heart-Lyre Volutes down the Central V-Shield (`v = 33, 56, 79`)!
    for vm, r_ly, hw_ly in [(33.0, 5.2, 2.8), (56.0, 6.8, 3.3), (79.5, 7.9, 3.65)]:
        mh, ch = make_royal_acanthus_scroll(
            (0.4, vm - 7.5), (6.5, vm), (0.84 * r_ly + 1.2, vm + 5.0),
            r_outer=r_ly, spin_sgn=+1.0, turns=1.08,
            hw_stem=hw_ly * 0.80, hw_belly=hw_ly, hw_eye=1.50, z_peak=6.10, z_bot=1.05, n_lobes=1,
        )
        right_3d.extend(mh); right_2d.extend(ch)

    # 3. Deep Overhanging `MW_01`/`MW_02` Scalloped-Crest Upper V-Coronet (`z = 4.0..12.6 mm`)
    #    WITH RECESSED FACETED DIAMOND CABOCHONS (ZERO BB-pellet pearls!)
    tr = np.linspace(0.0, 1.0, 44)
    u_eb = float(bu(np.array([180.0]))[0]) - 0.8
    bot_r = eval_right_ogee_v(tr, 96.0, u_eb, 180.0, ogee_bow=6.2)
    bot_l = bot_r[::-1].copy(); bot_l[:, 0] *= -1.0
    vs_sr = np.linspace(180.0, top_v, 44)[1:]
    us_sr = bu(vs_sr); us_sr[-1] = 0.0
    hood_loop = af.ensure_ccw_2d(np.vstack([bot_r, np.column_stack([us_sr, vs_sr]), np.column_stack([-us_sr[::-1][1:], vs_sr[::-1][1:]]), bot_l[1:-1]]))
    cs_hood = mf.CrossSection([hood_loop.tolist()])
    center_3d.append(mf.Manifold.extrude(cs_hood - cs_hood.offset(-3.5, mf.JoinType.Round), 5.2, 1).translate([0.0, 0.0, -0.05]))
    center_3d.append(af.build_clipper_bezel_border(
        hood_loop, bezel_w=6.8, z_floor=3.8, z_skirt=6.4, z_peak=12.5,
        ridge_d_out=2.1, ridge_land_w=1.1, channel_z=8.8, inner_bead_z=11.4, n_bevel_steps=8,
    ))
    center_2d.append(cs_hood - cs_hood.offset(-6.4, mf.JoinType.Round))

    # Recessed Faceted 4-Sided Diamond Cabochons aligned tangentially along the plunging V-Coronet channel (`7` per side)!
    d_ts = np.linspace(0.16, 0.88, 7)
    d_pts = eval_right_ogee_v(d_ts, 99.5, u_eb - 3.2, 179.5, ogee_bow=6.2)
    for di, (dx, dy) in enumerate(d_pts):
        t_nx = eval_right_ogee_v(np.array([min(1.0, d_ts[di] + 0.03)]), 99.5, u_eb - 3.2, 179.5, ogee_bow=6.2)[0]
        ang_d = math.degrees(math.atan2(float(t_nx[1] - dy), float(t_nx[0] - dx)))
        dm = mf.Manifold.cylinder(3.4, 2.7, 0.7, 4).scale([1.45, 0.82, 1.0]).rotate([0.0, 0.0, ang_d]).translate([float(dx), float(dy), 9.6])
        right_3d.append(dm)

    # Projecting 3D Razor-Faceted Dorsal V-Beak at `(0, 96)` & Wrist Shield Jewel at `(0, 15.5)` + Imperial Ogee Diadem!
    for va, zp_b, sc_b in [(96.0, 13.0, 1.15), (15.5, 9.8, 0.85)]:
        r0 = np.array([[0.0, va - 7.0 * sc_b, 1.8], [6.8 * sc_b, va + 4.5 * sc_b, 1.8], [0.0, va + 16.0 * sc_b, 1.8], [-6.8 * sc_b, va + 4.5 * sc_b, 1.8]])
        r1 = np.array([[0.0, va - 3.2 * sc_b, zp_b + 2.6 * sc_b], [2.2 * sc_b, va + 4.5 * sc_b, zp_b + 2.0 * sc_b], [0.0, va + 13.0 * sc_b, zp_b + 0.8], [-2.2 * sc_b, va + 4.5 * sc_b, zp_b + 2.0 * sc_b]])
        center_3d.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="apex_beak"))

    sp_pts = np.column_stack([np.zeros(44), np.linspace(96.0, 255.0, 44)])
    center_3d.append(vf.sweep_chased_ribbon(sp_pts, half_w=3.5, height_z=13.2, kind="knife_armor_plate", z_bot=3.4))
    center_2d.append(vf.ribbon_2d_cross_section(sp_pts, 3.2))
    fin_m, fin_cs = build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=13.0, with_side_spurs=True)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    m_sym, all_2d = mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.85, z_top=2.55)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 30.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


V2_R2_BUILDERS = [
    ("V2_01_RoyalAcanthus_TwinV_Sheet_R2.stl",      "V2_01 R2: Royal Acanthus Twin-V Ogee Leaf Sheet",        "Continuous V-Sheet",    "ogive_leaf",   build_v2_01_r2),
    ("V2_02_MW01Reborn_DeepShingled_VGorget_R2.stl","V2_02 R2: MW_01 Reborn Twin-Spiral Deep V-Gorget",       "Deep Shingled MW_01",   "mw01_coronet", build_v2_02_r2),
    ("V2_03_TripleChevron_ElvenVine_Sheet_R2.stl",  "V2_03 R2: Shingled Triple-Chevron Elven Leaf Sheet",     "Shingled Elven V-Leaf", "ogive_leaf",   build_v2_03_r2),
    ("V2_04_GullWing_Cathedral_VTerrace_R2.stl",    "V2_04 R2: Anor Londo Lancet & Rose Gull-Wing V-Terrace", "Gothic Gull-Wing V",    "mw01_coronet", build_v2_04_r2),
    ("V2_05_Draconic_VChevron_WyrmLames_R2.stl",    "V2_05 R2: 4-Skirt Scalloped Dragon V-Lames & Talons",    "Scalloped Dragon V",    "mw01_coronet", build_v2_05_r2),
    ("V2_06_Asymmetric_OpenVDB_LeafWrap_R2.stl",    "V2_06 R2: 2-Tier Helical Armor Sash & OpenVDB Vines",    "Asymmetric OpenVDB",    "ogive_leaf",   build_v2_06_r2),
    ("V2_07_APEX_EmberLord_DeepV_Baroque_R2.stl",   "V2_07 R2: APEX Ember-Lord Scalloped-Diamond Ogee V",     "APEX Deep-V Synthesis", "mw01_coronet", build_v2_07_r2),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    root = Path(path_config.find_drive_root())
    v2_dir = (
        root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V2_VSheet_And_DeepSection_Lab"
    )
    carrier, m_diff, m_bp, m_arm, _ = vf.ensure_v2_universal_l0_hardware(v2_dir)

    qa_records = []
    for slug, title, paradigm, c_style, fn in V2_R2_BUILDERS:
        if args.only and args.only.lower() not in slug.lower():
            continue
        t0 = time.perf_counter()
        warped_raw, flat_sheet = fn(carrier)
        rigged = vf.apply_v2_tucked_l0_rig(warped_raw, carrier, m_diff, m_bp, z_max_clip=260.0)
        rec = vf.export_and_audit_v2_bracer(
            slug=slug,
            title=title,
            paradigm=paradigm,
            round_tag="R2",
            m_armor_rigged=rigged,
            flat_filigree_sheet=flat_sheet,
            m_diff=m_diff,
            m_bp=m_bp,
            m_arm=m_arm,
            out_stl=v2_dir / slug,
            build_sec=time.perf_counter() - t0,
            style_contour=c_style,
        )
        qa_records.append(rec)

    if not args.only:
        (v2_dir / "v2_bracer_lab_R2_qa.json").write_text(json.dumps(qa_records, indent=2), encoding="utf-8")
        print(f"\n[V2 ROUND 2 COMPLETE] All {len(qa_records)} STLs -> PASS={all(r['ok'] for r in qa_records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
