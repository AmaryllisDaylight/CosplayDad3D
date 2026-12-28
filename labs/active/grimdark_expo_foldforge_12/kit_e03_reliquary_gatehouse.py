#!/usr/bin/env python3
"""
Expo FoldForge Kit `E03` — Foldable Reliquary Gatehouse (Cycle 5 — Final Pre-Ship Micro-Polish)
===============================================================================================
Cycle 5 Museum-Grade Pre-Ship Polish addressing EVERY C4 Critic fix:
  1. CRISP STEPPED ASHLAR RUIN BREAKS ON TOP-LEFT PARAPET & MERLONS (Panel 6):
       - Replaced soft/blobby parapet erosion with explicit crisp, staggered chiseled ashlar stone
         block courses (`0.55 mm` sharp chamfers, clean mortar joints) stepping down organically
         along the ruined left parapet, protected from heavy BattleForge rounding so 2.2x Macro
         edges stay razor-sharp and drybrush-ready!
  2. TALLER/NARROWER HIGH-GOTHIC PORTAL, CLEAN VOUSSOIR-TO-ASHLAR SEAM & DECLUTTERED PIERS (Panels 1, 5, 6):
       - Refined central pointed Gothic arch to soaring proportions (`half_w = 19.2 mm`, `apex = 65.4 mm`,
         `rise/half_w = 1.43` -> `<= 36 deg` crown, cleanly below `66.2 mm` thick deck seat!).
       - Subtracted outer curved drip-hood clearance cleanly from wall ashlar BEFORE unioning the
         3-order radial-voussoir archivolt -> razor-clean curved voussoir-to-ashlar transition!
       - Deeper `7.2 mm` recessed triple bundled colonnette jambs (`y = +2.1, -0.2, -2.5 mm`).
       - Decluttered lower-right & lower-left front piers to match the Concept Art's clean dressed
         masonry with 2 crisp, surgical shell pockmarks & hairline fractures (zero noisy overlap!).
  3. RICH INTERIOR GATEHOUSE WALL MASONRY + CORBELLED SIDE-WALL DECK LEDGER & CATCH STOPS (Panel 2):
       - Boosted interior ashlar relief (`0.85..1.35 mm`, `1.35 mm` mortar) across ALL interior faces
         of both walls (including Wing A's tall back face & battlements!), added a crisp radial-jointed
         inner Gothic portal arch ring (`+1.25 mm` proud) + flanking interior pilaster responds.
       - Built bold corbelled interior stone support ledgers (`v = 8.4 -> 13.4 mm` with carved dentil
         corbel teeth & end catch piers extending cleanly past both deck ends!) so the deployed
         `10.0 mm` 2-tier vaulted deck seats positively with zero hovering edges (`0.000` ext/fold clash!).
  4. PROUDER FRONT-RIGHT CORNER TURRET CORNICE & THICKENED WING-B RUIN TRANSITION:
       - Stepped the monolithic front-right corner bastion's wrapping 3-tier machicolation cornice
         `+1.0 mm` prouder (`corbel_proj = 4.15 mm, cornice_proj = 3.95 mm` on `y_b = -2.80`) with
         full `40.3 deg` soffit bevels & interlocking stone rabbet seal (zero visible fold seam!).
       - Raised & thickened Wing B's curtain parapet (`Z = 84..93.5 mm`) and mid-to-rear transition
         pier (`y = 93..102`, `Z = 96 mm`) rising smoothly into the chunky ruined rear bastion peak!
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    CrackSpec,
    MissingStoneSpec,
    ShellCraterSpec,
    build_sculpted_rubble_drift,
)
from cosplaydad.cad.parts.terrain_forge import (
    _pointed_arch_polygon_xz,
    beveled_front_stone,
    box_xyz,
    build_chamfered_ashlar_facade,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import beveled_y_plate

from expo_12_common import (
    SnapShutterSpec,
    build_drop_lock_v2_boss,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
    build_hidden_interior_pip_hinge,
    clean_nonempty_islands,
    compute_hinge_knuckle_wall_mm,
    ensure_shield_upright,
    pointed_arch_2d,
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

KIT_ID = "E03"
SLUG = "e03_reliquary_gatehouse"
TITLE = "Foldable Reliquary Gatehouse"
GENRE = "Gothic"
COLOR_HEX = "#7D8085"
EXPECTED_BALCONY_Z = 76.2

# Core shared dimensions (mm)
WING_A_LEN = 152.0       # Main gatehouse x in [-152, 0] (+ stepped ruined left shoulder to -160!)
WING_B_LEN = 132.0       # Side guardhouse wall y in [26.24, 132.0]
WALL_CORE_T = 8.4        # Solid stone wall core v in [0.0, +8.4] (deep interior ashlar reaches +9.75!)
BASTION_PROJ = 2.80      # Projecting monolithic front-right corner bastion (`-2.8` & `+2.8`)!
LEFT_BAST_PROJ = 2.20    # Matching projecting far-left gatehouse bastion pier!
BASTION_END_Y = 25.90    # Bastion structural core end plane
RABBET_END_Y = 28.80     # Overlapping exterior stone rabbet baffle hiding the 0.34mm curtain seam!
WING_B_START_Y = 26.24   # Wing B structural start plane tucked cleanly inside the rabbet pocket!

DECK_EDGE_V = 10.40      # Strictly +0.62 mm inward of all deep interior wall ashlar (<= 9.78)
LEDGER_TIP_V = 12.15     # Bold corbelled interior stone support ledger (+1.75mm catch lip, clears 17.2mm corbels!)
CORBEL_TOP_Z = 66.10     # Deck seat = 66.20, thick = 10.00 -> Top = 76.20 mm! (Portal apex = 65.4 < 66.2!)
DECK_SEAT_Z = 66.20
DECK_THICK = 10.00
CORBEL_TIP_V = 17.20     # 8.8 mm deep sculpted 4-tier Gothic stone vault corbels!
BOSS_V = 14.70           # 4.30 mm inside deck edge -> >= 2.20 mm Z=0 solid mortise rim!

# Beefed-Up Expo-Grade Hidden Interior Corner Hinge (PLA Tough+ 245 C Safe, knuckle wall = 2.186 mm!)
HINGE_OFF = 15.0         # Center H = (-15.0, +15.0) tucked cleanly inside courtyard!
R_SHAFT = 5.45           # 10.9 mm heavy barrel diameter!
R_BAND = 5.75            # 11.5 mm gothic collar bands!
R_PIN_BASE = 2.65
R_PIN_TIP = 0.55
CONE_H = 2.95            # 35.4 deg self-supporting cone!
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_SLEEVE_CLR = 6.25      # 8.75 mm of solid stone behind wall datum (11.55 mm behind projecting bastion!)
HINGE_TOTAL_H = 64.2     # 6 beefy knuckles (10.7 mm each), cap at 65.45mm cleanly UNDER Z=66.20mm deck!
HINGE_N_KNUCKLES = 6

# Wing B Shutter Bay Layout (local u along Wing B; exact pointed_arch_2d nat_rise match!)
B_BAY_US = (48.5, 86.5)
B_BAY_HALF_W = 8.4
B_BAY_SILL_Z = 15.5
B_BAY_SPRING_Z = 32.0
B_BAY_APEX_Z = 52.0


# ==============================================================================
# High-Craft Gothic Architectural Helpers (Strict <= 41 deg Support-Free!)
# ==============================================================================
def _true_gothic_arch_xz(half_w: float, spring_z: float, apex_z: float, n_arc: int = 20) -> List[Tuple[float, float]]:
    return ensure_ccw(_pointed_arch_polygon_xz(half_w, spring_z, apex_z, n_arc=n_arc))


def _build_deep_ashlar_band(
    u0: float,
    u1: float,
    z0: float,
    z1: float,
    *,
    y_ext: float = 0.0,
    y_int: float = WALL_CORE_T,
    course_h: float = 5.8,
    block_w: float = 12.2,
    relief_min: float = 0.80,
    relief_max: float = 1.62,
    int_relief_min: float = 0.85,
    int_relief_max: float = 1.32,
    with_exterior: bool = True,
    with_interior: bool = True,
    seed: int = 301,
) -> mf.Manifold:
    """Deeply carved beveled medieval ashlar courses on BOTH exterior (-Y) & crisp bold interior (+Y <= y_int+1.34)."""
    w = u1 - u0
    if w <= 2.0 or z1 <= z0 + 2.0:
        return mf.Manifold()
    parts: List[mf.Manifold] = []
    cx = 0.5 * (u0 + u1)
    core_t = y_int - y_ext
    if with_exterior:
        ext_m = build_chamfered_ashlar_facade(
            width=w,
            core_thick=core_t,
            z0=z0,
            z1=z1,
            course_h=course_h,
            block_w=block_w,
            relief_min=relief_min,
            relief_max=relief_max,
            mortar_mm=1.24,
            both_sides=False,
            skip_prob=0.02,
            seed=seed,
        ).translate([cx, y_ext + core_t * 0.5, 0.0])
        parts.append(ext_m)
    if with_interior:
        rng = np.random.default_rng(seed + 77)
        row = 0
        z = z0
        while z < z1 - 1.2:
            bh = min(course_h * 1.04, z1 - z)
            if bh < 2.6:
                break
            off = (block_w * 0.52) if (row % 2 == 1) else 0.0
            x = u0 - off
            while x < u1 - 1.0:
                bw = block_w * float(rng.uniform(0.78, 1.22))
                bx0 = max(u0, x + 0.68)
                bx1 = min(u1, x + bw - 0.68)
                if bx1 - bx0 >= 3.6:
                    d_i = float(rng.uniform(int_relief_min, int_relief_max))
                    parts.append(
                        beveled_front_stone(bx0, bx1, z + 0.54, z + bh - 0.58, y_int, d_i, outward_sign=+1.0, anchor_mm=1.3)
                    )
                x += bw
            z += course_h * 1.04
            row += 1
    return batch_union(parts) if parts else mf.Manifold()


def _build_ashlar_stepped_plinth(
    u0: float,
    u1: float,
    y_wall: float,
    *,
    p1: float = 3.95,
    p2: float = 2.85,
    p3: float = 1.80,
    anchor_mm: float = 3.4,
    joint_pitch: float = 13.2,
) -> mf.Manifold:
    """Thick 3-tier chamfered medieval stone base plinth (`Z = 0 .. 15.6 mm`) with vertical ashlar joint seams!"""
    base = batch_union([
        beveled_y_plate(u0, u1, 0.0, 6.4, y_wall, proud_mm=p1, outward_sign=-1.0, anchor_mm=anchor_mm),
        beveled_y_plate(u0, u1, 6.0, 11.0, y_wall, proud_mm=p2, outward_sign=-1.0, anchor_mm=anchor_mm - 0.4),
        beveled_y_plate(u0, u1, 10.6, 15.6, y_wall, proud_mm=p3, outward_sign=-1.0, anchor_mm=anchor_mm - 0.8),
    ])
    v_cuts: List[mf.Manifold] = []
    for t_idx, (za, zb, pr) in enumerate(((0.2, 6.2, p1), (6.2, 10.8, p2), (10.8, 15.4, p3))):
        y_f = y_wall - pr
        u = u0 + joint_pitch * (0.55 if t_idx % 2 == 1 else 0.90)
        while u < u1 - 4.0:
            xy_v = ensure_ccw([(u - 0.55, y_f - 0.6), (u, y_f + 0.65), (u + 0.55, y_f - 0.6)])
            v_cuts.append(mf.Manifold.extrude(mf.CrossSection([xy_v]), zb - za).translate([0.0, 0.0, za]))
            u += joint_pitch
    return batch_diff(base, v_cuts) if v_cuts else base


def _build_heavy_gothic_buttress_y(
    cx: float,
    y_wall: float,
    height_mm: float,
    *,
    base_w: float = 13.4,
    base_d: float = 4.9,
    broken_top: bool = False,
    seed: int = 501,
) -> mf.Manifold:
    parts: List[mf.Manifold] = []
    parts.append(beveled_y_plate(cx - base_w * 0.5 - 1.5, cx + base_w * 0.5 + 1.5, 0.0, 6.4, y_wall, proud_mm=base_d + 1.35, outward_sign=-1.0, anchor_mm=3.6))
    parts.append(beveled_y_plate(cx - base_w * 0.5 - 0.9, cx + base_w * 0.5 + 0.9, 6.0, 11.0, y_wall, proud_mm=base_d + 0.80, outward_sign=-1.0, anchor_mm=3.2))
    parts.append(beveled_y_plate(cx - base_w * 0.5 - 0.4, cx + base_w * 0.5 + 0.4, 10.6, 15.6, y_wall, proud_mm=base_d + 0.30, outward_sign=-1.0, anchor_mm=2.8))

    z1 = min(height_mm, 44.5)
    z2 = min(height_mm, 73.0)
    tiers = [
        (15.0, z1, base_w, base_d),
        (z1 - 1.4, z2, base_w * 0.86, base_d * 0.72),
        (z2 - 1.4, height_mm, base_w * 0.74, base_d * 0.48),
    ]
    for za, zb, w, d in tiers:
        if zb <= za + 2.0:
            continue
        cap_h = min(5.4, (zb - za) * 0.28)
        parts.append(beveled_y_plate(cx - w * 0.5, cx + w * 0.5, za, zb - cap_h * 0.40, y_wall, proud_mm=d, outward_sign=-1.0, anchor_mm=2.4))
        yz_cap = [
            (y_wall + 2.0, zb - cap_h - 0.9),
            (y_wall - d, zb - cap_h - 0.9),
            (y_wall - d - 0.50, zb - cap_h - 0.20),
            (y_wall - d - 0.50, zb - cap_h + 0.95),
            (y_wall - d * 0.38, zb),
            (y_wall + 2.0, zb),
        ]
        parts.append(extrude_yz_profile(yz_cap, cx - w * 0.5 - 0.30, cx + w * 0.5 + 0.30))

    butt = batch_union(parts)
    h_cuts: List[mf.Manifold] = []
    for gz in np.arange(20.6, height_mm - 4.0, 6.0):
        if abs(gz - z1) < 2.6 or abs(gz - z2) < 2.6:
            continue
        d_at_z = base_d if gz < z1 else (base_d * 0.72 if gz < z2 else base_d * 0.48)
        y_face = y_wall - d_at_z
        yz_g = [(y_face + 0.60, gz), (y_face - 0.48, gz - 0.56), (y_face - 0.48, gz + 1.28)]
        h_cuts.append(extrude_yz_profile(yz_g, cx - base_w * 0.65, cx + base_w * 0.65))
    butt = batch_diff(butt, h_cuts) if h_cuts else butt

    if broken_top:
        # Crisp stepped chiseled ashlar break at top of ruined rear buttress!
        st1 = box_xyz(cx - base_w, cx + 0.8, y_wall - base_d - 3.5, y_wall + 4.0, height_mm - 5.4, height_mm + 6.0)
        st2 = box_xyz(cx - base_w, cx - base_w * 0.14, y_wall - base_d - 3.5, y_wall + 4.0, height_mm - 10.6, height_mm + 6.0)
        butt = batch_diff(butt, [st1, st2])
    return butt


def _build_3tier_machicolation_cornice(
    u0: float,
    u1: float,
    z_corb_bot: float,
    z_corb_top: float,
    z_cornice_top: float,
    corbel_us: Sequence[float],
    *,
    y_ext: float = 0.0,
    corbel_w: float = 4.6,
    corbel_proj: float = 4.25,
    cornice_proj: float = 4.00,
) -> mf.Manifold:
    """Deep 3-Tier Cantilevered Gothic Machicolation Corbel Course (`40.3 deg` continuous soffit -> 0% ov52!)."""
    parts: List[mf.Manifold] = []
    # Ensure dz >= 1.92 * cornice_proj so `beveled_y_plate` keeps full `1.18 * proud` 40.3-deg lower chamfer!
    z_frieze_bot = min(z_corb_top - 1.4, z_cornice_top - cornice_proj * 2.0)
    parts.append(
        beveled_y_plate(
            u0, u1, z_frieze_bot, z_cornice_top, y_ext,
            proud_mm=cornice_proj, outward_sign=-1.0, anchor_mm=3.0,
        )
    )
    parts.append(
        beveled_y_plate(
            u0, u1, z_cornice_top - 2.6, z_cornice_top + 0.35, y_ext - cornice_proj + 0.45,
            proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.8,
        )
    )
    h_tot = z_corb_top - z_corb_bot
    p1, p2, p3 = corbel_proj * 0.34, corbel_proj * 0.68, corbel_proj
    z_t1 = z_corb_bot + h_tot * 0.30
    z_t2 = z_corb_bot + h_tot * 0.62
    for cu in corbel_us:
        yz = [
            (y_ext + 2.2, z_corb_bot),
            (y_ext, z_corb_bot),
            (y_ext - p1, z_corb_bot + p1 * 1.30),
            (y_ext - p1, z_t1),
            (y_ext - p2, z_t1 + (p2 - p1) * 1.30),
            (y_ext - p2, z_t2),
            (y_ext - p3, z_t2 + (p3 - p2) * 1.30),
            (y_ext - p3, z_corb_top + 2.2),
            (y_ext + 2.2, z_corb_top + 2.2),
        ]
        parts.append(extrude_yz_profile(yz, cu - corbel_w * 0.5, cu + corbel_w * 0.5))
    return batch_union(parts)


def _build_merlon_with_coping(
    u0: float,
    u1: float,
    z_base: float,
    z_top: float,
    *,
    y_ext_face: float = -3.40,
    y_int_face: float = WALL_CORE_T,
    with_loophole: bool = True,
    cap_proud: float = 1.25,
    ruin_mode: Optional[str] = None,  # None | "chisel_left" | "chisel_right" | "ashlar_ruin_left" | "ashlar_ruin_right"
    seed: int = 401,
) -> Tuple[mf.Manifold, Optional[mf.Manifold]]:
    """
    Cycle 5 Razor-Sharp Chiseled Ashlar Gothic Merlon:
      - Intact merlons carry heavy 4-sided 40-deg beveled stone coping slabs & deep splayed loopholes.
      - Ruined merlons (`ashlar_ruin_left` / `ashlar_ruin_right`) are assembled from EXPLICIT CRISP
        CHISELED ASHLAR STONE BLOCKS (`0.55 mm` edge chamfers + discrete `0.5 mm` mortar reveals)
        stepping organically across courses — ZERO blobby/soft erosion!
    """
    w = u1 - u0
    uc = 0.5 * (u0 + u1)
    d = y_int_face - y_ext_face
    yc = 0.5 * (y_ext_face + y_int_face)

    if ruin_mode in ("ashlar_ruin_left", "ashlar_ruin_right"):
        # Build explicit razor-sharp staggered chiseled ashlar stone blocks stepping down like Concept Art!
        blocks: List[mf.Manifold] = []
        # Course 1 (`Z = z_base - 0.6 .. z_base + 5.2`): 2 crisp ashlar blocks across base
        mid1 = u0 + w * (0.44 if ruin_mode == "ashlar_ruin_left" else 0.56)
        for bx0, bx1, d_off in ((u0, mid1 - 0.35, 0.25), (mid1 + 0.35, u1, 0.0)):
            blocks.append(
                chamfered_z_prism(bx1 - bx0, d + d_off, 5.8, ch_xy=0.55, ch_top=0.65)
                .translate([0.5 * (bx0 + bx1), yc - d_off * 0.5, z_base - 0.6])
            )
        # Course 2 (`Z = z_base + 4.8 .. z_base + 10.2`): stepped partial course + dislodged corner block
        if ruin_mode == "ashlar_ruin_left":
            c2_blocks = [
                (u0 + 0.2, u0 + w * 0.28, 3.6, 0.0),      # Low broken stone stub on left
                (u0 + w * 0.42, u1 - 0.1, 5.6, 0.30),     # Taller intact stone block on right
            ]
            c3_blocks = [
                (u0 + w * 0.58, u1 - 0.3, 4.8, 0.20),     # Crowning stepped stone block
            ]
        else:
            c2_blocks = [
                (u0 + 0.1, u1 - w * 0.42, 5.6, 0.30),     # Taller intact stone block on left
                (u1 - w * 0.26, u1 - 0.2, 3.4, 0.0),      # Low broken stone stub on right
            ]
            c3_blocks = [
                (u0 + 0.3, u1 - w * 0.58, 5.2, 0.20),     # Crowning stepped stone block
            ]
        for bx0, bx1, bh, d_off in c2_blocks:
            blocks.append(
                chamfered_z_prism(bx1 - bx0, d + d_off, bh, ch_xy=0.55, ch_top=0.70)
                .translate([0.5 * (bx0 + bx1), yc - d_off * 0.5, z_base + 4.8])
            )
        for bx0, bx1, bh, d_off in c3_blocks:
            blocks.append(
                chamfered_z_prism(bx1 - bx0, d + d_off, bh, ch_xy=0.55, ch_top=0.75)
                .translate([0.5 * (bx0 + bx1), yc - d_off * 0.5, z_base + 10.0])
            )
        # Solid inner mortar binder core recessed -0.55 mm inside so blocks are 100% monolithic & watertight!
        binder = box_xyz(u0 + 0.5, u1 - 0.5, y_ext_face + 0.55, y_int_face - 0.55, z_base - 0.8, z_base + 5.0)
        merl = batch_union([binder, *blocks]) ^ box_xyz(u0 - 1.5, u1 + 1.5, y_ext_face - 1.5, y_int_face, z_base - 1.2, z_top + 2.0)
        return merl, None

    body = box_xyz(u0, u1, y_ext_face, y_int_face, z_base - 0.8, z_top - 3.2)
    ash = _build_deep_ashlar_band(
        u0 + 0.3, u1 - 0.3, z_base, z_top - 3.4,
        y_ext=y_ext_face, y_int=y_int_face,
        course_h=4.6, block_w=7.8, relief_min=0.45, relief_max=0.80,
        int_relief_min=0.65, int_relief_max=1.05, with_interior=True, seed=seed,
    )
    cap_y0 = y_ext_face - cap_proud
    cap_d = y_int_face - cap_y0
    cap_h = 4.0
    cap = chamfered_z_prism(
        w + 2.0 * cap_proud * 0.90, cap_d, cap_h,
        ch_xy=0.85, ch_bot=min(1.55, cap_proud * 1.25), ch_top=1.25,
    ).translate([uc, 0.5 * (cap_y0 + y_int_face), z_top - cap_h])
    cap = cap ^ box_xyz(u0 - 2.4, u1 + 2.4, cap_y0 - 1.2, y_int_face, z_base - 1.0, z_top + 1.2)
    merl = batch_union([body, ash, cap])

    if ruin_mode == "chisel_left":
        # Crisp chiseled stepped missing coping stone on upper-left corner!
        cut_c = batch_union([
            box_xyz(u0 - 2.6, u0 + w * 0.30, y_ext_face - 2.6, y_int_face + 2.0, z_top - 4.3, z_top + 3.0),
            extrude_xz_profile(
                ensure_ccw([(u0 - 2.6, z_top - 7.8), (u0 + w * 0.16, z_top - 4.1), (u0 - 2.6, z_top - 4.1)]),
                y_ext_face - 2.6, y_int_face + 2.0,
            ),
        ])
        merl = merl - cut_c
    elif ruin_mode == "chisel_right":
        cut_c = batch_union([
            box_xyz(u1 - w * 0.30, u1 + 2.6, y_ext_face - 2.6, y_int_face + 2.0, z_top - 4.3, z_top + 3.0),
            extrude_xz_profile(
                ensure_ccw([(u1 - w * 0.16, z_top - 4.1), (u1 + 2.6, z_top - 7.8), (u1 + 2.6, z_top - 4.1)]),
                y_ext_face - 2.6, y_int_face + 2.0,
            ),
        ])
        merl = merl - cut_c

    cut = None
    if with_loophole and w >= 11.5 and (z_top - z_base) >= 13.0:
        lh_hw = 1.45
        lh_z0 = z_base + 1.8
        lh_z1 = z_top - 5.2
        slit_xz = ensure_ccw([
            (-lh_hw, lh_z0), (+lh_hw, lh_z0), (+lh_hw, lh_z1 - 2.2), (0.0, lh_z1), (-lh_hw, lh_z1 - 2.2)
        ])
        mouth_xz = ensure_ccw([
            (-(lh_hw + 0.75), lh_z0 - 0.6), (+(lh_hw + 0.75), lh_z0 - 0.6),
            (+(lh_hw + 0.75), lh_z1 - 1.8), (0.0, lh_z1 + 0.8), (-(lh_hw + 0.75), lh_z1 - 1.8),
        ])
        cut = batch_union([
            extrude_xz_profile(slit_xz, y_ext_face - 2.8, y_ext_face + 8.0),
            extrude_xz_profile(mouth_xz, y_ext_face - 2.8, y_ext_face + 1.3),
        ]).translate([uc, 0.0, 0.0])
    return merl, cut


def _build_lancet_arrow_slit_cutter(
    cx: float,
    z0: float,
    z1: float,
    *,
    half_w: float = 3.0,
    y_ext: float = 0.0,
    depth_mm: float = 5.6,
) -> Tuple[mf.Manifold, mf.Manifold]:
    h = z1 - z0
    spr = h * 0.58
    in_poly = _true_gothic_arch_xz(half_w, spr, h, n_arc=12)
    out_poly = _true_gothic_arch_xz(half_w + 1.9, spr, h + 2.3, n_arc=12)
    cut = extrude_xz_profile(in_poly, y_ext - 4.0, y_ext + depth_mm).translate([cx, 0.0, z0])
    frame_outer = extrude_xz_profile(out_poly, y_ext - 1.65, y_ext + 1.6).translate([cx, 0.0, z0])
    frame_inner = extrude_xz_profile(in_poly, y_ext - 4.0, y_ext + 2.2).translate([cx, 0.0, z0])
    sill = beveled_y_plate(cx - half_w - 2.4, cx + half_w + 2.4, z0 - 2.8, z0 + 0.4, y_ext, proud_mm=2.05, outward_sign=-1.0, anchor_mm=1.6)
    return batch_union([frame_outer - frame_inner, sill]), cut


def _build_gateway_portal_assembly(
    cx: float,
    *,
    y_ext: float = 0.0,
    y_int: float = WALL_CORE_T,
    half_w: float = 19.2,
    spring_z: float = 38.0,
    apex_z: float = 65.4,
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Cycle 5 Soaring High-Gothic Reliquary Gatehouse Portal:
      - Taller/narrower soaring pointed Gothic arch (`half_w = 19.2`, `apex = 65.4`, `rise/hw = 1.43` -> `<= 36 deg`!)
      - Returns `hood_ashlar_clear_cut` so wall ashlar terminates cleanly along a crisp `0.6 mm` reveal
        around the curved Gothic drip-hood (ZERO ragged ashlar blocks poking into the arch!).
      - Deeper `7.2 mm` recessed triple bundled colonnette jambs (`y = +2.1, -0.2, -2.5`) with double-torus
        Attic bases, annulet shaft-rings & flared bell capitals.
      - Bold radial-jointed inner Gothic portal arch ring (`+1.28 mm` proud) on the interior face (Panel 2)!
    """
    adds: List[mf.Manifold] = []
    open_poly = _true_gothic_arch_xz(half_w, spring_z, apex_z, n_arc=22)
    thru_cut = extrude_xz_profile(open_poly, y_ext - 8.5, y_int + 4.5).translate([cx, 0.0, 0.0])

    # Clean outer curved clearance profile so wall ashlar terminates cleanly outside the curved drip-hood!
    ashlar_clear_poly = _true_gothic_arch_xz(half_w + 13.4, spring_z, apex_z + 16.0, n_arc=22)
    hood_ashlar_clear_cut = extrude_xz_profile(ashlar_clear_poly, y_ext - 4.5, y_ext + 0.05).translate([cx, 0.0, 0.0])

    # Deep 3-order stepped concentric pointed archivolt (`y = +1.3 -> -1.1 -> -3.4 -> -4.2` hood!)
    orders = [
        (half_w + 3.5, apex_z + 4.3, -1.20),   # Order 1 recessed deep INSIDE portal shadow (`y = +1.20`)!
        (half_w + 7.2, apex_z + 8.7, +1.15),   # Order 2 bold stepped middle molding (`y = -1.15`)
        (half_w + 10.9, apex_z + 13.1, +3.30), # Order 3 proud outer archivolt (`y = -3.30`)
    ]
    niche_poly = _true_gothic_arch_xz(half_w + 6.9, spring_z, apex_z + 8.3, n_arc=22)
    niche_cut = extrude_xz_profile(niche_poly, y_ext - 4.5, y_ext + 1.80).translate([cx, 0.0, 0.0])
    thru_and_niche_cut = batch_union([thru_cut, niche_cut])

    arch_rings: List[mf.Manifold] = []
    for idx, (ow, oap, proud) in enumerate(orders):
        iw = half_w if idx == 0 else orders[idx - 1][0] - 0.12
        iap = apex_z if idx == 0 else orders[idx - 1][1] - 0.14
        p_out = _true_gothic_arch_xz(ow, spring_z, oap, n_arc=22)
        p_in = _true_gothic_arch_xz(iw, spring_z, iap, n_arc=22)
        y_front = y_ext - proud
        y_back = y_ext + (4.2 if idx == 0 else 2.6)
        ring_main = extrude_xz_profile(p_out, y_front, y_back) - extrude_xz_profile(p_in, y_front - 2.0, y_back + 1.0)
        # Sharp proud outer roll-bead ridge along each order's outer edge (`0.55 mm` proud -> crisp specular catch!)
        p_bead_in = _true_gothic_arch_xz(ow - 1.15, spring_z, oap - 1.38, n_arc=22)
        bead = extrude_xz_profile(p_out, y_front - 0.55, y_front + 0.6) - extrude_xz_profile(p_bead_in, y_front - 1.5, y_front + 1.2)
        ring = batch_union([ring_main, bead]) ^ box_xyz(-ow - 2.0, ow + 2.0, y_front - 1.2, y_back + 0.2, spring_z - 0.6, oap + 2.5)
        arch_rings.append(ring)

    # Outer chamfered drip-hood molding crowning Order 3 (`y = -4.15 mm`!)
    hood_out = _true_gothic_arch_xz(half_w + 13.0, spring_z, apex_z + 15.6, n_arc=22)
    hood_in = _true_gothic_arch_xz(half_w + 10.6, spring_z, apex_z + 12.7, n_arc=22)
    hood = extrude_xz_profile(hood_out, y_ext - 4.15, y_ext + 1.8) - extrude_xz_profile(hood_in, y_ext - 5.2, y_ext + 2.4)
    hood = hood ^ box_xyz(-(half_w + 15.0), half_w + 15.0, y_ext - 5.2, y_ext + 2.4, spring_z - 0.3, apex_z + 17.0)
    arch_rings.append(hood)

    arch_combined = batch_union(arch_rings)

    # Carve crisp <= 40-deg radial V-chisel voussoir stone joints across all 3 orders (16 discrete voussoirs!)
    rise_mid = (apex_z + 6.8) - spring_z
    hw_mid = half_w + 5.5
    R_mid = (hw_mid * hw_mid + rise_mid * rise_mid) / (2.0 * hw_mid)
    xc_mid = hw_mid - R_mid
    theta_top = math.atan2(rise_mid, -xc_mid)
    v_joint_cuts: List[mf.Manifold] = []
    for side in (-1.0, +1.0):
        for j_i in range(1, 9):
            th = theta_top * (j_i / 9.2)
            rx_dir = side * math.cos(th)
            rz_dir = math.sin(th)
            r0 = R_mid - 8.5
            r1 = R_mid + 14.5
            ang_deg = math.degrees(math.atan2(rz_dir, rx_dir))
            for _, _, pr_o in orders:
                y_face_o = y_ext - pr_o - 0.45
                yz_v = ensure_ccw([(y_face_o + 0.72, 0.0), (y_face_o - 0.22, -1.04), (y_face_o - 0.22, +1.04)])
                v_cut = extrude_yz_profile(yz_v, r0, r1)
                v_cut = v_cut.rotate([0.0, -ang_deg, 0.0]).translate([side * xc_mid, 0.0, spring_z])
                v_joint_cuts.append(v_cut)

    adds.append(batch_diff(arch_combined, v_joint_cuts).translate([cx, 0.0, 0.0]))

    # Bold 2-tier faceted trapezoidal Keystone crowning the Gothic arch!
    ks_z0 = apex_z + 4.8
    ks_z1 = apex_z + 17.2
    ks_poly = ensure_ccw([(-2.4, ks_z0), (2.4, ks_z0), (4.4, ks_z1), (-4.4, ks_z1)])
    ks_face = ensure_ccw([(-1.7, ks_z0 + 1.0), (1.7, ks_z0 + 1.0), (3.5, ks_z1 - 1.0), (-3.5, ks_z1 - 1.0)])
    adds.append(extrude_xz_profile(ks_poly, y_ext - 3.90, y_ext + 1.6).translate([cx, 0.0, 0.0]))
    adds.append(extrude_xz_profile(ks_face, y_ext - 4.45, y_ext + 1.0).translate([cx, 0.0, 0.0]))

    # Deeper Recessed Triple Engaged Bundled Jamb Colonnette Shafts (`y = +2.10, -0.20, -2.50`!)
    col_specs = [
        (half_w + 1.95, y_ext + 2.10, 1.80),  # Inner deeply recessed shaft!
        (half_w + 5.65, y_ext - 0.20, 1.98),  # Middle stepped shaft!
        (half_w + 9.35, y_ext - 2.50, 2.16),  # Outer bold proud shaft!
    ]
    for side in (-1.0, +1.0):
        jx0 = cx + side * (half_w + 0.05)
        jx1 = cx + side * (half_w + 12.2)
        xa, xb = min(jx0, jx1), max(jx0, jx1)
        # Heavy 3-tier molded jamb plinth grounding all 3 shafts cleanly on Z = 0!
        adds.append(beveled_y_plate(xa - 0.5, xb + 0.5, 0.0, 6.4, y_ext, proud_mm=4.65, outward_sign=-1.0, anchor_mm=4.8))
        adds.append(beveled_y_plate(xa - 0.3, xb + 0.3, 6.0, 10.6, y_ext, proud_mm=3.95, outward_sign=-1.0, anchor_mm=4.4))
        adds.append(beveled_y_plate(xa, xb, 10.2, 13.0, y_ext, proud_mm=3.20, outward_sign=-1.0, anchor_mm=4.0))
        # Deeply recessed shadow backing strictly behind the bundled shafts (`y >= +2.2`) so shafts pop!
        adds.append(box_xyz(xa, xb, y_ext + 2.15, y_ext + 4.8, 0.0, spring_z + 0.6))
        for off_x, col_y, col_r in col_specs:
            px = cx + side * off_x
            sub_pl = mf.Manifold.cylinder(3.2, col_r + 1.12, col_r + 0.94, 8).rotate([0, 0, 22.5]).translate([px, col_y, 10.4])
            base_r1 = mf.Manifold.cylinder(1.5, col_r + 0.96, col_r + 0.45, 16).translate([px, col_y, 13.4])
            base_r2 = mf.Manifold.cylinder(1.6, col_r + 0.66, col_r + 0.05, 16).translate([px, col_y, 14.8])
            shaft = mf.Manifold.cylinder(spring_z - 17.5, col_r, col_r, 16).translate([px, col_y, 13.2])
            ann_b = mf.Manifold.cylinder(0.65, col_r, col_r + 0.48, 16).translate([px, col_y, 24.0])
            ann_t = mf.Manifold.cylinder(0.65, col_r + 0.48, col_r, 16).translate([px, col_y, 24.65])
            neck_b = mf.Manifold.cylinder(0.65, col_r, col_r + 0.46, 16).translate([px, col_y, spring_z - 6.1])
            neck_t = mf.Manifold.cylinder(0.65, col_r + 0.46, col_r, 16).translate([px, col_y, spring_z - 5.45])
            cap_bell = mf.Manifold.cylinder(3.6, col_r, col_r + 1.46, 16).translate([px, col_y, spring_z - 4.85])
            cap_ab = mf.Manifold.cylinder(1.75, col_r + 1.46, col_r + 1.46, 8).rotate([0, 0, 22.5]).translate([px, col_y, spring_z - 1.35])
            adds.extend([sub_pl, base_r1, base_r2, shaft, ann_b, ann_t, neck_b, neck_t, cap_bell, cap_ab])
        adds.append(beveled_y_plate(xa - 0.5, xb + 0.5, spring_z - 2.3, spring_z + 0.9, y_ext, proud_mm=4.25, outward_sign=-1.0, anchor_mm=4.0))

    # BOLD RADIAL-JOINTED INTERIOR PORTAL ARCH RING (`+1.28 mm` proud, clearly visible in Panel 2!)
    int_out = _true_gothic_arch_xz(half_w + 5.6, spring_z, apex_z + 6.6, n_arc=18)
    int_ring_raw = extrude_xz_profile(int_out, y_int - 1.0, y_int + 1.28) - extrude_xz_profile(open_poly, y_int - 2.0, y_int + 2.2)
    int_v_cuts: List[mf.Manifold] = []
    for side in (-1.0, +1.0):
        for j_i in range(1, 7):
            th = theta_top * (j_i / 7.2)
            ang_deg = math.degrees(math.atan2(math.sin(th), side * math.cos(th)))
            yz_iv = ensure_ccw([(y_int + 0.65, 0.0), (y_int + 1.55, -0.96), (y_int + 1.55, +0.96)])
            vc = extrude_yz_profile(yz_iv, R_mid - 8.5, R_mid + 12.0).rotate([0.0, -ang_deg, 0.0]).translate([side * xc_mid, 0.0, spring_z])
            int_v_cuts.append(vc)
    adds.append(batch_diff(int_ring_raw, int_v_cuts).translate([cx, 0.0, 0.0]))

    return batch_union(adds), thru_and_niche_cut, thru_cut, hood_ashlar_clear_cut


