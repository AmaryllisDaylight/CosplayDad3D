"""
AutoLab Execution Runner — Stealth Feline Filigree Coasters & Matching Caddy
=============================================================================
Builds parameterized rounds (r1, r2, r3, ...), enforces zero-tolerance
watertight/spike/DfAM QA + real 3D coaster-in-caddy clash checks, renders
honest monochrome matte-clay studio audit boards via `cosplaydad.cad.render`,
and writes all heavy artifacts strictly to Google Drive.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List

import manifold3d as mf
from PIL import Image, ImageDraw, ImageFont

# Allow running directly as a script
THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from cosplaydad.cad import render, stl_io
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_drive_root

from feline_filigree import (
    CaddySpec,
    CatButtMotifSpec,
    CoasterSpec,
    build_showcase_assembly,
    build_stealth_caddy,
    build_stealth_coaster,
)


def get_round_specs(round_id: str):
    """Named evolutionary variants for systematic AutoLab A/B convergence."""
    if round_id == "r1":
        motif = CatButtMotifSpec()
        coaster = CoasterSpec()
        caddy = CaddySpec()
        desc = "R1 Baseline: 22-cat radial coaster + 26-cat fluted collar caddy (46-deg overhang clamp)"
    elif round_id == "r2":
        # Post-R1 Diagnosis Upgrade:
        # 1) Fixed _smin sign-flip bug that flattened R1 coaster cats!
        # 2) Tighter shoulder-to-shoulder Victorian frieze density (width_scale=1.14, 22 coaster / 28 caddy cats)
        # 3) Bolder plump haunches, crisper bevels (0.072), bolder sweeping baroque S-tails & sharper 'x'
        # 4) Recessed frieze channel (-0.75 mm) + deeper architectural flutes (1.60 mm) + sleeker 21 mm U-slot!
        motif = CatButtMotifSpec(
            width_scale=1.14,
            rump_cy=0.410,
            rump_rx=0.355,
            rump_ry=0.220,
            cheek_dx=0.150,
            cheek_cy=0.370,
            cheek_r=0.195,
            leg_top_x=0.210,
            leg_top_y=0.335,
            leg_bot_x=0.240,
            leg_bot_y=0.095,
            leg_r_top=0.135,
            leg_r_bot=0.112,
            paw_dx=0.248,
            paw_y=0.078,
            paw_rx=0.128,
            paw_ry=0.068,
            arch_cut_rx=0.112,
            arch_cut_y=0.055,
            arch_cut_ry=0.200,
            tail_p0=(0.00, 0.485),
            tail_p1=(-0.055, 0.690),
            tail_p2=(0.065, 0.930),
            tail_p3=(0.305, 0.855),
            tail_r_start=0.104,
            tail_r_end=0.078,
            tail_tip_bulb=0.012,
            x_cy=0.415,
            x_arm_half=0.082,
            x_groove_hw=0.036,
            x_depth_frac=0.52,
            body_bevel_w=0.072,
            tail_proud_ratio=1.05,
            flat_crown_cap=0.95,
        )
        coaster = CoasterSpec(
            r_center_flat=25.2,
            r_inner_bead_in=25.6,
            r_inner_bead_out=27.6,
            r_cat_in=28.2,
            r_cat_out=45.0,
            r_outer_rim_in=45.6,
            z_center_basin=4.55,
            z_inner_bead=5.65,
            z_channel_floor=3.35,
            cat_relief_mm=2.40,
            z_outer_rim=6.20,
            n_cats=22,
            samples_per_cat_u=42,
            radial_samples_cat=72,
            smooth_sigma=0.30,
        )
        caddy = CaddySpec(
            inner_radius_mm=51.2,
            wall_base_radius_mm=55.2,
            floor_thickness_mm=4.4,
            total_height_mm=46.5,
            flute_z_bot=1.8,
            flute_z_top=26.6,
            n_flutes=64,
            flute_depth_mm=1.60,
            flute_sharpness=0.54,
            belt_z_bot=26.6,
            belt_z_top=28.1,
            belt_protrude_mm=1.85,
            frieze_z_bot=28.3,
            frieze_z_top=42.8,
            frieze_recess_mm=0.75,
            frieze_relief_mm=2.95,
            n_frieze_cats=28,
            max_overhang_deg=49.5,
            smooth_sigma=0.30,
            crown_z_bot=42.8,
            crown_protrude_mm=2.25,
            slot_width_mm=21.0,
            slot_bottom_z_mm=10.0,
            slot_frame_width_mm=2.6,
            slot_top_flare_mm=1.6,
            n_theta=840,
        )
        desc = "R2 Sculptural Overhaul: fixed coaster relief + tight 22/28 baroque cat density + deep flutes + sleek 21mm framed U-slot"
    elif round_id == "r3":
        # Post-R2 Micro-Polish targeting 9.5/10 Concept-1 Fidelity:
        # 1) Coaster: sleeker 3.4 mm outer lip + 24 tight shoulder-to-shoulder cats (matches Concept 1!)
        # 2) Grounded paws sitting flush on cornice ledge + bolder shepherd's-crook baroque tail hook
        # 3) Clean architectural base foot plinth on Caddy (eliminates U-slot bottom flute ripple)
        # 4) Ultra-crisp sculpted relief bevels (0.064) & deeper frieze contrast while staying < 1.5% cliffs & < 0.5% ov52
        motif = CatButtMotifSpec(
            width_scale=1.18,
            rump_cy=0.395,
            rump_rx=0.360,
            rump_ry=0.222,
            cheek_dx=0.152,
            cheek_cy=0.355,
            cheek_r=0.198,
            leg_top_x=0.212,
            leg_top_y=0.320,
            leg_bot_x=0.242,
            leg_bot_y=0.068,
            leg_r_top=0.138,
            leg_r_bot=0.115,
            paw_dx=0.248,
            paw_y=0.052,
            paw_rx=0.130,
            paw_ry=0.064,
            arch_cut_rx=0.114,
            arch_cut_y=0.032,
            arch_cut_ry=0.205,
            tail_p0=(0.00, 0.475),
            tail_p1=(-0.055, 0.700),
            tail_p2=(0.060, 0.945),
            tail_p3=(0.285, 0.805),
            tail_r_start=0.106,
            tail_r_end=0.080,
            tail_tip_bulb=0.014,
            x_cy=0.400,
            x_arm_half=0.084,
            x_groove_hw=0.036,
            x_depth_frac=0.55,
            body_bevel_w=0.064,
            tail_proud_ratio=1.06,
            flat_crown_cap=0.95,
        )
        coaster = CoasterSpec(
            r_center_flat=26.0,
            r_inner_bead_in=26.4,
            r_inner_bead_out=28.3,
            r_cat_in=28.8,
            r_cat_out=46.2,
            r_outer_rim_in=46.6,
            z_center_basin=4.60,
            z_inner_bead=5.65,
            z_channel_floor=3.25,
            cat_relief_mm=2.50,
            z_outer_rim=6.20,
            n_cats=24,
            samples_per_cat_u=40,
            radial_samples_cat=76,
            smooth_sigma=0.26,
        )
        caddy = CaddySpec(
            inner_radius_mm=51.2,
            wall_base_radius_mm=55.0,
            floor_thickness_mm=4.4,
            total_height_mm=46.8,
            bottom_chamfer_mm=1.4,
            base_plinth_z_top=2.7,
            flute_z_bot=2.8,
            flute_z_top=26.5,
            n_flutes=64,
            flute_depth_mm=1.65,
            flute_sharpness=0.50,
            belt_z_bot=26.5,
            belt_z_top=28.0,
            belt_protrude_mm=1.95,
            frieze_z_bot=28.1,
            frieze_z_top=43.1,
            frieze_recess_mm=0.85,
            frieze_relief_mm=3.10,
            n_frieze_cats=28,
            max_overhang_deg=50.0,
            smooth_sigma=0.26,
            crown_z_bot=43.1,
            crown_protrude_mm=2.35,
            slot_width_mm=20.6,
            slot_bottom_z_mm=10.2,
            slot_frame_width_mm=2.5,
            slot_top_flare_mm=1.5,
            n_theta=840,
        )
        desc = "R3 Concept-1 Master Polish: 24-cat sleek-rim coaster + grounded-paw crook-tail frieze + base foot plinth + crisp relief"
    elif round_id == "r4":
        # Post-R3 Blind Flash + Pro Judge Convergence Upgrade:
        # 1) Tight shoulder-to-shoulder lace rhythm (width_scale=1.28, 26 coaster / 30 caddy cats)
        # 2) True double-inflected baroque S-curve tails with sculptural taper (p1=-0.175 -> p2=+0.135 -> p3=+0.355)
        # 3) Deeply bulbous, pillowy MW_19 haunches (cheek_puff_boost=0.17, higher relief, cap=0.98)
        # 4) Sleeker Concept-1 proportions: wider 56mm center coaster pad + taller 51.2mm fluted caddy (60% flutes / 28% frieze)
        motif = CatButtMotifSpec(
            width_scale=1.28,
            rump_cy=0.390,
            rump_rx=0.372,
            rump_ry=0.224,
            cheek_dx=0.158,
            cheek_cy=0.350,
            cheek_r=0.206,
            leg_top_x=0.214,
            leg_top_y=0.315,
            leg_bot_x=0.244,
            leg_bot_y=0.064,
            leg_r_top=0.140,
            leg_r_bot=0.116,
            paw_dx=0.252,
            paw_y=0.048,
            paw_rx=0.132,
            paw_ry=0.062,
            arch_cut_rx=0.112,
            arch_cut_y=0.028,
            arch_cut_ry=0.202,
            tail_p0=(0.00, 0.470),
            tail_p1=(-0.175, 0.650),
            tail_p2=(0.135, 0.940),
            tail_p3=(0.355, 0.800),
            tail_r_start=0.106,
            tail_r_end=0.068,
            tail_tip_bulb=0.012,
            x_cy=0.395,
            x_arm_half=0.084,
            x_groove_hw=0.035,
            x_depth_frac=0.56,
            body_bevel_w=0.062,
            cheek_puff_boost=0.17,
            tail_proud_ratio=1.06,
            flat_crown_cap=0.98,
        )
        coaster = CoasterSpec(
            r_center_flat=28.0,
            r_inner_bead_in=28.4,
            r_inner_bead_out=30.1,
            r_cat_in=30.5,
            r_cat_out=46.1,
            r_outer_rim_in=46.5,
            z_center_basin=4.65,
            z_inner_bead=5.70,
            z_channel_floor=3.10,
            cat_relief_mm=2.62,
            z_outer_rim=6.20,
            n_cats=26,
            samples_per_cat_u=38,
            radial_samples_cat=76,
            smooth_sigma=0.25,
        )
        caddy = CaddySpec(
            inner_radius_mm=51.2,
            wall_base_radius_mm=55.0,
            floor_thickness_mm=4.4,
            total_height_mm=51.2,
            bottom_chamfer_mm=1.4,
            base_plinth_z_top=2.7,
            flute_z_bot=2.8,
            flute_z_top=31.0,
            n_flutes=68,
            flute_depth_mm=1.70,
            flute_sharpness=0.48,
            belt_z_bot=31.0,
            belt_z_top=32.5,
            belt_protrude_mm=2.05,
            frieze_z_bot=32.6,
            frieze_z_top=47.0,
            frieze_recess_mm=0.90,
            frieze_relief_mm=3.30,
            n_frieze_cats=30,
            max_overhang_deg=50.0,
            smooth_sigma=0.25,
            crown_z_bot=47.0,
            crown_protrude_mm=2.45,
            slot_width_mm=20.6,
            slot_bottom_z_mm=10.2,
            slot_frame_width_mm=2.5,
            slot_top_flare_mm=1.5,
            n_theta=900,
        )
        desc = "R4 Judge-Guided Polish: tight 26/30 shoulder-to-shoulder lace + flowing S-tails + bulbous MW_19 haunches + sleek taller 51.2mm caddy"
    elif round_id == "r5":
        # User-Guided Exact Anatomy Resculpt (Matched pixel-for-pixel to Concept 1 & MW_19):
        # 1) Smooth continuous C-infinity teardrop/pear rump (zero harsh split crack)
        # 2) Dainty, aspect-corrected true 45-deg square 'x' centered cleanly on plump rump
        # 3) Slender tapered feline hind legs & neat rounded paws resting flush on cornice shelf
        # 4) Iconic Concept-1 S-tail: rises from pear top, curves gracefully right, curls cleanly LEFT over own back
        # 5) 2:1 tall-flute-to-frieze caddy ratio (51.6mm tall, 28 intact cats, sleek 2.3mm U-slot frame)
        motif = CatButtMotifSpec(
            width_scale=1.12,
            rump_cy=0.385,
            rump_rx=0.378,
            rump_ry=0.200,
            upper_taper_y=0.520,
            upper_taper_rx=0.215,
            upper_taper_ry=0.145,
            cheek_dx=0.145,
            cheek_cy=0.355,
            cheek_r=0.195,
            leg_top_x=0.192,
            leg_top_y=0.295,
            leg_bot_x=0.198,
            leg_bot_y=0.075,
            leg_r_top=0.118,
            leg_r_bot=0.084,
            paw_dx=0.200,
            paw_y=0.058,
            paw_rx=0.096,
            paw_ry=0.050,
            arch_cut_rx=0.078,
            arch_cut_y=0.025,
            arch_cut_ry=0.195,
            tail_p0=(0.01, 0.525),
            tail_p1=(0.24, 0.680),
            tail_p2=(0.24, 0.885),
            tail_p3=(-0.16, 0.915),
            tail_r_start=0.084,
            tail_r_end=0.062,
            tail_tip_bulb=0.012,
            x_cy=0.415,
            x_arm_half=0.056,
            x_aspect_yx=1.32,
            x_groove_hw=0.024,
            x_depth_frac=0.38,
            body_bevel_w=0.095,
            cheek_puff_boost=0.14,
            inner_cleft_depth=0.020,
            fillet_skirt_w=0.014,
            tail_proud_ratio=0.90,
            flat_crown_cap=0.96,
        )
        coaster = CoasterSpec(
            r_center_flat=28.2,
            r_inner_bead_in=28.6,
            r_inner_bead_out=30.2,
            r_cat_in=30.6,
            r_cat_out=46.2,
            r_outer_rim_in=46.6,
            z_center_basin=4.65,
            z_inner_bead=5.65,
            z_channel_floor=3.35,
            cat_relief_mm=2.38,
            z_outer_rim=6.20,
            n_cats=24,
            samples_per_cat_u=42,
            radial_samples_cat=80,
            smooth_sigma=0.26,
        )
        caddy = CaddySpec(
            inner_radius_mm=51.2,
            wall_base_radius_mm=55.0,
            floor_thickness_mm=4.4,
            total_height_mm=51.6,
            bottom_chamfer_mm=1.4,
            base_plinth_z_top=2.4,
            flute_z_bot=2.5,
            flute_z_top=31.8,
            n_flutes=72,
            flute_depth_mm=1.65,
            flute_sharpness=0.48,
            belt_z_bot=31.8,
            belt_z_top=33.1,
            belt_protrude_mm=1.70,
            frieze_z_bot=33.0,
            frieze_z_top=47.4,
            frieze_recess_mm=0.70,
            frieze_relief_mm=2.55,
            n_frieze_cats=28,
            max_overhang_deg=51.0,
            smooth_sigma=0.26,
            crown_z_bot=47.4,
            crown_protrude_mm=2.05,
            slot_width_mm=20.4,
            slot_bottom_z_mm=10.2,
            slot_frame_width_mm=2.3,
            slot_top_flare_mm=1.4,
            n_theta=960,
        )
        desc = "R5 Concept-1 Exact Cat-Butt Resculpt: smooth pear rump + dainty square x + slender paws + curling S-tail + 2:1 fluted caddy"
    elif round_id == "r6":
        # Fail-Closed Split Resolution (Fusing R5's Exact Concept-1 Anatomy + R4's Lush High-Relief Volume & Tight Density):
        # 1) Keeps R5's smooth pear rump, dainty square 45-deg 'x', slender tapered feline paws, & graceful left-curling S-tail
        # 2) Restores R4's lush bulbous 3D relief depth (cat=2.75mm, frieze=3.15mm, cheek_puff=0.22)
        # 3) Restores tight shoulder-to-shoulder Victorian lace density (width_scale=1.24, 26 coaster / 30 caddy cats)
        # 4) Fixes pinched tail neck & sharp tip (upper_taper_rx=0.255, tail_r_start=0.104, plush rounded tip bulb=0.018)
        # 5) Taller frieze (15.0mm) with slimmer 3.6mm top crown rim (51.6mm total, sleek 2.1mm U-slot frame)
        motif = CatButtMotifSpec(
            width_scale=1.24,
            rump_cy=0.382,
            rump_rx=0.382,
            rump_ry=0.205,
            upper_taper_y=0.515,
            upper_taper_rx=0.255,
            upper_taper_ry=0.155,
            cheek_dx=0.148,
            cheek_cy=0.352,
            cheek_r=0.200,
            leg_top_x=0.194,
            leg_top_y=0.295,
            leg_bot_x=0.198,
            leg_bot_y=0.072,
            leg_r_top=0.120,
            leg_r_bot=0.088,
            paw_dx=0.200,
            paw_y=0.056,
            paw_rx=0.098,
            paw_ry=0.052,
            arch_cut_rx=0.076,
            arch_cut_y=0.024,
            arch_cut_ry=0.192,
            tail_p0=(0.01, 0.505),
            tail_p1=(0.245, 0.675),
            tail_p2=(0.245, 0.920),
            tail_p3=(-0.155, 0.895),
            tail_r_start=0.104,
            tail_r_end=0.078,
            tail_tip_bulb=0.018,
            x_cy=0.412,
            x_arm_half=0.054,
            x_aspect_yx=1.38,
            x_groove_hw=0.023,
            x_depth_frac=0.38,
            body_bevel_w=0.088,
            cheek_puff_boost=0.22,
            inner_cleft_depth=0.018,
            fillet_skirt_w=0.013,
            tail_proud_ratio=0.96,
            flat_crown_cap=0.97,
        )
        coaster = CoasterSpec(
            r_center_flat=28.0,
            r_inner_bead_in=28.4,
            r_inner_bead_out=30.0,
            r_cat_in=30.4,
            r_cat_out=46.2,
            r_outer_rim_in=46.6,
            z_center_basin=4.65,
            z_inner_bead=5.72,
            z_channel_floor=3.02,
            cat_relief_mm=2.76,
            z_outer_rim=6.25,
            n_cats=26,
            samples_per_cat_u=40,
            radial_samples_cat=82,
            smooth_sigma=0.24,
        )
        caddy = CaddySpec(
            inner_radius_mm=51.2,
            wall_base_radius_mm=55.0,
            floor_thickness_mm=4.4,
            total_height_mm=51.6,
            bottom_chamfer_mm=1.4,
            base_plinth_z_top=2.4,
            flute_z_bot=2.5,
            flute_z_top=31.6,
            n_flutes=72,
            flute_depth_mm=1.75,
            flute_sharpness=0.46,
            belt_z_bot=31.6,
            belt_z_top=32.9,
            belt_protrude_mm=1.95,
            frieze_z_bot=32.8,
            frieze_z_top=48.0,
            frieze_recess_mm=0.85,
            frieze_relief_mm=3.15,
            n_frieze_cats=30,
            max_overhang_deg=51.0,
            smooth_sigma=0.24,
            crown_z_bot=48.0,
            crown_protrude_mm=2.15,
            slot_width_mm=20.0,
            slot_bottom_z_mm=10.2,
            slot_frame_width_mm=2.1,
            slot_top_flare_mm=1.3,
            n_theta=1020,
        )
        desc = "R6 Unified Master: R5 exact Concept-1 anatomy + R4 deep bulbous 3D relief + tight 26/30 shoulder-to-shoulder lace + plush S-tail + slim 3.6mm crown"
    elif round_id == "r7":
        # User-Guided Cheek Roundness Fix (Zero Flat Plateau!):
        # Replaces clipped flat top plateau (82.5% flat in R6!) with true unclipped C-infinity 3D
        # spherical butt cheeks (25% peak curvature, soft anatomical gluteal dimple, tapered legs,
        # zero ellipse center pinches, smooth seamless tail tip) on BOTH Coaster & Fluted Caddy!
        motif = CatButtMotifSpec(
            width_scale=1.24,
            rump_cy=0.382,
            rump_rx=0.382,
            rump_ry=0.205,
            upper_taper_y=0.515,
            upper_taper_rx=0.255,
            upper_taper_ry=0.155,
            cheek_dx=0.168,
            cheek_cy=0.352,
            cheek_r=0.200,
            leg_top_x=0.194,
            leg_top_y=0.295,
            leg_bot_x=0.198,
            leg_bot_y=0.072,
            leg_r_top=0.120,
            leg_r_bot=0.088,
            paw_dx=0.200,
            paw_y=0.056,
            paw_rx=0.098,
            paw_ry=0.052,
            arch_cut_rx=0.076,
            arch_cut_y=0.024,
            arch_cut_ry=0.192,
            tail_p0=(0.01, 0.505),
            tail_p1=(0.245, 0.675),
            tail_p2=(0.245, 0.920),
            tail_p3=(-0.155, 0.895),
            tail_r_start=0.104,
            tail_r_end=0.078,
            tail_tip_bulb=0.010,
            x_cy=0.418,
            x_arm_half=0.054,
            x_aspect_yx=1.38,
            x_groove_hw=0.023,
            x_depth_frac=0.40,
            body_bevel_w=0.24,
            cheek_puff_boost=0.52,
            inner_cleft_depth=0.095,
            fillet_skirt_w=0.013,
            tail_proud_ratio=0.80,
            flat_crown_cap=0.97,
            round_cheeks_3d=True,
        )
        coaster = CoasterSpec(
            r_center_flat=28.0,
            r_inner_bead_in=28.4,
            r_inner_bead_out=30.0,
            r_cat_in=30.4,
            r_cat_out=46.2,
            r_outer_rim_in=46.6,
            z_center_basin=4.60,
            z_inner_bead=5.75,
            z_channel_floor=2.75,
            cat_relief_mm=3.20,
            z_outer_rim=6.35,
            n_cats=26,
            samples_per_cat_u=42,
            radial_samples_cat=84,
            smooth_sigma=0.32,
        )
        caddy = CaddySpec(
            inner_radius_mm=51.2,
            wall_base_radius_mm=55.0,
            floor_thickness_mm=4.4,
            total_height_mm=51.6,
            bottom_chamfer_mm=1.4,
            base_plinth_z_top=2.4,
            flute_z_bot=2.5,
            flute_z_top=31.6,
            n_flutes=72,
            flute_depth_mm=1.75,
            flute_sharpness=0.46,
            belt_z_bot=31.6,
            belt_z_top=32.9,
            belt_protrude_mm=1.95,
            frieze_z_bot=32.8,
            frieze_z_top=48.0,
            frieze_recess_mm=0.90,
            frieze_relief_mm=3.55,
            n_frieze_cats=30,
            max_overhang_deg=51.0,
            smooth_sigma=0.32,
            crown_z_bot=48.0,
            crown_protrude_mm=2.25,
            slot_width_mm=20.0,
            slot_bottom_z_mm=10.2,
            slot_frame_width_mm=2.1,
            slot_top_flare_mm=1.3,
            n_theta=1020,
        )
        desc = "R7 True 3D Plump Rounded Butt Cheeks: zero flat clipping plateau + spherical twin cheek domes + soft gluteal contour + 3.2/3.55mm depth"
    elif round_id == "r8":
        # Fuses R6's bold crisp deep perimeter shadows with R7's true unclipped 3D spherical twin butt cheeks!
        # Bold 0.12 edge bevel + 0.76-1.00 leg depth + 0.92 plush tubular S-tail + massive 0.54 spherical cheek dome!
        motif = CatButtMotifSpec(
            width_scale=1.24,
            rump_cy=0.382,
            rump_rx=0.382,
            rump_ry=0.205,
            upper_taper_y=0.515,
            upper_taper_rx=0.255,
            upper_taper_ry=0.155,
            cheek_dx=0.168,
            cheek_cy=0.352,
            cheek_r=0.200,
            leg_top_x=0.194,
            leg_top_y=0.295,
            leg_bot_x=0.198,
            leg_bot_y=0.072,
            leg_r_top=0.120,
            leg_r_bot=0.088,
            paw_dx=0.200,
            paw_y=0.056,
            paw_rx=0.098,
            paw_ry=0.052,
            arch_cut_rx=0.076,
            arch_cut_y=0.024,
            arch_cut_ry=0.192,
            tail_p0=(0.01, 0.505),
            tail_p1=(0.245, 0.675),
            tail_p2=(0.245, 0.920),
            tail_p3=(-0.155, 0.895),
            tail_r_start=0.104,
            tail_r_end=0.078,
            tail_tip_bulb=0.010,
            x_cy=0.418,
            x_arm_half=0.054,
            x_aspect_yx=1.38,
            x_groove_hw=0.023,
            x_depth_frac=0.42,
            body_bevel_w=0.125,
            cheek_puff_boost=0.56,
            inner_cleft_depth=0.095,
            fillet_skirt_w=0.013,
            tail_proud_ratio=0.90,
            flat_crown_cap=0.97,
            round_cheeks_3d=True,
        )
        coaster = CoasterSpec(
            r_center_flat=28.0,
            r_inner_bead_in=28.4,
            r_inner_bead_out=30.0,
            r_cat_in=30.4,
            r_cat_out=46.2,
            r_outer_rim_in=46.6,
            z_center_basin=4.60,
            z_inner_bead=5.75,
            z_channel_floor=2.65,
            cat_relief_mm=3.30,
            z_outer_rim=6.40,
            n_cats=26,
            samples_per_cat_u=42,
            radial_samples_cat=84,
            smooth_sigma=0.28,
        )
        caddy = CaddySpec(
            inner_radius_mm=51.2,
            wall_base_radius_mm=55.0,
            floor_thickness_mm=4.4,
            total_height_mm=51.6,
            bottom_chamfer_mm=1.4,
            base_plinth_z_top=2.4,
            flute_z_bot=2.5,
            flute_z_top=31.6,
            n_flutes=72,
            flute_depth_mm=1.75,
            flute_sharpness=0.46,
            belt_z_bot=31.6,
            belt_z_top=32.9,
            belt_protrude_mm=1.95,
            frieze_z_bot=32.8,
            frieze_z_top=48.0,
            frieze_recess_mm=0.90,
            frieze_relief_mm=3.65,
            n_frieze_cats=30,
            max_overhang_deg=51.0,
            smooth_sigma=0.28,
            crown_z_bot=48.0,
            crown_protrude_mm=2.30,
            slot_width_mm=20.0,
            slot_bottom_z_mm=10.2,
            slot_frame_width_mm=2.1,
            slot_top_flare_mm=1.3,
            n_theta=1020,
        )
        desc = "R8 Bold-Shadow + Plump 3D Spherical Butt Cheeks: crisp perimeter depth + deep unclipped double-cheek domes (3.30/3.65mm)"
    else:
        raise ValueError(f"Unknown round_id: {round_id}")
    return motif, coaster, caddy, desc


def _load_font(size: int):
    for name in ("arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    return ImageFont.load_default()


def compose_2x2_board(
    panels: List[tuple[str, Path]],
    out_path: Path,
    title: str,
    tile_w: int = 800,
    tile_h: int = 800,
) -> Path:
    pad = 16
    hdr = 44
    lbl_h = 34
    W = tile_w * 2 + pad * 3
    H = hdr + (tile_h + lbl_h) * 2 + pad * 3
    canvas = Image.new("RGB", (W, H), (22, 25, 30))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(24)
    f_lbl = _load_font(18)
    draw.text((pad, 10), title, fill=(238, 240, 244), font=f_title)

    for idx, (label, p) in enumerate(panels[:4]):
        r, c = divmod(idx, 2)
        x0 = pad + c * (tile_w + pad)
        y0 = hdr + pad + r * (tile_h + lbl_h + pad)
        draw.rectangle([x0, y0, x0 + tile_w, y0 + lbl_h], fill=(34, 38, 46))
        draw.text((x0 + 10, y0 + 7), label, fill=(220, 224, 232), font=f_lbl)
        im = Image.open(p).convert("RGB")
        im.thumbnail((tile_w, tile_h), Image.Resampling.LANCZOS)
        ox = x0 + (tile_w - im.width) // 2
        oy = y0 + lbl_h + (tile_h - im.height) // 2
        canvas.paste(im, (ox, oy))

    canvas.save(out_path, quality=93)
    return out_path


def compose_hero_compare(
    concept_path: Path,
    hero_clay_path: Path,
    coaster_top_path: Path,
    caddy_front_path: Path,
    out_path: Path,
    title: str,
) -> Path:
    """2x2 comparison: Concept 1 | 3D Clay Hero Set | Coaster Macro Crop | Caddy Frieze Macro Crop."""
    tile_w, tile_h = 840, 660
    pad, hdr, lbl_h = 16, 44, 34
    W = tile_w * 2 + pad * 3
    H = hdr + (tile_h + lbl_h) * 2 + pad * 3
    canvas = Image.new("RGB", (W, H), (22, 25, 30))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 10), title, fill=(242, 244, 248), font=_load_font(23))

    def _fit(im: Image.Image) -> Image.Image:
        im = im.convert("RGB")
        im.thumbnail((tile_w, tile_h), Image.Resampling.LANCZOS)
        bg = Image.new("RGB", (tile_w, tile_h), (245, 245, 245))
        bg.paste(im, ((tile_w - im.width) // 2, (tile_h - im.height) // 2))
        return bg

    # Macro crop of bottom front arc of coaster (upright cats!)
    im_ct = Image.open(coaster_top_path).convert("RGB")
    cw, ch = im_ct.size
    coaster_macro = im_ct.crop((int(cw * 0.22), int(ch * 0.56), int(cw * 0.78), int(ch * 0.96)))

    # Macro crop of upper front U-slot + frieze of caddy
    im_cf = Image.open(caddy_front_path).convert("RGB")
    fw, fh = im_cf.size
    caddy_macro = im_cf.crop((int(fw * 0.14), int(fh * 0.24), int(fw * 0.86), int(fh * 0.76)))

    items = [
        ("1. TARGET CONCEPT (Concept 1 Reference)", _fit(Image.open(concept_path))),
        ("2. ACTUAL 3D CLAY SET (Coaster + 5-Stack Caddy)", _fit(Image.open(hero_clay_path))),
        ("3. 2x MACRO CROP — Coaster Cat-Butt Border Ring", _fit(coaster_macro)),
        ("4. 2x MACRO CROP — Caddy Flutes, U-Slot & Cat Frieze", _fit(caddy_macro)),
    ]
    f_lbl = _load_font(18)
    for idx, (label, im) in enumerate(items):
        r, c = divmod(idx, 2)
        x0 = pad + c * (tile_w + pad)
        y0 = hdr + pad + r * (tile_h + lbl_h + pad)
        draw.rectangle([x0, y0, x0 + tile_w, y0 + lbl_h], fill=(34, 38, 46))
        draw.text((x0 + 10, y0 + 7), label, fill=(225, 230, 238), font=f_lbl)
        canvas.paste(im, (x0, y0 + lbl_h))

    canvas.save(out_path, quality=94)
    return out_path


def run_round(round_id: str, samples: int = 36) -> Dict[str, Any]:
    t0 = time.perf_counter()
    drive_root = find_drive_root()
    lab_dir = drive_root / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Feline_Filigree_Coasters"
    concept_path = lab_dir / "concepts" / "concept_01_stealth_fluted_collar_set.jpg"
    r_dir = lab_dir / f"round_{round_id}"
    r_dir.mkdir(parents=True, exist_ok=True)

    motif, coaster_spec, caddy_spec, desc = get_round_specs(round_id)
    print(f"\n=== AutoLab Round {round_id}: {desc} ===")

    # 1. Build exact manifolds (tune coaster x_aspect_yx automatically for polar ring aspect!)
    t_cad = time.perf_counter()
    from copy import copy
    coaster_motif = copy(motif)
    if round_id in ("r5", "r6", "r7", "r8"):
        # Coaster tile aspect = radial_height / mid_pitch (~1.55 for 24 cats, ~1.68 for 26 cats)
        coaster_motif.x_aspect_yx = 1.66 if round_id in ("r6", "r7", "r8") else 1.52
    coaster_m = build_stealth_coaster(coaster_spec, coaster_motif)
    print(f"  Built Coaster manifold in {time.perf_counter() - t_cad:.2f}s (vol={coaster_m.volume():.1f} mm^3)")

    t_cad2 = time.perf_counter()
    caddy_m = build_stealth_caddy(caddy_spec, motif)
    print(f"  Built Caddy manifold   in {time.perf_counter() - t_cad2:.2f}s (vol={caddy_m.volume():.1f} mm^3)")

    # 2. Real 3D Clearance / Clash Check: 6 coasters stacked inside the caddy
    clash_vols = []
    for k in range(6):
        z_k = caddy_spec.floor_thickness_mm + 0.05 + k * coaster_spec.total_height_mm
        c_in = coaster_m.translate([0.0, 0.0, z_k])
        clash_vols.append(round(float((c_in ^ caddy_m).volume()), 6))
    max_clash = max(clash_vols)
    radial_clearance_mm = round(caddy_spec.inner_radius_mm - coaster_spec.outer_radius_mm, 3)
    print(f"  6-Coaster Stack Clash Check: max_clash={max_clash:.6f} mm^3, radial_clearance={radial_clearance_mm:.2f} mm")

    # 3. Export watertight STLs
    coaster_stl = r_dir / f"Feline_Filigree_Stealth_Coaster_{round_id}.stl"
    caddy_stl = r_dir / f"Feline_Filigree_Fluted_Caddy_{round_id}.stl"
    showcase_stl = r_dir / f"Showcase_Full_Set_{round_id}.stl"

    stl_io.export_watertight_stl(coaster_m, coaster_stl, keep_largest_island=True, max_tris=380000, ground_z=True, center_xy=True)
    stl_io.export_watertight_stl(caddy_m, caddy_stl, keep_largest_island=True, max_tris=420000, ground_z=True, center_xy=True)

    n_preview_stack = 6 if caddy_spec.total_height_mm >= 50.0 else 5
    showcase_m = build_showcase_assembly(
        coaster_m, caddy_m,
        coaster_h_mm=coaster_spec.total_height_mm,
        caddy_floor_mm=caddy_spec.floor_thickness_mm,
        n_stacked=n_preview_stack,
    )
    stl_io.export_watertight_stl(showcase_m, showcase_stl, keep_largest_island=False, max_tris=2000000, ground_z=True, center_xy=True)

    # 4. Zero-Tolerance Mechanical + Spike + DfAM QA on BOTH printable STLs
    qa_coaster_geo = stl_io.audit_prop_stl(
        coaster_stl, height_range_mm=(4.0, 20.0), max_width_mm=130.0, min_depth_mm=4.0,
        check_surface_spikes=True, max_cliff_area_pct=3.5,
    )
    qa_coaster_dfam = stl_io.audit_dfam_part(
        coaster_stl, name="Stealth_Coaster", support_free=True, max_overhang_52_pct=3.0,
    )
    qa_caddy_geo = stl_io.audit_prop_stl(
        caddy_stl, height_range_mm=(25.0, 80.0), max_width_mm=150.0, min_depth_mm=20.0,
        check_surface_spikes=True, max_cliff_area_pct=3.5,
    )
    qa_caddy_dfam = stl_io.audit_dfam_part(
        caddy_stl, name="Fluted_Caddy", support_free=True, max_overhang_52_pct=3.0,
    )

    print(f"  Coaster QA: geo_pass={qa_coaster_geo['qa_pass']} tris={qa_coaster_geo['triangles']} "
          f"open={qa_coaster_geo['open_edges']} nm={qa_coaster_geo['nonmanifold_edges']} "
          f"cliff={qa_coaster_geo.get('cliff_area_pct', 0):.2f}% | "
          f"dfam_pass={qa_coaster_dfam['qa_pass']} ov52={qa_coaster_dfam['overhang_gt52_pct']:.2f}%")
    print(f"  Caddy QA  : geo_pass={qa_caddy_geo['qa_pass']} tris={qa_caddy_geo['triangles']} "
          f"open={qa_caddy_geo['open_edges']} nm={qa_caddy_geo['nonmanifold_edges']} "
          f"cliff={qa_caddy_geo.get('cliff_area_pct', 0):.2f}% | "
          f"dfam_pass={qa_caddy_dfam['qa_pass']} ov52={qa_caddy_dfam['overhang_gt52_pct']:.2f}%")

    # 5. Honest Monochrome Matte-Clay Cycles Studio Renders (1 batched Blender GPU run!)
    r_imgs = r_dir / "renders"
    r_imgs.mkdir(exist_ok=True)
    jobs = [
        {"stl": str(coaster_stl), "out": str(r_imgs / "01_coaster_top_88deg.png"), "preset": "terrain_clay", "width": 1024, "height": 1024, "azim_deg": 0.0, "elev_deg": 88.0},
        {"stl": str(coaster_stl), "out": str(r_imgs / "02_coaster_3q_38deg.png"), "preset": "terrain_clay", "width": 1024, "height": 1024, "azim_deg": 20.0, "elev_deg": 38.0},
        {"stl": str(coaster_stl), "out": str(r_imgs / "03_coaster_grazing_14deg.png"), "preset": "terrain_clay", "width": 1024, "height": 1024, "azim_deg": 12.0, "elev_deg": 14.0},
        {"stl": str(coaster_stl), "out": str(r_imgs / "04_coaster_bottom_mark.png"), "preset": "terrain_clay", "width": 1024, "height": 1024, "azim_deg": 0.0, "elev_deg": -82.0},
        {"stl": str(caddy_stl), "out": str(r_imgs / "05_caddy_front_18deg.png"), "preset": "terrain_clay", "width": 1024, "height": 1024, "azim_deg": 0.0, "elev_deg": 18.0},
        {"stl": str(caddy_stl), "out": str(r_imgs / "06_caddy_3q_26deg.png"), "preset": "terrain_clay", "width": 1024, "height": 1024, "azim_deg": -34.0, "elev_deg": 26.0},
        {"stl": str(caddy_stl), "out": str(r_imgs / "07_caddy_side_12deg.png"), "preset": "terrain_clay", "width": 1024, "height": 1024, "azim_deg": -90.0, "elev_deg": 12.0},
        {"stl": str(caddy_stl), "out": str(r_imgs / "08_caddy_bottom_mark.png"), "preset": "terrain_clay", "width": 1024, "height": 1024, "azim_deg": 0.0, "elev_deg": -82.0},
        {"stl": str(showcase_stl), "out": str(r_imgs / "09_full_set_hero_clay.png"), "preset": "terrain_clay", "width": 1280, "height": 960, "azim_deg": -12.0, "elev_deg": 27.0},
        {"stl": str(showcase_stl), "out": str(r_imgs / "10_full_set_studio_dark.png"), "preset": "vase_hero_ceramic", "width": 1280, "height": 960, "azim_deg": -12.0, "elev_deg": 27.0},
    ]
    print(f"  Rendering {len(jobs)} honest matte-clay studio views at {samples} samples...")
    with acquire_blender_gpu_lock():
        render.render_weapon_batch(jobs, samples=samples)

    # 6. Compose Audit Boards
    coaster_board = compose_2x2_board(
        [
            ("1. Top-Down 88° Clay (22-Cat Ring)", r_imgs / "01_coaster_top_88deg.png"),
            ("2. 3/4 Raking Light 38° Clay", r_imgs / "02_coaster_3q_38deg.png"),
            ("3. Low-Angle Grazing 14° Horizon", r_imgs / "03_coaster_grazing_14deg.png"),
            ("4. Flat Bottom — COSPLAY / DAD 3D Shield", r_imgs / "04_coaster_bottom_mark.png"),
        ],
        r_dir / f"coaster_audit_2x2_{round_id}.jpg",
        title=f"AutoLab {round_id.upper()} — Stealth Coaster Honest Matte Clay Audit",
    )
    caddy_board = compose_2x2_board(
        [
            ("1. Front 18° — U-Slot Frame & Intact Frieze", r_imgs / "05_caddy_front_18deg.png"),
            ("2. 3/4 Raking Hero 26° Clay", r_imgs / "06_caddy_3q_26deg.png"),
            ("3. Side 90° Grazing 12° — Flutes & Frieze", r_imgs / "07_caddy_side_12deg.png"),
            ("4. Flat Bottom — COSPLAY / DAD 3D Shield", r_imgs / "08_caddy_bottom_mark.png"),
        ],
        r_dir / f"caddy_audit_2x2_{round_id}.jpg",
        title=f"AutoLab {round_id.upper()} — Fluted Collar Caddy Honest Matte Clay Audit",
    )
    hero_compare = compose_hero_compare(
        concept_path=concept_path,
        hero_clay_path=r_imgs / "09_full_set_hero_clay.png",
        coaster_top_path=r_imgs / "01_coaster_top_88deg.png",
        caddy_front_path=r_imgs / "05_caddy_front_18deg.png",
        out_path=r_dir / f"set_vs_concept_compare_{round_id}.jpg",
        title=f"AutoLab {round_id.upper()} — Target Concept vs. 3D Clay Set & 2x Macro Relief",
    )

    report = {
        "round_id": round_id,
        "description": desc,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "specs": {
            "motif": asdict(motif),
            "coaster": asdict(coaster_spec),
            "caddy": asdict(caddy_spec),
        },
        "fit_check": {
            "radial_clearance_mm": radial_clearance_mm,
            "stack_6_clash_volumes_mm3": clash_vols,
            "max_clash_mm3": max_clash,
            "fit_pass": (max_clash == 0.0 and radial_clearance_mm >= 1.0),
        },
        "qa_coaster_geo": qa_coaster_geo,
        "qa_coaster_dfam": qa_coaster_dfam,
        "qa_caddy_geo": qa_caddy_geo,
        "qa_caddy_dfam": qa_caddy_dfam,
        "all_qa_pass": bool(
            qa_coaster_geo["qa_pass"]
            and qa_coaster_dfam["qa_pass"]
            and qa_caddy_geo["qa_pass"]
            and qa_caddy_dfam["qa_pass"]
            and max_clash == 0.0
        ),
        "outputs": {
            "coaster_stl": str(coaster_stl),
            "caddy_stl": str(caddy_stl),
            "showcase_stl": str(showcase_stl),
            "coaster_board": str(coaster_board),
            "caddy_board": str(caddy_board),
            "hero_compare": str(hero_compare),
        },
    }
    report_path = r_dir / f"qa_report_{round_id}.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"=== Round {round_id} complete in {report['elapsed_s']:.1f}s | all_qa_pass={report['all_qa_pass']} ===")
    print(f"  Hero compare : {hero_compare}")
    print(f"  Coaster board: {coaster_board}")
    print(f"  Caddy board  : {caddy_board}")
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="r1")
    ap.add_argument("--samples", type=int, default=36)
    args = ap.parse_args()
    run_round(args.round, samples=args.samples)


if __name__ == "__main__":
    main()
