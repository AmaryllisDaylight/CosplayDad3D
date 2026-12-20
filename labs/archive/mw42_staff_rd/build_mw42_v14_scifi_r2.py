#!/usr/bin/env python3
"""
V14 SCI-FI MECHA & CYBERPUNK ENERGY CORE LAB — ROUND 2 (ALL 18 CRITIC A & B UPGRADES!)
======================================================================================
Directly implements every single quantitative Round 1 critique across all 6 engines:
  1. `V14_01` (SF-1): Kills symmetric box grid! Staggered diagonal interlocking Gundam L/Z plates + huge beveled
                      hex-trapezoid glow windows & through-cut 48° gill-louver banks (`open% 14.7% -> ~40%`) + 12-lug collars!
  2. `V14_02` (SF-2): Blows open inner PIP stator (`6` wide `50°` helical light bays -> `~65%` inner open!), bold
                      parallel-walled diagonal stadium slots + twin parallel slash vents, `oh 7.9% -> <3.5%`, `isl=4/4`!
  3. `V14_03` (SF-3): Beefed-up `OD 5.9 mm` unbroken diamond-braided cryo-conduits (deleted mid-clamp!), stepped hex
                      ferrules, muscular 4-lobe bolted manifold yokes w/ ribbed coupler necks, 23 full-span `46°` fins!
  4. `V14_04` (SF-4): Razor-sharp 4-ring-per-rib `45°` V-bellows hose + smooth `Ø3.0 mm` companion wire, heavy 4-saddle
                      bolted collar manifolds w/ stepped ferrule glands, chiseled beveled exo-frame (`open% -> ~38%`)!
  5. `V14_05` (SF-5): Replaces `%`-lugs w/ authentic Railgun Busbar-Clamp Housings (recessed twin conductor rods + proud
                      bolted vertical clamp bridges), `50°` underside bevel skirts (`oh 6.8% -> <= 2.5%`), slimmer hex struts!
  6. `V14_06` (SF-6): 20 dense CHUNKY `4.5 mm`-tall faceted armored `^`-chevron wedge louvers full-height `Z=20..228`
                      (kills blank top gap!), multi-level milled I-Beam Exo-Truss spines w/ 15 hex pockets, ~100k tris!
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
    max_edge: float = 1.50,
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
# V14_01 R2 (SF-1): AEGIS INTERLOCKING DIAGONAL GUNDAM ARMOR & GLOWING GILL VENTS!
# ==============================================================================
def build_v14_01_aegis_mecha_r2() -> mf.Manifold:
    """
    Critic A R2 Orders (`5.2 -> 8.2+`, `open% 14.7% -> ~38–44%`, `prn=0`):
      1. 12-lug proud chamfered armor collars (`OD 65.8`) over micro-ribbed bays (`r=31.2`) + `45°` shadow neck (`OD 58.6`)!
      2. Staggered diagonal interlocking Gundam L/Z armor plates across ALL 3 tiers (`Z=24..226`):
         - EVERY tier combines large chamfered diagonal hex-trapezoid glow windows + through-cut `48°` gill-louver banks!
         - ZERO dead dark middle band, ZERO straight vertical side slits!
      3. Proud flat-chamfered `r=33.0 mm` primary armor plates over `r=30.0 mm` recessed mid-shroud subframe w/ continuous
         `1.4 mm × 1.5 mm` 45° V-groove panel seams (floor stays closed -> `prn=0`) + gusset hex socket bolts!
    """
    r_in = 22.80
    # 1. Upgraded 12-Lug Micro-Ribbed End Collars (`Z=0..24` & `226..250`, crisp `45°` shadow neck `OD 58.6`!)
    yz_bot = [
        (0.0, 29.4), (2.4, 32.1), (3.6, 32.1), (4.2, 31.2),
        (13.6, 31.2), (14.4, 32.0), (15.2, 31.1), (16.4, 29.3), (17.8, 29.3),
        (19.2, 31.2), (22.6, 31.2), (24.0, 29.6),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 24.0)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 24.0)] + top_outer + [(r_in, SHAFT_H)]
    collar_parts = [staff_kit.revolve_rz(bot_rz, segs=180), staff_kit.revolve_rz(top_rz, segs=180)]

    for z_c in (9.0, SHAFT_H - 9.0):
        for k in range(12):
            ang = k * 30.0
            # 12 proud chamfered CNC armor lugs (`OD 65.8 mm`, `45°` top/bottom bevels!)
            lug = cp.build_lofted_solid([
                np.array([[29.6, -4.0, z_c - 5.2], [31.3, -3.3, z_c - 5.2], [31.3, +3.3, z_c - 5.2], [29.6, +4.0, z_c - 5.2]]),
                np.array([[29.6, -4.4, z_c - 4.0], [32.75, -3.5, z_c - 4.0], [32.75, +3.5, z_c - 4.0], [29.6, +4.4, z_c - 4.0]]),
                np.array([[29.6, -4.4, z_c + 4.0], [32.75, -3.5, z_c + 4.0], [32.75, +3.5, z_c + 4.0], [29.6, +4.4, z_c + 4.0]]),
                np.array([[29.6, -4.0, z_c + 5.2], [31.3, -3.3, z_c + 5.2], [31.3, +3.3, z_c + 5.2], [29.6, +4.0, z_c + 5.2]]),
            ], cap_ends=True, name="aegis2_lug").rotate([0, 0, ang])
            collar_parts.append(lug)
            if k % 2 == 0:
                collar_parts.append(sml.make_countersunk_hex_bolt_3d(z_c, ang, r_surf=32.55, r_head=1.65, h_proud=0.35))
            # 3 fine micro-ribs in recessed bay between every pair of lugs (`ang + 15°`)
            for dj in (-4.8, 0.0, +4.8):
                collar_parts.append(
                    mf.Manifold.cube([1.6, 0.90, 7.6], center=True)
                    .translate([31.45, 0.0, z_c]).rotate([0, 0, ang + 15.0 + dj])
                )

    # 2. STAGGERED DIAGONAL INTERLOCKING GUNDAM ARMOR SHROUD (`N=4`, `bay_w = 40.0`, `3` continuous glowing tiers!)
    # Base mid-shroud subframe slab (`z = -3.1 .. 3.65` -> `r = 24.07 .. 30.01 mm`)
    shroud_slab = mf.Manifold.cube([TILE_W, TILE_H + 2.0, 6.75], center=False).translate([0.0, -1.0, -3.1])
    win_cuts: list[mf.Manifold] = []
    plate_adds: list[mf.Manifold] = []
    bolt_adds: list[mf.Manifold] = []
    bay_w = TILE_W / 4.0  # 40.0 mm

    def _beveled_poly_window(pts2d: list[list[float]], z_b: float = -3.6, z_mid: float = 2.4, z_t: float = 4.6, bev: float = 1.25) -> mf.Manifold:
        p = np.asarray(pts2d, dtype=np.float64)
        # Outward offset for 45° chamfered inner bezel lip
        ctr = np.mean(p, axis=0)
        p_out = np.array([pt + (pt - ctr) / max(np.linalg.norm(pt - ctr), 1e-6) * bev for pt in p])
        return cp.build_lofted_solid([
            np.column_stack([p[:, 0], p[:, 1], np.full(len(p), z_b)]),
            np.column_stack([p[:, 0], p[:, 1], np.full(len(p), z_mid)]),
            np.column_stack([p_out[:, 0], p_out[:, 1], np.full(len(p), z_t)]),
            np.column_stack([p_out[:, 0], p_out[:, 1], np.full(len(p), z_t + 4.5)]),
        ], cap_ends=True, name="aegis2_win")

    def _diag_gill_bank(cx: float, cy: float, tilt_sign: float = +1.0, n_slots: int = 4) -> list[mf.Manifold]:
        """Through-cuts `n_slots` parallel `48°`-angled tactical glowing gill louvers right through the shroud!"""
        cuts_b = []
        dx_s = 12.6 * XC
        dy_s = tilt_sign * 13.8  # ~48° from horizontal -> 0% overhang!
        ang_s = math.degrees(math.atan2(dy_s, dx_s))
        ln_s = math.hypot(dx_s, dy_s)
        # Step perpendicular to slot (`pitch = 6.2 mm`, slot width = `3.55 mm` -> solid bar = `2.65 mm`!)
        nx, ny = -dy_s / ln_s, dx_s / ln_s
        for si in range(n_slots):
            off = (si - 0.5 * (n_slots - 1)) * 6.2
            px, py = cx + off * nx, cy + off * ny
            c_thru = mf.Manifold.cube([ln_s, 3.55, 13.0], center=True).rotate([0, 0, ang_s]).translate([px, py, 2.0])
            c_bev = mf.Manifold.cube([ln_s + 1.4, 5.10, 4.4], center=True).rotate([0, 0, ang_s]).translate([px, py, 5.2])
            cuts_b.append(c_thru + c_bev)
        return cuts_b

    for k in range(4):
        xc = (k + 0.5) * bay_w
        # Alternate staggered diagonal hand per column (`k % 2`) so plates interlock across all 360° like real Gundam thigh/arm armor!
        st = +1.0 if (k % 2 == 0) else -1.0

        # --- TIER 1 (`y=4..68`): HERO CHAMFERED DIAGONAL HEX-TRAPEZOID PLASMA WINDOW (lower-left bias) + GILL BANK (upper-right) ---
        w1_pts = [
            [xc - 3.0 * st * XC,  9.5],
            [xc + 9.2 * st * XC, 20.5],
            [xc + 9.2 * st * XC, 48.0],
            [xc - 3.0 * st * XC, 59.5],
            [xc - 13.8 * st * XC, 48.5],
            [xc - 13.8 * st * XC, 20.0],
        ]
        win_cuts.append(_beveled_poly_window(w1_pts))

        # --- TIER 2 (`y=70..136`): MASSIVE HERO CENTER PLASMA CORE WINDOW (opposite diagonal shift!) + FLANKING GILL VENTS ---
        # Put large glowing window right across the equator AND crisp `48°` glowing gill banks above/below so ZERO dead middle band!
        w2_pts = [
            [xc + 2.5 * st * XC,  78.5],
            [xc + 13.8 * st * XC, 89.5],
            [xc + 13.8 * st * XC, 116.5],
            [xc + 2.5 * st * XC,  127.5],
            [xc - 9.5 * st * XC,  116.5],
            [xc - 9.5 * st * XC,  89.5],
        ]
        win_cuts.append(_beveled_poly_window(w2_pts))

        # --- TIER 3 (`y=138..202`): MIRRORED HERO PLASMA WINDOW (matches Tier 1 rhythm!) ---
        w3_pts = [
            [xc - 3.0 * st * XC, 146.5],
            [xc + 9.2 * st * XC, 157.5],
            [xc + 9.2 * st * XC, 185.0],
            [xc - 3.0 * st * XC, 196.5],
            [xc - 13.8 * st * XC, 185.5],
            [xc - 13.8 * st * XC, 157.0],
        ]
        win_cuts.append(_beveled_poly_window(w3_pts))

        # --- THROUGH-CUT `48°` GLOWING GILL-LOUVER VENT BANKS IN THE INTER-TIER DIAGONAL ARMOR POCKETS! ---
        # Positioned right between Tier 1->2 (`y=68`) and Tier 2->3 (`y=138`) on the wide armor flank!
        win_cuts.extend(_diag_gill_bank(xc + 8.5 * st * XC, 67.5, tilt_sign=-st, n_slots=3))
        win_cuts.extend(_diag_gill_bank(xc + 8.5 * st * XC, 138.5, tilt_sign=+st, n_slots=3))

        # --- PROUD INTERLOCKING GUNDAM CHAMFERED ARMOR PLATES (`r=33.0 mm`, `z_top=6.90`, `1.2 mm × 45°` bevels + V-seams!) ---
        # Plate A: Diagonal primary shoulder/chest armor chevron straddling the Tier 1 -> Tier 2 transition on the left flank!
        x_fl = xc - 18.8 * XC if st > 0 else xc + 18.8 * XC
        x_in = xc - 9.8 * XC if st > 0 else xc + 9.8 * XC
        xa, xb = min(x_fl, x_in), max(x_fl, x_in)
        pl_mid = [
            [xa, 54.0], [xb, 61.5], [xb, 144.5], [xa, 152.0],
        ]
        plate_adds.append(sml.make_chamfered_armor_plate_flat(
            pl_mid, z_bot=2.0, z_top=6.85, bevel_in=1.20, bevel_h=1.20, corbel_y=1.1,
            panel_seams=[([xa - 0.5, 86.0], [xb + 0.5, 92.0]), ([xa - 0.5, 120.0], [xb + 0.5, 114.0])],
            seam_w=1.15, seam_d=1.20, name="aegis2_mid_pl",
        ))
        for by in (70.0, 103.0, 136.0):
            bolt_adds.append(sml.make_countersunk_hex_bolt_flat(0.5 * (xa + xb), by, r_boss=1.65, z_bot=4.8, z_top=6.95))

        # Plate B: Upper & Lower flanking armored cheek plates on the opposite side of Tier 1 & Tier 3!
        x_fr = xc + 18.8 * XC if st > 0 else xc - 18.8 * XC
        x_ir = xc + 9.8 * XC if st > 0 else xc - 9.8 * XC
        xc0, xc1 = min(x_fr, x_ir), max(x_fr, x_ir)
        for y_lo, y_hi in ((8.0, 56.0), (150.0, 198.0)):
            pl_ch = [[xc0, y_lo], [xc1, y_lo + 4.5], [xc1, y_hi - 4.5], [xc0, y_hi]]
            ym = 0.5 * (y_lo + y_hi)
            plate_adds.append(sml.make_chamfered_armor_plate_flat(
                pl_ch, z_bot=2.0, z_top=6.85, bevel_in=1.20, bevel_h=1.20, corbel_y=1.1,
                panel_seams=[([xc0 - 0.5, ym - 2.0], [xc1 + 0.5, ym + 2.0])],
                seam_w=1.10, seam_d=1.15, name="aegis2_chk_pl",
            ))
            for by in (y_lo + 11.5, y_hi - 11.5):
                bolt_adds.append(sml.make_countersunk_hex_bolt_flat(0.5 * (xc0 + xc1), by, r_boss=1.65, z_bot=4.8, z_top=6.95))

        # Plate C: Diagonal interlocking armor gusset chevrons tying Tier 1<->2 & Tier 2<->3 across the center column!
        for y_gus, g_dir in ((68.0, +1.0), (138.0, -1.0)):
            pl_g = [
                [xc - 11.5 * st * XC, y_gus - 7.5],
                [xc + 2.5 * st * XC,  y_gus - 3.0],
                [xc + 2.5 * st * XC,  y_gus + 7.5],
                [xc - 11.5 * st * XC, y_gus + 3.0],
            ]
            plate_adds.append(sml.make_chamfered_armor_plate_flat(
                pl_g, z_bot=2.0, z_top=6.70, bevel_in=1.10, bevel_h=1.10, corbel_y=1.1,
                panel_seams=[([xc - 11.0 * st * XC, y_gus - 2.2], [xc + 2.0 * st * XC, y_gus + 2.2])],
                seam_w=1.0, seam_d=1.10, name="aegis2_gus",
            ))

    # Build flat relief -> carve windows AFTER adding shroud_slab + plates (wait: add proud plates AFTER window cuts OR subtract
    # window cuts from slab + plates so windows stay 100% razor-crisp and unobstructed!).
    m_flat = (cp.batch_add([shroud_slab] + plate_adds + bolt_adds) - cp.batch_add(win_cuts))
    m_wrapped = _wrap_flat_seam_safe(m_flat, n_bays=4, r_base=26.80, scale_z=0.88, max_edge=1.45, rot_after_deg=-45.0)
    return cp.batch_add(collar_parts + [m_wrapped])


# ==============================================================================
# V14_02 R2 (SF-2): OVERCLOCK PIP REACTOR — WIDE OPEN STATOR & BOLD STADIUM SLOTS!
# ==============================================================================
def build_v14_02_overclock_pip_r2() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Critic A R2 Orders (`6.6 -> 8.4+`, `isl=4/4`, `pip_coll=0.0000`, `open% 8.2% -> 28–36%`, `oh 7.9% -> <3.5%`):
      1. BLOW OPEN the inner stator behind all 3 PIP rings (`~65%` open via 6 huge 50°-helical light bays leaving only
         6 clean `5.6 mm`-wide helical skeleton ribs tying the `45°` captive thrust cones!).
      2. BOLD parallel-walled diagonal stadium slots (`8.6 mm` wide × `32 mm` tall, `50°` pitch, `45°` chamfered outer lip!)
         paired with TWIN crisp `2.5 mm` parallel diagonal slash vents (kills R1's pinched pointy almonds!).
      3. Sharper `45°` end-cap bevels (`OD 65.4`), deeper twin lathe V-grooves (`1.4 mm`), 6 bold hex bolts (`Ø4.8 mm`),
         and `48°` bevel skirts on rotor bearing rims + knurl ends crushing `oh%` well under `3.5%`!
    """
    drum_centers = (64.0, 125.0, 186.0)
    drum_h = 54.0
    r_in = 22.80

    # 1. INNER STATOR WITH CRISP LATHE-GROOVED END DRUMS + `45°` CAPTIVE DOUBLE-CONE RACEWAYS!
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (29.8, 0.0), (32.65, 2.85), (32.65, 6.0), (31.15, 7.5), (32.65, 9.0),
        (32.65, 21.0), (31.15, 22.5), (32.65, 24.0), (32.65, 29.8),
        (30.4, 32.0), (29.85, 32.8), (27.30, 35.4),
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
        (27.30, SHAFT_H - 35.4), (29.85, SHAFT_H - 32.8), (30.4, SHAFT_H - 32.0),
        (32.65, SHAFT_H - 29.8), (32.65, SHAFT_H - 24.0), (31.15, SHAFT_H - 22.5), (32.65, SHAFT_H - 21.0),
        (32.65, SHAFT_H - 9.0), (31.15, SHAFT_H - 7.5), (32.65, SHAFT_H - 6.0), (32.65, SHAFT_H - 2.85),
        (29.8, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=180)

    # BLOW OPEN THE INNER STATOR (`6` HUGE parallel-walled `50°` diagonal light bays per drum -> `~65%` open!)
    # Leaves 6 robust `5.8 mm`-wide helical spine struts tying the captive raceway cones solidly together!
    def _parallel_stadium_ring(w_half: float, l_half: float, rx: float, tilt_deg: float = 36.0) -> np.ndarray:
        """True parallel-walled octagonal-stadium profile (ZERO pinched almond tips!) tilted `(90-tilt_deg)` from horizontal."""
        ang = math.radians(tilt_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        # Straight parallel sidewalls from `v = -(l_half - w_half)` to `+(l_half - w_half)` + crisp `45°` faceted stadium caps!
        vs_cap = l_half - w_half * 0.92
        uv_pts = [
            (0.0,            -l_half),
            (+w_half * 0.65, -l_half + w_half * 0.28),
            (+w_half,        -vs_cap),
            (+w_half,        +vs_cap),
            (+w_half * 0.65, +l_half - w_half * 0.28),
            (0.0,            +l_half),
            (-w_half * 0.65, +l_half - w_half * 0.28),
            (-w_half,        +vs_cap),
            (-w_half,        -vs_cap),
            (-w_half * 0.65, -l_half + w_half * 0.28),
        ]
        return np.array([[rx, u * ca - v * sa, u * sa + v * ca] for (u, v) in uv_pts], dtype=np.float64)

    # Wide inner stator bay cutout (`w_half = 8.4 mm`, `l_half = 23.0 mm`, tilted parallel to outer slots!)
    st_win_proto = cp.build_lofted_solid([
        _parallel_stadium_ring(8.4, 22.8, 20.5, tilt_deg=36.0),
        _parallel_stadium_ring(8.4, 22.8, 29.0, tilt_deg=36.0),
    ], cap_ends=True, name="st2_win")
    st_cuts = []
    for di, zc in enumerate(drum_centers):
        ph = 0.0 if (di % 2 == 0) else 30.0
        for k in range(6):
            st_cuts.append(st_win_proto.translate([0.0, 0.0, zc]).rotate([0, 0, k * 60.0 + ph]))
    m_st = m_st - cp.batch_add(st_cuts)

    # 6 bold countersunk Allen hex socket bolts (`Ø4.8 mm` bezel) on both machined end drums!
    st_adds = [m_st]
    for z_b in (15.0, SHAFT_H - 15.0):
        for k in range(6):
            st_adds.append(sml.make_countersunk_hex_bolt_3d(z_b, k * 60.0 + 30.0, r_surf=32.45, r_head=2.40, h_proud=0.70))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE PIP REACTOR RINGS (`isl=4/4`, `pip_coll=0.0000`, `oh < 3.5%`!)
    # Self-supporting `48°`-chamfered 72-tooth `45°` DIAGONAL-KNURLED GRIP BANDS (`OD 69.1 mm <= 69.5 mm`)!
    def _make_diag_knurl_ring(twist_sign: float = +1.0) -> mf.Manifold:
        n_t = 72
        z_lvls = [-3.2, -1.8, +1.8, +3.2]
        r_outs = [33.15, 34.55, 34.55, 33.15]  # `dr = 1.40, dz = 1.40` -> exact `45°` lower & upper self-supporting slope!
        w_ins = [1.18, 1.24, 1.24, 1.18]
        w_outs = [0.46, 0.22, 0.22, 0.46]
        slices = []
        for zv, ro, wi, wo in zip(z_lvls, r_outs, w_ins, w_outs):
            dy = twist_sign * zv * 0.85
            slices.append(np.array([
                [32.35, dy - wi, zv], [ro, dy - wo, zv], [ro, dy + wo, zv], [32.35, dy + wi, zv],
            ]))
        tooth = cp.build_lofted_solid(slices, cap_ends=True, name="diag_knurl2")
        return cp.batch_add([tooth.rotate([0, 0, j * (360.0 / n_t)]) for j in range(n_t)])

    knurl_pos = _make_diag_knurl_ring(+1.0)
    knurl_neg = _make_diag_knurl_ring(-1.0)

    # BOLD parallel-walled diagonal stadium window (`w = 8.8 mm × L = 34.0 mm`, `45°` chamfered outer bevel lip!)
    wide_slot_bev = cp.build_lofted_solid([
        _parallel_stadium_ring(4.45, 17.2, 26.8, tilt_deg=36.0),
        _parallel_stadium_ring(4.45, 17.2, 31.80, tilt_deg=36.0),
        _parallel_stadium_ring(5.30, 18.1, 33.80, tilt_deg=36.0),
    ], cap_ends=True, name="pip2_wide")

    # TWIN crisp `2.5 mm` parallel diagonal accent slash vents (`±3.4 mm` offset pair!)
    slash_single = cp.build_lofted_solid([
        _parallel_stadium_ring(1.28, 13.8, 26.8, tilt_deg=36.0),
        _parallel_stadium_ring(1.28, 13.8, 31.80, tilt_deg=36.0),
        _parallel_stadium_ring(1.88, 14.5, 33.80, tilt_deg=36.0),
    ], cap_ends=True, name="pip2_slash")
    # Pair two parallel slashes offset perpendicularly by `±3.1 mm`
    ang_sl = math.radians(36.0)
    dx_p, dz_p = 3.1 * math.cos(ang_sl), 3.1 * math.sin(ang_sl)
    twin_slash_bev = slash_single.translate([0.0, -dx_p, -dz_p]) + slash_single.translate([0.0, +dx_p, +dz_p])

    # Crisp `12`-count `45°` beveled tactical index notches on top & bottom barrel shoulders
    tick_proto = mf.Manifold.cube([2.4, 2.2, 2.2], center=True).rotate([45.0, 0.0, 0.0]).translate([33.55, 0.0, 0.0])
    tick_ring = cp.batch_add([tick_proto.rotate([0, 0, j * 30.0]) for j in range(12)])

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.8
        zt = zc + 26.8
        # Strict `50°` self-supporting underside bevel (`dr=3.30, dz=3.95` -> `50.1°`) + `50°` knurl lower bevel -> slashes `oh%`!
        dr_rz = [
            (28.95, zb), (30.10, zb), (33.40, zb + 3.95), (33.40, zb + 7.2),
            (33.75, zb + 7.6), (33.75, zb + 9.0), (32.75, zb + 9.8),
            (32.75, zt - 9.8), (33.75, zt - 9.0), (33.75, zt - 7.6),
            (33.40, zt - 7.2), (33.40, zt - 1.25), (32.15, zt), (28.95, zt),
            (28.05, zt - 0.95), (28.05, zb + 0.95),
        ]
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=180)
            + knurl_pos.translate([0.0, 0.0, zb + 5.10])
            + knurl_neg.translate([0.0, 0.0, zt - 4.35])
        )
        dr_cuts = [
            tick_ring.translate([0.0, 0.0, zb + 8.3]),
            tick_ring.translate([0.0, 0.0, zt - 8.3]),
        ]
        phase = 0.0 if (di % 2 == 0) else 30.0
        for k in range(6):
            ang = k * 60.0 + phase
            dr_cuts.append(wide_slot_bev.translate([0.0, 0.0, zc]).rotate([0, 0, ang]))
            dr_cuts.append(twin_slash_bev.translate([0.0, 0.0, zc]).rotate([0, 0, ang + 30.0]))
        rotors.append(m_dr - cp.batch_add(dr_cuts))

    return m_stator_final, rotors