def _build_sculpted_vault_corbel_pier(
    u0: float,
    u1: float,
    y_wall_in: float,
    y_tip: float,
    z_top: float,
    boss_u: float,
    boss_y: float,
    *,
    boss_len: float = 8.8,
    boss_wid: float = 2.5,
    with_respond: bool = True,
    compact_tiers: bool = False,
) -> mf.Manifold:
    proj = y_tip - y_wall_in
    z_lip = z_top - 2.6
    y_emb = y_wall_in - 1.8
    uc = 0.5 * (u0 + u1)
    w = u1 - u0
    if compact_tiers:
        p1 = proj * 0.48
        z_mid = z_lip - (proj - p1) * 1.24 - 1.2
        z_bot = z_mid - p1 * 1.24 - 0.8
        yz = [
            (y_emb, z_bot), (y_wall_in, z_bot),
            (y_wall_in + p1, z_bot + p1 * 1.24), (y_wall_in + p1, z_mid + 1.0),
            (y_tip, z_lip), (y_tip, z_top), (y_emb, z_top),
        ]
        pier = extrude_yz_profile(yz, u0, u1)
        spine = extrude_yz_profile(
            [(y_emb, z_bot - 0.8), (y_wall_in, z_bot - 0.8), (y_tip - 0.2, z_lip + 0.4), (y_tip - 0.2, z_top), (y_emb, z_top)],
            uc - w * 0.24, uc + w * 0.24,
        )
        parts_c = [pier, spine]
    else:
        p1, p2, p3, p4 = proj * 0.25, proj * 0.52, proj * 0.78, proj
        z_lip = z_top - 3.0
        z_b3 = z_lip - (p4 - p3) * 1.28 - 2.4
        z_b2 = z_b3 - (p3 - p2) * 1.28 - 2.6
        z_b1 = z_b2 - (p2 - p1) * 1.28 - 2.8
        z_bot = z_b1 - p1 * 1.28 - 2.0
        yz = [
            (y_emb, z_bot), (y_wall_in, z_bot),
            (y_wall_in + p1, z_bot + p1 * 1.28), (y_wall_in + p1, z_b1 + 1.8),
            (y_wall_in + p2, z_b1 + 1.8 + (p2 - p1) * 1.28), (y_wall_in + p2, z_b2 + 1.8),
            (y_wall_in + p3, z_b2 + 1.8 + (p3 - p2) * 1.28), (y_wall_in + p3, z_b3 + 1.8),
            (y_tip, z_lip), (y_tip, z_top), (y_emb, z_top),
        ]
        pier = extrude_yz_profile(yz, u0, u1)
        spine = extrude_yz_profile(
            [
                (y_emb, z_bot - 4.0), (y_wall_in, z_bot - 4.0),
                (y_wall_in + proj * 0.45, z_b2), (y_tip - 0.2, z_lip + 0.4),
                (y_tip - 0.2, z_top), (y_emb, z_top),
            ],
            uc - w * 0.24, uc + w * 0.24,
        )
        parts_c = [pier, spine]
        if with_respond:
            parts_c.append(
                beveled_y_plate(uc - w * 0.30, uc + w * 0.30, 0.0, z_bot + 2.0, y_wall_in, proud_mm=1.25, outward_sign=+1.0, anchor_mm=1.6)
            )
    boss = build_drop_lock_v2_boss(
        base_len_mm=boss_len, base_wid_mm=boss_wid,
        top_len_mm=boss_len - 2.4, top_wid_mm=max(1.1, boss_wid - 1.3),
        height_mm=3.0, embed_mm=0.80,
    ).translate([boss_u, boss_y, z_top])
    parts_c.append(boss)
    return batch_union(parts_c)


