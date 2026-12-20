#!/usr/bin/env python3
"""
MW_95 v4 (Track 2: 2-LIGHT DUAL-DEPTH DUAL-COLOR SCALE-UMBRELLA DRAGON BUST)
=============================================================================
Kevin's Dream Architecture — TWO Centered 20mm Star LEDs at TWO DIFFERENT Z-Depths!
  - **LED #1 (Front / High Z = 124k):** Projects BOTH sides (`r = 148k .. 655k` — ~4.3ft P2S / ~5.5ft H2S!)
    through the UPPER neck scale-umbrella zone!
  - **LED #2 (Rear / Low Z = 81k):** Projects BOTH sides (`r = 55k .. 390k` — ZERO GAP from the neck!!)
    through the LOWER neck scale-umbrella zone!
  - **100% SEPARATED INSIDE THE NECK -> 200mm WIDE OVERLAP MAGIC ZONE ON THE WALL (`r = 148..390k`):**
    * Inside the dragon's neck (`X = 36..68k`), an armored Dragon Scale-Umbrella Divider Row sits right in
      the optical dead-wedge between LED #1 and LED #2 (`0.00mm` cross-talk, `0.00mm` cross-shadow!).
    * Outside on the wall (`Z = 0`), BOTH colors overlap across an 8-inch magic zone (`Blue + Orange =
      Searing White-Hot Fire`, `Orange + Blue = Elden Twin-Element Lightning`, `Crimson + Gold = Magma Core`!)
  - **10-SECOND SWAP-IN UNIFIED DUAL-CHAMBER FLAT STENCIL CARDS (1 pair per theme, ~10 min print, 0 supports!):**
    * **Pack 2L-A (`Frostfire Valstrax Overdrive`):** Electric Blue outer katana scythes + Molten Orange
      inner jagged dragon-fire blades & chest talons!
    * **Pack 2L-B (`Elden Lord Twin-Element 4-Wing`):** Towering Molten Orange arched serrated upper dragon
      wings + Electric Sapphire-Blue lower secondary dragon wings AND crackling blue inner lightning veins!
    * **Pack 2L-C (`Mecha-Valstrax / Volcanic Magma Matrix`):** Colossal segmented outer plasma/crimson wings
      + razor-crisp inner glowing solar-gold / orange directional chevron afterburners!

Supports BOTH printer editions cleanly via `--edition P2S` (`0.810x`) and `--edition H2S` (`1.040x`)!
"""

from __future__ import annotations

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
    _ccw_contours,
    _qbez,
    _smoothstep,
    build_dropin_aperture_masks,
    build_ray_cone_world,
    build_sculpted_dragon_scale_row,
    extrude_2d_poly,
    load_stl_as_manifold,
    make_conical_cyl,
    make_gothic_vault_box,
    save_manifold_stl,
)
from cosplaydad_maker_mark import write_vgroove_cutter_stl
from path_config import find_drive_root


# ============================================================================
# 1. DUAL-LIGHT EDITION SPEC (P2S COMPACT vs. H2S LARGE!)
# ============================================================================
class DualEditionSpec:
    def __init__(self, edition: str = "P2S"):
        self.edition = edition.upper()
        assert self.edition in ("P2S", "H2S")
        self.S = 0.810 if self.edition == "P2S" else 1.040
        k = self.S / 0.810  # 1.000 P2S, 1.284 H2S Large

        self.RAW_Y_WALL_CUT = 142.0
        self.RAW_Z_MID = 152.4
        self.k = k

        # TWO centered 20mm Star LEDs at TWO DIFFERENT Z depths!
        self.X_LED = 0.0
        self.Y_LED = 18.0 * k
        self.Z_LED_1 = 124.0 * k   # Front / Outer Towering Wings (`124mm` P2S / `159.2mm` H2S)
        self.Z_LED_2 = 81.0 * k    # Rear  / Inner Zero-Gap Core  (`81mm`  P2S / `104.0mm` H2S)

        # Light-tight internal matte-black baffle wall between LED #1 and LED #2 chambers
        self.Z_BAF_BOT = 93.5 * k  # LED #2 PCB (82.6) + 6mm heatsink (88.6) -> 4.9mm air clearance below baffle!
        self.Z_BAF_TOP = 97.5 * k  # 4.0mm light-tight baffle wall!

        # Unified flat Matte-Black stencil card planes (`1` L/R pair covers BOTH LED #1 & LED #2!)
        self.MASK_X_IN = 19.20 if self.edition == "P2S" else 24.00
        self.MASK_THICK = 1.80
        self.MASK_X_OUT = self.MASK_X_IN + self.MASK_THICK

        self.CARD_Y0 = -1.5 * k    # Raised cleanly so ZERO black corner ever peeks under the jaw!
        self.CARD_Y1 = +45.5 * k
        self.CARD_Z0 = 42.0 * k    # Covers LED #2 down to r=55k (Z=51.5k) with rock-solid frame margin!
        self.CARD_Z1 = self.Z_LED_1 - 0.5  # 123.5k

        # Core Chassis envelope (strictly buried inside dragon neck!)
        self.CORE_X_OUT = self.MASK_X_OUT + 1.80
        self.CORE_Y0 = -3.5 * k
        self.CORE_Y1 = +47.5 * k
        self.CORE_Z_TOP = self.Z_LED_1 + 10.2  # 134.2k (LED #1 heatsink sits at 127.2..133.5k!)
        self.XY_CLEAR = 0.20
        self.Z_CLEAR = 0.25

        # Real physical hardware dimensions (NEVER scaled!)
        self.STAR_W = 20.50
        self.MAG_D = 6.35
        self.MAG_H = 3.25


def transform_v1_dual_crown(verts: np.ndarray, cfg: DualEditionSpec) -> np.ndarray:
    """Drapes v1's real sculpted cheek-frills deeply over LED #1's upper crown (`-26k` Z drape -> 0.0mm side slit!)."""
    k = cfg.k
    x = verts[:, 0] * cfg.S
    y = (verts[:, 2] - cfg.RAW_Z_MID) * cfg.S
    z = (cfg.RAW_Y_WALL_CUT - verts[:, 1]) * cfg.S

    w_z = _smoothstep(98.0 * k, 118.0 * k, z) * (1.0 - _smoothstep(144.0 * k, 168.0 * k, z))
    w_x = _smoothstep(20.0 * k, 38.0 * k, np.abs(x))
    w_y = _smoothstep(-32.0 * k, -6.0 * k, y) * (1.0 - _smoothstep(48.0 * k, 70.0 * k, y))
    w = w_z * w_x * w_y

    x = x + np.sign(x) * (16.5 * k) * w
    z = z - (26.0 * k) * w * _smoothstep(24.0 * k, 52.0 * k, np.abs(x))
    return np.column_stack([x, y, z])


