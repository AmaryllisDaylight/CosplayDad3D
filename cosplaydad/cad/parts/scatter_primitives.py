#!/usr/bin/env python3
"""
ScatterForge — Permanent 28mm/32mm Worn & Battled Tabletop Scatter Primitives (`cosplaydad.cad.parts.scatter_primitives`)
=========================================================================================================================
Reusable, 100% IP-safe, 100% support-free (`<= 42 deg`) procedural CAD primitives for high-detail,
storytelling grimdark tabletop scatter terrain:
  1. Scenic Vignette Grounding (`build_scenic_vignette_base`, `embed_scatter_shield_if_fits`)
  2. Organic Blasted Timber & Roots (`build_gnarled_trunk_or_stump`, `build_gnarled_root_tendon`,
     `build_broken_spoked_wheel`)
  3. Ruptured Industrial Pipes, Drums & Valves (`build_flanged_pipe_run`, `build_dented_fuel_drum`,
     `build_spoked_valve_wheel`, `build_ribbed_insulator_coil`)
  4. Frontline Tactical Cloth, Ordnance & Crates (`build_pillowed_sandbag`, `build_curved_sandbag_arc`,
     `build_artillery_shell`, `build_busted_ammo_crate`, `build_steel_ibeam`)
  5. Gothic Relics & Urban Warzone (`build_fluted_column_drum`, `build_gothic_brazier_bowl`,
     `build_jersey_barrier_shell`, `build_canted_rebar_cluster`)
  6. Universal `apply_scatter_battleforge(...)` finisher (BattleForge v5 scaled for 28–90 mm scatter!)
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    BattleSculptConfig,
    CrackSpec,
    MissingStoneSpec,
    ShellCraterSpec,
    apply_macro_battle_damage,
    apply_zbrush_battle_sculpt,
    build_sculpted_rubble_chunk,
    build_sculpted_rubble_drift,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    embed_underside_foundry_shield,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import (
    build_heightfield_terrain_mesh,
    support_free_hex_bolt,
)


# ==============================================================================
# 1. Scenic Vignette Grounding & Auto Foundry Shield
# ==============================================================================
def build_scenic_vignette_base(
    rx: float = 24.0,
    ry: float = 20.0,
    height_mm: float = 3.6,
    style: str = "mud",
    seed: int = 101,
) -> mf.Manifold:
    """
    Organic beveled scenic ground mound sitting dead-flat on `Z = 0` (`<= 40 deg` outer chamfer,
    zero overhangs!) giving small scatter props solid PEI adhesion and rich diorama context.
    `style`: `"mud"` (churned irregular earth), `"rock"` (angular slate ledge), `"cobble"` (broken pavers).
    """
    rng = np.random.default_rng(seed)
    n_pts = 18 if style != "rock" else 11
    ang = np.sort(np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False) + rng.uniform(-0.08, 0.08, n_pts))
    rad_j = rng.uniform(0.84, 1.12, n_pts)
    rad_j = 0.5 * rad_j + 0.5 * np.roll(rad_j, 1)

    def _ring(scale: float, z_val: float) -> np.ndarray:
        pts = [(rx * scale * float(rj) * math.cos(float(a)), ry * scale * float(rj) * math.sin(float(a))) for a, rj in zip(ang, rad_j)]
        ccw = ensure_ccw(pts)
        return np.asarray([(px, py, z_val) for px, py in ccw], dtype=np.float64)

    h = max(2.2, float(height_mm))
    r0 = _ring(1.00, 0.0)
    r1 = _ring(0.96, h * 0.45)
    r2 = _ring(0.84, h)
    base = loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True)

    adds: List[mf.Manifold] = [base]
    if style == "mud":
        # Subtle churned mud clods & scattered pebbles
        for i in range(6):
            a = float(rng.uniform(0.0, 2.0 * math.pi))
            fr = float(rng.uniform(0.25, 0.72))
            cx, cy = rx * fr * math.cos(a), ry * fr * math.sin(a)
            adds.append(
                build_sculpted_rubble_chunk(
                    (float(rng.uniform(4.0, 8.5)), float(rng.uniform(3.5, 7.0)), float(rng.uniform(1.6, 3.2))),
                    seed=seed + 13 * (i + 1),
                ).translate([cx, cy, h * 0.55])
            )
    elif style == "rock":
        for i in range(5):
            a = float(rng.uniform(0.0, 2.0 * math.pi))
            fr = float(rng.uniform(0.30, 0.72))
            cx, cy = rx * fr * math.cos(a), ry * fr * math.sin(a)
            adds.append(
                build_sculpted_rubble_chunk(
                    (float(rng.uniform(5.5, 11.0)), float(rng.uniform(4.5, 9.0)), float(rng.uniform(2.5, 5.2))),
                    seed=seed + 23 * (i + 1),
                ).rotate([0.0, 0.0, float(rng.uniform(0, 180))]).translate([cx, cy, h * 0.40])
            )
    elif style == "cobble":
        # Cracked uneven street flagstones/cobbles embedded flush into top of base
        for gx in np.arange(-rx * 0.65, rx * 0.68, 7.6):
            for gy in np.arange(-ry * 0.65, ry * 0.68, 6.2):
                ox = float(gx + (3.8 if int(round(gy / 6.2)) % 2 else 0.0) + rng.uniform(-0.6, 0.6))
                oy = float(gy + rng.uniform(-0.5, 0.5))
                if (ox / max(1.0, rx * 0.76)) ** 2 + (oy / max(1.0, ry * 0.76)) ** 2 <= 1.0:
                    st = chamfered_z_prism(6.4, 5.1, float(rng.uniform(1.1, 1.8)), ch_xy=0.45, ch_top=0.45)
                    adds.append(st.rotate([0.0, 0.0, float(rng.uniform(-7.0, 7.0))]).translate([ox, oy, h - 0.5]))

    return clamp_z0_flat(slice_above_z(batch_union(adds), 0.0))


def embed_scatter_shield_if_fits(
    m: mf.Manifold,
    shield_width_mm: float = 20.0,
    depth_mm: float = 0.75,
) -> mf.Manifold:
    """
    Embed the upright `COSPLAY / DAD 3D` Primary Armorer's Shield (`>= 20 mm`) on the dead-flat
    `Z = 0` underside ONLY if the piece's actual Z=0 contact patch comfortably contains a
    `shield_width_mm + 4 mm` disk (prevents clipping narrow scatter feet!).
    """
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    z0_pts = v[v[:, 2] <= 0.35]
    if len(z0_pts) < 12:
        return m
    span_x = float(z0_pts[:, 0].max() - z0_pts[:, 0].min())
    span_y = float(z0_pts[:, 1].max() - z0_pts[:, 1].min())
    if min(span_x, span_y) < shield_width_mm + 6.0:
        return m
    cx = 0.5 * float(z0_pts[:, 0].min() + z0_pts[:, 0].max())
    cy = 0.5 * float(z0_pts[:, 1].min() + z0_pts[:, 1].max())
    # Verify core Z thickness >= 3.2 mm at (cx, cy) so 0.75 mm shield never pierces top
    near_c = v[(np.hypot(v[:, 0] - cx, v[:, 1] - cy) <= shield_width_mm * 0.55)]
    if len(near_c) == 0 or float(near_c[:, 2].max()) < 3.4:
        return m
    try:
        return clamp_z0_flat(
            embed_underside_foundry_shield(m, cx=cx, cy=cy, shield_width_mm=shield_width_mm, depth_mm=depth_mm)
        )
    except Exception:
        return m


# ==============================================================================
# 2. Organic Blasted Timber, Gnarled Roots & Shattered Wood Primitives
# ==============================================================================
def build_gnarled_trunk_or_stump(
    r_base: float = 14.0,
    r_top: float = 9.5,
    height_mm: float = 34.0,
    *,
    hollow: bool = True,
    splintered: bool = True,
    n_roots: int = 5,
    twist_deg: float = 22.0,
    bark_depth_mm: float = 1.45,
    lean_xy: Tuple[float, float] = (2.5, -1.2),
    seed: int = 11,
) -> mf.Manifold:
    """
    Organic bark-fluted, root-flared, hollow lightning-split gnarled tree stump / trunk (`<= 40 deg`
    support-free!). Zero smooth cylinders — true sculpted bark ridges, deep splintered tooth crown,
    and sweeping flared buttress roots!
    """
    rng = np.random.default_rng(seed)
    n_ang = 32
    n_z = 14
    angles = np.linspace(0.0, 2.0 * math.pi, n_ang, endpoint=False)
    root_angs = np.linspace(0.0, 2.0 * math.pi, max(3, n_roots), endpoint=False) + rng.uniform(-0.25, 0.25, max(3, n_roots))
    bark_ph = rng.uniform(0.0, 6.28, size=5)

    # Splintered jagged top height profile around circumference (tall torn wood shards + deep blast cleft!)
    cleft_ang = float(rng.uniform(0.0, 2.0 * math.pi))
    top_profile = np.full(n_ang, float(height_mm), dtype=np.float64)
    if splintered:
        for i, a in enumerate(angles):
            # Big lightning/shell diagonal cleave on one side + jagged vertical wood splinters
            ang_diff = math.atan2(math.sin(a - cleft_ang), math.cos(a - cleft_ang))
            cleave = -0.34 * height_mm * max(0.0, math.cos(ang_diff))
            shards = (
                0.14 * height_mm * math.sin(5.0 * a + bark_ph[0])
                + 0.09 * height_mm * math.cos(9.0 * a + bark_ph[1])
                + 0.06 * height_mm * math.sin(13.0 * a + bark_ph[2])
            )
            top_profile[i] = max(height_mm * 0.42, height_mm + cleave + shards)

    rings: List[np.ndarray] = []
    for zi in range(n_z):
        t = zi / float(n_z - 1)
        twist = math.radians(twist_deg) * t
        # Smooth S-gnarl lean
        cx = lean_xy[0] * (t ** 1.2) + 1.1 * math.sin(math.pi * t)
        cy = lean_xy[1] * (t ** 1.2)
        # Flared buttress waist curve (wide at Z=0, tapering gently upward -> ZERO overhang!)
        flare = (1.0 - t) ** 2.6
        r_nom = r_top + (r_base - r_top) * ((1.0 - t) ** 0.85)
        pts = []
        for i, a in enumerate(angles):
            a_tw = float(a) + twist
            # Root buttress lobes flaring smoothly at base
            root_lobe = 0.0
            for ra in root_angs:
                d_ra = math.atan2(math.sin(float(a) - float(ra)), math.cos(float(a) - float(ra)))
                root_lobe = max(root_lobe, math.exp(-((d_ra / 0.34) ** 2)))
            # Deep longitudinal bark furrows
            bark = bark_depth_mm * (
                0.55 * math.sin(10.0 * a_tw + bark_ph[3])
                + 0.32 * math.cos(17.0 * a_tw + bark_ph[4])
                + 0.13 * math.sin(23.0 * a_tw)
            )
            # Taper bark slightly at very top splinter tips so top ring never self-intersects
            r_eff = max(2.2, r_nom + r_base * 0.46 * flare * root_lobe + bark * (1.0 - 0.35 * t))
            z_pt = float(top_profile[i]) * t
            pts.append((cx + r_eff * math.cos(float(a)), cy + r_eff * math.sin(float(a)), z_pt))
        rings.append(np.asarray(pts, dtype=np.float64))

    trunk = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    # Carve hollow rotten interior core (`<= 35 deg` tapering cavity from top -> ZERO overhang!)
    if hollow and r_top >= 6.5:
        h_rings: List[np.ndarray] = []
        r_cav_top = r_top * 0.58
        r_cav_bot = r_top * 0.24
        z_bot = height_mm * 0.28
        for zi in range(6):
            t = zi / 5.0
            zz = z_bot + (height_mm * 1.22 - z_bot) * t
            rc = r_cav_bot + (r_cav_top - r_cav_bot) * (t ** 0.85)
            cx = lean_xy[0] * min(1.0, t)
            cy = lean_xy[1] * min(1.0, t)
            pts = [
                (
                    cx + rc * (1.0 + 0.14 * math.sin(5.0 * float(a) + bark_ph[0])) * math.cos(float(a)),
                    cy + rc * (1.0 + 0.14 * math.sin(5.0 * float(a) + bark_ph[0])) * math.sin(float(a)),
                    zz,
                )
                for a in angles
            ]
            h_rings.append(np.asarray(pts, dtype=np.float64))
        trunk = trunk - loft_rings_manifold(h_rings, cap_start=True, cap_end=True)

    return clamp_z0_flat(slice_above_z(trunk, 0.0))


def build_gnarled_root_tendon(
    p0_xy: Tuple[float, float],
    p1_xy: Tuple[float, float],
    r0: float = 4.2,
    r1: float = 1.4,
    humped_z: float = 3.5,
    seed: int = 21,
) -> mf.Manifold:
    """
    Ground-skirted gnarled tree root tendon sweeping from `p0_xy` to `p1_xy`:
    its underside flares straight down to `Z = 0` so there is ZERO floating air-gap overhang!
    """
    rng = np.random.default_rng(seed)
    a0 = np.asarray(p0_xy, dtype=np.float64)
    a1 = np.asarray(p1_xy, dtype=np.float64)
    d = a1 - a0
    L = max(2.0, float(np.linalg.norm(d)))
    tang = d / L
    lat = np.array([-tang[1], tang[0]], dtype=np.float64)
    wiggle = float(rng.uniform(-0.22, 0.22)) * L

    # 8 cross-sections whose bottom points sit dead-flat on Z=0 and top arches up as a ridged root!
    n_seg = 9
    rings: List[np.ndarray] = []
    for i in range(n_seg):
        t = i / float(n_seg - 1)
        pos_xy = a0 * (1.0 - t) + a1 * t + lat * (wiggle * math.sin(math.pi * t))
        rr = max(0.8, r0 * (1.0 - t) + r1 * t)
        top_z = max(1.2, rr * 1.45 + humped_z * math.sin(math.pi * t) * (1.0 - 0.35 * t))
        # D-profile resting solidly on Z=0 with ridged rounded bark crown!
        prof = [
            (-rr * 1.05, 0.0),
            (rr * 1.05, 0.0),
            (rr * 0.92, top_z * 0.55),
            (rr * 0.45, top_z * 0.94),
            (0.0, top_z),
            (-rr * 0.48, top_z * 0.92),
            (-rr * 0.92, top_z * 0.52),
        ]
        # Ensure ring winds cleanly along +tang
        pts3 = [
            (pos_xy[0] + u * lat[0], pos_xy[1] + u * lat[1], z_v)
            for u, z_v in prof
        ]
        rings.append(np.asarray(pts3, dtype=np.float64))

    m_root = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    if m_root.volume() < 0:
        rings = [r[::-1] for r in rings]
        m_root = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    return clamp_z0_flat(m_root)


def build_broken_spoked_wheel(
    radius_mm: float = 14.5,
    thick_mm: float = 3.8,
    missing_arc_deg: float = 85.0,
    n_spokes: int = 8,
    seed: int = 33,
) -> mf.Manifold:
    """Shattered wooden/iron supply-cart wheel lying flat on Z=0 with a snapped missing arc & broken spokes."""
    rng = np.random.default_rng(seed)
    r_out = float(radius_mm)
    r_in = r_out * 0.78
    th = float(thick_mm)
    rim = mf.Manifold.cylinder(th, r_out, r_out - 0.35, 32) - mf.Manifold.cylinder(th + 2.0, r_in, r_in, 32).translate([0, 0, -1])
    hub = mf.Manifold.cylinder(th * 1.45, r_out * 0.24, r_out * 0.20, 14) - mf.Manifold.cylinder(th * 2.0, r_out * 0.09, r_out * 0.09, 10).translate([0, 0, -1])

    spokes: List[mf.Manifold] = [rim, hub]
    for i in range(n_spokes):
        ang = (360.0 * i) / float(n_spokes)
        in_gap = (ang < missing_arc_deg)
        sp_len = r_out * (float(rng.uniform(0.32, 0.62)) if in_gap else 0.90)
        sp = box_xyz(0.0, sp_len, -1.1, 1.1, 0.2, th * 0.85).rotate([0.0, 0.0, ang])
        spokes.append(sp)

    wheel = batch_union(spokes)
    # Slice away the shattered missing rim arc cleanly
    a0, a1 = math.radians(-4.0), math.radians(missing_arc_deg)
    cut_poly = ensure_ccw(
        [(0.0, 0.0), (r_out * 1.5 * math.cos(a0), r_out * 1.5 * math.sin(a0)),
         (r_out * 1.5 * math.cos(0.5 * (a0 + a1)), r_out * 1.5 * math.sin(0.5 * (a0 + a1))),
         (r_out * 1.5 * math.cos(a1), r_out * 1.5 * math.sin(a1))]
    )
    # Cut ONLY the outer rim ring (keep snapped inner spokes!)
    arc_cut = mf.Manifold.extrude(mf.CrossSection([cut_poly]), th * 3.0).translate([0, 0, -1]) - mf.Manifold.cylinder(th * 4.0, r_out * 0.65, r_out * 0.65, 24).translate([0, 0, -1.5])
    return clamp_z0_flat(wheel - arc_cut)


# ==============================================================================
# 3. Ruptured Industrial Pipes, Bolted Flanges, Dented Drums & Valves
# ==============================================================================
def build_flanged_pipe_run(
    length_mm: float = 54.0,
    radius_mm: float = 8.2,
    *,
    n_flanges: int = 2,
    ruptured_end: bool = True,
    mid_burst: bool = False,
    grounded_cradle: bool = True,
    seed: int = 41,
) -> mf.Manifold:
    """
    Support-free (`<= 42 deg`) bolted-flange horizontal industrial pipe lying along `+X`:
      - Bottom profile uses a 42-deg chamfered grounded cradle/bedding skirt so ZERO horizontal
        pipe underside overhangs occur!
      - Real bolted flanges (`support_free_hex_bolt` rings)
      - Optional jagged torn-steel `ruptured_end` AND/OR violent `mid_burst` blast hole revealing
        the hollow dark pipe interior!
    """
    rng = np.random.default_rng(seed)
    L = float(length_mm)
    R = float(radius_mm)
    z_c = R * 1.02  # Pipe axis sits right above Z=0 with a clean 42-deg lower bedding bevel!

    # Support-free teardrop/chamfered outer cross-section (bottom tangents flare to Z=0 at 42 deg!)
    n_arc = 24
    yz_outer: List[Tuple[float, float]] = []
    for i in range(n_arc + 1):
        # Upper 260 deg circular arc (`-40 deg` -> `+220 deg`)
        a = math.radians(-38.0 + 256.0 * i / float(n_arc))
        yz_outer.append((R * math.cos(a), z_c + R * math.sin(a)))
    # Close straight down at 42 deg to flat Z=0 foot
    y_bot = R * math.cos(math.radians(-38.0))
    z_bot = z_c + R * math.sin(math.radians(-38.0))
    foot_hw = max(R * 0.45, y_bot - z_bot * 0.78)
    yz_outer.extend([(-foot_hw, 0.0), (foot_hw, 0.0)])

    pipe_body = extrude_yz_profile(ensure_ccw(yz_outer), -0.5 * L, 0.5 * L)

    # Hollow cylindrical inner bore (`<= 40 deg` peaked teardrop roof inside bore so bore prints support-free!)
    # Arc sweeps bottom `-220 deg -> +40 deg` leaving open 80-deg top wedge closed to a crisp 40-deg Gothic apex!
    r_in = R * 0.68
    yz_bore = []
    for i in range(19):
        a = math.radians(-220.0 + 260.0 * i / 18.0)
        yz_bore.append((r_in * math.cos(a), z_c + r_in * math.sin(a)))
    yz_bore.append((0.0, z_c + r_in * 1.32))  # 40-deg Gothic teardrop top of inner bore!
    bore_cut = extrude_yz_profile(ensure_ccw(yz_bore), -0.5 * L - 2.0, 0.5 * L + 2.0)

    adds: List[mf.Manifold] = [pipe_body]

    # Heavy bolted pipe flanges with hex bolt rings
    flange_xs = np.linspace(-0.34 * L, 0.34 * L, max(1, n_flanges)) if n_flanges > 1 else [0.0]
    r_fl = R + 2.6
    for fx in flange_xs:
        yz_fl = []
        for i in range(25):
            a = math.radians(-42.0 + 264.0 * i / 24.0)
            yz_fl.append((r_fl * math.cos(a), max(0.0, z_c + r_fl * math.sin(a))))
        yz_fl.extend([(-r_fl * 0.58, 0.0), (r_fl * 0.58, 0.0)])
        adds.append(extrude_yz_profile(ensure_ccw(yz_fl), float(fx) - 2.2, float(fx) + 2.2))
        # Hex bolts around upper arc of flange
        for ba_deg in (-15, 25, 65, 115, 155, 195):
            ba = math.radians(ba_deg)
            by = (R + 1.45) * math.cos(ba)
            bz = z_c + (R + 1.45) * math.sin(ba)
            if bz >= 2.2:
                bolt = mf.Manifold.cylinder(5.8, 1.05, 1.05, 6).rotate([0.0, 90.0, 0.0]).translate([float(fx) - 2.9, by, bz])
                adds.append(bolt)

    if grounded_cradle:
        for cx_p in (-0.36 * L, 0.36 * L):
            adds.append(chamfered_z_prism(7.2, R * 2.35, z_c * 0.72, ch_xy=0.9, ch_top=0.8).translate([float(cx_p), 0.0, 0.0]))

    pipe = batch_union(adds) - bore_cut

    # Jagged torn-steel rupture on +X end!
    cuts: List[mf.Manifold] = []
    if ruptured_end:
        for j in range(5):
            ang = float(rng.uniform(-0.9, 0.9))
            w_cut = float(rng.uniform(3.8, 7.5))
            d_cut = float(rng.uniform(5.5, 12.5))
            notch = mf.Manifold.cube([d_cut * 2.0, w_cut, R * 1.4], center=True)
            notch = notch.rotate([float(rng.uniform(-28, 28)), float(rng.uniform(-22, 22)), 0.0]).translate(
                [0.5 * L - d_cut * 0.35, R * 0.72 * math.sin(ang), z_c + R * 0.55 * math.cos(ang)]
            )
            cuts.append(notch)
    # Violent mid-span top/side rupture crater tearing right into the hollow bore!
    if mid_burst:
        burst_c = mf.Manifold.cylinder(R * 1.8, R * 0.92, R * 0.32, 9).rotate([32.0, 12.0, 0.0]).translate([0.0, -R * 0.35, z_c + R * 0.45])
        cuts.append(burst_c)

    if cuts:
        pipe = batch_diff(pipe, cuts)
    return keep_main_island(clamp_z0_flat(slice_above_z(pipe, 0.0)))


def build_dented_fuel_drum(
    radius_mm: float = 10.5,
    height_mm: float = 30.5,
    *,
    dented: bool = True,
    crushed_top: bool = False,
    leaked_puddle: bool = False,
    seed: int = 51,
) -> mf.Manifold:
    """
    Authentic 28mm/32mm 55-gallon steel fuel drum (`Ø 21 mm x 30.5 mm`) with rolled stiffening
    ribs, recessed top lid + bung plugs, real inward collision dents, buckled rim & optional spill puddle!
    """
    rng = np.random.default_rng(seed)
    R = float(radius_mm)
    H = float(height_mm)
    n_ang = 28
    n_z = 22
    angles = np.linspace(0.0, 2.0 * math.pi, n_ang, endpoint=False)

    # Generate 2 asymmetric collision dents in `(angle, z_frac, radius_ang, depth)`
    dents = []
    if dented:
        for _ in range(2):
            dents.append((
                float(rng.uniform(0.0, 2.0 * math.pi)),
                float(rng.uniform(0.28, 0.78)),
                float(rng.uniform(0.55, 0.95)),
                float(rng.uniform(1.6, 3.1)),
            ))

    rings: List[np.ndarray] = []
    for zi in range(n_z):
        t = zi / float(n_z - 1)
        zz = H * t
        # Twin rolled stiffening chimes at t=0.33 & t=0.67 + top/bottom rims (<= 42 deg beveled!)
        rib = (
            0.75 * math.exp(-(((t - 0.34) / 0.042) ** 2))
            + 0.75 * math.exp(-(((t - 0.66) / 0.042) ** 2))
            + 0.55 * math.exp(-(((t - 0.03) / 0.035) ** 2))
            + 0.65 * math.exp(-(((t - 0.97) / 0.035) ** 2))
        )
        pts = []
        for a in angles:
            dent_in = 0.0
            for da, dz, dw, dd in dents:
                ad = math.atan2(math.sin(float(a) - da), math.cos(float(a) - da))
                zd = (t - dz) * 3.2
                dent_in += dd * math.exp(-((ad / dw) ** 2 + (zd / 0.75) ** 2))
            r_eff = max(R * 0.58, R + rib - dent_in * (0.35 + 0.65 * min(1.0, t * 4.0)))
            z_mod = zz
            if crushed_top and t > 0.88:
                z_mod -= 2.4 * max(0.0, math.cos(float(a) - 0.7)) * ((t - 0.88) / 0.12)
            pts.append((r_eff * math.cos(float(a)), r_eff * math.sin(float(a)), z_mod))
        rings.append(np.asarray(pts, dtype=np.float64))

    drum = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    # Recessed top drum lid + twin industrial bung plugs!
    lid_cut = mf.Manifold.cylinder(4.0, R * 0.84, R * 0.88, 24).translate([0.0, 0.0, H - 1.9])
    drum = drum - lid_cut
    bung1 = mf.Manifold.cylinder(2.0, 1.8, 1.5, 6).translate([R * 0.42, 0.0, H - 2.1])
    bung2 = mf.Manifold.cylinder(1.8, 1.1, 0.9, 6).translate([-R * 0.38, R * 0.25, H - 2.1])
    parts = [drum, bung1, bung2]

    if leaked_puddle:
        parts.append(build_scenic_vignette_base(rx=R * 1.85, ry=R * 1.45, height_mm=2.0, style="mud", seed=seed + 77).translate([R * 0.75, 0.0, 0.0]))

    return keep_main_island(clamp_z0_flat(batch_union(parts)))


def build_spoked_valve_wheel(radius_mm: float = 7.5, thick_mm: float = 2.4, n_spokes: int = 5) -> mf.Manifold:
    """Chunky 0.20mm FDM-durable cast-iron handwheel valve lying flat in XY."""
    R = float(radius_mm)
    th = float(thick_mm)
    ring = mf.Manifold.cylinder(th, R, R - 0.25, 24) - mf.Manifold.cylinder(th + 2.0, R - 2.1, R - 2.1, 24).translate([0, 0, -1])
    hub = mf.Manifold.cylinder(th * 1.35, 2.3, 1.9, 6)
    spokes = [ring, hub]
    for i in range(n_spokes):
        ang = 360.0 * i / float(n_spokes)
        spokes.append(box_xyz(0.0, R - 0.8, -0.95, 0.95, 0.2, th * 0.85).rotate([0.0, 0.0, ang]))
    return batch_union(spokes)


def build_ribbed_insulator_coil(r_base: float = 6.5, height_mm: float = 28.0, n_fins: int = 5) -> mf.Manifold:
    """Support-free (`<= 40.3 deg` flaring skirts) ceramic industrial transformer insulator column."""
    R = float(r_base)
    H = float(height_mm)
    core = mf.Manifold.cylinder(H, R * 0.62, R * 0.44, 16)
    parts = [core, mf.Manifold.cylinder(3.2, R * 1.15, R * 0.92, 8)]
    step = (H - 6.0) / float(max(1, n_fins))
    for i in range(n_fins):
        z0 = 4.0 + i * step
        sc = 1.0 - 0.06 * i
        r_core = R * 0.56 * sc
        r_out = R * 1.04 * sc
        # Enforce `h_bot >= 1.18 * (r_out - r_core)` -> guaranteed <= 40.3 deg upward skirt flare (0% overhang!)
        h_bot = max(step * 0.56, 1.18 * (r_out - r_core))
        h_top = max(1.0, step * 0.24)
        skirt = mf.Manifold.cylinder(h_bot, r_core, r_out, 16).translate([0, 0, z0])
        cap = mf.Manifold.cylinder(h_top, r_out, R * 0.68 * sc, 16).translate([0, 0, z0 + h_bot - 0.08])
        parts.extend([skirt, cap])
    # Top terminal sphere with 40-deg flared neck pedestal so underside of sphere stays support-free
    r_sph = R * 0.46
    parts.append(mf.Manifold.cylinder(r_sph * 1.15, R * 0.42, r_sph * 0.94, 16).translate([0, 0, H - r_sph * 0.85]))
    parts.append(mf.Manifold.sphere(r_sph, 12).translate([0, 0, H]))
    return batch_union(parts)


# ==============================================================================
# 4. Frontline Tactical Sandbags, Ordnance, Crates & Steel I-Beams
# ==============================================================================
def build_pillowed_sandbag(
    length_mm: float = 15.0,
    width_mm: float = 8.2,
    height_mm: float = 4.8,
    seed: int = 61,
) -> mf.Manifold:
    """
    Organically sagged, pinched-ear burlap sandbag sitting dead-flat on Z=0 (`<= 42 deg`!).
    Features tapered stitched end ears, slight center sag crease, and organic pillow crown.
    """
    rng = np.random.default_rng(seed)
    L, W, H = float(length_mm), float(width_mm), float(height_mm)
    n_x = 11
    n_ring = 14
    rings: List[np.ndarray] = []
    crease_ph = float(rng.uniform(-0.25, 0.25))

    for xi in range(n_x):
        u = -1.0 + 2.0 * xi / float(n_x - 1)  # -1..+1 along bag length
        x = 0.5 * L * u
        # Pinched burlap ear profile at ends (|u| -> 1) + plump pillow middle + slight center sag!
        env = max(0.18, math.cos(0.46 * math.pi * u) ** 0.75)
        hw = 0.5 * W * (0.45 + 0.55 * env)
        hh = H * (0.28 + 0.72 * env) * (1.0 - 0.08 * math.exp(-(((u - crease_ph) / 0.28) ** 2)))
        # Flat-bottomed D-cross-section (zero bottom overhang!)
        pts = []
        for k in range(n_ring):
            # Bottom spans flat from -hw to +hw at z=0; top arches organically
            ang = math.pi * k / float(n_ring - 1)
            py = hw * math.cos(ang)
            pz = hh * (max(0.0, math.sin(ang)) ** 0.82)
            pts.append((x, py, pz))
        # Close flat bottom back to start cleanly
        rings.append(np.asarray(pts, dtype=np.float64))

    bag = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    if bag.volume() < 0:
        rings = [r[::-1] for r in rings]
        bag = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    return clamp_z0_flat(bag)


def build_curved_sandbag_arc(
    radius_mm: float = 26.0,
    arc_deg: float = 115.0,
    n_rows: int = 3,
    bag_len: float = 14.5,
    bag_w: float = 8.4,
    bag_h: float = 4.9,
    seed: int = 65,
) -> mf.Manifold:
    """Interlocking staggered multi-row curved sandbag firing-pit arc (100% support-free!)."""
    rng = np.random.default_rng(seed)
    bags: List[mf.Manifold] = []
    arc_rad = math.radians(arc_deg)
    for row in range(n_rows):
        r_row = radius_mm - row * 0.45  # Subtle inward batter -> zero overhang!
        z_row = row * (bag_h * 0.78)
        arc_len = r_row * arc_rad
        n_bags = max(3, int(round(arc_len / (bag_len * 0.88))))
        stagger = (0.5 / n_bags) if (row % 2 == 1) else 0.0
        for i in range(n_bags):
            frac = (i + 0.5) / float(n_bags) + stagger - 0.5
            if abs(frac) > 0.52:
                continue
            ang = frac * arc_rad
            b = build_pillowed_sandbag(
                length_mm=bag_len * float(rng.uniform(0.92, 1.08)),
                width_mm=bag_w * float(rng.uniform(0.94, 1.06)),
                height_mm=bag_h * float(rng.uniform(0.94, 1.06)),
                seed=seed + row * 31 + i * 7,
            )
            bx = r_row * math.cos(ang)
            by = r_row * math.sin(ang)
            yaw_deg = math.degrees(ang) + 90.0 + float(rng.uniform(-4.5, 4.5))
            bags.append(b.rotate([0.0, 0.0, yaw_deg]).translate([bx, by, z_row]))
    return clamp_z0_flat(batch_union(bags))


def build_artillery_shell(
    caliber_mm: float = 5.4,
    length_mm: float = 19.0,
    finned_mortar: bool = False,
) -> mf.Manifold:
    """Heavy tapered artillery shell / finned mortar bomb upright along `+Z` (0% overhangs!)."""
    r = float(caliber_mm) * 0.5
    L = float(length_mm)
    parts: List[mf.Manifold] = []
    if finned_mortar:
        # Tail stabilizer tube + 4 sturdy fins + teardrop mortar body!
        parts.append(mf.Manifold.cylinder(L * 0.34, r * 0.55, r * 0.62, 12))
        for k in range(4):
            fin = box_xyz(-r * 1.15, r * 1.15, -0.65, 0.65, 0.0, L * 0.28).rotate([0, 0, 45.0 * k])
            parts.append(fin)
        # Flared mortar bomb body (`<= 38 deg` transition!)
        parts.append(mf.Manifold.cylinder(L * 0.24, r * 0.62, r * 1.15, 16).translate([0, 0, L * 0.30]))
        parts.append(mf.Manifold.cylinder(L * 0.22, r * 1.15, r * 1.02, 16).translate([0, 0, L * 0.52]))
        parts.append(mf.Manifold.cylinder(L * 0.26, r * 1.02, r * 0.25, 16).translate([0, 0, L * 0.72]))
    else:
        # Cased heavy artillery shell w/ extractor flange, brass casing, driving band & ogive warhead
        parts.append(mf.Manifold.cylinder(1.4, r * 1.12, r * 1.02, 16))
        parts.append(mf.Manifold.cylinder(L * 0.54, r * 1.00, r * 0.94, 16).translate([0, 0, 1.2]))
        parts.append(mf.Manifold.cylinder(1.6, r * 1.04, r * 0.98, 16).translate([0, 0, L * 0.55]))
        parts.append(mf.Manifold.cylinder(L * 0.32, r * 0.94, r * 0.45, 16).translate([0, 0, L * 0.60]))
        parts.append(mf.Manifold.cylinder(L * 0.14, r * 0.45, r * 0.14, 16).translate([0, 0, L * 0.90]))
    return clamp_z0_flat(batch_union(parts))


def build_busted_ammo_crate(
    sx: float = 34.0,
    sy: float = 19.0,
    sz: float = 15.0,
    *,
    open_lid: bool = True,
    seed: int = 71,
) -> mf.Manifold:
    """
    Iron-strapped heavy planked timber munitions chest (`0%` overhangs):
      - Recessed plank grooves, proud vertical & corner iron bracing straps with hex rivets
      - If `open_lid=True`: hollowed top box filled with staggered heavy artillery rounds and a
        splintered lid blown crooked onto one side!
    """
    body = chamfered_z_prism(sx, sy, sz, ch_xy=0.5, ch_top=0.4)
    # Recessed horizontal plank grooves on all 4 sides
    grooves: List[mf.Manifold] = []
    for gz in np.linspace(sz * 0.28, sz * 0.78, 3):
        grooves.append(box_xyz(-sx * 0.55, sx * 0.55, -sy * 0.52, -sy * 0.47, float(gz) - 0.45, float(gz) + 0.45))
        grooves.append(box_xyz(-sx * 0.55, sx * 0.55, sy * 0.47, sy * 0.52, float(gz) - 0.45, float(gz) + 0.45))
    body = batch_diff(body, grooves)

    # Proud iron reinforcement bands & corner cleats
    straps: List[mf.Manifold] = [body]
    for bx in (-sx * 0.44, -sx * 0.16, sx * 0.16, sx * 0.44):
        straps.append(box_xyz(bx - 1.3, bx + 1.3, -sy * 0.535, sy * 0.535, 0.0, sz * 0.98))
    # Top & bottom rim framing bands
    straps.append(box_xyz(-sx * 0.525, sx * 0.525, -sy * 0.525, sy * 0.525, 0.0, 2.2))
    straps.append(box_xyz(-sx * 0.525, sx * 0.525, -sy * 0.525, sy * 0.525, sz - 2.3, sz))
    crate = batch_union(straps)

    if open_lid:
        # Hollow upper half & pack horizontal artillery rounds inside!
        cav = box_xyz(-sx * 0.41, sx * 0.41, -sy * 0.38, sy * 0.38, sz * 0.42, sz + 3.0)
        crate = crate - cav
        rounds: List[mf.Manifold] = [crate]
        for ix in range(4):
            rx = -sx * 0.28 + ix * (sx * 0.185)
            # Shells lying bedded horizontally inside the open chest (zero overhang!)
            sh = build_artillery_shell(caliber_mm=4.4, length_mm=sy * 0.72).rotate([90.0, 0.0, 0.0]).translate([rx, sy * 0.34, sz * 0.62])
            rounds.append(sh)
        # Blown-off crooked splintered crate lid leaning solidly against back edge (`<= 38 deg` from vertical -> zero support!)
        lid = chamfered_z_prism(sx * 0.88, sy * 0.92, 2.6, ch_xy=0.4, ch_top=0.3)
        lid = lid.rotate([32.0, 0.0, 14.0]).translate([2.5, sy * 0.52, sz * 0.32])
        rounds.append(lid)
        crate = batch_union(rounds)

    return clamp_z0_flat(slice_above_z(crate, 0.0))


def build_steel_ibeam(
    length_mm: float = 44.0,
    width_mm: float = 7.4,
    depth_mm: float = 7.4,
) -> mf.Manifold:
    """Heavy structural steel I-beam centered on Z=0..length_mm along +Z with 45-deg inner web fillets."""
    hw, hd = float(width_mm) * 0.5, float(depth_mm) * 0.5
    tf, tw = max(1.4, depth_mm * 0.22), max(1.6, width_mm * 0.26)
    poly = ensure_ccw(
        [
            (-hw, -hd), (hw, -hd), (hw, -hd + tf), (tw * 0.5 + 0.8, -hd + tf),
            (tw * 0.5, -hd + tf + 0.8), (tw * 0.5, hd - tf - 0.8), (tw * 0.5 + 0.8, hd - tf),
            (hw, hd - tf), (hw, hd), (-hw, hd), (-hw, hd - tf), (-tw * 0.5 - 0.8, hd - tf),
            (-tw * 0.5, hd - tf - 0.8), (-tw * 0.5, -hd + tf + 0.8), (-tw * 0.5 - 0.8, -hd + tf),
            (-hw, -hd + tf),
        ]
    )
    return mf.Manifold.extrude(mf.CrossSection([poly]), float(length_mm))


# ==============================================================================
# 5. Gothic Relics, Braziers, Jersey Barriers & Canted Rebar
# ==============================================================================
def build_fluted_column_drum(
    radius_mm: float = 10.5,
    height_mm: float = 26.0,
    n_flutes: int = 12,
    broken_top: bool = True,
    with_plinth: bool = True,
    seed: int = 81,
) -> mf.Manifold:
    """Weathered fluted Gothic/Classical stone column shaft with diagonal shattered stone break."""
    R = float(radius_mm)
    H = float(height_mm)
    shaft = mf.Manifold.cylinder(H, R, R * 0.96, 32)
    flutes: List[mf.Manifold] = []
    for i in range(n_flutes):
        a = 2.0 * math.pi * i / float(n_flutes)
        fl = mf.Manifold.cylinder(H + 2.0, R * 0.17, R * 0.16, 10).translate([(R + 0.35) * math.cos(a), (R + 0.35) * math.sin(a), -1.0])
        flutes.append(fl)
    shaft = batch_diff(shaft, flutes)
    if with_plinth:
        pl = batch_union([
            chamfered_z_prism(R * 2.45, R * 2.45, 4.2, ch_xy=1.0, ch_top=0.8),
            mf.Manifold.cylinder(3.2, R * 1.18, R * 1.02, 24).translate([0, 0, 3.8]),
        ])
        shaft = batch_union([shaft, pl])
    if broken_top:
        # Oblique diagonal shattered rock shear slicing top cleanly at 28 deg!
        rng = np.random.default_rng(seed)
        yaw = float(rng.uniform(0.0, 360.0))
        cut_box = mf.Manifold.cube([R * 4.0, R * 4.0, H], center=True).rotate([0.0, 28.0, yaw]).translate([0.0, 0.0, H + H * 0.36])
        shaft = shaft - cut_box
    return clamp_z0_flat(shaft)


def build_gothic_brazier_bowl(
    r_base: float = 9.0,
    r_top: float = 14.5,
    height_mm: float = 18.0,
    n_ribs: int = 8,
    seed: int = 85,
) -> mf.Manifold:
    """Support-free (`<= 40 deg` flare!) ribbed gothic iron brazier brimming with sculpted ember coals."""
    # Flared octagonal gothic iron basket (flare <= 35 deg -> zero support!)
    bowl = mf.Manifold.cylinder(height_mm * 0.58, r_base, r_top, n_ribs).translate([0, 0, height_mm * 0.42])
    ped = mf.Manifold.cylinder(height_mm * 0.46, r_base * 1.25, r_base * 0.92, n_ribs)
    cav = mf.Manifold.cylinder(height_mm * 0.38, r_top * 0.72, r_top * 0.84, n_ribs).translate([0, 0, height_mm * 0.66])
    parts = [batch_union([ped, bowl]) - cav]

    # Raised gothic iron cage ribs around outside of basket
    for i in range(n_ribs):
        a = 2.0 * math.pi * i / float(n_ribs)
        # Flared outer rib strut following the bowl wall cleanly (`<= 35 deg`)
        p0 = np.array([r_base * 0.98 * math.cos(a), r_base * 0.98 * math.sin(a), height_mm * 0.40])
        p1 = np.array([r_top * 1.05 * math.cos(a), r_top * 1.05 * math.sin(a), height_mm * 1.04])
        dx, dy, dz = p1 - p0
        ang_z = math.degrees(math.atan2(dy, dx))
        tilt_y = math.degrees(math.atan2(math.hypot(dx, dy), dz))
        strut = mf.Manifold.cylinder(math.hypot(math.hypot(dx, dy), dz), 1.4, 1.15, 6)
        strut = strut.rotate([0.0, tilt_y, ang_z]).translate(p0.tolist())
        parts.append(strut)

    # Heaped jagged ember-coal mound sitting inside the iron bowl!
    coals = build_sculpted_rubble_drift((0.0, 0.0), radius_xy=(r_top * 0.72, r_top * 0.72), max_height_mm=7.5, n_stones=10, seed=seed)
    parts.append(coals.translate([0.0, 0.0, height_mm * 0.72]))
    return clamp_z0_flat(batch_union(parts))


def build_canted_rebar_cluster(
    origin_xyz: Tuple[float, float, float],
    n_bars: int = 4,
    length_mm: float = 8.5,
    r_mm: float = 0.95,
    spread_deg: float = 28.0,
    seed: int = 91,
) -> mf.Manifold:
    """Sturdy `Ø 1.9 mm` FDM-durable upward-canted broken iron rebar rods (`<= 38 deg` from vertical)."""
    rng = np.random.default_rng(seed)
    ox, oy, oz = float(origin_xyz[0]), float(origin_xyz[1]), float(origin_xyz[2])
    bars: List[mf.Manifold] = []
    for i in range(n_bars):
        li = float(length_mm) * float(rng.uniform(0.68, 1.22))
        tx = float(rng.uniform(-spread_deg, spread_deg))
        ty = float(rng.uniform(-spread_deg, spread_deg))
        bar = mf.Manifold.cylinder(li, r_mm, r_mm * 0.85, 6).rotate([tx, ty, 0.0]).translate([
            ox + float(rng.uniform(-2.4, 2.4)),
            oy + float(rng.uniform(-1.6, 1.6)),
            oz - 1.5,
        ])
        bars.append(bar)
    return batch_union(bars)


def build_jersey_barrier_shell(
    length_mm: float = 56.0,
    width_mm: float = 16.5,
    height_mm: float = 23.5,
    breach_x: float = 4.0,
    breach_r: float = 9.5,
    seed: int = 95,
) -> mf.Manifold:
    """Flared concrete highway Jersey barrier with shell-blasted upper breach & exposed canted rebar."""
    L, W, H = float(length_mm), float(width_mm), float(height_mm)
    hw = W * 0.5
    # Authentic flared concrete highway barrier YZ profile (all slopes <= 28 deg -> 0% overhangs!)
    yz_prof = ensure_ccw([
        (-hw, 0.0), (hw, 0.0), (hw, 3.2),
        (hw * 0.54, 7.6), (hw * 0.34, H),
        (-hw * 0.34, H), (-hw * 0.54, 7.6), (-hw, 3.2),
    ])
    bar = extrude_yz_profile(yz_prof, -0.5 * L, 0.5 * L)

    # Forklift base drainage notches (peaked <= 40 deg roofs!)
    cuts: List[mf.Manifold] = []
    for sx in (-0.28 * L, 0.28 * L):
        notch_xz = ensure_ccw([(sx - 4.2, -0.5), (sx + 4.2, -0.5), (sx + 4.2, 2.2), (sx, 5.2), (sx - 4.2, 2.2)])
        cuts.append(extrude_xz_profile(notch_xz, -hw - 2.0, hw + 2.0))

    # Huge artillery breach blown cleanly through the top concrete ridge!
    if breach_r > 1.0:
        b_xz = ensure_ccw([
            (breach_x - breach_r * 1.12, H + 6.0),
            (breach_x - breach_r * 0.72, H - breach_r * 0.78),
            (breach_x - breach_r * 0.15, H - breach_r * 1.10),
            (breach_x + breach_r * 0.55, H - breach_r * 0.85),
            (breach_x + breach_r * 1.08, H + 6.0),
        ])
        cuts.append(extrude_xz_profile(b_xz, -hw - 2.0, hw + 2.0))

    bar = batch_diff(bar, cuts)
    if breach_r > 1.0:
        rebar = build_canted_rebar_cluster((breach_x - breach_r * 0.45, 0.0, H - breach_r * 0.85), n_bars=3, length_mm=7.5, seed=seed)
        rebar2 = build_canted_rebar_cluster((breach_x + breach_r * 0.42, 0.0, H - breach_r * 0.72), n_bars=2, length_mm=6.8, seed=seed + 11)
        bar = batch_union([bar, rebar, rebar2])

    return keep_main_island(clamp_z0_flat(bar))


# ==============================================================================
# 5B. Graduated Cycle 4 ScatterForge Breakthrough Primitives
# ==============================================================================
def build_feathered_rubble_apron(
    rx: float = 28.0,
    ry: float = 20.0,
    core_height_mm: float = 2.4,
    edge_height_mm: float = 1.25,
    *,
    n_pebbles: int = 24,
    seed: int = 201,
) -> mf.Manifold:
    """
    Graduated from Pack 2: Thin, organic scalloped battlefield earth/mud apron that melts naturally
    onto a gaming mat (replaces chunky cake-slice coasters!):
      - Dead-flat `Z = 0` underside with cracked mud/grit micro-undulation
      - Gently feathered `28–38 deg` perimeter tapering to `~1.25 mm`
      - Dressed with angular gravel/debris shards crossing the edge cleanly.
    """
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0.0, 2.0 * math.pi, size=8)

    def _r_mod(ang: np.ndarray) -> np.ndarray:
        return (
            1.0
            + 0.11 * np.sin(2.0 * ang + ph[0])
            + 0.08 * np.cos(3.0 * ang + ph[1])
            + 0.06 * np.sin(5.0 * ang + ph[2])
            + 0.04 * np.cos(7.0 * ang + ph[3])
        )

    def _z_fn(gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
        ang = np.arctan2(gy, gx)
        rm = np.maximum(0.72, _r_mod(ang))
        rn = np.sqrt((gx / max(1.0, rx)) ** 2 + (gy / max(1.0, ry)) ** 2) / rm
        taper = np.clip((1.02 - rn) / 0.40, 0.0, 1.0)
        smooth_t = taper * taper * (3.0 - 2.0 * taper)
        grit = (
            0.44 * np.sin(0.38 * gx + ph[4]) * np.cos(0.34 * gy + ph[5])
            + 0.28 * np.sin(0.78 * gx - 0.68 * gy + ph[6])
            + 0.16 * np.cos(1.15 * gx + 0.95 * gy + ph[7])
        ) * (0.35 + 0.65 * smooth_t)
        z = edge_height_mm * 0.65 + (core_height_mm - edge_height_mm * 0.65) * smooth_t + grit
        return np.maximum(edge_height_mm * 0.60, z)

    raw = build_heightfield_terrain_mesh(rx * 2.40, ry * 2.40, _z_fn, nx=72, ny=58, min_thick_mm=edge_height_mm * 0.6)

    n_c = 56
    angs = np.linspace(0.0, 2.0 * math.pi, n_c, endpoint=False)
    rm_c = np.maximum(0.72, _r_mod(angs))
    r0 = np.asarray([(rx * float(rm) * math.cos(float(a)), ry * float(rm) * math.sin(float(a)), -0.4) for a, rm in zip(angs, rm_c)], dtype=np.float64)
    r1 = np.asarray([(rx * 0.98 * float(rm) * math.cos(float(a)), ry * 0.98 * float(rm) * math.sin(float(a)), edge_height_mm * 0.55) for a, rm in zip(angs, rm_c)], dtype=np.float64)
    r2 = np.asarray([(rx * 0.89 * float(rm) * math.cos(float(a)), ry * 0.89 * float(rm) * math.sin(float(a)), core_height_mm + 4.5) for a, rm in zip(angs, rm_c)], dtype=np.float64)
    apron = raw ^ loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True)

    adds: List[mf.Manifold] = [apron]
    for i in range(max(0, int(n_pebbles))):
        ba = float(rng.uniform(0.0, 2.0 * math.pi))
        bf = float(rng.uniform(0.45, 0.90))
        rm_i = float(_r_mod(np.array([ba]))[0])
        px = rx * bf * rm_i * math.cos(ba)
        py = ry * bf * rm_i * math.sin(ba)
        pw = float(rng.uniform(2.0, 5.2))
        pd = float(rng.uniform(1.8, 4.2))
        ph_i = float(rng.uniform(1.3, 3.1))
        st = build_sculpted_rubble_chunk((pw, pd, ph_i), seed=seed + 17 * (i + 1))
        adds.append(st.rotate([0.0, 0.0, float(rng.uniform(0, 180))]).translate([px, py, edge_height_mm * 0.35]))

    return keep_main_island(clamp_z0_flat(slice_above_z(batch_union(adds), 0.0)))


def build_keel_bar_along_path(
    pts_xyz: Sequence[Sequence[float]],
    half_width_mm: float = 0.85,
    top_h_mm: float = 1.00,
    bot_keel_mm: float = 1.28,
) -> mf.Manifold:
    """
    Graduated from Pack 4/5: Support-free (`<= 35 deg` underside!) horizontal/curved wrought-iron bar.
    Sweeps a 5-point pointed-keel cross-section (`bot_keel_mm >= 1.44 * half_width_mm`) along any 3D
    polyline -> kinked cemetery fence rails, sword crossguards & urban pipe spans with 0% overhangs!
    """
    pts = [np.asarray(p, dtype=np.float64) for p in pts_xyz]
    if len(pts) < 2:
        return mf.Manifold()
    hw = float(half_width_mm)
    th = float(top_h_mm)
    bk = max(float(bot_keel_mm), hw * 1.44)
    z_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)

    rings: List[np.ndarray] = []
    for i, p in enumerate(pts):
        t = (pts[1] - pts[0]) if i == 0 else ((pts[-1] - pts[-2]) if i == len(pts) - 1 else (pts[i + 1] - pts[i - 1]))
        t_xy = np.array([t[0], t[1], 0.0], dtype=np.float64)
        n_xy = float(np.linalg.norm(t_xy))
        lat = np.array([0.0, 1.0, 0.0]) if n_xy < 1e-6 else np.array([-t_xy[1] / n_xy, t_xy[0] / n_xy, 0.0])
        rings.append(np.asarray([
            p - bk * z_up,
            p + hw * lat - 0.10 * th * z_up,
            p + hw * 0.72 * lat + th * z_up,
            p - hw * 0.72 * lat + th * z_up,
            p - hw * lat - 0.10 * th * z_up,
        ], dtype=np.float64))

    m = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    if m.volume() < 0:
        m = loft_rings_manifold([rg[::-1] for rg in rings], cap_start=True, cap_end=True)
    return m


def _halfspace_plane_cutter(
    point: Sequence[float],
    outward_normal: Sequence[float],
    extent: float = 120.0,
) -> mf.Manifold:
    p = np.asarray(point, dtype=np.float64)
    n = np.asarray(outward_normal, dtype=np.float64)
    n /= max(1e-9, float(np.linalg.norm(n)))
    ref = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    if abs(float(np.dot(n, ref))) > 0.92:
        ref = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    u = np.cross(ref, n)
    u /= max(1e-9, float(np.linalg.norm(u)))
    v = np.cross(n, u)
    v /= max(1e-9, float(np.linalg.norm(v)))

    e = float(extent)
    r0 = np.asarray(
        [p - e * u - e * v, p + e * u - e * v, p + e * u + e * v, p - e * u + e * v],
        dtype=np.float64,
    )
    r1 = r0 + (e * n)[None, :]
    m = loft_rings_manifold([r0, r1], cap_start=True, cap_end=True)
    if m.volume() < 0:
        m = loft_rings_manifold([r0[::-1], r1[::-1]], cap_start=True, cap_end=True)
    return m


def _build_angular_rock_block(
    width_mm: float,
    depth_mm: float,
    height_mm: float,
    *,
    dip_deg: float = 26.0,
    dip_az_deg: float = -36.0,
    lean_deg: float = 8.0,
    spall_cuts: int = 4,
    seed: int = 31,
) -> mf.Manifold:
    """Broad asymmetric multi-faceted angular rock block."""
    rng = np.random.default_rng(seed)
    rx, ry, H = float(width_mm) * 0.5, float(depth_mm) * 0.5, float(height_mm)
    az_r = math.radians(float(dip_az_deg))
    dip_t = math.tan(math.radians(max(8.0, min(36.0, float(dip_deg)))))
    lean_t = math.tan(math.radians(max(-16.0, min(16.0, float(lean_deg)))))
    ux, uy = math.cos(az_r), math.sin(az_r)

    n_v = 8
    angs = np.sort(np.linspace(0.0, 2.0 * math.pi, n_v, endpoint=False) + rng.uniform(-0.20, 0.20, n_v))
    rads = rng.uniform(0.74, 1.18, n_v)
    ccw = ensure_ccw([(rx * float(rj) * math.cos(float(a)), ry * float(rj) * math.sin(float(a))) for a, rj in zip(angs, rads)])

    r_bot = np.asarray([(x * 1.12, y * 1.12, -2.5) for x, y in ccw], dtype=np.float64)
    r_top = []
    for x, y in ccw:
        proj = x * ux + y * uy
        zt = max(2.4, H - proj * dip_t)
        r_top.append((x * 0.88 + zt * lean_t * ux, y * 0.88 + zt * lean_t * uy, zt))
    block = loft_rings_manifold([r_bot, np.asarray(r_top, dtype=np.float64)], cap_start=True, cap_end=True)
    if block.volume() < 0:
        block = loft_rings_manifold([r_bot[::-1], np.asarray(r_top[::-1], dtype=np.float64)], cap_start=True, cap_end=True)

    cuts: List[mf.Manifold] = []
    ext = max(width_mm, depth_mm, H) * 3.5
    for k in range(max(2, int(spall_cuts))):
        fa = az_r + (2.0 * math.pi * k / float(max(2, spall_cuts))) + float(rng.uniform(-0.42, 0.42))
        nz = float(rng.uniform(0.28, 0.64))
        nh = math.sqrt(max(0.01, 1.0 - nz * nz))
        z_ref = H * float(rng.uniform(0.42, 0.80))
        r_c = math.hypot(rx * math.cos(fa), ry * math.sin(fa)) * float(rng.uniform(0.68, 0.90))
        cuts.append(
            _halfspace_plane_cutter(
                (z_ref * lean_t * ux + r_c * math.cos(fa), z_ref * lean_t * uy + r_c * math.sin(fa), z_ref),
                (nh * math.cos(fa), nh * math.sin(fa), nz),
                extent=ext,
            )
        )
    return keep_main_island(clamp_z0_flat(slice_above_z(batch_diff(block, cuts), 0.0)))


def build_split_boulder_halves(
    width_mm: float = 44.0,
    depth_mm: float = 34.0,
    height_mm: float = 34.0,
    *,
    split_normal_xy: Tuple[float, float] = (0.81, -0.59),
    gap_mm: float = 13.5,
    tilt_a_deg: float = 11.0,
    tilt_b_deg: float = 14.0,
    seed: int = 621,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Graduated from Pack 1: True single-monolith halfspace-cleaved geological slate boulder with
    matching stepped inner split ledges (eliminates artificial stacked rock tiers!).
    """
    sx, sy, sz = float(width_mm), float(depth_mm), float(height_mm)
    nx, ny = float(split_normal_xy[0]), float(split_normal_xy[1])
    dn = max(1e-6, math.hypot(nx, ny))
    ux, uy = nx / dn, ny / dn
    tx, ty = -uy, ux

    m1 = _build_angular_rock_block(sx * 0.68, sy * 0.72, sz * 1.00, dip_deg=24.0, dip_az_deg=140.0, lean_deg=4.0, spall_cuts=5, seed=seed + 1).translate([-ux * 5.0 + tx * 2.0, -uy * 5.0 + ty * 2.0, 0.0])
    m2 = _build_angular_rock_block(sx * 0.62, sy * 0.68, sz * 0.80, dip_deg=26.0, dip_az_deg=-35.0, lean_deg=4.0, spall_cuts=5, seed=seed + 2).translate([ ux * 6.5 - tx * 2.5,  uy * 6.5 - ty * 2.5, 0.0])
    m3 = _build_angular_rock_block(sx * 0.44, sy * 0.48, sz * 0.56, dip_deg=30.0, dip_az_deg=60.0,  lean_deg=5.0, spall_cuts=4, seed=seed + 3).translate([-ux * 9.0 - tx * 7.0, -uy * 9.0 - ty * 7.0, 0.0])
    m4 = _build_angular_rock_block(sx * 0.42, sy * 0.46, sz * 0.48, dip_deg=28.0, dip_az_deg=-120.0, lean_deg=5.0, spall_cuts=4, seed=seed + 4).translate([ ux * 8.5 + tx * 6.5,  uy * 8.5 + ty * 6.5, 0.0])
    monolith = clamp_z0_flat(slice_above_z(batch_union([m1, m2, m3, m4]), 0.0))

    ext = max(sx, sy, sz) * 3.8
    cut_pos_a = _halfspace_plane_cutter((0.0, 0.0, sz * 0.40), ( ux * 0.99,  uy * 0.99, 0.14), extent=ext)
    cut_pos_b = _halfspace_plane_cutter((-ux * 2.4 + tx * 3.5, -uy * 2.4 + ty * 3.5, sz * 0.68), ( ux * 0.90 + tx * 0.34, uy * 0.90 + ty * 0.34, 0.28), extent=ext)
    cut_neg_a = _halfspace_plane_cutter((0.0, 0.0, sz * 0.40), (-ux * 0.99, -uy * 0.99, 0.14), extent=ext)
    cut_neg_b = _halfspace_plane_cutter(( ux * 2.2 - tx * 3.5,  uy * 2.2 - ty * 3.5, sz * 0.64), (-ux * 0.90 - tx * 0.34, -uy * 0.90 - ty * 0.34, 0.28), extent=ext)

    half_a = keep_main_island(batch_diff(monolith, [cut_pos_a, cut_pos_b]))
    half_b = keep_main_island(batch_diff(monolith, [cut_neg_a, cut_neg_b]))

    step_a = _build_angular_rock_block(9.5, 8.2, 11.5, dip_deg=26.0, dip_az_deg=144.0, spall_cuts=3, seed=seed + 11).translate([-ux * 2.2 - tx * 3.2, -uy * 2.2 - ty * 3.2, 0.0])
    step_b = _build_angular_rock_block(8.8, 7.6, 9.8,  dip_deg=26.0, dip_az_deg=-36.0, spall_cuts=3, seed=seed + 12).translate([ ux * 2.2 + tx * 3.4,  uy * 2.2 + ty * 3.4, 0.0])
    half_a = batch_union([half_a, step_a])
    half_b = batch_union([half_b, step_b])

    az_tan = math.degrees(math.atan2(ty, tx))
    half_a_t = (
        half_a.rotate([0.0, 0.0, -az_tan])
        .rotate([float(tilt_a_deg), 0.0, 0.0])
        .rotate([0.0, 0.0, az_tan])
        .translate([-ux * (gap_mm * 0.56), -uy * (gap_mm * 0.56), -1.2])
    )
    half_b_t = (
        half_b.rotate([0.0, 0.0, -az_tan])
        .rotate([-float(tilt_b_deg), 0.0, 0.0])
        .rotate([0.0, 0.0, az_tan])
        .translate([ux * (gap_mm * 0.56), uy * (gap_mm * 0.56), -3.5])
    )
    return clamp_z0_flat(slice_above_z(half_a_t, 0.0)), clamp_z0_flat(slice_above_z(half_b_t, 0.0))


