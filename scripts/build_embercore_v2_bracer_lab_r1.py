#!/usr/bin/env python3
"""
EmberCore V2 Flowing V-Sheet & Deep V-Section Bracer Lab — ROUND 1 (`V2_01_R1` .. `V2_07_R1`)
=============================================================================================
Leaves `V1_Programmatic_Bracer_Lab/` 100% untouched and builds all 7 new sleek `2.4:1`
edge-to-edge V-sheet & deep `MW_01`/`MW_02` shingled V-section bracers into:
  `MW_01_EmberCore_Mage_Filigree_Bracer/05_Final_STL_Under500k/V2_VSheet_And_DeepSection_Lab/`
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
from embercore_v3_engine import BLENDER_EXE, tm_to_manifold
import embercore_v2_vsheet_forge as vf
import path_config


# ==============================================================================
# HELPER: CURVED OGEE V-CHEVRON CURVE EVALUATOR & CURVILINEAR V-ZONE BAYS
# ==============================================================================
def eval_ogee_v_side(
    t: np.ndarray,
    sgn: float,
    v_apex: float,
    u_edge: float,
    v_edge: float,
    ogee_bow: float = 7.5,
) -> np.ndarray:
    """
    Smooth plunging ogee half-chevron from center V-apex `(0, v_apex)` (`t=0`) up/out to
    perimeter `(sgn * u_edge, v_edge)` (`t=1`) with graceful S/arch curvature (`ogee_bow`)!
    """
    t = np.asarray(t, dtype=np.float64)
    u = sgn * (u_edge * (t ** 0.90) + ogee_bow * np.sin(math.pi * t) * (1.0 - 0.35 * t))
    v = v_apex + (v_edge - v_apex) * (t ** 1.08)
    return np.column_stack([u, v])


def sweep_plunging_v_chevron(
    v_apex: float,
    u_edge: float,
    v_edge: float,
    hw_apex: float = 3.9,
    hw_edge: float = 3.2,
    z_apex: float = 8.8,
    z_edge: float = 7.4,
    z_bot: float = -0.05,
    ogee_bow: float = 7.5,
    kind: str = "triple_flute_vrib",
) -> tuple[mf.Manifold, mf.CrossSection]:
    """Sweeps a full symmetric plunging V-chevron rib from left border -> rounded V-apex -> right border!"""
    tl = np.linspace(1.0, 0.04, 44)
    tr = np.linspace(0.04, 1.0, 44)
    pl = eval_ogee_v_side(tl, -1.0, v_apex, u_edge, v_edge, ogee_bow)
    pr = eval_ogee_v_side(tr, +1.0, v_apex, u_edge, v_edge, ogee_bow)
    # Smooth rounded V-apex turn at `(0, v_apex)` (`C2` rounded hairpin just like uploaded clay ref!)
    apex_arc = np.array([[0.0, v_apex]])
    pts = ff.build_catmull_rom_chain(
        [tuple(x) for x in np.vstack([pl[::3], apex_arc, pr[2::3]])],
        seg_samples=10,
    )
    d_center = np.abs(pts[:, 0]) / max(1.0, u_edge)
    hw = hw_apex * (1.0 - d_center) + hw_edge * d_center
    hz = z_apex * (1.0 - 0.65 * d_center) + z_edge * (0.65 * d_center)
    m_rib = vf.sweep_chased_ribbon(pts, half_w=hw, height_z=hz, kind=kind, z_bot=z_bot, round_caps=True)
    cs_rib = vf.ribbon_2d_cross_section(pts, hw * 0.92)
    return m_rib, cs_rib


def make_twin_v_5zone_bays(
    v_up_apex: float = 98.0,
    v_up_edge: float = 178.0,
    v_low_apex: float = 10.5,
    v_low_edge: float = 136.0,
    top_v: float = 248.0,
    style: str = "ogive_leaf",
) -> dict[str, af.CoonsBay2D]:
    """
    Constructs the 5 exact curvilinear V-zones of the Twin-V Leaf Sheet (`media_1797566961541_4dbce609.jpg`):
      - `upper_right`, `upper_left`: Bounded by upper dorsal spine (`u=0, v=98..236`), plunging Upper V,
        and arching upper ogive leaf border!
      - `center_right`, `center_left`: Central V-Shield / Heart pocket (`v=12..172`, NO center bar!
        Inner edge `u=0` has kissing scroll tangents across the midline!).
      - `lower_right`, `lower_left`: Waisted lower cheek bays bounded by plunging Lower V, rolled wrist
        cuff (`v=7.5`), and sleek outer leaf border!
    """
    def border_u(v_arr: np.ndarray) -> np.ndarray:
        return np.maximum(3.5, vf.v2_leaf_half_u(v_arr, top_v=top_v, style=style) - 4.4)

    u_up_e = float(border_u(np.array([v_up_edge]))[0])
    u_lo_e = float(border_u(np.array([v_low_edge]))[0])
    v_crown_top = top_v - 11.5

    bays: dict[str, af.CoonsBay2D] = {}
    for side_name, sgn in [("right", +1.0), ("left", -1.0)]:
        # 1. Upper Ogive Crown Bay (`u=0` spine -> outer ogive border, `bottom` = Upper V -> `top` = ogive tip)
        def up_bot(u_t: np.ndarray, s=sgn) -> np.ndarray:
            return eval_ogee_v_side(0.06 + 0.88 * u_t, s, v_up_apex + 3.0, u_up_e - 1.5, v_up_edge - 2.0, ogee_bow=6.5)

        def up_top(u_t: np.ndarray, s=sgn) -> np.ndarray:
            vs = v_crown_top - (v_crown_top - (v_up_edge + 2.0)) * (u_t ** 1.15)
            us = s * (0.12 + 0.86 * u_t) * border_u(vs)
            return np.column_stack([us, vs])

        def up_in(v_t: np.ndarray, s=sgn) -> np.ndarray:
            vs = (v_up_apex + 5.0) + (v_crown_top - (v_up_apex + 5.0)) * v_t
            return np.column_stack([np.full_like(vs, s * 2.8), vs])

        def up_out(v_t: np.ndarray, s=sgn) -> np.ndarray:
            p0 = up_bot(np.array([1.0]))[0]
            p1 = up_top(np.array([1.0]))[0]
            vs = p0[1] + (p1[1] - p0[1]) * v_t
            return np.column_stack([s * (border_u(vs) - 1.2), vs])

        bays[f"upper_{side_name}"] = af.CoonsBay2D(bottom_fn=up_bot, top_fn=up_top, left_fn=up_in, right_fn=up_out)

        # 2. Central Heart / V-Shield Half-Bay (kisses tangentially across `u = 0` — NO VERTICAL SPINE!)
        def mid_bot(u_t: np.ndarray, s=sgn) -> np.ndarray:
            return eval_ogee_v_side(0.05 + 0.86 * u_t, s, v_low_apex + 4.5, u_lo_e - 2.5, v_low_edge - 3.0, ogee_bow=6.0)

        def mid_top(u_t: np.ndarray, s=sgn) -> np.ndarray:
            return eval_ogee_v_side(0.04 + 0.84 * u_t, s, v_up_apex - 2.5, u_up_e - 3.5, v_up_edge - 8.0, ogee_bow=6.5)

        def mid_in(v_t: np.ndarray, s=sgn) -> np.ndarray:
            p0 = mid_bot(np.array([0.0]))[0]
            p1 = mid_top(np.array([0.0]))[0]
            return p0[None, :] * (1.0 - v_t[:, None]) + p1[None, :] * v_t[:, None]

        def mid_out(v_t: np.ndarray, s=sgn) -> np.ndarray:
            p0 = mid_bot(np.array([1.0]))[0]
            p1 = mid_top(np.array([1.0]))[0]
            vs = p0[1] + (p1[1] - p0[1]) * v_t
            return np.column_stack([s * np.minimum(border_u(vs) - 1.5, abs(p0[0]) * (1.0 - v_t) + abs(p1[0]) * v_t), vs])

        bays[f"center_{side_name}"] = af.CoonsBay2D(bottom_fn=mid_bot, top_fn=mid_top, left_fn=mid_in, right_fn=mid_out)

        # 3. Lower Flank Cheek Bay (between plunging Lower V, curved wrist cuff `v=7.8`, and waisted outer border!)
        def lo_bot(u_t: np.ndarray, s=sgn) -> np.ndarray:
            u0 = 6.5
            u1 = float(border_u(np.array([8.0]))[0]) - 1.5
            us = s * (u0 + (u1 - u0) * u_t)
            return np.column_stack([us, np.full_like(us, 8.2)])

        def lo_top(u_t: np.ndarray, s=sgn) -> np.ndarray:
            p_v = eval_ogee_v_side(np.array([0.82]), s, v_low_apex, u_lo_e, v_low_edge, ogee_bow=6.0)[0]
            p_b = np.array([s * (float(border_u(np.array([v_low_edge - 6.0]))[0]) - 1.4), v_low_edge - 6.0])
            return p_v[None, :] * (1.0 - u_t[:, None]) + p_b[None, :] * u_t[:, None]

        def lo_in(v_t: np.ndarray, s=sgn) -> np.ndarray:
            p0 = lo_bot(np.array([0.0]))[0]
            p1 = lo_top(np.array([0.0]))[0]
            raw = eval_ogee_v_side(0.08 + 0.74 * v_t, s, v_low_apex, u_lo_e, v_low_edge, ogee_bow=6.0)
            # Blend endpoints so Coons patch corners match exactly!
            e_err = (1.0 - v_t[:, None]) * (p0 - raw[0]) + v_t[:, None] * (p1 - raw[-1])
            return raw + e_err

        def lo_out(v_t: np.ndarray, s=sgn) -> np.ndarray:
            p0 = lo_bot(np.array([1.0]))[0]
            p1 = lo_top(np.array([1.0]))[0]
            vs = p0[1] + (p1[1] - p0[1]) * v_t
            us = s * (border_u(vs) - 1.4)
            raw = np.column_stack([us, vs])
            e_err = (1.0 - v_t[:, None]) * (p0 - raw[0]) + v_t[:, None] * (p1 - raw[-1])
            return raw + e_err

        bays[f"lower_{side_name}"] = af.CoonsBay2D(bottom_fn=lo_bot, top_fn=lo_top, left_fn=lo_in, right_fn=lo_out)

    return bays


def build_shingled_v_hood_plate(
    v_apex_bot: float,
    v_edge_bot: float,
    v_apex_top: float,
    v_edge_top: float,
    top_v: float = 250.0,
    style: str = "mw01_coronet",
    z_floor: float = 3.4,
    z_peak: float = 10.6,
    pierce_scrolls: bool = True,
    add_3d_beak: bool = True,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """
    Builds a true `MW_01` / `MW_02` deeply shingled overhanging V-section armor plate (`z = z_floor .. z_peak`)
    that overhangs the recessed `z = 0..5.2 mm` filigree layer below it by `+4 to +7 mm`, casting deep
    ambient-occlusion armor shadow lines AND sporting a projecting 3D dorsal V-beak!
    """
    t_r = np.linspace(0.0, 1.0, 40)
    t_l = np.linspace(1.0, 0.0, 40)

    def bu(va: np.ndarray) -> np.ndarray:
        return vf.v2_leaf_half_u(va, top_v=top_v, style=style)

    u_eb = float(bu(np.array([min(top_v - 4.0, v_edge_bot)]))[0]) - 0.8
    bot_r = eval_ogee_v_side(t_r, +1.0, v_apex_bot, u_eb, v_edge_bot, ogee_bow=6.5)
    bot_l = eval_ogee_v_side(t_l, -1.0, v_apex_bot, u_eb, v_edge_bot, ogee_bow=6.5)

    if v_apex_top >= top_v - 2.0:
        # Full upper coronet hood reaching all the way to the elbow crown!
        vs_side_r = np.linspace(v_edge_bot, top_v, 44)[1:]
        us_side_r = bu(vs_side_r)
        us_side_r[-1] = 0.0
        side_r = np.column_stack([us_side_r, vs_side_r])
        side_l = np.column_stack([-us_side_r[::-1][1:], vs_side_r[::-1][1:]])
        loop = af.ensure_ccw_2d(np.vstack([bot_r, side_r, side_l, bot_l[1:-1]]))
    else:
        u_et = float(bu(np.array([min(top_v - 4.0, v_edge_top)]))[0]) - 0.8
        top_r = eval_ogee_v_side(t_r, +1.0, v_apex_top, u_et, v_edge_top, ogee_bow=6.5)
        top_l = eval_ogee_v_side(t_l, -1.0, v_apex_top, u_et, v_edge_top, ogee_bow=6.5)
        vs_sr = np.linspace(v_edge_bot, v_edge_top, 18)[1:-1]
        sr = np.column_stack([bu(vs_sr) - 0.8, vs_sr])
        sl = np.column_stack([-(bu(vs_sr[::-1]) - 0.8), vs_sr[::-1]])
        loop = af.ensure_ccw_2d(np.vstack([bot_r, sr, top_r[::-1], top_l[::-1][1:], sl, bot_l[1:-1]]))

    cs_plate = mf.CrossSection([loop.tolist()])
    parts: list[mf.Manifold] = []
    web_cs: list[mf.CrossSection] = []

    if pierce_scrolls:
        # Solid forged V-hood perimeter bezel (`6.2 mm` wide, `z_floor -> z_peak`) framing dense raised V-filigree!
        cs_inner = cs_plate.offset(-5.6, mf.JoinType.Round)
        cs_rim = cs_plate - cs_inner
        # Connect hood overhang cleanly down to z=0 along outer border & V-lip skirt so upright FDM needs 0 supports!
        cs_lip_support = cs_plate - cs_plate.offset(-3.2, mf.JoinType.Round)
        parts.append(mf.Manifold.extrude(cs_lip_support, z_floor + 1.2, 1).translate([0.0, 0.0, -0.05]))
        parts.append(
            af.build_clipper_bezel_border(
                loop, bezel_w=5.8, z_floor=z_floor - 0.4, z_skirt=z_floor + 2.2, z_peak=z_peak,
                ridge_d_out=1.8, ridge_land_w=0.95, channel_z=z_floor + 2.8, inner_bead_z=z_peak - 1.1,
                n_bevel_steps=7, miter_limit=2.2, name="v_hood_bezel",
            )
        )
        web_cs.append(cs_rim)
    else:
        # Solid armored dragon V-lame with stepped forged 45-deg bevels & self-supporting underside chamfer!
        cs_anchor = cs_plate.offset(-3.5, mf.JoinType.Round)
        cs_skirt = cs_plate - cs_anchor
        parts.append(mf.Manifold.extrude(cs_skirt, z_floor + 1.0, 1).translate([0.0, 0.0, -0.05]))
        # 45-deg self-supporting inner shingle step (`z = 1.8 -> z_floor + 1.6`)
        for k_s in range(5):
            off = 3.5 + k_s * 1.1
            c_step = cs_plate - cs_plate.offset(-off, mf.JoinType.Round)
            parts.append(mf.Manifold.extrude(c_step, 1.4, 1).translate([0.0, 0.0, 1.2 + k_s * 0.65]))
        parts.append(
            af.build_clipper_bezel_border(
                loop, bezel_w=min(14.0, 0.45 * (v_apex_top - v_apex_bot)),
                z_floor=z_floor, z_skirt=z_floor + 2.0, z_peak=z_peak,
                ridge_d_out=2.1, ridge_land_w=1.1, channel_z=z_peak - 1.6, inner_bead_z=z_peak - 0.6,
                n_bevel_steps=7, miter_limit=2.2, name="v_solid_lame",
            )
        )
        parts.append(mf.Manifold.extrude(cs_plate, 2.6, 1).translate([0.0, 0.0, z_floor]))

    # Swept triple-fluted lower V-chevron lip molding accentuating the overhanging V-edge!
    v_lip_pts = np.vstack([bot_l[:-1], bot_r])
    parts.append(
        vf.sweep_chased_ribbon(
            v_lip_pts, half_w=3.2, height_z=z_peak + 0.9,
            kind="triple_flute_vrib", z_bot=max(-0.05, z_floor - 1.6), round_caps=True,
        )
    )

    if add_3d_beak:
        # Projecting 3D Faceted Gothic V-Fang Beak plunging downward at `(0, v_apex_bot)` (`0` supports `<= 40 deg`!)
        r_base = np.array([
            [0.0, v_apex_bot - 6.5, z_floor - 0.5],
            [6.4, v_apex_bot + 5.0, z_floor - 0.5],
            [0.0, v_apex_bot + 16.0, z_floor - 0.5],
            [-6.4, v_apex_bot + 5.0, z_floor - 0.5],
        ])
        r_peak = np.array([
            [0.0, v_apex_bot - 3.2, z_peak + 2.8],
            [2.2, v_apex_bot + 4.5, z_peak + 2.2],
            [0.0, v_apex_bot + 13.5, z_peak + 1.2],
            [-2.2, v_apex_bot + 4.5, z_peak + 2.2],
        ])
        parts.append(cp.build_lofted_solid([r_base, r_peak], cap_ends=True, name="v_beak_3d"))

    return parts, web_cs


# ==============================================================================
# STYLE 01: `V2_01_RoyalAcanthus_TwinV_Sheet` (Direct Evolution of Uploaded Ref!)
# ==============================================================================
def build_v2_01_royal_acanthus_twinv_sheet(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 248.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.3, wrist_rim_h=6.8, border_z_peak=7.0, style="ogive_leaf",
    )
    parts_3d: list[mf.Manifold] = [m_frame]
    web_2d: list[mf.CrossSection] = []

    # 1. Twin Plunging Triple-Fluted Ogee V-Chevrons (`v=98` & `v=10.5`) + Upper-Only Dorsal Spine (`v=98..246`)!
    m_v_up, cs_v_up = sweep_plunging_v_chevron(98.0, 67.2, 178.0, hw_apex=3.9, hw_edge=3.2, z_apex=8.6, z_edge=7.4, ogee_bow=7.2)
    m_v_lo, cs_v_lo = sweep_plunging_v_chevron(10.5, 68.2, 136.0, hw_apex=3.8, hw_edge=3.1, z_apex=8.4, z_edge=7.3, ogee_bow=6.6)
    spine_pts = np.column_stack([np.zeros(42), np.linspace(98.0, 245.0, 42)])
    m_spine = vf.sweep_chased_ribbon(spine_pts, half_w=2.95, height_z=8.4, kind="triple_flute_vrib", z_bot=-0.05)
    cs_spine = vf.ribbon_2d_cross_section(spine_pts, 2.75)
    parts_3d.extend([m_v_up, m_v_lo, m_spine])
    web_2d.extend([cs_v_up, cs_v_lo, cs_spine])

    # 2. Pack all 5 Curvilinear V-Zones with Dense Kissing Double-Fluted Baroque Cascades!
    bays = make_twin_v_5zone_bays(98.0, 178.0, 10.5, 136.0, top_v=top_v, style="ogive_leaf")
    tier_cfg = {"upper": (4, 1.04, 5.45), "center": (4, 1.06, 5.50), "lower": (4, 1.02, 5.35)}
    for zone, (nt, hws, zp) in tier_cfg.items():
        for side_name, mir in [("right", False), ("left", True)]:
            ms, css = vf.fill_curvilinear_bay_with_baroque_cascade(
                bays[f"{zone}_{side_name}"], n_tiers=nt, mirror_u=mir, hw_scale=hws, z_peak=zp, z_bot=1.15,
            )
            parts_3d.extend(ms)
            web_2d.extend(css)

    # Central midline kissing lyre bridges inside `center` heart bay (`v = 34, 58, 80`, NO vertical bar!)
    for vm, r_ly in [(34.0, 5.6), (58.0, 6.8), (82.0, 6.2)]:
        for sgn in (-1.0, +1.0):
            ml, cl = vf.make_baroque_c_volute(
                (sgn * 0.6, vm - 7.5), (sgn * 6.5, vm), (sgn * 7.2, vm + 5.5),
                r_outer=r_ly, spin_sgn=sgn, turns=1.05, hw_stem=2.1, hw_belly=2.6, hw_eye=1.4,
                z_peak=5.4, z_bot=1.15, add_sheath=False,
            )
            parts_3d.extend(ml)
            web_2d.extend(cl)

    m_web = vf.build_chased_spandrel_web(web_2d, cs_frame, cs_full, spandrel_fillet_r=1.70, z_top=2.45)
    flat = (cp.batch_add(parts_3d) + m_web) ^ mf.Manifold.extrude(cs_full, 26.0, 1).translate([0.0, 0.0, -1.0])
    warped = af.warp_manifold_onto_carrier(flat, carrier, max_edge_mm=2.1)
    return warped, flat


# ==============================================================================
# STYLE 02: `V2_02_MW01Reborn_DeepShingled_VGorget` (`MW_01`/`MW_02` Deep V-Lames!)
# ==============================================================================
def build_v2_02_mw01_reborn_shingled_vgorget(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 250.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.5, wrist_rim_h=7.2, border_z_peak=7.4, style="mw01_coronet",
    )
    parts_3d: list[mf.Manifold] = [m_frame]
    web_2d: list[mf.CrossSection] = []

    # 1. Recessed Lower/Mid Filigree Sheet (`z = 0..5.2 mm`) across Twin-V bays BEFORE overhanging V-plates!
    m_v_lo, cs_v_lo = sweep_plunging_v_chevron(12.0, 68.5, 138.0, hw_apex=3.9, hw_edge=3.2, z_apex=8.2, z_edge=7.2, ogee_bow=6.5)
    parts_3d.append(m_v_lo)
    web_2d.append(cs_v_lo)

    bays = make_twin_v_5zone_bays(102.0, 182.0, 12.0, 138.0, top_v=top_v, style="mw01_coronet")
    for side_name, mir in [("right", False), ("left", True)]:
        # Recessed lower & center V-blades (`z = 1.1..5.2 mm`)
        for z_name in ("center", "lower"):
            ms, css = vf.fill_curvilinear_bay_with_baroque_cascade(
                bays[f"{z_name}_{side_name}"], n_tiers=4, mirror_u=mir, hw_scale=1.04, z_peak=5.20, z_bot=1.10,
            )
            parts_3d.extend(ms)
            web_2d.extend(css)
        # Raised upper hood baroque filigree (`z = 3.6..9.6 mm`) riding INSIDE the proud overhanging V-Coronet!
        ms_u, css_u = vf.fill_curvilinear_bay_with_baroque_cascade(
            bays[f"upper_{side_name}"], n_tiers=4, mirror_u=mir, hw_scale=1.05, z_peak=9.50, z_bot=3.40,
        )
        parts_3d.extend(ms_u)
        web_2d.extend(css_u)

    # 2. LAME 1: Overhanging `MW_01` Upper V-Coronet Hood (`z = 3.8..11.4 mm`, `+6.2 mm` proud over Lame 2!)
    hood_m, hood_cs = build_shingled_v_hood_plate(
        v_apex_bot=102.0, v_edge_bot=182.0, v_apex_top=top_v, v_edge_top=top_v,
        top_v=top_v, style="mw01_coronet", z_floor=3.8, z_peak=11.4, pierce_scrolls=True, add_3d_beak=True,
    )
    spine_up = np.column_stack([np.zeros(40), np.linspace(102.0, 248.0, 40)])
    parts_3d.extend(hood_m)
    parts_3d.append(vf.sweep_chased_ribbon(spine_up, half_w=3.2, height_z=11.8, kind="triple_flute_vrib", z_bot=3.2))
    web_2d.extend(hood_cs)
    web_2d.append(vf.ribbon_2d_cross_section(spine_up, 3.0))

    # 3. LAME 3: Proud Shingled Ram's-Horn V-Wrist Cuff (`v = 0..54` flanks plunging to `v = 11` center, `z -> 9.6 mm`!)
    cuff_m, cuff_cs = build_shingled_v_hood_plate(
        v_apex_bot=5.0, v_edge_bot=10.0, v_apex_top=16.0, v_edge_top=58.0,
        top_v=top_v, style="mw01_coronet", z_floor=2.8, z_peak=9.4, pierce_scrolls=False, add_3d_beak=True,
    )
    parts_3d.extend(cuff_m)
    for sgn in (-1.0, +1.0):
        rh, _ = vf.make_baroque_c_volute(
            (sgn * 6.0, 14.0), (sgn * 28.0, 22.0), (sgn * 44.0, 31.0),
            r_outer=8.4, spin_sgn=-sgn, turns=1.12, hw_stem=2.6, hw_belly=3.2, hw_eye=1.6,
            z_peak=10.2, z_bot=4.5, add_sheath=True,
        )
        parts_3d.extend(rh)

    m_web = vf.build_chased_spandrel_web(web_2d, cs_frame, cs_full, spandrel_fillet_r=1.65, z_top=2.45)
    flat = (cp.batch_add(parts_3d) + m_web) ^ mf.Manifold.extrude(cs_full, 28.0, 1).translate([0.0, 0.0, -1.0])
    warped = af.warp_manifold_onto_carrier(flat, carrier, max_edge_mm=2.1)
    return warped, flat


# ==============================================================================
# STYLE 03: `V2_03_TripleChevron_ElvenVine_Sheet` (3 Nested V-Waves, ZERO Spine!)
# ==============================================================================
def build_v2_03_triple_chevron_elven_vine_sheet(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 249.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.2, wrist_rim_h=6.8, border_z_peak=6.9, style="ogive_leaf",
    )
    parts_3d: list[mf.Manifold] = [m_frame]
    web_2d: list[mf.CrossSection] = []

    # 3 Nested Cascading Ogee V-Chevron Ribs — ZERO VERTICAL SPINE ANYWHERE!
    chev_specs = [
        (140.0, 60.5, 204.0, 8.6),
        (74.0,  67.5, 158.0, 8.5),
        (10.5,  68.2, 110.0, 8.3),
    ]
    for va, ue, ve, zp in chev_specs:
        mc, cc = sweep_plunging_v_chevron(va, ue, ve, hw_apex=3.7, hw_edge=3.0, z_apex=zp, z_edge=zp - 1.1, ogee_bow=8.2)
        parts_3d.append(mc)
        web_2d.append(cc)

    # Build 4 cascading V-band Coons bays across `u=0` (left & right vines kiss across `u=0` with zero center post!)
    band_edges = [
        (143.0, 206.0, 237.0, 237.0),  # Top Ogive Leaf Crown V-Pocket
        (77.0,  160.0, 137.0, 201.0),  # Upper-Mid V-Waterfall Band
        (13.5,  112.0, 71.0,  155.0),  # Lower-Mid V-Waterfall Band
    ]
    for (vb_a, vb_e, vt_a, vt_e) in band_edges:
        for sgn, mir in [(+1.0, False), (-1.0, True)]:
            def b_fn(u_t: np.ndarray, s=sgn, va=vb_a, ve=vb_e) -> np.ndarray:
                ue = float(vf.v2_leaf_half_u(np.array([min(242.0, ve)]), top_v=top_v)[0]) - 5.2
                return eval_ogee_v_side(0.04 + 0.90 * u_t, s, va, max(6.0, ue), ve, ogee_bow=7.5)

            def t_fn(u_t: np.ndarray, s=sgn, va=vt_a, ve=vt_e) -> np.ndarray:
                if va >= 235.0:
                    vs = 237.0 - 33.0 * (u_t ** 1.18)
                    us = s * (0.08 + 0.88 * u_t) * np.maximum(3.5, vf.v2_leaf_half_u(vs, top_v=top_v) - 5.0)
                    return np.column_stack([us, vs])
                ue = float(vf.v2_leaf_half_u(np.array([min(242.0, ve)]), top_v=top_v)[0]) - 5.2
                return eval_ogee_v_side(0.04 + 0.90 * u_t, s, va, max(6.0, ue), ve, ogee_bow=7.5)

            def l_fn(v_t: np.ndarray, bf=b_fn, tf=t_fn) -> np.ndarray:
                p0, p1 = bf(np.array([0.0]))[0], tf(np.array([0.0]))[0]
                return p0[None, :] * (1.0 - v_t[:, None]) + p1[None, :] * v_t[:, None]

            def r_fn(v_t: np.ndarray, bf=b_fn, tf=t_fn) -> np.ndarray:
                p0, p1 = bf(np.array([1.0]))[0], tf(np.array([1.0]))[0]
                return p0[None, :] * (1.0 - v_t[:, None]) + p1[None, :] * v_t[:, None]

            bay = af.CoonsBay2D(bottom_fn=b_fn, top_fn=t_fn, left_fn=l_fn, right_fn=r_fn)
            ms, css = vf.fill_curvilinear_bay_with_baroque_cascade(
                bay, n_tiers=3, mirror_u=mir, hw_scale=1.02, z_peak=5.40, z_bot=1.15,
            )
            parts_3d.extend(ms)
            web_2d.extend(css)

    # Plus the lower cheek triangles below Chevron 3 (`v = 8..108`)
    bays_lo = make_twin_v_5zone_bays(140.0, 204.0, 10.5, 110.0, top_v=top_v, style="ogive_leaf")
    for side_name, mir in [("right", False), ("left", True)]:
        ms, css = vf.fill_curvilinear_bay_with_baroque_cascade(
            bays_lo[f"lower_{side_name}"], n_tiers=3, mirror_u=mir, hw_scale=1.02, z_peak=5.35, z_bot=1.15,
        )
        parts_3d.extend(ms)
        web_2d.extend(css)

    m_web = vf.build_chased_spandrel_web(web_2d, cs_frame, cs_full, spandrel_fillet_r=1.68, z_top=2.45)
    flat = (cp.batch_add(parts_3d) + m_web) ^ mf.Manifold.extrude(cs_full, 26.0, 1).translate([0.0, 0.0, -1.0])
    warped = af.warp_manifold_onto_carrier(flat, carrier, max_edge_mm=2.1)
    return warped, flat


# ==============================================================================
# STYLE 04: `V2_04_GullWing_Cathedral_VTerrace` (`MW_02` Gull-Wing V-Terraces!)
# ==============================================================================
def build_v2_04_gullwing_cathedral_vterrace(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 250.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.4, wrist_rim_h=7.0, border_z_peak=7.3, style="mw01_coronet",
    )
    parts_3d: list[mf.Manifold] = [m_frame]
    web_2d: list[mf.CrossSection] = []

    # Base Twin-V Baroque & Gothic Flame-Scroll Tapestry across all 5 V-zones (`z = 1.1..5.3 mm`)
    bays = make_twin_v_5zone_bays(108.0, 184.0, 14.0, 134.0, top_v=top_v, style="mw01_coronet")
    for zone in ("upper", "center", "lower"):
        zp = 8.4 if zone == "upper" else 5.25
        zb = 2.6 if zone == "upper" else 1.15
        for side_name, mir in [("right", False), ("left", True)]:
            ms, css = vf.fill_curvilinear_bay_with_baroque_cascade(
                bays[f"{zone}_{side_name}"], n_tiers=4, mirror_u=mir, hw_scale=1.03, z_peak=zp, z_bot=zb,
            )
            parts_3d.extend(ms)
            web_2d.extend(css)

    # 2 Deep `MW_02`-Style Gull-Wing M/V-Arch Terrace Moldings (`z -> 11.2 mm` & `z -> 9.8 mm`) with 3D V-Keystones!
    for v_ap, v_ed, zp_g in [(108.0, 184.0, 11.2), (46.0, 128.0, 9.8)]:
        # Gull-wing arch bows UPWARD in mid-wing (`ogee_bow = -9.5` -> sweeping bird-wing M-arch plunging to central V!)
        mg, cg = sweep_plunging_v_chevron(v_ap, 68.0, v_ed, hw_apex=4.6, hw_edge=3.8, z_apex=zp_g, z_edge=zp_g - 1.5, ogee_bow=-9.5)
        parts_3d.append(mg)
        web_2d.append(cg)
        # Projecting 3D Faceted Gull-Wing V-Keystone Spear
        r0 = np.array([[0.0, v_ap - 7.5, 2.0], [7.0, v_ap + 4.0, 2.0], [0.0, v_ap + 15.0, 2.0], [-7.0, v_ap + 4.0, 2.0]])
        r1 = np.array([[0.0, v_ap - 3.5, zp_g + 2.4], [2.4, v_ap + 4.0, zp_g + 1.8], [0.0, v_ap + 12.5, zp_g + 0.8], [-2.4, v_ap + 4.0, zp_g + 1.8]])
        parts_3d.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="gull_keystone"))

    # Upper Gull-Wing Overhanging Coronet Bezel (`z = 3.2..10.6 mm`) + Central Cathedral V-Spire (`v = 108..250`)
    hood_m, hood_cs = build_shingled_v_hood_plate(
        v_apex_bot=108.0, v_edge_bot=184.0, v_apex_top=top_v, v_edge_top=top_v,
        top_v=top_v, style="mw01_coronet", z_floor=3.2, z_peak=10.6, pierce_scrolls=True, add_3d_beak=False,
    )
    sp_pts = np.column_stack([np.zeros(38), np.linspace(108.0, 248.5, 38)])
    parts_3d.extend(hood_m)
    parts_3d.append(vf.sweep_chased_ribbon(sp_pts, half_w=3.1, height_z=11.4, kind="triple_flute_vrib", z_bot=2.8))
    web_2d.extend(hood_cs)
    web_2d.append(vf.ribbon_2d_cross_section(sp_pts, 2.9))

    m_web = vf.build_chased_spandrel_web(web_2d, cs_frame, cs_full, spandrel_fillet_r=1.65, z_top=2.45)
    flat = (cp.batch_add(parts_3d) + m_web) ^ mf.Manifold.extrude(cs_full, 28.0, 1).translate([0.0, 0.0, -1.0])
    warped = af.warp_manifold_onto_carrier(flat, carrier, max_edge_mm=2.1)
    return warped, flat


# ==============================================================================
# STYLE 05: `V2_05_Draconic_VChevron_WyrmLames` (4 Overlapping Shingled V-Lames!)
# ==============================================================================
def build_v2_05_draconic_vchevron_wyrm_lames(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 250.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.4, wrist_rim_h=7.0, border_z_peak=7.4, style="mw01_coronet",
    )
    parts_3d: list[mf.Manifold] = [m_frame]
    web_2d: list[mf.CrossSection] = []

    # Underlying continuous molten baroque fire-scroll lattice (`z = 0..5.2 mm`) glowing out from under all 4 lames!
    bays = make_twin_v_5zone_bays(106.0, 182.0, 12.0, 132.0, top_v=top_v, style="mw01_coronet")
    for zone in ("upper", "center", "lower"):
        for side_name, mir in [("right", False), ("left", True)]:
            ms, css = vf.fill_curvilinear_bay_with_baroque_cascade(
                bays[f"{zone}_{side_name}"], n_tiers=4, mirror_u=mir, hw_scale=1.02, z_peak=5.20, z_bot=1.10,
            )
            parts_3d.extend(ms)
            web_2d.extend(css)

    # 4 Deeply Shingled Pierced Dragon V-Chevron Armor Lames stepping up the forearm (`z_peak = 8.8 -> 12.0 mm`)!
    lame_tiers = [
        (148.0, 206.0, top_v, top_v, 4.0, 12.0),
        (100.0, 168.0, 152.0, 208.0, 3.6, 10.8),
        (54.0,  126.0, 104.0, 170.0, 3.2, 9.8),
        (11.0,  82.0,  58.0,  128.0, 2.8, 8.9),
    ]
    for (vab, veb, vat, vet, zf, zp) in lame_tiers:
        lm, lcs = build_shingled_v_hood_plate(
            v_apex_bot=vab, v_edge_bot=veb, v_apex_top=vat, v_edge_top=vet,
            top_v=top_v, style="mw01_coronet", z_floor=zf, z_peak=zp, pierce_scrolls=True, add_3d_beak=True,
        )
        parts_3d.extend(lm)
        web_2d.extend(lcs)

    m_web = vf.build_chased_spandrel_web(web_2d, cs_frame, cs_full, spandrel_fillet_r=1.60, z_top=2.40)
    flat = (cp.batch_add(parts_3d) + m_web) ^ mf.Manifold.extrude(cs_full, 28.0, 1).translate([0.0, 0.0, -1.0])
    warped = af.warp_manifold_onto_carrier(flat, carrier, max_edge_mm=2.1)
    return warped, flat


# ==============================================================================
# STYLE 06: `V2_06_Asymmetric_OpenVDB_LeafWrap` (Zero-Symmetry Wrapped Bronze Leaf!)
# ==============================================================================
def build_v2_06_asymmetric_openvdb_leaf_wrap(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 249.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.3, wrist_rim_h=6.8, border_z_peak=7.1, style="ogive_leaf",
    )
    organic_trunks: list[mf.Manifold] = []
    crisp_flutes: list[mf.Manifold] = [m_frame]
    web_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return np.maximum(3.5, vf.v2_leaf_half_u(va, top_v=top_v, style="ogive_leaf") - 4.4)

    # 3 Sweeping ASYMMETRIC Diagonal S-Curve Leaf-Wrap Ribs spiraling from lower-left wrist to upper-right elbow!
    def s_rib_fn(s_t: np.ndarray, v_left: float, v_right: float, bow_v: float) -> np.ndarray:
        # s_t in [0..1] sweeps from left border (-bu) diagonally up across forearm to right border (+bu)!
        vs = v_left + (v_right - v_left) * s_t + bow_v * np.sin(math.pi * s_t)
        u_span = bu(np.minimum(239.0, vs))
        us = (-1.0 + 2.0 * s_t) * u_span
        return np.column_stack([us, vs])

    rib_params = [
        (10.0,  104.0, -7.5),
        (68.0,  166.0, +8.5),
        (132.0, 214.0, -6.5),
    ]
    for vl, vr, bv in rib_params:
        pts = s_rib_fn(np.linspace(0.0, 1.0, 56), vl, vr, bv)
        ts = np.linspace(0.0, 1.0, len(pts))
        hw = 3.9 - 0.8 * ts + 0.65 * np.sin(math.pi * ts)
        organic_trunks.append(vf.sweep_chased_ribbon(pts, half_w=hw, height_z=7.3, kind="rolled_cuff", z_bot=-0.05))
        crisp_flutes.append(vf.sweep_chased_ribbon(pts, half_w=hw * 0.82, height_z=8.5, kind="triple_flute_vrib", z_bot=1.8))
        web_2d.append(vf.ribbon_2d_cross_section(pts, hw * 0.94))

    # Build 4 space-filling Asymmetric Diagonal Coons Ribbon Bays between the S-ribs (`0` floating islands!)
    diag_bands = [
        (lambda u_t: np.column_stack([(-1.0 + 2.0 * u_t) * (bu(np.full_like(u_t, 8.2)) - 1.5), np.full_like(u_t, 8.2)]),
         lambda u_t: s_rib_fn(0.03 + 0.94 * u_t, 12.5, 101.5, -7.5), 5),
        (lambda u_t: s_rib_fn(0.03 + 0.94 * u_t, 13.0, 107.0, -7.5),
         lambda u_t: s_rib_fn(0.03 + 0.94 * u_t, 65.0, 163.0, +8.5), 6),
        (lambda u_t: s_rib_fn(0.03 + 0.94 * u_t, 71.0, 169.0, +8.5),
         lambda u_t: s_rib_fn(0.03 + 0.94 * u_t, 129.0, 211.0, -6.5), 6),
        (lambda u_t: s_rib_fn(0.04 + 0.90 * u_t, 135.0, 216.0, -6.5),
         lambda u_t: np.column_stack([(-0.85 + 1.55 * u_t) * bu(224.0 + 13.0 * np.sin(math.pi * u_t)), 224.0 + 13.0 * np.sin(math.pi * u_t)]), 4),
    ]
    for b_idx, (bf, tf, nt) in enumerate(diag_bands):
        def lf(v_t: np.ndarray, b=bf, t=tf) -> np.ndarray:
            p0, p1 = b(np.array([0.0]))[0], t(np.array([0.0]))[0]
            return p0[None, :] * (1.0 - v_t[:, None]) + p1[None, :] * v_t[:, None]

        def rf(v_t: np.ndarray, b=bf, t=tf) -> np.ndarray:
            p0, p1 = b(np.array([1.0]))[0], t(np.array([1.0]))[0]
            return p0[None, :] * (1.0 - v_t[:, None]) + p1[None, :] * v_t[:, None]

        # Transpose `(u, v)` so `n_tiers` cascades ALONG the long diagonal ribbon direction (`u_t`)!
        bay_tr = af.CoonsBay2D(bottom_fn=lf, top_fn=rf, left_fn=bf, right_fn=tf)
        ms, css = vf.fill_curvilinear_bay_with_baroque_cascade(
            bay_tr, n_tiers=nt, mirror_u=(b_idx % 2 == 1), hw_scale=1.05, z_peak=5.45, z_bot=1.10,
        )
        organic_trunks.extend(ms[::2])
        crisp_flutes.extend(ms)
        web_2d.extend(css)

    m_web = vf.build_chased_spandrel_web(web_2d, cs_frame, cs_full, spandrel_fillet_r=1.80, z_top=2.50)
    raw_organic = (cp.batch_add(organic_trunks) + m_web) ^ mf.Manifold.extrude(cs_full, 24.0, 1).translate([0.0, 0.0, -0.5])

    # Melt organic scroll base in Blender 5.2 OpenVDB (`0.42 mm` voxel + 3-iter Laplacian smooth), THEN union crisp chased flutes!
    with tempfile.TemporaryDirectory() as td:
        in_p = Path(td) / "vdb_in.stl"
        out_p = Path(td) / "vdb_out.stl"
        mm = raw_organic.to_mesh()
        trimesh.Trimesh(vertices=np.asarray(mm.vert_properties)[:, :3], faces=np.asarray(mm.tri_verts), process=False).export(str(in_p))
        b_code = (
            "import bpy\n"
            f"bpy.ops.wm.stl_import(filepath=r'{in_p}')\n"
            "obj = bpy.context.selected_objects[0]\n"
            "bpy.context.view_layer.objects.active = obj\n"
            "m1 = obj.modifiers.new('VDB', 'REMESH'); m1.mode = 'VOXEL'; m1.voxel_size = 0.42\n"
            "m2 = obj.modifiers.new('SM', 'LAPLACIANSMOOTH'); m2.iterations = 3; m2.lambda_factor = 0.35\n"
            "bpy.ops.object.convert(target='MESH')\n"
            f"bpy.ops.wm.stl_export(filepath=r'{out_p}', export_selected_objects=True, ascii_format=False)\n"
        )
        subprocess.run([BLENDER_EXE, "--background", "--factory-startup", "--python-expr", b_code], check=True, capture_output=True)
        tm_vdb = trimesh.load(str(out_p), process=True)
        m_vdb = tm_to_manifold(tm_vdb, fix_orient=True)

    flat = (m_vdb + cp.batch_add(crisp_flutes) + m_web) ^ mf.Manifold.extrude(cs_full, 26.0, 1).translate([0.0, 0.0, -1.0])
    warped = af.warp_manifold_onto_carrier(flat, carrier, max_edge_mm=2.2)
    return warped, flat


# ==============================================================================
# STYLE 07: `V2_07_APEX_EmberLord_DeepV_Baroque` (Ultimate Fusion Masterpiece!)
# ==============================================================================
def build_v2_07_apex_emberlord_deepv_baroque(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    """
    Fuses Kevin's Uploaded Twin-V Chased Baroque Continuous Tapestry (`V2_01`) WITH `MW_01`/`MW_02`'s
    deeply overhanging `+8.5 mm` V-Coronet Hood, pearl-milgrain V-channels, projecting 3D V-apex beaks,
    and freestanding 3D Carian Elbow Spires!
    """
    top_v = 249.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.5, wrist_rim_h=7.0, border_z_peak=7.5, style="mw01_coronet",
    )
    parts_3d: list[mf.Manifold] = [m_frame]
    web_2d: list[mf.CrossSection] = []

    # 1. Twin Plunging Triple-Fluted Ogee V-Chevrons (`v=96` & `v=11`)
    m_v_lo, cs_v_lo = sweep_plunging_v_chevron(11.0, 68.4, 138.0, hw_apex=4.1, hw_edge=3.3, z_apex=9.0, z_edge=7.6, ogee_bow=6.8)
    parts_3d.append(m_v_lo)
    web_2d.append(cs_v_lo)

    # 2. Ultra-Dense 5-Zone Chased Baroque Scroll & Acanthus Tapestry (`z=1.1..5.4mm` lower/mid, `z=3.8..9.8mm` upper V-hood!)
    bays = make_twin_v_5zone_bays(96.0, 180.0, 11.0, 138.0, top_v=top_v, style="mw01_coronet")
    for side_name, mir in [("right", False), ("left", True)]:
        for z_name in ("center", "lower"):
            ms, css = vf.fill_curvilinear_bay_with_baroque_cascade(
                bays[f"{z_name}_{side_name}"], n_tiers=4, mirror_u=mir, hw_scale=1.06, z_peak=5.45, z_bot=1.15,
            )
            parts_3d.extend(ms)
            web_2d.extend(css)
        ms_u, css_u = vf.fill_curvilinear_bay_with_baroque_cascade(
            bays[f"upper_{side_name}"], n_tiers=4, mirror_u=mir, hw_scale=1.06, z_peak=9.70, z_bot=3.50,
        )
        parts_3d.extend(ms_u)
        web_2d.extend(css_u)

    # Midline kissing heart-lyre volutes inside central V-shield (`v = 34, 58, 79`, NO vertical center split!)
    for vm, r_ly in [(34.0, 5.8), (57.0, 6.9), (79.0, 6.0)]:
        for sgn in (-1.0, +1.0):
            ml, cl = vf.make_baroque_c_volute(
                (sgn * 0.5, vm - 7.0), (sgn * 6.4, vm), (sgn * 7.0, vm + 5.2),
                r_outer=r_ly, spin_sgn=sgn, turns=1.06, hw_stem=2.15, hw_belly=2.65, hw_eye=1.45,
                z_peak=5.55, z_bot=1.15, add_sheath=False,
            )
            parts_3d.extend(ml)
            web_2d.extend(cl)

    # 3. Deep Overhanging `MW_01`/`MW_02` Upper V-Coronet Hood (`z = 3.8..11.8 mm`) + Pearl-Milgrain V-Channel!
    hood_m, hood_cs = build_shingled_v_hood_plate(
        v_apex_bot=96.0, v_edge_bot=180.0, v_apex_top=top_v, v_edge_top=top_v,
        top_v=top_v, style="mw01_coronet", z_floor=3.8, z_peak=11.8, pierce_scrolls=True, add_3d_beak=True,
    )
    parts_3d.extend(hood_m)
    web_2d.extend(hood_cs)

    # Pearl-milgrain jewel beads set along the plunging Upper V-Coronet channel & Upper Dorsal Spine!
    for sgn in (-1.0, +1.0):
        p_beads = eval_ogee_v_side(np.linspace(0.10, 0.94, 19), sgn, 99.0, 65.5, 181.0, ogee_bow=6.5)
        for bx, by in p_beads:
            parts_3d.append(mf.Manifold.sphere(1.25, 14).scale([1.0, 1.0, 0.85]).translate([float(bx), float(by), 11.4]))

    sp_pts = np.column_stack([np.zeros(40), np.linspace(96.0, 248.0, 40)])
    parts_3d.append(vf.sweep_chased_ribbon(sp_pts, half_w=3.25, height_z=12.1, kind="triple_flute_vrib", z_bot=3.4))
    web_2d.append(vf.ribbon_2d_cross_section(sp_pts, 3.0))

    # Lower V-Apex Sculpted Shield Boss (`(0, 11.0, z -> 10.6 mm)`)
    r0 = np.array([[0.0, 3.0, 2.0], [6.5, 11.5, 2.0], [0.0, 22.0, 2.0], [-6.5, 11.5, 2.0]])
    r1 = np.array([[0.0, 5.2, 10.8], [2.2, 11.5, 10.4], [0.0, 19.0, 9.4], [-2.2, 11.5, 10.4]])
    parts_3d.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="apex_wrist_jewel"))

    m_web = vf.build_chased_spandrel_web(web_2d, cs_frame, cs_full, spandrel_fillet_r=1.68, z_top=2.48)
    flat = (cp.batch_add(parts_3d) + m_web) ^ mf.Manifold.extrude(cs_full, 29.0, 1).translate([0.0, 0.0, -1.0])
    warped = af.warp_manifold_onto_carrier(flat, carrier, max_edge_mm=2.1)

    # Freestanding 3D Carian Elbow Spear Finial soaring `+5 mm` above the `249 mm` ogee tip (`Z = 254.0 mm`)!
    p_tip, tu_t, tv_t, n_t = carrier.eval_frame(np.array([0.0]), np.array([239.0]))
    sp_r0 = np.array([[-4.8, 0.0, 3.0], [0.0, -3.5, 9.5], [4.8, 0.0, 3.0], [0.0, 2.0, 2.0]])
    sp_r1 = np.array([[0.0, 15.0, 13.5], [0.0, 15.0, 13.5], [0.0, 15.0, 13.5], [0.0, 15.0, 13.5]])
    # Clean analytical 4-sided diamond obelisk spear
    spear = mf.Manifold.cylinder(18.0, 4.4, 0.65, 4).rotate([0.0, 0.0, 45.0]).scale([1.0, 0.72, 1.0])
    spear_3d = af.place_part_on_carrier(spear.rotate([-82.0, 0.0, 0.0]), carrier, u0=0.0, v0=236.5, z0=7.2)
    return warped + spear_3d, flat


V2_R1_BUILDERS = [
    ("V2_01_RoyalAcanthus_TwinV_Sheet_R1.stl",      "V2_01: Royal Acanthus Twin-V Continuous Sheet",        "Continuous V-Sheet",   "ogive_leaf",   build_v2_01_royal_acanthus_twinv_sheet),
    ("V2_02_MW01Reborn_DeepShingled_VGorget_R1.stl","V2_02: MW_01 Reborn Deep 3-Lame Shingled V-Gorget",    "Deep Shingled MW_01",  "mw01_coronet", build_v2_02_mw01_reborn_shingled_vgorget),
    ("V2_03_TripleChevron_ElvenVine_Sheet_R1.stl",  "V2_03: Triple-Chevron Waterfall Elven Vine Sheet",     "Continuous V-Sheet",   "ogive_leaf",   build_v2_03_triple_chevron_elven_vine_sheet),
    ("V2_04_GullWing_Cathedral_VTerrace_R1.stl",    "V2_04: Gull-Wing V-Terrace & Flame-Lancet Sheet",      "MW_02 Gull-Wing V",    "mw01_coronet", build_v2_04_gullwing_cathedral_vterrace),
    ("V2_05_Draconic_VChevron_WyrmLames_R1.stl",    "V2_05: Draconic 4-Lame V-Chevron Wyrm-Plate",          "Shingled Dragon V",    "mw01_coronet", build_v2_05_draconic_vchevron_wyrm_lames),
    ("V2_06_Asymmetric_OpenVDB_LeafWrap_R1.stl",    "V2_06: Asymmetric OpenVDB Wrapped Acanthus Leaf",      "Asymmetric OpenVDB",   "ogive_leaf",   build_v2_06_asymmetric_openvdb_leaf_wrap),
    ("V2_07_APEX_EmberLord_DeepV_Baroque_R1.stl",   "V2_07: APEX Ember-Lord Deep V-Coronet & Twin-V Sheet", "APEX Deep-V Synthesis","mw01_coronet", build_v2_07_apex_emberlord_deepv_baroque),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="Substring filter to build a single style")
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
    for slug, title, paradigm, c_style, fn in V2_R1_BUILDERS:
        if args.only and args.only.lower() not in slug.lower():
            continue
        t0 = time.perf_counter()
        warped_raw, flat_sheet = fn(carrier)
        rigged = vf.apply_v2_tucked_l0_rig(warped_raw, carrier, m_diff, m_bp, z_max_clip=256.0)
        rec = vf.export_and_audit_v2_bracer(
            slug=slug,
            title=title,
            paradigm=paradigm,
            round_tag="R1",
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
        (v2_dir / "v2_bracer_lab_R1_qa.json").write_text(json.dumps(qa_records, indent=2), encoding="utf-8")
        print(f"\n[V2 ROUND 1 COMPLETE] All {len(qa_records)} STLs -> PASS={all(r['ok'] for r in qa_records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
