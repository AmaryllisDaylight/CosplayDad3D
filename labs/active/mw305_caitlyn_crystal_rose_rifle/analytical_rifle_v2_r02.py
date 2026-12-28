#!/usr/bin/env python3
"""
MW_305 Prestige Select Crystal Rose Caitlyn Rifle — Pure Analytical 3D CAD (V2_R02)
===================================================================================
Upgraded V2_R02 surgical refinements directly from V2_R01 Full-Color Showcase & Sil-Diff:
  1. Seamless Wing Root Integration: All 6 primary & 4 covert 3D airfoil feather blades
     embed cleanly into the gold receiver & forend shoulder cuff (ZERO root gaps/teeth!),
     with wider scimitar plumes & graceful ±Y shingle overlap matching the full wing arc!
  2. Blueprint-Exact Stock & Faceted Sapphire Heel: Lowered & refined buttstock curve
     matching the 7K splash close-up (sleek diamond-faceted sapphire heel crystal framed
     by porcelain-white body, gold S-scroll trim & recessed starry-indigo grip + trigger spur).
  3. Bold Sweeping Crescent Gold Halo & Upper Horn: Wider flaring baroque crescent horn,
     circular gold ring hugging the 2-tier 8-point cyan star with jewel bezel collars!
  4. Fuller Tapered Forend Shroud & Proud Dorsal Star Jewel: Lush overlapping pearl-white
     & gold ribbons sweeping all the way to X=855 mm + proud cyan dorsal star bezel!
  5. Sleek Tapered Ice-Blue Barrel & Sculpted Baroque Lily-Petal Muzzle Crown!
  6. Bright crisp studio lighting on the 4-panel Full-Color Assembled Showcase!
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from analytical_rifle_v2 import (
    build_beveled_collar_ring_x,
    build_faceted_star_horiz,
    build_floating_shard_horiz,
    build_helical_barrel_ribbon,
    loft_between_two_curves_xz,
    sweep_ribbon_xz,
)
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_blender_exe, find_drive_root


def build_analytical_rifle_v2_r02() -> Dict[str, mf.Manifold]:
    """Build V2_R02 7-layer glass-smooth pure analytical 3D Prestige Select Crystal Rose Caitlyn Rifle."""

    # --------------------------------------------------------------------------
    # 1. TRANSLUCENT ROYAL SAPPHIRE CRYSTAL (Sleek Cut-Gem Buttplate Heel + Crest Gem)
    # --------------------------------------------------------------------------
    # Exact curved diamond-faceted sapphire heel sweeping from top peak (X=22, Z=+34)
    # down the concave rear edge to sharp lower point (X=8, Z=-134), cleanly nested onto white stock!
    sapphire_heel = loft_between_two_curves_xz(
        upper_xz=[(24.0, 32.0), (54.0, 14.0), (88.0, 2.0), (118.0, -8.0)],
        lower_xz=[(6.0, -110.0), (16.0, -134.0), (46.0, -96.0), (76.0, -82.0)],
        half_y_ctrl=[8.5, 22.0, 23.0, 18.0],
        shape="gem_hex",
        n_samples=32,
        n_prof=8,
    )
    sapphire_rear_facet = sweep_ribbon_xz(
        ctrl_xz=[(24.0, 32.0), (12.0, -20.0), (5.0, -82.0), (14.0, -134.0)],
        half_w_ctrl=[10.5, 16.0, 15.0, 4.0],
        half_y_ctrl=[9.5, 23.0, 20.5, 5.5],
        shape="gem_hex",
        n_samples=32,
        n_prof=8,
        taper_tips=(True, True),
    )
    # Faceted sapphire teardrop jewel on upper comb (X=72, Z=+6)
    sapphire_gem = build_faceted_star_horiz(
        cx=72.0, cz=4.0, r_top=14.0, r_bot=13.0, r_rear=21.0, r_front=22.0,
        r_diag=12.0, r_waist=9.5, peak_y=24.0, rim_y=3.0, include_spires=False,
    )
    sapphire_m = batch_union([sapphire_heel, sapphire_rear_facet, sapphire_gem])

    # --------------------------------------------------------------------------
    # 2. PEARL WHITE SCULPTED CHASSIS (Porcelain Stock + Lush Forend Cowl + Lily Muzzle)
    # --------------------------------------------------------------------------
    # 2A: Glass-smooth contoured porcelain buttstock (fuller lower cheek arc matching blueprint!)
    stock_white = loft_between_two_curves_xz(
        upper_xz=[(54.0, 10.0), (108.0, 2.0), (164.0, -12.0), (208.0, -16.0)],
        lower_xz=[(26.0, -112.0), (96.0, -82.0), (160.0, -86.0), (198.0, -92.0)],
        half_y_ctrl=[18.0, 23.5, 22.5, 15.5],
        shape="oval",
        n_samples=48,
        n_prof=32,
    )
    # Raised pearl-white upper comb bevel scrolling gracefully back toward sapphire tip
    stock_comb_crest = sweep_ribbon_xz(
        ctrl_xz=[(42.0, 18.0), (98.0, 14.0), (156.0, -6.0), (198.0, -14.0)],
        half_w_ctrl=[8.5, 12.0, 10.5, 5.5],
        half_y_ctrl=[15.0, 23.5, 22.0, 14.5],
        shape="ribbon_arch",
        n_samples=36,
        n_prof=10,
        taper_tips=(True, False),
    )

    # 2B: Lush Sweeping Pearl-White Forend Wing-Cowl & Overlapping Ribbon Shroud (X=445..865)
    # Hero upper sweeping white blade flaring proudly backward-upward over the circular star halo!
    forend_dorsal_blade = sweep_ribbon_xz(
        ctrl_xz=[(448.0, 86.0), (496.0, 52.0), (576.0, 26.0), (675.0, 20.0), (775.0, 22.0), (855.0, 14.0)],
        half_w_ctrl=[3.5, 16.5, 21.0, 19.0, 15.5, 4.5],
        half_y_ctrl=[5.0, 19.0, 25.5, 25.0, 21.0, 13.0],
        shape="airfoil_blade",
        n_samples=52,
        n_prof=18,
        taper_tips=(True, True),
    )
    # Upper dorsal crown pad sweeping smoothly across X=520..790
    dorsal_crown = sweep_ribbon_xz(
        ctrl_xz=[(522.0, 42.0), (595.0, 44.0), (685.0, 34.0), (785.0, 24.0), (848.0, 14.0)],
        half_w_ctrl=[6.0, 14.5, 14.0, 11.5, 4.5],
        half_y_ctrl=[12.0, 21.5, 21.0, 17.5, 12.5],
        shape="ribbon_arch",
        n_samples=44,
        n_prof=10,
        taper_tips=(True, True),
    )
    # Bold mid-forend pearl-white sculpted shroud wrapping down-forward to X=865 (fills Q3 completely!)
    forend_mid_ribbon = sweep_ribbon_xz(
        ctrl_xz=[(472.0, 12.0), (558.0, -2.0), (656.0, 8.0), (758.0, 14.0), (846.0, 4.0)],
        half_w_ctrl=[12.0, 19.0, 21.0, 19.5, 8.0],
        half_y_ctrl=[19.0, 25.5, 26.0, 23.5, 17.0],
        shape="ribbon_arch",
        n_samples=48,
        n_prof=10,
        taper_tips=(False, True),
    )
    # Lower forward white baroque cowl blade swooping smoothly under the forend barrel (X=620..868)
    forend_lower_cowl = sweep_ribbon_xz(
        ctrl_xz=[(615.0, -22.0), (705.0, -26.0), (792.0, -22.0), (866.0, -10.0)],
        half_w_ctrl=[12.0, 15.0, 13.0, 4.5],
        half_y_ctrl=[21.0, 22.5, 19.5, 13.0],
        shape="airfoil_blade",
        n_samples=38,
        n_prof=18,
        taper_tips=(True, True),
    )
    # Two lush 3D helical pearl-white sculptural ribbons wrapping cleanly around the forend cylinder!
    forend_spiral_1 = build_helical_barrel_ribbon(
        x_start=595.0, x_end=862.0, r_start=24.0, r_end=17.0,
        theta_start_deg=22.0, theta_end_deg=142.0, ribbon_thick_mm=4.6, ribbon_width_deg=48.0, n_steps=48,
    )
    forend_spiral_2 = build_helical_barrel_ribbon(
        x_start=690.0, x_end=882.0, r_start=22.5, r_end=16.4,
        theta_start_deg=155.0, theta_end_deg=28.0, ribbon_thick_mm=4.2, ribbon_width_deg=44.0, n_steps=42,
    )

    # 2C: Sculpted Pearl-White Flared Baroque Lily-Petal Muzzle Crown (X=1100..1320)
    muzzle_spiral = build_helical_barrel_ribbon(
        x_start=1100.0, x_end=1258.0, r_start=14.6, r_end=16.5,
        theta_start_deg=152.0, theta_end_deg=16.0, ribbon_thick_mm=4.0, ribbon_width_deg=48.0, n_steps=44,
    )
    muzzle_top_petal = sweep_ribbon_xz(
        ctrl_xz=[(1170.0, 14.0), (1232.0, 23.0), (1278.0, 18.0), (1318.0, 26.0)],
        half_w_ctrl=[4.5, 11.0, 10.0, 5.2],
        half_y_ctrl=[12.0, 19.5, 18.5, 11.5],
        shape="airfoil_blade",
        n_samples=36,
        n_prof=18,
        taper_tips=(True, True),
    )
    muzzle_bot_petal = sweep_ribbon_xz(
        ctrl_xz=[(1138.0, -14.0), (1212.0, -18.0), (1274.0, -16.0), (1310.0, -8.0)],
        half_w_ctrl=[4.0, 8.8, 9.2, 5.5],
        half_y_ctrl=[11.0, 17.8, 17.8, 12.0],
        shape="ribbon_arch",
        n_samples=36,
        n_prof=10,
        taper_tips=(True, True),
    )
    # 4-petal sculpted lily muzzle bell (X=1222..1314)
    n_th = 64
    th_m = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    mz_prof = [(1222.0, 15.2), (1248.0, 18.4), (1276.0, 16.8), (1300.0, 19.0), (1314.0, 16.2)]
    mz_rings = []
    for xm, rm in mz_prof:
        ring = np.zeros((n_th, 3), dtype=np.float64)
        fl = 1.0 + 0.09 * np.cos(4.0 * th_m)
        ring[:, 0] = xm
        ring[:, 1] = rm * fl * np.sin(th_m)
        ring[:, 2] = rm * fl * np.cos(th_m)
        mz_rings.append(ring)
    muzzle_bell = loft_rings_manifold(mz_rings, cap_start=True, cap_end=True)

    pearl_white_m = batch_union([
        stock_white, stock_comb_crest,
        forend_dorsal_blade, dorsal_crown, forend_mid_ribbon, forend_lower_cowl,
        forend_spiral_1, forend_spiral_2,
        muzzle_spiral, muzzle_top_petal, muzzle_bot_petal, muzzle_bell,
    ])

    # --------------------------------------------------------------------------
    # 3. DEEP STARRY INDIGO / MIDNIGHT NAVY CORE (Ergonomic Grip + Fuller Forend Core)
    # --------------------------------------------------------------------------
    grip_indigo = sweep_ribbon_xz(
        ctrl_xz=[(170.0, -52.0), (222.0, -20.0), (274.0, 2.0), (322.0, -18.0), (348.0, -54.0)],
        half_w_ctrl=[23.0, 18.0, 17.5, 17.0, 14.0],
        half_y_ctrl=[18.0, 16.5, 16.0, 16.0, 14.0],
        shape="oval",
        n_samples=48,
        n_prof=28,
    )
    trigger_spur = sweep_ribbon_xz(
        ctrl_xz=[(234.0, -16.0), (250.0, -32.0), (258.0, -44.0)],
        half_w_ctrl=[10.5, 6.8, 2.5],
        half_y_ctrl=[12.5, 8.5, 4.0],
        shape="diamond_bevel",
        n_samples=16,
        n_prof=8,
        taper_tips=(False, True),
    )
    # Fuller starry-indigo forend core smoothly tapering into barrel at X=885!
    forend_indigo_core = loft_between_two_curves_xz(
        upper_xz=[(470.0, 30.0), (575.0, 30.0), (695.0, 28.0), (805.0, 23.0), (890.0, 15.2)],
        lower_xz=[(470.0, -48.0), (575.0, -42.0), (695.0, -34.0), (805.0, -24.0), (890.0, -15.2)],
        half_y_ctrl=[21.0, 23.5, 23.0, 20.5, 15.6],
        shape="oval",
        n_samples=52,
        n_prof=32,
    )
    indigo_core_m = batch_union([grip_indigo, trigger_spur, forend_indigo_core])

    # --------------------------------------------------------------------------
    # 4. SILK CHAMPAGNE GOLD BAROQUE SCROLLWORK RAILS & OPEN CIRCULAR STAR HALO
    # --------------------------------------------------------------------------
    # 4A: Sweeping gold lower-stock border frame
    gold_stock_lower = sweep_ribbon_xz(
        ctrl_xz=[(38.0, -120.0), (108.0, -82.0), (188.0, -88.0), (214.0, -48.0)],
        half_w_ctrl=[5.5, 8.0, 8.5, 6.5],
        half_y_ctrl=[14.5, 21.5, 21.5, 18.0],
        shape="diamond_bevel",
        n_samples=40,
        n_prof=8,
        taper_tips=(True, False),
    )
    # 4B: Iconic sweeping gold arch OVER pistol grip -> plunging around LEFT & BOTTOM of star void -> forend!
    gold_grip_to_halo = sweep_ribbon_xz(
        ctrl_xz=[
            (194.0, -18.0),
            (256.0, 18.0),
            (296.0, 20.0),
            (336.0, -10.0),
            (348.0, -48.0),
            (366.0, -88.0),
            (408.0, -104.0),
            (462.0, -90.0),
            (494.0, -46.0),
            (494.0, 8.0),
        ],
        half_w_ctrl=[7.5, 11.0, 13.0, 14.0, 13.5, 12.5, 12.0, 13.5, 15.0, 16.0],
        half_y_ctrl=[18.5, 20.0, 21.0, 21.0, 20.0, 19.0, 19.5, 21.0, 22.5, 23.0],
        shape="diamond_bevel",
        n_samples=76,
        n_prof=8,
        taper_tips=(True, False),
    )
    # Crisp backward-pointing baroque gold spur on left cheek of halo
    gold_halo_rear_spur = sweep_ribbon_xz(
        ctrl_xz=[(346.0, -42.0), (326.0, -52.0), (310.0, -64.0)],
        half_w_ctrl=[10.5, 6.8, 2.5],
        half_y_ctrl=[17.5, 13.0, 6.0],
        shape="diamond_bevel",
        n_samples=16,
        n_prof=8,
        taper_tips=(False, True),
    )
    # Sweeping, dramatic flaring UPPER GOLD CRESCENT HORN arching over the 4-point cyan star!
    gold_upper_horn = sweep_ribbon_xz(
        ctrl_xz=[
            (304.0, 56.0),
            (336.0, 26.0),
            (374.0, 34.0),
            (408.0, 46.0),
            (454.0, 34.0),
            (492.0, 8.0),
            (536.0, -10.0),
        ],
        half_w_ctrl=[3.8, 13.5, 14.0, 13.0, 14.0, 15.0, 12.0],
        half_y_ctrl=[6.0, 18.0, 19.5, 20.5, 21.5, 23.0, 21.5],
        shape="diamond_bevel",
        n_samples=60,
        n_prof=8,
        taper_tips=(True, True),
    )
    # Miniature beveled gold jewel bezel sockets anchoring the Star Core's top & bottom spires!
    gold_bezel_top = build_beveled_collar_ring_x(0.0, 7.2, length=7.0, chamfer=1.6).rotate([0.0, 90.0, 0.0]).translate([405.0, 0.0, 36.0])
    gold_bezel_bot = build_beveled_collar_ring_x(0.0, 7.6, length=7.0, chamfer=1.6).rotate([0.0, 90.0, 0.0]).translate([405.0, 0.0, -96.0])

    # Lush sweeping GOLD WING-SHOULDER CUFF & FOREWARD BAROQUE BEAK cradling the feather wing cleanly (ZERO GAPS!)
    gold_forend_hook = sweep_ribbon_xz(
        ctrl_xz=[
            (468.0, -56.0),
            (536.0, -28.0),
            (614.0, -24.0),
            (672.0, -34.0),
            (712.0, -58.0),
        ],
        half_w_ctrl=[14.0, 15.0, 14.5, 11.0, 3.8],
        half_y_ctrl=[22.5, 25.0, 25.0, 20.0, 8.5],
        shape="diamond_bevel",
        n_samples=48,
        n_prof=8,
        taper_tips=(False, True),
    )
    # Upper-forend sweeping gold filigree ribbon hugging the Pearl-White dorsal blade
    gold_forend_upper = sweep_ribbon_xz(
        ctrl_xz=[(468.0, 62.0), (545.0, 26.0), (642.0, 16.0), (755.0, 22.0), (852.0, 16.0)],
        half_w_ctrl=[4.5, 8.0, 8.5, 7.5, 4.0],
        half_y_ctrl=[10.5, 23.5, 25.5, 23.0, 18.0],
        shape="diamond_bevel",
        n_samples=48,
        n_prof=8,
        taper_tips=(True, True),
    )
    # Beveled Champagne Gold barrel collar rings & muzzle filigree trim
    gold_collar_rear = build_beveled_collar_ring_x(x_c=868.0, r_outer=18.8, length=15.0, chamfer=3.0)
    gold_collar_front = build_beveled_collar_ring_x(x_c=1108.0, r_outer=16.8, length=12.0, chamfer=2.5)
    gold_muzzle_accent = build_helical_barrel_ribbon(
        x_start=1132.0, x_end=1270.0, r_start=15.0, r_end=16.6,
        theta_start_deg=18.0, theta_end_deg=145.0, ribbon_thick_mm=3.0, ribbon_width_deg=26.0, n_steps=38,
    )

    silk_gold_m = batch_union([
        gold_stock_lower,
        gold_grip_to_halo,
        gold_halo_rear_spur,
        gold_upper_horn,
        gold_bezel_top,
        gold_bezel_bot,
        gold_forend_hook,
        gold_forend_upper,
        gold_collar_rear,
        gold_collar_front,
        gold_muzzle_accent,
    ])

    # --------------------------------------------------------------------------
    # 5. IRIDESCENT PASTEL ANGELIC FEATHER WING (10 Seamless Layered 3D Airfoil Blades!)
    # --------------------------------------------------------------------------
    # Every feather root starts cleanly UP inside the muscular wing hub & gold shoulder cuff
    # (ZERO dark sawtooth gaps!) and flares into wide, graceful sweeping scimitar feather plumes!
    primary_feathers = [
        # (ctrl_xz from root inside cuff -> graceful sweeping sharp tip, half_w_ctrl, half_y_ctrl, y_shingle)
        ([(508.0, -56.0), (434.0, -96.0), (348.0, -106.0), (274.0, -98.0)], [18.0, 18.5, 13.5, 2.8], [16.5, 12.0, 7.5, 2.2], 0.0),
        ([(536.0, -44.0), (456.0, -104.0), (362.0, -124.0), (270.0, -118.0)], [20.0, 21.0, 15.0, 3.0], [18.0, 13.0, 8.2, 2.4], 0.0),
        ([(566.0, -34.0), (482.0, -112.0), (382.0, -144.0), (288.0, -144.0)], [21.5, 23.0, 16.5, 3.2], [19.5, 14.0, 8.8, 2.5], 0.0),
        ([(596.0, -28.0), (514.0, -114.0), (416.0, -162.0), (318.0, -170.0)], [22.5, 24.5, 18.0, 3.4], [20.5, 15.0, 9.2, 2.6], 0.0),
        ([(624.0, -26.0), (552.0, -110.0), (466.0, -170.0), (374.0, -188.0)], [22.5, 25.0, 18.5, 3.5], [20.5, 15.5, 9.6, 2.8], 0.0),
        ([(646.0, -28.0), (586.0, -98.0), (522.0, -162.0), (442.0, -192.0)], [20.5, 23.0, 17.0, 3.5], [19.5, 14.5, 9.2, 2.6], 0.0),
    ]
    wing_parts: List[mf.Manifold] = []
    for ctrl, hw, hy, _ in primary_feathers:
        wing_parts.append(
            sweep_ribbon_xz(
                ctrl_xz=ctrl,
                half_w_ctrl=hw,
                half_y_ctrl=hy,
                shape="airfoil_blade",
                n_samples=44,
                n_prof=18,
                taper_tips=(False, True),
            )
        )

    # 4 Sculpted Secondary Upper Covert Feathers shingled proudly on BOTH ±Y faces (zero gaps, silky flow!)
    covert_feathers = [
        ([(525.0, -48.0), (452.0, -80.0), (376.0, -98.0), (316.0, -98.0)], [15.5, 16.0, 11.5, 2.5], [8.0, 6.8, 4.8, 1.8], 11.0),
        ([(564.0, -36.0), (494.0, -82.0), (418.0, -118.0), (352.0, -126.0)], [16.5, 17.5, 12.5, 2.6], [8.5, 7.2, 5.2, 1.8], 12.2),
        ([(602.0, -30.0), (540.0, -82.0), (474.0, -126.0), (414.0, -142.0)], [16.5, 17.5, 12.5, 2.6], [8.5, 7.2, 5.2, 1.8], 12.2),
        ([(638.0, -30.0), (584.0, -76.0), (532.0, -118.0), (484.0, -138.0)], [15.0, 16.0, 11.5, 2.5], [7.8, 6.5, 4.8, 1.8], 10.8),
    ]
    for ctrl, hw, hy, y_off in covert_feathers:
        for sgn in (+1.0, -1.0):
            wing_parts.append(
                sweep_ribbon_xz(
                    ctrl_xz=ctrl,
                    half_w_ctrl=hw,
                    half_y_ctrl=hy,
                    shape="airfoil_blade",
                    n_samples=36,
                    n_prof=18,
                    y_offset_ctrl=[sgn * y_off * 0.88, sgn * y_off, sgn * y_off * 0.76, sgn * y_off * 0.25],
                    taper_tips=(False, True),
                )
            )

    # Smooth muscular wing-root saddle seamlessly sealing every feather root up into the gold shoulder cuff!
    wing_hub = loft_between_two_curves_xz(
        upper_xz=[(458.0, -64.0), (528.0, -28.0), (612.0, -20.0), (668.0, -32.0)],
        lower_xz=[(448.0, -106.0), (528.0, -104.0), (602.0, -96.0), (654.0, -64.0)],
        half_y_ctrl=[16.0, 22.0, 22.0, 14.5],
        shape="oval",
        n_samples=36,
        n_prof=28,
    )
    wing_parts.append(wing_hub)
    pastel_wing_m = batch_union(wing_parts)

    # --------------------------------------------------------------------------
    # 6. SKY / ICE BLUE MACHINED TAPERED SNIPER BARREL (Sleek 72-Seg Tapered Cylinder)
    # --------------------------------------------------------------------------
    n_b = 72
    th_b = np.linspace(0.0, 2.0 * math.pi, n_b, endpoint=False)
    b_rings = []
    for x_b in np.linspace(785.0, 1255.0, 36):
        t = (x_b - 785.0) / (1255.0 - 785.0)
        r = 16.0 * (1.0 - t) + 13.8 * t
        ring = np.zeros((n_b, 3), dtype=np.float64)
        ring[:, 0] = x_b
        ring[:, 1] = r * np.sin(th_b)
        ring[:, 2] = r * np.cos(th_b)
        b_rings.append(ring)
    ice_blue_barrel_m = loft_rings_manifold(b_rings, cap_start=True, cap_end=True)

    # Authentic dark recessed hollow muzzle bore (Ø14.0 mm x 42 mm deep)
    muzzle_bore = (
        mf.Manifold.cylinder(55.0, 7.0, 7.0, circular_segments=48)
        .rotate([0.0, 90.0, 0.0])
        .translate([1274.0, 0.0, 0.0])
    )
    pearl_white_m = pearl_white_m - muzzle_bore
    ice_blue_barrel_m = ice_blue_barrel_m - muzzle_bore

    # --------------------------------------------------------------------------
    # 7. TRANSLUCENT ICE CYAN (Bold 2-Tier 8-Point Star + Proud Dorsal Star + 3 Shards!)
    # --------------------------------------------------------------------------
    star_core = build_faceted_star_horiz(
        cx=405.0, cz=-34.0,
        r_top=68.0, r_bot=64.0, r_rear=50.0, r_front=51.0,
        r_diag=36.5, r_waist=23.0, peak_y=26.5, rim_y=2.4,
        include_spires=True,
    )
    # Proud faceted cyan dorsal star jewel perched visibly on the upper forend crown (X=595, Z=+44)!
    dorsal_star = build_faceted_star_horiz(
        cx=595.0, cz=44.0,
        r_top=21.0, r_bot=18.0, r_rear=28.0, r_front=28.0,
        r_diag=14.0, r_waist=10.5, peak_y=26.5, rim_y=2.5,
        include_spires=False,
    )
    shard_1 = build_floating_shard_horiz(cx=329.0, cz=105.0, height=71.0, width=14.8)
    shard_2 = build_floating_shard_horiz(cx=510.0, cz=105.0, height=95.0, width=16.4)
    shard_3 = build_floating_shard_horiz(cx=846.0, cz=98.0, height=72.0, width=14.2)

    trans_cyan_m = batch_union([star_core, dorsal_star])
    floating_shards_m = batch_union([shard_1, shard_2, shard_3])

    riser_pins_m = batch_union([
        mf.Manifold.cylinder(44.0, 1.5, 1.5, circular_segments=16).translate([329.0, 0.0, 32.0]),
        mf.Manifold.cylinder(34.0, 1.5, 1.5, circular_segments=16).translate([510.0, 0.0, 38.0]),
        mf.Manifold.cylinder(54.0, 1.5, 1.5, circular_segments=16).translate([846.0, 0.0, 14.0]),
    ])

    return {
        "sapphire": sapphire_m,
        "pearl_white": pearl_white_m,
        "indigo_core": indigo_core_m,
        "silk_gold": silk_gold_m,
        "pastel_wing": pastel_wing_m,
        "ice_blue": ice_blue_barrel_m,
        "trans_cyan": trans_cyan_m,
        "floating_shards": floating_shards_m,
        "riser_pins": riser_pins_m,
    }


def render_v2_bright_showcase(
    parts: Dict[str, mf.Manifold],
    out_color_sheet: Path,
    out_clay_sheet: Path,
    title: str = "MW_305 V2_R02 Pure Analytical CAD",
    samples: int = 44,
) -> None:
    """Render bright, crisp promotional 4-panel Full-Color Assembled Showcase + Honest Matte Clay Audit."""
    out_color_sheet.parent.mkdir(parents=True, exist_ok=True)
    out_clay_sheet.parent.mkdir(parents=True, exist_ok=True)

    all_main = batch_union([v for k, v in parts.items() if k not in ("floating_shards", "riser_pins")])
    bb = all_main.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cz = 0.5 * (bb[2] + bb[5])

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        stl_map: Dict[str, str] = {}
        for name, man in parts.items():
            p = td_p / f"{name}.stl"
            m_c = man.translate([-cx, 0.0, -cz])
            export_binary_stl_from_manifold(m_c, p, keep_largest_island=False, max_tris=220_000)
            stl_map[name] = str(p)

        outs = {
            "c_side": str(td_p / "c_side.png"),
            "c_hero": str(td_p / "c_hero.png"),
            "c_macro": str(td_p / "c_macro.png"),
            "c_stock": str(td_p / "c_stock.png"),
            "m_side": str(td_p / "m_side.png"),
            "m_hero": str(td_p / "m_hero.png"),
            "m_macro": str(td_p / "m_macro.png"),
            "m_top": str(td_p / "m_top.png"),
        }

        bpy_script = td_p / "render_v2_bright.py"
        bpy_script.write_text(
            f"""
