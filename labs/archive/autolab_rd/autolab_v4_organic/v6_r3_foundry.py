#!/usr/bin/env python3
"""
AutoLab V6 Round 3 (`V6_R3`) — Zero-Blunting Museum Hybrid Foundry
==================================================================
Combines EVERY empirically proven blind-jury winner across V5 & V6 with zero-blunt
Smithsonian CC0 osteology and razor-crisp post-voxel analytical metalwork:

  - `O1_Dragon_Crossguard_Dagger`:
      Dramatically S-arched asymmetric dragons (`dip=-15/-10.5`, `+9.5mm` L/R lift,
      `±5°` cant) fused POST-VOXEL with 260+ razor-crisp analytical overlapping shield
      scales + ventral throat scutes (proven 2–0 winner over voxel-blunted scales!),
      TALL POINTED GENUINELY PIERCED OPENWORK Gothic `Allosaurus` claw teardrop pommel
      (`Z=0..56`) clasping luminous smoky quartz, razor-crisp flat stepped octagonal
      bronze medallion (NO mushy cog!), 472mm dark-forged satin steel blade w/ wide
      paired Baroque acanthus ricasso scroll engraving, & taut analytical 34° skived
      cross-wrapped leather grip w/ subtle brass spine tacks!
  - `O2_Wolf_Pommel_Norse_Hammer`:
      Elongated predatory `Canis dirus` direwolf pommel (`Y -> -64.8mm`, flaring hollow
      cupped ears, broad sculpted layered pelage flows — ZERO spiky artichoke cones!),
      GOLDILOCKS `0.42mm` broad blacksmith-planished forged iron hammer head w/ brighter
      weathered satin iron edge sheen + broad flared-bolster armor-piercing spearhead
      spike, ASYMMETRIC chased flowing inward-facing Norse wolf cheek medallions inside
      gently arched bronze shoulders + thick domed Borre interlace, 3 VISIBLY DISTINCT
      cast-bronze shaft collars (flared langet bolster top, braided basketweave mid,
      riveted beaded pommel bottom), & thick physically overlapping cross-bound leather!
  - `O3_Antler_Bone_Druid_Staff_Head`:
      ZERO-BLUNTING RAW SMITHSONIAN CC0 150K DEER SKULL (`0.0mm` voxel blunting on face/
      orbits/nasals/sutures!) w/ warm tea-stained sepia osteology PBR, deep vascular-
      grooved inward-curving lyre antlers w/ irregular jagged calcified coronets (ZERO
      uniform sphere bracelets!), SINGLE stout razor-faceted luminous pale-moss emerald
      quartz crystal tightly embraced by spiraling 3D botanical bronze tendrils,
      TRANSPLANTED sleek Gothic-arched riveted bronze Druid ferrule (kills blocky `[X][X]`
      tiles!), & deep razor-crisp analytical 34° overlapping X-laced leather wrap!
"""

from __future__ import annotations

import json
import math
import subprocess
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
from cosplaydad.config import find_blender_exe
from cosplaydad.labs.autolab import compare_stl_to_concept
from v5_foundry import _sweep_beveled_ribbon_3d, compose_blind_ab_sheet
from v5_r6_foundry import (
    _make_single_shield_scale,
    build_taut_skived_leather_grip,
)
from v6_museum_sculpts import get_v6_paths
from v6_r2_foundry import (
    _build_rounded_norse_basketweave_collar_v6r2,
    _export_guaranteed_watertight,
    _export_level_hammer_block_v6r2,
    _rounded_rope_dagger_collar_v6r2,
    _write_clean_binary_stl,
)
from v6_r3_sculpts import run_v6r3_sculpts


# ==============================================================================
# 1. O1 V6_R3: POST-VOXEL RAZOR-CRISP DRAGON SCALES + TALL PIERCED `ALLOSAURUS`
#    TEARDROP POMMEL + WIDE PAIRED BAROQUE RICASSO SCROLLWORK + CRISP OCTAGON!
# ==============================================================================
def _build_o1_v6r3_postvoxel_scales(side_sign: float = 1.0) -> mf.Manifold:
    """
    260+ RAZOR-CRISP POST-VOXEL ANALYTICAL OVERLAPPING DRAGON SHIELD SCALES +
    VENTRAL THROAT SCUTES hugging the exact dramatically S-arched asymmetric `V6_R3`
    dragon necks (`dip=-15/-10.5mm`, `dz_a=0/+9.5mm`, `yaw_y=-3.4/+5.2mm`)!
    """
    is_L = (side_sign < 0)
    dz_a = 9.5 if is_L else 0.0
    dip_z = -10.5 if is_L else -15.0
    yaw_y = 5.2 if is_L else -3.4
    xs_st = np.array([10.0, 25.0, 42.0, 58.0, 72.0])
    ys_st = np.array([0.0, yaw_y * 0.14, yaw_y * 0.30, yaw_y * 0.50, yaw_y * 0.70])
    zs_st = np.array([182.0, 182.0 + dip_z, 181.0 + dip_z * 0.36, 192.0 + dz_a * 0.44, 198.2 + dz_a * 0.74])
    ry_st = np.array([15.0, 13.8, 12.8, 12.6, 15.2])
    rzt_st = np.array([14.8, 13.4, 12.6, 12.6, 13.8])
    rzb_st = np.array([13.4, 12.0, 11.2,  9.8,  8.4])

    def _eval(x: float):
        yc = float(np.interp(x, xs_st, ys_st)); zc = float(np.interp(x, xs_st, zs_st))
        ry = float(np.interp(x, xs_st, ry_st)); rzt = float(np.interp(x, xs_st, rzt_st)); rzb = float(np.interp(x, xs_st, rzb_st))
        dydx = float((np.interp(x + 1.0, xs_st, ys_st) - np.interp(x - 1.0, xs_st, ys_st)) * 0.5)
        dzdx = float((np.interp(x + 1.0, xs_st, zs_st) - np.interp(x - 1.0, xs_st, zs_st)) * 0.5)
        t_fwd = np.array([1.0, dydx, dzdx], dtype=np.float64); t_fwd /= max(1e-9, float(np.linalg.norm(t_fwd)))
        return yc, zc, ry, rzt, rzb, t_fwd

    scales: List[mf.Manifold] = []
    # 11 dense organic-jittered overlapping rows (crisp dark shadow undercuts, tapering cleanly into cheek plates!)
    row_specs = [
        (16.5,  9,  9.0, 8.2, 2.50,  0.0),
        (23.0,  9,  9.8, 8.4, 2.50, 13.5),
        (29.5, 10,  9.4, 8.0, 2.40,  0.0),
        (36.0, 10,  8.8, 7.5, 2.25, 12.0),
        (42.2, 10,  8.2, 7.0, 2.12,  0.0),
        (48.0, 11,  7.4, 6.4, 1.98, 10.5),
        (53.4, 11,  6.6, 5.7, 1.84,  0.0),
        (58.4, 11,  5.9, 5.1, 1.68,  9.5),
        (63.0, 10,  5.2, 4.5, 1.52,  0.0),
        (67.2,  9,  4.4, 3.8, 1.36,  8.5),
    ]
    for ri, (xr, n_arc, slen, sw, sthk, aoff) in enumerate(row_specs):
        yc, zc, ry, rzt, rzb, t_fwd = _eval(xr)
        angs = np.linspace(-38.0, 218.0, n_arc) + aoff
        for ai, ang_d in enumerate(angs):
            if ang_d < -44.0 or ang_d > 224.0 or (83.0 < ang_d < 97.0):
                continue
            ang = math.radians(ang_d + 2.4 * math.sin(ri * 2.3 + ai * 1.9 + side_sign * 1.7))
            ct, st = math.cos(ang), math.sin(ang); rz = rzt if st >= 0 else rzb
            center = np.array([xr, yc + ry * 0.945 * ct, zc + rz * 0.945 * st], dtype=np.float64)
            n_out = np.array([0.0, ct / max(1.0, ry), st / max(1.0, rz)], dtype=np.float64)
            n_out -= np.dot(n_out, t_fwd) * t_fwd; n_out /= max(1e-9, float(np.linalg.norm(n_out)))
            b_side = np.cross(n_out, t_fwd); b_side /= max(1e-9, float(np.linalg.norm(b_side)))
            s_jit = 1.0 + 0.09 * math.sin(ri * 3.7 + ai * 2.9 + side_sign)
            center = center + (0.03 * (ri % 2) + 0.015 * (ai % 2)) * n_out
            scales.append(_make_single_shield_scale(center, t_fwd, n_out, b_side, slen * s_jit, sw * s_jit, sthk, lift_back=0.35))

    # 10 overlapping horizontal ventral throat/belly scutes
    for vi, xv in enumerate(np.linspace(16.5, 62.0, 10)):
        yc, zc, ry, rzt, rzb, t_fwd = _eval(float(xv))
        v_angs = np.linspace(math.radians(-132.0), math.radians(-48.0), 7)
        s_len = 6.2 - 1.2 * (vi / 9.0)
        ro = 0.008 * (vi % 2)
        sc_rings = []
        for (du, r_sc) in [(0.42 * s_len, 0.96 + ro), (0.05 * s_len, 1.07 + ro), (-0.48 * s_len, 1.13 + ro), (-0.56 * s_len, 0.98 + ro)]:
            xc = float(xv) + du * float(t_fwd[0]); yo = du * float(t_fwd[1]); zo = du * float(t_fwd[2])
            pts_arc = [(xc, yc + yo + ry * r_sc * math.cos(va), zc + zo + rzb * r_sc * math.sin(va)) for va in v_angs]
            pts_arc += [(xc, yc + yo + ry * 0.62 * math.cos(va), zc + zo + rzb * 0.62 * math.sin(va)) for va in reversed(v_angs)]
            sc_rings.append(np.asarray(pts_arc, dtype=np.float64))
        scales.append(dg.loft_rings_manifold(sc_rings, cap_ends=True, closed_loop=False, name="v6r3_belly_scute"))

    out = dg.batch_union(scales)
    return dg.mirror_x(out) if side_sign < 0 else out


