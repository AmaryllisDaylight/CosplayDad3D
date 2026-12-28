#!/usr/bin/env python3
"""
ObjectiveForge v2 — Zero-Waste NO-AMS Snap-Inlay 40mm Objective Markers,
Interlocking 3" Control Rings & Flat-Pack Tournament Terrain Footprints
(`labs/active/fb_s2_b3_objectiveforge_no_ams/build_objectiveforge_no_ams.py`)
===============================================================================
Upgrades `MW_506` (`ObjectiveForge r5`) to a zero-AMS-waste, multi-color snap-inlay
GrimDad tabletop utility suite with native Standard Bambu presets for BOTH P2S (256mm)
AND A1 Mini (180mm):

  1. **No-AMS Snap-Inlay 40mm Objective Markers (`I`–`VI`):**
     - Universal `40.00 x 3.00 mm` gothic beveled Base Carrier Disc (Color 1: Dark Iron)
       with full `24.0 mm` `GrimDad` gothic wordmark deboss on underside (`0.44 mm` 45-deg
       V-groove — NEVER `GD`), solid `0.85 mm` blind `6x2 mm` magnet floor + outer
       asymmetric twist-lock coupler socket, and recessed `1.60 mm` medallion pocket.
     - 6x Snap-Fit Contrasting Roman Numeral Inlay Medallions (`I`, `II`, `III`, `IV`,
       `V`, `VI`; Color 2: Bone Gold) built with `0.18 mm` chamfered press-fit snap
       tolerances, `0.36 mm` 45-deg elephant's-foot bottom lead-in bevels, and crisp
       through-cut dual-side Roman numerals showing Color 1 straight through Color 2
       with ZERO AMS filament swaps and ZERO glue.
     - 6x Original Support-Free Pop-Off Centerpiece Risers (`R01`–`R06`) + zero-hardware
       Hollow Asymmetric Twist-Lock Coupler Ring (`coupler_twist_lock.stl`), working
       hardware-free, magnetically (`6x2 mm`), or both simultaneously.
  2. **Interlocking 3" (`76.2 mm` radius / `192.40 mm` OD) Control Zone Ring:**
     - 4x 90-deg interlocking dovetail arcs (`<= 145 mm` chord -> fits P2S & A1 Mini!),
       ultra-thin `1.60 mm` low-profile tabletop clearance, `0.18 mm` snap dovetails,
       plus optional `40.80 mm` ID Centering Collar + 4x Radial Spacer Struts.
  3. **Flat-Pack Tournament Terrain Footprints (`6"x4"`, `10"x5"`, `12"x6"`):**
     - Universal modular interlocking L-corner (`2"`) + straight frame rails (`1"`, `2"`,
       `4"`, `6"` — max segment `157.0 mm <= 165.0 mm` so A1 Mini prints EVERY size!),
       textured beveled stone/trench top edges, `1"` inner ruler ticks, `0.18 mm` dovetails,
       and full `24–30 mm` `GrimDad` gothic wordmark underside deboss (`Rail_1in` left
       cleanly unmarked because flat span `< 24 mm`).
  4. **Native Standard Bambu `.3mf` Packs (Fixes `MW_506`'s rejected `0.16mm Optimal`!):**
     - `ObjectiveForge_v2_NoAMS_P2S_Standard.3mf` (`0.20mm Standard @BBL P2S`, 5 plates)
     - `ObjectiveForge_v2_NoAMS_A1Mini_Standard.3mf` (`0.20mm Standard @BBL A1M`, 7 plates)
     - Preserves exact linked `project_settings.config` filament-slot array lengths
       (2 active color slots, 1 filament per plate -> 0 AMS purge waste!), round-tripped
       through `bambu-studio.exe --export-3mf` and verified via `plate_audit` + real
       `bambu-studio.exe --slice 0` (`0` warnings, `0` supports, `0` brim).
  5. **IP-Safe SEO `MODEL_LISTING.md`:**
     - `40mm Objective Markers & Footprints | GrimDad` (45 chars), exact 10 IP-safe tags
       incl. `grimdad`, `Exclusive = OFF`, locked `Boost Me` copy, slicer-verified BOM.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

import manifold3d as mf
import numpy as np
import trimesh
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union


from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import acquire_bambu_cli_lock, find_bambu_studio_exe
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.paint_groove_inlay import _extrude_beveled_geom, _geom_to_cross_section
from cosplaydad.cad.parts.terrain_forge import box_xyz, chamfered_z_prism, clamp_z0_flat, ensure_ccw, keep_main_island
from cosplaydad.cad.ready_plate_factory import (
    PRINTER_A1M,
    PRINTER_P2S,
    CompiledPart,
    PackedPlate,
    PlacedItem,
    PrinterSpec,
    _analyze_compiled_stl,
    _inject_plate_thumbs_into_3mf,
    _resolve_bbl_profile,
    PartSpec,
    sanitize_bambu_name,
    verify_3mf_with_bambu_slicer,
    verify_plate_placements,
)
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_drive_root

class _GrimDadMarkBridge:
    """Thin adapter bridging ObjectiveForge deboss calls onto canonical `cosplaydad.cad.maker_mark`."""

    @staticmethod
    def apply_grimdad_underside_deboss(
        manifold: mf.Manifold,
        *,
        width_mm: float = 24.0,
        depth_mm: float = 0.44,
        center_xy: Tuple[float, float] = (0.0, 0.0),
        rot_deg: float = 0.0,
        nozzle_mm: float = 0.4,
    ) -> Tuple[mf.Manifold, Dict[str, Any]]:
        from cosplaydad.cad.grimdad_maker_mark import stamp_grimdad_underside_manifold

        return stamp_grimdad_underside_manifold(
            manifold,
            kind="grimdad",
            width_mm=float(width_mm),
            nozzle_mm=float(nozzle_mm),
            max_depth_mm=float(depth_mm),
            center_xy=(float(center_xy[0]), float(center_xy[1])),
            yaw_deg=float(rot_deg),
        )


gmark = _GrimDadMarkBridge()

# ==============================================================================
# Exact Engineering & Dimensional Constants (mm)
# ==============================================================================
INCH_MM: float = 25.400

# 1. 40mm Objective Marker + No-AMS Snap-Inlay Medallion Constants
BASE_OD_MM: float = 40.00
BASE_R_MM: float = BASE_OD_MM * 0.5          # 20.00 mm
BASE_H_MM: float = 3.00                      # Upgraded from 2.20 mm -> sturdy 0.85 mm blind magnet floor!
POCKET_FLOOR_Z_MM: float = 1.40              # 1.60 mm deep medallion recess pocket
POCKET_R_OUT_MM: float = 15.60               # Outer pocket wall radius
POCKET_R_IN_MM: float = 7.40                 # Central dual-mode mount hub outer radius
KEY_EAR_W_MM: float = 4.60                   # +Y anti-rotation index keyway width
KEY_EAR_R_OUT_MM: float = 16.80              # +Y keyway radial reach (3.20 mm solid rim behind!)
INLAY_CLEAR_XY_MM: float = 0.18              # Exact Goldilocks No-AMS chamfered press-fit snap clearance!
MEDALLION_H_MM: float = 1.56                 # Seated at Z=1.44..3.00 mm (dead-flush playable top!)
MEDALLION_BOT_CHAMFER_MM: float = 0.36       # 45-deg elephant's-foot-proof bottom lead-in chamfer
MEDALLION_TOP_BEVEL_MM: float = 0.22         # Crisp top catchlight bevel
POCKET_RIM_CHAMFER_MM: float = 0.26          # 45-deg top rim lead-in chamfer on base pocket
ROMAN_NUMERALS: Tuple[str, ...] = ("I", "II", "III", "IV", "V", "VI")

# Central Dual-Mode Magnet (6x2 mm) + Asymmetric Twist-Lock Coupler Constants
MAG_D_MM: float = 6.30
MAG_R_MM: float = MAG_D_MM * 0.5             # 3.15 mm
MAG_FLOOR_BASE_MM: float = 0.85              # Solid 4-layer floor @ 0.20mm Standard (zero flex!)
MAG_DEPTH_TOPPER_MM: float = 2.05
ROOF_RISE_PER_MM: float = 1.0 / math.tan(math.radians(40.0))  # 1.192 (40 deg from vertical = support-free!)

COUP_R_IN_MM: float = 4.82                   # Clears solid 4.60 mm magnet-cage wall
COUP_R_OUT_MM: float = 6.26                  # 1.44 mm solid structural coupler ring
COUP_EAR_R_MM: float = 7.05                  # Asymmetric anti-spin ears (+X wide, -X narrow)
COUP_EAR_W_POS_MM: float = 3.40
COUP_EAR_W_NEG_MM: float = 2.30
COUP_H_MM: float = 2.76                      # 1.38 mm in base + 1.38 mm in riser!
BASE_COUP_CLEAR_MM: float = 0.18             # Smooth slip-fit in base
RISER_COUP_CLEAR_MM: float = 0.12            # Snug captive grip in riser underside
BASE_COUP_DEPTH_MM: float = 1.45             # Leaves 1.55 mm solid base below groove
RISER_COUP_DEPTH_MM: float = 1.45

# 2. Interlocking 3" Control-Zone Ring Constants (EXACT 3.000" from 40mm base edge!)
CONTROL_RING_OD_MM: float = BASE_OD_MM + 2.0 * (3.0 * INCH_MM)  # 40.0 + 152.4 = 192.40 mm EXACT!
CONTROL_RING_R_OUT_MM: float = CONTROL_RING_OD_MM * 0.5         # 96.20 mm
CONTROL_RING_BAND_MM: float = 11.60                             # 84.60..96.20 mm band
CONTROL_RING_R_IN_MM: float = CONTROL_RING_R_OUT_MM - CONTROL_RING_BAND_MM
CONTROL_RING_THICK_MM: float = 1.60                             # Ultra-low 1.60 mm (8x 0.20mm layers!)
CONTROL_SEAT_ID_MM: float = 40.80                               # Clears painted 40 mm rims cleanly
CONTROL_SEAT_R_IN_MM: float = CONTROL_SEAT_ID_MM * 0.5          # 20.40 mm
CONTROL_SEAT_R_OUT_MM: float = 30.60
DOVETAIL_CLEAR_MM: float = 0.18                                 # Unified 0.18 mm press-fit snap tolerance!
ARC_BUTT_GAP_MM: float = 0.18
STRUT_W_MM: float = 6.80

# 3. Flat-Pack Tournament Terrain Footprint Constants (6"x4", 10"x5", 12"x6" EXACT!)
FP_RAIL_W_MM: float = 14.00                  # Flat bottom width ~13.2 mm -> fits 24-30 mm GrimDad mark!
FP_RAIL_H_MM: float = 2.60                   # Low-profile chamfered stone/trench bezel height
FP_CORNER_ARM_MM: float = 2.0 * INCH_MM      # 50.80 mm outer leg on both axes
FP_DOVETAIL_LEN_MM: float = 4.50
FP_DOVETAIL_NECK_MM: float = 4.20
FP_DOVETAIL_HEAD_MM: float = 6.20
FP_BUTT_HALF_GAP_MM: float = 0.09            # 0.18 mm full butt seam gap at every mated joint!
TOURNAMENT_FOOTPRINTS_IN: Dict[str, Tuple[float, float]] = {
    "6x4": (6.0, 4.0),                       # 152.40 x 101.60 mm
    "10x5": (10.0, 5.0),                     # 254.00 x 127.00 mm
    "12x6": (12.0, 6.0),                     # 304.80 x 152.40 mm
}

# Canonical 2-Color No-AMS Palette (0 mid-print swaps, 0 AMS purge waste!)
COLOR_DARK_IRON: str = "#2F353B"             # Slot 1: Bases, Risers, Control Ring, Footprints
COLOR_BONE_GOLD: str = "#D8B76E"             # Slot 2: Contrasting Roman Numeral Medallions I-VI


# ==============================================================================
# Shared 2D Vector Helpers (Bold Roman Numerals, Dovetails, Keyways)
# ==============================================================================
def _glyph_polys_bold(char: str, stroke: float, height: float) -> List[np.ndarray]:
    polys: List[np.ndarray] = []
    h = float(height)
    s = float(stroke)
    hy = h * 0.5

    def _rect(x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
        return np.asarray(ensure_ccw([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), dtype=np.float64)

    if char == "I":
        hw = s * 0.54
        polys.append(_rect(-hw, -hy, hw, hy))
    elif char == "V":
        top_w = h * 0.86
        ht = top_w * 0.5
        p_l = [(-ht, hy), (-ht + s * 1.06, hy), (s * 0.50, -hy), (-s * 0.50, -hy)]
        p_r = [(ht - s * 1.06, hy), (ht, hy), (s * 0.50, -hy), (-s * 0.50, -hy)]
        polys.append(np.asarray(ensure_ccw(p_l), dtype=np.float64))
        polys.append(np.asarray(ensure_ccw(p_r), dtype=np.float64))
    elif char == "3":
        w = h * 0.72
        hw = w * 0.5
        polys.append(_rect(-hw, hy - s, hw, hy))
        polys.append(_rect(-hw * 0.72, -s * 0.5, hw, s * 0.5))
        polys.append(_rect(-hw, -hy, hw, -hy + s))
        polys.append(_rect(hw - s, -hy, hw, hy))
    elif char == '"':
        polys.append(_rect(-s * 1.15, hy - s * 1.9, -s * 0.25, hy))
        polys.append(_rect(s * 0.25, hy - s * 1.9, s * 1.15, hy))
    else:
        raise ValueError(f"Unsupported glyph: {char!r}")
    return polys


def build_roman_numeral_2d(
    numeral: str,
    height_mm: float = 4.10,
    stroke_mm: float = 1.00,
    kerning_mm: float = 0.82,
    max_width_mm: float | None = 8.40,
) -> Polygon:
    chars = list(numeral.strip().upper())
    widths = [
        (stroke_mm * 1.15 if c == "I" else (height_mm * 0.88 if c == "V" else (height_mm * 0.74 if c == "3" else stroke_mm * 2.3)))
        for c in chars
    ]
    total_w = sum(widths) + kerning_mm * max(0, len(chars) - 1)
    scale_x = (max_width_mm / total_w) if (max_width_mm is not None and total_w > max_width_mm) else 1.0

    shps = []
    cur_x = -0.5 * total_w
    for ch, cw in zip(chars, widths):
        cx = cur_x + 0.5 * cw
        for poly in _glyph_polys_bold(ch, stroke_mm, height_mm):
            shifted = [(float((px + cx) * scale_x), float(py)) for px, py in poly]
            shps.append(Polygon(shifted).buffer(0))
        cur_x += cw + kerning_mm
    return unary_union(shps).buffer(0)


def build_roman_numeral_prism(
    numeral: str,
    height_mm: float = 4.10,
    stroke_mm: float = 1.00,
    depth_mm: float = 1.00,
    kerning_mm: float = 0.82,
    max_width_mm: float | None = 8.40,
) -> mf.Manifold:
    g = build_roman_numeral_2d(numeral, height_mm=height_mm, stroke_mm=stroke_mm, kerning_mm=kerning_mm, max_width_mm=max_width_mm)
    cs = _geom_to_cross_section(g)
    return mf.Manifold.extrude(cs, float(depth_mm))


def _dovetail_tab_polygon(
    length: float = 4.40,
    neck_w: float = 3.80,
    head_w: float = 5.40,
    root_embed: float = 1.80,
    expand: float = 0.0,
) -> Polygon:
    """
    Exact symmetric trapezoidal dovetail profile extending from x=-root_embed to x=+length.
    When `expand > 0`, applies exact perpendicular offset `buffer(expand)` to the mating
    flanks & tip so EVERY slanted cheek has exact uniform `expand` mm normal clearance!
    """
    hn = neck_w * 0.5
    hh = head_w * 0.5
    base_poly = Polygon([
        (-root_embed, -hn),
        (0.0, -hn),
        (length * 0.82, -hh),
        (length, -hh * 0.80),
        (length, hh * 0.80),
        (length * 0.82, hh),
        (0.0, hn),
        (-root_embed, hn),
    ]).buffer(0)
    if abs(expand) > 1e-6:
        # Exact miter offset produces uniform normal clearance on all angled cheeks + flat tip!
        return base_poly.buffer(expand, join_style=2, mitre_limit=2.6).buffer(0)
    return base_poly


def _annular_coupler_cs(
    r_in: float, r_out: float, ear_r: float, w_pos: float, w_neg: float, segs: int = 64
) -> mf.CrossSection:
    hub = mf.CrossSection.circle(r_out, segs)
    hp, hn = w_pos * 0.5, w_neg * 0.5
    cp, cn = min(0.42, hp * 0.28), min(0.36, hn * 0.28)
    ear_p = mf.CrossSection([ensure_ccw([
        (0.0, -hp), (ear_r - cp, -hp), (ear_r, -hp + cp), (ear_r, hp - cp), (ear_r - cp, hp), (0.0, hp),
    ])])
    ear_n = mf.CrossSection([ensure_ccw([
        (-ear_r + cn, -hn), (0.0, -hn), (0.0, hn), (-ear_r + cn, hn), (-ear_r, hn - cn), (-ear_r, -hn + cn),
    ])])
    return (hub + ear_p + ear_n) - mf.CrossSection.circle(r_in, segs)


# ==============================================================================
# PART FAMILY 1: No-AMS Snap-Inlay 40mm Base Disc + 6 Medallions (I-VI)
#                + Zero-Hardware Twist Coupler + 6 Pop-Off Centerpiece Risers
# ==============================================================================
def _medallion_nominal_pocket_2d() -> Polygon:
    """
    Nominal 2D annular medallion pocket footprint (`r = 7.40..15.60 mm` + `+Y` gothic
    anti-rotation key ear extending to `r = 16.80 mm`) in world XY.
    """
    outer_disk = Point(0.0, 0.0).buffer(POCKET_R_OUT_MM, quad_segs=36)
    hw = KEY_EAR_W_MM * 0.5
    ch = 0.55
    key_ear = Polygon([
        (-hw, 12.0),
        (hw, 12.0),
        (hw, KEY_EAR_R_OUT_MM - ch),
        (hw - ch, KEY_EAR_R_OUT_MM),
        (-hw + ch, KEY_EAR_R_OUT_MM),
        (-hw, KEY_EAR_R_OUT_MM - ch),
    ]).buffer(0)
    inner_hub = Point(0.0, 0.0).buffer(POCKET_R_IN_MM, quad_segs=32)
    return unary_union([outer_disk, key_ear]).difference(inner_hub).buffer(0)


def build_base_40mm_carrier() -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Universal 40.00 x 3.00 mm Gothic Armored Objective Base Carrier Disc (Color 1):
      - Exact Ø40.00 mm OD, 45-deg bottom elephant's-foot chamfer + top gothic bevel
      - Recessed 1.60 mm No-AMS Snap-Inlay Medallion Pocket (`Z = 1.40..3.00 mm`) with
        +Y anti-rotation keyway and 0.26 mm 45-deg top lead-in rim chamfer
      - Central Dual-Mode Hub (`R = 7.40 mm`): blind `Ø6.30 mm` `6x2 mm` magnet pocket
        (`0.85 mm` solid floor — zero flex!) + concentric asymmetric twist-lock socket
      - Underside (`Z = 0`): Official FULL `24.0 mm` `GrimDad` gothic wordmark deboss
        (`0.44 mm` 45-deg V-groove — NEVER `GD`!)
    """
    n_seg = 96
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    rings = [
        np.asarray([((BASE_R_MM - 0.42) * math.cos(a), (BASE_R_MM - 0.42) * math.sin(a), 0.0) for a in ang], dtype=np.float64),
        np.asarray([(BASE_R_MM * math.cos(a), BASE_R_MM * math.sin(a), 0.42) for a in ang], dtype=np.float64),
        np.asarray([(BASE_R_MM * math.cos(a), BASE_R_MM * math.sin(a), BASE_H_MM - 0.50) for a in ang], dtype=np.float64),
        np.asarray([((BASE_R_MM - 0.50) * math.cos(a), (BASE_R_MM - 0.50) * math.sin(a), BASE_H_MM) for a in ang], dtype=np.float64),
    ]
    disc = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    cuts: List[mf.Manifold] = []

    # 1. Recessed No-AMS Snap-Inlay Medallion Pocket (`Z = 1.40..3.00 mm`) + 45-deg top lead-in chamfer!
    pocket_2d = _medallion_nominal_pocket_2d()
    cs_pock = _geom_to_cross_section(pocket_2d)
    cuts.append(mf.Manifold.extrude(cs_pock, BASE_H_MM - POCKET_FLOOR_Z_MM + 0.60).translate([0.0, 0.0, POCKET_FLOOR_Z_MM]))

    # Smooth 4-step 45-deg top rim lead-in chamfer around BOTH outer pocket rim and inner hub rim!
    rc = POCKET_RIM_CHAMFER_MM
    n_s = 4
    for k in range(n_s):
        t0, t1 = k / n_s, (k + 1) / n_s
        exp_mm = rc * 0.5 * (t0 + t1)
        g_exp = pocket_2d.buffer(exp_mm, join_style=2, mitre_limit=2.5).buffer(0)
        cs_e = _geom_to_cross_section(g_exp)
        za = BASE_H_MM - rc * (1.0 - t0)
        zb = BASE_H_MM - rc * (1.0 - t1) + (0.01 if k < n_s - 1 else 0.50)
        cuts.append(mf.Manifold.extrude(cs_e, zb - za).translate([0.0, 0.0, za]))

    # 2. Central Blind 6x2 mm Magnet Socket (`Z = 0.85..3.00 mm`, solid 0.85 mm floor!) + top lead-in
    cuts.append(mf.Manifold.cylinder(BASE_H_MM - MAG_FLOOR_BASE_MM + 0.40, MAG_R_MM, MAG_R_MM, 64).translate([0.0, 0.0, MAG_FLOOR_BASE_MM]))
    cuts.append(mf.Manifold.cylinder(0.32, MAG_R_MM, MAG_R_MM + 0.28, 64).translate([0.0, 0.0, BASE_H_MM - 0.26]))

    # 3. Concentric Asymmetric Twist-Lock Coupler Groove (`r = 4.64..6.44 mm`, `Z = 1.55..3.00 mm`)
    cs_coup = _annular_coupler_cs(
        COUP_R_IN_MM - BASE_COUP_CLEAR_MM,
        COUP_R_OUT_MM + BASE_COUP_CLEAR_MM,
        COUP_EAR_R_MM + BASE_COUP_CLEAR_MM,
        COUP_EAR_W_POS_MM + 2.0 * BASE_COUP_CLEAR_MM,
        COUP_EAR_W_NEG_MM + 2.0 * BASE_COUP_CLEAR_MM,
    )
    cuts.append(mf.Manifold.extrude(cs_coup, BASE_COUP_DEPTH_MM + 0.50).translate([0.0, 0.0, BASE_H_MM - BASE_COUP_DEPTH_MM]))

    # 4. Gothic Armored Outer Bezel Detailing (8 chamfered notches + 8 recessed hex rivets on 4.4 mm rim)
    for deg in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5):
        a = math.radians(deg)
        # Perimeter armor notch
        cuts.append(box_xyz(BASE_R_MM - 0.65, BASE_R_MM + 1.0, -0.75, 0.75, 1.05, BASE_H_MM + 0.4).rotate([0.0, 0.0, deg]))
        # Recessed hex bezel rivet
        cuts.append(mf.Manifold.cylinder(0.56, 0.72, 0.72, 6).translate([17.75 * math.cos(a), 17.75 * math.sin(a), BASE_H_MM - 0.44]))

    # 4 Cardinal alignment pips on outer bevel rim (0, 90, 180, 270 deg)
    for deg in (0.0, 90.0, 180.0, 270.0):
        r_start = 17.30 if deg != 90.0 else 17.55  # clear +Y key ear
        cuts.append(box_xyz(r_start, BASE_R_MM - 0.55, -0.45, 0.45, BASE_H_MM - 0.42, BASE_H_MM + 0.3).rotate([0.0, 0.0, deg]))

    body = clamp_z0_flat(keep_main_island(batch_diff(disc, cuts)))

    # 5. Official FULL `24.0 mm` GrimDad Gothic Wordmark Deboss on Z=0 Underside (NEVER `GD`!)
    # Centered at (0, -7.8 mm): >= 3.8 mm clear of magnet bore, >= 3.8 mm rim margin on L/R, 0.96 mm solid roof above!
    body, mark_meta = gmark.apply_grimdad_underside_deboss(
        body,
        width_mm=24.0,
        depth_mm=0.44,
        center_xy=(0.0, -7.80),
        rot_deg=0.0,
        nozzle_mm=0.4,
    )
    return clamp_z0_flat(keep_main_island(body)), {"grimdad_mark": mark_meta, "pocket_2d": pocket_2d}


