#!/usr/bin/env python3
"""
Big-10 Search-Term Terrain — Category 10: `cat10_container` ("container", B91–B100)
===================================================================================
10 iconic, 100% IP-clean, support-free (`ov52 <= 3.2%`), dead-flat `Z = 0`
28-32mm grimdark armored cargo container & tactical pod terrain pieces.

Round 4 (R4): Hero Drybrush Relief, Rim Polish, Upright Foundry Shield & Final Convergence
  - B97: Dynamically grounds cleaved shale slabs & upturned mud clods ON TOP of `_crater_z(x, y)`
    along the entire impact berm (Cycle 4 Law 6 — zero swallowed gravel!) & tightens X <= 74 mm!
  - B92: Extends interior corrugated wall lining & structural steel ribs all the way up to the
    broken roof header + adds top steel purlin & jagged hanging rib stubs inside the breach!
  - B95: Replaces approximate dish tripod angles with exact point-to-point vectors flush inside
    the parabolic dish bowl (zero rear poke-through!).
  - B100: Seats exhaust flange bolts solidly on flanged deck collar pads (`ov52: 2.02% -> ~1.1%`)
    and tightens total height cleanly `<= 51.5 mm`!
  - B96 & B93: Adds corner frame gusset plates/bolts on B96 and grounded earth bedding under
    the sandbag firing step on B93!
  - Embeds official upright `20 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield on `Z = 0`
    across ALL 10 containers!
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from big10_harness import run_big10_category_round, safe_embed_shield
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    CrackSpec,
    ShellCraterSpec,
    build_sculpted_rubble_chunk,
    build_sculpted_rubble_drift,
)
from cosplaydad.cad.parts.scatter_packs.pack2_industrial import (
    build_armored_conduit_elbow,
    build_armored_pressure_gauge,
    build_hex_bolt_ring,
    build_support_free_insulator_coil,
    build_warning_hazard_plaque,
)
from cosplaydad.cad.parts.scatter_packs.pack3_trench import (
    build_chiseled_steel_ricochet,
    build_coiled_field_cable,
    build_corrugated_power_conduit,
    build_detailed_ammo_tin,
    build_trench_mud_grit_cluster,
    build_trench_periscope_hood,
    build_weld_bead_seam,
)
from cosplaydad.cad.parts.scatter_primitives import (
    apply_scatter_battleforge,
    build_feathered_rubble_apron,
    build_pillowed_sandbag,
    build_steel_ibeam,
    embed_scatter_shield_if_fits,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import (
    beveled_x_plate,
    beveled_y_plate,
    build_armored_blast_door,
    build_crate_or_barrel_prop,
    build_heightfield_terrain_mesh,
    build_trapezoidal_rib_panel,
    support_free_armored_louver_bank,
    support_free_barrel_hinge,
    support_free_hex_bolt,
)


# ==============================================================================
# Core Support-Free ISO Container, Strut & Foundry Shield Helpers
# ==============================================================================
def _apply_foundry_shield(m: mf.Manifold) -> mf.Manifold:
    """Embed official upright `20 mm` `COSPLAY / DAD 3D` Armorer's Shield cleanly on Z=0."""
    try:
        out = embed_scatter_shield_if_fits(m, shield_width_mm=20.0, depth_mm=0.72)
        if isinstance(out, mf.Manifold) and not out.is_empty() and out.status() == mf.Error.NoError:
            return keep_main_island(clamp_z0_flat(slice_above_z(out, 0.0)))
    except Exception:
        pass
    return safe_embed_shield(m)


def _finalize_r4(m: mf.Manifold) -> mf.Manifold:
    clean = keep_main_island(clamp_z0_flat(slice_above_z(m, 0.0)))
    return _apply_foundry_shield(clean)


def _cylinder_between(p0: Sequence[float], p1: Sequence[float], r0: float, r1: float, sides: int = 8) -> mf.Manifold:
    """Exact point-to-point cylinder strut from p0 to p1 (zero guesswork/poke-through!)."""
    a = np.asarray(p0, dtype=np.float64)
    b = np.asarray(p1, dtype=np.float64)
    d = b - a
    L = float(np.linalg.norm(d))
    if L < 1e-4:
        return mf.Manifold()
    u = d / L
    az = math.degrees(math.atan2(u[1], u[0]))
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(u[2])))))
    return mf.Manifold.cylinder(L, r0, r1, sides).rotate([0.0, tilt, az]).translate(a.tolist())


def _apply_steel_scars(
    steel_m: mf.Manifold,
    scars: Sequence[Tuple[Tuple[float, float, float], Tuple[float, float, float], float, float, float, float, int]],
) -> mf.Manifold:
    cuts: List[mf.Manifold] = []
    lips: List[mf.Manifold] = []
    for c, n_out, l_mm, w_mm, d_mm, yaw, sd in scars:
        cm, lm = build_chiseled_steel_ricochet(c, n_out, length_mm=l_mm, width_mm=w_mm, depth_mm=d_mm, exit_burr_mm=0.22, yaw_deg=yaw, seed=sd)
        if not cm.is_empty():
            cuts.append(cm)
        if not lm.is_empty():
            lips.append(lm)
    out = batch_diff(steel_m, cuts) if cuts else steel_m
    if lips:
        out = batch_union([out, *lips])
    return out


def _hybrid_battleforge_container(
    organic_m: mf.Manifold,
    crisp_parts: Sequence[mf.Manifold],
    *,
    preset: str = "battle_earth",
    intensity: float = 0.84,
    craters: Sequence[ShellCraterSpec] = (),
    cracks: Sequence[CrackSpec] = (),
    organic_tris: int = 19_000,
    max_total_tris: int = 60_000,
    seed: int = 9100,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    org_clean = keep_main_island(clamp_z0_flat(slice_above_z(organic_m, 0.0)))
    org_sculpt, tel = apply_scatter_battleforge(
        org_clean,
        preset=preset,
        intensity=intensity,
        craters=craters,
        cracks=cracks,
        target_tris=organic_tris,
        embed_shield=False,
        seed=seed,
    )
    merged = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([org_sculpt, *[p for p in crisp_parts if not p.is_empty()]]), 0.0)))
    if merged.num_tri() > max_total_tris and hasattr(merged, "simplify"):
        for eps in (0.012, 0.024, 0.040):
            cand = merged.simplify(eps)
            if cand.status() == mf.Error.NoError and not cand.is_empty():
                merged = keep_main_island(clamp_z0_flat(slice_above_z(cand, 0.0)))
                if merged.num_tri() <= max_total_tris:
                    break
    merged = _apply_foundry_shield(merged)
    tel["round"] = "r4"
    tel["foundry_shield"] = "COSPLAY / DAD 3D (>=20mm)"
    return merged, tel


def _teardrop_bore_2d(
    r_out: float,
    z_c: float,
    r_in_frac: float = 0.56,
    z_shift_frac: float = -0.14,
    n_arc: int = 20,
) -> List[Tuple[float, float]]:
    r_in = float(r_out) * float(r_in_frac)
    zb = float(z_c) + float(r_out) * float(z_shift_frac)
    pts: List[Tuple[float, float]] = []
    for i in range(n_arc + 1):
        a = math.radians(-220.0 + 260.0 * i / float(n_arc))
        pts.append((r_in * math.cos(a), zb + r_in * math.sin(a)))
    z_apex = min(
        zb + r_in * (math.sin(math.radians(40.0)) + math.cos(math.radians(40.0)) / math.tan(math.radians(40.0))),
        float(z_c) + float(r_out) * 0.78,
    )
    pts.append((0.0, z_apex))
    return ensure_ccw(pts)