# ============================================================================
# 2. THREE DUAL-COLOR 2-LIGHT WING PACKS (LED #1 OUTER + LED #2 INNER!)
# ============================================================================
def _build_blades_list(side_sign: float, ly: float, k: float, blades: list) -> list[list[tuple[float, float]]]:
    polys = []
    for a0, a1, r0, r1, hw0, curve_deg, notches, root_taper in blades:
        n_pts = 48
        up, lo = [], []
        for idx in range(n_pts + 1):
            q = idx / n_pts
            r = r0 + (r1 - r0) * q
            ang_c = a0 * (1.0 - q) + a1 * q + curve_deg * (math.sin(q * math.pi) * 0.48 + (q ** 1.60) * 0.52)
            r_sw = root_taper + (1.0 - root_taper) * math.sin(min(1.0, q / 0.14) * math.pi * 0.5)
            taper = (1.0 - q) ** 0.50
            hw_u = hw0 * r_sw * taper
            hw_l = hw0 * r_sw * taper
            for nq in notches:
                if (nq - 0.085) <= q <= (nq + 0.085):
                    sq = (q - (nq - 0.085)) / 0.17
                    bite = 0.72 * (math.sin(sq * math.pi) ** 0.85) * (1.20 - 0.36 * sq)
                    hw_l *= max(0.14, 1.0 - bite)
            au, al = math.radians(ang_c + hw_u), math.radians(ang_c - hw_l)
            up.append((side_sign * r * math.cos(au), ly + r * math.sin(au)))
            lo.append((side_sign * r * math.cos(al), ly + r * math.sin(al)))
        pts = up + lo[::-1]
        if side_sign < 0:
            pts = pts[::-1]
        polys.append(pts)
    return polys


def pack_2LA_frostfire_valstrax(side_sign: float, cfg: DualEditionSpec):
    """
    PACK 2L-A (Iter 2): FROSTFIRE VALSTRAX OVERDRIVE — Matches Concept 2L-A!
      - LED #1 (Electric Cyan-Blue 450nm, r=148..655k): Colossal soaring upper Electric-Blue Valstrax
        katana plasma scythe-blades (`+46°` down to `-12°`) with razor shark-fin barbs!
      - LED #2 (Blazing Molten Orange 605nm, r=54..385k):
          * Interlaced fiery orange flame-lances offset `+5°` so pure blazing ORANGE weaves BETWEEN
            the electric-blue blades AND ignites searing WHITE-HOT plasma edges where they cross!
          * Pure blazing Molten-Orange lower swept dragon fire-talons (`-16°..-52°`, zero blue washout!)
    """
    k, ly = cfg.k, cfg.Y_LED
    # LED #1 — Colossal Electric Cyan-Blue Upper Plasma Scythes (5 soaring blades, pure blue tips!)
    led1_blades = [
        (+27.0, +45.5, 148.0 * k, 655.0 * k, 5.6, +14.5, [0.34, 0.62], 0.32),
        (+16.5, +33.0, 146.0 * k, 605.0 * k, 5.4, +11.2, [0.38, 0.66], 0.32),
        ( +6.5, +20.0, 150.0 * k, 535.0 * k, 5.1,  +8.2, [0.42, 0.70], 0.32),
        ( -3.0,  +7.5, 155.0 * k, 455.0 * k, 4.8,  +5.2, [0.46],       0.32),
        (-13.0,  -8.5, 162.0 * k, 365.0 * k, 4.3,  +1.5, [0.50],       0.32),
    ]
    # LED #2 — Blazing Molten Orange Inner Flame-Lances (interlaced!) + Pure Orange Lower Chest Fire-Talons!
    led2_blades = [
        (+21.0, +36.5,  55.0 * k, 340.0 * k, 4.4, +11.0, [0.50],       0.85),  # Weaves between Blue #1 & #2!
        (+10.5, +24.0,  54.0 * k, 355.0 * k, 4.5,  +8.2, [0.52],       0.85),  # Weaves between Blue #2 & #3!
        ( +0.5, +10.5,  54.0 * k, 330.0 * k, 4.4,  +5.0, [0.54],       0.85),  # Weaves between Blue #3 & #4!
        (-10.0,  -4.5,  55.0 * k, 295.0 * k, 4.2,  +1.0, [],           0.85),  # Ignites lower crossover white-hot!
        (-21.0, -29.5,  55.0 * k, 380.0 * k, 5.4,  -6.5, [0.44, 0.72], 0.85),  # PURE MOLTEN ORANGE Lower Scythe 1!
        (-33.0, -43.5,  54.0 * k, 335.0 * k, 5.0,  -8.0, [0.48],       0.85),  # PURE MOLTEN ORANGE Lower Scythe 2!
        (-44.5, -55.0,  56.0 * k, 265.0 * k, 4.5,  -7.0, [],           0.85),  # PURE MOLTEN ORANGE Chest Fang!
    ]
    return (
        _build_blades_list(side_sign, ly, k, led1_blades),
        _build_blades_list(side_sign, ly, k, led2_blades),
    )


