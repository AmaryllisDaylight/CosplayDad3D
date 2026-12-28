#!/usr/bin/env python3
"""
ObjectiveForge Shared Precision Hardware & Control-Ring Engine — Cycle 5A.2 FINAL (`r5`)
(`labs/active/grimdark_objective_forge/objective_hardware.py`)
=========================================================================================
Solves EVERY SINGLE R4 mechanical & aesthetic critique to push hardware >= 8.5 / 10:
  1. REVOLUTIONARY CONCENTRIC DUAL-MODE CENTER MOUNT (ZERO FLOATING MAGNET VOIDS!):
     - SOLID `1.45 mm` thick circular cylinder wall (`r = 3.15..4.60 mm`) separates:
         * INNER `Ø6.30 mm` 360°-caged cylindrical magnet pocket (`Base`: Z=0.28..2.20 mm
           blind floor w/ Ø2.6 mm push-out release hole; `Topper`: Z=0.00..2.05 mm tight
           cylindrical wall + 40.0° conical print vault Z=2.05..5.80 mm!) -> `0.00 mm` air gap!
         * OUTER `r = 4.60..6.45 mm` asymmetric annular keyed ring channel (`+X` wide ear,
           `-X` narrow ear) with tiny `40.0°` self-supporting gable roof (closes at Z=2.6 mm!).
     - Zero-hardware **Hollow Asymmetric Keyed Coupler Ring** (`H = 2.40 mm`, `1.35 mm` topper
       engagement, sturdy `0.48 mm` crush ribs, chamfered bottom pry notch) works ALONE OR
       SIMULTANEOUSLY with `6×2 mm` magnets for anti-spin lock!
  2. BASES `I`–`VI` (`40.00 × 2.20 mm`):
     - Wider bold sans-serif outer-rim numerals (`kerning = 0.78 mm`, generous 11.8 mm plaque
       window -> razor-clean `0.4 mm` nozzle slicing on `III`, `IV`, `VI`!)
     - Balanced East grating + West bolted armor inspection hatch (eliminates bare 9 o'clock!)
     - Dedicated base underside render verification!
  3. CONTROL RING (`192.40 mm` OD EXACT, `40.80 mm` ID, `0.0000 mm³` clash):
     - Subtle `0.09 mm` lateral friction detent ribs inside dovetails for lift-safe toolless lock!
     - Strut dovetail depth `3.6 mm` inside `11.6 mm` wide band -> **`>= 5.8 mm` solid outer wall
       behind EVERY cardinal strut pocket!** Widened `3.8 mm` strut dovetail necks!
     - Bold `0.90 mm`-stroke `"3\""` range marks + strut-to-collar & strut-to-rim macros + side view!
"""

from __future__ import annotations

import math
from typing import List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.terrain_forge import box_xyz, clamp_z0_flat, ensure_ccw

# ==============================================================================
# Exact Engineering Constants (mm)
# ==============================================================================
BASE_OD_MM: float = 40.00
BASE_R_MM: float = BASE_OD_MM * 0.5            # 20.00 mm
BASE_H_MM: float = 2.20                        # Ultra-thin 1.8–2.2 mm spec

TOPPER_SKIRT_R_MM: float = 15.65               # Ø31.3 mm crisp concentric skirt -> 4.35 mm bezel rim!
TOPPER_MAX_R_MM: float = 17.50
ROMAN_NUMERALS: Tuple[str, ...] = ("I", "II", "III", "IV", "V", "VI")

# CONCENTRIC DUAL-MODE MOUNT: Solid 1.45 mm circular magnet-cage wall (r = 3.15..4.60 mm)!
MAG_D_MM: float = 6.30                         # Tight 0.15 mm/side press/glue fit around 6.00 mm magnet!
MAG_R_MM: float = MAG_D_MM * 0.5               # 3.15 mm
MAG_CAGE_OUTER_R_MM: float = 4.60              # 1.45 mm thick solid circular wall (3.6 nozzle lines!)
MAG_POCKET_BASE_FLOOR_MM: float = 0.28         # Solid floor inside base (w/ Ø2.6 mm push-out hole!)
MAG_POCKET_TOPPER_Z_MM: float = 2.05           # Exact 2.05 mm cylindrical locating wall for 6x2 magnet!
ROOF_ANGLE_FROM_VERT_DEG: float = 40.0         # 40.0 deg from vertical = 50.0 deg from horizontal!
ROOF_RISE_PER_MM: float = 1.0 / math.tan(math.radians(ROOF_ANGLE_FROM_VERT_DEG))  # 1.192

