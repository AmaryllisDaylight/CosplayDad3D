#!/usr/bin/env python3
"""
AutoLab Programmatic 3D CAD Engine — Popoi (Secret of Mana) Cosplay Hair Feathers
==================================================================================
Lab Sprint: `labs/active/popoi_hair_feathers/build_popoi_feathers.py`

Builds BOTH cosplay fabrication architectures around ONE shared plain hidden
under-wig anatomical headband fitted directly to `Adult_Cosplay_Head_Mannequin_mm.stl`:

  0. Shared Plain Hidden Under-Wig Headband (`01_Popoi_Hidden_Headband_mm.stl`):
     - Anatomically contoured to the real adult head mannequin (`0.0000 mm^3` clash)
     - Tilted behind-the-ear coronal plane -> lays 100% FLAT on the print bed (`Z = 0`)
       with ZERO supports and continuous hoop PLA Tough flex strength!
     - Subtle rounded inner wig-cap grip micro-teeth + hidden bobby-pin anchor slots
     - Dual low-profile crown socket collars with poka-yoke anti-rotation D-key blind
       sockets (`0.20 mm/side` clearance) + `Ø2.15 mm` vertical 1.75mm filament lock-pin bores

  1. Edition A — Ultra-Light Hollow 3D-Printed Feathers (PLA Tough):
     - `02A_Feather_Hollow3D_Left_mm.stl` & `02B_Feather_Hollow3D_Right_mm.stl`
     - True 160 mm arc-length smooth stylized Popoi swept-back plumes (zero realistic barbs)
     - True thin-walled hollow aerodynamic monocoque shell (`~1.45 mm` walls, solid neck &
       tip, self-supporting tapered internal vault -> `~14-18 g` per feather in PLA Tough!)
     - Subtle `0.30 mm` 45-deg V-groove paint-mask guides for the two bold red-orange chevrons

  2. Edition B1 — 2 mm EVA Foam Sandwich Internal Core Spine:
     - `03A_EVA_Sandwich_Core_Left_mm.stl` & `03B_EVA_Sandwich_Core_Right_mm.stl`
     - Ultra-light (`~4.5-6.0 g`) curved neutral-plane truss spine inset `7.5 mm` from edges
       and `16 mm` shy of tip so two `2 mm` EVA foam skins contact-cement foam-to-foam around
       the entire rim AND through 5 elongated cement-bond windows!

  3. Edition B2 — Underside/Back Blending Cradle Support (for 4-6 mm Single-Layer EVA Foam):
     - `04A_EVA_Underside_Cradle_Left_mm.stl` & `04B_EVA_Underside_Cradle_Right_mm.stl`
     - Partial-coverage (`~56%` width, `82%` length) rear/underside anatomical support cradle
       with feathered bevel edges that blend cleanly into the back of a shaped EVA foam feather
       (`~6-8 g`), plus recessed cement-key bond pockets!

  4. 1:1 UV-Unwrapped EVA Foam Cutting & Chevron Painting Stencil:
     - `05_EVA_Foam_Cutting_Template_mm.stl` (1.8 mm flat rigid stencil w/ chevron stripe
       tracing slots, base key notch, and full `COSPLAY / DAD 3D` Armorer's Shield!)
     - `Popoi_EVA_Foam_Template_1to1_USLetter.pdf` (1:1 paper pattern + 50 mm scale bar)

Usage:
    python labs/active/popoi_hair_feathers/build_popoi_feathers.py R01
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import cosplaydad  # noqa: F401
import manifold3d as m3d
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

from cosplaydad.cad import maker_mark as mm_stamp
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.parts.wearable_armor import load_mannequin
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root, find_mannequins_dir

DRIVE_ROOT = find_drive_root()
LAB_OUT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Popoi_Hair_Feathers"
PLA_TOUGH_DENSITY_G_CM3 = 1.24  # Bambu PLA Tough (~1.22-1.24 g/cm^3)


# ---------------------------------------------------------------------------
# 1. Round-Parameterized Geometry Spec (Enables True Iterative AutoLab!)
# ---------------------------------------------------------------------------

@dataclass
class PopoiRoundConfig:
    round_id: str = "R01"
    # Headband plane & ergonomics (anchored to Adult_Cosplay_Head_Mannequin_mm.stl)
    band_crown_y: float = 78.0
    band_tilt_slope: float = 0.14  # y(z) = band_crown_y + (208 - z) * slope
    band_width_mm: float = 11.4    # base width at behind-ear ends (flat front face rests on Z_print=0!)
    band_crown_width_mm: float = 0.0  # if > band_width_mm, smoothly widens REAR face (+n) across crown up to 2x!
    band_crown_full_deg: float = 30.0 # full widened crown span (covers between & behind both mount pins!)
    band_crown_taper_deg: float = 76.0 # tapers smoothly back to band_width_mm before behind-ear ends
    band_thick_leg_mm: float = 3.5
    band_thick_crown_mm: float = 4.6
    band_max_angle_deg: float = 110.0  # ends gently behind ear roots
    crown_clearance_mm: float = 2.4
    side_clearance_mm: float = 1.9
    snug_spring_fit: bool = False      # R10+: true unisex elastic spring-fit skull-hugging horseshoe (no ear-flare bloat!)
    spring_scale_x: float = 0.903      # horizontal parietal width scale vs large-adult mannequin (151.5mm -> 138.0mm resting!)
    spring_scale_u: float = 0.992      # vertical crown scale (sits flush on scalp/wig cap with 0mm halo!)
    spring_tip_inner_w_mm: float = 113.0  # behind-ear resting horseshoe tip opening (gentle spring retention!)
    tooth_height_mm: float = 1.25  # inner anti-slip wig-cap teeth (min gap >= 0.7 mm)
    # Crown socket collar
    socket_angle_deg: float = 29.0
    collar_protrusion_mm: float = 11.5  # slender low-profile through-wig riser
    collar_width_mm: float = 12.6
    collar_depth_mm: float = 0.0  # if > 0, overrides front-to-back collar depth (starts flush at flat bed Z=0!)
    socket_w_mm: float = 8.2   # tangential width of blind socket
    socket_t_mm: float = 6.4   # Y-plane thickness of blind socket
    socket_depth_mm: float = 12.0
    socket_clearance_mm: float = 0.20  # Goldilocks slip fit per side
    pin_diam_mm: float = 2.15  # accepts raw 1.75 mm PLA filament as lock pin!
    # Feather 3D sweep curve (target true arc length: 155-165 mm, center 160 mm!)
    target_arc_len_mm: float = 160.0
    # Normalized 3D control directions / offsets from socket exit (scaled to exact target_arc_len_mm!)
    sweep_dx_mm: float = 78.0   # outward X sweep (each side)
    sweep_dy_mm: float = 104.0  # backward +Y sweep over crown/occiput
    sweep_dz_mm: float = 82.0   # upward +Z rise above crown
    # Curve shape controls (smooth Popoi S/C graceful arc)
    mid_bow_x_mm: float = -8.0  # negative = curves gently up first, then flicks out near tip
    mid_arch_z_mm: float = 24.0 # positive = graceful high arch before sweeping back
    mid_sweep_y_mm: float = -6.0
    tip_flick_x_mm: float = 12.0
    tip_droop_z_mm: float = -4.0
    # Width & pillowed lenticular cross-section (NO barbs, smooth anime plume)
    root_width_mm: float = 10.6
    max_width_mm: float = 38.5
    peak_width_u: float = 0.36
    tip_width_mm: float = 3.2
    root_thick_mm: float = 9.4
    max_thick_mm: float = 13.6
    peak_thick_u: float = 0.30
    tip_thick_mm: float = 2.8
    camber_mm: float = 2.4       # subtle smooth concave-underside anime plume camber
    roll_base_deg: float = 14.0  # faces forward-outward near base for bold front read
    roll_tip_deg: float = 36.0   # twists sleekly into backward sweep toward tip
    # Two bold red-orange chevron stripes near tip (0.30 mm crisp paint-guide V-grooves)
    chevron1_u_apex: float = 0.58
    chevron2_u_apex: float = 0.715
    chevron_band_du: float = 0.068
    chevron_slope_v: float = 0.115
    paint_groove_depth_mm: float = 0.30
    paint_groove_half_du: float = 0.0045
    # Edition A: Hollow 3D PLA Tough wall thickness
    hollow_wall_mm: float = 1.45
    hollow_u_start: float = 0.08
    hollow_u_end: float = 0.85
    # Edition B1: 2 mm EVA Foam Sandwich Internal Core
    eva_core_edge_inset_mm: float = 7.5
    eva_core_u_end: float = 0.89
    eva_core_thick_root_mm: float = 2.4
    eva_core_thick_tip_mm: float = 1.05
    eva_core_n_windows: int = 5
    # Edition B2: EVA Underside/Back Blending Cradle
    cradle_width_frac: float = 0.56
    cradle_u_end: float = 0.82
    cradle_spine_thick_mm: float = 3.4
    cradle_edge_thick_mm: float = 0.95
    cradle_foam_offset_mm: float = 2.0  # blends seamlessly behind 4-5 mm EVA foam
    # Smooth Bezier sweep parameters (used in R03+ for mathematically kink-free C-infinity Popoi arc!)
    use_bezier: bool = False
    bz_p1_frac: Tuple[float, float, float] = (0.18, 0.24, 0.46)
    bz_p2_frac: Tuple[float, float, float] = (0.56, 0.64, 0.86)
    # R09+: True 100% left-right symmetrical feather curving strictly in its own 2D normal plane (x_sock == 0)!
    # Zero sideways banana bend, zero corkscrew twist -> identical Left/Right interchangeable parts + wrinkle-free 2mm EVA!
    symmetrical_local_plane: bool = False
    sym_p1_yz: Tuple[float, float] = (24.0, 62.0)   # (y_back, z_out) in local socket plane
    sym_p2_yz: Tuple[float, float] = (86.0, 108.0)  # smooth arched crown crest
    sym_p3_yz: Tuple[float, float] = (138.0, 64.0)  # gentle rolled-over Popoi feather tip (matches reference crop!)
    # R11+: Iconic Secret of Mana Remake/HACCAN Popoi Plume (bold forward-facing ear-plume w/ cheeky outward tip flick,
    # plump wig-flush base, wide anti-torque blade socket, soft pillowed center quill crease & 3 rainbow V-chevrons!)
    iconic_remake_plume: bool = False
    remake_p1_xyz: Tuple[float, float, float] = (-6.0, 7.0, 64.0)    # (x_tan, y_back, z_rad) in Left socket frame
    remake_p2_xyz: Tuple[float, float, float] = (4.0, 22.0, 144.0)
    remake_p3_xyz: Tuple[float, float, float] = (40.0, 40.0, 186.0)  # cheeky outward tip flick + gentle rear poise!
    quill_crease_depth_mm: float = 0.0  # soft pillowed anime center plumage valley (NO realistic barbs!)
    chevron_borders_u: Tuple[float, ...] = ()  # optional explicit V-groove borders for 3-band remake stripes!
    # Mesh resolution
    nu_feather: int = 160
    nv_feather: int = 56


def get_round_config(round_id: str) -> PopoiRoundConfig:
    rid = round_id.upper()
    if rid == "R01":
        return PopoiRoundConfig(round_id="R01")
    elif rid == "R02":
        # R02 Engineering Upgrades driven directly by R01 CV Error Maps + Mannequin & Socket QA:
        #   1. Eliminate banana-droop tip -> monotonic graceful Popoi sweep (rising smoothly to sleek swept-back tip!)
        #   2. Strict convex behind-ear horseshoe headband (zero ear-kink wiggle, 0.0000 mm^3 head clash!)
        #   3. Tangent-clamped root exit (+0.35 mm seating gap) -> 0.0000 mm^3 socket interference across all 3 editions!
        #   4. Sleeker anime cross-section (11.2 mm max thick, 1.35 mm hollow wall, u=0.06..0.88) -> ~15.5-17.0 g/feather!
        return PopoiRoundConfig(
            round_id="R02",
            band_crown_y=80.0,
            band_tilt_slope=0.19,
            band_width_mm=11.0,
            band_thick_leg_mm=3.4,
            band_thick_crown_mm=4.5,
            band_max_angle_deg=106.0,
            crown_clearance_mm=2.2,
            side_clearance_mm=1.8,
            tooth_height_mm=1.15,
            socket_angle_deg=28.0,
            collar_protrusion_mm=10.5,
            collar_width_mm=12.0,
            target_arc_len_mm=160.0,
            # Monotonic graceful outward & swept-back Popoi silhouette (NO tip droop!)
            sweep_dx_mm=84.0,
            sweep_dy_mm=112.0,
            sweep_dz_mm=92.0,
            mid_bow_x_mm=-16.0,   # hugs gently upward near base, then sweeps cleanly outward!
            mid_arch_z_mm=11.0,   # gentle graceful arch (NO excessive hump!)
            mid_sweep_y_mm=-16.0, # smooth early backward curve matching Popoi 2014 side profile!
            tip_flick_x_mm=18.0,  # sleek outward-pointing tip matching Front concept!
            tip_droop_z_mm=+6.0,  # POSITIVE gentle lift -> zero banana claw droop!
            root_width_mm=9.4,
            max_width_mm=36.0,
            peak_width_u=0.38,
            tip_width_mm=2.6,
            root_thick_mm=7.6,
            max_thick_mm=11.4,
            peak_thick_u=0.32,
            tip_thick_mm=2.4,
            camber_mm=2.4,
            roll_base_deg=8.0,
            roll_tip_deg=22.0,
            chevron1_u_apex=0.59,
            chevron2_u_apex=0.725,
            chevron_band_du=0.066,
            chevron_slope_v=0.130,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.35,
            hollow_u_start=0.06,
            hollow_u_end=0.88,
            eva_core_edge_inset_mm=7.2,
            eva_core_u_end=0.89,
            eva_core_thick_root_mm=2.3,
            eva_core_thick_tip_mm=1.0,
            cradle_width_frac=0.56,
            cradle_u_end=0.83,
            cradle_spine_thick_mm=3.2,
            cradle_edge_thick_mm=0.90,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R03A":
        # Branch A: Pure Kink-Free Cubic Bezier — Classic Popoi Arched Sweep (faithful to Front+Side Blueprints!)
        return PopoiRoundConfig(
            round_id="R03A",
            use_bezier=True,
            bz_p1_frac=(0.16, 0.24, 0.48),
            bz_p2_frac=(0.54, 0.64, 0.88),
            band_crown_y=80.0,
            band_tilt_slope=0.19,
            band_width_mm=10.8,
            band_thick_leg_mm=3.3,
            band_thick_crown_mm=4.4,
            band_max_angle_deg=110.0,
            crown_clearance_mm=2.1,
            side_clearance_mm=1.7,
            tooth_height_mm=1.15,
            socket_angle_deg=27.0,
            collar_protrusion_mm=9.8,
            collar_width_mm=11.8,
            target_arc_len_mm=160.0,
            sweep_dx_mm=86.0,
            sweep_dy_mm=110.0,
            sweep_dz_mm=96.0,
            root_width_mm=9.2,
            max_width_mm=35.5,
            peak_width_u=0.37,
            tip_width_mm=2.3,
            root_thick_mm=7.4,
            max_thick_mm=11.0,
            peak_thick_u=0.31,
            tip_thick_mm=2.2,
            camber_mm=2.5,
            roll_base_deg=8.0,
            roll_tip_deg=20.0,
            chevron1_u_apex=0.575,
            chevron2_u_apex=0.715,
            chevron_band_du=0.070,
            chevron_slope_v=0.140,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.34,
            hollow_u_start=0.06,
            hollow_u_end=0.89,
            eva_core_edge_inset_mm=7.2,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.25,
            eva_core_thick_tip_mm=1.0,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.1,
            cradle_edge_thick_mm=0.90,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R03B":
        # Branch B: Pure Kink-Free Cubic Bezier — Sleeker Swept-Back 2014 Popoi Aero Plume (longer rear sweep, narrower silhouette!)
        return PopoiRoundConfig(
            round_id="R03B",
            use_bezier=True,
            bz_p1_frac=(0.18, 0.28, 0.50),
            bz_p2_frac=(0.58, 0.68, 0.90),
            band_crown_y=80.0,
            band_tilt_slope=0.19,
            band_width_mm=10.8,
            band_thick_leg_mm=3.3,
            band_thick_crown_mm=4.4,
            band_max_angle_deg=110.0,
            crown_clearance_mm=2.1,
            side_clearance_mm=1.7,
            tooth_height_mm=1.15,
            socket_angle_deg=26.5,
            collar_protrusion_mm=9.8,
            collar_width_mm=11.8,
            target_arc_len_mm=160.0,
            sweep_dx_mm=76.0,
            sweep_dy_mm=124.0,
            sweep_dz_mm=84.0,
            root_width_mm=9.0,
            max_width_mm=33.0,
            peak_width_u=0.35,
            tip_width_mm=2.2,
            root_thick_mm=7.2,
            max_thick_mm=10.4,
            peak_thick_u=0.30,
            tip_thick_mm=2.1,
            camber_mm=2.7,
            roll_base_deg=6.0,
            roll_tip_deg=16.0,
            chevron1_u_apex=0.585,
            chevron2_u_apex=0.725,
            chevron_band_du=0.068,
            chevron_slope_v=0.145,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.32,
            hollow_u_start=0.06,
            hollow_u_end=0.89,
            eva_core_edge_inset_mm=6.8,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.2,
            eva_core_thick_tip_mm=1.0,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.0,
            cradle_edge_thick_mm=0.90,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R04":
        # R04 Final Champion Candidate (built on R03B's +31.5-pt Side IoU win!):
        #   1. Exact flush collar seating plane (+0.22 mm hairline seam) -> 0.0000 mm^3 interference across ALL 3 editions!
        #   2. Natural blade roll (16 -> 32 deg) + fuller Popoi sweep -> fills Side profile red band while keeping sleek Front!
        #   3. Exact 160.0 mm arc length, ~15.5 g Hollow 3D PLA Tough, ~3.7 g EVA Sandwich Core, ~4.5 g EVA Underside Cradle!
        return PopoiRoundConfig(
            round_id="R04",
            use_bezier=True,
            bz_p1_frac=(0.17, 0.29, 0.50),
            bz_p2_frac=(0.56, 0.71, 0.92),
            band_crown_y=80.0,
            band_tilt_slope=0.19,
            band_width_mm=10.8,
            band_thick_leg_mm=3.3,
            band_thick_crown_mm=4.4,
            band_max_angle_deg=110.0,
            crown_clearance_mm=2.1,
            side_clearance_mm=1.7,
            tooth_height_mm=1.15,
            socket_angle_deg=26.5,
            collar_protrusion_mm=9.6,
            collar_width_mm=11.8,
            target_arc_len_mm=160.0,
            sweep_dx_mm=78.0,
            sweep_dy_mm=128.0,
            sweep_dz_mm=84.0,
            root_width_mm=9.6,
            max_width_mm=36.5,
            peak_width_u=0.35,
            tip_width_mm=2.4,
            root_thick_mm=7.6,
            max_thick_mm=11.0,
            peak_thick_u=0.30,
            tip_thick_mm=2.2,
            camber_mm=2.7,
            roll_base_deg=16.0,
            roll_tip_deg=32.0,
            chevron1_u_apex=0.585,
            chevron2_u_apex=0.725,
            chevron_band_du=0.068,
            chevron_slope_v=0.145,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.34,
            hollow_u_start=0.06,
            hollow_u_end=0.89,
            eva_core_edge_inset_mm=7.0,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.25,
            eva_core_thick_tip_mm=1.0,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.0,
            cradle_edge_thick_mm=0.90,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R05":
        # R05 — Driven directly by Dual-Tier Blind Judge (Flash + Senior Pro) Critiques on R04:
        #   1. Crisp concave crescent underside scoop in Side Profile + higher-flaring Popoi crest (peak_width_u=0.44)
        #   2. Sleek tapered collar-to-feather root transition (no abrupt bulbous flare!) + sharper outward tip
        #   3. Classic inward-curving U-horseshoe headband seated cleanly behind ear pinna (zero splayed legs, zero bumps!)
        #   4. Concept-faithful bold red-orange chevrons (u=0.52 / 0.675, generous matte-white gap & clean white tip!)
        return PopoiRoundConfig(
            round_id="R05",
            use_bezier=True,
            bz_p1_frac=(0.14, 0.25, 0.56),
            bz_p2_frac=(0.50, 0.66, 0.96),
            band_crown_y=76.5,
            band_tilt_slope=0.26,  # glides cleanly BEHIND ear pinna into mastoid groove for classic U-horseshoe curve!
            band_width_mm=10.6,
            band_thick_leg_mm=3.2,
            band_thick_crown_mm=4.3,
            band_max_angle_deg=118.0,
            crown_clearance_mm=2.0,
            side_clearance_mm=1.6,
            tooth_height_mm=1.10,
            socket_angle_deg=26.5,
            collar_protrusion_mm=9.2,
            collar_width_mm=11.0,
            target_arc_len_mm=160.0,
            sweep_dx_mm=84.0,
            sweep_dy_mm=132.0,
            sweep_dz_mm=88.0,
            root_width_mm=9.0,
            max_width_mm=37.0,
            peak_width_u=0.44,
            tip_width_mm=2.0,
            root_thick_mm=7.4,
            max_thick_mm=10.8,
            peak_thick_u=0.36,
            tip_thick_mm=2.0,
            camber_mm=2.8,
            roll_base_deg=16.0,
            roll_tip_deg=30.0,
            chevron1_u_apex=0.52,
            chevron2_u_apex=0.675,
            chevron_band_du=0.080,
            chevron_slope_v=0.138,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.34,
            hollow_u_start=0.06,
            hollow_u_end=0.89,
            eva_core_edge_inset_mm=7.0,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.25,
            eva_core_thick_tip_mm=1.0,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.0,
            cradle_edge_thick_mm=0.90,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R06":
        # R06 — User-Requested Root-Pin Ergonomics & Visual Polish on R05 Unanimous Champion:
        #   1. Move D-key pin cleanly BACK relative to the feather root (feather origin shifted -1.8 mm forward
        #      along headband normal so pin sits centered under the thicker swept belly, NEVER near front edge!)
        #   2. Terminate straight tenon flush inside the solid root (zero +6mm chimney stub!) + mathematically
        #      verify 0.0000 mm^3 pin protrusion outside smooth feather/core/cradle silhouettes!
        #   3. Smooth flush front fairing on EVA Core & EVA Cradle roots so foam lays 100% bump-free!
        return PopoiRoundConfig(
            round_id="R06",
            use_bezier=True,
            bz_p1_frac=(0.14, 0.25, 0.56),
            bz_p2_frac=(0.50, 0.66, 0.96),
            band_crown_y=76.5,
            band_tilt_slope=0.26,
            band_width_mm=10.6,
            band_thick_leg_mm=3.2,
            band_thick_crown_mm=4.3,
            band_max_angle_deg=118.0,
            crown_clearance_mm=2.0,
            side_clearance_mm=1.6,
            tooth_height_mm=1.10,
            socket_angle_deg=26.5,
            collar_protrusion_mm=9.2,
            collar_width_mm=11.0,
            target_arc_len_mm=160.0,
            sweep_dx_mm=84.0,
            sweep_dy_mm=132.0,
            sweep_dz_mm=88.0,
            root_width_mm=10.2,
            max_width_mm=37.0,
            peak_width_u=0.44,
            tip_width_mm=2.0,
            root_thick_mm=8.4,
            max_thick_mm=10.8,
            peak_thick_u=0.36,
            tip_thick_mm=2.0,
            camber_mm=2.8,
            roll_base_deg=16.0,
            roll_tip_deg=30.0,
            chevron1_u_apex=0.52,
            chevron2_u_apex=0.675,
            chevron_band_du=0.080,
            chevron_slope_v=0.138,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.34,
            hollow_u_start=0.07,
            hollow_u_end=0.89,
            eva_core_edge_inset_mm=7.0,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.25,
            eva_core_thick_tip_mm=1.0,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.0,
            cradle_edge_thick_mm=0.90,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R07":
        # R07 — Seamless Integral C2 Reinforced Root Fairing on EVA Armatures (Zero Pin Peeking, Zero Weak Neck!):
        #   1. Eliminates the separate 2-ring bolted-on gusset on Edition B1 (EVA Sandwich Core) and Edition B2
        #      (EVA Underside Cradle) completely — instead, thickens the root smoothly inside ONE continuous C2 loft
        #      from u=0.00..0.24 (~38 mm structural root zone!) so ZERO pin corners ever peek through AND the
        #      high-stress cantilever base is strong and bump-free!
        #   2. Shifts the first glue window cleanly above the reinforced root zone (u >= 0.25) so the neck is solid.
        #   3. Refines root shift (-1.35 mm) + base shoulder fairing so all 3 editions (Hollow 3D, EVA Core,
        #      EVA Cradle) have zero sharp beak overhang and zero pin protrusion!
        return PopoiRoundConfig(
            round_id="R07",
            use_bezier=True,
            bz_p1_frac=(0.14, 0.25, 0.56),
            bz_p2_frac=(0.50, 0.66, 0.96),
            band_crown_y=76.5,
            band_tilt_slope=0.26,
            band_width_mm=10.6,
            band_thick_leg_mm=3.2,
            band_thick_crown_mm=4.3,
            band_max_angle_deg=118.0,
            crown_clearance_mm=2.0,
            side_clearance_mm=1.6,
            tooth_height_mm=1.10,
            socket_angle_deg=26.5,
            collar_protrusion_mm=9.2,
            collar_width_mm=11.0,
            target_arc_len_mm=160.0,
            sweep_dx_mm=84.0,
            sweep_dy_mm=132.0,
            sweep_dz_mm=88.0,
            root_width_mm=10.4,
            max_width_mm=37.0,
            peak_width_u=0.44,
            tip_width_mm=2.0,
            root_thick_mm=8.4,
            max_thick_mm=10.8,
            peak_thick_u=0.36,
            tip_thick_mm=2.0,
            camber_mm=2.8,
            roll_base_deg=16.0,
            roll_tip_deg=30.0,
            chevron1_u_apex=0.52,
            chevron2_u_apex=0.675,
            chevron_band_du=0.080,
            chevron_slope_v=0.138,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.34,
            hollow_u_start=0.07,
            hollow_u_end=0.89,
            eva_core_edge_inset_mm=7.0,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.45,
            eva_core_thick_tip_mm=1.05,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.2,
            cradle_edge_thick_mm=0.95,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R08":
        # R08 — User-Requested 2x Rear-Widened Crown Stabilizer Headband (Anti-Torque Hold, 100% Flat-Bed Z=0!):
        #   1. Keeps behind-ear ends sleek at 10.6 mm, smoothly ramping the BACK face (+n -> toward back of head,
        #      growing UPWARD off flat Z_print=0 build plate with ZERO supports!) to 2x width (21.2 mm) across the
        #      crown bridge between & behind the two feather mount sockets (|deg| <= 30 -> tapers to 10.6 mm by ±78 deg).
        #   2. Expands mannequin clearance envelope across the full widened rear crown slab so 0.0000 mm^3 head clash
        #      is strictly guaranteed even over the rear crown apex!
        #   3. Preserves all R07 seamless integral C2 reinforced feather/EVA roots (0.0000 mm^3 socket interference!).
        return PopoiRoundConfig(
            round_id="R08",
            use_bezier=True,
            bz_p1_frac=(0.14, 0.25, 0.56),
            bz_p2_frac=(0.50, 0.66, 0.96),
            band_crown_y=76.5,
            band_tilt_slope=0.26,
            band_width_mm=10.6,
            band_crown_width_mm=21.2,   # exact 2.0x width across crown extending strictly toward BACK of head (+n)!
            band_crown_full_deg=30.0,   # full 21.2 mm across entire bridge between & behind both mount pins (±26.5 deg)
            band_crown_taper_deg=78.0,  # silky C2 ramp back down to 10.6 mm for comfy sleek behind-ear ends!
            band_thick_leg_mm=3.2,
            band_thick_crown_mm=4.3,
            band_max_angle_deg=118.0,
            crown_clearance_mm=2.0,
            side_clearance_mm=1.6,
            tooth_height_mm=1.10,
            socket_angle_deg=26.5,
            collar_protrusion_mm=9.2,
            collar_width_mm=11.0,
            target_arc_len_mm=160.0,
            sweep_dx_mm=84.0,
            sweep_dy_mm=132.0,
            sweep_dz_mm=88.0,
            root_width_mm=10.4,
            max_width_mm=37.0,
            peak_width_u=0.44,
            tip_width_mm=2.0,
            root_thick_mm=8.4,
            max_thick_mm=10.8,
            peak_thick_u=0.36,
            tip_thick_mm=2.0,
            camber_mm=2.8,
            roll_base_deg=16.0,
            roll_tip_deg=30.0,
            chevron1_u_apex=0.52,
            chevron2_u_apex=0.675,
            chevron_band_du=0.080,
            chevron_slope_v=0.138,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.34,
            hollow_u_start=0.07,
            hollow_u_end=0.89,
            eva_core_edge_inset_mm=7.0,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.45,
            eva_core_thick_tip_mm=1.05,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.2,
            cradle_edge_thick_mm=0.95,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R09":
        # R09 — True 100% Left-Right Symmetrical Single-Plane Arched Popoi Feathers (Ref-Faithful Breakthrough!):
        #   1. Zero sideways bend (`x_sock == 0` everywhere) & zero corkscrew twist (`roll == 0`) — each feather is a
        #      100% left-right symmetrical smooth stylized leaf/plume curving purely BACKWARD in its own plane!
        #      The angled curve seen in Popoi's 3/4 art comes naturally from the headband's ±35 deg outward mount angle!
        #   2. Identical interchangeable Left & Right feathers (symmetric D-key tenon, front flat face poka-yoke!).
        #   3. Zero Gaussian curvature on EVA Core & Cradle (flat 2 mm EVA wraps with ZERO wrinkles & exact 1:1 stencil!).
        #   4. Keeps R08's 2x rear-widened flat-bed headband (10.6 -> 21.2 mm) + R07's seamless integral C2 reinforced roots!
        return PopoiRoundConfig(
            round_id="R09",
            use_bezier=True,
            symmetrical_local_plane=True,
            # Pure 2D backward arch in feather's own symmetry plane (auto-scaled to exact 160.0 mm arc length!):
            # 2014 Popoi style: rises cleanly off crown, smooth graceful arch, sleek swept-back tip (no claw droop!)
            sym_p1_yz=(26.0, 62.0),
            sym_p2_yz=(86.0, 106.0),
            sym_p3_yz=(142.0, 92.0),
            band_crown_y=76.5,
            band_tilt_slope=0.26,
            band_width_mm=10.6,
            band_crown_width_mm=21.2,
            band_crown_full_deg=38.0,   # covers full crown bridge between & behind ±35 deg sockets!
            band_crown_taper_deg=80.0,
            band_thick_leg_mm=3.2,
            band_thick_crown_mm=4.3,
            band_max_angle_deg=118.0,
            crown_clearance_mm=2.0,
            side_clearance_mm=1.6,
            tooth_height_mm=1.10,
            socket_angle_deg=34.0,      # natural Popoi crown splay angle (±34 deg outward!)
            collar_protrusion_mm=9.2,
            collar_width_mm=11.0,
            target_arc_len_mm=160.0,
            root_width_mm=11.4,
            max_width_mm=50.0,          # bold 50 mm wide plump symmetrical Popoi belly!
            peak_width_u=0.40,
            tip_width_mm=2.6,
            root_thick_mm=8.4,
            max_thick_mm=9.6,           # sleek stylized leaf/feather thickness (~17-18 g hollow!)
            peak_thick_u=0.30,
            tip_thick_mm=2.2,
            camber_mm=0.0,              # pure developable zero-Gaussian-curvature surface for wrinkle-free EVA!
            roll_base_deg=0.0,          # strictly zero twist!
            roll_tip_deg=0.0,
            chevron1_u_apex=0.48,
            chevron2_u_apex=0.65,
            chevron_band_du=0.084,
            chevron_slope_v=0.155,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.32,
            hollow_u_start=0.07,
            hollow_u_end=0.89,
            eva_core_edge_inset_mm=7.5,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.45,
            eva_core_thick_tip_mm=1.05,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.2,
            cradle_edge_thick_mm=0.95,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R10":
        # R10 — User Real-Print Fit Fix: True Unisex Snug Elastic Spring Headband (100% Same Feather Attachments!):
        #   1. Fixes the R09 ear/jaw-flare balloon (+12.4 mm crown gap, 175.7 mm inner / 182.1 mm outer width) by
        #      fitting the clean anatomical skull contour over 0..92 deg and sizing as a real spring-clamping headband:
        #        * Resting inner max width: 138.0 mm (outer 143.2 mm -> -38.9 mm trimmer!)
        #        * Behind-ear horseshoe tip opening: 113.0 mm (at ±126 deg, Z=78mm behind ear roots -> -41.9 mm tighter!)
        #        * Crown inner radius: 92.2 mm (flush on crown/wig cap -> ZERO 12mm floating halo!)
        #   2. Keeps R08's 2x rear-widened anti-torque crown bridge (10.6 -> 21.2 mm across ±38 deg, tapering cleanly
        #      to 10.6 mm by ±66 deg) + supple 2.6 mm 4-wall PLA Tough spring legs (<0.52% strain on 160mm heads = 5.4x SF!).
        #   3. 100.00% IDENTICAL feather sockets, collars, D-keys, lock pins, Hollow 3D feathers, EVA cores, and Stencil!
        #      Already-printed R09 feathers snap directly into the R10 headband with zero reprint required!
        return PopoiRoundConfig(
            round_id="R10",
            use_bezier=True,
            symmetrical_local_plane=True,
            sym_p1_yz=(26.0, 62.0),
            sym_p2_yz=(86.0, 106.0),
            sym_p3_yz=(142.0, 92.0),
            band_crown_y=76.5,
            band_tilt_slope=0.26,
            band_width_mm=10.6,
            band_crown_width_mm=21.2,
            band_crown_full_deg=38.0,
            band_crown_taper_deg=66.0,  # tapers cleanly above temples so spring legs flex smoothly!
            band_thick_leg_mm=2.6,      # supple 4-wall solid PLA Tough spring legs!
            band_thick_crown_mm=4.3,    # UNCHANGED -> preserves exact 11.30 mm socket depth & +3.324 mm pin height!
            band_max_angle_deg=126.0,   # reaches behind lower ear roots (inner H=133mm, tips Z=78mm!)
            crown_clearance_mm=0.0,
            side_clearance_mm=0.0,
            snug_spring_fit=True,
            spring_scale_x=0.908,       # 138.4 mm resting inner max width (hugs 134-160+ mm heads via elastic spring!)
            spring_scale_u=1.000,       # 93.0 mm resting crown radius (broad skull dome through ±34 deg, zero socket pinch & zero halo!)
            spring_tip_inner_w_mm=114.0,
            tooth_height_mm=1.05,
            socket_angle_deg=34.0,      # UNCHANGED!
            collar_protrusion_mm=9.2,   # UNCHANGED!
            collar_width_mm=11.0,       # UNCHANGED!
            target_arc_len_mm=160.0,
            root_width_mm=11.4,
            max_width_mm=50.0,
            peak_width_u=0.40,
            tip_width_mm=2.6,
            root_thick_mm=8.4,
            max_thick_mm=9.6,
            peak_thick_u=0.30,
            tip_thick_mm=2.2,
            camber_mm=0.0,
            roll_base_deg=0.0,
            roll_tip_deg=0.0,
            chevron1_u_apex=0.48,
            chevron2_u_apex=0.65,
            chevron_band_du=0.084,
            chevron_slope_v=0.155,
            paint_groove_depth_mm=0.32,
            hollow_wall_mm=1.32,
            hollow_u_start=0.07,
            hollow_u_end=0.89,
            eva_core_edge_inset_mm=7.5,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.45,
            eva_core_thick_tip_mm=1.05,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.2,
            cradle_edge_thick_mm=0.95,
            cradle_foam_offset_mm=1.8,
        )
    elif rid == "R11":
        # R11 — Iconic Secret of Mana Remake/Classic HACCAN Popoi Hair Plumes (Full Pro Cosplay Upgrade!):
        #   1. True Hero Anime Scale (`195.0 mm` arc x `84.0 mm` belly x `23.0 mm` plump lower cushion) —
        #      matches all 4 official/remake Popoi references so feathers NEVER get swallowed by a puffy red wig!
        #   2. Forward-Facing `±40 deg` Ear-Plume Splay with Popoi's signature cheeky outward S-flick at the tip
        #      and just a gentle graceful backward poise (~38 mm) so 98% of height & all 3 stripes read straight-on!
        #   3. ZERO Skinny Post: Wide low-profile `22.0 x 14.2 mm` flat-bed collar with a beefy `16.0 x 8.4 x 12.2 mm`
        #      poka-yoke D-key blade socket (2x wider, 4x stronger!) completely swallowed inside the plump `28->84 mm`
        #      pillowy teardrop base!
        #   4. Soft sculpted anime center quill valley (pillowed two-lobe white plumage base, ZERO noisy realistic barbs)
        #      + 4 crisp `0.36 mm` V-groove boundaries for Popoi's 3 bold V-bands (Coral-Pink, Golden Yellow, Sky-Blue + White Tip)!
        #   5. Keeps R10's real-print calibrated snug elastic spring headband (`138.4 mm` inner, `114.0 mm` behind-ear tips,
        #      `93.0 mm` flush crown dome, `2.6 mm` supple spring legs, `10.6 -> 21.2 mm` 2x rear crown bridge, `0` supports)!
        return PopoiRoundConfig(
            round_id="R11",
            use_bezier=True,
            iconic_remake_plume=True,
            remake_p1_xyz=(-6.0, 10.0, 64.0),
            remake_p2_xyz=(4.0, 32.0, 144.0),
            remake_p3_xyz=(42.0, 56.0, 184.0),
            band_crown_y=76.5,
            band_tilt_slope=0.26,
            band_width_mm=10.6,
            band_crown_width_mm=21.2,
            band_crown_full_deg=46.0,   # covers full wide collar span cleanly through ±40 deg!
            band_crown_taper_deg=74.0,  # smooth taper back to 10.6 mm above ears
            band_thick_leg_mm=2.6,      # supple 4-wall solid PLA Tough spring legs
            band_thick_crown_mm=5.0,    # beefy 5.0 mm crown bridge -> thick 3.3 mm solid floor under wide socket!
            band_max_angle_deg=126.0,   # behind-ear reach (inner H=134mm, tips Z=78mm)
            crown_clearance_mm=0.0,
            side_clearance_mm=0.0,
            snug_spring_fit=True,
            spring_scale_x=0.908,       # 138.4 mm resting inner max width
            spring_scale_u=1.000,       # 93.0 mm flush crown dome (zero halo!)
            spring_tip_inner_w_mm=114.0,
            tooth_height_mm=1.05,
            # Wide Anti-Torque Blade Socket (NO skinny post!)
            socket_angle_deg=40.0,      # iconic Popoi ear-plume crown splay framing the center hair puff!
            collar_protrusion_mm=10.5,  # low-profile through-wig blade riser
            collar_width_mm=22.0,       # 2x wider tangential collar (zero wobble!)
            collar_depth_mm=14.2,       # flush at flat bed Z=0 (n=-5.3..+8.9), sits inside 21.2 mm crown!
            socket_w_mm=16.0,           # wide 16.0 mm D-key blade socket (tenon 15.6 x 8.0 mm!)
            socket_t_mm=8.4,
            socket_depth_mm=12.2,       # deep 12.2 mm engagement (3.3 mm solid crown floor!)
            socket_clearance_mm=0.20,
            pin_diam_mm=2.15,
            # Iconic Hero Popoi Plume Dimensions (195 x 84 x 23 mm)
            target_arc_len_mm=195.0,
            root_width_mm=28.0,         # wide base right on collar -> flares immediately into plump 84 mm white bulb!
            max_width_mm=84.0,
            peak_width_u=0.34,
            tip_width_mm=4.2,
            root_thick_mm=15.0,
            max_thick_mm=20.0,          # lush pillowy anime white base cushion (~44g hollow!)
            peak_thick_u=0.24,
            tip_thick_mm=2.8,
            camber_mm=0.0,              # zero Gaussian curvature -> flat 2mm EVA wraps cleanly with ZERO wrinkles!
            roll_base_deg=0.0,
            roll_tip_deg=0.0,
            quill_crease_depth_mm=1.6,  # soft pillowed two-lobe white plumage crease (zero noisy barbs!)
            # 3 Iconic Remake V-Chevron Bands: Coral-Pink (0.43..0.56), Yellow (0.56..0.65), Sky-Blue (0.65..0.76)
            chevron1_u_apex=0.495,
            chevron2_u_apex=0.705,
            chevron_band_du=0.11,
            chevron_slope_v=0.135,
            chevron_borders_u=(0.43, 0.56, 0.65, 0.76),
            paint_groove_depth_mm=0.50,
            paint_groove_half_du=0.0042,
            hollow_wall_mm=1.38,
            hollow_u_start=0.06,
            hollow_u_end=0.91,
            eva_core_edge_inset_mm=8.5,
            eva_core_u_end=0.90,
            eva_core_thick_root_mm=2.4,
            eva_core_thick_tip_mm=1.05,
            eva_core_n_windows=6,
            cradle_width_frac=0.56,
            cradle_u_end=0.84,
            cradle_spine_thick_mm=3.6,
            cradle_edge_thick_mm=1.0,
            cradle_foam_offset_mm=1.8,
            nu_feather=180,
            nv_feather=68,
        )
    raise ValueError(f"Unknown round_id: {round_id!r}")


# ---------------------------------------------------------------------------
# 2. Low-Level Manifold Helpers (Guaranteed Positive Closed Manifolds)
# ---------------------------------------------------------------------------

def _ensure_positive_manifold(verts: np.ndarray, faces: np.ndarray) -> m3d.Manifold:
    v = np.ascontiguousarray(verts, dtype=np.float32)
    f = np.ascontiguousarray(faces, dtype=np.uint32)
    m = m3d.Manifold(m3d.Mesh(vert_properties=v, tri_verts=f))
    if m.volume() < 0.0:
        f = np.ascontiguousarray(f[:, [0, 2, 1]], dtype=np.uint32)
        m = m3d.Manifold(m3d.Mesh(vert_properties=v, tri_verts=f))
    return m


def _loft_closed_rings(rings: Sequence[np.ndarray], cap_start: bool = True, cap_end: bool = True) -> m3d.Manifold:
    """Loft a sequence of (M, 3) closed rings into a watertight positive manifold."""
    n_r = len(rings)
    m = len(rings[0])
    verts_list: List[np.ndarray] = []
    if cap_start:
        verts_list.append(np.mean(rings[0], axis=0, keepdims=True))
    start_offset = 1 if cap_start else 0
    for r in rings:
        verts_list.append(np.asarray(r, dtype=np.float64))
    if cap_end:
        verts_list.append(np.mean(rings[-1], axis=0, keepdims=True))
    verts = np.vstack(verts_list)

    faces: List[List[int]] = []
    if cap_start:
        for k in range(m):
            kn = (k + 1) % m
            faces.append([0, start_offset + kn, start_offset + k])

    for i in range(n_r - 1):
        b0 = start_offset + i * m
        b1 = start_offset + (i + 1) * m
        for k in range(m):
            kn = (k + 1) % m
            faces.append([b0 + k, b0 + kn, b1 + kn])
            faces.append([b0 + k, b1 + kn, b1 + k])

    if cap_end:
        top_idx = len(verts) - 1
        last_b = start_offset + (n_r - 1) * m
        for k in range(m):
            kn = (k + 1) % m
            faces.append([top_idx, last_b + k, last_b + kn])

    return _ensure_positive_manifold(verts, np.asarray(faces, dtype=np.uint32))


def _transform_manifold(m: m3d.Manifold, mat4: np.ndarray) -> m3d.Manifold:
    """Apply 4x4 affine transform `mat4` to a Manifold (expects 3x4 row-major)."""
    return m.transform(mat4[:3, :].tolist())


def _mirror_x_manifold(m: m3d.Manifold) -> m3d.Manifold:
    """Exact mirror across X = 0 preserving outward winding."""
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties, dtype=np.float32).copy()
    f = np.asarray(mesh.tri_verts, dtype=np.uint32).copy()
    v[:, 0] = -v[:, 0]
    f = np.ascontiguousarray(f[:, [0, 2, 1]], dtype=np.uint32)
    return _ensure_positive_manifold(v, f)


def _extrude_poly_2d(poly: Sequence[Tuple[float, float]], z0: float, z1: float) -> m3d.Manifold:
    pts = [(float(x), float(y)) for x, y in poly]
    area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area2 < 0:
        pts = list(reversed(pts))
    cs = m3d.CrossSection([pts])
    ext = m3d.Manifold.extrude(cs, float(z1 - z0))
    if abs(z0) > 1e-9:
        ext = ext.translate([0.0, 0.0, float(z0)])
    return ext


def _d_key_poly(w: float, t: float, chamfer: float = 1.0, n_arc: int = 12) -> List[Tuple[float, float]]:
    """
    Poka-yoke asymmetric stadium / D-key cross-section centered at (0, 0):
      - X axis: tangential width `w` (symmetric left-right)
      - Y axis: band thickness `t`:
          - Front side (-Y): crisp flat chamfered key face so feathers can NEVER be inserted backward!
          - Back side (+Y): smooth rounded semicircular arc
    """
    hw = 0.5 * w
    ht = 0.5 * t
    r = min(ht * 0.92, hw * 0.45)
    pts: List[Tuple[float, float]] = []
    # Front-left chamfered corner (-hw, -ht) -> front flat face -> front-right corner (+hw, -ht)
    c = min(chamfer, hw * 0.35, ht * 0.45)
    pts.append((-hw, -ht + c))
    pts.append((-hw + c, -ht))
    pts.append((hw - c, -ht))
    pts.append((hw, -ht + c))
    # Back-right rounded corner
    cx_r, cy_b = hw - r, ht - r
    for k in range(n_arc + 1):
        ang = 0.0 + 0.5 * math.pi * (k / n_arc)
        pts.append((cx_r + r * math.cos(ang), cy_b + r * math.sin(ang)))
    # Back-left rounded corner
    cx_l = -hw + r
    for k in range(n_arc + 1):
        ang = 0.5 * math.pi + 0.5 * math.pi * (k / n_arc)
        pts.append((cx_l + r * math.cos(ang), cy_b + r * math.sin(ang)))
    return pts


def _rounded_rect_poly(w: float, h: float, r: float, n_arc: int = 8) -> List[Tuple[float, float]]:
    hw, hh = 0.5 * w, 0.5 * h
    rr = min(r, hw * 0.95, hh * 0.95)
    corners = [
        (hw - rr, -hh + rr, -0.5 * math.pi, 0.0),
        (hw - rr, hh - rr, 0.0, 0.5 * math.pi),
        (-hw + rr, hh - rr, 0.5 * math.pi, math.pi),
        (-hw + rr, -hh + rr, math.pi, 1.5 * math.pi),
    ]
    pts: List[Tuple[float, float]] = []
    for cx, cy, a0, a1 in corners:
        for k in range(n_arc + 1):
            a = a0 + (a1 - a0) * (k / n_arc)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def _batch_union(parts: Sequence[m3d.Manifold]) -> m3d.Manifold:
    valid = [p for p in parts if p is not None and not p.is_empty()]
    if not valid:
        return m3d.Manifold()
    if len(valid) == 1:
        return valid[0]
    return m3d.Manifold.batch_boolean(valid, m3d.OpType.Add)


def _batch_diff(base: m3d.Manifold, cutters: Sequence[m3d.Manifold]) -> m3d.Manifold:
    valid = [c for c in cutters if c is not None and not c.is_empty()]
    if not valid:
        return base
    u = valid[0] if len(valid) == 1 else m3d.Manifold.batch_boolean(valid, m3d.OpType.Add)
    return base - u


# ---------------------------------------------------------------------------
# 3. Exact Mannequin Coronal Headband Plane & Clearance Envelope
# ---------------------------------------------------------------------------

class HeadbandCoronalPlane:
    """
    Defines the tilted coronal headband plane anchored directly to `Adult_Cosplay_Head_Mannequin_mm.stl`:
      Plane origin: O = (0, y_at_cz, cz) with cz = 118.0 mm
      Local frame (e_x, e_u, e_n):
        - e_x = (1, 0, 0)                      (Left +X)
        - e_u = (0, -sin(tilt), cos(tilt))     (Upward toward crown along headband plane)
        - e_n = (0, cos(tilt), sin(tilt))      (Normal to headband plane, pointing backward +Y)
      Because every point on the headband lives cleanly in this plane with uniform axial thickness
      along `e_n`, rotating the finished headband by `-tilt` around X lays it 100% FLAT on Z = 0!
    """

    def __init__(self, cfg: PopoiRoundConfig, head_mesh: trimesh.Trimesh):
        self.cfg = cfg
        self.tilt_rad = math.atan(cfg.band_tilt_slope)
        self.cz = 118.0
        self.cy = cfg.band_crown_y + (208.0 - self.cz) * cfg.band_tilt_slope
        self.origin = np.array([0.0, self.cy, self.cz], dtype=np.float64)
        st, ct = math.sin(self.tilt_rad), math.cos(self.tilt_rad)
        self.e_x = np.array([1.0, 0.0, 0.0], dtype=np.float64)
        self.e_u = np.array([0.0, -st, ct], dtype=np.float64)
        self.e_n = np.array([0.0, ct, st], dtype=np.float64)

        # Project ALL mannequin vertices across the full front-to-back headband slab into (lx, lu, ln)
        # so our inner radius strictly dominates EVERY vertex (including rear-widened crown apex & ears)!
        rel = np.asarray(head_mesh.vertices, dtype=np.float64) - self.origin
        lx = rel @ self.e_x
        lu = rel @ self.e_u
        ln = rel @ self.e_n
        hw = 0.5 * cfg.band_width_mm
        max_w = max(cfg.band_width_mm, cfg.band_crown_width_mm)
        ln_min = -(hw + 4.5)
        ln_max = (max_w - hw) + 4.5
        mask = (ln >= ln_min) & (ln <= ln_max)
        pts_x = lx[mask]
        pts_u = lu[mask]
        pts_ln = ln[mask]
        pts_ang = np.degrees(np.arctan2(pts_x, pts_u))  # 0 = crown +u, +90 = +x left, -90 = -x right
        pts_r = np.hypot(pts_x, pts_u)

        # Sample strictly dominating symmetric envelope in 2-degree bins, respecting local rear width!
        ang_grid = np.linspace(-135.0, 135.0, 136)
        r_raw = np.zeros_like(ang_grid)
        for i, a in enumerate(ang_grid):
            local_w = self.width_at_angle(a)
            local_ln_max = (local_w - hw) + 3.5
            bin_m = (np.abs(pts_ang - a) <= 2.8) & (pts_ln <= local_ln_max)
            r_raw[i] = float(pts_r[bin_m].max()) if np.any(bin_m) else 78.0
        # Enforce strict left-right symmetry (take max of +a and -a)
        r_sym = np.maximum(r_raw, r_raw[::-1])

        if cfg.snug_spring_fit:
            # R10+ True Unisex Elastic Spring-Clamping Headband:
            # Fit the clean anatomical human skull profile strictly over 0..92 deg in the exact central slab
            # (completely immune to lower-ear/neck polar flare at 115-125 deg!), then scale to universal
            # adult spring-fit width & add a smooth C2 behind-ear horseshoe hug!
            ang_fit = np.linspace(0.0, 92.0, 47)
            r_clean = np.zeros_like(ang_fit)
            for i_f, a_f in enumerate(ang_fit):
                m_c = (np.abs(np.abs(pts_ang) - a_f) <= 2.5) & (pts_ln >= -hw) & (pts_ln <= +hw)
                r_clean[i_f] = float(pts_r[m_c].max()) if np.any(m_c) else 76.0
            rad_f = np.radians(ang_fit)
            X_clean = np.column_stack([np.ones_like(rad_f), np.cos(rad_f), np.cos(2.0 * rad_f)])
            coef_c, _, _, _ = np.linalg.lstsq(X_clean, r_clean, rcond=None)

            a_abs = np.abs(ang_grid)
            a_cl = np.minimum(a_abs, 90.0)
            rad_cl = np.radians(a_cl)
            r_sk = coef_c[0] + coef_c[1] * np.cos(rad_cl) + coef_c[2] * np.cos(2.0 * rad_cl)
            # Keep broad anatomical skull dome through +-34 deg (zero pinch under stiff crown sockets!),
            # then smoothly curve the supple 2.6 mm legs inward down to spring_scale_x!
            t_b = np.clip((a_cl - 20.0) / 62.0, 0.0, 1.0)
            s_blend = t_b * t_b * (3.0 - 2.0 * t_b)
            r_scaled = r_sk * (cfg.spring_scale_u * (1.0 - s_blend) + cfg.spring_scale_x * s_blend)

            max_a = cfg.band_max_angle_deg
            r_tip_target = (0.5 * cfg.spring_tip_inner_w_mm) / math.sin(math.radians(max_a))
            t_h = np.clip((a_abs - 82.0) / max(1e-6, max_a - 82.0), 0.0, 1.0)
            s_h = t_h * t_h * (3.0 - 2.0 * t_h)
            r_dom = r_scaled * (1.0 - s_h) + r_tip_target * s_h
        elif cfg.round_id.upper() in ("R05", "R06", "R07", "R08", "R09"):
            # Classic inward-curving U-horseshoe oval behind the ears (strictly convex, ZERO outward leg splay!):
            # Model as pure vertical-axis super-ellipse centered slightly below crown (`u_shift = -8`) so
            # legs curve naturally INWARD below ang=85 deg while strictly clearing EVERY head vertex!
            rad_g = np.radians(ang_grid)
            # Fit clean 2-term vertical oval (a0 + a1*cos(a) + a2*cos(2a)) over crown-to-temple [-95, 95]
            # where skull is cleanest; then hold inward curve cleanly down to +-125 deg!
            X_fit = np.column_stack([
                np.ones_like(rad_g),
                np.cos(rad_g),
                np.cos(2.0 * rad_g),
            ])
            fit_mask = np.abs(ang_grid) <= 118.0
            coef, _, _, _ = np.linalg.lstsq(X_fit[fit_mask], r_sym[fit_mask], rcond=None)
            r_oval = X_fit @ coef
            # Enforce gentle inward horseshoe taper beyond |ang| > 88 deg (prevent outward splay!)
            extra_ang = np.maximum(0.0, np.abs(ang_grid) - 88.0) / 30.0
            # Keep x = r*sin(a) gently tapering inward below ear level while dominating actual head vertices!
            r_tapered = r_oval - 5.5 * (extra_ang ** 1.6)
            deficit = float(np.max(r_sym[fit_mask] - r_tapered[fit_mask]))
            r_dom = r_tapered + max(0.0, deficit) + 0.25
        elif cfg.round_id != "R01":
            # Smooth convex horseshoe fit (ZERO ear-kink S-wiggles!) strictly dominating all head vertices!
            # Fit a sleek 4-term even cosine/polynomial super-ellipse envelope over [-115, 115] deg
            rad_g = np.radians(ang_grid)
            # Basis: [1, cos(a), cos(2a), sin^2(a)*sin^2(a)] for smooth real-headband oval arch!
            X_fit = np.column_stack([
                np.ones_like(rad_g),
                np.cos(rad_g),
                np.cos(2.0 * rad_g),
                np.cos(3.0 * rad_g),
            ])
            fit_mask = np.abs(ang_grid) <= 112.0
            coef, _, _, _ = np.linalg.lstsq(X_fit[fit_mask], r_sym[fit_mask], rcond=None)
            r_oval = X_fit @ coef
            # Push the smooth oval outward by the exact worst-case deficit so it strictly clears EVERY vertex
            # with ZERO wavy S-kinks!
            deficit = float(np.max(r_sym[fit_mask] - r_oval[fit_mask]))
            r_dom = r_oval + max(0.0, deficit) + 0.25
        else:
            # Smooth gently while staying strictly >= raw envelope everywhere!
            kernel = np.array([0.12, 0.22, 0.32, 0.22, 0.12])
            r_smooth = np.convolve(np.pad(r_sym, 2, mode="edge"), kernel, mode="valid")
            r_dom = np.maximum(r_smooth, r_sym)
            r_dom2 = np.convolve(np.pad(r_dom, 2, mode="edge"), kernel, mode="valid")
            r_dom = np.maximum(r_dom2, r_sym) + 0.15
        self.r_spline = CubicSpline(ang_grid, r_dom, bc_type="natural")

    def width_at_angle(self, deg: np.ndarray | float) -> np.ndarray:
        """
        Front-to-back headband width at coronal angle `deg`:
          - Front face stays flat at `n = -0.5 * band_width_mm` (Z_print = 0.000!)
          - Back face sits at `n = -0.5 * band_width_mm + width_at_angle(deg)` (growing strictly toward +n / BACK of head!)
          - Across |deg| <= band_crown_full_deg: full `band_crown_width_mm` (2x width = 21.2 mm!)
          - Smoothly tapers via C2 smoothstep down to `band_width_mm` (10.6 mm) by |deg| >= band_crown_taper_deg.
        """
        a = np.abs(np.asarray(deg, dtype=np.float64))
        w_base = self.cfg.band_width_mm
        w_crown = max(w_base, self.cfg.band_crown_width_mm)
        if w_crown <= w_base + 1e-6:
            return np.full_like(a, w_base, dtype=np.float64)
        span = max(1e-6, self.cfg.band_crown_taper_deg - self.cfg.band_crown_full_deg)
        t = np.clip((a - self.cfg.band_crown_full_deg) / span, 0.0, 1.0)
        s = 1.0 - (t * t * (3.0 - 2.0 * t))
        return w_base + (w_crown - w_base) * s

    def inner_radius(self, deg: np.ndarray | float) -> np.ndarray:
        a = np.asarray(deg, dtype=np.float64)
        base = self.r_spline(np.clip(a, -132.0, 132.0))
        # Taper clearance from crown_clearance_mm (at 0 deg) to side_clearance_mm (at >=75 deg)
        t = np.clip(np.abs(a) / 75.0, 0.0, 1.0)
        clr = self.cfg.crown_clearance_mm * (1.0 - t) + self.cfg.side_clearance_mm * t
        return base + clr

    def thickness(self, deg: np.ndarray | float) -> np.ndarray:
        a = np.asarray(deg, dtype=np.float64)
        # Crown reinforcement zone around sockets (tracks band_crown_full_deg cleanly!)
        crown_hold = max(34.0, self.cfg.band_crown_full_deg - 1.0)
        s = np.clip(1.0 - (np.abs(a) - crown_hold) / 18.0, 0.0, 1.0)
        s = s * s * (3.0 - 2.0 * s)
        # Slight smooth taper near the behind-ear end tips (|deg| > 94 deg)
        tip_t = np.clip((np.abs(a) - 92.0) / (self.cfg.band_max_angle_deg - 92.0), 0.0, 1.0)
        base_t = self.cfg.band_thick_leg_mm + (self.cfg.band_thick_crown_mm - self.cfg.band_thick_leg_mm) * s
        return base_t * (1.0 - 0.18 * tip_t * tip_t)

    def local_to_world(self, lx: np.ndarray, lu: np.ndarray, ln: np.ndarray) -> np.ndarray:
        return (
            self.origin[None, :]
            + np.asarray(lx)[:, None] * self.e_x[None, :]
            + np.asarray(lu)[:, None] * self.e_u[None, :]
            + np.asarray(ln)[:, None] * self.e_n[None, :]
        )

    def plane_to_world_mat4(self) -> np.ndarray:
        """4x4 matrix mapping headband local coords (x, u, n) -> world (X, Y, Z)."""
        M = np.eye(4, dtype=np.float64)
        M[:3, 0] = self.e_x
        M[:3, 1] = self.e_u
        M[:3, 2] = self.e_n
        M[:3, 3] = self.origin
        return M

    def world_to_flat_print_mat4(self) -> np.ndarray:
        """
        4x4 matrix mapping world (X, Y, Z) -> flat print bed coords where headband lies
        horizontally in XY with its flat side resting squarely on Z = 0!
        """
        M_inv = np.linalg.inv(self.plane_to_world_mat4())
        # In local coords: x in [-85, 85], u in [-30, 95], n in [-W/2, +W/2]
        # Shift n by +W/2 so min_z = 0.000!
        T = np.eye(4, dtype=np.float64)
        T[2, 3] = 0.5 * self.cfg.band_width_mm
        return T @ M_inv

    def collar_n_bounds(self) -> Tuple[float, float, float]:
        """Returns `(n_front, n_back, n_center)` for the flat-bed crown socket collar."""
        hw = 0.5 * self.cfg.band_width_mm
        col_d = self.cfg.collar_depth_mm if self.cfg.collar_depth_mm > 0.0 else self.cfg.band_width_mm
        n0 = -hw
        n1 = -hw + col_d
        return n0, n1, 0.5 * (n0 + n1)

    def socket_frame_local(self, side: int = 1) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Returns `(base_pt, rad_dir, tan_dir, norm_dir)` in headband local `(x, u, n)` coords
        for the Left (`side=+1`) or Right (`side=-1`) crown socket collar!
          - `base_pt`: point on the outer band rim at `side * socket_angle_deg`, centered on collar `n`
          - `rad_dir`: outward radial unit vector along collar axis (in x-u plane)
          - `tan_dir`: tangential unit vector along headband arc (in x-u plane)
          - `norm_dir`: `+n` (backward normal to headband plane)
        """
        ang_deg = side * self.cfg.socket_angle_deg
        rad = math.radians(ang_deg)
        r_out = float(self.inner_radius(ang_deg)) + float(self.thickness(ang_deg))
        _, _, n_center = self.collar_n_bounds()
        base_pt = np.array([r_out * math.sin(rad), r_out * math.cos(rad), n_center], dtype=np.float64)
        rad_dir = np.array([math.sin(rad), math.cos(rad), 0.0], dtype=np.float64)
        # Tangential direction pointing outward-downward along side
        tan_dir = np.array([math.cos(rad), -math.sin(rad), 0.0], dtype=np.float64)
        norm_dir = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        return base_pt, rad_dir, tan_dir, norm_dir


