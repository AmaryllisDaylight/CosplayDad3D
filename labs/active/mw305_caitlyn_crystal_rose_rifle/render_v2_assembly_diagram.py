#!/usr/bin/env python3
"""
MW_305 Prestige Select Crystal Rose Caitlyn Rifle — Color-Coded Assembled & Exploded Assembly Diagram
=====================================================================================================
Builds every individual V2_R04 printable STL part in exact native world-space coordinates, assigns each
part a high-contrast distinct color (zero neighboring parts share a hue!), renders BOTH:
  1. TOP PANEL:    Fully Assembled Rifle (distinct color per individual part + crisp non-crossing callouts)
  2. BOTTOM PANEL: Exploded Mechanical Assembly View (every part pulled along its real insertion vector,
                   showing all 5 octagonal alignment pegs, hexagonal mid-barrel takedown joint + lock pin,
                   dovetail wing tenons, hollow 2-half LED star clamshells, battery hatch, 1/2" internal
                   reinforcement spine rod, and 3mm acrylic floating shard risers!)
  3. LEGEND KEY:   Complete color-swatch lookup mapping every Part ID -> Name, Plate #, and Filament Color.

Saves to Drive (`08_Build_Guide/` & `01_4Pose_Turnarounds/`).
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from analytical_rifle_v2 import (
    build_beveled_collar_ring_x,
    build_faceted_star_horiz,
)
from analytical_rifle_v2_r04 import build_analytical_rifle_v2_r04
from build_mw305_v2_cosplay_kit import (
    BARREL_SPIGOT_R_FEMALE,
    BARREL_SPIGOT_R_MALE,
    BZ,
    HEX_TAKEDOWN_LEN,
    HEX_TAKEDOWN_R_FEMALE,
    HEX_TAKEDOWN_R_MALE,
    LOCK_PIN_HOLE_R,
    LOCK_PIN_MALE_R,
    PEG_HALF_LEN,
    PEG_R_FEMALE,
    PEG_R_MALE,
    ROD_BORE_R,
    SHARD_PIN_R,
    WIRE_TUNNEL_R,
    box_x_slab,
    dilate_xy_z,
    keep_main_island,
    make_hex_prism_x,
    make_oct_peg_x,
)
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_blender_exe, find_drive_root


def hex_to_rgba(h: str) -> Tuple[float, float, float, float]:
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    # sRGB -> linear approximation for Blender Principled BSDF
    return (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)


def hex_to_rgb255(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def build_world_shard_pair(cx: float, z_bot: float, height_mm: float, width_mm: float, base_r: float) -> mf.Manifold:
    """Assembled floating crystal shard at exact world position (cx, 0, z_bot..z_bot+h)."""
    n = 8
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    rx = 0.5 * width_mm
    ry = 0.45 * width_mm
    z_waist = 0.46 * height_mm
    profile = [
        (0.0, base_r * 0.85, base_r * 0.85),
        (5.0, base_r * 1.05, base_r * 1.02),
        (16.0, rx * 0.78, ry * 0.78),
        (z_waist, rx, ry),
        (height_mm - 5.0, 2.2, 1.9),
        (height_mm, 0.70, 0.60),
    ]
    rings = []
    for z, a, b in profile:
        ring = np.zeros((n, 3), dtype=np.float64)
        ring[:, 0] = a * np.cos(th)
        ring[:, 1] = b * np.sin(th)
        ring[:, 2] = z
        rings.append(ring)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True).translate([cx, 0.0, z_bot])


def build_v2_world_parts() -> Dict[str, mf.Manifold]:
    """Build EVERY individual printable V2_R04 part in exact native assembled rifle coordinates (X=0..1320, Z=BZ)."""
    layers = build_analytical_rifle_v2_r04()
    sapphire = layers["sapphire"]
    pearl_white = layers["pearl_white"]
    indigo_core = layers["indigo_core"]
    silk_gold = layers["silk_gold"]
    pastel_wing = layers["pastel_wing"]
    ice_blue = layers["ice_blue"]

    rod_bore = (
        mf.Manifold.cylinder(790.0, ROD_BORE_R, ROD_BORE_R, circular_segments=36)
        .rotate([0.0, 90.0, 0.0])
        .translate([484.0, 0.0, BZ])
    )
    shard_sock_1 = mf.Manifold.cylinder(34.0, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).translate([340.0, 0.0, 18.0])
    shard_sock_2 = mf.Manifold.cylinder(42.0, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).translate([510.0, 0.0, 32.0])
    shard_sock_3 = mf.Manifold.cylinder(30.0, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).translate([846.0, 0.0, 13.0])

    # 1. Sapphire Buttplate (07A)
    diag_tilt_deg = 26.0
    sapphire_halfspace = (
        mf.Manifold.cube([320.0, 180.0, 400.0], center=False)
        .translate([-320.0, -90.0, -200.0])
        .rotate([0.0, +diag_tilt_deg, 0.0])
        .translate([62.0, 0.0, -52.0])
    )
    butt_solid_all = batch_union([sapphire, pearl_white ^ box_x_slab(-10.0, 120.0)])
    peg_local_s = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-PEG_HALF_LEN - 0.5, 0.0, 0.0])
    peg_local_w = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-0.5, 0.0, 0.0])
    peg_world_s = peg_local_s.rotate([0.0, +diag_tilt_deg, 0.0]).translate([62.0, 0.0, -52.0])
    peg_world_w = peg_local_w.rotate([0.0, +diag_tilt_deg, 0.0]).translate([62.0, 0.0, -52.0])
    p_07A = keep_main_island((butt_solid_all ^ sapphire_halfspace) - peg_world_s)

    # 2. Stock Porcelain Body (01A)
    stock_white_zone = (pearl_white ^ box_x_slab(-10.0, 204.0)) - sapphire_halfspace
    gold_stock_rail_zone = dilate_xy_z(silk_gold ^ box_x_slab(0.0, 204.0, z0=-150.0, z1=-32.0), 0.22)
    grip_peg_204 = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([204.0 - PEG_HALF_LEN - 0.5, 0.0, -48.0])
    p_01A = keep_main_island(batch_diff(stock_white_zone, [peg_world_w, grip_peg_204, gold_stock_rail_zone]))

    # 3. Grip Ergonomic Core (03A)
    p_grip_raw = keep_main_island(indigo_core ^ box_x_slab(204.0, 336.0))
    gold_grip_arch_zone = dilate_xy_z(silk_gold ^ box_x_slab(190.0, 344.0), 0.22)
    peg_grip_rear = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([203.0, 0.0, -48.0])
    peg_grip_front = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([328.0 - PEG_HALF_LEN - 0.5, 0.0, -24.0])
    p_03A = keep_main_island(batch_diff(p_grip_raw, [gold_grip_arch_zone, peg_grip_rear, peg_grip_front]))

    # 4. Receiver Gold Halo Frame (02A)
    halo_gold_raw = keep_main_island(silk_gold ^ box_x_slab(294.0, 536.0, z0=-130.0, z1=80.0))
    top_spire_sock = mf.Manifold.cylinder(30.0, 3.42, 3.42, circular_segments=36).translate([405.0, 0.0, 22.0])
    bot_spire_sock = mf.Manifold.cylinder(28.0, 3.42, 3.42, circular_segments=36).translate([405.0, 0.0, -112.0])
    bay_w, bay_h, bay_d = 24.0, 24.0, 14.0
    bay_cx, bay_cz = 480.0, -56.0
    bay_chamber = mf.Manifold.cube([bay_w, bay_d + 25.0, bay_h], center=False).translate([bay_cx - 12.0, 6.0, bay_cz - 12.0])
    bay_lip = mf.Manifold.cube([bay_w + 3.0, 22.0, bay_h + 3.0], center=False).translate([bay_cx - 13.5, 16.5, bay_cz - 13.5])
    dx_w, dz_w = bay_cx - 405.0, bay_cz - (-96.0)
    w_len = math.hypot(dx_w, dz_w) + 12.0
    w_ang = math.degrees(math.atan2(dx_w, dz_w))
    wire_tunnel = mf.Manifold.cylinder(w_len, WIRE_TUNNEL_R, WIRE_TUNNEL_R, circular_segments=20).rotate([0.0, w_ang, 0.0]).translate([405.0, 0.0, -96.0])
    peg_halo_grip = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([327.0, 0.0, -24.0])
    wing_mortise_halo = mf.Manifold.cube([32.0, 14.44, 18.0], center=False).translate([488.0, -7.22, -72.0])
    p_02A = keep_main_island(
        batch_diff(
            halo_gold_raw,
            [rod_bore, shard_sock_1, top_spire_sock, bot_spire_sock, bay_chamber, bay_lip, wire_tunnel, peg_halo_grip, wing_mortise_halo],
        )
    )

    # 5. Gold Rails & Collar (02B, 02C, 02D) — exact zero-overlap trims!
    p_02B = keep_main_island((silk_gold ^ box_x_slab(24.0, 204.0, z0=-145.0, z1=-32.0)) - sapphire_halfspace)
    p_02C = keep_main_island(silk_gold ^ box_x_slab(194.0, 294.0, z0=-22.0, z1=36.0))
    p_02D = keep_main_island(
        build_beveled_collar_ring_x(x_c=872.0, r_outer=20.6, length=15.0, chamfer=1.8).translate([0.0, 0.0, BZ])
        - mf.Manifold.cylinder(30.0, 16.05, 16.05, circular_segments=64).rotate([0.0, 90.0, 0.0]).translate([857.0, 0.0, BZ])
    )
    collar_rebate_cutter = (
        mf.Manifold.cylinder(15.4, 24.0, 24.0, circular_segments=64)
        .rotate([0.0, 90.0, 0.0])
        .translate([864.3, 0.0, BZ])
        - mf.Manifold.cylinder(17.0, 15.83, 15.83, circular_segments=64)
        .rotate([0.0, 90.0, 0.0])
        .translate([863.5, 0.0, BZ])
    )

    # 6. Forend Indigo Core Rear & Front (03B, 03C)
    gold_fore_clear = dilate_xy_z(silk_gold ^ box_x_slab(480.0, 538.0), 0.22)
    fore_indigo_r_raw = keep_main_island((indigo_core ^ box_x_slab(496.0, 684.0)) - gold_fore_clear)
    peg_fore_684_r = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([684.0 - PEG_HALF_LEN - 0.5, 0.0, -16.5])
    wing_mortise_fore = mf.Manifold.cube([34.0, 14.44, 18.0], center=False).translate([548.0, -7.22, -46.0])
    p_03B = keep_main_island(batch_diff(fore_indigo_r_raw, [rod_bore, peg_fore_684_r, wing_mortise_fore]))

    fore_indigo_f_raw = keep_main_island(indigo_core ^ box_x_slab(684.0, 872.0))
    peg_fore_684_f = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([683.0, 0.0, -16.5])
    hex_sock_872 = make_hex_prism_x(HEX_TAKEDOWN_R_FEMALE, HEX_TAKEDOWN_LEN + 2.5, lead_chamfer=0.5).translate(
        [872.0 - HEX_TAKEDOWN_LEN - 0.5, 0.0, BZ]
    )
    lock_hole_860 = (
        mf.Manifold.cylinder(80.0, LOCK_PIN_HOLE_R, LOCK_PIN_HOLE_R, circular_segments=24)
        .rotate([90.0, 0.0, 0.0])
        .translate([860.0, 40.0, BZ - 9.5])
    )
    p_03C = keep_main_island(batch_diff(fore_indigo_f_raw, [rod_bore, shard_sock_3, peg_fore_684_f, hex_sock_872, lock_hole_860, collar_rebate_cutter]))

    # 7. Pearl White Forend Cowl & Shroud (01B, 01C)
    indigo_fore_clear = dilate_xy_z(indigo_core ^ box_x_slab(438.0, 876.0), 0.22)
    gold_cowl_clear = dilate_xy_z(silk_gold ^ box_x_slab(438.0, 540.0), 0.22)
    fore_white_all = batch_diff(
        pearl_white ^ box_x_slab(438.0, 874.0),
        [indigo_fore_clear, gold_cowl_clear, rod_bore, shard_sock_2, shard_sock_3, collar_rebate_cutter],
    )
    p_01B = keep_main_island(fore_white_all ^ box_x_slab(438.0, 684.0))
    p_01C = keep_main_island(fore_white_all ^ box_x_slab(684.0, 874.0))

    # 8. Ice Blue Barrel Rear & Front (04A, 04B) + Muzzle Lily Crown (01D)
    bar_r_raw = keep_main_island(ice_blue ^ box_x_slab(872.0, 981.0))
    hex_spigot_872 = (
        make_hex_prism_x(HEX_TAKEDOWN_R_MALE, HEX_TAKEDOWN_LEN + 2.0, lead_chamfer=1.8)
        .rotate([0.0, 180.0, 0.0])
        .translate([874.0, 0.0, BZ])
    )
    p_04A = keep_main_island(batch_diff(batch_union([bar_r_raw, hex_spigot_872]), [rod_bore, lock_hole_860]))

    bar_f_raw = keep_main_island(ice_blue ^ box_x_slab(981.0, 1102.0))
    spigot_1102_male = (
        mf.Manifold.cylinder(12.0, BARREL_SPIGOT_R_MALE, BARREL_SPIGOT_R_MALE - 0.6, circular_segments=36)
        .rotate([0.0, 90.0, 0.0])
        .translate([1102.0, 0.0, BZ])
    )
    p_04B = keep_main_island(batch_diff(batch_union([bar_f_raw, spigot_1102_male]), [rod_bore]))

    muzzle_all = batch_union([pearl_white ^ box_x_slab(1102.0, 1340.0), ice_blue ^ box_x_slab(1102.0, 1340.0)])
    spigot_1102_fem = (
        mf.Manifold.cylinder(14.0, BARREL_SPIGOT_R_FEMALE, BARREL_SPIGOT_R_FEMALE, circular_segments=36)
        .rotate([0.0, 90.0, 0.0])
        .translate([1101.0, 0.0, BZ])
    )
    p_01D = keep_main_island(batch_diff(muzzle_all, [rod_bore, spigot_1102_fem]))

    # 9. Feather Wing Rear & Front (05A, 05B)
    wing_clean = batch_diff(
        pastel_wing,
        [dilate_xy_z(silk_gold ^ box_x_slab(280.0, 620.0), 0.22), dilate_xy_z(indigo_core ^ box_x_slab(480.0, 665.0), 0.22)],
    )
    wing_tenon_halo = mf.Manifold.cube([31.4, 14.0, 17.4], center=False).translate([488.3, -7.0, -71.7])
    wing_tenon_fore = mf.Manifold.cube([33.4, 14.0, 17.4], center=False).translate([548.3, -7.0, -45.7])
    peg_wing_480_l = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([480.0 - PEG_HALF_LEN - 0.5, 0.0, -126.0])
    peg_wing_480_r = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([479.0, 0.0, -126.0])
    p_05A = keep_main_island((wing_clean ^ box_x_slab(240.0, 480.0)) - peg_wing_480_l)
    p_05B = keep_main_island(batch_union([wing_clean ^ box_x_slab(480.0, 665.0), wing_tenon_halo, wing_tenon_fore]) - peg_wing_480_r)

    # 10. Hollow LED Star Clamshells (06A Front -Y, 06B Back +Y) at (405, 0, -31)
    star_outer = build_faceted_star_horiz(
        cx=405.0, cz=-31.0,
        r_top=68.0, r_bot=65.0, r_rear=49.5, r_front=50.5,
        r_diag=33.5, r_waist=19.8, peak_y=26.5, rim_y=2.2,
        include_spires=True,
    )
    star_cav = build_faceted_star_horiz(
        cx=405.0, cz=-31.0,
        r_top=52.0, r_bot=50.0, r_rear=37.0, r_front=38.0,
        r_diag=24.0, r_waist=15.0, peak_y=24.7, rim_y=0.05,
        include_spires=False,
    )
    star_hollow = star_outer - star_cav
    p_06A = keep_main_island(star_hollow ^ mf.Manifold.cube([260.0, 80.0, 260.0], center=False).translate([275.0, -80.0, -161.0]))
    p_06B = keep_main_island(star_hollow ^ mf.Manifold.cube([260.0, 80.0, 260.0], center=False).translate([275.0, 0.0, -161.0]))

    # 11. Dorsal Star Jewel Bezels (06C) on both ±Y sides at (595, ±18, 48)
    d_star = build_faceted_star_horiz(
        cx=0.0, cz=0.0,
        r_top=19.0, r_bot=16.0, r_rear=23.5, r_front=23.5,
        r_diag=11.5, r_waist=8.5, peak_y=11.5, rim_y=1.6,
        include_spires=False,
    )
    d_pos = d_star ^ mf.Manifold.cube([100.0, 40.0, 100.0], center=False).translate([-50.0, 0.0, -50.0])
    d_neg = d_star ^ mf.Manifold.cube([100.0, 40.0, 100.0], center=False).translate([-50.0, -40.0, -50.0])
    p_06C_L = d_neg.translate([595.0, -18.0, 48.0])
    p_06C_R = d_pos.translate([595.0, +18.0, 48.0])

    # 12. 3 Floating Crystal Shards (06D, 06E, 06F) + 3mm clear acrylic riser rods
    p_06D = build_world_shard_pair(340.0, 74.0, 71.0, 14.8, 4.6)
    p_06E = build_world_shard_pair(510.0, 84.0, 95.0, 16.4, 5.0)
    p_06F = build_world_shard_pair(846.0, 62.0, 72.0, 14.2, 4.6)
    p_acrylic_1 = mf.Manifold.cylinder(60.0, 1.5, 1.5, circular_segments=20).translate([340.0, 0.0, 22.0])
    p_acrylic_2 = mf.Manifold.cylinder(58.0, 1.5, 1.5, circular_segments=20).translate([510.0, 0.0, 36.0])
    p_acrylic_3 = mf.Manifold.cylinder(54.0, 1.5, 1.5, circular_segments=20).translate([846.0, 0.0, 16.0])

    # 13. Hardware: Battery Hatch (02E), Takedown Lock Pin (02F), 5x Alignment Key Pegs (02G_1..5), 1/2" Rod
    hatch_outer = mf.Manifold.cube([bay_w + 2.56, 2.2, bay_h + 2.56], center=False).translate([bay_cx - 0.5 * (bay_w + 2.56), 19.0, bay_cz - 0.5 * (bay_h + 2.56)])
    hatch_plug = mf.Manifold.cube([bay_w - 0.44, 4.6, bay_h - 0.44], center=False).translate([bay_cx - 0.5 * (bay_w - 0.44), 14.8, bay_cz - 0.5 * (bay_h - 0.44)])
    p_02E = batch_union([hatch_outer, hatch_plug])

    pin_shaft = mf.Manifold.cylinder(44.0, LOCK_PIN_MALE_R, LOCK_PIN_MALE_R * 0.94, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([860.0, 22.0, BZ - 9.5])
    pin_tab = mf.Manifold.cube([5.2, 9.0, 14.0], center=False).translate([860.0 - 2.6, -26.0, BZ - 9.5 - 7.0])
    p_02F = batch_union([pin_shaft, pin_tab])

    peg_base = make_oct_peg_x(PEG_R_MALE, 2.0 * PEG_HALF_LEN, chamfer=1.6).translate([-PEG_HALF_LEN, 0.0, 0.0])
    p_03D_1 = peg_base.rotate([0.0, +diag_tilt_deg, 0.0]).translate([62.0, 0.0, -52.0])
    p_03D_2 = peg_base.translate([204.0, 0.0, -48.0])
    p_03D_3 = peg_base.translate([328.0, 0.0, -24.0])
    p_03D_4 = peg_base.translate([480.0, 0.0, -126.0])
    p_03D_5 = peg_base.translate([684.0, 0.0, -16.5])

    # 1/2" (12.7 mm) continuous structural reinforcement rod (784 mm long, X=486..1270!)
    p_rod = (
        mf.Manifold.cylinder(784.0, 6.35, 6.35, circular_segments=32)
        .rotate([0.0, 90.0, 0.0])
        .translate([486.0, 0.0, BZ])
    )

    return {
        "07A": p_07A,
        "01A": p_01A,
        "02B": p_02B,
        "03A": p_03A,
        "02C": p_02C,
        "02A": p_02A,
        "06A": p_06A,
        "06B": p_06B,
        "02E": p_02E,
        "05A": p_05A,
        "05B": p_05B,
        "03B": p_03B,
        "03C": p_03C,
        "01B": p_01B,
        "01C": p_01C,
        "06C_L": p_06C_L,
        "06C_R": p_06C_R,
        "02D": p_02D,
        "02F": p_02F,
        "04A": p_04A,
        "04B": p_04B,
        "01D": p_01D,
        "06D": p_06D,
        "06E": p_06E,
        "06F": p_06F,
        "03D_1": p_03D_1,
        "03D_2": p_03D_2,
        "03D_3": p_03D_3,
        "03D_4": p_03D_4,
        "03D_5": p_03D_5,
        "ROD": p_rod,
        "ACR_1": p_acrylic_1,
        "ACR_2": p_acrylic_2,
        "ACR_3": p_acrylic_3,
    }


# 25+ high-contrast non-neighboring CAD colors + Legend metadata + Real Exploded Vectors (dx, dy, dz)
PART_META: List[Dict[str, Any]] = [
    {"id": "07A",   "label": "07A", "name": "Sapphire Buttplate",       "plate": "P8 Sapphire",    "hex": "#1D4ED8", "exp": (-140,   0,  -30), "band": "top", "show_asm": True},
    {"id": "01A",   "label": "01A", "name": "Stock Porcelain Body",     "plate": "P1 Pearl White", "hex": "#EF4444", "exp": ( -45,   0,    0), "band": "top", "show_asm": True},
    {"id": "02B",   "label": "02B", "name": "Stock Lower Gold Rail",    "plate": "P2 Silk Gold",   "hex": "#FACC15", "exp": ( -45,   0, -105), "band": "bot", "show_asm": True},
    {"id": "03A",   "label": "03A", "name": "Ergonomic Grip Core",      "plate": "P3 Indigo",      "hex": "#8B5CF6", "exp": (  35,   0,    0), "band": "bot", "show_asm": True},
    {"id": "02C",   "label": "02C", "name": "Grip Upper Gold Arch",     "plate": "P2 Silk Gold",   "hex": "#84CC16", "exp": (  35,   0,  +95), "band": "top", "show_asm": True},
    {"id": "02A",   "label": "02A", "name": "Receiver Gold Halo Frame", "plate": "P2 Silk Gold",   "hex": "#F97316", "exp": ( 120,   0,    0), "band": "top", "show_asm": True},
    {"id": "06A",   "label": "06A", "name": "LED Star Diffuser Front",  "plate": "P6 Trans Cyan",  "hex": "#06B6D4", "exp": (  95, -95,  -45), "band": "bot", "show_asm": True},
    {"id": "06B",   "label": "06B", "name": "LED Star Diffuser Back",   "plate": "P6 Trans Cyan",  "hex": "#0D9488", "exp": ( 145, +95,  +55), "band": "top", "show_asm": False},
    {"id": "02E",   "label": "02E", "name": "CR2032 Battery Hatch",     "plate": "P2 Silk Gold",   "hex": "#EC4899", "exp": ( 155, -25,  -90), "band": "bot", "show_asm": False},
    {"id": "05A",   "label": "05A", "name": "Feather Wing Rear Plumes", "plate": "P5 Pastel Wing", "hex": "#D946EF", "exp": (  60,   0, -185), "band": "bot", "show_asm": True},
    {"id": "05B",   "label": "05B", "name": "Feather Wing Front Root",  "plate": "P5 Pastel Wing", "hex": "#FB7185", "exp": ( 200,   0, -185), "band": "bot", "show_asm": True},
    {"id": "03B",   "label": "03B", "name": "Forend Spine Core Rear",   "plate": "P3 Indigo",      "hex": "#10B981", "exp": ( 215,   0,    0), "band": "bot", "show_asm": True},
    {"id": "03C",   "label": "03C", "name": "Forend Spine Front (Hex)", "plate": "P3 Indigo",      "hex": "#0EA5E9", "exp": ( 315,   0,    0), "band": "bot", "show_asm": True},
    {"id": "01B",   "label": "01B", "name": "Forend Dorsal Cowl Rear",  "plate": "P1 Pearl White", "hex": "#2DD4BF", "exp": ( 215,   0, +118), "band": "top", "show_asm": True},
    {"id": "01C",   "label": "01C", "name": "Forend Front Shroud",      "plate": "P1 Pearl White", "hex": "#F59E0B", "exp": ( 315,   0, +118), "band": "top", "show_asm": True},
    {"id": "06C_L", "label": "06C", "name": "Dorsal Star Jewels (x2)",  "plate": "P6 Trans Cyan",  "hex": "#A3E635", "exp": ( 215, -35, +185), "band": "top", "show_asm": True},
    {"id": "06C_R", "label": "",    "name": "",                         "plate": "",               "hex": "#A3E635", "exp": ( 215, +35, +185), "band": "top", "show_asm": False},
    {"id": "02D",   "label": "02D", "name": "Takedown Gold Collar",     "plate": "P2 Silk Gold",   "hex": "#DC2626", "exp": ( 395,   0,    0), "band": "top", "show_asm": True},
    {"id": "02F",   "label": "02F", "name": "Takedown Lock Pin",        "plate": "P2 Silk Gold",   "hex": "#E879F9", "exp": ( 355, -18,  -88), "band": "bot", "show_asm": False},
    {"id": "04A",   "label": "04A", "name": "Barrel Rear + Hex Spigot", "plate": "P4 Ice Blue",    "hex": "#6366F1", "exp": ( 460,   0,    0), "band": "top", "show_asm": True},
    {"id": "04B",   "label": "04B", "name": "Barrel Front + Spigot",    "plate": "P4 Ice Blue",    "hex": "#14B8A6", "exp": ( 550,   0,    0), "band": "bot", "show_asm": True},
    {"id": "01D",   "label": "01D", "name": "Muzzle Lily Crown",        "plate": "P1 Pearl White", "hex": "#FB923C", "exp": ( 640,   0,    0), "band": "top", "show_asm": True},
    {"id": "06D",   "label": "06D", "name": "Floating Shard 1 (x2)",    "plate": "P7 Trans Cyan",  "hex": "#38BDF8", "exp": ( 120,   0,  +75), "band": "top", "show_asm": True},
    {"id": "06E",   "label": "06E", "name": "Floating Shard 2 (x2)",    "plate": "P7 Trans Cyan",  "hex": "#34D399", "exp": ( 215,   0, +165), "band": "top", "show_asm": True},
    {"id": "06F",   "label": "06F", "name": "Floating Shard 3 (x2)",    "plate": "P7 Trans Cyan",  "hex": "#A78BFA", "exp": ( 315,   0, +145), "band": "top", "show_asm": True},
    # 5 Octagonal Alignment Key Pegs (03D — Solid Indigo PLA+, NOT Silk!) placed cleanly between mating halves in Exploded View!
    {"id": "03D_1", "label": "03D", "name": "Solid Key Pegs (x5, 100%)", "plate": "P3 Indigo PLA+", "hex": "#FEF08A", "exp": ( -92,   0,  -15), "band": "bot", "show_asm": False},
    {"id": "03D_2", "label": "",    "name": "",                          "plate": "",               "hex": "#FEF08A", "exp": (  -5,   0,    0), "band": "bot", "show_asm": False},
    {"id": "03D_3", "label": "",    "name": "",                          "plate": "",               "hex": "#FEF08A", "exp": (  78,   0,    0), "band": "bot", "show_asm": False},
    {"id": "03D_4", "label": "",    "name": "",                          "plate": "",               "hex": "#FEF08A", "exp": ( 130,   0, -185), "band": "bot", "show_asm": False},
    {"id": "03D_5", "label": "",    "name": "",                          "plate": "",               "hex": "#FEF08A", "exp": ( 265,   0,    0), "band": "bot", "show_asm": False},
    # Hardware (non-printed): 1/2" internal spine rod + 3mm acrylic shard rods
    {"id": "ROD",   "label": "ROD", "name": '1/2" Alu/Oak Rod (784mm)',  "plate": "Hardware BOM",   "hex": "#64748B", "exp": ( 395,   0,  -62), "band": "bot", "show_asm": False},
    {"id": "ACR_1", "label": "ACR", "name": "3mm Clear Acrylic Rods",   "plate": "Hardware BOM",   "hex": "#94A3B8", "exp": ( 120,   0,  +45), "band": "top", "show_asm": False},
    {"id": "ACR_2", "label": "",    "name": "",                         "plate": "",               "hex": "#94A3B8", "exp": ( 215,   0, +135), "band": "top", "show_asm": False},
    {"id": "ACR_3", "label": "",    "name": "",                         "plate": "",               "hex": "#94A3B8", "exp": ( 315,   0, +115), "band": "top", "show_asm": False},
]


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/calibrib.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/calibri.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def draw_smart_callouts(
    img: Image.Image,
    anchors: Dict[str, Tuple[float, float]],
    items: List[Dict[str, Any]],
    top_y: int,
    bot_y: int,
) -> Image.Image:
    """Draw non-overlapping, sorted left-to-right color-matched callout pills with clean leader lines."""
    out = img.copy()
    draw = ImageDraw.Draw(out)
    W, H = out.size
    font_pill = load_font(18, bold=True)

    for band, row_y in [("top", top_y), ("bot", bot_y)]:
        group = [it for it in items if it["band"] == band and it["id"] in anchors]
        group.sort(key=lambda it: anchors[it["id"]][0])
        if not group:
            continue

        # Compute pill boxes and spread horizontally so zero pills overlap!
        pill_w = 58
        pill_h = 28
        min_gap = 12
        xs = [anchors[it["id"]][0] for it in group]
        # Iterative relaxation to keep pills near their target X while maintaining >= pill_w + min_gap spacing
        placed = list(xs)
        margin = 44
        for _ in range(40):
            for i in range(len(placed)):
                placed[i] = max(margin, min(W - margin, placed[i]))
            for i in range(len(placed) - 1):
                need = pill_w + min_gap
                if placed[i + 1] - placed[i] < need:
                    mid = 0.5 * (placed[i] + placed[i + 1])
                    placed[i] = mid - 0.5 * need
                    placed[i + 1] = mid + 0.5 * need
            # Keep strictly inside canvas
            if placed[0] < margin:
                shift = margin - placed[0]
                placed = [x + shift for x in placed]
            if placed[-1] > W - margin:
                shift = placed[-1] - (W - margin)
                placed = [x - shift for x in placed]

        for it, px in zip(group, placed):
            ax, ay = anchors[it["id"]]
            rgb = hex_to_rgb255(it["hex"])
            # Leader line from pill edge straight to anchor point with white halo + dark crisp stroke + colored dot
            py_edge = row_y + pill_h // 2 if band == "top" else row_y - pill_h // 2
            elbow_y = py_edge + 14 if band == "top" else py_edge - 14
            pts = [(px, py_edge), (px, elbow_y), (ax, ay)]
            draw.line(pts, fill=(255, 255, 255), width=5)
            draw.line(pts, fill=(30, 41, 59), width=2)
            # Target dot
            r_dot = 5
            draw.ellipse([ax - r_dot - 2, ay - r_dot - 2, ax + r_dot + 2, ay + r_dot + 2], fill=(255, 255, 255))
            draw.ellipse([ax - r_dot, ay - r_dot, ax + r_dot, ay + r_dot], fill=rgb, outline=(15, 23, 42), width=2)

            # Color-coded callout badge pill
            x0, y0 = int(px - pill_w / 2), int(row_y - pill_h / 2)
            x1, y1 = int(px + pill_w / 2), int(row_y + pill_h / 2)
            draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=rgb, outline=(15, 23, 42), width=2)
            # Pick high-contrast text color (dark on bright yellow/lime/mint, white on deep hues)
            luma = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
            txt_col = (15, 23, 42) if luma > 155 else (255, 255, 255)
            lbl = it["label"]
            tb = draw.textbbox((0, 0), lbl, font=font_pill)
            tw, th = tb[2] - tb[0], tb[3] - tb[1]
            draw.text((px - tw / 2, row_y - th / 2 - 2), lbl, fill=txt_col, font=font_pill)

    return out


def main() -> None:
    t0 = time.time()
    drive = Path(find_drive_root())
    mw_dir = drive / "04_MakerWorld_Models" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle"
    guide_dir = mw_dir / "08_Build_Guide"
    turn_dir = mw_dir / "01_4Pose_Turnarounds"
    guide_dir.mkdir(parents=True, exist_ok=True)
    turn_dir.mkdir(parents=True, exist_ok=True)

    print("=== Building All V2_R04 World-Space Individual Parts ===")
    world_parts = build_v2_world_parts()

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        stl_paths: Dict[str, str] = {}
        for pid, man in world_parts.items():
            fp = td_path / f"{pid}.stl"
            export_binary_stl_from_manifold(man, fp, keep_largest_island=False, max_tris=120_000)
            stl_paths[pid] = str(fp)

        asm_png = td_path / "assembled.png"
        exp_png = td_path / "exploded.png"
        anchors_json = td_path / "anchors.json"
        bpy_script = td_path / "render_asm.py"

        meta_map = {m["id"]: {"rgba": hex_to_rgba(m["hex"]), "exp": m["exp"]} for m in PART_META}

        bpy_script.write_text(
            f"""
