"""
Dwarven & Norse Master LEGO Parts (`dwarven_norse.py`)
======================================================
Collector-grade reusable Dwarven/Norse programmatic CAD building blocks powered by
high-resolution watertight surface displacement (`relief_engine`)!
Snap cleanly onto Battle Axes (`A1`), Greatswords (`S2`), Warhammers, Daggers, and Staffs!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import dagger_geometry as dg

from . import relief_engine as re_eng


def lego_dwarven_knotwork_socket(
    z0: float = 582.0,
    z1: float = 682.0,
    rx: float = 28.8,
    ry: float = 26.8,
    relief_depth_mm: float = 3.2,
    cols: int = 6,
    rows: int = 2,
    include_top_crown: bool = True,
    include_lower_langet: bool = True,
) -> mf.Manifold:
    """
    MASTER LEGO PART #1 (V2.2): High-Res Displaced Interlocking Dwarven Step-Knotwork Socket
    + Framed Knotwork Lower Langet Collar Sleeve + Chamfered Wide Low-Profile Top Cap!
    """
    hm = re_eng.gen_dwarven_interlace_heightmap(w=896, h=512, cols=cols, rows=rows, border_frac=0.11)
    car = dg.DaggerGripCarrier(z0 + 4.0, z1 - 4.0, rx_mid=rx, ry_mid=ry, waist_pinch=0.0)
    sleeve = re_eng.build_displaced_cylindrical_sleeve(
        car, hm, max_depth_mm=relief_depth_mm, base_offset_mm=-0.40, n_theta=260, n_z=128, z_margin_mm=0.5
    )

    # Stepped chamfered bronze collar frames top & bottom
    sy_r = ry / max(1e-4, rx)
    bot_col = dg.revolve_profile_rz(
        [(0.0, z0 - 6.0), (rx * 0.90, z0 - 6.0), (rx * 1.14, z0 - 1.0), (rx * 1.14, z0 + 5.5), (rx * 1.02, z0 + 9.0), (0.0, z0 + 9.0)],
        segs=8, scale_x=1.0, scale_y=sy_r,
    )
    # Lower, wider chamfered Dwarven octagonal top cap (cures tall pointy cap defect!)
    top_prof = [(0.0, z1 - 9.0), (rx * 1.02, z1 - 9.0), (rx * 1.16, z1 - 5.0), (rx * 1.16, z1 + 1.0)]
    if include_top_crown:
        top_prof.extend([(rx * 1.02, z1 + 5.5), (rx * 0.72, z1 + 7.5), (0.0, z1 + 8.0)])
    else:
        top_prof.append((0.0, z1 + 3.0))
    top_col = dg.revolve_profile_rz(top_prof, segs=8, scale_x=1.0, scale_y=sy_r)

    parts = [sleeve, bot_col, top_col]

    # Matching framed Dwarven knotwork langet collar sleeve extending cleanly below the socket collar!
    if include_lower_langet:
        zl0, zl1 = z0 - 34.0, z0 - 4.0
        hm_l = re_eng.gen_dwarven_interlace_heightmap(w=640, h=256, cols=6, rows=1, border_frac=0.18)
        car_l = dg.DaggerGripCarrier(zl0, zl1, rx_mid=rx * 0.84, ry_mid=ry * 0.84, waist_pinch=0.0)
        langet_sleeve = re_eng.build_displaced_cylindrical_sleeve(
            car_l, hm_l, max_depth_mm=2.1, base_offset_mm=-0.25, n_theta=200, n_z=64, z_margin_mm=0.4
        )
        langet_ring = dg.revolve_profile_rz(
            [(0.0, zl0 - 4.0), (rx * 0.80, zl0 - 4.0), (rx * 0.96, zl0), (rx * 0.96, zl0 + 5.0), (rx * 0.84, zl0 + 8.0), (0.0, zl0 + 8.0)],
            segs=8, scale_x=1.0, scale_y=sy_r,
        )
        parts.extend([langet_sleeve, langet_ring])

    return dg.batch_union(parts)


def lego_dwarven_leather_grip_bay(
    z0: float,
    z1: float,
    rx: float = 22.0,
    ry: float = 19.4,
    n_wraps: int = 4,
    relief_depth_mm: float = 2.0,
    end_collars: bool = True,
) -> mf.Manifold:
    """
    MASTER LEGO PART #2: High-Res Displaced Overlapping Crisscross Stitched Leather Grip Bay!
    Real over-under diagonal leather wraps with saddle-stitching grooves & pebbled micro-grain!
    """
    hm = re_eng.gen_crisscross_leather_heightmap(w=640, h=480, n_wraps=n_wraps, include_stitches=True)
    car = dg.DaggerGripCarrier(z0, z1, rx_mid=rx, ry_mid=ry, waist_pinch=0.0)
    grip = re_eng.build_displaced_cylindrical_sleeve(
        car, hm, max_depth_mm=relief_depth_mm, base_offset_mm=-0.30, n_theta=200, n_z=104, z_margin_mm=1.0
    )
    if not end_collars:
        return grip
    parts = [grip]
    for zc in (z0 + 4.0, z1 - 4.0):
        parts.append(
            dg.revolve_profile_rz(
                [(0.0, -7.0), (rx * 0.96, -7.0), (rx * 1.18, -3.5), (rx * 1.10, 0.0), (rx * 1.18, 3.5), (rx * 0.96, 7.0), (0.0, 7.0)],
                segs=16, scale_x=1.0, scale_y=ry / max(1e-4, rx),
            ).translate([0.0, 0.0, zc])
        )
    return dg.batch_union(parts)


def lego_dwarven_war_poll(
    x_socket: float = -16.0,
    x_block_end: float = -102.0,
    x_spike_tip: float = -158.0,
    z_center: float = 631.0,
    half_z: float = 40.0,
    half_y: float = 28.5,
) -> mf.Manifold:
    """
    MASTER LEGO PART #3 (V2.3): Solid Multi-Tiered Architectural Dwarven War-Hammer Poll!
    Cures ALL V2_R2 Poll defects:
      - Fixes Y-axis rotation scaling bug (keeps exact Y <= 29mm half-depth instead of 46mm!)
      - Eliminates hollow C-pocket -> solid stepped chamfered hammer anvil block w/ crisp
        vertical notched shoulder bevels, recessed neck collar, & proud faceted diamond bosses!
      - Heavy stepped polygonal anvil collar boss seating a stout, crisply 4-faceted pyramidal
        rear war-spike matching exact target silhouette!
    """
    def _stepped_block(x0: float, x1: float, hz: float, hy: float, ch: float = 6.0) -> mf.Manifold:
        poly = [
            (x0 + ch, z_center - hz), (x1 - ch, z_center - hz),
            (x1, z_center - hz + ch), (x1, z_center + hz - ch),
            (x1 - ch, z_center + hz), (x0 + ch, z_center + hz),
            (x0, z_center + hz - ch), (x0, z_center - hz + ch),
        ]
        return dg.make_beveled_xz_cutter(poly, half_depth_y=hy, bevel_out=-ch * 0.72, bevel_y=ch * 0.80)

    # 1. Recessed stepped forged poll neck w/ crisp corner chamfers & stepped bronze collar ring
    neck = _stepped_block(x_block_end + 36.0, x_socket, half_z * 0.74, half_y * 0.82, ch=5.0)
    neck_collar = _stepped_block(x_block_end + 42.0, x_block_end + 56.0, half_z * 0.88, half_y * 0.94, ch=4.5)

    # 2. Solid Heavy Multi-Tiered Stepped Chamfered Dwarven Anvil Hammer Block (ZERO hollow C-pocket!)
    blk_tier1 = _stepped_block(x_block_end + 6.0, x_block_end + 44.0, half_z * 0.96, half_y * 0.96, ch=6.8)
    blk_tier2 = _stepped_block(x_block_end - 2.0, x_block_end + 28.0, half_z * 1.03, half_y * 1.02, ch=7.2)
    # Vertical notched shoulder bevels & proud beveled geometric Dwarven diamond plaque on BOTH ±Y faces!
    plaque_poly = [
        (x_block_end + 22.0, z_center - half_z * 0.62),
        (x_block_end + 35.0, z_center),
        (x_block_end + 22.0, z_center + half_z * 0.62),
        (x_block_end + 9.0, z_center),
    ]
    plaque = dg.make_beveled_xz_cutter(plaque_poly, half_depth_y=half_y + 2.8, bevel_out=-3.2, bevel_y=3.0)

    # 3. Heavy Stepped Polygonal Anvil Collar Boss (EXACT Y-vs-Z aspect after -90 deg Y-rotation!)
    # After rotate([0, -90, 0]): local X -> global +Z, local Y -> global Y, local Z -> global -X!
    sy_aspect = half_y / max(1e-4, half_z)  # ~0.71 -> keeps Y strictly ~29mm half-depth!
    anvil_boss = dg.revolve_profile_rz(
        [
            (0.0, -8.0), (half_z * 0.94, -8.0), (half_z * 1.04, 0.0),
            (half_z * 0.96, 7.5), (half_z * 0.80, 13.0), (0.0, 13.0),
        ],
        segs=8, scale_x=0.98, scale_y=sy_aspect * 1.02,
    ).rotate([0.0, 0.0, 22.5]).rotate([0.0, -90.0, 0.0]).translate([x_block_end + 2.0, 0.0, z_center])

    # Stout, crisply 4-faceted pyramidal Dwarven war-spike reaching exact `x_spike_tip`!
    spike_len = max(32.0, abs(x_spike_tip - (x_block_end - 6.0)))
    spike = dg.revolve_profile_rz(
        [
            (0.0, -6.0), (half_z * 0.96, -6.0), (half_z * 0.88, spike_len * 0.16),
            (half_z * 0.50, spike_len * 0.56), (half_z * 0.16, spike_len * 0.85), (0.0, spike_len),
        ],
        segs=4, scale_x=0.94, scale_y=sy_aspect * 1.06,
    ).rotate([0.0, 0.0, 45.0]).rotate([0.0, -90.0, 0.0]).translate([x_block_end - 4.0, 0.0, z_center])

    # Chamfered reinforcing horizontal bronze straps clamping neck to anvil block (flush inside block, zero slotted gap!)
    straps = [
        mf.Manifold.cube([abs(x_block_end - x_socket) * 0.72, half_y * 1.72, 6.2], center=True).translate([0.5 * (x_socket + x_block_end + 8.0), 0.0, z_center + s * half_z * 0.56])
        for s in (-1.0, +1.0)
    ]
    return dg.batch_union([neck, neck_collar, blk_tier1, blk_tier2, plaque, anvil_boss, spike, *straps])


def lego_dwarven_diamond_cheek(
    cheek_poly_xz: Sequence[Tuple[float, float]],
    diamond_center_xz: Tuple[float, float],
    diamond_half_w: float = 23.0,
    diamond_half_h: float = 22.5,
    base_half_y: float = 19.6,
    inner_ratio: float = 0.66,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    MASTER LEGO PART #4 (V2.4): Smooth-Tapered Forged Dwarven Cheek Plate (clean deep
    recessed knotwork inlay + gradual forged cheek-to-blade bevel taper!) + PURE
    DOUBLE-RIMMED BEVELED DIAMOND APERTURE (`inner_ratio=0.66` -> razor-clean wide through-cutout!).
    Returns `(positive_cheek_and_frame, diamond_through_cutter)`.
    """
    hm_cheek = re_eng.gen_dwarven_cheek_panel_heightmap(w=640, h=640)
    cheek_plate = re_eng.build_displaced_relief_plate(
        cheek_poly_xz, hm_cheek, base_half_y=base_half_y, relief_depth_mm=2.5,
        edge_bevel_mm=9.5, edge_bevel_y=8.0, grid_nx=128, grid_nz=128, bilateral=True,
    )

    xc, zc = diamond_center_xz
    d_tier1 = [(xc, zc - diamond_half_h * 1.06), (xc + diamond_half_w * 1.06, zc), (xc, zc + diamond_half_h * 1.06), (xc - diamond_half_w * 1.06, zc)]
    d_tier2 = [(xc, zc - diamond_half_h * 0.88), (xc + diamond_half_w * 0.88, zc), (xc, zc + diamond_half_h * 0.88), (xc - diamond_half_w * 0.88, zc)]
    d_inner = [(xc, zc - diamond_half_h * inner_ratio), (xc + diamond_half_w * inner_ratio, zc), (xc, zc + diamond_half_h * inner_ratio), (xc - diamond_half_w * inner_ratio, zc)]

    f1 = dg.make_beveled_xz_cutter(d_tier1, half_depth_y=15.0, bevel_out=-3.0, bevel_y=3.4)
    f2 = dg.make_beveled_xz_cutter(d_tier2, half_depth_y=17.4, bevel_out=-2.0, bevel_y=2.6)
    d_cut = dg.make_beveled_xz_cutter(d_inner, half_depth_y=40.0, bevel_out=3.6, bevel_y=4.8)

    return dg.batch_union([cheek_plate, f1, f2]), d_cut


