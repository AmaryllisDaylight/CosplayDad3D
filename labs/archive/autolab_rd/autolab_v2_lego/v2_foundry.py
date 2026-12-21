#!/usr/bin/env python3
"""
AutoLab V2 LEGO Foundry — Driving Reusable Master Parts Toward 9.0+/10 (`v2_foundry.py`)
========================================================================================
Assembles `A1_Dwarven_Bearded_Axe`, `B1_Cathedral` Dagger, and `A2_Obsidian_Crescent_Axe`
using ONLY reusable Master LEGO Parts (`cosplaydad.cad.parts`), then iteratively upgrades
individual bottleneck LEGO parts using Component-Isolated Part Macro Blind A/B + Full-Weapon
Blind Showdowns + Headless Blender Cast-Metal Fillet testing!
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

from cosplaydad.cad import parts as lego
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    audit_prop_stl,
    compare_stl_to_concept,
    compose_blind_ab_sheet,
    compose_part_macro_blind_ab,
    export_manifold_stl,
)


def get_paths() -> Dict[str, Path]:
    drive = find_drive_root()
    v1_root = drive / "06_Parametric_Suites" / "08_AutoLab_V1_Engine_Proof"
    v2_root = drive / "06_Parametric_Suites" / "09_AutoLab_V2_LEGO_Foundry"
    old_dag = drive / "06_Parametric_Suites" / "07_Cosplay_Dagger_Forge_Lab"
    for p in (v2_root, v2_root / "00_Concepts", v2_root / "00_Blueprints", v2_root / "01_Weapons", v2_root / "02_Greatswords", v2_root / "05_Reports"):
        p.mkdir(parents=True, exist_ok=True)
    return {
        "v1_root": v1_root,
        "v2_root": v2_root,
        "old_dag": old_dag,
        "ledger": v2_root / "autolab_v2_ledger.jsonl",
    }


def _load_bp_interp(bp_path: Path) -> Dict[str, Any]:
    bp = json.loads(bp_path.read_text(encoding="utf-8"))
    st = bp["stations"]
    zs = np.array([s["z_mm"] for s in st], dtype=np.float64)
    ws = np.array([s["width_mm"] for s in st], dtype=np.float64)
    return {"bp": bp, "width": lambda z: np.interp(z, zs, ws)}


# ==============================================================================
# V2 ROUND 1 — FIRST FULL LEGO ASSEMBLY OF A1, B1, AND A2 (~35 LINES EACH!)
# ==============================================================================
def build_a1_v2_r1() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V2_R1 — 100% Reusable LEGO Foundry Assembly!
    Cures ALL 3 V1 IT05 defects in one clean modular build:
      1. `lego_dwarven_war_poll`: Elongated razor-sharp 4-sided pyramid back-spike reaching x=-162mm
         + heavy stepped war-hammer block w/ displaced geometric knotwork side panels!
      2. `lego_dwarven_knotwork_socket`: High-res displaced TRUE over-under interlocking Dwarven
         knotwork socket (zero shallow X-frames!) + clean smooth wood upper shaft resting zone!
      3. `lego_dwarven_leather_grip_bay`: Displaced overlapping crisscross stitched leather grip!
      4. `lego_dwarven_diamond_cheek` + `lego_radial_axe_blade`: Deep 2-tier beveled diamond window
         + displaced Dwarven cheek armor plate + sharper sweeping upper horn & hooked beard tip!
      5. `lego_dwarven_octagonal_pommel`: Clean solid faceted octagonal Dwarven pommel block!
    """
    # 1. LEGO Octagonal Pommel (`Z=0..118`)
    pom = lego.lego_dwarven_octagonal_pommel(z_tip=0.0, z_top=118.0, max_r=34.8, neck_r=22.4, scale_y=0.92)

    # 2. Clean Wood Shaft Core (`Z=108..688`, smooth resting zone Z=496..576 contrasts against leather!)
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.0, 108.0), (22.0, 682.0), (19.0, 688.0), (0.0, 690.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    # 3. LEGO Displaced Overlapping Crisscross Stitched Leather Grip Bays ONLY on grip sections!
    grip_1 = lego.lego_dwarven_leather_grip_bay(118.0, 212.0, rx=22.2, ry=19.6, n_wraps=3, relief_depth_mm=2.1, end_collars=True)
    grip_2 = lego.lego_dwarven_leather_grip_bay(220.0, 356.0, rx=22.2, ry=19.6, n_wraps=4, relief_depth_mm=2.1, end_collars=True)
    grip_3 = lego.lego_dwarven_leather_grip_bay(364.0, 496.0, rx=22.2, ry=19.6, n_wraps=4, relief_depth_mm=2.1, end_collars=True)

    # 4. LEGO Displaced Over-Under Interlocking Dwarven Knotwork Socket (`Z=578..684`)!
    socket = lego.lego_dwarven_knotwork_socket(z0=578.0, z1=684.0, rx=28.8, ry=26.6, relief_depth_mm=3.0, cols=4, rows=2, include_top_crown=True)

    # 5. LEGO Sweeping Forged Bearded Blade w/ Sharper Upper Horn & Lower Beard Hook + Multi-Tiered Bevel!
    inner_pts = np.vstack([
        dg.sample_bezier_3d([96.0, 0.0, 456.0], [94.0, 0.0, 504.0], [108.0, 0.0, 562.0], [22.0, 0.0, 596.0], 24)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 598.0], [22.0, 0.0, 622.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 668.0], [72.0, 0.0, 678.0], [118.0, 0.0, 696.0], [150.0, 0.0, 722.0], 18)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([116.0, 0.0, 458.0], [152.0, 0.0, 504.0], [171.0, 0.0, 558.0], [177.0, 0.0, 616.0], 28)[:, [0, 2]],
        dg.sample_bezier_3d([177.0, 0.0, 618.0], [176.0, 0.0, 656.0], [170.0, 0.0, 695.0], [155.0, 0.0, 722.0], 26)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.8 + 10.2 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 7.0 + 6.8 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_pts[:ml], outer_pts[:ml], t_in, t_md, thick_edge=0.90, hollow_k=0.30, add_edge_fuller_step=True)

    # 6. LEGO Displaced Dwarven Cheek Armor Plate + Deep 2-Tier Beveled Diamond Window!
    cheek_poly = [(18.0, 592.0), (74.0, 580.0), (88.0, 608.0), (88.0, 648.0), (74.0, 676.0), (18.0, 670.0)]
    cheek_pos, d_cut = lego.lego_dwarven_diamond_cheek(cheek_poly, (98.4, 627.3), diamond_half_w=23.5, diamond_half_h=23.0, base_half_y=19.8)
    blade = dg.batch_diff(dg.batch_union([blade_raw, cheek_pos]), [d_cut])

    # 7. LEGO Heavy Stepped Dwarven War-Hammer Poll w/ Elongated Sharp Pyramid Spike (`x=-160mm`)!
    poll = lego.lego_dwarven_war_poll(x_socket=-16.0, x_block_end=-102.0, x_spike_tip=-160.0, z_center=631.0, half_z=38.0, half_y=28.0)

    return dg.batch_union([pom, haft, grip_1, grip_2, grip_3, socket, blade, poll])


def build_b1_v2_r1() -> mf.Manifold:
    """
    B1_Cathedral Dagger V2_R1 — 100% Reusable LEGO Foundry Assembly!
    Cures ALL 3 V1 IT05 Blind Showdown defects in one clean modular build:
      1. `lego_cathedral_arcade_crossguard`: Zero excess upper webbing bloat! True curling Gothic
         leaf crockets along the upper rail + delicate hanging trefoil cusp drops underneath!
      2. `lego_cathedral_tabernacle_pommel`: Intricate double-tiered Gothic tabernacle canopy w/
         crenellated crown, corner pinnacles, crocket buds & needle spire tip!
      3. `lego_cathedral_ricasso_shrine`: Tall flat-recessed Gothic lancet shrine portal inlay
         w/ 4 crisp cross-tracery lancet panes & slender vertical flanking shoulder pinnacles!
    """
    bp = _load_bp_interp(get_paths()["v1_root"] / "00_Blueprints" / "B1_Cathedral_blueprint.json")

    pom = lego.lego_cathedral_tabernacle_pommel(z_tip=0.0, z_top=56.0, max_rx=18.2, max_ry=14.2)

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

    guard = lego.lego_cathedral_arcade_crossguard(z_center=172.0, half_span=63.0, hub_radius=19.6, arch_sweep_mm=8.0, n_bays_per_wing=3, scale_y=1.0)
    shrine_pos, shrine_cuts = lego.lego_cathedral_ricasso_shrine(z_base=186.0, z_apex=258.0, half_w_base=17.5, half_y_flush=6.2, shoulder_pinnacle_x=18.4)

    z_bl0, bl_len = 186.0, 219.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.55 * t
        w = max(0.55, w_bp)
        ht = 7.4 * (1.0 - 0.64 * (u ** 1.05))
        if 0.32 < u < 0.88:
            tf = (u - 0.32) / 0.56
            fw = 0.30 * (1.0 - 0.28 * tf)
            fd = 0.55 * (math.sin(math.pi * tf) ** 0.50)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=128, hollow_k=0.46)
    blade = dg.batch_diff(blade, shrine_cuts)
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, shrine_pos, blade])


def build_a2_v2_r1() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V2_R1 — 100% Reusable LEGO Foundry Assembly!
    Cures ALL 3 V1 IT05 Blind Defects:
      1. `lego_gothic_winged_socket`: Replaces rigid angular X-star block w/ HIGH-RES DISPLACED
         Gothic filigree cheek shield + vector-drawn splayed tapered Gothic filigree scroll wings!
      2. `lego_curved_shaft_with_recessed_panels`: Fine recessed transverse spine-ribbing tucked
         cleanly INSIDE continuous raised Gothic side-rails + crisply vertically fluted bronze collars!
      3. Slender concave neck sweep on blade (trims upper/lower blue shoulder wedges!) + sharper,
         further-reaching crescent horn tips & sweeping crow-beak tip!
    """
    s_h = np.linspace(0.0, 1.0, 76)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(z_h, [65, 114, 190, 266, 342, 380, 456, 532, 608, 670], [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0])
    rx_h = np.interp(z_h, [65, 114, 228, 342, 456, 570, 670], [20.2, 16.5, 13.8, 14.6, 17.6, 20.8, 14.5])

    shaft = lego.lego_curved_shaft_with_recessed_panels(
        z_h, cx_h, rx_h, ry_scale=0.76, rail_radius=2.6,
        rib_zones=[(102.0, 246.0), (292.0, 438.0)], rib_pitch_mm=11.5,
        collar_specs=[(82.0, 23.5, 28.0), (268.0, 20.5, 34.0), (464.0, 24.0, 36.0), (652.0, 22.8, 30.0)],
    )

    spear = dg.build_sculpted_blade(
        648.0, 114.0,
        lambda u: (5.0 - 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0 + 16.5 * (1.0 - 0.94 * (u ** 0.92)), 5.0, 10.8 * (1.0 - 0.72 * u), 0.30 if 0.08 < u < 0.80 else 0.0, 0.45 if 0.08 < u < 0.80 else 0.0),
        section_kind="hollow_ground", n_steps=56, hollow_k=0.42,
    )

    claw_l = dg.sample_bezier_3d([4.0, 0.0, 76.0], [-25.0, 0.0, 66.0], [-48.0, 0.0, 42.0], [-14.0, 0.0, 0.5], 34)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 76.0], [33.0, 0.0, 66.0], [56.0, 0.0, 42.0], [24.0, 0.0, 0.5], 34)
    pom_spike = dg.revolve_profile_rz([(0.0, 10.0), (0.9, 14.0), (5.5, 28.0), (11.5, 48.0), (17.0, 68.0), (20.5, 82.0), (0.0, 82.0)], segs=8).translate([5.0, 0.0, 0.0])
    pom = dg.batch_union([
        pom_spike,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(11.8, 0.9, 34), np.linspace(10.0, 0.85, 34), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(12.2, 0.9, 34), np.linspace(10.0, 0.85, 34), profile="gothic_keel"),
    ])

    # Slender concave neck sweep (trims blue inner shoulder wedges!) + sharper swept crescent horns!
    inner_c = np.vstack([
        dg.sample_bezier_3d([68.0, 0.0, 452.0], [74.0, 0.0, 498.0], [66.0, 0.0, 540.0], [16.0, 0.0, 560.0], 20)[:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 562.0], [16.0, 0.0, 589.0], [16.0, 0.0, 614.0], [16.0, 0.0, 626.0], 18)[1:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 628.0], [66.0, 0.0, 646.0], [74.0, 0.0, 688.0], [68.0, 0.0, 728.0], 20)[1:, [0, 2]],
    ])
    outer_c = np.vstack([
        dg.sample_bezier_3d([74.0, 0.0, 448.0], [128.0, 0.0, 484.0], [157.0, 0.0, 536.0], [159.0, 0.0, 589.0], 29)[:, [0, 2]],
        dg.sample_bezier_3d([159.0, 0.0, 591.0], [157.0, 0.0, 644.0], [128.0, 0.0, 696.0], [74.0, 0.0, 732.0], 29)[1:, [0, 2]],
    ])
    ml = min(len(inner_c), len(outer_c))
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 7.6 + 9.4 * np.exp(-(((ts - 0.50) / 0.24) ** 2))
    t_md = 6.0 + 6.4 * np.exp(-(((ts - 0.50) / 0.30) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_c[:ml], outer_c[:ml], t_in, t_md, thick_edge=0.80, hollow_k=0.35, add_edge_fuller_step=True)

    c_lo = lego.lego_smooth_crescent_cutter(515.0, 580.0, 78.0, 119.0, bow_out=9.5, bow_in=5.5)
    c_hi = lego.lego_smooth_crescent_cutter(598.0, 663.0, 78.0, 119.0, bow_out=9.5, bow_in=5.5)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [136.0, 0.0, 589.0]]),
        np.array([9.0, 6.8, 5.4, 3.4]), np.array([13.0, 10.0, 8.6, 5.4]), profile="gothic_keel",
    )
    blade = dg.batch_union([dg.batch_diff(blade_raw, [c_lo, c_hi]), mid_strut])

    # Sharper, further-reaching swept raptor crow-beak (`x=-155, z=524`)!
    beak_top = dg.sample_bezier_3d([4.0, 0.0, 628.0], [-48.0, 0.0, 628.0], [-112.0, 0.0, 594.0], [-155.0, 0.0, 524.0], 34)[:, [0, 2]]
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 560.0], [-42.0, 0.0, 574.0], [-98.0, 0.0, 566.0], [-153.5, 0.0, 525.0], 34)[:, [0, 2]]
    tb = np.linspace(0.0, 1.0, 34)
    beak_raw = lego.lego_radial_axe_blade(beak_top, beak_bot, 13.0 * (1.0 - 0.88 * tb) + 0.9, 10.5 * (1.0 - 0.86 * tb) + 0.8, thick_edge=0.85, hollow_k=0.25, add_edge_fuller_step=False)
    beak_sp = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([2.0, 0.0, 603.0], [-48.0, 0.0, 606.0], [-108.0, 0.0, 580.0], [-154.0, 0.0, 525.0], 30),
        np.linspace(6.2, 1.0, 30), np.linspace(13.8, 1.5, 30), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_sp])

    # LEGO Splayed Tapered Gothic Filigree Winged Socket (`lego_gothic_winged_socket`)!
    winged_socket = lego.lego_gothic_winged_socket(cx=5.0, cz=590.0, half_y=20.5, span_right=78.0, span_left=72.0, span_vert=84.0)

    return dg.batch_union([pom, shaft, spear, blade, back_beak, winged_socket])


# ==============================================================================
# V2 ROUND 2 — SURGICAL V2.2 LEGO PART UPGRADES CURING EVERY V2_R1 DEFECT!
# ==============================================================================
def build_a1_v2_r2() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V2_R2 — Cures ALL 6 V2_R1 Full + PartMacro Defects:
      1. `lego_dwarven_war_poll` V2.2: Zero noisy displacement! Pure architectural multi-stepped
         chamfered anvil block + sunken diamond-boss panel + stepped polygonal anvil boss +
         +22% wider-base elongated sharp faceted 4-sided pyramid back-spike reaching x=-166mm!
      2. `lego_dwarven_knotwork_socket` V2.2: Continuous 6-col interwoven step-knotwork + matching
         framed knotwork lower langet sleeve (Z=544..574) + lower/wider chamfered octagonal cap!
      3. `lego_dwarven_diamond_cheek` V2.2: Pure crisp double-rimmed diamond aperture (zero side ears!)
         + mirror-clean recessed Dwarven knotwork cheek tapering smoothly into forged blade bevel!
      4. Blade refinement: Deepens upper crescent cutout behind top horn (clears blue excess!),
         sharply hooks lower beard tip rearward (`x=86, z=452`), & widens chiseled bevel fuller ridge!
    """
    pom = lego.lego_dwarven_octagonal_pommel(z_tip=0.0, z_top=118.0, max_r=34.8, neck_r=22.4, scale_y=0.92)

    # Clean smooth wooden upper shaft resting zone (`Z=496..544`) contrasts crisply against leather bays!
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.2, 108.0), (22.2, 680.0), (19.0, 686.0), (0.0, 688.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    grip_1 = lego.lego_dwarven_leather_grip_bay(118.0, 212.0, rx=22.3, ry=19.7, n_wraps=3, relief_depth_mm=2.1, end_collars=True)
    grip_2 = lego.lego_dwarven_leather_grip_bay(220.0, 356.0, rx=22.3, ry=19.7, n_wraps=4, relief_depth_mm=2.1, end_collars=True)
    grip_3 = lego.lego_dwarven_leather_grip_bay(364.0, 496.0, rx=22.3, ry=19.7, n_wraps=4, relief_depth_mm=2.1, end_collars=True)

    # V2.2 Knotwork Socket + Lower Framed Knotwork Langet Sleeve + Lower/Wider Chamfered Top Cap!
    socket = lego.lego_dwarven_knotwork_socket(
        z0=578.0, z1=682.0, rx=28.8, ry=26.6, relief_depth_mm=3.2, cols=6, rows=2,
        include_top_crown=True, include_lower_langet=True,
    )

    # Deepened upper crescent cutout behind top horn + sharply hooked lower beard tip (`x=86, z=452`)!
    inner_pts = np.vstack([
        dg.sample_bezier_3d([86.0, 0.0, 452.0], [92.0, 0.0, 502.0], [108.0, 0.0, 562.0], [22.0, 0.0, 596.0], 24)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 598.0], [22.0, 0.0, 622.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 666.0], [72.0, 0.0, 664.0], [116.0, 0.0, 682.0], [148.0, 0.0, 722.0], 18)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([108.0, 0.0, 452.0], [150.0, 0.0, 500.0], [171.0, 0.0, 558.0], [177.5, 0.0, 616.0], 28)[:, [0, 2]],
        dg.sample_bezier_3d([177.5, 0.0, 618.0], [176.5, 0.0, 656.0], [170.5, 0.0, 695.0], [154.0, 0.0, 722.0], 26)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.8 + 10.2 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 7.2 + 6.8 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_pts[:ml], outer_pts[:ml], t_in, t_md, thick_edge=0.85, hollow_k=0.36, add_edge_fuller_step=True)

    # Crisp chiseled fuller bevel ridge paralleling the sweeping cutting edge
    fuller_pts = np.column_stack([outer_pts[:ml][4:-4, 0] - 30.0, np.zeros(ml - 8), outer_pts[:ml][4:-4, 1]])
    f_rib = dg.sweep_3d_sculpted_arm(fuller_pts + np.array([0.0, 7.6, 0.0]), 2.8, 2.2, profile="gothic_keel")

    cheek_poly = [(18.0, 592.0), (74.0, 580.0), (88.0, 608.0), (88.0, 648.0), (74.0, 676.0), (18.0, 670.0)]
    cheek_pos, d_cut = lego.lego_dwarven_diamond_cheek(cheek_poly, (98.4, 627.3), diamond_half_w=23.2, diamond_half_h=22.8, base_half_y=19.6)
    blade = dg.batch_diff(dg.batch_union([blade_raw, f_rib, dg.mirror_y(f_rib), cheek_pos]), [d_cut])

    poll = lego.lego_dwarven_war_poll(x_socket=-16.0, x_block_end=-104.0, x_spike_tip=-166.0, z_center=631.0, half_z=41.0, half_y=29.0)
    return dg.batch_union([pom, haft, grip_1, grip_2, grip_3, socket, blade, poll])


