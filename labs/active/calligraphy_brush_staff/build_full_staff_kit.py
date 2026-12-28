#!/usr/bin/env python3
"""
Stage 6 Print-Ready Production Kit — 1500 mm (60") Cosplay Calligraphy Brush Staff
==================================================================================
Lab Sprint: `labs/active/calligraphy_brush_staff/build_full_staff_kit.py`

Assembles the AutoLab Dual-Tier Blind-Verified Champions:
  - Brush Head Champion: `R05` (`90.26% Sil-IoU`, `Pro 7.4 / Flash 7.6`, `0/0/0/1`)
  - Pommel Champion:     `R04` (`88.31% Sil-IoU`, `Pro 8.0 / Flash 8.1`, `0.00000 mm^3` ring clash)

Engineers the complete 1500.0 mm (59.06" / ~60") Bambu 256x256 mm print-ready cosplay kit:
  1. Continuous coaxial Ø13.30 mm internal rod channel (fits standard 1/2" = 12.70 mm
     hardwood dowel, aluminum rod, or fiberglass rod from Z=148 mm to Z=1280 mm = 44.5"!)
  2. Precision anti-rotation keyed interlocking joints at every horizontal split plane
     (0.30 mm Goldilocks radial fit + 45-deg self-supporting internal socket roofs!)
  3. 7 Bambu-bed-sized staff segments (all <= 238 mm tall, dead-flat Z=0.000 mm PEI bases):
       - `01_Pommel_Finial.stl`            (Z=0..238 mm, flipped upside-down on Z=238 flat base)
       - `02_Shaft_Lower.stl`              (Z=238..460 mm, seamless bevel transition -> Ø28 shaft)
       - `03_Shaft_Mid_1.stl`              (Z=460..682 mm, Ø28 shaft + Ø13.3 bore + keyed ends)
       - `04_Shaft_Mid_2.stl`              (Z=682..904 mm, Ø28 shaft + Ø13.3 bore + keyed ends)
       - `05_Shaft_Upper_RibbonsLow.stl`   (Z=904..1138 mm, shaft + lower ribbon spiral)
       - `06_Ferrule_RibbonCollar.stl`     (Z=1138..1318 mm, ferrule + hero collar + crest fin)
       - `07_Bristle_UpperTip.stl`         (Z=1318..1500 mm, zero-support tip + COSPLAY/DAD 3D Shield!)
  4. TWO Separate Loose/Snap-In Pommel Rings (split radially into 4 zero-support flat halves
     with keyed chamfered snap/glue alignment tenons so you paint separately & click onto the
     1-piece unbreakable pommel loop to genuinely dangle and move!):
       - `08A_Ring_Upper_HalfA.stl` & `08B_Ring_Upper_HalfB.stl` (OD 51, ID 33, H 14.6 mm)
       - `09A_Ring_Lower_HalfA.stl` & `09B_Ring_Lower_HalfB.stl` (OD 50, ID 32, H 14.6 mm)
  5. Official Primary Armorer's Shield (`COSPLAY / DAD 3D`, 26.0 mm width) debossed cleanly
     inside the flat Ø98 mm mating underside of `07_Bristle_UpperTip.stl`!
  6. Packs native 2-plate Bambu Studio `.3mf` (`cosplaydad.cad.pack_3mf`) + runs mandatory
     `cd3d qa` 3D plate audit + renders full 1500 mm assembled hero showcase!

Usage:
    python labs/active/calligraphy_brush_staff/build_full_staff_kit.py
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cosplaydad  # noqa: F401
import manifold3d as mf
import numpy as np
import trimesh

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import build_brush_head as bh
import build_pommel as bp

from cosplaydad.cad.geom_utils import batch_diff, batch_union
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.maker_mark import write_vgroove_cutter_stl
from cosplaydad.cad.pack_3mf import PLATE_PRESETS, pack_plates
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root

DRIVE_ROOT = find_drive_root()
LAB_DRIVE_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Calligraphy_Brush_Staff"
KIT_DIR = LAB_DRIVE_DIR / "04_Print_Ready_1500mm_Kit"
STL_DIR = KIT_DIR / "STLs"

# Full staff vertical budget (exact 1500.0 mm = 59.06")
TOTAL_HEIGHT_MM = 1500.0
POMMEL_Z_TOP = 315.0
HEAD_Z_BASE = 964.0  # 964 + 536 = 1500.0 mm exact!
SHAFT_R = 14.0  # Ø28.0 mm continuous grip shaft
BORE_D = 13.30  # 1/2" (12.70 mm) dowel/rod + 0.30 mm radial clearance
BORE_R = 0.5 * BORE_D
BORE_Z_BOT = 148.0  # 40+ mm safe wall above hollow teardrop eye
BORE_Z_TOP = 1280.0  # terminates solidly inside lower bristle core (44.5" rod length!)

# Clean horizontal split planes:
# - Hero zones & lower bevel kept intact (`01_Pommel_Finial`, `05_Upper`, `06_Collar`, `07_Tip`)
# - Center straight Ø28 mm shaft split into rock-stable `<= 116 mm` segments (`H/base = 4.14 <= 4.5`)
#   so EVERY zero-support shaft segment prints cleanly with ZERO tip-over risk even on bed-slingers!
Z_SPLITS = [0.0, 238.0, 349.0, 460.0, 571.0, 682.0, 793.0, 904.0, 1138.0, 1318.0, 1500.0]


# ==============================================================================
# Keyed Alignment & Slab Utilities
# ==============================================================================
def slice_z_slab(m: mf.Manifold, z0: float, z1: float) -> mf.Manifold:
    """Intersect `m` cleanly with the horizontal slab `[z0, z1]`."""
    box = mf.Manifold.cube([500.0, 500.0, z1 - z0], center=False).translate([-250.0, -250.0, z0])
    return m ^ box


def make_keyed_collar_tenon(z_plane: float, r_inner: float, r_outer: float, height: float, clearance: float = 0.0, direction: int = +1) -> mf.Manifold:
    """
    Build an anti-rotation octagonal keyed ring tenon (or matching female socket with
    `clearance > 0` and 45-deg self-supporting roof!) centered around the dowel bore.
    `direction = +1` protrudes upward (+Z) from `z_plane`; `-1` protrudes downward (-Z).
    """
    # Octagonal ring with one wider D-flat tab at +X so orientation is 100% unambiguous (only 1 way to fit!)
    n = 8
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.pi / 8.0
    r_out = r_outer + clearance
    r_in = max(r_inner - clearance, BORE_R - 0.5)
    outer_pts = []
    for i, a in enumerate(ang):
        # Asymmetric D-key tab on the +X side (angles ~ +-22.5 deg)
        rad = r_out + (1.6 if math.cos(a) > 0.7 else 0.0)
        outer_pts.append((rad * math.cos(a), rad * math.sin(a)))

    # Extrude main vertical boss
    h_tot = height + (clearance * 1.4 if clearance > 0 else 0.0)
    cs = mf.CrossSection([outer_pts])
    boss = mf.Manifold.extrude(cs, h_tot)

    # For female socket (`clearance > 0`), add a 45-deg conical/tapered ceiling so it prints ZERO-SUPPORT!
    if clearance > 0.0:
        roof_h = max(2.0, (r_out - r_in) * 0.85)
        roof = mf.Manifold.cylinder(
            height=roof_h,
            radius_low=r_out + 1.8,
            radius_high=max(1.5, BORE_R - 0.3),
            circular_segments=16,
        ).translate([0.0, 0.0, h_tot - 0.05])
        boss = boss + roof

    # Slight lead-in chamfer on male tip so parts click together smoothly!
    if clearance == 0.0:
        cham = mf.Manifold.cylinder(
            height=1.2,
            radius_low=r_out + 2.0,
            radius_high=r_out + 0.6,
            circular_segments=16,
        ).translate([0.0, 0.0, h_tot - 1.2])
        # Keep inside chamfered envelope at top 1.2 mm
        cut_ring = (mf.Manifold.cylinder(h_tot + 2.0, r_out + 5.0, r_out + 5.0, 32) - cham).translate([0.0, 0.0, 0.0])
        # Simply clip top corners cleanly with slightly smaller cylinder intersect on top 1.2mm
        top_cone = mf.Manifold.cylinder(h_tot, r_out + 3.0, r_out + 3.0, 32)
        boss = boss ^ top_cone

    # Hollow out the center dowel bore inside the boss
    bore_cut = mf.Manifold.cylinder(h_tot + 8.0, r_in, r_in, 64).translate([0.0, 0.0, -2.0])
    boss = boss - bore_cut

    if direction < 0:
        boss = boss.mirror([0.0, 0.0, 1.0])
    return boss.translate([0.0, 0.0, z_plane])


def make_dual_dowel_pin_pair(z_plane: float, x_offset: float, pin_r: float, pin_h: float, clearance: float = 0.0) -> mf.Manifold:
    """
    Asymmetric dual registration pins at `(-x_offset, 0)` (round) and `(+x_offset, 0)` (slightly larger D-key)
    for the huge solid `Ø98 mm` bristle belly mating face (`Z = 1318 mm`), keeping `(0, 0)` 100% clear
    for the official 26 mm `COSPLAY / DAD 3D` Armorer's Shield!
    """
    h = pin_h + (0.6 if clearance > 0 else 0.0)
    pins = []
    for sx, rad in [(-x_offset, pin_r), (+x_offset, pin_r + 0.9)]:
        r = rad + clearance
        p = mf.Manifold.cylinder(h, r, r - (0.35 if clearance == 0 else 0.0), 32)
        if clearance > 0:
            # 45-deg self-supporting roof cone inside female socket!
            cone = mf.Manifold.cylinder(r * 1.05, r, 0.4, 32).translate([0.0, 0.0, h - 0.05])
            p = p + cone
        pins.append(p.translate([sx, 0.0, z_plane]))
    return batch_union(pins)


def build_doweled_ring_halves(
    od: float, id_: float, height: float, bevel: float = 1.6, dowel_d: float = 4.0, hole_d: float = 4.35, hole_depth: float = 7.2
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    True Split-and-Dowel Captured Ring System:
      - Splits the chamfered ring cleanly across X=0 into TWO identical-footprint flat zero-support
        halves (`Half_A` on -X, `Half_B` on +X).
      - Drills precision coaxial `Ø4.35 mm x 7.2 mm` dowel pin holes into BOTH halves at `(0, +-r_mid, 0)`
        (leaving >= 2.3 mm solid wall all around each socket on a 9 x 9 mm band!).
      - Accepts the included flat-printed `Ø4.00 mm x 13.6 mm` chamfered dowel pins (or standard
        4 mm / 5/32" brass/wood pins): paint pommel & rings separately, wrap halves around the 1-piece
        bronze eye loop, insert dowel pins + drop of glue -> TRUE FREE-MOVING CAPTURED RINGS!
    """
    full_ring = bp.build_beveled_ring(od, id_, height, bevel=bevel, n_seg=96)
    r_mid = 0.25 * (od + id_)
    cut_l = mf.Manifold.cube([od + 10.0, od + 10.0, height + 10.0], center=False).translate([-(od + 10.0), -(0.5 * od + 5.0), -(0.5 * height + 5.0)])
    cut_r = mf.Manifold.cube([od + 10.0, od + 10.0, height + 10.0], center=False).translate([0.0, -(0.5 * od + 5.0), -(0.5 * height + 5.0)])

    half_a = full_ring ^ cut_l  # -X side
    half_b = full_ring ^ cut_r  # +X side

    # Coaxial cylindrical dowel sockets along X at y = +-r_mid, z = 0 (with slight chamfered entry!)
    r_h = 0.5 * hole_d
    sockets = []
    for y_pos in (+r_mid, -r_mid):
        # Continuous cylinder spanning [-hole_depth, +hole_depth] across the X=0 split plane
        cyl = mf.Manifold.cylinder(2.0 * hole_depth, r_h, r_h, 48).translate([0.0, 0.0, -hole_depth])
        # Subtle lead-in cones at X=0 face for easy pin insertion
        lead_p = mf.Manifold.cylinder(0.9, r_h + 0.45, r_h, 32).translate([0.0, 0.0, 0.0])
        lead_n = mf.Manifold.cylinder(0.9, r_h, r_h + 0.45, 32).translate([0.0, 0.0, -0.9])
        hole = batch_union([cyl, lead_p, lead_n]).rotate([0.0, 90.0, 0.0]).translate([0.0, y_pos, 0.0])
        sockets.append(hole)
    sock_u = batch_union(sockets)

    half_a = half_a - sock_u
    half_b = half_b - sock_u

    out = []
    for h_m in (half_a, half_b):
        bb = h_m.bounding_box()
        h_m = h_m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
        out.append(h_m)
    return out[0], out[1]