import bpy, json, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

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
scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'
scene.view_settings.exposure = 0.25

world = bpy.data.worlds.new('W')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.86, 0.89, 0.93, 1.0)
bg.inputs[1].default_value = 0.92

stl_paths = {stl_paths!r}
meta_map = {meta_map!r}

objs = {{}}
for pid, fp in stl_paths.items():
    bpy.ops.wm.stl_import(filepath=fp)
    o = bpy.context.active_object
    o.name = pid
    flat_ids = {{'07A', '06A', '06B', '06C_L', '06C_R', '06D', '06E', '06F', '02D', '02E', '02F', '03D_1', '03D_2', '03D_3', '03D_4', '03D_5'}}
    use_sm = (pid not in flat_ids)
    for p in o.data.polygons:
        p.use_smooth = use_sm
    m = bpy.data.materials.new(pid + '_mat')
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = meta_map[pid]['rgba']
    if pid == 'ROD':
        bsdf.inputs['Metallic'].default_value = 0.85
        bsdf.inputs['Roughness'].default_value = 0.22
    elif pid.startswith('ACR'):
        bsdf.inputs['Roughness'].default_value = 0.08
        bsdf.inputs['Alpha'].default_value = 0.55
    else:
        bsdf.inputs['Metallic'].default_value = 0.08
        bsdf.inputs['Roughness'].default_value = 0.28
    o.data.materials.append(m)
    objs[pid] = o

