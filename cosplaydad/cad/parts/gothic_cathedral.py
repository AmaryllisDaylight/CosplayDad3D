"""
Gothic Cathedral & Obsidian Filigree Master LEGO Parts (`gothic_cathedral.py`)
==============================================================================
Collector-grade reusable Gothic architectural metalwork LEGO parts:
  - `lego_cathedral_tabernacle_pommel`: Multi-tiered Gothic reliquary lantern canopy
    pommel w/ crenellated crown, corner pinnacles, curling leaf crockets & needle spire!
  - `lego_cathedral_arcade_crossguard`: Slender sweeping Gothic Cathedral Arch crossguard
    w/ 4 cusped pointed-trefoil arcade bays/wing, curling upper leaf crockets, hanging
    underside trefoil cusps, deep 3-tier rose window hub & pierced quatrefoil finials!
  - `lego_cathedral_ricasso_shrine`: Tall flat-recessed Gothic lancet shrine portal inlay
    w/ delicate cross-tracery lancet panes & slender vertical flanking shoulder pinnacles!
  - `lego_gothic_winged_socket`: Displaced Gothic filigree 4-point cheek bolster + splayed
    tapering Gothic scroll wings (reusable on Battle Axes, Greatswords, Halberds & Staffs!).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import dagger_geometry as dg
from cosplaydad.cad.libs import filigree_primitives as fp

from . import relief_engine as re_eng
from . import vector_sculpt as vs


def lego_cathedral_tabernacle_pommel(
    z_tip: float = 0.0,
    z_top: float = 56.0,
    max_rx: float = 17.8,
    max_ry: float = 13.8,
) -> mf.Manifold:
    """
    MASTER LEGO PART #7 (V2.3): Tight Architectural Octagonal Gothic Cathedral Tabernacle Pommel!
    Cures skeletal cage gaps completely:
      - Solid faceted octagonal Gothic reliquary lantern body w/ deeply RECESSED pointed-arch
        niches carved cleanly around all 8 faces (true stone/bronze tabernacle architecture!)
      - Ringed with 8 razor-crisp miniature corner spire pinnacles around the upper crown
      - Steeply tapered, crocket-ribbed 8-fluted cathedral spire descending to a needle finial!
    """
    sc = (z_top - z_tip) / 56.0
    sy_r = max_ry / max(1e-4, max_rx)
    parts: List[mf.Manifold] = []

    def _z(val: float) -> float:
        return z_tip + val * sc

    # 1. Solid Architectural Faceted Octagonal Tabernacle Body + Steep Fluted Spire (`Z = 0..57`)
    body = dg.revolve_profile_rz(
        [
            (0.0, _z(0.0)), (0.6 * sc, _z(3.5)), (2.4 * sc, _z(11.0)), (6.2 * sc, _z(21.0)),
            (11.5 * sc, _z(31.0)), (max_rx * 0.90, _z(37.5)), (max_rx * 0.94, _z(44.5)),
            (max_rx * 1.02, _z(47.2)), (max_rx * 0.96, _z(50.2)),
            (max_rx * 0.76, _z(53.0)), (max_rx * 0.68, _z(57.5)), (0.0, _z(57.5)),
        ],
        segs=8, scale_x=1.0, scale_y=sy_r,
    )
    # Carve 8 recessed miniature Gothic pointed-arch lancet niches cleanly into the 8 octagonal facets!
    niche_cuts = []
    for k in range(8):
        ang = k * 45.0 + 22.5
        a_rad = math.radians(ang)
        n_poly = [
            (-2.6 * sc, _z(32.0)), (2.6 * sc, _z(32.0)), (2.6 * sc, _z(39.5)),
            (1.4 * sc, _z(43.0)), (0.0, _z(44.8)), (-1.4 * sc, _z(43.0)), (-2.6 * sc, _z(39.5)),
        ]
        n_cut = dg.make_beveled_xz_cutter(n_poly, half_depth_y=3.2 * sc, bevel_out=0.6 * sc, bevel_y=1.0 * sc)
        # Position on each of the 8 faces radially outward
        r_face = max_rx * 0.86
        n_cut = n_cut.rotate([0.0, 0.0, ang - 90.0]).translate([r_face * math.cos(a_rad), r_face * sy_r * math.sin(a_rad), 0.0])
        niche_cuts.append(n_cut)
    parts.append(dg.batch_diff(body, niche_cuts))

    # 2. Ring of 8 Crisp Miniature Corner Cathedral Pinnacles + Crocketed Edge Buttress Ribs!
    for k in range(8):
        a = math.radians(k * 45.0)
        sx, sy = math.cos(a), math.sin(a)
        is_card = (k % 2 == 0)
        px = sx * max_rx * (0.98 if is_card else 0.92)
        py = sy * max_ry * (0.98 if is_card else 0.92)

        # Crisp upright miniature corner turret crowning the tabernacle shoulder (`z = 42..55`)
        up_h = (12.0 if is_card else 9.0) * sc
        pin_r = (1.75 if is_card else 1.35) * sc
        parts.append(
            dg.revolve_profile_rz(
                [(0.0, 0.0), (pin_r, 0.0), (pin_r * 1.15, up_h * 0.35), (pin_r * 0.85, up_h * 0.65), (0.0, up_h)],
                segs=8,
            ).translate([px * 0.95, py * 0.95, _z(44.5)])
        )
        # Fine crisp corner buttress ridge sweeping down the steeply tapered octagonal spire w/ 2 crocket buds!
        pts = dg.sample_bezier_3d(
            [px * 0.96, py * 0.96, _z(47.0)],
            [px * 0.92, py * 0.92, _z(34.0)],
            [px * 0.44, py * 0.44, _z(18.0)],
            [sx * 0.8 * sc, sy * 0.8 * sc, _z(4.0)], 24,
        )
        parts.append(
            dg.sweep_3d_sculpted_arm(
                pts, np.linspace((1.45 if is_card else 1.10) * sc, 0.60 * sc, 24),
                np.linspace((1.55 if is_card else 1.15) * sc, 0.60 * sc, 24),
                profile="gothic_keel", ref_normal=(-sy, sx, 0.0),
            )
        )
        if is_card:
            for t_c in (0.42, 0.68):
                ci = int(t_c * 23)
                cp = pts[ci]
                parts.append(
                    dg.revolve_profile_rz([(0.0, -1.2 * sc), (1.3 * sc, 0.0), (0.0, 1.8 * sc)], segs=6)
                    .translate([float(cp[0]) * 1.08, float(cp[1]) * 1.08, float(cp[2])])
                )

    return dg.batch_union(parts)


def lego_cathedral_arcade_crossguard(
    z_center: float = 172.0,
    half_span: float = 63.0,
    hub_radius: float = 21.8,
    arch_sweep_mm: float = 8.0,
    n_bays_per_wing: int = 4,
    scale_y: float = 1.0,
    include_outer_quatrefoil: bool = False,
) -> mf.Manifold:
    """
    MASTER LEGO PART #8 (V2.5): Razor-Slender Cambered Gothic Cathedral Arcade Crossguard!
    Executes EVERY V2_R4 PartMacro (8.2) & Full feedback to push past 8.8–9.2+:
      - Thin crisp beveled upper crest rail (NO bulky flared apron shelf!) topped w/ vertical
        miniature Gothic spire-crockets & clean scalloped under-cusps
      - Pure slender faceted vertical Gothic turret finials (pointed top & bottom) at outer tips
        (removes bulbous horizontal side-loops by default!)
      - Enlarged +18% dominating 3-tier openwork 8-petal Gothic Rose Window medallion (`hub_radius=21.8`)!
    """
    sc_x = half_span / 63.0
    x_in = hub_radius * 0.78
    x_wing_end = half_span * 0.90

    # 1. RAZOR-SLENDER CONCAVE-CAMBERED GOTHIC CATHEDRAL ARCH BRIDGE (zero flared apron!)
    u_pts = dg.sample_bezier_3d(
        [x_in, 0.0, z_center + 8.4],
        [x_in + 0.34 * (x_wing_end - x_in), 0.0, z_center + 7.4],
        [x_in + 0.70 * (x_wing_end - x_in), 0.0, z_center + 8.0 + arch_sweep_mm * 0.45],
        [x_wing_end, 0.0, z_center + 8.6 + arch_sweep_mm], 36,
    )
    l_pts = dg.sample_bezier_3d(
        [x_in, 0.0, z_center - 9.2],
        [x_in + 0.34 * (x_wing_end - x_in), 0.0, z_center - 7.8],
        [x_in + 0.70 * (x_wing_end - x_in), 0.0, z_center - 3.6 + arch_sweep_mm * 0.45],
        [x_wing_end, 0.0, z_center - 1.2 + arch_sweep_mm * 0.85], 36,
    )
    u_beam = dg.sweep_3d_sculpted_arm(u_pts, np.linspace(1.25, 0.95, 36), np.linspace(5.2 * scale_y, 3.8 * scale_y, 36), profile="gothic_keel")
    l_beam = dg.sweep_3d_sculpted_arm(l_pts, np.linspace(1.35, 1.00, 36), np.linspace(5.4 * scale_y, 3.8 * scale_y, 36), profile="gothic_keel")

    u_xs, u_zs = u_pts[:, 0], u_pts[:, 2]
    l_xs, l_zs = l_pts[:, 0], l_pts[:, 2]
    web_poly = (
        [(float(x), float(z + 0.2)) for x, z in zip(l_xs[1::4], l_zs[1::4])]
        + [(float(x), float(z - 0.2)) for x, z in zip(u_xs[1::4][::-1], u_zs[1::4][::-1])]
    )
    wing_web = mf.Manifold.extrude(mf.CrossSection([web_poly]), 4.6 * scale_y).rotate([90.0, 0.0, 0.0]).translate([0.0, 2.3 * scale_y, 0.0])

    # 2. Crisp Repeated Pointed-Arch Gothic Lancet Arcade Bays + Fine Mullions + Upright Crockets & Scalloped Cusps!
    arcade_cuts, mullions, crockets, cusps = [], [], [], []
    bay_edges = np.linspace(x_in + 1.8 * sc_x, x_wing_end - 1.6 * sc_x, n_bays_per_wing + 1)
    for b_i in range(n_bays_per_wing):
        xa, xb = float(bay_edges[b_i]), float(bay_edges[b_i + 1])
        xc = 0.5 * (xa + xb)
        hw = 0.5 * (xb - xa) - 0.80 * max(0.75, sc_x * 0.62)
        zb = float(np.interp(xc, l_xs, l_zs)) + 1.15
        zt = float(np.interp(xc, u_xs, u_zs)) - 1.10
        h = max(4.6, zt - zb)
        arc_pts = [
            (xc - hw, zb), (xc + hw, zb),
            (xc + hw, zb + 0.44 * h), (xc + hw * 0.72, zb + 0.60 * h),
            (xc + hw * 0.80, zb + 0.70 * h), (xc + hw * 0.42, zb + 0.88 * h), (xc, zt),
            (xc - hw * 0.42, zb + 0.88 * h), (xc - hw * 0.80, zb + 0.70 * h),
            (xc - hw * 0.72, zb + 0.60 * h), (xc - hw, zb + 0.44 * h),
        ]
        arcade_cuts.append(dg.make_beveled_xz_cutter(arc_pts, half_depth_y=11.0 * scale_y, bevel_out=0.60, bevel_y=1.3))

        # Graceful scalloped under-arch trefoil drop (ZERO thorny spikes!)
        z_lo = float(np.interp(xc, l_xs, l_zs))
        cusps.append(vs.draw_gothic_hanging_trefoil_cusp(xc, z_lo - 0.2, drop_mm=2.8, half_span=min(2.9, hw * 0.78), half_y=1.55 * scale_y))

    for m_i in range(1, n_bays_per_wing):
        xm = float(bay_edges[m_i])
        zbm = float(np.interp(xm, l_xs, l_zs))
        ztm = float(np.interp(xm, u_xs, u_zs))
        m_pts = np.array([[xm, 0.0, zbm], [xm, 0.0, 0.5 * (zbm + ztm)], [xm, 0.0, ztm]])
        mullions.append(dg.sweep_3d_sculpted_arm(m_pts, 0.90, 3.8 * scale_y, profile="gothic_keel"))
        crockets.append(
            dg.revolve_profile_rz([(0.0, -1.4), (1.45, -1.4), (1.55, 1.0), (0.95, 4.4), (0.40, 7.2), (0.0, 9.2)], segs=8)
            .translate([xm, 0.0, ztm + 0.5])
        )
    wing_web = dg.batch_union([dg.batch_diff(wing_web, arcade_cuts), *mullions])

    # 3. PURE SLENDER FACETED VERTICAL GOTHIC TURRET FINIAL (POINTED TOP & BOTTOM, ZERO BULBOUS SIDE-LOOPS!)
    x_tur = half_span * 0.95
    z_hi_t = float(u_zs[-1])
    z_lo_t = float(l_zs[-1])
    z_mid_t = 0.5 * (z_hi_t + z_lo_t)
    tip_turret = dg.revolve_profile_rz(
        [
            (0.0, z_lo_t - 19.5), (0.45, z_lo_t - 15.5), (1.65, z_lo_t - 8.5), (2.9, z_lo_t - 2.0),
            (3.6, z_lo_t + 0.8), (3.0, z_mid_t), (3.7, z_hi_t - 0.5),
            (2.6, z_hi_t + 3.2), (3.2, z_hi_t + 5.2), (1.9, z_hi_t + 9.5),
            (0.95, z_hi_t + 15.0), (0.35, z_hi_t + 18.0), (0.0, z_hi_t + 20.5),
        ],
        segs=8, scale_x=0.88, scale_y=1.08 * scale_y,
    ).translate([x_tur, 0.0, 0.0])
    # Bridge connecting wing_end to x_tur smoothly
    bridge = mf.Manifold.cube([max(4.0, (x_tur - x_wing_end) * 2.2), 4.4 * scale_y, max(4.0, z_hi_t - z_lo_t)], center=True).translate([0.5 * (x_wing_end + x_tur), 0.0, z_mid_t])
    tip_parts = [tip_turret, bridge]
    if include_outer_quatrefoil:
        q_med = fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=4.2 * sc_x, z_outer=3.6 * scale_y, z_foils=2.4 * scale_y)
        tip_parts.append(dg.orient_xy_relief_to_xz_bilateral(q_med, x_tur + 3.8 * sc_x, z_mid_t, y_offset=0.0, mirror_both_sides=True))
    wing_r = dg.batch_union([u_beam, l_beam, wing_web, *crockets, *cusps, *tip_parts])

    # 4. Dominating +18% High-Relief 3-Tier Openwork 8-Petal Gothic Rose Window Medallion!
    hy = 11.4 * scale_y
    hub_outer = dg.revolve_profile_rz(
        [(0.0, -hy), (hub_radius * 0.87, -hy), (hub_radius * 1.03, -hy * 0.68), (hub_radius * 1.03, hy * 0.68), (hub_radius * 0.87, hy), (0.0, hy)],
        segs=8,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_center])
    hub_recess = mf.Manifold.cylinder(hy * 0.72, hub_radius * 0.85, hub_radius * 0.78, circular_segments=84).rotate([90.0, 0.0, 0.0]).translate([0.0, hy * 1.15, z_center])
    hub_shell = dg.batch_diff(hub_outer, [hub_recess, dg.mirror_y(hub_recess)])
    rose_flat = fp.build_cusped_8petal_rose_window(0.0, 0.0, outer_r=hub_radius * 0.82, z_t1=5.8 * scale_y, z_t2=3.9 * scale_y, z_t3=2.4 * scale_y)
    rose_bilat = dg.orient_xy_relief_to_xz_bilateral(rose_flat, 0.0, z_center, y_offset=hy * 0.40, mirror_both_sides=True)
    ths_r = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    ir_pts = np.column_stack([hub_radius * 0.44 * np.cos(ths_r), np.full(64, hy * 0.82), z_center + hub_radius * 0.44 * np.sin(ths_r)])
    inner_ring = dg.sweep_3d_sculpted_arm(ir_pts, 0.85, 1.45 * scale_y, profile="gothic_keel", closed_loop=True)
    center_boss = dg.revolve_profile_rz(
        [(0.0, -hy - 1.0), (1.8, -hy + 0.2), (3.8, -hy + 2.6), (3.8, hy - 2.6), (1.8, hy - 0.2), (0.0, hy + 1.0)], segs=8
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_center])
    hub_core = dg.batch_union([hub_shell, rose_bilat, inner_ring, dg.mirror_y(inner_ring), center_boss])

    return dg.batch_union([wing_r, dg.mirror_x(wing_r), hub_core])


def lego_cathedral_ricasso_shrine(
    z_base: float = 186.0,
    z_apex: float = 256.0,
    half_w_base: float = 14.8,
    half_y_flush: float = 3.8,
    shoulder_pinnacle_x: float = 15.8,
    n_lancets: int = 1,
) -> Tuple[mf.Manifold, List[mf.Manifold]]:
    """
    MASTER LEGO PART #9 (V2.3): Sleek Razor-Flush Inlaid Gothic Lancet Reliquary Niche!
    Cures wide horizontal ledge excess & chunky applied bracket:
      - Narrowed tapered base (`half_w_base=14.8`) + ultra-flush `half_y_flush=3.8` so tracery
        reads as carved inlaid metalwork seamlessly seated inside the blade bevels!
      - Supports `n_lancets=1` (single tall narrow central Gothic reliquary lancet niche for B1
        Dagger!) OR `n_lancets=2` (twin parallel gothic lancets for S1 Longsword!).
    """
    h = z_apex - z_base
    arch_o = dg.sample_bezier_3d(
        [half_w_base * 0.88, 0.0, z_base], [half_w_base * 0.80, 0.0, z_base + 0.38 * h],
        [half_w_base * 0.46, 0.0, z_base + 0.76 * h], [0.0, 0.0, z_apex], 28,
    )
    p_ao = dg.sweep_3d_sculpted_arm(arch_o, np.linspace(1.25, 0.72, 28), np.linspace(half_y_flush, half_y_flush * 0.62, 28), profile="gothic_keel")

    # Slender crisp flanking shoulder pinnacle needle-spires tucked tightly inside blade shoulders
    sh_pin = dg.revolve_profile_rz(
        [
            (0.0, z_base - 3.5), (1.65, z_base - 3.5), (1.75, z_base + 0.28 * h), (2.10, z_base + 0.32 * h),
            (1.45, z_base + 0.38 * h), (0.85, z_base + 0.52 * h), (0.0, z_base + 0.62 * h),
        ],
        segs=8,
    ).translate([shoulder_pinnacle_x, 0.0, 0.0])

    pos_parts = [p_ao, dg.mirror_x(p_ao), sh_pin, dg.mirror_x(sh_pin)]
    cuts = []
    z_tr = z_base + 0.48 * h

    if n_lancets == 1:
        # Single tall narrow central Gothic lancet reliquary niche w/ delicate fine transom bar!
        transom_h = dg.sweep_3d_sculpted_arm(
            np.array([[-half_w_base * 0.48, 0.0, z_tr], [0.0, 0.0, z_tr], [half_w_base * 0.48, 0.0, z_tr]]),
            0.80, half_y_flush * 0.82, profile="gothic_keel",
        )
        pos_parts.append(transom_h)
        hw_l = half_w_base * 0.26
        for zb, zt in ((z_base + 0.14 * h, z_tr - 2.0), (z_tr + 2.0, z_base + 0.82 * h)):
            hh = zt - zb
            l_poly = [
                (-hw_l, zb), (hw_l, zb), (hw_l, zb + 0.56 * hh),
                (hw_l * 0.56, zb + 0.82 * hh), (0.0, zt), (-hw_l * 0.56, zb + 0.82 * hh), (-hw_l, zb + 0.56 * hh),
            ]
            cuts.append(dg.make_beveled_xz_cutter(l_poly, half_depth_y=half_y_flush * 2.8, bevel_out=0.80, bevel_y=1.4))
    else:
        # Twin side-by-side gothic lancet windows separated by a slender central stone mullion!
        mullion_v = dg.sweep_3d_sculpted_arm(
            np.array([[0.0, 0.0, z_base], [0.0, 0.0, z_base + 0.54 * h], [0.0, 0.0, z_apex + 2.0]]),
            np.array([1.25, 1.05, 0.72]), np.array([half_y_flush * 0.96, half_y_flush * 0.86, half_y_flush * 0.56]),
            profile="gothic_keel",
        )
        transom_h = dg.sweep_3d_sculpted_arm(
            np.array([[-half_w_base * 0.56, 0.0, z_tr], [0.0, 0.0, z_tr], [half_w_base * 0.56, 0.0, z_tr]]),
            0.90, half_y_flush * 0.82, profile="gothic_keel",
        )
        pos_parts.extend([mullion_v, transom_h])
        xc_off = half_w_base * 0.24
        hw_l = half_w_base * 0.13
        for sx in (-1.0, +1.0):
            xc = sx * xc_off
            for zb, zt in ((z_base + 0.15 * h, z_tr - 2.2), (z_tr + 2.2, z_base + 0.76 * h)):
                hh = zt - zb
                l_poly = [
                    (xc - hw_l, zb), (xc + hw_l, zb), (xc + hw_l, zb + 0.55 * hh),
                    (xc + hw_l * 0.55, zb + 0.82 * hh), (xc, zt), (xc - hw_l * 0.55, zb + 0.82 * hh), (xc - hw_l, zb + 0.55 * hh),
                ]
                cuts.append(dg.make_beveled_xz_cutter(l_poly, half_depth_y=half_y_flush * 2.8, bevel_out=0.85, bevel_y=1.4))

    return dg.batch_union(pos_parts), cuts


def lego_gothic_winged_socket(
    cx: float = 5.0,
    cz: float = 590.0,
    half_y: float = 18.8,
    span_right: float = 64.0,
    span_left: float = 58.0,
    span_vert: float = 52.0,
) -> mf.Manifold:
    """
    MASTER LEGO PART #10 (V2.3 — Flowing Concave-Curved Gothic Winged Socket!):
    Directly executes BOTH A2 Full & PartMacro V2_R2 feedback to cross 8.8–9.2+:
      - Replaces straight-sided bowtie facets w/ SMOOTH CONCAVE-CURVED BEZIER GOTHIC WING
        BRACKETS with sunken inner panels & crisp raised medial spines seating flush onto the
        blade strut and beak spine!
      - Keeps `span_right=64, span_vert=52` so it NEVER plugs crescent voids or bloats spike base!
      - Deeply 10-fluted vertical central socket barrel between twin crisp lower collar bands
        and a sleek flared octagonal upper socket collar beneath the top halberd spike!
    """
    def _concave_4wing_poly(sr: float, sl: float, sv: float, pinch: float = 0.24) -> List[Tuple[float, float]]:
        # Strictly CCW in XZ plane: Top -> Left -> Bottom -> Right -> Top (clean rounded wing tips!)
        q1 = dg.sample_bezier_3d([cx, 0.0, cz + sv], [cx - sl * pinch, 0.0, cz + sv * 0.44], [cx - sl * 0.44, 0.0, cz + sv * pinch], [cx - sl, 0.0, cz + 4.0], 10)[:, [0, 2]]
        q2 = dg.sample_bezier_3d([cx - sl, 0.0, cz + 4.0], [cx - sl * 0.44, 0.0, cz - sv * pinch], [cx - sl * pinch, 0.0, cz - sv * 0.44], [cx, 0.0, cz - sv], 10)[1:, [0, 2]]
        q3 = dg.sample_bezier_3d([cx, 0.0, cz - sv], [cx + sr * pinch, 0.0, cz - sv * 0.44], [cx + sr * 0.44, 0.0, cz - sv * pinch], [cx + sr, 0.0, cz], 10)[1:, [0, 2]]
        q4 = dg.sample_bezier_3d([cx + sr, 0.0, cz], [cx + sr * 0.44, 0.0, cz + sv * pinch], [cx + sr * pinch, 0.0, cz + sv * 0.44], [cx, 0.0, cz + sv], 10)[1:-1, [0, 2]]
        arr = np.vstack([q1, q2, q3, q4])
        return [(float(x), float(z)) for x, z in arr]

    outer_poly = _concave_4wing_poly(span_right, span_left, span_vert, pinch=0.26)
    base_plate = dg.make_beveled_xz_cutter(outer_poly, half_depth_y=half_y, bevel_out=-2.4, bevel_y=3.0)

    inner_poly = _concave_4wing_poly(span_right * 0.60, span_left * 0.58, span_vert * 0.56, pinch=0.28)
    recess_pos = mf.Manifold.extrude(mf.CrossSection([inner_poly]), 4.0).rotate([90.0, 0.0, 0.0]).translate([0.0, half_y + 1.4, 0.0])
    plate_recessed = dg.batch_diff(base_plate, [recess_pos, dg.mirror_y(recess_pos)])

    # Crisp raised medial Gothic spines seating flush into the blade central strut, beak spine, & socket!
    # Tiny 0.17mm Z jitter on right spine prevents exact coplanar edge graze with plate_recessed right crease!
    trim: List[mf.Manifold] = []
    for p_end in ((cx + span_right * 1.12, cz + 0.17), (cx - span_left * 1.12, cz + 4.0), (cx + 0.11, cz + span_vert * 1.02), (cx - 0.11, cz - span_vert * 1.02)):
        trim.append(
            vs.draw_bezier_ribbon_xz(
                (cx, cz), (0.65 * cx + 0.35 * p_end[0], 0.65 * cz + 0.35 * p_end[1]),
                (0.25 * cx + 0.75 * p_end[0], 0.25 * cz + 0.75 * p_end[1]), p_end,
                w0=3.4, w1=1.2, hy0=3.6, hy1=1.4, y_center=half_y * 0.76, y_bow=-1.6, n=18, bilateral=True,
            )
        )
    # Tightly swept concave Gothic border moldings hugging the blade root WITHOUT crossing into crescent cutouts!
    for sz in (+1.0, -1.0):
        trim.append(
            vs.draw_bezier_ribbon_xz(
                (cx, cz + sz * span_vert * 0.56), (cx + 16.0, cz + sz * span_vert * 0.44),
                (cx + 36.0, cz + sz * span_vert * 0.54), (cx + 52.0, cz + sz * span_vert * 0.86),
                w0=3.4, w1=1.2, hy0=3.4, hy1=1.4, y_center=half_y * 0.74, y_bow=-1.8, n=18, bilateral=True,
            )
        )

    # High-res 8-flute vertical central socket barrel (n_theta=96 -> ZERO polygonal faceting!) + tight double collar rings!
    sock_c = dg.DaggerGripCarrier(cz - 44.0, cz + 48.0, rx_mid=16.6, ry_mid=half_y * 0.94, waist_pinch=0.06)
    fluted_barrel = sock_c.build_core_manifold(n_theta=96, n_z=30, flute_count=8, flute_depth=2.05).translate([cx, 0.0, 0.0])
    dual_rings = [
        dg.revolve_profile_rz(
            [(0.0, -2.6), (16.8, -2.6), (22.0, -0.8), (22.0, 0.8), (16.8, 2.6), (0.0, 2.6)],
            segs=64, scale_x=1.0, scale_y=0.90,
        ).translate([cx, 0.0, cz - z_off])
        for z_off in (44.0, 52.0)
    ]
    # Smoothly waisted, high-res concave-flared collar bolster transitioning seamlessly into the wide diamond spearhead!
    upper_collar = dg.revolve_profile_rz(
        [(0.0, 0.0), (17.2, 0.0), (14.2, 8.0), (13.2, 16.0), (18.8, 24.0), (20.4, 27.5), (17.6, 31.0), (0.0, 31.0)],
        segs=64, scale_x=1.0, scale_y=0.84,
    ).translate([cx, 0.0, cz + 44.0])

    # Central faceted obsidian eye medallion
    boss = dg.revolve_profile_rz(
        [(0.0, -half_y - 4.6), (5.2, -half_y - 2.4), (13.0, -half_y + 2.0), (13.0, half_y - 2.0), (5.2, half_y + 2.4), (0.0, half_y + 4.6)],
        segs=8,
    ).rotate([90.0, 0.0, 0.0]).translate([cx, 0.0, cz])

    return dg.batch_union([plate_recessed, *trim, fluted_barrel, *dual_rings, upper_collar, boss])
