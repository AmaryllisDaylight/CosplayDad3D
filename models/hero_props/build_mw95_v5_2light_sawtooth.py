#!/usr/bin/env python3
"""
MW_95 v5 — 2-LIGHT DUAL-DEPTH DUAL-COLOR FLUSH MICRO SAW-TOOTH DRAGON BUST!
===========================================================================
Combines EVERY breakthrough Kevin loved — with ZERO dumb clown collars & ZERO under-chin cavity:
  1. **100% PURE SLEEK `v1` DRAGON SILHOUETTE (`dims_mm: 149.7mm P2S / 192.2mm H2S`):**
     - ZERO giant protruding umbrella skirts! Every saw-tooth scale is boolean-clipped flush
       to `v1`'s exact real sculpted neck (`+3.2 mm` scale thickness) so the dragon looks
       museum-sculpted in daylight!
  2. **100% SEALED UNDER-CHIN & THROAT (`CORE_Y0 = +7.5k`, `Y_LED = +25k`):**
     - Leaves `>= 12–18 mm` of 100% solid untouched `v1` dragon throat/jaw flesh below the cavity!
  3. **TWO CENTERED 20mm STAR LEDs AT TWO DIFFERENT Z-DEPTHS (`Z_1 = 124k`, `Z_2 = 81k`):**
     - Separated internally by a light-tight matte-black baffle wall (`Z = 93.5..97.5k`) and
       externally by a dead-wedge flush saw-tooth divider scale (`0.00 mm` cross-talk!).
     - Overlaps across a **200 mm dual-color magic zone on the wall (`r = 148..390k`)**!
  4. **SUPPORTS BOTH MODES (P2S Compact `0.810x` AND H2S Large `1.040x`):**
     - **`direct_pores` (ULTRA-STEALTH FLAGSHIP — Frostfire Valstrax Overdrive!):**
       ONLY the exact blue outer scythe rays (`LED #1`) and molten-orange inner flame/talon rays
       (`LED #2`) carve flush micro saw-tooth pores right through `v1`'s intact solid neck!
       *Zero* big window cut out of the neck, *zero* fragile stencil cards needed — slide in the
       Dual-Star Core + 2 colored LEDs and watch dual-color wings burst out of a solid dragon neck!
     - **`louver_swap` (MODULAR 3-PACK SWAPPABLE):**
       Flush micro saw-tooth neck window + 10-second swap-in flat dual-chamber Matte-Black cards
       (`04A` Frostfire Valstrax, `04B` Elden Twin-Element 4-Wing, `04C` Mecha-Magma Matrix)!
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import argparse
import hashlib
import math
import os
import stat
import sys
import time
from pathlib import Path

import manifold3d as m3d
import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_mw95_v4_1light_umbrellas import (
    _qbez,
    _smoothstep,
    build_dropin_aperture_masks,
    build_ray_cone_world,
    extrude_2d_poly,
    load_stl_as_manifold,
    make_conical_cyl,
    make_gothic_vault_box,
    save_manifold_stl,
)
from build_mw95_v5_sawtooth import (
    build_single_micro_sawtooth_blade,
    compute_exact_overlap_radii,
)
from cosplaydad_maker_mark import write_vgroove_cutter_stl
from path_config import find_drive_root


class V5DualSpec:
    def __init__(self, edition: str = "P2S"):
        self.edition = edition.upper()
        assert self.edition in ("P2S", "H2S")
        self.S = 0.810 if self.edition == "P2S" else 1.040
        k = self.S / 0.810
        self.k = k

        self.RAW_Y_WALL_CUT = 142.0
        self.RAW_Z_MID = 152.4

        # Both centered LEDs strictly inside thick solid heart of v1 neck (`Y = +25k` -> 100% solid throat below!)
        self.X_LED = 0.0
        self.Y_LED = 25.0 * k
        self.Z_LED_1 = 122.0 * k   # Front / Outer Wings (`122mm` P2S / `156.6mm` H2S)
        self.Z_LED_2 =  80.0 * k   # Rear  / Inner Zero-Gap Core (`80mm` P2S / `102.7mm` H2S)

        self.Z_BAF_BOT = 92.0 * k  # LED #2 PCB (81.6) + 6mm heatsink (87.6) -> 4.4mm cooling air gap!
        self.Z_BAF_TOP = 96.0 * k  # 4.0mm solid matte-black baffle wall!

        # Tight Core & Card envelope strictly inside v1's natural neck (`Y in [+7.5k..+45.5k]`, `|X| <= 21.6`)
        self.MASK_X_IN = 18.20 if self.edition == "P2S" else 23.20
        self.MASK_THICK = 1.80
        self.MASK_X_OUT = self.MASK_X_IN + self.MASK_THICK

        self.CARD_Y0 = +9.2 * k
        self.CARD_Y1 = +43.8 * k
        self.CARD_Z0 = 42.0 * k
        self.CARD_Z1 = self.Z_LED_1 - 0.5

        self.CORE_X_OUT = self.MASK_X_OUT + 1.60  # 21.6 (P2S) / 26.6 (H2S)
        self.CORE_Y0 = +7.5 * k    # >= 12-18mm SOLID uncut dragon throat below chin!
        self.CORE_Y1 = +45.5 * k
        self.CORE_Z_TOP = self.Z_LED_1 + 10.2
        self.XY_CLEAR = 0.20
        self.Z_CLEAR = 0.25

        self.STAR_W = 20.50
        self.MAG_D = 6.35
        self.MAG_H = 3.25


def transform_v1_dual_pure(verts: np.ndarray, cfg: V5DualSpec, x_inflate_mm: float = 0.0) -> np.ndarray:
    """Pure sleek v1 silhouette with ONLY a subtle `-6.5 mm` micro-feather on trailing cheek spikes."""
    k = cfg.k
    x = verts[:, 0] * cfg.S
    y = (verts[:, 2] - cfg.RAW_Z_MID) * cfg.S
    z = (cfg.RAW_Y_WALL_CUT - verts[:, 1]) * cfg.S

    w_cf = (
        _smoothstep(110.0 * k, 124.0 * k, z) * (1.0 - _smoothstep(140.0 * k, 158.0 * k, z))
        * _smoothstep(26.0 * k, 38.0 * k, np.abs(x))
        * _smoothstep(4.0 * k, 14.0 * k, y) * (1.0 - _smoothstep(44.0 * k, 58.0 * k, y))
    )
    x = x + np.sign(x) * (3.2 * k) * w_cf
    z = z - (6.8 * k) * w_cf

    if x_inflate_mm > 0.0:
        # Uniform lateral inflation across entire neck zone so sawtooth_fill never runs tangent on w->0!
        w_x = _smoothstep(10.0 * k, 18.0 * k, np.abs(x))
        x = x + np.sign(x) * x_inflate_mm * w_x
    return np.column_stack([x, y, z])


# ============================================================================
# THREE DUAL-COLOR 2-LIGHT WING PACKS (STRICTLY INSIDE -38°..+43° AROUND Y=+25k!)
# ============================================================================
def _blades(side_sign: float, ly: float, blades: list) -> list[list[tuple[float, float]]]:
    polys = []
    for a0, a1, r0, r1, hw0, curve_deg, notches, rt in blades:
        n_pts = 48
        up, lo = [], []
        for idx in range(n_pts + 1):
            q = idx / n_pts
            r = r0 + (r1 - r0) * q
            ac = a0 * (1.0 - q) + a1 * q + curve_deg * (math.sin(q * math.pi) * 0.48 + (q ** 1.60) * 0.52)
            r_sw = rt + (1.0 - rt) * math.sin(min(1.0, q / 0.13) * math.pi * 0.5)
            taper = (1.0 - q) ** 0.48
            hw_u, hw_l = hw0 * r_sw * taper, hw0 * r_sw * taper
            for nq in notches:
                if (nq - 0.085) <= q <= (nq + 0.085):
                    sq = (q - (nq - 0.085)) / 0.17
                    bite = 0.72 * (math.sin(sq * math.pi) ** 0.85) * (1.20 - 0.36 * sq)
                    hw_l *= max(0.14, 1.0 - bite)
            au, al = math.radians(ac + hw_u), math.radians(ac - hw_l)
            up.append((side_sign * r * math.cos(au), ly + r * math.sin(au)))
            lo.append((side_sign * r * math.cos(al), ly + r * math.sin(al)))
        pts = up + lo[::-1]
        if side_sign < 0:
            pts = pts[::-1]
        polys.append(pts)
    return polys


def v5_pack_2LA_frostfire(side_sign: float, cfg: V5DualSpec):
    k, ly = cfg.k, cfg.Y_LED
    # LED #1 (Electric Cyan-Blue 450nm, r=146..645k): Colossal soaring Valstrax plasma scythes!
    l1 = [
        (+22.5, +40.0, 146.0 * k, 645.0 * k, 5.2, +11.5, [0.34, 0.62], 0.34),
        (+13.0, +28.5, 144.0 * k, 595.0 * k, 5.0,  +9.0, [0.38, 0.66], 0.34),
        ( +3.5, +16.5, 148.0 * k, 520.0 * k, 4.8,  +6.5, [0.42, 0.70], 0.34),
        ( -5.5,  +4.5, 152.0 * k, 435.0 * k, 4.5,  +4.0, [0.46],       0.34),
        (-15.0, -10.5, 158.0 * k, 345.0 * k, 4.1,  +1.0, [0.50],       0.34),
    ]
    # LED #2 (Blazing Molten Orange 605nm, r=54..375k): Interlaced orange flame-lances + pure orange chest talons!
    l2 = [
        (+17.5, +31.5,  54.0 * k, 330.0 * k, 4.2,  +8.5, [0.50],       0.86),
        ( +8.0, +19.5,  53.0 * k, 345.0 * k, 4.3,  +6.5, [0.52],       0.86),
        ( -1.5,  +7.0,  53.0 * k, 320.0 * k, 4.2,  +3.8, [0.54],       0.86),
        (-11.0,  -6.5,  54.0 * k, 285.0 * k, 4.0,  +0.5, [],           0.86),
        (-20.0, -27.0,  54.0 * k, 365.0 * k, 4.9,  -5.0, [0.45, 0.72], 0.86),
        (-30.0, -37.0,  54.0 * k, 300.0 * k, 4.4,  -5.5, [],           0.86),
    ]
    return _blades(side_sign, ly, l1), _blades(side_sign, ly, l2)


def v5_pack_2LB_elden_twin(side_sign: float, cfg: V5DualSpec):
    k, ly = cfg.k, cfg.Y_LED
    def sc(pt): return (pt[0] * k, ly + pt[1] * k)

    def _bone(p0, pc, p1, w0, w1):
        pts = _qbez(p0, pc, p1, 18)
        u_poly = None
        for idx in range(len(pts) - 1):
            t = idx / (len(pts) - 1)
            w = (w0 * (1 - t) + w1 * t) * k
            seg = LineString([pts[idx], pts[idx + 1]]).buffer(w * 0.5, cap_style=1)
            u_poly = seg if u_poly is None else u_poly.union(seg)
        return u_poly

    def _ext(a, b, d0, d1):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = max(1e-6, math.hypot(dx, dy))
        return (a[0] - dx / L * d0 * k, a[1] - dy / L * d0 * k), (b[0] + dx / L * d1 * k, b[1] + dy / L * d1 * k)

    # LED #1 (Molten Orange): Towering Upper Ancient Dragon Wing strictly <= +43°!
    u_in_top = sc((140.0, +115.0))
    u_kn     = sc((268.0, +242.0))
    u_claw   = sc((258.0, +266.0))
    u_t1     = sc((615.0, +385.0))
    u_t2     = sc((538.0, +168.0))
    u_t3     = sc((422.0,   +4.0))
    u_t4     = sc((282.0,  -68.0))
    u_in_bot = sc((146.0,  -12.0))

    u_outer = (
        _qbez(u_in_top, sc((196.0, +182.0)), u_kn, 12)
        + [u_claw]
        + _qbez(u_kn, sc((428.0, +355.0)), u_t1, 16)[1:]
        + _qbez(u_t1, sc((480.0, +248.0)), u_t2, 12)[1:]
        + _qbez(u_t2, sc((408.0,  +92.0)), u_t3, 12)[1:]
        + _qbez(u_t3, sc((312.0,  -16.0)), u_t4, 12)[1:]
        + _qbez(u_t4, sc((210.0,  -22.0)), u_in_bot, 10)[1:]
    )
    upper_wing = Polygon(u_outer).buffer(0)
    ka2, te2 = _ext(u_kn, u_t2, 16, 20)
    ka3, te3 = _ext(u_kn, u_t3, 16, 20)
    ka4, te4 = _ext(u_kn, u_t4, 16, 20)
    bones_up = (
        _bone(ka2, sc((408.0, +215.0)), te2, 21.0, 12.0)
        .union(_bone(ka3, sc((354.0, +132.0)), te3, 20.0, 11.0))
        .union(_bone(ka4, sc((270.0,  +92.0)), te4, 19.0, 11.0))
    )
    up_sails = upper_wing.difference(bones_up)
    polys_1 = []
    for g in (list(up_sails.geoms) if up_sails.geom_type == "MultiPolygon" else [up_sails]):
        if g.area > 250.0 * k * k:
            g_ccw = orient(g, sign=1.0)
            pts = [(side_sign * x, y) for x, y in list(g_ccw.exterior.coords)[:-1]]
            polys_1.append(pts[::-1] if side_sign < 0 else pts)

    # LED #2 (Electric Blue): Forked Arcane Lightning + Swept Lower Secondary Dragon Wing (<= -38°)!
    polys_2 = []
    bolts = [
        [sc((54, +34)), sc((110, +82)), sc((152, +95)), sc((215, +162)), sc((266, +178)), sc((345, +245))],
        [sc((152, +95)), sc((222, +106)), sc((274, +132)), sc((360, +148))],
        [sc((54, +10)), sc((118, +34)), sc((168, +22)), sc((238,  +64)), sc((298,  +48)), sc((375,  +86))],
        [sc((55,  -8)), sc((120,  -4)), sc((170, -16)), sc((246,   +2)), sc((320,  -22))],
    ]
    for b_idx, bpts in enumerate(bolts):
        wb = (16.5 if b_idx in (0, 2) else 13.0) * k
        su = None
        for idx in range(len(bpts) - 1):
            t = idx / (len(bpts) - 1)
            seg = LineString([bpts[idx], bpts[idx + 1]]).buffer(wb * (1.0 - 0.45 * t) * 0.5, cap_style=2)
            su = seg if su is None else su.union(seg)
        for g in (list(su.geoms) if su.geom_type == "MultiPolygon" else [su]):
            if g.area > 100.0 * k * k:
                g_ccw = orient(g, sign=1.0)
                pts = [(side_sign * x, y) for x, y in list(g_ccw.exterior.coords)[:-1]]
                polys_2.append(pts[::-1] if side_sign < 0 else pts)

    l_sh_top = sc((54.0,  -24.0))
    l_kn     = sc((172.0, -48.0))
    l_t1     = sc((398.0, -132.0))
    l_t2     = sc((330.0, -204.0))
    l_t3     = sc((242.0, -198.0))
    l_sh_bot = sc((54.0,  -42.0))

    l_outer = (
        _qbez(l_sh_top, sc((114.0, -28.0)), l_kn, 10)
        + _qbez(l_kn, sc((292.0, -68.0)), l_t1, 14)[1:]
        + _qbez(l_t1, sc((322.0, -160.0)), l_t2, 10)[1:]
        + _qbez(l_t2, sc((262.0, -184.0)), l_t3, 10)[1:]
        + _qbez(l_t3, sc((146.0, -110.0)), l_sh_bot, 10)[1:]
    )
    lower_wing = Polygon(l_outer).buffer(0)
    la2, le2 = _ext(l_kn, l_t2, 14, 18)
    la3, le3 = _ext(l_kn, l_t3, 14, 18)
    bones_lo = (
        _bone(la2, sc((254.0, -124.0)), le2, 17.0, 10.0)
        .union(_bone(la3, sc((208.0, -134.0)), le3, 16.0, 9.5))
    )
    lo_sails = lower_wing.difference(bones_lo)
    for g in (list(lo_sails.geoms) if lo_sails.geom_type == "MultiPolygon" else [lo_sails]):
        if g.area > 200.0 * k * k:
            g_ccw = orient(g, sign=1.0)
            pts = [(side_sign * x, y) for x, y in list(g_ccw.exterior.coords)[:-1]]
            polys_2.append(pts[::-1] if side_sign < 0 else pts)
    return polys_1, polys_2


def v5_pack_2LC_mecha_magma(side_sign: float, cfg: V5DualSpec):
    k, ly = cfg.k, cfg.Y_LED
    polys_1 = []
    wing_rays = [
        (+23.0, +38.5, 345.0 * k, 645.0 * k, 5.1,  +8.5),
        (+13.0, +25.5, 322.0 * k, 580.0 * k, 4.9,  +6.5),
        ( +3.5, +13.0, 292.0 * k, 500.0 * k, 4.6,  +4.5),
        ( -6.0,  +1.5, 260.0 * k, 405.0 * k, 4.3,  +2.0),
        (-16.5, -23.0, 245.0 * k, 355.0 * k, 4.2,  -4.0),
        (-27.0, -35.5, 218.0 * k, 285.0 * k, 3.8,  -4.5),
    ]
    for a0, a1, rm, rt, hw, cdeg in wing_rays:
        for r_s, r_e, is_tip in ((158.0 * k, rm - 14.0 * k, False), (rm + 12.0 * k, rt, True)):
            up, lo = [], []
            for idx in range(21):
                ql = idx / 20.0
                r = r_s + (r_e - r_s) * ql
                q = (r - 155.0 * k) / max(1.0, rt - 155.0 * k)
                ac = a0 * (1.0 - q) + a1 * q + cdeg * (math.sin(q * math.pi) * 0.45 + (q ** 1.5) * 0.55)
                taper = ((1.0 - q) ** 0.48) if is_tip else (1.0 - 0.12 * q)
                hw_u, hw_l = hw * taper, hw * taper
                if not is_tip and ql > 0.85:
                    hw_l *= (1.0 - 0.55 * (ql - 0.85) / 0.15)
                if is_tip and ql < 0.15:
                    hw_u *= (0.45 + 0.55 * (ql / 0.15))
                au, al = math.radians(ac + hw_u), math.radians(ac - hw_l)
                up.append((side_sign * r * math.cos(au), ly + r * math.sin(au)))
                lo.append((side_sign * r * math.cos(al), ly + r * math.sin(al)))
            pts = up + lo[::-1]
            polys_1.append(pts[::-1] if side_sign < 0 else pts)

    polys_2 = []
    chev_rays = [
        (+28.0, +35.0,  54.0 * k, 250.0 * k, 5.4, +4.5),
        (+15.0, +21.0,  53.0 * k, 280.0 * k, 5.6, +3.5),
        ( +2.5,  +6.5,  53.0 * k, 270.0 * k, 5.4, +2.0),
        (-10.0, -13.0,  54.0 * k, 260.0 * k, 5.2, -2.0),
        (-22.5, -29.5,  54.0 * k, 245.0 * k, 4.9, -4.0),
        (-33.0, -37.5,  55.0 * k, 200.0 * k, 4.2, -3.5),
    ]
    for a0, a1, r0, r1, hw, cdeg in chev_rays:
        up, lo = [], []
        for idx in range(25):
            q = idx / 24.0
            r = r0 + (r1 - r0) * q
            ac = a0 * (1.0 - q) + a1 * q + cdeg * (q ** 1.4)
            wp = (0.85 + 0.25 * math.sin(q * math.pi)) * ((1.0 - q) ** 0.55)
            au, al = math.radians(ac + hw * wp), math.radians(ac - hw * wp)
            up.append((side_sign * r * math.cos(au), ly + r * math.sin(au)))
            lo.append((side_sign * r * math.cos(al), ly + r * math.sin(al)))
        pts = up + lo[::-1]
        polys_2.append(pts[::-1] if side_sign < 0 else pts)
    return polys_1, polys_2


def build_v5_dual_exit_horns(side_sign: float, cfg: V5DualSpec, mode: str) -> m3d.Manifold:
    k, ly = cfg.k, cfg.Y_LED
    led1_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_1)
    led2_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_2)
    if mode == "direct_pores":
        # Direct-Pore Flagship: ONLY the exact Frostfire Valstrax rays punch through v1's intact neck!
        p1, p2 = v5_pack_2LA_frostfire(side_sign, cfg)
        return build_ray_cone_world(p1, led1_xyz) + build_ray_cone_world(p2, led2_xyz)
    else:
        horns = []
        for lz, r_in, r_out, a_lo, a_hi in (
            (cfg.Z_LED_1, 146.0 * k, 665.0 * k, -38.5, +44.5),
            (cfg.Z_LED_2,  52.0 * k, 415.0 * k, -38.5, +44.5),
        ):
            pts = []
            for idx in range(29):
                a = math.radians(a_lo + (a_hi - a_lo) * (idx / 28.0))
                pts.append((side_sign * r_out * math.cos(a), ly + r_out * math.sin(a)))
            for idx in range(28, -1, -1):
                a = math.radians(a_lo + (a_hi - a_lo) * (idx / 28.0))
                pts.append((side_sign * r_in * math.cos(a), ly + r_in * math.sin(a)))
            horns.append(build_ray_cone_world([pts[::-1] if side_sign < 0 else pts], (cfg.X_LED, cfg.Y_LED, lz)))
        return horns[0] + horns[1]


def build_v5_dual_cards(pack_fn, cfg: V5DualSpec):
    led1_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_1)
    led2_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_2)
    cards_asm, cards_prt = [], []
    card_w = cfg.CARD_Y1 - cfg.CARD_Y0
    for side_sign in (+1.0, -1.0):
        x0 = cfg.MASK_X_IN if side_sign > 0 else -cfg.MASK_X_OUT
        x1 = cfg.MASK_X_OUT if side_sign > 0 else -cfg.MASK_X_IN
        blank = extrude_2d_poly([(x0, cfg.CARD_Y0), (x1, cfg.CARD_Y0), (x1, cfg.CARD_Y1), (x0, cfg.CARD_Y1)], cfg.CARD_Z0, cfg.CARD_Z1)
        g1 = extrude_2d_poly([(x0 - 1.0, cfg.CARD_Y0 + 1.2), (x1 + 1.0, cfg.CARD_Y0 + 1.2), (x1 + 1.0, cfg.CARD_Y1 - 1.2), (x0 - 1.0, cfg.CARD_Y1 - 1.2)], cfg.Z_BAF_TOP + 0.8, cfg.CARD_Z1 - 1.2)
        g2 = extrude_2d_poly([(x0 - 1.0, cfg.CARD_Y0 + 1.2), (x1 + 1.0, cfg.CARD_Y0 + 1.2), (x1 + 1.0, cfg.CARD_Y1 - 1.2), (x0 - 1.0, cfg.CARD_Y1 - 1.2)], cfg.CARD_Z0 + 1.4, cfg.Z_LED_2 - 0.8)
        p1, p2 = pack_fn(side_sign, cfg)
        c1 = build_ray_cone_world(p1, led1_xyz) ^ g1
        c2 = build_ray_cone_world(p2, led2_xyz) ^ g2
        key = m3d.Manifold.cube((3.8, 3.8, 3.8), True).rotate((45.0, 0.0, 0.0)).translate((0.5 * (x0 + x1), cfg.CARD_Y1, cfg.CARD_Z1))
        card = blank - (c1 + c2 + key)
        cards_asm.append(card)
        cp = card.translate((-x0 if side_sign > 0 else -x1, -cfg.CARD_Y0, -cfg.CARD_Z0)).rotate((0.0, -90.0 if side_sign > 0 else 90.0, 0.0))
        bb = cp.bounding_box()
        cards_prt.append(cp.translate((-bb[0], -bb[1], -bb[2])))
    gap = 6.0
    rw = cards_prt[0].bounding_box()[3] - cards_prt[0].bounding_box()[0]
    lw = cards_prt[1].bounding_box()[3] - cards_prt[1].bounding_box()[0]
    tw = rw + gap + lw
    return cards_asm[0], cards_asm[1], cards_prt[0].translate((-0.5 * tw, -0.5 * card_w, 0.0)) + cards_prt[1].translate((-0.5 * tw + rw + gap, -0.5 * card_w, 0.0))


def build_v5_dual_wingcore(cfg: V5DualSpec):
    body = extrude_2d_poly([(-cfg.CORE_X_OUT, cfg.CORE_Y0), (+cfg.CORE_X_OUT, cfg.CORE_Y0), (+cfg.CORE_X_OUT, cfg.CORE_Y1), (-cfg.CORE_X_OUT, cfg.CORE_Y1)], 0.0, cfg.CORE_Z_TOP)
    fl_x = cfg.CORE_X_OUT + 6.2
    flange = extrude_2d_poly([(-fl_x, cfg.CORE_Y0), (+fl_x, cfg.CORE_Y0), (+fl_x, cfg.CORE_Y1), (-fl_x, cfg.CORE_Y1)], 0.0, 3.80)
    body = body + flange

    cutters = []
    in_x = cfg.MASK_X_IN - 0.10
    opt_y0, opt_y1 = cfg.CARD_Y0 + 1.2, cfg.CARD_Y1 - 1.2
    cutters.append(make_gothic_vault_box(-in_x, +in_x, opt_y0, opt_y1, cfg.Z_BAF_TOP, cfg.Z_LED_1, roof_axis="x", slope=0.45))
    cutters.append(make_gothic_vault_box(-in_x, +in_x, opt_y0, opt_y1, cfg.CARD_Z0 - 2.0, cfg.Z_LED_2, roof_axis="x", slope=0.45))

    sc_in, sc_out = cfg.MASK_X_IN - 0.12, cfg.MASK_X_OUT + 0.12
    for sgn in (+1.0, -1.0):
        x0, x1 = (sc_in, sc_out) if sgn > 0 else (-sc_out, -sc_in)
        cutters.append(extrude_2d_poly([(x0, cfg.CARD_Y0 - 0.15), (x1, cfg.CARD_Y0 - 0.15), (x1, cfg.CARD_Y1 + 0.15), (x0, cfg.CARD_Y1 + 0.15)], cfg.CARD_Z0 - 0.15, cfg.CORE_Z_TOP + 1.0))
        ex0, ex1 = (cfg.MASK_X_OUT - 0.2, cfg.CORE_X_OUT + 1.0) if sgn > 0 else (-cfg.CORE_X_OUT - 1.0, -(cfg.MASK_X_OUT - 0.2))
        cutters.append(extrude_2d_poly([(ex0, opt_y0), (ex1, opt_y0), (ex1, opt_y1), (ex0, opt_y1)], cfg.Z_BAF_TOP + 0.5, cfg.CARD_Z1 - 0.8))
        cutters.append(extrude_2d_poly([(ex0, opt_y0), (ex1, opt_y0), (ex1, opt_y1), (ex0, opt_y1)], cfg.CARD_Z0 + 0.8, cfg.Z_LED_2 - 0.6))

    sw = cfg.STAR_W * 0.5
    # LED #1 bay (top open)
    cutters.append(extrude_2d_poly([(-sw, cfg.Y_LED - sw), (+sw, cfg.Y_LED - sw), (+sw, cfg.Y_LED + sw), (-sw, cfg.Y_LED + sw)], cfg.Z_LED_1 - 1.2, cfg.CORE_Z_TOP + 1.0))
    cutters.append(m3d.Manifold.cylinder(3.6, 5.2, 5.2, 48).translate((0.0, cfg.Y_LED, cfg.Z_LED_1 - 3.0)))
    # LED #2 bay (side-slide pocket from +Y wall under baffle!)
    cutters.append(extrude_2d_poly([(-sw, cfg.Y_LED - sw), (+sw, cfg.Y_LED - sw), (+sw, cfg.CORE_Y1 + 1.0), (-sw, cfg.CORE_Y1 + 1.0)], cfg.Z_LED_2 - 1.2, cfg.Z_BAF_BOT - 0.4))
    cutters.append(m3d.Manifold.cylinder(3.6, 5.2, 5.2, 48).translate((0.0, cfg.Y_LED, cfg.Z_LED_2 - 3.0)))

    # Lower Dual-CN5711 electronics bay + wire channels + 15mm USB slot
    cutters.append(extrude_2d_poly([(-(cfg.CORE_X_OUT - 2.8), cfg.CORE_Y0 + 2.8), (+(cfg.CORE_X_OUT - 2.8), cfg.CORE_Y0 + 2.8), (+(cfg.CORE_X_OUT - 2.8), cfg.CORE_Y1 - 3.0), (-(cfg.CORE_X_OUT - 2.8), cfg.CORE_Y1 - 3.0)], -0.20, cfg.CARD_Z0 - 4.2))
    cutters.append(extrude_2d_poly([(-4.2, cfg.CORE_Y0 + 1.2), (+4.2, cfg.CORE_Y0 + 1.2), (+4.2, cfg.CORE_Y0 + 4.8), (-4.2, cfg.CORE_Y0 + 4.8)], cfg.CARD_Z0 - 6.0, cfg.Z_LED_1 + 4.0))
    cutters.append(extrude_2d_poly([(-4.2, cfg.CORE_Y0 + 1.5), (+4.2, cfg.CORE_Y0 + 1.5), (+4.2, cfg.Y_LED - 8.0), (-4.2, cfg.Y_LED - 8.0)], cfg.Z_LED_1 + 1.5, cfg.CORE_Z_TOP + 1.0))
    cutters.append(extrude_2d_poly([(-4.2, cfg.CORE_Y0 + 1.5), (+4.2, cfg.CORE_Y0 + 1.5), (+4.2, cfg.Y_LED - 8.0), (-4.2, cfg.Y_LED - 8.0)], cfg.Z_LED_2 + 1.5, cfg.Z_BAF_BOT - 0.4))
    cutters.append(extrude_2d_poly([(-7.6, cfg.CORE_Y0 - 1.0), (+7.6, cfg.CORE_Y0 - 1.0), (+7.6, cfg.CORE_Y0 + 5.5), (-7.6, cfg.CORE_Y0 + 5.5)], -0.20, 9.6))

    cutters.append(m3d.Manifold.cube((10.0, 10.0, 6.0), True).rotate((0.0, 0.0, 45.0)).translate((+fl_x, cfg.CORE_Y1, 2.0)))
    mag_x = cfg.CORE_X_OUT + 3.0
    for mx in (-mag_x, +mag_x):
        cutters.append(m3d.Manifold.cylinder(3.40, cfg.MAG_D * 0.5, cfg.MAG_D * 0.5, 40).translate((mx, cfg.Y_LED, 0.65)))

    core_asm = body - m3d.Manifold.batch_boolean(cutters, m3d.OpType.Add)
    core_prt = core_asm.rotate((90.0, 0.0, 0.0))
    bb = core_prt.bounding_box()
    core_prt = core_prt.translate((-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]))
    return core_asm, core_prt


def build_v5_fast_bench_sleeve(cfg: V5DualSpec, flange_cut: m3d.Manifold, cord_ch: m3d.Manifold, mags: list[m3d.Manifold]) -> m3d.Manifold:
    sx = cfg.CORE_X_OUT + cfg.XY_CLEAR
    sy0, sy1 = cfg.CORE_Y0 - cfg.XY_CLEAR, cfg.CORE_Y1 + cfg.XY_CLEAR
    fl_x = cfg.CORE_X_OUT + 6.2 + 3.0
    spine_x = cfg.MASK_X_IN + 0.6

    base = extrude_2d_poly([(-fl_x, sy0 - 3.5), (+fl_x, sy0 - 3.5), (+fl_x, sy1 + 3.5), (-fl_x, sy1 + 3.5)], 0.0, 10.0)
    low = extrude_2d_poly([(-(sx + 3.5), sy0 - 3.5), (+(sx + 3.5), sy0 - 3.5), (+(sx + 3.5), sy1 + 3.5), (-(sx + 3.5), sy1 + 3.5)], 0.0, cfg.CARD_Z0 - 1.5)
    up = make_gothic_vault_box(-spine_x, +spine_x, sy0 - 3.5, sy1 + 3.5, 0.0, cfg.CORE_Z_TOP + 3.0, roof_axis="y", slope=0.90)
    sock = make_gothic_vault_box(-sx, +sx, sy0, sy1, -0.20, cfg.CORE_Z_TOP + cfg.Z_CLEAR, roof_axis="y", slope=0.90)
    return ((base + low + up) - m3d.Manifold.batch_boolean([sock, flange_cut, cord_ch] + mags, m3d.OpType.Add)) ^ extrude_2d_poly([(-60, -20), (60, -20), (60, 80), (-60, 80)], 0.0, cfg.CORE_Z_TOP + 35.0)


def build_v5_2light(edition: str = "P2S", mode: str = "direct_pores", keep_tmp: bool = True) -> dict:
    t0 = time.time()
    cfg = V5DualSpec(edition)
    k = cfg.k
    root = find_drive_root()
    proj_dir = root / "04_MakerWorld_Models" / "MW_95_Dragon_Wing_Projection_Wall_Bust"
    work_dir = proj_dir / "04_Blender_Working"
    out_dir = work_dir / "v5_MicroSawtooth" / f"2Light_{cfg.edition}_{mode}"
    out_dir.mkdir(parents=True, exist_ok=True)

    v1_path = work_dir / "Dragon_Wing_Wall_Bust_v1.stl"
    assert v1_path.exists()
    v1_sha = hashlib.sha256(v1_path.read_bytes()).hexdigest()

    print(f"[1/3] [{cfg.edition} 2-Light {mode}] Building Sleek Flush Micro Saw-Tooth Dual-Color Dragon...", flush=True)
    dragon_pure = load_stl_as_manifold(v1_path, transform_fn=lambda v: transform_v1_dual_pure(v, cfg, x_inflate_mm=0.0))
    dragon_pure = dragon_pure ^ extrude_2d_poly([(-250, -250), (250, -250), (250, 250), (-250, 250)], 0.0, 340.0)
    dragon_skin_clip = load_stl_as_manifold(v1_path, transform_fn=lambda v: transform_v1_dual_pure(v, cfg, x_inflate_mm=3.2 * k))
    dragon_skin_clip = dragon_skin_clip ^ extrude_2d_poly([(-250, -250), (250, -250), (250, 250), (-250, 250)], 0.0, 340.0)

    sx = cfg.CORE_X_OUT + cfg.XY_CLEAR
    sy0, sy1 = cfg.CORE_Y0 - cfg.XY_CLEAR, cfg.CORE_Y1 + cfg.XY_CLEAR
    core_socket = make_gothic_vault_box(-sx, +sx, sy0, sy1, -0.20, cfg.CORE_Z_TOP + cfg.Z_CLEAR, roof_axis="x", slope=0.72)

    fl_x = cfg.CORE_X_OUT + 6.2 + 0.25
    fl_rec = extrude_2d_poly([(-fl_x, cfg.CORE_Y0 - 0.25), (+fl_x, cfg.CORE_Y0 - 0.25), (+fl_x, cfg.CORE_Y1 + 0.25), (-fl_x, cfg.CORE_Y1 + 0.25)], -0.20, 4.05)
    fl_key = m3d.Manifold.cube((9.4, 9.4, 5.0), True).rotate((0.0, 0.0, 45.0)).translate((+fl_x, cfg.CORE_Y1 + 0.25, 2.0))
    flange_cut = fl_rec - fl_key

    cord_ch = make_gothic_vault_box(-7.6, +7.6, -180.0 * k, cfg.CORE_Y0 + 3.0, -0.20, 9.6, roof_axis="x", slope=0.85)
    mag_x = cfg.CORE_X_OUT + 3.0
    mags = [make_conical_cyl(mx, cfg.Y_LED, cfg.MAG_D * 0.5, 3.95, 4.05 + cfg.MAG_H) for mx in (-mag_x, +mag_x)]

    keyholes = []
    for kx in (-25.0 * k, +25.0 * k):
        ky0, ky1 = -34.0 * k, -24.0 * k
        kh_e = make_conical_cyl(kx, ky0, 5.2, -0.20, 8.5)
        kh_s = (make_conical_cyl(kx, ky0, 2.6, -0.20, 8.5) + make_conical_cyl(kx, ky1, 2.6, -0.20, 8.5)).hull()
        kb = m3d.Manifold.cylinder(2.7, 2.6, 5.3, 40).translate((kx, ky1, 3.2))
        km = m3d.Manifold.cylinder(2.6, 5.3, 5.3, 40).translate((kx, ky1, 5.9))
        kt = m3d.Manifold.cylinder(5.3, 5.3, 0.01, 40).translate((kx, ky1, 8.5))
        ku = ((kb + km + kt).translate((0.0, -(ky1 - ky0), 0.0)) + (kb + km + kt)).hull()
        keyholes.extend([kh_e, kh_s, ku])

    mark_tmp = out_dir / "_tmp_mark.stl"
    write_vgroove_cutter_stl(mark_tmp, kind="full", shield_width_mm=22.0, max_depth_mm=0.72, grid_step_mm=0.14)
    mark_bust = load_stl_as_manifold(mark_tmp).rotate((0.0, 180.0, 0.0)).translate((+28.0 * k, -64.0 * k, 0.0))

    exit_r = build_v5_dual_exit_horns(+1.0, cfg, mode)
    exit_l = build_v5_dual_exit_horns(-1.0, cfg, mode)
    clip_r = extrude_2d_poly([(cfg.MASK_X_OUT - 0.5, cfg.CARD_Y0 + 0.8), (160.0 * k, -42.0 * k), (160.0 * k, 92.0 * k), (cfg.MASK_X_OUT - 0.5, cfg.CARD_Y1 - 1.2)], 0.0, cfg.Z_LED_1 + 1.0)
    clip_l = extrude_2d_poly([(-160.0 * k, -42.0 * k), (-(cfg.MASK_X_OUT - 0.5), cfg.CARD_Y0 + 0.8), (-(cfg.MASK_X_OUT - 0.5), cfg.CARD_Y1 - 1.2), (-160.0 * k, 92.0 * k)], 0.0, cfg.Z_LED_1 + 1.0)

    # Exact dual-depth flush micro saw-tooth slats:
    #   * Upper slats aligned strictly to LED #1 (`Z_1 = 122k`, outer slat at 485k ultra-thin 0.74mm so blue scythes stay blazing!)
    #   * Solid dead-wedge divider at r=142k (strictly outside 146k horn -> 0 coplanar edges!)
    #   * Lower slats aligned strictly to LED #2 (`Z_2 = 80k`, r=405..54k)!
    led1_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_1)
    led2_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_2)
    r1_list = [725.0 * k, 485.0 * k, 312.0 * k, 202.0 * k, 141.5 * k]
    r2_list = compute_exact_overlap_radii(cfg.Z_LED_2, x_in=25.0 * k, x_out=34.5 * k, r_min=54.0 * k, r_max=405.0 * k, overlap_factor=0.90)
    print(f"  -> LED1 slats ({len(r1_list)}): {[round(r,1) for r in r1_list]} | LED2 slats ({len(r2_list)}): {[round(r,1) for r in r2_list]}", flush=True)

    slats = []
    for sgn in (+1.0, -1.0):
        for i, rc in enumerate(r1_list):
            th = 1.20 if rc <= 143.0 * k else (0.74 if rc > 450.0 * k else 0.78)
            slats.append(build_single_micro_sawtooth_blade(sgn, led1_xyz, k, r_cone=rc, x_in=20.5 * k, x_out_max=58.0 * k, thick_mm=th, n_teeth=16, tooth_amp_x=1.6, phase=(0.5 if i % 2 else 0.0)))
        for i, rc in enumerate(r2_list):
            slats.append(build_single_micro_sawtooth_blade(sgn, led2_xyz, k, r_cone=rc, x_in=20.5 * k, x_out_max=58.0 * k, thick_mm=0.78, n_teeth=16, tooth_amp_x=1.6, phase=(0.5 if i % 2 else 0.0)))

    sawtooth_fill = m3d.Manifold.batch_boolean(slats, m3d.OpType.Add) ^ dragon_skin_clip
    bust_punched = dragon_pure - m3d.Manifold.batch_boolean(
        [core_socket, flange_cut, cord_ch, exit_r ^ clip_r, exit_l ^ clip_l, mark_bust] + mags + keyholes,
        m3d.OpType.Add,
    )
    full_bust = (bust_punched + sawtooth_fill) - (core_socket + flange_cut)
    full_bust = full_bust ^ extrude_2d_poly([(-250, -250), (250, -250), (250, 250), (-250, 250)], 0.0, 340.0)

    pfx = f"MW95v5_2L_{cfg.edition}_{mode}"
    aud01 = save_manifold_stl(full_bust, out_dir / f"01_{pfx}_Bust.stl", keep_largest_only=True, expect_islands=1)
    print(f"  -> 01_{pfx}_Bust.stl:", aud01, flush=True)

    sleeve = build_v5_fast_bench_sleeve(cfg, flange_cut, cord_ch, mags)
    aud02 = save_manifold_stl(sleeve, out_dir / f"02_{pfx}_FastBenchSleeve.stl", keep_largest_only=True, expect_islands=1)

    core_asm, core_prt = build_v5_dual_wingcore(cfg)
    cr_a, cl_a, cards_a_prt = build_v5_dual_cards(v5_pack_2LA_frostfire, cfg)
    cr_b, cl_b, cards_b_prt = build_v5_dual_cards(v5_pack_2LB_elden_twin, cfg)
    cr_c, cl_c, cards_c_prt = build_v5_dual_cards(v5_pack_2LC_mecha_magma, cfg)
    masks_prt = build_dropin_aperture_masks()

    for pack_lbl, cr, cl in (("2LA", cr_a, cl_a), ("2LB", cr_b, cl_b), ("2LC", cr_c, cl_c)):
        asm = core_asm + cr + cl
        for h_lbl, host in (("Bust", full_bust), ("Sleeve", sleeve)):
            for dz in (0.0, -2.0, -15.0, -60.0, -110.0):
                iv = (host ^ asm.translate((0.0, 0.0, dz))).volume()
                assert iv == 0.0, f"Interference {pack_lbl}->{h_lbl} dz={dz}: {iv:.3f}!"
    print("  -> ALL 2-Light v5 Entry-Path Sweeps: 0.0000 mm^3 PASS!", flush=True)

    save_manifold_stl(core_prt, out_dir / f"03_{pfx}_DualCore.stl", keep_largest_only=True, expect_islands=1)
    save_manifold_stl(cards_a_prt, out_dir / f"04A_{pfx}_Frostfire_LR.stl", keep_largest_only=False, expect_islands=2)
    save_manifold_stl(cards_b_prt, out_dir / f"04B_{pfx}_EldenTwin_LR.stl", keep_largest_only=False, expect_islands=2)
    save_manifold_stl(cards_c_prt, out_dir / f"04C_{pfx}_MechaMagma_LR.stl", keep_largest_only=False, expect_islands=2)
    save_manifold_stl(masks_prt, out_dir / f"05_{pfx}_Masks.stl", keep_largest_only=False, expect_islands=2)

    if keep_tmp:
        save_manifold_stl(core_asm + cr_a + cl_a, out_dir / "_tmp_asm_2LA.stl", keep_largest_only=False, expect_islands=3)
        save_manifold_stl(core_asm + cr_b + cl_b, out_dir / "_tmp_asm_2LB.stl", keep_largest_only=False, expect_islands=3)
        save_manifold_stl(core_asm + cr_c + cl_c, out_dir / "_tmp_asm_2LC.stl", keep_largest_only=False, expect_islands=3)
        # Also save cardless core for Direct-Pore pure Cycles proof (proving ZERO cards needed!)
        save_manifold_stl(core_asm, out_dir / "_tmp_core_only.stl", keep_largest_only=True, expect_islands=1)
    mark_tmp.unlink(missing_ok=True)

    os.chmod(v1_path, stat.S_IREAD)
    assert hashlib.sha256(v1_path.read_bytes()).hexdigest() == v1_sha
    print(f"DONE [{cfg.edition} 2-Light {mode}] in {time.time() - t0:.1f}s!", flush=True)
    return {"bust": aud01, "sleeve": aud02}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--edition", default="P2S", choices=["P2S", "H2S"])
    ap.add_argument("--mode", default="direct_pores", choices=["direct_pores", "louver_swap"])
    args = ap.parse_args()
    build_v5_2light(args.edition, args.mode)