import bpy, math
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'GPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type != 'CPU')
except Exception:
    scene.cycles.device = 'CPU'
scene.cycles.samples = {int(samples)}
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'
scene.view_settings.exposure = 0.45

world = bpy.data.worlds.new('W')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.065, 0.078, 0.115, 1.0)
bg.inputs[1].default_value = 1.15

color_mats = {{
    'pearl_white':     ((0.96, 0.97, 1.00, 1.0), 0.10, 0.20, 0.0),
    'silk_gold':       ((0.92, 0.74, 0.38, 1.0), 0.88, 0.18, 0.0),
    'indigo_core':     ((0.08, 0.12, 0.42, 1.0), 0.28, 0.24, 0.0),
    'ice_blue':        ((0.28, 0.72, 1.00, 1.0), 0.32, 0.16, 0.05),
    'pastel_wing':     ((0.98, 0.84, 0.94, 1.0), 0.14, 0.22, 0.0),
    'trans_cyan':      ((0.32, 0.94, 1.00, 1.0), 0.08, 0.08, 1.15),
    'floating_shards': ((0.32, 0.94, 1.00, 1.0), 0.08, 0.08, 0.90),
    'sapphire':        ((0.14, 0.40, 0.98, 1.0), 0.18, 0.08, 0.32),
    'riser_pins':      ((0.88, 0.95, 1.00, 1.0), 0.00, 0.05, 0.0),
}}