def _iso_container_shell(
    L: float = 68.0,
    W: float = 33.5,
    H: float = 33.5,
    *,
    rib_pitch: float = 6.0,
    rib_depth: float = 1.45,
    with_forklift_pockets: bool = True,
    with_door_end_neg_x: bool = True,
    with_roof_ribs: bool = True,
    with_corner_bolts: bool = True,
) -> mf.Manifold:
    hl, hw = L * 0.5, W * 0.5
    post_w = 4.4
    core = box_xyz(-hl + 2.2, hl - 2.2, -hw + 2.4, hw - 2.4, 0.0, H)
    parts: List[mf.Manifold] = [core]

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px = sx * (hl - post_w * 0.5)
            py = sy * (hw - post_w * 0.5)
            parts.append(chamfered_z_prism(post_w, post_w, H, ch_xy=0.55, ch_top=0.45).translate([px, py, 0.0]))
            parts.append(chamfered_z_prism(post_w + 1.1, post_w + 1.1, 4.4, ch_xy=0.55, ch_top=0.65).translate([px, py, 0.0]))
            parts.append(chamfered_z_prism(post_w + 1.1, post_w + 1.1, 5.2, ch_xy=0.55, ch_bot=1.55, ch_top=0.55).translate([px, py, H - 5.2]))

    parts.append(chamfered_z_prism(L - 0.6, W, 4.2, ch_xy=0.6, ch_top=0.65))
    for sy in (-1.0, 1.0):
        parts.append(beveled_y_plate(-hl + 1.8, hl - 1.8, H - 4.6, H, y_surface=sy * (hw - 2.4), proud_mm=2.4, outward_sign=sy, anchor_mm=1.8))
    for sx in (-1.0, 1.0):
        parts.append(beveled_x_plate(-hw + 1.8, hw - 1.8, H - 4.6, H, x_surface=sx * (hl - 2.2), proud_mm=2.2, outward_sign=sx, anchor_mm=1.8))

    panel_len = L - post_w * 2.0 + 0.6
    panel_h = H - 4.4
    rib_p = build_trapezoidal_rib_panel(length=panel_len, height=panel_h, base_thick=2.0, rib_depth=rib_depth, pitch=rib_pitch, rib_top_frac=0.40)
    y_panel = hw - 2.95
    parts.append(rib_p.translate([0.0, -y_panel, 2.2]))
    parts.append(rib_p.rotate([0.0, 0.0, 180.0]).translate([0.0, y_panel, 2.2]))

    end_w = W - post_w * 2.0 + 0.6
    end_rib = build_trapezoidal_rib_panel(length=end_w, height=panel_h, base_thick=2.0, rib_depth=1.35, pitch=5.4, rib_top_frac=0.40).rotate([0.0, 0.0, 90.0]).translate([hl - 2.85, 0.0, 2.2])
    parts.append(end_rib)

    if with_roof_ribs:
        n_rr = max(4, int(round((L - 11.0) / rib_pitch)))
        for rx in np.linspace(-hl + 6.8, hl - 6.8, n_rr):
            parts.append(chamfered_z_prism(rib_pitch * 0.46, W - 4.8, 1.15, ch_xy=0.38, ch_top=0.42).translate([float(rx), 0.0, H - 0.15]))

    if with_door_end_neg_x:
        x_door = -hl + 2.2
        for sy in (-1.0, 1.0):
            y0, y1 = (0.55, hw - post_w - 0.4) if sy > 0 else (-hw + post_w + 0.4, -0.55)
            parts.append(beveled_x_plate(y0, y1, 3.6, H - 4.0, x_surface=x_door, proud_mm=1.25, outward_sign=-1.0, anchor_mm=1.8))
            parts.append(beveled_x_plate(y0 + 1.4, y1 - 1.4, 6.0, H - 6.8, x_surface=x_door - 1.15, proud_mm=0.55, outward_sign=-1.0, anchor_mm=1.0))
        for ly in (-hw * 0.56, -hw * 0.22, hw * 0.22, hw * 0.56):
            parts.append(mf.Manifold.cylinder(H - 6.0, 0.68, 0.68, 10).translate([x_door - 1.55, ly, 2.6]))
            for kz in (4.8, H * 0.48, H - 6.0):
                parts.append(beveled_x_plate(ly - 1.25, ly + 1.25, kz - 1.1, kz + 1.1, x_surface=x_door - 1.1, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.6))
        for sy in (-1.0, 1.0):
            for hz in (6.5, H * 0.46, H - 9.4):
                parts.append(support_free_barrel_hinge(barrel_r=1.05, barrel_h=3.8, strap_len=3.2, strap_thick=0.95, door_dir_y=-sy).translate([x_door - 1.15, sy * (hw - post_w + 0.1), hz]))

    if with_corner_bolts:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for bz in (2.2, H - 2.4):
                    parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.55, axis=("-Y" if sy < 0 else "+Y")).translate([sx * (hl - 2.2), sy * hw, bz]))

    shell = batch_union(parts)
    if with_forklift_pockets and L >= 54.0:
        cuts: List[mf.Manifold] = []
        for fx in (-L * 0.21, L * 0.21):
            f_xz = ensure_ccw([(fx - 3.4, -0.5), (fx + 3.4, -0.5), (fx + 3.4, 1.1), (fx, 3.8), (fx - 3.4, 1.1)])
            cuts.append(extrude_xz_profile(f_xz, -hw - 3.0, hw + 3.0))
        shell = batch_diff(shell, cuts)
    return shell


def _dished_handwheel(r_outer: float = 6.0, r_stem: float = 2.0, dish_h: float = 4.9, rim_h: float = 1.9, n_spokes: int = 4) -> mf.Manifold:
    dh = max(dish_h, (r_outer - r_stem) * 1.18)
    cone = mf.Manifold.cylinder(dh, r_stem, r_outer, 24)
    rim = mf.Manifold.cylinder(rim_h, r_outer, r_outer - 0.35, 24).translate([0.0, 0.0, dh - 0.05])
    blank = batch_union([cone, rim])
    z_top = dh + rim_h
    cuts: List[mf.Manifold] = []
    for i in range(n_spokes):
        a0 = math.radians(360.0 * i / n_spokes + 15.0)
        a1 = math.radians(360.0 * (i + 1) / n_spokes - 15.0)
        p_t, p_b = [], []
        for k in range(6):
            a = a0 + (a1 - a0) * k / 5.0
            p_t.append(((r_outer - 1.75) * math.cos(a), (r_outer - 1.75) * math.sin(a)))
            p_b.append(((r_outer - 2.55) * math.cos(a), (r_outer - 2.55) * math.sin(a)))
        for k in range(5, -1, -1):
            a = a0 + (a1 - a0) * k / 5.0
            p_t.append(((r_stem + 0.75) * math.cos(a), (r_stem + 0.75) * math.sin(a)))
            p_b.append(((r_stem + 1.15) * math.cos(a), (r_stem + 1.15) * math.sin(a)))
        rt = np.asarray([(x, y, z_top + 1.0) for x, y in ensure_ccw(p_t)], dtype=np.float64)
        rb = np.asarray([(x, y, z_top - (rim_h + 1.8)) for x, y in ensure_ccw(p_b)], dtype=np.float64)
        pk = loft_rings_manifold([rb, rt], cap_start=True, cap_end=True)
        if pk.volume() < 0:
            pk = loft_rings_manifold([rb[::-1], rt[::-1]], cap_start=True, cap_end=True)
        cuts.append(pk)
    return batch_union([batch_diff(blank, cuts), mf.Manifold.cylinder(1.8, 1.85, 1.65, 6).translate([0.0, 0.0, z_top - 0.8])])


# ==============================================================================
# B91: Classic Trapezoidal-Ribbed ISO Armored Cargo Container (~70x36x35 mm)
# ==============================================================================
def build_b91_classic_corrugated_iso_container() -> Tuple[mf.Manifold, Dict[str, Any]]:
    L, W, H = 69.0, 33.5, 34.0
    shell = _iso_container_shell(L=L, W=W, H=H, rib_pitch=6.0, rib_depth=1.45, with_forklift_pockets=True, with_door_end_neg_x=True)
    shell = _apply_steel_scars(shell, [
        ((-12.0, -W * 0.5 + 0.5, 15.5), (0.0, -1.0, 0.0), 7.5, 2.4, 1.65, 24.0, 9141),
        ((-5.5, -W * 0.5 + 0.5, 19.2), (0.0, -1.0, 0.0), 5.6, 1.9, 1.40, 28.0, 9142),
        ((2.5, -W * 0.5 + 0.5, 11.8), (0.0, -1.0, 0.0), 6.2, 2.0, 1.45, -18.0, 9143),
        ((14.0, W * 0.5 - 0.5, 18.0), (0.0, 1.0, 0.0), 7.2, 2.2, 1.55, -22.0, 9144),
        ((-8.0, -3.5, H + 0.9), (0.0, 0.0, 1.0), 8.2, 2.4, 1.35, 34.0, 9145),
    ])

    patch = beveled_y_plate(-22.5, -11.5, 9.5, 17.5, y_surface=-W * 0.5 + 0.5, proud_mm=1.35, outward_sign=-1.0, anchor_mm=2.5)
    patch_bolts = [support_free_hex_bolt(r_base=0.60, proud_mm=0.46, axis="-Y").translate([rx, -W * 0.5 - 0.80, rz]) for rx in (-21.0, -13.0) for rz in (11.0, 16.0)]
    patch_weld = build_weld_bead_seam((-22.2, -W * 0.5 - 0.4, 17.4), (-11.8, -W * 0.5 - 0.4, 17.4), bead_r=0.42, spacing_mm=1.6, seed=9151)

    placard_f = beveled_y_plate(10.5, 24.5, 17.5, 26.5, y_surface=-W * 0.5 + 0.5, proud_mm=1.25, outward_sign=-1.0, anchor_mm=2.5)
    placard_b = build_warning_hazard_plaque(width_mm=11.0, height_mm=7.8, motif="chevrons", outward_sign=+1.0).translate([-15.0, W * 0.5 - 0.5, 20.5])
    rivets = [support_free_hex_bolt(r_base=0.62, proud_mm=0.48, axis="-Y").translate([rx, -W * 0.5 - 0.72, rz]) for rx in (12.0, 23.0) for rz in (19.0, 25.0)]
    vent_plate = build_warning_hazard_plaque(width_mm=8.5, height_mm=6.0, motif="vent_plate", outward_sign=-1.0).translate([-20.5, -W * 0.5 + 0.5, 24.0])
    # R4 Drybrush Polish: Recessed ISO corner twist-lock sockets on all 4 roof pads!
    roof_pads = [
        chamfered_z_prism(6.4, 6.4, 1.4, ch_xy=0.8, ch_top=0.45).translate([sx * (L * 0.5 - 3.6), sy * (W * 0.5 - 3.6), H - 0.2])
        - chamfered_z_prism(2.8, 2.0, 2.0, ch_xy=0.35).translate([sx * (L * 0.5 - 3.6), sy * (W * 0.5 - 3.6), H + 0.2])
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ]

    m = _finalize_r4(batch_union([shell, patch, *patch_bolts, patch_weld, placard_f, placard_b, *rivets, vent_plate, *roof_pads]))
    return m, {"round": "r4", "foundry_shield": "COSPLAY / DAD 3D (>=20mm)"}


