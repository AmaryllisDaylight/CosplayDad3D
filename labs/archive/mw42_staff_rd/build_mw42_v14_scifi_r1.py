#!/usr/bin/env python3
"""
V14 SCI-FI MECHA & CYBERPUNK ENERGY CORE LAB — ROUND 1 (6 ZERO-CLONE HARD-SURFACE ENGINES!)
===========================================================================================
Built directly from Critics A & B's Pre-R1 5-Bullet CAD Anatomy Blueprints (Golden Law #25):
  1. `V14_01` (SF-1): Aegis Multi-Panel Gundam/Mecha Chamfered Armor Shroud (`OD <= 66.5 mm`)
  2. `V14_02` (SF-2): Overclock Triple-Ring Working PIP Reactor Cryptex (`isl=4/4`, `pip_coll=0.0000`, `OD <= 69.5 mm`)
  3. `V14_03` (SF-3): Cryo-Sink 48°-Upward Radial Heatsink Fin Core & 4 Diamond-Knurled Coolant Conduits (`OD <= 66.5 mm`)
  4. `V14_04` (SF-4): Synapse Cyberpunk Twin-Conduit S-Wave Corrugated Cable Harness & Exoskeleton (`OD <= 66.5 mm`)
  5. `V14_05` (SF-5): Hyperion Point-Top Elongated Hex Plasma Matrix & 4 Segmented Railgun Coils (`OD <= 66.5 mm`)
  6. `V14_06` (SF-6): Valkyrie 4-Spine Pocket-Milled Orbital Exo-Truss & 64 Dual-Angle `^`-Chevron Louvers (`OD <= 66.5 mm`)
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPTS_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import clockwork_horology_lib as ck
import filigree_primitives_lib as fp
import norse_knotwork_lib as nk
import path_config
import scifi_mecha_lib as sml
import steampunk_clockwork_lib as sp

TILE_W = sml.TILE_W      # 160.0 mm
TILE_H = sml.TILE_H      # 206.0 mm
SHAFT_H = sml.SHAFT_H    # 250.0 mm
XC = sml.XC              # 0.89036


def _wrap_flat_seam_safe(
    m_flat: mf.Manifold,
    n_bays: int,
    r_base: float = 26.80,
    scale_z: float = 0.88,
    max_edge: float = 1.60,
    rot_after_deg: float | None = None,
    y0_src: float = 0.0,
    y1_src: float = TILE_H,
    z0_dst: float = 22.0,
    z1_dst: float = 228.0,
    lift: float = 3.40,
) -> mf.Manifold:
    """Wraps a flat-tile relief (`x in [0,160]`) onto `[z0_dst, z1_dst]` safely preserving `z_bot = -3.1` bore reach."""
    m_wrap = wrap3.wrap_periodic_360(
        m_flat.translate([0.0, 0.0, lift]),
        y0_src=y0_src, y1_src=y1_src, z0_dst=z0_dst, z1_dst=z1_dst,
        r_zero=r_base - lift * scale_z, z_scale=scale_z, max_edge=max_edge, flip_y=False,
    )
    rot_deg = (-180.0 / float(n_bays)) if rot_after_deg is None else rot_after_deg
    return m_wrap.rotate([0.0, 0.0, rot_deg]) if abs(rot_deg) > 1e-6 else m_wrap


# ==============================================================================
# V14_01 R1 (SF-1): AEGIS MULTI-PANEL GUNDAM/MECHA CHAMFERED ARMOR SHROUD!
# ==============================================================================
def build_v14_01_aegis_mecha_r1() -> mf.Manifold:
    """
    Critic A Pre-R1 Blueprint:
      - Castellated 8-lug end collars (`Z=0..24, 226..250`, `OD 65.4 mm`) w/ recessed micro-rib bays & `45°` shadow neck
      - `N=4` rotational symmetry across 3 interlocked vertical tiers (`Z=24..95, 95..160, 160..226`)
      - Proud chamfered Gundam L/Z armor plates (`r_top = 33.0 mm`) w/ continuous `1.4 mm` 45° V-groove panel seams
      - Alternating hero hex-trapezoid plasma windows (`54°` roofs) & 48°-tilted diagonal gill-louver banks + M3 hex bolts!
    """
    r_in = 22.80
    # 1. Castellated Mecha End Collars (`Z=0..24` & `226..250`, 45° shadow neck groove!)
    yz_bot = [
        (0.0, 29.3), (1.4, 30.7), (2.8, 32.1), (4.0, 32.1), (4.6, 31.3),
        (13.6, 31.3), (14.4, 32.1), (15.0, 31.3), (16.4, 29.8), (17.8, 29.8),
        (19.2, 31.3), (22.6, 31.3), (24.0, 29.2),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 24.0)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 24.0)] + top_outer + [(r_in, SHAFT_H)]
    collar_parts = [staff_kit.revolve_rz(bot_rz, segs=180), staff_kit.revolve_rz(top_rz, segs=180)]

    # 8 raised castellated armor lugs + recessed vertical micro-rib bays between lugs
    for z_c in (9.1, SHAFT_H - 9.1):
        for k in range(8):
            ang = k * 45.0
            # Chunky chamfered armor lug (`r=31.0 -> 32.25`, 45° top/bottom bevels!)
            lug = cp.build_lofted_solid([
                np.array([[29.5, -5.8, z_c - 5.2], [31.2, -5.0, z_c - 5.2], [31.2, +5.0, z_c - 5.2], [29.5, +5.8, z_c - 5.2]]),
                np.array([[29.5, -6.2, z_c - 4.0], [32.25, -5.2, z_c - 4.0], [32.25, +5.2, z_c - 4.0], [29.5, +6.2, z_c - 4.0]]),
                np.array([[29.5, -6.2, z_c + 4.0], [32.25, -5.2, z_c + 4.0], [32.25, +5.2, z_c + 4.0], [29.5, +6.2, z_c + 4.0]]),
                np.array([[29.5, -5.8, z_c + 5.2], [31.2, -5.0, z_c + 5.2], [31.2, +5.0, z_c + 5.2], [29.5, +5.8, z_c + 5.2]]),
            ], cap_ends=True, name="aegis_lug").rotate([0, 0, ang])
            collar_parts.append(lug)
            collar_parts.append(sml.make_countersunk_hex_bolt_3d(z_c, ang, r_surf=32.05, r_head=1.80, h_proud=0.50))
            # 4 fine micro-ribs in recessed bay at `ang + 22.5°`
            for dj in (-9.0, -3.0, +3.0, +9.0):
                rib = mf.Manifold.cube([1.6, 0.95, 7.6], center=True).translate([31.55, 0.0, z_c]).rotate([0, 0, ang + 22.5 + dj])
                collar_parts.append(rib)

    # 2. Flat-Wrapped 4-Bay Multi-Panel Mecha Shroud (`bay_w = 40.0`, shifted to `xc = 20, 60, 100, 140`!)
    # Base solid backing shroud slab (`z = -3.1 .. 3.4` -> `r = 24.07 .. 29.79`) that we carve windows through!
    shroud_slab = mf.Manifold.cube([TILE_W, TILE_H + 2.0, 6.5], center=False).translate([0.0, -1.0, -3.1])
    win_cuts: list[mf.Manifold] = []
    plate_adds: list[mf.Manifold] = []
    bolt_adds: list[mf.Manifold] = []
    bay_w = TILE_W / 4.0  # 40.0 mm

    for k in range(4):
        xc = (k + 0.5) * bay_w
        # --- TIER 1 (Lower `y=4..68`) & TIER 3 (Upper `y=138..202`): Hero Beveled Hex-Trapezoid Windows + Interlocking Armor Plates ---
        for yc_w in (36.0, 170.0):
            # Hero elongated polygonal/hex plasma window (`w = 19.6`, `h = 44.0`, `54°` chevron top/bottom roofs, `45°` bevel!)
            def _hex_w(wx: float, hy: float, zv: float) -> np.ndarray:
                return np.array([
                    [xc,           yc_w - hy,         zv],
                    [xc + wx * XC, yc_w - hy * 0.48,  zv],
                    [xc + wx * XC, yc_w + hy * 0.48,  zv],
                    [xc,           yc_w + hy,         zv],
                    [xc - wx * XC, yc_w + hy * 0.48,  zv],
                    [xc - wx * XC, yc_w - hy * 0.48,  zv],
                ])
            win_cuts.append(cp.build_lofted_solid([
                _hex_w(9.6, 22.0, -3.6),
                _hex_w(9.6, 22.0, 2.3),
                _hex_w(11.0, 23.6, 4.2),
                _hex_w(11.0, 23.6, 8.2),
            ], cap_ends=True, name="aegis_hex_w"))

            # Proud flanking L-shaped Gundam chamfered armor plates left & right of each hero window!
            for sx in (-1.0, +1.0):
                # Outer bevel cheek plate straddling the bay pier (`x` from window edge toward pier edge)
                x0 = xc + sx * 10.6 * XC
                x1 = xc + sx * 19.2 * XC
                x_lo, x_hi = min(x0, x1), max(x0, x1)
                poly = [
                    [x_lo, yc_w - 26.5], [x_hi, yc_w - 29.5],
                    [x_hi, yc_w + 29.5], [x_lo, yc_w + 26.5],
                    [x_lo + sx * 2.4 * XC if sx < 0 else x_lo, yc_w + 10.5],
                ]
                # Keep clean convex/simple 6-pt trapezoid armor panel!
                poly_c = [
                    [x_lo, yc_w - 25.0], [x_hi, yc_w - 28.5],
                    [x_hi, yc_w + 28.5], [x_lo, yc_w + 25.0],
                ]
                seams = [
                    ([x_lo - 0.5, yc_w - 8.0], [x_hi + 0.5, yc_w - 4.0]),
                    ([x_lo - 0.5, yc_w + 8.0], [x_hi + 0.5, yc_w + 4.0]),
                ]
                plate_adds.append(sml.make_chamfered_armor_plate_flat(
                    poly_c, z_bot=1.8, z_top=6.45, bevel_in=1.25, bevel_h=1.15,
                    corbel_y=1.1, panel_seams=seams, seam_w=0.95, seam_d=1.00, name="aegis_side_pl",
                ))
                # Gusset corner hex bolts
                bx = 0.5 * (x_lo + x_hi)
                for by in (yc_w - 19.0, yc_w + 19.0):
                    bolt_adds.append(sml.make_countersunk_hex_bolt_flat(bx, by, r_boss=1.80, z_bot=4.8, z_top=6.65))

        # --- TIER 2 (Mid-Section `y=68..138`): Armored Center Shield Plate + Dual Diagonal 48° Gill-Louver Vent Banks! ---
        # Diagonal tactical gill-louver banks (`4` parallel through-slots tilted `48°` from horizontal, lower & upper sub-banks!)
        for bank_sign, yc_b in ((-1.0, 84.0), (+1.0, 122.0)):
            for si in range(3):
                # 3 crisp parallel `48°` gill slots per bank, mirrored cleanly!
                x_off = (si - 1.0) * 6.8 * XC
                dx_s = 11.2 * XC
                dy_s = bank_sign * 12.6
                # Build 45°-beveled angled slot cutter (`width = 3.2 mm`)
                ang_s = math.degrees(math.atan2(dy_s, dx_s))
                ln_s = math.hypot(dx_s, dy_s)
                slot_c = (
                    mf.Manifold.cube([ln_s, 3.25, 11.0], center=True)
                    .rotate([0, 0, ang_s])
                    .translate([xc + x_off, yc_b, 2.5])
                )
                slot_bev = (
                    mf.Manifold.cube([ln_s + 1.4, 4.95, 4.5], center=True)
                    .rotate([0, 0, ang_s])
                    .translate([xc + x_off, yc_b, 5.8])
                )
                win_cuts.append(slot_c + slot_bev)

        # Proud Center Equatorial Gundam Interlock Chevron Armor Band (`y=95..111`, spanning cleanly between gill banks!)
        eq_poly = [
            [xc - 18.8 * XC, 97.0], [xc, 91.5], [xc + 18.8 * XC, 97.0],
            [xc + 18.8 * XC, 109.0], [xc, 114.5], [xc - 18.8 * XC, 109.0],
        ]
        eq_seams = [
            ([xc - 18.0 * XC, 103.0], [xc - 6.0 * XC, 103.0]),
            ([xc + 6.0 * XC, 103.0],  [xc + 18.0 * XC, 103.0]),
        ]
        plate_adds.append(sml.make_chamfered_armor_plate_flat(
            eq_poly, z_bot=1.8, z_top=6.55, bevel_in=1.35, bevel_h=1.20,
            corbel_y=1.2, panel_seams=eq_seams, seam_w=1.0, seam_d=1.00, name="aegis_eq_pl",
        ))
        bolt_adds.append(sml.make_countersunk_hex_bolt_flat(xc - 11.5 * XC, 103.0, r_boss=1.90, z_bot=4.8, z_top=6.70))
        bolt_adds.append(sml.make_countersunk_hex_bolt_flat(xc + 11.5 * XC, 103.0, r_boss=1.90, z_bot=4.8, z_top=6.70))

        # Horizontal chamfered tie-ribs separating Tier 1/2 (`y=66`) & Tier 2/3 (`y=140`) w/ crisp center V-seam!
        for y_tie in (66.0, 140.0):
            tie_poly = [
                [xc - 18.6 * XC, y_tie - 4.2], [xc + 18.6 * XC, y_tie - 4.2],
                [xc + 18.6 * XC, y_tie + 4.2], [xc - 18.6 * XC, y_tie + 4.2],
            ]
            plate_adds.append(sml.make_chamfered_armor_plate_flat(
                tie_poly, z_bot=1.8, z_top=6.60, bevel_in=1.10, bevel_h=1.10,
                corbel_y=1.35, panel_seams=[([xc - 18.0 * XC, y_tie], [xc + 18.0 * XC, y_tie])],
                seam_w=0.85, seam_d=0.95, name="aegis_tie",
            ))

    # Build flat body = (shroud_slab + proud armor plates + bolts) - through-window cuts!
    m_flat = (cp.batch_add([shroud_slab] + plate_adds + bolt_adds) - cp.batch_add(win_cuts))
    # Wrap cleanly & rotate `-45°` so bay center `k=2` (`xc=100 -> 225°` or `k=3` `315° -> 270°`) sits DEAD FRONT at `270°`!
    m_wrapped = _wrap_flat_seam_safe(m_flat, n_bays=4, r_base=26.80, scale_z=0.88, max_edge=1.60, rot_after_deg=-45.0)
    return cp.batch_add(collar_parts + [m_wrapped])


# ==============================================================================
# V14_02 R1 (SF-2): OVERCLOCK TRIPLE-RING WORKING PIP REACTOR CRYPTEX (`isl=4/4`)!
# ==============================================================================
def build_v14_02_overclock_pip_r1() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Critic A Pre-R1 Blueprint (`isl = 4/4`, `pip_coll = 0.0000 mm^3`, `OD <= 69.5 mm`!):
      - Machined cylindrical end drums (`Z=0..30` & `220..250`, `OD=64.8 mm`) w/ twin lathe V-grooves & 6 hex bolts
      - Monolithic inner core spine w/ `45°` captive double-cone thrust raceways & 12 extra-wide hidden light windows
      - 3 independent captive PIP reactor rings (`Z_mid = 64.0, 125.0, 186.0`, `h = 54.0 mm`), each featuring:
        * Top & bottom `7.2 mm` tall TRUE `45°` DIAGONAL-KNURLED grip bands (`72` sharp diagonal ridges, `OD=69.1 mm`)
        * Stepped shoulder rings w/ `12` rectangular index ticks
        * `6` pairs of wide `52°`-tilted pointed-stadium plasma slots (`45°` outer bevel!) + `2.6 mm` parallel slash vents!
    """
    drum_centers = (64.0, 125.0, 186.0)
    drum_h = 54.0
    r_in = 22.80

    # 1. INNER STATOR WITH MACHINED END DRUMS + `45°` DOUBLE-CONE CAPTIVE RACEWAYS + 12 WIDE LIGHT WINDOWS!
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (29.4, 0.0), (32.2, 2.8), (32.2, 6.2), (31.0, 7.4), (32.2, 8.6),
        (32.2, 21.4), (31.0, 22.6), (32.2, 23.8), (32.2, 29.8),
        (30.4, 31.6), (29.85, 32.6), (27.30, 35.4),
    ]
    for di, zc in enumerate(drum_centers):
        zb = zc - 0.5 * drum_h
        zt = zc + 0.5 * drum_h
        if di > 0:
            z_div = 0.5 * (drum_centers[di - 1] + zc)  # 94.5, 155.5
            st_rz.extend([
                (27.30, z_div - 3.1), (29.85, z_div - 0.55), (29.85, z_div + 0.55), (27.30, z_div + 3.1),
            ])
        st_rz.extend([(27.30, zb + 2.6), (27.30, zt - 2.6)])

    st_rz.extend([
        (27.30, SHAFT_H - 35.4), (29.85, SHAFT_H - 32.6), (30.4, SHAFT_H - 31.6),
        (32.2, SHAFT_H - 29.8), (32.2, SHAFT_H - 23.8), (31.0, SHAFT_H - 22.6), (32.2, SHAFT_H - 21.4),
        (32.2, SHAFT_H - 8.6), (31.0, SHAFT_H - 7.4), (32.2, SHAFT_H - 6.2), (32.2, SHAFT_H - 2.8),
        (29.4, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=180)

    # Extra-wide diagonal-aligned hidden inner stator windows (`12` around -> `~62%` open behind all 3 spinning rings!)
    st_cuts = []
    ts_a = np.linspace(0.0, math.pi, 18)
    st_w_pts = [[5.55 * (math.sin(t) ** 0.68), -22.2 + 44.4 * (t / math.pi)] for t in ts_a]
    st_w_pts += [[-5.55 * (math.sin(t) ** 0.68), -22.2 + 44.4 * (t / math.pi)] for t in reversed(ts_a[1:-1])]
    st_win_proto = (
        mf.Manifold.extrude(mf.CrossSection([st_w_pts]), 14.0, n_divisions=1)
        .rotate([90, 0, 0]).rotate([0, 0, 90]).translate([20.5, 0.0, 0.0])
    )
    for zc in drum_centers:
        for k in range(12):
            st_cuts.append(st_win_proto.translate([0.0, 0.0, zc]).rotate([0, 0, k * 30.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # 6 countersunk Allen hex bolts on both machined end drums (`Z=15.0` & `235.0`)
    st_adds = [m_st]
    for z_b in (15.0, SHAFT_H - 15.0):
        for k in range(6):
            st_adds.append(sml.make_countersunk_hex_bolt_3d(z_b, k * 60.0 + 30.0, r_surf=31.95, r_head=2.25, h_proud=0.95))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE PIP REACTOR RINGS (`isl = 4/4`, `pip_coll = 0.0000`!)
    # TRUE `45°` DIAGONAL-KNURLED GRIP BAND (`72` crisp `45°` helical teeth, `OD = 69.1 mm <= 69.5 mm`!)
    def _make_diag_knurl_ring(twist_sign: float = +1.0) -> mf.Manifold:
        n_t = 72
        h_k = 6.2
        # Twist a sharp chamfered tooth by `±45°` across `z in [-3.1, +3.1]` (`dy = twist_sign * z`)!
        z_lvls = [-3.1, -2.1, +2.1, +3.1]
        r_outs = [33.25, 34.55, 34.55, 33.25]
        w_ins = [1.18, 1.24, 1.24, 1.18]
        w_outs = [0.46, 0.22, 0.22, 0.46]
        slices = []
        for zv, ro, wi, wo in zip(z_lvls, r_outs, w_ins, w_outs):
            dy = twist_sign * zv * 0.88
            slices.append(np.array([
                [32.35, dy - wi, zv],
                [ro,    dy - wo, zv],
                [ro,    dy + wo, zv],
                [32.35, dy + wi, zv],
            ]))
        tooth = cp.build_lofted_solid(slices, cap_ends=True, name="diag_knurl")
        return cp.batch_add([tooth.rotate([0, 0, j * (360.0 / n_t)]) for j in range(n_t)])

    knurl_pos = _make_diag_knurl_ring(+1.0)
    knurl_neg = _make_diag_knurl_ring(-1.0)

    # Beveled wide `52°`-tilted pointed-stadium plasma slot (`8.0 mm` wide × `32.0 mm` long) + narrow `2.6 mm` parallel slash vent!
    ts_s = np.linspace(0.0, math.pi, 18)
    def _diag_stadium_ring(w_half: float, l_half: float, rx: float) -> np.ndarray:
        # Pointed tactical stadium profile rotated `38°` from vertical (`52°` from horizontal -> `0%` overhang!)
        ang = math.radians(36.0)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for sgn in (+1.0, -1.0):
            seq = ts_s if sgn > 0 else list(reversed(ts_s[1:-1]))
            for t in seq:
                u = sgn * w_half * (math.sin(t) ** 0.55)
                v = -l_half + 2.0 * l_half * (t / math.pi)
                y_r = u * ca - v * sa
                z_r = u * sa + v * ca
                pts.append([rx, y_r, z_r])
        return np.asarray(pts, dtype=np.float64)

    wide_slot_bev = cp.build_lofted_solid([
        _diag_stadium_ring(4.10, 17.5, 26.8),
        _diag_stadium_ring(4.10, 17.5, 31.85),
        _diag_stadium_ring(4.95, 18.5, 33.70),
    ], cap_ends=True, name="pip_wide_slot")

    slash_slot_bev = cp.build_lofted_solid([
        _diag_stadium_ring(1.38, 14.5, 26.8),
        _diag_stadium_ring(1.38, 14.5, 31.85),
        _diag_stadium_ring(2.05, 15.3, 33.70),
    ], cap_ends=True, name="pip_slash_slot")

    # 12 crisp rectangular tactical index ticks on top & bottom shoulders
    tick_ring = cp.batch_add([
        mf.Manifold.cube([2.2, 2.2, 2.2], center=True).translate([33.4, 0.0, 0.0]).rotate([0, 0, j * 30.0])
        for j in range(12)
    ])

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.8
        zt = zc + 26.8
        # Bearing bore `28.05` vs stator `27.30` -> `0.75 mm` radial margin, `45°` chamfers -> `0.42 mm` minimum gap!
        dr_rz = [
            (28.95, zb), (32.55, zb), (33.45, zb + 0.95), (33.45, zb + 6.9),
            (33.72, zb + 7.25), (33.72, zb + 8.65), (32.75, zb + 9.25),
            (32.75, zt - 9.25), (33.72, zt - 8.65), (33.72, zt - 7.25),
            (33.45, zt - 6.9), (33.45, zt - 0.95), (32.55, zt), (28.95, zt),
            (28.05, zt - 0.95), (28.05, zb + 0.95),
        ]
        # Alternating chevron knurl direction on top & bottom of each drum for badass CNC look!
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=180)
            + knurl_pos.translate([0.0, 0.0, zb + 3.85])
            + knurl_neg.translate([0.0, 0.0, zt - 3.85])
        )
        dr_cuts = [
            tick_ring.translate([0.0, 0.0, zb + 8.0]),
            tick_ring.translate([0.0, 0.0, zt - 8.0]),
        ]
        phase = 0.0 if (di % 2 == 0) else 30.0
        for k in range(6):
            ang = k * 60.0 + phase
            dr_cuts.append(wide_slot_bev.translate([0.0, 0.0, zc]).rotate([0, 0, ang]))
            dr_cuts.append(slash_slot_bev.translate([0.0, 0.0, zc]).rotate([0, 0, ang + 30.0]))
        rotors.append(m_dr - cp.batch_add(dr_cuts))

    return m_stator_final, rotors


# ==============================================================================
# V14_03 R1 (SF-3): CRYO-SINK 48°-ANGLED HEATSINK FIN CORE & 4 COOLANT CONDUITS!
# ==============================================================================
def build_v14_03_cryosink_heatsink_r1() -> mf.Manifold:
    """
    Critic A Pre-R1 Blueprint (`OD <= 66.5 mm`, `0%` overhang on all 26 radial fins!):
      - Stepped machined end sleeves (`Z=0..8, 242..250`, `OD=59.0 mm`) + heavy 4-lobe aerospace manifold clamp yokes
        (`Z=8..28, 222..242`, `45°` underside transition on top yoke, paired M4 hex bolts flanking every clamp lug!)
      - `4` external diamond-braided cryo-coolant pipes (`45°, 135°, 225°, 315°`, `OD=5.4 mm`, `r_ctr=29.8`) + stepped hex
        compression ferrules (`r_max=33.1 mm`) framing 4 HUGE backlit radiator bays (bay centered DEAD FRONT at `270°`!)
      - `4` inner vertical spine piers behind the 4 pipes carrying **26 self-supporting `48°`-upward radial heatsink fins**!
    """
    r_in = 22.80
    # 1. Stepped End Sleeves + Heavy Manifold Collar Bases (`48°` underside ramp into spine on top collar!)
    yz_bot = [
        (0.0, 29.0), (1.0, 29.8), (3.0, 29.8), (3.6, 29.0), (4.2, 29.8), (7.6, 29.8),
        (9.2, 31.4), (26.2, 31.4), (27.8, 30.2), (29.2, 27.2),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 29.2)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    # Make top collar underside (`Z=218..224`) strictly `>= 48°` self-supporting!
    top_rz = [(r_in, SHAFT_H - 31.2), (26.2, SHAFT_H - 31.2)] + top_outer + [(r_in, SHAFT_H)]
    parts: list[mf.Manifold] = [
        staff_kit.revolve_rz(bot_rz, segs=180),
        staff_kit.revolve_rz(top_rz, segs=180),
    ]

    # 2. Four Heavy Bolted Manifold Clamp Yokes (`45°, 135°, 225°, 315°`) + Inner Spine Piers + External Braided Coolant Pipes!
    for k in range(4):
        ang = k * 90.0 + 45.0
        # Continuous inner structural spine pier (`r=24.0..28.9`, `Z=24..226`, `w = 7.4 mm`) carrying every fin & pipe!
        pier = mf.Manifold.cube([6.2, 7.6, 206.0], center=True).translate([26.2, 0.0, 125.0]).rotate([0, 0, ang])
        parts.append(pier)

        # Heavy chamfered manifold clamp yoke lugs at bottom (`Z=18`) & top (`Z=232`) w/ `48°` underside transition!
        for z_y, is_top in ((18.0, False), (SHAFT_H - 18.0, True)):
            z_lo_skirt = z_y - 11.2 if is_top else z_y - 9.2
            lobe = cp.build_lofted_solid([
                np.array([[26.5, -5.8, z_lo_skirt], [28.6, -4.8, z_lo_skirt], [28.6, +4.8, z_lo_skirt], [26.5, +5.8, z_lo_skirt]]),
                np.array([[26.5, -7.8, z_y - 6.8],  [33.1, -6.2, z_y - 6.8],  [33.1, +6.2, z_y - 6.8],  [26.5, +7.8, z_y - 6.8]]),
                np.array([[26.5, -7.8, z_y + 6.8],  [33.1, -6.2, z_y + 6.8],  [33.1, +6.2, z_y + 6.8],  [26.5, +7.8, z_y + 6.8]]),
                np.array([[26.5, -5.8, z_y + 9.2],  [31.0, -4.8, z_y + 9.2],  [31.0, +4.8, z_y + 9.2],  [26.5, +5.8, z_y + 9.2]]),
            ], cap_ends=True, name="cryo_yoke").rotate([0, 0, ang])
            parts.append(lobe)
            # Paired M4 socket-head cap bolts flanking every manifold yoke (`8` bolts per collar!)
            for da in (-16.5, +16.5):
                parts.append(sml.make_countersunk_hex_bolt_3d(z_y, ang + da, r_surf=31.2, r_head=1.85, h_proud=1.25))
            # Center bolt on yoke face
            parts.append(sml.make_countersunk_hex_bolt_3d(z_y, ang, r_surf=32.85, r_head=1.75, h_proud=0.45))

        # Stepped Hex Compression Ferrules (`Z=26..36` & `Z=214..224`, `r_max = 33.1 mm`, `48°` lower cones!)
        for z_f in (31.5, SHAFT_H - 31.5):
            fer = cp.build_lofted_solid([
                np.array([[29.8 + 2.5 * math.cos(a), 2.5 * math.sin(a), z_f - 6.2] for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]),
                np.array([[29.8 + 3.45 * math.cos(a), 3.45 * math.sin(a), z_f - 3.6] for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]),
                np.array([[29.8 + 3.45 * math.cos(a), 3.45 * math.sin(a), z_f + 3.6] for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]),
                np.array([[29.8 + 2.5 * math.cos(a), 2.5 * math.sin(a), z_f + 6.2] for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]),
            ], cap_ends=True, name="cryo_hex_fer").rotate([0, 0, ang])
            parts.append(fer)

        # External Coolant Bypass Conduit (`r_ctr=29.85`, `r=2.65`, subtle bellows-knurled aerospace jacket!)
        zs_p = np.linspace(26.0, SHAFT_H - 26.0, 128)
        ths_p = np.full_like(zs_p, math.radians(ang))
        rs_p = np.full_like(zs_p, 29.85)
        parts.append(sml.make_3d_corrugated_conduit_tube(
            ths_p, zs_p, rs_p, r_base=2.55, rib_amp=0.28, n_ribs=42, segs_prof=12, closed=False, name="cryo_pipe",
        ))
        # Mid-span billet coolant standoff clamp (`Z=125`) tying each pipe cleanly to its inner pier!
        parts.append(sml.make_3d_cable_clamp_bracket(
            z_ctr=125.0, ang_deg=ang, r_anchor=25.5, r_outer=32.85, half_w=5.0, half_h=4.0, add_bolts=True,
        ))

    # 3. 25 STACKED SELF-SUPPORTING `48°`-UPWARD RADIAL CRYO-HEATSINK FINS (`Z=40..210`, `0.0%` overhang!)
    # Every fin sweeps cleanly UPWARD at `48°` from `r_in = 25.0` to crisp outer edge `r_out = 31.35 mm` (`tip_h = 1.85 mm`),
    # cleanly tied into all 4 inner spine piers + outer pipes -> razor-crisp glowing icy-blue radiator slits!
    for z_fin in np.linspace(41.5, SHAFT_H - 41.5, 25):
        parts.append(sml.make_3d_angled_heatsink_fin_ring(
            z_mid=float(z_fin), r_in=25.0, r_out=31.35, tip_h=1.80, slope_deg=48.0, segs=168,
        ))

    return cp.batch_add(parts)


# ==============================================================================
# V14_04 R1 (SF-4): SYNAPSE CYBERPUNK NEURAL CABLE HARNESS & EXOSKELETON!
# ==============================================================================
def build_v14_04_synapse_cable_r1() -> mf.Manifold:
    """
    Critic B Pre-R1 Blueprint (`OD <= 66.5 mm`, `prn == 0`, zero floating air-gaps!):
      - Stepped splined end sleeves (`Z=0..10, 240..250`, 12 axial notches) + main manifold collars (`Z=10..24, 226..240`)
        with `4` radially protruding cable-clamp saddle blocks (`r=33.1 mm`) & dual tapered `48°` cable-gland nozzles!
      - 3-tier beveled cyberpunk exoskeleton (`N=4`, 12 tall faceted capsule glow windows w/ `52°` chevron roofs!)
      - `4` TRUE 3D S-Wave Twin-Conduit Neural Cable Bundles (primary `Ø5.2 mm` corrugated bellows hose + secondary `Ø3.2 mm`
        companion cable embedded ~35% into shroud frame -> ZERO cantilevers!), pinned by `4` equatorial + `8` angled bolted clamps!
    """
    r_in = 22.80
    # 1. Stepped Splined End Collars + Cable-Manifold Ring (`Z=0..24` & `226..250`)
    yz_bot = [
        (0.0, 29.2), (1.2, 30.4), (9.4, 30.4), (10.6, 31.5),
        (22.6, 31.5), (24.0, 29.4),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 24.0)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 24.0)] + top_outer + [(r_in, SHAFT_H)]
    m_col = staff_kit.revolve_rz(bot_rz, segs=180) + staff_kit.revolve_rz(top_rz, segs=180)

    # 12 crisp axial spline notches on stepped inner cap sleeves
    sp_cuts = []
    for z_sp in (5.2, SHAFT_H - 5.2):
        for k in range(12):
            sp_cuts.append(
                mf.Manifold.cube([2.4, 2.2, 7.6], center=True)
                .translate([30.2, 0.0, z_sp]).rotate([0, 0, k * 30.0])
            )
    m_col = m_col - cp.batch_add(sp_cuts)
    parts: list[mf.Manifold] = [m_col]

    # 4 radially protruding saddle blocks + dual tapered `48°` cable-gland nozzles on both collars (`45°, 135°, 225°, 315°`)
    for k in range(4):
        ang = k * 90.0 + 45.0
        for z_s, sgn_g in ((17.0, +1.0), (SHAFT_H - 17.0, -1.0)):
            parts.append(sml.make_3d_cable_clamp_bracket(
                z_ctr=z_s, ang_deg=ang, r_anchor=26.5, r_outer=33.05, half_w=6.8, half_h=4.6, add_bolts=True,
            ))
            # Dual tapered cable-gland nozzles feeding primary & secondary hoses cleanly into collar!
            for da_g, rg_out in ((-6.2, 2.95), (+6.5, 2.15)):
                gland = mf.Manifold.cylinder(8.5, rg_out * 1.15 if sgn_g > 0 else rg_out * 0.85,
                                             rg_out * 0.85 if sgn_g > 0 else rg_out * 1.15, 12)
                parts.append(gland.translate([30.2, 0.0, z_s + sgn_g * 5.0 - 4.25]).rotate([0, 0, ang + da_g]))

    # 2. Flat-Wrapped 3-Tier Cyberpunk Exoskeleton Frame (`N=4`, 12 faceted `52°`-chevron capsule glow windows!)
    shroud_slab = mf.Manifold.cube([TILE_W, TILE_H + 2.0, 6.4], center=False).translate([0.0, -1.0, -3.1])
    win_cuts: list[mf.Manifold] = []
    exo_adds: list[mf.Manifold] = []
    bay_w = TILE_W / 4.0

    for k in range(4):
        xc = (k + 0.5) * bay_w
        # 3 vertical tiers (`y_mid = 36, 103, 170`) with tall faceted cyberpunk capsule windows!
        for yc_w in (36.0, 103.0, 170.0):
            def _cap_w(wx: float, hy: float, zv: float) -> np.ndarray:
                return np.array([
                    [xc,           yc_w - hy,         zv],
                    [xc + wx * XC, yc_w - hy * 0.52,  zv],
                    [xc + wx * XC, yc_w + hy * 0.52,  zv],
                    [xc,           yc_w + hy,         zv],
                    [xc - wx * XC, yc_w + hy * 0.52,  zv],
                    [xc - wx * XC, yc_w - hy * 0.52,  zv],
                ])
            win_cuts.append(cp.build_lofted_solid([
                _cap_w(10.8, 25.0, -3.6),
                _cap_w(10.8, 25.0, 2.1),
                _cap_w(12.2, 26.5, 4.0),
                _cap_w(12.2, 26.5, 8.0),
            ], cap_ends=True, name="syn_win"))

        # Chamfered exoskeleton armor bands dividing the 3 tiers (`y = 69.5, 136.5`) w/ recessed panel groove
        for y_b in (69.5, 136.5):
            band_poly = [
                [xc - 19.6 * XC, y_b - 5.2], [xc + 19.6 * XC, y_b - 5.2],
                [xc + 19.6 * XC, y_b + 5.2], [xc - 19.6 * XC, y_b + 5.2],
            ]
            exo_adds.append(sml.make_chamfered_armor_plate_flat(
                band_poly, z_bot=1.5, z_top=5.35, bevel_in=1.05, bevel_h=1.0,
                corbel_y=1.1, panel_seams=[([xc - 19.0 * XC, y_b], [xc + 19.0 * XC, y_b])],
                seam_w=0.80, seam_d=0.85, name="syn_tier_band",
            ))

    m_exo_flat = cp.batch_add([shroud_slab] + exo_adds) - cp.batch_add(win_cuts)
    parts.append(_wrap_flat_seam_safe(m_exo_flat, n_bays=4, r_base=26.80, scale_z=0.88, max_edge=1.60, rot_after_deg=-45.0))

    # 3. FOUR TRUE 3D S-WAVE TWIN-CONDUIT NEURAL CABLE BUNDLES + EQUATORIAL & DIAGONAL BOLTED STRAP CLAMPS!
    # Every bundle sweeps cleanly from bottom collar gland (`Z=22`) -> S-wave crossing mid-shroud -> top gland (`Z=228`),
    # keeping max slope >= 52° from horizontal AND seating 35% into the exoskeleton ribs so ZERO air-gaps occur!
    us = np.linspace(0.0, 1.0, 140)
    zs_c = 22.0 + (228.0 - 22.0) * us
    # Smooth S-wave angular excursion (`±28°` swing across the glowing bays, returning cleanly to collar gland!)
    dth_wave = math.radians(27.0) * np.sin(2.0 * math.pi * us)
    for k in range(4):
        ang0 = math.radians(k * 90.0 + 45.0)
        # Primary corrugated armored bellows hose (`r_ctr=30.35`, `r_base=2.25`, `rib_amp=0.45` -> outer reach `33.05 mm`!)
        th_pri = ang0 - math.radians(5.8) + dth_wave
        rs_pri = np.full_like(us, 30.30)
        parts.append(sml.make_3d_corrugated_conduit_tube(
            th_pri, zs_c, rs_pri, r_base=2.22, rib_amp=0.44, n_ribs=36, segs_prof=12, closed=False, name="syn_hose_pri",
        ))
        # Companion secondary neural conduit (`r_ctr=29.95`, `r_base=1.48`, micro-ribbed!) nested right beside primary!
        th_sec = ang0 + math.radians(6.2) + dth_wave * 0.92
        rs_sec = np.full_like(us, 29.95)
        parts.append(sml.make_3d_corrugated_conduit_tube(
            th_sec, zs_c, rs_sec, r_base=1.48, rib_amp=0.18, n_ribs=46, segs_prof=10, closed=False, name="syn_hose_sec",
        ))
        # Equatorial billet clamp (`Z=125`, `u=0.5` -> `dth=0`) + lower/upper S-crest billet clamps (`Z=73.5, 176.5`)!
        parts.append(sml.make_3d_cable_clamp_bracket(
            z_ctr=125.0, ang_deg=math.degrees(ang0), r_anchor=26.2, r_outer=33.05, half_w=6.8, half_h=4.2, add_bolts=True,
        ))
        parts.append(sml.make_3d_cable_clamp_bracket(
            z_ctr=73.5, ang_deg=math.degrees(ang0) + 27.0, r_anchor=26.2, r_outer=32.95, half_w=6.4, half_h=3.6, add_bolts=True,
        ))
        parts.append(sml.make_3d_cable_clamp_bracket(
            z_ctr=176.5, ang_deg=math.degrees(ang0) - 27.0, r_anchor=26.2, r_outer=32.95, half_w=6.4, half_h=3.6, add_bolts=True,
        ))

    return cp.batch_add(parts)


# ==============================================================================
# V14_05 R1 (SF-5): HYPERION POINT-TOP HEX PLASMA MATRIX & 4 RAILGUN COILS!
# ==============================================================================
def build_v14_05_hyperion_hex_r1() -> mf.Manifold:
    """
    Critic B Pre-R1 Blueprint (`OD <= 66.5 mm`, `prn == 0`, `>= 54°` point-top hex roofs!):
      - Machined cylindrical breech/muzzle caps (`Z=0..18, 232..250`, `r=31.9 mm`) w/ `45°` accent groove & tapered shoulder
      - Deeply recessed continuous honeycomb plasma matrix (`r=24.4..29.8 mm`, `12` columns × staggered `56°`-apex
        point-top elongated hex cells w/ `45°` outer chamfer lip -> `~56%` open glowing amber plasma windows!)
      - `4` HEAVY segmented Railgun Capacitor/Induction Rings (`Z_mid = 55.0, 101.0, 147.0, 193.0`, `r_out = 33.15 mm`,
        standing `+3.35 mm` proud!) with `6` bolted clamp lugs, `48°` lower bevel skirts & twin tangent-merged busbar rods!
    """
    r_in = 22.80
    # 1. Machined Cylindrical Breech & Muzzle End Caps (`Z=0..18` & `232..250`)
    yz_bot = [
        (0.0, 29.5), (2.4, 31.9), (6.0, 31.9), (7.5, 30.2), (10.5, 30.2),
        (12.0, 31.9), (15.8, 31.9), (18.2, 29.7),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 18.2)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 18.2)] + top_outer + [(r_in, SHAFT_H)]
    parts: list[mf.Manifold] = [
        staff_kit.revolve_rz(bot_rz, segs=180),
        staff_kit.revolve_rz(top_rz, segs=180),
    ]

    # 2. Deeply Recessed Point-Top Elongated Hex Plasma Containment Matrix (`Z=16..234`, `r_out = 29.80 mm`!)
    # Flat-wrapped hex cage (`z_bot=-3.1 .. z_top=3.40` -> `r = 24.07 .. 29.79 mm`), leaving HUGE `+3.35 mm` step under coils!
    hex_slab = mf.Manifold.cube([TILE_W, TILE_H + 14.0, 6.5], center=False).translate([0.0, -7.0, -3.1])
    hex_cuts: list[mf.Manifold] = []
    n_cols = 12
    col_w = TILE_W / float(n_cols)  # 13.333 mm
    row_dy = 13.8  # staggered point-top hex pitch -> `ry = 7.45`, `rx = 5.25` -> roof angle = atan(0.56*7.45 / (5.25*0.89)) = ~52°+?
    # Check exact roof slope: top apex `(0, +ry)` to shoulder `(rx*XC, +0.44*ry)` -> `dz/dx = 0.56*ry / (rx*XC)`.
    # With `rx = 4.95`, `ry = 8.45`: `dx = 4.41`, `dy = 4.73` -> angle = `atan(4.73/4.41) = 47.0°` -> bump `ry = 9.0, shoulder = 0.36*ry` -> `0.64*9.0/4.41 = 1.306 -> 52.6°`!!
    # Let's use custom `54°`-roof elongated hex ring directly so every single one of ~180 cells is 100% 0-support!
    def _hex54_cut(cx: float, cy: float, rx: float = 4.95, ry: float = 8.95) -> mf.Manifold:
        def _rg(r_x: float, r_y: float, zv: float) -> np.ndarray:
            return np.array([
                [cx,            cy - r_y,         zv],
                [cx + r_x * XC, cy - 0.35 * r_y,  zv],
                [cx + r_x * XC, cy + 0.35 * r_y,  zv],
                [cx,            cy + r_y,         zv],
                [cx - r_x * XC, cy + 0.35 * r_y,  zv],
                [cx - r_x * XC, cy - 0.35 * r_y,  zv],
            ])
        return cp.build_lofted_solid([
            _rg(rx, ry, -3.6),
            _rg(rx, ry, 2.25),
            _rg(rx + 0.85, ry + 1.15, 3.85),
            _rg(rx + 0.85, ry + 1.15, 5.40),
        ], cap_ends=True, name="hex54")

    # 15 staggered rows across `y in [2.0, 204.0]` (seam-safe: keep x centers away from `0/160` by using `k+0.5` on even rows,
    # and splitting/wrapping odd rows seamlessly with copies at `x` and `x ± TILE_W` clipped cleanly to `[0, TILE_W]`!)
    y_rows = np.linspace(3.0, TILE_H - 3.0, 15)
    for ri, yr in enumerate(y_rows):
        x_shift = 0.5 * col_w if (ri % 2 == 0) else 0.0
        for k in range(-1, n_cols + 1):
            xc = k * col_w + x_shift
            if -8.0 <= xc <= TILE_W + 8.0:
                hex_cuts.append(_hex54_cut(xc, float(yr), rx=4.85, ry=8.40))

    m_hex_flat = hex_slab - cp.batch_add(hex_cuts)
    # Clip exact periodic domain `[0, TILE_W]` before wrapping so odd-row cells split cleanly & weld across the seam!
    m_hex_flat = m_hex_flat ^ mf.Manifold.cube([TILE_W, TILE_H + 14.0, 14.0], center=False).translate([0.0, -7.0, -4.0])
    m_hex_wrap = _wrap_flat_seam_safe(
        m_hex_flat, n_bays=12, r_base=26.80, scale_z=0.88, max_edge=1.58,
        rot_after_deg=0.0, y0_src=-6.0, y1_src=TILE_H + 6.0, z0_dst=16.0, z1_dst=234.0, lift=3.40,
    )
    parts.append(m_hex_wrap)

    # 3. FOUR HEAVY SEGMENTED RAILGUN ELECTROMAGNETIC ACCELERATOR RINGS (`r_out = 33.15 mm`, `+3.35 mm` proud!)
    coil_zs = (55.0, 101.0, 147.0, 193.0)
    for zc in coil_zs:
        # Solid inner backing ring (`r=24.6..30.65`, `48°` underside transition -> `0%` overhang!) carrying the busbars & lugs!
        core_rz = [
            (24.6, zc - 12.2), (29.8, zc - 10.6), (30.75, zc - 8.6),
            (30.75, zc + 8.6), (29.8, zc + 10.6), (24.6, zc + 12.2),
        ]
        parts.append(staff_kit.revolve_rz(core_rz, segs=180))

        # Twin circumferential busbar conduit rods (`r_ctr=31.05`, `r=1.05` -> tangent-merged into `30.75` core, ZERO air-gaps!)
        for dz_b in (-3.2, +3.2):
            bus_rz = [
                (30.2, zc + dz_b - 1.45), (32.0, zc + dz_b - 0.65),
                (32.0, zc + dz_b + 0.65), (30.2, zc + dz_b + 1.45),
            ]
            parts.append(staff_kit.revolve_rz(bus_rz, segs=168))

        # 6 chunky raised segmented capacitor clamp lugs (`60°` pitch, `r=33.15 mm`) w/ `48°` lower bevel skirts & twin hex bolts!
        for k in range(6):
            ang = k * 60.0
            lug = cp.build_lofted_solid([
                np.array([[29.2, -7.8, zc - 11.4], [30.6, -6.8, zc - 11.4], [30.6, +6.8, zc - 11.4], [29.2, +7.8, zc - 11.4]]),
                np.array([[29.2, -9.2, zc - 8.2],  [33.15, -7.4, zc - 8.2], [33.15, +7.4, zc - 8.2], [29.2, +9.2, zc - 8.2]]),
                np.array([[29.2, -9.2, zc + 8.2],  [33.15, -7.4, zc + 8.2], [33.15, +7.4, zc + 8.2], [29.2, +9.2, zc + 8.2]]),
                np.array([[29.2, -7.8, zc + 10.6], [31.2, -6.6, zc + 10.6], [31.2, +6.6, zc + 10.6], [29.2, +7.8, zc + 10.6]]),
            ], cap_ends=True, name="rg_lug")
            # Machined horizontal induction groove across outer lug face + twin recessed hex bolts!
            l_cuts = [
                mf.Manifold.cube([2.6, 17.0, 2.8], center=True).rotate([45, 0, 0]).translate([33.3, 0.0, zc]),
                mf.Manifold.cylinder(2.4, 1.35, 1.35, 6).rotate([0, 90, 0]).translate([32.1, -4.4, zc - 4.4]),
                mf.Manifold.cylinder(2.4, 1.35, 1.35, 6).rotate([0, 90, 0]).translate([32.1, +4.4, zc - 4.4]),
                mf.Manifold.cylinder(2.4, 1.35, 1.35, 6).rotate([0, 90, 0]).translate([32.1, -4.4, zc + 4.4]),
                mf.Manifold.cylinder(2.4, 1.35, 1.35, 6).rotate([0, 90, 0]).translate([32.1, +4.4, zc + 4.4]),
            ]
            parts.append((lug - cp.batch_add(l_cuts)).rotate([0, 0, ang]))

    return cp.batch_add(parts)