def _build_corbelled_interior_ledger(
    u0: float,
    u1: float,
    y_wall_in: float,
    y_tip: float,
    z_top: float,
    *,
    lip_h: float = 2.4,
    with_dentils: bool = True,
    dentil_pitch: float = 11.0,
) -> mf.Manifold:
    """
    Bold Corbelled Interior Stone Support Ledger (`<= 38 deg`, `v = 8.4 -> 13.3 mm`) with carved
    rhythmic stone dentil corbel brackets underneath — positively catches & seats the deployed
    upper deck in Panel 2 with `0.000000 mm^3` vertical extraction AND `3.4 mm` folded clearance!
    """
    proj = y_tip - y_wall_in
    drop = proj * 1.28
    y_emb = y_wall_in - 1.5
    yz = [
        (y_emb, z_top - lip_h - drop),
        (y_wall_in, z_top - lip_h - drop),
        (y_tip, z_top - lip_h),
        (y_tip, z_top),
        (y_emb, z_top),
    ]
    parts = [extrude_yz_profile(yz, u0, u1)]
    if with_dentils and (u1 - u0) >= 16.0:
        # Carved rhythmic Gothic corbel dentil brackets stepping boldly down beneath the ledger!
        d_proj = proj * 0.94
        d_drop = d_proj * 1.28 + 3.2
        yz_d = [
            (y_emb, z_top - lip_h - d_drop),
            (y_wall_in, z_top - lip_h - d_drop),
            (y_wall_in + d_proj, z_top - lip_h - 1.0),
            (y_wall_in + d_proj, z_top),
            (y_emb, z_top),
        ]
        u = u0 + 4.5
        while u <= u1 - 4.5:
            parts.append(extrude_yz_profile(yz_d, u - 2.3, u + 2.3))
            u += dentil_pitch
    return batch_union(parts)