def pack_2LB_elden_twinelement_4wing(side_sign: float, cfg: DualEditionSpec):
    """
    PACK 2L-B (Iter 2): ELDEN LORD TWIN-ELEMENT 4-WING ANCIENT DRAGON — Matches Concept 2L-B!
      - LED #1 (Blazing Molten Orange 605nm, r=146..640k): Towering arched Smaug/Lansseax battle-scarred
        Upper Ancient Dragon Bat-Wings (razor thumb-claw peak + 4 deep scalloped sails + crisp finger-bones)!
      - LED #2 (Electric Sapphire-Blue 450nm, r=55..405k):
          (1) Glowing inner shoulder-bridge + bold forked jagged arcane lightning bolts shooting straight
              out of the neck deep into the molten-orange upper wings (`r = 55..390k`!)
          (2) MASSIVE swept Electric-Blue Lower Secondary Dragon Wings (`r = 55..405k`, 3 deep scalloped sails!)
    """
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

    # --- LED #1 (MOLTEN ORANGE): Towering Upper Ancient-Dragon Bat-Wing ---
    u_in_top = sc((140.0, +135.0))
    u_kn     = sc((262.0, +288.0))
    u_claw   = sc((248.0, +320.0))
    u_t1     = sc((630.0, +418.0))
    u_t2     = sc((548.0, +178.0))
    u_t3     = sc((430.0,   +4.0))
    u_t4     = sc((288.0,  -78.0))
    u_in_bot = sc((148.0,  -12.0))

    u_outer = (
        _qbez(u_in_top, sc((194.0, +214.0)), u_kn, 12)
        + [u_claw]
        + _qbez(u_kn, sc((430.0, +398.0)), u_t1, 16)[1:]
        + _qbez(u_t1, sc((488.0, +266.0)), u_t2, 12)[1:]
        + _qbez(u_t2, sc((415.0,  +96.0)), u_t3, 12)[1:]
        + _qbez(u_t3, sc((318.0,  -20.0)), u_t4, 12)[1:]
        + _qbez(u_t4, sc((212.0,  -24.0)), u_in_bot, 10)[1:]
    )
    upper_wing = Polygon(u_outer).buffer(0)
    ka2, te2 = _ext(u_kn, u_t2, 16, 20)
    ka3, te3 = _ext(u_kn, u_t3, 16, 20)
    ka4, te4 = _ext(u_kn, u_t4, 16, 20)
    bones_up = (
        _bone(ka2, sc((410.0, +246.0)), te2, 22.0, 12.0)
        .union(_bone(ka3, sc((356.0, +148.0)), te3, 21.0, 11.0))
        .union(_bone(ka4, sc((270.0, +104.0)), te4, 20.0, 11.0))
    )
    up_sails = upper_wing.difference(bones_up)

    polys_1 = []
    for g in (list(up_sails.geoms) if up_sails.geom_type == "MultiPolygon" else [up_sails]):
        if g.area > 300.0 * k * k:
            g_ccw = orient(g, sign=1.0)
            pts = [(side_sign * x, y) for x, y in list(g_ccw.exterior.coords)[:-1]]
            if side_sign < 0:
                pts = pts[::-1]
            polys_1.append(pts)

    # --- LED #2 (ELECTRIC SAPPHIRE BLUE): Forked Arcane Lightning + MASSIVE Lower Secondary Dragon Wing! ---
    polys_2 = []
    bolt_paths = [
        [sc((55, +44)), sc((108, +98)), sc((148, +115)), sc((210, +192)), sc((258, +210)), sc((335, +286))],
        [sc((148, +115)), sc((218, +126)), sc((268, +158)), sc((355, +172))],  # Dramatic mid-wing lightning fork!
        [sc((55, +16)), sc((116, +46)), sc((166,  +32)), sc((236,  +78)), sc((296,  +62)), sc((375, +104))],
        [sc((56,  -6)), sc((122,  -2)), sc((172,  -16)), sc((248,   +4)), sc((322,  -24))],
    ]
    for b_idx, bpts in enumerate(bolt_paths):
        w_bolt = (17.5 if b_idx in (0, 2) else 13.5) * k
        seg_u = None
        for idx in range(len(bpts) - 1):
            t = idx / (len(bpts) - 1)
            seg = LineString([bpts[idx], bpts[idx + 1]]).buffer(w_bolt * (1.0 - 0.45 * t) * 0.5, cap_style=2)
            seg_u = seg if seg_u is None else seg_u.union(seg)
        for g in (list(seg_u.geoms) if seg_u.geom_type == "MultiPolygon" else [seg_u]):
            if g.area > 120.0 * k * k:
                g_ccw = orient(g, sign=1.0)
                pts = [(side_sign * x, y) for x, y in list(g_ccw.exterior.coords)[:-1]]
                if side_sign < 0:
                    pts = pts[::-1]
                polys_2.append(pts)

    # Bigger, bolder, fiercely swept Electric-Blue Lower Secondary Dragon Wing (`r = 56..400k`!)
    l_sh_top = sc((55.0,  -26.0))
    l_kn     = sc((178.0, -48.0))
    l_t1     = sc((398.0, -132.0))
    l_t2     = sc((332.0, -228.0))
    l_t3     = sc((238.0, -256.0))
    l_sh_bot = sc((55.0,  -56.0))

    l_outer = (
        _qbez(l_sh_top, sc((118.0, -28.0)), l_kn, 10)
        + _qbez(l_kn, sc((298.0, -68.0)), l_t1, 14)[1:]
        + _qbez(l_t1, sc((328.0, -172.0)), l_t2, 10)[1:]
        + _qbez(l_t2, sc((262.0, -218.0)), l_t3, 10)[1:]
        + _qbez(l_t3, sc((142.0, -138.0)), l_sh_bot, 10)[1:]
    )
    lower_wing = Polygon(l_outer).buffer(0)
    la2, le2 = _ext(l_kn, l_t2, 14, 18)
    la3, le3 = _ext(l_kn, l_t3, 14, 18)
    bones_lo = (
        _bone(la2, sc((258.0, -136.0)), le2, 18.0, 10.5)
        .union(_bone(la3, sc((204.0, -155.0)), le3, 17.0, 10.0))
    )
    lo_sails = lower_wing.difference(bones_lo)
    for g in (list(lo_sails.geoms) if lo_sails.geom_type == "MultiPolygon" else [lo_sails]):
        if g.area > 220.0 * k * k:
            g_ccw = orient(g, sign=1.0)
            pts = [(side_sign * x, y) for x, y in list(g_ccw.exterior.coords)[:-1]]
            if side_sign < 0:
                pts = pts[::-1]
            polys_2.append(pts)

    return polys_1, polys_2