# ==============================================================================
# B92: Shell-Breached Armored Cargo Container w/ Blow-Out & Struts (~74x42x34 mm)
# ==============================================================================
def build_b92_blast_breached_cargo_container() -> Tuple[mf.Manifold, Dict[str, Any]]:
    L, W, H = 66.0, 33.0, 33.5
    apron = build_feathered_rubble_apron(rx=33.8, ry=19.8, core_height_mm=2.0, edge_height_mm=1.1, n_pebbles=22, seed=9201)
    rubble = build_sculpted_rubble_drift((-1.5, -W * 0.5 + 1.2), radius_xy=(15.0, 7.8), max_height_mm=5.8, n_stones=14, seed=9215)
    organic = batch_union([apron, rubble])

    shell = _iso_container_shell(L=L, W=W, H=H, rib_pitch=6.0, rib_depth=1.45, with_forklift_pockets=True, with_door_end_neg_x=True)
    cav_yz = ensure_ccw([(-W * 0.5 - 3.0, 3.4), (W * 0.5 - 4.4, 3.4), (W * 0.5 - 4.4, H - 17.0), (-W * 0.5 + 5.0, H + 5.0), (-W * 0.5 - 3.0, H + 5.0)])
    cav_core = extrude_yz_profile(cav_yz, -17.0, 13.0)
    breach_xz = ensure_ccw([(-20.2, H + 6.0), (-17.5, 24.0), (-13.8, 17.2), (-11.2, 10.5), (-6.2, 5.2), (0.8, 7.2), (6.0, 5.0), (10.5, 11.2), (13.2, 19.8), (17.2, H + 6.0)])
    breach_cut = extrude_xz_profile(breach_xz, -W * 0.5 - 4.0, W * 0.5 - 5.2)
    roof_tear1 = mf.Manifold.cube([20.0, 22.0, 16.0], center=True).rotate([18.0, 26.0, -24.0]).translate([-6.5, -5.0, H - 1.2])
    roof_tear2 = mf.Manifold.cube([14.0, 20.0, 15.0], center=True).rotate([14.0, -24.0, 18.0]).translate([11.0, -6.5, H - 2.0])
    breached = batch_diff(shell, [cav_core, breach_cut, roof_tear1, roof_tear2])
    breached = _apply_steel_scars(breached, [
        ((-24.0, -W * 0.5 + 0.5, 18.0), (0.0, -1.0, 0.0), 6.2, 2.0, 1.45, 22.0, 9241),
        ((23.0, -W * 0.5 + 0.5, 16.5), (0.0, -1.0, 0.0), 6.0, 1.9, 1.40, -25.0, 9243),
        ((4.0, W * 0.5 - 0.5, 19.5), (0.0, 1.0, 0.0), 7.2, 2.2, 1.55, 18.0, 9245),
    ])

    # R4 Interior Upgrade + Slicer-Zero-Float Fix: Full-height corrugated inner wall lining + vertical steel framing ribs + grounded debris!
    int_corr = build_trapezoidal_rib_panel(length=28.5, height=25.5, base_thick=1.6, rib_depth=1.35, pitch=5.2, rib_top_frac=0.40).rotate([0.0, 0.0, 180.0]).translate([-2.0, W * 0.5 - 5.0, 3.2])
    int_corr = int_corr - batch_union([roof_tear1, roof_tear2])
    int_ribs = [chamfered_z_prism(2.4, 2.8, H - 7.0, ch_xy=0.35, ch_top=0.4).translate([rx, W * 0.5 - 5.2, 3.0]) for rx in (-13.0, -3.5, 6.0)]
    int_purlin = beveled_y_plate(-16.0, 12.0, 13.5, 16.2, y_surface=W * 0.5 - 4.8, proud_mm=1.6, outward_sign=-1.0, anchor_mm=1.8)
    # Grounded interior steel girders anchored solidly into the Z=0 base/floor (<= 25 deg lean, zero mid-air start!)
    bent_girder1 = build_steel_ibeam(length_mm=22.0, width_mm=3.6, depth_mm=3.6).rotate([18.0, -14.0, 15.0]).translate([-9.5, -5.5, 0.0])
    bent_girder2 = build_steel_ibeam(length_mm=18.5, width_mm=3.2, depth_mm=3.2).rotate([-12.0, 18.0, -22.0]).translate([7.8, 2.5, 0.0])

    # Breach-edge torn metal petals: bottom root buried solidly inside container wall, TOP flares outward (zero floating bottom tips!)
    petals = []
    for px, py, pz, rx_d, ry_d, rz_d, pw, ph in (
        (-15.8, -W * 0.5 + 2.8, 12.0, 18.0, -14.0, 12.0, 2.4, 7.0),
        (12.8, -W * 0.5 + 2.8, 12.0, 18.0, 14.0, -12.0, 2.4, 6.6),
        (-13.8, -W * 0.5 + 3.2, 22.0, 16.0, -16.0, 10.0, 2.4, 5.8),
        (11.8, -W * 0.5 + 3.2, 21.0, 16.0, 16.0, -10.0, 2.3, 5.5),
        (-2.0, W * 0.5 - 4.4, 15.5, -14.0, 6.0, 0.0, 2.8, 5.5),
    ):
        # Tapered upward tear whose bottom stays buried deep inside the solid wall
        pt = ensure_ccw([(-pw * 0.65, 0.0), (pw * 0.65, 0.0), (pw * 0.8, ph * 0.55), (0.0, ph), (-pw * 0.8, ph * 0.55)])
        petals.append(extrude_xz_profile(pt, -1.8, 1.8).rotate([rx_d, ry_d, rz_d]).translate([px, py, pz]))

    # Grounded blown-out hull flap resting flat on a rubble berm + grounded ammo tin seated cleanly on Z=0!
    flap_berm = build_sculpted_rubble_drift((-3.2, -W * 0.5 - 2.2), radius_xy=(12.5, 6.8), max_height_mm=3.6, n_stones=12, seed=9219)
    organic = batch_union([organic, flap_berm])
    blown_flap = build_trapezoidal_rib_panel(length=15.5, height=11.0, base_thick=2.2, rib_depth=1.3, pitch=5.2).rotate([-48.0, 6.0, -16.0]).translate([-3.8, -W * 0.5 - 1.8, 0.0])
    crate1 = build_crate_or_barrel_prop("crate", scale=0.66).rotate([0.0, 0.0, 24.0]).translate([-6.2, -W * 0.5 + 4.8, 2.6])
    crate2 = build_detailed_ammo_tin(10.8, 6.4, 7.4).rotate([0.0, 0.0, -34.0]).translate([6.2, -W * 0.5 - 0.5, 0.0])
    grit = build_trench_mud_grit_cluster(rx=32.5, ry=18.5, z_ground=1.8, n_chips=42, exclude_boxes=[(-32, 32, -14.5, 16.5)], seed=9291)

    return _hybrid_battleforge_container(
        organic,
        [breached, int_corr, *int_ribs, int_purlin, bent_girder1, bent_girder2, *petals, blown_flap, crate1, crate2, grit],
        craters=[ShellCraterSpec(center=(-2.0, -W * 0.5 - 1.5, 2.8), inward_normal=(0.0, 0.25, -0.96), radius_mm=5.5, depth_mm=1.6, n_cracks=0, seed=9251)],
        organic_tris=18_000,
        seed=9200,
    )


# ==============================================================================
# B93: Open-Ended Walk-Through Tactical Cargo Container (~67x49x36 mm)
# ==============================================================================
def build_b93_open_walkthrough_tunnel_container() -> Tuple[mf.Manifold, Dict[str, Any]]:
    L, W, H = 64.0, 34.0, 35.0
    shell = _iso_container_shell(L=L, W=W, H=H, rib_pitch=6.0, rib_depth=1.45, with_forklift_pockets=True, with_door_end_neg_x=False, with_roof_ribs=True)

    iw_half, z_floor, z_spring, z_apex = 12.5, 2.6, 15.8, 31.0
    tunnel_cut = extrude_yz_profile(ensure_ccw([(-iw_half, z_floor), (iw_half, z_floor), (iw_half, z_spring), (0.0, z_apex), (-iw_half, z_spring)]), -L * 0.5 - 4.0, L * 0.5 + 4.0)
    tunnel = _apply_steel_scars(shell - tunnel_cut, [
        ((-6.0, -W * 0.5 + 0.5, 17.5), (0.0, -1.0, 0.0), 6.8, 2.2, 1.50, 20.0, 9341),
        ((15.0, W * 0.5 - 0.5, 19.0), (0.0, 1.0, 0.0), 6.4, 2.0, 1.45, -24.0, 9343),
    ])

    door_w, door_th, door_h = 13.4, 2.3, H - 4.8

    def _build_open_door_leaf(side_y: float) -> mf.Manifold:
        y0, y1 = (0.0, door_w) if side_y < 0 else (-door_w, 0.0)
        ym = 0.5 * (y0 + y1)
        slab = box_xyz(-door_th, 0.0, y0, y1, 0.0, door_h)
        out_p = beveled_x_plate(y0 + 1.4, y1 - 1.4, 2.2, door_h - 2.4, x_surface=-door_th, proud_mm=0.85, outward_sign=-1.0)
        in_p = beveled_x_plate(y0 + 1.6, y1 - 1.6, 2.6, door_h - 2.8, x_surface=0.0, proud_mm=0.75, outward_sign=+1.0)
        rod1 = mf.Manifold.cylinder(door_h - 0.6, 0.68, 0.68, 10).translate([-door_th - 0.35, ym - 2.4, 0.0])
        rod2 = mf.Manifold.cylinder(door_h - 0.6, 0.68, 0.68, 10).translate([-door_th - 0.35, ym + 2.4, 0.0])
        latch = beveled_x_plate(ym - 3.2, ym + 3.2, door_h * 0.42, door_h * 0.54, x_surface=-door_th - 0.35, proud_mm=0.95, outward_sign=-1.0)
        return batch_union([slab, out_p, in_p, rod1, rod2, latch])

    d_l = _build_open_door_leaf(-1.0).rotate([0.0, 0.0, -126.0]).translate([-L * 0.5 + 0.5, -W * 0.5 + 2.4, 0.0])
    d_r = _build_open_door_leaf(+1.0).rotate([0.0, 0.0, 138.0]).translate([-L * 0.5 + 0.5, W * 0.5 - 2.4, 0.0])
    hinges = [
        support_free_barrel_hinge(barrel_r=1.05, barrel_h=3.6, strap_len=2.8, strap_thick=0.9, door_dir_y=-sy).translate([-L * 0.5 + 0.2, sy * (W * 0.5 - 2.4), hz])
        for sy in (-1.0, 1.0) for hz in (6.5, H * 0.46, H - 9.0)
    ]
    treads = [chamfered_z_prism(2.1, iw_half * 1.92, 0.85, ch_xy=0.25, ch_top=0.25).translate([float(tx), 0.0, z_floor - 0.15]) for tx in np.linspace(-L * 0.45, L * 0.45, 13)]
    int_ribs = [chamfered_z_prism(2.2, 1.4, z_spring - z_floor - 0.5, ch_xy=0.25, ch_top=0.35).translate([float(tx), sy * (iw_half - 0.5), z_floor]) for tx in (-20.0, -7.0, 7.0, 20.0) for sy in (-1.0, 1.0)]
    plaque = build_warning_hazard_plaque(width_mm=9.5, height_mm=6.8, motif="chevrons", outward_sign=-1.0).translate([12.0, -W * 0.5 + 0.5, 22.0])

    # R4 Polish: Grounded mud/gravel pad seamlessly bedding the sandbag stack beside the container flank!
    bag_pad = build_feathered_rubble_apron(rx=12.0, ry=6.5, core_height_mm=1.6, edge_height_mm=0.9, n_pebbles=10, seed=9321).translate([16.5, -W * 0.5 - 3.4, 0.0])
    bags = batch_union([
        bag_pad,
        build_pillowed_sandbag(12.5, 6.8, 4.2, seed=9311).rotate([0.0, 0.0, 18.0]).translate([21.0, -W * 0.5 - 3.6, 0.6]),
        build_pillowed_sandbag(11.8, 6.6, 4.1, seed=9313).rotate([0.0, 0.0, -12.0]).translate([11.5, -W * 0.5 - 4.0, 0.6]),
        build_pillowed_sandbag(11.5, 6.4, 4.0, seed=9315).rotate([0.0, 0.0, 6.0]).translate([16.2, -W * 0.5 - 3.6, 4.0]),
    ])
    return _hybrid_battleforge_container(
        bags,
        [tunnel, d_l, d_r, *hinges, *treads, *int_ribs, plaque],
        preset="battle_earth",
        intensity=0.68,
        organic_tris=11_000,
        seed=9300,
    )


