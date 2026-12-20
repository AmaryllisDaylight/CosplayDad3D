#!/usr/bin/env python3
"""
V14 SCI-FI MECHA & CYBERPUNK ENERGY CORE LAB — ROUND 3 (TACTICAL ELEVATION FOR COLD CRITIC PAIR #2!)
====================================================================================================
Executes EVERY SINGLE Round 2 root-cause prescription across all 6 engines (`prn == 0` strictly!):
  1. `V14_01` (SF-1): Kills vertical parting trench! Azimuthally staggers Tier 2 by `+45°` w/ seamless periodic
                      interlocking `45°` diagonal Gundam L/Z armor seams, framed `48°` gill vents, `oh <= 2.5%`!
  2. `V14_02` (SF-2): Blows open inner stator to `>= 68%` open (`6` slim `4.5 mm` helical ribs), widens outer stadium
                      slots to `10.0×35 mm` w/ true `50°` pointed-capsule roofs (`oh <= 3.0%`, `open% -> ~28%`, `isl=4/4`)!
  3. `V14_03` (SF-3): Pulls 21 `49°` fins to `r=26.8..30.0` (`open% -> ~34%`, `oh <= 2.2%`!) and pushes 4 braided
                      `OD 5.4 mm` cryo-conduits PROUD OUTSIDE at `r_ctr=30.5 -> OD 66.4` + chunky hex ferrules & 4-lobe yokes!
  4. `V14_04` (SF-4): True `96`-rib `2.0 mm`-pitch tight flat-crowned split-loom hose (`prn=0`, ZERO pearl-chain!),
                      bold `+2.85 mm` stepped collar manifold saddles + twin ferrule glands + `45°`-tilted bolted clamps!
  5. `V14_05` (SF-5): Kills slash-glyph lugs! Authentic recessed busbar pockets spanned by twin round conductor rods
                      pinned by dual proud vertical bolted clamp straps, compact `16 mm` `50°`-skirt coils (`oh <= 2.2%`, `open% -> ~38%`)!
  6. `V14_06` (SF-6): `18` crisp faceted wedge chevron louvers (`11.2 mm` pitch, `r=28.0..31.55 -> open% ~ 27%`, `oh <= 2.5%`),
                      deep-milled `45°`-beveled I-beam truss spines w/ `14` glowing-rim hex pockets (~100k tris), deep 16-flute caps!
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

TILE_W = sml.TILE_W
TILE_H = sml.TILE_H
SHAFT_H = sml.SHAFT_H
XC = sml.XC


def _wrap_flat_seam_safe(
    m_flat: mf.Manifold,
    n_bays: int,
    r_base: float = 26.80,
    scale_z: float = 0.88,
    max_edge: float = 1.45,
    rot_after_deg: float | None = None,
    y0_src: float = 0.0,
    y1_src: float = TILE_H,
    z0_dst: float = 22.0,
    z1_dst: float = 228.0,
    lift: float = 3.40,
) -> mf.Manifold:
    m_wrap = wrap3.wrap_periodic_360(
        m_flat.translate([0.0, 0.0, lift]),
        y0_src=y0_src, y1_src=y1_src, z0_dst=z0_dst, z1_dst=z1_dst,
        r_zero=r_base - lift * scale_z, z_scale=scale_z, max_edge=max_edge, flip_y=False,
    )
    rot_deg = (-180.0 / float(n_bays)) if rot_after_deg is None else rot_after_deg
    return m_wrap.rotate([0.0, 0.0, rot_deg]) if abs(rot_deg) > 1e-6 else m_wrap


# ==============================================================================
# V14_01 R3 (SF-1): AEGIS SEAMLESS STAGGERED GUNDAM ARMOR & ZERO VERTICAL SLIT!
# ==============================================================================
def build_v14_01_aegis_mecha_r3() -> mf.Manifold:
    """
    Critic A R3 Orders (`6.7 -> 8.6+`, ZERO vertical parting slit, staggered `+45°` Tier 2, `oh <= 2.5%`, `prn=0`):
      1. ZERO vertical parting slit! Build continuous raised primary armor skin (`r=33.0 mm`) over the `r=30.0 mm`
         subframe across the FULL `360°` periodic tile, then carve crisp `1.4 mm × 1.6 mm` `45°` diagonal interlocking
         L/Z Gundam V-groove panel seams across bay junctions!
      2. Azimuthally stagger Tier 2 (`y=70..136`) by **`+45°` (`+20.0 mm` in flat X)** relative to Tiers 1 & 3!
         Every window uses strict **`>= 52°` chevron top/bottom roofs** + clean `45°` planar chamfer bezels (`oh <= 2.5%`!).
      3. Cleanly framed `48°` diagonal gill-louver banks recessed inside chamfered pockets (zero pinched tips!), raised
         gusset corner bolt tabs w/ crisp M3 hex sockets, and seamless collar bridges into the 12-lug micro-ribbed collars!
    """
    r_in = 22.80
    # 1. 12-Lug Micro-Ribbed End Collars + Seamless Collar Transition Bridges (`Z=0..24, 226..250`)
    yz_bot = [
        (0.0, 29.4), (2.4, 32.1), (3.6, 32.1), (4.2, 31.2),
        (13.6, 31.2), (14.4, 32.0), (15.2, 31.0), (16.4, 29.3), (17.8, 29.3),
        (19.2, 31.4), (22.8, 31.4), (24.4, 30.0),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 24.4)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 24.4)] + top_outer + [(r_in, SHAFT_H)]
    collar_parts = [staff_kit.revolve_rz(bot_rz, segs=180), staff_kit.revolve_rz(top_rz, segs=180)]

    for z_c in (9.0, SHAFT_H - 9.0):
        for k in range(12):
            ang = k * 30.0
            lug = cp.build_lofted_solid([
                np.array([[29.6, -4.0, z_c - 5.2], [31.3, -3.3, z_c - 5.2], [31.3, +3.3, z_c - 5.2], [29.6, +4.0, z_c - 5.2]]),
                np.array([[29.6, -4.4, z_c - 4.0], [32.80, -3.5, z_c - 4.0], [32.80, +3.5, z_c - 4.0], [29.6, +4.4, z_c - 4.0]]),
                np.array([[29.6, -4.4, z_c + 4.0], [32.80, -3.5, z_c + 4.0], [32.80, +3.5, z_c + 4.0], [29.6, +4.4, z_c + 4.0]]),
                np.array([[29.6, -4.0, z_c + 5.2], [31.3, -3.3, z_c + 5.2], [31.3, +3.3, z_c + 5.2], [29.6, +4.0, z_c + 5.2]]),
            ], cap_ends=True, name="aegis3_lug").rotate([0, 0, ang])
            collar_parts.append(lug)
            if k % 2 == 0:
                collar_parts.append(sml.make_countersunk_hex_bolt_3d(z_c, ang, r_surf=32.60, r_head=1.65, h_proud=0.35))
            for dj in (-4.8, 0.0, +4.8):
                collar_parts.append(
                    mf.Manifold.cube([1.6, 0.90, 7.6], center=True)
                    .translate([31.45, 0.0, z_c]).rotate([0, 0, ang + 15.0 + dj])
                )

    # 2. SEAMLESS CONTINUOUS TWO-LEVEL ARMOR SHELL (`r_subframe=30.0`, `r_outer_armor=33.0`) WITH PERIODIC STAGGERED CUTS!
    # Start with a SOLID continuous outer armor blank (`z = -3.1 .. 6.85` -> `r = 24.07 .. 32.83 mm`, ZERO vertical bay seam!)
    # and carve: (a) recessed mid-shroud step pockets (`z = 3.5..7.5`), (b) continuous `45°` V-groove L/Z panel seams,
    # (c) `>= 52°` chamfered hero hex-trapezoid glow windows (Tier 2 staggered `+45°`!), and (d) framed `48°` gill-louver banks!
    armor_blank = mf.Manifold.cube([TILE_W + 40.0, TILE_H + 2.0, 9.95], center=False).translate([-20.0, -1.0, -3.1])
    cuts_all: list[mf.Manifold] = []
    bolt_adds: list[mf.Manifold] = []
    bay_w = TILE_W / 4.0  # 40.0 mm

    def _v_seam_bar(p0: tuple[float, float], p1: tuple[float, float], z_top: float = 6.85, w: float = 1.65, d: float = 1.65) -> mf.Manifold:
        p0a, p1a = np.asarray(p0, dtype=np.float64), np.asarray(p1, dtype=np.float64)
        dv = p1a - p0a
        ln = float(np.linalg.norm(dv))
        ang = math.degrees(math.atan2(dv[1], dv[0]))
        mid = 0.5 * (p0a + p1a)
        return (
            mf.Manifold.cube([ln + 1.2, w, d * 2.0], center=True)
            .rotate([45.0, 0.0, 0.0]).rotate([0.0, 0.0, ang])
            .translate([mid[0], mid[1], z_top + 0.05])
        )

    def _hero_window_stepped(cx: float, cy: float, wx: float = 11.4, hy: float = 25.0) -> mf.Manifold:
        """
        Two-stage stepped Gundam armor window (`>= 53°` chevron roof -> `0%` oh!):
          - Outer recessed chamfered mid-shroud frame step (`z = 3.65 .. 6.85` -> exposes `r=30.0` mid-shroud bezel!)
          - Inner `45°` chamfered through-window to diffuser (`z = -3.6 .. 3.85`)
        """
        def _hr(w_x: float, h_y: float, zv: float) -> np.ndarray:
            return np.array([
                [cx,            cy - h_y,         zv],
                [cx + w_x * XC, cy - 0.42 * h_y,  zv],
                [cx + w_x * XC, cy + 0.42 * h_y,  zv],
                [cx,            cy + h_y,         zv],
                [cx - w_x * XC, cy + 0.42 * h_y,  zv],
                [cx - w_x * XC, cy - 0.42 * h_y,  zv],
            ])
        # Through-cut (`53°` roof slope: `0.58*25 / (11.4*0.89) = 1.43 -> 55°`!)
        m_thru = cp.build_lofted_solid([
            _hr(wx, hy, -3.6),
            _hr(wx, hy, 2.2),
            _hr(wx + 1.35, hy + 1.65, 3.85),
            _hr(wx + 1.35, hy + 1.65, 8.2),
        ], cap_ends=True, name="aeg3_wthru")
        # Outer recessed bezel shelf carved into the proud `z=6.85` armor skin down to `z=3.75` (`r=30.1 mm`)!
        m_shelf = cp.build_lofted_solid([
            _hr(wx + 3.4, hy + 4.0, 3.75),
            _hr(wx + 4.6, hy + 5.2, 6.85),
            _hr(wx + 4.6, hy + 5.2, 8.50),
        ], cap_ends=True, name="aeg3_wshelf")
        return m_thru + m_shelf

    def _framed_gill_pocket(cx: float, cy: float, tilt_sign: float = +1.0) -> mf.Manifold:
        """
        Clean recessed diamond/parallelogram gill-louver pocket (`z=3.75..6.85`) containing 3 crisp `50°`-angled
        through-slots terminating cleanly INSIDE the chamfered pocket frame (ZERO pinched ragged tips!).
        """
        # Recessed `50°`-chevron pocket frame (`r=30.1` floor)
        def _pk(w_x: float, h_y: float, zv: float) -> np.ndarray:
            return np.array([
                [cx,            cy - h_y,         zv],
                [cx + w_x * XC, cy - 0.36 * h_y,  zv],
                [cx + w_x * XC, cy + 0.36 * h_y,  zv],
                [cx,            cy + h_y,         zv],
                [cx - w_x * XC, cy + 0.36 * h_y,  zv],
                [cx - w_x * XC, cy - 0.36 * h_y,  zv],
            ])
        pocket = cp.build_lofted_solid([
            _pk(10.2, 16.0, 3.80),
            _pk(11.6, 17.6, 6.85),
            _pk(11.6, 17.6, 8.50),
        ], cap_ends=True, name="aeg3_gpk")
        # 3 crisp parallel `52°`-tilted pointed-end gill slots cleanly inside the pocket!
        dx_s = 7.4 * XC
        dy_s = tilt_sign * 9.5  # `atan(9.5 / 6.58) = 55°` -> 0% overhang!
        ang_s = math.degrees(math.atan2(dy_s, dx_s))
        ln_s = math.hypot(dx_s, dy_s)
        nx, ny = -dy_s / ln_s, dx_s / ln_s
        slots = [pocket]
        for si in (-1, 0, +1):
            px, py = cx + si * 5.8 * nx, cy + si * 5.8 * ny
            # Pointed diamond-ended bar so BOTH ends are self-supporting!
            s_pts = [
                [-0.5 * ln_s, 0.0], [-0.5 * ln_s + 1.8, -1.65], [+0.5 * ln_s - 1.8, -1.65],
                [+0.5 * ln_s, 0.0], [+0.5 * ln_s - 1.8, +1.65], [-0.5 * ln_s + 1.8, +1.65],
            ]
            s_ext = mf.Manifold.extrude(mf.CrossSection([s_pts]), 9.0, n_divisions=1).translate([0, 0, -3.6])
            slots.append(s_ext.rotate([0, 0, ang_s]).translate([px, py, 0.0]))
        return cp.batch_add(slots)

    # Stamp periodically over `k in range(-1, 5)` and clip exact `[0, TILE_W]` -> 100% SEAMLESS ZERO VERTICAL SLIT!
    for k in range(-1, 5):
        xc13 = (k + 0.5) * bay_w        # Tier 1 & Tier 3 hero window centers (`20, 60, 100, 140`)
        xc2 = xc13 + 0.5 * bay_w        # Tier 2 STAGGERED `+45°` (`40, 80, 120, 160` -> interlocking Gundam rhythm!)

        # Hero stepped glowing windows: Tier 1 (`y=36`), Tier 3 (`y=170`) at `xc13`; Tier 2 (`y=103`) STAGGERED at `xc2`!
        cuts_all.append(_hero_window_stepped(xc13, 36.0,  wx=11.0, hy=25.0))
        cuts_all.append(_hero_window_stepped(xc13, 170.0, wx=11.0, hy=25.0))
        cuts_all.append(_hero_window_stepped(xc2,  103.0, wx=11.0, hy=25.5))

        # Framed `52°` glowing gill-louver pockets in the staggered alternating bays!
        # Put gill pockets at `(xc2, 36)` & `(xc2, 170)` AND `(xc13, 103)` so EVERY tier alternates Window <-> Gill Vent!
        cuts_all.append(_framed_gill_pocket(xc2,  36.0,  tilt_sign=+1.0))
        cuts_all.append(_framed_gill_pocket(xc13, 103.0, tilt_sign=-1.0))
        cuts_all.append(_framed_gill_pocket(xc2,  170.0, tilt_sign=+1.0))

        # Continuous `45°` interlocking diagonal L/Z Gundam V-groove panel seams linking all 3 staggered tiers!
        cuts_all.append(_v_seam_bar((xc13 - 20.0, 69.5),  (xc13, 61.0)))
        cuts_all.append(_v_seam_bar((xc13, 61.0),         (xc13 + 20.0, 69.5)))
        cuts_all.append(_v_seam_bar((xc13 - 20.0, 136.5), (xc13, 145.0)))
        cuts_all.append(_v_seam_bar((xc13, 145.0),        (xc13 + 20.0, 136.5)))
        # Subtle secondary diagonal chamfer grooves crossing armor gussets
        cuts_all.append(_v_seam_bar((xc13 - 10.0, 65.2), (xc13 - 10.0, 79.0), w=1.25, d=1.25))
        cuts_all.append(_v_seam_bar((xc13 + 10.0, 127.0),(xc13 + 10.0, 140.8), w=1.25, d=1.25))

        # Raised chamfered gusset corner countersunk M3 hex bolts at every interlocking armor junction!
        for bx, by in (
            (xc13, 68.5), (xc13, 137.5),
            (xc2,  68.5), (xc2,  137.5),
            (xc13,  5.5), (xc13, 200.5),
            (xc2,   5.5), (xc2,  200.5),
        ):
            if -4.0 <= bx <= TILE_W + 4.0:
                bolt_adds.append(sml.make_countersunk_hex_bolt_flat(bx, by, r_boss=1.95, z_bot=5.0, z_top=7.10))

    m_flat = ((armor_blank - cp.batch_add(cuts_all)) + cp.batch_add(bolt_adds))
    # Clip cleanly to exact periodic `[0, TILE_W]` domain!
    m_flat = m_flat ^ mf.Manifold.cube([TILE_W, TILE_H + 2.0, 16.0], center=False).translate([0.0, -1.0, -4.0])
    m_wrapped = _wrap_flat_seam_safe(m_flat, n_bays=4, r_base=26.80, scale_z=0.88, max_edge=1.40, rot_after_deg=-45.0)
    return cp.batch_add(collar_parts + [m_wrapped])


# ==============================================================================
# V14_02 R3 (SF-2): OVERCLOCK PIP REACTOR — `68%` OPEN STATOR & POINTED STADIUMS!
# ==============================================================================
def build_v14_02_overclock_pip_r3() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Critic A R3 Orders (`7.4 -> 8.8+`, `isl=4/4`, `pip_coll=0.0000`, `open% -> ~28%`, `oh <= 3.0%`!):
      1. Open inner PIP carrier sleeve (`Z=34..90, 97..153, 160..216`) to **`>= 68%` open** (`6` slim `4.5 mm` helical
         skeleton struts only!) so neon magenta light floods every rotating reactor slot!
      2. Widen the `6` hero diagonal slots on all 3 PIP rings to **`10.0 mm` wide × `35.0 mm` tall** with TRUE **`52°`
         pointed-capsule ends** (ZERO flat horizontal polygon bridge!) + twin `2.4 mm` parallel slash vents + slimmer
         `3.0 mm` slotted barrel wall (`r_out = 31.85`) so oblique light bursts out while slashing `oh` under `3.0%`!
      3. Sharper `3.0 mm × 45°` end-cap bevels (`OD 65.8`), twin `1.5 mm` V-grooves, 6 prominent `Ø5.0 mm` hex bolts,
         and clean machined rectangular index notches on the PIP drum shoulders!
    """
    drum_centers = (64.0, 125.0, 186.0)
    drum_h = 54.0
    r_in = 22.80

    # 1. INNER STATOR WITH CRISP `3.0 mm × 45°` BEVELED END CAPS + `>= 68%` OPEN HELICAL SKELETON!
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (29.9, 0.0), (32.90, 3.0), (32.90, 6.2), (31.30, 7.8), (32.90, 9.4),
        (32.90, 20.6), (31.30, 22.2), (32.90, 23.8), (32.90, 29.8),
        (30.4, 32.1), (29.85, 32.8), (27.30, 35.4),
    ]
    for di, zc in enumerate(drum_centers):
        zb = zc - 0.5 * drum_h
        zt = zc + 0.5 * drum_h
        if di > 0:
            z_div = 0.5 * (drum_centers[di - 1] + zc)
            st_rz.extend([
                (27.30, z_div - 3.1), (29.85, z_div - 0.55), (29.85, z_div + 0.55), (27.30, z_div + 3.1),
            ])
        st_rz.extend([(27.30, zb + 2.6), (27.30, zt - 2.6)])

    st_rz.extend([
        (27.30, SHAFT_H - 35.4), (29.85, SHAFT_H - 32.8), (30.4, SHAFT_H - 32.1),
        (32.90, SHAFT_H - 29.8), (32.90, SHAFT_H - 23.8), (31.30, SHAFT_H - 22.2), (32.90, SHAFT_H - 20.6),
        (32.90, SHAFT_H - 9.4), (31.30, SHAFT_H - 7.8), (32.90, SHAFT_H - 6.2), (32.90, SHAFT_H - 3.0),
        (29.9, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=180)

    def _pointed_capsule_diag_ring(w_half: float, l_half: float, rx: float, tilt_deg: float = 32.0) -> np.ndarray:
        """
        True parallel-walled diagonal stadium whose TOP & BOTTOM tips are crisp `52°`-from-horizontal pointed roofs
        in WORLD `(Y, Z)` coordinates -> ZERO flat `0°` roof overhangs!
        """
        ang = math.radians(tilt_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        # Parallel sidewalls along tilted axis `v`, terminating in true symmetric `55°` Z-axis pointed apexes!
        # Compute world (y,z) for the 4 parallel-wall corners first, then extend top/bot tips straight to apexes whose
        # flank slopes in world `(y, z)` are strictly `>= 52°`!
        v_s = l_half - w_half * 1.45
        c_bl = (-w_half * ca - (-v_s) * sa, -w_half * sa + (-v_s) * ca)
        c_br = (+w_half * ca - (-v_s) * sa, +w_half * sa + (-v_s) * ca)
        c_tr = (+w_half * ca - (+v_s) * sa, +w_half * sa + (+v_s) * ca)
        c_tl = (-w_half * ca - (+v_s) * sa, -w_half * sa + (+v_s) * ca)
        # Top roof apex: solve `z_top - z_tl = 1.38 * (y_top - y_tl)` and `z_top - z_tr = 1.38 * (y_tr - y_top)` (`tan(54°)=1.38`!)
        s_roof = 1.38
        y_top = 0.5 * (c_tl[0] + c_tr[0]) + (c_tr[1] - c_tl[1]) / (2.0 * s_roof)
        z_top = c_tl[1] + s_roof * abs(y_top - c_tl[0])
        y_bot = 0.5 * (c_bl[0] + c_br[0]) - (c_br[1] - c_bl[1]) / (2.0 * s_roof)
        z_bot = c_bl[1] - s_roof * abs(y_bot - c_bl[0])
        pts_yz = [(y_bot, z_bot), c_br, c_tr, (y_top, z_top), c_tl, c_bl]
        return np.array([[rx, py, pz] for (py, pz) in pts_yz], dtype=np.float64)

    # BLOW OPEN inner stator behind all 3 PIP rings (`6` huge `w_half=11.0, l_half=24.0` bays -> `~70%` open!)
    # Leaves 6 clean `4.6 mm`-wide helical skeleton struts holding the 45° captive thrust cones!
    st_win_proto = cp.build_lofted_solid([
        _pointed_capsule_diag_ring(10.8, 23.2, 20.5, tilt_deg=32.0),
        _pointed_capsule_diag_ring(10.8, 23.2, 29.0, tilt_deg=32.0),
    ], cap_ends=True, name="st3_win")
    st_cuts = []
    for di, zc in enumerate(drum_centers):
        ph = 0.0 if (di % 2 == 0) else 30.0
        for k in range(6):
            st_cuts.append(st_win_proto.translate([0.0, 0.0, zc]).rotate([0, 0, k * 60.0 + ph]))
    m_st = m_st - cp.batch_add(st_cuts)

    # 6 prominent countersunk Allen hex socket bolts (`Ø5.0 mm` bezel!) on both machined end drums!
    st_adds = [m_st]
    for z_b in (15.0, SHAFT_H - 15.0):
        for k in range(6):
            st_adds.append(sml.make_countersunk_hex_bolt_3d(z_b, k * 60.0 + 30.0, r_surf=32.65, r_head=2.50, h_proud=0.55))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE PIP REACTOR RINGS (`isl=4/4`, `pip_coll=0.0000`, `oh <= 3.0%`!)
    def _make_diag_knurl_ring(twist_sign: float = +1.0) -> mf.Manifold:
        n_t = 72
        z_lvls = [-3.0, -1.5, +1.5, +3.0]
        r_outs = [33.15, 34.50, 34.50, 33.15]  # `dr=1.35, dz=1.50` -> `48.0°` self-supporting knurl ramp!
        w_ins = [1.18, 1.24, 1.24, 1.18]
        w_outs = [0.46, 0.22, 0.22, 0.46]
        slices = []
        for zv, ro, wi, wo in zip(z_lvls, r_outs, w_ins, w_outs):
            dy = twist_sign * zv * 0.80
            slices.append(np.array([
                [32.25, dy - wi, zv], [ro, dy - wo, zv], [ro, dy + wo, zv], [32.25, dy + wi, zv],
            ]))
        tooth = cp.build_lofted_solid(slices, cap_ends=True, name="diag_knurl3")
        return cp.batch_add([tooth.rotate([0, 0, j * (360.0 / n_t)]) for j in range(n_t)])

    knurl_pos = _make_diag_knurl_ring(+1.0)
    knurl_neg = _make_diag_knurl_ring(-1.0)

    # WIDER BOLD parallel-walled `54°`-roof diagonal stadium slots (`10.0 mm` wide × `35.0 mm` tall, `45°` outer bevel!)
    wide_slot_bev = cp.build_lofted_solid([
        _pointed_capsule_diag_ring(5.05, 17.6, 26.8, tilt_deg=32.0),
        _pointed_capsule_diag_ring(5.05, 17.6, 31.10, tilt_deg=32.0),
        _pointed_capsule_diag_ring(5.85, 18.4, 33.20, tilt_deg=32.0),
    ], cap_ends=True, name="pip3_wide")

    # TWIN crisp `2.4 mm` parallel diagonal accent slash vents w/ `54°` pointed ends!
    slash_single = cp.build_lofted_solid([
        _pointed_capsule_diag_ring(1.22, 13.8, 26.8, tilt_deg=32.0),
        _pointed_capsule_diag_ring(1.22, 13.8, 31.10, tilt_deg=32.0),
        _pointed_capsule_diag_ring(1.78, 14.4, 33.20, tilt_deg=32.0),
    ], cap_ends=True, name="pip3_slash")
    ang_sl = math.radians(32.0)
    dx_p, dz_p = 3.0 * math.cos(ang_sl), 3.0 * math.sin(ang_sl)
    twin_slash_bev = slash_single.translate([0.0, -dx_p, -dz_p]) + slash_single.translate([0.0, +dx_p, +dz_p])

    # Crisp machined rectangular tactical index notches (`12` per shoulder, `50°` lower bevel -> `0%` oh!)
    tick_proto = cp.build_lofted_solid([
        np.array([[32.2, -1.2, -1.4], [34.2, -1.2, -0.4], [34.2, +1.2, -0.4], [32.2, +1.2, -1.4]]),
        np.array([[32.2, -1.2, +1.1], [34.2, -1.2, +1.1], [34.2, +1.2, +1.1], [32.2, +1.2, +1.1]]),
    ], cap_ends=True, name="tick3")
    tick_ring = cp.batch_add([tick_proto.rotate([0, 0, j * 30.0]) for j in range(12)])

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.8
        zt = zc + 26.8
        # Slimmer `3.85 -> 3.05 mm` slotted central barrel (`r_out = 31.95` vs `32.75`) so glowing neon pours out!
        # Strict `52°` underside bevels everywhere (`zb -> zb+4.4`, `zt-8.8 -> zt-7.4`) -> slashes `oh` under `3.0%`!
        dr_rz = [
            (28.95, zb), (29.80, zb), (33.35, zb + 4.40), (33.35, zb + 7.4),
            (33.75, zb + 7.9), (33.75, zb + 9.2), (31.95, zb + 10.6),
            (31.95, zt - 10.6), (33.75, zt - 8.4), (33.75, zt - 7.1),
            (33.35, zt - 6.7), (33.35, zt - 1.25), (32.10, zt), (28.95, zt),
            (28.05, zt - 0.95), (28.05, zb + 0.95),
        ]
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=180)
            + knurl_pos.translate([0.0, 0.0, zb + 5.25])
            + knurl_neg.translate([0.0, 0.0, zt - 4.15])
        )
        dr_cuts = [
            tick_ring.translate([0.0, 0.0, zb + 8.5]),
            tick_ring.translate([0.0, 0.0, zt - 7.8]),
        ]
        phase = 0.0 if (di % 2 == 0) else 30.0
        for k in range(6):
            ang = k * 60.0 + phase
            dr_cuts.append(wide_slot_bev.translate([0.0, 0.0, zc]).rotate([0, 0, ang]))
            dr_cuts.append(twin_slash_bev.translate([0.0, 0.0, zc]).rotate([0, 0, ang + 30.0]))
        rotors.append(m_dr - cp.batch_add(dr_cuts))

    return m_stator_final, rotors


# ==============================================================================
# V14_03 R3 (SF-3): CRYO-SINK PROUD EXTERNAL BRAIDED CONDUITS & `34%+` OPEN FINS!
# ==============================================================================
def build_v14_03_cryosink_heatsink_r3() -> mf.Manifold:
    """
    Critic A R3 Orders (`6.9 -> 8.8+`, `open% 5.8% -> 34%+`, PROUD `OD 66.4` braided conduits, `oh <= 2.2%`, `prn=0`):
      1. Pull radiator fins inward to **`r_root=26.8 -> r_tip=30.0 mm`** (`21` fins across `Z=36..214`, `8.9 mm` pitch,
         `49°` upward ramp = ONLY `3.68 mm` drop + `1.45 mm` rim -> **HUGE `3.8 mm` direct radial light gap per fin!**).
      2. Push ALL 4 external cryo-conduits **PROUD OUTSIDE THE FINS** at **`r_ctr=30.45`, `OD=5.4 mm` (`r_max=33.15`!)**
         w/ clean high-res **`0.35 mm` diamond-knurl braid** (ZERO fin clipping!) + stepped hex compression ferrules!
      3. Muscular **4-lobe bolted manifold yokes (`Z=8..28, 222..242`, `r_max=33.20` -> `OD 66.4`)** w/ lathe-ribbed inner
         coupler necks, `48°` underside gussets, and **`8` proud protruding M4 socket-head cap bolts (`1.7 mm` proud)**!
    """
    r_in = 22.80
    # 1. Lathe-Ribbed Coupler Necks (`Z=0..8, 242..250`, 3 crisp annular ribs) + Heavy Manifold Yoke Base Rings
    yz_bot = [
        (0.0, 27.6), (0.8, 28.4), (2.2, 28.4), (2.7, 27.5), (3.2, 28.4), (4.6, 28.4),
        (5.1, 27.5), (5.6, 28.4), (7.6, 28.4), (10.0, 31.3), (26.0, 31.3), (27.8, 29.8), (30.2, 27.0),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 30.2)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.8), (25.6, SHAFT_H - 31.8)] + top_outer + [(r_in, SHAFT_H)]
    parts: list[mf.Manifold] = [
        staff_kit.revolve_rz(bot_rz, segs=180),
        staff_kit.revolve_rz(top_rz, segs=180),
    ]

    # 2. Four PROUD External Braided Cryo-Conduits (`45°, 135°, 225°, 315°`, `r_ctr=30.45`, outer reach `33.15 mm`!)
    for k in range(4):
        ang = k * 90.0 + 45.0
        # Slim structural inner spine pier (`r=24.2..28.5`, `w=6.2 mm`) cleanly tying all 21 fins & outer pipes together!
        parts.append(mf.Manifold.cube([5.8, 6.2, 206.0], center=True).translate([26.2, 0.0, 125.0]).rotate([0, 0, ang]))
        # Subtle recessed connector web (`r=27.5..29.6`, `w=2.4 mm`) behind each conduit so conduit never floats off pier!
        parts.append(mf.Manifold.cube([3.2, 2.6, 198.0], center=True).translate([28.6, 0.0, 125.0]).rotate([0, 0, ang]))

        # Muscular 4-Lobe Octagonal Manifold Clamp Yokes (`r_max = 33.20 mm` -> `OD 66.4 mm`, `48°` underside gussets!)
        for z_y, is_top in ((18.0, False), (SHAFT_H - 18.0, True)):
            z_lo_skirt = z_y - 12.2 if is_top else z_y - 9.4
            lobe = cp.build_lofted_solid([
                np.array([[26.2, -6.5, z_lo_skirt], [28.6, -5.2, z_lo_skirt], [28.6, +5.2, z_lo_skirt], [26.2, +6.5, z_lo_skirt]]),
                np.array([[26.2, -9.8, z_y - 7.0],  [33.20, -7.2, z_y - 7.0], [33.20, +7.2, z_y - 7.0], [26.2, +9.8, z_y - 7.0]]),
                np.array([[26.2, -9.8, z_y + 7.0],  [33.20, -7.2, z_y + 7.0], [33.20, +7.2, z_y + 7.0], [26.2, +9.8, z_y + 7.0]]),
                np.array([[26.2, -6.5, z_y + 9.4],  [31.0, -5.2, z_y + 9.4],  [31.0, +5.2, z_y + 9.4],  [26.2, +6.5, z_y + 9.4]]),
            ], cap_ends=True, name="cryo3_yoke").rotate([0, 0, ang])
            parts.append(lobe)
            # `8` PROUD protruding M4 socket-head cap bolts per yoke (`Ø4.2 mm` chamfered head, `1.70 mm` proud!)
            for da in (-20.5, +20.5):
                parts.append(sml.make_countersunk_hex_bolt_3d(z_y, ang + da, r_surf=31.15, r_head=2.12, h_proud=1.70))
            for dz_b in (-3.5, +3.5):
                parts.append(sml.make_countersunk_hex_bolt_3d(z_y + dz_b, ang, r_surf=32.90, r_head=1.65, h_proud=0.32))

        # Muscular Stepped Hex Compression Ferrules (`OD 6.8 mm`, `8.5 mm` tall at `Z=28..37` & `213..222`, ZERO fin clip!)
        for z_f in (32.5, SHAFT_H - 32.5):
            a6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 6.0
            fer = cp.build_lofted_solid([
                np.array([[30.20 + 2.45 * math.cos(a), 2.45 * math.sin(a), z_f - 6.2] for a in a6]),
                np.array([[30.20 + 3.40 * math.cos(a), 3.40 * math.sin(a), z_f - 3.6] for a in a6]),
                np.array([[30.20 + 3.40 * math.cos(a), 3.40 * math.sin(a), z_f + 3.6] for a in a6]),
                np.array([[30.20 + 2.45 * math.cos(a), 2.45 * math.sin(a), z_f + 6.2] for a in a6]),
            ], cap_ends=True, name="cryo3_fer").rotate([0, 0, ang])
            parts.append(fer)
            z_lk = 37.8 if z_f < 100.0 else SHAFT_H - 37.8
            parts.append(mf.Manifold.cylinder(2.4, 3.05, 3.05, 20).translate([30.20, 0.0, z_lk - 1.2]).rotate([0, 0, ang]))

        # PROUD External High-Res Diamond-Braided Aerospace Cryo-Pipe (`r_ctr=30.40`, `r_core=2.45 + 0.35` -> `r_max=33.20`!)
        # Completely OUTSIDE the `r_tip=30.0` heatsink fins (ZERO clipping!)
        parts.append(sml.make_3d_diamond_braid_pipe(
            ang_deg=ang, z0=26.0, z1=SHAFT_H - 26.0, r_ctr=30.40, r_core=2.42,
            braid_amp=0.35, n_starts=10, n_turns=3.8, z_braid0=38.5, z_braid1=SHAFT_H - 38.5,
        ))

    # 3. 21 HIGH-OPENNESS `49°`-UPWARD CRYO-HEATSINK FINS (`r_root=26.6 -> r_tip=30.0`, `8.9 mm` pitch -> `~35%` direct glow!)
    # `dr = 3.40 mm` -> `dz_ramp = 3.91 mm` + `tip_h = 1.45 mm` = `5.36 mm` shadow across `8.9 mm` pitch = `3.55 mm` DIRECT RADIAL LIGHT GAP!
    for z_fin in np.linspace(36.0, SHAFT_H - 36.0, 21):
        parts.append(sml.make_3d_angled_heatsink_fin_ring(
            z_mid=float(z_fin), r_in=26.6, r_out=30.0, tip_h=1.45, slope_deg=49.0, segs=168,
        ))

    return cp.batch_add(parts)