def pack_2LC_mecha_matrix_magma(side_sign: float, cfg: DualEditionSpec):
    """
    PACK 2L-C (Iter 2): MECHA-VALSTRAX MATRIX / VOLCANIC MAGMA SOVEREIGN (Matches Concept 2L-F & 2L-C!)
      - LED #1 (Outer Volcanic Crimson-Orange OR Cyan Plasma, r=165..655k): Bold segmented angular
        Mecha-Valstrax jet-wing plates with crisp geometric armor-plate notches (2 segmented tiers)!
      - LED #2 (Inner Solar Warm-Gold OR Molten Orange, r=54..295k): Razor-crisp directional V-chevron
        afterburner arrow-plates launching right out of the neck into the segmented outer wing matrix!
    """
    k, ly = cfg.k, cfg.Y_LED
    # LED #1 — Distinct segmented 2-stage Mecha-Valstrax plasma armor-wing plates!
    polys_1 = []
    wing_rays = [
        # (ang_root, ang_tip, r_mid, r_tip, half_w_deg, curve_deg)
        (+26.0, +42.0, 345.0 * k, 655.0 * k, 5.5, +10.0),
        (+15.0, +28.5, 325.0 * k, 590.0 * k, 5.2,  +7.5),
        ( +4.5, +15.0, 295.0 * k, 510.0 * k, 4.9,  +5.0),
        ( -6.0,  +2.0, 265.0 * k, 415.0 * k, 4.5,  +2.5),
        (-18.5, -26.5, 250.0 * k, 365.0 * k, 4.5,  -4.5),
        (-30.5, -41.5, 225.0 * k, 295.0 * k, 4.1,  -6.0),
    ]
    for a0, a1, rm, rt, hw, cdeg in wing_rays:
        # Inner armor plate (`r = 165k .. rm - 14k`) + Outer razor thruster blade (`r = rm + 12k .. rt`)!
        for r_s, r_e, is_tip in ((165.0 * k, rm - 14.0 * k, False), (rm + 12.0 * k, rt, True)):
            n_pts = 20
            up, lo = [], []
            for idx in range(n_pts + 1):
                q_loc = idx / n_pts
                r = r_s + (r_e - r_s) * q_loc
                q = (r - 160.0 * k) / max(1.0, rt - 160.0 * k)
                ac = a0 * (1.0 - q) + a1 * q + cdeg * (math.sin(q * math.pi) * 0.45 + (q ** 1.5) * 0.55)
                taper = ((1.0 - q) ** 0.48) if is_tip else (1.0 - 0.12 * q)
                hw_u = hw * taper
                hw_l = hw * taper
                # Sharp diagonal mecha-chevron bevel at leading/trailing plate cut!
                if not is_tip and q_loc > 0.85:
                    hw_l *= (1.0 - 0.55 * (q_loc - 0.85) / 0.15)
                if is_tip and q_loc < 0.15:
                    hw_u *= (0.45 + 0.55 * (q_loc / 0.15))
                au, al = math.radians(ac + hw_u), math.radians(ac - hw_l)
                up.append((side_sign * r * math.cos(au), ly + r * math.sin(au)))
                lo.append((side_sign * r * math.cos(al), ly + r * math.sin(al)))
            pts = up + lo[::-1]
            if side_sign < 0:
                pts = pts[::-1]
            polys_1.append(pts)

    # LED #2 — Bold angular Solar-Gold / Molten-Orange Directional Afterburner Chevrons (`r = 54..285k`)!
    polys_2 = []
    chev_rays = [
        (+32.0, +40.0,  55.0 * k, 255.0 * k, 5.8, +5.5),
        (+18.0, +24.5,  54.0 * k, 285.0 * k, 6.0, +4.0),
        ( +4.0,  +8.5,  54.0 * k, 275.0 * k, 5.8, +2.5),
        (-10.5, -13.5,  55.0 * k, 265.0 * k, 5.6, -2.5),
        (-25.5, -33.5,  55.0 * k, 255.0 * k, 5.4, -5.0),
        (-40.0, -49.5,  56.0 * k, 215.0 * k, 4.6, -5.5),
    ]
    for a0, a1, r0, r1, hw, cdeg in chev_rays:
        # Sharp stepped chevron diamond-spears bursting directly from the neck!
        n_pts = 24
        up, lo = [], []
        for idx in range(n_pts + 1):
            q = idx / n_pts
            r = r0 + (r1 - r0) * q
            ac = a0 * (1.0 - q) + a1 * q + cdeg * (q ** 1.4)
            # Bold angular chevron flare at mid-body (`q=0.45`) sharpening to razor arrow tip (`q=1`)!
            w_prof = (0.85 + 0.25 * math.sin(q * math.pi)) * ((1.0 - q) ** 0.55)
            au, al = math.radians(ac + hw * w_prof), math.radians(ac - hw * w_prof)
            up.append((side_sign * r * math.cos(au), ly + r * math.sin(au)))
            lo.append((side_sign * r * math.cos(al), ly + r * math.sin(al)))
        pts = up + lo[::-1]
        if side_sign < 0:
            pts = pts[::-1]
        polys_2.append(pts)
    return polys_1, polys_2


# ============================================================================
# 3. DUAL-CHAMBER NECK EXIT HORNS & UNIFIED DUAL-LIGHT FLAT STENCIL CARDS
# ============================================================================
def build_dual_exit_horns(side_sign: float, cfg: DualEditionSpec) -> m3d.Manifold:
    """Punches BOTH upper (`LED #1`) and lower (`LED #2`) exit windows cleanly through the neck skin."""
    k, ly = cfg.k, cfg.Y_LED
    horns = []
    for led_z, r_in, r_out, a_lo, a_hi in (
        (cfg.Z_LED_1, 144.0 * k, 680.0 * k, -55.0, +53.5),
        (cfg.Z_LED_2,  52.0 * k, 420.0 * k, -56.0, +52.5),
    ):
        pts = []
        for idx in range(29):
            a = math.radians(a_lo + (a_hi - a_lo) * (idx / 28.0))
            pts.append((side_sign * r_out * math.cos(a), ly + r_out * math.sin(a)))
        for idx in range(28, -1, -1):
            a = math.radians(a_lo + (a_hi - a_lo) * (idx / 28.0))
            pts.append((side_sign * r_in * math.cos(a), ly + r_in * math.sin(a)))
        if side_sign < 0:
            pts = pts[::-1]
        horns.append(build_ray_cone_world([pts], (cfg.X_LED, cfg.Y_LED, led_z)))
    return horns[0] + horns[1]