def build_b1_v2_r2() -> mf.Manifold:
    """
    B1_Cathedral Dagger V2_R2 — Cures ALL 6 V2_R1 Full + PartMacro Defects:
      1. `lego_cathedral_arcade_crossguard` V2.2: Straight horizontal Gothic cornice beam (ZERO
         moustache droop!), upright spirelets, refined non-thorny trefoil cusps, BOTH upright
         crocketed tip spires & downward hanging gothic tip finials, + deeper finer rose window!
      2. `lego_cathedral_ricasso_shrine` V2.2: Slimmed outward extrusion by -40% (`half_y_flush=4.6`)
         so twin-lancet tracery + upper diamond quatrefoil sit RAZOR-FLUSH on blade bevel!
      3. `lego_cathedral_tabernacle_pommel` V2.2: Ring of 8 miniature vertical cathedral pinnacles
         + pointed-arch gallery gablets + finely 8-fluted needle spire!
      4. Slimmed crisp Gothic grip ferrules (-14% bulk) & razor-crisp hollow-ground blade (`hollow_k=0.52`)!
    """
    bp = _load_bp_interp(get_paths()["v1_root"] / "00_Blueprints" / "B1_Cathedral_blueprint.json")

    pom = lego.lego_cathedral_tabernacle_pommel(z_tip=0.0, z_top=56.0, max_rx=18.4, max_ry=14.4)

    grip_c = dg.DaggerGripCarrier(
        54.0, 156.0, rx_mid=12.0, ry_mid=9.2, waist_pinch=0.0,
        rx_fn=lambda s: 11.4 + 1.4 * (s ** 1.2) + 2.0 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 8.8 + 1.0 * (s ** 1.2) + 1.4 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=8, shaft_r=2.15, twist_deg=0.0, n_annulets=1)
    # Slimmed crisp stepped cathedral ferrules (kills chunky CAD rings!)
    f_bot = dg.build_oval_ferrule_collar(59.0, 10.8, 14.2, 10.8, style="cathedral_stepped", segs=96)
    r_bot = dg.build_oval_twisted_rope_ring(64.8, 13.0, 9.8, n_twists=24, strand_r=0.95)
    f_top = dg.build_oval_ferrule_collar(150.8, 11.2, 15.0, 11.4, style="cathedral_stepped", segs=96)
    r_top = dg.build_oval_twisted_rope_ring(144.6, 13.6, 10.2, n_twists=24, strand_r=0.95)

    guard = lego.lego_cathedral_arcade_crossguard(z_center=173.0, half_span=63.0, hub_radius=19.2, arch_sweep_mm=2.0, n_bays_per_wing=3, scale_y=1.0)
    shrine_pos, shrine_cuts = lego.lego_cathedral_ricasso_shrine(z_base=186.0, z_apex=258.0, half_w_base=17.5, half_y_flush=4.6, shoulder_pinnacle_x=18.2)

    z_bl0, bl_len = 186.0, 219.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.50 * t
        w = max(0.50, w_bp)
        ht = 7.2 * (1.0 - 0.65 * (u ** 1.05))
        if 0.32 < u < 0.88:
            tf = (u - 0.32) / 0.56
            fw = 0.30 * (1.0 - 0.28 * tf)
            fd = 0.60 * (math.sin(math.pi * tf) ** 0.48)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=136, hollow_k=0.52)
    blade = dg.batch_diff(blade, shrine_cuts)
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, shrine_pos, blade])


def build_a2_v2_r2() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V2_R2 — Pushing Our 7.9/10 Champion Toward 9.0+/10!
    Executes EVERY single Full & PartMacro blind instruction from V2_R1:
      1. `lego_curved_shaft_with_recessed_panels` V2.2: Sleek stepped dual-flanged Gothic collars
         (ZERO bumpy flute warts!) + clean low-profile recessed grip bands tucked strictly inside rails!
      2. `lego_gothic_winged_socket` V2.2: Sleek horizontally flared wing-flanges with sunken recessed
         inner panels + crisp thin bronze trim + vertically fluted slim socket barrel + dual lower rings!
      3. Broader 4-faceted diamond halberd top spike (`half_w=19.8mm`, razor diamond cross-section)!
      4. Extended sharper sweeping crescent horns + enlarged smooth crescent cutouts toward socket web!
      5. Slimmer deeper hooked raptor crow-beak (`x=-156, z=520`) w/ stepped dorsal notch near socket!
      6. Wider, sharper twin inward-curving pincer pommel talons (`x=[-52..+60]`) + needle central spike!
    """
    s_h = np.linspace(0.0, 1.0, 76)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(z_h, [65, 114, 190, 266, 342, 380, 456, 532, 608, 670], [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0])
    rx_h = np.interp(z_h, [65, 114, 228, 342, 456, 570, 670], [20.2, 16.5, 13.8, 14.6, 17.6, 20.6, 14.2])

    shaft = lego.lego_curved_shaft_with_recessed_panels(
        z_h, cx_h, rx_h, ry_scale=0.76, rail_radius=2.6,
        rib_zones=[(108.0, 244.0), (294.0, 438.0)], rib_pitch_mm=16.0,
        collar_specs=[(82.0, 24.5, 28.0), (268.0, 21.8, 32.0), (462.0, 25.0, 36.0), (650.0, 22.0, 24.0)],
        collar_style="stepped_flanged",
    )

    # Broader 4-faceted diamond halberd top spike (replaces thin conical needle & clears blue bulk!)
    spear = dg.build_sculpted_blade(
        646.0, 118.0,
        lambda u: (
            5.0 - (19.6 * ((1.0 - u) ** 0.82) * (1.0 + 0.14 * math.sin(math.pi * min(1.0, u * 1.6)))),
            5.0 + (19.6 * ((1.0 - u) ** 0.82) * (1.0 + 0.14 * math.sin(math.pi * min(1.0, u * 1.6)))),
            5.0,
            11.8 * (1.0 - 0.74 * (u ** 0.95)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=64,
    )

    # Wider, sharper twin inward-curving pincer pommel talons (`x=[-52..+60]`) + razor needle central spike!
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 78.0], [-28.0, 0.0, 68.0], [-52.5, 0.0, 42.0], [-11.5, 0.0, 0.5], 36)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 78.0], [36.0, 0.0, 68.0], [60.5, 0.0, 42.0], [21.5, 0.0, 0.5], 36)
    pom_spike = dg.revolve_profile_rz([(0.0, 8.0), (0.8, 12.0), (5.0, 26.0), (11.2, 48.0), (17.0, 68.0), (20.5, 82.0), (0.0, 82.0)], segs=8).translate([5.0, 0.0, 0.0])
    pom = dg.batch_union([
        pom_spike,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(12.0, 0.8, 36), np.linspace(10.0, 0.75, 36), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(12.4, 0.8, 36), np.linspace(10.0, 0.75, 36), profile="gothic_keel"),
    ])

    # Extended sharper sweeping crescent horns + enlarged smooth crescent cutouts toward socket web!
    inner_c = np.vstack([
        dg.sample_bezier_3d([56.0, 0.0, 446.0], [66.0, 0.0, 496.0], [64.0, 0.0, 540.0], [16.0, 0.0, 560.0], 22)[:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 562.0], [16.0, 0.0, 589.0], [16.0, 0.0, 616.0], [16.0, 0.0, 626.0], 18)[1:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 628.0], [64.0, 0.0, 646.0], [66.0, 0.0, 690.0], [56.0, 0.0, 738.0], 22)[1:, [0, 2]],
    ])
    outer_c = np.vstack([
        dg.sample_bezier_3d([62.0, 0.0, 444.0], [128.0, 0.0, 478.0], [160.0, 0.0, 534.0], [162.0, 0.0, 589.0], 31)[:, [0, 2]],
        dg.sample_bezier_3d([162.0, 0.0, 591.0], [160.0, 0.0, 646.0], [128.0, 0.0, 702.0], [62.0, 0.0, 740.0], 31)[1:, [0, 2]],
    ])
    ml = min(len(inner_c), len(outer_c))
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 7.6 + 9.4 * np.exp(-(((ts - 0.50) / 0.24) ** 2))
    t_md = 6.2 + 6.4 * np.exp(-(((ts - 0.50) / 0.30) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_c[:ml], outer_c[:ml], t_in, t_md, thick_edge=0.78, hollow_k=0.38, add_edge_fuller_step=True)

    # Enlarged crisp beveled crescent cutouts reaching closer toward socket web (`x_in=68..121`)!
    c_lo = lego.lego_smooth_crescent_cutter(512.0, 581.0, 68.0, 121.0, bow_out=9.5, bow_in=6.5, bevel_out=3.2, bevel_y=4.0)
    c_hi = lego.lego_smooth_crescent_cutter(597.0, 666.0, 68.0, 121.0, bow_out=9.5, bow_in=6.5, bevel_out=3.2, bevel_y=4.0)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [138.0, 0.0, 589.0]]),
        np.array([9.0, 6.6, 5.2, 3.2]), np.array([13.2, 10.0, 8.6, 5.2]), profile="gothic_keel",
    )
    blade = dg.batch_union([dg.batch_diff(blade_raw, [c_lo, c_hi]), mid_strut])

    # Slimmer, deeper downward-hooked raptor crow-beak talon (`x=-156, z=520`) w/ stepped dorsal notch near socket!
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 630.0], [-12.0, 0.0, 630.0], [-24.0, 0.0, 628.0], [-30.0, 0.0, 616.0], 10)[:, [0, 2]],
        dg.sample_bezier_3d([-30.0, 0.0, 616.0], [-68.0, 0.0, 618.0], [-122.0, 0.0, 588.0], [-156.0, 0.0, 518.0], 26)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 562.0], [-42.0, 0.0, 578.0], [-102.0, 0.0, 566.0], [-154.5, 0.0, 519.0], 35)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(beak_top[:nb], beak_bot[:nb], 12.2 * (1.0 - 0.88 * tb) + 0.85, 9.8 * (1.0 - 0.86 * tb) + 0.75, thick_edge=0.80, hollow_k=0.30, add_edge_fuller_step=False)
    beak_sp = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([2.0, 0.0, 600.0], [-48.0, 0.0, 602.0], [-112.0, 0.0, 576.0], [-155.0, 0.0, 519.0], 30),
        np.linspace(5.4, 0.9, 30), np.linspace(13.2, 1.4, 30), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_sp])

    # V2.2 Sleek Horizontally Flared Gothic Wing-Flange Socket + Vertically Fluted Barrel + Dual Lower Rings!
    winged_socket = lego.lego_gothic_winged_socket(cx=5.0, cz=590.0, half_y=19.5, span_right=76.0, span_left=64.0, span_vert=62.0)

    return dg.batch_union([pom, shaft, spear, blade, back_beak, winged_socket])


# ==============================================================================
# V2 ROUND 3 — SURGICAL V2.3 LEGO MASTERWORK CONVERGENCE (DRIVING PAST 8.5–9.0+)
# ==============================================================================
def build_a1_v2_r3() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V2_R3 — Cures EVERY remaining Full & PartMacro V2_R2 Defect:
      1. `lego_dwarven_war_poll` V2.3: Fixes 91.6mm Y-axis swap (`Y <= 60mm` exact!), kills awkward
         hollow C-pocket -> solid multi-tiered stepped chamfered anvil block w/ proud diamond plaque
         & stout faceted 4-sided pyramid back-spike!
      2. GENEROUS CLEAN BARE-WOOD UPPER SHAFT (`Z = 370..540`) contrasting crisply against supple
         low-relief (`1.25mm`) crisscrossed stitched leather lower grip (`Z = 118..362`)!
      3. Sharper inward-hooked lower beard throat (trims blue concavity excess!), deepened upper
         crescent spine cutout, raised forged blade cheek perimeter rim, & crisp 6-col knotwork
         socket + framed knotwork lower langet sleeve!
    """
    pom = lego.lego_dwarven_octagonal_pommel(z_tip=0.0, z_top=118.0, max_r=34.8, neck_r=22.4, scale_y=0.92)

    # Clean smooth wooden upper shaft resting zone (`Z=366..540` — 174mm crisp bare wood contrast!)
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.3, 108.0), (22.3, 680.0), (19.0, 686.0), (0.0, 688.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    # Supple lower stitched leather grip bays (`1.25mm` subtle relief, zero chunky metal-lattice look!)
    grip_1 = lego.lego_dwarven_leather_grip_bay(118.0, 224.0, rx=22.4, ry=19.8, n_wraps=3, relief_depth_mm=1.25, end_collars=True)
    grip_2 = lego.lego_dwarven_leather_grip_bay(234.0, 360.0, rx=22.4, ry=19.8, n_wraps=4, relief_depth_mm=1.25, end_collars=True)
    # Single clean architectural forged bronze mid-shaft collar framing the bare-wood upper resting zone!
    wood_ring = dg.revolve_profile_rz(
        [(0.0, -9.0), (22.0, -9.0), (26.8, -5.0), (25.2, 0.0), (26.8, 5.0), (22.0, 9.0), (0.0, 9.0)],
        segs=16, scale_x=1.0, scale_y=0.90,
    ).translate([0.0, 0.0, 496.0])

    # V2.3 Deep-Carved 6-Col Interlocking Dwarven Knotwork Socket + Framed Knotwork Lower Langet Sleeve!
    socket = lego.lego_dwarven_knotwork_socket(
        z0=578.0, z1=682.0, rx=28.8, ry=26.6, relief_depth_mm=3.4, cols=6, rows=2,
        include_top_crown=True, include_lower_langet=True,
    )

    # Sweeping bearded blade w/ DEEPENED concave lower beard throat & trimmed upper spine (kills blue excess!)
    inner_pts = np.vstack([
        dg.sample_bezier_3d([84.0, 0.0, 452.0], [108.0, 0.0, 496.0], [116.0, 0.0, 560.0], [22.0, 0.0, 594.0], 24)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 596.0], [22.0, 0.0, 622.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 666.0], [74.0, 0.0, 660.0], [118.0, 0.0, 678.0], [148.0, 0.0, 722.0], 18)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([106.0, 0.0, 452.0], [149.0, 0.0, 500.0], [171.0, 0.0, 558.0], [177.5, 0.0, 616.0], 28)[:, [0, 2]],
        dg.sample_bezier_3d([177.5, 0.0, 618.0], [176.5, 0.0, 656.0], [170.5, 0.0, 695.0], [154.0, 0.0, 722.0], 26)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.8 + 10.2 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 7.2 + 6.8 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_pts[:ml], outer_pts[:ml], t_in, t_md, thick_edge=0.82, hollow_k=0.38, add_edge_fuller_step=True)

    # Crisp raised forged perimeter cheek rim along upper & lower blade spines + chiseled bevel ridge!
    fuller_pts = np.column_stack([outer_pts[:ml][4:-4, 0] - 30.0, np.zeros(ml - 8), outer_pts[:ml][4:-4, 1]])
    f_rib = dg.sweep_3d_sculpted_arm(fuller_pts + np.array([0.0, 7.6, 0.0]), 2.8, 2.2, profile="gothic_keel")
    rim_top = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([24.0, 0.0, 668.0], [74.0, 0.0, 662.0], [114.0, 0.0, 680.0], [138.0, 0.0, 710.0], 20),
        3.2, 11.2, profile="gothic_keel",
    )
    rim_bot = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([24.0, 0.0, 594.0], [88.0, 0.0, 568.0], [104.0, 0.0, 514.0], [92.0, 0.0, 466.0], 20),
        3.2, 10.6, profile="gothic_keel",
    )

    cheek_poly = [(18.0, 592.0), (74.0, 580.0), (88.0, 608.0), (88.0, 648.0), (74.0, 676.0), (18.0, 670.0)]
    cheek_pos, d_cut = lego.lego_dwarven_diamond_cheek(cheek_poly, (98.4, 627.3), diamond_half_w=23.2, diamond_half_h=22.8, base_half_y=19.4)
    blade = dg.batch_diff(dg.batch_union([blade_raw, f_rib, dg.mirror_y(f_rib), rim_top, rim_bot, cheek_pos]), [d_cut])

    poll = lego.lego_dwarven_war_poll(x_socket=-16.0, x_block_end=-102.0, x_spike_tip=-158.0, z_center=631.0, half_z=40.0, half_y=28.5)
    return dg.batch_union([pom, haft, grip_1, grip_2, wood_ring, socket, blade, poll])