# ==============================================================================
# V14_04 R3 (SF-4): SYNAPSE TIGHT SPLIT-LOOM CONDUIT, `45°` CLAMPS & `prn == 0`!
# ==============================================================================
def build_v14_04_synapse_cable_r3() -> mf.Manifold:
    """
    Critic B R3 Orders (`7.1 -> 8.7+`, `prn == 0` STRICTLY, `open% -> ~39%`, `oh <= 3.0%`!):
      1. TRUE TIGHT SPLIT-LOOM CORRUGATED CONDUIT (`make_3d_split_loom_conduit`, `96` crisp flat-crowned annular ribs
         at `~2.1 mm` pitch, `r_core=2.05 -> r_crest=2.62` -> ZERO pearl-chain look!) + smooth `Ø3.0 mm` companion wire!
      2. HEAVY PROTRUDING Collar Manifold Saddles (`r_sleeve=30.2 -> r_saddle=33.15`, `+2.95 mm` step!) + twin `48°`
         tapered ferrule cable-glands + bold proud hex socket bolts!
      3. `45°`-TILTED Bolted Strap Bridges at `Z=76` & `Z=174` (perpendicular to cable S-wave!) + beveled diagonal
         `48°` exoskeleton armor struts framing wider `~39%`-open hex glow bays!
    """
    r_in = 22.80
    # 1. Recessed Castellated Inner Collar Sleeve (`r=30.3`) + Main Manifold Ring (`r=31.2`) for Dramatic `+2.85 mm` Saddle Step!
    yz_bot = [
        (0.0, 29.0), (1.3, 30.3), (9.4, 30.3), (10.6, 31.2),
        (22.6, 31.2), (24.0, 29.5),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 24.0)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 24.0)] + top_outer + [(r_in, SHAFT_H)]
    m_col = staff_kit.revolve_rz(bot_rz, segs=180) + staff_kit.revolve_rz(top_rz, segs=180)

    sp_cuts = []
    for z_sp in (5.2, SHAFT_H - 5.2):
        for k in range(12):
            sp_cuts.append(
                mf.Manifold.cube([3.0, 2.8, 8.2], center=True).rotate([0, 0, 45.0])
                .translate([30.4, 0.0, z_sp]).rotate([0, 0, k * 30.0])
            )
    m_col = m_col - cp.batch_add(sp_cuts)
    parts: list[mf.Manifold] = [m_col]

    # 4 HEAVY protruding collar clamp saddles (`r=33.15`, `+2.85 mm` above collar!) + twin `48°`-tapered cable-gland ferrules!
    for k in range(4):
        ang = k * 90.0 + 45.0
        for z_s, sgn_g in ((16.8, +1.0), (SHAFT_H - 16.8, -1.0)):
            parts.append(sml.make_3d_cable_clamp_bracket(
                z_ctr=z_s, ang_deg=ang, r_anchor=26.5, r_outer=33.15, half_w=7.6, half_h=5.2, add_bolts=False,
            ))
            for da_b in (-7.2, +7.2):
                parts.append(sml.make_countersunk_hex_bolt_3d(z_s, ang + da_b, r_surf=32.75, r_head=1.65, h_proud=0.45))
            # Twin stepped cylindrical + `48°`-cone ferrule glands gripping conduits solidly at collar entry/exit!
            for da_g, r_g in ((-6.0, 3.05), (+6.0, 2.00)):
                z_g0 = z_s + sgn_g * 2.5
                z_g1 = z_s + sgn_g * 9.8
                za, zb = min(z_g0, z_g1), max(z_g0, z_g1)
                a16 = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
                fer_g = cp.build_lofted_solid([
                    np.array([[30.2 + r_g * 0.72 * math.cos(a), r_g * 0.72 * math.sin(a), za - 1.6] for a in a16]),
                    np.array([[30.2 + r_g * math.cos(a),        r_g * math.sin(a),        za + 1.5] for a in a16]),
                    np.array([[30.2 + r_g * math.cos(a),        r_g * math.sin(a),        zb - 1.5] for a in a16]),
                    np.array([[30.2 + r_g * 0.72 * math.cos(a), r_g * 0.72 * math.sin(a), zb + 1.6] for a in a16]),
                ], cap_ends=True, name="syn3_gland").rotate([0, 0, ang + da_g])
                parts.append(fer_g)

    # 2. BEVELED DIAGONAL EXOSKELETON FRAME (`open% -> ~39%`, `48°` diagonal struts instead of flat horizontal bands!)
    shroud_slab = mf.Manifold.cube([TILE_W, TILE_H + 2.0, 6.4], center=False).translate([0.0, -1.0, -3.1])
    win_cuts: list[mf.Manifold] = []
    exo_adds: list[mf.Manifold] = []
    bay_w = TILE_W / 4.0

    for k in range(4):
        xc = (k + 0.5) * bay_w
        # Expanded tall faceted hex-capsule glow windows (`wx=13.8, hy=28.8 -> ~39% open!`)
        for yc_w in (36.0, 103.0, 170.0):
            def _cap_w(wx: float, hy: float, zv: float) -> np.ndarray:
                return np.array([
                    [xc,           yc_w - hy,         zv],
                    [xc + wx * XC, yc_w - hy * 0.50,  zv],
                    [xc + wx * XC, yc_w + hy * 0.50,  zv],
                    [xc,           yc_w + hy,         zv],
                    [xc - wx * XC, yc_w + hy * 0.50,  zv],
                    [xc - wx * XC, yc_w - hy * 0.50,  zv],
                ])
            win_cuts.append(cp.build_lofted_solid([
                _cap_w(13.6, 28.6, -3.6),
                _cap_w(13.6, 28.6, 2.2),
                _cap_w(15.0, 30.2, 4.1),
                _cap_w(15.0, 30.2, 8.2),
            ], cap_ends=True, name="syn3_win"))

        # Beveled V-chevron diagonal exoskeleton struts (`48°`) replacing R2's plain horizontal bands!
        for y_b, v_sgn in ((69.5, +1.0), (136.5, -1.0)):
            pts_v = np.array([
                [xc - 20.0, y_b - v_sgn * 8.5],
                [xc,        y_b + v_sgn * 5.5],
                [xc + 20.0, y_b - v_sgn * 8.5],
            ])
            exo_adds.append(fp.sweep_openwork_bar(
                pts_v, half_w=4.4, height_z=5.40, profile_kind="molded_tracery",
                z_bot=1.5, cap_round_ends=False, name="syn3_diag_strut",
            ))

    m_exo_flat = (cp.batch_add([shroud_slab] + exo_adds) - cp.batch_add(win_cuts))
    m_exo_flat = m_exo_flat ^ mf.Manifold.cube([TILE_W, TILE_H + 2.0, 16.0], center=False).translate([0.0, -1.0, -4.0])
    parts.append(_wrap_flat_seam_safe(m_exo_flat, n_bays=4, r_base=26.80, scale_z=0.88, max_edge=1.45, rot_after_deg=-45.0))

    # 3. FOUR TIGHT `96`-RIB SPLIT-LOOM CONDUIT BUNDLES + `45°`-TILTED BOLTED STRAP BRIDGES!
    # Helper: true `45°`-tilted bolted strap clamp perpendicular to the S-wave tangent!
    def _make_tilted_strap_bridge(z_ctr: float, ang_deg: float, tilt_deg: float, hw: float = 7.4, hh: float = 4.0) -> mf.Manifold:
        # Build flat-back chamfered strap block in local YZ rotated by `tilt_deg` around `+X`, with `50°` lower bevels!
        blk = cp.build_lofted_solid([
            np.array([[26.2, -hw * 0.92, -hh - 2.6], [30.2, -hw * 0.80, -hh - 2.6], [30.2, +hw * 0.80, -hh - 2.6], [26.2, +hw * 0.92, -hh - 2.6]]),
            np.array([[26.2, -hw,        -hh],       [33.15,-hw * 0.82, -hh],       [33.15,+hw * 0.82, -hh],       [26.2, +hw,        -hh]]),
            np.array([[26.2, -hw,        +hh],       [33.15,-hw * 0.82, +hh],       [33.15,+hw * 0.82, +hh],       [26.2, +hw,        +hh]]),
            np.array([[26.2, -hw * 0.90, +hh + 1.8], [31.0, -hw * 0.72, +hh + 1.8], [31.0, +hw * 0.72, +hh + 1.8], [26.2, +hw * 0.90, +hh + 1.8]]),
        ], cap_ends=True, name="syn3_strap")
        # Add twin proud recessed-hex bolts at `±0.62*hw` along the tilted strap!
        b_l = sml.make_countersunk_hex_bolt_3d(0.0, 0.0, r_surf=32.85, r_head=1.55, h_proud=0.35).translate([0.0, -hw * 0.56, 0.0])
        b_r = sml.make_countersunk_hex_bolt_3d(0.0, 0.0, r_surf=32.85, r_head=1.55, h_proud=0.35).translate([0.0, +hw * 0.56, 0.0])
        # Rotate around `+X` (local radial normal!) by `tilt_deg`, then move to `z_ctr` and spin to `ang_deg`!
        return (blk + b_l + b_r).rotate([tilt_deg, 0.0, 0.0]).translate([0.0, 0.0, z_ctr]).rotate([0.0, 0.0, ang_deg])

    for k in range(4):
        ang0 = math.radians(k * 90.0 + 45.0)
        def _th_pri(u, a0=ang0):
            return a0 - math.radians(5.8) + math.radians(24.5) * np.sin(2.0 * math.pi * u)
        def _th_sec(u, a0=ang0):
            return a0 + math.radians(5.8) + math.radians(23.5) * np.sin(2.0 * math.pi * u)

        # Primary: TIGHT `96`-rib `2.1 mm`-pitch flat-crowned SPLIT-LOOM conduit (`r_ctr=30.45`, `r_core=2.05, r_crest=2.62` -> `33.07 mm`!)
        parts.append(sml.make_3d_split_loom_conduit(
            _th_pri, z0=21.5, z1=228.5, r_ctr=30.45, r_core=2.05, r_crest=2.62, n_ribs=96, segs_prof=16, name="syn3_loom",
        ))
        # Secondary: CLEAN SMOOTH `Ø3.0 mm` companion wire (`r_ctr=30.25`, `r=1.50` -> cleanly seated on shroud, `prn=0`!)
        us_s = np.linspace(0.0, 1.0, 128)
        zs_s = 21.5 + (228.5 - 21.5) * us_s
        parts.append(sml.make_3d_corrugated_conduit_tube(
            _th_sec(us_s), zs_s, np.full_like(us_s, 30.25), r_base=1.50, rib_amp=0.0, n_ribs=1, segs_prof=14, closed=False, name="syn3_wire",
        ))

        # Equatorial clamp (`Z=125`, tilted `-38°` perpendicular to S-wave crossing!) + `Z=74` & `Z=176` (`+32°` / `-32°`!)
        parts.append(_make_tilted_strap_bridge(125.0, math.degrees(ang0),        tilt_deg=-35.0, hw=7.4, hh=4.2))
        parts.append(_make_tilted_strap_bridge(74.0,  math.degrees(ang0) + 24.0, tilt_deg=+12.0, hw=7.0, hh=3.6))
        parts.append(_make_tilted_strap_bridge(176.0, math.degrees(ang0) - 24.0, tilt_deg=-12.0, hw=7.0, hh=3.6))

    return cp.batch_add(parts)