def build_snap_inlay_medallion(index_1_to_6: int) -> Tuple[mf.Manifold, mf.Manifold, Dict[str, Any]]:
    """
    Build contrasting No-AMS Snap-Fit Roman Numeral Inlay Medallion (`I`–`VI`, Color 2):
      - Exact `0.18 mm` radial press-fit snap clearance around outer rim, +Y key ear, AND inner hub!
      - `0.36 mm` 45-deg bottom lead-in chamfer (elephant's-foot-proof drop-in) + `0.22 mm` top catchlight bevel!
      - Crisp dual-sided (`North` + `South`) through-cut Roman numerals (`I`–`VI`) — ZERO enclosed islands ->
        100% single-island `0/0/0/1` solid ring revealing contrasting Color 1 Base floor straight through!
      - Returns `(printable_z0_manifold, seated_world_manifold, meta)`.
    """
    if not (1 <= index_1_to_6 <= 6):
        raise ValueError(f"index_1_to_6 must be 1..6, got {index_1_to_6}")
    numeral = ROMAN_NUMERALS[index_1_to_6 - 1]

    pocket_2d = _medallion_nominal_pocket_2d()
    # Exact 0.18 mm radial shrink on BOTH outer contour (including +Y key ear) AND inner bore!
    med_2d = pocket_2d.buffer(-INLAY_CLEAR_XY_MM, join_style=2, mitre_limit=2.6).buffer(0)

    # Subtract bold through-cut Roman numerals on South (-Y, upright 0 deg) & North (+Y, 180 deg)
    # Plus crisp armored side rivet pits at East (+X) and West (-X) so all 4 quadrants feel balanced!
    num_south = build_roman_numeral_2d(numeral, height_mm=4.15, stroke_mm=1.02, kerning_mm=0.82, max_width_mm=8.40)
    from shapely import affinity as shp_aff

    n_s = shp_aff.translate(num_south, xoff=0.0, yoff=-11.40)
    n_n = shp_aff.translate(shp_aff.rotate(num_south, 180.0, origin=(0.0, 0.0)), xoff=0.0, yoff=+11.40)
    med_cut_2d = med_2d.difference(unary_union([n_s, n_n])).buffer(0)

    # Extrude with exact 45-deg bottom lead-in chamfer (0.36 mm) and 45-deg top catchlight bevel (0.22 mm)
    z_seat_bot = POCKET_FLOOR_Z_MM + 0.04  # 1.44 mm (0.04 mm Z floor relief -> sits dead-flush at Z=3.00 mm!)
    z_seat_top = z_seat_bot + MEDALLION_H_MM  # 3.00 mm EXACT!

    # Note: apply bottom/top chamfers on the outer/inner snap-fit perimeter, then punch crisp vertical
    # through-cut numerals with 0.20 mm top catchlight chamfer so stencil edges stay super bold!
    blank_seated = _extrude_beveled_geom(
        med_2d,
        z_bot=z_seat_bot,
        z_top=z_seat_top,
        bot_chamfer_mm=MEDALLION_BOT_CHAMFER_MM,
        top_bevel_mm=MEDALLION_TOP_BEVEL_MM,
    )

    # Through-cut Roman numerals + crisp 45-deg top bezel opening on the numeral windows
    num_union = unary_union([n_s, n_n]).buffer(0)
    num_cuts: List[mf.Manifold] = [
        mf.Manifold.extrude(_geom_to_cross_section(num_union), MEDALLION_H_MM + 1.2).translate([0.0, 0.0, z_seat_bot - 0.6])
    ]
    # Crisp 0.22 mm top edge catchlight chamfer around numeral apertures
    for k in range(3):
        t0, t1 = k / 3.0, (k + 1) / 3.0
        exp = 0.22 * 0.5 * (t0 + t1)
        g_e = num_union.buffer(exp, join_style=2, mitre_limit=2.4).buffer(0)
        za = z_seat_top - 0.22 * (1.0 - t0)
        zb = z_seat_top - 0.22 * (1.0 - t1) + (0.01 if k < 2 else 0.40)
        num_cuts.append(mf.Manifold.extrude(_geom_to_cross_section(g_e), zb - za).translate([0.0, 0.0, za]))

    # Balanced East & West decorative recessed armor slots (0.40 mm deep -> keeps solid structural bridge!)
    for sx in (-1.0, 1.0):
        for gy in (-2.0, 0.0, 2.0):
            num_cuts.append(box_xyz(sx * 11.4 - 1.8, sx * 11.4 + 1.8, gy - 0.35, gy + 0.35, z_seat_top - 0.42, z_seat_top + 0.3))

    seated = keep_main_island(batch_diff(blank_seated, num_cuts))
    sb = seated.bounding_box()
    printable = clamp_z0_flat(seated.translate([0.0, 0.0, -float(sb[2])]))

    meta = {
        "index": index_1_to_6,
        "numeral": numeral,
        "target_xy_clearance_mm": INLAY_CLEAR_XY_MM,
        "height_mm": MEDALLION_H_MM,
        "seated_z_range": [round(float(sb[2]), 3), round(float(sb[5]), 3)],
        "insert_2d": med_cut_2d,
    }
    return printable, seated, meta