def build_unified_dual_card_pack(pack_fn, cfg: DualEditionSpec) -> tuple[m3d.Manifold, m3d.Manifold, m3d.Manifold]:
    """
    Builds ONE unified pair of dead-flat Matte-Black stencil cards (`L` & `R`, `1.8 mm` thick)
    whose upper window (`Z = Z_BAF_TOP+1.2 .. CARD_Z1-1.3`) shapes LED #1 and whose lower window
    (`Z = CARD_Z0+1.5 .. Z_LED_2-1.2`) shapes LED #2 — with a solid light-blocking divider bar
    strictly sealing the baffle zone between them!
    """
    led1_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_1)
    led2_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_2)
    cards_asm, cards_prt = [], []
    card_w = cfg.CARD_Y1 - cfg.CARD_Y0

    for side_sign in (+1.0, -1.0):
        x0 = cfg.MASK_X_IN if side_sign > 0 else -cfg.MASK_X_OUT
        x1 = cfg.MASK_X_OUT if side_sign > 0 else -cfg.MASK_X_IN
        blank = extrude_2d_poly(
            [(x0, cfg.CARD_Y0), (x1, cfg.CARD_Y0), (x1, cfg.CARD_Y1), (x0, cfg.CARD_Y1)],
            cfg.CARD_Z0, cfg.CARD_Z1,
        )
        # Strict window guards for LED #1 (upper) and LED #2 (lower) -> solid divider bar between them!
        guard_1 = extrude_2d_poly(
            [(x0 - 1.0, cfg.CARD_Y0 + 1.3), (x1 + 1.0, cfg.CARD_Y0 + 1.3),
             (x1 + 1.0, cfg.CARD_Y1 - 1.3), (x0 - 1.0, cfg.CARD_Y1 - 1.3)],
            cfg.Z_BAF_TOP + 1.0, cfg.CARD_Z1 - 1.2,
        )
        guard_2 = extrude_2d_poly(
            [(x0 - 1.0, cfg.CARD_Y0 + 1.3), (x1 + 1.0, cfg.CARD_Y0 + 1.3),
             (x1 + 1.0, cfg.CARD_Y1 - 1.3), (x0 - 1.0, cfg.CARD_Y1 - 1.3)],
            cfg.CARD_Z0 + 1.4, cfg.Z_LED_2 - 1.0,
        )
        p1, p2 = pack_fn(side_sign, cfg)
        cone_1 = build_ray_cone_world(p1, led1_xyz) ^ guard_1
        cone_2 = build_ray_cone_world(p2, led2_xyz) ^ guard_2

        key = m3d.Manifold.cube((4.2, 4.2, 4.2), True).rotate((45.0, 0.0, 0.0)).translate(
            (0.5 * (x0 + x1), cfg.CARD_Y1, cfg.CARD_Z1)
        )
        card = blank - (cone_1 + cone_2 + key)
        cards_asm.append(card)

        if side_sign > 0:
            cp = card.translate((-x0, -cfg.CARD_Y0, -cfg.CARD_Z0)).rotate((0.0, -90.0, 0.0))
        else:
            cp = card.translate((-x1, -cfg.CARD_Y0, -cfg.CARD_Z0)).rotate((0.0, +90.0, 0.0))
        bb = cp.bounding_box()
        cp = cp.translate((-bb[0], -bb[1], -bb[2]))
        cards_prt.append(cp)

    gap = 6.0
    bb_r, bb_l = cards_prt[0].bounding_box(), cards_prt[1].bounding_box()
    rw, lw = bb_r[3] - bb_r[0], bb_l[3] - bb_l[0]
    tot_w = rw + gap + lw
    p_r = cards_prt[0].translate((-0.5 * tot_w, -0.5 * card_w, 0.0))
    p_l = cards_prt[1].translate((-0.5 * tot_w + rw + gap, -0.5 * card_w, 0.0))
    return cards_asm[0], cards_asm[1], p_r + p_l