def build_b1_v2_r3() -> mf.Manifold:
    """
    B1_Cathedral Dagger V2_R3 — Merging PartMacro 7.8 + Full 7.4 Strengths Toward 8.8–9.2+!
      1. `lego_cathedral_arcade_crossguard` V2.3: Slims thick slab rails -40% into crisp stepped
         Gothic cornice, delicate shallow trefoil fillets (ZERO jagged teeth!), & slender tiered
         Gothic pinnacle turrets + hanging finials at both crossguard tips!
      2. `lego_cathedral_ricasso_shrine` V2.3: Narrowed razor-flush inlaid single tall Gothic
         lancet reliquary niche (`half_w_base=14.8, half_y_flush=3.8, n_lancets=1`) — kills wide
         horizontal guard-top ledge & bulky bracket completely!
      3. `lego_cathedral_tabernacle_pommel` V2.3: Solid faceted octagonal architectural tabernacle
         w/ 8 deeply recessed miniature pointed-arch niches, 8 corner mini-pinnacles, & crocket spire!
      4. Barrel-swelled finely 14-fluted vertical Gothic colonnette grip (NO bulky mid-grip bead!).
    """
    bp = _load_bp_interp(get_paths()["v1_root"] / "00_Blueprints" / "B1_Cathedral_blueprint.json")

    pom = lego.lego_cathedral_tabernacle_pommel(z_tip=0.0, z_top=56.0, max_rx=17.8, max_ry=13.8)

    # Subtly barrel-swelled, tapered Gothic grip w/ fine dense vertical fluting (14 tight ribs, NO mid bead!)
    grip_c = dg.DaggerGripCarrier(
        54.0, 156.0, rx_mid=12.4, ry_mid=9.4, waist_pinch=0.0,
        rx_fn=lambda s: 10.6 + 2.4 * np.sin(np.pi * s) + 1.2 * s,
        ry_fn=lambda s: 8.2 + 1.8 * np.sin(np.pi * s) + 0.9 * s,
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=14, shaft_r=1.32, twist_deg=0.0, n_annulets=0)
    f_bot = dg.build_oval_ferrule_collar(58.5, 9.6, 13.6, 10.4, style="cathedral_stepped", segs=96)
    f_top = dg.build_oval_ferrule_collar(151.5, 10.2, 14.4, 11.0, style="cathedral_stepped", segs=96)

    guard = lego.lego_cathedral_arcade_crossguard(z_center=173.0, half_span=63.0, hub_radius=18.8, arch_sweep_mm=2.5, n_bays_per_wing=3, scale_y=1.0)
    shrine_pos, shrine_cuts = lego.lego_cathedral_ricasso_shrine(
        z_base=186.0, z_apex=256.0, half_w_base=14.8, half_y_flush=3.8, shoulder_pinnacle_x=15.8, n_lancets=1,
    )

    z_bl0, bl_len = 186.0, 219.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.45 * t
        w = max(0.45, w_bp)
        ht = 7.4 * (1.0 - 0.66 * (u ** 1.05))
        if 0.30 < u < 0.89:
            tf = (u - 0.30) / 0.59
            fw = 0.32 * (1.0 - 0.25 * tf)
            fd = 0.66 * (math.sin(math.pi * tf) ** 0.45)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=144, hollow_k=0.56)
    blade = dg.batch_diff(blade, shrine_cuts)
    return dg.batch_union([pom, grip, f_bot, f_top, guard, shrine_pos, blade])


def build_a2_v2_r3() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V2_R3 — Pushing Our 8.0 PartMacro / 7.9 Full Champion to 9.0+!
      1. CRITICAL BUGFIX: Cuts `[c_lo, c_hi]` AFTER unioning `blade + winged_socket` so the
         crescent-D cutouts stay 100% RAZOR-CLEAR & UNOBSTRUCTED with crisp inner chamfers!
      2. `lego_gothic_winged_socket` V2.3: Smooth CONCAVE-CURVED Gothic wing-brackets (replaces
         flat bowtie facets!) + deeply 10-fluted vertical barrel + sleek flared octagonal upper
         socket collar beneath a slender 4-faceted diamond top halberd spike (ZERO spike-base bloat!).
      3. Sweeps upper & lower crescent horns into longer razor-sharp hooked points + sharpens
         primary forged bevel ridge line + adds crisp stepped dorsal spur/notch on crow-beak spine!
      4. Deeper sculpted segmented spine ribbing & bolder flared collars along S-curved shaft +
         wider, heavier Gothic pincer claw-pommel!
    """
    s_h = np.linspace(0.0, 1.0, 76)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(z_h, [65, 114, 190, 266, 342, 380, 456, 532, 608, 670], [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0])
    rx_h = np.interp(z_h, [65, 114, 228, 342, 456, 570, 670], [20.4, 16.6, 13.8, 14.6, 17.6, 20.4, 14.0])

    shaft = lego.lego_curved_shaft_with_recessed_panels(
        z_h, cx_h, rx_h, ry_scale=0.76, rail_radius=2.8,
        rib_zones=[(104.0, 244.0), (294.0, 438.0)], rib_pitch_mm=13.5,
        collar_specs=[(82.0, 25.5, 30.0), (268.0, 22.8, 34.0), (462.0, 26.0, 36.0)],
        collar_style="stepped_flanged",
    )

    # Slender, razor-crisp 4-faceted diamond halberd top spike (ZERO bloated base!)
    spear = dg.build_sculpted_blade(
        646.0, 118.0,
        lambda u: (
            5.0 - 15.6 * ((1.0 - u) ** 0.88),
            5.0 + 15.6 * ((1.0 - u) ** 0.88),
            5.0,
            10.8 * (1.0 - 0.74 * (u ** 0.95)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=64,
    )

    # Heavier Gothic claw-pommel shoulders flaring wider into sharp inward-curving pincer talons!
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 80.0], [-30.0, 0.0, 70.0], [-54.0, 0.0, 42.0], [-11.0, 0.0, 0.5], 36)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 80.0], [38.0, 0.0, 70.0], [62.0, 0.0, 42.0], [21.0, 0.0, 0.5], 36)
    pom_spike = dg.revolve_profile_rz([(0.0, 8.0), (0.8, 12.0), (5.0, 26.0), (11.8, 48.0), (18.2, 70.0), (21.5, 84.0), (0.0, 84.0)], segs=8).translate([5.0, 0.0, 0.0])
    pom = dg.batch_union([
        pom_spike,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(13.2, 0.8, 36), np.linspace(10.8, 0.75, 36), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(13.6, 0.8, 36), np.linspace(10.8, 0.75, 36), profile="gothic_keel"),
    ])

    # Extended razor-sharp hooked crescent horns w/ slender concave inner throat (ZERO web bloat!)
    inner_c = np.vstack([
        dg.sample_bezier_3d([66.0, 0.0, 444.0], [82.0, 0.0, 494.0], [72.0, 0.0, 540.0], [16.0, 0.0, 560.0], 22)[:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 562.0], [16.0, 0.0, 589.0], [16.0, 0.0, 616.0], [16.0, 0.0, 626.0], 18)[1:, [0, 2]],
        dg.sample_bezier_3d([16.0, 0.0, 628.0], [72.0, 0.0, 646.0], [82.0, 0.0, 692.0], [66.0, 0.0, 740.0], 22)[1:, [0, 2]],
    ])
    outer_c = np.vstack([
        dg.sample_bezier_3d([72.0, 0.0, 442.0], [134.0, 0.0, 476.0], [163.0, 0.0, 534.0], [165.0, 0.0, 589.0], 31)[:, [0, 2]],
        dg.sample_bezier_3d([165.0, 0.0, 591.0], [163.0, 0.0, 646.0], [134.0, 0.0, 704.0], [72.0, 0.0, 742.0], 31)[1:, [0, 2]],
    ])
    ml = min(len(inner_c), len(outer_c))
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 7.4 + 9.2 * np.exp(-(((ts - 0.50) / 0.24) ** 2))
    t_md = 6.2 + 6.4 * np.exp(-(((ts - 0.50) / 0.30) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_c[:ml], outer_c[:ml], t_in, t_md, thick_edge=0.72, hollow_k=0.44, add_edge_fuller_step=True)
    # Crisp forged primary bevel ridge line paralleling the crescent cutting edge!
    b_ridge = np.column_stack([outer_c[:ml][5:-5, 0] - 24.0, np.zeros(ml - 10), outer_c[:ml][5:-5, 1]])
    b_rib = dg.sweep_3d_sculpted_arm(b_ridge + np.array([0.0, 6.2, 0.0]), 2.2, 1.8, profile="gothic_keel")

    # Clean crescent-D cutouts with crisp inner bevel chamfers (`x=75..124`, completely unobstructed!)
    c_lo = lego.lego_smooth_crescent_cutter(512.0, 580.0, 75.0, 124.0, bow_out=9.5, bow_in=5.5, half_depth_y=28.0, bevel_out=3.2, bevel_y=4.0)
    c_hi = lego.lego_smooth_crescent_cutter(598.0, 666.0, 75.0, 124.0, bow_out=9.5, bow_in=5.5, half_depth_y=28.0, bevel_out=3.2, bevel_y=4.0)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [140.0, 0.0, 589.0]]),
        np.array([8.8, 6.4, 5.0, 3.0]), np.array([13.2, 10.0, 8.6, 5.2]), profile="gothic_keel",
    )

    # Slimmer, deeper-hooking raptor crow-beak talon (`x=-156, z=516`) w/ CRISP STEPPED DORSAL SPUR/NOTCH!
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 624.0], [-14.0, 0.0, 624.0], [-24.0, 0.0, 628.0], [-30.0, 0.0, 636.0], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-30.0, 0.0, 636.0], [-34.0, 0.0, 624.0], [-38.0, 0.0, 616.0], [-42.0, 0.0, 614.0], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-42.0, 0.0, 614.0], [-82.0, 0.0, 612.0], [-128.0, 0.0, 582.0], [-156.0, 0.0, 514.0], 24)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 568.0], [-44.0, 0.0, 582.0], [-104.0, 0.0, 568.0], [-154.5, 0.0, 515.0], 36)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(beak_top[:nb], beak_bot[:nb], 11.4 * (1.0 - 0.89 * tb) + 0.80, 9.2 * (1.0 - 0.86 * tb) + 0.70, thick_edge=0.75, hollow_k=0.34, add_edge_fuller_step=False)
    beak_sp = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([2.0, 0.0, 598.0], [-52.0, 0.0, 600.0], [-114.0, 0.0, 574.0], [-155.0, 0.0, 515.0], 32),
        np.linspace(4.8, 0.85, 32), np.linspace(12.8, 1.3, 32), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_sp])

    # V2.3 Flowing Concave-Curved Gothic Winged Socket + Deep Fluted Barrel + Flared Upper Octagonal Collar!
    winged_socket = lego.lego_gothic_winged_socket(cx=5.0, cz=590.0, half_y=18.8, span_right=64.0, span_left=58.0, span_vert=52.0)

    # CRITICAL: Subtract `[c_lo, c_hi]` AFTER unioning `blade + winged_socket` so crescent cutouts stay 100% RAZOR-CLEAN!
    head = dg.batch_union([dg.batch_diff(dg.batch_union([blade_raw, b_rib, dg.mirror_y(b_rib), winged_socket]), [c_lo, c_hi]), mid_strut])
    return dg.batch_union([pom, shaft, spear, head, back_beak])


# ==============================================================================
# V2 ROUND 4 — BLUEPRINT-LOCKED 9.0+ MUSEUM MASTERWORK CONVERGENCE!
# ==============================================================================
def build_a1_v2_r4() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V2_R4 — Forked cleanly from V2_R2 (7.6 Full, 90.5% Sil-IoU):
      1. Opens diamond cheek cutout +18% (`inner_ratio=0.66`) -> razor-clean pierced window
         (kills blue diamond fill!) + trims upper/lower inner throat webbing!
      2. Keeps V2_R2's full long sharp back-spike (`x=-166mm`) WITH V2.4's fixed 64mm Y-depth
         & solid multi-tiered stepped anvil block (ZERO hollow C-pocket, ZERO slotted gaps!)
      3. Keeps V2_R2's crisp `2.1mm` stitched leather grip strictly on lower bays (`Z=118..360`),
         leaving a generous clean smooth wooden upper shaft (`Z=368..540`) + framed vertical
         Dwarven knotwork langet sleeve (`Z=540..578`)!
    """
    pom = lego.lego_dwarven_octagonal_pommel(z_tip=0.0, z_top=118.0, max_r=34.8, neck_r=22.4, scale_y=0.92)
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.3, 108.0), (22.3, 682.0), (19.0, 688.0), (0.0, 690.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    # Crisp 2.1mm stitched leather ONLY on lower grip bays (`Z=118..362`); Z=368..540 is smooth bare wood!
    grip_1 = lego.lego_dwarven_leather_grip_bay(118.0, 224.0, rx=22.4, ry=19.8, n_wraps=3, relief_depth_mm=2.05, end_collars=True)
    grip_2 = lego.lego_dwarven_leather_grip_bay(232.0, 362.0, rx=22.4, ry=19.8, n_wraps=4, relief_depth_mm=2.05, end_collars=True)
    wood_ring = dg.revolve_profile_rz(
        [(0.0, -8.5), (22.0, -8.5), (27.4, -4.5), (25.4, 0.0), (27.4, 4.5), (22.0, 8.5), (0.0, 8.5)],
        segs=16, scale_x=1.0, scale_y=0.90,
    ).translate([0.0, 0.0, 498.0])

    # Deep 6-col Dwarven knotwork socket + vertical framed knotwork langet sleeve + bolder stepped crown cap!
    socket = lego.lego_dwarven_knotwork_socket(
        z0=578.0, z1=684.0, rx=29.0, ry=26.8, relief_depth_mm=3.4, cols=6, rows=2,
        include_top_crown=True, include_lower_langet=True,
    )
    # Slightly taller crisp stepped top cap accent matching target crown silhouette (`Z=684..698`)
    crown_cap = dg.revolve_profile_rz(
        [(0.0, 680.0), (31.0, 680.0), (31.5, 686.0), (24.0, 693.0), (12.0, 698.0), (0.0, 699.5)],
        segs=8, scale_x=1.0, scale_y=0.92,
    )

    # Trimmed crisp concave upper & lower blade throats + sharp hooked lower beard tip!
    inner_pts = np.vstack([
        dg.sample_bezier_3d([86.0, 0.0, 452.0], [110.0, 0.0, 496.0], [116.0, 0.0, 560.0], [22.0, 0.0, 594.0], 24)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 596.0], [22.0, 0.0, 622.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 666.0], [74.0, 0.0, 658.0], [118.0, 0.0, 676.0], [148.0, 0.0, 722.0], 18)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([106.0, 0.0, 452.0], [149.0, 0.0, 500.0], [171.0, 0.0, 558.0], [177.5, 0.0, 616.0], 28)[:, [0, 2]],
        dg.sample_bezier_3d([177.5, 0.0, 618.0], [176.5, 0.0, 656.0], [170.5, 0.0, 695.0], [154.0, 0.0, 722.0], 26)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.8 + 10.2 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 7.2 + 6.8 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_pts[:ml], outer_pts[:ml], t_in, t_md, thick_edge=0.82, hollow_k=0.38, add_edge_fuller_step=True)
    fuller_pts = np.column_stack([outer_pts[:ml][4:-4, 0] - 30.0, np.zeros(ml - 8), outer_pts[:ml][4:-4, 1]])
    f_rib = dg.sweep_3d_sculpted_arm(fuller_pts + np.array([0.0, 7.6, 0.0]), 2.8, 2.2, profile="gothic_keel")

    cheek_poly = [(18.0, 592.0), (74.0, 580.0), (88.0, 608.0), (88.0, 648.0), (74.0, 676.0), (18.0, 670.0)]
    cheek_pos, d_cut = lego.lego_dwarven_diamond_cheek(cheek_poly, (98.4, 627.3), diamond_half_w=23.2, diamond_half_h=22.8, base_half_y=19.6, inner_ratio=0.66)
    blade = dg.batch_diff(dg.batch_union([blade_raw, f_rib, dg.mirror_y(f_rib), cheek_pos]), [d_cut])

    # Full long sharp pyramid spike (`x=-166mm`) + FIXED exact 64mm Y-depth + solid stepped anvil block!
    poll = lego.lego_dwarven_war_poll(x_socket=-16.0, x_block_end=-102.0, x_spike_tip=-166.0, z_center=631.0, half_z=40.5, half_y=28.5)
    return dg.batch_union([pom, haft, grip_1, grip_2, wood_ring, socket, crown_cap, blade, poll])


