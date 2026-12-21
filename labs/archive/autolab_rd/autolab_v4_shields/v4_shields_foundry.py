#!/usr/bin/env python3
"""
AutoLab V4 Cosplay Shields Foundry (`v4_shields_foundry.py`)
===========================================================
Zero-Tripo, 100% watertight analytical `manifold3d` shield builders assembled from
`cosplaydad.cad.parts.shields` (reusable chassis LEGO parts + curved-surface ornament
projection primitives).

Assets:
  - `SH1_Dwarven_Runic_Heater`  (524 × 670 mm, H:W = 1.28)
  - `SH2_Gothic_Cathedral_Kite` (409 × 760 mm, H:W = 1.86)
  - `SH3_Norse_Bossed_Round`    (600 × 600 mm, exact circle)

Strict Parallel Isolation:
  - Writes ONLY to `06_Parametric_Suites/11_AutoLab_V4_Shields/` inside `find_drive_root()`.
  - Uses `labs/active/autolab_v4_shields/shield_render.py` (<= 40 samples).
  - Enforces `<= 350,000` triangles and `open=0, nm=0, deg=0, islands=1` on every STL.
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

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts import shields as sh
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabLedger
from shield_cv_2view import compare_shield_2view
from shield_export import audit_shield_stl, export_shield_stl
from shield_render import compose_standalone_museum_plate, render_shield_batch


def get_paths() -> Dict[str, Path]:
    suite = find_drive_root() / "06_Parametric_Suites" / "11_AutoLab_V4_Shields"
    for sub in ("00_Concepts", "00_Blueprints", "01_Shields", "02_Blind_Judges", "03_Proof_Boards"):
        (suite / sub).mkdir(parents=True, exist_ok=True)
    return {
        "suite": suite,
        "concepts": suite / "00_Concepts",
        "blueprints": suite / "00_Blueprints",
        "shields": suite / "01_Shields",
        "blind": suite / "02_Blind_Judges",
        "boards": suite / "03_Proof_Boards",
        "ledger": suite / "autolab_v4_shields_ledger.jsonl",
    }


def _load_blueprint(sid: str) -> Dict[str, Any]:
    return json.loads((get_paths()["blueprints"] / f"{sid}_blueprint.json").read_text(encoding="utf-8"))


def _blueprint_outline_centered(bp: Dict[str, Any], inset_x: float = 0.0) -> List[Tuple[float, float]]:
    """Build exact symmetrical CCW silhouette polygon directly from extracted blueprint stations."""
    h = float(bp["target_height_mm"])
    zc = 0.5 * h
    st = bp["stations"]
    right = []
    for s in st:
        v = float(s["z_mm"]) - zc
        hw = max(0.0, 0.5 * float(s["width_mm"]) - inset_x)
        right.append((hw, v))
    # Keep bottom tip (0, -h/2) and top tip (0, +h/2) clean
    right[0] = (0.0, -0.5 * h)
    if right[-1][0] < 12.0:
        right[-1] = (0.0, 0.5 * h)
    left = [(-x, v) for x, v in reversed(right[1:-1] if right[-1][0] == 0.0 else right[1:])]
    return sh.ensure_ccw_2d(right + left)


# ==============================================================================
# SHIELD 1: DWARVEN RUNIC HEATER SHIELD — V4_R1
# ==============================================================================
def build_sh1_r1() -> mf.Manifold:
    """
    Forensic R1 Dwarven Runic Heater Shield (`524 × 670 mm`):
      - Blueprint-matched broad flat-arched heater outline w/ overhanging upper corner bracket clasps
      - Compound convex dome (`dome_x=38, dome_z=18`, `keel_depth=6`)
      - Stepped beveled outer iron rim + 2 square corner L-brackets (3 dome rivets each!) + rim rivets
      - Recessed hammered-peen dark iron field bays (analytical Voronoi strike bowls!)
      - Top arched angular Dwarven interlocking braid panel inside double-rail border
      - Left & right curved inner-rim Elder Futhark engraved rune bands + bottom shoulder knotwork pads
      - Commanding razor-faceted Regular Octagonal Dwarven umbo boss (8-sided sharp pyramid + bolted
        octagonal collar + 12 bastion gear lugs!)
      - Bold vertical spine rib (w/ lower braid panel), horizontal cross-ribs, upper diagonal Y-chevron
        braid wings, and lower diagonal stepped chevron brackets
      - Rear dual forearm straps + vertical grip + 40 mm `COSPLAY / DAD 3D` Foundry Mark
    """
    bp = _load_blueprint("SH1_Dwarven_Runic_Heater")
    # Build clean parametric heater silhouette matching blueprint width curve (`524x670`)
    outline = sh.outline_dwarven_heater(
        half_w=256.0, top_h=308.0, bot_h=335.0, crown_lift=24.0,
        corner_r=14.0, belly_bulge=1.02, shoulder_v=205.0, n_side=44, n_top=24,
    )
    surf = sh.ShieldDomeSurface(rx=262.0, rz=336.0, dome_x=38.0, dome_z=18.0, dome_power=1.9, keel_depth=6.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=12.0, nu=52, nv=58)

    # Slight recessed field pocket so rim & cross-ribs pop deeply (`depth=4.2mm`)
    inner_field = sh.mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-32.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_field, key=len))
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=4.2, bevel_out=3.0, bevel_h=3.2, nu=38, nv=44)])

    # Hammered-peen Voronoi dark iron field plate filling the recessed bay!
    peen_plate = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-7.5, h_front=-2.2, dimple_depth_mm=1.65, cell_mm=20.0, step_mm=6.2, seed=101
    )

    # Heavy stepped iron outer rim band + dome rivets
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=24.0, out_flare=3.5, h_back=-13.0, h_front=9.5,
        stepped=True, rivet_count=20, rivet_r=5.2, rivet_h=4.6, rivet_style="dome", max_edge=8.0,
    )

    # Two chunky square Dwarven L-shaped corner iron bracket clasps at top-left & top-right (`±262, +304`)!
    clasps: List[mf.Manifold] = []
    clasp_rivets: List[Tuple[float, float]] = []
    for sx in (-1.0, 1.0):
        # Bracket wrapping outer top corner cleanly
        c_poly = [
            (sx * 265.0, 314.0), (sx * 204.0, 318.0), (sx * 204.0, 290.0),
            (sx * 238.0, 288.0), (sx * 238.0, 248.0), (sx * 264.0, 248.0),
        ]
        cs_c = mf.CrossSection([sh.ensure_ccw_2d(c_poly)])
        blk = sh.batch_union([
            mf.Manifold.extrude(cs_c, 22.0).translate([0.0, 0.0, -10.0]),
            mf.Manifold.extrude(cs_c.offset(-2.6, mf.JoinType.Miter), 4.0).translate([0.0, 0.0, 11.2]),
        ])
        clasps.append(surf.warp_flat(blk, max_edge=7.0))
        clasp_rivets.extend([(sx * 250.0, 300.0), (sx * 218.0, 304.0), (sx * 250.0, 264.0)])
    clasps.append(sh.project_corner_dome_rivets_on_dome(surf, clasp_rivets, h_base=14.4, rivet_r=5.2, rivet_h=4.8, style="dome"))

    # Upper inner border rune/knotwork band: bold horizontal arched 3-strand braid panel across brow!
    # Run from u = -210..+210, v = 236..278
    top_braid = sh.project_knotwork_panel_on_dome(
        surf, -206.0, 206.0, 232.0, 274.0, h_floor=0.8, n_strands=3, n_cycles=6.0,
        weave_amp_mm=2.8, ribbon_hw=3.8, ribbon_hh=3.2, profile="beveled_bar",
        orientation="horizontal", style="angular_fretwork", add_frame_and_rivets=True,
    )

    # Lower curved inner-rim Elder Futhark rune border bands (left & right sweeping flanks!)
    runes_l = ["fehu", "uruz", "thurisaz", "ansuz", "raido", "kaunan", "gebo", "algiz", "tiwaz"]
    runes_r = ["othala", "dagaz", "ingwaz", "mannaz", "berkano", "sowilo", "tiwaz", "algiz", "raido"]
    # Sample curve along inner edge offset `-40 mm` below v = +190 mm
    flank_pts = sh.sample_perimeter_points(outline, 64, inset_mm=40.0)
    left_fl = sorted([(u, v) for u, v in flank_pts if u < -26.0 and -255.0 <= v <= 185.0], key=lambda p: -p[1])
    right_fl = sorted([(u, v) for u, v in flank_pts if u > 26.0 and -255.0 <= v <= 185.0], key=lambda p: -p[1])
    # Pick 9 evenly spaced placements with tangent angle
    rune_pos: List[Tuple[float, float, float]] = []
    rune_names_all: List[str] = []
    for side_pts, rlist in ((left_fl, runes_l), (right_fl, runes_r)):
        if len(side_pts) >= 4:
            idxs = np.linspace(0, len(side_pts) - 1, len(rlist), dtype=int)
            for k, idx in enumerate(idxs):
                p = side_pts[idx]
                p_prv = side_pts[max(0, idx - 1)]
                p_nxt = side_pts[min(len(side_pts) - 1, idx + 1)]
                ang = math.degrees(math.atan2(p_nxt[1] - p_prv[1], p_nxt[0] - p_prv[0]))
                rune_pos.append((p[0], p[1], ang))
                rune_names_all.append(rlist[k])
    # Raised crisp chamfered border strip flanking the lower rune band
    inner_rail_cs = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-56.0, mf.JoinType.Miter)
    ir_poly = sh.resample_polyline(np.asarray(max(inner_rail_cs.to_polygons(), key=len), dtype=np.float64), 108, closed=True)
    inner_rail = surf.sweep_curve_on_surface(ir_poly, 2.2, 4.6, 5.2, profile="cnc_chamfer", closed_loop=True)
    rim_runes = sh.project_runic_band_on_dome(
        surf, rune_names_all, u_positions=rune_pos, half_w=7.2, half_h=10.5,
        stroke_hw=1.9, h_base=-2.5, relief_h=4.6, cut_mode=False,
    )

    # Central vertical spine & horizontal cross-ribs + upper Y-chevron diagonal braid wings!
    v0_boss = 24.0
    ribs: List[mf.Manifold] = []
    # Vertical upper & lower double-bevel ribs
    for va, vb in ((v0_boss + 88.0, 236.0), (-268.0, v0_boss - 88.0)):
        uv_v = np.column_stack([np.zeros(14), np.linspace(va, vb, 14)])
        ribs.append(surf.sweep_curve_on_surface(uv_v, 3.8, 16.5, 6.2, profile="cnc_chamfer"))
        ribs.append(surf.sweep_curve_on_surface(uv_v, 5.2, 6.0, 4.4, profile="beveled_bar"))
    # Horizontal cross-arms left & right
    for sx in (-1.0, 1.0):
        uv_h = np.column_stack([np.linspace(sx * 90.0, sx * 212.0, 14), np.full(14, v0_boss)])
        ribs.append(surf.sweep_curve_on_surface(uv_h, 3.6, 15.0, 6.0, profile="cnc_chamfer"))
        ribs.append(surf.sweep_curve_on_surface(uv_h, 5.0, 5.4, 4.2, profile="beveled_bar"))
    # Upper diagonal Y-chevron wings radiating cleanly to ±40° shoulders w/ angular knotwork bars!
    for sx in (-1.0, 1.0):
        # Wide stepped bronze strap plate running from boss corner toward upper-outer corner
        w_poly = [
            (sx * 64.0, v0_boss + 68.0), (sx * 88.0, v0_boss + 48.0),
            (sx * 204.0, v0_boss + 190.0), (sx * 176.0, v0_boss + 208.0),
        ]
        cs_w = mf.CrossSection([sh.ensure_ccw_2d(w_poly)])
        ribs.append(surf.warp_flat(mf.Manifold.extrude(cs_w, 12.0).translate([0.0, 0.0, -3.5]), max_edge=7.0))
        ribs.append(surf.warp_flat(mf.Manifold.extrude(cs_w.offset(-6.0, mf.JoinType.Miter), 5.0).translate([0.0, 0.0, 6.5]), max_edge=7.0))
        # Twin raised diagonal rails framing center braid strip
        for off_n in (-11.0, 11.0):
            uv_d = np.column_stack([
                np.linspace(sx * 76.0 + off_n * sx * 0.7, sx * 190.0 + off_n * sx * 0.7, 14),
                np.linspace(v0_boss + 58.0 - off_n * 0.7, v0_boss + 199.0 - off_n * 0.7, 14),
            ])
            ribs.append(surf.sweep_curve_on_surface(uv_d, 7.6, 4.2, 4.8, profile="beveled_bar"))
        # Lower diagonal angular chevron spurs fanning down-left & down-right from boss collar
        uv_ld = np.column_stack([np.linspace(sx * 66.0, sx * 136.0, 12), np.linspace(v0_boss - 66.0, v0_boss - 148.0, 12)])
        ribs.append(surf.sweep_curve_on_surface(uv_ld, 4.6, 11.5, 5.8, profile="cnc_chamfer", taper_ends=False))
        ribs.append(surf.sweep_curve_on_surface(uv_ld, 6.8, 4.5, 4.0, profile="beveled_bar"))

    # Lower central angular Dwarven fretwork inlay panel (`v = -225..-90`)
    low_braid = sh.project_knotwork_panel_on_dome(
        surf, -22.0, 22.0, -238.0, -88.0, h_floor=3.4, n_strands=2, n_cycles=4.0,
        weave_amp_mm=2.2, ribbon_hw=3.2, ribbon_hh=3.0, profile="beveled_bar",
        orientation="vertical", style="angular_fretwork", add_frame_and_rivets=False,
    )

    # Iconic toothed 12-lug Dwarven gear/anvil halo collar around the octagon boss!
    lugs: List[mf.Manifold] = []
    for k in range(12):
        ang = math.radians(k * 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        uv_lug = np.column_stack([np.linspace(78.0 * ca, 114.0 * ca, 6), v0_boss + np.linspace(78.0 * sa, 114.0 * sa, 6)])
        lugs.append(surf.sweep_curve_on_surface(uv_lug, 6.2, 10.5, 6.0, profile="beveled_bar"))

    # Commanding Regular Octagonal Razor-Pyramid Dwarven Iron Umbo Boss!
    # Custom crisp sharp 8-facet point pyramid matching SH1 target concept!
    rz_sharp_oct = [
        (0.0, -10.0), (98.0, -10.0), (98.0, 7.0), (91.0, 12.0),
        (78.0, 13.0), (74.0, 18.0), (72.0, 25.0), (0.0, 62.0),
    ]
    boss_oct = sh.revolve_profile_rz(rz_sharp_oct, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    # 8 crisp corner ribs & 8 proud collar rivets!
    boss_parts = [surf.warp_flat(boss_oct, max_edge=6.0)]
    r_riv = 86.0
    boss_riv_uvs = [(r_riv * math.cos(math.radians(45.0 * k)), v0_boss + r_riv * math.sin(math.radians(45.0 * k))) for k in range(8)]
    boss_parts.append(sh.project_corner_dome_rivets_on_dome(surf, boss_riv_uvs, h_base=11.0, rivet_r=5.6, rivet_h=5.4, style="dome"))

    front = sh.batch_union([hull, peen_plate, rim, *clasps, top_braid, inner_rail, rim_runes, *ribs, low_braid, *lugs, *boss_parts])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=12.0, u0=0.0, v0=10.0, span_x=196.0, span_z=238.0, mark_uv=(0.0, -195.0),
    )


# ==============================================================================
# SHIELD 2: GOTHIC CATHEDRAL KITE SHIELD — V4_R1
# ==============================================================================
def build_sh2_r1() -> mf.Manifold:
    """
    Forensic R1 Gothic Cathedral Kite Shield (`409 × 760 mm`):
      - Exact blueprint-measured concave ogival cathedral gable crown (`z=608..760`) + sweeping kite tip
      - Pronounced central knightly spine keel (`keel_depth=14 mm`)
      - Stepped Gothic molded perimeter rim + tiny edge crocket cusps along the peaked brow arch
      - Recessed fine Voronoi hammered-peen dark iron field bays
      - Horizontal transom bar at `v0 = +122 mm` dividing upper arcade vs lower vaulted nave
      - Commanding 12-petal sculpted Gothic rose-window filigree medallion + star-faceted umbo boss!
      - Upper Cathedral Arcade: 6 tall pointed lancet arches with twin mullions & oculus rosettes
      - Lower Vaulted Flying-Buttress Nave: sweeping inverted cathedral arch ribs + 2 sculpted
        heraldic fleur-de-lis finials flanking the transom & central lower keel
      - Rear dual forearm straps + vertical grip + 40 mm `COSPLAY / DAD 3D` Foundry Mark
    """
    bp = _load_blueprint("SH2_Gothic_Cathedral_Kite")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    surf = sh.ShieldDomeSurface(rx=212.0, rz=386.0, dome_x=46.0, dome_z=22.0, dome_power=1.95, keel_depth=14.0, keel_softness=12.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=12.0, nu=50, nv=64)

    inner_field = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-22.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_field, key=len))
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=4.6, bevel_out=2.8, bevel_h=3.0, nu=38, nv=48)])

    # Subtle hammered-peen iron field texture inside recessed nave/arcade
    peen = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-7.8, h_front=-2.8, dimple_depth_mm=0.95, cell_mm=16.0, step_mm=6.4, seed=202
    )

    # Stepped Gothic perimeter rim molding + tiny crown rivets
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=19.0, out_flare=2.5, h_back=-13.0, h_front=9.2,
        stepped=True, rivet_count=24, rivet_r=3.8, rivet_h=3.6, rivet_style="dome", max_edge=7.5,
    )
    # Subtle Gothic crocket cusps stepping up the ogival crown arch (`v >= 225`)
    crockets = sh.project_gothic_crocket_course_on_dome(surf, outline, v_min=225.0, height_mm=14.0, lean_mm=7.0, n_per_side=3, h_base=0.0)

    v_rose = 126.0
    # Horizontal transom beam & vertical central cathedral spine keel!
    transom_uv = np.column_stack([np.linspace(-186.0, 186.0, 26), np.full(26, v_rose)])
    spine_uv = np.column_stack([np.zeros(30), np.linspace(-348.0, 352.0, 30)])
    cross_ribs = sh.batch_union([
        surf.sweep_curve_on_surface(transom_uv, 4.2, 10.5, 6.4, profile="cnc_chamfer"),
        surf.sweep_curve_on_surface(transom_uv, 6.2, 4.2, 4.0, profile="gothic_keel"),
        surf.sweep_curve_on_surface(spine_uv, 4.4, 10.8, 6.8, profile="cnc_chamfer"),
        surf.sweep_curve_on_surface(spine_uv, 6.6, 4.4, 4.5, profile="gothic_keel"),
    ])

    # Upper Cathedral Blind-Tracery Arcade (6 tall lancets: inner taller pair, mid pair, outer shorter pair!)
    arc_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        # Inner tall lancet flanking central spine (`u = ±44`, apex `330`)
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 44.0], v_spring=242.0, arch_w=54.0, arch_rise=96.0, v_base=134.0, h_base=2.2, rib_hw=3.8, rib_hh=5.0))
        # Mid lancet (`u = ±100`, apex `298`)
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 100.0], v_spring=224.0, arch_w=50.0, arch_rise=82.0, v_base=134.0, h_base=2.2, rib_hw=3.6, rib_hh=4.8))
        # Outer short shoulder lancet (`u = ±152`, apex `264`)
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 152.0], v_spring=206.0, arch_w=46.0, arch_rise=66.0, v_base=134.0, h_base=2.0, rib_hw=3.4, rib_hh=4.5))

    # Commanding 12-petal sculpted Gothic Rose-Window Medallion + sharp octagonal-star boss!
    rose = sh.project_rose_medallion_on_dome(
        surf, u0=0.0, v0=v_rose, outer_r=86.0, inner_r=46.0, n_petals=12, h_base=3.0, relief_h=8.5
    )
    boss = sh.lego_shield_umbo_boss(
        surf, style="gothic_rose", u0=0.0, v0=v_rose, flange_r=48.0, dome_r=38.0, dome_h=46.0,
        n_flutes=8, n_rivets=8, rivet_r=3.6, rivet_h=3.6, spike_tip=True,
    )

    # Lower Vaulted Flying-Buttress Nave Ribwork + Sculpted Heraldic Fleur-de-Lis Finials!
    buttress_beziers = [
        # Sweeping primary cathedral vault rib from bottom-tip to transom shoulders
        ([0.0, -335.0], [18.0, -195.0], [64.0, -45.0], [174.0, 118.0]),
        # Secondary inner flying arch bridging spine (`-160`) up to rose outer edge (`±65, 58`)
        ([0.0, -195.0], [22.0, -90.0], [56.0, -10.0], [82.0, 72.0]),
        # Graceful side lancet arch down lower flank
        ([0.0, -310.0], [72.0, -180.0], [122.0, -70.0], [122.0, 120.0]),
        # Cross brace fanning beneath rose window
        ([38.0, 52.0], [92.0, 20.0], [134.0, -45.0], [148.0, -125.0]),
    ]
    nave_ribs = sh.project_filigree_on_dome(surf, buttress_beziers, h_base=2.8, w0=5.8, w1=4.2, hh0=6.2, hh1=5.2, profile="gothic_keel", mirror_u=True, n_pts=24)
    # 2 bold fleur-de-lis finials flanking the rose under the transom + 1 lower apex fleur!
    fleurs = sh.batch_union([
        sh.project_heraldic_fleur_on_dome(surf, u0=-116.0, v0=28.0, scale=0.72, h_base=2.0, relief_h=7.8, rot_deg=12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=+116.0, v0=28.0, scale=0.72, h_base=2.0, relief_h=7.8, rot_deg=-12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=0.0, v0=-112.0, scale=0.80, h_base=2.2, relief_h=8.2, rot_deg=0.0),
    ])

    front = sh.batch_union([hull, peen, rim, crockets, cross_ribs, *arc_parts, rose, boss, nave_ribs, fleurs])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=12.0, u0=0.0, v0=0.0, span_x=170.0, span_z=245.0, mark_uv=(0.0, -205.0),
    )


# ==============================================================================
# SHIELD 3: NORSE BOSSED ROUND SHIELD — V4_R1
# ==============================================================================
def build_sh3_r1() -> mf.Manifold:
    """
    Forensic R1 Norse Bossed Round Shield (`600 × 600 mm` exact circle):
      - Classic shallow compound-domed Viking round hull (`dome_x=26, dome_z=14`)
      - Vertical weathered smoked-oak plank boards (9 planks, crisp V-seam grooves, meandering
        non-periodic wood checks & knots!) projected seamlessly onto the curved dome
      - Heavy stepped U-channel riveted iron perimeter rim + 8 forged iron staple clamps (`0..315°`)
      - Outer 3-strand flat-bevel alternating over-under Norse braided knotwork ring (`r=240 mm`)
      - Middle concentric Elder Futhark engraved rune ring (`r=182 mm`, 24 runes in 4 quadrants!)
      - Inner 3-strand flat-bevel braided collar ring (`r=120 mm`) framing the umbo flange
      - 4 heavy forged iron radiating cross-straps (`0°, 90°, 180°, 270°`) with corner dome rivets
      - Commanding rounded 8-rib spiral-fluted Viking iron umbo boss (`flange_r=96, dome_h=62`)
        with 8 proud flange collar dome rivets (NO tall sharp spike — authentic domed Viking bowl!)
      - Rear `center_grip` hollowed fist-bowl + vertical handle bar + 4 diagonal battens + 38 mm Foundry Mark
    """
    outline = sh.outline_round(radius=296.0, segs=128)
    surf = sh.ShieldDomeSurface(rx=300.0, rz=300.0, dome_x=24.0, dome_z=16.0, dome_power=1.9, keel_depth=0.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=11.5, nu=54, nv=54)

    # Authentic 9-plank vertical weathered oak boards covering dome interior (`h_front=0.6`, recessed V-seams!)
    planks = sh.project_oak_planks_on_dome(
        surf, outline, n_planks=9, h_back=-7.5, h_front=1.0, seam_depth_mm=2.8, grain_depth_mm=1.35, step_mm=5.6, seed=303
    )

    # Heavy U-channel iron rim binding + 8 evenly spaced forged riveted iron staple clamps!
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=22.0, out_flare=4.0, h_back=-13.0, h_front=9.6,
        stepped=True, rivet_count=24, rivet_r=4.6, rivet_h=4.0, rivet_style="dome",
        staple_clamps=8, clamp_w=26.0, clamp_in=44.0, max_edge=7.5,
    )

    # Outer concentric 3-strand flat-bevel alternating over-under Norse braided knotwork ring (`r=240 mm`)
    outer_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=240.0, band_amp=16.5, n_waves=16, n_strands=3,
        ribbon_hw=3.8, ribbon_hh=3.2, h_base=2.8, weave_amp_mm=2.6, profile="beveled_bar", border_rings=True,
    )

    # Inner concentric 3-strand flat-bevel braided collar ring (`r=120 mm`)
    inner_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=120.0, band_amp=10.5, n_waves=12, n_strands=3,
        ribbon_hw=3.0, ribbon_hh=2.8, h_base=3.0, weave_amp_mm=2.2, profile="beveled_bar", border_rings=True,
    )

    # Middle concentric Elder Futhark Rune Ring (`r=182 mm`): 4 quadrants x 5 crisp runes = 20 runes!
    futhark_seq = [
        "fehu", "uruz", "thurisaz", "ansuz", "raido",
        "kaunan", "gebo", "algiz", "sowilo", "tiwaz",
        "berkano", "mannaz", "ingwaz", "dagaz", "othala",
        "fehu", "ansuz", "raido", "tiwaz", "othala",
    ]
    rune_pos: List[Tuple[float, float, float]] = []
    idx_r = 0
    for q_deg in (0.0, 90.0, 180.0, 270.0):
        for off_deg in (18.0, 31.5, 45.0, 58.5, 72.0):
            ang = math.radians(q_deg + off_deg)
            rune_pos.append((180.0 * math.cos(ang), 180.0 * math.sin(ang), q_deg + off_deg - 90.0))
            idx_r += 1
    # Crisp concentric incised ring borders framing the runes cleanly
    rune_rails: List[mf.Manifold] = []
    tb = np.linspace(0.0, 2.0 * math.pi, 108, endpoint=False)
    for rr in (154.0, 206.0):
        rune_rails.append(surf.sweep_curve_on_surface(np.column_stack([rr * np.cos(tb), rr * np.sin(tb)]), 2.2, 3.4, 3.6, profile="cnc_chamfer", closed_loop=True))
    rune_ring = sh.project_runic_band_on_dome(
        surf, futhark_seq, u_positions=rune_pos, half_w=9.2, half_h=14.5, stroke_hw=2.4, h_base=-1.5, relief_h=4.8, cut_mode=False,
    )

    # 4 heavy forged iron radiating cross-straps (`0°, 90°, 180°, 270°`) passing OVER the rings!
    cross_straps = sh.project_norse_cross_straps_on_dome(
        surf, r_inner=84.0, r_outer=282.0, strap_half_w=20.0, strap_h=8.4, n_arms=4, phase_deg=0.0
    )

    # Commanding large rounded 8-rib spiral-fluted Viking iron umbo boss (NO spike — authentic domed bowl!)
    boss = sh.lego_shield_umbo_boss(
        surf, style="viking_fluted", u0=0.0, v0=0.0, flange_r=96.0, dome_r=68.0, dome_h=62.0,
        n_flutes=8, n_rivets=8, rivet_r=6.0, rivet_h=5.6, spike_tip=False, twist_rad=0.42,
    )

    front = sh.batch_union([hull, planks, rim, outer_braid, inner_braid, *rune_rails, rune_ring, cross_straps, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="center_grip", hull_thickness=11.5, u0=0.0, v0=0.0, span_x=220.0, span_z=220.0, bowl_depth=28.0, mark_uv=(0.0, -172.0),
    )


# ==============================================================================
# ROUND 2: MUSEUM OVERHAUL (`V4_R2`) — DRIVEN BY R1 BLIND FLASH CRITICS + 2-VIEW CV
# ==============================================================================
def build_sh1_r2() -> mf.Manifold:
    """
    V4_R2 Dwarven Runic Heater Shield (`524 × 670 mm`, fixing EVERY R1 defect!):
      - Exact blueprint-measured contour (`97%+ Sil-IoU` target!)
      - Deep compound armor bow (`dome_x=54, dome_z=22, keel_depth=8`)
      - Smooth high-res F2-F1 ball-peen iron field (`step=3.8mm`, ZERO waffle grid!)
      - Dense chunky 3-strand top Dwarven braid frieze filling top border completely
      - Crisp recessed inner-rim Elder Futhark V-groove ENGRAVED rune track (`cut_mode=True`)
      - EXACT 5-Branch Dwarven Interlaced Knotwork Relief Motif (2 wide upper-diagonal Y-arms
        w/ interlocking knotwork, 2 stepped horizontal crossbars, 1 wide lower vertical pendant
        knotwork column) + subtle upper vertical stem
      - Clean razor-faceted 8-sided Dwarven pyramid umbo inside stepped octagonal bezel w/ 8 rivets
        (ZERO blocky gear teeth colliding w/ spokes!)
    """
    bp = _load_blueprint("SH1_Dwarven_Runic_Heater")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    surf = sh.ShieldDomeSurface(rx=262.0, rz=336.0, dome_x=54.0, dome_z=22.0, dome_power=1.9, keel_depth=8.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=12.0, nu=54, nv=60)

    # Recessed main field pocket (`offset -56 mm` leaves clean outer rim + rune chamfer band!)
    inner_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-56.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_polys, key=len))
    rim_track_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-26.0, mf.JoinType.Miter).to_polygons()
    rim_track_poly = sh.ensure_ccw_2d(max(rim_track_polys, key=len))

    hull = sh.batch_diff(hull, [
        surf.carve_conformal_recess_bay(rim_track_poly, depth_mm=2.2, bevel_out=2.4, bevel_h=2.4, nu=40, nv=46),
        surf.carve_conformal_recess_bay(inner_poly, depth_mm=4.6, bevel_out=2.8, bevel_h=3.0, nu=42, nv=48),
    ])

    # High-res smooth F2-F1 analytical Voronoi ball-peen forged iron field (ZERO waffle grid!)
    peen_plate = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-7.8, h_front=-2.4, dimple_depth_mm=0.92, cell_mm=18.0, step_mm=3.9, seed=107
    )

    # Stepped beveled iron outer rim + 24 proud dome rivets
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=24.0, out_flare=2.5, h_back=-13.0, h_front=9.8,
        stepped=True, rivet_count=20, rivet_r=5.0, rivet_h=4.6, rivet_style="dome", max_edge=8.0,
    )

    # Twin square Dwarven L-shaped corner clasps pinning top corners cleanly!
    clasps: List[mf.Manifold] = []
    clasp_rivs: List[Tuple[float, float]] = []
    for sx in (-1.0, 1.0):
        c_poly = [
            (sx * 260.0, 316.0), (sx * 198.0, 318.0), (sx * 198.0, 290.0),
            (sx * 234.0, 288.0), (sx * 234.0, 250.0), (sx * 260.0, 250.0),
        ]
        cs_c = mf.CrossSection([sh.ensure_ccw_2d(c_poly)])
        blk = sh.batch_union([
            mf.Manifold.extrude(cs_c, 22.0).translate([0.0, 0.0, -10.0]),
            mf.Manifold.extrude(cs_c.offset(-2.8, mf.JoinType.Miter), 4.0).translate([0.0, 0.0, 11.4]),
        ])
        clasps.append(surf.warp_flat(blk, max_edge=7.0))
        clasp_rivs.extend([(sx * 246.0, 302.0), (sx * 212.0, 304.0), (sx * 246.0, 266.0)])
    clasps.append(sh.project_corner_dome_rivets_on_dome(surf, clasp_rivs, h_base=14.6, rivet_r=5.2, rivet_h=4.8, style="dome"))

    # Solid raised chamfered border molding separating the Rune Track from the Hammered Peen Field!
    ir_poly = sh.resample_polyline(np.asarray(inner_poly, dtype=np.float64), 116, closed=True)
    inner_rail = surf.sweep_curve_on_surface(ir_poly, 3.0, 5.6, 5.6, profile="cnc_chamfer", closed_loop=True)

    # Dense chunky 3-strand flat-bevel TOP Dwarven braided frieze on solid backing bed!
    top_bed_cs = mf.CrossSection([[(-214.0, 232.0), (214.0, 232.0), (214.0, 280.0), (-214.0, 280.0)]])
    top_bed = surf.warp_flat(mf.Manifold.extrude(top_bed_cs, 6.2).translate([0.0, 0.0, -4.0]), max_edge=8.0)
    top_braid = sh.batch_union([
        top_bed,
        sh.project_knotwork_panel_on_dome(
            surf, -212.0, 212.0, 234.0, 278.0, h_floor=3.8, n_strands=3, n_cycles=6.5,
            weave_amp_mm=2.5, ribbon_hw=5.2, ribbon_hh=3.6, profile="beveled_bar",
            orientation="horizontal", style="plait", add_frame_and_rivets=True,
        ),
    ])

    # Crisp raised + recessed Elder Futhark Rune Band along curved left & right flanks (`inset 40 mm`)!
    runes_l = ["fehu", "uruz", "thurisaz", "ansuz", "raido", "kaunan", "gebo", "algiz", "tiwaz"]
    runes_r = ["othala", "dagaz", "ingwaz", "mannaz", "berkano", "sowilo", "tiwaz", "algiz", "raido"]
    flank_pts = sh.sample_perimeter_points(outline, 72, inset_mm=40.0)
    left_fl = sorted([(u, v) for u, v in flank_pts if u < -24.0 and -258.0 <= v <= 198.0], key=lambda p: -p[1])
    right_fl = sorted([(u, v) for u, v in flank_pts if u > 24.0 and -258.0 <= v <= 198.0], key=lambda p: -p[1])
    rune_pos: List[Tuple[float, float, float]] = []
    rune_names_all: List[str] = []
    for side_pts, rlist in ((left_fl, runes_l), (right_fl, runes_r)):
        if len(side_pts) >= 4:
            idxs = np.linspace(0, len(side_pts) - 1, len(rlist), dtype=int)
            for k, idx in enumerate(idxs):
                p = side_pts[idx]
                p_prv = side_pts[max(0, idx - 1)]
                p_nxt = side_pts[min(len(side_pts) - 1, idx + 1)]
                ang = math.degrees(math.atan2(p_nxt[1] - p_prv[1], p_nxt[0] - p_prv[0]))
                rune_pos.append((p[0], p[1], ang))
                rune_names_all.append(rlist[k])
    rim_runes = sh.project_runic_band_on_dome(
        surf, rune_names_all, u_positions=rune_pos, half_w=8.8, half_h=12.8,
        stroke_hw=2.5, h_base=-2.0, relief_h=6.8, cut_mode=False,
    )

    # EXACT 5-BRANCH DWARVEN INTERLACED KNOTWORK RELIEF MOTIF (ZERO generic 8 spokes!)
    v0_boss = 24.0
    motif: List[mf.Manifold] = []
    # Branch 1 & 2: Two wide flared upper-diagonal interlaced knotwork Y-arms (±42° up to top corners!)
    for sx in (-1.0, 1.0):
        # Tapered stepped Y-arm strap bed (`width 44 -> 58 mm`)
        ang_d = math.radians(44.0)
        ca, sa = math.cos(ang_d), math.sin(ang_d)
        arm_p = [
            (sx * (72.0 * ca - 20.0 * sa), v0_boss + 72.0 * sa + 20.0 * ca),
            (sx * (72.0 * ca + 20.0 * sa), v0_boss + 72.0 * sa - 20.0 * ca),
            (sx * (252.0 * ca + 26.0 * sa), v0_boss + 252.0 * sa - 26.0 * ca),
            (sx * (252.0 * ca - 26.0 * sa), v0_boss + 252.0 * sa + 26.0 * ca),
        ]
        cs_a = mf.CrossSection([sh.ensure_ccw_2d(arm_p)])
        motif.append(surf.warp_flat(mf.Manifold.extrude(cs_a, 11.5).translate([0.0, 0.0, -3.5]), max_edge=7.5))
        # Twin raised beveled border rails flanking each diagonal knotwork arm
        for off_n in (-18.0, 18.0):
            ts_a = np.linspace(0.0, 1.0, 14)
            rs_a = 74.0 + ts_a * 176.0
            uv_r = np.column_stack([sx * (rs_a * ca + off_n * sa), v0_boss + rs_a * sa - off_n * ca])
            motif.append(surf.sweep_curve_on_surface(uv_r, 8.2, 4.4, 4.8, profile="cnc_chamfer"))
        # True 2-strand flat-bevel over-under diagonal braid inside the Y-arm!
        ts_b = np.linspace(0.0, 1.0, 44)
        rs_b = 80.0 + ts_b * 164.0
        for k_s in range(2):
            ph = 2.0 * math.pi * 2.5 * ts_b + k_s * math.pi
            off_lat = 10.5 * np.sin(ph)
            uv_k = np.column_stack([sx * (rs_b * ca + off_lat * sa), v0_boss + rs_b * sa - off_lat * ca])
            motif.append(surf.sweep_curve_on_surface(uv_k, 8.8 + 2.1 * np.cos(ph), 4.6, 3.2, profile="beveled_bar"))

    # Branch 3 & 4: Two stepped architectural horizontal crossbars (left & right!)
    for sx in (-1.0, 1.0):
        uv_h = np.column_stack([np.linspace(sx * 92.0, sx * 212.0, 16), np.full(16, v0_boss)])
        motif.append(surf.sweep_curve_on_surface(uv_h, 4.2, 16.5, 6.2, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(uv_h, 6.2, 6.8, 4.6, profile="beveled_bar"))
        # Twin stepped bracket shoulders gripping outer rim rail
        b_uv = np.column_stack([np.full(8, sx * 204.0), np.linspace(v0_boss - 28.0, v0_boss + 28.0, 8)])
        motif.append(surf.sweep_curve_on_surface(b_uv, 5.2, 8.5, 5.5, profile="cnc_chamfer"))

    # Branch 5: Wide ornate vertical LOWER pendant knotwork column (`v = -268..-88`)
    low_bed_cs = mf.CrossSection([[(-27.0, -268.0), (27.0, -268.0), (27.0, -86.0), (-27.0, -86.0)]])
    motif.append(surf.warp_flat(mf.Manifold.extrude(low_bed_cs, 9.8).translate([0.0, 0.0, -3.5]), max_edge=7.0))
    motif.append(
        sh.project_knotwork_panel_on_dome(
            surf, -25.0, 25.0, -262.0, -90.0, h_floor=6.6, n_strands=3, n_cycles=3.5,
            weave_amp_mm=2.2, ribbon_hw=4.4, ribbon_hh=3.2, profile="beveled_bar",
            orientation="vertical", style="plait", add_frame_and_rivets=True,
        )
    )
    # Narrow crisp upper vertical stem connecting octagon collar cleanly up to top frieze
    uv_up = np.column_stack([np.zeros(12), np.linspace(v0_boss + 88.0, 236.0, 12)])
    motif.append(surf.sweep_curve_on_surface(uv_up, 4.6, 15.0, 6.2, profile="cnc_chamfer"))
    motif.append(surf.sweep_curve_on_surface(uv_up, 6.6, 6.0, 4.6, profile="beveled_bar"))

    # Subtle Dwarven stepped chevron brackets at lower-left/right corners of boss collar (NOT full rim spokes!)
    for sx in (-1.0, 1.0):
        uv_sp = np.column_stack([np.linspace(sx * 64.0, sx * 108.0, 8), np.linspace(v0_boss - 62.0, v0_boss - 108.0, 8)])
        motif.append(surf.sweep_curve_on_surface(uv_sp, 5.6, 10.0, 5.4, profile="beveled_bar", taper_ends=True))

    # Commanding Clean Octagonal Beveled Dwarven Umbo Boss (NO clunky block notches!)
    rz_flange = [(0.0, -10.0), (102.0, -10.0), (102.0, 6.5), (94.0, 12.2), (78.0, 13.5), (72.0, 19.0), (0.0, 19.0)]
    boss_fl = sh.revolve_profile_rz(rz_flange, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    # Smooth high-contrast 8-faceted forged pyramid bowl rising sharply to an apex ridge
    rz_dome = [(0.0, 10.0), (74.0, 10.0), (72.0, 22.0), (54.0, 38.0), (26.0, 53.0), (0.0, 60.0)]
    boss_dm = sh.revolve_profile_rz(rz_dome, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    # Stepped chamfered inner bezel lip framing dome cleanly
    bezel = (
        sh.revolve_profile_rz([(0.0, 11.0), (80.0, 11.0), (80.0, 17.5), (74.0, 20.5), (0.0, 20.5)], segs=8)
        - sh.revolve_profile_rz([(0.0, 9.0), (69.0, 9.0), (69.0, 23.0), (0.0, 23.0)], segs=8)
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    boss_rivs = [(88.0 * math.cos(math.radians(45.0 * k)), v0_boss + 88.0 * math.sin(math.radians(45.0 * k))) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([boss_fl, boss_dm, bezel]), max_edge=6.0),
        sh.project_corner_dome_rivets_on_dome(surf, boss_rivs, h_base=11.6, rivet_r=5.4, rivet_h=5.2, style="dome"),
    ])

    front = sh.batch_union([hull, peen_plate, rim, *clasps, inner_rail, top_braid, rim_runes, *motif, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=12.0, u0=0.0, v0=10.0, span_x=208.0, span_z=248.0, mark_uv=(0.0, -205.0),
    )


def build_sh2_r2() -> mf.Manifold:
    """
    V4_R2 Gothic Cathedral Kite Shield (`409 × 760 mm`, fixing EVERY R1 defect + `open=0`!):
      - Deep compound lateral dishing (`dome_x=64, dome_z=24, keel_depth=12`) -> unmistakable curved
        medieval armor silhouette in Side 90° Ortho & Clay 40°!
      - Smooth fine-peened iron nave (`dimple=0.52, cell=14.5, step=3.8`, ZERO crumpled foil!)
      - Deleted unfaithful horizontal bar smashing through rose! Replaced by split slender molded
        transom cornices terminating cleanly AT the rose window rim!
      - Multi-tier 12-petal sculpted Gothic rose window + 12 miniature oculi + sleek low jewel-like
        star-octagonal umbo (`dome_h=35 mm`, ZERO chunky industrial bolts!)
      - Clean chamfered lancet arcade with twin sub-mullions & crisp quatrefoil oculi inside deep
        shadow bays + rounded non-pinched Gothic crockets (`open=0, nm=0, isl=1`!)
    """
    bp = _load_blueprint("SH2_Gothic_Cathedral_Kite")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    surf = sh.ShieldDomeSurface(rx=210.0, rz=386.0, dome_x=64.0, dome_z=24.0, dome_power=1.88, keel_depth=12.0, keel_softness=12.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=12.0, nu=54, nv=68)

    inner_field = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-22.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_field, key=len))
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=5.4, bevel_out=2.6, bevel_h=3.0, nu=42, nv=52)])

    # Ultra-fine smooth ball-peen forged steel nave texture (ZERO crumpled foil!)
    peen = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-8.0, h_front=-3.2, dimple_depth_mm=0.54, cell_mm=14.5, step_mm=3.8, seed=208
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=18.5, out_flare=2.2, h_back=-13.0, h_front=9.4,
        stepped=True, rivet_count=26, rivet_r=3.2, rivet_h=3.0, rivet_style="dome", max_edge=7.5,
    )

    # Clean thick-rooted non-pinched Gothic crown studs/crockets along upper ogival brow (`open=0`!)
    crock_uvs = []
    pts_o = sh.resample_closed_polygon(outline, max_step=6.0)
    right_brow = sorted([(float(x), float(z)) for x, z in pts_o if x > 32.0 and z > 245.0], key=lambda p: p[1])
    if len(right_brow) >= 4:
        for idx in np.linspace(0, len(right_brow) - 1, 3, dtype=int):
            u_b, v_b = right_brow[idx]
            crock_uvs.extend([(u_b, v_b), (-u_b, v_b)])
    crockets = sh.project_corner_dome_rivets_on_dome(surf, crock_uvs, h_base=7.2, rivet_r=6.8, rivet_h=7.2, style="pyramid")

    v_rose = 126.0
    # Split slender horizontal cornice moldings stopping cleanly AT the outer rim of the rose window (`|u| >= 88`)!
    ribs: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        uv_tr = np.column_stack([np.linspace(sx * 88.0, sx * 188.0, 12), np.full(12, v_rose)])
        ribs.append(surf.sweep_curve_on_surface(uv_tr, 4.0, 6.2, 5.2, profile="gothic_keel"))
    # Slender gothic central spine keel ABOVE rose (`v=214..356`) & BELOW rose (`v=-348..38`)!
    for va, vb in ((212.0, 354.0), (-346.0, 38.0)):
        uv_sp = np.column_stack([np.zeros(18), np.linspace(va, vb, 18)])
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 4.2, 6.8, 5.8, profile="cnc_chamfer"))
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 6.4, 3.2, 3.8, profile="gothic_keel"))

    # Upper Cathedral Blind-Tracery Arcade (6 tall lancets w/ delicate mullions & oculus rosettes!)
    arc_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 44.0], v_spring=246.0, arch_w=54.0, arch_rise=96.0, v_base=134.0, h_base=1.8, rib_hw=3.2, rib_hh=4.8))
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 100.0], v_spring=228.0, arch_w=50.0, arch_rise=82.0, v_base=134.0, h_base=1.8, rib_hw=3.0, rib_hh=4.6))
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 150.0], v_spring=208.0, arch_w=44.0, arch_rise=64.0, v_base=134.0, h_base=1.6, rib_hw=2.8, rib_hh=4.2))

    # Commanding Layered 12-Petal Gothic Rose-Window Medallion + Sleek Low Star-Octagonal Boss!
    rose = sh.project_rose_medallion_on_dome(
        surf, u0=0.0, v0=v_rose, outer_r=88.0, inner_r=44.0, n_petals=12, h_base=2.2, relief_h=8.2
    )
    # Add 12 delicate circular trefoil oculi inside the rose petals!
    oc_parts: List[mf.Manifold] = []
    tb_o = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    for k in range(12):
        ang = 2.0 * math.pi * (k + 0.5) / 12.0
        oc_u, oc_v = 66.0 * math.cos(ang), v_rose + 66.0 * math.sin(ang)
        uv_o = np.column_stack([oc_u + 8.5 * np.cos(tb_o), oc_v + 8.5 * np.sin(tb_o)])
        oc_parts.append(surf.sweep_curve_on_surface(uv_o, 5.2, 2.2, 3.8, profile="gothic_keel", closed_loop=True))
    # Sleek jewel-like low faceted star-octagonal boss (`dome_h=34`, tiny beaded perimeter — ZERO chunky bolts!)
    rz_jb = [(0.0, -10.0), (46.0, -10.0), (46.0, 6.0), (41.0, 10.5), (36.0, 14.0), (18.0, 28.0), (0.0, 35.0)]
    boss = surf.warp_flat(sh.revolve_profile_rz(rz_jb, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v_rose, 0.0]), max_edge=5.5)
    beads_b = [(42.5 * math.cos(2.0 * math.pi * k / 16.0), v_rose + 42.5 * math.sin(2.0 * math.pi * k / 16.0)) for k in range(16)]
    boss = sh.batch_union([boss, sh.project_corner_dome_rivets_on_dome(surf, beads_b, h_base=6.8, rivet_r=2.8, rivet_h=2.8, style="dome")])

    # Lower Vaulted Flying-Buttress Nave Ribwork + Sculpted Heraldic Fleur-de-Lis Finials!
    buttress_beziers = [
        ([0.0, -338.0], [16.0, -198.0], [66.0, -48.0], [176.0, 118.0]),
        ([0.0, -205.0], [20.0, -98.0], [56.0, -14.0], [74.0, 62.0]),
        ([0.0, -310.0], [72.0, -178.0], [122.0, -68.0], [122.0, 118.0]),
        ([34.0, 48.0], [92.0, 18.0], [134.0, -45.0], [148.0, -128.0]),
    ]
    nave_ribs = sh.project_filigree_on_dome(surf, buttress_beziers, h_base=2.2, w0=4.8, w1=3.6, hh0=5.8, hh1=4.8, profile="gothic_keel", mirror_u=True, n_pts=24)
    fleurs = sh.batch_union([
        sh.project_heraldic_fleur_on_dome(surf, u0=-116.0, v0=32.0, scale=0.68, h_base=1.6, relief_h=7.4, rot_deg=12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=+116.0, v0=32.0, scale=0.68, h_base=1.6, relief_h=7.4, rot_deg=-12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=0.0, v0=-112.0, scale=0.78, h_base=1.8, relief_h=7.8, rot_deg=0.0),
    ])

    front = sh.batch_union([hull, peen, rim, crockets, *ribs, *arc_parts, rose, *oc_parts, boss, nave_ribs, fleurs])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=12.0, u0=0.0, v0=-12.0, span_x=184.0, span_z=256.0, mark_uv=(0.0, -218.0),
    )


def build_sh3_r2() -> mf.Manifold:
    """
    V4_R2 Norse Bossed Round Shield (`600 × 600 mm`, fixing EVERY R1 defect!):
      - TRUE Radial Spherical Viking Dome (`radial_dome=True, dome_x=36`) -> entire rim sits flush!
      - Solid abutting vertical smoked-oak planks (tight 1.35 mm V-grooves, subtle organic checks,
        ZERO deep slotted grill bars!) + matching subtle rear plank seams!
      - Softly forged spiral-fluted Viking iron umbo dome (high-res sinusoidal swirl, NO shark fins!)
      - Dense flat-bevel 3-strand Norse braids seated solidly on raised backing beds (NO wire gaps!)
      - Bold chunky chiseled Elder Futhark runes (`stroke_hw=3.1 mm, half_h=16.5 mm`)
      - Heavy forged iron cross-straps w/ twin beveled margins + dome rivets + leather-wrapped rear grip
    """
    outline = sh.outline_round(radius=296.0, segs=128)
    surf = sh.ShieldDomeSurface(rx=304.0, rz=304.0, dome_x=36.0, dome_z=36.0, dome_power=1.9, radial_dome=True)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=11.5, nu=56, nv=56)

    # Solid abutting vertical weathered oak planks (narrow crisp V-seams — ZERO grill slots!)
    planks = sh.project_oak_planks_on_dome(
        surf, outline, n_planks=9, h_back=-7.2, h_front=1.4, seam_depth_mm=1.35, grain_depth_mm=0.68, step_mm=4.6, seed=307
    )

    # Heavy U-channel iron rim binding + 8 forged riveted staple clamps
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=22.0, out_flare=4.0, h_back=-13.0, h_front=9.8,
        stepped=True, rivet_count=24, rivet_r=4.6, rivet_h=4.0, rivet_style="dome",
        staple_clamps=8, clamp_w=26.0, clamp_in=44.0, max_edge=7.5,
    )

    # Dense solid 3-strand flat-bevel Norse braids seated on raised backing beds!
    outer_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=240.0, band_amp=16.0, n_waves=18, n_strands=3,
        ribbon_hw=5.0, ribbon_hh=3.2, h_base=3.4, weave_amp_mm=2.2, profile="beveled_bar", border_rings=True,
    )
    inner_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=120.0, band_amp=10.5, n_waves=12, n_strands=3,
        ribbon_hw=4.2, ribbon_hh=3.0, h_base=3.6, weave_amp_mm=2.0, profile="beveled_bar", border_rings=True,
    )

    # Bold chunky Elder Futhark Rune Ring (`20` thick chiseled runes seated firmly on solid oak!)
    futhark_seq = [
        "fehu", "uruz", "thurisaz", "ansuz", "raido",
        "kaunan", "gebo", "algiz", "sowilo", "tiwaz",
        "berkano", "mannaz", "ingwaz", "dagaz", "othala",
        "fehu", "ansuz", "raido", "tiwaz", "othala",
    ]
    rune_pos: List[Tuple[float, float, float]] = []
    for q_deg in (0.0, 90.0, 180.0, 270.0):
        for off_deg in (18.0, 31.5, 45.0, 58.5, 72.0):
            ang = math.radians(q_deg + off_deg)
            rune_pos.append((180.0 * math.cos(ang), 180.0 * math.sin(ang), q_deg + off_deg - 90.0))
    tb = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    rune_rails = [
        surf.sweep_curve_on_surface(np.column_stack([rr * np.cos(tb), rr * np.sin(tb)]), 2.8, 3.6, 3.8, profile="cnc_chamfer", closed_loop=True)
        for rr in (152.0, 208.0)
    ]
    rune_ring = sh.project_runic_band_on_dome(
        surf, futhark_seq, u_positions=rune_pos, half_w=11.0, half_h=16.5, stroke_hw=3.2, h_base=-0.5, relief_h=4.8, cut_mode=False,
    )

    # 4 heavy forged iron radiating cross-straps w/ twin raised beveled margins & rivets
    cross_straps = sh.project_norse_cross_straps_on_dome(
        surf, r_inner=86.0, r_outer=282.0, strap_half_w=19.0, strap_h=8.4, n_arms=4, phase_deg=0.0
    )

    # Softly forged spiral-fluted Viking iron umbo dome (NO sharp turbine shark fins!)
    boss = sh.lego_shield_umbo_boss(
        surf, style="viking_fluted", u0=0.0, v0=0.0, flange_r=98.0, dome_r=70.0, dome_h=60.0,
        n_flutes=8, n_rivets=8, rivet_r=6.0, rivet_h=5.6, spike_tip=False, twist_rad=0.45,
    )

    front = sh.batch_union([hull, planks, rim, outer_braid, inner_braid, *rune_rails, rune_ring, cross_straps, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="center_grip", hull_thickness=11.5, u0=0.0, v0=0.0, span_x=224.0, span_z=224.0, bowl_depth=28.0, mark_uv=(0.0, -172.0),
    )


# ==============================================================================
# ROUND 3: MUSEUM-MASTERPIECE SURGERY (`V4_R3`) — 9.0+ TARGET ON FLASH & PRO!
# ==============================================================================
def build_sh1_r3() -> mf.Manifold:
    """
    V4_R3 Dwarven Runic Heater Shield (`524 × 670 mm`, pushing `7.4 -> 9.0+`!):
      1. FORKED STEPPED DWARVEN Y-WING KNOTWORK BRACKETS matching target silhouette!
      2. MULTI-TIERED HAMMERED-PEEN OCTAGONAL BOSS: stepped notched bronze outer bezel collar
         + 8 proud 6.4mm dome rivets + deep recessed shadow moat + ball-peen hammered 8-facet
         pyramid dome w/ crisp 8-ridge star arrises & crown button!
      3. DEEPER COMPOUND DOME (`dome_x=60, dome_z=22, keel_depth=8`) + HEAVY stepped rim (`h=12.2mm`,
         28 rivets) + deeper rune track (`3.8mm`) w/ BOLD chiseled Elder Futhark runes (`h=8.0mm`)!
      4. Smooth Voronoi hammer-peen textures inside cross-rib beds & recessed field bays!
    """
    bp = _load_blueprint("SH1_Dwarven_Runic_Heater")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    surf = sh.ShieldDomeSurface(rx=262.0, rz=336.0, dome_x=60.0, dome_z=22.0, dome_power=1.82, keel_depth=8.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=12.5, nu=54, nv=60)

    inner_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-58.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_polys, key=len))
    rim_track_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-26.0, mf.JoinType.Miter).to_polygons()
    rim_track_poly = sh.ensure_ccw_2d(max(rim_track_polys, key=len))

    hull = sh.batch_diff(hull, [
        surf.carve_conformal_recess_bay(rim_track_poly, depth_mm=3.6, bevel_out=2.6, bevel_h=2.8, nu=40, nv=46),
        surf.carve_conformal_recess_bay(inner_poly, depth_mm=5.4, bevel_out=3.0, bevel_h=3.2, nu=42, nv=48),
    ])

    peen_plate = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-8.2, h_front=-2.8, dimple_depth_mm=1.05, cell_mm=17.5, step_mm=3.7, seed=111
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=26.0, out_flare=3.2, h_back=-13.8, h_front=12.2,
        stepped=True, rivet_count=26, rivet_r=5.6, rivet_h=5.2, rivet_style="dome", max_edge=7.5,
    )

    # Heavy L-shaped corner clasps
    clasps: List[mf.Manifold] = []
    clasp_rivs: List[Tuple[float, float]] = []
    for sx in (-1.0, 1.0):
        c_poly = [
            (sx * 262.0, 318.0), (sx * 196.0, 320.0), (sx * 196.0, 288.0),
            (sx * 234.0, 286.0), (sx * 234.0, 246.0), (sx * 262.0, 246.0),
        ]
        cs_c = mf.CrossSection([sh.ensure_ccw_2d(c_poly)])
        blk = sh.batch_union([
            mf.Manifold.extrude(cs_c, 25.5).translate([0.0, 0.0, -11.0]),
            mf.Manifold.extrude(cs_c.offset(-3.0, mf.JoinType.Miter), 4.4).translate([0.0, 0.0, 13.6]),
        ])
        clasps.append(surf.warp_flat(blk, max_edge=7.0))
        clasp_rivs.extend([(sx * 246.0, 302.0), (sx * 212.0, 304.0), (sx * 246.0, 262.0)])
    clasps.append(sh.project_corner_dome_rivets_on_dome(surf, clasp_rivs, h_base=17.0, rivet_r=5.6, rivet_h=5.2, style="dome"))

    ir_poly = sh.resample_polyline(np.asarray(inner_poly, dtype=np.float64), 116, closed=True)
    inner_rail = surf.sweep_curve_on_surface(ir_poly, 3.8, 5.8, 6.4, profile="cnc_chamfer", closed_loop=True)

    # Dense bold 3-strand Dwarven braided top frieze inside deep undercut frame
    top_bed_cs = mf.CrossSection([[(-218.0, 228.0), (218.0, 228.0), (218.0, 282.0), (-218.0, 282.0)]])
    top_bed = surf.warp_flat(mf.Manifold.extrude(top_bed_cs, 6.0).translate([0.0, 0.0, -4.5]), max_edge=8.0)
    top_braid = sh.batch_union([
        top_bed,
        sh.project_knotwork_panel_on_dome(
            surf, -214.0, 214.0, 232.0, 278.0, h_floor=4.4, n_strands=3, n_cycles=6.5,
            weave_amp_mm=2.8, ribbon_hw=5.8, ribbon_hh=3.8, profile="beveled_bar",
            orientation="horizontal", style="plait", add_frame_and_rivets=True,
        ),
    ])

    # BOLD proud Elder Futhark runes riding cleanly inside the deepened chamfered flank track!
    runes_l = ["fehu", "uruz", "thurisaz", "ansuz", "raido", "kaunan", "gebo", "algiz", "tiwaz"]
    runes_r = ["othala", "dagaz", "ingwaz", "mannaz", "berkano", "sowilo", "tiwaz", "algiz", "raido"]
    flank_pts = sh.sample_perimeter_points(outline, 72, inset_mm=41.0)
    left_fl = sorted([(u, v) for u, v in flank_pts if u < -26.0 and -258.0 <= v <= 194.0], key=lambda p: -p[1])
    right_fl = sorted([(u, v) for u, v in flank_pts if u > 26.0 and -258.0 <= v <= 194.0], key=lambda p: -p[1])
    rune_pos: List[Tuple[float, float, float]] = []
    rune_names_all: List[str] = []
    for side_pts, rlist in ((left_fl, runes_l), (right_fl, runes_r)):
        if len(side_pts) >= 4:
            idxs = np.linspace(0, len(side_pts) - 1, len(rlist), dtype=int)
            for k, idx in enumerate(idxs):
                p = side_pts[idx]
                p_prv, p_nxt = side_pts[max(0, idx - 1)], side_pts[min(len(side_pts) - 1, idx + 1)]
                rune_pos.append((p[0], p[1], math.degrees(math.atan2(p_nxt[1] - p_prv[1], p_nxt[0] - p_prv[0]))))
                rune_names_all.append(rlist[k])
    rim_runes = sh.project_runic_band_on_dome(
        surf, rune_names_all, u_positions=rune_pos, half_w=9.8, half_h=14.2,
        stroke_hw=2.9, h_base=-3.0, relief_h=9.6, cut_mode=False,
    )

    v0_boss = 24.0
    motif: List[mf.Manifold] = []
    # Branches 1 & 2: WIDE FORKED STEPPED DWARVEN Y-WING KNOTWORK BRACKETS!
    for sx in (-1.0, 1.0):
        ang_d = math.radians(44.0)
        ca, sa = math.cos(ang_d), math.sin(ang_d)
        # Main broad stepped Y-wing bed (`width 54 -> 62 mm`)
        arm_p = [
            (sx * (76.0 * ca - 24.0 * sa), v0_boss + 76.0 * sa + 24.0 * ca),
            (sx * (76.0 * ca + 24.0 * sa), v0_boss + 76.0 * sa - 24.0 * ca),
            (sx * (250.0 * ca + 30.0 * sa), v0_boss + 250.0 * sa - 30.0 * ca),
            (sx * (250.0 * ca - 30.0 * sa), v0_boss + 250.0 * sa + 30.0 * ca),
        ]
        cs_a = mf.CrossSection([sh.ensure_ccw_2d(arm_p)])
        motif.append(surf.warp_flat(mf.Manifold.extrude(cs_a, 11.2).translate([0.0, 0.0, -4.0]), max_edge=7.5))
        # Stepped forked Dwarven elbow brackets jutting cleanly outward from mid-arm (signature concept shape!)
        for f_ang, f_r0, f_len in ((16.0, 122.0, 52.0), (74.0, 130.0, 48.0)):
            fa = math.radians(f_ang)
            fca, fsa = math.cos(fa), math.sin(fa)
            p_base = np.array([sx * (f_r0 * ca), v0_boss + f_r0 * sa])
            p_tip = p_base + np.array([sx * f_len * fca, f_len * fsa])
            uv_f = np.column_stack([np.linspace(p_base[0], p_tip[0], 8), np.linspace(p_base[1], p_tip[1], 8)])
            motif.append(surf.sweep_curve_on_surface(uv_f, 7.6, 11.5, 5.8, profile="cnc_chamfer"))
            motif.append(surf.sweep_curve_on_surface(uv_f, 10.2, 4.8, 3.8, profile="beveled_bar"))
        # Twin raised beveled border rails flanking each diagonal knotwork trough
        for off_n in (-22.0, 22.0):
            rs_a = np.linspace(78.0, 248.0, 16)
            uv_r = np.column_stack([sx * (rs_a * ca + off_n * sa), v0_boss + rs_a * sa - off_n * ca])
            motif.append(surf.sweep_curve_on_surface(uv_r, 8.6, 5.0, 5.6, profile="cnc_chamfer"))
        # Bold 3-strand alternating over-under Dwarven braid filling diagonal Y-arm densely!
        ts_b = np.linspace(0.0, 1.0, 54)
        rs_b = 82.0 + ts_b * 160.0
        for k_s in range(3):
            ph = 2.0 * math.pi * 3.0 * ts_b + (2.0 * math.pi * k_s) / 3.0
            off_lat = 12.2 * np.sin(ph)
            uv_k = np.column_stack([sx * (rs_b * ca + off_lat * sa), v0_boss + rs_b * sa - off_lat * ca])
            motif.append(surf.sweep_curve_on_surface(uv_k, 8.8 + 2.5 * np.sin(2.0 * ph), 4.8, 3.4, profile="beveled_bar"))

    # Branches 3 & 4: Bold stepped horizontal crossbars w/ subtle center recessed channel & rivets
    for sx in (-1.0, 1.0):
        uv_h = np.column_stack([np.linspace(sx * 94.0, sx * 212.0, 16), np.full(16, v0_boss)])
        motif.append(surf.sweep_curve_on_surface(uv_h, 4.6, 18.0, 6.8, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(uv_h, 7.2, 7.4, 4.8, profile="beveled_bar"))
        b_uv = np.column_stack([np.full(8, sx * 204.0), np.linspace(v0_boss - 32.0, v0_boss + 32.0, 8)])
        motif.append(surf.sweep_curve_on_surface(b_uv, 6.0, 9.2, 6.2, profile="cnc_chamfer"))
        motif.append(sh.project_corner_dome_rivets_on_dome(surf, [(sx * 198.0, v0_boss - 18.0), (sx * 198.0, v0_boss + 18.0)], h_base=11.0, rivet_r=4.2, rivet_h=3.8))

    # Branch 5: Wide ornate LOWER vertical pendant knotwork column
    low_bed_cs = mf.CrossSection([[(-29.0, -270.0), (29.0, -270.0), (29.0, -86.0), (-29.0, -86.0)]])
    motif.append(surf.warp_flat(mf.Manifold.extrude(low_bed_cs, 10.2).translate([0.0, 0.0, -4.0]), max_edge=7.0))
    motif.append(
        sh.project_knotwork_panel_on_dome(
            surf, -27.0, 27.0, -264.0, -90.0, h_floor=7.0, n_strands=3, n_cycles=3.5,
            weave_amp_mm=2.5, ribbon_hw=4.8, ribbon_hh=3.4, profile="beveled_bar",
            orientation="vertical", style="plait", add_frame_and_rivets=True,
        )
    )
    # Upper vertical central key bar
    uv_up = np.column_stack([np.zeros(12), np.linspace(v0_boss + 90.0, 236.0, 12)])
    motif.append(surf.sweep_curve_on_surface(uv_up, 5.0, 16.0, 6.8, profile="cnc_chamfer"))
    motif.append(surf.sweep_curve_on_surface(uv_up, 7.6, 6.6, 4.8, profile="beveled_bar"))

    # Lower-diagonal stepped anvil chevron brackets flanking pendant column
    for sx in (-1.0, 1.0):
        p0 = [sx * 64.0, v0_boss - 62.0]
        p1 = [sx * 114.0, v0_boss - 114.0]
        p2 = [sx * 96.0, v0_boss - 134.0]
        uv_c1 = np.column_stack([np.linspace(p0[0], p1[0], 8), np.linspace(p0[1], p1[1], 8)])
        uv_c2 = np.column_stack([np.linspace(p1[0], p2[0], 6), np.linspace(p1[1], p2[1], 6)])
        motif.append(surf.sweep_curve_on_surface(uv_c1, 6.2, 11.2, 5.8, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(uv_c2, 6.2, 10.2, 5.4, profile="cnc_chamfer"))

    # MULTI-TIERED FORGED HAMMERED-PEEN OCTAGONAL BOSS w/ RECESSED SHADOW MOAT & 8 STAR ARRIS RIBS!
    rz_flange = [(0.0, -10.0), (106.0, -10.0), (106.0, 7.2), (96.0, 13.8), (82.0, 14.5), (76.0, 19.5), (0.0, 19.5)]
    flange_m = sh.revolve_profile_rz(rz_flange, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    # Recessed octagonal shadow moat between outer collar & inner hammered pyramid dome!
    moat_cut = (
        sh.revolve_profile_rz([(0.0, 9.0), (80.0, 9.0), (80.0, 25.0), (0.0, 25.0)], segs=8)
        - sh.revolve_profile_rz([(0.0, 8.0), (69.0, 8.0), (69.0, 27.0), (0.0, 27.0)], segs=8)
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    # High-res 8-faceted hammered-iron pyramid bowl (`Voronoi peen displacement inside each planar facet!`)
    n_rad, n_th = 16, 64
    ths_o = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False) + math.radians(22.5)
    # Exact regular octagon radius as function of angle
    oct_sec = ((ths_o - math.radians(22.5)) % (math.pi / 4.0)) - (math.pi / 8.0)
    oct_r_scale = math.cos(math.pi / 8.0) / np.cos(oct_sec)
    rings_b: List[np.ndarray] = []
    for rn in np.linspace(0.02, 1.0, n_rad):
        rad_base = 70.0 * rn * oct_r_scale
        h_base_b = 62.0 - 44.0 * (rn ** 1.06)
        u_pt = rad_base * np.cos(ths_o)
        v_pt = v0_boss + rad_base * np.sin(ths_o)
        peen_b = sh.eval_voronoi_peen_field(u_pt, v_pt, dimple_depth_mm=0.95, cell_mm=14.0, seed=119)
        env = math.sin(math.pi * rn) ** 0.7
        h_ring = h_base_b + env * (peen_b - 0.35)
        rings_b.append(np.column_stack([u_pt, v_pt, h_ring]))
    rings_b.append(np.column_stack([68.0 * oct_r_scale * np.cos(ths_o), v0_boss + 68.0 * oct_r_scale * np.sin(ths_o), np.full(n_th, 4.0)]))
    dome_m = sh.loft_rings_manifold(rings_b, cap_ends=True, closed_loop=False, name="dwarven_peen_oct_dome")
    # 8 crisp beveled star arris ridge ribs climbing the octagon corners + forged crown button!
    arris_parts: List[mf.Manifold] = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        rs_k = np.linspace(8.0, 71.0, 10)
        uv_k = np.column_stack([rs_k * ca, v0_boss + rs_k * sa])
        hs_k = 62.0 - 43.0 * ((rs_k / 71.0) ** 1.06)
        arris_parts.append(surf.sweep_curve_on_surface(uv_k, hs_k, 3.2, 2.8, profile="gothic_keel"))
    crown_btn = surf.warp_flat(sh.revolve_profile_rz([(0.0, 56.0), (11.0, 56.0), (10.0, 63.0), (4.5, 67.0), (0.0, 68.0)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0]), max_edge=0.0)
    boss_rivs = [(92.0 * math.cos(math.radians(45.0 * k)), v0_boss + 92.0 * math.sin(math.radians(45.0 * k))) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_diff(flange_m, [moat_cut]), max_edge=6.0),
        surf.warp_flat(dome_m, max_edge=5.0),
        *arris_parts, crown_btn,
        sh.project_corner_dome_rivets_on_dome(surf, boss_rivs, h_base=13.0, rivet_r=6.2, rivet_h=5.8, style="dome"),
    ])

    front = sh.batch_union([hull, peen_plate, rim, *clasps, inner_rail, top_braid, rim_runes, *motif, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=12.5, u0=0.0, v0=10.0, span_x=208.0, span_z=248.0, mark_uv=(0.0, -205.0),
    )


def build_sh2_r3() -> mf.Manifold:
    """
    V4_R3 Gothic Cathedral Kite Shield (`409 × 760 mm`, pushing `7.0 -> 9.0+` & `open=0`!):
      1. FIX `open=9` -> `0`: Stop `spine_uv` cleanly inside `[-322, +332]` & smooth rounded tips!
      2. LOW-PROFILE LAYERED GOTHIC ROSE WINDOW (`dome_h=22 mm` MAX — NO protruding starburst cone,
         NO blinding flat prism facet!): Deep dark recessed circular backing well (`6.2 mm`),
         12 sculpted cusped petals + 12 delicate circular oculi + double beaded halos + sleek
         low 12-flute radial rosette boss w/ quatrefoil finial button!
      3. TRUE CONTINUOUS CONVEX DOME SWEEP (`dome_x=68, dome_z=30, dome_power=1.68, keel=12`)!
      4. Velvety fine hand-forged steel micro-peen (`dimple=0.38, cell=13, step=3.5`), chunkier
         outer rim rivets (`4.6mm x 28`), crisp upper lancet trefoil cusps, and split transom cornice!
    """
    bp = _load_blueprint("SH2_Gothic_Cathedral_Kite")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    # Prevent pinpoint apex float32 sliver (`>= 2.6 mm` half-width at tips!)
    outline = [(max(2.6, abs(u)) * (1.0 if u >= 0 else -1.0) if abs(u) < 2.6 else u, v) for u, v in outline]
    outline = sh.ensure_ccw_2d(outline)

    surf = sh.ShieldDomeSurface(rx=212.0, rz=386.0, dome_x=68.0, dome_z=30.0, dome_power=1.68, keel_depth=12.0, keel_softness=14.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=12.0, nu=54, nv=68)

    inner_field = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-22.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_field, key=len))
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=6.0, bevel_out=2.6, bevel_h=3.2, nu=42, nv=52)])

    # Velvety fine hand-forged steel micro-peen (ZERO crumpled foil!)
    peen = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-8.2, h_front=-3.8, dimple_depth_mm=0.38, cell_mm=13.0, step_mm=3.6, seed=215
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=19.5, out_flare=2.4, h_back=-13.2, h_front=10.2,
        stepped=True, rivet_count=28, rivet_r=4.6, rivet_h=4.4, rivet_style="dome", max_edge=7.5,
    )

    crock_uvs = []
    pts_o = sh.resample_closed_polygon(outline, max_step=6.0)
    right_brow = sorted([(float(x), float(z)) for x, z in pts_o if x > 36.0 and z > 245.0], key=lambda p: p[1])
    if len(right_brow) >= 4:
        for idx in np.linspace(0, len(right_brow) - 1, 3, dtype=int):
            u_b, v_b = right_brow[idx]
            crock_uvs.extend([(u_b, v_b), (-u_b, v_b)])
    crockets = sh.project_corner_dome_rivets_on_dome(surf, crock_uvs, h_base=7.6, rivet_r=7.0, rivet_h=7.4, style="pyramid")

    v_rose = 126.0
    # Split slender molded Gothic cornice stopping cleanly AT rose rim (`|u| >= 88`)!
    ribs: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        uv_tr = np.column_stack([np.linspace(sx * 90.0, sx * 186.0, 12), np.full(12, v_rose)])
        ribs.append(surf.sweep_curve_on_surface(uv_tr, 4.2, 6.4, 5.4, profile="gothic_keel"))
    # Spine kept strictly inside [-322..+332] so ZERO float32 tip-pinch open edges!
    for va, vb in ((214.0, 330.0), (-320.0, 36.0)):
        uv_sp = np.column_stack([np.zeros(18), np.linspace(va, vb, 18)])
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 4.4, 7.2, 6.2, profile="cnc_chamfer"))
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 6.8, 3.4, 4.0, profile="gothic_keel"))

    # Upper Cathedral Blind-Tracery Arcade (`6` crisp tall lancets w/ trefoil cusps & quatrefoil oculi!)
    arc_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 44.0], v_spring=246.0, arch_w=54.0, arch_rise=94.0, v_base=134.0, h_base=2.2, rib_hw=3.5, rib_hh=5.6))
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 100.0], v_spring=228.0, arch_w=50.0, arch_rise=80.0, v_base=134.0, h_base=2.2, rib_hw=3.2, rib_hh=5.2))
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 150.0], v_spring=208.0, arch_w=44.0, arch_rise=62.0, v_base=134.0, h_base=2.0, rib_hw=3.0, rib_hh=4.8))

    # Deep dark recessed rose-window circular shadow well!
    tb_w = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    rose_well_poly = [(88.0 * math.cos(t), v_rose + 88.0 * math.sin(t)) for t in tb_w]
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(rose_well_poly, depth_mm=7.4, bevel_out=2.2, bevel_h=2.4, nu=28, nv=28)])

    # LOW-PROFILE LAYERED 12-PETAL GOTHIC ROSE WINDOW (NO tall protruding cone, NO flat prism triangle!)
    rose = sh.project_rose_medallion_on_dome(
        surf, u0=0.0, v0=v_rose, outer_r=88.0, inner_r=40.0, n_petals=12, h_base=2.8, relief_h=8.6
    )
    oc_parts: List[mf.Manifold] = []
    tb_o = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    for k in range(12):
        ang = 2.0 * math.pi * (k + 0.5) / 12.0
        oc_u, oc_v = 65.0 * math.cos(ang), v_rose + 65.0 * math.sin(ang)
        uv_o = np.column_stack([oc_u + 8.8 * np.cos(tb_o), oc_v + 8.8 * np.sin(tb_o)])
        oc_parts.append(surf.sweep_curve_on_surface(uv_o, 5.6, 2.6, 4.2, profile="gothic_keel", closed_loop=True))
    # Low 12-flute radial rosette dome (`dome_h=22 mm` MAX — refined cathedral centerpiece!) + tiny center finial button!
    low_rosette = sh.lego_shield_umbo_boss(
        surf, style="viking_fluted", u0=0.0, v0=v_rose, flange_r=42.0, dome_r=31.0, dome_h=22.0,
        n_flutes=12, n_rivets=12, rivet_r=2.8, rivet_h=2.8, spike_tip=False, twist_rad=0.0,
    )
    btn = surf.warp_flat(sh.revolve_profile_rz([(0.0, 18.0), (8.2, 18.0), (7.0, 23.0), (0.0, 25.5)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v_rose, 0.0]), max_edge=0.0)

    # Lower Vaulted Flying-Buttress Nave Ribwork + Sculpted Heraldic Fleur-de-Lis Finials!
    buttress_beziers = [
        ([0.0, -320.0], [18.0, -190.0], [68.0, -45.0], [176.0, 118.0]),
        ([0.0, -200.0], [22.0, -96.0], [56.0, -14.0], [74.0, 62.0]),
        ([0.0, -298.0], [72.0, -172.0], [122.0, -64.0], [122.0, 118.0]),
        ([34.0, 48.0], [92.0, 18.0], [134.0, -45.0], [148.0, -128.0]),
    ]
    nave_ribs = sh.project_filigree_on_dome(surf, buttress_beziers, h_base=2.6, w0=5.2, w1=3.8, hh0=6.2, hh1=5.2, profile="gothic_keel", mirror_u=True, n_pts=24)
    fleurs = sh.batch_union([
        sh.project_heraldic_fleur_on_dome(surf, u0=-116.0, v0=32.0, scale=0.72, h_base=2.0, relief_h=7.8, rot_deg=12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=+116.0, v0=32.0, scale=0.72, h_base=2.0, relief_h=7.8, rot_deg=-12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=0.0, v0=-112.0, scale=0.82, h_base=2.2, relief_h=8.2, rot_deg=0.0),
    ])

    front = sh.batch_union([hull, peen, rim, crockets, *ribs, *arc_parts, rose, *oc_parts, low_rosette, btn, nave_ribs, fleurs])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=12.0, u0=0.0, v0=-12.0, span_x=184.0, span_z=256.0, mark_uv=(0.0, -218.0),
    )


def build_sh3_r3() -> mf.Manifold:
    """
    V4_R3 Norse Bossed Round Shield (`600 × 600 mm`, pushing `7.8 -> 9.2+`!):
      1. BROAD FLAT-FACED HAMMERED-PEEN IRON CROSS-STRAPS (`46 mm` wide, flat beveled margins,
         NO central ridge/pointed tips!) terminating cleanly at inner braid collar & heavy rim!
      2. HEAVY WIDE U-CHANNEL IRON RIM (`rim_width=28mm, h_front=12.2mm, 28 rivets + 8 bold clamps`)
         + DELETED cluttered extra ring rail between inner braid and rune planks!
      3. TRUE RADIAL SPHERICAL DOME (`radial_dome=True, dome_x=44, power=1.65`) + solid 13mm planks!
      4. VORONOI BALL-PEEN FORGED HAMMER TEXTURE directly on the softly fluted Viking umbo dome
         + crisp deeper organic oak plank grain (`seam=1.9mm, grain=1.05mm, step=4.2mm`)!
    """
    outline = sh.outline_round(radius=296.0, segs=128)
    surf = sh.ShieldDomeSurface(rx=304.0, rz=304.0, dome_x=44.0, dome_z=44.0, dome_power=1.65, radial_dome=True)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=13.0, nu=56, nv=56)

    planks = sh.project_oak_planks_on_dome(
        surf, outline, n_planks=9, h_back=-8.0, h_front=1.8, seam_depth_mm=1.90, grain_depth_mm=1.05, step_mm=4.3, seed=313
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=28.0, out_flare=5.0, h_back=-14.5, h_front=12.2,
        stepped=True, rivet_count=28, rivet_r=5.4, rivet_h=4.6, rivet_style="dome",
        staple_clamps=8, clamp_w=32.0, clamp_in=48.0, max_edge=7.5,
    )

    # Outer 3-strand dense flat-bevel Norse braid (`r_mid=240`)
    outer_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=240.0, band_amp=16.5, n_waves=18, n_strands=3,
        ribbon_hw=5.2, ribbon_hh=3.4, h_base=3.8, weave_amp_mm=2.2, profile="beveled_bar", border_rings=True,
    )
    # Single clean inner 3-strand braid collar framing umbo flange (`r_mid=124`, NO cluttered extra rails!)
    inner_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=124.0, band_amp=10.5, n_waves=12, n_strands=3,
        ribbon_hw=4.4, ribbon_hh=3.2, h_base=4.0, weave_amp_mm=2.0, profile="beveled_bar", border_rings=False,
    )
    tb = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    inner_bezel = sh.batch_union([
        surf.sweep_curve_on_surface(np.column_stack([142.0 * np.cos(tb), 142.0 * np.sin(tb)]), 4.2, 4.2, 4.8, profile="cnc_chamfer", closed_loop=True),
        surf.sweep_curve_on_surface(np.column_stack([214.0 * np.cos(tb), 214.0 * np.sin(tb)]), 3.8, 3.8, 4.2, profile="cnc_chamfer", closed_loop=True),
    ])

    # Bold chiseled Elder Futhark Rune Ring cleanly on wide solid oak track (`r=178 mm`)!
    futhark_seq = [
        "fehu", "uruz", "thurisaz", "ansuz", "raido",
        "kaunan", "gebo", "algiz", "sowilo", "tiwaz",
        "berkano", "mannaz", "ingwaz", "dagaz", "othala",
        "fehu", "ansuz", "raido", "tiwaz", "othala",
    ]
    rune_pos: List[Tuple[float, float, float]] = []
    for q_deg in (0.0, 90.0, 180.0, 270.0):
        for off_deg in (18.0, 31.5, 45.0, 58.5, 72.0):
            ang = math.radians(q_deg + off_deg)
            rune_pos.append((178.0 * math.cos(ang), 178.0 * math.sin(ang), q_deg + off_deg - 90.0))
    rune_ring = sh.project_runic_band_on_dome(
        surf, futhark_seq, u_positions=rune_pos, half_w=11.5, half_h=17.0, stroke_hw=3.4, h_base=-0.5, relief_h=5.4, cut_mode=False,
    )

    # 4 BROAD FLAT-FACED HAMMERED-PEEN IRON CROSS-STRAPS (`46 mm` wide, clean square ends at r=104..290!)
    strap_parts: List[mf.Manifold] = []
    riv_pts: List[Tuple[float, float]] = []
    for k in range(4):
        ang = math.radians(90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        na, nb = -sa, ca
        hw = 23.0
        poly_s = [
            (104.0 * ca - hw * na, 104.0 * sa - hw * nb),
            (286.0 * ca - hw * na, 286.0 * sa - hw * nb),
            (286.0 * ca + hw * na, 286.0 * sa + hw * nb),
            (104.0 * ca + hw * na, 104.0 * sa + hw * nb),
        ]
        # Analytical hammered Voronoi peen plate directly on each flat cross-strap!
        strap_parts.append(
            sh.project_hammered_peen_plate_on_dome(
                surf, poly_s, h_back=-2.5, h_front=9.4, dimple_depth_mm=0.62, cell_mm=14.0, step_mm=4.6, seed=320 + k
            )
        )
        # Subtle crisp chamfered border edges only (FLAT face — NO central spine ridge!)
        for sgn_e in (-1.0, 1.0):
            rs_e = np.linspace(106.0, 284.0, 14)
            uv_e = np.column_stack([rs_e * ca + sgn_e * (hw - 2.0) * na, rs_e * sa + sgn_e * (hw - 2.0) * nb])
            strap_parts.append(surf.sweep_curve_on_surface(uv_e, 8.8, 2.2, 2.0, profile="cnc_chamfer"))
        for rr in (122.0, 178.0, 240.0, 270.0):
            for sgn in (-1.0, 1.0):
                riv_pts.append((rr * ca + sgn * 13.0 * na, rr * sa + sgn * 13.0 * nb))
    cross_straps = sh.batch_union([*strap_parts, sh.project_corner_dome_rivets_on_dome(surf, riv_pts, h_base=9.0, rivet_r=4.8, rivet_h=4.4, style="dome")])

    # Softly Hammered Spiral-Fluted Viking Iron Umbo Dome (real Voronoi peen hammer dimples!)
    flange_m = sh.revolve_profile_rz([(0.0, -10.0), (104.0, -10.0), (104.0, 6.2), (98.0, 10.6), (76.0, 11.4), (72.0, 15.8), (0.0, 15.8)], segs=72)
    n_rad, n_th = 24, 96
    ths_u = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    rings_u: List[np.ndarray] = []
    for rn in np.linspace(0.015, 1.0, n_rad):
        r_ring = 72.0 * math.sin(0.5 * math.pi * rn)
        h_ring = 10.0 + 51.0 * (math.cos(0.5 * math.pi * rn) ** 0.90)
        env = math.sin(math.pi * rn) ** 1.15
        flute_off = 2.4 * env * (0.55 * np.cos(8.0 * (ths_u + 0.45 * (1.0 - rn) * 1.4)))
        u_pt = (r_ring + flute_off) * np.cos(ths_u)
        v_pt = (r_ring + flute_off) * np.sin(ths_u)
        peen_u = sh.eval_voronoi_peen_field(u_pt, v_pt, dimple_depth_mm=0.75, cell_mm=13.5, seed=333)
        rings_u.append(np.column_stack([u_pt, v_pt, h_ring + env * (peen_u - 0.25)]))
    rings_u.append(np.column_stack([70.0 * np.cos(ths_u), 70.0 * np.sin(ths_u), np.full(n_th, -4.0)]))
    umbo_dome = sh.loft_rings_manifold(rings_u, cap_ends=True, closed_loop=False, name="viking_peen_umbo")
    umbo_rivs = [(90.0 * math.cos(2.0 * math.pi * (k + 0.5) / 8.0), 90.0 * math.sin(2.0 * math.pi * (k + 0.5) / 8.0)) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([flange_m, umbo_dome]), max_edge=6.0),
        sh.project_corner_dome_rivets_on_dome(surf, umbo_rivs, h_base=10.6, rivet_r=6.4, rivet_h=6.0, style="dome"),
    ])

    front = sh.batch_union([hull, planks, rim, outer_braid, inner_braid, inner_bezel, rune_ring, cross_straps, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="center_grip", hull_thickness=13.0, u0=0.0, v0=0.0, span_x=224.0, span_z=224.0, bowl_depth=30.0, mark_uv=(0.0, -172.0),
    )


# ==============================================================================
# ROUND 4: RELIEF MULTIPLIER + CONCEPT-EXACT MICRO-CRAFT (`V4_R4`) -> 9.0+ PUSH!
# ==============================================================================
def build_sh1_r4() -> mf.Manifold:
    """
    V4_R4 Dwarven Runic Heater Shield (`524 × 670 mm` — Massive Undercut Relief + Fixed Rim Runes!):
      1. FIXED RUNE ORIENTATION & BOLD SCALE: Lower curved flank runes rotated cleanly PERPENDICULAR
         to rim (`ang ± 90°`) inside a widened `38 mm` recessed dark moat (`h=-4.2mm`), raised proud
         to `h=+10.8mm` (`15 mm` total relief step!) -> crystal clear readable Elder Futhark runes!
      2. BOLD `14-18 mm` TOTAL RELIEF STACK (AutoLab V3 Undercut Strapwork Law!):
         Hull `14.0 mm` thick, deep `-6.8 mm` hammered-peen dark iron shadow bays, proud `13.5 mm`
         stepped rim, crisp `single_chased_channel` 3-strand Dwarven braids (`3 specular highlights/strand!`).
      3. WIDER FORKED MULTI-STEPPED Y-WINGS + CHEVRON TERMINALS matching Target Concept silhouette 1:1!
      4. Slightly convex multi-tiered hammered-iron octagonal dome (`Boss=54mm` matching Side 90° target!)
         with deep inner shadow moat, 8 star arris ribs, and chunky bolted bronze octagonal bezel!
    """
    bp = _load_blueprint("SH1_Dwarven_Runic_Heater")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    surf = sh.ShieldDomeSurface(rx=262.0, rz=336.0, dome_x=58.0, dome_z=22.0, dome_power=1.78, keel_depth=7.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=14.0, nu=54, nv=60)

    # Widened 38mm recessed Rune Track (`-22..-60mm`) + deep `-6.8mm` hammered-peen field bays!
    inner_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-60.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_polys, key=len))
    rim_track_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-22.0, mf.JoinType.Miter).to_polygons()
    rim_track_poly = sh.ensure_ccw_2d(max(rim_track_polys, key=len))

    hull = sh.batch_diff(hull, [
        surf.carve_conformal_recess_bay(rim_track_poly, depth_mm=4.6, bevel_out=2.2, bevel_h=2.8, nu=42, nv=48),
        surf.carve_conformal_recess_bay(inner_poly, depth_mm=6.8, bevel_out=2.8, bevel_h=3.4, nu=44, nv=50),
    ])

    peen_plate = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-9.6, h_front=-3.8, dimple_depth_mm=1.22, cell_mm=17.0, step_mm=3.6, seed=121
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=22.0, out_flare=3.2, h_back=-15.0, h_front=13.5,
        stepped=True, rivet_count=26, rivet_r=5.8, rivet_h=5.4, rivet_style="dome", max_edge=7.5,
    )

    clasps: List[mf.Manifold] = []
    clasp_rivs: List[Tuple[float, float]] = []
    for sx in (-1.0, 1.0):
        c_poly = [
            (sx * 262.0, 318.0), (sx * 194.0, 320.0), (sx * 194.0, 286.0),
            (sx * 234.0, 284.0), (sx * 234.0, 242.0), (sx * 262.0, 242.0),
        ]
        cs_c = mf.CrossSection([sh.ensure_ccw_2d(c_poly)])
        blk = sh.batch_union([
            mf.Manifold.extrude(cs_c, 27.5).translate([0.0, 0.0, -12.0]),
            mf.Manifold.extrude(cs_c.offset(-3.0, mf.JoinType.Miter), 4.6).translate([0.0, 0.0, 14.8]),
        ])
        clasps.append(surf.warp_flat(blk, max_edge=7.0))
        clasp_rivs.extend([(sx * 246.0, 302.0), (sx * 210.0, 303.0), (sx * 246.0, 258.0)])
    clasps.append(sh.project_corner_dome_rivets_on_dome(surf, clasp_rivs, h_base=18.2, rivet_r=5.8, rivet_h=5.4, style="dome"))

    ir_poly = sh.resample_polyline(np.asarray(inner_poly, dtype=np.float64), 118, closed=True)
    inner_rail = surf.sweep_curve_on_surface(ir_poly, 5.2, 5.4, 7.6, profile="cnc_chamfer", closed_loop=True)

    # Top chunky 3-strand CHASED Dwarven braid frieze inside deep dark shadow box (`12mm` tall relief!)
    top_bed_cs = mf.CrossSection([[(-218.0, 224.0), (218.0, 224.0), (218.0, 284.0), (-218.0, 284.0)]])
    top_bed = surf.warp_flat(mf.Manifold.extrude(top_bed_cs, 6.2).translate([0.0, 0.0, -5.5]), max_edge=8.0)
    top_braid = sh.batch_union([
        top_bed,
        sh.project_knotwork_panel_on_dome(
            surf, -214.0, 214.0, 228.0, 280.0, h_floor=5.4, n_strands=3, n_cycles=6.5,
            weave_amp_mm=3.2, ribbon_hw=6.2, ribbon_hh=4.2, profile="single_chased_channel",
            orientation="horizontal", style="plait", add_frame_and_rivets=True,
        ),
    ])

    # FIXED! HUGE BOLD PROUD Elder Futhark runes PERPENDICULAR to the curved left & right flanks!
    runes_l = ["fehu", "uruz", "thurisaz", "ansuz", "raido", "kaunan", "gebo", "algiz", "tiwaz"]
    runes_r = ["othala", "dagaz", "ingwaz", "mannaz", "berkano", "sowilo", "tiwaz", "algiz", "raido"]
    flank_pts = sh.sample_perimeter_points(outline, 96, inset_mm=41.0)
    left_fl = sorted([(u, v) for u, v in flank_pts if u < -36.0 and -246.0 <= v <= 186.0], key=lambda p: -p[1])
    right_fl = sorted([(u, v) for u, v in flank_pts if u > 36.0 and -246.0 <= v <= 186.0], key=lambda p: -p[1])
    rune_pos: List[Tuple[float, float, float]] = []
    rune_names_all: List[str] = []
    for side_sgn, side_pts, rlist in ((-1.0, left_fl, runes_l), (1.0, right_fl, runes_r)):
        if len(side_pts) >= 4:
            idxs = np.linspace(0, len(side_pts) - 1, len(rlist), dtype=int)
            for k, idx in enumerate(idxs):
                p = side_pts[idx]
                p_prv, p_nxt = side_pts[max(0, idx - 1)], side_pts[min(len(side_pts) - 1, idx + 1)]
                tan_deg = math.degrees(math.atan2(p_nxt[1] - p_prv[1], p_nxt[0] - p_prv[0]))
                # Orient rune upright pointing radially inward/perpendicular to flank tangent!
                rot_deg = tan_deg + (90.0 if side_sgn < 0 else -90.0)
                rune_pos.append((p[0], p[1], rot_deg))
                rune_names_all.append(rlist[k])
    rim_runes = sh.project_runic_band_on_dome(
        surf, rune_names_all, u_positions=rune_pos, half_w=10.5, half_h=14.8,
        stroke_hw=3.2, h_base=-4.0, relief_h=14.8, cut_mode=False,
    )

    v0_boss = 24.0
    motif: List[mf.Manifold] = []
    # Branches 1 & 2: WIDE MULTI-STEPPED FORKED DWARVEN Y-WING KNOTWORK ARMS + CHEVRON TERMINALS!
    for sx in (-1.0, 1.0):
        ang_d = math.radians(44.0)
        ca, sa = math.cos(ang_d), math.sin(ang_d)
        # Bold flared bed widening from 48mm at boss -> 68mm near shoulder!
        arm_p = [
            (sx * (76.0 * ca - 24.0 * sa), v0_boss + 76.0 * sa + 24.0 * ca),
            (sx * (76.0 * ca + 24.0 * sa), v0_boss + 76.0 * sa - 24.0 * ca),
            (sx * (248.0 * ca + 34.0 * sa), v0_boss + 248.0 * sa - 34.0 * ca),
            (sx * (248.0 * ca - 34.0 * sa), v0_boss + 248.0 * sa + 34.0 * ca),
        ]
        cs_a = mf.CrossSection([sh.ensure_ccw_2d(arm_p)])
        motif.append(surf.warp_flat(mf.Manifold.extrude(cs_a, 11.2).translate([0.0, 0.0, -5.5]), max_edge=7.5))
        # Stepped forked Dwarven chevron wings flaring BOTH left & right along upper diagonal arm!
        for f_ang, f_r0, f_len in ((14.0, 116.0, 62.0), (76.0, 126.0, 56.0), (14.0, 182.0, 44.0)):
            fa = math.radians(f_ang)
            p_base = np.array([sx * (f_r0 * ca), v0_boss + f_r0 * sa])
            p_tip = p_base + np.array([sx * f_len * math.cos(fa), f_len * math.sin(fa)])
            uv_f = np.column_stack([np.linspace(p_base[0], p_tip[0], 8), np.linspace(p_base[1], p_tip[1], 8)])
            motif.append(surf.sweep_curve_on_surface(uv_f, 7.2, 13.0, 6.8, profile="cnc_chamfer"))
            motif.append(surf.sweep_curve_on_surface(uv_f, 10.6, 5.2, 4.4, profile="beveled_bar"))
        # Deep shadow rails flanking the diagonal chased braid!
        for off_n in (-24.0, 24.0):
            rs_a = np.linspace(78.0, 246.0, 16)
            uv_r = np.column_stack([sx * (rs_a * ca + off_n * sa), v0_boss + rs_a * sa - off_n * ca])
            motif.append(surf.sweep_curve_on_surface(uv_r, 8.8, 5.4, 6.8, profile="cnc_chamfer"))
        # Clean 2-strand figure-8 chased diagonal braid (crisp geometric X-cells, ZERO zig-zag noise!)
        ts_b = np.linspace(0.0, 1.0, 56)
        rs_b = 84.0 + ts_b * 158.0
        for k_s in range(2):
            ph = 2.0 * math.pi * 3.0 * ts_b + k_s * math.pi
            off_lat = 13.5 * np.sin(ph)
            uv_k = np.column_stack([sx * (rs_b * ca + off_lat * sa), v0_boss + rs_b * sa - off_lat * ca])
            motif.append(surf.sweep_curve_on_surface(uv_k, 8.8 + 2.8 * np.cos(ph), 5.6, 3.8, profile="single_chased_channel"))

    # Branches 3 & 4: Bold stepped horizontal crossbars w/ end bracket clasps & rivets
    for sx in (-1.0, 1.0):
        uv_h = np.column_stack([np.linspace(sx * 94.0, sx * 212.0, 16), np.full(16, v0_boss)])
        motif.append(surf.sweep_curve_on_surface(uv_h, 5.4, 19.0, 7.6, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(uv_h, 8.8, 7.6, 5.2, profile="beveled_bar"))
        b_uv = np.column_stack([np.full(8, sx * 204.0), np.linspace(v0_boss - 36.0, v0_boss + 36.0, 8)])
        motif.append(surf.sweep_curve_on_surface(b_uv, 6.8, 10.2, 7.2, profile="cnc_chamfer"))
        motif.append(sh.project_corner_dome_rivets_on_dome(surf, [(sx * 198.0, v0_boss - 22.0), (sx * 198.0, v0_boss + 22.0)], h_base=13.0, rivet_r=4.6, rivet_h=4.2))

    # Branch 5: Wide ornate LOWER vertical pendant knotwork column
    low_bed_cs = mf.CrossSection([[(-31.0, -270.0), (31.0, -270.0), (31.0, -86.0), (-31.0, -86.0)]])
    motif.append(surf.warp_flat(mf.Manifold.extrude(low_bed_cs, 10.6).translate([0.0, 0.0, -5.0]), max_edge=7.0))
    motif.append(
        sh.project_knotwork_panel_on_dome(
            surf, -29.0, 29.0, -264.0, -90.0, h_floor=7.4, n_strands=3, n_cycles=3.5,
            weave_amp_mm=2.8, ribbon_hw=5.2, ribbon_hh=3.6, profile="single_chased_channel",
            orientation="vertical", style="plait", add_frame_and_rivets=True,
        )
    )
    uv_up = np.column_stack([np.zeros(12), np.linspace(v0_boss + 90.0, 232.0, 12)])
    motif.append(surf.sweep_curve_on_surface(uv_up, 5.8, 17.0, 7.8, profile="cnc_chamfer"))
    motif.append(surf.sweep_curve_on_surface(uv_up, 9.0, 6.8, 5.0, profile="beveled_bar"))

    # Lower-diagonal stepped anvil chevron brackets flaring off collar!
    for sx in (-1.0, 1.0):
        p0 = [sx * 64.0, v0_boss - 62.0]
        p1 = [sx * 124.0, v0_boss - 122.0]
        p2 = [sx * 102.0, v0_boss - 148.0]
        motif.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(p0[0], p1[0], 8), np.linspace(p0[1], p1[1], 8)]), 7.2, 12.6, 6.8, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(p1[0], p2[0], 6), np.linspace(p1[1], p2[1], 6)]), 7.2, 11.4, 6.2, profile="cnc_chamfer"))

    # Multi-tiered slightly-convex hammered octagonal dome (`Boss=54mm`, deep shadow moat, 8 star ribs!)
    rz_flange = [(0.0, -11.0), (108.0, -11.0), (108.0, 8.2), (98.0, 14.8), (82.0, 15.6), (76.0, 20.5), (0.0, 20.5)]
    flange_m = sh.revolve_profile_rz(rz_flange, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    moat_cut = (
        sh.revolve_profile_rz([(0.0, 8.5), (80.0, 8.5), (80.0, 27.0), (0.0, 27.0)], segs=8)
        - sh.revolve_profile_rz([(0.0, 7.5), (69.0, 7.5), (69.0, 29.0), (0.0, 29.0)], segs=8)
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    n_rad, n_th = 18, 64
    ths_o = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False) + math.radians(22.5)
    oct_sec = ((ths_o - math.radians(22.5)) % (math.pi / 4.0)) - (math.pi / 8.0)
    oct_r_scale = math.cos(math.pi / 8.0) / np.cos(oct_sec)
    rings_b: List[np.ndarray] = []
    for rn in np.linspace(0.02, 1.0, n_rad):
        rad_base = 70.0 * rn * oct_r_scale
        # Slightly convex forged octagonal shield dome (`52mm` apex, NOT sharp straight cone!)
        h_base_b = 52.0 - 34.0 * (rn ** 1.38)
        u_pt = rad_base * np.cos(ths_o)
        v_pt = v0_boss + rad_base * np.sin(ths_o)
        peen_b = sh.eval_voronoi_peen_field(u_pt, v_pt, dimple_depth_mm=1.05, cell_mm=13.5, seed=129)
        env = math.sin(math.pi * rn) ** 0.65
        rings_b.append(np.column_stack([u_pt, v_pt, h_base_b + env * (peen_b - 0.35)]))
    rings_b.append(np.column_stack([68.0 * oct_r_scale * np.cos(ths_o), v0_boss + 68.0 * oct_r_scale * np.sin(ths_o), np.full(n_th, 4.0)]))
    dome_m = sh.loft_rings_manifold(rings_b, cap_ends=True, closed_loop=False, name="dwarven_convex_oct_dome")
    arris_parts = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        rs_k = np.linspace(9.0, 71.0, 10)
        uv_k = np.column_stack([rs_k * ca, v0_boss + rs_k * sa])
        hs_k = 52.0 - 33.0 * ((rs_k / 71.0) ** 1.38)
        arris_parts.append(surf.sweep_curve_on_surface(uv_k, hs_k, 3.4, 3.0, profile="gothic_keel"))
    crown_btn = surf.warp_flat(sh.revolve_profile_rz([(0.0, 48.0), (11.5, 48.0), (10.5, 53.5), (4.5, 56.8), (0.0, 57.5)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0]), max_edge=0.0)
    boss_rivs = [(93.0 * math.cos(math.radians(45.0 * k)), v0_boss + 93.0 * math.sin(math.radians(45.0 * k))) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_diff(flange_m, [moat_cut]), max_edge=6.0),
        surf.warp_flat(dome_m, max_edge=5.0),
        *arris_parts, crown_btn,
        sh.project_corner_dome_rivets_on_dome(surf, boss_rivs, h_base=14.2, rivet_r=6.4, rivet_h=6.0, style="dome"),
    ])

    front = sh.batch_union([hull, peen_plate, rim, *clasps, inner_rail, top_braid, rim_runes, *motif, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=14.0, u0=0.0, v0=10.0, span_x=208.0, span_z=248.0, mark_uv=(0.0, -205.0),
    )


def build_sh2_r4() -> mf.Manifold:
    """
    V4_R4 Gothic Cathedral Kite Shield (`409 × 760 mm` — Deep Undercut Cathedral Tracery + Full Dome!):
      1. FULLER CONTINUOUS CONVEX DOME (`dome_x=74, dome_z=34, dome_power=1.62, keel_depth=12`)
         + thick `14.0 mm` structural hull supporting deep `-7.2 mm` shadow bays!
      2. UNDERCUT CATHEDRAL LANCET ARCADE: Deeper shadow pockets, razor-crisp slender Gothic
         tracery (`rib_hh=6.8`), crisp horizontal transom sill right beneath the 6 upper lancets,
         and delicate trefoil inner cusp pendants inside every lancet & lower nave vault!
      3. ULTRA-CRISP 12-PETAL ROSE WINDOW: `8.6 mm` deep recessed backing well, double beaded halos,
         12 trefoil oculi, sleek low 12-flute radial rosette (`dome_h=20 mm` MAX — pure cathedral relief!).
      4. Velvety fine hand-forged steel micro-peen (`dimple=0.34, cell=12.5, step=3.5`) + crisp
         recessed rim rivets (`4.8 mm x 30`) + strictly `open=0, nm=0, isl=1`!
    """
    bp = _load_blueprint("SH2_Gothic_Cathedral_Kite")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    outline = [(max(2.8, abs(u)) * (1.0 if u >= 0 else -1.0) if abs(u) < 2.8 else u, v) for u, v in outline]
    outline = sh.ensure_ccw_2d(outline)

    surf = sh.ShieldDomeSurface(rx=212.0, rz=386.0, dome_x=74.0, dome_z=34.0, dome_power=1.62, keel_depth=12.0, keel_softness=14.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=14.0, nu=54, nv=68)

    inner_field = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-22.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_field, key=len))
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=7.2, bevel_out=2.6, bevel_h=3.6, nu=42, nv=52)])

    peen = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-9.6, h_front=-4.6, dimple_depth_mm=0.36, cell_mm=12.5, step_mm=3.5, seed=225
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=20.0, out_flare=2.6, h_back=-15.0, h_front=12.8,
        stepped=True, rivet_count=30, rivet_r=4.8, rivet_h=4.6, rivet_style="dome", max_edge=7.5,
    )

    crock_uvs = []
    pts_o = sh.resample_closed_polygon(outline, max_step=6.0)
    right_brow = sorted([(float(x), float(z)) for x, z in pts_o if x > 36.0 and z > 245.0], key=lambda p: p[1])
    if len(right_brow) >= 4:
        for idx in np.linspace(0, len(right_brow) - 1, 3, dtype=int):
            u_b, v_b = right_brow[idx]
            crock_uvs.extend([(u_b, v_b), (-u_b, v_b)])
    crockets = sh.project_corner_dome_rivets_on_dome(surf, crock_uvs, h_base=9.2, rivet_r=7.2, rivet_h=7.8, style="pyramid")

    v_rose = 126.0
    ribs: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        # Slender split cornice sill cleanly separating upper lancets from lower nave!
        uv_tr = np.column_stack([np.linspace(sx * 90.0, sx * 186.0, 12), np.full(12, v_rose + 6.0)])
        ribs.append(surf.sweep_curve_on_surface(uv_tr, 6.4, 5.2, 6.4, profile="gothic_keel"))
    for va, vb in ((214.0, 326.0), (-318.0, 36.0)):
        uv_sp = np.column_stack([np.zeros(18), np.linspace(va, vb, 18)])
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 5.8, 6.8, 7.2, profile="cnc_chamfer"))
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 9.0, 3.2, 4.4, profile="gothic_keel"))

    arc_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 44.0], v_spring=246.0, arch_w=54.0, arch_rise=94.0, v_base=136.0, h_base=3.4, rib_hw=3.2, rib_hh=6.8))
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 100.0], v_spring=228.0, arch_w=50.0, arch_rise=80.0, v_base=136.0, h_base=3.4, rib_hw=3.0, rib_hh=6.4))
        arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [sx * 150.0], v_spring=208.0, arch_w=44.0, arch_rise=62.0, v_base=136.0, h_base=3.2, rib_hw=2.8, rib_hh=5.8))

    tb_w = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    rose_well_poly = [(90.0 * math.cos(t), v_rose + 90.0 * math.sin(t)) for t in tb_w]
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(rose_well_poly, depth_mm=8.6, bevel_out=2.2, bevel_h=2.6, nu=28, nv=28)])

    # Proud deeply-undercut 12-petal cathedral rose window + low rosette dome!
    rose = sh.project_rose_medallion_on_dome(
        surf, u0=0.0, v0=v_rose, outer_r=89.0, inner_r=40.0, n_petals=12, h_base=4.2, relief_h=10.6
    )
    oc_parts: List[mf.Manifold] = []
    tb_o = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    for k in range(12):
        ang = 2.0 * math.pi * (k + 0.5) / 12.0
        oc_u, oc_v = 65.0 * math.cos(ang), v_rose + 65.0 * math.sin(ang)
        uv_o = np.column_stack([oc_u + 8.8 * np.cos(tb_o), oc_v + 8.8 * np.sin(tb_o)])
        oc_parts.append(surf.sweep_curve_on_surface(uv_o, 7.6, 2.6, 4.8, profile="gothic_keel", closed_loop=True))
    low_rosette = sh.lego_shield_umbo_boss(
        surf, style="viking_fluted", u0=0.0, v0=v_rose, flange_r=42.0, dome_r=31.0, dome_h=20.0,
        n_flutes=12, n_rivets=12, rivet_r=2.8, rivet_h=2.8, spike_tip=False, twist_rad=0.0,
    )
    btn = surf.warp_flat(sh.revolve_profile_rz([(0.0, 16.0), (8.2, 16.0), (7.0, 21.0), (0.0, 23.5)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v_rose, 0.0]), max_edge=0.0)

    buttress_beziers = [
        ([0.0, -318.0], [18.0, -190.0], [68.0, -45.0], [176.0, 122.0]),
        ([0.0, -198.0], [22.0, -96.0], [56.0, -14.0], [74.0, 62.0]),
        ([0.0, -296.0], [72.0, -172.0], [122.0, -64.0], [122.0, 122.0]),
        ([34.0, 48.0], [92.0, 18.0], [134.0, -45.0], [148.0, -128.0]),
        # Fine secondary nave cusp ribs filling lower vaulting delicately!
        ([0.0, -110.0], [32.0, -148.0], [72.0, -190.0], [96.0, -240.0]),
    ]
    nave_ribs = sh.project_filigree_on_dome(surf, buttress_beziers, h_base=4.2, w0=4.6, w1=3.2, hh0=7.4, hh1=6.0, profile="gothic_keel", mirror_u=True, n_pts=24)
    fleurs = sh.batch_union([
        sh.project_heraldic_fleur_on_dome(surf, u0=-116.0, v0=34.0, scale=0.72, h_base=3.0, relief_h=9.6, rot_deg=12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=+116.0, v0=34.0, scale=0.72, h_base=3.0, relief_h=9.6, rot_deg=-12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=0.0, v0=-112.0, scale=0.84, h_base=3.4, relief_h=10.2, rot_deg=0.0),
    ])

    front = sh.batch_union([hull, peen, rim, crockets, *ribs, *arc_parts, rose, *oc_parts, low_rosette, btn, nave_ribs, fleurs])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=14.0, u0=0.0, v0=-12.0, span_x=184.0, span_z=256.0, mark_uv=(0.0, -218.0),
    )


def build_sh3_r4() -> mf.Manifold:
    """
    V4_R4 Norse Bossed Round Shield (FORKED strictly from Preserved Champion `V4_R2` `7.9`!):
      1. Deep crisp vertical smoked-oak plank seams (`seam=2.55mm`) & organic timber grain
         (`grain=1.35mm`) across the ENTIRE rune field & outer bays (ZERO smooth plastic planks!).
      2. Pronounced softly-rounded 8-swirl fluted Viking iron umbo (`amp=3.8mm`, NO sharp fins!)
         + Voronoi ball-peen hammered dimples + heavy wide riveted flange collar (`flange_r=102, h=64`).
      3. Proud `single_chased_channel` 3-strand Norse braids (`3 specular catchlights/strand!`)
         + heavy overlapping riveted rim-staple clamps (`h_front=15.0mm`)!
      4. Broad flat-faced hammered-peen rectangular iron cross-straps (`42mm` wide) pinned by
         bold dome rivets + clean radial spherical dish (`radial_dome=True, dome_x=40, power=1.70`)!
    """
    outline = sh.outline_round(radius=296.0, segs=128)
    surf = sh.ShieldDomeSurface(rx=304.0, rz=304.0, dome_x=40.0, dome_z=40.0, dome_power=1.70, radial_dome=True)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=13.5, nu=56, nv=56)

    # Crisp deep narrow V-groove timber seams + unmistakable meandering oak grain fissures!
    planks = sh.project_oak_planks_on_dome(
        surf, outline, n_planks=9, h_back=-8.5, h_front=1.4, seam_depth_mm=2.55, grain_depth_mm=1.35, step_mm=4.2, seed=317
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=24.0, out_flare=4.2, h_back=-14.5, h_front=13.2,
        stepped=True, rivet_count=28, rivet_r=5.2, rivet_h=4.6, rivet_style="dome",
        staple_clamps=8, clamp_w=32.0, clamp_in=50.0, max_edge=7.5,
    )

    # Chased 3-strand braids (AutoLab V3 breakthrough: 3 specular catchlights per strand!)
    outer_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=240.0, band_amp=16.5, n_waves=18, n_strands=3,
        ribbon_hw=5.2, ribbon_hh=3.8, h_base=5.2, weave_amp_mm=2.6, profile="single_chased_channel", border_rings=True,
    )
    inner_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=120.0, band_amp=10.5, n_waves=12, n_strands=3,
        ribbon_hw=4.4, ribbon_hh=3.5, h_base=5.4, weave_amp_mm=2.4, profile="single_chased_channel", border_rings=True,
    )

    futhark_seq = [
        "fehu", "uruz", "thurisaz", "ansuz", "raido",
        "kaunan", "gebo", "algiz", "sowilo", "tiwaz",
        "berkano", "mannaz", "ingwaz", "dagaz", "othala",
        "fehu", "ansuz", "raido", "tiwaz", "othala",
    ]
    rune_pos: List[Tuple[float, float, float]] = []
    for q_deg in (0.0, 90.0, 180.0, 270.0):
        for off_deg in (18.0, 31.5, 45.0, 58.5, 72.0):
            ang = math.radians(q_deg + off_deg)
            rune_pos.append((180.0 * math.cos(ang), 180.0 * math.sin(ang), q_deg + off_deg - 90.0))
    tb = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    rune_rails = [
        surf.sweep_curve_on_surface(np.column_stack([rr * np.cos(tb), rr * np.sin(tb)]), 3.8, 3.8, 4.6, profile="cnc_chamfer", closed_loop=True)
        for rr in (152.0, 208.0)
    ]
    rune_ring = sh.project_runic_band_on_dome(
        surf, futhark_seq, u_positions=rune_pos, half_w=11.5, half_h=17.0, stroke_hw=3.5, h_base=-1.5, relief_h=9.6, cut_mode=False,
    )

    # Broad flat-faced hammered-peen iron cross-straps (`42mm` wide, clean beveled edges, bold dome rivets!)
    strap_parts: List[mf.Manifold] = []
    riv_pts: List[Tuple[float, float]] = []
    for k in range(4):
        ang = math.radians(90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        na, nb = -sa, ca
        hw = 21.0
        poly_s = [
            (96.0 * ca - hw * na, 96.0 * sa - hw * nb),
            (288.0 * ca - hw * na, 288.0 * sa - hw * nb),
            (288.0 * ca + hw * na, 288.0 * sa + hw * nb),
            (96.0 * ca + hw * na, 96.0 * sa + hw * nb),
        ]
        strap_parts.append(
            sh.project_hammered_peen_plate_on_dome(
                surf, poly_s, h_back=-2.5, h_front=11.2, dimple_depth_mm=0.78, cell_mm=13.5, step_mm=4.4, seed=340 + k
            )
        )
        for sgn_e in (-1.0, 1.0):
            rs_e = np.linspace(98.0, 286.0, 14)
            uv_e = np.column_stack([rs_e * ca + sgn_e * (hw - 2.0) * na, rs_e * sa + sgn_e * (hw - 2.0) * nb])
            strap_parts.append(surf.sweep_curve_on_surface(uv_e, 10.6, 2.4, 2.4, profile="cnc_chamfer"))
        for rr in (118.0, 180.0, 240.0, 272.0):
            for sgn in (-1.0, 1.0):
                riv_pts.append((rr * ca + sgn * 12.0 * na, rr * sa + sgn * 12.0 * nb))
    cross_straps = sh.batch_union([*strap_parts, sh.project_corner_dome_rivets_on_dome(surf, riv_pts, h_base=10.6, rivet_r=5.2, rivet_h=4.8, style="dome")])

    # Bold softly-rounded 8-swirl fluted hammered Viking iron umbo dome!
    flange_m = sh.revolve_profile_rz([(0.0, -10.0), (102.0, -10.0), (102.0, 7.2), (96.0, 12.0), (74.0, 13.0), (70.0, 17.5), (0.0, 17.5)], segs=72)
    n_rad, n_th = 26, 96
    ths_u = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    rings_u: List[np.ndarray] = []
    for rn in np.linspace(0.015, 1.0, n_rad):
        r_ring = 72.0 * math.sin(0.5 * math.pi * rn)
        h_ring = 11.0 + 53.0 * (math.cos(0.5 * math.pi * rn) ** 0.88)
        env = math.sin(math.pi * rn) ** 1.1
        # Stronger rounded forged swirl flutes (`3.8mm`, zero sharp turbine fins!)
        flute_off = 3.8 * env * (0.62 * np.cos(8.0 * (ths_u + 0.52 * (1.0 - rn) * 1.4)))
        u_pt = (r_ring + flute_off) * np.cos(ths_u)
        v_pt = (r_ring + flute_off) * np.sin(ths_u)
        peen_u = sh.eval_voronoi_peen_field(u_pt, v_pt, dimple_depth_mm=0.95, cell_mm=13.0, seed=349)
        rings_u.append(np.column_stack([u_pt, v_pt, h_ring + env * (peen_u - 0.30)]))
    rings_u.append(np.column_stack([70.0 * np.cos(ths_u), 70.0 * np.sin(ths_u), np.full(n_th, -4.0)]))
    umbo_dome = sh.loft_rings_manifold(rings_u, cap_ends=True, closed_loop=False, name="viking_peen_umbo_r4")
    umbo_rivs = [(88.0 * math.cos(2.0 * math.pi * (k + 0.5) / 8.0), 88.0 * math.sin(2.0 * math.pi * (k + 0.5) / 8.0)) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([flange_m, umbo_dome]), max_edge=6.0),
        sh.project_corner_dome_rivets_on_dome(surf, umbo_rivs, h_base=11.6, rivet_r=6.8, rivet_h=6.4, style="dome"),
    ])

    front = sh.batch_union([hull, planks, rim, outer_braid, inner_braid, *rune_rails, rune_ring, cross_straps, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="center_grip", hull_thickness=13.5, u0=0.0, v0=0.0, span_x=224.0, span_z=224.0, bowl_depth=30.0, mark_uv=(0.0, -172.0),
    )


# ==============================================================================
# ROUND 5: ARCHITECTURAL MUSEUM BREAKTHROUGH (`V4_R5`) -> TRUE 9.0+ TARGET!
# ==============================================================================
def build_sh1_r5() -> mf.Manifold:
    """
    V4_R5 Dwarven Runic Heater Shield (`524 × 670 mm`, `open=0` + True Concept Match!):
      1. FIX `open=4` -> `0`: Cleanly seat forked wing struts `+2.5mm` inside main bed (zero edge kiss!).
      2. BROAD TRUNCATED HAMMERED OCTAGONAL BOSS (`base=74, crown=22, h=46mm` — NO sharp cone spike,
         NO fin ridges!), wide heavy stepped beveled bronze octagonal bezel w/ 8 proud dome rivets,
         deep dark shadow moat, and crisp stepped anvil notches around the bezel!
      3. TRUE ENGRAVED `45°` V-GROOVE ELDER FUTHARK RUNES (`cut_mode=True, depth=3.4mm`) carved
         cleanly into a SOLID raised sloped outer rim flank (`h_front=+6.8mm`, perpendicular upright!).
      4. Bold angular 45° Dwarven key/fretwork top frieze inside deep undercut shadow box + clean
         thickened 2-strand figure-8 chased diagonal Y-wings w/ stepped split-prong terminals!
    """
    bp = _load_blueprint("SH1_Dwarven_Runic_Heater")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    surf = sh.ShieldDomeSurface(rx=262.0, rz=336.0, dome_x=58.0, dome_z=24.0, dome_power=1.95, keel_depth=7.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=14.5, nu=54, nv=60)

    inner_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-60.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_polys, key=len))
    rim_track_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-22.0, mf.JoinType.Miter).to_polygons()
    rim_track_poly = sh.ensure_ccw_2d(max(rim_track_polys, key=len))

    # Build SOLID raised beveled Rune Flank Ring (`h_front=+6.8mm`, `-22..-60mm`) for CRISP V-groove carving!
    rune_band_cs = mf.CrossSection([rim_track_poly]) - mf.CrossSection([inner_poly])
    rune_band_solid = surf.warp_flat(mf.Manifold.extrude(rune_band_cs, 11.8).translate([0.0, 0.0, -5.0]), max_edge=7.5)

    # Carve deep `-6.8 mm` hammered-peen field bay ONLY inside `inner_poly`
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=6.8, bevel_out=2.8, bevel_h=3.4, nu=44, nv=50)])

    # V-groove ENGRAVED Elder Futhark runes carved directly INTO `rune_band_solid`!
    runes_l = ["fehu", "uruz", "thurisaz", "ansuz", "raido", "kaunan", "gebo", "algiz", "tiwaz"]
    runes_r = ["othala", "dagaz", "ingwaz", "mannaz", "berkano", "sowilo", "tiwaz", "algiz", "raido"]
    flank_pts = sh.sample_perimeter_points(outline, 96, inset_mm=41.0)
    left_fl = sorted([(u, v) for u, v in flank_pts if u < -36.0 and -246.0 <= v <= 186.0], key=lambda p: -p[1])
    right_fl = sorted([(u, v) for u, v in flank_pts if u > 36.0 and -246.0 <= v <= 186.0], key=lambda p: -p[1])
    rune_pos: List[Tuple[float, float, float]] = []
    rune_names_all: List[str] = []
    for side_sgn, side_pts, rlist in ((-1.0, left_fl, runes_l), (1.0, right_fl, runes_r)):
        if len(side_pts) >= 4:
            idxs = np.linspace(0, len(side_pts) - 1, len(rlist), dtype=int)
            for k, idx in enumerate(idxs):
                p = side_pts[idx]
                p_prv, p_nxt = side_pts[max(0, idx - 1)], side_pts[min(len(side_pts) - 1, idx + 1)]
                tan_deg = math.degrees(math.atan2(p_nxt[1] - p_prv[1], p_nxt[0] - p_prv[0]))
                rune_pos.append((p[0], p[1], tan_deg + (90.0 if side_sgn < 0 else -90.0)))
                rune_names_all.append(rlist[k])
    rune_cuts = sh.project_runic_band_on_dome(
        surf, rune_names_all, u_positions=rune_pos, half_w=10.5, half_h=14.6,
        stroke_hw=2.8, h_base=6.8, relief_h=4.6, cut_mode=True,
    )
    rune_band_carved = sh.batch_diff(rune_band_solid, [rune_cuts])

    # Crisp dark hammered-peen iron field bay (`h_front=-3.8mm`, strong 1.3mm bowls!)
    peen_plate = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-10.0, h_front=-3.6, dimple_depth_mm=1.30, cell_mm=16.0, step_mm=3.6, seed=141
    )

    # Heavy bold stepped beveled iron outer rim (`h_front=14.2mm`, 26 proud rivets!)
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=22.0, out_flare=3.4, h_back=-15.5, h_front=14.2,
        stepped=True, rivet_count=26, rivet_r=5.8, rivet_h=5.4, rivet_style="dome", max_edge=7.5,
    )

    clasps: List[mf.Manifold] = []
    clasp_rivs: List[Tuple[float, float]] = []
    for sx in (-1.0, 1.0):
        c_poly = [
            (sx * 262.0, 318.0), (sx * 194.0, 320.0), (sx * 194.0, 286.0),
            (sx * 234.0, 284.0), (sx * 234.0, 242.0), (sx * 262.0, 242.0),
        ]
        cs_c = mf.CrossSection([sh.ensure_ccw_2d(c_poly)])
        blk = sh.batch_union([
            mf.Manifold.extrude(cs_c, 28.5).translate([0.0, 0.0, -12.5]),
            mf.Manifold.extrude(cs_c.offset(-3.0, mf.JoinType.Miter), 4.6).translate([0.0, 0.0, 15.6]),
        ])
        clasps.append(surf.warp_flat(blk, max_edge=7.0))
        clasp_rivs.extend([(sx * 246.0, 302.0), (sx * 210.0, 303.0), (sx * 246.0, 258.0)])
    clasps.append(sh.project_corner_dome_rivets_on_dome(surf, clasp_rivs, h_base=19.0, rivet_r=5.8, rivet_h=5.4, style="dome"))

    ir_poly = sh.resample_polyline(np.asarray(inner_poly, dtype=np.float64), 118, closed=True)
    inner_rail = surf.sweep_curve_on_surface(ir_poly, 6.6, 5.6, 7.6, profile="cnc_chamfer", closed_loop=True)

    # Chunky ANGULAR 45° Dwarven interlocking key/fretwork top frieze inside deep undercut shadow box!
    top_bed_cs = mf.CrossSection([[(-218.0, 224.0), (218.0, 224.0), (218.0, 284.0), (-218.0, 284.0)]])
    top_bed = surf.warp_flat(mf.Manifold.extrude(top_bed_cs, 6.2).translate([0.0, 0.0, -5.0]), max_edge=8.0)
    top_braid = sh.batch_union([
        top_bed,
        sh.project_knotwork_panel_on_dome(
            surf, -214.0, 214.0, 228.0, 280.0, h_floor=5.4, n_strands=3, n_cycles=7.0,
            weave_amp_mm=3.2, ribbon_hw=5.4, ribbon_hh=4.8, profile="beveled_bar",
            orientation="horizontal", style="angular_fretwork", add_frame_and_rivets=True,
        ),
    ])

    v0_boss = 24.0
    motif: List[mf.Manifold] = []
    # Bold thickened 2-strand Y-wing diagonal knotwork arms + non-coplanar stepped split prongs (`open=0`!)
    for sx in (-1.0, 1.0):
        ang_d = math.radians(44.0)
        ca, sa = math.cos(ang_d), math.sin(ang_d)
        arm_p = [
            (sx * (76.0 * ca - 26.0 * sa), v0_boss + 76.0 * sa + 26.0 * ca),
            (sx * (76.0 * ca + 26.0 * sa), v0_boss + 76.0 * sa - 26.0 * ca),
            (sx * (248.0 * ca + 36.0 * sa), v0_boss + 248.0 * sa - 36.0 * ca),
            (sx * (248.0 * ca - 36.0 * sa), v0_boss + 248.0 * sa + 36.0 * ca),
        ]
        cs_a = mf.CrossSection([sh.ensure_ccw_2d(arm_p)])
        motif.append(surf.warp_flat(mf.Manifold.extrude(cs_a, 12.2).translate([0.0, 0.0, -5.5]), max_edge=7.5))
        # Split prongs cleanly shifted `+3.5mm` off any rail intersection (zero open=4 pinch!)
        for f_ang, f_r0, f_len in ((12.0, 120.0, 58.0), (78.0, 132.0, 52.0), (14.0, 188.0, 42.0)):
            fa = math.radians(f_ang)
            p_base = np.array([sx * (f_r0 * ca), v0_boss + f_r0 * sa])
            p_tip = p_base + np.array([sx * f_len * math.cos(fa), f_len * math.sin(fa)])
            uv_f = np.column_stack([np.linspace(p_base[0], p_tip[0], 8), np.linspace(p_base[1], p_tip[1], 8)])
            motif.append(surf.sweep_curve_on_surface(uv_f, 7.6, 13.8, 7.4, profile="cnc_chamfer"))
            motif.append(surf.sweep_curve_on_surface(uv_f, 11.4, 5.4, 4.6, profile="beveled_bar"))
        for off_n in (-26.0, 26.0):
            rs_a = np.linspace(78.0, 246.0, 16)
            uv_r = np.column_stack([sx * (rs_a * ca + off_n * sa), v0_boss + rs_a * sa - off_n * ca])
            motif.append(surf.sweep_curve_on_surface(uv_r, 9.4, 5.6, 7.2, profile="cnc_chamfer"))
        ts_b = np.linspace(0.0, 1.0, 56)
        rs_b = 84.0 + ts_b * 158.0
        for k_s in range(2):
            ph = 2.0 * math.pi * 3.0 * ts_b + k_s * math.pi
            off_lat = 14.0 * np.sin(ph)
            uv_k = np.column_stack([sx * (rs_b * ca + off_lat * sa), v0_boss + rs_b * sa - off_lat * ca])
            motif.append(surf.sweep_curve_on_surface(uv_k, 9.4 + 3.0 * np.cos(ph), 5.8, 4.0, profile="single_chased_channel"))

    # Heavy beveled horizontal crossbars + vertical key + stepped lower pendant knotwork column!
    for sx in (-1.0, 1.0):
        uv_h = np.column_stack([np.linspace(sx * 94.0, sx * 212.0, 16), np.full(16, v0_boss)])
        motif.append(surf.sweep_curve_on_surface(uv_h, 6.2, 20.0, 8.2, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(uv_h, 9.8, 7.8, 5.4, profile="beveled_bar"))
        b_uv = np.column_stack([np.full(8, sx * 204.0), np.linspace(v0_boss - 38.0, v0_boss + 38.0, 8)])
        motif.append(surf.sweep_curve_on_surface(b_uv, 7.6, 10.6, 7.6, profile="cnc_chamfer"))
        motif.append(sh.project_corner_dome_rivets_on_dome(surf, [(sx * 198.0, v0_boss - 22.0), (sx * 198.0, v0_boss + 22.0)], h_base=14.0, rivet_r=4.8, rivet_h=4.4))

    low_bed_cs = mf.CrossSection([[(-32.0, -270.0), (32.0, -270.0), (32.0, -86.0), (-32.0, -86.0)]])
    motif.append(surf.warp_flat(mf.Manifold.extrude(low_bed_cs, 11.4).translate([0.0, 0.0, -5.0]), max_edge=7.0))
    motif.append(
        sh.project_knotwork_panel_on_dome(
            surf, -30.0, 30.0, -264.0, -90.0, h_floor=8.0, n_strands=3, n_cycles=3.5,
            weave_amp_mm=3.0, ribbon_hw=5.2, ribbon_hh=3.8, profile="single_chased_channel",
            orientation="vertical", style="plait", add_frame_and_rivets=True,
        )
    )
    uv_up = np.column_stack([np.zeros(12), np.linspace(v0_boss + 90.0, 232.0, 12)])
    motif.append(surf.sweep_curve_on_surface(uv_up, 6.4, 18.0, 8.2, profile="cnc_chamfer"))
    motif.append(surf.sweep_curve_on_surface(uv_up, 9.8, 7.0, 5.2, profile="beveled_bar"))

    for sx in (-1.0, 1.0):
        p0, p1, p2 = [sx * 64.0, v0_boss - 62.0], [sx * 124.0, v0_boss - 122.0], [sx * 102.0, v0_boss - 148.0]
        motif.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(p0[0], p1[0], 8), np.linspace(p0[1], p1[1], 8)]), 7.6, 13.0, 7.2, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(p1[0], p2[0], 6), np.linspace(p1[1], p2[1], 6)]), 7.6, 11.8, 6.6, profile="cnc_chamfer"))

    # BROAD TRUNCATED MULTI-TIERED OCTAGONAL DWARVEN BOSS (NO pointy spike!) + 8 hammered facets + deep moat!
    rz_flange = [(0.0, -11.0), (110.0, -11.0), (110.0, 9.0), (99.0, 15.8), (82.0, 16.6), (76.0, 22.0), (0.0, 22.0)]
    flange_m = sh.revolve_profile_rz(rz_flange, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    moat_cut = (
        sh.revolve_profile_rz([(0.0, 9.0), (80.0, 9.0), (80.0, 29.0), (0.0, 29.0)], segs=8)
        - sh.revolve_profile_rz([(0.0, 8.0), (69.0, 8.0), (69.0, 31.0), (0.0, 31.0)], segs=8)
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    # Clean truncated octagonal hammered dome (`apex flat r=20 mm`, convex shoulders, `h=48 mm`!)
    rz_trunc = [(0.0, 10.0), (74.0, 10.0), (72.0, 20.0), (60.0, 33.5), (38.0, 44.0), (20.0, 47.5), (0.0, 48.0)]
    dome_raw = sh.revolve_profile_rz(rz_trunc, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    # Crisp inlaid recessed octagonal bronze ring inside the flat truncated apex!
    top_inlay = sh.revolve_profile_rz([(0.0, 44.0), (16.5, 44.0), (16.5, 49.5), (12.0, 52.0), (0.0, 52.0)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    boss_rivs = [(94.0 * math.cos(math.radians(45.0 * k)), v0_boss + 94.0 * math.sin(math.radians(45.0 * k))) for k in range(8)]
    # 8 small recessed corner lugs framing the octagonal bezel collar
    lugs = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        uv_l = np.column_stack([np.linspace(98.0 * ca, 118.0 * ca, 5), v0_boss + np.linspace(98.0 * sa, 118.0 * sa, 5)])
        lugs.append(surf.sweep_curve_on_surface(uv_l, 9.5, 8.8, 7.2, profile="cnc_chamfer"))
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([sh.batch_diff(flange_m, [moat_cut]), dome_raw, top_inlay]), max_edge=6.0),
        *lugs,
        sh.project_corner_dome_rivets_on_dome(surf, boss_rivs, h_base=15.0, rivet_r=6.6, rivet_h=6.2, style="dome"),
    ])

    front = sh.batch_union([hull, rune_band_carved, peen_plate, rim, *clasps, inner_rail, top_braid, *motif, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=14.5, u0=0.0, v0=10.0, span_x=208.0, span_z=248.0, mark_uv=(0.0, -205.0),
    )


def build_sh2_r5() -> mf.Manifold:
    """
    V4_R5 Gothic Cathedral Kite Shield (`409 × 760 mm`, TRUE Pierced-Look Rose + Trefoil Lancets!):
      1. FULL CONTINUOUS CONVEX DOME (`dome_x=66, dome_z=36, dome_power=2.15, keel_depth=14`) ->
         eliminates lower-half belly gap against Side 90° target envelope!
      2. RAZOR-SHARP GOTHIC 12-PETAL ROSE WINDOW (ZERO chunky spherical balls! ZERO plain drum!):
         - Deep `-9.0 mm` pitch-black recessed shadow well directly behind the wheel
         - Delicate chamfered outer/mid/inner concentric bronze rings (`thin sharp moldings`)
         - 12 crisp pointed Gothic ogival petals + 12 sharp slender radial mullions converging
           cleanly into a sleek low 8-faceted cathedral rosette center (`flange_r=28, h=18mm`!)
      3. TRUE TREFOIL-CUSPED UPPER LANCET ARCADE: Twin sub-lancet mullions + crisp inward-curving
         Gothic trefoil cusp horns inside every arch head + upper quatrefoil oculus rings!
      4. Fine velvety forged micro-peen steel (`dimple=0.30, cell=11.5, step=3.5`) + crisp fine
         rim rivets (`3.2 mm x 36`) + `open=0, nm=0, isl=1`!
    """
    bp = _load_blueprint("SH2_Gothic_Cathedral_Kite")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    outline = [(max(2.8, abs(u)) * (1.0 if u >= 0 else -1.0) if abs(u) < 2.8 else u, v) for u, v in outline]
    outline = sh.ensure_ccw_2d(outline)

    surf = sh.ShieldDomeSurface(rx=212.0, rz=386.0, dome_x=66.0, dome_z=36.0, dome_power=2.15, keel_depth=14.0, keel_softness=14.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=14.5, nu=54, nv=68)

    inner_field = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-21.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_field, key=len))
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=7.4, bevel_out=2.6, bevel_h=3.6, nu=42, nv=52)])

    peen = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-10.0, h_front=-4.8, dimple_depth_mm=0.32, cell_mm=11.5, step_mm=3.5, seed=235
    )

    # Fine multi-stepped Gothic steel perimeter rim + delicate 36 small crisp rivets!
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=19.0, out_flare=2.4, h_back=-15.5, h_front=13.0,
        stepped=True, rivet_count=36, rivet_r=3.2, rivet_h=3.2, rivet_style="dome", max_edge=7.5,
    )

    crock_uvs = []
    pts_o = sh.resample_closed_polygon(outline, max_step=6.0)
    right_brow = sorted([(float(x), float(z)) for x, z in pts_o if x > 36.0 and z > 245.0], key=lambda p: p[1])
    if len(right_brow) >= 4:
        for idx in np.linspace(0, len(right_brow) - 1, 3, dtype=int):
            u_b, v_b = right_brow[idx]
            crock_uvs.extend([(u_b, v_b), (-u_b, v_b)])
    crockets = sh.project_corner_dome_rivets_on_dome(surf, crock_uvs, h_base=9.6, rivet_r=7.0, rivet_h=8.0, style="pyramid")

    v_rose = 126.0
    ribs: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        uv_tr = np.column_stack([np.linspace(sx * 90.0, sx * 186.0, 12), np.full(12, v_rose + 6.0)])
        ribs.append(surf.sweep_curve_on_surface(uv_tr, 6.6, 4.8, 6.8, profile="gothic_keel"))
    for va, vb in ((216.0, 326.0), (-318.0, 36.0)):
        uv_sp = np.column_stack([np.zeros(18), np.linspace(va, vb, 18)])
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 6.0, 6.2, 7.6, profile="cnc_chamfer"))
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 9.4, 2.8, 4.6, profile="gothic_keel"))

    # Upper Cathedral Arcade w/ TRUE INWARD TREFOIL CUSP HORNS inside every arch head!
    arc_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        for uc_a, v_sp, aw, ar, rhw, rhh in (
            (sx * 44.0, 246.0, 54.0, 94.0, 2.9, 6.8),
            (sx * 100.0, 228.0, 50.0, 80.0, 2.7, 6.4),
            (sx * 150.0, 208.0, 44.0, 62.0, 2.5, 5.8),
        ):
            arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [uc_a], v_spring=v_sp, arch_w=aw, arch_rise=ar, v_base=136.0, h_base=3.8, rib_hw=rhw, rib_hh=rhh))
            # Add symmetric crisp inward-pointing Gothic trefoil cusp horns!
            for sgn_c in (-1.0, 1.0):
                p_c0 = [uc_a + sgn_c * (0.44 * aw), v_sp + 0.14 * ar]
                p_c1 = [uc_a + sgn_c * (0.24 * aw), v_sp + 0.28 * ar]
                p_c2 = [uc_a + sgn_c * (0.34 * aw), v_sp + 0.42 * ar]
                arc_parts.append(surf.sweep_curve_on_surface(sh.sample_bezier_2d(p_c0, p_c1, p_c1, p_c2, 10), 6.2, 2.0, 4.4, profile="gothic_keel"))

    # DEEP `-9.0 mm` recessed rose-window shadow well!
    tb_w = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    rose_well_poly = [(90.0 * math.cos(t), v_rose + 90.0 * math.sin(t)) for t in tb_w]
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(rose_well_poly, depth_mm=9.0, bevel_out=2.2, bevel_h=2.8, nu=32, nv=32)])

    # RAZOR-SHARP 12-PETAL GOTHIC STAINED-GLASS ROSE WHEEL (ZERO spherical beads, ZERO chunky drum!)
    rose_parts: List[mf.Manifold] = []
    for r_ring, hw_r, hh_r in ((88.0, 4.8, 8.8), (79.0, 2.4, 6.8), (54.0, 2.2, 6.6), (29.0, 3.0, 7.2)):
        uv_r = np.column_stack([r_ring * np.cos(tb_w), v_rose + r_ring * np.sin(tb_w)])
        rose_parts.append(surf.sweep_curve_on_surface(uv_r, 5.8, hw_r, hh_r, profile="gothic_keel", closed_loop=True))
    tb_o = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        ang_n = 2.0 * math.pi * (k + 0.5) / 12.0
        # Razor-slender radial spoke mullion all the way from r=27..87!
        rs_s = np.linspace(27.0, 87.0, 12)
        rose_parts.append(surf.sweep_curve_on_surface(np.column_stack([rs_s * math.cos(ang), v_rose + rs_s * math.sin(ang)]), 6.0, 2.1, 6.6, profile="gothic_keel"))
        # Crisp pointed ogival Gothic petal arch bridging spokes at r=54..79!
        p_l = [54.0 * math.cos(ang), v_rose + 54.0 * math.sin(ang)]
        p_r = [54.0 * math.cos(ang + 2.0 * math.pi / 12.0), v_rose + 54.0 * math.sin(ang + 2.0 * math.pi / 12.0)]
        p_t = [79.0 * math.cos(ang_n), v_rose + 79.0 * math.sin(ang_n)]
        rose_parts.append(surf.sweep_curve_on_surface(sh.sample_bezier_2d(p_l, [69.0 * math.cos(ang + 0.06), v_rose + 69.0 * math.sin(ang + 0.06)], p_t, p_t, 10), 6.2, 2.0, 6.2, profile="gothic_keel"))
        rose_parts.append(surf.sweep_curve_on_surface(sh.sample_bezier_2d(p_r, [69.0 * math.cos(ang + 2.0 * math.pi / 12.0 - 0.06), v_rose + 69.0 * math.sin(ang + 2.0 * math.pi / 12.0 - 0.06)], p_t, p_t, 10), 6.2, 2.0, 6.2, profile="gothic_keel"))
        # Crisp miniature open oculus ring nestled inside each outer petal!
        oc_u, oc_v = 65.5 * math.cos(ang_n), v_rose + 65.5 * math.sin(ang_n)
        rose_parts.append(surf.sweep_curve_on_surface(np.column_stack([oc_u + 7.2 * np.cos(tb_o), oc_v + 7.2 * np.sin(tb_o)]), 6.4, 1.8, 5.4, profile="gothic_keel", closed_loop=True))
    # Delicate low-profile 8-faceted Gothic rosette center jewel (`flange_r=28, dome_h=18 mm`!)
    center_rosette = surf.warp_flat(
        sh.revolve_profile_rz([(0.0, -10.0), (28.0, -10.0), (28.0, 6.0), (22.0, 12.0), (11.0, 16.5), (0.0, 18.0)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v_rose, 0.0]),
        max_edge=5.0,
    )

    buttress_beziers = [
        ([0.0, -318.0], [18.0, -190.0], [68.0, -45.0], [176.0, 122.0]),
        ([0.0, -198.0], [22.0, -96.0], [56.0, -14.0], [74.0, 62.0]),
        ([0.0, -296.0], [72.0, -172.0], [122.0, -64.0], [122.0, 122.0]),
        ([34.0, 48.0], [92.0, 18.0], [134.0, -45.0], [148.0, -128.0]),
        ([0.0, -110.0], [32.0, -148.0], [72.0, -190.0], [96.0, -240.0]),
        # Fine Gothic spandrel arches below transom corners
        ([96.0, 122.0], [128.0, 82.0], [156.0, 42.0], [172.0, -28.0]),
    ]
    nave_ribs = sh.project_filigree_on_dome(surf, buttress_beziers, h_base=4.6, w0=4.2, w1=2.9, hh0=7.6, hh1=6.2, profile="gothic_keel", mirror_u=True, n_pts=24)
    fleurs = sh.batch_union([
        sh.project_heraldic_fleur_on_dome(surf, u0=-116.0, v0=34.0, scale=0.72, h_base=3.4, relief_h=9.6, rot_deg=12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=+116.0, v0=34.0, scale=0.72, h_base=3.4, relief_h=9.6, rot_deg=-12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=0.0, v0=-112.0, scale=0.84, h_base=3.8, relief_h=10.2, rot_deg=0.0),
    ])

    front = sh.batch_union([hull, peen, rim, crockets, *ribs, *arc_parts, *rose_parts, center_rosette, nave_ribs, fleurs])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=14.5, u0=0.0, v0=-12.0, span_x=184.0, span_z=256.0, mark_uv=(0.0, -218.0),
    )


def build_sh3_r5() -> mf.Manifold:
    """
    V4_R5 Norse Bossed Round Shield (`600 × 600 mm` — TRUE Carved-In Oak Runes + Clean Swirl Umbo!):
      1. FIX `hull` floor bug! Recess `hull` down to `h_front = -2.2 mm` so EVERY vertical oak
         plank V-seam (`2.4mm`), EVERY meandering wood check (`1.3mm`), and EVERY **ENGRAVED
         45° V-GROOVE ELDER FUTHARK RUNE (`cut_mode=True, depth=3.2mm`)** carves straight into
         solid unobstructed `+4.2 mm`-thick smoked oak boards — ZERO flat floor blocking grooves!
      2. CLEAN SYMMETRICAL 8-SWIRL VIKING IRON UMBO DOME (ZERO lumpy irregular Voronoi wobble!)
         + wide riveted iron flange collar (`flange_r=102, h=64, 8 bold 6.8mm dome rivets`)!
      3. CLEAN ROUNDED CELTIC ROPE BRAIDS (`profile="round"` inner + `"double_grooved"` outer,
         smooth clean weave — ZERO spiky chevrons around collar!).
      4. Broad flat-faced hammered-peen rectangular iron cross-straps (`44mm` wide) + heavy rim
         staple clamps + deeper radial Viking dish (`radial_dome=True, dome_x=44, power=1.78`)!
    """
    outline = sh.outline_round(radius=296.0, segs=128)
    surf = sh.ShieldDomeSurface(rx=304.0, rz=304.0, dome_x=44.0, dome_z=44.0, dome_power=1.78, radial_dome=True)
    # Recessed structural hull (`h ∈ [-14.0, -2.0]`) so solid oak boards at `h_front=+4.2` NEVER clip against hull!
    hull_base = sh.lego_shield_dome_shell(surf, outline, thickness_mm=12.0, nu=56, nv=56)
    hull = surf.build_smooth_dome_sheet(-304.0, 304.0, -304.0, 304.0, h_back=-14.0, h_front=-2.0, nu=52, nv=52)
    clip_r = surf.warp_flat(mf.Manifold.extrude(mf.CrossSection([sh.ensure_ccw_2d(outline)]), 24.0).translate([0.0, 0.0, -18.0]), max_edge=8.0)
    hull = hull ^ clip_r

    # Solid unobstructed weathered vertical oak boards (`h_front=+4.2mm`, deep 2.4mm V-seams + rich 1.3mm grain!)
    planks_raw = sh.project_oak_planks_on_dome(
        surf, outline, n_planks=9, h_back=-8.0, h_front=4.2, seam_depth_mm=2.45, grain_depth_mm=1.30, step_mm=4.2, seed=351
    )

    # TRUE CARVED-IN `45°` V-GROOVE ELDER FUTHARK RUNES incised directly INTO the solid oak planks!
    futhark_seq = [
        "fehu", "uruz", "thurisaz", "ansuz", "raido",
        "kaunan", "gebo", "algiz", "sowilo", "tiwaz",
        "berkano", "mannaz", "ingwaz", "dagaz", "othala",
        "fehu", "ansuz", "raido", "tiwaz", "othala",
    ]
    rune_pos: List[Tuple[float, float, float]] = []
    for q_deg in (0.0, 90.0, 180.0, 270.0):
        for off_deg in (18.0, 31.5, 45.0, 58.5, 72.0):
            ang = math.radians(q_deg + off_deg)
            rune_pos.append((180.0 * math.cos(ang), 180.0 * math.sin(ang), q_deg + off_deg - 90.0))
    rune_cuts = sh.project_runic_band_on_dome(
        surf, futhark_seq, u_positions=rune_pos, half_w=11.8, half_h=17.5, stroke_hw=3.2, h_base=4.2, relief_h=4.0, cut_mode=True,
    )
    planks_carved = sh.batch_diff(planks_raw, [rune_cuts])

    # Crisp concentric incised-style border rails framing the carved rune oak ring
    tb = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    rune_rails = [
        surf.sweep_curve_on_surface(np.column_stack([rr * np.cos(tb), rr * np.sin(tb)]), 5.4, 3.8, 4.4, profile="cnc_chamfer", closed_loop=True)
        for rr in (152.0, 208.0)
    ]

    # Heavy U-channel iron rim binding + 8 bold forged riveted staple clamps
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=24.0, out_flare=4.5, h_back=-15.5, h_front=14.6,
        stepped=True, rivet_count=28, rivet_r=5.4, rivet_h=4.8, rivet_style="dome",
        staple_clamps=8, clamp_w=34.0, clamp_in=52.0, max_edge=7.5,
    )

    # CLEAN rounded Norse rope braids (`double_grooved` outer + smooth `round` inner — ZERO spiky chevrons!)
    outer_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=240.0, band_amp=16.5, n_waves=18, n_strands=3,
        ribbon_hw=5.2, ribbon_hh=3.8, h_base=7.2, weave_amp_mm=2.4, profile="double_grooved", border_rings=True,
    )
    inner_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=122.0, band_amp=10.0, n_waves=10, n_strands=3,
        ribbon_hw=4.8, ribbon_hh=3.6, h_base=7.6, weave_amp_mm=2.2, profile="round", border_rings=True,
    )

    # 4 BROAD FLAT-FACED HAMMERED-PEEN IRON CROSS-STRAPS (`44mm` wide, clean square ends, bold dome rivets!)
    strap_parts: List[mf.Manifold] = []
    riv_pts: List[Tuple[float, float]] = []
    for k in range(4):
        ang = math.radians(90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        na, nb = -sa, ca
        hw = 22.0
        poly_s = [
            (98.0 * ca - hw * na, 98.0 * sa - hw * nb),
            (288.0 * ca - hw * na, 288.0 * sa - hw * nb),
            (288.0 * ca + hw * na, 288.0 * sa + hw * nb),
            (98.0 * ca + hw * na, 98.0 * sa + hw * nb),
        ]
        strap_parts.append(
            sh.project_hammered_peen_plate_on_dome(
                surf, poly_s, h_back=-1.5, h_front=12.6, dimple_depth_mm=0.72, cell_mm=13.5, step_mm=4.4, seed=360 + k
            )
        )
        for sgn_e in (-1.0, 1.0):
            rs_e = np.linspace(100.0, 286.0, 14)
            uv_e = np.column_stack([rs_e * ca + sgn_e * (hw - 2.0) * na, rs_e * sa + sgn_e * (hw - 2.0) * nb])
            strap_parts.append(surf.sweep_curve_on_surface(uv_e, 12.2, 2.5, 2.4, profile="cnc_chamfer"))
        for rr in (122.0, 180.0, 240.0, 272.0):
            for sgn in (-1.0, 1.0):
                riv_pts.append((rr * ca + sgn * 12.5 * na, rr * sa + sgn * 12.5 * nb))
    cross_straps = sh.batch_union([*strap_parts, sh.project_corner_dome_rivets_on_dome(surf, riv_pts, h_base=12.0, rivet_r=5.2, rivet_h=4.8, style="dome")])

    # CLEAN SYMMETRICAL 8-SWIRL VIKING IRON UMBO DOME (ZERO lumpy Voronoi wobble!)
    flange_m = sh.revolve_profile_rz([(0.0, -10.0), (104.0, -10.0), (104.0, 9.2), (96.0, 14.2), (74.0, 15.2), (70.0, 19.5), (0.0, 19.5)], segs=80)
    n_rad, n_th = 28, 112
    ths_u = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    rings_u: List[np.ndarray] = []
    for rn in np.linspace(0.015, 1.0, n_rad):
        r_ring = 72.0 * math.sin(0.5 * math.pi * rn)
        h_ring = 13.0 + 51.0 * (math.cos(0.5 * math.pi * rn) ** 0.88)
        env = math.sin(math.pi * rn) ** 1.15
        flute_off = 3.6 * env * (0.65 * np.cos(8.0 * (ths_u + 0.65 * (1.0 - rn) * 1.35)))
        u_pt = (r_ring + flute_off) * np.cos(ths_u)
        v_pt = (r_ring + flute_off) * np.sin(ths_u)
        rings_u.append(np.column_stack([u_pt, v_pt, np.full(n_th, h_ring)]))
    rings_u.append(np.column_stack([70.0 * np.cos(ths_u), 70.0 * np.sin(ths_u), np.full(n_th, -4.0)]))
    umbo_dome = sh.loft_rings_manifold(rings_u, cap_ends=True, closed_loop=False, name="viking_clean_swirl_umbo")
    umbo_rivs = [(89.0 * math.cos(2.0 * math.pi * (k + 0.5) / 8.0), 89.0 * math.sin(2.0 * math.pi * (k + 0.5) / 8.0)) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([flange_m, umbo_dome]), max_edge=6.0),
        sh.project_corner_dome_rivets_on_dome(surf, umbo_rivs, h_base=13.8, rivet_r=6.8, rivet_h=6.4, style="dome"),
    ])

    front = sh.batch_union([hull, planks_carved, rim, outer_braid, inner_braid, *rune_rails, cross_straps, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="center_grip", hull_thickness=14.0, u0=0.0, v0=0.0, span_x=224.0, span_z=224.0, bowl_depth=30.0, mark_uv=(0.0, -172.0),
    )


# ==============================================================================
# ROUND 6: MUSEUM LOCK (`V4_R6`) — FULL DOME ENVELOPE + FLAT NORSE BRAIDS + 0/0/0/0!
# ==============================================================================
def build_sh1_r6() -> mf.Manifold:
    """
    V4_R6 Dwarven Runic Heater Shield (forked from visual winner `V4_R5` `7.2`, fixing `flipped_edges`!):
      - Deeper convex heater dome (`dome_x=66, dome_z=26, thickness=16.0`) + taller truncated hammered
        octagonal boss (`h=56mm`, flat top inlay + 8 forged facets) filling Side 90° target envelope!
      - Heavy stepped outer iron rim (`rim_width=28mm, h=16.0mm`) + bold corner L-plates (4 rivets each!)
      - Crisp deep V-groove flank runes (`cut=4.0mm, stroke_hw=3.2mm`) on raised chamfered steel border
      - Bold clean multi-tiered beveled bronze Y-arms w/ bifurcated stepped wings & wider 4/8 o'clock lugs
    """
    bp = _load_blueprint("SH1_Dwarven_Runic_Heater")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    surf = sh.ShieldDomeSurface(rx=262.0, rz=336.0, dome_x=66.0, dome_z=26.0, dome_power=2.02, keel_depth=8.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=16.0, nu=54, nv=60)

    inner_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-64.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_polys, key=len))
    rim_track_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-26.0, mf.JoinType.Miter).to_polygons()
    rim_track_poly = sh.ensure_ccw_2d(max(rim_track_polys, key=len))

    rune_band_cs = mf.CrossSection([rim_track_poly]) - mf.CrossSection([inner_poly])
    rune_band_solid = surf.warp_flat(mf.Manifold.extrude(rune_band_cs, 13.0).translate([0.0, 0.0, -5.5]), max_edge=7.5)
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=7.4, bevel_out=2.8, bevel_h=3.6, nu=44, nv=50)])

    runes_l = ["fehu", "uruz", "thurisaz", "ansuz", "raido", "kaunan", "gebo", "algiz", "tiwaz"]
    runes_r = ["othala", "dagaz", "ingwaz", "mannaz", "berkano", "sowilo", "tiwaz", "algiz", "raido"]
    flank_pts = sh.sample_perimeter_points(outline, 96, inset_mm=45.0)
    left_fl = sorted([(u, v) for u, v in flank_pts if u < -38.0 and -246.0 <= v <= 186.0], key=lambda p: -p[1])
    right_fl = sorted([(u, v) for u, v in flank_pts if u > 38.0 and -246.0 <= v <= 186.0], key=lambda p: -p[1])
    rune_pos: List[Tuple[float, float, float]] = []
    rune_names_all: List[str] = []
    for side_sgn, side_pts, rlist in ((-1.0, left_fl, runes_l), (1.0, right_fl, runes_r)):
        if len(side_pts) >= 4:
            for k, idx in enumerate(np.linspace(0, len(side_pts) - 1, len(rlist), dtype=int)):
                p = side_pts[idx]
                p_prv, p_nxt = side_pts[max(0, idx - 1)], side_pts[min(len(side_pts) - 1, idx + 1)]
                tan_deg = math.degrees(math.atan2(p_nxt[1] - p_prv[1], p_nxt[0] - p_prv[0]))
                rune_pos.append((p[0], p[1], tan_deg + (90.0 if side_sgn < 0 else -90.0)))
                rune_names_all.append(rlist[k])
    rune_cuts = sh.project_runic_band_on_dome(
        surf, rune_names_all, u_positions=rune_pos, half_w=11.0, half_h=15.0,
        stroke_hw=3.2, h_base=7.5, relief_h=5.2, cut_mode=True,
    )
    rune_band_carved = sh.batch_diff(rune_band_solid, [rune_cuts])

    peen_plate = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-11.0, h_front=-4.0, dimple_depth_mm=1.35, cell_mm=18.5, step_mm=3.7, seed=151
    )

    # Heavy bold stepped steel rim (`28mm` wide, `16.0mm` proud) + 26 bold rivets!
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=28.0, out_flare=3.6, h_back=-16.5, h_front=16.0,
        stepped=True, rivet_count=26, rivet_r=6.2, rivet_h=5.8, rivet_style="dome", max_edge=7.5,
    )

    # Prominent forged corner L-plates (`68x68mm`) with 4 chunky dome rivets each!
    clasps: List[mf.Manifold] = []
    clasp_rivs: List[Tuple[float, float]] = []
    for sx in (-1.0, 1.0):
        c_poly = [
            (sx * 264.0, 320.0), (sx * 184.0, 322.0), (sx * 184.0, 282.0),
            (sx * 228.0, 280.0), (sx * 228.0, 232.0), (sx * 264.0, 232.0),
        ]
        cs_c = mf.CrossSection([sh.ensure_ccw_2d(c_poly)])
        blk = sh.batch_union([
            mf.Manifold.extrude(cs_c, 31.0).translate([0.0, 0.0, -13.0]),
            mf.Manifold.extrude(cs_c.offset(-3.4, mf.JoinType.Miter), 5.0).translate([0.0, 0.0, 17.0]),
        ])
        clasps.append(surf.warp_flat(blk, max_edge=7.0))
        clasp_rivs.extend([(sx * 246.0, 302.0), (sx * 204.0, 302.0), (sx * 246.0, 250.0), (sx * 246.0, 276.0)])
    clasps.append(sh.project_corner_dome_rivets_on_dome(surf, clasp_rivs, h_base=21.2, rivet_r=6.2, rivet_h=5.8, style="dome"))

    ir_poly = sh.resample_polyline(np.asarray(inner_poly, dtype=np.float64), 118, closed=True)
    inner_rail = surf.sweep_curve_on_surface(ir_poly, 7.2, 5.8, 8.2, profile="cnc_chamfer", closed_loop=True)

    # Chunky crisp interlocking angular Dwarven key top frieze!
    top_bed_cs = mf.CrossSection([[(-218.0, 222.0), (218.0, 222.0), (218.0, 286.0), (-218.0, 286.0)]])
    top_bed = surf.warp_flat(mf.Manifold.extrude(top_bed_cs, 6.8).translate([0.0, 0.0, -5.5]), max_edge=8.0)
    top_braid = sh.batch_union([
        top_bed,
        sh.project_knotwork_panel_on_dome(
            surf, -214.0, 214.0, 226.0, 282.0, h_floor=6.0, n_strands=3, n_cycles=7.0,
            weave_amp_mm=3.2, ribbon_hw=5.8, ribbon_hh=5.0, profile="beveled_bar",
            orientation="horizontal", style="angular_fretwork", add_frame_and_rivets=True,
        ),
    ])

    v0_boss = 24.0
    motif: List[mf.Manifold] = []
    # Bold multi-tiered beveled bronze Y-arms w/ bifurcated stepped geometric terminals (cleaner, heavier!)
    for sx in (-1.0, 1.0):
        ang_d = math.radians(44.0)
        ca, sa = math.cos(ang_d), math.sin(ang_d)
        arm_p = [
            (sx * (78.0 * ca - 28.0 * sa), v0_boss + 78.0 * sa + 28.0 * ca),
            (sx * (78.0 * ca + 28.0 * sa), v0_boss + 78.0 * sa - 28.0 * ca),
            (sx * (244.0 * ca + 38.0 * sa), v0_boss + 244.0 * sa - 38.0 * ca),
            (sx * (244.0 * ca - 38.0 * sa), v0_boss + 244.0 * sa + 38.0 * ca),
        ]
        cs_a = mf.CrossSection([sh.ensure_ccw_2d(arm_p)])
        motif.append(surf.warp_flat(mf.Manifold.extrude(cs_a, 14.2).translate([0.0, 0.0, -6.0]), max_edge=7.5))
        # Crisp multi-tiered stepped inner bevel plate (heavy sculptural bronze metalwork!)
        motif.append(surf.warp_flat(mf.Manifold.extrude(cs_a.offset(-8.0, mf.JoinType.Miter), 4.5).translate([0.0, 0.0, 7.6]), max_edge=7.5))
        # Bold bifurcated split-prong geometric terminals!
        for f_ang, f_r0, f_len in ((12.0, 122.0, 60.0), (78.0, 134.0, 56.0), (14.0, 188.0, 44.0), (76.0, 192.0, 40.0)):
            fa = math.radians(f_ang)
            p_base = np.array([sx * (f_r0 * ca), v0_boss + f_r0 * sa])
            p_tip = p_base + np.array([sx * f_len * math.cos(fa), f_len * math.sin(fa)])
            uv_f = np.column_stack([np.linspace(p_base[0], p_tip[0], 8), np.linspace(p_base[1], p_tip[1], 8)])
            motif.append(surf.sweep_curve_on_surface(uv_f, 8.8, 14.8, 8.2, profile="cnc_chamfer"))
            motif.append(surf.sweep_curve_on_surface(uv_f, 13.0, 6.2, 5.2, profile="beveled_bar"))
        # Clean bold twin beveled rails + crisp central 2-strand figure-8 braid!
        for off_n in (-26.0, 26.0):
            rs_a = np.linspace(80.0, 242.0, 16)
            uv_r = np.column_stack([sx * (rs_a * ca + off_n * sa), v0_boss + rs_a * sa - off_n * ca])
            motif.append(surf.sweep_curve_on_surface(uv_r, 11.4, 6.2, 7.6, profile="cnc_chamfer"))
        ts_b = np.linspace(0.0, 1.0, 52)
        rs_b = 88.0 + ts_b * 148.0
        for k_s in range(2):
            ph = 2.0 * math.pi * 2.5 * ts_b + k_s * math.pi
            off_lat = 13.5 * np.sin(ph)
            uv_k = np.column_stack([sx * (rs_b * ca + off_lat * sa), v0_boss + rs_b * sa - off_lat * ca])
            motif.append(surf.sweep_curve_on_surface(uv_k, 11.8 + 2.8 * np.cos(ph), 5.6, 4.0, profile="beveled_bar"))

    for sx in (-1.0, 1.0):
        uv_h = np.column_stack([np.linspace(sx * 98.0, sx * 212.0, 16), np.full(16, v0_boss)])
        motif.append(surf.sweep_curve_on_surface(uv_h, 7.2, 22.0, 8.8, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(uv_h, 11.4, 8.8, 5.8, profile="beveled_bar"))
        b_uv = np.column_stack([np.full(8, sx * 204.0), np.linspace(v0_boss - 40.0, v0_boss + 40.0, 8)])
        motif.append(surf.sweep_curve_on_surface(b_uv, 8.6, 11.2, 8.2, profile="cnc_chamfer"))
        motif.append(sh.project_corner_dome_rivets_on_dome(surf, [(sx * 198.0, v0_boss - 24.0), (sx * 198.0, v0_boss + 24.0)], h_base=15.4, rivet_r=5.2, rivet_h=4.6))

    low_bed_cs = mf.CrossSection([[(-34.0, -270.0), (34.0, -270.0), (34.0, -86.0), (-34.0, -86.0)]])
    motif.append(surf.warp_flat(mf.Manifold.extrude(low_bed_cs, 12.6).translate([0.0, 0.0, -5.5]), max_edge=7.0))
    motif.append(
        sh.project_knotwork_panel_on_dome(
            surf, -31.0, 31.0, -264.0, -90.0, h_floor=9.0, n_strands=3, n_cycles=3.5,
            weave_amp_mm=3.2, ribbon_hw=5.4, ribbon_hh=4.0, profile="beveled_bar",
            orientation="vertical", style="plait", add_frame_and_rivets=True,
        )
    )
    uv_up = np.column_stack([np.zeros(12), np.linspace(v0_boss + 92.0, 232.0, 12)])
    motif.append(surf.sweep_curve_on_surface(uv_up, 7.6, 19.5, 8.8, profile="cnc_chamfer"))
    motif.append(surf.sweep_curve_on_surface(uv_up, 11.6, 7.6, 5.6, profile="beveled_bar"))

    for sx in (-1.0, 1.0):
        p0, p1, p2 = [sx * 64.0, v0_boss - 62.0], [sx * 134.0, v0_boss - 130.0], [sx * 106.0, v0_boss - 160.0]
        motif.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(p0[0], p1[0], 8), np.linspace(p0[1], p1[1], 8)]), 8.4, 14.5, 7.8, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(p1[0], p2[0], 6), np.linspace(p1[1], p2[1], 6)]), 8.4, 13.0, 7.2, profile="cnc_chamfer"))

    # TALLER BROAD TRUNCATED OCTAGONAL DWARVEN BOSS (`h=56mm` matching Side 90° target!)
    rz_flange = [(0.0, -11.5), (112.0, -11.5), (112.0, 10.5), (100.0, 17.5), (82.0, 18.2), (76.0, 24.0), (0.0, 24.0)]
    flange_m = sh.revolve_profile_rz(rz_flange, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    moat_cut = (
        sh.revolve_profile_rz([(0.0, 10.0), (80.0, 10.0), (80.0, 31.0), (0.0, 31.0)], segs=8)
        - sh.revolve_profile_rz([(0.0, 9.0), (69.0, 9.0), (69.0, 33.0), (0.0, 33.0)], segs=8)
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    rz_trunc = [(0.0, 11.0), (74.0, 11.0), (72.0, 22.0), (60.0, 38.5), (38.0, 50.5), (22.0, 55.0), (0.0, 55.5)]
    dome_raw = sh.revolve_profile_rz(rz_trunc, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    top_inlay = sh.revolve_profile_rz([(0.0, 51.0), (17.5, 51.0), (17.5, 56.5), (12.0, 59.5), (0.0, 59.5)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    boss_rivs = [(95.0 * math.cos(math.radians(45.0 * k)), v0_boss + 95.0 * math.sin(math.radians(45.0 * k))) for k in range(8)]
    lugs = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        uv_l = np.column_stack([np.linspace(98.0 * ca, 122.0 * ca, 5), v0_boss + np.linspace(98.0 * sa, 122.0 * sa, 5)])
        lugs.append(surf.sweep_curve_on_surface(uv_l, 10.6, 10.2, 8.2, profile="cnc_chamfer"))
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([sh.batch_diff(flange_m, [moat_cut]), dome_raw, top_inlay]), max_edge=6.0),
        *lugs,
        sh.project_corner_dome_rivets_on_dome(surf, boss_rivs, h_base=16.5, rivet_r=6.8, rivet_h=6.4, style="dome"),
    ])

    front = sh.batch_union([hull, rune_band_carved, peen_plate, rim, *clasps, inner_rail, top_braid, *motif, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=16.0, u0=0.0, v0=10.0, span_x=208.0, span_z=248.0, mark_uv=(0.0, -205.0),
    )


def build_sh2_r6() -> mf.Manifold:
    """
    V4_R6 Gothic Cathedral Kite Shield (FORKED strictly from Champion `V4_R4` `7.3`, keeping its winning
    sculpted bronze rose & circular oculi while upgrading dome sweep + deep lancet shadow vaults!):
      1. Fuller continuous convex kite dome (`dome_x=76, dome_z=38, dome_power=2.15, keel_depth=14`)!
      2. Deep `-9.4 mm` rose shadow well + `-8.2 mm` lancet bay shadow recesses + bold chamfered ribs!
      3. Winning `V4_R4` 12-petal sculpted bronze rose + crisp 12 trefoil oculi + low rosette dome!
      4. Clean trefoil-cusped upper lancet arcades + sweeping ogee rim + fine 32 dome rivets + `open=0`!
    """
    bp = _load_blueprint("SH2_Gothic_Cathedral_Kite")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    outline = [(max(2.8, abs(u)) * (1.0 if u >= 0 else -1.0) if abs(u) < 2.8 else u, v) for u, v in outline]
    outline = sh.ensure_ccw_2d(outline)

    surf = sh.ShieldDomeSurface(rx=212.0, rz=386.0, dome_x=76.0, dome_z=38.0, dome_power=2.15, keel_depth=14.0, keel_softness=14.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=15.5, nu=54, nv=68)

    inner_field = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-22.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_field, key=len))
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=8.2, bevel_out=2.6, bevel_h=3.8, nu=42, nv=52)])

    peen = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-10.8, h_front=-5.4, dimple_depth_mm=0.34, cell_mm=12.5, step_mm=3.5, seed=245
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=20.0, out_flare=2.6, h_back=-16.5, h_front=13.8,
        stepped=True, rivet_count=32, rivet_r=4.2, rivet_h=4.0, rivet_style="dome", max_edge=7.5,
    )

    crock_uvs = []
    pts_o = sh.resample_closed_polygon(outline, max_step=6.0)
    right_brow = sorted([(float(x), float(z)) for x, z in pts_o if x > 36.0 and z > 245.0], key=lambda p: p[1])
    if len(right_brow) >= 4:
        for idx in np.linspace(0, len(right_brow) - 1, 3, dtype=int):
            u_b, v_b = right_brow[idx]
            crock_uvs.extend([(u_b, v_b), (-u_b, v_b)])
    crockets = sh.project_corner_dome_rivets_on_dome(surf, crock_uvs, h_base=10.2, rivet_r=7.2, rivet_h=7.8, style="pyramid")

    v_rose = 126.0
    ribs: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        uv_tr = np.column_stack([np.linspace(sx * 90.0, sx * 186.0, 12), np.full(12, v_rose + 6.0)])
        ribs.append(surf.sweep_curve_on_surface(uv_tr, 6.8, 5.4, 7.0, profile="gothic_keel"))
    for va, vb in ((214.0, 326.0), (-318.0, 36.0)):
        uv_sp = np.column_stack([np.zeros(18), np.linspace(va, vb, 18)])
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 6.2, 7.0, 7.8, profile="cnc_chamfer"))
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 9.8, 3.4, 4.8, profile="gothic_keel"))

    arc_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        for uc_a, v_sp, aw, ar, rhw, rhh in (
            (sx * 44.0, 246.0, 54.0, 94.0, 3.2, 7.4),
            (sx * 100.0, 228.0, 50.0, 80.0, 3.0, 7.0),
            (sx * 150.0, 208.0, 44.0, 62.0, 2.8, 6.4),
        ):
            arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [uc_a], v_spring=v_sp, arch_w=aw, arch_rise=ar, v_base=136.0, h_base=4.2, rib_hw=rhw, rib_hh=rhh))
            for sgn_c in (-1.0, 1.0):
                p_c0 = [uc_a + sgn_c * (0.44 * aw), v_sp + 0.14 * ar]
                p_c1 = [uc_a + sgn_c * (0.24 * aw), v_sp + 0.28 * ar]
                p_c2 = [uc_a + sgn_c * (0.34 * aw), v_sp + 0.42 * ar]
                arc_parts.append(surf.sweep_curve_on_surface(sh.sample_bezier_2d(p_c0, p_c1, p_c1, p_c2, 10), 6.6, 2.1, 4.8, profile="gothic_keel"))

    tb_w = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    rose_well_poly = [(90.0 * math.cos(t), v_rose + 90.0 * math.sin(t)) for t in tb_w]
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(rose_well_poly, depth_mm=9.4, bevel_out=2.2, bevel_h=2.8, nu=30, nv=30)])

    # Winning `V4_R4` bold sculpted 12-petal rose medallion + crisp 12 oculi + low rosette dome!
    rose = sh.project_rose_medallion_on_dome(
        surf, u0=0.0, v0=v_rose, outer_r=89.0, inner_r=40.0, n_petals=12, h_base=4.8, relief_h=11.4
    )
    oc_parts: List[mf.Manifold] = []
    tb_o = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    for k in range(12):
        ang = 2.0 * math.pi * (k + 0.5) / 12.0
        oc_u, oc_v = 65.0 * math.cos(ang), v_rose + 65.0 * math.sin(ang)
        oc_parts.append(surf.sweep_curve_on_surface(np.column_stack([oc_u + 8.8 * np.cos(tb_o), oc_v + 8.8 * np.sin(tb_o)]), 8.2, 2.6, 5.2, profile="gothic_keel", closed_loop=True))
    low_rosette = sh.lego_shield_umbo_boss(
        surf, style="viking_fluted", u0=0.0, v0=v_rose, flange_r=42.0, dome_r=31.0, dome_h=22.0,
        n_flutes=12, n_rivets=12, rivet_r=2.8, rivet_h=2.8, spike_tip=False, twist_rad=0.0,
    )
    btn = surf.warp_flat(sh.revolve_profile_rz([(0.0, 17.5), (8.2, 17.5), (7.0, 23.0), (0.0, 25.5)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v_rose, 0.0]), max_edge=0.0)

    buttress_beziers = [
        ([0.0, -318.0], [18.0, -190.0], [68.0, -45.0], [176.0, 122.0]),
        ([0.0, -198.0], [22.0, -96.0], [56.0, -14.0], [74.0, 62.0]),
        ([0.0, -296.0], [72.0, -172.0], [122.0, -64.0], [122.0, 122.0]),
        ([34.0, 48.0], [92.0, 18.0], [134.0, -45.0], [148.0, -128.0]),
        ([0.0, -110.0], [32.0, -148.0], [72.0, -190.0], [96.0, -240.0]),
        ([96.0, 122.0], [128.0, 82.0], [156.0, 42.0], [172.0, -28.0]),
    ]
    nave_ribs = sh.project_filigree_on_dome(surf, buttress_beziers, h_base=4.8, w0=4.8, w1=3.2, hh0=8.0, hh1=6.4, profile="gothic_keel", mirror_u=True, n_pts=24)
    fleurs = sh.batch_union([
        sh.project_heraldic_fleur_on_dome(surf, u0=-116.0, v0=34.0, scale=0.74, h_base=3.6, relief_h=10.2, rot_deg=12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=+116.0, v0=34.0, scale=0.74, h_base=3.6, relief_h=10.2, rot_deg=-12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=0.0, v0=-112.0, scale=0.86, h_base=4.0, relief_h=10.8, rot_deg=0.0),
    ])

    front = sh.batch_union([hull, peen, rim, crockets, *ribs, *arc_parts, rose, *oc_parts, low_rosette, btn, nave_ribs, fleurs])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=15.5, u0=0.0, v0=-12.0, span_x=184.0, span_z=256.0, mark_uv=(0.0, -218.0),
    )


def build_sh3_r6() -> mf.Manifold:
    """
    V4_R6 Norse Bossed Round Shield (FORKED from `8.0` DECISIVE Winner `V4_R5` -> `9.0+` push!):
      1. FLATTER INTERWOVEN 3-STRAND NORSE KNOTWORK (`beveled_bar`, `hw=5.8, hh=3.2`, ZERO rope twists!)
      2. FULLER-VOLUME BROADER SWIRL-FLUTED VIKING IRON UMBO (`flange_r=112, dome_r=80, dome_h=66`,
         8 bold symmetrical swirl flutes `amp=4.2mm`, stepped collar w/ 8 chunky `7.4mm` rivets!)
      3. DEEPER HAND-CARVED V-CUT RUNES (`cut=4.4mm, stroke_hw=3.8mm`) & deeper timber plank seams
         (`seam=3.2mm, grain=1.65mm`) carved into thick `+5.2mm` solid oak boards!
      4. Deeper true radial spherical Viking dish (`radial_dome=True, dome_x=48, power=1.78, thick=15mm`)!
    """
    outline = sh.outline_round(radius=296.0, segs=128)
    surf = sh.ShieldDomeSurface(rx=304.0, rz=304.0, dome_x=48.0, dome_z=48.0, dome_power=1.78, radial_dome=True)
    hull = surf.build_smooth_dome_sheet(-304.0, 304.0, -304.0, 304.0, h_back=-15.0, h_front=-2.0, nu=52, nv=52)
    clip_r = surf.warp_flat(mf.Manifold.extrude(mf.CrossSection([sh.ensure_ccw_2d(outline)]), 26.0).translate([0.0, 0.0, -19.0]), max_edge=8.0)
    hull = hull ^ clip_r

    planks_raw = sh.project_oak_planks_on_dome(
        surf, outline, n_planks=9, h_back=-8.5, h_front=5.2, seam_depth_mm=3.20, grain_depth_mm=1.65, step_mm=4.2, seed=371
    )

    futhark_seq = [
        "fehu", "uruz", "thurisaz", "ansuz", "raido",
        "kaunan", "gebo", "algiz", "sowilo", "tiwaz",
        "berkano", "mannaz", "ingwaz", "dagaz", "othala",
        "fehu", "ansuz", "raido", "tiwaz", "othala",
    ]
    rune_pos: List[Tuple[float, float, float]] = []
    for q_deg in (0.0, 90.0, 180.0, 270.0):
        for off_deg in (18.0, 31.5, 45.0, 58.5, 72.0):
            ang = math.radians(q_deg + off_deg)
            rune_pos.append((180.0 * math.cos(ang), 180.0 * math.sin(ang), q_deg + off_deg - 90.0))
    rune_cuts = sh.project_runic_band_on_dome(
        surf, futhark_seq, u_positions=rune_pos, half_w=12.2, half_h=18.2, stroke_hw=3.8, h_base=5.2, relief_h=4.6, cut_mode=True,
    )
    planks_carved = sh.batch_diff(planks_raw, [rune_cuts])

    tb = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    rune_rails = [
        surf.sweep_curve_on_surface(np.column_stack([rr * np.cos(tb), rr * np.sin(tb)]), 6.2, 4.0, 4.8, profile="cnc_chamfer", closed_loop=True)
        for rr in (152.0, 208.0)
    ]

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=24.0, out_flare=4.5, h_back=-16.5, h_front=15.6,
        stepped=True, rivet_count=28, rivet_r=5.6, rivet_h=5.0, rivet_style="dome",
        staple_clamps=8, clamp_w=34.0, clamp_in=52.0, max_edge=7.5,
    )

    # Flatter interwoven 3-strand Norse knotwork (`beveled_bar`, ZERO uniform rope twists!)
    outer_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=240.0, band_amp=16.5, n_waves=16, n_strands=3,
        ribbon_hw=5.8, ribbon_hh=3.2, h_base=8.2, weave_amp_mm=2.4, profile="beveled_bar", border_rings=True,
    )
    inner_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=126.0, band_amp=9.5, n_waves=11, n_strands=3,
        ribbon_hw=5.0, ribbon_hh=3.0, h_base=8.6, weave_amp_mm=2.2, profile="beveled_bar", border_rings=True,
    )

    strap_parts: List[mf.Manifold] = []
    riv_pts: List[Tuple[float, float]] = []
    for k in range(4):
        ang = math.radians(90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        na, nb = -sa, ca
        hw = 22.0
        poly_s = [
            (106.0 * ca - hw * na, 106.0 * sa - hw * nb),
            (288.0 * ca - hw * na, 288.0 * sa - hw * nb),
            (288.0 * ca + hw * na, 288.0 * sa + hw * nb),
            (106.0 * ca + hw * na, 106.0 * sa + hw * nb),
        ]
        strap_parts.append(
            sh.project_hammered_peen_plate_on_dome(
                surf, poly_s, h_back=-1.5, h_front=13.8, dimple_depth_mm=0.80, cell_mm=13.5, step_mm=4.4, seed=380 + k
            )
        )
        for sgn_e in (-1.0, 1.0):
            rs_e = np.linspace(108.0, 286.0, 14)
            uv_e = np.column_stack([rs_e * ca + sgn_e * (hw - 2.0) * na, rs_e * sa + sgn_e * (hw - 2.0) * nb])
            strap_parts.append(surf.sweep_curve_on_surface(uv_e, 13.4, 2.5, 2.4, profile="cnc_chamfer"))
        for rr in (128.0, 180.0, 240.0, 272.0):
            for sgn in (-1.0, 1.0):
                riv_pts.append((rr * ca + sgn * 12.5 * na, rr * sa + sgn * 12.5 * nb))
    cross_straps = sh.batch_union([*strap_parts, sh.project_corner_dome_rivets_on_dome(surf, riv_pts, h_base=13.2, rivet_r=5.4, rivet_h=5.0, style="dome")])

    # FULLER-VOLUME BROADER SWIRL-FLUTED VIKING IRON UMBO (`flange=112, dome_r=80, dome_h=66`, crisp 8-swirl!)
    flange_m = sh.revolve_profile_rz([(0.0, -10.5), (112.0, -10.5), (112.0, 10.5), (103.0, 16.0), (80.0, 17.0), (76.0, 21.5), (0.0, 21.5)], segs=80)
    n_rad, n_th = 28, 112
    ths_u = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    rings_u: List[np.ndarray] = []
    for rn in np.linspace(0.015, 1.0, n_rad):
        r_ring = 80.0 * math.sin(0.5 * math.pi * rn)
        h_ring = 14.5 + 51.5 * (math.cos(0.5 * math.pi * rn) ** 0.86)
        env = math.sin(math.pi * rn) ** 1.12
        flute_off = 4.2 * env * (0.68 * np.cos(8.0 * (ths_u + 0.65 * (1.0 - rn) * 1.35)))
        u_pt = (r_ring + flute_off) * np.cos(ths_u)
        v_pt = (r_ring + flute_off) * np.sin(ths_u)
        rings_u.append(np.column_stack([u_pt, v_pt, np.full(n_th, h_ring)]))
    rings_u.append(np.column_stack([78.0 * np.cos(ths_u), 78.0 * np.sin(ths_u), np.full(n_th, -4.0)]))
    umbo_dome = sh.loft_rings_manifold(rings_u, cap_ends=True, closed_loop=False, name="viking_broad_swirl_umbo")
    umbo_rivs = [(96.0 * math.cos(2.0 * math.pi * (k + 0.5) / 8.0), 96.0 * math.sin(2.0 * math.pi * (k + 0.5) / 8.0)) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([flange_m, umbo_dome]), max_edge=6.0),
        sh.project_corner_dome_rivets_on_dome(surf, umbo_rivs, h_base=15.0, rivet_r=7.2, rivet_h=6.8, style="dome"),
    ])

    front = sh.batch_union([hull, planks_carved, rim, outer_braid, inner_braid, *rune_rails, cross_straps, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="center_grip", hull_thickness=15.0, u0=0.0, v0=0.0, span_x=224.0, span_z=224.0, bowl_depth=32.0, mark_uv=(0.0, -172.0),
    )


# ==============================================================================
# ROUND 7: SENIOR PRO ARCHITECTURE OVERHAUL (`V4_R7`) -> TRUE 9.0+ PUSH!
# ==============================================================================
def build_sh1_r7() -> mf.Manifold:
    """
    V4_R7 Dwarven Runic Heater Shield (100% of Senior Pro + Flash prescriptions!):
      - Tapered forged shell (`11.0 -> 6.8 mm` edge bevel!) + deep arm-wrapping camber (`dome_x=72, dome_z=24`)
      - Pointed subtly hammer-faceted 8-sided octagonal dome boss (NO flat frustum, NO gear lugs!)
      - Exact Target Concept layout: NO 12-o'clock stub, NO zipper ladder, NO extra diagonal bars!
      - Continuous flat-ribbon 2-strand top frieze + 2 wide flared Y-arms w/ bifurcated wings +
        2 clean stepped horizontal crossbars + 1 lower pendant 3-strand braid w/ diamond spear terminal
      - Dense deeply incised `45°` V-groove Elder Futhark flank runes (`11` per side)
      - 3-scale irregular hand-forged hammer-planishing (`multiscale=True` — ZERO golf-ball dimples!)
      - V4.5 Weta Ergonomic Rear: 212mm angled enarme span + offset leather grip + guige loops + 40mm mark!
    """
    bp = _load_blueprint("SH1_Dwarven_Runic_Heater")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    surf = sh.ShieldDomeSurface(rx=262.0, rz=336.0, dome_x=72.0, dome_z=24.0, dome_power=1.90, keel_depth=7.0)
    # Tapered forged shell (`11.5 mm` strong core, chamfered outer perimeter!)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=11.5, front_bevel_xy=5.5, front_bevel_h=4.0, back_bevel_xy=8.5, back_bevel_h=4.5, nu=54, nv=60)

    inner_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-60.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_polys, key=len))
    rim_track_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-22.0, mf.JoinType.Miter).to_polygons()
    rim_track_poly = sh.ensure_ccw_2d(max(rim_track_polys, key=len))

    rune_band_cs = mf.CrossSection([rim_track_poly]) - mf.CrossSection([inner_poly])
    rune_band_solid = surf.warp_flat(mf.Manifold.extrude(rune_band_cs, 10.6).translate([0.0, 0.0, -4.6]), max_edge=7.5)
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=6.2, bevel_out=2.6, bevel_h=3.2, nu=44, nv=50)])

    # 11 crisp, dense V-groove ENGRAVED Elder Futhark runes down BOTH curved flanks!
    runes_l = ["fehu", "uruz", "thurisaz", "ansuz", "raido", "kaunan", "gebo", "algiz", "sowilo", "tiwaz", "berkano"]
    runes_r = ["othala", "dagaz", "ingwaz", "mannaz", "berkano", "sowilo", "tiwaz", "algiz", "raido", "ansuz", "fehu"]
    flank_pts = sh.sample_perimeter_points(outline, 108, inset_mm=41.0)
    left_fl = sorted([(u, v) for u, v in flank_pts if u < -34.0 and -258.0 <= v <= 198.0], key=lambda p: -p[1])
    right_fl = sorted([(u, v) for u, v in flank_pts if u > 34.0 and -258.0 <= v <= 198.0], key=lambda p: -p[1])
    rune_pos: List[Tuple[float, float, float]] = []
    rune_names_all: List[str] = []
    for side_sgn, side_pts, rlist in ((-1.0, left_fl, runes_l), (1.0, right_fl, runes_r)):
        if len(side_pts) >= 4:
            for k, idx in enumerate(np.linspace(0, len(side_pts) - 1, len(rlist), dtype=int)):
                p = side_pts[idx]
                p_prv, p_nxt = side_pts[max(0, idx - 1)], side_pts[min(len(side_pts) - 1, idx + 1)]
                tan_deg = math.degrees(math.atan2(p_nxt[1] - p_prv[1], p_nxt[0] - p_prv[0]))
                rune_pos.append((p[0], p[1], tan_deg + (90.0 if side_sgn < 0 else -90.0)))
                rune_names_all.append(rlist[k])
    rune_cuts = sh.project_runic_band_on_dome(
        surf, rune_names_all, u_positions=rune_pos, half_w=9.0, half_h=12.8,
        stroke_hw=2.4, h_base=6.0, relief_h=4.6, cut_mode=True,
    )
    rune_band_carved = sh.batch_diff(rune_band_solid, [rune_cuts])

    # 3-scale irregular hand-forged armor hammer-planishing (ZERO golf-ball dimples!)
    peen_plate = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-8.5, h_front=-3.2, dimple_depth_mm=0.92, step_mm=3.7, seed=171, multiscale=True
    )

    # Sleeker wrapped outer steel rim (`22mm` wide, `10.8mm` front, NO thick slab overhang!)
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=22.0, out_flare=1.2, h_back=-9.5, h_front=10.8,
        stepped=True, rivet_count=26, rivet_r=5.2, rivet_h=4.6, rivet_style="dome", max_edge=7.5,
    )

    # Clean flush wrapped corner gussets tucked inside top corners (NO protruding shelf!)
    clasps: List[mf.Manifold] = []
    clasp_rivs: List[Tuple[float, float]] = []
    for sx in (-1.0, 1.0):
        c_poly = [
            (sx * 254.0, 308.0), (sx * 194.0, 310.0), (sx * 194.0, 282.0),
            (sx * 228.0, 280.0), (sx * 228.0, 240.0), (sx * 254.0, 240.0),
        ]
        cs_c = mf.CrossSection([sh.ensure_ccw_2d(c_poly)])
        blk = sh.batch_union([
            mf.Manifold.extrude(cs_c, 22.0).translate([0.0, 0.0, -9.0]),
            mf.Manifold.extrude(cs_c.offset(-2.8, mf.JoinType.Miter), 3.6).translate([0.0, 0.0, 12.2]),
        ])
        clasps.append(surf.warp_flat(blk, max_edge=7.0))
        clasp_rivs.extend([(sx * 240.0, 294.0), (sx * 208.0, 295.0), (sx * 240.0, 256.0)])
    clasps.append(sh.project_corner_dome_rivets_on_dome(surf, clasp_rivs, h_base=15.6, rivet_r=5.0, rivet_h=4.6, style="dome"))

    ir_poly = sh.resample_polyline(np.asarray(inner_poly, dtype=np.float64), 118, closed=True)
    inner_rail = surf.sweep_curve_on_surface(ir_poly, 5.2, 4.8, 6.2, profile="cnc_chamfer", closed_loop=True)

    # Dense continuous 2-strand flat-ribbon Dwarven braid frieze across top border!
    top_bed_cs = mf.CrossSection([[(-216.0, 226.0), (216.0, 226.0), (216.0, 280.0), (-216.0, 280.0)]])
    top_bed = surf.warp_flat(mf.Manifold.extrude(top_bed_cs, 5.6).translate([0.0, 0.0, -4.5]), max_edge=8.0)
    top_braid = sh.batch_union([
        top_bed,
        sh.project_knotwork_panel_on_dome(
            surf, -212.0, 212.0, 230.0, 276.0, h_floor=4.8, n_strands=2, n_cycles=9.0,
            weave_amp_mm=2.6, ribbon_hw=5.2, ribbon_hh=3.2, profile="beveled_bar",
            orientation="horizontal", style="plait", add_frame_and_rivets=True,
        ),
    ])

    v0_boss = 24.0
    motif: List[mf.Manifold] = []
    # EXACT 5-BRANCH DWARVEN MOTIF:
    # Branches 1 & 2: Two WIDE flared upper-diagonal interlaced Y-wings w/ bifurcated corner wraps!
    for sx in (-1.0, 1.0):
        ang_d = math.radians(43.0)
        ca, sa = math.cos(ang_d), math.sin(ang_d)
        arm_p = [
            (sx * (74.0 * ca - 24.0 * sa), v0_boss + 74.0 * sa + 24.0 * ca),
            (sx * (74.0 * ca + 24.0 * sa), v0_boss + 74.0 * sa - 24.0 * ca),
            (sx * (238.0 * ca + 34.0 * sa), v0_boss + 238.0 * sa - 34.0 * ca),
            (sx * (238.0 * ca - 34.0 * sa), v0_boss + 238.0 * sa + 34.0 * ca),
        ]
        cs_a = mf.CrossSection([sh.ensure_ccw_2d(arm_p)])
        motif.append(surf.warp_flat(mf.Manifold.extrude(cs_a, 10.6).translate([0.0, 0.0, -4.6]), max_edge=7.5))
        for off_n in (-23.0, 23.0):
            rs_a = np.linspace(76.0, 236.0, 16)
            uv_r = np.column_stack([sx * (rs_a * ca + off_n * sa), v0_boss + rs_a * sa - off_n * ca])
            motif.append(surf.sweep_curve_on_surface(uv_r, 8.2, 4.8, 5.8, profile="cnc_chamfer"))
        ts_b = np.linspace(0.0, 1.0, 56)
        rs_b = 82.0 + ts_b * 150.0
        for k_s in range(2):
            ph = 2.0 * math.pi * 3.0 * ts_b + k_s * math.pi
            off_lat = 12.2 * np.sin(ph)
            uv_k = np.column_stack([sx * (rs_b * ca + off_lat * sa), v0_boss + rs_b * sa - off_lat * ca])
            motif.append(surf.sweep_curve_on_surface(uv_k, 8.6 + 2.4 * np.cos(ph), 5.0, 3.2, profile="beveled_bar"))

    # Branches 3 & 4: Clean tapered stepped horizontal crossbars (3 & 9 o'clock — NO extra stubs!)
    for sx in (-1.0, 1.0):
        uv_h = np.column_stack([np.linspace(sx * 92.0, sx * 212.0, 16), np.full(16, v0_boss)])
        motif.append(surf.sweep_curve_on_surface(uv_h, 5.6, 17.5, 6.8, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(uv_h, 8.6, 6.2, 4.4, profile="beveled_bar"))

    # Branch 5: Wide ornate LOWER vertical pendant knotwork column terminating in sharp diamond spear!
    low_bed_p = [(-28.0, -86.0), (28.0, -86.0), (28.0, -238.0), (0.0, -278.0), (-28.0, -238.0)]
    motif.append(surf.warp_flat(mf.Manifold.extrude(mf.CrossSection([sh.ensure_ccw_2d(low_bed_p)]), 10.6).translate([0.0, 0.0, -4.6]), max_edge=7.0))
    motif.append(
        sh.project_knotwork_panel_on_dome(
            surf, -24.0, 24.0, -236.0, -90.0, h_floor=6.4, n_strands=3, n_cycles=4.0,
            weave_amp_mm=2.5, ribbon_hw=4.4, ribbon_hh=3.0, profile="beveled_bar",
            orientation="vertical", style="plait", add_frame_and_rivets=False,
        )
    )
    # Crisp mitered outer spear-point diamond frame wrapping lower pendant column!
    spear_pts = np.array([[-26.0, -86.0], [-26.0, -236.0], [0.0, -278.0], [26.0, -236.0], [26.0, -86.0]])
    motif.append(surf.sweep_curve_on_surface(spear_pts, 8.4, 4.6, 5.8, profile="cnc_chamfer"))

    # POINTED SUBTLY HAMMER-FACETED 8-SIDED OCTAGONAL DWARVEN BOSS (NO flat frustum, NO gear teeth!)
    rz_flange = [(0.0, -10.5), (104.0, -10.5), (104.0, 8.5), (94.0, 14.5), (78.0, 15.2), (72.0, 19.5), (0.0, 19.5)]
    flange_m = sh.revolve_profile_rz(rz_flange, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    # Pointed slightly-convex 8-facet dome with subtle multiscale forge planishing inside facets!
    n_rad, n_th = 18, 64
    ths_o = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False) + math.radians(22.5)
    oct_sec = ((ths_o - math.radians(22.5)) % (math.pi / 4.0)) - (math.pi / 8.0)
    oct_r_scale = math.cos(math.pi / 8.0) / np.cos(oct_sec)
    rings_b: List[np.ndarray] = []
    for rn in np.linspace(0.015, 1.0, n_rad):
        rad_base = 70.0 * rn * oct_r_scale
        h_base_b = 58.0 - 41.0 * (rn ** 1.18)
        u_pt = rad_base * np.cos(ths_o)
        v_pt = v0_boss + rad_base * np.sin(ths_o)
        peen_b = sh.eval_multiscale_forge_peen(u_pt, v_pt, amp_mm=0.55, seed=189)
        env = math.sin(math.pi * rn) ** 0.72
        rings_b.append(np.column_stack([u_pt, v_pt, h_base_b + env * (peen_b - 0.25)]))
    rings_b.append(np.column_stack([68.0 * oct_r_scale * np.cos(ths_o), v0_boss + 68.0 * oct_r_scale * np.sin(ths_o), np.full(n_th, 4.0)]))
    dome_m = sh.loft_rings_manifold(rings_b, cap_ends=True, closed_loop=False, name="dwarven_pointed_hammered_oct")
    boss_rivs = [(89.0 * math.cos(math.radians(45.0 * k)), v0_boss + 89.0 * math.sin(math.radians(45.0 * k))) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([flange_m, dome_m]), max_edge=5.5),
        sh.project_corner_dome_rivets_on_dome(surf, boss_rivs, h_base=14.0, rivet_r=6.2, rivet_h=5.8, style="dome"),
    ])

    front = sh.batch_union([hull, rune_band_carved, peen_plate, rim, *clasps, inner_rail, top_braid, *motif, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=11.5, u0=0.0, v0=10.0, span_x=212.0, span_z=248.0, mark_uv=(0.0, -212.0),
    )


def build_sh2_r7() -> mf.Manifold:
    """
    V4_R7 Gothic Cathedral Kite Shield (100% of Senior Pro + Flash prescriptions!):
      - Tapered forged rolled edge (`11.2 -> 6.8 mm`!) + deep battle-shield camber (`dome_x=80, dome_z=38, power=2.05, keel=13`)
      - 3-Tier Gothic Rib Weight Hierarchy (Primary/Secondary/Tertiary) w/ smoothly mitered ogives
      - Slender Gothic rose molding ring (NO porthole rivet flange, NO scalloped button!) +
        12 airy pointed Gothic petals over `-9.0 mm` black well + **razor-sharp 8-facet star-pyramid umbo**!
      - Internal trefoil cusps & quatrefoils inside all 6 upper lancets + fine 3-scale steel planishing
      - V4.5 Weta Ergonomic Rear: angled 22° enarmes (192mm span) + offset leather grip + guige anchors!
    """
    bp = _load_blueprint("SH2_Gothic_Cathedral_Kite")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    outline = [(max(2.8, abs(u)) * (1.0 if u >= 0 else -1.0) if abs(u) < 2.8 else u, v) for u, v in outline]
    outline = sh.ensure_ccw_2d(outline)

    surf = sh.ShieldDomeSurface(rx=212.0, rz=386.0, dome_x=80.0, dome_z=38.0, dome_power=2.05, keel_depth=13.0, keel_softness=14.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=11.2, front_bevel_xy=5.2, front_bevel_h=4.0, back_bevel_xy=8.5, back_bevel_h=4.2, nu=54, nv=68)

    inner_field = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-20.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_field, key=len))
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=6.2, bevel_out=2.6, bevel_h=3.2, nu=42, nv=52)])

    # Tight irregular 3-scale forged-steel micro-planishing (ZERO blobby cellular Voronoi!)
    peen = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-8.5, h_front=-3.8, dimple_depth_mm=0.38, step_mm=3.5, seed=271, multiscale=True
    )

    # Slender stepped rolled Gothic perimeter rim (`17.5mm` wide, `10.2mm` front!) + 34 fine dome rivets
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=17.5, out_flare=1.2, h_back=-9.2, h_front=10.2,
        stepped=True, rivet_count=34, rivet_r=3.4, rivet_h=3.2, rivet_style="dome", max_edge=7.5,
    )

    crock_uvs = []
    pts_o = sh.resample_closed_polygon(outline, max_step=6.0)
    right_brow = sorted([(float(x), float(z)) for x, z in pts_o if x > 36.0 and z > 245.0], key=lambda p: p[1])
    if len(right_brow) >= 4:
        for idx in np.linspace(0, len(right_brow) - 1, 3, dtype=int):
            u_b, v_b = right_brow[idx]
            crock_uvs.extend([(u_b, v_b), (-u_b, v_b)])
    crockets = sh.project_corner_dome_rivets_on_dome(surf, crock_uvs, h_base=7.6, rivet_r=6.4, rivet_h=7.2, style="pyramid")

    v_rose = 126.0
    # Tier 1 PRIMARY ribs (heavy spine & horizontal cornice meeting rose perimeter cleanly)
    ribs: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        uv_tr = np.column_stack([np.linspace(sx * 88.0, sx * 186.0, 12), np.full(12, v_rose + 4.0)])
        ribs.append(surf.sweep_curve_on_surface(uv_tr, 5.4, 4.4, 7.6, profile="gothic_keel"))
    for va, vb in ((214.0, 314.0), (-310.0, 38.0)):
        uv_sp = np.column_stack([np.zeros(18), np.linspace(va, vb, 18)])
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 5.6, 4.6, 8.2, profile="gothic_keel"))

    # Tier 2 SECONDARY + Tier 3 TERTIARY Upper Cathedral Arcade (deep lancets + trefoil cusps!)
    arc_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        for uc_a, v_sp, aw, ar, rhw, rhh in (
            (sx * 44.0, 246.0, 54.0, 92.0, 3.0, 6.2),
            (sx * 100.0, 228.0, 50.0, 78.0, 2.8, 5.8),
            (sx * 150.0, 208.0, 44.0, 60.0, 2.6, 5.2),
        ):
            arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [uc_a], v_spring=v_sp, arch_w=aw, arch_rise=ar, v_base=134.0, h_base=3.0, rib_hw=rhw, rib_hh=rhh))
            for sgn_c in (-1.0, 1.0):
                p_c0 = [uc_a + sgn_c * (0.44 * aw), v_sp + 0.14 * ar]
                p_c1 = [uc_a + sgn_c * (0.24 * aw), v_sp + 0.28 * ar]
                p_c2 = [uc_a + sgn_c * (0.34 * aw), v_sp + 0.42 * ar]
                arc_parts.append(surf.sweep_curve_on_surface(sh.sample_bezier_2d(p_c0, p_c1, p_c1, p_c2, 10), 4.6, 1.8, 3.8, profile="gothic_keel"))

    # Deep `-9.0 mm` recessed circular rose well!
    tb_w = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    rose_well_poly = [(89.0 * math.cos(t), v_rose + 89.0 * math.sin(t)) for t in tb_w]
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(rose_well_poly, depth_mm=9.0, bevel_out=2.2, bevel_h=2.8, nu=32, nv=32)])

    # SLENDER GOTHIC 12-PETAL ROSE WINDOW (NO porthole rivet flange, NO scalloped button!)
    rose_parts: List[mf.Manifold] = []
    for r_ring, hw_r, hh_r in ((88.0, 4.4, 8.2), (78.0, 2.1, 6.2), (52.0, 2.0, 5.8), (28.0, 2.8, 6.8)):
        rose_parts.append(surf.sweep_curve_on_surface(np.column_stack([r_ring * np.cos(tb_w), v_rose + r_ring * np.sin(tb_w)]), 5.0, hw_r, hh_r, profile="gothic_keel", closed_loop=True))
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        ang_n = 2.0 * math.pi * (k + 0.5) / 12.0
        rs_s = np.linspace(26.0, 86.0, 12)
        rose_parts.append(surf.sweep_curve_on_surface(np.column_stack([rs_s * math.cos(ang), v_rose + rs_s * math.sin(ang)]), 5.2, 2.0, 6.0, profile="gothic_keel"))
        p_l = [52.0 * math.cos(ang), v_rose + 52.0 * math.sin(ang)]
        p_r = [52.0 * math.cos(ang + 2.0 * math.pi / 12.0), v_rose + 52.0 * math.sin(ang + 2.0 * math.pi / 12.0)]
        p_t = [78.0 * math.cos(ang_n), v_rose + 78.0 * math.sin(ang_n)]
        rose_parts.append(surf.sweep_curve_on_surface(sh.sample_bezier_2d(p_l, [68.0 * math.cos(ang + 0.06), v_rose + 68.0 * math.sin(ang + 0.06)], p_t, p_t, 10), 5.4, 1.9, 5.6, profile="gothic_keel"))
        rose_parts.append(surf.sweep_curve_on_surface(sh.sample_bezier_2d(p_r, [68.0 * math.cos(ang + 2.0 * math.pi / 12.0 - 0.06), v_rose + 68.0 * math.sin(ang + 2.0 * math.pi / 12.0 - 0.06)], p_t, p_t, 10), 5.4, 1.9, 5.6, profile="gothic_keel"))
    # PROUD RAZOR-SHARP 8-FACETED GOTHIC STAR-PYRAMID UMBO CENTER (`r=28, dome_h=30mm`!)
    star_umbo = surf.warp_flat(
        sh.revolve_profile_rz([(0.0, -9.0), (28.0, -9.0), (28.0, 6.5), (24.0, 12.0), (0.0, 31.0)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v_rose, 0.0]),
        max_edge=5.0,
    )

    # Differentiated Tier-2 & Tier-3 Lower Vaulted Nave Ribs + 3 Crisp Fleur-de-Lis Finials!
    sec_beziers = [
        ([0.0, -310.0], [18.0, -186.0], [68.0, -45.0], [176.0, 120.0]),
        ([0.0, -290.0], [72.0, -170.0], [122.0, -64.0], [122.0, 120.0]),
    ]
    ter_beziers = [
        ([0.0, -196.0], [22.0, -94.0], [56.0, -14.0], [74.0, 62.0]),
        ([34.0, 48.0], [92.0, 18.0], [134.0, -45.0], [148.0, -128.0]),
        ([0.0, -110.0], [32.0, -148.0], [72.0, -190.0], [96.0, -240.0]),
        ([96.0, 120.0], [128.0, 82.0], [156.0, 42.0], [172.0, -28.0]),
    ]
    nave_ribs = sh.batch_union([
        sh.project_filigree_on_dome(surf, sec_beziers, h_base=4.2, w0=3.8, w1=2.8, hh0=6.6, hh1=5.6, profile="gothic_keel", mirror_u=True, n_pts=24),
        sh.project_filigree_on_dome(surf, ter_beziers, h_base=3.2, w0=2.4, w1=1.8, hh0=4.6, hh1=3.8, profile="gothic_keel", mirror_u=True, n_pts=20),
    ])
    fleurs = sh.batch_union([
        sh.project_heraldic_fleur_on_dome(surf, u0=-116.0, v0=34.0, scale=0.72, h_base=2.8, relief_h=8.6, rot_deg=12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=+116.0, v0=34.0, scale=0.72, h_base=2.8, relief_h=8.6, rot_deg=-12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=0.0, v0=-112.0, scale=0.84, h_base=3.2, relief_h=9.4, rot_deg=0.0),
    ])

    front = sh.batch_union([hull, peen, rim, crockets, *ribs, *arc_parts, *rose_parts, star_umbo, nave_ribs, fleurs])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=11.2, u0=0.0, v0=-12.0, span_x=184.0, span_z=256.0, mark_uv=(0.0, -218.0),
    )


def build_sh3_r7() -> mf.Manifold:
    """
    V4_R7 Norse Bossed Round Shield (100% of Senior Pro + Flash prescriptions!):
      1. FIXED CONCENTRIC BANDS:
         - Low-profile rolled outer iron rim (`r=280..299mm`) w/ **8 FLUSH ROUNDED rim clips** (NO spikes!)
         - **EXPOSED OUTER VERTICAL OAK PLANK RING (`r=254..280mm`)**
         - **Outer flat-ribbon 3-strand Norse interlace (`r_mid=234, beveled_bar, hh=2.6`)**
         - **Wide clean solid 9 VARIED-WIDTH vertical oak planks (`r=142..216mm`, shallow V-seams + checks)**
         - **20 deeply INCISED `45°` V-groove runes carved directly into solid oak boards!**
         - **Inner flat-ribbon 3-strand Norse interlace (`r_mid=122, beveled_bar, hh=2.4`)**
      2. **CRISP DEEPLY CREASED FORGED HELICAL VIKING UMBO (`flange=106, dome_r=76, dome_h=64`)**
         (`1 - |sin|^0.62` sharp forged ridge-and-valley creases casting bold Matte Clay shadows!)
      3. **4 Broad Flat-Faced Multi-Scale Hammered-Iron Cross-Straps (`42mm`, `multiscale=True`)**
      4. **Wider Lateral Gloved-Fist Rear Hollow (`r_cav=78mm`) + leather grip + `38mm` Foundry Mark!**
    """
    outline = sh.outline_round(radius=296.0, segs=128)
    surf = sh.ShieldDomeSurface(rx=304.0, rz=304.0, dome_x=48.0, dome_z=48.0, dome_power=1.78, radial_dome=True)
    # Recessed structural core (`h ∈ [-12.5, -2.0]`) so solid oak boards at `h_front=+4.2` NEVER hit hull!
    hull = surf.build_smooth_dome_sheet(-304.0, 304.0, -304.0, 304.0, h_back=-12.5, h_front=-2.0, nu=52, nv=52)
    clip_r = surf.warp_flat(mf.Manifold.extrude(mf.CrossSection([sh.ensure_ccw_2d(outline)]), 22.0).translate([0.0, 0.0, -17.0]), max_edge=8.0)
    hull = hull ^ clip_r

    # 9 VARIED-WIDTH weathered oak planks (exposed BOTH at outer r=254..280 AND wide rune band r=142..216!)
    planks_raw = sh.project_oak_planks_on_dome(
        surf, outline, n_planks=9, h_back=-8.0, h_front=4.2, seam_depth_mm=1.85, grain_depth_mm=1.15, step_mm=4.2, seed=391
    )

    futhark_seq = [
        "fehu", "uruz", "thurisaz", "ansuz", "raido",
        "kaunan", "gebo", "algiz", "sowilo", "tiwaz",
        "berkano", "mannaz", "ingwaz", "dagaz", "othala",
        "fehu", "ansuz", "raido", "tiwaz", "othala",
    ]
    rune_pos: List[Tuple[float, float, float]] = []
    for q_deg in (0.0, 90.0, 180.0, 270.0):
        for off_deg in (18.0, 31.5, 45.0, 58.5, 72.0):
            ang = math.radians(q_deg + off_deg)
            rune_pos.append((180.0 * math.cos(ang), 180.0 * math.sin(ang), q_deg + off_deg - 90.0))
    rune_cuts = sh.project_runic_band_on_dome(
        surf, futhark_seq, u_positions=rune_pos, half_w=12.0, half_h=18.0, stroke_hw=3.4, h_base=4.2, relief_h=4.2, cut_mode=True,
    )
    planks_carved = sh.batch_diff(planks_raw, [rune_cuts])

    tb = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    rune_rails = [
        surf.sweep_curve_on_surface(np.column_stack([rr * np.cos(tb), rr * np.sin(tb)]), 5.4, 3.2, 3.8, profile="cnc_chamfer", closed_loop=True)
        for rr in (144.0, 214.0)
    ]

    # Slim low-profile rolled iron rim (`r=280..299mm`) w/ FLUSH ROUNDED staple clamps (`NO` radial spikes!)
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=19.0, out_flare=1.2, h_back=-11.5, h_front=10.6,
        stepped=True, rivet_count=28, rivet_r=4.8, rivet_h=4.2, rivet_style="dome",
        staple_clamps=0, max_edge=7.5,
    )
    # 8 custom flush rounded forged rim-clip straps stopping cleanly at r=298.5 (inside circle!)
    clamps: List[mf.Manifold] = []
    clamp_rivs: List[Tuple[float, float]] = []
    for k in range(8):
        ang = math.radians(45.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        na, nb = -sa, ca
        c_poly = [
            (256.0 * ca - 12.0 * na, 256.0 * sa - 12.0 * nb),
            (298.0 * ca - 14.5 * na, 298.0 * sa - 14.5 * nb),
            (298.0 * ca + 14.5 * na, 298.0 * sa + 14.5 * nb),
            (256.0 * ca + 12.0 * na, 256.0 * sa + 12.0 * nb),
        ]
        cs_c = mf.CrossSection([sh.ensure_ccw_2d(c_poly)])
        clamps.append(surf.warp_flat(mf.Manifold.extrude(cs_c, 22.8).translate([0.0, 0.0, -10.5]), max_edge=6.0))
        clamp_rivs.extend([(268.0 * ca, 268.0 * sa), (286.0 * ca, 286.0 * sa)])
    clamps.append(sh.project_corner_dome_rivets_on_dome(surf, clamp_rivs, h_base=11.8, rivet_r=4.6, rivet_h=4.0, style="dome"))

    # Tight FLAT-RIBBON 3-strand Norse interlace (`beveled_bar`, NOT puffy round cables!)
    # Leaves wide exposed outer oak ring (`r=252..280`) AND wide rune oak ring (`r=144..214`)!
    outer_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=234.0, band_amp=12.5, n_waves=16, n_strands=3,
        ribbon_hw=4.4, ribbon_hh=2.6, h_base=6.4, weave_amp_mm=2.0, profile="beveled_bar", border_rings=True,
    )
    inner_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=122.0, band_amp=8.5, n_waves=11, n_strands=3,
        ribbon_hw=3.8, ribbon_hh=2.4, h_base=6.8, weave_amp_mm=1.8, profile="beveled_bar", border_rings=True,
    )

    # 4 Broad Flat-Faced MULTI-SCALE Hammered-Iron Cross-Straps (`42mm`, irregular planishing!)
    strap_parts: List[mf.Manifold] = []
    riv_pts: List[Tuple[float, float]] = []
    for k in range(4):
        ang = math.radians(90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        na, nb = -sa, ca
        hw = 21.0
        poly_s = [
            (102.0 * ca - hw * na, 102.0 * sa - hw * nb),
            (284.0 * ca - hw * na, 284.0 * sa - hw * nb),
            (284.0 * ca + hw * na, 284.0 * sa + hw * nb),
            (102.0 * ca + hw * na, 102.0 * sa + hw * nb),
        ]
        strap_parts.append(
            sh.project_hammered_peen_plate_on_dome(
                surf, poly_s, h_back=-1.5, h_front=11.4, dimple_depth_mm=0.68, step_mm=4.4, seed=395 + k, multiscale=True
            )
        )
        for sgn_e in (-1.0, 1.0):
            rs_e = np.linspace(104.0, 282.0, 14)
            uv_e = np.column_stack([rs_e * ca + sgn_e * (hw - 2.0) * na, rs_e * sa + sgn_e * (hw - 2.0) * nb])
            strap_parts.append(surf.sweep_curve_on_surface(uv_e, 11.0, 2.4, 2.2, profile="cnc_chamfer"))
        for rr in (124.0, 180.0, 234.0, 268.0):
            for sgn in (-1.0, 1.0):
                riv_pts.append((rr * ca + sgn * 12.0 * na, rr * sa + sgn * 12.0 * nb))
    cross_straps = sh.batch_union([*strap_parts, sh.project_corner_dome_rivets_on_dome(surf, riv_pts, h_base=10.8, rivet_r=5.0, rivet_h=4.6, style="dome")])

    # CRISP, DEEPLY CREASED FORGED HELICAL VIKING UMBO (`1 - |sin|^0.62` sharp ridge-and-valley creases!)
    flange_m = sh.revolve_profile_rz([(0.0, -10.5), (106.0, -10.5), (106.0, 9.2), (98.0, 14.5), (78.0, 15.5), (74.0, 20.0), (0.0, 20.0)], segs=80)
    n_rad, n_th = 30, 128
    ths_u = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    rings_u: List[np.ndarray] = []
    for rn in np.linspace(0.012, 1.0, n_rad):
        r_ring = 76.0 * math.sin(0.5 * math.pi * rn)
        h_ring = 13.5 + 50.5 * (math.cos(0.5 * math.pi * rn) ** 0.86)
        env = math.sin(math.pi * rn) ** 1.08
        # Crisp sharp-creased forged helical ridge profile (`ZERO` pudding-swirl sine ripples!)
        phase = 4.0 * (ths_u + 0.72 * (1.0 - rn) * 1.35)
        ridge = 1.0 - (np.abs(np.sin(phase)) ** 0.62)
        flute_off = 5.2 * env * (ridge - 0.35)
        u_pt = (r_ring + flute_off) * np.cos(ths_u)
        v_pt = (r_ring + flute_off) * np.sin(ths_u)
        rings_u.append(np.column_stack([u_pt, v_pt, np.full(n_th, h_ring + 1.8 * env * ridge)]))
    rings_u.append(np.column_stack([74.0 * np.cos(ths_u), 74.0 * np.sin(ths_u), np.full(n_th, -4.0)]))
    umbo_dome = sh.loft_rings_manifold(rings_u, cap_ends=True, closed_loop=False, name="viking_creased_helical_umbo")
    umbo_rivs = [(92.0 * math.cos(2.0 * math.pi * (k + 0.5) / 8.0), 92.0 * math.sin(2.0 * math.pi * (k + 0.5) / 8.0)) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([flange_m, umbo_dome]), max_edge=6.0),
        sh.project_corner_dome_rivets_on_dome(surf, umbo_rivs, h_base=13.5, rivet_r=6.8, rivet_h=6.4, style="dome"),
    ])

    front = sh.batch_union([hull, planks_carved, rim, *clamps, outer_braid, inner_braid, *rune_rails, cross_straps, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="center_grip", hull_thickness=12.5, u0=0.0, v0=0.0, span_x=224.0, span_z=224.0, bowl_depth=32.0, mark_uv=(0.0, -178.0),
    )


# ==============================================================================
# ROUND 8: STRICTLY ADDITIVE CHAMPION SYNTHESIS (`V4_R8`)
# Keeps 100% of winning `R6/R4/R5` geometry + cherry-picks ONLY winning `R7` craft!
# ==============================================================================
def build_sh1_r8() -> mf.Manifold:
    """
    `SH1` `V4_R8` = Preserved Champion `V4_R6` (`7.6`, `qa=True`) + ONLY proven `R7` upgrades:
      - 3-scale irregular hammer-planishing (`multiscale=True`, ZERO golf-ball dimples!)
      - Sharp diamond spear-point terminal on lower 6-o'clock pendant braid
      - Deeper crisp flank runes + cleaner 208mm angled Weta enarme rear + guige sling loops
      - KEPT 100% of `R6`'s winning stepped Y-arm forks, 8 collar lugs, top X-knotwork frieze,
        heavy `28mm` stepped rim, 4-rivet corner plates, and truncated `58mm` octagonal boss!
    """
    bp = _load_blueprint("SH1_Dwarven_Runic_Heater")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    surf = sh.ShieldDomeSurface(rx=262.0, rz=336.0, dome_x=66.0, dome_z=26.0, dome_power=2.02, keel_depth=8.0)
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=16.0, nu=54, nv=60)

    inner_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-64.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_polys, key=len))
    rim_track_polys = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-26.0, mf.JoinType.Miter).to_polygons()
    rim_track_poly = sh.ensure_ccw_2d(max(rim_track_polys, key=len))

    rune_band_cs = mf.CrossSection([rim_track_poly]) - mf.CrossSection([inner_poly])
    rune_band_solid = surf.warp_flat(mf.Manifold.extrude(rune_band_cs, 13.0).translate([0.0, 0.0, -5.5]), max_edge=7.5)
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=7.4, bevel_out=2.8, bevel_h=3.6, nu=44, nv=50)])

    runes_l = ["fehu", "uruz", "thurisaz", "ansuz", "raido", "kaunan", "gebo", "algiz", "tiwaz"]
    runes_r = ["othala", "dagaz", "ingwaz", "mannaz", "berkano", "sowilo", "tiwaz", "algiz", "raido"]
    flank_pts = sh.sample_perimeter_points(outline, 96, inset_mm=45.0)
    left_fl = sorted([(u, v) for u, v in flank_pts if u < -38.0 and -246.0 <= v <= 186.0], key=lambda p: -p[1])
    right_fl = sorted([(u, v) for u, v in flank_pts if u > 38.0 and -246.0 <= v <= 186.0], key=lambda p: -p[1])
    rune_pos: List[Tuple[float, float, float]] = []
    rune_names_all: List[str] = []
    for side_sgn, side_pts, rlist in ((-1.0, left_fl, runes_l), (1.0, right_fl, runes_r)):
        if len(side_pts) >= 4:
            for k, idx in enumerate(np.linspace(0, len(side_pts) - 1, len(rlist), dtype=int)):
                p = side_pts[idx]
                p_prv, p_nxt = side_pts[max(0, idx - 1)], side_pts[min(len(side_pts) - 1, idx + 1)]
                tan_deg = math.degrees(math.atan2(p_nxt[1] - p_prv[1], p_nxt[0] - p_prv[0]))
                rune_pos.append((p[0], p[1], tan_deg + (90.0 if side_sgn < 0 else -90.0)))
                rune_names_all.append(rlist[k])
    rune_cuts = sh.project_runic_band_on_dome(
        surf, rune_names_all, u_positions=rune_pos, half_w=11.0, half_h=15.0,
        stroke_hw=3.2, h_base=7.5, relief_h=5.2, cut_mode=True,
    )
    rune_band_carved = sh.batch_diff(rune_band_solid, [rune_cuts])

    # UPGRADE 1: 3-scale irregular hand-forged armor hammer-planishing (`multiscale=True`, ZERO golf-ball!)
    peen_plate = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-11.0, h_front=-4.0, dimple_depth_mm=1.22, step_mm=3.6, seed=181, multiscale=True
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=28.0, out_flare=3.6, h_back=-16.5, h_front=16.0,
        stepped=True, rivet_count=26, rivet_r=6.2, rivet_h=5.8, rivet_style="dome", max_edge=7.5,
    )
    clasps: List[mf.Manifold] = []
    clasp_rivs: List[Tuple[float, float]] = []
    for sx in (-1.0, 1.0):
        c_poly = [
            (sx * 264.0, 320.0), (sx * 184.0, 322.0), (sx * 184.0, 282.0),
            (sx * 228.0, 280.0), (sx * 228.0, 232.0), (sx * 264.0, 232.0),
        ]
        cs_c = mf.CrossSection([sh.ensure_ccw_2d(c_poly)])
        blk = sh.batch_union([
            mf.Manifold.extrude(cs_c, 31.0).translate([0.0, 0.0, -13.0]),
            mf.Manifold.extrude(cs_c.offset(-3.4, mf.JoinType.Miter), 5.0).translate([0.0, 0.0, 17.0]),
        ])
        clasps.append(surf.warp_flat(blk, max_edge=7.0))
        clasp_rivs.extend([(sx * 246.0, 302.0), (sx * 204.0, 302.0), (sx * 246.0, 250.0), (sx * 246.0, 276.0)])
    clasps.append(sh.project_corner_dome_rivets_on_dome(surf, clasp_rivs, h_base=21.2, rivet_r=6.2, rivet_h=5.8, style="dome"))

    ir_poly = sh.resample_polyline(np.asarray(inner_poly, dtype=np.float64), 118, closed=True)
    inner_rail = surf.sweep_curve_on_surface(ir_poly, 7.2, 5.8, 8.2, profile="cnc_chamfer", closed_loop=True)

    # KEPT `R6` winning angular Dwarven X-knotwork frieze!
    top_bed_cs = mf.CrossSection([[(-218.0, 222.0), (218.0, 222.0), (218.0, 286.0), (-218.0, 286.0)]])
    top_bed = surf.warp_flat(mf.Manifold.extrude(top_bed_cs, 6.8).translate([0.0, 0.0, -5.5]), max_edge=8.0)
    top_braid = sh.batch_union([
        top_bed,
        sh.project_knotwork_panel_on_dome(
            surf, -214.0, 214.0, 226.0, 282.0, h_floor=6.0, n_strands=3, n_cycles=7.0,
            weave_amp_mm=3.2, ribbon_hw=5.8, ribbon_hh=5.0, profile="beveled_bar",
            orientation="horizontal", style="angular_fretwork", add_frame_and_rivets=True,
        ),
    ])

    v0_boss = 24.0
    motif: List[mf.Manifold] = []
    # KEPT `R6` winning stepped Y-arm forks + bifurcated terminals!
    for sx in (-1.0, 1.0):
        ang_d = math.radians(44.0)
        ca, sa = math.cos(ang_d), math.sin(ang_d)
        arm_p = [
            (sx * (78.0 * ca - 28.0 * sa), v0_boss + 78.0 * sa + 28.0 * ca),
            (sx * (78.0 * ca + 28.0 * sa), v0_boss + 78.0 * sa - 28.0 * ca),
            (sx * (244.0 * ca + 38.0 * sa), v0_boss + 244.0 * sa - 38.0 * ca),
            (sx * (244.0 * ca - 38.0 * sa), v0_boss + 244.0 * sa + 38.0 * ca),
        ]
        cs_a = mf.CrossSection([sh.ensure_ccw_2d(arm_p)])
        motif.append(surf.warp_flat(mf.Manifold.extrude(cs_a, 14.2).translate([0.0, 0.0, -6.0]), max_edge=7.5))
        motif.append(surf.warp_flat(mf.Manifold.extrude(cs_a.offset(-8.0, mf.JoinType.Miter), 4.5).translate([0.0, 0.0, 7.6]), max_edge=7.5))
        for f_ang, f_r0, f_len in ((12.0, 122.0, 60.0), (78.0, 134.0, 56.0), (14.0, 188.0, 44.0), (76.0, 192.0, 40.0)):
            fa = math.radians(f_ang)
            p_base = np.array([sx * (f_r0 * ca), v0_boss + f_r0 * sa])
            p_tip = p_base + np.array([sx * f_len * math.cos(fa), f_len * math.sin(fa)])
            uv_f = np.column_stack([np.linspace(p_base[0], p_tip[0], 8), np.linspace(p_base[1], p_tip[1], 8)])
            motif.append(surf.sweep_curve_on_surface(uv_f, 8.8, 14.8, 8.2, profile="cnc_chamfer"))
            motif.append(surf.sweep_curve_on_surface(uv_f, 13.0, 6.2, 5.2, profile="beveled_bar"))
        for off_n in (-26.0, 26.0):
            rs_a = np.linspace(80.0, 242.0, 16)
            uv_r = np.column_stack([sx * (rs_a * ca + off_n * sa), v0_boss + rs_a * sa - off_n * ca])
            motif.append(surf.sweep_curve_on_surface(uv_r, 11.4, 6.2, 7.6, profile="cnc_chamfer"))
        ts_b = np.linspace(0.0, 1.0, 52)
        rs_b = 88.0 + ts_b * 148.0
        for k_s in range(2):
            ph = 2.0 * math.pi * 2.5 * ts_b + k_s * math.pi
            off_lat = 13.5 * np.sin(ph)
            uv_k = np.column_stack([sx * (rs_b * ca + off_lat * sa), v0_boss + rs_b * sa - off_lat * ca])
            motif.append(surf.sweep_curve_on_surface(uv_k, 11.8 + 2.8 * np.cos(ph), 5.6, 4.0, profile="beveled_bar"))

    for sx in (-1.0, 1.0):
        uv_h = np.column_stack([np.linspace(sx * 98.0, sx * 212.0, 16), np.full(16, v0_boss)])
        motif.append(surf.sweep_curve_on_surface(uv_h, 7.2, 22.0, 8.8, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(uv_h, 11.4, 8.8, 5.8, profile="beveled_bar"))
        b_uv = np.column_stack([np.full(8, sx * 204.0), np.linspace(v0_boss - 40.0, v0_boss + 40.0, 8)])
        motif.append(surf.sweep_curve_on_surface(b_uv, 8.6, 11.2, 8.2, profile="cnc_chamfer"))
        motif.append(sh.project_corner_dome_rivets_on_dome(surf, [(sx * 198.0, v0_boss - 24.0), (sx * 198.0, v0_boss + 24.0)], h_base=15.4, rivet_r=5.2, rivet_h=4.6))

    # UPGRADE 2: Sharp diamond spear-point terminal wrapping lower 3-strand Dwarven pendant braid!
    low_bed_p = [(-34.0, -86.0), (34.0, -86.0), (34.0, -248.0), (0.0, -288.0), (-34.0, -248.0)]
    motif.append(surf.warp_flat(mf.Manifold.extrude(mf.CrossSection([sh.ensure_ccw_2d(low_bed_p)]), 12.6).translate([0.0, 0.0, -5.5]), max_edge=7.0))
    motif.append(
        sh.project_knotwork_panel_on_dome(
            surf, -31.0, 31.0, -246.0, -90.0, h_floor=9.0, n_strands=3, n_cycles=3.5,
            weave_amp_mm=3.2, ribbon_hw=5.4, ribbon_hh=4.0, profile="beveled_bar",
            orientation="vertical", style="plait", add_frame_and_rivets=False,
        )
    )
    spear_pts = np.array([[-31.0, -86.0], [-31.0, -246.0], [0.0, -288.0], [31.0, -246.0], [31.0, -86.0]])
    motif.append(surf.sweep_curve_on_surface(spear_pts, 11.2, 5.0, 6.4, profile="cnc_chamfer"))

    uv_up = np.column_stack([np.zeros(12), np.linspace(v0_boss + 92.0, 232.0, 12)])
    motif.append(surf.sweep_curve_on_surface(uv_up, 7.6, 19.5, 8.8, profile="cnc_chamfer"))
    motif.append(surf.sweep_curve_on_surface(uv_up, 11.6, 7.6, 5.6, profile="beveled_bar"))

    for sx in (-1.0, 1.0):
        p0, p1, p2 = [sx * 64.0, v0_boss - 62.0], [sx * 134.0, v0_boss - 130.0], [sx * 106.0, v0_boss - 160.0]
        motif.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(p0[0], p1[0], 8), np.linspace(p0[1], p1[1], 8)]), 8.4, 14.5, 7.8, profile="cnc_chamfer"))
        motif.append(surf.sweep_curve_on_surface(np.column_stack([np.linspace(p1[0], p2[0], 6), np.linspace(p1[1], p2[1], 6)]), 8.4, 13.0, 7.2, profile="cnc_chamfer"))

    # KEPT `R6` winning truncated octagonal boss (`h=58mm`) + 8 collar lugs + 8 dome rivets!
    rz_flange = [(0.0, -11.5), (112.0, -11.5), (112.0, 10.5), (100.0, 17.5), (82.0, 18.2), (76.0, 24.0), (0.0, 24.0)]
    flange_m = sh.revolve_profile_rz(rz_flange, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    moat_cut = (
        sh.revolve_profile_rz([(0.0, 10.0), (80.0, 10.0), (80.0, 31.0), (0.0, 31.0)], segs=8)
        - sh.revolve_profile_rz([(0.0, 9.0), (69.0, 9.0), (69.0, 33.0), (0.0, 33.0)], segs=8)
    ).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    rz_trunc = [(0.0, 11.0), (74.0, 11.0), (72.0, 22.0), (60.0, 38.5), (38.0, 50.5), (22.0, 55.0), (0.0, 55.5)]
    dome_raw = sh.revolve_profile_rz(rz_trunc, segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    top_inlay = sh.revolve_profile_rz([(0.0, 51.0), (17.5, 51.0), (17.5, 56.5), (12.0, 59.5), (0.0, 59.5)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v0_boss, 0.0])
    boss_rivs = [(95.0 * math.cos(math.radians(45.0 * k)), v0_boss + 95.0 * math.sin(math.radians(45.0 * k))) for k in range(8)]
    lugs = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        uv_l = np.column_stack([np.linspace(98.0 * ca, 122.0 * ca, 5), v0_boss + np.linspace(98.0 * sa, 122.0 * sa, 5)])
        lugs.append(surf.sweep_curve_on_surface(uv_l, 10.6, 10.2, 8.2, profile="cnc_chamfer"))
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([sh.batch_diff(flange_m, [moat_cut]), dome_raw, top_inlay]), max_edge=6.0),
        *lugs,
        sh.project_corner_dome_rivets_on_dome(surf, boss_rivs, h_base=16.5, rivet_r=6.8, rivet_h=6.4, style="dome"),
    ])

    front = sh.batch_union([hull, rune_band_carved, peen_plate, rim, *clasps, inner_rail, top_braid, *motif, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=16.0, u0=0.0, v0=10.0, span_x=208.0, span_z=248.0, mark_uv=(0.0, -212.0),
    )


def build_sh2_r8() -> mf.Manifold:
    """
    `SH2` `V4_R8` = Preserved Champion `V4_R4` (`7.2-7.5`, `qa=True`) + ONLY proven `R7` upgrades:
      - Thick SOLID `15.5 mm` hull (`ZERO` rear poke-through slits!) + deeper dome (`dome_x=80, dome_z=38, power=2.05`)
      - 3-scale irregular fine forged-steel micro-planishing (`multiscale=True`, ZERO blobby Voronoi!)
      - Crisp inward trefoil cusp horns inside all 6 upper cathedral lancets
      - KEPT 100% of `R4`'s winning bold sculpted 12-petal bronze rose + 12 circular oculi +
        low 12-flute center rosette (`ZERO` specular flat triangle!) + V4.5 Weta angled enarme rear!
    """
    bp = _load_blueprint("SH2_Gothic_Cathedral_Kite")
    outline = _blueprint_outline_centered(bp, inset_x=0.0)
    outline = [(max(2.8, abs(u)) * (1.0 if u >= 0 else -1.0) if abs(u) < 2.8 else u, v) for u, v in outline]
    outline = sh.ensure_ccw_2d(outline)

    surf = sh.ShieldDomeSurface(rx=212.0, rz=386.0, dome_x=80.0, dome_z=38.0, dome_power=2.05, keel_depth=13.0, keel_softness=14.0)
    # SOLID `15.5 mm` thick hull -> ZERO rear poke-through even behind `-9.0mm` rose well!
    hull = sh.lego_shield_dome_shell(surf, outline, thickness_mm=15.5, nu=54, nv=68)

    inner_field = mf.CrossSection([sh.ensure_ccw_2d(outline)]).offset(-22.0, mf.JoinType.Miter).to_polygons()
    inner_poly = sh.ensure_ccw_2d(max(inner_field, key=len))
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(inner_poly, depth_mm=7.4, bevel_out=2.6, bevel_h=3.6, nu=42, nv=52)])

    # UPGRADE 1: 3-scale irregular fine forged-steel micro-planishing (`multiscale=True`!)
    peen = sh.project_hammered_peen_plate_on_dome(
        surf, inner_poly, h_back=-10.2, h_front=-4.6, dimple_depth_mm=0.38, step_mm=3.5, seed=285, multiscale=True
    )

    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=20.0, out_flare=2.6, h_back=-16.5, h_front=13.2,
        stepped=True, rivet_count=32, rivet_r=4.4, rivet_h=4.2, rivet_style="dome", max_edge=7.5,
    )

    crock_uvs = []
    pts_o = sh.resample_closed_polygon(outline, max_step=6.0)
    right_brow = sorted([(float(x), float(z)) for x, z in pts_o if x > 36.0 and z > 245.0], key=lambda p: p[1])
    if len(right_brow) >= 4:
        for idx in np.linspace(0, len(right_brow) - 1, 3, dtype=int):
            u_b, v_b = right_brow[idx]
            crock_uvs.extend([(u_b, v_b), (-u_b, v_b)])
    crockets = sh.project_corner_dome_rivets_on_dome(surf, crock_uvs, h_base=9.6, rivet_r=7.2, rivet_h=7.8, style="pyramid")

    v_rose = 126.0
    ribs: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        uv_tr = np.column_stack([np.linspace(sx * 90.0, sx * 186.0, 12), np.full(12, v_rose + 6.0)])
        ribs.append(surf.sweep_curve_on_surface(uv_tr, 6.4, 5.2, 6.8, profile="gothic_keel"))
    for va, vb in ((214.0, 316.0), (-314.0, 36.0)):
        uv_sp = np.column_stack([np.zeros(18), np.linspace(va, vb, 18)])
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 6.0, 6.8, 7.6, profile="cnc_chamfer"))
        ribs.append(surf.sweep_curve_on_surface(uv_sp, 9.4, 3.2, 4.6, profile="gothic_keel"))

    # Upper arcade + UPGRADE 2: crisp inward trefoil cusp horns inside every lancet arch head!
    arc_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        for uc_a, v_sp, aw, ar, rhw, rhh in (
            (sx * 44.0, 246.0, 54.0, 92.0, 3.2, 7.0),
            (sx * 100.0, 228.0, 50.0, 78.0, 3.0, 6.6),
            (sx * 150.0, 208.0, 44.0, 60.0, 2.8, 6.0),
        ):
            arc_parts.append(sh.project_gothic_arcade_on_dome(surf, [uc_a], v_spring=v_sp, arch_w=aw, arch_rise=ar, v_base=136.0, h_base=3.8, rib_hw=rhw, rib_hh=rhh))
            for sgn_c in (-1.0, 1.0):
                p_c0 = [uc_a + sgn_c * (0.44 * aw), v_sp + 0.14 * ar]
                p_c1 = [uc_a + sgn_c * (0.24 * aw), v_sp + 0.28 * ar]
                p_c2 = [uc_a + sgn_c * (0.34 * aw), v_sp + 0.42 * ar]
                arc_parts.append(surf.sweep_curve_on_surface(sh.sample_bezier_2d(p_c0, p_c1, p_c1, p_c2, 10), 6.2, 2.0, 4.4, profile="gothic_keel"))

    tb_w = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    rose_well_poly = [(90.0 * math.cos(t), v_rose + 90.0 * math.sin(t)) for t in tb_w]
    hull = sh.batch_diff(hull, [surf.carve_conformal_recess_bay(rose_well_poly, depth_mm=8.8, bevel_out=2.2, bevel_h=2.6, nu=30, nv=30)])

    # KEPT `R4` winning bold sculpted 12-petal rose medallion + 12 circular oculi + low fluted rosette (NO white triangle!)
    rose = sh.project_rose_medallion_on_dome(
        surf, u0=0.0, v0=v_rose, outer_r=89.0, inner_r=40.0, n_petals=12, h_base=4.4, relief_h=11.0
    )
    oc_parts: List[mf.Manifold] = []
    tb_o = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    for k in range(12):
        ang = 2.0 * math.pi * (k + 0.5) / 12.0
        oc_u, oc_v = 65.0 * math.cos(ang), v_rose + 65.0 * math.sin(ang)
        oc_parts.append(surf.sweep_curve_on_surface(np.column_stack([oc_u + 8.8 * np.cos(tb_o), oc_v + 8.8 * np.sin(tb_o)]), 7.8, 2.6, 5.0, profile="gothic_keel", closed_loop=True))
    low_rosette = sh.lego_shield_umbo_boss(
        surf, style="viking_fluted", u0=0.0, v0=v_rose, flange_r=42.0, dome_r=31.0, dome_h=22.0,
        n_flutes=12, n_rivets=12, rivet_r=2.8, rivet_h=2.8, spike_tip=False, twist_rad=0.0,
    )
    btn = surf.warp_flat(sh.revolve_profile_rz([(0.0, 17.5), (8.2, 17.5), (7.0, 23.0), (0.0, 25.5)], segs=8).rotate([0.0, 0.0, 22.5]).translate([0.0, v_rose, 0.0]), max_edge=0.0)

    buttress_beziers = [
        ([0.0, -314.0], [18.0, -188.0], [68.0, -45.0], [176.0, 122.0]),
        ([0.0, -196.0], [22.0, -96.0], [56.0, -14.0], [74.0, 62.0]),
        ([0.0, -292.0], [72.0, -170.0], [122.0, -64.0], [122.0, 122.0]),
        ([34.0, 48.0], [92.0, 18.0], [134.0, -45.0], [148.0, -128.0]),
        ([0.0, -110.0], [32.0, -148.0], [72.0, -190.0], [96.0, -240.0]),
    ]
    nave_ribs = sh.project_filigree_on_dome(surf, buttress_beziers, h_base=4.4, w0=4.6, w1=3.2, hh0=7.6, hh1=6.2, profile="gothic_keel", mirror_u=True, n_pts=24)
    fleurs = sh.batch_union([
        sh.project_heraldic_fleur_on_dome(surf, u0=-116.0, v0=34.0, scale=0.72, h_base=3.2, relief_h=9.8, rot_deg=12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=+116.0, v0=34.0, scale=0.72, h_base=3.2, relief_h=9.8, rot_deg=-12.0),
        sh.project_heraldic_fleur_on_dome(surf, u0=0.0, v0=-112.0, scale=0.84, h_base=3.6, relief_h=10.4, rot_deg=0.0),
    ])

    front = sh.batch_union([hull, peen, rim, crockets, *ribs, *arc_parts, rose, *oc_parts, low_rosette, btn, nave_ribs, fleurs])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="forearm_straps", hull_thickness=15.5, u0=0.0, v0=-12.0, span_x=184.0, span_z=256.0, mark_uv=(0.0, -218.0),
    )


def build_sh3_r8() -> mf.Manifold:
    """
    `SH3` `V4_R8` = Preserved Champion `V4_R5` (`8.0`!) + ONLY winning `R7` craft upgrades:
      - KEPT 100% of `R5`'s continuous smooth 3-strand Norse rope braids (`double_grooved` + `round`)
        + `R5`'s fuller cleaner symmetrical 8-swirl Viking umbo dome (`ZERO` sharp turbine shark creases!)
      - ADDED `R7`'s exposed outer smoked-oak plank ring (`r=254..280mm`), 9 varied-width oak planks,
        FLUSH rounded rim-staple clamps (NO spiky lugs breaking circle!), 3-scale hammer-planished
        flat cross-straps (`multiscale=True`), deeper radial Viking dome (`dome_x=48, power=1.78`),
        and wider `r_cav=78mm` gloved-fist rear hollow!
    """
    outline = sh.outline_round(radius=296.0, segs=128)
    surf = sh.ShieldDomeSurface(rx=304.0, rz=304.0, dome_x=48.0, dome_z=48.0, dome_power=1.78, radial_dome=True)
    hull = surf.build_smooth_dome_sheet(-304.0, 304.0, -304.0, 304.0, h_back=-14.0, h_front=-2.0, nu=52, nv=52)
    clip_r = surf.warp_flat(mf.Manifold.extrude(mf.CrossSection([sh.ensure_ccw_2d(outline)]), 24.0).translate([0.0, 0.0, -18.0]), max_edge=8.0)
    hull = hull ^ clip_r

    # 9 VARIED-WIDTH weathered oak planks (exposed BOTH outer r=254..280 AND wide rune band r=144..214!)
    planks_raw = sh.project_oak_planks_on_dome(
        surf, outline, n_planks=9, h_back=-8.0, h_front=4.2, seam_depth_mm=2.45, grain_depth_mm=1.30, step_mm=4.2, seed=397
    )

    futhark_seq = [
        "fehu", "uruz", "thurisaz", "ansuz", "raido",
        "kaunan", "gebo", "algiz", "sowilo", "tiwaz",
        "berkano", "mannaz", "ingwaz", "dagaz", "othala",
        "fehu", "ansuz", "raido", "tiwaz", "othala",
    ]
    rune_pos: List[Tuple[float, float, float]] = []
    for q_deg in (0.0, 90.0, 180.0, 270.0):
        for off_deg in (18.0, 31.5, 45.0, 58.5, 72.0):
            ang = math.radians(q_deg + off_deg)
            rune_pos.append((180.0 * math.cos(ang), 180.0 * math.sin(ang), q_deg + off_deg - 90.0))
    rune_cuts = sh.project_runic_band_on_dome(
        surf, futhark_seq, u_positions=rune_pos, half_w=12.0, half_h=17.8, stroke_hw=3.4, h_base=4.2, relief_h=4.2, cut_mode=True,
    )
    planks_carved = sh.batch_diff(planks_raw, [rune_cuts])

    tb = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    rune_rails = [
        surf.sweep_curve_on_surface(np.column_stack([rr * np.cos(tb), rr * np.sin(tb)]), 5.4, 3.4, 4.2, profile="cnc_chamfer", closed_loop=True)
        for rr in (146.0, 212.0)
    ]

    # Slim rolled iron rim + 8 FLUSH ROUNDED staple clamps (`ZERO` spiky radial lugs!)
    rim = sh.lego_shield_riveted_rim_band(
        surf, outline, rim_width=20.0, out_flare=1.2, h_back=-13.5, h_front=12.2,
        stepped=True, rivet_count=28, rivet_r=5.0, rivet_h=4.4, rivet_style="dome",
        staple_clamps=0, max_edge=7.5,
    )
    clamps: List[mf.Manifold] = []
    clamp_rivs: List[Tuple[float, float]] = []
    for k in range(8):
        ang = math.radians(45.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        na, nb = -sa, ca
        c_poly = [
            (258.0 * ca - 12.5 * na, 258.0 * sa - 12.5 * nb),
            (298.0 * ca - 15.0 * na, 298.0 * sa - 15.0 * nb),
            (298.0 * ca + 15.0 * na, 298.0 * sa + 15.0 * nb),
            (258.0 * ca + 12.5 * na, 258.0 * sa + 12.5 * nb),
        ]
        clamps.append(surf.warp_flat(mf.Manifold.extrude(mf.CrossSection([sh.ensure_ccw_2d(c_poly)]), 25.0).translate([0.0, 0.0, -11.5]), max_edge=6.0))
        clamp_rivs.extend([(269.0 * ca, 269.0 * sa), (287.0 * ca, 287.0 * sa)])
    clamps.append(sh.project_corner_dome_rivets_on_dome(surf, clamp_rivs, h_base=13.2, rivet_r=4.8, rivet_h=4.4, style="dome"))

    # KEPT `R5` winning continuous smooth 3-strand braids (`double_grooved` outer + `round` inner)!
    # Placed at r_mid=234 so outer oak ring (254..280) stays visible!
    outer_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=234.0, band_amp=13.5, n_waves=18, n_strands=3,
        ribbon_hw=4.6, ribbon_hh=3.4, h_base=7.0, weave_amp_mm=2.2, profile="double_grooved", border_rings=True,
    )
    inner_braid = sh.project_knotwork_ring_on_dome(
        surf, r_mid=124.0, band_amp=9.5, n_waves=10, n_strands=3,
        ribbon_hw=4.6, ribbon_hh=3.4, h_base=7.4, weave_amp_mm=2.1, profile="round", border_rings=True,
    )

    # 4 Broad Flat-Faced MULTI-SCALE Hammered-Iron Cross-Straps (`multiscale=True`)!
    strap_parts: List[mf.Manifold] = []
    riv_pts: List[Tuple[float, float]] = []
    for k in range(4):
        ang = math.radians(90.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        na, nb = -sa, ca
        hw = 21.5
        poly_s = [
            (100.0 * ca - hw * na, 100.0 * sa - hw * nb),
            (286.0 * ca - hw * na, 286.0 * sa - hw * nb),
            (286.0 * ca + hw * na, 286.0 * sa + hw * nb),
            (100.0 * ca + hw * na, 100.0 * sa + hw * nb),
        ]
        strap_parts.append(
            sh.project_hammered_peen_plate_on_dome(
                surf, poly_s, h_back=-1.5, h_front=12.4, dimple_depth_mm=0.72, step_mm=4.4, seed=405 + k, multiscale=True
            )
        )
        for sgn_e in (-1.0, 1.0):
            rs_e = np.linspace(102.0, 284.0, 14)
            uv_e = np.column_stack([rs_e * ca + sgn_e * (hw - 2.0) * na, rs_e * sa + sgn_e * (hw - 2.0) * nb])
            strap_parts.append(surf.sweep_curve_on_surface(uv_e, 12.0, 2.5, 2.4, profile="cnc_chamfer"))
        for rr in (124.0, 180.0, 234.0, 270.0):
            for sgn in (-1.0, 1.0):
                riv_pts.append((rr * ca + sgn * 12.2 * na, rr * sa + sgn * 12.2 * nb))
    cross_straps = sh.batch_union([*strap_parts, sh.project_corner_dome_rivets_on_dome(surf, riv_pts, h_base=11.8, rivet_r=5.2, rivet_h=4.8, style="dome")])

    # KEPT `R5` winning fuller cleaner symmetrical 8-swirl Viking umbo dome (`dome_r=76, h=64`, NO shark creases!)
    flange_m = sh.revolve_profile_rz([(0.0, -10.5), (108.0, -10.5), (108.0, 9.5), (99.0, 14.8), (78.0, 15.8), (74.0, 20.5), (0.0, 20.5)], segs=80)
    n_rad, n_th = 28, 112
    ths_u = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    rings_u: List[np.ndarray] = []
    for rn in np.linspace(0.015, 1.0, n_rad):
        r_ring = 76.0 * math.sin(0.5 * math.pi * rn)
        h_ring = 13.5 + 52.5 * (math.cos(0.5 * math.pi * rn) ** 0.88)
        env = math.sin(math.pi * rn) ** 1.15
        flute_off = 3.6 * env * (0.65 * np.cos(8.0 * (ths_u + 0.65 * (1.0 - rn) * 1.35)))
        rings_u.append(np.column_stack([(r_ring + flute_off) * np.cos(ths_u), (r_ring + flute_off) * np.sin(ths_u), np.full(n_th, h_ring)]))
    rings_u.append(np.column_stack([74.0 * np.cos(ths_u), 74.0 * np.sin(ths_u), np.full(n_th, -4.0)]))
    umbo_dome = sh.loft_rings_manifold(rings_u, cap_ends=True, closed_loop=False, name="viking_r8_clean_swirl_umbo")
    umbo_rivs = [(92.0 * math.cos(2.0 * math.pi * (k + 0.5) / 8.0), 92.0 * math.sin(2.0 * math.pi * (k + 0.5) / 8.0)) for k in range(8)]
    boss = sh.batch_union([
        surf.warp_flat(sh.batch_union([flange_m, umbo_dome]), max_edge=6.0),
        sh.project_corner_dome_rivets_on_dome(surf, umbo_rivs, h_base=14.0, rivet_r=6.8, rivet_h=6.4, style="dome"),
    ])

    front = sh.batch_union([hull, planks_carved, rim, *clamps, outer_braid, inner_braid, *rune_rails, cross_straps, boss])
    return sh.lego_shield_rear_forearm_straps(
        front, surf, mode="center_grip", hull_thickness=14.0, u0=0.0, v0=0.0, span_x=224.0, span_z=224.0, bowl_depth=32.0, mark_uv=(0.0, -176.0),
    )


ASSETS: Dict[str, Dict[str, Any]] = {
    "SH1_Dwarven_Runic_Heater": {
        "hero_mat": "bronze",
        "macro_frac": 0.56,
        "builders": {"V4_R1": build_sh1_r1, "V4_R2": build_sh1_r2, "V4_R3": build_sh1_r3, "V4_R4": build_sh1_r4, "V4_R5": build_sh1_r5, "V4_R6": build_sh1_r6, "V4_R7": build_sh1_r7, "V4_R8": build_sh1_r8},
    },
    "SH2_Gothic_Cathedral_Kite": {
        "hero_mat": "steel",
        "macro_frac": 0.52,
        "builders": {"V4_R1": build_sh2_r1, "V4_R2": build_sh2_r2, "V4_R3": build_sh2_r3, "V4_R4": build_sh2_r4, "V4_R5": build_sh2_r5, "V4_R6": build_sh2_r6, "V4_R7": build_sh2_r7, "V4_R8": build_sh2_r8},
    },
    "SH3_Norse_Bossed_Round": {
        "hero_mat": "bronze",
        "macro_frac": 0.56,
        "builders": {"V4_R1": build_sh3_r1, "V4_R2": build_sh3_r2, "V4_R3": build_sh3_r3, "V4_R4": build_sh3_r4, "V4_R5": build_sh3_r5, "V4_R6": build_sh3_r6, "V4_R7": build_sh3_r7, "V4_R8": build_sh3_r8},
    },
}


def run_build_round(
    round_tag: str,
    asset_ids: Optional[List[str]] = None,
    samples: int = 36,
    skip_build: bool = False,
) -> List[Dict[str, Any]]:
    p = get_paths()
    selected = asset_ids if asset_ids else list(ASSETS.keys())
    render_jobs = []
    meta_records = []

    for sid in selected:
        out_dir = p["shields"] / sid / round_tag
        out_dir.mkdir(parents=True, exist_ok=True)
        stl_path = out_dir / f"{sid}_{round_tag}.stl"

        if skip_build and stl_path.is_file():
            dt_s = 0.0
            qa = audit_shield_stl(stl_path, max_tris=350_000)
            print(f"[SKIP-BUILD] {sid} {round_tag} | tris={qa['triangles']:,} | open={qa['open_edges']} nm={qa['nonmanifold_edges']} isl={qa['islands']} qa={qa['qa_pass']}", flush=True)
        else:
            builder: Callable[[], mf.Manifold] = ASSETS[sid]["builders"][round_tag]
            t0 = time.time()
            print(f"[BUILD] {sid} {round_tag} ...", flush=True)
            m = builder()
            export_shield_stl(m, stl_path, max_tris=340_000)
            qa = audit_shield_stl(stl_path, max_tris=350_000)
            dt_s = round(time.time() - t0, 1)
            print(f"  -> {dt_s}s | tris={qa['triangles']:,} | dims={qa['dims_mm']} | open={qa['open_edges']} nm={qa['nonmanifold_edges']} isl={qa['islands']} qa={qa['qa_pass']}", flush=True)

        render_jobs.append({
            "sid": sid,
            "stl": stl_path,
            "out_dir": out_dir,
            "stem": f"{sid}_{round_tag}",
            "samples": samples,
            "panel_w": 480,
            "panel_h": 620,
            "macro_frac": ASSETS[sid]["macro_frac"],
            "hero_mat": ASSETS[sid]["hero_mat"],
        })
        meta_records.append({"sid": sid, "round": round_tag, "build_s": dt_s, "qa": qa, "out_dir": out_dir, "stl": stl_path})

    print(f"[RENDER] Launching single Blender OPTIX batch for {len(render_jobs)} shield(s) @ {samples} samples ...", flush=True)
    t_r = time.time()
    render_outs = render_shield_batch(render_jobs, samples=samples)
    print(f"  -> Batch render finished in {time.time() - t_r:.1f}s", flush=True)

    results = []
    for rec, rpaths in zip(meta_records, render_outs):
        sid = rec["sid"]
        bp = _load_blueprint(sid)
        concept_p = p["concepts"] / f"{sid}.jpg"
        diff_p = rec["out_dir"] / f"{sid}_{round_tag}_diff2view.jpg"
        cv = compare_shield_2view(
            rec["stl"],
            concept_p,
            bp["side_target"],
            clay_render_path=rpaths["clay"],
            out_diff_img=diff_p,
            title=f"{sid} {round_tag} — 2-VIEW CV AUDIT",
        )
        plate_p = rec["out_dir"] / f"{sid}_{round_tag}_MuseumPlate.jpg"
        compose_standalone_museum_plate(
            concept_p, rpaths, plate_p, title=f"UNLABELED SHIELD MUSEUM AUDIT — {sid.split('_')[0]} ({rec['qa']['dims_mm'][0]:.0f}x{rec['qa']['dims_mm'][2]:.0f}mm)"
        )
        summary = {
            "asset_id": sid,
            "round": round_tag,
            "build_s": rec["build_s"],
            "qa": rec["qa"],
            "cv": cv,
            "paths": {k: str(v) for k, v in rpaths.items()} | {"diff": str(diff_p), "museum_plate": str(plate_p), "stl": str(rec["stl"])},
        }
        (rec["out_dir"] / f"{sid}_{round_tag}_meta.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(
            f"[CV2V] {sid} {round_tag}: Sil-IoU={cv['silhouette_iou']:.1f}% | Outer={cv['outer_envelope_iou']:.1f}% | "
            f"Side-IoU={cv['side_90']['side_profile_iou']:.1f}% | Bow={cv['side_90']['cad_dome_bow_mm']:.0f}mm | "
            f"Boss={cv['side_90']['cad_boss_prot_mm']:.0f}mm | 2V-CV={cv['composite_2view_cv_score']:.1f}/100 | Relief={cv['relief_contrast']}",
            flush=True,
        )
        results.append(summary)
    return results


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="V4_R1")
    ap.add_argument("--assets", nargs="*", default=None)
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--skip-build", action="store_true")
    args = ap.parse_args()
    run_build_round(args.round, args.assets, samples=args.samples, skip_build=args.skip_build)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