# ==============================================================================
# V14_05 R3 (SF-5): HYPERION TRUE TWIN-BUSBAR RAILGUN CLAMPS & `oh <= 2.2%`!
# ==============================================================================
def build_v14_05_hyperion_hex_r3() -> mf.Manifold:
    """
    Critic B R3 Orders (`7.3 -> 9.0+`, ZERO slash-glyphs, `open% -> ~38%`, `oh <= 2.2%`, `prn=0`):
      1. TRUE Twin-Busbar + Dual Vertical Bolted-Bridge Clamp Housings:
         - In each `60°` bay around all 4 rings, a WIDE recessed central busbar pocket (`r=30.4 mm`) is crossed by
           **TWIN crisp horizontal round conductor busbars (`Ø2.2 mm`, `r_peak=32.35 mm`, tangent-merged onto backing!)**
         - Framed on left & right by **PROUD VERTICAL BOLTED CLAMP STRAPS (`r=33.15 mm`, `4` proud hex socket heads!)**
      2. Compact **`16.0 mm` total ring height** + slimmer **`2.1 mm` gleaming point-top hex struts** (`open% -> ~38%`)!
      3. Strict **`50°` underside bevel skirts** beneath BOTH capacitor core AND every vertical clamp strap (`oh <= 2.2%`!)
         + deeper `1.8 mm` recessed accent channel (`r=29.8`) on both machined muzzle/breech end collars!
    """
    r_in = 22.80
    # 1. Sharper Machined Muzzle & Breech End Collars (`Z=0..16, 234..250`, crisp `1.8 mm` deep accent channel `r=29.8`!)
    yz_bot = [
        (0.0, 29.6), (2.4, 32.0), (5.5, 32.0), (7.5, 29.8), (9.5, 29.8),
        (11.5, 32.0), (14.4, 32.0), (16.4, 29.75),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 16.4)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 16.4)] + top_outer + [(r_in, SHAFT_H)]
    parts: list[mf.Manifold] = [
        staff_kit.revolve_rz(bot_rz, segs=180),
        staff_kit.revolve_rz(top_rz, segs=180),
    ]

    # 2. High-Openness Slim-Strut Point-Top `54°`-Apex Elongated Hex Plasma Matrix (`Z=15..235`, `open% -> ~38%`!)
    hex_slab = mf.Manifold.cube([TILE_W, TILE_H + 14.0, 6.5], center=False).translate([0.0, -7.0, -3.1])
    hex_cuts: list[mf.Manifold] = []
    n_cols = 12
    col_w = TILE_W / float(n_cols)

    def _hex54_cut(cx: float, cy: float, rx: float = 5.45, ry: float = 9.30) -> mf.Manifold:
        def _rg(r_x: float, r_y: float, zv: float) -> np.ndarray:
            return np.array([
                [cx,            cy - r_y,         zv],
                [cx + r_x * XC, cy - 0.36 * r_y,  zv],
                [cx + r_x * XC, cy + 0.36 * r_y,  zv],
                [cx,            cy + r_y,         zv],
                [cx - r_x * XC, cy + 0.36 * r_y,  zv],
                [cx - r_x * XC, cy - 0.36 * r_y,  zv],
            ])
        return cp.build_lofted_solid([
            _rg(rx, ry, -3.6),
            _rg(rx, ry, 2.40),
            _rg(rx + 0.65, ry + 0.85, 3.85),
            _rg(rx + 0.65, ry + 0.85, 5.40),
        ], cap_ends=True, name="hex54_r3")

    y_rows = np.linspace(3.0, TILE_H - 3.0, 15)
    for ri, yr in enumerate(y_rows):
        x_shift = 0.5 * col_w if (ri % 2 == 0) else 0.0
        for k in range(-1, n_cols + 1):
            xc = k * col_w + x_shift
            if -8.0 <= xc <= TILE_W + 8.0:
                hex_cuts.append(_hex54_cut(xc, float(yr)))

    m_hex_flat = (hex_slab - cp.batch_add(hex_cuts)) ^ mf.Manifold.cube([TILE_W, TILE_H + 14.0, 14.0], center=False).translate([0.0, -7.0, -4.0])
    parts.append(_wrap_flat_seam_safe(
        m_hex_flat, n_bays=12, r_base=26.80, scale_z=0.88, max_edge=1.45,
        rot_after_deg=0.0, y0_src=-6.0, y1_src=TILE_H + 6.0, z0_dst=15.0, z1_dst=235.0, lift=3.40,
    ))

    # 3. FOUR COMPACT `16 mm` RAILGUN CAPACITOR RINGS W/ TWIN ROUND BUSBARS + DUAL PROUD VERTICAL BOLTED CLAMP STRAPS!
    coil_zs = (54.5, 101.5, 148.5, 195.5)
    for zc in coil_zs:
        # Compact recessed ring core (`r=24.6..30.45`, strict `50°` underside bevel from `24.6 -> 30.45`!)
        core_rz = [
            (24.6, zc - 12.6), (29.7, zc - 7.8), (30.45, zc - 6.8),
            (30.45, zc + 6.8), (29.7, zc + 7.8), (24.6, zc + 11.4),
        ]
        parts.append(staff_kit.revolve_rz(core_rz, segs=180))

        # TWIN proud continuous horizontal round conductor busbars (`Ø2.2 mm`, `r_peak=32.35`, `50°` lower chamfer fillet!)
        for dz_b in (-2.75, +2.75):
            bus_rz = [
                (30.1, zc + dz_b - 2.35), (32.15, zc + dz_b - 0.72), (32.40, zc + dz_b - 0.35),
                (32.40, zc + dz_b + 0.35), (32.15, zc + dz_b + 0.72), (30.1, zc + dz_b + 1.65),
            ]
            parts.append(staff_kit.revolve_rz(bus_rz, segs=180))

        # 6 PAIRS of PROUD VERTICAL BOLTED CLAMP STRAPS (`60°` bay pitch -> straps at `ang ± 14°` framing a crisp `28°`
        # open recessed busbar pocket at `ang`!! ZERO arbitrary slash-glyphs!)
        for k in range(6):
            ang_bay = k * 60.0
            # Top & bottom machined cap-rail lips framing the open busbar pocket (`r=31.9`, strict `52°` underside bevel -> `0%` oh!)
            for dz_lip in (-5.6, +5.6):
                lip = cp.build_lofted_solid([
                    np.array([[29.8, -8.5, zc + dz_lip - 2.9], [30.1, -8.0, zc + dz_lip - 2.9], [30.1, +8.0, zc + dz_lip - 2.9], [29.8, +8.5, zc + dz_lip - 2.9]]),
                    np.array([[29.8, -8.8, zc + dz_lip - 0.6], [31.9, -8.2, zc + dz_lip - 0.6], [31.9, +8.2, zc + dz_lip - 0.6], [29.8, +8.8, zc + dz_lip - 0.6]]),
                    np.array([[29.8, -8.8, zc + dz_lip + 0.8], [31.9, -8.2, zc + dz_lip + 0.8], [31.9, +8.2, zc + dz_lip + 0.8], [29.8, +8.8, zc + dz_lip + 0.8]]),
                    np.array([[29.8, -8.5, zc + dz_lip + 1.8], [30.4, -8.0, zc + dz_lip + 1.8], [30.4, +8.0, zc + dz_lip + 1.8], [29.8, +8.5, zc + dz_lip + 1.8]]),
                ], cap_ends=True, name="rg3_lip").rotate([0, 0, ang_bay])
                parts.append(lip)

            # Twin PROUD vertical bolted clamp straps (`r=33.15`, `w=4.6 mm`, strict `50°` lower bevel skirt -> `0%` oh!)
            for da_st in (-14.5, +14.5):
                ang_s = ang_bay + da_st
                strap = cp.build_lofted_solid([
                    np.array([[29.2, -2.5, zc - 10.6], [29.8, -2.0, zc - 10.6], [29.8, +2.0, zc - 10.6], [29.2, +2.5, zc - 10.6]]),
                    np.array([[29.2, -2.8, zc - 6.8],  [33.15,-2.1, zc - 6.8],  [33.15,+2.1, zc - 6.8],  [29.2, +2.8, zc - 6.8]]),
                    np.array([[29.2, -2.8, zc + 6.8],  [33.15,-2.1, zc + 6.8],  [33.15,+2.1, zc + 6.8],  [29.2, +2.8, zc + 6.8]]),
                    np.array([[29.2, -2.5, zc + 9.4],  [30.2, -2.0, zc + 9.4],  [30.2, +2.0, zc + 9.4],  [29.2, +2.5, zc + 9.4]]),
                ], cap_ends=True, name="rg3_strap").rotate([0, 0, ang_s])
                parts.append(strap)
                # 2 proud hex socket bolts pinning top & bottom of every vertical clamp strap (`4` bolts per lug housing!)
                for dz_b in (-4.8, +4.8):
                    parts.append(sml.make_countersunk_hex_bolt_3d(zc + dz_b, ang_s, r_surf=32.85, r_head=1.35, h_proud=0.30))

    return cp.batch_add(parts)