def build_b1_v2_r4() -> mf.Manifold:
    """
    B1_Cathedral Dagger V2_R4 — Synthesizing V1_IT05 (7.6 Full) + V2_R2 (7.9 PartMacro):
      1. `lego_cathedral_arcade_crossguard` V2.4: Gently upturned cambered Gothic Cathedral Arch
         (`arch_sweep_mm=8.0`), 4 crisp repeated pointed-arch arcade bays/wing, slender top
         spire-crockets, clean scalloped under-cusps (ZERO cone spikes!), vertical tiered Gothic
         pinnacle turrets + pierced quatrefoils at BOTH tips, & deeper 8-petal rose hub!
      2. `lego_cathedral_ricasso_shrine` V2.4: Razor-flush TWIN-LANCET cathedral window portal
         (`n_lancets=2`, `half_y_flush=4.2`, `half_w_base=16.4`, ZERO wide guard-top ledge!).
      3. `lego_cathedral_tabernacle_pommel` V2.3: Solid faceted octagonal architectural reliquary
         tabernacle w/ 8 deeply recessed miniature arches & 8 corner pinnacles (kills open cage!).
      4. Classic 8-shaft fluted Gothic colonnette grip w/ crisp stepped cathedral collars!
    """
    bp = _load_bp_interp(get_paths()["v1_root"] / "00_Blueprints" / "B1_Cathedral_blueprint.json")

    pom = lego.lego_cathedral_tabernacle_pommel(z_tip=0.0, z_top=56.0, max_rx=18.0, max_ry=14.0)

    grip_c = dg.DaggerGripCarrier(
        54.0, 156.0, rx_mid=12.4, ry_mid=9.4, waist_pinch=0.0,
        rx_fn=lambda s: 11.4 + 1.4 * (s ** 1.1) + 2.0 * ((2.0 * s - 1.0) ** 2),
        ry_fn=lambda s: 8.8 + 1.0 * (s ** 1.1) + 1.4 * ((2.0 * s - 1.0) ** 2),
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=10, shaft_r=1.82, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(59.0, 11.4, 14.6, 11.2, style="cathedral_stepped", segs=96)
    r_bot = dg.build_oval_twisted_rope_ring(65.2, 13.4, 10.2, n_twists=24, strand_r=0.98)
    f_top = dg.build_oval_ferrule_collar(150.6, 11.8, 15.6, 11.8, style="cathedral_stepped", segs=96)
    r_top = dg.build_oval_twisted_rope_ring(144.2, 14.0, 10.6, n_twists=24, strand_r=0.98)

    guard = lego.lego_cathedral_arcade_crossguard(z_center=172.0, half_span=63.0, hub_radius=19.2, arch_sweep_mm=8.0, n_bays_per_wing=4, scale_y=1.0)
    shrine_pos, shrine_cuts = lego.lego_cathedral_ricasso_shrine(
        z_base=186.0, z_apex=256.0, half_w_base=16.4, half_y_flush=4.2, shoulder_pinnacle_x=17.4, n_lancets=2,
    )

    z_bl0, bl_len = 186.0, 219.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.48 * t
        w = max(0.48, w_bp)
        ht = 7.4 * (1.0 - 0.65 * (u ** 1.05))
        if 0.30 < u < 0.89:
            tf = (u - 0.30) / 0.59
            fw = 0.32 * (1.0 - 0.25 * tf)
            fd = 0.64 * (math.sin(math.pi * tf) ** 0.46)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=144, hollow_k=0.55)
    blade = dg.batch_diff(blade, shrine_cuts)
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, shrine_pos, blade])