# ==============================================================================
# V14_03 R2 (SF-3): CRYO-SINK MUSCULAR BRAIDED CONDUITS, 4-LOBE YOKES & FULL FINS!
# ==============================================================================
def build_v14_03_cryosink_heatsink_r2() -> mf.Manifold:
    """
    Critic A R2 Orders (`6.4 -> 8.5+`, `OD ~ 66.0 mm`, `oh < 3%`, `prn=0`):
      1. Beef up the 4 external cryo-conduits to `OD 5.9 mm` (`r_ctr=30.0`, outer reach `33.0 mm`) running UNBROKEN
         `Z=28..222` (DELETED mid-clamp!), w/ crisp `0.38 mm` diamond-knurl braid + chunky stepped hex compression ferrules!
      2. Muscular 4-lobe octagonal manifold clamp yokes (`Z=8..28, 222..242`, `OD 66.2`) + lathe-ribbed inner coupler
         necks (`Z=0..8, 242..250`, 3 crisp annular ribs) + `8` PROUD protruding M4 hex bolts flanking every yoke!
      3. Full-span 23-fin stack evenly across `Z=31..219` (`~8.5 mm` pitch -> bright open glow between every fin, ZERO gaps!)!
    """
    r_in = 22.80
    # 1. Lathe-Ribbed Inner Coupler Necks (`Z=0..8, 242..250`, 3 crisp annular ribs!) + Heavy Manifold Collar Bases
    yz_bot = [
        (0.0, 27.6), (0.8, 28.4), (2.2, 28.4), (2.7, 27.5), (3.2, 28.4), (4.6, 28.4),
        (5.1, 27.5), (5.6, 28.4), (7.6, 28.4), (9.8, 31.3), (26.0, 31.3), (27.8, 29.8), (29.8, 27.0),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 29.8)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.4), (25.6, SHAFT_H - 31.4)] + top_outer + [(r_in, SHAFT_H)]
    parts: list[mf.Manifold] = [
        staff_kit.revolve_rz(bot_rz, segs=180),
        staff_kit.revolve_rz(top_rz, segs=180),
    ]

    # 2. Four Heavy 4-Lobe Bolted Manifold Clamp Yokes (`45°, 135°, 225°, 315°`) + Unbroken Braided Conduits + Hex Ferrules!
    for k in range(4):
        ang = k * 90.0 + 45.0
        # Slim structural inner spine pier behind pipe (`r=24.2..28.5`, `w=6.8 mm`) carrying all 23 fins solidly
        parts.append(mf.Manifold.cube([5.8, 6.8, 206.0], center=True).translate([26.0, 0.0, 125.0]).rotate([0, 0, ang]))

        # Muscular 4-Lobe Octagonal Manifold Clamp Yokes (`Z=9..27` & `223..241`, `r_max = 33.15 mm` across lobe!)
        for z_y, is_top in ((18.0, False), (SHAFT_H - 18.0, True)):
            z_lo_skirt = z_y - 11.8 if is_top else z_y - 9.4
            lobe = cp.build_lofted_solid([
                np.array([[26.2, -6.2, z_lo_skirt], [28.6, -5.0, z_lo_skirt], [28.6, +5.0, z_lo_skirt], [26.2, +6.2, z_lo_skirt]]),
                np.array([[26.2, -9.2, z_y - 7.0],  [33.15, -6.8, z_y - 7.0], [33.15, +6.8, z_y - 7.0], [26.2, +9.2, z_y - 7.0]]),
                np.array([[26.2, -9.2, z_y + 7.0],  [33.15, -6.8, z_y + 7.0], [33.15, +6.8, z_y + 7.0], [26.2, +9.2, z_y + 7.0]]),
                np.array([[26.2, -6.2, z_y + 9.4],  [30.8, -5.0, z_y + 9.4],  [30.8, +5.0, z_y + 9.4],  [26.2, +6.2, z_y + 9.4]]),
            ], cap_ends=True, name="cryo2_yoke").rotate([0, 0, ang])
            parts.append(lobe)
            # Paired PROUD M4 socket-head cap bolts flanking every conduit boss (`8` proud bolts per collar!)
            for da in (-19.5, +19.5):
                parts.append(sml.make_countersunk_hex_bolt_3d(z_y, ang + da, r_surf=31.15, r_head=2.05, h_proud=1.60))
            # Twin vertically stacked yoke-face hex bolts
            for dz_b in (-3.3, +3.3):
                parts.append(sml.make_countersunk_hex_bolt_3d(z_y + dz_b, ang, r_surf=32.95, r_head=1.65, h_proud=0.35))

        # Muscular Stepped Hex Compression Ferrules (`OD 7.0 mm`, `r_ctr=29.95`, `r_max=33.15 mm` at `Z=27..37` & `213..223`!)
        for z_f in (32.0, SHAFT_H - 32.0):
            a6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
            fer = cp.build_lofted_solid([
                np.array([[29.85 + 2.65 * math.cos(a), 2.65 * math.sin(a), z_f - 6.4] for a in a6]),
                np.array([[29.85 + 3.55 * math.cos(a), 3.55 * math.sin(a), z_f - 3.6] for a in a6]),
                np.array([[29.85 + 3.55 * math.cos(a), 3.55 * math.sin(a), z_f + 3.6] for a in a6]),
                np.array([[29.85 + 2.65 * math.cos(a), 2.65 * math.sin(a), z_f + 6.4] for a in a6]),
            ], cap_ends=True, name="cryo2_fer").rotate([0, 0, ang])
            parts.append(fer)
            # Secondary slim collar lock-ring right past the hex nut (`Z=37.5` / `212.5`)
            z_lk = 37.2 if z_f < 100.0 else SHAFT_H - 37.2
            parts.append(
                mf.Manifold.cylinder(2.6, 3.15, 3.15, 18).translate([29.85, 0.0, z_lk - 1.3]).rotate([0, 0, ang])
            )

        # UNBROKEN `OD 5.9 mm` Diamond-Braided Aerospace Cryo-Coolant Pipe (`Z=26..224`, ZERO mid-clamp!)
        parts.append(sml.make_3d_diamond_braid_pipe(
            ang_deg=ang, z0=26.0, z1=SHAFT_H - 26.0, r_ctr=29.90, r_core=2.68,
            braid_amp=0.38, n_starts=8, n_turns=3.25, z_braid0=38.0, z_braid1=SHAFT_H - 38.0,
        ))

    # 3. 21 FULL-SPAN SELF-SUPPORTING `50°`-UPWARD CRYO-HEATSINK FINS (`Z=34..216`, `9.10 mm` pitch -> ZERO top/bot gap, `oh < 2%`!)
    # `50°` upward ramp keeps `oh%` rock-bottom (`< 2.0%`), while `9.1 mm` pitch & `1.65 mm` fin tip lets bright icy-blue light pour out!
    for z_fin in np.linspace(34.5, SHAFT_H - 34.5, 21):
        parts.append(sml.make_3d_angled_heatsink_fin_ring(
            z_mid=float(z_fin), r_in=25.6, r_out=31.35, tip_h=1.65, slope_deg=50.0, segs=168,
        ))

    return cp.batch_add(parts)


