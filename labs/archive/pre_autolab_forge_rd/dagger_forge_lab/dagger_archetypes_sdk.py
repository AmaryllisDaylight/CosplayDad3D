#!/usr/bin/env python3
"""
Multi-Archetype Cosplay Dagger SDK Modules (`dagger_archetypes_sdk.py`)
=======================================================================
Reusable specialized sculptural weapon modules distilled from all 10 concept archetypes
and our 9 promoted EmberCore CAD libraries (`cap_primitives`, `filigree_primitives`,
`gothic_cathedral`, `norse_knotwork`, `celtic_knotwork_weave`, `clockwork_horology`,
`steampunk_clockwork`, `scifi_mecha`, `organic_morphogenesis`).

Guarantees radical structural & silhouette diversity across the 10 Brand-New Original Daggers!
"""

from __future__ import annotations

import math
from typing import Callable, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import scifi_mecha as sm
from cosplaydad.cad.libs import steampunk_clockwork as sp
import dagger_geometry as dg


# ==============================================================================
# 1. TRUE 3D SINUSOIDAL FLAMBERGE / KRIS WAVE BLADE ENGINE
# ==============================================================================
def build_flamberge_blade(
    z_base: float,
    length: float,
    base_half_w: float = 21.0,
    n_waves: float = 4.5,
    wave_amp: float = 4.2,
    ridge_wave_amp: float = 1.8,
    base_half_thick: float = 6.6,
    asymmetric_kris: bool = False,
    n_steps: int = 148,
) -> mf.Manifold:
    """
    True 3D undulating Flame-Wave Flamberge (symmetric opposition OR serpentine Kris wave!):
      - `asymmetric_kris=False`: Classic European Baroque Flamberge where BOTH edges undulate
        symmetrically (`±wave_amp * sin(...)` or phase-offset opposing flame tongues) + undulating ridge!
      - `asymmetric_kris=True`: Traditional SE Asian / Fantasy Serpentine Kris where centerline
        snakes smoothly across `n_waves` lux curves while blade edges swell rhythmically!
    """
    def prof(u: float):
        # Smooth entry ramp over ricasso (`u < 0.14`) and tip fade (`u > 0.88`)
        w_env = min(1.0, max(0.0, (u - 0.10) / 0.10)) * min(1.0, max(0.0, (1.0 - u) / 0.14))
        taper = 1.0 - 0.89 * (u ** 1.18)
        hw0 = base_half_w * (0.76 + 0.24 * min(1.0, u / 0.14)) * taper
        ht = base_half_thick * (1.0 - 0.64 * (u ** 1.08))
        ang = 2.0 * math.pi * n_waves * max(0.0, u - 0.10)
        if asymmetric_kris:
            # Serpentine snaking centerline + rhythmic swelling width
            cx = wave_amp * 2.1 * math.sin(ang) * w_env * (0.45 + 0.55 * taper)
            hw = hw0 + 0.28 * wave_amp * math.cos(2.0 * ang) * w_env
            xl, xr, xridge = cx - hw, cx + hw, cx + 0.18 * ridge_wave_amp * math.cos(ang) * w_env
        else:
            # Symmetric opposing flame-tongue edges + gently snaking crisp central ridge!
            edge_w = wave_amp * math.sin(ang) * w_env * (0.35 + 0.65 * taper)
            xl = -(hw0 + edge_w)
            xr = +(hw0 + edge_w)
            xridge = ridge_wave_amp * math.sin(ang + 0.5 * math.pi) * w_env * taper
        fw = 0.24 if (0.12 < u < 0.72) else 0.0
        fd = 0.24 * math.sin(math.pi * (u - 0.12) / 0.60) if (0.12 < u < 0.72) else 0.0
        return xl, xr, xridge, ht, fw, fd

    return dg.build_sculpted_blade(z_base, length, prof, section_kind="hollow_ground", n_steps=n_steps)