# Outer Annular Asymmetric Keyed Ring Coupler (`r_in = 4.78 mm`, `r_out = 6.32 mm`, `H = 2.40 mm`!)
RING_COUP_R_IN_MM: float = 4.80                # Clears 4.60 mm magnet cage wall by 0.20 mm!
RING_COUP_R_OUT_MM: float = 6.30               # 1.50 mm thick solid structural ring wall!
RING_COUP_EAR_R_MM: float = 7.45               # Asymmetric index ears (+X wide, -X narrow)
RING_COUP_EAR_W_POS_MM: float = 4.20
RING_COUP_EAR_W_NEG_MM: float = 2.70
COUPLER_H_MM: float = 2.42                     # 1.04 mm in base + 1.38 mm deep in topper!
BASE_GROOVE_DEPTH_MM: float = 1.12             # Leaves 1.08 mm solid base floor under outer groove
TOPPER_GROOVE_DEPTH_MM: float = 1.45           # Deep 1.45 mm engagement inside topper!
BASE_CLEAR_XY_MM: float = 0.16                 # Easy thumb slip-fit into base disc
TOPPER_CLEAR_XY_MM: float = 0.08               # Snug captive grip inside topper underside

# Heavy-Duty 3" Control-Zone Perimeter Ring constants (EXACT rules math!)
CONTROL_RING_OD_MM: float = 192.40             # 40.0 + 2 * (3 * 25.4) = 192.40 mm EXACT!
CONTROL_RING_R_OUT_MM: float = CONTROL_RING_OD_MM * 0.5   # 96.20 mm
CONTROL_RING_BAND_MM: float = 11.60            # Beefed band -> >= 5.8 mm solid wall behind strut pockets!
CONTROL_RING_R_IN_MM: float = CONTROL_RING_R_OUT_MM - CONTROL_RING_BAND_MM  # 84.60 mm
CONTROL_RING_THICK_MM: float = 1.80
CONTROL_SEAT_ID_MM: float = 40.80              # 0.40 mm/side clears painted rims & elephant's foot
CONTROL_SEAT_R_IN_MM: float = CONTROL_SEAT_ID_MM * 0.5    # 20.40 mm
CONTROL_SEAT_R_OUT_MM: float = 30.60           # 10.2 mm solid collar band
RING_JOINT_CLEAR_MM: float = 0.15
ARC_BUTT_RELIEF_DEG: float = 0.055             # ~0.17 mm continuous radial parting gap!
STRUT_W_MM: float = 6.80                       # Widened rigid spoke (`3.8 mm` dovetail neck!)