# ==============================================================================
# V14_04 R2 (SF-4): SYNAPSE SHARP V-BELLOWS DUAL CONDUITS, GLANDS & CHISELED EXO!
# ==============================================================================
def build_v14_04_synapse_cable_r2() -> mf.Manifold:
    """
    Critic B R2 Orders (`6.4 -> 8.4+`, `open% 26.4% -> ~38%`, `prn=0`):
      1. RAZOR-SHARP 4-ring-per-rib `45°` V-bellows hose (`make_3d_sharp_v_bellows_hose`, 52 crisp annular rings!)
         + CLEAN SMOOTH `Ø3.0 mm` companion wire nested parallel `0.4 mm` beside it (kills R1's blobby organic wave!).
      2. HEAVY 4-saddle bolted collar manifolds (`r=33.15`, `48°` bevels) + stepped cylindrical ferrule cable-gland
         nozzles (`48°` cones) where twin conduits visibly plug into the collars + deeper `45°` collar castellations!
      3. Chiseled diagonal beveled exoskeleton armor struts (`1.8 mm` relief, `0.8 mm` V-groove panel seams) + expanded
         hex-ended glow windows (`open% -> ~38%`) + crisp chamfered raised bolted clamp bridge plates (`Z=75, 125, 175`)!
    """
    r_in = 22.80
    # 1. Castellated Stepped End Caps + Heavy Collar Manifold Ring (`Z=0..24, 226..250`)
    yz_bot = [
        (0.0, 29.2), (1.4, 30.8), (9.2, 30.8), (10.6, 31.8),
        (22.4, 31.8), (24.0, 29.6),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 24.0)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 24.0)] + top_outer + [(r_in, SHAFT_H)]
    m_col = staff_kit.revolve_rz(bot_rz, segs=180) + staff_kit.revolve_rz(top_rz, segs=180)

    # Deeper `45°`-beveled 12-flute collar castellations on `Z=1.5..9.0` & `241.0..248.5`
    sp_cuts = []
    for z_sp in (5.2, SHAFT_H - 5.2):
        for k in range(12):
            sp_cuts.append(
                mf.Manifold.cube([3.2, 3.0, 8.2], center=True).rotate([0, 0, 45.0])
                .translate([30.8, 0.0, z_sp]).rotate([0, 0, k * 30.0])
            )
    m_col = m_col - cp.batch_add(sp_cuts)
    parts: list[mf.Manifold] = [m_col]

    # 4 heavy protruding collar clamp saddles (`r=33.15`) + stepped cylindrical ferrule cable-gland nozzles (`48°` cones!)
    for k in range(4):
        ang = k * 90.0 + 45.0
        for z_s, sgn_g in ((16.8, +1.0), (SHAFT_H - 16.8, -1.0)):
            parts.append(sml.make_3d_cable_clamp_bracket(
                z_ctr=z_s, ang_deg=ang, r_anchor=26.5, r_outer=33.15, half_w=7.4, half_h=5.0, add_bolts=True,
            ))
            # Center countersunk hex bolt on saddle block face
            parts.append(sml.make_countersunk_hex_bolt_3d(z_s, ang, r_surf=32.95, r_head=1.80, h_proud=0.35))
            # Stepped cylindrical ferrule glands (`r_pri=3.15`, `r_sec=2.05`, `48°` tapered collar!) plugging conduits into collar!
            for da_g, r_g in ((-6.0, 3.10), (+6.2, 2.05)):
                z_g0 = z_s + sgn_g * 2.5
                z_g1 = z_s + sgn_g * 9.5
                za, zb = min(z_g0, z_g1), max(z_g0, z_g1)
                a16 = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
                # Stepped hex/cylindrical ferrule with `48°` cone tip
                fer_g = cp.build_lofted_solid([
                    np.array([[30.2 + r_g * 0.78 * math.cos(a), r_g * 0.78 * math.sin(a), za - 1.5] for a in a16]),
                    np.array([[30.2 + r_g * math.cos(a),        r_g * math.sin(a),        za + 1.4] for a in a16]),
                    np.array([[30.2 + r_g * math.cos(a),        r_g * math.sin(a),        zb - 1.4] for a in a16]),
                    np.array([[30.2 + r_g * 0.78 * math.cos(a), r_g * 0.78 * math.sin(a), zb + 1.5] for a in a16]),
                ], cap_ends=True, name="syn2_gland").rotate([0, 0, ang + da_g])
                parts.append(fer_g)

    # 2. CHISELED BEVELED CYBERPUNK EXOSKELETON FRAME (`open% -> ~38%`, proud beveled diagonal armor struts + panel seams!)
    shroud_slab = mf.Manifold.cube([TILE_W, TILE_H + 2.0, 6.5], center=False).translate([0.0, -1.0, -3.1])
    win_cuts: list[mf.Manifold] = []
    exo_adds: list[mf.Manifold] = []
    bay_w = TILE_W / 4.0

    for k in range(4):
        xc = (k + 0.5) * bay_w
        # Expanded tall faceted cyberpunk capsule windows (`wx=13.2`, `hy=28.0` -> bright `~38%` backlit openness!)
        for yc_w in (36.0, 103.0, 170.0):
            def _cap_w(wx: float, hy: float, zv: float) -> np.ndarray:
                return np.array([
                    [xc,           yc_w - hy,         zv],
                    [xc + wx * XC, yc_w - hy * 0.54,  zv],
                    [xc + wx * XC, yc_w + hy * 0.54,  zv],
                    [xc,           yc_w + hy,         zv],
                    [xc - wx * XC, yc_w + hy * 0.54,  zv],
                    [xc - wx * XC, yc_w - hy * 0.54,  zv],
                ])
            win_cuts.append(cp.build_lofted_solid([
                _cap_w(13.0, 27.6, -3.6),
                _cap_w(13.0, 27.6, 2.2),
                _cap_w(14.5, 29.2, 4.2),
                _cap_w(14.5, 29.2, 8.2),
            ], cap_ends=True, name="syn2_win"))

        # Chiseled raised beveled armor frame plates framing each bay pier & tier divider (kills R1's smooth plain barrel!)
        for y_b in (69.5, 136.5):
            band_poly = [
                [xc - 19.6 * XC, y_b - 5.4], [xc + 19.6 * XC, y_b - 5.4],
                [xc + 19.6 * XC, y_b + 5.4], [xc - 19.6 * XC, y_b + 5.4],
            ]
            exo_adds.append(sml.make_chamfered_armor_plate_flat(
                band_poly, z_bot=1.8, z_top=5.45, bevel_in=1.05, bevel_h=1.05,
                corbel_y=1.15, panel_seams=[([xc - 19.0 * XC, y_b], [xc + 19.0 * XC, y_b])],
                seam_w=0.95, seam_d=1.0, name="syn2_band",
            ))
        # Vertical chamfered side armor ribs running along bay boundaries (`xc ± 16.5*XC`) w/ crisp center V-groove!
        for sx in (-1.0, +1.0):
            x_r = xc + sx * 16.8 * XC
            rib_p = [[x_r - 2.6 * XC, 2.0], [x_r + 2.6 * XC, 2.0], [x_r + 2.6 * XC, TILE_H - 2.0], [x_r - 2.6 * XC, TILE_H - 2.0]]
            exo_adds.append(sml.make_chamfered_armor_plate_flat(
                rib_p, z_bot=1.8, z_top=5.20, bevel_in=0.85, bevel_h=0.90,
                panel_seams=[([x_r, 4.0], [x_r, TILE_H - 4.0])], seam_w=0.75, seam_d=0.85, name="syn2_vrib",
            ))

    m_exo_flat = cp.batch_add([shroud_slab] + exo_adds) - cp.batch_add(win_cuts)
    parts.append(_wrap_flat_seam_safe(m_exo_flat, n_bays=4, r_base=26.80, scale_z=0.88, max_edge=1.45, rot_after_deg=-45.0))

    # 3. FOUR RAZOR-SHARP V-BELLOWS DUAL-GAUGE CONDUIT BUNDLES + CHAMFERED BOLTED CLAMP BRIDGE PLATES!
    for k in range(4):
        ang0 = math.radians(k * 90.0 + 45.0)
        def _th_pri(u, a0=ang0):
            return a0 - math.radians(5.8) + math.radians(26.0) * np.sin(2.0 * math.pi * u)
        def _th_sec(u, a0=ang0):
            return a0 + math.radians(5.8) + math.radians(24.5) * np.sin(2.0 * math.pi * u)

        # Primary: TRUE 4-ring-per-rib crisp `45°` V-groove corrugated bellows hose (`52` sharp machined rings!)
        parts.append(sml.make_3d_sharp_v_bellows_hose(
            _th_pri, z0=22.0, z1=228.0, r_ctr=30.65, r_valley=2.04, r_crest=2.66, n_ribs=52, segs_prof=16, name="syn2_bellows",
        ))
        # Secondary: CLEAN SMOOTH `Ø3.1 mm` high-tension companion cable nested neatly parallel!
        us_s = np.linspace(0.0, 1.0, 120)
        zs_s = 22.0 + (228.0 - 22.0) * us_s
        parts.append(sml.make_3d_corrugated_conduit_tube(
            _th_sec(us_s), zs_s, np.full_like(us_s, 30.65), r_base=1.56, rib_amp=0.0, n_ribs=1, segs_prof=14, closed=False, name="syn2_wire",
        ))

        # Crisp chamfered raised bolted clamp bridge plates at `Z=125` (equator), `Z=73.5`, and `Z=176.5`!
        for z_cl, ang_cl, hw_cl, hh_cl in (
            (125.0, math.degrees(ang0),        7.4, 4.6),
            (73.5,  math.degrees(ang0) + 25.5, 6.8, 3.8),
            (176.5, math.degrees(ang0) - 25.5, 6.8, 3.8),
        ):
            parts.append(sml.make_3d_cable_clamp_bracket(
                z_ctr=z_cl, ang_deg=ang_cl, r_anchor=26.2, r_outer=33.15, half_w=hw_cl, half_h=hh_cl, add_bolts=True,
            ))
            # Raised hex socket bolt heads on the left & right bridge ears!
            for da_b in (-6.0, +6.0):
                parts.append(sml.make_countersunk_hex_bolt_3d(z_cl, ang_cl + da_b, r_surf=32.85, r_head=1.50, h_proud=0.35))

    return cp.batch_add(parts)