flat_sharp = {{'sapphire', 'trans_cyan', 'floating_shards', 'silk_gold'}}

stl_map = {stl_map!r}
objs = {{}}
for name, fp in stl_map.items():
    bpy.ops.wm.stl_import(filepath=fp)
    o = bpy.context.active_object
    o.name = name
    use_sm = (name not in flat_sharp)
    for p in o.data.polygons:
        p.use_smooth = use_sm
    m = bpy.data.materials.new(name + '_col')
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    col, met, rough, em = color_mats[name]
    bsdf.inputs['Base Color'].default_value = col
    bsdf.inputs['Metallic'].default_value = met
    bsdf.inputs['Roughness'].default_value = rough
    if em > 0:
        bsdf.inputs['Emission Color'].default_value = col
        bsdf.inputs['Emission Strength'].default_value = em
    if name == 'riser_pins':
        bsdf.inputs['Alpha'].default_value = 0.24
    o.data.materials.append(m)
    objs[name] = o

clay_mat = bpy.data.materials.new('HonestClay')
clay_mat.use_nodes = True
cb = clay_mat.node_tree.nodes['Principled BSDF']
cb.inputs['Base Color'].default_value = (0.76, 0.77, 0.80, 1.0)
cb.inputs['Metallic'].default_value = 0.0
cb.inputs['Roughness'].default_value = 0.55