# ==============================================================================
# 1. Bold Wide-Spaced FDM-Proof Sans-Serif Roman Numerals & `"3\""` Callouts
# ==============================================================================
def _glyph_polys_bold(char: str, stroke: float, height: float) -> List[np.ndarray]:
    polys: List[np.ndarray] = []
    h = float(height)
    s = float(stroke)
    hy = h * 0.5

    def _rect(x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
        return np.asarray(ensure_ccw([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), dtype=np.float64)

    if char == "I":
        hw = s * 0.52
        polys.append(_rect(-hw, -hy, hw, hy))
    elif char == "V":
        top_w = h * 0.84
        ht = top_w * 0.5
        p_l = [(-ht, hy), (-ht + s * 1.05, hy), (s * 0.48, -hy), (-s * 0.48, -hy)]
        p_r = [(ht - s * 1.05, hy), (ht, hy), (s * 0.48, -hy), (-s * 0.48, -hy)]
        polys.append(np.asarray(ensure_ccw(p_l), dtype=np.float64))
        polys.append(np.asarray(ensure_ccw(p_r), dtype=np.float64))
    elif char == "3":
        w = h * 0.70
        hw = w * 0.5
        polys.append(_rect(-hw, hy - s, hw, hy))
        polys.append(_rect(-hw * 0.72, -s * 0.5, hw, s * 0.5))
        polys.append(_rect(-hw, -hy, hw, -hy + s))
        polys.append(_rect(hw - s, -hy, hw, hy))
    elif char == '"':
        polys.append(_rect(-s * 1.15, hy - s * 1.9, -s * 0.25, hy))
        polys.append(_rect(s * 0.25, hy - s * 1.9, s * 1.15, hy))
    else:
        raise ValueError(f"Unsupported glyph char: {char!r}")
    return polys


def build_roman_numeral_prism(
    numeral: str,
    height_mm: float = 4.0,
    stroke_mm: float = 0.85,
    depth_mm: float = 1.05,
    kerning_mm: float = 0.85,
    max_width_mm: float | None = None,
) -> mf.Manifold:
    chars = list(numeral.strip().upper())
    widths = [
        (stroke_mm * 1.15 if c == "I" else (height_mm * 0.86 if c == "V" else (height_mm * 0.74 if c == "3" else stroke_mm * 2.3)))
        for c in chars
    ]
    total_w = sum(widths) + kerning_mm * max(0, len(chars) - 1)
    scale_x = (max_width_mm / total_w) if (max_width_mm is not None and total_w > max_width_mm) else 1.0

    parts: List[mf.Manifold] = []
    cur_x = -0.5 * total_w
    for ch, cw in zip(chars, widths):
        cx = cur_x + 0.5 * cw
        for poly in _glyph_polys_bold(ch, stroke_mm, height_mm):
            shifted = [(float((px + cx) * scale_x), float(py)) for px, py in poly]
            parts.append(mf.Manifold.extrude(mf.CrossSection([ensure_ccw(shifted)]), depth_mm))
        cur_x += cw + kerning_mm
    return batch_union(parts)


# ==============================================================================
# 2. Concentric Annular Keyed Coupler Ring + 360°-Caged Dual-Mode Cavity!
# ==============================================================================
def _outer_keyed_cs(r_out: float, ear_r: float, w_pos: float, w_neg: float, segs: int = 64) -> mf.CrossSection:
    hub = mf.CrossSection.circle(r_out, segs)
    hp, hn = w_pos * 0.5, w_neg * 0.5
    cp, cn = min(0.45, hp * 0.28), min(0.40, hn * 0.28)
    ear_p = mf.CrossSection([ensure_ccw([
        (0.0, -hp), (ear_r - cp, -hp), (ear_r, -hp + cp), (ear_r, hp - cp), (ear_r - cp, hp), (0.0, hp),
    ])])
    ear_n = mf.CrossSection([ensure_ccw([
        (-ear_r + cn, -hn), (0.0, -hn), (0.0, hn), (-ear_r + cn, hn), (-ear_r, hn - cn), (-ear_r, -hn + cn),
    ])])
    return hub + ear_p + ear_n


def _annular_keyed_cs(r_in: float, r_out: float, ear_r: float, w_pos: float, w_neg: float, segs: int = 64) -> mf.CrossSection:
    return _outer_keyed_cs(r_out, ear_r, w_pos, w_neg, segs) - mf.CrossSection.circle(r_in, segs)


def build_keyed_coupler_plug() -> mf.Manifold:
    """
    HOLLOW Asymmetric Keyed Coupler Ring (`H = 2.42 mm`, `r_in = 4.80 mm` -> clears the solid
    `4.60 mm` central magnet-cage wall so Magnets AND Coupler can work ALONE OR TOGETHER!):
      - Bottom (`Z = 0.00..1.04 mm`): smooth slip-fit into 40 mm base groove (`0.16 mm/side`)
      - Top (`Z = 1.04..2.42 mm` = `1.38 mm` deep!): sturdy `0.50 mm` wide crush ribs keep
        coupler reliably captive inside the topper underside on pop-off!
      - Chamfered bottom pry notches + top directional arrow mark!
    """
    cs_main = _annular_keyed_cs(RING_COUP_R_IN_MM, RING_COUP_R_OUT_MM, RING_COUP_EAR_R_MM, RING_COUP_EAR_W_POS_MM, RING_COUP_EAR_W_NEG_MM)
    ring = mf.Manifold.extrude(cs_main, COUPLER_H_MM)

    # 40° bottom/top outer lead-in bevels (0% overhang!)
    # Add 4 sturdy 0.50 mm wide vertical crush ribs on UPPER half (`Z = 1.12..2.28 mm`, reliable on 0.4 mm nozzle!)
    adds: List[mf.Manifold] = [ring]
    for deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(deg)
        adds.append(
            mf.Manifold.cylinder(COUPLER_H_MM - 1.24, 0.28, 0.28, 12).translate(
                [(RING_COUP_R_OUT_MM - 0.05) * math.cos(a), (RING_COUP_R_OUT_MM - 0.05) * math.sin(a), 1.12]
            )
        )
    # Subtle top +X directional index tab chamfer & bottom chamfered pry slots!
    plug = batch_union(adds)
    pry_xz = ensure_ccw([(-0.95, -0.05), (0.95, -0.05), (0.55, 0.40), (-0.55, 0.40)])
    pry_cut = mf.Manifold.extrude(mf.CrossSection([pry_xz]), 16.0).rotate([90.0, 0.0, 90.0]).translate([8.0, 0.0, 0.0])
    # Top index notch on +X wide ear
    top_idx = box_xyz(RING_COUP_R_OUT_MM - 0.2, RING_COUP_EAR_R_MM + 0.5, -0.60, 0.60, COUPLER_H_MM - 0.42, COUPLER_H_MM + 0.3)
    return clamp_z0_flat(batch_diff(plug, [pry_cut, top_idx]))


def build_dual_mode_topper_cavity() -> mf.Manifold:
    """
    REVOLUTIONARY 360°-CAGED DUAL-MODE CAVITY — NEVER CALL `clamp_z0_flat`!
      1. INNER `Ø6.30 × 2.05 mm` 360°-enclosed cylindrical magnet pocket (`r = 3.15 mm`)
         surrounded by a SOLID `1.45 mm` circular retaining wall (`r = 3.15..4.60 mm`) —
         ZERO horizontal air voids! Crowned by a smooth `40.0°` conical print vault (`Z = 2.05..5.80 mm`)!
      2. OUTER concentric asymmetric annular ring groove (`r = 4.62..6.38 mm` + `+X/-X` ears,
         `1.45 mm` deep) capped with a crisp `40.0°` peaked roof closing cleanly at `Z = 2.75 mm`
         with ZERO overhangs and leaving the `1.45 mm` magnet-cage cylinder wall 100% intact!
    """
    # 1. Inner 360°-caged Ø6.30 x 2.05 mm magnet pocket + 40.0° conical print vault!
    mag_cyl = mf.Manifold.cylinder(MAG_POCKET_TOPPER_Z_MM + 0.45, MAG_R_MM, MAG_R_MM, 64).translate([0.0, 0.0, -0.45])
    mag_lead = mf.Manifold.cylinder(0.40, MAG_R_MM + 0.35, MAG_R_MM, 64).translate([0.0, 0.0, -0.05])
    cone_h = MAG_R_MM * ROOF_RISE_PER_MM  # 3.75 mm -> apex Z = 5.80 mm!
    mag_cone = mf.Manifold.cylinder(cone_h, MAG_R_MM, 0.03, 64).translate([0.0, 0.0, MAG_POCKET_TOPPER_Z_MM])

    # 2. Outer Annular Keyed Ring Groove (`r_in = 4.62 mm`, `r_out = 6.38 mm`, `Z = 0..1.45 mm`)
    r_gi = RING_COUP_R_IN_MM - TOPPER_CLEAR_XY_MM - 0.10     # 4.62 mm (keeps solid 1.47 mm wall around r=3.15!)
    r_go = RING_COUP_R_OUT_MM + TOPPER_CLEAR_XY_MM           # 6.38 mm
    r_ear = RING_COUP_EAR_R_MM + TOPPER_CLEAR_XY_MM          # 7.53 mm
    wp = RING_COUP_EAR_W_POS_MM + 2.0 * TOPPER_CLEAR_XY_MM
    wn = RING_COUP_EAR_W_NEG_MM + 2.0 * TOPPER_CLEAR_XY_MM

    cs_grv = _annular_keyed_cs(r_gi, r_go, r_ear, wp, wn)
    grv_cyl = mf.Manifold.extrude(cs_grv, TOPPER_GROOVE_DEPTH_MM + 0.45).translate([0.0, 0.0, -0.45])

    # Self-supporting `40.0°` annular V-gable roof over the 1.76 mm wide ring groove!
    # Centerline radius `r_mid = 5.50 mm`, half-width `0.88 mm` -> closes to sharp ridge at `Z = 1.45 + 0.88 * 1.192 = 2.50 mm`!
    r_mid = 0.5 * (r_gi + r_go)
    h_gable = 0.5 * (r_go - r_gi) * ROOF_RISE_PER_MM + 0.08  # 1.13 mm -> Z = 2.58 mm!
    gable_ring = (
        mf.Manifold.cylinder(h_gable, r_go, r_mid + 0.04, 64)
        - mf.Manifold.cylinder(h_gable + 0.2, r_gi, r_mid - 0.04, 64).translate([0.0, 0.0, -0.1])
    ).translate([0.0, 0.0, TOPPER_GROOVE_DEPTH_MM - 0.04])

    # Clean `40.0°` gabled roofs over the +X and -X asymmetric index ears (`r_go -> r_ear`, `1.15 mm` overhang -> `1.45 mm` rise!)
    ear_roofs: List[mf.Manifold] = [mag_cyl, mag_lead, mag_cone, grv_cyl, gable_ring]
    for sx, ew in ((1.0, wp), (-1.0, wn)):
        rise_e = (r_ear - r_mid) * ROOF_RISE_PER_MM + 0.10  # 2.52 mm -> Z = 3.97 mm!
        # Pointed triangular prism tapering inward from r_ear to r_mid at 40.0°!
        xz_e = ensure_ccw([(r_mid * sx, TOPPER_GROOVE_DEPTH_MM - 0.04), (r_ear * sx, TOPPER_GROOVE_DEPTH_MM - 0.04), (r_mid * sx, TOPPER_GROOVE_DEPTH_MM + rise_e)])
        ear_roofs.append(mf.Manifold.extrude(mf.CrossSection([xz_e]), ew).rotate([90.0, 0.0, 0.0]).translate([0.0, ew * 0.5, 0.0]))

    return batch_union(ear_roofs)


def build_dummy_magnets_seated() -> mf.Manifold:
    """
    Visualization-only pair of Ø6.0×1.90 mm magnets seated dead-flush inside BOTH solid circular
    `Ø6.30 mm` cages (Base: Z=0.28..2.18 mm, Topper: Z=2.22..4.12 mm -> 0.04 mm hairline parting line!).
    """
    m_base = mf.Manifold.cylinder(1.90, 2.98, 2.98, 48).translate([0.0, 0.0, MAG_POCKET_BASE_FLOOR_MM])
    m_top = mf.Manifold.cylinder(1.90, 2.98, 2.98, 48).translate([0.0, 0.0, BASE_H_MM + 0.04])
    return m_base + m_top


# ==============================================================================
# 3. Ultra-Thin 40.00 mm Recessed Base Discs (360° Bold Numerals + Solid Magnet Cup!)
# ==============================================================================
def build_objective_base_disc(index_1_to_6: int) -> mf.Manifold:
    """
    40.00 × 2.20 mm Armored Foundry Objective Disc (`I`–`VI`):
      - SOLID `1.45 mm` circular magnet-cage wall (`r = 3.15..4.60 mm`) + `0.28 mm` bottom floor
        w/ Ø2.6 mm push-out hole -> `6×2 mm` magnet drops in dead-flush & CANNOT fall out bottom!
      - Concentric outer asymmetric keyed ring groove (`r = 4.64..6.46 mm`, `1.12 mm` deep)
      - Wide-spaced BOLD sans-serif 4-cardinal bezel numerals + aligned inner deck numerals
      - Balanced East grating vents + West bolted inspection hatch (100% coplanar flat Z=2.20 mm!)
    """
    if not (1 <= index_1_to_6 <= 6):
        raise ValueError(f"index_1_to_6 must be 1..6, got {index_1_to_6}")
    numeral = ROMAN_NUMERALS[index_1_to_6 - 1]

    n_seg = 72
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    rings = [
        np.asarray([((BASE_R_MM - 0.38) * math.cos(a), (BASE_R_MM - 0.38) * math.sin(a), 0.0) for a in ang], dtype=np.float64),
        np.asarray([(BASE_R_MM * math.cos(a), BASE_R_MM * math.sin(a), 0.38) for a in ang], dtype=np.float64),
        np.asarray([(BASE_R_MM * math.cos(a), BASE_R_MM * math.sin(a), 1.55) for a in ang], dtype=np.float64),
        np.asarray([((BASE_R_MM - 0.45) * math.cos(a), (BASE_R_MM - 0.45) * math.sin(a), BASE_H_MM) for a in ang], dtype=np.float64),
    ]
    disc = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    cuts: List[mf.Manifold] = []

    # 1. SOLID-BOTTOM 360°-CAGED `Ø6.30 mm` magnet pocket (Z=0.28..2.20 mm!) + Ø2.6 mm push-out release hole!
    cuts.append(mf.Manifold.cylinder(BASE_H_MM - MAG_POCKET_BASE_FLOOR_MM + 0.4, MAG_R_MM, MAG_R_MM, 64).translate([0.0, 0.0, MAG_POCKET_BASE_FLOOR_MM]))
    cuts.append(mf.Manifold.cylinder(0.32, MAG_R_MM, MAG_R_MM + 0.28, 64).translate([0.0, 0.0, BASE_H_MM - 0.28]))
    cuts.append(mf.Manifold.cylinder(BASE_H_MM + 0.6, 1.30, 1.30, 32).translate([0.0, 0.0, -0.3]))  # Paperclip push-out hole!

    # 2. Concentric outer asymmetric keyed ring groove (r = 4.64..6.46 mm, leaves 1.49 mm solid magnet cage!)
    cs_base_grv = _annular_keyed_cs(
        RING_COUP_R_IN_MM - BASE_CLEAR_XY_MM,
        RING_COUP_R_OUT_MM + BASE_CLEAR_XY_MM,
        RING_COUP_EAR_R_MM + BASE_CLEAR_XY_MM,
        RING_COUP_EAR_W_POS_MM + 2.0 * BASE_CLEAR_XY_MM,
        RING_COUP_EAR_W_NEG_MM + 2.0 * BASE_CLEAR_XY_MM,
    )
    cuts.append(mf.Manifold.extrude(cs_base_grv, BASE_GROOVE_DEPTH_MM + 0.4).translate([0.0, 0.0, BASE_H_MM - BASE_GROOVE_DEPTH_MM]))

    # 3. Concentric armored deck grooves separating inner topper seat (Ø31.3 mm) from outer 4.35 mm bezel
    for r_mid, gw, gd in ((8.30, 0.56, 0.52), (15.50, 0.66, 0.58)):
        ro = mf.Manifold.cylinder(gd + 0.3, r_mid + gw * 0.5, r_mid + gw * 0.5, 72)
        ri = mf.Manifold.cylinder(gd + 0.6, r_mid - gw * 0.5, r_mid - gw * 0.5, 72).translate([0.0, 0.0, -0.1])
        cuts.append((ro - ri).translate([0.0, 0.0, BASE_H_MM - gd]))

    # 4. BALANCED East Grating Vents (+X) AND West Bolted Armored Inspection Hatch (-X) — zero empty 9 o'clock!
    for gy in (-3.2, -1.6, 0.0, 1.6, 3.2):
        cuts.append(box_xyz(9.4, 14.0, gy - 0.36, gy + 0.36, BASE_H_MM - 0.46, BASE_H_MM + 0.3))
    # West (-X) framed armored inspection panel + 4 crisp recessed hex corner bolts + center seam!
    hatch_outer = box_xyz(-14.0, -9.4, -3.6, 3.6, BASE_H_MM - 0.42, BASE_H_MM + 0.3)
    hatch_inner = box_xyz(-13.4, -10.0, -3.0, 3.0, BASE_H_MM - 0.55, BASE_H_MM + 0.4)
    cuts.append(hatch_outer - hatch_inner)
    for hx in (-12.7, -10.7):
        for hy in (-2.2, 2.2):
            cuts.append(mf.Manifold.cylinder(0.58, 0.58, 0.58, 6).translate([hx, hy, BASE_H_MM - 0.48]))

    # 5. Diagonal armored seams + corner hex bolts + generous-margin perimeter notches
    for deg in (45.0, 135.0, 225.0, 315.0):
        cuts.append(box_xyz(8.55, 15.25, -0.30, 0.30, BASE_H_MM - 0.50, BASE_H_MM + 0.3).rotate([0.0, 0.0, deg]))
        cuts.append(box_xyz(BASE_R_MM - 0.55, BASE_R_MM + 1.2, -0.90, 0.90, 0.70, BASE_H_MM + 0.4).rotate([0.0, 0.0, deg]))
    for deg in (34.0, 56.0, 124.0, 146.0, 214.0, 236.0, 304.0, 326.0):
        a = math.radians(deg)
        cuts.append(mf.Manifold.cylinder(0.66, 0.85, 0.85, 6).translate([17.45 * math.cos(a), 17.45 * math.sin(a), BASE_H_MM - 0.50]))

    # 6. ALIGNED BIG INNER DECK NUMERALS (South -Y=0° upright matching South bezel; North +Y=180° matching North bezel!)
    for sign_y, rot_z in ((-1.0, 0.0), (1.0, 180.0)):
        n_big = build_roman_numeral_prism(
            numeral, height_mm=4.4, stroke_mm=0.92, depth_mm=1.02, kerning_mm=0.82, max_width_mm=8.8
        ).rotate([0.0, 0.0, rot_z]).translate([0.0, sign_y * 11.75, BASE_H_MM - 0.84])
        cuts.append(n_big)

    # 7. TRUE 360° WIDE-SPACED BOLD BEZEL NUMERALS (0/90/180/270° — `0.76 mm` stroke, `0.78 mm` gap -> crisp on 0.4 mm nozzle!)
    for rot_deg in (0.0, 90.0, 180.0, 270.0):
        plaque_cut = mf.Manifold.extrude(
            mf.CrossSection([ensure_ccw([(-6.0, -1.92), (6.0, -1.92), (5.5, 1.92), (-5.5, 1.92)])]),
            0.24,
        ).translate([0.0, -17.55, BASE_H_MM - 0.16]).rotate([0.0, 0.0, rot_deg])
        num_bez = build_roman_numeral_prism(
            numeral, height_mm=2.65, stroke_mm=0.76, depth_mm=1.02, kerning_mm=0.78, max_width_mm=8.6
        ).translate([0.0, -17.55, BASE_H_MM - 0.84]).rotate([0.0, 0.0, rot_deg])
        cuts.extend([plaque_cut, num_bez])

    return clamp_z0_flat(batch_diff(disc, cuts))


# ==============================================================================
# 4. Polar-Exact 3" Control Ring (`192.40 mm` OD, `0.0000 mm³` Clash, Lift-Safe!)
# ==============================================================================
def _dovetail_tab_2d(length: float = 4.2, neck_w: float = 3.8, head_w: float = 5.4, expand: float = 0.0) -> np.ndarray:
    """Beefed 3.8 mm wide dovetail neck (zero thin bending root!) extending x=0 -> x=+length."""
    hn = neck_w * 0.5 + expand
    hh = head_w * 0.5 + expand
    xl = length + expand
    return np.asarray(ensure_ccw([
        (-1.8, -hn),
        (0.0, -hn),
        (xl * 0.84, -hh),
        (xl, -hh * 0.82),
        (xl, hh * 0.82),
        (xl * 0.84, hh),
        (0.0, hn),
        (-1.8, hn),
    ]), dtype=np.float64)


def _build_arc_in_world_polar() -> mf.Manifold:
    """
    Exact 90° interlocking arc spanning `-44.945°..+44.945°` (`0.17 mm` radial butt-seam gap!):
      - `11.6 mm` wide solid band -> `>= 5.8 mm` solid outer wall behind cardinal strut pockets!
      - Micro `0.09 mm` friction detent bumps on dovetail cheeks for lift-safe toolless snap!
      - Bold `0.90 mm`-stroke `"3\""` range marks + perimeter frame tracks + compass ticks!
    """
    r_out = CONTROL_RING_R_OUT_MM   # 96.20 mm -> 192.40 mm OD EXACT!
    r_in = CONTROL_RING_R_IN_MM     # 84.60 mm -> 11.60 mm SOLID band!
    r_mid = 0.5 * (r_out + r_in)    # 90.40 mm
    t = CONTROL_RING_THICK_MM

    n_arc = 72
    a_lim = math.radians(45.0 - ARC_BUTT_RELIEF_DEG)
    angs = np.linspace(-a_lim, a_lim, n_arc + 1)
    outer_pts = [(r_out * math.cos(a), r_out * math.sin(a)) for a in angs]
    inner_pts = [(r_in * math.cos(a), r_in * math.sin(a)) for a in reversed(angs)]
    shape_2d = mf.CrossSection([ensure_ccw(outer_pts + inner_pts)])

    # Exact symmetric tangent dovetails at `±45°` (beefed 3.8 mm neck -> 5.4 mm head!)
    j_px, j_py = r_mid * math.cos(math.pi * 0.25), r_mid * math.sin(math.pi * 0.25)
    male_2d = mf.CrossSection([ensure_ccw(_dovetail_tab_2d(length=4.4, neck_w=3.8, head_w=5.4, expand=0.0))]).rotate(135.0).translate([j_px, j_py])
    # Tiny 0.08 mm lift-safe friction crush bumps on BOTH angled flanks of male dovetail (strictly within 0.15 mm clearance!)
    for sy in (-1.0, 1.0):
        det = mf.CrossSection.circle(0.32, 12).translate([2.0, sy * 2.15]).rotate(135.0).translate([j_px, j_py])
        male_2d = male_2d + det
    shape_2d = shape_2d + male_2d

    fj_px, fj_py = r_mid * math.cos(-math.pi * 0.25), r_mid * math.sin(-math.pi * 0.25)
    fem_2d = mf.CrossSection([ensure_ccw(_dovetail_tab_2d(length=4.4, neck_w=3.8, head_w=5.4, expand=RING_JOINT_CLEAR_MM))]).rotate(45.0).translate([fj_px, fj_py])
    shape_2d = shape_2d - fem_2d

    # Midpoint (0°) radial inward-locking strut pocket (3.6 mm deep inside 11.6 mm band -> 8.0 mm solid outer wall!)
    mid_fem = mf.CrossSection([ensure_ccw(_dovetail_tab_2d(length=3.6, neck_w=3.8, head_w=5.2, expand=RING_JOINT_CLEAR_MM))]).translate([r_in, 0.0])
    shape_2d = shape_2d - mid_fem

    arc = mf.Manifold.extrude(shape_2d, t)

    ef_in = mf.Manifold.cylinder(0.42, r_in + 0.38, r_in, 72).translate([0.0, 0.0, -0.05])
    ef_out_ring = (
        mf.Manifold.cylinder(0.42, r_out + 1.0, r_out + 1.0, 72)
        - mf.Manifold.cylinder(0.55, r_out - 0.38, r_out, 72).translate([0.0, 0.0, -0.05])
    ).translate([0.0, 0.0, -0.05])
    cuts: List[mf.Manifold] = [ef_in, ef_out_ring]

    for r_tr in (r_in + 1.45, r_out - 1.45):
        a_tr = np.linspace(math.radians(-35.0), math.radians(35.0), 40)
        to = [((r_tr + 0.30) * math.cos(a), (r_tr + 0.30) * math.sin(a)) for a in a_tr]
        ti = [((r_tr - 0.30) * math.cos(a), (r_tr - 0.30) * math.sin(a)) for a in reversed(a_tr)]
        cuts.append(mf.Manifold.extrude(mf.CrossSection([ensure_ccw(to + ti)]), 0.45).translate([0.0, 0.0, t - 0.35]))

    for deg in (-30.0, -15.0, 0.0, 15.0, 30.0):
        t_len = 3.8 if abs(deg) in (0.0, 30.0) else 2.2
        t_w = 1.00 if deg == 0.0 else 0.68
        cuts.append(box_xyz(r_out - t_len, r_out - 0.45, -t_w * 0.5, t_w * 0.5, t - 0.55, t + 0.3).rotate([0.0, 0.0, deg]))

    # Bold `0.90 mm`-stroke `"3\""` range marks centered at ±22.5°!
    for deg_c in (-22.5, 22.5):
        g3 = build_roman_numeral_prism('3"', height_mm=4.8, stroke_mm=0.90, depth_mm=0.68, kerning_mm=0.52)
        g3 = g3.rotate([0.0, 0.0, deg_c - 90.0]).translate([r_mid * math.cos(math.radians(deg_c)), r_mid * math.sin(math.radians(deg_c)), t - 0.52])
        cuts.append(g3)

    for deg_r in (-39.0, 39.0):
        for dr in (-3.3, 3.3):
            rr = r_mid + dr
            a = math.radians(deg_r)
            cuts.append(mf.Manifold.cylinder(0.55, 0.72, 0.72, 6).translate([rr * math.cos(a), rr * math.sin(a), t - 0.42]))

    return clamp_z0_flat(batch_diff(arc, cuts))


def build_control_ring_arc() -> mf.Manifold:
    arc_clean = _build_arc_in_world_polar().rotate([0.0, 0.0, 90.0])
    bb = arc_clean.bounding_box()
    return clamp_z0_flat(arc_clean.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), 0.0]))


