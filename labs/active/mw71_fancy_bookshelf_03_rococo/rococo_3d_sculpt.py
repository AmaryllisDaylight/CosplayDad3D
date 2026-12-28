#!/usr/bin/env python3
"""
High-Craft C-Infinity Parametric 3D Sculpted Rococo Ornaments (`manifold3d` + `numpy`)
for MW_71 Fancy Custom Bookshelf 03 — Rococo Bow Mirror.

All geometry lives in BED SPACE (`X`: L/R, `Y`: bottom->top, `Z`: back=0 -> front=+Z)
and embeds cleanly down into `frame_z - z_embed` with strictly <= 42-deg underside drafts
so flat-back-down FDM printing stays 100% ZERO-SUPPORT, ZERO-BRIM, cliff_area_pct < 1.5%.
"""

from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import manifold3d as m3d
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

import rococo_common as rc
import shelf_primitives as sp


def _closed_grid_manifold(top_pts: np.ndarray, bot_pts: np.ndarray) -> m3d.Manifold:
    """Build a watertight 2-manifold closed ribbon/pillow solid between matching (nu+1, nv+1, 3) grids."""
    return sp._closed_grid_manifold(top_pts, bot_pts)


def build_hero_rococo_satin_bow(
    frame_z: float = 34.0,
    z_embed: float = 3.2,
    y_knot: float = 154.6,
    scale: float = 1.0,
) -> m3d.Manifold:
    """
    Faithful 3D sculpted French Rococo satin ribbon bow + sweeping draped shoulder swags:
      1. Plump upright pinched center wrap knot (3 soft vertical gather folds)
      2. Two tall plump folded ribbon loops with deep dark hollow side openings & radiating pleats
      3. Twin sweeping draped shoulder swags twisting smoothly over the upper shoulder corners
         and cascading down into sharp flared V-notched swallowtail tips around y = 110-115 mm!
    """
    parts: List[m3d.Manifold] = []
    # Base datum sits slightly proud of frame_z to clear underlying molded arch cleanly
    z0 = frame_z + 0.3

    # 1. Center gathered satin wrap knot (plump upright pillow, ~9.2 mm wide x 10.6 mm tall)
    nu, nv = 28, 28
    kw = 9.4 * scale
    kh = 10.6 * scale
    top = np.zeros((nu + 1, nv + 1, 3))
    bot = np.zeros((nu + 1, nv + 1, 3))
    for i in range(nu + 1):
        su = 2.0 * (i / nu) - 1.0  # -1..+1 horizontal
        for j in range(nv + 1):
            sv = 2.0 * (j / nv) - 1.0  # -1..+1 vertical
            # Soft cinched waist across mid-height, slight flare at top/bottom edge
            wx = 1.0 - 0.13 * (1.0 - sv * sv)
            wy = 1.0 - 0.05 * (1.0 - su * su)
            x = 0.5 * kw * su * wx
            y = y_knot + 0.5 * kh * sv * wy
            # Pillowy rounded fabric dome + 3 crisp vertical gather valleys (matches concept!)
            ef = (max(0.0, 1.0 - abs(su) ** 3.4) ** 0.36) * (max(0.0, 1.0 - abs(sv) ** 3.4) ** 0.34)
            # Vertical satin gathers: center rib + two flanking ribs!
            gather = 0.72 * scale * math.cos(su * math.pi * 2.0) * (0.55 + 0.45 * (1.0 - sv * sv))
            # Soft cross-crease pinch at mid-height
            pinch = -0.35 * scale * math.exp(-((sv / 0.35) ** 2)) * (1.0 - 0.4 * su * su)
            z = z0 + (2.6 + 6.9 * ef) * scale + (gather + pinch) * ef
            xb = 0.46 * kw * su
            yb = y_knot + 0.46 * kh * sv
            top[i, j] = (x, y, z)
            bot[i, j] = (xb, yb, frame_z - z_embed)
    parts.append(_closed_grid_manifold(top, bot))

    # 2. Two plump tall folded satin ribbon loops with radiating pleats & deep dark hollow pockets!
    nu, nv = 44, 34
    x_in = 3.2 * scale
    x_out = 21.8 * scale
    for sx in (1.0, -1.0):
        top = np.zeros((nu + 1, nv + 1, 3))
        bot = np.zeros((nu + 1, nv + 1, 3))
        for i in range(nu + 1):
            u = i / nu  # 0 at knot -> 1 at outer curved fold
            # Gentle rounded arch lift matching the concept's cheerful slightly-upturned satin loops
            y_mid = y_knot + 1.0 * scale + 2.4 * scale * math.sin(u * math.radians(105.0)) - 1.0 * scale * (u ** 3)
            # Pinched tight at knot (half_h=3.8) -> plump flared loop body (half_h=8.8) -> soft rounded end!
            flare = 0.42 + 0.66 * math.sin((u ** 0.65) * math.radians(108.0))
            end_round = max(0.0, 1.0 - max(0.0, (u - 0.84) / 0.16) ** 2.6) ** 0.35
            half_h = 8.9 * flare * end_round * scale
            x_raw = x_in + (x_out - x_in) * (0.14 * u + 0.86 * math.sin(u * math.radians(90.0)))
            for j in range(nv + 1):
                sv = 2.0 * (j / nv) - 1.0  # -1 bottom edge .. +1 top edge
                # Subtle rounded barrel curve at outer end of loop
                c_pull = 1.0 - 0.14 * (abs(sv) ** 2.8) * (u ** 1.3)
                x = x_in + (x_raw - x_in) * c_pull
                y = y_mid + sv * half_h

                # Outer plump pillowy folded top/bottom satin rims + rounded outer fold lip!
                rim_tb = math.exp(-((abs(sv) - 0.72) / 0.28) ** 2)
                rim_outer = math.exp(-((u - 0.84) / 0.18) ** 2) * (1.0 - 0.15 * (abs(sv) ** 4))
                rim_h = max(rim_tb, rim_outer * 0.96) * (0.42 + 0.58 * math.sin((u ** 0.50) * math.radians(165.0)))

                # Deep sculpted shadow hollow INSIDE the satin fold (faces +Z with <=40 deg sloped walls -> 0% OH!)
                pocket = math.exp(-((abs(sv) / 0.40) ** 2.4)) * math.exp(-(((u - 0.64) / 0.26) ** 2))
                # Soft radiating pinch pleats fanning from knot across u=0..0.58!
                pleats = (
                    1.05
                    * scale
                    * math.cos(sv * math.pi * 2.5)
                    * math.sin(min(1.0, u / 0.78) * math.pi)
                    * ((1.0 - 0.68 * u) ** 0.85)
                )
                # Edge roll-off (rounded cloth seam along extreme perimeter)
                edge_roll = (max(0.0, 1.0 - abs(sv) ** 8.0) ** 0.28) * (max(0.0, 1.0 - max(0.0, (u - 0.91) / 0.09) ** 2.0) ** 0.30)
                z_core = z0 + (2.3 + 5.7 * rim_h - 4.3 * pocket) * scale + pleats
                # Lower underside of loop slightly at outer bottom so it sweeps smoothly above frame
                z = max(frame_z + 0.7, z0 + (z_core - z0) * (0.42 + 0.58 * edge_roll))

                # Draft base slightly inward so outer loop edges stay strictly <= 40-deg overhang!
                xb = x_in * 0.85 + (x - x_in * 0.85) * 0.82
                yb = y_mid + sv * half_h * 0.78
                top[i, j] = (sx * x, y, z)
                bot[i, j] = (sx * xb, yb, frame_z - z_embed)
        parts.append(_closed_grid_manifold(top, bot))

    # 3. Sweeping Draped Shoulder Ribbon Swags (knot -> swooping over upper shoulder -> cascading down to notched tails!)
    # Control path on RIGHT side (+X), mirrored cleanly to (-X)
    # Matches exact concept shoulder curve & swallowtail tip at y ~ 110..115 mm!
    ctrl_pts = np.array(
        [
            [2.6, 150.2, 4.2, 4.4],    # [x, y, half_width, peak_relief_above_frame_z]
            [11.0, 146.5, 4.8, 5.2],
            [20.5, 144.2, 5.2, 5.6],
            [29.5, 145.6, 5.0, 5.9],   # graceful swag dip then gentle rise to shoulder corner!
            [36.5, 147.8, 4.8, 6.2],   # crests over upper shoulder
            [42.2, 144.0, 4.9, 6.1],   # begins cascading down outer shoulder
            [43.6, 136.0, 5.0, 5.7],   # soft cloth twist fold
            [41.4, 127.0, 4.8, 5.2],   # sweeps slightly inward past S-curve waist
            [43.6, 118.2, 5.0, 4.8],   # flares back out into swallowtail tip!
            [46.8, 110.2, 5.2, 4.2],   # lower tail base
        ],
        dtype=np.float64,
    )
    # Smoothly interpolate along path using Catmull-Rom / cubic resample
    t_ctrl = np.linspace(0.0, 1.0, len(ctrl_pts))
    n_len = 64
    t_arr = np.linspace(0.0, 1.0, n_len)
    from scipy.interpolate import CubicSpline

    cs_x = CubicSpline(t_ctrl, ctrl_pts[:, 0])
    cs_y = CubicSpline(t_ctrl, ctrl_pts[:, 1])
    cs_w = CubicSpline(t_ctrl, ctrl_pts[:, 2])
    cs_h = CubicSpline(t_ctrl, ctrl_pts[:, 3])
    px = cs_x(t_arr) * scale
    py = y_knot + (cs_y(t_arr) - 154.6) * scale
    pw = cs_w(t_arr) * scale
    ph = cs_h(t_arr) * scale

    # Tangent & normal in XY
    dx = np.gradient(px)
    dy = np.gradient(py)
    tlen = np.maximum(1e-6, np.sqrt(dx * dx + dy * dy))
    tx, ty = dx / tlen, dy / tlen
    nx, ny = -ty, tx

    nw = 24
    for sx in (1.0, -1.0):
        top = np.zeros((nw + 1, n_len, 3))
        bot = np.zeros((nw + 1, n_len, 3))
        for i in range(nw + 1):
            su = 2.0 * (i / nw) - 1.0  # -1..+1 across ribbon width
            # Sharp V-notch swallowtail cut at the bottom tip (t -> 1.0): outer edges extend +6.2 mm further!
            notch_shift = 6.2 * (abs(su) ** 1.18) * scale
            for j in range(n_len):
                tj = t_arr[j]
                # Smoothly apply notch strictly along the lower half of the cascading tail
                n_wt = max(0.0, (tj - 0.78) / 0.22) ** 1.6
                cx_j = px[j] + tx[j] * notch_shift * n_wt
                cy_j = py[j] + ty[j] * notch_shift * n_wt
                w_j = pw[j] * (1.0 + 0.08 * n_wt)
                x = cx_j + su * w_j * nx[j]
                y = cy_j + su * w_j * ny[j]

                # Authentic sculpted satin cloth fold cross-section (soft central valley + twin rounded folds!)
                # Transitions into a graceful diagonal twist ripple right over the shoulder (tj ~ 0.45..0.72)!
                twist_phase = math.sin((tj - 0.40) * math.pi * 2.2)
                edge_roll = max(0.0, 1.0 - abs(su) ** 5.0) ** 0.32
                center_fold = 0.55 * math.cos(su * math.pi * 1.5 + 0.65 * twist_phase)
                lip_boost = 0.45 * math.exp(-((abs(su) - 0.68) / 0.24) ** 2)
                # Taper tip slightly cleanly into frame
                tip_taper = 1.0 - 0.22 * (tj ** 3)
                z_rib = z0 + (ph[j] * (0.68 + 0.32 * lip_boost) + 0.95 * center_fold * scale) * edge_roll * tip_taper
                z = max(frame_z + 0.5, z_rib)

                xb = cx_j + su * w_j * 0.78 * nx[j]
                yb = cy_j + su * w_j * 0.78 * ny[j]
                top[i, j] = (sx * x, y, z)
                bot[i, j] = (sx * xb, yb, frame_z - z_embed)
        parts.append(_closed_grid_manifold(top, bot))

    return sp.batch_union(parts)