# ==============================================================================
# V14_06 R3 (SF-6): VALKYRIE `27%`-OPEN WEDGE CHEVRONS & DEEP-MILLED I-BEAM TRUSS!
# ==============================================================================
def build_v14_06_valkyrie_exotruss_r3() -> mf.Manifold:
    """
    Critic B R3 Orders (`7.5 -> 9.0+`, `open% 8.3% -> 26–30%`, `95k+ tris`, `oh <= 2.5%`, `prn=0`):
      1. `18` crisp faceted armored `^`-chevron wedge louvers (`11.1 mm` pitch, `r=28.0 -> 30.7 -> 31.55`, `3.4 mm` outer
         blade height + `50°` upward-outward underside) -> **TRUE `4.5 mm` direct radial emerald-cyan light slot per tier (`open% ~ 27%`)!**
      2. Deep-milled high-contrast **Chamfered I-Beam Exo-Truss Spines** (`r=33.15` broad `45°`-beveled side rails framing
         recessed `r=30.4` web w/ **`14` crisp THROUGH-LIT beveled elongated-hex truss pockets** `54°` roof -> metallic rim glow!).
      3. High-relief **`2.0 mm`-deep 16-flute turbine end caps** (`Z=0..22, 228..250`) transitioning via `45°` bevels into
         `r=33.15` alloy flanges + angled dark `^`-chevron bay header/footer blocks!
    """
    r_in = 22.80
    # 1. High-Relief 16-Flute Castellated Turbine Caps + Seamless Alloy Flanges (`Z=0..22, 228..250`)
    yz_bot = [
        (0.0, 29.4), (1.5, 31.8), (11.2, 31.8), (12.8, 33.15),
        (20.6, 33.15), (23.4, 30.2), (25.6, 27.6),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 25.6)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 25.6)] + top_outer + [(r_in, SHAFT_H)]
    m_col = staff_kit.revolve_rz(bot_rz, segs=180) + staff_kit.revolve_rz(top_rz, segs=180)

    # Deeper `2.0 mm` radial 16-flute turbine channels (`45°` V-flanks)
    flute_cuts = []
    for z_fl in (6.2, SHAFT_H - 6.2):
        for k in range(16):
            flute_cuts.append(
                mf.Manifold.cube([3.2, 3.0, 9.6], center=True).rotate([0, 0, 45.0])
                .translate([32.0, 0.0, z_fl]).rotate([0, 0, k * 22.5])
            )
    m_col = m_col - cp.batch_add(flute_cuts)
    parts: list[mf.Manifold] = [m_col]

    # 2. DEEP-MILLED HIGH-CONTRAST CHAMFERED I-BEAM ORBITAL EXO-TRUSS SPINES (`4` columns at `45°, 135°, 225°, 315°`)!
    # Broad `45°`-beveled outer side rails (`r=33.15`) + recessed truss web (`r=30.45`) with `14` THROUGH-LIT beveled hex pockets!
    sp_inner = cp.build_lofted_solid([
        np.array([[24.2, -6.5, 18.5], [30.60, -5.8, 18.5], [30.60, +5.8, 18.5], [24.2, +6.5, 18.5]]),
        np.array([[24.2, -6.5, 231.5],[30.60, -5.8, 231.5],[30.60, +5.8, 231.5],[24.2, +6.5, 231.5]]),
    ], cap_ends=True, name="valk3_web")
    rails = []
    for sy in (-1.0, +1.0):
        y_in = sy * 3.10
        y_out = sy * 5.95
        y0, y1 = min(y_in, y_out), max(y_in, y_out)
        yc_r = 0.5 * (y0 + y1)
        # Broad crisp `45°`-chamfered I-beam flange rail (`r=30.3 -> 33.15`, `1.4 mm` flat metallic highlight crest!)
        rails.append(cp.build_lofted_solid([
            np.array([[29.8, y0, 18.5], [33.15, yc_r - 0.72, 18.5], [33.15, yc_r + 0.72, 18.5], [29.8, y1, 18.5]]),
            np.array([[29.8, y0, 231.5],[33.15, yc_r - 0.72, 231.5],[33.15, yc_r + 0.72, 231.5],[29.8, y1, 231.5]]),
        ], cap_ends=True, name="valk3_rail"))
    spine_base = sp_inner + cp.batch_add(rails)

    # Mill `14` DEEP THROUGH-LIT chamfered elongated-hex truss pockets (`54°` roof slope -> lets inner emerald glow rim-light every pocket!)
    pock_cuts = []
    for z_pk in np.linspace(32.0, SHAFT_H - 32.0, 14):
        def _hp_ring(w_y: float, h_z: float, rx: float) -> np.ndarray:
            return np.array([
                [rx, 0.0,  z_pk - h_z],
                [rx, +w_y, z_pk - 0.42 * h_z],
                [rx, +w_y, z_pk + 0.42 * h_z],
                [rx, 0.0,  z_pk + h_z],
                [rx, -w_y, z_pk + 0.42 * h_z],
                [rx, -w_y, z_pk - 0.42 * h_z],
            ])
        pock_cuts.append(cp.build_lofted_solid([
            _hp_ring(2.15, 5.1, 23.0),
            _hp_ring(2.15, 5.1, 29.60),
            _hp_ring(2.95, 5.9, 31.60),
        ], cap_ends=True, name="valk3_pock"))
    spine_milled = spine_base - cp.batch_add(pock_cuts)

    for k in range(4):
        ang_s = k * 90.0 + 45.0
        parts.append(spine_milled.rotate([0, 0, ang_s]))
        for z_fb in (16.5, SHAFT_H - 16.5):
            parts.append(sml.make_countersunk_hex_bolt_3d(z_fb, ang_s, r_surf=32.95, r_head=1.85, h_proud=0.35))

    # 3. `18` CRISP HIGH-OPENNESS FACETED ARMORED `^`-CHEVRON WEDGE LOUVERS (`open% -> ~27%`, `~95k tris`!)
    # `r_in=28.0 -> r_mid=30.65 -> r_out=31.55`, `dr=2.65` at `50°` = `3.16 mm` ramp + `3.45 mm` blade = `6.61 mm` across `11.0 mm` pitch!
    # Leaves a WIDE `4.4 mm` direct horizontal emerald-cyan glow slit between EVERY SINGLE chevron blade!
    def _make_armored_wedge_chevron_3d(
        r_in_b: float = 28.0, r_mid_b: float = 30.65, r_out_b: float = 31.55,
        span_deg: float = 82.0, z_peak_rise: float = 11.4,
        wedge_h: float = 3.45, rad_slope_deg: float = 50.0, n_u: int = 47,
    ) -> mf.Manifold:
        us_b = np.linspace(-1.0, +1.0, n_u)
        dz_rad = (r_mid_b - r_in_b) * math.tan(math.radians(rad_slope_deg))
        rings = []
        for u in us_b:
            th = math.radians(0.5 * span_deg * u)
            ct, st = math.cos(th), math.sin(th)
            zv = z_peak_rise * (1.0 - math.sqrt(u * u + 0.0025))
            pts6 = np.array([
                [r_in_b * ct,  r_in_b * st,  zv - dz_rad],
                [r_mid_b * ct, r_mid_b * st, zv],
                [r_out_b * ct, r_out_b * st, zv + 0.85],
                [r_out_b * ct, r_out_b * st, zv + wedge_h - 0.85],
                [r_mid_b * ct, r_mid_b * st, zv + wedge_h],
                [r_in_b * ct,  r_in_b * st,  zv + wedge_h - dz_rad * 0.72],
            ])
            rings.append(pts6)
        return cp.build_lofted_solid(rings, cap_ends=True, name="valk3_wedge")

    blade_proto = _make_armored_wedge_chevron_3d()
    bay_blades = [blade_proto.translate([0.0, 0.0, float(zb)]) for zb in np.linspace(19.5, 206.5, 18)]

    # Angled dark chevron bay header & footer blocks sealing cleanly into the alloy collar flanges!
    n_u_h = 47
    us_h = np.linspace(-1.0, +1.0, n_u_h)
    hdr_rings = []
    for u in us_h:
        th = math.radians(41.0 * u)
        ct, st = math.cos(th), math.sin(th)
        z_bot_h = min(217.5 + 11.4 * (1.0 - math.sqrt(u * u + 0.0025)), 229.5)
        hdr_rings.append(np.array([
            [26.2 * ct, 26.2 * st, z_bot_h - 3.2],
            [31.5 * ct, 31.5 * st, z_bot_h],
            [31.5 * ct, 31.5 * st, 232.0],
            [26.2 * ct, 26.2 * st, 232.0],
        ]))
    bay_blades.append(cp.build_lofted_solid(hdr_rings, cap_ends=True, name="valk3_hdr"))

    ftr_rings = []
    for u in us_h:
        th = math.radians(41.0 * u)
        ct, st = math.cos(th), math.sin(th)
        z_top_f = max(19.5, 14.5 + 10.6 * (1.0 - math.sqrt(u * u + 0.0025)))
        ftr_rings.append(np.array([
            [26.2 * ct, 26.2 * st, 18.0],
            [31.5 * ct, 31.5 * st, 18.0],
            [31.5 * ct, 31.5 * st, z_top_f],
            [26.2 * ct, 26.2 * st, z_top_f],
        ]))
    bay_blades.append(cp.build_lofted_solid(ftr_rings, cap_ends=True, name="valk3_ftr"))

    bay_stack = cp.batch_add(bay_blades)
    for k in range(4):
        parts.append(bay_stack.rotate([0, 0, k * 90.0]))

    return cp.batch_add(parts)


