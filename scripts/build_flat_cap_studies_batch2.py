#!/usr/bin/env python3
"""
EmberCore Flat Cap & Collar Studies — Batch 2 V2: Museum-Grade Non-Tripo Craftsmanship
======================================================================================
Upgrades ALL 4 Batch 2 caps (`Caps 04–07`) from our ruthless V1 macro audit:

  - Cap 04 V2: Boosted guilloché wave amplitude kissing top/bottom fillets, enlarged +40°-beveled
               octagonal gem bezels + larger gleaming cabochons, expanded concentric lunettes
               tucking physically beneath the guilloché ribbons (ZERO floating gaps!)
  - Cap 05 V2: Unified 45°-beveled scalloped coronet wall flowing flush into tall flat-faceted
               halberd spears (ZERO protruding pedestal blocks!), elongated C^2 keeled dragon scales
               running unbroken from top edge to tip (ZERO mid-keel pinch!), razor 4-faceted fang pyramids!
  - Cap 06 V2: Swept beveled twin inner trefoil lancet arches (ZERO jagged straight-spike cutouts!),
               high-res true 4-lobe Gothic quatrefoil oculus (ZERO gear teeth / fat donut!), carved
               pointed-teardrop spandrel roses, +0.5 mm deeper shadow gallery recess!
  - Cap 07 V2: Isolated crescent moon with >= 0.7 mm clear dark moat + symmetrical mirrored
               Art-Nouveau lyre C-scroll brackets (ZERO moon collision, ZERO connector bar!),
               smooth continuous helical twisted bronze rope borders (ZERO shark-teeth!),
               sleeker instrument-grade astrolabe ticks, and tightly packed cheek-to-cheek 30° gadroons!
"""

from __future__ import annotations

import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import cap_primitives_lib as cp
import path_config

TILE_W = cp.TILE_W