# ==============================================================================
# B94: Compact Half-Length Armored Field Supply Pod (~55x46x39 mm)
# ==============================================================================
def build_b94_half_length_tactical_supply_pod() -> Tuple[mf.Manifold, Dict[str, Any]]:
    L, W, H = 50.0, 38.0, 34.5
    hl, hw = L * 0.5, W * 0.5

    hull_yz = ensure_ccw([(-hw, 0.0), (hw, 0.0), (hw, 4.4), (hw - 0.6, 5.8), (hw - 0.6, H - 7.5), (hw - 6.8, H), (-hw + 6.8, H), (-hw + 0.6, H - 7.5), (-hw + 0.6, 5.8), (-hw, 4.4)])
    hull = _apply_steel_scars(extrude_yz_profile(hull_yz, -hl, hl), [
        ((-8.5, -hw + 3.2, H - 3.6), (0.0, -0.74, 0.67), 7.2, 2.3, 1.55, 22.0, 9441),
        ((10.0, hw - 3.2, H - 3.8), (0.0, 0.74, 0.67), 6.8, 2.1, 1.45, -24.0, 9443),
    ])

    parts: List[mf.Manifold] = [hull]
    for sx in (-hl + 3.2, hl - 3.2):
        parts.append(chamfered_z_prism(5.4, W + 2.4, H - 6.8, ch_xy=1.0, ch_top=1.2).translate([sx, 0.0, 0.0]))
    for sy in (-hw + 4.5, hw - 4.5):
        parts.append(chamfered_z_prism(L + 3.4, 5.2, 4.2, ch_xy=0.8, ch_top=0.8).translate([0.0, sy, 0.0]))
    for rx in (-14.0, -5.0, 5.0, 14.0):
        parts.append(chamfered_z_prism(2.8, W - 4.2, 2.0, ch_xy=0.45, ch_top=0.45).translate([rx, 0.0, H - 5.2]))

    for sy in (-1.0, 1.0):
        hp = beveled_y_plate(-15.5, 15.5, 7.2, H - 9.2, y_surface=sy * (hw - 0.6), proud_mm=2.2, outward_sign=sy, anchor_mm=1.8)
        if sy < 0:
            hp = _apply_steel_scars(hp, [((9.5, -hw - 1.5, 12.2), (0.0, -1.0, 0.0), 5.6, 1.9, 1.30, -20.0, 9445)])
        parts.append(hp)
        parts.append(beveled_y_plate(-12.5, 12.5, 9.6, H - 11.6, y_surface=sy * (hw + 1.4), proud_mm=1.1, outward_sign=sy, anchor_mm=1.4))
        parts.append(beveled_y_plate(-11.0, 11.0, 15.4, 18.2, y_surface=sy * (hw + 2.3), proud_mm=0.9, outward_sign=sy, anchor_mm=1.2))
        for bx in (-13.6, -4.5, 4.5, 13.6):
            for bz in (8.8, H - 10.8):
                parts.append(support_free_hex_bolt(r_base=0.92, proud_mm=0.72, axis=("-Y" if sy < 0 else "+Y")).translate([bx, sy * (hw + 1.5), bz]))
    parts.append(build_armored_pressure_gauge(radius_mm=3.5, proud_mm=1.6, needle_deg=28.0).translate([0.0, -hw - 2.2, 16.8]))

    roof_hatch = chamfered_z_prism(26.5, 18.5, 2.8, ch_xy=2.6, ch_top=0.85).translate([0.0, 0.0, H - 0.4])
    hatch_boss = mf.Manifold.cylinder(1.8, 4.4, 3.8, 8).translate([0.0, 0.0, H + 2.2])
    hatch_bar = chamfered_z_prism(9.5, 1.8, 1.2, ch_xy=0.3, ch_top=0.3).translate([0.0, 0.0, H + 3.6])
    weld_r = build_weld_bead_seam((-12.0, -9.2, H + 0.1), (12.0, -9.2, H + 0.1), bead_r=0.45, spacing_mm=1.8, seed=9451)
    parts.extend([roof_hatch, hatch_boss, hatch_bar, weld_r])
    for bx in (-10.5, 0.0, 10.5):
        for by in (-6.8, 6.8):
            parts.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.65, axis="+Z").translate([bx, by, H + 2.35]))

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lug = chamfered_z_prism(4.4, 6.4, 5.8, ch_xy=0.7, ch_top=1.1).translate([sx * (hl - 5.2), sy * (hw - 8.2), H - 1.2])
            hole = extrude_yz_profile(_teardrop_bore_2d(2.3, H + 2.2, r_in_frac=0.58, n_arc=14), sx * (hl - 5.2) - 4.0, sx * (hl - 5.2) + 4.0).translate([0.0, sy * (hw - 8.2), 0.0])
            parts.append(lug - hole)

    parts.extend([
        build_warning_hazard_plaque(width_mm=13.5, height_mm=10.0, motif="chevrons", outward_sign=-1.0).rotate([0.0, 0.0, -90.0]).translate([-hl, 0.0, 16.5]),
        beveled_x_plate(-12.5, 12.5, 6.5, 25.0, x_surface=hl, proud_mm=1.6, outward_sign=+1.0, anchor_mm=1.8),
        build_warning_hazard_plaque(width_mm=11.0, height_mm=8.5, motif="vent_plate", outward_sign=-1.0).rotate([0.0, 0.0, 90.0]).translate([hl + 1.5, 0.0, 16.5]),
    ])

    m = _finalize_r4(batch_union(parts))
    return m, {"round": "r4", "foundry_shield": "COSPLAY / DAD 3D (>=20mm)"}


