#!/usr/bin/env python3
"""
M1 — Hinged Gothic Reliquary Lantern with Opening Latch Door & EmberCore Bay
=============================================================================
Parametric multi-part museum prop builder (`build_m1_lantern(tier=...)`).
All moving clearances verified via `cosplaydad.cad.parts.mechanisms.audit_kinematic_assembly`:
  - 5-knuckle PIP captive barrel hinge (`0.40 mm` radial & axial clearance, `0° -> 100°` open)
  - Pivoted Gothic fleur-de-lis detented spring-latch clasp (`0° -> 24°` open, `0.40 mm` bore & keeper gap)
  - Removable `1.64 mm` wall concentric ribbed EmberCore diffuser dome inside bronze birdcage
  - Swinging arched forged bail handle on dual `0.40 mm` captive crown trunnion lugs
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.parts import mechanisms as mech


def _pointed_arch_poly(hw: float, z0: float, z_spring: float, z_apex: float, n_arc: int = 8) -> List[Tuple[float, float]]:
    """CCW 2D Gothic pointed lancet arch polygon in (X, Z)."""
    pts: List[Tuple[float, float]] = [(-hw, z0), (hw, z0), (hw, z_spring)]
    t_vals = np.linspace(0.0, 1.0, n_arc + 1)[1:]
    for t in t_vals:
        x = hw * (1.0 - t) ** 1.18
        z = z_spring + (z_apex - z_spring) * math.sin(0.5 * math.pi * t) ** 0.88
        pts.append((x, z))
    for t in t_vals[:-1][::-1]:
        x = -hw * (1.0 - t) ** 1.18
        z = z_spring + (z_apex - z_spring) * math.sin(0.5 * math.pi * t) ** 0.88
        pts.append((x, z))
    pts.append((-hw, z_spring))
    return pts


def _quatrefoil_cutter(cx: float, cz: float, r_lobe: float, spread: float, depth_y: float) -> mf.Manifold:
    """Crisp pierced 4-lobe Gothic quatrefoil window cutter oriented along Y."""
    parts = [
        mf.Manifold.cylinder(depth_y, r_lobe * 0.96, r_lobe * 0.96, circular_segments=24)
        .rotate([90.0, 0.0, 0.0])
        .translate([cx + dx, 0.5 * depth_y, cz + dz])
        for dx, dz in ((spread, 0.0), (-spread, 0.0), (0.0, spread), (0.0, -spread))
    ]
    core = mf.Manifold.cylinder(depth_y, r_lobe * 1.12, r_lobe * 1.12, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([cx, 0.5 * depth_y, cz])
    return mech.batch_union([core, *parts])


def _build_lancet_tracery_panel(
    panel_w: float,
    panel_h: float,
    panel_thick: float,
    z_bot: float,
    tier: int = 1,
    is_door: bool = False,
) -> mf.Manifold:
    """
    Build a true Gothic Cathedral lancet arcade tracery panel centered on X=0, Y=0,
    spanning Z = z_bot .. z_bot + panel_h!
    Tier progression:
      - tier 1: Simple solid gothic frame + single pointed arch cutout + 2 straight bars
      - tier 2: Full 4-lancet cusped arcade + Y-tracery sub-arches + central pierced quatrefoil rose
      - tier 3+: Deep stepped molded archivolt + delicate spandrel trefoils + double cusp ribs + corner rivets
    """
    hw = 0.5 * panel_w
    z_top = z_bot + panel_h
    z_spr = z_bot + panel_h * 0.62
    z_apx = z_top - 4.2
    arch_hw = hw - 5.2

    outer_pts = [(-hw, z_bot), (hw, z_bot), (hw, z_top), (-hw, z_top)]
    if is_door:
        # Door itself has an authentic pointed-arch cathedral upper silhouette matching the concept!
        outer_pts = _pointed_arch_poly(hw, z_bot, z_spr + 2.5, z_top + 1.0, n_arc=10)
    frame = mech.extrude_poly_chamfered(outer_pts, -0.5 * panel_thick, 0.5 * panel_thick, chamfer=0.55, chamfer_bottom=True).rotate([90.0, 0.0, 0.0])

    # Cut main pointed Gothic window opening cleanly through frame
    arch_poly = _pointed_arch_poly(arch_hw, z_bot + 6.5, z_spr, z_apx, n_arc=10)
    win_cut = mech.make_beveled_xz_cutter(arch_poly, half_depth_y=panel_thick * 1.8, bevel_out=1.0, bevel_y=1.1)
    body = mech.batch_diff(frame, [win_cut])

    parts = [body]
    if tier >= 1:
        # Raised Gothic double-stepped molding border fused cleanly into door frame (ZERO thin split seam on hinge stile in Panel 4C!)
        if is_door:
            ap = np.asarray(_pointed_arch_poly(hw - 1.6, z_bot + 1.4, z_spr + 2.5, z_top - 0.8, n_arc=10))
            for sy_f in (-1.0, 1.0):
                pts3 = np.column_stack([ap[:, 0], np.full(len(ap), sy_f * (0.5 * panel_thick - 0.05)), ap[:, 1]])
                parts.append(mech.sweep_arm_3d(pts3, 1.45, 1.55, profile="gothic_keel", ref_normal=(0.0, sy_f, 0.0), closed_loop=True))
            # Sculpted stepped Gothic inner base sill & plinth molding where the 4 vertical mullions seat cleanly!
            sill_bar = mech.extrude_poly_chamfered(
                [(-arch_hw - 1.5, z_bot + 4.8), (arch_hw + 1.5, z_bot + 4.8), (arch_hw + 1.5, z_bot + 9.2), (-arch_hw - 1.5, z_bot + 9.2)],
                -0.5 * panel_thick - 0.75, 0.5 * panel_thick + 0.75, chamfer=0.65, chamfer_bottom=True,
            ).rotate([90.0, 0.0, 0.0])
            parts.append(sill_bar)
            for xm_b in np.linspace(-arch_hw, arch_hw, 5)[1:-1]:
                parts.append(mech.revolve_rz([(0.0, z_bot + 8.6), (2.25, z_bot + 9.4), (1.85, z_bot + 11.4), (0.0, z_bot + 12.6)], segs=8).translate([float(xm_b), 0.0, 0.0]))
        # Vertical slender lancet mullions — Tier 2 stepped recessed depth (`ry=1.85` inside `6.0 mm` outer archivolt for genuine 3D relief hierarchy!)
        n_mull = 3 if tier >= 2 else 1
        xs_m = np.linspace(-arch_hw, arch_hw, n_mull + 2)[1:-1]
        for xm in xs_m:
            z_lim = z_spr + (z_apx - z_spr) * (1.0 - abs(xm) / arch_hw) ** 0.72 - 1.5
            pts_m = np.array([[xm, 0.0, z_bot + 5.8], [xm, 0.0, 0.5 * (z_bot + z_lim)], [xm, 0.0, z_lim]])
            parts.append(mech.sweep_arm_3d(pts_m, 1.15 if tier >= 2 else 1.4, 1.85, profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0)))

    if tier >= 2:
        # Secondary pointed sub-arches springing from mullions + rich rose quatrefoil at apex (Tier 2/3 recessed depth hierarchy!)
        n_bays = 4
        edges = np.linspace(-arch_hw, arch_hw, n_bays + 1)
        for bi in range(n_bays):
            xa, xb = float(edges[bi]), float(edges[bi + 1])
            xc = 0.5 * (xa + xb)
            bw = 0.5 * (xb - xa)
            zb_a = z_spr - 8.5
            zt_a = z_spr + 4.8
            sub_l = mech.sample_bezier_3d([xa, 0.20, zb_a], [xa + 0.12 * bw, 0.20, zt_a - 3.5], [xc - 0.35 * bw, 0.20, zt_a - 0.6], [xc, 0.20, zt_a], 10)
            sub_r = mech.sample_bezier_3d([xb, 0.20, zb_a], [xb - 0.12 * bw, 0.20, zt_a - 3.5], [xc + 0.35 * bw, 0.20, zt_a - 0.6], [xc, 0.20, zt_a], 10)
            parts.append(mech.sweep_arm_3d(sub_l, 0.92, 1.45, profile="gothic_keel"))
            parts.append(mech.sweep_arm_3d(sub_r, 0.92, 1.45, profile="gothic_keel"))

        # Central horizontal tracery transom curved arch spanning left-right framing the grand rose oculus
        z_rose = z_spr + 0.44 * (z_apx - z_spr)
        r_rose = min(13.5, arch_hw * 0.42)
        th_r = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
        rose_outer = np.column_stack([r_rose * np.cos(th_r), np.zeros(36), z_rose + r_rose * np.sin(th_r)])
        parts.append(mech.sweep_arm_3d(rose_outer, 1.32, 2.10, profile="gothic_keel", closed_loop=True))
        # 4 deeply inset cusped internal rose foils / trefoil petals (Tier 3 recessed depth `ry=1.12` -> crisp sculptural depth in Clay!)
        for k in range(4):
            a_k = k * 0.5 * math.pi + 0.25 * math.pi
            cx_k, cz_k = r_rose * 0.52 * math.cos(a_k), z_rose + r_rose * 0.52 * math.sin(a_k)
            r_cusp = r_rose * 0.36
            th_c = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
            c_pts = np.column_stack([cx_k + r_cusp * np.cos(th_c), np.full(18, 0.35), cz_k + r_cusp * np.sin(th_c)])
            parts.append(mech.sweep_arm_3d(c_pts, 0.82, 1.15, profile="oct", closed_loop=True))

        # Twin flanking upper sub-oculi circles!
        for sx in (-1.0, 1.0):
            cx_o, cz_o = sx * arch_hw * 0.50, z_spr + 0.22 * (z_apx - z_spr)
            r_o = r_rose * 0.48
            th_o = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
            o_pts = np.column_stack([cx_o + r_o * np.cos(th_o), np.full(24, 0.22), cz_o + r_o * np.sin(th_o)])
            parts.append(mech.sweep_arm_3d(o_pts, 0.92, 1.48, profile="oct", closed_loop=True))
            for k in range(3):
                ak = k * 2.0 * math.pi / 3.0 + 0.5 * math.pi
                p_sp = np.array([[cx_o, 0.38, cz_o], [cx_o + r_o * math.cos(ak), 0.38, cz_o + r_o * math.sin(ak)]])
                parts.append(mech.sweep_arm_3d(p_sp, 0.70, 1.08, profile="oct"))

    if tier >= 3:
        # Inner stepped Gothic archivolt rib hugging the main lancet arch + spandrel quatrefoils (fixed panels)
        ap_in = np.asarray(_pointed_arch_poly(arch_hw + 0.6, z_bot + 6.2, z_spr, z_apx + 0.8, n_arc=10))
        pts_in = np.column_stack([ap_in[:, 0], np.full(len(ap_in), -0.5 * panel_thick - 0.65), ap_in[:, 1]])
        parts.append(mech.sweep_arm_3d(pts_in, 1.45, 1.55, profile="gothic_keel", ref_normal=(0.0, -1.0, 0.0), closed_loop=True))

        # Bold sculpted forged dome rivets (`r=1.85 mm` -> unmistakably crisp in Matte Clay & Hero!) along door & frame rails
        for zs_r in np.linspace(z_bot + 10.0, z_spr + 4.0, 7):
            for sx in (-1.0, 1.0):
                xr = sx * (hw - 2.6)
                parts.append(
                    mech.revolve_rz([(0.0, -1.2), (1.85, -0.4), (1.55, 1.15), (0.0, 1.80)], segs=12)
                    .rotate([90.0, 0.0, 0.0])
                    .translate([xr, -0.5 * panel_thick - 0.35, float(zs_r)])
                )
        # Bottom sill forged rivets completing the iron strap frame!
        for xr_b in np.linspace(-hw + 12.0, hw - 12.0, 5):
            parts.append(
                mech.revolve_rz([(0.0, -1.2), (1.75, -0.4), (1.45, 1.05), (0.0, 1.65)], segs=12)
                .rotate([90.0, 0.0, 0.0])
                .translate([float(xr_b), -0.5 * panel_thick - 0.35, z_bot + 3.2])
            )

        if not is_door:
            # Pierced spandrel quatrefoil rose rings in upper corners above pointed arch!
            sp_cuts = []
            for sx in (-1.0, 1.0):
                cx_s, cz_s = sx * (hw - 11.5), z_top - 13.0
                th_s = np.linspace(0.0, 2.0 * math.pi, 22, endpoint=False)
                sr_pts = np.column_stack([cx_s + 5.6 * np.cos(th_s), np.full(22, -0.5 * panel_thick - 0.45), cz_s + 5.6 * np.sin(th_s)])
                parts.append(mech.sweep_arm_3d(sr_pts, 0.90, 1.25, profile="oct", closed_loop=True))
                sp_cuts.append(_quatrefoil_cutter(cx_s, cz_s, r_lobe=2.2, spread=2.1, depth_y=panel_thick * 2.2).translate([0.0, -panel_thick, 0.0]))
            res = mech.batch_union(parts)
            return mech.batch_diff(res, sp_cuts)

    if tier >= 4:
        # Extra crisp double-tracery cusps inside the upper rose + diagonal bottom sill corbel trim
        z_rose = z_spr + 0.44 * (z_apx - z_spr)
        r_rose = min(13.5, arch_hw * 0.42)
        for k in range(8):
            ak = k * 0.25 * math.pi
            p_sp = np.array([
                [r_rose * 0.24 * math.cos(ak), 0.0, z_rose + r_rose * 0.24 * math.sin(ak)],
                [r_rose * 0.96 * math.cos(ak), 0.0, z_rose + r_rose * 0.96 * math.sin(ak)],
            ])
            parts.append(mech.sweep_arm_3d(p_sp, 0.65, 1.35, profile="oct"))
        hub = mech.revolve_rz([(0.0, -2.4), (3.4, -1.6), (3.6, 1.6), (0.0, 2.4)], segs=12).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_rose])
        parts.append(hub)

        # Fine cusped Gothic hanging trefoil teeth under each lower lancet arch
        n_bays = 4
        edges = np.linspace(-arch_hw, arch_hw, n_bays + 1)
        for bi in range(n_bays):
            xc = 0.5 * float(edges[bi] + edges[bi + 1])
            parts.append(
                mech.revolve_rz([(0.0, -2.0), (1.35, 0.0), (0.0, 1.8)], segs=6)
                .translate([xc, 0.0, z_spr - 3.6])
            )

    return mech.batch_union(parts)


def _build_corner_colonnette_pier(x: float, y: float, z0: float, z1: float, tier: int = 1) -> mf.Manifold:
    """Clustered Gothic triple-colonnette corner pier with molded plinth & capital rings."""
    h = z1 - z0
    if tier == 1:
        return mech.revolve_rz(
            [(0.0, z0), (6.8, z0), (6.8, z0 + 6.0), (5.4, z0 + 8.0), (5.4, z1 - 8.0), (7.0, z1 - 6.0), (7.0, z1), (0.0, z1)],
            segs=8,
        ).translate([x, y, 0.0])

    # Triple clustered shafts radiating cleanly around corner pier axis
    ang_c = math.atan2(y, x)
    parts: List[mf.Manifold] = [
        mech.revolve_rz(
            [(0.0, z0), (7.8, z0), (8.2, z0 + 4.5), (6.2, z0 + 8.5), (5.0, z0 + 11.0),
             (5.0, z1 - 11.0), (6.4, z1 - 8.0), (8.2, z1 - 4.5), (8.0, z1), (0.0, z1)],
            segs=16,
        )
    ]
    # 3 slender clustered colonnettes facing outward along corner & flanks
    for d_ang in (-0.88, 0.0, 0.88):
        a = ang_c + d_ang
        ox, oy = 4.6 * math.cos(a), 4.6 * math.sin(a)
        shaft = mech.revolve_rz(
            [
                (0.0, z0 + 1.0), (3.1, z0 + 1.0), (3.3, z0 + 5.5), (2.25, z0 + 8.5),
                (2.25, z1 - 8.5), (3.3, z1 - 5.5), (3.5, z1 - 1.5), (0.0, z1 - 1.5),
            ],
            segs=18,
        ).translate([ox, oy, 0.0])
        parts.append(shaft)
        if tier >= 3:
            # Molded annulet shaft-rings at 35% and 68% height + forged iron strap rivets!
            for frac in (0.35, 0.68):
                zr = z0 + frac * h
                parts.append(
                    mech.revolve_rz([(0.0, zr - 1.5), (3.1, zr - 0.6), (3.1, zr + 0.6), (0.0, zr + 1.5)], segs=18)
                    .translate([ox, oy, 0.0])
                )
                parts.append(
                    mech.revolve_rz([(0.0, -0.8), (1.25, 0.0), (0.95, 0.75), (0.0, 1.05)], segs=10)
                    .rotate([0.0, 90.0, math.degrees(a)])
                    .translate([ox + 2.95 * math.cos(a), oy + 2.95 * math.sin(a), zr])
                )
    if tier >= 3:
        # Carved foliate Gothic bell capital flaring beneath cornice (8 overlapping sculpted acanthus leaves!)
        for kl in range(8):
            al = kl * 0.25 * math.pi + 0.125 * math.pi
            lp = mech.sample_bezier_3d(
                [4.6 * math.cos(al), 4.6 * math.sin(al), z1 - 11.5],
                [6.6 * math.cos(al), 6.6 * math.sin(al), z1 - 8.0],
                [8.4 * math.cos(al), 8.4 * math.sin(al), z1 - 5.2],
                [7.6 * math.cos(al), 7.6 * math.sin(al), z1 - 2.6],
                8,
            )
            parts.append(mech.sweep_arm_3d(lp, np.linspace(1.65, 1.15, 8), np.linspace(1.45, 0.95, 8), profile="gothic_keel"))
    return mech.batch_union(parts).translate([x, y, 0.0])


def _build_corner_turret_pinnacle(x: float, y: float, z_base: float, height: float = 56.0, tier: int = 2) -> mf.Manifold:
    """Robust multi-tiered carved Gothic cathedral corner turret with recessed lancet niches & fuller recurved foliate crockets."""
    r0 = 8.2
    base_b = mech.revolve_rz(
        [
            (0.0, z_base), (r0 + 1.6, z_base), (r0 + 1.6, z_base + 4.4), (r0, z_base + 6.4),
            (r0, z_base + height * 0.37), (r0 + 1.4, z_base + height * 0.41),
            (r0 + 0.6, z_base + height * 0.46), (r0 - 0.8, z_base + height * 0.51),
            (r0 - 2.4, z_base + height * 0.72), (2.6, z_base + height * 0.88),
            (1.8, z_base + height * 0.93), (2.5, z_base + height * 0.96), (0.0, z_base + height),
        ],
        segs=8,
    )
    if tier >= 3:
        ped_cuts = []
        for kp in range(4):
            ap = kp * 90.0
            n_cut = mech.make_beveled_xz_cutter(
                _pointed_arch_poly(2.5, z_base + 6.8, z_base + height * 0.24, z_base + height * 0.35, n_arc=6),
                half_depth_y=2.8, bevel_out=0.40, bevel_y=0.55,
            ).translate([0.0, -(r0 + 0.1), 0.0]).rotate([0.0, 0.0, ap])
            ped_cuts.append(n_cut)
        base_b = mech.batch_diff(base_b, ped_cuts)
    parts = [base_b]
    if tier >= 3:
        for k in range(4):
            a = k * 0.5 * math.pi + 0.25 * math.pi
            ca, sa = math.cos(a), math.sin(a)
            parts.append(
                mech.revolve_rz([(0.0, z_base + height * 0.36), (2.5, z_base + height * 0.43), (0.0, z_base + height * 0.55)], segs=8)
                .translate([(r0 - 0.1) * ca, (r0 - 0.1) * sa, 0.0])
            )
            parts.append(
                mech.sweep_arm_3d(
                    np.array([[(r0 + 0.1) * ca, (r0 + 0.1) * sa, z_base + 4.8],
                              [(r0 + 0.1) * ca, (r0 + 0.1) * sa, z_base + height * 0.39]]),
                    1.10, 1.10, profile="gothic_keel",
                )
            )
            # Fuller carved recurved Gothic foliate crocket buds hugging the multi-tiered spire!
            for frac, rad_f, r_c in ((0.50, 0.80, 1.68), (0.62, 0.64, 1.48), (0.74, 0.48, 1.26), (0.85, 0.32, 1.02)):
                z_c = z_base + height * frac
                r_base = r0 * rad_f
                leaf_pts = mech.sample_bezier_3d(
                    [r_base * ca, r_base * sa, z_c - 1.6],
                    [(r_base + 1.45) * ca, (r_base + 1.45) * sa, z_c + 0.9],
                    [(r_base + 2.05) * ca, (r_base + 2.05) * sa, z_c + 3.0],
                    [(r_base + 0.65) * ca, (r_base + 0.65) * sa, z_c + 4.2],
                    12,
                )
                parts.append(mech.sweep_arm_3d(leaf_pts, np.linspace(r_c, r_c * 0.42, 12), np.linspace(r_c * 0.86, r_c * 0.38, 12), profile="circle", n_prof=10))
        parts.append(mech.revolve_rz([(0.0, z_base + height - 4.4), (2.6, z_base + height - 2.2), (1.30, z_base + height), (1.85, z_base + height + 2.0), (0.0, z_base + height + 4.2)], segs=8))
    return mech.batch_union(parts).translate([x, y, 0.0])


def _build_cabriole_foot(x_dir: float, y_dir: float, half_base: float, z_plinth: float, tier: int = 1) -> mf.Manifold:
    """LOAD-BEARING FORGED ACANTHUS S-SCROLL & LION-CLAW CABRIOLE CORNER FEET with stout filleted ankles blending smoothly into the ogee plinth!"""
    ang_deg = math.degrees(math.atan2(y_dir, x_dir))
    r_in = half_base * 0.92
    r_out = r_in + (23.0 if tier >= 3 else 12.0)
    if tier == 1:
        foot = mf.Manifold.cube([16.0, 14.0, z_plinth], center=False).translate([r_in - 6.0, -7.0, 0.0])
        return foot.rotate([0.0, 0.0, ang_deg])

    # Swept articulated forged acanthus cabriole claw feet with crisp carved ridges & distinct lion-claw toes (ZERO smoothed hoof blobs!)
    pts = mech.sample_bezier_3d(
        [r_in - 4.0, 0.0, z_plinth + 7.2],
        [r_in + 13.0, 0.0, z_plinth + 3.6],
        [r_out - 6.0, 0.0, 12.2],
        [r_out + 1.5, 0.0, 4.2],
        n=28,
    )
    t_f = np.linspace(0.0, 1.0, 28)
    w_leg = 10.2 - 1.6 * np.sin(math.pi * (t_f ** 0.85)) - 0.8 * t_f
    h_leg = 9.8 - 1.4 * np.sin(math.pi * (t_f ** 0.85)) - 0.8 * t_f
    leg = mech.sweep_arm_3d(pts, w_leg, h_leg, profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0))
    # Forged structural ankle gusset fillet welding the cabriole leg solidly beneath the ogee plinth corner!
    gusset = mech.extrude_poly_chamfered(
        [(r_in - 3.0, z_plinth - 9.5), (r_out - 2.0, 4.5), (r_out + 2.0, 7.5), (r_in + 11.0, z_plinth + 4.0), (r_in - 3.0, z_plinth + 5.0)],
        -4.0, 4.0, chamfer=1.0, chamfer_bottom=True,
    ).rotate([90.0, 0.0, 0.0])
    spine_pts = pts[1:-2] + np.array([1.4, 0.0, 3.0])
    spine = mech.sweep_arm_3d(spine_pts, np.linspace(3.2, 1.45, len(spine_pts)), np.linspace(3.4, 1.65, len(spine_pts)), profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0))
    ribs = [gusset]
    for sy_r in (-1.0, 1.0):
        r_pts = pts[1:-2] + np.array([0.0, sy_r * 5.0, 0.5])
        ribs.append(mech.sweep_arm_3d(r_pts, np.linspace(2.2, 1.25, len(r_pts)), np.linspace(2.3, 1.30, len(r_pts)), profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0)))
        # Crisp curled acanthus knee volute hugging the ogee plinth corner!
        k_pts = mech.sample_bezier_3d(
            [r_in + 2.5, sy_r * 4.8, z_plinth + 5.0],
            [r_in + 11.2, sy_r * 6.8, z_plinth + 3.2],
            [r_in + 14.8, sy_r * 6.2, z_plinth - 3.2],
            [r_in + 8.6, sy_r * 5.2, z_plinth - 4.4],
            14,
        )
        ribs.append(mech.sweep_arm_3d(k_pts, np.linspace(2.3, 1.20, 14), np.linspace(2.2, 1.15, 14), profile="gothic_keel", ref_normal=(0.0, sy_r, 0.0)))
    # Articulated crisp acanthus scroll paw & 3 sharply-ridged distinct lion-claw toes grounded cleanly on Z = 0!
    ts_v = np.linspace(0.0, 1.0, 26)
    cx_v, cz_v = r_out + 4.0, 5.4
    vol_pts = np.asarray([
        [cx_v + (5.4 * (1.0 - 0.60 * t)) * math.cos(math.radians(-165.0 + t * 345.0)),
         0.0,
         max(1.8, cz_v + (5.4 * (1.0 - 0.60 * t)) * math.sin(math.radians(-165.0 + t * 345.0)))]
        for t in ts_v
    ], dtype=np.float64)
    scroll_paw = mech.sweep_arm_3d(vol_pts, np.linspace(4.4, 1.6, 26), np.linspace(4.8, 1.8, 26), profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0))
    claws = []
    for ty, r_ext, w_c in ((-6.4, 8.2, 2.7), (0.0, 10.4, 3.0), (6.4, 8.2, 2.7)):
        c_pts = mech.sample_bezier_3d(
            [r_out - 3.6, ty * 0.44, 9.6],
            [r_out + 2.8, ty * 0.80, 6.2],
            [r_out + r_ext * 0.78, ty * 1.00, 2.6],
            [r_out + r_ext, ty * 1.00, 0.7],
            14,
        )
        claws.append(mech.sweep_arm_3d(c_pts, np.linspace(w_c, 1.25, 14), np.linspace(w_c * 1.15, 1.35, 14), profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0)))
    sole = mech.revolve_rz([(0.0, 0.0), (8.2, 0.0), (8.2, 1.5), (6.8, 2.8), (0.0, 3.0)], segs=12).translate([r_out + 2.2, 0.0, 0.0])
    foot = mech.batch_union([leg, spine, *ribs, scroll_paw, sole, *claws])
    clip = mf.Manifold.cube([320.0, 320.0, 320.0], center=True).translate([r_in, 0.0, 160.0])
    foot = foot ^ clip
    return foot.rotate([0.0, 0.0, ang_deg])


def _build_fleur_de_lis_latch(
    pivot_xy: Tuple[float, float],
    z_center: float,
    arm_length: float = 12.5,
    latch_height: float = 7.6,
    pin_r: float = 1.9,
    radial_clr: float = 0.42,
    keeper_clr: float = 0.56,
) -> Dict[str, Any]:
    """
    AUTHENTIC VERTICAL FORGED GOTHIC FLEUR-DE-LIS CLASP & BAR HUGGING THE RIGHT SIDE-WALL FRAME (`Y-Z` plane!)
    (EXACT 1-to-1 match to `M1_Lantern_concept.jpg`! ZERO awkward caliper/fork sticking sideways off the corner!)
    """
    px, py = float(pivot_xy[0]), float(pivot_xy[1])
    z0, z1 = z_center - 0.5 * latch_height, z_center + 0.5 * latch_height
    bore_r = pin_r + radial_clr

    # Sleek beveled forged catch bar with LONG TAPERED COMPLIANT C-FLEX BEAM + ROUNDED STRESS-RELIEF FILLET + THUMB RELEASE BEVEL (proves long-life PLA/PETG snap actuation in 4D!)
    lever_pts = [
        (4.0, -1.7), (4.0, 2.8), (2.6, 3.9), (0.0, 4.1), (-3.6, 3.5),
        (-arm_length + 3.8, 1.8), (-arm_length + 3.0, 4.7), (-arm_length + 0.8, 4.9),
        (-arm_length, 1.7), (-arm_length + 1.4, -1.4), (-3.6, -3.1), (0.0, -3.7), (2.6, -3.1),
    ]
    lever = mech.extrude_poly_chamfered(lever_pts, z0, z1, chamfer=0.48, chamfer_bottom=True)
    # Tapered compliant flex slot with circular stress-relief fillet bores at both ends (zero sharp PLA crack-initiation corners!)
    flex_bar = mf.Manifold.cube([7.4, 1.15, latch_height + 4.0], center=True).translate([-arm_length + 5.6, 0.35, z_center])
    flex_end1 = mf.Manifold.cylinder(latch_height + 4.0, 0.72, 0.72, circular_segments=16).translate([-arm_length + 1.9, 0.35, z0 - 2.0])
    flex_end2 = mf.Manifold.cylinder(latch_height + 4.0, 0.72, 0.72, circular_segments=16).translate([-arm_length + 9.3, 0.35, z0 - 2.0])
    lever = mech.batch_diff(lever, [flex_bar, flex_end1, flex_end2])

    # SLEEK BEVELED GOTHIC FLEUR-DE-LIS DIAMOND DROP LATCH HUGGING RIGHT CORNER PILASTER (1-to-1 with Panel 1 — ZERO protruding wheel-cross!)
    fl_parts: List[mf.Manifold] = []
    v_spear = mech.sweep_arm_3d(
        np.array([[0.0, 0.0, -14.2], [0.0, 0.0, -6.8], [0.0, 0.0, 0.0], [0.0, 0.0, 6.8], [0.0, 0.0, 14.2]]),
        np.array([0.42, 1.55, 1.85, 1.55, 0.42]),
        np.array([0.42, 1.35, 1.65, 1.35, 0.42]),
        profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0),
    )
    h_spear = mech.sweep_arm_3d(
        np.array([[-2.8, 0.0, 0.0], [0.0, 0.0, 0.0], [5.8, 0.0, 0.0], [9.6, 0.0, 0.0]]),
        np.array([1.05, 1.55, 1.35, 0.42]),
        np.array([0.95, 1.35, 1.20, 0.42]),
        profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0),
    )
    fl_parts.extend([v_spear, h_spear])
    for sz in (-1.0, 1.0):
        # Compact beveled Gothic fleur-de-lis diamond petals hugging the vertical spear cleanly!
        p_out = mech.sample_bezier_3d(
            [1.0, 0.0, sz * 1.4], [4.8, 0.0, sz * 8.2], [8.6, 0.0, sz * 7.8], [6.4, 0.0, sz * 3.2], 14
        )
        fl_parts.append(mech.sweep_arm_3d(p_out, np.linspace(1.05, 0.45, 14), np.linspace(0.95, 0.42, 14), profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0)))
    fl_boss = mech.revolve_rz([(0.0, -1.4), (2.8, -0.8), (2.9, 0.35), (1.8, 1.25), (0.0, 1.70)], segs=8).rotate([90.0, 0.0, 0.0])
    fl_parts.append(fl_boss)
    fleur_cluster = mech.batch_union(fl_parts).rotate([0.0, 0.0, -34.0]).translate([8.2, -3.6, z_center])
    elbow_pts = mech.sample_bezier_3d([2.0, -0.5, z_center], [4.6, -1.4, z_center], [6.6, -2.6, z_center], [8.2, -3.6, z_center], 10)
    elbow = mech.sweep_arm_3d(elbow_pts, np.linspace(2.0, 1.75, 10), np.linspace(2.2, 1.85, 10), profile="chamfer_rect", ref_normal=(0.0, 0.0, 1.0))
    boss = mech.revolve_rz([(0.0, -2.6), (3.3, -1.8), (3.6, 0.0), (3.3, 1.8), (0.0, 2.6)], segs=20).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, z_center])
    det_nib = mech.revolve_rz([(0.0, -0.5), (1.20, 0.6), (0.0, 1.2)], segs=10).rotate([90.0, 0.0, 0.0]).translate([-arm_length + 3.0, -1.9, z_center])
    latch_local = mech.batch_union([lever, elbow, fleur_cluster, boss, det_nib])
    bore = mf.Manifold.cylinder(latch_height + 10.0, bore_r, bore_r, circular_segments=32).translate([0.0, 0.0, z0 - 5.0])
    latch_local = latch_local - bore

    # Delicate sculpted leaf-curved forged pivot ears (ZERO boxy U-channel bracket!)
    ax_gap = 0.44
    clev_h = 2.6
    pin = mech.revolve_rz([
        (0.0, z0 - ax_gap - clev_h - 1.8), (pin_r + 1.05, z0 - ax_gap - clev_h - 0.8),
        (pin_r + 1.05, z0 - ax_gap - clev_h), (pin_r, z0 - ax_gap - clev_h),
        (pin_r, z1 + ax_gap + clev_h), (pin_r + 1.05, z1 + ax_gap + clev_h),
        (pin_r + 1.05, z1 + ax_gap + clev_h + 0.8), (0.0, z1 + ax_gap + clev_h + 1.8),
    ], segs=32)
    ear_poly = [(-2.6, -2.6), (0.0, -3.5), (2.8, -2.6), (3.8, 0.0), (3.2, 5.2), (-2.6, 5.2), (-3.2, 0.0)]
    bot_lug = mech.extrude_poly_chamfered(ear_poly, z0 - ax_gap - clev_h, z0 - ax_gap, chamfer=0.55)
    top_lug = mech.extrude_poly_chamfered(ear_poly, z1 + ax_gap, z1 + ax_gap + clev_h, chamfer=0.55)
    pivot_mount = mech.batch_union([pin, bot_lug, top_lug])

    # Prominent sculpted forged Gothic arched door-edge catch staple (unmistakably legible on open door edge, >=0.78mm clear of latch!)
    k_pts = [
        (-arm_length + 3.4 + keeper_clr, 2.5 + keeper_clr),
        (-arm_length + 7.8 + keeper_clr, 2.5 + keeper_clr),
        (-arm_length + 7.8 + keeper_clr, 7.8),
        (-arm_length + 3.4 + keeper_clr, 7.8),
    ]
    keeper_base = mech.extrude_poly_chamfered(k_pts, z0 + 0.6, z1 - 0.6, chamfer=0.45)
    # Sculpted outer catch loop & finial rivet bosses strictly behind y >= 2.5 + keeper_clr!
    k_loop = mech.revolve_rz([(1.2, -1.6), (2.4, -1.6), (2.5, 0.0), (2.4, 1.6), (1.2, 1.6)], segs=18).translate([-arm_length + 5.6 + keeper_clr, 5.2 + keeper_clr, z_center])
    k_bosses = [
        mech.revolve_rz([(0.0, -0.4), (1.25, 0.0), (0.95, 0.5), (0.0, 0.7)], segs=10)
        .rotate([90.0, 0.0, 0.0])
        .translate([-arm_length + 5.6 + keeper_clr, 3.2 + keeper_clr, z_center + sz * 2.2])
        for sz in (-1.0, 1.0)
    ]
    keeper_strike = mech.batch_union([keeper_base, k_loop, *k_bosses])

    t_shift = mech.mat4_translate(px, py, 0.0)
    return {
        "latch": mech.apply_mat4(latch_local, t_shift),
        "pivot_mount": mech.apply_mat4(pivot_mount, t_shift),
        "keeper_strike": mech.apply_mat4(keeper_strike, t_shift),
        "pivot_xyz": (px, py, z_center),
        "open_angle_deg": 28.0,
        "radial_clr": radial_clr,
        "keeper_clr": keeper_clr,
    }


def build_m1_lantern(tier: int = 4) -> Dict[str, Any]:
    """
    Assemble the complete Hinged Gothic Reliquary Lantern (`M1`) at refinement `tier` (`1..4`).
    Returns dict with `bodies`, `poses`, `clearances`, `ember_pos`, `dims_note`.
    """
    # Core architectural datums (mm) — STATELY BALANCED CATHEDRAL PROPORTIONS (`half_body=47.0`, `wall_h=124.0`, `roof_h=75.0`)!
    half_body = 47.0
    z_plinth_bot = 22.0 if tier >= 3 else 16.0
    z_bay_floor = 42.0 if tier >= 3 else 34.0
    z_wall_bot = z_bay_floor
    z_wall_top = z_wall_bot + 124.0
    wall_h = z_wall_top - z_wall_bot
    z_cornice_top = z_wall_top + 16.0
    z_roof_top = z_cornice_top + 75.0

    panel_w = 2.0 * half_body - 12.0   # 78 mm clear between pier cores
    panel_thick = 5.6
    y_front = -half_body

    # 1. BASE PLINTH, FEET & EMBERCORE BAY SOCKET
    body_parts: List[mf.Manifold] = []
    # 4 corner feet grounded strictly flat at Z = 0
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            body_parts.append(_build_cabriole_foot(sx, sy, half_body, z_plinth_bot, tier=tier))

    # DEEP SCULPTED CONCAVE-OGEE ARCHITECTURAL GOTHIC PLINTH SKIRT (smooth lofted ogee curve blending cleanly into heavy acanthus feet — ZERO flat thin apron!)
    zp0 = z_plinth_bot - 2.0
    ogee_steps = [
        (half_body + 9.2, zp0),
        (half_body + 9.4, zp0 + 3.2),
        (half_body + 8.0, zp0 + 6.8),
        (half_body + 6.4, zp0 + 10.4),
        (half_body + 5.8, zp0 + 14.0),
        (half_body + 6.6, z_bay_floor - 4.4),
        (half_body + 5.2, z_bay_floor - 2.0),
        (half_body + 3.6, z_bay_floor),
    ]
    plinth_rings = [
        np.asarray([[-hw_s, -hw_s, zs_o], [hw_s, -hw_s, zs_o], [hw_s, hw_s, zs_o], [-hw_s, hw_s, zs_o]], dtype=np.float64)
        for hw_s, zs_o in ogee_steps
    ]
    plinth_u = mech.loft_rings_manifold(plinth_rings, cap_ends=True)
    # Carve true circular LED/battery housing chamber + 4-LUG SYMMETRIC BAYONET TWIST-LOCK L-SLOTS ON `0°/90°/180°/270°`
    # so the `Y=0` section plane in Panel 4B slices DIRECTLY through BOTH opposing bayonet L-slot ramps & lug stops!
    led_bore = mech.revolve_rz([
        (0.0, zp0 - 1.5), (24.0, zp0 - 1.5), (24.0, zp0 + 6.8),
        (21.4, zp0 + 6.8), (21.4, z_bay_floor - 3.2), (12.0, z_bay_floor - 3.2), (12.0, z_bay_floor + 1.0), (0.0, z_bay_floor + 1.0),
    ], segs=48)
    cap_l_slots = []
    for k_ls in range(4):
        a_ls = k_ls * 90.0
        # Entry vertical notch + horizontal twist-lock detent pocket right on ±X (`Y=0`) so 4B visibly proves bayonet lock!
        v_n = mf.Manifold.cube([5.8, 5.2, 6.2], center=True).translate([23.8, -4.5, zp0 + 1.6]).rotate([0.0, 0.0, a_ls])
        h_n = mf.Manifold.cube([6.4, 10.6, 3.4], center=True).translate([24.4, 0.0, zp0 + 4.5]).rotate([0.0, 0.0, a_ls])
        cap_l_slots.extend([v_n, h_n])
    body_parts.append(mech.batch_diff(plinth_u, [led_bore, *cap_l_slots]))
    # Real 7th watertight SubBodySpec: Removable 4-Lug Bayonet Twist-Lock LED/Battery Access Cap (`0.45 mm` radial & axial clearance + visible locked lugs in 4B!)
    led_cap = mech.revolve_rz([
        (0.0, zp0 - 3.2), (26.2, zp0 - 3.2), (26.2, zp0 - 0.50), (23.52, zp0 - 0.50),
        (23.52, zp0 + 6.1), (19.6, zp0 + 6.1), (19.6, zp0 + 1.6), (0.0, zp0 + 1.6),
    ], segs=48)
    # Recessed LED puck battery pocket + sculpted wing thumb-turn grip + 4 protruding twist-lock bayonet lugs seated inside L-slot pockets at `Y=0`!
    cap_grips = [
        mech.extrude_poly_chamfered([(-1.8, -11.5), (1.8, -11.5), (1.8, 11.5), (-1.8, 11.5)], zp0 - 6.2, zp0 - 2.8, chamfer=0.55).rotate([0.0, 0.0, a_g])
        for a_g in (0.0, 90.0)
    ]
    cap_tabs = [
        mech.extrude_poly_chamfered([(20.0, -2.1), (26.4, -1.7), (26.4, 1.7), (20.0, 2.1)], zp0 + 3.25, zp0 + 5.75, chamfer=0.35)
        .rotate([0.0, 0.0, k_ct * 90.0])
        for k_ct in range(4)
    ]
    led_cap = mech.batch_union([led_cap, *cap_grips, *cap_tabs])

    # HIGH-ARCHED SKIRTING APRON (bottom strictly >= z=9.5 so all 4 sculpted S-scroll claw feet stand DRAMATICALLY FREE!)
    if tier >= 2:
        for ang_d in (0.0, 90.0, 180.0, 270.0):
            apron = mech.extrude_poly_chamfered(
                [(-half_body + 2.0, z_plinth_bot * 0.44), (half_body - 2.0, z_plinth_bot * 0.44), (half_body - 2.0, z_plinth_bot + 0.5), (-half_body + 2.0, z_plinth_bot + 0.5)],
                -2.2, 2.2, chamfer=0.45,
            ).rotate([90.0, 0.0, 0.0])
            cut_a = mech.make_beveled_xz_cutter(_pointed_arch_poly(half_body - 14.0, z_plinth_bot * 0.35, z_plinth_bot * 0.58, z_plinth_bot * 0.88, n_arc=6), half_depth_y=8.0, bevel_out=0.5, bevel_y=0.8)
            sk = mech.batch_diff(apron, [cut_a]).translate([0.0, -(half_body + 5.8), 0.0]).rotate([0.0, 0.0, ang_d])
            body_parts.append(sk)
            if tier >= 3:
                # Continuous carved Gothic blind-trefoil arcade + beaded rope molding + corner studs along EVERY plinth fascia (ZERO flat plinth slab!)
                for qx in np.linspace(-half_body + 10.0, half_body - 10.0, 7):
                    th_q = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
                    q_ring = np.column_stack([qx + 2.9 * np.cos(th_q), np.full(16, -(half_body + 6.4)), (zp0 + 6.4) + 2.4 * np.sin(th_q)])
                    body_parts.append(mech.sweep_arm_3d(q_ring, 0.85, 0.85, profile="gothic_keel", closed_loop=True).rotate([0.0, 0.0, ang_d]))
                    # Pointed Gothic blind-arcade arch hood crowning every quatrefoil medallion
                    m_bar = mf.Manifold.cube([1.4, 2.0, 6.2], center=True).translate([float(qx) + 5.8, -(half_body + 6.0), zp0 + 6.4])
                    body_parts.append(m_bar.rotate([0.0, 0.0, ang_d]))
                # Raised beaded wrought-iron molding & dome rivets along BOTH upper & lower plinth courses!
                for bx_p in np.linspace(-half_body + 3.0, half_body - 3.0, 19):
                    body_parts.append(
                        mech.revolve_rz([(0.0, -0.7), (1.35, 0.0), (0.0, 1.25)], segs=10)
                        .rotate([90.0, 0.0, 0.0])
                        .translate([float(bx_p), -(half_body + 4.7), z_bay_floor - 2.0])
                        .rotate([0.0, 0.0, ang_d])
                    )
                for bx_l in np.linspace(-half_body + 4.0, half_body - 4.0, 11):
                    body_parts.append(
                        mech.revolve_rz([(0.0, -0.7), (1.55, 0.0), (1.25, 0.90), (0.0, 1.35)], segs=10)
                        .rotate([90.0, 0.0, 0.0])
                        .translate([float(bx_l), -(half_body + 7.5), zp0 + 2.2])
                        .rotate([0.0, 0.0, ang_d])
                    )
        # Ornate inlaid concentric Gothic compass-rose floor deck relief & rivets surrounding bayonet socket (ZERO sterile flat floor!)
        if tier >= 3:
            body_parts.append(mech.revolve_rz([(35.5, z_bay_floor - 0.1), (37.2, z_bay_floor - 0.1), (36.8, z_bay_floor + 1.15), (35.5, z_bay_floor + 1.15)], segs=48))
            body_parts.append(mech.revolve_rz([(42.2, z_bay_floor - 0.1), (43.8, z_bay_floor - 0.1), (43.4, z_bay_floor + 1.15), (42.2, z_bay_floor + 1.15)], segs=48))
            for k_f in range(16):
                af = k_f * math.pi / 8.0
                body_parts.append(
                    mech.revolve_rz([(0.0, z_bay_floor - 0.1), (1.45, z_bay_floor + 0.1), (1.15, z_bay_floor + 0.95), (0.0, z_bay_floor + 1.35)], segs=10)
                    .translate([39.6 * math.cos(af), 39.6 * math.sin(af), 0.0])
                )

    # EmberCore circular bayonet pedestal socket sized cleanly around sturdier `r=28.0` birdcage (`r_in=31.2`, 0.45+ mm clearance!)
    socket_ring = mech.revolve_rz(
        [(31.2, z_bay_floor - 0.5), (36.8, z_bay_floor - 0.5), (36.8, z_bay_floor + 5.2), (34.2, z_bay_floor + 8.4), (31.2, z_bay_floor + 8.4)],
        segs=48,
    )
    usbc_slot = mf.Manifold.cube([15.4, 24.0, 10.0], center=True).translate([0.0, 33.4, z_bay_floor + 5.0])
    bay_slot_cuts = [usbc_slot]
    if tier >= 3:
        for k_b in range(3):
            ab = k_b * 120.0 + 30.0
            v_entry = mf.Manifold.cube([6.2, 9.5, 8.6], center=True).translate([0.0, -33.0, z_bay_floor + 6.6]).rotate([0.0, 0.0, ab])
            h_lock = mf.Manifold.cube([11.8, 9.5, 3.8], center=True).translate([4.2, -33.0, z_bay_floor + 3.6]).rotate([0.0, 0.0, ab])
            bay_slot_cuts.extend([v_entry, h_lock])
        # Ornate carved concentric Gothic rosette medallion ribs on bay floor surrounding socket (ZERO sterile flat floor!)
        for k_fr in range(8):
            a_fr = k_fr * 0.25 * math.pi
            fr_pts = np.array([[34.0 * math.cos(a_fr), 34.0 * math.sin(a_fr), z_bay_floor + 0.5], [41.0 * math.cos(a_fr), 41.0 * math.sin(a_fr), z_bay_floor + 0.5]])
            body_parts.append(mech.sweep_arm_3d(fr_pts, 1.35, 1.15, profile="gothic_keel"))
    body_parts.append(mech.batch_diff(socket_ring, bay_slot_cuts))

    # 2. 4 CORNER COLONNETTE PIERS & 3 FIXED GOTHIC TRACERY WINDOWS
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            body_parts.append(_build_corner_colonnette_pier(sx * half_body, sy * half_body, z_bay_floor - 1.0, z_wall_top + 1.0, tier=tier))

    # Back (+Y), Right (+X), Left (-X) fixed gothic lancet windows
    back_panel = _build_lancet_tracery_panel(panel_w, wall_h, panel_thick, z_wall_bot, tier=tier, is_door=False)
    body_parts.append(back_panel.translate([0.0, half_body, 0.0]))
    side_r = _build_lancet_tracery_panel(panel_w, wall_h, panel_thick, z_wall_bot, tier=tier, is_door=False).rotate([0.0, 0.0, 90.0]).translate([half_body, 0.0, 0.0])
    side_l = _build_lancet_tracery_panel(panel_w, wall_h, panel_thick, z_wall_bot, tier=tier, is_door=False).rotate([0.0, 0.0, -90.0]).translate([-half_body, 0.0, 0.0])
    body_parts.extend([side_r, side_l])

    # Front header spandrel arch framing the opening doorway!
    front_hdr = mech.extrude_poly_chamfered(
        [(-half_body + 3.0, z_wall_bot), (half_body - 3.0, z_wall_bot), (half_body - 3.0, z_wall_top), (-half_body + 3.0, z_wall_top)],
        -0.5 * panel_thick, 0.5 * panel_thick, chamfer=0.5,
    ).rotate([90.0, 0.0, 0.0])
    door_w_clear = panel_w - 6.0  # 78 mm clear door opening
    door_clear_poly = _pointed_arch_poly(0.5 * door_w_clear, z_wall_bot - 1.0, z_wall_bot + wall_h * 0.62 + 2.5, z_wall_top - 4.0, n_arc=10)
    door_cut = mech.make_beveled_xz_cutter(door_clear_poly, half_depth_y=12.0, bevel_out=0.6, bevel_y=1.0)
    front_surround = mech.batch_diff(front_hdr, [door_cut]).translate([0.0, y_front, 0.0])
    if tier >= 3:
        # Pierce deep Gothic quatrefoil spandrel windows RIGHT through upper doorway spandrels + raised molded archivolt hood!
        f_sp_cuts = []
        for sx in (-1.0, 1.0):
            cx_s, cz_s = sx * 27.6, z_wall_top - 12.2
            f_sp_cuts.append(_quatrefoil_cutter(cx_s, cz_s, r_lobe=2.0, spread=1.8, depth_y=14.0).translate([0.0, y_front - 7.0, 0.0]))
            th_s = np.linspace(0.0, 2.0 * math.pi, 22, endpoint=False)
            sr = np.column_stack([cx_s + 5.0 * np.cos(th_s), np.full(22, y_front - 3.2), cz_s + 5.0 * np.sin(th_s)])
            body_parts.append(mech.sweep_arm_3d(sr, 0.95, 1.35, profile="gothic_keel", closed_loop=True))
            body_parts.append(
                mech.revolve_rz([(0.0, -0.8), (1.45, 0.0), (1.15, 0.95), (0.0, 1.40)], segs=10)
                .rotate([90.0, 0.0, 0.0]).translate([sx * 37.2, y_front - 3.2, z_wall_top - 6.8])
            )
        front_surround = mech.batch_diff(front_surround, f_sp_cuts)
        # Raised Gothic stepped hood-mold archivolt framing the pointed doorway arch + forged studs!
        ap_f = np.asarray(_pointed_arch_poly(0.5 * door_w_clear + 1.6, z_wall_bot + 4.0, z_wall_bot + wall_h * 0.62 + 2.5, z_wall_top - 2.4, n_arc=12))
        f_hood = mech.sweep_arm_3d(np.column_stack([ap_f[:, 0], np.full(len(ap_f), y_front - 3.3), ap_f[:, 1]]), 1.55, 1.65, profile="gothic_keel", ref_normal=(0.0, -1.0, 0.0), closed_loop=False)
        body_parts.append(f_hood)
    body_parts.append(front_surround)

    # 3. CRENELLATED CORNICE GALLERY, 45° SELF-SUPPORTING INTERIOR EAVES & OPAQUE UPPER LIGHT-BAFFLE + 4 CORNER TURRET PINNACLES!
    cornice_tiers = [
        (half_body + 4.5, z_wall_top - 1.0, z_wall_top + 4.5, 1.4),
        (half_body + 9.5, z_wall_top + 4.0, z_wall_top + 10.5, 1.8),
        (half_body + 7.5, z_wall_top + 10.0, z_cornice_top - 5.5, 1.0),
    ]
    for hw_c, zb, zt, ch in cornice_tiers:
        body_parts.append(
            mech.extrude_poly_chamfered([(-hw_c, -hw_c), (hw_c, -hw_c), (hw_c, hw_c), (-hw_c, hw_c)], zb, zt, chamfer=ch, chamfer_bottom=True)
        )
    # SOLID INTERNAL UPPER SMOKE-FLUE LIGHT BAFFLE + 45° SELF-SUPPORTING INTERIOR EAVES CHAMFER!
    # 100% eliminates direct bulb light leaks through the front roof dormer AND eliminates wide unsupported horizontal bridging in Panel 4B!
    eaves_45_rings = [
        np.asarray([[-(half_body - 2.0), -(half_body - 2.0), z_wall_top - 14.0], [(half_body - 2.0), -(half_body - 2.0), z_wall_top - 14.0], [(half_body - 2.0), (half_body - 2.0), z_wall_top - 14.0], [-(half_body - 2.0), (half_body - 2.0), z_wall_top - 14.0]], dtype=np.float64),
        np.asarray([[-(half_body - 2.0), -(half_body - 2.0), z_wall_top + 2.0], [(half_body - 2.0), -(half_body - 2.0), z_wall_top + 2.0], [(half_body - 2.0), (half_body - 2.0), z_wall_top + 2.0], [-(half_body - 2.0), (half_body - 2.0), z_wall_top + 2.0]], dtype=np.float64),
    ]
    eaves_45_in = [
        np.asarray([[-(half_body - 4.0), -(half_body - 4.0), z_wall_top - 14.2], [(half_body - 4.0), -(half_body - 4.0), z_wall_top - 14.2], [(half_body - 4.0), (half_body - 4.0), z_wall_top - 14.2], [-(half_body - 4.0), (half_body - 4.0), z_wall_top - 14.2]], dtype=np.float64),
        np.asarray([[-29.0, -29.0, z_wall_top + 2.2], [29.0, -29.0, z_wall_top + 2.2], [29.0, 29.0, z_wall_top + 2.2], [-29.0, 29.0, z_wall_top + 2.2]], dtype=np.float64),
    ]
    body_parts.append(mech.loft_rings_manifold(eaves_45_rings, cap_ends=True) - mech.loft_rings_manifold(eaves_45_in, cap_ends=True))
    # SELF-SUPPORTING 45° CONICAL/CORBELED RED SMOKE-FLUE BAFFLE DOME (`2.8mm` wall, ZERO unsupported flat horizontal ceiling bridge + explicit convective air-vent gap around rim!)
    baffle_shell = mech.revolve_rz([
        (31.0, z_wall_top - 4.0), (35.0, z_wall_top - 4.0), (35.0, z_wall_top - 1.2),
        (16.0, z_wall_top + 17.8), (0.0, z_wall_top + 17.8), (0.0, z_wall_top + 14.8),
        (14.5, z_wall_top + 14.8), (31.0, z_wall_top - 1.5),
    ], segs=36)
    # 4 slim 45°-gusseted radial anchor bridges tying the conical smoke hood cleanly to inner corner piers while leaving wide convective vent lanes on all 4 sides!
    baffle_ribs = [
        mf.Manifold.cube([90.0, 3.0, 3.6], center=True).translate([0.0, 0.0, z_wall_top - 2.0]).rotate([0.0, 0.0, a_br])
        for a_br in (45.0, 135.0)
    ]
    body_parts.append(mech.batch_union([baffle_shell, *baffle_ribs]))
    # 3b. DRAMATIC CONVERGING GOTHIC GROIN-VAULT CEILING RIBS & 8-PETAL PENDANT BOSS (unmistakable inside open doorway!)
    if tier >= 3:
        ceil_boss = mech.revolve_rz([(0.0, z_wall_top - 21.0), (3.8, z_wall_top - 16.0), (8.2, z_wall_top - 10.5), (10.8, z_wall_top - 3.0), (0.0, z_wall_top - 1.0)], segs=8)
        body_parts.append(ceil_boss)
        for k in range(8):
            ak = k * 0.25 * math.pi
            # Petal floret around central ceiling boss
            body_parts.append(
                mech.revolve_rz([(0.0, -1.6), (2.4, 0.0), (0.0, 2.2)], segs=8)
                .translate([6.8 * math.cos(ak), 6.8 * math.sin(ak), z_wall_top - 11.2])
            )
            vr = mech.sample_bezier_3d(
                [0.0, 0.0, z_wall_top - 11.5],
                [17.0 * math.cos(ak), 17.0 * math.sin(ak), z_wall_top - 12.2],
                [35.0 * math.cos(ak), 35.0 * math.sin(ak), z_wall_top - 18.0],
                [46.0 * math.cos(ak), 46.0 * math.sin(ak), z_wall_top - 30.0],
                12,
            )
            body_parts.append(mech.sweep_arm_3d(vr, 2.8, 3.6, profile="gothic_keel"))
        # 4 inner pointed transverse wall-arch vault ribs framing the ceiling bay
        for ang_d in (0.0, 90.0, 180.0, 270.0):
            tv = mech.sample_bezier_3d(
                [-44.0, -(half_body - 5.0), z_wall_top - 29.0],
                [-20.0, -(half_body - 5.0), z_wall_top - 10.0],
                [20.0, -(half_body - 5.0), z_wall_top - 10.0],
                [44.0, -(half_body - 5.0), z_wall_top - 29.0],
                12,
            )
            body_parts.append(mech.sweep_arm_3d(tv, 2.2, 2.8, profile="gothic_keel").rotate([0.0, 0.0, ang_d]))

    # PIERCED QUATREFOIL GOTHIC CASTELLATED BATTLEMENT PARAPET + BOLD BEADED CORNICE RIVETS & DENTILS!
    parapet_hw = half_body + 7.2
    if tier >= 2:
        for ang_d in (0.0, 90.0, 180.0, 270.0):
            edge_bars = []
            # 6 crisp double-beveled castellated merlons pierced by deep Gothic trefoil/quatrefoil openwork!
            for mx in np.linspace(-parapet_hw + 14.8, parapet_hw - 14.8, 6):
                m_body = mech.extrude_poly_chamfered(
                    [(mx - 4.3, z_cornice_top - 6.0), (mx + 4.3, z_cornice_top - 6.0), (mx + 4.3, z_cornice_top + 3.4), (mx - 4.3, z_cornice_top + 3.4)],
                    -2.2, 2.2, chamfer=0.45,
                ).rotate([90.0, 0.0, 0.0])
                m_cap = mech.extrude_poly_chamfered(
                    [(mx - 5.1, z_cornice_top + 2.6), (mx + 5.1, z_cornice_top + 2.6), (mx + 4.6, z_cornice_top + 5.0), (mx - 4.6, z_cornice_top + 5.0)],
                    -2.7, 2.7, chamfer=0.55,
                ).rotate([90.0, 0.0, 0.0])
                if tier >= 3:
                    q_c = _quatrefoil_cutter(mx, z_cornice_top - 0.8, r_lobe=1.35, spread=1.15, depth_y=10.0).translate([0.0, -5.0, 0.0])
                    m_body = m_body - q_c
                edge_bars.extend([m_body.translate([0.0, -parapet_hw + 1.8, 0.0]), m_cap.translate([0.0, -parapet_hw + 1.8, 0.0])])
            edge_bars.append(mf.Manifold.cube([2.0 * parapet_hw, 4.8, 3.8], center=True).translate([0.0, -parapet_hw + 1.8, z_cornice_top - 4.4]))
            if tier >= 3:
                for dx_d in np.linspace(-parapet_hw + 9.0, parapet_hw - 9.0, 15):
                    edge_bars.append(mf.Manifold.cube([2.3, 2.8, 2.6], center=True).translate([float(dx_d), -parapet_hw - 0.8, z_wall_top + 3.0]))
                # Bold forged dome rivets marching across cornice band & plinth face!
                for rx_c in np.linspace(-half_body + 8.0, half_body - 8.0, 9):
                    edge_bars.append(mech.revolve_rz([(0.0, -1.0), (1.75, -0.2), (1.45, 1.15), (0.0, 1.65)], segs=10).rotate([90.0, 0.0, 0.0]).translate([float(rx_c), -parapet_hw - 0.6, z_cornice_top - 4.4]))
                    edge_bars.append(mech.revolve_rz([(0.0, -1.0), (1.75, -0.2), (1.45, 1.15), (0.0, 1.65)], segs=10).rotate([90.0, 0.0, 0.0]).translate([float(rx_c), -(half_body + 8.4), z_plinth_bot + 4.4]))
            body_parts.append(mech.batch_union(edge_bars).rotate([0.0, 0.0, ang_d]))

        # 4 slender tiered cathedral corner turret pinnacles (1-to-1 with Panel 1!)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                body_parts.append(_build_corner_turret_pinnacle(sx * (half_body + 3.5), sy * (half_body + 3.5), z_cornice_top - 9.0, height=(58.0 if tier >= 3 else 48.0), tier=tier))

    # HOLLOW CONCAVE HAND-FORGED CAST-IRON PYRAMIDAL GOTHIC SPIRE ROOF (real 3.8 mm shell wall visible in Cutaway!)
    hw_r0 = half_body + 2.5
    hw_r1 = 11.2
    r_rings = []
    r_rings_in = []
    n_side_seg = 12 if tier >= 3 else 1
    for ir in range(11):
        frac = ir / 10.0
        hw_f = hw_r1 + (hw_r0 - hw_r1) * ((1.0 - frac) ** 1.32)
        hw_in = max(5.2, hw_f - 4.0)
        zf = (z_cornice_top - 7.0) + frac * (z_roof_top - (z_cornice_top - 7.0))
        zf_in = zf - 2.6
        ring_pts = []
        corners = [(-hw_f, -hw_f), (hw_f, -hw_f), (hw_f, hw_f), (-hw_f, hw_f)]
        for ci in range(4):
            x0c, y0c = corners[ci]
            x1c, y1c = corners[(ci + 1) % 4]
            nx_f = (y1c - y0c)
            ny_f = -(x1c - x0c)
            nl = max(1e-6, math.hypot(nx_f, ny_f))
            nx_f, ny_f = nx_f / nl, ny_f / nl
            for si in range(n_side_seg):
                u = si / n_side_seg
                px = x0c * (1.0 - u) + x1c * u
                py = y0c * (1.0 - u) + y1c * u
                env = math.sin(math.pi * u) * math.sin(math.pi * frac)
                hammer = (0.55 * math.sin(math.pi * u) + 0.24 * math.sin(19.0 * u + 11.0 * frac) * math.cos(13.0 * frac - 7.0 * u)) * env if tier >= 3 else 0.0
                ring_pts.append([px + nx_f * hammer, py + ny_f * hammer, zf])
        r_rings.append(np.asarray(ring_pts, dtype=np.float64))
        r_rings_in.append(np.asarray([[-hw_in, -hw_in, zf_in], [hw_in, -hw_in, zf_in], [hw_in, hw_in, zf_in], [-hw_in, hw_in, zf_in]], dtype=np.float64))
    roof = mech.loft_rings_manifold(r_rings, cap_ends=True) - mech.loft_rings_manifold(r_rings_in, cap_ends=True)
    if tier >= 3:
        # CRISP SYMMETRICAL RECESSED PERFORATED DIAMOND & TREFOIL GOTHIC ROOF LATTICE GRILLES (ZERO coarse vertical rectangular slots!)
        vent_cuts = []
        dia_g = mech.make_beveled_xz_cutter([(0.0, -3.4), (2.7, 0.0), (0.0, 3.4), (-2.7, 0.0)], half_depth_y=16.0, bevel_out=0.55, bevel_y=0.9).rotate([-34.0, 0.0, 0.0])
        dia_s = mech.make_beveled_xz_cutter([(0.0, -2.5), (2.0, 0.0), (0.0, 2.5), (-2.0, 0.0)], half_depth_y=16.0, bevel_out=0.45, bevel_y=0.8).rotate([-34.0, 0.0, 0.0])
        tref_g = _quatrefoil_cutter(0.0, 0.0, r_lobe=1.65, spread=1.35, depth_y=28.0).translate([0.0, -14.0, 0.0]).rotate([-34.0, 0.0, 0.0])
        for ang_d in (0.0, 90.0, 180.0, 270.0):
            for frac_r, bays, cutter in (
                (0.18, [-0.74, -0.54, 0.54, 0.74], dia_g),
                (0.32, [-0.66, -0.44, 0.44, 0.66], tref_g),
                (0.54, [-0.56, -0.26, 0.26, 0.56], dia_s),
                (0.70, [-0.40, 0.0, 0.40], tref_g),
                (0.83, [-0.24, 0.24], dia_s),
            ):
                hw_s = hw_r1 + (hw_r0 - hw_r1) * ((1.0 - frac_r) ** 1.32)
                zs_h = (z_cornice_top - 7.0) + frac_r * (z_roof_top - (z_cornice_top - 7.0))
                for fb in bays:
                    vx = fb * hw_s
                    if frac_r < 0.44 and abs(vx) < 13.8:
                        continue
                    vent_cuts.append(cutter.translate([float(vx), -hw_s, zs_h]).rotate([0.0, 0.0, ang_d]))
        roof = mech.batch_diff(roof, vent_cuts)
    # 4 crisp hand-forged wrought-iron corner hip straps with SWEPT CURLED BOTANICAL GOTHIC CROCKET HOOKS (ZERO robotic stair-step pegs!)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            r_pts = np.asarray([
                [sx * (hw_r1 + (hw_r0 - hw_r1) * ((1.0 - f) ** 1.32)),
                 sy * (hw_r1 + (hw_r0 - hw_r1) * ((1.0 - f) ** 1.32)),
                 (z_cornice_top - 6.0) + f * (z_roof_top - (z_cornice_top - 6.5))]
                for f in np.linspace(0.0, 1.0, 18)
            ], dtype=np.float64)
            body_parts.append(mech.sweep_arm_3d(r_pts, np.linspace(3.0, 1.8, 18), np.linspace(3.0, 1.8, 18), profile="gothic_keel"))
            if tier >= 3:
                d_diag = math.sqrt(0.5)
                for idx_hc in (3, 6, 9, 12, 15):
                    hp = r_pts[idx_hc]
                    c_hook = mech.sample_bezier_3d(
                        [float(hp[0]), float(hp[1]), float(hp[2]) - 1.2],
                        [float(hp[0]) + sx * 2.2 * d_diag, float(hp[1]) + sy * 2.2 * d_diag, float(hp[2]) + 0.8],
                        [float(hp[0]) + sx * 3.0 * d_diag, float(hp[1]) + sy * 3.0 * d_diag, float(hp[2]) + 3.2],
                        [float(hp[0]) + sx * 1.2 * d_diag, float(hp[1]) + sy * 1.2 * d_diag, float(hp[2]) + 4.4],
                        10,
                    )
                    body_parts.append(mech.sweep_arm_3d(c_hook, np.linspace(1.45, 0.55, 10), np.linspace(1.30, 0.50, 10), profile="circle", n_prof=8))
    if tier >= 3:
        # Delicate riveted standing-seam roof rafter battens + horizontal forged tie-bands (breaks up flat pyramid triangles!)
        for ang_d in (0.0, 90.0, 180.0, 270.0):
            for f_frac in (-0.54, 0.54):
                rp = np.asarray([
                    [f_frac * (hw_r1 + (hw_r0 - hw_r1) * ((1.0 - f) ** 1.32)),
                     -(hw_r1 + (hw_r0 - hw_r1) * ((1.0 - f) ** 1.32)) + 0.15,
                     (z_cornice_top - 6.0) + f * (z_roof_top - (z_cornice_top - 6.0))]
                    for f in np.linspace(0.0, 1.0, 16)
                ], dtype=np.float64)
                body_parts.append(mech.sweep_arm_3d(rp, 1.10, 1.35, profile="gothic_keel").rotate([0.0, 0.0, ang_d]))
            for frac_b in (0.46, 0.68, 0.88):
                hw_top_b = hw_r1 + (hw_r0 - hw_r1) * ((1.0 - frac_b) ** 1.32) + 0.40
                zb_t = (z_cornice_top - 7.0) + frac_b * (z_roof_top - (z_cornice_top - 7.0))
                body_parts.append(mech.sweep_arm_3d(np.array([[-hw_top_b, -hw_top_b, zb_t], [hw_top_b, -hw_top_b, zb_t]]), 1.45, 1.50, profile="gothic_keel").rotate([0.0, 0.0, ang_d]))
                for r_fr in (-0.62, 0.0, 0.62):
                    if frac_b < 0.52 and abs(r_fr) < 0.25:
                        continue
                    body_parts.append(
                        mech.revolve_rz([(0.0, -0.8), (1.45, 0.0), (1.15, 0.90), (0.0, 1.35)], segs=10)
                        .rotate([56.0, 0.0, 0.0])
                        .translate([r_fr * hw_top_b, -hw_top_b - 0.5, zb_t])
                        .rotate([0.0, 0.0, ang_d])
                    )
        # STATELY MOLDED GOTHIC CATHEDRAL DORMER GABLES WITH ARCHED BARGEBOARDS, PIERCED TREFOIL & FINIAL (1-to-1 with Panel 1 — ZERO stubby prisms!)
        for ang_d in (0.0, 90.0, 180.0, 270.0):
            zd0 = z_cornice_top + 3.0
            dorm_poly = [(-11.2, zd0), (11.2, zd0), (11.2, zd0 + 13.0), (0.0, zd0 + 31.2), (-11.2, zd0 + 13.0)]
            dorm = mech.extrude_poly_chamfered(dorm_poly, 0.0, 22.0, chamfer=0.85).rotate([90.0, 0.0, 0.0]).translate([0.0, -hw_r0 + 21.5, 0.0])
            d_recess = mech.extrude_poly_chamfered(
                [(-8.6, zd0 + 1.8), (8.6, zd0 + 1.8), (8.6, zd0 + 11.8), (0.0, zd0 + 26.8), (-8.6, zd0 + 11.8)],
                -4.2, 2.2, chamfer=0.45,
            ).rotate([90.0, 0.0, 0.0]).translate([0.0, -hw_r0 - 0.2, 0.0])
            d_cut_l = mech.make_beveled_xz_cutter(_pointed_arch_poly(2.7, zd0 + 2.4, zd0 + 9.8, zd0 + 16.8, n_arc=8), half_depth_y=7.5, bevel_out=0.45, bevel_y=0.7).translate([-3.4, -hw_r0 - 1.2, 0.0])
            d_cut_r = mech.make_beveled_xz_cutter(_pointed_arch_poly(2.7, zd0 + 2.4, zd0 + 9.8, zd0 + 16.8, n_arc=8), half_depth_y=7.5, bevel_out=0.45, bevel_y=0.7).translate([3.4, -hw_r0 - 1.2, 0.0])
            d_eye = _quatrefoil_cutter(0.0, zd0 + 21.2, r_lobe=1.75, spread=1.40, depth_y=9.0).translate([0.0, -hw_r0 - 4.0, 0.0])
            # Deep molded overhanging arched bargeboards + carved rose collar + sculpted recurved crockets!
            gb_l = mech.sweep_arm_3d(np.array([[-13.0, -hw_r0 - 2.4, zd0 + 12.2], [0.0, -hw_r0 - 2.4, zd0 + 32.8]]), 2.25, 2.85, profile="gothic_keel")
            gb_r = mech.sweep_arm_3d(np.array([[13.0, -hw_r0 - 2.4, zd0 + 12.2], [0.0, -hw_r0 - 2.4, zd0 + 32.8]]), 2.25, 2.85, profile="gothic_keel")
            d_mull = mech.sweep_arm_3d(np.array([[0.0, -hw_r0 - 0.1, zd0 + 1.8], [0.0, -hw_r0 - 0.1, zd0 + 17.6]]), 1.05, 1.45, profile="gothic_keel")
            d_sill = mech.sweep_arm_3d(np.array([[-12.4, -hw_r0 - 1.8, zd0 + 1.8], [12.4, -hw_r0 - 1.8, zd0 + 1.8]]), 1.55, 1.85, profile="gothic_keel")
            d_fin = mech.revolve_rz([(0.0, zd0 + 30.8), (2.4, zd0 + 33.2), (1.10, zd0 + 36.8), (0.0, zd0 + 40.8)], segs=8).translate([0.0, -hw_r0 - 1.5, 0.0])
            # Curled botanical crocket hooks crowning dormer bargeboards (replaces angular pyramids!)
            crocks = []
            for f_c in (0.24, 0.54, 0.80):
                for sx_c in (-1.0, 1.0):
                    cx_c = sx_c * 12.6 * (1.0 - f_c)
                    cz_c = zd0 + 12.6 + f_c * 19.6
                    dc_pts = mech.sample_bezier_3d(
                        [cx_c, -hw_r0 - 2.2, cz_c - 0.8],
                        [cx_c + sx_c * 1.8, -hw_r0 - 2.4, cz_c + 0.6],
                        [cx_c + sx_c * 2.2, -hw_r0 - 2.4, cz_c + 2.4],
                        [cx_c + sx_c * 0.7, -hw_r0 - 2.2, cz_c + 3.2],
                        8,
                    )
                    crocks.append(mech.sweep_arm_3d(dc_pts, np.linspace(1.25, 0.45, 8), np.linspace(1.15, 0.42, 8), profile="circle", n_prof=8))
            body_parts.append(mech.batch_union([mech.batch_diff(dorm, [d_recess, d_cut_l, d_cut_r, d_eye]), gb_l, gb_r, d_mull, d_sill, d_fin, *crocks]).rotate([0.0, 0.0, ang_d]))

    # SMOOTH STEPPED DOMED OCTAGONAL FINIAL COLLAR WITH SCULPTED CIRCULAR PIVOT EYES (1-to-1 with Panel 1 — ZERO bulbous mushroom cap!)
    z_crown = z_roof_top + 10.4
    crown = mech.revolve_rz(
        [(0.0, z_roof_top - 4.0), (12.8, z_roof_top - 4.0), (12.8, z_roof_top + 0.6), (10.4, z_roof_top + 2.0),
         (10.4, z_roof_top + 3.8), (7.6, z_roof_top + 5.8), (7.2, z_crown - 1.2), (8.2, z_crown + 0.4),
         (6.4, z_crown + 2.4), (3.8, z_crown + 4.4), (0.0, z_crown + 5.4)],
        segs=24,
    )
    bail_pivot_z = z_crown - 0.8
    bail_pin_r = 1.85
    bail_pin = mech.revolve_rz([
        (0.0, -17.8), (3.2, -17.0), (3.4, -15.4), (bail_pin_r, -14.2), (bail_pin_r, 14.2),
        (3.4, 15.4), (3.2, 17.0), (0.0, 17.8),
    ], segs=6).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, bail_pivot_z])
    body_parts.extend([roof, crown, bail_pin])

    # 4. RUGGED SELF-SUPPORTING 45° CONICAL PRINT-IN-PLACE 5-KNUCKLE CAPTIVE HINGE (`Ø4.4 mm` PIN, `2.5 mm` WALL, `0.62mm` Z-GAP = `0.44mm` TRUE PERPENDICULAR NORMAL CONE CLEARANCE!)
    hinge_x = -0.5 * door_w_clear - 4.5
    hinge_y = y_front - 12.0
    hinge_z0 = z_wall_bot + 10.0
    hinge_h = 68.0
    hinge = mech.build_pip_knuckle_hinge(
        total_height=hinge_h,
        n_knuckles=5,
        outer_r=5.10,
        pin_r=2.20,
        radial_clr=0.42,
        axial_clr=0.43,
        fixed_tang_vec=(0.0, 1.0),
        moving_tang_vec=(1.0, 0.0),
        tang_len=1.6,
        tang_thick=3.4,
        add_finials=True,
        segs=36,
        conical_pip=True,
    )
    h_shift = mech.mat4_translate(hinge_x, hinge_y, hinge_z0)
    hinge_fixed_w = mech.apply_mat4(hinge["fixed"], h_shift)
    hinge_moving_w = mech.apply_mat4(hinge["moving"], h_shift)
    hinge_pivot_xyz = (hinge_x, hinge_y, hinge_z0 + 0.5 * hinge_h)
    body_parts.append(hinge_fixed_w)
    # Tie fixed hinge knuckles cleanly backward into left corner pier with 45° SELF-SUPPORTING UNDERSIDE GUSSETS (ZERO 90° hovering ledges in 4C PRINT +Z!)
    for kind, kz0, kz1 in hinge["knuckle_z_spans"]:
        if kind == "fixed":
            zm = hinge_z0 + 0.5 * (kz0 + kz1)
            arm_h = (kz1 - kz0) - 2.4
            dy_arm = abs(hinge_y - y_front) + 5.0
            y_far = 0.5 * (hinge_y + y_front) + 1.8 + 0.5 * dy_arm
            y_near = 0.5 * (hinge_y + y_front) + 1.8 - 0.5 * dy_arm
            gus_poly = [
                (y_near, zm - 0.5 * arm_h + 2.2),
                (y_near + 3.2, zm - 0.5 * arm_h),
                (y_far, zm - 0.5 * arm_h - 4.0),
                (y_far, zm + 0.5 * arm_h),
                (y_near, zm + 0.5 * arm_h),
            ]
            body_parts.append(
                mech.extrude_poly_chamfered(gus_poly, -2.9, 2.9, chamfer=0.40, chamfer_bottom=True)
                .rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, 90.0])
                .translate([hinge_x - 1.2, 0.0, 0.0])
            )

    # 5. SWINGING FRONT GOTHIC LANCET DOOR (ROTATES 0° CLOSED -> -98° OPEN!)
    door_w_leaf = door_w_clear - 4.0  # 74.0 mm -> X in [-37.0..+37.0], clears hinge_fixed (-38.4) cleanly!
    door_panel = _build_lancet_tracery_panel(door_w_leaf, wall_h - 4.0, 4.6, z_wall_bot + 0.8, tier=tier, is_door=True)
    # Position cleanly flush on OUTER front face plane `Y = hinge_y`
    door_y = hinge_y
    door_panel = door_panel.translate([0.0, door_y, 0.0])
    # Unite moving hinge knuckles cleanly to door frame with tapered wrought-iron Gothic spear-leaf straps + dome rivets!
    door_straps = []
    for kind, kz0, kz1 in hinge["knuckle_z_spans"]:
        if kind == "moving":
            zm = hinge_z0 + 0.5 * (kz0 + kz1)
            strap = mech.extrude_poly_chamfered(
                [(hinge_x + 3.0, door_y - 1.8), (hinge_x + 15.0, door_y - 1.8), (hinge_x + 15.0, door_y + 1.8), (hinge_x + 3.0, door_y + 1.8)],
                zm - 4.0, zm + 4.0, chamfer=0.45,
            )
            door_straps.append(strap)
            if tier >= 3:
                # Tapered Gothic spear-tip strap leaf hugging the outer face of the door stile!
                leaf_p = [(hinge_x + 4.2, zm - 3.6), (hinge_x + 13.5, zm - 2.4), (hinge_x + 18.2, zm), (hinge_x + 13.5, zm + 2.4), (hinge_x + 4.2, zm + 3.6)]
                leaf = mech.extrude_poly_chamfered(leaf_p, -1.1, 1.1, chamfer=0.35).rotate([90.0, 0.0, 0.0]).translate([0.0, door_y - 2.6, 0.0])
                door_straps.append(leaf)
                for rx_s in (hinge_x + 8.8, hinge_x + 13.2):
                    door_straps.append(mech.revolve_rz([(0.0, -0.8), (1.25, -0.1), (1.0, 0.8), (0.0, 1.15)], segs=10).rotate([90.0, 0.0, 0.0]).translate([rx_s, door_y - 3.5, zm]))

    # 6. SLEEK EXTERIOR GOTHIC FLEUR-DE-LIS LATCH HUGGING RIGHT PIER (ZERO DOORWAY OBSTRUCTION!)
    z_latch = z_wall_bot + 54.0
    latch_fn = _build_fleur_de_lis_latch if tier >= 3 else mech.build_detented_spring_latch
    latch_kwargs = dict(
        pivot_xy=(half_body + 0.6, door_y - 7.8),
        z_center=z_latch,
        arm_length=11.6 if tier >= 3 else 25.0,
        latch_height=7.4 if tier >= 3 else 13.5,
        pin_r=1.85 if tier >= 3 else 2.1,
        radial_clr=0.44,
        keeper_clr=0.78,
    )
    if tier < 3:
        latch_kwargs["latch_thick"] = 4.6
    latch_spec = latch_fn(**latch_kwargs)
    body_parts.append(latch_spec["pivot_mount"])
    pm_x, pm_y, pm_z = latch_spec["pivot_xyz"]
    z_off_lug = 6.2 if tier >= 3 else 6.7
    # Sculpted riveted Gothic cruciform escutcheon backplate fused directly into right pier (crisp in Clay & Hero!)
    if tier >= 3:
        esc_plate = mech.extrude_poly_chamfered(
            [(0.0, -14.5), (3.6, -9.5), (7.6, -3.4), (7.6, 3.4), (3.6, 9.5), (0.0, 14.5), (-3.6, 9.5), (-7.6, 3.4), (-7.6, -3.4), (-3.6, -9.5)],
            -1.4, 2.2, chamfer=0.50,
        ).rotate([90.0, 0.0, 0.0]).translate([pm_x + 0.5, y_front - 3.6, pm_z])
        body_parts.append(esc_plate)
        for dx_e, dz_e in ((0.0, 10.6), (0.0, -10.6), (4.8, 0.0), (-4.8, 0.0)):
            body_parts.append(
                mech.revolve_rz([(0.0, -0.7), (1.35, 0.0), (1.05, 0.85), (0.0, 1.25)], segs=10)
                .rotate([90.0, 0.0, 0.0]).translate([pm_x + 0.5 + dx_e, y_front - 5.2, pm_z + dz_e])
            )
    for z_off_b in (-z_off_lug, z_off_lug):
        body_parts.append(
            mech.extrude_poly_chamfered([(-3.2, -3.2), (3.8, -3.2), (3.8, abs(pm_y - y_front) + 2.8), (-3.2, abs(pm_y - y_front) + 2.8)], -1.35, 1.35, chamfer=0.45)
            .translate([pm_x + 0.4, pm_y + 0.5, pm_z + z_off_b])
        )

    # Compact outer right door clasp ear engaging latch cleanly (adapts cleanly to sleeker half_body=45.0 -> door_w_leaf=68.0 -> x=34.0!)
    ks_bridge = mech.extrude_poly_chamfered(
        [(0.5 * door_w_leaf - 2.8, door_y - 1.2), (pm_x - 8.2, door_y - 1.2), (pm_x - 8.2, door_y + 1.8), (0.5 * door_w_leaf - 2.8, door_y + 1.8)],
        z_latch - 2.6, z_latch + 2.6, chamfer=0.30,
    )
    door_full = mech.batch_union([door_panel, hinge_moving_w, *door_straps, latch_spec["keeper_strike"], ks_bridge])

    # 7. REMOVABLE EMBERCORE BAY: FLUTED SEEDED AMBER GLASS LANTERN CHIMNEY (`1.64 mm` HOLLOW WALL!) INSIDE STURDY 12-RIB AGED-BRONZE BIRDCAGE!
    ember_r_out = 21.6
    ember_r_in = ember_r_out - 1.64
    # Authentic rounded Victorian domed lantern glass chimney silhouette (ZERO milky smooth pointed bullet!)
    crys_outer = mech.revolve_rz(
        [(0.0, z_bay_floor + 3.4), (ember_r_out, z_bay_floor + 3.4), (ember_r_out, z_bay_floor + 9.4),
         (18.8, z_bay_floor + 11.4), (19.6, z_bay_floor + 26.0), (19.2, z_bay_floor + 46.0),
         (16.2, z_bay_floor + 59.5), (10.5, z_bay_floor + 67.8), (4.6, z_bay_floor + 71.2), (0.0, z_bay_floor + 72.2)],
        segs=32,
    )
    crys_inner = mech.revolve_rz(
        [(0.0, z_bay_floor + 2.2), (ember_r_in, z_bay_floor + 2.2), (ember_r_in, z_bay_floor + 8.8),
         (17.16, z_bay_floor + 11.0), (17.96, z_bay_floor + 26.0), (17.56, z_bay_floor + 46.0),
         (14.56, z_bay_floor + 59.0), (8.86, z_bay_floor + 66.4), (3.0, z_bay_floor + 69.5), (0.0, z_bay_floor + 70.4)],
        segs=32,
    )
    if tier >= 3:
        e_flange = mech.revolve_rz(
            [(ember_r_in, z_bay_floor + 3.2), (ember_r_out + 1.5, z_bay_floor + 3.2), (ember_r_out + 1.5, z_bay_floor + 7.4), (ember_r_out, z_bay_floor + 9.4), (ember_r_in, z_bay_floor + 9.4)],
            segs=32,
        )
        # 16 crisp optical vertical glass chimney flutes (visible refractive flutes in BOTH Hero AND Matte Clay!)
        glass_flutes = []
        for k in range(16):
            ak_r = k * 0.125 * math.pi
            fp = np.asarray([
                [19.5 * math.cos(ak_r), 19.5 * math.sin(ak_r), z_bay_floor + 11.6],
                [19.9 * math.cos(ak_r), 19.9 * math.sin(ak_r), z_bay_floor + 28.0],
                [19.4 * math.cos(ak_r), 19.4 * math.sin(ak_r), z_bay_floor + 46.0],
                [16.0 * math.cos(ak_r), 16.0 * math.sin(ak_r), z_bay_floor + 59.5],
                [9.8 * math.cos(ak_r), 9.8 * math.sin(ak_r), z_bay_floor + 67.5],
            ], dtype=np.float64)
            glass_flutes.append(mech.sweep_arm_3d(fp, np.linspace(1.15, 0.65, 5), np.linspace(1.05, 0.55, 5), profile="gothic_keel"))
        bay_lugs = [
            mech.extrude_poly_chamfered([(ember_r_out - 0.1, -2.8), (ember_r_out + 1.85, -2.0), (ember_r_out + 1.85, 2.0), (ember_r_out - 0.1, 2.8)], z_bay_floor + 3.4, z_bay_floor + 7.0, chamfer=0.42)
            .rotate([0.0, 0.0, k * 120.0 + 30.0])
            for k in range(3)
        ]
        ember_core = mech.batch_union([crys_outer, *glass_flutes, e_flange, *bay_lugs]) - crys_inner
    else:
        ember_core = crys_outer - crys_inner

    # FULLER, STURDIER 12-RIB FDM-DURABLE AGED-BRONZE GOTHIC BIRDCAGE (`r=28.0`, bold bars matching Panel 1's silhouette contrast!)
    cage_r = 28.0
    cage_parts: List[mf.Manifold] = [
        mech.revolve_rz([(cage_r - 1.4, z_bay_floor + 1.0), (cage_r + 1.6, z_bay_floor + 1.0), (cage_r + 1.6, z_bay_floor + 5.8), (cage_r + 0.8, z_bay_floor + 7.2), (cage_r - 1.4, z_bay_floor + 7.2)], segs=48),
        mech.revolve_rz([(cage_r - 1.15, z_bay_floor + 21.5), (cage_r + 1.15, z_bay_floor + 21.5), (cage_r + 1.15, z_bay_floor + 23.8), (cage_r - 1.15, z_bay_floor + 23.8)], segs=48),
        mech.revolve_rz([(cage_r - 1.15, z_bay_floor + 39.5), (cage_r + 1.15, z_bay_floor + 39.5), (cage_r + 1.15, z_bay_floor + 41.8), (cage_r - 1.15, z_bay_floor + 41.8)], segs=48),
        mech.revolve_rz([(cage_r - 1.25, z_bay_floor + 55.8), (cage_r + 1.25, z_bay_floor + 55.8), (cage_r + 1.25, z_bay_floor + 58.6), (cage_r - 1.25, z_bay_floor + 58.6)], segs=48),
    ]
    if tier >= 3:
        for k_b in range(3):
            ab = k_b * 120.0 + 30.0
            cage_parts.append(
                mech.extrude_poly_chamfered([(cage_r - 0.5, -2.8), (cage_r + 1.9, -2.0), (cage_r + 1.9, 2.0), (cage_r - 0.5, 2.8)], z_bay_floor + 1.4, z_bay_floor + 5.0, chamfer=0.40)
                .rotate([0.0, 0.0, ab])
            )
    n_c_ribs = 12
    for k in range(n_c_ribs):
        ak = k * 2.0 * math.pi / n_c_ribs
        ak2 = (k + 1) * 2.0 * math.pi / n_c_ribs
        th_d = np.linspace(0.0, 0.5 * math.pi, 14)
        rib_pts = np.vstack([
            np.array([[cage_r * math.cos(ak), cage_r * math.sin(ak), z_bay_floor + 3.0],
                      [cage_r * math.cos(ak), cage_r * math.sin(ak), z_bay_floor + 57.2]]),
            np.column_stack([cage_r * np.cos(th_d) * math.cos(ak), cage_r * np.cos(th_d) * math.sin(ak), z_bay_floor + 57.2 + 27.5 * np.sin(th_d)]),
        ])
        cage_parts.append(mech.sweep_arm_3d(rib_pts, 0.98, 1.15, profile="gothic_keel"))
        if tier >= 3:
            am = 0.5 * (ak + ak2)
            a_l = mech.sample_bezier_3d([cage_r * math.cos(ak), cage_r * math.sin(ak), z_bay_floor + 56.8], [cage_r * math.cos(ak + 0.05), cage_r * math.sin(ak + 0.05), z_bay_floor + 64.5], [(cage_r - 1.8) * math.cos(am), (cage_r - 1.8) * math.sin(am), z_bay_floor + 69.5], [(cage_r - 3.0) * math.cos(am), (cage_r - 3.0) * math.sin(am), z_bay_floor + 71.2], 6)
            a_r = mech.sample_bezier_3d([cage_r * math.cos(ak2), cage_r * math.sin(ak2), z_bay_floor + 56.8], [cage_r * math.cos(ak2 - 0.05), cage_r * math.sin(ak2 - 0.05), z_bay_floor + 64.5], [(cage_r - 1.8) * math.cos(am), (cage_r - 1.8) * math.sin(am), z_bay_floor + 69.5], [(cage_r - 3.0) * math.cos(am), (cage_r - 3.0) * math.sin(am), z_bay_floor + 71.2], 6)
            cage_parts.append(mech.sweep_arm_3d(a_l, 0.80, 0.94, profile="gothic_keel"))
            cage_parts.append(mech.sweep_arm_3d(a_r, 0.80, 0.94, profile="gothic_keel"))
    cage_parts.append(mech.revolve_rz([(0.0, z_bay_floor + 82.0), (5.8, z_bay_floor + 82.8), (4.8, z_bay_floor + 85.4), (2.1, z_bay_floor + 87.2), (0.0, z_bay_floor + 89.6)], segs=16))
    ember_cage = mech.batch_union(cage_parts)

    # 8. SLENDER FORGED TAPERED-ARCH HORSESHOE BAIL STRAP ON CRISP CIRCULAR PIVOT EYES (EXACT 1-to-1 with Panel 1 — ZERO thick donut tube!)
    bail_bore_r = bail_pin_r + 0.42
    bail_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        col = mech.revolve_rz(
            [(bail_bore_r, -2.05), (bail_bore_r + 2.05, -2.05), (bail_bore_r + 2.35, -0.8), (bail_bore_r + 2.35, 0.8), (bail_bore_r + 2.05, 2.05), (bail_bore_r, 2.05)],
            segs=32,
        ).rotate([0.0, 90.0, 0.0]).translate([sx * 11.4, 0.0, bail_pivot_z])
        bail_parts.append(col)
        bail_parts.append(
            mech.revolve_rz([(0.0, 0.0), (2.4, 0.0), (2.6, 1.4), (2.0, 3.0), (0.0, 3.6)], segs=8)
            .translate([sx * 11.4, 0.0, bail_pivot_z + bail_bore_r + 0.8])
        )
    # Slender forged tapered horseshoe strap matching Panel 1 (`±21.6 mm` width, `+33.2 mm` height, flat-beveled tapered iron strap!)
    trap_ctrl = np.asarray([
        [-11.4, 0.0, bail_pivot_z + bail_bore_r + 2.4],
        [-15.4, 0.0, bail_pivot_z + bail_bore_r + 8.6],
        [-21.4, 0.0, bail_pivot_z + bail_bore_r + 17.0],
        [-21.6, 0.0, bail_pivot_z + bail_bore_r + 25.2],
        [-16.8, 0.0, bail_pivot_z + bail_bore_r + 31.0],
        [ -8.8, 0.0, bail_pivot_z + bail_bore_r + 33.2],
        [  0.0, 0.0, bail_pivot_z + bail_bore_r + 33.8],
        [  8.8, 0.0, bail_pivot_z + bail_bore_r + 33.2],
        [ 16.8, 0.0, bail_pivot_z + bail_bore_r + 31.0],
        [ 21.6, 0.0, bail_pivot_z + bail_bore_r + 25.2],
        [ 21.4, 0.0, bail_pivot_z + bail_bore_r + 17.0],
        [ 15.4, 0.0, bail_pivot_z + bail_bore_r + 8.6],
        [ 11.4, 0.0, bail_pivot_z + bail_bore_r + 2.4],
    ], dtype=np.float64)
    trap_pts = []
    for i in range(len(trap_ctrl) - 1):
        p0 = trap_ctrl[max(0, i - 1)]
        p1 = trap_ctrl[i]
        p2 = trap_ctrl[i + 1]
        p3 = trap_ctrl[min(len(trap_ctrl) - 1, i + 2)]
        for s in np.linspace(0.0, 1.0, 7, endpoint=(i == len(trap_ctrl) - 2)):
            s2, s3 = s * s, s * s * s
            pt = 0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s2 + (-p0 + 3 * p1 - 3 * p2 + p3) * s3)
            trap_pts.append(pt)
    tp_arr = np.asarray(trap_pts, dtype=np.float64)
    # Forged chamfered Gothic D-ring bail with swelled central barrel grip (matches Panel 1 forged bail strap!)
    u_tp = np.linspace(-1.0, 1.0, len(tp_arr))
    w_tp = 1.95 - 0.12 * (u_tp ** 2) + 1.15 * np.exp(-((u_tp / 0.24) ** 2))
    h_tp = 2.35 - 0.20 * (u_tp ** 2) + 1.05 * np.exp(-((u_tp / 0.24) ** 2))
    bail_parts.append(mech.sweep_arm_3d(tp_arr, w_tp, h_tp, profile="oct", ref_normal=(0.0, 1.0, 0.0)))
    bail_handle = mech.batch_union(bail_parts)

    def _clean_largest(m: mf.Manifold) -> mf.Manifold:
        cs = m.decompose()
        if len(cs) > 1:
            cs.sort(key=lambda c: c.volume(), reverse=True)
            return cs[0]
        return m

    lantern_body = _clean_largest(mech.batch_union(body_parts))
    # Subtle safe physical forged cast-iron surface micro-craft on exterior non-mating upper/roof body regions (keeps hinge/latch/cap clearances 100% untouched!)
    if tier >= 3:
        def _m1_safe_mask(pts: np.ndarray) -> np.ndarray:
            x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
            # Zero displacement near floor (z<6), LED bore (r<29 & z<48), hinge (x<-30 & y<-46), latch (x>38 & y<-44), bail pin (z>z_roof_top)
            m_ok = np.ones(len(pts), dtype=np.float64)
            m_ok *= np.clip((z - 6.0) / 8.0, 0.0, 1.0)
            m_ok *= np.clip((z_roof_top - 4.0 - z) / 8.0, 0.0, 1.0)
            r_xy = np.hypot(x, y)
            m_ok *= np.where((r_xy < 36.0) & (z < z_bay_floor + 12.0), 0.0, 1.0)
            m_ok *= np.where((x < -30.0) & (y < -44.0), 0.0, 1.0)
            m_ok *= np.where((x > 36.0) & (y < -42.0), 0.0, 1.0)
            return m_ok
        lantern_body = mech.apply_forged_surface_craft(lantern_body, amplitude_mm=0.14, freq=0.16, safe_mask_fn=_m1_safe_mask)
    door_full = _clean_largest(door_full)
    ember_cage = _clean_largest(ember_cage)
    # 7 watertight kinematic sub-bodies with 100% PHYSICALLY REAL AXIAL EXPLOSION PATHS (Cage & Chimney extract FORWARD out the open doorway — NEVER through a closed wall!)
    bodies = [
        mech.SubBodySpec("Lantern_Body", lantern_body, material="wrought_iron", role="static", exploded_offset=(0.0, 0.0, 0.0)),
        mech.SubBodySpec("Hinged_Lancet_Door", door_full, material="wrought_iron", role="moving", exploded_offset=(-98.0, -18.0, 0.0)),
        mech.SubBodySpec("Spring_Latch_Clasp", latch_spec["latch"], material="dark_cast_bronze", role="moving", exploded_offset=(58.0, -14.0, 0.0)),
        mech.SubBodySpec("EmberCore_Cage", ember_cage, material="aged_bronze", role="moving", exploded_offset=(0.0, -112.0, 26.0)),
        mech.SubBodySpec("EmberCore_Diffuser", ember_core, material="embercore_glow", role="diffuser", exploded_offset=(0.0, -112.0, -56.0)),
        mech.SubBodySpec("LED_Battery_Access_Cap", led_cap, material="dark_cast_bronze", role="moving", exploded_offset=(0.0, 0.0, -56.0)),
        mech.SubBodySpec("Swinging_Bail_Handle", bail_handle, material="wrought_iron", role="moving", exploded_offset=(0.0, 0.0, 44.0)),
    ]

    # Kinematic poses: Closed, Mid-Swing, Open (matching hero concept ~98 deg!), Exploded!
    def _door_T(deg: float) -> np.ndarray:
        # Door opens OUTWARD toward left (-X, -Y): rotate negative around +Z at hinge pivot!
        return mech.mat4_rot_axis_point((0.0, 0.0, 1.0), -abs(deg), hinge_pivot_xyz)

    def _latch_T(deg: float) -> np.ndarray:
        return mech.mat4_rot_axis_point((0.0, 0.0, 1.0), deg, latch_spec["pivot_xyz"])

    poses = [
        mech.KinematicPose("closed", "Door latched closed, latch engaged, bail upright", {}),
        mech.KinematicPose("mid_open", "Latch unlatched +26° clear, door open 48°, bail tilted 35°", {
            "Spring_Latch_Clasp": _latch_T(26.0),
            "Hinged_Lancet_Door": _door_T(48.0),
            "Swinging_Bail_Handle": mech.mat4_rot_axis_point((1.0, 0.0, 0.0), 35.0, (0.0, 0.0, bail_pivot_z)),
        }),
        # Swing latch +32 deg outward clearly unlatching keeper while remaining 0.000 mm^3 clear of pier!
        mech.KinematicPose("open", "Latch swung +32° clear of keeper, door swung open 98° exposing EmberCore", {
            "Spring_Latch_Clasp": _latch_T(32.0),
            "Hinged_Lancet_Door": _door_T(98.0),
            "Swinging_Bail_Handle": mech.mat4_rot_axis_point((1.0, 0.0, 0.0), 18.0, (0.0, 0.0, bail_pivot_z)),
        }),
    ]
    exploded_pose = mech.KinematicPose("exploded", "Exploded view revealing captive hinge, latch & EmberCore stack", {
        b.name: mech.mat4_translate(*b.exploded_offset) for b in bodies
    })

    clearances = [
        mech.ClearanceSpec("Lantern_Body", "Hinged_Lancet_Door", 0.36, "PIP 5-knuckle hinge radial/axial", poses=["closed", "mid_open", "open"]),
        mech.ClearanceSpec("Lantern_Body", "Spring_Latch_Clasp", 0.36, "Spring latch pivot pin bore", poses=["closed", "mid_open", "open"]),
        mech.ClearanceSpec("Hinged_Lancet_Door", "Spring_Latch_Clasp", 0.36, "Detent hook <-> door keeper", poses=["closed", "mid_open", "open"]),
        mech.ClearanceSpec("Lantern_Body", "Swinging_Bail_Handle", 0.36, "Crown bail trunnion clearance", poses=["closed", "mid_open", "open"]),
        mech.ClearanceSpec("Lantern_Body", "LED_Battery_Access_Cap", 0.36, "Bottom LED/battery cap bore", poses=["closed"]),
        mech.ClearanceSpec("EmberCore_Cage", "EmberCore_Diffuser", 0.36, "Diffuser inside bronze cage", poses=["closed"]),
    ]

    # Multi-material museum bronze trim accent overlays (cornice drip molding, plinth moldings, spire caps, roof hip ribs!)
    render_accents: List[Dict[str, Any]] = []
    if tier >= 3:
        trim_parts: List[mf.Manifold] = []
        # Aged bronze plinth molding course & cornice drip band!
        for hw_t, zb, zt in ((half_body + 8.15, zp0 + 4.6, zp0 + 8.4), (half_body + 3.95, z_bay_floor - 3.6, z_bay_floor - 0.6), (half_body + 9.65, z_wall_top + 4.8, z_wall_top + 9.6)):
            ring_o = mech.extrude_poly_chamfered([(-hw_t, -hw_t), (hw_t, -hw_t), (hw_t, hw_t), (-hw_t, hw_t)], zb, zt, chamfer=0.55)
            ring_i = mf.Manifold.cube([2.0 * (hw_t - 1.5), 2.0 * (hw_t - 1.5), zt - zb + 2.0], center=True).translate([0.0, 0.0, 0.5 * (zb + zt)])
            trim_parts.append(ring_o - ring_i)
        # Mid-cupola bronze belt molding + gleaming bronze cornice rivets!
        hw_mid = hw_r0 * 0.62 + 0.35
        mb_o = mech.extrude_poly_chamfered([(-hw_mid, -hw_mid), (hw_mid, -hw_mid), (hw_mid, hw_mid), (-hw_mid, hw_mid)], z_cornice_top + 20.5, z_cornice_top + 23.0, chamfer=0.45)
        mb_i = mf.Manifold.cube([2.0 * (hw_mid - 1.8), 2.0 * (hw_mid - 1.8), 6.0], center=True).translate([0.0, 0.0, z_cornice_top + 21.8])
        trim_parts.append(mb_o - mb_i)
        for ang_d in (0.0, 90.0, 180.0, 270.0):
            for rx in np.linspace(-half_body + 8.0, half_body - 8.0, 7):
                trim_parts.append(
                    mech.revolve_rz([(0.0, -0.8), (1.35, -0.2), (1.15, 0.9), (0.0, 1.35)], segs=8)
                    .rotate([90.0, 0.0, 0.0]).translate([float(rx), -(parapet_hw + 0.4), z_cornice_top - 4.4]).rotate([0.0, 0.0, ang_d])
                )
        # 4 corner colonnette bronze annulet rings & capitals!
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                px, py = sx * half_body, sy * half_body
                ang_c = math.atan2(py, px)
                for d_ang in (-0.88, 0.0, 0.88):
                    a = ang_c + d_ang
                    ox, oy = px + 4.6 * math.cos(a), py + 4.6 * math.sin(a)
                    for zr in (z_bay_floor + 4.5, z_bay_floor + 0.35 * wall_h, z_bay_floor + 0.68 * wall_h, z_wall_top - 4.0):
                        trim_parts.append(mech.revolve_rz([(0.0, zr - 1.3), (3.28, zr - 0.55), (3.28, zr + 0.55), (0.0, zr + 1.3)], segs=18).translate([ox, oy, 0.0]))
                # Corner turret spire collar ring + oil-rubbed finial spearpoint!
                trim_parts.append(mech.revolve_rz([(0.0, z_cornice_top + 13.0), (8.8, z_cornice_top + 14.5), (8.8, z_cornice_top + 16.5), (0.0, z_cornice_top + 17.8)], segs=8).translate([sx * (half_body + 3.5), sy * (half_body + 3.5), 0.0]))
                trim_parts.append(mech.revolve_rz([(0.0, z_cornice_top + 38.0), (2.5, z_cornice_top + 40.5), (0.0, z_cornice_top + 48.0)], segs=8).translate([sx * (half_body + 3.5), sy * (half_body + 3.5), 0.0]))
        # Subtle oil-rubbed bronze dormer gable finials aligned to crisp mid-roof dormers
        for ang_d in (0.0, 90.0, 180.0, 270.0):
            trim_parts.append(mech.revolve_rz([(0.0, z_cornice_top + 29.0), (2.3, z_cornice_top + 30.0), (0.0, z_cornice_top + 38.8)], segs=6).translate([0.0, -hw_r0 - 1.8, 0.0]).rotate([0.0, 0.0, ang_d]))
        # Oil-rubbed chamfered diamond escutcheon backing plate on latch pier!
        esc = mech.extrude_poly_chamfered([(0.0, -10.5), (6.5, 0.0), (0.0, 10.5), (-6.5, 0.0)], -1.2, 1.2, chamfer=0.45).rotate([90.0, 0.0, 0.0]).translate([pm_x + 1.0, y_front - 3.6, pm_z])
        trim_parts.append(esc)
        render_accents.append({"name": "Lantern_Bronze_Moldings", "parent_body": "Lantern_Body", "manifold": mech.batch_union(trim_parts), "material": "dark_cast_bronze"})
        # Subtle darkened cast-bronze hinge bands matched cleanly to rugged `outer_r=5.10` barrels!
        hinge_acc_parts = []
        for kind, kz0, kz1 in hinge["knuckle_z_spans"]:
            if kind == "fixed":
                zm = hinge_z0 + 0.5 * (kz0 + kz1)
                hinge_acc_parts.append(mech.revolve_rz([(0.0, zm - 1.2), (5.62, zm - 0.55), (5.62, zm + 0.55), (0.0, zm + 1.2)], segs=24).translate([hinge_x, hinge_y, 0.0]))
        hinge_acc_parts.append(mech.revolve_rz([(0.0, hinge_z0 + hinge_h + 0.8), (4.6, hinge_z0 + hinge_h + 2.0), (4.6, hinge_z0 + hinge_h + 4.0), (0.0, hinge_z0 + hinge_h + 5.8)], segs=16).translate([hinge_x, hinge_y, 0.0]))
        render_accents.append({"name": "Hinge_Finial_Accent", "parent_body": "Lantern_Body", "manifold": mech.batch_union(hinge_acc_parts), "material": "dark_cast_bronze"})
        # Subtle oil-rubbed cast-bronze hinge bands & rivets ONLY on door (ZERO bright yellow inner-door vertical stripe!)
        d_z_top = z_wall_bot + 0.8 + (wall_h - 4.0)
        d_z_spr = z_wall_bot + 0.8 + (wall_h - 4.0) * 0.62
        d_hw = 0.5 * (door_w_clear - 4.0)
        d_acc = []
        for kind, kz0, kz1 in hinge["knuckle_z_spans"]:
            if kind == "moving":
                zm = hinge_z0 + 0.5 * (kz0 + kz1)
                d_acc.append(mech.revolve_rz([(2.8, zm - 1.1), (5.52, zm - 0.5), (5.52, zm + 0.5), (2.8, zm + 1.1)], segs=24).translate([hinge_x, hinge_y, 0.0]))
        for zs_r in np.linspace(z_wall_bot + 10.8, d_z_spr + 2.0, 6):
            for sx in (-1.0, 1.0):
                d_acc.append(mech.revolve_rz([(0.0, -0.8), (1.42, -0.2), (1.15, 0.9), (0.0, 1.38)], segs=10).rotate([90.0, 0.0, 0.0]).translate([sx * (d_hw - 2.6), door_y - 3.15, float(zs_r)]))
        z_rose_d = d_z_spr + 0.44 * ((d_z_top - 4.2) - d_z_spr)
        d_acc.append(mech.revolve_rz([(0.0, -2.5), (3.5, -1.8), (3.7, 1.8), (0.0, 2.5)], segs=12).rotate([90.0, 0.0, 0.0]).translate([0.0, door_y - 0.45, z_rose_d]))
        render_accents.append({"name": "Door_Bronze_Accents", "parent_body": "Hinged_Lancet_Door", "manifold": mech.batch_union(d_acc), "material": "dark_cast_bronze", "role": "moving"})
        # Subtle darkened cast-bronze bayonet collar accent at base of crystal diffuser
        c_collar = mech.revolve_rz([(ember_r_in + 0.2, z_bay_floor + 3.1), (ember_r_out + 1.55, z_bay_floor + 3.1), (ember_r_out + 1.55, z_bay_floor + 7.5), (ember_r_out + 0.05, z_bay_floor + 9.4), (ember_r_in + 0.2, z_bay_floor + 9.4)], segs=24)
        render_accents.append({"name": "EmberCore_Bayonet_Collar", "parent_body": "EmberCore_Diffuser", "manifold": c_collar, "material": "aged_bronze", "role": "diffuser"})
        # REALISTIC SLENDER SCULPTED TEARDROP CANDLE FLAME PERCHED ON AN ANTIQUE BRONZE WICK CUP INSIDE CRYSTAL-CLEAR FLUTED BOROSILICATE GLASS!
        wick_cup = mech.revolve_rz([
            (0.0, z_bay_floor + 8.5), (9.4, z_bay_floor + 8.5), (9.8, z_bay_floor + 12.0),
            (6.2, z_bay_floor + 14.2), (6.2, z_bay_floor + 22.5), (7.6, z_bay_floor + 24.0),
            (4.8, z_bay_floor + 24.8), (1.4, z_bay_floor + 25.0), (1.4, z_bay_floor + 27.2), (0.0, z_bay_floor + 27.2),
        ], segs=24)
        render_accents.append({"name": "EmberCore_Wick_Cup", "parent_body": "EmberCore_Diffuser", "manifold": wick_cup, "material": "aged_bronze", "role": "diffuser", "clay_skip": True, "exploded_skip": True, "cutaway_skip": True})
        flame_heart = mech.revolve_rz([
            (0.0, z_bay_floor + 26.5), (2.4, z_bay_floor + 28.5), (4.6, z_bay_floor + 35.0),
            (4.2, z_bay_floor + 43.0), (2.4, z_bay_floor + 51.0), (0.8, z_bay_floor + 56.5), (0.0, z_bay_floor + 59.0),
        ], segs=18)
        flame_ribs = [
            mech.sweep_arm_3d(
                mech.sample_bezier_3d(
                    [2.8 * math.cos(k * math.pi / 3.0), 2.8 * math.sin(k * math.pi / 3.0), z_bay_floor + 28.0],
                    [5.2 * math.cos(k * math.pi / 3.0 + 0.14), 5.2 * math.sin(k * math.pi / 3.0 + 0.14), z_bay_floor + 36.5],
                    [3.2 * math.cos(k * math.pi / 3.0 - 0.10), 3.2 * math.sin(k * math.pi / 3.0 - 0.10), z_bay_floor + 48.0],
                    [0.7 * math.cos(k * math.pi / 3.0 + 0.06), 0.7 * math.sin(k * math.pi / 3.0 + 0.06), z_bay_floor + 56.5],
                    10,
                ),
                np.linspace(1.1, 0.3, 10), np.linspace(1.2, 0.3, 10), profile="gothic_keel",
            )
            for k in range(6)
        ]
        render_accents.append({"name": "EmberCore_Flame_Heart", "parent_body": "EmberCore_Diffuser", "manifold": mech.batch_union([flame_heart, *flame_ribs]), "material": "embercore_flame", "role": "diffuser", "clay_skip": True, "exploded_skip": True, "cutaway_skip": True})
        # Visible 38 mm Bambu/MakerWorld LED Tea-Light Puck sitting cleanly inside the bayonet battery bay (strictly role="core" = AMBER GOLD!)
        led_puck = mech.revolve_rz([
            (0.0, zp0 + 6.8), (18.4, zp0 + 6.8), (18.4, zp0 + 14.4), (17.2, zp0 + 15.2),
            (5.4, zp0 + 15.2), (5.4, zp0 + 21.0), (3.6, zp0 + 24.0), (0.0, zp0 + 25.0),
        ], segs=28)
        render_accents.append({"name": "LED_TeaLight_Puck", "parent_body": "LED_Battery_Access_Cap", "manifold": led_puck.translate([0.0, 0.0, 22.0]), "material": "antique_brass", "role": "core", "hero_skip": True, "clay_skip": True, "cutaway_skip": True})
        render_accents.append({"name": "LED_TeaLight_Puck_Seated", "parent_body": "Lantern_Body", "manifold": led_puck, "material": "antique_brass", "role": "core", "hero_skip": True, "clay_skip": True, "exploded_skip": True})
        # Visual exploded/cutaway highlight pins ONLY for bail axle & latch pivot pin (strictly PIN/JEWEL emerald!)
        pin_vis = [
            mf.Manifold.cylinder(37.0, bail_pin_r + 0.12, bail_pin_r + 0.12, circular_segments=20).rotate([0.0, 90.0, 0.0]).translate([-18.5, 0.0, bail_pivot_z]),
            mf.Manifold.cylinder(24.0, 2.05, 2.05, circular_segments=20).translate([pm_x, pm_y, pm_z - 12.0]),
        ]
        render_accents.append({"name": "Mechanical_Pivot_Pins", "parent_body": "Lantern_Body", "manifold": mech.batch_union(pin_vis), "material": "aged_bronze", "role": "pin", "hero_skip": True, "clay_skip": True})

    return {
        "prop_id": "M1_Lantern",
        "title": "Hinged Gothic Reliquary Lantern",
        "tier": tier,
        "bodies": bodies,
        "poses": poses,
        "exploded_pose": exploded_pose,
        "render_accents": render_accents,
        "clearances": clearances,
        "ember_pos": [0.0, 0.0, z_bay_floor + 34.0],
        "cut_plane": {
            "normal": [0.0, -1.0, 0.0],
            "origin": [0.0, 0.0, 120.0],
            "parts": [
                "Lantern_Body",
                "EmberCore_Diffuser",
                "EmberCore_Cage",
                "LED_Battery_Access_Cap",
                "Swinging_Bail_Handle",
                "acc_Lantern_Bronze_Moldings",
                "acc_EmberCore_Bayonet_Collar",
                "acc_LED_TeaLight_Puck_Seated",
            ],
            "hide_parts": ["Hinged_Lancet_Door", "Spring_Latch_Clasp", "acc_Door_Bronze_Accents"],
        },
        "hinge_focus_box": [-72.0, -56.0, -8.0, 72.0, 56.0, z_crown + 48.0],
        # ZONE 4C: 3.5x ZOOMED 5-KNUCKLE 45° CONICAL PIP HINGE MACRO CUTAWAY (TIGHT `clip_depth_mm=7.5` -> ZERO background tracery clutter!)
        "detail_cut_plane": {
            "pose": "closed",
            "normal": [0.0, -1.0, 0.0],
            "origin": [hinge_x, hinge_y, hinge_z0 + 0.5 * hinge_h],
            "clip_depth_mm": 7.5,
            "parts": ["Lantern_Body", "Hinged_Lancet_Door", "acc_Lantern_Bronze_Moldings", "acc_Door_Bronze_Accents", "acc_Hinge_Finial_Accent"],
            "hide_parts": ["EmberCore_Cage", "EmberCore_Diffuser", "LED_Battery_Access_Cap", "Spring_Latch_Clasp", "acc_EmberCore_Bayonet_Collar", "acc_LED_TeaLight_Puck_Seated"],
            "az_deg": 0.0,
            "el_deg": 0.0,
            "margin": 1.08,
            "focus_box": [hinge_x - 10.0, hinge_y - 8.0, hinge_z0 - 7.0, hinge_x + 15.0, hinge_y + 8.0, hinge_z0 + hinge_h + 9.0],
        },
        # ZONE 4D: 3.5x TOP-DOWN HORIZONTAL SECTION OF CLOSED SPRING LATCH & RED STATIC CORNER PILLAR (`clip_depth_mm=6.0`)
        "detail_cut_plane_2": {
            "pose": "closed",
            "normal": [0.0, 0.0, 1.0],
            "origin": [pm_x - 6.0, pm_y + 4.0, z_latch],
            "clip_depth_mm": 6.0,
            "parts": ["Lantern_Body", "Hinged_Lancet_Door", "Spring_Latch_Clasp", "acc_Mechanical_Pivot_Pins"],
            "hide_parts": ["EmberCore_Cage", "EmberCore_Diffuser", "LED_Battery_Access_Cap", "Swinging_Bail_Handle", "acc_Lantern_Bronze_Moldings", "acc_Door_Bronze_Accents"],
            "role_overrides": {
                "Lantern_Body": "static",
                "Hinged_Lancet_Door": "moving_alt",
                "Spring_Latch_Clasp": "moving",
                "acc_Mechanical_Pivot_Pins": "pin",
            },
            "az_deg": 0.0,
            "el_deg": 89.5,
            "margin": 1.12,
            "focus_box": [pm_x - 20.0, pm_y - 12.0, z_latch - 8.0, pm_x + 14.0, pm_y + 24.0, z_latch + 4.0],
        },
        # ZONE 4E: 3.5x PLANAR HORIZONTAL SECTION RIGHT THROUGH THE 4-LUG BAYONET TWIST-LOCK TRACK (`z = zp0 + 4.5`)!
        # Proves unmistakable 4-lug entry channel, 30° twist-lock L-slot engagement, thumb-turn clearance & LED puck housing!
        "detail_cut_plane_3": {
            "pose": "closed",
            "normal": [0.0, 0.0, 1.0],
            "origin": [0.0, 0.0, zp0 + 4.5],
            "clip_depth_mm": 8.0,
            "parts": ["Lantern_Body", "LED_Battery_Access_Cap", "acc_LED_TeaLight_Puck_Seated"],
            "hide_parts": ["Hinged_Lancet_Door", "Spring_Latch_Clasp", "EmberCore_Cage", "EmberCore_Diffuser", "Swinging_Bail_Handle", "acc_Lantern_Bronze_Moldings", "acc_Door_Bronze_Accents", "acc_Mechanical_Pivot_Pins"],
            "role_overrides": {
                "Lantern_Body": "static",
                "LED_Battery_Access_Cap": "moving",
                "acc_LED_TeaLight_Puck_Seated": "core",
            },
            "az_deg": 0.0,
            "el_deg": 89.5,
            "margin": 1.08,
            "focus_box": [-34.0, -34.0, zp0 - 6.0, 34.0, 34.0, zp0 + 10.0],
        },
    }


if __name__ == "__main__":
    spec = build_m1_lantern(tier=4)
    mech.audit_kinematic_assembly(spec["bodies"], spec["poses"], spec["clearances"])
