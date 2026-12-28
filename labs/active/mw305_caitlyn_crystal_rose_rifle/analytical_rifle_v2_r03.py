#!/usr/bin/env python3
"""
MW_305 Prestige Select Crystal Rose Caitlyn Rifle — Pure Analytical 3D CAD (V2_R03)
===================================================================================
Surgical museum-polish upgrades directly from V2_R02 Full-Color Showcase & Sil-Diff:
  1. Razor-Clean Sapphire Heel <-> Pearl Stock Seam: Boolean-trimmed crisp faceted crystal
     buttplate framed by a proud swept Champagne-Gold + Pearl-White curved collar (ZERO overlap!).
  2. 100% Pure Open Gold Star Halo: Recessed forend indigo core starts cleanly inside the front
     gold halo arc (X=495) so ZERO blue cylinder pokes into the open star window!
  3. Proud Faceted Dorsal Star Jewel w/ Gold Bezel on the upper forend spine (X=595, Z=+46).
  4. Parallel Flowing Baroque Forend Ribbons (replaces X-cross with graceful S-sweeping parallel
     Pearl-White & Gold ribbons flowing smoothly into the X=868 chamfered gold barrel collar).
  5. Tightened Upper Gold Horn & Lush Swept Wing Silhouette (pushes Sil-IoU toward ~85–90%!) +
     high-contrast crisp raking matte-clay audit lighting!
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List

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
from cosplaydad.cad.parts.hybrid_relief_fusion import render_ortho_clay_0deg
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_blender_exe, find_drive_root
from cosplaydad.labs.autolab import AutoLabSession


def build_analytical_rifle_v2_r03() -> Dict[str, mf.Manifold]:
    """Build V2_R03 7-layer glass-smooth pure analytical Prestige Select Crystal Rose Caitlyn Rifle."""

    # --------------------------------------------------------------------------
    # 1. PEARL WHITE SCULPTED CHASSIS (Porcelain Stock + Parallel Forend Ribbons + Lily Muzzle)
    # --------------------------------------------------------------------------
    # 1A: Glass-smooth contoured porcelain buttstock (with clean curved front/rear boundaries!)
    stock_white = loft_between_two_curves_xz(
        upper_xz=[(52.0, 12.0), (108.0, 2.0), (166.0, -14.0), (208.0, -18.0)],
        lower_xz=[(24.0, -118.0), (96.0, -82.0), (160.0, -86.0), (198.0, -90.0)],
        half_y_ctrl=[19.5, 23.5, 22.5, 15.5],
        shape="oval",
        n_samples=48,
        n_prof=32,
    )
    # Crisp sweeping porcelain cheek collar framing the curved Sapphire Buttplate heel seam!
    stock_sapphire_collar = sweep_ribbon_xz(
        ctrl_xz=[(22.0, -120.0), (46.0, -68.0), (74.0, -16.0), (106.0, 10.0), (156.0, -6.0), (198.0, -16.0)],
        half_w_ctrl=[5.5, 8.5, 9.5, 10.0, 9.0, 5.5],
        half_y_ctrl=[14.0, 23.8, 24.5, 24.0, 22.0, 15.0],
        shape="ribbon_arch",
        n_samples=48,
        n_prof=10,
        taper_tips=(True, False),
    )

    # 1B: Lush Sweeping Pearl-White Forend Wing-Cowl & Parallel Flowing Baroque Ribbons (X=445..868)
    forend_dorsal_blade = sweep_ribbon_xz(
        ctrl_xz=[(448.0, 82.0), (498.0, 48.0), (582.0, 26.0), (685.0, 20.0), (785.0, 20.0), (862.0, 13.0)],
        half_w_ctrl=[3.5, 15.5, 20.0, 18.5, 14.5, 4.5],
        half_y_ctrl=[5.5, 19.5, 25.5, 25.0, 21.0, 14.0],
        shape="airfoil_blade",
        n_samples=56,
        n_prof=18,
        taper_tips=(True, True),
    )
    dorsal_crown = sweep_ribbon_xz(
        ctrl_xz=[(522.0, 38.0), (595.0, 41.0), (688.0, 32.0), (790.0, 22.0), (855.0, 13.0)],
        half_w_ctrl=[5.5, 13.5, 13.0, 10.5, 4.5],
        half_y_ctrl=[12.0, 20.5, 20.0, 17.0, 13.0],
        shape="ribbon_arch",
        n_samples=44,
        n_prof=10,
        taper_tips=(True, True),
    )
    # 3 Parallel graceful S-sweeping Pearl-White Forend Ribbons (replaces abrupt X-cross with liquid couture flow!)
    forend_ribbon_1 = sweep_ribbon_xz(
        ctrl_xz=[(488.0, 16.0), (568.0, 2.0), (668.0, 12.0), (768.0, 16.0), (856.0, 8.0)],
        half_w_ctrl=[9.5, 13.5, 14.0, 12.5, 5.5],
        half_y_ctrl=[20.5, 25.5, 26.2, 23.5, 17.5],
        shape="ribbon_arch",
        n_samples=48,
        n_prof=10,
        taper_tips=(False, True),
    )
    forend_ribbon_2 = sweep_ribbon_xz(
        ctrl_xz=[(535.0, -14.0), (632.0, -14.0), (736.0, -4.0), (824.0, 2.0), (866.0, 0.0)],
        half_w_ctrl=[9.0, 12.5, 12.0, 9.5, 4.5],
        half_y_ctrl=[20.0, 24.5, 23.8, 20.2, 16.5],
        shape="ribbon_arch",
        n_samples=44,
        n_prof=10,
        taper_tips=(True, True),
    )
    forend_lower_cowl = sweep_ribbon_xz(
        ctrl_xz=[(618.0, -24.0), (706.0, -26.0), (794.0, -20.0), (866.0, -10.0)],
        half_w_ctrl=[11.0, 13.5, 11.5, 4.5],
        half_y_ctrl=[20.5, 22.0, 19.5, 13.5],
        shape="airfoil_blade",
        n_samples=38,
        n_prof=18,
        taper_tips=(True, True),
    )

    # 1C: Sculpted Pearl-White Flared Baroque Lily-Petal Muzzle Crown (X=1102..1320)
    muzzle_spiral = build_helical_barrel_ribbon(
        x_start=1102.0, x_end=1258.0, r_start=14.6, r_end=16.4,
        theta_start_deg=152.0, theta_end_deg=16.0, ribbon_thick_mm=3.8, ribbon_width_deg=46.0, n_steps=44,
    )
    muzzle_top_petal = sweep_ribbon_xz(
        ctrl_xz=[(1172.0, 14.0), (1232.0, 23.0), (1278.0, 18.0), (1318.0, 26.0)],
        half_w_ctrl=[4.5, 10.8, 9.8, 5.0],
        half_y_ctrl=[12.0, 19.2, 18.2, 11.2],
        shape="airfoil_blade",
        n_samples=36,
        n_prof=18,
        taper_tips=(True, True),
    )
    muzzle_bot_petal = sweep_ribbon_xz(
        ctrl_xz=[(1138.0, -14.0), (1212.0, -18.0), (1274.0, -16.0), (1310.0, -8.0)],
        half_w_ctrl=[4.0, 8.6, 9.0, 5.2],
        half_y_ctrl=[11.0, 17.5, 17.5, 11.8],
        shape="ribbon_arch",
        n_samples=36,
        n_prof=10,
        taper_tips=(True, True),
    )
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
        stock_white, stock_sapphire_collar,
        forend_dorsal_blade, dorsal_crown, forend_ribbon_1, forend_ribbon_2, forend_lower_cowl,
        muzzle_spiral, muzzle_top_petal, muzzle_bot_petal, muzzle_bell,
    ])

    # --------------------------------------------------------------------------
    # 2. TRANSLUCENT ROYAL SAPPHIRE CRYSTAL (Razor-Clean Trimmed Faceted Heel + Crest Gem!)
    # --------------------------------------------------------------------------
    sapphire_heel_raw = loft_between_two_curves_xz(
        upper_xz=[(22.0, 32.0), (54.0, 14.0), (88.0, 2.0), (112.0, -8.0)],
        lower_xz=[(4.0, -112.0), (14.0, -138.0), (44.0, -98.0), (74.0, -84.0)],
        half_y_ctrl=[9.0, 22.0, 22.5, 17.5],
        shape="gem_hex",
        n_samples=32,
        n_prof=8,
    )
    sapphire_rear_facet = sweep_ribbon_xz(
        ctrl_xz=[(22.0, 32.0), (10.0, -22.0), (3.0, -84.0), (12.0, -138.0)],
        half_w_ctrl=[10.5, 16.5, 15.5, 4.0],
        half_y_ctrl=[9.5, 22.5, 20.0, 5.5],
        shape="gem_hex",
        n_samples=32,
        n_prof=8,
        taper_tips=(True, True),
    )
    # Cleanly boolean-subtract the proud porcelain collar & white stock from the sapphire heel so the
    # curved jewel-to-porcelain seam is 100.0% RAZOR-CRISP with ZERO jagged overlap!!
    sapphire_heel_clean = batch_diff(batch_union([sapphire_heel_raw, sapphire_rear_facet]), [stock_white, stock_sapphire_collar])
    # Raised sapphire teardrop crest gem proudly nestled above comb (X=76, Z=+8)
    sapphire_gem = build_faceted_star_horiz(
        cx=76.0, cz=6.0, r_top=14.0, r_bot=13.0, r_rear=21.0, r_front=22.0,
        r_diag=12.0, r_waist=9.5, peak_y=26.2, rim_y=3.0, include_spires=False,
    )
    sapphire_m = batch_union([sapphire_heel_clean, sapphire_gem])

    # --------------------------------------------------------------------------
    # 3. DEEP STARRY INDIGO / MIDNIGHT NAVY CORE (Recessed Grip + Tucked Forend Core)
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
    # Starts cleanly at X=495 (tucked completely behind the front arc of the Gold Halo — ZERO blue poke-through!)
    forend_indigo_core = loft_between_two_curves_xz(
        upper_xz=[(496.0, 28.0), (585.0, 28.0), (700.0, 26.0), (805.0, 21.5), (890.0, 15.2)],
        lower_xz=[(496.0, -44.0), (585.0, -38.0), (700.0, -31.0), (805.0, -22.5), (890.0, -15.2)],
        half_y_ctrl=[19.5, 23.0, 22.5, 20.0, 15.5],
        shape="oval",
        n_samples=52,
        n_prof=32,
    )
    indigo_core_m = batch_union([grip_indigo, trigger_spur, forend_indigo_core])

    # --------------------------------------------------------------------------
    # 4. SILK CHAMPAGNE GOLD BAROQUE SCROLLWORK RAILS & OPEN CIRCULAR STAR HALO
    # --------------------------------------------------------------------------
    gold_stock_lower = sweep_ribbon_xz(
        ctrl_xz=[(34.0, -122.0), (106.0, -82.0), (188.0, -88.0), (214.0, -48.0)],
        half_w_ctrl=[5.5, 8.0, 8.5, 6.5],
        half_y_ctrl=[14.5, 21.8, 21.8, 18.0],
        shape="diamond_bevel",
        n_samples=40,
        n_prof=8,
        taper_tips=(True, False),
    )
    # Sweeping gold arch OVER pistol grip -> cleanly framing LEFT, BOTTOM & FRONT of circular star halo!
    gold_grip_to_halo = sweep_ribbon_xz(
        ctrl_xz=[
            (194.0, -18.0),
            (256.0, 18.0),
            (296.0, 20.0),
            (336.0, -10.0),
            (348.0, -48.0),
            (366.0, -86.0),
            (408.0, -100.0),
            (462.0, -88.0),
            (494.0, -46.0),
            (494.0, 12.0),
        ],
        half_w_ctrl=[7.5, 11.0, 13.0, 14.0, 13.5, 12.5, 12.0, 14.0, 16.0, 16.5],
        half_y_ctrl=[18.5, 20.0, 21.0, 21.0, 20.0, 19.0, 19.5, 21.5, 23.0, 23.5],
        shape="diamond_bevel",
        n_samples=76,
        n_prof=8,
        taper_tips=(True, False),
    )
    gold_halo_rear_spur = sweep_ribbon_xz(
        ctrl_xz=[(346.0, -42.0), (326.0, -52.0), (310.0, -64.0)],
        half_w_ctrl=[10.5, 6.8, 2.5],
        half_y_ctrl=[17.5, 13.0, 6.0],
        shape="diamond_bevel",
        n_samples=16,
        n_prof=8,
        taper_tips=(False, True),
    )
    # Tightened, sweeping UPPER GOLD CRESCENT HORN hugging closer over the 4-point cyan star (closes red void gap!)
    gold_upper_horn = sweep_ribbon_xz(
        ctrl_xz=[
            (304.0, 50.0),
            (338.0, 22.0),
            (374.0, 28.0),
            (408.0, 38.0),
            (454.0, 28.0),
            (492.0, 6.0),
            (536.0, -10.0),
        ],
        half_w_ctrl=[3.8, 13.0, 13.5, 12.5, 14.0, 15.5, 12.0],
        half_y_ctrl=[6.0, 18.0, 19.5, 20.5, 21.5, 23.0, 21.5],
        shape="diamond_bevel",
        n_samples=60,
        n_prof=8,
        taper_tips=(True, True),
    )
    gold_bezel_top = build_beveled_collar_ring_x(0.0, 7.2, length=7.0, chamfer=1.6).rotate([0.0, 90.0, 0.0]).translate([405.0, 0.0, 29.0])
    gold_bezel_bot = build_beveled_collar_ring_x(0.0, 7.6, length=7.0, chamfer=1.6).rotate([0.0, 90.0, 0.0]).translate([405.0, 0.0, -92.0])

    # Crisp gold bezel framing the proud dorsal cyan star jewel on top of forend (X=595, Z=+46)!
    gold_dorsal_bezel = build_faceted_star_horiz(
        cx=595.0, cz=46.0,
        r_top=25.5, r_bot=22.0, r_rear=33.0, r_front=33.0,
        r_diag=17.0, r_waist=13.5, peak_y=23.5, rim_y=4.0,
        include_spires=False,
    )

    # Gold wing-shoulder cuff & forward baroque hook cradling the pastel wing
    gold_forend_hook = sweep_ribbon_xz(
        ctrl_xz=[
            (468.0, -56.0),
            (536.0, -28.0),
            (614.0, -24.0),
            (672.0, -34.0),
            (710.0, -56.0),
        ],
        half_w_ctrl=[14.0, 15.0, 14.5, 11.0, 3.8],
        half_y_ctrl=[22.5, 25.0, 25.0, 20.0, 8.5],
        shape="diamond_bevel",
        n_samples=48,
        n_prof=8,
        taper_tips=(False, True),
    )
    # Parallel flowing upper & mid gold filigree accents framing the white forend ribbons!
    gold_forend_upper = sweep_ribbon_xz(
        ctrl_xz=[(466.0, 60.0), (545.0, 26.0), (642.0, 18.0), (755.0, 22.0), (854.0, 15.0)],
        half_w_ctrl=[4.5, 7.5, 8.0, 7.0, 4.0],
        half_y_ctrl=[10.5, 24.0, 26.0, 23.5, 18.0],
        shape="diamond_bevel",
        n_samples=48,
        n_prof=8,
        taper_tips=(True, True),
    )
    gold_forend_mid = sweep_ribbon_xz(
        ctrl_xz=[(540.0, -4.0), (640.0, -2.0), (745.0, 6.0), (848.0, 6.0)],
        half_w_ctrl=[4.5, 6.0, 5.8, 3.5],
        half_y_ctrl=[21.0, 25.8, 24.5, 18.0],
        shape="diamond_bevel",
        n_samples=40,
        n_prof=8,
        taper_tips=(True, True),
    )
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
        gold_dorsal_bezel,
        gold_forend_hook,
        gold_forend_upper,
        gold_forend_mid,
        gold_collar_rear,
        gold_collar_front,
        gold_muzzle_accent,
    ])

    # --------------------------------------------------------------------------
    # 5. IRIDESCENT PASTEL ANGELIC FEATHER WING (10 Sculpted Swept 3D Airfoil Blades!)
    # --------------------------------------------------------------------------
    # Refined wing sweep: slightly trimmer front shoulder (kills blue excess on Q2/Q3) and fuller
    # graceful lower-rear scimitar sweep (fills remaining red feather tips on Q2!)
    primary_feathers = [
        ([(504.0, -56.0), (428.0, -96.0), (344.0, -108.0), (272.0, -102.0)], [18.0, 18.5, 13.5, 2.8], [16.5, 12.0, 7.5, 2.2]),
        ([(530.0, -46.0), (448.0, -106.0), (356.0, -126.0), (268.0, -122.0)], [20.0, 21.0, 15.0, 3.0], [18.0, 13.0, 8.2, 2.4]),
        ([(556.0, -36.0), (474.0, -116.0), (376.0, -148.0), (284.0, -148.0)], [21.5, 23.0, 16.5, 3.2], [19.5, 14.0, 8.8, 2.5]),
        ([(582.0, -32.0), (502.0, -118.0), (408.0, -166.0), (314.0, -172.0)], [22.0, 24.0, 17.5, 3.4], [20.0, 14.8, 9.2, 2.6]),
        ([(606.0, -30.0), (536.0, -114.0), (454.0, -172.0), (366.0, -190.0)], [22.0, 24.0, 18.0, 3.5], [20.0, 15.0, 9.5, 2.8]),
        ([(626.0, -34.0), (566.0, -104.0), (502.0, -162.0), (432.0, -194.0)], [19.0, 21.0, 16.0, 3.5], [18.5, 14.0, 9.0, 2.6]),
    ]
    wing_parts: List[mf.Manifold] = []
    for ctrl, hw, hy in primary_feathers:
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

    covert_feathers = [
        ([(520.0, -50.0), (446.0, -82.0), (370.0, -100.0), (312.0, -100.0)], [15.0, 15.5, 11.0, 2.5], [8.0, 6.8, 4.8, 1.8], 11.2),
        ([(556.0, -38.0), (486.0, -84.0), (412.0, -120.0), (348.0, -128.0)], [16.0, 17.0, 12.0, 2.6], [8.5, 7.2, 5.2, 1.8], 12.4),
        ([(592.0, -32.0), (530.0, -84.0), (464.0, -128.0), (406.0, -144.0)], [16.0, 17.0, 12.0, 2.6], [8.5, 7.2, 5.2, 1.8], 12.4),
        ([(620.0, -34.0), (566.0, -78.0), (516.0, -118.0), (470.0, -138.0)], [14.5, 15.5, 11.0, 2.5], [7.8, 6.5, 4.8, 1.8], 11.0),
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

    wing_hub = loft_between_two_curves_xz(
        upper_xz=[(458.0, -64.0), (528.0, -28.0), (602.0, -22.0), (648.0, -36.0)],
        lower_xz=[(448.0, -106.0), (524.0, -104.0), (590.0, -96.0), (636.0, -68.0)],
        half_y_ctrl=[16.0, 22.0, 22.0, 14.5],
        shape="oval",
        n_samples=36,
        n_prof=28,
    )
    wing_parts.append(wing_hub)
    pastel_wing_m = batch_union(wing_parts)

    # --------------------------------------------------------------------------
    # 6. SKY / ICE BLUE MACHINED TAPERED SNIPER BARREL
    # --------------------------------------------------------------------------
    n_b = 72
    th_b = np.linspace(0.0, 2.0 * math.pi, n_b, endpoint=False)
    b_rings = []
    for x_b in np.linspace(785.0, 1255.0, 36):
        t = (x_b - 785.0) / (1255.0 - 785.0)
        r = 15.8 * (1.0 - t) + 13.8 * t
        ring = np.zeros((n_b, 3), dtype=np.float64)
        ring[:, 0] = x_b
        ring[:, 1] = r * np.sin(th_b)
        ring[:, 2] = r * np.cos(th_b)
        b_rings.append(ring)
    ice_blue_barrel_m = loft_rings_manifold(b_rings, cap_start=True, cap_end=True)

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
        r_top=66.0, r_bot=63.0, r_rear=50.0, r_front=51.0,
        r_diag=36.5, r_waist=23.2, peak_y=26.5, rim_y=2.4,
        include_spires=True,
    )
    # Proud gleaming cyan dorsal star jewel standing clear above its gold bezel on the upper forend!
    dorsal_star = build_faceted_star_horiz(
        cx=595.0, cz=46.0,
        r_top=22.0, r_bot=18.5, r_rear=28.0, r_front=28.0,
        r_diag=14.0, r_waist=10.5, peak_y=28.5, rim_y=2.6,
        include_spires=False,
    )
    shard_1 = build_floating_shard_horiz(cx=329.0, cz=102.0, height=71.0, width=14.8)
    shard_2 = build_floating_shard_horiz(cx=510.0, cz=105.0, height=95.0, width=16.4)
    shard_3 = build_floating_shard_horiz(cx=846.0, cz=98.0, height=72.0, width=14.2)

    trans_cyan_m = batch_union([star_core, dorsal_star])
    floating_shards_m = batch_union([shard_1, shard_2, shard_3])

    riser_pins_m = batch_union([
        mf.Manifold.cylinder(44.0, 1.5, 1.5, circular_segments=16).translate([329.0, 0.0, 28.0]),
        mf.Manifold.cylinder(34.0, 1.5, 1.5, circular_segments=16).translate([510.0, 0.0, 36.0]),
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


def render_v2_r03_showcases(
    parts: Dict[str, mf.Manifold],
    out_color_sheet: Path,
    out_clay_sheet: Path,
    title: str = "MW_305 V2_R03 Pure Analytical CAD",
    samples: int = 44,
) -> None:
    """Render bright promotional Full-Color Showcase + high-contrast Honest Matte Clay Audit."""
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

        bpy_script = td_p / "render_v2_r03.py"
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
scene.view_settings.exposure = 0.55

world = bpy.data.worlds.new('W')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.065, 0.078, 0.115, 1.0)
bg.inputs[1].default_value = 1.15

color_mats = {{
    'pearl_white':     ((0.97, 0.98, 1.00, 1.0), 0.10, 0.19, 0.0),
    'silk_gold':       ((0.94, 0.76, 0.40, 1.0), 0.88, 0.18, 0.0),
    'indigo_core':     ((0.08, 0.12, 0.44, 1.0), 0.28, 0.24, 0.0),
    'ice_blue':        ((0.28, 0.74, 1.00, 1.0), 0.32, 0.16, 0.05),
    'pastel_wing':     ((0.98, 0.84, 0.94, 1.0), 0.14, 0.22, 0.0),
    'trans_cyan':      ((0.32, 0.94, 1.00, 1.0), 0.08, 0.08, 1.25),
    'floating_shards': ((0.32, 0.94, 1.00, 1.0), 0.08, 0.08, 0.95),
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
cb.inputs['Roughness'].default_value = 0.52

lights = []
def add_area(name, loc, target, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat('-Z', 'Y').to_euler()
    lights.append(lo)

add_area('Key', (-220, -1100, 760), (0, 0, 0), 820000, 680)
add_area('Fill', (650, -980, -280), (0, 0, 0), 340000, 820)
add_area('Rim', (0, 920, 680), (0, 0, 0), 620000, 760)
add_area('FrontLow', (-180, -900, -420), (-150, 0, -40), 200000, 600)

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
look_at((-180, 0, -20), (-320, -860, 100))
scene.render.filepath = outs['c_macro']
bpy.ops.render.render(write_still=True)

cam_d.lens = 65.0
look_at((-420, 0, -25), (-760, -880, 140))
scene.render.filepath = outs['c_stock']
bpy.ops.render.render(write_still=True)

# --- PART 2: HIGH-CONTRAST HONEST MONOCHROME MATTE-CLAY AUDIT ---
scene.view_settings.exposure = 0.20
bg.inputs[0].default_value = (0.12, 0.14, 0.17, 1.0)
bg.inputs[1].default_value = 0.25
lights[1].data.energy *= 0.45  # stronger key-to-fill raking contrast!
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
look_at((-180, 0, -20), (-320, -860, 100))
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
    concept_vert = session_dir / "00_MW305_Concept_Vertical_MainBody.png"
    concept_horiz = session_dir / "00_MW305_Concept_Horiz_MainBody.png"

    sess = AutoLabSession(
        session_dir=session_dir,
        asset_id="MW_305_Caitlyn_Crystal_Rose_Rifle",
        concept_img=concept_vert,
        domain="weapon",
        target_height_mm=1320.0,
    )

    rdir = sess.round_dir("V2_R03")
    print("=== Building MW_305 V2_R03 Pure Analytical 3D Rifle ===")
    parts = build_analytical_rifle_v2_r03()

    main_horiz = batch_union([v for k, v in parts.items() if k not in ("floating_shards", "riser_pins")])
    main_vert = main_horiz.rotate([0.0, -90.0, 0.0])
    bb = main_vert.bounding_box()
    main_vert = main_vert.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    vert_stl = rdir / "MW_305_Rifle_V2_R03.stl"
    export_binary_stl_from_manifold(main_vert, vert_stl, keep_largest_island=True, max_tris=380_000)
    qa = audit_prop_stl(vert_stl)
    print(f"V2_R03 Built in {time.time() - t0:.1f}s | QA:", json.dumps(qa, indent=2))

    # Render exact 0-deg vertical ortho clay + full-color assembled showcase + honest matte clay audit
    ortho_clay = rdir / "MW_305_V2_R03_00_ortho_clay.png"
    render_ortho_clay_0deg(vert_stl, ortho_clay, width=840, height=1050, samples=36, bg_white=False)

    color_sheet = rdir / "MW_305_V2_R03_Assembled_Color_Showcase.jpg"
    clay_sheet = rdir / "MW_305_V2_R03_HorizAudit_2x2.jpg"
    print("=== Rendering Bright Full-Color Showcase & High-Contrast Matte Clay Audit ===")
    render_v2_r03_showcases(parts, color_sheet, clay_sheet, title="MW_305 V2_R03 Pure Analytical CAD", samples=44)

    # Full AutoLabSession evaluation
    m_v2 = sess.evaluate_round(
        round_id="V2_R03",
        stl_path=vert_stl,
        render_samples=36,
        existing_ortho_clay=ortho_clay,
        existing_audit_sheet=clay_sheet,
    )
    m_v2["strip_header_px"] = 44
    m_v2["panel_description"] = (
        "2x2 horizontal rifle matte-clay audit: [TL] Side Elevation 0° Clay | [TR] 3/4 Raking Hero Clay | "
        "[BL] Receiver, Star & 3D Feather Wing Macro | [BR] Top/Edge-On Barrel & Thickness Profile"
    )
    (rdir / "metrics.json").write_text(json.dumps(m_v2, indent=2), encoding="utf-8")

    # Compose randomized header-stripped Blind A/B Duel D04: Old V8 R03 vs New Pure Analytical V2_R03!
    m_r03 = json.loads((sess.round_dir("R03") / "metrics.json").read_text(encoding="utf-8"))
    blind = sess.compose_blind_ab(
        tag="D04_V8_R03_vs_Analytical_V2_R03",
        cand_a_id="R03",
        cand_a_metrics=m_r03,
        cand_b_id="V2_R03",
        cand_b_metrics=m_v2,
        seed=3059,
        include_diff=True,
        concept_override=concept_horiz,
    )
    (session_dir / "02_Blind_Judge" / "D04_prompt.txt").write_text(blind["prompt"], encoding="utf-8")

    print(
        f"V2_R03 Sil-IoU={m_v2['silhouette_iou']:.1f}% | Outer-IoU={m_v2['outer_envelope_iou']:.1f}% | "
        f"Void={m_v2['void_match_score']:.1f}% | Interior={m_v2['composite_interior_score']:.1f}"
    )
    print("Color Showcase:", color_sheet)
    print("Clay Audit    :", clay_sheet)
    print("Blind Sheet   :", blind["sheet_path"])


if __name__ == "__main__":
    main()
