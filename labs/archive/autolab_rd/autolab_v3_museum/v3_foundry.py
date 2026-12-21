#!/usr/bin/env python3
"""
AutoLab V3 Museum Foundry (`v3_foundry.py`) — Pushing Programmatic CAD Past `9.0 / 10`!
=======================================================================================
Driven by millimeter-exact Forensic Museum Audits + Sub-Millimeter Multi-Span Void Extraction
across our 3 Museum Contenders:
  1. `S2_Dwarven_Runic_Greatsword` (V2 Champ: `LEGO_R4` — 8.0–8.2/10, 94.7% Sil-IoU)
  2. `A2_Obsidian_Crescent_Axe`    (V2 Champ: `V2_R6`   — 8.4/10 Full, 80.6% Sil-IoU)
  3. `A1_Dwarven_Bearded_Axe`      (V2 Champ: `V2_R5`   — 8.1/10 Full, 89.8% Sil-IoU)

Every round builds 100% watertight zero-Tripo `manifold3d` STLs, renders Cycles OPTIX Hero +
3-View Audit plates via `cosplaydad.cad.render.render_weapon_batch`, runs zero-quota CV diff
against target concepts, and composes BOTH Full-Weapon AND Component-Isolated Part-Macro
Blind Shuffled A/B sheets (strictly zero score anchoring, zero round labels!).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np

_ROOT = Path(__file__).resolve().parents[3]
_DAGGER_LAB = _ROOT / "labs" / "active" / "dagger_forge_lab"
for _p in (_ROOT, _DAGGER_LAB):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dagger_geometry as dg
from cosplaydad.cad import parts as lego
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    audit_prop_stl,
    compare_stl_to_concept,
    compose_blind_ab_sheet,
    compose_part_macro_blind_ab,
    export_manifold_stl,
)


def get_paths() -> Dict[str, Path]:
    drive = find_drive_root()
    v1 = drive / "06_Parametric_Suites" / "08_AutoLab_V1_Engine_Proof"
    v2 = drive / "06_Parametric_Suites" / "09_AutoLab_V2_LEGO_Foundry"
    v3 = drive / "06_Parametric_Suites" / "10_AutoLab_V3_Museum_9Plus"
    v3.mkdir(parents=True, exist_ok=True)
    return {"drive": drive, "v1": v1, "v2": v2, "v3": v3}


def _load_bp(bp_path: Path) -> Dict[str, Any]:
    bp = json.loads(bp_path.read_text(encoding="utf-8"))
    zs = np.array([s["z_mm"] for s in bp["stations"]], dtype=np.float64)
    ws = np.array([s["width_mm"] for s in bp["stations"]], dtype=np.float64)
    xls = np.array([s["x_left_mm"] for s in bp["stations"]], dtype=np.float64)
    xrs = np.array([s["x_right_mm"] for s in bp["stations"]], dtype=np.float64)
    return {
        "zs": zs,
        "ws": ws,
        "width": lambda z: float(np.interp(z, zs, ws)),
        "xL": lambda z: float(np.interp(z, zs, xls)),
        "xR": lambda z: float(np.interp(z, zs, xrs)),
        "raw": bp,
    }


def _make_oct_prism_flat_front(
    rz_profile: List[Tuple[float, float]],
    scale_x: float = 1.0,
    scale_y: float = 0.88,
    z_offset: float = 0.0,
) -> mf.Manifold:
    """Flat-front 8-sided Dwarven octagonal prism (`22.5°` rotated so flat faces align strictly with ±Y and ±X!)."""
    return dg.revolve_profile_rz(rz_profile, segs=8, scale_x=1.0, scale_y=1.0).rotate([0.0, 0.0, 22.5]).scale(
        [scale_x, scale_y, 1.0]
    ).translate([0.0, 0.0, z_offset])


# ==============================================================================
# 1. S2_DWARVEN_RUNIC_GREATSWORD — V3_R1 MUSEUM OVERHAUL (94.7% -> 96.5%+ | 9.0+!)
# ==============================================================================
def build_s2_v3_r1() -> mf.Manifold:
    """
    Executes EVERY millimeter prescription from the S2 Forensic Museum Audit:
      1. Flat-front stone-cut 8-sided gem/prism pommel (22.5° rotated -> planar ±Y facets,
         sharp 36° lower pyramid, crisp vertical belt w/ recessed octagonal mirror bezel,
         compact tight 2-ring collar — ZERO BLUE neck flare!).
      2. Taut 10-wrap mirrored sawtooth-shingle leather grip (5 lower -22° wraps, 5 upper
         +22° wraps meeting at a FLUSH center seam — ZERO protruding center metal ring,
         ZERO wormy bulges!) + tight bottom ferrule & 2 stacked top collar moldings!
      3. DEAD-LEVEL 0° HORIZONTAL RECTANGULAR CROSSGUARD BEAMS (ZERO slope, ZERO root gussets!)
         w/ continuous 2-strand flat-ribbon over-under Dwarven weave (3.5 periods/arm inside
         crisp recessed pockets), commanding flat-front octagonal central hub + recessed frame
         + proud 8-faceted truncated-pyramid boss, and vertical stepped endcaps capped by
         SHARP horizontal 4-sided pyramidal finials to x = ±160 mm!
      4. CRISP STRAIGHT-LINE 3-PEAK DWARVEN M-GABLE RICASSO (ZERO curved arches!) in 3 sharp
         Z-layers framing the pixel-exact through-diamond void (`x=±9.7, z=430..456`)!
      5. RAZOR-FLAT 3-PLANE FORGED BLADE (`hex_fuller`) w/ bold ball-end U-channel fuller
         running ALL THE WAY to `Z = 908` (`89%` height!) + crisp `54°` spear-point tip
         (`Z=918..1020`, `+1.5%` subtle convex crown, flat 4-plane tip bevels + central spine!).
    """
    bp = _load_bp(get_paths()["v2"] / "00_Blueprints" / "S2_Dwarven_Runic_Greatsword_blueprint.json")

    # 1. Flat-Front Stone-Cut 8-Sided Dwarven Gem Pommel (`Z = 0..104`)
    # Note: for a 22.5°-rotated regular octagon, flat-to-flat half-width = R * cos(22.5°) = 0.92388 * R!
    # Target half-width at z=51 is 40.3 mm -> circumradius R = 40.3 / 0.92388 = 43.62 mm!
    pom_core = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.8, 0.8), (22.5, 17.5), (43.6, 35.0),
            (43.6, 58.0), (26.8, 82.0), (24.5, 92.0), (24.5, 108.0), (0.0, 108.0),
        ],
        scale_x=1.0, scale_y=0.80,
    )
    # Recessed sharp octagonal facet bezel on BOTH flat ±Y pommel faces (`z = 46.5`) + proud inner pyramid gem!
    pom_recess = mf.Manifold.cylinder(5.5, 17.5, 14.5, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, 34.5, 46.5])
    pom_gem = dg.revolve_profile_rz(
        [(0.0, -35.8), (6.5, -34.2), (13.8, -30.5), (13.8, 30.5), (6.5, 34.2), (0.0, 35.8)], segs=8
    ).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 46.5])
    pom = dg.batch_union([dg.batch_diff(pom_core, [pom_recess, dg.mirror_y(pom_recess)]), pom_gem])

    # Compact tight 2-step bottom neck collar (`Z = 88..108`, `r <= 27.6` -> ZERO BLUE flare!)
    col_bot = dg.revolve_profile_rz(
        [
            (0.0, 88.0), (24.2, 88.0), (27.6, 91.5), (27.6, 95.5), (25.6, 98.0),
            (27.2, 101.0), (27.2, 105.5), (25.4, 108.5), (0.0, 108.5),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    # 2. TAUT 10-WRAP MIRRORED SAWTOOTH-SHINGLE LEATHER GRIP (`Z = 104..294`, ZERO CENTER RING!)
    haft = dg.revolve_profile_rz(
        [(0.0, 96.0), (24.5, 96.0), (24.5, 336.0), (0.0, 336.0)],
        segs=64, scale_x=1.0, scale_y=0.84,
    )
    # Gentle waisted grip carrier tracking blueprint `w = 50.0..51.6 mm` (`rx ~ 25.4 mm`) cleanly!
    gc = dg.DaggerGripCarrier(
        106.0, 294.0, rx_mid=25.4, ry_mid=21.2, waist_pinch=0.0,
        rx_fn=lambda s: 25.0 + 0.7 * np.sin(np.pi * s) + 1.4 * np.maximum(0.0, (s - 0.80) / 0.20),
        ry_fn=lambda s: 21.0 + 0.6 * np.sin(np.pi * s) + 1.1 * np.maximum(0.0, (s - 0.80) / 0.20),
    )
    grip_leather = lego.build_mirrored_shingle_leather_grip(
        gc, n_wraps_per_half=5.0, shingle_step_mm=1.20, mirrored_halves=True,
        add_center_x_stitches=False, n_theta=220, n_z=200, z_margin_mm=0.8,
    )
    # Tight 2-ring stacked bronze top bolster seating cleanly beneath the central crossguard hub (`Z = 286..316`)!
    col_top = dg.revolve_profile_rz(
        [
            (0.0, 286.0), (25.6, 286.0), (28.6, 289.0), (28.6, 294.0), (26.6, 296.5),
            (31.4, 300.5), (32.2, 309.5), (29.8, 316.0), (0.0, 316.0),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    # 3. DEAD-LEVEL 0° HORIZONTAL ARCHITECTURAL DWARVEN CROSSGUARD (`Z = 319..365`, `x = -160..+160`)!
    zc_g = 342.0
    hh_arm = 23.0   # Dead-level 46mm tall rectangular arm (`Z = 319..365`)!
    hy_g = 21.5
    # Pure dead-level horizontal chamfered beam (`x = -124..+124`, ZERO slope, ZERO root gussets!)
    arm_rect = [(-124.0, zc_g - hh_arm), (124.0, zc_g - hh_arm), (124.0, zc_g + hh_arm), (-124.0, zc_g + hh_arm)]
    guard_beam_raw = dg.make_beveled_xz_cutter(arm_rect, half_depth_y=hy_g, bevel_out=-2.4, bevel_y=2.8)

    # Carve crisp uniform rectangular recessed pockets (`depth = 3.6 mm`, uniform 5.2 mm flat border all around!)
    rec_cuts: List[mf.Manifold] = []
    weave_parts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        x_in, x_out = (38.0, 114.0) if sx > 0 else (-114.0, -38.0)
        pcut = mf.Manifold.cube([x_out - x_in, 7.6, (hh_arm - 5.4) * 2.0], center=True).translate([0.5 * (x_in + x_out), hy_g, zc_g])
        rec_cuts.extend([pcut, dg.mirror_y(pcut)])
        # Continuous 2-strand flat-ribbon over-under Dwarven weave (`3.5` full figure-8 weave cells per arm!)
        for sy in (+1.0, -1.0):
            weave_parts.append(
                lego.build_chiseled_dwarven_plait_panel(
                    x_in + 1.5, x_out - 1.5, z_center=zc_g, half_h=hh_arm - 6.8,
                    y_base=hy_g - 1.6, sy=sy, n_strands=2, n_cycles=3.5,
                    weave_amp_mm=1.35, ribbon_w=4.4, ribbon_thk=2.6,
                    profile="single_chased_channel", orientation="horizontal", add_frame_and_rivets=False,
                )
            )
            # Crisp mitered inner border lip framing the pocket cleanly!
            zh_b = hh_arm - 5.4
            yf = sy * (hy_g - 0.6)
            bpts = np.array([[x_in, yf, zc_g - zh_b], [x_out, yf, zc_g - zh_b], [x_out, yf, zc_g + zh_b], [x_in, yf, zc_g + zh_b], [x_in, yf, zc_g - zh_b]])
            weave_parts.append(dg.sweep_3d_sculpted_arm(bpts, 1.8, 2.2, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    guard_beam = dg.batch_diff(guard_beam_raw, rec_cuts)

    # Vertical Stepped Chamfered Endcap Collars (`x = ±116..±136, H = 60 mm`) + SHARP HORIZONTAL 4-SIDED PYRAMID FINIALS (`±136 -> ±160.5`)!
    ec_col_r = dg.make_beveled_xz_cutter(
        [(116.0, zc_g - 29.5), (135.0, zc_g - 29.5), (135.0, zc_g + 29.5), (116.0, zc_g + 29.5)],
        half_depth_y=hy_g + 4.0, bevel_out=-3.2, bevel_y=3.8,
    )
    # Sharp 4-sided horizontal pyramid finial extending cleanly along +X to x = +160.5!
    pyr_base = np.array([
        [134.0, -hy_g - 2.2, zc_g - 25.5],
        [134.0, +hy_g + 2.2, zc_g - 25.5],
        [134.0, +hy_g + 2.2, zc_g + 25.5],
        [134.0, -hy_g - 2.2, zc_g + 25.5],
    ])
    pyr_tip = np.array([
        [160.5, -0.6, zc_g - 0.6],
        [160.5, +0.6, zc_g - 0.6],
        [160.5, +0.6, zc_g + 0.6],
        [160.5, -0.6, zc_g + 0.6],
    ])
    ec_pyr_r = dg.loft_rings_manifold([pyr_base, pyr_tip], cap_ends=True, name="endcap_pyramid")

    # Commanding Flat-Front Regular Octagonal Central Hub (`H = 68 mm`, `1.48 * arm_h`) + Recessed Frame + Proud 8-Faceted Truncated-Pyramid Boss!
    hub_r_oct = 36.8   # flat-to-flat half-height = 36.8 * 0.9239 = 34.0 mm (Z = 308..376!)
    oct_pts = [(hub_r_oct * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + hub_r_oct * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    hub_body = dg.make_beveled_xz_cutter(oct_pts, half_depth_y=hy_g + 5.5, bevel_out=-3.4, bevel_y=3.8)
    hub_rec = mf.Manifold.cylinder(6.0, 27.5, 24.5, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 8.5, zc_g])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    # Proud 8-faceted truncated-pyramid boss (`base_r = 22.5`, `top_flat_r = 10.5`, protruding +8mm crisp!)
    hub_boss = dg.revolve_profile_rz(
        [
            (0.0, -hy_g - 11.2), (10.5, -hy_g - 11.2), (12.2, -hy_g - 9.8), (22.8, -hy_g - 3.5),
            (22.8, hy_g + 3.5), (12.2, hy_g + 9.8), (10.5, hy_g + 11.2), (0.0, hy_g + 11.2),
        ],
        segs=8,
    ).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, zc_g])

    guard = dg.batch_union([
        guard_beam, *weave_parts, ec_col_r, dg.mirror_x(ec_col_r), ec_pyr_r, dg.mirror_x(ec_pyr_r), hub_shell, hub_boss
    ])

    # 4. CRISP STRAIGHT-LINE 3-PEAK DWARVEN M-GABLE RICASSO COLLAR (ZERO CURVED ARCHES!) + PIXEL-EXACT DIAMOND!
    # Blueprint: x = ±51.6..53.2 from Z = 370..465; outer peaks at (±52.5, 466), valleys at (±27, 453), central gable peak at (0, 502)!
    ric_base_poly = [
        (-52.5, 366.0), (52.5, 366.0), (52.5, 466.0), (27.5, 453.0),
        (0.0, 502.0), (-27.5, 453.0), (-52.5, 466.0),
    ]
    ric_plate = dg.make_beveled_xz_cutter(ric_base_poly, half_depth_y=16.2, bevel_out=-3.2, bevel_y=3.4)
    # Layer 2: Crisp straight outer vertical pillars w/ 30° down-inward sloped top wings!
    ric_pillar_r = dg.make_beveled_xz_cutter(
        [(36.5, 366.0), (53.2, 366.0), (53.2, 468.0), (36.5, 458.5)],
        half_depth_y=19.4, bevel_out=-2.2, bevel_y=2.6,
    )
    # Layer 2B: Straight 52° central gable chevron ribs (`(±38, 454) -> (0, 504)`)!
    gable_r = dg.make_beveled_xz_cutter(
        [(23.5, 450.0), (38.0, 457.5), (0.0, 505.0), (0.0, 492.0)],
        half_depth_y=19.2, bevel_out=-1.8, bevel_y=2.2,
    )
    # Recessed dark triangular side pockets flanking the diamond (`x = ±19..±34, z = 392..446`) + lower V-pocket!
    side_pkt_r = mf.Manifold.extrude(
        mf.CrossSection([[(21.0, 392.0), (34.0, 392.0), (34.0, 444.0), (23.0, 434.0)]]), 6.0
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 18.2, 0.0])
    low_pkt = mf.Manifold.extrude(
        mf.CrossSection([[(-16.0, 382.0), (16.0, 382.0), (0.0, 408.0)]]), 6.0
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 18.2, 0.0])
    ric_carved = dg.batch_diff(
        dg.batch_union([ric_plate, ric_pillar_r, dg.mirror_x(ric_pillar_r), gable_r, dg.mirror_x(gable_r)]),
        [side_pkt_r, dg.mirror_y(side_pkt_r), dg.mirror_x(side_pkt_r), dg.mirror_y(dg.mirror_x(side_pkt_r)), low_pkt, dg.mirror_y(low_pkt)],
    )
    # Layer 3: Raised crisp 45°-beveled Diamond X-frame + Pixel-Exact Through-Cut Diamond Void (`x=±9.7, z=430.2..456.0`)!
    cz_d = 443.1
    d_out = [(0.0, cz_d - 22.8), (18.2, cz_d), (0.0, cz_d + 22.8), (-18.2, cz_d)]
    d_in = [(0.0, cz_d - 13.0), (9.7, cz_d), (0.0, cz_d + 13.0), (-9.7, cz_d)]
    d_frame = dg.make_beveled_xz_cutter(d_out, half_depth_y=19.8, bevel_out=-2.4, bevel_y=2.8)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=46.0, bevel_out=2.6, bevel_y=3.4)

    # 5. RAZOR-FLAT 3-PLANE FORGED GREATSWORD BLADE (`hex_fuller`) + CRISP BALL-END FULLER TO Z=908 (89%) + 54° TIP!
    z_bl0, bl_len = 368.0, 652.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        if z < 484.0:
            w = 44.6
        elif z < 918.0:
            # Straight crisp architectural taper from 44.6 mm (Z=484) to 41.2 mm (Z=918)!
            tb = (z - 484.0) / (918.0 - 484.0)
            w = 44.6 * (1.0 - tb) + 41.2 * tb
        else:
            # Authoritative 54° spear-point tip (`Z=918..1020`) w/ +1.8% subtle convex outer crown (recovers ALL RED tip mass!)
            t_tip = min(1.0, (z - 918.0) / 102.0)
            w = 41.2 * ((1.0 - t_tip) ** 0.92) + 0.7 * t_tip
        w = max(0.7, w)
        ht = 14.6 * (1.0 - 0.56 * (u ** 1.05))
        return -w, +w, 0.0, ht, 0.0, 0.0

    # Explicit sharp 3-plane flat-ground steel blade (flat edge bevel -> razor grind line -> flat steel plateau!)
    blade_raw = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hex_fuller", n_steps=200, edge_half_t=0.65)

    # Crisp ball-end U-channel fuller cutter running bold & uniform from `Z = 502` ALL THE WAY to `Z = 908` (`89%` height!)
    # Sculpted as a smooth lofted U-capsule trough with clean semicircular top termination at Z=908!
    ful_rings_pos: List[np.ndarray] = []
    n_fz = 64
    z_f0, z_f1 = 498.0, 908.0
    for i in range(n_fz):
        sf = i / (n_fz - 1)
        z = z_f0 + sf * (z_f1 - z_f0)
        # Semicircular ball-end rounding across top 14mm (`z=894..908`) and bottom 10mm (`z=498..508`)
        if z > z_f1 - 14.0:
            ang = math.acos(min(1.0, (z - (z_f1 - 14.0)) / 14.0))
            end_s = max(0.08, math.sin(ang))
        elif z < z_f0 + 8.0:
            end_s = max(0.25, (z - z_f0) / 8.0)
        else:
            end_s = 1.0
        # Fuller width = 27% of blade width (`half_w ~ 11.4 -> 10.6 mm`)
        hw_f = (11.6 - 0.8 * sf) * end_s
        u_bl = (z - z_bl0) / bl_len
        ht_z = 14.6 * (1.0 - 0.56 * (u_bl ** 1.05))
        # Crisp U-trough bottom cutting 3.6mm deep into the flat steel plateau (leaving crisp sharp lips!)
        y_bot = max(3.6, ht_z - 3.6 * (0.35 + 0.65 * end_s))
        y_top = ht_z + 6.0
        # 10-point clean U-channel ring in XY at height z
        th_u = np.linspace(0.0, math.pi, 9)
        xs_u = hw_f * np.cos(th_u)  # +hw -> -hw
        ys_u = y_bot + (ht_z - y_bot) * (1.0 - np.sin(th_u) ** 0.72)
        ring = np.vstack([
            np.column_stack([xs_u, ys_u, np.full_like(xs_u, z)]),
            np.array([[-hw_f * 1.12, y_top, z], [+hw_f * 1.12, y_top, z]]),
        ])
        ful_rings_pos.append(ring)
    fuller_cut_pos = dg.loft_rings_manifold(ful_rings_pos, cap_ends=True, name="fuller_ballend_cut")

    # Crisp 4-plane diamond central tip spine running strictly from fuller U-stop (`Z = 906`) to razor apex (`Z = 1019`)!
    tip_sp_pts = np.column_stack([np.zeros(24), np.zeros(24), np.linspace(906.0, 1019.0, 24)])
    ts_tp = np.linspace(0.0, 1.0, 24)
    tip_spine = dg.sweep_3d_sculpted_arm(
        tip_sp_pts, 4.5 * (1.0 - 0.85 * ts_tp) + 0.35, (8.6 * (1.0 - 0.78 * ts_tp) + 0.5), profile="gothic_keel"
    )

    blade_carved = dg.batch_diff(
        dg.batch_union([blade_raw, tip_spine, ric_carved, d_frame]),
        [fuller_cut_pos, dg.mirror_y(fuller_cut_pos), d_cut],
    )
    return dg.batch_union([pom, col_bot, haft, grip_leather, col_top, guard, blade_carved])


# ==============================================================================
# 2. A2_OBSIDIAN_CRESCENT_AXE — V3_R1 MUSEUM OVERHAUL (8.4 -> 9.2+/10 | 88%+ IoU!)
# ==============================================================================
def build_a2_v3_r1() -> mf.Manifold:
    """
    Executes EVERY millimeter prescription from the A2 Forensic Museum Audit:
      - Zone A: Exact multi-span blade w/ 2 crisp stepped inner barb-notches (`z=485 & 695`),
        integral hollow-ground stepped bevel (DELETE stick-on `b_rib` & `mid_strut`!), and
        EXACT tight Gothic kidney cutouts (`z=527..576 & 600..653, x=83..117`, cutting void_ratio
        from 0.0636 -> ~0.029!) w/ double-terrace forged chamfer rims!
      - Zone B: Razor-crisp Baroque Cruciform Socket Boss (pinched wings flaring into barbed
        fleur-de-lis spear-tips `x=-52, +68`, 4 recessed triangular spandrel panels, ZERO central
        orb blob & ZERO tall throat webbing!).
      - Zone C: Unified sharp-arris 10-flute architectural column (`z=476..648`) + tight twin-beaded
        collars (`z=476, 552, 648`, `r=19.2`) + pointed Gothic V-cusp langet apron (`z=442..476`)!
      - Zone D: Slender hollow-ground halberd spearpoint (`base 14.8mm` -> pinched `10.0mm` neck)
        seated on crisp concave bolster collar (`z=648..658`)!
      - Zone E: Higher dorsal-arched crow-beak (`z=623 -> 526`, sharp step-tooth `-28,636 -> -36,623`,
        raised underside root `z=574` -> erases BLUE under-root excess!).
      - Zone F: Slender S-curve shaft (`rx=11.8..15.6`, `rail_radius=1.45`) + flush `22°`-slanted
        double-chevron mid-collar (`z=268, r=15.8`) + convex-face dorsal spine ribbing!
      - Zone G: Short dainty pommel drop cusp (`z=46..80` -> erases BLUE center triangle!),
        horizontal batwing spurs strictly below collar (`z=69..75` -> erases BLUE ear-horns!),
        wide-sweeping needle-tip pincer claws (`z=0.2`)!
    """
    # --- ZONE F: SLENDER S-CURVE SHAFT + SLANTED MID-COLLAR + CONVEX-FACE DORSAL RIBS ---
    z_h = np.linspace(68.0, 648.0, 96)
    cx_h = np.interp(z_h, [68, 114, 152, 190, 228, 266, 304, 342, 380, 418, 456, 494, 550, 648],
                     [+4.8, +2.4, -3.0, -6.6, -3.6, +1.2, +7.2, +12.6, +13.2, +9.6, +6.0, +4.8, +4.8, +4.8])
    rx_h = np.interp(z_h, [68, 114, 190, 266, 342, 418, 476, 560, 648],
                     [15.8, 13.4, 11.8, 12.6, 12.2, 13.2, 14.8, 15.6, 14.4])
    pts_shaft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    shaft_core = dg.sweep_3d_sculpted_arm(pts_shaft, rx_h, rx_h * 0.78, profile="forged_octagonal")

    # Delicate 1.45mm raised Gothic bronze border rails along ±X edges of lower & upper grip bays!
    shaft_parts: List[mf.Manifold] = [shaft_core]
    for za, zb in ((96.0, 250.0), (288.0, 444.0)):
        zm = np.linspace(za, zb, 36)
        cm = np.interp(zm, z_h, cx_h)
        rm = np.interp(zm, z_h, rx_h)
        for sx in (-1.0, +1.0):
            r_pts = np.column_stack([cm + sx * (rm + 0.55), np.zeros_like(zm), zm])
            shaft_parts.append(dg.sweep_3d_sculpted_arm(r_pts, 1.45, 2.2, profile="gothic_keel"))

    # Half-wrap segmented dorsal spine ribs hugging the CONVEX outer face of each S-curve (`7mm` pitch)!
    for za, zb, convex_sx in ((104.0, 244.0, -1.0), (294.0, 438.0, +1.0)):
        n_r = max(4, int((zb - za) / 7.2))
        for zr in np.linspace(za, zb, n_r):
            cx_r = float(np.interp(zr, z_h, cx_h))
            rx_r = float(np.interp(zr, z_h, rx_h))
            ry_r = rx_r * 0.78
            # Sweep 180-deg dorsal half-arc hugging the convex side cleanly (+1.45mm relief, zero warts on concave side!)
            th_a = np.linspace(-0.55 * math.pi, 0.55 * math.pi, 16)
            if convex_sx < 0:
                th_a = th_a + math.pi
            arc_pts = np.column_stack([
                cx_r + (rx_r + 0.65) * np.cos(th_a),
                (ry_r + 0.65) * np.sin(th_a),
                np.full_like(th_a, zr),
            ])
            shaft_parts.append(dg.sweep_3d_sculpted_arm(arc_pts, 1.85, 1.55, profile="gothic_keel"))

    # Flush 22°-slanted double-chevron mid-shaft bronze wrap collar (`z = 268, r = 15.8 mm` -> erases huge Q2 BLUE spike!)
    cx_268 = float(np.interp(268.0, z_h, cx_h))
    mid_col = dg.revolve_profile_rz(
        [(0.0, -11.5), (13.6, -11.5), (15.8, -8.0), (14.4, 0.0), (15.8, 8.0), (13.6, 11.5), (0.0, 11.5)],
        segs=48, scale_x=1.0, scale_y=0.84,
    ).rotate([0.0, 22.0, 0.0]).translate([cx_268, 0.0, 268.0])
    # Tight double-beaded bottom collar (`z = 86, r = 19.2`)
    bot_col = lego.build_beaded_collar_ring(float(np.interp(86.0, z_h, cx_h)), 86.0, rx=18.8, ry=15.6, half_h=5.5, n_beads=16, bead_r=1.6)
    shaft_parts.extend([mid_col, bot_col])

    # --- ZONE C: UNIFIED SHARP-ARRIS 10-FLUTE COLUMN + TIGHT TWIN-BEADED COLLARS + POINTED LANGET APRON ---
    fluted_col = lego.build_sharp_arris_fluted_barrel(
        z0=476.0, z1=648.0, rx=16.0, ry=15.2,
        cx_fn=lambda s: np.interp(476.0 + s * 172.0, z_h, cx_h),
        n_flutes=10, flute_depth_mm=2.1, waist_pinch=0.05, n_theta=192, n_z=44,
    )
    col_476 = lego.build_beaded_collar_ring(float(np.interp(476.0, z_h, cx_h)), 476.0, rx=19.2, ry=16.4, half_h=5.2, n_beads=18, bead_r=1.55)
    col_550 = lego.build_beaded_collar_ring(4.8, 550.0, rx=19.4, ry=17.4, half_h=5.0, n_beads=18, bead_r=1.55)
    col_648 = lego.build_beaded_collar_ring(4.8, 648.0, rx=18.8, ry=16.2, half_h=5.0, n_beads=18, bead_r=1.50)

    # Pointed Gothic bronze langet collar apron descending `z = 442..476` onto shaft w/ sharp V-cusp keels!
    cx_460 = float(np.interp(460.0, z_h, cx_h))
    langet_apron = dg.make_beveled_xz_cutter(
        [(cx_460 - 15.6, 476.0), (cx_460 + 15.6, 476.0), (cx_460 + 12.2, 460.0), (cx_460, 442.0), (cx_460 - 12.2, 460.0)],
        half_depth_y=15.2, bevel_out=-2.4, bevel_y=2.8,
    )
    langet_keel = dg.sweep_3d_sculpted_arm(
        np.array([[cx_460, 0.0, 476.0], [cx_460, 0.0, 458.0], [cx_460, 0.0, 441.5]]),
        np.array([3.2, 2.2, 0.7]), np.array([16.8, 15.8, 12.2]), profile="gothic_keel",
    )

    # --- ZONE G: GOTHIC CLAW POMMEL (SHORT Z=46 CUSP + HORIZONTAL BATWING SPURS + WIDE PINCER CLAWS!) ---
    claw_l = dg.sample_bezier_3d([4.8, 0.0, 78.0], [-30.0, 0.0, 72.0], [-56.0, 0.0, 40.0], [-13.0, 0.0, 0.3], 40)
    claw_r = dg.sample_bezier_3d([4.8, 0.0, 78.0], [40.0, 0.0, 72.0], [66.0, 0.0, 40.0], [23.0, 0.0, 0.3], 40)
    # Short dainty hanging Gothic drop cusp terminating cleanly at z = 46 (ERASES giant BLUE triangle!)
    pom_cusp = dg.revolve_profile_rz(
        [(0.0, 46.0), (0.6, 49.0), (5.2, 60.0), (12.0, 73.0), (15.6, 80.0), (0.0, 80.0)], segs=8
    ).translate([4.8, 0.0, 0.0])
    # Horizontal flared batwing shoulder spurs at z = 69..75 STRICTLY BELOW the z = 86 collar (ERASES BLUE ear-horns!)
    spur_l = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([-12.0, 0.0, 76.0], [-24.0, 0.0, 72.0], [-34.0, 0.0, 70.0], [-42.5, 0.0, 74.5], 16),
        np.linspace(5.4, 0.75, 16), np.linspace(5.0, 0.70, 16), profile="gothic_keel",
    )
    spur_r = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([22.0, 0.0, 76.0], [34.0, 0.0, 72.0], [44.0, 0.0, 70.0], [52.5, 0.0, 74.5], 16),
        np.linspace(5.4, 0.75, 16), np.linspace(5.0, 0.70, 16), profile="gothic_keel",
    )
    pom = dg.batch_union([
        pom_cusp, spur_l, spur_r,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(12.6, 0.65, 40), np.linspace(10.2, 0.60, 40), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(12.8, 0.65, 40), np.linspace(10.2, 0.60, 40), profile="gothic_keel"),
    ])

    # --- ZONE D: SLENDER HOLLOW-GROUND HALBERD SPEARHEAD (`z = 654..764`, PINCHED BASE NECK!) ---
    spear_zs = np.array([654.0, 667.0, 682.0, 704.0, 726.0, 746.0, 764.0])
    spear_hw = np.array([10.0, 14.8, 14.0, 11.4, 8.2, 4.8, 0.35])
    spear = dg.build_sculpted_blade(
        654.0, 110.0,
        lambda u: (
            4.8 - float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8 + float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8,
            10.8 * (1.0 - 0.80 * (u ** 0.92)),
            0.0, 0.0,
        ),
        section_kind="hollow_ground", n_steps=72, hollow_k=0.18,
    )
    spear_bolster = dg.revolve_profile_rz(
        [(0.0, 646.0), (17.2, 646.0), (11.2, 651.5), (10.6, 655.0), (15.4, 659.0), (12.8, 662.0), (0.0, 662.0)],
        segs=48, scale_x=1.0, scale_y=0.84,
    ).translate([4.8, 0.0, 0.0])

    # --- ZONE A: EXACT MULTI-SPAN CRESCENT BLADE w/ BARB-NOTCHES + INTEGRAL BEVEL + TIGHT KIDNEY CUTOUTS! ---
    z_bp = np.array([435, 444, 456, 474, 483, 488, 496, 513, 532, 551, 570, 589, 608, 627, 646, 665, 683, 691, 696, 706, 722, 738, 744], dtype=np.float64)
    x_out_bp = np.array([54, 72, 95, 114, 121.5, 125.5, 131, 140.5, 149, 154, 156.5, 157.8, 157.8, 153, 148.5, 140.5, 130, 124, 119.5, 111.5, 96, 70, 53], dtype=np.float64)
    # Sharp stepped Gothic inner barb-notches at z=483..488 (x: 77 -> 67) & z=691..696 (x: 68 -> 78)!
    x_in_bp = np.array([53.5, 58, 65, 74, 77.5, 68.0, 75.5, 73.0, 70.5, 58.0, 18.0, 18.0, 18.0, 58.0, 70.5, 73.0, 77.5, 68.0, 76.0, 72.5, 65.5, 56, 52.5], dtype=np.float64)
    z_dense = np.linspace(435.0, 744.0, 112)
    outer_c = np.column_stack([np.interp(z_dense, z_bp, x_out_bp), z_dense])
    inner_c = np.column_stack([np.interp(z_dense, z_bp, x_in_bp), z_dense])

    ts = np.linspace(0.0, 1.0, len(z_dense))
    t_in = 7.4 + 8.6 * np.exp(-(((ts - 0.50) / 0.22) ** 2))
    t_md = 6.2 + 5.8 * np.exp(-(((ts - 0.50) / 0.28) ** 2))
    # Integral hollow-ground stepped bevel baked straight into blade cross-section (ZERO stick-on b_rib wire!)
    blade_raw = lego.lego_radial_axe_blade(
        inner_c, outer_c, t_in, t_md, thick_edge=0.65, hollow_k=0.46, add_edge_fuller_step=True, pinch_guard=True
    )

    # EXACT Pixel-Matched Tight Gothic Kidney Cutouts (`z=527..576 & 600..653, x=83..117`, area ~820mm² each!)
    # Double-terrace forged chamfer rim around EVERY cutout + natural solid 24mm steel bridge between them!
    def _kidney_poly(z_lo: float, z_hi: float, x_in_k: float, x_out_k: float, bow_out: float, bow_in: float) -> List[Tuple[float, float]]:
        zs_o = np.linspace(z_lo, z_hi, 18)
        so = (zs_o - z_lo) / (z_hi - z_lo)
        # Outer crescent follows outer cutting arc; inner crescent bows slightly outward near tips (Gothic D/kidney!)
        xo = x_out_k + bow_out * np.sin(math.pi * so)
        xi = x_in_k + bow_in * (1.0 - np.sin(math.pi * so))
        # Taper cleanly to pointed Gothic cusps at z_lo & z_hi
        xo[0] = xi[0] = 0.5 * (x_in_k + x_out_k) - 4.0
        xo[-1] = xi[-1] = 0.5 * (x_in_k + x_out_k) - 4.0
        pts_up = [(float(x), float(z)) for x, z in zip(xo, zs_o)]
        pts_dn = [(float(x), float(z)) for x, z in zip(xi[-2:0:-1], zs_o[-2:0:-1])]
        return pts_up + pts_dn  # Strictly CCW in XZ!

    k_lo_poly = _kidney_poly(527.0, 576.0, x_in_k=83.0, x_out_k=111.5, bow_out=6.5, bow_in=7.0)
    k_hi_poly = _kidney_poly(600.0, 653.0, x_in_k=83.0, x_out_k=111.5, bow_out=6.5, bow_in=7.0)
    cuts_lo = lego.build_double_terrace_pierced_window(k_lo_poly, blade_half_y=11.0, terrace_expand_mm=3.6, terrace_depth_mm=2.2)
    cuts_hi = lego.build_double_terrace_pierced_window(k_hi_poly, blade_half_y=11.0, terrace_expand_mm=3.6, terrace_depth_mm=2.2)

    # Flush tapered Gothic medial spine blending the Baroque wing tip (x=66) across the natural solid bridge to x=132!
    bridge_spine = dg.sweep_3d_sculpted_arm(
        np.array([[22.0, 0.0, 588.5], [68.0, 0.0, 588.5], [108.0, 0.0, 588.5], [134.0, 0.0, 588.5]]),
        np.array([4.8, 3.6, 2.4, 0.9]), np.array([12.2, 10.0, 8.0, 4.2]), profile="gothic_keel",
    )

    # --- ZONE B: RAZOR-CRISP BAROQUE CRUCIFORM SOCKET BOSS (ZERO CENTRAL BLOB, ZERO THROAT WEBBING!) ---
    cx_s, cz_s, hy_s = 4.8, 589.0, 17.8
    # Pinched horizontal arms flaring into sharp barbed fleur-de-lis diamond spear-tips (x = -52 left, +68 right!)
    cruc_poly = [
        (cx_s, cz_s + 30.0), (cx_s - 13.0, cz_s + 16.0), (cx_s - 34.0, cz_s + 5.5),
        (cx_s - 40.0, cz_s + 12.0), (cx_s - 56.0, cz_s + 2.5),
        (cx_s - 40.0, cz_s - 7.5), (cx_s - 34.0, cz_s - 2.0), (cx_s - 13.0, cz_s - 16.0),
        (cx_s, cz_s - 30.0), (cx_s + 14.0, cz_s - 16.0), (cx_s + 44.0, cz_s - 5.5),
        (cx_s + 50.0, cz_s - 12.0), (cx_s + 68.0, cz_s),
        (cx_s + 50.0, cz_s + 12.0), (cx_s + 44.0, cz_s + 5.5), (cx_s + 14.0, cz_s + 16.0),
    ]
    cruc_plate = dg.make_beveled_xz_cutter(cruc_poly, half_depth_y=hy_s, bevel_out=-2.4, bevel_y=3.2)
    # 4 crisp triangular spandrel recess pockets + sharp intersecting cruciform gothic_keel spines!
    spandrel_cuts: List[mf.Manifold] = []
    for sx, sz in ((+1.0, +1.0), (+1.0, -1.0), (-1.0, +1.0), (-1.0, -1.0)):
        sp_poly = [(cx_s + sx * 4.5, cz_s + sz * 4.5), (cx_s + sx * 18.0, cz_s + sz * 4.5), (cx_s + sx * 4.5, cz_s + sz * 18.0)]
        if sx * sz < 0:
            sp_poly = sp_poly[::-1]
        sc = mf.Manifold.extrude(mf.CrossSection([sp_poly]), 4.5).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_s + 2.2, 0.0])
        spandrel_cuts.extend([sc, dg.mirror_y(sc)])
    cruc_carved = dg.batch_diff(cruc_plate, spandrel_cuts)
    # Intersecting horizontal & vertical raised Gothic keel spines (clean museum intersection, ZERO round orb!)
    spine_h = dg.sweep_3d_sculpted_arm(
        np.array([[cx_s - 57.0, 0.0, cz_s + 2.5], [cx_s, 0.0, cz_s], [cx_s + 69.0, 0.0, cz_s]]),
        np.array([1.2, 3.6, 1.2]), np.array([8.0, hy_s + 3.2, 7.6]), profile="gothic_keel",
    )
    spine_v = dg.sweep_3d_sculpted_arm(
        np.array([[cx_s, 0.0, cz_s - 31.5], [cx_s, 0.0, cz_s], [cx_s, 0.0, cz_s + 31.5]]),
        np.array([1.2, 3.6, 1.2]), np.array([15.2, hy_s + 3.2, 15.2]), profile="gothic_keel",
    )
    baroque_boss = dg.batch_union([cruc_carved, spine_h, spine_v])

    # --- ZONE E: HIGHER-ARCHED RAPTOR CROW-BEAK (SHARP DORSAL TOOTH + RAISED UNDERSIDE ROOT!) ---
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 626.0], [-10.0, 0.0, 626.0], [-20.0, 0.0, 631.0], [-28.0, 0.0, 636.5], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-28.0, 0.0, 636.5], [-31.0, 0.0, 629.0], [-34.0, 0.0, 624.5], [-37.0, 0.0, 623.5], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-37.0, 0.0, 623.5], [-82.0, 0.0, 623.0], [-126.0, 0.0, 594.0], [-152.0, 0.0, 526.0], 26)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 574.0], [-42.0, 0.0, 583.0], [-98.0, 0.0, 570.0], [-151.0, 0.0, 527.0], 38)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    back_beak = lego.lego_radial_axe_blade(
        beak_top[:nb], beak_bot[:nb],
        11.6 * (1.0 - 0.88 * tb) + 0.65, 9.2 * (1.0 - 0.86 * tb) + 0.60,
        thick_edge=0.65, hollow_k=0.44, add_edge_fuller_step=True, pinch_guard=True,
    )

    # POST-UNION VOID CUTTING LAW: subtract kidney windows AFTER unioning blade + bridge + baroque boss!
    head = dg.batch_diff(
        dg.batch_union([blade_raw, bridge_spine, baroque_boss, back_beak]),
        [*cuts_lo, *cuts_hi],
    )
    return dg.batch_union([
        pom, *shaft_parts, fluted_col, col_476, col_550, col_648, langet_apron, langet_keel, spear_bolster, spear, head
    ])


# ==============================================================================
# 3. A1_DWARVEN_BEARDED_AXE — V3_R1 MUSEUM OVERHAUL (8.1 -> 9.2+/10 | 94%+ IoU!)
# ==============================================================================
def build_a1_v3_r1() -> mf.Manifold:
    """
    Executes EVERY millimeter prescription from the A1 Forensic Museum Audit:
      1. Flat-front 3-tier stone-cut octagonal anvil pommel (22.5° rotated, wider upper
         octagonal shoulders filling RED corners, 1.5mm reveal step into discrete 8-sided
         bottom pyramid spike, tight flush neck collar -> ZERO BLUE flare!).
      2. Zero-noise taut helical shingle leather grip (`5.5` turns/section) + crisp analytical
         front/back X-stitches + SLIM flat-faced angular fretwork bands (`r <= 26.2mm` ->
         erases ALL 5 BLUE collar spikes!).
      3. Wider framed langet sleeve (`half_w=27.2mm`) + centered bottom dome rivet + true
         straight-bar 45° angular Dwarven diamond-weave inside recessed socket & langet +
         flanking 2-rivet chevron brackets + FLATTENED chamfered prism top cap (`Z=674..684`)!
      4. Exact multi-span re-splined bearded blade (`z=454..720`, matched Z-stations +
         `pinch_guard=True` -> ZERO horn-tip bevel pinch creases, fills lower beard RED &
         deepens upper throat BLUE!) + extended beveled chevron cheek plate (`x=20..124`)
         fully housing the pixel-exact diamond window (`cx=98.4, cz=627.3, hw=13.1, hh=11.9`)
         & proud 45° beveled diamond collar!
      5. Monolithic heavy chamfered-octagonal anvil poll (strips busy ribs & pasted boss!) +
         beefier 4-sided pyramidal rear spike extending cleanly to `x = -168.5 mm`!
    """
    # 1. Flat-Front 3-Tier Octagonal Anvil Pommel (`Z = 0..108`)
    # Flat-to-flat half-width target: 34.1 mm at Z=72 -> R = 34.1 / 0.9239 = 36.9 mm; 31.8 mm at Z=90 -> R = 34.4 mm!
    pom = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.6, 1.0), (27.5, 42.0),    # discrete sharp 8-sided bottom pyramid spike!
            (25.2, 44.5), (25.2, 46.5),              # crisp 1.5mm architectural horizontal reveal step!
            (36.9, 58.0), (36.9, 86.0),              # wide flat-faced octagonal anvil drum (fills RED upper shoulders!)
            (26.5, 98.0), (23.8, 102.0), (23.8, 114.0), (0.0, 114.0),  # slim flush transition neck!
        ],
        scale_x=1.0, scale_y=0.88,
    )

    # 2 & 3. ZERO-NOISE SHINGLE LEATHER GRIP + ANALYTICAL X-STITCHES + SLIM FLAT-FACED BANDS (`r <= 26.2mm`)!
    haft = dg.revolve_profile_rz(
        [(0.0, 104.0), (22.3, 104.0), (22.3, 678.0), (0.0, 678.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    gc_lo = dg.DaggerGripCarrier(122.0, 214.0, rx_mid=22.4, ry_mid=19.8, waist_pinch=0.0)
    gc_hi = dg.DaggerGripCarrier(236.0, 354.0, rx_mid=22.4, ry_mid=19.8, waist_pinch=0.0)
    grip_lo = lego.build_mirrored_shingle_leather_grip(
        gc_lo, n_wraps_per_half=5.0, shingle_step_mm=0.90, mirrored_halves=False,
        add_center_x_stitches=True, n_theta=200, n_z=120, z_margin_mm=0.8,
    )
    grip_hi = lego.build_mirrored_shingle_leather_grip(
        gc_hi, n_wraps_per_half=5.5, shingle_step_mm=0.90, mirrored_halves=False,
        add_center_x_stitches=True, n_theta=200, n_z=140, z_margin_mm=0.8,
    )

    # Sleek flat-walled 45°-chamfered bronze grip bands (`r_max = 25.4..26.2mm` -> ERASES ALL 5 BLUE SPIKES!)
    bands: List[mf.Manifold] = []
    for zb, rw, hh in ((117.0, 25.2, 13.0), (225.0, 26.0, 20.0), (364.0, 26.2, 20.0), (496.0, 25.6, 15.0)):
        b_ring = dg.revolve_profile_rz(
            [(0.0, -hh*0.5), (rw - 2.0, -hh*0.5), (rw, -hh*0.5 + 2.0), (rw, hh*0.5 - 2.0), (rw - 2.0, hh*0.5), (0.0, hh*0.5)],
            segs=48, scale_x=1.0, scale_y=0.89,
        ).translate([0.0, 0.0, zb])
        # Cut subtle crisp horizontal channel reveal near top & bottom edges of middle/top bands
        if hh >= 18.0:
            ch = dg.revolve_profile_rz([(rw - 1.2, -2.4), (rw + 2.0, -2.4), (rw + 2.0, 2.4), (rw - 1.2, 2.4)], segs=48, scale_x=1.0, scale_y=0.89).translate([0.0, 0.0, zb])
            b_ring = dg.batch_diff(b_ring, [ch])
        bands.append(b_ring)

    # 4 & 5. WIDER FRAMED LANGET SLEEVE (`x = ±27.2`) + TRUE 45° ANGULAR DWARVEN KNOTWORK SOCKET + FLATTENED TOP CAP!
    langet_raw = dg.make_beveled_xz_cutter(
        [(-27.2, 504.0), (27.2, 504.0), (27.2, 574.0), (-27.2, 574.0)],
        half_depth_y=24.8, bevel_out=-2.4, bevel_y=2.8,
    )
    l_rec = mf.Manifold.cube([39.0, 6.0, 50.0], center=True).translate([0.0, 24.8, 540.0])
    langet = dg.batch_diff(langet_raw, [l_rec, dg.mirror_y(l_rec)])

    # Rectangular chamfered eye socket block (`Z = 574..674`) + FLATTENED low-profile chamfered top cap (`Z = 674..684`)!
    sock_raw = dg.make_beveled_xz_cutter(
        [(-31.0, 574.0), (31.0, 574.0), (31.0, 674.0), (-31.0, 674.0)],
        half_depth_y=28.0, bevel_out=-3.0, bevel_y=3.4,
    )
    s_rec = mf.Manifold.cube([38.0, 6.6, 80.0], center=True).translate([0.0, 28.0, 624.0])
    socket = dg.batch_diff(sock_raw, [s_rec, dg.mirror_y(s_rec)])

    # Flattened chamfered octagonal top cap terminating sharply at Z = 684 (ERASES BLUE crown dome!)
    top_cap = _make_oct_prism_flat_front(
        [(0.0, 671.0), (28.5, 671.0), (28.5, 674.0), (31.5, 675.5), (31.5, 680.5), (27.0, 684.5), (0.0, 684.5)],
        scale_x=1.0, scale_y=0.90,
    )

    # Straight-Bar 45° Angular Dwarven Interlocking Fretwork + Centered Bottom Langet Rivet + Flanking 2-Rivet Brackets!
    ornaments: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        # 3 stacked angular Dwarven diamond-weave cells on eye socket (`Z = 584..664`)
        ornaments.append(
            lego.build_angular_dwarven_fretwork_panel(
                -18.5, 18.5, 584.0, 664.0, y_floor=25.8, sy=sy,
                n_cells=3, bar_w=3.2, bar_h=2.8, over_step_mm=0.95, orientation="vertical", add_frame=True,
            )
        )
        # 1 bold angular Dwarven diamond-weave cell inside wider langet sleeve (`Z = 516..564`)
        ornaments.append(
            lego.build_angular_dwarven_fretwork_panel(
                -19.0, 19.0, 516.0, 564.0, y_floor=22.8, sy=sy,
                n_cells=1, bar_w=3.2, bar_h=2.6, over_step_mm=0.90, orientation="vertical", add_frame=True,
            )
        )
        # Centered bottom dome rivet on bottom horizontal langet rail (`x=0, z=509.5`)
        ornaments.append(
            dg.revolve_profile_rz([(0.0, -1.5), (2.5, -1.5), (2.5, 0.8), (1.8, 2.2), (0.0, 2.8)], segs=12)
            .rotate([90.0 * (-sy), 0.0, 0.0]).translate([0.0, sy * 24.5, 509.5])
        )
        # Symmetrical flanking chevron buttress brackets w/ 2 dome rivets each (`x = ±26`, `z = 594 & 656`)!
        for sx in (-1.0, +1.0):
            for zr in (594.0, 656.0):
                ornaments.append(
                    dg.revolve_profile_rz([(0.0, -1.5), (2.4, -1.5), (2.4, 0.8), (1.6, 2.1), (0.0, 2.6)], segs=12)
                    .rotate([90.0 * (-sy), 0.0, 0.0]).translate([sx * 25.5, sy * 27.6, zr])
                )

    # 6 & 7. EXACT MULTI-SPAN RE-SPLINED BEARDED BLADE (MATCHED Z-STATIONS -> ZERO HORN-TIP PINCH!)
    # Strictly matched Z-stations from pixel-exact multi-span extraction (`z = 454..720`)!
    z_a1 = np.array([454, 464, 473, 492, 511, 530, 549, 568, 587, 606, 625, 644, 663, 682, 701, 714, 720], dtype=np.float64)
    x_in_a1 = np.array([103.5, 102.0, 98.5, 88.5, 84.2, 95.5, 99.0, 93.3, 73.5, 22.0, 22.0, 22.0, 22.0, 102.0, 129.5, 141.5, 147.0], dtype=np.float64)
    x_out_a1 = np.array([109.2, 118.0, 125.5, 140.0, 149.2, 158.2, 164.0, 169.5, 173.0, 175.2, 175.2, 174.0, 170.6, 166.0, 160.4, 156.5, 153.6], dtype=np.float64)
    zd = np.linspace(454.0, 720.0, 116)
    in_c = np.column_stack([np.interp(zd, z_a1, x_in_a1), zd])
    out_c = np.column_stack([np.interp(zd, z_a1, x_out_a1), zd])
    ts = np.linspace(0.0, 1.0, len(zd))
    t_in = 8.4 + 10.2 * np.exp(-(((ts - 0.62) / 0.24) ** 2))
    t_md = 6.8 + 6.8 * np.exp(-(((ts - 0.62) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        in_c, out_c, t_in, t_md, thick_edge=0.75, hollow_k=0.38, add_edge_fuller_step=True, pinch_guard=True
    )

    # EXTENDED BEVELED CHEEK PLATE (`x = 20..126` -> ENTIRE diamond + proud 45° bezel sit comfortably INSIDE cheek!)
    cheek_poly = [(20.0, 586.0), (104.0, 578.0), (128.0, 627.3), (104.0, 676.0), (20.0, 668.0)]
    cheek_raw = dg.make_beveled_xz_cutter(cheek_poly, half_depth_y=18.2, bevel_out=-4.4, bevel_y=4.8)
    # Recessed dark inner cheek field framed by a crisp 3.5mm outer raised perimeter border!
    cheek_in_poly = [(30.0, 596.0), (98.0, 590.0), (116.0, 627.3), (98.0, 664.0), (30.0, 658.0)]
    ch_rec = mf.Manifold.extrude(mf.CrossSection([cheek_in_poly]), 4.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 19.6, 0.0])
    cheek_plate = dg.batch_diff(cheek_raw, [ch_rec, dg.mirror_y(ch_rec)])

    # Pixel-Exact Diamond Window (`cx=98.4, cz=627.3, hw=13.1, hh=11.9`) + Broad Proud 45°-Chamfered Diamond Bezel!
    xc_d, zc_d = 98.4, 627.3
    d_bez = [(xc_d, zc_d - 20.5), (xc_d + 22.0, zc_d), (xc_d, zc_d + 20.5), (xc_d - 22.0, zc_d)]
    d_in = [(xc_d, zc_d - 11.9), (xc_d + 13.1, zc_d), (xc_d, zc_d + 11.9), (xc_d - 13.1, zc_d)]
    d_bezel = dg.make_beveled_xz_cutter(d_bez, half_depth_y=20.2, bevel_out=-3.2, bevel_y=3.6)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=46.0, bevel_out=2.6, bevel_y=3.4)
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, d_bezel]), [d_cut])

    # 8. MONOLITHIC HEAVY CHAMFERED-OCTAGONAL ANVIL POLL + BEEFIER 4-SIDED PYRAMIDAL SPIKE (`x = -168.5`)!
    # Clean stout chamfered neck (`x = -24..-60, z = 594..662`, lower edge dropped -1.5mm to fill RED!)
    poll_neck = dg.make_beveled_xz_cutter(
        [(-62.0, 596.0), (-22.0, 596.0), (-22.0, 662.0), (-62.0, 662.0)],
        half_depth_y=24.2, bevel_out=-4.0, bevel_y=4.4,
    )
    # Monolithic heavy anvil block (`x = -58..-103, z = 588..668`) w/ bold 45° upper/lower corner chamfers (erases BLUE corner!)
    anvil_poly = [
        (-95.0, 587.0), (-62.0, 587.0), (-57.0, 595.0), (-57.0, 660.0),
        (-62.0, 667.0), (-93.0, 667.0), (-104.0, 654.0), (-104.0, 598.0),
    ]
    anvil_block = dg.make_beveled_xz_cutter(anvil_poly, half_depth_y=28.8, bevel_out=-5.6, bevel_y=6.0)
    # Stepped anvil collar face seating the beefier 4-sided pyramidal rear armor-piercing spike (`x = -102..-168.5`)!
    anvil_col = dg.make_beveled_xz_cutter(
        [(-109.0, 602.0), (-99.0, 602.0), (-99.0, 654.0), (-109.0, 654.0)],
        half_depth_y=23.5, bevel_out=-2.8, bevel_y=3.2,
    )
    # Beefier 4-sided pyramid spike matching exact blueprint `xL = -139.9 (612), -168.3 (630), -133.1 (648)`!
    sp_base = np.array([
        [-106.0, -21.5, 602.0],
        [-106.0, +21.5, 602.0],
        [-106.0, +21.5, 654.0],
        [-106.0, -21.5, 654.0],
    ])
    sp_mid = np.array([
        [-137.0, -11.5, 613.5],
        [-137.0, +11.5, 613.5],
        [-137.0, +11.5, 645.0],
        [-137.0, -11.5, 645.0],
    ])
    sp_tip = np.array([
        [-168.5, -0.5, 629.5],
        [-168.5, +0.5, 629.5],
        [-168.5, +0.5, 630.5],
        [-168.5, -0.5, 630.5],
    ])
    rear_spike = dg.loft_rings_manifold([sp_base, sp_mid, sp_tip], cap_ends=True, name="a1_rear_spike")
    poll = dg.batch_union([poll_neck, anvil_block, anvil_col, rear_spike])

    return dg.batch_union([pom, haft, grip_lo, grip_hi, *bands, langet, socket, top_cap, *ornaments, blade, poll])


# ==============================================================================
# ROUND 2 — SYNTHESIS & SURGICAL MUSEUM UPGRADES (`V3_R2` -> PUSHING PAST 9.0!)
# ==============================================================================
def build_s2_v3_r2() -> mf.Manifold:
    """
    S2_Dwarven_Runic_Greatsword V3_R2 — Synthesizes V3_R1's +1.3 PartMacro Sweep WITH V2's Heavy
    Hammerhead Massing & Cures ALL 3 V3_R1 Defects Named by Both Blind Judges:
      1. Taut analytical CRISS-CROSS (X-weave) overlapping leather straps on an uninterrupted grip
         (ZERO phantom mid-grip rings, ZERO lumpy boolean ridges!) + crisp top/bottom collars.
      2. TRUE 3-strand continuous over-under chased Dwarven braid (`n_strands=3, sin(2*th)` ->
         CURES diagonal louver slats!) inside deep stepped crossguard pockets.
      3. Heavy TRUNCATED FACETED HAMMERHEAD ENDCAP BLOCKS (`x=±120..±160`, trimmed vertical height
         `±27.5mm` -> ZERO pointy pyramid spikes, ZERO vertical blue bloat!).
      4. Sharp multi-tier flat-front octagonal central hub w/ SUNKEN INNER DIAMOND FACET relief!
      5. Keeps V3_R1's crisp straight-line 3-peak Dwarven M-gable ricasso + flat-front stone-cut
         octagonal pommel + razor-flat 3-plane forged blade w/ ball-end fuller to Z=908 (89%)!
    """
    # 1. Crisp Flat-Front Stone-Cut 8-Sided Gem Pommel (`Z = 0..108`) w/ Razor Planar Facets
    pom_core = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.8, 0.8), (22.5, 17.5), (43.8, 35.0),
            (43.8, 58.0), (26.8, 82.0), (24.5, 92.0), (24.5, 108.0), (0.0, 108.0),
        ],
        scale_x=1.0, scale_y=0.80,
    )
    # Recessed sharp octagonal pocket + crisp recessed diamond facet on flat ±Y pommel faces!
    pom_recess = mf.Manifold.cylinder(5.5, 18.0, 14.8, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, 34.5, 46.5])
    pom_gem = dg.make_beveled_xz_cutter(
        [(0.0, 34.5), (12.0, 46.5), (0.0, 58.5), (-12.0, 46.5)], half_depth_y=36.0, bevel_out=-3.2, bevel_y=3.8
    )
    pom = dg.batch_union([dg.batch_diff(pom_core, [pom_recess, dg.mirror_y(pom_recess)]), pom_gem])

    col_bot = dg.revolve_profile_rz(
        [
            (0.0, 88.0), (24.2, 88.0), (27.6, 91.5), (27.6, 95.5), (25.6, 98.0),
            (27.2, 101.0), (27.2, 105.5), (25.4, 108.5), (0.0, 108.5),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    # 2. UNINTERRUPTED TAUT ANALYTICAL CRISS-CROSS (X-WEAVE) LEATHER GRIP (ZERO MID-RINGS, ZERO LUMPS!)
    haft = dg.revolve_profile_rz(
        [(0.0, 96.0), (24.5, 96.0), (24.5, 336.0), (0.0, 336.0)],
        segs=64, scale_x=1.0, scale_y=0.84,
    )
    gc = dg.DaggerGripCarrier(
        106.0, 294.0, rx_mid=25.4, ry_mid=21.2, waist_pinch=0.0,
        rx_fn=lambda s: 25.0 + 0.7 * np.sin(np.pi * s) + 1.4 * np.maximum(0.0, (s - 0.80) / 0.20),
        ry_fn=lambda s: 21.0 + 0.6 * np.sin(np.pi * s) + 1.1 * np.maximum(0.0, (s - 0.80) / 0.20),
    )
    grip_leather = lego.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=4.5, groove_depth_mm=1.35, strap_crown_mm=0.25,
        stitch_depth_mm=0.32, n_theta=220, n_z=180, z_margin_mm=1.0,
    )
    col_top = dg.revolve_profile_rz(
        [
            (0.0, 286.0), (25.6, 286.0), (28.6, 289.0), (28.6, 294.0), (26.6, 296.5),
            (31.4, 300.5), (32.2, 309.5), (29.8, 316.0), (0.0, 316.0),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    # 3. DEAD-LEVEL HORIZONTAL CROSSGUARD + TRUE 3-STRAND CHASED DWARVEN BRAID + HEAVY TRUNCATED HAMMERHEAD CAPS!
    zc_g = 342.0
    hh_arm = 23.5
    hy_g = 21.5
    arm_rect = [(-126.0, zc_g - hh_arm), (126.0, zc_g - hh_arm), (126.0, zc_g + hh_arm), (-126.0, zc_g + hh_arm)]
    guard_beam_raw = dg.make_beveled_xz_cutter(arm_rect, half_depth_y=hy_g, bevel_out=-2.4, bevel_y=2.8)

    rec_cuts: List[mf.Manifold] = []
    weave_parts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        x_in, x_out = (38.0, 118.0) if sx > 0 else (-118.0, -38.0)
        pcut = mf.Manifold.cube([x_out - x_in, 8.8, (hh_arm - 5.2) * 2.0], center=True).translate([0.5 * (x_in + x_out), hy_g, zc_g])
        rec_cuts.extend([pcut, dg.mirror_y(pcut)])
        # TRUE 3-STRAND ALTERNATING OVER-UNDER CHASED CELTIC/DWARVEN BRAID (ZERO DIAGONAL LOUVERS!)
        for sy in (+1.0, -1.0):
            weave_parts.append(
                lego.build_chiseled_dwarven_plait_panel(
                    x_in + 1.5, x_out - 1.5, z_center=zc_g, half_h=hh_arm - 6.6,
                    y_base=hy_g - 1.8, sy=sy, n_strands=3, n_cycles=2.25,
                    weave_amp_mm=1.65, ribbon_w=3.2, ribbon_thk=2.5,
                    profile="double_grooved", orientation="horizontal", add_frame_and_rivets=True,
                )
            )
    guard_beam = dg.batch_diff(guard_beam_raw, rec_cuts)

    # HEAVY TRUNCATED FACETED HAMMERHEAD BLOCK ENDCAPS (`x = ±118..±160`, flat-ended beveled anvil tips, trimmed `±27.5mm` height!)
    ec_col_r = dg.make_beveled_xz_cutter(
        [(118.0, zc_g - 27.5), (130.0, zc_g - 27.5), (130.0, zc_g + 27.5), (118.0, zc_g + 27.5)],
        half_depth_y=hy_g + 4.4, bevel_out=-2.6, bevel_y=3.2,
    )
    ec_head_r = dg.make_beveled_xz_cutter(
        [
            (128.0, zc_g - 26.5), (150.0, zc_g - 24.5), (160.2, zc_g - 16.0),
            (160.2, zc_g + 16.0), (150.0, zc_g + 24.5), (128.0, zc_g + 26.5),
        ],
        half_depth_y=hy_g + 3.6, bevel_out=-4.2, bevel_y=4.8,
    )
    # Recessed endcap side-panel bezel for rich macro detail!
    ec_rec_r = mf.Manifold.extrude(
        mf.CrossSection([[(134.0, zc_g - 13.0), (149.0, zc_g - 11.0), (149.0, zc_g + 11.0), (134.0, zc_g + 13.0)]]), 4.0
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 4.8, 0.0])
    ec_head_r = dg.batch_diff(ec_head_r, [ec_rec_r, dg.mirror_y(ec_rec_r)])

    # COMMANDING FLAT-FRONT OCTAGONAL HUB + RECESSED OCTAGONAL FRAME + SUNKEN INNER DIAMOND FACET BOSS!
    hub_r_oct = 36.8
    oct_pts = [(hub_r_oct * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + hub_r_oct * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    hub_body = dg.make_beveled_xz_cutter(oct_pts, half_depth_y=hy_g + 5.6, bevel_out=-3.4, bevel_y=3.8)
    hub_rec = mf.Manifold.cylinder(6.2, 27.6, 24.4, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 8.6, zc_g])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    # Multi-tier flat-faceted octagonal boss with CRISP SUNKEN INNER DIAMOND FACET (zero plain sphere!)
    hub_boss_outer = dg.make_beveled_xz_cutter(
        [(23.5 * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + 23.5 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)],
        half_depth_y=hy_g + 10.6, bevel_out=-5.6, bevel_y=6.2,
    )
    hub_dia_cut = dg.make_beveled_xz_cutter(
        [(0.0, zc_g - 11.5), (9.5, zc_g), (0.0, zc_g + 11.5), (-9.5, zc_g)],
        half_depth_y=4.2, bevel_out=1.8, bevel_y=2.0,
    ).translate([0.0, hy_g + 11.2, 0.0])
    hub_boss = dg.batch_diff(hub_boss_outer, [hub_dia_cut, dg.mirror_y(hub_dia_cut)])

    guard = dg.batch_union([
        guard_beam, *weave_parts,
        ec_col_r, dg.mirror_x(ec_col_r), ec_head_r, dg.mirror_x(ec_head_r),
        hub_shell, hub_boss,
    ])

    # 4. CRISP STRAIGHT-LINE 3-PEAK DWARVEN M-GABLE RICASSO + PIXEL-EXACT DIAMOND!
    ric_base_poly = [
        (-52.5, 366.0), (52.5, 366.0), (52.5, 466.0), (27.5, 453.0),
        (0.0, 502.0), (-27.5, 453.0), (-52.5, 466.0),
    ]
    ric_plate = dg.make_beveled_xz_cutter(ric_base_poly, half_depth_y=16.2, bevel_out=-3.4, bevel_y=3.6)
    ric_pillar_r = dg.make_beveled_xz_cutter(
        [(36.5, 366.0), (53.2, 366.0), (53.2, 468.0), (36.5, 458.5)],
        half_depth_y=19.8, bevel_out=-2.8, bevel_y=3.2,
    )
    gable_r = dg.make_beveled_xz_cutter(
        [(23.5, 450.0), (38.0, 457.5), (0.0, 505.0), (0.0, 492.0)],
        half_depth_y=19.6, bevel_out=-2.2, bevel_y=2.6,
    )
    side_pkt_r = mf.Manifold.extrude(
        mf.CrossSection([[(21.0, 392.0), (34.0, 392.0), (34.0, 444.0), (23.0, 434.0)]]), 6.0
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 18.2, 0.0])
    low_pkt = mf.Manifold.extrude(
        mf.CrossSection([[(-16.0, 382.0), (16.0, 382.0), (0.0, 408.0)]]), 6.0
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 18.2, 0.0])
    ric_carved = dg.batch_diff(
        dg.batch_union([ric_plate, ric_pillar_r, dg.mirror_x(ric_pillar_r), gable_r, dg.mirror_x(gable_r)]),
        [side_pkt_r, dg.mirror_y(side_pkt_r), dg.mirror_x(side_pkt_r), dg.mirror_y(dg.mirror_x(side_pkt_r)), low_pkt, dg.mirror_y(low_pkt)],
    )
    cz_d = 443.1
    d_out = [(0.0, cz_d - 22.8), (18.2, cz_d), (0.0, cz_d + 22.8), (-18.2, cz_d)]
    d_in = [(0.0, cz_d - 13.0), (9.7, cz_d), (0.0, cz_d + 13.0), (-9.7, cz_d)]
    d_frame = dg.make_beveled_xz_cutter(d_out, half_depth_y=20.2, bevel_out=-2.8, bevel_y=3.2)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=46.0, bevel_out=2.6, bevel_y=3.4)

    # 5. RAZOR-FLAT 3-PLANE FORGED BLADE + BALL-END U-FULLER TO Z=908 + CRISP 54° TIP!
    z_bl0, bl_len = 368.0, 652.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        if z < 484.0:
            w = 44.6
        elif z < 918.0:
            tb = (z - 484.0) / (918.0 - 484.0)
            w = 44.6 * (1.0 - tb) + 41.2 * tb
        else:
            t_tip = min(1.0, (z - 918.0) / 102.0)
            w = 41.2 * ((1.0 - t_tip) ** 0.92) + 0.7 * t_tip
        w = max(0.7, w)
        ht = 14.6 * (1.0 - 0.56 * (u ** 1.05))
        return -w, +w, 0.0, ht, 0.0, 0.0

    blade_raw = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hex_fuller", n_steps=200, edge_half_t=0.65)
    ful_rings_pos: List[np.ndarray] = []
    n_fz = 64
    z_f0, z_f1 = 498.0, 908.0
    for i in range(n_fz):
        sf = i / (n_fz - 1)
        z = z_f0 + sf * (z_f1 - z_f0)
        if z > z_f1 - 14.0:
            ang = math.acos(min(1.0, (z - (z_f1 - 14.0)) / 14.0))
            end_s = max(0.08, math.sin(ang))
        elif z < z_f0 + 8.0:
            end_s = max(0.25, (z - z_f0) / 8.0)
        else:
            end_s = 1.0
        hw_f = (11.6 - 0.8 * sf) * end_s
        u_bl = (z - z_bl0) / bl_len
        ht_z = 14.6 * (1.0 - 0.56 * (u_bl ** 1.05))
        y_bot = max(3.6, ht_z - 3.6 * (0.35 + 0.65 * end_s))
        y_top = ht_z + 6.0
        th_u = np.linspace(0.0, math.pi, 9)
        xs_u = hw_f * np.cos(th_u)
        ys_u = y_bot + (ht_z - y_bot) * (1.0 - np.sin(th_u) ** 0.72)
        ring = np.vstack([
            np.column_stack([xs_u, ys_u, np.full_like(xs_u, z)]),
            np.array([[-hw_f * 1.12, y_top, z], [+hw_f * 1.12, y_top, z]]),
        ])
        ful_rings_pos.append(ring)
    fuller_cut_pos = dg.loft_rings_manifold(ful_rings_pos, cap_ends=True, name="fuller_ballend_cut")

    tip_sp_pts = np.column_stack([np.zeros(24), np.zeros(24), np.linspace(906.0, 1019.0, 24)])
    ts_tp = np.linspace(0.0, 1.0, 24)
    tip_spine = dg.sweep_3d_sculpted_arm(
        tip_sp_pts, 4.5 * (1.0 - 0.85 * ts_tp) + 0.35, (8.6 * (1.0 - 0.78 * ts_tp) + 0.5), profile="gothic_keel"
    )
    blade_carved = dg.batch_diff(
        dg.batch_union([blade_raw, tip_spine, ric_carved, d_frame]),
        [fuller_cut_pos, dg.mirror_y(fuller_cut_pos), d_cut],
    )
    return dg.batch_union([pom, col_bot, haft, grip_leather, col_top, guard, blade_carved])


def build_a2_v3_r2() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V3_R2 — Pushing Our V3_R1 (+1.8 Landslide over 8.4 Champ!) Past 9.0+!
    Directly executes ALL 6 micro-fixes named by V3_R1 Full & PartMacro Blind Judges:
      1. C²-SMOOTH OUTER CRESCENT EDGE (CubicSpline -> ZERO outer jagged notches!) + razor-crisp
         forged primary edge bevel (`hollow_k=0.54`, clean continuous bevel sweep!) + slightly
         expanded airy Gothic kidney cutouts (`z=522..578 & 598..656, x=81..119`) w/ SAFE inset
         forged bevel terrace (`terrace_expand=2.4`, NEVER grazes outer edge!) + slender central bridge!
      2. SCULPTED BAROQUE RADIATING FILIGREE RELIEF on the cruciform boss: flowing curved Baroque
         scroll ribs, acanthus cheek tendrils & raised rim moldings flowing seamlessly from the
         10-flute column onto the blade bridge & crow-beak (replaces stamped star look!).
      3. TRUE CRISP 4-FACETED DIAMOND SPEARHEAD w/ sharp dorsal keel & hollow-ground faces +
         stepped dorsal bevel/fuller at the root of the crow-beak!
      4. Flared upward-swept Gothic shoulder horns framing the claw pommel collar!
    """
    from scipy.interpolate import CubicSpline

    # --- SLENDER S-CURVE SHAFT + CONVEX-FACE SEGMENTED DORSAL RIBS + SLANTED MID-COLLAR ---
    z_h = np.linspace(68.0, 648.0, 96)
    cx_h = np.interp(z_h, [68, 114, 152, 190, 228, 266, 304, 342, 380, 418, 456, 494, 550, 648],
                     [+4.8, +2.4, -3.0, -6.6, -3.6, +1.2, +7.2, +12.6, +13.2, +9.6, +6.0, +4.8, +4.8, +4.8])
    rx_h = np.interp(z_h, [68, 114, 190, 266, 342, 418, 476, 560, 648],
                     [15.8, 13.4, 11.8, 12.6, 12.2, 13.2, 14.8, 15.6, 14.4])
    pts_shaft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    shaft_core = dg.sweep_3d_sculpted_arm(pts_shaft, rx_h, rx_h * 0.78, profile="forged_octagonal")

    shaft_parts: List[mf.Manifold] = [shaft_core]
    for za, zb in ((96.0, 250.0), (288.0, 444.0)):
        zm = np.linspace(za, zb, 36)
        cm = np.interp(zm, z_h, cx_h)
        rm = np.interp(zm, z_h, rx_h)
        for sx in (-1.0, +1.0):
            r_pts = np.column_stack([cm + sx * (rm + 0.55), np.zeros_like(zm), zm])
            shaft_parts.append(dg.sweep_3d_sculpted_arm(r_pts, 1.45, 2.2, profile="gothic_keel"))

    for za, zb, convex_sx in ((104.0, 244.0, -1.0), (294.0, 438.0, +1.0)):
        n_r = max(4, int((zb - za) / 7.2))
        for zr in np.linspace(za, zb, n_r):
            cx_r = float(np.interp(zr, z_h, cx_h))
            rx_r = float(np.interp(zr, z_h, rx_h))
            ry_r = rx_r * 0.78
            th_a = np.linspace(-0.55 * math.pi, 0.55 * math.pi, 16)
            if convex_sx < 0:
                th_a = th_a + math.pi
            arc_pts = np.column_stack([
                cx_r + (rx_r + 0.65) * np.cos(th_a),
                (ry_r + 0.65) * np.sin(th_a),
                np.full_like(th_a, zr),
            ])
            shaft_parts.append(dg.sweep_3d_sculpted_arm(arc_pts, 1.85, 1.55, profile="gothic_keel"))

    cx_268 = float(np.interp(268.0, z_h, cx_h))
    mid_col = dg.revolve_profile_rz(
        [(0.0, -11.5), (13.6, -11.5), (15.8, -8.0), (14.4, 0.0), (15.8, 8.0), (13.6, 11.5), (0.0, 11.5)],
        segs=48, scale_x=1.0, scale_y=0.84,
    ).rotate([0.0, 22.0, 0.0]).translate([cx_268, 0.0, 268.0])
    bot_col = lego.build_beaded_collar_ring(float(np.interp(86.0, z_h, cx_h)), 86.0, rx=18.8, ry=15.6, half_h=5.5, n_beads=16, bead_r=1.6)
    shaft_parts.extend([mid_col, bot_col])

    # --- UNIFIED SHARP-ARRIS 10-FLUTE COLUMN + CRISP LAYERED COLLAR TRANSITIONS + POINTED LANGET ---
    fluted_col = lego.build_sharp_arris_fluted_barrel(
        z0=476.0, z1=648.0, rx=16.0, ry=15.2,
        cx_fn=lambda s: np.interp(476.0 + s * 172.0, z_h, cx_h),
        n_flutes=10, flute_depth_mm=2.25, waist_pinch=0.05, n_theta=192, n_z=44,
    )
    col_476 = lego.build_beaded_collar_ring(float(np.interp(476.0, z_h, cx_h)), 476.0, rx=19.4, ry=16.6, half_h=5.4, n_beads=18, bead_r=1.6)
    col_546 = lego.build_beaded_collar_ring(4.8, 546.0, rx=19.6, ry=17.6, half_h=5.2, n_beads=18, bead_r=1.6)
    col_638 = lego.build_beaded_collar_ring(4.8, 638.0, rx=19.2, ry=16.8, half_h=4.6, n_beads=18, bead_r=1.5)
    col_650 = lego.build_beaded_collar_ring(4.8, 650.0, rx=18.4, ry=15.8, half_h=4.2, n_beads=16, bead_r=1.4)
    cx_460 = float(np.interp(460.0, z_h, cx_h))
    langet_apron = dg.make_beveled_xz_cutter(
        [(cx_460 - 15.6, 476.0), (cx_460 + 15.6, 476.0), (cx_460 + 12.2, 460.0), (cx_460, 442.0), (cx_460 - 12.2, 460.0)],
        half_depth_y=15.2, bevel_out=-2.4, bevel_y=2.8,
    )
    langet_keel = dg.sweep_3d_sculpted_arm(
        np.array([[cx_460, 0.0, 476.0], [cx_460, 0.0, 458.0], [cx_460, 0.0, 441.5]]),
        np.array([3.2, 2.2, 0.7]), np.array([16.8, 15.8, 12.2]), profile="gothic_keel",
    )

    # --- CLAW POMMEL w/ FLARED UPWARD-SWEPT GOTHIC SHOULDER HORNS + SHORT Z=46 CUSP! ---
    claw_l = dg.sample_bezier_3d([4.8, 0.0, 78.0], [-30.0, 0.0, 72.0], [-56.0, 0.0, 40.0], [-13.0, 0.0, 0.3], 40)
    claw_r = dg.sample_bezier_3d([4.8, 0.0, 78.0], [40.0, 0.0, 72.0], [66.0, 0.0, 40.0], [23.0, 0.0, 0.3], 40)
    pom_cusp = dg.revolve_profile_rz(
        [(0.0, 46.0), (0.6, 49.0), (5.2, 60.0), (12.0, 73.0), (15.6, 80.0), (0.0, 80.0)], segs=8
    ).translate([4.8, 0.0, 0.0])
    # Graceful outward-and-upward flared Gothic shoulder horns flanking the collar (`z=74 -> 88`)!
    horn_l = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([-11.0, 0.0, 77.0], [-24.0, 0.0, 74.0], [-36.0, 0.0, 78.0], [-43.5, 0.0, 88.5], 18),
        np.linspace(5.6, 0.70, 18), np.linspace(5.2, 0.65, 18), profile="gothic_keel",
    )
    horn_r = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([21.0, 0.0, 77.0], [34.0, 0.0, 74.0], [46.0, 0.0, 78.0], [53.5, 0.0, 88.5], 18),
        np.linspace(5.6, 0.70, 18), np.linspace(5.2, 0.65, 18), profile="gothic_keel",
    )
    pom = dg.batch_union([
        pom_cusp, horn_l, horn_r,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(12.6, 0.65, 40), np.linspace(10.2, 0.60, 40), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(12.8, 0.65, 40), np.linspace(10.2, 0.60, 40), profile="gothic_keel"),
    ])

    # --- TRUE CRISP 4-FACETED DIAMOND SPEARHEAD w/ HOLLOW-GROUND CHEEKS & SHARP DORSAL RIDGE! ---
    spear_zs = np.array([654.0, 667.0, 682.0, 704.0, 726.0, 746.0, 764.0])
    spear_hw = np.array([10.0, 14.8, 14.0, 11.4, 8.2, 4.8, 0.35])
    spear = dg.build_sculpted_blade(
        654.0, 110.0,
        lambda u: (
            4.8 - float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8 + float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8,
            11.4 * (1.0 - 0.80 * (u ** 0.92)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=80, edge_half_t=0.55,
    )
    # Sharp central diamond medial keel ridge accentuating all 4 hollow-faceted planes!
    sp_ridge = dg.sweep_3d_sculpted_arm(
        np.column_stack([np.full(24, 4.8), np.zeros(24), np.linspace(658.0, 762.0, 24)]),
        np.linspace(2.6, 0.35, 24), np.linspace(11.8, 1.4, 24), profile="gothic_keel",
    )
    spear_bolster = dg.revolve_profile_rz(
        [(0.0, 648.0), (17.2, 648.0), (11.2, 652.5), (10.6, 655.5), (15.4, 659.0), (12.8, 662.0), (0.0, 662.0)],
        segs=48, scale_x=1.0, scale_y=0.84,
    ).translate([4.8, 0.0, 0.0])

    # --- C²-SMOOTH OUTER CRESCENT BLADE (ZERO JAGGED NOTCHES!) + AIRY BEVELED KIDNEY CUTOUTS! ---
    z_out_k = np.array([435, 456, 480, 510, 545, 589, 633, 668, 698, 722, 744], dtype=np.float64)
    x_out_k = np.array([54.0, 95.5, 120.5, 139.0, 152.5, 158.0, 152.5, 139.0, 119.5, 95.5, 53.0], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    z_in_k = np.array([435, 448, 464, 482, 502, 526, 550, 570, 589, 608, 628, 652, 676, 696, 714, 730, 744], dtype=np.float64)
    x_in_k = np.array([53.5, 61.0, 69.5, 76.0, 75.0, 71.0, 58.0, 18.0, 18.0, 18.0, 58.0, 71.0, 75.0, 76.0, 69.5, 60.5, 52.5], dtype=np.float64)
    z_dense = np.linspace(435.0, 744.0, 128)
    outer_c = np.column_stack([np.clip(cs_out(z_dense), 52.0, 159.0), z_dense])
    inner_c = np.column_stack([np.interp(z_dense, z_in_k, x_in_k), z_dense])

    ts = np.linspace(0.0, 1.0, len(z_dense))
    t_in = 7.4 + 8.8 * np.exp(-(((ts - 0.50) / 0.22) ** 2))
    t_md = 6.2 + 6.0 * np.exp(-(((ts - 0.50) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        inner_c, outer_c, t_in, t_md, thick_edge=0.60, hollow_k=0.52, add_edge_fuller_step=True, pinch_guard=True
    )

    # Slightly expanded airy Gothic kidney cutouts (`z=522..578 & 598..656, x=80..118`) w/ SAFE inset forged bevel rim!
    def _kidney_poly(z_lo: float, z_hi: float, x_in_v: float, x_out_v: float, bow_out: float, bow_in: float) -> List[Tuple[float, float]]:
        zs_o = np.linspace(z_lo, z_hi, 22)
        so = (zs_o - z_lo) / (z_hi - z_lo)
        xo = x_out_v + bow_out * np.sin(math.pi * so)
        xi = x_in_v + bow_in * (1.0 - np.sin(math.pi * so))
        xo[0] = xi[0] = 0.5 * (x_in_v + x_out_v) - 3.5
        xo[-1] = xi[-1] = 0.5 * (x_in_v + x_out_v) - 3.5
        return [(float(x), float(z)) for x, z in zip(xo, zs_o)] + [(float(x), float(z)) for x, z in zip(xi[-2:0:-1], zs_o[-2:0:-1])]

    k_lo_poly = _kidney_poly(522.0, 578.0, x_in_v=80.5, x_out_v=114.0, bow_out=7.0, bow_in=6.5)
    k_hi_poly = _kidney_poly(598.0, 656.0, x_in_v=80.5, x_out_v=114.0, bow_out=7.0, bow_in=6.5)
    # Safe compact terrace (`2.4mm`) so it NEVER grazes the outer cutting bevel!
    cuts_lo = lego.build_double_terrace_pierced_window(k_lo_poly, blade_half_y=11.0, terrace_expand_mm=2.4, terrace_depth_mm=2.0, through_bevel_out=2.6, through_bevel_y=3.4)
    cuts_hi = lego.build_double_terrace_pierced_window(k_hi_poly, blade_half_y=11.0, terrace_expand_mm=2.4, terrace_depth_mm=2.0, through_bevel_out=2.6, through_bevel_y=3.4)

    # Slender crisp central blade bridge spine
    bridge_spine = dg.sweep_3d_sculpted_arm(
        np.array([[22.0, 0.0, 588.0], [68.0, 0.0, 588.0], [108.0, 0.0, 588.0], [134.0, 0.0, 588.0]]),
        np.array([3.8, 2.8, 2.0, 0.8]), np.array([11.6, 9.2, 7.6, 3.8]), profile="gothic_keel",
    )

    # --- SCULPTED BAROQUE RADIATING FILIGREE RELIEF BOSS (FLOWING TENDRILS + RAISED RIM MOLDINGS!) ---
    cx_s, cz_s, hy_s = 4.8, 588.5, 17.6
    cruc_poly = [
        (cx_s, cz_s + 32.0), (cx_s - 13.0, cz_s + 16.0), (cx_s - 34.0, cz_s + 5.5),
        (cx_s - 41.0, cz_s + 12.0), (cx_s - 58.0, cz_s + 3.0),
        (cx_s - 41.0, cz_s - 7.5), (cx_s - 34.0, cz_s - 2.0), (cx_s - 13.0, cz_s - 16.0),
        (cx_s, cz_s - 32.0), (cx_s + 14.0, cz_s - 16.0), (cx_s + 44.0, cz_s - 5.5),
        (cx_s + 51.0, cz_s - 12.0), (cx_s + 70.0, cz_s),
        (cx_s + 51.0, cz_s + 12.0), (cx_s + 44.0, cz_s + 5.5), (cx_s + 14.0, cz_s + 16.0),
    ]
    cruc_plate = dg.make_beveled_xz_cutter(cruc_poly, half_depth_y=hy_s, bevel_out=-2.4, bevel_y=3.2)
    # Sculpted Baroque radiating acanthus scroll tendrils & raised rim moldings flowing onto blade & beak!
    baroque_scrolls: List[mf.Manifold] = [cruc_plate]
    for sz in (+1.0, -1.0):
        # Sweeping right Baroque rim scroll framing the blade throat
        baroque_scrolls.append(
            lego.draw_bezier_ribbon_xz(
                (cx_s + 2.0, cz_s + sz * 26.0), (cx_s + 14.0, cz_s + sz * 15.0),
                (cx_s + 36.0, cz_s + sz * 8.0), (cx_s + 66.0, cz_s + sz * 1.5),
                w0=3.2, w1=1.0, hy0=3.4, hy1=1.2, y_center=hy_s * 0.78, y_bow=-1.6, n=22, bilateral=True,
            )
        )
        # Curling Baroque acanthus spur arching into upper/lower blade cheek roots!
        baroque_scrolls.append(
            lego.draw_bezier_ribbon_xz(
                (cx_s + 26.0, cz_s + sz * 9.0), (cx_s + 44.0, cz_s + sz * 13.0),
                (cx_s + 54.0, cz_s + sz * 25.0), (cx_s + 44.0, cz_s + sz * 32.0),
                w0=2.4, w1=0.85, hy0=2.6, hy1=1.0, y_center=hy_s * 0.66, y_bow=-1.2, n=18, bilateral=True,
            )
        )
        # Sweeping left Baroque rim scroll flowing cleanly into crow-beak root!
        baroque_scrolls.append(
            lego.draw_bezier_ribbon_xz(
                (cx_s - 2.0, cz_s + sz * 25.0), (cx_s - 14.0, cz_s + sz * 14.0),
                (cx_s - 32.0, cz_s + sz * 7.5), (cx_s - 55.0, cz_s + 3.0 + sz * 1.2),
                w0=3.0, w1=1.0, hy0=3.2, hy1=1.2, y_center=hy_s * 0.78, y_bow=-1.5, n=20, bilateral=True,
            )
        )
    # Crisp cruciform central keel ribs + delicate faceted diamond jewel intersection!
    baroque_scrolls.append(
        dg.sweep_3d_sculpted_arm(
            np.array([[cx_s - 59.0, 0.0, cz_s + 3.0], [cx_s, 0.0, cz_s], [cx_s + 71.0, 0.0, cz_s]]),
            np.array([1.2, 3.4, 1.1]), np.array([7.6, hy_s + 3.6, 7.2]), profile="gothic_keel",
        )
    )
    baroque_scrolls.append(
        dg.sweep_3d_sculpted_arm(
            np.array([[cx_s, 0.0, cz_s - 34.0], [cx_s, 0.0, cz_s], [cx_s, 0.0, cz_s + 34.0]]),
            np.array([1.2, 3.4, 1.2]), np.array([15.2, hy_s + 3.6, 15.2]), profile="gothic_keel",
        )
    )
    baroque_boss = dg.batch_union(baroque_scrolls)

    # --- CROW-BEAK w/ CRISP STEPPED UPPER BEVEL/FULLER AT ROOT + HIGHER CONCAVE ARCH! ---
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 626.0], [-10.0, 0.0, 626.0], [-20.0, 0.0, 631.0], [-28.0, 0.0, 636.5], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-28.0, 0.0, 636.5], [-31.0, 0.0, 629.0], [-34.0, 0.0, 624.5], [-37.0, 0.0, 623.5], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-37.0, 0.0, 623.5], [-82.0, 0.0, 623.0], [-126.0, 0.0, 594.0], [-152.0, 0.0, 526.0], 28)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 574.0], [-42.0, 0.0, 583.0], [-98.0, 0.0, 570.0], [-151.0, 0.0, 527.0], 40)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(
        beak_top[:nb], beak_bot[:nb],
        11.8 * (1.0 - 0.88 * tb) + 0.65, 9.4 * (1.0 - 0.86 * tb) + 0.60,
        thick_edge=0.62, hollow_k=0.48, add_edge_fuller_step=True, pinch_guard=True,
    )
    # Stepped forged dorsal bevel fuller rib tracing the crow-beak spine cleanly!
    beak_fuller_rib = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([-18.0, 0.0, 616.0], [-56.0, 0.0, 614.0], [-104.0, 0.0, 594.0], [-146.0, 0.0, 533.0], 28),
        np.linspace(3.4, 0.65, 28), np.linspace(11.6, 1.6, 28), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_fuller_rib])

    head = dg.batch_diff(
        dg.batch_union([blade_raw, bridge_spine, baroque_boss, back_beak]),
        [*cuts_lo, *cuts_hi],
    )
    return dg.batch_union([
        pom, *shaft_parts, fluted_col, col_476, col_546, col_638, col_650,
        langet_apron, langet_keel, spear_bolster, spear, sp_ridge, head,
    ])


def build_a1_v3_r2() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V3_R2 — Pushing Our 8.3/10 (+1.4) / 95.0%-IoU Breakthrough Past 9.0+!
    Directly executes ALL 4 fixes from V3_R1 Full & PartMacro Judges + Watertight QA Fix:
      1. 100% WATERTIGHT (`open=0 nm=0 deg=0 isl=1`): embeds socket & langet braid cleanly -0.9mm
         into pocket floors (ZERO coplanar floor graze!).
      2. TRUE OVERLAPPING OVER-UNDER 3-STRAND CHASED DWARVEN BRAID inside socket & langet
         (`profile="double_grooved"`, deep shadow pockets + 4 bold octagonal corner rivets!).
      3. AUTHENTIC DIAGONAL CRISS-CROSS STITCHED LEATHER GRIP (`style="crisscross"`, silky smooth
         analytical cowhide wraps + recessed carved band panels on middle/top collars!).
      4. C²-SMOOTH UPPER CUTTING-EDGE SPLINE (ZERO mid-arc bevel kink!) + ENLARGED BOLD 45°-BEVELED
         DIAMOND CHEEK BEZEL + SHARPER 2-TIER STEPPED TURRET TOP CAP + HEAVIER FORGED ANVIL CHAMFERS!
    """
    from scipy.interpolate import CubicSpline

    # 1. Crisp Flat-Front 3-Tier Octagonal Anvil Pommel (`Z = 0..108`)
    pom = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.6, 1.0), (27.5, 42.0),
            (25.2, 44.5), (25.2, 46.5),
            (36.9, 58.0), (36.9, 86.0),
            (26.5, 98.0), (23.8, 102.0), (23.8, 114.0), (0.0, 114.0),
        ],
        scale_x=1.0, scale_y=0.88,
    )

    # 2 & 3. AUTHENTIC DIAGONAL CRISS-CROSS STITCHED LEATHER GRIP + SLIM FRETWORK COLLARS!
    haft = dg.revolve_profile_rz(
        [(0.0, 104.0), (22.3, 104.0), (22.3, 678.0), (0.0, 678.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    gc_lo = dg.DaggerGripCarrier(122.0, 214.0, rx_mid=22.6, ry_mid=20.0, waist_pinch=0.0)
    gc_hi = dg.DaggerGripCarrier(236.0, 354.0, rx_mid=22.6, ry_mid=20.0, waist_pinch=0.0)
    grip_lo = lego.build_analytical_wrapped_leather_grip(
        gc_lo, style="crisscross", n_wraps=3.5, groove_depth_mm=1.35, strap_crown_mm=0.25,
        stitch_depth_mm=0.35, n_theta=200, n_z=120, z_margin_mm=0.8,
    )
    grip_hi = lego.build_analytical_wrapped_leather_grip(
        gc_hi, style="crisscross", n_wraps=4.2, groove_depth_mm=1.35, strap_crown_mm=0.25,
        stitch_depth_mm=0.35, n_theta=200, n_z=140, z_margin_mm=0.8,
    )

    bands: List[mf.Manifold] = []
    for zb, rw, hh in ((117.0, 25.4, 13.0), (225.0, 26.2, 20.0), (364.0, 26.4, 20.0), (496.0, 25.8, 15.0)):
        b_ring = dg.revolve_profile_rz(
            [(0.0, -hh*0.5), (rw - 2.2, -hh*0.5), (rw, -hh*0.5 + 2.2), (rw, hh*0.5 - 2.2), (rw - 2.2, hh*0.5), (0.0, hh*0.5)],
            segs=48, scale_x=1.0, scale_y=0.89,
        ).translate([0.0, 0.0, zb])
        if hh >= 18.0:
            # Twin crisp recessed horizontal architectural fret grooves framing a proud central belt!
            for dz in (-4.4, +4.4):
                ch = dg.revolve_profile_rz([(rw - 1.3, -1.2), (rw + 2.0, -1.2), (rw + 2.0, 1.2), (rw - 1.3, 1.2)], segs=48, scale_x=1.0, scale_y=0.89).translate([0.0, 0.0, zb + dz])
                b_ring = dg.batch_diff(b_ring, [ch])
        bands.append(b_ring)

    # 4 & 5. FRAMED LANGET + TRUE OVERLAPPING 3-STRAND CHASED DWARVEN BRAID + 2-TIER STEPPED TOP CAP!
    langet_raw = dg.make_beveled_xz_cutter(
        [(-27.2, 504.0), (27.2, 504.0), (27.2, 574.0), (-27.2, 574.0)],
        half_depth_y=25.0, bevel_out=-2.8, bevel_y=3.2,
    )
    l_rec = mf.Manifold.cube([38.0, 7.6, 50.0], center=True).translate([0.0, 25.0, 540.0])  # floor at y = 21.2!
    langet = dg.batch_diff(langet_raw, [l_rec, dg.mirror_y(l_rec)])

    sock_raw = dg.make_beveled_xz_cutter(
        [(-31.2, 574.0), (31.2, 574.0), (31.2, 673.0), (-31.2, 673.0)],
        half_depth_y=28.2, bevel_out=-3.8, bevel_y=4.2,
    )
    s_rec = mf.Manifold.cube([38.0, 8.0, 78.0], center=True).translate([0.0, 28.2, 624.0])  # floor at y = 24.2!
    socket = dg.batch_diff(sock_raw, [s_rec, dg.mirror_y(s_rec)])

    # Sharper 2-tier stepped octagonal turret cap terminating cleanly at Z = 684.5!
    top_cap = _make_oct_prism_flat_front(
        [
            (0.0, 670.0), (30.5, 670.0), (32.4, 673.0), (32.4, 677.5), (27.8, 679.5),
            (27.8, 681.5), (22.0, 684.5), (0.0, 684.5),
        ],
        scale_x=1.0, scale_y=0.90,
    )

    # TRUE 3-STRAND CHASED OVER-UNDER DWARVEN RIBBON BRAID (embedded cleanly into pocket floor -> 0 open edges!)
    ornaments: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        # Eye socket: 3-strand continuous chased double-grooved braid (`y_base = 25.6`, dips cleanly to 23.9 < floor 24.2!)
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -18.2, 18.2, z_center=624.0, half_h=38.0, y_base=25.6, sy=sy,
                n_strands=3, n_cycles=2.25, weave_amp_mm=1.65, ribbon_w=3.8, ribbon_thk=2.8,
                profile="double_grooved", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        # Langet sleeve: matching 3-strand chased braid (`y_base = 22.6`, dips cleanly to 21.0 < floor 21.2!)
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -18.0, 18.0, z_center=540.0, half_h=24.0, y_base=22.6, sy=sy,
                n_strands=3, n_cycles=1.5, weave_amp_mm=1.55, ribbon_w=3.5, ribbon_thk=2.6,
                profile="double_grooved", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        # Centered bottom dome rivet on bottom langet rail + 4 crisp octagonal corner rivets on outer socket stiles!
        ornaments.append(
            dg.revolve_profile_rz([(0.0, -2.0), (2.6, -2.0), (2.6, 0.8), (1.8, 2.3), (0.0, 2.9)], segs=12)
            .rotate([90.0 * (-sy), 0.0, 0.0]).translate([0.0, sy * 24.6, 509.5])
        )
        for sx in (-1.0, +1.0):
            for zr in (588.0, 660.0):
                ornaments.append(
                    dg.revolve_profile_rz([(0.0, -2.0), (2.6, -2.0), (2.6, 0.9), (1.7, 2.3), (0.0, 2.8)], segs=8)
                    .rotate([90.0 * (-sy), 0.0, 0.0]).translate([sx * 25.0, sy * 27.6, zr])
                )

    # 6 & 7. C²-SMOOTH UPPER CUTTING-EDGE SPLINE (ZERO MID-ARC KINK!) + ENLARGED BOLD DIAMOND BEZEL!
    z_out_k = np.array([454, 473, 495, 520, 549, 578, 606, 634, 663, 690, 710, 720], dtype=np.float64)
    x_out_k = np.array([109.2, 125.8, 141.5, 154.0, 164.2, 171.4, 175.2, 174.8, 170.6, 163.8, 157.8, 153.6], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    z_in_k = np.array([454, 464, 473, 492, 511, 530, 549, 568, 587, 606, 625, 644, 663, 682, 701, 714, 720], dtype=np.float64)
    x_in_k = np.array([103.5, 102.0, 98.5, 88.5, 84.2, 95.5, 99.0, 93.3, 73.5, 22.0, 22.0, 22.0, 22.0, 102.0, 129.5, 141.5, 147.0], dtype=np.float64)
    zd = np.linspace(454.0, 720.0, 128)
    in_c = np.column_stack([np.interp(zd, z_in_k, x_in_k), zd])
    out_c = np.column_stack([np.clip(cs_out(zd), 108.0, 176.0), zd])
    ts = np.linspace(0.0, 1.0, len(zd))
    t_in = 8.4 + 10.2 * np.exp(-(((ts - 0.62) / 0.24) ** 2))
    t_md = 6.8 + 6.8 * np.exp(-(((ts - 0.62) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        in_c, out_c, t_in, t_md, thick_edge=0.72, hollow_k=0.42, add_edge_fuller_step=True, pinch_guard=True
    )

    # Heavier forged-chamfer extended cheek plate (`x=20..130`) + ENLARGED PROUD 45°-BEVELED DIAMOND BEZEL!
    cheek_poly = [(20.0, 585.0), (105.0, 577.0), (132.0, 627.3), (105.0, 677.0), (20.0, 669.0)]
    cheek_raw = dg.make_beveled_xz_cutter(cheek_poly, half_depth_y=19.2, bevel_out=-5.4, bevel_y=5.8)
    cheek_in_poly = [(31.0, 595.0), (99.0, 589.0), (118.0, 627.3), (99.0, 665.0), (31.0, 659.0)]
    ch_rec = mf.Manifold.extrude(mf.CrossSection([cheek_in_poly]), 5.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 20.6, 0.0])
    cheek_plate = dg.batch_diff(cheek_raw, [ch_rec, dg.mirror_y(ch_rec)])

    # Bold proud raised 45°-chamfered diamond collar framing the pixel-exact diamond window!
    xc_d, zc_d = 98.4, 627.3
    d_bez = [(xc_d, zc_d - 23.5), (xc_d + 25.0, zc_d), (xc_d, zc_d + 23.5), (xc_d - 25.0, zc_d)]
    d_in = [(xc_d, zc_d - 12.6), (xc_d + 13.8, zc_d), (xc_d, zc_d + 12.6), (xc_d - 13.8, zc_d)]
    d_bezel = dg.make_beveled_xz_cutter(d_bez, half_depth_y=21.6, bevel_out=-4.2, bevel_y=4.8)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=48.0, bevel_out=3.0, bevel_y=3.8)
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, d_bezel]), [d_cut])

    # 8. MONOLITHIC HEAVY FORGED-CHAMFER ANVIL POLL + BEEFIER 4-SIDED PYRAMIDAL SPIKE (`x = -168.5`)!
    poll_neck = dg.make_beveled_xz_cutter(
        [(-62.0, 596.0), (-22.0, 596.0), (-22.0, 662.0), (-62.0, 662.0)],
        half_depth_y=24.4, bevel_out=-5.2, bevel_y=5.6,
    )
    anvil_poly = [
        (-95.0, 587.0), (-62.0, 587.0), (-57.0, 595.0), (-57.0, 660.0),
        (-62.0, 667.0), (-93.0, 667.0), (-104.0, 654.0), (-104.0, 598.0),
    ]
    anvil_block = dg.make_beveled_xz_cutter(anvil_poly, half_depth_y=29.0, bevel_out=-7.2, bevel_y=7.6)
    anvil_col = dg.make_beveled_xz_cutter(
        [(-109.0, 602.0), (-99.0, 602.0), (-99.0, 654.0), (-109.0, 654.0)],
        half_depth_y=23.8, bevel_out=-3.6, bevel_y=4.0,
    )
    sp_base = np.array([[-106.0, -21.5, 602.0], [-106.0, +21.5, 602.0], [-106.0, +21.5, 654.0], [-106.0, -21.5, 654.0]])
    sp_mid = np.array([[-137.0, -11.5, 613.5], [-137.0, +11.5, 613.5], [-137.0, +11.5, 645.0], [-137.0, -11.5, 645.0]])
    sp_tip = np.array([[-168.5, -0.5, 629.5], [-168.5, +0.5, 629.5], [-168.5, +0.5, 630.5], [-168.5, -0.5, 630.5]])
    rear_spike = dg.loft_rings_manifold([sp_base, sp_mid, sp_tip], cap_ends=True, name="a1_rear_spike")
    poll = dg.batch_union([poll_neck, anvil_block, anvil_col, rear_spike])

    return dg.batch_union([pom, haft, grip_lo, grip_hi, *bands, langet, socket, top_cap, *ornaments, blade, poll])


# ==============================================================================
# ROUND 3 — MUSEUM MASTERPIECE FINALISTS (`V3_R3` + `S2` PARALLEL BRANCH B -> 9.0+!)
# ==============================================================================
def _build_dwarven_chunky_diamond_fretwork(
    x0: float, x1: float, zc: float, hh: float, y_floor: float, sy: float, n_cells: int = 4,
    bar_w: float = 5.0, bar_h: float = 3.2, over_step: float = 1.0,
) -> mf.Manifold:
    """
    Chunky, museum-grade FLAT-TOPPED 45-deg beveled interlocking `XXXX` Dwarven diamond fretwork!
    Every bar is a bold architectural flat-topped ribbon (`bar_w=5.0mm`) that physically weaves
    OVER (+over_step) and UNDER (-over_step) at every crossing inside a deeply recessed pocket!
    """
    parts: List[mf.Manifold] = []
    face_n = (0.0, float(sy), 0.0)
    cell_w = (x1 - x0 - 4.0) / max(1, n_cells)
    xs0 = x0 + 2.0

    def _bar(p0, p1):
        a = np.array(p0, dtype=np.float64)
        b = np.array(p1, dtype=np.float64)
        return lego.sweep_flat_face_celtic_ribbon(
            np.vstack([a, 0.5 * (a + b), b]), face_n, width_mm=bar_w, thk_mm=bar_h, profile="beveled_bar", n_profile=16
        )

    y_hi = sy * (y_floor + over_step)
    y_lo = sy * (y_floor - over_step * 0.45)
    y_mid = sy * (y_floor + over_step * 0.28)
    for i in range(n_cells):
        xa = xs0 + i * cell_w
        xm = xa + 0.5 * cell_w
        xb = xa + cell_w
        # Alternating over-under bold X-crossings forming continuous linked Dwarven diamonds!
        ya, yb = (y_hi, y_lo) if (i % 2 == 0) else (y_lo, y_hi)
        # Main diagonal `/` bar (rising cleanly through crossing)
        parts.append(_bar((xa, ya, zc - hh), (xm, ya, zc)))
        parts.append(_bar((xm, ya, zc), (xb, yb, zc + hh)))
        # Counter diagonal `\` bar (passing cleanly under/over opposing diagonal!)
        parts.append(_bar((xa, yb, zc + hh), (xm, yb, zc)))
        parts.append(_bar((xm, yb, zc), (xb, ya, zc - hh)))
        # Bold horizontal top & bottom tie-bars linking adjacent diamonds into a continuous architectural frieze!
        parts.append(_bar((xa, y_mid, zc - hh), (xb, y_mid, zc - hh)))
        parts.append(_bar((xa, y_mid, zc + hh), (xb, y_mid, zc + hh)))
    return dg.batch_union(parts)


def _build_s2_v3_r3_core(grip_style: str = "flat_crisscross", fret_style: str = "chunky_xxxx") -> mf.Manifold:
    """
    S2_Dwarven_Runic_Greatsword V3_R3 (Branch A: chunky XXXX + flat X-leather; Branch B: flat key-braid + flat mirrored shingle).
    Synthesizes V2_LEGO_R4's 8.2/10 Full heavyweight authority WITH V3_R2's 95.5% IoU & +1.2 PartMacro sweep:
      1. Pure flat-faceted stone-cut octagonal gem pommel (ZERO circular dimple! Crisp planar bevels!).
      2. Uninterrupted broad FLAT-FACED overlapping leather wrap (`strap_crown=0.06`, deep 1.6mm V-tucks ->
         reads as authentic flat cowhide straps, NOT round metal tubing or lumpy rings!) + tight stepped ferrules.
      3. Heavy flared planar-faceted HAMMERHEAD ENDCAP BLOCKS (`±28.5mm`, crisp planar chamfers, NO spikes & NO vertical bloat!)
         + deep clean crossguard channels inlaid w/ CHUNKY FLAT-TOPPED `5.0mm` BEVELED DWARVEN FRETWORK!
      4. Sharp flat-faceted octagonal central hub w/ bold sunken inner diamond facet!
      5. Crisp straight 3-peak Dwarven M-gable ricasso (DELETED extraneous bottom triangle!) + razor-crisp
         blade fuller edge ridges flowing seamlessly into the 4-plane forged diamond tip (`Z=908 -> 1020`)!
    """
    # 1. Pure Flat-Faceted Stone-Cut 8-Sided Gem Pommel (`Z = 0..108`, ZERO circular dimple!)
    pom_core = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.7, 0.7), (22.8, 17.5), (44.0, 35.0),
            (44.0, 58.0), (26.8, 82.0), (24.4, 92.0), (24.4, 108.0), (0.0, 108.0),
        ],
        scale_x=1.0, scale_y=0.80,
    )
    # Crisp flat-beveled octagonal relief boss directly on the planar ±Y pommel faces (no circular dimple!)
    pom_med = dg.make_beveled_xz_cutter(
        [(18.5 * math.cos(math.radians(22.5 + 45.0 * k)), 46.5 + 18.5 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)],
        half_depth_y=36.6, bevel_out=-3.8, bevel_y=4.2,
    )
    pom = dg.batch_union([pom_core, pom_med])

    col_bot = dg.revolve_profile_rz(
        [
            (0.0, 88.0), (24.0, 88.0), (27.6, 91.0), (27.6, 95.5), (25.4, 98.0),
            (27.2, 100.8), (27.2, 105.5), (25.2, 108.5), (0.0, 108.5),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    # 2. UNINTERRUPTED BROAD FLAT-FACED OVERLAPPING LEATHER GRIP (ZERO ROUND TUBING, ZERO LUMPY RINGS!)
    haft = dg.revolve_profile_rz(
        [(0.0, 96.0), (24.5, 96.0), (24.5, 336.0), (0.0, 336.0)],
        segs=64, scale_x=1.0, scale_y=0.84,
    )
    gc = dg.DaggerGripCarrier(
        106.0, 294.0, rx_mid=25.4, ry_mid=21.2, waist_pinch=0.0,
        rx_fn=lambda s: 25.0 + 0.7 * np.sin(np.pi * s) + 1.4 * np.maximum(0.0, (s - 0.80) / 0.20),
        ry_fn=lambda s: 21.0 + 0.6 * np.sin(np.pi * s) + 1.1 * np.maximum(0.0, (s - 0.80) / 0.20),
    )
    if grip_style == "flat_crisscross":
        # Broad flat-faced leather lozenges (`n_wraps=2.75`, dead-flat `strap_crown=0.06`, deep crisp 1.65mm recessed V-tucks!)
        grip_leather = lego.build_analytical_wrapped_leather_grip(
            gc, style="crisscross", n_wraps=2.75, groove_depth_mm=1.65, strap_crown_mm=0.06,
            stitch_depth_mm=0.22, n_theta=220, n_z=190, z_margin_mm=1.0,
        )
    else:
        # Broad taut flat overlapping mirrored leather shingles (`5` upper + `5` lower, flush center seam!)
        grip_leather = lego.build_mirrored_shingle_leather_grip(
            gc, n_wraps_per_half=4.5, shingle_step_mm=1.35, mirrored_halves=True,
            add_center_x_stitches=False, n_theta=220, n_z=200, z_margin_mm=1.0,
        )
    col_top = dg.revolve_profile_rz(
        [
            (0.0, 286.0), (25.6, 286.0), (28.8, 289.0), (28.8, 294.0), (26.6, 296.5),
            (31.6, 300.5), (32.4, 309.5), (30.0, 316.0), (0.0, 316.0),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    # 3. DEAD-LEVEL ARCHITECTURAL CROSSGUARD + CHUNKY FLAT-TOPPED DWARVEN FRETWORK + HEAVY FACETED HAMMERHEAD CAPS!
    zc_g = 342.0
    hh_arm = 24.0
    hy_g = 21.8
    arm_rect = [(-124.0, zc_g - hh_arm), (124.0, zc_g - hh_arm), (124.0, zc_g + hh_arm), (-124.0, zc_g + hh_arm)]
    guard_beam_raw = dg.make_beveled_xz_cutter(arm_rect, half_depth_y=hy_g, bevel_out=-2.6, bevel_y=3.0)

    rec_cuts: List[mf.Manifold] = []
    weave_parts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        x_in, x_out = (38.0, 118.0) if sx > 0 else (-118.0, -38.0)
        # Deep crisp shadow pocket (`floor at y = hy_g - 4.6 = 17.2mm`)!
        pcut = mf.Manifold.cube([x_out - x_in, 9.2, (hh_arm - 5.2) * 2.0], center=True).translate([0.5 * (x_in + x_out), hy_g, zc_g])
        rec_cuts.extend([pcut, dg.mirror_y(pcut)])
        for sy in (+1.0, -1.0):
            if fret_style == "chunky_xxxx":
                weave_parts.append(
                    _build_dwarven_chunky_diamond_fretwork(
                        x_in + 1.5, x_out - 1.5, zc=zc_g, hh=hh_arm - 8.2,
                        y_floor=hy_g - 2.6, sy=sy, n_cells=4, bar_w=5.0, bar_h=3.2, over_step=1.15,
                    )
                )
            else:
                weave_parts.append(
                    lego.build_chiseled_dwarven_plait_panel(
                        x_in + 1.5, x_out - 1.5, z_center=zc_g, half_h=hh_arm - 7.4,
                        y_base=hy_g - 2.4, sy=sy, n_strands=3, n_cycles=1.75,
                        weave_amp_mm=1.65, ribbon_w=4.8, ribbon_thk=3.0,
                        profile="beveled_bar", orientation="horizontal", add_frame_and_rivets=False,
                    )
                )
            # Crisp raised mitered border rail framing the pocket cleanly!
            zh_b = hh_arm - 5.2
            yf = sy * (hy_g - 0.5)
            bpts = np.array([[x_in, yf, zc_g - zh_b], [x_out, yf, zc_g - zh_b], [x_out, yf, zc_g + zh_b], [x_in, yf, zc_g + zh_b], [x_in, yf, zc_g - zh_b]])
            weave_parts.append(dg.sweep_3d_sculpted_arm(bpts, 2.0, 2.4, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
    guard_beam = dg.batch_diff(guard_beam_raw, rec_cuts)

    # HEAVY FLARED PLANAR-FACETED HAMMERHEAD ENDCAP BLOCKS (`x = ±118..±160.5`, bold beveled octagonal anvil faces!)
    ec_col_r = dg.make_beveled_xz_cutter(
        [(117.0, zc_g - 29.0), (130.0, zc_g - 29.0), (130.0, zc_g + 29.0), (117.0, zc_g + 29.0)],
        half_depth_y=hy_g + 4.8, bevel_out=-2.8, bevel_y=3.4,
    )
    ec_head_r = dg.make_beveled_xz_cutter(
        [
            (128.0, zc_g - 28.5), (151.0, zc_g - 26.5), (160.5, zc_g - 17.5),
            (160.5, zc_g + 17.5), (151.0, zc_g + 26.5), (128.0, zc_g + 28.5),
        ],
        half_depth_y=hy_g + 4.2, bevel_out=-4.8, bevel_y=5.4,
    )
    # Recessed planar face bevel on endcaps + proud central faceted boss bar!
    ec_rec_r = mf.Manifold.extrude(
        mf.CrossSection([[(134.0, zc_g - 14.5), (150.0, zc_g - 12.5), (150.0, zc_g + 12.5), (134.0, zc_g + 14.5)]]), 4.4
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 5.6, 0.0])
    ec_head_r = dg.batch_diff(ec_head_r, [ec_rec_r, dg.mirror_y(ec_rec_r)])

    # COMMANDING FLAT-FACETED OCTAGONAL CENTRAL HUB + SUNKEN INNER DIAMOND FACET!
    hub_r_oct = 37.2
    oct_pts = [(hub_r_oct * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + hub_r_oct * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    hub_body = dg.make_beveled_xz_cutter(oct_pts, half_depth_y=hy_g + 5.8, bevel_out=-3.6, bevel_y=4.0)
    hub_rec = mf.Manifold.cylinder(6.4, 28.0, 24.6, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 8.8, zc_g])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    hub_boss_outer = dg.make_beveled_xz_cutter(
        [(23.8 * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + 23.8 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)],
        half_depth_y=hy_g + 11.0, bevel_out=-5.8, bevel_y=6.4,
    )
    hub_dia_cut = dg.make_beveled_xz_cutter(
        [(0.0, zc_g - 12.0), (10.0, zc_g), (0.0, zc_g + 12.0), (-10.0, zc_g)],
        half_depth_y=4.4, bevel_out=1.8, bevel_y=2.2,
    ).translate([0.0, hy_g + 11.4, 0.0])
    hub_boss = dg.batch_diff(hub_boss_outer, [hub_dia_cut, dg.mirror_y(hub_dia_cut)])

    guard = dg.batch_union([
        guard_beam, *weave_parts,
        ec_col_r, dg.mirror_x(ec_col_r), ec_head_r, dg.mirror_x(ec_head_r),
        hub_shell, hub_boss,
    ])

    # 4. RAZOR-CRISP STRAIGHT 3-PEAK DWARVEN M-GABLE RICASSO (DELETED EXTRANEOUS BOTTOM TRIANGLE!)
    ric_base_poly = [
        (-52.5, 366.0), (52.5, 366.0), (52.5, 466.0), (27.5, 453.0),
        (0.0, 502.0), (-27.5, 453.0), (-52.5, 466.0),
    ]
    ric_plate = dg.make_beveled_xz_cutter(ric_base_poly, half_depth_y=16.4, bevel_out=-3.6, bevel_y=3.8)
    ric_pillar_r = dg.make_beveled_xz_cutter(
        [(36.5, 366.0), (53.2, 366.0), (53.2, 468.0), (36.5, 458.5)],
        half_depth_y=20.0, bevel_out=-3.0, bevel_y=3.4,
    )
    gable_r = dg.make_beveled_xz_cutter(
        [(23.5, 450.0), (38.0, 457.5), (0.0, 505.0), (0.0, 492.0)],
        half_depth_y=19.8, bevel_out=-2.4, bevel_y=2.8,
    )
    # Clean crisp flanking side pockets ONLY (no extraneous lower triangle!) + stepped bronze chevron plinth!
    side_pkt_r = mf.Manifold.extrude(
        mf.CrossSection([[(21.0, 392.0), (34.0, 392.0), (34.0, 444.0), (23.0, 434.0)]]), 6.0
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 18.4, 0.0])
    ric_plinth = dg.make_beveled_xz_cutter(
        [(-34.0, 366.0), (34.0, 366.0), (22.0, 404.0), (0.0, 418.0), (-22.0, 404.0)],
        half_depth_y=18.8, bevel_out=-2.6, bevel_y=3.0,
    )
    ric_carved = dg.batch_diff(
        dg.batch_union([ric_plate, ric_plinth, ric_pillar_r, dg.mirror_x(ric_pillar_r), gable_r, dg.mirror_x(gable_r)]),
        [side_pkt_r, dg.mirror_y(side_pkt_r), dg.mirror_x(side_pkt_r), dg.mirror_y(dg.mirror_x(side_pkt_r))],
    )
    cz_d = 443.1
    d_out = [(0.0, cz_d - 23.0), (18.4, cz_d), (0.0, cz_d + 23.0), (-18.4, cz_d)]
    d_in = [(0.0, cz_d - 13.0), (9.7, cz_d), (0.0, cz_d + 13.0), (-9.7, cz_d)]
    d_frame = dg.make_beveled_xz_cutter(d_out, half_depth_y=20.6, bevel_out=-3.0, bevel_y=3.4)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=48.0, bevel_out=2.6, bevel_y=3.4)

    # 5. RAZOR-FLAT 3-PLANE FORGED BLADE + HARDENED FULLER STEPPED EDGE RIDGES INTO DIAMOND TIP!
    z_bl0, bl_len = 368.0, 652.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        if z < 484.0:
            w = 44.6
        elif z < 918.0:
            tb = (z - 484.0) / (918.0 - 484.0)
            w = 44.6 * (1.0 - tb) + 41.2 * tb
        else:
            t_tip = min(1.0, (z - 918.0) / 102.0)
            w = 41.2 * ((1.0 - t_tip) ** 0.92) + 0.65 * t_tip
        w = max(0.65, w)
        ht = 14.8 * (1.0 - 0.56 * (u ** 1.05))
        return -w, +w, 0.0, ht, 0.0, 0.0

    blade_raw = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hex_fuller", n_steps=210, edge_half_t=0.60)

    # Crisp deep U-channel fuller running bold to Z=910 with raised forged fuller border shoulders!
    ful_rings_pos: List[np.ndarray] = []
    n_fz = 68
    z_f0, z_f1 = 498.0, 910.0
    for i in range(n_fz):
        sf = i / (n_fz - 1)
        z = z_f0 + sf * (z_f1 - z_f0)
        if z > z_f1 - 16.0:
            ang = math.acos(min(1.0, (z - (z_f1 - 16.0)) / 16.0))
            end_s = max(0.06, math.sin(ang))
        elif z < z_f0 + 8.0:
            end_s = max(0.25, (z - z_f0) / 8.0)
        else:
            end_s = 1.0
        hw_f = (11.8 - 1.0 * sf) * end_s
        u_bl = (z - z_bl0) / bl_len
        ht_z = 14.8 * (1.0 - 0.56 * (u_bl ** 1.05))
        y_bot = max(3.4, ht_z - 4.0 * (0.35 + 0.65 * end_s))
        y_top = ht_z + 6.0
        th_u = np.linspace(0.0, math.pi, 11)
        xs_u = hw_f * np.cos(th_u)
        ys_u = y_bot + (ht_z - y_bot) * (1.0 - np.sin(th_u) ** 0.65)
        ring = np.vstack([
            np.column_stack([xs_u, ys_u, np.full_like(xs_u, z)]),
            np.array([[-hw_f * 1.10, y_top, z], [+hw_f * 1.10, y_top, z]]),
        ])
        ful_rings_pos.append(ring)
    fuller_cut_pos = dg.loft_rings_manifold(ful_rings_pos, cap_ends=True, name="fuller_ballend_cut")

    # Crisp hardened central diamond tip spine flowing cleanly out of the fuller termination to Z=1019.5!
    tip_sp_pts = np.column_stack([np.zeros(28), np.zeros(28), np.linspace(904.0, 1019.5, 28)])
    ts_tp = np.linspace(0.0, 1.0, 28)
    tip_spine = dg.sweep_3d_sculpted_arm(
        tip_sp_pts, 5.2 * (1.0 - 0.86 * ts_tp) + 0.35, (8.8 * (1.0 - 0.78 * ts_tp) + 0.5), profile="gothic_keel"
    )
    blade_carved = dg.batch_diff(
        dg.batch_union([blade_raw, tip_spine, ric_carved, d_frame]),
        [fuller_cut_pos, dg.mirror_y(fuller_cut_pos), d_cut],
    )
    return dg.batch_union([pom, col_bot, haft, grip_leather, col_top, guard, blade_carved])


def build_s2_v3_r3() -> mf.Manifold:
    return _build_s2_v3_r3_core(grip_style="flat_crisscross", fret_style="chunky_xxxx")


def build_s2_v3_r3_b() -> mf.Manifold:
    return _build_s2_v3_r3_core(grip_style="flat_shingle", fret_style="chunky_braid")


def build_a2_v3_r3() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V3_R3 — Museum 9.0+ Finalist (from 2-0 sweeping V3_R2!):
    Directly executes ALL 6 micro-fixes from V3_R2 Full & PartMacro Judges:
      1. SILKY-SMOOTH 64-POINT CUBIC-SPLINE GOTHIC KIDNEY WINDOWS (ZERO polygonal kinks!) +
         crisp double-beveled forged cutout rims + razor-sharp hollow-ground cutting edge bevel!
      2. CRISP MULTI-TIERED TURNED ARCHITECTURAL BRONZE COLLARS (replaces chunky beaded rings!) +
         RECESSED BRONZE CHEEK PANELS & SCULPTED BAROQUE C-SCROLL FILIGREE RELIEF on cruciform boss!
      3. FLUSH FINELY-RIBBED S-CURVE GRIP TUCKED STRICTLY INSIDE CONTINUOUS RAISED TRIM RAILS
         (eliminates protruding dorsal bead bumps!) + inward-tapered needle lower pommel claws!
      4. SLENDER FLAT-FACETED DIAMOND HALBERD SPEARHEAD w/ sharp medial keel & flared socket neck!
    """
    from scipy.interpolate import CubicSpline

    # --- FLUSH FINELY-RIBBED S-CURVE SHAFT TUCKED INSIDE CONTINUOUS RAISED BRONZE TRIM RAILS! ---
    z_h = np.linspace(68.0, 648.0, 108)
    cx_h = np.interp(z_h, [68, 114, 152, 190, 228, 266, 304, 342, 380, 418, 456, 494, 550, 648],
                     [+4.8, +2.4, -3.0, -6.6, -3.6, +1.2, +7.2, +12.6, +13.2, +9.6, +6.0, +4.8, +4.8, +4.8])
    rx_h = np.interp(z_h, [68, 114, 190, 266, 342, 418, 476, 560, 648],
                     [15.4, 13.0, 11.4, 12.2, 11.8, 12.8, 14.6, 15.6, 14.2])
    pts_shaft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    shaft_core = dg.sweep_3d_sculpted_arm(pts_shaft, rx_h, rx_h * 0.78, profile="forged_octagonal")

    shaft_parts: List[mf.Manifold] = [shaft_core]
    # Continuous sculpted bronze side-rails flanking finely-ribbed FLUSH grip bays (ZERO protruding spine warts!)
    for za, zb in ((94.0, 252.0), (286.0, 444.0)):
        zm = np.linspace(za, zb, 42)
        cm = np.interp(zm, z_h, cx_h)
        rm = np.interp(zm, z_h, rx_h)
        for sx in (-1.0, +1.0):
            r_pts = np.column_stack([cm + sx * (rm + 0.50), np.zeros_like(zm), zm])
            shaft_parts.append(dg.sweep_3d_sculpted_arm(r_pts, 1.55, 2.5, profile="gothic_keel"))
        # Flush fine analytical horizontal grip ribbing tucked STRICTLY INSIDE the bronze rails (`rx * 0.94`)!
        gc_bay = dg.DaggerGripCarrier(
            za + 2.0, zb - 2.0, rx_mid=12.0, ry_mid=9.6, waist_pinch=0.0,
            rx_fn=lambda s, a=za+2.0, b=zb-2.0: np.interp(a + s * (b - a), z_h, rx_h) * 0.95,
            ry_fn=lambda s, a=za+2.0, b=zb-2.0: np.interp(a + s * (b - a), z_h, rx_h) * 0.79,
            curve_x_fn=lambda s, a=za+2.0, b=zb-2.0: np.interp(a + s * (b - a), z_h, cx_h),
        )
        shaft_parts.append(
            gc_bay.build_core_manifold(n_theta=96, n_z=120, rib_count=int((zb - za) / 7.5), rib_depth=1.15)
        )

    def _turned_bronze_collar(cx_c: float, cz_c: float, rx_c: float, ry_c: float, hh_c: float = 5.5) -> mf.Manifold:
        """Crisp multi-tiered turned architectural bronze collar molding (replaces chunky beaded rings!)."""
        sy_c = ry_c / max(1e-4, rx_c)
        return dg.revolve_profile_rz(
            [
                (0.0, -hh_c), (rx_c * 0.84, -hh_c), (rx_c * 1.04, -hh_c * 0.76), (rx_c * 0.93, -hh_c * 0.42),
                (rx_c * 1.08, -hh_c * 0.16), (rx_c * 1.08, hh_c * 0.16), (rx_c * 0.93, hh_c * 0.42),
                (rx_c * 1.04, hh_c * 0.76), (rx_c * 0.84, hh_c), (0.0, hh_c),
            ],
            segs=72, scale_x=1.0, scale_y=sy_c,
        ).translate([cx_c, 0.0, cz_c])

    cx_268 = float(np.interp(268.0, z_h, cx_h))
    mid_col = _turned_bronze_collar(0.0, 0.0, rx_c=15.6, ry_c=13.2, hh_c=10.5).rotate([0.0, 22.0, 0.0]).translate([cx_268, 0.0, 268.0])
    bot_col = _turned_bronze_collar(float(np.interp(86.0, z_h, cx_h)), 86.0, rx_c=18.2, ry_c=15.2, hh_c=5.5)
    shaft_parts.extend([mid_col, bot_col])

    # --- SHARP-ARRIS 10-FLUTE ARCHITECTURAL COLUMN + MULTI-TIERED TURNED BRONZE COLLARS + POINTED LANGET ---
    fluted_col = lego.build_sharp_arris_fluted_barrel(
        z0=476.0, z1=648.0, rx=15.8, ry=15.0,
        cx_fn=lambda s: np.interp(476.0 + s * 172.0, z_h, cx_h),
        n_flutes=10, flute_depth_mm=2.3, waist_pinch=0.05, n_theta=192, n_z=48,
    )
    col_476 = _turned_bronze_collar(float(np.interp(476.0, z_h, cx_h)), 476.0, rx_c=18.8, ry_c=16.2, hh_c=5.6)
    col_546 = _turned_bronze_collar(4.8, 546.0, rx_c=19.0, ry_c=17.0, hh_c=5.2)
    col_638 = _turned_bronze_collar(4.8, 638.0, rx_c=18.8, ry_c=16.4, hh_c=4.8)
    col_650 = _turned_bronze_collar(4.8, 650.0, rx_c=18.0, ry_c=15.4, hh_c=4.2)
    cx_460 = float(np.interp(460.0, z_h, cx_h))
    langet_apron = dg.make_beveled_xz_cutter(
        [(cx_460 - 15.2, 476.0), (cx_460 + 15.2, 476.0), (cx_460 + 12.0, 460.0), (cx_460, 442.0), (cx_460 - 12.0, 460.0)],
        half_depth_y=15.0, bevel_out=-2.4, bevel_y=2.8,
    )
    langet_keel = dg.sweep_3d_sculpted_arm(
        np.array([[cx_460, 0.0, 476.0], [cx_460, 0.0, 458.0], [cx_460, 0.0, 441.5]]),
        np.array([3.2, 2.2, 0.7]), np.array([16.6, 15.6, 12.0]), profile="gothic_keel",
    )

    # --- TWO-TIER GOTHIC WINGED-CLAW POMMEL w/ FURTHER INWARD-TAPERED LOWER NEEDLE CLAWS! ---
    claw_l = dg.sample_bezier_3d([4.8, 0.0, 78.0], [-30.0, 0.0, 72.0], [-56.0, 0.0, 40.0], [-8.5, 0.0, 0.3], 42)
    claw_r = dg.sample_bezier_3d([4.8, 0.0, 78.0], [40.0, 0.0, 72.0], [66.0, 0.0, 40.0], [18.5, 0.0, 0.3], 42)
    pom_cusp = dg.revolve_profile_rz(
        [(0.0, 46.0), (0.6, 49.0), (5.2, 60.0), (12.0, 73.0), (15.4, 80.0), (0.0, 80.0)], segs=8
    ).translate([4.8, 0.0, 0.0])
    horn_l = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([-11.0, 0.0, 77.0], [-24.0, 0.0, 74.0], [-36.0, 0.0, 78.0], [-43.5, 0.0, 88.5], 18),
        np.linspace(5.6, 0.65, 18), np.linspace(5.2, 0.60, 18), profile="gothic_keel",
    )
    horn_r = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([21.0, 0.0, 77.0], [34.0, 0.0, 74.0], [46.0, 0.0, 78.0], [53.5, 0.0, 88.5], 18),
        np.linspace(5.6, 0.65, 18), np.linspace(5.2, 0.60, 18), profile="gothic_keel",
    )
    pom = dg.batch_union([
        pom_cusp, horn_l, horn_r,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(12.4, 0.55, 42), np.linspace(10.0, 0.55, 42), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(12.6, 0.55, 42), np.linspace(10.0, 0.55, 42), profile="gothic_keel"),
    ])

    # --- SLENDER FLAT-FACETED 4-PLANE DIAMOND SPEARHEAD + FLARED SOCKET NECK! ---
    spear_zs = np.array([654.0, 666.0, 682.0, 704.0, 726.0, 746.0, 764.0])
    spear_hw = np.array([9.4, 14.2, 13.0, 10.4, 7.4, 4.2, 0.30])
    spear = dg.build_sculpted_blade(
        654.0, 110.0,
        lambda u: (
            4.8 - float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8 + float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8,
            10.8 * (1.0 - 0.82 * (u ** 0.90)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=84, edge_half_t=0.45,
    )
    sp_ridge = dg.sweep_3d_sculpted_arm(
        np.column_stack([np.full(26, 4.8), np.zeros(26), np.linspace(658.0, 762.5, 26)]),
        np.linspace(2.4, 0.30, 26), np.linspace(11.4, 1.2, 26), profile="gothic_keel",
    )
    spear_bolster = dg.revolve_profile_rz(
        [(0.0, 648.0), (17.2, 648.0), (10.6, 652.5), (9.8, 655.5), (15.0, 659.5), (12.0, 662.5), (0.0, 662.5)],
        segs=64, scale_x=1.0, scale_y=0.84,
    ).translate([4.8, 0.0, 0.0])

    # --- C²-SMOOTH OUTER CRESCENT BLADE + SILKY 64-POINT SMOOTH GOTHIC KIDNEY WINDOWS! ---
    z_out_k = np.array([435, 456, 480, 510, 545, 589, 633, 668, 698, 722, 744], dtype=np.float64)
    x_out_k = np.array([54.0, 95.5, 120.5, 139.0, 152.5, 158.0, 152.5, 139.0, 119.5, 95.5, 53.0], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    z_in_k = np.array([435, 448, 464, 482, 502, 526, 550, 570, 589, 608, 628, 652, 676, 696, 714, 730, 744], dtype=np.float64)
    x_in_k = np.array([53.5, 61.0, 69.5, 76.0, 75.0, 71.0, 58.0, 18.0, 18.0, 18.0, 58.0, 71.0, 75.0, 76.0, 69.5, 60.5, 52.5], dtype=np.float64)
    z_dense = np.linspace(435.0, 744.0, 136)
    outer_c = np.column_stack([np.clip(cs_out(z_dense), 52.0, 159.0), z_dense])
    inner_c = np.column_stack([np.interp(z_dense, z_in_k, x_in_k), z_dense])

    ts = np.linspace(0.0, 1.0, len(z_dense))
    t_in = 7.4 + 8.8 * np.exp(-(((ts - 0.50) / 0.22) ** 2))
    t_md = 6.2 + 6.0 * np.exp(-(((ts - 0.50) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        inner_c, outer_c, t_in, t_md, thick_edge=0.58, hollow_k=0.56, add_edge_fuller_step=True, pinch_guard=True
    )

    # SILKY 64-POINT SMOOTH SWEEPING GOTHIC D/KIDNEY CUTOUTS (ZERO POLYGONAL KINKS!)
    def _smooth_gothic_kidney(z_lo: float, z_hi: float, x_in_v: float, x_out_v: float, bow_out: float, bow_in: float) -> List[Tuple[float, float]]:
        # Parameterize smooth teardrop/kidney closed loop around angle t in [0..2*pi) -> ZERO abrupt polygon jump!
        zc_k = 0.5 * (z_lo + z_hi)
        hz_k = 0.5 * (z_hi - z_lo)
        xc_k = 0.5 * (x_in_v + x_out_v)
        hx_k = 0.5 * (x_out_v - x_in_v)
        t_ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        # Smooth oval-crescent: outer arc (+cos) bows convex outward; inner arc (-cos) curves gracefully like a Gothic D!
        ct = np.cos(t_ang)
        st = np.sin(t_ang)
        # Sharpen top & bottom cusps cleanly (`sign(st)*|st|^0.86`) while keeping 100% smooth curves!
        z_pts = zc_k + hz_k * np.sign(st) * (np.abs(st) ** 0.86)
        # Shift x outward in middle (`(1 - st^2)`) to match concentric outer blade sweep!
        x_bow = bow_out * (1.0 - st * st) * np.maximum(0.0, ct) - bow_in * (1.0 - st * st) * np.maximum(0.0, -ct)
        # Also pull cusp tips slightly inward so crescent hugs blade curve naturally
        x_curve = -5.5 * (st * st)
        x_pts = xc_k + hx_k * ct + x_bow + x_curve
        return [(float(x), float(z)) for x, z in zip(x_pts, z_pts)]

    k_lo_poly = _smooth_gothic_kidney(524.0, 577.0, x_in_v=84.0, x_out_v=116.5, bow_out=6.5, bow_in=-2.0)
    k_hi_poly = _smooth_gothic_kidney(599.0, 654.0, x_in_v=84.0, x_out_v=116.5, bow_out=6.5, bow_in=-2.0)
    cuts_lo = lego.build_double_terrace_pierced_window(k_lo_poly, blade_half_y=11.0, terrace_expand_mm=2.4, terrace_depth_mm=2.2, through_bevel_out=2.6, through_bevel_y=3.4)
    cuts_hi = lego.build_double_terrace_pierced_window(k_hi_poly, blade_half_y=11.0, terrace_expand_mm=2.4, terrace_depth_mm=2.2, through_bevel_out=2.6, through_bevel_y=3.4)

    bridge_spine = dg.sweep_3d_sculpted_arm(
        np.array([[22.0, 0.0, 588.0], [68.0, 0.0, 588.0], [108.0, 0.0, 588.0], [134.0, 0.0, 588.0]]),
        np.array([3.6, 2.6, 1.8, 0.7]), np.array([11.4, 9.0, 7.4, 3.6]), profile="gothic_keel",
    )

    # --- RECESSED BRONZE CHEEK PANELS + CARVED BAROQUE SCROLLWORK/FOLIATE RELIEF BOSS! ---
    cx_s, cz_s, hy_s = 4.8, 588.5, 17.6
    cruc_poly = [
        (cx_s, cz_s + 32.0), (cx_s - 13.0, cz_s + 16.0), (cx_s - 34.0, cz_s + 5.5),
        (cx_s - 41.0, cz_s + 12.0), (cx_s - 58.0, cz_s + 3.0),
        (cx_s - 41.0, cz_s - 7.5), (cx_s - 34.0, cz_s - 2.0), (cx_s - 13.0, cz_s - 16.0),
        (cx_s, cz_s - 32.0), (cx_s + 14.0, cz_s - 16.0), (cx_s + 44.0, cz_s - 5.5),
        (cx_s + 51.0, cz_s - 12.0), (cx_s + 70.0, cz_s),
        (cx_s + 51.0, cz_s + 12.0), (cx_s + 44.0, cz_s + 5.5), (cx_s + 14.0, cz_s + 16.0),
    ]
    cruc_raw = dg.make_beveled_xz_cutter(cruc_poly, half_depth_y=hy_s, bevel_out=-2.4, bevel_y=3.2)
    # Carve 4 recessed bronze spandrel cheek pockets so the raised Baroque C-scrolls pop with dramatic dark contrast!
    sp_cuts: List[mf.Manifold] = []
    for sx, sz in ((+1.0, +1.0), (+1.0, -1.0), (-1.0, +1.0), (-1.0, -1.0)):
        sp_p = [(cx_s + sx * 4.0, cz_s + sz * 4.0), (cx_s + sx * 22.0, cz_s + sz * 4.0), (cx_s + sx * 4.0, cz_s + sz * 20.0)]
        if sx * sz < 0:
            sp_p = sp_p[::-1]
        sc = mf.Manifold.extrude(mf.CrossSection([sp_p]), 4.2).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_s + 1.6, 0.0])
        sp_cuts.extend([sc, dg.mirror_y(sc)])
    cruc_carved = dg.batch_diff(cruc_raw, sp_cuts)

    # Rich layered Baroque scrollwork & foliate tendrils radiating seamlessly across boss, blade throat & beak!
    baroque_scrolls: List[mf.Manifold] = [cruc_carved]
    for sz in (+1.0, -1.0):
        baroque_scrolls.append(
            lego.draw_splayed_gothic_filigree_wing(
                cx_s + 6.0, cz_s + sz * 4.0, y_face=hy_s * 0.80,
                reach_x=58.0, reach_z=24.0, dir_x=+1.0, dir_z=sz, thick_start=3.6, bilateral=True,
            )
        )
        baroque_scrolls.append(
            lego.draw_splayed_gothic_filigree_wing(
                cx_s - 4.0, cz_s + sz * 4.0, y_face=hy_s * 0.80,
                reach_x=48.0, reach_z=20.0, dir_x=-1.0, dir_z=sz, thick_start=3.4, bilateral=True,
            )
        )
    baroque_scrolls.append(
        dg.sweep_3d_sculpted_arm(
            np.array([[cx_s - 59.0, 0.0, cz_s + 3.0], [cx_s, 0.0, cz_s], [cx_s + 71.0, 0.0, cz_s]]),
            np.array([1.2, 3.4, 1.1]), np.array([7.6, hy_s + 3.8, 7.2]), profile="gothic_keel",
        )
    )
    baroque_scrolls.append(
        dg.sweep_3d_sculpted_arm(
            np.array([[cx_s, 0.0, cz_s - 34.0], [cx_s, 0.0, cz_s], [cx_s, 0.0, cz_s + 34.0]]),
            np.array([1.2, 3.4, 1.2]), np.array([15.2, hy_s + 3.8, 15.2]), profile="gothic_keel",
        )
    )
    baroque_boss = dg.batch_union(baroque_scrolls)

    # --- REFINED CROW-BEAK ROOT CURVE + STEPPED DORSAL BEVEL/FULLER ---
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 626.0], [-10.0, 0.0, 626.0], [-20.0, 0.0, 631.0], [-28.0, 0.0, 636.5], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-28.0, 0.0, 636.5], [-31.0, 0.0, 629.0], [-34.0, 0.0, 624.5], [-37.0, 0.0, 623.5], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-37.0, 0.0, 623.5], [-82.0, 0.0, 623.0], [-126.0, 0.0, 594.0], [-152.0, 0.0, 526.0], 28)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 577.0], [-42.0, 0.0, 585.0], [-98.0, 0.0, 571.0], [-151.0, 0.0, 527.0], 40)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(
        beak_top[:nb], beak_bot[:nb],
        11.8 * (1.0 - 0.88 * tb) + 0.65, 9.4 * (1.0 - 0.86 * tb) + 0.60,
        thick_edge=0.60, hollow_k=0.50, add_edge_fuller_step=True, pinch_guard=True,
    )
    beak_fuller_rib = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([-18.0, 0.0, 616.0], [-56.0, 0.0, 614.0], [-104.0, 0.0, 594.0], [-146.0, 0.0, 533.0], 28),
        np.linspace(3.4, 0.60, 28), np.linspace(11.6, 1.5, 28), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_fuller_rib])

    head = dg.batch_diff(
        dg.batch_union([blade_raw, bridge_spine, baroque_boss, back_beak]),
        [*cuts_lo, *cuts_hi],
    )
    return dg.batch_union([
        pom, *shaft_parts, fluted_col, col_476, col_546, col_638, col_650,
        langet_apron, langet_keel, spear_bolster, spear, sp_ridge, head,
    ])


def build_a1_v3_r3() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V3_R3 — Museum 9.0+ Finalist (from 2-0 sweeping 94.8%-IoU V3_R2!):
    Directly executes ALL 6 micro-fixes from V3_R2 Full & PartMacro Judges:
      1. CHUNKY RECTILINEAR INTERLOCKING DWARVEN FRETWORK (`bar_w=4.4mm` flat-topped beveled straps)
         inside socket & langet + RIVETED STEPPED FLANGE bridging socket to cheek plate + sharper
         2-tier stepped top/bottom socket caps!
      2. TRIM UPPER BLADE-CHEEK NOTCH EXCESS (fixes BLUE diff!) + CONTINUOUS RAISED CHEEK-PLATE
         BORDER MOLDING + WIDER DEEPER CHAMFERED DIAMOND FRAME + ZERO HORN-TIP WAVE!
      3. RAISE UPPER-LEFT ANVIL POLL CORNER (fills RED diff!) + CRISP FLAT ANVIL FACE seating a
         RAZOR-SHARP 4-FACETED PYRAMIDAL SPIKE flush (ZERO soft tapered wedge transition!) +
         sharper stepped poll-to-socket collar!
      4. SUBTLE ARCHITECTURAL FLUTING ON UPPER WOOD SHAFT (`Z=374..488`) + TAUT BROAD FLAT
         CRISS-CROSS LEATHER STRAPS (`strap_crown=0.06`, deep 1.6mm tuck seams)!
    """
    from scipy.interpolate import CubicSpline

    # 1. Crisp Flat-Front 3-Tier Octagonal Anvil Pommel (`Z = 0..108`)
    pom = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.6, 1.0), (27.5, 42.0),
            (25.2, 44.5), (25.2, 46.5),
            (36.9, 58.0), (36.9, 86.0),
            (26.5, 98.0), (23.8, 102.0), (23.8, 114.0), (0.0, 114.0),
        ],
        scale_x=1.0, scale_y=0.88,
    )

    # 2 & 3. BROAD FLAT CRISS-CROSS STITCHED LEATHER GRIP + SUBTLY FLUTED UPPER WOOD SHAFT!
    haft = dg.revolve_profile_rz(
        [(0.0, 104.0), (22.3, 104.0), (22.3, 678.0), (0.0, 678.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    # Subtle architectural 12-flute wood-grain channeling along bare upper shaft (`Z=374..488`)!
    upper_shaft_flutes = lego.build_sharp_arris_fluted_barrel(
        z0=374.0, z1=488.0, rx=22.4, ry=19.8, n_flutes=12, flute_depth_mm=0.85, waist_pinch=0.0, n_theta=144, n_z=32
    )
    gc_lo = dg.DaggerGripCarrier(122.0, 214.0, rx_mid=22.6, ry_mid=20.0, waist_pinch=0.0)
    gc_hi = dg.DaggerGripCarrier(236.0, 354.0, rx_mid=22.6, ry_mid=20.0, waist_pinch=0.0)
    grip_lo = lego.build_analytical_wrapped_leather_grip(
        gc_lo, style="crisscross", n_wraps=2.5, groove_depth_mm=1.60, strap_crown_mm=0.06,
        stitch_depth_mm=0.30, n_theta=200, n_z=130, z_margin_mm=0.8,
    )
    grip_hi = lego.build_analytical_wrapped_leather_grip(
        gc_hi, style="crisscross", n_wraps=3.0, groove_depth_mm=1.60, strap_crown_mm=0.06,
        stitch_depth_mm=0.30, n_theta=200, n_z=150, z_margin_mm=0.8,
    )

    bands: List[mf.Manifold] = []
    for zb, rw, hh in ((117.0, 25.4, 13.0), (225.0, 26.2, 20.0), (364.0, 26.4, 20.0), (496.0, 25.8, 15.0)):
        b_ring = dg.revolve_profile_rz(
            [(0.0, -hh*0.5), (rw - 2.2, -hh*0.5), (rw, -hh*0.5 + 2.2), (rw, hh*0.5 - 2.2), (rw - 2.2, hh*0.5), (0.0, hh*0.5)],
            segs=48, scale_x=1.0, scale_y=0.89,
        ).translate([0.0, 0.0, zb])
        if hh >= 18.0:
            for dz in (-4.4, +4.4):
                ch = dg.revolve_profile_rz([(rw - 1.4, -1.3), (rw + 2.0, -1.3), (rw + 2.0, 1.3), (rw - 1.4, 1.3)], segs=48, scale_x=1.0, scale_y=0.89).translate([0.0, 0.0, zb + dz])
                b_ring = dg.batch_diff(b_ring, [ch])
        bands.append(b_ring)

    # 4 & 5. CHUNKY RECTILINEAR INTERLOCKING DWARVEN FRETWORK + RIVETED CHEEK FLANGE + CRISP STEPPED CAPS!
    langet_raw = dg.make_beveled_xz_cutter(
        [(-27.2, 504.0), (27.2, 504.0), (27.2, 574.0), (-27.2, 574.0)],
        half_depth_y=25.0, bevel_out=-2.8, bevel_y=3.2,
    )
    l_rec = mf.Manifold.cube([38.0, 8.2, 50.0], center=True).translate([0.0, 25.0, 540.0])  # floor y = 20.9
    langet = dg.batch_diff(langet_raw, [l_rec, dg.mirror_y(l_rec)])

    sock_raw = dg.make_beveled_xz_cutter(
        [(-31.2, 574.0), (31.2, 574.0), (31.2, 673.0), (-31.2, 673.0)],
        half_depth_y=28.2, bevel_out=-3.8, bevel_y=4.2,
    )
    s_rec = mf.Manifold.cube([38.0, 8.6, 78.0], center=True).translate([0.0, 28.2, 624.0])  # floor y = 23.9
    socket = dg.batch_diff(sock_raw, [s_rec, dg.mirror_y(s_rec)])

    # Crisp bottom socket collar + sharper 2-tier stepped octagonal top cap (`Z=670..684.5`)!
    bot_sock_cap = _make_oct_prism_flat_front(
        [(0.0, 570.0), (30.2, 570.0), (32.8, 573.0), (32.8, 577.5), (30.0, 580.0), (0.0, 580.0)],
        scale_x=1.0, scale_y=0.90,
    )
    top_cap = _make_oct_prism_flat_front(
        [(0.0, 670.0), (31.0, 670.0), (33.0, 673.0), (33.0, 677.5), (27.8, 679.5), (27.8, 682.0), (22.5, 684.5), (0.0, 684.5)],
        scale_x=1.0, scale_y=0.90,
    )
    # Riveted stepped flange collars bridging socket to BOTH cheek plate (+X) AND anvil poll (-X)!
    flange_r = dg.make_beveled_xz_cutter(
        [(27.0, 584.0), (39.5, 588.0), (39.5, 666.0), (27.0, 670.0)],
        half_depth_y=25.4, bevel_out=-2.8, bevel_y=3.2,
    )
    flange_l = dg.make_beveled_xz_cutter(
        [(-39.5, 591.0), (-27.0, 586.0), (-27.0, 668.0), (-39.5, 664.0)],
        half_depth_y=26.2, bevel_out=-2.8, bevel_y=3.2,
    )

    # CHUNKY FLAT-TOPPED INTERLOCKING DWARVEN BRAID (`bar_w=4.4`, `beveled_bar`, deeply embedded -> 0 open edges!)
    ornaments: List[mf.Manifold] = [bot_sock_cap, flange_r, flange_l]
    for sy in (+1.0, -1.0):
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -18.0, 18.0, z_center=624.0, half_h=37.5, y_base=25.4, sy=sy,
                n_strands=3, n_cycles=1.75, weave_amp_mm=1.65, ribbon_w=4.6, ribbon_thk=3.0,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -17.8, 17.8, z_center=540.0, half_h=23.5, y_base=22.4, sy=sy,
                n_strands=3, n_cycles=1.25, weave_amp_mm=1.55, ribbon_w=4.4, ribbon_thk=2.8,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        # Centered bottom langet rivet + 4 flange rivets on BOTH left & right socket buttress flanges!
        ornaments.append(
            dg.revolve_profile_rz([(0.0, -2.0), (2.6, -2.0), (2.6, 0.8), (1.8, 2.3), (0.0, 2.9)], segs=12)
            .rotate([90.0 * (-sy), 0.0, 0.0]).translate([0.0, sy * 24.6, 509.5])
        )
        for rx_f, yr_f in ((33.5, 25.0), (-33.5, 25.8)):
            for zr in (598.0, 656.0):
                ornaments.append(
                    dg.revolve_profile_rz([(0.0, -2.0), (2.5, -2.0), (2.5, 0.9), (1.6, 2.2), (0.0, 2.8)], segs=8)
                    .rotate([90.0 * (-sy), 0.0, 0.0]).translate([rx_f, sy * yr_f, zr])
                )

    # 6 & 7. ULTRA-CLEAN BEARDED BLADE (ZERO HORN WAVE!) + TRIMMED UPPER CHEEK + CONTINUOUS RAISED BORDER + WIDE DIAMOND BEZEL!
    z_out_k = np.array([451, 470, 495, 520, 549, 578, 606, 634, 663, 690, 710, 720], dtype=np.float64)
    x_out_k = np.array([107.5, 124.5, 141.2, 154.0, 164.2, 171.4, 175.2, 174.8, 170.6, 163.8, 157.8, 153.6], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    z_in_k = np.array([451, 464, 473, 492, 511, 530, 549, 568, 587, 606, 625, 644, 663, 682, 701, 714, 720], dtype=np.float64)
    x_in_k = np.array([102.0, 101.0, 98.0, 88.5, 84.2, 95.5, 99.0, 93.3, 73.5, 22.0, 22.0, 22.0, 22.0, 103.5, 129.5, 141.5, 147.0], dtype=np.float64)
    zd = np.linspace(451.0, 720.0, 136)
    in_c = np.column_stack([np.interp(zd, z_in_k, x_in_k), zd])
    out_c = np.column_stack([np.clip(cs_out(zd), 106.0, 176.0), zd])
    ts = np.linspace(0.0, 1.0, len(zd))
    t_in = 8.4 + 10.0 * np.exp(-(((ts - 0.62) / 0.24) ** 2))
    t_md = 6.8 + 6.6 * np.exp(-(((ts - 0.62) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        in_c, out_c, t_in, t_md, thick_edge=0.70, hollow_k=0.44, add_edge_fuller_step=True, pinch_guard=True
    )

    # Trimmed upper cheek corner (`(96, 667)` -> ZERO BLUE notch excess!) + Continuous raised cheek perimeter border!
    cheek_poly = [(22.0, 587.0), (96.0, 583.0), (129.0, 627.3), (96.0, 668.0), (22.0, 666.0)]
    cheek_raw = dg.make_beveled_xz_cutter(cheek_poly, half_depth_y=19.2, bevel_out=-5.2, bevel_y=5.6)
    cheek_in_poly = [(33.0, 596.0), (92.0, 593.0), (116.0, 627.3), (92.0, 659.0), (33.0, 657.0)]
    ch_rec = mf.Manifold.extrude(mf.CrossSection([cheek_in_poly]), 5.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 20.6, 0.0])
    cheek_plate = dg.batch_diff(cheek_raw, [ch_rec, dg.mirror_y(ch_rec)])
    # Continuous raised perimeter molding framing the cheek plate cleanly on BOTH ±Y faces!
    ch_rims: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        rp = np.array([[32.0, sy*18.6, 594.0], [93.0, sy*18.4, 591.0], [118.0, sy*18.0, 627.3], [93.0, sy*18.4, 661.0], [32.0, sy*18.6, 659.0], [32.0, sy*18.6, 594.0]])
        ch_rims.append(dg.sweep_3d_sculpted_arm(rp, 2.8, 3.0, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    # Wider, deeper 45°-chamfered Diamond Bezel framing crisp through-cut diamond window!
    xc_d, zc_d = 98.4, 627.3
    d_bez = [(xc_d, zc_d - 24.5), (xc_d + 26.0, zc_d), (xc_d, zc_d + 24.5), (xc_d - 26.0, zc_d)]
    d_in = [(xc_d, zc_d - 13.0), (xc_d + 14.2, zc_d), (xc_d, zc_d + 13.0), (xc_d - 14.2, zc_d)]
    d_bezel = dg.make_beveled_xz_cutter(d_bez, half_depth_y=21.8, bevel_out=-4.4, bevel_y=5.0)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=48.0, bevel_out=3.2, bevel_y=4.0)
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, *ch_rims, d_bezel]), [d_cut])

    # 8. MONOLITHIC HEAVY FORGE-CHAMFERED ANVIL POLL (RAISED UPPER-LEFT CORNER!) + FLAT FACE SEATING 4-FACETED PYRAMID SPIKE!
    poll_neck = dg.make_beveled_xz_cutter(
        [(-62.0, 595.0), (-24.0, 595.0), (-24.0, 662.0), (-62.0, 662.0)],
        half_depth_y=24.6, bevel_out=-4.6, bevel_y=5.0,
    )
    # Raised upper-left corner `(-103, 665)` eliminates RED upper-left anvil deficit; dead-flat outer left anvil face at x = -104!
    anvil_poly = [
        (-99.0, 587.0), (-61.0, 587.0), (-56.0, 594.0), (-56.0, 661.0),
        (-61.0, 668.0), (-99.0, 668.0), (-104.0, 660.0), (-104.0, 595.0),
    ]
    anvil_block = dg.make_beveled_xz_cutter(anvil_poly, half_depth_y=29.2, bevel_out=-6.4, bevel_y=6.8)
    # Crisp flat-faced stepped anvil seat (`x=-108..-100`) seating a pure straight-faceted 4-sided pyramidal spike (`x=-107..-168.5`)!
    anvil_seat = dg.make_beveled_xz_cutter(
        [(-108.0, 601.0), (-100.0, 601.0), (-100.0, 654.0), (-108.0, 654.0)],
        half_depth_y=24.2, bevel_out=-2.4, bevel_y=2.8,
    )
    sp_base = np.array([[-106.5, -22.0, 602.5], [-106.5, +22.0, 602.5], [-106.5, +22.0, 653.5], [-106.5, -22.0, 653.5]])
    sp_tip = np.array([[-168.5, -0.45, 629.6], [-168.5, +0.45, 629.6], [-168.5, +0.45, 630.4], [-168.5, -0.45, 630.4]])
    rear_spike = dg.loft_rings_manifold([sp_base, sp_tip], cap_ends=True, name="a1_pyramid_spike")
    poll = dg.batch_union([poll_neck, anvil_block, anvil_seat, rear_spike])

    return dg.batch_union([
        pom, haft, upper_shaft_flutes, grip_lo, grip_hi, *bands, langet, socket, top_cap, *ornaments, blade, poll
    ])


# ==============================================================================
# ROUND 4 — THE `9.0+ / 10` MUSEUM MASTERPIECE PUSH (`V3_R4` ON S2, A1, A2!)
# ==============================================================================
def _build_dwarven_z_keywork_frieze(
    x0: float, x1: float, zc: float, hh: float, y_floor: float, sy: float, n_cells: int = 4,
    bar_w: float = 4.6, bar_h: float = 3.4, over_step: float = 1.25,
) -> mf.Manifold:
    """
    TRUE INTERLOCKING ANGULAR DWARVEN Z-KNOT / KEY-FRETWORK FRIEZE (Museum Weta Relief — BUG-FIXED!):
    Uses clean individual non-degenerate straight beveled segments (`_seg`) with mitered overlap
    extensions so Manifold3D ALWAYS preserves 100% of every squared Z-meander ribbon (asserted > 0 tris!).
    """
    parts: List[mf.Manifold] = []
    face_n = (0.0, float(sy), 0.0)
    span = (x1 - x0 - 4.0)
    cw = span / max(1, n_cells)
    xs0 = x0 + 2.0

    def _seg(p0: Tuple[float, float, float], p1: Tuple[float, float, float], extend: float = 1.2) -> mf.Manifold:
        a = np.asarray(p0, dtype=np.float64)
        b = np.asarray(p1, dtype=np.float64)
        d = b - a
        L = float(np.linalg.norm(d))
        if L < 0.2:
            return mf.Manifold()
        u = d / L
        a_e = a - u * extend
        b_e = b + u * extend
        pts = np.vstack([a_e, 0.5 * (a_e + b_e), b_e])
        return lego.sweep_flat_face_celtic_ribbon(
            pts, face_n, width_mm=bar_w, thk_mm=bar_h, profile="beveled_bar", n_profile=16
        )

    y_hi = sy * (y_floor + over_step)
    y_lo = sy * (y_floor - over_step * 0.35)
    y_mid = sy * (y_floor + over_step * 0.45)

    for i in range(n_cells):
        xa = xs0 + i * cw
        x_q1 = xa + 0.24 * cw
        xm = xa + 0.50 * cw
        x_q3 = xa + 0.76 * cw
        xb = xa + cw
        ya = y_hi if (i % 2 == 0) else y_lo
        yb = y_lo if (i % 2 == 0) else y_hi

        # Squared Dwarven Z-meander strand A: flat top-left -> diagonal through center -> flat bottom-right
        parts.append(_seg((xa, y_mid, zc + hh), (x_q1, y_mid, zc + hh)))
        parts.append(_seg((x_q1, y_mid, zc + hh), (xm, ya, zc)))
        parts.append(_seg((xm, ya, zc), (x_q3, y_mid, zc - hh)))
        parts.append(_seg((x_q3, y_mid, zc - hh), (xb, y_mid, zc - hh)))

        # Opposing interlocked S-meander strand B: flat bottom-left -> diagonal through center -> flat top-right
        parts.append(_seg((xa, y_mid, zc - hh), (x_q1, y_mid, zc - hh)))
        parts.append(_seg((x_q1, y_mid, zc - hh), (xm, yb, zc)))
        parts.append(_seg((xm, yb, zc), (x_q3, y_mid, zc + hh)))
        parts.append(_seg((x_q3, y_mid, zc + hh), (xb, y_mid, zc + hh)))

        # Vertical key-step bar locking each squared Z-meander cell into a continuous Khazad-dum fretwork!
        if i > 0:
            parts.append(_seg((xa, y_hi, zc - hh * 0.58), (xa, y_hi, zc + hh * 0.58), extend=0.8))

    res = dg.batch_union([p for p in parts if not p.is_empty()])
    assert res.num_tri() > 1000, f"Dwarven Z-keywork frieze unexpectedly empty ({res.num_tri()} tris)!"
    return res


def build_s2_v3_r4() -> mf.Manifold:
    """
    S2_Dwarven_Runic_Greatsword V3_R4 — PUSHING OUR 8.3/10 (`95.6%` IoU) 3-WAY CHAMP PAST 9.0+!
    Directly executes ALL 4 remaining micro-gaps named by BOTH V3_R3 Blind Judges:
      1. RAZOR-POINTED OCTAGONAL BIPYRAMID POMMEL APEX (`z=0.0` crisp 0.25mm apex + sharp planar
         facet bevels + crisp stepped octagonal collar seat!).
      2. DENSER, PLUMPER OVERLAPPING CRISS-CROSS DIAMOND LEATHER STRAPS (`n_wraps=3.8, groove=1.85,
         crown=0.34, stitch=0.32`) framed by crisp multi-tiered bronze ferrules!
      3. THICKER ARCHITECTURAL CROSSGUARD ARMS (`hh=25.5`) + LARGER BOLDER CENTRAL FACETED OCTAGONAL
         HUB (`R=39.5`) & BOSS (`R=26.0`, deep sunken diamond facet!) + TRUE INTERLOCKING OVER-UNDER
         DWARVEN Z-KEYWORK FRIEZE inside deeply chamfered pockets + heavy flared octagonal hammerhead caps!
      4. STEPPED ARCHITECTURAL RICASSO SIDE-PILLARS (ELIMINATES spiky side-ears -> crisp horizontal
         stepped plinth caps framing the straight 52° gable & pixel-exact diamond window!).
      5. Razor-flat 3-plane forged steel blade w/ hardened fuller edge ridges into the 4-plane diamond tip!
    """
    # 1. RAZOR-POINTED FLAT-FRONT 8-SIDED BIPYRAMID POMMEL (`Z = 0..108`, crisp 0.25mm pointed apex!)
    pom_core = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.25, 0.25), (15.5, 13.0), (32.0, 26.5), (44.4, 37.5),
            (44.4, 57.5), (27.2, 81.5), (24.4, 91.5), (24.4, 108.0), (0.0, 108.0),
        ],
        scale_x=1.0, scale_y=0.80,
    )
    # Crisp flat-beveled octagonal relief boss + sharp sunken inner octagonal bezel on flat ±Y pommel faces!
    pom_med = dg.make_beveled_xz_cutter(
        [(19.5 * math.cos(math.radians(22.5 + 45.0 * k)), 47.5 + 19.5 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)],
        half_depth_y=37.0, bevel_out=-4.2, bevel_y=4.6,
    )
    pom = dg.batch_union([pom_core, pom_med])

    col_bot = dg.revolve_profile_rz(
        [
            (0.0, 88.0), (24.2, 88.0), (28.0, 91.0), (28.0, 95.5), (25.2, 97.8),
            (27.8, 100.8), (27.8, 105.5), (25.0, 108.5), (0.0, 108.5),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    # 2. DENSER, PLUMPER OVERLAPPING CRISS-CROSS DIAMOND LEATHER GRIP (`n_wraps=3.8, groove=1.85, crown=0.34`)!
    haft = dg.revolve_profile_rz(
        [(0.0, 96.0), (24.6, 96.0), (24.6, 336.0), (0.0, 336.0)],
        segs=64, scale_x=1.0, scale_y=0.84,
    )
    gc = dg.DaggerGripCarrier(
        106.0, 294.0, rx_mid=25.4, ry_mid=21.2, waist_pinch=0.0,
        rx_fn=lambda s: 25.0 + 0.7 * np.sin(np.pi * s) + 1.4 * np.maximum(0.0, (s - 0.80) / 0.20),
        ry_fn=lambda s: 21.0 + 0.6 * np.sin(np.pi * s) + 1.1 * np.maximum(0.0, (s - 0.80) / 0.20),
    )
    grip_leather = lego.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=3.8, groove_depth_mm=1.85, strap_crown_mm=0.34,
        stitch_depth_mm=0.34, n_theta=224, n_z=200, z_margin_mm=1.0,
    )
    col_top = dg.revolve_profile_rz(
        [
            (0.0, 285.0), (25.4, 285.0), (29.0, 288.5), (29.0, 293.8), (26.4, 296.5),
            (32.0, 300.5), (32.8, 309.5), (30.2, 316.0), (0.0, 316.0),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    # 3. THICKER CROSSGUARD ARMS + TRUE INTERLOCKING DWARVEN Z-KEYWORK + LARGER OCTAGONAL HUB + HEAVY ENDCAPS!
    zc_g = 342.0
    hh_arm = 25.5
    hy_g = 22.2
    arm_rect = [(-124.0, zc_g - hh_arm), (124.0, zc_g - hh_arm), (124.0, zc_g + hh_arm), (-124.0, zc_g + hh_arm)]
    guard_beam_raw = dg.make_beveled_xz_cutter(arm_rect, half_depth_y=hy_g, bevel_out=-3.0, bevel_y=3.4)

    rec_cuts: List[mf.Manifold] = []
    weave_parts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        x_in, x_out = (40.0, 118.0) if sx > 0 else (-118.0, -40.0)
        # Cleanly chamfered deep architectural recess pocket (beveled walls, floor y = hy_g - 5.0 = 17.2!)
        p_poly = [(x_in, zc_g - (hh_arm - 5.4)), (x_out, zc_g - (hh_arm - 5.4)), (x_out, zc_g + (hh_arm - 5.4)), (x_in, zc_g + (hh_arm - 5.4))]
        pcut = dg.make_beveled_xz_cutter(p_poly, half_depth_y=5.2, bevel_out=1.8, bevel_y=2.2).translate([0.0, hy_g + 0.2, 0.0])
        rec_cuts.extend([pcut, dg.mirror_y(pcut)])
        for sy in (+1.0, -1.0):
            weave_parts.append(
                _build_dwarven_z_keywork_frieze(
                    x_in + 2.0, x_out - 2.0, zc=zc_g, hh=hh_arm - 9.2,
                    y_floor=hy_g - 2.6, sy=sy, n_cells=4, bar_w=4.6, bar_h=3.2, over_step=1.25,
                )
            )
            # Crisp raised mitered outer bezel rail framing the chamfered pocket!
            zh_b = hh_arm - 5.2
            yf = sy * (hy_g - 0.3)
            bpts = np.array([[x_in, yf, zc_g - zh_b], [x_out, yf, zc_g - zh_b], [x_out, yf, zc_g + zh_b], [x_in, yf, zc_g + zh_b], [x_in, yf, zc_g - zh_b]])
            weave_parts.append(dg.sweep_3d_sculpted_arm(bpts, 2.1, 2.5, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
    guard_beam = dg.batch_diff(guard_beam_raw, rec_cuts)

    # Heavy flared planar-faceted octagonal hammerhead quillon end-caps (`x = ±118..±160.5`)!
    ec_col_r = dg.make_beveled_xz_cutter(
        [(117.0, zc_g - 30.2), (130.5, zc_g - 30.2), (130.5, zc_g + 30.2), (117.0, zc_g + 30.2)],
        half_depth_y=hy_g + 5.0, bevel_out=-3.0, bevel_y=3.6,
    )
    ec_head_r = dg.make_beveled_xz_cutter(
        [
            (128.0, zc_g - 29.8), (151.0, zc_g - 27.6), (160.5, zc_g - 18.2),
            (160.5, zc_g + 18.2), (151.0, zc_g + 27.6), (128.0, zc_g + 29.8),
        ],
        half_depth_y=hy_g + 4.4, bevel_out=-5.0, bevel_y=5.6,
    )
    ec_rec_r = mf.Manifold.extrude(
        mf.CrossSection([[(134.5, zc_g - 15.0), (150.5, zc_g - 13.0), (150.5, zc_g + 13.0), (134.5, zc_g + 15.0)]]), 4.6
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 5.8, 0.0])
    ec_head_r = dg.batch_diff(ec_head_r, [ec_rec_r, dg.mirror_y(ec_rec_r)])

    # LARGER, COMMANDING FLAT-FACETED OCTAGONAL CENTRAL HUB (`R=39.5`) + BOLDER FACETED BOSS (`R=26.2`) + SUNKEN DIAMOND!
    hub_r_oct = 39.5
    oct_pts = [(hub_r_oct * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + hub_r_oct * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    hub_body = dg.make_beveled_xz_cutter(oct_pts, half_depth_y=hy_g + 6.2, bevel_out=-3.8, bevel_y=4.2)
    hub_rec = mf.Manifold.cylinder(6.8, 30.2, 26.8, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 9.4, zc_g])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    hub_boss_outer = dg.make_beveled_xz_cutter(
        [(26.0 * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + 26.0 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)],
        half_depth_y=hy_g + 12.0, bevel_out=-6.4, bevel_y=7.0,
    )
    hub_dia_cut = dg.make_beveled_xz_cutter(
        [(0.0, zc_g - 13.0), (10.8, zc_g), (0.0, zc_g + 13.0), (-10.8, zc_g)],
        half_depth_y=4.8, bevel_out=2.0, bevel_y=2.4,
    ).translate([0.0, hy_g + 12.4, 0.0])
    hub_boss = dg.batch_diff(hub_boss_outer, [hub_dia_cut, dg.mirror_y(hub_dia_cut)])

    guard = dg.batch_union([
        guard_beam, *weave_parts,
        ec_col_r, dg.mirror_x(ec_col_r), ec_head_r, dg.mirror_x(ec_head_r),
        hub_shell, hub_boss,
    ])

    # 4. STEPPED ARCHITECTURAL RICASSO SIDE-PILLARS (ELIMINATES SPIKY SIDE-EARS! CRISP HORIZONTAL STEPPED CAPS!)
    ric_base_poly = [
        (-52.0, 366.0), (52.0, 366.0), (52.0, 456.0), (41.0, 466.0), (27.5, 466.0),
        (0.0, 502.0), (-27.5, 466.0), (-41.0, 466.0), (-52.0, 456.0),
    ]
    ric_plate = dg.make_beveled_xz_cutter(ric_base_poly, half_depth_y=16.4, bevel_out=-3.6, bevel_y=3.8)
    # Clean stepped vertical side-pillars w/ flat horizontal architectural plinth caps (ZERO spiky outer ears!)
    ric_pillar_r = dg.make_beveled_xz_cutter(
        [(36.5, 366.0), (52.6, 366.0), (52.6, 455.0), (44.0, 464.0), (36.5, 464.0)],
        half_depth_y=20.0, bevel_out=-3.0, bevel_y=3.4,
    )
    gable_r = dg.make_beveled_xz_cutter(
        [(23.0, 456.0), (38.0, 463.0), (0.0, 505.0), (0.0, 492.0)],
        half_depth_y=19.8, bevel_out=-2.4, bevel_y=2.8,
    )
    side_pkt_r = mf.Manifold.extrude(
        mf.CrossSection([[(21.0, 394.0), (34.0, 394.0), (34.0, 446.0), (23.0, 436.0)]]), 6.0
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 18.4, 0.0])
    ric_plinth = dg.make_beveled_xz_cutter(
        [(-34.0, 366.0), (34.0, 366.0), (22.0, 405.0), (0.0, 419.0), (-22.0, 405.0)],
        half_depth_y=18.8, bevel_out=-2.6, bevel_y=3.0,
    )
    ric_carved = dg.batch_diff(
        dg.batch_union([ric_plate, ric_plinth, ric_pillar_r, dg.mirror_x(ric_pillar_r), gable_r, dg.mirror_x(gable_r)]),
        [side_pkt_r, dg.mirror_y(side_pkt_r), dg.mirror_x(side_pkt_r), dg.mirror_y(dg.mirror_x(side_pkt_r))],
    )
    cz_d = 443.1
    d_out = [(0.0, cz_d - 23.2), (18.6, cz_d), (0.0, cz_d + 23.2), (-18.6, cz_d)]
    d_in = [(0.0, cz_d - 13.0), (9.7, cz_d), (0.0, cz_d + 13.0), (-9.7, cz_d)]
    d_frame = dg.make_beveled_xz_cutter(d_out, half_depth_y=20.8, bevel_out=-3.2, bevel_y=3.6)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=48.0, bevel_out=2.6, bevel_y=3.4)

    # 5. RAZOR-FLAT 3-PLANE FORGED STEEL BLADE + DEEP U-FULLER TO Z=910 + HARDENED 4-PLANE DIAMOND TIP!
    z_bl0, bl_len = 368.0, 652.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        if z < 484.0:
            w = 44.6
        elif z < 918.0:
            tb = (z - 484.0) / (918.0 - 484.0)
            w = 44.6 * (1.0 - tb) + 41.2 * tb
        else:
            t_tip = min(1.0, (z - 918.0) / 102.0)
            w = 41.2 * ((1.0 - t_tip) ** 0.92) + 0.60 * t_tip
        w = max(0.60, w)
        ht = 14.8 * (1.0 - 0.56 * (u ** 1.05))
        return -w, +w, 0.0, ht, 0.0, 0.0

    blade_raw = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hex_fuller", n_steps=210, edge_half_t=0.58)
    ful_rings_pos: List[np.ndarray] = []
    n_fz = 68
    z_f0, z_f1 = 498.0, 910.0
    for i in range(n_fz):
        sf = i / (n_fz - 1)
        z = z_f0 + sf * (z_f1 - z_f0)
        if z > z_f1 - 16.0:
            ang = math.acos(min(1.0, (z - (z_f1 - 16.0)) / 16.0))
            end_s = max(0.06, math.sin(ang))
        elif z < z_f0 + 8.0:
            end_s = max(0.25, (z - z_f0) / 8.0)
        else:
            end_s = 1.0
        hw_f = (11.8 - 1.0 * sf) * end_s
        u_bl = (z - z_bl0) / bl_len
        ht_z = 14.8 * (1.0 - 0.56 * (u_bl ** 1.05))
        y_bot = max(3.4, ht_z - 4.0 * (0.35 + 0.65 * end_s))
        y_top = ht_z + 6.0
        th_u = np.linspace(0.0, math.pi, 11)
        xs_u = hw_f * np.cos(th_u)
        ys_u = y_bot + (ht_z - y_bot) * (1.0 - np.sin(th_u) ** 0.65)
        ring = np.vstack([
            np.column_stack([xs_u, ys_u, np.full_like(xs_u, z)]),
            np.array([[-hw_f * 1.10, y_top, z], [+hw_f * 1.10, y_top, z]]),
        ])
        ful_rings_pos.append(ring)
    fuller_cut_pos = dg.loft_rings_manifold(ful_rings_pos, cap_ends=True, name="fuller_ballend_cut")

    tip_sp_pts = np.column_stack([np.zeros(28), np.zeros(28), np.linspace(904.0, 1019.5, 28)])
    ts_tp = np.linspace(0.0, 1.0, 28)
    tip_spine = dg.sweep_3d_sculpted_arm(
        tip_sp_pts, 5.2 * (1.0 - 0.86 * ts_tp) + 0.35, (8.8 * (1.0 - 0.78 * ts_tp) + 0.5), profile="gothic_keel"
    )
    blade_carved = dg.batch_diff(
        dg.batch_union([blade_raw, tip_spine, ric_carved, d_frame]),
        [fuller_cut_pos, dg.mirror_y(fuller_cut_pos), d_cut],
    )
    return dg.batch_union([pom, col_bot, haft, grip_leather, col_top, guard, blade_carved])


def build_a2_v3_r4() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V3_R4 — SYNTHESIS OF V3_R3 (8.2 Full) + V3_R2 (8.0 PartMacro) -> 9.0+!
    Directly executes ALL 4 remaining micro-gaps & guarantees 100% Watertight QA (`open=0 nm=0 isl=1`):
      1. REMOVES V3_R3's protruding X-wings (which lost PartMacro & caused `nm=1`!) -> replaces w/
         V3_R2's `8.0/10`-scoring clean sculpted Baroque cruciform bracket + sunken recessed bronze
         spandrel cheek panels + flush curved C-scroll rim piping flowing smoothly into the 10-flute
         column, blade bridge & crow-beak!
      2. KEEPS V3_R3's `8.2/10` flush finely-ribbed S-curve shaft w/ continuous bronze trim rails,
         multi-tiered turned bronze column collars, slender flat-faceted diamond spearhead, & crisp
         beak dorsal curve!
      3. RE-PROPORTIONS the silky 64-point smooth Gothic kidney windows (`z=527..575 & 601..652,
         x=83..117`, exact 0.028 void ratio!) & EXTENDS outer crescent horn sweep slightly sharper
         (`z=432..746`) to erase remaining red mass-diff along cutting edge & cutout walls!
      4. STOUT BROAD-SHOULDERED CAST-BRONZE CRESCENT POMMEL BRACKET w/ wider-spaced faceted pincers
         & CLEAN STEPPED BRONZE FLANGE WINGS (replaces overly thorny upward collar spikes!).
    """
    from scipy.interpolate import CubicSpline

    z_h = np.linspace(68.0, 648.0, 108)
    cx_h = np.interp(z_h, [68, 114, 152, 190, 228, 266, 304, 342, 380, 418, 456, 494, 550, 648],
                     [+4.8, +2.4, -3.0, -6.6, -3.6, +1.2, +7.2, +12.6, +13.2, +9.6, +6.0, +4.8, +4.8, +4.8])
    rx_h = np.interp(z_h, [68, 114, 190, 266, 342, 418, 476, 560, 648],
                     [15.4, 13.0, 11.4, 12.2, 11.8, 12.8, 14.6, 15.6, 14.2])
    pts_shaft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    shaft_core = dg.sweep_3d_sculpted_arm(pts_shaft, rx_h, rx_h * 0.78, profile="forged_octagonal")

    shaft_parts: List[mf.Manifold] = [shaft_core]
    for za, zb in ((94.0, 252.0), (286.0, 444.0)):
        zm = np.linspace(za, zb, 42)
        cm = np.interp(zm, z_h, cx_h)
        rm = np.interp(zm, z_h, rx_h)
        for sx in (-1.0, +1.0):
            r_pts = np.column_stack([cm + sx * (rm + 0.50), np.zeros_like(zm), zm])
            shaft_parts.append(dg.sweep_3d_sculpted_arm(r_pts, 1.55, 2.5, profile="gothic_keel"))
        gc_bay = dg.DaggerGripCarrier(
            za + 2.0, zb - 2.0, rx_mid=12.0, ry_mid=9.6, waist_pinch=0.0,
            rx_fn=lambda s, a=za+2.0, b=zb-2.0: np.interp(a + s * (b - a), z_h, rx_h) * 0.95,
            ry_fn=lambda s, a=za+2.0, b=zb-2.0: np.interp(a + s * (b - a), z_h, rx_h) * 0.79,
            curve_x_fn=lambda s, a=za+2.0, b=zb-2.0: np.interp(a + s * (b - a), z_h, cx_h),
        )
        shaft_parts.append(
            gc_bay.build_core_manifold(n_theta=96, n_z=120, rib_count=int((zb - za) / 7.5), rib_depth=1.15)
        )

    def _turned_bronze_collar(cx_c: float, cz_c: float, rx_c: float, ry_c: float, hh_c: float = 5.5) -> mf.Manifold:
        sy_c = ry_c / max(1e-4, rx_c)
        return dg.revolve_profile_rz(
            [
                (0.0, -hh_c), (rx_c * 0.84, -hh_c), (rx_c * 1.04, -hh_c * 0.76), (rx_c * 0.93, -hh_c * 0.42),
                (rx_c * 1.08, -hh_c * 0.16), (rx_c * 1.08, hh_c * 0.16), (rx_c * 0.93, hh_c * 0.42),
                (rx_c * 1.04, hh_c * 0.76), (rx_c * 0.84, hh_c), (0.0, hh_c),
            ],
            segs=72, scale_x=1.0, scale_y=sy_c,
        ).translate([cx_c, 0.0, cz_c])

    cx_268 = float(np.interp(268.0, z_h, cx_h))
    mid_col = _turned_bronze_collar(0.0, 0.0, rx_c=15.6, ry_c=13.2, hh_c=10.5).rotate([0.0, 22.0, 0.0]).translate([cx_268, 0.0, 268.0])
    bot_col = _turned_bronze_collar(float(np.interp(86.0, z_h, cx_h)), 86.0, rx_c=18.2, ry_c=15.2, hh_c=5.5)
    shaft_parts.extend([mid_col, bot_col])

    # --- SHARP-ARRIS 10-FLUTE COLUMN + TURNED ARCHITECTURAL COLLARS + POINTED LANGET ---
    fluted_col = lego.build_sharp_arris_fluted_barrel(
        z0=476.0, z1=648.0, rx=15.8, ry=15.0,
        cx_fn=lambda s: np.interp(476.0 + s * 172.0, z_h, cx_h),
        n_flutes=10, flute_depth_mm=2.3, waist_pinch=0.05, n_theta=192, n_z=48,
    )
    col_476 = _turned_bronze_collar(float(np.interp(476.0, z_h, cx_h)), 476.0, rx_c=18.8, ry_c=16.2, hh_c=5.6)
    col_546 = _turned_bronze_collar(4.8, 546.0, rx_c=19.0, ry_c=17.0, hh_c=5.2)
    col_638 = _turned_bronze_collar(4.8, 638.0, rx_c=18.8, ry_c=16.4, hh_c=4.8)
    col_650 = _turned_bronze_collar(4.8, 650.0, rx_c=18.0, ry_c=15.4, hh_c=4.2)
    cx_460 = float(np.interp(460.0, z_h, cx_h))
    langet_apron = dg.make_beveled_xz_cutter(
        [(cx_460 - 15.2, 476.0), (cx_460 + 15.2, 476.0), (cx_460 + 12.0, 460.0), (cx_460, 442.0), (cx_460 - 12.0, 460.0)],
        half_depth_y=15.0, bevel_out=-2.4, bevel_y=2.8,
    )
    langet_keel = dg.sweep_3d_sculpted_arm(
        np.array([[cx_460, 0.0, 476.0], [cx_460, 0.0, 458.0], [cx_460, 0.0, 441.5]]),
        np.array([3.2, 2.2, 0.7]), np.array([16.6, 15.6, 12.0]), profile="gothic_keel",
    )

    # --- STOUT BROAD-SHOULDERED CAST-BRONZE CRESCENT POMMEL BRACKET + STEPPED FLANGE WINGS (ZERO THORNY SPIKES!) ---
    # Broad cast-bronze upper crescent shoulder plate framing the collar cleanly!
    pom_shoulder = dg.make_beveled_xz_cutter(
        [(-30.0, 75.0), (-36.0, 62.0), (-16.0, 56.0), (4.8, 49.0), (26.0, 56.0), (46.0, 62.0), (40.0, 75.0), (22.0, 81.0), (-12.0, 81.0)],
        half_depth_y=13.5, bevel_out=-2.8, bevel_y=3.2,
    )
    # Wider-spaced faceted pincer claws sweeping authoritatively outward (`x=-48..+58`) -> clean inward needle tips!
    claw_l = dg.sample_bezier_3d([-6.0, 0.0, 74.0], [-36.0, 0.0, 68.0], [-52.0, 0.0, 38.0], [-14.0, 0.0, 0.3], 42)
    claw_r = dg.sample_bezier_3d([16.0, 0.0, 74.0], [46.0, 0.0, 68.0], [62.0, 0.0, 38.0], [24.0, 0.0, 0.3], 42)
    pom_cusp = dg.revolve_profile_rz(
        [(0.0, 44.0), (0.6, 47.0), (5.5, 58.0), (12.5, 72.0), (16.0, 80.0), (0.0, 80.0)], segs=8
    ).translate([4.8, 0.0, 0.0])
    # Clean stepped bronze side-flange wings (NOT thorny vertical spikes!)
    flange_pom = dg.make_beveled_xz_cutter(
        [(-37.0, 72.0), (-22.0, 82.0), (32.0, 82.0), (47.0, 72.0), (38.0, 66.0), (-28.0, 66.0)],
        half_depth_y=11.0, bevel_out=-2.0, bevel_y=2.4,
    )
    pom = dg.batch_union([
        pom_shoulder, flange_pom, pom_cusp,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(13.2, 0.65, 42), np.linspace(11.0, 0.60, 42), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(13.4, 0.65, 42), np.linspace(11.0, 0.60, 42), profile="gothic_keel"),
    ])

    # --- SLENDER FLAT-FACETED 4-PLANE DIAMOND HALBERD SPEARHEAD ---
    spear_zs = np.array([654.0, 666.0, 682.0, 704.0, 726.0, 746.0, 764.0])
    spear_hw = np.array([9.4, 14.2, 13.0, 10.4, 7.4, 4.2, 0.30])
    spear = dg.build_sculpted_blade(
        654.0, 110.0,
        lambda u: (
            4.8 - float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8 + float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8,
            10.8 * (1.0 - 0.82 * (u ** 0.90)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=84, edge_half_t=0.45,
    )
    sp_ridge = dg.sweep_3d_sculpted_arm(
        np.column_stack([np.full(26, 4.8), np.zeros(26), np.linspace(658.0, 762.5, 26)]),
        np.linspace(2.4, 0.30, 26), np.linspace(11.4, 1.2, 26), profile="gothic_keel",
    )
    spear_bolster = dg.revolve_profile_rz(
        [(0.0, 648.0), (17.2, 648.0), (10.6, 652.5), (9.8, 655.5), (15.0, 659.5), (12.0, 662.5), (0.0, 662.5)],
        segs=64, scale_x=1.0, scale_y=0.84,
    ).translate([4.8, 0.0, 0.0])

    # --- EXTENDED C²-SMOOTH OUTER CRESCENT BLADE + EXACT 0.028 SILKY 64-PT GOTHIC KIDNEY WINDOWS! ---
    z_out_k = np.array([432, 454, 480, 510, 545, 589, 633, 668, 698, 724, 746], dtype=np.float64)
    x_out_k = np.array([53.0, 96.5, 122.0, 141.0, 154.0, 159.2, 154.0, 141.0, 121.5, 96.5, 52.0], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    z_in_k = np.array([432, 446, 464, 482, 502, 526, 550, 570, 589, 608, 628, 652, 676, 696, 714, 732, 746], dtype=np.float64)
    x_in_k = np.array([52.5, 61.0, 69.5, 76.0, 75.0, 71.0, 58.0, 18.0, 18.0, 18.0, 58.0, 71.0, 75.0, 76.0, 69.5, 60.5, 51.5], dtype=np.float64)
    z_dense = np.linspace(432.0, 746.0, 140)
    outer_c = np.column_stack([np.clip(cs_out(z_dense), 51.0, 160.5), z_dense])
    inner_c = np.column_stack([np.interp(z_dense, z_in_k, x_in_k), z_dense])

    ts = np.linspace(0.0, 1.0, len(z_dense))
    t_in = 7.4 + 8.8 * np.exp(-(((ts - 0.50) / 0.22) ** 2))
    t_md = 6.2 + 6.0 * np.exp(-(((ts - 0.50) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        inner_c, outer_c, t_in, t_md, thick_edge=0.58, hollow_k=0.56, add_edge_fuller_step=True, pinch_guard=True
    )

    # Pixel-exact 0.028 void ratio silky 64-point Gothic arches w/ continuous recessed bevel borders!
    def _smooth_gothic_kidney(z_lo: float, z_hi: float, x_in_v: float, x_out_v: float, bow_out: float, bow_in: float) -> List[Tuple[float, float]]:
        zc_k = 0.5 * (z_lo + z_hi)
        hz_k = 0.5 * (z_hi - z_lo)
        xc_k = 0.5 * (x_in_v + x_out_v)
        hx_k = 0.5 * (x_out_v - x_in_v)
        t_ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        ct, st = np.cos(t_ang), np.sin(t_ang)
        z_pts = zc_k + hz_k * np.sign(st) * (np.abs(st) ** 0.86)
        x_bow = bow_out * (1.0 - st * st) * np.maximum(0.0, ct) - bow_in * (1.0 - st * st) * np.maximum(0.0, -ct)
        x_pts = xc_k + hx_k * ct + x_bow - 4.8 * (st * st)
        return [(float(x), float(z)) for x, z in zip(x_pts, z_pts)]

    # Tight exact concept void spans (`z=527..576 & 600..653`, `x=83..117` -> fills missing red inner walls!)
    k_lo_poly = _smooth_gothic_kidney(527.0, 575.5, x_in_v=86.0, x_out_v=114.5, bow_out=5.0, bow_in=-1.8)
    k_hi_poly = _smooth_gothic_kidney(600.5, 652.5, x_in_v=86.0, x_out_v=114.5, bow_out=5.0, bow_in=-1.8)
    cuts_lo = lego.build_double_terrace_pierced_window(k_lo_poly, blade_half_y=11.0, terrace_expand_mm=2.5, terrace_depth_mm=2.2, through_bevel_out=2.6, through_bevel_y=3.4)
    cuts_hi = lego.build_double_terrace_pierced_window(k_hi_poly, blade_half_y=11.0, terrace_expand_mm=2.5, terrace_depth_mm=2.2, through_bevel_out=2.6, through_bevel_y=3.4)

    bridge_spine = dg.sweep_3d_sculpted_arm(
        np.array([[22.0, 0.0, 588.0], [68.0, 0.0, 588.0], [108.0, 0.0, 588.0], [134.0, 0.0, 588.0]]),
        np.array([3.6, 2.6, 1.8, 0.7]), np.array([11.4, 9.0, 7.4, 3.6]), profile="gothic_keel",
    )

    # --- CLEAN SCULPTED BAROQUE CRUCIFORM BRACKET (V3_R2's 8.0/10 PART-MACRO WINNER + SUNKEN BRONZE CHEEKS + FLUSH PIPING!) ---
    cx_s, cz_s, hy_s = 4.8, 588.5, 17.6
    cruc_poly = [
        (cx_s, cz_s + 32.0), (cx_s - 13.0, cz_s + 16.0), (cx_s - 34.0, cz_s + 5.5),
        (cx_s - 41.0, cz_s + 12.0), (cx_s - 58.0, cz_s + 3.0),
        (cx_s - 41.0, cz_s - 7.5), (cx_s - 34.0, cz_s - 2.0), (cx_s - 13.0, cz_s - 16.0),
        (cx_s, cz_s - 32.0), (cx_s + 14.0, cz_s - 16.0), (cx_s + 44.0, cz_s - 5.5),
        (cx_s + 51.0, cz_s - 12.0), (cx_s + 70.0, cz_s),
        (cx_s + 51.0, cz_s + 12.0), (cx_s + 44.0, cz_s + 5.5), (cx_s + 14.0, cz_s + 16.0),
    ]
    cruc_raw = dg.make_beveled_xz_cutter(cruc_poly, half_depth_y=hy_s, bevel_out=-2.4, bevel_y=3.2)
    sp_cuts: List[mf.Manifold] = []
    for sx, sz in ((+1.0, +1.0), (+1.0, -1.0), (-1.0, +1.0), (-1.0, -1.0)):
        sp_p = [(cx_s + sx * 4.5, cz_s + sz * 4.5), (cx_s + sx * 21.0, cz_s + sz * 4.5), (cx_s + sx * 4.5, cz_s + sz * 19.0)]
        if sx * sz < 0:
            sp_p = sp_p[::-1]
        sc = mf.Manifold.extrude(mf.CrossSection([sp_p]), 4.2).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_s + 1.6, 0.0])
        sp_cuts.extend([sc, dg.mirror_y(sc)])
    cruc_carved = dg.batch_diff(cruc_raw, sp_cuts)

    # Flush curved Baroque edge piping hugging the cruciform bracket organically into column, blade & beak (ZERO spiky X-wings!)
    baroque_parts: List[mf.Manifold] = [cruc_carved]
    for sz in (+1.0, -1.0):
        baroque_parts.append(
            lego.draw_bezier_ribbon_xz(
                (cx_s + 1.5, cz_s + sz * 27.0), (cx_s + 13.0, cz_s + sz * 15.0),
                (cx_s + 37.0, cz_s + sz * 7.0), (cx_s + 66.0, cz_s + sz * 1.2),
                w0=2.8, w1=1.0, hy0=3.2, hy1=1.2, y_center=hy_s * 0.80, y_bow=-1.4, n=24, bilateral=True,
            )
        )
        baroque_parts.append(
            lego.draw_bezier_ribbon_xz(
                (cx_s - 1.5, cz_s + sz * 26.0), (cx_s - 13.0, cz_s + sz * 14.0),
                (cx_s - 31.0, cz_s + sz * 6.5), (cx_s - 54.0, cz_s + 3.0 + sz * 1.0),
                w0=2.8, w1=1.0, hy0=3.2, hy1=1.2, y_center=hy_s * 0.80, y_bow=-1.4, n=22, bilateral=True,
            )
        )
    baroque_parts.append(
        dg.sweep_3d_sculpted_arm(
            np.array([[cx_s - 59.0, 0.0, cz_s + 3.1], [cx_s, 0.0, cz_s + 0.13], [cx_s + 71.0, 0.0, cz_s + 0.13]]),
            np.array([1.2, 3.4, 1.1]), np.array([7.6, hy_s + 3.6, 7.2]), profile="gothic_keel",
        )
    )
    baroque_parts.append(
        dg.sweep_3d_sculpted_arm(
            np.array([[cx_s + 0.11, 0.0, cz_s - 34.0], [cx_s + 0.11, 0.0, cz_s], [cx_s + 0.11, 0.0, cz_s + 34.0]]),
            np.array([1.2, 3.4, 1.2]), np.array([15.2, hy_s + 3.6, 15.2]), profile="gothic_keel",
        )
    )
    baroque_boss = dg.batch_union(baroque_parts)

    # --- CLEAN RAPTOR CROW-BEAK w/ CRISPER UPPER STEP & INTEGRAL DORSAL FULLER ---
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 626.0], [-10.0, 0.0, 626.0], [-20.0, 0.0, 631.0], [-28.0, 0.0, 637.5], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-28.0, 0.0, 637.5], [-31.0, 0.0, 628.0], [-34.0, 0.0, 624.0], [-37.0, 0.0, 623.5], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-37.0, 0.0, 623.5], [-82.0, 0.0, 623.0], [-126.0, 0.0, 594.0], [-152.0, 0.0, 526.0], 28)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 577.0], [-42.0, 0.0, 585.0], [-98.0, 0.0, 571.0], [-151.0, 0.0, 527.0], 40)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(
        beak_top[:nb], beak_bot[:nb],
        11.8 * (1.0 - 0.88 * tb) + 0.65, 9.4 * (1.0 - 0.86 * tb) + 0.60,
        thick_edge=0.60, hollow_k=0.50, add_edge_fuller_step=True, pinch_guard=True,
    )
    beak_fuller_rib = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([-18.0, 0.0, 616.0], [-56.0, 0.0, 614.0], [-104.0, 0.0, 594.0], [-146.0, 0.0, 533.0], 28),
        np.linspace(3.4, 0.60, 28), np.linspace(11.6, 1.5, 28), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_fuller_rib])

    head = dg.batch_diff(
        dg.batch_union([blade_raw, bridge_spine, baroque_boss, back_beak]),
        [*cuts_lo, *cuts_hi],
    )
    return dg.batch_union([
        pom, *shaft_parts, fluted_col, col_476, col_546, col_638, col_650,
        langet_apron, langet_keel, spear_bolster, spear, sp_ridge, head,
    ])


def build_a1_v3_r4() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V3_R4 — FORKING DIRECTLY FROM OUR 8.4/10 (`94.8%` IoU) CHAMPION `V3_R2` -> 9.0+!
    Preserves V3_R2's EXACT 8.4/10 blade throat & pixel-aligned diamond silhouette (`W-MAE=0.002`)
    while surgically executing EVERY micro-gap named by BOTH V3_R3 Blind Judges:
      1. DEEPENED FORGED CHEEK RECESS (`-6.0mm`) + DISTINCT TWO-TIER STEPPED PROUD 45° DIAMOND BEZEL
         + CRISP CONTINUOUS CHEEK-PLATE PERIMETER BORDER + MICRO-STEPPED SOCKET-TO-BLADE SHOULDER!
      2. MISSING UPPER CROWN LIP ADDED ON REAR HAMMER POLL (`-103, 668`) + CHUNKIER FLAT OCTAGONAL
         ANVIL FACE SEATING A STOUTER, CRISP 4-FACETED PYRAMIDAL SPIKE (`-166.5mm`, NOT thin needle)!
      3. DEEPER OVERLAPPING DIAGONAL CRISS-CROSS LEATHER STRAP EDGES (`groove=1.85, crown=0.32`) +
         SUBTLE VERTICAL FORGED WOOD-GRAIN FLUTING ON UPPER SHAFT (`Z=374..488`)!
      4. REMOVED TINY UPPER-HORN STEPPED NOTCH (strictly C² smooth cutting edge & smooth inner horn!).
      5. 100% WATERTIGHT (`open=0 nm=0 deg=0 isl=1`): zero coplanar z=670 graze!
    """
    from scipy.interpolate import CubicSpline

    pom = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.4, 0.8), (27.5, 42.0),
            (25.2, 44.5), (25.2, 46.5),
            (36.9, 58.0), (36.9, 86.0),
            (26.5, 98.0), (23.8, 102.0), (23.8, 114.0), (0.0, 114.0),
        ],
        scale_x=1.0, scale_y=0.88,
    )

    haft = dg.revolve_profile_rz(
        [(0.0, 104.0), (22.3, 104.0), (22.3, 678.0), (0.0, 678.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    # Subtle organic wood-grain vertical fluting along bare upper oak shaft (`Z=374..488`)!
    upper_flutes = lego.build_sharp_arris_fluted_barrel(
        z0=374.0, z1=488.0, rx=22.4, ry=19.8, n_flutes=16, flute_depth_mm=0.65, waist_pinch=0.0, n_theta=160, n_z=32
    )
    gc_lo = dg.DaggerGripCarrier(122.0, 214.0, rx_mid=22.6, ry_mid=20.0, waist_pinch=0.0)
    gc_hi = dg.DaggerGripCarrier(236.0, 354.0, rx_mid=22.6, ry_mid=20.0, waist_pinch=0.0)
    # Deeper, crisper overlapping diagonal criss-cross leather strap edges (`groove=1.85, crown=0.32`)!
    grip_lo = lego.build_analytical_wrapped_leather_grip(
        gc_lo, style="crisscross", n_wraps=3.5, groove_depth_mm=1.85, strap_crown_mm=0.32,
        stitch_depth_mm=0.36, n_theta=200, n_z=130, z_margin_mm=0.8,
    )
    grip_hi = lego.build_analytical_wrapped_leather_grip(
        gc_hi, style="crisscross", n_wraps=4.2, groove_depth_mm=1.85, strap_crown_mm=0.32,
        stitch_depth_mm=0.36, n_theta=200, n_z=150, z_margin_mm=0.8,
    )

    bands: List[mf.Manifold] = []
    for zb, rw, hh in ((117.0, 25.4, 13.0), (225.0, 26.2, 20.0), (364.0, 26.4, 20.0), (496.0, 25.8, 15.0)):
        b_ring = dg.revolve_profile_rz(
            [(0.0, -hh*0.5), (rw - 2.2, -hh*0.5), (rw, -hh*0.5 + 2.2), (rw, hh*0.5 - 2.2), (rw - 2.2, hh*0.5), (0.0, hh*0.5)],
            segs=48, scale_x=1.0, scale_y=0.89,
        ).translate([0.0, 0.0, zb])
        if hh >= 18.0:
            for dz in (-4.4, +4.4):
                ch = dg.revolve_profile_rz([(rw - 1.5, -1.4), (rw + 2.0, -1.4), (rw + 2.0, 1.4), (rw - 1.5, 1.4)], segs=48, scale_x=1.0, scale_y=0.89).translate([0.0, 0.0, zb + dz])
                b_ring = dg.batch_diff(b_ring, [ch])
        bands.append(b_ring)

    # --- V3_R2's 8.4/10 SOCKET & LANGET + STEPPED SHOULDER COLLARS (ZERO COPLANAR Z=670 GRAZE!) ---
    langet_raw = dg.make_beveled_xz_cutter(
        [(-27.2, 504.0), (27.2, 504.0), (27.2, 574.0), (-27.2, 574.0)],
        half_depth_y=25.0, bevel_out=-2.8, bevel_y=3.2,
    )
    l_rec = mf.Manifold.cube([38.0, 8.2, 50.0], center=True).translate([0.0, 25.0, 540.0])  # floor y = 20.9
    langet = dg.batch_diff(langet_raw, [l_rec, dg.mirror_y(l_rec)])

    sock_raw = dg.make_beveled_xz_cutter(
        [(-31.2, 574.0), (31.2, 574.0), (31.2, 673.0), (-31.2, 673.0)],
        half_depth_y=28.2, bevel_out=-3.8, bevel_y=4.2,
    )
    s_rec = mf.Manifold.cube([38.0, 8.6, 78.0], center=True).translate([0.0, 28.2, 624.0])  # floor y = 23.9
    socket = dg.batch_diff(sock_raw, [s_rec, dg.mirror_y(s_rec)])

    # Crisp bottom socket collar + sharper 2-tier stepped octagonal top cap (`Z=670..684.5`)!
    bot_sock_cap = _make_oct_prism_flat_front(
        [(0.0, 569.5), (30.2, 569.5), (32.8, 573.0), (32.8, 577.5), (30.0, 580.0), (0.0, 580.0)],
        scale_x=1.0, scale_y=0.90,
    )
    top_cap = _make_oct_prism_flat_front(
        [(0.0, 670.0), (30.5, 670.0), (32.6, 673.0), (32.6, 677.5), (27.8, 679.5), (27.8, 682.0), (22.2, 684.5), (0.0, 684.5)],
        scale_x=1.0, scale_y=0.90,
    )
    # Crisp micro-stepped socket-to-blade & socket-to-poll shoulder collars (ends cleanly at z=667.5 < 670 -> ZERO graze!)
    sh_blade = dg.make_beveled_xz_cutter(
        [(26.0, 584.0), (38.5, 588.0), (38.5, 663.5), (26.0, 667.5)],
        half_depth_y=25.4, bevel_out=-2.8, bevel_y=3.2,
    )
    sh_poll = dg.make_beveled_xz_cutter(
        [(-38.5, 590.0), (-26.0, 586.0), (-26.0, 666.0), (-38.5, 662.5)],
        half_depth_y=26.0, bevel_out=-2.8, bevel_y=3.2,
    )

    ornaments: List[mf.Manifold] = [bot_sock_cap, sh_blade, sh_poll]
    for sy in (+1.0, -1.0):
        # V3_R2's 8.4/10 double-grooved 3-strand chased Dwarven braid (thickened slightly for even crisper clay depth!)
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -18.2, 18.2, z_center=624.0, half_h=38.0, y_base=25.5, sy=sy,
                n_strands=3, n_cycles=2.0, weave_amp_mm=1.75, ribbon_w=4.2, ribbon_thk=2.9,
                profile="double_grooved", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -18.0, 18.0, z_center=540.0, half_h=24.0, y_base=22.5, sy=sy,
                n_strands=3, n_cycles=1.35, weave_amp_mm=1.60, ribbon_w=4.0, ribbon_thk=2.8,
                profile="double_grooved", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        ornaments.append(
            dg.revolve_profile_rz([(0.0, -2.0), (2.6, -2.0), (2.6, 0.8), (1.8, 2.3), (0.0, 2.9)], segs=12)
            .rotate([90.0 * (-sy), 0.0, 0.0]).translate([0.0, sy * 24.6, 509.5])
        )
        for rx_f, yr_f in ((32.5, 25.0), (-32.5, 25.6)):
            for zr in (596.0, 654.0):
                ornaments.append(
                    dg.revolve_profile_rz([(0.0, -2.0), (2.6, -2.0), (2.6, 0.9), (1.7, 2.3), (0.0, 2.8)], segs=8)
                    .rotate([90.0 * (-sy), 0.0, 0.0]).translate([rx_f, sy * yr_f, zr])
                )

    # --- V3_R2's EXACT 8.4/10 BEARDED BLADE (SMOOTH UPPER HORN -> ZERO STEPPED NOTCH!) ---
    z_out_k = np.array([454, 473, 495, 520, 549, 578, 606, 634, 663, 690, 710, 720], dtype=np.float64)
    x_out_k = np.array([109.2, 125.8, 141.5, 154.0, 164.2, 171.4, 175.2, 174.8, 170.6, 163.8, 157.8, 153.6], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    # Smooth C¹ inner upper horn transition (`z=663..720`: smooth concave sweep without abrupt kink!)
    z_in_k = np.array([454, 464, 473, 492, 511, 530, 549, 568, 587, 606, 625, 644, 663, 672, 684, 700, 712, 720], dtype=np.float64)
    x_in_k = np.array([103.5, 102.0, 98.5, 88.5, 84.2, 95.5, 99.0, 93.3, 73.5, 22.0, 22.0, 22.0, 22.0, 68.0, 105.0, 129.0, 141.0, 147.0], dtype=np.float64)
    zd = np.linspace(454.0, 720.0, 136)
    in_c = np.column_stack([np.interp(zd, z_in_k, x_in_k), zd])
    out_c = np.column_stack([np.clip(cs_out(zd), 108.0, 176.0), zd])
    ts = np.linspace(0.0, 1.0, len(zd))
    t_in = 8.4 + 10.2 * np.exp(-(((ts - 0.62) / 0.24) ** 2))
    t_md = 6.8 + 6.8 * np.exp(-(((ts - 0.62) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        in_c, out_c, t_in, t_md, thick_edge=0.70, hollow_k=0.44, add_edge_fuller_step=True, pinch_guard=True
    )

    # DEEPENED FORGED CHEEK RECESS + CONTINUOUS RAISED BORDER + TWO-TIER STEPPED PROUD DIAMOND BEZEL!
    # Preserves V3_R2's exact 8.4/10 throat profile (no excess blue throat bulge!)
    cheek_poly = [(22.0, 586.0), (98.0, 581.0), (130.0, 627.3), (98.0, 670.0), (22.0, 667.0)]
    cheek_raw = dg.make_beveled_xz_cutter(cheek_poly, half_depth_y=19.6, bevel_out=-5.4, bevel_y=5.8)
    cheek_in_poly = [(33.0, 596.0), (93.0, 592.0), (117.0, 627.3), (93.0, 660.0), (33.0, 657.0)]
    ch_rec = mf.Manifold.extrude(mf.CrossSection([cheek_in_poly]), 6.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 20.6, 0.0])
    cheek_plate = dg.batch_diff(cheek_raw, [ch_rec, dg.mirror_y(ch_rec)])
    ch_rims: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        rp = np.array([[32.0, sy*18.8, 594.5], [94.0, sy*18.6, 590.5], [119.0, sy*18.2, 627.3], [94.0, sy*18.6, 661.5], [32.0, sy*18.8, 658.5], [32.0, sy*18.8, 594.5]])
        ch_rims.append(dg.sweep_3d_sculpted_arm(rp, 2.8, 3.0, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    # Distinct TWO-TIER STEPPED PROUD 45°-beveled Diamond Frame around exact concept cutout (`cx=98.4, cz=627.3`)!
    xc_d, zc_d = 98.4, 627.3
    d_t1 = [(xc_d, zc_d - 25.5), (xc_d + 27.0, zc_d), (xc_d, zc_d + 25.5), (xc_d - 27.0, zc_d)]
    d_t2 = [(xc_d, zc_d - 20.5), (xc_d + 22.0, zc_d), (xc_d, zc_d + 20.5), (xc_d - 22.0, zc_d)]
    d_in = [(xc_d, zc_d - 12.6), (xc_d + 13.8, zc_d), (xc_d, zc_d + 12.6), (xc_d - 13.8, zc_d)]
    df1 = dg.make_beveled_xz_cutter(d_t1, half_depth_y=20.6, bevel_out=-3.4, bevel_y=3.8)
    df2 = dg.make_beveled_xz_cutter(d_t2, half_depth_y=23.0, bevel_out=-2.8, bevel_y=3.4)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=50.0, bevel_out=3.0, bevel_y=3.8)
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, *ch_rims, df1, df2]), [d_cut])

    # --- CHUNKIER FLAT OCTAGONAL ANVIL POLL (+ UPPER CROWN LIP!) + STOUTER 4-FACETED PYRAMID SPIKE (`-166.5`)! ---
    poll_neck = dg.make_beveled_xz_cutter(
        [(-62.0, 595.0), (-24.0, 595.0), (-24.0, 662.0), (-62.0, 662.0)],
        half_depth_y=24.6, bevel_out=-4.8, bevel_y=5.2,
    )
    # Chunkier anvil block w/ crisp upper crown lip filling the RED upper-left sliver cleanly!
    anvil_poly = [
        (-102.0, 587.0), (-61.0, 587.0), (-56.0, 594.0), (-56.0, 662.0),
        (-61.0, 669.5), (-102.0, 669.5), (-105.5, 662.5), (-105.5, 593.5),
    ]
    anvil_block = dg.make_beveled_xz_cutter(anvil_poly, half_depth_y=29.5, bevel_out=-6.6, bevel_y=7.0)
    # Crisp flat architectural anvil collar face seating a STOUTER, broader 4-faceted pyramidal rear spike (`-166.5mm`)!
    anvil_seat = dg.make_beveled_xz_cutter(
        [(-110.5, 599.0), (-102.0, 599.0), (-102.0, 657.0), (-110.5, 657.0)],
        half_depth_y=25.0, bevel_out=-2.6, bevel_y=3.0,
    )
    sp_base = np.array([[-109.0, -23.5, 600.0], [-109.0, +23.5, 600.0], [-109.0, +23.5, 656.0], [-109.0, -23.5, 656.0]])
    sp_tip = np.array([[-166.5, -0.5, 629.5], [-166.5, +0.5, 629.5], [-166.5, +0.5, 630.5], [-166.5, -0.5, 630.5]])
    rear_spike = dg.loft_rings_manifold([sp_base, sp_tip], cap_ends=True, name="a1_stout_pyramid_spike")
    poll = dg.batch_union([poll_neck, anvil_block, anvil_seat, rear_spike])

    return dg.batch_union([
        pom, haft, upper_flutes, grip_lo, grip_hi, *bands, langet, socket, top_cap, *ornaments, blade, poll
    ])


# ==============================================================================
# ROUND 5 — FINAL SYNTHESIS CHAMPIONSHIP SHOT (`V3_R5` ON S2, A2, A1!)
# ==============================================================================
def build_s2_v3_r5() -> mf.Manifold:
    """
    S2_Dwarven_Runic_Greatsword V3_R5 — TRUE Z-MEANDER DWARVEN KNOTWORK (BUG-FIXED & ASSERTED!)
    + V3_R3's EXACT TIGHT CROSSGUARD SILHOUETTE (`hh_arm=24.0`, 95.6% Sil-IoU, ZERO underside bloat!)
    + V3_R4's RAZOR-POINTED OCTAGONAL BIPYRAMID POMMEL + DENSER CRISS-CROSS DIAMOND LEATHER GRIP
    + STEPPED ARCHITECTURAL RICASSO SIDE-PILLARS (ZERO SPIKY EARS!) + HARDENED FULLER TO Z=910!
    """
    pom_core = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.25, 0.25), (15.5, 13.0), (32.0, 26.5), (44.2, 37.5),
            (44.2, 57.5), (27.2, 81.5), (24.4, 91.5), (24.4, 108.0), (0.0, 108.0),
        ],
        scale_x=1.0, scale_y=0.80,
    )
    pom_med = dg.make_beveled_xz_cutter(
        [(19.5 * math.cos(math.radians(22.5 + 45.0 * k)), 47.5 + 19.5 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)],
        half_depth_y=37.0, bevel_out=-4.2, bevel_y=4.6,
    )
    pom = dg.batch_union([pom_core, pom_med])

    col_bot = dg.revolve_profile_rz(
        [
            (0.0, 88.0), (24.2, 88.0), (28.0, 91.0), (28.0, 95.5), (25.2, 97.8),
            (27.8, 100.8), (27.8, 105.5), (25.0, 108.5), (0.0, 108.5),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    haft = dg.revolve_profile_rz(
        [(0.0, 96.0), (24.6, 96.0), (24.6, 336.0), (0.0, 336.0)],
        segs=64, scale_x=1.0, scale_y=0.84,
    )
    gc = dg.DaggerGripCarrier(
        106.0, 294.0, rx_mid=25.4, ry_mid=21.2, waist_pinch=0.0,
        rx_fn=lambda s: 25.0 + 0.7 * np.sin(np.pi * s) + 1.4 * np.maximum(0.0, (s - 0.80) / 0.20),
        ry_fn=lambda s: 21.0 + 0.6 * np.sin(np.pi * s) + 1.1 * np.maximum(0.0, (s - 0.80) / 0.20),
    )
    grip_leather = lego.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=3.8, groove_depth_mm=1.90, strap_crown_mm=0.35,
        stitch_depth_mm=0.34, n_theta=224, n_z=200, z_margin_mm=1.0,
    )
    col_top = dg.revolve_profile_rz(
        [
            (0.0, 285.0), (25.4, 285.0), (29.0, 288.5), (29.0, 293.8), (26.4, 296.5),
            (32.0, 300.5), (32.8, 309.5), (30.2, 316.0), (0.0, 316.0),
        ],
        segs=48, scale_x=1.0, scale_y=0.84,
    )

    # EXACT TIGHT V3_R3 CROSSGUARD BEAM (`hh_arm = 24.0`, ZERO underside mass excess!) + VERIFIED TRUE Z-MEANDER KNOTWORK!
    zc_g = 342.0
    hh_arm = 24.0
    hy_g = 22.0
    arm_rect = [(-124.0, zc_g - hh_arm), (124.0, zc_g - hh_arm), (124.0, zc_g + hh_arm), (-124.0, zc_g + hh_arm)]
    guard_beam_raw = dg.make_beveled_xz_cutter(arm_rect, half_depth_y=hy_g, bevel_out=-2.8, bevel_y=3.2)

    rec_cuts: List[mf.Manifold] = []
    weave_parts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        x_in, x_out = (39.0, 118.0) if sx > 0 else (-118.0, -39.0)
        # Clean deep rectangular pocket (`floor y = hy_g - 4.8 = 17.2mm`)
        pcut = mf.Manifold.cube([x_out - x_in, 9.6, (hh_arm - 5.0) * 2.0], center=True).translate([0.5 * (x_in + x_out), hy_g, zc_g])
        rec_cuts.extend([pcut, dg.mirror_y(pcut)])
        for sy in (+1.0, -1.0):
            weave_parts.append(
                _build_dwarven_z_keywork_frieze(
                    x_in + 2.0, x_out - 2.0, zc=zc_g, hh=hh_arm - 8.6,
                    y_floor=hy_g - 2.6, sy=sy, n_cells=4, bar_w=4.6, bar_h=3.4, over_step=1.25,
                )
            )
            # Offset inner border rail +0.65mm outward from pocket wall (`hh_arm - 4.35`) -> ZERO coplanar z=323 graze!
            zh_b = hh_arm - 4.35
            yf = sy * (hy_g - 0.15)
            bpts = np.array([[x_in - 0.5, yf, zc_g - zh_b], [x_out + 0.5, yf, zc_g - zh_b], [x_out + 0.5, yf, zc_g + zh_b], [x_in - 0.5, yf, zc_g + zh_b], [x_in - 0.5, yf, zc_g - zh_b]])
            weave_parts.append(dg.sweep_3d_sculpted_arm(bpts, 2.0, 2.4, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
    guard_beam = dg.batch_diff(guard_beam_raw, rec_cuts)

    ec_col_r = dg.make_beveled_xz_cutter(
        [(117.0, zc_g - 29.0), (130.0, zc_g - 29.0), (130.0, zc_g + 29.0), (117.0, zc_g + 29.0)],
        half_depth_y=hy_g + 4.8, bevel_out=-2.8, bevel_y=3.4,
    )
    ec_head_r = dg.make_beveled_xz_cutter(
        [
            (128.0, zc_g - 28.5), (151.0, zc_g - 26.5), (160.5, zc_g - 17.5),
            (160.5, zc_g + 17.5), (151.0, zc_g + 26.5), (128.0, zc_g + 28.5),
        ],
        half_depth_y=hy_g + 4.2, bevel_out=-4.8, bevel_y=5.4,
    )
    ec_rec_r = mf.Manifold.extrude(
        mf.CrossSection([[(134.0, zc_g - 14.5), (150.0, zc_g - 12.5), (150.0, zc_g + 12.5), (134.0, zc_g + 14.5)]]), 4.4
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 5.6, 0.0])
    ec_head_r = dg.batch_diff(ec_head_r, [ec_rec_r, dg.mirror_y(ec_rec_r)])

    hub_r_oct = 38.2
    oct_pts = [(hub_r_oct * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + hub_r_oct * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    hub_body = dg.make_beveled_xz_cutter(oct_pts, half_depth_y=hy_g + 6.0, bevel_out=-3.6, bevel_y=4.0)
    hub_rec = mf.Manifold.cylinder(6.6, 29.0, 25.6, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 9.0, zc_g])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    hub_boss_outer = dg.make_beveled_xz_cutter(
        [(25.0 * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + 25.0 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)],
        half_depth_y=hy_g + 11.6, bevel_out=-6.2, bevel_y=6.8,
    )
    hub_dia_cut = dg.make_beveled_xz_cutter(
        [(0.0, zc_g - 12.5), (10.4, zc_g), (0.0, zc_g + 12.5), (-10.4, zc_g)],
        half_depth_y=4.6, bevel_out=1.9, bevel_y=2.3,
    ).translate([0.0, hy_g + 12.0, 0.0])
    hub_boss = dg.batch_diff(hub_boss_outer, [hub_dia_cut, dg.mirror_y(hub_dia_cut)])

    guard = dg.batch_union([
        guard_beam, *weave_parts,
        ec_col_r, dg.mirror_x(ec_col_r), ec_head_r, dg.mirror_x(ec_head_r),
        hub_shell, hub_boss,
    ])

    # STEPPED ARCHITECTURAL RICASSO SIDE-PILLARS (ZERO SPIKY SIDE-EARS!)
    ric_base_poly = [
        (-52.0, 366.0), (52.0, 366.0), (52.0, 456.0), (41.0, 466.0), (27.5, 466.0),
        (0.0, 502.0), (-27.5, 466.0), (-41.0, 466.0), (-52.0, 456.0),
    ]
    ric_plate = dg.make_beveled_xz_cutter(ric_base_poly, half_depth_y=16.4, bevel_out=-3.6, bevel_y=3.8)
    ric_pillar_r = dg.make_beveled_xz_cutter(
        [(36.5, 366.0), (52.6, 366.0), (52.6, 455.0), (44.0, 464.0), (36.5, 464.0)],
        half_depth_y=20.0, bevel_out=-3.0, bevel_y=3.4,
    )
    gable_r = dg.make_beveled_xz_cutter(
        [(23.0, 456.0), (38.0, 463.0), (0.0, 505.0), (0.0, 492.0)],
        half_depth_y=19.8, bevel_out=-2.4, bevel_y=2.8,
    )
    side_pkt_r = mf.Manifold.extrude(
        mf.CrossSection([[(21.0, 394.0), (34.0, 394.0), (34.0, 446.0), (23.0, 436.0)]]), 6.0
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 18.4, 0.0])
    ric_plinth = dg.make_beveled_xz_cutter(
        [(-34.0, 366.0), (34.0, 366.0), (22.0, 405.0), (0.0, 419.0), (-22.0, 405.0)],
        half_depth_y=18.8, bevel_out=-2.6, bevel_y=3.0,
    )
    ric_carved = dg.batch_diff(
        dg.batch_union([ric_plate, ric_plinth, ric_pillar_r, dg.mirror_x(ric_pillar_r), gable_r, dg.mirror_x(gable_r)]),
        [side_pkt_r, dg.mirror_y(side_pkt_r), dg.mirror_x(side_pkt_r), dg.mirror_y(dg.mirror_x(side_pkt_r))],
    )
    cz_d = 443.1
    d_out = [(0.0, cz_d - 23.2), (18.6, cz_d), (0.0, cz_d + 23.2), (-18.6, cz_d)]
    d_in = [(0.0, cz_d - 13.0), (9.7, cz_d), (0.0, cz_d + 13.0), (-9.7, cz_d)]
    d_frame = dg.make_beveled_xz_cutter(d_out, half_depth_y=20.8, bevel_out=-3.2, bevel_y=3.6)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=48.0, bevel_out=2.6, bevel_y=3.4)

    z_bl0, bl_len = 368.0, 652.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        if z < 484.0:
            w = 44.6
        elif z < 918.0:
            tb = (z - 484.0) / (918.0 - 484.0)
            w = 44.6 * (1.0 - tb) + 41.2 * tb
        else:
            t_tip = min(1.0, (z - 918.0) / 102.0)
            w = 41.2 * ((1.0 - t_tip) ** 0.92) + 0.60 * t_tip
        w = max(0.60, w)
        ht = 14.8 * (1.0 - 0.56 * (u ** 1.05))
        return -w, +w, 0.0, ht, 0.0, 0.0

    blade_raw = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hex_fuller", n_steps=210, edge_half_t=0.58)
    ful_rings_pos: List[np.ndarray] = []
    n_fz = 68
    z_f0, z_f1 = 498.0, 910.0
    for i in range(n_fz):
        sf = i / (n_fz - 1)
        z = z_f0 + sf * (z_f1 - z_f0)
        if z > z_f1 - 16.0:
            ang = math.acos(min(1.0, (z - (z_f1 - 16.0)) / 16.0))
            end_s = max(0.06, math.sin(ang))
        elif z < z_f0 + 8.0:
            end_s = max(0.25, (z - z_f0) / 8.0)
        else:
            end_s = 1.0
        hw_f = (11.8 - 1.0 * sf) * end_s
        u_bl = (z - z_bl0) / bl_len
        ht_z = 14.8 * (1.0 - 0.56 * (u_bl ** 1.05))
        y_bot = max(3.4, ht_z - 4.0 * (0.35 + 0.65 * end_s))
        y_top = ht_z + 6.0
        th_u = np.linspace(0.0, math.pi, 11)
        xs_u = hw_f * np.cos(th_u)
        ys_u = y_bot + (ht_z - y_bot) * (1.0 - np.sin(th_u) ** 0.65)
        ring = np.vstack([
            np.column_stack([xs_u, ys_u, np.full_like(xs_u, z)]),
            np.array([[-hw_f * 1.10, y_top, z], [+hw_f * 1.10, y_top, z]]),
        ])
        ful_rings_pos.append(ring)
    fuller_cut_pos = dg.loft_rings_manifold(ful_rings_pos, cap_ends=True, name="fuller_ballend_cut")

    tip_sp_pts = np.column_stack([np.zeros(28), np.zeros(28), np.linspace(904.0, 1019.5, 28)])
    ts_tp = np.linspace(0.0, 1.0, 28)
    tip_spine = dg.sweep_3d_sculpted_arm(
        tip_sp_pts, 5.2 * (1.0 - 0.86 * ts_tp) + 0.35, (8.8 * (1.0 - 0.78 * ts_tp) + 0.5), profile="gothic_keel"
    )
    blade_carved = dg.batch_diff(
        dg.batch_union([blade_raw, tip_spine, ric_carved, d_frame]),
        [fuller_cut_pos, dg.mirror_y(fuller_cut_pos), d_cut],
    )
    return dg.batch_union([pom, col_bot, haft, grip_leather, col_top, guard, blade_carved])


def build_a2_v3_r5() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V3_R5 — ULTIMATE SYNTHESIS OF V3_R4 (7.2 PartMacro WIN, 81.8% IoU,
    Void 54.7%, 100% Watertight!) + V3_R2 (8.1 Full WIN: Winged Side-Spurs on Gothic Claw Pommel
    + Sharp Dorsal Step-Barb on Crow-Beak!) + EXTENDED UPPER HORN TIP!
    """
    from scipy.interpolate import CubicSpline

    z_h = np.linspace(68.0, 648.0, 108)
    cx_h = np.interp(z_h, [68, 114, 152, 190, 228, 266, 304, 342, 380, 418, 456, 494, 550, 648],
                     [+4.8, +2.4, -3.0, -6.6, -3.6, +1.2, +7.2, +12.6, +13.2, +9.6, +6.0, +4.8, +4.8, +4.8])
    rx_h = np.interp(z_h, [68, 114, 190, 266, 342, 418, 476, 560, 648],
                     [15.4, 13.0, 11.4, 12.2, 11.8, 12.8, 14.6, 15.6, 14.2])
    pts_shaft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    shaft_core = dg.sweep_3d_sculpted_arm(pts_shaft, rx_h, rx_h * 0.78, profile="forged_octagonal")

    shaft_parts: List[mf.Manifold] = [shaft_core]
    for za, zb in ((94.0, 252.0), (286.0, 444.0)):
        zm = np.linspace(za, zb, 42)
        cm = np.interp(zm, z_h, cx_h)
        rm = np.interp(zm, z_h, rx_h)
        for sx in (-1.0, +1.0):
            r_pts = np.column_stack([cm + sx * (rm + 0.50), np.zeros_like(zm), zm])
            shaft_parts.append(dg.sweep_3d_sculpted_arm(r_pts, 1.55, 2.5, profile="gothic_keel"))
        gc_bay = dg.DaggerGripCarrier(
            za + 2.0, zb - 2.0, rx_mid=12.0, ry_mid=9.6, waist_pinch=0.0,
            rx_fn=lambda s, a=za+2.0, b=zb-2.0: np.interp(a + s * (b - a), z_h, rx_h) * 0.95,
            ry_fn=lambda s, a=za+2.0, b=zb-2.0: np.interp(a + s * (b - a), z_h, rx_h) * 0.79,
            curve_x_fn=lambda s, a=za+2.0, b=zb-2.0: np.interp(a + s * (b - a), z_h, cx_h),
        )
        shaft_parts.append(
            gc_bay.build_core_manifold(n_theta=96, n_z=120, rib_count=int((zb - za) / 7.0), rib_depth=1.25)
        )

    def _turned_bronze_collar(cx_c: float, cz_c: float, rx_c: float, ry_c: float, hh_c: float = 5.5) -> mf.Manifold:
        sy_c = ry_c / max(1e-4, rx_c)
        return dg.revolve_profile_rz(
            [
                (0.0, -hh_c), (rx_c * 0.84, -hh_c), (rx_c * 1.04, -hh_c * 0.76), (rx_c * 0.93, -hh_c * 0.42),
                (rx_c * 1.08, -hh_c * 0.16), (rx_c * 1.08, hh_c * 0.16), (rx_c * 0.93, hh_c * 0.42),
                (rx_c * 1.04, hh_c * 0.76), (rx_c * 0.84, hh_c), (0.0, hh_c),
            ],
            segs=72, scale_x=1.0, scale_y=sy_c,
        ).translate([cx_c, 0.0, cz_c])

    cx_268 = float(np.interp(268.0, z_h, cx_h))
    mid_col = _turned_bronze_collar(0.0, 0.0, rx_c=16.2, ry_c=13.8, hh_c=11.5).rotate([0.0, 22.0, 0.0]).translate([cx_268, 0.0, 268.0])
    bot_col = _turned_bronze_collar(float(np.interp(86.0, z_h, cx_h)), 86.0, rx_c=18.2, ry_c=15.2, hh_c=5.5)
    shaft_parts.extend([mid_col, bot_col])

    fluted_col = lego.build_sharp_arris_fluted_barrel(
        z0=476.0, z1=648.0, rx=15.8, ry=15.0,
        cx_fn=lambda s: np.interp(476.0 + s * 172.0, z_h, cx_h),
        n_flutes=10, flute_depth_mm=2.3, waist_pinch=0.05, n_theta=192, n_z=48,
    )
    col_476 = _turned_bronze_collar(float(np.interp(476.0, z_h, cx_h)), 476.0, rx_c=18.8, ry_c=16.2, hh_c=5.6)
    col_546 = _turned_bronze_collar(4.8, 546.0, rx_c=19.0, ry_c=17.0, hh_c=5.2)
    col_638 = _turned_bronze_collar(4.8, 638.0, rx_c=18.8, ry_c=16.4, hh_c=4.8)
    col_650 = _turned_bronze_collar(4.8, 650.0, rx_c=18.0, ry_c=15.4, hh_c=4.2)
    cx_460 = float(np.interp(460.0, z_h, cx_h))
    langet_apron = dg.make_beveled_xz_cutter(
        [(cx_460 - 15.2, 476.0), (cx_460 + 15.2, 476.0), (cx_460 + 12.0, 460.0), (cx_460, 442.0), (cx_460 - 12.0, 460.0)],
        half_depth_y=15.0, bevel_out=-2.4, bevel_y=2.8,
    )
    langet_keel = dg.sweep_3d_sculpted_arm(
        np.array([[cx_460, 0.0, 476.0], [cx_460, 0.0, 458.0], [cx_460, 0.0, 441.5]]),
        np.array([3.2, 2.2, 0.7]), np.array([16.6, 15.6, 12.0]), profile="gothic_keel",
    )

    # V3_R2's 8.1-WINNING TWO-TIER GOTHIC WINGED-CLAW POMMEL (SHARP FLARED SIDE SPURS + CRISP FACETED PINCERS!)
    claw_l = dg.sample_bezier_3d([4.8, 0.0, 78.0], [-32.0, 0.0, 72.0], [-56.0, 0.0, 40.0], [-12.0, 0.0, 0.3], 42)
    claw_r = dg.sample_bezier_3d([4.8, 0.0, 78.0], [42.0, 0.0, 72.0], [66.0, 0.0, 40.0], [22.0, 0.0, 0.3], 42)
    pom_cusp = dg.revolve_profile_rz(
        [(0.0, 46.0), (0.6, 49.0), (5.2, 60.0), (12.0, 73.0), (15.6, 80.0), (0.0, 80.0)], segs=8
    ).translate([4.8, 0.0, 0.0])
    horn_l = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([-11.0, 0.0, 77.0], [-24.0, 0.0, 74.0], [-36.0, 0.0, 78.0], [-43.5, 0.0, 88.5], 18),
        np.linspace(5.6, 0.65, 18), np.linspace(5.2, 0.60, 18), profile="gothic_keel",
    )
    horn_r = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([21.0, 0.0, 77.0], [34.0, 0.0, 74.0], [46.0, 0.0, 78.0], [53.5, 0.0, 88.5], 18),
        np.linspace(5.6, 0.65, 18), np.linspace(5.2, 0.60, 18), profile="gothic_keel",
    )
    pom = dg.batch_union([
        pom_cusp, horn_l, horn_r,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(12.8, 0.60, 42), np.linspace(10.4, 0.58, 42), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(13.0, 0.60, 42), np.linspace(10.4, 0.58, 42), profile="gothic_keel"),
    ])

    # SLENDER FLAT-FACETED DIAMOND HALBERD SPEARHEAD ON SLEEK FLARED PEDESTAL!
    spear_zs = np.array([654.0, 666.0, 682.0, 704.0, 726.0, 746.0, 764.0])
    spear_hw = np.array([9.4, 14.2, 13.0, 10.4, 7.4, 4.2, 0.30])
    spear = dg.build_sculpted_blade(
        654.0, 110.0,
        lambda u: (
            4.8 - float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8 + float(np.interp(654.0 + u * 110.0, spear_zs, spear_hw)),
            4.8,
            10.8 * (1.0 - 0.82 * (u ** 0.90)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=84, edge_half_t=0.45,
    )
    sp_ridge = dg.sweep_3d_sculpted_arm(
        np.column_stack([np.full(26, 4.8), np.zeros(26), np.linspace(658.0, 762.5, 26)]),
        np.linspace(2.4, 0.30, 26), np.linspace(11.4, 1.2, 26), profile="gothic_keel",
    )
    spear_bolster = dg.revolve_profile_rz(
        [(0.0, 648.0), (17.2, 648.0), (10.6, 652.5), (9.8, 655.5), (15.0, 659.5), (12.0, 662.5), (0.0, 662.5)],
        segs=64, scale_x=1.0, scale_y=0.84,
    ).translate([4.8, 0.0, 0.0])

    # EXTENDED UPPER & LOWER CRESCENT HORN SWEEP (`z=430..750`) + SILKY 64-PT GOTHIC TEARDROP WINDOWS!
    z_out_k = np.array([430, 454, 480, 510, 545, 589, 633, 668, 698, 724, 750], dtype=np.float64)
    x_out_k = np.array([50.5, 96.5, 122.0, 141.0, 154.0, 159.2, 154.0, 141.0, 121.5, 96.5, 50.0], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    z_in_k = np.array([430, 446, 464, 482, 502, 526, 550, 570, 589, 608, 628, 652, 676, 696, 714, 732, 750], dtype=np.float64)
    x_in_k = np.array([50.0, 61.0, 69.5, 76.0, 75.0, 71.0, 58.0, 18.0, 18.0, 18.0, 58.0, 71.0, 75.0, 76.0, 69.5, 60.5, 49.5], dtype=np.float64)
    z_dense = np.linspace(430.0, 750.0, 144)
    outer_c = np.column_stack([np.clip(cs_out(z_dense), 49.0, 160.5), z_dense])
    inner_c = np.column_stack([np.interp(z_dense, z_in_k, x_in_k), z_dense])

    ts = np.linspace(0.0, 1.0, len(z_dense))
    t_in = 7.4 + 8.8 * np.exp(-(((ts - 0.50) / 0.22) ** 2))
    t_md = 6.2 + 6.0 * np.exp(-(((ts - 0.50) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        inner_c, outer_c, t_in, t_md, thick_edge=0.58, hollow_k=0.56, add_edge_fuller_step=True, pinch_guard=True
    )

    def _smooth_gothic_kidney(z_lo: float, z_hi: float, x_in_v: float, x_out_v: float, bow_out: float, bow_in: float) -> List[Tuple[float, float]]:
        zc_k, hz_k = 0.5 * (z_lo + z_hi), 0.5 * (z_hi - z_lo)
        xc_k, hx_k = 0.5 * (x_in_v + x_out_v), 0.5 * (x_out_v - x_in_v)
        t_ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        ct, st = np.cos(t_ang), np.sin(t_ang)
        z_pts = zc_k + hz_k * np.sign(st) * (np.abs(st) ** 0.86)
        x_bow = bow_out * (1.0 - st * st) * np.maximum(0.0, ct) - bow_in * (1.0 - st * st) * np.maximum(0.0, -ct)
        x_pts = xc_k + hx_k * ct + x_bow - 5.2 * (st * st)
        return [(float(x), float(z)) for x, z in zip(x_pts, z_pts)]

    k_lo_poly = _smooth_gothic_kidney(526.0, 576.0, x_in_v=84.5, x_out_v=115.5, bow_out=5.6, bow_in=-1.8)
    k_hi_poly = _smooth_gothic_kidney(600.0, 653.5, x_in_v=84.5, x_out_v=115.5, bow_out=5.6, bow_in=-1.8)
    cuts_lo = lego.build_double_terrace_pierced_window(k_lo_poly, blade_half_y=11.0, terrace_expand_mm=2.5, terrace_depth_mm=2.2, through_bevel_out=2.6, through_bevel_y=3.4)
    cuts_hi = lego.build_double_terrace_pierced_window(k_hi_poly, blade_half_y=11.0, terrace_expand_mm=2.5, terrace_depth_mm=2.2, through_bevel_out=2.6, through_bevel_y=3.4)

    bridge_spine = dg.sweep_3d_sculpted_arm(
        np.array([[22.0, 0.0, 588.0], [68.0, 0.0, 588.0], [108.0, 0.0, 588.0], [134.0, 0.0, 588.0]]),
        np.array([3.6, 2.6, 1.8, 0.7]), np.array([11.4, 9.0, 7.4, 3.6]), profile="gothic_keel",
    )

    # CLEAN SCULPTED BAROQUE CRUCIFORM BRACKET + FLUSH CURVED FILIGREE RIM PIPING (7.2 PartMacro WIN!)
    cx_s, cz_s, hy_s = 4.8, 588.5, 17.6
    cruc_poly = [
        (cx_s, cz_s + 32.0), (cx_s - 13.0, cz_s + 16.0), (cx_s - 34.0, cz_s + 5.5),
        (cx_s - 41.0, cz_s + 12.0), (cx_s - 58.0, cz_s + 3.0),
        (cx_s - 41.0, cz_s - 7.5), (cx_s - 34.0, cz_s - 2.0), (cx_s - 13.0, cz_s - 16.0),
        (cx_s, cz_s - 32.0), (cx_s + 14.0, cz_s - 16.0), (cx_s + 44.0, cz_s - 5.5),
        (cx_s + 51.0, cz_s - 12.0), (cx_s + 70.0, cz_s),
        (cx_s + 51.0, cz_s + 12.0), (cx_s + 44.0, cz_s + 5.5), (cx_s + 14.0, cz_s + 16.0),
    ]
    cruc_raw = dg.make_beveled_xz_cutter(cruc_poly, half_depth_y=hy_s, bevel_out=-2.4, bevel_y=3.2)
    sp_cuts: List[mf.Manifold] = []
    for sx, sz in ((+1.0, +1.0), (+1.0, -1.0), (-1.0, +1.0), (-1.0, -1.0)):
        sp_p = [(cx_s + sx * 4.5, cz_s + sz * 4.5), (cx_s + sx * 21.0, cz_s + sz * 4.5), (cx_s + sx * 4.5, cz_s + sz * 19.0)]
        if sx * sz < 0:
            sp_p = sp_p[::-1]
        sc = mf.Manifold.extrude(mf.CrossSection([sp_p]), 4.2).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_s + 1.6, 0.0])
        sp_cuts.extend([sc, dg.mirror_y(sc)])
    cruc_carved = dg.batch_diff(cruc_raw, sp_cuts)

    baroque_parts: List[mf.Manifold] = [cruc_carved]
    for sz in (+1.0, -1.0):
        baroque_parts.append(
            lego.draw_bezier_ribbon_xz(
                (cx_s + 1.5, cz_s + sz * 27.0), (cx_s + 13.0, cz_s + sz * 15.0),
                (cx_s + 37.0, cz_s + sz * 7.0), (cx_s + 66.0, cz_s + sz * 1.2),
                w0=2.8, w1=1.0, hy0=3.2, hy1=1.2, y_center=hy_s * 0.80, y_bow=-1.4, n=24, bilateral=True,
            )
        )
        baroque_parts.append(
            lego.draw_bezier_ribbon_xz(
                (cx_s - 1.5, cz_s + sz * 26.0), (cx_s - 13.0, cz_s + sz * 14.0),
                (cx_s - 31.0, cz_s + sz * 6.5), (cx_s - 54.0, cz_s + 3.0 + sz * 1.0),
                w0=2.8, w1=1.0, hy0=3.2, hy1=1.2, y_center=hy_s * 0.80, y_bow=-1.4, n=22, bilateral=True,
            )
        )
    baroque_parts.append(
        dg.sweep_3d_sculpted_arm(
            np.array([[cx_s - 59.0, 0.0, cz_s + 3.1], [cx_s, 0.0, cz_s + 0.13], [cx_s + 71.0, 0.0, cz_s + 0.13]]),
            np.array([1.2, 3.4, 1.1]), np.array([7.6, hy_s + 3.6, 7.2]), profile="gothic_keel",
        )
    )
    baroque_parts.append(
        dg.sweep_3d_sculpted_arm(
            np.array([[cx_s + 0.11, 0.0, cz_s - 34.0], [cx_s + 0.11, 0.0, cz_s], [cx_s + 0.11, 0.0, cz_s + 34.0]]),
            np.array([1.2, 3.4, 1.2]), np.array([15.2, hy_s + 3.6, 15.2]), profile="gothic_keel",
        )
    )
    baroque_boss = dg.batch_union(baroque_parts)

    # SHARP PRONOUNCED DORSAL STEP-BARB ON CROW-BEAK (`(-26, 642) -> (-37, 623)`)!
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 626.0], [-10.0, 0.0, 627.0], [-19.0, 0.0, 634.0], [-26.5, 0.0, 642.5], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-26.5, 0.0, 642.5], [-30.0, 0.0, 630.0], [-33.5, 0.0, 624.5], [-37.0, 0.0, 623.5], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-37.0, 0.0, 623.5], [-82.0, 0.0, 623.0], [-126.0, 0.0, 594.0], [-152.0, 0.0, 526.0], 28)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 576.0], [-42.0, 0.0, 584.0], [-98.0, 0.0, 571.0], [-151.0, 0.0, 527.0], 40)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(
        beak_top[:nb], beak_bot[:nb],
        11.8 * (1.0 - 0.88 * tb) + 0.65, 9.4 * (1.0 - 0.86 * tb) + 0.60,
        thick_edge=0.60, hollow_k=0.50, add_edge_fuller_step=True, pinch_guard=True,
    )
    beak_fuller_rib = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([-18.0, 0.0, 616.0], [-56.0, 0.0, 614.0], [-104.0, 0.0, 594.0], [-146.0, 0.0, 533.0], 28),
        np.linspace(3.4, 0.60, 28), np.linspace(11.6, 1.5, 28), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_fuller_rib])

    head = dg.batch_diff(
        dg.batch_union([blade_raw, bridge_spine, baroque_boss, back_beak]),
        [*cuts_lo, *cuts_hi],
    )
    return dg.batch_union([
        pom, *shaft_parts, fluted_col, col_476, col_546, col_638, col_650,
        langet_apron, langet_keel, spear_bolster, spear, sp_ridge, head,
    ])


# ==============================================================================
# ROUND 6 — GRAND FINALE `9.0+ / 10` MUSEUM MASTERPIECE PUSH (`A1_V3_R6` & `S2_V3_R6`)
# Built directly from Senior `Pro` + `Flash` Museum Jury critiques of `A1_V3_R2` (8.8 Showdown / 8.5 Flash / 7.9 Pro)!
# ==============================================================================
def _build_embossed_dwarven_collar_band(
    zc: float, rw: float, hh: float, sy_scale: float = 0.89, n_keys: int = 12
) -> mf.Manifold:
    """Flat-chamfered architectural bronze collar band inlaid with crisp embossed Dwarven key-fret blocks!"""
    ring = dg.revolve_profile_rz(
        [(0.0, -hh*0.5), (rw - 2.0, -hh*0.5), (rw, -hh*0.5 + 2.0), (rw, hh*0.5 - 2.0), (rw - 2.0, hh*0.5), (0.0, hh*0.5)],
        segs=56, scale_x=1.0, scale_y=sy_scale,
    ).translate([0.0, 0.0, zc])
    # Carve central recessed channel (`depth = 1.6mm`), then inlay `n_keys` bold chamfered Dwarven fretwork blocks!
    ch_h = hh * 0.44
    ch = dg.revolve_profile_rz(
        [(rw - 1.6, -ch_h*0.5), (rw + 2.5, -ch_h*0.5), (rw + 2.5, ch_h*0.5), (rw - 1.6, ch_h*0.5)],
        segs=56, scale_x=1.0, scale_y=sy_scale,
    ).translate([0.0, 0.0, zc])
    ring_c = dg.batch_diff(ring, [ch])
    blocks: List[mf.Manifold] = [ring_c]
    bw = max(3.2, 2.0 * math.pi * rw / (n_keys * 2.1))
    for k in range(n_keys):
        th = (2.0 * math.pi * k) / n_keys
        bx = (rw - 0.6) * math.cos(th)
        by = (rw - 0.6) * sy_scale * math.sin(th)
        blk = mf.Manifold.cube([2.4, bw, ch_h * 0.78], center=True).rotate([0.0, 0.0, math.degrees(th)]).translate([bx, by, zc])
        blocks.append(blk)
    return dg.batch_union(blocks)


def build_a1_v3_r6() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V3_R6 — PUSHING OUR 8.8 SHOWDOWN / 8.5 FLASH / 7.9 PRO CHAMP PAST 9.0 / 10!!
    Directly executes ALL 5 surgical directives shared unanimously by BOTH Flash & Pro Museum Juries:
      1. BOLD, DEEPLY UNDERCUT `6.4mm`-WIDE FLAT-BEVELED HIGH-RELIEF WOVEN DWARVEN INTERLACE STRAPS
         inside 7.2mm-deep socket & langet pockets (replaces fine shallow knurling/lattice with unmistakable
         heroic Khazad-dum over-under cast-bronze strapwork + prominent corner rivets!).
      2. BOLD RECESSED CHEVRON & INTERLACE INLAYS ON BOTH FLAT CHEEK PLATES (`x=34..74`) + ENLARGED
         BOLD 45°-CHAMFERED DIAMOND APERTURE & STEPPED BEZEL!
      3. DEEP CONTINUOUS OVERLAPPING HELICAL LEATHER GRIP WRAPS (`shingle_step=2.2mm`, crisp analytical
         front/back X-stitches — replaces shallow lathe-like grip grooves!) + EMBOSSED DWARVEN FRETWORK
         ON ALL THREE BRONZE COLLAR RINGS + ORGANIC WOOD-GRAIN GROOVES ON UPPER OAK SHAFT!
      4. REFINED 3-TIER CHAMFERED CAST-ARMOR REAR ANVIL POLL (eliminates boxy right-angle slabs w/
         sculpted armored crown chamfers & recessed side hammer fuller + crisp 4-faceted rear spike!).
      5. Preserves A1_V3_R2's exact `94.8%` Sil-IoU / `9.0`-rated silhouette & razor C² bearded blade!
    """
    from scipy.interpolate import CubicSpline

    # 1. Crisp Flat-Front 3-Tier Stone-Cut Octagonal Anvil Pommel (`Z = 0..108`)
    pom = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.4, 0.8), (27.5, 42.0),
            (25.2, 44.5), (25.2, 46.5),
            (36.9, 58.0), (36.9, 86.0),
            (26.5, 98.0), (23.8, 102.0), (23.8, 114.0), (0.0, 114.0),
        ],
        scale_x=1.0, scale_y=0.88,
    )

    # 2 & 3. DEEP OVERLAPPING HELICAL LEATHER WRAPS + ANALYTICAL X-STITCHES + EMBOSSED FRETWORK COLLARS + WOOD GRAIN!
    haft = dg.revolve_profile_rz(
        [(0.0, 104.0), (22.3, 104.0), (22.3, 678.0), (0.0, 678.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    # Organic multi-depth longitudinal wood-grain grooves along bare upper oak shaft (`Z = 374..486`)!
    car_wood = dg.DaggerGripCarrier(374.0, 486.0, rx_mid=22.4, ry_mid=19.8, waist_pinch=0.0)
    zs_w = np.linspace(374.0, 486.0, 40)
    ths_w = np.linspace(0.0, 2.0 * math.pi, 160, endpoint=False)
    wood_rings: List[np.ndarray] = []
    for z in zs_w:
        s = (z - 374.0) / 112.0
        env = min(1.0, s / 0.07) * min(1.0, (1.0 - s) / 0.07)
        # Multi-harmonic subtle oak grain channels (NOT uniform mechanical gears!)
        grain = -(
            0.48 * (np.sin(9.0 * ths_w + 0.35 * math.sin(2.0 * math.pi * s)) ** 2)
            + 0.32 * (np.sin(17.0 * ths_w - 0.25 * s) ** 2)
        ) * env
        wood_rings.append(car_wood.eval_xyz(ths_w, np.full_like(ths_w, z), grain))
    upper_oak = dg.loft_rings_manifold(wood_rings, cap_ends=True, name="oak_wood_grain")

    # DEEP OVERLAPPING HELICAL LEATHER GRIP STRAPS (`shingle_step=2.25mm`, bold tactile wraps + analytical X-stitches!)
    gc_lo = dg.DaggerGripCarrier(122.0, 214.0, rx_mid=22.8, ry_mid=20.2, waist_pinch=0.0)
    gc_hi = dg.DaggerGripCarrier(236.0, 354.0, rx_mid=22.8, ry_mid=20.2, waist_pinch=0.0)
    grip_lo = lego.build_mirrored_shingle_leather_grip(
        gc_lo, n_wraps_per_half=4.5, shingle_step_mm=2.25, mirrored_halves=False,
        add_center_x_stitches=True, n_theta=200, n_z=140, z_margin_mm=0.8,
    )
    grip_hi = lego.build_mirrored_shingle_leather_grip(
        gc_hi, n_wraps_per_half=5.5, shingle_step_mm=2.25, mirrored_halves=False,
        add_center_x_stitches=True, n_theta=200, n_z=160, z_margin_mm=0.8,
    )

    # EMBOSSED DWARVEN FRETWORK ON ALL 3 GRIP COLLARS + UPPER FERRULE (`r_max <= 26.2mm` -> ZERO silhouette bloat!)
    bands = [
        _build_embossed_dwarven_collar_band(117.0, rw=25.4, hh=13.5, n_keys=12),
        _build_embossed_dwarven_collar_band(225.0, rw=26.2, hh=20.0, n_keys=12),
        _build_embossed_dwarven_collar_band(364.0, rw=26.4, hh=20.0, n_keys=12),
        _build_embossed_dwarven_collar_band(496.0, rw=25.8, hh=15.0, n_keys=12),
    ]

    # 4 & 5. BOLD, DEEPLY UNDERCUT `6.4mm` WOVEN DWARVEN INTERLACE STRAPS IN SOCKET & LANGET (ZERO FINE KNURLING!)
    langet_raw = dg.make_beveled_xz_cutter(
        [(-27.2, 504.0), (27.2, 504.0), (27.2, 574.0), (-27.2, 574.0)],
        half_depth_y=25.2, bevel_out=-3.0, bevel_y=3.4,
    )
    # Deep 6.4mm dark shadow pocket (`floor y = 25.2 - 6.4 = 18.8mm`!)
    l_rec = mf.Manifold.cube([37.0, 12.8, 49.0], center=True).translate([0.0, 25.2, 540.0])
    langet = dg.batch_diff(langet_raw, [l_rec, dg.mirror_y(l_rec)])

    sock_raw = dg.make_beveled_xz_cutter(
        [(-31.2, 574.0), (31.2, 574.0), (31.2, 673.0), (-31.2, 673.0)],
        half_depth_y=28.6, bevel_out=-4.0, bevel_y=4.4,
    )
    # Deep 7.2mm dark shadow pocket (`floor y = 28.6 - 7.2 = 21.4mm`!)
    s_rec = mf.Manifold.cube([37.0, 14.4, 78.0], center=True).translate([0.0, 28.6, 624.0])
    socket = dg.batch_diff(sock_raw, [s_rec, dg.mirror_y(s_rec)])

    top_cap = _make_oct_prism_flat_front(
        [
            (0.0, 670.0), (30.5, 670.0), (32.4, 673.0), (32.4, 677.5), (27.8, 679.5),
            (27.8, 681.5), (22.0, 684.5), (0.0, 684.5),
        ],
        scale_x=1.0, scale_y=0.90,
    )

    # BOLD HEROIC 2-STRAND OVER-UNDER FLAT-BEVELED DWARVEN INTERLACE (`6.4mm` wide straps, `4.6mm` thick, `2.5mm` dramatic weave!)
    ornaments: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        # Eye socket: 2 bold chunky over-under braided figure-8 bronze straps (`n_cycles=1.5`, ZERO thin knurling!)
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -18.0, 18.0, z_center=624.0, half_h=38.0, y_base=24.8, sy=sy,
                n_strands=2, n_cycles=1.5, weave_amp_mm=2.55, ribbon_w=6.4, ribbon_thk=4.4,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        # Langet sleeve: matching bold chunky single figure-8 over-under bronze weave (`n_cycles=1.0`)!
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -17.8, 17.8, z_center=540.0, half_h=23.8, y_base=21.8, sy=sy,
                n_strands=2, n_cycles=1.0, weave_amp_mm=2.30, ribbon_w=6.0, ribbon_thk=4.0,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        # Prominent domed bronze rivets on bottom langet rail + 4 outer socket stiles!
        ornaments.append(
            dg.revolve_profile_rz([(0.0, -2.5), (2.9, -2.5), (2.9, 1.0), (1.9, 2.6), (0.0, 3.2)], segs=12)
            .rotate([90.0 * (-sy), 0.0, 0.0]).translate([0.0, sy * 24.8, 509.5])
        )
        for sx in (-1.0, +1.0):
            for zr in (588.0, 660.0):
                ornaments.append(
                    dg.revolve_profile_rz([(0.0, -2.5), (2.9, -2.5), (2.9, 1.0), (1.8, 2.6), (0.0, 3.2)], segs=8)
                    .rotate([90.0 * (-sy), 0.0, 0.0]).translate([sx * 25.0, sy * 28.0, zr])
                )

    # 6 & 7. V3_R2's EXACT `94.8%`-IoU / `9.0`-SILHOUETTE BEARDED BLADE + BOLD CHEVRON CHEEK INLAYS + ENLARGED DIAMOND!
    z_out_k = np.array([454, 473, 495, 520, 549, 578, 606, 634, 663, 690, 710, 720], dtype=np.float64)
    x_out_k = np.array([109.2, 125.8, 141.5, 154.0, 164.2, 171.4, 175.2, 174.8, 170.6, 163.8, 157.8, 153.6], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    z_in_k = np.array([454, 464, 473, 492, 511, 530, 549, 568, 587, 606, 625, 644, 663, 672, 684, 700, 712, 720], dtype=np.float64)
    x_in_k = np.array([103.5, 102.0, 98.5, 88.5, 84.2, 95.5, 99.0, 93.3, 73.5, 22.0, 22.0, 22.0, 22.0, 68.0, 105.0, 129.0, 141.0, 147.0], dtype=np.float64)
    zd = np.linspace(454.0, 720.0, 136)
    in_c = np.column_stack([np.interp(zd, z_in_k, x_in_k), zd])
    out_c = np.column_stack([np.clip(cs_out(zd), 108.0, 176.0), zd])
    ts = np.linspace(0.0, 1.0, len(zd))
    t_in = 8.4 + 10.2 * np.exp(-(((ts - 0.62) / 0.24) ** 2))
    t_md = 6.8 + 6.8 * np.exp(-(((ts - 0.62) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        in_c, out_c, t_in, t_md, thick_edge=0.70, hollow_k=0.44, add_edge_fuller_step=True, pinch_guard=True
    )

    # Extended forged cheek plate + DEEP dark recessed field + BOLD RAISED DWARVEN CHEVRON INLAYS (`x=34..74`)!
    cheek_poly = [(20.0, 585.0), (105.0, 577.0), (132.0, 627.3), (105.0, 677.0), (20.0, 669.0)]
    cheek_raw = dg.make_beveled_xz_cutter(cheek_poly, half_depth_y=19.6, bevel_out=-5.4, bevel_y=5.8)
    cheek_in_poly = [(31.0, 595.0), (99.0, 589.0), (118.0, 627.3), (99.0, 665.0), (31.0, 659.0)]
    ch_rec = mf.Manifold.extrude(mf.CrossSection([cheek_in_poly]), 6.8).rotate([90.0, 0.0, 0.0]).translate([0.0, 20.8, 0.0])  # floor y = 14.0
    cheek_plate = dg.batch_diff(cheek_raw, [ch_rec, dg.mirror_y(ch_rec)])

    # Bold nested Dwarven chevron & cross-brace bronze inlays inside BOTH ±Y cheek recesses (`x=34..75`)!
    cheek_inlays: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        fn = (0.0, sy, 0.0)
        # Outer raised chevron framing the inner cheek recess
        c1 = np.array([[34.0, sy*17.2, 600.0], [64.0, sy*17.4, 627.3], [34.0, sy*17.2, 654.6]])
        c2 = np.array([[48.0, sy*17.6, 602.0], [74.0, sy*17.8, 627.3], [48.0, sy*17.6, 652.6]])
        c_mid = np.array([[32.0, sy*16.2, 627.3], [52.0, sy*16.2, 627.3], [74.0, sy*16.2, 627.3]])
        cheek_inlays.append(lego.sweep_flat_face_celtic_ribbon(c1, fn, width_mm=4.8, thk_mm=3.6, profile="beveled_bar"))
        cheek_inlays.append(lego.sweep_flat_face_celtic_ribbon(c2, fn, width_mm=4.4, thk_mm=3.4, profile="beveled_bar"))
        cheek_inlays.append(lego.sweep_flat_face_celtic_ribbon(c_mid, fn, width_mm=4.2, thk_mm=3.0, profile="beveled_bar"))
        # 2 cheek bronze rivets flanking the chevron root (`x=39, z=606 & 648`)
        for zr in (606.0, 648.0):
            cheek_inlays.append(
                dg.revolve_profile_rz([(0.0, -2.5), (2.4, -2.5), (2.4, 1.0), (1.5, 2.2), (0.0, 2.6)], segs=8)
                .rotate([90.0 * (-sy), 0.0, 0.0]).translate([39.0, sy * 17.4, zr])
            )

    # Enlarged bold stepped 45°-chamfered Diamond Bezel + generous crisp through-diamond aperture!
    xc_d, zc_d = 98.4, 627.3
    d_bez = [(xc_d, zc_d - 24.5), (xc_d + 26.0, zc_d), (xc_d, zc_d + 24.5), (xc_d - 26.0, zc_d)]
    d_in = [(xc_d, zc_d - 13.4), (xc_d + 14.8, zc_d), (xc_d, zc_d + 13.4), (xc_d - 14.8, zc_d)]
    d_bezel = dg.make_beveled_xz_cutter(d_bez, half_depth_y=22.0, bevel_out=-4.4, bevel_y=5.0)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=50.0, bevel_out=3.2, bevel_y=4.0)
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, *cheek_inlays, d_bezel]), [d_cut])

    # 8. REFINED 3-TIER CHAMFERED CAST-ARMOR REAR ANVIL POLL (ZERO BOXY SLABS!) + CRISP 4-FACETED SPIKE!
    poll_neck = dg.make_beveled_xz_cutter(
        [(-64.0, 595.0), (-22.0, 595.0), (-22.0, 662.0), (-64.0, 662.0)],
        half_depth_y=24.6, bevel_out=-5.8, bevel_y=6.2,
    )
    # Tier 1: Heavy chamfered cast-bronze armor housing w/ sweeping 45° armored shoulder chamfers!
    anvil_poly = [
        (-96.0, 587.0), (-62.0, 587.0), (-55.0, 596.0), (-55.0, 659.0),
        (-62.0, 668.0), (-96.0, 668.0), (-104.0, 656.0), (-104.0, 598.0),
    ]
    anvil_raw = dg.make_beveled_xz_cutter(anvil_poly, half_depth_y=29.2, bevel_out=-7.8, bevel_y=8.2)
    # Recessed cast-armor side fuller panel carved cleanly into BOTH ±Y faces of the anvil block + raised inner boss!
    anv_rec_poly = [(-91.0, 604.0), (-68.0, 604.0), (-68.0, 651.0), (-91.0, 651.0)]
    anv_rec = mf.Manifold.extrude(mf.CrossSection([anv_rec_poly]), 4.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 30.2, 0.0])
    anvil_block = dg.batch_diff(anvil_raw, [anv_rec, dg.mirror_y(anv_rec)])
    # Cast-armor stepped octagonal collar boss seating the crisp 4-faceted rear war-spike!
    anvil_col = dg.make_beveled_xz_cutter(
        [(-109.5, 600.0), (-99.0, 600.0), (-99.0, 655.0), (-109.5, 655.0)],
        half_depth_y=24.0, bevel_out=-3.6, bevel_y=4.0,
    )
    sp_base = np.array([[-107.0, -21.5, 601.5], [-107.0, +21.5, 601.5], [-107.0, +21.5, 654.0], [-107.0, -21.5, 654.0]])
    sp_mid = np.array([[-137.0, -11.5, 613.5], [-137.0, +11.5, 613.5], [-137.0, +11.5, 645.0], [-137.0, -11.5, 645.0]])
    sp_tip = np.array([[-168.5, -0.5, 629.5], [-168.5, +0.5, 629.5], [-168.5, +0.5, 630.5], [-168.5, -0.5, 630.5]])
    rear_spike = dg.loft_rings_manifold([sp_base, sp_mid, sp_tip], cap_ends=True, name="a1_rear_spike")
    poll = dg.batch_union([poll_neck, anvil_block, anvil_col, rear_spike])

    return dg.batch_union([
        pom, haft, upper_oak, grip_lo, grip_hi, *bands, langet, socket, top_cap, *ornaments, blade, poll
    ])


def build_s2_v3_r6() -> mf.Manifold:
    """
    S2_Dwarven_Runic_Greatsword V3_R6 — GRAND FINALE PUSHING OUR 8.4/10 (`95.6%` IoU) CHAMP PAST 9.0!
    Directly executes ALL 4 Pro + Flash Museum Jury directives:
      1. BOLD, DEEPLY UNDERCUT 2-STRAND INTERWOVEN FLAT-BEVELED DWARVEN BRAID (`6.2mm` wide straps,
         `4.2mm` thick, `2.2mm` physical over-under weave inside 6.4mm-deep pocket -> 100% WATERTIGHT,
         ZERO plain XXXX crosses, ZERO thin knurling, ZERO `nm=4` segment clashes!).
      2. DEEP OVERLAPPING DIAGONAL SHINGLE LEATHER STRAPS (`shingle_step=2.25mm`, 5 upper + 5 lower
         mirrored taut cowhide wraps -> ZERO lumpy spiral rings!).
      3. LARGER, BOLDER PROTRUDING FLAT-FACETED OCTAGONAL CENTRAL BOSS (`R=27mm`, `+13mm` proud!) +
         CHUNKIER CHAMFERED ENDCAPS + RAZOR-SHARP FLAT-FACETED OCTAGONAL BIPYRAMID POMMEL (`z=0` apex!).
      4. WIDER FRAMED RICASSO DIAMOND CUTOUT (`x=±11.2, z=429..457`) + stepped architectural pillars!
    """
    pom_core = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.25, 0.25), (16.0, 13.0), (32.5, 26.5), (44.4, 37.5),
            (44.4, 57.5), (27.2, 81.5), (24.4, 91.5), (24.4, 108.0), (0.0, 108.0),
        ],
        scale_x=1.0, scale_y=0.80,
    )
    pom_med = dg.make_beveled_xz_cutter(
        [(20.0 * math.cos(math.radians(22.5 + 45.0 * k)), 47.5 + 20.0 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)],
        half_depth_y=37.4, bevel_out=-4.4, bevel_y=4.8,
    )
    pom = dg.batch_union([pom_core, pom_med])

    col_bot = _make_oct_prism_flat_front(
        [
            (0.0, 88.0), (26.0, 88.0), (30.0, 91.0), (30.0, 95.5), (27.2, 98.0),
            (29.8, 100.8), (29.8, 105.5), (26.8, 108.5), (0.0, 108.5),
        ],
        scale_x=1.0, scale_y=0.84,
    )

    # DEEP TAUT OVERLAPPING DIAGONAL LEATHER STRAPS (`shingle_step=2.25mm`, 5 upper + 5 lower mirrored cowhide wraps!)
    haft = dg.revolve_profile_rz(
        [(0.0, 96.0), (24.6, 96.0), (24.6, 336.0), (0.0, 336.0)],
        segs=64, scale_x=1.0, scale_y=0.84,
    )
    gc = dg.DaggerGripCarrier(
        106.0, 294.0, rx_mid=25.6, ry_mid=21.4, waist_pinch=0.0,
        rx_fn=lambda s: 25.2 + 0.7 * np.sin(np.pi * s) + 1.4 * np.maximum(0.0, (s - 0.80) / 0.20),
        ry_fn=lambda s: 21.2 + 0.6 * np.sin(np.pi * s) + 1.1 * np.maximum(0.0, (s - 0.80) / 0.20),
    )
    grip_leather = lego.build_mirrored_shingle_leather_grip(
        gc, n_wraps_per_half=5.0, shingle_step_mm=2.25, mirrored_halves=True,
        add_center_x_stitches=False, n_theta=224, n_z=210, z_margin_mm=1.0,
    )
    col_top = _make_oct_prism_flat_front(
        [
            (0.0, 285.0), (27.2, 285.0), (31.4, 288.5), (31.4, 293.8), (28.5, 296.5),
            (34.6, 300.5), (35.4, 309.5), (32.4, 316.0), (0.0, 316.0),
        ],
        scale_x=1.0, scale_y=0.84,
    )

    # BOLD, DEEPLY UNDERCUT 2-STRAND INTERWOVEN FLAT-BEVELED DWARVEN BRAID (100% WATERTIGHT!)
    zc_g = 342.0
    hh_arm = 24.5
    hy_g = 22.4
    arm_rect = [(-124.0, zc_g - hh_arm), (124.0, zc_g - hh_arm), (124.0, zc_g + hh_arm), (-124.0, zc_g + hh_arm)]
    guard_beam_raw = dg.make_beveled_xz_cutter(arm_rect, half_depth_y=hy_g, bevel_out=-2.8, bevel_y=3.2)

    rec_cuts: List[mf.Manifold] = []
    weave_parts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        x_in, x_out = (40.0, 118.0) if sx > 0 else (-118.0, -40.0)
        # Deep 6.6mm shadow pocket (`floor y = 22.4 - 6.6 = 15.8mm`!)
        pcut = mf.Manifold.cube([x_out - x_in, 13.2, (hh_arm - 5.2) * 2.0], center=True).translate([0.5 * (x_in + x_out), hy_g, zc_g])
        rec_cuts.extend([pcut, dg.mirror_y(pcut)])
        for sy in (+1.0, -1.0):
            weave_parts.append(
                lego.build_chiseled_dwarven_plait_panel(
                    x_in + 2.0, x_out - 2.0, z_center=zc_g, half_h=hh_arm - 7.0,
                    y_base=hy_g - 3.6, sy=sy, n_strands=2, n_cycles=2.25,
                    weave_amp_mm=2.25, ribbon_w=6.2, ribbon_thk=4.2,
                    profile="beveled_bar", orientation="horizontal", add_frame_and_rivets=False,
                )
            )
            zh_b = hh_arm - 4.4
            yf = sy * (hy_g - 0.15)
            bpts = np.array([[x_in - 0.5, yf, zc_g - zh_b], [x_out + 0.5, yf, zc_g - zh_b], [x_out + 0.5, yf, zc_g + zh_b], [x_in - 0.5, yf, zc_g + zh_b], [x_in - 0.5, yf, zc_g - zh_b]])
            weave_parts.append(dg.sweep_3d_sculpted_arm(bpts, 2.2, 2.6, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
    guard_beam = dg.batch_diff(guard_beam_raw, rec_cuts)

    # Chunkier, bolder planar-chamfered hammerhead end-caps (`x = ±118..±160.5`)!
    ec_col_r = dg.make_beveled_xz_cutter(
        [(117.0, zc_g - 29.8), (130.5, zc_g - 29.8), (130.5, zc_g + 29.8), (117.0, zc_g + 29.8)],
        half_depth_y=hy_g + 5.2, bevel_out=-3.0, bevel_y=3.6,
    )
    ec_head_r = dg.make_beveled_xz_cutter(
        [
            (128.0, zc_g - 29.5), (151.0, zc_g - 27.2), (160.5, zc_g - 18.0),
            (160.5, zc_g + 18.0), (151.0, zc_g + 27.2), (128.0, zc_g + 29.5),
        ],
        half_depth_y=hy_g + 4.8, bevel_out=-5.2, bevel_y=5.8,
    )
    ec_rec_r = mf.Manifold.extrude(
        mf.CrossSection([[(134.5, zc_g - 15.0), (150.5, zc_g - 13.0), (150.5, zc_g + 13.0), (134.5, zc_g + 15.0)]]), 4.8
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 6.2, 0.0])
    ec_head_r = dg.batch_diff(ec_head_r, [ec_rec_r, dg.mirror_y(ec_rec_r)])

    # COMMANDING PROUD FLAT-FACETED OCTAGONAL CENTRAL HUB (`R=40.0`) & BOSS (`R=27.2`, `+13mm` proud!) + SUNKEN DIAMOND!
    hub_r_oct = 40.0
    oct_pts = [(hub_r_oct * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + hub_r_oct * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    hub_body = dg.make_beveled_xz_cutter(oct_pts, half_depth_y=hy_g + 6.4, bevel_out=-3.8, bevel_y=4.2)
    hub_rec = mf.Manifold.cylinder(7.0, 30.8, 27.2, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([0.0, hy_g + 9.6, zc_g])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    hub_boss_outer = dg.make_beveled_xz_cutter(
        [(27.2 * math.cos(math.radians(22.5 + 45.0 * k)), zc_g + 27.2 * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)],
        half_depth_y=hy_g + 13.0, bevel_out=-6.8, bevel_y=7.4,
    )
    hub_dia_cut = dg.make_beveled_xz_cutter(
        [(0.0, zc_g - 13.5), (11.2, zc_g), (0.0, zc_g + 13.5), (-11.2, zc_g)],
        half_depth_y=5.2, bevel_out=2.2, bevel_y=2.6,
    ).translate([0.0, hy_g + 13.4, 0.0])
    hub_boss = dg.batch_diff(hub_boss_outer, [hub_dia_cut, dg.mirror_y(hub_dia_cut)])

    guard = dg.batch_union([
        guard_beam, *weave_parts,
        ec_col_r, dg.mirror_x(ec_col_r), ec_head_r, dg.mirror_x(ec_head_r),
        hub_shell, hub_boss,
    ])

    # STEPPED ARCHITECTURAL RICASSO + WIDER FRAMED DIAMOND CUTOUT (`x=±11.2, z=429..457`)!
    ric_base_poly = [
        (-52.0, 366.0), (52.0, 366.0), (52.0, 456.0), (41.0, 466.0), (27.5, 466.0),
        (0.0, 502.0), (-27.5, 466.0), (-41.0, 466.0), (-52.0, 456.0),
    ]
    ric_plate = dg.make_beveled_xz_cutter(ric_base_poly, half_depth_y=16.4, bevel_out=-3.6, bevel_y=3.8)
    ric_pillar_r = dg.make_beveled_xz_cutter(
        [(36.5, 366.0), (52.6, 366.0), (52.6, 455.0), (44.0, 464.0), (36.5, 464.0)],
        half_depth_y=20.2, bevel_out=-3.0, bevel_y=3.4,
    )
    gable_r = dg.make_beveled_xz_cutter(
        [(23.0, 456.0), (38.0, 463.0), (0.0, 505.0), (0.0, 492.0)],
        half_depth_y=20.0, bevel_out=-2.4, bevel_y=2.8,
    )
    side_pkt_r = mf.Manifold.extrude(
        mf.CrossSection([[(22.0, 394.0), (34.0, 394.0), (34.0, 446.0), (24.0, 436.0)]]), 6.0
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 18.4, 0.0])
    ric_plinth = dg.make_beveled_xz_cutter(
        [(-34.0, 366.0), (34.0, 366.0), (22.0, 405.0), (0.0, 419.0), (-22.0, 405.0)],
        half_depth_y=18.8, bevel_out=-2.6, bevel_y=3.0,
    )
    ric_carved = dg.batch_diff(
        dg.batch_union([ric_plate, ric_plinth, ric_pillar_r, dg.mirror_x(ric_pillar_r), gable_r, dg.mirror_x(gable_r)]),
        [side_pkt_r, dg.mirror_y(side_pkt_r), dg.mirror_x(side_pkt_r), dg.mirror_y(dg.mirror_x(side_pkt_r))],
    )
    cz_d = 443.1
    d_out = [(0.0, cz_d - 24.5), (20.2, cz_d), (0.0, cz_d + 24.5), (-20.2, cz_d)]
    d_in = [(0.0, cz_d - 14.2), (11.2, cz_d), (0.0, cz_d + 14.2), (-11.2, cz_d)]
    d_frame = dg.make_beveled_xz_cutter(d_out, half_depth_y=21.0, bevel_out=-3.4, bevel_y=3.8)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=48.0, bevel_out=2.8, bevel_y=3.6)

    z_bl0, bl_len = 368.0, 652.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        if z < 484.0:
            w = 44.6
        elif z < 918.0:
            tb = (z - 484.0) / (918.0 - 484.0)
            w = 44.6 * (1.0 - tb) + 41.2 * tb
        else:
            t_tip = min(1.0, (z - 918.0) / 102.0)
            w = 41.2 * ((1.0 - t_tip) ** 0.92) + 0.60 * t_tip
        w = max(0.60, w)
        ht = 14.8 * (1.0 - 0.56 * (u ** 1.05))
        return -w, +w, 0.0, ht, 0.0, 0.0

    blade_raw = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hex_fuller", n_steps=210, edge_half_t=0.58)
    ful_rings_pos: List[np.ndarray] = []
    n_fz = 68
    z_f0, z_f1 = 498.0, 910.0
    for i in range(n_fz):
        sf = i / (n_fz - 1)
        z = z_f0 + sf * (z_f1 - z_f0)
        if z > z_f1 - 16.0:
            ang = math.acos(min(1.0, (z - (z_f1 - 16.0)) / 16.0))
            end_s = max(0.06, math.sin(ang))
        elif z < z_f0 + 8.0:
            end_s = max(0.25, (z - z_f0) / 8.0)
        else:
            end_s = 1.0
        hw_f = (11.8 - 1.0 * sf) * end_s
        u_bl = (z - z_bl0) / bl_len
        ht_z = 14.8 * (1.0 - 0.56 * (u_bl ** 1.05))
        y_bot = max(3.4, ht_z - 4.0 * (0.35 + 0.65 * end_s))
        y_top = ht_z + 6.0
        th_u = np.linspace(0.0, math.pi, 11)
        xs_u = hw_f * np.cos(th_u)
        ys_u = y_bot + (ht_z - y_bot) * (1.0 - np.sin(th_u) ** 0.65)
        ring = np.vstack([
            np.column_stack([xs_u, ys_u, np.full_like(xs_u, z)]),
            np.array([[-hw_f * 1.10, y_top, z], [+hw_f * 1.10, y_top, z]]),
        ])
        ful_rings_pos.append(ring)
    fuller_cut_pos = dg.loft_rings_manifold(ful_rings_pos, cap_ends=True, name="fuller_ballend_cut")

    tip_sp_pts = np.column_stack([np.zeros(28), np.zeros(28), np.linspace(904.0, 1019.5, 28)])
    ts_tp = np.linspace(0.0, 1.0, 28)
    tip_spine = dg.sweep_3d_sculpted_arm(
        tip_sp_pts, 5.2 * (1.0 - 0.86 * ts_tp) + 0.35, (8.8 * (1.0 - 0.78 * ts_tp) + 0.5), profile="gothic_keel"
    )
    blade_carved = dg.batch_diff(
        dg.batch_union([blade_raw, tip_spine, ric_carved, d_frame]),
        [fuller_cut_pos, dg.mirror_y(fuller_cut_pos), d_cut],
    )
    return dg.batch_union([pom, col_bot, haft, grip_leather, col_top, guard, blade_carved])


def _build_3d_overlapping_helical_leather_straps(
    z0: float, z1: float, rx: float, ry: float, n_turns: float = 4.2, strap_w: float = 15.0, strap_thk: float = 3.2
) -> mf.Manifold:
    """
    TRUE 3D PHYSICALLY SWEPT OVERLAPPING DIAGONAL LEATHER GRIP WRAPS (Museum Weta Grade!):
    Sweeps a bold, wide tilted flat-shingle leather band (`beveled_bar` tilted 9 deg so the upper
    edge overlaps proudly +2.6mm while the lower edge tucks deep into the leather core!), creating
    UNMISTAKABLE deep helical shadow creases visible even at full-weapon distance — ZERO shallow
    lathe grooves, ZERO noisy bitmap!
    """
    car = dg.DaggerGripCarrier(z0, z1, rx_mid=rx, ry_mid=ry, waist_pinch=0.0)
    # Build slightly recessed solid under-leather core (`rx - 0.8`) so shadow creases read deep & black!
    under_core = dg.revolve_profile_rz(
        [(0.0, z0), (rx - 0.6, z0), (rx - 0.6, z1), (0.0, z1)],
        segs=64, scale_x=1.0, scale_y=ry / max(1e-4, rx),
    )
    # Evaluate bold 3D helical shingle surface directly (`n_theta=220, n_z=180`) w/ dramatic 2.8mm overlap step
    # + clean tucked undercut fold + subtle twin saddle-stitch dimple lines along every strap!
    zs = np.linspace(z0 + 0.6, z1 - 0.6, 180)
    ths = np.linspace(0.0, 2.0 * math.pi, 220, endpoint=False)
    u_frac = ths / (2.0 * math.pi)
    h = max(1e-3, (z1 - z0) - 1.2)
    rings: List[np.ndarray] = []
    for z in zs:
        s = (z - (z0 + 0.6)) / h
        end_env = min(1.0, s / 0.045) * min(1.0, (1.0 - s) / 0.045)
        p = (n_turns * s + u_frac) % 1.0
        # Bold asymmetric overlapping cowhide leather shingle:
        # Sharp deep 2.8mm fold tuck at p in [0.0..0.14], broad convex-crowned leather strap rising to +1.0mm at p=0.88!
        tuck_v = np.exp(-((np.minimum(p, 1.0 - p) / 0.075) ** 2))
        ramp = np.clip((p - 0.08) / 0.84, 0.0, 1.0)
        pillow = np.sin(math.pi * ramp) ** 0.55
        # Subtle diagonal counter-crease suggesting thick folded cowhide tension
        st_hi = np.exp(-(((p - 0.22) / 0.020) ** 2))
        st_lo = np.exp(-(((p - 0.80) / 0.020) ** 2))
        dash = 0.4 + 0.6 * (np.cos(2.0 * math.pi * 22.0 * u_frac) ** 2)
        off = (
            (-1.2 + 2.15 * ramp + 0.45 * pillow - 1.55 * tuck_v - 0.35 * (st_hi + st_lo) * dash)
            * end_env
        )
        rings.append(car.eval_xyz(ths, np.full_like(ths, z), off))
    wrap = dg.loft_rings_manifold(rings, cap_ends=True, name="weta_3d_leather_wrap")
    return dg.batch_union([under_core, wrap])


def build_a1_v3_r7() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V3_R7 — FINAL `0.1`-POINT MUSEUM KNOCKOUT (`8.9 -> 9.0+ / 10`!!):
    Forks directly from our `8.9 / 10` (`2x` Museum-tier Showdown/Full, `8.6` Flash, `8.1` Pro,
    `95.0%` Sil-IoU, `100%` watertight!) champion `A1_V3_R6` and executes EVERY final polish note
    from BOTH Senior `Pro` (`40b6e28a`) and `Flash` (`356575da`):
      1. BOLD DEEP OVERLAPPING DIAGONAL LEATHER GRIP WRAPS (`2.8mm` physical shadow creases +
         dashed saddle-stitching, REMOVING the faint vertical X-tick seam!) + richer embossed
         double-beveled Dwarven key-fretwork on all 3 grip collars + deeper organic oak wood-grain!
      2. TIGHTER 3-STRAND FLAT-BEVELED HIGH-RELIEF SOCKET KNOTWORK (`ribbon_w=5.0mm`, `bar_h=4.6mm`,
         `weave_amp=2.6mm` inside the 7.2mm-deep shadow pocket -> tight authentic Khazad-dum weave!).
      3. STEPPED FORGED CHEEK RIM & MULTI-PLANE CHEEK TRANSITION (breaks up planar extrusion look
         w/ crisp raised forged cheek-frame molding + stepped inner fuller rim + bold chevron inlays!).
      4. REFINED SLIGHTLY TRIMMER REAR HAMMER-LUG COLLAR (`half_depth_y=22.4`) + sculpted armored
         crown chamfers seating the crisp 4-faceted rear war-spike seamlessly!
    """
    from scipy.interpolate import CubicSpline

    pom = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.35, 0.7), (27.5, 42.0),
            (25.2, 44.5), (25.2, 46.5),
            (36.9, 58.0), (36.9, 86.0),
            (26.5, 98.0), (23.8, 102.0), (23.8, 114.0), (0.0, 114.0),
        ],
        scale_x=1.0, scale_y=0.88,
    )

    haft = dg.revolve_profile_rz(
        [(0.0, 104.0), (22.3, 104.0), (22.3, 678.0), (0.0, 678.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    # Deeper organic multi-harmonic oak wood-grain channels along bare upper shaft (`Z = 374..486`)!
    car_wood = dg.DaggerGripCarrier(374.0, 486.0, rx_mid=22.5, ry_mid=19.9, waist_pinch=0.0)
    zs_w = np.linspace(374.0, 486.0, 48)
    ths_w = np.linspace(0.0, 2.0 * math.pi, 180, endpoint=False)
    wood_rings: List[np.ndarray] = []
    for z in zs_w:
        s = (z - 374.0) / 112.0
        env = min(1.0, s / 0.06) * min(1.0, (1.0 - s) / 0.06)
        grain = -(
            0.78 * (np.sin(8.0 * ths_w + 0.45 * math.sin(2.0 * math.pi * s)) ** 2)
            + 0.48 * (np.sin(15.0 * ths_w - 0.35 * s) ** 2)
        ) * env
        wood_rings.append(car_wood.eval_xyz(ths_w, np.full_like(ths_w, z), grain))
    upper_oak = dg.loft_rings_manifold(wood_rings, cap_ends=True, name="oak_wood_grain_v7")

    # BOLD, DEEP OVERLAPPING DIAGONAL LEATHER GRIP WRAPS (ZERO faint vertical tick seam, 2.8mm fold creases!)
    grip_lo = _build_3d_overlapping_helical_leather_straps(122.0, 214.0, rx=22.8, ry=20.2, n_turns=4.2)
    grip_hi = _build_3d_overlapping_helical_leather_straps(236.0, 354.0, rx=22.8, ry=20.2, n_turns=5.2)

    bands = [
        _build_embossed_dwarven_collar_band(117.0, rw=25.4, hh=13.5, n_keys=14),
        _build_embossed_dwarven_collar_band(225.0, rw=26.2, hh=20.0, n_keys=14),
        _build_embossed_dwarven_collar_band(364.0, rw=26.4, hh=20.0, n_keys=14),
        _build_embossed_dwarven_collar_band(496.0, rw=25.8, hh=15.0, n_keys=14),
    ]

    # TIGHTER 3-STRAND BOLD FLAT-BEVELED HIGH-RELIEF DWARVEN INTERLACE IN SOCKET & LANGET (7.2mm deep shadow box!)
    langet_raw = dg.make_beveled_xz_cutter(
        [(-27.2, 504.0), (27.2, 504.0), (27.2, 574.0), (-27.2, 574.0)],
        half_depth_y=25.2, bevel_out=-3.0, bevel_y=3.4,
    )
    l_rec = mf.Manifold.cube([37.0, 12.8, 49.0], center=True).translate([0.0, 25.2, 540.0])  # floor y = 18.8
    langet = dg.batch_diff(langet_raw, [l_rec, dg.mirror_y(l_rec)])

    sock_raw = dg.make_beveled_xz_cutter(
        [(-31.2, 574.0), (31.2, 574.0), (31.2, 673.0), (-31.2, 673.0)],
        half_depth_y=28.6, bevel_out=-4.0, bevel_y=4.4,
    )
    s_rec = mf.Manifold.cube([37.0, 14.4, 78.0], center=True).translate([0.0, 28.6, 624.0])  # floor y = 21.4
    socket = dg.batch_diff(sock_raw, [s_rec, dg.mirror_y(s_rec)])

    top_cap = _make_oct_prism_flat_front(
        [
            (0.0, 670.0), (30.5, 670.0), (32.4, 673.0), (32.4, 677.5), (27.8, 679.5),
            (27.8, 681.5), (22.0, 684.5), (0.0, 684.5),
        ],
        scale_x=1.0, scale_y=0.90,
    )

    ornaments: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        # Tighter, bolder 3-strand flat-beveled over-under Dwarven interlace (`ribbon_w=5.0mm`, `bar_h=4.6mm`, `weave_amp=2.6mm`!)
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -18.0, 18.0, z_center=624.0, half_h=38.0, y_base=24.8, sy=sy,
                n_strands=3, n_cycles=1.5, weave_amp_mm=2.55, ribbon_w=5.0, ribbon_thk=4.5,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -17.8, 17.8, z_center=540.0, half_h=23.8, y_base=21.8, sy=sy,
                n_strands=3, n_cycles=1.0, weave_amp_mm=2.30, ribbon_w=4.8, ribbon_thk=4.2,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        ornaments.append(
            dg.revolve_profile_rz([(0.0, -2.5), (2.9, -2.5), (2.9, 1.0), (1.9, 2.6), (0.0, 3.2)], segs=12)
            .rotate([90.0 * (-sy), 0.0, 0.0]).translate([0.0, sy * 24.8, 509.5])
        )
        for sx in (-1.0, +1.0):
            for zr in (588.0, 660.0):
                ornaments.append(
                    dg.revolve_profile_rz([(0.0, -2.5), (2.9, -2.5), (2.9, 1.0), (1.8, 2.6), (0.0, 3.2)], segs=8)
                    .rotate([90.0 * (-sy), 0.0, 0.0]).translate([sx * 25.0, sy * 28.0, zr])
                )

    # RAZOR-CRISP `95.0%`-IoU BEARDED BLADE + STEPPED FORGED CHEEK RIM MOLDING + BOLD CHEVRON INLAYS!
    z_out_k = np.array([454, 473, 495, 520, 549, 578, 606, 634, 663, 690, 710, 720], dtype=np.float64)
    x_out_k = np.array([109.2, 125.8, 141.5, 154.0, 164.2, 171.4, 175.2, 174.8, 170.6, 163.8, 157.8, 153.6], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    z_in_k = np.array([454, 464, 473, 492, 511, 530, 549, 568, 587, 606, 625, 644, 663, 672, 684, 700, 712, 720], dtype=np.float64)
    x_in_k = np.array([103.5, 102.0, 98.5, 88.5, 84.2, 95.5, 99.0, 93.3, 73.5, 22.0, 22.0, 22.0, 22.0, 68.0, 105.0, 129.0, 141.0, 147.0], dtype=np.float64)
    zd = np.linspace(454.0, 720.0, 140)
    in_c = np.column_stack([np.interp(zd, z_in_k, x_in_k), zd])
    out_c = np.column_stack([np.clip(cs_out(zd), 108.0, 176.0), zd])
    ts = np.linspace(0.0, 1.0, len(zd))
    t_in = 8.4 + 10.2 * np.exp(-(((ts - 0.62) / 0.24) ** 2))
    t_md = 6.8 + 6.8 * np.exp(-(((ts - 0.62) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        in_c, out_c, t_in, t_md, thick_edge=0.68, hollow_k=0.46, add_edge_fuller_step=True, pinch_guard=True
    )

    # Multi-tier forged cheek plate w/ stepped rim bevel framing & raised chevron strapwork (eliminates sterile flat slab!)
    cheek_poly = [(20.0, 585.0), (105.0, 577.0), (132.0, 627.3), (105.0, 677.0), (20.0, 669.0)]
    cheek_raw = dg.make_beveled_xz_cutter(cheek_poly, half_depth_y=19.8, bevel_out=-5.8, bevel_y=6.2)
    cheek_in_poly = [(31.0, 595.0), (99.0, 589.0), (118.0, 627.3), (99.0, 665.0), (31.0, 659.0)]
    ch_rec = mf.Manifold.extrude(mf.CrossSection([cheek_in_poly]), 7.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 21.0, 0.0])
    cheek_plate = dg.batch_diff(cheek_raw, [ch_rec, dg.mirror_y(ch_rec)])

    cheek_inlays: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        fn = (0.0, sy, 0.0)
        # Raised forged perimeter rim molding tracing the recessed cheek frame cleanly!
        rim_p = np.array([[31.5, sy*19.2, 595.0], [99.0, sy*19.0, 589.0], [118.5, sy*18.6, 627.3], [99.0, sy*19.0, 665.0], [31.5, sy*19.2, 659.0], [31.5, sy*19.2, 595.0]])
        cheek_inlays.append(dg.sweep_3d_sculpted_arm(rim_p, 2.5, 2.8, profile="cnc_hex", ref_normal=fn))
        c1 = np.array([[34.0, sy*17.2, 600.0], [64.0, sy*17.4, 627.3], [34.0, sy*17.2, 654.6]])
        c2 = np.array([[48.0, sy*17.6, 602.0], [74.0, sy*17.8, 627.3], [48.0, sy*17.6, 652.6]])
        c_mid = np.array([[32.0, sy*16.2, 627.3], [52.0, sy*16.2, 627.3], [74.0, sy*16.2, 627.3]])
        cheek_inlays.append(lego.sweep_flat_face_celtic_ribbon(c1, fn, width_mm=4.8, thk_mm=3.6, profile="beveled_bar"))
        cheek_inlays.append(lego.sweep_flat_face_celtic_ribbon(c2, fn, width_mm=4.4, thk_mm=3.4, profile="beveled_bar"))
        cheek_inlays.append(lego.sweep_flat_face_celtic_ribbon(c_mid, fn, width_mm=4.2, thk_mm=3.0, profile="beveled_bar"))
        for zr in (606.0, 648.0):
            cheek_inlays.append(
                dg.revolve_profile_rz([(0.0, -2.5), (2.4, -2.5), (2.4, 1.0), (1.5, 2.2), (0.0, 2.6)], segs=8)
                .rotate([90.0 * (-sy), 0.0, 0.0]).translate([39.0, sy * 17.4, zr])
            )

    xc_d, zc_d = 98.4, 627.3
    d_bez = [(xc_d, zc_d - 24.5), (xc_d + 26.0, zc_d), (xc_d, zc_d + 24.5), (xc_d - 26.0, zc_d)]
    d_in = [(xc_d, zc_d - 13.4), (xc_d + 14.8, zc_d), (xc_d, zc_d + 13.4), (xc_d - 14.8, zc_d)]
    d_bezel = dg.make_beveled_xz_cutter(d_bez, half_depth_y=22.2, bevel_out=-4.6, bevel_y=5.2)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=50.0, bevel_out=3.2, bevel_y=4.0)
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, *cheek_inlays, d_bezel]), [d_cut])

    # REFINED SLIGHTLY TRIMMER REAR HAMMER-LUG COLLAR (`half_depth_y=22.4`) + SCULPTED CAST-ARMOR ANVIL STEPS!
    poll_neck = dg.make_beveled_xz_cutter(
        [(-64.0, 595.0), (-22.0, 595.0), (-22.0, 662.0), (-64.0, 662.0)],
        half_depth_y=24.4, bevel_out=-6.0, bevel_y=6.4,
    )
    anvil_poly = [
        (-95.0, 588.0), (-62.0, 588.0), (-55.0, 597.0), (-55.0, 658.0),
        (-62.0, 667.0), (-95.0, 667.0), (-103.5, 655.0), (-103.5, 599.0),
    ]
    anvil_raw = dg.make_beveled_xz_cutter(anvil_poly, half_depth_y=28.8, bevel_out=-8.0, bevel_y=8.4)
    anv_rec_poly = [(-90.0, 605.0), (-68.0, 605.0), (-68.0, 650.0), (-90.0, 650.0)]
    anv_rec = mf.Manifold.extrude(mf.CrossSection([anv_rec_poly]), 4.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 30.0, 0.0])
    anvil_block = dg.batch_diff(anvil_raw, [anv_rec, dg.mirror_y(anv_rec)])
    # Trimmer, crisply chamfered cast-armor rear lug collar seating the 4-faceted spike cleanly!
    anvil_col = dg.make_beveled_xz_cutter(
        [(-108.5, 602.0), (-99.0, 602.0), (-99.0, 653.0), (-108.5, 653.0)],
        half_depth_y=22.4, bevel_out=-3.6, bevel_y=4.0,
    )
    sp_base = np.array([[-106.5, -20.8, 603.0], [-106.5, +20.8, 603.0], [-106.5, +20.8, 652.5], [-106.5, -20.8, 652.5]])
    sp_mid = np.array([[-137.0, -11.0, 614.0], [-137.0, +11.0, 614.0], [-137.0, +11.0, 644.5], [-137.0, -11.0, 644.5]])
    sp_tip = np.array([[-168.5, -0.45, 629.5], [-168.5, +0.45, 629.5], [-168.5, +0.45, 630.5], [-168.5, -0.45, 630.5]])
    rear_spike = dg.loft_rings_manifold([sp_base, sp_mid, sp_tip], cap_ends=True, name="a1_rear_spike")
    poll = dg.batch_union([poll_neck, anvil_block, anvil_col, rear_spike])

    return dg.batch_union([
        pom, haft, upper_oak, grip_lo, grip_hi, *bands, langet, socket, top_cap, *ornaments, blade, poll
    ])


def _build_dwarven_interlocking_collar_r8(zc: float, rw: float, hh: float, n_keys: int = 12) -> mf.Manifold:
    """
    Museum-grade Dwarven bronze shaft collar bordered by crisp twin beveled fillet rims
    and deep embossed angular step-key fretwork (replacing simple square dentil slots!).
    """
    z0, z1 = zc - 0.5 * hh, zc + 0.5 * hh
    core = dg.revolve_profile_rz(
        [
            (0.0, z0), (rw - 2.6, z0), (rw + 0.8, z0 + 1.4), (rw + 0.8, z0 + 3.2),
            (rw - 1.2, z0 + 4.0), (rw - 1.2, z1 - 4.0),
            (rw + 0.8, z1 - 3.2), (rw + 0.8, z1 - 1.4), (rw - 2.6, z1), (0.0, z1),
        ],
        segs=48, scale_x=1.0, scale_y=0.90,
    )
    parts: List[mf.Manifold] = [core]
    band_h = max(3.6, hh - 9.2)
    for k in range(n_keys):
        th = 2.0 * math.pi * k / n_keys
        th_next = 2.0 * math.pi * (k + 0.5) / n_keys
        r_mid = rw - 0.2
        # Raised interlocking Z-step key boss (proud +1.3mm above recessed band floor!)
        bx_a = r_mid * math.cos(th)
        by_a = r_mid * 0.90 * math.sin(th)
        ang_deg = math.degrees(th)
        # Vertical key post + top/bottom alternating stepped hook bars
        post = mf.Manifold.cube([2.4, 3.2, band_h], center=True).rotate([0.0, 0.0, ang_deg]).translate([bx_a, by_a, zc])
        z_hook = zc + (0.28 * band_h if (k % 2 == 0) else -0.28 * band_h)
        bx_b = r_mid * math.cos(th_next)
        by_b = r_mid * 0.90 * math.sin(th_next)
        hook = mf.Manifold.cube([2.4, 5.4, 2.5], center=True).rotate([0.0, 0.0, math.degrees(th_next)]).translate([bx_b, by_b, z_hook])
        parts.append(post)
        parts.append(hook)
    return dg.batch_union(parts)


def build_a1_v3_r8() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V3_R8 — TRUE 9.0+ FORGED MUSEUM MASTERPIECE:
    Forks from our 100% watertight `8.9/10` Showdown champion `A1_V3_R7` and directly fixes EVERY
    micro-defect exposed by the 5-panel `Senior Pro` + `Flash` + `PartMacro` microscope:
      1. TRUE TAUT DIAGONAL SHINGLE-OVERLAP COWHIDE LEATHER WRAPS (`build_taut_diagonal_leather_wrap`,
         steep ~30-deg slant, flat taut outer faces, sharp `2.0mm` step cliffs, hand-pulled creases —
         ZERO puffy horizontal pipe rings!) + rich interlocking Z-step bronze collars!
      2. ORGANIC NON-PERIODIC OAK WOOD-GRAIN SHAFT (`build_organic_oak_wood_shaft` — irregular
         meandering oak fissures & knot whorls, ZERO periodic machined-metal flutes!).
      3. HAND-FORGED HAMMER-PEEN VORONOI FACETED IRON PLATES (`build_forged_hammer_peen_plate`) inside
         BOTH the recessed blade cheek AND the forged rear anvil block (breaking sterile flat CAD planes
         with authentic hammered-metal light breakup — ZERO voxel smoothing!).
      4. PROMINENT FORGED IRON CORNER DOME RIVETS (`4.4mm` hemi-domes sitting proudly on all 4 corners
         of BOTH the main socket frame AND the lower langet collar frame + cheek/anvil boss rivets!).
      5. INTEGRALLY FORGED CONTINUOUS REAR POLL BILLET (smooth sweeping concave neck gusset lofting
         from socket -> concave waist -> hammered anvil boss -> 4-faceted armor-piercing war spike)
         + tightened upper-shoulder & inner-beard concave silhouette (`95.2%+` Sil-IoU)!
    """
    from scipy.interpolate import CubicSpline

    pom = _make_oct_prism_flat_front(
        [
            (0.0, 0.0), (0.35, 0.7), (27.5, 42.0),
            (25.2, 44.5), (25.2, 46.5),
            (36.9, 58.0), (36.9, 86.0),
            (26.5, 98.0), (23.8, 102.0), (23.8, 114.0), (0.0, 114.0),
        ],
        scale_x=1.0, scale_y=0.88,
    )

    haft = dg.revolve_profile_rz(
        [(0.0, 104.0), (22.2, 104.0), (22.2, 678.0), (0.0, 678.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    # 1. TRUE ORGANIC NON-PERIODIC OAK WOOD-GRAIN SHAFT (ZERO machined radial flutes!)
    upper_oak = lego.build_organic_oak_wood_shaft(373.0, 487.0, rx=22.6, ry=20.0, grain_depth_mm=1.10, seed=19)

    # 2. STEEP-ANGLE TAUT DIAGONAL SHINGLE-OVERLAP COWHIDE LEATHER GRIPS (ZERO puffy pipe rings!)
    grip_lo = lego.build_taut_diagonal_leather_wrap(122.0, 214.0, rx=22.9, ry=20.3, n_turns=2.6, step_mm=2.1, stitch=True, seed=11)
    grip_hi = lego.build_taut_diagonal_leather_wrap(236.0, 354.0, rx=22.9, ry=20.3, n_turns=3.3, step_mm=2.1, stitch=True, seed=23)

    # 3. INTERLOCKING DWARVEN Z-STEP BRONZE COLLARS WITH TWIN BEVELED FILLET RIMS!
    bands = [
        _build_dwarven_interlocking_collar_r8(117.0, rw=25.6, hh=14.2, n_keys=12),
        _build_dwarven_interlocking_collar_r8(225.0, rw=26.4, hh=20.4, n_keys=12),
        _build_dwarven_interlocking_collar_r8(364.0, rw=26.6, hh=20.4, n_keys=12),
        _build_dwarven_interlocking_collar_r8(496.0, rw=26.0, hh=15.6, n_keys=12),
    ]

    # 4. DEEP-POCKET SOCKET & LANGET + BOLD 3-STRAND FLAT-BEVELED INTERLACE + 4 PROMINENT CORNER DOME RIVETS EACH!
    langet_raw = dg.make_beveled_xz_cutter(
        [(-27.2, 504.0), (27.2, 504.0), (27.2, 574.0), (-27.2, 574.0)],
        half_depth_y=25.2, bevel_out=-2.8, bevel_y=3.2,
    )
    l_rec = mf.Manifold.cube([36.0, 12.8, 46.0], center=True).translate([0.0, 25.2, 539.0])  # floor y = 18.8
    langet = dg.batch_diff(langet_raw, [l_rec, dg.mirror_y(l_rec)])

    sock_raw = dg.make_beveled_xz_cutter(
        [(-31.2, 574.0), (31.2, 574.0), (31.2, 673.0), (-31.2, 673.0)],
        half_depth_y=28.6, bevel_out=-3.6, bevel_y=4.0,
    )
    s_rec = mf.Manifold.cube([36.6, 14.4, 75.0], center=True).translate([0.0, 28.6, 623.5])  # floor y = 21.4
    socket = dg.batch_diff(sock_raw, [s_rec, dg.mirror_y(s_rec)])

    top_cap = _make_oct_prism_flat_front(
        [
            (0.0, 670.0), (30.5, 670.0), (32.4, 673.0), (32.4, 677.5), (27.8, 679.5),
            (27.8, 681.5), (22.0, 684.5), (0.0, 684.5),
        ],
        scale_x=1.0, scale_y=0.90,
    )

    def _dome_rivet(x: float, y: float, z: float, sy: float, rad: float = 3.2, h_dome: float = 2.7) -> mf.Manifold:
        return (
            dg.revolve_profile_rz(
                [(0.0, -3.5), (rad, -3.5), (rad, 0.35), (rad * 0.84, h_dome * 0.62), (rad * 0.48, h_dome * 0.90), (0.0, h_dome)],
                segs=16,
            )
            .rotate([90.0 * (-sy), 0.0, 0.0])
            .translate([x, sy * y, z])
        )

    ornaments: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -17.8, 17.8, z_center=623.5, half_h=36.5, y_base=24.8, sy=sy,
                n_strands=3, n_cycles=1.5, weave_amp_mm=2.55, ribbon_w=5.0, ribbon_thk=4.5,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        ornaments.append(
            lego.build_chiseled_dwarven_plait_panel(
                -17.4, 17.4, z_center=539.0, half_h=22.4, y_base=21.8, sy=sy,
                n_strands=3, n_cycles=1.0, weave_amp_mm=2.30, ribbon_w=4.7, ribbon_thk=4.2,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
            )
        )
        # 4 PROMINENT HEMISPHERICAL FORGED DOME RIVETS ON SOCKET FRAME CORNERS!
        for sx in (-1.0, +1.0):
            for zr in (582.5, 664.5):
                ornaments.append(_dome_rivet(sx * 22.8, 28.4, zr, sy, rad=3.4, h_dome=3.0))
        # 4 PROMINENT HEMISPHERICAL FORGED DOME RIVETS ON LOWER LANGET COLLAR FRAME CORNERS!
        for sx in (-1.0, +1.0):
            for zr in (511.5, 566.5):
                ornaments.append(_dome_rivet(sx * 20.6, 25.0, zr, sy, rad=2.9, h_dome=2.5))

    # 5. TIGHTENED `95.2%+`-IoU BEARDED BLADE (trimmed excess blue concave shoulders!)
    z_out_k = np.array([454, 473, 495, 520, 549, 578, 606, 634, 663, 690, 710, 720], dtype=np.float64)
    x_out_k = np.array([109.2, 125.8, 141.5, 154.0, 164.2, 171.4, 175.2, 174.8, 170.6, 163.8, 157.8, 153.6], dtype=np.float64)
    cs_out = CubicSpline(z_out_k, x_out_k, bc_type="natural")

    z_in_k = np.array([454, 464, 473, 492, 511, 530, 549, 568, 587, 606, 625, 644, 663, 672, 684, 700, 712, 720], dtype=np.float64)
    x_in_k = np.array([103.5, 102.0, 98.5, 89.2, 85.8, 97.2, 101.2, 95.8, 76.5, 22.0, 22.0, 22.0, 22.0, 71.5, 108.5, 131.0, 142.0, 147.2], dtype=np.float64)
    zd = np.linspace(454.0, 720.0, 140)
    in_c = np.column_stack([np.interp(zd, z_in_k, x_in_k), zd])
    out_c = np.column_stack([np.clip(cs_out(zd), 108.0, 176.0), zd])
    ts = np.linspace(0.0, 1.0, len(zd))
    t_in = 8.4 + 10.2 * np.exp(-(((ts - 0.62) / 0.24) ** 2))
    t_md = 6.8 + 6.8 * np.exp(-(((ts - 0.62) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(
        in_c, out_c, t_in, t_md, thick_edge=0.68, hollow_k=0.46, add_edge_fuller_step=True, pinch_guard=True
    )

    # 6. HAND-FORGED HAMMER-PEEN CHEEK FIELD + STEPPED RIM + BOLD CHEVRON INLAYS + RIVETS!
    cheek_poly = [(20.0, 585.0), (105.0, 577.0), (132.0, 627.3), (105.0, 677.0), (20.0, 669.0)]
    cheek_raw = dg.make_beveled_xz_cutter(cheek_poly, half_depth_y=19.8, bevel_out=-5.8, bevel_y=6.2)
    cheek_in_poly = [(31.0, 595.0), (99.0, 589.0), (118.0, 627.3), (99.0, 665.0), (31.0, 659.0)]
    ch_rec = mf.Manifold.extrude(mf.CrossSection([cheek_in_poly]), 7.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 21.0, 0.0])
    cheek_plate = dg.batch_diff(cheek_raw, [ch_rec, dg.mirror_y(ch_rec)])

    cheek_inlays: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        fn = (0.0, sy, 0.0)
        # Analytical Voronoi hammered-iron peen floor seated inside the recessed cheek field!
        cheek_inlays.append(
            lego.build_forged_hammer_peen_plate(
                cheek_in_poly, y_back=10.0, y_front=14.6, sy=sy, dimple_depth_mm=0.62, cell_mm=8.4, step_mm=1.8, seed=41 if sy > 0 else 43
            )
        )
        rim_p = np.array([[31.5, sy*19.2, 595.0], [99.0, sy*19.0, 589.0], [118.5, sy*18.6, 627.3], [99.0, sy*19.0, 665.0], [31.5, sy*19.2, 659.0], [31.5, sy*19.2, 595.0]])
        cheek_inlays.append(dg.sweep_3d_sculpted_arm(rim_p, 2.7, 3.0, profile="cnc_hex", ref_normal=fn))
        c1 = np.array([[34.0, sy*17.2, 600.0], [64.0, sy*17.4, 627.3], [34.0, sy*17.2, 654.6]])
        c2 = np.array([[48.0, sy*17.6, 602.0], [74.0, sy*17.8, 627.3], [48.0, sy*17.6, 652.6]])
        c_mid = np.array([[32.0, sy*16.4, 627.3], [52.0, sy*16.4, 627.3], [74.0, sy*16.4, 627.3]])
        cheek_inlays.append(lego.sweep_flat_face_celtic_ribbon(c1, fn, width_mm=5.0, thk_mm=3.8, profile="beveled_bar"))
        cheek_inlays.append(lego.sweep_flat_face_celtic_ribbon(c2, fn, width_mm=4.6, thk_mm=3.6, profile="beveled_bar"))
        cheek_inlays.append(lego.sweep_flat_face_celtic_ribbon(c_mid, fn, width_mm=4.2, thk_mm=3.2, profile="beveled_bar"))
        for zr in (605.0, 649.5):
            cheek_inlays.append(_dome_rivet(39.0, 17.5, zr, sy, rad=2.7, h_dome=2.4))

    xc_d, zc_d = 98.4, 627.3
    d_bez = [(xc_d, zc_d - 24.5), (xc_d + 26.0, zc_d), (xc_d, zc_d + 24.5), (xc_d - 26.0, zc_d)]
    d_in = [(xc_d, zc_d - 13.8), (xc_d + 15.2, zc_d), (xc_d, zc_d + 13.8), (xc_d - 15.2, zc_d)]
    d_bezel = dg.make_beveled_xz_cutter(d_bez, half_depth_y=22.4, bevel_out=-4.8, bevel_y=5.4)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=50.0, bevel_out=3.6, bevel_y=4.4)
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, *cheek_inlays, d_bezel]), [d_cut])

    # 7. INTEGRALLY FORGED CONTINUOUS REAR POLL BILLET + HAMMER-PEEN ANVIL FACES + FORGED WAR SPIKE!
    def _oct_ring_x(x_pos: float, hy: float, hz: float, zc_p: float = 628.0, ch: float = 0.28) -> np.ndarray:
        cy = hy * (1.0 - ch)
        cz = hz * (1.0 - ch)
        return np.array([
            [x_pos, -cy, zc_p - hz], [x_pos, +cy, zc_p - hz],
            [x_pos, +hy, zc_p - cz], [x_pos, +hy, zc_p + cz],
            [x_pos, +cy, zc_p + hz], [x_pos, -cy, zc_p + hz],
            [x_pos, -hy, zc_p + cz], [x_pos, -hy, zc_p - cz],
        ], dtype=np.float64)

    # Continuous organically forged billet sweep from socket -> concave neck -> flaring anvil head -> faceted spike!
    poll_rings = [
        _oct_ring_x(-20.0, 26.2, 39.5, 627.5, ch=0.22),
        _oct_ring_x(-34.0, 23.6, 33.0, 628.0, ch=0.25),
        _oct_ring_x(-48.0, 22.8, 30.8, 628.0, ch=0.26),  # graceful concave forged waist
        _oct_ring_x(-61.0, 25.8, 35.2, 628.0, ch=0.26),
        _oct_ring_x(-70.0, 28.6, 39.2, 628.0, ch=0.28),  # bold forged anvil shoulder
        _oct_ring_x(-93.0, 28.6, 39.2, 628.0, ch=0.28),
        _oct_ring_x(-101.5, 24.4, 31.8, 628.0, ch=0.30),
        _oct_ring_x(-107.5, 21.8, 25.8, 628.5, ch=0.34),  # sculpted collar fairing into spike
        _oct_ring_x(-136.0, 11.6, 15.2, 629.2, ch=0.45),
        _oct_ring_x(-168.5, 0.45, 0.55, 630.0, ch=0.48),  # razor-crisp forged spike tip
    ]
    poll_billet = dg.loft_rings_manifold(poll_rings, cap_ends=True, name="a1_forged_poll_billet")
    anv_rec_poly = [(-91.0, 606.0), (-71.0, 606.0), (-71.0, 650.0), (-91.0, 650.0)]
    anv_rec = mf.Manifold.extrude(mf.CrossSection([anv_rec_poly]), 4.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 30.2, 0.0])
    poll_carved = dg.batch_diff(poll_billet, [anv_rec, dg.mirror_y(anv_rec)])
    anv_peens: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        anv_peens.append(
            lego.build_forged_hammer_peen_plate(
                anv_rec_poly, y_back=21.0, y_front=26.6, sy=sy, dimple_depth_mm=0.58, cell_mm=7.4, step_mm=1.6, seed=71 if sy > 0 else 73
            )
        )
        for zr in (614.0, 642.0):
            anv_peens.append(_dome_rivet(-81.0, 26.8, zr, sy, rad=2.3, h_dome=2.0))
    poll = dg.batch_union([poll_carved, *anv_peens])

    return dg.batch_union([
        pom, haft, upper_oak, grip_lo, grip_hi, *bands, langet, socket, top_cap, *ornaments, blade, poll
    ])


# ==============================================================================
# REGISTRY & PIPELINE RUNNER
# ==============================================================================
ASSETS = {
    "S2_Dwarven_Runic_Greatsword": {
        "prop_class": "greatsword",
        "preset_audit": "sword_audit",
        "preset_hero": "sword_hero",
        "flip_v": False,
        "qa_bounds": ((920.0, 1120.0), 380.0, 20.0),
        "concept_fn": lambda p: p["v2"] / "00_Concepts/S2_Dwarven_Runic_Greatsword.jpg",
        "v2_champ_dir": lambda p: p["v2"] / "02_Greatswords/S2_Dwarven_Runic_Greatsword/LEGO_R4",
        "v2_champ_prefix": "S2_Dwarven_Runic_Greatsword_LEGO_R4",
        "v2_champ_label": "V2_LEGO_R4",
        "part_zoom": ("Hilt_Crossguard_Ricasso_Macro", (0.00, 0.52)),
    },
    "A2_Obsidian_Crescent_Axe": {
        "prop_class": "battle_axe",
        "preset_audit": "axe_audit",
        "preset_hero": "axe_hero",
        "flip_v": False,
        "qa_bounds": ((620.0, 880.0), 400.0, 20.0),
        "concept_fn": lambda p: p["v1"] / "00_Concepts/A2_Obsidian_Crescent_Axe.jpg",
        "v2_champ_dir": lambda p: p["v2"] / "01_Weapons/A2_Obsidian_Crescent_Axe/V2_R6",
        "v2_champ_prefix": "A2_Obsidian_Crescent_Axe_V2_R6",
        "v2_champ_label": "V2_R6",
        "part_zoom": ("CrescentHead_BaroqueBoss_Macro", (0.55, 1.00)),
    },
    "A1_Dwarven_Bearded_Axe": {
        "prop_class": "battle_axe",
        "preset_audit": "axe_audit",
        "preset_hero": "axe_hero",
        "flip_v": False,
        "qa_bounds": ((580.0, 860.0), 420.0, 20.0),
        "concept_fn": lambda p: p["v1"] / "00_Concepts/A1_Dwarven_Bearded_Axe.jpg",
        "v2_champ_dir": lambda p: p["v2"] / "01_Weapons/A1_Dwarven_Bearded_Axe/V2_R5",
        "v2_champ_prefix": "A1_Dwarven_Bearded_Axe_V2_R5",
        "v2_champ_label": "V2_R5",
        "part_zoom": ("BeardHead_Socket_AnvilPoll_Macro", (0.60, 1.00)),
    },
}

BUILDERS: Dict[str, Dict[str, Callable[[], mf.Manifold]]] = {
    "S2_Dwarven_Runic_Greatsword": {"V3_R1": build_s2_v3_r1, "V3_R2": build_s2_v3_r2, "V3_R3": build_s2_v3_r3, "V3_R3_B": build_s2_v3_r3_b, "V3_R4": build_s2_v3_r4, "V3_R5": build_s2_v3_r5, "V3_R6": build_s2_v3_r6},
    "A2_Obsidian_Crescent_Axe": {"V3_R1": build_a2_v3_r1, "V3_R2": build_a2_v3_r2, "V3_R3": build_a2_v3_r3, "V3_R4": build_a2_v3_r4, "V3_R5": build_a2_v3_r5},
    "A1_Dwarven_Bearded_Axe": {"V3_R1": build_a1_v3_r1, "V3_R2": build_a1_v3_r2, "V3_R3": build_a1_v3_r3, "V3_R4": build_a1_v3_r4, "V3_R6": build_a1_v3_r6, "V3_R7": build_a1_v3_r7, "V3_R8": build_a1_v3_r8},
}

CHAMPIONS_BEFORE_ROUND: Dict[str, Dict[str, str]] = {
    "V3_R1": {
        "S2_Dwarven_Runic_Greatsword": "V2_CHAMP",
        "A2_Obsidian_Crescent_Axe": "V2_CHAMP",
        "A1_Dwarven_Bearded_Axe": "V2_CHAMP",
    },
    "V3_R2": {
        "S2_Dwarven_Runic_Greatsword": "V2_CHAMP",
        "A2_Obsidian_Crescent_Axe": "V3_R1",
        "A1_Dwarven_Bearded_Axe": "V3_R1",
    },
    "V3_R3": {
        "S2_Dwarven_Runic_Greatsword": "V2_CHAMP",
        "A2_Obsidian_Crescent_Axe": "V3_R2",
        "A1_Dwarven_Bearded_Axe": "V3_R2",
    },
    "V3_R3_B": {
        "S2_Dwarven_Runic_Greatsword": "V2_CHAMP",
    },
    "V3_R4": {
        "S2_Dwarven_Runic_Greatsword": "V3_R3",
        "A2_Obsidian_Crescent_Axe": "V3_R2",
        "A1_Dwarven_Bearded_Axe": "V3_R2",
    },
    "V3_R5": {
        "S2_Dwarven_Runic_Greatsword": "V3_R3",
        "A2_Obsidian_Crescent_Axe": "V3_R2",
    },
    "V3_R6": {
        "S2_Dwarven_Runic_Greatsword": "V3_R3",
        "A1_Dwarven_Bearded_Axe": "V3_R2",
    },
    "V3_R7": {
        "A1_Dwarven_Bearded_Axe": "V3_R6",
    },
    "V3_R8": {
        "A1_Dwarven_Bearded_Axe": "V3_R7",
    },
}


def _resolve_media(paths: Dict[str, Path], aid: str, tag: str) -> Tuple[Path, Path, str]:
    cfg = ASSETS[aid]
    if tag == "V2_CHAMP":
        d = cfg["v2_champ_dir"](paths)
        pr = cfg["v2_champ_prefix"]
        return d / f"{pr}_Audit3P.png", d / f"{pr}_diff.jpg", cfg["v2_champ_label"]
    d = paths["v3"] / "01_Weapons" / aid / tag
    return d / f"{aid}_{tag}_Audit3P.png", d / f"{aid}_{tag}_diff.jpg", tag


def run_v3_round(round_tag: str, only: Optional[List[str]] = None, samples: int = 44) -> Dict[str, Any]:
    paths = get_paths()
    rc = round_tag.upper()
    aids = only if only else list(ASSETS.keys())
    render_jobs: List[Dict[str, Any]] = []
    meta: Dict[str, Any] = {}

    for aid in aids:
        if rc not in BUILDERS.get(aid, {}):
            continue
        cfg = ASSETS[aid]
        odir = paths["v3"] / "01_Weapons" / aid / rc
        odir.mkdir(parents=True, exist_ok=True)
        stl_p = odir / f"{aid}_{rc}.stl"

        t0 = time.perf_counter()
        m = BUILDERS[aid][rc]()
        export_manifold_stl(m, stl_p, keep_largest_island=True, max_tris=480_000)
        hr, mw, md = cfg["qa_bounds"]
        qa = audit_prop_stl(stl_p, height_range_mm=hr, max_width_mm=mw, min_depth_mm=md)
        dt = time.perf_counter() - t0
        print(
            f"  [{aid}/{rc}] {dt:.1f}s | {qa['dims_mm'][0]}x{qa['dims_mm'][1]}x{qa['dims_mm'][2]}mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}"
        )

        aud_p = odir / f"{aid}_{rc}_Audit3P.png"
        hero_p = odir / f"{aid}_{rc}_Hero.png"
        render_jobs.append({"stl": str(stl_p), "out": str(aud_p), "preset": cfg["preset_audit"], "width": 1680, "height": 900, "samples": samples})
        render_jobs.append({"stl": str(stl_p), "out": str(hero_p), "preset": cfg["preset_hero"], "width": 720, "height": 960, "samples": samples})
        meta[aid] = {
            "asset_id": aid, "cand_id": rc, "stl": str(stl_p),
            "audit_png": str(aud_p), "hero_png": str(hero_p), "out_dir": str(odir), "qa": qa,
        }

    tr = time.perf_counter()
    print(f"  [Cycles OPTIX] Rendering {len(render_jobs)} AutoLab V3 Museum views...")
    render_weapon_batch(render_jobs, samples=samples)
    print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    rnum = sum(ord(ch) for ch in rc)
    champ_map = CHAMPIONS_BEFORE_ROUND.get(rc, {})
    for idx, (aid, info) in enumerate(meta.items()):
        cfg = ASSETS[aid]
        concept_p = cfg["concept_fn"](paths)
        diff_p = Path(info["out_dir"]) / f"{aid}_{rc}_diff.jpg"
        cv = compare_stl_to_concept(
            Path(info["stl"]), concept_p, flip_v=cfg["flip_v"],
            clay_render_path=Path(info["audit_png"]), out_diff_img=diff_p,
            title=f"AUTOLAB V3 MUSEUM {rc} — {aid}", allow_mirror_x=False,
        )
        info["cv"] = cv
        info["diff_png"] = str(diff_p)
        print(
            f"  [CV {aid}/{rc}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | "
            f"Void={cv['void_match_score']:5.1f}% | Chamf={cv['chamfer_dist_pct']:.2f}% | "
            f"W-MAE={cv['width_profile_mae']:.3f} | Relief={cv['relief_contrast']} | CV={cv['composite_cv_score']:.1f}"
        )

        prev_tag = champ_map.get(aid, "V2_CHAMP")
        prev_aud, prev_diff, prev_lbl = _resolve_media(paths, aid, prev_tag)

        ab_full = Path(info["out_dir"]) / f"{aid}_{rc}_Full_BlindAB.jpg"
        key_full = Path(info["out_dir"]) / f"{aid}_{rc}_Full_key.json"
        kf = compose_blind_ab_sheet(
            prev_audit_img=prev_aud, curr_audit_img=Path(info["audit_png"]),
            target_concept_img=concept_p, out_path=ab_full,
            prev_diff_img=prev_diff, curr_diff_img=diff_p,
            flip_concept_v=cfg["flip_v"], seed=9100 + rnum * 13 + idx * 29, key_out_path=key_full,
        )
        kf["prev_label"], kf["curr_label"] = prev_lbl, rc
        key_full.write_text(json.dumps(kf, indent=2), encoding="utf-8")
        info["blind_full"] = str(ab_full)
        info["blind_full_prev"] = prev_lbl

        pname, zrange = cfg["part_zoom"]
        ab_part = Path(info["out_dir"]) / f"{aid}_{rc}_PartMacro_BlindAB.jpg"
        key_part = Path(info["out_dir"]) / f"{aid}_{rc}_PartMacro_key.json"
        kp = compose_part_macro_blind_ab(
            part_name=pname, prev_audit_img=prev_aud, curr_audit_img=Path(info["audit_png"]),
            target_concept_img=concept_p, z_frac_range=zrange, out_path=ab_part,
            flip_concept_v=cfg["flip_v"], seed=9600 + rnum * 13 + idx * 29, key_out_path=key_part,
        )
        kp["prev_label"], kp["curr_label"] = prev_lbl, rc
        key_part.write_text(json.dumps(kp, indent=2), encoding="utf-8")
        info["blind_part"] = str(ab_part)
        info["blind_part_prev"] = prev_lbl

        (Path(info["out_dir"]) / f"{aid}_{rc}_meta.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="V3_R1")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--samples", type=int, default=44)
    args = ap.parse_args()
    run_v3_round(args.round, only=args.only, samples=args.samples)