def add_area(name, loc, target, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat('-Z', 'Y').to_euler()

add_area('Key', (350, -1800, 1200), (680, 0, -10), 2200000, 1400)
add_area('Fill', (1400, -1600, -400), (680, 0, -10), 850000, 1500)
add_area('Rim', (650, 1500, 900), (680, 0, -10), 1100000, 1400)

cam_d = bpy.data.cameras.new('Cam')
cam_d.type = 'ORTHO'
cam_d.clip_start = 1.0
cam_d.clip_end = 15000.0
cam = bpy.data.objects.new('Cam', cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

def look_at(target, loc):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()

def project_anchors(res_x, res_y):
    bpy.context.view_layer.update()
    out = {{}}
    for pid, o in objs.items():
        if o.hide_render:
            continue
        bb_world = [o.matrix_world @ Vector(c) for c in o.bound_box]
        center = sum(bb_world, Vector((0, 0, 0))) / 8.0
        # Slight visual anchor tweaks for curved C-shaped / arch parts so dots land solidly ON the mesh!
        if pid == '02A':
            center = o.matrix_world @ Vector((360.0, 0.0, 40.0))
        elif pid == '01B':
            center = o.matrix_world @ Vector((550.0, 0.0, 32.0))
        elif pid == '01C':
            center = o.matrix_world @ Vector((775.0, 0.0, 22.0))
        elif pid == '02B':
            center = o.matrix_world @ Vector((120.0, 0.0, -90.0))
        elif pid == '05A':
            center = o.matrix_world @ Vector((370.0, 0.0, -120.0))
        elif pid == '05B':
            center = o.matrix_world @ Vector((555.0, 0.0, -90.0))
        elif pid == '01A':
            center = o.matrix_world @ Vector((120.0, 0.0, -45.0))
        elif pid == '07A':
            center = o.matrix_world @ Vector((38.0, 0.0, -40.0))
        elif pid == '03A':
            center = o.matrix_world @ Vector((255.0, 0.0, -25.0))
        elif pid == '02C':
            center = o.matrix_world @ Vector((258.0, 0.0, 18.0))
        elif pid == '03B':
            center = o.matrix_world @ Vector((590.0, 0.0, -14.0))
        elif pid == '03C':
            center = o.matrix_world @ Vector((775.0, 0.0, -12.0))
        elif pid == '06A':
            center = o.matrix_world @ Vector((405.0, -16.0, -31.0))
        elif pid == '06B':
            center = o.matrix_world @ Vector((405.0, +16.0, -31.0))
        co_2d = world_to_camera_view(scene, cam, center)
        out[pid] = [float(co_2d.x * res_x), float((1.0 - co_2d.y) * res_y)]
    return out

# --- RENDER 1: FULLY ASSEMBLED COLOR-CODED PARTS (Hide hidden internal pegs/rod/hatch) ---
hidden_in_asm = {{'03D_1', '03D_2', '03D_3', '03D_4', '03D_5', 'ROD', '02E', '02F'}}
for pid, o in objs.items():
    o.hide_render = (pid in hidden_in_asm)
    o.location = Vector((0.0, 0.0, 0.0))

scene.render.resolution_x = 2200
scene.render.resolution_y = 700
cam_d.ortho_scale = 1480.0
# Clean side elevation w/ subtle 5° 3D perspective tilt so beveled facets & thickness pop!
look_at((660, 0, -2), (620, -2600, 140))
asm_anchors = project_anchors(2200, 700)
scene.render.filepath = {str(asm_png)!r}
bpy.ops.render.render(write_still=True)

# --- RENDER 2: EXPLODED ASSEMBLY VIEW (Show EVERY single part + pegs + rod + lock pin + hatch!) ---
for pid, o in objs.items():
    o.hide_render = False
    o.location = Vector(meta_map[pid]['exp'])

scene.render.resolution_x = 2200
scene.render.resolution_y = 940
cam_d.ortho_scale = 2280.0
# Crisp 3/4-ish technical exploded angle so front/back LED star clamshells & tenons separate clearly!
look_at((915, 0, -24), (720, -2800, 320))
exp_anchors = project_anchors(2200, 940)
scene.render.filepath = {str(exp_png)!r}
bpy.ops.render.render(write_still=True)

with open({str(anchors_json)!r}, 'w', encoding='utf-8') as f:
    json.dump({{'asm': asm_anchors, 'exp': exp_anchors}}, f)
""",
            encoding="utf-8",
        )

        print("=== Rendering Assembled & Exploded Color-Map Views in Blender Cycles ===")
        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(find_blender_exe()), "--background", "--python", str(bpy_script)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        anchors = json.loads(anchors_json.read_text(encoding="utf-8"))
        img_asm_raw = Image.open(asm_png).convert("RGB")
        img_exp_raw = Image.open(exp_png).convert("RGB")

        asm_items = [m for m in PART_META if m["label"] and m["show_asm"]]
        exp_items = [m for m in PART_META if m["label"]]

        img_asm = draw_smart_callouts(img_asm_raw, anchors["asm"], asm_items, top_y=36, bot_y=664)
        img_exp = draw_smart_callouts(img_exp_raw, anchors["exp"], exp_items, top_y=36, bot_y=904)

        # Compose Final Single Master Poster: Title + Assembled Panel + Exploded Panel + 5-Column Color Legend Key!
        W = 2200
        hdr_h = 84
        sub_h = 44
        legend_items = [m for m in PART_META if m["label"]]
        cols = 5
        rows = math.ceil(len(legend_items) / cols)
        leg_row_h = 44
        leg_h = 58 + rows * leg_row_h + 24

        total_h = hdr_h + sub_h + img_asm.height + sub_h + img_exp.height + leg_h
        canvas = Image.new("RGB", (W, total_h), (244, 247, 251))
        draw = ImageDraw.Draw(canvas)

        f_title = load_font(32, bold=True)
        f_sub = load_font(20, bold=True)
        f_leg_id = load_font(17, bold=True)
        f_leg_txt = load_font(16, bold=False)
        f_leg_pl = load_font(14, bold=True)

        # Header banner
        draw.rectangle([0, 0, W, hdr_h], fill=(15, 23, 42))
        draw.text(
            (36, 16),
            "MW_305 PRESTIGE CRYSTAL ROSE CAITLYN RIFLE (V2 PURE ANALYTICAL CAD) — COLOR-CODED ASSEMBLY MAP",
            fill=(248, 250, 252),
            font=f_title,
        )
        draw.text(
            (36, 54),
            "25 Unique Printable STLs (33 Clickable Objects across 8 Plates / 7 Filaments)  •  Each Part Distinctly Colored to Show Exact Seams, Pegs, Takedown Joint & Rod Spine",
            fill=(148, 163, 184),
            font=f_leg_txt,
        )

        # Panel 1 Subheader + Assembled Image
        y = hdr_h
        draw.rectangle([0, y, W, y + sub_h], fill=(30, 41, 59))
        draw.text(
            (36, y + 10),
            "1. FULLY ASSEMBLED VIEW — DISTINCT COLOR PER PRINTED PART (Zero Vertical Stripes: Every Trim Rail, Cowl, Wing & Crystal Is Its Own Separate Part)",
            fill=(226, 232, 240),
            font=f_sub,
        )
        y += sub_h
        canvas.paste(img_asm, (0, y))
        y += img_asm.height

        # Panel 2 Subheader + Exploded Image
        draw.rectangle([0, y, W, y + sub_h], fill=(30, 41, 59))
        draw.text(
            (36, y + 10),
            "2. EXPLODED ASSEMBLY VIEW — HOW EVERY PART CONNECTS (5x Solid Indigo Pegs 03D • Hex Takedown Joint at 03C/04A + Lock Pin 02F • 1/2\" Alu/Oak Rod • 3mm Acrylic Risers)",
            fill=(226, 232, 240),
            font=f_sub,
        )
        y += sub_h
        canvas.paste(img_exp, (0, y))
        y += img_exp.height

        # Legend Table at bottom
        draw.rectangle([0, y, W, total_h], fill=(248, 250, 252))
        draw.line([(0, y), (W, y)], fill=(148, 163, 184), width=3)
        draw.text((36, y + 14), "COLOR-CODED PART LEGEND & BAMBU PLATE KEY (Colors Below Are Assembly-ID Key Colors; Actual Print Filaments Listed on Right)", fill=(15, 23, 42), font=f_sub)

        col_w = (W - 72) // cols
        y_grid = y + 54
        for idx, it in enumerate(legend_items):
            r = idx // cols
            c = idx % cols
            x0 = 36 + c * col_w
            y0 = y_grid + r * leg_row_h
            rgb = hex_to_rgb255(it["hex"])
            luma = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
            txt_col = (15, 23, 42) if luma > 155 else (255, 255, 255)

            # Swatch badge
            draw.rounded_rectangle([x0, y0 + 4, x0 + 54, y0 + 34], radius=6, fill=rgb, outline=(15, 23, 42), width=2)
            tb = draw.textbbox((0, 0), it["label"], font=f_leg_id)
            tw = tb[2] - tb[0]
            draw.text((x0 + 27 - tw / 2, y0 + 8), it["label"], fill=txt_col, font=f_leg_id)

            # Name + Plate
            draw.text((x0 + 64, y0 + 3), it["name"], fill=(15, 23, 42), font=f_leg_txt)
            draw.text((x0 + 64, y0 + 22), it["plate"], fill=(71, 85, 105), font=f_leg_pl)

        out_guide = guide_dir / "MW_305_V2_Assembly_Exploded_ColorMap.jpg"
        canvas.save(out_guide, quality=95)
        shutil.copy2(out_guide, turn_dir / "MW_305_V2_Assembly_Exploded_ColorMap.jpg")
        print(f"Saved Color-Coded Assembly Diagram in {time.time() - t0:.1f}s -> {out_guide}")


if __name__ == "__main__":
    main()