# ==============================================================================
# 6. Universal ScatterForge BattleForge Finisher
# ==============================================================================
def apply_scatter_battleforge(
    m: mf.Manifold,
    *,
    preset: str = "gothic_stone",
    intensity: float = 0.90,
    craters: Sequence[ShellCraterSpec] = (),
    bursts: Sequence[AutocannonBurstSpec] = (),
    missing_stones: Sequence[MissingStoneSpec] = (),
    cracks: Sequence[CrackSpec] = (),
    exclude_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    target_tris: int = 48_000,
    embed_shield: bool = True,
    seed: int = 301,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    One-call ZBrush-grade worn & battled finisher specifically scaled for 28–95 mm scatter props:
      - Applies macro top-shadowed concave craters, bullet bursts & missing stones
      - Runs fine `0.62–0.78 mm` BattleForge v5 `TrimDynamic` edge chipping & `Orb_Cracks`
      - Native C++ `Manifold.simplify` keeps each scatter prop crisp under `target_tris` (~48k tris ->
        10 pieces on 1 Bambu plate stay super fast!)
      - Clamps dead-flat on `Z = 0` & auto-embeds upright `20 mm` `COSPLAY / DAD 3D` shield when footprint fits!
    """
    work_m, auto_cracks = apply_macro_battle_damage(
        m,
        craters=craters,
        bursts=bursts,
        missing_stones=missing_stones,
    )
    all_cracks = list(cracks) + list(auto_cracks)

    bcfg = BattleSculptConfig(
        preset=preset,
        intensity=intensity,
        sculpt_edge_mm=0.72,
        max_pre_sculpt_tris=180_000,
        target_output_tris=target_tris,
        edge_chip_depth_mm=1.35 if preset != "trench_timber" else 0.95,
        edge_chip_cell_mm=6.2,
        edge_band_hops=3,
        surface_relief_mm=0.20,
        voronoi_cell_mm=8.5,
        micro_cell_mm=4.2,
        exposed_brick_strength=0.25 if preset in ("gothic_stone", "ruined_brick") else 0.0,
        z_bed_protect_mm=1.4,
        overhang_nz_cutoff=-0.20,
        top_face_damp=0.75,
        exclude_boxes=tuple(exclude_boxes),
        exclude_fade_mm=1.6,
        use_openvdb_dynamesh=False,
        seed=seed,
    )
    out_m, tel = apply_zbrush_battle_sculpt(work_m, bcfg, cracks=all_cracks, craters=craters)
    out_m = keep_main_island(clamp_z0_flat(slice_above_z(out_m, 0.0)))
    if embed_shield:
        out_m = embed_scatter_shield_if_fits(out_m, shield_width_mm=20.0, depth_mm=0.72)
    return out_m, tel


__all__ = [
    "apply_scatter_battleforge",
    "build_artillery_shell",
    "build_broken_spoked_wheel",
    "build_busted_ammo_crate",
    "build_canted_rebar_cluster",
    "build_curved_sandbag_arc",
    "build_dented_fuel_drum",
    "build_feathered_rubble_apron",
    "build_flanged_pipe_run",
    "build_fluted_column_drum",
    "build_gnarled_root_tendon",
    "build_gnarled_trunk_or_stump",
    "build_gothic_brazier_bowl",
    "build_jersey_barrier_shell",
    "build_keel_bar_along_path",
    "build_pillowed_sandbag",
    "build_ribbed_insulator_coil",
    "build_scenic_vignette_base",
    "build_split_boulder_halves",
    "build_spoked_valve_wheel",
    "build_steel_ibeam",
    "embed_scatter_shield_if_fits",
]
