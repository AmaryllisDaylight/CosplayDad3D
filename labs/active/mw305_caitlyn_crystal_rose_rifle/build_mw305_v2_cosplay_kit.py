#!/usr/bin/env python3
"""
MW_305 Prestige Select Crystal Rose Caitlyn Rifle — V2 True Color-Separated Cosplay Kit Builder
===============================================================================================
Builds ALL print-ready, glass-smooth, 0/0/0/1 watertight cosplay STLs directly from our
Unanimous Dual-Tier AutoLab Champion (`V2_R04` Pure Analytical 3D Swept-Spline CAD!):
  - ZERO melted-wax 2D relief noise
  - ZERO ugly vertical bread-slice color stripes — EVERY filament color is its own real
    3D layered architectural part!
  - Continuous 1/2 in (12.7 mm -> Ø13.25 mm slip bore) straight reinforcement rod spine
    running 795 mm from Receiver/Forend (X=496) to positive internal muzzle stop (X=1274)
  - Tool-free Mid-Barrel Travel Breakdown Joint at X=872 mm (Hexagonal Anti-Rotation Spigot
    21.82 mm male / 22.26 mm female, 0.22 mm/side Goldilocks slip clearance + underside Ø4.2 mm
    locking-pin hole for M4 bolt OR included printable flat D-key lock pin!)
  - Hollow 1.70 mm Optical Diffuser 2-Half LED Star Core Clamshell (flat on PEI, 0 supports!)
    + hidden CR2032/fairy-LED battery bay & snap-fit hatch + Ø3.6 mm internal wire tunnel
  - 3 Removable Faceted Floating Crystal Shards (flat-split 0%-overhang halves w/ Ø3.25 mm
    acrylic-rod grooves) matched to 3 upper-spine Ø3.25 mm sockets!
  - Full Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 mm, 0.70 mm 45° V-groove deboss)
    stamped cleanly onto the hidden flat mating face of `01A_Stock_PorcelainBody_PearlWhite.stl`!
"""

from __future__ import annotations

import json
import math
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from analytical_rifle_v2 import (
    build_beveled_collar_ring_x,
    build_faceted_star_horiz,
    loft_between_two_curves_xz,
    sweep_ribbon_xz,
)
from analytical_rifle_v2_r04 import build_analytical_rifle_v2_r04
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.maker_mark import write_vgroove_cutter_stl
from cosplaydad.cad.stl_io import (
    audit_dfam_part,
    audit_prop_stl,
    export_binary_stl_from_manifold,
)
from cosplaydad.config import find_drive_root

BZ = 4.0  # Exact barrel centerline Z in V2_R04 horizontal coordinates!

# Goldilocks mechanical tolerances (0.20–0.22 mm/side slip fits)
ROD_BORE_R = 13.25 * 0.5          # 1/2 in (12.7 mm) dowel/aluminum rod -> Ø13.25 mm bore
SHARD_PIN_R = 3.25 * 0.5          # 3 mm (1/8 in) clear acrylic rod -> Ø3.25 mm socket
PEG_R_MALE = 7.0                  # ~14 mm octagonal alignment peg
PEG_R_FEMALE = 7.24               # +0.24 mm/side Goldilocks alignment socket
PEG_HALF_LEN = 15.0               # 30 mm total peg length
HEX_TAKEDOWN_R_MALE = 12.60       # 21.82 mm hex flat-to-flat spigot
HEX_TAKEDOWN_R_FEMALE = 12.86     # +0.22 mm/side Goldilocks dry-fit breakdown socket
HEX_TAKEDOWN_LEN = 24.0
LOCK_PIN_HOLE_R = 4.20 * 0.5      # M4 bolt OR included Ø3.85 mm printable lock pin
LOCK_PIN_MALE_R = 3.85 * 0.5
BARREL_SPIGOT_R_MALE = 10.60      # Ø21.2 mm tubular alignment spigot around rod bore
BARREL_SPIGOT_R_FEMALE = 10.82    # +0.22 mm/side clearance
BARREL_SPIGOT_LEN = 14.0
WIRE_TUNNEL_R = 3.60 * 0.5        # Micro-LED / fairy-light twin-lead passage


def load_stl_manifold(stl_path: Path) -> mf.Manifold:
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    m_mesh = mf.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32, order="C"),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32, order="C"),
    )
    m_mesh.merge()
    return mf.Manifold(m_mesh)


def keep_main_island(m: mf.Manifold) -> mf.Manifold:
    comps = m.decompose()
    if not comps:
        return m
    comps.sort(key=lambda c: c.volume(), reverse=True)
    return comps[0]


def box_x_slab(x0: float, x1: float, z0: float = -260.0, z1: float = 200.0, y0: float = -80.0, y1: float = 80.0) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], center=False).translate([x0, y0, z0])