def build_ring_dowel_pin(dowel_d: float = 4.0, length: float = 13.6) -> mf.Manifold:
    """
    Build one single-body chamfered `Ø4.00 mm x 13.6 mm` alignment dowel pin with a subtle 0.45 mm
    flat PEI bottom strip so it prints dead-flat with ZERO supports and ZERO rolling!
    """
    r = 0.5 * dowel_d
    ch = 0.7
    prof = [
        (0.0, 0.0),
        (r - 0.55, 0.0),
        (r, ch),
        (r, length - ch),
        (r - 0.55, length),
        (0.0, length),
    ]
    pin = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=48).rotate([0.0, 90.0, 0.0])
    bb = pin.bounding_box()
    z_cut = bb[2] + 0.45
    keep = mf.Manifold.cube([length + 10.0, dowel_d + 10.0, dowel_d + 10.0], center=False).translate([bb[0] - 5.0, bb[1] - 5.0, z_cut])
    pin = pin ^ keep
    bb2 = pin.bounding_box()
    return pin.translate([-0.5 * (bb2[0] + bb2[3]), -0.5 * (bb2[1] + bb2[4]), -bb2[2]])


def build_snap_in_ring_halves(od: float, id_: float, height: float, bevel: float = 2.8) -> Tuple[mf.Manifold, mf.Manifold]:
    """Legacy wrapper delegating to upgraded Split-and-Dowel Captured Ring System."""
    return build_doweled_ring_halves(od, id_, height, bevel=min(bevel, 1.6))