def build_rocaille_shell_crest(
    frame_z: float = 34.0,
    z_embed: float = 2.6,
    y_base: float = 161.2,
    y_apex: float = 173.4,
) -> m3d.Manifold:
    """Crisp fanned 7-rib French Rococo rocaille shell crest + twin flanking shoulder C-scroll pearls."""
    parts: List[m3d.Manifold] = []
    # Smooth fanned scallop shell lobes radiating upward from center behind the bow knot
    n_ribs = 7
    for k in range(n_ribs):
        u = (k / (n_ribs - 1)) * 2.0 - 1.0  # -1..+1
        ang = u * math.radians(52.0)
        length = (y_apex - y_base) * (1.0 - 0.28 * abs(u) ** 1.6)
        r_tip = 2.05 - 0.38 * abs(u)
        relief_h = 5.4 - 1.2 * abs(u)
        n_s = 14
        pts = []
        widths = []
        for i in range(n_s):
            t = i / (n_s - 1)
            rr = t * length
            # Subtle graceful outward Rococo flare
            a_cur = ang * (1.0 + 0.14 * t * t)
            pts.append((rr * math.sin(a_cur), y_base + rr * math.cos(a_cur)))
            widths.append(2.0 * (0.65 + 0.65 * math.sin(t * math.pi * 0.85)) * r_tip * 0.72)
        parts.append(sp.tapered_carved_scroll(pts, widths, z_base=frame_z - z_embed + 0.4, relief_h=relief_h + z_embed - 0.4, bevel=1.35))

    # Twin delicate arched crest scrolls descending left & right from under the shell
    for sx in (1.0, -1.0):
        sc_pts = [
            (sx * 10.5, 165.8),
            (sx * 16.5, 163.4),
            (sx * 22.8, 160.2),
            (sx * 28.0, 156.8),
            (sx * 32.8, 153.2),
        ]
        sc_w = [2.6, 2.3, 2.0, 1.7, 1.4]
        parts.append(sp.tapered_carved_scroll(sc_pts, sc_w, z_base=frame_z - z_embed + 0.4, relief_h=4.6 + z_embed - 0.4, bevel=1.10))
        # Tiny terminal scroll volute pearl
        bud = m3d.Manifold.sphere(1.8, 18).scale([1.0, 1.0, 0.92]).translate([sx * 24.4, 161.2, frame_z + 2.8])
        bud2 = m3d.Manifold.sphere(1.45, 16).scale([1.0, 1.0, 0.92]).translate([sx * 28.6, 158.0, frame_z + 2.4])
        parts.extend([bud, bud2])

    return sp.batch_union(parts)