def build_a2_v2_r4() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V2_R4 — DRIVING OUR 8.2 FULL / 8.1 PART CHAMPION TO 9.0+!!
      1. BLUEPRINT-EXACT 19-STATION CRESCENT BLADE (`Z=434..744`, tips at exact `[54,434]` & `[53,744]`,
         outer belly `158.5mm`, inner throat exact to blueprint -> ZERO red horn deficits & ZERO blue
         upper-inner web excess!) + razor-crisp primary forged bevel step + exact blueprint cutouts!
      2. SLEEK CONCAVE-FLARED UPPER SOCKET CAP (`z=634..668`) seamlessly seating the exact blueprint
         4-faceted diamond halberd top spike (`z=660..760`, razor facets, zero boxy block!)
      3. FINER NEEDLE-SHARP RAPTOR CROW-BEAK (`x=-148, z=530`, exact blueprint!) w/ crisp dorsal
         step-notch (`x=-26, z=622`) and sharp lateral fuller ridge!
      4. TALLER FLARED BRONZE UPPER SHAFT NECK RELIEF (`z=460..526`), denser segmented ribbed spine
         grip (`rib_pitch=10.5mm`), flared Gothic side-lugs on the pommel collar (`z=76..92`), &
         sharper central downward cusp between the wider pincer talons!
    """
    s_h = np.linspace(0.0, 1.0, 80)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(z_h, [65, 114, 190, 266, 342, 380, 456, 532, 608, 670], [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0])
    rx_h = np.interp(z_h, [65, 114, 228, 342, 456, 570, 670], [20.4, 16.6, 13.8, 14.6, 17.6, 19.8, 14.0])

    shaft = lego.lego_curved_shaft_with_recessed_panels(
        z_h, cx_h, rx_h, ry_scale=0.76, rail_radius=2.8,
        rib_zones=[(102.0, 244.0), (294.0, 444.0)], rib_pitch_mm=10.5,
        collar_specs=[(82.0, 25.5, 30.0), (268.0, 23.6, 38.0), (470.0, 25.4, 34.0)],
        collar_style="stepped_flanged",
    )
    # Taller flared fluted bronze upper shaft neck collar transitioning cleanly into the winged socket (`z=486..540`)!
    neck_c = dg.DaggerGripCarrier(
        486.0, 540.0, rx_mid=19.2, ry_mid=16.5, waist_pinch=0.08,
        curve_x_fn=lambda s: np.interp(486.0 + s * 54.0, z_h, cx_h),
    )
    upper_neck_relief = neck_c.build_core_manifold(n_theta=64, n_z=24, flute_count=10, flute_depth=1.35)

    # Exact Blueprint 4-Faceted Diamond Halberd Top Spike (`Z=662..760`, tip @ x=+4.8, z=760!)
    spear_zs = np.array([662.0, 674.0, 684.0, 703.0, 722.0, 741.0, 760.0])
    spear_hw = np.array([15.2, 14.4, 13.6, 11.4, 8.4, 5.4, 0.55])
    spear = dg.build_sculpted_blade(
        662.0, 98.0,
        lambda u: (
            4.8 - float(np.interp(662.0 + u * 98.0, spear_zs, spear_hw)),
            4.8 + float(np.interp(662.0 + u * 98.0, spear_zs, spear_hw)),
            4.8,
            10.6 * (1.0 - 0.78 * (u ** 0.92)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=64,
    )

    # Wider Gothic Claw-Pommel + FLARED WING-LIKE COLLAR SIDE-LUGS (`z=74..94`) + SHARPER CENTRAL DOWNWARD CUSP!
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 80.0], [-30.0, 0.0, 70.0], [-54.0, 0.0, 42.0], [-11.0, 0.0, 0.5], 36)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 80.0], [38.0, 0.0, 70.0], [62.0, 0.0, 42.0], [21.0, 0.0, 0.5], 36)
    pom_cusp = dg.revolve_profile_rz([(0.0, 4.0), (0.6, 8.0), (4.6, 24.0), (11.5, 48.0), (18.2, 70.0), (21.5, 84.0), (0.0, 84.0)], segs=8).translate([5.0, 0.0, 0.0])
    # Flared Gothic side-wing lugs crowning the pommel collar (`x = -34..+44 @ z=82`)!
    lug_l = dg.sweep_3d_sculpted_arm(dg.sample_bezier_3d([-14.0, 0.0, 82.0], [-26.0, 0.0, 86.0], [-34.0, 0.0, 92.0], [-36.0, 0.0, 96.0], 14), np.linspace(6.0, 1.0, 14), np.linspace(5.5, 0.9, 14), profile="gothic_keel")
    lug_r = dg.sweep_3d_sculpted_arm(dg.sample_bezier_3d([24.0, 0.0, 82.0], [36.0, 0.0, 86.0], [44.0, 0.0, 92.0], [46.0, 0.0, 96.0], 14), np.linspace(6.0, 1.0, 14), np.linspace(5.5, 0.9, 14), profile="gothic_keel")
    pom = dg.batch_union([
        pom_cusp, lug_l, lug_r,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(13.2, 0.8, 36), np.linspace(10.8, 0.75, 36), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(13.6, 0.8, 36), np.linspace(10.8, 0.75, 36), profile="gothic_keel"),
    ])

    # BLUEPRINT-EXACT 19-STATION CRESCENT BLADE (`Z = 434..744`) — 100% locked to A2_blueprint.json!
    z_bp = np.array([434, 437, 456, 475, 494, 513, 532, 551, 570, 589, 608, 627, 646, 665, 684, 703, 722, 741, 744], dtype=np.float64)
    x_out_bp = np.array([54, 68, 97, 116.5, 131, 142, 150, 155, 157.5, 158.5, 158.5, 154, 150, 142, 131, 115.5, 97, 68, 53], dtype=np.float64)
    x_in_bp = np.array([53.5, 55.5, 65, 73.5, 77, 73.5, 71, 56, 18, 18, 18, 58, 71, 73.5, 77, 73.5, 66, 54, 52.5], dtype=np.float64)
    z_dense = np.linspace(434.0, 744.0, 72)
    outer_c = np.column_stack([np.interp(z_dense, z_bp, x_out_bp), z_dense])
    inner_c = np.column_stack([np.interp(z_dense, z_bp, x_in_bp), z_dense])

    ts = np.linspace(0.0, 1.0, len(z_dense))
    t_in = 7.0 + 9.4 * np.exp(-(((ts - 0.50) / 0.22) ** 2))
    t_md = 5.8 + 6.6 * np.exp(-(((ts - 0.50) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_c, outer_c, t_in, t_md, thick_edge=0.70, hollow_k=0.46, add_edge_fuller_step=True)
    # Crisp stepped primary bevel ridge line separating outer cutting edge from recessed inner blade face!
    b_ridge = np.column_stack([outer_c[6:-6, 0] - 24.0, np.zeros(len(z_dense) - 12), outer_c[6:-6, 1]])
    b_rib = dg.sweep_3d_sculpted_arm(b_ridge + np.array([0.0, 6.0, 0.0]), 2.1, 1.85, profile="gothic_keel")

    # Exact Blueprint Twin Crescent-D Cutouts (`x=77..119, z=520..580` & `598..658`) w/ crisp inner chamfers!
    c_lo = lego.lego_smooth_crescent_cutter(519.0, 580.0, 77.0, 119.0, bow_out=9.0, bow_in=5.0, half_depth_y=28.0, bevel_out=3.0, bevel_y=3.8)
    c_hi = lego.lego_smooth_crescent_cutter(598.0, 659.0, 77.0, 119.0, bow_out=9.0, bow_in=5.0, half_depth_y=28.0, bevel_out=3.0, bevel_y=3.8)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [138.0, 0.0, 589.0]]),
        np.array([8.6, 6.2, 4.8, 2.8]), np.array([13.2, 10.0, 8.6, 5.2]), profile="gothic_keel",
    )

    # Blueprint-Exact Needle-Sharp Raptor Crow-Beak (`x=-148, z=530`, crisp dorsal notch @ `x=-26, z=622`, sharp fuller ridge!)
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 620.0], [-10.0, 0.0, 620.0], [-18.0, 0.0, 624.0], [-24.0, 0.0, 631.0], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-24.0, 0.0, 631.0], [-28.0, 0.0, 622.0], [-32.0, 0.0, 614.0], [-38.0, 0.0, 612.0], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-38.0, 0.0, 612.0], [-78.0, 0.0, 610.0], [-122.0, 0.0, 584.0], [-148.0, 0.0, 529.0], 24)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 568.0], [-42.0, 0.0, 580.0], [-98.0, 0.0, 568.0], [-146.8, 0.0, 530.0], 36)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(beak_top[:nb], beak_bot[:nb], 11.2 * (1.0 - 0.90 * tb) + 0.72, 9.0 * (1.0 - 0.87 * tb) + 0.65, thick_edge=0.70, hollow_k=0.38, add_edge_fuller_step=False)
    beak_sp = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([2.0, 0.0, 597.0], [-48.0, 0.0, 599.0], [-108.0, 0.0, 578.0], [-147.2, 0.0, 530.0], 32),
        np.linspace(4.4, 0.75, 32), np.linspace(12.6, 1.15, 32), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_sp])

    # V2.4 Concave-Curved Gothic Winged Socket + Deep 10-Flute Barrel + Concave-Flared Socket Cap!
    winged_socket = lego.lego_gothic_winged_socket(cx=5.0, cz=589.2, half_y=18.8, span_right=64.0, span_left=56.0, span_vert=50.0)

    head = dg.batch_union([dg.batch_diff(dg.batch_union([blade_raw, b_rib, dg.mirror_y(b_rib), winged_socket]), [c_lo, c_hi]), mid_strut])
    return dg.batch_union([pom, shaft, upper_neck_relief, spear, head, back_beak])


# ==============================================================================
# V2 ROUND 5 — FINAL 9.0+ MUSEUM MASTERWORK PUSH (ANALYTICAL METAL + DISPLACED LEATHER!)
# ==============================================================================
def build_a1_v2_r5() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V2_R5 — Synthesizing V1_IT05's 8.1 PartMacro Analytical Metalwork
    with V2's Displaced Stitched Leather Grip + Exact A1_Part (8.1 -> 9.5) Blueprint:
      1. RAZOR-CRISP ANALYTICAL 3D INTERWOVEN DWARVEN KNOTWORK SOCKET (true crisp `cnc_hex`
         over-under interlocking step-fretwork inside a raised rectangular border — ZERO blurry
         displacement!) + CHAMFERED RECTANGULAR LOWER LANGET SLEEVE (`Z=534..574`) w/ framed
         2-link analytical knotwork panel + clean unpatterned bare-wood upper shaft (`Z=366..534`)!
      2. PINCHED POLL NECK flaring sharply into corner-notched chamfered Dwarven anvil hammer block
         + crisp stepped octagonal collar boss seating the stout 4-sided pyramid spike (`x=-164mm`)!
      3. WIDE SMOOTH-SWEEPING FORGED CHEEK FRAME (zero V-notch!) + enlarged sharp beveled diamond
         through-cutout + pinched concave upper/lower blade throats + razor edge bevel plane!
      4. Thicker stepped shaft collars + supple displaced stitched leather lower grip (`Z=118..358`)!
    """
    # 1. Crisp Faceted Octagonal Pommel w/ Bold Stepped Shoulders (`Z=0..120`)
    pom = dg.revolve_profile_rz(
        [
            (0.0, 0.0), (1.2, 3.0), (13.0, 22.0), (25.0, 42.0), (35.8, 63.0),
            (36.0, 76.0), (30.2, 85.0), (31.8, 91.0), (26.5, 101.0), (23.2, 111.0), (23.2, 122.0), (0.0, 122.0),
        ],
        segs=8, scale_x=1.0, scale_y=0.92,
    )
    # 2. Stout Bare-Wood Shaft (`Z=108..690`) w/ Displaced Stitched Leather ONLY on Lower Grip (`Z=118..356`)!
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.6, 108.0), (22.6, 682.0), (19.0, 688.0), (0.0, 690.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    grip_1 = lego.lego_dwarven_leather_grip_bay(118.0, 222.0, rx=22.7, ry=20.0, n_wraps=3, relief_depth_mm=1.85, end_collars=False)
    grip_2 = lego.lego_dwarven_leather_grip_bay(234.0, 356.0, rx=22.7, ry=20.0, n_wraps=4, relief_depth_mm=1.85, end_collars=False)
    # Thicker, bolder stepped architectural bronze shaft rings (`z=120, 228, 360, 502`)!
    collars = []
    for zr, rw, rh in ((120.0, 29.0, 16.0), (228.0, 29.4, 22.0), (360.0, 29.8, 22.0), (502.0, 29.4, 20.0)):
        collars.append(
            dg.revolve_profile_rz(
                [(0.0, -rh*0.5), (rw*0.84, -rh*0.5), (rw*1.04, -rh*0.30), (rw*0.92, 0.0), (rw*1.04, rh*0.30), (rw*0.84, rh*0.5), (0.0, rh*0.5)],
                segs=16, scale_x=1.0, scale_y=0.90,
            ).translate([0.0, 0.0, zr])
        )

    # 3. RAZOR-CRISP ANALYTICAL DWARVEN SOCKET (`Z=574..688`) + CHAMFERED LOWER LANGET SLEEVE (`Z=530..574`)!
    socket = dg.revolve_profile_rz(
        [(0.0, 572.0), (27.8, 574.0), (32.2, 584.0), (29.4, 592.0), (29.4, 672.0), (32.2, 680.0), (26.0, 688.0), (14.0, 695.0), (0.0, 697.0)],
        segs=8, scale_x=1.04, scale_y=0.94,
    )
    # Chamfered rectangular lower langet sleeve directly beneath eye socket (`Z=530..574`) + top/bottom bands!
    langet = dg.make_beveled_xz_cutter(
        [(-24.0, 532.0), (24.0, 532.0), (26.0, 574.0), (-26.0, 574.0)],
        half_depth_y=24.8, bevel_out=-2.4, bevel_y=2.8,
    )
    langet_bot = dg.revolve_profile_rz(
        [(0.0, 524.0), (23.0, 524.0), (28.5, 528.0), (28.5, 534.0), (24.0, 538.0), (0.0, 538.0)],
        segs=8, scale_x=1.02, scale_y=0.92,
    )
    # True crisp analytical interlocking Dwarven braid/step-knotwork bars inside raised borders on BOTH socket & langet!
    knot_bars = []
    for sy in (+1.0, -1.0):
        # Socket raised rectangular frame + 2-column continuous interwoven diagonal braid (`Z=596..668`)
        f_pts = np.array([[-19.0, sy*27.8, 596.0], [19.0, sy*27.8, 596.0], [19.0, sy*27.8, 668.0], [-19.0, sy*27.8, 668.0], [-19.0, sy*27.8, 596.0]])
        knot_bars.append(dg.sweep_3d_sculpted_arm(f_pts, 2.5, 2.5, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        for ph in (+1.0, -1.0):
            ts_b = np.linspace(0.0, 1.0, 48)
            xs_b = 13.5 * np.sin(2.0 * math.pi * 1.5 * ts_b) * ph
            zs_b = 602.0 + ts_b * 60.0
            ys_b = sy * (28.2 + 1.45 * np.cos(2.0 * math.pi * 3.0 * ts_b) * ph)
            knot_bars.append(dg.sweep_3d_sculpted_arm(np.column_stack([xs_b, ys_b, zs_b]), 2.6, 2.2, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        # Lower langet framed 2-link analytical knotwork panel (`Z=538..568`)
        lf_pts = np.array([[-15.5, sy*24.4, 538.0], [15.5, sy*24.4, 538.0], [15.5, sy*24.4, 568.0], [-15.5, sy*24.4, 568.0], [-15.5, sy*24.4, 538.0]])
        knot_bars.append(dg.sweep_3d_sculpted_arm(lf_pts, 2.1, 2.1, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        for ph in (+1.0, -1.0):
            ts_l = np.linspace(0.0, 1.0, 28)
            xs_l = 10.5 * np.sin(2.0 * math.pi * 1.0 * ts_l) * ph
            zs_l = 542.0 + ts_l * 22.0
            ys_l = sy * (24.8 + 1.15 * np.cos(2.0 * math.pi * 2.0 * ts_l) * ph)
            knot_bars.append(dg.sweep_3d_sculpted_arm(np.column_stack([xs_l, ys_l, zs_l]), 2.1, 1.8, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    # 4. PINCHED CONCAVE NECK BEARDED BLADE + WIDE SWEEPING ANALYTICAL CHEEK FRAME + RAZOR DIAMOND CUTOUT!
    inner_pts = np.vstack([
        dg.sample_bezier_3d([88.0, 0.0, 452.0], [116.0, 0.0, 496.0], [122.0, 0.0, 562.0], [22.0, 0.0, 594.0], 24)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 596.0], [22.0, 0.0, 622.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 666.0], [78.0, 0.0, 654.0], [120.0, 0.0, 674.0], [148.0, 0.0, 722.0], 18)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([106.0, 0.0, 452.0], [149.0, 0.0, 500.0], [171.0, 0.0, 558.0], [177.5, 0.0, 616.0], 28)[:, [0, 2]],
        dg.sample_bezier_3d([177.5, 0.0, 618.0], [176.5, 0.0, 656.0], [170.5, 0.0, 695.0], [154.0, 0.0, 722.0], 26)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.6 + 10.0 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 7.0 + 6.8 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_pts[:ml], outer_pts[:ml], t_in, t_md, thick_edge=0.80, hollow_k=0.40, add_edge_fuller_step=True)
    fuller_pts = np.column_stack([outer_pts[:ml][4:-4, 0] - 30.0, np.zeros(ml - 8), outer_pts[:ml][4:-4, 1]])
    f_rib = dg.sweep_3d_sculpted_arm(fuller_pts + np.array([0.0, 7.6, 0.0]), 2.6, 2.2, profile="cnc_hex")

    # Wide smooth sweeping analytical Dwarven cheek plate (ZERO V-notch, crisp geometric border!) + pure double-rimmed diamond aperture!
    cheek_poly = [(18.0, 588.0), (80.0, 578.0), (104.0, 608.0), (104.0, 648.0), (80.0, 676.0), (18.0, 670.0)]
    cheek_plate = dg.make_beveled_xz_cutter(cheek_poly, half_depth_y=19.8, bevel_out=-5.6, bevel_y=5.4)
    for sy in (+1.0, -1.0):
        ch_border = np.array([[26.0, sy*19.4, 598.0], [74.0, sy*19.2, 592.0], [88.0, sy*18.6, 628.0], [74.0, sy*19.2, 664.0], [26.0, sy*19.4, 658.0], [26.0, sy*19.4, 598.0]])
        knot_bars.append(dg.sweep_3d_sculpted_arm(ch_border, 2.4, 2.2, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        # Crisp analytical Dwarven interlocking step-chevron inside cheek bolster (`x=34..74`)
        ch_in = np.array([[36.0, sy*19.6, 610.0], [56.0, sy*19.8, 628.0], [36.0, sy*19.6, 646.0]])
        knot_bars.append(dg.sweep_3d_sculpted_arm(ch_in, 2.2, 2.0, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    xc_d, zc_d = 98.4, 627.3
    d_t1 = [(xc_d, zc_d - 24.5), (xc_d + 24.8, zc_d), (xc_d, zc_d + 24.5), (xc_d - 24.8, zc_d)]
    d_t2 = [(xc_d, zc_d - 20.0), (xc_d + 20.2, zc_d), (xc_d, zc_d + 20.0), (xc_d - 20.2, zc_d)]
    d_in = [(xc_d, zc_d - 15.2), (xc_d + 15.6, zc_d), (xc_d, zc_d + 15.2), (xc_d - 15.6, zc_d)]
    df1 = dg.make_beveled_xz_cutter(d_t1, half_depth_y=15.4, bevel_out=-3.0, bevel_y=3.4)
    df2 = dg.make_beveled_xz_cutter(d_t2, half_depth_y=17.8, bevel_out=-2.0, bevel_y=2.6)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=40.0, bevel_out=3.6, bevel_y=4.8)
    blade = dg.batch_diff(dg.batch_union([blade_raw, f_rib, dg.mirror_y(f_rib), cheek_plate, df1, df2]), [d_cut])

    # 5. PINCHED POLL NECK FLARING INTO CORNER-NOTCHED CHAMFERED ANVIL BLOCK + OCTAGONAL BOSS + SHARP SPIKE!
    poll = lego.lego_dwarven_war_poll(x_socket=-16.0, x_block_end=-102.0, x_spike_tip=-164.0, z_center=631.0, half_z=41.5, half_y=28.5)
    return dg.batch_union([pom, haft, grip_1, grip_2, *collars, socket, langet, langet_bot, *knot_bars, blade, poll])


def build_b1_v2_r5() -> mf.Manifold:
    """
    B1_Cathedral Dagger V2_R5 — Pushing Our 8.2 PartMacro / 7.2 Full Champion to 8.8–9.2+!
      1. `lego_cathedral_arcade_crossguard` V2.5: Removes bulbous horizontal side-loops (`include_outer_quatrefoil=False`)
         -> pure slender faceted vertical Gothic turret finials (pointed top & bottom!), thin beveled crest rail
         (NO flared upper apron!), & +18% dominating 8-petal openwork Gothic Rose Window (`hub_radius=21.8`)!
      2. Elongates octagonal Cathedral Tabernacle Pommel spire cone +24% (`Z=0..64`) into a razor needle taper
         w/ flared corner pinnacles & micro-crockets along all 8 ridges!
      3. Subtle baluster-swelled 10-shaft fluted Gothic grip + shallower flush twin-lancet ricasso inside crisp blade bevel!
    """
    bp = _load_bp_interp(get_paths()["v1_root"] / "00_Blueprints" / "B1_Cathedral_blueprint.json")

    pom = lego.lego_cathedral_tabernacle_pommel(z_tip=0.0, z_top=64.0, max_rx=18.2, max_ry=14.2)

    grip_c = dg.DaggerGripCarrier(
        60.0, 156.0, rx_mid=12.4, ry_mid=9.4, waist_pinch=0.0,
        rx_fn=lambda s: 11.0 + 1.8 * np.sin(np.pi * s) + 1.2 * s,
        ry_fn=lambda s: 8.4 + 1.4 * np.sin(np.pi * s) + 0.9 * s,
    )
    grip = dg.build_clustered_colonnette_grip(grip_c, n_shafts=10, shaft_r=1.78, twist_deg=0.0, n_annulets=1)
    f_bot = dg.build_oval_ferrule_collar(64.5, 10.6, 14.4, 11.0, style="cathedral_stepped", segs=96)
    r_bot = dg.build_oval_twisted_rope_ring(70.4, 13.2, 10.0, n_twists=24, strand_r=0.92)
    f_top = dg.build_oval_ferrule_collar(150.6, 11.2, 15.2, 11.6, style="cathedral_stepped", segs=96)
    r_top = dg.build_oval_twisted_rope_ring(144.4, 13.8, 10.4, n_twists=24, strand_r=0.92)

    guard = lego.lego_cathedral_arcade_crossguard(
        z_center=172.0, half_span=63.0, hub_radius=21.8, arch_sweep_mm=8.0, n_bays_per_wing=4, scale_y=1.0, include_outer_quatrefoil=False,
    )
    shrine_pos, shrine_cuts = lego.lego_cathedral_ricasso_shrine(
        z_base=186.0, z_apex=256.0, half_w_base=15.8, half_y_flush=3.5, shoulder_pinnacle_x=16.8, n_lancets=2,
    )

    z_bl0, bl_len = 186.0, 219.0
    def blade_prof(u: float):
        z = z_bl0 + u * bl_len
        w_bp = 0.5 * float(bp["width"](z))
        if u > 0.94:
            t = (u - 0.94) / 0.06
            w_bp = w_bp * (1.0 - t) + 0.45 * t
        w = max(0.45, w_bp)
        ht = 7.4 * (1.0 - 0.65 * (u ** 1.05))
        if 0.28 < u < 0.89:
            tf = (u - 0.28) / 0.61
            fw = 0.30 * (1.0 - 0.25 * tf)
            fd = 0.68 * (math.sin(math.pi * tf) ** 0.45)
        else:
            fw, fd = 0.0, 0.0
        return -w, +w, 0.0, ht, fw, fd

    blade = dg.build_sculpted_blade(z_bl0, bl_len, blade_prof, section_kind="hollow_ground", n_steps=144, hollow_k=0.58)
    blade = dg.batch_diff(blade, shrine_cuts)
    return dg.batch_union([pom, grip, f_bot, r_bot, f_top, r_top, guard, shrine_pos, blade])


def build_a2_v2_r5() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V2_R5 — BREAKING 9.0+ / 10 ON OUR 8.2/8.1 CHAMPION!!
      1. OPENS BOTH CRESCENT CUTOUTS +24% (`x=67..125, z=510..582 & 596..668`) & slims `mid_strut`
         (`[6.8, 4.8, 3.6, 2.2]`) -> HUGE airy Gothic crescent negative space + continuous crisp planar bevels!
      2. WIDENS TOP 4-FACETED DIAMOND HALBERD SPEARHEAD BASE +35% (`half_w: 20.4 -> 16.5 -> 12.2 -> 8.6 -> 5.2 -> 0.5`)
         seated on high-res smoothly waisted concave-flared collar bolster (`segs=64`, zero polygonal faceting!)!
      3. HIGH-RES 8-FLUTE SOCKET BARREL (`n_theta=96, flute_depth=2.05`) + crisp double-stepped rings!
      4. DISPLACED SPIRAL-RIBBED GOTHIC GRIP WRAP tucked inside the longitudinal S-curve rails + double-beaded
         collars + sharper outward-flared pommel side-spurs!
    """
    s_h = np.linspace(0.0, 1.0, 84)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(z_h, [65, 114, 190, 266, 342, 380, 456, 532, 608, 670], [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0])
    rx_h = np.interp(z_h, [65, 114, 228, 342, 456, 570, 670], [20.4, 16.6, 13.8, 14.6, 17.6, 19.6, 14.0])

    shaft = lego.lego_curved_shaft_with_recessed_panels(
        z_h, cx_h, rx_h, ry_scale=0.76, rail_radius=2.9,
        rib_zones=[], rib_pitch_mm=10.0,
        collar_specs=[(82.0, 25.8, 30.0), (268.0, 24.0, 38.0), (470.0, 25.6, 34.0)],
        collar_style="stepped_flanged",
    )
    # Rich displaced helical stitched-leather/ribbed spine grip tucked cleanly along BOTH S-curve grip bays!
    from cosplaydad.cad.parts import relief_engine as re_eng
    hm_grip = re_eng.gen_crisscross_leather_heightmap(w=512, h=480, n_wraps=6, include_stitches=True)
    grip_bays = []
    for za, zb in ((100.0, 244.0), (292.0, 446.0)):
        gc = dg.DaggerGripCarrier(
            za, zb, rx_mid=14.4, ry_mid=11.2, waist_pinch=0.0,
            rx_fn=lambda s, a=za, b=zb: np.interp(a + s * (b - a), z_h, rx_h) * 0.94,
            ry_fn=lambda s, a=za, b=zb: np.interp(a + s * (b - a), z_h, rx_h) * 0.76,
            curve_x_fn=lambda s, a=za, b=zb: np.interp(a + s * (b - a), z_h, cx_h),
        )
        grip_bays.append(re_eng.build_displaced_cylindrical_sleeve(gc, hm_grip, max_depth_mm=1.65, base_offset_mm=-0.25, n_theta=160, n_z=96, z_margin_mm=1.0))

    neck_c = dg.DaggerGripCarrier(
        486.0, 540.0, rx_mid=19.2, ry_mid=16.5, waist_pinch=0.08,
        curve_x_fn=lambda s: np.interp(486.0 + s * 54.0, z_h, cx_h),
    )
    upper_neck_relief = neck_c.build_core_manifold(n_theta=96, n_z=26, flute_count=8, flute_depth=1.55)

    # +35% WIDER-BASE CRISP 4-FACETED DIAMOND HALBERD TOP SPEARHEAD (`Z=660..762`)!
    spear_zs = np.array([660.0, 672.0, 686.0, 704.0, 724.0, 742.0, 762.0])
    spear_hw = np.array([20.2, 18.8, 16.0, 12.6, 8.8, 5.2, 0.45])
    spear = dg.build_sculpted_blade(
        660.0, 102.0,
        lambda u: (
            4.8 - float(np.interp(660.0 + u * 102.0, spear_zs, spear_hw)),
            4.8 + float(np.interp(660.0 + u * 102.0, spear_zs, spear_hw)),
            4.8,
            12.2 * (1.0 - 0.80 * (u ** 0.92)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=72,
    )

    # Wider Gothic Claw-Pommel + SHARPER OUTWARD-FLARED SIDE-SPURS (`x=-40..+50`) + NEEDLE DOWNWARD CUSP!
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 80.0], [-30.0, 0.0, 70.0], [-54.5, 0.0, 42.0], [-11.0, 0.0, 0.5], 36)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 80.0], [38.0, 0.0, 70.0], [62.5, 0.0, 42.0], [21.0, 0.0, 0.5], 36)
    pom_cusp = dg.revolve_profile_rz([(0.0, 3.0), (0.5, 7.5), (4.6, 24.0), (11.5, 48.0), (18.4, 70.0), (21.6, 84.0), (0.0, 84.0)], segs=8).translate([5.0, 0.0, 0.0])
    lug_l = dg.sweep_3d_sculpted_arm(dg.sample_bezier_3d([-14.0, 0.0, 80.0], [-28.0, 0.0, 84.0], [-38.0, 0.0, 92.0], [-42.0, 0.0, 100.0], 16), np.linspace(6.2, 0.75, 16), np.linspace(5.6, 0.70, 16), profile="gothic_keel")
    lug_r = dg.sweep_3d_sculpted_arm(dg.sample_bezier_3d([24.0, 0.0, 80.0], [38.0, 0.0, 84.0], [48.0, 0.0, 92.0], [52.0, 0.0, 100.0], 16), np.linspace(6.2, 0.75, 16), np.linspace(5.6, 0.70, 16), profile="gothic_keel")
    pom = dg.batch_union([
        pom_cusp, lug_l, lug_r,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(13.2, 0.75, 36), np.linspace(10.8, 0.70, 36), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(13.6, 0.75, 36), np.linspace(10.8, 0.70, 36), profile="gothic_keel"),
    ])

    # BLUEPRINT-EXACT 19-STATION CRESCENT BLADE w/ CONTINUOUS PLANAR CHAMFER & +24% EXPANSIVE GOTHIC CUTOUTS!
    z_bp = np.array([434, 437, 456, 475, 494, 513, 532, 551, 570, 589, 608, 627, 646, 665, 684, 703, 722, 741, 744], dtype=np.float64)
    x_out_bp = np.array([54, 68, 97, 116.5, 131, 142, 150, 155, 157.5, 158.5, 158.5, 154, 150, 142, 131, 115.5, 97, 68, 53], dtype=np.float64)
    x_in_bp = np.array([53.5, 55.5, 65, 73.5, 77, 73.5, 71, 56, 18, 18, 18, 58, 71, 73.5, 77, 73.5, 66, 54, 52.5], dtype=np.float64)
    z_dense = np.linspace(434.0, 744.0, 80)
    outer_c = np.column_stack([np.interp(z_dense, z_bp, x_out_bp), z_dense])
    inner_c = np.column_stack([np.interp(z_dense, z_bp, x_in_bp), z_dense])

    ts = np.linspace(0.0, 1.0, len(z_dense))
    t_in = 7.0 + 9.4 * np.exp(-(((ts - 0.50) / 0.22) ** 2))
    t_md = 5.8 + 6.6 * np.exp(-(((ts - 0.50) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_c, outer_c, t_in, t_md, thick_edge=0.68, hollow_k=0.48, add_edge_fuller_step=True)
    b_ridge = np.column_stack([outer_c[6:-6, 0] - 24.0, np.zeros(len(z_dense) - 12), outer_c[6:-6, 1]])
    b_rib = dg.sweep_3d_sculpted_arm(b_ridge + np.array([0.0, 6.2, 0.0]), 2.0, 1.8, profile="gothic_keel")

    # +20% EXPANSIVE CLOSED GOTHIC CRESCENT CUTOUTS (`x=78..124, z=517..582 & 596..661`, strictly inside inner blade rim!)
    c_lo = lego.lego_smooth_crescent_cutter(517.0, 582.0, 78.0, 124.0, bow_out=9.5, bow_in=1.5, half_depth_y=30.0, bevel_out=3.0, bevel_y=3.8)
    c_hi = lego.lego_smooth_crescent_cutter(596.0, 661.0, 78.0, 124.0, bow_out=9.5, bow_in=1.5, half_depth_y=30.0, bevel_out=3.0, bevel_y=3.8)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [138.0, 0.0, 589.0]]),
        np.array([6.8, 4.8, 3.6, 2.2]), np.array([12.4, 9.4, 8.0, 4.8]), profile="gothic_keel",
    )

    # Blueprint-Exact Needle-Sharp Raptor Crow-Beak (`x=-148, z=530`) w/ crisp dorsal notch & continuous planar bevel!
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 620.0], [-10.0, 0.0, 620.0], [-18.0, 0.0, 624.0], [-24.0, 0.0, 631.0], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-24.0, 0.0, 631.0], [-28.0, 0.0, 622.0], [-32.0, 0.0, 614.0], [-38.0, 0.0, 612.0], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-38.0, 0.0, 612.0], [-78.0, 0.0, 610.0], [-122.0, 0.0, 584.0], [-148.0, 0.0, 529.0], 24)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 568.0], [-42.0, 0.0, 580.0], [-98.0, 0.0, 568.0], [-146.8, 0.0, 530.0], 36)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(beak_top[:nb], beak_bot[:nb], 11.0 * (1.0 - 0.90 * tb) + 0.68, 8.8 * (1.0 - 0.87 * tb) + 0.62, thick_edge=0.68, hollow_k=0.40, add_edge_fuller_step=False)
    beak_sp = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([2.0, 0.0, 597.0], [-48.0, 0.0, 599.0], [-108.0, 0.0, 578.0], [-147.2, 0.0, 530.0], 32),
        np.linspace(4.2, 0.70, 32), np.linspace(12.6, 1.10, 32), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_sp])

    winged_socket = lego.lego_gothic_winged_socket(cx=5.0, cz=589.2, half_y=18.8, span_right=64.0, span_left=56.0, span_vert=50.0)
    head = dg.batch_union([dg.batch_diff(dg.batch_union([blade_raw, b_rib, dg.mirror_y(b_rib), winged_socket]), [c_lo, c_hi]), mid_strut])
    return dg.batch_union([pom, shaft, *grip_bays, upper_neck_relief, spear, head, back_beak])


# ==============================================================================
# V2 ROUND 6 — SURGICAL MICRO-DEFECT PURGE ON OUR 8.1+ CHAMPIONS (`A1` & `A2`)
# ==============================================================================
def build_a1_v2_r6() -> mf.Manifold:
    """
    A1_Dwarven_Bearded_Axe V2_R6 — Purging EVERY micro-artifact from our 8.1 Full / 7.9 Part Champion:
      1. Eliminates blade bevel horn/beard pinch completely (`f_rib` tapered smoothly inside `[9:-9]`,
         zero protruding fold or spike; smooth continuous forged cutting-edge loft!).
      2. Rebuilds diamond cheek bezel & cutout cleanly (wider cheek envelope to x=114 -> zero clipped
         top/bottom diamond vertices; bolder deeper recessed diamond aperture centered at exact target
         `(96.0, 627.3)` + seamless raised chevron cheek rib bridging from the socket!).
      3. Cleans poll waist & hammer block facets (smooth pinched waist flaring cleanly into solid
         chamfered octagonal hammer block w/ zero vertical slot artifacts + crisp 4-sided pyramid spike!)
      4. Deeper, bolder layered analytical Dwarven knotwork on BOTH socket & lower langet sleeve +
         bold stepped bronze crown & shaft rings!
    """
    pom = dg.revolve_profile_rz(
        [
            (0.0, 0.0), (1.2, 3.0), (13.0, 22.0), (25.0, 42.0), (35.8, 63.0),
            (36.0, 76.0), (30.2, 85.0), (31.8, 91.0), (26.5, 101.0), (23.2, 111.0), (23.2, 122.0), (0.0, 122.0),
        ],
        segs=8, scale_x=1.0, scale_y=0.92,
    )
    haft = dg.revolve_profile_rz(
        [(0.0, 108.0), (22.6, 108.0), (22.6, 682.0), (19.0, 688.0), (0.0, 690.0)],
        segs=64, scale_x=1.0, scale_y=0.88,
    )
    grip_1 = lego.lego_dwarven_leather_grip_bay(118.0, 222.0, rx=22.7, ry=20.0, n_wraps=3, relief_depth_mm=1.85, end_collars=False)
    grip_2 = lego.lego_dwarven_leather_grip_bay(234.0, 356.0, rx=22.7, ry=20.0, n_wraps=4, relief_depth_mm=1.85, end_collars=False)
    collars = []
    for zr, rw, rh in ((120.0, 29.2, 16.0), (228.0, 29.6, 22.0), (360.0, 30.0, 22.0), (502.0, 29.4, 20.0)):
        collars.append(
            dg.revolve_profile_rz(
                [(0.0, -rh*0.5), (rw*0.84, -rh*0.5), (rw*1.04, -rh*0.30), (rw*0.92, 0.0), (rw*1.04, rh*0.30), (rw*0.84, rh*0.5), (0.0, rh*0.5)],
                segs=16, scale_x=1.0, scale_y=0.90,
            ).translate([0.0, 0.0, zr])
        )

    # Boldly stepped octagonal socket (`Z=574..698`) + chamfered lower langet sleeve (`Z=528..574`)!
    socket = dg.revolve_profile_rz(
        [(0.0, 572.0), (27.8, 574.0), (32.8, 584.0), (29.4, 592.0), (29.4, 672.0), (32.8, 680.0), (28.0, 689.0), (18.0, 696.0), (0.0, 699.0)],
        segs=8, scale_x=1.04, scale_y=0.94,
    )
    langet = dg.make_beveled_xz_cutter(
        [(-24.0, 530.0), (24.0, 530.0), (26.0, 574.0), (-26.0, 574.0)],
        half_depth_y=24.8, bevel_out=-2.4, bevel_y=2.8,
    )
    langet_bot = dg.revolve_profile_rz(
        [(0.0, 522.0), (23.0, 522.0), (29.0, 526.0), (29.0, 533.0), (24.0, 537.0), (0.0, 537.0)],
        segs=8, scale_x=1.02, scale_y=0.92,
    )
    # Deeper, bolder layered analytical Dwarven knotwork relief (+30% relief thickness -> museum clay contrast!)
    knot_bars = []
    for sy in (+1.0, -1.0):
        f_pts = np.array([[-19.5, sy*27.8, 595.0], [19.5, sy*27.8, 595.0], [19.5, sy*27.8, 669.0], [-19.5, sy*27.8, 669.0], [-19.5, sy*27.8, 595.0]])
        knot_bars.append(dg.sweep_3d_sculpted_arm(f_pts, 3.0, 3.2, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        for ph in (+1.0, -1.0):
            ts_b = np.linspace(0.0, 1.0, 52)
            xs_b = 14.0 * np.sin(2.0 * math.pi * 1.5 * ts_b) * ph
            zs_b = 601.0 + ts_b * 62.0
            ys_b = sy * (28.6 + 1.85 * np.cos(2.0 * math.pi * 3.0 * ts_b) * ph)
            knot_bars.append(dg.sweep_3d_sculpted_arm(np.column_stack([xs_b, ys_b, zs_b]), 3.1, 2.8, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        lf_pts = np.array([[-16.0, sy*24.4, 536.0], [16.0, sy*24.4, 536.0], [16.0, sy*24.4, 569.0], [-16.0, sy*24.4, 569.0], [-16.0, sy*24.4, 536.0]])
        knot_bars.append(dg.sweep_3d_sculpted_arm(lf_pts, 2.6, 2.8, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        for ph in (+1.0, -1.0):
            ts_l = np.linspace(0.0, 1.0, 32)
            xs_l = 11.0 * np.sin(2.0 * math.pi * 1.0 * ts_l) * ph
            zs_l = 541.0 + ts_l * 23.0
            ys_l = sy * (25.2 + 1.45 * np.cos(2.0 * math.pi * 2.0 * ts_l) * ph)
            knot_bars.append(dg.sweep_3d_sculpted_arm(np.column_stack([xs_l, ys_l, zs_l]), 2.6, 2.3, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    # Smooth, continuous forged bearded axe blade (ZERO horn/beard fold artifacts!)
    inner_pts = np.vstack([
        dg.sample_bezier_3d([90.0, 0.0, 454.0], [112.0, 0.0, 498.0], [118.0, 0.0, 562.0], [22.0, 0.0, 594.0], 26)[:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 596.0], [22.0, 0.0, 622.0], [22.0, 0.0, 646.0], [22.0, 0.0, 666.0], 14)[1:, [0, 2]],
        dg.sample_bezier_3d([22.0, 0.0, 666.0], [76.0, 0.0, 658.0], [118.0, 0.0, 678.0], [148.0, 0.0, 722.0], 20)[1:, [0, 2]],
    ])
    outer_pts = np.vstack([
        dg.sample_bezier_3d([108.0, 0.0, 454.0], [149.0, 0.0, 500.0], [171.0, 0.0, 558.0], [177.5, 0.0, 616.0], 30)[:, [0, 2]],
        dg.sample_bezier_3d([177.5, 0.0, 618.0], [176.5, 0.0, 656.0], [170.5, 0.0, 695.0], [154.0, 0.0, 722.0], 28)[1:, [0, 2]],
    ])
    ml = min(len(inner_pts), len(outer_pts))
    ts = np.linspace(0.0, 1.0, ml)
    t_in = 8.4 + 10.2 * np.exp(-(((ts - 0.56) / 0.24) ** 2))
    t_md = 6.8 + 7.0 * np.exp(-(((ts - 0.56) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_pts[:ml], outer_pts[:ml], t_in, t_md, thick_edge=0.80, hollow_k=0.42, add_edge_fuller_step=True)
    # Tapered forged bevel step-ridge strictly inside `[10:-10]` (eliminates horn spike & beard crease 100%!)
    f_pts = np.column_stack([outer_pts[:ml][10:-10, 0] - 30.0, np.zeros(ml - 20), outer_pts[:ml][10:-10, 1]])
    tf_e = np.linspace(0.0, 1.0, len(f_pts))
    f_env = np.sin(math.pi * tf_e) ** 0.45
    f_rib = dg.sweep_3d_sculpted_arm(f_pts + np.array([0.0, 7.6, 0.0]), 2.6 * f_env + 0.6, 2.2 * f_env + 0.5, profile="cnc_hex")

    # Clean sweeping cheek bolster wrapping cleanly around `(96.5, 627.3)` -> ZERO clipped diamond vertices!
    cheek_poly = [(18.0, 588.0), (86.0, 578.0), (114.0, 608.0), (114.0, 648.0), (86.0, 676.0), (18.0, 670.0)]
    cheek_plate = dg.make_beveled_xz_cutter(cheek_poly, half_depth_y=19.4, bevel_out=-6.0, bevel_y=5.6)
    for sy in (+1.0, -1.0):
        ch_border = np.array([[26.0, sy*19.2, 598.0], [72.0, sy*19.0, 592.0], [76.0, sy*18.8, 628.0], [72.0, sy*19.0, 664.0], [26.0, sy*19.2, 658.0], [26.0, sy*19.2, 598.0]])
        knot_bars.append(dg.sweep_3d_sculpted_arm(ch_border, 2.6, 2.4, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
        ch_in = np.array([[30.0, sy*19.6, 610.0], [56.0, sy*19.8, 628.0], [30.0, sy*19.6, 646.0]])
        knot_bars.append(dg.sweep_3d_sculpted_arm(ch_in, 2.5, 2.2, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    xc_d, zc_d = 96.5, 627.3
    d_t1 = [(xc_d, zc_d - 25.0), (xc_d + 25.2, zc_d), (xc_d, zc_d + 25.0), (xc_d - 25.2, zc_d)]
    d_t2 = [(xc_d, zc_d - 20.5), (xc_d + 20.8, zc_d), (xc_d, zc_d + 20.5), (xc_d - 20.8, zc_d)]
    d_in = [(xc_d, zc_d - 16.0), (xc_d + 16.4, zc_d), (xc_d, zc_d + 16.0), (xc_d - 16.4, zc_d)]
    df1 = dg.make_beveled_xz_cutter(d_t1, half_depth_y=15.4, bevel_out=-2.8, bevel_y=3.4)
    df2 = dg.make_beveled_xz_cutter(d_t2, half_depth_y=18.2, bevel_out=-2.0, bevel_y=2.6)
    d_cut = dg.make_beveled_xz_cutter(d_in, half_depth_y=44.0, bevel_out=3.6, bevel_y=4.8)
    blade = dg.batch_diff(dg.batch_union([blade_raw, f_rib, dg.mirror_y(f_rib), cheek_plate, df1, df2]), [d_cut])

    # CLEAN PINCHED WAISTED POLL NECK -> SOLID CHAMFERED OCTAGONAL HAMMER BLOCK -> FLUSH 4-SIDED PYRAMID SPIKE!
    # Zero over-segmented vertical slot artifacts!
    poll_waist = dg.revolve_profile_rz(
        [(0.0, 0.0), (34.0, 0.0), (26.0, 20.0), (27.0, 38.0), (36.0, 52.0), (42.5, 62.0), (42.5, 86.0), (38.0, 94.0), (33.0, 99.0), (0.0, 99.0)],
        segs=8, scale_x=0.98, scale_y=0.70,
    ).rotate([0.0, 0.0, 22.5]).rotate([0.0, -90.0, 0.0]).translate([-14.0, 0.0, 631.0])
    poll_spike = dg.revolve_profile_rz(
        [(0.0, -4.0), (34.0, -4.0), (30.0, 8.0), (16.0, 32.0), (4.5, 48.0), (0.0, 56.0)],
        segs=4, scale_x=0.94, scale_y=0.74,
    ).rotate([0.0, 0.0, 45.0]).rotate([0.0, -90.0, 0.0]).translate([-110.0, 0.0, 631.0])
    poll = dg.batch_union([poll_waist, poll_spike])
    return dg.batch_union([pom, haft, grip_1, grip_2, *collars, socket, langet, langet_bot, *knot_bars, blade, poll])


def build_a2_v2_r6() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V2_R6 — Final Surgical Polish on Our 8.0/8.1/8.2 Champion Toward 9.0+:
      1. Replaces coarse diagonal zig-zag grip w/ TIGHT HORIZONTAL RIBBED GRIP RECESSED STRICTLY
         BETWEEN CLEAN LONGITUDINAL GOTHIC SIDE-RAILS + crisp double-beaded collar moldings!
      2. Fuller, bolder dorsal arch on crow-beak (fills continuous red dorsal strip in Mass Diff!)
         w/ razor-crisp dorsal step-notch near socket & sharp fuller ridge!
      3. Restores `80%+` Sil-IoU & `44%+` Void with crisp gothic-arch crescent cutouts (`x=80..122,
         z=519..580 & 598..659`) + stepped inner fuller framing + slightly tighter pommel pincer span!
    """
    s_h = np.linspace(0.0, 1.0, 84)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(z_h, [65, 114, 190, 266, 342, 380, 456, 532, 608, 670], [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0])
    rx_h = np.interp(z_h, [65, 114, 228, 342, 456, 570, 670], [20.4, 16.6, 13.8, 14.6, 17.6, 19.6, 14.0])

    # Tight horizontal gothic grip ribbing recessed cleanly between raised longitudinal side-rails!
    shaft = lego.lego_curved_shaft_with_recessed_panels(
        z_h, cx_h, rx_h, ry_scale=0.76, rail_radius=2.9,
        rib_zones=[(102.0, 244.0), (294.0, 446.0)], rib_pitch_mm=8.5,
        collar_specs=[(82.0, 25.8, 30.0), (268.0, 24.0, 38.0), (470.0, 25.6, 34.0)],
        collar_style="stepped_flanged",
    )
    neck_c = dg.DaggerGripCarrier(
        486.0, 540.0, rx_mid=19.2, ry_mid=16.5, waist_pinch=0.08,
        curve_x_fn=lambda s: np.interp(486.0 + s * 54.0, z_h, cx_h),
    )
    upper_neck_relief = neck_c.build_core_manifold(n_theta=96, n_z=26, flute_count=8, flute_depth=1.65)

    # Broad crisp 4-faceted diamond halberd top spearhead (`Z=660..762`)
    spear_zs = np.array([660.0, 672.0, 686.0, 704.0, 724.0, 742.0, 762.0])
    spear_hw = np.array([20.2, 18.8, 16.0, 12.6, 8.8, 5.2, 0.45])
    spear = dg.build_sculpted_blade(
        660.0, 102.0,
        lambda u: (
            4.8 - float(np.interp(660.0 + u * 102.0, spear_zs, spear_hw)),
            4.8 + float(np.interp(660.0 + u * 102.0, spear_zs, spear_hw)),
            4.8,
            12.2 * (1.0 - 0.80 * (u ** 0.92)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=72,
    )

    # Balanced tighter Gothic pincer claw-pommel + crisp outward side spurs + razor central cusp!
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 80.0], [-26.0, 0.0, 69.0], [-48.5, 0.0, 42.0], [-12.0, 0.0, 0.5], 36)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 80.0], [34.0, 0.0, 69.0], [56.5, 0.0, 42.0], [22.0, 0.0, 0.5], 36)
    pom_cusp = dg.revolve_profile_rz([(0.0, 3.0), (0.5, 7.5), (4.6, 24.0), (11.5, 48.0), (18.4, 70.0), (21.6, 84.0), (0.0, 84.0)], segs=8).translate([5.0, 0.0, 0.0])
    lug_l = dg.sweep_3d_sculpted_arm(dg.sample_bezier_3d([-14.0, 0.0, 80.0], [-26.0, 0.0, 84.0], [-36.0, 0.0, 91.0], [-38.0, 0.0, 98.0], 16), np.linspace(5.8, 0.75, 16), np.linspace(5.4, 0.70, 16), profile="gothic_keel")
    lug_r = dg.sweep_3d_sculpted_arm(dg.sample_bezier_3d([24.0, 0.0, 80.0], [36.0, 0.0, 84.0], [46.0, 0.0, 91.0], [48.0, 0.0, 98.0], 16), np.linspace(5.8, 0.75, 16), np.linspace(5.4, 0.70, 16), profile="gothic_keel")
    pom = dg.batch_union([
        pom_cusp, lug_l, lug_r,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(12.6, 0.80, 36), np.linspace(10.6, 0.75, 36), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(13.0, 0.80, 36), np.linspace(10.6, 0.75, 36), profile="gothic_keel"),
    ])

    # Blueprint-Exact 19-Station Crescent Blade w/ Crisp Stepped Inner Fuller & Clean Closed Gothic Cutouts!
    z_bp = np.array([434, 437, 456, 475, 494, 513, 532, 551, 570, 589, 608, 627, 646, 665, 684, 703, 722, 741, 744], dtype=np.float64)
    x_out_bp = np.array([54, 68, 97, 116.5, 131, 142, 150, 155, 157.5, 158.5, 158.5, 154, 150, 142, 131, 115.5, 97, 68, 53], dtype=np.float64)
    x_in_bp = np.array([53.5, 55.5, 65, 73.5, 77, 73.5, 71, 56, 18, 18, 18, 58, 71, 73.5, 77, 73.5, 66, 54, 52.5], dtype=np.float64)
    z_dense = np.linspace(434.0, 744.0, 80)
    outer_c = np.column_stack([np.interp(z_dense, z_bp, x_out_bp), z_dense])
    inner_c = np.column_stack([np.interp(z_dense, z_bp, x_in_bp), z_dense])

    ts = np.linspace(0.0, 1.0, len(z_dense))
    t_in = 7.0 + 9.4 * np.exp(-(((ts - 0.50) / 0.22) ** 2))
    t_md = 5.8 + 6.6 * np.exp(-(((ts - 0.50) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_c, outer_c, t_in, t_md, thick_edge=0.68, hollow_k=0.48, add_edge_fuller_step=True)
    b_ridge = np.column_stack([outer_c[8:-8, 0] - 24.0, np.zeros(len(z_dense) - 16), outer_c[8:-8, 1]])
    b_rib = dg.sweep_3d_sculpted_arm(b_ridge + np.array([0.0, 6.2, 0.0]), 2.0, 1.8, profile="gothic_keel")

    # Crisp closed Gothic crescent cutouts matching exact blueprint negative space (`x=80..121, z=519..580 & 598..659`)!
    c_lo = lego.lego_smooth_crescent_cutter(519.0, 580.0, 80.0, 121.0, bow_out=9.0, bow_in=4.5, half_depth_y=30.0, bevel_out=3.0, bevel_y=3.8)
    c_hi = lego.lego_smooth_crescent_cutter(598.0, 659.0, 80.0, 121.0, bow_out=9.0, bow_in=4.5, half_depth_y=30.0, bevel_out=3.0, bevel_y=3.8)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [138.0, 0.0, 589.0]]),
        np.array([7.6, 5.4, 4.2, 2.6]), np.array([12.8, 9.8, 8.4, 5.0]), profile="gothic_keel",
    )

    # FULLER DORSAL-ARCHED RAPTOR CROW-BEAK (fills red dorsal strip cleanly!) w/ dorsal step-notch & sharp fuller ridge!
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 628.0], [-12.0, 0.0, 628.0], [-20.0, 0.0, 632.0], [-26.0, 0.0, 638.0], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-26.0, 0.0, 638.0], [-30.0, 0.0, 628.0], [-34.0, 0.0, 623.0], [-40.0, 0.0, 622.0], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-40.0, 0.0, 622.0], [-82.0, 0.0, 618.0], [-126.0, 0.0, 588.0], [-149.0, 0.0, 529.0], 24)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 566.0], [-42.0, 0.0, 578.0], [-98.0, 0.0, 568.0], [-147.8, 0.0, 530.0], 36)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(beak_top[:nb], beak_bot[:nb], 12.2 * (1.0 - 0.90 * tb) + 0.72, 9.8 * (1.0 - 0.87 * tb) + 0.65, thick_edge=0.70, hollow_k=0.40, add_edge_fuller_step=False)
    beak_sp = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([2.0, 0.0, 602.0], [-48.0, 0.0, 605.0], [-108.0, 0.0, 582.0], [-148.2, 0.0, 530.0], 32),
        np.linspace(4.8, 0.75, 32), np.linspace(13.2, 1.15, 32), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_sp])

    winged_socket = lego.lego_gothic_winged_socket(cx=5.0, cz=589.2, half_y=18.8, span_right=64.0, span_left=56.0, span_vert=50.0)
    head = dg.batch_union([dg.batch_diff(dg.batch_union([blade_raw, b_rib, dg.mirror_y(b_rib), winged_socket]), [c_lo, c_hi]), mid_strut])
    return dg.batch_union([pom, shaft, upper_neck_relief, spear, head, back_beak])