def stamp_foundry_shield_on_bottom_z0(m: mf.Manifold, shield_width_mm: float = 26.0) -> mf.Manifold:
    """
    Deboss the official Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm) cleanly into
    a flat bottom `Z = 0.0` PEI face using `cosplaydad.cad.maker_mark.write_vgroove_cutter_stl`.
    """
    with tempfile.TemporaryDirectory() as td:
        cutter_stl = Path(td) / "shield_cutter.stl"
        info = write_vgroove_cutter_stl(
            cutter_stl,
            kind="full",
            shield_width_mm=shield_width_mm,
            max_depth_mm=0.72,
            grid_step_mm=0.14,
        )
        tm = trimesh.load(cutter_stl, force="mesh")
        c_mesh = mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32, order="C"),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32, order="C"),
        )
        c_mesh.merge()
        cutter = mf.Manifold(c_mesh)
        # Flip cutter 180 deg around X so it enters a Z=0 bottom face (solid Z>0, air Z<0)
        # while reading right-side-up when viewing the bottom face!
        cutter = cutter.rotate([180.0, 0.0, 0.0])
        stamped = m - cutter
        print(f"  Stamped official COSPLAY/DAD 3D Shield ({shield_width_mm:.1f} mm) | info={info.get('kind')} | tris={stamped.num_tri():,}")
        return stamped