# ---------------------------------------------------------------------------
# 4. Shared Plain Hidden Under-Wig Headband Builder
# ---------------------------------------------------------------------------

def build_hidden_headband(
    cfg: PopoiRoundConfig, plane: HeadbandCoronalPlane
) -> Tuple[m3d.Manifold, Dict[str, float]]:
    """
    Build the plain hidden under-wig headband in LOCAL plane coords `(x, u, n)`,
    then transform into WORLD mannequin space!
    """
    max_ang = cfg.band_max_angle_deg
    n_arc = 180
    angs = np.linspace(-max_ang, max_ang, n_arc)
    r_in = plane.inner_radius(angs)
    thk = plane.thickness(angs)
    r_out = r_in + thk

    # 2D headband arch profile in (x, u) plane with smoothly rounded comfort behind-ear tips!
    outer_pts = [(float(r * math.sin(math.radians(a))), float(r * math.cos(math.radians(a)))) for a, r in zip(angs, r_out)]
    inner_pts = [(float(r * math.sin(math.radians(a))), float(r * math.cos(math.radians(a)))) for a, r in zip(angs[::-1], r_in[::-1])]

    # Add rounded semicircular ear-tip caps at both ends (+max_ang and -max_ang)
    def _tip_cap(ang_deg: float, r_i: float, r_o: float, flip: bool) -> List[Tuple[float, float]]:
        rad = math.radians(ang_deg)
        rc = 0.5 * (r_i + r_o)
        rt = 0.5 * (r_o - r_i)
        cx, cu = rc * math.sin(rad), rc * math.cos(rad)
        # Radial unit (sin, cos), tangential unit (+cos, -sin)
        er = np.array([math.sin(rad), math.cos(rad)])
        et = np.array([math.cos(rad), -math.sin(rad)]) * (1.0 if not flip else -1.0)
        pts = []
        for k in range(1, 10):
            phi = math.pi * (k / 10.0)
            p = np.array([cx, cu]) + rt * (math.cos(phi) * er + math.sin(phi) * et)
            pts.append((float(p[0]), float(p[1])))
        return pts

    cap_pos = _tip_cap(max_ang, float(r_in[-1]), float(r_out[-1]), flip=False)
    cap_neg = _tip_cap(-max_ang, float(r_in[0]), float(r_out[0]), flip=True)
    # Reverse cap_neg so winding stays continuous inner->outer
    poly_band = outer_pts + cap_pos + inner_pts + list(reversed(cap_neg))

    hw = 0.5 * cfg.band_width_mm
    w_crown = max(cfg.band_width_mm, cfg.band_crown_width_mm)

    if w_crown > cfg.band_width_mm + 1e-6:
        # Build flat-front (`n = -hw`, Z_print = 0!) variable-rear-width headband directly as a silky
        # closed loft along `angs` so the rear surface (+n) rises smoothly from `10.6 mm` at behind-ear
        # ends up to `21.2 mm` (2.0x!) across the crown bridge — ZERO overhang, ZERO supports, 100% watertight!
        # Construct smooth closed cross-section rings around the entire horseshoe from -max_ang to +max_ang
        # including rounded comfort end-tips!
        band_rings: List[np.ndarray] = []
        n_prof = 28  # points around rectangular-beveled band cross-section (flat at n = -hw!)

        def _band_section_ring(ang_deg: float, r_i: float, r_o: float, w_local: float) -> np.ndarray:
            rad = math.radians(ang_deg)
            er = np.array([math.sin(rad), math.cos(rad), 0.0])
            en = np.array([0.0, 0.0, 1.0])
            n_front = -hw
            n_back = -hw + w_local
            cham = 0.75  # subtle comfort chamfer on rear edges ONLY (keep front face 100% flat on Z_print=0!)
            # Ordered CCW around (r, n) cross-section:
            # Start inner-front -> outer-front -> outer-back-cham -> inner-back-cham
            # Subdivide smoothly into exact n_prof=28 points so all rings match 1:1!
            dr = r_o - r_i
            corners = [
                (r_i, n_front),
                (r_o, n_front),
                (r_o, n_back - cham),
                (r_o - min(cham, 0.28 * dr), n_back),
                (r_i + min(cham, 0.28 * dr), n_back),
                (r_i, n_back - cham),
            ]
            # Sample uniformly along the 6 segments (counts sum to 28)
            seg_counts = [5, 8, 2, 3, 2, 8]
            pts_rn = []
            for idx_c in range(len(corners)):
                p_a = corners[idx_c]
                p_b = corners[(idx_c + 1) % len(corners)]
                cnt = seg_counts[idx_c]
                for k in range(cnt):
                    f = k / cnt
                    pts_rn.append((p_a[0] + f * (p_b[0] - p_a[0]), p_a[1] + f * (p_b[1] - p_a[1])))
            ring = np.zeros((len(pts_rn), 3), dtype=np.float64)
            for k, (rv, nv) in enumerate(pts_rn):
                ring[k] = rv * er + nv * en
            return ring

        # Add softly rounded behind-ear end-cap rings at -max_ang and +max_ang (3 shrinking tapered rings each!)
        def _rounded_end_rings(ang_deg: float, r_i: float, r_o: float, w_local: float, sign_dir: float) -> List[np.ndarray]:
            rad = math.radians(ang_deg)
            rc = 0.5 * (r_i + r_o)
            rt = 0.5 * (r_o - r_i)
            et = np.array([math.cos(rad), -math.sin(rad), 0.0]) * sign_dir
            out_r = []
            for phi in (0.35, 0.72, 1.05):
                # Pull radially inward slightly as tip rounds out tangentially
                dr_s = rt * math.cos(phi)
                push = rt * math.sin(phi)
                ring = _band_section_ring(ang_deg, rc - dr_s, rc + dr_s, w_local)
                ring = ring + push * et[None, :]
                out_r.append(ring)
            return out_r

        end_neg = list(reversed(_rounded_end_rings(-max_ang, float(r_in[0]), float(r_out[0]), float(plane.width_at_angle(-max_ang)), -1.0)))
        end_pos = _rounded_end_rings(max_ang, float(r_in[-1]), float(r_out[-1]), float(plane.width_at_angle(max_ang)), +1.0)
        for r_end in end_neg:
            band_rings.append(r_end)
        for a, ri, ro in zip(angs, r_in, r_out):
            band_rings.append(_band_section_ring(float(a), float(ri), float(ro), float(plane.width_at_angle(float(a)))))
        for r_end in end_pos:
            band_rings.append(r_end)
        band_solid = _loft_closed_rings(band_rings, cap_start=True, cap_end=True)
    else:
        band_solid = _extrude_poly_2d(poly_band, -hw, +hw)

    # Subtle rounded anti-slip inner wig-cap grip micro-teeth along ±16..±68 deg (stays >= 0.7 mm off scalp!)
    # On rear-widened crown headbands (R08+), extend teeth smoothly back along the wider rear crown too!
    teeth: List[m3d.Manifold] = []
    tooth_angles = list(np.linspace(18.0, 66.0, 9)) + list(np.linspace(-66.0, -18.0, 9))
    if w_crown > cfg.band_width_mm + 1e-6:
        # Add 3 gentle central rear crown grip teeth between the pins (-10, 0, +10 deg) in the rear pad zone!
        tooth_angles = tooth_angles + [-10.0, 0.0, 10.0]
    for ta in tooth_angles:
        rad = math.radians(ta)
        ri = float(plane.inner_radius(ta))
        er = np.array([math.sin(rad), math.cos(rad)])
        et = np.array([math.cos(rad), -math.sin(rad)])
        center = (ri + 0.55) * er
        t_poly = []
        pts_local = [
            (-1.9, +0.9),
            (+1.9, +0.9),
            (+1.15, -cfg.tooth_height_mm * 0.78),
            (+0.45, -cfg.tooth_height_mm),
            (-0.45, -cfg.tooth_height_mm),
            (-1.15, -cfg.tooth_height_mm * 0.78),
        ]
        for st_v, sr_v in pts_local:
            p = center + st_v * et + sr_v * er
            t_poly.append((float(p[0]), float(p[1])))
        w_ta = float(plane.width_at_angle(ta))
        # Stay cleanly recessed 2.2 mm from both front and back edges -> zero overhang, silky edges!
        teeth.append(_extrude_poly_2d(t_poly, -hw + 2.2, -hw + w_ta - 2.2))

    # Build the two slender crown socket collars (in headband local plane so they print 100% FLAT!)
    collars: List[m3d.Manifold] = []
    cutters: List[m3d.Manifold] = []
    for side in (-1, +1):
        base_pt, rad_dir, tan_dir, norm_dir = plane.socket_frame_local(side)
        ang_deg = side * cfg.socket_angle_deg
        r_i = float(plane.inner_radius(ang_deg))
        r_o = r_i + float(plane.thickness(ang_deg))

        # Smooth curved-root collar boss in (x, u) plane:
        # Both fillet shoulders land DIRECTLY onto the headband's true curved outer rim (ZERO overhanging corner!),
        # and the buried base traces the exact curved band midline arc cleanly inside the wall!
        c_w_top = cfg.collar_width_mm
        c_h = cfg.collar_protrusion_mm
        half_ang_rad = math.atan2(0.5 * c_w_top, max(40.0, r_o))
        d_ang_deg = math.degrees(half_ang_rad) + 3.8  # sleek ~5.5 mm curved fillet skirt hugging outer band rim

        def _band_pt(a_d: float, r_frac_from_in: float) -> np.ndarray:
            rr = float(plane.inner_radius(a_d)) + r_frac_from_in * float(plane.thickness(a_d))
            ar = math.radians(a_d)
            return np.array([rr * math.sin(ar), rr * math.cos(ar)], dtype=np.float64)

        def _cubic_pts(q0: np.ndarray, q1: np.ndarray, q2: np.ndarray, q3: np.ndarray, n_s: int = 8) -> List[Tuple[float, float]]:
            out = []
            for k in range(n_s + 1):
                t = k / n_s
                om = 1.0 - t
                pt = (om ** 3) * q0 + 3.0 * (om ** 2) * t * q1 + 3.0 * om * (t ** 2) * q2 + (t ** 3) * q3
                out.append((float(pt[0]), float(pt[1])))
            return out

        # Positive-tan side sits at ang_deg + d_ang_deg; negative-tan side sits at ang_deg - d_ang_deg!
        a_pos = ang_deg + d_ang_deg
        a_neg = ang_deg - d_ang_deg
        # Fillet anchors on actual curved outer band surface (tucked 0.25 mm inside r_out for seamless union)
        p_foot_pos = _band_pt(a_pos, 0.95)
        p_foot_neg = _band_pt(a_neg, 0.95)
        # Collar shoulder & mouth chamfer corners in (x, u)
        p_sh_pos = base_pt[:2] + (c_h - 0.9) * rad_dir[:2] + 0.5 * c_w_top * tan_dir[:2]
        p_top_pos = base_pt[:2] + c_h * rad_dir[:2] + (0.5 * c_w_top - 0.65) * tan_dir[:2]
        p_top_neg = base_pt[:2] + c_h * rad_dir[:2] - (0.5 * c_w_top - 0.65) * tan_dir[:2]
        p_sh_neg = base_pt[:2] + (c_h - 0.9) * rad_dir[:2] - 0.5 * c_w_top * tan_dir[:2]
        # Smooth tangent-guided Bezier fillets from curved band rim up to straight collar flanks
        p_mid_pos_1 = base_pt[:2] + 0.8 * rad_dir[:2] + (0.5 * c_w_top + 2.2) * tan_dir[:2]
        p_mid_pos_2 = base_pt[:2] + (0.45 * c_h) * rad_dir[:2] + (0.5 * c_w_top + 0.35) * tan_dir[:2]
        p_mid_neg_1 = base_pt[:2] + 0.8 * rad_dir[:2] - (0.5 * c_w_top + 2.2) * tan_dir[:2]
        p_mid_neg_2 = base_pt[:2] + (0.45 * c_h) * rad_dir[:2] - (0.5 * c_w_top + 0.35) * tan_dir[:2]

        # Trace polygon: pos_foot -> fillet up -> top_pos -> top_neg -> fillet down -> neg_foot -> curved midline back!
        flank_pos = _cubic_pts(p_foot_pos, p_mid_pos_1, p_mid_pos_2, p_sh_pos, n_s=8)
        flank_neg = list(reversed(_cubic_pts(p_foot_neg, p_mid_neg_1, p_mid_neg_2, p_sh_neg, n_s=8)))
        root_arc = [
            (float(pt[0]), float(pt[1]))
            for pt in (_band_pt(float(a_v), 0.42) for a_v in np.linspace(a_neg, a_pos, 12))
        ]
        c_pts_2d = (
            flank_pos
            + [(float(p_top_pos[0]), float(p_top_pos[1])), (float(p_top_neg[0]), float(p_top_neg[1]))]
            + flank_neg
            + root_arc
        )
        col_n0, col_n1, col_nc = plane.collar_n_bounds()
        collar_m = _extrude_poly_2d(c_pts_2d, col_n0, col_n1)
        collars.append(collar_m)

        # Poka-yoke blind D-key socket bore oriented along rad_dir!
        # Build D-key prism in its own frame (local_x = tan_dir, local_y = norm_dir, local_z = rad_dir)
        # Note: Keep mirror-consistent D-key orientation: flat chamfer always faces FRONT (-norm_dir = -Y)!
        sock_poly = _d_key_poly(cfg.socket_w_mm, cfg.socket_t_mm, chamfer=1.15)
        # Lead-in chamfer at socket mouth (+0.45 mm wider over top 1.4 mm for effortless insertion!)
        sock_mouth = _d_key_poly(cfg.socket_w_mm + 0.90, cfg.socket_t_mm + 0.90, chamfer=1.35)
        # Construct lofted blind socket cavity from bottom to mouth + extra +2 mm air clearance above
        z_bot = c_h - cfg.socket_depth_mm
        # Safety check: ensure solid floor >= 2.2 mm above inner band surface!
        min_z_bot = -(r_o - r_i) + 2.2
        z_bot = max(z_bot, min_z_bot)
        # Extrude main socket + mouth chamfer
        sock_main = _extrude_poly_2d(sock_poly, z_bot, c_h + 2.0)
        sock_lead = _extrude_poly_2d(sock_mouth, c_h - 1.0, c_h + 2.0)
        sock_local = _batch_union([sock_main, sock_lead])

        # Map socket frame -> headband local frame:
        #   sock X -> side * tan_dir (so Left & Right are exact mirrors!)
        #   sock Y -> norm_dir (+n = back; -n = front flat chamfer!)
        #   sock Z -> rad_dir
        M_sock = np.eye(4, dtype=np.float64)
        M_sock[:3, 0] = side * tan_dir
        M_sock[:3, 1] = norm_dir
        M_sock[:3, 2] = rad_dir
        M_sock[:3, 3] = base_pt
        cutters.append(_transform_manifold(sock_local, M_sock))

        # Transverse Ø2.15 mm filament lock-pin through-hole (runs along norm_dir -> VERTICAL on print bed!)
        pin_h = z_bot + 0.48 * (c_h - z_bot)
        pin_center = base_pt + pin_h * rad_dir
        pin_cyl = m3d.Manifold.cylinder((col_n1 - col_n0) + 4.0, 0.5 * cfg.pin_diam_mm, 0.5 * cfg.pin_diam_mm, 28, True)
        pin_cyl = pin_cyl.translate([float(pin_center[0]), float(pin_center[1]), float(col_nc)])
        cutters.append(pin_cyl)

    # Hidden bobby-pin / wig-stitch anchor eyelets near ±58 deg along headband legs (vertical on print bed!)
    # In R05+, keep outer headband legs 100% smooth & bump-free (no external side holes — use clean subtle
    # recessed stitch slots tucked along the inner leg face only if needed; teeth already grip the wig cap!).
    if cfg.round_id.upper() not in ("R05", "R06", "R07", "R08", "R09", "R10", "R11"):
        for side in (-1, +1):
            for ea_sub in (side * 54.0, side * 62.0):
                r_s = math.radians(ea_sub)
                rm = float(plane.inner_radius(ea_sub)) + 0.5 * float(plane.thickness(ea_sub))
                hx, hu = rm * math.sin(r_s), rm * math.cos(r_s)
                hole = m3d.Manifold.cylinder(cfg.band_width_mm + 4.0, 0.85, 0.85, 24, True)
                hole = hole.translate([float(hx), float(hu), 0.0])
                cutters.append(hole)

    hb_local = _batch_diff(_batch_union([band_solid] + teeth + collars), cutters)
    hb_world = _transform_manifold(hb_local, plane.plane_to_world_mat4())

    info = {
        "band_width_mm": cfg.band_width_mm,
        "band_crown_width_mm": max(cfg.band_width_mm, cfg.band_crown_width_mm),
        "inner_crown_r_mm": round(float(plane.inner_radius(0.0)), 1),
        "inner_max_width_mm": round(float(2.0 * np.max(r_in * np.sin(np.radians(np.abs(angs))))), 1),
        "inner_tip_opening_mm": round(float(2.0 * r_in[-1] * math.sin(math.radians(max_ang))), 1),
        "outer_max_width_mm": round(float(2.0 * np.max(r_out * np.sin(np.radians(np.abs(angs))))), 1),
        "socket_angle_deg": cfg.socket_angle_deg,
        "collar_protrusion_mm": cfg.collar_protrusion_mm,
        "socket_depth_mm": float(cfg.collar_protrusion_mm - z_bot),
        "headband_volume_cm3": float(hb_world.volume()) / 1000.0,
        "headband_mass_g": float(hb_world.volume()) / 1000.0 * PLA_TOUGH_DENSITY_G_CM3,
    }
    return hb_world, info