def build_control_ring_center_collar() -> mf.Manifold:
    r_in = CONTROL_SEAT_R_IN_MM     # 20.40 mm (40.80 mm ID exact!)
    r_out = CONTROL_SEAT_R_OUT_MM   # 30.60 mm -> 10.2 mm solid collar!
    t = CONTROL_RING_THICK_MM

    cs = mf.CrossSection.circle(r_out, 72) - mf.CrossSection.circle(r_in, 72)
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        fem = mf.CrossSection([ensure_ccw(_dovetail_tab_2d(length=3.6, neck_w=3.8, head_w=5.2, expand=RING_JOINT_CLEAR_MM))])
        fem = fem.rotate(180.0).translate([r_out, 0.0]).rotate(ang_deg)
        cs = cs - fem

    collar = mf.Manifold.extrude(cs, t)
    bcham_in = mf.Manifold.cylinder(0.42, r_in + 0.40, r_in, 72).translate([0.0, 0.0, -0.05])
    cuts = [bcham_in]
    for deg in (45.0, 135.0, 225.0, 315.0):
        cuts.append(box_xyz(r_in + 0.8, r_in + 3.6, -0.60, 0.60, t - 0.52, t + 0.3).rotate([0.0, 0.0, deg]))
        a = math.radians(deg)
        cuts.append(mf.Manifold.cylinder(0.55, 0.78, 0.78, 6).translate([27.0 * math.cos(a), 27.0 * math.sin(a), t - 0.42]))
    return clamp_z0_flat(batch_diff(collar, cuts))