def _build_monolithic_corner_bastion_return() -> mf.Manifold:
    """
    Projecting Monolithic Foreground Corner Bastion (`+2.80 mm` proud!) with:
      - Interlocking stepped exterior stone rabbet flange (`u = 25.90 .. 28.80 mm`) hiding the curtain seam
      - PROUDER bold corner turret 3-tier machicolation cornice (`corbel_proj = 4.15, cornice_proj = 3.95`)!
      - Deep full-height interior ashlar masonry (`Z = 15..116 mm`)!
    """
    parts: List[mf.Manifold] = []
    cuts: List[mf.Manifold] = []
    u_end = BASTION_END_Y  # 25.90
    u_rab = RABBET_END_Y   # 28.80
    y_b = -BASTION_PROJ    # -2.80

    parts.append(box_xyz(-3.2, u_end, y_b, WALL_CORE_T, 0.0, 116.5))

    # Interlocking exterior stone rabbet baffle (`u = 25.0 .. 28.80`) concealing the 0.34mm seam!
    rab_yz = [
        (y_b - 1.35, 14.0),
        (y_b - 1.35, 90.0),
        (-1.30, 90.0),
        (-1.30, 15.8),
        (-2.30, 14.4),
    ]
    parts.append(extrude_yz_profile(rab_yz, u_end - 1.2, u_rab))
    parts.append(box_xyz(u_end - 1.2, u_rab - 0.3, y_b - 2.60, -4.25, 0.0, 6.4))
    parts.append(box_xyz(u_end - 1.2, u_rab - 0.3, y_b - 1.75, -3.20, 6.0, 11.0))
    parts.append(box_xyz(u_end - 1.2, u_rab - 0.3, y_b - 1.00, -2.20, 10.6, 15.6))

    # Continuous 3-tier ashlar-jointed base plinth
    parts.append(_build_ashlar_stepped_plinth(-5.4, u_end + 1.0, y_b, p1=2.60, p2=1.75, p3=0.95, anchor_mm=4.4))

    # Deep exterior & FULL bold interior ashlar cladding (`Z = 15..116 mm`)!
    parts.append(_build_deep_ashlar_band(0.2, u_end - 0.2, 15.0, 90.0, y_ext=y_b, y_int=WALL_CORE_T, course_h=5.8, block_w=11.4, relief_min=0.75, relief_max=1.46, seed=341))
    parts.append(_build_deep_ashlar_band(0.2, u_end - 0.2, 90.0, 116.0, y_ext=y_b, y_int=WALL_CORE_T, course_h=5.6, block_w=11.2, with_exterior=False, with_interior=True, seed=343))
    parts.append(_build_deep_ashlar_band(0.2, u_end - 0.2, 108.0, 116.4, y_ext=y_b - 3.35, y_int=WALL_CORE_T, course_h=4.4, block_w=10.6, relief_min=0.40, relief_max=0.78, with_interior=False, seed=342))

    # Bold interlocking alternating corner quoins
    z_q = 15.4
    row_q = 0
    while z_q < 89.5:
        qh = 6.0
        q_len = 10.2 if (row_q % 2 == 0) else 6.8
        parts.append(beveled_front_stone(y_b - 1.60, q_len, z_q + 0.35, min(90.0, z_q + qh - 0.45), y_b, 1.60, outward_sign=-1.0, anchor_mm=3.2))
        z_q += qh
        row_q += 1

    # Mid-wall stringcourse (`Z = 44.5 .. 48.6`)
    parts.append(beveled_y_plate(y_b - 1.8, u_rab, 44.5, 48.6, y_b, proud_mm=1.70, outward_sign=-1.0, anchor_mm=1.4))

    # Rear bastion quoin shoulder blocks
    z_r = 15.6
    row_r = 0
    while z_r < 89.5:
        qh = 6.0
        q_back = 21.2 if (row_r % 2 == 0) else 23.0
        parts.append(beveled_front_stone(q_back, u_rab, z_r + 0.35, min(90.0, z_r + qh - 0.45), y_b, 1.45, outward_sign=-1.0, anchor_mm=1.4))
        z_r += qh
        row_r += 1

    # Slender Gothic arrow-slit lancet on `+X` bastion face
    s_fr, s_cut = _build_lancet_arrow_slit_cutter(13.4, 63.5, 81.2, half_w=2.9, y_ext=y_b, depth_mm=4.6)
    parts.append(s_fr)
    cuts.append(s_cut)

    # PROUDER Corner Turret 3-Tier Wrapping Machicolation Cornice (`corbel_proj=4.15, cornice_proj=3.95`!)
    parts.append(
        _build_3tier_machicolation_cornice(
            y_b - 4.5, u_rab, 89.0, 101.6, 108.4, [3.0, 12.6, 22.6],
            y_ext=y_b, corbel_w=4.6, corbel_proj=4.15, cornice_proj=3.95,
        )
    )
    parts.append(box_xyz(y_b - 3.6, u_end, y_b - 3.45, WALL_CORE_T, 107.6, 116.5))

    # Wrapping Corner Turret Coping-Capped Merlons (`Z = 114.2 .. 135.8 mm`, proud turret crown!)
    m1, _ = _build_merlon_with_coping(y_b - 4.0, 13.5, 114.2, 135.8, y_ext_face=y_b - 3.45, y_int_face=WALL_CORE_T, with_loophole=False, seed=441)
    m2, _ = _build_merlon_with_coping(19.2, u_end, 114.2, 132.0, y_ext_face=y_b - 3.45, y_int_face=WALL_CORE_T, with_loophole=False, ruin_mode="chisel_right", seed=442)
    parts.extend([m1, m2])

    ret_loc = batch_diff(batch_union(parts), cuts)
    bastion_clip = batch_union([
        box_xyz(-7.6, u_end, y_b - 5.4, WALL_CORE_T + 1.40, 0.0, 138.0),
        box_xyz(u_end - 0.5, u_rab, y_b - 5.4, -1.30, 15.2, 109.0),
        box_xyz(u_end - 0.5, u_rab - 0.2, y_b - 3.0, -4.25, 0.0, 6.4),
        box_xyz(u_end - 0.5, u_rab - 0.2, y_b - 2.2, -3.20, 6.0, 11.0),
        box_xyz(u_end - 0.5, u_rab - 0.2, y_b - 1.5, -2.20, 10.6, 15.6),
    ])
    ret_loc = ret_loc ^ bastion_clip
    return ret_loc.rotate([0.0, 0.0, 90.0])


