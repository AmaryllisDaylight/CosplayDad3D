#!/usr/bin/env python3
"""
AutoLab Proof 2: Brand-New Prop Class Generalization — Fantasy Battle Axes
==========================================================================
Proves `cosplaydad.labs.autolab` works identically on a completely different weapon
architecture (asymmetric bearded & double-crescent battle axes with long hafts,
back-polls/beaks, pierced axe cheeks, and crescent/octagonal pommels) with ZERO
dagger-specific assumptions!
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import manifold3d as mf
import numpy as np

DAGGER_LAB_DIR = Path(__file__).resolve().parents[1] / "dagger_forge_lab"
if str(DAGGER_LAB_DIR) not in sys.path:
    sys.path.insert(0, str(DAGGER_LAB_DIR))

import dagger_geometry as dg
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    audit_prop_stl,
    compare_stl_to_concept,
    compose_blind_ab_sheet,
    compose_blind_tournament_sheet,
    export_manifold_stl,
)


def get_paths() -> Dict[str, Path]:
    drive = find_drive_root()
    auto_root = drive / "06_Parametric_Suites" / "08_AutoLab_V1_Engine_Proof"
    axe_dir = auto_root / "04_BattleAxes_AutoLab"
    for p in (axe_dir, auto_root / "00_Concepts", auto_root / "00_Blueprints", auto_root / "05_Reports"):
        p.mkdir(parents=True, exist_ok=True)
    return {
        "auto_root": auto_root,
        "axe_dir": axe_dir,
        "c_dir": auto_root / "00_Concepts",
        "bp_dir": auto_root / "00_Blueprints",
        "ledger": auto_root / "experiment_ledger.jsonl",
    }


def _extrude_beveled_xz_plate(
    poly_xz: List[Tuple[float, float]],
    half_y: float,
    bevel_in: float = 2.0,
    bevel_y: float = 2.5,
) -> mf.Manifold:
    """
    Create a crisp double-sided beveled 3D forged plate from a 2D `(x, z)` polygon.
    Zero flat slab edges — every outer rim catches sharp metallic specular highlights!
    """
    cs = mf.CrossSection([poly_xz])
    cs_in = cs.offset(-abs(bevel_in), mf.JoinType.Miter)
    mid_h = max(0.8, 2.0 * (half_y - bevel_y))
    core = mf.Manifold.extrude(cs, mid_h).translate([0.0, 0.0, -0.5 * mid_h])
    if cs_in.is_empty():
        return core.rotate([90.0, 0.0, 0.0])

    # Build tapered bevel caps on +Z and -Z (which become ±Y after rotate([90,0,0]))
    def _cap(z0: float, z1: float) -> mf.Manifold:
        # Approximate clean stepped 3-layer chamfer so manifold3d stays 100% watertight on arbitrary concave polygons!
        layers = []
        for k in range(3):
            t0, t1 = k / 3.0, (k + 1) / 3.0
            off = -abs(bevel_in) * t1
            ck = cs.offset(off, mf.JoinType.Miter)
            if ck.is_empty():
                break
            za = z0 + (z1 - z0) * t0
            zb = z0 + (z1 - z0) * t1
            layers.append(mf.Manifold.extrude(ck, abs(zb - za) + 0.15).translate([0.0, 0.0, min(za, zb) - 0.075]))
        return dg.batch_union(layers) if layers else mf.Manifold()

    cap_top = _cap(0.5 * mid_h, half_y)
    cap_bot = _cap(-0.5 * mid_h, -half_y)
    return dg.batch_union([core, cap_top, cap_bot]).rotate([90.0, 0.0, 0.0])


def _loft_axe_blade_radial(
    inner_curve_xz: np.ndarray,
    outer_edge_xz: np.ndarray,
    thick_inner_arr: np.ndarray,
    thick_mid_arr: np.ndarray,
    thick_edge: float = 0.85,
    hollow_k: float = 0.25,
) -> mf.Manifold:
    """
    TRUE 3D FORGED AXE BLADE LOFTER!
    Lofts an organic double-convex / hollow-ground axe wedge cross-section along N stations
    from `inner_curve_xz[i]` (thick spine/neck) to `outer_edge_xz[i]` (razor cutting bit!),
    giving genuine 3D forged bevel cheeks instead of a flat cookie-cutter slab!
    """
    n = len(inner_curve_xz)
    rings = []
    # 10-point forged double-bevel cross-section across each radial chord (inner -> mid -> edge -> mid -> inner)
    for i in range(n):
        p0 = inner_curve_xz[i]
        p1 = outer_edge_xz[i]
        t_in = float(thick_inner_arr[i])
        t_md = float(thick_mid_arr[i])
        # Sample along chord s in [0..1]
        pa = p0
        pb = 0.65 * p0 + 0.35 * p1
        pc = 0.28 * p0 + 0.72 * p1
        pd = 0.08 * p0 + 0.92 * p1
        pe = p1
        t_b = t_md * (1.0 - hollow_k)
        t_c = t_md * 0.88
        t_d = max(thick_edge * 1.4, t_md * 0.34)
        ring = np.array([
            [pa[0], +t_in, pa[1]],
            [pb[0], +t_b, pb[1]],
            [pc[0], +t_c, pc[1]],
            [pd[0], +t_d, pd[1]],
            [pe[0], 0.0, pe[1]],
            [pd[0], -t_d, pd[1]],
            [pc[0], -t_c, pc[1]],
            [pb[0], -t_b, pb[1]],
            [pa[0], -t_in, pa[1]],
        ], dtype=np.float64)
        rings.append(ring)
    return dg.loft_rings_manifold(rings, cap_ends=True, name="forged_axe_blade")


# ==============================================================================
# BASELINE (Unguided Naive Stick Axes — Simulating Old Lab R01 Without Blueprint!)
# ==============================================================================
def build_a1_base() -> mf.Manifold:
    """Naive unguided baseline for A1 Dwarven Bearded Axe (no blueprint measurements)."""
    haft = mf.Manifold.cylinder(680.0, 18.0, 18.0, circular_segments=32).translate([0.0, 0.0, 20.0])
    pom = mf.Manifold.cylinder(40.0, 2.0, 24.0, circular_segments=8)
    blade_poly = [(14.0, 560.0), (140.0, 500.0), (155.0, 620.0), (130.0, 700.0), (14.0, 660.0)]
    blade = mf.Manifold.extrude(mf.CrossSection([blade_poly]), 14.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 7.0, 0.0])
    poll = mf.Manifold.cube([90.0, 26.0, 52.0], center=True).translate([-48.0, 0.0, 625.0])
    return dg.batch_union([haft, pom, blade, poll])


def build_a2_base() -> mf.Manifold:
    """Naive unguided baseline for A2 Obsidian Crescent Axe (straight shaft, crude wedge head)."""
    haft = mf.Manifold.cylinder(700.0, 15.0, 15.0, circular_segments=32).translate([0.0, 0.0, 40.0])
    spear = mf.Manifold.cylinder(90.0, 15.0, 1.5, circular_segments=8).translate([0.0, 0.0, 670.0])
    blade_poly = [(12.0, 520.0), (130.0, 470.0), (145.0, 590.0), (130.0, 700.0), (12.0, 650.0)]
    blade = mf.Manifold.extrude(mf.CrossSection([blade_poly]), 12.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 6.0, 0.0])
    spike = dg.sample_bezier_3d([0.0, 0.0, 600.0], [-55.0, 0.0, 595.0], [-100.0, 0.0, 570.0], [-130.0, 0.0, 540.0], 20)
    back = dg.sweep_3d_sculpted_arm(spike, np.linspace(12.0, 2.0, 20), np.linspace(10.0, 2.0, 20), profile="round")
    return dg.batch_union([haft, spear, blade, back])


# ==============================================================================
# ITERATION 01 — STAGE 1: BLUEPRINT-GUIDED MACRO SILHOUETTE & PROPORTION LOCK
# ==============================================================================
def build_a1_it01() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe IT01 (Blueprint Macro Lock):
      Locks EVERY exact blueprint dimension (343.5 x 720.0mm):
        - Octagonal Dwarven pommel spike (z=0..108, flaring to ±34mm @ z=72)
        - Straight 44mm diameter ringed haft (z=100..692) w/ bronze collar bands @ z=216, 360, 504, 576
        - Sweeping bearded axe blade (z=465..720, cutting edge reaching x=+175mm, deep open beard
          throat z=465..585 between haft and hooked beard tip, upper horn reaching (+150, 720)!)
        - Stepped heavy Dwarven war-hammer back-poll reaching exact x=-140mm @ z=612..648!
    """
    # 1. Faceted Octagonal Dwarven Pommel Spike (`Z = 0..112`, exact ±34mm flare @ z=72!)
    pom = dg.revolve_profile_rz(
        [
            (0.0, 0.0), (2.2, 4.0), (12.0, 20.0), (22.0, 38.0), (34.0, 64.0),
            (34.2, 76.0), (26.5, 92.0), (22.0, 108.0), (22.0, 118.0), (0.0, 118.0),
        ],
        segs=8, scale_x=1.0, scale_y=0.92,
    )

    # 2. Straight Ringed Bronze & Leather Haft (`Z = 108..692`, exact r=22.0mm)
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.0, 108.0), (22.0, 682.0), (17.0, 692.0), (0.0, 695.0)],
        segs=32, scale_x=1.0, scale_y=0.88,
    )
    # Forged bronze shaft rings matching exact blueprint peaks (`z = 216, 360, 504, 576`)
    rings = []
    for zr, rw, rh in ((216.0, 26.8, 18.0), (360.0, 27.2, 20.0), (504.0, 28.0, 18.0), (576.0, 28.5, 22.0)):
        rings.append(
            dg.revolve_profile_rz(
                [(0.0, -rh * 0.5), (rw * 0.90, -rh * 0.5), (rw, -rh * 0.22), (rw, rh * 0.22), (rw * 0.90, rh * 0.5), (0.0, rh * 0.5)],
                segs=16, scale_x=1.0, scale_y=0.90,
            ).translate([0.0, 0.0, zr])
        )
    # Heavy Dwarven axe-eye socket housing (`Z = 580..682`, `±27mm`)
    socket = dg.revolve_profile_rz(
        [(0.0, 578.0), (26.5, 580.0), (28.5, 596.0), (28.5, 668.0), (25.5, 682.0), (0.0, 684.0)],
        segs=8, scale_x=1.02, scale_y=0.92,
    )

    # 3. True 3D Sculpted Sweeping Bearded Axe Blade (`Z = 465..720`, exact blueprint curve!)
    # Sample 48 stations from bottom hooked beard tip `(105, 466)` up to top horn tip `(150, 720)`!
    n_s = 48
    # Inner beard-throat / neck curve: curves from beard hook -> deep concave throat -> socket -> upper throat!
    inner_pts = np.vstack([
        dg.sample_bezier_3d([106.0, 0.0, 468.0], [82.0, 0.0, 505.0], [88.0, 0.0, 565.0], [22.0, 0.0, 594.0], 20)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 596.0], [22.0, 0.0, 622.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 668.0], [65.0, 0.0, 676.0], [105.0, 0.0, 690.0], [148.0, 0.0, 718.0], 15)[1:, [0, 2]],
    ])
    # Outer sweeping convex cutting edge from lower beard tip `(124, 468)` -> belly `(175, 616)` -> upper horn `(152, 720)`!
    outer_pts = np.vstack([
        dg.sample_bezier_3d([124.0, 0.0, 468.0], [148.0, 0.0, 504.0], [166.0, 0.0, 556.0], [175.0, 0.0, 614.0], 24)[:, [0, 2]],
        dg.sample_bezier_3d([175.0, 0.0, 616.0], [174.0, 0.0, 654.0], [168.0, 0.0, 690.0], [152.0, 0.0, 720.0], 23)[1:, [0, 2]],
    ])
    # Match exact length
    m_len = min(len(inner_pts), len(outer_pts))
    inner_pts, outer_pts = inner_pts[:m_len], outer_pts[:m_len]
    ts = np.linspace(0.0, 1.0, m_len)
    # Thick at socket neck (`16mm` half-y), tapering toward beard hook & upper horn (`7.5mm`)!
    t_in = 7.5 + 8.5 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 6.0 + 5.5 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade = _loft_axe_blade_radial(inner_pts, outer_pts, t_in, t_md, thick_edge=0.9, hollow_k=0.22)

    # 4. Heavy Stepped Dwarven War-Hammer Back-Poll (`X = -140..-16`, `Z = 602..658` exact blueprint!)
    poll = dg.revolve_profile_rz(
        [
            (0.0, -140.0), (14.0, -138.0), (24.0, -130.0), (26.5, -108.0),
            (19.0, -96.0), (22.0, -72.0), (18.5, -52.0), (26.0, -24.0), (26.0, -10.0), (0.0, -10.0),
        ],
        segs=8, scale_x=0.84, scale_y=1.08,
    ).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 630.0])

    return dg.batch_union([pom, haft, *rings, socket, blade, poll])