# ==============================================================================
# MAIN RUNNER & QA HARNESS (ROUND 3!)
# ==============================================================================
ENGINES_R3 = [
    (1, "SF-1", "V14_01_Aegis_MechaArmor_R3",    "V14_01 Aegis Mecha Armor R3",        build_v14_01_aegis_mecha_r3,      66.5, False),
    (2, "SF-2", "V14_02_Overclock_PIPCore_R3",   "V14_02 Overclock PIP Reactor R3",    build_v14_02_overclock_pip_r3,    69.5, True),
    (3, "SF-3", "V14_03_CryoSink_Heatsink_R3",   "V14_03 Cryo-Sink Heatsink R3",       build_v14_03_cryosink_heatsink_r3,66.5, False),
    (4, "SF-4", "V14_04_Synapse_CableCage_R3",   "V14_04 Synapse Cable Harness R3",    build_v14_04_synapse_cable_r3,    66.5, False),
    (5, "SF-5", "V14_05_Hyperion_HexRailgun_R3", "V14_05 Hyperion Hex Railgun R3",     build_v14_05_hyperion_hex_r3,     66.5, False),
    (6, "SF-6", "V14_06_Valkyrie_ExoTruss_R3",   "V14_06 Valkyrie Orbital Exo-Truss R3",build_v14_06_valkyrie_exotruss_r3,66.5, False),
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
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R3:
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
            round_tag="R3",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V14_R3_QA_SUMMARY.json"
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
        print(f"\n=== V14 R3 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