# ==============================================================================
# Wing A Builder — Monumental Gatehouse + Proud Corner Turret (`x in [-160, +7.2]`)
# ==============================================================================
def _build_wing_a_raw() -> Tuple[mf.Manifold, mf.Manifold, List[Tuple[float, float, float, float, float, float]]]:
    L = WING_A_LEN
    y_b = -BASTION_PROJ
    y_lb = -LEFT_BAST_PROJ
    parts: List[mf.Manifold] = []
    cuts: List[mf.Manifold] = []

    # 1. Core walls + Projecting Right & Left Bastions + Crisp Stepped Ashlar Left Ruin Shoulder!
    parts.append(box_xyz(-L, 0.0, 0.0, WALL_CORE_T, 0.0, 116.5))
    parts.append(box_xyz(-24.0, +BASTION_PROJ, y_b, WALL_CORE_T, 0.0, 116.5))
    parts.append(box_xyz(-153.0, -134.5, y_lb, WALL_CORE_T, 0.0, 116.5))

    # Stepped chiseled ashlar ruined left shoulder (clean stone steps, zero melted edges!)
    for sx0, sx1, sz0, sz1 in (
        (-160.4, -151.8, 0.0, 26.5),
        (-157.8, -151.8, 25.5, 52.5),
        (-155.0, -151.8, 51.5, 78.5),
    ):
        parts.append(box_xyz(sx0, sx1, -0.8, WALL_CORE_T, sz0, sz1))
        parts.append(
            chamfered_z_prism(sx1 - sx0, WALL_CORE_T + 1.8, 3.0, ch_xy=0.55, ch_top=0.65)
            .translate([0.5 * (sx0 + sx1), 0.5 * (WALL_CORE_T - 0.8) - 0.25, sz1 - 2.4])
        )
    parts.append(_build_ashlar_stepped_plinth(-161.0, -151.0, -0.8, p1=3.60, p2=2.55, p3=1.60, anchor_mm=3.4, joint_pitch=10.5))
    parts.append(_build_deep_ashlar_band(-159.8, -152.2, 15.2, 25.5, y_ext=-0.8, course_h=5.2, block_w=7.6, relief_min=0.72, relief_max=1.35, seed=318))
    parts.append(_build_deep_ashlar_band(-157.4, -152.2, 25.5, 51.5, y_ext=-0.8, course_h=5.6, block_w=7.2, relief_min=0.72, relief_max=1.35, seed=319))
    parts.append(_build_deep_ashlar_band(-154.6, -152.2, 51.5, 77.5, y_ext=-0.8, course_h=5.6, block_w=6.2, relief_min=0.68, relief_max=1.28, seed=320))

    # 2. Thick Ashlar-Jointed 3-Tier Base Plinth across center & BOTH projecting bastions!
    parts.append(_build_ashlar_stepped_plinth(-136.0, -22.0, 0.0, p1=3.95, p2=2.85, p3=1.80, anchor_mm=3.4))
    parts.append(_build_ashlar_stepped_plinth(-25.2, +5.4, y_b, p1=2.60, p2=1.75, p3=0.95, anchor_mm=4.4))
    parts.append(_build_ashlar_stepped_plinth(-154.2, -133.5, y_lb, p1=2.55, p2=1.70, p3=0.90, anchor_mm=4.0))

    # 3. Build Gateway Portal Assembly FIRST so we can cleanly trim wall ashlar around its curved drip-hood!
    portal_adds, portal_niche_cut, portal_thru_cut, hood_ashlar_clear_cut = _build_gateway_portal_assembly(
        cx=-76.0, half_w=19.2, spring_z=38.0, apex_z=65.4,
    )

    # 4. Deep Beveled Ashlar Cladding on ALL exterior & BOLD ALL-HEIGHT interior walls (`Z = 15..116 mm`!)
    #    Subtract `hood_ashlar_clear_cut` from center exterior ashlar -> RAZOR-CLEAN voussoir-to-ashlar transition!
    center_ext_ash = _build_deep_ashlar_band(-134.5, -24.0, 15.0, 90.0, y_ext=0.0, course_h=5.8, block_w=12.4, relief_min=0.80, relief_max=1.60, with_interior=False, seed=311)
    parts.append(center_ext_ash - hood_ashlar_clear_cut)
    parts.append(_build_deep_ashlar_band(-23.8, +2.6, 15.0, 90.0, y_ext=y_b, course_h=5.8, block_w=11.4, relief_min=0.75, relief_max=1.46, with_interior=False, seed=313))
    parts.append(_build_deep_ashlar_band(-152.6, -134.8, 15.0, 90.0, y_ext=y_lb, course_h=5.8, block_w=11.0, relief_min=0.75, relief_max=1.46, with_interior=False, seed=314))
    # BOLD FULL-HEIGHT INTERIOR ASHLAR across ENTIRE back face of Wing A (`Z = 15 .. 116 mm`, `0.85..1.32 mm` relief!)
    parts.append(_build_deep_ashlar_band(-152.0, -0.5, 15.0, 116.0, y_ext=0.0, y_int=WALL_CORE_T, course_h=5.8, block_w=12.0, with_exterior=False, with_interior=True, seed=317))
    # Interior stone deck-level belt course (`Z = 75.8..78.6`, `+1.20 mm`) + interior flanking wall pilasters (Panel 2!)
    parts.append(beveled_y_plate(-152.0, -0.5, 75.8, 78.6, WALL_CORE_T, proud_mm=1.20, outward_sign=+1.0, anchor_mm=1.6))
    parts.append(beveled_y_plate(-139.0, -132.0, 0.0, 114.0, WALL_CORE_T, proud_mm=1.25, outward_sign=+1.0, anchor_mm=1.6))
    parts.append(beveled_y_plate(-152.0, -147.0, 0.0, 114.0, WALL_CORE_T, proud_mm=1.25, outward_sign=+1.0, anchor_mm=1.6))
    # Upper exterior parapet ashlar fascia (`Z = 108 .. 116.4`)
    parts.append(_build_deep_ashlar_band(-134.5, -24.0, 108.0, 116.4, y_ext=-3.30, course_h=4.4, block_w=11.4, relief_min=0.42, relief_max=0.80, with_interior=False, seed=312))
    parts.append(_build_deep_ashlar_band(-23.8, +2.8, 108.0, 116.4, y_ext=y_b - 3.35, course_h=4.4, block_w=10.8, relief_min=0.42, relief_max=0.80, with_interior=False, seed=315))
    parts.append(_build_deep_ashlar_band(-152.6, -134.8, 108.0, 116.4, y_ext=y_lb - 2.4, course_h=4.4, block_w=10.8, relief_min=0.42, relief_max=0.80, with_interior=False, seed=316))

    # 5. Matching Alternating Dressed Corner Quoins on front `-Y` face of projecting corner `(0, 0)`!
    z_q = 15.4
    row_q = 0
    while z_q < 89.5:
        qh = 6.0
        q_len = 6.8 if (row_q % 2 == 0) else 10.2
        parts.append(beveled_front_stone(-q_len, +BASTION_PROJ + 1.60, z_q + 0.35, min(90.0, z_q + qh - 0.45), y_b, 1.60, outward_sign=-1.0, anchor_mm=3.2))
        z_q += qh
        row_q += 1

    # 6. Mid-wall horizontal Gothic stringcourse (`Z = 44.5 .. 48.6 mm`)!
    parts.append(beveled_y_plate(-135.0, -23.5, 44.5, 48.6, 0.0, proud_mm=2.30, outward_sign=-1.0, anchor_mm=2.2) - hood_ashlar_clear_cut)
    parts.append(beveled_y_plate(-24.4, +BASTION_PROJ + 1.8, 44.5, 48.6, y_b, proud_mm=1.70, outward_sign=-1.0, anchor_mm=3.0))
    parts.append(beveled_y_plate(-153.4, -134.2, 44.5, 48.6, y_lb, proud_mm=1.70, outward_sign=-1.0, anchor_mm=3.0))

    # 7. Massive 3-Tier Sloped Gothic Buttresses flanking the gate arch & left bastion!
    parts.append(_build_heavy_gothic_buttress_y(-28.0, 0.0, 90.0, base_w=13.0, base_d=4.85, seed=511))
    parts.append(_build_heavy_gothic_buttress_y(-124.0, 0.0, 90.0, base_w=13.0, base_d=4.85, seed=512))
    parts.append(_build_heavy_gothic_buttress_y(-147.0, y_lb, 90.0, base_w=10.8, base_d=2.85, seed=513))

    # 8. Combine base wall, carve recessed portal niche, then union soaring 3-order portal!
    base_wall_a = batch_union(parts) - portal_niche_cut
    parts = [base_wall_a, portal_adds]
    cuts.append(portal_thru_cut)

    # 9. Flanking Slender Pointed Gothic Arrow-Slit Lancets (`x = -38.0` & `x = -114.0`, Z = 64..82)!
    for lx in (-38.0, -114.0):
        l_fr, l_cut = _build_lancet_arrow_slit_cutter(lx, 64.0, 81.8, half_w=2.9, depth_mm=5.8)
        parts.append(l_fr)
        cuts.append(l_cut)

    # 10. Deep Continuous 3-Tier Cantilevered Machicolation Cornice (`Z = 89.0 .. 108.4 mm`) + PROUDER CORNER TURRET!
    corbel_us_center = [-30.0, -39.2, -48.4, -57.6, -66.8, -76.0, -85.2, -94.4, -103.6, -112.8, -122.0, -130.5]
    parts.append(
        _build_3tier_machicolation_cornice(
            -134.8, -23.8, 89.0, 101.6, 108.4, corbel_us_center,
            y_ext=0.0, corbel_w=4.5, corbel_proj=4.20, cornice_proj=3.95,
        )
    )
    parts.append(box_xyz(-134.8, -23.8, -3.40, WALL_CORE_T, 107.6, 116.5))
    #    PROUDER Projecting Front-Right Corner Turret Cornice (`corbel_proj=4.15, cornice_proj=3.95` on `y_b=-2.80`!)
    parts.append(
        _build_3tier_machicolation_cornice(
            -24.4, +BASTION_PROJ + 4.5, 89.0, 101.6, 108.4, [-20.5, -11.5, -2.5],
            y_ext=y_b, corbel_w=4.6, corbel_proj=4.15, cornice_proj=3.95,
        )
    )
    parts.append(box_xyz(-24.2, +BASTION_PROJ + 3.6, y_b - 3.45, WALL_CORE_T, 107.6, 116.5))
    #    Projecting Far-Left Corner Bastion Machicolation Wrap
    parts.append(
        _build_3tier_machicolation_cornice(
            -153.6, -134.2, 89.0, 101.6, 108.4, [-138.5, -147.8],
            y_ext=y_lb, corbel_w=4.5, corbel_proj=3.15, cornice_proj=2.95,
        )
    )
    parts.append(box_xyz(-153.2, -134.5, y_lb - 2.50, WALL_CORE_T, 107.6, 116.5))

    # 11. Razor-Sharp Coping-Capped Battlements + CRISP STEPPED ASHLAR RUIN BREAKS on Upper-Left Parapet!
    merlon_specs_a = [
        (-19.5, +BASTION_PROJ + 3.4, 135.8, y_b - 3.45, False, None, 411),               # Proud corner turret merlon!
        (-45.5, -27.5, 134.0, -3.40, True, None, 412),                                   # Intact right merlon
        (-71.5, -54.0, 132.5, -3.40, True, "chisel_left", 413),                          # Crisp chiseled corner break
        (-98.0, -80.5, 130.5, -3.40, False, "ashlar_ruin_left", 414),                    # Crisp stepped ashlar ruin blocks!
        (-125.0, -107.5, 131.5, -3.40, False, "ashlar_ruin_right", 415),                 # Crisp stepped ashlar ruin blocks!
        (-153.2, -134.5, 136.0, y_lb - 2.50, True, "chisel_left", 416),                  # Raised left bastion merlon!
    ]
    for mu0, mu1, mtop, yef, has_lh, rmode, mseed in merlon_specs_a:
        m_add, m_cut = _build_merlon_with_coping(
            mu0, mu1, 114.2, mtop, y_ext_face=yef, y_int_face=WALL_CORE_T,
            with_loophole=has_lh, ruin_mode=rmode, seed=mseed,
        )
        parts.append(m_add)
        if m_cut is not None:
            cuts.append(m_cut)
    slit1 = ensure_ccw([(-1.45, 116.5), (+1.45, 116.5), (+1.45, 128.0), (0.0, 130.2), (-1.45, 128.0)])
    cuts.append(extrude_xz_profile(slit1, y_b - 6.0, +4.0).translate([-9.5, 0.0, 0.0]))
    for eu0, eu1 in ((-27.5, -19.5), (-54.0, -45.5), (-80.5, -71.5), (-107.5, -98.0), (-134.5, -125.0)):
        cuts.append(box_xyz(eu0, eu1, -7.2, WALL_CORE_T + 1.8, 114.2, 120.0))

    # 12. Fuse Projecting Monolithic Corner Turret Return WITH Interlocking Stone Rabbet!
    parts.append(_build_monolithic_corner_bastion_return())

    wall_a = batch_diff(batch_union(parts), cuts)

    # Protect precision portal/voussoirs/colonnettes, lancets, machicolations, rabbet seal, AND
    # the razor-sharp chiseled stepped-ashlar upper battlements (`Z >= 106`) + interior ashlar face!
    excl_boxes = [
        (-112.0, -40.0, -7.5, WALL_CORE_T + 2.2, 0.0, 86.0),          # Soaring 3-order portal + voussoirs + colonnettes!
        (-45.0, -32.0, -6.5, WALL_CORE_T + 2.2, 60.0, 86.0),          # Right spandrel arrow-slit
        (-120.0, -108.0, -6.5, WALL_CORE_T + 2.2, 60.0, 86.0),        # Left spandrel arrow-slit
        (-156.0, +8.0, -8.5, RABBET_END_Y + 1.0, 88.0, 139.0),        # Crisp machicolations & razor-sharp stepped ashlar merlons!
        (-14.0, +8.0, -8.5, RABBET_END_Y + 1.2, 0.0, 116.0),          # Projecting corner bastion quoins & rabbet overlap!
        (-162.0, +5.0, WALL_CORE_T - 0.6, WALL_CORE_T + 2.5, 0.0, 139.0),  # Keep full interior ashlar & inner arch crisp!
    ]
    return wall_a, portal_thru_cut, excl_boxes