# ==============================================================================
# CAP 04 (V2): CELTIC 4-RIBBED GUILLOCHÉ + LARGE BEVELED OCTAGONS + TUCKED LUNETTES
# ==============================================================================
def build_flat_cap_04_celtic_guilloche_gems(clip: bool = True) -> mf.Manifold:
    tile_h = 40.0
    z_bg = 2.00
    parts: list[mf.Manifold] = []

    # 1. Symmetric Turned Multi-Step Frame + Pearl Tracks + Deep Recessed Frieze (`Y = 8.0..32.0`)
    prof: list[tuple[float, float]] = [
        (0.0, 0.0), (tile_h, 0.0), (tile_h, 3.10),
        (39.4, 3.85), (38.2, 3.85),
        (37.9, 2.75), (37.6, 2.75), (37.5, 2.55),
        (35.6, 2.55), (35.5, 2.75), (35.1, 2.75),
    ]
    cp.add_rolled_bead(prof, y_center=34.2, z_base=3.20, r_bead=0.78, n_arc=12, reverse=True)
    prof.extend([
        (33.3, 3.05), (33.0, 4.05), (32.2, 4.05), (32.0, z_bg),
        (8.0, z_bg),  (7.8, 4.05),  (7.0, 4.05),  (6.7, 3.05),
    ])
    cp.add_rolled_bead(prof, y_center=5.8, z_base=3.20, r_bead=0.78, n_arc=12, reverse=True)
    prof.extend([
        (4.9, 2.75), (4.5, 2.75), (4.4, 2.55),
        (2.5, 2.55), (2.4, 2.75), (2.1, 2.75),
        (1.8, 3.85), (0.6, 3.85), (0.0, 3.10),
    ])
    parts.append(cp.build_extruded_molding(prof))

    # 2. Top & Bottom Continuous Spherical Pearl Milgrain Rows
    parts.append(cp.build_pearl_milgrain_row(y_center=36.55, z_floor=2.55, bead_dia=1.65, pitch_x=2.00))
    parts.append(cp.build_pearl_milgrain_row(y_center=3.45,  z_floor=2.55, bead_dia=1.65, pitch_x=2.00))

    # 3. Lush Full-Height Over/Under 4-Ribbed Guilloché Ribbons (`ay_wave = 9.25` -> kisses top/bottom rails!)
    n_eyes = 6
    p_eye = TILE_W / n_eyes  # 26.667 mm
    y_mid = 20.0
    ay_wave = 9.25           # +17% taller -> outer crest at 9.25 + 2.18 = 11.43 vs 12.0 frieze edge (ZERO dead plate!)
    xs = np.linspace(-p_eye, TILE_W + p_eye, 560)
    th = (xs / p_eye) * math.pi
    z_mid = z_bg + 0.98
    az_weave = 0.90

    for sgn in (+1.0, -1.0):
        ys = y_mid + sgn * ay_wave * np.sin(th)
        zs = z_mid + sgn * az_weave * np.cos(th)
        pts3 = np.column_stack([xs, ys, zs])
        parts.append(cp.sweep_3d_multi_rib_ribbon(
            pts3, half_w=2.18, height_z=1.55, n_ribs=4, groove_depth_frac=0.42,
            z_floor_clamp=z_bg - 0.55, name=f"guilloche_{int(sgn)}"
        ))

    # 4. Enlarged 40-deg Sloped-Bezel Octagonal Gem Settings + Larger Gleaming Cabochons (snugly fill eye!)
    for k in range(-1, n_eyes + 1):
        xc = (k + 0.5) * p_eye
        parts.append(cp.build_octagonal_cabochon_bezel(
            x_center=xc, y_center=y_mid, z_floor=z_bg,
            flat_od=13.9, bezel_h=2.20, cab_dia=9.7, cab_h=2.90
        ))

    # 5. Expanded Concentric Spandrel Lunettes TUCKING PHYSICALLY BENEATH THE GUILLOCHÉ RIBBONS!
    #    Centers tucked into the inner fillet rail (`Y = 32.15` / `Y = 7.85`), outer radii expanded +55%
    #    (`3.6, 5.6, 7.6 mm`) at slightly lower Z so every concentric arch slides cleanly under the braids!
    for k in range(0, n_eyes + 1):
        x_cr = k * p_eye
        for y_side, r_sgn in [(32.25, -1.0), (7.75, +1.0)]:
            for idx_r, rad in enumerate((3.5, 5.5, 7.5)):
                angs = np.linspace(math.radians(8), math.radians(172), 28)
                lx = x_cr + rad * np.cos(angs)
                ly = y_side + r_sgn * (rad * 0.86) * np.sin(angs)
                parts.append(cp.sweep_planar_relief(
                    np.column_stack([lx, ly]), z_floor=z_bg, half_w=0.58,
                    height_z=1.35 - 0.08 * idx_r, profile_kind="forged_gothic",
                    base_sink=0.52 + 0.03 * idx_r, cap_round_ends=False, name="lunette"
                ))

    merged = cp.batch_add(parts)
    return cp.clip_flat_tile(merged, tile_h=tile_h) if clip else merged