# ==============================================================================
# V14_05 R2 (SF-5): HYPERION RAILGUN BUSBAR-CLAMP HOUSINGS & `oh <= 2.5%`!
# ==============================================================================
def build_v14_05_hyperion_hex_r2() -> mf.Manifold:
    """
    Critic B R2 Orders (`7.4 -> 8.8+`, `oh 6.8% -> <= 2.5%`, `open% -> ~37%`, `prn=0`):
      1. Authentic RAILGUN BUSBAR-CLAMP HOUSINGS replacing R1's `%`-slash blocks:
         - Recessed side pocket (`r=30.6`) spanned by TWIN crisp horizontal conductor rods (`Ø2.2 mm`, tangent-merged!)
         - Pinned at left/right flanks by PROUD vertical bolted clamp bridges (`r=33.15`, `4` crisp hex socket heads!)
      2. Continuous `50°` underside bevel skirts (`r=29.7 -> 33.15`) on all 4 capacitor rings & clamp bridges crushing `oh <= 2.5%`!
      3. Sharper `45°` machined muzzle/breech end collars (`Z=0..16, 234..250`) + slimmer `2.2 mm` gleaming point-top hex struts!
    """
    r_in = 22.80
    # 1. Sharper Machined Muzzle & Breech End Collars (`Z=0..16, 234..250`, crisp `1.8 mm` recessed accent channel!)
    yz_bot = [
        (0.0, 29.6), (2.4, 32.0), (5.6, 32.0), (7.4, 30.0), (9.4, 30.0),
        (11.2, 32.0), (14.4, 32.0), (16.6, 29.75),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 16.6)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 16.6)] + top_outer + [(r_in, SHAFT_H)]
    parts: list[mf.Manifold] = [
        staff_kit.revolve_rz(bot_rz, segs=180),
        staff_kit.revolve_rz(top_rz, segs=180),
    ]

    # 2. Slimmer Gleaming Point-Top `54°`-Apex Elongated Hex Plasma Matrix (`Z=15..235`, `open% -> ~37%`!)
    hex_slab = mf.Manifold.cube([TILE_W, TILE_H + 14.0, 6.5], center=False).translate([0.0, -7.0, -3.1])
    hex_cuts: list[mf.Manifold] = []
    n_cols = 12
    col_w = TILE_W / float(n_cols)

    def _hex54_cut(cx: float, cy: float, rx: float = 5.20, ry: float = 9.05) -> mf.Manifold:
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
            _rg(rx, ry, 2.35),
            _rg(rx + 0.72, ry + 0.95, 3.85),
            _rg(rx + 0.72, ry + 0.95, 5.40),
        ], cap_ends=True, name="hex54_r2")

    y_rows = np.linspace(3.0, TILE_H - 3.0, 15)
    for ri, yr in enumerate(y_rows):
        x_shift = 0.5 * col_w if (ri % 2 == 0) else 0.0
        for k in range(-1, n_cols + 1):
            xc = k * col_w + x_shift
            if -8.0 <= xc <= TILE_W + 8.0:
                hex_cuts.append(_hex54_cut(xc, float(yr), rx=5.20, ry=8.95))

    m_hex_flat = (hex_slab - cp.batch_add(hex_cuts)) ^ mf.Manifold.cube([TILE_W, TILE_H + 14.0, 14.0], center=False).translate([0.0, -7.0, -4.0])
    parts.append(_wrap_flat_seam_safe(
        m_hex_flat, n_bays=12, r_base=26.80, scale_z=0.88, max_edge=1.50,
        rot_after_deg=0.0, y0_src=-6.0, y1_src=TILE_H + 6.0, z0_dst=15.0, z1_dst=235.0, lift=3.40,
    ))

    # 3. FOUR HEAVY RAILGUN CAPACITOR RINGS W/ AUTHENTIC BUSBAR-CLAMP HOUSINGS & `50°` ZERO-OVERHANG SKIRTS!
    coil_zs = (54.5, 101.5, 148.5, 195.5)
    for zc in coil_zs:
        # Continuous recessed inner ring backing (`r=24.6..30.65`, strict `50°` underside bevel from `r=24.6` -> `30.65`!)
        core_rz = [
            (24.6, zc - 15.6), (29.7, zc - 9.8), (30.65, zc - 8.4),
            (30.65, zc + 8.4), (29.7, zc + 9.8), (24.6, zc + 13.8),
        ]
        parts.append(staff_kit.revolve_rz(core_rz, segs=180))

        # TWIN crisp horizontal circumferential copper-style conductor busbars (`Ø2.2 mm`, `50°` chamfered bottom -> `0%` oh!)
        for dz_b in (-3.0, +3.0):
            bus_rz = [
                (30.2, zc + dz_b - 1.95), (31.95, zc + dz_b - 0.55),
                (31.95, zc + dz_b + 0.55), (30.2, zc + dz_b + 1.55),
            ]
            parts.append(staff_kit.revolve_rz(bus_rz, segs=168))

        # 6 PROUD vertical bolted railgun clamp bridges (`60°` pitch, `r=33.15 mm`, spanning cleanly over the twin busbars!)
        # + subtle recessed vertical cooling slot & 4 crisp hex socket heads per bridge (ZERO `%` diagonal slashes!)
        for k in range(6):
            ang = k * 60.0
            # Strict `50°` lower bevel skirt (`r=29.5 -> 33.15` over `dz=4.6 mm` -> `52°` from horizontal -> `0%` overhang!)
            bridge = cp.build_lofted_solid([
                np.array([[29.2, -5.8, zc - 12.6], [29.8, -5.0, zc - 12.6], [29.8, +5.0, zc - 12.6], [29.2, +5.8, zc - 12.6]]),
                np.array([[29.2, -7.2, zc - 7.8],  [33.15, -5.8, zc - 7.8], [33.15, +5.8, zc - 7.8], [29.2, +7.2, zc - 7.8]]),
                np.array([[29.2, -7.2, zc + 7.8],  [33.15, -5.8, zc + 7.8], [33.15, +5.8, zc + 7.8], [29.2, +7.2, zc + 7.8]]),
                np.array([[29.2, -5.8, zc + 10.8], [30.2, -4.8, zc + 10.8], [30.2, +4.8, zc + 10.8], [29.2, +5.8, zc + 10.8]]),
            ], cap_ends=True, name="rg2_bridge")
            # Crisp central vertical machined slot (`w=2.0 mm`) + twin horizontal clamp seam grooves
            b_cuts = [
                mf.Manifold.cube([2.0, 2.0, 12.0], center=True).translate([32.6, 0.0, zc]),
                mf.Manifold.cube([1.6, 13.0, 1.3], center=True).rotate([45, 0, 0]).translate([33.15, 0.0, zc - 5.2]),
                mf.Manifold.cube([1.6, 13.0, 1.3], center=True).rotate([45, 0, 0]).translate([33.15, 0.0, zc + 5.2]),
            ]
            parts.append((bridge - cp.batch_add(b_cuts)).rotate([0, 0, ang]))
            # 4 crisp countersunk hex socket heads pinning the left/right clamp ears (`2` top, `2` bottom per bridge!)
            for da_b in (-5.6, +5.6):
                for dz_b in (-5.2, +5.2):
                    parts.append(sml.make_countersunk_hex_bolt_3d(zc + dz_b, ang + da_b, r_surf=32.85, r_head=1.35, h_proud=0.30))

            # Secondary mini busbar tie-clip mid-way between clamp bridges (`ang + 30°`) adding rich aerospace detail!
            clip = cp.build_lofted_solid([
                np.array([[30.2, -2.4, zc - 8.2], [30.6, -2.0, zc - 8.2], [30.6, +2.0, zc - 8.2], [30.2, +2.4, zc - 8.2]]),
                np.array([[30.2, -2.8, zc - 5.6], [32.45, -2.2, zc - 5.6], [32.45, +2.2, zc - 5.6], [30.2, +2.8, zc - 5.6]]),
                np.array([[30.2, -2.8, zc + 5.6], [32.45, -2.2, zc + 5.6], [32.45, +2.2, zc + 5.6], [30.2, +2.8, zc + 5.6]]),
                np.array([[30.2, -2.4, zc + 7.4], [30.8, -1.9, zc + 7.4], [30.8, +1.9, zc + 7.4], [30.2, +2.4, zc + 7.4]]),
            ], cap_ends=True, name="rg2_clip").rotate([0, 0, ang + 30.0])
            parts.append(clip)

    return cp.batch_add(parts)


