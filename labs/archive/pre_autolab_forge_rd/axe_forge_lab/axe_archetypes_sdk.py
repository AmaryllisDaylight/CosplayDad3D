#!/usr/bin/env python3
"""
Multi-Archetype Cosplay Axe SDK Modules (`axe_archetypes_sdk.py`)
=================================================================
Reusable high-craft sculptural weapon modules built on `axe_geometry` and our 9 promoted
EmberCore CAD SDK libraries (`cap_primitives`, `filigree_primitives`, `gothic_cathedral`,
`norse_knotwork`, `celtic_knotwork_weave`, `clockwork_horology`, `steampunk_clockwork`,
`scifi_mecha`, `organic_morphogenesis`).

Powers both the 7-Round Development Benchmarks (`B1..B4`) and Radical Archetypal Diversity
across the 10 Brand-New Original Cosplay Axes (`A01..A10`).
"""

from __future__ import annotations

import math
from typing import List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import clockwork_horology as ck
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import norse_knotwork as nk
from cosplaydad.cad.libs import steampunk_clockwork as sp
import axe_geometry as ag


# ==============================================================================
# 1. GOTHIC CATHEDRAL ROSE WINDOW, BATTLEMENT CROWN & CLUSTERED COLONNETTE HAFT
# ==============================================================================
def build_gothic_rose_window_assembly(
    cheek: ag.BladeCheekSurface,
    cx: float,
    cz: float,
    outer_r: float = 32.0,
    n_spokes: int = 8,
    add_flanking_trefoils: bool = True,
    blade_dir_x: float = -1.0,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Create a monumental pierced Gothic Rose Window assembly (`cutter`, `tracery_frame`)
    conformed to a hollow-ground axe cheek:
      - Beveled circular window cutout (`outer_r`)
      - Proud 3D `gothic_keel` outer bezel ring + inner oculus ring + central rosette boss
      - `n_spokes` radiating mullion ribs branching into pointed gothic petal cusps!
      - Optional flanking pointed-lancet corner apertures above/below the rose!
    """
    ths = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    rose_poly = [(cx + outer_r * math.cos(a), cz + outer_r * math.sin(a)) for a in ths]
    cut_main, frame_outer = ag.build_pierced_cheek_window(
        rose_poly, cheek, bevel_out=1.8, bevel_y=3.0,
        add_rim_frame=True, rim_hw=3.4, rim_hh=2.8, rim_profile="gothic_keel",
    )

    cutters = [cut_main]
    frames = [frame_outer]

    # Inner oculus ring (`0.34 * outer_r`) & central gothic boss medallion (spanning full thickness!)
    r_in = outer_r * 0.33
    y_mid = max(5.2, float(cheek.eval_y(cx, cz)) + 0.5)
    ths_in = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    oc_pts = np.column_stack([cx + r_in * np.cos(ths_in), np.zeros(36), cz + r_in * np.sin(ths_in)])
    frames.append(ag.sweep_3d_sculpted_arm(oc_pts, 2.6, y_mid * 0.85, profile="gothic_keel", closed_loop=True))

    # Central quatrefoil medallion boss spanning both sides cleanly!
    q_med = fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=r_in * 0.92, z_outer=3.2, z_foils=2.4)
    q_core = mf.Manifold.cylinder(y_mid * 1.4, r_in * 0.65, r_in * 0.65, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([cx, y_mid * 0.70, cz])
    frames.append(q_core)
    frames.append(ag.orient_xy_relief_to_xz_bilateral(q_med, cx, cz, y_offset=y_mid * 0.58, mirror_both_sides=True))

    # Radiating Gothic spoke mullions + pointed lancet petal arches between every pair of spokes!
    for k in range(n_spokes):
        a0 = 2.0 * math.pi * k / n_spokes
        a1 = 2.0 * math.pi * (k + 1) / n_spokes
        am = 0.5 * (a0 + a1)

        # Straight radiating colonnette spoke from inner oculus to outer rim
        p_sp = np.column_stack([
            cx + np.linspace(r_in * 0.92, outer_r * 1.04, 10) * math.cos(a0),
            np.zeros(10),
            cz + np.linspace(r_in * 0.92, outer_r * 1.04, 10) * math.sin(a0),
        ])
        frames.append(ag.sweep_3d_sculpted_arm(p_sp, 2.1, y_mid * 0.76, profile="gothic_keel"))

        # Pointed gothic arch cusp bridging spokes `a0` -> apex `am` -> `a1` near outer rim!
        r_foot = outer_r * 0.66
        r_apex = outer_r * 0.98
        p_f0 = np.array([cx + r_foot * math.cos(a0), 0.0, cz + r_foot * math.sin(a0)])
        p_f1 = np.array([cx + r_foot * math.cos(a1), 0.0, cz + r_foot * math.sin(a1)])
        p_ap = np.array([cx + r_apex * math.cos(am), 0.0, cz + r_apex * math.sin(am)])
        c0 = np.array([cx + (r_foot + 0.55 * (r_apex - r_foot)) * math.cos(a0 + 0.16 * (a1 - a0)), 0.0,
                       cz + (r_foot + 0.55 * (r_apex - r_foot)) * math.sin(a0 + 0.16 * (a1 - a0))])
        c1 = np.array([cx + (r_foot + 0.55 * (r_apex - r_foot)) * math.cos(a1 - 0.16 * (a1 - a0)), 0.0,
                       cz + (r_foot + 0.55 * (r_apex - r_foot)) * math.sin(a1 - 0.16 * (a1 - a0))])
        arc_l = ag.sample_bezier_3d(p_f0, c0, p_ap, p_ap, n=10)
        arc_r = ag.sample_bezier_3d(p_f1, c1, p_ap, p_ap, n=10)
        frames.append(ag.sweep_3d_sculpted_arm(arc_l, 1.85, y_mid * 0.68, profile="gothic_keel"))
        frames.append(ag.sweep_3d_sculpted_arm(arc_r, 1.85, y_mid * 0.68, profile="gothic_keel"))

    if add_flanking_trefoils:
        # Pair of sharp pointed gothic lancet piercings above & below the rose toward the blade tips!
        for sgn_z in (-1.0, +1.0):
            lx = cx + blade_dir_x * (outer_r * 0.52)
            lz = cz + sgn_z * (outer_r * 1.48)
            rx_l, rz_l = outer_r * 0.28, outer_r * 0.44
            # Pointed almond / vesica gothic lancet contour
            t_v = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
            poly_l = [
                (lx + rx_l * math.sin(a) * (1.0 - 0.20 * abs(math.cos(a))), lz + rz_l * math.cos(a))
                for a in t_v
            ]
            c_l, f_l = ag.build_pierced_cheek_window(
                poly_l, cheek, bevel_out=1.3, bevel_y=2.4,
                add_rim_frame=True, rim_hw=2.4, rim_hh=2.1, rim_profile="gothic_keel",
            )
            cutters.append(c_l)
            frames.append(f_l)

    return ag.batch_union(cutters), ag.batch_union(frames)


def build_cathedral_battlement_crown(
    cx: float,
    z_base: float,
    rx: float = 24.0,
    ry: float = 19.0,
    spire_h: float = 64.0,
) -> mf.Manifold:
    """
    Turreted Gothic Cathedral Battlement Crown atop the axe socket (directly inspired by C01!):
      - Flared gothic cornice base + crenellated octagonal gallery parapet
      - 4 flanking crocketed corner spire pinnacles
      - Central soaring faceted cathedral steeple finial!
    """
    parts: list[mf.Manifold] = []
    # Stepped cornice & parapet drum (`z_base .. z_base + 22`)
    base_c = ag.revolve_profile_rz(
        [(0.0, 0.0), (0.85, 0.0), (1.08, 6.0), (0.96, 12.0), (1.12, 18.0), (0.98, 22.0), (0.0, 22.0)],
        segs=8, scale_x=rx, scale_y=ry,
    ).rotate([0.0, 0.0, 22.5]).translate([cx, 0.0, z_base])
    parts.append(base_c)

    # 4 corner crocketed mini-spires framing the central steeple!
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(ang_d)
        px = cx + rx * 0.88 * math.cos(rad)
        py = ry * 0.88 * math.sin(rad)
        pin = ag.revolve_profile_rz(
            [(0.0, 0.0), (5.2, 0.0), (5.8, 7.0), (4.4, 15.0), (5.4, 21.0), (2.2, 34.0), (0.9, 42.0), (0.0, 42.0)],
            segs=6,
        ).translate([px, py, z_base + 14.0])
        parts.append(pin)

    # Central soaring reliquary steeple (`z_base + 16 .. z_base + 16 + spire_h`)
    parts.append(ag.build_crown_finial(cx, z_base + 16.0, height=spire_h, base_r=min(rx, ry) * 0.62, style="gothic_spire"))
    return ag.batch_union(parts)


def build_clustered_colonnette_haft(
    z0: float,
    z1: float,
    core_rx: float = 12.0,
    core_ry: float = 11.0,
    col_r: float = 5.4,
    bay_zs: Sequence[float] = (155.0, 290.0, 420.0),
) -> mf.Manifold:
    """
    Authentic Gothic Cathedral Clustered-Colonnette Shaft:
      - Octagonal core pier + 4 proud attached corner colonnette shafts + 4 diagonal flutes
      - Divided into rhythmic architectural bays by stepped octagonal brass cornice bands!
    """
    parts: list[mf.Manifold] = []
    haft_c = ag.AxeHaftCarrier(z0, z1, rx_mid=core_rx, ry_mid=core_ry)
    parts.append(haft_c.build_haft_manifold(facets=8, n_z=40))

    # 4 proud bundled half-columns running along cardinal axes (N/S/E/W)
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(ang_d)
        ox = core_rx * 0.96 * math.cos(rad)
        oy = core_ry * 0.96 * math.sin(rad)
        col = mf.Manifold.cylinder(z1 - z0, col_r, col_r, circular_segments=20).translate([ox, oy, z0])
        parts.append(col)
    # 4 thinner intermediate diagonal bead ribs
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(ang_d)
        ox = core_rx * 0.92 * math.cos(rad)
        oy = core_ry * 0.92 * math.sin(rad)
        rib = mf.Manifold.cylinder(z1 - z0, col_r * 0.56, col_r * 0.56, circular_segments=12).translate([ox, oy, z0])
        parts.append(rib)

    # Stepped architectural bay cornice bands wrapping the clustered shaft!
    outer_c = ag.AxeHaftCarrier(z0, z1, rx_mid=core_rx + col_r * 0.72, ry_mid=core_ry + col_r * 0.72)
    for bz in bay_zs:
        parts.append(ag.build_haft_collar(outer_c, bz, height=22.0, radial_pad=3.2, style="gothic_octagonal"))
        parts.append(ag.build_haft_collar(outer_c, bz - 13.0, height=7.0, radial_pad=1.6, style="beaded_molding"))
        parts.append(ag.build_haft_collar(outer_c, bz + 13.0, height=7.0, radial_pad=1.6, style="beaded_molding"))
    return ag.batch_union(parts)


# ==============================================================================
# 2. CLOCKWORK ASTROLABE OPENWORK HUB & EXTERNAL STEAM CONDUITS
# ==============================================================================
def build_clockwork_astrolabe_hub(
    cx: float,
    cz: float,
    outer_r: float = 46.0,
    inner_r: float = 33.5,
    half_thick_y: float = 17.5,
    n_rivets: int = 16,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Build the monumental riveted circular Clockwork Astrolabe Hub (`cutter`, `hub_assembly`)
    housing a true 3D multi-depth horology gear train inside a pierced central window (`C05`!):
      - `cutter`: clean central through-bore cylinder (`inner_r`) to open the dark recessed gear bay
      - `hub_assembly`: stepped chamfered brass porthole bezel, `n_rivets` dome rivets,
        recessed thin dark backplate (or open through-window with dual-layer crossing bridges!),
        central Swiss curved-spoke sun gear, 3 meshing satellite involute gears, and axle bosses!
    """
    # Through-window cutter opening inside the central socket (`inner_r - 1.5`)
    cutter = mf.Manifold.cylinder(half_thick_y * 3.0, inner_r - 1.0, inner_r - 1.0, circular_segments=64).rotate([90.0, 0.0, 0.0]).translate([cx, half_thick_y * 1.5, cz])

    parts: list[mf.Manifold] = []
    # Stepped chamfered circular brass astrolabe bezel ring (`inner_r .. outer_r`)
    bezel_rz = [
        (inner_r - 1.2, -half_thick_y * 0.88),
        (outer_r - 3.5, -half_thick_y * 0.88),
        (outer_r + 1.5, -half_thick_y * 0.62),
        (outer_r + 1.5, +half_thick_y * 0.62),
        (outer_r - 3.5, +half_thick_y * 0.88),
        (inner_r - 1.2, +half_thick_y * 0.88),
        (inner_r + 2.2, +half_thick_y * 1.06),
        (outer_r - 6.0, +half_thick_y * 1.06),
        (outer_r - 4.2, +half_thick_y * 0.90),
    ]
    # Simpler clean closed annulus cross-section rotated into XZ plane!
    ring_out = mf.Manifold.cylinder(half_thick_y * 1.92, outer_r, outer_r, circular_segments=72)
    ring_in = mf.Manifold.cylinder(half_thick_y * 2.20, inner_r, inner_r, circular_segments=72).translate([0.0, 0.0, -half_thick_y * 0.14])
    ring_lip = (
        mf.Manifold.cylinder(half_thick_y * 2.26, outer_r - 3.8, outer_r - 3.8, circular_segments=72)
        - mf.Manifold.cylinder(half_thick_y * 2.50, inner_r + 3.6, inner_r + 3.6, circular_segments=72).translate([0.0, 0.0, -half_thick_y * 0.12])
    ).translate([0.0, 0.0, -half_thick_y * 0.17])
    bezel = (ring_out - ring_in) + ring_lip
    bezel = bezel.translate([0.0, 0.0, -half_thick_y * 0.96]).rotate([90.0, 0.0, 0.0]).translate([cx, 0.0, cz])
    parts.append(bezel)

    # Perimeter brass dome rivets around BOTH ±Y faces of the astrolabe ring!
    r_riv = 0.5 * (inner_r + outer_r)
    for k in range(n_rivets):
        ang = 2.0 * math.pi * k / n_rivets
        rx = cx + r_riv * math.cos(ang)
        rz = cz + r_riv * math.sin(ang)
        rv = mf.Manifold.sphere(2.5, circular_segments=12).scale([1.0, 0.72, 1.0]).translate([rx, half_thick_y * 1.12, rz])
        parts.extend([rv, ag.mirror_y(rv)])

    # Structural recessed openwork cross-bridge spiders holding the gear train rigidly in BOTH planes!
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(ang_d)
        pts_b = np.array([
            [cx + 6.0 * math.cos(rad), 0.0, cz + 6.0 * math.sin(rad)],
            [cx + (inner_r * 0.55) * math.cos(rad), 0.0, cz + (inner_r * 0.55) * math.sin(rad)],
            [cx + (inner_r + 3.0) * math.cos(rad), 0.0, cz + (inner_r + 3.0) * math.sin(rad)],
        ])
        parts.append(ag.sweep_3d_sculpted_arm(pts_b, 2.8, 3.6, profile="forged_octagonal"))

    # 3-Tier Multi-Depth Horology Gear Train INSIDE the open circular astrolabe window!
    # Center Swiss curved-spoke Sun Gear (`z=18, m=1.62 -> pitch r = 14.58 mm`) spanning Y = -7.5..+7.5
    g_sun = ck.make_swiss_curved_spoke_gear_flat(
        cx=0.0, cy=0.0, module=1.62, n_teeth=18,
        z_bot=-7.5, z_top=+7.5, n_spokes=5, hub_r=5.0, hub_z_extra=1.2,
        corbel_lower_teeth=0.0,
    ).scale([1.0 / ck.XC, 1.0, 1.0]).rotate([90.0, 0.0, 0.0]).translate([cx, 0.0, cz])
    parts.append(g_sun)

    # Central stepped brass tourbillon jewel boss & axle pin proud on BOTH faces
    axle = ag.revolve_profile_rz(
        [(0.0, -half_thick_y * 0.95), (5.5, -half_thick_y * 0.95), (7.5, -half_thick_y * 0.65),
         (7.5, +half_thick_y * 0.65), (5.5, +half_thick_y * 0.95), (0.0, +half_thick_y * 0.95)],
        segs=24,
    ).rotate([90.0, 0.0, 0.0]).translate([cx, 0.0, cz])
    parts.append(axle)

    # 3 Meshing Satellite Involute Gears (`z=11, m=1.62`, exact center distance = 1.62*(18+11)/2 = 23.49 mm!)
    d_mesh = 1.62 * (18 + 11) * 0.5
    for ang_d in (35.0, 155.0, 275.0):
        rad = math.radians(ang_d)
        gx = cx + d_mesh * math.cos(rad)
        gz = cz + d_mesh * math.sin(rad)
        g_sat = ag.build_involute_gear_xz(gx, gz, y_center=0.0, n_teeth=11, module_mm=1.62, thickness_y=11.0, n_spokes=4, bore_r=2.8, rot_deg=ang_d + 16.0)
        pin = mf.Manifold.cylinder(15.0, 3.2, 3.2, circular_segments=16).rotate([90.0, 0.0, 0.0]).translate([gx, 7.5, gz])
        # Anchor strut from satellite pin directly into inner bezel wall so 100% solid & printable!
        p_anc = np.array([
            [gx, 0.0, gz],
            [cx + (inner_r + 2.5) * math.cos(rad), 0.0, cz + (inner_r + 2.5) * math.sin(rad)],
            [cx + (inner_r + 4.0) * math.cos(rad), 0.0, cz + (inner_r + 4.0) * math.sin(rad)],
        ])
        parts.extend([g_sat, pin, ag.sweep_3d_sculpted_arm(p_anc, 2.4, 3.0, profile="forged_octagonal")])

    # Secondary offset foreground small escapement pinion (`±Y = ±8.5`) for true 3D clockwork depth!
    for ang_d in (95.0, 215.0, 335.0):
        rad = math.radians(ang_d)
        px = cx + 19.5 * math.cos(rad)
        pz = cz + 19.5 * math.sin(rad)
        g_fg = ag.build_involute_gear_xz(px, pz, y_center=7.5, n_teeth=10, module_mm=1.25, thickness_y=4.8, n_spokes=3, bore_r=2.0)
        parts.extend([g_fg, ag.mirror_y(g_fg)])
        pin_fg = mf.Manifold.cylinder(22.0, 2.2, 2.2, circular_segments=14).rotate([90.0, 0.0, 0.0]).translate([px, 11.0, pz])
        parts.append(pin_fg)

    return cutter, ag.batch_union(parts)


def build_external_conduit_pipes(
    haft: ag.AxeHaftCarrier,
    z0: float,
    z1: float,
    pipe_r: float = 3.6,
    radial_off: float = 5.2,
    clamp_zs: Sequence[float] = (140.0, 240.0, 340.0, 430.0),
) -> mf.Manifold:
    """Twin vertical copper pressure conduits with flared brass compression fittings along the haft!"""
    parts: list[mf.Manifold] = []
    zs = np.linspace(z0, z1, 48)
    for th in (0.0, math.pi):
        # Smooth offset tube with curved return elbows plunging back into the haft at both ends!
        s = np.linspace(0.0, 1.0, 48)
        off_arr = radial_off * np.sin(math.pi * np.clip((s - 0.0) / 0.08, 0.0, 0.5)) * np.sin(math.pi * np.clip((1.0 - s) / 0.08, 0.0, 0.5))
        pts = haft.eval_xyz(np.full(48, th), zs, off_arr)
        parts.append(ag.sweep_3d_sculpted_arm(pts, pipe_r, pipe_r, profile="round", ref_normal=(0.0, 1.0, 0.0)))
        # Turned brass pipe-fitting collars along each conduit
        for cz in clamp_zs:
            P, _, _, N = haft.eval_frame(np.array([th]), np.array([cz]))
            pf = P[0] + N[0] * radial_off
            nut = mf.Manifold.cylinder(12.0, pipe_r + 2.2, pipe_r + 2.2, circular_segments=6).translate([float(pf[0]), float(pf[1]), float(pf[2]) - 6.0])
            parts.append(nut)
    for cz in clamp_zs:
        parts.append(ag.build_haft_collar(haft, cz, height=16.0, radial_pad=radial_off + 2.6, style="cnc_clamp"))
    return ag.batch_union(parts)


# ==============================================================================
# 3. JAPANESE ASANOHA KUMIKO CHEEK LATTICE (FOR SAMURAI / EASTERN AXES)
# ==============================================================================
def build_asanoha_kumiko_cheek_panel(
    cheek: ag.BladeCheekSurface,
    x_min: float,
    x_max: float,
    z_min: float,
    z_max: float,
    mask_fn,
    hex_r: float = 16.0,
    bar_hw: float = 1.45,
    bar_hh: float = 1.65,
    y_embed: float = 0.25,
) -> mf.Manifold:
    """
    Generate an authentic crisp Japanese *Asanoha* (hemp-leaf 6-pointed starburst) Kumiko
    wood-joinery lattice conformed directly onto BOTH ±Y hollow-ground cheeks of an axe!
    """
    segs_2d: list[Tuple[Tuple[float, float], Tuple[float, float]]] = []
    dx = hex_r * 1.5
    dz = hex_r * math.sqrt(3.0)
    cols = int((x_max - x_min) / dx) + 3
    rows = int((z_max - z_min) / dz) + 3

    seen = set()

    def _add_seg(a, b):
        # Quantize key to avoid duplicate overlapping ribs
        k1 = (round(a[0], 1), round(a[1], 1))
        k2 = (round(b[0], 1), round(b[1], 1))
        key = (k1, k2) if k1 < k2 else (k2, k1)
        if key in seen:
            return
        mid_x, mid_z = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if mask_fn(a[0], a[1]) and mask_fn(b[0], b[1]) and mask_fn(mid_x, mid_z):
            seen.add(key)
            segs_2d.append((a, b))

    for ic in range(-1, cols):
        for ir in range(-1, rows):
            cx = x_min + ic * dx
            cz = z_min + ir * dz + (0.5 * dz if (ic % 2 != 0) else 0.0)
            c = (cx, cz)
            # 6 outer vertices of the hexagon
            verts = [
                (cx + hex_r * math.cos(math.radians(60.0 * k)), cz + hex_r * math.sin(math.radians(60.0 * k)))
                for k in range(6)
            ]
            # Asanoha starburst: hexagon rim + 6 spokes + 6 internal triangles meeting at inner kite centroids!
            for k in range(6):
                v0 = verts[k]
                v1 = verts[(k + 1) % 6]
                _add_seg(v0, v1)
                _add_seg(c, v0)
                # Centroid of equilateral sub-triangle (c, v0, v1)
                m = ((c[0] + v0[0] + v1[0]) / 3.0, (c[1] + v0[1] + v1[1]) / 3.0)
                _add_seg(c, m)
                _add_seg(v0, m)
                _add_seg(v1, m)

    parts: list[mf.Manifold] = []
    for a, b in segs_2d:
        ax, az = float(a[0]), float(a[1])
        bx, bz = float(b[0]), float(b[1])
        dx_s, dz_s = bx - ax, bz - az
        ln_s = max(math.hypot(dx_s, dz_s), 1e-6)
        # Extend each bar +0.65 mm at both ends so vertices fuse solidly without tangent pinches!
        ext = 0.65
        a_ext = (ax - ext * dx_s / ln_s, az - ext * dz_s / ln_s)
        b_ext = (bx + ext * dx_s / ln_s, bz + ext * dz_s / ln_s)
        pts_xz = np.linspace(a_ext, b_ext, 5)
        parts.append(ag.sweep_conformal_cheek_rib(
            pts_xz, cheek, half_w=bar_hw, half_h=bar_hh, y_embed=y_embed,
            profile="forged_octagonal", bilateral=True,
        ))
    return ag.batch_union(parts)


# ==============================================================================
# 4. NORSE CONFORMAL INTERLACE SOCKET PANEL & BEARDED SCROLL CURL
# ==============================================================================
def build_norse_braided_cheek_border(
    cheek: ag.BladeCheekSurface,
    pts_xz: np.ndarray,
    amp_perp: float = 4.2,
    n_waves: float = 5.5,
    ribbon_hw: float = 2.0,
    ribbon_hh: float = 1.85,
    over_under_dy: float = 0.75,
) -> mf.Manifold:
    """
    Sweep a TRUE 3D over-under interwoven 2-strand Norse/Celtic guilloché plait conformally
    along ANY curve `pts_xz` directly on the curved hollow-ground cheek of a battle axe!
    """
    arr = np.asarray(pts_xz, dtype=np.float64)
    tang = np.gradient(arr, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
    # In-plane perpendicular vector in XZ
    perp = np.column_stack([-tang[:, 1], tang[:, 0]])
    s = np.linspace(0.0, 1.0, len(arr))
    env = np.minimum(1.0, s / 0.08) * np.minimum(1.0, (1.0 - s) / 0.08)

    parts: list[mf.Manifold] = []
    for sign in (+1.0, -1.0):
        ph = 2.0 * math.pi * n_waves * s
        xy_strand = arr + (sign * amp_perp * np.sin(ph) * env)[:, None] * perp
        # Over-under modulation perpendicular to the cheek (`+Y` depth wave!)
        ys = cheek.eval_y(xy_strand[:, 0], xy_strand[:, 1]) + 0.55 + sign * over_under_dy * np.cos(ph) * env
        pts3 = np.column_stack([xy_strand[:, 0], ys, xy_strand[:, 1]])
        rib = ag.sweep_3d_sculpted_arm(
            pts3, half_w=ribbon_hw, half_h=ribbon_hh, profile="gothic_keel",
            ref_normal=(0.0, 1.0, 0.0), taper_both=True,
        )
        parts.extend([rib, ag.mirror_y(rib)])
    return ag.batch_union(parts)


# ==============================================================================
# 5. CNC MECHA HEX BOLT, CRYO-FINS & CARABINER POMMEL
# ==============================================================================
def build_cnc_hex_bolt_xz(
    x: float,
    z: float,
    y_surf: float,
    r_head: float = 3.2,
    depth: float = 2.0,
    bilateral: bool = True,
) -> mf.Manifold:
    head = mf.Manifold.cylinder(depth + 1.5, r_head, r_head * 0.88, circular_segments=12)
    sock = mf.Manifold.cylinder(depth + 0.6, r_head * 0.52, r_head * 0.52, circular_segments=6).translate([0.0, 0.0, 1.0])
    bolt = (head - sock).rotate([-90.0, 0.0, 0.0]).translate([x, y_surf - 1.2, z])
    if not bilateral:
        return bolt
    return ag.batch_union([bolt, ag.mirror_y(bolt)])


def build_cnc_carabiner_pommel(
    x_center: float = 0.0,
    z_top: float = 62.0,
    outer_rx: float = 24.0,
    outer_rz: float = 26.0,
) -> mf.Manifold:
    """Machined aerospace tactical hexagonal carabiner finger-ring pommel with impact lug!"""
    zc = outer_rz + 4.0
    ths = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    pts = np.column_stack([outer_rx * np.cos(ths), np.zeros(48), zc + outer_rz * np.sin(ths)])
    ring = ag.sweep_3d_sculpted_arm(pts, 5.5, 7.2, profile="cnc_hex", closed_loop=True)
    lug = ag.revolve_profile_rz([(0.0, 0.0), (6.5, 5.5), (9.0, 11.5), (0.0, 11.5)], segs=6, scale_x=1.25, scale_y=0.78)
    neck = ag.revolve_profile_rz(
        [(0.0, zc + outer_rz - 6.0), (16.5, zc + outer_rz - 6.0), (19.0, z_top - 2.0), (16.5, z_top + 6.0), (0.0, z_top + 6.0)],
        segs=6, scale_x=1.15, scale_y=0.84,
    )
    return ag.batch_union([ring, lug, neck]).translate([x_center, 0.0, 0.0])


# ==============================================================================
# 6. ARTICULATED VERTEBRAL SPINE HAFT & COILED AMMONITE/CORAL POMMEL (FOR B4 & ORGANIC AXES)
# ==============================================================================
def build_vertebral_spine_haft(
    haft: ag.AxeHaftCarrier,
    z0: float = 54.0,
    z1: float = 456.0,
    n_vertebrae: int = 19,
    spinous_dir_x: float = +1.0,
) -> mf.Manifold:
    """
    True 3D Articulated Vertebral Column Haft with:
      - Interlocking waisted hourglass vertebral drums along the curved spine
      - Swept-back sharp dorsal spinous processes (`+X` rear spine!) & twin lateral transverse wings (`±Y`)
      - Twin organic helical calcified tendon vines coiling around the entire spinal shaft!
    """
    parts: list[mf.Manifold] = []
    zs = np.linspace(z0, z1, n_vertebrae)
    dz = (z1 - z0) / max(n_vertebrae - 1, 1)

    for idx, zc in enumerate(zs):
        s = (zc - z0) / max(z1 - z0, 1.0)
        rx_a, ry_a, cx_a = haft.radii_and_cx(np.array([zc]))
        cx, tilt_deg = haft.center_and_tilt_deg(zc)
        rx, ry = float(rx_a[0]), float(ry_a[0])

        # Hourglass vertebral centrum disk with flared top/bottom articular rims!
        hh = 0.56 * dz
        v_drum = ag.revolve_profile_rz(
            [
                (0.0, -hh), (0.94, -hh), (1.16, -0.68 * hh),
                (0.84, 0.0), (1.16, +0.68 * hh), (0.94, +hh), (0.0, +hh),
            ],
            segs=24, scale_x=rx, scale_y=ry,
        )
        # Dorsal spinous blade fin angling outward-downward along `spinous_dir_x`!
        sp_len = 13.0 + 5.5 * math.sin(math.pi * s)
        sp_pts = ag.sample_bezier_3d(
            [spinous_dir_x * (rx * 0.72), 0.0, +0.18 * hh],
            [spinous_dir_x * (rx + 0.45 * sp_len), 0.0, -0.05 * hh],
            [spinous_dir_x * (rx + 0.82 * sp_len), 0.0, -0.45 * hh],
            [spinous_dir_x * (rx + sp_len), 0.0, -0.82 * hh],
            n=12,
        )
        spinous = ag.sweep_3d_sculpted_arm(
            sp_pts, np.linspace(4.2, 1.3, 12), np.linspace(3.4, 1.0, 12),
            profile="gothic_keel", taper_tip=True,
        )
        # Twin bilateral transverse bone nubs flaring slightly on `±Y`!
        tw_pts = ag.sample_bezier_3d(
            [0.0, ry * 0.72, 0.0],
            [spinous_dir_x * 3.0, ry + 5.2, -2.5],
            [spinous_dir_x * 5.0, ry + 7.4, -5.0],
            [spinous_dir_x * 6.0, ry + 8.0, -6.5],
            n=8,
        )
        tw_p = ag.sweep_3d_sculpted_arm(tw_pts, np.linspace(3.6, 1.4, 8), np.linspace(3.2, 1.2, 8), profile="bone_rib", ref_normal=(1.0, 0.0, 0.0), taper_tip=True)
        vert = ag.batch_union([v_drum, spinous, tw_p, ag.mirror_y(tw_p)])
        parts.append(vert.rotate([0.0, tilt_deg, 0.0]).translate([cx, 0.0, zc]))

    # Twin braided calcified coral/tendon cords winding smoothly along the outside of the spine!
    n_t = 120
    zt = np.linspace(z0 + 4.0, z1 - 4.0, n_t)
    st = np.linspace(0.0, 1.0, n_t)
    for ph in (0.4, math.pi + 0.4):
        ths = ph + 2.0 * math.pi * 2.5 * st
        pts = haft.eval_xyz(ths, zt, 2.8 + 1.4 * np.sin(10.0 * math.pi * st))
        parts.append(ag.sweep_3d_sculpted_arm(pts, 3.2, 2.6, profile="bone_rib", ref_normal=(0.0, 1.0, 0.0)))
    return ag.batch_union(parts)


def build_ammonite_coral_pommel(
    x_center: float = 0.0,
    z_top: float = 60.0,
    curl_dir_x: float = -1.0,
) -> mf.Manifold:
    """
    Sculpted Coiled Fossilized Ammonite / Sea-Coral Root Pommel (matching C07!):
      - Logarithmic spiral bone-curl coiling cleanly inward with articulated dorsal ridge bosses
      - Embracing curved root talons climbing seamlessly up into the spinal haft!
    """
    parts: list[mf.Manifold] = []
    # Logarithmic spiral in XZ plane (`Z = 6..52`, coiling inward toward `curl_dir_x`)
    n_s = 64
    ts = np.linspace(0.0, 1.0, n_s)
    ang = -0.35 * math.pi + ts * (2.25 * math.pi)
    r_sp = 27.0 * ((1.0 - 0.80 * ts) ** 1.05)
    cx_sp = x_center + curl_dir_x * 6.0
    cz_sp = 28.0
    pts_sp = np.column_stack([
        cx_sp - curl_dir_x * r_sp * np.cos(ang),
        np.zeros(n_s),
        cz_sp + r_sp * np.sin(ang),
    ])
    hw = 10.5 * (1.0 - 0.72 * ts) + 1.6 * np.sin(14.0 * math.pi * ts) * (1.0 - 0.6 * ts)
    hh = 11.5 * (1.0 - 0.68 * ts) + 1.2 * np.sin(14.0 * math.pi * ts) * (1.0 - 0.6 * ts)
    parts.append(ag.sweep_3d_sculpted_arm(pts_sp, np.maximum(2.0, hw), np.maximum(2.2, hh), profile="bone_rib", taper_tip=True))

    # Central fossilized coral boss pearl seated inside the spiral eye
    parts.append(mf.Manifold.sphere(7.5, circular_segments=20).scale([1.0, 1.35, 1.0]).translate([cx_sp, 0.0, cz_sp]))

    # 3 clasping coral-tendon root ribs rising from the spiral collar into the haft (`Z = 34..z_top+14`)
    for th_d in (0.0, 120.0, 240.0):
        rad = math.radians(th_d)
        r_pts = ag.sample_bezier_3d(
            [x_center + 16.0 * math.cos(rad), 13.0 * math.sin(rad), 34.0],
            [x_center + 22.0 * math.cos(rad + 0.25), 18.0 * math.sin(rad + 0.25), 48.0],
            [x_center + 18.0 * math.cos(rad + 0.45), 15.0 * math.sin(rad + 0.45), z_top + 2.0],
            [x_center + 13.0 * math.cos(rad + 0.55), 11.0 * math.sin(rad + 0.55), z_top + 16.0],
            n=18,
        )
        parts.append(ag.sweep_3d_sculpted_arm(r_pts, np.linspace(5.2, 2.2, 18), np.linspace(4.6, 2.0, 18), profile="bone_rib", taper_tip=True))
    return ag.batch_union(parts)


# ==============================================================================
# 7. CELESTIAL STARBURST CHEEK MEDALLION & CONFORMAL MILGRAIN BEAD ARCS
# ==============================================================================
def build_conformal_milgrain_arc(
    cheek: ag.BladeCheekSurface,
    pts_xz: np.ndarray,
    bead_r: float = 2.0,
    y_embed: float = 0.25,
    bilateral: bool = True,
) -> mf.Manifold:
    """Line a curved hollow-ground axe cheek with a crisp jewelry-grade pearl milgrain bead row!"""
    arr = np.asarray(pts_xz, dtype=np.float64)
    ys = cheek.eval_y(arr[:, 0], arr[:, 1]) + y_embed
    beads = []
    for x, y, z in zip(arr[:, 0], ys, arr[:, 1]):
        b = mf.Manifold.sphere(bead_r, circular_segments=10).translate([float(x), float(y), float(z)])
        beads.append(b)
        if bilateral:
            beads.append(ag.mirror_y(b))
    return ag.batch_union(beads)


def build_conformal_starburst_on_cheek(
    cheek: ag.BladeCheekSurface,
    cx: float,
    cz: float,
    r_outer: float = 24.0,
    y_embed: float = -0.6,
) -> mf.Manifold:
    """Project a crisp faceted 8-point Celestial Starburst medallion conformally onto BOTH ±Y cheeks!"""
    star = cp.build_faceted_8pt_starburst(
        0.0, 0.0, z_floor=0.0,
        r_card=r_outer, r_diag=r_outer * 0.70, r_in=r_outer * 0.30,
        peak_h=4.6, edge_h=1.2,
    )
    ring_pts = np.column_stack([
        cx + (r_outer * 1.06) * np.cos(np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)),
        cz + (r_outer * 1.06) * np.sin(np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)),
    ])
    ring = ag.sweep_conformal_cheek_rib(ring_pts, cheek, half_w=2.4, half_h=2.0, y_embed=0.25, profile="gothic_keel", closed_loop=True)
    star_conf = ag.conform_xy_relief_to_cheek(star, cheek, cx, cz, y_embed=y_embed, bilateral=True)
    return ag.batch_union([star_conf, ring])