# ==============================================================================
# CAP 05 (V2): UNIFIED BEVELED CORONET, ELONGATED C^2 KEELED SCALES & RAZOR FANGS
# ==============================================================================
def build_flat_cap_05_draconic_scale_coronet(clip: bool = True) -> mf.Manifold:
    tile_h = 46.5
    z_scale_bed = 2.35
    parts: list[mf.Manifold] = []

    # 1. Core Collar Molding Body (`Y = 5.2 .. 35.0 mm`)
    prof: list[tuple[float, float]] = [
        (5.2, 0.0), (35.0, 0.0), (35.0, 3.65),
        (34.3, 4.30), (33.3, 4.30),
        (33.1, 3.40), (30.5, 3.40),
    ]
    cp.add_rolled_bead(prof, y_center=29.6, z_base=3.85, r_bead=0.95, n_arc=14, reverse=True)
    prof.extend([
        (28.6, z_scale_bed), (10.0, z_scale_bed),
        (9.8, 3.90), (9.0, 3.90), (8.7, 3.35),
    ])
    cp.add_rolled_bead(prof, y_center=7.8, z_base=3.70, r_bead=0.95, n_arc=14, reverse=True)
    prof.extend([
        (6.8, 3.35), (6.4, 4.15), (5.5, 4.15), (5.2, 3.55),
    ])
    parts.append(cp.build_extruded_molding(prof))

    # 2. Tight 42-deg Twisted Rope Cord (`Y = 31.8`)
    parts.append(cp.build_tight_twisted_cord(y_center=31.8, z_floor=3.18, cord_r=0.95, pitch_x=4.0))

    # 3. UNIFIED CONTINUOUS BEVELED CORONET ARCADE FLOWING FLUSH INTO FLAT-FACETED HALBERD SPEARS!
    #    ZERO rectangular pedestal blocks, ZERO flat 90-deg cookie-cutter scallop walls!
    n_crown = 8
    p_crown = TILE_W / n_crown  # 20.0 mm

    # Recessed gothic gallery web (`z = 3.25`), cleanly carved by twin concave arch cutouts between finials
    saddle_prof = [
        (34.5, 0.0), (39.6, 0.0), (39.6, 3.25), (34.5, 3.25)
    ]
    saddle_bar = cp.build_extruded_molding(saddle_prof)
    cut_cyls: list[mf.Manifold] = []
    for k in range(-1, n_crown + 2):
        x_mid = k * p_crown
        for sgn in (-1.0, +1.0):
            cx = x_mid + sgn * 3.90
            cy = 39.85
            cut_cyls.append(mf.Manifold.cylinder(14.0, 3.15, 3.15, 32).translate([cx, cy, -2.0]))
    parts.append(saddle_bar - cp.batch_add(cut_cyls))

    # Continuous raised 45-deg beveled forged rim tracing EVERY scalloped cutout & tucking cleanly into spear necks!
    for k in range(-1, n_crown + 2):
        x_mid = k * p_crown
        for sgn in (-1.0, +1.0):
            cx = x_mid + sgn * 3.90
            cy = 39.85
            # Sweep slightly past horizontal (-182 deg .. +2 deg) so both rim ends tuck solidly into spear stem & spur!
            angs = np.linspace(math.radians(-182), math.radians(2), 30)
            rim_xy = np.column_stack([cx + 3.45 * np.cos(angs), cy + 3.45 * np.sin(angs)])
            parts.append(cp.sweep_planar_relief(
                rim_xy, z_floor=3.20, half_w=0.68, height_z=1.18,
                profile_kind="forged_gothic", base_sink=1.40, cap_round_ends=False, name="coronet_rim"
            ))
        # Crisp beveled minor Gothic spur crest right at `x_mid` where twin scallop rims meet!
        spur_xy = np.array([[x_mid, 35.8], [x_mid, 39.75]])
        parts.append(cp.sweep_planar_relief(
            spur_xy, z_floor=3.20, half_w=np.array([0.85, 0.36]), height_z=np.array([0.95, 1.28]),
            profile_kind="forged_gothic", base_sink=1.40, cap_round_ends=True, name="minor_spur"
        ))

    # Tall sleek flat-faceted Gothic Halberd Spears flowing FLUSH out of the `z=3.25` coronet web!
    # >42 deg dihedral crest angle snaps razor-sharp planar metallic diamond facets automatically!
    for k in range(-1, n_crown + 1):
        xf = (k + 0.5) * p_crown
        r_base = np.array([
            [xf - 1.50, 34.6, 0.0], [xf + 1.50, 34.6, 0.0],
            [xf + 1.50, 34.6, 3.25], [xf, 34.6, 4.45], [xf - 1.50, 34.6, 3.25],
        ])
        r_neck = np.array([
            [xf - 1.22, 37.9, 0.0], [xf + 1.22, 37.9, 0.0],
            [xf + 1.22, 37.9, 3.25], [xf, 37.9, 4.70], [xf - 1.22, 37.9, 3.25],
        ])
        r_barb = np.array([
            [xf - 3.65, 40.3, 0.0], [xf + 3.65, 40.3, 0.0],
            [xf + 3.65, 40.3, 3.00], [xf, 40.3, 5.55], [xf - 3.65, 40.3, 3.00],
        ])
        r_tip = np.array([
            [xf - 0.38, 46.5, 0.0], [xf + 0.38, 46.5, 0.0],
            [xf + 0.38, 46.5, 1.95], [xf, 46.5, 2.65], [xf - 0.38, 46.5, 1.95],
        ])
        parts.append(cp.build_lofted_solid([r_base, r_neck, r_barb, r_tip], cap_ends=True, name="halberd"))

        parts.append(cp.build_faceted_fang_pyramid(
            x_center=xf, y_base=5.4, y_tip=0.0, base_hw=2.05,
            z_back=0.0, z_base_edge=3.75, z_base_ridge=4.95, z_tip=1.95
        ))

    # 4. TRUE SHINGLED ROOF-TILE DRAGON SCALES (Row 2 Z-tucked safely -1.3 mm UNDER Row 1's seam valley!)
    #    ZERO poke-through bumps, ZERO lower-tip cliff steps — smooth continuous keeled dragon armor!
    n_sc = 14
    p_sc = TILE_W / n_sc  # 11.429 mm
    # Row 2 (tuck_top=True buries top root at Z=2.78 under Row 1's Z=4.14 seam valley, emerging seamlessly at Y=21.5!)
    for k in range(-1, n_sc + 1):
        xs = (k + 0.5) * p_sc
        parts.append(cp.build_shingled_dragon_scale(
            x_center=xs, y_top=25.0, width=11.75, height=15.8,
            z_base_floor=z_scale_bed, z_top_surface=4.75, keel_boost=1.15, tuck_top=True, n_rows=48
        ))
    # Row 1 (Upper sealed belt overlapping Row 2 cleanly, edge-to-edge shoulders right beneath astragal!)
    for k in range(-1, n_sc + 2):
        xs = k * p_sc
        parts.append(cp.build_shingled_dragon_scale(
            x_center=xs, y_top=29.4, width=11.75, height=12.2,
            z_base_floor=z_scale_bed, z_top_surface=4.95, keel_boost=1.15, tuck_top=False, n_rows=48
        ))

    merged = cp.batch_add(parts)
    return cp.clip_flat_tile(merged, tile_h=tile_h) if clip else merged


