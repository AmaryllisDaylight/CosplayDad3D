#!/usr/bin/env python3
"""
AutoLab V5 Round 3 (`V5_R3`) — Masterwork Hybrid Foundry & Forged Surface Overhaul
==================================================================================
Integrates all 8 `V5_R3` Blender Multires components with upgraded razor-crisp
analytical metalwork addressing EVERY SINGLE defect flagged by BOTH Flash and
Senior Pro on `V5_R2`:

  - `O1_Dragon_Crossguard_Dagger`:
      Non-mirrored asymmetric S-arched dragons w/ 70+ physical kite osteoderms +
      carved relief faceted octagonal hub (NO blank flat boss!) + gap-free chased
      Baroque ricasso scrollwork + sculpted webbed gothic dragon claw pommel!
  - `O2_Wolf_Pommel_Norse_Hammer`:
      Full 360° thick-necked asymmetric Fenrir wolf bust + TRUE HAND-FORGED
      blacksmith-worn hammer steel head (`v5r3_forged_hammer_steel.stl`) +
      broad true over-under braided Norse collars (kills diagonal slash bars!) +
      dense 3-strand woven Borre/Jelling Norse interlace panels + high-relief
      outward-facing Viking wolf cheek plaques!
  - `O3_Antler_Bone_Druid_Staff_Head`:
      Ultra-crisp micro-osteology stag skull + `322 mm` concept-matched heavily
      fluted & pearled lyre antlers + gnarled asymmetric botanical bronze root-
      vines (`v5r3_druid_vines.stl`) clasping a slender elongated emerald quartz
      crystal + sleek incised forged Druid bronze ferrule collar (kills boxy `|X|X|`
      window-mullion bars!)!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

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
from v4_r6_museum_reborn import _oct_ring_x
from v4_r7_bespoke import _build_crisp_forged_strike_face_r7
from v5_foundry import (
    _chased_dagger_collar,
    _sweep_beveled_ribbon_3d,
    _write_raw_stl,
    compose_blind_ab_sheet,
    get_v5_paths,
    run_v5_round,
)
from v5_r3_sculpts import run_v5r3_sculpts


# ==============================================================================
# TRUE BROAD OVER-UNDER WOVEN NORSE BRAID COLLAR (KILLS DIAGONAL SLASH BARS!)
# ==============================================================================
def _true_woven_norse_collar(
    zc: float, rx: float, ry: float, half_h: float, n_waves: int = 5, ribbon_w: float = 4.6, ribbon_thk: float = 2.6
) -> mf.Manifold:
    """
    2-strand wide, chased-channel over-under Norse figure-8 interlace collar with
    LOWER wave frequency (`n_waves=5`) and deep radial over-under modulation so the
    true woven Viking braid reads unmistakably in FRONT, SIDE 74°, and MACRO clay!
    """
    sy = ry / max(1e-4, rx)
    prof = [
        (0, -half_h),
        (rx * 0.94, -half_h),
        (rx * 1.15, -half_h + 1.8),
        (rx * 1.15, -half_h + 4.4),
        (rx * 0.98, -half_h + 5.6),
        (rx * 0.98,  half_h - 5.6),
        (rx * 1.15,  half_h - 4.4),
        (rx * 1.15,  half_h - 1.8),
        (rx * 0.94,  half_h),
        (0, half_h),
    ]
    core = dg.revolve_profile_rz(prof, segs=40, scale_x=1.0, scale_y=sy).translate([0, 0, zc])
    parts = [core]

    amp_z = max(3.0, half_h - 6.0)
    n_pts = n_waves * 12
    ths = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    hw, ht = 0.5 * ribbon_w, 0.5 * ribbon_thk
    # Single-chased-channel Norse ribbon cross-section (center groove makes over-under weave POP!)
    prof_2d = np.array([
        (-hw, -ht), (hw, -ht), (hw, ht * 0.45), (hw * 0.55, ht),
        (hw * 0.18, ht * 0.48), (-hw * 0.18, ht * 0.48), (-hw * 0.55, ht), (-hw, ht * 0.45),
    ])

    for strand in (0, 1):
        ph = strand * math.pi
        z_s = zc + amp_z * np.sin(n_waves * ths + ph)
        # Bold radial over-under weave (`±0.085*r`!) so crossing strands visibly dive UNDER & OVER each other!
        r_over = 1.045 + 0.085 * np.sin(2.0 * n_waves * ths + (0.5 * math.pi if strand == 0 else -0.5 * math.pi))
        pts = np.column_stack([rx * r_over * np.cos(ths), ry * r_over * np.sin(ths), z_s])
        rings = []
        for i in range(n_pts):
            p = pts[i]
            nxt = pts[(i + 1) % n_pts]
            prv = pts[(i - 1) % n_pts]
            T = nxt - prv; T /= max(1e-9, float(np.linalg.norm(T)))
            N = np.array([math.cos(float(ths[i])) / max(1.0, rx), math.sin(float(ths[i])) / max(1.0, ry), 0.0])
            N /= max(1e-9, float(np.linalg.norm(N)))
            B = np.cross(N, T); B /= max(1e-9, float(np.linalg.norm(B)))
            rings.append(p[None, :] + prof_2d[:, 0:1] * B[None, :] + prof_2d[:, 1:2] * N[None, :])
        parts.append(dg.loft_rings_manifold(rings, cap_ends=False, closed_loop=True, name="norse_weave_2s"))
    return dg.batch_union(parts)


# ==============================================================================
# PROP 1: O1_DRAGON_CROSSGUARD_DAGGER (`V5_R3`)
# ==============================================================================
def _build_crisp_dagger_blade_r3(w_fn, z_start: float = 198.0, z_tip: float = 460.0) -> mf.Manifold:
    """
    Razor-crisp double-edged spearpoint blade w/ stepped hollow-ground fuller AND
    gap-free chased Baroque acanthus scrollwork recessed cleanly inside solid ricasso cheeks!
    """
    zs_bl = np.linspace(z_start, z_tip, 96)

    def _hw_ht(zf: float) -> Tuple[float, float]:
        if zf < 224.0:
            hw = 19.6 + 0.15 * (zf - z_start)
        elif zf < 242.0:
            u = (zf - 224.0) / 18.0
            hw = 23.5 + 7.0 * (u ** 1.32)
        elif zf < 264.0:
            u = (zf - 242.0) / 22.0
            hw = 30.5 - 8.5 * (u ** 0.72)
        else:
            hw = max(0.55, 0.50 * w_fn(zf))
        if zf > z_tip - 5.0:
            hw = max(0.36, hw * (z_tip - zf) / 5.0)
        s = (zf - z_start) / (z_tip - z_start)
        ht = 10.2 * (1.0 - 0.72 * (s ** 1.15)) + 0.80
        return hw, ht

    rings_bl = []
    for z in zs_bl:
        zf = float(z)
        hw, ht = _hw_ht(zf)
        et = min(0.58, ht * 0.45)
        fu = math.sin(math.pi * (zf - 252.0) / 154.0) ** 0.90 if 252.0 <= zf <= 406.0 else 0.0
        x_sh, x_in, x_mid = 0.36 * hw, 0.24 * hw, 0.10 * hw
        y_sh = ht * (1.0 - 0.30 * (x_sh / max(1.0, hw)))
        y_tr = max(1.4, y_sh - 0.44 * ht * fu)
        y_ctr = max(y_tr + 0.38, ht * (1.0 - 0.14 * fu))
        pts_2d = np.array([
            ( hw, 0.0), ( hw*0.95, et), ( x_sh, y_sh), ( x_in, y_tr), ( x_mid, y_tr), (0.0, y_ctr),
            (-x_mid, y_tr), (-x_in, y_tr), (-x_sh, y_sh), (-hw*0.95, et), (-hw, 0.0),
            (-hw*0.95,-et), (-x_sh,-y_sh), (-x_in,-y_tr), (-x_mid,-y_tr), (0.0,-y_ctr),
            ( x_mid,-y_tr), ( x_in,-y_tr), ( x_sh,-y_sh), ( hw*0.95,-et),
        ], dtype=np.float64)
        rings_bl.append(np.column_stack([pts_2d[:, 0], pts_2d[:, 1], np.full(len(pts_2d), zf)]))

    blade = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade_r3")

    # Delicate GAP-FREE Baroque chased filigree scrollwork carved strictly INSIDE thick inner ricasso cheeks
    # (`x_abs <= 0.65 * hw` -> NEVER punches an open notch through the outer ricasso edge!)
    def _blade_y(x_abs: float, zf: float) -> float:
        hw, ht = _hw_ht(zf)
        t = min(0.88, x_abs / max(1.0, hw))
        return max(2.2, ht * (1.0 - 0.78 * t))

    scroll_cuts = []
    for sx in (+1.0, -1.0):
        # Sweeping baroque S-tendril strictly inside intact bevel (`x=8..18, z=218..258`)
        xz_s = [(9.0, 218.0), (14.2, 226.0), (17.2, 236.5), (14.0, 244.5), (10.2, 250.5), (7.6, 257.5)]
        pts_s = [(sx * x, _blade_y(x, z) + 0.60, z) for (x, z) in xz_s]
        sc_t = osc.sweep_ribbed_tapered_tube(pts_s, [1.25, 1.45, 1.40, 1.25, 1.10, 0.75], n_samples=18, n_circ=10)
        # Inward acanthus curl nested gracefully inside the spur!
        xz_c = [(17.2, 236.5), (19.6, 240.0), (18.4, 244.0), (15.0, 243.5)]
        pts_c = [(sx * x, _blade_y(x, z) + 0.60, z) for (x, z) in xz_c]
        c_t = osc.sweep_ribbed_tapered_tube(pts_c, [1.15, 1.10, 0.95, 0.72], n_samples=12, n_circ=8)
        scroll_cuts.extend([sc_t, dg.mirror_y(sc_t), c_t, dg.mirror_y(c_t)])
    return dg.batch_diff(blade, scroll_cuts)


def build_o1_v5r3(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    from v4_foundry import _load_bp_width
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    # 1. NON-MIRRORED ASYMMETRIC S-ARCHED V5_R3 DRAGONS (70+ physical overlapping osteoderm scales!) + Fangs!
    d_r_raw = osc.load_stl_as_manifold(comp_dir / "v5r3_dragon_head_right.stl")
    d_l_raw = osc.load_stl_as_manifold(comp_dir / "v5r3_dragon_head_left.stl")

    def _add_dragon_fangs(head: mf.Manifold, sx: float, dz: float) -> mf.Manifold:
        fs = [head]
        for sy in (+1.0, -1.0):
            fs.append(osc.build_analytical_fang((sx*101.2, sy*4.4, 186.2+dz), (sx*0.04, 0.0, -1.0), 8.6, 1.48, curve_dir=(-sx, 0.0, 0.0), curve_amt=1.7))
            fs.append(osc.build_analytical_fang((sx* 93.2, sy*5.2, 186.4+dz), (-sx*0.04, 0.0, -1.0), 6.2, 1.22, curve_dir=(-sx, 0.0, 0.0), curve_amt=1.1))
            fs.append(osc.build_analytical_fang((sx* 85.4, sy*5.8, 186.8+dz), (-sx*0.06, 0.0, -1.0), 4.8, 1.05))
            fs.append(osc.build_analytical_fang((sx* 78.5, sy*6.0, 187.0+dz), (-sx*0.08, 0.0, -1.0), 4.0, 0.92))
            fs.append(osc.build_analytical_fang((sx* 94.5, sy*3.4, 172.0+dz), (sx*0.30, 0.0, 0.95), 7.2, 1.32, curve_dir=(-sx, 0.0, 0.0), curve_amt=1.4))
            fs.append(osc.build_analytical_fang((sx* 86.2, sy*4.4, 173.0+dz), (sx*0.24, 0.0, 0.97), 5.0, 1.06))
            fs.append(osc.build_analytical_fang((sx* 78.8, sy*5.0, 174.6+dz), (sx*0.20, 0.0, 0.98), 4.0, 0.92))
        return dg.batch_union(fs)

    dragon_r = _add_dragon_fangs(d_r_raw, +1.0, 0.0)
    dragon_l = _add_dragon_fangs(d_l_raw, -1.0, 1.4)

    # 2. V5_R3 Sculpted Webbed Gothic Dragon Claw Pommel + Tall Deeply Faceted Smoked-Quartz Crystal!
    claws = osc.load_stl_as_manifold(comp_dir / "v5r3_dragon_claw_pommel.stl")
    gem = dg.revolve_profile_rz([
        (0.0, 0.0), (8.6, 11.0), (15.4, 23.0), (16.6, 31.0), (11.8, 41.5), (0.0, 48.5),
    ], segs=8)
    col_bot = _chased_dagger_collar(59.0, rx=16.8, ry=14.2, half_h=8.4)
    col_top = _chased_dagger_collar(154.5, rx=19.0, ry=16.0, half_h=8.8)
    tang = dg.revolve_profile_rz([(0.0, 36.0), (11.2, 36.0), (12.4, 208.0), (0.0, 208.0)], segs=24, scale_x=1.0, scale_y=0.72)

    # 3. DENSE CRISSCROSS TENSIONED DARK LEATHER GRIP + 6 BRASS STUDS!
    gc = dg.DaggerGripCarrier(
        64.5, 148.5, rx_mid=17.4, ry_mid=14.0, waist_pinch=0.0,
        rx_fn=lambda s: 15.2 + 3.8 * np.sin(np.pi * s) + 1.2 * np.maximum(0.0, (s - 0.70) / 0.30),
        ry_fn=lambda s: 12.4 + 3.0 * np.sin(np.pi * s) + 0.9 * np.maximum(0.0, (s - 0.70) / 0.30),
    )
    grip = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=4.5, groove_depth_mm=1.75, strap_crown_mm=0.62, stitch_depth_mm=0.34, n_theta=168, n_z=148, z_margin_mm=1.0
    )
    grip_rivs = [
        osc.build_analytical_dome_rivet(0.0, float(gc.radii_and_cx(np.array([float(zr)]))[1][0]) + 0.45, float(zr), sy=sy, radius=2.1, height=1.8, segs=12)
        for zr in np.linspace(74.0, 138.0, 6) for sy in (+1.0, -1.0)
    ]

    # 4. CARVED OCTAGONAL RUNE-BEZEL HUB W/ FACETED 8-STAR CABOCHON CENTERPIECE (KILLS BLANK FLAT OCTAGON!!)
    zc_hub = 183.0
    hub_body = dg.revolve_profile_rz([(0, -16.8), (22.0, -16.8), (25.8, -13.0), (25.8, 13.0), (22.0, 16.8), (0, 16.8)], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_rec = mf.Manifold.cylinder(4.4, 17.8, 15.6, circular_segments=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 19.0, zc_hub])
    # Carve crisp rune glyphs around octagonal rim bezel + add raised beaded inner ring & 8-ray faceted cabochon jewel!
    rune_cuts, hub_relief = [], []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        rcx, rcz = 20.0 * math.cos(ang), zc_hub + 20.0 * math.sin(ang)
        rc = mf.Manifold.cube([4.8, 3.8, 1.6], center=True).rotate([0, -math.degrees(ang), 0]).translate([rcx, 16.6, rcz])
        rc2 = mf.Manifold.cube([1.6, 3.8, 4.4], center=True).rotate([0, -math.degrees(ang), 0]).translate([rcx, 16.6, rcz])
        rune_cuts.extend([rc, dg.mirror_y(rc), rc2, dg.mirror_y(rc2)])
        # Raised goldsmith bezel claws gripping the faceted central octagon jewel!
        a_cl = math.radians(45.0 * k)
        for sy in (+1.0, -1.0):
            hub_relief.append(osc.build_analytical_dome_rivet(14.8 * math.cos(a_cl), 16.8, zc_hub + 14.8 * math.sin(a_cl), sy=sy, radius=1.9, height=2.2, segs=10))
    hub_shell = dg.batch_union([dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec), *rune_cuts]), *hub_relief])
    # Deeply faceted star-cut octagonal gemstone centerpiece (catches light sharply in BOTH clay & Hero — ZERO flat octagon!)
    hub_gem = dg.revolve_profile_rz([
        (0.0, -20.5), (6.5, -18.5), (12.8, -15.5), (14.4, -13.2),
        (14.4, 13.2), (12.8, 15.5), (6.5, 18.5), (0.0, 20.5),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    # Carved bronze gothic crest finial rising seamlessly up the base of the blade ricasso!
    hub_finial = dg.make_beveled_xz_cutter([(-19.2, 198.0), (19.2, 198.0), (0.0, 232.0)], half_depth_y=12.6, bevel_out=-2.0, bevel_y=2.4)
    finial_rib = _sweep_beveled_ribbon_3d([(0.0, 12.0, 199.0), (0.0, 11.2, 215.0), (0.0, 9.6, 229.0)], [2.6, 2.0, 0.8], [2.2, 1.8, 0.8], n_samples=10)
    hub_finial = dg.batch_union([hub_finial, finial_rib, dg.mirror_y(finial_rib)])

    blade = _build_crisp_dagger_blade_r3(w_fn, z_start=198.0, z_tip=460.0)

    bronze_grp = dg.batch_union([dragon_r, dragon_l, claws, col_bot, col_top, hub_shell, hub_finial, *grip_rivs, tang])
    mono = osc.fuse_organic_with_forged_metal([dragon_r, dragon_l, claws], [gem, tang, col_bot, grip, *grip_rivs, col_top, hub_shell, hub_gem, hub_finial, blade])
    parts = {
        "bronze_guard_pommel": ("antique_bronze", bronze_grp, 38.0),
        "dark_leather_grip": ("espresso_leather", grip, 38.0),
        "steel_blade": ("brushed_dark_steel", blade, 16.0),
        "obsidian_gem": ("smoked_quartz", dg.batch_union([gem, hub_gem]), 16.0),
    }
    return mono, parts


# ==============================================================================
# PROP 2: O2_WOLF_POMMEL_NORSE_HAMMER (`V5_R3`)
# ==============================================================================
def build_o2_v5r3(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    # 1. V5_R3 FULL-360° ASYMMETRIC FENRIR WOLF POMMEL BUST + Fangs & Incisors!
    w_head = osc.load_stl_as_manifold(comp_dir / "v5r3_fenrir_wolf_pommel.stl")
    w_fangs = []
    for sx in (+1.0, -1.0):
        w_fangs.append(osc.build_analytical_fang((sx * 7.8, -36.5, 52.8), (0.0, 0.14, -1.0), 13.8, 2.25, curve_dir=(0.0, -1.0, 0.0), curve_amt=2.0))
        w_fangs.append(osc.build_analytical_fang((sx * 6.8, -32.8, 27.6), (0.0, -0.10, 1.0), 10.8, 1.85, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.4))
        for ix in (2.1, 4.6):
            w_fangs.append(osc.build_analytical_fang((sx * ix, -38.5, 52.2), (0.0, 0.05, -1.0), 5.6, 1.05))
            w_fangs.append(osc.build_analytical_fang((sx * ix, -34.2, 27.2), (0.0, -0.05, 1.0), 4.6, 0.95))
    wolf_pom = dg.batch_union([w_head, *w_fangs])

    # 2. THREE TRUE BROAD OVER-UNDER WOVEN NORSE BRAID COLLARS (ZERO diagonal slash bars!)
    col_bot = _true_woven_norse_collar(140.0, rx=26.2, ry=22.8, half_h=12.5, n_waves=5, ribbon_w=4.2, ribbon_thk=2.5)
    col_mid = _true_woven_norse_collar(308.0, rx=27.6, ry=23.8, half_h=16.5, n_waves=5, ribbon_w=4.6, ribbon_thk=2.6)
    col_top = _true_woven_norse_collar(462.0, rx=29.4, ry=25.4, half_h=19.5, n_waves=5, ribbon_w=5.0, ribbon_thk=2.8)

    # 3. Hand-Carved Charred Dark Oak Shaft + Taut Diagonal Charcoal Leather Grip
    haft_core = dg.revolve_profile_rz([(0.0, 108.0), (24.0, 108.0), (24.0, 495.0), (0.0, 495.0)], segs=36, scale_x=1.0, scale_y=0.88)
    grip_wrap = v3m.build_taut_diagonal_leather_wrap(151.0, 293.0, rx=25.6, ry=22.2, n_turns=5.5, step_mm=2.25, stitch=True, seed=19)
    oak_mid = v3m.build_organic_oak_wood_shaft(322.0, 446.0, rx=25.0, ry=22.0, grain_depth_mm=2.65, n_theta=78, n_z=32, seed=29)

    # 4. Build Analytical Hammer Steel Core -> Run Blender HAND-FORGED BLACKSMITHING PASS (`v5r3_forged_hammer_steel.stl`)!
    zc_h = 551.0
    head_poly = [
        (-136.0, 480.0), (-75.0, 480.0), (-40.0, 502.0), (40.0, 502.0), (75.0, 480.0), (136.0, 480.0),
        (136.0, 622.0), (75.0, 622.0), (40.0, 600.0), (-40.0, 600.0), (-75.0, 622.0), (-136.0, 622.0),
    ]
    head_block = dg.make_beveled_xz_cutter(head_poly, half_depth_y=47.0, bevel_out=-1.8, bevel_y=2.9)
    spine_rib = dg.make_beveled_xz_cutter([(-13.5, 478.0), (13.5, 478.0), (13.5, 624.0), (-13.5, 624.0)], half_depth_y=52.0, bevel_out=-2.0, bevel_y=2.4)

    cuts, steel_orn, bronze_orn = [], [], []
    for sx in (+1.0, -1.0):
        x0_p, x1_p = (18.5, 83.0) if sx > 0 else (-83.0, -18.5)
        p_poly = [(x0_p, 510.0), (x1_p, 493.0), (x1_p, 609.0), (x0_p, 592.0)] if sx > 0 else [(x1_p, 510.0), (x0_p, 493.0), (x0_p, 609.0), (x1_p, 592.0)]
        pc = mf.Manifold.extrude(mf.CrossSection([p_poly]), 10.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 51.0, 0.0])
        cuts.extend([pc, dg.mirror_y(pc)])
        xb0, xb1 = (88.0, 127.0) if sx > 0 else (-127.0, -88.0)
        bc = mf.Manifold.cube([39.0, 10.2, 114.0], center=True).translate([0.5 * (xb0 + xb1), 47.5, zc_h])
        cuts.extend([bc, dg.mirror_y(bc)])

        for sy in (+1.0, -1.0):
            steel_orn.append(v3m.build_forged_hammer_peen_plate(p_poly, y_back=31.0, y_front=41.0, sy=sy, dimple_depth_mm=0.78, cell_mm=8.2, step_mm=3.2, seed=int(51 + sx * 3 + sy)))
            pts_f = [
                (x0_p - 1.2 * sx, sy * 47.2, 508.5), (x1_p + 1.2 * sx, sy * 47.2, 491.5),
                (x1_p + 1.2 * sx, sy * 47.2, 610.5), (x0_p - 1.2 * sx, sy * 47.2, 593.5),
            ]
            for e_i in range(4):
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f[e_i], pts_f[(e_i + 1) % 4]], [2.8, 2.8], [2.4, 2.4], n_samples=4))
            # UPGRADED: DENSE 3-STRAND WOVEN NORSE BORRE/JELLING INTERLACE PANEL (kills simple figure-8 chain links!)
            bronze_orn.append(v3m.build_chiseled_dwarven_plait_panel(
                xb0 + 1.8, xb1 - 1.8, z_center=zc_h, half_h=55.2, y_base=44.55, sy=sy,
                n_strands=3, n_cycles=1.8, weave_amp_mm=2.6, ribbon_w=4.8, ribbon_thk=3.6,
                profile="single_chased_channel", orientation="vertical", add_frame_and_rivets=True,
            ))
            for rx, rz in ((x0_p + 3.0 * sx, 513.5), (x1_p - 3.0 * sx, 497.5), (x1_p - 3.0 * sx, 604.5), (x0_p + 3.0 * sx, 588.5)):
                bronze_orn.append(osc.build_analytical_dome_rivet(rx, 47.6, rz, sy=sy, radius=3.3, height=2.9, segs=10))

    cap_rings_r = [
        _oct_ring_x(126.0, 45.5, 62.5, zc_h, ch=0.25), _oct_ring_x(139.0, 45.5, 62.5, zc_h, ch=0.25),
        _oct_ring_x(143.0, 40.5, 54.0, zc_h, ch=0.25), _oct_ring_x(150.0, 40.5, 54.0, zc_h, ch=0.25),
        _oct_ring_x(154.0, 49.0, 70.0, zc_h, ch=0.25), _oct_ring_x(169.0, 49.0, 70.0, zc_h, ch=0.25),
        _oct_ring_x(174.0, 42.0, 61.5, zc_h, ch=0.25),
    ]
    poll_r = dg.batch_union([dg.loft_rings_manifold(cap_rings_r, cap_ends=True), _build_crisp_forged_strike_face_r7(173.5, 1.0, zc_h)])
    spike_col = dg.revolve_profile_rz([(0, 594), (33.5, 594), (29.5, 606), (25.0, 615), (28.0, 623), (23.5, 631), (18.0, 636), (0, 636)], segs=8).rotate([0, 0, 22.5])
    spike_blade = dg.loft_rings_manifold([
        np.array([[-17.5, 0.0, 632.0], [0.0, -14.8, 632.0], [17.5, 0.0, 632.0], [0.0, 14.8, 632.0]]),
        np.array([[-25.5, 0.0, 646.0], [0.0, -19.5, 646.0], [25.5, 0.0, 646.0], [0.0, 19.5, 646.0]]),
        np.array([[-12.2, 0.0, 678.0], [0.0,  -9.2, 678.0], [12.2, 0.0, 678.0], [0.0,  9.2, 678.0]]),
        np.array([[ -0.6, 0.0, 710.0], [0.0,  -0.6, 710.0], [ 0.6, 0.0, 710.0], [0.0,  0.6, 710.0]]),
    ], cap_ends=True)

    forged_stl = comp_dir / "v5r3_forged_hammer_steel.stl"
    if not forged_stl.is_file():
        raw_steel = dg.batch_union([dg.batch_diff(head_block, cuts), spine_rib, poll_r, dg.mirror_x(poll_r), spike_col, spike_blade])
        raw_stl = comp_dir / "_raw_hammer_steel_r3.stl"
        _write_raw_stl(raw_steel, raw_stl)
        run_v5r3_sculpts(comp_dir, only=["forge_steel"], raw_steel_stl=raw_stl)
    forged_steel = osc.load_stl_as_manifold(forged_stl, keep_largest=True)
    steel_grp = dg.batch_union([forged_steel, *steel_orn])

    # V5_R3 High-Relief Viking Wolf Cheek Medallions (VERIFIED OUTWARD-FACING on BOTH cheeks!)
    # Note: In `v5r3_wolf_cheek_medallion.stl`, cranium is at X=40, snout tip at X=80 -> points +X (OUTWARD on right +X cheek!).
    # Mirror X puts snout at X=-80 (OUTWARD on left -X cheek!).
    w_med_raw = osc.load_stl_as_manifold(comp_dir / "v5r3_wolf_cheek_medallion.stl")
    w_med_fr = w_med_raw.translate([-50.0, -45.0, -551.0]).scale([1.14, 1.08, 1.14]).translate([49.5, 45.4, 551.0])
    wolf_meds = [w_med_fr, dg.mirror_x(w_med_fr), dg.mirror_y(w_med_fr), dg.mirror_x(dg.mirror_y(w_med_fr))]

    bronze_grp = dg.batch_union([wolf_pom, *wolf_meds, col_bot, col_mid, col_top, *bronze_orn])
    mono = osc.fuse_organic_with_forged_metal([wolf_pom, *wolf_meds, forged_steel], [col_bot, col_mid, col_top, haft_core, grip_wrap, oak_mid, *steel_orn, *bronze_orn])
    parts = {
        "forged_steel_head": ("brushed_dark_steel", steel_grp, 32.0),
        "bronze_wolf_fittings": ("norse_pewter_bronze", bronze_grp, 38.0),
        "dark_oak_shaft": ("charred_oak", dg.batch_union([haft_core, oak_mid]), 38.0),
        "dark_leather_grip": ("charcoal_leather", grip_wrap, 38.0),
    }
    return mono, parts


# ==============================================================================
# PROP 3: O3_ANTLER_BONE_DRUID_STAFF_HEAD (`V5_R3`)
# ==============================================================================
def build_o3_v5r3(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    # 1. V5_R3 Ultra-Crisp Micro-Osteology Stag Skull + 322mm Heavily Fluted Pearled Antlers + Gnarled Botanical Vines!
    skull = osc.load_stl_as_manifold(comp_dir / "v5r3_stag_skull.stl", keep_largest=True)
    antlers = osc.load_stl_as_manifold(comp_dir / "v5r3_stag_antlers.stl", keep_largest=False)
    vines = osc.load_stl_as_manifold(comp_dir / "v5r3_druid_vines.stl", keep_largest=False)

    # 2. Hand-Carved Dark Oak Shaft + Dense Crisscross Studded Espresso Leather Wrap!
    oak = v3m.build_organic_oak_wood_shaft(0.0, 118.0, rx=20.4, ry=20.4, grain_depth_mm=2.55, n_theta=124, n_z=46, seed=53)
    gc = dg.DaggerGripCarrier(18.0, 93.0, rx_mid=21.2, ry_mid=21.2, waist_pinch=0.0)
    leather = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=3.5, groove_depth_mm=1.75, strap_crown_mm=0.58, stitch_depth_mm=0.30, n_theta=136, n_z=116, z_margin_mm=1.0
    )
    shaft_rivs = [
        osc.build_analytical_dome_rivet(0.0, 21.8, zr, sy=sy, radius=2.1, height=1.7, segs=12)
        for zr in (34.0, 56.0, 78.0) for sy in (+1.0, -1.0)
    ]

    # 3. SLEEK HAND-FORGED TAPERED INCISED DRUID BRONZE FERRULE COLLAR (KILLS BOXY `|X|X|` WINDOW-MULLION BARS!!)
    # Gently tapered organic forged sleeve w/ softly rounded beaded rims, slim tapered riveted straps,
    # and DELICATE RECESSED INCISED RUNE/KNOT CHEVRONS carved INTO the bronze surface!
    cuff_raw = dg.revolve_profile_rz([
        (0, 92), (23.2, 92), (26.2, 94.5), (26.4, 98.5), (24.4, 101.0), (24.6, 119.0),
        (25.2, 137.5), (27.4, 140.0), (27.2, 145.0), (23.2, 148.5), (0, 148.5),
    ], segs=48)
    # Carve delicate RECESSED Celtic/Druid diagonal rune grooves cleanly INTO the bronze collar panels!
    incise_cuts = []
    for k in range(4):
        ang_d = 45.0 + 90.0 * k
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        for sgn in (+1.0, -1.0):
            # Subtle 1.2mm incised diagonal knot-line + inner diamond chevron carved INTO the metal (NOT protruding bars!)
            pa = (ca * 24.4 - tx * 10.0, sa * 24.4 - ty * 10.0, 105.0 if sgn > 0 else 133.5)
            pm = (ca * 24.9, sa * 24.9, 119.2)
            pb = (ca * 24.4 + tx * 10.0, sa * 24.4 + ty * 10.0, 133.5 if sgn > 0 else 105.0)
            incise_cuts.append(osc.sweep_ribbed_tapered_tube([pa, pm, pb], [1.25, 1.35, 1.25], n_samples=10, n_circ=8))
            # Secondary delicate vertical rune notch at panel center
            p_top = (ca * 24.6, sa * 24.6, 128.0)
            p_bot = (ca * 24.6, sa * 24.6, 110.5)
            incise_cuts.append(osc.sweep_ribbed_tapered_tube([p_top, p_bot], [1.05, 1.05], n_samples=6, n_circ=8))
    cuff = dg.batch_diff(cuff_raw, incise_cuts)

    # Slim softly-tapered riveted bronze strap bands + fine forged rim beads!
    cuff_orn = []
    for k in range(4):
        ang_d = 90.0 * k
        ang = math.radians(ang_d)
        # Tapered slim hammered-bronze vertical strap (4.8mm wide, softly rounded!)
        strap = _sweep_beveled_ribbon_3d(
            [(25.0 * math.cos(ang), 25.0 * math.sin(ang), 94.0),
             (25.3 * math.cos(ang), 25.3 * math.sin(ang), 119.5),
             (26.0 * math.cos(ang), 26.0 * math.sin(ang), 145.5)],
            [2.6, 2.3, 2.8], [2.2, 2.0, 2.4], n_samples=10,
        )
        cuff_orn.append(strap)
        for zr in (97.0, 142.5):
            cuff_orn.append(mf.Manifold.sphere(1.95, circular_segments=10).translate([27.5 * math.cos(ang), 27.5 * math.sin(ang), zr]))

    # Sleek organic tapered Y-bracket skull cradle arms cupping discreetly under lower cheekbones!
    cradle_mid = dg.revolve_profile_rz([(0, 142), (16.5, 142), (13.0, 158), (8.5, 174), (0, 174)], segs=24)
    cradle_arms = []
    for sx in (+1.0, -1.0):
        pts_arm = [
            (sx * 14.0, -1.0, 143.0), (sx * 21.0, -3.0, 157.5),
            (sx * 30.5, -4.5, 173.5), (sx * 23.0, -3.5, 193.5),
        ]
        cradle_arms.append(_sweep_beveled_ribbon_3d(pts_arm, [4.8, 4.2, 3.6, 2.6], [4.0, 3.5, 3.0, 2.2], n_samples=14))
        pts_back = [(sx * 10.5, 10.0, 143.0), (sx * 17.0, 13.5, 174.0), (sx * 15.5, 13.5, 206.0)]
        cradle_arms.append(_sweep_beveled_ribbon_3d(pts_back, [4.0, 3.5, 2.8], [3.5, 3.1, 2.5], n_samples=10))

    # 4. SLENDER ELONGATED FACETED DOUBLE-TERMINATED EMERALD QUARTZ CRYSTAL (`r=14.6`, `Z=326..444`, exact O3 concept!)
    crystal = dg.revolve_profile_rz([
        (0.0, 326.0), (12.8, 350.0), (14.8, 362.0), (14.8, 404.0), (12.6, 416.0), (0.0, 444.0),
    ], segs=6)

    bronze_grp = dg.batch_union([cuff, *cuff_orn, cradle_mid, *cradle_arms, vines, *shaft_rivs])
    mono = osc.fuse_organic_with_forged_metal([skull, antlers, vines], [oak, leather, *shaft_rivs, cuff, *cuff_orn, cradle_mid, *cradle_arms, crystal])
    parts = {
        "aged_bone_skull_antlers": ("aged_bone", dg.batch_union([skull, antlers]), 38.0),
        "bronze_cuff_vines": ("antique_bronze", bronze_grp, 38.0),
        "dark_oak_shaft": ("charred_oak", oak, 38.0),
        "dark_leather_grip": ("espresso_leather", leather, 38.0),
        "emerald_crystal": ("emerald_gem", crystal, 14.0),
    }
    return mono, parts


if __name__ == "__main__":
    only_a = sys.argv[1:] if len(sys.argv) > 1 else None
    results = run_v5_round(
        cand_id="V5_R3",
        only=only_a,
        samples=44,
        build_overrides={
            "O1_Dragon_Crossguard_Dagger": build_o1_v5r3,
            "O2_Wolf_Pommel_Norse_Hammer": build_o2_v5r3,
            "O3_Antler_Bone_Druid_Staff_Head": build_o3_v5r3,
        },
    )
    # Also compose fresh 100% blind shuffled `V5_R2 vs V5_R3` A/B sheets (AND `V4_R8 vs V5_R3` Generational Showdown sheets!)
    p = get_v5_paths()
    for idx, aid in enumerate(results.keys()):
        r3_plate = Path(results[aid]["standalone_plate"])
        r2_plate = p["props"] / aid / "V5_R2" / f"{aid}_V5_R2_StandalonePlate.png"
        v4_plate = p["v4_props"] / aid / "V4_R8" / f"{aid}_V4_R8_StandalonePlate.png"
        if r2_plate.is_file():
            compose_blind_ab_sheet(r2_plate, r3_plate, p["ab"] / f"{aid}_V5R2_vs_V5R3_BlindAB.jpg", p["ab"] / f"{aid}_V5R2_vs_V5R3_key.json", "V5_R2", "V5_R3", seed=610 + idx)
        if v4_plate.is_file():
            compose_blind_ab_sheet(v4_plate, r3_plate, p["ab"] / f"{aid}_V4_vs_V5R3_BlindAB.jpg", p["ab"] / f"{aid}_V4_vs_V5R3_key.json", "V4_R8", "V5_R3", seed=710 + idx)
    print("[V5_R3_FOUNDRY] COMPLETE!")