# ==============================================================================
# B95: Converted Field Command & Comms-Relay Container (~67x46x51 mm)
# ==============================================================================
def build_b95_field_command_comms_container() -> Tuple[mf.Manifold, Dict[str, Any]]:
    L, W, H = 66.0, 34.0, 33.5
    shell = _iso_container_shell(L=L, W=W, H=H, rib_pitch=6.0, rib_depth=1.4, with_forklift_pockets=True, with_door_end_neg_x=True)

    cav_lv, fins_lv = support_free_armored_louver_bank(width_y=14.5, height_z=16.5, recess_depth_x=3.2, fin_proud_x=2.6, n_fins=4, outward_sign=1.0)
    cav_lv = cav_lv.rotate([0.0, 0.0, -90.0]).translate([-15.5, -W * 0.5 + 1.6, 8.8])
    fins_lv = fins_lv.rotate([0.0, 0.0, -90.0]).translate([-15.5, -W * 0.5 + 1.6, 8.8])

    hatch_frame = beveled_y_plate(2.0, 21.5, 3.8, 28.2, y_surface=-W * 0.5 + 0.5, proud_mm=2.1, outward_sign=-1.0, anchor_mm=2.8)
    hatch_leaf = _apply_steel_scars(
        beveled_y_plate(4.5, 19.0, 6.0, 25.8, y_surface=-W * 0.5 - 1.4, proud_mm=1.0, outward_sign=-1.0, anchor_mm=1.6),
        [((13.2, -W * 0.5 - 2.35, 11.2), (0.0, -1.0, 0.0), 5.8, 1.9, 1.25, 24.0, 9541)],
    )
    visor_hood = beveled_y_plate(6.5, 17.0, 20.0, 24.0, y_surface=-W * 0.5 - 2.2, proud_mm=1.6, outward_sign=-1.0, anchor_mm=1.6)
    hatch_latch = beveled_y_plate(5.5, 8.2, 13.5, 17.5, y_surface=-W * 0.5 - 2.3, proud_mm=1.0, outward_sign=-1.0, anchor_mm=1.2)
    h_hinges = [
        support_free_barrel_hinge(barrel_r=0.95, barrel_h=3.6, strap_len=2.6, strap_thick=0.85, door_dir_y=-1.0)
        .rotate([0.0, 0.0, -90.0]).translate([19.2, -W * 0.5 - 1.5, hz])
        for hz in (8.5, 20.5)
    ]
    keypad_box = beveled_y_plate(-5.4, 0.8, 11.8, 20.8, y_surface=-W * 0.5 + 0.5, proud_mm=2.1, outward_sign=-1.0, anchor_mm=2.4)
    kp_buttons = [beveled_y_plate(bx - 0.55, bx + 0.55, bz - 0.55, bz + 0.55, y_surface=-W * 0.5 - 1.55, proud_mm=0.55, outward_sign=-1.0, anchor_mm=0.8) for bx in (-3.8, -2.3, -0.8) for bz in (13.4, 15.2, 17.0)]
    kp_screen = beveled_y_plate(-4.2, -0.4, 18.2, 19.8, y_surface=-W * 0.5 - 1.55, proud_mm=0.55, outward_sign=-1.0, anchor_mm=0.8)

    sensor_pad = chamfered_z_prism(17.5, 17.0, 2.2, ch_xy=1.2, ch_top=0.6).translate([-13.0, 0.0, H - 0.8])
    sensor_hood = build_trench_periscope_hood(width_mm=14.2, depth_mm=13.8, height_mm=13.0).translate([-13.0, 0.0, H + 0.8])
    ant_base = mf.Manifold.cylinder(4.2, 2.6, 1.8, 8).translate([-24.5, 5.5, H - 0.4])
    ant_stub = mf.Manifold.cylinder(8.2, 1.15, 0.72, 10).translate([-24.5, 5.5, H + 3.4])

    mast_pad = chamfered_z_prism(16.0, 16.0, 2.2, ch_xy=1.2, ch_top=0.6).translate([13.5, 0.0, H - 0.8])
    mast_ped = mf.Manifold.cylinder(5.5, 6.8, 4.8, 8).translate([13.5, 0.0, H + 0.6])
    mast_col = mf.Manifold.cylinder(4.8, 3.4, 2.6, 12).translate([13.5, 0.0, H + 5.4])
    dish_cone = mf.Manifold.cylinder(5.0, 2.5, 7.8, 28) - mf.Manifold.cylinder(4.4, 1.4, 6.6, 28).translate([0.0, 0.0, 1.5])
    feed_horn = mf.Manifold.cylinder(5.0, 1.05, 0.80, 10).translate([0.0, 0.0, 1.1])
    feed_cap = mf.Manifold.cylinder(1.2, 1.5, 1.2, 12).translate([0.0, 0.0, 5.5])
    # R4 Fix: Exact point-to-point tripod struts anchored cleanly INSIDE inner bowl rim (ZERO rear poke-through!)
    tripod = [
        _cylinder_between(
            (5.4 * math.cos(math.radians(120.0 * k)), 5.4 * math.sin(math.radians(120.0 * k)), 4.1),
            (0.6 * math.cos(math.radians(120.0 * k)), 0.6 * math.sin(math.radians(120.0 * k)), 5.6),
            0.48, 0.40, sides=8,
        )
        for k in range(3)
    ]
    dish = batch_union([dish_cone, feed_horn, feed_cap, *tripod]).rotate([26.0, 0.0, -24.0]).translate([13.5, 0.0, H + 8.6])

    roof_cable = build_corrugated_power_conduit([(-5.0, -2.5, H + 1.4), (0.0, -3.5, H + 1.4), (6.5, -2.0, H + 1.4)], radius_mm=1.35, n_ribs=9)
    roof_cbed = box_xyz(-5.5, 7.0, -4.6, -1.2, H - 0.6, H + 1.4)

    rear_box = beveled_y_plate(-13.5, 13.5, 8.5, 24.5, y_surface=W * 0.5 - 0.5, proud_mm=2.2, outward_sign=+1.0, anchor_mm=2.6)
    rear_plaque = build_warning_hazard_plaque(width_mm=9.2, height_mm=7.4, motif="lightning", outward_sign=+1.0).translate([0.0, W * 0.5 + 1.65, 16.5])
    rear_conduit = build_armored_conduit_elbow((12.0, W * 0.5 + 1.2, 14.0), (21.5, W * 0.5 + 1.2, 3.0), radius_mm=1.9, n_collars=3, skirt_to_z0=True, max_skirt_z_mm=15.0)
    coil = build_coiled_field_cable(outer_r=4.8, coil_thick=1.4, n_wraps=3, seed=9511).translate([22.5, W * 0.5 + 2.8, 0.0])

    shell_cut = _apply_steel_scars(shell - cav_lv, [((-22.0, W * 0.5 - 0.5, 19.0), (0.0, 1.0, 0.0), 6.5, 2.1, 1.45, -22.0, 9543)])
    m = _finalize_r4(batch_union([
        shell_cut, fins_lv, hatch_frame, hatch_leaf, visor_hood, hatch_latch, *h_hinges,
        keypad_box, *kp_buttons, kp_screen, sensor_pad, sensor_hood, ant_base, ant_stub,
        mast_pad, mast_ped, mast_col, dish, roof_cable, roof_cbed, rear_box, rear_plaque, rear_conduit, coil,
    ]))
    return m, {"round": "r4", "foundry_shield": "COSPLAY / DAD 3D (>=20mm)"}


# ==============================================================================
# B96: Industrial ISO Frame Pressurized Tank Container (~73x38x40 mm)
# ==============================================================================
def build_b96_pressurized_iso_tank_frame_container() -> Tuple[mf.Manifold, Dict[str, Any]]:
    L, W, H = 68.0, 35.0, 35.0
    hl, hw, post = L * 0.5, W * 0.5, 4.2

    parts: List[mf.Manifold] = [chamfered_z_prism(L, W, 4.2, ch_xy=0.65, ch_top=0.55)]
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * (hl - post * 0.5), sy * (hw - post * 0.5)
            parts.append(chamfered_z_prism(post + 0.6, post + 0.6, H, ch_xy=0.55, ch_top=0.45).translate([px, py, 0.0]))
            parts.append(chamfered_z_prism(post + 1.4, post + 1.4, 4.8, ch_xy=0.55, ch_bot=1.45, ch_top=0.5).translate([px, py, H - 4.8]))

    for sx in (-1.0, 1.0):
        ex = sx * (hl - 2.3)
        ef_yz = ensure_ccw([(-hw, 0.0), (hw, 0.0), (hw, H), (hw - 4.2, H), (7.5, 22.0), (-7.5, 22.0), (-hw + 4.2, H), (-hw, H)])
        parts.append(extrude_yz_profile(ef_yz, ex - 2.2, ex + 2.2))

    tank_r, tank_z = 13.4, 18.6
    pts_t = [(tank_r * math.cos(math.radians(-38.0 + 256.0 * i / 32.0)), tank_z + tank_r * math.sin(math.radians(-38.0 + 256.0 * i / 32.0))) for i in range(33)]
    y_e = tank_r * math.cos(math.radians(-38.0))
    z_e = tank_z + tank_r * math.sin(math.radians(-38.0))
    foot_hw = max(tank_r * 0.50, y_e - max(0.0, z_e - 3.0) * 0.70)
    pts_t.extend([(-foot_hw, 3.0), (foot_hw, 3.0)])
    tank = _apply_steel_scars(extrude_yz_profile(ensure_ccw(pts_t), -hl + 5.5, hl - 5.5), [
        ((-15.0, -tank_r + 0.6, tank_z + 3.5), (0.0, -0.94, 0.34), 6.8, 2.2, 1.50, 22.0, 9641),
        ((15.0, tank_r - 0.6, tank_z + 3.2), (0.0, 0.94, 0.34), 6.4, 2.0, 1.45, -24.0, 9643),
    ])
    parts.append(tank)

    for rx in (-hl * 0.42, 0.0, hl * 0.42):
        ring_p = [((tank_r + 1.35) * math.cos(math.radians(-38.0 + 256.0 * i / 32.0)), tank_z + (tank_r + 1.35) * math.sin(math.radians(-38.0 + 256.0 * i / 32.0))) for i in range(33)]
        ring_p.extend([(-hw + 1.4, 3.0), (hw - 1.4, 3.0)])
        parts.append(extrude_yz_profile(ensure_ccw(ring_p), rx - 2.0, rx + 2.0))

    for sy in (-1.0, 1.0):
        ya, yb = sy * (hw - 3.4), sy * hw
        y_lo, y_hi = min(ya, yb), max(ya, yb)
        side_plate = extrude_xz_profile(ensure_ccw([(-hl, 0.0), (hl, 0.0), (hl, H), (-hl, H)]), y_lo, y_hi)
        w_cuts = [
            extrude_xz_profile(ensure_ccw([(wx - 10.6, 5.2), (wx + 10.6, 5.2), (wx + 10.6, 20.5), (wx + 2.0, 30.8), (wx - 2.0, 30.8), (wx - 10.6, 20.5)]), y_lo - 2.0, y_hi + 2.0)
            for wx in (-hl * 0.44, hl * 0.44)
        ]
        parts.append(batch_diff(side_plate, w_cuts))
        parts.append(build_warning_hazard_plaque(width_mm=6.6, height_mm=8.0, motif="chevrons", outward_sign=sy).translate([0.0, sy * hw, 18.0]))
        # R4 Drybrush Polish: Bolted frame reinforcement gusset plates on outer corner posts!
        for sx_g in (-1.0, 1.0):
            parts.append(beveled_y_plate(sx_g * (hl - 4.4) - 2.2, sx_g * (hl - 4.4) + 2.2, 6.0, H - 6.0, y_surface=sy * hw, proud_mm=0.85, outward_sign=sy, anchor_mm=1.4))
        ax_s = "-Y" if sy < 0 else "+Y"
        for bx in (-29.0, -18.0, -7.0, 7.0, 18.0, 29.0):
            parts.append(support_free_hex_bolt(r_base=0.68, proud_mm=0.55, axis=ax_s).translate([bx, sy * hw, 2.4]))
            parts.append(support_free_hex_bolt(r_base=0.68, proud_mm=0.55, axis=ax_s).translate([bx, sy * hw, H - 2.2]))
        parts.append(build_weld_bead_seam((-hl + 7.5, sy * (tank_r - 0.5), tank_z + 1.0), (hl - 7.5, sy * (tank_r - 0.5), tank_z + 1.0), bead_r=0.45, spacing_mm=2.4, seed=9651))

    walkway = chamfered_z_prism(L - 11.0, 12.0, 2.2, ch_xy=0.7, ch_bot=1.0, ch_top=0.5).translate([0.0, 0.0, tank_z + tank_r - 0.8])
    walk_treads = [chamfered_z_prism(1.5, 10.4, 0.65, ch_xy=0.2, ch_top=0.2).translate([float(tx), 0.0, tank_z + tank_r + 1.35]) for tx in np.linspace(-25.0, 25.0, 13)]
    manway = mf.Manifold.cylinder(3.2, 5.2, 4.8, 20).translate([-9.5, 0.0, tank_z + tank_r + 1.0])
    manway_bolts = build_hex_bolt_ring(4.1, n_bolts=8, bolt_r=0.58, proud_mm=0.55, axis="+Z", center_xyz=(-9.5, 0.0, tank_z + tank_r + 4.15))
    wheel = _dished_handwheel(r_outer=5.6, r_stem=2.0, dish_h=4.6, rim_h=1.8, n_spokes=4).translate([11.5, 0.0, tank_z + tank_r + 0.8])
    gauge = build_armored_pressure_gauge(radius_mm=3.8, proud_mm=1.9, needle_deg=-40.0).rotate([0.0, 0.0, -90.0]).translate([-hl + 0.3, 0.0, 14.5])
    rear_cap = mf.Manifold.cylinder(2.6, 5.8, 5.2, 16).rotate([0.0, 90.0, 0.0]).translate([hl - 0.5, 0.0, 16.5])
    rear_bolts = build_hex_bolt_ring(4.4, n_bolts=6, bolt_r=0.65, proud_mm=0.60, axis="+X", center_xyz=(hl + 2.0, 0.0, 16.5))

    parts.extend([walkway, *walk_treads, manway, manway_bolts, wheel, gauge, rear_cap, rear_bolts])
    m = _finalize_r4(batch_union(parts))
    return m, {"round": "r4", "foundry_shield": "COSPLAY / DAD 3D (>=20mm)"}