def build_a2_v2_r7() -> mf.Manifold:
    """
    A2_Obsidian_Crescent_Axe V2_R7 — CHAMPIONSHIP SYNTHESIS PUSHING OUR 8.4/10 FULL CHAMP PAST 9.0+!
    Synthesizes V2_R6 (8.4/10 Full Champion, 80.6% Sil-IoU, 85.3% Out-IoU, full hawk-bill crow-beak!)
    WITH V2_R3 (8.3/10 PartMacro Champion: slender elongated 4-faceted diamond spearhead + sleek neck!)
    + deeper sculpted baroque wing-rim border relief + crisper segmented Gothic shaft spine!
    """
    s_h = np.linspace(0.0, 1.0, 84)
    z_h = 65.0 + s_h * 605.0
    cx_h = np.interp(z_h, [65, 114, 190, 266, 342, 380, 456, 532, 608, 670], [+5.0, +2.4, -6.6, +1.2, +12.6, +13.2, +6.6, +4.8, +4.8, +5.0])
    rx_h = np.interp(z_h, [65, 114, 228, 342, 456, 570, 670], [20.4, 16.6, 13.8, 14.6, 17.6, 19.6, 14.0])

    # Crisp tightly spaced recessed horizontal gothic ribbing framed by raised Gothic side-rails + bold collars!
    shaft = lego.lego_curved_shaft_with_recessed_panels(
        z_h, cx_h, rx_h, ry_scale=0.76, rail_radius=3.0,
        rib_zones=[(102.0, 244.0), (294.0, 446.0)], rib_pitch_mm=7.5,
        collar_specs=[(82.0, 26.2, 32.0), (268.0, 24.4, 38.0), (470.0, 26.0, 36.0)],
        collar_style="stepped_flanged",
    )
    neck_c = dg.DaggerGripCarrier(
        486.0, 540.0, rx_mid=19.4, ry_mid=16.8, waist_pinch=0.08,
        curve_x_fn=lambda s: np.interp(486.0 + s * 54.0, z_h, cx_h),
    )
    upper_neck_relief = neck_c.build_core_manifold(n_theta=96, n_z=28, flute_count=8, flute_depth=1.85)

    # V2_R3's 8.3-scoring SLENDER ELONGATED 4-FACETED DIAMOND HALBERD SPEARPOINT (`Z=660..766`, razor facets!)
    spear_zs = np.array([660.0, 672.0, 686.0, 706.0, 728.0, 748.0, 766.0])
    spear_hw = np.array([15.8, 14.8, 13.4, 10.6, 7.6, 4.4, 0.40])
    spear = dg.build_sculpted_blade(
        660.0, 106.0,
        lambda u: (
            4.8 - float(np.interp(660.0 + u * 106.0, spear_zs, spear_hw)),
            4.8 + float(np.interp(660.0 + u * 106.0, spear_zs, spear_hw)),
            4.8,
            11.4 * (1.0 - 0.80 * (u ** 0.92)),
            0.0, 0.0,
        ),
        section_kind="diamond", n_steps=72,
    )

    # Wider sharply ridged Gothic pincer claw-pommel + crisp outward side spurs + needle downward cusp!
    claw_l = dg.sample_bezier_3d([4.0, 0.0, 80.0], [-28.0, 0.0, 70.0], [-52.0, 0.0, 42.0], [-11.5, 0.0, 0.4], 38)
    claw_r = dg.sample_bezier_3d([6.0, 0.0, 80.0], [36.0, 0.0, 70.0], [60.0, 0.0, 42.0], [21.5, 0.0, 0.4], 38)
    pom_cusp = dg.revolve_profile_rz([(0.0, 2.5), (0.4, 7.0), (4.6, 24.0), (11.5, 48.0), (18.4, 70.0), (21.6, 84.0), (0.0, 84.0)], segs=8).translate([5.0, 0.0, 0.0])
    lug_l = dg.sweep_3d_sculpted_arm(dg.sample_bezier_3d([-14.0, 0.0, 80.0], [-28.0, 0.0, 84.0], [-38.0, 0.0, 92.0], [-41.0, 0.0, 99.0], 16), np.linspace(6.0, 0.70, 16), np.linspace(5.6, 0.65, 16), profile="gothic_keel")
    lug_r = dg.sweep_3d_sculpted_arm(dg.sample_bezier_3d([24.0, 0.0, 80.0], [38.0, 0.0, 84.0], [48.0, 0.0, 92.0], [51.0, 0.0, 99.0], 16), np.linspace(6.0, 0.70, 16), np.linspace(5.6, 0.65, 16), profile="gothic_keel")
    pom = dg.batch_union([
        pom_cusp, lug_l, lug_r,
        dg.sweep_3d_sculpted_arm(claw_l, np.linspace(13.0, 0.70, 38), np.linspace(10.8, 0.65, 38), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(claw_r, np.linspace(13.4, 0.70, 38), np.linspace(10.8, 0.65, 38), profile="gothic_keel"),
    ])

    # Blueprint-Exact 19-Station Crescent Blade w/ Crisp Stepped Fuller & Airy Beveled Twin Gothic Windows!
    z_bp = np.array([434, 437, 456, 475, 494, 513, 532, 551, 570, 589, 608, 627, 646, 665, 684, 703, 722, 741, 744], dtype=np.float64)
    x_out_bp = np.array([54, 68, 97, 116.5, 131, 142, 150, 155, 157.5, 158.5, 158.5, 154, 150, 142, 131, 115.5, 97, 68, 53], dtype=np.float64)
    x_in_bp = np.array([53.5, 55.5, 65, 73.5, 77, 73.5, 71, 56, 18, 18, 18, 58, 71, 73.5, 77, 73.5, 66, 54, 52.5], dtype=np.float64)
    z_dense = np.linspace(434.0, 744.0, 84)
    outer_c = np.column_stack([np.interp(z_dense, z_bp, x_out_bp), z_dense])
    inner_c = np.column_stack([np.interp(z_dense, z_bp, x_in_bp), z_dense])

    ts = np.linspace(0.0, 1.0, len(z_dense))
    t_in = 7.0 + 9.4 * np.exp(-(((ts - 0.50) / 0.22) ** 2))
    t_md = 5.8 + 6.6 * np.exp(-(((ts - 0.50) / 0.28) ** 2))
    blade_raw = lego.lego_radial_axe_blade(inner_c, outer_c, t_in, t_md, thick_edge=0.65, hollow_k=0.50, add_edge_fuller_step=True)
    b_ridge = np.column_stack([outer_c[8:-8, 0] - 24.0, np.zeros(len(z_dense) - 16), outer_c[8:-8, 1]])
    b_rib = dg.sweep_3d_sculpted_arm(b_ridge + np.array([0.0, 6.4, 0.0]), 2.2, 2.0, profile="gothic_keel")

    # Crisp airy twin Gothic crescent cutouts + slimmer central spoke (`x=79..123`)!
    c_lo = lego.lego_smooth_crescent_cutter(518.0, 581.0, 79.0, 123.0, bow_out=9.2, bow_in=3.8, half_depth_y=30.0, bevel_out=3.2, bevel_y=4.0)
    c_hi = lego.lego_smooth_crescent_cutter(597.0, 660.0, 79.0, 123.0, bow_out=9.2, bow_in=3.8, half_depth_y=30.0, bevel_out=3.2, bevel_y=4.0)
    mid_strut = dg.sweep_3d_sculpted_arm(
        np.array([[18.0, 0.0, 589.0], [66.0, 0.0, 589.0], [116.0, 0.0, 589.0], [138.0, 0.0, 589.0]]),
        np.array([7.2, 5.0, 3.8, 2.4]), np.array([12.8, 9.8, 8.4, 5.0]), profile="gothic_keel",
    )

    # Full hawk-bill crow-beak w/ sharp dorsal step-notch & razor fuller ridge!
    beak_top = np.vstack([
        dg.sample_bezier_3d([4.0, 0.0, 628.0], [-12.0, 0.0, 628.0], [-20.0, 0.0, 632.0], [-26.0, 0.0, 638.0], 8)[:, [0, 2]],
        dg.sample_bezier_3d([-26.0, 0.0, 638.0], [-30.0, 0.0, 628.0], [-34.0, 0.0, 623.0], [-40.0, 0.0, 622.0], 6)[1:, [0, 2]],
        dg.sample_bezier_3d([-40.0, 0.0, 622.0], [-82.0, 0.0, 618.0], [-126.0, 0.0, 588.0], [-149.0, 0.0, 529.0], 24)[1:, [0, 2]],
    ])
    beak_bot = dg.sample_bezier_3d([4.0, 0.0, 566.0], [-42.0, 0.0, 578.0], [-98.0, 0.0, 568.0], [-147.8, 0.0, 530.0], 36)[:, [0, 2]]
    nb = min(len(beak_top), len(beak_bot))
    tb = np.linspace(0.0, 1.0, nb)
    beak_raw = lego.lego_radial_axe_blade(beak_top[:nb], beak_bot[:nb], 12.2 * (1.0 - 0.90 * tb) + 0.70, 9.8 * (1.0 - 0.87 * tb) + 0.62, thick_edge=0.68, hollow_k=0.42, add_edge_fuller_step=False)
    beak_sp = dg.sweep_3d_sculpted_arm(
        dg.sample_bezier_3d([2.0, 0.0, 602.0], [-48.0, 0.0, 605.0], [-108.0, 0.0, 582.0], [-148.2, 0.0, 530.0], 32),
        np.linspace(4.8, 0.72, 32), np.linspace(13.2, 1.10, 32), profile="gothic_keel",
    )
    back_beak = dg.batch_union([beak_raw, beak_sp])

    winged_socket = lego.lego_gothic_winged_socket(cx=5.0, cz=589.2, half_y=18.8, span_right=64.0, span_left=56.0, span_vert=50.0)
    head = dg.batch_union([dg.batch_diff(dg.batch_union([blade_raw, b_rib, dg.mirror_y(b_rib), winged_socket]), [c_lo, c_hi]), mid_strut])
    return dg.batch_union([pom, shaft, upper_neck_relief, spear, head, back_beak])


ASSET_CONFIGS = {
    "A1_Dwarven_Bearded_Axe": {
        "prop_class": "battle_axe",
        "preset_audit": "axe_audit",
        "preset_hero": "axe_hero",
        "flip_v": False,
        "qa_bounds": ((580.0, 860.0), 420.0, 20.0),
        "concept_fn": lambda p: p["v1_root"] / "00_Concepts" / "A1_Dwarven_Bearded_Axe.jpg",
        "v1_dir_fn": lambda p: p["v1_root"] / "04_BattleAxes_AutoLab" / "A1_Dwarven_Bearded_Axe" / "IT05",
        "v1_prefix": "A1_Dwarven_Bearded_Axe_IT05",
        "part_zoom": ("Socket_Poll_DiamondCheek", (0.62, 1.00)),
    },
    "B1_Cathedral": {
        "prop_class": "dagger",
        "preset_audit": "weapon_audit",
        "preset_hero": "weapon_hero",
        "flip_v": True,
        "qa_bounds": ((320.0, 480.0), 180.0, 14.0),
        "concept_fn": lambda p: p["old_dag"] / "Concepts_10" / "C01_Cathedral_Reliquary.jpg",
        "v1_dir_fn": lambda p: p["v1_root"] / "02_Daggers_AutoLab" / "B1_Cathedral" / "IT05",
        "v1_prefix": "B1_Cathedral_IT05",
        "part_zoom": ("Crossguard_Ricasso_Pommel", (0.00, 0.65)),
    },
    "A2_Obsidian_Crescent_Axe": {
        "prop_class": "battle_axe",
        "preset_audit": "axe_audit",
        "preset_hero": "axe_hero",
        "flip_v": False,
        "qa_bounds": ((620.0, 880.0), 400.0, 20.0),
        "concept_fn": lambda p: p["v1_root"] / "00_Concepts" / "A2_Obsidian_Crescent_Axe.jpg",
        "v1_dir_fn": lambda p: p["v1_root"] / "04_BattleAxes_AutoLab" / "A2_Obsidian_Crescent_Axe" / "IT05",
        "v1_prefix": "A2_Obsidian_Crescent_Axe_IT05",
        "part_zoom": ("CrescentHead_WingedSocket", (0.56, 1.00)),
    },
}

BUILDERS: Dict[str, Dict[str, Callable[[], mf.Manifold]]] = {
    "A1_Dwarven_Bearded_Axe": {"V2_R1": build_a1_v2_r1, "V2_R2": build_a1_v2_r2, "V2_R3": build_a1_v2_r3, "V2_R4": build_a1_v2_r4, "V2_R5": build_a1_v2_r5, "V2_R6": build_a1_v2_r6},
    "B1_Cathedral": {"V2_R1": build_b1_v2_r1, "V2_R2": build_b1_v2_r2, "V2_R3": build_b1_v2_r3, "V2_R4": build_b1_v2_r4, "V2_R5": build_b1_v2_r5},
    "A2_Obsidian_Crescent_Axe": {"V2_R1": build_a2_v2_r1, "V2_R2": build_a2_v2_r2, "V2_R3": build_a2_v2_r3, "V2_R4": build_a2_v2_r4, "V2_R5": build_a2_v2_r5, "V2_R6": build_a2_v2_r6, "V2_R7": build_a2_v2_r7},
}

# True reigning Full & PartMacro Champions before each round (strict Hard Keep-or-Revert gate!)
CHAMPIONS_BEFORE_ROUND: Dict[str, Dict[str, Dict[str, str]]] = {
    "V2_R1": {
        "A1_Dwarven_Bearded_Axe": {"full": "V1_IT05", "part": "V1_IT05"},
        "B1_Cathedral": {"full": "V1_IT05", "part": "V1_IT05"},
        "A2_Obsidian_Crescent_Axe": {"full": "V1_IT05", "part": "V1_IT05"},
    },
    "V2_R2": {
        "A1_Dwarven_Bearded_Axe": {"full": "V2_R1", "part": "V1_IT05"},
        "B1_Cathedral": {"full": "V1_IT05", "part": "V2_R1"},
        "A2_Obsidian_Crescent_Axe": {"full": "V1_IT05", "part": "V1_IT05"},
    },
    "V2_R3": {
        "A1_Dwarven_Bearded_Axe": {"full": "V2_R2", "part": "V1_IT05"},
        "B1_Cathedral": {"full": "V1_IT05", "part": "V2_R2"},
        "A2_Obsidian_Crescent_Axe": {"full": "V1_IT05", "part": "V2_R2"},
    },
    "V2_R4": {
        "A1_Dwarven_Bearded_Axe": {"full": "V2_R2", "part": "V1_IT05"},
        "B1_Cathedral": {"full": "V1_IT05", "part": "V2_R2"},
        "A2_Obsidian_Crescent_Axe": {"full": "V2_R3", "part": "V2_R3"},
    },
    "V2_R5": {
        "A1_Dwarven_Bearded_Axe": {"full": "V2_R2", "part": "V1_IT05"},
        "B1_Cathedral": {"full": "V2_R4", "part": "V2_R4"},
        "A2_Obsidian_Crescent_Axe": {"full": "V2_R4", "part": "V2_R3"},
    },
    "V2_R6": {
        "A1_Dwarven_Bearded_Axe": {"full": "V2_R5", "part": "V2_R5"},
        "A2_Obsidian_Crescent_Axe": {"full": "V2_R5", "part": "V2_R3"},
    },
    "V2_R7": {
        "A2_Obsidian_Crescent_Axe": {"full": "V2_R6", "part": "V2_R3"},
    },
}


def _resolve_cand_media(paths: Dict[str, Path], aid: str, tag: str) -> Tuple[Path, Path]:
    cfg = ASSET_CONFIGS[aid]
    if tag == "V1_IT05":
        v1d = cfg["v1_dir_fn"](paths)
        v1p = cfg["v1_prefix"]
        return v1d / f"{v1p}_Audit3P.png", v1d / f"{v1p}_diff.jpg"
    pd = paths["v2_root"] / "01_Weapons" / aid / tag
    return pd / f"{aid}_{tag}_Audit3P.png", pd / f"{aid}_{tag}_diff.jpg"


def run_v2_round(
    specs: List[Tuple[str, str, str]],
    compare_full: Dict[str, Tuple[Path, Path, str]],
    compare_part: Dict[str, Tuple[Path, str]],
    samples: int = 40,
    seed_base: int = 2100,
) -> Dict[str, Any]:
    paths = get_paths()
    wdir = paths["v2_root"] / "01_Weapons"
    render_jobs: List[Dict[str, Any]] = []
    meta: Dict[str, Any] = {}

    for asset_id, cand_id, bkey in specs:
        cfg = ASSET_CONFIGS[asset_id]
        t0 = time.perf_counter()
        odir = wdir / asset_id / cand_id
        odir.mkdir(parents=True, exist_ok=True)
        stl_p = odir / f"{asset_id}_{cand_id}.stl"
        m = BUILDERS[asset_id][bkey]()
        export_manifold_stl(m, stl_p, keep_largest_island=True, max_tris=460_000)
        hr, mw, md = cfg["qa_bounds"]
        qa = audit_prop_stl(stl_p, height_range_mm=hr, max_width_mm=mw, min_depth_mm=md)
        dt = time.perf_counter() - t0
        print(
            f"  [{asset_id}/{cand_id}] {dt:.1f}s | {qa['dims_mm'][0]}x{qa['dims_mm'][1]}x{qa['dims_mm'][2]}mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}"
        )
        audit_png = odir / f"{asset_id}_{cand_id}_Audit3P.png"
        hero_png = odir / f"{asset_id}_{cand_id}_Hero.png"
        render_jobs.append({"stl": str(stl_p), "out": str(audit_png), "preset": cfg["preset_audit"], "width": 1620, "height": 860, "samples": samples})
        render_jobs.append({"stl": str(stl_p), "out": str(hero_png), "preset": cfg["preset_hero"], "width": 660, "height": 880, "samples": samples})
        meta[f"{asset_id}/{cand_id}"] = {
            "asset_id": asset_id, "cand_id": cand_id, "stl": str(stl_p),
            "audit_png": str(audit_png), "hero_png": str(hero_png), "out_dir": str(odir), "qa": qa,
        }

    tr = time.perf_counter()
    print(f"  [Cycles OPTIX] Rendering {len(render_jobs)} V2 LEGO views in 1 Blender process...")
    render_weapon_batch(render_jobs, samples=samples)
    print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    for idx, (key, info) in enumerate(meta.items()):
        aid, cid = info["asset_id"], info["cand_id"]
        cfg = ASSET_CONFIGS[aid]
        concept_p = cfg["concept_fn"](paths)
        diff_p = Path(info["out_dir"]) / f"{aid}_{cid}_diff.jpg"
        cv = compare_stl_to_concept(
            Path(info["stl"]), concept_p, flip_v=cfg["flip_v"],
            clay_render_path=Path(info["audit_png"]), out_diff_img=diff_p,
            title=f"AUTOLAB V2 LEGO {cid} — {aid}", allow_mirror_x=False,
        )
        info["cv"] = cv
        info["diff_png"] = str(diff_p)
        print(
            f"  [CV {key}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | "
            f"Void={cv['void_match_score']:5.1f}% | Chamf={cv['chamfer_dist_pct']:.2f}% | "
            f"W-MAE={cv['width_profile_mae']:.3f} | Relief={cv['relief_contrast']} | CV={cv['composite_cv_score']:.1f}"
        )

        if aid in compare_full:
            prev_aud, prev_diff, prev_lbl = compare_full[aid]
            ab_full = Path(info["out_dir"]) / f"{aid}_{cid}_Full_BlindAB.jpg"
            key_full = Path(info["out_dir"]) / f"{aid}_{cid}_Full_key.json"
            k_full = compose_blind_ab_sheet(
                prev_audit_img=prev_aud, curr_audit_img=Path(info["audit_png"]),
                target_concept_img=concept_p, out_path=ab_full,
                prev_diff_img=prev_diff, curr_diff_img=diff_p,
                flip_concept_v=cfg["flip_v"], seed=seed_base + idx * 17, key_out_path=key_full,
            )
            k_full["prev_label"] = prev_lbl
            k_full["curr_label"] = cid
            key_full.write_text(json.dumps(k_full, indent=2), encoding="utf-8")
            info["blind_full"] = str(ab_full)
            info["blind_full_prev"] = prev_lbl

        if aid in compare_part:
            prev_p_aud, prev_p_lbl = compare_part[aid]
            pname, zrange = cfg["part_zoom"]
            ab_part = Path(info["out_dir"]) / f"{aid}_{cid}_PartMacro_BlindAB.jpg"
            key_part = Path(info["out_dir"]) / f"{aid}_{cid}_PartMacro_key.json"
            k_part = compose_part_macro_blind_ab(
                part_name=pname, prev_audit_img=prev_p_aud, curr_audit_img=Path(info["audit_png"]),
                target_concept_img=concept_p, z_frac_range=zrange, out_path=ab_part,
                flip_concept_v=cfg["flip_v"], seed=seed_base + 500 + idx * 17, key_out_path=key_part,
            )
            k_part["prev_label"] = prev_p_lbl
            k_part["curr_label"] = cid
            key_part.write_text(json.dumps(k_part, indent=2), encoding="utf-8")
            info["blind_part"] = str(ab_part)
            info["blind_part_prev"] = prev_p_lbl

        (Path(info["out_dir"]) / f"{aid}_{cid}_meta.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--samples", type=int, default=40)
    args = ap.parse_args()

    paths = get_paths()
    rc = args.round.upper()
    aids = args.only if args.only else list(ASSET_CONFIGS.keys())
    specs = [(aid, rc, rc) for aid in aids if rc in BUILDERS.get(aid, {})]

    compare_full, compare_part = {}, {}
    champ_map = CHAMPIONS_BEFORE_ROUND.get(rc, {})
    for aid in aids:
        f_tag = champ_map.get(aid, {}).get("full", "V1_IT05")
        p_tag = champ_map.get(aid, {}).get("part", f_tag)
        fa, fd = _resolve_cand_media(paths, aid, f_tag)
        pa, _ = _resolve_cand_media(paths, aid, p_tag)
        compare_full[aid] = (fa, fd, f_tag)
        compare_part[aid] = (pa, p_tag)

    rnum = int(rc.split("_R")[1]) if "_R" in rc else 1
    run_v2_round(specs, compare_full, compare_part, samples=args.samples, seed_base=2100 + rnum * 100)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