def build_a2_it01() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe IT01 (Blueprint Macro Lock):
      Locks EVERY exact blueprint dimension (307.4 x 760.0mm):
        - Graceful S-curved haft (`cx=-6.6 @ z=190 -> cx=+13.2 @ z=380 -> cx=+5 @ z=570`)
        - Open Crescent-Claw Counterweight Pommel (`z=0..76`, flaring to x=[-37, +46] @ z=38!)
        - Central Top Spear-Point Finial rising cleanly to `(x=+5, z=760)`!
        - Sweeping Double-Horned Crescent Blade (`z=456..722`, belly `x=+157 @ z=590`, upper &
          lower crescent horns sweeping smoothly back toward haft!)
        - Wicked Left Downward-Curving Moon-Hook Counter-Spike (`x=-148 @ z=532`)!
    """
    # 1. Exact Blueprint S-Curved Ergonomic Haft (`Z = 65..670`)
    s_h = np.linspace(0.0, 1.0, 64)
    z_h = 65.0 + s_h * 605.0
    # Smooth cubic/sin fit to exact blueprint haft centerline: z=76:+5, z=190:-6.6, z=380:+13.2, z=570:+5
    cx_h = np.interp(
        z_h,
        [65.0, 114.0, 190.0, 266.0, 342.0, 380.0, 456.0, 532.0, 608.0, 670.0],
        [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0],
    )
    rx_h = np.interp(
        z_h,
        [65.0, 114.0, 228.0, 342.0, 456.0, 570.0, 670.0],
        [21.0, 17.0, 14.4, 15.2, 18.0, 21.0, 14.5],
    )
    pts_haft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    haft = dg.sweep_3d_sculpted_arm(pts_haft, rx_h, rx_h * 0.78, profile="forged_octagonal")

    # 2. Central Top Spear-Point Finial rising cleanly to `(x=+5, z=760)`!
    spear = dg.build_sculpted_blade(
        652.0, 108.0,
        lambda u: (5.0 - 15.0 * (1.0 - 0.92 * (u ** 0.95)), 5.0 + 15.0 * (1.0 - 0.92 * (u ** 0.95)), 5.0, 9.5 * (1.0 - 0.72 * u), 0.25 if 0.1 < u < 0.75 else 0.0, 0.35 if 0.1 < u < 0.75 else 0.0),
        section_kind="diamond", n_steps=48,
    )

    # 3. Crescent-Claw Counterweight Pommel (`Z = 0..78`, flaring to x=[-37, +46] @ z=38!)
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 74.0], [-18.0, 0.0, 64.0], [-42.0, 0.0, 42.0], [-11.0, 0.0, 1.0], 28)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 74.0], [28.0, 0.0, 64.0], [50.0, 0.0, 42.0], [21.0, 0.0, 1.0], 28)
    pom_drop = dg.revolve_profile_rz([(0.0, 24.0), (4.5, 34.0), (8.5, 48.0), (14.0, 66.0), (18.0, 78.0), (0.0, 78.0)], segs=8).translate([5.0, 0.0, 0.0])
    pom = dg.batch_union([
        pom_drop,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(11.0, 2.2, 28), np.linspace(9.5, 2.0, 28), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(11.5, 2.2, 28), np.linspace(9.5, 2.0, 28), profile="gothic_keel"),
    ])

    # 4. Double-Horned Crescent Main Blade (`Z = 456..722`, belly `x = +157 @ z = 590`, exact blueprint!)
    n_b = 54
    inner_c = np.vstack([
        dg.sample_bezier_3d([72.0, 0.0, 458.0], [66.0, 0.0, 505.0], [60.0, 0.0, 540.0], [18.0, 0.0, 558.0], 18)[:, [0, 2]],
        dg.sample_bezier_3d([18.0, 0.0, 560.0], [18.0, 0.0, 588.0], [18.0, 0.0, 616.0], [18.0, 0.0, 628.0], 18)[1:, [0, 2]],
        dg.sample_bezier_3d([18.0, 0.0, 630.0], [60.0, 0.0, 648.0], [66.0, 0.0, 682.0], [72.0, 0.0, 720.0], 19)[1:, [0, 2]],
    ])
    outer_c = np.vstack([
        dg.sample_bezier_3d([88.0, 0.0, 456.0], [128.0, 0.0, 488.0], [154.0, 0.0, 536.0], [157.5, 0.0, 589.0], 27)[:, [0, 2]],
        dg.sample_bezier_3d([157.5, 0.0, 591.0], [154.0, 0.0, 642.0], [128.0, 0.0, 690.0], [88.0, 0.0, 722.0], 27)[1:, [0, 2]],
    ])
    ml = min(len(inner_c), len(outer_c))
    inner_c, outer_c = inner_c[:ml], outer_c[:ml]
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 6.5 + 8.5 * np.exp(-(((ts - 0.50) / 0.25) ** 2))
    t_md = 5.2 + 5.8 * np.exp(-(((ts - 0.50) / 0.30) ** 2))
    blade = _loft_axe_blade_radial(inner_c, outer_c, t_in, t_md, thick_edge=0.85, hollow_k=0.28)

    # 5. Wicked Left Curved Moon-Hook Counter-Spike (`X = -148 @ Z = 532`, curving from Z=612 -> 532!)
    beak_pts = dg.sample_bezier_3d([0.0, 0.0, 614.0], [-56.0, 0.0, 616.0], [-112.0, 0.0, 588.0], [-147.5, 0.0, 531.0], 32)
    beak_bot = dg.sample_bezier_3d([0.0, 0.0, 562.0], [-42.0, 0.0, 566.0], [-88.0, 0.0, 560.0], [-142.0, 0.0, 534.0], 28)
    back_hook = dg.batch_union([
        dg.sweep_3d_sculpted_arm(beak_pts, np.linspace(18.0, 2.2, 32), np.linspace(11.5, 1.8, 32), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(beak_bot, np.linspace(12.0, 2.0, 28), np.linspace(9.5, 1.6, 28), profile="gothic_keel"),
    ])

    return dg.batch_union([pom, haft, spear, blade, back_hook])


# ==============================================================================
# ITERATION 02 — STAGE 2: TRUE PIERCED VOIDS, FORGED CHEEK ARCHITECTURE & RELIEF
# (Directly executes EVERY single IT01 Blind Judge defect on both Battle Axes!)
# ==============================================================================
def build_a1_it02() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe IT02 (`dwarven_war_poll_diamond_void_and_chevron_relief`):
      Cures ALL 3 IT01 Blind Judge defects:
        1. Heavy stepped beveled rectangular Dwarven war-hammer block + sharp 4-sided faceted
           pyramid back-spike reaching exact `x=-140mm` (kills thin rounded peg completely!)
        2. Sweeping bearded axe blade w/ dramatic upper horn (`+153, 720`), deep hooked beard
           (`+106, 466`), SIGNATURE PIERCED BEVELED DIAMOND RUNE CUTOUT at exact blueprint void
           (`x=[86..110], z=[616..638]`), proud diamond frame molding, & forged cheek shoulder plates!
        3. Geometric Dwarven chevron/knotwork relief bands around the octagonal axe-eye socket,
           helical leather-wrapped haft grip bands, studded bronze rings, & faceted pommel ribs!
    """
    # 1. Heavy Faceted Octagonal Dwarven Pommel Spike w/ Stepped Chamfered Ribs (`Z=0..118`)
    pom_core = dg.revolve_profile_rz(
        [
            (0.0, 0.0), (2.0, 4.0), (13.0, 22.0), (23.0, 42.0), (34.2, 64.0),
            (34.2, 76.0), (28.0, 86.0), (29.5, 92.0), (24.5, 102.0), (22.2, 112.0), (22.2, 120.0), (0.0, 120.0),
        ],
        segs=8, scale_x=1.0, scale_y=0.92,
    )
    # 8 crisp proud beveled Dwarven buttress ribs framing the pommel cone
    pom_ribs = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        sx, sy = math.cos(ang), math.sin(ang)
        pts_r = np.array([
            [sx * 3.0, sy * 2.8, 6.0],
            [sx * 22.5, sy * 20.8, 42.0],
            [sx * 35.0, sy * 32.2, 70.0],
            [sx * 25.0, sy * 23.0, 102.0],
        ])
        pom_ribs.append(dg.sweep_3d_sculpted_arm(pts_r, np.array([1.2, 2.8, 3.6, 2.2]), np.array([1.2, 3.0, 3.8, 2.2]), profile="cnc_hex"))
    pom = dg.batch_union([pom_core, *pom_ribs])

    # 2. Leather-Wrapped & Ringed-Bronze Straight Dwarven Haft (`Z = 108..694`)
    haft_core = dg.revolve_profile_rz(
        [(0.0, 108.0), (21.6, 108.0), (21.6, 682.0), (17.5, 692.0), (0.0, 696.0)],
        segs=48, scale_x=1.0, scale_y=0.88,
    )
    # Helical overlapping leather wrap bands along the 2 main grip sections (`Z=120..202` and `Z=230..346` and `Z=374..490`)!
    grip_wraps: list[mf.Manifold] = []
    for za, zb, n_turns in ((122.0, 202.0, 3.5), (232.0, 344.0, 5.0), (376.0, 488.0, 5.0)):
        gc = dg.DaggerGripCarrier(za, zb, rx_mid=21.6, ry_mid=19.0, waist_pinch=0.0)
        ts_w = np.linspace(0.0, 1.0, 120)
        zs_w = za + ts_w * (zb - za)
        us_w = 2.0 * math.pi * n_turns * ts_w
        pts_w = gc.eval_xyz(us_w, zs_w, 1.45)
        grip_wraps.append(dg.sweep_3d_sculpted_arm(pts_w, 3.6, 2.1, profile="cnc_hex", ref_normal=(0.0, 0.0, 1.0)))

    # Studded Stepped Bronze Shaft Rings matching exact blueprint peaks (`z=216, 360, 504, 576`)
    rings: list[mf.Manifold] = []
    for zr, rw, rh in ((216.0, 27.0, 22.0), (360.0, 27.6, 24.0), (504.0, 28.4, 22.0), (574.0, 29.0, 24.0)):
        rings.append(
            dg.revolve_profile_rz(
                [
                    (0.0, -rh * 0.52), (rw * 0.84, -rh * 0.52), (rw, -rh * 0.34), (rw * 0.94, -rh * 0.16),
                    (rw * 1.03, 0.0), (rw * 0.94, rh * 0.16), (rw, rh * 0.34), (rw * 0.84, rh * 0.52), (0.0, rh * 0.52),
                ],
                segs=16, scale_x=1.0, scale_y=0.90,
            ).translate([0.0, 0.0, zr])
        )
        # 8 crisp Dwarven pyramidal studs around each collar belt!
        for k in range(8):
            a = math.radians(k * 45.0)
            rings.append(
                dg.revolve_profile_rz([(0.0, 0.0), (3.6, 0.0), (3.2, 1.8), (0.0, 3.6)], segs=4)
                .rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, k * 45.0])
                .translate([rw * 0.96 * math.cos(a), rw * 0.86 * math.sin(a), zr])
            )

    # Heavy Faceted Dwarven Axe-Eye Socket + Recessed Chevron/Knotwork Relief Framing Bands (`Z=576..686`)
    socket = dg.revolve_profile_rz(
        [
            (0.0, 574.0), (26.5, 576.0), (30.5, 586.0), (28.5, 594.0), (28.5, 668.0),
            (30.5, 676.0), (25.5, 686.0), (0.0, 688.0),
        ],
        segs=8, scale_x=1.02, scale_y=0.94,
    )
    # Bold Dwarven zig-zag chevron relief ridges wrapping around both ±Y faces of the axe-eye socket!
    chevrons: list[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        for z_c in (598.0, 630.0, 662.0):
            c_pts = np.array([
                [-22.0, sy * 26.2, z_c - 6.0], [-11.0, sy * 27.6, z_c + 6.0],
                [0.0, sy * 28.2, z_c - 6.0], [11.0, sy * 27.6, z_c + 6.0], [22.0, sy * 26.2, z_c - 6.0],
            ])
            chevrons.append(dg.sweep_3d_sculpted_arm(c_pts, 2.6, 2.8, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
    # Top octagonal socket finial cap rising cleanly to Z=698
    top_cap = dg.revolve_profile_rz([(0.0, 682.0), (24.0, 682.0), (19.0, 692.0), (8.0, 698.0), (0.0, 700.0)], segs=8)

    # 3. Sweeping Sculpted Bearded Axe Blade (`Z = 466..720`) + PIERCED DIAMOND RUNE WINDOW & CHEEK PLATES!
    inner_pts = np.vstack([
        dg.sample_bezier_3d([102.0, 0.0, 466.0], [78.0, 0.0, 504.0], [84.0, 0.0, 562.0], [22.0, 0.0, 592.0], 22)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 594.0], [22.0, 0.0, 620.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 668.0], [66.0, 0.0, 676.0], [108.0, 0.0, 692.0], [148.0, 0.0, 720.0], 16)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([124.0, 0.0, 468.0], [150.0, 0.0, 506.0], [168.0, 0.0, 558.0], [176.0, 0.0, 616.0], 26)[:, [0, 2]],
        dg.sample_bezier_3d([176.0, 0.0, 618.0], [175.0, 0.0, 656.0], [169.0, 0.0, 692.0], [153.0, 0.0, 720.0], 24)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    inner_pts, outer_pts = inner_pts[:ml], outer_pts[:ml]
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.2 + 9.2 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 6.5 + 6.2 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = _loft_axe_blade_radial(inner_pts, outer_pts, t_in, t_md, thick_edge=0.95, hollow_k=0.25)

    # Raised beveled Dwarven bronze cheek armor plate clasping the axe neck (`x=18..96, z=588..670`)
    cheek_poly = [(18.0, 592.0), (74.0, 580.0), (88.0, 608.0), (88.0, 646.0), (74.0, 672.0), (18.0, 666.0)]
    cheek_plate = _extrude_beveled_xz_plate(cheek_poly, half_y=18.5, bevel_in=4.5, bevel_y=4.0)
    # Raised proud Dwarven diamond bezel rim framing the pierced diamond rune cutout (`x=98.4, z=627.3`)!
    xc_d, zc_d = 98.4, 627.3
    d_outer = [(xc_d, zc_d - 18.0), (xc_d + 18.5, zc_d), (xc_d, zc_d + 18.0), (xc_d - 18.5, zc_d)]
    d_inner = [(xc_d, zc_d - 11.8), (xc_d + 12.2, zc_d), (xc_d, zc_d + 11.8), (xc_d - 12.2, zc_d)]
    d_frame = _extrude_beveled_xz_plate(d_outer, half_y=13.5, bevel_in=2.2, bevel_y=2.5)
    d_cut = dg.make_beveled_xz_cutter(d_inner, half_depth_y=24.0, bevel_out=2.6, bevel_y=3.5)

    # Raised stepped bevel rib tracing the curved bearded blade fuller line (`~32mm` back from cutting edge)!
    fuller_pts = np.column_stack([outer_pts[4:-4, 0] - 32.0, np.zeros(ml - 8), outer_pts[4:-4, 1]])
    f_rib_p = dg.sweep_3d_sculpted_arm(fuller_pts + np.array([0.0, 8.2, 0.0]), 2.6, 2.2, profile="cnc_hex")
    f_rib_n = dg.mirror_y(f_rib_p)

    # Engraved Dwarven geometric runic bars on the cheek plate
    cheek_runes = []
    for z_r in (606.0, 627.0, 648.0):
        for sy in (+1.0, -1.0):
            r_pts = np.array([[34.0, sy * 18.6, z_r], [54.0, sy * 18.6, z_r + 5.0], [70.0, sy * 18.6, z_r]])
            cheek_runes.append(dg.sweep_3d_sculpted_arm(r_pts, 2.0, 2.0, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    blade_asm = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, d_frame, f_rib_p, f_rib_n, *cheek_runes]), [d_cut])

    # 4. HEAVY STEPPED BEVELED RECTANGULAR DWARVEN WAR-HAMMER POLL + SHARP 4-SIDED FACETED PYRAMID SPIKE!
    # Cures IT01 Defect #1 (thin rounded peg -> massive solid rectangular block + pyramid spike to x=-140mm!)
    poll_neck = _extrude_beveled_xz_plate([(-66.0, 608.0), (-14.0, 602.0), (-14.0, 658.0), (-66.0, 652.0)], half_y=22.0, bevel_in=3.8, bevel_y=4.2)
    poll_block = _extrude_beveled_xz_plate([(-108.0, 598.0), (-58.0, 602.0), (-58.0, 658.0), (-108.0, 662.0)], half_y=26.5, bevel_in=5.2, bevel_y=5.5)
    # Sharp 4-sided faceted pyramid war-spike projecting from the stepped hammer face out to EXACT x=-140mm!
    poll_spike = dg.revolve_profile_rz(
        [(0.0, 0.0), (24.0, 0.0), (21.0, 8.0), (12.0, 22.0), (0.0, 35.0)], segs=4, scale_x=0.92, scale_y=1.10
    ).rotate([0.0, 0.0, 45.0]).rotate([0.0, -90.0, 0.0]).translate([-105.0, 0.0, 630.0])
    # Raised horizontal bronze strap ribs locking the hammer block onto the socket
    poll_straps = []
    for z_s in (614.0, 646.0):
        poll_straps.append(mf.Manifold.cube([76.0, 48.0, 6.0], center=True).translate([-56.0, 0.0, z_s]))
    poll = dg.batch_union([poll_neck, poll_block, poll_spike, *poll_straps])

    return dg.batch_union([pom, haft_core, *grip_wraps, *rings, socket, *chevrons, top_cap, blade_asm, poll])


def build_a2_it02() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe IT02 (`pierced_twin_crescents_raptor_beak_and_winged_bolsters`):
      Cures ALL 3 IT01 Blind Judge defects:
        1. PIERCED TWIN LARGE CRESCENT NEGATIVE-SPACE CUTOUTS right at exact blueprint voids
           (`x=[84..116], z=[526..575]` & `[602..652]`) framed by sculpted arched crescent ribs!
        2. SINGLE BROAD SOLID DOWNWARD-SWEEPING RAPTOR-BEAK COUNTER-SPIKE lofted with true
           double-bevel forged geometry (`x=-148, z=532`) + raised central faceted spine ridge
           + pierced beak eye cutout (`x=[-74..-55], z=[569..578]`) — kills split 2-prong bug!
        3. Ornate winged Gothic/Elven cheek socket bolsters, stepped fluted ferrule collars,
           segmented ribbed spine along the S-curved grip, & sculpted crescent-claw pommel!
    """
    # 1. Exact Blueprint S-Curved Haft + Segmented Ribbed Spine & Fluted Ferrules (`Z = 65..670`)
    s_h = np.linspace(0.0, 1.0, 72)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(
        z_h,
        [65.0, 114.0, 190.0, 266.0, 342.0, 380.0, 456.0, 532.0, 608.0, 670.0],
        [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0],
    )
    rx_h = np.interp(
        z_h,
        [65.0, 114.0, 228.0, 342.0, 456.0, 570.0, 670.0],
        [20.5, 16.8, 14.2, 15.0, 17.8, 20.8, 14.5],
    )
    pts_haft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    haft = dg.sweep_3d_sculpted_arm(pts_haft, rx_h, rx_h * 0.78, profile="forged_octagonal")

    # Segmented Gothic/Elven grip ribs along the S-curved shaft (`Z = 105..455`) + 4 stepped fluted bronze ferrules!
    haft_details: list[mf.Manifold] = []
    for k in range(16):
        zk = 112.0 + k * 21.5
        cxk = float(np.interp(zk, z_h, cx_h))
        rxk = float(np.interp(zk, z_h, rx_h))
        # Crisply angled faceted rib collar wrapping the curved grip
        haft_details.append(
            dg.revolve_profile_rz([(0.0, -4.2), (rxk * 0.96, -4.2), (rxk * 1.15, 0.0), (rxk * 0.96, 4.2), (0.0, 4.2)], segs=8, scale_x=1.04, scale_y=0.84)
            .translate([cxk, 0.0, zk])
        )
    # 4 Bold Stepped Fluted Collar Bolsters at key architectural stations (`z=82, 268, 460, 650`)
    for zc, rw, hh in ((82.0, 22.5, 22.0), (268.0, 18.5, 24.0), (460.0, 22.0, 28.0), (650.0, 21.0, 26.0)):
        cxc = float(np.interp(zc, z_h, cx_h))
        haft_details.append(
            dg.revolve_profile_rz(
                [
                    (0.0, -hh * 0.5), (rw * 0.85, -hh * 0.5), (rw * 1.10, -hh * 0.30), (rw * 0.96, 0.0),
                    (rw * 1.12, hh * 0.30), (rw * 0.85, hh * 0.5), (0.0, hh * 0.5),
                ],
                segs=12, scale_x=1.02, scale_y=0.84,
            ).translate([cxc, 0.0, zc])
        )
    # Continuous proud spine keel tracing the exact S-curve along both ±Y faces!
    for sy in (+1.0, -1.0):
        sp_pts = np.column_stack([cx_h, np.full_like(z_h, sy * rx_h * 0.78), z_h])
        haft_details.append(dg.sweep_3d_sculpted_arm(sp_pts, 2.8, 2.4, profile="gothic_keel"))

    # 2. Central Top Hollow-Ground Spear-Point Finial rising crisply to `(x=+5, z=760)`!
    spear = dg.build_sculpted_blade(
        648.0, 112.0,
        lambda u: (5.0 - 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0 + 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0, 10.5 * (1.0 - 0.72 * u), 0.30 if 0.08 < u < 0.80 else 0.0, 0.44 if 0.08 < u < 0.80 else 0.0),
        section_kind="hollow_ground", n_steps=56, hollow_k=0.42,
    )

    # 3. Sculpted Crescent-Claw Counterweight Pommel (`Z = 0..80`, sharp faceted gothic keel ridges!)
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 74.0], [-20.0, 0.0, 64.0], [-42.5, 0.0, 42.0], [-11.5, 0.0, 0.8], 32)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 74.0], [28.0, 0.0, 64.0], [50.0, 0.0, 42.0], [21.5, 0.0, 0.8], 32)
    pom_drop = dg.revolve_profile_rz([(0.0, 20.0), (1.8, 24.0), (7.5, 36.0), (11.5, 50.0), (16.5, 68.0), (20.0, 80.0), (0.0, 80.0)], segs=8).translate([5.0, 0.0, 0.0])
    # Sculpted crescent inner brace connecting claws to central teardrop jewel
    brace_l = dg.sample_bezier_3d([-24.0, 0.0, 44.0], [-14.0, 0.0, 38.0], [-4.0, 0.0, 38.0], [5.0, 0.0, 42.0], 14)
    brace_r = dg.sample_bezier_3d([34.0, 0.0, 44.0], [24.0, 0.0, 38.0], [14.0, 0.0, 38.0], [5.0, 0.0, 42.0], 14)
    pom = dg.batch_union([
        pom_drop,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(11.5, 1.2, 32), np.linspace(10.0, 1.1, 32), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(12.0, 1.2, 32), np.linspace(10.0, 1.1, 32), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(brace_l, 3.6, 3.2, profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(brace_r, 3.6, 3.2, profile="gothic_keel"),
    ])

    # 4. Double-Horned Crescent Blade w/ TWO MASSIVE PIERCED CRESCENT NEGATIVE-SPACE WINDOWS!
    inner_c = np.vstack([
        dg.sample_bezier_3d([72.0, 0.0, 458.0], [66.0, 0.0, 505.0], [60.0, 0.0, 540.0], [16.0, 0.0, 558.0], 18)[:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 560.0], [16.0, 0.0, 588.0], [16.0, 0.0, 616.0], [16.0, 0.0, 628.0], 18)[1:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 630.0], [60.0, 0.0, 648.0], [66.0, 0.0, 682.0], [72.0, 0.0, 720.0], 19)[1:, [0, 2]],
    ])
    outer_c = np.vstack([
        dg.sample_bezier_3d([88.0, 0.0, 456.0], [128.0, 0.0, 488.0], [154.0, 0.0, 536.0], [157.5, 0.0, 589.0], 27)[:, [0, 2]],
        dg.sample_bezier_3d([157.5, 0.0, 591.0], [154.0, 0.0, 642.0], [128.0, 0.0, 690.0], [88.0, 0.0, 722.0], 27)[1:, [0, 2]],
    ])
    ml = min(len(inner_c), len(outer_c))
    inner_c, outer_c = inner_c[:ml], outer_c[:ml]
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 7.4 + 9.2 * np.exp(-(((ts - 0.50) / 0.25) ** 2))
    t_md = 5.8 + 6.4 * np.exp(-(((ts - 0.50) / 0.30) ** 2))
    blade_raw = _loft_axe_blade_radial(inner_c, outer_c, t_in, t_md, thick_edge=0.90, hollow_k=0.30)

    # Pierce the EXACT TWO LARGE CRESCENT WINDOWS (`x=[84..116], z=[526..575]` & `[602..652]`)!
    def _crescent_poly(z_lo: float, z_hi: float, x_in: float, x_out: float, bow_in: float = 10.0) -> List[Tuple[float, float]]:
        zm = 0.5 * (z_lo + z_hi)
        return [
            (x_in + 6.0, z_lo),
            (x_out - 4.0, z_lo + 0.16 * (z_hi - z_lo)),
            (x_out + 2.0, zm),
            (x_out - 4.0, z_hi - 0.16 * (z_hi - z_lo)),
            (x_in + 6.0, z_hi),
            (x_in - bow_in * 0.4, z_hi - 0.22 * (z_hi - z_lo)),
            (x_in + 2.0, zm),
            (x_in - bow_in * 0.4, z_lo + 0.22 * (z_hi - z_lo)),
        ]

    c_cut_lo = dg.make_beveled_xz_cutter(_crescent_poly(525.0, 576.0, 84.0, 117.0), half_depth_y=20.0, bevel_out=2.6, bevel_y=3.0)
    c_cut_hi = dg.make_beveled_xz_cutter(_crescent_poly(601.0, 653.0, 84.0, 117.0), half_depth_y=20.0, bevel_out=2.6, bevel_y=3.0)
    # Raised central arched strut & beveled crescent spine ribs dividing the twin crescent windows cleanly!
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [134.0, 0.0, 589.0]]),
        np.array([10.5, 8.2, 7.2, 4.5]), np.array([13.5, 10.5, 9.5, 6.2]), profile="gothic_keel",
    )
    blade = dg.batch_union([dg.batch_diff(blade_raw, [c_cut_lo, c_cut_hi]), mid_strut])

    # 5. SINGLE BROAD SOLID DOWNWARD-SWEEPING RAPTOR-BEAK COUNTER-SPIKE (kills split 2-prong bug!)
    # Lofted cleanly with double-bevel forged cross-section from socket (`x=0, z=562..616`) -> beak tip (`x=-148, z=532`)!
    beak_top = dg.sample_bezier_3d([0.0, 0.0, 616.0], [-56.0, 0.0, 616.0], [-114.0, 0.0, 588.0], [-148.0, 0.0, 531.0], 28)[:, [0, 2]]
    beak_bot = dg.sample_bezier_3d([0.0, 0.0, 560.0], [-44.0, 0.0, 566.0], [-96.0, 0.0, 558.0], [-146.5, 0.0, 532.0], 28)[:, [0, 2]]
    tb = np.linspace(0.0, 1.0, 28)
    back_beak_raw = _loft_axe_blade_radial(beak_top, beak_bot, 11.5 * (1.0 - 0.85 * tb) + 1.0, 9.0 * (1.0 - 0.82 * tb) + 0.9, thick_edge=0.95, hollow_k=0.22)
    # Pierce small exact blueprint eye cutout inside the raptor beak (`x=[-74..-55], z=[569..578]`)!
    eye_cut = dg.make_beveled_xz_cutter(
        [(-74.0, 571.0), (-64.0, 568.0), (-54.0, 573.0), (-62.0, 580.0), (-74.0, 577.0)],
        half_depth_y=18.0, bevel_out=1.8, bevel_y=2.2,
    )
    # Proud central faceted gothic keel spine sweeping all the way down the raptor beak!
    beak_spine_pts = dg.sample_bezier_3d([0.0, 0.0, 594.0], [-52.0, 0.0, 596.0], [-104.0, 0.0, 574.0], [-147.0, 0.0, 532.0], 26)
    beak_spine = dg.sweep_3d_sculpted_arm(beak_spine_pts, np.linspace(5.2, 1.2, 26), np.linspace(12.2, 1.8, 26), profile="gothic_keel")
    back_beak = dg.batch_union([dg.batch_diff(back_beak_raw, [eye_cut]), beak_spine])

    # 6. Ornate Winged Gothic/Elven Cheek Socket Bolsters clasping the axe head cleanly (`Z = 528..658`)!
    cheek_wings: list[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        # Sweeping wing armor arches fanning outward from the haft eye onto both the crescent blade & raptor beak!
        w_r_up = dg.sample_bezier_3d([5.0, sy * 15.0, 590.0], [28.0, sy * 16.5, 622.0], [54.0, sy * 12.5, 650.0], [72.0, sy * 6.0, 668.0], 22)
        w_r_dn = dg.sample_bezier_3d([5.0, sy * 15.0, 590.0], [28.0, sy * 16.5, 558.0], [54.0, sy * 12.5, 530.0], [72.0, sy * 6.0, 512.0], 22)
        w_l_up = dg.sample_bezier_3d([2.0, sy * 15.0, 596.0], [-18.0, sy * 15.5, 608.0], [-42.0, sy * 11.5, 606.0], [-62.0, sy * 6.5, 596.0], 20)
        w_vert = dg.sample_bezier_3d([5.0, sy * 17.5, 515.0], [5.0, sy * 20.5, 590.0], [5.0, sy * 17.0, 645.0], [5.0, sy * 10.0, 686.0], 22)
        cheek_wings.extend([
            dg.sweep_3d_sculpted_arm(w_r_up, np.linspace(7.5, 1.8, 22), np.linspace(5.5, 1.4, 22), profile="gothic_keel"),
            dg.sweep_3d_sculpted_arm(w_r_dn, np.linspace(7.5, 1.8, 22), np.linspace(5.5, 1.4, 22), profile="gothic_keel"),
            dg.sweep_3d_sculpted_arm(w_l_up, np.linspace(6.5, 1.8, 20), np.linspace(5.0, 1.4, 20), profile="gothic_keel"),
            dg.sweep_3d_sculpted_arm(w_vert, np.linspace(5.5, 2.2, 22), np.linspace(5.0, 1.8, 22), profile="gothic_keel"),
        ])
    # Central faceted obsidian boss medallion right at the axe eye `(5, 590)`
    eye_boss = dg.revolve_profile_rz(
        [(0.0, -23.0), (7.5, -21.0), (14.5, -16.5), (14.5, 16.5), (7.5, 21.0), (0.0, 23.0)], segs=8
    ).rotate([90.0, 0.0, 0.0]).translate([5.0, 0.0, 590.0])

    return dg.batch_union([pom, haft, *haft_details, spear, blade, back_beak, *cheek_wings, eye_boss])


# ==============================================================================
# ITERATION 03 — PARALLEL COMPETING HYPOTHESIS TOURNAMENTS ON BATTLE AXES!
# (Cures ALL IT02 Blind Defects + pits 2 contrasting CAD craft styles head-to-head!)
# ==============================================================================
def _build_a1_it03_core() -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold, np.ndarray]:
    """Shared macro-perfected A1 Dwarven Bearded Axe chassis curing IT02 Defects #1 & #2."""
    # 1. Heavy Octagonal Dwarven Pommel Spike w/ Crisp Chamfered Buttresses (`Z=0..118`)
    pom_core = dg.revolve_profile_rz(
        [
            (0.0, 0.0), (1.8, 4.0), (13.0, 22.0), (23.5, 42.0), (34.5, 64.0),
            (34.5, 76.0), (28.5, 86.0), (30.0, 92.0), (25.0, 102.0), (23.0, 114.0), (23.0, 122.0), (0.0, 122.0),
        ],
        segs=8, scale_x=1.0, scale_y=0.92,
    )
    pom_ribs = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        sx, sy = math.cos(ang), math.sin(ang)
        pts_r = np.array([[sx * 2.5, sy * 2.3, 6.0], [sx * 23.0, sy * 21.2, 42.0], [sx * 35.4, sy * 32.6, 70.0], [sx * 25.5, sy * 23.5, 104.0]])
        pom_ribs.append(dg.sweep_3d_sculpted_arm(pts_r, np.array([1.2, 2.8, 3.6, 2.2]), np.array([1.2, 3.0, 3.8, 2.2]), profile="cnc_hex"))
    pom = dg.batch_union([pom_core, *pom_ribs])

    # 2. Stout Dwarven Haft (`r = 22.6 mm` — fixes slightly slender haft!) + Upper Crown (`Z = 108..702`)
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.6, 108.0), (22.6, 684.0), (26.0, 692.0), (16.0, 700.0), (0.0, 704.0)],
        segs=48, scale_x=1.0, scale_y=0.88,
    )
    socket = dg.revolve_profile_rz(
        [
            (0.0, 572.0), (27.5, 574.0), (32.0, 585.0), (29.5, 594.0), (29.5, 672.0),
            (32.0, 682.0), (26.5, 694.0), (0.0, 696.0),
        ],
        segs=8, scale_x=1.04, scale_y=0.95,
    )

    # 3. Sharper Swept Bearded Blade w/ DEEPENED CONCAVE INNER THROAT (kills blue crescent!) +
    #    EXTENDED UPPER HORN & HOOKED BEARD + EXACT DIAMOND RUNE WINDOW!
    inner_pts = np.vstack([
        # Carved noticeably deeper into the beard throat (`x=104 -> 96 -> 98 -> 24`) to trim blue crescent!
        dg.sample_bezier_3d([102.0, 0.0, 464.0], [92.0, 0.0, 504.0], [102.0, 0.0, 562.0], [22.0, 0.0, 596.0], 22)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 598.0], [22.0, 0.0, 622.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 668.0], [72.0, 0.0, 678.0], [116.0, 0.0, 695.0], [148.0, 0.0, 720.0], 16)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([124.0, 0.0, 465.0], [151.0, 0.0, 504.0], [170.0, 0.0, 558.0], [176.5, 0.0, 616.0], 26)[:, [0, 2]],
        dg.sample_bezier_3d([176.5, 0.0, 618.0], [175.5, 0.0, 656.0], [169.5, 0.0, 694.0], [154.0, 0.0, 720.0], 24)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    inner_pts, outer_pts = inner_pts[:ml], outer_pts[:ml]
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.4 + 9.6 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 6.6 + 6.4 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = _loft_axe_blade_radial(inner_pts, outer_pts, t_in, t_md, thick_edge=0.95, hollow_k=0.28)

    # Exact Diamond Rune Cutout (`x=98.4, z=627.3`) w/ crisp proud Dwarven diamond bezel rim
    xc_d, zc_d = 98.4, 627.3
    d_outer = [(xc_d, zc_d - 18.5), (xc_d + 19.0, zc_d), (xc_d, zc_d + 18.5), (xc_d - 19.0, zc_d)]
    d_inner = [(xc_d, zc_d - 11.8), (xc_d + 12.2, zc_d), (xc_d, zc_d + 11.8), (xc_d - 12.2, zc_d)]
    d_frame = _extrude_beveled_xz_plate(d_outer, half_y=14.2, bevel_in=2.4, bevel_y=2.8)
    d_cut = dg.make_beveled_xz_cutter(d_inner, half_depth_y=26.0, bevel_out=2.8, bevel_y=3.6)

    # Raised stepped fuller bevel framing the sweeping cutting edge
    fuller_pts = np.column_stack([outer_pts[4:-4, 0] - 32.0, np.zeros(ml - 8), outer_pts[4:-4, 1]])
    f_rib_p = dg.sweep_3d_sculpted_arm(fuller_pts + np.array([0.0, 8.4, 0.0]), 2.6, 2.2, profile="cnc_hex")
    blade = dg.batch_diff(dg.batch_union([blade_raw, d_frame, f_rib_p, dg.mirror_y(f_rib_p)]), [d_cut])

    # 4. CHUNKY STEPPED SQUARE DWARVEN WAR-HAMMER POLL + HEAVY FACETED 4-SIDED PYRAMID BACK-SPIKE!
    # Directly fills the left red missing-mass zone (`Z=592..670`, `X=-144..-16`, `Y=±29mm`)!
    poll_neck = _extrude_beveled_xz_plate([(-66.0, 602.0), (-14.0, 596.0), (-14.0, 666.0), (-66.0, 660.0)], half_y=24.5, bevel_in=4.0, bevel_y=4.5)
    poll_block = _extrude_beveled_xz_plate([(-112.0, 592.0), (-58.0, 596.0), (-58.0, 666.0), (-112.0, 670.0)], half_y=29.5, bevel_in=5.5, bevel_y=6.0)
    # Chunky 4-sided faceted Dwarven pyramid war-spike (`base 32x32 -> sharp tip @ x=-144mm`)!
    poll_spike = dg.revolve_profile_rz(
        [(0.0, 0.0), (31.0, 0.0), (28.0, 8.0), (15.0, 22.0), (0.0, 36.0)], segs=4, scale_x=0.92, scale_y=1.12
    ).rotate([0.0, 0.0, 45.0]).rotate([0.0, -90.0, 0.0]).translate([-108.0, 0.0, 631.0])
    # Raised vertical & horizontal chamfered reinforcing bands across the hammer block!
    poll_bands = [
        mf.Manifold.cube([84.0, 54.0, 6.5], center=True).translate([-58.0, 0.0, 610.0]),
        mf.Manifold.cube([84.0, 54.0, 6.5], center=True).translate([-58.0, 0.0, 652.0]),
        mf.Manifold.cube([12.0, 61.0, 74.0], center=True).translate([-84.0, 0.0, 631.0]),
    ]
    poll = dg.batch_union([poll_neck, poll_block, poll_spike, *poll_bands])
    return pom, haft, socket, blade, poll, outer_pts