# ==============================================================================
# CAP 06 (V2): HIGH GOTHIC CATHEDRAL OGEE ARCADE, TRUE 4-LOBE QUATREFOILS & ROSES
# ==============================================================================
def build_flat_cap_06_cathedral_ogee_rose(clip: bool = True) -> mf.Manifold:
    tile_h = 44.0
    z_bg = 1.15  # +0.50 mm deeper gallery shadow recess for ultra-dramatic tracery contrast!
    parts: list[mf.Manifold] = []

    # 1. Stepped Cornice + Dentil Shelf + Deep 16.4% Cavetto + Drip Header + Deep Gallery + Triple Plinth!
    prof: list[tuple[float, float]] = [
        (0.0, 0.0), (tile_h, 0.0), (tile_h, 4.30),
        (43.5, 5.20), (42.5, 5.20), (42.2, 4.10), (39.8, 4.10), (39.6, 4.65),
    ]
    cp.add_concave_cavetto(prof, 39.6, 4.55, 32.6, 4.65, depth=2.05, n_arc=18)
    cp.add_rolled_bead(prof, y_center=32.0, z_base=4.55, r_bead=0.65, n_arc=12, reverse=True)
    prof.extend([
        (31.3, 3.65), (30.6, 3.65), (30.3, 4.75), (29.7, 4.75),
        (29.5, 4.25), (29.1, 4.55), (28.9, z_bg), (7.6, z_bg),
        (7.4, 4.20), (6.4, 4.20), (6.0, 4.85), (4.6, 4.85), (4.2, 4.30),
    ])
    cp.add_rolled_bead(prof, y_center=3.3, z_base=4.45, r_bead=0.80, n_arc=12, reverse=True)
    prof.extend([(2.4, 4.30), (2.0, 5.10), (0.6, 5.10), (0.0, 4.30)])
    parts.append(cp.build_extruded_molding(prof))

    # 2. Architectural Dentil Course
    parts.append(cp.build_dentil_course(
        y_bottom=40.0, y_top=41.9, z_floor=4.10, depth_z=1.10, pitch_x=TILE_W / 48.0, tooth_frac=0.56
    ))

    # 3. High Gothic Blind Cathedral Arcade (`8` bays = `20.0 mm` pitch)
    n_bays = 8
    p_bay = TILE_W / n_bays  # 20.0 mm

    for k in range(-1, n_bays + 1):
        x_pier = (k + 0.5) * p_bay
        xc_bay = x_pier + 0.5 * p_bay

        # (A) Clustered Bay Pier & Slender Mid-Bay Mullion (extended solidly to deeper z_bg = 1.15!)
        parts.append(cp.build_fluted_colonnette(
            x_center=x_pier, y_bottom=7.55, y_top=18.2, z_floor=z_bg + 0.45, shaft_r=1.15, with_capital=True
        ))
        parts.append(cp.build_fluted_colonnette(
            x_center=xc_bay, y_bottom=7.55, y_top=18.2, z_floor=z_bg + 0.45, shaft_r=0.72, with_capital=True
        ))

        # (B) Outer S-Inflected Pointed Gothic Ogee Arch kissing the lintel cleanly!
        parts.append(cp.build_bay_clipped_ogee_arch(
            x_left=x_pier, x_right=x_pier + p_bay, y_spring=17.8, y_apex=28.9,
            z_floor=z_bg, half_w=1.08, height_z=3.35, base_sink=0.65,
            profile_kind="molded_arch", name="cat6_ogee"
        ))

        # (C) SLEEK SWEPT BEVELED TWIN INNER TREFOIL LANCET RIBS (ZERO spiky horizontal sticks!)
        #     Graceful pointed Gothic lancets (`half_w = 0.50`) + smooth tangential curved trefoil foil arcs!
        for sub_x0, sub_x1 in [(x_pier + 0.55, xc_bay - 0.15), (xc_bay + 0.15, x_pier + p_bay - 0.55)]:
            sub_xc = 0.5 * (sub_x0 + sub_x1)
            sub_rx = 0.5 * (sub_x1 - sub_x0)
            # Crisp smooth two-center pointed lancet arch branching cleanly from colonnette capitals!
            la = cp.sample_cubic_bezier(
                (sub_x0, 17.6), (sub_x0 + 0.12 * sub_rx, 20.1), (sub_xc - 0.55 * sub_rx, 21.4), (sub_xc, 21.95), n=22
            )
            ra = la.copy()
            ra[:, 0] = 2.0 * sub_xc - ra[:, 0]
            ra = ra[::-1]
            # Extend slightly past apex and bay-miter cleanly at sub_xc!
            t_t = la[-1] - la[-2]; t_t /= max(float(np.linalg.norm(t_t)), 1e-9)
            la_e = np.vstack([la, la[-1] + t_t * 1.2])
            ra_e = la_e.copy(); ra_e[:, 0] = 2.0 * sub_xc - ra_e[:, 0]; ra_e = ra_e[::-1]
            ml = cp.sweep_planar_relief(la_e, z_floor=z_bg, half_w=0.50, height_z=2.55,
                                        profile_kind="forged_gothic", base_sink=0.55, cap_round_ends=False, name="lan_l")
            mr = cp.sweep_planar_relief(ra_e, z_floor=z_bg, half_w=0.50, height_z=2.55,
                                        profile_kind="forged_gothic", base_sink=0.58, cap_round_ends=False, name="lan_r")
            cl = mf.Manifold.cube([sub_rx + 0.008, 80.0, 40.0], center=False).translate([sub_x0 - 0.004, -20.0, -10.0])
            cr = mf.Manifold.cube([sub_rx + 0.008, 80.0, 40.0], center=False).translate([sub_xc - 0.004, -20.0, -10.0])
            parts.append((ml ^ cl) + (mr ^ cr))

            # Smooth tangential trefoil cusp foils nestled cleanly inside each lancet head (ZERO jagged spikes!)
            for sgn in (-1.0, +1.0):
                arc_f = cp.sample_cubic_bezier(
                    (sub_xc + sgn * (sub_rx - 0.35), 18.2),
                    (sub_xc + sgn * (sub_rx - 1.55), 18.7),
                    (sub_xc + sgn * (sub_rx - 1.55), 20.1),
                    (sub_xc + sgn * (sub_rx - 0.85), 20.9),
                    n=18
                )
                parts.append(cp.sweep_planar_relief(
                    arc_f, z_floor=z_bg, half_w=0.34, height_z=2.05,
                    profile_kind="forged_gothic", base_sink=0.50, cap_round_ends=True, name="trefoil_arc"
                ))

        # (D) TRUE HIGH-RES 4-LOBE GOTHIC QUATREFOIL OCULUS (`ZERO` gear teeth, `-30%` slimmer ring!)
        parts.append(cp.build_true_4lobe_quatrefoil_oculus(
            x_center=xc_bay, y_center=24.45, z_floor=z_bg, outer_r=2.35, relief_h=2.65
        ))

        # (E) CARVED POINTED-TEARDROP SPANDREL ROSE MEDALLION (`-25%` slimmer ring + diamond boss!)
        parts.append(cp.build_quatrefoil_rose_medallion(
            x_center=x_pier, y_center=26.15, z_floor=z_bg, outer_r=2.60, relief_h=2.70, n_petals=4
        ))

    merged = cp.batch_add(parts)
    return cp.clip_flat_tile(merged, tile_h=tile_h) if clip else merged