# ============================================================================
# 4. REUSABLE 2-LIGHT DUAL-DEPTH WINGCORE CHASSIS (0 SUPPORTS!)
# ============================================================================
def build_v4_2light_wingcore(cfg: DualEditionSpec) -> tuple[m3d.Manifold, m3d.Manifold]:
    """
    Holds TWO 20mm Star LEDs + TWO 20x20x6mm heatsinks at Z_LED_1 (front) & Z_LED_2 (rear),
    separated by a 100% light-tight matte-black baffle wall (`Z_BAF_BOT..Z_BAF_TOP`), with:
      - Full-length drop-in L/R card slot rails (accepts unified dual-chamber flat cards!)
      - Spacious lower dual-CN5711 electronics bay (`Z = 0..CARD_Z0-4`)
      - Dedicated rear wire channels routing cleanly to BOTH Star LEDs
      - 15mm SinLoon USB cord notch + foolproof top-right key + 2x Ø6x3mm magnet sockets
      - Lies dead-flat on `-Y` face -> 0 supports!
    """
    body = extrude_2d_poly(
        [(-cfg.CORE_X_OUT, cfg.CORE_Y0), (+cfg.CORE_X_OUT, cfg.CORE_Y0),
         (+cfg.CORE_X_OUT, cfg.CORE_Y1), (-cfg.CORE_X_OUT, cfg.CORE_Y1)],
        0.0, cfg.CORE_Z_TOP,
    )
    fl_x = cfg.CORE_X_OUT + 6.4
    flange = extrude_2d_poly(
        [(-fl_x, cfg.CORE_Y0), (+fl_x, cfg.CORE_Y0), (+fl_x, cfg.CORE_Y1), (-fl_x, cfg.CORE_Y1)],
        0.0, 3.80,
    )
    body = body + flange

    cutters = []
    in_x = cfg.MASK_X_IN - 0.10
    opt_y0, opt_y1 = cfg.CARD_Y0 + 1.4, cfg.CARD_Y1 - 1.4

    # 1. Chamber #1 (Upper LED #1 optical box: Z_BAF_TOP .. Z_LED_1)
    cutters.append(make_gothic_vault_box(-in_x, +in_x, opt_y0, opt_y1, cfg.Z_BAF_TOP, cfg.Z_LED_1, roof_axis="x", slope=0.45))

    # 2. Chamber #2 (Lower LED #2 optical box: CARD_Z0-2.5 .. Z_LED_2)
    cutters.append(make_gothic_vault_box(-in_x, +in_x, opt_y0, opt_y1, cfg.CARD_Z0 - 2.5, cfg.Z_LED_2, roof_axis="x", slope=0.45))

    # 3. Unified Drop-In Card Slot Rails + Upper/Lower Side Exit Windows (solid bridge across baffle!)
    sc_in, sc_out = cfg.MASK_X_IN - 0.12, cfg.MASK_X_OUT + 0.12
    for sgn in (+1.0, -1.0):
        x0, x1 = (sc_in, sc_out) if sgn > 0 else (-sc_out, -sc_in)
        cutters.append(extrude_2d_poly(
            [(x0, cfg.CARD_Y0 - 0.15), (x1, cfg.CARD_Y0 - 0.15),
             (x1, cfg.CARD_Y1 + 0.15), (x0, cfg.CARD_Y1 + 0.15)],
            cfg.CARD_Z0 - 0.15, cfg.CORE_Z_TOP + 1.0,
        ))
        ex0, ex1 = (cfg.MASK_X_OUT - 0.2, cfg.CORE_X_OUT + 1.0) if sgn > 0 else (-cfg.CORE_X_OUT - 1.0, -(cfg.MASK_X_OUT - 0.2))
        # Upper exit window (LED #1)
        cutters.append(extrude_2d_poly([(ex0, opt_y0), (ex1, opt_y0), (ex1, opt_y1), (ex0, opt_y1)], cfg.Z_BAF_TOP + 0.5, cfg.CARD_Z1 - 0.8))
        # Lower exit window (LED #2)
        cutters.append(extrude_2d_poly([(ex0, opt_y0), (ex1, opt_y0), (ex1, opt_y1), (ex0, opt_y1)], cfg.CARD_Z0 + 0.8, cfg.Z_LED_2 - 0.6))

    # 4. Star PCB #1 + Mask + 20x20x6mm Heatsink bay at Z_LED_1 (top open slide-in!)
    sw = cfg.STAR_W * 0.5
    cutters.append(extrude_2d_poly(
        [(-sw, cfg.Y_LED - sw), (+sw, cfg.Y_LED - sw), (+sw, cfg.Y_LED + sw), (-sw, cfg.Y_LED + sw)],
        cfg.Z_LED_1 - 1.2, cfg.CORE_Z_TOP + 1.0,
    ))
    cutters.append(m3d.Manifold.cylinder(3.6, 5.2, 5.2, 48).translate((0.0, cfg.Y_LED, cfg.Z_LED_1 - 3.0)))

    # 5. Star PCB #2 + Mask + 20x20x6mm Heatsink bay at Z_LED_2 (side-access slide-in from +Y top wall so
    #    you can drop LED #2 + heatsink straight into its pocket cleanly right below the Z_BAF_BOT baffle!)
    cutters.append(extrude_2d_poly(
        [(-sw, cfg.Y_LED - sw), (+sw, cfg.Y_LED - sw), (+sw, cfg.CORE_Y1 + 1.0), (-sw, cfg.CORE_Y1 + 1.0)],
        cfg.Z_LED_2 - 1.2, cfg.Z_BAF_BOT - 0.5,
    ))
    cutters.append(m3d.Manifold.cylinder(3.6, 5.2, 5.2, 48).translate((0.0, cfg.Y_LED, cfg.Z_LED_2 - 3.0)))

    # 6. Lower Dual-CN5711 Driver Bay (`Z = 0 .. CARD_Z0 - 4.5`) + Wire channel up -Y spine to BOTH LEDs + 15mm USB slot
    cutters.append(extrude_2d_poly(
        [(-(cfg.CORE_X_OUT - 3.0), cfg.CORE_Y0 + 2.8), (+(cfg.CORE_X_OUT - 3.0), cfg.CORE_Y0 + 2.8),
         (+(cfg.CORE_X_OUT - 3.0), cfg.CORE_Y1 - 3.5), (-(cfg.CORE_X_OUT - 3.0), cfg.CORE_Y1 - 3.5)],
        -0.20, cfg.CARD_Z0 - 4.5,
    ))
    # Rear wire tunnel along `-Y` wall from lower bay all the way up to LED #2 and LED #1!
    cutters.append(extrude_2d_poly(
        [(-4.5, cfg.CORE_Y0 + 1.2), (+4.5, cfg.CORE_Y0 + 1.2), (+4.5, cfg.CORE_Y0 + 4.8), (-4.5, cfg.CORE_Y0 + 4.8)],
        cfg.CARD_Z0 - 6.0, cfg.Z_LED_1 + 4.0,
    ))
    cutters.append(extrude_2d_poly(
        [(-4.5, cfg.CORE_Y0 + 1.5), (+4.5, cfg.CORE_Y0 + 1.5), (+4.5, cfg.Y_LED - 8.0), (-4.5, cfg.Y_LED - 8.0)],
        cfg.Z_LED_1 + 1.5, cfg.CORE_Z_TOP + 1.0,
    ))
    cutters.append(extrude_2d_poly(
        [(-4.5, cfg.CORE_Y0 + 1.5), (+4.5, cfg.CORE_Y0 + 1.5), (+4.5, cfg.Y_LED - 8.0), (-4.5, cfg.Y_LED - 8.0)],
        cfg.Z_LED_2 + 1.5, cfg.Z_BAF_BOT - 0.5,
    ))
    cutters.append(extrude_2d_poly(
        [(-7.6, cfg.CORE_Y0 - 1.0), (+7.6, cfg.CORE_Y0 - 1.0), (+7.6, cfg.CORE_Y0 + 6.0), (-7.6, cfg.CORE_Y0 + 6.0)],
        -0.20, 9.6,
    ))

    # 7. Foolproof top-right corner key + 2x Ø6x3mm magnet sockets
    cutters.append(m3d.Manifold.cube((10.5, 10.5, 6.0), True).rotate((0.0, 0.0, 45.0)).translate((+fl_x, cfg.CORE_Y1, 2.0)))
    mag_x = cfg.CORE_X_OUT + 3.1
    for mx in (-mag_x, +mag_x):
        cutters.append(m3d.Manifold.cylinder(3.40, cfg.MAG_D * 0.5, cfg.MAG_D * 0.5, 40).translate((mx, cfg.Y_LED, 0.65)))

    core_asm = body - m3d.Manifold.batch_boolean(cutters, m3d.OpType.Add)
    core_prt = core_asm.rotate((90.0, 0.0, 0.0))
    bb = core_prt.bounding_box()
    core_prt = core_prt.translate((-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]))
    return core_asm, core_prt


# ============================================================================
# 5. FAST 0-SUPPORT OPTICAL BENCH-TEST SLEEVE (FOR QUICK MORNING DUAL-LED TEST!)
# ============================================================================
def build_fast_dual_bench_sleeve(
    cfg: DualEditionSpec,
    flange_cut: m3d.Manifold,
    cord_ch: m3d.Manifold,
    mags: list[m3d.Manifold],
) -> m3d.Manifold:
    """
    Lightweight 0-support gothic-vaulted optical bench-test sleeve accepting the exact Dual-LED Core
    so Kevin can bench-test BOTH colors & all 3 dual-color card packs in ~2.5 hours before running
    the giant 30+ hour H2S dragon bust!
    """
    sx = cfg.CORE_X_OUT + cfg.XY_CLEAR
    sy0, sy1 = cfg.CORE_Y0 - cfg.XY_CLEAR, cfg.CORE_Y1 + cfg.XY_CLEAR
    fl_x = cfg.CORE_X_OUT + 6.4 + 3.0
    spine_x = cfg.MASK_X_IN + 0.6  # Strictly inboard of stencil cards -> ZERO optical occlusion!

    base_collar = extrude_2d_poly([(-fl_x, sy0 - 3.5), (+fl_x, sy0 - 3.5), (+fl_x, sy1 + 3.5), (-fl_x, sy1 + 3.5)], 0.0, 10.0)
    lower_box = extrude_2d_poly([(-(sx + 3.5), sy0 - 3.5), (+(sx + 3.5), sy0 - 3.5), (+(sx + 3.5), sy1 + 3.5), (-(sx + 3.5), sy1 + 3.5)], 0.0, cfg.CARD_Z0 - 1.5)
    upper_spines = make_gothic_vault_box(-spine_x, +spine_x, sy0 - 3.5, sy1 + 3.5, 0.0, cfg.CORE_Z_TOP + 3.0, roof_axis="y", slope=0.90)
    sleeve_outer = base_collar + lower_box + upper_spines

    test_socket = make_gothic_vault_box(-sx, +sx, sy0, sy1, -0.20, cfg.CORE_Z_TOP + cfg.Z_CLEAR, roof_axis="y", slope=0.90)
    sleeve = sleeve_outer - m3d.Manifold.batch_boolean([test_socket, flange_cut, cord_ch] + mags, m3d.OpType.Add)
    return sleeve ^ extrude_2d_poly([(-60, -30), (60, -30), (60, 80), (-60, 80)], 0.0, cfg.CORE_Z_TOP + 35.0)