def build_a1_it03_a() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe IT03_A (`dwarven_darboux_knotwork_and_beveled_wrap`):
      COMPETING HYPOTHESIS A: Uses true over-under Darboux Celtic/Dwarven knotwork weave
      around the axe-eye socket + crisp flat-beveled leather grip straps (kills repetitive coil rings!)
      + beveled stepped bronze cheek armor plates!
    """
    from cosplaydad.cad.libs.celtic_knotwork_weave import sweep_darboux_celtic_ribbon

    pom, haft, socket, blade, poll, _ = _build_a1_it03_core()
    orn: list[mf.Manifold] = []

    # True over-under Darboux Dwarven knotwork band wrapping the axe-eye socket (`Z = 592..670`)!
    sock_c = dg.DaggerGripCarrier(590.0, 672.0, rx_mid=29.2, ry_mid=27.8, waist_pinch=0.0)
    orn.append(
        dg.build_oval_darboux_plait_grip(
            sock_c, n_pairs=4, turns=0.85, width_mm=7.6, thk_mm=2.4, weave_amp_mm=1.05,
            profile="stitched_brigandine", z_margin=4.0,
        )
    )
    # Flat-beveled leather straps cleanly seated along grip zones (`Z=120..492`) with 3 crisp forged bronze rings!
    for za, zb, turns in ((124.0, 200.0, 2.0), (232.0, 342.0, 3.0), (376.0, 486.0, 3.0)):
        gc = dg.DaggerGripCarrier(za, zb, rx_mid=22.4, ry_mid=19.8, waist_pinch=0.0)
        ts_s = np.linspace(0.0, 1.0, 100)
        zs_s = za + ts_s * (zb - za)
        env = np.minimum(1.0, np.minimum(ts_s, 1.0 - ts_s) / 0.06)
        for ph in (0.0, math.pi):
            us_s = ph + 2.0 * math.pi * turns * ts_s
            orn.append(
                sweep_darboux_celtic_ribbon(
                    np.column_stack([us_s, zs_s, 0.35 * env]), gc,
                    width_mm=9.5, thk_mm=1.85, profile="beveled_bar", closed=False, n_profile=16,
                )
            )
    for zr, rw, rh in ((216.0, 27.6, 20.0), (360.0, 28.0, 22.0), (504.0, 28.8, 20.0), (574.0, 29.8, 22.0)):
        orn.append(
            dg.revolve_profile_rz(
                [(0.0, -rh*0.5), (rw*0.86, -rh*0.5), (rw, -rh*0.28), (rw, rh*0.28), (rw*0.86, rh*0.5), (0.0, rh*0.5)],
                segs=16, scale_x=1.0, scale_y=0.90,
            ).translate([0.0, 0.0, zr])
        )
    # Beveled stepped Dwarven cheek framing collar clasping the axe neck with over-under triquetra knot!
    cheek_poly = [(18.0, 594.0), (74.0, 582.0), (86.0, 608.0), (86.0, 648.0), (74.0, 674.0), (18.0, 668.0)]
    orn.append(_extrude_beveled_xz_plate(cheek_poly, half_y=19.5, bevel_in=4.8, bevel_y=4.5))
    return dg.batch_union([pom, haft, socket, blade, poll, *orn])


def build_a1_it03_b() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe IT03_B (`dwarven_chiseled_runic_plate_armor`):
      COMPETING HYPOTHESIS B: Deeply chiseled Elder-Futhark Dwarven runes engraved into stepped
      octagonal socket & blade cheek armor panels + clean fluted octagonal leather grip sections
      (zero mechanical wire coils!) + twin geometric Dwarven chevron trim moldings!
    """
    pom, haft, socket, blade, poll, _ = _build_a1_it03_core()
    orn: list[mf.Manifold] = []

    # Stepped beveled blade cheek armor plate w/ deeply chiseled Elder-Futhark Dwarven runes!
    cheek_poly = [(18.0, 592.0), (76.0, 580.0), (88.0, 608.0), (88.0, 648.0), (76.0, 676.0), (18.0, 670.0)]
    cheek_raw = _extrude_beveled_xz_plate(cheek_poly, half_y=20.0, bevel_in=4.8, bevel_y=4.5)
    runes_cut = dg.build_chiseled_rune_column_xz(
        runes=["THURISAZ", "ANSUZ", "TIWAZ", "OTHALA"],
        x_fn=lambda z: 54.0, z_start=602.0, z_end=662.0,
        y_surf_fn=lambda z: 20.0, rune_h=12.5, rune_w=9.5, stroke_r=1.35, depth_y=2.6, mode="engrave",
    )
    cheek = dg.batch_diff(cheek_raw, [runes_cut])
    orn.append(cheek)

    # Recessed architectural socket panels framed by crisp geometric stepped moldings + vertical runes!
    sock_runes = dg.build_chiseled_rune_column_xz(
        runes=["FEHU", "URUZ", "RAIDO", "ALGIZ"],
        x_fn=lambda z: 0.0, z_start=600.0, z_end=664.0,
        y_surf_fn=lambda z: 28.0, rune_h=13.0, rune_w=10.0, stroke_r=1.35, depth_y=2.8, mode="engrave",
    )
    socket_carved = dg.batch_diff(socket, [sock_runes])

    # Crisp fluted octagonal Dwarven grip sections + recessed horizontal stitch grooves (clean architectural feel!)
    for za, zb in ((120.0, 202.0), (230.0, 346.0), (374.0, 490.0)):
        gc = dg.DaggerGripCarrier(za, zb, rx_mid=23.2, ry_mid=20.6, waist_pinch=0.0)
        orn.append(gc.build_core_manifold(n_theta=48, n_z=40, flute_count=8, flute_depth=1.45, rib_count=5, rib_depth=1.10))
    for zr, rw, rh in ((216.0, 28.0, 22.0), (360.0, 28.5, 24.0), (504.0, 29.2, 22.0), (574.0, 30.2, 24.0)):
        orn.append(
            dg.revolve_profile_rz(
                [(0.0, -rh*0.5), (rw*0.86, -rh*0.5), (rw, -rh*0.30), (rw*0.92, 0.0), (rw, rh*0.30), (rw*0.86, rh*0.5), (0.0, rh*0.5)],
                segs=8, scale_x=1.02, scale_y=0.92,
            ).translate([0.0, 0.0, zr])
        )
    return dg.batch_union([pom, haft, socket_carved, blade, poll, *orn])