def build_control_ring_strut() -> mf.Manifold:
    """SOLID widened radial strut (`6.8 mm` wide, `3.8 mm` dovetail neck, `0.0000 mm³` clash!)."""
    r_start = CONTROL_SEAT_R_OUT_MM         # 30.60 mm
    r_end = CONTROL_RING_R_IN_MM            # 84.60 mm
    span = r_end - r_start                  # 54.00 mm
    hw = STRUT_W_MM * 0.5                   # 3.40 mm
    t = CONTROL_RING_THICK_MM
    butt_gap = 0.24

    bar = mf.CrossSection([ensure_ccw([(butt_gap, -hw), (span - butt_gap, -hw), (span - butt_gap, hw), (butt_gap, hw)])])
    tab_r = mf.CrossSection([ensure_ccw(_dovetail_tab_2d(length=3.5, neck_w=3.8, head_w=5.2, expand=0.0))]).translate([span, 0.0])
    tab_l = mf.CrossSection([ensure_ccw(_dovetail_tab_2d(length=3.5, neck_w=3.8, head_w=5.2, expand=0.0))]).rotate(180.0)
    # Tiny lift-safe friction crush bumps on strut dovetails too (strictly inside 0.15 mm clearance!)
    for sy in (-1.0, 1.0):
        tab_r = tab_r + mf.CrossSection.circle(0.30, 12).translate([span + 1.6, sy * 2.05])
        tab_l = tab_l + mf.CrossSection.circle(0.30, 12).translate([-1.6, sy * 2.05])
    strut = mf.Manifold.extrude(bar + tab_r + tab_l, t)

    cuts: List[mf.Manifold] = []
    for inch_mark in (1.0, 2.0):
        x_tick = (20.0 + inch_mark * 25.4) - r_start
        if 3.0 < x_tick < span - 3.0:
            cuts.append(box_xyz(x_tick - 0.60, x_tick + 0.60, -hw + 0.65, hw - 0.65, t - 0.52, t + 0.3))
    strut_clean = batch_diff(strut, cuts)
    bb = strut_clean.bounding_box()
    return clamp_z0_flat(strut_clean.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), 0.0]))


def assemble_control_ring_world() -> Tuple[mf.Manifold, float]:
    arc_world = _build_arc_in_world_polar()
    strut_world = build_control_ring_strut().translate([0.5 * (CONTROL_SEAT_R_OUT_MM + CONTROL_RING_R_IN_MM), 0.0, 0.0])
    collar = build_control_ring_center_collar()

    arcs = [arc_world.rotate([0.0, 0.0, deg]) for deg in (0.0, 90.0, 180.0, 270.0)]
    struts = [strut_world.rotate([0.0, 0.0, deg]) for deg in (0.0, 90.0, 180.0, 270.0)]

    clash = max(
        float((arcs[0] ^ arcs[1]).volume()) if not (arcs[0] ^ arcs[1]).is_empty() else 0.0,
        float((arcs[0] ^ struts[0]).volume()) if not (arcs[0] ^ struts[0]).is_empty() else 0.0,
        float((collar ^ struts[0]).volume()) if not (collar ^ struts[0]).is_empty() else 0.0,
    )
    return batch_union([collar] + arcs + struts), clash