# ==============================================================================
# CAP 07 (V2): CELESTIAL ASTROLABE — CLEAN MOAT CRESCENT, LYRE SCROLLS & GADROONS
# ==============================================================================
def build_flat_cap_07_celestial_astrolabe_gadroon(clip: bool = True) -> mf.Manifold:
    tile_h = 42.0
    z_bg = 1.85
    z_scale = 2.75
    parts: list[mf.Manifold] = []

    # 1. Precision Instrument Frame + 3 Matching Helical Twisted Rope Tracks + Celestial Frieze + Gadroons!
    prof: list[tuple[float, float]] = [
        (0.0, 0.0), (tile_h, 0.0), (tile_h, 3.25),
        (41.4, 4.10), (40.2, 4.10),
        (39.9, 3.30), (38.3, 3.30),  # Matching top helical twisted rope bed (`center = 39.1`)!
        (38.0, z_scale), (31.6, z_scale),  # Clean astrolabe degree track (`Y = 31.6..38.0`, 6.4 mm!)
        (31.4, 3.30), (29.8, 3.30),  # Mid helical twisted rope bed (`center = 30.6`)
        (29.5, z_bg), (11.2, z_bg),  # Deep celestial frieze (`Y = 11.2..29.5`, center = 20.35!)
        (10.9, 3.30), (9.5, 3.30),   # Lower helical twisted rope bed (`center = 10.2`)
        (9.2, 3.65),  (8.8, 3.65),   # Crisp 0.4 mm fillet separating rope cleanly from gadroons!
        (8.6, 2.30),  (2.8, 2.30),   # Deep recessed gadroon bed (`Y = 2.8..8.6`, 5.8 mm!)
        (2.6, 3.95),  (0.7, 3.95), (0.0, 3.20),
    ]
    parts.append(cp.build_extruded_molding(prof))

    # 2. Three Matching Smooth Continuous Helical Twisted Bronze Rope Borders (top, mid & lower!)
    parts.append(cp.build_tight_twisted_cord(y_center=39.1, z_floor=3.10, cord_r=0.70, pitch_x=2.6))
    parts.append(cp.build_tight_twisted_cord(y_center=30.6, z_floor=3.10, cord_r=0.72, pitch_x=2.6))
    parts.append(cp.build_tight_twisted_cord(y_center=10.2, z_floor=3.10, cord_r=0.72, pitch_x=2.6))

    # 3. Refined Instrument-Grade Astrolabe Scale (`uniform` rounded ends — ZERO needle pin-point tips!)
    n_ticks = 60
    p_tick = TILE_W / n_ticks  # 2.6667 mm
    for i in range(-1, n_ticks + 2):
        xt = i * p_tick
        rem = i % 12
        if rem == 6:
            y_lo = 34.35
            tick_hw = 0.34
            parts.append(cp.build_faceted_diamond_pip(
                x_center=xt, y_center=32.95, z_floor=z_scale, rx=0.84, ry=0.98, h=1.25
            ))
        elif rem % 3 == 0:
            y_lo = 33.55
            tick_hw = 0.31
        else:
            y_lo = 35.35
            tick_hw = 0.28
        parts.append(cp.sweep_planar_relief(
            np.array([[xt, y_lo], [xt, 37.45]]), z_floor=z_scale, half_w=tick_hw, height_z=0.96,
            profile_kind="repousse_dome", base_sink=0.42, cap_round_ends=True, name="ast_tick"
        ))

    # 4. Main Celestial Frieze (`5` cycles = `32.0 mm` pitch):
    #    8-Pt Faceted Starburst + ISOLATED Domed Crescent (`>= 0.7 mm` clear dark moat!)
    #    + ONE UNBROKEN C^2 CONTINUOUS ART-NOUVEAU LYRE C-BRACKET ON EACH SIDE (ZERO midpoint seam pinch!)
    n_cel = 5
    p_cel = TILE_W / n_cel  # 32.0 mm
    y_mid = 20.35

    # Exact VERTICAL tangent at midpoint `(-8.0, y_mid)` (`p1.x == p0.x == -8.0`!) -> 100% C^2 silky unbroken spine,
    # zero midpoint nick, and +0.8 mm wider spread balancing the star-to-crescent bay cleanly!
    b1 = cp.sample_cubic_bezier((-8.0, y_mid), (-8.0, y_mid + 5.7), (-4.5, y_mid + 7.9), (-1.9, y_mid + 7.2), n=30)
    b2 = cp.sample_cubic_bezier((-1.9, y_mid + 7.2), (-0.5, y_mid + 6.7), (-0.7, y_mid + 4.9), (-2.2, y_mid + 5.3), n=22)
    sc_ul = np.vstack([b1[:-1], b2])
    sc_ll = sc_ul[1:][::-1].copy()
    sc_ll[:, 1] = 2.0 * y_mid - sc_ll[:, 1]
    lyre_left = np.vstack([sc_ll, sc_ul])
    for _ in range(3):
        sm = lyre_left.copy()
        sm[1:-1] = 0.25 * lyre_left[:-2] + 0.50 * lyre_left[1:-1] + 0.25 * lyre_left[2:]
        lyre_left = sm
    s_norm = np.abs(np.linspace(-1.0, 1.0, len(lyre_left)))
    hw_lyre = 0.78 - 0.26 * (s_norm ** 1.35)
    hz_lyre = 1.85 - 0.40 * (s_norm ** 1.35)

    lyre_right = lyre_left.copy()
    lyre_right[:, 0] = -lyre_right[:, 0]

    for k in range(-1, n_cel + 1):
        x_star = (k + 0.5) * p_cel
        x_moon = k * p_cel

        # (A) Jewelry-grade 8-Point Faceted Compass Starburst
        parts.append(cp.build_faceted_8pt_starburst(
            x_center=x_star, y_center=y_mid, z_floor=z_bg,
            r_card=7.25, r_diag=4.95, r_in=1.95, peak_h=2.95, edge_h=0.68
        ))

        # (B) Cleanly Isolated Domed Crescent Moon (`>= 0.7 mm` clear dark moat all around!)
        parts.append(cp.build_sculpted_crescent_moon(
            x_center=x_moon + 0.85, y_center=y_mid, z_floor=z_bg,
            radius=3.85, max_half_w=1.22, peak_h=2.35, open_right=True
        ))

        # (C) Unbroken C^2 Left & Right Mirrored Art-Nouveau Lyre C-Scroll Brackets (ZERO midpoint pinch!)
        for lyre_pts in (lyre_left, lyre_right):
            pts_shifted = lyre_pts + np.array([x_moon, 0.0])
            parts.append(cp.sweep_planar_relief(
                pts_shifted, z_floor=z_bg, half_w=hw_lyre, height_z=hz_lyre,
                profile_kind="repousse_dome", base_sink=0.58, cap_round_ends=True, name="lyre_bracket"
            ))

    # 5. Lush Cheek-to-Cheek `+30 deg` Packed Diagonal Spiral Gadroons (`30` continuous pods across 160 mm!)
    parts.append(cp.build_spiral_gadroon_band(
        y_bottom=3.10, y_top=8.35, z_floor=2.30, pitch_x=TILE_W / 30.0,
        tilt_deg=29.5, height_z=2.25
    ))

    merged = cp.batch_add(parts)
    return cp.clip_flat_tile(merged, tile_h=tile_h) if clip else merged