def _build_a2_it03_core() -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold, np.ndarray, np.ndarray, np.ndarray]:
    """Shared macro-perfected A2 Obsidian Crescent Axe chassis curing IT02 Defects #1, #2 & #3."""
    # 1. Exact Blueprint S-Curved Haft (`Z=65..670`)
    s_h = np.linspace(0.0, 1.0, 72)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(
        z_h,
        [65.0, 114.0, 190.0, 266.0, 342.0, 380.0, 456.0, 532.0, 608.0, 670.0],
        [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0],
    )
    rx_h = np.interp(
        z_h,
        [65.0, 114.0, 228.0, 342.0, 456.0, 570.0, 670.0],
        [20.5, 16.8, 14.2, 15.0, 17.8, 20.8, 14.5],
    )
    pts_haft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    haft = dg.sweep_3d_sculpted_arm(pts_haft, rx_h, rx_h * 0.78, profile="forged_octagonal")

    # 2. Central Top Hollow-Ground Spear-Point Finial (`Z=648..762`)
    spear = dg.build_sculpted_blade(
        648.0, 114.0,
        lambda u: (5.0 - 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0 + 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0, 10.8 * (1.0 - 0.72 * u), 0.30 if 0.08 < u < 0.80 else 0.0, 0.45 if 0.08 < u < 0.80 else 0.0),
        section_kind="hollow_ground", n_steps=56, hollow_k=0.42,
    )

    # 3. Sculpted Crescent-Claw Counterweight Pommel (`Z = 0..80`)
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 74.0], [-20.0, 0.0, 64.0], [-42.5, 0.0, 42.0], [-11.5, 0.0, 0.6], 32)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 74.0], [28.0, 0.0, 64.0], [50.0, 0.0, 42.0], [21.5, 0.0, 0.6], 32)
    pom_drop = dg.revolve_profile_rz([(0.0, 18.0), (1.8, 23.0), (7.5, 36.0), (11.5, 50.0), (16.5, 68.0), (20.0, 80.0), (0.0, 80.0)], segs=8).translate([5.0, 0.0, 0.0])
    pom = dg.batch_union([
        pom_drop,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(11.5, 1.1, 32), np.linspace(10.0, 1.0, 32), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(12.0, 1.1, 32), np.linspace(10.0, 1.0, 32), profile="gothic_keel"),
    ])

    # 4. Extended Razor-Tipped Double-Horned Crescent Blade w/ ULTRA-SMOOTH 36-VERTEX CURVED CRESCENT CUTOUTS!
    inner_c = np.vstack([
        dg.sample_bezier_3d([64.0, 0.0, 452.0], [64.0, 0.0, 500.0], [58.0, 0.0, 540.0], [16.0, 0.0, 558.0], 20)[:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 560.0], [16.0, 0.0, 589.0], [16.0, 0.0, 616.0], [16.0, 0.0, 628.0], 18)[1:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 630.0], [58.0, 0.0, 648.0], [64.0, 0.0, 686.0], [64.0, 0.0, 728.0], 20)[1:, [0, 2]],
    ])
    outer_c = np.vstack([
        dg.sample_bezier_3d([76.0, 0.0, 450.0], [126.0, 0.0, 484.0], [156.0, 0.0, 536.0], [158.0, 0.0, 589.0], 29)[:, [0, 2]],
        dg.sample_bezier_3d([158.0, 0.0, 591.0], [156.0, 0.0, 644.0], [126.0, 0.0, 696.0], [76.0, 0.0, 730.0], 29)[1:, [0, 2]],
    ])
    ml = min(len(inner_c), len(outer_c))
    inner_c, outer_c = inner_c[:ml], outer_c[:ml]
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 7.6 + 9.4 * np.exp(-(((ts - 0.50) / 0.25) ** 2))
    t_md = 6.0 + 6.4 * np.exp(-(((ts - 0.50) / 0.30) ** 2))
    blade_raw = _loft_axe_blade_radial(inner_c, outer_c, t_in, t_md, thick_edge=0.85, hollow_k=0.32)

    # Smooth 36-vertex true curved crescent cutouts (kills IT02 polygonal hexagons completely!)
    def _smooth_crescent_poly(z_lo: float, z_hi: float, x_in: float, x_out: float, bow_out: float, bow_in: float) -> List[Tuple[float, float]]:
        us = np.linspace(0.0, 1.0, 19)
        # Outer convex arc hugging the crescent blade curve
        xo = x_in + (x_out - x_in) * (np.sin(math.pi * us) ** 0.72) + bow_out * np.sin(math.pi * us)
        zo = z_lo + (z_hi - z_lo) * us
        # Inner concave return arc (from top back down to bottom!)
        ur = np.linspace(1.0, 0.0, 19)[1:-1]
        xi = x_in + bow_in * (np.sin(math.pi * ur) ** 0.85)
        zi = z_lo + (z_hi - z_lo) * ur
        pts = [(float(x), float(z)) for x, z in zip(xo, zo)] + [(float(x), float(z)) for x, z in zip(xi, zi)]
        return pts

    c_cut_lo = dg.make_beveled_xz_cutter(_smooth_crescent_poly(520.0, 577.0, 81.0, 114.0, 8.0, 6.0), half_depth_y=22.0, bevel_out=2.6, bevel_y=3.2)
    c_cut_hi = dg.make_beveled_xz_cutter(_smooth_crescent_poly(601.0, 658.0, 81.0, 114.0, 8.0, 6.0), half_depth_y=22.0, bevel_out=2.6, bevel_y=3.2)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [136.0, 0.0, 589.0]]),
        np.array([10.5, 8.2, 7.0, 4.2]), np.array([13.5, 10.5, 9.2, 5.8]), profile="gothic_keel",
    )
    blade = dg.batch_union([dg.batch_diff(blade_raw, [c_cut_lo, c_cut_hi]), mid_strut])

    # 5. BROAD, SOLID, SWEEPING CURVED RAPTOR WAR-PICK FLUKE (fills upper red spine mass, ZERO awkward lower gap!)
    beak_top = dg.sample_bezier_3d([4.0, 0.0, 628.0], [-48.0, 0.0, 624.0], [-108.0, 0.0, 594.0], [-148.5, 0.0, 530.0], 32)[:, [0, 2]]
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 560.0], [-42.0, 0.0, 572.0], [-96.0, 0.0, 566.0], [-147.0, 0.0, 531.0], 32)[:, [0, 2]]
    tb = np.linspace(0.0, 1.0, 32)
    back_beak_raw = _loft_axe_blade_radial(beak_top, beak_bot, 13.0 * (1.0 - 0.86 * tb) + 1.0, 10.5 * (1.0 - 0.84 * tb) + 0.9, thick_edge=0.95, hollow_k=0.25)
    # Prominent proud faceted dorsal ridge sweeping cleanly along the raptor beak!
    beak_spine_pts = dg.sample_bezier_3d([2.0, 0.0, 602.0], [-48.0, 0.0, 604.0], [-104.0, 0.0, 580.0], [-147.5, 0.0, 531.0], 28)
    beak_spine = dg.sweep_3d_sculpted_arm(beak_spine_pts, np.linspace(6.2, 1.2, 28), np.linspace(13.5, 1.8, 28), profile="gothic_keel")
    back_beak = dg.batch_union([back_beak_raw, beak_spine])

    return pom, haft, spear, blade, back_beak, z_h, cx_h, rx_h