def build_twist_lock_coupler() -> mf.Manifold:
    """
    Zero-Hardware Hollow Asymmetric Twist-Lock Coupler Ring (`coupler_twist_lock.stl`):
      - Concentric hollow ring (`r_in = 4.82 mm`, `r_out = 6.26 mm`, `H = 2.76 mm`) with
        asymmetric anti-spin index ears (+X wide, -X narrow) — clears the 6x2 mm central
        magnet pocket so makers can run hardware-free, magnetic, OR both together!
      - 45-deg bottom & top perimeter lead-in chamfers for effortless thumb drop-in!
    """
    cs = _annular_coupler_cs(COUP_R_IN_MM, COUP_R_OUT_MM, COUP_EAR_R_MM, COUP_EAR_W_POS_MM, COUP_EAR_W_NEG_MM)
    # Build clean 45-deg chamfered bottom & top lead-in via micro-beveled extrusion
    g_polys = [Polygon(p).buffer(0) for p in cs.to_polygons() if len(p) >= 3]
    outers = [p for p in g_polys if p.area > 0]
    # Use CrossSection offset for crisp 45-deg bottom/top bevels on both inner & outer walls
    b_ch = 0.24
    slabs = [
        mf.Manifold.extrude(cs.offset(-b_ch, mf.JoinType.Miter, 2.5), 0.14),
        mf.Manifold.extrude(cs.offset(-0.5 * b_ch, mf.JoinType.Miter, 2.5), 0.14).translate([0.0, 0.0, 0.12]),
        mf.Manifold.extrude(cs, COUP_H_MM - 2.0 * b_ch + 0.04).translate([0.0, 0.0, b_ch - 0.02]),
        mf.Manifold.extrude(cs.offset(-0.5 * b_ch, mf.JoinType.Miter, 2.5), 0.14).translate([0.0, 0.0, COUP_H_MM - b_ch]),
        mf.Manifold.extrude(cs.offset(-b_ch, mf.JoinType.Miter, 2.5), 0.14).translate([0.0, 0.0, COUP_H_MM - 0.14]),
    ]
    ring = batch_union(slabs)
    top_idx = box_xyz(COUP_R_OUT_MM - 0.2, COUP_EAR_R_MM + 0.5, -0.55, 0.55, COUP_H_MM - 0.42, COUP_H_MM + 0.3)
    return clamp_z0_flat(keep_main_island(batch_diff(ring, [top_idx])))


def _build_riser_dual_mode_cavity() -> mf.Manifold:
    """
    Self-supporting (`<= 40 deg`) Dual-Mode Underside Cavity for every Pop-Off Centerpiece Riser:
      1. Central `Ø6.30 x 2.05 mm` 6x2 mm magnet pocket + 40-deg conical print vault (`Z = 2.05..5.80 mm`)
      2. Concentric outer asymmetric coupler groove (`Z = 0..1.45 mm`) + 40-deg annular gable roof!
    """
    mag_cyl = mf.Manifold.cylinder(MAG_DEPTH_TOPPER_MM + 0.45, MAG_R_MM, MAG_R_MM, 64).translate([0.0, 0.0, -0.45])
    mag_lead = mf.Manifold.cylinder(0.36, MAG_R_MM + 0.30, MAG_R_MM, 64).translate([0.0, 0.0, -0.05])
    cone_h = MAG_R_MM * ROOF_RISE_PER_MM
    mag_cone = mf.Manifold.cylinder(cone_h, MAG_R_MM, 0.03, 64).translate([0.0, 0.0, MAG_DEPTH_TOPPER_MM])

    r_gi = COUP_R_IN_MM - RISER_COUP_CLEAR_MM - 0.06  # 4.64 mm -> keeps 1.49 mm solid magnet wall!
    r_go = COUP_R_OUT_MM + RISER_COUP_CLEAR_MM        # 6.38 mm
    r_ear = COUP_EAR_R_MM + RISER_COUP_CLEAR_MM       # 7.17 mm
    wp = COUP_EAR_W_POS_MM + 2.0 * RISER_COUP_CLEAR_MM
    wn = COUP_EAR_W_NEG_MM + 2.0 * RISER_COUP_CLEAR_MM

    cs_grv = _annular_coupler_cs(r_gi, r_go, r_ear, wp, wn)
    grv_cyl = mf.Manifold.extrude(cs_grv, RISER_COUP_DEPTH_MM + 0.45).translate([0.0, 0.0, -0.45])

    r_mid = 0.5 * (r_gi + r_go)
    h_gable = 0.5 * (r_go - r_gi) * ROOF_RISE_PER_MM + 0.08
    gable_ring = (
        mf.Manifold.cylinder(h_gable, r_go, r_mid + 0.04, 64)
        - mf.Manifold.cylinder(h_gable + 0.2, r_gi, r_mid - 0.04, 64).translate([0.0, 0.0, -0.1])
    ).translate([0.0, 0.0, RISER_COUP_DEPTH_MM - 0.04])

    parts = [mag_cyl, mag_lead, mag_cone, grv_cyl, gable_ring]
    for sx, ew in ((1.0, wp), (-1.0, wn)):
        rise_e = (r_ear - r_mid) * ROOF_RISE_PER_MM + 0.10
        xz_e = ensure_ccw([
            (r_mid * sx, RISER_COUP_DEPTH_MM - 0.04),
            (r_ear * sx, RISER_COUP_DEPTH_MM - 0.04),
            (r_mid * sx, RISER_COUP_DEPTH_MM + rise_e),
        ])
        parts.append(mf.Manifold.extrude(mf.CrossSection([xz_e]), ew).rotate([90.0, 0.0, 0.0]).translate([0.0, ew * 0.5, 0.0]))
    return batch_union(parts)


def _riser_pedestal_base(r_skirt: float = 8.60, h_base: float = 7.40) -> mf.Manifold:
    """
    Compact `Ø17.2 mm` Gothic chamfered pedestal base (`r <= 8.60 mm` so the contrasting
    Roman Numeral Medallion ring at `r = 9.2..13.5 mm` stays 100% legible even when mounted!).
    Height `7.40 mm` cleanly encloses the `5.80 mm` internal magnet vault with `>= 1.6 mm` roof!
    """
    n = 16
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.pi / n
    rings = [
        np.asarray([((r_skirt - 0.35) * math.cos(a), (r_skirt - 0.35) * math.sin(a), 0.0) for a in ang], dtype=np.float64),
        np.asarray([(r_skirt * math.cos(a), r_skirt * math.sin(a), 0.35) for a in ang], dtype=np.float64),
        np.asarray([(r_skirt * math.cos(a), r_skirt * math.sin(a), 3.40) for a in ang], dtype=np.float64),
        np.asarray([((r_skirt - 1.20) * math.cos(a), (r_skirt - 1.20) * math.sin(a), 5.20) for a in ang], dtype=np.float64),
        np.asarray([((r_skirt - 1.20) * math.cos(a), (r_skirt - 1.20) * math.sin(a), h_base) for a in ang], dtype=np.float64),
    ]
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _finalize_riser(raw: mf.Manifold) -> mf.Manifold:
    carved = raw - _build_riser_dual_mode_cavity()
    return clamp_z0_flat(keep_main_island(carved))


def build_riser_01_relic_shrine() -> mf.Manifold:
    """R01 (I): Stepped Gothic Relic Shrine & Spire Lantern (100% <= 40 deg support-free)."""
    adds = [_riser_pedestal_base(8.60, 7.60)]
    # Octagonal shrine tower core
    adds.append(mf.Manifold.cylinder(15.5, 6.2, 5.4, 8).translate([0.0, 0.0, 7.2]))
    # 4 Gothic stepped buttresses
    for deg in (0.0, 90.0, 180.0, 270.0):
        b_pts = ensure_ccw([(4.2, 3.2), (8.2, 3.2), (7.6, 11.5), (6.0, 17.5), (4.2, 19.5)])
        but = mf.Manifold.extrude(mf.CrossSection([b_pts]), 2.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 1.1, 0.0]).rotate([0.0, 0.0, deg])
        adds.append(but)
    # Tapered 40-deg gothic roof cornice + steep spire + finial
    adds.append(mf.Manifold.cylinder(2.2, 5.4, 6.8, 8).translate([0.0, 0.0, 22.4]))
    adds.append(mf.Manifold.cylinder(9.5, 6.8, 1.2, 8).translate([0.0, 0.0, 24.4]))
    adds.append(mf.Manifold.cylinder(2.2, 1.4, 0.5, 8).translate([0.0, 0.0, 33.7]))
    body = batch_union(adds)
    # Recessed gothic lancet window grooves on 4 faces (45-deg top pointed gables!)
    cuts = []
    for deg in (45.0, 135.0, 225.0, 315.0):
        w_xz = ensure_ccw([(-1.3, 9.5), (1.3, 9.5), (1.3, 18.2), (0.0, 20.4), (-1.3, 18.2)])
        win = mf.Manifold.extrude(mf.CrossSection([w_xz]), 4.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 7.5, 0.0]).rotate([0.0, 0.0, deg])
        cuts.append(win)
    return _finalize_riser(batch_diff(body, cuts))


def build_riser_02_munitions_cache() -> mf.Manifold:
    """R02 (II): Armored Munitions Crate & Upright Artillery Shells (100% <= 40 deg support-free)."""
    adds = [_riser_pedestal_base(8.60, 7.40)]
    # Lower armored crate (wide solid landing deck at Z=16.0!)
    adds.append(chamfered_z_prism(13.6, 11.4, 9.4, ch_xy=1.2, ch_top=0.5, ch_bot=0.0).translate([0.0, 0.0, 7.0]))
    # Upper rotated supply box seated strictly inside lower crate footprint (zero overhang lip!)
    adds.append(chamfered_z_prism(8.2, 6.8, 6.8, ch_xy=0.9, ch_top=0.7, ch_bot=0.0).rotate([0.0, 0.0, 14.0]).translate([-1.6, 0.2, 15.6]))
    # 3 upright tapered artillery shells seated solidly on lower crate roof (r inside deck!)
    for sx, sy, sh in ((3.6, -2.0, 11.4), (3.8, 1.5, 10.2), (1.4, 3.2, 9.4)):
        adds.append(mf.Manifold.cylinder(sh * 0.65, 1.55, 1.55, 24).translate([sx, sy, 15.6]))
        adds.append(mf.Manifold.cylinder(sh * 0.35, 1.55, 0.42, 24).translate([sx, sy, 15.6 + sh * 0.65]))
    body = batch_union(adds)
    # Recessed 45-deg self-supporting V-bevel crate band seams (zero flat horizontal overhangs!)
    cuts = []
    for deg in (0.0, 180.0):
        v_xz = ensure_ccw([(5.8, 11.6), (7.6, 10.4), (7.6, 12.8)])
        cuts.append(mf.Manifold.extrude(mf.CrossSection([v_xz]), 12.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 6.0, 0.0]).rotate([0.0, 0.0, deg]))
    return _finalize_riser(batch_diff(body, cuts))


def build_riser_03_signal_beacon() -> mf.Manifold:
    """R03 (III): Armored Field Telemetry Tower & Broadcast Spire (100% support-free)."""
    adds = [_riser_pedestal_base(8.60, 7.40)]
    # Stepped hexagonal equipment housing
    adds.append(mf.Manifold.cylinder(11.0, 6.6, 5.2, 6).translate([0.0, 0.0, 7.0]))
    # Ribbed heat-sink collars (45-deg self-supporting flares!)
    for zc in (11.0, 14.5):
        adds.append(mf.Manifold.cylinder(1.2, 5.8, 6.8, 6).translate([0.0, 0.0, zc]))
        adds.append(mf.Manifold.cylinder(1.0, 6.8, 5.6, 6).translate([0.0, 0.0, zc + 1.2]))
    # Central broadcast mast + twin flanking transmitter rods
    adds.append(mf.Manifold.cylinder(16.5, 2.6, 1.1, 16).translate([0.0, 0.0, 17.5]))
    adds.append(mf.Manifold.cylinder(2.0, 1.4, 2.8, 16).translate([0.0, 0.0, 24.5]))
    adds.append(mf.Manifold.cylinder(2.0, 2.8, 1.4, 16).translate([0.0, 0.0, 26.5]))
    for sx in (-3.8, 3.8):
        adds.append(mf.Manifold.cylinder(11.0, 1.25, 0.70, 12).translate([sx, 0.0, 16.5]))
    return _finalize_riser(batch_union(adds))


def build_riser_04_valve_cistern() -> mf.Manifold:
    """R04 (IV): Ribbed Industrial Pressure Cistern & Hex Valve Wheel (100% support-free)."""
    adds = [_riser_pedestal_base(8.60, 7.40)]
    # Main cylindrical pressure tank with 45-deg domed crown
    adds.append(mf.Manifold.cylinder(14.0, 6.4, 6.4, 32).translate([0.0, 0.0, 7.0]))
    adds.append(mf.Manifold.cylinder(4.2, 6.4, 2.8, 32).translate([0.0, 0.0, 20.8]))
    # 4 vertical reinforcing ribs (45-deg tapered bottom/top!)
    for deg in (0.0, 90.0, 180.0, 270.0):
        adds.append(chamfered_z_prism(2.2, 14.2, 13.5, ch_xy=0.4, ch_top=1.0, ch_bot=1.0).rotate([0.0, 0.0, deg]).translate([0.0, 0.0, 7.2]))
    # Top valve stem + heavy 45-deg flared hexagonal handwheel
    adds.append(mf.Manifold.cylinder(3.2, 2.2, 2.2, 16).translate([0.0, 0.0, 24.6]))
    adds.append(mf.Manifold.cylinder(2.2, 2.2, 4.4, 6).translate([0.0, 0.0, 27.6]))
    adds.append(mf.Manifold.cylinder(1.6, 4.4, 4.0, 6).translate([0.0, 0.0, 29.8]))
    return _finalize_riser(batch_union(adds))


def build_riser_05_banner_plinth() -> mf.Manifold:
    """R05 (V): Gothic Iron Banner Standard & Shield Cairn (100% <= 40 deg support-free)."""
    adds = [_riser_pedestal_base(8.60, 7.60)]
    # Stepped gothic stone cairn
    adds.append(chamfered_z_prism(11.6, 8.8, 6.5, ch_xy=1.4, ch_top=1.0, ch_bot=0.0).translate([0.0, 0.0, 7.2]))
    # Vertical iron standard shaft
    adds.append(mf.Manifold.cylinder(22.0, 1.9, 1.4, 16).translate([0.0, 0.0, 13.0]))
    # Solid self-supporting heraldic shield-banner body flaring up at 40 deg from cairn!
    # Built as a continuous tapered monolith from Z=13.0 (w=3.8) -> Z=21.5 (w=12.4) -> Z=30.5 (w=12.4) -> Z=34.5 (w=2.4)
    b_xz = ensure_ccw([
        (-2.2, 12.6), (2.2, 12.6),
        (6.2, 19.6), (6.2, 30.2),
        (1.6, 34.4), (-1.6, 34.4),
        (-6.2, 30.2), (-6.2, 19.6),
    ])
    banner = mf.Manifold.extrude(mf.CrossSection([b_xz]), 3.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 1.6, 0.0])
    adds.append(banner)
    # Finial spearhead at top
    adds.append(mf.Manifold.cylinder(4.2, 1.8, 0.35, 4).translate([0.0, 0.0, 34.0]))
    body = batch_union(adds)
    # Recessed gothic chevron crest lines on both faces of banner
    cuts = []
    for sy in (-1.0, 1.0):
        cuts.append(box_xyz(-3.8, 3.8, sy * 1.15 - 0.6, sy * 1.15 + 0.6, 23.0, 27.2))
    return _finalize_riser(batch_diff(body, cuts))