def add_area(name, loc, target, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat('-Z', 'Y').to_euler()

add_area('Key', (-220, -1100, 760), (0, 0, 0), 750000, 720)
add_area('Fill', (650, -980, -280), (0, 0, 0), 340000, 820)
add_area('Rim', (0, 920, 680), (0, 0, 0), 580000, 780)
add_area('FrontLow', (-180, -900, -420), (-150, 0, -40), 190000, 600)

cam_d = bpy.data.cameras.new('Cam')
cam_d.clip_start = 1.0
cam_d.clip_end = 12000.0
cam = bpy.data.objects.new('Cam', cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

def look_at(target, loc):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()

outs = {outs!r}

# --- PART 1: BRIGHT FULL-COLOR ASSEMBLED SHOWCASE ---
scene.render.resolution_x = 1600
scene.render.resolution_y = 640
cam_d.type = 'ORTHO'
cam_d.ortho_scale = 1440.0
look_at((0, 0, 14), (0, -2000, 14))
scene.render.filepath = outs['c_side']
bpy.ops.render.render(write_still=True)

cam_d.type = 'PERSP'
cam_d.lens = 58.0
look_at((-20, 0, -5), (-520, -1480, 260))
scene.render.filepath = outs['c_hero']
bpy.ops.render.render(write_still=True)

cam_d.lens = 75.0
look_at((-180, 0, -25), (-320, -860, 100))
scene.render.filepath = outs['c_macro']
bpy.ops.render.render(write_still=True)

cam_d.lens = 65.0
look_at((-420, 0, -25), (-760, -880, 140))
scene.render.filepath = outs['c_stock']
bpy.ops.render.render(write_still=True)

# --- PART 2: HONEST MONOCHROME MATTE-CLAY AUDIT ---
scene.view_settings.exposure = 0.0
bg.inputs[0].default_value = (0.76, 0.77, 0.79, 1.0)
bg.inputs[1].default_value = 0.85
for name, o in objs.items():
    if name in ('floating_shards', 'riser_pins'):
        o.hide_render = True
    else:
        o.data.materials[0] = clay_mat

cam_d.type = 'ORTHO'
cam_d.ortho_scale = 1440.0
look_at((0, 0, 0), (0, -2000, 0))
scene.render.filepath = outs['m_side']
bpy.ops.render.render(write_still=True)

cam_d.type = 'PERSP'
cam_d.lens = 58.0
look_at((-20, 0, -5), (-520, -1480, 260))
scene.render.filepath = outs['m_hero']
bpy.ops.render.render(write_still=True)

cam_d.lens = 75.0
look_at((-180, 0, -25), (-320, -860, 100))
scene.render.filepath = outs['m_macro']
bpy.ops.render.render(write_still=True)

cam_d.type = 'ORTHO'
cam_d.ortho_scale = 1440.0
look_at((0, 0, 0), (0, -450, 1800))
scene.render.filepath = outs['m_top']
bpy.ops.render.render(write_still=True)
""",
            encoding="utf-8",
        )

        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(find_blender_exe()), "--background", "--python", str(bpy_script)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        compose_grid_sheet(
            [
                ("1. FULL ASSEMBLED SIDE ELEVATION (True Color Layers + Floating Shards)", open_rgb(Path(outs["c_side"]))),
                ("2. 3/4 ASSEMBLED HERO (Pearl, Gold, Indigo, Ice Blue, Pastel Wing)", open_rgb(Path(outs["c_hero"]))),
                ("3. RECEIVER, GLOWING CYAN STAR, GOLD HALO & 3D FEATHER WING MACRO", open_rgb(Path(outs["c_macro"]))),
                ("4. FACETED SAPPHIRE BUTTPLATE, PORCELAIN STOCK & INDIGO GRIP MACRO", open_rgb(Path(outs["c_stock"]))),
            ],
            out_color_sheet,
            cols=2,
            tile_size=(960, 420),
            title=title + " — FULL-COLOR ASSEMBLED SHOWCASE",
        )
        compose_grid_sheet(
            [
                ("1. SIDE ELEVATION 0° CLAY", open_rgb(Path(outs["m_side"]))),
                ("2. 3/4 RAKING HERO CLAY", open_rgb(Path(outs["m_hero"]))),
                ("3. RECEIVER, STAR & 3D FEATHER WING MACRO", open_rgb(Path(outs["m_macro"]))),
                ("4. TOP/EDGE THICKNESS & BARREL PROFILE", open_rgb(Path(outs["m_top"]))),
            ],
            out_clay_sheet,
            cols=2,
            tile_size=(960, 420),
            title=title + " — HONEST MATTE CLAY AUDIT",
        )


def main() -> None:
    t0 = time.time()
    drive = Path(find_drive_root())
    session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_305_Caitlyn_Rifle_AutoLab"
    rdir = session_dir / "01_Rounds" / "V2_R02"
    rdir.mkdir(parents=True, exist_ok=True)

    print("=== Building MW_305 V2_R02 Pure Analytical 3D Rifle ===")
    parts = build_analytical_rifle_v2_r02()

    main_horiz = batch_union([v for k, v in parts.items() if k not in ("floating_shards", "riser_pins")])
    main_vert = main_horiz.rotate([0.0, -90.0, 0.0])
    bb = main_vert.bounding_box()
    main_vert = main_vert.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    vert_stl = rdir / "MW_305_Rifle_V2_R02.stl"
    export_binary_stl_from_manifold(main_vert, vert_stl, keep_largest_island=True, max_tris=380_000)
    qa = audit_prop_stl(vert_stl)
    print(f"V2_R02 Built in {time.time() - t0:.1f}s | QA:", json.dumps(qa, indent=2))

    color_sheet = rdir / "MW_305_V2_R02_Assembled_Color_Showcase.jpg"
    clay_sheet = rdir / "MW_305_V2_R02_HorizAudit_2x2.jpg"
    print("=== Rendering Bright Full-Color Showcase & Honest Matte Clay Audit ===")
    render_v2_bright_showcase(parts, color_sheet, clay_sheet, title="MW_305 V2_R02 Pure Analytical CAD", samples=40)

    from cosplaydad.labs.autolab.vision_diff import compare_stl_to_concept
    concept_vert = session_dir / "00_MW305_Concept_Vertical_MainBody.png"
    diff_sil = rdir / "V2_R02_diff_sil.jpg"
    sil = compare_stl_to_concept(vert_stl, concept_vert, out_diff_img=diff_sil, title="MW_305 V2_R02 — Silhouette Diff")
    print(f"V2_R02 Sil-IoU={sil['silhouette_iou']:.1f}% | Outer-IoU={sil['outer_envelope_iou']:.1f}% | Void={sil['void_match_score']:.1f}% | Chamfer={sil['chamfer_dist_pct']:.2f}%")
    print("Color Showcase:", color_sheet)
    print("Clay Audit    :", clay_sheet)
    print("Sil Diff      :", diff_sil)


if __name__ == "__main__":
    main()