# ==============================================================================
# V14_06 R1 (SF-6): VALKYRIE 4-SPINE ORBITAL EXO-TRUSS & 64 DUAL-ANGLE CHEVRON LOUVERS!
# ==============================================================================
def build_v14_06_valkyrie_exotruss_r1() -> mf.Manifold:
    """
    Critic B Pre-R1 Blueprint (`OD <= 66.5 mm`, `prn == 0`, dual-angle self-supporting louvers!):
      - Castellated turbine end caps (`Z=0..11, 239..250`, `16` vertical machined flutes) seated into continuous
        structural alloy flange rings (`Z=11..20, 230..239`, `r=33.05 mm`)
      - `4` full-height pocket-milled Orbital Exo-Truss Spine Columns (`45°, 135°, 225°, 315°`, `r=33.05 mm`), each
        milled with `13` stacked elongated-diamond (`54°` roof!) weight-reduction pockets!
      - `4` deeply recessed Chevron Louver Bays (`0°, 90°, 180°, 270°` — DEAD FRONT!), each carrying **16 stacked
        dual-angle `^`-chevron radiator blades (`48°` tangential sweep + `50°` upward-outward radial underside = `0%` oh!)**!
    """
    r_in = 22.80
    # 1. Castellated Turbine Caps + Structural Flange Rings (`Z=0..20` & `230..250`, `48°` top underside!)
    yz_bot = [
        (0.0, 29.4), (1.4, 31.6), (10.6, 31.6), (12.0, 33.05),
        (19.6, 33.05), (22.4, 30.2), (24.6, 27.4),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 24.6)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 24.6)] + top_outer + [(r_in, SHAFT_H)]
    m_col = staff_kit.revolve_rz(bot_rz, segs=180) + staff_kit.revolve_rz(top_rz, segs=180)

    # 16 crisp vertical turbine flutes on outer end caps (`Z=1..10` & `240..249`)
    flute_cuts = []
    for z_fl in (5.6, SHAFT_H - 5.6):
        for k in range(16):
            flute_cuts.append(
                mf.Manifold.cube([2.4, 2.3, 8.8], center=True)
                .translate([31.4, 0.0, z_fl]).rotate([0, 0, k * 22.5])
            )
    m_col = m_col - cp.batch_add(flute_cuts)
    parts: list[mf.Manifold] = [m_col]

    # 2. FOUR MONOLITHIC FULL-HEIGHT POCKET-MILLED ORBITAL EXO-TRUSS SPINE COLUMNS (`45°, 135°, 225°, 315°`)!
    # Built cleanly in true 3D so radial step (`r=33.05` vs `31.45` louver blades) & `54°` weight-reduction pockets are razor-sharp!
    spine_base = cp.build_lofted_solid([
        np.array([[24.2, -5.8, 17.5], [33.05, -4.6, 17.5], [33.05, +4.6, 17.5], [24.2, +5.8, 17.5]]),
        np.array([[24.2, -5.8, 232.5], [33.05, -4.6, 232.5], [33.05, +4.6, 232.5], [24.2, +5.8, 232.5]]),
    ], cap_ends=True, name="valk_spine")
    # Mill `13` elongated-hex/diamond weight-reduction pockets (`54°` roof slope, `2.2 mm` deep recessed pocket floor at `r=30.85`!)
    pock_cuts = []
    for z_pk in np.linspace(33.5, SHAFT_H - 33.5, 13):
        def _dp_ring(w_y: float, h_z: float, rx: float) -> np.ndarray:
            return np.array([
                [rx, 0.0,  z_pk - h_z],
                [rx, +w_y, z_pk - 0.36 * h_z],
                [rx, +w_y, z_pk + 0.36 * h_z],
                [rx, 0.0,  z_pk + h_z],
                [rx, -w_y, z_pk + 0.36 * h_z],
                [rx, -w_y, z_pk - 0.36 * h_z],
            ])
        pock_cuts.append(cp.build_lofted_solid([
            _dp_ring(2.35, 5.2, 30.65),
            _dp_ring(2.35, 5.2, 32.15),
            _dp_ring(3.10, 6.0, 33.80),
        ], cap_ends=True, name="valk_pock"))
    spine_milled = spine_base - cp.batch_add(pock_cuts)

    for k in range(4):
        parts.append(spine_milled.rotate([0, 0, k * 90.0 + 45.0]))

    # 3. FOUR ARMORED CHEVRON LOUVER BAYS (`0°, 90°, 180°, 270°` — DEAD FRONT!), `16` DUAL-ANGLE `^`-CHEVRON BLADES EACH!
    # Every single chevron louver sweeps tangentially upward at `46°` to center apex AND its radial cross-section sweeps
    # UP-AND-OUT at `50°` from `r_in = 26.2` to `r_out = 31.45` -> 100% 0-support FDM AND overlaps `>= 2.2 mm` into both spines!
    def _make_dual_angle_chevron_blade_3d(z_base: float, r_in_b: float = 26.2, r_out_b: float = 31.45,
                                          span_deg: float = 82.0, z_peak_rise: float = 11.4,
                                          tip_thick: float = 2.65, rad_slope_deg: float = 50.0) -> mf.Manifold:
        n_u = 25
        us_b = np.linspace(-1.0, +1.0, n_u)
        dz_rad = (r_out_b - r_in_b) * math.tan(math.radians(rad_slope_deg))  # ~6.25 mm upward-outward sweep!
        rings = []
        for u in us_b:
            th = math.radians(0.5 * span_deg * u)
            ct, st = math.cos(th), math.sin(th)
            # Crisp `^`-chevron peak at `u=0` (gently rounded 1.2 mm crest so EdgeSplit highlights shine cleanly!)
            zv = z_base + z_peak_rise * (1.0 - math.sqrt(u * u + 0.008))
            # 4-corner radial blade section at angle `th`: bottom face slopes UP at `50°` from `r_in` to `r_out`!
            # Wait: check winding around `+theta` tangent: `(r_in, z_bot_in) -> (r_out, z_bot_out) -> (r_out, z_top_out) -> (r_in, z_top_in)`
            pts4 = np.array([
                [r_in_b * ct,  r_in_b * st,  zv - dz_rad],
                [r_out_b * ct, r_out_b * st, zv],
                [r_out_b * ct, r_out_b * st, zv + tip_thick],
                [r_in_b * ct,  r_in_b * st,  zv + tip_thick - dz_rad * 0.72],
            ])
            rings.append(pts4)
        return cp.build_lofted_solid(rings, cap_ends=True, name="valk_chev")

    # Build 1 single dual-angle chevron louver prototype & stamp 16 vertical tiers × 4 bays = 64 razor-sharp louvers!
    blade_proto = _make_dual_angle_chevron_blade_3d(z_base=0.0)
    bay_stack = cp.batch_add([blade_proto.translate([0.0, 0.0, float(zb)]) for zb in np.linspace(26.5, 206.5, 16)])
    for k in range(4):
        parts.append(bay_stack.rotate([0, 0, k * 90.0]))

    return cp.batch_add(parts)