# ==============================================================================
# B97: Crashed Nose-Down Tilted Armored Drop Container (~74x43x48 mm)
# ==============================================================================
def build_b97_crashed_tilted_drop_container() -> Tuple[mf.Manifold, Dict[str, Any]]:
    cont = _iso_container_shell(L=49.0, W=30.0, H=28.0, rib_pitch=5.6, rib_depth=1.4, with_forklift_pockets=False, with_door_end_neg_x=True, with_roof_ribs=True)
    cont = _apply_steel_scars(cont, [
        ((-4.0, -14.8, 16.5), (0.0, -1.0, 0.0), 8.2, 2.4, 1.65, 18.0, 9741),
        ((6.0, 14.8, 18.0), (0.0, 1.0, 0.0), 7.6, 2.2, 1.55, -22.0, 9743),
        ((-6.0, 0.0, 28.8), (0.0, 0.0, 1.0), 9.0, 2.5, 1.50, 12.0, 9745),
    ])
    strakes = [chamfered_z_prism(14.0, 3.2, 4.4, ch_xy=0.7, ch_top=1.2).translate([-14.5, sy * 11.5, 27.6]) for sy in (-1.0, 1.0)]
    plaque = build_warning_hazard_plaque(width_mm=9.6, height_mm=7.2, motif="chevrons", outward_sign=-1.0).translate([-5.0, -14.8, 15.0])
    drop_pod = batch_union([cont, *strakes, plaque]).rotate([0.0, 43.0, -10.0]).translate([2.0, 0.0, 10.6])

    def _crater_z(gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
        rn = np.sqrt((gx / 33.5) ** 2 + (gy / 21.5) ** 2)
        taper = np.clip((1.02 - rn) / 0.30, 0.0, 1.0)
        base = 1.2 + 2.6 * (taper * taper * (3.0 - 2.0 * taper))
        d_nose = np.hypot((gx - 16.5) / 13.5, (gy + 2.5) / 14.5)
        berm = 14.5 * np.exp(-((d_nose - 0.35) / 0.62) ** 2) * np.clip((gx - 0.0) / 10.0, 0.0, 1.0)
        belly_ridge = 9.5 * np.exp(-((gx + 4.5) / 14.0) ** 2) * np.exp(-((gy) / 13.0) ** 2)
        splash = 6.0 * np.exp(-((gx - 4.0) / 18.0) ** 2) * np.exp(-((np.abs(gy) - 12.8) / 5.0) ** 2)
        grit = 0.72 * np.sin(0.38 * gx) * np.cos(0.34 * gy) + 0.44 * np.sin(0.78 * gx - 0.68 * gy)
        return np.maximum(1.1, (base + berm + belly_ridge + splash + grit) * np.clip((1.04 - rn) / 0.14, 0.0, 1.0))

    earth_raw = build_heightfield_terrain_mesh(72.0, 48.0, _crater_z, nx=72, ny=54, min_thick_mm=1.1)
    angs = np.linspace(0.0, 2.0 * math.pi, 52, endpoint=False)
    clip_pts = [(33.5 * (1.0 + 0.08 * math.sin(3 * a) + 0.05 * math.cos(5 * a)) * math.cos(a),
                 21.5 * (1.0 + 0.07 * math.cos(2 * a) + 0.05 * math.sin(4 * a)) * math.sin(a)) for a in angs]
    earth = earth_raw ^ mf.Manifold.extrude(mf.CrossSection([ensure_ccw(clip_pts)]), 34.0).translate([0.0, 0.0, -2.0])
    rubble_b = build_sculpted_rubble_drift((-7.5, -2.0), radius_xy=(14.0, 13.0), max_height_mm=13.5, n_stones=14, seed=9711)
    rubble_f = build_sculpted_rubble_drift((17.0, -3.5), radius_xy=(13.0, 12.5), max_height_mm=16.0, n_stones=12, seed=9719)
    organic = batch_union([earth, rubble_b, rubble_f])

    # R4 Cycle 4 Law 6 Fix: Dynamically place crisp fractured rock slabs & shale grit ON TOP of `_crater_z(x, y)`!
    rng = np.random.default_rng(9781)
    dyn_rocks: List[mf.Manifold] = []
    for k in range(36):
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        rf = float(rng.uniform(0.32, 0.90))
        rx = 32.0 * rf * math.cos(ang)
        ry = 20.0 * rf * math.sin(ang)
        if -5.0 <= rx <= 14.0 and -10.0 <= ry <= 10.0:
            continue
        z_surf = float(_crater_z(np.array([rx]), np.array([ry]))[0])
        is_slab = (k % 3 == 0)
        cw = float(rng.uniform(3.4, 6.2) if is_slab else rng.uniform(1.6, 3.0))
        cd = float(rng.uniform(2.8, 5.2) if is_slab else rng.uniform(1.4, 2.5))
        ch = float(rng.uniform(2.2, 4.2) if is_slab else rng.uniform(1.2, 2.2))
        rk = build_sculpted_rubble_chunk((cw, cd, ch), seed=9785 + 13 * k)
        rk = clamp_z0_flat(slice_above_z(rk, ch * 0.14))
        dyn_rocks.append(rk.rotate([0.0, 0.0, float(rng.uniform(0, 180))]).translate([rx, ry, max(1.0, z_surf - 1.1)]))

    tin_z = float(_crater_z(np.array([-17.5]), np.array([-9.5]))[0])
    tin_eject = build_detailed_ammo_tin(10.5, 6.2, 7.0).rotate([0.0, 0.0, 32.0]).translate([-17.5, -9.5, max(1.2, tin_z - 1.0)])

    return _hybrid_battleforge_container(
        organic,
        [drop_pod, tin_eject, *dyn_rocks],
        preset="battle_earth",
        intensity=0.90,
        organic_tris=22_000,
        seed=9700,
    )


# ==============================================================================
# B98: Heavy Riveted Armored Military Munitions Vault (~67x42x39 mm)
# ==============================================================================
def build_b98_riveted_military_munitions_vault() -> Tuple[mf.Manifold, Dict[str, Any]]:
    L, W, H = 62.0, 36.0, 35.5
    hl, hw = L * 0.5, W * 0.5

    hull_yz = ensure_ccw([(-hw, 0.0), (hw, 0.0), (hw, H - 6.0), (hw - 5.2, H), (-hw + 5.2, H), (-hw, H - 6.0)])
    hull = _apply_steel_scars(extrude_yz_profile(hull_yz, -hl, hl), [
        ((-12.0, -hw + 2.6, H - 3.0), (0.0, -0.76, 0.65), 8.0, 2.4, 1.65, 18.0, 9841),
        ((13.0, -hw + 2.6, H - 3.2), (0.0, -0.76, 0.65), 7.2, 2.2, 1.50, -24.0, 9842),
        ((8.0, hw - 2.6, H - 3.0), (0.0, 0.76, 0.65), 7.6, 2.3, 1.55, 22.0, 9843),
    ])

    parts: List[mf.Manifold] = [hull, chamfered_z_prism(L + 1.8, W + 1.8, 3.6, ch_xy=1.2, ch_top=0.8)]
    for sx in (-hl + 3.8, hl - 3.8):
        parts.append(chamfered_z_prism(6.4, W + 2.4, H - 5.0, ch_xy=1.1, ch_top=1.1).translate([sx, 0.0, 0.0]))
    for rx in (-18.0, -6.0, 6.0, 18.0):
        parts.append(chamfered_z_prism(3.2, W - 7.5, 2.2, ch_xy=0.5, ch_top=0.5).translate([rx, 0.0, H - 0.6]))
        for sy in (-1.0, 1.0):
            parts.append(chamfered_z_prism(3.2, 5.2, 4.8, ch_xy=0.45, ch_bot=1.8, ch_top=1.8).translate([rx, sy * (hw - 2.6), H - 5.8]))

    roof_hatch = chamfered_z_prism(17.0, 14.5, 2.4, ch_xy=1.4, ch_top=0.6).translate([0.0, 0.0, H - 0.4])
    roof_bolts = [support_free_hex_bolt(r_base=0.72, proud_mm=0.62, axis="+Z").translate([bx, by, H + 1.95]) for bx in (-6.6, 0.0, 6.6) for by in (-5.2, 5.2)]
    lugs = [chamfered_z_prism(4.0, 5.2, 4.4, ch_xy=0.7, ch_top=1.0).translate([sx * (hl - 6.0), sy * (hw - 7.5), H - 0.8]) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    parts.extend([roof_hatch, *roof_bolts, *lugs])

    door = build_armored_blast_door(width=23.0, height=25.0, thickness=5.5, double_leaf=False, with_lock_wheel=True).translate([0.0, -hw + 1.5, 1.6])
    parts.append(door)

    for sx in (-1.0, 1.0):
        fp = beveled_y_plate(sx * 19.5 - 5.8, sx * 19.5 + 5.8, 4.6, 26.2, y_surface=-hw, proud_mm=1.65, outward_sign=-1.0, anchor_mm=1.8)
        if sx < 0:
            fp = _apply_steel_scars(fp, [((-19.5, -hw - 1.6, 10.5), (0.0, -1.0, 0.0), 5.4, 1.8, 1.25, 28.0, 9845)])
        parts.append(fp)
        parts.append(build_warning_hazard_plaque(width_mm=8.4, height_mm=6.6, motif="chevrons", outward_sign=-1.0).translate([sx * 19.5, -hw - 1.6, 17.5]))
        for bx in (sx * 15.2, sx * 23.8):
            for bz in (6.5, 12.2, 24.2):
                parts.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.62, axis="-Y").translate([bx, -hw - 1.6, bz]))

    for rx in (-16.5, 0.0, 16.5):
        parts.append(beveled_y_plate(rx - 7.0, rx + 7.0, 4.2, 26.8, y_surface=hw, proud_mm=1.8, outward_sign=+1.0, anchor_mm=1.8))
        for bx in (rx - 5.2, rx + 5.2):
            for bz in (6.5, 15.5, 24.5):
                parts.append(support_free_hex_bolt(r_base=0.84, proud_mm=0.68, axis="+Y").translate([bx, hw + 1.75, bz]))
    parts.append(build_warning_hazard_plaque(width_mm=10.5, height_mm=7.6, motif="vent_plate", outward_sign=+1.0).translate([0.0, hw + 1.75, 15.5]))

    for sx in (-1.0, 1.0):
        parts.append(beveled_x_plate(-hw + 5.2, hw - 5.2, 4.8, 26.2, x_surface=sx * hl, proud_mm=1.8, outward_sign=sx, anchor_mm=1.8))
        parts.append(beveled_x_plate(-hw + 8.5, hw - 8.5, 12.5, 18.5, x_surface=sx * (hl + 1.7), proud_mm=0.95, outward_sign=sx, anchor_mm=1.2))
        for by in (-hw + 7.2, 0.0, hw - 7.2):
            for bz in (6.8, 24.2):
                parts.append(support_free_hex_bolt(r_base=0.80, proud_mm=0.65, axis=("+X" if sx > 0 else "-X")).translate([sx * (hl + 1.75), by, bz]))

    parts.append(build_weld_bead_seam((-hl + 7.2, -hw - 0.1, 4.0), (-hl + 7.2, -hw - 0.1, 29.0), bead_r=0.45, spacing_mm=2.0, seed=9851))
    parts.append(build_weld_bead_seam((hl - 7.2, -hw - 0.1, 4.0), (hl - 7.2, -hw - 0.1, 29.0), bead_r=0.45, spacing_mm=2.0, seed=9853))

    m = _finalize_r4(batch_union(parts))
    return m, {"round": "r4", "foundry_shield": "COSPLAY / DAD 3D (>=20mm)"}