# ---------------------------------------------------------------------------
# 5. Parametric Popoi Feather 3D Spine, Parallel-Transport Frame & Unwrap
# ---------------------------------------------------------------------------

class PopoiFeatherGeometry:
    """
    Analytical 3D Popoi hair feather frame (Left side `+X`; mirror X for Right side `-X`).
    Anchored directly to the headband's Left crown socket collar exit!
    """

    def __init__(self, cfg: PopoiRoundConfig, plane: HeadbandCoronalPlane):
        self.cfg = cfg
        self.plane = plane
        M_p2w = plane.plane_to_world_mat4()

        base_pt_l, rad_l, tan_l, norm_l = plane.socket_frame_local(side=+1)
        # Collar exit center in headband local & world coordinates:
        # In R06/R07, shift feather root forward along headband normal (moving D-key pin cleanly BACK
        # under the swept belly so the pin NEVER sticks out the front of the feather!).
        rid_u = cfg.round_id.upper()
        if cfg.iconic_remake_plume:
            # R11+: Plump wide base sits cleanly centered right over our wide 16 x 8.4 mm blade collar!
            exit_l = base_pt_l + (cfg.collar_protrusion_mm + 0.25) * rad_l
        elif rid_u in ("R07", "R08", "R09", "R10"):
            exit_l = base_pt_l + (cfg.collar_protrusion_mm + 0.25) * rad_l - 1.35 * norm_l
        elif rid_u == "R06":
            exit_l = base_pt_l + (cfg.collar_protrusion_mm + 0.25) * rad_l - 1.85 * norm_l
        elif rid_u in ("R04", "R05"):
            exit_l = base_pt_l + (cfg.collar_protrusion_mm + 0.25) * rad_l
        elif cfg.use_bezier:
            exit_l = base_pt_l + (cfg.collar_protrusion_mm + 1.35) * rad_l
        else:
            exit_l = base_pt_l + (cfg.collar_protrusion_mm + 0.45) * rad_l
        self.collar_base_world = (M_p2w @ np.append(base_pt_l, 1.0))[:3]
        self.collar_exit_world = (M_p2w @ np.append(exit_l, 1.0))[:3]
        self.collar_rad_world = M_p2w[:3, :3] @ rad_l
        self.collar_tan_world = M_p2w[:3, :3] @ tan_l
        self.collar_norm_world = M_p2w[:3, :3] @ norm_l
        self.M_socket_world = M_p2w @ np.array(
            [
                [tan_l[0], norm_l[0], rad_l[0], base_pt_l[0]],
                [tan_l[1], norm_l[1], rad_l[1], base_pt_l[1]],
                [tan_l[2], norm_l[2], rad_l[2], base_pt_l[2]],
                [0.0, 0.0, 0.0, 1.0],
            ],
            dtype=np.float64,
        )

        # Build smooth cubic-Hermite / 5-point spline spine starting cleanly along collar_rad_world
        # and sweeping outward (+X), arching upward (+Z), and curving gracefully backward (+Y)!
        self._build_calibrated_spine()

    def _raw_spine_points(self, scale: float) -> Tuple[np.ndarray, np.ndarray]:
        cfg = self.cfg
        p0 = self.collar_exit_world
        t0 = self.collar_rad_world
        dx = cfg.sweep_dx_mm * scale
        dy = cfg.sweep_dy_mm * scale
        dz = cfg.sweep_dz_mm * scale

        if cfg.round_id == "R01":
            p1 = p0 + (16.0 * scale) * t0 + np.array([0.0, 8.0 * scale, 2.0 * scale])
            p2 = p0 + np.array([
                0.38 * dx + cfg.mid_bow_x_mm * scale,
                0.36 * dy + cfg.mid_sweep_y_mm * scale,
                0.54 * dz + cfg.mid_arch_z_mm * scale,
            ])
            p3 = p0 + np.array([
                0.70 * dx + 0.35 * cfg.tip_flick_x_mm * scale,
                0.72 * dy,
                0.90 * dz + 0.55 * cfg.mid_arch_z_mm * scale,
            ])
            p4 = p0 + np.array([
                dx + cfg.tip_flick_x_mm * scale,
                dy,
                dz + cfg.tip_droop_z_mm * scale,
            ])
            u_ctrl = np.array([0.0, 0.14, 0.45, 0.76, 1.0])
            pts_ctrl = np.vstack([p0, p1, p2, p3, p4])
            return u_ctrl, pts_ctrl

        # R02+: Smooth collar-collinear launch (ZERO collar-lip overlap!) + monotonic graceful Popoi sweep!
        # Starts cleanly along collar axis for first 6 mm, then arcs smoothly UP-OUT-BACK to a crisp pointed tip!
        p_launch = p0 + (5.5 * scale) * t0
        p1 = p0 + np.array([
            0.14 * dx,
            0.16 * dy + 0.35 * cfg.mid_sweep_y_mm * scale,
            0.26 * dz + 0.35 * cfg.mid_arch_z_mm * scale,
        ])
        p2 = p0 + np.array([
            0.38 * dx + cfg.mid_bow_x_mm * scale,
            0.46 * dy + cfg.mid_sweep_y_mm * scale,
            0.62 * dz + cfg.mid_arch_z_mm * scale,
        ])
        p3 = p0 + np.array([
            0.68 * dx + 0.32 * cfg.tip_flick_x_mm * scale,
            0.76 * dy,
            0.88 * dz + 0.42 * cfg.mid_arch_z_mm * scale,
        ])
        p4 = p0 + np.array([
            dx + cfg.tip_flick_x_mm * scale,
            dy,
            dz + cfg.tip_droop_z_mm * scale,
        ])
        u_ctrl = np.array([0.0, 0.04, 0.18, 0.48, 0.78, 1.0])
        pts_ctrl = np.vstack([p0, p_launch, p1, p2, p3, p4])
        return u_ctrl, pts_ctrl

    def _eval_raw_curve(self, scale: float, ts: np.ndarray) -> np.ndarray:
        cfg = self.cfg
        if cfg.iconic_remake_plume:
            # R11+: Forward-facing iconic Popoi ear-plume curve in Left socket frame `(x_tan, y_norm, z_rad)`:
            # Rises cleanly & broadly out of hair puff with a gentle backward poise and cheeky outward tip flick!
            p0 = self.collar_exit_world
            e_x = self.collar_tan_world   # outward-downward along headband (+x = playful outward tip flick!)
            e_y = self.collar_norm_world  # backward (+n)
            e_z = self.collar_rad_world   # outward along collar axis
            x1, y1, z1 = cfg.remake_p1_xyz
            x2, y2, z2 = cfg.remake_p2_xyz
            x3, y3, z3 = cfg.remake_p3_xyz
            p1 = p0 + (x1 * scale) * e_x + (y1 * scale) * e_y + (z1 * scale) * e_z
            p2 = p0 + (x2 * scale) * e_x + (y2 * scale) * e_y + (z2 * scale) * e_z
            p3 = p0 + (x3 * scale) * e_x + (y3 * scale) * e_y + (z3 * scale) * e_z
            t = ts[:, None]
            om = 1.0 - t
            return (om ** 3) * p0 + 3.0 * (om ** 2) * t * p1 + 3.0 * om * (t ** 2) * p2 + (t ** 3) * p3
        if cfg.symmetrical_local_plane:
            # Pure 2D Cubic Bezier strictly inside the feather's own (y_norm, z_rad) symmetry plane (`x_tan == 0`)!
            # Guarantees 100.000% left-right symmetry of the feather itself (zero sideways banana bend!).
            p0 = self.collar_exit_world
            e_y = self.collar_norm_world  # backward (+n)
            e_z = self.collar_rad_world   # outward along collar axis
            y1, z1 = cfg.sym_p1_yz
            y2, z2 = cfg.sym_p2_yz
            y3, z3 = cfg.sym_p3_yz
            p1 = p0 + (y1 * scale) * e_y + (z1 * scale) * e_z
            p2 = p0 + (y2 * scale) * e_y + (z2 * scale) * e_z
            p3 = p0 + (y3 * scale) * e_y + (z3 * scale) * e_z
            t = ts[:, None]
            om = 1.0 - t
            return (om ** 3) * p0 + 3.0 * (om ** 2) * t * p1 + 3.0 * om * (t ** 2) * p2 + (t ** 3) * p3
        if cfg.use_bezier:
            # Pure 4-point Cubic Bezier: mathematically guaranteed ZERO kink / ZERO elbow inflection!
            p0 = self.collar_exit_world
            dx = cfg.sweep_dx_mm * scale
            dy = cfg.sweep_dy_mm * scale
            dz = cfg.sweep_dz_mm * scale
            f1x, f1y, f1z = cfg.bz_p1_frac
            f2x, f2y, f2z = cfg.bz_p2_frac
            p1 = p0 + np.array([f1x * dx, f1y * dy, f1z * dz])
            p2 = p0 + np.array([f2x * dx, f2y * dy, f2z * dz])
            p3 = p0 + np.array([dx, dy, dz])
            t = ts[:, None]
            om = 1.0 - t
            return (om ** 3) * p0 + 3.0 * (om ** 2) * t * p1 + 3.0 * om * (t ** 2) * p2 + (t ** 3) * p3
        u_c, p_c = self._raw_spine_points(scale)
        cs_x = CubicSpline(u_c, p_c[:, 0], bc_type="not-a-knot")
        cs_y = CubicSpline(u_c, p_c[:, 1], bc_type="not-a-knot")
        cs_z = CubicSpline(u_c, p_c[:, 2], bc_type="not-a-knot")
        return np.column_stack([cs_x(ts), cs_y(ts), cs_z(ts)])

    def _build_calibrated_spine(self) -> None:
        # Calibrate scale factor via 5-step iteration so TRUE 3D arc length == target_arc_len_mm!
        scale = 1.0
        us = np.linspace(0.0, 1.0, 401)
        for _ in range(6):
            pts = self._eval_raw_curve(scale, us)
            ds = np.linalg.norm(np.diff(pts, axis=0), axis=1)
            arc_len = float(ds.sum())
            scale *= self.cfg.target_arc_len_mm / max(1e-6, arc_len)

        # Reparameterize strictly by uniform normalized arc-length `u in [0, 1]`!
        us_dense = np.linspace(0.0, 1.0, 801)
        pts_dense = self._eval_raw_curve(scale, us_dense)
        seg = np.linalg.norm(np.diff(pts_dense, axis=0), axis=1)
        cum_s = np.concatenate([[0.0], np.cumsum(seg)])
        self.arc_length_mm = float(cum_s[-1])
        s_norm = cum_s / self.arc_length_mm

        self.sp_x = CubicSpline(s_norm, pts_dense[:, 0])
        self.sp_y = CubicSpline(s_norm, pts_dense[:, 1])
        self.sp_z = CubicSpline(s_norm, pts_dense[:, 2])

    def eval_frames(self, u_arr: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Evaluate parallel-transport (Bishop) frames along `u_arr in [0, 1]`, plus smooth artistic roll:
          Returns `(P, T, B, N)`:
            - `P`: (K, 3) spine centerline points
            - `T`: (K, 3) unit forward tangent along feather
            - `B`: (K, 3) unit width axis (across blade width from inner to outer edge)
            - `N`: (K, 3) unit face normal (pointing front-upward on visible exterior face!)
        """
        u = np.asarray(u_arr, dtype=np.float64)
        P = np.column_stack([self.sp_x(u), self.sp_y(u), self.sp_z(u)])
        dP = np.column_stack([self.sp_x(u, 1), self.sp_y(u, 1), self.sp_z(u, 1)])
        T = dP / np.maximum(np.linalg.norm(dP, axis=1, keepdims=True), 1e-9)

        # In iconic_remake_plume mode (R11+), keep blade 100% forward-facing (zero corkscrew twist!) so broad face
        # & all 3 bold rainbow chevrons read straight-on AND flat 2mm EVA wraps with ZERO wrinkles!
        if self.cfg.iconic_remake_plume:
            n_ref = -self.collar_norm_world
            n_ref = n_ref / max(1e-9, float(np.linalg.norm(n_ref)))
            B = np.cross(T, n_ref[None, :])
            B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-9)
            if np.dot(B[0], self.collar_tan_world) < 0:
                B = -B
            N = np.cross(T, B)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            if np.dot(N[0], n_ref) < 0:
                N = -N
                B = -B
            return P, T, B, N

        # In symmetrical_local_plane mode (R09+), the curve lies 100% in the (collar_norm, collar_rad) plane,
        # so the exact zero-twist width axis is CONSTANT `B[i] == collar_tan_world` everywhere!
        if self.cfg.symmetrical_local_plane:
            K = len(u)
            b_const = self.collar_tan_world / max(1e-9, float(np.linalg.norm(self.collar_tan_world)))
            B = np.tile(b_const[None, :], (K, 1))
            N = np.cross(T, B)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            # Ensure +N always points to the FRONT (-norm_dir) face of the feather!
            if np.dot(N[0], -self.collar_norm_world) < 0:
                N = -N
                B = -B
            return P, T, B, N

        # Initialize smooth reference normal at u=0 pointing predominantly FRONT-UP (-Y/+Z)
        # and width axis B0 aligned closely with collar_tan_world (tangential along headband!)
        b0 = self.collar_tan_world - np.dot(self.collar_tan_world, T[0]) * T[0]
        b0 /= max(1e-9, float(np.linalg.norm(b0)))
        n0 = np.cross(T[0], b0)
        # Ensure N0 points toward FRONT (-Y) so +N is always the front/upper visible face!
        if n0[1] > 0:
            n0 = -n0
            b0 = -b0

        # Parallel transport (zero-twist Bishop frame) along T[0..K-1]
        K = len(u)
        B = np.zeros((K, 3), dtype=np.float64)
        N = np.zeros((K, 3), dtype=np.float64)
        B[0], N[0] = b0, n0
        for i in range(1, K):
            t_prev, t_cur = T[i - 1], T[i]
            v = np.cross(t_prev, t_cur)
            s = float(np.linalg.norm(v))
            c = float(np.clip(np.dot(t_prev, t_cur), -1.0, 1.0))
            if s < 1e-10:
                B[i] = B[i - 1]
            else:
                axis = v / s
                ang = math.atan2(s, c)
                # Rodrigues rotation of B[i-1] around axis by ang
                b_prev = B[i - 1]
                B[i] = (
                    b_prev * math.cos(ang)
                    + np.cross(axis, b_prev) * math.sin(ang)
                    + axis * np.dot(axis, b_prev) * (1.0 - math.cos(ang))
                )
            B[i] -= np.dot(B[i], t_cur) * t_cur
            B[i] /= max(1e-9, float(np.linalg.norm(B[i])))
            N[i] = np.cross(t_cur, B[i])
            N[i] /= max(1e-9, float(np.linalg.norm(N[i])))

        # Apply smooth controlled artistic roll(u) so front view shows plump width + chevrons
        # while side view slices sleekly back!
        smooth_u = u * u * (3.0 - 2.0 * u)
        roll_rad = np.radians(self.cfg.roll_base_deg + (self.cfg.roll_tip_deg - self.cfg.roll_base_deg) * smooth_u)
        cr = np.cos(roll_rad)[:, None]
        sr = np.sin(roll_rad)[:, None]
        B_rot = B * cr + N * sr
        N_rot = -B * sr + N * cr
        return P, T, B_rot, N_rot

    def width_profile(self, u: np.ndarray) -> np.ndarray:
        """Smooth plump stylized Popoi plume width curve `w(u)` in mm (NO realistic barbs!)."""
        cfg = self.cfg
        if cfg.iconic_remake_plume:
            # Iconic HACCAN Remake Popoi plume: wide plump wig-flush base (no skinny stalk!), flaring rapidly
            # into a lush 84 mm pillowy belly, then tapering cleanly into a cheeky flicked tip!
            ctrl_u = np.array([0.0, 0.08, 0.20, cfg.peak_width_u, 0.55, 0.74, 0.88, 1.0])
            ctrl_w = np.array([
                cfg.root_width_mm,
                cfg.root_width_mm + 0.57 * (cfg.max_width_mm - cfg.root_width_mm),
                cfg.root_width_mm + 0.91 * (cfg.max_width_mm - cfg.root_width_mm),
                cfg.max_width_mm,
                0.87 * cfg.max_width_mm,
                0.55 * cfg.max_width_mm,
                0.25 * cfg.max_width_mm,
                cfg.tip_width_mm,
            ])
        elif cfg.round_id.upper() in ("R05", "R06", "R07", "R08", "R09", "R10"):
            # Sleek tapered neck rising smoothly out of the collar, flaring higher into Popoi's iconic
            # broad upper-mid crest (peak_width_u=0.44), then tapering crisply to a sharp sleek tip!
            ctrl_u = np.array([0.0, 0.10, 0.25, cfg.peak_width_u, 0.62, 0.78, 0.91, 1.0])
            ctrl_w = np.array([
                cfg.root_width_mm,
                cfg.root_width_mm + 0.24 * (cfg.max_width_mm - cfg.root_width_mm),
                cfg.root_width_mm + 0.68 * (cfg.max_width_mm - cfg.root_width_mm),
                cfg.max_width_mm,
                0.88 * cfg.max_width_mm,
                0.56 * cfg.max_width_mm,
                0.24 * cfg.max_width_mm,
                cfg.tip_width_mm,
            ])
        else:
            ctrl_u = np.array([0.0, 0.08, 0.22, cfg.peak_width_u, 0.56, 0.76, 0.90, 1.0])
            ctrl_w = np.array([
                cfg.root_width_mm,
                cfg.root_width_mm + 0.34 * (cfg.max_width_mm - cfg.root_width_mm),
                cfg.root_width_mm + 0.84 * (cfg.max_width_mm - cfg.root_width_mm),
                cfg.max_width_mm,
                0.86 * cfg.max_width_mm,
                0.57 * cfg.max_width_mm,
                0.27 * cfg.max_width_mm,
                cfg.tip_width_mm,
            ])
        cs = CubicSpline(ctrl_u, ctrl_w, bc_type="natural")
        return np.maximum(cfg.tip_width_mm * 0.8, cs(np.clip(u, 0.0, 1.0)))

    def thickness_profile(self, u: np.ndarray) -> np.ndarray:
        """Smooth pillowed lenticular thickness curve `t(u)` in mm."""
        cfg = self.cfg
        ctrl_u = np.array([0.0, 0.10, cfg.peak_thick_u, 0.55, 0.78, 0.92, 1.0])
        ctrl_t = np.array([
            cfg.root_thick_mm,
            cfg.root_thick_mm + 0.55 * (cfg.max_thick_mm - cfg.root_thick_mm),
            cfg.max_thick_mm,
            0.78 * cfg.max_thick_mm,
            0.50 * cfg.max_thick_mm,
            0.30 * cfg.max_thick_mm,
            cfg.tip_thick_mm,
        ])
        cs = CubicSpline(ctrl_u, ctrl_t, bc_type="natural")
        return np.maximum(cfg.tip_thick_mm * 0.85, cs(np.clip(u, 0.0, 1.0)))

    def camber_profile(self, u: np.ndarray) -> np.ndarray:
        """Gentle natural plume camber (convex front/top, gently cupped underside)."""
        # Zero at base socket and zero at tip, smooth arch across belly
        return self.cfg.camber_mm * np.sin(math.pi * np.clip(u, 0.0, 1.0)) ** 1.2

    def chevron_groove_depth(self, u: float, v_signed: float) -> float:
        """
        Exact 45-deg V-groove paint-guide boundary depth for Popoi's chevrons!
        Supports both 2-stripe classic (`chevron1/2`) and 3-band remake (`chevron_borders_u`)!
        `v_signed in [-1, 1]` across blade width; returns depth >= 0 to carve inward.
        """
        cfg = self.cfg
        if cfg.paint_groove_depth_mm <= 0.0:
            return 0.0
        av = abs(v_signed)
        u_shift = cfg.chevron_slope_v * av
        if cfg.chevron_borders_u:
            borders = [b + u_shift for b in cfg.chevron_borders_u]
        else:
            borders = [
                cfg.chevron1_u_apex - 0.5 * cfg.chevron_band_du + u_shift,
                cfg.chevron1_u_apex + 0.5 * cfg.chevron_band_du + u_shift,
                cfg.chevron2_u_apex - 0.5 * cfg.chevron_band_du + u_shift,
                cfg.chevron2_u_apex + 0.5 * cfg.chevron_band_du + u_shift,
            ]
        edge_fade = max(0.0, min(1.0, (1.0 - av) / 0.05))
        min_dist = min(abs(u - b) for b in borders)
        if min_dist >= cfg.paint_groove_half_du:
            return 0.0
        return cfg.paint_groove_depth_mm * (1.0 - min_dist / cfg.paint_groove_half_du) * edge_fade

    def build_collar_seating_trimmer(self) -> m3d.Manifold:
        """
        Exact half-space trimmer below `z_sock = collar_protrusion_mm + 0.22 mm` in socket frame.
        Subtracting this from any feather/core/cradle body BEFORE unioning the D-key tenon
        guarantees a crisp flush seating shoulder + mathematically exact `0.0000 mm^3` collar interference!
        """
        z_cut = self.cfg.collar_protrusion_mm + 0.22
        slab = m3d.Manifold.cube([130.0, 130.0, 40.0], True).translate([0.0, 0.0, float(z_cut - 20.0)])
        return _transform_manifold(slab, self.M_socket_world)

    def build_base_tenon(self, extra_root_height_mm: float = 3.0) -> m3d.Manifold:
        """
        Shared poka-yoke D-key insertion tenon (with 0.20 mm/side Goldilocks slip clearance
        and matching Ø2.15 mm 1.75mm-filament lock-pin bore!).
        Anchored at the exact headband Left collar socket!
        """
        cfg = self.cfg
        clr = cfg.socket_clearance_mm
        tenon_w = cfg.socket_w_mm - 2.0 * clr
        tenon_t = cfg.socket_t_mm - 2.0 * clr
        c_h = cfg.collar_protrusion_mm
        # Compute exact safe socket depth matching build_hidden_headband
        ang = cfg.socket_angle_deg
        r_i = float(self.plane.inner_radius(ang))
        r_o = r_i + float(self.plane.thickness(ang))
        z_bot = max(c_h - cfg.socket_depth_mm, -(r_o - r_i) + 2.2)

        # Shorten tenon tip by 0.55 mm Z-clearance so feather shoulder seats flush on collar rim!
        z_tenon_bot = z_bot + 0.55
        poly = _d_key_poly(tenon_w, tenon_t, chamfer=1.10)
        # Tapered tip chamfer over bottom 1.6 mm for effortless insertion
        poly_tip = _d_key_poly(tenon_w - 0.9, tenon_t - 0.9, chamfer=0.95)
        r_bot = np.column_stack([poly_tip, np.full(len(poly_tip), z_tenon_bot)])
        r_mid = np.column_stack([poly, np.full(len(poly), z_tenon_bot + 1.6)])
        r_top = np.column_stack([poly, np.full(len(poly), c_h + extra_root_height_mm)])
        tenon_local = _loft_closed_rings([r_bot, r_mid, r_top])

        # Matching Ø2.15 mm filament lock-pin through-bore (along socket Y axis = headband norm_dir!)
        pin_h = z_bot + 0.48 * (c_h - z_bot)
        pin_cyl = m3d.Manifold.cylinder(tenon_t + 6.0, 0.5 * cfg.pin_diam_mm, 0.5 * cfg.pin_diam_mm, 28, True)
        # Rotate cylinder Z -> Y
        pin_cyl = pin_cyl.rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, float(pin_h)])
        tenon_local = tenon_local - pin_cyl

        return _transform_manifold(tenon_local, self.M_socket_world)


# ---------------------------------------------------------------------------
# 6. Edition A: Ultra-Light Hollow 3D-Printed Feather (PLA Tough)
# ---------------------------------------------------------------------------

def build_edition_a_hollow_feather_left(
    cfg: PopoiRoundConfig, geom: PopoiFeatherGeometry
) -> Tuple[m3d.Manifold, Dict[str, float]]:
    """
    Build the complete smooth stylized Popoi feather (Left `+X`):
      - Outer aerodynamic lenticular loft with subtle `0.30 mm` 45-deg chevron paint-guide grooves
      - True hollow interior aerodynamic vault (`~1.45 mm` wall thickness, self-supporting tapered roof)
      - Solid root transition neck + solid last ~22 mm tip for impact resistance
      - Integrated shared D-key socket tenon w/ filament lock-pin bore
    """
    nu = cfg.nu_feather
    nv = cfg.nv_feather
    us = np.linspace(0.0, 1.0, nu)
    P, T, B, N = geom.eval_frames(us)
    W = geom.width_profile(us)
    H = geom.thickness_profile(us)
    C = geom.camber_profile(us)

    # Outer closed loft rings (with soft-rounded lenticular super-ellipse cross-section!)
    thetas = np.linspace(0.0, 2.0 * math.pi, nv, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    # Soft almond/lenticular shape: slightly fuller on center, smoothly rounded edges (exp ~ 1.75)
    # Parameterize x_norm = cos(t), z_norm = sign(sin(t)) * |sin(t)|^1.18 -> sleek plump anime blade!
    z_shape = np.sign(sin_t) * (np.abs(sin_t) ** 1.18)

    # Add 3 smooth closing tip-dome rings beyond u = 1.0 (length ~2.5 mm) so tip is rounded & eye-safe!
    outer_rings: List[np.ndarray] = []
    for i, u in enumerate(us):
        hw = 0.5 * W[i]
        hh = 0.5 * H[i]
        cam = C[i]
        ring = np.zeros((nv, 3), dtype=np.float64)
        for k in range(nv):
            v_s = cos_t[k]  # [-1, +1] across width
            # Parabolic camber arch: +cam at center (v=0), 0 at edges (|v|=1)
            cam_off = cam * (1.0 - v_s * v_s)
            # Subtle V-groove paint guide: on R11+ we boolean-carve razor-crisp zero-aliasing 3D V-grooves
            # after lofting instead of displacing vertices on the loft grid!
            g_dep = 0.0 if cfg.iconic_remake_plume else geom.chevron_groove_depth(float(u), float(v_s))
            # Optional soft pillowed anime center quill crease (two-lobe plush white cushion, NO realistic barbs!)
            q_dep = 0.0
            if cfg.quill_crease_depth_mm > 0.0:
                u_env = (math.sin(math.pi * max(0.0, min(1.0, float(u)))) ** 0.75) * max(0.0, 1.0 - 0.72 * float(u))
                q_dep = cfg.quill_crease_depth_mm * u_env * math.exp(-((v_s / 0.14) ** 2))
            # Push inward along local radial thickness
            h_eff = max(0.9, hh - (g_dep + q_dep) * abs(sin_t[k]))
            local_b = hw * v_s
            local_n = h_eff * z_shape[k] + cam_off
            ring[k] = P[i] + local_b * B[i] + local_n * N[i]
        outer_rings.append(ring)

    # Smooth rounded elliptical tip cap (3 concentric shrinking dome rings)
    p_end, t_end, b_end, n_end = P[-1], T[-1], B[-1], N[-1]
    hw_end, hh_end = 0.5 * W[-1], 0.5 * H[-1]
    for frac, push in ((0.76, 1.0), (0.45, 1.85), (0.16, 2.35)):
        ring = np.zeros((nv, 3), dtype=np.float64)
        for k in range(nv):
            ring[k] = p_end + push * t_end + (hw_end * frac * cos_t[k]) * b_end + (hh_end * frac * z_shape[k]) * n_end
        outer_rings.append(ring)

    # Start feather shoulder cleanly above collar exit; in R04+ extend root downward then plane flush
    # with exact collar seating trimmer so shoulder seats flush with ZERO exposed gap & 0.0000 mm^3 clash!
    rid_u = cfg.round_id.upper()
    if rid_u in ("R04", "R05", "R06", "R07", "R08", "R09", "R10", "R11"):
        ext_back = 3.6 if rid_u in ("R06", "R07", "R08", "R09", "R10", "R11") else 2.0
        outer_rings = [outer_rings[0] - ext_back * T[0][None, :]] + outer_rings
    m_outer = _loft_closed_rings(outer_rings, cap_start=True, cap_end=True)
    if rid_u in ("R04", "R05", "R06", "R07", "R08", "R09", "R10", "R11"):
        m_outer = m_outer - geom.build_collar_seating_trimmer()

    # True Hollow Aerodynamic Cavity (`wall = hollow_wall_mm` everywhere inside belly!)
    wall = cfg.hollow_wall_mm
    u_in_arr = np.linspace(cfg.hollow_u_start, cfg.hollow_u_end, 84)
    Pi, Ti, Bi, Ni = geom.eval_frames(u_in_arr)
    Wi = geom.width_profile(u_in_arr)
    Hi = geom.thickness_profile(u_in_arr)
    Ci = geom.camber_profile(u_in_arr)

    nv_in = 40
    th_in = np.linspace(0.0, 2.0 * math.pi, nv_in, endpoint=False)
    ct_i, st_i = np.cos(th_in), np.sin(th_in)
    zs_i = np.sign(st_i) * (np.abs(st_i) ** 1.18)

    inner_rings: List[np.ndarray] = []
    for i, u in enumerate(u_in_arr):
        # Smooth pinch-in near u_start and u_end so cavity tapers to a self-supporting >= 50-deg vault!
        s_lo = min(1.0, max(0.0, (u - cfg.hollow_u_start) / 0.08))
        s_hi = min(1.0, max(0.0, (cfg.hollow_u_end - u) / 0.12))
        env = math.sin(0.5 * math.pi * min(s_lo, s_hi))
        # Maintain strict minimum wall thickness `wall` (plus extra safety margin 0.45 mm on lateral edges)
        hw_avail = max(0.35, 0.5 * Wi[i] - (wall + 1.0))
        hh_avail = max(0.35, 0.5 * Hi[i] - (wall + 0.15))
        hw_i = max(0.35, hw_avail * env)
        hh_i = max(0.35, hh_avail * env)
        cam_i = Ci[i]
        ring = np.zeros((nv_in, 3), dtype=np.float64)
        for k in range(nv_in):
            v_s = ct_i[k]
            # Keep cavity centered on exact cambered neutral surface AND dipped safely inside center quill crease!
            q_in = 0.0
            if cfg.quill_crease_depth_mm > 0.0:
                u_env = (math.sin(math.pi * max(0.0, min(1.0, float(u)))) ** 0.75) * max(0.0, 1.0 - 0.72 * float(u))
                v_outer = v_s * (hw_i / max(1.0, 0.5 * Wi[i]))
                q_in = (cfg.quill_crease_depth_mm + 0.35) * u_env * math.exp(-((v_outer / 0.16) ** 2))
            hh_k = max(0.35, hh_i - q_in * abs(st_i[k]))
            cam_off = cam_i * (1.0 - (v_s * (hw_i / max(1.0, 0.5 * Wi[i]))) ** 2)
            ring[k] = Pi[i] + (hw_i * v_s) * Bi[i] + (hh_k * zs_i[k] + cam_off) * Ni[i]
        inner_rings.append(ring)

    m_cavity = _loft_closed_rings(inner_rings, cap_start=True, cap_end=True)

    # Hidden Ø2.2 mm axial breather channel from tenon bottom up into hollow cavity:
    #   1) Eliminates FDM thermal air-pressure blemishes on top dome layers
    #   2) Connects inner void cleanly to exterior so topology is 100% single-shell (`islands == 1`)!
    vent_pts = np.vstack([
        geom.collar_base_world - 2.0 * geom.collar_rad_world,
        geom.collar_exit_world + 1.0 * geom.collar_rad_world,
        Pi[6] + Ci[6] * Ni[6],
    ])
    # Loft smooth Ø2.2 mm breather tube along vent_pts
    vent_rings: List[np.ndarray] = []
    nv_v = 18
    tv = np.linspace(0.0, 2.0 * math.pi, nv_v, endpoint=False)
    for k_seg in range(len(vent_pts)):
        p_v = vent_pts[k_seg]
        t_v = vent_pts[min(k_seg + 1, len(vent_pts) - 1)] - vent_pts[max(k_seg - 1, 0)]
        t_v /= max(1e-9, float(np.linalg.norm(t_v)))
        ref = np.array([1.0, 0.0, 0.0]) if abs(t_v[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
        u_v = np.cross(t_v, ref); u_v /= np.linalg.norm(u_v)
        w_v = np.cross(t_v, u_v); w_v /= np.linalg.norm(w_v)
        r_v = 1.1
        vent_rings.append(p_v[None, :] + r_v * (np.cos(tv)[:, None] * u_v[None, :] + np.sin(tv)[:, None] * w_v[None, :]))
    m_vent = _loft_closed_rings(vent_rings, cap_start=True, cap_end=True)

    # Smooth collar flange transition + shared D-key tenon:
    # In R06/R07, terminate straight tenon at +1.05 mm ONLY (completely buried inside solid root belly!)
    # so ZERO millimeters of the pin ever stick up out of the front/top of the feather!
    tenon_extra = 2.0 if rid_u == "R11" else (1.05 if rid_u in ("R06", "R07", "R08", "R09", "R10") else 6.0)
    m_tenon = geom.build_base_tenon(extra_root_height_mm=tenon_extra)
    if rid_u in ("R06", "R07", "R08", "R09", "R10", "R11"):
        # Center (or offset cleanly past central pin bore on R11 wide blade!) breather tunnel into hollow vault
        x_vent_off = 4.4 * geom.collar_tan_world if rid_u == "R11" else np.zeros(3)
        vent_pts = np.vstack([
            geom.collar_base_world + x_vent_off - 2.0 * geom.collar_rad_world,
            geom.collar_base_world + x_vent_off + (cfg.collar_protrusion_mm + 2.0) * geom.collar_rad_world,
            Pi[7] + Ci[7] * Ni[7],
        ])
        vent_rings = []
        nv_v = 18
        tv = np.linspace(0.0, 2.0 * math.pi, nv_v, endpoint=False)
        for k_seg in range(len(vent_pts)):
            p_v = vent_pts[k_seg]
            t_v = vent_pts[min(k_seg + 1, len(vent_pts) - 1)] - vent_pts[max(k_seg - 1, 0)]
            t_v /= max(1e-9, float(np.linalg.norm(t_v)))
            ref = np.array([1.0, 0.0, 0.0]) if abs(t_v[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
            u_v = np.cross(t_v, ref); u_v /= np.linalg.norm(u_v)
            w_v = np.cross(t_v, u_v); w_v /= np.linalg.norm(w_v)
            vent_rings.append(p_v[None, :] + 1.05 * (np.cos(tv)[:, None] * u_v[None, :] + np.sin(tv)[:, None] * w_v[None, :]))
        m_vent = _loft_closed_rings(vent_rings, cap_start=True, cap_end=True)
    m_solid = m_outer + m_tenon
    m_solid_vol_cm3 = float(m_solid.volume()) / 1000.0
    m_hollow = m_solid - _batch_union([m_cavity, m_vent])

    # R11+: Boolean-carve razor-crisp, zero-aliasing 3D V-groove paint/AMS guide channels along all chevron borders!
    if cfg.iconic_remake_plume and cfg.paint_groove_depth_mm > 0.0 and cfg.chevron_borders_u:
        groove_cutters: List[m3d.Manifold] = []
        d_gr = float(cfg.paint_groove_depth_mm)
        w_gr = 0.62  # half-width along spine T -> ~1.15 mm wide crisp ~42-deg V-groove (AMS Paint-Bucket friendly!)
        vs_gr = np.linspace(-0.985, 0.985, 65)  # includes exact v=0.0 sharp V-apex!
        for b_u in cfg.chevron_borders_u:
            u_path = np.clip(b_u + cfg.chevron_slope_v * np.abs(vs_gr), 0.02, 0.985)
            Pg, Tg, Bg, Ng = geom.eval_frames(u_path)
            Wg = geom.width_profile(u_path)
            Hg = geom.thickness_profile(u_path)
            Cg = geom.camber_profile(u_path)
            for face_sign in (+1.0, -1.0):
                g_rings: List[np.ndarray] = []
                for idx_g, v_s in enumerate(vs_gr):
                    u_cur = float(u_path[idx_g])
                    s_abs = math.sqrt(max(0.0, 1.0 - v_s * v_s))
                    q_dep = 0.0
                    if cfg.quill_crease_depth_mm > 0.0:
                        u_env = (math.sin(math.pi * u_cur) ** 0.75) * max(0.0, 1.0 - 0.72 * u_cur)
                        q_dep = cfg.quill_crease_depth_mm * u_env * math.exp(-((v_s / 0.14) ** 2))
                    h_surf = max(0.9, 0.5 * Hg[idx_g] - q_dep * s_abs)
                    cam_off = Cg[idx_g] * (1.0 - v_s * v_s)
                    n_off = face_sign * h_surf * (s_abs ** 1.18) + cam_off
                    pt_s = Pg[idx_g] + (0.5 * Wg[idx_g] * v_s) * Bg[idx_g] + n_off * Ng[idx_g]
                    n_out = face_sign * Ng[idx_g]
                    t_dir = Tg[idx_g]
                    # Gently taper groove depth right at rounded rim (|v| > 0.92) so side edge stays smooth
                    edge_t = max(0.18, min(1.0, (0.995 - abs(v_s)) / 0.08))
                    d_loc = d_gr * edge_t
                    w_loc = w_gr * (0.45 + 0.55 * edge_t)
                    ring_g = np.vstack([
                        pt_s - d_loc * n_out,                                    # sharp V-apex inside shell
                        pt_s + 0.05 * n_out + w_loc * t_dir,                     # upper surface edge
                        pt_s + 2.20 * n_out + (w_loc + 1.2) * t_dir,             # air cap upper
                        pt_s + 2.20 * n_out - (w_loc + 1.2) * t_dir,             # air cap lower
                        pt_s + 0.05 * n_out - w_loc * t_dir,                     # lower surface edge
                    ])
                    g_rings.append(ring_g)
                groove_cutters.append(_loft_closed_rings(g_rings, cap_start=True, cap_end=True))
        m_hollow = _batch_diff(m_hollow, groove_cutters)

    hollow_vol_cm3 = float(m_hollow.volume()) / 1000.0
    info = {
        "arc_length_mm": round(geom.arc_length_mm, 2),
        "solid_volume_cm3": round(m_solid_vol_cm3, 2),
        "hollow_volume_cm3": round(hollow_vol_cm3, 2),
        "solid_mass_g": round(m_solid_vol_cm3 * PLA_TOUGH_DENSITY_G_CM3, 1),
        "hollow_mass_g": round(hollow_vol_cm3 * PLA_TOUGH_DENSITY_G_CM3, 1),
        "weight_savings_pct": round(100.0 * (1.0 - hollow_vol_cm3 / max(1e-6, m_solid_vol_cm3)), 1),
        "hollow_wall_mm": cfg.hollow_wall_mm,
    }
    return m_hollow, info


# ---------------------------------------------------------------------------
# 7. Edition B1: 2 mm EVA Foam Sandwich Internal Core Spine (~5-6 g!)
# ---------------------------------------------------------------------------

def build_edition_b1_eva_sandwich_core_left(
    cfg: PopoiRoundConfig, geom: PopoiFeatherGeometry
) -> Tuple[m3d.Manifold, Dict[str, float]]:
    """
    Curved featherweight internal truss spine designed to be sandwiched between TWO 2 mm EVA foam
    skins (contact-cemented foam-to-foam around the 7.5 mm outer rim AND right through 5 truss
    cement windows!). Zero visible plastic once wrapped, holds exact Popoi 3D compound sweep forever!
    """
    u_arr = np.linspace(0.0, cfg.eva_core_u_end, 96)
    P, T, B, N = geom.eval_frames(u_arr)
    W = geom.width_profile(u_arr)
    C = geom.camber_profile(u_arr)

    nv = 36
    thetas = np.linspace(0.0, 2.0 * math.pi, nv, endpoint=False)
    cos_t, sin_t = np.cos(thetas), np.sin(thetas)

    rid_u = cfg.round_id.upper()
    rings: List[np.ndarray] = []
    for i, u in enumerate(u_arr):
        # Near base collar (u < 0.14) stay full root width so it seats solidly on the tenon shoulder;
        # beyond u > 0.14 inset by eva_core_edge_inset_mm on BOTH edges so 2mm EVA seals foam-to-foam!
        if rid_u in ("R07", "R08", "R09", "R10", "R11"):
            # Smooth long C2 root reinforcement zone (u=0..0.24, ~38-46 mm!) — ONE seamless aerodynamic loft!
            # Completely encloses the D-tenon at the base with ZERO separate stepped gusset and ZERO weak neck!
            inset_blend = min(1.0, max(0.0, (u - 0.08) / 0.18))
            inset_blend = inset_blend * inset_blend * (3.0 - 2.0 * inset_blend)
            w_core = max(6.4, W[i] - 2.0 * cfg.eva_core_edge_inset_mm * inset_blend)
            s_root = max(0.0, 1.0 - u / 0.24)
            s_root_c2 = s_root * s_root * (3.0 - 2.0 * s_root)
            min_root_w = max(11.4, cfg.socket_w_mm + 5.0)
            w_core = max(w_core, min_root_w * s_root_c2 + (min_root_w - 2.2) * (1.0 - s_root_c2) if u < 0.24 else w_core)

            tip_t = max(0.0, (u - (cfg.eva_core_u_end - 0.12)) / 0.12)
            if tip_t > 0:
                w_core = max(4.2, w_core * math.sqrt(max(0.08, 1.0 - 0.85 * tip_t * tip_t)))

            t_frac = u / cfg.eva_core_u_end
            base_thk = cfg.eva_core_thick_root_mm * (1.0 - t_frac) + cfg.eva_core_thick_tip_mm * t_frac
            root_thk_target = max(7.8, cfg.socket_t_mm + 3.0)
            thk = base_thk + (root_thk_target - base_thk) * (s_root_c2 ** 1.35)
        else:
            inset_blend = min(1.0, max(0.0, (u - 0.04) / 0.12))
            inset_blend = inset_blend * inset_blend * (3.0 - 2.0 * inset_blend)
            w_core = max(6.0, W[i] - 2.0 * cfg.eva_core_edge_inset_mm * inset_blend)
            tip_t = max(0.0, (u - (cfg.eva_core_u_end - 0.12)) / 0.12)
            if tip_t > 0:
                w_core = max(4.2, w_core * math.sqrt(max(0.08, 1.0 - 0.85 * tip_t * tip_t)))
            t_frac = u / cfg.eva_core_u_end
            thk = cfg.eva_core_thick_root_mm * (1.0 - t_frac) + cfg.eva_core_thick_tip_mm * t_frac
            if u < 0.07:
                s_root = 1.0 - u / 0.07
                thk += 3.6 * (s_root ** 1.6)
                w_core = max(w_core, 9.2)

        hw = 0.5 * w_core
        hh = 0.5 * thk
        cam = C[i]
        ring = np.zeros((nv, 3), dtype=np.float64)
        for k in range(nv):
            v_s = cos_t[k]
            # In R07 root zone, transition smoothly from full smooth oval (exp=1.05) at base -> flat-faced pill (0.48) on blade!
            if rid_u in ("R07", "R08", "R09", "R10", "R11"):
                sr = max(0.0, 1.0 - u / 0.24)
                sr_c2 = sr * sr * (3.0 - 2.0 * sr)
                p_exp = 0.48 + 0.57 * sr_c2
            else:
                p_exp = 0.42
            z_pill = math.copysign(abs(sin_t[k]) ** p_exp, sin_t[k])
            v_full = v_s * (hw / max(1.0, 0.5 * W[i]))
            cam_off = cam * (1.0 - v_full * v_full)
            ring[k] = P[i] + (hw * v_s) * B[i] + (hh * z_pill + cam_off) * N[i]
        rings.append(ring)

    # Rounded tip cap + exact flush seating plane on R04+
    p_end, t_end, b_end, n_end = P[-1], T[-1], B[-1], N[-1]
    if rid_u in ("R07", "R08", "R09", "R10", "R11"):
        # Pure integral loft extended cleanly into seating trimmer — ZERO bolted-on gusset step!
        rings = [rings[0] - 4.0 * T[0][None, :], rings[0] - 2.0 * T[0][None, :]] + rings
    elif rid_u == "R06":
        root_rings_extra = []
        for s_back in (4.5, 2.2):
            r_ext = rings[0] - s_back * T[0][None, :]
            root_rings_extra.append(r_ext)
        rings = root_rings_extra + rings
    elif rid_u in ("R04", "R05"):
        rings = [rings[0] - 2.0 * T[0][None, :]] + rings
    rings = rings + [rings[-1] + 1.4 * t_end[None, :]]
    m_spine = _loft_closed_rings(rings, cap_start=True, cap_end=True)
    if rid_u in ("R07", "R08", "R09", "R10", "R11"):
        m_spine = m_spine - geom.build_collar_seating_trimmer()
    elif rid_u == "R06":
        c_h = cfg.collar_protrusion_mm
        poly_base = _d_key_poly(cfg.socket_w_mm + 0.6, cfg.socket_t_mm + 0.6, chamfer=1.2)
        r_b0 = np.column_stack([poly_base, np.full(len(poly_base), c_h + 0.22)])
        poly_top = _d_key_poly(8.0, 2.6, chamfer=0.6)
        r_b1 = np.column_stack([
            [pt[0] - 0.5 for pt in poly_top],
            [pt[1] + 4.4 for pt in poly_top],
            np.full(len(poly_top), c_h + 7.2),
        ])
        m_gusset = _transform_manifold(_loft_closed_rings([r_b0, r_b1]), geom.M_socket_world)
        m_spine = (m_spine + m_gusset) - geom.build_collar_seating_trimmer()
    elif rid_u in ("R04", "R05"):
        m_spine = m_spine - geom.build_collar_seating_trimmer()

    # Punch elongated through-bond EVA cement windows cleanly along the curved spine!
    # In R07, start first window cleanly above the reinforced root fairing (u >= 0.26) so root neck stays 100% solid!
    window_cutters: List[m3d.Manifold] = []
    u_win_start = 0.26 if rid_u in ("R07", "R08", "R09", "R10", "R11") else 0.20
    win_u_centers = np.linspace(u_win_start, 0.77, cfg.eva_core_n_windows)
    for uc in win_u_centers:
        Pw, Tw, Bw, Nw = geom.eval_frames(np.array([uc]))
        p_c, t_c, b_c, n_c = Pw[0], Tw[0], Bw[0], Nw[0]
        w_full = float(geom.width_profile(np.array([uc]))[0])
        w_core_here = max(6.0, w_full - 2.0 * cfg.eva_core_edge_inset_mm)
        win_w = max(3.6, w_core_here - (9.5 if rid_u == "R11" else 7.4))
        win_l = (15.5 if uc < 0.62 else 12.0) if rid_u == "R11" else (11.5 if uc < 0.62 else 9.5)
        if win_w < 3.6:
            continue
        poly = _rounded_rect_poly(win_w, win_l, min(0.45 * win_w, 3.2))
        cut = _extrude_poly_2d(poly, -12.0, +12.0)
        cam_c = float(geom.camber_profile(np.array([uc]))[0])
        M_w = np.eye(4, dtype=np.float64)
        M_w[:3, 0] = b_c
        M_w[:3, 1] = t_c
        M_w[:3, 2] = n_c
        M_w[:3, 3] = p_c + cam_c * n_c
        window_cutters.append(_transform_manifold(cut, M_w))

    tenon_extra_core = 1.60 if rid_u == "R11" else (1.00 if rid_u in ("R06", "R07", "R08", "R09", "R10") else 4.5)
    m_tenon = geom.build_base_tenon(extra_root_height_mm=tenon_extra_core)
    m_core = _batch_diff(m_spine, window_cutters) + m_tenon

    vol_cm3 = float(m_core.volume()) / 1000.0
    info = {
        "core_length_mm": round(geom.arc_length_mm * cfg.eva_core_u_end, 1),
        "edge_inset_mm": cfg.eva_core_edge_inset_mm,
        "core_volume_cm3": round(vol_cm3, 2),
        "core_mass_g": round(vol_cm3 * PLA_TOUGH_DENSITY_G_CM3, 1),
        "estimated_total_with_2mm_eva_g": round(vol_cm3 * PLA_TOUGH_DENSITY_G_CM3 + 2.6, 1),
        "through_bond_windows": len(window_cutters),
    }
    return m_core, info


# ---------------------------------------------------------------------------
# 8. Edition B2: Underside/Back Blending Cradle Support (for 4-6 mm EVA Foam)
# ---------------------------------------------------------------------------

def build_edition_b2_eva_underside_cradle_left(
    cfg: PopoiRoundConfig, geom: PopoiFeatherGeometry
) -> Tuple[m3d.Manifold, Dict[str, float]]:
    """
    Partial-coverage aerodynamic underside/back cradle support (`~56%` width, `82%` length)
    for gluing a shaped 4-6 mm EVA foam feather cleanly onto the front face!
    Feathers smoothly to a `0.95 mm` bevel edge along the rear/underside so it blends into the
    back of the feather without full front coverage, with glue-keying cutouts for contact cement!
    """
    u_arr = np.linspace(0.0, cfg.cradle_u_end, 92)
    P, T, B, N = geom.eval_frames(u_arr)
    W = geom.width_profile(u_arr)
    C = geom.camber_profile(u_arr)

    nv = 40
    thetas = np.linspace(0.0, 2.0 * math.pi, nv, endpoint=False)
    cos_t, sin_t = np.cos(thetas), np.sin(thetas)

    rid_u = cfg.round_id.upper()
    rings: List[np.ndarray] = []
    for i, u in enumerate(u_arr):
        # Partial coverage: ~56% width along belly, tapering smoothly to a sleek rib near tip
        w_cradle = max(7.5, W[i] * cfg.cradle_width_frac)
        tip_t = max(0.0, (u - (cfg.cradle_u_end - 0.16)) / 0.16)
        if tip_t > 0:
            w_cradle = max(5.2, w_cradle * math.sqrt(max(0.10, 1.0 - 0.80 * tip_t * tip_t)))

        t_frac = u / cfg.cradle_u_end
        spine_t = cfg.cradle_spine_thick_mm * (1.0 - 0.58 * t_frac)

        if rid_u in ("R07", "R08", "R09", "R10", "R11"):
            # Seamless long C2 reinforced root fairing (u=0..0.24, ~38-46 mm!) — ZERO separate gusset step!
            s_root = max(0.0, 1.0 - u / 0.24)
            s_root_c2 = s_root * s_root * (3.0 - 2.0 * s_root)
            min_cw = max(11.4, cfg.socket_w_mm + 5.0)
            w_cradle = max(w_cradle, min_cw * s_root_c2 + (min_cw - 2.9) * (1.0 - s_root_c2) if u < 0.24 else w_cradle)
            spine_t = spine_t + (max(4.6, 0.55 * cfg.socket_t_mm + 1.5) - spine_t) * (s_root_c2 ** 1.35)
            front_swell = max(3.8, 0.52 * cfg.socket_t_mm + 1.4) * (s_root_c2 ** 1.45)
            off_blend = 1.0 - s_root_c2
        else:
            if u < 0.08:
                w_cradle = max(w_cradle, 10.0)
                s_r = 1.0 - u / 0.08
                spine_t += 3.2 * (s_r ** 1.5)
            off_blend = min(1.0, max(0.0, u / 0.12))
            off_blend = off_blend * off_blend * (3.0 - 2.0 * off_blend)
            front_swell = 2.4 * (1.0 - off_blend)

        hw = 0.5 * w_cradle
        cam = C[i]
        eff_foam_off = cfg.cradle_foam_offset_mm * off_blend
        ring = np.zeros((nv, 3), dtype=np.float64)
        for k in range(nv):
            v_s = cos_t[k]
            v_full = v_s * (hw / max(1.0, 0.5 * W[i]))
            front_n = -eff_foam_off + cam * (1.0 - v_full * v_full)
            local_t = cfg.cradle_edge_thick_mm + (spine_t - cfg.cradle_edge_thick_mm) * ((1.0 - v_s * v_s) ** 0.85)
            if sin_t[k] >= 0.0:
                n_val = front_n + (0.14 + front_swell) * (sin_t[k] ** (0.95 if rid_u in ("R07", "R08", "R09", "R10", "R11") else 1.0))
            else:
                n_val = front_n - local_t * (abs(sin_t[k]) ** (0.82 if rid_u in ("R07", "R08", "R09", "R10", "R11") else 0.65))
            ring[k] = P[i] + (hw * v_s) * B[i] + n_val * N[i]
        rings.append(ring)

    if rid_u in ("R07", "R08", "R09", "R10", "R11"):
        rings = [rings[0] - 4.0 * T[0][None, :], rings[0] - 2.0 * T[0][None, :]] + rings
    elif rid_u == "R06":
        rings = [rings[0] - 4.5 * T[0][None, :], rings[0] - 2.2 * T[0][None, :]] + rings
    elif rid_u in ("R04", "R05"):
        rings = [rings[0] - 2.0 * T[0][None, :]] + rings
    rings = rings + [rings[-1] + 1.5 * T[-1][None, :]]
    m_cradle_body = _loft_closed_rings(rings, cap_start=True, cap_end=True)
    if rid_u in ("R07", "R08", "R09", "R10", "R11"):
        m_cradle_body = m_cradle_body - geom.build_collar_seating_trimmer()
    elif rid_u == "R06":
        c_h = cfg.collar_protrusion_mm
        poly_base = _d_key_poly(cfg.socket_w_mm + 0.6, cfg.socket_t_mm + 0.6, chamfer=1.2)
        r_b0 = np.column_stack([poly_base, np.full(len(poly_base), c_h + 0.22)])
        poly_top = _d_key_poly(8.4, 3.2, chamfer=0.6)
        r_b1 = np.column_stack([
            [pt[0] - 0.5 for pt in poly_top],
            [pt[1] + 5.2 for pt in poly_top],
            np.full(len(poly_top), c_h + 7.6),
        ])
        m_gusset_c = _transform_manifold(_loft_closed_rings([r_b0, r_b1]), geom.M_socket_world)
        m_cradle_body = (m_cradle_body + m_gusset_c) - geom.build_collar_seating_trimmer()
    elif rid_u in ("R04", "R05"):
        m_cradle_body = m_cradle_body - geom.build_collar_seating_trimmer()

    # Add 4 lightening / glue-key anchor holes cleanly above the reinforced root zone (u >= 0.27 in R07!)
    cutters: List[m3d.Manifold] = []
    u_cradle_win0 = 0.27 if rid_u in ("R07", "R08", "R09", "R10", "R11") else 0.22
    for uc in np.linspace(u_cradle_win0, 0.70, 4):
        Pw, Tw, Bw, Nw = geom.eval_frames(np.array([uc]))
        p_c, t_c, b_c, n_c = Pw[0], Tw[0], Bw[0], Nw[0]
        w_here = float(geom.width_profile(np.array([uc]))[0]) * cfg.cradle_width_frac
        cw = max(3.2, w_here - 9.0)
        if cw < 3.2:
            continue
        poly = _rounded_rect_poly(cw, 9.0, min(0.45 * cw, 2.6))
        cut = _extrude_poly_2d(poly, -14.0, +14.0)
        cam_c = float(geom.camber_profile(np.array([uc]))[0])
        M_w = np.eye(4, dtype=np.float64)
        M_w[:3, 0] = b_c
        M_w[:3, 1] = t_c
        M_w[:3, 2] = n_c
        M_w[:3, 3] = p_c + (cam_c - cfg.cradle_foam_offset_mm) * n_c
        cutters.append(_transform_manifold(cut, M_w))

    tenon_extra_cradle = 1.60 if rid_u == "R11" else (1.00 if rid_u in ("R06", "R07", "R08", "R09", "R10") else 4.5)
    m_tenon = geom.build_base_tenon(extra_root_height_mm=tenon_extra_cradle)
    m_cradle = _batch_diff(m_cradle_body, cutters) + m_tenon

    vol_cm3 = float(m_cradle.volume()) / 1000.0
    info = {
        "cradle_length_mm": round(geom.arc_length_mm * cfg.cradle_u_end, 1),
        "width_coverage_pct": round(100.0 * cfg.cradle_width_frac, 0),
        "cradle_volume_cm3": round(vol_cm3, 2),
        "cradle_mass_g": round(vol_cm3 * PLA_TOUGH_DENSITY_G_CM3, 1),
        "estimated_total_with_5mm_eva_g": round(vol_cm3 * PLA_TOUGH_DENSITY_G_CM3 + 3.4, 1),
    }
    return m_cradle, info


# ---------------------------------------------------------------------------
# 9. 1:1 Exact Arc-Length UV-Unwrapped EVA Foam Stencil (STL + 1:1 US Letter PDF)
# ---------------------------------------------------------------------------

def build_eva_foam_stencil_stl(
    cfg: PopoiRoundConfig, geom: PopoiFeatherGeometry, out_pdf: Optional[Path] = None
) -> Tuple[m3d.Manifold, Dict[str, float]]:
    """
    Creates an exact 1:1 flat unwrapped tracing stencil (`1.8 mm` thick, prints 100% flat!)
    matching the EXACT surface arc-length `s(u)` and curved half-width `w_arc(u)` of our 3D feather!
    Includes:
      - Exact outer EVA foam cutting silhouette (add +1.5 mm wrap allowance for 2 mm sandwich!)
      - Pierced tracing stencil slots for BOTH red-orange chevron stripes!
      - Base centerline alignment notch + subtle core-outline alignment pinholes
      - Official full `@CosplayDad3D` Primary Armorer's Shield (`COSPLAY / DAD 3D`, 21 mm)
        cleanly debossed into the lower flat body!
    Also optionally exports a 1:1 scale US Letter PDF with 50 mm calibration bar!
    """
    L = geom.arc_length_mm
    us = np.linspace(0.0, 1.0, 140)
    P3, T3, B3, _ = geom.eval_frames(us)
    W = geom.width_profile(us)
    C = geom.camber_profile(us)
    # True surface half-width across cambered cross-section: sqrt((w/2)^2 + camber^2) + 1.4mm foam wrap margin
    half_w_flat = np.hypot(0.5 * W, C) + 1.4
    s_mm = us * L

    # Exact geodesic 2D developable unwrap! Integrates in-plane curvature dtheta = dot(dT, B) so
    # curved Popoi tip flicks (R11+) unwrap to exact zero-stretch flat 2mm EVA patterns!
    ds_u = L / (len(us) - 1)
    theta_2d = np.zeros(len(us), dtype=np.float64)
    if cfg.iconic_remake_plume:
        for i in range(1, len(us)):
            dT = T3[i] - T3[i - 1]
            theta_2d[i] = theta_2d[i - 1] + float(np.dot(dT, B3[i - 1]))
    t2d = np.column_stack([np.sin(theta_2d), np.cos(theta_2d)])
    b2d = np.column_stack([np.cos(theta_2d), -np.sin(theta_2d)])
    c2d = np.zeros((len(us), 2), dtype=np.float64)
    for i in range(1, len(us)):
        c2d[i] = c2d[i - 1] + 0.5 * (t2d[i - 1] + t2d[i]) * ds_u

    def _pt2d(u_val: float, v_signed: float, margin_extra: float = 0.0) -> Tuple[float, float]:
        u_c = max(0.0, min(1.0, float(u_val)))
        idx_f = u_c * (len(us) - 1)
        i0 = min(len(us) - 2, int(idx_f))
        f = idx_f - i0
        cc = c2d[i0] * (1.0 - f) + c2d[i0 + 1] * f
        bb = b2d[i0] * (1.0 - f) + b2d[i0 + 1] * f
        bb /= max(1e-9, float(np.linalg.norm(bb)))
        hw = float(half_w_flat[i0] * (1.0 - f) + half_w_flat[i0 + 1] * f) + margin_extra
        pt = cc + (v_signed * hw) * bb
        return float(pt[0]), float(pt[1])

    # Outer 2D outline polygon
    right_side = [(float(c2d[i, 0] + half_w_flat[i] * b2d[i, 0]), float(c2d[i, 1] + half_w_flat[i] * b2d[i, 1])) for i in range(len(us))]
    tip_hw = float(half_w_flat[-1])
    tip_c, tip_t, tip_b = c2d[-1], t2d[-1], b2d[-1]
    tip_cap = [
        (float(tip_c[0] + tip_hw * math.cos(a) * tip_b[0] + 2.2 * math.sin(a) * tip_t[0]),
         float(tip_c[1] + tip_hw * math.cos(a) * tip_b[1] + 2.2 * math.sin(a) * tip_t[1]))
        for a in np.linspace(0.0, math.pi, 13)[1:-1]
    ]
    left_side = [(float(c2d[i, 0] - half_w_flat[i] * b2d[i, 0]), float(c2d[i, 1] - half_w_flat[i] * b2d[i, 1])) for i in range(len(us) - 1, -1, -1)]
    outline_2d = right_side + tip_cap + left_side
    thk = 1.8
    stencil = _extrude_poly_2d(outline_2d, 0.0, thk)

    # Pierced tracing stencil slots for Popoi's chevrons (2 classic bands OR 3 remake bands!)
    slot_cutters: List[m3d.Manifold] = []
    if len(cfg.chevron_borders_u) == 4:
        # 3 remake chevron bands with crisp 2.2 mm inter-band bridges (shrink each band slightly so slots stay distinct!)
        band_pairs = [
            (cfg.chevron_borders_u[0] + 0.008, cfg.chevron_borders_u[1] - 0.008),
            (cfg.chevron_borders_u[1] + 0.008, cfg.chevron_borders_u[2] - 0.008),
            (cfg.chevron_borders_u[2] + 0.008, cfg.chevron_borders_u[3] - 0.008),
        ]
    else:
        band_pairs = [
            (cfg.chevron1_u_apex - 0.5 * cfg.chevron_band_du, cfg.chevron1_u_apex + 0.5 * cfg.chevron_band_du),
            (cfg.chevron2_u_apex - 0.5 * cfg.chevron_band_du, cfg.chevron2_u_apex + 0.5 * cfg.chevron_band_du),
        ]
    for u_lo_0, u_hi_0 in band_pairs:
        for side_s in (-1.0, +1.0):
            v_lo = 0.09
            v_hi = 0.80
            pts_slot = []
            for v in np.linspace(v_lo, v_hi, 10):
                u_v = min(0.985, u_lo_0 + cfg.chevron_slope_v * v)
                pts_slot.append(_pt2d(u_v, side_s * v))
            for v in np.linspace(v_hi, v_lo, 10):
                u_v = min(0.992, u_hi_0 + cfg.chevron_slope_v * v)
                pts_slot.append(_pt2d(u_v, side_s * v))
            slot_cutters.append(_extrude_poly_2d(pts_slot, -1.0, thk + 1.0))

    # Small base centerline socket-alignment notch + 2 core-alignment pinholes
    notch = _extrude_poly_2d([(-1.4, -1.0), (1.4, -1.0), (0.0, 5.0)], -1.0, thk + 1.0)
    slot_cutters.append(notch)
    for u_pin in (0.14, 0.39):
        px, py = _pt2d(u_pin, 0.0)
        pin = m3d.Manifold.cylinder(thk + 2.0, 1.2, 1.2, 20, True).translate([px, py, 0.5 * thk])
        slot_cutters.append(pin)

    stencil = _batch_diff(stencil, slot_cutters)

    # Deboss official full `COSPLAY / DAD 3D` Armorer's Shield (`22.0 mm` width, `0.68 mm` depth)
    # right in the broad flat lower white belly!
    import tempfile
    try:
        mark_x, mark_y = _pt2d(0.26 if cfg.iconic_remake_plume else 0.34, 0.0)
        with tempfile.TemporaryDirectory() as td:
            c_stl = Path(td) / "shield_cutter.stl"
            mm_stamp.write_vgroove_cutter_stl(
                c_stl,
                kind="full",
                shield_width_mm=22.0 if cfg.iconic_remake_plume else 21.0,
                max_depth_mm=0.68,
                grid_step_mm=0.14,
            )
            cm = trimesh.load_mesh(str(c_stl), force="mesh", process=True)
            m_mark = _ensure_positive_manifold(cm.vertices, cm.faces).translate([float(mark_x), float(mark_y), float(thk)])
            stencil_marked = stencil - m_mark
            if stencil_marked.status() == m3d.Error.NoError and stencil_marked.volume() > 0:
                stencil = stencil_marked
    except Exception as exc:
        print(f"  [warn] Maker's mark skipped: {exc}")

    # Optional 1:1 true-scale US Letter PDF export (ReportLab)
    if out_pdf is not None:
        _export_eva_template_pdf(cfg, geom, s_mm, half_w_flat, out_pdf, c2d=c2d, b2d=b2d)

    bb_s = stencil.bounding_box()
    vol_cm3 = float(stencil.volume()) / 1000.0
    return stencil, {
        "stencil_length_mm": round(float(bb_s[4] - bb_s[1]), 1),
        "stencil_max_width_mm": round(float(bb_s[3] - bb_s[0]), 1),
        "stencil_mass_g": round(vol_cm3 * PLA_TOUGH_DENSITY_G_CM3, 1),
    }


def _export_eva_template_pdf(
    cfg: PopoiRoundConfig,
    geom: PopoiFeatherGeometry,
    s_mm: np.ndarray,
    half_w_flat: np.ndarray,
    out_pdf: Path,
    c2d: Optional[np.ndarray] = None,
    b2d: Optional[np.ndarray] = None,
) -> None:
    """Export a 1:1 true-scale US Letter PDF pattern with 50 mm scale bar + stripe guides."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(out_pdf), pagesize=letter)
    pw, ph = letter  # 215.9 x 279.4 mm
    L = geom.arc_length_mm
    if c2d is None:
        c2d = np.column_stack([np.zeros_like(s_mm), s_mm])
    if b2d is None:
        b2d = np.column_stack([np.ones_like(s_mm), np.zeros_like(s_mm)])

    def _pdf_pt(u_val: float, v_signed: float, sign_x: float = 1.0, hw_override: Optional[float] = None) -> Tuple[float, float]:
        u_c = max(0.0, min(1.0, float(u_val)))
        idx_f = u_c * (len(s_mm) - 1)
        i0 = min(len(s_mm) - 2, int(idx_f))
        f = idx_f - i0
        cc = c2d[i0] * (1.0 - f) + c2d[i0 + 1] * f
        bb = b2d[i0] * (1.0 - f) + b2d[i0 + 1] * f
        bb /= max(1e-9, float(np.linalg.norm(bb)))
        hw = hw_override if hw_override is not None else float(half_w_flat[i0] * (1.0 - f) + half_w_flat[i0 + 1] * f)
        pt = cc + (v_signed * hw) * bb
        return float(sign_x * pt[0]), float(pt[1])

    # Header
    c.setFont("Helvetica-Bold", 13.5)
    c.setFillColor(colors.HexColor("#111827"))
    c.drawString(14 * mm, ph - 16 * mm, "Popoi (Secret of Mana) Hair Feathers — 1:1 EVA Foam Cutting & Stripe Pattern")
    c.setFont("Helvetica", 9.0)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawString(
        14 * mm,
        ph - 22 * mm,
        f"Print at 100% ACTUAL SIZE (Do NOT 'Fit to Page'). Verify the 50 mm ruler below before cutting! True arc length: {L:.1f} mm.",
    )

    # 50 mm Calibration Scale Bar
    bx, by = 14 * mm, ph - 34 * mm
    c.setStrokeColor(colors.black)
    c.setLineWidth(1.2)
    c.rect(bx, by, 50 * mm, 5.5 * mm, stroke=1, fill=0)
    for k in range(0, 50, 10):
        if (k // 10) % 2 == 0:
            c.setFillColor(colors.HexColor("#111827"))
            c.rect(bx + k * mm, by, 10 * mm, 5.5 * mm, stroke=0, fill=1)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(bx + 53 * mm, by + 1.3 * mm, "50.0 mm EXACT SCALE CHECK (10 mm squares)")

    # Place Left & Right mirror patterns cleanly on US Letter (215.9 x 279.4 mm)
    if cfg.iconic_remake_plume:
        specs = [(56 * mm, -1.0, "RIGHT FEATHER (Cut 2x of 2 mm EVA)"), (160 * mm, +1.0, "LEFT FEATHER (Cut 2x of 2 mm EVA)")]
        base_y = 32 * mm
    else:
        specs = [(62 * mm, +1.0, "FEATHER PATTERN A (Cut 2x Left)"), (146 * mm, -1.0, "FEATHER PATTERN B (Cut 2x Right)")]
        base_y = 42 * mm

    for cx, sx, lbl in specs:
        # Outer foam silhouette
        p = c.beginPath()
        pts_r = [_pdf_pt(i / (len(s_mm) - 1), +1.0, sx) for i in range(len(s_mm))]
        pts_l = [_pdf_pt(i / (len(s_mm) - 1), -1.0, sx) for i in range(len(s_mm) - 1, -1, -1)]
        all_o = pts_r + pts_l
        p.moveTo(cx + all_o[0][0] * mm, base_y + all_o[0][1] * mm)
        for px, py in all_o[1:]:
            p.lineTo(cx + px * mm, base_y + py * mm)
        p.close()
        c.setStrokeColor(colors.HexColor("#111827"))
        c.setLineWidth(1.4)
        c.setFillColor(colors.HexColor("#F8FAFC"))
        c.drawPath(p, stroke=1, fill=1)

        # Dashed inner outline showing 2mm EVA Sandwich Core footprint
        c.saveState()
        c.setDash(3, 3)
        c.setStrokeColor(colors.HexColor("#3B82F6"))
        c.setLineWidth(0.9)
        pc = c.beginPath()
        us_core = np.linspace(0.05, cfg.eva_core_u_end, 60)
        wc_half = np.maximum(3.0, 0.5 * geom.width_profile(us_core) - cfg.eva_core_edge_inset_mm)
        cr_pts = [_pdf_pt(float(u), +1.0, sx, float(hw)) for u, hw in zip(us_core, wc_half)]
        cl_pts = [_pdf_pt(float(u), -1.0, sx, float(hw)) for u, hw in zip(us_core[::-1], wc_half[::-1])]
        all_c = cr_pts + cl_pts
        pc.moveTo(cx + all_c[0][0] * mm, base_y + all_c[0][1] * mm)
        for px, py in all_c[1:]:
            pc.lineTo(cx + px * mm, base_y + py * mm)
        pc.close()
        c.drawPath(pc, stroke=1, fill=0)
        c.restoreState()

        # Chevron Stripe Guides (3-band Remake Pink/Yellow/Blue OR 2-band Red-Orange!)
        if len(cfg.chevron_borders_u) == 4:
            stripe_specs = [
                (cfg.chevron_borders_u[0], cfg.chevron_borders_u[1], "#E85A6B", "#B83B4A"),
                (cfg.chevron_borders_u[1], cfg.chevron_borders_u[2], "#F2C94C", "#C49A1D"),
                (cfg.chevron_borders_u[2], cfg.chevron_borders_u[3], "#38AEE0", "#1E7FA8"),
            ]
        else:
            stripe_specs = [
                (cfg.chevron1_u_apex - 0.5 * cfg.chevron_band_du, cfg.chevron1_u_apex + 0.5 * cfg.chevron_band_du, "#E04820", "#B83210"),
                (cfg.chevron2_u_apex - 0.5 * cfg.chevron_band_du, cfg.chevron2_u_apex + 0.5 * cfg.chevron_band_du, "#E04820", "#B83210"),
            ]
        for u_lo_0, u_hi_0, fill_hex, stroke_hex in stripe_specs:
            ps = c.beginPath()
            vs = np.linspace(-1.0, 1.0, 31)
            pts_lo = [_pdf_pt(min(0.99, u_lo_0 + cfg.chevron_slope_v * abs(v)), float(v), sx) for v in vs]
            pts_hi = [_pdf_pt(min(0.995, u_hi_0 + cfg.chevron_slope_v * abs(v)), float(v), sx) for v in vs[::-1]]
            all_s = pts_lo + pts_hi
            ps.moveTo(cx + all_s[0][0] * mm, base_y + all_s[0][1] * mm)
            for px, py in all_s[1:]:
                ps.lineTo(cx + px * mm, base_y + py * mm)
            ps.close()
            c.setFillColor(colors.HexColor(fill_hex))
            c.setStrokeColor(colors.HexColor(stroke_hex))
            c.setLineWidth(0.7)
            c.drawPath(ps, stroke=1, fill=1)

        # Curved centerline & Label
        c.setStrokeColor(colors.HexColor("#94A3B8"))
        c.setLineWidth(0.55)
        pcen = c.beginPath()
        c0 = _pdf_pt(0.0, 0.0, sx)
        pcen.moveTo(cx + c0[0] * mm, base_y + c0[1] * mm)
        for i in range(4, len(s_mm), 4):
            ci = _pdf_pt(i / (len(s_mm) - 1), 0.0, sx)
            pcen.lineTo(cx + ci[0] * mm, base_y + ci[1] * mm)
        c.drawPath(pcen, stroke=1, fill=0)
        c.setFillColor(colors.HexColor("#111827"))
        c.setFont("Helvetica-Bold", 8.5)
        c.drawCentredString(cx, base_y - 10 * mm, lbl)

    # Fabrication legend at bottom
    c.setFont("Helvetica", 8.2)
    c.setFillColor(colors.HexColor("#334155"))
    c.drawString(14 * mm, 14 * mm, "2 mm EVA Foam Sandwich Build: Cut 2x Left + 2x Right skins from 2 mm EVA foam. Contact-cement 2 skins over each 3D-printed Core (dashed blue line),")
    c.drawString(14 * mm, 9.5 * mm, "pressing firmly through the glue windows & around the outer rim. Sand edge smooth, heat-seal, prime (Plasti Dip/Flexbond), paint White + Coral-Pink/Yellow/Blue chevrons!")
    c.showPage()
    c.save()


# ---------------------------------------------------------------------------
# 10. Print-Oriented Exports + Boolean Cutaways + Full Round Runner
# ---------------------------------------------------------------------------

def _orient_feather_for_print(m_world: m3d.Manifold, geom: PopoiFeatherGeometry) -> m3d.Manifold:
    """
    Orient a feather/core/cradle cleanly onto the Bambu build plate (`Z = 0`):
      - Align the D-key tenon axis cleanly upward (+Z) with a slight optimal pitch so the
        underside faces slightly downward (tree supports touch ONLY hidden underside!) and
        the flat tenon base rests squarely at `Z = 0.000 mm`!
    """
    # Transform from world into socket frame (where tenon axis = +Z, tenon base sits near Z = z_bot)
    M_inv = np.linalg.inv(geom.M_socket_world)
    m_sock = _transform_manifold(m_world, M_inv)
    bb = m_sock.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    m_bed = m_sock.translate([-cx, -cy, -bb[2]])
    return m_bed


def _audit_mannequin_clash(part_stl: Path, head_mesh: trimesh.Trimesh) -> Dict[str, float]:
    """Exact watertight boolean clash & minimum scalp clearance against Adult Head Mannequin."""
    tm = trimesh.load_mesh(str(part_stl), force="mesh", process=False)
    m_part = _ensure_positive_manifold(tm.vertices, tm.faces)
    m_head = _ensure_positive_manifold(head_mesh.vertices, head_mesh.faces)
    clash = m_part ^ m_head
    clash_vol = float(clash.volume()) if not clash.is_empty() else 0.0
    # Signed/unsigned minimum distance from part vertices to head surface
    tree = cKDTree(np.asarray(head_mesh.vertices, dtype=np.float64))
    dists, _ = tree.query(np.asarray(tm.vertices, dtype=np.float64), k=1)
    return {
        "clash_volume_mm3": round(clash_vol, 4),
        "min_vertex_clearance_mm": round(float(dists.min()), 2),
    }


def _audit_socket_interference(hb_world: m3d.Manifold, feather_world: m3d.Manifold) -> float:
    """Verify exact 0.0000 mm^3 assembly overlap between headband and seated feather tenon!"""
    inter = hb_world ^ feather_world
    return round(float(inter.volume()) if not inter.is_empty() else 0.0, 4)


def build_round(round_id: str) -> Dict[str, object]:
    cfg = get_round_config(round_id)
    out_dir = LAB_OUT_DIR / "rounds" / cfg.round_id
    out_dir.mkdir(parents=True, exist_ok=True)
    print_dir = out_dir / "print_oriented"
    print_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Building Popoi Hair Feathers AutoLab {cfg.round_id} ===")
    head_mesh = load_mannequin("head")
    plane = HeadbandCoronalPlane(cfg, head_mesh)

    # 0. Shared Plain Hidden Under-Wig Headband
    hb_world, hb_info = build_hidden_headband(cfg, plane)
    hb_print = _transform_manifold(hb_world, plane.world_to_flat_print_mat4())
    # Center flat headband on XY=0, Z=0
    bb_hb = hb_print.bounding_box()
    hb_print = hb_print.translate([-0.5 * (bb_hb[0] + bb_hb[3]), -0.5 * (bb_hb[1] + bb_hb[4]), -bb_hb[2]])

    # Feather geometry engine
    geom = PopoiFeatherGeometry(cfg, plane)
    print(f"  Calibrated 3D feather arc length: {geom.arc_length_mm:.2f} mm (target {cfg.target_arc_len_mm:.1f} mm)")

    # 1. Edition A: Ultra-Light Hollow 3D-Printed Feathers (PLA Tough)
    f_hollow_L, hollow_info = build_edition_a_hollow_feather_left(cfg, geom)
    f_hollow_R = _mirror_x_manifold(f_hollow_L)
    # Full assembled worn preview STL (for CV Silhouette Diff & Mannequin Fit!)
    asm_hollow_world = _batch_union([hb_world, f_hollow_L, f_hollow_R])

    # 2. Edition B1: 2 mm EVA Foam Sandwich Internal Core Spines
    core_L, core_info = build_edition_b1_eva_sandwich_core_left(cfg, geom)
    core_R = _mirror_x_manifold(core_L)
    asm_core_world = _batch_union([hb_world, core_L, core_R])

    # 3. Edition B2: EVA Underside/Back Blending Cradles
    cradle_L, cradle_info = build_edition_b2_eva_underside_cradle_left(cfg, geom)
    cradle_R = _mirror_x_manifold(cradle_L)
    asm_cradle_world = _batch_union([hb_world, cradle_L, cradle_R])

    # 4. 1:1 EVA Foam Tracing & Stripe Stencil + 1:1 US Letter PDF
    pdf_path = out_dir / "Popoi_EVA_Foam_Template_1to1_USLetter.pdf"
    stencil_m, stencil_info = build_eva_foam_stencil_stl(cfg, geom, out_pdf=pdf_path)
    bb_st = stencil_m.bounding_box()
    stencil_print = stencil_m.translate([-0.5 * (bb_st[0] + bb_st[3]), -0.5 * (bb_st[1] + bb_st[4]), -bb_st[2]])

    # 5. True Boolean Cross-Section Cutaways (for Honest Engineering Audit!)
    # 5a. Hollow feather cross-section slice right through belly (shows exact 1.45 mm wall + hollow vault!)
    P_mid, T_mid, B_mid, N_mid = geom.eval_frames(np.array([0.38]))
    # Cut away the upper half above u=0.38 plane using a huge half-space box along +T_mid
    cut_box = m3d.Manifold.cube([320.0, 320.0, 320.0], True).translate([0.0, 0.0, 160.0])
    M_cut = np.eye(4, dtype=np.float64)
    M_cut[:3, 0] = B_mid[0]
    M_cut[:3, 1] = N_mid[0]
    M_cut[:3, 2] = T_mid[0]
    M_cut[:3, 3] = P_mid[0]
    hollow_cutaway = f_hollow_L - _transform_manifold(cut_box, M_cut)

    # 5b. Socket engagement cutaway (slice headband + seated feather front half off right at socket center!)
    _, _, col_nc = plane.collar_n_bounds()
    sock_cut_local = m3d.Manifold.cube([400.0, 400.0, 200.0], True).translate([0.0, 0.0, float(col_nc - 100.0)])
    sock_cut_world = _transform_manifold(sock_cut_local, plane.plane_to_world_mat4())
    hb_socket_cut = hb_world - sock_cut_world
    f_socket_cut = f_hollow_L - sock_cut_world

    # Export all world-coordinate STLs + print-oriented STLs + check watertightness!
    exports: Dict[str, Tuple[m3d.Manifold, Path]] = {
        "headband_world": (hb_world, out_dir / "01_Popoi_Hidden_Headband_Worn_mm.stl"),
        "hollow_L_world": (f_hollow_L, out_dir / "02A_Feather_Hollow3D_Left_Worn_mm.stl"),
        "hollow_R_world": (f_hollow_R, out_dir / "02B_Feather_Hollow3D_Right_Worn_mm.stl"),
        "core_L_world": (core_L, out_dir / "03A_EVA_Sandwich_Core_Left_Worn_mm.stl"),
        "core_R_world": (core_R, out_dir / "03B_EVA_Sandwich_Core_Right_Worn_mm.stl"),
        "cradle_L_world": (cradle_L, out_dir / "04A_EVA_Underside_Cradle_Left_Worn_mm.stl"),
        "cradle_R_world": (cradle_R, out_dir / "04B_EVA_Underside_Cradle_Right_Worn_mm.stl"),
        "asm_hollow_world": (asm_hollow_world, out_dir / "90_Assembly_Hollow3D_Worn_mm.stl"),
        "asm_core_world": (asm_core_world, out_dir / "91_Assembly_EVACore_Worn_mm.stl"),
        "asm_cradle_world": (asm_cradle_world, out_dir / "92_Assembly_EVACradle_Worn_mm.stl"),
        "cut_hollow": (hollow_cutaway, out_dir / "95_Cutaway_HollowWall_mm.stl"),
        "cut_sock_hb": (hb_socket_cut, out_dir / "96A_Cutaway_Socket_Headband_mm.stl"),
        "cut_sock_f": (f_socket_cut, out_dir / "96B_Cutaway_Socket_Feather_mm.stl"),
        # Print-oriented individual STLs for Bambu Studio .3mf packing!
        "print_headband": (hb_print, print_dir / "01_Popoi_Hidden_Headband_mm.stl"),
        "print_hollow_L": (_orient_feather_for_print(f_hollow_L, geom), print_dir / "02A_Feather_Hollow3D_Left_mm.stl"),
        "print_hollow_R": (_mirror_x_manifold(_orient_feather_for_print(f_hollow_L, geom)), print_dir / "02B_Feather_Hollow3D_Right_mm.stl"),
        "print_core_L": (_orient_feather_for_print(core_L, geom), print_dir / "03A_EVA_Sandwich_Core_Left_mm.stl"),
        "print_core_R": (_mirror_x_manifold(_orient_feather_for_print(core_L, geom)), print_dir / "03B_EVA_Sandwich_Core_Right_mm.stl"),
        "print_cradle_L": (_orient_feather_for_print(cradle_L, geom), print_dir / "04A_EVA_Underside_Cradle_Left_mm.stl"),
        "print_cradle_R": (_mirror_x_manifold(_orient_feather_for_print(cradle_L, geom)), print_dir / "04B_EVA_Underside_Cradle_Right_mm.stl"),
        "print_stencil": (stencil_print, print_dir / "05_EVA_Foam_Cutting_Template_mm.stl"),
    }

    qa_results: Dict[str, Dict[str, object]] = {}
    all_watertight = True
    for key, (mani, path) in exports.items():
        if key.startswith("asm_"):
            # Assembly previews have 3 intentionally zero-interference parts (headband + L + R),
            # so write all triangles cleanly via trimesh without dropping disjoint components!
            mesh_m = mani.to_mesh()
            tm_asm = trimesh.Trimesh(
                vertices=np.asarray(mesh_m.vert_properties, dtype=np.float32),
                faces=np.asarray(mesh_m.tri_verts, dtype=np.int64),
                process=False,
            )
            tm_asm.export(str(path))
        else:
            export_binary_stl_from_manifold(mani, path)
        qa = audit_stl_watertight(path)
        n_islands = len(mani.decompose())
        ok = (
            qa["open_edges"] == 0
            and qa["nonmanifold_edges"] == 0
            and qa["degenerate_tris"] == 0
            and qa["flipped_edges"] == 0
            and n_islands == 1
        )
        if key.startswith("print_") or key.endswith("_world"):
            if not ok and not key.startswith("asm_"):
                all_watertight = False
        qa_results[key] = {
            "path": str(path),
            "tris": qa["triangles"],
            "open_edges": qa["open_edges"],
            "nonmanifold_edges": qa["nonmanifold_edges"],
            "degenerate_tris": qa["degenerate_tris"],
            "flipped_edges": qa["flipped_edges"],
            "islands": n_islands,
            "ok": ok,
        }

    # Exact Mechanical & Wearable QA
    hb_clash = _audit_mannequin_clash(exports["headband_world"][1], head_mesh)
    asm_clash = _audit_mannequin_clash(exports["asm_hollow_world"][1], head_mesh)
    feather_clash = _audit_mannequin_clash(exports["hollow_L_world"][1], head_mesh)
    sock_inter_hollow = _audit_socket_interference(hb_world, f_hollow_L)
    sock_inter_core = _audit_socket_interference(hb_world, core_L)
    sock_inter_cradle = _audit_socket_interference(hb_world, cradle_L)

    # Measure full assembly bounding box
    bb_asm = asm_hollow_world.bounding_box()
    asm_dims = {
        "width_x_mm": round(float(bb_asm[3] - bb_asm[0]), 1),
        "depth_y_mm": round(float(bb_asm[4] - bb_asm[1]), 1),
        "height_z_mm": round(float(bb_asm[5] - bb_asm[2]), 1),
        "tip_to_tip_mm": round(float(bb_asm[3] - bb_asm[0]), 1),
    }

    # Save exact 3D spine & chevron-mask parameters so Blender painted preview renders
    # razor-accurate V-chevron stripes matching the sculpted V-grooves to the millimeter!
    us_meta = np.linspace(0.0, 1.0, 65)
    Pm, Tm, Bm, Nm = geom.eval_frames(us_meta)
    Wm = geom.width_profile(us_meta)
    stripe_meta = {
        "u": us_meta.tolist(),
        "P": Pm.tolist(),
        "B": Bm.tolist(),
        "W": Wm.tolist(),
        "c1": cfg.chevron1_u_apex,
        "c2": cfg.chevron2_u_apex,
        "du": cfg.chevron_band_du,
        "slope": cfg.chevron_slope_v,
        "borders": list(cfg.chevron_borders_u),
        "cut_mid_P": P_mid[0].tolist(),
        "cut_mid_T": T_mid[0].tolist(),
        "cut_mid_N": N_mid[0].tolist(),
        "collar_exit": geom.collar_exit_world.tolist(),
    }
    (out_dir / f"stripe_meta_{cfg.round_id}.json").write_text(json.dumps(stripe_meta), encoding="utf-8")

    report = {
        "round_id": cfg.round_id,
        "config": asdict(cfg),
        "all_parts_watertight": all_watertight,
        "assembly_dims_mm": asm_dims,
        "headband": hb_info,
        "edition_a_hollow_3d": hollow_info,
        "edition_b1_eva_sandwich_core": core_info,
        "edition_b2_eva_underside_cradle": cradle_info,
        "eva_stencil": stencil_info,
        "wearable_fit_qa": {
            "headband_mannequin": hb_clash,
            "assembly_mannequin": asm_clash,
            "feather_mannequin": feather_clash,
            "snug_spring_preload_mode": cfg.snug_spring_fit,
            "socket_interference_hollow_mm3": sock_inter_hollow,
            "socket_interference_core_mm3": sock_inter_core,
            "socket_interference_cradle_mm3": sock_inter_cradle,
            "pass": (
                all_watertight
                and (feather_clash["clash_volume_mm3"] == 0.0 if cfg.snug_spring_fit else (hb_clash["clash_volume_mm3"] == 0.0 and asm_clash["clash_volume_mm3"] == 0.0))
                and sock_inter_hollow == 0.0
                and sock_inter_core == 0.0
                and sock_inter_cradle == 0.0
            ),
        },
        "mesh_qa": qa_results,
    }
    (out_dir / f"build_report_{cfg.round_id}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Print crisp engineering summary
    print(f"  Headband:          {hb_info['headband_mass_g']:.1f} g | Mannequin clash: {hb_clash['clash_volume_mm3']:.4f} mm^3 (min gap {hb_clash['min_vertex_clearance_mm']} mm)")
    print(f"  Edition A Hollow:  {hollow_info['hollow_mass_g']:.1f} g/ea (vs {hollow_info['solid_mass_g']:.1f} g solid, -{hollow_info['weight_savings_pct']:.1f}%) | Total kit: {hb_info['headband_mass_g'] + 2*hollow_info['hollow_mass_g']:.1f} g")
    print(f"  Edition B1 Core:   {core_info['core_mass_g']:.1f} g/ea (+2mm EVA ~{core_info['estimated_total_with_2mm_eva_g']:.1f} g/ea) | {core_info['through_bond_windows']} glue windows")
    print(f"  Edition B2 Cradle: {cradle_info['cradle_mass_g']:.1f} g/ea (+5mm EVA ~{cradle_info['estimated_total_with_5mm_eva_g']:.1f} g/ea)")
    print(f"  1:1 EVA Stencil:   {stencil_info['stencil_mass_g']:.1f} g ({stencil_info['stencil_length_mm']} x {stencil_info['stencil_max_width_mm']} mm) + PDF")
    print(f"  Socket Interf.:    Hollow={sock_inter_hollow}, Core={sock_inter_core}, Cradle={sock_inter_cradle} mm^3")
    print(f"  Watertight ALL:    {all_watertight} | Wearable QA PASS: {report['wearable_fit_qa']['pass']}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("round_id", nargs="?", default="R01")
    args = parser.parse_args()
    build_round(args.round_id)