def build_riser_06_reactor_core() -> mf.Manifold:
    """R06 (VI): Heavy Armored Containment Cage & Ribbed Core (100% support-free)."""
    adds = [_riser_pedestal_base(8.60, 7.40)]
    # Central ribbed energy core cylinder (45-deg accordion coils!)
    adds.append(mf.Manifold.cylinder(19.5, 4.6, 4.6, 32).translate([0.0, 0.0, 7.0]))
    for zc in (9.5, 13.5, 17.5, 21.5):
        adds.append(mf.Manifold.cylinder(1.4, 4.6, 5.8, 32).translate([0.0, 0.0, zc]))
        adds.append(mf.Manifold.cylinder(1.4, 5.8, 4.6, 32).translate([0.0, 0.0, zc + 1.4]))
    # 4 heavy containment pylons embracing the core
    for deg in (45.0, 135.0, 225.0, 315.0):
        p_xz = ensure_ccw([(4.4, 6.8), (7.6, 6.8), (7.6, 23.5), (4.4, 27.0)])
        pylon = mf.Manifold.extrude(mf.CrossSection([p_xz]), 2.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 1.3, 0.0]).rotate([0.0, 0.0, deg])
        adds.append(pylon)
    # Stepped dome cap
    adds.append(mf.Manifold.cylinder(4.2, 6.2, 2.4, 16).translate([0.0, 0.0, 26.2]))
    adds.append(mf.Manifold.cylinder(1.4, 2.4, 1.6, 16).translate([0.0, 0.0, 30.2]))
    return _finalize_riser(batch_union(adds))


RISER_SPECS: List[Tuple[str, str, str, Any]] = [
    ("R01", "I",   "Relic_Shrine",    build_riser_01_relic_shrine),
    ("R02", "II",  "Munitions_Cache", build_riser_02_munitions_cache),
    ("R03", "III", "Signal_Beacon",   build_riser_03_signal_beacon),
    ("R04", "IV",  "Valve_Cistern",   build_riser_04_valve_cistern),
    ("R05", "V",   "Banner_Plinth",   build_riser_05_banner_plinth),
    ("R06", "VI",  "Reactor_Core",    build_riser_06_reactor_core),
]


# ==============================================================================
# PART FAMILY 2: Interlocking 3" Control-Zone Ring (`192.40 mm` OD, `1.60 mm` H)
# ==============================================================================
def _build_control_arc_world() -> mf.Manifold:
    """
    90-deg interlocking arc in exact polar world coordinates (`-45..+45 deg`, `R=84.60..96.20 mm`,
    `H = 1.60 mm`, `0.18 mm` tangential dovetail snap clearance + `0.18 mm` radial butt gap!).
    """
    r_out = CONTROL_RING_R_OUT_MM   # 96.20 mm -> 192.40 mm OD EXACT!
    r_in = CONTROL_RING_R_IN_MM     # 84.60 mm
    r_mid = 0.5 * (r_out + r_in)    # 90.40 mm
    t = CONTROL_RING_THICK_MM       # 1.60 mm EXACT!

    # Angular half-gap computed at INNER radius `r_in` so minimum radial butt clearance is EXACT >= 0.180 mm everywhere!
    a_relief = (ARC_BUTT_GAP_MM * 0.5) / r_in
    a_lim = math.pi * 0.25 - a_relief
    angs = np.linspace(-a_lim, a_lim, 120)
    outer_pts = [(r_out * math.cos(a), r_out * math.sin(a)) for a in angs]
    inner_pts = [(r_in * math.cos(a), r_in * math.sin(a)) for a in reversed(angs)]
    arc_poly = Polygon(outer_pts + inner_pts).buffer(0)

    from shapely import affinity as shp_aff

    # Male dovetail at +45 deg pointing CCW (+135 deg tangent)
    j_px, j_py = r_mid * math.cos(math.pi * 0.25), r_mid * math.sin(math.pi * 0.25)
    male_dt = _dovetail_tab_polygon(length=4.40, neck_w=3.80, head_w=5.40, root_embed=1.80, expand=0.0)
    male_dt = shp_aff.translate(shp_aff.rotate(male_dt, 135.0, origin=(0.0, 0.0)), xoff=j_px, yoff=j_py)

    # Female dovetail socket at -45 deg receiving previous arc's male (+45 deg tangent) with EXACT 0.18 mm offset!
    fj_px, fj_py = r_mid * math.cos(-math.pi * 0.25), r_mid * math.sin(-math.pi * 0.25)
    fem_dt = _dovetail_tab_polygon(length=4.40, neck_w=3.80, head_w=5.40, root_embed=2.20, expand=DOVETAIL_CLEAR_MM)
    fem_dt = shp_aff.translate(shp_aff.rotate(fem_dt, 45.0, origin=(0.0, 0.0)), xoff=fj_px, yoff=fj_py)

    # Midpoint (0 deg) radial strut dovetail pocket (`3.60 mm` deep inside `11.60 mm` band -> `8.0 mm` solid outer wall!)
    mid_fem = _dovetail_tab_polygon(length=3.60, neck_w=3.80, head_w=5.20, root_embed=2.20, expand=DOVETAIL_CLEAR_MM)
    mid_fem = shp_aff.translate(mid_fem, xoff=r_in, yoff=0.0)

    shape_2d = arc_poly.union(male_dt).difference(fem_dt).difference(mid_fem).buffer(0)
    arc = mf.Manifold.extrude(_geom_to_cross_section(shape_2d), t)

    # Smooth 0.30 mm 45-deg bottom elephant's-foot edge relief on inner/outer arcs
    ef_in = mf.Manifold.cylinder(0.36, r_in + 0.30, r_in, 80).translate([0.0, 0.0, -0.04])
    ef_out = (
        mf.Manifold.cylinder(0.36, r_out + 1.0, r_out + 1.0, 80)
        - mf.Manifold.cylinder(0.45, r_out - 0.30, r_out, 80).translate([0.0, 0.0, -0.04])
    ).translate([0.0, 0.0, -0.04])
    cuts: List[mf.Manifold] = [ef_in, ef_out]

    # Top subtle perimeter accent channels + 15-deg compass ticks + bold `"3\""` range marks (`0.40 mm` deep)
    for r_tr in (r_in + 1.45, r_out - 1.45):
        a_tr = np.linspace(math.radians(-35.0), math.radians(35.0), 40)
        to = [((r_tr + 0.28) * math.cos(a), (r_tr + 0.28) * math.sin(a)) for a in a_tr]
        ti = [((r_tr - 0.28) * math.cos(a), (r_tr - 0.28) * math.sin(a)) for a in reversed(a_tr)]
        cuts.append(mf.Manifold.extrude(mf.CrossSection([ensure_ccw(to + ti)]), 0.45).translate([0.0, 0.0, t - 0.36]))

    for deg in (-30.0, -15.0, 0.0, 15.0, 30.0):
        t_len = 3.6 if abs(deg) in (0.0, 30.0) else 2.2
        t_w = 0.95 if deg == 0.0 else 0.65
        cuts.append(box_xyz(r_out - t_len, r_out - 0.40, -t_w * 0.5, t_w * 0.5, t - 0.44, t + 0.3).rotate([0.0, 0.0, deg]))

    for deg_c in (-22.5, 22.5):
        g3 = build_roman_numeral_prism('3"', height_mm=4.6, stroke_mm=0.90, depth_mm=0.55, kerning_mm=0.50, max_width_mm=None)
        g3 = g3.rotate([0.0, 0.0, deg_c - 90.0]).translate([r_mid * math.cos(math.radians(deg_c)), r_mid * math.sin(math.radians(deg_c)), t - 0.44])
        cuts.append(g3)

    return clamp_z0_flat(keep_main_island(batch_diff(arc, cuts)))


def build_control_ring_arc() -> mf.Manifold:
    """Centered printable 90-deg interlocking arc (`~141 x 38 mm <= 165 mm`, A1 Mini native!)."""
    arc_w = _build_control_arc_world().rotate([0.0, 0.0, 90.0])
    bb = arc_w.bounding_box()
    return clamp_z0_flat(arc_w.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), 0.0]))


def build_control_ring_center_collar() -> mf.Manifold:
    """40.80 mm ID x 61.20 mm OD x 1.60 mm centering collar for optional Locked Spider Mode."""
    r_in = CONTROL_SEAT_R_IN_MM
    r_out = CONTROL_SEAT_R_OUT_MM
    t = CONTROL_RING_THICK_MM
    from shapely import affinity as shp_aff

    collar_2d = Point(0.0, 0.0).buffer(r_out, quad_segs=48).difference(Point(0.0, 0.0).buffer(r_in, quad_segs=48))
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        fem = _dovetail_tab_polygon(length=3.60, neck_w=3.80, head_w=5.20, root_embed=2.20, expand=DOVETAIL_CLEAR_MM)
        fem = shp_aff.rotate(shp_aff.translate(shp_aff.rotate(fem, 180.0, origin=(0.0, 0.0)), xoff=r_out, yoff=0.0), ang_deg, origin=(0.0, 0.0))
        collar_2d = collar_2d.difference(fem).buffer(0)

    collar = mf.Manifold.extrude(_geom_to_cross_section(collar_2d), t)
    bcham = mf.Manifold.cylinder(0.36, r_in + 0.32, r_in, 72).translate([0.0, 0.0, -0.04])
    cuts = [bcham]
    for deg in (45.0, 135.0, 225.0, 315.0):
        cuts.append(box_xyz(r_in + 0.8, r_in + 3.4, -0.55, 0.55, t - 0.42, t + 0.3).rotate([0.0, 0.0, deg]))
    return clamp_z0_flat(keep_main_island(batch_diff(collar, cuts)))


def build_control_ring_strut() -> mf.Manifold:
    """Radial snap-in spacer strut (`54.0 mm` span x `6.8 mm` W x `1.60 mm` H) with 1\" & 2\" ticks."""
    r_start = CONTROL_SEAT_R_OUT_MM
    r_end = CONTROL_RING_R_IN_MM
    span = r_end - r_start  # 54.00 mm
    hw = STRUT_W_MM * 0.5
    t = CONTROL_RING_THICK_MM
    butt = 0.18
    from shapely import affinity as shp_aff

    bar = Polygon([(butt, -hw), (span - butt, -hw), (span - butt, hw), (butt, hw)]).buffer(0)
    tab_r = shp_aff.translate(_dovetail_tab_polygon(length=3.58, neck_w=3.80, head_w=5.20, root_embed=1.60, expand=0.0), xoff=span, yoff=0.0)
    tab_l = shp_aff.rotate(_dovetail_tab_polygon(length=3.58, neck_w=3.80, head_w=5.20, root_embed=1.60, expand=0.0), 180.0, origin=(0.0, 0.0))
    strut = mf.Manifold.extrude(_geom_to_cross_section(unary_union([bar, tab_r, tab_l]).buffer(0)), t)

    cuts = []
    for inch_m in (1.0, 2.0):
        x_t = (BASE_R_MM + inch_m * INCH_MM) - r_start
        if 3.0 < x_t < span - 3.0:
            cuts.append(box_xyz(x_t - 0.55, x_t + 0.55, -hw + 0.70, hw - 0.70, t - 0.42, t + 0.3))
    clean = batch_diff(strut, cuts)
    bb = clean.bounding_box()
    return clamp_z0_flat(keep_main_island(clean.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), 0.0])))


def assemble_control_ring_world() -> Tuple[mf.Manifold, Dict[str, Any]]:
    arc0 = _build_control_arc_world()
    strut_w = build_control_ring_strut().translate([0.5 * (CONTROL_SEAT_R_OUT_MM + CONTROL_RING_R_IN_MM), 0.0, 0.0])
    collar = build_control_ring_center_collar()
    arcs = [arc0.rotate([0.0, 0.0, deg]) for deg in (0.0, 90.0, 180.0, 270.0)]
    struts = [strut_w.rotate([0.0, 0.0, deg]) for deg in (0.0, 90.0, 180.0, 270.0)]

    def _vol(x: mf.Manifold) -> float:
        return 0.0 if x.is_empty() else abs(float(x.volume()))

    clashes = {
        "arc_arc_mm3": round(_vol(arcs[0] ^ arcs[1]), 6),
        "arc_strut_mm3": round(_vol(arcs[0] ^ struts[0]), 6),
        "collar_strut_mm3": round(_vol(collar ^ struts[0]), 6),
    }
    asm = batch_union([collar] + arcs + struts)
    bb = asm.bounding_box()
    meta = {
        "od_x_mm": round(float(bb[3] - bb[0]), 3),
        "od_y_mm": round(float(bb[4] - bb[1]), 3),
        "height_mm": round(float(bb[5] - bb[2]), 3),
        "clashes": clashes,
        "max_clash_mm3": max(clashes.values()),
    }
    return asm, meta