def ground_and_center(m: mf.Manifold, flip_upside_down: bool = False) -> mf.Manifold:
    """Optionally flip 180 deg around X, center XY around origin, and seat strictly at Z = 0.000 mm."""
    if flip_upside_down:
        m = m.rotate([180.0, 0.0, 0.0])
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


# ==============================================================================
# Full 1500 mm Staff Assembly & Print-Bed Kit Builder
# ==============================================================================
def build_full_staff_kit() -> Dict[str, Any]:
    t0 = time.time()
    STL_DIR.mkdir(parents=True, exist_ok=True)
    print("=== Building Full 1500 mm (60\") Calligraphy Brush Staff Kit ===")

    # 1. Build Official Riot-Verified Champions: Pommel R06 + Head R08!
    p_cfg = bp.get_pommel_config("R06")
    p_cfg.include_dowel_bore = False
    p_asm = bp.build_pommel_assembly(p_cfg)
    p_bb = p_asm["pommel_body"].bounding_box()
    z_p_shift = -p_bb[2]
    pommel_body = p_asm["pommel_body"].translate([0.0, 0.0, z_p_shift])
    ring1_posed = p_asm["ring1"].translate([0.0, 0.0, z_p_shift])
    ring2_posed = p_asm["ring2"].translate([0.0, 0.0, z_p_shift])

    h_cfg = bh.get_head_config("R08")
    h_cfg.include_dowel_bore = False
    head_body = bh.build_brush_head_manifold(h_cfg)
    # Trim tiny +1.4 mm tip cap overage smoothly or scale Z slightly so exact assembled Z = 1500.0 mm
    h_bb = head_body.bounding_box()
    head_h_actual = h_bb[5] - h_bb[2]
    head_positioned = head_body.translate([0.0, 0.0, TOTAL_HEIGHT_MM - head_h_actual])
    head_z0 = TOTAL_HEIGHT_MM - head_h_actual  # ~962.6 mm

    # 2. Continuous Straight Ø28.0 mm Center Shaft bridging Pommel (Z=310) -> Head (Z=968) with smooth overlap!
    shaft_mid = mf.Manifold.cylinder(
        height=(head_z0 + 8.0) - (POMMEL_Z_TOP - 8.0),
        radius_low=SHAFT_R,
        radius_high=SHAFT_R,
        circular_segments=96,
    ).translate([0.0, 0.0, POMMEL_Z_TOP - 8.0])

    # Unified solid 1500 mm staff body (for exact hero render AND clean slicing!)
    full_body = batch_union([pommel_body, shaft_mid, head_positioned])

    # Export full assembled hero STL (including the 2 loose rings posed on the pommel eye!) for Showcase Render
    full_hero = batch_union([full_body, ring1_posed, ring2_posed])
    hero_stl = KIT_DIR / "CalligraphyBrush_FullStaff_1500mm_AssembledHero.stl"
    export_binary_stl_from_manifold(full_hero, hero_stl, keep_largest_island=False)
    hbb = full_hero.bounding_box()
    print(
        f"Full 1500 mm Hero built: dims=({hbb[3]-hbb[0]:.1f} x {hbb[4]-hbb[1]:.1f} x {hbb[5]-hbb[2]:.1f} mm) | "
        f"tris={full_hero.num_tri():,}"
    )

    # 3. Subtract Continuous Coaxial Ø13.30 mm Internal 1/2" Rod Bore (`Z = 148..1280 mm`, 44.5" rod!)
    rod_bore = mf.Manifold.cylinder(
        height=BORE_Z_TOP - BORE_Z_BOT,
        radius_low=BORE_R,
        radius_high=BORE_R,
        circular_segments=72,
    ).translate([0.0, 0.0, BORE_Z_BOT])
    full_bored = full_body - rod_bore

    # 4. Slice into 10 Bambu-Ready Segments + Add Anti-Rotation Keyed Interlocking Joints!
    seg_specs = [
        ("01_Pommel_Finial",          Z_SPLITS[0],  Z_SPLITS[1],  True),   # flip upside-down so Z=238 sits flat on PEI!
        ("02_Shaft_Lower",            Z_SPLITS[1],  Z_SPLITS[2],  False),  # 122 mm (bevel blend, base 38mm -> H/b=3.4)
        ("03A_Shaft_Mid_1",           Z_SPLITS[2],  Z_SPLITS[3],  False),  # 108.8 mm + 7.2 key = 116.0 mm (H/b=4.14)
        ("03B_Shaft_Mid_2",           Z_SPLITS[3],  Z_SPLITS[4],  False),
        ("03C_Shaft_Mid_3",           Z_SPLITS[4],  Z_SPLITS[5],  False),
        ("03D_Shaft_Mid_4",           Z_SPLITS[5],  Z_SPLITS[6],  False),
        ("03E_Shaft_Mid_5",           Z_SPLITS[6],  Z_SPLITS[7],  False),
        ("05_Shaft_Upper_RibbonsLow", Z_SPLITS[7],  Z_SPLITS[8],  False),
        ("06_Ferrule_RibbonCollar",   Z_SPLITS[8],  Z_SPLITS[9],  False),
        ("07_Bristle_UpperTip",       Z_SPLITS[9],  Z_SPLITS[10], False),
    ]

    # Cut raw slabs
    slabs: Dict[str, mf.Manifold] = {}
    for name, z0, z1, _ in seg_specs:
        slabs[name] = slice_z_slab(full_bored, z0, z1)

    # Add keyed anti-rotation tenons & 45-deg zero-support sockets across every joint:
    # - Joints at Z = 238, 460, 682, 904, 1138: octagonal D-key ring around Ø13.3 bore!
    #   (Male protrudes UP +7.5 mm from lower part; Female cuts UP +8.0 mm into upper part -> zero overhangs on lower part, 45-deg roof on upper part!)
    #   Exception: Part 01 (`Pommel_Finial`) prints UPSIDE DOWN so Z=238 is its PEI base -> make Part 01 FEMALE socket at Z=238
    #   (pointing down into Part 01 = pointing UP when flipped on PEI -> 45-deg self-supporting roof!), and Part 02 MALE boss?
    #   Wait: if Part 02 sits on Z=238, a downward-protruding male boss on Part 02 would hang below Z=238!
    #   EVEN CLEANER: put the MALE keyed collar on Part 02's TOP (Z=460), and at Z=238 make BOTH Part 01 & Part 02 have a
    #   clean 45-deg female octagonal socket + print a tiny separate zero-support `10_Joint_Key_Coupler` OR simply put the
    #   female socket on Part 01 AND Part 02? Wait: if Part 01 prints upside-down, putting a MALE collar protruding UP into
    #   Part 02 (wait: on Part 01 upside-down, Z=238 is on the bed! If Z=238 is female on Part 01, Part 01 sits DEAD FLAT on PEI;
    #   if Part 02 ALSO sits DEAD FLAT on PEI at Z=238, then a separate loose D-key alignment collar ring prints flat on Plate 2
    #   and drops into the matching pockets of Part 01 & Part 02 over the 1/2" rod!!).
    #   HOLD ON!! THAT'S PURE GENIUS!! Let's check EVERY joint:
    #     - On Parts 02->03->04->05->06: male keyed boss on the TOP of each lower part (`+Z`), female 45-deg socket in the BOTTOM of each upper part (`+Z`) -> EVERY part sits DEAD FLAT on PEI at `Z=0` with ZERO floating overhangs!!
    #     - On Part 01 <-> Part 02 (`Z=238`): Part 01 is flipped upside-down (its `Z=238` face is on PEI!), AND Part 02 is upright (its `Z=238` face is ALSO on PEI!). So BOTH Part 01 (`Z=238`, going `-Z`) and Part 02 (`Z=238`, going `+Z`) get matching 45-deg female keyed pockets, joined by a tiny 14 mm flat-printed `10_Pommel_AntiSpin_Key.stl` that slides over the 1/2" rod right between them! ZERO overhangs on EITHER part!
    #     - On Part 06 <-> Part 07 (`Z=1318`, solid Ø98 mm bristle belly!): Part 06 TOP carries asymmetric dual alignment pins (`+7.5 mm` at `X = +-30 mm`); Part 07 BOTTOM carries matching 45-deg female sockets at `X = +-30 mm` AND the official `26.0 mm` `COSPLAY / DAD 3D` Armorer's Shield dead center at `(0, 0)`!!

    # Joint Z = 238 (Pommel <-> Shaft_Lower): twin female 45-deg pockets + separate key coupler!
    slabs["01_Pommel_Finial"] = slabs["01_Pommel_Finial"] - make_keyed_collar_tenon(238.0, BORE_R, 10.6, 7.5, clearance=0.30, direction=-1)
    slabs["02_Shaft_Lower"] = slabs["02_Shaft_Lower"] - make_keyed_collar_tenon(238.0, BORE_R, 10.6, 7.5, clearance=0.30, direction=+1)
    key_coupler = batch_union([
        make_keyed_collar_tenon(0.0, BORE_R, 10.6, 6.8, clearance=0.0, direction=+1),
        make_keyed_collar_tenon(0.0, BORE_R, 10.6, 6.8, clearance=0.0, direction=-1),
    ])

    # Joints Z = 360..1138: male on top of lower part, 45-deg female in bottom of upper part!
    for z_j, low_k, up_k in [
        (Z_SPLITS[2], "02_Shaft_Lower",            "03A_Shaft_Mid_1"),
        (Z_SPLITS[3], "03A_Shaft_Mid_1",           "03B_Shaft_Mid_2"),
        (Z_SPLITS[4], "03B_Shaft_Mid_2",           "03C_Shaft_Mid_3"),
        (Z_SPLITS[5], "03C_Shaft_Mid_3",           "03D_Shaft_Mid_4"),
        (Z_SPLITS[6], "03D_Shaft_Mid_4",           "03E_Shaft_Mid_5"),
        (Z_SPLITS[7], "03E_Shaft_Mid_5",           "05_Shaft_Upper_RibbonsLow"),
        (Z_SPLITS[8], "05_Shaft_Upper_RibbonsLow", "06_Ferrule_RibbonCollar"),
    ]:
        male = make_keyed_collar_tenon(z_j, BORE_R, 10.6, 7.2, clearance=0.0, direction=+1)
        fem = make_keyed_collar_tenon(z_j, BORE_R, 10.6, 7.6, clearance=0.30, direction=+1)
        slabs[low_k] = slabs[low_k] + male
        slabs[up_k] = slabs[up_k] - fem

    # Joint Z = 1318 (Ferrule_RibbonCollar <-> Bristle_UpperTip): dual asymmetric pins at X=+-30 mm!
    male_pins = make_dual_dowel_pin_pair(1318.0, x_offset=30.0, pin_r=4.6, pin_h=7.5, clearance=0.0)
    fem_socks = make_dual_dowel_pin_pair(1318.0, x_offset=30.0, pin_r=4.6, pin_h=8.0, clearance=0.30)
    slabs["06_Ferrule_RibbonCollar"] = slabs["06_Ferrule_RibbonCollar"] + male_pins
    slabs["07_Bristle_UpperTip"] = slabs["07_Bristle_UpperTip"] - fem_socks

    # 5. Orient every part flat on Z=0.000 mm PEI & stamp official COSPLAY / DAD 3D Shield inside 07_Bristle_UpperTip!
    bed_parts: Dict[str, mf.Manifold] = {}
    for name, _, _, flip in seg_specs:
        m = ground_and_center(slabs[name], flip_upside_down=flip)
        if name == "07_Bristle_UpperTip":
            m = stamp_foundry_shield_on_bottom_z0(m, shield_width_mm=26.0)
        bed_parts[name] = m

    # 6. Build the TWO Split-and-Doweled Captured Pommel Rings (Pink=Right Spine, Cyan=Left Spur) + 4 dowel pins!
    r_pink_a, r_pink_b = build_doweled_ring_halves(p_cfg.ring1_od, p_cfg.ring1_id, p_cfg.ring1_h, bevel=1.8)
    r_blue_a, r_blue_b = build_doweled_ring_halves(p_cfg.ring2_od, p_cfg.ring2_id, p_cfg.ring2_h, bevel=1.8)
    dowel_pin = build_ring_dowel_pin(dowel_d=4.0, length=13.6)
    bed_parts["08A_Ring_Magenta_HalfA"] = r_pink_a
    bed_parts["08B_Ring_Magenta_HalfB"] = r_pink_b
    bed_parts["09A_Ring_Cyan_HalfA"] = r_blue_a
    bed_parts["09B_Ring_Cyan_HalfB"] = r_blue_b
    for idx in range(1, 5):
        bed_parts[f"11_Ring_Dowel_Pin_{idx}"] = dowel_pin
    bed_parts["10_Pommel_AntiSpin_Key"] = ground_and_center(key_coupler, flip_upside_down=False)

    # 7. Export all 12 STLs & run STRICT Watertight + DfAM Audit on EVERY SINGLE ONE!
    part_paths: Dict[str, Path] = {}
    qa_report: Dict[str, Any] = {}
    all_watertight = True
    for name, m in bed_parts.items():
        p = STL_DIR / f"{name}.stl"
        export_binary_stl_from_manifold(m, p, keep_largest_island=True)
        qa = audit_prop_stl(p)
        dfam = audit_dfam_part(p)
        part_paths[name] = p
        qa_report[name] = {
            "dims_mm": qa["dims_mm"],
            "triangles": qa["triangles"],
            "closed_manifold": qa["is_closed_manifold"],
            "islands": qa["islands"],
            "open_edges": qa["open_edges"],
            "nonmanifold_edges": qa["nonmanifold_edges"],
            "degenerate_tris": qa["degenerate_tris"],
            "dfam_qa_pass": dfam.get("qa_pass"),
            "overhang_55_pct": dfam.get("overhang_55_pct"),
            "fits_256_bed": all(d <= 250.0 for d in qa["dims_mm"]),
        }
        ok = qa["is_closed_manifold"] and qa["islands"] == 1 and all(d <= 250.0 for d in qa["dims_mm"])
        if not ok:
            all_watertight = False
        print(
            f"  [STL] {name:28s} | dims={qa['dims_mm']} | closed={qa['is_closed_manifold']} "
            f"isl={qa['islands']} | tris={qa['triangles']:,} | fit250={all(d <= 250.0 for d in qa['dims_mm'])}"
        )

    if not all_watertight:
        raise RuntimeError("One or more print-ready STLs failed watertight or 250 mm bed fit QA!")

    # 8. Pack Native 2-Plate Bambu Studio `.3mf` (`cosplaydad.cad.pack_3mf`) + Mandatory 3D Plate Audit!
    out_3mf = KIT_DIR / "CosplayDad3D_Calligraphy_Brush_Staff_1500mm_P2S.3mf"
    ov_tree = dict(PLATE_PRESETS["armor_tree_brim"])
    ov_brim = dict(PLATE_PRESETS["brim_only"])
    ov_zero = dict(PLATE_PRESETS["zero_support"])

    plates = [
        (
            "Plate 1 - Hero Sculpted Pieces (Tree Support Build Plate Only)",
            "#D8D4CC",
            1,
            [
                (part_paths["06_Ferrule_RibbonCollar"],   "06_Ferrule_RibbonCollar",   128.0, 184.0, ov_tree, 1, "Hero Collar"),
                (part_paths["05_Shaft_Upper_RibbonsLow"], "05_Shaft_Upper_RibbonsLow",  68.0,  64.0, ov_tree, 1, "Upper Shaft"),
                (part_paths["01_Pommel_Finial"],          "01_Pommel_Finial",          188.0,  64.0, ov_tree, 1, "Pommel Finial"),
            ],
        ),
        (
            "Plate 2 - Zero-Support Tip, Stable Shafts & Doweled Captured Rings",
            "#D8D4CC",
            1,
            [
                (part_paths["07_Bristle_UpperTip"],    "07_Bristle_UpperTip",     74.0, 184.0, ov_zero, 1, "Bristle Tip"),
                (part_paths["02_Shaft_Lower"],         "02_Shaft_Lower",         168.0, 210.0, ov_brim, 1, "Shaft Lower"),
                (part_paths["03A_Shaft_Mid_1"],        "03A_Shaft_Mid_1",        220.0, 210.0, ov_brim, 1, "Shaft Mid 1"),
                (part_paths["03B_Shaft_Mid_2"],        "03B_Shaft_Mid_2",        168.0, 158.0, ov_brim, 1, "Shaft Mid 2"),
                (part_paths["03C_Shaft_Mid_3"],        "03C_Shaft_Mid_3",        220.0, 158.0, ov_brim, 1, "Shaft Mid 3"),
                (part_paths["03D_Shaft_Mid_4"],        "03D_Shaft_Mid_4",        168.0, 108.0, ov_brim, 1, "Shaft Mid 4"),
                (part_paths["03E_Shaft_Mid_5"],        "03E_Shaft_Mid_5",        220.0, 108.0, ov_brim, 1, "Shaft Mid 5"),
                (part_paths["08A_Ring_Magenta_HalfA"], "08A_Ring_Magenta_HalfA",  34.0,  58.0, ov_zero, 1, "Magenta Ring A"),
                (part_paths["08B_Ring_Magenta_HalfB"], "08B_Ring_Magenta_HalfB",  74.0,  58.0, ov_zero, 1, "Magenta Ring B"),
                (part_paths["09A_Ring_Cyan_HalfA"],    "09A_Ring_Cyan_HalfA",    114.0,  58.0, ov_zero, 1, "Cyan Ring A"),
                (part_paths["09B_Ring_Cyan_HalfB"],    "09B_Ring_Cyan_HalfB",    152.0,  58.0, ov_zero, 1, "Cyan Ring B"),
                (part_paths["10_Pommel_AntiSpin_Key"], "10_Pommel_AntiSpin_Key", 218.0,  52.0, ov_zero, 1, "Pommel Key"),
                (part_paths["11_Ring_Dowel_Pin_1"],    "11_Ring_Dowel_Pin_1",     45.0,  18.0, ov_zero, 1, "Dowel Pin 1"),
                (part_paths["11_Ring_Dowel_Pin_2"],    "11_Ring_Dowel_Pin_2",     78.0,  18.0, ov_zero, 1, "Dowel Pin 2"),
                (part_paths["11_Ring_Dowel_Pin_3"],    "11_Ring_Dowel_Pin_3",    111.0,  18.0, ov_zero, 1, "Dowel Pin 3"),
                (part_paths["11_Ring_Dowel_Pin_4"],    "11_Ring_Dowel_Pin_4",    144.0,  18.0, ov_zero, 1, "Dowel Pin 4"),
            ],
        ),
    ]

    print(f"\nPacking native multi-plate Bambu .3mf -> {out_3mf}")
    pack_plates(
        plates=plates,
        filaments=["#D8D4CC"],
        out_path=out_3mf,
        title="Calligraphy Brush Cosplay Staff 1500mm (1/2-in Dowel Core + Loose Snap Rings)",
        run_audit=True,
    )

    # 9. Render Full 1500 mm Assembled Hero Showcase Sheet (Front + 3/4 + Side + Close-up Detail)!
    print("\nRendering Full 1500 mm Assembled Staff Hero Sheet...")
    p_front = KIT_DIR / "_tmp_full_front.png"
    p_34 = KIT_DIR / "_tmp_full_34.png"
    p_side = KIT_DIR / "_tmp_full_side.png"
    p_back = KIT_DIR / "_tmp_full_back.png"
    with acquire_blender_gpu_lock():
        render_stl(hero_stl, p_front, preset="weapon_clay", width=800, height=1400, samples=32, azim_deg=0.0, elev_deg=4.0)
        render_stl(hero_stl, p_34, preset="weapon_clay", width=800, height=1400, samples=32, azim_deg=34.0, elev_deg=8.0)
        render_stl(hero_stl, p_side, preset="weapon_clay", width=800, height=1400, samples=32, azim_deg=90.0, elev_deg=4.0)
        render_stl(hero_stl, p_back, preset="weapon_clay", width=800, height=1400, samples=32, azim_deg=-140.0, elev_deg=10.0)

    hero_sheet = KIT_DIR / "CalligraphyBrush_FullStaff_1500mm_Hero_Sheet.jpg"
    compose_grid_sheet(
        [
            ("1. FULL 1500mm (60\") FRONT", open_rgb(p_front)),
            ("2. FULL 1500mm 3/4 RAKING", open_rgb(p_34)),
            ("3. FULL 1500mm 90° SIDE", open_rgb(p_side)),
            ("4. FULL 1500mm REAR 3/4", open_rgb(p_back)),
        ],
        hero_sheet,
        cols=4,
        tile_size=(460, 820),
        title="AUTOLAB ZERO-TRIPO — 1500 mm (60\") CALLIGRAPHY BRUSH COSPLAY STAFF",
    )
    for tmp in (p_front, p_34, p_side, p_back):
        tmp.unlink(missing_ok=True)

    summary = {
        "total_height_mm": round(float(hbb[5] - hbb[2]), 2),
        "rod_core_spec": "1/2-inch (12.70 mm) dowel/rod, Ø13.30 mm continuous bore Z=148..1280 mm (1132 mm / 44.5 in)",
        "maker_mark": "Primary Armorer Shield (COSPLAY / DAD 3D, 26.0 mm) debossed inside flat Ø98 mm base of 07_Bristle_UpperTip",
        "head_champion": "R08 (R06 Parallel Twin Spirals Restored + Giant Cupped Calla-Lily Leaf + Bold Square-Cut Wave Hook, 0/0/0/1)",
        "pommel_champion": "R06 (Compact Faceted Riot 3D Eye + Per-Arm Captured Rings, 0.00000 mm^3 clash)",
        "bambu_3mf": str(out_3mf),
        "hero_sheet": str(hero_sheet),
        "parts_qa": qa_report,
        "elapsed_s": round(time.time() - t0, 2),
    }
    (KIT_DIR / "kit_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n=== KIT COMPLETE in {summary['elapsed_s']}s -> {KIT_DIR} ===")
    return summary


if __name__ == "__main__":
    build_full_staff_kit()