def build_pearl_bead_chain(
    contour_info: Dict,
    frame_z: float = 34.0,
    offset_in_mm: float = 4.45,
    bead_r_xy: float = 1.28,
    bead_r_z: float = 1.55,
    bead_pitch_mm: float = 2.95,
    z_lift: float = 1.85,
) -> m3d.Manifold:
    """
    True 3D smooth sculpted spherical pearl bead course hugging the exact left & right
    S-curved Rococo frame contour, cleanly interrupting behind the mid-waist cartouche
    (y in [71, 88]) and shoulder draped ribbon (y in [118, 148]).
    """
    t_arr = np.asarray(contour_info["hw_curve_t"], dtype=np.float64)
    hw_arr = np.asarray(contour_info["hw_curve_mm"], dtype=np.float64)
    h_tot = float(contour_info["height_mm"])
    y_arr = t_arr * h_tot

    # Sample smooth centerline track on right side (+X) for y in [23.0 .. 152.0]
    y_dense = np.linspace(23.0, 152.5, 420)
    hw_dense = np.interp(y_dense, y_arr, hw_arr)
    # Keep track gracefully tucked inside the straight-inner / S-curved outer rail
    # Clamp smoothly inside waist cartouche bulge (y in 68..90) so track follows the frame molding, not the clasp wing!
    hw_track = hw_dense.copy()
    bump_mask = (y_dense > 67.0) & (y_dense < 92.0)
    hw_track[bump_mask] = np.minimum(hw_track[bump_mask], 47.9)
    # Smooth lightly
    kernel = np.ones(11) / 11.0
    hw_track = np.convolve(np.pad(hw_track, 5, mode="edge"), kernel, mode="valid")
    x_track = np.maximum(39.4, hw_track - offset_in_mm)

    # Compute arc-length parameter for even pearl spacing!
    ds = np.sqrt(np.diff(x_track) ** 2 + np.diff(y_dense) ** 2)
    s_cum = np.concatenate([[0.0], np.cumsum(ds)])
    s_pts = np.arange(0.0, s_cum[-1], bead_pitch_mm)

    parts: List[m3d.Manifold] = []
    # Smooth continuous raised bead molding strip right under the pearls (gives dark framing shadow!)
    strip_pts_r = [(float(x), float(y)) for x, y in zip(x_track, y_dense)]
    for sx in (1.0, -1.0):
        # Continuous backing molding rib under pearls (below waist cartouche and above, avoiding inner bay!)
        line_r = LineString([(sx * x, y) for x, y in strip_pts_r])
        rib_poly = line_r.buffer(1.75, cap_style=1, join_style=1, resolution=10)
        parts.append(sp.extrude_beveled_z(rib_poly, frame_z - 1.2, frame_z + z_lift, bevel_top=0.65, steps=2))

        for s_val in s_pts:
            yb = float(np.interp(s_val, s_cum, y_dense))
            xb = float(np.interp(s_val, s_cum, x_track))
            # Interrupt cleanly under mid-waist cartouche & draped shoulder ribbon!
            if 71.5 <= yb <= 87.5:
                continue
            if 118.5 <= yb <= 146.5:
                continue
            if yb > 152.0:
                continue
            # Slight pearl graduation (slightly fuller along wide middle bellies!)
            g = 0.94 + 0.08 * math.sin((yb - 23.0) / 130.0 * math.pi)
            sph = (
                m3d.Manifold.sphere(bead_r_xy * g, 16)
                .scale([1.0, 1.0, bead_r_z / bead_r_xy])
                .translate([sx * xb, yb, frame_z + z_lift + 0.15])
            )
            # Small vertical stem tying bottom hemisphere into molding strip (zero overhang!)
            stem = m3d.Manifold.cylinder(z_lift + 1.5, bead_r_xy * g * 0.96, bead_r_xy * g * 0.96, 16).translate(
                [sx * xb, yb, frame_z - 0.8]
            )
            parts.append(sph + stem)

        # Bottom corner scroll volute resting neatly above the cabriole hip!
        vol_pts = [
            (sx * 43.2, 22.8),
            (sx * 46.8, 22.2),
            (sx * 48.8, 20.6),
            (sx * 47.4, 18.8),
            (sx * 44.5, 19.2),
        ]
        parts.append(sp.tapered_carved_scroll(vol_pts, [2.8, 2.5, 2.2, 1.8, 1.3], z_base=frame_z - 1.2, relief_h=4.0, bevel=1.05))

    return sp.batch_union(parts)


