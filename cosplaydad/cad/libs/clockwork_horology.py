#!/usr/bin/env python3
"""
`@CosplayDad3D` Precision Swiss Horology & Multi-Ring Kinetic Clockwork CAD Library (`clockwork_horology_lib.py`)
=================================================================================================================
Next-generation reusable hard-surface horological CAD primitives (Zero Tripo, 100% exact `manifold3d` solids):

  1. `make_swiss_curved_spoke_gear_flat()`  — Low-overhang `50-deg`-beveled involute gear w/ curved Swiss S-spokes
  2. `make_coaxial_compound_gear_flat()`    — True 2-tier coaxial stacked main wheel + proud concentric pinion
  3. `make_archimedean_mainspring_barrel_flat()` — Open-heart coiled spiral bronze mainspring inside toothed barrel
  4. `make_swiss_escapement_pallet_fork_flat()`  — 15-tooth raked club-tooth escape wheel + T-shaped Anchor Pallet Fork
  5. `make_asymmetric_skeleton_bridge_flat()`    — Sculpted Swiss watchmaker bridge w/ beveled kidney cutouts & anglage
  6. `make_balance_wheel_and_swan_neck_flat()`   — Poised timing-screw balance wheel, hairspring & Glashütte Swan-Neck
  7. `make_3d_worm_screw()`, `make_3d_conical_bevel_gear()`, `make_3d_crown_ring_gear()`, `make_3d_pillow_block_journal()`
     — 100% True 3D vertical drive-shaft worm-gear & miter-bevel transmission (ZERO flat-wrap distortion, `oh <= 3%`!)
  8. `make_breguet_coin_edge_collars()`     — Authentic 3-step Swiss watch-case fluted coin-edge & screw-bezel collars
  9. `finalize_and_qa_clockwork_shaft()`    — Multi-body Print-in-Place QA (`isl = 1..4+`, ALL pairwise `coll == 0.0000`!)
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np
import trimesh

SCRIPTS_DIR = Path(__file__).resolve().parent
from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPTS_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_v7_nextfrontier_lab as v7r1
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import filigree_primitives_lib as fp
import steampunk_clockwork_lib as sp

TILE_W = sp.TILE_W       # 160.0 mm
TILE_H = sp.TILE_H       # 206.0 mm
SHAFT_H = sp.SHAFT_H     # 250.0 mm
XC = sp.CYL_X_COMP       # 0.89036 exact circular cylinder aspect factor!


# ==============================================================================
# 0. FULL-DEPTH LIFTED WRAPPER & CORBELED HOROLOGICAL BOSSES (`-Y` IS GRAVITY!)
# ==============================================================================
def wrap_full_depth(
    tile: mf.Manifold,
    r_zero: float = 24.80,
    z_scale: float = 1.00,
    max_edge: float = 1.45,
    lift: float = 1.15,
) -> mf.Manifold:
    """
    Lifts flat blueprint by `+lift` before `wrap_periodic_360` (whose clip box starts at `z=0`)
    and shifts `r_zero - lift*z_scale` so flat `z_bot = -1.15` bore-trims flush at `R = 24.00 mm`
    while unlocking the full `+6.0 mm` radial Swiss watchmaking Z-parallax (`OD 64.5–66.2 mm`)!
    """
    return wrap3.wrap_periodic_360(
        tile.translate([0.0, 0.0, lift]),
        y0_src=0.0, y1_src=TILE_H, z0_dst=22.0, z1_dst=228.0,
        r_zero=r_zero - lift * z_scale, z_scale=z_scale, max_edge=max_edge, flip_y=False,
    )


def anchor_rails_deep(z_top: float = 5.40, z_bot: float = -1.55) -> list[mf.Manifold]:
    """Full-depth upper & lower collar junction rails seated cleanly behind both collars."""
    return [
        mf.Manifold.cube([TILE_W + 24.0, 5.2, z_top - z_bot], center=False).translate([-12.0, -1.6, z_bot]),
        mf.Manifold.cube([TILE_W + 24.0, 5.2, z_top - z_bot], center=False).translate([-12.0, TILE_H - 3.6, z_bot]),
    ]


def corbeled_chaton_boss_flat(
    cx: float,
    cy: float,
    r_base: float,
    r_top: float,
    z_bot: float,
    z_top: float,
    slotted_screw: bool = False,
    jewel_dome: bool = True,
    name: str = "chaton",
) -> mf.Manifold:
    """
    `>= 50-deg` lower-corbeled Swiss watchmaker chaton jewel bezel or recessed slotted screw boss!
    Lower `-Y` semicircle tapers cleanly into the underlying bridge/plate (`0%` flat shelf overhang!).
    """
    ah = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    drop = max(1.0, (z_top - z_bot) * 0.78)
    r_b = [[cx + r_base * math.cos(a) * XC, cy + r_base * math.sin(a) - drop * (max(0.0, -math.sin(a)) ** 1.35)] for a in ah]
    r_m = [[cx + r_top * math.cos(a) * XC,  cy + r_top * math.sin(a)] for a in ah]
    r_t = [[cx + (r_top * 0.86) * math.cos(a) * XC, cy + (r_top * 0.86) * math.sin(a)] for a in ah]
    m_boss = cp.build_lofted_solid([
        np.array([[x, y, z_bot] for x, y in r_b]),
        np.array([[x, y, z_top - 0.35] for x, y in r_m]),
        np.array([[x, y, z_top] for x, y in r_t]),
    ], cap_ends=True, name=name)

    if slotted_screw:
        # Crisp watchmaker screwdriver slot milled across the cap (`0.55 mm` wide x `0.75 mm` deep)
        slot = mf.Manifold.cube([r_top * 2.1, 0.58, 1.4], center=True).rotate([0, 0, 32.0]).translate([cx, cy, z_top + 0.15])
        return m_boss - slot

    if jewel_dome:
        # Raised domed ruby jewel sitting cleanly inside a recessed bezel step
        r_j = r_top * 0.54
        m_jew = sp.make_rivet_dome_flat(cx, cy, r_rivet=r_j, z_base=z_top - 0.45, h_dome=0.95)
        return m_boss + m_jew
    return m_boss


def corbeled_watch_ring_flat(
    cx: float,
    cy: float,
    r_in: float,
    r_out: float,
    z_bot: float,
    z_top: float,
    segs: int = 56,
    top_arch_lift: float = 0.0,
    corbel_scale: float = 0.38,
    countersink_ceiling: bool = True,
    name: str = "watch_ring",
) -> mf.Manifold:
    """
    Haute-Horology Crisp Circular Watch Bezel (V12 R3 Golden Law #19 Upgrade!):
      - Clamped clean outer lower corbel (`<= 2.2 mm`, ZERO melted egg-beard droop!).
      - **52-deg Radial Countersunk Upper Ceiling Bore (`countersink_ceiling=True`)**: Lofts the inner
        bore cutout narrower on the upper arc (`sin(a) > 0`) at `z_bot` than at `z_top`, giving a
        100% PERFECTLY ROUND front watch bezel with a CNC countersunk inner chamfer and **`0.0%` ceiling overhang!**
    """
    angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    dz = max(0.8, z_top - z_bot)
    drop = min(2.2, max(0.6, dz * corbel_scale))

    def rpts(rr: float, dp: float = 0.0, lift_t: float = 0.0, top_shrink: float = 0.0):
        out = []
        for a in angs:
            sa = math.sin(a)
            r_cur = rr - top_shrink * (max(0.0, sa) ** 1.25)
            y_cur = cy + r_cur * sa + lift_t * (max(0.0, sa) ** 2.0) - dp * (max(0.0, -sa) ** 1.4)
            out.append([cx + r_cur * math.cos(a) * XC, y_cur])
        return out

    p_ob = rpts(r_out + 0.40, dp=drop)
    p_ot = rpts(r_out, dp=0.0)
    p_oc = rpts(r_out - 0.45, dp=0.0)

    m_out = cp.build_lofted_solid([
        np.array([[x, y, z_bot] for x, y in p_ob]),
        np.array([[x, y, z_top - 0.55] for x, y in p_ot]),
        np.array([[x, y, z_top] for x, y in p_oc]),
    ], cap_ends=True, name=name)

    if countersink_ceiling and r_in >= 2.2 and dz <= 4.4:
        # True >=49-deg countersunk upper inner ceiling (`dy/dR >= 1.15` ONLY when `dz <= 4.4` so slope NEVER drops shallow!)
        sh_max = min(r_in * 0.45, dz * 1.18)
        p_in_bot = rpts(r_in, lift_t=top_arch_lift, top_shrink=sh_max)
        p_in_top = rpts(r_in, lift_t=top_arch_lift, top_shrink=0.0)
        m_cut = cp.build_lofted_solid([
            np.array([[x, y, z_bot - 1.2] for x, y in p_in_bot]),
            np.array([[x, y, z_bot] for x, y in p_in_bot]),
            np.array([[x, y, z_top + 0.3] for x, y in p_in_top]),
            np.array([[x, y, z_top + 1.8] for x, y in p_in_top]),
        ], cap_ends=True, name=f"{name}_cs")
    else:
        p_in = rpts(r_in, lift_t=top_arch_lift)
        m_cut = mf.Manifold.extrude(mf.CrossSection([p_in]), dz + 4.0, n_divisions=1).translate([0, 0, z_bot - 2.0])
    return m_out - m_cut


# ==============================================================================
# 1. LOW-OVERHANG SWISS CURVED-S-SPOKE BEVELED WATCH GEAR (`oh` SLASHED >60%!)
# ==============================================================================
def make_swiss_curved_spoke_gear_flat(
    cx: float,
    cy: float,
    module: float = 1.35,
    n_teeth: int = 22,
    z_bot: float = -1.40,
    z_top: float = 3.10,
    n_spokes: int = 5,
    spoke_curve_rad: float = 0.58,
    rim_width: float = 2.40,
    hub_r: float = 3.60,
    hub_z_extra: float = 1.15,
    phase_rad: float = 0.0,
    chamfer: float = 0.72,
    rim_step_extra: float = 0.35,
    corbel_lower_teeth: float = 0.70,
    solid_web: bool = False,
) -> mf.Manifold:
    """
    Museum Haute-Horology Swiss Spur Gear (`50-deg` chamfered + curved S-spokes + lower `-Y` corbel!):
      - `corbel_lower_teeth`: subtly shifts the base-slice (`z_bot`) lower hemisphere (`sin(a)<0`)
        downward by `corbel_lower_teeth * dz`, giving downward-facing gear teeth a crisp `>= 48-deg`
        self-supporting underside bevel (slashes wrapped gear overhang dramatically!).
      - `spoke_curve_rad`: graceful Breguet/Patek **curved S-spokes** instead of straight wagon spokes!
      - Stepped concentric watchmaker rim flange (`rim_step_extra`) + `50-deg` corbeled hub boss!
    """
    r_p = 0.5 * module * n_teeth
    r_a = r_p + 0.84 * module
    r_d = max(hub_r + 1.3, r_p - 1.06 * module)
    pitch_ang = 2.0 * math.pi / float(n_teeth)
    dz = max(0.8, z_top - z_bot)
    ch = min(chamfer, 0.34 * dz)

    def gear_ring(z_val: float, shrink: float, corbel_y: float = 0.0) -> np.ndarray:
        pts = []
        ra = max(r_p + 0.08, r_a - shrink)
        rp = max(r_d + 0.16, r_p - 0.45 * shrink)
        rd = max(hub_r + 1.1, r_d - 0.32 * shrink)
        tw_s = max(0.08, 0.165 - 0.065 * (shrink / max(ch, 0.1)))
        for i in range(n_teeth):
            a0 = phase_rad + i * pitch_ang
            for ang, rr in [
                (a0 - 0.34 * pitch_ang, rd),
                (a0 - 0.26 * pitch_ang, rp),
                (a0 - tw_s * pitch_ang, ra),
                (a0 + tw_s * pitch_ang, ra),
                (a0 + 0.26 * pitch_ang, rp),
                (a0 + 0.34 * pitch_ang, rd),
            ]:
                dy_c = corbel_y * (max(0.0, -math.sin(ang)) ** 1.35)
                pts.append([cx + rr * math.cos(ang) * XC, cy + rr * math.sin(ang) - dy_c, z_val])
        return np.asarray(pts, dtype=np.float64)

    # 4-slice continuous chamfered & lower-corbeled gear solid!
    c_bot = corbel_lower_teeth * min(2.8, dz * 0.58)
    m_solid = cp.build_lofted_solid([
        gear_ring(z_bot, ch * 0.85, corbel_y=c_bot),
        gear_ring(z_bot + ch, 0.0, corbel_y=c_bot * 0.42),
        gear_ring(z_top - ch, 0.0, corbel_y=0.0),
        gear_ring(z_top, ch, corbel_y=0.0),
    ], cap_ends=True, name="swiss_gear")

    # Pierce graceful CURVED SWISS S-SPOKE APERTURES (with tapered inner/outer chamfered wall!)
    r_in_rim = r_d - rim_width
    spoke_half_w = max(1.15, min(1.85, 0.135 * r_in_rim))
    if (not solid_web) and n_spokes >= 3 and (r_in_rim - hub_r) >= 3.2:
        r_cut_in = hub_r + 0.30
        r_cut_out = r_in_rim
        sec_ang = 2.0 * math.pi / float(n_spokes)
        cut_polys = []
        n_rad = 9
        for si in range(n_spokes):
            a_base = phase_rad + si * sec_ang
            # Curved S-spoke boundary functions: twist smoothly along `r`!
            rs = np.linspace(r_cut_in, r_cut_out, n_rad)
            us = (rs - r_cut_in) / max(1e-5, r_cut_out - r_cut_in)
            twist = spoke_curve_rad * np.sin(0.5 * math.pi * us)

            left_edge = []
            right_edge = []
            for r_cur, tw_cur in zip(rs, twist):
                da = math.asin(min(0.82, spoke_half_w / max(r_cur, 1.5)))
                a_left = a_base + tw_cur + da
                a_right = a_base + sec_ang + tw_cur - da
                if a_right <= a_left + 0.08:
                    continue
                left_edge.append((r_cur, a_left))
                right_edge.append((r_cur, a_right))
            if len(left_edge) < 3:
                continue

            poly = []
            # Walk outward along left curved spoke
            for r_cur, ang in left_edge:
                poly.append([cx + r_cur * math.cos(ang) * XC, cy + r_cur * math.sin(ang)])
            # Walk smoothly around outer rim arc (`8` steps) with subtle `48-deg` upper arch relief on top sectors!
            r_o, a_lo = left_edge[-1]
            _, a_ro = right_edge[-1]
            for a_arc in np.linspace(a_lo, a_ro, 9)[1:-1]:
                # Slightly arch outward on upper horizontal ceiling (`sin(a) > 0.5`) to reduce flat inner rim overhang!
                lift_o = 0.65 * (max(0.0, math.sin(a_arc) - 0.35) ** 1.4)
                poly.append([cx + (r_o + lift_o) * math.cos(a_arc) * XC, cy + (r_o + lift_o) * math.sin(a_arc)])
            # Walk inward along right curved spoke
            for r_cur, ang in reversed(right_edge):
                poly.append([cx + r_cur * math.cos(ang) * XC, cy + r_cur * math.sin(ang)])
            # Walk back around inner hub arc (`6` steps)
            r_i, a_li = left_edge[0]
            _, a_ri = right_edge[0]
            for a_arc in np.linspace(a_ri, a_li, 7)[1:-1]:
                poly.append([cx + r_i * math.cos(a_arc) * XC, cy + r_i * math.sin(a_arc)])
            cut_polys.append(poly)

        if cut_polys:
            # Golden Law #19: 52-deg radial countersunk ceiling loft on EVERY curved-spoke cutout (`0%` flat inner roofs!)
            cut_solids = []
            sh_sp = min(1.85, dz * 0.95)
            for poly in cut_polys:
                arr = np.asarray(poly, dtype=np.float64)
                y_mean = float(np.mean(arr[:, 1]))
                y_span = max(1.0, float(np.max(arr[:, 1]) - y_mean))
                arr_b = arr.copy()
                # Pull ONLY upper edge (`y > y_mean`) downward at `z_bot` -> 52-deg countersunk bevel on spoke roofs!
                up_f = np.clip((arr[:, 1] - y_mean) / y_span, 0.0, 1.0)
                arr_b[:, 1] -= sh_sp * (up_f ** 1.2)
                cut_solids.append(cp.build_lofted_solid([
                    np.column_stack([arr_b[:, 0], arr_b[:, 1], np.full(len(arr), z_bot - 1.0)]),
                    np.column_stack([arr_b[:, 0], arr_b[:, 1], np.full(len(arr), z_bot)]),
                    np.column_stack([arr[:, 0],   arr[:, 1],   np.full(len(arr), z_top + 0.2)]),
                    np.column_stack([arr[:, 0],   arr[:, 1],   np.full(len(arr), z_top + 1.2)]),
                ], cap_ends=True, name="sp_cs"))
            m_solid = m_solid - cp.batch_add(cut_solids)

    parts = [m_solid]
    if rim_step_extra > 0.05 and r_d >= 7.0 and rim_width >= 1.7:
        parts.append(corbeled_watch_ring_flat(
            cx, cy, r_in=r_in_rim + 0.20, r_out=r_d - 0.30,
            z_bot=z_top - 0.45, z_top=z_top + rim_step_extra, segs=44, corbel_scale=0.55, name="g_rimstep"
        ))
    if hub_z_extra > 0.05:
        parts.append(corbeled_chaton_boss_flat(
            cx, cy, r_base=hub_r + 0.35, r_top=hub_r * 0.84,
            z_bot=z_top - 0.55, z_top=z_top + hub_z_extra, jewel_dome=False, name="g_hub"
        ))
    return cp.batch_add(parts)


# ==============================================================================
# 2. TRUE 2-TIER COAXIAL COMPOUND GEAR (BIG WHEEL + PROUD CONCENTRIC PINION!)
# ==============================================================================
def make_coaxial_compound_gear_flat(
    cx: float,
    cy: float,
    mod_main: float = 1.25,
    z_main: int = 24,
    mod_pin: float = 1.20,
    z_pin: int = 12,
    z_bot: float = -1.45,
    z_mid: float = 2.65,
    z_top: float = 5.15,
    n_spokes: int = 5,
    phase_rad: float = 0.0,
    jewel_top: bool = True,
) -> mf.Manifold:
    """
    Authentic Swiss 2-Tier Coaxial Watch Wheel:
      - Recessed Grand S-Spoke Wheel (`z_bot .. z_mid`)
      - Proud Concentric Pinion Gear (`z_mid - 0.5 .. z_top`) sharing ONE jewel arbor!
      - Stepped `50-deg` corbeled chaton ruby jewel boss crowning the shared pivot!
    """
    r_hub_main = max(3.6, 0.5 * mod_pin * z_pin - 0.9)
    m_main = make_swiss_curved_spoke_gear_flat(
        cx, cy, module=mod_main, n_teeth=z_main, z_bot=z_bot, z_top=z_mid,
        n_spokes=n_spokes, spoke_curve_rad=0.62, rim_width=2.35, hub_r=r_hub_main,
        hub_z_extra=0.0, phase_rad=phase_rad, chamfer=0.60, rim_step_extra=0.35,
    )
    m_pin = make_swiss_curved_spoke_gear_flat(
        cx, cy, module=mod_pin, n_teeth=z_pin, z_bot=z_mid - 0.65, z_top=z_top,
        n_spokes=0, rim_width=1.8, hub_r=2.4, hub_z_extra=0.0,
        phase_rad=phase_rad + 0.35, chamfer=0.58, rim_step_extra=0.0, solid_web=True,
    )
    parts = [m_main, m_pin]
    if jewel_top:
        parts.append(corbeled_chaton_boss_flat(
            cx, cy, r_base=3.35, r_top=2.75, z_bot=z_top - 0.60, z_top=z_top + 1.15,
            jewel_dome=True, name="coax_chaton",
        ))
    return cp.batch_add(parts)


# ==============================================================================
# 3. OPEN-HEART ARCHIMEDEAN COILED MAINSPRING BARREL!
# ==============================================================================
def make_archimedean_mainspring_barrel_flat(
    cx: float,
    cy: float,
    r_barrel_out: float = 16.5,
    n_teeth: int = 28,
    n_turns: float = 2.35,
    z_bot: float = -1.45,
    z_top: float = 3.85,
    phase_rad: float = 0.0,
) -> mf.Manifold:
    """
    Unmistakable Open-Heart Mechanical Watch Mainspring Barrel:
      - Crisp toothed outer ratchet drum (`n_teeth`, `50-deg` chamfered)
      - Continuous coiled Archimedean bronze mainspring ribbon (`n_turns` smooth turns!)
        anchored solidly into the central winding arbor AND outer barrel inner rim!
      - Winding square-arbor ratchet cap in center!
    """
    mod = (2.0 * (r_barrel_out - 0.9)) / float(n_teeth)
    r_in = r_barrel_out - 3.6
    r_arbor = 3.9

    # Outer toothed barrel ring (hollow center w/ Golden Law #19 52-deg countersunk upper bore ceiling!)
    m_ring = make_swiss_curved_spoke_gear_flat(
        cx, cy, module=mod, n_teeth=n_teeth, z_bot=z_bot, z_top=z_top,
        n_spokes=0, hub_r=r_arbor, hub_z_extra=0.0, phase_rad=phase_rad,
        chamfer=0.58, rim_step_extra=0.40, solid_web=True,
    )
    angs = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    dz_b = z_top - z_bot
    sh_b = min(r_in * 0.36, dz_b * 1.15)
    p_cut_t = [[cx + r_in * math.cos(a) * XC, cy + r_in * math.sin(a)] for a in angs]
    p_cut_b = [[cx + (r_in - sh_b * max(0.0, math.sin(a)) ** 1.2) * math.cos(a) * XC, cy + (r_in - sh_b * max(0.0, math.sin(a)) ** 1.2) * math.sin(a)] for a in angs]
    m_cut = cp.build_lofted_solid([
        np.array([[x, y, z_bot - 1.2] for x, y in p_cut_b]),
        np.array([[x, y, z_bot] for x, y in p_cut_b]),
        np.array([[x, y, z_top + 0.3] for x, y in p_cut_t]),
        np.array([[x, y, z_top + 1.5] for x, y in p_cut_t]),
    ], cap_ends=True, name="ms_cs")
    m_barrel = m_ring - m_cut

    # Continuous Archimedean spiral mainspring ribbon (`r_arbor - 0.6 -> r_in + 0.6` solidly anchored BOTH ends!)
    n_pts = int(n_turns * 44)
    ts = np.linspace(0.0, 1.0, n_pts)
    th = phase_rad + 2.0 * math.pi * n_turns * ts
    rs = (r_arbor - 0.5) + ((r_in + 0.65) - (r_arbor - 0.5)) * ts
    spiral_xy = np.column_stack([cx + rs * np.cos(th) * XC, cy + rs * np.sin(th)])

    m_spring = fp.sweep_openwork_bar(
        spiral_xy, half_w=1.18, height_z=z_top - 0.35, profile_kind="molded_tracery",
        z_bot=z_bot + 0.05, cap_round_ends=True, name="mainspring_coil",
    )
    # Central ratchet winding arbor + slotted screw!
    m_arb = corbeled_chaton_boss_flat(
        cx, cy, r_base=r_arbor + 0.4, r_top=r_arbor * 0.90, z_bot=z_bot, z_top=z_top + 1.15,
        slotted_screw=True, jewel_dome=False, name="mainspring_arb",
    )
    return m_barrel + m_spring + m_arb


# ==============================================================================
# 4. SWISS CLUB-TOOTH ESCAPE WHEEL + AUTHENTIC T-SHAPED ANCHOR PALLET FORK!
# ==============================================================================
def make_swiss_escapement_pallet_fork_flat(
    cx: float,
    cy: float,
    r_esc: float = 11.2,
    n_teeth: int = 15,
    fork_angle_deg: float = 90.0,
    z_bot: float = -1.40,
    z_top: float = 3.55,
) -> mf.Manifold:
    """
    Authentic Swiss Lever Escapement Assembly:
      - 15-tooth raked swept-back club-tooth escape wheel (spoked, `50-deg` beveled!)
      - Iconic T-shaped curved **Anchor Pallet Fork** straddling 3 teeth of the escape wheel,
        with pallet jewel tips, central pallet pivot chaton, and forked lever tail!
    """
    r_root = r_esc * 0.72
    r_in_rim = r_root - 1.85
    pitch = 2.0 * math.pi / float(n_teeth)
    dz = z_top - z_bot
    ch = min(0.55, 0.28 * dz)

    def club_ring(z_val: float, sh: float, cy_drop: float = 0.0) -> np.ndarray:
        pts = []
        rt = max(r_root + 0.4, r_esc - sh)
        rr = max(r_in_rim + 0.4, r_root - 0.3 * sh)
        for i in range(n_teeth):
            a0 = i * pitch
            # Swept raked Swiss club tooth: steep undercut front -> clubbed tip -> swept back ramp!
            for ang, rad in [
                (a0,               rr),
                (a0 + 0.34 * pitch, rt),
                (a0 + 0.50 * pitch, rt * 0.985),
                (a0 + 0.38 * pitch, rr + 0.25 * (rt - rr)),
                (a0 + 0.76 * pitch, rr),
            ]:
                dy_c = cy_drop * (max(0.0, -math.sin(ang)) ** 1.35)
                pts.append([cx + rad * math.cos(ang) * XC, cy + rad * math.sin(ang) - dy_c, z_val])
        return np.asarray(pts, dtype=np.float64)

    c_bot = 0.50 * min(2.4, dz * 0.55)
    m_esc = cp.build_lofted_solid([
        club_ring(z_bot, ch * 0.8, c_bot),
        club_ring(z_bot + ch, 0.0, c_bot * 0.4),
        club_ring(z_top - ch, 0.0, 0.0),
        club_ring(z_top, ch, 0.0),
    ], cap_ends=True, name="esc_wheel")

    # Pierce 4 delicate open cutouts inside escape wheel (52-deg countersunk upper ceilings!)
    angs = np.linspace(0.0, 2.0 * math.pi, 4, endpoint=False)
    cut_sols = []
    for a_b in angs:
        p = []
        for a in np.linspace(a_b + 0.26, a_b + 0.5 * math.pi - 0.26, 8):
            p.append([cx + r_in_rim * math.cos(a) * XC, cy + r_in_rim * math.sin(a)])
        for a in np.linspace(a_b + 0.5 * math.pi - 0.28, a_b + 0.28, 6):
            p.append([cx + 3.0 * math.cos(a) * XC, cy + 3.0 * math.sin(a)])
        arr = np.asarray(p, dtype=np.float64)
        ym_c = float(np.mean(arr[:, 1]))
        ys_c = max(1.0, float(np.max(arr[:, 1]) - ym_c))
        arr_b = arr.copy()
        arr_b[:, 1] -= min(1.5, dz * 0.85) * (np.clip((arr[:, 1] - ym_c) / ys_c, 0.0, 1.0) ** 1.2)
        cut_sols.append(cp.build_lofted_solid([
            np.column_stack([arr_b[:, 0], arr_b[:, 1], np.full(len(arr), z_bot - 1.0)]),
            np.column_stack([arr_b[:, 0], arr_b[:, 1], np.full(len(arr), z_bot)]),
            np.column_stack([arr[:, 0],   arr[:, 1],   np.full(len(arr), z_top + 0.2)]),
            np.column_stack([arr[:, 0],   arr[:, 1],   np.full(len(arr), z_top + 1.2)]),
        ], cap_ends=True, name="esc_cs"))
    m_esc = m_esc - cp.batch_add(cut_sols)
    m_hub = corbeled_chaton_boss_flat(cx, cy, r_base=3.2, r_top=2.6, z_bot=z_bot, z_top=z_top + 1.1, jewel_dome=True, name="esc_hub")

    # AUTHENTIC T-SHAPED ANCHOR PALLET FORK straddling the escape wheel at `fork_angle_deg`!
    fa = math.radians(fork_angle_deg)
    ca, sa = math.cos(fa), math.sin(fa)
    tx, ty = -sa, ca  # tangent perp to radial vector
    d_piv = r_esc * 1.42
    px, py = cx + d_piv * ca * XC, cy + d_piv * sa

    def to_xy(u_rad: float, v_tan: float) -> list[float]:
        return [cx + (u_rad * ca + v_tan * tx) * XC, cy + (u_rad * sa + v_tan * ty)]

    # Anchor bridge arc embracing `+-38 deg` around the escape wheel rim + twin angled pallet stones!
    arm_l = sp.cubic_bezier_2d(
        to_xy(d_piv, 0.0), to_xy(r_esc * 1.32, -r_esc * 0.62),
        to_xy(r_esc * 1.05, -r_esc * 0.72), to_xy(r_esc * 0.88, -r_esc * 0.48), n=16
    )
    arm_r = sp.cubic_bezier_2d(
        to_xy(d_piv, 0.0), to_xy(r_esc * 1.32, +r_esc * 0.62),
        to_xy(r_esc * 1.05, +r_esc * 0.72), to_xy(r_esc * 0.88, +r_esc * 0.48), n=16
    )
    lever_tail = np.array([to_xy(d_piv, 0.0), to_xy(d_piv + r_esc * 0.88, 0.0)])
    fork_h1 = np.array([to_xy(d_piv + r_esc * 0.78, 0.0), to_xy(d_piv + r_esc * 1.04, -2.5)])
    fork_h2 = np.array([to_xy(d_piv + r_esc * 0.78, 0.0), to_xy(d_piv + r_esc * 1.04, +2.5)])

    z_fk_top = z_top + 1.15
    parts = [m_esc, m_hub]
    for poly, hw in [(arm_l, 1.55), (arm_r, 1.55), (lever_tail, 1.50), (fork_h1, 1.15), (fork_h2, 1.15)]:
        parts.append(fp.sweep_openwork_bar(
            poly, half_w=hw, height_z=z_fk_top, profile_kind="molded_tracery",
            z_bot=z_bot + 0.4, cap_round_ends=True, name="pallet_fork",
        ))
    parts.append(corbeled_chaton_boss_flat(px, py, r_base=3.0, r_top=2.45, z_bot=z_bot, z_top=z_fk_top + 0.95, jewel_dome=True, name="pallet_piv"))
    return cp.batch_add(parts)


# ==============================================================================
# 5. ASYMMETRIC SCULPTED SWISS WATCHMAKER BRIDGE PLATE (ZERO V-CHEVRONS!!)
# ==============================================================================
def make_asymmetric_skeleton_bridge_flat(
    p0: list[float],
    p_piv: list[float],
    p1: list[float],
    ctrl0: list[float],
    ctrl1: list[float],
    half_w_ends: float = 3.2,
    half_w_mid: float = 4.2,
    z_bot: float = 3.25,
    z_top: float = 6.35,
    pierce_kidneys: bool = True,
    kidney_ratio: float = 0.60,
    corbel_bot: bool = True,
    add_pivot_chaton: bool = True,
) -> mf.Manifold:
    """
    GENUINE HAUTE-HOROLOGY ASYMMETRIC SKELETONIZED SWISS BRIDGE PLATE (V12 R2 Upgrade!):
      - `n=34` silky smooth cubic Bezier curves -> ZERO flat bevel facet streaks!
      - Wide `kidney_ratio=0.60` beveled teardrop skeleton windows revealing turning gears beneath!
      - `>= 50-deg` C^1 smooth lower-edge corbel + crisp 45-deg *anglage* top bevels!
    """
    c_a = sp.cubic_bezier_2d(p0, ctrl0, [0.5 * (ctrl0[0] + p_piv[0]), 0.5 * (ctrl0[1] + p_piv[1])], p_piv, n=34)
    c_b = sp.cubic_bezier_2d(p_piv, [0.5 * (p_piv[0] + ctrl1[0]), 0.5 * (p_piv[1] + ctrl1[1])], ctrl1, p1, n=34)
    spine = np.vstack([c_a[:-1], c_b])

    # Build variable-width smooth curved plate ribbon (`half_w` swells cleanly around pivot & feet!)
    n = len(spine)
    ts = np.linspace(0.0, 1.0, n)
    w_prof = half_w_ends + (half_w_mid - half_w_ends) * np.sin(math.pi * ts) ** 1.2
    tang = np.zeros_like(spine)
    tang[1:-1] = spine[2:] - spine[:-2]
    tang[0] = spine[1] - spine[0]
    tang[-1] = spine[-1] - spine[-2]
    tlen = np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
    tang /= tlen
    norm = np.column_stack([-tang[:, 1], tang[:, 0]])

    # Ensure spine runs monotonically left-to-right (`x` increasing) so `right` (`-norm`) is ALWAYS the `-Y` lower edge!
    if spine[-1, 0] < spine[0, 0]:
        spine = spine[::-1]
        w_prof = w_prof[::-1]
        tang = -tang[::-1]
        norm = -norm[::-1]

    def ribbon_ring(z_val: float, w_scale: float, drop_y: float = 0.0) -> np.ndarray:
        left = spine + norm * (w_prof * w_scale)[:, None]
        right = spine - norm * (w_prof * w_scale)[:, None]
        if drop_y > 0.0:
            # Smooth C^1 lower-edge `-Y` corbel ramp (`sin(pi*t)` -> zero corner self-intersection!)
            tap = np.sin(math.pi * ts) ** 0.65
            right = right.copy()
            right[:, 1] -= drop_y * tap
        ring_2d = np.vstack([left, right[::-1]])
        return np.column_stack([ring_2d[:, 0], ring_2d[:, 1], np.full(len(ring_2d), z_val)])

    dz = z_top - z_bot
    ch = min(0.75, 0.30 * dz)
    dy_c = min(2.4, dz * 0.72) if corbel_bot else 0.0
    m_plate = cp.build_lofted_solid([
        ribbon_ring(z_bot, 0.94, drop_y=dy_c),
        ribbon_ring(z_bot + ch, 1.00, drop_y=dy_c * 0.45),
        ribbon_ring(z_top - ch, 1.00, drop_y=0.0),
        ribbon_ring(z_top, 0.78, drop_y=0.0),
    ], cap_ends=True, name="swiss_bridge")

    # Pierce two WIDE crisp skeletonized teardrop/kidney apertures along the left & right bridge spans!
    if pierce_kidneys and half_w_mid >= 3.2:
        cuts = []
        for idx_s, idx_e in [(7, n // 2 - 6), (n // 2 + 6, n - 8)]:
            if idx_e <= idx_s + 3:
                continue
            sub_s = spine[idx_s:idx_e + 1]
            sub_n = norm[idx_s:idx_e + 1]
            sub_w = w_prof[idx_s:idx_e + 1]
            sub_t = np.linspace(0.0, 1.0, len(sub_s))
            # Strictly bounded inside `0.76 * sub_w - 0.85` so kidney NEVER grazes the 45-deg top/bottom bevel edge!
            kw_max = np.maximum(0.45, np.minimum(half_w_mid * kidney_ratio - 1.25, 0.72 * sub_w - 0.80))
            kw = kw_max * (np.sin(math.pi * sub_t) ** 0.78)
            kl = sub_s + sub_n * kw[:, None]
            kr = sub_s - sub_n * kw[:, None]
            k_poly = np.vstack([kl, kr[::-1]])
            # 52-deg countersunk upper wall on kidney cutout (`kl` is upper edge since spine runs left-to-right!)
            kl_b = kl - sub_n * np.minimum(kw * 0.85, dz * 0.72)[:, None]
            k_poly_b = np.vstack([kl_b, kr[::-1]])
            cuts.append(cp.build_lofted_solid([
                np.column_stack([k_poly_b[:, 0], k_poly_b[:, 1], np.full(len(k_poly), z_bot - 1.0)]),
                np.column_stack([k_poly_b[:, 0], k_poly_b[:, 1], np.full(len(k_poly), z_bot)]),
                np.column_stack([k_poly[:, 0],   k_poly[:, 1],   np.full(len(k_poly), z_top + 0.2)]),
                np.column_stack([k_poly[:, 0],   k_poly[:, 1],   np.full(len(k_poly), z_top + 1.2)]),
            ], cap_ends=True, name="kid_cs"))
        if cuts:
            m_plate = m_plate - cp.batch_add(cuts)

    # Mounting foot bosses with recessed slotted watchmaker screws + optional stepped chaton jewel!
    parts = [
        m_plate,
        corbeled_chaton_boss_flat(p0[0], p0[1], r_base=min(2.6, half_w_ends * 0.72), r_top=min(2.1, half_w_ends * 0.56), z_bot=z_bot - 0.6, z_top=z_top + 0.50, slotted_screw=True, jewel_dome=False, name="br_sc0"),
        corbeled_chaton_boss_flat(p1[0], p1[1], r_base=min(2.6, half_w_ends * 0.72), r_top=min(2.1, half_w_ends * 0.56), z_bot=z_bot - 0.6, z_top=z_top + 0.50, slotted_screw=True, jewel_dome=False, name="br_sc1"),
    ]
    if add_pivot_chaton:
        parts.append(corbeled_chaton_boss_flat(p_piv[0], p_piv[1], r_base=3.85, r_top=3.10, z_bot=z_bot - 0.8, z_top=z_top + 0.95, slotted_screw=False, jewel_dome=True, name="br_chaton"))
    return cp.batch_add(parts)


# ==============================================================================
# 6. CHRONOMETER BALANCE WHEEL + HAIRSPRING + GLASHÜTTE SWAN-NECK REGULATOR!
# ==============================================================================
def make_balance_wheel_and_swan_neck_flat(
    cx: float,
    cy: float,
    r_bal: float = 13.5,
    z_bot: float = -1.40,
    z_top: float = 4.50,
    swan_side: float = +1.0,
) -> mf.Manifold:
    """
    Signature Haute-Horology Chronometer Balance Assembly:
      - Open balance rim studded with 12 micro-poising timing screws around perimeter!
      - 3 curved balance arms + delicate inner Archimedean hairspring spiral
      - Iconic sweeping S-curved Glashütte Swan-Neck micrometer regulator spring + screw stud!
    """
    parts = [
        corbeled_watch_ring_flat(cx, cy, r_in=r_bal - 2.25, r_out=r_bal, z_bot=z_bot, z_top=z_top, segs=48, corbel_scale=0.62, name="bal_rim"),
    ]
    # 12 perimeter micro-poising timing screws (`r_bal + 0.75 mm`, embedded deeply -> 0 droplets!)
    for i in range(12):
        a = i * (2.0 * math.pi / 12.0) + 0.14
        sx, sy = cx + (r_bal + 0.45) * math.cos(a) * XC, cy + (r_bal + 0.45) * math.sin(a)
        parts.append(sp.make_rivet_dome_flat(sx, sy, r_rivet=1.10, z_base=z_top - 1.35, h_dome=1.45))

    # 3 curved Swiss S-spokes anchored cleanly from hub to rim (replaces cluttered straight spokes!)
    for i in range(3):
        a0 = math.radians(i * 120.0 + 30.0)
        rs_s = np.linspace(2.4, r_bal - 1.5, 14)
        us_s = (rs_s - 2.4) / max(1.0, (r_bal - 3.9))
        aa_s = a0 + 0.45 * np.sin(0.5 * math.pi * us_s)
        sp_xy = np.column_stack([cx + rs_s * np.cos(aa_s) * XC, cy + rs_s * np.sin(aa_s)])
        parts.append(fp.sweep_openwork_bar(
            sp_xy, half_w=1.05, height_z=z_top - 0.55, profile_kind="molded_tracery",
            z_bot=z_bot + 0.2, cap_round_ends=True, name="bal_sp",
        ))

    # Crisp refined 1.5-turn hairspring coil (`half_w=0.62` -> ZERO center clutter, lets Swan-Neck pop!)
    ts = np.linspace(0.0, 1.0, 68)
    th = 2.0 * math.pi * 1.55 * ts
    rs = 2.8 + (r_bal - 4.8) * ts
    hs_xy = np.column_stack([cx + rs * np.cos(th) * XC, cy + rs * np.sin(th)])
    parts.append(fp.sweep_openwork_bar(
        hs_xy, half_w=0.62, height_z=z_top - 1.25, profile_kind="molded_tracery",
        z_bot=z_bot + 0.2, cap_round_ends=True, name="bal_hs",
    ))

    # Iconic Glashütte S-Curved Swan-Neck Micrometer Regulator Spring ANCHORED SOLIDLY AT BOTH ENDS (`pruned = 0`!)
    # Base anchors on a full-depth stud block welded right onto the balance rim/bridge; tip welds into central chaton!
    p_stud = [cx + swan_side * (r_bal - 1.1) * XC, cy - 5.2]
    sw_c = sp.cubic_bezier_2d(
        p_stud,
        [cx + swan_side * (r_bal + 3.8) * XC, cy + 7.2],
        [cx - swan_side * 1.5 * XC,           cy + r_bal + 0.8],
        [cx,                                  cy + 1.2],
        n=32,
    )
    parts.append(fp.sweep_openwork_bar(
        sw_c, half_w=1.35, height_z=z_top + 1.35, profile_kind="molded_tracery",
        z_bot=z_top - 1.60, cap_round_ends=True, name="swan_neck",
    ))
    # Full-depth anchored regulator stud screw block locking `p_stud` into the rim (`0` floating droplets ever!)
    parts.append(corbeled_chaton_boss_flat(
        p_stud[0], p_stud[1], r_base=2.65, r_top=2.10, z_bot=z_bot, z_top=z_top + 1.65,
        slotted_screw=True, jewel_dome=False, name="swan_stud",
    ))
    parts.append(corbeled_chaton_boss_flat(cx, cy, r_base=3.75, r_top=3.05, z_bot=z_bot, z_top=z_top + 1.60, jewel_dome=True, name="bal_chaton"))
    return cp.batch_add(parts)


# ==============================================================================
# 7. TRUE 3D ANALYTICAL WORM-SCREW, CONICAL BEVEL GEAR & CROWN RING GEAR!
# ==============================================================================
def make_3d_worm_screw(
    z0: float,
    z1: float,
    r_root: float = 2.15,
    r_crest: float = 3.80,
    n_turns: float = 6.5,
    steps_per_turn: int = 52,
    segs_core: int = 40,
) -> mf.Manifold:
    """
    100% True 3D CNC-Turned Helical Brass Worm Gear (V12 R2 High-Res Upgrade!):
      - `steps_per_turn=52, segs_core=40` -> mirror-smooth metallic reflections, ZERO flat facets!
      - Smooth `0.45`-turn radial lead-in/lead-out thread tapers + turned brass thrust shoulder collars
        at `z0` & `z1` so threads NEVER chop off jaggedly in mid-air!
      - `>= 53-deg` self-supporting lower Acme flank (`oh <= 1.0%`)!
    """
    core = mf.Manifold.cylinder(z1 - z0 + 1.2, r_root, r_root, segs_core).translate([0, 0, z0 - 0.6])
    # Turned chamfered brass thrust collars flanking BOTH ends of the worm thread!
    c_bot = staff_kit.revolve_rz([(0, z0 - 2.6), (r_root, z0 - 2.6), (r_root + 1.1, z0 - 1.1), (r_root + 1.1, z0 + 0.1), (r_root, z0 + 0.5), (0, z0 + 0.5)], segs=segs_core)
    c_top = staff_kit.revolve_rz([(0, z1 - 0.5), (r_root, z1 - 0.5), (r_root + 1.1, z1 + 0.9), (r_root + 1.1, z1 + 2.1), (r_root, z1 + 2.8), (0, z1 + 2.8)], segs=segs_core)

    total_steps = int(n_turns * steps_per_turn) + 1
    pitch = (z1 - z0) / float(n_turns)
    ts = np.linspace(0.0, 1.0, total_steps)
    angs = 2.0 * math.pi * n_turns * ts
    zs = z0 + (z1 - z0) * ts

    dr_max = r_crest - r_root
    dz_flank = max(dr_max * 1.35, 0.34 * pitch)
    dz_top = max(0.32, 0.15 * pitch)
    # Smooth 0.45-turn lead-in/out envelope `env in [0.06, 1.0]`!
    t_fade = min(0.18, 0.45 / max(1.0, n_turns))
    rings = []
    for t, a, zc in zip(ts, angs, zs):
        env = 1.0
        if t < t_fade:
            env = 0.08 + 0.92 * math.sin(0.5 * math.pi * (t / t_fade))
        elif t > (1.0 - t_fade):
            env = 0.08 + 0.92 * math.sin(0.5 * math.pi * ((1.0 - t) / t_fade))
        rc = r_root + dr_max * env
        zf = dz_flank * (0.35 + 0.65 * env)
        zt = dz_top * (0.45 + 0.55 * env)
        prof_rz = [
            (r_root - 0.35, -zf - zt * 0.5),
            (rc,            -zt * 0.5),
            (rc,            +zt * 0.5),
            (r_root - 0.35, +zf + zt * 0.5),
        ]
        ca, sa = math.cos(a), math.sin(a)
        rings.append(np.array([[rr * ca, rr * sa, zc + dz] for (rr, dz) in prof_rz]))
    m_thread = cp.build_lofted_solid(rings, cap_ends=True, name="worm_thread")
    return core + c_bot + c_top + m_thread


def make_3d_vertical_worm_wheel(
    r_wheel: float = 6.2,
    n_teeth: int = 16,
    thick: float = 2.8,
    r_hub: float = 2.2,
    z_hub_extra: float = 1.1,
    helical_twist_rad: float = 0.28,
) -> mf.Manifold:
    """
    True 3D Vertical Helical-Slant Worm-Wheel lying in the XZ plane (axle along +Y) with:
      - `helical_twist_rad` slanted involute teeth matching the vertical worm's `~20°` lead angle!
      - Self-supporting `52°` diamond lightening apertures + `52°` V-keel teardrop hub (`0%` oh!)
    """
    mod = (2.0 * (r_wheel - 0.7)) / float(n_teeth)
    r_p = 0.5 * mod * n_teeth
    r_a = r_p + 0.84 * mod
    r_d = max(r_hub + 1.0, r_p - 1.02 * mod)
    pa = 2.0 * math.pi / float(n_teeth)
    ch = 0.42

    def wring(y_val: float, sh: float, ph_tw: float = 0.0) -> np.ndarray:
        pts = []
        ra = max(r_p + 0.08, r_a - sh)
        rp = max(r_d + 0.14, r_p - 0.4 * sh)
        rd = max(r_hub + 0.9, r_d - 0.3 * sh)
        for i in range(n_teeth):
            a0 = i * pa + ph_tw
            for ang, rr in [
                (a0 - 0.34 * pa, rd), (a0 - 0.25 * pa, rp),
                (a0 - 0.14 * pa, ra), (a0 + 0.14 * pa, ra),
                (a0 + 0.25 * pa, rp), (a0 + 0.34 * pa, rd),
            ]:
                pts.append([rr * math.cos(ang), y_val, rr * math.sin(ang)])
        return np.asarray(pts, dtype=np.float64)

    m_w = cp.build_lofted_solid([
        wring(-0.5 * thick, ch, -0.5 * helical_twist_rad),
        wring(-0.5 * thick + ch, 0.0, -0.35 * helical_twist_rad),
        wring(+0.5 * thick - ch, 0.0, +0.35 * helical_twist_rad),
        wring(+0.5 * thick, ch, +0.5 * helical_twist_rad),
    ], cap_ends=True, name="worm_wheel")
    # Pierce 4 self-supporting `52-deg` DIAMOND lightening cutouts (`0%` flat circular hole roofs!) + V-keel hub!
    cuts = []
    r_h_off = 0.5 * (r_hub + r_d - 1.0)
    r_dm = max(0.90, 0.28 * (r_d - r_hub))
    for i in range(4):
        a = math.radians(i * 90.0 + 45.0)
        cx_h, cz_h = r_h_off * math.cos(a), r_h_off * math.sin(a)
        dm_pts = [
            [cx_h, cz_h - r_dm * 1.25], [cx_h + r_dm, cz_h],
            [cx_h, cz_h + r_dm * 1.25], [cx_h - r_dm, cz_h],
        ]
        cuts.append(mf.Manifold.extrude(mf.CrossSection([dm_pts]), thick + 2.2, n_divisions=1).rotate([90, 0, 0]).translate([0.0, 0.5 * thick + 1.1, 0.0]))
    m_w = m_w - cp.batch_add(cuts)
    # 52-deg V-keel teardrop hub (zero flat horizontal cylinder underside!)
    ah_w = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    h_prof = [[r_hub * math.cos(a), r_hub * math.sin(a) - (0.95 * r_hub) * (max(0.0, -math.sin(a)) ** 2.2)] for a in ah_w]
    m_hub = mf.Manifold.extrude(mf.CrossSection([h_prof]), thick + 2.0 * z_hub_extra, n_divisions=1).rotate([90, 0, 0]).translate([0.0, 0.5 * thick + z_hub_extra, 0.0])
    return m_w + m_hub


def make_3d_conical_bevel_gear(
    z_base: float,
    h_cone: float = 5.6,
    r_pitch_large: float = 4.6,
    r_pitch_small: float = 2.5,
    n_teeth: int = 12,
    tooth_depth: float = 1.05,
    pointing_up: bool = True,
    phase_rad: float = 0.0,
) -> mf.Manifold:
    """
    True 3D Conical Miter/Bevel Gear (`50-deg` pitch cone, centered on Z axis):
      - When `pointing_up=False` (wide end at top, narrow end at bottom), the gear naturally flares
        outward at `>= 50 deg` -> **`0%` overhang** on FDM!
      - When `pointing_up=True`, includes a `52-deg` lower conical hub corbel underneath (`0%` overhang!).
    """
    pitch_a = 2.0 * math.pi / float(n_teeth)

    def bevel_ring(z_val: float, r_p: float, td: float) -> np.ndarray:
        r_a = r_p + 0.52 * td
        r_d = max(1.2, r_p - 0.55 * td)
        pts = []
        for i in range(n_teeth):
            a0 = phase_rad + i * pitch_a
            for ang, rr in [
                (a0 - 0.34 * pitch_a, r_d),
                (a0 - 0.22 * pitch_a, r_p),
                (a0 - 0.13 * pitch_a, r_a),
                (a0 + 0.13 * pitch_a, r_a),
                (a0 + 0.22 * pitch_a, r_p),
                (a0 + 0.34 * pitch_a, r_d),
            ]:
                pts.append([rr * math.cos(ang), rr * math.sin(ang), z_val])
        return np.asarray(pts, dtype=np.float64)

    if pointing_up:
        # Wide gear teeth at bottom (`z_base`) narrowing up to `z_base + h_cone`, plus `52-deg` lower corbel!
        h_corb = max(1.8, (r_pitch_large - r_pitch_small) * 1.15)
        rings = [
            bevel_ring(z_base - h_corb, r_pitch_small * 0.92, 0.12),
            bevel_ring(z_base,          r_pitch_large,        tooth_depth),
            bevel_ring(z_base + h_cone, r_pitch_small,        tooth_depth * 0.65),
        ]
    else:
        # Narrow end at bottom (`z_base`) flaring cleanly upward at `>= 50 deg` to wide teeth at top!
        rings = [
            bevel_ring(z_base,          r_pitch_small,        tooth_depth * 0.65),
            bevel_ring(z_base + h_cone, r_pitch_large,        tooth_depth),
            bevel_ring(z_base + h_cone + 0.65, r_pitch_large - 0.45, tooth_depth * 0.35),
        ]
    return cp.build_lofted_solid(rings, cap_ends=True, name="bevel_3d")


def make_3d_crown_ring_gear(
    z_mid: float,
    r_in: float = 24.4,
    r_out: float = 29.8,
    n_teeth: int = 42,
    tooth_h: float = 2.6,
    ring_h: float = 4.2,
    teeth_up: bool = True,
) -> mf.Manifold:
    """
    True 3D Horizontal 45-Deg Conical Bevel-Crown Ring Gear (V12 R2 Kinematic Upgrade!):
      - `segs=192` silky CNC revolved ring w/ `54-deg` self-supporting lower skirt (`0%` overhang!)
      - 45-deg outward-sloped bevel tooth crowns meshing orthogonally (`90-deg` pitch apex!) with
        the vertical drive-shaft conical bevel pinions!
    """
    h_sk = (r_out - r_in) * 1.38
    rz_ring = [
        (r_in, z_mid - 0.5 * ring_h - h_sk),
        (r_out, z_mid - 0.5 * ring_h),
        (r_out, z_mid + 0.5 * ring_h - 0.8),
        (r_out - 0.9, z_mid + 0.5 * ring_h + 0.2),
        (r_in, z_mid + 0.5 * ring_h + 1.2),
    ]
    parts = [staff_kit.revolve_rz(rz_ring, segs=192)]

    # 45-deg outward-sloped bevel-crown teeth (`inner crown higher than outer tip -> true bevel pitch cone!`)
    r_t_in = r_in + 0.65
    r_t_out = r_out - 0.15
    r_t_mid = 0.5 * (r_t_in + r_t_out)
    tang_pitch = (2.0 * math.pi * r_t_mid) / float(n_teeth)
    tw_b = tang_pitch * 0.44
    tw_t = tang_pitch * 0.22
    z_b_in = z_mid + 0.5 * ring_h + 0.45
    z_b_out = z_mid + 0.5 * ring_h - 0.75
    dir_z = +1.0 if teeth_up else -1.0

    tooth_proto = cp.build_lofted_solid([
        np.array([
            [r_t_in,  -0.5 * tw_b, z_b_in],
            [r_t_out, -0.5 * tw_b, z_b_out],
            [r_t_out, +0.5 * tw_b, z_b_out],
            [r_t_in,  +0.5 * tw_b, z_b_in],
        ]),
        np.array([
            [r_t_in + 0.25,  -0.5 * tw_t, z_b_in + dir_z * tooth_h],
            [r_t_out - 0.20, -0.5 * tw_t, z_b_out + dir_z * (tooth_h * 0.78)],
            [r_t_out - 0.20, +0.5 * tw_t, z_b_out + dir_z * (tooth_h * 0.78)],
            [r_t_in + 0.25,  +0.5 * tw_t, z_b_in + dir_z * tooth_h],
        ]),
    ], cap_ends=True, name="crown_tooth")
    for i in range(n_teeth):
        parts.append(tooth_proto.rotate([0, 0, i * (360.0 / float(n_teeth))]))
    return cp.batch_add(parts)


def make_3d_pillow_block_journal(
    r_shaft: float,
    z_mid: float,
    ang_deg: float,
    r_inner_anchor: float = 24.2,
    r_journal: float = 3.30,
) -> mf.Manifold:
    """
    True 3D Filleted Cast-Brass Bolted Pillow-Block Bearing Journal (V12 R2 CNC Upgrade!):
      - `55-deg` smooth rounded cast-brass saddle (ZERO crude 4-corner slab wedge!)
      - Split-cap horizontal parting groove, `36`-seg bearing sleeve, top brass oil-cup lubricator
        boss, and twin chamfered `52-deg`-corbeled hex bearing-cap bolts (`oh <= 1.2%`!)
    """
    dr = max(3.5, (r_shaft + 1.2) - r_inner_anchor)
    z_drop = dr * 1.42  # >= 54.8-deg guaranteed self-supporting corbel!

    # Clean compact cast-brass pillow-block collar (`ZERO` sharp triangular side-fins overhanging bevel pinions!)
    def rounded_rect_yz(r_back: float, r_front: float, hw: float, z_val: float, ch: float = 1.4) -> np.ndarray:
        pts = [[r_back, -hw, z_val]]
        for a in np.linspace(-0.5 * math.pi, 0.0, 6):
            pts.append([(r_front - ch) + ch * math.cos(a), -(hw - ch) + ch * math.sin(a), z_val])
        for a in np.linspace(0.0, +0.5 * math.pi, 6):
            pts.append([(r_front - ch) + ch * math.cos(a), +(hw - ch) + ch * math.sin(a), z_val])
        pts.append([r_back, +hw, z_val])
        return np.asarray(pts, dtype=np.float64)

    # Compact conical collar saddle cleanly seated inside the horizontal structural bearing ring!
    m_brk = cp.build_lofted_solid([
        rounded_rect_yz(r_inner_anchor, r_inner_anchor + 1.4, 4.4, z_mid - 2.4 - z_drop * 0.72, 0.8),
        rounded_rect_yz(r_inner_anchor, r_shaft + 0.6,        4.2, z_mid - 2.4, 1.8),
        rounded_rect_yz(r_inner_anchor, r_shaft + 0.6,        4.2, z_mid + 2.4, 1.8),
        rounded_rect_yz(r_inner_anchor, r_inner_anchor + 2.2, 3.6, z_mid + 4.4, 1.0),
    ], cap_ends=True, name="pblk_saddle")

    # Smooth 36-seg stepped conical bearing journal collar (`52°` smooth taper, crisp 0.8mm gap above bevels!)
    m_ring = staff_kit.revolve_rz([
        (0.0, z_mid - 5.2), (r_journal * 0.62, z_mid - 5.2),
        (r_journal, z_mid - 2.6), (r_journal, z_mid - 0.35),
        (r_journal - 0.35, z_mid - 0.15), (r_journal - 0.35, z_mid + 0.15),
        (r_journal, z_mid + 0.35), (r_journal, z_mid + 2.5),
        (r_journal * 0.78, z_mid + 3.3), (0.0, z_mid + 3.3),
    ], segs=36).translate([r_shaft, 0.0, 0.0])

    m_oil = mf.Manifold.cylinder(1.5, 0.72, 0.95, 16).translate([r_shaft - 0.35, 0.0, z_mid + 2.8])
    bolts = []
    for sy in (-1.0, +1.0):
        b_pad = mf.Manifold.cylinder(1.6, 1.15, 0.98, 6).rotate([0, 90, 0]).translate([r_shaft + 0.15, sy * 3.15, z_mid])
        b_sk = mf.Manifold.cylinder(1.5, 0.4, 1.05, 6).translate([r_shaft + 0.90, sy * 3.15, z_mid - 2.1])
        bolts.append(b_pad + b_sk)
    return (m_brk + m_ring + m_oil + cp.batch_add(bolts)).rotate([0, 0, ang_deg])


# ==============================================================================
# 8. AUTHENTIC 3-STEP BREGUET COIN-EDGE & HOROLOGICAL WATCH-CASE COLLARS!
# ==============================================================================
def make_breguet_coin_edge_collars(style: str = "breguet_coin", segs: int = 192) -> mf.Manifold:
    """
    Authentic Museum Watch-Case End Collars (`Z = 0..23` & `227..250`, dead-flat `Z=0` seat, `oh <= 2%`):
      - `"breguet_coin"`: 3-step CNC lathe-stepped Breguet watch bezel + 60 crisp coin-edge vertical flutes + 12 slotted watch screws!
      - `"cathedral_roman"`: Stepped Prague Orloj gothic architectural crown collar w/ 24 crisp Roman-index notches!
      - `"transmission_flange"`: Heavy machined horology-dynamo 12-bolt flange collar w/ recessed oil-cup bosses!
    """
    r0, sc, r_in = 26.80, 0.88, 22.80
    if style == "breguet_coin":
        yz = [
            (0.0, 2.25), (1.2, 3.35), (2.8, 4.95), (4.6, 4.95), (5.3, 4.20),
            (6.5, 4.20), (7.1, 4.75), (8.1, 4.75), (8.8, 3.90),
            (14.4, 3.90), (15.1, 4.75), (16.1, 4.75), (16.7, 4.20),
            (17.9, 4.20), (18.6, 5.00), (20.3, 5.00), (21.8, 3.65), (23.0, 2.35),
        ]
    elif style == "cathedral_roman":
        yz = [
            (0.0, 2.25), (1.2, 3.30), (2.8, 4.85), (5.4, 4.85), (6.4, 3.85),
            (15.2, 3.85), (16.4, 4.95), (19.6, 4.95), (21.4, 3.60), (23.0, 2.35),
        ]
    elif style == "tachymeter_bezel":
        yz = [
            (0.0, 2.25), (1.2, 3.35), (2.8, 4.70), (5.2, 4.70), (6.0, 3.90),
            (7.4, 4.95), (15.0, 4.95), (16.4, 3.90), (17.2, 4.75), (19.8, 4.75), (21.5, 3.60), (23.0, 2.35),
        ]
    else:  # transmission_flange
        yz = [
            (0.0, 2.30), (1.2, 3.35), (2.8, 5.05), (6.0, 5.05), (7.2, 3.70),
            (14.8, 3.70), (16.2, 5.05), (19.8, 5.05), (21.5, 3.65), (23.0, 2.40),
        ]

    bot_rz = [(r_in, 0.0)] + [(r0 + zv * sc, yv) for (yv, zv) in yz] + [(r_in, 23.0)]
    top_outer = [(r0 + zv * sc, SHAFT_H - yv) for (yv, zv) in reversed(yz)]
    top_rz = [(r_in, SHAFT_H - 25.5), (25.40, SHAFT_H - 25.5)] + top_outer + [(r_in, SHAFT_H)]
    base = staff_kit.revolve_rz(bot_rz, segs=segs) + staff_kit.revolve_rz(top_rz, segs=segs)

    adds = [base]
    cuts = []
    if style == "breguet_coin":
        # Reusable 55-deg double-tapered Breguet coin-edge flute (`0%` flat cylinder end overhang!)
        fl_proto = (
            mf.Manifold.cylinder(0.85, 0.14, 0.58, 10).translate([30.20, 0.0, -3.35])
            + mf.Manifold.cylinder(5.00, 0.58, 0.58, 10).translate([30.20, 0.0, -2.50])
            + mf.Manifold.cylinder(0.85, 0.58, 0.14, 10).translate([30.20, 0.0, +2.50])
        )
        for z_b in (11.6, SHAFT_H - 11.6):
            for j in range(60):
                if j % 5 == 0:
                    continue
                adds.append(fl_proto.translate([0.0, 0.0, z_b]).rotate([0, 0, j * 6.0]))
            for k in range(12):
                ang = k * 30.0
                adds.append(mf.Manifold.cylinder(1.5, 1.95, 1.75, 20).rotate([0, 90, 0]).translate([29.75, 0.0, z_b]).rotate([0, 0, ang]))
                cuts.append(mf.Manifold.cube([2.4, 0.52, 2.7], center=True).rotate([45, 0, 0]).translate([31.20, 0.0, z_b]).rotate([0, 0, ang]))
    elif style == "cathedral_roman":
        # True UPRIGHT LEFT-TO-RIGHT Raised `54-deg`-Beveled Roman Numeral Frieze (`XII, I, II, ..., XI`!)
        # Exact right-hand camera projection from `+X` looking inward:
        # `forward = (-1,0,0), up = (0,0,+1) => camera_right = forward x up = (0,+1,0) = +Y`!
        # Therefore `y3 = +yv` puts char 0 at LEFT (`-Y`) & char N at RIGHT (`+Y`) -> `VII`, `VIII`, `IX` read strictly L->R!
        # And `rotate([alpha,0,0])` maps `(0,0,+1) -> (0, -sin(alpha), cos(alpha))`, so `alpha = -atan2(dy3, dz3)` keeps `V` 100% UPRIGHT!
        def stroke_3d(yv0: float, z0_t: float, yv1: float, z1_t: float, z_ctr: float, ang_deg: float) -> mf.Manifold:
            if z1_t < z0_t:
                yv0, z0_t, yv1, z1_t = yv1, z1_t, yv0, z0_t
            y3_0, y3_1 = +yv0, +yv1
            dy3, dz3 = y3_1 - y3_0, z1_t - z0_t
            ln = math.hypot(dy3, dz3)
            alpha = -math.degrees(math.atan2(dy3, dz3))
            cy, cz = 0.5 * (y3_0 + y3_1), z_ctr + 0.5 * (z0_t + z1_t)
            bar = mf.Manifold.cylinder(ln, 0.42, 0.42, 6).translate([0, 0, -0.5 * ln]).rotate([alpha, 0, 0]).translate([30.45, cy, cz])
            return bar.rotate([0, 0, ang_deg])

        roman_glyphs = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
        for z_b in (10.8, SHAFT_H - 10.8):
            for k, gl in enumerate(roman_glyphs):
                ang = k * 30.0
                w_ch = 1.78
                x_off0 = -0.5 * (len(gl) - 1) * w_ch
                for ci, ch in enumerate(gl):
                    yc = x_off0 + ci * w_ch
                    if ch == "I":
                        adds.append(stroke_3d(yc, -2.55, yc, +2.55, z_b, ang))
                    elif ch == "V":
                        adds.append(stroke_3d(yc - 0.80, +2.55, yc, -2.55, z_b, ang))
                        adds.append(stroke_3d(yc + 0.80, +2.55, yc, -2.55, z_b, ang))
                    elif ch == "X":
                        adds.append(stroke_3d(yc - 0.80, -2.55, yc + 0.80, +2.55, z_b, ang))
                        adds.append(stroke_3d(yc + 0.80, -2.55, yc - 0.80, +2.55, z_b, ang))
    elif style == "tachymeter_bezel":
        # 3-Step Machined Swiss Watch-Case Bezel Collar w/ 72 crisp vertical coin-edge flutes (`0%` overhang, ZERO slanted ticks!)
        fl_ch = (
            mf.Manifold.cylinder(0.85, 0.14, 0.48, 10).translate([31.05, 0.0, -3.55])
            + mf.Manifold.cylinder(5.40, 0.48, 0.48, 10).translate([31.05, 0.0, -2.70])
            + mf.Manifold.cylinder(0.85, 0.48, 0.14, 10).translate([31.05, 0.0, +2.70])
        )
        for z_b in (11.2, SHAFT_H - 11.2):
            for j in range(72):
                adds.append(fl_ch.translate([0.0, 0.0, z_b]).rotate([0, 0, j * 5.0]))
    else:
        # 2-Tier Stepped Industrial Transmission Bolted Flange Collars w/ Hex Socket-Head Bolt Reliefs!
        for z_b in (11.0, SHAFT_H - 11.0):
            for k in range(12):
                ang = k * 30.0
                b_b = mf.Manifold.cylinder(2.3, 2.25, 2.05, 16).rotate([0, 90, 0])
                b_sk = mf.Manifold.cylinder(2.0, 0.6, 1.95, 16).translate([1.15, 0.0, -3.1])
                adds.append((b_b + b_sk).translate([29.4, 0.0, z_b]).rotate([0, 0, ang]))
                # Crisp recessed hex socket inside every industrial flange cap-screw!
                cuts.append(mf.Manifold.cylinder(1.4, 1.15, 1.15, 6).rotate([0, 90, 0]).translate([30.8, 0.0, z_b]).rotate([0, 0, ang]))

    m_out = cp.batch_add(adds)
    return (m_out - cp.batch_add(cuts)) if cuts else m_out


# ==============================================================================
# 9. MULTI-BODY CLOCKWORK QA GATE (`isl = 1..4+`, ALL PAIRWISE `coll == 0.0000`!)
# ==============================================================================
def finalize_and_qa_clockwork_shaft(
    m_stator_raw: mf.Manifold,
    out_stl: Path,
    title: str,
    cutter: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    m_rotors_raw: list[mf.Manifold] | None = None,
    max_grip_od: float = 66.5,
    idx: int = 1,
    engine_tag: str = "CK-1",
    round_tag: str = "R1",
) -> dict:
    """
    Finalizes ANY static (`isl=1`) OR multi-ring Print-in-Place (`isl=2..4+`) clockwork shaft:
      - Subtracts exact `MW_42` bore + sockets + keyways + trims strictly to `Z in [0, 250.0]`
      - Prunes dust droplets (`< 1.0 mm³`) cleanly per body & tracks exact `pruned_count`!
      - Verifies ALL pairwise PIP clearances (`stator vs rotor_i` AND `rotor_i vs rotor_j` == `0.0000 mm³`)
      - Verifies `0.0000 mm³` collision across ALL 5 live `MW_42` cores/connectors
      - Measures overhang % (`nz < -cos(48 deg)`), light openness %, min cross-section, OD, H, tris!
    """
    ts = time.perf_counter()
    clip = mf.Manifold.cylinder(SHAFT_H, 60.0, 60.0, 128)
    m_st = (m_stator_raw - cutter) ^ clip

    pruned_total = 0
    comps_s = m_st.decompose()
    if len(comps_s) > 1:
        vols_s = [(c.volume(), c) for c in comps_s]
        vols_s.sort(key=lambda t: t[0], reverse=True)
        m_st = vols_s[0][1]
        pruned_total += len(comps_s) - 1
        print(f"    [clean] pruned {len(comps_s) - 1} disconnected droplet(s) from stator of {out_stl.name}")

    rotors_clean: list[mf.Manifold] = []
    if m_rotors_raw:
        for ri, mr_raw in enumerate(m_rotors_raw):
            mr = (mr_raw - cutter) ^ clip
            comps_r = mr.decompose()
            if len(comps_r) > 1:
                vols_r = [(c.volume(), c) for c in comps_r]
                vols_r.sort(key=lambda t: t[0], reverse=True)
                mr = vols_r[0][1]
                pruned_total += len(comps_r) - 1
                print(f"    [clean] pruned {len(comps_r) - 1} droplet(s) from rotor #{ri+1} of {out_stl.name}")
            rotors_clean.append(mr)

    # Check ALL pairwise PIP collision volumes (stator vs every rotor + rotor_i vs rotor_j!)
    pip_coll_mm3 = 0.0
    if rotors_clean:
        all_bodies = [m_st] + rotors_clean
        for i in range(len(all_bodies)):
            for j in range(i + 1, len(all_bodies)):
                pip_coll_mm3 += float((all_bodies[i] ^ all_bodies[j]).volume())
        pip_coll_mm3 = round(pip_coll_mm3, 4)
        m_final = cp.batch_add(all_bodies)
        expected_isl = len(all_bodies)
    else:
        m_final = m_st
        expected_isl = 1

    out_stl.parent.mkdir(parents=True, exist_ok=True)
    qa.write_binary_stl(m_final, out_stl, header_text=f"@cosplaydad3d V12 Clockwork {round_tag} {title}")
    tm_isl = v7r1.scrub_zero_volume_dust_flecks(out_stl, expected_isl)
    rep = v4.msu.audit_stl_watertight(out_stl)
    if not rep["is_closed_manifold"]:
        try:
            rep = v4.seal_if_needed(out_stl)
            tm_isl = v7r1.scrub_zero_volume_dust_flecks(out_stl, expected_isl)
        except Exception:
            qa.write_binary_stl(m_final, out_stl, header_text=f"@cosplaydad3d V12 Clockwork {round_tag} {title}")
            tm_isl = v7r1.scrub_zero_volume_dust_flecks(out_stl, expected_isl)
            rep = v4.msu.audit_stl_watertight(out_stl)

    try:
        m_final_chk = wrap3.load_stl_as_manifold(out_stl)
    except Exception:
        m_final_chk = m_final
    mf_isl = len(m_final_chk.decompose())
    colls = {k: round(max(0.0, float((m_final_chk ^ s).volume())), 4) for k, s in coll_solids.items()}

    struct = v4.measure_structural_and_light_metrics(out_stl)
    tm_sh = trimesh.load(str(out_stl), force="mesh", process=False)
    bb = tm_sh.bounds[1] - tm_sh.bounds[0]
    od_mm = round(float(max(bb[0], bb[1])), 2)
    h_mm = round(float(bb[2]), 2)
    h_ok = abs(h_mm - SHAFT_H) <= 0.55
    grip_ok = (od_mm <= max_grip_od)
    pla_g = round(m_final_chk.volume() * 0.00124, 1)

    fn = tm_sh.face_normals
    fa = tm_sh.area_faces
    fc_z = tm_sh.triangles_center[:, 2]
    non_bed = fc_z > 0.45
    oh_mask = non_bed & (fn[:, 2] < -math.cos(math.radians(48.0)))
    oh_pct = round(100.0 * float(fa[oh_mask].sum()) / max(1e-6, float(fa[non_bed].sum())), 1)

    ok = (
        rep["is_closed_manifold"]
        and grip_ok
        and h_ok
        and (mf_isl == expected_isl)
        and (tm_isl == expected_isl)
        and (pip_coll_mm3 == 0.0)
        and (int(rep["triangles"]) <= 500000)
        and all(v == 0.0 for v in colls.values())
    )
    pip_str = f" pip_coll={pip_coll_mm3:.4f}" if rotors_clean else ""
    print(
        f"  [{'PASS' if ok else 'FAIL'}] {out_stl.name:44s} | {rep['triangles']:>7,} tris | "
        f"OD {od_mm:5.2f}({'OK' if grip_ok else 'WIDE'}) H={h_mm:5.1f}({'OK' if h_ok else 'SHORT!'}) | {pla_g:5.1f}g | "
        f"open={rep['open_edges']} nm={rep['nonmanifold_edges']} isl={mf_isl}/{tm_isl}{pip_str} | "
        f"min_x={struct['min_xsec_mm2']:5.1f} open%={struct['geo_open_light_pct']:4.1f} oh={oh_pct:4.1f}% prn={pruned_total} | "
        f"coll={list(colls.values())} | {time.perf_counter()-ts:.1f}s"
    )
    return {
        "idx": idx, "engine": engine_tag, "round": round_tag, "slug": out_stl.name, "title": title,
        "tris": int(rep["triangles"]), "od_mm": od_mm, "max_grip_od": max_grip_od, "grip_safe": grip_ok,
        "h_mm": h_mm, "h_ok": h_ok, "pla_g": pla_g, "oh_pct": oh_pct, "pip_coll_mm3": pip_coll_mm3,
        "pruned_droplets": pruned_total,
        "watertight": rep, "mf_islands": mf_isl, "tm_islands": tm_isl, "expected_islands": expected_isl,
        "collisions_mm3": colls, "structural_and_light": struct, "ok": ok,
    }