# ============================================================================
# 6. MAIN 2-LIGHT DUAL-COLOR BUILDER (P2S + H2S LARGE!)
# ============================================================================
def build_2light_edition(edition: str = "P2S", out_dir: Path | None = None, keep_tmp: bool = True) -> dict:
    t0 = time.time()
    cfg = DualEditionSpec(edition)
    k = cfg.k
    root = find_drive_root()
    proj_dir = root / "04_MakerWorld_Models" / "MW_95_Dragon_Wing_Projection_Wall_Bust"
    work_dir = proj_dir / "04_Blender_Working"
    if out_dir is None:
        out_dir = work_dir / "v4_ScaleUmbrella_DualLight" / f"2Light_{cfg.edition}"
    out_dir.mkdir(parents=True, exist_ok=True)

    v1_path = work_dir / "Dragon_Wing_Wall_Bust_v1.stl"
    assert v1_path.exists(), f"Missing Gold-Master v1: {v1_path}"
    v1_sha = hashlib.sha256(v1_path.read_bytes()).hexdigest()

    print(f"[1/4] [{cfg.edition} {cfg.S:.3f}x] Building 2-Light Dual-Depth Scale-Umbrella Dragon Bust...", flush=True)
    dragon_raw = load_stl_as_manifold(v1_path, transform_fn=lambda v: transform_v1_dual_crown(v, cfg))
    dragon_solid = dragon_raw ^ extrude_2d_poly([(-250, -250), (250, -250), (250, 250), (-250, 250)], 0.0, 340.0)

    sx = cfg.CORE_X_OUT + cfg.XY_CLEAR
    sy0, sy1 = cfg.CORE_Y0 - cfg.XY_CLEAR, cfg.CORE_Y1 + cfg.XY_CLEAR
    core_socket = make_gothic_vault_box(-sx, +sx, sy0, sy1, -0.20, cfg.CORE_Z_TOP + cfg.Z_CLEAR, roof_axis="x", slope=0.72)

    fl_x = cfg.CORE_X_OUT + 6.4 + 0.25
    fl_rec = extrude_2d_poly([(-fl_x, cfg.CORE_Y0 - 0.25), (+fl_x, cfg.CORE_Y0 - 0.25), (+fl_x, cfg.CORE_Y1 + 0.25), (-fl_x, cfg.CORE_Y1 + 0.25)], -0.20, 4.05)
    fl_key = m3d.Manifold.cube((9.8, 9.8, 5.0), True).rotate((0.0, 0.0, 45.0)).translate((+fl_x, cfg.CORE_Y1 + 0.25, 2.0))
    flange_cut = fl_rec - fl_key

    cord_ch = make_gothic_vault_box(-7.6, +7.6, -180.0 * k, cfg.CORE_Y0 + 3.0, -0.20, 9.6, roof_axis="x", slope=0.85)
    mag_x = cfg.CORE_X_OUT + 3.1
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

    horn_r = build_dual_exit_horns(+1.0, cfg)
    horn_l = build_dual_exit_horns(-1.0, cfg)
    clip_r = extrude_2d_poly([(cfg.MASK_X_OUT - 0.5, -90.0 * k), (180.0 * k, -90.0 * k), (180.0 * k, 110.0 * k), (cfg.MASK_X_OUT - 0.5, 110.0 * k)], 0.0, cfg.Z_LED_1 + 2.0)
    clip_l = extrude_2d_poly([(-180.0 * k, -90.0 * k), (-(cfg.MASK_X_OUT - 0.5), -90.0 * k), (-(cfg.MASK_X_OUT - 0.5), 110.0 * k), (-180.0 * k, 110.0 * k)], 0.0, cfg.Z_LED_1 + 2.0)

    bust_punched = dragon_solid - m3d.Manifold.batch_boolean(
        [core_socket, flange_cut, cord_ch, horn_r ^ clip_r, horn_l ^ clip_l, mark_bust] + mags + keyholes,
        m3d.OpType.Add,
    )

    # 6 ZERO-CROSS-TALK SCULPTED DRAGON SCALE-UMBRELLA ROWS:
    #   * Rows 1–2 aligned DEAD PARALLEL to LED #1 (`Z_1 = 124k`)
    #   * Row 3 = SOLID ARMORED DIVIDER PLATE strictly inside dead-wedge between LED #1 & LED #2 (0.0mm shadow on BOTH!)
    #   * Rows 4–6 aligned DEAD PARALLEL to LED #2 (`Z_2 = 81k`)!
    led1_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_1)
    led2_xyz = (cfg.X_LED, cfg.Y_LED, cfg.Z_LED_2)
    umbrellas = []
    # (led_xyz, r_cone, x_in, x_out, thick_mm, n_scales, scale_len_x, phase)
    dual_rows = [
        (led1_xyz, 790.0 * k, 29.0 * k, 70.0 * k, 1.35, 8, 7.8 * k, 0.00),  # Row 1  (LED1 Crown: Z=119.5->113.0, 0 shadow!)
        (led1_xyz, 455.0 * k, 34.0 * k, 68.0 * k, 0.85, 8, 7.4 * k, 0.50),  # Row 1B (Upper Cheek-Bridge: Z=114.7->105.5, seals blue slit!)
        (led1_xyz, 285.0 * k, 36.0 * k, 67.0 * k, 0.88, 8, 7.2 * k, 0.00),  # Row 2  (LED1 Knife-Edge: Z=108.3->94.8)
        (led1_xyz, 145.0 * k, 34.0 * k, 65.0 * k, 1.35, 7, 7.2 * k, 0.50),  # Row 3  (DEAD-WEDGE DIVIDER: Z=94.9->68.4, 0 shadow!)
        (led2_xyz, 235.0 * k, 36.0 * k, 62.0 * k, 0.88, 7, 6.8 * k, 0.00),  # Row 4  (LED2 Knife-Edge: Z=68.6->59.6)
        (led2_xyz, 135.0 * k, 34.0 * k, 59.0 * k, 0.88, 7, 6.4 * k, 0.50),  # Row 5  (LED2 Knife-Edge: Z=60.6->45.6)
        (led2_xyz,  78.0 * k, 34.0 * k, 52.0 * k, 0.90, 6, 5.6 * k, 0.00),  # Row 6  (LED2 Shoulder Blend: Z=45.7->27.0 -> chest!)
    ]
    for sgn in (+1.0, -1.0):
        for lxyz, r_c, xi, xo, th, ns, sl, ph in dual_rows:
            umbrellas.append(build_sculpted_dragon_scale_row(
                sgn, lxyz, k, r_cone=r_c, x_in=xi, x_out=xo,
                thick_mm=th, n_scales=ns, scale_len_x=sl, phase=ph,
            ))

    full_bust = (bust_punched + m3d.Manifold.batch_boolean(umbrellas, m3d.OpType.Add)) - (core_socket + flange_cut)
    full_bust = full_bust ^ extrude_2d_poly([(-250, -250), (250, -250), (250, 250), (-250, 250)], 0.0, 340.0)

    print(f"[2/4] [{cfg.edition}] Exporting 2-Light Bust + Sleeve + Dual-LED Core + 3 Dual-Color Card Packs...", flush=True)
    pfx = f"MW95v4_2L_{cfg.edition}"
    aud01 = save_manifold_stl(full_bust, out_dir / f"01_{pfx}_DragonBust_DualLight_ScaleUmbrellas.stl", keep_largest_only=True, expect_islands=1)
    print(f"  -> 01_{pfx}_DragonBust_DualLight_ScaleUmbrellas.stl:", aud01, flush=True)

    sleeve = build_fast_dual_bench_sleeve(cfg, flange_cut, cord_ch, mags)
    aud02 = save_manifold_stl(sleeve, out_dir / f"02_{pfx}_Fast_DualLight_BenchTest_Sleeve.stl", keep_largest_only=True, expect_islands=1)

    core_asm, core_prt = build_v4_2light_wingcore(cfg)
    cr_a, cl_a, cards_a_prt = build_unified_dual_card_pack(pack_2LA_frostfire_valstrax, cfg)
    cr_b, cl_b, cards_b_prt = build_unified_dual_card_pack(pack_2LB_elden_twinelement_4wing, cfg)
    cr_c, cl_c, cards_c_prt = build_unified_dual_card_pack(pack_2LC_mecha_matrix_magma, cfg)
    masks_prt = build_dropin_aperture_masks()

    for pack_lbl, cr, cl in (("2LA_Frostfire", cr_a, cl_a), ("2LB_EldenTwin", cr_b, cl_b), ("2LC_MechaMagma", cr_c, cl_c)):
        asm = core_asm + cr + cl
        for h_lbl, host in (("Bust", full_bust), ("Sleeve", sleeve)):
            for dz in (0.0, -2.0, -15.0, -60.0, -110.0):
                iv = (host ^ asm.translate((0.0, 0.0, dz))).volume()
                assert iv == 0.0, f"Interference {pack_lbl}->{h_lbl} dz={dz}: {iv:.3f} mm^3!"
        for dz in (0.0, +8.0, +25.0):
            iv_c = (core_asm ^ (cr + cl).translate((0.0, 0.0, dz))).volume()
            assert iv_c == 0.0, f"Card-in-Core interference {pack_lbl} dz={dz}: {iv_c:.3f} mm^3!"
    print(f"  -> [{cfg.edition}] ALL 2-Light Entry-Path Boolean Sweeps (Bust, Sleeve, Packs A/B/C): 0.0000 mm^3 PASS!", flush=True)

    aud03 = save_manifold_stl(core_prt, out_dir / f"03_{pfx}_DualStar_WingCore_Chassis.stl", keep_largest_only=True, expect_islands=1)
    aud04a = save_manifold_stl(cards_a_prt, out_dir / f"04A_{pfx}_Cards_Frostfire_Valstrax_LR.stl", keep_largest_only=False, expect_islands=2)
    aud04b = save_manifold_stl(cards_b_prt, out_dir / f"04B_{pfx}_Cards_Elden_TwinElement_4Wing_LR.stl", keep_largest_only=False, expect_islands=2)
    aud04c = save_manifold_stl(cards_c_prt, out_dir / f"04C_{pfx}_Cards_Mecha_Magma_Matrix_LR.stl", keep_largest_only=False, expect_islands=2)
    aud05 = save_manifold_stl(masks_prt, out_dir / f"05_{pfx}_DropIn_ApertureMasks_1p2_1p5_x2.stl", keep_largest_only=False, expect_islands=2)
    print(f"  -> 02 Sleeve: {aud02['dims_mm']}, 03 Core: {aud03['dims_mm']}, 04 Cards: {aud04a['dims_mm']}", flush=True)

    if keep_tmp:
        save_manifold_stl(core_asm + cr_a + cl_a, out_dir / "_tmp_asm_2LA.stl", keep_largest_only=False, expect_islands=3)
        save_manifold_stl(core_asm + cr_b + cl_b, out_dir / "_tmp_asm_2LB.stl", keep_largest_only=False, expect_islands=3)
        save_manifold_stl(core_asm + cr_c + cl_c, out_dir / "_tmp_asm_2LC.stl", keep_largest_only=False, expect_islands=3)
    mark_tmp.unlink(missing_ok=True)

    os.chmod(v1_path, stat.S_IREAD)
    assert hashlib.sha256(v1_path.read_bytes()).hexdigest() == v1_sha, "Gold-Master v1 altered!"
    print(f"DONE [{cfg.edition} 2-Light Dual-Color] in {time.time() - t0:.1f}s!", flush=True)
    return {"edition": cfg.edition, "bust": aud01, "sleeve": aud02, "core": aud03}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--edition", default="P2S", choices=["P2S", "H2S"])
    args = ap.parse_args()
    build_2light_edition(args.edition)