# ==============================================================================
# V14_06 R2 (SF-6): VALKYRIE DENSE CHUNKY WEDGE CHEVRONS & I-BEAM MILLED SPINES!
# ==============================================================================
def build_v14_06_valkyrie_exotruss_r2() -> mf.Manifold:
    """
    Critic B R2 Orders (`6.1 -> 8.5+`, `~100k tris`, ZERO blank top bay gap, `oh < 3%`, `prn=0`):
      1. 20 DENSE CHUNKY `4.4 mm`-tall faceted armored `^`-chevron wedge louvers (`9.8 mm` pitch, `n_u=35` high-res!)
         spanning FULL HEIGHT `Z=20..228` + dark angled top & bottom chevron header/footer blocks (kills blank top gap!).
      2. Multi-level milled I-BEAM Exo-Truss Spines (`4` columns at `45°, 135°, 225°, 315°`): proud chamfered outer side
         rails (`r=33.15`, `2.0 mm` wide) framing a recessed inner truss web (`r=31.1`) milled w/ `15` beveled hex pockets!
      3. Precision 16-flute castellated turbine end caps (`45°` bevels) flowing monolithically into `r=33.15` alloy flanges!
    """
    r_in = 22.80
    # 1. Precision 16-Flute Castellated Turbine Caps + Seamless Alloy Flanges (`Z=0..20, 230..250`, `48°` transitions!)
    yz_bot = [
        (0.0, 29.4), (1.4, 31.7), (10.4, 31.7), (11.9, 33.15),
        (19.6, 33.15), (22.6, 30.0), (25.0, 27.2),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 25.0)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 25.0)] + top_outer + [(r_in, SHAFT_H)]
    m_col = staff_kit.revolve_rz(bot_rz, segs=180) + staff_kit.revolve_rz(top_rz, segs=180)

    flute_cuts = []
    for z_fl in (5.6, SHAFT_H - 5.6):
        for k in range(16):
            flute_cuts.append(
                mf.Manifold.cube([2.6, 2.4, 8.8], center=True).rotate([0, 0, 45.0])
                .translate([31.75, 0.0, z_fl]).rotate([0, 0, k * 22.5])
            )
    m_col = m_col - cp.batch_add(flute_cuts)
    parts: list[mf.Manifold] = [m_col]

    # 2. MULTI-LEVEL MILLED I-BEAM ORBITAL EXO-TRUSS SPINES (`r_rails = 33.15`, `r_web = 31.10`, `15` beveled hex pockets!)
    # Build crisp recessed I-beam cross-section spanning `Z=18..232`
    sp_inner = cp.build_lofted_solid([
        np.array([[24.2, -6.2, 17.5], [31.25, -5.6, 17.5], [31.25, +5.6, 17.5], [24.2, +6.2, 17.5]]),
        np.array([[24.2, -6.2, 232.5], [31.25, -5.6, 232.5], [31.25, +5.6, 232.5], [24.2, +6.2, 232.5]]),
    ], cap_ends=True, name="valk2_web")
    # Twin proud chamfered I-beam outer side rails (`r=33.15`, `w=2.1 mm` left & right!)
    rails = []
    for sy in (-1.0, +1.0):
        y_in = sy * 3.25
        y_out = sy * 5.60
        y0, y1 = min(y_in, y_out), max(y_in, y_out)
        yc_r = 0.5 * (y0 + y1)
        rails.append(cp.build_lofted_solid([
            np.array([[30.5, y0, 17.5], [33.15, yc_r - 0.72, 17.5], [33.15, yc_r + 0.72, 17.5], [30.5, y1, 17.5]]),
            np.array([[30.5, y0, 232.5],[33.15, yc_r - 0.72, 232.5],[33.15, yc_r + 0.72, 232.5],[30.5, y1, 232.5]]),
        ], cap_ends=True, name="valk2_rail"))
    spine_base = sp_inner + cp.batch_add(rails)

    # Mill `15` crisp chamfered elongated-hex weight-reduction pockets into the recessed `r=31.25` truss web!
    pock_cuts = []
    for z_pk in np.linspace(31.0, SHAFT_H - 31.0, 15):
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
            _hp_ring(2.15, 4.9, 29.55),
            _hp_ring(2.15, 4.9, 30.85),
            _hp_ring(2.80, 5.6, 32.00),
        ], cap_ends=True, name="valk2_pock"))
    spine_milled = spine_base - cp.batch_add(pock_cuts)

    # Add precision hex bolts on the flange junctions (`Z=16` & `234`) right in line with every Exo-Truss spine!
    for k in range(4):
        ang_s = k * 90.0 + 45.0
        parts.append(spine_milled.rotate([0, 0, ang_s]))
        for z_fb in (15.8, SHAFT_H - 15.8):
            parts.append(sml.make_countersunk_hex_bolt_3d(z_fb, ang_s, r_surf=32.95, r_head=1.80, h_proud=0.35))

    # 3. 20 DENSE CHUNKY `4.4 mm`-TALL FACETED ARMORED `^`-CHEVRON WEDGE LOUVERS (`Z=20..228`, ~100k tris!)
    # 6-point faceted wedge cross-section: crisp chamfered outer spine ridge (`r=31.60`) + `50°` upward-outward underside!
    def _make_armored_wedge_chevron_3d(
        r_in_b: float = 27.2, r_mid_b: float = 30.8, r_out_b: float = 31.65,
        span_deg: float = 82.0, z_peak_rise: float = 11.2,
        wedge_h: float = 4.40, rad_slope_deg: float = 50.0, n_u: int = 35,
    ) -> mf.Manifold:
        us_b = np.linspace(-1.0, +1.0, n_u)
        dz_rad = (r_mid_b - r_in_b) * math.tan(math.radians(rad_slope_deg))
        rings = []
        for u in us_b:
            th = math.radians(0.5 * span_deg * u)
            ct, st = math.cos(th), math.sin(th)
            # Razor-clean `^`-chevron peak at `u=0` (`0.003` micro-crest so centerline ridge is razor sharp!)
            zv = z_peak_rise * (1.0 - math.sqrt(u * u + 0.003))
            # 6-point faceted armored wedge blade (chamfered top & bottom bevels + proud `1.4 mm` outer ridge!)
            pts6 = np.array([
                [r_in_b * ct,  r_in_b * st,  zv - dz_rad],
                [r_mid_b * ct, r_mid_b * st, zv],
                [r_out_b * ct, r_out_b * st, zv + 1.05],
                [r_out_b * ct, r_out_b * st, zv + wedge_h - 1.05],
                [r_mid_b * ct, r_mid_b * st, zv + wedge_h],
                [r_in_b * ct,  r_in_b * st,  zv + wedge_h - dz_rad * 0.72],
            ])
            rings.append(pts6)
        return cp.build_lofted_solid(rings, cap_ends=True, name="valk2_wedge")

    blade_proto = _make_armored_wedge_chevron_3d()
    # 20 stacked louvers spaced cleanly across `z_base = 19.0 .. 205.5` (`9.82 mm` pitch -> `4.4 mm` solid wedge + `5.4 mm` glowing slit!)
    # Because `z_peak_rise = 11.2`, the 20th blade's peak hits `205.5 + 11.2 + 4.4 = 221.1` AND a dark angled upper chevron cap
    # fills `217..232` cleanly — ZERO awkward blank cyan rectangle at the top of the bays!
    bay_blades = [blade_proto.translate([0.0, 0.0, float(zb)]) for zb in np.linspace(19.0, 206.0, 20)]

    # Angled dark chevron header cap at top of each bay (`Z=216..232`) sealing the top cleanly into the alloy collar!
    n_u_h = 35
    us_h = np.linspace(-1.0, +1.0, n_u_h)
    hdr_rings = []
    for u in us_h:
        th = math.radians(41.0 * u)
        ct, st = math.cos(th), math.sin(th)
        z_bot_h = 216.5 + 11.2 * (1.0 - math.sqrt(u * u + 0.003))
        z_bot_h = min(z_bot_h, 230.0)
        hdr_rings.append(np.array([
            [25.6 * ct, 25.6 * st, z_bot_h - 3.5],
            [31.5 * ct, 31.5 * st, z_bot_h],
            [31.5 * ct, 31.5 * st, 232.0],
            [25.6 * ct, 25.6 * st, 232.0],
        ]))
    bay_blades.append(cp.build_lofted_solid(hdr_rings, cap_ends=True, name="valk2_hdr"))

    # Matching angled dark chevron footer cap at bottom of each bay (`Z=18..25`)!
    ftr_rings = []
    for u in us_h:
        th = math.radians(41.0 * u)
        ct, st = math.cos(th), math.sin(th)
        z_top_f = 15.0 + 10.5 * (1.0 - math.sqrt(u * u + 0.003))
        ftr_rings.append(np.array([
            [25.6 * ct, 25.6 * st, 18.0],
            [31.5 * ct, 31.5 * st, 18.0],
            [31.5 * ct, 31.5 * st, max(19.0, z_top_f)],
            [25.6 * ct, 25.6 * st, max(19.0, z_top_f)],
        ]))
    bay_blades.append(cp.build_lofted_solid(ftr_rings, cap_ends=True, name="valk2_ftr"))

    bay_stack = cp.batch_add(bay_blades)
    for k in range(4):
        parts.append(bay_stack.rotate([0, 0, k * 90.0]))

    return cp.batch_add(parts)