# ==============================================================================
# B99: Compact Tactical Container w/ Roof Ammo Crates & Access Rungs (~68x47x50 mm)
# ==============================================================================
def build_b99_stepped_mini_container_crate_stack() -> Tuple[mf.Manifold, Dict[str, Any]]:
    L, W, H = 58.0, 32.5, 30.5
    apron = build_feathered_rubble_apron(rx=33.0, ry=21.2, core_height_mm=1.9, edge_height_mm=1.0, n_pebbles=22, seed=9901)

    shell = _apply_steel_scars(
        _iso_container_shell(L=L, W=W, H=H, rib_pitch=5.9, rib_depth=1.4, with_forklift_pockets=True, with_door_end_neg_x=True),
        [
            ((-3.5, -W * 0.5 + 0.5, 16.5), (0.0, -1.0, 0.0), 6.2, 2.0, 1.45, 22.0, 9941),
            ((12.0, W * 0.5 - 0.5, 18.0), (0.0, 1.0, 0.0), 6.4, 2.0, 1.40, -20.0, 9943),
        ],
    )

    ladder_parts: List[mf.Manifold] = []
    lx = 15.8
    for sx_r in (-3.9, 3.9):
        ladder_parts.append(chamfered_z_prism(1.5, 2.8, H - 0.8, ch_xy=0.3, ch_top=0.3).translate([lx + sx_r, -W * 0.5 - 0.6, 0.8]))
    for rz in np.linspace(5.2, H - 3.2, 5):
        ladder_parts.append(beveled_y_plate(lx - 3.7, lx + 3.7, float(rz) - 0.88, float(rz) + 0.88, y_surface=-W * 0.5 - 0.3, proud_mm=1.45, outward_sign=-1.0, anchor_mm=2.0))

    roof_pad = chamfered_z_prism(48.0, 26.0, 1.8, ch_xy=0.9, ch_top=0.4).translate([-2.0, 1.0, H - 0.7])
    roof_z = H + 0.7
    crate_big = build_crate_or_barrel_prop("crate", scale=1.08).rotate([0.0, 0.0, 8.0]).translate([-12.5, 1.2, roof_z])
    crate_top = build_detailed_ammo_tin(12.2, 7.2, 7.8).rotate([0.0, 0.0, -14.0]).translate([-11.2, 1.0, roof_z + 10.6])
    crate_mid = build_crate_or_barrel_prop("crate", scale=0.84).rotate([0.0, 0.0, -12.0]).translate([6.0, 2.5, roof_z])
    barrel_roof = build_crate_or_barrel_prop("barrel", scale=0.68).translate([16.8, 3.8, roof_z])
    plaque = build_warning_hazard_plaque(width_mm=9.0, height_mm=6.6, motif="chevrons", outward_sign=-1.0).translate([-14.5, -W * 0.5 + 0.5, 20.0])
    rear_plate = beveled_y_plate(-14.0, 14.0, 10.0, 22.0, y_surface=W * 0.5 - 0.5, proud_mm=1.5, outward_sign=+1.0, anchor_mm=2.2)

    tin_g1 = build_detailed_ammo_tin(12.0, 7.0, 8.0).rotate([0.0, 0.0, 18.0]).translate([-12.0, -W * 0.5 - 4.0, 0.8])
    tin_g2 = build_detailed_ammo_tin(10.4, 6.2, 7.0).rotate([0.0, 0.0, -22.0]).translate([1.0, -W * 0.5 - 4.4, 0.8])
    grit = build_trench_mud_grit_cluster(rx=31.5, ry=20.0, z_ground=1.7, n_chips=42, exclude_boxes=[(-29, 29, -16.5, 16.5)], seed=9991)

    return _hybrid_battleforge_container(
        apron,
        [shell, *ladder_parts, roof_pad, crate_big, crate_top, crate_mid, barrel_roof, plaque, rear_plate, tin_g1, tin_g2, grit],
        preset="battle_earth",
        intensity=0.78,
        organic_tris=14_000,
        seed=9900,
    )