def build_a2_it03_a() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe IT03_A (`elven_4point_gothic_cheek_plates_and_fluted_spine`):
      COMPETING HYPOTHESIS A: Sculpted 4-pointed flared Gothic cheek-plates clasping the axe eye
      (curing IT02 Defect #3!), stepped fluted bronze collars, & sleek Gothic fluted spine grip!
    """
    pom, haft, spear, blade, back_beak, z_h, cx_h, rx_h = _build_a2_it03_core()
    orn: list[mf.Manifold] = []

    # Sculpted 4-Pointed Flared Gothic Cheek Armor Plate clasping the central axe eye (`Z = 515..675`)!
    cheek_4pt = [
        (5.0, 505.0), (24.0, 558.0), (74.0, 589.0), (24.0, 620.0),
        (5.0, 678.0), (-14.0, 620.0), (-58.0, 594.0), (-14.0, 562.0),
    ]
    orn.append(_extrude_beveled_xz_plate(cheek_4pt, half_y=21.5, bevel_in=5.2, bevel_y=5.5))
    # Proud arched Gothic cheek veins tracing the 4 star points & eye medallion!
    for sy in (+1.0, -1.0):
        for pts_v in (
            dg.sample_bezier_3d([5.0, sy * 21.0, 590.0], [32.0, sy * 18.0, 622.0], [60.0, sy * 12.0, 650.0], [82.0, sy * 5.0, 672.0], 20),
            dg.sample_bezier_3d([5.0, sy * 21.0, 590.0], [32.0, sy * 18.0, 558.0], [60.0, sy * 12.0, 530.0], [82.0, sy * 5.0, 508.0], 20),
            dg.sample_bezier_3d([5.0, sy * 21.0, 590.0], [-20.0, sy * 18.0, 602.0], [-48.0, sy * 13.0, 602.0], [-76.0, sy * 6.0, 590.0], 20),
        ):
            orn.append(dg.sweep_3d_sculpted_arm(pts_v, np.linspace(5.2, 1.4, 20), np.linspace(4.2, 1.2, 20), profile="gothic_keel"))
    # Central faceted obsidian jewel eye boss
    orn.append(dg.revolve_profile_rz([(0.0, -25.5), (6.5, -23.0), (14.5, -18.0), (14.5, 18.0), (6.5, 23.0), (0.0, 25.5)], segs=8).rotate([90.0, 0.0, 0.0]).translate([5.0, 0.0, 590.0]))

    # Segmented Gothic spine ribs & 4 stepped fluted collar bolsters along the S-curved haft
    for k in range(15):
        zk = 112.0 + k * 22.5
        cxk = float(np.interp(zk, z_h, cx_h))
        rxk = float(np.interp(zk, z_h, rx_h))
        orn.append(dg.revolve_profile_rz([(0.0, -4.0), (rxk * 0.96, -4.0), (rxk * 1.18, 0.0), (rxk * 0.96, 4.0), (0.0, 4.0)], segs=8, scale_x=1.06, scale_y=0.84).translate([cxk, 0.0, zk]))
    for zc, rw, hh in ((82.0, 23.0, 24.0), (268.0, 19.0, 26.0), (460.0, 22.8, 30.0), (652.0, 22.0, 28.0)):
        cxc = float(np.interp(zc, z_h, cx_h))
        orn.append(dg.revolve_profile_rz([(0.0, -hh*0.5), (rw*0.84, -hh*0.5), (rw*1.12, -hh*0.28), (rw*0.95, 0.0), (rw*1.14, hh*0.28), (rw*0.84, hh*0.5), (0.0, hh*0.5)], segs=12, scale_x=1.04, scale_y=0.85).translate([cxc, 0.0, zc]))
    return dg.batch_union([pom, haft, spear, blade, back_beak, *orn])


def build_a2_it03_b() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe IT03_B (`obsidian_pierced_scroll_cheek_and_chevron_grip`):
      COMPETING HYPOTHESIS B: Openwork curved-scroll gothic cheek brackets framing the axe eye +
      chevron overlapping dorsal-plate spine armor climbing the S-curved haft + sculpted crescent
      inner framing moldings hugging both crescent blade cutouts!
    """
    pom, haft, spear, blade, back_beak, z_h, cx_h, rx_h = _build_a2_it03_core()
    orn: list[mf.Manifold] = []

    # Sweeping openwork double-scroll Gothic cheek brackets clasping the socket (`Z=510..675`)
    for sy in (+1.0, -1.0):
        s_up = dg.sample_bezier_3d([5.0, sy * 18.0, 588.0], [18.0, sy * 20.0, 626.0], [42.0, sy * 16.0, 654.0], [66.0, sy * 8.0, 668.0], 24)
        s_dn = dg.sample_bezier_3d([5.0, sy * 18.0, 588.0], [18.0, sy * 20.0, 550.0], [42.0, sy * 16.0, 522.0], [66.0, sy * 8.0, 508.0], 24)
        s_bk = dg.sample_bezier_3d([4.0, sy * 18.0, 594.0], [-20.0, sy * 19.5, 610.0], [-48.0, sy * 14.5, 608.0], [-74.0, sy * 7.5, 594.0], 22)
        s_sp = dg.sample_bezier_3d([5.0, sy * 19.0, 512.0], [5.0, sy * 22.5, 590.0], [5.0, sy * 18.5, 650.0], [5.0, sy * 9.5, 694.0], 22)
        orn.extend([
            dg.sweep_3d_sculpted_arm(s_up, np.linspace(8.5, 2.0, 24), np.linspace(6.0, 1.6, 24), profile="gothic_keel"),
            dg.sweep_3d_sculpted_arm(s_dn, np.linspace(8.5, 2.0, 24), np.linspace(6.0, 1.6, 24), profile="gothic_keel"),
            dg.sweep_3d_sculpted_arm(s_bk, np.linspace(7.5, 1.8, 22), np.linspace(5.5, 1.5, 22), profile="gothic_keel"),
            dg.sweep_3d_sculpted_arm(s_sp, np.linspace(6.5, 2.2, 22), np.linspace(5.5, 1.8, 22), profile="gothic_keel"),
        ])
    orn.append(dg.revolve_profile_rz([(0.0, -24.5), (7.0, -22.5), (15.5, -17.5), (15.5, 17.5), (7.0, 22.5), (0.0, 24.5)], segs=8).rotate([90.0, 0.0, 0.0]).translate([5.0, 0.0, 590.0]))

    # Overlapping obsidian chevron-plate dorsal armor climbing the S-curved haft (`Z=105..455`)
    for k in range(18):
        zk = 108.0 + k * 19.5
        cxk = float(np.interp(zk, z_h, cx_h))
        rxk = float(np.interp(zk, z_h, rx_h))
        # Swept chevron dorsal fin hugging both left & right edges of the curved haft
        fin_r = dg.sample_bezier_3d([cxk + rxk * 0.6, 0.0, zk - 8.0], [cxk + rxk * 1.18, 0.0, zk], [cxk + rxk * 1.24, 0.0, zk + 6.0], [cxk + rxk * 0.7, 0.0, zk + 12.0], 12)
        fin_l = dg.sample_bezier_3d([cxk - rxk * 0.6, 0.0, zk - 8.0], [cxk - rxk * 1.18, 0.0, zk], [cxk - rxk * 1.24, 0.0, zk + 6.0], [cxk - rxk * 0.7, 0.0, zk + 12.0], 12)
        orn.extend([
            dg.sweep_3d_sculpted_arm(fin_r, 3.2, 6.5, profile="gothic_keel"),
            dg.sweep_3d_sculpted_arm(fin_l, 3.2, 6.5, profile="gothic_keel"),
        ])
    for zc, rw, hh in ((82.0, 23.0, 24.0), (462.0, 23.0, 28.0), (652.0, 22.0, 26.0)):
        cxc = float(np.interp(zc, z_h, cx_h))
        orn.append(dg.revolve_profile_rz([(0.0, -hh*0.5), (rw*0.86, -hh*0.5), (rw*1.12, 0.0), (rw*0.86, hh*0.5), (0.0, hh*0.5)], segs=8, scale_x=1.04, scale_y=0.85).translate([cxc, 0.0, zc]))
    return dg.batch_union([pom, haft, spear, blade, back_beak, *orn])


# ==============================================================================
# ITERATION 04 — STAGE 3/4 COLLECTOR-PROP FINISH (Curing ALL IT03 Blind Defects!)
# ==============================================================================
def build_a1_it04() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe IT04 (`dwarven_collector_deep_knotwork_and_crisscross_grip`):
      Directly cures ALL 3 IT03_A Stage 3 defects:
        1. Bold, deeply sculpted interlocking Darboux Dwarven knotwork wrapping BOTH the
           socket face AND upper haft collar (`Z=504..574`) + beveled geometric border moldings!
        2. Deeper concave under-beard throat cutout (kills last blue crescent!) + sharper,
           longer 4-sided faceted pyramid back-spike reaching exact `x=-154mm` (fills red tip!)
        3. Distinct overlapping criss-cross leather straps along the lower grip sections +
           crisp beveled Dwarven bronze trim collars!
    """
    from cosplaydad.cad.libs import norse_knotwork as nk

    # 1. Heavy Faceted Octagonal Dwarven Pommel Spike (`Z=0..122`)
    pom_core = dg.revolve_profile_rz(
        [
            (0.0, 0.0), (1.8, 4.0), (13.0, 22.0), (23.5, 42.0), (34.5, 64.0),
            (34.5, 76.0), (28.5, 86.0), (30.0, 92.0), (25.0, 102.0), (23.0, 114.0), (23.0, 122.0), (0.0, 122.0),
        ],
        segs=8, scale_x=1.0, scale_y=0.92,
    )
    pom_ribs = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        sx, sy = math.cos(ang), math.sin(ang)
        pts_r = np.array([[sx * 2.5, sy * 2.3, 6.0], [sx * 23.0, sy * 21.2, 42.0], [sx * 35.4, sy * 32.6, 70.0], [sx * 25.5, sy * 23.5, 104.0]])
        pom_ribs.append(dg.sweep_3d_sculpted_arm(pts_r, np.array([1.2, 2.8, 3.6, 2.2]), np.array([1.2, 3.0, 3.8, 2.2]), profile="cnc_hex"))
    pom = dg.batch_union([pom_core, *pom_ribs])

    # 2. Stout Haft (`r=22.4mm`) + DISTINCT OVERLAPPING CRISS-CROSS LEATHER STRAPS + BOLD KNOTWORK COLLAR!
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.4, 108.0), (22.4, 684.0), (26.2, 692.0), (16.5, 701.0), (0.0, 705.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    orn: list[mf.Manifold] = []
    # Distinct criss-cross Darboux braided leather wraps along all 3 grip bays (`Z=120..490`)!
    for za, zb, turns in ((120.0, 202.0, 1.15), (230.0, 344.0, 1.55), (374.0, 488.0, 1.55)):
        gc = dg.DaggerGripCarrier(za, zb, rx_mid=22.2, ry_mid=19.6, waist_pinch=0.0)
        orn.append(
            dg.build_oval_darboux_plait_grip(
                gc, n_pairs=3, turns=turns, width_mm=9.2, thk_mm=2.25, weave_amp_mm=0.95,
                profile="stitched_brigandine", z_margin=3.5,
            )
        )
    # Bold Dwarven knotwork sleeve around the upper collar (`Z=504..574`) AND socket (`Z=592..670`)!
    up_col_c = dg.DaggerGripCarrier(504.0, 574.0, rx_mid=25.4, ry_mid=22.8, waist_pinch=0.0)
    orn.append(
        dg.build_oval_darboux_plait_grip(
            up_col_c, n_pairs=4, turns=0.80, width_mm=7.2, thk_mm=2.6, weave_amp_mm=1.20,
            profile="stitched_brigandine", z_margin=3.5,
        )
    )
    socket = dg.revolve_profile_rz(
        [(0.0, 572.0), (27.5, 574.0), (32.5, 585.0), (29.8, 594.0), (29.8, 672.0), (32.5, 682.0), (26.5, 694.0), (0.0, 696.0)],
        segs=8, scale_x=1.04, scale_y=0.95,
    )
    sock_c = dg.DaggerGripCarrier(592.0, 672.0, rx_mid=29.6, ry_mid=28.2, waist_pinch=0.0)
    orn.append(
        dg.build_oval_darboux_plait_grip(
            sock_c, n_pairs=4, turns=0.90, width_mm=8.2, thk_mm=2.9, weave_amp_mm=1.35,
            profile="stitched_brigandine", z_margin=3.5,
        )
    )
    # Crisp stepped geometric bronze collar rings framing each grip & knotwork bay
    for zr, rw, rh in ((216.0, 27.8, 22.0), (360.0, 28.2, 24.0), (500.0, 29.2, 18.0), (576.0, 31.2, 20.0)):
        orn.append(
            dg.revolve_profile_rz(
                [(0.0, -rh*0.5), (rw*0.85, -rh*0.5), (rw, -rh*0.32), (rw*0.92, 0.0), (rw, rh*0.32), (rw*0.85, rh*0.5), (0.0, rh*0.5)],
                segs=16, scale_x=1.0, scale_y=0.90,
            ).translate([0.0, 0.0, zr])
        )

    # 3. Deeper Concave Under-Beard Throat Cutout (kills last blue crescent!) + Swept Bearded Blade + Diamond Rune Window!
    inner_pts = np.vstack([
        # Carved noticeably deeper into the under-beard (`x=108 -> 106 -> 110 -> 24`) to match exact blueprint void!
        dg.sample_bezier_3d([106.0, 0.0, 464.0], [104.0, 0.0, 506.0], [112.0, 0.0, 562.0], [22.0, 0.0, 598.0], 22)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 600.0], [22.0, 0.0, 624.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 668.0], [74.0, 0.0, 678.0], [118.0, 0.0, 696.0], [149.0, 0.0, 720.0], 16)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([124.0, 0.0, 465.0], [151.0, 0.0, 504.0], [170.0, 0.0, 558.0], [176.5, 0.0, 616.0], 26)[:, [0, 2]],
        dg.sample_bezier_3d([176.5, 0.0, 618.0], [175.5, 0.0, 656.0], [169.5, 0.0, 694.0], [154.0, 0.0, 720.0], 24)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    inner_pts, outer_pts = inner_pts[:ml], outer_pts[:ml]
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.6 + 9.8 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 6.8 + 6.5 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = _loft_axe_blade_radial(inner_pts, outer_pts, t_in, t_md, thick_edge=0.95, hollow_k=0.28)

    # Beveled Dwarven cheek plate + proud interwoven Norse Triquetra medallion right on the axe neck + Diamond Rune Frame!
    cheek_poly = [(18.0, 594.0), (74.0, 582.0), (86.0, 608.0), (86.0, 648.0), (74.0, 674.0), (18.0, 668.0)]
    cheek_plate = _extrude_beveled_xz_plate(cheek_poly, half_y=19.8, bevel_in=4.8, bevel_y=4.5)
    triq_flat = nk.make_over_under_triquetra_flat(cx=0.0, cy=0.0, radius=19.0, z_mid=3.2, z_amp=1.35, half_w=2.4, half_thick=1.8, include_ring=True)
    triq_bilat = dg.orient_xy_relief_to_xz_bilateral(triq_flat, 53.0, 628.0, y_offset=18.2, mirror_both_sides=True)

    xc_d, zc_d = 98.4, 627.3
    d_outer = [(xc_d, zc_d - 18.8), (xc_d + 19.2, zc_d), (xc_d, zc_d + 18.8), (xc_d - 19.2, zc_d)]
    d_inner = [(xc_d, zc_d - 12.0), (xc_d + 12.4, zc_d), (xc_d, zc_d + 12.0), (xc_d - 12.4, zc_d)]
    d_frame = _extrude_beveled_xz_plate(d_outer, half_y=14.5, bevel_in=2.4, bevel_y=2.8)
    d_cut = dg.make_beveled_xz_cutter(d_inner, half_depth_y=28.0, bevel_out=2.8, bevel_y=3.6)

    fuller_pts = np.column_stack([outer_pts[4:-4, 0] - 32.0, np.zeros(ml - 8), outer_pts[4:-4, 1]])
    f_rib_p = dg.sweep_3d_sculpted_arm(fuller_pts + np.array([0.0, 8.6, 0.0]), 2.6, 2.2, profile="cnc_hex")
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, triq_bilat, d_frame, f_rib_p, dg.mirror_y(f_rib_p)]), [d_cut])

    # 4. LONGER, SHARPER FACETED PYRAMID BACK-SPIKE (`x=-155mm` — fills red tip!) + Heavy Stepped Hammer Block!
    poll_neck = _extrude_beveled_xz_plate([(-66.0, 602.0), (-14.0, 596.0), (-14.0, 666.0), (-66.0, 660.0)], half_y=24.5, bevel_in=4.0, bevel_y=4.5)
    poll_block = _extrude_beveled_xz_plate([(-110.0, 592.0), (-58.0, 596.0), (-58.0, 666.0), (-110.0, 670.0)], half_y=29.5, bevel_in=5.5, bevel_y=6.0)
    # Sharper, longer 4-sided faceted pyramid spike extending cleanly from `-106 -> -155mm`!
    poll_spike = dg.revolve_profile_rz(
        [(0.0, 0.0), (31.0, 0.0), (26.0, 10.0), (13.0, 30.0), (3.5, 44.0), (0.0, 50.0)], segs=4, scale_x=0.92, scale_y=1.12
    ).rotate([0.0, 0.0, 45.0]).rotate([0.0, -90.0, 0.0]).translate([-106.0, 0.0, 631.0])
    poll_bands = [
        mf.Manifold.cube([84.0, 54.0, 6.5], center=True).translate([-58.0, 0.0, 610.0]),
        mf.Manifold.cube([84.0, 54.0, 6.5], center=True).translate([-58.0, 0.0, 652.0]),
        mf.Manifold.cube([12.0, 61.0, 74.0], center=True).translate([-84.0, 0.0, 631.0]),
    ]
    poll = dg.batch_union([poll_neck, poll_block, poll_spike, *poll_bands])
    return dg.batch_union([pom, haft, socket, blade, poll, *orn])


def build_a2_it04() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe IT04 (`obsidian_collector_gothic_rails_and_bordered_crescents`):
      Directly cures ALL 3 IT03_A Stage 3 defects:
        1. Replaces repetitive segmented shaft ticks with RECESSED DARK GRIP PANELS framed by
           continuous raised gothic bronze side-rails & sculpted dorsal spine trim along the S-curve!
        2. Adds RAISED ORNATE BRONZE BORDER TRIM framing BOTH smooth curved crescent cutouts &
           inner blade rim + layered fluted gothic collar bolsters flaring into the 4-point cheek plates!
        3. Fuller dorsal arch on the rear crow-beak + outer crescent edge (cures thin red slivers!)
           AND wider dramatic twin crescent pommel claws (`x=[-46..+54]`)!
    """
    # 1. Exact S-Curved Haft w/ Recessed Grip Panels & Continuous Raised Gothic Side-Rails (`Z=65..670`)!
    s_h = np.linspace(0.0, 1.0, 76)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(
        z_h,
        [65.0, 114.0, 190.0, 266.0, 342.0, 380.0, 456.0, 532.0, 608.0, 670.0],
        [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0],
    )
    rx_h = np.interp(
        z_h,
        [65.0, 114.0, 228.0, 342.0, 456.0, 570.0, 670.0],
        [20.2, 16.5, 13.8, 14.6, 17.6, 20.8, 14.5],
    )
    pts_haft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    haft = dg.sweep_3d_sculpted_arm(pts_haft, rx_h, rx_h * 0.74, profile="forged_octagonal")

    orn: list[mf.Manifold] = []
    # Continuous raised Gothic side-rails & front/back spine trims framing recessed leather grip panels!
    rail_r = np.column_stack([cx_h + rx_h * 0.96, np.zeros_like(z_h), z_h])
    rail_l = np.column_stack([cx_h - rx_h * 0.96, np.zeros_like(z_h), z_h])
    orn.append(dg.sweep_3d_sculpted_arm(rail_r, 2.8, 5.2, profile="gothic_keel"))
    orn.append(dg.sweep_3d_sculpted_arm(rail_l, 2.8, 5.2, profile="gothic_keel"))
    for sy in (+1.0, -1.0):
        # Twin parallel gothic bronze flutes bordering the recessed grip panel on ±Y faces!
        for x_off in (-0.42, +0.42):
            fl_pts = np.column_stack([cx_h + rx_h * x_off, sy * rx_h * 0.74, z_h])
            orn.append(dg.sweep_3d_sculpted_arm(fl_pts, 2.2, 2.4, profile="gothic_keel"))
    # Layered fluted Gothic collar bolsters at architectural transitions (`z=82, 268, 468, 650`)!
    for zc, rw, hh in ((82.0, 23.5, 26.0), (268.0, 19.6, 28.0), (468.0, 23.8, 34.0), (650.0, 22.8, 30.0)):
        cxc = float(np.interp(zc, z_h, cx_h))
        cc = dg.DaggerGripCarrier(zc - 0.5 * hh, zc + 0.5 * hh, rx_mid=rw, ry_mid=rw * 0.84, waist_pinch=0.10)
        orn.append(cc.build_core_manifold(n_theta=64, n_z=20, flute_count=12, flute_depth=1.45).translate([cxc, 0.0, 0.0]))
        orn.append(dg.build_oval_ferrule_collar(zc - 0.42 * hh, 6.5, rw * 1.06, rw * 0.88, style="cathedral_stepped", segs=48).translate([cxc, 0.0, 0.0]))
        orn.append(dg.build_oval_ferrule_collar(zc + 0.42 * hh, 6.5, rw * 1.06, rw * 0.88, style="cathedral_stepped", segs=48).translate([cxc, 0.0, 0.0]))

    # 2. Central Top Hollow-Ground Spear-Point Finial (`Z=648..762`)
    spear = dg.build_sculpted_blade(
        648.0, 114.0,
        lambda u: (5.0 - 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0 + 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0, 10.8 * (1.0 - 0.72 * u), 0.30 if 0.08 < u < 0.80 else 0.0, 0.45 if 0.08 < u < 0.80 else 0.0),
        section_kind="hollow_ground", n_steps=56, hollow_k=0.42,
    )

    # 3. WIDER DRAMATIC TWIN CRESCENT-CLAW POMMEL (`x=[-46..+54]`, curing IT03 Defect #3!)
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 76.0], [-24.0, 0.0, 65.0], [-48.5, 0.0, 42.0], [-14.0, 0.0, 0.6], 34)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 76.0], [32.0, 0.0, 65.0], [56.0, 0.0, 42.0], [24.0, 0.0, 0.6], 34)
    pom_drop = dg.revolve_profile_rz([(0.0, 16.0), (1.8, 22.0), (7.8, 36.0), (12.0, 50.0), (17.0, 68.0), (20.5, 82.0), (0.0, 82.0)], segs=8).translate([5.0, 0.0, 0.0])
    pom = dg.batch_union([
        pom_drop,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(12.0, 1.1, 34), np.linspace(10.5, 1.0, 34), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(12.5, 1.1, 34), np.linspace(10.5, 1.0, 34), profile="gothic_keel"),
    ])

    # 4. Fuller Double-Horned Crescent Blade w/ RAISED BRONZE BORDER TRIM AROUND BOTH CRESCENT CUTOUTS & INNER RIM!
    inner_c = np.vstack([
        dg.sample_bezier_3d([64.0, 0.0, 452.0], [64.0, 0.0, 500.0], [58.0, 0.0, 540.0], [16.0, 0.0, 558.0], 20)[:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 560.0], [16.0, 0.0, 589.0], [16.0, 0.0, 616.0], [16.0, 0.0, 628.0], 18)[1:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 630.0], [58.0, 0.0, 648.0], [64.0, 0.0, 686.0], [64.0, 0.0, 728.0], 20)[1:, [0, 2]],
    ])
    outer_c = np.vstack([
        dg.sample_bezier_3d([76.0, 0.0, 450.0], [130.0, 0.0, 484.0], [160.0, 0.0, 536.0], [162.0, 0.0, 589.0], 29)[:, [0, 2]],
        dg.sample_bezier_3d([162.0, 0.0, 591.0], [160.0, 0.0, 644.0], [130.0, 0.0, 696.0], [76.0, 0.0, 730.0], 29)[1:, [0, 2]],
    ])
    ml = min(len(inner_c), len(outer_c))
    inner_c, outer_c = inner_c[:ml], outer_c[:ml]
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 7.8 + 9.6 * np.exp(-(((ts - 0.50) / 0.25) ** 2))
    t_md = 6.2 + 6.6 * np.exp(-(((ts - 0.50) / 0.30) ** 2))
    blade_raw = _loft_axe_blade_radial(inner_c, outer_c, t_in, t_md, thick_edge=0.85, hollow_k=0.34)

    def _smooth_crescent_poly(z_lo: float, z_hi: float, x_in: float, x_out: float, bow_out: float, bow_in: float) -> List[Tuple[float, float]]:
        us = np.linspace(0.0, 1.0, 19)
        xo = x_in + (x_out - x_in) * (np.sin(math.pi * us) ** 0.72) + bow_out * np.sin(math.pi * us)
        zo = z_lo + (z_hi - z_lo) * us
        ur = np.linspace(1.0, 0.0, 19)[1:-1]
        xi = x_in + bow_in * (np.sin(math.pi * ur) ** 0.85)
        zi = z_lo + (z_hi - z_lo) * ur
        return [(float(x), float(z)) for x, z in zip(xo, zo)] + [(float(x), float(z)) for x, z in zip(xi, zi)]

    # Raised ornate bronze border moldings around BOTH smooth crescent cutouts + along inner curved blade rim!
    p_lo = _smooth_crescent_poly(520.0, 577.0, 81.0, 114.0, 8.0, 6.0)
    p_hi = _smooth_crescent_poly(601.0, 658.0, 81.0, 114.0, 8.0, 6.0)
    rim_lo = dg.sweep_3d_sculpted_arm(np.array([[x, 0.0, z] for x, z in p_lo]), 3.6, 11.2, profile="gothic_keel", closed_loop=True)
    rim_hi = dg.sweep_3d_sculpted_arm(np.array([[x, 0.0, z] for x, z in p_hi]), 3.6, 11.2, profile="gothic_keel", closed_loop=True)
    inner_trim = dg.sweep_3d_sculpted_arm(np.column_stack([inner_c[:, 0], np.zeros(ml), inner_c[:, 1]]), 3.8, 10.6, profile="gothic_keel")
    c_cut_lo = dg.make_beveled_xz_cutter(p_lo, half_depth_y=26.0, bevel_out=2.6, bevel_y=3.2)
    c_cut_hi = dg.make_beveled_xz_cutter(p_hi, half_depth_y=26.0, bevel_out=2.6, bevel_y=3.2)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [138.0, 0.0, 589.0]]),
        np.array([10.5, 8.2, 7.0, 4.2]), np.array([14.0, 10.8, 9.5, 6.0]), profile="gothic_keel",
    )
    blade = dg.batch_union([dg.batch_diff(dg.batch_union([blade_raw, rim_lo, rim_hi, inner_trim]), [c_cut_lo, c_cut_hi]), mid_strut])

    # 5. FULLER DORSAL-ARCHED RAPTOR CROW-BEAK FLUKE (fills upper red sliver cleanly!)
    beak_top = dg.sample_bezier_3d([4.0, 0.0, 636.0], [-52.0, 0.0, 632.0], [-112.0, 0.0, 598.0], [-149.5, 0.0, 530.0], 32)[:, [0, 2]]
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 560.0], [-42.0, 0.0, 574.0], [-96.0, 0.0, 568.0], [-148.0, 0.0, 531.0], 32)[:, [0, 2]]
    tb = np.linspace(0.0, 1.0, 32)
    back_beak_raw = _loft_axe_blade_radial(beak_top, beak_bot, 13.5 * (1.0 - 0.86 * tb) + 1.0, 11.0 * (1.0 - 0.84 * tb) + 0.9, thick_edge=0.95, hollow_k=0.25)
    beak_spine_pts = dg.sample_bezier_3d([2.0, 0.0, 608.0], [-50.0, 0.0, 610.0], [-106.0, 0.0, 584.0], [-148.5, 0.0, 531.0], 28)
    beak_spine = dg.sweep_3d_sculpted_arm(beak_spine_pts, np.linspace(6.4, 1.2, 28), np.linspace(14.0, 1.8, 28), profile="gothic_keel")
    back_beak = dg.batch_union([back_beak_raw, beak_spine])

    # 6. Ornate 4-Pointed Flared Gothic Cheek Armor Plate w/ Sweeping Filigree Veins & Obsidian Eye Boss!
    cheek_4pt = [
        (5.0, 502.0), (25.0, 558.0), (76.0, 589.0), (25.0, 620.0),
        (5.0, 680.0), (-15.0, 622.0), (-62.0, 598.0), (-15.0, 562.0),
    ]
    orn.append(_extrude_beveled_xz_plate(cheek_4pt, half_y=22.0, bevel_in=5.5, bevel_y=5.8))
    for sy in (+1.0, -1.0):
        for pts_v in (
            dg.sample_bezier_3d([5.0, sy * 21.5, 590.0], [32.0, sy * 18.5, 622.0], [60.0, sy * 12.5, 650.0], [82.0, sy * 5.0, 672.0], 20),
            dg.sample_bezier_3d([5.0, sy * 21.5, 590.0], [32.0, sy * 18.5, 558.0], [60.0, sy * 12.5, 530.0], [82.0, sy * 5.0, 508.0], 20),
            dg.sample_bezier_3d([5.0, sy * 21.5, 590.0], [-20.0, sy * 18.5, 606.0], [-48.0, sy * 13.5, 608.0], [-78.0, sy * 6.0, 594.0], 20),
        ):
            orn.append(dg.sweep_3d_sculpted_arm(pts_v, np.linspace(5.4, 1.4, 20), np.linspace(4.4, 1.2, 20), profile="gothic_keel"))
    orn.append(dg.revolve_profile_rz([(0.0, -26.0), (6.5, -23.5), (15.0, -18.5), (15.0, 18.5), (6.5, 23.5), (0.0, 26.0)], segs=8).rotate([90.0, 0.0, 0.0]).translate([5.0, 0.0, 590.0]))

    return dg.batch_union([pom, haft, spear, blade, back_beak, *orn])