def _build_pierced_allosaurus_teardrop_pommel_v6r3(talon_unit_stl: Path) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    TALL POINTED GENUINELY PIERCED OPENWORK GOTHIC DRAGON-CLAW TEARDROP POMMEL (`Z=0..58`):
      - Combines `V5_R8`'s praised tall pointed Gothic teardrop silhouette WITH real wide
        open pierced daylight windows framing a luminous faceted dark smoky-quartz crystal!
      - Uses 4 UN-VOXEL-BLUNTED Smithsonian `Allosaurus fragilis` Jurassic fossil talons
        (`0.0mm` voxel rounding!) seamlessly articulated below 4 fluted Gothic bronze knuckle
        arches converging cleanly down to `Z=0`!
    """
    talon = osc.load_stl_as_manifold(talon_unit_stl, keep_largest=True)
    # Sleek tapered Gothic wrist socket crown (`Z=47..59`) sitting above the crystal top!
    wrist = dg.revolve_profile_rz([(0, 47.0), (11.5, 47.0), (16.4, 53.0), (15.2, 59.5), (0, 59.5)], segs=24, scale_x=1.0, scale_y=0.86)
    parts = [wrist]
    for ci, ang_d in enumerate([0.0, 90.0, 180.0, 270.0]):
        ang = math.radians(ang_d); ca, sa = math.cos(ang), math.sin(ang)
        is_side = (ci in (0, 2))
        r_kn = 17.8 if is_side else 15.4
        # Slim beveled Gothic finger arch bowing gracefully outward then meeting the Allosaurus condyle at Z=38!
        p_arch = [
            (ca * 11.2, sa * 9.8, 56.5),
            (ca * (r_kn * 0.88), sa * (r_kn * 0.84), 48.0),
            (ca * r_kn, sa * (r_kn * 0.94), 38.0),
        ]
        parts.append(_sweep_beveled_ribbon_3d(p_arch, [4.2, 3.2, 3.8], [3.6, 2.8, 3.4], n_samples=12))
        # Subtle bony knuckle collar boss
        parts.append(mf.Manifold.sphere(3.6, circular_segments=12).scale([1.05, 0.95, 0.85]).translate([ca * r_kn, sa * r_kn * 0.94, 38.0]))
        # UN-VOXEL-BLUNTED Smithsonian `Allosaurus` talon translated to `(r_kn, 0, 38.5)` and rotated into quadrant!
        t_i = talon.scale([0.96 if is_side else 0.88, 0.92, 1.05 if is_side else 0.96]).translate([r_kn, 0.0, 38.5]).rotate([0.0, 0.0, ang_d])
        parts.append(t_i)

    # Tall razor-faceted double-terminated smoky-quartz crystal (`Z=4..50`) with generous daylight gaps around waist!
    gem = dg.revolve_profile_rz([
        (0.0, 4.0), (7.8, 15.0), (13.6, 26.5), (14.4, 34.5), (10.2, 43.5), (0.0, 50.5)
    ], segs=8)
    return dg.batch_union(parts), gem


def _build_v6r3_engraved_dagger_blade(w_fn, z_start: float = 196.0, z_tip: float = 472.0) -> mf.Manifold:
    """
    472mm sleek needle-spearpoint forged dark-steel blade with **WIDE GRACEFUL PAIRED
    RECESSED BAROQUE ACANTHUS SCROLLWORK** cleanly engraved across the flared ricasso
    wings (kills tiny floating `d`-scratches AND kills bulbous CAD chevron shields!).
    """
    zs_bl = np.linspace(z_start, z_tip, 108)

    def _hw_ht(zf: float) -> Tuple[float, float]:
        if zf < 222.0:
            hw = 18.6 + 0.14 * (zf - z_start)
        elif zf < 242.0:
            u = (zf - 222.0) / 20.0
            hw = 22.2 + 7.2 * (u ** 1.28)
        elif zf < 266.0:
            u = (zf - 242.0) / 24.0
            hw = 29.4 - 8.6 * (u ** 0.74)
        else:
            z_map = 266.0 + (zf - 266.0) * ((460.0 - 266.0) / (z_tip - 266.0))
            hw = max(0.42, 0.48 * w_fn(z_map))
        if zf > z_tip - 16.0:
            u_t = max(0.0, (z_tip - zf) / 16.0)
            hw = max(0.30, hw * (u_t ** 0.80))
        s = (zf - z_start) / (z_tip - z_start)
        ht = 9.4 * (1.0 - 0.74 * (s ** 1.12)) + 0.72
        return hw, ht

    rings_bl = []
    for z in zs_bl:
        zf = float(z); hw, ht = _hw_ht(zf)
        et = min(0.48, ht * 0.42)
        fu = (math.sin(math.pi * (zf - 248.0) / 166.0) ** 0.95) if 248.0 <= zf <= 414.0 else 0.0
        x_sh, x_in, x_mid = 0.35 * hw, 0.22 * hw, 0.08 * hw
        y_sh = ht * (1.0 - 0.28 * (x_sh / max(1.0, hw)))
        y_tr = max(1.4, y_sh - 0.42 * ht * fu)
        y_ctr = max(y_tr + 0.36, ht * (1.0 - 0.12 * fu))
        pts_2d = np.array([
            ( hw, 0.0), ( hw*0.95, et), ( x_sh, y_sh), ( x_in, y_tr), ( x_mid, y_tr), (0.0, y_ctr),
            (-x_mid, y_tr), (-x_in, y_tr), (-x_sh, y_sh), (-hw*0.95, et), (-hw, 0.0),
            (-hw*0.95,-et), (-x_sh,-y_sh), (-x_in,-y_tr), (-x_mid,-y_tr), (0.0,-y_ctr),
            ( x_mid,-y_tr), ( x_in,-y_tr), ( x_sh,-y_sh), ( hw*0.95,-et),
        ], dtype=np.float64)
        rings_bl.append(np.column_stack([pts_2d[:, 0], pts_2d[:, 1], np.full(len(pts_2d), zf)]))

    blade = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade_v6r3")

    def _by(x_abs: float, zf: float) -> float:
        hw, ht = _hw_ht(zf)
        t = min(0.90, x_abs / max(1.0, hw))
        return max(1.8, ht * (1.0 - 0.74 * t))

    # Wide graceful Baroque filigree border & double spiral acanthus curls engraved deeply into ricasso cheeks (`Z=208..258`)!
    cuts = []
    for sx in (+1.0, -1.0):
        # 1. Outer sweeping gothic frame line following the flared ricasso silhouette!
        xz_b = [(5.0, 208.0), (12.5, 218.0), (20.5, 232.0), (23.2, 241.0), (16.5, 249.0), (9.5, 258.0)]
        cuts.append(osc.sweep_ribbed_tapered_tube([(sx*x, _by(x,z)+0.35, z) for (x,z) in xz_b], [1.15,1.25,1.30,1.20,1.10,0.80], n_samples=22, n_circ=8))
        # 2. Inner coiled acanthus volute nestled right inside the ricasso flare!
        xz_v1 = [(19.5, 237.0), (15.0, 241.0), (11.5, 236.5), (13.8, 232.5), (16.8, 234.5)]
        cuts.append(osc.sweep_ribbed_tapered_tube([(sx*x, _by(x,z)+0.35, z) for (x,z) in xz_v1], [1.10,1.05,0.95,0.85,0.72], n_samples=16, n_circ=8))
        # 3. Lower counter-spiral rising gracefully from the central bronze langet!
        xz_v2 = [(7.5, 216.0), (13.0, 224.0), (10.5, 229.0), (7.0, 226.0)]
        cuts.append(osc.sweep_ribbed_tapered_tube([(sx*x, _by(x,z)+0.35, z) for (x,z) in xz_v2], [1.00,0.95,0.85,0.70], n_samples=12, n_circ=8))
    all_cuts = cuts + [dg.mirror_y(c) for c in cuts]
    return dg.batch_diff(blade, all_cuts)


def build_o1_v6r3_prop(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    from v4_foundry import _load_bp_width
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    # 1. DRAMATICALLY S-ARCHED ASYMMETRIC DRAGONS + 260+ RAZOR-CRISP POST-VOXEL ANALYTICAL SCALES + RECURVED FANGS!
    d_r_raw = osc.load_stl_as_manifold(comp_dir / "v6r3_dragon_head_right.stl", keep_largest=True)
    d_l_raw = osc.load_stl_as_manifold(comp_dir / "v6r3_dragon_head_left.stl", keep_largest=True)
    sc_r = _build_o1_v6r3_postvoxel_scales(+1.0)
    sc_l = _build_o1_v6r3_postvoxel_scales(-1.0)

    def _add_fangs(head: mf.Manifold, scales: mf.Manifold, sx: float, dz: float, jdrop: float, yc: float) -> mf.Manifold:
        fs = [head, scales]
        for sy in (+1.0, -1.0):
            fs.append(osc.build_analytical_fang((sx * 114.2, yc + sy * 4.2, 189.8 + dz), (sx * 0.04, 0, -1), 11.4, 1.72, curve_dir=(-sx, 0, 0), curve_amt=2.2))
            fs.append(osc.build_analytical_fang((sx * 105.0, yc + sy * 5.0, 190.2 + dz), (-sx * 0.04, 0, -1),  8.2, 1.40, curve_dir=(-sx, 0, 0), curve_amt=1.4))
            fs.append(osc.build_analytical_fang((sx *  96.0, yc + sy * 5.6, 190.6 + dz), (-sx * 0.06, 0, -1),  6.3, 1.18))
            fs.append(osc.build_analytical_fang((sx *  88.0, yc + sy * 5.8, 191.0 + dz), (-sx * 0.08, 0, -1),  5.0, 1.04))
            fs.append(osc.build_analytical_fang((sx * 106.5, yc + sy * 3.2, 174.6 + dz + jdrop), (sx * 0.30, 0, 0.95), 9.6, 1.54, curve_dir=(-sx, 0, 0), curve_amt=1.8))
            fs.append(osc.build_analytical_fang((sx *  97.0, yc + sy * 4.2, 175.8 + dz + jdrop * 0.8), (sx * 0.24, 0, 0.97), 6.6, 1.20))
            fs.append(osc.build_analytical_fang((sx *  88.5, yc + sy * 4.8, 177.6 + dz + jdrop * 0.5), (sx * 0.20, 0, 0.98), 5.2, 1.05))
        return dg.batch_union(fs)

    dragon_r = _add_fangs(d_r_raw, sc_r, +1.0, 0.0,  0.0, -3.4)
    dragon_l = _add_fangs(d_l_raw, sc_l, -1.0, 9.5, -5.0,  5.2)

    # 2. TALL POINTED GENUINELY PIERCED OPENWORK `ALLOSAURUS` TEARDROP POMMEL + SMOKY QUARTZ CRYSTAL!
    claws, gem = _build_pierced_allosaurus_teardrop_pommel_v6r3(comp_dir / "v6r3_allosaurus_talon_unit.stl")
    col_bot = _rounded_rope_dagger_collar_v6r2(59.0, rx=16.6, ry=14.0, half_h=8.2)
    col_top = _rounded_rope_dagger_collar_v6r2(154.5, rx=19.0, ry=16.0, half_h=8.6)
    tang = dg.revolve_profile_rz([(0, 44), (11.0, 44), (12.2, 208), (0, 208)], segs=24, scale_x=1.0, scale_y=0.72)

    # 3. RAZOR-TAUT ANALYTICAL SKIVED 34° CROSS-WRAPPED LEATHER GRIP (PROVEN 2–0 WINNER OVER PUFFY FONDANT!) + SUBTLE TINY BRASS TACKS!
    rx_fn = lambda s: 14.8 + 4.4 * math.sin(math.pi * s) + 1.4 * max(0.0, (s - 0.68) / 0.32)
    ry_fn = lambda s: 12.2 + 3.4 * math.sin(math.pi * s) + 1.0 * max(0.0, (s - 0.68) / 0.32)
    grip = build_taut_skived_leather_grip(64.5, 148.5, rx_fn, ry_fn, style="crisscross", n_turns=1.18, n_starts=3, strap_w=8.4, strap_thk=1.60, seed=11)
    grip_tacks = [
        osc.build_analytical_dome_rivet(0.0, ry_fn((float(zr)-64.5)/84.0) + 1.25, float(zr), sy=sy, radius=1.35, height=1.15, segs=10)
        for zr in np.linspace(76.0, 136.0, 5) for sy in (+1.0, -1.0)
    ]

    # 4. RAZOR-CRISP KNIFE-EDGE STEPPED FLAT OCTAGONAL BRONZE MEDALLION (KILLS MUSHY COG!)
    zc_hub = 183.0
    hub_outer = dg.revolve_profile_rz([
        (0, -17.6), (21.6, -17.6), (26.6, -12.6), (26.6, 12.6), (21.6, 17.6), (0, 17.6),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_rec = dg.revolve_profile_rz([
        (0, 14.2), (18.4, 14.2), (19.6, 21.0), (0, 21.0),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    # Clean sharp-beveled flat raised inner octagonal shield plate + delicate recessed hairline octagonal groove!
    hub_inner = dg.revolve_profile_rz([
        (0, -18.4), (13.4, -18.4), (16.0, -15.8), (16.0, 15.8), (13.4, 18.4), (0, 18.4),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_inner_rec = dg.revolve_profile_rz([
        (0, 17.2), (10.4, 17.2), (11.2, 20.0), (0, 20.0),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_plate = dg.revolve_profile_rz([
        (0, -18.3), (8.2, -18.3), (9.6, -16.8), (9.6, 16.8), (8.2, 18.3), (0, 18.3),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_orn = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        for sy in (+1.0, -1.0):
            hub_orn.append(_sweep_beveled_ribbon_3d(
                [(15.8 * math.cos(ang), sy * 15.8, zc_hub + 15.8 * math.sin(ang)),
                 (22.2 * math.cos(ang), sy * 17.0, zc_hub + 22.2 * math.sin(ang))],
                [1.8, 1.8], [1.6, 1.6], n_samples=4,
            ))
    hub_shell = dg.batch_union([
        dg.batch_diff(hub_outer, [hub_rec, dg.mirror_y(hub_rec)]),
        dg.batch_diff(hub_inner, [hub_inner_rec, dg.mirror_y(hub_inner_rec)]),
        hub_plate, *hub_orn,
    ])
    # Sleek tapered bronze langet crown hugging smoothly onto blade root!
    hub_finial = dg.make_beveled_xz_cutter([(-15.0, 195.0), (15.0, 195.0), (0.0, 216.0)], half_depth_y=10.8, bevel_out=-1.6, bevel_y=2.0)

    # 5. 472MM DARK-FORGED SATIN STEEL BLADE W/ WIDE PAIRED BAROQUE RICASSO SCROLL ENGRAVING!
    blade = _build_v6r3_engraved_dagger_blade(w_fn, z_start=196.0, z_tip=472.0)

    bronze_grp = dg.batch_union([dragon_r, dragon_l, claws, col_bot, col_top, hub_shell, hub_finial, *grip_tacks, tang])
    mono = osc.fuse_organic_with_forged_metal(
        [dragon_r, dragon_l, claws],
        [gem, tang, grip, *grip_tacks, col_bot, col_top, hub_shell, hub_finial, blade],
    )
    parts = {
        "bronze_guard_pommel": ("weathered_olive_bronze", bronze_grp, 32.0),
        "dark_leather_grip": ("oiled_saddlery_leather", grip, 32.0),
        "steel_blade": ("forged_satin_steel_o1", blade, 16.0),
        "obsidian_gem": ("smoked_quartz_luminous", gem, 12.0),
    }
    return mono, parts


# ==============================================================================
# 2. O2 V6_R3: THREE DISTINCT CAST-BRONZE COLLARS + GOLDILOCKS `0.42mm` FORGED
#    IRON + THICK CROSS-BOUND LEATHER + ELONGATED PREDATORY DIREWOLF POMMEL!
# ==============================================================================
def _build_distinct_o2_pommel_collar(zc: float = 141.0, rx: float = 25.6, ry: float = 22.4, half_h: float = 12.0) -> mf.Manifold:
    """Lower O2 Pommel Socket Ferrule: compact stepped cast-bronze collar w/ 12 bold hand-peened dome rivets & double beaded moldings!"""
    sy = ry / max(1e-4, rx)
    prof = [
        (0, -half_h), (rx*0.92, -half_h), (rx*1.16, -half_h+2.0), (rx*1.16, -half_h+5.0),
        (rx*1.04, -half_h+6.5), (rx*1.04, half_h-6.5),
        (rx*1.16, half_h-5.0), (rx*1.16, half_h-2.0), (rx*0.94, half_h), (0, half_h),
    ]
    core = dg.revolve_profile_rz(prof, segs=44, scale_x=1.0, scale_y=sy).translate([0, 0, zc])
    parts = [core]
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        parts.append(mf.Manifold.sphere(2.35, circular_segments=10).translate([rx*1.14*math.cos(ang), ry*1.14*math.sin(ang), zc]))
    return dg.batch_union(parts)


def _build_distinct_o2_top_bolster_collar(zc: float = 463.0, rx: float = 29.0, ry: float = 25.2, half_h: float = 20.5) -> mf.Manifold:
    """Upper O2 Hammer-Neck Bolster Collar: heavy flared Viking yoke w/ braided center band & 4 riveted bronze langet straps gripping the hammer head!"""
    sy = ry / max(1e-4, rx)
    prof = [
        (0, -half_h), (rx*0.92, -half_h), (rx*1.16, -half_h+2.2), (rx*1.16, -half_h+5.2),
        (rx*1.02, -half_h+6.8), (rx*1.08, half_h-7.5),
        (rx*1.28, half_h-2.5), (rx*1.34, half_h+2.0), (rx*1.18, half_h+6.0), (0, half_h+6.0),
    ]
    core = dg.revolve_profile_rz(prof, segs=44, scale_x=1.0, scale_y=sy).translate([0, 0, zc])
    parts = [core, _build_rounded_norse_basketweave_collar_v6r2(zc - 2.0, rx=rx*1.02, ry=ry*1.02, half_h=12.5, n_waves=6, tube_r=1.85)]
    for k in range(4):
        ang = math.radians(k * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        pts_l = [
            (rx*1.14*ca, ry*1.14*sa, zc - half_h + 2.0),
            (rx*1.14*ca, ry*1.14*sa, zc),
            (rx*1.30*ca, ry*1.30*sa, zc + half_h - 1.5),
            (rx*1.38*ca, ry*1.38*sa, zc + half_h + 15.0),
        ]
        parts.append(_sweep_beveled_ribbon_3d(pts_l, [6.2, 5.4, 6.8, 4.6], [3.0, 2.6, 3.2, 2.2], n_samples=12))
        for dz in (-half_h + 4.0, half_h - 1.5, half_h + 9.0):
            rr = 1.18 if dz < 4 else (1.34 if dz < half_h + 2 else 1.42)
            parts.append(mf.Manifold.sphere(2.4, circular_segments=10).translate([rx*rr*ca, ry*rr*sa, zc + dz]))
    return dg.batch_union(parts)


def _build_stout_bolstered_spear_spike_v6r3() -> mf.Manifold:
    """Broad-bolstered forged medieval armor-piercing spearhead crown spike seated cleanly on hammer roof (`Z=600..704`)."""
    # Wide flared square forged bolster skirt embracing hammer crown seamlessly (kills un-flared pyramid!)
    bolster = dg.revolve_profile_rz([
        (0.0, 598.0), (40.0, 598.0), (36.5, 608.0), (30.0, 616.0), (24.5, 623.0), (21.5, 628.0), (0.0, 628.0)
    ], segs=4).rotate([0.0, 0.0, 45.0])
    zs = np.linspace(622.0, 704.0, 28)
    rings = []
    for z in zs:
        s = (float(z) - 622.0) / 82.0
        flare = 1.0 + 0.28 * math.exp(-((s - 0.19) / 0.15) ** 2)
        rx = max(0.35, 24.5 * flare * ((1.0 - s) ** 0.92))
        ry = max(0.35, 20.8 * flare * ((1.0 - s) ** 0.92))
        hc = 0.44
        rings.append(np.array([
            ( rx, 0.0, z), ( rx * hc,  ry * hc, z), (0.0,  ry, z), (-rx * hc,  ry * hc, z),
            (-rx, 0.0, z), (-rx * hc, -ry * hc, z), (0.0, -ry, z), ( rx * hc, -ry * hc, z),
        ], dtype=np.float64))
    return dg.batch_union([bolster, dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name="v6r3_bolster_spike")])


def build_o2_v6r3_prop(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    # 1. ELONGATED PREDATORY `Canis dirus` DIREWOLF POMMEL (broad pelage flows + flaring cupped ears!) + ALIGNED FANGS!
    w_head = osc.load_stl_as_manifold(comp_dir / "v6r3_fenrir_wolf_pommel.stl", keep_largest=True)
    w_fangs = []
    for sx in (+1.0, -1.0):
        lip_z = 1.8 if sx < 0 else 0.0
        # Seated precisely beneath elongated `Y=-64.8mm` predatory snout & `Y=-52.5mm` lower mandible!
        w_fangs.append(osc.build_analytical_fang((sx * 8.2, -51.0, 55.2 + lip_z), (0, 0.16, -1), 16.0, 2.45, curve_dir=(0, -1, 0), curve_amt=2.3))
        w_fangs.append(osc.build_analytical_fang((sx * 7.0, -45.8, 27.2), (0, -0.10, 1), 12.6, 2.02, curve_dir=(0, -1, 0), curve_amt=1.6))
        for ix in (2.1, 4.8):
            w_fangs.append(osc.build_analytical_fang((sx * ix, -53.8, 54.6 + lip_z * 0.6), (0, 0.05, -1), 6.5, 1.12))
            w_fangs.append(osc.build_analytical_fang((sx * ix, -47.6, 27.0), (0, -0.05, 1), 5.3, 1.00))
    wolf_pom = dg.batch_union([w_head, *w_fangs]).rotate([0.0, 0.0, 3.5])

    # 2. THREE VISIBLY DISTINCT CAST-BRONZE SHAFT COLLARS (kills copy-pasted collars 100%!)
    col_bot = _build_distinct_o2_pommel_collar(141.0, rx=25.6, ry=22.4, half_h=12.0)
    col_mid = _build_rounded_norse_basketweave_collar_v6r2(308.0, rx=27.4, ry=23.6, half_h=16.5, n_waves=5, tube_r=2.25)
    col_top = _build_distinct_o2_top_bolster_collar(463.0, rx=28.8, ry=25.0, half_h=20.0)

    # 3. THICK PHYSICALLY OVERLAPPING ANALYTICAL CROSS-BOUND LEATHER STRAPS (kills incised spiral lines!) + CLEAN SPLIT-ASH SHAFT!
    haft_core = dg.revolve_profile_rz([(0, 108), (23.6, 108), (23.6, 496), (0, 496)], segs=36, scale_x=1.0, scale_y=0.88)
    grip_wrap = build_taut_skived_leather_grip(
        151.0, 294.0,
        rx_fn=lambda s: 25.0 + 1.8 * math.sin(math.pi * s),
        ry_fn=lambda s: 21.8 + 1.5 * math.sin(math.pi * s),
        style="crisscross", n_turns=1.45, n_starts=3, strap_w=10.5, strap_thk=1.85, seed=23,
    )
    oak_mid = osc.load_stl_as_manifold(comp_dir / "v6r2_o2_oak_shaft.stl", keep_largest=True)

    # 4. GOLDILOCKS `0.42mm` FORGED IRON HEAD + ARCHED CONTINUOUS BRONZE CASING + ASYMMETRIC FLOWING WOLF RELIEFS!
    zc_h = 551.0
    bronze_orn = []
    for sy in (+1.0, -1.0):
        # Gently arched concept-faithful upper & lower bronze hammer cornices!
        bronze_orn.append(_sweep_beveled_ribbon_3d(
            [(-128.0, sy*47.4, 608.0), (-64.0, sy*48.0, 605.0), (0.0, sy*48.4, 602.0), (64.0, sy*48.0, 605.0), (128.0, sy*47.4, 608.0)],
            [3.6, 3.8, 4.2, 3.8, 3.6], [2.6, 2.8, 3.0, 2.8, 2.6], n_samples=14,
        ))
        bronze_orn.append(_sweep_beveled_ribbon_3d(
            [(-128.0, sy*47.4, 494.0), (-64.0, sy*48.0, 497.0), (0.0, sy*48.4, 500.0), (64.0, sy*48.0, 497.0), (128.0, sy*47.4, 494.0)],
            [3.6, 3.8, 4.2, 3.8, 3.6], [2.6, 2.8, 3.0, 2.8, 2.6], n_samples=14,
        ))
        bronze_orn.append(_sweep_beveled_ribbon_3d([(0.0, sy*48.4, 496.0), (0.0, sy*48.4, 606.0)], [11.0, 11.0], [2.8, 2.8], n_samples=4))

    for sx in (+1.0, -1.0):
        x0_p, x1_p = (17.5, 84.5) if sx > 0 else (-84.5, -17.5)
        xb0, xb1 = (89.0, 127.5) if sx > 0 else (-127.5, -89.0)
        for sy in (+1.0, -1.0):
            pts_f = [(x0_p, sy*47.4, 499.0), (x1_p, sy*47.4, 499.0), (x1_p, sy*47.4, 603.0), (x0_p, sy*47.4, 603.0)]
            pts_f2 = [(x0_p + 3.2*sx, sy*45.8, 503.0), (x1_p - 3.2*sx, sy*45.8, 503.0), (x1_p - 3.2*sx, sy*45.8, 599.0), (x0_p + 3.2*sx, sy*45.8, 599.0)]
            for e_i in range(4):
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f[e_i], pts_f[(e_i+1)%4]], [3.0, 3.0], [2.5, 2.5], n_samples=4))
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f2[e_i], pts_f2[(e_i+1)%4]], [1.7, 1.7], [1.5, 1.5], n_samples=4))
            # Thick domed 3-strand Borre/Ringerike deeply-undercut Celtic interlace panel!
            bronze_orn.append(v3m.build_chiseled_dwarven_plait_panel(
                xb0 + 1.5, xb1 - 1.5, z_center=zc_h, half_h=54.0, y_base=44.8, sy=sy,
                n_strands=3, n_cycles=1.8, weave_amp_mm=3.2, ribbon_w=5.6, ribbon_thk=4.2,
                profile="single_chased_channel", orientation="vertical", add_frame_and_rivets=True,
            ))
            for rx, rz in ((x0_p + 2.8*sx, 504.0), (x1_p - 2.8*sx, 504.0), (x1_p - 2.8*sx, 598.0), (x0_p + 2.8*sx, 598.0)):
                bronze_orn.append(osc.build_analytical_dome_rivet(rx, 48.0, rz, sy=sy, radius=3.0, height=2.6, segs=10))

    forged_block = osc.load_stl_as_manifold(comp_dir / "v6r3_forged_hammer_steel.stl", keep_largest=True)
    crisp_spike = _build_stout_bolstered_spear_spike_v6r3()

    # ASYMMETRIC INWARD-FACING CHASED FLOWING NORSE WOLF MEDALLIONS (R & L subtly distinct!)
    wm_r = osc.load_stl_as_manifold(comp_dir / "v6r3_wolf_med_right.stl", keep_largest=True)
    wm_l = osc.load_stl_as_manifold(comp_dir / "v6r3_wolf_med_left.stl", keep_largest=True)
    med_fr = dg.mirror_x(wm_r.translate([-50.5, 0.0, 0.0])).translate([51.0, -0.3, 0.0])
    med_fl = wm_l.translate([-50.5, 0.0, 0.0]).translate([-51.0, -0.3, 0.0])
    wolf_meds = [med_fr, med_fl, dg.mirror_y(med_fr), dg.mirror_y(med_fl)]

    bronze_grp = dg.batch_union([wolf_pom, *wolf_meds, col_bot, col_mid, col_top, *bronze_orn])
    mono = osc.fuse_organic_with_forged_metal(
        [wolf_pom, *wolf_meds, forged_block, oak_mid],
        [crisp_spike, grip_wrap, col_bot, col_mid, col_top, haft_core, *bronze_orn],
    )
    parts = {
        "forged_steel_head": ("weathered_forged_iron_o2", forged_block, 24.0),
        "crisp_steel_spike": ("weathered_forged_iron_o2", crisp_spike, 14.0),
        "bronze_wolf_fittings": ("norse_burnished_pewter_bronze", bronze_grp, 36.0),
        "dark_oak_shaft": ("charred_ash_wood", dg.batch_union([haft_core, oak_mid]), 36.0),
        "dark_leather_grip": ("viking_charcoal_leather", grip_wrap, 34.0),
    }
    return mono, parts


# ==============================================================================
# 3. O3 V6_R3: ZERO-BLUNTING RAW SMITHSONIAN DEER SKULL + SLEEK GOTHIC-ARCHED
#    RIVETED DRUID FERRULE + 34° X-LACED LEATHER + SINGLE STOUT EMERALD CRYSTAL!
# ==============================================================================
def _build_single_stout_emerald_v6r3() -> mf.Manifold:
    """
    SINGLE bold razor-faceted asymmetric raw hexagonal emerald quartz crystal (`Z=338..425`, `r_max=19.8mm`)
    — ZERO secondary twin vertical rib (kills "ribbed seed pod/pickle" critique 100%!!).
    """
    angs = np.radians([8.0, 66.0, 129.0, 186.0, 248.0, 306.0])
    r_w = np.array([1.06, 0.92, 1.05, 0.94, 1.07, 0.95])
    st = [
        (338.0,  0.40,  0.3,  0.0),
        (354.5, 16.40,  0.2, -0.2),
        (366.5, 19.80,  0.0, -0.2),
        (388.0, 19.60, -0.2, -0.1),
        (401.5, 17.80, -0.4,  0.1),
        (412.5, 13.80, -0.6,  0.2),
        (425.5,  0.40, -0.8,  0.3),
    ]
    rings = [np.column_stack([ox + (r * r_w) * np.cos(angs), oy + (r * r_w) * np.sin(angs), np.full(6, z)]) for (z, r, ox, oy) in st]
    return dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name="single_stout_emerald_v6r3")


def _build_v6r3_sleek_druid_ferrule() -> mf.Manifold:
    """
    TRANSPLANTED `V6_R1` SENIOR-PRO-PRAISED SLEEK GOTHIC-ARCHED RIVETED BRONZE DRUID FERRULE
    (`Z=90..154`) — ZERO blocky `[X][X]` tiles, ZERO clunky dangling U-loop hooks!
    Seats the ZERO-BLUNTING Smithsonian deer skull snout directly & seamlessly into a
    tapered riveted bronze socket cup!
    """
    prof = [
        (0.0,  90.0), (22.0,  90.0), (25.6,  92.5), (25.8,  99.5), (23.4, 101.2),
        (23.8, 118.0), (24.6, 135.5), (27.4, 137.8), (27.6, 146.0), (24.0, 151.0), (18.5, 154.5), (0.0, 154.5),
    ]
    base = dg.revolve_profile_rz(prof, segs=32)
    cuts, orn = [], []
    # 4 sleek Gothic pointed-arch recessed panels with delicate chased botanical stems (Senior Pro's praised V6_R1 style!)
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        ca, sa = math.cos(ang), math.sin(ang); tx, ty = -sa, ca
        p_arch = [
            (23.2 * ca - 6.8 * tx, 23.2 * sa - 6.8 * ty, 105.0),
            (23.8 * ca - 5.6 * tx, 23.8 * sa - 5.6 * ty, 125.0),
            (24.6 * ca,            24.6 * sa,            133.0),
            (23.8 * ca + 5.6 * tx, 23.8 * sa + 5.6 * ty, 125.0),
            (23.2 * ca + 6.8 * tx, 23.2 * sa + 6.8 * ty, 105.0),
        ]
        cuts.append(osc.sweep_ribbed_tapered_tube(p_arch, [1.25, 1.35, 1.45, 1.35, 1.25], n_samples=14, n_circ=8))
        p_st = [
            (23.4 * ca, 23.4 * sa, 104.0),
            (24.2 * ca + 1.8 * tx, 24.2 * sa + 1.8 * ty, 118.0),
            (24.6 * ca - 1.4 * tx, 24.6 * sa - 1.4 * ty, 129.5),
        ]
        orn.append(_sweep_beveled_ribbon_3d(p_st, [1.6, 1.9, 1.2], [1.4, 1.7, 1.1], n_samples=10))
    for k in range(4):
        ang = math.radians(k * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        orn.append(_sweep_beveled_ribbon_3d(
            [(24.6 * ca, 24.6 * sa, 93.0), (24.4 * ca, 24.4 * sa, 118.5), (26.4 * ca, 26.4 * sa, 145.5)],
            [3.8, 3.4, 4.0], [2.0, 1.8, 2.2], n_samples=10,
        ))
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        ca, sa = math.cos(ang), math.sin(ang)
        orn.append(mf.Manifold.sphere(1.85, circular_segments=10).translate([26.2 * ca, 26.2 * sa, 96.0]))
        orn.append(mf.Manifold.sphere(2.00, circular_segments=10).translate([28.0 * ca, 28.0 * sa, 142.0]))

    # Flush tapered bronze chalice cup + subtle slim cheek-hugging bronze clasps embracing the Smithsonian maxilla seamlessly (ZERO chunky hook prongs!)
    cup_seat = dg.revolve_profile_rz([(0, 145), (21.0, 145), (17.2, 156), (13.2, 167), (0, 167)], segs=24).translate([0.0, 4.5, 0.0])
    for sx in (+1.0, -1.0):
        orn.append(_sweep_beveled_ribbon_3d(
            [(sx * 14.8, 2.0, 146.0), (sx * 19.6, 2.5, 162.0), (sx * 22.8, 4.0, 178.0), (sx * 19.0, 6.0, 194.0)],
            [3.2, 2.6, 2.0, 1.0], [2.4, 2.0, 1.6, 0.9], n_samples=14,
        ))
        orn.append(_sweep_beveled_ribbon_3d(
            [(sx * 11.5, 12.5, 146.0), (sx * 16.0, 16.0, 178.0), (sx * 14.5, 16.0, 210.0)],
            [3.2, 2.6, 1.6], [2.6, 2.2, 1.4], n_samples=12,
        ))
    return dg.batch_union([dg.batch_diff(base, cuts), *orn, cup_seat])


def build_o3_v6r3_prop(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    # ZERO-BLUNTING RAW SMITHSONIAN CC0 DEER SKULL + CLEAN PEDICLES UNIONED DIRECTLY IN MANIFOLD3D!
    skull_raw = osc.load_stl_as_manifold(comp_dir / "v6r3_stag_skull.stl", keep_largest=True)
    pedicles = osc.load_stl_as_manifold(comp_dir / "v6r3_stag_pedicles.stl", keep_largest=False)
    skull = dg.batch_union([skull_raw, pedicles])

    antlers = osc.load_stl_as_manifold(comp_dir / "v6r3_stag_antlers.stl", keep_largest=False)
    vines = osc.load_stl_as_manifold(comp_dir / "v6r3_druid_vines.stl", keep_largest=False)
    oak = osc.load_stl_as_manifold(comp_dir / "v6r2_o3_oak_shaft.stl", keep_largest=True)

    # DEEP CRISP ANALYTICAL 34° OVERLAPPING X-LACED LEATHER GRIP (Senior Pro explicitly requested transplanting crisp X-lacing onto V6_R2's upper sculpt!)
    leather = build_taut_skived_leather_grip(
        22.0, 92.0,
        rx_fn=lambda s: 20.6 + 0.7 * math.sin(math.pi * s),
        ry_fn=lambda s: 20.6 + 0.7 * math.sin(math.pi * s),
        style="crisscross", n_turns=0.95, n_starts=3, strap_w=9.2, strap_thk=1.68, seed=47,
    )
    ferrule = _build_v6r3_sleek_druid_ferrule()
    crystal = _build_single_stout_emerald_v6r3()

    bronze_grp = dg.batch_union([ferrule, vines])
    mono = osc.fuse_organic_with_forged_metal(
        [skull, antlers, vines, oak],
        [leather, ferrule, crystal],
    )
    parts = {
        "smithsonian_deer_skull": ("aged_museum_bone_warm_sepia", skull, 38.0),
        "wild_stag_antlers": ("aged_antler_gradient", antlers, 38.0),
        "bronze_cuff_vines": ("dark_druid_iron_bronze", bronze_grp, 36.0),
        "dark_oak_shaft": ("charred_ash_wood", oak, 36.0),
        "dark_leather_grip": ("druid_rustic_leather", leather, 34.0),
        "emerald_crystal": ("luminous_moss_emerald_quartz", crystal, 12.0),
    }
    return mono, parts


# ==============================================================================
# 4. V6_R3 COLLECTOR PBR + 100% HONEST NEUTRAL MATTE CLAY RENDERER
# ==============================================================================
def _v6r3_blender_render_source() -> str:
    return r'''
import json, math, sys, bpy, mathutils

def make_mat(kind):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 16.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    def add_micro_roughness(base_r, var_r, scale=0.14, stretch_z=1.0):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale * stretch_z)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1.0
        ns.inputs["Detail"].default_value = 6.0
        ns.inputs["Roughness"].default_value = 0.65
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = max(0.05, base_r - var_r)
        mr.inputs["To Max"].default_value = min(0.95, base_r + var_r)
        nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if kind == "weathered_olive_bronze":
        ao.inputs["Distance"].default_value = 18.0
        mix.inputs["A"].default_value = (0.026, 0.020, 0.013, 1.0)
        mix.inputs["B"].default_value = (0.42, 0.34, 0.19, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.85
        add_micro_roughness(0.37, 0.07, scale=0.14)
    elif kind == "dark_druid_iron_bronze":
        ao.inputs["Distance"].default_value = 18.0
        mix.inputs["A"].default_value = (0.024, 0.017, 0.011, 1.0)
        mix.inputs["B"].default_value = (0.30, 0.22, 0.13, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.82
        add_micro_roughness(0.43, 0.07, scale=0.14)
    elif kind == "norse_burnished_pewter_bronze":
        # Lifted warm antique pewter-gold crests so hammer head wolf plaques POP cleanly against hammered iron!
        ao.inputs["Distance"].default_value = 18.0
        mix.inputs["A"].default_value = (0.036, 0.029, 0.021, 1.0)
        mix.inputs["B"].default_value = (0.48, 0.40, 0.27, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.86
        add_micro_roughness(0.36, 0.06, scale=0.12)
    elif kind == "forged_satin_steel_o1":
        # Brooding oil-quenched hand-forged carbon steel w/ crisp bevel contrast & ZERO mirror chrome stripes!
        ao.inputs["Distance"].default_value = 18.0
        mix.inputs["A"].default_value = (0.018, 0.020, 0.024, 1.0)
        mix.inputs["B"].default_value = (0.20, 0.21, 0.23, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.83
        add_micro_roughness(0.44, 0.07, scale=0.18, stretch_z=0.12)
    elif kind == "weathered_forged_iron_o2":
        # Ancient hand-forged weathered Norse steel w/ crisp burnished edge sheen (kills flat black plastic!)
        ao.inputs["Distance"].default_value = 20.0
        mix.inputs["A"].default_value = (0.024, 0.027, 0.032, 1.0)
        mix.inputs["B"].default_value = (0.28, 0.30, 0.33, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.85
        add_micro_roughness(0.39, 0.07, scale=0.14)
    elif kind == "aged_museum_bone_warm_sepia":
        # Deeply stained warm tea-and-sepia museum osteology bone (rich dark sepia in real Smithsonian orbits, fenestrae, & sutures!)
        ao.inputs["Distance"].default_value = 26.0
        mix.inputs["A"].default_value = (0.055, 0.030, 0.012, 1.0)
        mix.inputs["B"].default_value = (0.72, 0.61, 0.41, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.01
        add_micro_roughness(0.46, 0.09, scale=0.12)
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.06
    elif kind == "aged_antler_gradient":
        ao.inputs["Distance"].default_value = 24.0
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        mrz = nt.nodes.new("ShaderNodeMapRange")
        mrz.inputs["From Min"].default_value = 295.0
        mrz.inputs["From Max"].default_value = 540.0
        mrz.inputs["To Min"].default_value = 0.0
        mrz.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Z"], mrz.inputs["Value"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.11, 0.065, 0.032, 1.0)
        e_mid = ramp.color_ramp.elements.new(0.48)
        e_mid.color = (0.30, 0.20, 0.105, 1.0)
        ramp.color_ramp.elements[1].position = 0.92
        ramp.color_ramp.elements[1].color = (0.74, 0.64, 0.45, 1.0)
        nt.links.new(mrz.outputs["Result"], ramp.inputs["Fac"])
        mix.inputs["A"].default_value = (0.040, 0.022, 0.010, 1.0)
        nt.links.new(ramp.outputs["Color"], mix.inputs["B"])
        bsdf.inputs["Metallic"].default_value = 0.01
        add_micro_roughness(0.47, 0.08, scale=0.12)
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.05
    elif kind == "charred_ash_wood":
        mix.inputs["A"].default_value = (0.014, 0.010, 0.007, 1.0)
        mix.inputs["B"].default_value = (0.088, 0.062, 0.039, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.66, 0.07, scale=0.16, stretch_z=0.12)
    elif kind == "oiled_saddlery_leather":
        mix.inputs["A"].default_value = (0.015, 0.008, 0.004, 1.0)
        mix.inputs["B"].default_value = (0.100, 0.048, 0.023, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.49, 0.08, scale=0.22)
    elif kind == "druid_rustic_leather":
        mix.inputs["A"].default_value = (0.018, 0.010, 0.005, 1.0)
        mix.inputs["B"].default_value = (0.118, 0.064, 0.030, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.55, 0.09, scale=0.20)
    elif kind == "viking_charcoal_leather":
        mix.inputs["A"].default_value = (0.014, 0.012, 0.010, 1.0)
        mix.inputs["B"].default_value = (0.076, 0.058, 0.046, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.48, 0.08, scale=0.22)
    elif kind == "luminous_moss_emerald_quartz":
        # TRANSLUCENT PALE-MOSS / SEAFOAM EMERALD QUARTZ W/ INTERNAL CLOUDY GLOW (Goldilocks between V6_R1 neon & V6_R2 dark jade!)
        mix.inputs["A"].default_value = (0.045, 0.16, 0.105, 1.0)
        mix.inputs["B"].default_value = (0.32, 0.56, 0.42, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.01
        add_micro_roughness(0.11, 0.05, scale=0.16)
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.56
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.84
        if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.14, 0.36, 0.24, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.18
    elif kind == "smoked_quartz_luminous":
        # Crisp refractive smoky amber-quartz crystal w/ specular facet flash & internal depth!
        mix.inputs["A"].default_value = (0.04, 0.030, 0.020, 1.0)
        mix.inputs["B"].default_value = (0.48, 0.38, 0.27, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.04
        bsdf.inputs["Roughness"].default_value = 0.055
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.55
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.85
        if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.28, 0.21, 0.13, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.14
    else:  # 100% HONEST UN-TEXTURED NEUTRAL MATTE CLAY
        ao.inputs["Distance"].default_value = 14.0
        mix.inputs["A"].default_value = (0.12, 0.13, 0.15, 1.0)
        mix.inputs["B"].default_value = (0.49, 0.50, 0.53, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.57
    return m

def prep(obj, deg=38.0):
    for p in obj.data.polygons:
        p.use_smooth = True
    es = obj.modifiers.new("ES", "EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(deg)

def setup_scene(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = min(44, int(samples))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 6
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dt)
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                pass
    except Exception:
        sc.cycles.device = "CPU"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.16
    return sc

def rig_lights_cam(sc, h_span, x_span, y_span):
    xy = max(x_span, y_span); span = max(h_span, xy)
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background")
    tp = mathutils.Vector((0, 0, h_span * 0.5))
    def area(n, loc, e, sx, sy, col):
        ld = bpy.data.lights.new(n, "AREA"); ld.shape = "RECTANGLE"; ld.energy = e; ld.size = sx; ld.size_y = sy; ld.color = col
        lo = bpy.data.objects.new(n, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (tp - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return ld
    d = span * 1.9; be = d * d * 4.5
    k = area("K", (-d*0.92, -d*0.92, h_span*0.58), be*2.45, span*0.55, span*1.35, (1.0, 0.96, 0.90))
    f = area("F", ( d*1.15, -d*0.65, h_span*0.44), be*0.80, span*0.85, span*1.25, (0.85, 0.91, 0.99))
    r = area("R", ( d*0.58,  d*1.12, h_span*0.54), be*2.20, span*0.55, span*1.35, (1.0, 0.90, 0.78))
    t = area("T", (0.0,     -d*0.35, h_span+d*0.85), be*0.56, span*0.85, span*0.85, (0.96, 0.98, 1.0))
    cd = bpy.data.cameras.new("C"); cd.lens = 82.0; cd.sensor_width = 36.0; cd.sensor_height = 24.0; cd.sensor_fit = "VERTICAL"
    cd.clip_start = max(0.1, span*0.002); cd.clip_end = max(12000.0, span*25.0)
    co = bpy.data.objects.new("C", cd); sc.collection.objects.link(co); sc.camera = co; sc.render.image_settings.file_format = "PNG"
    def aim(az, el, bh, bw, zc, rw, rh, mg=1.13):
        ar, er = math.radians(az), math.radians(el)
        tv = (cd.sensor_height * 0.5) / cd.lens; th = tv * (rw / max(1.0, rh))
        dist = max((0.5 * bh * mg) / tv, (0.5 * bw * mg) / th) + 0.38 * xy
        lk = mathutils.Vector((0, 0, zc))
        co.location = (dist * math.cos(er) * math.sin(ar), -dist * math.cos(er) * math.cos(ar), lk.z + dist * math.sin(er))
        co.rotation_euler = (lk - co.location).to_track_quat("-Z", "Y").to_euler()
    return bg, (k, f, r, t, be), aim

for j in json.loads(sys.argv[sys.argv.index("--") + 1])["batch"]:
    sc = setup_scene(j["samples"])
    objs = []
    for p in j["parts"]:
        bpy.ops.wm.stl_import(filepath=p["stl"])
        o = [x for x in sc.objects if x.type == "MESH"][-1]
        prep(o, float(p.get("split_deg", 38.0)))
        o.data.materials.clear()
        o.data.materials.append(make_mat(p["mat"]))
        objs.append(o)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    h_span, x_span, y_span = max(zs)-min(zs), max(xs)-min(xs), max(ys)-min(ys)
    bg, (k, f, r, t, be), aim = rig_lights_cam(sc, h_span, x_span, y_span)
    bg.inputs["Color"].default_value = (0.022, 0.026, 0.032, 1.0); bg.inputs["Strength"].default_value = 0.35
    k.energy = be*2.45; f.energy = be*0.80; r.energy = be*2.20; t.energy = be*0.56
    sc.render.resolution_x = 720; sc.render.resolution_y = 960
    aim(-12.0, 5.0, h_span, x_span*1.06, h_span*0.5, 720, 960, 1.12)
    sc.render.filepath = j["out_prefix"] + "_Hero.png"; bpy.ops.render.render(write_still=True)

    sc = setup_scene(j["samples"])
    bpy.ops.wm.stl_import(filepath=j["mono_stl"])
    mo = [x for x in sc.objects if x.type == "MESH"][0]
    prep(mo, float(j.get("clay_split_deg", 34.0)))
    mo.data.materials.clear(); mo.data.materials.append(make_mat("clay"))
    bpy.context.view_layer.update()
    pts = [mo.matrix_world @ mathutils.Vector(c) for c in mo.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    cx, cy, zmin = 0.5*(min(xs)+max(xs)), 0.5*(min(ys)+max(ys)), min(zs)
    mo.location = (-cx, -cy, -zmin)
    h_span, x_span, y_span = max(zs)-min(zs), max(xs)-min(xs), max(ys)-min(ys)
    bg, (k, f, r, t, be), aim = rig_lights_cam(sc, h_span, x_span, y_span)
    bg.inputs["Color"].default_value = (0.86, 0.88, 0.90, 1.0); bg.inputs["Strength"].default_value = 0.48
    k.energy = be*2.1; f.energy = be*0.36; r.energy = be*1.35; t.energy = be*0.38
    mz_c = h_span * 0.5 * (j["macro_z_lo"] + j["macro_z_hi"])
    mz_h = max(h_span * (j["macro_z_hi"] - j["macro_z_lo"]), h_span * 0.24)
    for suf, az, el, bh, bw, zc, rw, rh, mg in [
        ("_c_front", 0.0, 4.0, h_span, x_span*1.04, h_span*0.5, 420, 820, 1.12),
        ("_c_side", 74.0, 8.0, h_span, max(y_span, x_span*0.65), h_span*0.5, 420, 820, 1.12),
        ("_c_macro", j["macro_az"], j["macro_el"], mz_h, x_span*0.92, mz_c, 480, 820, 1.04),
        ("_p1", 32.0, 8.0, h_span, max(x_span, y_span)*1.08, h_span*0.5, 560, 900, 1.13),
    ]:
        sc.render.resolution_x = rw; sc.render.resolution_y = rh
        aim(az, el, bh, bw, zc, rw, rh, mg)
        sc.render.filepath = j["out_prefix"] + suf + ".png"; bpy.ops.render.render(write_still=True)
'''


def run_v6r3_round(
    cand_id: str = "V6_R3",
    only: Optional[List[str]] = None,
    samples: int = 44,
    ab_seed_base: int = 2300,
) -> Dict[str, Dict[str, Any]]:
    from PIL import Image, ImageDraw, ImageFont
    from v4_foundry import ASSETS

    paths = get_v6_paths()
    builders = {
        "O1_Dragon_Crossguard_Dagger": build_o1_v6r3_prop,
        "O2_Wolf_Pommel_Norse_Hammer": build_o2_v6r3_prop,
        "O3_Antler_Bone_Druid_Staff_Head": build_o3_v6r3_prop,
    }
    target_aids = [a for a in builders if not only or a in only]

    if "O2_Wolf_Pommel_Norse_Hammer" in target_aids and not (paths["components"] / "v6r3_forged_hammer_steel.stl").is_file():
        raw_blk = paths["components"] / "_raw_level_hammer_v6r3.stl"
        _export_level_hammer_block_v6r2(raw_blk)
        run_v6r3_sculpts(only=["forge_steel"], raw_steel_stl=raw_blk)

    render_jobs = []
    results: Dict[str, Dict[str, Any]] = {}

    for aid in target_aids:
        cfg = ASSETS[aid]
        odir = paths["props"] / aid / cand_id
        pdir = odir / "parts"
        pdir.mkdir(parents=True, exist_ok=True)
        stl_p = odir / f"{aid}_{cand_id}.stl"
        t0 = time.perf_counter()
        mono, parts_map = builders[aid](paths["components"])

        hr, mw, md = cfg["qa_bounds"]
        if aid == "O1_Dragon_Crossguard_Dagger":
            hr = (420.0, 495.0)
        if aid == "O2_Wolf_Pommel_Norse_Hammer":
            hr = (650.0, 745.0)
        if aid == "O3_Antler_Bone_Druid_Staff_Head":
            mw = 405.0
        qa, shift = _export_guaranteed_watertight(mono, stl_p, hr=hr, mw=mw, md=md, max_tris=345_000)
        print(f"  [CAD {aid}/{cand_id}] {time.perf_counter()-t0:.1f}s | {qa['dims_mm']} | {qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}", flush=True)

        part_entries = []
        for pname, pval in parts_map.items():
            mat_k, pm = pval[0], pval[1]
            sdeg = pval[2] if len(pval) > 2 else 38.0
            psp = pdir / f"{pname}.stl"
            _write_clean_binary_stl(pm.translate(shift), psp)
            part_entries.append({"stl": str(psp), "mat": mat_k, "split_deg": sdeg})

        mz_lo, mz_hi = cfg["macro_z"]
        if aid == "O1_Dragon_Crossguard_Dagger":
            # Tighter macro zoom onto dragon maws, scales & hub (requested by Senior Pro!)
            mz_lo, mz_hi = (0.28, 0.56)

        render_jobs.append({
            "aid": aid,
            "mono_stl": str(stl_p),
            "parts": part_entries,
            "out_prefix": str(odir / f"{aid}_{cand_id}"),
            "concept_img": str(paths["concepts"] / f"{aid}.jpg"),
            "macro_z_lo": mz_lo,
            "macro_z_hi": mz_hi,
            "macro_az": cfg["macro_az"],
            "macro_el": cfg["macro_el"],
            "clay_split_deg": 28.0 if aid == "O1_Dragon_Crossguard_Dagger" else 34.0,
            "samples": min(44, samples),
        })
        results[aid] = {"asset_id": aid, "cand_id": cand_id, "stl": str(stl_p), "qa": qa, "out_dir": str(odir)}

    bscript = paths["v6"] / f"_{cand_id}_render.py"
    bscript.write_text(_v6r3_blender_render_source(), encoding="utf-8")
    tr = time.perf_counter()
    print(f"  [Cycles OPTIX {cand_id}] Rendering {len(render_jobs)} V6_R3 Collector Heroes + Honest Matte Clay 3-Angles at {min(44, samples)} samples...", flush=True)
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(bscript), "--", json.dumps({"batch": render_jobs})],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"V6_R3 render failed:\n{res.stderr[-1600:]}\n{res.stdout[-800:]}")
    print(f"  [Cycles OPTIX {cand_id}] Done in {time.perf_counter()-tr:.1f}s", flush=True)

    def _fit(im, tw, th, bg=(18, 21, 28)):
        im = im.convert("RGB")
        sc = min(tw / im.width, th / im.height)
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        t = Image.new("RGB", (tw, th), bg)
        t.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), ((tw - nw) // 2, (th - nh) // 2))
        return t

    fh = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
    fs = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 14)

    # Current reigning Champions BEFORE V6_R3:
    # O1: V5_R8 (defended 2-0 vs V6_R2)
    # O2: V6_R2 vs V5_R8 (1-1 split, compare vs V5_R8 AND V6_R2 -> let's pit directly against reigning V5_R8!)
    # O3: V6_R2 (swept 2-0 vs V6_R1 at 8.8F / 7.9P!)
    champ_plate_map = {
        "O1_Dragon_Crossguard_Dagger": ("V5_R8", paths["v5_props"] / "O1_Dragon_Crossguard_Dagger" / "V5_R8" / "O1_Dragon_Crossguard_Dagger_V5_R8_StandalonePlate.png"),
        "O2_Wolf_Pommel_Norse_Hammer": ("V5_R8", paths["v5_props"] / "O2_Wolf_Pommel_Norse_Hammer" / "V5_R8" / "O2_Wolf_Pommel_Norse_Hammer_V5_R8_StandalonePlate.png"),
        "O3_Antler_Bone_Druid_Staff_Head": ("V6_R2", paths["props"] / "O3_Antler_Bone_Druid_Staff_Head" / "V6_R2" / "O3_Antler_Bone_Druid_Staff_Head_V6_R2_StandalonePlate.png"),
    }

    for idx, j in enumerate(render_jobs):
        aid = j["aid"]
        op = Path(j["out_prefix"])
        hp = op.with_name(f"{op.name}_Hero.png")
        cf = op.with_name(f"{op.name}_c_front.png")
        cs = op.with_name(f"{op.name}_c_side.png")
        cm = op.with_name(f"{op.name}_c_macro.png")
        p1 = op.with_name(f"{op.name}_p1.png")

        plate = Image.new("RGB", (2080, 960), (14, 17, 23))
        d = ImageDraw.Draw(plate)
        d.text((20, 12), "TARGET CONCEPT REFERENCE", fill=(246, 222, 150), font=fh)
        d.text((540, 12), "MULTI-MATERIAL PBR HERO RENDER", fill=(120, 210, 255), font=fh)
        d.text((1060, 12), "3-ANGLE HONEST MATTE CLAY AUDIT (FRONT | SIDE 74 DEG | MACRO)", fill=(220, 226, 236), font=fh)
        plate.paste(_fit(Image.open(j["concept_img"]), 500, 890, (18, 21, 28)), (16, 48))
        plate.paste(_fit(Image.open(hp), 500, 890, (18, 21, 28)), (532, 48))
        plate.paste(_fit(Image.open(cf), 330, 870, (206, 210, 216)), (1052, 58))
        plate.paste(_fit(Image.open(cs), 330, 870, (206, 210, 216)), (1390, 58))
        plate.paste(_fit(Image.open(cm), 336, 870, (206, 210, 216)), (1728, 58))
        d.text((1062, 932), "FRONT CLAY", fill=(178, 188, 204), font=fs)
        d.text((1400, 932), "SIDE PROFILE CLAY", fill=(178, 188, 204), font=fs)
        d.text((1738, 932), "ANATOMY MACRO CLAY", fill=(178, 188, 204), font=fs)
        st_p = op.with_name(f"{op.name}_StandalonePlate.png")
        plate.save(st_p)

        aud = Image.new("RGB", (1680, 934), (16, 19, 24))
        da = ImageDraw.Draw(aud)
        for p_i, (ip, lbl) in enumerate([(hp, "1. MULTI-MAT HERO (3/4)"), (p1, "2. HONEST MATTE CLAY (32 DEG)"), (cm, "3. ANATOMICAL MACRO CLAY")]):
            aud.paste(_fit(Image.open(ip), 560, 900, (16, 19, 24) if p_i == 0 else (206, 210, 216)), (p_i * 560, 34))
            da.text((p_i * 560 + 14, 9), lbl, fill=(235, 240, 248), font=fs)
        aud_p = op.with_name(f"{op.name}_Audit3P.png")
        aud.save(aud_p)
        for tp in (cf, cs, cm, p1):
            tp.unlink(missing_ok=True)

        diff_p = op.with_name(f"{op.name}_diff.jpg")
        cv = compare_stl_to_concept(Path(j["mono_stl"]), Path(j["concept_img"]), clay_render_path=aud_p, out_diff_img=diff_p, title=f"AUTOLAB V6 {cand_id} — {aid}", allow_mirror_x=False)
        meta = {
            **results[aid],
            "cv": cv,
            "hero_png": str(hp),
            "audit_png": str(aud_p),
            "standalone_plate": str(st_p),
            "diff_png": str(diff_p),
        }
        (op.with_name(f"{op.name}_meta.json")).write_text(json.dumps(meta, indent=2), encoding="utf-8")
        results[aid] = meta
        print(f"  [CV {aid}/{cand_id}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | Void={cv['void_match_score']:5.1f}% | Chamf={cv['chamfer_dist_pct']:.2f}% | W-MAE={cv['width_profile_mae']:.3f} | Relief={cv['relief_contrast']}", flush=True)

        c_lbl, c_plate = champ_plate_map[aid]
        if c_plate.is_file():
            compose_blind_ab_sheet(
                c_plate, st_p,
                paths["ab"] / f"{aid}_{c_lbl}_vs_{cand_id}_BlindAB.jpg",
                paths["ab"] / f"{aid}_{c_lbl}_vs_{cand_id}_key.json",
                c_lbl, cand_id, seed=ab_seed_base + idx,
            )

    return results


if __name__ == "__main__":
    cand = sys.argv[1] if len(sys.argv) > 1 else "V6_R3"
    only_a = sys.argv[2:] if len(sys.argv) > 2 else None
    run_v6r3_round(cand_id=cand, only=only_a, samples=44)
