"""
Universal Parametric Weapon Chassis LEGO Parts (`chassis.py`)
=============================================================
Reusable core structural generators that snap together with any ornamental
LEGO kit across Daggers, Battle Axes, Greatswords, Longswords, Halberds, and Staffs.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import dagger_geometry as dg


def lego_radial_axe_blade(
    inner_curve_xz: np.ndarray,
    outer_edge_xz: np.ndarray,
    thick_inner_arr: np.ndarray,
    thick_mid_arr: np.ndarray,
    thick_edge: float = 0.85,
    hollow_k: float = 0.28,
    add_edge_fuller_step: bool = True,
    pinch_guard: bool = True,
) -> mf.Manifold:
    """
    Universal 3D forged double-bevel / hollow-ground radial axe & halberd blade lofter.
    Produces crisp multi-tiered metallic bevel planes (socket swell -> hollow cheek ->
    raised fuller shoulder -> razor cutting edge) rather than a flat slab!
    `pinch_guard=True` smoothly scales thickness near acute horn tips where `|p1 - p0|`
    narrows, preventing bevel folding/pinching creases at sharp blade tips!
    """
    n = min(len(inner_curve_xz), len(outer_edge_xz))
    rings = []
    for i in range(n):
        p0 = inner_curve_xz[i]
        p1 = outer_edge_xz[i]
        span = float(np.linalg.norm(p1 - p0))
        tip_scale = min(1.0, max(0.18, span / 22.0)) if pinch_guard else 1.0
        t_in = max(thick_edge * 1.15, float(thick_inner_arr[i]) * tip_scale)
        t_md = max(thick_edge * 1.10, float(thick_mid_arr[i]) * tip_scale)
        pa = p0
        pb = 0.72 * p0 + 0.28 * p1
        pc = 0.42 * p0 + 0.58 * p1
        pd = 0.23 * p0 + 0.77 * p1
        pe = 0.09 * p0 + 0.91 * p1
        pf = p1

        t_b = max(thick_edge, t_md * (1.0 - hollow_k * 0.82))
        t_c = max(thick_edge * 0.95, t_md * (1.0 - hollow_k) if add_edge_fuller_step else t_md * 0.90)
        t_d = max(thick_edge * 1.10, t_md * (0.96 if add_edge_fuller_step else 0.72))  # crisp forged bevel shoulder!
        t_e = max(thick_edge * 1.25, t_md * 0.38)

        ring = np.array([
            [pa[0], +t_in, pa[1]],
            [pb[0], +t_b, pb[1]],
            [pc[0], +t_c, pc[1]],
            [pd[0], +t_d, pd[1]],
            [pe[0], +t_e, pe[1]],
            [pf[0], 0.0, pf[1]],
            [pe[0], -t_e, pe[1]],
            [pd[0], -t_d, pd[1]],
            [pc[0], -t_c, pc[1]],
            [pb[0], -t_b, pb[1]],
            [pa[0], -t_in, pa[1]],
        ], dtype=np.float64)
        rings.append(ring)
    return dg.loft_rings_manifold(rings, cap_ends=True, name="lego_radial_axe_blade")


def lego_curved_shaft_with_recessed_panels(
    z_arr: np.ndarray,
    cx_arr: np.ndarray,
    rx_arr: np.ndarray,
    ry_scale: float = 0.76,
    rail_radius: float = 2.6,
    rib_zones: Sequence[Tuple[float, float]] = (),
    rib_pitch_mm: float = 15.0,
    collar_specs: Sequence[Tuple[float, float, float]] = (),
    collar_style: str = "stepped_flanged",
) -> mf.Manifold:
    """
    Universal S-curved or straight Gothic/Fantasy haft (V2.2) with:
      - Faceted octagonal core
      - Continuous raised sculpted Gothic side-rails (`±X` edges) framing recessed dark grip bays
      - Sleek low-profile recessed grip ribs tucked STRICTLY INSIDE the side rails (zero warts!)
      - Crisp stepped dual-flanged Gothic bronze sleeve collars (`collar_style='stepped_flanged'`)
        or vertically fluted collars (`'fluted'`) at structural stations `(z, radius, height)`!
    """
    pts = np.column_stack([cx_arr, np.zeros_like(z_arr), z_arr])
    core = dg.sweep_3d_sculpted_arm(pts, rx_arr, rx_arr * ry_scale, profile="forged_octagonal")
    parts: List[mf.Manifold] = [core]

    # Raised longitudinal Gothic bronze side-rails bordering the recessed front/back grip panels!
    rail_r = np.column_stack([cx_arr + rx_arr * 0.98, np.zeros_like(z_arr), z_arr])
    rail_l = np.column_stack([cx_arr - rx_arr * 0.98, np.zeros_like(z_arr), z_arr])
    parts.append(dg.sweep_3d_sculpted_arm(rail_r, rail_radius, rail_radius * 1.85, profile="gothic_keel"))
    parts.append(dg.sweep_3d_sculpted_arm(rail_l, rail_radius, rail_radius * 1.85, profile="gothic_keel"))

    # Sleek low-profile recessed grip bands tucked STRICTLY INSIDE side rails (`rib_zones`, zero wart bloat!)
    for za, zb in rib_zones:
        n_ribs = max(2, int(round((zb - za) / max(5.0, rib_pitch_mm))))
        for zr in np.linspace(za + 0.5 * rib_pitch_mm, zb - 0.5 * rib_pitch_mm, n_ribs):
            cxv = float(np.interp(zr, z_arr, cx_arr))
            rxv = float(np.interp(zr, z_arr, rx_arr))
            parts.append(
                dg.revolve_profile_rz(
                    [(0.0, -3.0), (rxv * 0.86, -3.0), (rxv * 0.94, 0.0), (rxv * 0.86, 3.0), (0.0, 3.0)],
                    segs=8, scale_x=0.92, scale_y=ry_scale * 1.14,
                ).translate([cxv, 0.0, zr])
            )

    # Crisp architectural Gothic bronze sleeve collars (`collar_specs = [(z, r, h), ...]`)!
    for zc, rw, hh in collar_specs:
        cxc = float(np.interp(zc, z_arr, cx_arr))
        if collar_style == "fluted":
            cc = dg.DaggerGripCarrier(zc - 0.5 * hh, zc + 0.5 * hh, rx_mid=rw, ry_mid=rw * (ry_scale + 0.08), waist_pinch=0.08)
            fluted = cc.build_core_manifold(n_theta=72, n_z=22, flute_count=12, flute_depth=1.15).translate([cxc, 0.0, 0.0])
            fl_bot = dg.build_oval_ferrule_collar(zc - 0.42 * hh, 6.2, rw * 1.08, rw * (ry_scale + 0.12), style="cathedral_stepped", segs=48).translate([cxc, 0.0, 0.0])
            fl_top = dg.build_oval_ferrule_collar(zc + 0.42 * hh, 6.2, rw * 1.08, rw * (ry_scale + 0.12), style="cathedral_stepped", segs=48).translate([cxc, 0.0, 0.0])
            parts.extend([fluted, fl_bot, fl_top])
        else:
            # Clean crisp multi-stepped flanged Gothic bronze collar (zero bumpy flute blobs!)
            parts.append(
                dg.revolve_profile_rz(
                    [
                        (0.0, -hh * 0.50), (rw * 0.78, -hh * 0.50), (rw * 1.15, -hh * 0.34),
                        (rw * 0.92, -hh * 0.15), (rw * 1.06, 0.0), (rw * 0.92, hh * 0.15),
                        (rw * 1.15, hh * 0.34), (rw * 0.78, hh * 0.50), (0.0, hh * 0.50),
                    ],
                    segs=12, scale_x=1.04, scale_y=ry_scale + 0.10,
                ).translate([cxc, 0.0, zc])
            )

    return dg.batch_union(parts)


def lego_smooth_crescent_cutter(
    z_lo: float,
    z_hi: float,
    x_in: float,
    x_out: float,
    bow_out: float = 9.0,
    bow_in: float = 5.5,
    half_depth_y: float = 24.0,
    bevel_out: float = 2.8,
    bevel_y: float = 3.4,
    n_arc: int = 25,
) -> mf.Manifold:
    """Smooth 48-vertex true curved crescent/teardrop negative-space cutter (zero polygon faceting!)."""
    us = np.linspace(0.0, 1.0, n_arc)
    xo = x_in + (x_out - x_in) * (np.sin(math.pi * us) ** 0.62) + bow_out * np.sin(math.pi * us)
    zo = z_lo + (z_hi - z_lo) * us
    ur = np.linspace(1.0, 0.0, n_arc)[1:-1]
    xi = x_in + bow_in * (np.sin(math.pi * ur) ** 0.80)
    zi = z_lo + (z_hi - z_lo) * ur
    poly = [(float(x), float(z)) for x, z in zip(xo, zo)] + [(float(x), float(z)) for x, z in zip(xi, zi)]
    return dg.make_beveled_xz_cutter(poly, half_depth_y=half_depth_y, bevel_out=bevel_out, bevel_y=bevel_y)