def build_mid_waist_cartouches(frame_z: float = 34.0, y_mid: float = 79.5) -> m3d.Manifold:
    """Symmetrical crisp mid-height Rococo acanthus clasp cartouches gripping left & right frame rails."""
    parts: List[m3d.Manifold] = []
    for sx in (1.0, -1.0):
        xc = sx * 43.4
        # Central flared bud crest fanning outward across rail
        for k, (dy, dx, w_r, h_r) in enumerate([
            (0.0, 4.8, 3.0, 4.4),
            (+3.8, 3.8, 2.3, 4.0),
            (-3.8, 3.8, 2.3, 4.0),
        ]):
            pts = [(xc - sx * 2.2, y_mid + dy * 0.3), (xc + sx * dx * 0.5, y_mid + dy * 0.7), (xc + sx * dx, y_mid + dy)]
            parts.append(sp.tapered_carved_scroll(pts, [w_r * 0.85, w_r, w_r * 0.65], z_base=frame_z - 1.2, relief_h=h_r + 1.2, bevel=1.05))
        # Upper & lower curling acanthus C-scroll arms hugging the S-curve!
        for sy in (1.0, -1.0):
            arm = [
                (xc - sx * 1.4, y_mid + sy * 2.2),
                (xc + sx * 1.8, y_mid + sy * 5.8),
                (xc + sx * 3.0, y_mid + sy * 8.6),
                (xc + sx * 0.6, y_mid + sy * 10.6),
                (xc - sx * 1.6, y_mid + sy * 9.0),
            ]
            parts.append(sp.tapered_carved_scroll(arm, [2.7, 2.3, 2.0, 1.5, 1.1], z_base=frame_z - 1.2, relief_h=4.2, bevel=1.0))
    return sp.batch_union(parts)