# ==============================================================================
# MAIN RUNNER & QA HARNESS (6 ZERO-CLONE SCI-FI MECHA & CYBERPUNK ENGINES — R1!)
# ==============================================================================
ENGINES_R1 = [
    (1, "SF-1", "V14_01_Aegis_MechaArmor_R1",    "V14_01 Aegis Mecha Armor Shroud",     build_v14_01_aegis_mecha_r1,      66.5, False),
    (2, "SF-2", "V14_02_Overclock_PIPCore_R1",   "V14_02 Overclock Triple PIP Reactor", build_v14_02_overclock_pip_r1,    69.5, True),
    (3, "SF-3", "V14_03_CryoSink_Heatsink_R1",   "V14_03 Cryo-Sink Heatsink Core",      build_v14_03_cryosink_heatsink_r1,66.5, False),
    (4, "SF-4", "V14_04_Synapse_CableCage_R1",   "V14_04 Synapse Neural Cable Harness", build_v14_04_synapse_cable_r1,    66.5, False),
    (5, "SF-5", "V14_05_Hyperion_HexRailgun_R1", "V14_05 Hyperion Hex Plasma Railgun",  build_v14_05_hyperion_hex_r1,     66.5, False),
    (6, "SF-6", "V14_06_Valkyrie_ExoTruss_R1",   "V14_06 Valkyrie Orbital Exo-Truss",   build_v14_06_valkyrie_exotruss_r1,66.5, False),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", type=int, default=None)
    args = ap.parse_args()

    drive = Path(path_config.find_drive_root())
    mw42 = drive / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System"
    core_dir = mw42 / "05_Final_STL_Under500k"
    out_dir = core_dir / "V14_SciFi_Mecha_Cyberpunk_Lab"
    out_dir.mkdir(parents=True, exist_ok=True)
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"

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

    results = []
    t_all = time.time()
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R1:
        if args.only and idx not in args.only:
            continue
        t0 = time.time()
        print(f"\n[{idx}/6] Building {stem} ({etag}) ...")
        if is_pip:
            m_stator, m_rotors = fn()
        else:
            m_stator, m_rotors = fn(), None
        res = sml.finalize_and_qa_scifi_shaft(
            m_stator_raw=m_stator,
            out_stl=out_dir / f"{stem}.stl",
            title=title,
            cutter=cutter,
            coll_solids=coll_solids,
            m_rotors_raw=m_rotors,
            max_grip_od=max_od,
            idx=idx,
            engine_tag=etag,
            round_tag="R1",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V14_R1_QA_SUMMARY.json"
        existing = {}
        if qa_p.exists() and args.only:
            try:
                existing = {r["idx"]: r for r in json.loads(qa_p.read_text(encoding="utf-8"))}
            except Exception:
                existing = {}
        for r in results:
            existing[r["idx"]] = r
        merged = [existing[k] for k in sorted(existing)]
        qa_p.write_text(json.dumps(merged, indent=2), encoding="utf-8")
        print(f"\n=== V14 R1 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
