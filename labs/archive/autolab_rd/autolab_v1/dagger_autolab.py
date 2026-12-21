#!/usr/bin/env python3
"""
AutoLab Proof 1: Dagger Benchmark (`B1_Cathedral` & `B4_AbyssalBone`)
=====================================================================
Uses `cosplaydad.labs.autolab` (Blueprint extraction, exact CV Silhouette IoU +
Red/Blue Diff, Blind Shuffled A/B & Parallel Branch Tournaments, Hard Keep/Revert,
and Experiment Ledger) to break cleanly past the Old Lab R07 stall!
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

# Reuse proven parametric geometry primitives from the Dagger Forge & promoted CAD SDKs
DAGGER_LAB_DIR = Path(__file__).resolve().parents[1] / "dagger_forge_lab"
if str(DAGGER_LAB_DIR) not in sys.path:
    sys.path.insert(0, str(DAGGER_LAB_DIR))

import dagger_geometry as dg
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    audit_prop_stl,
    compare_stl_to_concept,
    compose_blind_tournament_sheet,
    export_manifold_stl,
    route_next_bottleneck,
)


def get_paths() -> Dict[str, Path]:
    drive = find_drive_root()
    old_lab = drive / "06_Parametric_Suites" / "07_Cosplay_Dagger_Forge_Lab"
    auto_root = drive / "06_Parametric_Suites" / "08_AutoLab_V1_Engine_Proof"
    dag_dir = auto_root / "02_Daggers_AutoLab"
    for p in (auto_root, dag_dir, auto_root / "00_Blueprints", auto_root / "05_Reports"):
        p.mkdir(parents=True, exist_ok=True)
    return {
        "old_lab": old_lab,
        "auto_root": auto_root,
        "dag_dir": dag_dir,
        "bp_dir": auto_root / "00_Blueprints",
        "ledger": auto_root / "experiment_ledger.jsonl",
    }


TARGET_META = {
    "B1_Cathedral": {
        "concept_rel": ("Concepts_10", "C01_Cathedral_Reliquary.jpg"),
        "flip_v": True,
        "prop_class": "Gothic Cathedral Reliquary Cosplay Dagger",
    },
    "B4_AbyssalBone": {
        "concept_rel": ("Concepts_10", "C07_Abyssal_Bone_Coral.jpg"),
        "flip_v": False,
        "prop_class": "Abyssal Bone & Coral Organic Cosplay Dagger",
    },
}


def load_blueprint_interp(asset_id: str) -> Dict[str, Callable[[float], float]]:
    """Load `blueprint.json` as smooth continuous `x_left(z)`, `x_right(z)`, `width(z)`, `cx(z)` interpolators!"""
    bp = json.loads((get_paths()["bp_dir"] / f"{asset_id}_blueprint.json").read_text(encoding="utf-8"))
    st = bp["stations"]
    zs = np.array([s["z_mm"] for s in st], dtype=np.float64)
    xls = np.array([s["x_left_mm"] for s in st], dtype=np.float64)
    xrs = np.array([s["x_right_mm"] for s in st], dtype=np.float64)
    ws = np.array([s["width_mm"] for s in st], dtype=np.float64)
    cxs = np.array([s["center_x_mm"] for s in st], dtype=np.float64)
    return {
        "bp": bp,
        "zs": zs,
        "x_left": lambda z: np.interp(z, zs, xls),
        "x_right": lambda z: np.interp(z, zs, xrs),
        "width": lambda z: np.interp(z, zs, ws),
        "cx": lambda z: np.interp(z, zs, cxs),
    }


# ==============================================================================
# ITERATION 01 — STAGE 1: BLUEPRINT-GUIDED MACRO SILHOUETTE & PROPORTION LOCK
# (Strict Error-Budget Stage 1: Nail exact silhouette, aspect, guard span, blade
#  taper/S-curve, and pommel hook directly from extracted Concept Blueprint!)
# ==============================================================================
def build_b1_it01() -> mf.Manifold:
    """
    B1_Cathedral IT01 (Stage 1 Macro Silhouette Lock):
      Directly locks to C01 blueprint measurements:
        - Slim tapered Gothic spire pommel (Z=0..56, max half-w 18.2mm @ Z=40)
        - Sleek waisted Gothic grip (Z=54..152, w=26..30mm)
        - Tall, commanding arched Cathedral Bridge Crossguard spanning EXACT 125mm width
          x ~36mm vertical arch height (Z=150..198, fixing Old Lab's skinny 150mm arms!)
        - Authentic C01 long-parallel Gothic spear-point blade (Z=194..405: 42mm base ->
          30mm @ 85% height -> crisp spear taper to tip!)
    """
    bp = load_blueprint_interp("B1_Cathedral")

    # 1. Slim Tapered Gothic Spire Pommel (Z = 0..56, matching C01's exact ±18mm profile!)
    pom_core = dg.revolve_profile_rz(
        [
            (0.0, 0.0), (2.2, 4.0), (6.8, 13.0), (10.5, 21.0), (14.8, 31.0),
            (18.0, 39.0), (18.2, 44.0), (14.6, 51.0), (13.0, 58.0), (0.0, 58.0),
        ],
        segs=8, scale_x=1.0, scale_y=0.78,
    )
    # 4 slim gothic buttress ribs hugging the spire cleanly (no bloated flared ears!)
    pom_ribs = []
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(ang_d)
        sx, sy = math.cos(a), math.sin(a)
        rx = 18.0 if abs(sx) > 0.5 else 14.0
        pts = dg.sample_bezier_3d(
            [sx * rx * 0.80, sy * rx * 0.80, 53.0],
            [sx * rx * 1.02, sy * rx * 1.02, 40.0],
            [sx * rx * 0.62, sy * rx * 0.62, 20.0],
            [sx * 1.5, sy * 1.5, 2.0], 24,
        )
        pom_ribs.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(2.6, 1.0, 24), np.linspace(2.4, 1.0, 24), profile="gothic_keel"))
    pom = dg.batch_union([pom_core, *pom_ribs])

    # 2. Sleek Tapered Gothic Grip (Z = 54..154, exact 26..30mm width from blueprint)
    grip_c = dg.DaggerGripCarrier(
        54.0, 154.0, rx_mid=13.5, ry_mid=10.2, waist_pinch=0.0,
        rx_fn=lambda s: 13.2 + 1.8 * (s ** 1.2) + 0.8 * np.sin(math.pi * s),
        ry_fn=lambda s: 9.8 + 1.4 * (s ** 1.2) + 0.6 * np.sin(math.pi * s),
    )
    grip = grip_c.build_core_manifold(n_theta=72, n_z=48, flute_count=8, flute_depth=0.95)
    f_bot = dg.build_oval_ferrule_collar(60.0, 12.0, 14.8, 11.4, style="cathedral_stepped", segs=64)
    f_top = dg.build_oval_ferrule_collar(148.0, 13.0, 15.8, 12.2, style="cathedral_stepped", segs=64)

    # 3. Tall Arched Cathedral-Bridge Crossguard (EXACT 125mm span: x=[-62.5..+62.5], Z=150..198!)
    # Matches C01's wide, vertically substantial gothic gallery crossguard!
    wing_poly = [
        (12.0, 152.0), (26.0, 153.5), (44.0, 156.5), (61.5, 160.5),
        (62.5, 174.0), (61.5, 187.5), (46.0, 189.0), (28.0, 192.5), (12.0, 196.0),
    ]
    wing_slab = dg.make_beveled_xz_cutter(wing_poly, half_depth_y=7.2, bevel_out=-1.4, bevel_y=4.8)
    # Upper & lower bold gothic keel beams framing the exact outer arch contour
    u_pts = dg.sample_bezier_3d([0.0, 0.0, 195.5], [22.0, 0.0, 192.0], [44.0, 0.0, 189.5], [61.5, 0.0, 187.5], 30)
    l_pts = dg.sample_bezier_3d([0.0, 0.0, 152.5], [22.0, 0.0, 154.0], [44.0, 0.0, 156.5], [61.5, 0.0, 160.5], 30)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(3.4, 2.6, 30), np.linspace(8.8, 6.2, 30), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(3.4, 2.6, 30), np.linspace(8.8, 6.2, 30), profile="gothic_keel")
    # Vertical outer gothic turret cap sealing x=61.5 cleanly between Z=160..188
    turret = dg.sweep_3d_sculpted_arm(
        np.array([[61.5, 0.0, 158.0], [62.2, 0.0, 174.0], [61.5, 0.0, 190.0]]),
        3.2, 7.2, profile="gothic_keel",
    )
    wing_r = dg.batch_union([wing_slab, u_beam, l_beam, turret])

    # Central Cathedral Rose Hub + Tall Pointed Gothic Gable Chappe (Z = 152..216)
    hub = dg.revolve_profile_rz(
        [(0.0, -11.5), (17.5, -11.5), (21.0, -8.2), (21.0, 8.2), (17.5, 11.5), (0.0, 11.5)], segs=8
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, 174.0])
    gable_poly = [(-21.5, 184.0), (21.5, 184.0), (19.5, 202.0), (11.0, 214.0), (0.0, 222.0), (-11.0, 214.0), (-19.5, 202.0)]
    gable = dg.make_beveled_xz_cutter(gable_poly, half_depth_y=8.2, bevel_out=-1.6, bevel_y=5.4)
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub, gable])

    # 4. Exact Blueprint-Locked Gothic Spear-Point Blade (Z = 194..405)
    z_bl0 = 194.0
    bl_len = 211.0

    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        # Smoothly follow blueprint half-width with sharp clean spear tip at u -> 1
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.55 * t
        w = max(0.55, w_bp)
        ht = 6.8 * (1.0 - 0.64 * (u ** 1.05))
        if 0.14 < u < 0.84:
            tf = (u - 0.14) / 0.70
            fw = 0.28 * (1.0 - 0.25 * tf)
            fd = 0.45 * (math.sin(math.pi * tf) ** 0.6)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=120, hollow_k=0.40)
    return dg.batch_union([pom, grip, f_bot, f_top, guard, blade])


def build_b4_it01() -> mf.Manifold:
    """
    B4_AbyssalBone IT01 (Stage 1 Macro Silhouette Lock):
      Fixes ALL 3 fatal macro errors Old Lab missed across 7 rounds:
        1. Left-curving pommel hook (x=-34mm @ z=20 -> tip x=-24mm @ z=0) + right coral counterweight spur (+25mm)
        2. TRUE Asymmetric C07 S-Guard: LEFT wing droops DOWNWARD (z=136..170, x=-54mm),
           RIGHT wing sweeps UPWARD (z=170..214, x=+61mm) — kills Old Lab's wrong symmetric horns!
        3. Exact Blueprint-Driven Serpentine Flame/Claw Blade (z=205..405): curves LEFT at mid-blade
           (cx=-6.7mm @ z=303) then sweeps GRACEFULLY RIGHT to tip (cx=+22.7mm @ z=405)!
    """
    bp = load_blueprint_interp("B4_AbyssalBone")

    # 1. Iconic Curved Left Pommel Horn + Right Coral Counterweight Spur (Z = 0..48)
    p_left = dg.sample_bezier_3d([1.0, 0.0, 48.0], [-4.0, 0.0, 32.0], [-33.0, 0.0, 22.0], [-24.0, 0.0, 1.5], 28)
    p_right = dg.sample_bezier_3d([2.0, 0.0, 42.0], [10.0, 0.0, 30.0], [22.0, 0.0, 24.0], [25.5, 0.0, 18.0], 20)
    p_web = dg.sample_bezier_3d([-18.0, 0.0, 22.0], [-6.0, 0.0, 22.0], [6.0, 0.0, 24.0], [16.0, 0.0, 22.0], 16)
    pom = dg.batch_union([
        dg.sweep_3d_sculpted_arm(p_left, np.linspace(12.5, 4.2, 28), np.linspace(11.0, 3.6, 28), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_right, np.linspace(8.2, 2.2, 20), np.linspace(7.2, 2.0, 20), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(p_web, np.linspace(7.5, 5.0, 16), np.linspace(6.5, 4.5, 16), profile="round"),
    ])

    # 2. Exact Blueprint-Curved Bone Vertebra Grip (Z = 40..150, bowing RIGHT cx=+8mm @ z=101!)
    grip_c = dg.DaggerGripCarrier(
        40.0, 152.0, rx_mid=16.5, ry_mid=11.5, waist_pinch=0.0,
        rx_fn=lambda s: np.maximum(11.0, 0.46 * bp["width"](40.0 + s * 112.0)),
        ry_fn=lambda s: 11.2 + 1.4 * np.sin(math.pi * s),
        curve_x_fn=lambda s: bp["cx"](40.0 + s * 112.0),
    )
    grip = grip_c.build_core_manifold(n_theta=72, n_z=56, rib_count=5, rib_depth=1.8, flute_count=6, flute_depth=0.9)

    # 3. TRUE Asymmetric C07 Coral-Bone S-Guard (LEFT drops z=138..168 -> x=-54; RIGHT rises z=166..212 -> x=+61!)
    g_left_main = dg.sample_bezier_3d([0.0, 0.0, 164.0], [-18.0, 0.0, 162.0], [-38.0, 0.0, 156.0], [-53.5, 0.0, 146.0], 28)
    g_left_lower = dg.sample_bezier_3d([-4.0, 0.0, 142.0], [-20.0, 0.0, 140.0], [-36.0, 0.0, 140.0], [-51.0, 0.0, 145.0], 24)
    g_left_upper = dg.sample_bezier_3d([-12.0, 0.0, 166.0], [-28.0, 0.0, 168.0], [-42.0, 0.0, 166.0], [-53.0, 0.0, 158.0], 22)

    g_right_main = dg.sample_bezier_3d([4.0, 0.0, 168.0], [22.0, 0.0, 174.0], [44.0, 0.0, 186.0], [60.5, 0.0, 198.0], 28)
    g_right_upper = dg.sample_bezier_3d([8.0, 0.0, 188.0], [24.0, 0.0, 198.0], [42.0, 0.0, 206.0], [58.5, 0.0, 205.0], 24)
    g_right_lower = dg.sample_bezier_3d([8.0, 0.0, 152.0], [22.0, 0.0, 162.0], [38.0, 0.0, 174.0], [54.0, 0.0, 184.0], 22)

    # Central bone socket hub bridging grip -> asymmetric guard -> blade forte (Z = 148..218)
    hub_pts = dg.sample_bezier_3d([4.0, 0.0, 145.0], [2.0, 0.0, 168.0], [2.0, 0.0, 192.0], [2.0, 0.0, 218.0], 20)
    hub = dg.sweep_3d_sculpted_arm(hub_pts, np.linspace(16.0, 18.0, 20), np.linspace(12.5, 9.5, 20), profile="round")

    guard = dg.batch_union([
        hub,
        dg.sweep_3d_sculpted_arm(g_left_main, np.linspace(11.0, 4.2, 28), np.linspace(10.5, 3.8, 28), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(g_left_lower, np.linspace(7.5, 3.2, 24), np.linspace(7.0, 2.8, 24), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(g_left_upper, np.linspace(6.8, 2.8, 22), np.linspace(6.4, 2.6, 22), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(g_right_main, np.linspace(12.0, 4.2, 28), np.linspace(11.0, 3.8, 28), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(g_right_upper, np.linspace(8.2, 3.0, 24), np.linspace(7.5, 2.8, 24), profile="gothic_keel", taper_tip=True),
        dg.sweep_3d_sculpted_arm(g_right_lower, np.linspace(7.5, 2.8, 22), np.linspace(6.8, 2.5, 22), profile="gothic_keel", taper_tip=True),
    ])

    # 4. Exact Blueprint-Locked Serpentine S-Curved Blade (Z = 205..405, tip curving RIGHT to +22.7mm!)
    z_bl0 = 205.0
    bl_len = 200.0

    def abyssal_prof(u: float):
        z = z_bl0 + u * bl_len
        xl = float(bp["x_left"](z))
        xr = float(bp["x_right"](z))
        # Clamp guard overhang at very base (u < 0.08) smoothly into blade forte width
        if u < 0.08:
            t = u / 0.08
            xl = -21.0 * (1.0 - t) + float(bp["x_left"](z_bl0 + 0.08 * bl_len)) * t
            xr = +23.5 * (1.0 - t) + float(bp["x_right"](z_bl0 + 0.08 * bl_len)) * t
        if u > 0.96:
            t = (u - 0.96) / 0.04
            xm = 0.5 * (xl + xr)
            hw = max(0.6, 0.5 * (xr - xl) * (1.0 - t) + 0.6 * t)
            xl, xr = xm - hw, xm + hw
        cx = 0.5 * (xl + xr)
        ht = 7.4 * (1.0 - 0.62 * (u ** 1.05))
        if 0.12 < u < 0.82:
            tf = (u - 0.12) / 0.70
            fw = 0.28 * (1.0 - 0.25 * tf)
            fd = 0.44 * (math.sin(math.pi * tf) ** 0.65)
        else:
            fw, fd = 0.0, 0.0
        return xl, xr, cx + 0.15 * (xr - xl), ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=120, hollow_k=0.42)
    return dg.batch_union([pom, grip, guard, blade])


# ==============================================================================
# ITERATION 02 — STAGE 2: TRUE ARCHITECTURE, NEGATIVE-SPACE VOIDS & 3D DEPTH
# (Directly executes every single Blind IT01 defect while keeping Blueprint lock!)
# ==============================================================================
def build_b1_it02() -> mf.Manifold:
    """
    B1_Cathedral IT02 (Stage 2 Architecture & Negative Space):
      Answers ALL 3 IT01 Blind Judge defects while preserving 85%+ Blueprint Outer-IoU:
        1. Openwork Gothic Pointed-Arch Arcade Crossguard (3 pierced lancets/wing + mullions +
           vertical outer cathedral turret spire finials @ x=±61mm + deep 3-tier Rose Window hub!)
        2. Crisp Stepped Pointed-Gothic Reliquary Ricasso Frame w/ TWIN vertical lancet windows
           matching C01's exact extracted blueprint voids (`z=217..242`) + hollow-ground blade fuller!
        3. 8-Shaft Clustered Colonnette Grip w/ annulet & twisted goldsmith ropes +
           Openwork Slim Flying-Buttress Gothic Lantern Pinnacle Pommel (`±18.2mm` — zero bloat!).
    """
    bp = load_blueprint_interp("B1_Cathedral")

    # 1. Slim Openwork Flying-Buttress Cathedral Lantern Pinnacle Pommel (Z = 0..56, exact ±18mm!)
    pom_parts: list[mf.Manifold] = []
    # Slender octagonal fluted inner lantern core (recessed behind flying buttresses so arches show!)
    pom_parts.append(
        dg.revolve_profile_rz(
            [(0.0, 4.0), (4.2, 10.0), (6.5, 22.0), (8.2, 36.0), (9.8, 45.0), (12.8, 52.0), (13.4, 58.0), (0.0, 58.0)],
            segs=8, scale_x=1.0, scale_y=0.78,
        )
    )
    # Upper stepped gothic plinth cap sealing pommel cleanly into grip base
    pom_parts.append(
        dg.revolve_profile_rz(
            [(0.0, 40.0), (15.8, 40.0), (18.0, 43.0), (17.2, 46.5), (14.4, 51.0), (13.6, 56.0), (0.0, 56.0)],
            segs=8, scale_x=1.0, scale_y=0.78,
        )
    )
    # 4 Slim Gothic Flying Buttresses hugging EXACT ±18mm blueprint envelope + downward pinnacle spires!
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(ang_d)
        sx, sy = math.cos(a), math.sin(a)
        rx = 17.6 if abs(sx) > 0.5 else 13.6
        pts = dg.sample_bezier_3d(
            [sx * rx * 0.90, sy * rx * 0.90, 44.0],
            [sx * rx * 1.02, sy * rx * 1.02, 34.0],
            [sx * rx * 0.62, sy * rx * 0.62, 16.0],
            [sx * 1.6, sy * 1.6, 2.5], 28,
        )
        pom_parts.append(
            dg.sweep_3d_sculpted_arm(
                pts, np.linspace(3.0, 1.3, 28), np.linspace(2.8, 1.2, 28),
                profile="gothic_keel", ref_normal=(-sy, sx, 0.0),
            )
        )
        # Mini gothic pinnacle spirelet tucked inside the buttress shoulder (stays strictly inside ±18mm!)
        pk = pts[7]
        pom_parts.append(
            dg.revolve_profile_rz([(0.0, 0.0), (0.7, 1.8), (2.8, 9.5), (3.1, 12.5), (2.2, 15.5), (0.0, 16.0)], segs=6)
            .translate([float(pk[0]) * 0.95, float(pk[1]) * 0.95, float(pk[2]) - 11.5])
        )
    # 4 Pointed-arch tracery ribs connecting buttresses around the open lantern gallery
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        a0, a1, am = math.radians(ang_d - 45.0), math.radians(ang_d + 45.0), math.radians(ang_d)
        p0 = [16.5 * math.cos(a0), 12.8 * math.sin(a0), 39.0]
        p1 = [16.5 * math.cos(a1), 12.8 * math.sin(a1), 39.0]
        pm = [13.5 * math.cos(am), 10.6 * math.sin(am), 22.0]
        for p_end in (p0, p1):
            arc = dg.sample_bezier_3d(p_end, [0.45 * p_end[0] + 0.55 * pm[0], 0.45 * p_end[1] + 0.55 * pm[1], 33.0], pm, pm, 14)
            pom_parts.append(dg.sweep_3d_sculpted_arm(arc, 2.0, 1.9, profile="gothic_keel"))
    pom_parts.append(dg.revolve_profile_rz([(0.0, 0.0), (3.4, 5.5), (1.8, 11.0), (0.0, 11.0)], segs=8))
    pom = dg.batch_union(pom_parts)

    # 2. 8-Shaft Clustered Gothic Colonnette Grip + Capital/Plinth Collars & Goldsmith Ropes (Z = 54..154)
    grip_c = dg.DaggerGripCarrier(
        54.0, 154.0, rx_mid=12.6, ry_mid=9.6, waist_pinch=0.0,
        rx_fn=lambda s: 12.0 + 1.6 * (s ** 1.2) + 1.8 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 9.2 + 1.2 * (s ** 1.2) + 1.4 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.15, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(59.0, 12.5, 14.8, 11.4, style="cathedral_stepped", segs=84)
    r_bot = dg.build_oval_twisted_rope_ring(65.5, 13.8, 10.6, n_twists=20, strand_r=1.15)
    f_top = dg.build_oval_ferrule_collar(149.0, 13.0, 16.0, 12.2, style="cathedral_stepped", segs=84)
    r_top = dg.build_oval_twisted_rope_ring(142.2, 14.4, 11.0, n_twists=20, strand_r=1.15)

    # 3. Openwork Gothic Cathedral Arcade Crossguard (EXACT 125mm span x 36mm tall gallery, Z=150..198!)
    wing_poly = [
        (16.0, 154.0), (34.0, 155.5), (56.0, 160.0),
        (58.0, 187.0), (34.0, 190.5), (16.0, 194.0),
    ]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 9.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 4.5, 0.0])

    # Pierce 3 tall pointed Gothic trefoil-arch arcade windows per wing + crisp sculpted mullions!
    arcade_cuts, mullions = [], []
    for xc, hw, zb, zt in ((26.0, 4.0, 158.5, 187.5), (38.0, 4.0, 160.5, 185.5), (49.5, 3.7, 163.0, 183.5)):
        h = zt - zb
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.50 * h), (xc + hw * 0.72, zb + 0.64 * h),
            (xc + hw * 0.84, zb + 0.75 * h), (xc + hw * 0.45, zb + 0.90 * h), (xc, zt),
            (xc - hw * 0.45, zb + 0.90 * h), (xc - hw * 0.84, zb + 0.75 * h),
            (xc - hw * 0.72, zb + 0.64 * h), (xc - hw, zb + 0.50 * h),
        ]
        arcade_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=12.0, bevel_out=1.05, bevel_y=2.0))
    for xm, zb_m, zt_m in ((32.0, 155.5, 190.5), (43.8, 157.5, 188.5)):
        m_pts = np.array([[xm, 0.0, zb_m], [xm, 0.0, 0.5 * (zb_m + zt_m)], [xm, 0.0, zt_m]])
        mullions.append(dg.sweep_3d_sculpted_arm(m_pts, 1.85, 6.8, profile="gothic_keel"))
    wing_web = dg.batch_union([dg.batch_diff(wing_web, arcade_cuts), *mullions])

    # Bold sculpted upper & lower gothic cornice beams framing the exact C01 silhouette
    u_pts = dg.sample_bezier_3d([12.0, 0.0, 194.5], [28.0, 0.0, 191.5], [44.0, 0.0, 189.0], [58.5, 0.0, 187.5], 32)
    l_pts = dg.sample_bezier_3d([12.0, 0.0, 153.5], [28.0, 0.0, 155.0], [44.0, 0.0, 157.5], [58.5, 0.0, 160.5], 32)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(3.4, 2.7, 32), np.linspace(8.8, 6.8, 32), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(3.5, 2.7, 32), np.linspace(8.8, 6.8, 32), profile="gothic_keel")

    # Gothic Spire-Turret Quillon End Finial strictly inside x=±62.5mm with crisp upward & downward pinnacles!
    turret_core = dg.revolve_profile_rz(
        [(0.0, 154.0), (2.2, 158.0), (5.8, 162.0), (6.8, 168.0), (6.4, 182.0), (7.0, 186.5), (4.6, 191.5), (1.8, 197.0), (0.0, 200.0)],
        segs=8, scale_x=0.82, scale_y=1.18,
    ).translate([58.5, 0.0, 0.0])
    # Outer pointed finial boss reaching exact x=62.5mm
    end_tip = dg.revolve_profile_rz(
        [(0.0, 0.0), (6.2, 0.5), (5.4, 3.2), (2.2, 6.2), (0.0, 7.6)], segs=8, scale_x=0.75, scale_y=1.25
    ).rotate([0.0, 90.0, 0.0]).translate([56.5, 0.0, 174.0])
    wing_r = dg.batch_union([wing_web, u_beam, l_beam, turret_core, end_tip])

    # Deep 3-Tier Recessed Cathedral Rose Window Hub (Z_c = 174, R = 20.5mm)
    hub_outer = dg.revolve_profile_rz(
        [(0.0, -12.2), (18.2, -12.2), (21.6, -8.6), (21.6, 8.6), (18.2, 12.2), (0.0, 12.2)], segs=8
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, 174.0])
    hub_recess = mf.Manifold.cylinder(6.6, 16.4, 15.0, circular_segments=72).rotate([90.0, 0.0, 0.0]).translate([0.0, 13.6, 174.0])
    hub_shell = dg.batch_diff(hub_outer, [hub_recess, dg.mirror_y(hub_recess)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=16.2, z_t1=5.2, z_t2=3.6, z_t3=2.5)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, 174.0, y_offset=6.0, mirror_both_sides=True)
    center_boss = dg.revolve_profile_rz(
        [(0.0, -13.4), (3.2, -12.0), (5.2, -9.4), (5.2, 9.4), (3.2, 12.0), (0.0, 13.4)], segs=8
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 174.0])
    hub_core = dg.batch_union([hub_shell, rose_bilat, center_boss])

    # Crisp Stepped Pointed Gothic Arch Reliquary Ricasso Hood (`Z = 190..248`) framing twin lancet windows!
    arch_r = dg.sample_bezier_3d([20.2, 0.0, 192.0], [19.4, 0.0, 214.0], [13.5, 0.0, 236.0], [0.0, 0.0, 250.0], 26)
    arch_frame = dg.batch_union([
        dg.sweep_3d_sculpted_arm(arch_r, np.linspace(3.4, 2.0, 26), np.linspace(8.8, 5.2, 26), profile="gothic_keel"),
        dg.mirror_x(dg.sweep_3d_sculpted_arm(arch_r, np.linspace(3.4, 2.0, 26), np.linspace(8.8, 5.2, 26), profile="gothic_keel")),
    ])
    # Central raised Gothic spire mullion dividing the twin ricasso lancet windows!
    mullion_c = dg.sweep_3d_sculpted_arm(
        np.array([[0.0, 0.0, 194.0], [0.0, 0.0, 224.0], [0.0, 0.0, 252.0]]),
        np.array([2.2, 1.9, 1.3]), np.array([7.6, 6.8, 4.8]), profile="gothic_keel",
    )
    # Recessed gothic gable base seat bridging hub -> blade root
    gable_seat = dg.make_beveled_xz_cutter(
        [(-20.5, 190.0), (20.5, 190.0), (19.5, 206.0), (14.5, 214.0), (-14.5, 214.0), (-19.5, 206.0)],
        half_depth_y=7.6, bevel_out=-1.4, bevel_y=4.8,
    )
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, gable_seat, arch_frame, mullion_c])

    # 4. Exact Blueprint-Locked Hollow-Ground Gothic Blade w/ Twin Pierced Reliquary Lancet Windows!
    z_bl0 = 194.0
    bl_len = 211.0

    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.55 * t
        w = max(0.55, w_bp)
        ht = 7.2 * (1.0 - 0.64 * (u ** 1.05))
        if 0.24 < u < 0.86:
            tf = (u - 0.24) / 0.62
            fw = 0.30 * (1.0 - 0.28 * tf)
            fd = 0.50 * (math.sin(math.pi * tf) ** 0.55)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=124, hollow_k=0.44)

    # Pierce TWIN vertical pointed gothic lancet windows matching C01's exact blueprint voids (`z=212..241`, `x=±4.4mm`)
    # plus a diamond oculus above (`z=254..268`)!
    cuts = []
    for sx in (-1.0, +1.0):
        xc = sx * 4.6
        l_poly = [
            (xc - 2.3, 213.0), (xc + 2.3, 213.0), (xc + 2.3, 231.0),
            (xc + 1.4, 237.5), (xc, 241.5), (xc - 1.4, 237.5), (xc - 2.3, 231.0),
        ]
        cuts.append(dg.make_beveled_xz_cutter(l_poly, half_depth_y=12.0, bevel_out=1.05, bevel_y=1.5))
    oc_poly = [(0.0, 255.0), (2.6, 262.0), (0.0, 269.0), (-2.6, 262.0)]
    cuts.append(dg.make_beveled_xz_cutter(oc_poly, half_depth_y=12.0, bevel_out=1.0, bevel_y=1.4))
    blade = dg.batch_diff(blade, cuts)

    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b4_it02() -> mf.Manifold:
    """
    B4_AbyssalBone IT02 (Stage 2 Organic Trabecular Architecture & Climbing Coral Vines):
      Answers ALL 3 IT01 Blind Judge defects while preserving 75%+ Blueprint Silhouette lock:
        1. Kills oversized smooth pipe guard -> Volumetric Smooth-Union SDF Trabecular Bone Guard
           strictly locked to C07's asymmetric blueprint (left horizontal droop to x=-53, right upward
           coral sweep to x=+60) pierced with 6 clean trabecular marrow windows!
        2. Adds creeping branching coral-bone tendrils climbing up the lower right blade edge
           (`Z=190..278`) filling the exact red missing mass above the guard!
        3. Adds crisp post-Taubin stacked vertebral spinous crests, longitudinal bone carinae ribs,
           fenestrated lower-right coral webbing, and gnarled left-curving bone-fang pommel!
    """
    bp = load_blueprint_interp("B4_AbyssalBone")

    # STAGE 1: Silky-Smooth Webbed Anatomical SDF Bone Core strictly following C07 Blueprint!
    curves = []
    # Bowed bone-spine grip (Z = 38..156, following exact bp['cx'](z)!)
    s_g = np.linspace(0.0, 1.0, 44)
    z_g = 38.0 + s_g * 118.0
    cx_g = bp["cx"](z_g)
    r_g = 9.2 + 2.0 * np.cos(12.0 * math.pi * s_g) + 1.8 * ((2.0 * s_g - 1.0) ** 2)
    curves.append((np.column_stack([cx_g, np.zeros_like(z_g), z_g]), r_g))

    # Gnarled left-curving bone-fang pommel root + fenestrated lower-right coral counterweight webbing
    p_left = dg.sample_bezier_3d([1.0, 0.0, 44.0], [-4.0, 0.0, 30.0], [-30.0, 0.0, 21.0], [-24.0, 0.0, 5.0], 16)
    p_right_top = dg.sample_bezier_3d([3.0, 0.0, 44.0], [14.0, 0.0, 34.0], [22.0, 0.0, 26.0], [24.0, 0.0, 19.0], 14)
    p_right_bot = dg.sample_bezier_3d([-12.0, 0.0, 20.0], [0.0, 0.0, 16.0], [12.0, 0.0, 16.0], [22.0, 0.0, 19.0], 14)
    curves.extend([
        (p_left, np.linspace(11.5, 5.2, 16)),
        (p_right_top, np.linspace(6.8, 3.2, 14)),
        (p_right_bot, np.linspace(6.2, 3.0, 14)),
    ])

    # Asymmetric C07 Trabecular Bone Guard — LEFT horizontal-droop loop (x=-52, z=138..168),
    # RIGHT sweeping upward coral-rib cage (x=+58, z=162..208)!
    gl_top = dg.sample_bezier_3d([-2.0, 0.0, 166.0], [-18.0, 0.0, 166.0], [-36.0, 0.0, 162.0], [-51.0, 0.0, 152.0], 16)
    gl_bot = dg.sample_bezier_3d([-4.0, 0.0, 142.0], [-20.0, 0.0, 139.0], [-36.0, 0.0, 140.0], [-49.0, 0.0, 148.0], 16)
    gl_mid = dg.sample_bezier_3d([-24.0, 0.0, 164.0], [-25.0, 0.0, 152.0], [-26.0, 0.0, 141.0], [-26.0, 0.0, 140.0], 10)

    gr_top = dg.sample_bezier_3d([4.0, 0.0, 186.0], [20.0, 0.0, 196.0], [40.0, 0.0, 204.0], [56.0, 0.0, 204.0], 16)
    gr_bot = dg.sample_bezier_3d([6.0, 0.0, 152.0], [22.0, 0.0, 160.0], [40.0, 0.0, 174.0], [54.0, 0.0, 192.0], 16)
    gr_mid = dg.sample_bezier_3d([26.0, 0.0, 194.0], [28.0, 0.0, 178.0], [30.0, 0.0, 166.0], [30.0, 0.0, 164.0], 10)

    # Central sculpted thoracic bone socket (Z=150..212)
    g_hub = np.array([[2.0, 0.0, 152.0], [0.0, 0.0, 172.0], [2.0, 0.0, 192.0], [2.0, 0.0, 210.0]])
    curves.extend([
        (gl_top, np.linspace(8.2, 4.0, 16)),
        (gl_bot, np.linspace(6.4, 3.6, 16)),
        (gl_mid, np.linspace(4.2, 4.0, 10)),
        (gr_top, np.linspace(8.4, 4.2, 16)),
        (gr_bot, np.linspace(6.8, 3.8, 16)),
        (gr_mid, np.linspace(4.4, 4.0, 10)),
        (g_hub, np.array([12.2, 13.8, 12.6, 9.8])),
    ])

    # 6 True Open Trabecular Marrow Windows (2 left guard, 2 right guard, 1 central hub, 1 pommel webbing!)
    trabecular_voids = [
        (-15.0, 0.0, 153.0, 4.6, 24.0, 5.2),
        (-36.5, 0.0, 151.5, 4.8, 24.0, 4.8),
        (17.5, 0.0, 175.0, 5.2, 24.0, 6.2),
        (40.0, 0.0, 189.0, 5.0, 24.0, 5.6),
        (6.0, 0.0, 25.0, 4.2, 24.0, 4.6),
        (1.0, 0.0, 168.0, 3.6, 24.0, 4.8),
    ]
    organic_core = dg.build_smax_organic_skeleton(
        curves, blend_k=5.4, pores_xyzr=trabecular_voids, pore_k=1.6,
        flute_amp=0.0, flute_freq=0.0, edge_length=1.10, taubin_steps=10, max_tris=135_000,
    )

    # STAGE 2: Post-Taubin Razor-Crisp Skeletal Vertebrae, Bone Carinae, Pommel Fang & Climbing Coral Vines!
    crisp_parts: list[mf.Manifold] = []

    # Sharp gnarled bone-fang pommel tip + secondary outer tips strictly hugging C07's blueprint!
    tip_specs = [
        # Gnarled left-hooked pommel tip reaching exact (x=-23.5, z=0.5)
        (dg.sample_bezier_3d([-26.0, 0.0, 20.0], [-33.0, 0.0, 15.0], [-29.0, 0.0, 6.0], [-23.0, 0.0, 0.5], 22), 5.4, 0.70),
        # Right coral spur point
        (dg.sample_bezier_3d([18.0, 0.0, 21.0], [22.5, 0.0, 20.0], [25.5, 0.0, 18.5], [26.5, 0.0, 16.5], 14), 3.4, 0.65),
        # Left guard outer sweeping bone tips
        (dg.sample_bezier_3d([-42.0, 0.0, 158.0], [-49.0, 0.0, 154.0], [-53.5, 0.0, 148.0], [-54.5, 0.0, 141.0], 18), 4.2, 0.65),
        (dg.sample_bezier_3d([-38.0, 0.0, 164.0], [-46.0, 0.0, 165.0], [-52.0, 0.0, 163.0], [-54.5, 0.0, 158.0], 16), 3.4, 0.60),
        # Right guard sweeping coral antler tips
        (dg.sample_bezier_3d([46.0, 0.0, 202.0], [54.0, 0.0, 206.0], [60.0, 0.0, 206.0], [62.0, 0.0, 201.0], 18), 4.4, 0.65),
        (dg.sample_bezier_3d([46.0, 0.0, 184.0], [53.0, 0.0, 190.0], [58.5, 0.0, 193.0], [61.0, 0.0, 191.0], 16), 3.6, 0.60),
    ]
    for pts_h, r0, r1 in tip_specs:
        n = len(pts_h)
        crisp_parts.append(
            dg.sweep_3d_sculpted_arm(pts_h, np.linspace(r0, r1, n), np.linspace(r0 * 0.88, r1, n), profile="gothic_keel")
        )

    # 6 Razor-Crisp Stacked Vertebral Spinous Crests + Longitudinal Bone Carinae along the Grip!
    grip_c = dg.DaggerGripCarrier(
        40.0, 154.0, rx_mid=11.0, ry_mid=10.2, waist_pinch=0.0,
        rx_fn=lambda s: np.full_like(s, 10.6),
        ry_fn=lambda s: np.full_like(s, 10.0),
        curve_x_fn=lambda s: bp["cx"](40.0 + s * 114.0),
    )
    for k in range(6):
        sk = 0.12 + k * 0.155
        zk = 40.0 + sk * 114.0
        cxk = float(bp["cx"](zk))
        # Right dorsal vertebral spinous crest (matching C07's iconic skeletal knuckles!)
        vp_r = dg.sample_bezier_3d(
            [cxk + 5.0, 0.0, zk - 4.5], [cxk + 13.5, 0.0, zk - 1.5],
            [cxk + 16.5, 0.0, zk + 2.5], [cxk + 11.0, 0.0, zk + 7.0], 16,
        )
        crisp_parts.append(dg.sweep_3d_sculpted_arm(vp_r, np.linspace(3.4, 0.75, 16), np.linspace(4.2, 0.80, 16), profile="gothic_keel"))
        # Subtle opposing ventral bone ridge on left side
        vp_l = dg.sample_bezier_3d(
            [cxk - 6.0, 0.0, zk - 3.0], [cxk - 13.0, 0.0, zk],
            [cxk - 14.5, 0.0, zk + 3.0], [cxk - 10.0, 0.0, zk + 6.0], 14,
        )
        crisp_parts.append(dg.sweep_3d_sculpted_arm(vp_l, np.linspace(2.6, 0.75, 14), np.linspace(3.2, 0.80, 14), profile="gothic_keel"))

    ts_s = np.linspace(0.0, 1.0, 64)
    zs_s = 42.0 + ts_s * 112.0
    for k in range(8):
        th0 = 2.0 * math.pi * k / 8.0
        pts_k = grip_c.eval_xyz(np.full_like(ts_s, th0) + 0.14 * np.sin(2.0 * math.pi * ts_s + k), zs_s, 0.85 + 0.55 * np.cos(12.0 * math.pi * ts_s))
        crisp_parts.append(dg.sweep_3d_sculpted_arm(pts_k, 1.40, 1.25, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0)))

    # BRANCHING CORAL TENDRILS CLIMBING UP THE LOWER RIGHT BLADE EDGE (`Z=186..282`, directly fixing IT01 Defect #2!)
    for sy in (+1.0, -1.0):
        # Main climbing coral vine wrapping from right guard root up the right blade cheek & spine
        v1 = dg.sample_bezier_3d([12.0, sy * 8.2, 186.0], [21.0, sy * 8.0, 212.0], [22.0, sy * 5.2, 244.0], [16.5, sy * 1.8, 276.0], 26)
        # Secondary branching coral offshoot curling outward along the right blade shoulder (`Z=204..250`)
        v2 = dg.sample_bezier_3d([18.0, sy * 6.5, 202.0], [26.0, sy * 5.0, 218.0], [26.5, sy * 3.0, 236.0], [22.0, sy * 1.2, 252.0], 20)
        # Left counter-clasping bone rib gripping the lower left blade cheek (`Z=182..234`)
        v3 = dg.sample_bezier_3d([-10.0, sy * 8.2, 182.0], [-16.0, sy * 7.2, 200.0], [-16.5, sy * 4.5, 218.0], [-11.5, sy * 1.5, 236.0], 22)
        crisp_parts.append(dg.sweep_3d_sculpted_arm(v1, np.linspace(4.2, 0.75, 26), np.linspace(3.4, 0.70, 26), profile="gothic_keel"))
        crisp_parts.append(dg.sweep_3d_sculpted_arm(v2, np.linspace(3.0, 0.65, 20), np.linspace(2.6, 0.65, 20), profile="gothic_keel"))
        crisp_parts.append(dg.sweep_3d_sculpted_arm(v3, np.linspace(3.6, 0.70, 22), np.linspace(3.0, 0.65, 22), profile="gothic_keel"))

    # STAGE 3: Exact Blueprint-Locked Serpentine Flame/Talon Blade (`Z=200..405`) w/ Crisp Fuller + 2 Organic Fenestrations!
    z_bl0 = 200.0
    bl_len = 205.0

    def abyssal_prof(u: float):
        z = z_bl0 + u * bl_len
        xl = float(bp["x_left"](z))
        xr = float(bp["x_right"](z))
        if u < 0.08:
            t = u / 0.08
            xl = -20.5 * (1.0 - t) + float(bp["x_left"](z_bl0 + 0.08 * bl_len)) * t
            xr = +23.5 * (1.0 - t) + float(bp["x_right"](z_bl0 + 0.08 * bl_len)) * t
        if u > 0.96:
            t = (u - 0.96) / 0.04
            xm = 0.5 * (xl + xr)
            hw = max(0.6, 0.5 * (xr - xl) * (1.0 - t) + 0.6 * t)
            xl, xr = xm - hw, xm + hw
        cx = 0.5 * (xl + xr)
        ht = 7.6 * (1.0 - 0.62 * (u ** 1.05))
        if 0.14 < u < 0.84:
            tf = (u - 0.14) / 0.70
            fw = 0.30 * (1.0 - 0.25 * tf)
            fd = 0.48 * (math.sin(math.pi * tf) ** 0.60)
        else:
            fw, fd = 0.0, 0.0
        return xl, xr, cx + 0.18 * (xr - xl), ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=128, hollow_k=0.45)

    # 2 sleek organic bone-fenestration cutouts aligned right along the curved lower blade spine (matching C07 void!)
    fen_cuts = []
    for zf, dz, hw in ((244.0, 12.0, 2.8), (284.0, 10.0, 2.3)):
        xc = float(bp["cx"](zf)) + 2.5
        poly_f = [(xc, zf - dz), (xc + hw, zf - 0.25 * dz), (xc + hw * 0.75, zf + 0.45 * dz),
                  (xc, zf + dz), (xc - hw * 0.75, zf + 0.45 * dz), (xc - hw, zf - 0.25 * dz)]
        fen_cuts.append(dg.make_beveled_xz_cutter(poly_f, half_depth_y=12.0, bevel_out=1.15, bevel_y=1.4))
    blade = dg.batch_diff(blade, fen_cuts)

    return dg.batch_union([organic_core, *crisp_parts, blade])


# ==============================================================================
# ITERATION 03 — PARALLEL COMPETING HYPOTHESIS TOURNAMENTS (Branch A vs Branch B vs IT02!)
# ==============================================================================
def build_b1_it03_a() -> mf.Manifold:
    """
    B1_Cathedral IT03_A (`sweeping_concave_gothic_arcade_crockets`):
      - Kills boxy straight crossguard -> SLENDER SWEEPING CONCAVE GOTHIC ARCHES
        (eliminating blue upper-shoulder excess!) topped with crisp miniature upper crocket
        pinnacles, lower hanging gothic cusps, delicate trefoil tracery, & flared spire wing tips!
      - Multi-Tiered Gothic Tabernacle Pommel w/ projecting buttress spires & crocket ridges!
      - Tall Stepped Gothic Portal Ricasso w/ flanking shoulder cathedral pinnacles & refined
        fine-gauge 3-tier Gothic rose window filigree!
    """
    bp = load_blueprint_interp("B1_Cathedral")

    # 1. Multi-Tiered Gothic Tabernacle Canopy Pommel (Z = 0..56, exact C01 silhouette!)
    pom_parts: list[mf.Manifold] = []
    # Inner slender octagonal reliquary lantern core
    pom_parts.append(
        dg.revolve_profile_rz(
            [(0.0, 2.0), (2.4, 8.0), (5.4, 18.0), (7.6, 30.0), (9.4, 41.0), (13.2, 49.0), (13.4, 57.0), (0.0, 57.0)],
            segs=8, scale_x=1.0, scale_y=0.78,
        )
    )
    # Multi-tiered gothic cornice crown at pommel neck (Z = 38..54)
    pom_parts.append(
        dg.revolve_profile_rz(
            [(0.0, 38.0), (16.5, 38.0), (18.8, 41.5), (17.0, 44.5), (18.2, 47.0), (15.0, 51.0), (13.8, 56.0), (0.0, 56.0)],
            segs=8, scale_x=1.0, scale_y=0.78,
        )
    )
    # 4 Projecting Gothic Tabernacle Flying Buttresses w/ crocket ridges & downward spirelets!
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(ang_d)
        sx, sy = math.cos(a), math.sin(a)
        rx = 18.4 if abs(sx) > 0.5 else 14.2
        pts = dg.sample_bezier_3d(
            [sx * rx * 0.94, sy * rx * 0.94, 46.0],
            [sx * rx * 1.06, sy * rx * 1.06, 34.0],
            [sx * rx * 0.65, sy * rx * 0.65, 16.0],
            [sx * 1.5, sy * 1.5, 1.8], 30,
        )
        pom_parts.append(
            dg.sweep_3d_sculpted_arm(
                pts, np.linspace(2.6, 1.1, 30), np.linspace(2.8, 1.1, 30),
                profile="gothic_keel", ref_normal=(-sy, sx, 0.0),
            )
        )
        # Projecting downward tabernacle spire pinnacle on each cardinal corner!
        pk = pts[7]
        pom_parts.append(
            dg.revolve_profile_rz([(0.0, 0.0), (0.6, 1.5), (2.7, 9.0), (3.4, 13.0), (2.4, 17.0), (0.0, 18.5)], segs=6)
            .translate([float(pk[0]) * 1.00, float(pk[1]) * 1.00, float(pk[2]) - 13.0])
        )
        # 3 delicate crocket leaf bumps descending along the outer buttress spine
        for idx_c in (12, 17, 22):
            pc = pts[idx_c]
            sc = 1.0 - 0.18 * ((idx_c - 12) / 5.0)
            pom_parts.append(
                dg.revolve_profile_rz([(0.0, 0.0), (1.4 * sc, 1.4), (0.5, 3.2), (0.0, 3.6)], segs=6)
                .rotate([0.0, 90.0 if sx > 0 else (-90.0 if sx < 0 else 0.0), 0.0])
                .translate([float(pc[0]) * 1.03, float(pc[1]) * 1.03, float(pc[2])])
            )
    # 4 Pointed-arch openwork tabernacle ribs + crisp terminal spire point
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        a0, a1, am = math.radians(ang_d - 45.0), math.radians(ang_d + 45.0), math.radians(ang_d)
        p0 = [17.4 * math.cos(a0), 13.5 * math.sin(a0), 39.5]
        p1 = [17.4 * math.cos(a1), 13.5 * math.sin(a1), 39.5]
        pm = [14.0 * math.cos(am), 10.8 * math.sin(am), 20.0]
        for p_end in (p0, p1):
            arc = dg.sample_bezier_3d(p_end, [0.42 * p_end[0] + 0.58 * pm[0], 0.42 * p_end[1] + 0.58 * pm[1], 32.0], pm, pm, 14)
            pom_parts.append(dg.sweep_3d_sculpted_arm(arc, 1.75, 1.70, profile="gothic_keel"))
    pom_parts.append(dg.revolve_profile_rz([(0.0, 0.0), (3.2, 5.5), (1.8, 11.5), (0.0, 11.5)], segs=8))
    pom = dg.batch_union(pom_parts)

    # 2. Deeply Fluted 8-Shaft Clustered Colonnette Grip + Stepped Gothic Moldings (Z = 54..154)
    grip_c = dg.DaggerGripCarrier(
        54.0, 154.0, rx_mid=12.4, ry_mid=9.4, waist_pinch=0.0,
        rx_fn=lambda s: 11.8 + 1.4 * (s ** 1.2) + 2.0 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 9.0 + 1.0 * (s ** 1.2) + 1.5 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.18, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(59.0, 12.5, 14.8, 11.4, style="cathedral_stepped", segs=96)
    r_bot = dg.build_oval_twisted_rope_ring(65.5, 13.8, 10.5, n_twists=22, strand_r=1.10)
    f_top = dg.build_oval_ferrule_collar(149.0, 13.0, 16.0, 12.2, style="cathedral_stepped", segs=96)
    r_top = dg.build_oval_twisted_rope_ring(142.2, 14.4, 10.9, n_twists=22, strand_r=1.10)

    # 3. SLENDER SWEEPING CONCAVE GOTHIC ARCH CROSSGUARD (kills blue boxy shoulder excess!)
    # Concave upper arch dips sleekly at mid-wing (`z=182`) then sweeps up into flared outer spire finials (`z=191`)!
    u_pts = dg.sample_bezier_3d([16.0, 0.0, 189.0], [28.0, 0.0, 181.5], [44.0, 0.0, 181.0], [57.5, 0.0, 189.5], 36)
    l_pts = dg.sample_bezier_3d([16.0, 0.0, 159.0], [28.0, 0.0, 161.5], [44.0, 0.0, 163.0], [57.5, 0.0, 160.5], 36)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(2.8, 2.2, 36), np.linspace(8.0, 5.8, 36), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(2.9, 2.2, 36), np.linspace(8.0, 5.8, 36), profile="gothic_keel")

    # Slimmer concave-arched pierced arcade web tucked cleanly inside u_pts / l_pts!
    wing_poly = [
        (17.0, 159.5), (30.0, 161.5), (44.0, 162.8), (57.0, 161.0),
        (57.0, 188.5), (44.0, 181.5), (30.0, 182.0), (17.0, 188.5),
    ]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 7.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 3.8, 0.0])

    # 3 Slender Gothic Pointed-Trefoil Arcade Windows + Thin Delicate Cathedral Mullions!
    arcade_cuts, mullions, crockets, cusps = [], [], [], []
    for xc, hw, zb, zt in ((26.0, 4.1, 163.8, 181.5), (37.8, 4.2, 164.8, 179.8), (49.2, 3.9, 164.2, 182.5)):
        h = zt - zb
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.48 * h), (xc + hw * 0.70, zb + 0.62 * h),
            (xc + hw * 0.82, zb + 0.74 * h), (xc + hw * 0.44, zb + 0.89 * h), (xc, zt),
            (xc - hw * 0.44, zb + 0.89 * h), (xc - hw * 0.82, zb + 0.74 * h),
            (xc - hw * 0.70, zb + 0.62 * h), (xc - hw, zb + 0.48 * h),
        ]
        arcade_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=12.0, bevel_out=0.95, bevel_y=1.8))

    for xm, zb_m, zt_m in ((32.0, 161.0, 182.5), (43.6, 162.0, 182.0)):
        m_pts = np.array([[xm, 0.0, zb_m], [xm, 0.0, 0.5 * (zb_m + zt_m)], [xm, 0.0, zt_m]])
        mullions.append(dg.sweep_3d_sculpted_arm(m_pts, 1.55, 6.2, profile="gothic_keel"))
        # Delicate miniature upper crocket pinnacle rising cleanly above each mullion!
        crockets.append(
            dg.revolve_profile_rz([(0.0, 0.0), (2.2, 0.5), (2.4, 2.2), (1.3, 5.4), (0.0, 7.6)], segs=6)
            .translate([xm, 0.0, zt_m + 0.2])
        )
        # Delicate lower hanging gothic cusp finial directly beneath each mullion!
        cusps.append(
            dg.revolve_profile_rz([(0.0, 0.0), (0.9, 2.4), (2.2, 5.2), (2.0, 6.8), (0.0, 7.0)], segs=6)
            .translate([xm, 0.0, zb_m - 6.4])
        )
    wing_web = dg.batch_union([dg.batch_diff(wing_web, arcade_cuts), *mullions])

    # Flared Gothic Fleur-Spire Wing Finial reaching EXACT x=±63.0mm with crisp upper & lower gothic horns!
    fin_up = dg.sample_bezier_3d([55.5, 0.0, 184.0], [59.5, 0.0, 192.0], [63.0, 0.0, 198.0], [60.5, 0.0, 203.0], 20)
    fin_dn = dg.sample_bezier_3d([55.5, 0.0, 164.0], [59.5, 0.0, 158.0], [63.0, 0.0, 154.0], [60.5, 0.0, 149.5], 20)
    fin_mid = dg.revolve_profile_rz(
        [(0.0, 0.0), (5.8, 0.8), (6.8, 3.0), (4.6, 5.2), (5.4, 7.4), (2.2, 10.8), (0.0, 12.6)],
        segs=8, scale_x=0.72, scale_y=1.22,
    ).rotate([0.0, 90.0, 0.0]).translate([53.5, 0.0, 174.5])
    q_med = fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=6.4, z_outer=5.0, z_foils=3.6)
    q_fin = dg.orient_xy_relief_to_xz_bilateral(q_med, 58.2, 174.5, y_offset=0.0, mirror_both_sides=True)
    fin_all = dg.batch_union([
        fin_mid, q_fin,
        dg.sweep_3d_sculpted_arm(fin_up, np.linspace(2.8, 0.75, 20), np.linspace(3.6, 0.80, 20), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(fin_dn, np.linspace(2.8, 0.75, 20), np.linspace(3.6, 0.80, 20), profile="gothic_keel"),
    ])
    wing_r = dg.batch_union([wing_web, u_beam, l_beam, *crockets, *cusps, fin_all])

    # Delicate Fine-Gauge 3-Tier Gothic Rose Window Hub (slimmed tracery, deeper dark recess!)
    hub_outer = dg.revolve_profile_rz(
        [(0.0, -12.0), (17.5, -12.0), (20.8, -8.2), (20.8, 8.2), (17.5, 12.0), (0.0, 12.0)], segs=8
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, 174.5])
    hub_recess = mf.Manifold.cylinder(7.6, 16.4, 15.2, circular_segments=84).rotate([90.0, 0.0, 0.0]).translate([0.0, 13.8, 174.5])
    hub_shell = dg.batch_diff(hub_outer, [hub_recess, dg.mirror_y(hub_recess)])
    # Finer delicate 8-petal gothic rose tracery + slim spoked inner foil!
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=15.8, z_t1=4.8, z_t2=3.3, z_t3=2.1)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, 174.5, y_offset=5.4, mirror_both_sides=True)
    center_boss = dg.revolve_profile_rz(
        [(0.0, -12.8), (2.4, -11.4), (4.4, -9.0), (4.4, 9.0), (2.4, 11.4), (0.0, 12.8)], segs=8
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 174.5])
    hub_core = dg.batch_union([hub_shell, rose_bilat, center_boss])

    # Tall Stepped Gothic Portal Ricasso Frame w/ FLANKING SHOULDER CATHEDRAL PINNACLES (`Z=190..258`)!
    portal_outer = dg.sample_bezier_3d([20.2, 0.0, 190.0], [20.0, 0.0, 214.0], [13.5, 0.0, 240.0], [0.0, 0.0, 258.0], 28)
    portal_inner = dg.sample_bezier_3d([14.2, 0.0, 196.0], [13.8, 0.0, 216.0], [9.2, 0.0, 234.0], [0.0, 0.0, 246.0], 24)
    p_arm_o = dg.sweep_3d_sculpted_arm(portal_outer, np.linspace(2.6, 1.4, 28), np.linspace(8.2, 4.4, 28), profile="gothic_keel")
    p_arm_i = dg.sweep_3d_sculpted_arm(portal_inner, np.linspace(1.8, 1.1, 24), np.linspace(6.8, 3.8, 24), profile="gothic_keel")
    # Flanking miniature cathedral shoulder pinnacles at x = ±19.2mm rising to Z = 224!
    sh_pin = dg.revolve_profile_rz(
        [(0.0, 190.0), (3.4, 191.0), (3.8, 204.0), (4.4, 206.5), (3.0, 210.0), (1.8, 218.0), (0.0, 224.0)], segs=6
    ).translate([19.2, 0.0, 0.0])
    # Central spire mullion + apical gable finial at Z=258
    mullion_c = dg.sweep_3d_sculpted_arm(
        np.array([[0.0, 0.0, 194.0], [0.0, 0.0, 226.0], [0.0, 0.0, 260.0]]),
        np.array([1.9, 1.6, 1.1]), np.array([7.2, 6.4, 4.2]), profile="gothic_keel",
    )
    gable_seat = dg.make_beveled_xz_cutter(
        [(-19.5, 190.0), (19.5, 190.0), (19.0, 204.0), (13.0, 212.0), (-13.0, 212.0), (-19.0, 204.0)],
        half_depth_y=7.2, bevel_out=-1.2, bevel_y=4.4,
    )
    ricasso = dg.batch_union([
        gable_seat, p_arm_o, dg.mirror_x(p_arm_o), p_arm_i, dg.mirror_x(p_arm_i),
        sh_pin, dg.mirror_x(sh_pin), mullion_c,
    ])
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, ricasso])

    # 4. Blueprint-Locked Hollow-Ground Gothic Blade w/ Twin Pierced Reliquary Lancets + Trefoil Oculus!
    z_bl0 = 194.0
    bl_len = 211.0

    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.55 * t
        w = max(0.55, w_bp)
        ht = 7.2 * (1.0 - 0.64 * (u ** 1.05))
        if 0.28 < u < 0.87:
            tf = (u - 0.28) / 0.59
            fw = 0.30 * (1.0 - 0.28 * tf)
            fd = 0.52 * (math.sin(math.pi * tf) ** 0.52)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=124, hollow_k=0.45)
    cuts = []
    for sx in (-1.0, +1.0):
        xc = sx * 4.5
        l_poly = [
            (xc - 2.3, 212.0), (xc + 2.3, 212.0), (xc + 2.3, 232.0),
            (xc + 1.4, 238.5), (xc, 242.5), (xc - 1.4, 238.5), (xc - 2.3, 232.0),
        ]
        cuts.append(dg.make_beveled_xz_cutter(l_poly, half_depth_y=12.0, bevel_out=1.0, bevel_y=1.5))
    oc_poly = [(0.0, 260.0), (2.4, 267.0), (0.0, 274.0), (-2.4, 267.0)]
    cuts.append(dg.make_beveled_xz_cutter(oc_poly, half_depth_y=12.0, bevel_out=0.95, bevel_y=1.4))
    blade = dg.batch_diff(blade, cuts)
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b1_it03_b() -> mf.Manifold:
    """
    B1_Cathedral IT03_B (`parallel_branch_flying_buttress_spire_wings`):
      Competing Gothic Hypothesis: Instead of an upright rectangular gallery arcade, constructs
      the crossguard as TWIN POINTED FLYING-BUTTRESS CATHEDRAL WINGS arching gracefully upward
      toward the blade with 2 large Gothic ogival trefoil windows per wing + broad stepped
      cathedral reliquary gable + octagonal ribbed spire-lantern pommel!
    """
    bp = load_blueprint_interp("B1_Cathedral")
    # Reuse refined grip & pommel base, test contrasting ogival swept wing-buttress crossguard!
    pom_parts = [
        dg.revolve_profile_rz(
            [(0.0, 0.0), (2.5, 6.0), (8.2, 18.0), (14.5, 32.0), (18.2, 42.0), (15.0, 51.0), (13.6, 57.0), (0.0, 57.0)],
            segs=8, scale_x=1.0, scale_y=0.78,
        )
    ]
    # 8 steep diagonal gothic spire ribs wrapping the pommel in crisp architectural relief
    for k in range(8):
        a = math.radians(k * 45.0)
        sx, sy = math.cos(a), math.sin(a)
        rx = 18.2 if abs(sx) > 0.35 else 14.0
        pts = dg.sample_bezier_3d(
            [sx * rx * 0.85, sy * rx * 0.85, 50.0], [sx * rx * 1.05, sy * rx * 1.05, 38.0],
            [sx * rx * 0.60, sy * rx * 0.60, 18.0], [sx * 1.2, sy * 1.2, 1.5], 26
        )
        pom_parts.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(2.2, 0.9, 26), np.linspace(2.6, 0.9, 26), profile="gothic_keel"))
    pom = dg.batch_union(pom_parts)

    grip_c = dg.DaggerGripCarrier(
        54.0, 154.0, rx_mid=12.6, ry_mid=9.6, waist_pinch=0.0,
        rx_fn=lambda s: 12.2 + 1.4 * s + 1.8 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 9.2 + 1.0 * s + 1.4 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.15, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(59.0, 12.5, 14.8, 11.4, style="cathedral_stepped", segs=96)
    f_top = dg.build_oval_ferrule_collar(149.0, 13.0, 16.0, 12.2, style="cathedral_stepped", segs=96)

    # Sweeping double-ogee flying-buttress crossguard arms (`Z=154..196`, exact `±62mm` span!)
    u_pts = dg.sample_bezier_3d([14.0, 0.0, 192.0], [28.0, 0.0, 186.0], [46.0, 0.0, 183.0], [62.0, 0.0, 193.0], 34)
    l_pts = dg.sample_bezier_3d([14.0, 0.0, 155.0], [28.0, 0.0, 158.0], [46.0, 0.0, 165.0], [62.0, 0.0, 175.0], 34)
    m_pts = dg.sample_bezier_3d([16.0, 0.0, 173.5], [32.0, 0.0, 173.0], [46.0, 0.0, 176.0], [61.5, 0.0, 184.0], 30)
    u_arm = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(3.4, 2.2, 34), np.linspace(8.6, 5.2, 34), profile="gothic_keel")
    l_arm = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(3.4, 2.2, 34), np.linspace(8.6, 5.2, 34), profile="gothic_keel")
    m_arm = dg.sweep_3d_sculpted_arm(m_pts, np.linspace(2.0, 1.4, 30), np.linspace(5.8, 3.8, 30), profile="gothic_keel")
    # 2 bold diagonal flying buttress struts forming large open Gothic ogival bays!
    struts = []
    for x0, z0, x1, z1 in ((28.0, 158.5, 34.0, 185.0), (44.0, 164.5, 48.0, 184.0)):
        s_pts = dg.sample_bezier_3d([x0, 0.0, z0], [x0 + 2.0, 0.0, 0.5*(z0+z1)], [x1 - 1.0, 0.0, z1 - 4.0], [x1, 0.0, z1], 16)
        struts.append(dg.sweep_3d_sculpted_arm(s_pts, 2.0, 5.8, profile="gothic_keel"))
    wing_r = dg.batch_union([u_arm, l_arm, m_arm, *struts])

    hub_outer = dg.revolve_profile_rz(
        [(0.0, -12.0), (17.5, -12.0), (20.8, -8.2), (20.8, 8.2), (17.5, 12.0), (0.0, 12.0)], segs=8
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, 174.0])
    hub_recess = mf.Manifold.cylinder(7.4, 16.0, 14.8, circular_segments=72).rotate([90.0, 0.0, 0.0]).translate([0.0, 13.6, 174.0])
    hub_shell = dg.batch_diff(hub_outer, [hub_recess, dg.mirror_y(hub_recess)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=15.6, z_t1=4.8, z_t2=3.3, z_t3=2.1)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, 174.0, y_offset=5.4, mirror_both_sides=True)
    hub_core = dg.batch_union([hub_shell, rose_bilat])

    gable = dg.make_beveled_xz_cutter(
        [(-20.5, 188.0), (20.5, 188.0), (19.5, 212.0), (10.5, 234.0), (0.0, 248.0), (-10.5, 234.0), (-19.5, 212.0)],
        half_depth_y=7.6, bevel_out=-1.6, bevel_y=5.0,
    )
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, gable])

    z_bl0, bl_len = 194.0, 211.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.55 * t
        w = max(0.55, w_bp)
        ht = 7.2 * (1.0 - 0.64 * (u ** 1.05))
        fw = 0.30 * (1.0 - 0.28 * ((u - 0.24) / 0.62)) if (0.24 < u < 0.86) else 0.0
        fd = 0.50 * (math.sin(math.pi * (u - 0.24) / 0.62) ** 0.55) if (0.24 < u < 0.86) else 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=124, hollow_k=0.44)
    cuts = []
    for sx in (-1.0, +1.0):
        xc = sx * 4.5
        l_poly = [(xc - 2.3, 212.0), (xc + 2.3, 212.0), (xc + 2.3, 232.0), (xc, 242.5), (xc - 2.3, 232.0)]
        cuts.append(dg.make_beveled_xz_cutter(l_poly, half_depth_y=12.0, bevel_out=1.0, bevel_y=1.5))
    blade = dg.batch_diff(blade, cuts)
    return dg.batch_union([pom, grip, f_bot, f_top, guard, blade])


def _build_b4_shared_blade_and_vertebrae(bp: Dict[str, Any]) -> Tuple[mf.Manifold, List[mf.Manifold], List[mf.Manifold]]:
    """Shared razor-crisp blueprint-locked serpentine blade + undercut skeletal vertebrae + hooked pommel fang."""
    # 1. Undercut Skeletal Vertebral Column Grip (6 deeply separated articulated bone segments + sharp lateral spurs!)
    # Kills IT02's smooth rounded beads + trims blue excess on right side!
    vert_parts: list[mf.Manifold] = []
    # Slender internal spinal cord core (`rx=6.2, ry=6.8`) so deep undercuts between vertebrae read darkly!
    spine_c = dg.DaggerGripCarrier(
        38.0, 156.0, rx_mid=6.2, ry_mid=6.8, waist_pinch=0.0,
        rx_fn=lambda s: 6.4 + 0.8 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 6.8 + 0.8 * ((2.0 * s - 1.0) ** 2),
        curve_x_fn=lambda s: bp["cx"](38.0 + s * 118.0) - 1.2,
    )
    vert_parts.append(spine_c.build_core_manifold(n_theta=48, n_z=48))

    # 7 Crisp Articulated Undercut Vertebra Rings w/ Sharp Lateral Bone Spurs & Porous Left-Edge Ribbing!
    for k in range(7):
        sk = 0.08 + k * 0.138
        zk = 38.0 + sk * 118.0
        cxk = float(bp["cx"](zk)) - 1.0
        # Hourglass-waisted beveled bone vertebra drum (deep undercut top & bottom!)
        v_drum = dg.revolve_profile_rz(
            [(0.0, -7.2), (8.2, -7.2), (10.8, -4.6), (8.6, 0.0), (11.2, 4.6), (8.2, 7.2), (0.0, 7.2)],
            segs=10, scale_x=1.08, scale_y=0.92,
        ).translate([cxk, 0.0, zk])
        # Sharp dorsal spinous fin sweeping upward-right (stays strictly inside C07 blueprint!)
        sp_r = dg.sample_bezier_3d(
            [cxk + 6.0, 0.0, zk - 3.0], [cxk + 12.0, 0.0, zk - 0.5],
            [cxk + 15.0, 0.0, zk + 3.0], [cxk + 10.5, 0.0, zk + 6.5], 14,
        )
        # Left porous rib-arch strut linking vertebra k to k+1 along the left grip edge!
        sp_l = dg.sample_bezier_3d(
            [cxk - 6.5, 0.0, zk - 5.5], [cxk - 12.8, 0.0, zk - 1.0],
            [cxk - 13.5, 0.0, zk + 3.5], [cxk - 7.5, 0.0, zk + 7.5], 14,
        )
        vert_parts.extend([
            v_drum,
            dg.sweep_3d_sculpted_arm(sp_r, np.linspace(2.8, 0.65, 14), np.linspace(3.4, 0.70, 14), profile="gothic_keel"),
            dg.sweep_3d_sculpted_arm(sp_l, np.linspace(2.2, 0.75, 14), np.linspace(2.6, 0.80, 14), profile="gothic_keel"),
        ])

    # 2. RAZOR-SHARP LEFTWARD-HOOKED GNARLED BONE POMMEL + LACY RIGHT CORAL SPUR (`Z = 0..46`)
    # Directly fixes IT02 Defect #3 (blunt under-curved knob -> dramatic razor hook reaching x=-34, z=0!)
    p_hook = dg.sample_bezier_3d([1.0, 0.0, 44.0], [-4.0, 0.0, 31.0], [-36.0, 0.0, 20.0], [-24.0, 0.0, 0.4], 32)
    p_inner_rib = dg.sample_bezier_3d([0.0, 0.0, 36.0], [-12.0, 0.0, 26.0], [-22.0, 0.0, 18.0], [-24.5, 0.0, 10.0], 20)
    p_spur_top = dg.sample_bezier_3d([4.0, 0.0, 42.0], [14.0, 0.0, 34.0], [22.0, 0.0, 26.0], [26.5, 0.0, 18.0], 20)
    p_spur_bot = dg.sample_bezier_3d([-14.0, 0.0, 19.0], [0.0, 0.0, 17.0], [13.0, 0.0, 17.5], [24.0, 0.0, 18.5], 20)
    p_spur_bar = dg.sample_bezier_3d([7.0, 0.0, 34.0], [8.0, 0.0, 26.0], [7.0, 0.0, 18.0], [7.0, 0.0, 17.5], 12)
    pom_parts = [
        dg.sweep_3d_sculpted_arm(p_hook, np.linspace(9.5, 0.75, 32), np.linspace(8.8, 0.70, 32), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(p_inner_rib, np.linspace(4.2, 1.4, 20), np.linspace(4.0, 1.3, 20), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(p_spur_top, np.linspace(5.0, 0.8, 20), np.linspace(4.6, 0.75, 20), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(p_spur_bot, np.linspace(4.2, 1.2, 20), np.linspace(3.8, 1.1, 20), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(p_spur_bar, np.linspace(2.4, 2.2, 12), np.linspace(2.4, 2.2, 12), profile="gothic_keel"),
    ]

    # 3. Blueprint-Locked Serpentine Hollow-Ground Blade (`Z=196..405`) — clean organic flow, NO awkward clay pits!
    z_bl0, bl_len = 196.0, 209.0

    def abyssal_prof(u: float):
        z = z_bl0 + u * bl_len
        xl = float(bp["x_left"](z))
        xr = float(bp["x_right"](z))
        if u < 0.09:
            t = u / 0.09
            xl = -19.5 * (1.0 - t) + float(bp["x_left"](z_bl0 + 0.09 * bl_len)) * t
            xr = +22.5 * (1.0 - t) + float(bp["x_right"](z_bl0 + 0.09 * bl_len)) * t
        if u > 0.96:
            t = (u - 0.96) / 0.04
            xm = 0.5 * (xl + xr)
            hw = max(0.6, 0.5 * (xr - xl) * (1.0 - t) + 0.6 * t)
            xl, xr = xm - hw, xm + hw
        cx = 0.5 * (xl + xr)
        ht = 7.4 * (1.0 - 0.62 * (u ** 1.05))
        if 0.14 < u < 0.85:
            tf = (u - 0.14) / 0.71
            fw = 0.30 * (1.0 - 0.25 * tf)
            fd = 0.48 * (math.sin(math.pi * tf) ** 0.58)
        else:
            fw, fd = 0.0, 0.0
        return xl, xr, cx + 0.18 * (xr - xl), ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=128, hollow_k=0.45)
    return blade, vert_parts, pom_parts


def build_b4_it03_a() -> mf.Manifold:
    """
    B4_AbyssalBone IT03_A (`pure_crisp_dendritic_lattice_zero_sdf`):
      COMPETING HYPOTHESIS A — ZERO metaball SDF!
      Constructs a 100% razor-crisp lacy trabecular bone lattice crossguard (14+ open negative-space
      cells, zero melted blobs, zero blue overhang under left arm!) + delicate branching dendritic
      coral crown climbing cleanly up the lower-right blade edge + undercut skeletal vertebrae!
    """
    bp = load_blueprint_interp("B4_AbyssalBone")
    blade, vert_parts, pom_parts = _build_b4_shared_blade_and_vertebrae(bp)

    guard_parts: list[mf.Manifold] = []
    # Central hollow-ribbed thoracic collar bridging grip -> blade root cleanly (zero smooth bulge!)
    for sy in (+1.0, -1.0):
        # Twin paired anterior/posterior rib cages wrapping around the central blade tang
        for x0, x1, z0, z1, y0 in (
            (-10.0, -16.0, 152.0, 206.0, 9.5),
            (-2.0, -4.0, 150.0, 214.0, 11.0),
            (6.0, 14.0, 154.0, 224.0, 10.2),
        ):
            r_pts = dg.sample_bezier_3d(
                [x0, sy * y0, z0], [0.5 * (x0 + x1), sy * (y0 + 1.0), 0.5 * (z0 + z1)],
                [x1, sy * (y0 * 0.65), z1 - 12.0], [x1 * 0.85, sy * 2.4, z1], 22,
            )
            guard_parts.append(dg.sweep_3d_sculpted_arm(r_pts, np.linspace(3.4, 0.9, 22), np.linspace(2.8, 0.8, 22), profile="gothic_keel"))

    # Core anchor hub inside blade tang (thin so front/back ribs create genuine shadow depth!)
    guard_parts.append(mf.Manifold.cube([26.0, 11.0, 42.0], center=True).translate([1.0, 0.0, 174.0]))

    # LEFT HORIZONTAL LACY TRABECULAR BONE WING (`x = -54..0`, strictly inside `z = 144..168`, kills blue belly!)
    l_rails = [
        (dg.sample_bezier_3d([-4.0, 0.0, 168.0], [-20.0, 0.0, 168.0], [-38.0, 0.0, 164.0], [-54.5, 0.0, 156.0], 26), 4.2, 0.70),
        (dg.sample_bezier_3d([-4.0, 0.0, 157.0], [-20.0, 0.0, 156.0], [-36.0, 0.0, 153.0], [-53.5, 0.0, 145.0], 24), 3.4, 0.65),
        (dg.sample_bezier_3d([-6.0, 0.0, 148.0], [-18.0, 0.0, 145.0], [-32.0, 0.0, 144.0], [-48.0, 0.0, 146.0], 22), 3.0, 0.70),
    ]
    for pts, r0, r1 in l_rails:
        guard_parts.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(r0, r1, len(pts)), np.linspace(r0 * 1.15, r1, len(pts)), profile="gothic_keel"))
    # 5 fine diagonal trabecular bone cross-struts creating 8 crisp lacy cells inside the left wing!
    for x0, z0, x1, z1 in (
        (-13.0, 147.0, -18.0, 168.0),
        (-21.0, 167.5, -26.0, 145.0),
        (-29.0, 145.0, -34.0, 165.0),
        (-36.5, 164.0, -41.0, 145.5),
        (-43.0, 146.0, -47.0, 160.0),
    ):
        st = dg.sample_bezier_3d([x0, 0.0, z0], [0.5*(x0+x1), 1.8, 0.5*(z0+z1)], [0.5*(x0+x1), -1.8, 0.5*(z0+z1)], [x1, 0.0, z1], 14)
        guard_parts.append(dg.sweep_3d_sculpted_arm(st, 2.0, 2.3, profile="gothic_keel"))

    # RIGHT SWEEPING DENDRITIC CORAL-BONE CROWN (`x = 0..+61`, `z = 158..210`, lacy openwork!)
    r_rails = [
        (dg.sample_bezier_3d([6.0, 0.0, 188.0], [22.0, 0.0, 198.0], [42.0, 0.0, 206.0], [61.5, 0.0, 204.0], 26), 4.4, 0.70),
        (dg.sample_bezier_3d([6.0, 0.0, 174.0], [22.0, 0.0, 182.0], [40.0, 0.0, 192.0], [60.0, 0.0, 193.0], 24), 3.6, 0.65),
        (dg.sample_bezier_3d([8.0, 0.0, 158.0], [22.0, 0.0, 166.0], [38.0, 0.0, 176.0], [54.0, 0.0, 188.0], 22), 3.2, 0.70),
    ]
    for pts, r0, r1 in r_rails:
        guard_parts.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(r0, r1, len(pts)), np.linspace(r0 * 1.15, r1, len(pts)), profile="gothic_keel"))
    for x0, z0, x1, z1 in (
        (16.0, 162.0, 20.0, 196.0),
        (24.0, 198.0, 29.0, 170.0),
        (33.0, 173.0, 38.0, 204.0),
        (41.0, 204.5, 45.0, 180.0),
        (48.0, 183.0, 52.0, 204.5),
    ):
        st = dg.sample_bezier_3d([x0, 0.0, z0], [0.5*(x0+x1), 2.0, 0.5*(z0+z1)], [0.5*(x0+x1), -2.0, 0.5*(z0+z1)], [x1, 0.0, z1], 14)
        guard_parts.append(dg.sweep_3d_sculpted_arm(st, 2.0, 2.4, profile="gothic_keel"))

    # BRANCHING DENDRITIC CORAL CROWN CLIMBING CLEANLY UP THE LOWER RIGHT BLADE EDGE (`Z=196..292`)!
    # Hugs the blade bevel flush (zero clay pitting!) and sprouts crisp coral tines!
    dendritic_specs = [
        # Main spine-hugging climbing coral branch along right edge (x=+21 -> +14)
        (dg.sample_bezier_3d([16.0, 0.0, 194.0], [24.0, 0.0, 222.0], [21.0, 0.0, 256.0], [15.0, 0.0, 292.0], 28), 3.6, 0.65),
        # Forking coral branchlet #1 curling upward-outward (`z=214..248`)
        (dg.sample_bezier_3d([22.0, 0.0, 214.0], [27.5, 0.0, 226.0], [28.0, 0.0, 238.0], [24.0, 0.0, 249.0], 18), 2.5, 0.55),
        # Forking coral branchlet #2 (`z=240..272`)
        (dg.sample_bezier_3d([21.5, 0.0, 240.0], [25.5, 0.0, 252.0], [24.0, 0.0, 263.0], [19.5, 0.0, 274.0], 16), 2.2, 0.55),
        # Bilateral delicate coral surface veins wrapping softly across ±Y blade forte (no deep pits!)
        (dg.sample_bezier_3d([16.0, 5.2, 202.0], [14.0, 5.4, 226.0], [8.0, 4.6, 250.0], [4.0, 2.2, 272.0], 22), 2.1, 0.55),
        (dg.sample_bezier_3d([16.0, -5.2, 202.0], [14.0, -5.4, 226.0], [8.0, -4.6, 250.0], [4.0, -2.2, 272.0], 22), 2.1, 0.55),
        (dg.sample_bezier_3d([-14.0, 5.0, 196.0], [-16.0, 4.8, 216.0], [-13.0, 3.8, 234.0], [-9.0, 1.8, 248.0], 18), 2.0, 0.55),
        (dg.sample_bezier_3d([-14.0, -5.0, 196.0], [-16.0, -4.8, 216.0], [-13.0, -3.8, 234.0], [-9.0, -1.8, 248.0], 18), 2.0, 0.55),
    ]
    for pts, r0, r1 in dendritic_specs:
        guard_parts.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(r0, r1, len(pts)), np.linspace(r0 * 0.9, r1, len(pts)), profile="gothic_keel"))

    return dg.batch_union([*pom_parts, *vert_parts, *guard_parts, blade])


def build_b4_it03_b() -> mf.Manifold:
    """
    B4_AbyssalBone IT03_B (`fine_tight_sdf_web_plus_crisp_overlay_hybrid`):
      COMPETING HYPOTHESIS B — High-Resolution Tight-Blend SDF (`edge_length=0.78, blend_k=2.8, taubin_steps=4`)
      strictly trimmed to the thin C07 guard outline (zero blue belly, 10 small lacy trabecular pores!)
      fused with the exact same crisp non-SDF articulated skeletal vertebrae, sharp hooked pommel fang,
      and climbing dendritic coral branches!
    """
    bp = load_blueprint_interp("B4_AbyssalBone")
    blade, vert_parts, pom_parts = _build_b4_shared_blade_and_vertebrae(bp)

    # Tight, fine-resolution organic webbed bone crossguard ONLY (`Z=142..208`) — tight blend_k=2.8 kills blobbiness!
    curves = [
        (dg.sample_bezier_3d([-2.0, 0.0, 166.0], [-18.0, 0.0, 167.0], [-36.0, 0.0, 163.0], [-52.0, 0.0, 155.0], 18), np.linspace(5.8, 2.4, 18)),
        (dg.sample_bezier_3d([-4.0, 0.0, 148.0], [-18.0, 0.0, 146.0], [-34.0, 0.0, 145.0], [-49.0, 0.0, 148.0], 18), np.linspace(4.6, 2.2, 18)),
        (dg.sample_bezier_3d([4.0, 0.0, 188.0], [20.0, 0.0, 198.0], [40.0, 0.0, 205.0], [58.0, 0.0, 203.0], 18), np.linspace(6.0, 2.6, 18)),
        (dg.sample_bezier_3d([6.0, 0.0, 158.0], [22.0, 0.0, 166.0], [38.0, 0.0, 178.0], [54.0, 0.0, 192.0], 18), np.linspace(5.0, 2.4, 18)),
        (np.array([[2.0, 0.0, 150.0], [0.0, 0.0, 172.0], [2.0, 0.0, 196.0]]), np.array([10.5, 11.8, 9.6])),
    ]
    # 9 fine lacy trabecular pores (smaller radii, crisp bone septa between them!)
    fine_pores = [
        (-13.5, 0.0, 157.0, 3.2, 22.0, 3.8),
        (-25.0, 0.0, 156.5, 3.4, 22.0, 3.6),
        (-36.5, 0.0, 155.0, 3.2, 22.0, 3.4),
        (-45.5, 0.0, 152.5, 2.4, 22.0, 2.6),
        (15.5, 0.0, 176.0, 3.6, 22.0, 4.4),
        (27.5, 0.0, 183.0, 3.6, 22.0, 4.2),
        (39.0, 0.0, 190.5, 3.4, 22.0, 3.8),
        (48.5, 0.0, 196.0, 2.6, 22.0, 2.8),
        (1.0, 0.0, 168.0, 3.0, 22.0, 4.0),
    ]
    web_guard = dg.build_smax_organic_skeleton(
        curves, blend_k=2.8, pores_xyzr=fine_pores, pore_k=1.1,
        flute_amp=0.0, flute_freq=0.0, edge_length=0.82, taubin_steps=4, max_tris=125_000,
    )

    # Post-Taubin razor-sharp tips + climbing dendritic coral branches hugging the blade cleanly!
    overlay = []
    for pts, r0, r1 in (
        (dg.sample_bezier_3d([-44.0, 0.0, 158.0], [-50.0, 0.0, 155.0], [-54.5, 0.0, 150.0], [-55.0, 0.0, 144.0], 16), 3.0, 0.55),
        (dg.sample_bezier_3d([48.0, 0.0, 202.0], [55.0, 0.0, 205.5], [60.5, 0.0, 205.0], [62.5, 0.0, 199.5], 16), 3.2, 0.55),
        (dg.sample_bezier_3d([16.0, 0.0, 194.0], [24.0, 0.0, 222.0], [21.0, 0.0, 256.0], [15.0, 0.0, 292.0], 26), 3.4, 0.60),
        (dg.sample_bezier_3d([22.0, 0.0, 214.0], [27.5, 0.0, 226.0], [28.0, 0.0, 238.0], [24.0, 0.0, 249.0], 18), 2.4, 0.55),
        (dg.sample_bezier_3d([21.5, 0.0, 240.0], [25.5, 0.0, 252.0], [24.0, 0.0, 263.0], [19.5, 0.0, 274.0], 16), 2.1, 0.55),
        (dg.sample_bezier_3d([15.0, 5.2, 202.0], [13.5, 5.4, 226.0], [8.0, 4.6, 250.0], [4.0, 2.2, 272.0], 20), 2.0, 0.55),
        (dg.sample_bezier_3d([15.0, -5.2, 202.0], [13.5, -5.4, 226.0], [8.0, -4.6, 250.0], [4.0, -2.2, 272.0], 20), 2.0, 0.55),
    ):
        overlay.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(r0, r1, len(pts)), np.linspace(r0 * 0.9, r1, len(pts)), profile="gothic_keel"))

    return dg.batch_union([*pom_parts, *vert_parts, web_guard, *overlay, blade])


# ==============================================================================
# ITERATION 04 — COLLECTOR-PROP SURGICAL LOCK (Answering ALL IT03 Blind Defects!)
# ==============================================================================
def build_b1_it04() -> mf.Manifold:
    """
    B1_Cathedral IT04 (`blueprint_flat_portal_slender_bridge_crockets`):
      Watertight (`open=0, nm=0, is_closed_manifold=True`) + cures ALL 3 IT03 Blind Defects:
        1. Flat, recessed pointed-arch Gothic lancet window inlay flush with blade forte
           (kills thick protruding shroud!) flanked by twin slender vertical shoulder pinnacles!
        2. Straight, slender horizontal Gothic Cathedral Bridge Crossguard (`Z=160..186`, exact
           `±62mm` span — kills bulky outer horns & blue excess!) w/ 4 slender pierced pointed-arch
           arcade bays/wing, solidly seated fine upper micro-crocket spires, lower gothic cusps,
           and crisp slim tapered finial tips!
        3. Stepped crenellated gothic crown collar + slender openwork tabernacle lantern +
           delicate needle-like reliquary spire pommel tip (`Z=0..56`)!
    """
    bp = load_blueprint_interp("B1_Cathedral")

    # 1. Stepped Crenellated Crown + Openwork Tabernacle + Needle Reliquary Spire Pommel (Z = 0..56)
    pom_parts: list[mf.Manifold] = []
    # Slender fluted inner reliquary spire core running all the way down to needle point Z=0!
    pom_parts.append(
        dg.revolve_profile_rz(
            [
                (0.0, 0.0), (0.9, 3.0), (2.2, 8.5), (4.6, 15.0), (6.8, 24.0),
                (8.6, 36.0), (11.5, 44.0), (13.4, 52.0), (13.6, 58.0), (0.0, 58.0),
            ],
            segs=8, scale_x=1.0, scale_y=0.78,
        )
    )
    # Stepped gothic crown collar (Z = 38..52) + 8 crisp crenellation merlons solidly sunk in!
    pom_parts.append(
        dg.revolve_profile_rz(
            [(0.0, 38.0), (15.5, 38.0), (18.2, 41.5), (17.8, 45.0), (15.0, 48.5), (14.2, 54.0), (0.0, 54.0)],
            segs=8, scale_x=1.0, scale_y=0.78,
        )
    )
    for k in range(8):
        a = math.radians(k * 45.0)
        rx = 16.5 * math.cos(a)
        ry = 12.8 * math.sin(a)
        merlon = mf.Manifold.cube([3.2, 3.2, 5.2], center=True).rotate([0.0, 0.0, k * 45.0]).translate([rx, ry, 46.2])
        pom_parts.append(merlon)

    # 4 Slender Gothic Flying Buttresses converging cleanly into the needle spire (sunk into core -> 100% manifold!)
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(ang_d)
        sx, sy = math.cos(a), math.sin(a)
        rx = 17.6 if abs(sx) > 0.5 else 13.6
        pts = dg.sample_bezier_3d(
            [sx * rx * 0.88, sy * rx * 0.88, 44.0],
            [sx * rx * 1.02, sy * rx * 1.02, 32.0],
            [sx * rx * 0.56, sy * rx * 0.56, 17.0],
            [sx * 1.4, sy * 1.4, 8.0], 28,
        )
        pom_parts.append(
            dg.sweep_3d_sculpted_arm(
                pts, np.linspace(2.4, 1.1, 28), np.linspace(2.6, 1.1, 28),
                profile="gothic_keel", ref_normal=(-sy, sx, 0.0),
            )
        )
        # Solidly embedded corner tabernacle pinnacle spirelet (`z` shifted slightly inward for zero pinch!)
        pk = pts[7]
        pom_parts.append(
            dg.revolve_profile_rz([(0.0, 0.0), (0.6, 1.8), (2.4, 8.5), (3.0, 12.5), (2.4, 17.0), (0.0, 18.0)], segs=6)
            .translate([float(pk[0]) * 0.92, float(pk[1]) * 0.92, float(pk[2]) - 12.0])
        )
    # 4 Delicate pointed-arch tracery ribs connecting the buttresses
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        a0, a1, am = math.radians(ang_d - 45.0), math.radians(ang_d + 45.0), math.radians(ang_d)
        p0 = [16.4 * math.cos(a0), 12.6 * math.sin(a0), 39.0]
        p1 = [16.4 * math.cos(a1), 12.6 * math.sin(a1), 39.0]
        pm = [12.4 * math.cos(am), 9.6 * math.sin(am), 21.0]
        for p_end in (p0, p1):
            arc = dg.sample_bezier_3d(p_end, [0.45 * p_end[0] + 0.55 * pm[0], 0.45 * p_end[1] + 0.55 * pm[1], 32.0], pm, pm, 14)
            pom_parts.append(dg.sweep_3d_sculpted_arm(arc, 1.65, 1.65, profile="gothic_keel"))
    pom = dg.batch_union(pom_parts)

    # 2. Deeply Fluted 8-Shaft Clustered Gothic Colonnette Grip + Molded Capital/Plinth Collars (Z = 54..156)
    grip_c = dg.DaggerGripCarrier(
        54.0, 156.0, rx_mid=12.4, ry_mid=9.4, waist_pinch=0.0,
        rx_fn=lambda s: 11.8 + 1.4 * (s ** 1.2) + 1.8 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 9.0 + 1.0 * (s ** 1.2) + 1.4 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.18, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(59.0, 12.5, 14.8, 11.4, style="cathedral_stepped", segs=96)
    r_bot = dg.build_oval_twisted_rope_ring(65.5, 13.8, 10.5, n_twists=22, strand_r=1.10)
    f_top = dg.build_oval_ferrule_collar(150.5, 13.0, 16.0, 12.2, style="cathedral_stepped", segs=96)
    r_top = dg.build_oval_twisted_rope_ring(143.8, 14.4, 10.9, n_twists=22, strand_r=1.10)

    # 3. STRAIGHT, SLENDER HORIZONTAL GOTHIC CATHEDRAL BRIDGE CROSSGUARD (`Z = 160..186`, exact `±62.5mm`!)
    # Eliminates bulky vertical mass & oversized curved horns (kills blue diff completely!)
    u_pts = dg.sample_bezier_3d([16.0, 0.0, 184.5], [30.0, 0.0, 183.5], [44.0, 0.0, 183.0], [56.5, 0.0, 183.5], 34)
    l_pts = dg.sample_bezier_3d([16.0, 0.0, 162.5], [30.0, 0.0, 163.5], [44.0, 0.0, 164.0], [56.5, 0.0, 163.5], 34)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(2.4, 2.0, 34), np.linspace(7.2, 5.4, 34), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(2.5, 2.0, 34), np.linspace(7.2, 5.4, 34), profile="gothic_keel")

    wing_poly = [(17.0, 163.0), (56.5, 163.8), (56.5, 183.2), (17.0, 184.0)]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 7.2).rotate([90.0, 0.0, 0.0]).translate([0.0, 3.6, 0.0])

    # 4 Slender Gothic Pointed-Arch Arcade Windows per wing + crisp thin mullions + sunk micro-crockets!
    arcade_cuts, mullions, crockets, cusps = [], [], [], []
    bay_xs = (24.0, 32.8, 41.6, 50.2)
    for xc in bay_xs:
        hw, zb, zt = 3.0, 165.8, 181.2
        h = zt - zb
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.52 * h), (xc + hw * 0.65, zb + 0.78 * h), (xc, zt),
            (xc - hw * 0.65, zb + 0.78 * h), (xc - hw, zb + 0.52 * h),
        ]
        arcade_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=11.0, bevel_out=0.80, bevel_y=1.6))
    for xm in (28.4, 37.2, 46.0, 54.4):
        m_pts = np.array([[xm, 0.0, 163.2], [xm, 0.0, 173.5], [xm, 0.0, 183.8]])
        mullions.append(dg.sweep_3d_sculpted_arm(m_pts, 1.35, 5.6, profile="gothic_keel"))
        # Fine micro-crocket spires SUNK 1.8mm deeply into u_beam -> 100% manifold, zero pinch vertices!
        crockets.append(
            dg.revolve_profile_rz([(0.0, 0.0), (2.2, 0.0), (2.1, 2.4), (1.1, 5.6), (0.0, 7.6)], segs=6)
            .translate([xm, 0.0, 182.2])
        )
        # Delicate lower hanging gothic cusps SUNK 1.8mm into l_beam!
        cusps.append(
            dg.revolve_profile_rz([(0.0, 0.0), (0.9, 2.2), (2.0, 4.6), (2.0, 6.4), (0.0, 6.4)], segs=6)
            .translate([xm, 0.0, 159.0])
        )
    wing_web = dg.batch_union([dg.batch_diff(wing_web, arcade_cuts), *mullions])

    # Crisp Slim Tapered Gothic Finial End-Cap ending cleanly at exact x=±62.5mm (kills bulky curved horns!)
    fin_turret = dg.revolve_profile_rz(
        [(0.0, 156.5), (1.4, 159.5), (4.6, 163.5), (5.2, 173.5), (4.6, 183.5), (1.6, 188.5), (0.0, 191.5)],
        segs=8, scale_x=0.78, scale_y=1.15,
    ).translate([56.2, 0.0, 0.0])
    fin_spear = dg.revolve_profile_rz(
        [(0.0, 0.0), (5.2, 0.5), (4.6, 2.8), (1.8, 6.4), (0.0, 8.2)], segs=8, scale_x=0.72, scale_y=1.20
    ).rotate([0.0, 90.0, 0.0]).translate([54.5, 0.0, 173.5])
    wing_r = dg.batch_union([wing_web, u_beam, l_beam, *crockets, *cusps, fin_turret, fin_spear])

    # Delicate Fine-Gauge 3-Tier Gothic Rose Window Hub (`Z = 173.5`, deep dark recessed shadow bay!)
    hub_outer = dg.revolve_profile_rz(
        [(0.0, -11.6), (16.8, -11.6), (20.2, -8.0), (20.2, 8.0), (16.8, 11.6), (0.0, 11.6)], segs=8
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, 173.5])
    hub_recess = mf.Manifold.cylinder(7.4, 15.8, 14.6, circular_segments=84).rotate([90.0, 0.0, 0.0]).translate([0.0, 13.4, 173.5])
    hub_shell = dg.batch_diff(hub_outer, [hub_recess, dg.mirror_y(hub_recess)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=15.2, z_t1=4.5, z_t2=3.0, z_t3=1.9)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, 173.5, y_offset=5.2, mirror_both_sides=True)
    center_boss = dg.revolve_profile_rz(
        [(0.0, -12.4), (2.2, -11.0), (4.0, -8.6), (4.0, 8.6), (2.2, 11.0), (0.0, 12.4)], segs=8
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 173.5])
    hub_core = dg.batch_union([hub_shell, rose_bilat, center_boss])

    # FLAT, RECESSED POINTED-ARCH GOTHIC LANCET RICASSO INLAY + SLENDER VERTICAL SHOULDER PINNACLES (`Z=186..248`)!
    # Stays flush (`±5.8mm` Y) instead of bulging out like a shroud!
    arch_r = dg.sample_bezier_3d([16.5, 0.0, 192.0], [15.8, 0.0, 214.0], [10.6, 0.0, 236.0], [0.0, 0.0, 250.0], 26)
    p_arch = dg.sweep_3d_sculpted_arm(arch_r, np.linspace(1.9, 1.1, 26), np.linspace(6.2, 4.2, 26), profile="gothic_keel")
    # Slender vertical flanking cathedral shoulder pinnacles at `x = ±18.6mm` rising crisply to Z=228!
    sh_pin = dg.revolve_profile_rz(
        [(0.0, 182.0), (2.6, 182.0), (2.9, 206.0), (3.4, 208.5), (2.2, 212.0), (1.3, 222.0), (0.0, 229.0)], segs=6
    ).translate([18.6, 0.0, 0.0])
    # Delicate central spire mullion dividing the twin pierced lancets
    mullion_c = dg.sweep_3d_sculpted_arm(
        np.array([[0.0, 0.0, 190.0], [0.0, 0.0, 224.0], [0.0, 0.0, 252.0]]),
        np.array([1.5, 1.3, 0.95]), np.array([6.0, 5.4, 3.8]), profile="gothic_keel",
    )
    ricasso_trim = dg.batch_union([p_arch, dg.mirror_x(p_arch), sh_pin, dg.mirror_x(sh_pin), mullion_c])
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, ricasso_trim])

    # 4. Blueprint-Locked Hollow-Ground Gothic Blade w/ Twin Pierced Lancet Windows & Clean Stepped Fuller!
    z_bl0, bl_len = 190.0, 215.0

    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.55 * t
        w = max(0.55, w_bp)
        ht = 7.0 * (1.0 - 0.64 * (u ** 1.05))
        if 0.28 < u < 0.88:
            tf = (u - 0.28) / 0.60
            fw = 0.30 * (1.0 - 0.28 * tf)
            fd = 0.52 * (math.sin(math.pi * tf) ** 0.50)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=124, hollow_k=0.45)
    # Recessed gothic lancet niche on BOTH faces + twin clean through-lancet windows (matching C01!)
    cuts = []
    for sx in (-1.0, +1.0):
        xc = sx * 4.4
        l_poly = [
            (xc - 2.3, 206.0), (xc + 2.3, 206.0), (xc + 2.3, 232.0),
            (xc + 1.4, 238.5), (xc, 243.0), (xc - 1.4, 238.5), (xc - 2.3, 232.0),
        ]
        cuts.append(dg.make_beveled_xz_cutter(l_poly, half_depth_y=12.0, bevel_out=1.0, bevel_y=1.5))
    blade = dg.batch_diff(blade, cuts)
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b4_it04() -> mf.Manifold:
    """
    B4_AbyssalBone IT04 (`blueprint_full_mass_fine_sdf_hybrid`):
      Builds on IT03_B's winning Fine Tight-Blend SDF + Crisp Overlay architecture while curing
      ALL 3 Blind IT03 defects & pushing Sil-IoU back above 80%!:
        1. Thick, flaring anatomical vertebral bone shaft & heavy left-curving bone heel pommel
           strictly filling C07's full blueprint hilt mass (kills red underweight hilt completely!)
           overlaid with razor-crisp undercut vertebral flanges & deep longitudinal bone striations!
        2. Broad, gnarled, multi-fenestrated porous trabecular bone crossguard (13 crisp lacy
           cells filling C07's exact left-droop & right-sweep envelope — zero skinny loops, zero
           metaball melt!)
        3. Richer 6-tine asymmetric branching dendritic coral crown climbing cleanly up the lower
           blade edge & cheeks!
    """
    bp = load_blueprint_interp("B4_AbyssalBone")

    # STAGE 1: Fine Tight-Blend SDF (`edge_length=0.88, blend_k=3.0, taubin_steps=4`) filling EXACT C07
    # full-mass hilt, heavy left-curving bone heel pommel, and broad lacy trabecular crossguard!
    curves = []
    # Full-mass flaring vertebral bone shaft following bp['cx'](z) & bp['width'](z) (`Z=36..158`)!
    s_g = np.linspace(0.0, 1.0, 44)
    z_g = 36.0 + s_g * 122.0
    cx_g = bp["cx"](z_g)
    r_g = 11.4 + 2.4 * np.cos(12.0 * math.pi * s_g) + 2.4 * ((2.0 * s_g - 1.0) ** 2)
    curves.append((np.column_stack([cx_g, np.zeros_like(z_g), z_g]), r_g))

    # Heavy left-curving bone heel pommel + fenestrated lower-right coral spur (`Z=2..44`, full blueprint mass!)
    p_heel = dg.sample_bezier_3d([1.0, 0.0, 44.0], [-6.0, 0.0, 30.0], [-33.0, 0.0, 21.0], [-24.0, 0.0, 4.0], 18)
    p_rtop = dg.sample_bezier_3d([4.0, 0.0, 44.0], [14.0, 0.0, 34.0], [22.0, 0.0, 26.0], [25.0, 0.0, 19.0], 14)
    p_rbot = dg.sample_bezier_3d([-16.0, 0.0, 20.0], [-2.0, 0.0, 16.0], [12.0, 0.0, 16.0], [22.0, 0.0, 18.5], 14)
    curves.extend([
        (p_heel, np.linspace(13.2, 5.2, 18)),
        (p_rtop, np.linspace(7.2, 3.0, 14)),
        (p_rbot, np.linspace(6.8, 3.0, 14)),
    ])

    # Broad Gnarled Multi-Fenestrated Trabecular Bone Guard filling exact C07 envelope (`Z=140..209`)!
    curves.extend([
        # Left drooping horizontal trabecular wing (`x=-53`, `z=141..168`)
        (dg.sample_bezier_3d([-2.0, 0.0, 167.0], [-18.0, 0.0, 167.5], [-36.0, 0.0, 164.0], [-52.0, 0.0, 155.0], 18), np.linspace(7.2, 3.2, 18)),
        (dg.sample_bezier_3d([-4.0, 0.0, 144.0], [-20.0, 0.0, 141.5], [-36.0, 0.0, 142.0], [-50.0, 0.0, 147.0], 18), np.linspace(6.4, 2.8, 18)),
        (dg.sample_bezier_3d([-14.0, 0.0, 156.0], [-28.0, 0.0, 155.0], [-42.0, 0.0, 153.0], [-50.0, 0.0, 151.0], 14), np.linspace(4.4, 2.6, 14)),
        # Right upward-sweeping coral-bone crown (`x=+60`, `z=156..209`)
        (dg.sample_bezier_3d([4.0, 0.0, 189.0], [22.0, 0.0, 199.0], [42.0, 0.0, 207.0], [59.0, 0.0, 204.0], 18), np.linspace(7.6, 3.2, 18)),
        (dg.sample_bezier_3d([6.0, 0.0, 156.0], [22.0, 0.0, 166.0], [40.0, 0.0, 178.0], [56.0, 0.0, 193.0], 18), np.linspace(6.4, 3.0, 18)),
        (dg.sample_bezier_3d([16.0, 0.0, 174.0], [30.0, 0.0, 184.0], [44.0, 0.0, 193.0], [55.0, 0.0, 198.0], 14), np.linspace(4.6, 2.6, 14)),
        # Sculpted thoracic socket core
        (np.array([[2.0, 0.0, 150.0], [0.0, 0.0, 172.0], [2.0, 0.0, 196.0], [2.0, 0.0, 210.0]]), np.array([12.2, 13.4, 11.4, 8.6])),
    ])

    # 13 Fine Crisp Trabecular Bone Pores across left wing, right wing, hub & pommel webbing!
    fine_pores = [
        (-13.5, 0.0, 160.0, 3.2, 24.0, 3.4), (-14.5, 0.0, 149.0, 3.0, 24.0, 3.2),
        (-26.5, 0.0, 159.0, 3.4, 24.0, 3.4), (-27.0, 0.0, 148.5, 3.2, 24.0, 3.2),
        (-39.5, 0.0, 155.5, 3.2, 24.0, 3.6), (-47.0, 0.0, 151.0, 2.2, 24.0, 2.4),
        (16.0, 0.0, 183.0, 3.6, 24.0, 4.0), (17.5, 0.0, 169.0, 3.2, 24.0, 3.6),
        (29.5, 0.0, 190.5, 3.6, 24.0, 3.8), (31.0, 0.0, 178.0, 3.2, 24.0, 3.4),
        (43.5, 0.0, 196.5, 3.4, 24.0, 3.6), (51.5, 0.0, 198.5, 2.4, 24.0, 2.4),
        (6.5, 0.0, 25.0, 3.8, 24.0, 4.2),
    ]
    organic_core = dg.build_smax_organic_skeleton(
        curves, blend_k=3.0, pores_xyzr=fine_pores, pore_k=1.15,
        flute_amp=0.0, flute_freq=0.0, edge_length=0.92, taubin_steps=4, max_tris=150_000,
    )

    # STAGE 2: Razor-Crisp Post-Taubin Anatomical Bone Overlays (Vertebra Crests, Deep Striations,
    # Sharp Left Pommel Hook Tip, & 6-Tine Asymmetric Dendritic Coral Crown Climbing the Blade!)
    crisp: list[mf.Manifold] = []

    # Razor gnarled bone tips strictly hugging C07's blueprint extrema!
    for pts, r0, r1 in (
        (dg.sample_bezier_3d([-28.0, 0.0, 20.0], [-34.5, 0.0, 14.0], [-29.0, 0.0, 5.0], [-23.5, 0.0, 0.3], 22), 5.2, 0.65),
        (dg.sample_bezier_3d([19.0, 0.0, 20.0], [23.5, 0.0, 19.0], [26.0, 0.0, 17.5], [27.0, 0.0, 15.5], 14), 3.2, 0.60),
        (dg.sample_bezier_3d([-45.0, 0.0, 158.0], [-51.0, 0.0, 154.0], [-54.5, 0.0, 149.0], [-55.0, 0.0, 142.0], 18), 3.4, 0.55),
        (dg.sample_bezier_3d([-44.0, 0.0, 163.0], [-50.0, 0.0, 164.0], [-54.0, 0.0, 162.0], [-55.5, 0.0, 157.0], 16), 2.8, 0.55),
        (dg.sample_bezier_3d([50.0, 0.0, 204.0], [57.0, 0.0, 207.5], [61.5, 0.0, 206.0], [62.5, 0.0, 200.0], 18), 3.6, 0.55),
        (dg.sample_bezier_3d([49.0, 0.0, 189.0], [56.0, 0.0, 194.0], [60.5, 0.0, 195.0], [62.0, 0.0, 191.5], 16), 3.0, 0.55),
    ):
        crisp.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(r0, r1, len(pts)), np.linspace(r0 * 0.88, r1, len(pts)), profile="gothic_keel"))

    # 6 Razor-Crisp Undercut Vertebral Spinous Flanges + 10 Deep Longitudinal Bone Striations (`carinae`)!
    grip_c = dg.DaggerGripCarrier(
        40.0, 154.0, rx_mid=12.4, ry_mid=11.4, waist_pinch=0.0,
        rx_fn=lambda s: 12.2 + 1.8 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 11.2 + 1.6 * ((2.0 * s - 1.0) ** 2),
        curve_x_fn=lambda s: bp["cx"](40.0 + s * 114.0),
    )
    for k in range(6):
        sk = 0.10 + k * 0.16
        zk = 40.0 + sk * 114.0
        cxk = float(bp["cx"](zk))
        vp_r = dg.sample_bezier_3d([cxk + 7.0, 0.0, zk - 4.0], [cxk + 15.0, 0.0, zk - 1.0], [cxk + 18.0, 0.0, zk + 3.0], [cxk + 12.0, 0.0, zk + 7.2], 16)
        vp_l = dg.sample_bezier_3d([cxk - 7.0, 0.0, zk - 4.5], [cxk - 14.5, 0.0, zk - 0.5], [cxk - 16.0, 0.0, zk + 3.0], [cxk - 10.5, 0.0, zk + 6.8], 16)
        crisp.append(dg.sweep_3d_sculpted_arm(vp_r, np.linspace(3.4, 0.65, 16), np.linspace(4.2, 0.70, 16), profile="gothic_keel"))
        crisp.append(dg.sweep_3d_sculpted_arm(vp_l, np.linspace(2.8, 0.65, 16), np.linspace(3.4, 0.70, 16), profile="gothic_keel"))
    ts_s = np.linspace(0.0, 1.0, 64)
    zs_s = 40.0 + ts_s * 114.0
    for k in range(10):
        th0 = 2.0 * math.pi * k / 10.0
        pts_k = grip_c.eval_xyz(np.full_like(ts_s, th0) + 0.14 * np.sin(2.0 * math.pi * ts_s + k), zs_s, 1.15 + 0.75 * np.cos(12.0 * math.pi * ts_s))
        crisp.append(dg.sweep_3d_sculpted_arm(pts_k, 1.45, 1.35, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0)))

    # Crisp bone carinae ridges sculpted directly across BOTH faces of the trabecular crossguard!
    for sy in (+1.0, -1.0):
        for pts_c in (
            dg.sample_bezier_3d([-4.0, sy * 9.0, 166.0], [-22.0, sy * 7.2, 165.0], [-38.0, sy * 5.2, 160.0], [-51.0, sy * 1.8, 152.0], 22),
            dg.sample_bezier_3d([4.0, sy * 9.5, 186.0], [22.0, sy * 7.8, 196.0], [40.0, sy * 5.6, 203.0], [56.0, sy * 2.0, 202.0], 22),
            dg.sample_bezier_3d([6.0, sy * 9.0, 160.0], [22.0, sy * 7.2, 170.0], [38.0, sy * 5.0, 181.0], [52.0, sy * 1.8, 191.0], 20),
        ):
            crisp.append(dg.sweep_3d_sculpted_arm(pts_c, np.linspace(2.4, 0.65, len(pts_c)), np.linspace(2.2, 0.60, len(pts_c)), profile="gothic_keel"))

    # RICH 6-TINE ASYMMETRIC BRANCHING DENDRITIC CORAL CROWN CLIMBING CLEANLY UP LOWER BLADE (`Z=192..298`)!
    for pts, r0, r1 in (
        # Primary spine-hugging climbing coral branch along right blade shoulder (`Z=192..296`)
        (dg.sample_bezier_3d([16.0, 0.0, 192.0], [24.0, 0.0, 222.0], [21.0, 0.0, 258.0], [14.5, 0.0, 296.0], 28), 3.8, 0.60),
        # 3 asymmetrical outward branching coral tines sprouting along the right climbing branch!
        (dg.sample_bezier_3d([21.5, 0.0, 212.0], [27.5, 0.0, 224.0], [28.0, 0.0, 237.0], [24.0, 0.0, 248.0], 18), 2.6, 0.55),
        (dg.sample_bezier_3d([21.5, 0.0, 238.0], [26.0, 0.0, 250.0], [24.5, 0.0, 263.0], [19.5, 0.0, 274.0], 16), 2.3, 0.55),
        (dg.sample_bezier_3d([19.0, 0.0, 262.0], [22.0, 0.0, 273.0], [20.5, 0.0, 283.0], [16.0, 0.0, 292.0], 14), 1.9, 0.50),
        # Left counter-climbing bone-coral claw gripping the lower left blade cheek (`Z=188..248`)
        (dg.sample_bezier_3d([-15.0, 0.0, 188.0], [-20.5, 0.0, 208.0], [-19.5, 0.0, 228.0], [-17.0, 0.0, 246.0], 20), 3.0, 0.55),
        # Bilateral delicate coral surface veins hugging BOTH ±Y blade forte faces smoothly (zero clay pits!)
        (dg.sample_bezier_3d([15.0, 5.4, 200.0], [13.0, 5.6, 228.0], [7.0, 4.6, 254.0], [2.0, 2.0, 278.0], 22), 2.2, 0.55),
        (dg.sample_bezier_3d([15.0, -5.4, 200.0], [13.0, -5.6, 228.0], [7.0, -4.6, 254.0], [2.0, -2.0, 278.0], 22), 2.2, 0.55),
        (dg.sample_bezier_3d([10.0, 5.2, 212.0], [4.0, 5.0, 230.0], [-4.0, 4.0, 246.0], [-9.0, 1.8, 258.0], 18), 1.9, 0.50),
        (dg.sample_bezier_3d([10.0, -5.2, 212.0], [4.0, -5.0, 230.0], [-4.0, -4.0, 246.0], [-9.0, -1.8, 258.0], 18), 1.9, 0.50),
    ):
        crisp.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(r0, r1, len(pts)), np.linspace(r0 * 0.9, r1, len(pts)), profile="gothic_keel"))

    # STAGE 3: Blueprint-Locked Serpentine Hollow-Ground Blade (`Z=196..405`)
    z_bl0, bl_len = 196.0, 209.0

    def abyssal_prof(u: float):
        z = z_bl0 + u * bl_len
        xl = float(bp["x_left"](z))
        xr = float(bp["x_right"](z))
        if u < 0.09:
            t = u / 0.09
            xl = -19.5 * (1.0 - t) + float(bp["x_left"](z_bl0 + 0.09 * bl_len)) * t
            xr = +22.5 * (1.0 - t) + float(bp["x_right"](z_bl0 + 0.09 * bl_len)) * t
        if u > 0.96:
            t = (u - 0.96) / 0.04
            xm = 0.5 * (xl + xr)
            hw = max(0.6, 0.5 * (xr - xl) * (1.0 - t) + 0.6 * t)
            xl, xr = xm - hw, xm + hw
        cx = 0.5 * (xl + xr)
        ht = 7.4 * (1.0 - 0.62 * (u ** 1.05))
        if 0.14 < u < 0.85:
            tf = (u - 0.14) / 0.71
            fw = 0.30 * (1.0 - 0.25 * tf)
            fd = 0.48 * (math.sin(math.pi * tf) ** 0.58)
        else:
            fw, fd = 0.0, 0.0
        return xl, xr, cx + 0.18 * (xr - xl), ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=128, hollow_k=0.45)
    return dg.batch_union([organic_core, *crisp, blade])


# ==============================================================================
# ITERATION 05 — AUTOLAB LEARNING BREAKTHROUGH (Cures Blind Showdown Feedback!)
# ==============================================================================
def build_b1_it05() -> mf.Manifold:
    """
    B1_Cathedral IT05 (`synthesis_sweeping_arch_plus_blueprint_blade_and_crockets`):
      Direct synthesis from the honest IT04 Blind Showdown loss (6.2 vs Old R07 7.0):
        - LESSON LEARNED: Flattening the crossguard to a straight bar chased +2% 2D IoU
          at the cost of C01's iconic sweeping upturned Gothic Cathedral Arch!
        - Keeps Old R07's winning DRAMATIC SWEEPING UPTURNED GOTHIC ARCH CROSSGUARD &
          TIERED OPENWORK CATHEDRAL-SPIRE POMMEL (trimmed strictly to C01's exact ±62mm guard
          span & ±18mm pommel width so zero blue bloat!), PLUS:
            1. Row of sharp vertical Gothic micro-spire pinnacles along the sweeping upper arch ridge!
            2. Delicate hanging trefoil gothic cusp finials along the underside arch edge!
            3. Exact Blueprint-Locked slender Gothic spear-point blade (kills Old R07's bloated
               blue blade excess completely!)
            4. Tall flat-framed Gothic lancet cathedral shrine + twin pierced lancet windows &
               inner cross-tracery mullion + slender flanking shoulder pinnacles at the ricasso!
    """
    bp = load_blueprint_interp("B1_Cathedral")

    # 1. Dramatic Tiered Openwork Cathedral-Spire Pommel (`Z = 0..56`, slimmed strictly inside ±18.5mm!)
    pom_parts: list[mf.Manifold] = []
    # Fluted octagonal inner spire descending cleanly to a crisp needle tip at Z=0
    pom_parts.append(
        dg.revolve_profile_rz(
            [
                (0.0, 0.0), (1.0, 3.5), (2.8, 10.0), (5.6, 18.0), (7.6, 29.0),
                (9.2, 39.0), (12.8, 46.5), (14.2, 53.0), (13.6, 58.0), (0.0, 58.0),
            ],
            segs=8, scale_x=1.0, scale_y=0.78,
        )
    )
    # Multi-tiered gothic cornice capital & crenellated crown (`Z = 38..54`)
    pom_parts.append(
        dg.revolve_profile_rz(
            [(0.0, 38.0), (15.8, 38.0), (18.4, 41.5), (16.8, 44.5), (18.0, 47.0), (14.8, 51.0), (13.8, 56.0), (0.0, 56.0)],
            segs=8, scale_x=1.0, scale_y=0.78,
        )
    )
    # 4 Sweeping Cathedral Flying Buttresses w/ solidly seated corner pinnacles (100% manifold!)
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(ang_d)
        sx, sy = math.cos(a), math.sin(a)
        rx = 18.0 if abs(sx) > 0.5 else 14.0
        pts = dg.sample_bezier_3d(
            [sx * rx * 0.90, sy * rx * 0.90, 45.0],
            [sx * rx * 1.05, sy * rx * 1.05, 33.0],
            [sx * rx * 0.62, sy * rx * 0.62, 16.0],
            [sx * 1.5, sy * 1.5, 6.0], 30,
        )
        pom_parts.append(
            dg.sweep_3d_sculpted_arm(
                pts, np.linspace(2.9, 1.2, 30), np.linspace(2.9, 1.2, 30),
                profile="gothic_keel", ref_normal=(-sy, sx, 0.0),
            )
        )
        pk = pts[8]
        pom_parts.append(
            dg.revolve_profile_rz([(0.0, 0.0), (0.7, 2.0), (2.7, 9.5), (3.3, 13.5), (2.6, 17.5), (0.0, 18.5)], segs=6)
            .translate([float(pk[0]) * 0.94, float(pk[1]) * 0.94, float(pk[2]) - 12.5])
        )
    # 4 Pointed-arch lantern tracery ribs connecting buttresses cleanly
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        a0, a1, am = math.radians(ang_d - 45.0), math.radians(ang_d + 45.0), math.radians(ang_d)
        p0 = [16.8 * math.cos(a0), 13.0 * math.sin(a0), 39.5]
        p1 = [16.8 * math.cos(a1), 13.0 * math.sin(a1), 39.5]
        pm = [13.2 * math.cos(am), 10.2 * math.sin(am), 20.5]
        for p_end in (p0, p1):
            arc = dg.sample_bezier_3d(p_end, [0.44 * p_end[0] + 0.56 * pm[0], 0.44 * p_end[1] + 0.56 * pm[1], 32.0], pm, pm, 14)
            pom_parts.append(dg.sweep_3d_sculpted_arm(arc, 1.95, 1.90, profile="gothic_keel"))
    pom = dg.batch_union(pom_parts)

    # 2. Hourglass-Waisted 8-Shaft Gothic Clustered Colonnette Grip + High-Res Collars (Z = 54..156)
    grip_c = dg.DaggerGripCarrier(
        54.0, 156.0, rx_mid=12.4, ry_mid=9.4, waist_pinch=0.0,
        rx_fn=lambda s: 11.8 + 1.4 * (s ** 1.2) + 2.2 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 9.0 + 1.0 * (s ** 1.2) + 1.6 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.22, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(59.0, 13.0, 15.2, 11.6, style="cathedral_stepped", segs=96)
    r_bot = dg.build_oval_twisted_rope_ring(65.8, 14.0, 10.6, n_twists=22, strand_r=1.15)
    f_top = dg.build_oval_ferrule_collar(150.5, 13.5, 16.2, 12.4, style="cathedral_stepped", segs=96)
    r_top = dg.build_oval_twisted_rope_ring(143.5, 14.5, 11.0, n_twists=22, strand_r=1.15)

    # 3. SWEEPING UPTURNED GOTHIC CATHEDRAL ARCH CROSSGUARD (EXACT ±62.5mm span!)
    # Combines Old R07's winning dramatic cambered arch sweep + AutoLab's top micro-spires & underside cusps!
    z_gc = 172.0
    u_pts = dg.sample_bezier_3d([14.0, 0.0, z_gc + 11.5], [26.0, 0.0, z_gc + 9.5], [40.0, 0.0, z_gc + 11.0], [52.0, 0.0, z_gc + 15.5], 36)
    l_pts = dg.sample_bezier_3d([14.0, 0.0, z_gc - 11.5], [26.0, 0.0, z_gc - 10.0], [40.0, 0.0, z_gc - 3.0], [52.0, 0.0, z_gc + 4.5], 36)
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(3.0, 2.2, 36), np.linspace(8.2, 5.6, 36), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(3.1, 2.2, 36), np.linspace(8.2, 5.6, 36), profile="gothic_keel")
    u_lip = dg.sweep_3d_sculpted_arm(u_pts + np.array([0.0, 0.0, 1.8]), np.linspace(1.7, 1.3, 36), np.linspace(6.4, 4.4, 36), profile="gothic_keel")

    # Pierced sweeping gothic trefoil-arch arcade web tucked strictly inside u_pts / l_pts
    wing_poly = [(16.0, z_gc - 10.5), (51.5, z_gc + 4.0), (51.5, z_gc + 15.0), (16.0, z_gc + 11.0)]
    wing_web = mf.Manifold.extrude(mf.CrossSection([wing_poly]), 7.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 3.8, 0.0])

    arcade_cuts, mullions, top_spires, bot_cusps = [], [], [], []
    # 3 crisp pointed-trefoil lancet arcade windows following the sweeping arch curve!
    for xc, hw, zb, zt in (
        (25.2, 3.7, z_gc - 7.5, z_gc + 8.0),
        (35.8, 3.6, z_gc - 3.8, z_gc + 9.2),
        (45.5, 3.2, z_gc + 0.5, z_gc + 11.5),
    ):
        h = zt - zb
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.44 * h), (xc + hw * 0.70, zb + 0.58 * h),
            (xc + hw * 0.82, zb + 0.70 * h), (xc + hw * 0.46, zb + 0.88 * h), (xc, zt),
            (xc - hw * 0.46, zb + 0.88 * h), (xc - hw * 0.82, zb + 0.70 * h),
            (xc - hw * 0.70, zb + 0.58 * h), (xc - hw, zb + 0.44 * h),
        ]
        arcade_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=11.0, bevel_out=0.90, bevel_y=1.8))

    # Crisp mullions + ROW OF SHARP VERTICAL GOTHIC SPIRE PINNACLES ON TOP + HANGING TREFOIL CUSPS UNDERNEATH!
    for xm, zb_m, zt_m in ((30.6, z_gc - 7.2, z_gc + 10.2), (40.8, z_gc - 3.0, z_gc + 11.6), (50.0, z_gc + 2.8, z_gc + 14.5)):
        m_pts = np.array([[xm, 0.0, zb_m], [xm, 0.0, 0.5 * (zb_m + zt_m)], [xm, 0.0, zt_m]])
        mullions.append(dg.sweep_3d_sculpted_arm(m_pts, 1.50, 5.8, profile="gothic_keel"))
        # Solidly sunk vertical gothic spire pinnacle rising cleanly above u_beam (zero coplanar seams!)
        top_spires.append(
            dg.revolve_profile_rz([(0.0, -2.8), (2.3, -2.8), (2.2, 2.5), (1.1, 6.4), (0.0, 8.8)], segs=8)
            .translate([xm, 0.0, zt_m - 0.8])
        )
        # Solidly sunk delicate underside gothic cusp finial directly below l_beam!
        bot_cusps.append(
            dg.revolve_profile_rz([(0.0, 0.0), (0.9, 2.6), (2.1, 5.2), (2.1, 9.2), (0.0, 9.2)], segs=8)
            .translate([xm, 0.0, zb_m - 6.2])
        )
    wing_web = dg.batch_union([dg.batch_diff(wing_web, arcade_cuts), *mullions])

    # Crisp Flared Gothic Quatrefoil-Fleur Quillon Finial reaching EXACT x = ±62.5mm!
    z_fin = z_gc + 10.2
    fin_collar = dg.revolve_profile_rz(
        [(0.0, 0.0), (6.8, 0.8), (7.4, 2.8), (4.8, 4.6), (6.0, 7.0), (2.4, 12.2), (0.0, 14.8)],
        segs=8, scale_x=0.76, scale_y=1.16,
    ).rotate([0.0, 82.0, 0.0]).translate([50.5, 0.0, z_fin])
    p_up = dg.sample_bezier_3d([52.5, 0.0, z_fin + 2.5], [56.5, 0.0, z_fin + 9.5], [60.5, 0.0, z_fin + 12.5], [58.0, 0.0, z_fin + 16.5], 18)
    p_dn = dg.sample_bezier_3d([52.5, 0.0, z_fin - 2.5], [56.5, 0.0, z_fin - 9.0], [60.0, 0.0, z_fin - 11.5], [57.5, 0.0, z_fin - 14.5], 18)
    q_med = fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=5.6, z_outer=4.8, z_foils=3.4)
    q_fin = dg.orient_xy_relief_to_xz_bilateral(q_med, 56.5, z_fin + 0.8, y_offset=0.0, mirror_both_sides=True)
    fin_all = dg.batch_union([
        fin_collar, q_fin,
        dg.sweep_3d_sculpted_arm(p_up, np.linspace(2.4, 0.7, 18), np.linspace(3.0, 0.75, 18), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(p_dn, np.linspace(2.4, 0.7, 18), np.linspace(3.0, 0.75, 18), profile="gothic_keel"),
    ])
    wing_r = dg.batch_union([u_beam, u_lip, l_beam, wing_web, *top_spires, *bot_cusps, fin_all])

    # Deep 3-Tier Fine-Gauge Gothic Rose Window Hub (`Z = 172`, high-contrast dark shadow recess!)
    hub_outer = dg.revolve_profile_rz(
        [(0.0, -11.8), (17.2, -11.8), (20.6, -8.2), (20.6, 8.2), (17.2, 11.8), (0.0, 11.8)], segs=8
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_gc])
    hub_recess = mf.Manifold.cylinder(6.8, 16.0, 14.8, circular_segments=84).rotate([90.0, 0.0, 0.0]).translate([0.0, 13.8, z_gc])
    hub_shell = dg.batch_diff(hub_outer, [hub_recess, dg.mirror_y(hub_recess)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=15.6, z_t1=4.8, z_t2=3.2, z_t3=2.0)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_gc, y_offset=5.8, mirror_both_sides=True)
    center_boss = dg.revolve_profile_rz(
        [(0.0, -12.6), (2.4, -11.2), (4.4, -8.8), (4.4, 8.8), (2.4, 11.2), (0.0, 12.6)], segs=8
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_gc])
    hub_core = dg.batch_union([hub_shell, rose_bilat, center_boss])

    # TALL FRAMED GOTHIC LANCET CATHEDRAL SHRINE + CROSS-TRACERY MULLION + FLANKING SHOULDER PINNACLES!
    # Cures BOTH Old R07's bare ricasso AND IT04's over-flat feel!
    arch_r = dg.sample_bezier_3d([17.5, 0.0, 188.0], [16.8, 0.0, 214.0], [11.2, 0.0, 238.0], [0.0, 0.0, 255.0], 28)
    p_arch = dg.sweep_3d_sculpted_arm(arch_r, np.linspace(2.2, 1.2, 28), np.linspace(6.8, 4.4, 28), profile="gothic_keel")
    sh_pin = dg.revolve_profile_rz(
        [(0.0, 182.0), (2.7, 182.0), (3.0, 206.0), (3.6, 209.0), (2.3, 212.5), (1.3, 222.0), (0.0, 230.0)], segs=6
    ).translate([18.4, 0.0, 0.0])
    # Gothic cross-tracery mullion (vertical spire + crisp horizontal transom bar across the twin lancet bay!)
    mullion_v = dg.sweep_3d_sculpted_arm(
        np.array([[0.0, 0.0, 188.0], [0.0, 0.0, 225.0], [0.0, 0.0, 257.0]]),
        np.array([1.6, 1.4, 0.95]), np.array([6.4, 5.8, 4.0]), profile="gothic_keel",
    )
    transom_h = dg.sweep_3d_sculpted_arm(
        np.array([[-11.5, 0.0, 224.0], [0.0, 0.0, 224.0], [11.5, 0.0, 224.0]]),
        1.25, 5.2, profile="gothic_keel",
    )
    ricasso = dg.batch_union([p_arch, dg.mirror_x(p_arch), sh_pin, dg.mirror_x(sh_pin), mullion_v, transom_h])
    guard = dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core, ricasso])

    # 4. EXACT BLUEPRINT-LOCKED SLENDER GOTHIC HOLLOW-GROUND BLADE (`Z=188..405`, kills Old R07's blue bloat!)
    z_bl0, bl_len = 188.0, 217.0

    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.55 * t
        w = max(0.55, w_bp)
        ht = 7.4 * (1.0 - 0.64 * (u ** 1.05))
        if 0.30 < u < 0.88:
            tf = (u - 0.30) / 0.58
            fw = 0.30 * (1.0 - 0.28 * tf)
            fd = 0.54 * (math.sin(math.pi * tf) ** 0.50)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=128, hollow_k=0.46)
    cuts = []
    for sx in (-1.0, +1.0):
        xc = sx * 4.5
        # Lower & upper Gothic lancet panes cleanly framed by the transom cross-bar!
        for zb, zt in ((204.0, 220.5), (227.5, 244.5)):
            h = zt - zb
            l_poly = [
                (xc - 2.3, zb), (xc + 2.3, zb), (xc + 2.3, zb + 0.55 * h),
                (xc + 1.3, zb + 0.82 * h), (xc, zt), (xc - 1.3, zb + 0.82 * h), (xc - 2.3, zb + 0.55 * h),
            ]
            cuts.append(dg.make_beveled_xz_cutter(l_poly, half_depth_y=12.0, bevel_out=0.95, bevel_y=1.5))
    blade = dg.batch_diff(blade, cuts)
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, blade])


def build_b4_it05() -> mf.Manifold:
    """
    B4_AbyssalBone IT05 (`crisp_coral_lattice_and_separated_tendrils`):
      Pushes B4 from 6.7 -> 7.5+ by directly curing all 3 IT04 Blind Showdown defects:
        1. Kills fused striated blade fin -> DELICATE, SEPARATED MULTI-BRANCH CORAL TENDRILS
           with genuine open light-passing air gaps curving gracefully up the lower right blade!
        2. Flatter, crisper horizontal-flared trabecular coral crossguard (`taubin_steps=2`,
           tight `blend_k=2.2`, crisp bone septa, 15 fine trabecular cells + bilateral carved
           skeletal ridges) — eliminates metaball softness!
        3. Deeply undercut sharp skeletal vertebra rings & open lateral bone-rib strut windows
           flanking the grip spine (no smooth bumps)!
    """
    bp = load_blueprint_interp("B4_AbyssalBone")

    # STAGE 1: Build Pommel Heel SDF and Trabecular Crossguard SDF SEPARATELY so neither island is dropped!
    pom_curves = [
        (dg.sample_bezier_3d([1.0, 0.0, 48.0], [-6.0, 0.0, 30.0], [-33.0, 0.0, 21.0], [-24.0, 0.0, 4.0], 18), np.linspace(12.2, 4.6, 18)),
        (dg.sample_bezier_3d([4.0, 0.0, 46.0], [14.0, 0.0, 34.0], [22.0, 0.0, 26.0], [25.0, 0.0, 19.0], 14), np.linspace(6.4, 2.6, 14)),
        (dg.sample_bezier_3d([-16.0, 0.0, 20.0], [-2.0, 0.0, 16.0], [12.0, 0.0, 16.0], [22.0, 0.0, 18.5], 14), np.linspace(5.8, 2.6, 14)),
    ]
    guard_curves = [
        (dg.sample_bezier_3d([-2.0, 0.0, 166.0], [-18.0, 0.0, 166.0], [-36.0, 0.0, 162.0], [-52.5, 0.0, 154.0], 18), np.linspace(6.4, 2.6, 18)),
        (dg.sample_bezier_3d([-4.0, 0.0, 146.0], [-20.0, 0.0, 143.0], [-36.0, 0.0, 143.0], [-50.5, 0.0, 147.0], 18), np.linspace(5.6, 2.4, 18)),
        (dg.sample_bezier_3d([-14.0, 0.0, 156.0], [-28.0, 0.0, 154.5], [-42.0, 0.0, 152.5], [-50.5, 0.0, 150.5], 14), np.linspace(3.8, 2.2, 14)),
        (dg.sample_bezier_3d([4.0, 0.0, 186.0], [22.0, 0.0, 195.0], [42.0, 0.0, 203.0], [59.5, 0.0, 202.0], 18), np.linspace(6.8, 2.6, 18)),
        (dg.sample_bezier_3d([6.0, 0.0, 159.0], [22.0, 0.0, 167.0], [40.0, 0.0, 178.0], [56.5, 0.0, 191.0], 18), np.linspace(5.8, 2.4, 18)),
        (dg.sample_bezier_3d([16.0, 0.0, 174.0], [30.0, 0.0, 182.0], [44.0, 0.0, 190.5], [55.5, 0.0, 196.5], 14), np.linspace(4.0, 2.2, 14)),
        (np.array([[2.0, 0.0, 146.0], [0.0, 0.0, 171.0], [2.0, 0.0, 196.0]]), np.array([11.8, 12.8, 10.4])),
    ]
    guard_pores = [
        (-13.0, 0.0, 159.5, 3.0, 24.0, 3.2), (-14.0, 0.0, 150.0, 2.9, 24.0, 3.0),
        (-25.5, 0.0, 158.0, 3.3, 24.0, 3.3), (-26.0, 0.0, 149.0, 3.1, 24.0, 3.1),
        (-38.0, 0.0, 154.5, 3.2, 24.0, 3.4), (-46.5, 0.0, 150.5, 2.2, 24.0, 2.4),
        (15.5, 0.0, 180.5, 3.5, 24.0, 3.8), (17.0, 0.0, 169.5, 3.1, 24.0, 3.4),
        (28.5, 0.0, 188.0, 3.5, 24.0, 3.6), (30.0, 0.0, 177.0, 3.1, 24.0, 3.3),
        (42.5, 0.0, 194.0, 3.4, 24.0, 3.5), (51.0, 0.0, 196.5, 2.4, 24.0, 2.4),
        (0.5, 0.0, 170.0, 3.2, 24.0, 4.4),
    ]
    organic_pom = dg.build_smax_organic_skeleton(
        pom_curves, blend_k=2.4, pores_xyzr=[(6.5, 0.0, 25.0, 4.0, 24.0, 4.4)], pore_k=1.0,
        flute_amp=0.0, flute_freq=0.0, edge_length=0.86, taubin_steps=2, max_tris=45_000,
    )
    organic_guard = dg.build_smax_organic_skeleton(
        guard_curves, blend_k=2.2, pores_xyzr=guard_pores, pore_k=1.0,
        flute_amp=0.0, flute_freq=0.0, edge_length=0.86, taubin_steps=2, max_tris=120_000,
    )
    organic_guard_pom = dg.batch_union([organic_pom, organic_guard])

    # STAGE 2: CRISP NON-SDF FULL-MASS UNDERCUT SKELETAL VERTEBRAE GRIP w/ OPEN LATERAL STRUT WINDOWS!
    crisp: list[mf.Manifold] = []
    # Flaring internal faceted spinal column overlapping deeply into both pommel (Z=32) & guard (Z=162)!
    spine_c = dg.DaggerGripCarrier(
        32.0, 162.0, rx_mid=9.8, ry_mid=9.4, waist_pinch=0.0,
        rx_fn=lambda s: 9.4 + 2.6 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 9.0 + 2.2 * ((2.0 * s - 1.0) ** 2),
        curve_x_fn=lambda s: bp["cx"](32.0 + s * 130.0),
    )
    crisp.append(spine_c.build_core_manifold(n_theta=48, n_z=56, flute_count=10, flute_depth=0.95))

    # 7 Deeply Undercut Faceted Vertebra Rings + Open Lateral Bone-Rib Strut Windows flanking BOTH sides!
    for k in range(7):
        sk = 0.08 + k * 0.138
        zk = 38.0 + sk * 118.0
        cxk = float(bp["cx"](zk))
        # Sharp double-flanged hourglass bone vertebra (razor crisp undercut in matte clay!)
        v_seg = dg.revolve_profile_rz(
            [(0.0, -7.2), (9.8, -7.2), (13.8, -4.6), (10.2, 0.0), (14.2, 4.6), (9.8, 7.2), (0.0, 7.2)],
            segs=10, scale_x=1.08, scale_y=0.90,
        ).translate([cxk, 0.0, zk])
        # Open lateral bone-rib strut arching outward on RIGHT & LEFT creating genuine porous side windows!
        rib_r = dg.sample_bezier_3d(
            [cxk + 8.0, 0.0, zk - 6.5], [cxk + 18.2, 0.0, zk - 1.5],
            [cxk + 19.0, 0.0, zk + 3.0], [cxk + 9.5, 0.0, zk + 7.5], 16,
        )
        rib_l = dg.sample_bezier_3d(
            [cxk - 8.0, 0.0, zk - 6.5], [cxk - 16.8, 0.0, zk - 1.5],
            [cxk - 17.4, 0.0, zk + 3.0], [cxk - 8.8, 0.0, zk + 7.5], 16,
        )
        crisp.extend([
            v_seg,
            dg.sweep_3d_sculpted_arm(rib_r, np.linspace(2.4, 1.0, 16), np.linspace(3.0, 1.1, 16), profile="gothic_keel"),
            dg.sweep_3d_sculpted_arm(rib_l, np.linspace(2.2, 0.9, 16), np.linspace(2.6, 1.0, 16), profile="gothic_keel"),
        ])

    # Crisp bone carinae ridges & razor bone tips across pommel and guard!
    for pts, r0, r1 in (
        (dg.sample_bezier_3d([-28.0, 0.0, 20.0], [-34.5, 0.0, 14.0], [-29.0, 0.0, 5.0], [-23.5, 0.0, 0.3], 22), 5.0, 0.60),
        (dg.sample_bezier_3d([19.0, 0.0, 20.0], [23.5, 0.0, 19.0], [26.0, 0.0, 17.5], [27.0, 0.0, 15.5], 14), 3.0, 0.55),
        (dg.sample_bezier_3d([-45.0, 0.0, 156.0], [-51.0, 0.0, 152.5], [-54.5, 0.0, 148.0], [-55.0, 0.0, 141.5], 18), 3.0, 0.50),
        (dg.sample_bezier_3d([-44.0, 0.0, 162.0], [-50.0, 0.0, 163.0], [-54.0, 0.0, 161.0], [-55.5, 0.0, 156.5], 16), 2.5, 0.50),
        (dg.sample_bezier_3d([50.0, 0.0, 202.0], [57.0, 0.0, 205.5], [61.5, 0.0, 204.5], [62.5, 0.0, 198.5], 18), 3.2, 0.50),
        (dg.sample_bezier_3d([49.0, 0.0, 188.0], [56.0, 0.0, 192.5], [60.5, 0.0, 193.5], [62.0, 0.0, 190.0], 16), 2.6, 0.50),
    ):
        crisp.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(r0, r1, len(pts)), np.linspace(r0 * 0.88, r1, len(pts)), profile="gothic_keel"))

    for sy in (+1.0, -1.0):
        for pts_c in (
            dg.sample_bezier_3d([-4.0, sy * 8.8, 165.0], [-22.0, sy * 7.0, 164.0], [-38.0, sy * 5.0, 159.0], [-51.0, sy * 1.6, 151.0], 22),
            dg.sample_bezier_3d([4.0, sy * 9.0, 184.0], [22.0, sy * 7.4, 194.0], [40.0, sy * 5.2, 201.0], [56.0, sy * 1.8, 200.0], 22),
            dg.sample_bezier_3d([6.0, sy * 8.6, 161.0], [22.0, sy * 7.0, 170.0], [38.0, sy * 4.8, 180.0], [52.0, sy * 1.6, 190.0], 20),
        ):
            crisp.append(dg.sweep_3d_sculpted_arm(pts_c, np.linspace(2.2, 0.60, len(pts_c)), np.linspace(2.0, 0.55, len(pts_c)), profile="gothic_keel"))

    # DELICATE, SEPARATED MULTI-BRANCH CORAL TENDRILS W/ GENUINE OPEN AIR GAPS (kills fused blade fin!)
    # Each tendril arches OUTWARD leaving open negative space between the blade edge and the coral vine!
    for pts, r0, r1 in (
        # Outer arching coral vine leaving a 4–6mm open air channel beside the right blade edge (`Z=190..286`)!
        (dg.sample_bezier_3d([22.0, 0.0, 194.0], [32.0, 0.0, 214.0], [28.0, 0.0, 246.0], [16.5, 0.0, 274.0], 26), 3.0, 0.65),
        # Upper separate coral branch re-anchoring cleanly at Z=248 -> arcing out to Z=294!
        (dg.sample_bezier_3d([20.5, 0.0, 246.0], [28.5, 0.0, 260.0], [26.0, 0.0, 278.0], [17.0, 0.0, 294.0], 22), 2.3, 0.55),
        # Outward curling secondary coral spurs sprouting off the arching vine (airy delicate tines!)
        (dg.sample_bezier_3d([30.0, 0.0, 216.0], [36.5, 0.0, 224.0], [37.5, 0.0, 234.0], [33.0, 0.0, 242.0], 16), 2.0, 0.45),
        (dg.sample_bezier_3d([27.5, 0.0, 242.0], [33.5, 0.0, 252.0], [33.0, 0.0, 262.0], [28.5, 0.0, 270.0], 16), 1.8, 0.45),
        # Cross-bridge trabecular strut tying the outer coral vine back into the blade root at Z=224 (makes 2 open windows!)
        (dg.sample_bezier_3d([19.0, 0.0, 222.0], [24.0, 0.0, 224.0], [29.0, 0.0, 226.0], [30.5, 0.0, 226.0], 10), 1.7, 1.5),
        # Left arching openwork coral claw beside lower left blade edge (`Z=186..240`)
        (dg.sample_bezier_3d([-18.0, 0.0, 186.0], [-26.0, 0.0, 204.0], [-24.0, 0.0, 222.0], [-18.0, 0.0, 238.0], 20), 2.4, 0.55),
        # Delicate surface bone veins wrapping cleanly onto blade forte cheeks
        (dg.sample_bezier_3d([14.0, 5.4, 198.0], [12.0, 5.6, 224.0], [6.0, 4.4, 248.0], [2.0, 1.8, 270.0], 20), 1.9, 0.50),
        (dg.sample_bezier_3d([14.0, -5.4, 198.0], [12.0, -5.6, 224.0], [6.0, -4.4, 248.0], [2.0, -1.8, 270.0], 20), 1.9, 0.50),
    ):
        crisp.append(dg.sweep_3d_sculpted_arm(pts, np.linspace(r0, r1, len(pts)), np.linspace(r0 * 0.9, r1, len(pts)), profile="gothic_keel"))

    # STAGE 3: Razor-Crisp Blueprint-Locked Serpentine Hollow-Ground Blade (`Z=192..405`)
    z_bl0, bl_len = 192.0, 213.0

    def abyssal_prof(u: float):
        z = z_bl0 + u * bl_len
        xl = float(bp["x_left"](z))
        xr = float(bp["x_right"](z))
        if u < 0.09:
            t = u / 0.09
            xl = -19.5 * (1.0 - t) + float(bp["x_left"](z_bl0 + 0.09 * bl_len)) * t
            xr = +22.5 * (1.0 - t) + float(bp["x_right"](z_bl0 + 0.09 * bl_len)) * t
        if u > 0.96:
            t = (u - 0.96) / 0.04
            xm = 0.5 * (xl + xr)
            hw = max(0.6, 0.5 * (xr - xl) * (1.0 - t) + 0.6 * t)
            xl, xr = xm - hw, xm + hw
        cx = 0.5 * (xl + xr)
        ht = 7.4 * (1.0 - 0.62 * (u ** 1.05))
        if 0.14 < u < 0.85:
            tf = (u - 0.14) / 0.71
            fw = 0.30 * (1.0 - 0.25 * tf)
            fd = 0.48 * (math.sin(math.pi * tf) ** 0.58)
        else:
            fw, fd = 0.0, 0.0
        return xl, xr, cx + 0.18 * (xr - xl), ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, abyssal_prof, section_kind="hollow_ground", n_steps=128, hollow_k=0.46)
    return dg.batch_union([organic_guard_pom, *crisp, blade])


BUILDERS: Dict[str, Dict[str, Callable[[], mf.Manifold]]] = {
    "B1_Cathedral": {
        "IT01": build_b1_it01,
        "IT02": build_b1_it02,
        "IT03_A": build_b1_it03_a,
        "IT03_B": build_b1_it03_b,
        "IT04": build_b1_it04,
        "IT05": build_b1_it05,
    },
    "B4_AbyssalBone": {
        "IT01": build_b4_it01,
        "IT02": build_b4_it02,
        "IT03_A": build_b4_it03_a,
        "IT03_B": build_b4_it03_b,
        "IT04": build_b4_it04,
        "IT05": build_b4_it05,
    },
}


def run_candidates(
    specs: List[Tuple[str, str, str]],
    samples: int = 36,
) -> Dict[str, Dict[str, Any]]:
    """
    Build, QA, batch-render on RTX 3090 OPTIX, and CV-diff a list of `(asset_id, cand_id, builder_key)` specs.
    """
    paths = get_paths()
    dag_dir = paths["dag_dir"]
    old_lab = paths["old_lab"]

    render_jobs: List[Dict[str, Any]] = []
    meta: Dict[str, Dict[str, Any]] = {}

    for asset_id, cand_id, bkey in specs:
        t0 = time.perf_counter()
        out_dir = dag_dir / asset_id / cand_id
        out_dir.mkdir(parents=True, exist_ok=True)
        stl_p = out_dir / f"{asset_id}_{cand_id}.stl"
        m = BUILDERS[asset_id][bkey]()
        export_manifold_stl(m, stl_p, keep_largest_island=True, max_tris=440_000)
        qa = audit_prop_stl(stl_p, height_range_mm=(260.0, 520.0), max_width_mm=220.0, min_depth_mm=10.0)
        dt = time.perf_counter() - t0
        print(
            f"  [{asset_id}/{cand_id}] {dt:.1f}s | {qa['dims_mm'][0]}x{qa['dims_mm'][1]}x{qa['dims_mm'][2]}mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}"
        )

        audit_png = out_dir / f"{asset_id}_{cand_id}_Audit3P.png"
        hero_png = out_dir / f"{asset_id}_{cand_id}_Hero.png"
        render_jobs.append({"stl": str(stl_p), "out": str(audit_png), "preset": "weapon_audit", "width": 1560, "height": 820, "samples": samples})
        render_jobs.append({"stl": str(stl_p), "out": str(hero_png), "preset": "weapon_hero", "width": 660, "height": 880, "samples": samples})

        meta[f"{asset_id}/{cand_id}"] = {
            "asset_id": asset_id,
            "cand_id": cand_id,
            "stl": str(stl_p),
            "audit_png": str(audit_png),
            "hero_png": str(hero_png),
            "out_dir": str(out_dir),
            "qa": qa,
        }

    tr = time.perf_counter()
    print(f"  [Cycles OPTIX] Rendering {len(render_jobs)} views in 1 Blender process...")
    render_weapon_batch(render_jobs, samples=samples)
    print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    # Compute exact zero-quota CV diff & relief contrast for every candidate
    for key, info in meta.items():
        asset_id = info["asset_id"]
        cand_id = info["cand_id"]
        tcfg = TARGET_META[asset_id]
        concept_p = old_lab / tcfg["concept_rel"][0] / tcfg["concept_rel"][1]
        diff_p = Path(info["out_dir"]) / f"{asset_id}_{cand_id}_diff.jpg"
        cv = compare_stl_to_concept(
            Path(info["stl"]),
            concept_p,
            flip_v=tcfg["flip_v"],
            clay_render_path=Path(info["audit_png"]),
            out_diff_img=diff_p,
            title=f"AUTOLAB {cand_id} — {asset_id}",
            allow_mirror_x=False,
        )
        info["cv"] = cv
        info["diff_png"] = str(diff_p)
        rb = cv["regional_width_bias"]
        print(
            f"  [CV {key}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | "
            f"Chamf={cv['chamfer_dist_pct']:.2f}% | W-MAE={cv['width_profile_mae']:.3f} | "
            f"Relief={cv['relief_contrast']} | CV={cv['composite_cv_score']:.1f} | "
            f"Bias[Q1={rb['Q1_Bottom_0_25']*100:+.1f} Q2={rb['Q2_LowerMid_25_50']*100:+.1f} "
            f"Q3={rb['Q3_UpperMid_50_75']*100:+.1f} Q4={rb['Q4_Top_75_100']*100:+.1f}]"
        )
        (Path(info["out_dir"]) / f"{asset_id}_{cand_id}_meta.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--iter", required=True, help="Iteration code e.g. IT01, IT02, IT03, IT04")
    ap.add_argument("--samples", type=int, default=32)
    args = ap.parse_args()

    it = args.iter.upper()
    specs = []
    for aid in ("B1_Cathedral", "B4_AbyssalBone"):
        for bkey in BUILDERS[aid]:
            if bkey == it or bkey.startswith(f"{it}_"):
                specs.append((aid, bkey, bkey))
    if not specs:
        raise ValueError(f"No builders found for {it}")
    run_candidates(specs, samples=args.samples)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