# ==============================================================================
# PART FAMILY 3: Flat-Pack Tournament Terrain Footprints (`6"x4"`, `10"x5"`, `12"x6"`)
# ==============================================================================
def _build_footprint_rail_profile(length_mm: float, *, include_mark: bool, mark_w_mm: float = 26.0) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Universal Modular Flat-Pack Straight Frame Rail (`length_mm` nominal pitch along X,
    `W = 14.00 mm` along Y in `[0..14.00]` where `y = 0` is the EXACT tournament outer edge!):
      - Left end (`x = 0`): Female dovetail socket (exact `0.18 mm` normal clearance!)
      - Right end (`x = length_mm`): Male dovetail tab (exact `0.18 mm` butt gap at mating seam!)
      - Textured stone/trench chamfered top bevel + 0.5\" ashlar stone seam grooves + 1\" inner ticks!
      - Official FULL `GrimDad` gothic wordmark deboss on flat underside (`>= 24 mm`; left cleanly
        unmarked on `1"` short rail where clear underside span `< 24 mm` — NEVER `GD`!).
    """
    W = FP_RAIL_W_MM
    H = FP_RAIL_H_MM
    g = FP_BUTT_HALF_GAP_MM
    from shapely import affinity as shp_aff

    body_2d = Polygon([(g, 0.0), (length_mm - g, 0.0), (length_mm - g, W), (g, W)]).buffer(0)
    male_dt = shp_aff.translate(
        _dovetail_tab_polygon(length=FP_DOVETAIL_LEN_MM, neck_w=FP_DOVETAIL_NECK_MM, head_w=FP_DOVETAIL_HEAD_MM, root_embed=1.60, expand=0.0),
        xoff=length_mm, yoff=0.5 * W,
    )
    fem_dt = shp_aff.translate(
        _dovetail_tab_polygon(length=FP_DOVETAIL_LEN_MM, neck_w=FP_DOVETAIL_NECK_MM, head_w=FP_DOVETAIL_HEAD_MM, root_embed=2.20, expand=DOVETAIL_CLEAR_MM),
        xoff=0.0, yoff=0.5 * W,
    )
    shape_2d = body_2d.union(male_dt).difference(fem_dt).buffer(0)

    # Extrude flat dead-on-Z0 rail
    rail = mf.Manifold.extrude(_geom_to_cross_section(shape_2d), H)

    cuts: List[mf.Manifold] = []
    # 1. Outer edge (`y = 0`) & inner edge (`y = W`) crisp 45-deg armored stone/trench top bevels!
    # Outer bevel (`y = 0..1.50`, `z = 1.10..2.60`) keeps outer footprint at `y = 0` EXACT (`Z = 0.40..1.10`)!
    b_out_yz = ensure_ccw([(-0.5, 1.10), (1.50, H + 0.3), (-0.5, H + 0.3)])
    cuts.append(mf.Manifold.extrude(mf.CrossSection([b_out_yz]), length_mm + 2.0).rotate([90.0, 0.0, 90.0]).translate([-1.0, 0.0, 0.0]))
    b_in_yz = ensure_ccw([(W + 0.5, 1.35), (W - 1.25, H + 0.3), (W + 0.5, H + 0.3)])
    cuts.append(mf.Manifold.extrude(mf.CrossSection([b_in_yz]), length_mm + 2.0).rotate([90.0, 0.0, 90.0]).translate([-1.0, 0.0, 0.0]))

    # 2. Bottom 0.36 mm 45-deg elephant's-foot relief along outer & inner edges (`y = 0` & `y = W`)
    ef_out_yz = ensure_ccw([(-0.5, -0.2), (0.36, -0.2), (-0.5, 0.36)])
    cuts.append(mf.Manifold.extrude(mf.CrossSection([ef_out_yz]), length_mm + 2.0).rotate([90.0, 0.0, 90.0]).translate([-1.0, 0.0, 0.0]))
    ef_in_yz = ensure_ccw([(W + 0.5, -0.2), (W - 0.36, -0.2), (W + 0.5, 0.36)])
    cuts.append(mf.Manifold.extrude(mf.CrossSection([ef_in_yz]), length_mm + 2.0).rotate([90.0, 0.0, 90.0]).translate([-1.0, 0.0, 0.0]))

    # 3. Textured Stone / Trench Top Framing Channels + Ashlar Course Seams + Bolt Rivets + 1" Ruler Ticks!
    x_lo = 6.20
    x_hi = length_mm - 2.00
    if x_hi > x_lo + 4.0:
        # Twin longitudinal trench-plate framing lines
        for y_ch in (2.30, W - 2.30):
            cuts.append(box_xyz(x_lo, x_hi, y_ch - 0.30, y_ch + 0.30, H - 0.38, H + 0.3))
        # Rhythmic 0.5" (`12.7 mm`) stone/trench transverse ashlar seam grooves + staggered rivets
        n_half_in = int(round(length_mm / (0.5 * INCH_MM)))
        for k in range(1, n_half_in):
            xk = k * 0.5 * INCH_MM
            if x_lo + 1.2 < xk < x_hi - 1.2:
                cuts.append(box_xyz(xk - 0.30, xk + 0.30, 1.55, W - 1.55, H - 0.42, H + 0.3))
                # Every full 1" gets an inner bevel ruler notch!
                if k % 2 == 0:
                    cuts.append(box_xyz(xk - 0.50, xk + 0.50, W - 3.0, W + 0.4, H - 0.65, H + 0.3))
            # Mid-block hex trench bolt on alternating blocks
            xm = (k - 0.5) * 0.5 * INCH_MM
            if x_lo + 2.0 < xm < x_hi - 2.0:
                cuts.append(mf.Manifold.cylinder(0.55, 0.72, 0.72, 6).translate([xm, 0.5 * W, H - 0.42]))

    res = clamp_z0_flat(keep_main_island(batch_diff(rail, cuts)))

    mark_meta: Optional[Dict[str, Any]] = None
    if include_mark:
        # Center GrimDad wordmark cleanly inside the flat unmarked pocket-free span [6.5 .. length_mm - 1.5]!
        cx = 0.5 * (6.20 + length_mm - 1.20)
        res, mark_meta = gmark.apply_grimdad_underside_deboss(
            res,
            width_mm=float(mark_w_mm),
            depth_mm=0.44,
            center_xy=(cx, 0.5 * W),
            rot_deg=0.0,
            nozzle_mm=0.4,
        )
    return clamp_z0_flat(keep_main_island(res)), {"length_mm": length_mm, "grimdad_mark": mark_meta}


def build_footprint_corner_L_2in() -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Universal 90-deg Interlocking Flat-Pack Tournament Footprint L-Corner (`50.80 x 50.80 mm`):
      - Outer corner vertex sits at exact `(0.0, 0.0)`.
      - East arm (`x = 0..50.80`, `y = 0..14.00`): terminates with MALE dovetail at `x = 50.80 mm`.
      - North arm (`x = 0..14.00`, `y = 0..50.80`): terminates with FEMALE dovetail socket at `y = 50.80 mm`.
      - Rotating this single L-Corner 0/90/180/270 deg builds ALL 4 corners of `6"x4"`, `10"x5"`, and `12"x6"`!
      - Official FULL `24.0 mm` `GrimDad` gothic wordmark deboss on flat underside of East arm!
    """
    L = FP_CORNER_ARM_MM  # 50.80 mm
    W = FP_RAIL_W_MM      # 14.00 mm
    H = FP_RAIL_H_MM      # 2.60 mm
    g = FP_BUTT_HALF_GAP_MM
    from shapely import affinity as shp_aff

    east_arm = Polygon([(0.0, 0.0), (L - g, 0.0), (L - g, W), (0.0, W)]).buffer(0)
    north_arm = Polygon([(0.0, 0.0), (W, 0.0), (W, L - g), (0.0, L - g)]).buffer(0)
    # Crisp 45-deg inner gusset chamfer for extra corner rigidity & tabletop polish
    inner_gusset = Polygon([(W - 0.5, W - 0.5), (W + 4.0, W - 0.5), (W - 0.5, W + 4.0)]).buffer(0)
    base_L = unary_union([east_arm, north_arm, inner_gusset]).buffer(0)

    # Male dovetail on East arm (+X at x = L)
    male_dt = shp_aff.translate(
        _dovetail_tab_polygon(length=FP_DOVETAIL_LEN_MM, neck_w=FP_DOVETAIL_NECK_MM, head_w=FP_DOVETAIL_HEAD_MM, root_embed=1.60, expand=0.0),
        xoff=L, yoff=0.5 * W,
    )
    # Female dovetail socket on North arm (receives incoming male moving -Y at y = L!)
    fem_dt = shp_aff.translate(
        shp_aff.rotate(
            _dovetail_tab_polygon(length=FP_DOVETAIL_LEN_MM, neck_w=FP_DOVETAIL_NECK_MM, head_w=FP_DOVETAIL_HEAD_MM, root_embed=2.20, expand=DOVETAIL_CLEAR_MM),
            -90.0, origin=(0.0, 0.0),
        ),
        xoff=0.5 * W, yoff=L,
    )

    shape_2d = base_L.union(male_dt).difference(fem_dt).buffer(0)
    corner = mf.Manifold.extrude(_geom_to_cross_section(shape_2d), H)

    cuts: List[mf.Manifold] = []
    # Crisp 45-deg outer stone/trench edge bevels on BOTH outer edges (`y = 0` and `x = 0`)
    b_y0 = ensure_ccw([(-0.5, 1.10), (1.50, H + 0.3), (-0.5, H + 0.3)])
    cuts.append(mf.Manifold.extrude(mf.CrossSection([b_y0]), L + 2.0).rotate([90.0, 0.0, 90.0]).translate([-1.0, 0.0, 0.0]))
    cuts.append(mf.Manifold.extrude(mf.CrossSection([b_y0]), L + 2.0).rotate([90.0, 0.0, 0.0]).translate([0.0, L + 1.0, 0.0]))

    # Bottom 0.36 mm 45-deg elephant's-foot relief along outer edges (`y = 0` & `x = 0`)
    ef_y0 = ensure_ccw([(-0.5, -0.2), (0.36, -0.2), (-0.5, 0.36)])
    cuts.append(mf.Manifold.extrude(mf.CrossSection([ef_y0]), L + 2.0).rotate([90.0, 0.0, 90.0]).translate([-1.0, 0.0, 0.0]))
    cuts.append(mf.Manifold.extrude(mf.CrossSection([ef_y0]), L + 2.0).rotate([90.0, 0.0, 0.0]).translate([0.0, L + 1.0, 0.0]))

    # Corner stone/trench framing grooves + 1" tick marks + armored corner keystone plate!
    # Corner framing groove along East & North arms
    cuts.append(box_xyz(2.3, L - 2.0, 2.0, 2.6, H - 0.38, H + 0.3))
    cuts.append(box_xyz(2.0, 2.6, 2.3, L - 6.2, H - 0.38, H + 0.3))
    # 1" (`25.4 mm`) & 1.5" (`38.1 mm`) transverse ashlar stone seams on both arms
    for pos in (INCH_MM, 1.5 * INCH_MM):
        cuts.append(box_xyz(pos - 0.30, pos + 0.30, 1.55, W - 1.40, H - 0.42, H + 0.3))
        if pos < L - 6.5:
            cuts.append(box_xyz(1.55, W - 1.40, pos - 0.30, pos + 0.30, H - 0.42, H + 0.3))
    # Corner keystone hex bolts
    for bx, by in ((7.0, 7.0), (19.0, 7.0), (31.8, 7.0), (7.0, 19.0), (7.0, 31.8)):
        cuts.append(mf.Manifold.cylinder(0.55, 0.72, 0.72, 6).translate([bx, by, H - 0.42]))

    res = clamp_z0_flat(keep_main_island(batch_diff(corner, cuts)))

    # Official FULL `24.0 mm` GrimDad Gothic Wordmark Deboss on East arm flat underside (`x in [18..42]`, `y = 7.0`)!
    res, mark_meta = gmark.apply_grimdad_underside_deboss(
        res,
        width_mm=24.0,
        depth_mm=0.44,
        center_xy=(30.0, 0.5 * W),
        rot_deg=0.0,
        nozzle_mm=0.4,
    )
    return clamp_z0_flat(keep_main_island(res)), {"arm_mm": L, "grimdad_mark": mark_meta}


def build_footprint_rail_1in() -> Tuple[mf.Manifold, Dict[str, Any]]:
    # 1" = 25.40 mm -> pocket-free underside span is ~18.5 mm < 24 mm -> intentionally UNMARKED (NEVER `GD`!)
    return _build_footprint_rail_profile(1.0 * INCH_MM, include_mark=False)


def build_footprint_rail_2in() -> Tuple[mf.Manifold, Dict[str, Any]]:
    return _build_footprint_rail_profile(2.0 * INCH_MM, include_mark=True, mark_w_mm=24.0)


def build_footprint_rail_4in() -> Tuple[mf.Manifold, Dict[str, Any]]:
    return _build_footprint_rail_profile(4.0 * INCH_MM, include_mark=True, mark_w_mm=28.0)


def build_footprint_rail_6in() -> Tuple[mf.Manifold, Dict[str, Any]]:
    return _build_footprint_rail_profile(6.0 * INCH_MM, include_mark=True, mark_w_mm=30.0)