def lego_dwarven_octagonal_pommel(
    z_tip: float = 0.0,
    z_top: float = 118.0,
    max_r: float = 34.8,
    neck_r: float = 22.8,
    scale_y: float = 0.92,
) -> mf.Manifold:
    """
    MASTER LEGO PART #5: Solid Faceted Architectural Octagonal Dwarven Pommel Block
    with stepped shoulder collar, recessed octagonal side facets, and razor pyramid tip!
    (Works at any scale: full 118mm Battle Axe pommel OR scaled 52mm Dwarven Greatsword pommel!)
    """
    h = z_top - z_tip
    core = dg.revolve_profile_rz(
        [
            (0.0, z_tip),
            (max_r * 0.04, z_tip + h * 0.03),
            (max_r * 0.40, z_tip + h * 0.20),
            (max_r * 0.72, z_tip + h * 0.36),
            (max_r * 1.00, z_tip + h * 0.54),
            (max_r * 1.00, z_tip + h * 0.65),
            (max_r * 0.84, z_tip + h * 0.73),
            (max_r * 0.91, z_tip + h * 0.78),
            (max_r * 0.76, z_tip + h * 0.86),
            (neck_r, z_tip + h * 0.94),
            (neck_r, z_top + 4.0),
            (0.0, z_top + 4.0),
        ],
        segs=8, scale_x=1.0, scale_y=scale_y,
    )
    # Add crisp subtle carved geometric Dwarven belt band right at the wide octagonal belly!
    hm_belt = re_eng.gen_dwarven_interlace_heightmap(w=512, h=192, cols=8, rows=1, border_frac=0.16)
    z_b0 = z_tip + h * 0.54
    z_b1 = z_tip + h * 0.65
    bc = dg.DaggerGripCarrier(z_b0, z_b1, rx_mid=max_r * 0.93, ry_mid=max_r * 0.93 * scale_y, waist_pinch=0.0)
    belt = re_eng.build_displaced_cylindrical_sleeve(bc, hm_belt, max_depth_mm=1.8, base_offset_mm=-0.2, n_theta=160, n_z=48, z_margin_mm=0.4)
    return dg.batch_union([core, belt])