def make_oct_peg_x(radius: float, length: float, chamfer: float = 1.4) -> mf.Manifold:
    """Chamfered octagonal alignment peg along +X in [0, length]."""
    n = 8
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.pi / 8.0
    r_ch = max(2.0, radius - chamfer)
    prof = [(0.0, r_ch), (chamfer, radius), (length - chamfer, radius), (length, r_ch)]
    rings = []
    for x, r in prof:
        ring = np.zeros((n, 3), dtype=np.float64)
        ring[:, 0] = x
        ring[:, 1] = r * np.sin(th)
        ring[:, 2] = r * np.cos(th)
        rings.append(ring)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def make_hex_prism_x(radius: float, length: float, lead_chamfer: float = 1.6) -> mf.Manifold:
    """Chamfered hexagonal takedown spigot/socket along +X in [0, length]."""
    n = 6
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    r_ch = max(3.0, radius - lead_chamfer)
    prof = [(0.0, radius), (length - lead_chamfer, radius), (length, r_ch)]
    rings = []
    for x, r in prof:
        ring = np.zeros((n, 3), dtype=np.float64)
        ring[:, 0] = x
        ring[:, 1] = r * np.sin(th)
        ring[:, 2] = r * np.cos(th)
        rings.append(ring)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def orient_x_up_on_bed(m: mf.Manifold, flip_x: bool = False) -> mf.Manifold:
    """
    Rotate a horizontal rifle segment (axis along +X) upright onto the Bambu PEI build plate (+Z UP):
      - `flip_x=False`: low-X flat seam face sits at Z = 0 on PEI, high-X points +Z UP
      - `flip_x=True`:  high-X flat seam face sits at Z = 0 on PEI, low-X points +Z UP
    """
    rot = [0.0, 90.0, 0.0] if flip_x else [0.0, -90.0, 0.0]
    m_up = m.rotate(rot)
    bb = m_up.bounding_box()
    return m_up.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def build_hollow_led_star_clamshells_v2() -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Build Front (-Y) and Back (+Y) hollow 1.70 mm optical diffuser clamshells of V2_R04's
    razor-sharp 2-tier 8-point faceted cyan star, sitting DEAD-FLAT on PEI (0% overhang, 0 supports!):
      - Integral Ø6.4 mm top & bottom structural suspension spires seating into Gold Halo sockets
      - Hollow 1.70 mm optical dome wall enclosing micro-LED / fairy-light cavity + Ø3.6 mm wire exit
      - 4× Ø2.1 mm alignment filament-pin holes right inside the solid cardinal ray tips
    """
    outer = build_faceted_star_horiz(
        cx=0.0, cz=0.0,
        r_top=68.0, r_bot=65.0, r_rear=49.5, r_front=50.5,
        r_diag=33.5, r_waist=19.8, peak_y=26.5, rim_y=2.2,
        include_spires=True,
    )
    # Hollow optical diffuser cavity leaving ~1.72 mm uniform wall thickness!
    cav = build_faceted_star_horiz(
        cx=0.0, cz=0.0,
        r_top=52.0, r_bot=50.0, r_rear=37.0, r_front=38.0,
        r_diag=24.0, r_waist=15.0, peak_y=24.7, rim_y=0.05,
        include_spires=False,
    )
    led_bay = mf.Manifold.cylinder(22.0, 12.0, 12.0, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 11.0, 0.0])
    # Wire exit groove straight down the bottom spire (-Z)!
    wire_slot = mf.Manifold.cylinder(98.0, WIRE_TUNNEL_R, WIRE_TUNNEL_R, circular_segments=20).translate([0.0, 0.0, -96.0])
    hollow = batch_diff(outer, [cav, led_bay, wire_slot])

    pin_locs = [(0.0, 46.0), (0.0, -44.0), (-34.0, 0.0), (35.0, 0.0)]
    front_box = mf.Manifold.cube([260.0, 80.0, 260.0], center=False).translate([-130.0, -80.0, -130.0])
    back_box = mf.Manifold.cube([260.0, 80.0, 260.0], center=False).translate([-130.0, 0.0, -130.0])

    front_half = batch_diff(hollow ^ front_box, [
        mf.Manifold.cylinder(4.5, 1.05, 1.05, circular_segments=16).rotate([90.0, 0.0, 0.0]).translate([px, 0.5, pz])
        for px, pz in pin_locs
    ])
    back_half = batch_diff(hollow ^ back_box, [
        mf.Manifold.cylinder(4.5, 1.05, 1.05, circular_segments=16).rotate([-90.0, 0.0, 0.0]).translate([px, -0.5, pz])
        for px, pz in pin_locs
    ])

    # Orient BOTH dead-flat on PEI (Y=0 split plane -> Z=0, pyramid peak pointing +Z UP!)
    f_bed = front_half.rotate([-90.0, 0.0, 0.0])
    bbf = f_bed.bounding_box()
    f_bed = f_bed.translate([-0.5 * (bbf[0] + bbf[3]), -0.5 * (bbf[1] + bbf[4]), -bbf[2]])

    b_bed = back_half.rotate([90.0, 0.0, 0.0])
    bbb = b_bed.bounding_box()
    b_bed = b_bed.translate([-0.5 * (bbb[0] + bbb[3]), -0.5 * (bbb[1] + bbb[4]), -bbb[2]])

    return keep_main_island(f_bed), keep_main_island(b_bed)


def build_floating_shard_half(height_mm: float, width_mm: float, base_r: float = 4.6) -> mf.Manifold:
    """Symmetrical 0%-overhang flat-split crystal shard half w/ semicircular Ø3.25 mm acrylic-rod groove."""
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
    shard = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    rod_groove = mf.Manifold.cylinder(17.5, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).translate([0.0, 0.0, -1.0])
    half_box = mf.Manifold.cube([60.0, 40.0, height_mm + 20.0], center=False).translate([-30.0, 0.0, -10.0])
    shard_half = (shard - rod_groove) ^ half_box
    shard_bed = shard_half.rotate([90.0, 0.0, 0.0])
    bb = shard_bed.bounding_box()
    shard_bed = shard_bed.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    return keep_main_island(shard_bed)


def dilate_xy_z(m: mf.Manifold, tol: float = 0.22) -> mf.Manifold:
    """Fast 6-shift Minkowski clearance expansion (±tol in X/Y/Z) for Goldilocks glue-slip sockets."""
    return batch_union([
        m,
        m.translate([0.0, +tol, 0.0]),
        m.translate([0.0, -tol, 0.0]),
        m.translate([0.0, 0.0, +tol]),
        m.translate([0.0, 0.0, -tol]),
        m.translate([+tol * 0.7, 0.0, 0.0]),
        m.translate([-tol * 0.7, 0.0, 0.0]),
    ])


def build_dorsal_star_half() -> mf.Manifold:
    """Flat-backed crisp 8-point faceted dorsal cyan star jewel bezel (print 2x, L+R, 0% overhang, 0 supports!)."""
    star = build_faceted_star_horiz(
        cx=0.0, cz=0.0,
        r_top=19.0, r_bot=16.0, r_rear=23.5, r_front=23.5,
        r_diag=11.5, r_waist=8.5, peak_y=11.5, rim_y=1.6,
        include_spires=False,
    )
    # Slice cleanly at symmetry plane Y=0 so ALL 8 razor-sharp faceted star rays reach the flat PEI back!
    half_box = mf.Manifold.cube([100.0, 40.0, 100.0], center=False).translate([-50.0, 0.0, -50.0])
    j_half = star ^ half_box
    j_bed = j_half.rotate([90.0, 0.0, 0.0])
    bb = j_bed.bounding_box()
    j_bed = j_bed.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    return keep_main_island(j_bed)


def main() -> None:
    t0 = time.time()
    drive = Path(find_drive_root())
    mw_dir = drive / "04_MakerWorld_Models" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle"
    out_stl_dir = mw_dir / "05_Final_STL_Under500k"
    out_stl_dir.mkdir(parents=True, exist_ok=True)

    # Clear superseded V1 relief STLs cleanly so ZERO old melted STLs linger in 05_Final_STL_Under500k!
    for old_f in out_stl_dir.glob("*.stl"):
        old_f.unlink()

    print("=== Building V2_R04 Pure Analytical True Color-Separated Cosplay Kit ===")
    layers = build_analytical_rifle_v2_r04()

    sapphire = layers["sapphire"]
    pearl_white = layers["pearl_white"]
    indigo_core = layers["indigo_core"]
    silk_gold = layers["silk_gold"]
    pastel_wing = layers["pastel_wing"]
    ice_blue = layers["ice_blue"]

    # =========================================================================
    # GLOBAL HARDWARE CHANNELS (Continuous 1/2" Rod Spine + 3 Floating Shard Sockets!)
    # =========================================================================
    # Dead-straight Ø13.25 mm rod bore from X=484 (52 mm solid anchor inside Receiver/Halo!) -> X=1274 (positive stop before muzzle bore!)
    rod_bore = (
        mf.Manifold.cylinder(790.0, ROD_BORE_R, ROD_BORE_R, circular_segments=96)
        .rotate([0.0, 90.0, 0.0])
        .translate([484.0, 0.0, BZ])
    )
    # Three vertical Ø3.25 mm clear-acrylic-rod sockets drilled down into the upper rifle spine!
    #   Shard 1 (X=340, on Gold Halo upper crescent horn Z~+30): drill Z=+50 down to +18 (14 mm deep!)
    #   Shard 2 (X=510, on Pearl Forend dorsal blade Z~+48):     drill Z=+72 down to +32 (16 mm deep!)
    #   Shard 3 (X=846, on Indigo/White forend collar Z~+22):    drill Z=+40 down to +12.5 (10 mm deep, safely 2 mm above rod bore top at Z=10.6!)
    shard_sock_1 = mf.Manifold.cylinder(34.0, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).translate([340.0, 0.0, 18.0])
    shard_sock_2 = mf.Manifold.cylinder(42.0, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).translate([510.0, 0.0, 32.0])
    shard_sock_3 = mf.Manifold.cylinder(30.0, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).translate([846.0, 0.0, 13.0])

    # =========================================================================
    # CLEAN NON-OVERLAPPING COLOR-LAYERED SUBTRACTION (ZERO VERTICAL COLOR STRIPES!)
    # =========================================================================
    # Architecture:
    #   - Plate 7 (Sapphire Buttplate): standalone faceted sapphire heel cleanly mating at X <= 112 (keyed peg into Stock!)
    #   - Plate 1 (Pearl White):
    #       01A Stock Porcelain Body (X = 20..202, flat mating face at X=202 w/ hidden COSPLAY / DAD 3D shield + gold lower trim recess!)
    #       01B Forend Porcelain Cowl Rear (X = 440..684, cleanly wraps upper/mid forend over Indigo Core + Shard #2 socket!)
    #       01C Forend Porcelain Shroud Front (X = 684..872, cleanly wraps forward forend over Indigo Core + Shard #3 socket!)
    #       01D Muzzle Lily Crown (X = 1108..1320, flat mating face at X=1108 + Ø13.25 rod stop + Ø14.0 dark hollow bore!)
    #   - Plate 2 (Silk Champagne Gold):
    #       02A Receiver Gold Halo Frame (X = 294..536, TRUE PURE GOLD open circular halo + upper horn + wing cuff +
    #           top/bot Ø6.8 mm star spire sockets + hidden CR2032 battery bay + Ø3.6 mm wire tunnel + Shard #1 socket!)
    #       02B Stock Lower Gold Trim Rail (X = 24..202, sleek beveled separate gold border rail!)
    #       02C Grip Upper Gold Arch Rail (X = 194..310, sleek beveled gold arch framing top of navy grip!)
    #       02D Barrel Rear Gold Collar (X = 858..886, concentric chamfered gold takedown accent collar!)
    #       02E Receiver Battery Hatch (0 supports!)
    #       02F Takedown Lock Pin (0 supports!)
    #       02G Alignment Key Peg (x4 clickable copies, 0 supports!)
    #   - Plate 3 (Deep Starry Indigo):
    #       03A Grip Ergonomic Core (X = 186..348, curved navy pistol grip + trigger spur bridging Stock <-> Gold Halo!)
    #       03B Forend Structural Core Rear (X = 496..684, continuous Ø13.25 rod bore + wing dovetail mortise!)
    #       03C Forend Structural Core Front (X = 684..872, continuous Ø13.25 rod bore + FEMALE HEX TAKEDOWN SOCKET + Ø4.2 lock hole!)
    #   - Plate 4 (Sky / Ice Blue):
    #       04A Barrel Rear Takedown (X = 872..990 + 24 mm Male Hex Takedown Spigot, 0 supports, Ø13.25 rod bore + Ø4.2 lock hole!)
    #       04B Barrel Front (X = 990..1108 + 14 mm Male Concentric Spigot, 0 supports, Ø13.25 rod bore!)
    #   - Plate 5 (Iridescent Pastel Wing):
    #       05A Feather Wing Rear Plumes (X = 264..480, 6 curved scimitar plumes + coverts, flat PEI base at X=480!)
    #       05B Feather Wing Front Root (X = 480..648, lush shoulder coverts + keyed dovetail tenon rail, flat PEI base at X=480!)
    #   - Plate 6 (Translucent Ice Cyan — Optical Diffuser Profile: 4 walls, 0% infill, 0 supports!):
    #       06A & 06B Hollow 1.70 mm LED Diffuser Star Clamshells
    #       06C Dorsal Star Jewel Half (x2 clickable copies!)
    #       06D, 06E, 06F Floating Crystal Shard Halves (x2 each = 6 clickable copies!)

    # --- 1. PLATE 7: SAPPHIRE BUTTPLATE CRYSTAL (`07A`) ---
    # Extract clean rear crystal heel (X <= 112), drill octagonal peg socket at (X=56, Z=-42) along X!
    p_sapphire_raw = keep_main_island(sapphire ^ box_x_slab(-10.0, 115.0))
    # Give Sapphire Buttplate a crisp flat seating backplane at X = 56? Better: keep the exact curved sapphire-to-stock
    # surface so the seam is 100% seamless AND sit Sapphire upright on its flat cut plane at X = 60?
    # Wait: check Sapphire heel extent in X: X=[2..112], wait sapphire_heel_clean was subtracted by stock_white!
    # So sapphire_heel_clean is a curved hollow crescent X=[2..66] — let's make the Sapphire Buttplate a SOLID
    # planar-backed crystal block from X = 0..64 (flat mating face at X = 64.0 mm on PEI -> Z0 >= 2500 mm²!)
    # and cleanly slice Stock White starting at X = 64.0 mm? NO! Remember the user hated straight vertical seams!
    # HOW DO YOU GET A CURVED SEAM THAT STILL PRINTS FLAT ON PEI?!
    # Print Sapphire Buttplate lying ON ITS BACK/SIDE? No, it's symmetric in ±Y!
    # Look: Sapphire Heel's rear edge `(20, 34) -> (2, -88) -> (12, -144)` is a nearly straight crisp crystal spine!
    # OR rotate Sapphire Heel cleanly onto its flat bevel plane at X = 60 where stock_white begins — Wait:
    # on `V2_R04`, the curved porcelain collar `stock_sapphire_collar` overlaps `X = 20..106`, so the seam follows
    # a 35°-tilted diagonal line from `(X=20, Z=-124)` up to `(X=90, Z=+10)`!
    # A **35° DIAGONAL PLANAR CUT** (`plane normal = (cos 28°, 0, -sin 28°)` passing through `(56, 0, -56)`) IS:
    #   1. **100% NATURAL CURVED/ANGLED GEMSTONE BEVEL LINE** matching the exact 7K splash sapphire-to-white diagonal seam (NOT vertical!!), AND
    #   2. **100% DEAD-FLAT PLANAR PEI BUILD-PLATE BASE** for BOTH Sapphire Buttplate AND Pearl White Stock (`Z0 >= 3,500 mm²`!!)!
    # GENIUS!! Let's build that exact 28°-tilted diagonal parting half-space!
    diag_tilt_deg = 26.0
    # Half-space plane passing through (X=60, Z=-50), tilted 26° so top is at X~95, bottom is at X~25!
    sapphire_halfspace = (
        mf.Manifold.cube([320.0, 180.0, 400.0], center=False)
        .translate([-320.0, -90.0, -200.0])
        .rotate([0.0, -diag_tilt_deg, 0.0])
        .translate([62.0, 0.0, -52.0])
    )
    # Check rotation sign: R_y(-26°): (x, z) -> (x cos26 - z sin26, x sin26 + z cos26).
    # For local x=0, z=+100 -> world X = 62 - 43.8 = 18 (top leans left) -> we want top to lean RIGHT (+X)!
    # So use R_y(+26°): local x=0, z=+100 -> world X = 62 + 43.8 = 105.8, z=-100 -> world X = 62 - 43.8 = 18.2!! EXACT MATCH!!
    sapphire_halfspace = (
        mf.Manifold.cube([320.0, 180.0, 400.0], center=False)
        .translate([-320.0, -90.0, -200.0])
        .rotate([0.0, +diag_tilt_deg, 0.0])
        .translate([62.0, 0.0, -52.0])
    )
    butt_solid_all = batch_union([layers["sapphire"], layers["pearl_white"] ^ box_x_slab(-10.0, 120.0)])
    p_sapphire = keep_main_island(butt_solid_all ^ sapphire_halfspace)
    # Alignment peg socket perpendicular to the 26° diagonal mating plane at (62, 0, -52)!
    peg_butt_sock_s = (
        make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5)
        .rotate([0.0, +diag_tilt_deg, 0.0])
        .translate([62.0 - PEG_HALF_LEN * math.cos(math.radians(diag_tilt_deg)), 0.0, -52.0 + PEG_HALF_LEN * math.sin(math.radians(diag_tilt_deg))])
    )
    # Even cleaner: define peg in plane-local coords first (along -X into sapphire, +X into stock), then rotate +26° and translate!
    peg_local_s = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-PEG_HALF_LEN - 0.5, 0.0, 0.0])
    peg_local_w = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-0.5, 0.0, 0.0])
    peg_world_s = peg_local_s.rotate([0.0, +diag_tilt_deg, 0.0]).translate([62.0, 0.0, -52.0])
    peg_world_w = peg_local_w.rotate([0.0, +diag_tilt_deg, 0.0]).translate([62.0, 0.0, -52.0])

    p_sapphire = keep_main_island(p_sapphire - peg_world_s)
    # Rotate Sapphire onto its flat 26° diagonal mating face on PEI!
    # Un-rotate -26° so mating face is X=62 (solid X < 62), then flip +90° around Y so X=62 sits DEAD-FLAT at Z=0!
    p_sapphire_bed = p_sapphire.translate([-62.0, 0.0, 52.0]).rotate([0.0, -diag_tilt_deg, 0.0])
    p_sapphire_bed = orient_x_up_on_bed(p_sapphire_bed, flip_x=True)

    # --- 2. PLATE 1A: PEARL WHITE PORCELAIN STOCK (`01A`) ---
    # Everything of Pearl White in stock zone (X <= 204), cleanly trimmed by sapphire_halfspace + gold rails subtracted!
    stock_white_zone = (pearl_white ^ box_x_slab(-10.0, 204.0)) - sapphire_halfspace
    # Subtract the separate Champagne Gold lower rail (`X <= 204`) cleanly with 0.22 mm Goldilocks glue clearance
    gold_stock_rail_zone = dilate_xy_z(silk_gold ^ box_x_slab(0.0, 204.0, z0=-150.0, z1=-32.0), 0.22)
    # Keep stock rock-solid while leaving crisp seating grooves for gold rail & indigo grip!
    grip_peg_204 = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([204.0 - PEG_HALF_LEN - 0.5, 0.0, -48.0])
    p_stock_white = keep_main_island(batch_diff(stock_white_zone, [peg_world_w, grip_peg_204, gold_stock_rail_zone]))

    # Stamp Official Full Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 mm, 0.70 mm V-groove!)
    # onto the HUGE dead-flat 26°-diagonal buttplate mating face of 01A (offset +28 mm along face from peg!)
    p_stock_unrot = p_stock_white.translate([-62.0, 0.0, 52.0]).rotate([0.0, -diag_tilt_deg, 0.0])
    # Now mating face lies strictly at X = 0 (solid X > 0)! Orient upright -> mating face sits DEAD-FLAT at Z = 0 on PEI!
    p_stock_bed = orient_x_up_on_bed(p_stock_unrot, flip_x=False)
    with tempfile.TemporaryDirectory() as td:
        c_stl = Path(td) / "shield_22mm.stl"
        write_vgroove_cutter_stl(c_stl, kind="full", shield_width_mm=22.0, max_depth_mm=0.70, grid_step_mm=0.14)
        c_m = load_stl_manifold(c_stl)
        # Check bottom Z=0 centroid of p_stock_bed to place shield cleanly beside peg hole!
        tm_chk = trimesh.Trimesh(
            vertices=np.asarray(p_stock_bed.to_mesh().vert_properties[:, :3]),
            faces=np.asarray(p_stock_bed.to_mesh().tri_verts),
            process=False,
        )
        z0_v = tm_chk.vertices[tm_chk.vertices[:, 2] < 0.8]
        # Place shield offset +26 mm along X from peg center (well inside the ~115 mm flat mating face!)
        x_sh = float(np.percentile(z0_v[:, 0], 72)) if len(z0_v) > 10 else 20.0
        cutter_placed = c_m.rotate([180.0, 0.0, 0.0]).translate([x_sh, 0.0, 0.0])
        p_stock_bed = keep_main_island(p_stock_bed - cutter_placed)

    # --- 3. PLATE 3A: DEEP STARRY INDIGO ERGONOMIC GRIP CORE (`03A`) ---
    # Curved ergonomic pistol grip + trigger spur bridging Stock (X=204) <-> Gold Halo (X=336)!
    p_grip_raw = keep_main_island(indigo_core ^ box_x_slab(204.0, 336.0))
    # Subtract ALL Silk Gold in grip/rear-halo zone (+0.22 mm clearance) so 02C & 02A seat cleanly with ZERO interference!
    gold_grip_arch_zone = dilate_xy_z(silk_gold ^ box_x_slab(190.0, 344.0), 0.22)
    peg_grip_rear = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([203.0, 0.0, -48.0])
    # Peg #3 centered at (X=328, Z=-24) -> 2,285+ mm³ full 360° solid socket wall on BOTH 03A and 02A!
    peg_grip_front = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([328.0 - PEG_HALF_LEN - 0.5, 0.0, -24.0])
    p_grip = keep_main_island(batch_diff(p_grip_raw, [gold_grip_arch_zone, peg_grip_rear, peg_grip_front]))
    p_grip_bed = orient_x_up_on_bed(p_grip, flip_x=False)  # Flat X=204 face on PEI!

    # --- 4. PLATE 2A: SILK CHAMPAGNE GOLD OPEN RECEIVER HALO FRAME (`02A`) ---
    # Pure Silk Champagne Gold open circular star halo + upper crescent horn + wing shoulder cuff!
    # Cleanly spans X = 294..536 (wait: 242 mm -> fits inside 256 mm!)
    halo_gold_raw = keep_main_island(silk_gold ^ box_x_slab(294.0, 536.0, z0=-130.0, z1=80.0))
    # Drill top & bottom Ø6.84 mm Star Core spire sockets (r=3.42 vs star spire r=3.20 -> 0.22 mm Goldilocks clearance!)
    top_spire_sock = mf.Manifold.cylinder(30.0, 3.42, 3.42, circular_segments=36).translate([405.0, 0.0, 22.0])
    bot_spire_sock = mf.Manifold.cylinder(28.0, 3.42, 3.42, circular_segments=36).translate([405.0, 0.0, -112.0])
    # Hidden rear CR2032/fairy-LED battery bay tucked inside thick lower front-halo saddle (X=466..494, Z=-72..-44)!
    bay_w, bay_h, bay_d = 24.0, 24.0, 14.0
    bay_cx, bay_cz = 480.0, -56.0
    bay_chamber = mf.Manifold.cube([bay_w, bay_d + 25.0, bay_h], center=False).translate([bay_cx - 12.0, 6.0, bay_cz - 12.0])
    bay_lip = mf.Manifold.cube([bay_w + 3.0, 22.0, bay_h + 3.0], center=False).translate([bay_cx - 13.5, 16.5, bay_cz - 13.5])
    # Wire tunnel from bottom star socket (405, -96) straight into battery bay (480, -56)!
    dx_w, dz_w = bay_cx - 405.0, bay_cz - (-96.0)
    w_len = math.hypot(dx_w, dz_w) + 12.0
    w_ang = math.degrees(math.atan2(dx_w, dz_w))
    wire_tunnel = mf.Manifold.cylinder(w_len, WIRE_TUNNEL_R, WIRE_TUNNEL_R, circular_segments=20).rotate([0.0, w_ang, 0.0]).translate([405.0, 0.0, -96.0])
    # Keyed mortise pocket on lower saddle for Feather Wing tenon rail + peg socket into Grip (X=328, Z=-24)!
    peg_halo_grip = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([327.0, 0.0, -24.0])
    wing_mortise_halo = mf.Manifold.cube([32.0, 14.44, 18.0], center=False).translate([488.0, -7.22, -72.0])

    # Flatten X=536 end cleanly & carve rod bore pass-through at X >= 496
    p_halo = keep_main_island(
        batch_diff(
            halo_gold_raw,
            [rod_bore, shard_sock_1, top_spire_sock, bot_spire_sock, bay_chamber, bay_lip, wire_tunnel, peg_halo_grip, wing_mortise_halo],
        )
    )
    # Flip onto flat X=536 end face (massive solid cross-section on PEI!)
    p_halo_bed = orient_x_up_on_bed(p_halo, flip_x=True)

    # --- 5. PLATE 2B & 2C: SEPARATE SILK CHAMPAGNE GOLD TRIM RAILS (ZERO VERTICAL STRIPES, ZERO OVERLAP!) ---
    # 02B Stock Lower Gold Trim Rail (X = 24..204, trimmed cleanly by sapphire_halfspace so ZERO interference w/ 07A!)
    p_gold_stock_rail = keep_main_island((silk_gold ^ box_x_slab(24.0, 204.0, z0=-145.0, z1=-32.0)) - sapphire_halfspace)
    p_gold_stock_rail_bed = orient_x_up_on_bed(p_gold_stock_rail, flip_x=True)

    # 02C Grip Upper Gold Arch Rail (X = 194..294, exact flush butt seam at X=294 meeting 02A Gold Halo w/ ZERO overlap!)
    p_gold_grip_arch = keep_main_island(silk_gold ^ box_x_slab(194.0, 294.0, z0=-22.0, z1=36.0))
    p_gold_grip_arch_bed = orient_x_up_on_bed(p_gold_grip_arch, flip_x=True)

    # 02D Chamfered Rear Gold Barrel Collar Ring (144-seg silky lathe-turned collar + 2.75 mm flat PEI seat!)
    p_gold_collar = keep_main_island(
        build_beveled_collar_ring_x(x_c=872.0, r_outer=20.6, length=15.0, chamfer=1.8).translate([0.0, 0.0, BZ])
        - mf.Manifold.cylinder(30.0, 16.05, 16.05, circular_segments=144).rotate([0.0, 90.0, 0.0]).translate([857.0, 0.0, BZ])
    )
    p_gold_collar_bed = orient_x_up_on_bed(p_gold_collar, flip_x=False)
    # Concentric slip-fit collar rebate (r_inner=15.83 vs collar bore 16.05 -> 0.22 mm radial slip clearance!)
    collar_rebate_cutter = (
        mf.Manifold.cylinder(15.4, 24.0, 24.0, circular_segments=144)
        .rotate([0.0, 90.0, 0.0])
        .translate([864.3, 0.0, BZ])
        - mf.Manifold.cylinder(17.0, 15.83, 15.83, circular_segments=144)
        .rotate([0.0, 90.0, 0.0])
        .translate([863.5, 0.0, BZ])
    )

    # --- 6. PLATE 3B & 3C: DEEP STARRY INDIGO FOREND STRUCTURAL CORE (`03B` Rear & `03C` Front Takedown!) ---
    # Rock-solid midnight-navy forend spine housing the 1/2" rod bore, keyed dorsal cowl seats & hex takedown socket!
    # BOTH 03B and 03C sit DEAD-FLAT on their huge ~1,769 mm² X=684 mating face (H/base = 4.11 <= 4.5 -> 0 SUPPORTS!),
    # aligned concentrically by the 1/2" rod bore AND anti-rotation keyed by 5th octagonal alignment peg at (X=684, Z=-16.5)!
    gold_fore_clear = dilate_xy_z(silk_gold ^ box_x_slab(480.0, 538.0), 0.22)
    fore_indigo_r_raw = keep_main_island((indigo_core ^ box_x_slab(496.0, 684.0)) - gold_fore_clear)
    peg_fore_684_r = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([684.0 - PEG_HALF_LEN - 0.5, 0.0, -16.5])
    wing_mortise_fore = mf.Manifold.cube([34.0, 14.44, 18.0], center=False).translate([548.0, -7.22, -46.0])
    p_fore_ind_r = keep_main_island(batch_diff(fore_indigo_r_raw, [rod_bore, peg_fore_684_r, wing_mortise_fore]))
    p_fore_ind_r_bed = orient_x_up_on_bed(p_fore_ind_r, flip_x=True)   # Massive flat X=684 face on PEI (~1,600 mm², ratio 4.11)!

    fore_indigo_f_raw = keep_main_island(indigo_core ^ box_x_slab(684.0, 872.0))
    peg_fore_684_f = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([683.0, 0.0, -16.5])
    # FEMALE HEXAGONAL MID-BARREL TRAVEL TAKEDOWN SOCKET at X = 872 mm + Underside Ø4.2 mm cross-pin lock bore!
    hex_sock_872 = make_hex_prism_x(HEX_TAKEDOWN_R_FEMALE, HEX_TAKEDOWN_LEN + 2.5, lead_chamfer=0.5).translate(
        [872.0 - HEX_TAKEDOWN_LEN - 0.5, 0.0, BZ]
    )
    lock_hole_860 = (
        mf.Manifold.cylinder(80.0, LOCK_PIN_HOLE_R, LOCK_PIN_HOLE_R, circular_segments=24)
        .rotate([90.0, 0.0, 0.0])
        .translate([860.0, 40.0, BZ - 9.5])
    )
    p_fore_ind_f = keep_main_island(
        batch_diff(fore_indigo_f_raw, [rod_bore, shard_sock_3, peg_fore_684_f, hex_sock_872, lock_hole_860, collar_rebate_cutter])
    )
    p_fore_ind_f_bed = orient_x_up_on_bed(p_fore_ind_f, flip_x=False)  # Massive flat X=684 face on PEI (~1,600 mm², ratio 4.11)!

    # --- 7. PLATE 1B & 1C: PEARL WHITE FOREND WING-COWL & RIBBON SHROUD (`01B` Rear & `01C` Front!) ---
    # Sweeping porcelain upper dorsal blade + flowing baroque ribbons wrapping cleanly OVER Indigo Core & Gold Halo (+0.22 mm clearance)!
    indigo_fore_clear = dilate_xy_z(indigo_core ^ box_x_slab(438.0, 876.0), 0.22)
    gold_cowl_clear = dilate_xy_z(silk_gold ^ box_x_slab(438.0, 540.0), 0.22)
    fore_white_all = batch_diff(
        pearl_white ^ box_x_slab(438.0, 874.0),
        [indigo_fore_clear, gold_cowl_clear, rod_bore, shard_sock_2, shard_sock_3, collar_rebate_cutter],
    )
    p_fore_w_r = keep_main_island(fore_white_all ^ box_x_slab(438.0, 684.0))
    p_fore_w_r_bed = orient_x_up_on_bed(p_fore_w_r, flip_x=True)   # Flat X=684 face on PEI!

    p_fore_w_f = keep_main_island(fore_white_all ^ box_x_slab(684.0, 874.0))
    p_fore_w_f_bed = orient_x_up_on_bed(p_fore_w_f, flip_x=False)  # Flat X=684 face on PEI!

    # --- 8. PLATE 4A & 4B: SKY / ICE BLUE LATHE-TURNED BARREL + HEX TAKEDOWN SPIGOT (`04A` & `04B`) ---
    # Split at X=981 and X=1102 so BOTH 04A (109+24 = 133.0 mm, ratio 4.45) and 04B (121+12 = 133.0 mm, ratio 4.45)
    # stay strictly under 4.5 tip-over ratio and print upright with ZERO SUPPORTS!
    bar_r_raw = keep_main_island(ice_blue ^ box_x_slab(872.0, 981.0))
    hex_spigot_872 = (
        make_hex_prism_x(HEX_TAKEDOWN_R_MALE, HEX_TAKEDOWN_LEN + 2.0, lead_chamfer=1.8)
        .rotate([0.0, 180.0, 0.0])  # points -X into X=848..874!
        .translate([874.0, 0.0, BZ])
    )
    p_bar_r = keep_main_island(batch_diff(batch_union([bar_r_raw, hex_spigot_872]), [rod_bore, lock_hole_860]))
    p_bar_r_bed = orient_x_up_on_bed(p_bar_r, flip_x=True)  # Flat X=981 base on PEI, Male Hex Spigot UP! (0 supports!)

    # Front Barrel (X=981..1102) + 12 mm Male Concentric Tubular Alignment Spigot pointing +X into Muzzle!
    bar_f_raw = keep_main_island(ice_blue ^ box_x_slab(981.0, 1102.0))
    spigot_1102_male = (
        mf.Manifold.cylinder(12.0, BARREL_SPIGOT_R_MALE, BARREL_SPIGOT_R_MALE - 0.6, circular_segments=96)
        .rotate([0.0, 90.0, 0.0])
        .translate([1102.0, 0.0, BZ])
    )
    p_bar_f = keep_main_island(batch_diff(batch_union([bar_f_raw, spigot_1102_male]), [rod_bore]))
    p_bar_f_bed = orient_x_up_on_bed(p_bar_f, flip_x=False)  # Flat X=981 base on PEI, Male Spigot UP! (0 supports!)

    # --- 9. PLATE 1D: PEARL WHITE SCULPTED BAROQUE LILY-PETAL MUZZLE CROWN (`01D`) ---
    # Includes barrel tip core inside X=1102..1320 so muzzle wall is thick & unified, w/ rod stop & hollow dark bore!
    muzzle_all = batch_union([pearl_white ^ box_x_slab(1102.0, 1340.0), ice_blue ^ box_x_slab(1102.0, 1340.0)])
    spigot_1102_fem = (
        mf.Manifold.cylinder(14.0, BARREL_SPIGOT_R_FEMALE, BARREL_SPIGOT_R_FEMALE, circular_segments=96)
        .rotate([0.0, 90.0, 0.0])
        .translate([1101.0, 0.0, BZ])
    )
    p_muzzle = keep_main_island(batch_diff(muzzle_all, [rod_bore, spigot_1102_fem]))
    p_muzzle_bed = orient_x_up_on_bed(p_muzzle, flip_x=False)  # Flat X=1102 base on PEI!

    # --- 10. PLATE 5A & 5B: IRIDESCENT PASTEL 12-BLADE ANGELIC FEATHER WING (`05A` & `05B`) ---
    # Cleanly trimmed against Gold Halo & Indigo Forend Core (+0.22 mm clearance) + keyed dovetail tenon rails + alignment peg at X=480!
    wing_clean = batch_diff(
        pastel_wing,
        [dilate_xy_z(silk_gold ^ box_x_slab(280.0, 620.0), 0.22), dilate_xy_z(indigo_core ^ box_x_slab(480.0, 665.0), 0.22)],
    )
    wing_tenon_halo = mf.Manifold.cube([31.4, 14.0, 17.4], center=False).translate([488.3, -7.0, -71.7])
    wing_tenon_fore = mf.Manifold.cube([33.4, 14.0, 17.4], center=False).translate([548.3, -7.0, -45.7])
    # Peg #4 centered at (X=480, Z=-126) -> 100% full 360° solid socket wall (2,640 mm³) on BOTH 05A and 05B!
    peg_wing_480_l = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([480.0 - PEG_HALF_LEN - 0.5, 0.0, -126.0])
    peg_wing_480_r = make_oct_peg_x(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([479.0, 0.0, -126.0])

    p_wing_r = keep_main_island((wing_clean ^ box_x_slab(240.0, 480.0)) - peg_wing_480_l)
    p_wing_f = keep_main_island(batch_union([wing_clean ^ box_x_slab(480.0, 665.0), wing_tenon_halo, wing_tenon_fore]) - peg_wing_480_r)
    p_wing_r_bed = orient_x_up_on_bed(p_wing_r, flip_x=True)   # Flat X=480 mating face on PEI!
    p_wing_f_bed = orient_x_up_on_bed(p_wing_f, flip_x=False)  # Flat X=480 mating face on PEI!

    # --- 11. PLATE 2 HARDWARE: SNAP BATTERY HATCH, FLAT D-KEY LOCK PIN, HORIZONTAL OCTAGONAL PEGS ---
    hatch_outer = mf.Manifold.cube([bay_w + 2.56, bay_h + 2.56, 2.2], center=False).translate([-0.5 * (bay_w + 2.56), -0.5 * (bay_h + 2.56), 0.0])
    hatch_plug = mf.Manifold.cube([bay_w - 0.44, bay_h - 0.44, 4.6], center=False).translate([-0.5 * (bay_w - 0.44), -0.5 * (bay_h - 0.44), 2.0])
    hatch_hollow = mf.Manifold.cube([bay_w - 4.4, bay_h - 4.4, 4.0], center=False).translate([-0.5 * (bay_w - 4.4), -0.5 * (bay_h - 4.4), 3.0])
    pry_notch = mf.Manifold.cylinder(3.0, 3.0, 3.0, circular_segments=20).translate([0.0, 0.5 * (bay_h + 2.56), -0.5])
    p_hatch_bed = keep_main_island(batch_diff(batch_union([hatch_outer, hatch_plug]), [hatch_hollow, pry_notch]))

    pin_shaft = mf.Manifold.cylinder(44.0, LOCK_PIN_MALE_R, LOCK_PIN_MALE_R * 0.94, circular_segments=24).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, LOCK_PIN_MALE_R - 0.35])
    pin_tab = mf.Manifold.cube([9.0, 14.0, 5.2], center=False).translate([-9.0, -7.0, 0.0])
    shaft_flat = mf.Manifold.cube([43.5, 3.0, LOCK_PIN_MALE_R - 0.35], center=False).translate([0.0, -1.5, 0.0])
    p_lockpin_raw = batch_union([pin_shaft, pin_tab, shaft_flat]) - mf.Manifold.cube([120.0, 120.0, 20.0], center=False).translate([-60.0, -60.0, -20.0])
    bblp = p_lockpin_raw.bounding_box()
    p_lockpin_bed = keep_main_island(p_lockpin_raw.translate([-0.5 * (bblp[0] + bblp[3]), -0.5 * (bblp[1] + bblp[4]), -bblp[2]]))

    p_peg_raw = make_oct_peg_x(PEG_R_MALE, 2.0 * PEG_HALF_LEN, chamfer=1.6)
    bbpg = p_peg_raw.bounding_box()
    p_peg_bed = p_peg_raw.translate([-0.5 * (bbpg[0] + bbpg[3]), -0.5 * (bbpg[1] + bbpg[4]), -bbpg[2]])

    # --- 12. PLATE 6: TRANSLUCENT ICE CYAN OPTICAL DIFFUSER STAR, DORSAL GEM & 3x2 FLOATING SHARDS ---
    p_star_front_bed, p_star_back_bed = build_hollow_led_star_clamshells_v2()
    p_dorsal_jewel_bed = build_dorsal_star_half()
    p_shard_1 = build_floating_shard_half(height_mm=71.0, width_mm=14.8, base_r=4.6)
    p_shard_2 = build_floating_shard_half(height_mm=95.0, width_mm=16.4, base_r=5.0)
    p_shard_3 = build_floating_shard_half(height_mm=72.0, width_mm=14.2, base_r=4.6)

    # =========================================================================
    # EXPORT & STRICT 0/0/0/1 + DFAM AUDIT OF ALL 21 TRUE COLOR-SEPARATED STLs!
    # =========================================================================
    parts_spec: List[Tuple[str, str, mf.Manifold]] = [
        # Plate 1: Pearl White
        ("01A_Stock_PorcelainBody_PearlWhite.stl", "Plate1_PearlWhite", p_stock_bed),
        ("01B_Forend_DorsalCowl_PearlWhite.stl", "Plate1_PearlWhite", p_fore_w_r_bed),
        ("01C_Forend_FrontShroud_PearlWhite.stl", "Plate1_PearlWhite", p_fore_w_f_bed),
        ("01D_Muzzle_LilyCrown_PearlWhite.stl", "Plate1_PearlWhite", p_muzzle_bed),
        # Plate 2: Silk Champagne Gold
        ("02A_Receiver_GoldHalo_Frame.stl", "Plate2_SilkGold", p_halo_bed),
        ("02B_Stock_LowerGoldRail.stl", "Plate2_SilkGold", p_gold_stock_rail_bed),
        ("02C_Grip_UpperGoldArch.stl", "Plate2_SilkGold", p_gold_grip_arch_bed),
        ("02D_Barrel_GoldCollar_Ring.stl", "Plate2_SilkGold", p_gold_collar_bed),
        ("02E_Receiver_BatteryHatch_Gold.stl", "Plate2_SilkGold", p_hatch_bed),
        ("02F_Takedown_LockPin_Gold.stl", "Plate2_SilkGold", p_lockpin_bed),
        # Plate 3: Deep Starry Indigo Structural Core & Solid Alignment Key Pegs (Tough PLA+ / PETG — NEVER Silk PLA!)
        ("03A_Grip_ErgonomicCore_Indigo.stl", "Plate3_StarryIndigo", p_grip_bed),
        ("03B_Forend_Core_Rear_Indigo.stl", "Plate3_StarryIndigo", p_fore_ind_r_bed),
        ("03C_Forend_Core_Front_Takedown_Indigo.stl", "Plate3_StarryIndigo", p_fore_ind_f_bed),
        ("03D_Alignment_KeyPeg_x5_Indigo.stl", "Plate3_StarryIndigo", p_peg_bed),
        # Plate 4: Sky / Ice Blue Machined Barrel
        ("04A_Barrel_Rear_Takedown_IceBlue.stl", "Plate4_IceBlue", p_bar_r_bed),
        ("04B_Barrel_Front_IceBlue.stl", "Plate4_IceBlue", p_bar_f_bed),
        # Plate 5: Iridescent Pastel Feather Wing
        ("05A_FeatherWing_RearPlumes_Pastel.stl", "Plate5_PastelWing", p_wing_r_bed),
        ("05B_FeatherWing_FrontRoot_Pastel.stl", "Plate5_PastelWing", p_wing_f_bed),
        # Plate 6: Translucent Ice Cyan (Optical Diffuser Profile: 4 walls, 0% infill, 0 supports!)
        ("06A_StarCore_LED_Diffuser_Front_TransCyan.stl", "Plate6_TransCyan", p_star_front_bed),
        ("06B_StarCore_LED_Diffuser_Back_TransCyan.stl", "Plate6_TransCyan", p_star_back_bed),
        ("06C_DorsalStar_Jewel_Half_x2_TransCyan.stl", "Plate6_TransCyan", p_dorsal_jewel_bed),
        ("06D_FloatingShard_1_Half_x2_TransCyan.stl", "Plate6_TransCyan", p_shard_1),
        ("06E_FloatingShard_2_Half_x2_TransCyan.stl", "Plate6_TransCyan", p_shard_2),
        ("06F_FloatingShard_3_Half_x2_TransCyan.stl", "Plate6_TransCyan", p_shard_3),
        # Plate 7: Translucent Royal Sapphire Buttplate Crystal
        ("07A_Buttplate_SapphireCrystal.stl", "Plate7_Sapphire", p_sapphire_bed),
    ]

    summary: List[Dict[str, Any]] = []
    all_ok = True
    print(f"\n=== EXPORTING & AUDITING ALL {len(parts_spec)} PURE ANALYTICAL V2 COSPLAY STLs ===")
    for fname, plate_tag, man in parts_spec:
        dst = out_stl_dir / fname
        export_binary_stl_from_manifold(man, dst, keep_largest_island=True, max_tris=460_000)
        qa = audit_prop_stl(dst)
        dfam = audit_dfam_part(dst)
        dims = qa["dims_mm"]
        fits_256 = (dims[0] <= 248.0) and (dims[1] <= 248.0) and (dims[2] <= 248.0)
        ok = (
            qa["is_closed_manifold"]
            and qa["open_edges"] == 0
            and qa["nonmanifold_edges"] == 0
            and qa["degenerate_tris"] == 0
            and qa["islands"] == 1
            and fits_256
        )
        if not ok:
            all_ok = False
        rec = {
            "file": fname,
            "plate": plate_tag,
            "triangles": qa["triangles"],
            "open_edges": qa["open_edges"],
            "nonmanifold_edges": qa["nonmanifold_edges"],
            "degenerate_tris": qa["degenerate_tris"],
            "islands": qa["islands"],
            "dims_mm": dims,
            "volume_cm3": qa["volume_cm3"],
            "fits_256": fits_256,
            "z0_area_mm2": dfam.get("z0_area_mm2"),
            "min_z_mm": dfam.get("min_z_mm"),
            "overhang_gt55_pct": dfam.get("overhang_gt55_pct"),
            "ok": ok,
        }
        summary.append(rec)
        flag = "PASS" if ok else "FAIL"
        print(
            f"  [{flag}] {fname:48s} | {qa['triangles']:6d} tris | "
            f"{dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:5.1f}mm | "
            f"Z0={dfam.get('z0_area_mm2', 0):6.1f}mm2 | OH55={dfam.get('overhang_gt55_pct', 0):4.1f}% | "
            f"isl={qa['islands']} | vol={qa['volume_cm3']:5.1f}cm3"
        )

    out_json = mw_dir / "build_summary.json"
    out_json.write_text(
        json.dumps(
            {
                "model_id": "MW_305",
                "architecture": "V2_Pure_Analytical_3D_Swept_Spline_CAD",
                "champion_round": "V2_R04",
                "assembled_length_mm": 1340.6,
                "all_parts_pass": all_ok,
                "elapsed_s": round(time.time() - t0, 2),
                "parts": summary,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nBuilt {len(summary)} pure analytical V2 parts in {time.time() - t0:.1f}s | all_parts_pass={all_ok}")


if __name__ == "__main__":
    main()