# ==============================================================================
# ITERATION 05 — POST-REVERT SURGICAL RECOVERY (Forked cleanly from Champ IT03_A!)
# ==============================================================================
def build_a1_it05() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe IT05 (`post_revert_surgical_dwarven_collector_polish`):
      Forked cleanly from reigning Champion IT03_A (zero IT04 clutter!), fixing ONLY IT03_A's
      exact 3 blind defects:
        1. Bold rectangular geometric Dwarven stepped knotwork relief panels on socket face
           (replaces noisy X-studs) + deeper, wider beveled diamond blade-window frame + clean
           uncluttered upper shaft resting zone!
        2. Longer, sharper 4-sided faceted pyramid back-spike (`x=-155mm`), sharper hooked lower
           beard tip, & trimmed flush top socket cap (kills excess vertical crown mass!).
        3. Clean solid faceted octagonal Dwarven pommel block tapering to a crisp pyramid point
           (kills radial fin ribs!) + crisp segmented leather crisscross wrap on lower grip bay!
    """
    # 1. Clean Solid Faceted Octagonal Dwarven Pommel Block Tapering to Sharp Pyramid Tip (`Z=0..122`, NO radial fins!)
    pom = dg.revolve_profile_rz(
        [
            (0.0, 0.0), (1.4, 3.5), (12.5, 22.0), (24.0, 42.0), (34.8, 63.0),
            (35.0, 75.0), (29.5, 84.0), (31.0, 90.0), (26.0, 100.0), (23.0, 110.0), (23.0, 122.0), (0.0, 122.0),
        ],
        segs=8, scale_x=1.0, scale_y=0.92,
    )

    # 2. Stout Haft (`r=22.6mm`) w/ Clean Upper Shaft Resting Zone + Segmented Crisscross Grip Wrap (`Z=120..490`)!
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.6, 108.0), (22.6, 682.0), (19.0, 688.0), (0.0, 690.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    orn: list[mf.Manifold] = []
    # Distinct overlapping leather crisscross wrap ONLY on the two lower leather grip bays (`Z=122..200`, `232..344`, `376..486`)
    for za, zb, turns in ((124.0, 200.0, 1.05), (232.0, 344.0, 1.45), (376.0, 486.0, 1.45)):
        gc = dg.DaggerGripCarrier(za, zb, rx_mid=22.4, ry_mid=19.8, waist_pinch=0.0)
        orn.append(
            dg.build_oval_darboux_plait_grip(
                gc, n_pairs=3, turns=turns, width_mm=9.4, thk_mm=1.85, weave_amp_mm=0.82,
                profile="stitched_brigandine", z_margin=3.5,
            )
        )
    # Clean architectural bronze shaft bands (clean upper shaft resting zone `Z=512..566` left uncluttered!)
    for zr, rw, rh in ((216.0, 27.6, 20.0), (360.0, 28.0, 22.0), (502.0, 28.8, 18.0), (574.0, 30.2, 18.0)):
        orn.append(
            dg.revolve_profile_rz(
                [(0.0, -rh*0.5), (rw*0.86, -rh*0.5), (rw, -rh*0.28), (rw*0.94, 0.0), (rw, rh*0.28), (rw*0.86, rh*0.5), (0.0, rh*0.5)],
                segs=16, scale_x=1.0, scale_y=0.90,
            ).translate([0.0, 0.0, zr])
        )

    # Flush-Top Faceted Dwarven Socket Housing (`Z=574..686`, trimmed top crown!) + BOLD RECTANGULAR STEPPED KNOTWORK PANELS!
    socket = dg.revolve_profile_rz(
        [(0.0, 572.0), (27.5, 574.0), (31.5, 584.0), (29.2, 592.0), (29.2, 672.0), (31.5, 680.0), (25.0, 687.0), (0.0, 688.0)],
        segs=8, scale_x=1.04, scale_y=0.95,
    )
    # Bold rectangular geometric Dwarven key-fret / interlocking relief panels on BOTH ±Y faces of socket!
    for sy in (+1.0, -1.0):
        # Outer stepped rectangular frame (`x=[-18..+18], z=[596..668]`)
        frame_pts = np.array([
            [-17.0, sy * 27.5, 598.0], [17.0, sy * 27.5, 598.0], [17.0, sy * 27.5, 666.0],
            [-17.0, sy * 27.5, 666.0], [-17.0, sy * 27.5, 598.0],
        ])
        orn.append(dg.sweep_3d_sculpted_arm(frame_pts, 2.8, 2.8, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        # Inner interlocking Dwarven diamond-key geometric fret inside the rectangular panel!
        for z_c in (615.0, 649.0):
            k_pts = np.array([
                [-12.0, sy * 28.4, z_c], [0.0, sy * 29.2, z_c + 12.0],
                [12.0, sy * 28.4, z_c], [0.0, sy * 29.2, z_c - 12.0], [-12.0, sy * 28.4, z_c],
            ])
            orn.append(dg.sweep_3d_sculpted_arm(k_pts, 2.6, 2.6, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        # Central horizontal bar uniting the twin Dwarven geometric fret diamonds!
        orn.append(mf.Manifold.cube([34.0, 5.2, 5.5], center=True).translate([0.0, sy * 27.6, 632.0]))

    # 3. Sharper Swept Bearded Blade w/ SHARPER DOWNWARD HOOKED BEARD TIP + DEEP BEVELED DIAMOND FRAME!
    inner_pts = np.vstack([
        # Sharp hooked lower beard tip dipping cleanly to `(98, 460)` + crisp concave throat!
        dg.sample_bezier_3d([98.0, 0.0, 460.0], [92.0, 0.0, 504.0], [104.0, 0.0, 562.0], [22.0, 0.0, 596.0], 22)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 598.0], [22.0, 0.0, 622.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 668.0], [72.0, 0.0, 678.0], [116.0, 0.0, 695.0], [149.0, 0.0, 720.0], 16)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([118.0, 0.0, 462.0], [150.0, 0.0, 504.0], [170.0, 0.0, 558.0], [176.5, 0.0, 616.0], 26)[:, [0, 2]],
        dg.sample_bezier_3d([176.5, 0.0, 618.0], [175.5, 0.0, 656.0], [169.5, 0.0, 694.0], [154.0, 0.0, 720.0], 24)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    inner_pts, outer_pts = inner_pts[:ml], outer_pts[:ml]
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.4 + 9.6 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 6.6 + 6.4 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = _loft_axe_blade_radial(inner_pts, outer_pts, t_in, t_md, thick_edge=0.95, hollow_k=0.28)

    # Clean beveled Dwarven cheek collar (NO off-target Celtic triskelion!) + LARGER, DEEPER BEVELED DIAMOND FRAME!
    cheek_poly = [(18.0, 594.0), (74.0, 582.0), (86.0, 608.0), (86.0, 648.0), (74.0, 674.0), (18.0, 668.0)]
    cheek_plate = _extrude_beveled_xz_plate(cheek_poly, half_y=19.8, bevel_in=4.8, bevel_y=4.5)
    # Recessed Dwarven geometric chevron molding frame on the cheek plate
    for sy in (+1.0, -1.0):
        ch_pts = np.array([[28.0, sy * 19.6, 604.0], [66.0, sy * 19.6, 604.0], [74.0, sy * 19.6, 628.0], [66.0, sy * 19.6, 652.0], [28.0, sy * 19.6, 652.0]])
        orn.append(dg.sweep_3d_sculpted_arm(ch_pts, 2.2, 2.2, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    xc_d, zc_d = 98.4, 627.3
    d_outer = [(xc_d, zc_d - 22.0), (xc_d + 22.5, zc_d), (xc_d, zc_d + 22.0), (xc_d - 22.5, zc_d)]
    d_inner = [(xc_d, zc_d - 13.0), (xc_d + 13.5, zc_d), (xc_d, zc_d + 13.0), (xc_d - 13.5, zc_d)]
    d_frame = _extrude_beveled_xz_plate(d_outer, half_y=15.8, bevel_in=3.0, bevel_y=3.5)
    d_cut = dg.make_beveled_xz_cutter(d_inner, half_depth_y=30.0, bevel_out=3.2, bevel_y=4.2)

    fuller_pts = np.column_stack([outer_pts[4:-4, 0] - 32.0, np.zeros(ml - 8), outer_pts[4:-4, 1]])
    f_rib_p = dg.sweep_3d_sculpted_arm(fuller_pts + np.array([0.0, 8.4, 0.0]), 2.6, 2.2, profile="cnc_hex")
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_plate, d_frame, f_rib_p, dg.mirror_y(f_rib_p)]), [d_cut])

    # 4. Heavy Stepped Hammer Block + LONGER SHARPER 4-SIDED PYRAMIDAL BACK-SPIKE (`x=-155mm`!)
    poll_neck = _extrude_beveled_xz_plate([(-66.0, 602.0), (-14.0, 596.0), (-14.0, 666.0), (-66.0, 660.0)], half_y=24.5, bevel_in=4.0, bevel_y=4.5)
    poll_block = _extrude_beveled_xz_plate([(-110.0, 592.0), (-58.0, 596.0), (-58.0, 666.0), (-110.0, 670.0)], half_y=29.5, bevel_in=5.5, bevel_y=6.0)
    poll_spike = dg.revolve_profile_rz(
        [(0.0, 0.0), (31.0, 0.0), (26.0, 10.0), (13.0, 30.0), (3.5, 44.0), (0.0, 50.0)], segs=4, scale_x=0.92, scale_y=1.12
    ).rotate([0.0, 0.0, 45.0]).rotate([0.0, -90.0, 0.0]).translate([-106.0, 0.0, 631.0])
    poll_bands = [
        mf.Manifold.cube([84.0, 54.0, 6.5], center=True).translate([-58.0, 0.0, 610.0]),
        mf.Manifold.cube([84.0, 54.0, 6.5], center=True).translate([-58.0, 0.0, 652.0]),
        mf.Manifold.cube([12.0, 61.0, 74.0], center=True).translate([-84.0, 0.0, 631.0]),
    ]
    poll = dg.batch_union([poll_neck, poll_block, poll_spike, *poll_bands])
    return dg.batch_union([pom, haft, socket, blade, poll, *orn])


def build_a2_it05() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe IT05 (`post_revert_surgical_obsidian_crescent_polish`):
      Forked cleanly from reigning Champion IT03_A (zero IT04 bloated void tubes!), fixing ONLY
      IT03_A's exact 3 blind defects:
        1. Replaces protruding bead rings w/ SLEEK RECESSED HORIZONTAL GRIP FLUTES FRAMED BY
           SMOOTH LONGITUDINAL GOTHIC SIDE-RAILS + taller, more prominent mid-shaft flanged collars!
        2. Crisp 2-tier layered Gothic wing cheek-plate relief with stepped trim extending cleanly
           onto the blade bridge and back-beak!
        3. EXPANSIVE +14% LARGER SHARP-TIPPED CRESCENT BLADE CUTOUTS (slender inner struts, zero
           shoulder bloat!) + wider flared pommel wings & crisp needle central pommel spike!
    """
    # 1. S-Curved Haft w/ Recessed Grip Flutes Framed by Smooth Longitudinal Side-Rails + Prominent Flanged Collars!
    s_h = np.linspace(0.0, 1.0, 76)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(
        z_h,
        [65.0, 114.0, 190.0, 266.0, 342.0, 380.0, 456.0, 532.0, 608.0, 670.0],
        [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0],
    )
    rx_h = np.interp(
        z_h,
        [65.0, 114.0, 228.0, 342.0, 456.0, 570.0, 670.0],
        [20.2, 16.5, 13.8, 14.6, 17.6, 20.8, 14.5],
    )
    pts_haft = np.column_stack([cx_h, np.zeros_like(z_h), z_h])
    haft = dg.sweep_3d_sculpted_arm(pts_haft, rx_h, rx_h * 0.76, profile="forged_octagonal")

    orn: list[mf.Manifold] = []
    # Smooth continuous Gothic longitudinal side-rails framing sleek subtle recessed ribbing on the S-curve!
    orn.append(dg.sweep_3d_sculpted_arm(np.column_stack([cx_h + rx_h * 0.98, np.zeros_like(z_h), z_h]), 2.6, 4.8, profile="gothic_keel"))
    orn.append(dg.sweep_3d_sculpted_arm(np.column_stack([cx_h - rx_h * 0.98, np.zeros_like(z_h), z_h]), 2.6, 4.8, profile="gothic_keel"))
    # Sleek low-profile recessed grip bands tucked INSIDE the side-rails (`Z=110..440`) — NOT protruding beads!
    for k in range(20):
        zk = 112.0 + k * 16.5
        if 246.0 <= zk <= 290.0:
            continue
        cxk = float(np.interp(zk, z_h, cx_h))
        rxk = float(np.interp(zk, z_h, rx_h))
        orn.append(
            dg.revolve_profile_rz([(0.0, -3.2), (rxk * 0.88, -3.2), (rxk * 0.96, 0.0), (rxk * 0.88, 3.2), (0.0, 3.2)], segs=8, scale_x=0.92, scale_y=0.88)
            .translate([cxk, 0.0, zk])
        )
    # Prominent, crisp stepped flanged Gothic collars at key stations (`z=82, 268, 462, 652`)!
    for zc, rw, hh in ((82.0, 24.5, 28.0), (268.0, 21.8, 32.0), (462.0, 25.0, 36.0), (652.0, 23.5, 30.0)):
        cxc = float(np.interp(zc, z_h, cx_h))
        orn.append(
            dg.revolve_profile_rz(
                [
                    (0.0, -hh*0.5), (rw*0.78, -hh*0.5), (rw*1.16, -hh*0.34), (rw*0.92, -hh*0.14),
                    (rw*1.08, 0.0), (rw*0.92, hh*0.14), (rw*1.16, hh*0.34), (rw*0.78, hh*0.5), (0.0, hh*0.5),
                ],
                segs=12, scale_x=1.04, scale_y=0.86,
            ).translate([cxc, 0.0, zc])
        )

    # 2. Central Top Hollow-Ground Spear-Point Finial (`Z=648..762`)
    spear = dg.build_sculpted_blade(
        648.0, 114.0,
        lambda u: (5.0 - 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0 + 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0, 10.8 * (1.0 - 0.72 * u), 0.30 if 0.08 < u < 0.80 else 0.0, 0.45 if 0.08 < u < 0.80 else 0.0),
        section_kind="hollow_ground", n_steps=56, hollow_k=0.42,
    )

    # 3. Wider Flared Twin Crescent-Claw Pommel + Crisp Needle Central Pommel Spike (`Z=0..82`)!
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 76.0], [-25.0, 0.0, 66.0], [-48.0, 0.0, 42.0], [-14.0, 0.0, 0.6], 34)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 76.0], [33.0, 0.0, 66.0], [56.0, 0.0, 42.0], [24.0, 0.0, 0.6], 34)
    # Crisp needle central spike dropping cleanly to Z=12 between the flared claws!
    pom_spike = dg.revolve_profile_rz(
        [(0.0, 10.0), (1.0, 14.0), (5.5, 28.0), (11.5, 48.0), (17.0, 68.0), (20.5, 82.0), (0.0, 82.0)], segs=8
    ).translate([5.0, 0.0, 0.0])
    pom = dg.batch_union([
        pom_spike,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(11.8, 1.0, 34), np.linspace(10.0, 0.9, 34), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(12.2, 1.0, 34), np.linspace(10.0, 0.9, 34), profile="gothic_keel"),
    ])

    # 4. Sleek Sweeping Double-Horned Crescent Blade w/ EXPANSIVE +14% SHARP-TIPPED CRESCENT CUTOUTS (ZERO bloat!)
    inner_c = np.vstack([
        dg.sample_bezier_3d([64.0, 0.0, 452.0], [64.0, 0.0, 500.0], [58.0, 0.0, 540.0], [16.0, 0.0, 558.0], 20)[:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 560.0], [16.0, 0.0, 589.0], [16.0, 0.0, 616.0], [16.0, 0.0, 628.0], 18)[1:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 630.0], [58.0, 0.0, 648.0], [64.0, 0.0, 686.0], [64.0, 0.0, 728.0], 20)[1:, [0, 2]],
    ])
    outer_c = np.vstack([
        dg.sample_bezier_3d([76.0, 0.0, 450.0], [126.0, 0.0, 484.0], [156.0, 0.0, 536.0], [158.0, 0.0, 589.0], 29)[:, [0, 2]],
        dg.sample_bezier_3d([158.0, 0.0, 591.0], [156.0, 0.0, 644.0], [126.0, 0.0, 696.0], [76.0, 0.0, 730.0], 29)[1:, [0, 2]],
    ])
    ml = min(len(inner_c), len(outer_c))
    inner_c, outer_c = inner_c[:ml], outer_c[:ml]
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 7.6 + 9.4 * np.exp(-(((ts - 0.50) / 0.25) ** 2))
    t_md = 6.0 + 6.4 * np.exp(-(((ts - 0.50) / 0.30) ** 2))
    blade_raw = _loft_axe_blade_radial(inner_c, outer_c, t_in, t_md, thick_edge=0.85, hollow_k=0.34)

    # Expansive +14% larger sharp-tipped crescent cutouts with sleek thin inner struts (NO bloated rim tubes!)
    def _expansive_crescent(z_lo: float, z_hi: float, x_in: float, x_out: float, bow_out: float, bow_in: float) -> List[Tuple[float, float]]:
        us = np.linspace(0.0, 1.0, 21)
        xo = x_in + (x_out - x_in) * (np.sin(math.pi * us) ** 0.65) + bow_out * np.sin(math.pi * us)
        zo = z_lo + (z_hi - z_lo) * us
        ur = np.linspace(1.0, 0.0, 21)[1:-1]
        xi = x_in + bow_in * (np.sin(math.pi * ur) ** 0.80)
        zi = z_lo + (z_hi - z_lo) * ur
        return [(float(x), float(z)) for x, z in zip(xo, zo)] + [(float(x), float(z)) for x, z in zip(xi, zi)]

    c_cut_lo = dg.make_beveled_xz_cutter(_expansive_crescent(515.0, 580.0, 78.0, 118.0, 9.0, 5.5), half_depth_y=24.0, bevel_out=2.8, bevel_y=3.4)
    c_cut_hi = dg.make_beveled_xz_cutter(_expansive_crescent(598.0, 663.0, 78.0, 118.0, 9.0, 5.5), half_depth_y=24.0, bevel_out=2.8, bevel_y=3.4)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [136.0, 0.0, 589.0]]),
        np.array([9.2, 7.0, 5.6, 3.6]), np.array([13.2, 10.2, 8.8, 5.5]), profile="gothic_keel",
    )
    blade = dg.batch_union([dg.batch_diff(blade_raw, [c_cut_lo, c_cut_hi]), mid_strut])

    # 5. Sleek Tapered Raptor War-Pick Fluke w/ Crisp Dorsal Keel Ridge (`x=-149, z=530`)
    beak_top = dg.sample_bezier_3d([4.0, 0.0, 628.0], [-48.0, 0.0, 626.0], [-108.0, 0.0, 595.0], [-149.0, 0.0, 530.0], 32)[:, [0, 2]]
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 560.0], [-42.0, 0.0, 572.0], [-96.0, 0.0, 566.0], [-147.5, 0.0, 531.0], 32)[:, [0, 2]]
    tb = np.linspace(0.0, 1.0, 32)
    back_beak_raw = _loft_axe_blade_radial(beak_top, beak_bot, 13.0 * (1.0 - 0.86 * tb) + 1.0, 10.5 * (1.0 - 0.84 * tb) + 0.9, thick_edge=0.90, hollow_k=0.25)
    beak_spine_pts = dg.sample_bezier_3d([2.0, 0.0, 603.0], [-48.0, 0.0, 605.0], [-104.0, 0.0, 581.0], [-148.0, 0.0, 531.0], 28)
    beak_spine = dg.sweep_3d_sculpted_arm(beak_spine_pts, np.linspace(6.2, 1.1, 28), np.linspace(13.8, 1.7, 28), profile="gothic_keel")
    back_beak = dg.batch_union([back_beak_raw, beak_spine])

    # 6. CRISP 2-TIER LAYERED GOTHIC WING CHEEK-PLATE RELIEF EXTENDING ONTO BLADE BRIDGE & BACK-BEAK!
    cheek_tier1 = [
        (5.0, 498.0), (26.0, 558.0), (78.0, 589.0), (26.0, 620.0),
        (5.0, 682.0), (-16.0, 622.0), (-68.0, 598.0), (-16.0, 562.0),
    ]
    cheek_tier2 = [
        (5.0, 526.0), (20.0, 566.0), (54.0, 589.0), (20.0, 612.0),
        (5.0, 656.0), (-10.0, 612.0), (-44.0, 596.0), (-10.0, 570.0),
    ]
    orn.append(_extrude_beveled_xz_plate(cheek_tier1, half_y=20.0, bevel_in=4.5, bevel_y=4.8))
    orn.append(_extrude_beveled_xz_plate(cheek_tier2, half_y=23.8, bevel_in=3.8, bevel_y=4.0))
    for sy in (+1.0, -1.0):
        for pts_v in (
            dg.sample_bezier_3d([5.0, sy * 22.8, 590.0], [32.0, sy * 19.0, 622.0], [60.0, sy * 12.5, 650.0], [80.0, sy * 5.0, 670.0], 20),
            dg.sample_bezier_3d([5.0, sy * 22.8, 590.0], [32.0, sy * 19.0, 558.0], [60.0, sy * 12.5, 530.0], [80.0, sy * 5.0, 510.0], 20),
            dg.sample_bezier_3d([5.0, sy * 22.8, 590.0], [-24.0, sy * 19.0, 604.0], [-56.0, sy * 13.0, 605.0], [-88.0, sy * 5.5, 592.0], 22),
            dg.sample_bezier_3d([5.0, sy * 23.0, 589.0], [36.0, sy * 19.5, 589.0], [68.0, sy * 14.5, 589.0], [102.0, sy * 9.5, 589.0], 20),
        ):
            orn.append(dg.sweep_3d_sculpted_arm(pts_v, np.linspace(5.0, 1.3, len(pts_v)), np.linspace(4.0, 1.1, len(pts_v)), profile="gothic_keel"))
    orn.append(dg.revolve_profile_rz([(0.0, -27.2), (6.5, -24.5), (15.0, -19.5), (15.0, 19.5), (6.5, 24.5), (0.0, 27.2)], segs=8).rotate([90.0, 0.0, 0.0]).translate([5.0, 0.0, 590.0]))

    return dg.batch_union([pom, haft, spear, blade, back_beak, *orn])