# ==============================================================================
# Wing B Builder — Thickened Curtain Parapet + Smooth Rear Ruin Step-Up (`u in [26.24, 132]`)
# ==============================================================================
def _build_wing_b_local_raw() -> Tuple[mf.Manifold, List[mf.Manifold], List[Tuple[float, float, float, float, float, float]], SnapShutterSpec]:
    u_start = WING_B_START_Y  # 26.24
    L = WING_B_LEN            # 132.0
    parts: List[mf.Manifold] = []
    cuts: List[mf.Manifold] = []

    # 1. Thicker Curtain Wall Core (`u = 26.24 .. 96.0`, Z = 0 .. 82.0)
    parts.append(box_xyz(u_start - 0.5, 96.5, 0.0, WALL_CORE_T, 0.0, 82.0))

    # 2. THICKENED MID-TO-REAR RUIN STEP-UP & BROAD STEPPED ASHLAR RUIN SLOPE (`u = 92.0 .. 135.0`)!
    #    No awkward dip before the rear peak — steps steadily UP from curtain wall (`Z=93`) -> bridge tier (`Z=97`)
    #    -> broad ruined bastion peak (`Z=108`) -> stepped descending ashlar slope (`Z=86->68->48->32->19`)!
    ruin_steps = [
        (92.0, 127.0, 0.0, 83.0),      # Thick continuous transition base
        (93.5, 125.0, 82.5, 95.5),     # Broad mid-to-rear elevated transition tier (eliminates dip!)
        (98.5, 122.0, 95.0, 103.0),    # Broad upper ruined bastion tier (`23.5 mm` wide!)
        (102.0, 110.5, 102.5, 109.5),  # Chunky left ruined masonry shoulder
        (114.0, 121.5, 102.5, 107.5),  # Chunky right ruined masonry shoulder
        # Crisp stepped-down descending ashlar slope at far right!
        (124.5, 129.0, 0.0, 72.0),
        (127.0, 131.5, 0.0, 52.0),
        (129.0, 133.5, 0.0, 33.0),
        (131.0, 135.2, 0.0, 19.5),
    ]
    for rx0, rx1, rz0, rz1 in ruin_steps:
        parts.append(box_xyz(rx0, rx1, 0.0, WALL_CORE_T, rz0, rz1))
    # Cap every stepped ruin tier with sharp chiseled chamfered ashlar stone headers!
    for bx0, bx1, bz in (
        (93.4, 99.0, 95.4),
        (101.8, 110.7, 109.4),
        (113.8, 121.7, 107.4),
        (121.5, 125.3, 95.4),
        (124.5, 129.2, 71.8),
        (127.0, 131.7, 51.8),
        (129.0, 133.7, 32.8),
        (131.0, 135.4, 19.3),
    ):
        parts.append(
            chamfered_z_prism(bx1 - bx0, WALL_CORE_T + 1.4, 3.0, ch_xy=0.55, ch_top=0.68)
            .translate([0.5 * (bx0 + bx1), WALL_CORE_T * 0.5 - 0.30, bz - 2.4])
        )

    # 3. Thick Ashlar-Jointed 3-Tier Base Plinth along Wing B (first 3mm cleanly inside Wing A's rabbet!)
    parts.append(_build_ashlar_stepped_plinth(u_start - 1.0, 30.2, 0.0, p1=3.75, p2=2.70, p3=1.70, anchor_mm=3.4))
    parts.append(_build_ashlar_stepped_plinth(29.2, L + 3.8, 0.0, p1=4.45, p2=3.30, p3=2.15, anchor_mm=3.6))

    # 4. Deep Beveled Ashlar Cladding on ALL exterior & BOLD ALL-HEIGHT interior Wing B surfaces!
    parts.append(_build_deep_ashlar_band(29.3, 94.0, 15.0, 77.5, course_h=5.8, block_w=12.0, relief_min=0.80, relief_max=1.60, seed=322))
    parts.append(_build_deep_ashlar_band(u_start + 0.3, 29.5, 15.0, 77.5, with_exterior=False, with_interior=True, seed=329))
    # Dress every stepped tier of the thickened rear ruin mass (BOTH ext & int!)
    parts.append(_build_deep_ashlar_band(93.8, 126.6, 15.0, 82.5, course_h=5.8, block_w=11.4, relief_min=0.78, relief_max=1.56, seed=323))
    parts.append(_build_deep_ashlar_band(93.8, 124.6, 82.5, 95.0, course_h=5.6, block_w=10.4, relief_min=0.72, relief_max=1.42, seed=325))
    parts.append(_build_deep_ashlar_band(98.8, 121.6, 95.0, 102.8, course_h=5.2, block_w=9.4, relief_min=0.68, relief_max=1.34, seed=326))
    parts.append(_build_deep_ashlar_band(102.2, 110.3, 102.5, 109.0, course_h=4.6, block_w=7.6, relief_min=0.60, relief_max=1.15, seed=327))
    parts.append(_build_deep_ashlar_band(114.2, 121.3, 102.5, 107.0, course_h=4.6, block_w=6.8, relief_min=0.60, relief_max=1.15, seed=328))
    # Interior deck-level horizontal stone belt course (`Z = 75.8..78.6`, `+1.20 mm`)
    parts.append(beveled_y_plate(u_start + 0.3, 124.0, 75.8, 78.6, WALL_CORE_T, proud_mm=1.20, outward_sign=+1.0, anchor_mm=1.6))

    # 5. Massive Fortified Side-Wall Buttresses with Bold Sloped Stone Weathering Caps (`5.0-5.35 mm` proj!)
    parts.append(_build_heavy_gothic_buttress_y(66.5, 0.0, 94.5, base_w=13.8, base_d=5.35, seed=521))
    parts.append(_build_heavy_gothic_buttress_y(102.5, 0.0, 93.0, base_w=12.0, base_d=4.95, broken_top=True, seed=522))
    parts.append(_build_heavy_gothic_buttress_y(123.0, 0.0, 70.0, base_w=12.6, base_d=5.15, broken_top=True, seed=523))

    # Raised & Thickened Curtain Parapet Cornice (`Z = 77.5 .. 82.0`) + Chunky Coping Battlements (`Z = 82..93.5`)!
    parts.append(beveled_y_plate(29.3, 94.5, 77.2, 82.0, 0.0, proud_mm=2.25, outward_sign=-1.0, anchor_mm=2.2))
    for idx_m, (lm0, lm1, ltop, lrm) in enumerate((
        (31.5, 42.5, 92.8, None),
        (48.5, 59.0, 93.4, "chisel_right"),
        (74.5, 85.0, 93.2, None),
    )):
        lm_add, _ = _build_merlon_with_coping(
            lm0, lm1, 81.5, ltop, y_ext_face=-1.75, y_int_face=6.2,
            with_loophole=False, cap_proud=0.78, ruin_mode=lrm, seed=430 + idx_m,
        )
        parts.append(lm_add)
    # Thick continuous parapet breastwork (`Z = 81.0 .. 85.8 mm`) eliminating the low dip!
    parts.append(box_xyz(u_start, 94.5, -0.80, 6.0, 81.0, 85.8))

    # 6. TWO Ground-Floor Pointed Gothic Chevron Storm-Shutter Window Bays (`u = 48.5` & `u = 86.5`)!
    win_cuts: List[mf.Manifold] = []
    rel_spr = B_BAY_SPRING_Z - B_BAY_SILL_Z  # 16.5
    rel_apx = B_BAY_APEX_Z - B_BAY_SILL_Z    # 36.5
    open_poly_b = pointed_arch_2d(B_BAY_HALF_W, rel_spr, rel_apx, n_arc=14)
    frame_out_b = pointed_arch_2d(B_BAY_HALF_W + 3.2, rel_spr, rel_apx + 7.2, n_arc=14)
    frame_mid_b = pointed_arch_2d(B_BAY_HALF_W + 1.6, rel_spr, rel_apx + 3.6, n_arc=14)
    for bu in B_BAY_US:
        f1 = extrude_xz_profile(frame_out_b, -2.45, 1.8) - extrude_xz_profile(frame_mid_b, -3.8, 2.5)
        f2 = extrude_xz_profile(frame_mid_b, -1.40, 1.8) - extrude_xz_profile(open_poly_b, -3.8, 2.5)
        sill = beveled_y_plate(bu - B_BAY_HALF_W - 3.8, bu + B_BAY_HALF_W + 3.8, B_BAY_SILL_Z - 3.2, B_BAY_SILL_Z + 0.3, 0.0, proud_mm=2.65, outward_sign=-1.0, anchor_mm=2.4)
        parts.append(batch_union([f1.translate([bu, 0.0, B_BAY_SILL_Z]), f2.translate([bu, 0.0, B_BAY_SILL_Z]), sill]))
        f_int = (extrude_xz_profile(frame_mid_b, WALL_CORE_T - 1.0, WALL_CORE_T + 1.25) - extrude_xz_profile(open_poly_b, WALL_CORE_T - 2.0, WALL_CORE_T + 2.2)).translate([bu, 0.0, B_BAY_SILL_Z])
        parts.append(f_int)
        w_cut = extrude_xz_profile(open_poly_b, -7.0, WALL_CORE_T + 4.0).translate([bu, 0.0, B_BAY_SILL_Z])
        win_cuts.append(w_cut)
        cuts.append(w_cut)

    wall_b = batch_diff(batch_union(parts), cuts)
    rab_pocket_clip = batch_union([
        box_xyz(29.20, L + 6.5, -7.2, WALL_CORE_T + 1.40, 0.0, 114.0),
        box_xyz(u_start, 29.25, -0.85, WALL_CORE_T + 1.40, 15.2, 86.5),
        box_xyz(u_start, 29.25, -3.80, WALL_CORE_T + 1.40, 0.0, 6.4),
        box_xyz(u_start, 29.25, -2.75, WALL_CORE_T + 1.40, 6.0, 11.0),
        box_xyz(u_start, 29.25, -1.75, WALL_CORE_T + 1.40, 10.6, 15.6),
    ])
    wall_b = wall_b ^ rab_pocket_clip

    sh_spec = SnapShutterSpec(
        name="e03_shutter_gothic",
        style="gothic_lancet",
        plug_width_mm=2.0 * (B_BAY_HALF_W - 0.15),
        plug_height_mm=(rel_apx - 0.70),
        plug_depth_mm=5.2,
        flange_pad_mm=0.0,
        clearance_mm=0.42,
        spring_z_deg=rel_spr / max(1.0, rel_apx),
        n_slats=0,
        seed=303,
    )

    excl_boxes = [
        (u_start - 1.0, 32.0, -7.0, WALL_CORE_T + 2.4, 0.0, 94.0),       # Rabbet pocket leading edge!
        (36.0, 61.0, -7.0, WALL_CORE_T + 2.4, 10.0, 58.0),               # Bay B1 shutter opening & surround!
        (74.0, 99.0, -7.0, WALL_CORE_T + 2.4, 10.0, 58.0),               # Bay B2 shutter opening & surround!
        (u_start, 136.0, -6.5, WALL_CORE_T + 2.4, 76.0, 114.0),          # Crisp stepped parapet & rear ashlar ruin caps!
        (u_start, 136.0, WALL_CORE_T - 0.6, WALL_CORE_T + 2.6, 0.0, 114.0),  # Keep full interior ashlar razor-crisp!
    ]
    return wall_b, win_cuts, excl_boxes, sh_spec


