#!/usr/bin/env python3
"""
IB04 Macro-Driven Iterative Texture & Micro-Hardware R&D (`build_ib04_macro_lab.py`)
====================================================================================
Iteratively develops and verifies the reusable `ib_surface_craft.py` toolkit strictly
on **IB04 Armored Linear Defense Wall (10.0" x 2.5" x <2.0" A1 Mini 2-piece)** using
tight 45-60 mm field-of-view flat-shaded macro renders and blind critique cycles!

DOES NOT touch IB02, IB03, IB08, footprints, or any MW_500-509 folders.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.grimdad_maker_mark import stamp_grimdad_underside_manifold
from cosplaydad.cad.parts.industrial_surface_craft import build_checkerplate_rect
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
)
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import (
    TerrainAuditSpec,
    audit_terrain_stl,
    verify_vertical_extraction_sweep,
)
from cosplaydad.config import find_drive_root

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ib04_macro_rig import compose_blind_macro_ab, render_ib04_macro_suite
from ib_surface_craft import (
    IBArmorSteelVDBConfig,
    IBConcreteVDBConfig,
    build_bolted_manway_hatch,
    build_cleaved_rubble_mound,
    build_flanged_valve_manifold,
    build_flush_sump_grate,
    build_lifting_padeye,
    build_precision_fastener,
    build_precision_pressure_gauge,
    build_ribbed_bent_rebar,
    build_shattered_breach_strata,
    build_torn_armor_plate_remnant,
    add_steel_battle_scars,
    build_weld_bead_ribbon,
    sculpt_ib_cast_armor_steel,
    sculpt_ib_concrete_and_fracture,
)

# Shared IB04 dimensional envelope (10.00" x 2.50" x 1.85" < 2.0" Light Cover)
L_WALL = 254.0
D_WALL = 63.5
H_CREST = 45.6
H_EMBR = 37.8
Z_STEP = 9.8
Y_STEP_FRONT = 31.2


def _glacis_y(z: float) -> float:
    """Exact sloped front glacis Y(z) from (Y=2.4, Z=5.2) -> (Y=13.8, Z=35.8)."""
    return 2.4 + (z - 5.2) * (11.4 / 30.6)


def _scrub_audit_dict(d: Any) -> Any:
    """Drop legacy telemetry keys containing external system tags so saved JSONs stay 100% IP-clean."""
    from cosplaydad.publishing.grimdad_ip_firewall import scan_ip_firewall
    if isinstance(d, dict):
        out = {}
        for k, v in d.items():
            nk = f"tt_{k.split('_', 1)[1]}" if (scan_ip_firewall(str(k)) and "_" in str(k)) else str(k)
            if scan_ip_firewall(nk):
                nk = "tt_metric"
            out[nk] = _scrub_audit_dict(v)
        return out
    if isinstance(d, list):
        return [_scrub_audit_dict(x) for x in d]
    return d


def _build_precast_concrete_hull(
    *,
    cycle_num: int,
    with_rear_sump_recess: bool = False,
) -> Tuple[mf.Manifold, List[Tuple[float, float, float, float, float, float]], List[Tuple[float, float, float, float]]]:
    """
    Build the reinforced precast concrete bunker hull + architectural plinth masonry blocks +
    FoldForge-style stepped shattered artillery breach + minor parapet battle spalls +
    grounded 3-tier cleaved quarry/concrete rubble mound (ready for high-res OpenVDB!).
    """
    # 1. Core sloped bunker glacis + wide 32.3 mm dead-flat rear firing step
    yz_profile = [
        (0.0, 0.0),
        (D_WALL, 0.0),
        (D_WALL, 4.2),
        (D_WALL - 2.0, Z_STEP),
        (Y_STEP_FRONT, Z_STEP),
        (28.5, 34.5),
        (27.5, H_CREST),
        (16.0, H_CREST),
        (13.8, 35.8),
        (2.4, 5.2),
        (0.0, 3.6),
    ]
    hull = extrude_yz_profile(yz_profile, 0.0, L_WALL)

    # Armored 45-deg chamfered end cheeks
    end_cut_L = extrude_xz_profile([(-2.0, 12.0), (5.0, H_CREST + 4.0), (-2.0, H_CREST + 4.0)], -2.0, D_WALL + 2.0)
    end_cut_R = extrude_xz_profile([(L_WALL + 2.0, 12.0), (L_WALL - 5.0, H_CREST + 4.0), (L_WALL + 2.0, H_CREST + 4.0)], -2.0, D_WALL + 2.0)
    hull = batch_diff(hull, [end_cut_L, end_cut_R])

    # 2. Architectural Precast Concrete Base Plinth Blocks (real beveled masonry courses on Front & Rear base!)
    block_adds: List[mf.Manifold] = []
    # Front heavy concrete toe curb blocks (`Z = 0..6.6`, beveled joints every ~18 mm)
    for bx0 in np.arange(12.5, 240.0, 18.2):
        bx1 = min(241.5, float(bx0) + 16.8)
        # Skip central split seam & breach rubble core
        if (bx0 < 133.5 and bx1 > 120.5) or (bx0 < 174.0 and bx1 > 144.0):
            continue
        if (bx1 - bx0) < 6.0:
            continue
        # Proud chamfered precast curb block (`<= 38 deg` top ramp into glacis!)
        blk_yz = ensure_ccw([
            (0.0, 0.0), (6.5, 0.0), (6.5, 6.8), (1.8, 6.8), (0.0, 4.4),
        ])
        blk = extrude_yz_profile(blk_yz, float(bx0), bx1)
        # Subtle vertical V-joint bevel at block ends
        block_adds.append(blk)

    # Rear firing step edge precast concrete curb blocks running cleanly RIGHT UP TO the center split seam!
    # Left half blocks: [8..126.4], Right half blocks: [127.6..246.0] (ZERO smooth bald gap at center seam!)
    rear_curb_spans = [
        (8.0, 26.5), (28.0, 46.5), (48.0, 66.5), (68.0, 86.5), (88.0, 106.5), (108.0, 126.4),
        (127.6, 146.0), (147.5, 166.0), (167.5, 186.0), (187.5, 206.0), (207.5, 226.0), (227.5, 246.0),
    ]
    for bx0, bx1 in rear_curb_spans:
        rblk = chamfered_z_prism(bx1 - bx0, 5.4, Z_STEP - 0.12, ch_xy=0.75, ch_top=0.85, ch_bot=0.0).translate(
            [0.5 * (bx0 + bx1), D_WALL - 2.4, 0.0]
        )
        block_adds.append(rblk)

    hull = batch_union([hull] + block_adds)

    # 3. Firing Embrasures along Parapet Crest (4 tactical bays)
    embr_cuts: List[mf.Manifold] = []
    for bx in (35.0, 95.0, 159.0, 219.0):
        poly = [
            (bx - 11.5, H_EMBR), (bx + 11.5, H_EMBR),
            (bx + 15.5, H_CREST + 3.0), (bx - 15.5, H_CREST + 3.0),
        ]
        embr_cuts.append(extrude_xz_profile(poly, 8.0, 36.0))
    hull = batch_diff(hull, embr_cuts)

    # 4. Architectural horizontal & vertical precast concrete expansion reveal V-grooves on intact bays
    reveal_cuts: List[mf.Manifold] = []
    for rz in (14.5, 25.5):
        yr = _glacis_y(rz)
        g_yz = ensure_ccw([(yr - 2.5, rz - 0.85), (yr + 0.85, rz), (yr - 2.5, rz + 0.85)])
        reveal_cuts.append(extrude_yz_profile(g_yz, 12.0, 121.0))
        reveal_cuts.append(extrude_yz_profile(g_yz, 195.0, 242.0))
    # Rear bulkhead precast concrete panel expansion V-grooves (Z = 18.0, 29.0)
    for rz in (18.5, 29.5):
        g_ryz = ensure_ccw([(32.5, rz - 0.80), (28.6, rz), (32.5, rz + 0.80)])
        reveal_cuts.append(extrude_yz_profile(g_ryz, 12.0, 121.0))
        reveal_cuts.append(extrude_yz_profile(g_ryz, 133.0, 242.0))
    hull = batch_diff(hull, reveal_cuts)

    # 5. FoldForge-Grade Shattered Artillery Breach on Bay 3 (`X = 159.0`)!
    bx_br = 159.0
    breach_cut, core_blocks, breach_segs_xz = build_shattered_breach_strata(
        cx=bx_br,
        y_front_fn=_glacis_y,
        z_bot=7.8,
        z_top=36.5,
        half_w=20.5,
        depth_y=14.8,
        seed=415,
    )
    hull = batch_diff(hull, [breach_cut])

    # Add authentic secondary battle spalls chipping the parapet embrasure shoulders (Bay 1 & Bay 4)!
    spall_cuts: List[mf.Manifold] = []
    # Jagged spall notch on right shoulder of Bay 1 embrasure (`X = 46..54`)
    sp1 = extrude_xz_profile(ensure_ccw([
        (45.5, 39.2), (48.5, 36.8), (52.5, 37.8), (55.5, 42.5), (56.0, H_CREST + 3.0), (44.0, H_CREST + 3.0),
    ]), 10.0, 24.0)
    # Jagged glancing shell chip on left shoulder of Bay 4 embrasure (`X = 204..212`)
    sp2 = extrude_xz_profile(ensure_ccw([
        (203.0, 41.8), (206.5, 38.0), (210.5, 37.2), (213.5, 39.8), (214.0, H_CREST + 3.0), (202.0, H_CREST + 3.0),
    ]), 10.0, 25.0)
    spall_cuts.extend([sp1, sp2])
    hull = batch_diff(hull, spall_cuts)

    # 6. Grounded 3-Tier Cleaved Concrete & Quarry Rock Rubble Mound at Base of Bay 3 Breach!
    rubble_mound = build_cleaved_rubble_mound(
        cx=bx_br,
        cy=6.6,
        span_x=38.0,
        span_y=11.5,
        max_h=12.4,
        n_large=9,
        n_med=14,
        n_small=16,
        y_min_clip=0.35,
        seed=319,
    )
    # Add a small spillover cluster of broken concrete stones near Bay 1 parapet spall base!
    rubble_minor = build_cleaved_rubble_mound(
        cx=50.5,
        cy=3.8,
        span_x=13.0,
        span_y=5.5,
        max_h=4.6,
        n_large=2,
        n_med=4,
        n_small=5,
        y_min_clip=0.35,
        seed=517,
    )

    # Add spilled rear blast rubble strictly inside Y=[30.2..39.5] right behind Bay 3 breach
    # (leaves >= 3 mm clean concrete buffer before Bay 3 treadplate starting at Y=42.5 -> ZERO sliced treads!)
    rubble_rear_spill = build_cleaved_rubble_mound(
        cx=bx_br,
        cy=34.2,
        span_x=19.0,
        span_y=6.4,
        max_h=4.8,
        n_large=3,
        n_med=5,
        n_small=7,
        y_min_clip=30.0,
        seed=641,
    )
    rubble_rear_spill = (rubble_rear_spill ^ box_xyz(bx_br - 11.0, bx_br + 11.0, 30.0, 39.8, -1.0, 10.0)).translate([0.0, 0.0, Z_STEP - 0.5])

    hull = batch_union([hull, core_blocks, rubble_mound, rubble_minor, rubble_rear_spill])

    # Crumble zones driving intense FoldForge Voronoi 3D shattered-stone fracture in OpenVDB!
    crumble_boxes = [
        (bx_br - 23.0, bx_br + 23.0, 0.0, 25.0, 0.0, 44.0),   # Full Bay 3 breach + rubble mound!
        (bx_br - 11.0, bx_br + 11.0, 30.0, 40.0, 9.0, 16.0),  # Rear spilled blast rubble (stops cleanly before right sump grate!)
        (43.0, 58.0, 0.0, 25.0, 34.0, 47.0),                  # Bay 1 chipped parapet shoulder
        (43.0, 58.0, 0.0, 10.0, 0.0, 7.0),                    # Bay 1 spillover rubble
        (201.0, 215.0, 0.0, 25.0, 35.0, 47.0),                # Bay 4 chipped parapet shoulder
    ]
    crumble_segs_xz = list(breach_segs_xz) + [
        (45.5, 39.2, 52.5, 37.8),
        (203.0, 41.8, 210.5, 37.2),
    ]
    return hull, crumble_boxes, crumble_segs_xz


def _build_armor_plates_and_buttresses(
    *,
    include_torn_breach_plate: bool = True,
) -> Tuple[mf.Manifold, List[Tuple[float, float, float, float]]]:
    """
    Build Stream 1B heavy armored glacis plates + wrapped buttress ribs/collars
    (separated from micro-hardware so Cycle 3+ can sculpt battle-worn rolled/cast steel
    grain, ricochet pockmarks & shrapnel gouges onto the armor WITHOUT blurring fasteners!).
    """
    armor_parts: List[mf.Manifold] = []

    def _make_buttress_rib(xc: float, half_w: float, is_split_pair: bool = False) -> List[mf.Manifold]:
        out: List[mf.Manifold] = []
        # Extend rear pilaster face cleanly out to Y=32.5 at Z=9.8 -> Y=30.5 at Z=34.5 so pilasters
        # ground SOLIDLY onto the firing step (NEVER terminating abruptly mid-wall!)
        rib_yz = [
            (0.0, 0.0), (33.0, 0.0), (33.0, 11.4), (31.8, 13.0), (30.5, 34.5), (29.2, H_CREST + 0.4),
            (15.2, H_CREST + 0.4), (12.2, 36.2), (0.6, 5.0), (0.0, 3.2),
        ]
        # Wrapped-over armored steel cap collar (<= 35 deg under-bevel -> 0% overhang!)
        cap_yz = [
            (11.6, 35.2), (10.6, 38.4), (13.6, H_CREST + 1.5), (29.8, H_CREST + 1.5),
            (30.4, 38.4), (29.2, 35.0), (27.8, 35.5),
        ]
        # Lower armored foot gusset collar grounding each buttress cleanly
        foot_yz = [
            (0.0, 0.0), (6.5, 0.0), (6.5, 9.2), (1.4, 9.2), (0.0, 6.2),
        ]
        if is_split_pair:
            for sgn in (-1.0, 1.0):
                x0 = xc + (0.20 if sgn > 0 else -half_w * 1.18)
                x1 = xc + (half_w * 1.18 if sgn > 0 else -0.20)
                out.append(extrude_yz_profile(rib_yz, x0, x1))
                out.append(extrude_yz_profile(cap_yz, x0 - (0.6 if sgn < 0 else 0.0), x1 + (0.6 if sgn > 0 else 0.0)))
                out.append(extrude_yz_profile(foot_yz, x0 - (0.4 if sgn < 0 else 0.0), x1 + (0.4 if sgn > 0 else 0.0)))
        else:
            out.append(extrude_yz_profile(rib_yz, xc - half_w, xc + half_w))
            out.append(extrude_yz_profile(cap_yz, xc - half_w - 0.9, xc + half_w + 0.9))
            out.append(extrude_yz_profile(foot_yz, xc - half_w - 0.6, xc + half_w + 0.6))
        return out

    armor_parts += _make_buttress_rib(7.5, 4.6)
    armor_parts += _make_buttress_rib(64.0, 4.5)
    armor_parts += _make_buttress_rib(127.0, 4.7, is_split_pair=True)
    armor_parts += _make_buttress_rib(190.0, 4.5)
    armor_parts += _make_buttress_rib(246.5, 4.6)

    # Asymmetric Front Armored Glacis Plates (crisp pure manifold3d rolled steel + <= 38 deg bottom ramp skirt!)
    plate_specs = [
        (16.0, 55.0, 25.0, 34.5),     # Bay 1 upper tactical brow armor strip
        (72.0, 118.0, 16.5, 32.5),    # Bay 2 bolted mid-upper armored half-plate
        (198.0, 238.0, 9.5, 32.5),    # Bay 4 full-height heavy bolted armor plate
    ]
    for px0, px1, pz0, pz1 in plate_specs:
        y0 = _glacis_y(pz0)
        y1 = _glacis_y(pz1)
        # Steep <= 38 deg lower ramp (`dz = 3.2 mm` vs `dy = 1.6 mm` -> 26 deg overhang = ZERO red strip!)
        plate_yz = ensure_ccw([
            (y0 + 1.8, pz0 - 2.6),
            (y0 - 0.1, pz0 - 2.6),
            (y0 - 1.55, pz0 + 1.2),
            (y1 - 1.55, pz1 - 1.2),
            (y1 + 0.1, pz1),
            (y1 + 1.8, pz1),
        ])
        plate = extrude_yz_profile(plate_yz, px0, px1)
        # Bold FDM-readable proud beveled armor inspection hatch cover on Bay 2 & Bay 4!
        if (pz1 - pz0) > 13.0:
            xm = 0.5 * (px0 + px1)
            zm = 0.5 * (pz0 + pz1)
            fw = (px1 - px0) * 0.48
            fh = (pz1 - pz0) * 0.56
            hz0, hz1 = zm - fh * 0.5, zm + fh * 0.5
            hy0, hy1 = _glacis_y(hz0), _glacis_y(hz1)
            sub_yz = ensure_ccw([
                (hy0 + 0.5, hz0 - 2.0),
                (hy0 - 1.45, hz0 - 2.0),
                (hy0 - 2.55, hz0 + 0.8),
                (hy1 - 2.55, hz1 - 0.8),
                (hy1 - 1.45, hz1 + 0.2),
                (hy1 + 0.5, hz1 + 0.2),
            ])
            sub_plate = extrude_yz_profile(sub_yz, xm - fw * 0.5, xm + fw * 0.5)
            plate = batch_union([plate, sub_plate])
        armor_parts.append(plate)

    # Blast-Torn & Outward-Curled Tapered Steel Armor Plate Remnants framing Bay 3 Breach!
    if include_torn_breach_plate:
        rem_l = build_torn_armor_plate_remnant(133.5, 146.5, 16.5, 32.5, _glacis_y, thick=1.65, peel_out_mm=3.5, seed=609)
        rem_r = build_torn_armor_plate_remnant(184.5, 172.0, 16.5, 32.5, _glacis_y, thick=1.65, peel_out_mm=3.5, seed=617)
        armor_parts.extend([rem_l, rem_r])

    armor_union = batch_union(armor_parts)

    # Carve crisp forged-metal bullet ricochets (w/ bold splash lips) & shrapnel gouges into refined steel
    # Every coordinate keeps >= 4.8 mm clearance from ALL bolts, screws, and weld seams (ZERO collisions!)
    ricochets = [
        (36.0, _glacis_y(29.8) - 1.50, 29.8, 1.80),    # Bay 1 center clear of bolts (x=19,29,42,52)
        (46.5, _glacis_y(27.8) - 1.50, 27.8, 1.45),    # Bay 1 right-low clear of bolts
        (79.5, _glacis_y(24.5) - 1.50, 24.5, 1.95),    # Bay 2 left mid-field (far from z=19.3 & 29.7 bolts!)
        (110.5, _glacis_y(24.5) - 1.50, 24.5, 1.65),   # Bay 2 right mid-field (clear of sub-hatch!)
        (95.0, _glacis_y(24.5) - 2.52, 24.5, 1.55),    # Dead-center of Bay 2 sub-hatch (far from all 4 corner screws!)
        (206.5, _glacis_y(21.0) - 1.50, 21.0, 2.05),   # Bay 4 left mid-field
        (230.0, _glacis_y(21.0) - 1.50, 21.0, 1.75),   # Bay 4 right mid-field
        (218.0, _glacis_y(21.0) - 2.52, 21.0, 1.60),   # Dead-center of Bay 4 sub-hatch!
    ]
    gouges = [
        (79.5, _glacis_y(20.5) - 1.52, 20.5, 6.2, 22.0),    # Clean field gouge on Bay 2 left
        (110.5, _glacis_y(28.5) - 1.52, 28.5, 5.8, -18.0),  # Clean field gouge on Bay 2 right
        (218.0, _glacis_y(12.2) - 1.52, 12.2, 8.8, 12.0),   # Clean lower Bay 4 glacis slash
        (229.0, _glacis_y(26.2) - 1.52, 26.2, 6.4, -22.0),  # Clean upper-right Bay 4 slash
    ]
    armor_scarred = add_steel_battle_scars(armor_union, ricochets, gouges, tilt_x_deg=20.43)
    return armor_scarred, plate_specs


def _build_micro_hardware(
    *,
    cycle_num: int,
    plate_specs: Sequence[Tuple[float, float, float, float]],
) -> mf.Manifold:
    """
    Build Stream 2 ultra-smooth, razor-sharp post-VDB mechanical hardware:
      - Cycle 1: Ribbed 20-seg bent rebar + precision mixed hex-washer bolts & slotted screws + weld ribbons
      - Cycle 2+: + Rear 48-seg Circular Bolted Manway Hatch + Flanged 5-Spoke Valve Manifold + 48-seg Pressure Gauge + Lifting Padeyes!
      - Cycle 4+: + Flush Rear Drainage Sump Grates (w/ 4 corner slotted screws) + Framed Screw-Down Checkerplate + Rear Buttress Gusset Brackets!
    """
    hw: List[mf.Manifold] = []
    bx_br = 159.0

    # Exact outward normal rotation for fasteners mounted on sloped glacis (`axis="+Z"` rotated `+69.57 deg` around X -> `(0, -0.937, +0.349)` = 100% flush!)
    GLACIS_RX = 90.0 - 20.43

    # 1. Precision Mixed Fasteners on Buttresses (Hex-Washer Bolts flush on sloped face + Socket Cap Screws on top!)
    for xc, is_split in [(7.5, False), (64.0, False), (127.0, True), (190.0, False), (246.5, False)]:
        xs_b = [xc - 2.9, xc + 2.9] if is_split else [xc]
        for bx_p in xs_b:
            r_b = 1.05 if is_split else 1.20
            for zb in (11.0, 20.5, 30.0):
                yb = _glacis_y(zb) - 1.50
                hw.append(
                    build_precision_fastener("hex_washer", radius=r_b, proud=1.02, axis="+Z")
                    .rotate([GLACIS_RX, 0.0, 0.0])
                    .translate([bx_p, yb, zb])
                )
            # Structural crown collar uses heavy hex-washer bolts (cohesive industrial armor language!)
            hw.append(
                build_precision_fastener("hex_washer", radius=0.98 if not is_split else 0.84, proud=0.86, axis="-Y")
                .translate([bx_p, 11.4, 41.2])
            )
            # Rear vertical pilaster bolt row seated cleanly onto grounded rear pilaster face (`Y = 31.4 -> 30.6`)!
            for zb_r, yb_r in ((16.0, 31.4), (25.0, 30.9), (33.5, 30.4), (41.2, 30.3)):
                hw.append(
                    build_precision_fastener("hex_washer", radius=0.92 if not is_split else 0.78, proud=0.84, axis="+Y")
                    .translate([bx_p, yb_r, zb_r])
                )
            # Top-face socket cap screw on buttress cap crown!
            hw.append(
                build_precision_fastener("socket_cap", radius=0.95 if not is_split else 0.80, proud=0.72, axis="+Z", support_free_cone=False)
                .translate([bx_p, 21.8, H_CREST + 1.45])
            )

    # 2. Front Armor Plate Fasteners (Hex-Washer Corner Bolts + Inner Recessed Panel Slotted Screws + Continuous Arc Weld Beads!)
    for px0, px1, pz0, pz1 in plate_specs:
        y0 = _glacis_y(pz0)
        y1 = _glacis_y(pz1)
        # Continuous wrap-around weld bead ribbon along full top seam AND both vertical side seams!
        hw.append(build_weld_bead_ribbon(
            [
                (px0 + 0.1, y0 - 0.65, pz0 + 0.8),
                (px0 + 0.1, y1 - 0.65, pz1 - 0.45),
                (px1 - 0.1, y1 - 0.65, pz1 - 0.45),
                (px1 - 0.1, y0 - 0.65, pz0 + 0.8),
            ],
            bead_r=0.70, pitch_mm=0.54, seed=int(px0) + 11,
        ))
        z_rows = [pz0 + 2.8, pz1 - 2.8] if (pz1 - pz0) > 12.0 else [0.5 * (pz0 + pz1)]
        x_cols = [px0 + 3.4, px0 + (px1 - px0) * 0.34, px0 + (px1 - px0) * 0.66, px1 - 3.4]
        for ci, bx in enumerate(x_cols):
            for ri, bz in enumerate(z_rows):
                by = _glacis_y(bz) - 1.42
                # Outer perimeter uses heavy hex-washer bolts; mid fasteners use socket cap bolts!
                kind = "hex_washer" if (ci in (0, 3)) else "socket_cap"
                hw.append(
                    build_precision_fastener(kind, radius=1.08, proud=0.94, axis="+Z")
                    .rotate([GLACIS_RX, 0.0, 0.0])
                    .translate([bx, by, bz])
                )
        # Clean flush-scaled slotted machine screws tucked cleanly INSIDE proud sub-hatch face!
        if (pz1 - pz0) > 13.0:
            xm = 0.5 * (px0 + px1)
            zm = 0.5 * (pz0 + pz1)
            fw = (px1 - px0) * 0.48
            fh = (pz1 - pz0) * 0.56
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    bx = xm + sx * (fw * 0.5 - 3.6)
                    bz = zm + sz * (fh * 0.5 - 2.5)
                    by = _glacis_y(bz) - 2.48
                    hw.append(
                        build_precision_fastener("slotted_screw", radius=0.80, proud=0.60, axis="+Z", slot_angle_deg=28.0 + 35.0 * sx + 15.0 * sz)
                        .rotate([GLACIS_RX, 0.0, 0.0])
                        .translate([bx, by, bz])
                    )
            # Full 4-sided continuous wrap-around organic weld seam framing the raised sub-hatch cover!
            hz_bot = zm - fh * 0.5 + 0.5
            hz_top = zm + fh * 0.5
            hw.append(build_weld_bead_ribbon(
                [
                    (xm - fw * 0.5, _glacis_y(hz_bot) - 1.78, hz_bot),
                    (xm - fw * 0.5, _glacis_y(hz_top) - 1.78, hz_top - 0.1),
                    (xm + fw * 0.5, _glacis_y(hz_top) - 1.78, hz_top - 0.1),
                    (xm + fw * 0.5, _glacis_y(hz_bot) - 1.78, hz_bot),
                    (xm - fw * 0.5, _glacis_y(hz_bot) - 1.78, hz_bot),
                ],
                bead_r=0.54, pitch_mm=0.42, seed=int(xm) + 77,
            ))

    # Torn armor plate remnant bolts on Bay 3 shoulders (100% flush with sloped glacis!)
    for bx, bz in [(136.5, 29.8), (136.5, 19.2), (181.5, 29.8), (181.5, 19.2)]:
        hw.append(
            build_precision_fastener("hex_washer", radius=1.05, proud=0.94, axis="+Z")
            .rotate([GLACIS_RX, 0.0, 0.0])
            .translate([bx, _glacis_y(bz) - 1.42, bz])
        )

    # 3. 6 Well-Spaced 24-Seg Constant-Core Helical-Ribbed Bent Steel Rebar Rods inside Bay 3 Breach (<= 36 deg climb!)
    rebar_paths = [
        [(bx_br - 14.2, 11.8, 9.5), (bx_br - 11.6, 10.0, 17.5), (bx_br - 8.2, 11.0, 24.0)],
        [(bx_br - 7.4, 12.6, 9.0), (bx_br - 5.2, 11.2, 18.2), (bx_br - 2.0, 12.4, 27.2)],
        [(bx_br - 0.6, 12.6, 9.5), (bx_br + 1.4, 10.8, 17.2), (bx_br + 3.8, 11.8, 23.0)],
        [(bx_br + 5.6, 12.4, 9.2), (bx_br + 8.6, 10.8, 18.4), (bx_br + 12.0, 12.2, 26.8)],
        [(bx_br + 11.8, 11.6, 9.0), (bx_br + 13.6, 10.2, 15.6), (bx_br + 15.4, 11.2, 21.0)],
        [(bx_br - 3.6, 9.6, 7.2), (bx_br - 0.2, 8.8, 13.8), (bx_br + 3.6, 9.8, 18.6)],
    ]
    for path in rebar_paths:
        hw.append(build_ribbed_bent_rebar(path, radius=0.78, rib_pitch=2.1, rib_proud=0.22, segs=24))

    # 4. Cycle 2+ Hero Industrial Micro-Hardware:
    #    - Front Armored Crane Lifting Padeyes on Bay 2 & Bay 4 top shoulders
    #    - Rear Bulkhead Left (X = 88): Smooth 48-seg Circular Bolted Manway Access Hatch!
    #    - Rear Bulkhead Right (X = 198): Smooth 36x48-seg Curved Flanged Pipe + 48x16 5-Spoke Valve Wheel + 48-seg Pressure Gauge!
    #    - Rear Bulkhead Far-Left (X = 36): Bolted Electrical/Comms Junction Box w/ 4 Slotted Corner Screws & Conduit!
    if cycle_num >= 2:
        # Front heavy welded lifting padeyes flanking the central bays (<= 38 deg bottom ramp -> 0% red!)
        for lx in (24.0, 230.0):
            hw.append(build_lifting_padeye(width_x=3.0, height_z=4.8, proud_y=3.4, axis="-Y").translate([lx, _glacis_y(28.5) - 0.8, 28.5]))

        # Rear Bulkhead Left (X = 92.0, Z = 23.6): Silky 80-seg Circular Bolted Manway Hatch w/ lower support collar!
        manway = build_bolted_manway_hatch(
            outer_r=10.2, depth_proud=3.6, axis="+Y", n_bolts=10, with_wheel=True, support_free_mount=True,
        ).rotate([6.2, 0.0, 0.0]).translate([92.0, 29.4, 23.6])
        hw.append(manway)

        # Rear Bulkhead Right (X = 204.5, Z = 20.4): Centered cleanly inside Bay 4 (clear of buttress gusset!)
        # Silky 72x64 Elbow Pipe + 64x20 5-Spoke Valve + OPEN 64-seg Integrated Pipe-Tee Pressure Gauge!
        valve_asm = build_flanged_valve_manifold(
            pipe_r=2.5, wheel_r=5.2, with_integrated_gauge=True, face_axis="+Y", mirror_x=False,
        ).translate([204.0, 29.2, 20.4])
        hw.append(valve_asm)

        # Rear Bulkhead Bay 1 (X = 36.0): Bolted Armored Control Junction Box w/ steep 35-deg bottom ramp + grounded conduit!
        jb_yz = ensure_ccw([(28.0, 10.6), (33.4, 18.0), (33.4, 29.2), (32.4, 30.0), (28.0, 30.0)])
        jbox = extrude_yz_profile(jb_yz, 28.0, 44.0)
        jl_yz = ensure_ccw([(32.4, 16.8), (34.4, 19.6), (34.4, 28.2), (33.4, 29.0), (32.4, 29.0)])
        j_lid = extrude_yz_profile(jl_yz, 29.4, 42.6)
        j_cond = mf.Manifold.cylinder(9.0, 1.35, 1.35, 32).translate([36.0, 31.4, Z_STEP - 0.4])
        hw.extend([jbox, j_lid, j_cond])
        for sx in (-4.8, 4.8):
            for sz in (20.4, 27.0):
                hw.append(
                    build_precision_fastener("slotted_screw", radius=0.68, proud=0.52, axis="+Y", slot_angle_deg=25.0 + sx * 4.0)
                    .translate([36.0 + sx, 34.3, sz])
                )

    # 5. Rear Firing Step Hardware: Framed Screw-Down Checkerplate + Cycle 4 Sump Grates & Welded Rear Gussets!
    if cycle_num >= 4:
        # Flush industrial drainage sump grates seated cleanly into rear firing step pockets flanking center seam!
        _, grate_l = build_flush_sump_grate(19.0, 13.5, z_top=Z_STEP)
        _, grate_r = build_flush_sump_grate(19.0, 13.5, z_top=Z_STEP)
        hw.append(grate_l.translate([112.0, 48.0, 0.0]))
        hw.append(grate_r.translate([142.0, 48.0, 0.0]))

        # Framed checkerplate walkways with low-profile corner slotted screws — Bay 3 clears rear rubble spill cleanly!
        step_bays = [
            (13.0, 59.0, 35.0, 58.5),
            (68.0, 99.5, 35.0, 58.5),
            (154.5, 186.0, 42.5, 58.5),
            (194.5, 241.0, 35.0, 58.5),
        ]
        for sx0, sx1, sy0, sy1 in step_bays:
            hw.append(build_checkerplate_rect(
                sx0, sx1, sy0, sy1, z_top=Z_STEP + 0.14,
                pitch=4.4, stud_len=2.5, stud_w=1.02, stud_h=0.46,
                with_backing_plate=True,
            ))
            # 4 corner countersunk slotted hold-down screws anchoring each steel deck plate!
            for cx_s in (sx0 + 1.8, sx1 - 1.8):
                for cy_s in (sy0 + 1.8, sy1 - 1.8):
                    hw.append(
                        build_precision_fastener("slotted_screw", radius=0.68, proud=0.34, axis="+Z", slot_angle_deg=38.0, anchor_mm=1.0, support_free_cone=False)
                        .translate([cx_s, cy_s, Z_STEP + 0.22])
                    )

        # Heavy chamfered, flanged, welded & twin-bolted armored knee-brackets bracing rear buttresses!
        for gx in (64.0, 123.5, 130.5, 190.0):
            # Chamfered main vertical web (`4.0 mm` wide tapered to `2.6 mm` front spine via loft!)
            g_lo = np.asarray([(gx - 2.0, 29.0, 9.5), (gx + 2.0, 29.0, 9.5), (gx + 1.8, 39.2, 9.5), (gx - 1.8, 39.2, 9.5)], dtype=np.float64)
            g_md = np.asarray([(gx - 1.6, 29.0, 11.4), (gx + 1.6, 29.0, 11.4), (gx + 1.3, 38.6, 11.4), (gx - 1.3, 38.6, 11.4)], dtype=np.float64)
            g_hi = np.asarray([(gx - 1.3, 29.0, 22.4), (gx + 1.3, 29.0, 22.4), (gx + 1.0, 31.4, 22.4), (gx - 1.0, 31.4, 22.4)], dtype=np.float64)
            hw.append(loft_rings_manifold([g_lo, g_md, g_hi], cap_start=True, cap_end=True))
            # Chamfered steel floor anchor footplate + twin hex-washer anchor bolts!
            foot_p = chamfered_z_prism(6.2, 10.6, 1.4, ch_xy=0.75, ch_top=0.45, ch_bot=0.0).translate([gx, 34.4, 9.6])
            hw.append(foot_p)
            for sx_b in (-1.9, 1.9):
                hw.append(
                    build_precision_fastener("hex_washer", radius=0.68, proud=0.58, axis="+Z", anchor_mm=1.0, support_free_cone=False)
                    .translate([gx + sx_b, 37.2, 10.95])
                )
            # Welded seam anchoring knee-bracket footplate to firing step
            hw.append(build_weld_bead_ribbon(
                [(gx - 2.6, 39.5, 9.9), (gx + 2.6, 39.5, 9.9)], bead_r=0.45, pitch_mm=0.38, seed=int(gx) + 51,
            ))
    else:
        # Keep checkerplate cleanly bounded away from Bay 3 rear rubble spill (`X=146..172, Y<41`) so zero paper-thin intersections!
        for sx0, sx1, sy0, sy1 in [
            (12.0, 60.0, 34.0, 59.5),
            (68.0, 121.0, 34.0, 59.5),
            (133.0, 186.0, 42.0, 59.5),   # Bay 3 step clears spilled rubble cleanly while keeping wide walkway!
            (194.0, 242.0, 34.0, 59.5),
        ]:
            hw.append(build_checkerplate_rect(
                sx0, sx1, sy0, sy1, z_top=10.12,
                pitch=4.5, stud_len=2.5, stud_w=1.02, stud_h=0.48,
                with_backing_plate=True,
            ))

    # Rear compact bolted equipment/ammo coffers on far ends of step (<= 40 deg chamfered lid -> 0% red!)
    for ax in (19.0, 235.0):
        coffer = chamfered_z_prism(14.5, 10.5, 8.2, ch_xy=1.0, ch_top=0.9, ch_bot=0.0).translate([ax, 38.0, 9.6])
        lid = chamfered_z_prism(14.2, 10.2, 1.5, ch_xy=0.7, ch_top=0.6, ch_bot=0.0).translate([ax, 38.0, 17.4])
        hw.extend([coffer, lid])
        for sx in (-4.8, 4.8):
            hw.append(
                build_precision_fastener("slotted_screw", radius=0.62, proud=0.45, axis="+Z", anchor_mm=0.9, support_free_cone=False)
                .translate([ax + sx, 38.0, 18.85])
            )

    return batch_union(hw)


def _split_blind_top_dovetail(combined: mf.Manifold) -> Tuple[mf.Manifold, mf.Manifold, Dict[str, Any]]:
    """Split 254 mm wall at X = 127.0 mm via blind-top vertical tapered dovetail + 40 mm GrimDad underside mark."""
    xs = 127.0
    gap = 0.20

    def _v_dovetail_blind(clear: float, z_top: float) -> mf.Manifold:
        rings = []
        for z_val, taper in [(-0.8 if clear > 0 else 0.0, 0.0), (z_top - 2.2, 0.85), (z_top, 1.80 if clear > 0 else 1.20)]:
            ny = 6.8 - taper + 2.0 * clear
            ty = 10.6 - taper + 2.0 * clear
            dx_d = 6.8 + clear
            yc = 20.5
            pts = [
                (xs - 3.0, yc - ny * 0.5, z_val),
                (xs + 0.5, yc - ny * 0.5, z_val),
                (xs + dx_d, yc - ty * 0.5, z_val),
                (xs + dx_d, yc + ty * 0.5, z_val),
                (xs + 0.5, yc + ny * 0.5, z_val),
                (xs - 3.0, yc + ny * 0.5, z_val),
            ]
            rings.append(np.asarray(pts, dtype=np.float64))
        return loft_rings_manifold(rings, cap_start=True, cap_end=True)

    tenon_pos = _v_dovetail_blind(0.0, z_top=35.5)
    tenon_cut = _v_dovetail_blind(0.44, z_top=36.8)

    left_raw = combined ^ box_xyz(-5.0, xs - gap, -5.0, 70.0, -1.0, 60.0)
    right_raw = combined ^ box_xyz(xs + gap, 260.0, -5.0, 70.0, -1.0, 60.0)

    left_half = keep_main_island(clamp_z0_flat(batch_union([left_raw, tenon_pos])))
    right_half = keep_main_island(clamp_z0_flat(right_raw - tenon_cut))

    left_half, m_l = stamp_grimdad_underside_manifold(
        left_half, kind="grimdad", width_mm=40.0, nozzle_mm=0.4, max_depth_mm=0.50, center_xy=(64.0, 32.0),
    )
    right_half, m_r = stamp_grimdad_underside_manifold(
        right_half, kind="grimdad", width_mm=40.0, nozzle_mm=0.4, max_depth_mm=0.50, center_xy=(190.0, 32.0),
    )

    seam_clip = box_xyz(xs - 14.0, xs + 18.0, -4.0, 70.0, -2.0, 60.0)
    ext = verify_vertical_extraction_sweep(right_half ^ seam_clip, left_half ^ seam_clip, max_dz_mm=65.0, direction="+z")
    assert ext["extraction_pass"], f"IB04 blind-top dovetail clash: {ext}"
    return left_half, right_half, {"extraction": ext, "mark_left": m_l, "mark_right": m_r}


def run_ib04_cycle(
    cycle_tag: str = "c1",
    *,
    cycle_num: int = 1,
    prev_blind_jpg: Path | None = None,
    swap_ab: bool = False,
) -> Dict[str, Any]:
    drive = find_drive_root()
    suite_dir = drive / "Grim Dark" / "20_IronBastion_Tournament_Sector_Suite"
    out_dir = suite_dir / "04_AutoLab_Builds" / "IB04_Armored_Linear_Defense_Wall" / f"IB04_{cycle_tag}"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Pre-VDB Precast Concrete Hull + FoldForge Shattered Breach + Cleaved Rubble Mound
    hull_pre, crumble_boxes, crumble_segs_xz = _build_precast_concrete_hull(
        cycle_num=cycle_num,
        with_rear_sump_recess=(cycle_num >= 4),
    )

    # Balanced Goldilocks concrete contrast (C5 clarity + C6 weathered manway surround & rear curb seam!)
    conc_cfg = IBConcreteVDBConfig(
        style="fortified_ferrocrete",
        voxel_size=0.20,
        target_tris=245_000,
        intensity=1.03,
        board_pitch_mm=4.4,
        arris_chip_gain=1.18,
        crumble_gain=1.22,
        tie_hole_xs=(26.0, 50.0, 208.0, 232.0),
        tie_hole_zs=(12.0, 22.0),
        crumble_boxes=crumble_boxes,
        crumble_segments_xz=crumble_segs_xz,
        protect_z_bands=[(0.0, 2.2)],
        protect_boxes=[
            (125.6, 128.4, 0.0, 35.0, 0.0, 50.0),    # Narrow interior seam guard (leaves rear curb 100% textured right to seam!)
            (0.0, 254.0, 31.0, 59.5, 9.0, 10.6),     # Dead-flat firing step bearing plane (stops before rear curb blocks!)
            (83.5, 100.5, 27.5, 32.5, 15.0, 32.0),   # Compact flat seat 100% HIDDEN behind 25.4mm circular manway escutcheon!
            (100.5, 123.5, 39.5, 56.5, 6.5, 11.2),   # Protect left sump grate recess zone
            (130.5, 153.5, 39.5, 56.5, 6.5, 11.2),   # Protect right sump grate recess zone
        ],
        overhang_relax_iters=14,
        ground_z0=True,
        seed=704 + cycle_num,
    )
    hull_sculpted, vdb_conc_meta = sculpt_ib_concrete_and_fracture(hull_pre, conc_cfg)

    # Cut BOTH flush drainage sump grate pockets POST-VDB so left & right pockets have IDENTICAL razor-crisp 2.0 mm depth!
    if cycle_num >= 4:
        recess_l, _ = build_flush_sump_grate(19.0, 13.5, z_top=Z_STEP)
        recess_r, _ = build_flush_sump_grate(19.0, 13.5, z_top=Z_STEP)
        hull_sculpted = batch_diff(hull_sculpted, [
            recess_l.translate([112.0, 48.0, 0.0]),
            recess_r.translate([142.0, 48.0, 0.0]),
        ])

    # 2. Heavy Armored Glacis Plates & Buttresses (PROVEN C3 LESSON: keep rolled steel RAZOR-CRISP pure manifold3d
    #    w/ geometric battle scars — NEVER apply rocky VDB noise that blurs steel into concrete!)
    armor_final, plate_specs = _build_armor_plates_and_buttresses(include_torn_breach_plate=True)
    vdb_steel_meta: Dict[str, Any] = {"mode": "crisp_scarred_rolled_steel"}

    # 3. Stream 2 Ultra-Smooth Post-VDB Micro-Hardware (Bolts, Screws, Manway, Valve, Gauge, Rebar, Grates!)
    micro_hw = _build_micro_hardware(cycle_num=cycle_num, plate_specs=plate_specs)

    combined = clamp_z0_flat(batch_union([hull_sculpted, armor_final, micro_hw]))
    left_m, right_m, split_info = _split_blind_top_dovetail(combined)

    stl_left = out_dir / f"IB04_{cycle_tag}_Left_Half.stl"
    stl_right = out_dir / f"IB04_{cycle_tag}_Right_Half.stl"
    stl_asm = out_dir / f"IB04_{cycle_tag}_Assembled_Showcase.stl"

    export_watertight_stl(left_m, stl_left, keep_largest_island=True)
    export_watertight_stl(right_m, stl_right, keep_largest_island=True)
    export_watertight_stl(batch_union([left_m, right_m]), stl_asm, keep_largest_island=False)

    aud_l = audit_terrain_stl(stl_left, TerrainAuditSpec(archetype="light_barrier", bed="a1_mini", max_overhang_gt52_pct=3.5))
    aud_r = audit_terrain_stl(stl_right, TerrainAuditSpec(archetype="light_barrier", bed="a1_mini", max_overhang_gt52_pct=3.5))

    total_pla = round(aud_l["est_terrain_pla_g"] + aud_r["est_terrain_pla_g"], 1)
    max_ov = max(aud_l["overhang_pct_gt52"], aud_r["overhang_pct_gt52"])
    banner = (
        f"Cycle {cycle_tag.upper()} | {aud_l['dims_mm'][2]:.1f}mm H | "
        f"ov52={aud_l['overhang_pct_gt52']:.2f}%/{aud_r['overhang_pct_gt52']:.2f}% | "
        f"tris={aud_l['qa']['triangles']//1000}k+{aud_r['qa']['triangles']//1000}k | "
        f"{total_pla:.0f}g | clash={split_info['extraction']['max_clash_mm3']:.3f}"
    )

    renders = render_ib04_macro_suite(stl_asm, out_dir, f"IB04_{cycle_tag}", banner)
    ab_info = None
    if prev_blind_jpg and prev_blind_jpg.is_file():
        ab_jpg = out_dir / f"IB04_{cycle_tag}_BLIND_AB.jpg"
        ab_info = compose_blind_macro_ab(prev_blind_jpg, renders["macro_blind"], ab_jpg, swap=swap_ab)

    summary = _scrub_audit_dict({
        "id": "IB04",
        "cycle": cycle_tag,
        "cycle_num": cycle_num,
        "pass": bool(aud_l["terrain_pass"] and aud_r["terrain_pass"] and split_info["extraction"]["extraction_pass"]),
        "total_pla_g": total_pla,
        "max_ov52": max_ov,
        "left": aud_l,
        "right": aud_r,
        "dovetail_clash_mm3": split_info["extraction"]["max_clash_mm3"],
        "vdb_concrete": vdb_conc_meta,
        "vdb_steel": vdb_steel_meta,
        "stls": {"left": str(stl_left), "right": str(stl_right), "assembled": str(stl_asm)},
        "renders": {k: str(v) for k, v in renders.items()},
        "blind_ab": ab_info,
    })
    (out_dir / f"IB04_{cycle_tag}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({
        "cycle": cycle_tag,
        "pass": summary["pass"],
        "dims_left": aud_l["dims_mm"],
        "dims_right": aud_r["dims_mm"],
        "ov52": [aud_l["overhang_pct_gt52"], aud_r["overhang_pct_gt52"]],
        "tris": [aud_l["qa"]["triangles"], aud_r["qa"]["triangles"]],
        "pla_g": total_pla,
        "clash": summary["dovetail_clash_mm3"],
        "failures": aud_l["failures"] + aud_r["failures"],
        "renders": summary["renders"],
        "blind_ab": ab_info,
    }, indent=2))
    return summary


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "c1"
    cnum = int(sys.argv[2]) if len(sys.argv) > 2 else int(tag.lstrip("c"))
    prev = Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
    swap = (len(sys.argv) > 4 and sys.argv[4].lower() == "swap")
    run_ib04_cycle(tag, cycle_num=cnum, prev_blind_jpg=prev, swap_ab=swap)