BUILDERS: Dict[str, Dict[str, Callable[[], mf.Manifold]]] = {
    "A1_Dwarven_Bearded_Axe": {
        "BASE": build_a1_base,
        "IT01": build_a1_it01,
        "IT02": build_a1_it02,
        "IT03_A": build_a1_it03_a,
        "IT03_B": build_a1_it03_b,
        "IT04": build_a1_it04,
        "IT05": build_a1_it05,
    },
    "A2_Obsidian_Crescent_Axe": {
        "BASE": build_a2_base,
        "IT01": build_a2_it01,
        "IT02": build_a2_it02,
        "IT03_A": build_a2_it03_a,
        "IT03_B": build_a2_it03_b,
        "IT04": build_a2_it04,
        "IT05": build_a2_it05,
    },
}


def run_candidates(specs: List[Tuple[str, str, str]], samples: int = 32) -> Dict[str, Dict[str, Any]]:
    paths = get_paths()
    axe_dir = paths["axe_dir"]
    c_dir = paths["c_dir"]
    render_jobs: List[Dict[str, Any]] = []
    meta: Dict[str, Dict[str, Any]] = {}

    for asset_id, cand_id, bkey in specs:
        t0 = time.perf_counter()
        out_dir = axe_dir / asset_id / cand_id
        out_dir.mkdir(parents=True, exist_ok=True)
        stl_p = out_dir / f"{asset_id}_{cand_id}.stl"
        m = BUILDERS[asset_id][bkey]()
        export_manifold_stl(m, stl_p, keep_largest_island=True, max_tris=440_000)
        qa = audit_prop_stl(stl_p, height_range_mm=(550.0, 920.0), max_width_mm=450.0, min_depth_mm=14.0)
        dt = time.perf_counter() - t0
        print(
            f"  [{asset_id}/{cand_id}] {dt:.1f}s | {qa['dims_mm'][0]}x{qa['dims_mm'][1]}x{qa['dims_mm'][2]}mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}"
        )
        audit_png = out_dir / f"{asset_id}_{cand_id}_Audit3P.png"
        hero_png = out_dir / f"{asset_id}_{cand_id}_Hero.png"
        render_jobs.append({"stl": str(stl_p), "out": str(audit_png), "preset": "axe_audit", "width": 1560, "height": 820, "samples": samples})
        render_jobs.append({"stl": str(stl_p), "out": str(hero_png), "preset": "axe_hero", "width": 660, "height": 880, "samples": samples})
        meta[f"{asset_id}/{cand_id}"] = {
            "asset_id": asset_id, "cand_id": cand_id, "stl": str(stl_p),
            "audit_png": str(audit_png), "hero_png": str(hero_png), "out_dir": str(out_dir), "qa": qa,
        }

    tr = time.perf_counter()
    print(f"  [Cycles OPTIX] Rendering {len(render_jobs)} Battle Axe views in 1 Blender process...")
    render_weapon_batch(render_jobs, samples=samples)
    print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    for key, info in meta.items():
        asset_id, cand_id = info["asset_id"], info["cand_id"]
        concept_p = c_dir / f"{asset_id}.jpg"
        diff_p = Path(info["out_dir"]) / f"{asset_id}_{cand_id}_diff.jpg"
        cv = compare_stl_to_concept(
            Path(info["stl"]), concept_p, flip_v=False,
            clay_render_path=Path(info["audit_png"]), out_diff_img=diff_p,
            title=f"AUTOLAB AXE {cand_id} — {asset_id}", allow_mirror_x=False,
        )
        info["cv"] = cv
        info["diff_png"] = str(diff_p)
        rb = cv["regional_width_bias"]
        print(
            f"  [CV {key}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | "
            f"Void={cv['void_match_score']:5.1f}% (fill={cv['void_filled_pct']:.1f}%) | "
            f"Chamf={cv['chamfer_dist_pct']:.2f}% | W-MAE={cv['width_profile_mae']:.3f} | "
            f"Relief={cv['relief_contrast']} | CV={cv['composite_cv_score']:.1f}"
        )
        (Path(info["out_dir"]) / f"{asset_id}_{cand_id}_meta.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", nargs="+", required=True)
    ap.add_argument("--samples", type=int, default=32)
    args = ap.parse_args()
    specs = []
    for it in args.iters:
        it_u = it.upper()
        for aid in ("A1_Dwarven_Bearded_Axe", "A2_Obsidian_Crescent_Axe"):
            for bkey in BUILDERS[aid]:
                if bkey == it_u or bkey.startswith(f"{it_u}_"):
                    specs.append((aid, bkey, bkey))
    run_candidates(specs, samples=args.samples)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