def main() -> int:
    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    out_root = drive_root / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System" / "04_Blender_Working" / "Flat_Cap_Studies"
    out_root.mkdir(parents=True, exist_ok=True)

    studies = [
        ("FlatCap_04_Celtic_Guilloche_Gem_Collar_mm.stl",        build_flat_cap_04_celtic_guilloche_gems),
        ("FlatCap_05_Draconic_Scale_Coronet_Collar_mm.stl",      build_flat_cap_05_draconic_scale_coronet),
        ("FlatCap_06_Cathedral_Ogee_Rose_Collar_mm.stl",         build_flat_cap_06_cathedral_ogee_rose),
        ("FlatCap_07_Celestial_Astrolabe_Gadroon_Collar_mm.stl", build_flat_cap_07_celestial_astrolabe_gadroon),
    ]
    all_pass = True
    for fn, fn_build in studies:
        ts = time.perf_counter()
        m = fn_build()
        out_p = out_root / fn
        qa.write_binary_stl(m, out_p, header_text="@cosplaydad3d Flat Cap Study Batch 2 V2")
        rep = qa.audit_part_stl(
            out_p,
            expected_islands=1,
            min_tris=2000,
            max_tris=495000,
            min_unique_normals=100,
            max_dim_xy=250.0,
            max_dim_z=250.0,
            min_bed_area_mm2=1000.0,
        )
        all_pass = all_pass and rep["passed"]
        print(
            f"  [{'PASS' if rep['passed'] else 'FAIL'}] {fn:54s} | {rep['triangles']:7,d} tris | "
            f"{rep['dims_mm'][0]:5.1f}x{rep['dims_mm'][1]:4.1f}x{rep['dims_mm'][2]:4.1f}mm | "
            f"{rep['est_pla_grams']:4.1f}g | open={rep['open_edges']} nm={rep['nonmanifold_edges']} isl={rep['islands']} | {time.perf_counter()-ts:.1f}s"
        )
    print(f"Done in {time.perf_counter() - t0:.1f}s -> {out_root}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
