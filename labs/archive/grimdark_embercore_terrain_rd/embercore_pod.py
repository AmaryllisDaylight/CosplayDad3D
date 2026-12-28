#!/usr/bin/env python3
"""
EmberCore Universal Illuminated Terrain Pod & Optical Distributor Engine
========================================================================
Cycle 5C — 100% programmatic `manifold3d`, support-free FDM (`<= 45 deg`),
MakerWorld Exclusive safe (zero AI/Tripo, zero third-party IP trademarks).

Unified Dual-Compatible Twist-Lock Bay Standard (`Ø 43.6 mm` bore / `Ø 43.2 mm` pod):
  - Tier 1 (Zero-Solder Mass Appeal): Printed adapter sleeve holding any standard
    `Ø 30 × 22–26 mm` CR2032 submersible IR RGB puck (plus bare `Ø 38–40 mm` CR2450
    pucks!) with built-in IR bounce sightline relief.
  - Tier 2A (Compact Synced Pro): Seeed XIAO ESP32-C3 (`21.0 × 17.5 mm`, diag `27.3 mm`)
    + 1S LiPo (`502030`) + compact 12-bit WS2812B ring (`Ø 37–38.5 mm` OD).
  - Tier 2B (Studio Native — Zero New SKU): Adafruit Sparkle Motion Mini #6160
    (`31.6 × 19.8 × 7.3 mm` w/o terminal block, diag `37.3 mm`) + 12-bit WS2812B ring!

Optical Routing Rules (`prop-qa-gate`):
  - Diffuser plates / lenses: `1.64 mm` thick (`4 × 0.41 mm` concentric walls, `0%` infill).
  - Opaque shadow-mask gobos: `0.80 mm` thick (crisp zero-AMS silhouette sharpness).
  - Filament light pipes: `Ø 2.15 mm` slip bores accepting raw `1.75 mm` clear PETG filament!
  - Slip clearances: `0.20 mm/side` XY (`0.40 mm` total), `0.22 mm` Z.
  - Maker's Mark: Full `COSPLAY / DAD 3D` Armorer's Shield (`24.0 mm` width, `0.72 mm` deboss)
    recessed on the flat `-Z` exterior of the universal pod base cap. NEVER retired `CD3D`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.print_assembly import apply_foundry_mark_to_flat_face
from cosplaydad.cad.parts.terrain_forge import box_xyz, clamp_z0_flat, ensure_ccw

# ==============================================================================
# MASTER UNIVERSAL CONSTANTS (Single Source of Truth Across ALL Terrain Pieces!)
# ==============================================================================
POD_BAY_ID = 43.6          # Terrain bore inner diameter (mm)
POD_OD = 43.2              # Twist-lock pod outer diameter (`0.20 mm/side` slip!)
POD_WALL_T = 2.0           # Opaque matte-black pod wall thickness (zero light bleed)
POD_CAVITY_ID = 39.2       # Clears Sparkle Mini diag (37.3mm) AND 12-LED ring (38.6mm)!
POD_TOTAL_H = 22.0         # Compact vertical bay height (accepts 22mm pods & 22-26mm IR pucks!)
POD_BASE_CAP_T = 2.2       # Solid twist-snap cap holding full 24mm COSPLAY/DAD 3D shield
POD_TOP_LIP_Z = 22.0       # Flush LED launch datum where 12-Sector Optical Hub mates

# Bayonet twist-lock lugs (3x at 120 deg, 45 deg self-supporting chamfers!)
BAYONET_COUNT = 3
BAYONET_TAB_RADIAL = 3.2   # Radial extension beyond POD_OD/2 (`R=21.6 -> 24.8mm`)
BAYONET_TAB_ARC_DEG = 28.0
BAYONET_SLOT_Z0 = 4.2      # Vertical entry rises 0..4.2, then twists 32 deg to lock!
BAYONET_SLOT_Z1 = 7.6      # 3.4mm engagement height (`45 deg` tapered roof ceiling -> 0 supports!)
BAYONET_TWIST_DEG = 32.0

# 12-bit compact WS2812B LED ring geometry (`Ø 37.0–38.6 mm` OD, `R_pitch = 15.6 mm`)
LED_RING_COUNT = 12
LED_RING_OD = 38.6
LED_RING_PITCH_R = 15.6
LED_RING_SHELF_Z = 18.6    # LEDs face straight UP at Z ≈ 20.6..21.8mm into Optical Hub!

# Tier 1 IR submersible tea-light puck (`2x CR2032`)
IR_PUCK_OD = 30.4          # `0.20 mm/side` clearance around standard `Ø 30 mm` puck
IR_PUCK_FLOOR_Z = 2.2

# Optical engineering standards (`prop-qa-gate`)
DIFFUSER_T = 1.64          # 4 x 0.41mm pure concentric walls (`0%` sparse infill!)
GOBO_T = 0.80              # Crisp opaque matte-black shadow-mask stencil thickness
PETG_BORE_D = 2.15         # Slip-fit tunnel for raw `1.75 mm` clear PETG filament light pipes
CHANNEL_CLEAR_D = 2.60     # Terrain routing tunnel bore (clears bent PETG easily!)
FIT_XY = 0.20              # Goldilocks slip-fit per-side XY clearance (mm)
FIT_Z = 0.22               # Vertical seating clearance (mm)


def _cyl_z(radius: float, z0: float, z1: float, segs: int = 48) -> mf.Manifold:
    h = max(0.05, float(z1) - float(z0))
    return mf.Manifold.cylinder(h, float(radius), float(radius), int(segs)).translate([0.0, 0.0, float(z0)])


def _cone_z(r0: float, r1: float, z0: float, z1: float, segs: int = 48) -> mf.Manifold:
    h = max(0.05, float(z1) - float(z0))
    return mf.Manifold.cylinder(h, float(r0), float(r1), int(segs)).translate([0.0, 0.0, float(z0)])


def _ring_sector_prism(
    r_in: float,
    r_out: float,
    ang0_deg: float,
    ang1_deg: float,
    z0: float,
    z1: float,
    n_arc: int = 8,
) -> mf.Manifold:
    """Annular sector extruded from z0 to z1."""
    angs = np.linspace(math.radians(ang0_deg), math.radians(ang1_deg), max(2, n_arc))
    pts: List[Tuple[float, float]] = []
    for a in angs:
        pts.append((float(r_out * math.cos(a)), float(r_out * math.sin(a))))
    for a in angs[::-1]:
        pts.append((float(r_in * math.cos(a)), float(r_in * math.sin(a))))
    ccw = ensure_ccw(pts)
    return mf.Manifold.extrude(mf.CrossSection([ccw]), max(0.05, float(z1) - float(z0))).translate([0.0, 0.0, float(z0)])


# ==============================================================================
# 1. UNIVERSAL TWIST-LOCK BAY CUTTER (Subtracted From Every Terrain Piece!)
# ==============================================================================
def build_twist_lock_bay_cutter(
    *,
    hub_recess_h: float = 10.0,
    top_aperture_r: float = 19.6,
    with_ir_slot_angles: Sequence[float] = (0.0, 180.0),
    ir_slot_z: float = 2.0,
    ir_slot_w: float = 14.0,
    ir_slot_h: float = 5.4,
    ir_reach_r: float = 95.0,
) -> mf.Manifold:
    """
    Carves the universal `Ø 43.6 mm` Dual-Compatible EmberCore Twist-Lock Bay
    starting cleanly at `Z = -0.2 mm` with `<= 45 deg` self-supporting ceilings!
      - Entry bore: `Ø 43.6 mm` (`Z = -0.2 .. 22.0 mm`)
      - 3x bayonet L-channels (`45 deg` lead-in ceiling roof -> ZERO supports!)
      - Hub seating pocket above `Z = 22.0 .. 22.0 + hub_recess_h` (tapers at `45 deg` inward!)
      - Optional angled/chamfered `45 deg` IR sightline slots so Tier 1 IR remotes work
        through opaque matte-black terrain walls!
    """
    r_bay = POD_BAY_ID * 0.5
    cuts: List[mf.Manifold] = [
        _cyl_z(r_bay, -0.3, POD_TOTAL_H + 0.2, segs=64),
        # Entry chamfer at Z=0 so twisting in a pod never snags elephant's foot
        _cone_z(r_bay + 1.4, r_bay, -0.2, 1.4, segs=64),
        # Optical hub seat chamber above pod lip (`45 deg` conical vault ceiling!)
        _cyl_z(top_aperture_r, POD_TOTAL_H - 0.1, POD_TOTAL_H + hub_recess_h, segs=48),
        _cone_z(top_aperture_r, max(8.0, top_aperture_r - 6.0), POD_TOTAL_H + hub_recess_h - 0.1, POD_TOTAL_H + hub_recess_h + 6.0, segs=48),
    ]

    r_lug = r_bay + BAYONET_TAB_RADIAL + 0.35
    arc_half = BAYONET_TAB_ARC_DEG * 0.5 + 1.8
    for i in range(BAYONET_COUNT):
        base_a = i * (360.0 / BAYONET_COUNT)
        # Vertical entry chute from Z=-0.2 up to BAYONET_SLOT_Z1 + 45 deg chamfer top
        cuts.append(_ring_sector_prism(r_bay - 1.0, r_lug, base_a - arc_half, base_a + arc_half, -0.2, BAYONET_SLOT_Z1 + 0.2, n_arc=6))
        # Horizontal twist track (`+32 deg` CCW) with sloped upper ramp so overhang <= 45 deg!
        cuts.append(
            _ring_sector_prism(
                r_bay - 1.0,
                r_lug,
                base_a - arc_half,
                base_a + BAYONET_TWIST_DEG + arc_half,
                BAYONET_SLOT_Z0 - 0.2,
                BAYONET_SLOT_Z1 + 0.2,
                n_arc=10,
            )
        )
        # 45-deg self-supporting upper chamfer above the horizontal twist track
        steps = 4
        for s in range(steps):
            t0 = s / float(steps)
            t1 = (s + 1) / float(steps)
            z_lo = BAYONET_SLOT_Z1 + t0 * (BAYONET_TAB_RADIAL + 0.4)
            z_hi = BAYONET_SLOT_Z1 + t1 * (BAYONET_TAB_RADIAL + 0.4) + 0.05
            r_step = r_lug - t0 * (BAYONET_TAB_RADIAL + 0.3)
            cuts.append(
                _ring_sector_prism(
                    r_bay - 1.0,
                    max(r_bay + 0.2, r_step),
                    base_a - arc_half,
                    base_a + BAYONET_TWIST_DEG + arc_half,
                    z_lo,
                    z_hi,
                    n_arc=10,
                )
            )

    # Recessed IR sightline slots (peaked 45 deg top -> support-free!)
    for ang_deg in with_ir_slot_angles:
        hw = ir_slot_w * 0.5
        hh = ir_slot_h
        prof_yz = [
            (-hw, ir_slot_z),
            (hw, ir_slot_z),
            (hw, ir_slot_z + hh * 0.55),
            (0.0, ir_slot_z + hh),
            (-hw, ir_slot_z + hh * 0.55),
        ]
        slot = mf.Manifold.extrude(mf.CrossSection([ensure_ccw(prof_yz)]), ir_reach_r - r_bay + 4.0)
        # extrude along +Z -> rotate Y+90 to extrude along +X starting at r_bay - 2
        slot = slot.rotate([90.0, 0.0, 90.0]).translate([r_bay - 2.0, 0.0, 0.0])
        # Lift so prof_yz Z lands cleanly at ir_slot_z (rotate([90,0,90]) maps (x,y,z)->(z,x,y))
        # Verify: X_old -> Y_new, Y_old -> Z_new, Z_old -> X_new! So prof_yz already sits in (Y,Z)!
        slot = slot.rotate([0.0, 0.0, float(ang_deg)])
        cuts.append(slot)

    return batch_union(cuts)


# ==============================================================================
# 2. UNIVERSAL 12-SECTOR OPTICAL DISTRIBUTOR HUB (Zero Pixel Bleed!)
# ==============================================================================
def build_optical_distributor_hub(
    *,
    hub_h: float = 10.0,
    outer_r: float = 19.2,
    sector_bore_angles_deg: Optional[Sequence[float]] = None,
    central_pass_r: float = 7.2,
    wall_t: float = 1.6,
) -> mf.Manifold:
    """
    Prints dead-flat on PEI (`Z = 0..hub_h`, zero supports, Matte Black PLA).
    Slides directly above the pod's 12-LED WS2812B ring (`R_pitch = 15.6 mm`):
      - 12 radial light-tight divider chimneys isolate Pixel 0..11 so adjacent LEDs
        cannot bleed across sectors!
      - Top plate features 12 tapered funnel nozzles narrowing cleanly into
        `Ø 2.15 mm` raw `1.75 mm` clear PETG filament launch bores!
      - Central `Ø 14.4 mm` axial pass-through illuminates upper tower vaults /
        domes / altar bowls cleanly with zero pixel shadowing!
    """
    body = _cyl_z(outer_r, 0.0, hub_h, segs=48)
    # Alignment key notch on outer rim (+X) so Pixel 0 always aligns to Sector 0!
    key_tab = box_xyz(outer_r - 1.5, outer_r + 1.0, -1.6, 1.6, 0.0, hub_h - 1.6)
    body = batch_union([body, key_tab])

    cuts: List[mf.Manifold] = []
    # Central shaft bore (feeds dome / upper sanctuary / altar bowl!)
    if central_pass_r > 1.5:
        cuts.append(_cyl_z(central_pass_r, -0.5, hub_h + 0.5, segs=32))

    # 12 radial matte-black isolated pixel chambers (each LED at 30 deg pitch)
    bore_angles = sector_bore_angles_deg if sector_bore_angles_deg is not None else [i * 30.0 for i in range(LED_RING_COUNT)]
    r_in_c = max(central_pass_r + wall_t, 11.2)
    r_out_c = outer_r - 1.4
    half_gap_deg = 10.6  # leaves ~8.8 deg (~2.4mm) opaque black fin between adjacent pixels!
    for i, ang_d in enumerate(bore_angles):
        a0 = i * 30.0
        # Lower LED capture chamber (`Z = -0.3 .. hub_h * 0.55`)
        cuts.append(_ring_sector_prism(r_in_c, r_out_c, a0 - half_gap_deg, a0 + half_gap_deg, -0.3, hub_h * 0.52, n_arc=6))
        # Tapered funnel cone narrowing toward the Ø2.15mm PETG filament bore
        lx = LED_RING_PITCH_R * math.cos(math.radians(a0))
        ly = LED_RING_PITCH_R * math.sin(math.radians(a0))
        cuts.append(_cone_z(3.2, PETG_BORE_D * 0.5, hub_h * 0.45, hub_h - 2.4, segs=20).translate([lx, ly, 0.0]))
        cuts.append(_cyl_z(PETG_BORE_D * 0.5, hub_h - 2.6, hub_h + 0.4, segs=20).translate([lx, ly, 0.0]))

    # Slight top lead-in bevel for effortless filament insertion
    return clamp_z0_flat(batch_diff(body, cuts))


# ==============================================================================
# 3. SHARED HARDWARE KIT `EC00` (Tier 2 Pod, Marked Base Cap, Tier 1 Sleeve, Jig)
# ==============================================================================
def build_tier2_esp32_pod_body() -> mf.Manifold:
    """
    Universal Tier 2 Twist-Lock Pod (`Ø 43.2 mm` OD, `ID = 39.2 mm`, `H = 22.0 mm`):
      - Fits Sparkle Motion Mini #6160 (`31.6×19.8 mm`, diag `37.3 mm`) OR XIAO ESP32-C3 (`21.0×17.5 mm`)
        + `502030` 1S LiPo + compact 12-bit WS2812B ring (`Ø 38.6 mm` OD)!
      - Prints upright (`Z = 0` top collar rim face OR bottom flange face — base cap seats inside!).
        Oriented upright with `Z = 0` base skirt sitting dead-flat on PEI (`0` supports!).
    """
    r_out = POD_OD * 0.5
    r_in = POD_CAVITY_ID * 0.5
    shell = _cyl_z(r_out, 0.0, POD_TOTAL_H, segs=64)

    # 3x bayonet locking lugs around lower wall (`Z = 4.5..7.3 mm`, 45 deg lower ramp -> 0 supports!)
    lugs: List[mf.Manifold] = []
    for i in range(BAYONET_COUNT):
        a = i * (360.0 / BAYONET_COUNT)
        hw = BAYONET_TAB_ARC_DEG * 0.5
        lug = _ring_sector_prism(r_out - 0.8, r_out + BAYONET_TAB_RADIAL - 0.25, a - hw, a + hw, 4.6, 7.2, n_arc=6)
        # 45-deg self-supporting underside ramp
        ramp_steps = 3
        for s in range(ramp_steps):
            t = (s + 1) / float(ramp_steps)
            r_s = (r_out - 0.4) + (BAYONET_TAB_RADIAL - 0.25) * t
            z_lo = 2.6 + (s * 0.68)
            lugs.append(_ring_sector_prism(r_out - 0.8, r_s, a - hw, a + hw, z_lo, z_lo + 0.78, n_arc=6))
        lugs.append(lug)

    # Key index nub on top collar (+X) to align Pixel 0 with Sector 0
    key_notch = box_xyz(r_out - 1.6, r_out + 0.8, -1.5, 1.5, POD_TOTAL_H - 3.0, POD_TOTAL_H)
    outer = batch_union([shell, *lugs])

    # Hollow interior cavity (`ID = 39.2 mm`) with upper stepped shelf for 12-bit WS2812B ring!
    cuts: List[mf.Manifold] = [
        _cyl_z(r_in, -0.3, POD_TOTAL_H + 0.3, segs=64),
        # Lower counterbore lip for snap-in Base Cap (`Ø 40.4 mm × 2.5 mm`)
        _cyl_z(r_in + 0.65, -0.2, POD_BASE_CAP_T + 0.2, segs=64),
        # Top alignment recess notch
        key_notch,
        # USB-C overmolded plug / charging access slot (`13.6 mm` W × `8.2 mm` H — passes full plug!)
        box_xyz(-r_out - 2.0, -r_in + 2.0, -6.8, 6.8, 1.8, 9.8),
        # Tiny slide-switch cutout (SS12D00G3 style) on opposite side (`9.0 × 4.6 mm`)
        box_xyz(r_in - 2.0, r_out + 2.0, -4.5, 4.5, 10.6, 15.2),
        # Small passive cooling / reset pinholes (4x around lower rim)
        box_xyz(-2.2, 2.2, -r_out - 2.0, -r_in + 2.0, 10.5, 13.5),
        box_xyz(-2.2, 2.2, r_in - 2.0, r_out + 2.0, 10.5, 13.5),
    ]
    # Note: LED ring shelf is 4 subtle support-free inward tabs (`45 deg` ramp!) so PCB rests at Z=18.6
    tabs: List[mf.Manifold] = []
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        tabs.append(_ring_sector_prism(r_in - 1.8, r_in + 0.4, ang_d - 11.0, ang_d + 11.0, LED_RING_SHELF_Z - 1.8, LED_RING_SHELF_Z, n_arc=5))
        tabs.append(_ring_sector_prism(r_in - 0.6, r_in + 0.4, ang_d - 11.0, ang_d + 11.0, LED_RING_SHELF_Z - 3.0, LED_RING_SHELF_Z - 1.7, n_arc=5))

    return clamp_z0_flat(batch_union([batch_diff(outer, cuts), *tabs]))


def build_tier2_base_cap(*, with_maker_mark: bool = True) -> mf.Manifold:
    """
    Flush press-fit bottom cap for `EC00_Pod_Tier2_ESP32_Body`:
      - Outer grip flange `Ø 42.8 mm`, inner snap plug `Ø 40.1 mm` (`0.20 mm/side`!).
      - Twin outer peripheral coin-turn notches (keeps the full center `Ø 34 mm` clear!).
      - Official full **`24.0 mm` `COSPLAY / DAD 3D` Armorer's Shield** debossed on `-Z`!
    """
    flange = _cyl_z(POD_OD * 0.5 - 0.2, 0.0, 1.4, segs=64)
    plug = _cyl_z((POD_CAVITY_ID + 1.3) * 0.5 - 0.22, 1.3, POD_BASE_CAP_T + 1.6, segs=64)
    plug_hole = _cyl_z((POD_CAVITY_ID + 1.3) * 0.5 - 2.4, 2.2, POD_BASE_CAP_T + 2.0, segs=48)
    cap = batch_diff(batch_union([flange, plug]), [plug_hole])

    # Peripheral finger/coin notches on ±X rim (do NOT touch central 24mm shield!)
    n1 = box_xyz(17.8, 22.8, -4.5, 4.5, -0.3, 1.0)
    n2 = box_xyz(-22.8, -17.8, -4.5, 4.5, -0.3, 1.0)
    cap = batch_diff(cap, [n1, n2])

    # Deboss official COSPLAY / DAD 3D full Armorer's Shield on bottom `-Z` flat face
    if with_maker_mark:
        cap = apply_foundry_mark_to_flat_face(
            cap,
            center_xyz=(0.0, 0.0, 0.0),
            face_normal="-z",
            shield_width_mm=24.0,
            max_depth_mm=0.72,
            grid_step_mm=0.18,
        )
    return clamp_z0_flat(cap)


def build_tier1_ir_puck_sleeve() -> mf.Manifold:
    """
    Zero-Solder Tier 1 Adapter Sleeve:
      - Exact same `Ø 43.2 mm` twist-lock bayonet exterior!
      - Snug `Ø 30.4 mm` internal pocket holding ANY cheap `Ø 30 × 22–26 mm` CR2032
        submersible IR RGB tea light (zero glue, zero solder!).
      - Twin side IR sightline windows aligned to terrain bay IR bounce slots so one
        24-key IR remote switches the entire tabletop simultaneously!
    """
    r_out = POD_OD * 0.5
    shell = _cyl_z(r_out, 0.0, POD_TOTAL_H - 1.5, segs=64)
    lugs: List[mf.Manifold] = []
    for i in range(BAYONET_COUNT):
        a = i * (360.0 / BAYONET_COUNT)
        hw = BAYONET_TAB_ARC_DEG * 0.5
        lugs.append(_ring_sector_prism(r_out - 0.8, r_out + BAYONET_TAB_RADIAL - 0.25, a - hw, a + hw, 4.6, 7.2, n_arc=6))
        for s in range(3):
            t = (s + 1) / 3.0
            r_s = (r_out - 0.4) + (BAYONET_TAB_RADIAL - 0.25) * t
            z_lo = 2.6 + s * 0.68
            lugs.append(_ring_sector_prism(r_out - 0.8, r_s, a - hw, a + hw, z_lo, z_lo + 0.78, n_arc=6))

    outer = batch_union([shell, *lugs])
    r_puck = IR_PUCK_OD * 0.5
    cuts: List[mf.Manifold] = [
        _cyl_z(r_puck, IR_PUCK_FLOOR_Z, POD_TOTAL_H + 1.0, segs=56),
        # Thumb-push ejection hole through bottom floor so you can pop out the puck to swap CR2032s!
        _cyl_z(7.5, -0.3, IR_PUCK_FLOOR_Z + 0.5, segs=32),
        # Wide IR sightline slots at 0 & 180 deg + twin finger notches at 90 & 270 deg
        box_xyz(-r_out - 2.0, r_out + 2.0, -5.8, 5.8, 12.0, POD_TOTAL_H + 1.0),
        box_xyz(-5.5, 5.5, -r_out - 2.0, r_out + 2.0, 15.0, POD_TOTAL_H + 1.0),
    ]
    return clamp_z0_flat(batch_diff(outer, cuts))


def build_light_pipe_jig() -> mf.Manifold:
    """
    Handy printed workshop jig (`58 × 38 × 10 mm`) for `1.75 mm` clear PETG filament light pipes:
      - `R = 25 mm` curved heat-bending groove (warm hair dryer / hot water bend!)
      - `45°` razor-snip miter slot to cut crisp upward-bouncing prism tips!
      - 3 reference length-stop ticks (`35 mm`, `45 mm`, `55 mm`).
    """
    base = box_xyz(-29.0, 29.0, -19.0, 19.0, 0.0, 9.0)
    # 45-deg top chamfer around outer edge
    groove_arc_pts: List[Tuple[float, float]] = []
    cx, cy, r_mid = -18.0, -14.0, 25.0
    for a_d in np.linspace(0.0, 90.0, 18):
        a = math.radians(float(a_d))
        groove_arc_pts.append((cx + (r_mid + 1.1) * math.cos(a), cy + (r_mid + 1.1) * math.sin(a)))
    for a_d in np.linspace(90.0, 0.0, 18):
        a = math.radians(float(a_d))
        groove_arc_pts.append((cx + (r_mid - 1.1) * math.cos(a), cy + (r_mid - 1.1) * math.sin(a)))
    arc_cut = mf.Manifold.extrude(mf.CrossSection([ensure_ccw(groove_arc_pts)]), 4.2).translate([0.0, 0.0, 5.2])

    # Straight filament groove + 45-deg miter knife slot
    straight = box_xyz(-24.0, 24.0, -15.2, -12.9, 5.4, 10.0)
    miter = box_xyz(-0.55, 0.55, -20.0, -7.0, 3.0, 10.0).rotate([0.0, 0.0, 45.0]).translate([14.0, -14.0, 0.0])
    tick_cuts = [box_xyz(tx - 0.5, tx + 0.5, -18.8, -15.6, 8.0, 10.0) for tx in (-12.0, -2.0, 8.0)]

    return clamp_z0_flat(batch_diff(base, [arc_cut, straight, miter, *tick_cuts]))


# ==============================================================================
# 4. LIGHT-PIPE TUNNEL, DIFFUSER & GOBO HELPERS
# ==============================================================================
def build_filament_tunnel_segment(
    p0: Tuple[float, float, float],
    p1: Tuple[float, float, float],
    radius: float = CHANNEL_CLEAR_D * 0.5,
    segs: int = 12,
) -> mf.Manifold:
    """Straight 3D cylindrical light-pipe routing channel connecting `p0` to `p1`."""
    a = np.asarray(p0, dtype=np.float64)
    b = np.asarray(p1, dtype=np.float64)
    d = b - a
    L = float(np.linalg.norm(d))
    if L < 1e-4:
        return mf.Manifold()
    u = d / L
    # Orthonormal basis around u
    ref = np.array([0.0, 0.0, 1.0]) if abs(float(u[2])) < 0.92 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(ref, u)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(u, e1)
    ang = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    r0 = np.asarray([a + radius * (math.cos(float(t)) * e1 + math.sin(float(t)) * e2) for t in ang], dtype=np.float64)
    r1 = np.asarray([b + radius * (math.cos(float(t)) * e1 + math.sin(float(t)) * e2) for t in ang], dtype=np.float64)
    return loft_rings_manifold([r0, r1], cap_start=True, cap_end=True)


def build_polyline_pipe_tunnel(
    pts: Sequence[Tuple[float, float, float]],
    radius: float = CHANNEL_CLEAR_D * 0.5,
    segs: int = 12,
) -> mf.Manifold:
    """Smooth joined routing tunnel along a 3D polyline (rounded sphere joints for bends)."""
    parts: List[mf.Manifold] = []
    for i in range(len(pts) - 1):
        parts.append(build_filament_tunnel_segment(pts[i], pts[i + 1], radius=radius, segs=segs))
    for p in pts:
        parts.append(mf.Manifold.sphere(radius, segs).translate([float(p[0]), float(p[1]), float(p[2])]))
    return batch_union(parts)


def build_feathered_ground_slab(
    rx: float = 78.0,
    ry: float = 78.0,
    thickness: float = 3.6,
    bevel: float = 4.6,
    irregularity: float = 0.055,
    corner_p: float = 4.8,
    n_pts: int = 44,
    seed: int = 42,
) -> mf.Manifold:
    """
    Tabletop-authentic irregular feathered battle-mat ground apron (`Z = 0..thickness`):
      - Crisp angular fractured rock/concrete polygonal perimeter (NOT a stage box, NOT a smooth melted puddle!)
      - Dead-flat `Z = 0.0` PEI bottom with a durable `0.65 mm` feathered outer toe
      - Smooth `~36 deg` chamfered bevel tapering straight off any neoprene gaming mat (`0%` overhang!)
    """
    rng = np.random.default_rng(seed)
    # Deterministic faceted rock/tarmac fracture modulation (sharp angular chips instead of smooth sine blobs!)
    n_ctrl = 22
    ctrl = rng.uniform(-1.0, 1.0, size=n_ctrl)
    # Quantize angles into crisp fractured facets around a softened squircle
    n_use = min(int(n_pts), 44)
    angs = np.linspace(0.0, 2.0 * math.pi, n_use, endpoint=False)
    r0_pts: List[Tuple[float, float, float]] = []
    r1_pts: List[Tuple[float, float, float]] = []
    r2_pts: List[Tuple[float, float, float]] = []

    for i, a in enumerate(angs):
        ca, sa = math.cos(float(a)), math.sin(float(a))
        denom = (abs(ca) ** corner_p + abs(sa) ** corner_p) ** (1.0 / corner_p)
        bx = (rx * ca) / denom
        by = (ry * sa) / denom
        # Piecewise-linear angular concrete fracture + micro-chipping (crisp rock-edge facets!)
        t = (i / float(n_use)) * n_ctrl
        i0 = int(math.floor(t)) % n_ctrl
        i1 = (i0 + 1) % n_ctrl
        frac = t - math.floor(t)
        jag = (1.0 - frac) * float(ctrl[i0]) + frac * float(ctrl[i1])
        scale = 1.0 + (irregularity * 0.72) * jag
        ox, oy = bx * scale, by * scale
        rad = max(12.0, math.hypot(ox, oy))
        ux, uy = ox / rad, oy / rad

        r0_pts.append((ox, oy, 0.0))
        r1_pts.append((ox - ux * 0.35, oy - uy * 0.35, 0.65))
        r2_pts.append((ox - ux * bevel, oy - uy * bevel, float(thickness)))

    return clamp_z0_flat(
        loft_rings_manifold(
            [np.asarray(r0_pts, float), np.asarray(r1_pts, float), np.asarray(r2_pts, float)],
            cap_start=True,
            cap_end=True,
        )
    )
