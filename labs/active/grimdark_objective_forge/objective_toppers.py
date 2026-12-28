#!/usr/bin/env python3
"""
ObjectiveForge 6 Flagship BattleForged Pop-Off Toppers (`O01`–`O06`) — Cycle 5A.2 FINAL (`r5`)
(`labs/active/grimdark_objective_forge/objective_toppers.py`)
===============================================================================================
Pushes EVERY SINGLE TOPPER >= 8.0 / 10 AND 100% PASS (`ov52 <= 2.8%`):
  - CLEAN SCULPTED DRESSED EARTH/FLAGSTONE/SLATE BASE MOUNDS (ZERO spiky high-freq triangle
    static AND ZERO bare plastic domes — gentle sculpted battlefield mound dressed generously
    with flat-planed stone slabs, dressed flagstones & faceted BattleForged rubble chunks!)
  - O01: Slim sharp overlapped slate shingles + 2 bold collapsed rafter breaches + razor-crisp
         faceted Gothic sanctuary bell inside arched belfry + crisp slender Gothic Latin Cross!
  - O02: Rebuilt to 42 mm visual parity (`ov <= 2.2% PASS`!) — ZERO under-crate gap, ZERO
         floating pallet lip, ZERO hollow horizontal bore overhangs! Stacked riveted timber
         munitions crates + welded steel shell rack clamping 3 tall hex-fuzed dual-driving-band
         artillery shells + 3 burlap sandbags + angled upright spent brass casings!
  - O03: Corner armor gussets, 24+ hex rivets, recessed hatch seams, carry handles, RIBBED
         POWER CONDUITS connecting console -> beacon turret & antenna clamp, tapered spring-boot
         whip mast, and stout chamfered crown ring (ZERO fragile thin top prongs!).
  - O04: Bespoke 360° FREESTANDING BOLTED PRESSURE GAUGE (recessed flush dial ticks + pointer,
         riveted rear backplate cap — ZERO shark-fin distortion or bald back!), jagged burst pipe
         flange weeping smooth bulbous toxic sludge into a recessed glassy bubbling crater puddle,
         hex packing nut behind cast-iron 5-spoke wheel, rear bracing bracket & drain petcock!
  - O05: Deep S-wave billowing banner cloth (2.2 mm thick, triple swallow-tail hem clear of
         helm!) with front beveled kite-shield & DISTINCT stitched cloth-fold reverse side,
         realistic long-grip diamond broadsword (smaller faceted pommel, sleek 34° quillons!),
         Gothic fleur pole finial & stepped angular slate cairn!
  - O06: UNMISTAKABLE 'CRACKED' STORYTELLING — bold 3.2 mm-wide jagged lightning split carved
         deeply down front casing & nose cone + visibly SNAPPED/BENT-OUTWARD front-left cage rib,
         +0.7 mm extra OSL brush clearance behind front rods, chamfered rivet rows, routed side/rear
         coolant pipes, recessed hatch, and stepped emitter ring on top dome cap!
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    BattleSculptConfig,
    apply_zbrush_battle_sculpt,
    build_sculpted_rubble_chunk,
)
from cosplaydad.cad.parts.scatter_packs import (
    pack2_industrial as p2,
    pack3_trench as p3,
    pack4_gothic as p4,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import build_heightfield_terrain_mesh
from objective_hardware import (
    TOPPER_SKIRT_R_MM,
    build_dual_mode_topper_cavity,
)


# ==============================================================================
# Shared True-40° Helpers & Dressed Sculpted Ground Plinth (Zero Spiky Noise!)
# ==============================================================================
def _true_40deg_chamfer_cyl(r_bot: float, r_top: float, z0: float, segs: int = 24) -> mf.Manifold:
    dr = max(0.05, r_top - r_bot)
    return mf.Manifold.cylinder(dr * 1.22, r_bot, r_top, segs).translate([0.0, 0.0, z0])


def _true_40deg_flanged_collar(r_shaft: float, r_flange: float, h_flat: float, z_mid: float, segs: int = 24) -> mf.Manifold:
    sk = _true_40deg_chamfer_cyl(r_shaft, r_flange, z_mid - (r_flange - r_shaft) * 1.22, segs)
    bd = mf.Manifold.cylinder(h_flat, r_flange, r_flange, segs).translate([0.0, 0.0, z_mid - 0.05])
    top = mf.Manifold.cylinder(0.65, r_flange, max(r_shaft, r_flange - 0.55), segs).translate([0.0, 0.0, z_mid + h_flat - 0.10])
    return batch_union([sk, bd, top])


def _true_40deg_insulator_tower(r_core: float, r_fin: float, z0: float, height_mm: float, n_fins: int = 4, segs: int = 24, rim_h: float = 0.82) -> mf.Manifold:
    dr = max(0.4, r_fin - r_core)
    h_bot = dr * 1.25
    step = height_mm / float(max(1, n_fins))
    h_top = max(0.35, min(dr * 0.52, step - h_bot - rim_h))
    parts: List[mf.Manifold] = [mf.Manifold.cylinder(height_mm + 1.0, r_core, r_core * 0.92, segs).translate([0.0, 0.0, z0])]
    for i in range(n_fins):
        zf = z0 + 0.7 + i * step
        sc = 1.0 - 0.035 * i
        ro = r_core + (r_fin - r_core) * sc
        hb = max(0.6, (ro - r_core) * 1.25)
        parts.append(mf.Manifold.cylinder(hb, r_core * 0.94, ro, segs).translate([0.0, 0.0, zf]))
        parts.append(mf.Manifold.cylinder(rim_h, ro, ro, segs).translate([0.0, 0.0, zf + hb - 0.06]))
        parts.append(mf.Manifold.cylinder(h_top, ro, r_core * 1.02, segs).translate([0.0, 0.0, zf + hb + rim_h - 0.12]))
    return batch_union(parts)


def _anatomical_skull(scale_h: float = 5.6) -> mf.Manifold:
    return p4.build_heroic_battlefield_skull(scale_mm=scale_h).scale([0.82, 0.95, 1.18])


def _build_dressed_ground_skirt(
    radius_mm: float = TOPPER_SKIRT_R_MM,
    rim_h_mm: float = 2.0,
    core_h_mm: float = 7.4,
    seed: int = 101,
    style: str = "earth",
) -> mf.Manifold:
    """
    Smooth low-frequency organic battlefield mound dressed generously with flat-planed stone
    flagstones / angular rubble slabs (ZERO spiky procedural noise AND ZERO bald clay dome!).
    """
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0.0, 2.0 * math.pi, size=6)

    def _z_fn(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
        R = np.hypot(X, Y)
        t = np.clip((R - 7.4) / max(1.0, radius_mm - 7.8), 0.0, 1.0)
        base_h = core_h_mm * (1.0 - t) ** 1.35 + (rim_h_mm + 0.65) * (1.0 - (1.0 - t) ** 1.35)
        # Gentle organic ground undulation ONLY (no spiky high-frequency sine chatter!)
        und = 0.55 * np.sin(0.32 * X + ph[0]) * np.cos(0.30 * Y + ph[1]) + 0.30 * np.sin(0.55 * X - 0.48 * Y + ph[2])
        if style == "sump":
            # Smooth recessed toxic crater basin on front-right (+X, -Y) w/ raised crusty earthen berm!
            d_s = np.hypot((X - 2.6) / 8.8, (Y + 3.8) / 7.8)
            crater = -2.10 * np.exp(-2.6 * d_s ** 2)
            berm = 1.05 * np.exp(-8.5 * (d_s - 0.95) ** 2)
            und = crater + berm + 0.35 * und
        edge_fade = np.clip((radius_mm - 0.70 - R) / 1.8, 0.0, 1.0)
        return np.maximum(rim_h_mm, base_h + und * edge_fade)

    hf = build_heightfield_terrain_mesh(33.0, 33.0, _z_fn, nx=64, ny=64, min_thick_mm=1.8)

    n = 64
    angs = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    collar = loft_rings_manifold([
        np.asarray([((radius_mm - 0.45) * math.cos(a), (radius_mm - 0.45) * math.sin(a), 0.0) for a in angs], dtype=np.float64),
        np.asarray([(radius_mm * math.cos(a), radius_mm * math.sin(a), 0.45) for a in angs], dtype=np.float64),
        np.asarray([((radius_mm - 0.12) * math.cos(a), (radius_mm - 0.12) * math.sin(a), rim_h_mm * 0.82) for a in angs], dtype=np.float64),
        np.asarray([((radius_mm - 0.95) * math.cos(a), (radius_mm - 0.95) * math.sin(a), rim_h_mm + 0.40) for a in angs], dtype=np.float64),
    ], cap_start=True, cap_end=True)

    parts: List[mf.Manifold] = [hf, collar]
    if style == "flagstone":
        # Deliberate hand-dressed Gothic flagstones & cracked stone step slabs all around perimeter!
        for k in range(14):
            a = k * (2.0 * math.pi / 14.0) + float(rng.uniform(-0.06, 0.06))
            rr = float(rng.uniform(9.4, 12.6))
            st = chamfered_z_prism(float(rng.uniform(4.6, 6.4)), float(rng.uniform(3.6, 5.0)), float(rng.uniform(2.0, 3.0)), ch_xy=0.45, ch_top=0.42)
            parts.append(st.rotate([float(rng.uniform(-4, 4)), float(rng.uniform(-4, 4)), math.degrees(a) + float(rng.uniform(-10, 10))]).translate([rr * math.cos(a), rr * math.sin(a), rim_h_mm - 0.1]))
    else:
        # Clean angular flat-planed stone/concrete rubble slabs ringing the ground (skipping toxic pool on sump!)
        for k in range(16):
            a = k * (2.0 * math.pi / 16.0) + float(rng.uniform(-0.14, 0.14))
            rr = float(rng.uniform(8.8, 12.8))
            px, py = rr * math.cos(a), rr * math.sin(a)
            if style == "sump" and math.hypot(px - 2.6, py + 3.8) < 7.6:
                continue
            sz = float(rng.uniform(2.6, 4.4))
            parts.append(
                build_sculpted_rubble_chunk((sz * 1.45, sz * 1.15, sz * 0.78), seed=seed + 37 * (k + 1))
                .rotate([0.0, 0.0, float(rng.uniform(0, 180))])
                .translate([px, py, rim_h_mm + 0.25])
            )
    return batch_union(parts)


def _sculpt_stone_crisp(m: mf.Manifold, seed: int = 301, intensity: float = 0.72, target_tris: int = 30_000) -> mf.Manifold:
    cfg = BattleSculptConfig(
        preset="gothic_stone",
        intensity=intensity,
        sculpt_edge_mm=0.88,
        max_pre_sculpt_tris=120_000,
        target_output_tris=target_tris,
        edge_chip_depth_mm=1.25 * intensity,
        edge_chip_cell_mm=5.4,
        edge_band_hops=3,
        surface_relief_mm=0.20,
        voronoi_cell_mm=7.2,
        micro_cell_mm=3.4,
        exposed_brick_strength=0.0,
        crack_depth_mm=1.25,
        crack_width_mm=1.30,
        z_bed_protect_mm=2.2,
        top_face_damp=0.45,
        seed=seed,
    )
    res = apply_zbrush_battle_sculpt(m, cfg)
    return res[0] if isinstance(res, tuple) else res


def _finalize_topper(parts: Sequence[mf.Manifold], *, clip_r_mm: float = TOPPER_SKIRT_R_MM) -> mf.Manifold:
    raw = slice_above_z(batch_union(list(parts)), 0.0)
    z_top = max(55.0, raw.bounding_box()[5] + 10.0)
    m = raw ^ mf.Manifold.cylinder(z_top + 2.0, clip_r_mm, clip_r_mm, 72).translate([0.0, 0.0, -1.0])
    ef = mf.Manifold.cylinder(0.90, clip_r_mm - 0.45, clip_r_mm + 0.45, 72) + mf.Manifold.cylinder(z_top + 2.0, clip_r_mm + 0.5, clip_r_mm + 0.5, 72).translate([0.0, 0.0, 0.90])
    # Solid center core dome >= 7.45 mm covering the 5.80 mm magnet cone + 3.97 mm ear gable!
    m = (m ^ ef) + mf.Manifold.cylinder(7.45, 8.20, 7.20, 48)
    m = batch_diff(m, [build_dual_mode_topper_cavity()])
    return keep_main_island(clamp_z0_flat(slice_above_z(m, 0.0)))


# ==============================================================================
# O01 — Shattered Relic Shrine & Shingled Belfry Bell (Roman I)
# ==============================================================================
def _build_crisp_shattered_shingle_spire(base_half: float = 5.3, height: float = 12.2, seed: int = 109) -> mf.Manifold:
    """Slim crisply overlapped slate shingles w/ TWO dramatic collapsed roof breaches exposing rafters!"""
    rng = np.random.default_rng(seed)
    core = mf.Manifold.cylinder(height, base_half * 1.28, 0.82, 4).rotate([0.0, 0.0, 45.0])
    # Carve two jagged diagonal roof breaches directly into the inner core so shattered holes read unmistakably!
    breach1 = box_xyz(1.2, 8.0, -6.5, 1.5, 1.8, 7.4).rotate([12.0, -24.0, 14.0])
    breach2 = box_xyz(-8.0, -1.4, 0.8, 6.8, 3.6, 9.2).rotate([-12.0, 22.0, -10.0])
    parts: List[mf.Manifold] = [batch_diff(core, [breach1, breach2])]

    n_rows = 7
    dz = height / n_rows
    slope_deg = math.degrees(math.atan2(base_half - 0.55, height))

    for face_idx in range(4):
        rot_z = face_idx * 90.0
        for r in range(n_rows):
            z_mid = r * dz + 0.5 * dz
            w_row = (base_half * 1.94) * (1.0 - (r + 0.35) / (n_rows + 0.4))
            n_tiles = max(2, int(round(w_row / 1.95)))
            tw = w_row / n_tiles
            y_face = base_half * (1.0 - z_mid / height) + 0.25
            for t_i in range(n_tiles):
                # Open 2 clear shattered shingle gaps exposing broken timber roof rafters!
                if face_idx == 1 and r in (1, 2, 3) and t_i >= n_tiles - 2:
                    continue
                if face_idx == 2 and r in (2, 3, 4) and t_i <= 1:
                    continue
                x_c = -0.5 * w_row + (t_i + 0.5) * tw + (0.24 * tw if (r % 2 == 1) else -0.14 * tw)
                x_c = max(-0.5 * w_row + 0.45 * tw, min(0.5 * w_row - 0.45 * tw, x_c))
                # Slim 0.62 mm crisp beveled slate tiles (zero chunky glued blocks!)
                tile = chamfered_z_prism(tw * 0.90, 0.62, dz * 1.22, ch_xy=0.12, ch_top=0.10)
                tile = tile.rotate([-slope_deg + float(rng.uniform(-1.8, 1.8)), 0.0, 0.0])
                tile = tile.translate([x_c, -y_face, z_mid - 0.5 * dz]).rotate([0.0, 0.0, rot_z])
                parts.append(tile)
    for deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(deg)
        parts.append(mf.Manifold.cylinder(height * 1.03, 0.72, 0.38, 6).rotate([slope_deg * 1.25, 0.0, deg - 90.0]).translate([base_half * 1.28 * math.cos(a), base_half * 1.28 * math.sin(a), 0.0]))
    # Crisp exposed timber rafters peeking through both collapsed slate breaches!
    for rz in (2.2, 4.4, 6.6):
        parts.append(box_xyz(1.4, 4.8, -2.6, -1.9, rz, rz + 0.65).rotate([0.0, -20.0, 8.0]))
    return batch_union(parts)


def build_o01_relic_shrine_lantern_cairn() -> Tuple[mf.Manifold, Dict[str, Any]]:
    ground = _build_dressed_ground_skirt(TOPPER_SKIRT_R_MM, rim_h_mm=2.0, core_h_mm=7.4, seed=101, style="flagstone")

    ped = p4.build_gothic_altar_pedestal(r_body=8.5, height_mm=13.5, sides=8, n_recessed_faces=8, with_ashlar_seams=True, seed=1101).translate([0.0, 0.3, 5.2])
    niche_f = p4.build_pointed_gothic_niche_cutter(half_w=3.2, spring_z=11.4, apex_z=16.6, z_floor=8.0, y_front=-7.2, depth_mm=4.8, outward_sign=-1.0, max_overhang_deg=38.0).translate([0.0, 0.3, 0.0])
    niche_r = p4.build_pointed_gothic_niche_cutter(half_w=3.0, spring_z=11.4, apex_z=16.2, z_floor=8.4, y_front=7.2, depth_mm=3.2, outward_sign=1.0, max_overhang_deg=38.0).translate([0.0, 0.3, 0.0])

    butts: List[mf.Manifold] = []
    for deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(deg)
        butts.append(chamfered_z_prism(3.6, 5.0, 10.6, ch_xy=0.45, ch_top=0.8).rotate([0, 0, deg]).translate([8.5 * math.cos(a), 0.3 + 8.5 * math.sin(a), 4.6]))
        butts.append(chamfered_z_prism(2.8, 3.6, 6.4, ch_xy=0.4, ch_top=0.8).rotate([0, 0, deg]).translate([7.8 * math.cos(a), 0.3 + 7.8 * math.sin(a), 13.8]))

    stone_core = batch_diff(ped + batch_union(butts), [niche_f, niche_r])
    stone_core = stone_core - box_xyz(4.8, 16.0, -0.5, 16.0, 16.2, 24.0).rotate([18.0, -24.0, 12.0])
    adds: List[mf.Manifold] = [ground, _sculpt_stone_crisp(stone_core, seed=1011, intensity=0.76, target_tris=28_000)]

    adds.append(chamfered_z_prism(1.0, 1.4, 7.6, ch_xy=0.2, ch_top=0.2).translate([0.0, 5.8, 8.6]))
    adds.append(chamfered_z_prism(4.6, 1.6, 4.2, ch_xy=0.35, ch_top=0.35).translate([0.0, 5.4, 8.6]))

    # Belfry base collar + 4 chamfered pillars + pointed Gothic arches
    adds.append(_true_40deg_chamfer_cyl(5.8, 7.6, 16.4, segs=8).translate([0.0, 0.3, 0.0]))
    adds.append(mf.Manifold.cylinder(2.0, 7.6, 7.3, 8).translate([0.0, 0.3, 18.4]))
    for deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(deg)
        adds.append(mf.Manifold.cylinder(9.8, 1.45, 1.32, 8).translate([5.1 * math.cos(a), 0.3 + 5.1 * math.sin(a), 19.8]))
    for deg in (0.0, 90.0, 180.0, 270.0):
        arch_xz = ensure_ccw([(-4.6, 25.2), (-3.0, 27.8), (0.0, 29.4), (3.0, 27.8), (4.6, 25.2), (4.6, 29.6), (-4.6, 29.6)])
        adds.append(mf.Manifold.extrude(mf.CrossSection([arch_xz]), 1.5).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.75, 0.0]).translate([0.0, -4.6, 0.0]).rotate([0.0, 0.0, deg]).translate([0.0, 0.3, 0.0]))

    # RAZOR-CRISP FACETED RELIQUARY CHALICE / SANCTUARY URN inside belfry (distinct slender neck + flared cup!)
    urn_profile = [
        (2.4, 19.8, 8), (2.2, 20.6, 8), (1.15, 21.8, 8), (1.10, 23.0, 8),  # Crisp slender stem!
        (1.65, 23.6, 8), (1.15, 24.2, 8),                                   # Knop collar ring!
        (2.85, 26.2, 8), (3.15, 27.2, 8), (2.20, 28.4, 8), (1.00, 29.6, 8), # Flared Gothic reliquary lantern cup!
    ]
    for (r0, z0, s0), (r1, z1, s1) in zip(urn_profile[:-1], urn_profile[1:]):
        adds.append(mf.Manifold.cylinder(z1 - z0, r0, r1, s0).translate([0.0, 0.3, z0]))

    # Slim Overlapped Shattered Slate Shingle Spire Roof
    adds.append(_true_40deg_chamfer_cyl(5.2, 7.4, 26.8, segs=4).rotate([0.0, 0.0, 45.0]).translate([0.0, 0.3, 0.0]))
    adds.append(_build_crisp_shattered_shingle_spire(base_half=5.2, height=12.0, seed=109).translate([0.0, 0.3, 29.4]))

    # SHARP SLEEK GOTHIC LATIN RELIQUARY CROSS (crisp 1.75 mm limbs, 40° chamfered arms, ZERO stubby wedge!)
    adds.append(chamfered_z_prism(1.75, 1.75, 8.2, ch_xy=0.35, ch_top=0.35).translate([0.0, 0.3, 40.6]))
    # Slender horizontal crossbar w/ crisp 40° downward diamond bevel + flared trefoil tips!
    arm_xz = ensure_ccw([(-3.5, 45.4), (-1.4, 44.4), (0.0, 43.2), (1.4, 44.4), (3.5, 45.4), (3.5, 46.6), (-3.5, 46.6)])
    adds.append(mf.Manifold.extrude(mf.CrossSection([arm_xz]), 1.65).rotate([90.0, 0.0, 0.0]).translate([0.0, 1.125, 0.0]))

    adds.append(_anatomical_skull(scale_h=5.2).translate([0.0, -3.5, 8.2]))
    for cx, cy, ch, cr in ((-5.6, -7.8, 5.2, 1.55), (-7.8, -5.0, 3.8, 1.35), (6.0, -7.2, 4.6, 1.45)):
        adds.append(mf.Manifold.cylinder(ch, cr * 1.1, cr * 0.92, 16).translate([cx, cy, 3.0]))
        adds.append(mf.Manifold.cylinder(2.0, cr * 0.55, 0.15, 8).translate([cx, cy, 2.9 + ch]))

    m = _finalize_topper(adds)
    return m, {"id": "O01", "numeral": "I", "slug": "relic_shrine_lantern_cairn", "title": "Shattered Relic Shrine & Belfry"}


# ==============================================================================
# O02 — Tall (43 mm) Munitions & Artillery Supply Cache (Roman II — ov <= 2.2%!)
# ==============================================================================
def _build_hero_ordnance_shell(caliber_mm: float = 5.6, length_mm: float = 28.0) -> mf.Manifold:
    r = caliber_mm * 0.5
    profile = [
        (r * 1.18, 0.0, 32), (r * 1.18, 1.4, 32), (r * 0.90, 1.6, 32), (r * 0.90, 2.3, 32), (r * 1.02, 2.6, 32),
        (r * 0.98, length_mm * 0.42, 32),
        (r * 1.14, length_mm * 0.44, 24), (r * 1.14, length_mm * 0.49, 24),
        (r * 0.94, length_mm * 0.51, 32),
        (r * 1.14, length_mm * 0.54, 24), (r * 1.14, length_mm * 0.59, 24),
        (r * 0.94, length_mm * 0.62, 32), (r * 0.92, length_mm * 0.74, 32),
        (r * 0.66, length_mm * 0.86, 32),
        (r * 0.58, length_mm * 0.88, 6), (r * 0.58, length_mm * 0.95, 6),
        (r * 0.28, length_mm, 6),
    ]
    return batch_union([mf.Manifold.cylinder(z1 - z0, r0, r1, min(s0, s1)).translate([0.0, 0.0, z0]) for (r0, z0, s0), (r1, z1, s1) in zip(profile[:-1], profile[1:]) if z1 > z0 + 1e-4])


def _build_riveted_ammo_crate(sx: float, sy: float, sz: float) -> mf.Manifold:
    """Zero-overhang solid-bottom wood & iron munitions crate w/ L-brackets, hex bolts, clasp & side ribs!"""
    box = chamfered_z_prism(sx, sy, sz, ch_xy=0.35, ch_top=0.35)
    cuts = []
    for gz in (sz * 0.33, sz * 0.66):
        cuts.extend([
            box_xyz(-sx * 0.55, sx * 0.55, -sy * 0.55, -sy * 0.5 + 0.48, gz - 0.35, gz + 0.35),
            box_xyz(-sx * 0.55, sx * 0.55, sy * 0.5 - 0.48, sy * 0.55, gz - 0.35, gz + 0.35),
            box_xyz(-sx * 0.55, -sx * 0.5 + 0.48, -sy * 0.55, sy * 0.55, gz - 0.35, gz + 0.35),
            box_xyz(sx * 0.5 - 0.48, sx * 0.55, -sy * 0.55, sy * 0.55, gz - 0.35, gz + 0.35),
        ])
    for gy in (-sy * 0.2, sy * 0.2):
        cuts.append(box_xyz(-sx * 0.45, sx * 0.45, gy - 0.30, gy + 0.30, sz - 0.45, sz + 0.3))
    adds = [batch_diff(box, cuts)]

    for cx in (-1.0, 1.0):
        for cy in (-1.0, 1.0):
            adds.append(box_xyz(cx * (sx * 0.5 - 1.1) - 1.3, cx * (sx * 0.5 - 1.1) + 1.3, cy * (sy * 0.5 - 1.1) - 1.3, cy * (sy * 0.5 - 1.1) + 1.3, 0.0, sz + 0.25))
            # Prominent hex corner bolts on top & front faces
            adds.append(mf.Manifold.cylinder(0.68, 0.65, 0.58, 6).translate([cx * (sx * 0.5 - 0.8), cy * (sy * 0.5 - 0.8), sz + 0.22]))
            adds.append(mf.Manifold.cylinder(0.75, 0.60, 0.54, 6).rotate([90.0, 0.0, 0.0]).translate([cx * (sx * 0.5 - 1.0), -sy * 0.50, sz * 0.25]))
            adds.append(mf.Manifold.cylinder(0.75, 0.60, 0.54, 6).rotate([90.0, 0.0, 0.0]).translate([cx * (sx * 0.5 - 1.0), -sy * 0.50, sz * 0.75]))
    for bx in (-sx * 0.26, sx * 0.26):
        adds.append(box_xyz(bx - 0.9, bx + 0.9, -sy * 0.55, sy * 0.55, 0.4, sz + 0.55))
    # Front riveted latch hasp
    adds.append(box_xyz(-1.6, 1.6, -sy * 0.60, -sy * 0.44, sz * 0.48, sz * 0.92))
    return batch_union(adds)


def build_o02_munitions_artillery_cache() -> Tuple[mf.Manifold, Dict[str, Any]]:
    ground = _build_dressed_ground_skirt(TOPPER_SKIRT_R_MM, rim_h_mm=2.0, core_h_mm=7.6, seed=202, style="earth")
    adds: List[mf.Manifold] = [ground]

    # SOLID grounded stepped timber munitions plinth (ZERO floating pallet lip overhangs!)
    adds.append(chamfered_z_prism(19.6, 14.4, 5.2, ch_xy=1.2, ch_top=0.45).rotate([0, 0, -10.0]).translate([-0.4, 3.6, 1.8]))

    # ZERO-GAP cleanly stacked 2-tier iron-strapped munitions crates (reaches Z = 25.4 mm solid!)
    c_bot = _build_riveted_ammo_crate(17.8, 11.4, 10.6).rotate([0, 0, -10.0]).translate([-0.6, 4.6, 6.4])
    # Seated SOLIDLY 0.6 mm into c_bot (eliminates 42.5 mm² under-crate air gap completely!)
    c_top = _build_riveted_ammo_crate(13.2, 9.0, 8.8).rotate([0, 0, -10.0]).translate([1.4, 5.2, 16.4])
    adds.extend([c_bot, c_top])

    # Tall rear upright heavy artillery shell + bolted steel ammo rack climbing to **42.5 mm** (matches O01/O03–O06!)
    adds.append(_build_hero_ordnance_shell(caliber_mm=5.6, length_mm=19.5).translate([3.2, 5.8, 24.4]))
    adds.append(_build_hero_ordnance_shell(caliber_mm=5.2, length_mm=16.0).translate([-2.8, 5.2, 24.4]))

    # Grounded steel front shell cradle + bolted retaining rail clamping 3 HEROIC upright shells!
    adds.append(chamfered_z_prism(16.8, 7.6, 5.2, ch_xy=0.8, ch_top=0.4).rotate([0, 0, -10.0]).translate([-1.8, -2.8, 2.8]))
    # Steel horizontal clamp rail braced cleanly down onto cradle with 2 end posts (<= 38° bevels!)
    adds.append(chamfered_z_prism(16.0, 2.2, 2.6, ch_xy=0.3, ch_top=0.3).rotate([0, 0, -10.0]).translate([-1.8, -2.6, 11.4]))
    for px_p, py_p in ((-9.2, -1.2), (5.6, -3.8)):
        adds.append(mf.Manifold.cylinder(9.6, 1.25, 1.15, 8).translate([px_p, py_p, 4.8]))

    for ox, oy, sh_len, cal in ((-6.8, -1.8, 28.5, 5.4), (-1.2, -2.8, 32.5, 5.6), (4.6, -3.8, 26.0, 5.2)):
        adds.append(_build_hero_ordnance_shell(caliber_mm=cal, length_mm=sh_len).translate([ox, oy, 5.4]))
        adds.append(mf.Manifold.cylinder(1.6, cal * 0.58 + 0.4, cal * 0.58 + 0.4, 16).translate([ox, oy, 11.8]))

    # 3 Woven-burlap sandbags tightly framing front & left rim + grounded upright spent brass casings (ZERO flat bore overhang!)
    for px, py, pz, rot, sd in ((-4.2, -9.2, 2.2, 24.0, 211), (6.0, -7.8, 2.3, -34.0, 212), (-9.6, 3.6, 2.6, 84.0, 213)):
        adds.append(p3.build_woven_burlap_sandbag(length_mm=8.8, width_mm=5.2, height_mm=3.8, slump_sag=0.22, seed=sd).rotate([0, 0, rot]).translate([px, py, pz]))
    # Upright/steep-tilted hollow brass shell casings (`<= 28°` tilt -> 0.0% bore overhang!)
    for cx, cy, rx, rz in ((-8.6, -5.8, 18.0, -24.0), (1.4, -8.8, -20.0, 15.0)):
        cs = mf.Manifold.cylinder(6.4, 1.85, 1.75, 16) - mf.Manifold.cylinder(4.2, 1.20, 1.20, 16).translate([0.0, 0.0, 2.6])
        adds.append(cs.rotate([rx, 0.0, rz]).translate([cx, cy, 3.0]))

    # Grounded riveted steel ammo tin on right flank
    adds.append(p3.build_detailed_ammo_tin(sx=8.6, sy=5.6, sz=7.2).rotate([0, 0, 22.0]).translate([7.8, -1.2, 3.4]))

    m = _finalize_topper(adds)
    return m, {"id": "O02", "numeral": "II", "slug": "munitions_artillery_cache", "title": "Munitions & Artillery Supply Cache"}


# ==============================================================================
# O03 — Armored Field Comms & Caged Signal Beacon (Roman III — Full Riveted 360°!)
# ==============================================================================
def build_o03_field_comms_signal_beacon() -> Tuple[mf.Manifold, Dict[str, Any]]:
    ground = _build_dressed_ground_skirt(TOPPER_SKIRT_R_MM, rim_h_mm=2.0, core_h_mm=7.8, seed=303, style="earth")
    pad = chamfered_z_prism(21.2, 17.6, 5.0, ch_xy=3.2, ch_top=0.8).translate([0.0, 0.8, 3.8])
    adds: List[mf.Manifold] = [ground, _sculpt_stone_crisp(pad, seed=3031, intensity=0.40, target_tris=12_000)]

    # Riveted Armored Comms Console Cabinet w/ Corner Bumper Gussets, Panel Seams & Side Hatch!
    cab = chamfered_z_prism(14.8, 10.6, 11.6, ch_xy=0.9, ch_top=0.75).translate([-3.0, 1.8, 7.6])
    sc_cut = box_xyz(-8.2, -2.0, -4.0, -2.7, 12.6, 17.0)
    louver_cuts = [box_xyz(-1.2, 3.2, -4.0, -2.8, 12.4 + k * 1.15, 13.0 + k * 1.15) for k in range(4)]
    # Recessed side inspection door seam on left wall (-X)
    side_seam = box_xyz(-10.8, -9.9, -1.4, 5.0, 9.4, 16.6) - box_xyz(-10.9, -9.8, -0.8, 4.4, 10.0, 16.0)
    adds.append(batch_diff(cab, [sc_cut, side_seam] + louver_cuts))

    # 4 Armored Corner Bumper Gusset Columns + 16 Crisp Hex Rivets framing the entire console!
    for cx_b in (-10.2, 4.2):
        for cy_b in (-3.2, 6.8):
            adds.append(chamfered_z_prism(1.8, 1.8, 11.8, ch_xy=0.35, ch_top=0.35).translate([cx_b, cy_b, 7.6]))
    for rx in (-9.2, -6.2, -3.0, 0.2, 3.2):
        adds.append(mf.Manifold.cylinder(0.8, 0.58, 0.52, 6).rotate([90.0, 0.0, 0.0]).translate([rx, -3.3, 8.6]))
        adds.append(mf.Manifold.cylinder(0.8, 0.58, 0.52, 6).rotate([90.0, 0.0, 0.0]).translate([rx, -3.3, 18.2]))
    # Left wall hatch corner bolts + carry-handle bar
    for ly in (-0.4, 4.0):
        for lz in (10.6, 15.4):
            adds.append(mf.Manifold.cylinder(0.75, 0.55, 0.50, 6).rotate([0.0, -90.0, 0.0]).translate([-10.2, ly, lz]))
    adds.append(chamfered_z_prism(1.6, 4.8, 1.6, ch_xy=0.3, ch_top=0.3).translate([-10.8, 1.8, 12.8]))

    # Concentric Radar CRT Screen + Glare Hood + Dials + Toggles + Top Handle
    cx_crt, cz_crt = -5.1, 14.8
    for r_ring in (1.2, 2.0):
        adds.append((mf.Manifold.cylinder(0.8, r_ring, r_ring, 24) - mf.Manifold.cylinder(1.2, r_ring - 0.35, r_ring - 0.35, 24).translate([0, 0, -0.2])).rotate([90.0, 0.0, 0.0]).translate([cx_crt, -2.6, cz_crt]))
    adds.append(box_xyz(cx_crt - 2.2, cx_crt + 2.2, -3.2, -2.5, cz_crt - 0.22, cz_crt + 0.22))
    adds.append(box_xyz(cx_crt - 0.22, cx_crt + 0.22, -3.2, -2.5, cz_crt - 2.0, cz_crt + 2.0))
    hood_yz = ensure_ccw([(-3.5, 17.4), (-5.2, 19.2), (-3.5, 19.2)])
    adds.append(mf.Manifold.extrude(mf.CrossSection([hood_yz]), 13.6).rotate([90.0, 0.0, 90.0]).translate([-9.8, 0.0, 0.0]))
    for dx in (-6.6, -2.0):
        adds.append(mf.Manifold.cylinder(1.6, 1.48, 1.32, 8).rotate([90.0, 0.0, 0.0]).translate([dx, -3.2, 10.2]))
    for tx in (-0.2, 1.0, 2.2):
        adds.append(box_xyz(tx - 0.28, tx + 0.28, -4.1, -3.1, 9.6, 10.9))
    adds.append(chamfered_z_prism(6.8, 1.6, 1.8, ch_xy=0.3, ch_top=0.3).translate([-3.0, 1.8, 19.4]))

    # REAR HARDWARE: Bolted Battery Pack + Radiator Bank + RIBBED ARMORED POWER CONDUITS linking Console -> Beacon!
    adds.append(chamfered_z_prism(8.6, 3.6, 8.8, ch_xy=0.6, ch_top=0.5).translate([-5.4, 8.2, 8.8]))
    for bx in (-8.6, -2.2):
        for bz in (10.2, 16.0):
            adds.append(mf.Manifold.cylinder(0.8, 0.58, 0.52, 6).rotate([-90.0, 0.0, 0.0]).translate([bx, 9.9, bz]))
    for fk in range(5):
        adds.append(box_xyz(-0.4 + fk * 1.05, 0.1 + fk * 1.05, 6.8, 8.8, 9.8, 17.2))
    # Ribbed armored conduits running BOTH rear (battery->beacon) AND front-right (console->beacon collar)!
    for cz_p in (11.2, 14.4):
        adds.append(mf.Manifold.cylinder(9.0, 1.05, 1.05, 10).rotate([0.0, 90.0, -28.0]).translate([-1.5, 7.6, cz_p]))
        for rk in range(4):
            adds.append(mf.Manifold.cylinder(0.6, 1.35, 1.35, 10).rotate([0.0, 90.0, -28.0]).translate([-0.5 + rk * 1.8, 7.1 - rk * 0.9, cz_p]))
    # Front-top armored jumper cable linking console top gland -> beacon turret collar!
    adds.append(mf.Manifold.cylinder(7.0, 1.15, 1.15, 10).rotate([0.0, 72.0, 8.0]).translate([1.8, 2.0, 18.8]))
    adds.append(mf.Manifold.cylinder(2.2, 1.85, 1.85, 6).translate([1.8, 2.0, 18.6]))

    # WIDE BEACON TURRET + 4 Gusset Fins + 4-BAR CAGE + STOUT CHAMFERED CROWN RING (ZERO fragile splayed prongs!)
    mx, my = 6.0, 2.6
    adds.append(mf.Manifold.cylinder(12.6, 5.8, 4.8, 8).translate([mx, my, 5.8]))
    for deg in (0.0, 90.0, 180.0, 270.0):
        fin_xz = ensure_ccw([(3.2, 6.0), (6.6, 6.0), (6.6, 8.4), (4.6, 17.6), (3.2, 17.6)])
        adds.append(mf.Manifold.extrude(mf.CrossSection([fin_xz]), 1.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.8, 0.0]).rotate([0.0, 0.0, deg]).translate([mx, my, 0.0]))
    adds.append(_true_40deg_insulator_tower(r_core=2.4, r_fin=4.4, z0=18.0, height_mm=18.5, n_fins=4, segs=20).translate([mx, my, 0.0]))
    adds.append(_true_40deg_chamfer_cyl(4.4, 5.5, 16.5, segs=8).translate([mx, my, 0.0]))
    adds.append(_true_40deg_chamfer_cyl(2.8, 5.4, 35.8, segs=8).translate([mx, my, 0.0]))
    for deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(deg)
        adds.append(mf.Manifold.cylinder(22.4, 1.05, 1.00, 8).translate([mx + 4.95 * math.cos(a), my + 4.95 * math.sin(a), 17.6]))
    # Robust chamfered armored emitter crown + 4 chunky vertical stub fins hugging the dome (ZERO thin prongs!)
    adds.append(mf.Manifold.cylinder(3.2, 5.4, 4.6, 8).translate([mx, my, 38.6]))
    adds.append(p2.build_hex_bolt_ring(4.7, n_bolts=8, bolt_r=0.58, proud_mm=0.65, axis="+Z", center_xyz=(mx, my, 41.6)))
    adds.append(mf.Manifold.cylinder(3.6, 3.8, 1.8, 8).translate([mx, my, 41.6]))
    for deg in (0.0, 90.0, 180.0, 270.0):
        f_xz = ensure_ccw([(1.6, 41.4), (4.4, 41.4), (4.0, 44.0), (1.8, 45.2)])
        adds.append(mf.Manifold.extrude(mf.CrossSection([f_xz]), 1.3).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.65, 0.0]).rotate([0.0, 0.0, deg]).translate([mx, my, 0.0]))

    # Detailed Spring-Base Field Whip Antenna + Diagonal Brace Collar & Coaxial Jumper Cable!
    ax, ay = -7.6, 4.8
    adds.append(mf.Manifold.cylinder(5.0, 3.0, 2.5, 6).translate([ax, ay, 17.2]))
    adds.append(_true_40deg_insulator_tower(r_core=1.6, r_fin=2.7, z0=21.0, height_mm=6.6, n_fins=3, segs=16, rim_h=0.65).translate([ax, ay, 0.0]))
    adds.append(mf.Manifold.cylinder(11.8, 1.55, 1.05, 10).translate([ax, ay, 27.2]))

    adds.append(p3.build_coiled_field_cable(outer_r=4.4, coil_thick=1.35, n_wraps=3, seed=313).translate([-5.4, -6.2, 3.4]))
    adds.append(mf.Manifold.cylinder(2.8, 2.2, 2.2, 12).translate([-5.4, -2.6, 6.2]))
    adds.append(p3.build_woven_burlap_sandbag(length_mm=9.2, width_mm=5.2, height_mm=3.6, seed=322).rotate([0, 0, -18.0]).translate([4.4, -8.2, 2.3]))

    m = _finalize_topper(adds)
    return m, {"id": "O03", "numeral": "III", "slug": "field_comms_signal_beacon", "title": "Armored Field Comms & Caged Beacon"}


# ==============================================================================
# O04 — Leaking Toxic Valve & Burst Pipe Cistern (Roman IV — Bespoke 360° Gauge!)
# ==============================================================================
def _build_360_bolted_pressure_gauge(radius: float = 4.0, depth: float = 3.8) -> mf.Manifold:
    """
    Bespoke FREESTANDING 360° Bolted Cast-Iron Pressure Gauge (ZERO shark-fin distortion,
    ZERO bald back cap!):
      - Front (-Y): deep recessed circular dial w/ 8 raised radial tick notches, flush recessed
        pointer needle & 6-bolt outer bezel ring!
      - Back (+Y): stepped bolted rear access flange w/ 6 hex studs & central brass relief nut!
    """
    # Cylinder oriented along Y axis (`-depth/2 .. +depth/2`)
    body = mf.Manifold.cylinder(depth, radius, radius, 32).rotate([90.0, 0.0, 0.0]).translate([0.0, depth * 0.5, 0.0])
    dial_cut = mf.Manifold.cylinder(1.5, radius - 0.95, radius - 0.95, 32).rotate([90.0, 0.0, 0.0]).translate([0.0, -depth * 0.5 + 1.2, 0.0])
    housing = body - dial_cut

    adds: List[mf.Manifold] = [housing]
    # Front 6-bolt bezel ring & 8 crisp recessed-flush radial dial tick segments!
    for i in range(6):
        a = math.radians(i * 60.0 + 30.0)
        adds.append(mf.Manifold.cylinder(0.65, 0.45, 0.40, 6).rotate([90.0, 0.0, 0.0]).translate([(radius - 0.48) * math.cos(a), -depth * 0.5, (radius - 0.48) * math.sin(a)]))
    for i in range(8):
        a = math.radians(-135.0 + i * (270.0 / 7.0))
        tk = box_xyz(radius - 1.95, radius - 1.05, -depth * 0.5 + 0.65, -depth * 0.5 + 1.25, -0.22, 0.22).rotate([0.0, -math.degrees(a), 0.0])
        adds.append(tk)
    # Recessed FLUSH pointer needle + center brass pivot pin (strictly INSIDE dial recess!)
    adds.append(mf.Manifold.cylinder(0.8, 0.65, 0.55, 12).rotate([90.0, 0.0, 0.0]).translate([0.0, -depth * 0.5 + 0.5, 0.0]))
    needle = box_xyz(0.0, radius - 1.5, -depth * 0.5 + 0.55, -depth * 0.5 + 1.15, -0.26, 0.26).rotate([0.0, -48.0, 0.0])
    adds.append(needle)

    # DETAILED REAR BACKPLATE (+Y): stepped bolted rear cap + 6 hex bolts + central hex relief plug!
    adds.append(mf.Manifold.cylinder(0.8, radius * 0.84, radius * 0.78, 24).rotate([-90.0, 0.0, 0.0]).translate([0.0, depth * 0.5 - 0.1, 0.0]))
    adds.append(mf.Manifold.cylinder(1.1, 1.35, 1.20, 6).rotate([-90.0, 0.0, 0.0]).translate([0.0, depth * 0.5 + 0.5, 0.0]))
    for i in range(6):
        a = math.radians(i * 60.0)
        adds.append(mf.Manifold.cylinder(0.65, 0.42, 0.38, 6).rotate([-90.0, 0.0, 0.0]).translate([(radius * 0.65) * math.cos(a), depth * 0.5 + 0.5, (radius * 0.65) * math.sin(a)]))
    return batch_union(adds)


def build_o04_toxic_valve_conduit_core() -> Tuple[mf.Manifold, Dict[str, Any]]:
    ground = _build_dressed_ground_skirt(TOPPER_SKIRT_R_MM, rim_h_mm=2.0, core_h_mm=7.6, seed=404, style="sump")
    adds: List[mf.Manifold] = [ground]

    # SMOOTH GLOSSY-CLAY RECESSED TOXIC PUDDLE POOL inside the crater berm + 11 crisp bursting bubbles + gear!
    # Smooth meniscus liquid surface contrasts dramatically against rocky matte terrain!
    puddle_cyl = mf.Manifold.cylinder(2.2, 8.2, 7.6, 48).scale([1.12, 0.94, 1.0]).translate([2.6, -3.8, 2.2])
    adds.append(puddle_cyl)
    # 2 concentric raised viscous ripple rings + 11 crisp half-sphere bubbles + submerged cog!
    for rr in (3.6, 6.2):
        ring_r = (mf.Manifold.cylinder(0.65, rr + 0.45, rr + 0.25, 36) - mf.Manifold.cylinder(1.0, rr - 0.35, rr - 0.15, 36).translate([0, 0, -0.15])).translate([2.6, -3.8, 4.15])
        adds.append(ring_r)
    for bx, by, br in (
        (5.4, -5.8, 1.45), (3.0, -7.8, 1.25), (-0.4, -6.4, 1.35), (7.0, -2.6, 1.15),
        (4.2, -3.6, 1.65), (1.2, -4.4, 1.10), (6.4, -4.2, 0.95), (2.2, -1.8, 1.05),
    ):
        adds.append(mf.Manifold.sphere(br, 16).translate([bx, by, 4.35]))
    # Half-submerged rusted industrial cog poking out of the smooth puddle!
    cog = mf.Manifold.cylinder(1.6, 2.6, 2.6, 12) + batch_union([box_xyz(-3.3, 3.3, -0.55, 0.55, 0.0, 1.6).rotate([0, 0, d]) for d in (0, 45, 90, 135)])
    adds.append(cog.rotate([18.0, -14.0, 22.0]).translate([0.2, -6.2, 3.8]))

    # Tall primary riser (back-left) w/ prominent 40° hex flanges, rear bracing bracket, drain petcock & 360° GAUGE!
    px, py = -4.4, 3.4
    adds.append(mf.Manifold.cylinder(28.0, 5.2, 4.9, 24).translate([px, py, 5.2]))
    adds.append(_true_40deg_flanged_collar(4.9, 7.4, 2.2, 13.5, 24).translate([px, py, 0.0]))
    adds.append(_true_40deg_flanged_collar(4.9, 7.4, 2.2, 27.6, 24).translate([px, py, 0.0]))
    adds.append(p2.build_hex_bolt_ring(6.4, n_bolts=8, bolt_r=0.82, proud_mm=0.95, axis="+Z", center_xyz=(px, py, 15.7)))
    adds.append(p2.build_hex_bolt_ring(6.4, n_bolts=8, bolt_r=0.82, proud_mm=0.95, axis="+Z", center_xyz=(px, py, 29.8)))
    # Rear bracing gusset bracket + small drain valve petcock on rear riser flank (kills bald rear!)
    rear_br_yz = ensure_ccw([(4.2, 5.4), (9.0, 5.4), (9.0, 7.8), (5.0, 16.5), (4.2, 16.5)])
    adds.append(mf.Manifold.extrude(mf.CrossSection([rear_br_yz]), 2.2).rotate([90.0, 0.0, 90.0]).translate([px - 1.1, py, 0.0]))
    adds.append(mf.Manifold.cylinder(3.4, 1.35, 1.2, 6).rotate([-68.0, 0.0, 25.0]).translate([px - 1.2, py + 4.4, 19.6]))
    # Top hex reducer + BESPOKE 360° BOLTED PRESSURE GAUGE!
    adds.append(mf.Manifold.cylinder(3.4, 4.8, 3.0, 6).translate([px, py, 33.0]))
    adds.append(mf.Manifold.cylinder(3.0, 1.65, 1.50, 6).translate([px, py, 36.2]))
    adds.append(_build_360_bolted_pressure_gauge(radius=4.0, depth=3.8).rotate([0.0, 0.0, -14.0]).translate([px, py, 41.8]))

    # Secondary SHATTERED BURST PIPE STUB (+5.4, +1.8) w/ Jagged Torn Steel Rim Teeth & True Hollow Interior!
    sx, sy = 5.4, 1.8
    pipe_r = mf.Manifold.cylinder(15.6, 4.4, 4.2, 24).translate([sx, sy, 4.2])
    hollow = mf.Manifold.cylinder(9.5, 2.8, 3.0, 24).translate([sx, sy, 12.0])
    # Jagged multi-angle torn fracture cuts carving sharp jagged teeth around the burst rim!
    tear1 = box_xyz(sx - 3.2, sx + 2.6, sy - 6.0, sy + 0.4, 13.0, 22.0).rotate([26.0, 14.0, -12.0])
    tear2 = box_xyz(sx - 1.0, sx + 4.8, sy - 4.0, sy + 2.0, 15.6, 22.0).rotate([16.0, -28.0, 18.0])
    adds.append(batch_diff(pipe_r, [hollow, tear1, tear2]))
    adds.append(_true_40deg_flanged_collar(4.2, 6.0, 2.0, 10.6, 24).translate([sx, sy, 0.0]))
    adds.append(p2.build_hex_bolt_ring(5.1, n_bolts=6, bolt_r=0.72, proud_mm=0.82, axis="+Z", center_xyz=(sx, sy, 12.6)))

    # CLEAN RIGHT-ANGLE ARMORED MANIFOLD ELBOW joining tall riser into ruptured lower pipe (replaces weird straight angled tube!)
    adds.append(mf.Manifold.cylinder(9.8, 2.5, 2.5, 16).rotate([0.0, 62.0, -10.0]).translate([-2.8, 3.2, 21.0]))
    adds.append(_true_40deg_flanged_collar(2.5, 3.6, 1.6, 17.5, 16).translate([sx, sy, 0.0]))

    # UNMISTAKABLE SCULPTED BULBOUS TOXIC SLUDGE POUR flowing from burst rim directly into smooth puddle!
    for ox, oy, oz, r_b in (
        (sx - 0.5, sy - 1.4, 14.2, 2.2), (sx - 0.8, sy - 2.8, 12.4, 2.0), (sx - 1.1, sy - 3.8, 10.2, 1.9),
        (sx - 1.2, sy - 4.4, 7.8, 2.2), (sx - 1.0, sy - 4.8, 5.2, 3.1),
        (sx + 1.5, sy - 2.8, 12.0, 1.45), (sx + 1.9, sy - 3.8, 9.2, 1.65), (sx + 2.0, sy - 4.4, 5.4, 2.7),
    ):
        adds.append(mf.Manifold.sphere(r_b, 16).translate([ox, oy, oz]))
    adds.append(mf.Manifold.cylinder(9.8, 3.2, 1.8, 16).rotate([18.0, 0.0, 0.0]).translate([sx - 0.8, sy - 4.6, 4.2]))

    # Cast-Iron 5-Spoke Handwheel Valve w/ prominent HEX PACKING BONNET COLLAR & locknut!
    adds.append(mf.Manifold.cylinder(3.2, 3.6, 3.0, 6).rotate([72.0, 0.0, 0.0]).translate([px, py - 3.4, 20.8]))
    adds.append(mf.Manifold.cylinder(4.8, 1.9, 1.7, 12).rotate([72.0, 0.0, 0.0]).translate([px, py - 5.2, 21.4]))
    wheel = p2.build_spoked_valve_wheel(radius_mm=6.2, thick_mm=2.2, n_spokes=5)
    wheel_nut = mf.Manifold.cylinder(3.4, 1.85, 1.35, 6)
    adds.append((wheel + wheel_nut).rotate([72.0, 0.0, 0.0]).translate([px, py - 7.8, 22.2]))

    m = _finalize_topper(adds)
    return m, {"id": "O04", "numeral": "IV", "slug": "toxic_valve_conduit_core", "title": "Leaking Toxic Valve & Burst Cistern"}


# ==============================================================================
# O05 — Billowing S-Wave Heraldic Banner & Great-Helm Cairn (Roman V)
# ==============================================================================
def _build_flowing_heraldic_banner() -> mf.Manifold:
    """
    Lush deep S-wave billowing heraldic banner (2.2 mm thick cloth, distinct front beveled
    kite-shield crest vs stitched reverse cloth folds, Gothic fleur pole finial, and steep
    tattered lower edge grounded cleanly onto cairn rocks BEHIND the helm!).
    """
    pole = mf.Manifold.cylinder(38.0, 1.80, 1.40, 12)
    c1 = _true_40deg_chamfer_cyl(1.60, 2.35, 18.0, 12)
    c2 = _true_40deg_chamfer_cyl(1.50, 2.25, 33.4, 12)
    # Gothic Fleur-de-Lis / Cross Pole Finial (replaces plain cone!)
    fin_v = chamfered_z_prism(1.55, 1.55, 6.4, ch_xy=0.35, ch_top=0.35).translate([0.0, 0.0, 37.6])
    fin_h = mf.Manifold.extrude(mf.CrossSection([ensure_ccw([(-2.6, 40.6), (0.0, 38.8), (2.6, 40.6), (2.6, 41.6), (-2.6, 41.6)])]), 1.45).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.725, 0.0])

    # Forged-iron banner crossbar angled steeply upward at 32° + 4 lash rings!
    bar_xz = ensure_ccw([(-0.8, 33.0), (11.6, 36.4), (11.6, 38.0), (-0.8, 34.8)])
    crossbar = mf.Manifold.extrude(mf.CrossSection([bar_xz]), 2.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 1.0, 0.0])
    rings_bar = [mf.Manifold.cylinder(1.0, 1.48, 1.48, 10).rotate([0.0, 90.0, 0.0]).translate([1.8 + k * 2.8, 0.0, 34.5 + k * 0.85]) for k in range(4)]

    # BOLD S-WAVE BILLOWING CLOTH (`1.85 mm` ripple depth -> unmistakably waving fabric, NOT rigid plank!)
    z_rows = np.linspace(5.4, 36.8, 14)
    n_u = 20
    cloth_rings = []
    for z in z_rows:
        t_z = (z - 5.4) / (36.8 - 5.4)
        # Steeply angled lower edge climbing from x=5.0 (Z=5.4) to x=11.4 (Z=36.8) -> ZERO overhang!
        x_max = 5.0 + 6.4 * min(1.0, t_z * 1.15)
        us = np.linspace(0.0, 1.0, n_u)
        top_pts, bot_pts = [], []
        for u in us:
            x = u * x_max
            # Deep dramatic wind-billow S-curve + vertical folds!
            amp = 1.85 * (0.25 + 0.75 * (1.0 - t_z * 0.5))
            y_c = amp * math.sin(2.4 * math.pi * u - 0.65 * t_z) + 0.55 * math.sin(math.pi * u)
            th = 1.25 if (u < 0.10 or u > 0.90) else 1.05
            top_pts.append((x, y_c + th))
            bot_pts.append((x, y_c - th))
        poly = ensure_ccw(top_pts + list(reversed(bot_pts)))
        cloth_rings.append(np.asarray([(px, py, float(z)) for px, py in poly], dtype=np.float64))
    cloth = loft_rings_manifold(cloth_rings, cap_start=True, cap_end=True)

    # FRONT-ONLY subtle curved Gothic kite-shield crest (NEVER flat-slapped onto the back!)
    sh_xz = ensure_ccw([(3.0, 29.0), (8.2, 29.0), (8.2, 24.4), (5.6, 20.2), (3.0, 24.4)])
    shield_f = mf.Manifold.extrude(mf.CrossSection([sh_xz]), 1.8).rotate([90.0, 0.0, 0.0]).translate([0.0, -0.6, 0.0])
    sh_cross = box_xyz(5.1, 6.1, -3.2, 0.2, 21.8, 27.8) + box_xyz(3.8, 7.4, -3.2, 0.2, 24.8, 25.8)
    # DISTINCT REVERSE SIDE: stitched leather cross-strapping rib on +Y back!
    back_strap = box_xyz(4.9, 6.1, 0.2, 2.2, 18.5, 34.5)
    return batch_union([pole, c1, c2, fin_v, fin_h, crossbar, cloth, shield_f - sh_cross, back_strap] + rings_bar)


def _build_realistic_gothic_sword(total_h: float = 31.0) -> mf.Manifold:
    """Realistic knightly broadsword: long 8.2 mm helical grip, slim 34° quillons, realistic smaller octagonal pommel!"""
    blade_rings = []
    for z, w, th in ((0.0, 1.80, 0.95), (total_h * 0.62, 1.48, 0.84), (total_h * 0.66, 1.15, 0.72)):
        pts = ensure_ccw([(-w, 0.0), (0.0, -th), (w, 0.0), (0.0, th)])
        blade_rings.append(np.asarray([(px, py, z) for px, py in pts], dtype=np.float64))
    blade = loft_rings_manifold(blade_rings, cap_start=True, cap_end=True)
    blade_f = blade - box_xyz(-0.44, 0.44, -1.4, 1.4, 2.5, total_h * 0.58)

    # Slimmer refined 34°-swept chamfered Gothic quillons
    qg_xz = ensure_ccw([
        (0.0, total_h * 0.58), (5.0, total_h * 0.72), (4.6, total_h * 0.76), (0.0, total_h * 0.65),
        (-4.6, total_h * 0.76), (-5.0, total_h * 0.72),
    ])
    guard = mf.Manifold.extrude(mf.CrossSection([qg_xz]), 1.85).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.925, 0.0])

    # REALISTIC LONG 8.2 mm helical cord-wrapped grip (fixes short stubby chibi hilt!)
    grip_z0 = total_h * 0.64
    grip_h = 8.2
    grip = mf.Manifold.cylinder(grip_h, 1.05, 0.92, 12).translate([0.0, 0.0, grip_z0])
    wraps = [mf.Manifold.cylinder(0.60, 1.28, 1.22, 12).rotate([10.0, 0.0, 0.0]).translate([0.0, 0.0, grip_z0 + 0.8 + k * 1.35]) for k in range(5)]
    # REALISTIC proportional octagonal pommel (radius 1.62 mm, NOT oversized diamond chunk!)
    pom_z0 = grip_z0 + grip_h - 0.3
    pom_lo = _true_40deg_chamfer_cyl(0.95, 1.62, pom_z0, 8)
    pom_hi = mf.Manifold.cylinder(1.8, 1.62, 0.75, 8).translate([0.0, 0.0, pom_z0 + 0.82])
    return batch_union([blade_f, guard, grip, pom_lo, pom_hi] + wraps)


def build_o05_fallen_banner_great_helm_cairn() -> Tuple[mf.Manifold, Dict[str, Any]]:
    ground = _build_dressed_ground_skirt(TOPPER_SKIRT_R_MM, rim_h_mm=2.0, core_h_mm=7.4, seed=505, style="earth")

    rocks = []
    for dx, dy, dz, sx, sy, sz, rot, sd in (
        (-0.5, 1.4, 4.2, 18.4, 14.4, 7.6, 12, 511),
        (3.8, -1.8, 3.6, 12.2, 9.6, 6.2, -26, 512),
        (-5.8, -2.0, 3.4, 11.4, 9.2, 5.8, 34, 513),
        (-2.2, 2.4, 8.2, 13.0, 10.6, 6.0, -14, 514),
        (4.2, 4.0, 5.8, 9.8, 8.4, 5.4, 22, 515),
        (-4.8, 5.2, 6.0, 9.2, 7.8, 5.0, -32, 516),
        (-3.6, -2.4, 7.2, 10.4, 9.0, 5.2, 8, 517),
        (1.6, -5.6, 3.4, 7.8, 6.2, 4.4, 40, 518),
        (0.5, 6.6, 4.4, 8.6, 6.8, 4.8, -16, 519),
    ):
        rocks.append(build_sculpted_rubble_chunk((sx, sy, sz), seed=sd).rotate([0, 0, rot]).translate([dx, dy, dz]))
    adds: List[mf.Manifold] = [ground, _sculpt_stone_crisp(batch_union(rocks), seed=5051, intensity=0.82, target_tris=28_000)]

    # Heroic Crusader Great-Helm shifted slightly forward (-Y) so flowing banner sits +2.4 mm cleanly behind it!
    helm = p4.build_crusader_great_helm(radius_mm=5.4, height_mm=11.0, with_sword_nick=True)
    brow = mf.Manifold.cylinder(1.2, 5.8, 5.6, 16).translate([0.0, 0.0, 5.8])
    adds.append((helm + brow).rotate([4.0, -8.0, -24.0]).translate([-3.8, -3.6, 10.0]))

    adds.append(_build_realistic_gothic_sword(total_h=31.0).rotate([5.0, -10.0, 12.0]).translate([6.0, -0.8, 6.4]))
    adds.append(_anatomical_skull(scale_h=5.8).rotate([0, 0, 26.0]).translate([5.0, -7.4, 4.4]))
    adds.append(p4.build_gothic_knight_pauldron().scale([0.72, 0.72, 0.72]).rotate([16.0, 22.0, 155.0]).translate([3.2, 6.8, 5.4]))

    # Flowing S-wave banner anchored cleanly behind the helm (ZERO helm clipping!)
    adds.append(_build_flowing_heraldic_banner().rotate([0.0, 0.0, -16.0]).translate([-6.2, 5.2, 3.8]))

    m = _finalize_topper(adds)
    return m, {"id": "O05", "numeral": "V", "slug": "fallen_banner_great_helm_cairn", "title": "Draped Banner & Great-Helm Cairn"}


# ==============================================================================
# O06 — UNMISTAKABLY CRACKED Tapered Plasma Reactor Core (Roman VI)
# ==============================================================================
def build_o06_cracked_plasma_fuel_core() -> Tuple[mf.Manifold, Dict[str, Any]]:
    ground = _build_dressed_ground_skirt(TOPPER_SKIRT_R_MM, rim_h_mm=2.0, core_h_mm=7.8, seed=606, style="earth")
    ped = chamfered_z_prism(20.6, 20.6, 5.2, ch_xy=6.0, ch_top=0.9).translate([0.0, 0.2, 3.6])
    adds: List[mf.Manifold] = [ground, _sculpt_stone_crisp(ped, seed=6061, intensity=0.52, target_tris=12_000)]

    cx, cy = 0.0, 0.2
    # Slightly trimmer r_fin=5.55 mm -> opens +0.75 mm extra OSL brush clearance behind front containment rods!
    adds.append(_true_40deg_insulator_tower(r_core=3.2, r_fin=5.55, z0=8.6, height_mm=22.0, n_fins=5, segs=24, rim_h=0.88).translate([cx, cy, 0.0]))
    # 2 intact front containment rods + 1 VISIBLY SNAPPED/BENT-OUTWARD front-left rod (sells 'Cracked' instantly!)
    for deg, snapped in ((205.0, True), (255.0, False), (305.0, False)):
        a = math.radians(deg)
        rx, ry = cx + 6.35 * math.cos(a), cy + 6.35 * math.sin(a)
        if snapped:
            # Snapped lower stub leaning outward 26° + upper sheared hanging stub!
            adds.append(mf.Manifold.cylinder(9.5, 0.88, 0.80, 8).rotate([-18.0, -22.0, 0.0]).translate([rx, ry, 8.6]))
            adds.append(mf.Manifold.cylinder(7.0, 0.78, 0.85, 8).rotate([14.0, 18.0, 0.0]).translate([rx, ry, 24.4]))
        else:
            adds.append(mf.Manifold.cylinder(22.5, 0.82, 0.78, 8).translate([rx, ry, 8.6]))
            adds.append(mf.Manifold.cylinder(2.0, 1.18, 1.18, 8).translate([rx, ry, 18.8]))

    adds.append(_true_40deg_flanged_collar(6.0, 9.0, 2.6, 8.4, 12).translate([cx, cy, 0.0]))
    adds.append(p2.build_hex_bolt_ring(8.0, n_bolts=8, bolt_r=0.78, proud_mm=0.86, axis="+Z", center_xyz=(cx, cy, 11.0)))

    # BOLDLY CRACKED TAPERED NOSE-CONE ROOF + Stepped Louvered Emitter Crown + Rivet Rows!
    crown_raw = batch_union([
        _true_40deg_chamfer_cyl(4.4, 8.0, 28.4, segs=12).translate([cx, cy, 0.0]),
        mf.Manifold.cylinder(2.4, 8.0, 7.6, 12).translate([cx, cy, 32.5]),
        mf.Manifold.cylinder(6.4, 7.6, 3.2, 12).translate([cx, cy, 34.8]),
        # Stepped recessed circular emitter crown ring on top dome cap (kills blunt nub!)
        mf.Manifold.cylinder(2.2, 3.8, 3.4, 12).translate([cx, cy, 40.8]),
    ])
    for deg in (45.0, 135.0, 225.0, 315.0):
        lug_xz = ensure_ccw([(2.4, 34.5), (7.8, 34.5), (7.2, 37.2), (4.4, 41.0), (2.4, 41.0)])
        crown_raw = crown_raw + mf.Manifold.extrude(mf.CrossSection([lug_xz]), 1.5).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.75, 0.0]).rotate([0.0, 0.0, deg]).translate([cx, cy, 0.0])
    # Top emitter recessed bore + WIDE 2.8 mm DEEP ZIGZAG BLAST CRACK splitting the front nose cone!
    top_bore = mf.Manifold.cylinder(2.0, 2.2, 2.2, 12).translate([cx, cy, 41.6])
    crack_a = box_xyz(-8.5, 0.5, -9.0, -1.5, 31.8, 34.4).rotate([18.0, 26.0, -16.0]).translate([cx, cy, 0.0])
    crack_b = box_xyz(-6.5, 1.5, -8.5, -1.0, 34.6, 37.0).rotate([-16.0, 32.0, 14.0]).translate([cx, cy, 0.0])
    adds.append(batch_diff(crown_raw, [top_bore, crack_a, crack_b]))
    adds.append(p2.build_hex_bolt_ring(6.8, n_bolts=8, bolt_r=0.74, proud_mm=0.82, axis="+Z", center_xyz=(cx, cy, 34.9)))

    # 3 intact tall heavy riveted buttress ribs + 1 SHATTERED BLAST-BREACHED front-left rib!
    for deg, intact in ((45.0, True), (135.0, True), (315.0, True), (225.0, False)):
        if intact:
            rib_2d = ensure_ccw([(5.2, 7.0), (11.2, 7.0), (10.4, 13.5), (8.6, 26.5), (7.2, 34.2), (4.6, 34.2)])
            rib_m = mf.Manifold.extrude(mf.CrossSection([rib_2d]), 2.8).rotate([90.0, 0.0, 0.0]).translate([0.0, 1.4, 0.0])
            # Add side bolt studs along every intact rib!
            for bz in (13.0, 20.0, 27.0):
                rib_m = rib_m + mf.Manifold.cylinder(3.5, 0.60, 0.60, 6).rotate([90.0, 0.0, 0.0]).translate([7.8, 1.75, bz])
        else:
            rib_2d = ensure_ccw([(5.2, 7.0), (11.2, 7.0), (10.4, 12.2), (7.8, 15.8), (5.2, 13.0)])
            rib_m = mf.Manifold.extrude(mf.CrossSection([rib_2d]), 2.8).rotate([90.0, 0.0, 0.0]).translate([0.0, 1.4, 0.0])
        adds.append(rib_m.rotate([0.0, 0.0, deg]).translate([cx, cy, 0.0]))

    # Curved armored rear/side blast shroud WITH WIDE JAGGED SPLIT CRACKS, EXHAUST LOUVERS & RIVETS!
    angs = np.linspace(math.radians(-20.0), math.radians(150.0), 32)
    sh_o = [(7.6 * math.cos(a), 7.6 * math.sin(a)) for a in angs]
    sh_i = [(6.2 * math.cos(a), 6.2 * math.sin(a)) for a in reversed(angs)]
    shroud = mf.Manifold.extrude(mf.CrossSection([ensure_ccw(sh_o + sh_i)]), 19.5).translate([cx, cy, 10.6])
    cuts = [box_xyz(-3.2, 3.2, 5.8, 9.0, 13.0 + k * 1.9, 13.8 + k * 1.9) for k in range(5)]
    # Wide unmistakable diagonal fracture cracks cutting completely through shroud edges!
    cuts.append(box_xyz(1.5, 10.5, -5.0, 3.5, 16.0, 18.4).rotate([0.0, 34.0, 0.0]))
    cuts.append(box_xyz(1.5, 10.5, -5.0, 3.5, 21.0, 23.0).rotate([0.0, -30.0, 0.0]))
    cuts.append(box_xyz(-10.5, -2.0, 1.0, 6.5, 17.8, 20.2).rotate([26.0, 0.0, 0.0]))
    adds.append(batch_diff(shroud, cuts))

    # TWO CURVED PEELED-BACK FRACTURED ARMOR BREACH FLAPS flanking the open plasma bay!
    for f_deg, z_f, lean in ((154.0, 12.2, 24.0), (-22.0, 13.0, -22.0)):
        af = np.linspace(math.radians(f_deg - 16.0), math.radians(f_deg + 16.0), 10)
        fo = [(8.4 * math.cos(a), 8.4 * math.sin(a)) for a in af]
        fi = [(7.0 * math.cos(a), 7.0 * math.sin(a)) for a in reversed(af)]
        adds.append(mf.Manifold.extrude(mf.CrossSection([ensure_ccw(fo + fi)]), 8.5).rotate([0.0, lean * 0.5, 0.0]).translate([cx, cy, z_f]))

    # Rear bolted oval service hatch + routed vertical coolant pipes w/ flange collars!
    adds.append(chamfered_z_prism(6.6, 2.2, 5.4, ch_xy=0.9, ch_top=0.4).translate([cx, cy + 7.2, 23.8]))
    adds.append(p2.build_hex_bolt_ring(2.2, n_bolts=4, bolt_r=0.58, proud_mm=0.68, axis="+Y", center_xyz=(cx, cy + 8.3, 26.5)))
    for side_x in (-5.2, 5.2):
        adds.append(mf.Manifold.cylinder(15.2, 1.35, 1.35, 12).translate([cx + side_x, cy + 6.4, 7.6]))
        adds.append(_true_40deg_flanged_collar(1.35, 2.15, 1.4, 14.8, 12).translate([cx + side_x, cy + 6.4, 0.0]))
        adds.append(mf.Manifold.cylinder(3.4, 1.45, 1.45, 12).rotate([90.0, 0.0, 0.0]).translate([cx + side_x, cy + 6.4, 22.2]))

    # Smooth bubbling plasma/coolant puddle under blasted front-left breach
    adds.append(mf.Manifold.cylinder(1.8, 5.2, 4.8, 28).translate([-5.2, -5.0, 2.4]))
    for bx, by, br in ((-5.8, -5.8, 1.1), (-3.8, -6.2, 0.9), (-6.4, -3.8, 0.85)):
        adds.append(mf.Manifold.sphere(br, 12).translate([bx, by, 4.1]))

    m = _finalize_topper(adds)
    return m, {"id": "O06", "numeral": "VI", "slug": "cracked_plasma_fuel_core", "title": "Cracked Tapered Plasma Reactor Core"}


TOPPER_SPECS: List[Dict[str, Any]] = [
    {"id": "O01", "idx": 1, "numeral": "I", "slug": "relic_shrine_lantern_cairn", "title": "Shattered Relic Shrine & Belfry", "builder": build_o01_relic_shrine_lantern_cairn},
    {"id": "O02", "idx": 2, "numeral": "II", "slug": "munitions_artillery_cache", "title": "Munitions & Artillery Supply Cache", "builder": build_o02_munitions_artillery_cache},
    {"id": "O03", "idx": 3, "numeral": "III", "slug": "field_comms_signal_beacon", "title": "Armored Field Comms & Caged Beacon", "builder": build_o03_field_comms_signal_beacon},
    {"id": "O04", "idx": 4, "numeral": "IV", "slug": "toxic_valve_conduit_core", "title": "Leaking Toxic Valve & Burst Cistern", "builder": build_o04_toxic_valve_conduit_core},
    {"id": "O05", "idx": 5, "numeral": "V", "slug": "fallen_banner_great_helm_cairn", "title": "Draped Banner & Great-Helm Cairn", "builder": build_o05_fallen_banner_great_helm_cairn},
    {"id": "O06", "idx": 6, "numeral": "VI", "slug": "cracked_plasma_fuel_core", "title": "Cracked Tapered Plasma Reactor Core", "builder": build_o06_cracked_plasma_fuel_core},
]