def lego_dwarven_crossguard(
    z_center: float = 342.0,
    half_span: float = 160.0,
    half_h_center: float = 32.0,
    half_y: float = 21.0,
    knot_relief_mm: float = 2.0,
    trim_endcap_h: float = 1.0,
) -> mf.Manifold:
    """
    MASTER LEGO PART #6 (V2.7 — Museum Collector Dwarven Crossguard!):
      - Heavy stepped rectilinear architectural Dwarven crossguard arms ending in BOLD STEPPED
        BLOCK END-CAPS (fills exact outer rectangular corners, zero pointy triangles!)
      - Deeply recessed box panels on BOTH ±Y faces inlaid with RAZOR-CRISP ANALYTICAL 3D
        INTERWOVEN DWARVEN BRAID KNOTWORK (`cnc_hex` over-under ribbons — ZERO noisy speckle!)
      - TWO BOLD FLANKING OCTAGONAL DWARVEN BOSSES (`x = ±0.46*half_span`) + multi-tier proud
        central octagonal architectural medallion!
    """
    # 1. Stepped horizontal Dwarven beam body (`x = -0.82*span .. +0.82*span`, crisp beveled edges!)
    arm_poly = [
        (-half_span * 0.84, z_center - half_h_center * 0.70),
        (-half_span * 0.25, z_center - half_h_center * 0.88),
        (0.0, z_center - half_h_center * 1.00),
        (half_span * 0.25, z_center - half_h_center * 0.88),
        (half_span * 0.84, z_center - half_h_center * 0.70),
        (half_span * 0.84, z_center + half_h_center * 0.74),
        (half_span * 0.25, z_center + half_h_center * 0.94),
        (0.0, z_center + half_h_center * 1.06),
        (-half_span * 0.25, z_center + half_h_center * 0.94),
        (-half_span * 0.84, z_center + half_h_center * 0.74),
    ]
    body_raw = dg.make_beveled_xz_cutter(arm_poly, half_depth_y=half_y, bevel_out=-3.6, bevel_y=4.0)

    # Carve deeply recessed architectural knotwork boxes on BOTH ±Y faces of BOTH wings!
    recess_cuts = []
    knot_parts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        xa, xb = sx * half_span * 0.21, sx * half_span * 0.75
        x0, x1 = min(xa, xb), max(xa, xb)
        box_cut = mf.Manifold.cube([x1 - x0, 6.8, half_h_center * 0.96], center=True).translate([0.5 * (x0 + x1), half_y, z_center])
        recess_cuts.extend([box_cut, dg.mirror_y(box_cut)])

        # Raised crisp analytical mitered border + deep proud 4-strand continuous interlocking Dwarven braid!
        for sy in (+1.0, -1.0):
            zm_h = half_h_center * 0.45
            bf = np.array([[x0, sy*(half_y-1.0), z_center-zm_h], [x1, sy*(half_y-1.0), z_center-zm_h], [x1, sy*(half_y-1.0), z_center+zm_h], [x0, sy*(half_y-1.0), z_center+zm_h], [x0, sy*(half_y-1.0), z_center-zm_h]])
            knot_parts.append(dg.sweep_3d_sculpted_arm(bf, 2.7, 3.2, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))
            ts_b = np.linspace(0.0, 1.0, 64)
            xs_b = x0 + 4.0 + ts_b * (x1 - x0 - 8.0)
            for s_idx, (phase_off, sgn) in enumerate(((0.0, +1.0), (0.0, -1.0), (0.5 * math.pi, +1.0), (0.5 * math.pi, -1.0))):
                zs_b = z_center + (zm_h * 0.72) * np.sin(2.0 * math.pi * 2.5 * ts_b + phase_off) * sgn
                ys_b = sy * (half_y - 0.15 + knot_relief_mm * np.cos(2.0 * math.pi * 5.0 * ts_b + 2.0 * phase_off) * sgn)
                knot_parts.append(dg.sweep_3d_sculpted_arm(np.column_stack([xs_b, ys_b, zs_b]), 2.7, 2.6, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    body = dg.batch_diff(body_raw, recess_cuts)

    # 2. CRISP MULTI-PLANE STEPPED BLOCK END-CAPS AT BOTH OUTER TIPS (preserves bold V2.6/R4 8.0/10 proportions!)
    ec_h = half_h_center * trim_endcap_h
    ec_poly_r = [
        (half_span * 0.78, z_center - ec_h * 0.92),
        (half_span * 0.98, z_center - ec_h * 0.86),
        (half_span, z_center - ec_h * 0.68),
        (half_span, z_center + ec_h * 0.72),
        (half_span * 0.98, z_center + ec_h * 0.90),
        (half_span * 0.78, z_center + ec_h * 0.96),
    ]
    end_cap_r = dg.make_beveled_xz_cutter(ec_poly_r, half_depth_y=half_y * 1.18, bevel_out=-3.8, bevel_y=4.4)
    cap_band_r = mf.Manifold.cube([10.0, half_y * 2.48, ec_h * 1.98], center=True).translate([half_span * 0.81, 0.0, z_center + 1.0])

    # 3. TWO BOLD FLANKING OCTAGONAL DWARVEN BOSSES (`x = ±0.48*half_span`) + MULTI-TIER PROUD CENTRAL MEDALLION!
    boss_flank_r = dg.revolve_profile_rz(
        [(0.0, -half_y - 6.2), (half_h_center * 0.30, -half_y - 4.8), (half_h_center * 0.68, -half_y + 1.0), (half_h_center * 0.68, half_y - 1.0), (half_h_center * 0.30, half_y + 4.8), (0.0, half_y + 6.2)],
        segs=8,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([half_span * 0.48, 0.0, z_center])
    center_block = dg.make_beveled_xz_cutter(
        [(-half_h_center * 1.02, z_center - half_h_center * 1.12), (half_h_center * 1.02, z_center - half_h_center * 1.12), (half_h_center * 1.16, z_center), (half_h_center * 1.02, z_center + half_h_center * 1.18), (-half_h_center * 1.02, z_center + half_h_center * 1.18), (-half_h_center * 1.16, z_center)],
        half_depth_y=half_y * 1.34, bevel_out=-5.2, bevel_y=5.6,
    )
    center_oct = dg.revolve_profile_rz(
        [(0.0, -half_y * 1.72), (half_h_center * 0.34, -half_y * 1.62), (half_h_center * 0.68, -half_y * 1.36), (half_h_center * 0.90, -half_y * 1.20), (half_h_center * 0.90, half_y * 1.20), (half_h_center * 0.68, half_y * 1.36), (half_h_center * 0.34, half_y * 1.62), (0.0, half_y * 1.72)],
        segs=8,
    ).rotate([90.0, 0.0, 0.0]).rotate([0.0, 22.5, 0.0]).translate([0.0, 0.0, z_center])

    return dg.batch_union([
        body, *knot_parts, end_cap_r, dg.mirror_x(end_cap_r), cap_band_r, dg.mirror_x(cap_band_r),
        boss_flank_r, dg.mirror_x(boss_flank_r), center_block, center_oct,
    ])