# ==============================================================================
# 2. DOUBLY-CURVED 3D PIERCED VENETIAN SAIL-GUARD BASKET SHELL
# ==============================================================================
def build_pierced_sail_guard(
    z_bot: float = 132.0,
    z_top: float = 196.0,
    half_width_top: float = 48.0,
    curve_depth_y: float = 34.0,
    shell_thick: float = 4.4,
) -> mf.Manifold:
    """
    True 3D doubly-curved Venetian Main-Gauche Triangular Sail-Guard Shell wrapping over
    the `+Y` knuckle side of the grip, pierced with beveled baroque quatrefoil & scroll
    windows and framed by a thick sculpted rolled outer perimeter rib!
    """
    # Parametric shell surface `(u in [-1, 1], v in [0, 1])` -> (x, y, z)
    # Narrow at pommel-side knuckle root (`v=0, z=z_bot`), flaring wide at crossguard (`v=1, z=z_top`)!
    nu, nv = 40, 36
    us = np.linspace(-1.0, 1.0, nu)
    vs = np.linspace(0.0, 1.0, nv)

    def eval_shell(u_val: float, v_val: float, t_off: float = 0.0) -> np.ndarray:
        # Width flares in a baroque teardrop/shield arch from bottom knuckle tip to crossguard
        w_v = 10.0 + (half_width_top - 10.0) * (math.sin(0.5 * math.pi * v_val) ** 0.85)
        x = u_val * w_v
        # Bowed outward in +Y like a true parrying sail shell guarding the knuckles!
        # Deepest at center u=0, wrapping around to Y=0 at u=±1!
        y_dome = (14.0 + (curve_depth_y - 14.0) * math.sin(math.pi * (0.12 + 0.78 * v_val))) * (1.0 - 0.88 * (u_val ** 2))
        # Subtle vertical arch lift at center
        z = z_bot + v_val * (z_top - z_bot) + 7.0 * (1.0 - u_val ** 2) * (v_val ** 1.4)
        # Approximate outward normal
        ny = 1.0
        nx = 0.55 * u_val
        nl = math.hypot(nx, ny)
        return np.array([x + t_off * (nx / nl), y_dome + t_off * (ny / nl), z], dtype=np.float64)

    # Loft closed solid shell by building closed rings at each `v` station (`outer u: -1..+1`, then `inner u: +1..-1`)!
    rings: list[np.ndarray] = []
    for v_val in vs:
        # Smooth shell thickness taper at very edges
        ht = 0.5 * shell_thick
        outer = [eval_shell(float(u), float(v_val), +ht) for u in us]
        inner = [eval_shell(float(u), float(v_val), -ht) for u in us[::-1]]
        rings.append(np.asarray(outer + inner, dtype=np.float64))
    shell = dg.loft_rings_manifold(rings, cap_ends=True, name="sail_shell")

    # Pierced baroque apertures punched cleanly through the curved sail shell!
    cuts: list[mf.Manifold] = []
    # Central quatrefoil rosette window + flanking symmetric baroque teardrop openings
    for cx, cz, rx, rz in (
        (0.0, z_bot + 0.54 * (z_top - z_bot), 7.5, 9.0),
        (17.5, z_bot + 0.64 * (z_top - z_bot), 5.6, 8.0),
        (-17.5, z_bot + 0.64 * (z_top - z_bot), 5.6, 8.0),
        (11.0, z_bot + 0.34 * (z_top - z_bot), 4.2, 6.2),
        (-11.0, z_bot + 0.34 * (z_top - z_bot), 4.2, 6.2),
        (29.0, z_bot + 0.78 * (z_top - z_bot), 4.4, 5.5),
        (-29.0, z_bot + 0.78 * (z_top - z_bot), 4.4, 5.5),
    ):
        ths = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
        # Pointed baroque vesica/petal contour
        poly = [(cx + rx * math.cos(a), cz + rz * math.sin(a)) for a in ths]
        c_beam = dg.make_beveled_xz_cutter(poly, half_depth_y=45.0, bevel_out=0.7, bevel_y=1.0).translate([0.0, 22.0, 0.0])
        cuts.append(c_beam)
    shell = dg.batch_diff(shell, cuts)

    # Thick rolled baroque outer border rim + central vertical keel rib framing the pierced sail!
    rim_l = np.asarray([eval_shell(-1.0, float(v), 0.3) for v in vs])
    rim_r = np.asarray([eval_shell(+1.0, float(v), 0.3) for v in vs])
    rim_t = np.asarray([eval_shell(float(u), 1.0, 0.4) for u in us])
    mid_rib = np.asarray([eval_shell(0.0, float(v), 1.8) for v in vs])
    rim_parts = [
        dg.sweep_3d_sculpted_arm(rim_l, 3.2, 3.0, profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(rim_r, 3.2, 3.0, profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(rim_t, 3.4, 3.2, profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(mid_rib, 2.6, 2.2, profile="gothic_keel"),
    ]
    # Add raised central quatrefoil medallion boss proudly on the curved front of the sail!
    q_med = fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=11.0, z_outer=3.8, z_foils=2.8)
    p_mid = eval_shell(0.0, 0.54, 0.2)
    q_front = dg.orient_xy_relief_to_xz_bilateral(q_med, 0.0, float(p_mid[2]), y_offset=float(p_mid[1]) - 1.2, mirror_both_sides=False)
    return dg.batch_union([shell, *rim_parts, q_front])


# ==============================================================================
# 3. SCI-FI / MECHA HARD-SURFACE CNC HELPERS (BOLTS, CRYO-FINS, HEX VENTS)
# ==============================================================================
def build_cnc_hex_bolt_xz(x: float, z: float, y_surf: float, r_head: float = 2.6, depth: float = 1.6, bilateral: bool = True) -> mf.Manifold:
    """Countersunk aerospace Allen hex-socket cap screw mounted on blade/guard ±Y faces!"""
    head = mf.Manifold.cylinder(depth + 1.2, r_head, r_head * 0.88, circular_segments=12)
    hex_sock = mf.Manifold.cylinder(depth + 0.5, r_head * 0.52, r_head * 0.52, circular_segments=6).translate([0.0, 0.0, 0.85])
    bolt = (head - hex_sock).rotate([-90.0, 0.0, 0.0]).translate([x, y_surf - 1.0, z])
    if not bilateral:
        return bolt
    return dg.batch_union([bolt, dg.mirror_y(bolt)])


def build_cnc_carabiner_pommel(z_top: float = 52.0, outer_rx: float = 22.0, outer_rz: float = 24.0) -> mf.Manifold:
    """Chamfered tactical finger-ring carabiner pommel with angled CNC armor lugs!"""
    zc = outer_rz + 2.0
    ths = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    # Slightly hexagonal-flattened tactical finger loop
    pts = np.column_stack([outer_rx * np.cos(ths), np.zeros(48), zc + outer_rz * np.sin(ths)])
    ring = dg.sweep_3d_sculpted_arm(pts, 4.6, 6.2, profile="cnc_hex", closed_loop=True)
    # Machined knuckle-impact skull-crusher lug at Z=0
    lug = dg.revolve_profile_rz([(0.0, 0.0), (5.5, 4.5), (7.5, 9.5), (0.0, 9.5)], segs=6, scale_x=1.2, scale_y=0.72)
    # Stepped CNC neck adapter into tactical grip
    neck = dg.revolve_profile_rz(
        [(0.0, zc + outer_rz - 5.0), (14.5, zc + outer_rz - 5.0), (16.5, z_top - 2.0), (14.5, z_top + 4.0), (0.0, z_top + 4.0)],
        segs=6, scale_x=1.12, scale_y=0.82,
    )
    return dg.batch_union([ring, lug, neck])


# ==============================================================================
# 4. CELESTIAL CRESCENT-MOON & 8-POINT STARBURST GUARD HELPER
# ==============================================================================
def build_crescent_starburst_guard(z_center: float = 176.0, span_x: float = 68.0, thickness_y: float = 10.5) -> mf.Manifold:
    """
    Sweeping upturned sculptural Crescent-Moon Crossguard with raised pearl milgrain rim
    cradling a faceted 8-point starburst medallion on BOTH ±Y faces!
    """
    # Sweeping crescent horn profile (`X = -span_x..+span_x`, thick belly at bottom, razor horn tips pointing up!)
    n_st = 56
    us = np.linspace(-1.0, 1.0, n_st)
    ang = us * (0.64 * math.pi)
    r_arc = span_x * 0.92
    pts = np.column_stack([
        r_arc * np.sin(ang),
        np.zeros(n_st),
        z_center + r_arc * (1.0 - np.cos(ang)) * 0.62 - 12.0,
    ])
    # Thick crescent belly in center (`u=0`), razor horn tips at `u=±1`!
    env = np.maximum(0.10, np.cos(0.5 * math.pi * us) ** 0.85)
    hw = 11.5 * env
    hh = thickness_y * (0.30 + 0.70 * env)
    crescent = dg.sweep_3d_sculpted_arm(pts, hw, hh, profile="gothic_keel", taper_tip=False)

    # Pearl milgrain beading row sweeping gracefully along the crescent belly ridge on BOTH ±Y faces!
    beads = []
    for u_b in np.linspace(-0.78, 0.78, 25):
        a_b = u_b * (0.64 * math.pi)
        bx = r_arc * math.sin(a_b)
        bz = z_center + r_arc * (1.0 - math.cos(a_b)) * 0.62 - 12.0
        by = thickness_y * (0.30 + 0.70 * (math.cos(0.5 * math.pi * u_b) ** 0.85))
        br = 1.65 * (0.55 + 0.45 * math.cos(0.5 * math.pi * u_b))
        beads.append(mf.Manifold.sphere(br, circular_segments=10).translate([bx, +by * 0.92, bz]))
        beads.append(mf.Manifold.sphere(br, circular_segments=10).translate([bx, -by * 0.92, bz]))

    # Central circular celestial bezel + faceted 8-point starburst medallion (`cap_primitives`)!
    hub = dg.revolve_profile_rz(
        [(0.0, -thickness_y * 1.15), (15.5, -thickness_y * 1.15), (18.5, -thickness_y * 0.75),
         (18.5, +thickness_y * 0.75), (15.5, +thickness_y * 1.15), (0.0, +thickness_y * 1.15)],
        segs=48,
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_center - 4.0])
    star_flat = cp.build_faceted_8pt_starburst(0.0, 0.0, z_floor=0.0, r_card=14.8, r_diag=10.4, r_in=4.4, peak_h=4.6, edge_h=1.2)
    star_bilat = dg.orient_xy_relief_to_xz_bilateral(star_flat, 0.0, z_center - 4.0, y_offset=thickness_y * 0.98, mirror_both_sides=True)
    return dg.batch_union([crescent, *beads, hub, star_bilat])