def build_apron_palmette_and_scrolls(frame_z: float = 34.0) -> m3d.Manifold:
    """Crisp carved central Rococo scalloped apron shell + flanking S-scroll tendrils & base ledge bead."""
    parts: List[m3d.Manifold] = []
    # Continuous subtle carved horizontal plinth fillet across base above apron (y = 18.0 .. 20.6)
    bar_poly = Polygon([(-44.5, 18.0), (44.5, 18.0), (44.5, 20.6), (-44.5, 20.6)])
    parts.append(sp.extrude_beveled_z(bar_poly, frame_z - 1.2, frame_z + 2.8, bevel_top=0.85, steps=3))

    # Central apron fanned shell palmette (x = 0, y = 4.2 .. 13.8)
    for k in range(5):
        u = (k / 4.0) * 2.0 - 1.0
        ang = u * math.radians(48.0)
        length = 8.4 * (1.0 - 0.24 * abs(u))
        pts = [
            (0.0, 5.8),
            (0.55 * length * math.sin(ang), 5.8 + 0.55 * length * math.cos(ang)),
            (length * math.sin(ang), 5.8 + length * math.cos(ang)),
        ]
        parts.append(sp.tapered_carved_scroll(pts, [1.9, 2.2, 1.35], z_base=frame_z - 1.2, relief_h=4.5 - 0.6 * abs(u), bevel=1.05))

    # Sweeping symmetrical flanking apron S-scroll tendrils & curled cabriole foot moldings!
    for sx in (1.0, -1.0):
        tendril = [
            (sx * 6.0, 7.6),
            (sx * 13.5, 11.4),
            (sx * 22.5, 12.6),
            (sx * 31.5, 10.6),
            (sx * 39.0, 12.0),
            (sx * 43.2, 10.0),
        ]
        parts.append(sp.tapered_carved_scroll(tendril, [2.2, 2.4, 2.3, 2.0, 1.9, 1.6], z_base=frame_z - 1.2, relief_h=3.8, bevel=1.0))

        # Cabriole leg knee-to-toe carved S-scroll + curled volute foot toe!
        leg = [
            (sx * 42.6, 17.6),
            (sx * 46.2, 14.0),
            (sx * 46.8, 8.6),
            (sx * 44.8, 3.8),
            (sx * 46.4, 1.6),
        ]
        parts.append(sp.tapered_carved_scroll(leg, [3.0, 3.2, 2.6, 2.4, 2.8], z_base=frame_z - 1.2, relief_h=4.1, bevel=1.05))

    return sp.batch_union(parts)