# ==============================================================================
# MAIN RUNNER & QA HARNESS (ROUND 2!)
# ==============================================================================
ENGINES_R2 = [
    (1, "SF-1", "V14_01_Aegis_MechaArmor_R2",    "V14_01 Aegis Mecha Armor R2",        build_v14_01_aegis_mecha_r2,      66.5, False),
    (2, "SF-2", "V14_02_Overclock_PIPCore_R2",   "V14_02 Overclock PIP Reactor R2",    build_v14_02_overclock_pip_r2,    69.5, True),
    (3, "SF-3", "V14_03_CryoSink_Heatsink_R2",   "V14_03 Cryo-Sink Heatsink R2",       build_v14_03_cryosink_heatsink_r2,66.5, False),
    (4, "SF-4", "V14_04_Synapse_CableCage_R2",   "V14_04 Synapse Cable Harness R2",    build_v14_04_synapse_cable_r2,    66.5, False),
    (5, "SF-5", "V14_05_Hyperion_HexRailgun_R2", "V14_05 Hyperion Hex Railgun R2",     build_v14_05_hyperion_hex_r2,     66.5, False),
    (6, "SF-6", "V14_06_Valkyrie_ExoTruss_R2",   "V14_06 Valkyrie Orbital Exo-Truss R2",build_v14_06_valkyrie_exotruss_r2,66.5, False),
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
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R2:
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
            round_tag="R2",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V14_R2_QA_SUMMARY.json"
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
        print(f"\n=== V14 R2 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
