#!/usr/bin/env python3
"""
AutoLab V4 Organic & Figurative Foundry (`v4_foundry.py`)
=========================================================
Zero-Tripo, 100% watertight hybrid CAD builders combining:
  - `cosplaydad.cad.parts.organic_sculpt` (fine tight-blend implicit SDF anatomy)
  - `cosplaydad.cad.parts.v3_museum` (crisp analytical forged metalwork, Voronoi peen
    plates, taut shingle leather, organic oak wood, flat-beveled Dwarven/Norse braid)
  - `dagger_geometry` (razor-beveled blades, lofts, revolves, exact boolean fusion)

Three distinct organic/figurative collector props driven to >= 9.0/10 (Weta blind rubric):
  1. `O1_Dragon_Crossguard_Dagger`      (460 mm, forged bronze)
  2. `O2_Wolf_Pommel_Norse_Hammer`      (700 mm, forged steel + bronze relief)
  3. `O3_Antler_Bone_Druid_Staff_Head`  (540 mm, aged bone + bronze)
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np

_ROOT = Path(__file__).resolve().parents[3]
_DAGGER_LAB = _ROOT / "labs" / "active" / "dagger_forge_lab"
_THIS_DIR = Path(__file__).resolve().parent
for _p in (_ROOT, _DAGGER_LAB, _THIS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dagger_geometry as dg
from cosplaydad.cad.parts import organic_sculpt as osc
from cosplaydad.cad.parts import v3_museum as v3m
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    audit_prop_stl,
    compare_stl_to_concept,
    compose_blind_ab_sheet,
    export_manifold_stl,
)
from organic_studio_render import render_organic_batch


def get_paths() -> Dict[str, Path]:
    out = find_drive_root() / "06_Parametric_Suites" / "13_AutoLab_V4_Organic_Sculpt"
    out.mkdir(parents=True, exist_ok=True)
    return {
        "root": out,
        "concepts": out / "00_Concepts",
        "blueprints": out / "00_Blueprints",
        "props": out / "01_Props",
        "ablation": out / "02_Ablations",
        "reports": out / "04_Reports",
        "ledger": out / "autolab_v4_ledger.jsonl",
    }


def _oct_ring_x(x: float, ry: float, rz: float, zc: float, ch: float = 0.28) -> np.ndarray:
    """Flat-topped octagonal ring perpendicular to X axis for Norse hammer polls."""
    cy, cz = ry * (1.0 - ch), rz * (1.0 - ch)
    return np.array([
        [x, -cy, zc - rz], [x, cy, zc - rz],
        [x, ry, zc - cz], [x, ry, zc + cz],
        [x, cy, zc + rz], [x, -cy, zc + rz],
        [x, -ry, zc + cz], [x, -ry, zc - cz],
    ], dtype=np.float64)


def _load_bp_width(name: str):
    bp_p = get_paths()["blueprints"] / f"{name}_blueprint.json"
    bp = json.loads(bp_p.read_text(encoding="utf-8"))
    zs = np.array([s["z_mm"] for s in bp["stations"]], dtype=np.float64)
    ws = np.array([s["width_mm"] for s in bp["stations"]], dtype=np.float64)
    return lambda z: float(np.interp(z, zs, ws)), bp


# ==============================================================================
# PROP 1: O1_DRAGON_CROSSGUARD_DAGGER (460 mm, tight-blend dragons + forged blade)
# ==============================================================================
def build_o1_dragon_dagger_r1() -> mf.Manifold:
    """Round 1 baseline: blueprint-locked blade & ricasso + twin tight-blend roaring dragons + claw crystal pommel."""
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    # 1. Dragon-Claw Pommel clasping faceted teardrop crystal (`Z = 0..56`)
    pommel = osc.build_dragon_claw_pommel(z_base=0.0, collar_r=17.5, orb_r=15.5, n_claws=4, mode="tight_sdf", edge_length=0.95)
    # Tight bottom & top molded collars with goldsmith beads (`Z = 50..66` and `Z = 145..163`)
    col_bot = v3m.build_beaded_collar_ring(0.0, 58.0, rx=18.2, ry=15.6, half_h=8.5, n_beads=16, bead_r=1.8)
    col_top = v3m.build_beaded_collar_ring(0.0, 154.0, rx=20.2, ry=17.2, half_h=9.0, n_beads=16, bead_r=1.9)
    # Continuous hidden steel tang core guaranteeing monolithic fusion pommel -> grip -> hub -> blade!
    tang = dg.revolve_profile_rz([(0.0, 38.0), (11.5, 38.0), (12.5, 206.0), (0.0, 206.0)], segs=24, scale_x=1.0, scale_y=0.72)

    # 2. Waisted Taut Leather-Shingle Grip (`Z = 62..148`, centerline rivets!)
    gc = dg.DaggerGripCarrier(
        62.0, 148.0, rx_mid=18.2, ry_mid=14.6, waist_pinch=0.0,
        rx_fn=lambda s: 16.0 + 3.6 * np.sin(np.pi * s) + 1.2 * np.maximum(0.0, (s - 0.72) / 0.28),
        ry_fn=lambda s: 13.0 + 2.8 * np.sin(np.pi * s) + 0.9 * np.maximum(0.0, (s - 0.72) / 0.28),
    )
    grip = v3m.build_mirrored_shingle_leather_grip(
        gc, n_wraps_per_half=4.0, shingle_step_mm=1.15, mirrored_halves=True, n_theta=140, n_z=120, z_margin_mm=1.0
    )
    # Crisp analytical centerline rivets down front/back of grip (matches concept!)
    grip_rivs: List[mf.Manifold] = []
    for zr in np.linspace(76.0, 134.0, 5):
        _, ry_a, _ = gc.radii_and_cx(np.array([float(zr)]))
        for sy in (+1.0, -1.0):
            grip_rivs.append(osc.build_analytical_dome_rivet(0.0, float(ry_a[0]) - 0.1, float(zr), sy=sy, radius=2.1, height=1.8, segs=12))

    # 3. Central Flat-Front Regular Octagonal Hub (`Z = 158..208`, W~46mm) + Recessed Rune Ring + Faceted Gem Boss!
    zc_hub = 183.0
    hub_r = 25.0
    oct_pts = [(hub_r * math.cos(math.radians(22.5 + 45.0 * k)), zc_hub + hub_r * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    hub_body = dg.make_beveled_xz_cutter(oct_pts, half_depth_y=17.8, bevel_out=-2.4, bevel_y=2.8)
    hub_rec = mf.Manifold.cylinder(4.8, 17.5, 15.2, circular_segments=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 19.6, zc_hub])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec)])
    hub_gem = dg.revolve_profile_rz(
        [(0, -21.2), (8.2, -21.2), (12.8, -16.8), (12.8, 16.8), (8.2, 21.2), (0, 21.2)], segs=8
    ).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    # Top diamond collar finial overlapping base of blade (`Z = 200..226`)
    hub_finial = dg.make_beveled_xz_cutter([(-17.0, 200.0), (17.0, 200.0), (0.0, 228.0)], half_depth_y=13.5, bevel_out=-1.8, bevel_y=2.2)

    # 4. Twin Roaring Sculpted Dragon Heads (emerging left & right to x = ±105 mm!)
    dragon_r = osc.build_dragon_head_assembly(
        scale=0.90, mode="tight_sdf", crisp_overlays=True, edge_length=0.95, taubin_steps=2, jaw_open_deg=24.0, horn_sweep_z=30.0
    ).rotate([0.0, -4.0, 0.0]).translate([28.0, 0.0, 182.0])
    dragon_l = dg.mirror_x(dragon_r)

    # 5. Sleek Double-Edged Diamond-Fullered Forged Blade with Flared Ricasso Shoulders (`Z = 198..460`)!
    zs_bl = np.linspace(198.0, 460.0, 56)
    rings_bl: List[np.ndarray] = []
    for z in zs_bl:
        zf = float(z)
        if zf < 228.0:
            # Ricasso root hidden cleanly inside hub finial
            hw = 21.0 + 0.25 * (zf - 198.0)
        elif zf <= 248.0:
            # Flared ricasso wing shoulders peaking at x = ±29.2 at Z = 241.5!
            u = (zf - 228.0) / 20.0
            hw = 28.5 * (1.0 - 0.14 * abs(zf - 241.5) / 13.5)
            hw = max(22.5, min(29.8, hw + (29.8 - 22.5) * math.sin(math.pi * min(1.0, u)) * 0.6))
        else:
            hw = max(0.8, 0.5 * w_fn(zf))
        if zf > 456.0:
            hw = max(0.55, hw * (460.0 - zf) / 4.0)
        s = (zf - 198.0) / (460.0 - 198.0)
        ht = 10.6 * (1.0 - 0.72 * (s ** 1.15)) + 0.9
        # Deep crisp U-channel fuller running Z=248..406
        f_w = 0.28 if 246.0 <= zf <= 410.0 else 0.0
        f_d = 0.42 * math.sin(math.pi * (zf - 246.0) / 164.0) ** 0.45 if 246.0 <= zf <= 410.0 else 0.0
        sec = dg._blade_section_2d("hex_fuller", -hw, hw, 0.0, half_thick=ht, edge_half_t=0.85, fuller_w_frac=f_w, fuller_d_frac=f_d)
        rings_bl.append(np.column_stack([sec[:, 0], sec[:, 1], np.full(len(sec), zf)]))
    blade = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade")

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[dragon_r, dragon_l, pommel],
        analytical_metal_parts=[tang, col_bot, grip, *grip_rivs, col_top, hub_shell, hub_gem, hub_finial, blade],
    )


# ==============================================================================
# PROP 2: O2_WOLF_POMMEL_NORSE_HAMMER (700 mm, Fenrir wolf + hammered Norse head)
# ==============================================================================
def build_o2_wolf_hammer_r1() -> mf.Manifold:
    """Round 1 baseline: Fenrir wolf pommel + braided collars + oak/leather shaft + massive hammered Norse head w/ wolf medallions & top spike."""
    # 1. Sculpted Fenrir Wolf-Head Pommel pointing straight DOWN (`Z = 0..136`, snout at Z=0, ears at Z=132!)
    wolf_pom = osc.build_wolf_head_assembly(
        scale=1.42, mode="tight_sdf", crisp_overlays=True, edge_length=1.15, taubin_steps=2, jaw_open_deg=20.0
    ).rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, 114.0])
    # Seat neck cleanly into lower braided collar at Z = 132..158
    col_bot = v3m.build_beaded_collar_ring(0.0, 134.0, rx=28.5, ry=24.5, half_h=12.0, n_beads=16, bead_r=2.2)

    # 2. Inner sturdy shaft core + Taut Leather-Wrapped Lower Grip (`Z = 148..298`)
    haft_core = dg.revolve_profile_rz([(0.0, 128.0), (24.0, 128.0), (24.0, 488.0), (0.0, 488.0)], segs=48, scale_x=1.0, scale_y=0.88)
    gc = dg.DaggerGripCarrier(150.0, 296.0, rx_mid=25.8, ry_mid=22.4, waist_pinch=0.02)
    grip_wrap = v3m.build_mirrored_shingle_leather_grip(
        gc, n_wraps_per_half=3.5, shingle_step_mm=1.35, mirrored_halves=False, add_center_x_stitches=False, n_theta=140, n_z=120
    )

    # 3. Mid & Upper Flanged Braided Norse Collars (`Z = 294..322` and `Z = 446..478`)
    col_mid = v3m.build_beaded_collar_ring(0.0, 308.0, rx=29.2, ry=25.2, half_h=14.0, n_beads=18, bead_r=2.3)
    col_top = v3m.build_beaded_collar_ring(0.0, 462.0, rx=30.0, ry=26.0, half_h=16.0, n_beads=18, bead_r=2.4)

    # 4. Organic Non-Periodic Carved Oak Mid-Shaft (`Z = 318..452`, ZERO machined flutes!)
    oak_mid = v3m.build_organic_oak_wood_shaft(318.0, 452.0, rx=24.8, ry=21.8, grain_depth_mm=1.15, n_theta=136, n_z=44, seed=29)

    # 5. Massive Forged Norse Hammer Head (`Z = 480..620`, spanning `X = -175..+175`!)
    zc_h = 552.0
    # Center concave-waisted armored block (`|X| = 0..136`, concave cheek sweep matching concept!)
    head_poly = [
        (-134.0, 486.0), (-78.0, 486.0), (-42.0, 504.0), (42.0, 504.0), (78.0, 486.0), (134.0, 486.0),
        (134.0, 616.0), (78.0, 616.0), (42.0, 598.0), (-42.0, 598.0), (-78.0, 616.0), (-134.0, 616.0),
    ]
    head_block = dg.make_beveled_xz_cutter(head_poly, half_depth_y=46.0, bevel_out=-4.2, bevel_y=5.0)
    # Central vertical socket spine pillar (`X = ±13`)
    spine_rib = dg.make_beveled_xz_cutter([(-13.5, 480.0), (13.5, 480.0), (13.5, 622.0), (-13.5, 622.0)], half_depth_y=50.5, bevel_out=-2.4, bevel_y=2.8)

    # Recessed cheek shadow pockets (`|X| = 18..82`) holding Voronoi forged hammer-peen plates + wolf medallions!
    cuts: List[mf.Manifold] = []
    ornaments: List[mf.Manifold] = []
    for sx in (+1.0, -1.0):
        x0_p, x1_p = (20.0, 82.0) if sx > 0 else (-82.0, -20.0)
        p_poly = [
            (x0_p, 512.0), (x1_p, 496.0), (x1_p, 606.0), (x0_p, 590.0),
        ] if sx > 0 else [
            (x1_p, 512.0), (x0_p, 496.0), (x0_p, 606.0), (x1_p, 590.0),
        ]
        # Deep pocket recess cutter on ±Y
        pc = mf.Manifold.extrude(mf.CrossSection([p_poly]), 8.5).rotate([90.0, 0.0, 0.0]).translate([0.0, 50.0, 0.0])
        cuts.extend([pc, dg.mirror_y(pc)])
        # Vertical outer Norse braided strapwork pocket (`|X| = 88..126`)
        xb0, xb1 = (89.0, 125.0) if sx > 0 else (-125.0, -89.0)
        bc = mf.Manifold.cube([36.0, 9.0, 108.0], center=True).translate([0.5 * (xb0 + xb1), 46.5, zc_h])
        cuts.extend([bc, dg.mirror_y(bc)])

        for sy in (+1.0, -1.0):
            # Voronoi forged iron hammer-peen floor inside wolf pocket!
            ornaments.append(
                v3m.build_forged_hammer_peen_plate(
                    p_poly, y_back=32.0, y_front=41.8, sy=sy, dimple_depth_mm=0.68, cell_mm=8.8, step_mm=2.2, seed=int(41 + sx * 3 + sy)
                )
            )
            # Bold vertical flat-beveled Norse braid panel (`|X| = 89..125`) + frame & corner dome rivets!
            ornaments.append(
                v3m.build_chiseled_dwarven_plait_panel(
                    xb0 + 1.5, xb1 - 1.5, z_center=zc_h, half_h=52.0, y_base=43.8, sy=sy,
                    n_strands=2, n_cycles=2.5, weave_amp_mm=1.8, ribbon_w=5.2, ribbon_thk=3.2,
                    profile="beveled_bar", orientation="vertical", add_frame_and_rivets=True,
                )
            )
            # Corner dome rivets around wolf cheek plate
            for rx, rz in ((x0_p + 4.0 * sx, 518.0), (x1_p - 4.0 * sx, 504.0), (x1_p - 4.0 * sx, 598.0), (x0_p + 4.0 * sx, 584.0)):
                ornaments.append(osc.build_analytical_dome_rivet(rx, 46.0, rz, sy=sy, radius=3.0, height=2.6, segs=12))

    # Sculpted High-Relief Wolf-Head Cheek Medallions (facing outward ±X on BOTH ±Y faces!)
    wolf_med_raw = osc.build_dragon_head_assembly(scale=0.35, mode="tight_sdf", crisp_overlays=False, edge_length=1.1, taubin_steps=1)
    # Build an actual sleek snarling wolf cheek relief medallion using `build_wolf_head_assembly` rotated into profile!
    wolf_cheek_base = osc.build_wolf_head_assembly(
        scale=0.46, mode="tight_sdf", crisp_overlays=True, edge_length=1.1, taubin_steps=2, jaw_open_deg=18.0
    ).scale([0.92, 0.50, 0.92]).rotate([0.0, 90.0, 0.0]).rotate([90.0, 0.0, 0.0])
    # Orient snout pointing outward (+X) and crown/ears UP (+Z) on front (+Y) face!
    # In local wolf frame: snout is +Z, face front is -Y, ears point -Z/+Y.
    # Rotate around Y +90 -> snout +X; rotate around X -90 -> face front -Z? Let's use explicit clean matrix:
    # We want local +Z (snout) -> world +X, local -Y (face) -> world +Y, local +X (width) -> world +Z!
    wolf_relief_r = osc.build_wolf_head_assembly(
        scale=0.48, mode="tight_sdf", crisp_overlays=True, edge_length=1.15, taubin_steps=2, jaw_open_deg=20.0
    ).scale([0.85, 0.58, 0.88]).rotate([-90.0, 0.0, 0.0]).rotate([0.0, 0.0, -90.0]).translate([36.0, 44.5, zc_h - 1.0])
    wolf_reliefs = [
        wolf_relief_r,
        dg.mirror_x(wolf_relief_r),
        dg.mirror_y(wolf_relief_r),
        dg.mirror_x(dg.mirror_y(wolf_relief_r)),
    ]

    # Heavy Stepped Octagonal Forged Hammer Strike Caps (`|X| = 132..175 mm`)!
    cap_rings_r = [
        _oct_ring_x(126.0, 44.0, 56.0, zc_h, ch=0.28),
        _oct_ring_x(138.0, 44.0, 56.0, zc_h, ch=0.28),
        _oct_ring_x(142.0, 39.5, 49.0, zc_h, ch=0.28),  # deep forged neck waist!
        _oct_ring_x(149.0, 39.5, 49.0, zc_h, ch=0.28),
        _oct_ring_x(154.0, 47.0, 62.0, zc_h, ch=0.30),  # flared heavy octagonal strike face
        _oct_ring_x(168.0, 47.0, 62.0, zc_h, ch=0.30),
        _oct_ring_x(174.5, 39.0, 53.0, zc_h, ch=0.30),  # forged chamfered impact crown
    ]
    poll_r = dg.loft_rings_manifold(cap_rings_r, cap_ends=True, name="hammer_poll_r")

    # 6. Top Crown Forged Spear-Spike Finial (`Z = 602..700`)!
    spike_col = dg.revolve_profile_rz(
        [(0, 598), (26.0, 598), (26.0, 616), (22.0, 620), (24.5, 628), (18.0, 634), (0, 634)], segs=8
    ).rotate([0, 0, 22.5])
    spike_blade = dg.loft_rings_manifold([
        np.array([[-17.0, 0.0, 630.0], [0.0, -14.5, 630.0], [17.0, 0.0, 630.0], [0.0, 14.5, 630.0]]),
        np.array([[-21.5, 0.0, 642.0], [0.0, -17.5, 642.0], [21.5, 0.0, 642.0], [0.0, 17.5, 642.0]]),
        np.array([[-0.8, 0.0, 700.0], [0.0, -0.8, 700.0], [0.8, 0.0, 700.0], [0.0, 0.8, 700.0]]),
    ], cap_ends=True, name="crown_spike")

    head_carved = dg.batch_diff(head_block, cuts)
    return osc.fuse_organic_with_forged_metal(
        organic_parts=[wolf_pom, *wolf_reliefs],
        analytical_metal_parts=[
            col_bot, haft_core, grip_wrap, col_mid, oak_mid, col_top,
            head_carved, spine_rib, *ornaments, poll_r, dg.mirror_x(poll_r), spike_col, spike_blade,
        ],
    )


# ==============================================================================
# PROP 3: O3_ANTLER_BONE_DRUID_STAFF_HEAD (540 mm, stag skull + twisting antlers + spirit crystal)
# ==============================================================================
def build_o3_druid_staff_r1() -> mf.Manifold:
    """Round 1 baseline: oak/leather socket + riveted bronze cradle + stag skull + twisting multi-tine antlers + suspended spirit crystal."""
    # 1. Organic Oak Base Shaft (`Z = 0..108`, R~21 mm) + Taut Criss-Cross Leather Straps + Center Dome Rivets!
    oak = v3m.build_organic_oak_wood_shaft(0.0, 114.0, rx=20.8, ry=20.8, grain_depth_mm=1.05, n_theta=120, n_z=36, seed=53)
    gc = dg.DaggerGripCarrier(18.0, 92.0, rx_mid=21.8, ry_mid=21.8, waist_pinch=0.0)
    leather = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=3.0, groove_depth_mm=1.35, strap_crown_mm=0.35, n_theta=128, n_z=100, z_margin_mm=0.8
    )
    shaft_rivs = [
        osc.build_analytical_dome_rivet(0.0, 21.8, zr, sy=sy, radius=2.1, height=1.8, segs=12)
        for zr in (36.0, 62.0, 82.0) for sy in (+1.0, -1.0)
    ]

    # 2. Riveted Forged-Bronze Collar Cradle (`Z = 92..192`) holding skull from underneath!
    cuff = dg.revolve_profile_rz(
        [
            (0.0, 92.0), (26.5, 92.0), (29.2, 95.5), (29.2, 102.0), (26.5, 105.0),
            (26.5, 134.0), (29.6, 137.0), (29.6, 145.5), (25.5, 149.0), (0.0, 149.0),
        ],
        segs=48,
    )
    # 4 proud vertical riveted bronze straps climbing the cuff
    cuff_straps: List[mf.Manifold] = []
    for k in range(4):
        ang = math.radians(45.0 + 90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        st = mf.Manifold.cube([9.5, 6.2, 54.0], center=True).translate([0.0, 26.8, 119.5]).rotate([0.0, 0.0, math.degrees(ang)])
        cuff_straps.append(st)
        for zr in (100.0, 140.0):
            cuff_straps.append(mf.Manifold.sphere(2.3, circular_segments=10).translate([ca * 29.8, sa * 29.8, zr]))

    # Twin flared bronze cradle horns supporting the stag skull cheeks (`Z = 140..192`, `x = ±47 mm`!)
    arm_pts_r = [(14.0, 0.0, 140.0), (26.0, 0.0, 162.0), (43.0, 0.0, 178.0), (44.0, 0.0, 198.0)]
    cradle_r = osc.sweep_ribbed_tapered_tube(arm_pts_r, [7.8, 6.4, 5.4, 4.0], n_samples=16, n_circ=12, name="cradle_arm")
    cradle_l = dg.mirror_x(cradle_r)
    # Central cradle stem supporting skull maxilla cleanly (`Z = 142..166`)
    cradle_mid = dg.revolve_profile_rz([(0, 142), (18.0, 142), (14.5, 162), (11.0, 172), (0, 172)], segs=24)

    # 3. Anatomically Faithful Stag / Elk Skull (`Z = 152..300`, `W = 114 mm`!)
    skull_raw, (ped_l, ped_r) = osc.build_stag_skull_assembly(scale=1.22, mode="tight_sdf", edge_length=1.25, taubin_steps=2)
    # Shift skull upright so snout tip lands at Z = 152 and pedicles land around Z = 292!
    skull = skull_raw.translate([0.0, 0.0, 224.0])
    ped_r_world = (ped_r[0], ped_r[1], ped_r[2] + 224.0)

    # 4. Sweeping Twisting Multi-Tine Branching Stag Antlers (`Z = 282..540`, `W ~ 330 mm`!)
    antlers = osc.build_twisted_antler_tree(
        pedicle_r=ped_r_world, scale=1.02, mode="tight_sdf", edge_length=1.35, taubin_steps=2, asymmetry_deg=2.2
    )

    # 5. Razor-Sharp Suspended Spirit-Stone Crystal (`Z = 324..406`) + Arched Intertwined Bronze Filigree Struts!
    crystal = dg.revolve_profile_rz(
        [
            (0.0, 322.0), (14.5, 340.0), (20.5, 354.0), (20.5, 384.0), (13.8, 398.0), (0.0, 412.0),
        ],
        segs=8,
    ).rotate([0.0, 0.0, 22.5])
    # Delicate arched forged-bronze root brackets anchoring crystal cleanly to inner antler beams (`islands == 1`!)
    br1_pts = [(10.0, 0.0, 368.0), (34.0, -5.0, 372.0), (60.0, -2.0, 352.0), (88.0, 4.0, 344.0)]
    br2_pts = [(12.0, 0.0, 346.0), (38.0, 6.0, 356.0), (54.0, 3.0, 336.0), (64.0, 2.0, 314.0)]
    brackets: List[mf.Manifold] = []
    for pts in (br1_pts, br2_pts):
        br = osc.sweep_ribbed_tapered_tube(pts, [2.6, 3.0, 2.8, 4.0], n_samples=16, n_circ=10)
        brackets.extend([br, dg.mirror_x(br)])
    # Twisted collar girdle wrapping waist of crystal
    c_wrap = osc.sweep_ribbed_tapered_tube(
        [(-21.5, -4.0, 356.0), (-8.0, -21.8, 362.0), (16.0, -14.0, 370.0), (21.5, 4.0, 364.0), (6.0, 21.8, 354.0), (-21.5, -4.0, 356.0)],
        [2.4, 2.4, 2.4, 2.4, 2.4, 2.4], n_samples=22, n_circ=10,
    )

    return osc.fuse_organic_with_forged_metal(
        organic_parts=[skull, antlers],
        analytical_metal_parts=[oak, leather, *shaft_rivs, cuff, *cuff_straps, cradle_r, cradle_l, cradle_mid, crystal, *brackets, c_wrap],
    )


ASSETS: Dict[str, Dict[str, Any]] = {
    "O1_Dragon_Crossguard_Dagger": {
        "prop_class": "dragon_dagger",
        "material": "forged_bronze",
        "qa_bounds": ((420.0, 500.0), 260.0, 20.0),
        "macro_z": (0.28, 0.56),
        "macro_az": -12.0,
        "macro_el": 8.0,
    },
    "O2_Wolf_Pommel_Norse_Hammer": {
        "prop_class": "norse_hammer",
        "material": "forged_steel",
        "qa_bounds": ((640.0, 760.0), 390.0, 40.0),
        "macro_z": (0.00, 0.25),
        "macro_az": 0.0,
        "macro_el": -4.0,
    },
    "O3_Antler_Bone_Druid_Staff_Head": {
        "prop_class": "druid_staff_head",
        "material": "aged_bone",
        "qa_bounds": ((490.0, 610.0), 390.0, 40.0),
        "macro_z": (0.26, 0.72),
        "macro_az": -10.0,
        "macro_el": 8.0,
    },
}

import v4_r2_sculpts as r2s
import v4_r3_weta as r3w
import v4_r4_museum as r4m
import v4_r5_apex as r5a
import v4_r6_museum_reborn as r6m
import v4_r7_bespoke as r7b

BUILDERS: Dict[str, Dict[str, Callable[[], mf.Manifold]]] = {
    "O1_Dragon_Crossguard_Dagger": {"V4_R1": build_o1_dragon_dagger_r1, "V4_R2": r2s.build_o1_dragon_dagger_r2, "V4_R3": r3w.build_o1_dragon_dagger_r3, "V4_R4": r4m.build_o1_dragon_dagger_r4, "V4_R5": r5a.build_o1_dragon_dagger_r5, "V4_R6": r6m.build_o1_dragon_dagger_r6, "V4_R7": r7b.build_o1_dragon_dagger_r7},
    "O2_Wolf_Pommel_Norse_Hammer": {"V4_R1": build_o2_wolf_hammer_r1, "V4_R2": r2s.build_o2_wolf_hammer_r2, "V4_R3": r3w.build_o2_wolf_hammer_r3, "V4_R4": r4m.build_o2_wolf_hammer_r4, "V4_R5": r5a.build_o2_wolf_hammer_r5, "V4_R6": r6m.build_o2_wolf_hammer_r6, "V4_R7": r7b.build_o2_wolf_hammer_r7},
    "O3_Antler_Bone_Druid_Staff_Head": {"V4_R1": build_o3_druid_staff_r1, "V4_R2": r2s.build_o3_druid_staff_r2, "V4_R3": r3w.build_o3_druid_staff_r3, "V4_R4": r4m.build_o3_druid_staff_r4, "V4_R5": r5a.build_o3_druid_staff_r5, "V4_R6": r6m.build_o3_druid_staff_r6, "V4_R7": r7b.build_o3_druid_staff_r7},
}


def run_round(
    round_tag: str,
    only: Optional[List[str]] = None,
    samples: int = 36,
    render_standalone: bool = False,
    prev_tag_override: Optional[str] = None,
) -> Dict[str, Any]:
    paths = get_paths()
    rc = round_tag.upper()
    aids = only if only else list(ASSETS.keys())
    render_jobs: List[Dict[str, Any]] = []
    meta: Dict[str, Any] = {}

    for aid in aids:
        if rc not in BUILDERS.get(aid, {}):
            print(f"  [SKIP] {aid}/{rc} not registered")
            continue
        cfg = ASSETS[aid]
        odir = paths["props"] / aid / rc
        odir.mkdir(parents=True, exist_ok=True)
        stl_p = odir / f"{aid}_{rc}.stl"

        t0 = time.perf_counter()
        m = BUILDERS[aid][rc]()
        export_manifold_stl(m, stl_p, keep_largest_island=True, max_tris=340_000)
        hr, mw, md = cfg["qa_bounds"]
        qa = audit_prop_stl(stl_p, height_range_mm=hr, max_width_mm=mw, min_depth_mm=md)
        dt = time.perf_counter() - t0
        print(
            f"  [CAD {aid}/{rc}] {dt:.1f}s | {qa['dims_mm'][0]}x{qa['dims_mm'][1]}x{qa['dims_mm'][2]}mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']} {qa['issues']}"
        )
        prefix = odir / f"{aid}_{rc}"
        concept_p = paths["concepts"] / f"{aid}.jpg"
        render_jobs.append({
            "stl": str(stl_p),
            "out_prefix": str(prefix),
            "hero_material": cfg["material"],
            "macro_z_lo": cfg["macro_z"][0],
            "macro_z_hi": cfg["macro_z"][1],
            "macro_az": cfg["macro_az"],
            "macro_el": cfg["macro_el"],
            "samples": min(44, samples),
            "render_standalone": render_standalone,
            "concept_img": str(concept_p),
        })
        meta[aid] = {
            "asset_id": aid,
            "cand_id": rc,
            "stl": str(stl_p),
            "hero_png": str(odir / f"{aid}_{rc}_Hero.png"),
            "audit_png": str(odir / f"{aid}_{rc}_Audit3P.png"),
            "standalone_png": str(odir / f"{aid}_{rc}_StandalonePlate.png"),
            "out_dir": str(odir),
            "qa": qa,
        }

    if render_jobs:
        tr = time.perf_counter()
        print(f"  [Cycles OPTIX] Rendering {len(render_jobs)} props at {min(44, samples)} samples...")
        render_organic_batch(render_jobs, samples=min(44, samples))
        print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    for idx, (aid, info) in enumerate(meta.items()):
        concept_p = paths["concepts"] / f"{aid}.jpg"
        diff_p = Path(info["out_dir"]) / f"{aid}_{rc}_diff.jpg"
        cv = compare_stl_to_concept(
            Path(info["stl"]), concept_p, flip_v=False,
            clay_render_path=Path(info["audit_png"]), out_diff_img=diff_p,
            title=f"AUTOLAB V4 ORGANIC {rc} — {aid}", allow_mirror_x=False,
        )
        info["cv"] = cv
        info["diff_png"] = str(diff_p)
        print(
            f"  [CV {aid}/{rc}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | "
            f"Void={cv['void_match_score']:5.1f}% | Chamf={cv['chamfer_dist_pct']:.2f}% | "
            f"W-MAE={cv['width_profile_mae']:.3f} | Relief={cv['relief_contrast']} | CV={cv['composite_cv_score']:.1f}"
        )

        # Build blind shuffled A/B sheet if previous champion exists!
        if prev_tag_override:
            pdir = paths["props"] / aid / prev_tag_override
            prev_aud = pdir / f"{aid}_{prev_tag_override}_Audit3P.png"
            prev_diff = pdir / f"{aid}_{prev_tag_override}_diff.jpg"
            if prev_aud.is_file():
                ab_p = Path(info["out_dir"]) / f"{aid}_{rc}_vs_{prev_tag_override}_BlindAB.jpg"
                key_p = Path(info["out_dir"]) / f"{aid}_{rc}_vs_{prev_tag_override}_key.json"
                kf = compose_blind_ab_sheet(
                    prev_audit_img=prev_aud, curr_audit_img=Path(info["audit_png"]),
                    target_concept_img=concept_p, out_path=ab_p,
                    prev_diff_img=prev_diff if prev_diff.is_file() else None, curr_diff_img=diff_p,
                    seed=4400 + sum(ord(c) for c in rc) * 17 + idx * 31, key_out_path=key_p,
                )
                kf["prev_label"], kf["curr_label"] = prev_tag_override, rc
                key_p.write_text(json.dumps(kf, indent=2), encoding="utf-8")
                info["blind_ab"] = str(ab_p)
                info["blind_key"] = str(key_p)

        (Path(info["out_dir"]) / f"{aid}_{rc}_meta.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="V4_R1")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--standalone", action="store_true")
    ap.add_argument("--prev", default=None)
    args = ap.parse_args()
    run_round(args.round, only=args.only, samples=args.samples, render_standalone=args.standalone, prev_tag_override=args.prev)