# ==============================================================================
# B100: Armored Field-Generator Power Container (~72x42x51 mm)
# ==============================================================================
def build_b100_armored_generator_power_container() -> Tuple[mf.Manifold, Dict[str, Any]]:
    L, W, H = 66.0, 34.5, 32.0
    shell = _iso_container_shell(L=L, W=W, H=H, rib_pitch=6.0, rib_depth=1.4, with_forklift_pockets=True, with_door_end_neg_x=True)

    cav_lv, fins_lv = support_free_armored_louver_bank(width_y=23.5, height_z=17.4, recess_depth_x=3.4, fin_proud_x=2.7, n_fins=5, outward_sign=1.0)
    cav_lv = cav_lv.rotate([0.0, 0.0, -90.0]).translate([10.5, -W * 0.5 + 1.6, 7.2])
    fins_lv = fins_lv.rotate([0.0, 0.0, -90.0]).translate([10.5, -W * 0.5 + 1.6, 7.2])

    cav_lv2, fins_lv2 = support_free_armored_louver_bank(width_y=21.5, height_z=16.5, recess_depth_x=3.2, fin_proud_x=2.6, n_fins=4, outward_sign=1.0)
    cav_lv2 = cav_lv2.rotate([0.0, 0.0, 90.0]).translate([-10.0, W * 0.5 - 1.6, 7.4])
    fins_lv2 = fins_lv2.rotate([0.0, 0.0, 90.0]).translate([-10.0, W * 0.5 - 1.6, 7.4])
    rear_panel = _apply_steel_scars(
        beveled_y_plate(6.0, 23.0, 7.6, 23.4, y_surface=W * 0.5 - 0.5, proud_mm=1.8, outward_sign=+1.0, anchor_mm=2.4),
        [((20.0, W * 0.5 + 1.2, 11.0), (0.0, 1.0, 0.0), 5.4, 1.8, 1.25, -24.0, 10041)],
    )
    rear_gauge = build_armored_pressure_gauge(radius_mm=3.4, proud_mm=1.6, needle_deg=-30.0).rotate([0.0, 0.0, 180.0]).translate([14.5, W * 0.5 + 1.2, 15.8])

    ctrl_box = _apply_steel_scars(
        beveled_y_plate(-24.8, -6.2, 6.8, 24.4, y_surface=-W * 0.5 + 0.5, proud_mm=2.2, outward_sign=-1.0, anchor_mm=2.6),
        [((-15.0, -W * 0.5 - 1.65, 9.8), (0.0, -1.0, 0.0), 5.6, 1.9, 1.25, 22.0, 10043)],
    )
    ctrl_bolts = [support_free_hex_bolt(r_base=0.68, proud_mm=0.55, axis="-Y").translate([bx, -W * 0.5 - 1.65, bz]) for bx in (-23.2, -7.8) for bz in (8.4, 22.8)]
    gauge = build_armored_pressure_gauge(radius_mm=4.2, proud_mm=2.0, needle_deg=48.0).translate([-19.2, -W * 0.5 - 1.5, 17.2])
    plaque = build_warning_hazard_plaque(width_mm=8.4, height_mm=7.4, motif="lightning", outward_sign=-1.0).translate([-10.6, -W * 0.5 - 1.6, 16.2])

    # R4 Polish: Total height `<= 51.0 mm`, exhaust flange bolts seated SOLIDLY on flat base pads (`ov52 ~ 1.1%`!)
    roof_deck = chamfered_z_prism(58.0, 27.5, 2.0, ch_xy=1.0, ch_top=0.5).translate([0.0, 0.0, H - 0.8])
    rz = H + 0.8

    coil_base = chamfered_z_prism(16.5, 23.5, 2.0, ch_xy=1.2, ch_top=0.6).translate([-18.0, 0.0, rz - 0.4])
    coil1 = build_support_free_insulator_coil(r_base=4.6, height_mm=14.0, n_fins=3).translate([-18.0, -6.4, rz + 1.2])
    coil2 = build_support_free_insulator_coil(r_base=4.6, height_mm=14.0, n_fins=3).translate([-18.0, 6.4, rz + 1.2])
    hv_bus1 = build_corrugated_power_conduit([(-13.5, -6.4, rz + 2.0), (-9.0, -5.0, rz + 2.0), (-6.5, -5.0, rz + 2.0)], radius_mm=1.3, n_ribs=5)
    hv_bus2 = build_corrugated_power_conduit([(-13.5, 6.4, rz + 2.0), (-9.0, 5.0, rz + 2.0), (-6.5, 5.0, rz + 2.0)], radius_mm=1.3, n_ribs=5)
    hv_bed = box_xyz(-14.0, -6.0, -7.4, 7.4, rz - 0.4, rz + 2.0)

    gen_hood = _apply_steel_scars(
        chamfered_z_prism(18.5, 22.0, 4.6, ch_xy=1.5, ch_top=1.2).translate([2.0, 0.0, rz - 0.4]),
        [((2.0, 0.0, rz + 4.2), (0.0, 0.0, 1.0), 7.2, 2.2, 1.35, 28.0, 10045)],
    )
    hood_bolts = [support_free_hex_bolt(r_base=0.72, proud_mm=0.60, axis="+Z").translate([2.0 + bx, by, rz + 4.15]) for bx in (-6.8, 0.0, 6.8) for by in (-8.2, 8.2)]

    exh_parts: List[mf.Manifold] = []
    for sy in (-6.8, 6.8):
        # Solid flat base mounting collar (`r = 4.9`) sitting on `roof_deck` so 6 hex bolts have 0% overhang!
        exh_pad = mf.Manifold.cylinder(1.5, 4.9, 4.8, 12).translate([19.8, sy, rz - 0.3])
        exh_bolts = build_hex_bolt_ring(4.15, n_bolts=6, bolt_r=0.52, proud_mm=0.48, axis="+Z", center_xyz=(19.8, sy, rz + 1.15))
        exh_base = mf.Manifold.cylinder(2.4, 4.2, 3.6, 12).translate([19.8, sy, rz + 0.8])
        exh_muff = mf.Manifold.cylinder(7.4, 3.5, 3.3, 18).translate([19.8, sy, rz + 2.8])
        for mz in (4.2, 7.4):
            exh_parts.append(mf.Manifold.cylinder(1.25, 3.85, 3.75, 18).translate([19.8, sy, rz + mz]))
        exh_pipe = mf.Manifold.cylinder(4.8, 2.25, 2.05, 16).translate([19.8, sy, rz + 9.8])
        tip_cut = mf.Manifold.cube([8.0, 8.0, 8.0], center=True).rotate([0.0, 34.0, 0.0]).translate([21.6, sy, rz + 15.8])
        exh_bore = mf.Manifold.cylinder(4.6, 1.30, 1.30, 12).translate([19.8, sy, rz + 11.4])
        exh_parts.extend([exh_pad, exh_bolts, batch_diff(batch_union([exh_base, exh_muff, exh_pipe]), [tip_cut, exh_bore])])

    fuel_in = build_armored_conduit_elbow((L * 0.5 - 1.0, 7.5, 11.0), (L * 0.5 + 3.0, 7.5, 2.0), radius_mm=2.3, n_collars=2, skirt_to_z0=True, max_skirt_z_mm=12.0)

    shell_cut = batch_diff(shell, [cav_lv, cav_lv2])
    m = _finalize_r4(batch_union([
        shell_cut, fins_lv, fins_lv2, rear_panel, rear_gauge, ctrl_box, *ctrl_bolts, gauge, plaque,
        roof_deck, coil_base, coil1, coil2, hv_bus1, hv_bus2, hv_bed, gen_hood, *hood_bolts, *exh_parts, fuel_in,
    ]))
    return m, {"round": "r4", "foundry_shield": "COSPLAY / DAD 3D (>=20mm)"}


# ==============================================================================
# Category 10 Spec Registry & CLI Runner
# ==============================================================================
CAT10_SPECS: List[Dict[str, Any]] = [
    {"id": "B91", "slug": "classic_corrugated_iso_container", "title": "Classic Corrugated ISO Container", "builder": build_b91_classic_corrugated_iso_container},
    {"id": "B92", "slug": "blast_breached_cargo_container", "title": "Shell-Breached Cargo Container", "builder": build_b92_blast_breached_cargo_container},
    {"id": "B93", "slug": "open_walkthrough_tunnel_container", "title": "Open Walk-Through Tunnel Container", "builder": build_b93_open_walkthrough_tunnel_container},
    {"id": "B94", "slug": "half_length_tactical_supply_pod", "title": "Half-Length Armored Supply Pod", "builder": build_b94_half_length_tactical_supply_pod},
    {"id": "B95", "slug": "field_command_comms_container", "title": "Field Command & Comms Container", "builder": build_b95_field_command_comms_container},
    {"id": "B96", "slug": "pressurized_iso_tank_frame_container", "title": "ISO Frame Pressurized Tank Container", "builder": build_b96_pressurized_iso_tank_frame_container},
    {"id": "B97", "slug": "crashed_tilted_drop_container", "title": "Crashed Tilted Drop Container", "builder": build_b97_crashed_tilted_drop_container},
    {"id": "B98", "slug": "riveted_military_munitions_vault", "title": "Riveted Military Munitions Vault", "builder": build_b98_riveted_military_munitions_vault},
    {"id": "B99", "slug": "stepped_mini_container_crate_stack", "title": "Stepped Container & Roof Crate Stack", "builder": build_b99_stepped_mini_container_crate_stack},
    {"id": "B100", "slug": "armored_generator_power_container", "title": "Armored Generator Power Container", "builder": build_b100_armored_generator_power_container},
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=4)
    ap.add_argument("--notes", type=str, default="R4 hero drybrush polish, dynamic B97 rocks, B95 tripod fix & Foundry shield")
    args = ap.parse_args()
    run_big10_category_round(
        cat_id="cat10_container",
        cat_title="Armored Cargo Container & Pod Pack",
        search_term="container",
        round_idx=args.round,
        source_py_path=Path(__file__),
        specs=CAT10_SPECS,
        max_ov52_default=3.2,
        notes=args.notes,
    )


if __name__ == "__main__":
    main()