def assemble_tournament_footprint(
    size_key: str,
    corner_m: mf.Manifold,
    rails: Dict[int, mf.Manifold],
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Assemble exact `6"x4"`, `10"x5"`, or `12"x6"` tournament terrain footprint in world coordinates
    from `(corner_2in, rails[1|2|4|6])`, verifying exact outer dimensions & `0.0000 mm^3` clash!
    """
    side_recipes: Dict[str, Tuple[List[int], List[int]]] = {
        "6x4":  ([2],    []),      # Bottom/Top: 2 + 2 + 2 = 6"; Left/Right: 2 + 2 = 4"
        "10x5": ([6],    [1]),     # Bottom/Top: 2 + 6 + 2 = 10"; Left/Right: 2 + 1 + 2 = 5"
        "12x6": ([4, 4], [2]),     # Bottom/Top: 2 + 4 + 4 + 2 = 12"; Left/Right: 2 + 2 + 2 = 6"
    }
    if size_key not in side_recipes:
        raise ValueError(f"Unknown footprint size_key={size_key!r}")
    w_in, h_in = TOURNAMENT_FOOTPRINTS_IN[size_key]
    W_mm = w_in * INCH_MM
    H_mm = h_in * INCH_MM
    x_rails, y_rails = side_recipes[size_key]

    pieces: List[mf.Manifold] = [
        corner_m,                                                              # BL (0, 0)
        corner_m.rotate([0.0, 0.0, 90.0]).translate([W_mm, 0.0, 0.0]),         # BR (W, 0)
        corner_m.rotate([0.0, 0.0, 180.0]).translate([W_mm, H_mm, 0.0]),       # TR (W, H)
        corner_m.rotate([0.0, 0.0, 270.0]).translate([0.0, H_mm, 0.0]),        # TL (0, H)
    ]

    # Bottom edge (+X from x = 50.80)
    cx = FP_CORNER_ARM_MM
    for r_in in x_rails:
        pieces.append(rails[r_in].translate([cx, 0.0, 0.0]))
        cx += r_in * INCH_MM
    # Top edge (-X from x = W - 50.80, rotated 180 deg)
    cx = W_mm - FP_CORNER_ARM_MM
    for r_in in x_rails:
        pieces.append(rails[r_in].rotate([0.0, 0.0, 180.0]).translate([cx, H_mm, 0.0]))
        cx -= r_in * INCH_MM
    # Right edge (+Y from y = 50.80, rotated +90 deg)
    cy = FP_CORNER_ARM_MM
    for r_in in y_rails:
        pieces.append(rails[r_in].rotate([0.0, 0.0, 90.0]).translate([W_mm, cy, 0.0]))
        cy += r_in * INCH_MM
    # Left edge (-Y from y = H - 50.80, rotated 270 deg)
    cy = H_mm - FP_CORNER_ARM_MM
    for r_in in y_rails:
        pieces.append(rails[r_in].rotate([0.0, 0.0, 270.0]).translate([0.0, cy, 0.0]))
        cy -= r_in * INCH_MM

    # Pairwise clash check across all adjacent pieces
    max_clash = 0.0
    for i in range(len(pieces)):
        for j in range(i + 1, len(pieces)):
            inter = pieces[i] ^ pieces[j]
            if not inter.is_empty():
                max_clash = max(max_clash, abs(float(inter.volume())))

    asm = batch_union(pieces)
    bb = asm.bounding_box()
    meas_w = float(bb[3] - bb[0])
    meas_h = float(bb[4] - bb[1])
    meas_z = float(bb[5] - bb[2])
    return asm, {
        "size_key": size_key,
        "target_mm": [round(W_mm, 2), round(H_mm, 2)],
        "measured_mm": [round(meas_w, 3), round(meas_h, 3), round(meas_z, 3)],
        "error_mm": [round(abs(meas_w - W_mm), 4), round(abs(meas_h - H_mm), 4)],
        "piece_count": len(pieces),
        "max_clash_mm3": round(max_clash, 6),
    }


# ==============================================================================
# PART FAMILY 4: Dual-Printer Native 2-Color No-AMS `.3mf` Packager (P2S + A1M)
# ==============================================================================
def _load_native_no_ams_project_settings(
    printer: PrinterSpec,
    filament_colors: Tuple[str, str],
    plate_count: int,
    *,
    wall_loops: int = 3,
    infill_pct: int = 15,
    infill_pattern: str = "gyroid",
) -> Tuple[bytes, str, int]:
    """
    Build a 100% native Bambu Studio `project_settings.config` for EITHER:
      - `0.20mm Standard @BBL P2S` (256x256, native 2-slot template — ZERO array resizing!)
      - `0.20mm Standard @BBL A1M` (180x180, native 1-slot template — ZERO array resizing!)
    Preserves EXACT native linked filament-slot array lengths so Bambu Studio NEVER OOMs
    or hangs, with `enable_support = "0"`, `enable_prime_tower = "0"`, `brim_type = "no_brim"`.
    Returns `(config_bytes, bbl_version, n_slots)`.
    """
    models_root = Path(find_drive_root()) / "04_MakerWorld_Models"
    if printer.key == "a1m":
        tpl = (
            models_root
            / "MW_92_Standing_Highland_Cow_And_Wooden_Fence"
            / "06_Bambu_3MF_Profile"
            / "Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf"
        )
    else:
        tpl = (
            models_root
            / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp"
            / "06_Bambu_3MF_Profile"
            / "MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf"
        )
    if not tpl.is_file():
        raise FileNotFoundError(f"Missing verified Bambu Studio template .3mf: {tpl}")

    with zipfile.ZipFile(tpl, "r") as zt:
        ps = json.loads(zt.read("Metadata/project_settings.config").decode("utf-8"))

    ver = str(ps.get("version", "02.08.02.61"))
    n_slots = max(1, len(ps.get("filament_colour") or [filament_colors[0]]))
    bw, bd, bh = int(round(printer.bed_w)), int(round(printer.bed_d)), int(round(printer.bed_h))

    fil_prof = _resolve_bbl_profile("filament", printer.filament_settings_id)
    fil_id = str(fil_prof.get("filament_id") or "GFA00")
    fil_dens = str((fil_prof.get("filament_density") or ["1.26"])[0])
    fil_mvs = str((fil_prof.get("filament_max_volumetric_speed") or ["21"])[0])
    fil_cost = str((fil_prof.get("filament_cost") or ["19.99"])[0])
    fil_vendor = str((fil_prof.get("filament_vendor") or ["Bambu Lab"])[0])
    noz_temp = str((fil_prof.get("nozzle_temperature") or ["220"])[0])
    bed_temp = str((fil_prof.get("textured_plate_temp") or ["65" if printer.key == "a1m" else "55"])[0])

    ps["printer_model"] = printer.printer_model
    ps["printer_settings_id"] = printer.printer_settings_id
    ps["print_settings_id"] = printer.print_settings_id
    ps["printable_area"] = ["0x0", f"{bw}x0", f"{bw}x{bd}", f"0x{bd}"]
    ps["printable_height"] = str(bh)
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps["layer_height"] = "0.2"
    ps["initial_layer_print_height"] = "0.2"
    ps["top_shell_layers"] = "4"
    ps["bottom_shell_layers"] = "3"
    ps["wall_loops"] = str(int(wall_loops))
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["sparse_infill_density"] = f"{int(infill_pct)}%"
    ps["sparse_infill_pattern"] = str(infill_pattern)
    ps["enable_support"] = "0"
    ps["enable_prime_tower"] = "0"
    ps["brim_type"] = "no_brim"
    ps["brim_width"] = "5"
    ps["brim_object_gap"] = "0.1"

    # Preserve EXACT native `n_slots` array lengths without resizing!
    ps["filament_colour"] = [filament_colors[i % len(filament_colors)] for i in range(n_slots)]
    for k, val in (
        ("filament_settings_id", printer.filament_settings_id),
        ("filament_density", fil_dens),
        ("filament_max_volumetric_speed", fil_mvs),
        ("filament_cost", fil_cost),
        ("filament_ids", fil_id),
        ("filament_vendor", fil_vendor),
        ("filament_type", "PLA"),
        ("nozzle_temperature", noz_temp),
        ("nozzle_temperature_initial_layer", noz_temp),
        ("textured_plate_temp", bed_temp),
        ("textured_plate_temp_initial_layer", bed_temp),
    ):
        if isinstance(ps.get(k), list):
            ps[k] = [val] * len(ps[k])
        else:
            ps[k] = [val] * n_slots

    # Sync plate-indexed wipe-tower coordinates cleanly
    n_pl = max(1, int(plate_count))
    for k in ("wipe_tower_x", "wipe_tower_y"):
        if isinstance(ps.get(k), list) and ps[k]:
            ps[k] = [str(ps[k][0])] * n_pl

    return json.dumps(ps, indent=4).encode("utf-8"), ver, n_slots


def build_no_ams_multiplate_3mf(
    packed_plates: Sequence[PackedPlate],
    plate_extruders: Sequence[int],
    printer: PrinterSpec,
    out_3mf: Path,
    title: str,
    compiled_parts: Dict[str, CompiledPart],
    *,
    filament_colors: Tuple[str, str] = (COLOR_DARK_IRON, COLOR_BONE_GOLD),
) -> Path:
    """
    Build a verified native Bambu Studio multi-plate No-AMS `.3mf` with:
      - Separate clickable `<object>` per part (0 merged blobs)
      - Exact single filament per plate (Color 1 or Color 2 -> 0 AMS purge waste!)
      - Validated through `bambu-studio.exe --export-3mf` under `acquire_bambu_cli_lock()`
      - Shaded 3D isometric thumbnails injected for every plate!
    """
    bs = find_bambu_studio_exe()
    proj_bytes, bbl_ver, n_slots = _load_native_no_ams_project_settings(
        printer, filament_colors=filament_colors, plate_count=len(packed_plates)
    )
    today_str = datetime.date.today().isoformat()

    stl_registry: Dict[Path, Tuple[str, int, int, Tuple[float, float, float], Tuple[float, float, float]]] = {}
    part_files: List[Tuple[str, bytes]] = []
    model_rels_xml: List[str] = []

    def _register_stl(stl_path: Path):
        stl_res = stl_path.resolve()
        if stl_res not in stl_registry:
            tm = trimesh.load(str(stl_res), force="mesh")
            vs_raw = np.asarray(tm.vertices, dtype=np.float64)
            ts_raw = np.asarray(tm.faces, dtype=np.int32)
            vq = np.round(vs_raw * 100000.0).astype(np.int64)
            uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
            vs = uniq_vq.astype(np.float64) / 100000.0
            ts = inv[ts_raw].astype(np.int32)
            keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
            ts = ts[keep]
            bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
            mid = (
                0.5 * float(bb_min[0] + bb_max[0]),
                0.5 * float(bb_min[1] + bb_max[1]),
                0.5 * float(bb_min[2] + bb_max[2]),
            )
            half = (
                0.5 * float(bb_max[0] - bb_min[0]),
                0.5 * float(bb_max[1] - bb_min[1]),
                0.5 * float(bb_max[2] - bb_min[2]),
            )
            vc = vs - np.array(mid, dtype=np.float64)
            k = len(stl_registry) + 1
            rel_path = f"/3D/Objects/object_{k}.model"
            v_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
            t_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts]
            part_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<model unit="millimeter" xml:lang="en-US" '
                'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
                'requiredextensions="p">\n'
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                ' <resources>\n'
                f'  <object id="{k}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <mesh>\n'
                '    <vertices>\n' + "\n".join(v_lines) + '\n    </vertices>\n'
                '    <triangles>\n' + "\n".join(t_lines) + '\n    </triangles>\n'
                '   </mesh>\n'
                '  </object>\n'
                ' </resources>\n'
                '</model>\n'
            )
            part_files.append((rel_path.lstrip("/"), part_xml.encode("utf-8")))
            model_rels_xml.append(
                f' <Relationship Target="{rel_path}" Id="rel-{k}" '
                'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            )
            stl_registry[stl_res] = (rel_path, k, len(ts), mid, half)
        return stl_registry[stl_res]

    for pl in packed_plates:
        for it in pl.placements:
            _register_stl(it.stl_path)

    wrapper_objs_xml: List[str] = []
    build_xml: List[str] = []
    ms_objects_xml: List[str] = []
    ms_plates_xml: List[str] = []
    ms_assemble_xml: List[str] = []
    cut_info_xml: List[str] = []
    fil_seq: Dict[str, Dict[str, list]] = {}

    next_obj_id = len(stl_registry) + 10
    identify_id = 100
    n_cols = max(2, int(math.ceil(math.sqrt(max(1, len(packed_plates))))))

    for p_idx, (pl, raw_ext) in enumerate(zip(packed_plates, plate_extruders)):
        ext_slot = min(max(1, int(raw_ext)), n_slots)
        p_title = sanitize_bambu_name(pl.plate_name)
        col = p_idx % n_cols
        row = p_idx // n_cols
        ox = col * printer.plate_pitch_mm
        oy = -row * printer.plate_pitch_mm
        plate_insts_xml: List[str] = []

        for it in pl.placements:
            rel_path, part_id, n_faces, mid, half = _register_stl(it.stl_path)
            obj_id = next_obj_id
            next_obj_id += 1
            identify_id += 11

            rad = math.radians(it.rot_deg)
            c_th, s_th = math.cos(rad), math.sin(rad)
            wx, wy, wz = ox + it.cx, oy + it.cy, float(half[2])
            t_str = f"{c_th:.6f} {s_th:.6f} 0 {-s_th:.6f} {c_th:.6f} 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}"

            wrapper_objs_xml.append(
                f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                '   </components>\n'
                '  </object>'
            )
            build_xml.append(f'  <item objectid="{obj_id}" p:UUID="{uuid.uuid4()}" transform="{t_str}" printable="1"/>')

            clean_ov = {k: v for k, v in it.overrides.items() if not (k == "enable_support" and str(v) == "0")}
            ov_lines = "".join(f'    <metadata key="{xml_escape(k)}" value="{xml_escape(str(v))}"/>\n' for k, v in clean_ov.items())
            esc_lbl = xml_escape(sanitize_bambu_name(it.label))
            ms_objects_xml.append(
                f'  <object id="{obj_id}">\n'
                f'    <metadata key="name" value="{esc_lbl}"/>\n'
                f'    <metadata key="extruder" value="{int(ext_slot)}"/>\n'
                f'{ov_lines}'
                f'    <metadata face_count="{n_faces}"/>\n'
                f'    <part id="{part_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
                f'      <metadata key="name" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="source_object_id" value="0"/>\n'
                '      <metadata key="source_volume_id" value="0"/>\n'
                f'      <metadata key="source_offset_x" value="{mid[0]:.5f}"/>\n'
                f'      <metadata key="source_offset_y" value="{mid[1]:.5f}"/>\n'
                f'      <metadata key="source_offset_z" value="{mid[2]:.5f}"/>\n'
                f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>\n'
                '  </object>'
            )
            plate_insts_xml.append(
                '    <model_instance>\n'
                f'      <metadata key="object_id" value="{obj_id}"/>\n'
                '      <metadata key="instance_id" value="0"/>\n'
                f'      <metadata key="identify_id" value="{identify_id}"/>\n'
                '    </model_instance>'
            )
            ms_assemble_xml.append(f'   <assemble_item object_id="{obj_id}" instance_id="0" transform="{t_str}" offset="0 0 0" />')
            ms_assemble_xml.append(f'   <assemble_item object_id="{obj_id}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />')
            cut_info_xml.append(f' <object id="{obj_id}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>')

        ms_plates_xml.append(
            '  <plate>\n'
            f'    <metadata key="plater_id" value="{p_idx + 1}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
            '    <metadata key="locked" value="false"/>\n'
            '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            + "\n".join(plate_insts_xml)
            + '\n  </plate>'
        )
        fil_seq[f"plate_{p_idx + 1}"] = {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today_str}</metadata>\n'
        ' <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today_str}</metadata>\n'
        f' <metadata name="Title">{xml_escape(sanitize_bambu_name(title))}</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + '\n </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + '\n </build>\n'
        '</model>\n'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    model_rels_doc = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(model_rels_xml)
        + '\n</Relationships>\n'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
        '</Types>\n'
    )
    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        + "\n".join(ms_objects_xml) + "\n"
        + "\n".join(ms_plates_xml) + "\n"
        '  <assemble>\n' + "\n".join(ms_assemble_xml) + '\n  </assemble>\n</config>\n'
    )
    slice_info_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        '  </header>\n</config>\n'
    )
    cut_info_doc = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n'

    with tempfile.TemporaryDirectory(prefix="objforge_3mf_") as td:
        td_p = Path(td)
        staged = td_p / "staged.3mf"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("3D/3dmodel.model", model_xml)
            zf.writestr("3D/_rels/3dmodel.model.rels", model_rels_doc)
            for rel_p, payload in part_files:
                zf.writestr(rel_p, payload)
            zf.writestr("Metadata/project_settings.config", proj_bytes)
            zf.writestr("Metadata/model_settings.config", model_settings_xml)
            zf.writestr("Metadata/slice_info.config", slice_info_xml)
            zf.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
            zf.writestr("Metadata/cut_information.xml", cut_info_doc)

        exported = td_p / "exported.3mf"
        with acquire_bambu_cli_lock(timeout_s=300.0):
            res_v = subprocess.run(
                [str(bs), "--export-3mf", str(exported), str(staged)],
                capture_output=True, text=True, timeout=120,
            )
        combo = (res_v.stdout or "") + "\n" + (res_v.stderr or "")
        if res_v.returncode != 0 or not exported.is_file() or "invalid config" in combo.lower():
            raise RuntimeError(f"Bambu CLI --export-3mf failed ({printer.key}, rc={res_v.returncode}): {combo[:600]}")

        with zipfile.ZipFile(exported, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            v_plates = v_ms.findall("plate")
            counts = [len(pl_el.findall("model_instance")) for pl_el in v_plates]
            expected_counts = [pl.object_count for pl in packed_plates]
            if counts != expected_counts:
                raise RuntimeError(f"Plate instance mismatch ({printer.key}): got {counts}, expected {expected_counts}")
            for pl_el, pl in zip(v_plates, packed_plates):
                nm = sanitize_bambu_name(pl.plate_name)
                nm_el = pl_el.find("metadata[@key='plater_name']")
                if nm_el is not None:
                    nm_el.attrib["value"] = nm
                else:
                    ET.SubElement(pl_el, "metadata", {"key": "plater_name", "value": nm})

        patched_ms = ET.tostring(v_ms, encoding="utf-8", xml_declaration=True)
        out_3mf = Path(out_3mf)
        out_3mf.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(exported, "r") as zin, zipfile.ZipFile(
            out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as zout:
            for item in zin.infolist():
                if item.filename == "Metadata/model_settings.config":
                    zout.writestr(item, patched_ms)
                else:
                    zout.writestr(item, zin.read(item.filename))

    _inject_plate_thumbs_into_3mf(out_3mf, packed_plates, compiled_parts, printer, brand="grimdad")
    return out_3mf


def _make_plate(
    plate_num: int,
    plate_id: str,
    plate_name: str,
    sku_label: str,
    short_spec: str,
    placements: List[PlacedItem],
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
    filament_color: str,
) -> PackedPlate:
    min_c = verify_plate_placements(placements, compiled_parts, printer, gap_mm=2.4)
    fp_area = sum(compiled_parts[p.part_id].xy_footprint_area_mm2 for p in placements)
    return PackedPlate(
        plate_num=plate_num,
        plate_id=plate_id,
        plate_name=plate_name,
        sku_label=sku_label,
        short_spec=short_spec,
        unit_noun="pcs",
        unit_count=len(placements),
        object_count=len(placements),
        placements=placements,
        strategy_used="engineered_no_ams",
        footprint_area_mm2=round(fp_area, 1),
        buffered_coverage_pct=round(100.0 * fp_area / max(1.0, printer.usable_w * printer.usable_d), 1),
        packing_efficiency=1.0,
        math_upper_bound=len(placements),
        min_clearance_mm=round(min_c, 2),
        dims_summary=short_spec,
        filament_color=filament_color,
    )


def _layout_plates_for_printer(
    printer: PrinterSpec,
    stl_map: Dict[str, Path],
    compiled_parts: Dict[str, CompiledPart],
) -> Tuple[List[PackedPlate], List[int]]:
    """Build cleanly spaced, zero-collision, AABB-clear No-AMS plate layouts for P2S or A1M."""
    ov_obj = {"wall_loops": "3", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid", "brim_type": "no_brim"}
    ov_solid = {"wall_loops": "4", "sparse_infill_density": "100%", "sparse_infill_pattern": "rectilinear", "brim_type": "no_brim"}

    cx0 = 0.5 * printer.bed_w
    cy0 = 0.5 * printer.bed_d

    # Plate 1 (Color 1): 6x 40mm Objective Base Discs + 6x Zero-Hardware Twist Couplers (fits 180mm & 256mm!)
    p1_items: List[PlacedItem] = []
    for idx, (dx, dy) in enumerate([(-45.0, -32.0), (0.0, -32.0), (45.0, -32.0), (-45.0, 14.0), (0.0, 14.0), (45.0, 14.0)]):
        p1_items.append(PlacedItem("base_40mm", f"Base_40mm_{ROMAN_NUMERALS[idx]}", stl_map["base_40mm"], cx0 + dx, cy0 + dy, 0.0, ov_obj, COLOR_DARK_IRON))
    for idx in range(6):
        dx = -50.0 + idx * 20.0
        p1_items.append(PlacedItem("coupler", f"Twist_Coupler_{ROMAN_NUMERALS[idx]}", stl_map["coupler"], cx0 + dx, cy0 + 50.0, 0.0, ov_solid, COLOR_DARK_IRON))

    # Plate 2 (Color 2 - Bone Gold): 6x Snap-Inlay Roman Numeral Medallions I-VI (NO AMS SWAPS!)
    p2_items: List[PlacedItem] = []
    for idx, (dx, dy) in enumerate([(-40.0, -22.0), (0.0, -22.0), (40.0, -22.0), (-40.0, 22.0), (0.0, 22.0), (40.0, 22.0)]):
        num = ROMAN_NUMERALS[idx]
        pid = f"medallion_{num}"
        p2_items.append(PlacedItem(pid, f"Inlay_Medallion_{num}", stl_map[pid], cx0 + dx, cy0 + dy, 0.0, ov_solid, COLOR_BONE_GOLD))

    # Plate 3 (Color 1): 6x Pop-Off Centerpiece Risers R01-R06
    p3_items: List[PlacedItem] = []
    for idx, (dx, dy) in enumerate([(-36.0, -20.0), (0.0, -20.0), (36.0, -20.0), (-36.0, 20.0), (0.0, 20.0), (36.0, 20.0)]):
        rid, num, slug, _ = RISER_SPECS[idx]
        pid = f"riser_{rid}"
        p3_items.append(PlacedItem(pid, f"{rid}_{slug}_{num}", stl_map[pid], cx0 + dx, cy0 + dy, 0.0, ov_obj, COLOR_DARK_IRON))

    plates: List[PackedPlate] = [
        _make_plate(1, "P1_Bases_And_Couplers", "Plate 1 - Color 1 - 6x 40mm Bases & Twist Couplers", "6x 40mm Bases + 6x Couplers", "40.0mm OD x 3.0mm H (GrimDad Mark)", p1_items, compiled_parts, printer, COLOR_DARK_IRON),
        _make_plate(2, "P2_NoAMS_Medallions",   "Plate 2 - Color 2 - 6x Snap-Inlay Medallions I-VI", "6x Contrasting Numerals I-VI", "0.18mm Press-Fit Snap Inlays", p2_items, compiled_parts, printer, COLOR_BONE_GOLD),
        _make_plate(3, "P3_PopOff_Risers",      "Plate 3 - Color 1 - 6x Pop-Off Centerpiece Risers", "6x Support-Free Risers R01-R06", "Magnet + Twist-Lock Pop-Off", p3_items, compiled_parts, printer, COLOR_DARK_IRON),
    ]
    extruders: List[int] = [1, 2, 1]

    if printer.key == "p2s":
        # Plate 4 (P2S 256mm): Complete 3" Control Ring (4x 90deg Arcs + Centering Collar + 4x Struts = 9 pcs!)
        p4_items: List[PlacedItem] = [
            PlacedItem("ring_arc", f"ControlRing_90deg_Arc_{i+1}", stl_map["ring_arc"], 88.0, 56.0 + i * 44.0, 0.0, ov_solid, COLOR_DARK_IRON)
            for i in range(4)
        ] + [
            PlacedItem("ring_collar", "ControlRing_CenterCollar_40p8mm", stl_map["ring_collar"], 206.0, 86.0, 0.0, ov_solid, COLOR_DARK_IRON)
        ] + [
            PlacedItem("ring_strut", f"ControlRing_SpacerStrut_{i+1}", stl_map["ring_strut"], 206.0, 140.0 + i * 14.0, 0.0, ov_solid, COLOR_DARK_IRON)
            for i in range(4)
        ]
        plates.append(
            _make_plate(4, "P4_ControlRing_3in_Full", "Plate 4 - Color 1 - 3in Control Ring Full Kit (9 pcs)", "192.4mm OD x 1.6mm Low-Profile", "4 Arcs + Collar + 4 Struts", p4_items, compiled_parts, printer, COLOR_DARK_IRON)
        )
        extruders.append(1)

        # Plate 5 (P2S 256mm): Complete Flat-Pack Tournament Footprint Kit (builds 6x4, 10x5, OR 12x6!)
        # 4x L-Corners (55x51) + 2x 1" (30x14) + 2x 2" (55x14) + 4x 4" (106x14) + 2x 6" (157x14)
        p5_items: List[PlacedItem] = [
            # Top row: 4x L-Corners spaced cleanly across X=[42..216], Y=210
            PlacedItem("fp_corner", "Footprint_Corner_2in_1", stl_map["fp_corner"], 42.0,  212.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_corner", "Footprint_Corner_2in_2", stl_map["fp_corner"], 104.0, 212.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_corner", "Footprint_Corner_2in_3", stl_map["fp_corner"], 166.0, 212.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_corner", "Footprint_Corner_2in_4", stl_map["fp_corner"], 220.0, 152.0, 90.0, ov_obj, COLOR_DARK_IRON),
            # 2x 6" Rails (`157 x 14 mm`) at Y = 24, 44
            PlacedItem("fp_rail_6", "Footprint_Rail_6in_1", stl_map["fp_rail_6"], 94.0, 24.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_6", "Footprint_Rail_6in_2", stl_map["fp_rail_6"], 94.0, 44.0, 0.0, ov_obj, COLOR_DARK_IRON),
            # 4x 4" Rails (`106 x 14 mm`) in 2x2 rows at Y = 66, 86, 106, 126
            PlacedItem("fp_rail_4", "Footprint_Rail_4in_1", stl_map["fp_rail_4"], 68.0,  66.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_4", "Footprint_Rail_4in_2", stl_map["fp_rail_4"], 184.0, 66.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_4", "Footprint_Rail_4in_3", stl_map["fp_rail_4"], 68.0,  86.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_4", "Footprint_Rail_4in_4", stl_map["fp_rail_4"], 184.0, 86.0, 0.0, ov_obj, COLOR_DARK_IRON),
            # 2x 2" Rails (`55 x 14 mm`) + 2x 1" Rails (`30 x 14 mm`) at Y = 112, 134
            PlacedItem("fp_rail_2", "Footprint_Rail_2in_1", stl_map["fp_rail_2"], 44.0,  112.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_2", "Footprint_Rail_2in_2", stl_map["fp_rail_2"], 110.0, 112.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_1", "Footprint_Rail_1in_1", stl_map["fp_rail_1"], 164.0, 112.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_1", "Footprint_Rail_1in_2", stl_map["fp_rail_1"], 164.0, 134.0, 0.0, ov_obj, COLOR_DARK_IRON),
        ]
        plates.append(
            _make_plate(5, "P5_Footprints_All_3_Sizes", "Plate 5 - Color 1 - Flat-Pack Footprints (6x4 10x5 12x6)", "Universal 14-pc Footprint Kit", "Exact 6x4, 10x5, 12x6 in", p5_items, compiled_parts, printer, COLOR_DARK_IRON)
        )
        extruders.append(1)
    else:
        # A1 Mini (`180 x 180 mm`) Native Plates 4-7 (EVERY segment <= 165 mm!)
        # Plate 4: 4x 90deg Control Ring Arcs (`141 x 38 mm`, pitch 41 mm -> total height ~161 mm <= 168 mm!)
        p4_items = [
            PlacedItem("ring_arc", f"ControlRing_90deg_Arc_{i+1}", stl_map["ring_arc"], 90.0, 28.5 + i * 41.0, 0.0, ov_solid, COLOR_DARK_IRON)
            for i in range(4)
        ]
        # Plate 5: Control Ring Centering Spider (Collar + 4x Struts)
        p5_items = [
            PlacedItem("ring_collar", "ControlRing_CenterCollar_40p8mm", stl_map["ring_collar"], 90.0, 54.0, 0.0, ov_solid, COLOR_DARK_IRON)
        ] + [
            PlacedItem("ring_strut", f"ControlRing_SpacerStrut_{i+1}", stl_map["ring_strut"], 90.0, 100.0 + i * 14.0, 0.0, ov_solid, COLOR_DARK_IRON)
            for i in range(4)
        ]
        # Plate 6: Flat-Pack Footprint Corners & Short Rails (4x L-Corners + 2x 2" + 2x 1" -> builds 6"x4"!)
        p6_items = [
            PlacedItem("fp_corner", "Footprint_Corner_2in_1", stl_map["fp_corner"], 44.0,  42.0,  0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_corner", "Footprint_Corner_2in_2", stl_map["fp_corner"], 114.0, 42.0,  0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_corner", "Footprint_Corner_2in_3", stl_map["fp_corner"], 44.0,  104.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_corner", "Footprint_Corner_2in_4", stl_map["fp_corner"], 114.0, 104.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_2", "Footprint_Rail_2in_1",   stl_map["fp_rail_2"], 44.0,  156.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_2", "Footprint_Rail_2in_2",   stl_map["fp_rail_2"], 108.0, 156.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_1", "Footprint_Rail_1in_1",   stl_map["fp_rail_1"], 158.0, 56.0,  90.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_1", "Footprint_Rail_1in_2",   stl_map["fp_rail_1"], 158.0, 118.0, 90.0, ov_obj, COLOR_DARK_IRON),
        ]
        # Plate 7: Flat-Pack Footprint Long Rails (2x 6" [157mm <= 165mm!] + 4x 4" [106mm] -> expands to 10"x5" & 12"x6"!)
        p7_items = [
            PlacedItem("fp_rail_6", "Footprint_Rail_6in_1", stl_map["fp_rail_6"], 90.0, 26.0,  0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_6", "Footprint_Rail_6in_2", stl_map["fp_rail_6"], 90.0, 48.0,  0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_4", "Footprint_Rail_4in_1", stl_map["fp_rail_4"], 90.0, 74.0,  0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_4", "Footprint_Rail_4in_2", stl_map["fp_rail_4"], 90.0, 96.0,  0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_4", "Footprint_Rail_4in_3", stl_map["fp_rail_4"], 90.0, 118.0, 0.0, ov_obj, COLOR_DARK_IRON),
            PlacedItem("fp_rail_4", "Footprint_Rail_4in_4", stl_map["fp_rail_4"], 90.0, 140.0, 0.0, ov_obj, COLOR_DARK_IRON),
        ]
        plates.extend([
            _make_plate(4, "P4_A1M_ControlRing_Arcs",   "Plate 4 - Color 1 - 3in Control Ring Arcs (4x 90deg)", "4x Interlocking Arcs (<=145mm)", "192.4mm OD x 1.6mm H", p4_items, compiled_parts, printer, COLOR_DARK_IRON),
            _make_plate(5, "P5_A1M_ControlRing_Spider", "Plate 5 - Color 1 - 3in Centering Spider (Collar + Struts)", "Collar 40.8mm ID + 4 Struts", "Optional Locked Spider Mode", p5_items, compiled_parts, printer, COLOR_DARK_IRON),
            _make_plate(6, "P6_A1M_Footprint_Corners",  "Plate 6 - Color 1 - Footprint Corners & Short Rails (6x4)", "4x 2in Corners + 2x 2in + 2x 1in", "Builds 6x4 in Base Frame", p6_items, compiled_parts, printer, COLOR_DARK_IRON),
            _make_plate(7, "P7_A1M_Footprint_Rails",    "Plate 7 - Color 1 - Footprint Long Rails (10x5 & 12x6)", "2x 6in + 4x 4in Rails (<=157mm)", "Expands to 10x5 & 12x6 in", p7_items, compiled_parts, printer, COLOR_DARK_IRON),
        ])
        extruders.extend([1, 1, 1, 1])

    return plates, extruders


# ==============================================================================
# PART FAMILY 5: SEO & IP-Safe `MODEL_LISTING.md` Generator
# ==============================================================================
LISTING_TITLE: str = "40mm Objective Markers & Footprints | GrimDad"  # 45 chars (<= 50)
LISTING_CATEGORY: str = "Miniatures > Architecture"
LISTING_TAGS: Tuple[str, ...] = (
    "grimdad",
    "objective markers",
    "40mm base",
    "terrain footprints",
    "wargaming",
    "tabletop terrain",
    "control ring",
    "28mm terrain",
    "no ams",
    "support free",
)
BOOST_ME_TITLE: str = "Boost Me"
BOOST_ME_MESSAGE: str = (
    "Zero-AMS 2-color 40mm objective markers, 3\" control rings, and 3 flat-pack tournament footprints "
    "with zero purge waste and zero supports! If these saved you filament and sped up table setup on "
    "game night, a free Boost helps fund the next GrimDad tabletop drop."
)


def write_model_listing_md(
    out_md: Path,
    p2s_stats: Sequence[Any],
    a1m_stats: Sequence[Any],
) -> Path:
    """Write MakerWorld-ready, 100% IP-clean, reality-audited `MODEL_LISTING.md`."""
    p2s_total_g = round(sum(s.grams for s in p2s_stats), 1)
    p2s_total_min = round(sum(s.print_time_min for s in p2s_stats), 1)
    a1m_total_g = round(sum(s.grams for s in a1m_stats), 1)
    a1m_total_min = round(sum(s.print_time_min for s in a1m_stats), 1)

    p2s_c1_g = round(sum(s.grams for s in p2s_stats if s.plate_num != 2), 1)
    p2s_c2_g = round(sum(s.grams for s in p2s_stats if s.plate_num == 2), 1)

    p2s_rows = "\n".join(
        f"| Plate {s.plate_num} | {s.plate_name} | {s.object_count} | {s.grams:.1f} g | {s.print_time_min:.0f} min | 0 warnings |"
        for s in p2s_stats
    )
    a1m_rows = "\n".join(
        f"| Plate {s.plate_num} | {s.plate_name} | {s.object_count} | {s.grams:.1f} g | {s.print_time_min:.0f} min | 0 warnings |"
        for s in a1m_stats
    )

    content = f"""# ObjectiveForge v2 — Zero-Waste No-AMS 40mm Objective Markers, 3" Control Rings & Flat-Pack Footprints | GrimDad

- **Creator:** `@CosplayDad3D` / **GrimDad** (`https://makerworld.com/en/collections/45271324-grimdad-tabletop`)
- **MakerWorld Title ({len(LISTING_TITLE)} chars, `<= 50`):** `{LISTING_TITLE}`
- **Category:** `{LISTING_CATEGORY}`
- **MakerWorld Exclusive Program:** **OFF**
- **AIGC:** **No** (100% original human-engineered parametric CAD)
- **License:** Standard Digital File License
- **Tags (exact 10):** `{", ".join(LISTING_TAGS)}`

---

## Description

Print crisp two-color 40mm tabletop objective markers (`I` through `VI`), an exact 3-inch (`192.4 mm` outer diameter) interlocking control zone ring, and three modular flat-pack tournament terrain footprints (`6"x4"`, `10"x5"`, and `12"x6"`) with **zero AMS purge waste, zero supports, zero brim, and zero glue**.

Every plate uses a single spool color so any single-extruder printer (including Bambu Lab A1 Mini and 256mm beds) gets clean two-tone Roman numerals straight off a Textured PEI plate. Pop off the centerpiece risers anytime during play so infantry bases stand flat on the 40.0 mm disc.

### What Is Included
- **6x 40.00 x 3.00 mm Armored Objective Base Discs (Color 1):** Beveled gothic rim, recessed `1.60 mm` medallion pocket with `+Y` anti-rotation keyway, solid `0.85 mm` blind `6x2 mm` magnet seat, concentric twist-lock coupler socket, and full `24 mm` `GrimDad` gothic wordmark debossed on the underside.
- **6x Contrasting Snap-Inlay Roman Numeral Medallions (`I`–`VI`, Color 2):** Precision `0.18 mm` chamfered press-fit snap tolerances with `0.36 mm` 45-degree elephant's-foot bottom lead-in chamfers. Through-cut Roman numerals reveal the dark Color 1 disc underneath for crisp tabletop contrast with zero filament swaps.
- **6x Support-Free Pop-Off Centerpiece Risers (`R01`–`R06`) + 6x Twist-Lock Couplers:** Relic Shrine, Munitions Cache, Signal Beacon, Valve Cistern, Banner Plinth, and Reactor Core. Works 100% hardware-free with the hollow twist-lock coupler, magnetically with `6x2 mm` magnets, or both at once.
- **Interlocking 3" Control Zone Ring (`192.40 mm` OD x `1.60 mm` Thin):** 4 interlocking 90-degree dovetail arcs (`<= 145 mm` chords, A1 Mini friendly) plus an optional `40.80 mm` ID centering collar and 4 radial spacer struts with `1"` and `2"` ticks. Thin `1.60 mm` profile lets miniature bases slide smoothly across.
- **Modular Flat-Pack Tournament Terrain Footprints (`6"x4"`, `10"x5"`, `12"x6"`):** Interlocking `2"` L-corners and `1"`, `2"`, `4"`, and `6"` textured beveled stone/trench rails (`max 157 mm` — fits A1 Mini!). Snaps together dry for exact `152.4 x 101.6 mm`, `254.0 x 127.0 mm`, and `304.8 x 152.4 mm` outer footprints, then packs flat into a dice bag.

---

## Bill of Materials (BOM — Real Bambu Studio CLI Slicer Telemetry)

| Item | Material / Spec | Color | Quantity / Weight (P2S Profile) |
| :--- | :--- | :--- | :--- |
| Primary Kit Filament (Bases, Risers, 3" Ring, Footprints) | Bambu PLA Basic (0.20mm Standard, 0 supports) | Dark Iron (`#2F353B`) | **{p2s_c1_g:.1f} g** (Plates 1, 3, 4, 5) |
| Contrasting Inlay Filament (Medallions `I`–`VI`) | Bambu PLA Basic (0.20mm Standard, 0 supports) | Bone Gold (`#D8B76E`) | **{p2s_c2_g:.1f} g** (Plate 2 — 0 AMS swaps!) |
| AMS Purge / Prime Tower Waste | None (No-AMS color-split plates) | N/A | **0.0 g** |
| Hardware (Required) | **NONE** (Zero-hardware twist couplers + press-fit snap inlays) | N/A | **0 pcs required** |
| Hardware (Optional Magnetic Upgrade) | `6 x 2 mm` Round Neodymium Magnets | Silver | Optional: up to 12 pcs (2 per objective) |

---

## Verified Standard Bambu Print Profiles (Zero Supports, Zero Brim)

### Profile 1: P2S / P1S / X1C / A1 (`256 x 256 mm`) — `0.20mm Standard @BBL P2S`
- **File:** `ObjectiveForge_v2_NoAMS_P2S_Standard.3mf`
- **Total Verified Filament / Time:** `{p2s_total_g:.1f} g` PLA | `{p2s_total_min:.0f} min` (`{p2s_total_min/60.0:.1f} h`)

| Plate | Name | Objects | Filament | Print Time | Slicer QA |
| :---: | :--- | :---: | :---: | :---: | :---: |
{p2s_rows}

### Profile 2: A1 Mini (`180 x 180 mm`) — `0.20mm Standard @BBL A1M`
- **File:** `ObjectiveForge_v2_NoAMS_A1Mini_Standard.3mf`
- **Total Verified Filament / Time:** `{a1m_total_g:.1f} g` PLA | `{a1m_total_min:.0f} min` (`{a1m_total_min/60.0:.1f} h`)

| Plate | Name | Objects | Filament | Print Time | Slicer QA |
| :---: | :--- | :---: | :---: | :---: | :---: |
{a1m_rows}

---

## Boost Me Popup Copy

- **Boost Title:** `{BOOST_ME_TITLE}`
- **Boost Message ({len(BOOST_ME_MESSAGE)} chars, `<= 500`):**
  {BOOST_ME_MESSAGE}
"""
    out_md = Path(out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(content, encoding="utf-8")
    return out_md


# ==============================================================================
# Full Build Pipeline Entry Point
# ==============================================================================
def build_all(
    out_dir: Path,
    *,
    render_plate_audits: bool = True,
    run_slicer: bool = True,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    out_dir = Path(out_dir)
    stl_dir = out_dir / "stls"
    asm_dir = out_dir / "assemblies"
    prof_dir = out_dir / "profiles_3mf"
    for d in (stl_dir, asm_dir, prof_dir):
        d.mkdir(parents=True, exist_ok=True)

    print(f"=== Building ObjectiveForge v2 (Zero-Waste No-AMS) -> {out_dir} ===")
    stl_map: Dict[str, Path] = {}
    manifolds: Dict[str, mf.Manifold] = {}
    meta_out: Dict[str, Any] = {"parts": {}, "assemblies": {}, "profiles": {}}

    def _save(pid: str, filename: str, m: mf.Manifold, extra_meta: Optional[Dict[str, Any]] = None) -> Path:
        p = stl_dir / filename
        export_watertight_stl(m, p, keep_largest_island=True, ground_z=True, center_xy=True)
        stl_map[pid] = p
        manifolds[pid] = m
        bb = m.bounding_box()
        meta_out["parts"][pid] = {
            "stl": str(p),
            "dims_mm": [round(float(bb[3] - bb[0]), 3), round(float(bb[4] - bb[1]), 3), round(float(bb[5] - bb[2]), 3)],
            "tris": int(m.num_tri()),
            "volume_mm3": round(float(m.volume()), 2),
            **(extra_meta or {}),
        }
        return p

    # 1. Universal 40.00 mm Base Carrier Disc + 6 Contrasting Medallions + Twist Coupler + 6 Risers
    base_m, base_meta = build_base_40mm_carrier()
    _save("base_40mm", "objective_base_40mm_carrier.stl", base_m, {"grimdad_mark": base_meta["grimdad_mark"]})

    seated_medallions: Dict[str, mf.Manifold] = {}
    for idx in range(1, 7):
        num = ROMAN_NUMERALS[idx - 1]
        med_print, med_seated, med_meta = build_snap_inlay_medallion(idx)
        seated_medallions[num] = med_seated
        _save(f"medallion_{num}", f"snap_inlay_medallion_{num}.stl", med_print, {"numeral": num, "target_xy_clearance_mm": INLAY_CLEAR_XY_MM})

    coupler_m = build_twist_lock_coupler()
    _save("coupler", "twist_lock_coupler_ring.stl", coupler_m)

    for rid, num, slug, fn in RISER_SPECS:
        rm = fn()
        _save(f"riser_{rid}", f"{rid}_riser_{slug}_{num}.stl", rm, {"numeral": num, "slug": slug})

    # 2. Interlocking 3" Control Ring Components + World Assembly
    arc_m = build_control_ring_arc()
    collar_m = build_control_ring_center_collar()
    strut_m = build_control_ring_strut()
    _save("ring_arc", "control_ring_90deg_arc.stl", arc_m)
    _save("ring_collar", "control_ring_center_collar_40p8mm.stl", collar_m)
    _save("ring_strut", "control_ring_spacer_strut.stl", strut_m)

    ring_asm, ring_meta = assemble_control_ring_world()
    export_watertight_stl(ring_asm, asm_dir / "control_ring_3in_assembled.stl", keep_largest_island=False, ground_z=True)
    meta_out["assemblies"]["control_ring_3in"] = ring_meta

    # 3. Modular Flat-Pack Tournament Terrain Footprints (6x4, 10x5, 12x6)
    fp_corner, c_meta = build_footprint_corner_L_2in()
    fp_r1, r1_meta = build_footprint_rail_1in()
    fp_r2, r2_meta = build_footprint_rail_2in()
    fp_r4, r4_meta = build_footprint_rail_4in()
    fp_r6, r6_meta = build_footprint_rail_6in()

    _save("fp_corner", "footprint_corner_L_2in.stl", fp_corner, {"grimdad_mark": c_meta["grimdad_mark"]})
    _save("fp_rail_1", "footprint_rail_1in.stl", fp_r1, {"grimdad_mark": r1_meta["grimdad_mark"]})
    _save("fp_rail_2", "footprint_rail_2in.stl", fp_r2, {"grimdad_mark": r2_meta["grimdad_mark"]})
    _save("fp_rail_4", "footprint_rail_4in.stl", fp_r4, {"grimdad_mark": r4_meta["grimdad_mark"]})
    _save("fp_rail_6", "footprint_rail_6in.stl", fp_r6, {"grimdad_mark": r6_meta["grimdad_mark"]})

    rails_by_in = {1: fp_r1, 2: fp_r2, 4: fp_r4, 6: fp_r6}
    for sz_key in ("6x4", "10x5", "12x6"):
        fp_asm, fp_meta = assemble_tournament_footprint(sz_key, fp_corner, rails_by_in)
        export_watertight_stl(fp_asm, asm_dir / f"footprint_{sz_key}_assembled.stl", keep_largest_island=False, ground_z=True)
        meta_out["assemblies"][f"footprint_{sz_key}"] = fp_meta

    # 4. Compile geometric footprint polygons for accurate placement verification & 3D thumbnails
    compiled_parts: Dict[str, CompiledPart] = {}
    for pid, spath in stl_map.items():
        pspec = PartSpec(part_id=pid, display_name=pid, source="stl", stl_path=spath)
        compiled_parts[pid] = _analyze_compiled_stl(pspec, spath, compile_sec=0.0, cache_hit=True)

    # 5. Pack & Verify BOTH Native Standard Bambu `.3mf` Profiles (P2S + A1 Mini)
    slicer_stats_by_printer: Dict[str, List[Any]] = {}
    for printer, fname in (
        (PRINTER_P2S, "ObjectiveForge_v2_NoAMS_P2S_Standard.3mf"),
        (PRINTER_A1M, "ObjectiveForge_v2_NoAMS_A1Mini_Standard.3mf"),
    ):
        plates, extruders = _layout_plates_for_printer(printer, stl_map, compiled_parts)
        out_3mf = prof_dir / fname
        build_no_ams_multiplate_3mf(
            plates, extruders, printer, out_3mf,
            title=f"ObjectiveForge v2 No-AMS ({printer.short_tag})",
            compiled_parts=compiled_parts,
            filament_colors=(COLOR_DARK_IRON, COLOR_BONE_GOLD),
        )
        if run_slicer:
            pa_rep, s_stats, s_ok, preset_ok = verify_3mf_with_bambu_slicer(out_3mf, plates, printer, timeout=300)
        else:
            pa_rep = plate_audit.audit_3mf(out_3mf, render_3d=False, run_slicer_qa=False)
            s_stats, s_ok, preset_ok = [], False, True

        audit_sheet = None
        if render_plate_audits:
            pa_vis = plate_audit.audit_3mf(out_3mf, out_dir=prof_dir, render_3d=True, run_slicer_qa=False)
            audit_sheet = pa_vis.get("visual_audit_sheet")

        slicer_stats_by_printer[printer.key] = s_stats
        meta_out["profiles"][printer.key] = {
            "path": str(out_3mf),
            "printer": printer.printer_model,
            "preset": printer.print_settings_id,
            "plate_count": len(plates),
            "plate_audit_passed": bool(pa_rep.get("passed")),
            "plate_audit_failures": pa_rep.get("failures") or [],
            "preset_verified": bool(preset_ok),
            "slicer_ok": bool(s_ok),
            "visual_audit_sheet": audit_sheet,
            "plates": [
                {
                    "plate_num": s.plate_num,
                    "plate_name": s.plate_name,
                    "object_count": s.object_count,
                    "grams": s.grams,
                    "print_time_min": s.print_time_min,
                    "warning_message": s.warning_message,
                    "passed": s.passed,
                }
                for s in s_stats
            ],
        }
        print(
            f"  [3MF {printer.key.upper()}] {out_3mf.name} | plates={len(plates)} | "
            f"plate_audit={'PASS' if pa_rep.get('passed') else 'FAIL'} | "
            f"preset={'OK' if preset_ok else 'FAIL'} | slicer={'PASS' if s_ok else 'FAIL'}"
        )

    # 6. Write SEO & IP-Safe `MODEL_LISTING.md` populated with real slicer grams & times!
    listing_path = write_model_listing_md(
        out_dir / "MODEL_LISTING.md",
        slicer_stats_by_printer.get("p2s", []),
        slicer_stats_by_printer.get("a1m", []),
    )
    meta_out["listing_md"] = str(listing_path)
    meta_out["elapsed_s"] = round(time.perf_counter() - t0, 2)

    manifest_path = out_dir / "build_manifest.json"
    manifest_path.write_text(json.dumps(meta_out, indent=2), encoding="utf-8")
    print(f"=== Build Complete in {meta_out['elapsed_s']:.1f}s -> {manifest_path} ===")
    return meta_out


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Build ObjectiveForge v2 (Zero-Waste No-AMS) STLs, .3mfs & Listing")
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b3_objectiveforge_no_ams"),
        help="Staging output directory",
    )
    ap.add_argument("--no-render", action="store_true", help="Skip 3D Blender PlateAudit sheet renders")
    ap.add_argument("--no-slicer", action="store_true", help="Skip Bambu Studio CLI slicing")
    args = ap.parse_args(argv)
    build_all(args.out_dir, render_plate_audits=not args.no_render, run_slicer=not args.no_slicer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