def _build_chevron_gothic_shutter(spec: SnapShutterSpec) -> Tuple[mf.Manifold, mf.Manifold]:
    """Concept-Matched Print-Flat Pointed Gothic Chevron/Herringbone Storm Shutter (`0.0%` ov52, `0.000` clash!)."""
    clr = float(spec.clearance_mm)
    pw = max(6.0, float(spec.plug_width_mm) - 2.0 * clr)
    ph = max(8.0, float(spec.plug_height_mm) - 2.0 * clr)
    pd = max(3.0, float(spec.plug_depth_mm))
    rel_spr = ph * max(0.35, min(0.68, float(spec.spring_z_deg)))

    plug_poly = pointed_arch_2d(pw * 0.5, rel_spr, ph, n_arc=14)
    plug_cs = mf.CrossSection([plug_poly])
    body = mf.Manifold.extrude(plug_cs, pd)

    relief_cs = plug_cs.offset(-0.20)
    relief_clip = mf.Manifold.extrude(relief_cs, pd + 3.0).translate([0.0, 0.0, -0.5])

    adds: List[mf.Manifold] = []
    inner_cs = plug_cs.offset(-1.90)
    frame_rim = (
        mf.Manifold.extrude(relief_cs, 1.75).translate([0.0, 0.0, pd - 0.60])
        - mf.Manifold.extrude(inner_cs, 3.0).translate([0.0, 0.0, pd - 1.0])
    )
    adds.append(frame_rim)
    adds.append(chamfered_z_prism(2.15, ph * 0.94, 1.95, ch_xy=0.30, ch_top=0.38).translate([0.0, ph * 0.48, pd - 0.60]))
    for i in range(7):
        yc = 3.8 + i * 4.35
        for side in (-1.0, +1.0):
            rib = chamfered_z_prism(pw * 0.56, 1.55, 1.55, ch_xy=0.22, ch_top=0.36)
            rib = rib.rotate([0.0, 0.0, side * -34.0]).translate([side * pw * 0.22, yc, pd - 0.60])
            adds.append(rib)

    detents: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        detents.append(chamfered_z_prism(0.80, 3.6, pd - 0.8, ch_xy=0.22, ch_top=0.34).translate([sx * (pw * 0.5 - 0.20), 7.8, 0.0]))

    thru_cuts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        kx = sx * (pw * 0.5 - 1.45)
        thru_cuts.append(box_xyz(kx - 0.42, kx + 0.42, 2.4, 13.8, -0.5, pd + 2.5))
    thru_cuts.append(box_xyz(-2.6, 2.6, -0.6, 2.0, pd - 0.65, pd + 2.5))

    flat_raw = batch_union([body, batch_union(adds) ^ relief_clip, *detents])
    flat_raw = keep_main_island(clamp_z0_flat(batch_diff(flat_raw, thru_cuts)))
    up_m = flat_raw.rotate([90.0, 0.0, 0.0]).translate([0.0, pd, 0.0])
    fbb = flat_raw.bounding_box()
    flat_centered = clamp_z0_flat(flat_raw.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    return flat_centered, up_m


# ==============================================================================
# Main Kit Entrypoint (`build_expo_kit`)
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR
    )
    hx, hy = -HINGE_OFF, +HINGE_OFF  # (-15.0, +15.0) tucked cleanly inside courtyard!

    # 1. Build Raw Architectural Wings
    raw_a, portal_thru_a, excl_a = _build_wing_a_raw()
    raw_b_loc, win_cuts_b, excl_b, sh_b_spec = _build_wing_b_local_raw()

    # 2. CYCLE 5 DISCIPLINED, CRISP BATTLEFORGE v5 SCULPT (Surgical concept-matched pockmarks, ZERO blobby erosion!)
    #    - Decluttered lower piers: 2 crisp surgical shell craters matching Concept Art's exact buttress pockmarks
    #    - Razor-sharp stepped ashlar parapet & full interior masonry protected from soft QEM rounding!
    sculpt_a, _ = run_battleforge_panel(
        raw_a,
        preset="gothic_stone",
        craters=[
            ShellCraterSpec(center=(-28.0, -4.4, 24.5), inward_normal=(0.0, 1.0, 0.0), radius_mm=3.9, depth_mm=2.1, n_cracks=2, crack_len_mm=10.5, seed=6501),
            ShellCraterSpec(center=(-124.0, -4.4, 28.5), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.1, depth_mm=2.2, n_cracks=2, crack_len_mm=11.0, seed=6502),
        ],
        bursts=[
            AutocannonBurstSpec(start=(-154.0, -1.6, 54.0), end=(-146.0, -2.6, 36.0), inward_normal=(0.0, 1.0, 0.0), count=3, radius_mm=1.8, depth_mm=1.4, seed=6511),
        ],
        missing_stones=[
            MissingStoneSpec(center=(-138.0, -2.4, 24.0), inward_normal=(0.0, 1.0, 0.0), width_mm=7.2, height_mm=4.8, depth_mm=2.2, seed=6521),
        ],
        explicit_cracks=[
            CrackSpec(start=(-124.0, -4.0, 34.0), end=(-125.5, -4.0, 56.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.6, depth_mm=1.5, jagged_mm=1.6, branches=1, seed=6532),
        ],
        exclude_cylinders=((hx, hy, R_SLEEVE_CLR + 2.5),),
        exclude_boxes=tuple(excl_a),
        y_ext_limit=-7.50,
        y_int_limit=RABBET_END_Y + 0.50,  # Preserve full monolithic corner bastion return & rabbet (`Y <= 28.80`); `env_a` clamps main wall interior strictly!
        edge_chip_depth_mm=1.12,
        edge_chip_cell_mm=10.5,
        surface_relief_mm=0.08,
        exposed_brick_strength=0.14,
        sculpt_edge_mm=0.92,
        max_pre_sculpt_tris=520_000,
        target_tris=125_000,
        intensity=0.74,
        seed=6500,
    )
    env_a = batch_union([
        box_xyz(-162.5, +7.6, -7.60, WALL_CORE_T + 1.40, 0.0, 139.0),
        box_xyz(-WALL_CORE_T - 1.40, +7.6, -7.60, BASTION_END_Y, 0.0, 139.0),
        box_xyz(+1.30, +7.6, BASTION_END_Y - 0.5, RABBET_END_Y, 15.2, 109.0),
        box_xyz(+4.25, +7.6, BASTION_END_Y - 0.5, RABBET_END_Y - 0.2, 0.0, 6.4),
        box_xyz(+3.20, +7.6, BASTION_END_Y - 0.5, RABBET_END_Y - 0.2, 6.0, 11.0),
        box_xyz(+2.20, +7.6, BASTION_END_Y - 0.5, RABBET_END_Y - 0.2, 10.6, 15.6),
    ])
    sculpt_a = (sculpt_a ^ env_a) - portal_thru_a

    # Wing B Disciplined BattleForge v5 Sculpt + Grounded Rear Rubble Footing!
    rubble_b = [
        build_sculpted_rubble_drift((133.4, 3.8), radius_xy=(5.6, 4.4), max_height_mm=8.0, n_stones=6, seed=6551)
    ]
    sculpt_b_loc, _ = run_battleforge_panel(
        raw_b_loc,
        preset="gothic_stone",
        craters=[
            ShellCraterSpec(center=(66.5, -4.8, 30.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.2, depth_mm=2.2, n_cracks=2, crack_len_mm=11.0, seed=6561),
            ShellCraterSpec(center=(112.0, -0.6, 54.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.5, depth_mm=2.3, n_cracks=2, crack_len_mm=12.0, seed=6562),
        ],
        missing_stones=[
            MissingStoneSpec(center=(115.0, -0.5, 34.0), inward_normal=(0.0, 1.0, 0.0), width_mm=7.2, height_mm=4.8, depth_mm=2.2, seed=6571),
        ],
        rubble_adds=rubble_b,
        explicit_cracks=[
            CrackSpec(start=(66.5, -4.2, 36.0), end=(65.5, -4.2, 62.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.6, depth_mm=1.5, jagged_mm=1.6, branches=1, seed=6581),
        ],
        exclude_boxes=tuple(excl_b),
        y_ext_limit=-6.90,
        y_int_limit=WALL_CORE_T + 1.38,
        edge_chip_depth_mm=1.12,
        edge_chip_cell_mm=10.5,
        surface_relief_mm=0.08,
        exposed_brick_strength=0.14,
        sculpt_edge_mm=0.92,
        max_pre_sculpt_tris=520_000,
        target_tris=123_000,
        intensity=0.74,
        seed=6560,
    )
    rab_pocket_post = batch_union([
        box_xyz(29.20, WING_B_LEN + 6.5, -7.2, WALL_CORE_T + 1.40, 0.0, 114.0),
        box_xyz(WING_B_START_Y, 29.25, -0.85, WALL_CORE_T + 1.40, 15.2, 86.5),
        box_xyz(WING_B_START_Y, 29.25, -3.80, WALL_CORE_T + 1.40, 0.0, 6.4),
        box_xyz(WING_B_START_Y, 29.25, -2.75, WALL_CORE_T + 1.40, 6.0, 11.0),
        box_xyz(WING_B_START_Y, 29.25, -1.75, WALL_CORE_T + 1.40, 10.6, 15.6),
    ])
    sculpt_b_loc = batch_diff(sculpt_b_loc ^ rab_pocket_post, win_cuts_b)

    # 3. Attach 4 Massive Sculpted Gothic Vault Corbels + BOLD CORBELLED INTERIOR SUPPORT LEDGERS & CATCH STOPS!
    #    - Wing A: corbels at [-50..-35.5] & [-122..-104] + corbelled ledger extending past deck right edge to -126!
    #    - Wing B: corbels at [58.5..74.5] & [81..95.5] + bold corbelled dentil ledger extending past deck edge to 102!
    corb_a1 = _build_sculpted_vault_corbel_pier(-50.0, -35.5, WALL_CORE_T, CORBEL_TIP_V, CORBEL_TOP_Z, -42.5, BOSS_V)
    corb_a2 = _build_sculpted_vault_corbel_pier(-122.0, -104.0, WALL_CORE_T, CORBEL_TIP_V, CORBEL_TOP_Z, -113.0, BOSS_V)
    ledger_a1 = _build_corbelled_interior_ledger(-55.0, -34.5, WALL_CORE_T, LEDGER_TIP_V, CORBEL_TOP_Z, with_dentils=True)
    ledger_a2 = _build_corbelled_interior_ledger(-126.5, -96.0, WALL_CORE_T, LEDGER_TIP_V, CORBEL_TOP_Z, with_dentils=True)
    # Catch lip shelf spanning above portal head (`Z = 64.8 .. 66.1`, clear of portal opening `65.4`!)
    ledger_a_mid = _build_corbelled_interior_ledger(-98.0, -53.0, WALL_CORE_T, LEDGER_TIP_V, CORBEL_TOP_Z, lip_h=1.2, with_dentils=False) - portal_thru_a
    sculpt_a = batch_union([sculpt_a, corb_a1, corb_a2, ledger_a1, ledger_a2, ledger_a_mid])

    corb_b1 = _build_sculpted_vault_corbel_pier(58.5, 74.5, WALL_CORE_T, CORBEL_TIP_V, CORBEL_TOP_Z, 66.5, BOSS_V)
    corb_b2 = _build_sculpted_vault_corbel_pier(81.0, 95.5, WALL_CORE_T, CORBEL_TIP_V, CORBEL_TOP_Z, 88.2, BOSS_V, boss_len=8.6, with_respond=False, compact_tiers=True)
    # Bold corbelled interior stone support ledger & rear catch pier (`u = 34.0 .. 102.5` -> positively catches deck end!)
    ledger_b = _build_corbelled_interior_ledger(34.0, 102.5, WALL_CORE_T, LEDGER_TIP_V, CORBEL_TOP_Z, with_dentils=True)
    sculpt_b_loc = batch_diff(batch_union([sculpt_b_loc, corb_b1, corb_b2, ledger_b]), win_cuts_b)

    sculpt_b = sculpt_b_loc.rotate([0.0, 0.0, 90.0])

    # 4. BEEFED-UP EXPO-GRADE HIDDEN INTERIOR CORNER HINGE (`knuckle_wall = 2.186 mm`, `Z = 0..65.45 mm < 66.20 mm` deck!)
    cyl_h = mf.Manifold.cylinder(HINGE_TOTAL_H + 6.0, R_SLEEVE_CLR, R_SLEEVE_CLR, 40).translate([hx, hy, -2.0])
    sculpt_a = sculpt_a - cyl_h
    sculpt_b = sculpt_b - cyl_h

    pilaster_shaft = box_xyz(-18.4, -11.6, 21.6, 33.4, 0.0, HINGE_TOTAL_H)
    pilaster_bridge = box_xyz(-15.0, -3.2, 26.55, 33.4, 0.0, HINGE_TOTAL_H)
    pilaster_b = batch_union([pilaster_shaft, pilaster_bridge]) - cyl_h

    hinge_a, hinge_b = build_hidden_interior_pip_hinge(
        hx, hy,
        total_h_mm=HINGE_TOTAL_H,
        n_knuckles=HINGE_N_KNUCKLES,
        r_shaft_mm=R_SHAFT,
        r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE,
        r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H,
        radial_clear_mm=RADIAL_CLR,
        axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-90.0,
        even_arm_len_mm=11.0,
        even_arm_half_w_mm=3.6,
        even_clip_planes=[(0.0, 2.2, 0.0, +1.0), (-19.2, 0.0, +1.0, 0.0), (-10.8, 0.0, -1.0, 0.0)],
        odd_arm_angle_deg=+90.0,
        odd_arm_len_mm=9.2,
        odd_arm_half_w_mm=3.2,
        odd_clip_planes=[(0.0, 25.5, 0.0, -1.0), (-18.4, 0.0, +1.0, 0.0), (-11.6, 0.0, -1.0, 0.0)],
        style="gothic",
        top_cap=True,
    )
    wing_a = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([sculpt_a, hinge_a]), 0.0)))
    wing_b = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([sculpt_b, pilaster_b, hinge_b]), 0.0)))
    walls_pip = clean_nonempty_islands(batch_union([wing_a, wing_b]))

    # 5. Build Monumental `10.0 mm` Thick 2-Tier Molded Masonry Drop-Lock v2 Deck (`Z = 66.20 -> 76.20 mm`)!
    e = DECK_EDGE_V  # 10.40 mm
    deck_poly_xy = [
        (-e, +e),
        (-e, +98.0),
        (-48.0, +98.0),
        (-62.0, +88.0),
        (-78.0, +80.0),
        (-96.0, +66.0),
        (-112.0, +52.0),
        (-122.0, +38.0),
        (-122.0, +e),
    ]
    cs_full = mf.CrossSection([ensure_ccw(deck_poly_xy)])
    back_keep = mf.CrossSection([ensure_ccw([(-124.0, 8.0), (-8.0, 8.0), (-8.0, 100.0), (-36.0, 100.0), (-36.0, 42.0), (-124.0, 42.0)])])
    cs_lower = (cs_full ^ back_keep) + cs_full.offset(-1.75)
    fascia_parts = [mf.Manifold.extrude(cs_lower, 4.20)]
    for kf in range(5):
        tf = (kf + 1) / 5.0
        za = 4.15 + 2.25 * (kf / 5.0)
        zb = 4.15 + 2.25 * tf + 0.05
        off = -1.75 * (1.0 - tf)
        cs_k = (cs_full ^ back_keep) + (cs_full.offset(off) if off < -0.02 else cs_full)
        fascia_parts.append(mf.Manifold.extrude(cs_k, zb - za).translate([0.0, 0.0, za]))
    fascia_parts.append(mf.Manifold.extrude(cs_full, DECK_THICK - 6.35 - 0.60).translate([0.0, 0.0, 6.35]))
    fascia_parts.append(mf.Manifold.extrude(cs_full.offset(-0.60), 0.65).translate([0.0, 0.0, DECK_THICK - 0.65]))
    balc_raw = batch_union(fascia_parts)

    v_top_cuts: List[mf.Manifold] = []
    vp = [(-0.42, 0.24), (0.0, -0.68), (0.42, 0.24)]
    rng_f = np.random.default_rng(6391)
    y_rows = list(np.arange(24.0, 94.0, 15.0))
    for gy in y_rows:
        v_top_cuts.append(extrude_yz_profile(vp, -125.0, -8.0).translate([0.0, float(gy), DECK_THICK]))
    all_y = [10.0] + y_rows + [98.0]
    for r_idx in range(len(all_y) - 1):
        ya, yb = float(all_y[r_idx]), float(all_y[r_idx + 1])
        gx = -114.0 + (8.5 if r_idx % 2 == 1 else 0.0)
        while gx < -14.0:
            v_top_cuts.append(extrude_xz_profile(vp, ya - 0.3, yb + 0.3).translate([gx, 0.0, DECK_THICK]))
            gx += float(rng_f.uniform(16.0, 23.0))
    fiss_vp = [(-0.52, 0.24), (0.0, -0.74), (0.52, 0.24)]
    for (x0, y0), (x1, y1) in (((-119.0, 22.0), (-102.0, 38.0)), ((-34.0, 95.0), (-18.0, 82.0))):
        dx_f, dy_f = x1 - x0, y1 - y0
        v_top_cuts.append(
            extrude_yz_profile(fiss_vp, -0.5 * math.hypot(dx_f, dy_f), 0.5 * math.hypot(dx_f, dy_f))
            .rotate([0.0, 0.0, math.degrees(math.atan2(dy_f, dx_f))])
            .translate([0.5 * (x0 + x1), 0.5 * (y0 + y1), DECK_THICK])
        )
    balc = batch_diff(balc_raw, v_top_cuts)

    corb_fascia: List[mf.Manifold] = []
    for rx, ry, rang in (
        (-49.5, +96.2, +35.0),
        (-59.5, +89.5, +35.0),
        (-70.5, +83.8, +27.0),
        (-83.5, +75.2, +38.0),
        (-95.5, +66.0, +40.0),
        (-107.0, +56.0, +42.0),
        (-117.5, +44.5, +54.0),
    ):
        cb = chamfered_z_prism(5.6, 5.4, 7.0, ch_xy=0.70, ch_bot=2.4, ch_top=0.75).rotate([0.0, 0.0, rang]).translate([rx, ry, 2.0])
        corb_fascia.append(cb)
    balc = batch_union([balc, *corb_fascia])

    joist_cuts: List[mf.Manifold] = []
    for (jx0, jx1, jy0, jy1) in (
        (-102.0, -78.0, 23.0, 32.5),
        (-94.0, -76.0, 42.0, 51.5),
        (-39.5, -29.0, 68.0, 88.0),
    ):
        hx_j, hy_j = 0.5 * (jx1 - jx0), 0.5 * (jy1 - jy0)
        cx_j, cy_j = 0.5 * (jx0 + jx1), 0.5 * (jy0 + jy1)
        min_h = min(hx_j, hy_j)
        cd = min(4.6, (min_h - 0.18) * 1.17)
        sh = cd / 1.17
        r0 = np.asarray([[jx0, jy0, -0.4], [jx1, jy0, -0.4], [jx1, jy1, -0.4], [jx0, jy1, -0.4]], dtype=np.float64)
        r1 = np.asarray([
            [cx_j - max(0.16, hx_j - sh), cy_j - max(0.16, hy_j - sh), cd],
            [cx_j + max(0.16, hx_j - sh), cy_j - max(0.16, hy_j - sh), cd],
            [cx_j + max(0.16, hx_j - sh), cy_j + max(0.16, hy_j - sh), cd],
            [cx_j - max(0.16, hx_j - sh), cy_j + max(0.16, hy_j - sh), cd],
        ], dtype=np.float64)
        joist_cuts.append(loft_rings_manifold([r0, r1], cap_start=True, cap_end=True))

    sock_a = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=2.5, top_len_mm=6.4, top_wid_mm=1.2,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.40, extra_top_mm=0.55,
    )
    sock_b = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=2.5, top_len_mm=6.4, top_wid_mm=1.2,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.40, extra_top_mm=0.55,
    ).rotate([0.0, 0.0, 90.0])
    deck_cuts = [
        *joist_cuts,
        sock_a.translate([-42.5, +BOSS_V, 0.0]),
        sock_a.translate([-113.0, +BOSS_V, 0.0]),
        sock_b.translate([-BOSS_V, +66.5, 0.0]),
        sock_b.translate([-BOSS_V, +88.2, 0.0]),
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.6).rotate([0.0, 0.0, 41.0]).translate([-79.0, +79.0, 0.0]),
    ]
    balc = keep_main_island(clamp_z0_flat(batch_diff(balc, deck_cuts)))
    balc = keep_main_island(clamp_z0_flat(ensure_shield_upright(balc, cx=-52.0, cy=+46.0, shield_width_mm=24.0, depth_mm=0.90)))

    # 6. Build 2 Concept-Matched Gothic Chevron/Herringbone Print-Flat Storm Shutters!
    sh_b_flat, sh_b_up = _build_chevron_gothic_shutter(sh_b_spec)
    v_sh_seat = 1.60
    sh_b1_seat = sh_b_up.translate([B_BAY_US[0], v_sh_seat, B_BAY_SILL_Z + 0.50]).rotate([0.0, 0.0, 90.0])
    sh_b2_seat = sh_b_up.translate([B_BAY_US[1], v_sh_seat, B_BAY_SILL_Z + 0.50]).rotate([0.0, 0.0, 90.0])

    # 7. NON-NEGOTIABLE KINEMATIC VERIFICATION SWEEPS!
    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        lambda ang: [wing_a, rotate_around_z(wing_b, hx, hy, +ang) if abs(ang) > 1e-6 else wing_b],
        [0.0, 10.0, 20.0, 30.0, 45.0, 60.0, 75.0, 82.0, 86.0, 90.0],
        label_prefix="deg",
    )
    balc_seated = balc.translate([0.0, 0.0, DECK_SEAT_Z])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(balc_seated, walls_pip, max_dz_mm=160.0)
    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_b1_seat, sh_b2_seat)
    )

    folded_m = batch_union([wing_a, rotate_around_z(wing_b, hx, hy, +90.0)])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)
    folded_display = folded_m.rotate([0.0, 0.0, -90.0])

    showcase_m = batch_union([walls_pip, balc_seated, sh_b1_seat, sh_b2_seat])
    open_shutters_m = batch_union([
        walls_pip,
        balc_seated,
        sh_b_flat.rotate([0.0, 0.0, 90.0]).translate([+26.0, B_BAY_US[0], 0.0]),
        sh_b_flat.rotate([0.0, 0.0, 90.0]).translate([+26.0, B_BAY_US[1], 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": EXPECTED_BALCONY_Z,
        "hero_azim_deg": 42.0,
        "rear_azim_deg": 222.0,
        "front_azim_deg": 0.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_display,
        "indiv_parts": {
            "e03_hinged_walls": walls_pip,
            "e03_walkway_deck": balc,
            "e03_shutter_bayB1": sh_b_flat,
            "e03_shutter_bayB2": sh_b_flat,
        },
        "pip_keys": ("e03_hinged_walls",),
        "floor_keys": ("e03_walkway_deck",),
        "shutter_keys": ("e03_shutter_bayB1", "e03_shutter_bayB2"),
        "kinematics": {
            "max_fold_clash_mm3": max_fold_clash,
            "fold_sweep": fold_sweep,
            "folded_thickness_mm": folded_thick,
            "ext_pass": ext_pass,
            "max_ext_clash_mm3": max_ext_clash,
            "ext_sweep_sample": {k: ext_sweep[k] for k in list(ext_sweep)[:8]},
            "shutter_clash_mm3": round(sh_clash, 6),
            "knuckle_wall_mm": knuckle_wall_mm,
            "hinge_cone_deg": cone_deg,
        },
    }
