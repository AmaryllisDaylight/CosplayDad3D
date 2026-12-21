#!/usr/bin/env python3
"""
10 Brand-New Original Cosplay Axes Forge (`forge_10_new_axes.py`)
=================================================================
Applies EVERY breakthrough from our 7-Round Programmatic Axe Forge Evolution (`R01 -> R07`)
plus our 9 promoted EmberCore CAD SDK libraries & Japanese Kumiko joinery to forge
10 RADICALLY DISTINCT, ZERO-TRIPO, COLLECTOR-GRADE COSPLAY AXES (`open=0, nm=0, isl=1`):

  A01: Valkyrie Bifrost Wing-Crescent    (sweeping feathered crescent + Helm of Awe + curved S-haft)
  A02: Shogun Asanoha-Kumiko Ono         (broad Japanese Ono + 3D Asanoha Kumiko lattice + tsuba + ito wrap)
  A03: Khazad-Dum Dwarven Pollaxe        (angular 3-tier chevron trapezoid + 4-tooth warhammer + spear crown)
  A04: Rivendell Sylvan Vine-Glaive      (290mm tall Elven leaf-crescent + pierced vines + living-bronze haft)
  A05: Obsidian Wyrm-Wing Cleaver        (scalloped ribbed dragon-wing blade + horned wyrm socket + scale grip)
  A06: Cyber-Ronin Plasma Vibro-Axe      (CNC split-rail plasma trench + cryo-fins + hex bolts + carabiner)
  A07: Celestial Solstice Bardiche       (315mm dual-mount crescent moon bardiche + 8-pt starburst + milgrain)
  A08: Highland Brigid Celtic Lochaber   (tall Sparth broadaxe + ringed High-Cross window + Lochaber hook)
  A09: Leviathan Kraken Boarding-Tomahawk(compact predator tomahawk + volumetric SDF Kraken tentacles + anchor)
  A10: Grand Inquisitor Flamberge Labrys (3D flame-wave double-bit + pierced Solar-Eclipse halo + split haft)
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import manifold3d as mf
import numpy as np

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import norse_knotwork as nk
from cosplaydad.cad.libs import steampunk_clockwork as sp
from cosplaydad.cad.render import render_weapon_batch
import axe_archetypes_sdk as sdk
import axe_geometry as ag
import lab_utils as lu


# ==============================================================================
# A01: VALKYRIE BIFROST WING-CRESCENT WAR AXE
# ==============================================================================
def build_a01_valkyrie_bifrost_crescent() -> mf.Manifold:
    """
    Sweeping feathered Valkyrie wing-crescent war axe:
      - Dramatic upturned asymmetric winged crescent blade (`-X`) w/ 4 sculpted feather-quill cheek ribs
      - Twin pierced aerodynamic wing-slit apertures framed in beveled bronze rims
      - Conformal 8-spoke Helm of Awe (`nk.make_aegishjalmur_flat`) embossed onto the flared socket bolster
      - Swept rear feathered tail-plume spike (`+X`) + soaring wing-crest crown
      - Curved S-haft w/ triple-grooved Darboux leather plait + winged Valkyrie helmet pommel!
    """
    def curve_x(s):
        return -8.5 * np.sin(2.0 * math.pi * (s - 0.10)) + 4.5 * np.sin(math.pi * s)

    def rx_fn(s):
        return 16.5 + 3.0 * np.exp(-((s - 0.18) / 0.14) ** 2) + 3.2 * np.clip((s - 0.85) / 0.15, 0.0, 1.0)

    def ry_fn(s):
        return 12.2 + 1.8 * np.exp(-((s - 0.18) / 0.14) ** 2) + 2.2 * np.clip((s - 0.85) / 0.15, 0.0, 1.0)

    haft_c = ag.AxeHaftCarrier(48.0, 588.0, rx_fn=rx_fn, ry_fn=ry_fn, curve_x_fn=curve_x)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=80, flute_count=6, flute_depth=0.55)
    wrap = ag.build_darboux_haft_wrap(
        haft_c, z0=66.0, z1=238.0, n_strands=4, turns=1.8, ribbon_w=4.8, ribbon_h=1.7,
        over_under_amp=0.75, y_embed=0.30, profile="double_grooved",
    )

    cx_eye, _ = haft_c.center_and_tilt_deg(538.0)
    z_eye = 538.0
    socket = ag.build_forged_axe_eye(haft_c, 496.0, 584.0, pad_x=11.0, pad_y=9.5, lugs_height=16.0, style="forged_faceted")

    # Sweeping upturned Valkyrie wing-blade (`-X`, high soaring upper pinion, graceful feathered lower sweep!)
    def root_fn(v: float):
        return (cx_eye - 14.0, (z_eye - 32.0) + 70.0 * v)

    def edge_fn(v: float):
        ang = -0.78 + 1.62 * v
        # Upturned dramatic Valkyrie wing-tip sweep (`Z` soars up to `z_eye + 154`!)
        x = cx_eye - 102.0 - 66.0 * math.cos(ang) + 22.0 * (v ** 3)
        z = (z_eye + 8.0) + 168.0 * math.sin(ang) + 24.0 * (v ** 2.2)
        return (x, z)

    def bow_fn(u: float, v: float):
        waist = math.sin(math.pi * (u ** 0.88)) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -34.0 * waist)

    blade, cheek = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="hollow_forged",
        root_ht=15.5, cheek_min_ht=5.4, bevel_shoulder_u=0.74, bevel_shoulder_ht=8.8,
        edge_ht=1.0, bow_fn=bow_fn, nu=42, nv=76, spine_bevel_drop=0.28,
    )

    # Twin sleek pierced wing-feather slits carved cleanly through the upper & lower cheek!
    cutters, frames = [], []
    for v_s, u0, u1 in ((0.74, 0.24, 0.62), (0.30, 0.26, 0.60)):
        p0 = cheek.eval_uv_xyz(u0, v_s)
        p1 = cheek.eval_uv_xyz(u1, v_s)
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[2] + p1[2])
        dx, dz = p1[0] - p0[0], p1[2] - p0[2]
        ln = max(math.hypot(dx, dz), 1.0)
        ux, uz = dx / ln, dz / ln
        px, pz = -uz, ux
        ths = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
        poly = [(mx + 0.44 * ln * math.cos(a) * ux + 6.5 * math.sin(a) * px,
                 mz + 0.44 * ln * math.cos(a) * uz + 6.5 * math.sin(a) * pz) for a in ths]
        c_s, f_s = ag.build_pierced_cheek_window(poly, cheek, bevel_out=1.2, bevel_y=2.2, rim_hw=2.4, rim_hh=2.0, rim_profile="gothic_keel")
        cutters.append(c_s)
        frames.append(f_s)

    # 4 Sweeping sculpted Valkyrie feather-quill relief ribs fanning across the cheek!
    for v_q in (0.16, 0.44, 0.60, 0.88):
        q_pts = np.array([cheek.eval_uv_xyz(float(u), v_q)[[0, 2]] for u in np.linspace(0.08, 0.75, 22)])
        frames.append(ag.sweep_conformal_cheek_rib(q_pts, cheek, half_w=2.6, half_h=2.1, y_embed=0.35, profile="gothic_keel", taper_tip=True))

    # Conformal raised Valkyrie bevel shoulder rib + embossed 8-Spoke Helm of Awe medallion!
    sh_pts = np.array([cheek.eval_uv_xyz(0.74, float(v))[[0, 2]] for v in np.linspace(0.04, 0.96, 44)])
    frames.append(ag.sweep_conformal_cheek_rib(sh_pts, cheek, half_w=2.8, half_h=2.2, y_embed=0.30, profile="gothic_keel"))

    aeg = nk.make_aegishjalmur_flat(0.0, 0.0, r_out=18.0, z_bot=-1.0, z_top=3.8).scale([1.0 / nk.XC, 1.0, 1.0])
    p_aeg = cheek.eval_uv_xyz(0.28, 0.50)
    frames.append(ag.conform_xy_relief_to_cheek(aeg, cheek, float(p_aeg[0]), float(p_aeg[2]), y_embed=-0.7, bilateral=True))

    # Swept feathered rear plume spike (+X) + twin flared Valkyrie wing-crown horns atop eye!
    poll = ag.build_beak_spike_poll(cx_eye + 16.0, z_eye + 4.0, length_x=108.0, drop_z=+28.0, base_hw=13.5, base_hh=8.5, direction_x=+1.0, profile="gothic_keel")
    # Secondary shorter lower feather barb beneath rear plume
    poll_sub = ag.build_beak_spike_poll(cx_eye + 18.0, z_eye - 14.0, length_x=62.0, drop_z=+10.0, base_hw=8.5, base_hh=5.5, direction_x=+1.0, profile="gothic_keel")
    crown = ag.build_crown_finial(cx_eye, 582.0, height=62.0, base_r=14.0, style="gothic_spire")

    # Winged Valkyrie Helm Pommel (`Z = 0..54`, flaring into twin swept mini-wings!)
    cx_p, tilt_p = haft_c.center_and_tilt_deg(50.0)
    pom_core = ag.revolve_profile_rz([(0.0, 0.0), (5.0, 8.0), (19.0, 26.0), (22.0, 40.0), (18.0, 56.0), (0.0, 56.0)], segs=8, scale_x=1.15, scale_y=0.85)
    w_pts = ag.sample_bezier_3d([14.0, 0.0, 28.0], [34.0, 0.0, 32.0], [44.0, 0.0, 48.0], [48.0, 0.0, 64.0], 18)
    pom_w = ag.sweep_3d_sculpted_arm(w_pts, np.linspace(6.8, 1.5, 18), np.linspace(5.2, 1.4, 18), profile="gothic_keel", taper_tip=True)
    pom = ag.batch_union([pom_core, pom_w, ag.mirror_x(pom_w)]).translate([cx_p, 0.0, 0.0])

    langets = ag.build_riveted_langets(haft_c, 370.0, 514.0, strap_half_w=7.2, strap_thick=3.2, n_rivets=4, on_xy_faces="Y", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 492.0, height=16.0, radial_pad=4.0, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 240.0, height=14.0, radial_pad=3.8, style="twisted_rope"),
        ag.build_haft_collar(haft_c, 64.0, height=13.0, radial_pad=3.6, style="twisted_rope"),
    ])
    return ag.batch_union([pom, haft, wrap, socket, ag.batch_diff(blade, cutters), *frames, poll, poll_sub, crown, langets, collars])


# ==============================================================================
# A02: SHOGUN ASANOHA-KUMIKO ONO WAR AXE
# ==============================================================================
def build_a02_shogun_kumiko_ono() -> mf.Manifold:
    """
    Traditional Japanese Ceremonial Shogun *Ono* Battle Axe fused with authentic Kumiko joinery:
      - Broad heavy convex-edged *Ono* blade (`-X`) w/ crisp *shinogi* ridge transition
      - Deep recessed architectural cheek panel filled with true conformal 3D *Asanoha* (hemp-leaf
        6-pointed starburst) Kumiko lattice (`sdk.build_asanoha_kumiko_cheek_panel`)!
      - Fluted octagonal Samurai *Kabuto* iron rear poll (`+X`) w/ chrysanthemum boss
      - Octagonal bronze *Tsuba* neck collar guard + diamond *Tsuka-Ito* cord-wrapped shaft
      - Faceted *Kashira* pommel cap w/ lanyard ring!
    """
    haft_c = ag.AxeHaftCarrier(44.0, 594.0, rx_mid=16.8, ry_mid=12.4, section_power=2.3)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=72)
    # Traditional Japanese *Tsuka-Ito* diamond cross-laced sword-handle wrap (`Z = 148..392`, matching C08!)
    ito_wrap = ag.build_darboux_haft_wrap(
        haft_c, z0=148.0, z1=392.0, n_strands=4, turns=2.6, ribbon_w=5.0, ribbon_h=1.75,
        over_under_amp=0.72, y_embed=0.35, profile="beveled_bar",
    )
    socket = ag.build_forged_axe_eye(haft_c, 492.0, 590.0, pad_x=11.0, pad_y=9.8, lugs_height=0.0, style="forged_faceted")
    # Flat stepped Japanese socket cap + octagonal *Tsuba* collar guard right below the axe head!
    cap = ag.revolve_profile_rz([(0.0, 588.0), (28.0, 588.0), (26.0, 597.0), (0.0, 597.0)], segs=12, scale_x=1.05, scale_y=0.84)
    tsuba = ag.revolve_profile_rz(
        [(0.0, 474.0), (22.0, 474.0), (35.0, 480.0), (35.0, 489.0), (22.0, 495.0), (0.0, 495.0)],
        segs=8, scale_x=1.18, scale_y=0.92,
    ).rotate([0.0, 0.0, 22.5])

    # Heavy Broad Japanese *Ono* Blade (`-X`): sweeping bold fan silhouette w/ crisp *shinogi* bevel!
    z_eye = 542.0
    def root_fn(v: float):
        return (-16.0, (z_eye - 36.0) + 74.0 * v)

    def edge_fn(v: float):
        ang = -0.68 + 1.36 * v
        x = -124.0 - 46.0 * math.cos(ang)
        z = (z_eye - 6.0) + 152.0 * math.sin(ang)
        return (x, z)

    def bow_fn(u: float, v: float):
        # Classic Ono gently concave top & bottom flare into broad cutting arc
        waist = math.sin(math.pi * u) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -18.0 * waist)

    blade, cheek = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="stepped_bevel",
        root_ht=16.0, cheek_min_ht=6.0, bevel_shoulder_u=0.73, bevel_shoulder_ht=9.2,
        edge_ht=1.0, bow_fn=bow_fn, nu=44, nv=72, spine_bevel_drop=0.34,
    )

    # Framed trapezoidal Kumiko architectural window frame on BOTH cheeks (`u in 0.16..0.67`, `v in 0.14..0.86`)!
    p_bl = cheek.eval_uv_xyz(0.16, 0.14)[[0, 2]]
    p_br = cheek.eval_uv_xyz(0.66, 0.12)[[0, 2]]
    p_tr = cheek.eval_uv_xyz(0.66, 0.88)[[0, 2]]
    p_tl = cheek.eval_uv_xyz(0.16, 0.86)[[0, 2]]
    frame_loop = np.vstack([
        np.linspace(p_bl, p_br, 10),
        np.linspace(p_br, p_tr, 16)[1:],
        np.linspace(p_tr, p_tl, 10)[1:],
        np.linspace(p_tl, p_bl, 10)[1:],
    ])
    kumiko_frame = ag.sweep_conformal_cheek_rib(frame_loop, cheek, half_w=3.2, half_h=2.5, y_embed=0.35, profile="forged_octagonal", closed_loop=True)

    # Crisp Polygon interior mask for the *Asanoha* Japanese Kumiko 6-point starburst lattice!
    poly_k = [tuple(p_bl), tuple(p_br), tuple(p_tr), tuple(p_tl)]
    def _in_kumiko_bay(x: float, z: float) -> bool:
        inside = False
        j = len(poly_k) - 1
        for i in range(len(poly_k)):
            xi, zi = poly_k[i]
            xj, zj = poly_k[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) + 1e-12) + xi):
                inside = not inside
            j = i
        return inside

    kumiko_lattice = sdk.build_asanoha_kumiko_cheek_panel(
        cheek, x_min=-150.0, x_max=-20.0, z_min=445.0, z_max=635.0,
        mask_fn=_in_kumiko_bay, hex_r=18.2, bar_hw=1.45, bar_hh=1.85, y_embed=-0.45,
    )

    # Fluted Japanese Samurai *Kabuto* Iron Rear Poll (`+X`) w/ 16 radial helmet ribs + *Kiku-byo* Chrysanthemum Boss!
    poll_core = ag.build_warhammer_poll(20.0, z_eye, length_x=48.0, neck_r=15.0, face_r=23.5, segs=32, add_impact_bosses=False, direction_x=+1.0)
    kabuto_ribs = []
    for k in range(16):
        ang = 2.0 * math.pi * k / 16
        pts_k = np.column_stack([
            np.linspace(38.0, 67.0, 8),
            (21.2 + 1.8 * np.sin(np.linspace(0, math.pi, 8))) * math.cos(ang),
            z_eye + (21.2 + 1.8 * np.sin(np.linspace(0, math.pi, 8))) * math.sin(ang),
        ])
        kabuto_ribs.append(ag.sweep_3d_sculpted_arm(pts_k, 1.9, 2.2, profile="forged_octagonal"))
    # 12-petal Japanese *Kiku-byo* Chrysanthemum medallion boss seated cleanly on the Kabuto poll cap (`+X`)!
    kiku_flat = cp.build_faceted_8pt_starburst(0.0, 0.0, z_floor=0.0, r_card=13.5, r_diag=11.5, r_in=5.0, peak_h=5.2, edge_h=1.6)
    kiku_boss = kiku_flat.rotate([0.0, 90.0, 0.0]).translate([67.0, 0.0, z_eye])

    # Faceted *Kashira* pommel cap w/ heavy forged bronze lanyard ring at `Z = 0..48`!
    pom_cap = ag.revolve_profile_rz([(0.0, 26.0), (19.5, 26.0), (22.0, 36.0), (19.0, 48.0), (0.0, 48.0)], segs=8, scale_x=1.18, scale_y=0.86).rotate([0.0, 0.0, 22.5])
    ths = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    pom_ring = ag.sweep_3d_sculpted_arm(np.column_stack([15.5 * np.cos(ths), np.zeros(40), 16.5 + 15.5 * np.sin(ths)]), 4.2, 5.2, profile="forged_octagonal", closed_loop=True)
    # *Fuchi* collars framing the *Tsuka-Ito* grip section
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 394.0, height=14.0, radial_pad=3.2, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 146.0, height=14.0, radial_pad=3.2, style="beaded_molding"),
    ])
    return ag.batch_union([pom_cap, pom_ring, haft, ito_wrap, collars, tsuba, socket, cap, blade, kumiko_frame, kumiko_lattice, poll_core, *kabuto_ribs, kiku_boss])


# ==============================================================================
# A03: KHAZAD-DUM GEOMETRIA DWARVEN POLLAXE
# ==============================================================================
def build_a03_khazad_dwarven_pollaxe() -> mf.Manifold:
    """
    Monumental Geometric Dwarven Armored Pollaxe:
      - Broad angular TRAPEZOIDAL Dwarven axe blade (`-X`) w/ 3-tier stepped-chevron bevels
      - Crisp geometric recessed angular Dwarven meander/key-fret channels + hexagonal iron rivets
      - Massive heavy faceted octagonal Warhammer Poll (`+X`) w/ 4 pyramid armor-breaker teeth
      - Tall faceted diamond Dwarven thrusting spear crown (`+Z`)
      - Stout chamfered octagonal armored haft w/ 4-way bolted steel langets & war-spike pommel!
    """
    haft_c = ag.AxeHaftCarrier(58.0, 578.0, rx_mid=17.5, ry_mid=15.5)
    haft = haft_c.build_haft_manifold(facets=8, n_z=56)
    socket = ag.build_forged_axe_eye(haft_c, 476.0, 576.0, pad_x=13.0, pad_y=11.5, lugs_height=18.0, style="gothic_octagonal")

    # Angular Geometric Trapezoidal Dwarven Blade (`-X`, straight faceted top/bottom flares + 3-segment angular bit!)
    z_eye = 526.0
    def root_fn(v: float):
        return (-18.0, (z_eye - 44.0) + 88.0 * v)

    def edge_fn(v: float):
        # Bold Dwarven 3-facet trapezoidal cutting bit (lower angle -> crisp straight front -> upper angle!)
        z = (z_eye - 114.0) + 228.0 * v
        # Slight angular nose projection at center `v in 0.25..0.75`
        x = -142.0 - 24.0 * math.sin(math.pi * v) ** 0.75
        return (x, z)

    def bow_fn(u: float, v: float):
        # Angular architectural neck shoulder step rather than soft curve!
        step = math.sin(math.pi * u) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -24.0 * step)

    blade, cheek = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="stepped_bevel",
        root_ht=18.0, cheek_min_ht=7.0, bevel_shoulder_u=0.72, bevel_shoulder_ht=10.5,
        edge_ht=1.1, bow_fn=bow_fn, nu=44, nv=64, spine_bevel_drop=0.38,
    )

    # Geometric Dwarven Nested Chevron & Stepped-Fret Cheek Relief (`sweep_conformal_cheek_rib`!)
    ribs = []
    for u_c, v0, v1, hw in ((0.72, 0.04, 0.96, 3.6), (0.56, 0.14, 0.86, 3.0), (0.38, 0.24, 0.76, 2.8)):
        pts = np.array([cheek.eval_uv_xyz(u_c, float(v))[[0, 2]] for v in np.linspace(v0, v1, 20)])
        ribs.append(ag.sweep_conformal_cheek_rib(pts, cheek, half_w=hw, half_h=2.5, y_embed=0.35, profile="forged_octagonal"))
    # Angular Dwarven horizontal chevron tie-bars bridging the 3 stepped tiers + CNC hex bolts!
    for v_t in (0.20, 0.50, 0.80):
        pts_h = np.array([cheek.eval_uv_xyz(float(u), v_t)[[0, 2]] for u in np.linspace(0.14, 0.72, 16)])
        ribs.append(ag.sweep_conformal_cheek_rib(pts_h, cheek, half_w=3.2, half_h=2.4, y_embed=0.35, profile="forged_octagonal"))
    for u_b, v_b in ((0.24, 0.34), (0.24, 0.66), (0.48, 0.32), (0.48, 0.68), (0.64, 0.18), (0.64, 0.82)):
        pb = cheek.eval_uv_xyz(u_b, v_b)
        ribs.append(sdk.build_cnc_hex_bolt_xz(float(pb[0]), float(pb[2]), float(pb[1]) + 0.6, r_head=3.8, depth=2.4))

    # Massive Armored Dwarven Warhammer Poll (`+X`) w/ bolted bronze collar + 4 pyramid armor-breakers!
    poll = ag.build_warhammer_poll(22.0, z_eye, length_x=78.0, neck_r=17.5, face_r=29.0, segs=8, add_impact_bosses=True, direction_x=+1.0)
    poll_band = mf.Manifold.cylinder(14.0, 31.2, 31.2, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([0.0, 90.0, 0.0]).translate([72.0, 0.0, z_eye])

    # Tall Diamond-Facet Dwarven Thrusting Crown Spear (`Z = 574..668`)!
    crown = ag.build_crown_finial(0.0, 574.0, height=92.0, base_r=18.5, style="dwarven_spear")
    # 4-way heavy bolted iron langets + armored geometric bronze haft bands!
    langets = ag.build_riveted_langets(haft_c, 320.0, 504.0, strap_half_w=8.2, strap_thick=3.8, n_rivets=6, on_xy_faces="BOTH", rivet_style="hex_bolt")
    grip_armor = ag.build_darboux_haft_wrap(haft_c, z0=96.0, z1=258.0, n_strands=4, turns=1.6, ribbon_w=5.5, ribbon_h=1.9, over_under_amp=0.65, y_embed=0.35, profile="beveled_bar")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 466.0, height=20.0, radial_pad=5.0, style="gothic_octagonal"),
        ag.build_haft_collar(haft_c, 316.0, height=18.0, radial_pad=4.4, style="gothic_octagonal"),
        ag.build_haft_collar(haft_c, 260.0, height=16.0, radial_pad=4.0, style="cnc_clamp"),
        ag.build_haft_collar(haft_c, 92.0, height=16.0, radial_pad=4.0, style="cnc_clamp"),
    ])
    # Heavy pointed Dwarven hexagonal butt-spike pommel (`Z = 0..64`)!
    pom = ag.revolve_profile_rz(
        [(0.0, 0.0), (1.8, 3.0), (16.0, 26.0), (24.5, 40.0), (20.5, 48.0), (23.0, 56.0), (19.0, 64.0), (0.0, 64.0)],
        segs=8, scale_x=1.08, scale_y=0.96,
    ).rotate([0.0, 0.0, 22.5])
    return ag.batch_union([pom, haft, grip_armor, langets, collars, socket, crown, blade, *ribs, poll, poll_band])


# ==============================================================================
# A04 (V2 OVERHAUL): RIVENDELL SYLVAN VINE-GLAIVE CRESCENT AXE
# ==============================================================================
def build_a04_rivendell_sylvan_glaive() -> mf.Manifold:
    """
    V2 Collector-Grade Rebuild of A04 Rivendell Sylvan Vine-Glaive:
      - KILLS stubby fat leaf & two googly eye holes!
      - Sleek, sweeping 305 mm tall Elven Crescent-Leaf Glaive (`-X`) w/ deep concave scalloped lower
        neck arch & razor-soaring needle crescent tip (`C02` grace!)
      - ONE unified sweeping Art-Nouveau botanical fenestration arch filled with interlocking
        curved living-bronze S-scroll tendrils & bifurcating botanical ribs!
      - Tapered sculptural Elven calyx-leaf socket flowing organically out of the vine-entwined S-haft
        + swept double-curve rear leaf counter-spur!
    """
    def curve_x(s):
        return 10.5 * np.sin(2.0 * math.pi * (s - 0.14)) - 5.5 * np.sin(math.pi * s)

    def rx_fn(s):
        return 13.4 + 2.4 * np.exp(-((s - 0.22) / 0.16) ** 2) + 2.6 * np.clip((s - 0.80) / 0.20, 0.0, 1.0)

    def ry_fn(s):
        return 10.8 + 1.8 * np.exp(-((s - 0.22) / 0.16) ** 2) + 2.0 * np.clip((s - 0.80) / 0.20, 0.0, 1.0)

    haft_c = ag.AxeHaftCarrier(54.0, 526.0, rx_fn=rx_fn, ry_fn=ry_fn, curve_x_fn=curve_x)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=88, flute_count=8, flute_depth=0.65, flute_twist_deg=290.0)

    # Continuous helical living-bronze climbing vine ribs spiraling cleanly up the slender S-curved haft!
    vines = []
    n_v = 140
    zv = np.linspace(62.0, 514.0, n_v)
    sv = np.linspace(0.0, 1.0, n_v)
    for k in range(3):
        ths = (2.0 * math.pi * k / 3.0) + 2.0 * math.pi * 2.2 * sv
        pts = haft_c.eval_xyz(ths, zv, 1.4 + 0.7 * np.sin(6.0 * math.pi * sv))
        vines.append(ag.sweep_3d_sculpted_arm(pts, np.linspace(2.5, 3.0, n_v), np.linspace(1.9, 2.4, n_v), profile="gothic_keel"))

    cx_eye, _ = haft_c.center_and_tilt_deg(500.0)

    # SLEEK Sweeping 305 mm Elven Crescent-Glaive Blade (`-X`) w/ dramatic inward-curved lower neck arch!
    def root_fn(v: float):
        # Sweeps gracefully out & up from the tapered calyx socket toward the high soaring tip!
        x = cx_eye - 12.0 - 38.0 * (v ** 1.55) + 18.0 * math.sin(math.pi * v)
        z = 448.0 + 206.0 * (v ** 0.94)
        return (x, z)

    def edge_fn(v: float):
        # Dramatic sweeping crescent-glaive edge: sharp trailing beard hook (`Z~398`) -> bold belly -> soaring tip (`Z~702`)!
        x = cx_eye - 64.0 - 74.0 * (math.sin(math.pi * (0.06 + 0.82 * v)) ** 0.85) + 46.0 * (v ** 2.6)
        z = 398.0 + 304.0 * (v ** 0.96)
        return (x, z)

    def bow_fn(u: float, v: float):
        # Deep graceful concave lower Elven neck arch + sleek tapering upper sweep!
        throat = ((1.0 - v) ** 2.2) * math.sin(math.pi * (u ** 0.82))
        return (12.0 * throat, 38.0 * throat)

    blade, cheek = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="hollow_forged",
        root_ht=11.5, cheek_min_ht=4.4, bevel_shoulder_u=0.73, bevel_shoulder_ht=7.6,
        edge_ht=0.95, bow_fn=bow_fn, nu=42, nv=88, spine_bevel_drop=0.24,
    )

    # ONE Unified Sweeping Art-Nouveau Crescent Botanical Aperture (`v in 0.24..0.76`, `u in 0.16..0.58`)!
    win_poly = []
    for vs in np.linspace(0.24, 0.76, 20):
        p = cheek.eval_uv_xyz(0.56, float(vs))
        win_poly.append((float(p[0]), float(p[2])))
    for vs in np.linspace(0.76, 0.24, 20):
        p = cheek.eval_uv_xyz(0.18, float(vs))
        win_poly.append((float(p[0]), float(p[2])))
    c_win, f_win = ag.build_pierced_cheek_window(win_poly, cheek, bevel_out=1.2, bevel_y=2.2, rim_hw=2.8, rim_hh=2.3, rim_profile="gothic_keel")

    # Flowing 3D Art-Nouveau Living-Bronze S-Scroll Vine Tracery weaving gracefully inside the unified crescent bay!
    tracery = [f_win]
    p_bot = cheek.eval_uv_xyz(0.24, 0.22)
    p_mid1 = cheek.eval_uv_xyz(0.54, 0.42)
    p_mid2 = cheek.eval_uv_xyz(0.22, 0.60)
    p_top = cheek.eval_uv_xyz(0.46, 0.78)
    s_vine1 = ag.sample_bezier_3d([p_bot[0], 0.0, p_bot[2]], [p_mid1[0], 0.0, p_mid1[2]], [p_mid2[0], 0.0, p_mid2[2]], [p_top[0], 0.0, p_top[2]], 28)
    tracery.append(ag.sweep_3d_sculpted_arm(s_vine1, np.linspace(2.8, 1.8, 28), np.linspace(5.0, 3.6, 28), profile="gothic_keel"))
    # Secondary crossing Elven vine stem + curled volute leaf tendril!
    p_b2 = cheek.eval_uv_xyz(0.52, 0.28)
    p_t2 = cheek.eval_uv_xyz(0.20, 0.72)
    s_vine2 = ag.sample_bezier_3d(
        [p_b2[0], 0.0, p_b2[2]],
        [cheek.eval_uv_xyz(0.24, 0.44)[0], 0.0, cheek.eval_uv_xyz(0.24, 0.44)[2]],
        [cheek.eval_uv_xyz(0.52, 0.58)[0], 0.0, cheek.eval_uv_xyz(0.52, 0.58)[2]],
        [p_t2[0], 0.0, p_t2[2]],
        24,
    )
    tracery.append(ag.sweep_3d_sculpted_arm(s_vine2, np.linspace(2.4, 1.6, 24), np.linspace(4.4, 3.4, 24), profile="gothic_keel"))
    # Cross-arch floral branch linking center scroll to outer frame
    p_c0 = cheek.eval_uv_xyz(0.14, 0.48)
    p_c1 = cheek.eval_uv_xyz(0.60, 0.54)
    tracery.append(ag.sweep_3d_sculpted_arm(ag.sample_bezier_3d([p_c0[0], 0.0, p_c0[2]], [0.5*(p_c0[0]+p_c1[0]), 0.0, p_c0[2]+16.0], [p_c1[0], 0.0, p_c1[2]], [p_c1[0], 0.0, p_c1[2]], 16), 2.2, 4.2, profile="gothic_keel"))

    # Conformal gleaming outer bevel shoulder molding + inner concave spine rim!
    tracery.append(ag.sweep_conformal_cheek_rib(
        np.array([cheek.eval_uv_xyz(0.73, float(v))[[0, 2]] for v in np.linspace(0.03, 0.97, 52)]),
        cheek, half_w=2.4, half_h=1.9, y_embed=0.25, profile="gothic_keel",
    ))

    # Tapered Sculptural Elven Calyx Socket (kills clunky cylinder!) — 4 sweeping organic leaf-petals cradling blade!
    calyx_parts = []
    calyx_core = ag.revolve_profile_rz(
        [(0.0, 444.0), (14.5, 444.0), (19.5, 470.0), (16.5, 510.0), (12.0, 536.0), (0.0, 536.0)],
        segs=24, scale_x=1.18, scale_y=0.88,
    ).translate([cx_eye, 0.0, 0.0])
    calyx_parts.append(calyx_core)
    # Sweeping double-curve Elven rear counter-leaf fin (`+X`) + lower sweeping vine tang!
    rear_fin = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([cx_eye + 4.0, 0.0, 476.0], [cx_eye + 34.0, 0.0, 492.0], [cx_eye + 54.0, 0.0, 524.0], [cx_eye + 46.0, 0.0, 566.0], 24),
        np.linspace(10.5, 1.4, 24), np.linspace(6.8, 1.2, 24), profile="gothic_keel", taper_tip=True,
    )
    rear_curl = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([cx_eye + 6.0, 0.0, 466.0], [cx_eye + 28.0, 0.0, 464.0], [cx_eye + 40.0, 0.0, 446.0], [cx_eye + 32.0, 0.0, 428.0], 18),
        np.linspace(6.2, 1.3, 18), np.linspace(4.8, 1.2, 18), profile="gothic_keel", taper_tip=True,
    )
    heel_tang = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([cx_eye - 10.0, 0.0, 396.0], [cx_eye - 36.0, 0.0, 412.0], [cx_eye - 48.0, 0.0, 426.0], [cx_eye - 48.0, 0.0, 446.0], 18),
        np.linspace(4.5, 3.2, 18), np.linspace(4.5, 3.2, 18), profile="gothic_keel",
    )
    calyx_parts.extend([rear_fin, rear_curl, heel_tang])

    # Pointed Elven Seed-Pod / Leaf-Bud Pommel (`Z = 0..60`)!
    cx_p, _ = haft_c.center_and_tilt_deg(54.0)
    pom = ag.revolve_profile_rz(
        [(0.0, 0.0), (1.8, 4.0), (12.0, 18.0), (18.5, 34.0), (13.0, 48.0), (16.5, 55.0), (14.5, 62.0), (0.0, 62.0)],
        segs=12, scale_x=1.08, scale_y=0.88,
    ).translate([cx_p, 0.0, 0.0])
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 442.0, height=16.0, radial_pad=3.6, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 260.0, height=14.0, radial_pad=2.8, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 62.0, height=14.0, radial_pad=3.2, style="beaded_molding"),
    ])
    return ag.batch_union([pom, haft, *vines, collars, *calyx_parts, ag.batch_diff(blade, [c_win]), *tracery])


# ==============================================================================
# A05: OBSIDIAN WYRM-WING CLEAVER BATTLE AXE
# ==============================================================================
def build_a05_obsidian_wyrmwing_cleaver() -> mf.Manifold:
    """
    Aggressive Scalloped Dragon-Wing Battle Axe (`C04`-inspired dark-fantasy monster slayer!):
      - Swept-back ribbed dragon-wing membrane blade (`profile_kind='ribbed_dragon_wing'`) w/
        4 dramatic scalloped bat-wing cutting cusps + hooked fang lower beard!
      - Sculpted sweeping twin-horned Draconic Crest wrapping the heavy socket
      - Curved razor wyrm-talon rear spike (`+X`) + serrated dorsal spine ridge
      - Muscular curved haft sheathed in 3D overlapping diamond Dragon-Scale Armor (`build_dragon_scale_haft_grip`)
      - Barbed Wyrm-Tail Spade Pommel!
    """
    def curve_x(s):
        return -7.5 * np.sin(math.pi * s) + 6.0 * (s ** 2)

    haft_c = ag.AxeHaftCarrier(58.0, 580.0, rx_mid=17.5, ry_mid=14.2, curve_x_fn=curve_x)
    haft = haft_c.build_haft_manifold(n_theta=56, n_z=76)
    scales = ag.build_dragon_scale_haft_grip(haft_c, z0=76.0, z1=458.0, n_rows=26, n_cols=10, scale_h=16.0, scale_t=2.8)

    cx_eye, _ = haft_c.center_and_tilt_deg(528.0)
    z_eye = 528.0
    socket = ag.build_forged_axe_eye(haft_c, 474.0, 582.0, pad_x=12.5, pad_y=11.0, lugs_height=22.0, style="forged_faceted")

    # Scalloped 4-cusp Dragon-Wing Membrane Blade (`-X`)!
    def root_fn(v: float):
        return (cx_eye - 14.0, (z_eye - 44.0) + 92.0 * v)

    def edge_fn(v: float):
        ang = -0.82 + 1.66 * v
        # 3 dramatic bat-wing scalloped notches creating 4 razor bone-membrane claw tips!
        scallop = -14.0 * (abs(math.sin(3.0 * math.pi * v)) ** 0.72)
        x = cx_eye - 98.0 - (68.0 + scallop) * math.cos(ang)
        z = (z_eye - 4.0) + 178.0 * math.sin(ang)
        return (x, z)

    def bow_fn(u: float, v: float):
        waist = math.sin(math.pi * u) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -34.0 * waist)

    blade, cheek = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="ribbed_dragon_wing",
        root_ht=16.5, cheek_min_ht=5.6, bevel_shoulder_u=0.76, bevel_shoulder_ht=8.8,
        edge_ht=1.0, bow_fn=bow_fn, nu=44, nv=84, spine_bevel_drop=0.28,
    )

    # 4 Bold sculpted Dragon-Wing Bone Phalanges fanning conformally from socket straight to the 4 cusp tips!
    wing_bones = []
    for v_ph in (0.04, 0.33, 0.67, 0.96):
        pts_p = np.array([cheek.eval_uv_xyz(float(u), v_ph)[[0, 2]] for u in np.linspace(0.02, 0.95, 26)])
        hw = np.linspace(5.4, 1.6, 26)
        hh = np.linspace(4.4, 1.3, 26)
        wing_bones.append(ag.sweep_conformal_cheek_rib(pts_p, cheek, half_w=hw, half_h=hh, y_embed=0.65, profile="gothic_keel", taper_tip=True))

    # V2 Upgrade: 3 Fierce Pierced Bat-Wing Fenestration Slits carved cleanly between the 4 wing phalanges!
    wing_cuts = []
    for v_sl in (0.18, 0.50, 0.82):
        p0 = cheek.eval_uv_xyz(0.24, v_sl)
        p1 = cheek.eval_uv_xyz(0.62, v_sl)
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[2] + p1[2])
        dx, dz = p1[0] - p0[0], p1[2] - p0[2]
        ln = max(math.hypot(dx, dz), 1.0)
        ux, uz = dx / ln, dz / ln
        px, pz = -uz, ux
        ths = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
        poly = [(mx + 0.44 * ln * math.cos(a) * ux + 6.8 * math.sin(a) * px,
                 mz + 0.44 * ln * math.cos(a) * uz + 6.8 * math.sin(a) * pz) for a in ths]
        c_sl, f_sl = ag.build_pierced_cheek_window(poly, cheek, bevel_out=1.3, bevel_y=2.3, rim_hw=2.4, rim_hh=2.1, rim_profile="gothic_keel")
        wing_cuts.append(c_sl)
        wing_bones.append(f_sl)

    # Twin Sweeping Dragon-Horns curling dramatically upward & backward over the heavy socket!
    horns = []
    for sgn_y in (+1.0, -1.0):
        h_pts = ag.sample_bezier_3d(
            [cx_eye - 4.0, sgn_y * 12.0, 566.0],
            [cx_eye + 18.0, sgn_y * 22.0, 616.0],
            [cx_eye + 52.0, sgn_y * 18.0, 646.0],
            [cx_eye + 86.0, sgn_y * 10.0, 636.0],
            26,
        )
        horns.append(ag.sweep_3d_sculpted_arm(h_pts, np.linspace(11.0, 1.5, 26), np.linspace(9.5, 1.4, 26), profile="gothic_keel", taper_tip=True))

    # Wicked Downward-Curving Dragon-Talon Rear Poll (`+X`) + sculpted armored Wyrm-Brow cheek ridges!
    talon = ag.build_beak_spike_poll(cx_eye + 16.0, z_eye + 4.0, length_x=108.0, drop_z=-48.0, base_hw=15.0, base_hh=11.0, direction_x=+1.0, profile="gothic_keel")
    crest_pts = ag.sample_bezier_3d([cx_eye - 22.0, 0.0, 578.0], [cx_eye + 6.0, 0.0, 608.0], [cx_eye + 32.0, 0.0, 594.0], [cx_eye + 44.0, 0.0, 558.0], 20)
    crest = ag.sweep_3d_sculpted_arm(crest_pts, np.linspace(8.0, 5.5, 20), np.linspace(10.0, 7.0, 20), profile="gothic_keel")
    # Armored Wyrm cheek-brow scales flanking BOTH ±Y faces of the heavy socket!
    brow_parts = []
    for dz_b, r_b in ((-22.0, 26.0), (0.0, 28.0), (22.0, 25.0)):
        b_pts = ag.sample_bezier_3d([cx_eye - 22.0, 23.0, z_eye + dz_b - 6.0], [cx_eye, 27.5, z_eye + dz_b + 8.0], [cx_eye + 22.0, 24.0, z_eye + dz_b - 4.0], [cx_eye + 26.0, 18.0, z_eye + dz_b - 10.0], 16)
        br = ag.sweep_3d_sculpted_arm(b_pts, 4.0, 3.6, profile="gothic_keel", taper_both=True)
        brow_parts.extend([br, ag.mirror_y(br)])

    # Barbed Dragon-Tail Spade Pommel (`Z = 0..64`)!
    cx_p, _ = haft_c.center_and_tilt_deg(58.0)
    tail_poly = [(0.0, 0.0), (28.0, 32.0), (14.0, 42.0), (18.0, 62.0), (-18.0, 62.0), (-14.0, 42.0), (-28.0, 32.0)]
    pom = ag.make_beveled_xz_cutter(tail_poly, half_depth_y=12.5, bevel_out=-5.5, bevel_y=9.5).translate([cx_p, 0.0, 0.0])
    pom_collar = ag.build_haft_collar(haft_c, 68.0, height=16.0, radial_pad=4.2, style="gothic_octagonal")
    top_collar = ag.build_haft_collar(haft_c, 466.0, height=18.0, radial_pad=4.8, style="gothic_octagonal")
    return ag.batch_union([pom, pom_collar, haft, scales, top_collar, socket, crest, *brow_parts, *horns, talon, ag.batch_diff(blade, wing_cuts), *wing_bones])


# ==============================================================================
# A06 (V2 OVERHAUL): CYBER-RONIN CNC PLASMA SPLIT-BLADE VIBRO-AXE
# ==============================================================================
def build_a06_cyber_ronin_plasma_axe() -> mf.Manifold:
    """
    V2 Collector-Grade Overhaul of A06 Cyber-Ronin Plasma Vibro-Axe:
      - KILLS flat blank rectangular housing & rear block!
      - Multi-tiered CNC aerospace armor chassis w/ recessed diagonal panel seams, raised octagonal
        reactor-core capacitor hub, chamfered dorsal Picatinny/cooling rail, and twin angled
        hydraulic shock-absorber pistons bracing the haft into the head!
      - Bold 18 mm WIDE pierced split-blade plasma trench bridged by 4 heavy angled CNC cryo-capacitor
        struts + recessed diagonal louver cooling vents + 12 countersunk Allen hex bolts!
      - Louvered multi-stage rear thruster ram poll w/ twin hydraulic recoil rods & exhaust cowl!
    """
    haft_c = ag.AxeHaftCarrier(60.0, 562.0, rx_mid=16.5, ry_mid=13.5, section_power=3.0)
    haft = haft_c.build_haft_manifold(facets=6, n_z=52)
    slot_cuts = [mf.Manifold.cube([11.0, 40.0, 44.0], center=True).translate([0.0, 0.0, zs]) for zs in (140.0, 215.0, 290.0, 365.0)]
    haft_skel = ag.batch_diff(haft, slot_cuts)
    conduits = sdk.build_external_conduit_pipes(haft_c, 92.0, 456.0, pipe_r=3.8, radial_off=5.2, clamp_zs=(102.0, 178.0, 252.0, 328.0, 408.0))
    pom = sdk.build_cnc_carabiner_pommel(x_center=0.0, z_top=66.0, outer_rx=24.0, outer_rz=25.0)

    # Multi-Tiered Chamfered CNC Aerospace Weapon Core Chassis (`Z = 466..576`)!
    z_eye = 522.0
    socket_poly = [(-28.0, 466.0), (26.0, 466.0), (36.0, 492.0), (36.0, 554.0), (24.0, 576.0), (-26.0, 576.0)]
    socket = ag.make_beveled_xz_cutter(socket_poly, half_depth_y=20.0, bevel_out=-5.5, bevel_y=7.5)
    # Recessed diagonal aerospace panel seam grooves & octagonal reactor-core hub on BOTH ±Y faces!
    seam_cuts = [
        mf.Manifold.cube([58.0, 6.0, 2.8], center=True).rotate([0.0, 24.0, 0.0]).translate([2.0, 19.5, z_eye + 28.0]),
        mf.Manifold.cube([58.0, 6.0, 2.8], center=True).rotate([0.0, -24.0, 0.0]).translate([2.0, 19.5, z_eye - 28.0]),
    ]
    seam_cuts += [ag.mirror_y(c) for c in seam_cuts]
    socket = ag.batch_diff(socket, seam_cuts)

    # Raised octagonal CNC plasma-reactor hub + countersunk ring bolts on BOTH ±Y housing cheeks!
    hub_core = ag.revolve_profile_rz(
        [(0.0, -23.5), (15.0, -23.5), (20.5, -19.0), (20.5, +19.0), (15.0, +23.5), (0.0, +23.5)], segs=8,
    ).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([2.0, 0.0, z_eye])
    hub_ring_cut = mf.Manifold.cylinder(52.0, 9.5, 9.5, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([90.0, 0.0, 0.0]).translate([2.0, 26.0, z_eye])
    hub_inner_pin = mf.Manifold.cylinder(42.0, 5.2, 5.2, circular_segments=6).rotate([90.0, 0.0, 0.0]).translate([2.0, 21.0, z_eye])
    chassis_parts = [socket, ag.batch_diff(hub_core, [hub_ring_cut]), hub_inner_pin]

    # Chamfered CNC Dorsal Fin-Rail crowning the top of the housing (`Z = 574..598`)!
    for xr in np.linspace(-20.0, 26.0, 5):
        chassis_parts.append(mf.Manifold.cube([5.8, 16.0, 18.0], center=True).rotate([0.0, -18.0, 0.0]).translate([float(xr), 0.0, 582.0]))
    chassis_parts.append(ag.make_beveled_xz_cutter([(-26.0, 574.0), (28.0, 574.0), (24.0, 584.0), (-22.0, 584.0)], half_depth_y=12.0, bevel_out=-2.2, bevel_y=3.5))

    # Twin Angled Hydraulic Brace Struts linking upper haft (`Z=408`) cleanly into blade chin & rear thruster!
    st_f = ag.sweep_3d_sculpted_arm(ag.sample_bezier_3d([-16.0, 0.0, 412.0], [-36.0, 0.0, 424.0], [-48.0, 0.0, 444.0], [-56.0, 0.0, 466.0], 14), 4.6, 5.6, profile="cnc_hex")
    st_b = ag.sweep_3d_sculpted_arm(ag.sample_bezier_3d([16.0, 0.0, 412.0], [38.0, 0.0, 430.0], [54.0, 0.0, 462.0], [60.0, 0.0, 496.0], 14), 4.6, 5.6, profile="cnc_hex")
    chassis_parts.extend([st_f, st_b])

    # Hard-Surface CNC Split-Plate Blade (`-X`)!
    def root_fn(v: float):
        return (-22.0, (z_eye - 50.0) + 100.0 * v)

    def edge_fn(v: float):
        z = (z_eye - 128.0) + 252.0 * v
        x = -146.0 - 28.0 * math.sin(math.pi * (0.08 + 0.84 * v))
        return (x, z)

    def bow_fn(u: float, v: float):
        step = math.sin(math.pi * u) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -26.0 * step)

    blade, cheek = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="cnc_split_plate",
        root_ht=16.5, cheek_min_ht=7.2, bevel_shoulder_u=0.77, bevel_shoulder_ht=9.6,
        edge_ht=1.05, bow_fn=bow_fn, nu=44, nv=68, spine_bevel_drop=0.40,
    )

    # BOLD WIDE PIERCED PLASMA-CONDUIT ARC SLOT (`u in 0.50..0.68`) separating outer cutting rail from inner core!
    slot_poly = []
    for vs in np.linspace(0.11, 0.89, 20):
        p = cheek.eval_uv_xyz(0.68, float(vs))
        slot_poly.append((float(p[0]), float(p[2])))
    for vs in np.linspace(0.89, 0.11, 20):
        p = cheek.eval_uv_xyz(0.50, float(vs))
        slot_poly.append((float(p[0]), float(p[2])))
    c_plasma, f_plasma = ag.build_pierced_cheek_window(slot_poly, cheek, bevel_out=1.4, bevel_y=2.6, rim_hw=3.0, rim_hh=2.4, rim_profile="cnc_hex")

    # 4 Heavy Angled CNC Cryo-Capacitor Bridge Struts spanning boldly across the wide plasma slot!
    fin_parts = [f_plasma]
    for vf in (0.22, 0.41, 0.59, 0.78):
        p_in = cheek.eval_uv_xyz(0.44, vf)
        p_out = cheek.eval_uv_xyz(0.74, vf + 0.04)
        pts_f = np.array([[p_in[0], 0.0, p_in[2]], [0.5*(p_in[0]+p_out[0]), 0.0, 0.5*(p_in[2]+p_out[2])], [p_out[0], 0.0, p_out[2]]])
        fin_parts.append(ag.sweep_3d_sculpted_arm(pts_f, 4.4, 8.2, profile="cnc_hex"))

    # Recessed secondary cheek vent window (`u in 0.22..0.40`) + 8 Countersunk Allen Hex Bolts!
    v_poly = []
    for vs in np.linspace(0.32, 0.68, 12):
        p = cheek.eval_uv_xyz(0.38, float(vs))
        v_poly.append((float(p[0]), float(p[2])))
    for vs in np.linspace(0.68, 0.32, 12):
        p = cheek.eval_uv_xyz(0.22, float(vs))
        v_poly.append((float(p[0]), float(p[2])))
    c_vent, f_vent = ag.build_pierced_cheek_window(v_poly, cheek, bevel_out=1.2, bevel_y=2.2, rim_hw=2.8, rim_hh=2.2, rim_profile="cnc_hex")
    fin_parts.append(f_vent)
    # 3 crisp diagonal louver slats inside the secondary cheek vent!
    for vl in (0.40, 0.50, 0.60):
        pa, pb = cheek.eval_uv_xyz(0.20, vl - 0.02), cheek.eval_uv_xyz(0.40, vl + 0.02)
        fin_parts.append(ag.sweep_3d_sculpted_arm(np.array([[pa[0], 0.0, pa[2]], [0.5*(pa[0]+pb[0]), 0.0, 0.5*(pa[2]+pb[2])], [pb[0], 0.0, pb[2]]]), 2.2, 6.2, profile="cnc_hex"))

    for ub, vb in ((0.16, 0.22), (0.16, 0.78), (0.44, 0.18), (0.44, 0.50), (0.44, 0.82), (0.74, 0.14), (0.74, 0.86)):
        pb = cheek.eval_uv_xyz(ub, vb)
        fin_parts.append(sdk.build_cnc_hex_bolt_xz(float(pb[0]), float(pb[2]), float(pb[1]) + 0.6, r_head=3.6, depth=2.3))

    # Multi-Stage Louvered Rear Hydraulic Impact-Thruster Poll (`+X`) — ZERO flat box!
    poll_body = ag.make_beveled_xz_cutter(
        [(28.0, z_eye - 28.0), (84.0, z_eye - 24.0), (96.0, z_eye - 16.0), (96.0, z_eye + 16.0), (84.0, z_eye + 24.0), (28.0, z_eye + 28.0)],
        half_depth_y=16.5, bevel_out=-4.0, bevel_y=6.0,
    )
    # 3 deep machined cooling-fin grooves sliced vertically across the rear thruster body!
    thr_cuts = [mf.Manifold.cube([4.8, 42.0, 44.0], center=True).translate([float(xg), 0.0, z_eye]) for xg in (46.0, 58.0, 70.0)]
    poll_core_rod = mf.Manifold.cylinder(72.0, 11.5, 11.5, circular_segments=8).rotate([0.0, 90.0, 0.0]).translate([24.0, 0.0, z_eye])
    poll_louvered = ag.batch_union([ag.batch_diff(poll_body, thr_cuts), poll_core_rod])
    # Twin stepped outer hydraulic recoil cylinders w/ hex collars + tapered exhaust thruster nozzle!
    pistons = []
    for sz in (-20.0, +20.0):
        pistons.append(mf.Manifold.cylinder(62.0, 5.8, 5.8, circular_segments=12).rotate([0.0, 90.0, 0.0]).translate([24.0, 0.0, z_eye + sz]))
        pistons.append(mf.Manifold.cylinder(12.0, 8.2, 8.2, circular_segments=6).rotate([0.0, 90.0, 0.0]).translate([44.0, 0.0, z_eye + sz]))
    nozzle = ag.revolve_profile_rz([(0.0, 0.0), (15.5, 0.0), (18.5, 8.0), (13.0, 18.0), (15.0, 22.0), (0.0, 22.0)], segs=8).rotate([0.0, 90.0, 0.0]).translate([92.0, 0.0, z_eye])

    return ag.batch_union([pom, haft_skel, conduits, *chassis_parts, ag.batch_diff(blade, [c_plasma, c_vent]), *fin_parts, poll_louvered, *pistons, nozzle])


# ==============================================================================
# A07: CELESTIAL SOLSTICE DUAL-MOUNT CRESCENT BARDICHE
# ==============================================================================
def build_a07_celestial_solstice_bardiche() -> mf.Manifold:
    """
    Monumental 315 mm Tall Celestial Crescent-Moon Ceremonial Bardiche (`C10`-inspired!):
      - Dramatic elongated sweeping crescent-moon bardiche blade (`Z = 370 .. 685`!) floating
        cleanly off the haft via TWO sweeping baroque scroll-arch sockets (`open architectural bay`!)
      - Conformal faceted 8-Point Celestial Starburst Medallion + double concentric Pearl Milgrain arcs!
      - Twin sweeping upturned Crescent-Moon Counter-Horns flaring off the rear (`+X`) of the twin collars!
      - 12-flute helically twisted bronze ceremonial shaft + turned baroque molding collars + Crescent Pommel!
    """
    haft_c = ag.AxeHaftCarrier(58.0, 588.0, rx_mid=14.8, ry_mid=14.8)
    haft = haft_c.build_haft_manifold(n_theta=72, n_z=96, flute_count=12, flute_depth=1.25, flute_twist_deg=420.0)
    # Turned top finial spear-cap on the ceremonial haft (`Z = 584..632`)
    haft_cap = ag.build_crown_finial(0.0, 584.0, height=50.0, base_r=15.0, style="clockwork_needle")

    # Elongated 315 mm Sweeping Crescent-Moon Bardiche Blade (`-X`, centered around `Z = 528`)!
    z_mid = 528.0
    def root_fn(v: float):
        # Inner concave crescent spine arching boldly away from the haft (`X = -52..-104`), creating real open air!
        ang = -0.78 + 1.56 * v
        x = -34.0 - 52.0 * (1.0 - math.cos(ang)) - 22.0
        z = z_mid + 126.0 * math.sin(ang)
        return (x, z)

    def edge_fn(v: float):
        # Outer sweeping 315 mm razor crescent-moon cutting arc!
        ang = -0.88 + 1.76 * v
        x = -68.0 - 74.0 * math.cos(ang)
        z = z_mid + 196.0 * math.sin(ang)
        return (x, z)

    blade, cheek = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="hollow_forged",
        root_ht=11.5, cheek_min_ht=5.2, bevel_shoulder_u=0.72, bevel_shoulder_ht=8.2,
        edge_ht=0.98, nu=38, nv=84, spine_bevel_drop=0.26,
    )

    # Conformal 8-Point Celestial Starburst Medallion + Concentric Pearl Milgrain Beaded Arcs!
    p_st = cheek.eval_uv_xyz(0.42, 0.50)
    star_med = sdk.build_conformal_starburst_on_cheek(cheek, float(p_st[0]), float(p_st[2]), r_outer=24.0, y_embed=-0.55)
    sh_pts = np.array([cheek.eval_uv_xyz(0.72, float(v))[[0, 2]] for v in np.linspace(0.05, 0.95, 52)])
    sh_rib = ag.sweep_conformal_cheek_rib(sh_pts, cheek, half_w=2.6, half_h=2.0, y_embed=0.30, profile="gothic_keel")
    mil_pts = np.array([cheek.eval_uv_xyz(0.64, float(v))[[0, 2]] for v in np.linspace(0.08, 0.92, 30)])
    mil_arc = sdk.build_conformal_milgrain_arc(cheek, mil_pts, bead_r=2.0, y_embed=0.25, bilateral=True)
    # Inner concave crescent spine rim molding
    in_pts = np.array([cheek.eval_uv_xyz(0.06, float(v))[[0, 2]] for v in np.linspace(0.04, 0.96, 44)])
    in_rib = ag.sweep_conformal_cheek_rib(in_pts, cheek, half_w=3.2, half_h=2.6, y_embed=0.35, profile="gothic_keel")

    # TWO Monumental Sweeping Baroque Scroll-Arch Socket Mounts anchoring the Crescent Blade cleanly to the Haft!
    mounts = []
    for z_m, v_m, z_arc in ((574.0, 0.72, +16.0), (482.0, 0.28, -16.0)):
        p_t = cheek.eval_uv_xyz(0.10, v_m)
        # Main arched strut from haft collar -> crescent spine
        m_pts = ag.sample_bezier_3d(
            [0.0, 0.0, z_m], [-24.0, 0.0, z_m + 0.4 * z_arc],
            [0.65 * float(p_t[0]), 0.0, float(p_t[2]) + 0.4 * z_arc], [float(p_t[0]) - 8.0, 0.0, float(p_t[2])],
            24,
        )
        mounts.append(ag.sweep_3d_sculpted_arm(m_pts, np.linspace(8.2, 5.2, 24), np.linspace(9.5, 6.2, 24), profile="gothic_keel"))
        mounts.append(ag.build_haft_collar(haft_c, z_m, height=22.0, radial_pad=5.8, style="beaded_molding"))
        # Upturned / Downturned Celestial Crescent-Moon Counter-Horn flaring off the `+X` rear of each collar!
        sgn = +1.0 if z_arc > 0 else -1.0
        ch_pts = ag.sample_bezier_3d(
            [12.0, 0.0, z_m], [36.0, 0.0, z_m + sgn * 4.0],
            [52.0, 0.0, z_m + sgn * 18.0], [56.0, 0.0, z_m + sgn * 44.0],
            20,
        )
        mounts.append(ag.sweep_3d_sculpted_arm(ch_pts, np.linspace(7.8, 1.4, 20), np.linspace(6.5, 1.3, 20), profile="gothic_keel", taper_tip=True))

    # Central baroque ogee bridge scroll linking the upper & lower mounts around the open crescent bay!
    bay_pts = ag.sample_bezier_3d([-24.0, 0.0, 482.0], [-42.0, 0.0, 506.0], [-42.0, 0.0, 550.0], [-24.0, 0.0, 574.0], 20)
    mounts.append(ag.sweep_3d_sculpted_arm(bay_pts, 3.8, 4.4, profile="gothic_keel"))

    # Upturned Crescent-Moon Finial Pommel (`Z = 0..64`, matching C10!)
    us = np.linspace(-1.0, 1.0, 44)
    ang_c = us * (0.68 * math.pi)
    c_pts = np.column_stack([28.0 * np.sin(ang_c), np.zeros(44), 28.0 - 22.0 * np.cos(ang_c)])
    env_c = np.maximum(0.14, np.cos(0.5 * math.pi * us) ** 0.80)
    pom_cres = ag.sweep_3d_sculpted_arm(c_pts, 8.0 * env_c, 7.2 * env_c, profile="gothic_keel")
    pom_stem = ag.revolve_profile_rz([(0.0, 4.0), (6.5, 12.0), (9.5, 42.0), (19.0, 56.0), (16.0, 66.0), (0.0, 66.0)], segs=32)
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 360.0, height=16.0, radial_pad=3.8, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 210.0, height=16.0, radial_pad=3.8, style="beaded_molding"),
    ])
    return ag.batch_union([pom_cres, pom_stem, haft, haft_cap, collars, *mounts, blade, star_med, sh_rib, mil_arc, in_rib])


# ==============================================================================
# A08: HIGHLAND BRIGID CELTIC KNOTWORK LOCHABER BROADAXE
# ==============================================================================
def build_a08_highland_celtic_lochaber() -> mf.Manifold:
    """
    Historic Scottish/Irish Highland Sparth / Lochaber Broadaxe w/ Insular Celtic Metalwork:
      - Tall sweeping asymmetric Lochaber broadaxe blade (`-X`) peaking high above the eye
      - Pierced Ringed Irish Celtic High-Cross aperture cleanly framed in beveled moldings
      - True 3D conformal Celtic over-under knotwork borders + embossed Ringed Celtic Triquetra!
      - Iconic curved Highland Lochaber Scaling-Hook rear poll (`+X`)
      - Ergonomic oval haft wrapped in Insular Irish `double_grooved` Darboux Celtic plait + Ringed Cross Pommel!
    """
    def curve_x(s):
        return -5.5 * np.sin(math.pi * s)

    haft_c = ag.AxeHaftCarrier(56.0, 608.0, rx_mid=17.2, ry_mid=12.6, curve_x_fn=curve_x)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=76)
    celtic_grip = ag.build_darboux_haft_wrap(
        haft_c, z0=76.0, z1=288.0, n_strands=4, turns=2.0, ribbon_w=5.2, ribbon_h=1.9,
        over_under_amp=0.85, y_embed=0.30, profile="double_grooved",
    )

    cx_eye, _ = haft_c.center_and_tilt_deg(534.0)
    z_eye = 534.0
    socket = ag.build_forged_axe_eye(haft_c, 482.0, 592.0, pad_x=11.0, pad_y=9.5, lugs_height=18.0, style="forged_faceted")
    cap = ag.build_crown_finial(cx_eye, 590.0, height=44.0, base_r=14.0, style="gothic_spire")

    # Tall Sweeping Highland Sparth / Lochaber Broadaxe Blade (`-X`, high upward toe peak `Z ~ 658`!)
    def root_fn(v: float):
        return (cx_eye - 14.0, (z_eye - 48.0) + 106.0 * v)

    def edge_fn(v: float):
        ang = -0.68 + 1.50 * v
        # Broad upward-sweeping Scottish Lochaber silhouette peaking sharp & high at `v=1`!
        x = cx_eye - 102.0 - 54.0 * math.cos(ang) + 28.0 * (v ** 2.6)
        z = (z_eye + 6.0) + 158.0 * math.sin(ang) + 22.0 * (v ** 1.8)
        return (x, z)

    def bow_fn(u: float, v: float):
        waist = math.sin(math.pi * u) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -22.0 * waist)

    blade, cheek = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="hollow_forged",
        root_ht=15.5, cheek_min_ht=5.6, bevel_shoulder_u=0.75, bevel_shoulder_ht=8.8,
        edge_ht=1.0, bow_fn=bow_fn, nu=42, nv=76, spine_bevel_drop=0.32,
    )

    # Pierced Ringed Irish Celtic High-Cross Aperture centered in the tall broadaxe cheek!
    p_hc = cheek.eval_uv_xyz(0.42, 0.56)
    cx_hc, cz_hc = float(p_hc[0]), float(p_hc[2])
    r_hc = 21.5
    ths = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    hc_poly = [(cx_hc + r_hc * math.cos(a), cz_hc + r_hc * math.sin(a)) for a in ths]
    c_hc, f_hc = ag.build_pierced_cheek_window(hc_poly, cheek, bevel_out=1.4, bevel_y=2.5, rim_hw=3.2, rim_hh=2.6, rim_profile="gothic_keel")
    # Celtic High-Cross arms + ringed halo spanning through BOTH ±Y faces of the pierced window!
    y_hc = max(5.4, float(cheek.eval_y(cx_hc, cz_hc)))
    arm_v = ag.sweep_3d_sculpted_arm(np.array([[cx_hc, 0.0, cz_hc - r_hc - 3.0], [cx_hc, 0.0, cz_hc], [cx_hc, 0.0, cz_hc + r_hc + 3.0]]), 3.6, y_hc * 0.85, profile="forged_octagonal")
    arm_h = ag.sweep_3d_sculpted_arm(np.array([[cx_hc - r_hc - 3.0, 0.0, cz_hc], [cx_hc, 0.0, cz_hc], [cx_hc + r_hc + 3.0, 0.0, cz_hc]]), 3.6, y_hc * 0.85, profile="forged_octagonal")
    in_halo = ag.sweep_3d_sculpted_arm(
        np.column_stack([cx_hc + (r_hc * 0.56) * np.cos(ths), np.zeros(40), cz_hc + (r_hc * 0.56) * np.sin(ths)]),
        2.6, y_hc * 0.78, profile="forged_octagonal", closed_loop=True,
    )

    # True 3D Conformal Celtic Over-Under Interlace Borders along bevel arc + upper spine + socket eye boss!
    braid_arc = sdk.build_norse_braided_cheek_border(
        cheek, np.array([cheek.eval_uv_xyz(0.68, float(v))[[0, 2]] for v in np.linspace(0.08, 0.92, 64)]),
        amp_perp=3.8, n_waves=7.5, ribbon_hw=1.8, ribbon_hh=1.6, over_under_dy=0.72,
    )
    braid_top = sdk.build_norse_braided_cheek_border(
        cheek, np.array([cheek.eval_uv_xyz(float(u), 0.88)[[0, 2]] for u in np.linspace(0.08, 0.64, 40)]),
        amp_perp=3.0, n_waves=4.0, ribbon_hw=1.6, ribbon_hh=1.45, over_under_dy=0.62,
    )
    p_tr = cheek.eval_uv_xyz(0.36, 0.24)
    tri_flat = nk.make_over_under_triquetra_flat(0.0, 0.0, radius=15.5, z_mid=2.6, z_amp=1.1, half_w=1.85, half_thick=1.5, include_ring=True).scale([1.0 / nk.XC, 1.0, 1.0])
    tri_conf = ag.conform_xy_relief_to_cheek(tri_flat, cheek, float(p_tr[0]), float(p_tr[2]), y_embed=-0.85, bilateral=True)
    # Embossed Ringed Celtic Boss centered cleanly on BOTH ±Y faces of the forged Lochaber socket eye!
    eye_tri = ag.orient_xy_relief_to_xz_bilateral(
        nk.make_over_under_triquetra_flat(0.0, 0.0, radius=15.0, z_mid=2.4, z_amp=1.0, half_w=1.8, half_thick=1.5, include_ring=True).scale([1.0 / nk.XC, 1.0, 1.0]),
        cx_eye, z_eye, y_offset=22.4, mirror_both_sides=True,
    )

    # Iconic Curved Highland Lochaber Scaling-Hook Rear Poll (`+X`, sweeping out then hooking cleanly down!)
    hook_pts = ag.sample_bezier_3d(
        [cx_eye + 14.0, 0.0, z_eye + 26.0],
        [cx_eye + 72.0, 0.0, z_eye + 32.0],
        [cx_eye + 94.0, 0.0, z_eye - 10.0],
        [cx_eye + 62.0, 0.0, z_eye - 44.0],
        30,
    )
    lochaber_hook = ag.sweep_3d_sculpted_arm(hook_pts, np.linspace(11.0, 2.2, 30), np.linspace(8.2, 1.8, 30), profile="forged_octagonal", taper_tip=True)

    # Ringed Celtic Medallion Pommel (`Z = 0..60`)!
    cx_p, _ = haft_c.center_and_tilt_deg(58.0)
    pom_ring = ag.sweep_3d_sculpted_arm(
        np.column_stack([22.0 * np.cos(ths), np.zeros(40), 26.0 + 22.0 * np.sin(ths)]),
        5.5, 7.2, profile="forged_octagonal", closed_loop=True,
    )
    pom_tri = ag.orient_xy_relief_to_xz_bilateral(
        nk.make_over_under_triquetra_flat(0.0, 0.0, radius=18.5, z_mid=4.0, z_amp=1.5, half_w=2.4, half_thick=2.2, include_ring=False).scale([1.0 / nk.XC, 1.0, 1.0]),
        0.0, 26.0, y_offset=0.0, mirror_both_sides=True,
    )
    pom_neck = ag.revolve_profile_rz([(0.0, 44.0), (15.0, 44.0), (19.0, 56.0), (17.0, 64.0), (0.0, 64.0)], segs=32, scale_x=1.18, scale_y=0.84)
    pom = ag.batch_union([pom_ring, pom_tri, pom_neck]).translate([cx_p, 0.0, 0.0])

    langets = ag.build_riveted_langets(haft_c, 360.0, 502.0, strap_half_w=7.5, strap_thick=3.2, n_rivets=4, on_xy_faces="Y", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 476.0, height=15.0, radial_pad=4.0, style="twisted_rope"),
        ag.build_haft_collar(haft_c, 290.0, height=15.0, radial_pad=4.0, style="twisted_rope"),
        ag.build_haft_collar(haft_c, 74.0, height=14.0, radial_pad=3.8, style="twisted_rope"),
    ])
    return ag.batch_union([pom, haft, celtic_grip, langets, collars, socket, eye_tri, cap, lochaber_hook, ag.batch_diff(blade, [c_hc]), f_hc, arm_v, arm_h, in_halo, braid_arc, braid_top, tri_conf])


# ==============================================================================
# A09: LEVIATHAN KRAKEN-TENTACLE BOARDING TOMAHAWK
# ==============================================================================
def build_a09_leviathan_kraken_tomahawk() -> mf.Manifold:
    """
    Agile Compact Nautical Kraken Boarding-Tomahawk (`~548 mm` predator silhouette!):
      - Wicked hooked crescent boarding-axe blade (`-X`) w/ deep wave-scalloped fuller & anchor-fluke bevel
      - Sharp forged Ship-Anchor Fluke rear spike (`+X`) w/ cross-bar lug
      - TRUE VOLUMETRIC BCC `level_set` + Taubin Coiling Kraken Tentacles wrapping organically around
        the eye and spiraling down the upper haft, studded with raised 3D suction-cup rings!
      - Nautical rope-lashed ergonomic curved haft + Abyssal Pearl clutched in 4 Kraken-Tip Claws Pommel!
    """
    def curve_x(s):
        # Agile predatory tomahawk forward-weighted bend!
        return -10.5 * np.sin(math.pi * s) + 7.0 * (s ** 1.8)

    haft_c = ag.AxeHaftCarrier(56.0, 520.0, rx_mid=16.0, ry_mid=12.6, curve_x_fn=curve_x)
    haft = haft_c.build_haft_manifold(n_theta=60, n_z=76, grip_z_range=(70.0, 232.0), grip_rib_count=18, grip_rib_depth=1.45)

    cx_eye, _ = haft_c.center_and_tilt_deg(472.0)
    z_eye = 472.0

    # Wicked Hooked Boarding-Tomahawk Blade (`-X`, sharp forward-curving bearded predator silhouette!)
    def root_fn(v: float):
        return (cx_eye - 12.0, (z_eye - 26.0) + 58.0 * v)

    def edge_fn(v: float):
        ang = -0.78 + 1.34 * v
        # Lower hook drops boldly like a nautical boarding hook!
        x = cx_eye - 92.0 - 48.0 * math.cos(ang)
        z = (z_eye - 36.0) + 118.0 * math.sin(ang)
        return (x, z)

    def bow_fn(u: float, v: float):
        throat = ((1.0 - v) ** 1.8) * math.sin(math.pi * (u ** 0.78))
        return (12.0 * throat, 46.0 * throat)

    blade, cheek = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="hollow_forged",
        root_ht=15.0, cheek_min_ht=5.2, bevel_shoulder_u=0.73, bevel_shoulder_ht=8.6,
        edge_ht=1.0, bow_fn=bow_fn, nu=40, nv=70, spine_bevel_drop=0.30,
    )
    # Conformal wave-crested fuller border molding along the boarding-axe cheek!
    sh_pts = np.array([cheek.eval_uv_xyz(0.73, float(v))[[0, 2]] for v in np.linspace(0.05, 0.95, 40)])
    sh_rib = ag.sweep_conformal_cheek_rib(sh_pts, cheek, half_w=2.4, half_h=1.9, y_embed=0.30, profile="gothic_keel")

    # Sharp Forged Ship-Anchor Fluke Rear Boarding Spike (`+X`)!
    anchor_spike = ag.build_beak_spike_poll(cx_eye + 14.0, z_eye + 6.0, length_x=96.0, drop_z=-34.0, base_hw=13.5, base_hh=9.5, direction_x=+1.0, profile="forged_octagonal")
    # Classic nautical anchor fluke barb flaring cleanly halfway down the spike!
    fluke_barb = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([cx_eye + 64.0, 0.0, z_eye - 2.0], [cx_eye + 54.0, 0.0, z_eye - 22.0], [cx_eye + 42.0, 0.0, z_eye - 34.0], [cx_eye + 32.0, 0.0, z_eye - 36.0], 14),
        np.linspace(7.0, 1.4, 14), np.linspace(5.5, 1.2, 14), profile="gothic_keel", taper_tip=True,
    )

    # TRUE VOLUMETRIC BCC `level_set` + TAUBIN COILING KRAKEN TENTACLE SOCKET (`Z = 270..532`)!
    capsules = []
    capsules.append(((cx_eye, 0.0, 424.0), (cx_eye, 0.0, 524.0), 21.0, 24.0))
    # 2 thick muscular Kraken tentacles erupting out of the axe eye and coiling tightly DOWN the upper haft!
    sucker_spheres = []
    for k_t, ph0 in enumerate((0.2, math.pi + 0.2)):
        n_seg = 16
        zs_t = np.linspace(516.0, 276.0, n_seg)
        st_t = np.linspace(0.0, 1.0, n_seg)
        ths_t = ph0 + 2.0 * math.pi * 1.45 * st_t
        rad_off = 5.5 + 3.0 * (1.0 - st_t)
        pts_t = haft_c.eval_xyz(ths_t, zs_t, rad_off)
        rs_t = np.linspace(11.5, 3.6, n_seg)
        for i in range(n_seg - 1):
            capsules.append((tuple(pts_t[i]), tuple(pts_t[i + 1]), float(rs_t[i]), float(rs_t[i + 1])))
        # Raised 3D Kraken suction cups marching along the outer belly of each tentacle!
        for i in range(1, n_seg - 2):
            P_s, _, _, N_s = haft_c.eval_frame(np.array([ths_t[i]]), np.array([zs_t[i]]))
            p_cup = pts_t[i] + N_s[0] * (rs_t[i] * 0.78)
            sucker_spheres.append((tuple(p_cup), float(rs_t[i] * 0.48)))

    # 2 sweeping Kraken tentacles clutching tightly across BOTH ±Y cheeks of the boarding-axe blade!
    for sgn_y in (+1.0, -1.0):
        t_bl = ag.sample_bezier_3d(
            [cx_eye - 4.0, sgn_y * 16.0, z_eye + 28.0],
            [cx_eye - 44.0, sgn_y * 20.0, z_eye + 18.0],
            [cx_eye - 76.0, sgn_y * 14.0, z_eye - 18.0],
            [cx_eye - 56.0, sgn_y * 12.0, z_eye - 52.0],
            10,
        )
        r_bl = np.linspace(9.5, 3.2, 10)
        for i in range(9):
            capsules.append((tuple(t_bl[i]), tuple(t_bl[i + 1]), float(r_bl[i]), float(r_bl[i + 1])))
        # Upper curling Kraken crest tentacle crowning the axe top!
        t_cr = ag.sample_bezier_3d(
            [cx_eye, sgn_y * 10.0, 514.0],
            [cx_eye - 22.0, sgn_y * 12.0, 542.0],
            [cx_eye + 14.0, sgn_y * 8.0, 558.0],
            [cx_eye + 36.0, sgn_y * 4.0, 536.0],
            8,
        )
        r_cr = np.linspace(9.2, 2.8, 8)
        for i in range(7):
            capsules.append((tuple(t_cr[i]), tuple(t_cr[i + 1]), float(r_cr[i]), float(r_cr[i + 1])))

    kraken_sdf = ag.build_smax_organic_skeleton(
        capsules=capsules, spheres=sucker_spheres,
        k_blend=5.2, edge_length=1.80, taubin_steps=14, max_tris=125_000, ridge_amp=0.18,
    )

    # Abyssal Pearl Clutched in 4 Curled Kraken-Tip Claws Pommel (`Z = 0..64`)!
    cx_p, _ = haft_c.center_and_tilt_deg(58.0)
    pearl = mf.Manifold.sphere(15.5, circular_segments=28).translate([0.0, 0.0, 22.0])
    claws = []
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        c_pts = ag.sample_bezier_3d(
            [16.0 * ca, 14.0 * sa, 62.0], [22.0 * ca, 20.0 * sa, 38.0],
            [20.0 * ca, 18.0 * sa, 14.0], [8.0 * ca, 7.0 * sa, 2.0], 18,
        )
        claws.append(ag.sweep_3d_sculpted_arm(c_pts, np.linspace(5.5, 1.8, 18), np.linspace(4.5, 1.6, 18), profile="bone_rib", taper_tip=True))
    pom_neck = ag.revolve_profile_rz([(0.0, 34.0), (13.0, 44.0), (19.0, 58.0), (17.0, 66.0), (0.0, 66.0)], segs=32, scale_x=1.15, scale_y=0.88)
    pom = ag.batch_union([pearl, *claws, pom_neck]).translate([cx_p, 0.0, 0.0])

    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 236.0, height=16.0, radial_pad=4.0, style="twisted_rope"),
        ag.build_haft_collar(haft_c, 68.0, height=15.0, radial_pad=3.8, style="twisted_rope"),
    ])
    return ag.batch_union([pom, haft, collars, kraken_sdf, blade, sh_rib, anchor_spike, fluke_barb])


# ==============================================================================
# A10: GRAND INQUISITOR FLAMBERGE SOLAR-ECLIPSE TWIN-BIT LABRYS
# ==============================================================================
def build_a10_inquisitor_flamberge_labrys() -> mf.Manifold:
    """
    Monumental Baroque-Gothic Double-Bit Executioner's Labrys w/ TRUE 3D FLAMBERGE WAVE EDGES!!
      - Symmetric Twin Crescent Bits (`±X` span `~338 mm`!) whose cutting arcs undulate in crisp
        3D sinusoidal Flame-Tongue Flamberge waves (`5.5` waves per side!)
      - Pierced Twin Pointed Flame-Arch Cheek Windows framed by beveled gothic keel rims
      - GIANT Central Pierced Solar-Eclipse Halo Ring suspending a faceted 8-Point 3D Sunburst
        core on 4 cardinal flying spires (open daylight around the eclipse sun!)
      - Soaring Flamberge Flame-Wave Thrusting Spearhead crowning the top (`Z = 566..682`)!
      - Architectural Split Twin-Spar Open-Window Upper Haft merging into a Baroque Twisted Gadroon
        Grip + Flanged Gothic Mace Pommel!
    """
    # Lower Baroque Twisted Gadroon Grip Haft (`Z = 62..298`)!
    grip_c = ag.AxeHaftCarrier(62.0, 304.0, rx_mid=16.2, ry_mid=15.2)
    grip_haft = grip_c.build_haft_manifold(n_theta=72, n_z=72, flute_count=10, flute_depth=1.45, flute_twist_deg=260.0)

    # Architectural Split Twin-Spar Open-Window Upper Haft (`Z = 296..478`, twin bowed gothic columns framing real light!)
    spar_pts = ag.sample_bezier_3d([12.0, 0.0, 294.0], [27.0, 0.0, 344.0], [27.0, 0.0, 424.0], [16.0, 0.0, 478.0], 32)
    spar_r = ag.sweep_3d_sculpted_arm(spar_pts, np.linspace(6.5, 6.2, 32), np.linspace(8.2, 7.6, 32), profile="gothic_keel")
    # 2 pointed gothic cross-cusps tying the twin upper spars together at Z=346 & Z=420!
    cross_bars = []
    for zc in (350.0, 416.0):
        arc_u = ag.sample_bezier_3d([-24.0, 0.0, zc - 6.0], [-10.0, 0.0, zc + 10.0], [10.0, 0.0, zc + 10.0], [24.0, 0.0, zc - 6.0], 18)
        cross_bars.append(ag.sweep_3d_sculpted_arm(arc_u, 3.6, 5.2, profile="gothic_keel"))
    mid_collar = ag.build_haft_collar(grip_c, 298.0, height=22.0, radial_pad=5.8, style="gothic_octagonal")

    # GIANT Central Pierced Solar-Eclipse Halo Ring (`R_in=34, R_out=48` at `Z = 520`) suspending 3D Faceted Sunburst Core!
    z_eye = 520.0
    ths = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    halo_ring = ag.sweep_3d_sculpted_arm(
        np.column_stack([42.0 * np.cos(ths), np.zeros(64), z_eye + 42.0 * np.sin(ths)]),
        8.0, 14.5, profile="gothic_keel", closed_loop=True,
    )
    # 4 cardinal flying gothic spires suspending the floating faceted 8-point Sunburst Core inside the Eclipse Halo!
    eclipse_parts = [halo_ring]
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(ang_d)
        sp_pts = np.column_stack([
            np.linspace(14.0, 42.0, 10) * math.cos(rad),
            np.zeros(10),
            z_eye + np.linspace(14.0, 42.0, 10) * math.sin(rad),
        ])
        eclipse_parts.append(ag.sweep_3d_sculpted_arm(sp_pts, 3.4, 5.6, profile="gothic_keel"))
    sun_flat = cp.build_faceted_8pt_starburst(0.0, 0.0, z_floor=0.0, r_card=25.0, r_diag=17.5, r_in=8.2, peak_h=12.5, edge_h=4.0)
    sun_3d = ag.orient_xy_relief_to_xz_bilateral(sun_flat, 0.0, z_eye, y_offset=-0.35, mirror_both_sides=True)
    eclipse_parts.append(sun_3d)

    # TRUE 3D SINUSOIDAL FLAMBERGE WAVE-EDGE TWIN CRESCENT BLADES (`±X`)!
    def root_fn(v: float):
        return (36.0, (z_eye - 36.0) + 72.0 * v)

    def edge_fn(v: float):
        ang = -0.88 + 1.76 * v
        # 5.5 Crisp Baroque Flamberge Flame-Tongue Undulations along the entire crescent cutting arc!
        env_f = min(1.0, v / 0.12) * min(1.0, (1.0 - v) / 0.12)
        flame_wave = 9.5 * math.sin(2.0 * math.pi * 5.5 * v) * env_f
        x = 96.0 + (68.0 + flame_wave) * math.cos(ang)
        z = z_eye + (156.0 + 0.45 * flame_wave) * math.sin(ang)
        return (x, z)

    def bow_fn(u: float, v: float):
        waist = math.sin(math.pi * u) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -34.0 * waist)

    blade_r, cheek_r = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="hollow_forged",
        root_ht=15.0, cheek_min_ht=5.6, bevel_shoulder_u=0.73, bevel_shoulder_ht=8.8,
        edge_ht=1.0, bow_fn=bow_fn, nu=42, nv=108, spine_bevel_drop=0.28,
    )

    # Pierced Twin Pointed Gothic Flame-Arch Cheek Window inside each Flamberge crescent bit!
    win_pts = []
    for vs in np.linspace(0.24, 0.76, 16):
        p = cheek_r.eval_uv_xyz(0.58, float(vs))
        win_pts.append((float(p[0]), float(p[2])))
    for vs in np.linspace(0.76, 0.24, 16):
        p = cheek_r.eval_uv_xyz(0.26, float(vs))
        win_pts.append((float(p[0]), float(p[2])))
    c_w, f_w = ag.build_pierced_cheek_window(win_pts, cheek_r, bevel_out=1.4, bevel_y=2.6, rim_hw=3.0, rim_hh=2.5, rim_profile="gothic_keel")
    # Central pointed gothic mullion arch dividing the pierced flame window
    p_m0 = cheek_r.eval_uv_xyz(0.22, 0.50)
    p_m1 = cheek_r.eval_uv_xyz(0.62, 0.50)
    mul = ag.sweep_3d_sculpted_arm(np.array([[p_m0[0], 0.0, p_m0[2]], [0.5*(p_m0[0]+p_m1[0]), 0.0, 0.5*(p_m0[2]+p_m1[2])], [p_m1[0], 0.0, p_m1[2]]]), 2.6, 5.2, profile="gothic_keel")
    # Conformal undulating flame-shoulder border molding!
    sh_pts = np.array([cheek_r.eval_uv_xyz(0.73, float(v))[[0, 2]] for v in np.linspace(0.04, 0.96, 68)])
    sh_rib = ag.sweep_conformal_cheek_rib(sh_pts, cheek_r, half_w=2.6, half_h=2.1, y_embed=0.30, profile="gothic_keel")

    side_r = ag.batch_union([ag.batch_diff(blade_r, [c_w]), f_w, mul, sh_rib])
    twin_blades = ag.batch_union([side_r, ag.mirror_x(side_r)])
    # Punch central circular Solar-Eclipse aperture cleanly through blades so light shines around the floating Sunburst!
    eclipse_cut = mf.Manifold.cylinder(50.0, 36.5, 36.5, circular_segments=56).rotate([90.0, 0.0, 0.0]).translate([0.0, 25.0, z_eye])
    head = ag.batch_union([ag.batch_diff(twin_blades, [eclipse_cut]), *eclipse_parts])

    # Soaring Flamberge Flame-Wave Crown Thrusting Spearhead (`Z = 560..678`)!
    us_sp = np.linspace(0.0, 1.0, 44)
    sp_rings = []
    for u in us_sp:
        z_cur = 562.0 + 116.0 * u
        env = min(1.0, u / 0.14) * min(1.0, (1.0 - u) / 0.14)
        hw = max(1.2, (16.5 * (1.0 - 0.90 * (u ** 1.15))) + 3.8 * math.sin(2.0 * math.pi * 3.0 * u) * env)
        hy = max(1.0, 8.2 * (1.0 - 0.80 * u))
        sp_rings.append(np.array([[+hw, 0.0, z_cur], [0.0, +hy, z_cur], [-hw, 0.0, z_cur], [0.0, -hy, z_cur]]))
    flam_crown = ag.loft_rings_manifold(sp_rings, cap_ends=True, name="flamberge_crown")
    crown_col = ag.revolve_profile_rz([(0.0, 558.0), (18.0, 558.0), (20.5, 566.0), (15.0, 574.0), (0.0, 574.0)], segs=8).rotate([0.0, 0.0, 22.5])

    # Flanged 6-Fin Gothic Inquisitor Mace Pommel (`Z = 0..68`)!
    pom_core = ag.revolve_profile_rz([(0.0, 0.0), (2.5, 5.0), (14.0, 26.0), (13.0, 52.0), (19.0, 62.0), (16.5, 70.0), (0.0, 70.0)], segs=8)
    mace_fins = []
    for k in range(6):
        ang_d = k * 60.0
        f_pts = ag.sample_bezier_3d([8.0, 0.0, 12.0], [26.0, 0.0, 24.0], [26.0, 0.0, 42.0], [10.0, 0.0, 54.0], 16)
        mace_fins.append(ag.sweep_3d_sculpted_arm(f_pts, np.linspace(3.5, 3.5, 16) * (0.6 + 0.8 * np.sin(np.linspace(0, math.pi, 16))), 3.2, profile="gothic_keel").rotate([0.0, 0.0, ang_d]))
    pom = ag.batch_union([pom_core, *mace_fins])

    return ag.batch_union([pom, grip_haft, mid_collar, spar_r, ag.mirror_x(spar_r), *cross_bars, head, crown_col, flam_crown])


# ==============================================================================
# MASTER REGISTRY & BATCH FORGE + CYCLES OPTIX AUDIT RUNNER
# ==============================================================================
AXE_REGISTRY: List[Tuple[str, str, Callable[[], mf.Manifold]]] = [
    ("A01", "Valkyrie Bifrost Crescent",    build_a01_valkyrie_bifrost_crescent),
    ("A02", "Shogun Asanoha-Kumiko Ono",    build_a02_shogun_kumiko_ono),
    ("A03", "Khazad-Dum Dwarven Pollaxe",   build_a03_khazad_dwarven_pollaxe),
    ("A04", "Rivendell Sylvan Glaive",      build_a04_rivendell_sylvan_glaive),
    ("A05", "Obsidian Wyrm-Wing Cleaver",   build_a05_obsidian_wyrmwing_cleaver),
    ("A06", "Cyber-Ronin Plasma Vibro-Axe", build_a06_cyber_ronin_plasma_axe),
    ("A07", "Celestial Solstice Bardiche",  build_a07_celestial_solstice_bardiche),
    ("A08", "Highland Celtic Lochaber",     build_a08_highland_celtic_lochaber),
    ("A09", "Leviathan Kraken Tomahawk",    build_a09_leviathan_kraken_tomahawk),
    ("A10", "Inquisitor Flamberge Labrys",  build_a10_inquisitor_flamberge_labrys),
]


def run_forge(version_tag: str = "v1", samples: int = 36, only: List[str] | None = None) -> Dict[str, object]:
    t0 = time.perf_counter()
    drive_lab = lu.get_lab_drive_dir()
    out_dir = drive_lab / "New_Axes_10"
    stl_dir = drive_lab / "STLs" / "New_Axes_10"
    flip_dir = drive_lab / "Flipbook"
    out_dir.mkdir(parents=True, exist_ok=True)
    stl_dir.mkdir(parents=True, exist_ok=True)

    selected = [row for row in AXE_REGISTRY if (not only or row[0] in only)]
    qa_map: Dict[str, dict] = {}
    render_jobs: List[dict] = []
    meta_rows: List[Tuple[str, str, Path, Path, Path]] = []

    print(f"\n================ FORGING 10 BRAND-NEW ORIGINAL AXES ({version_tag}) ================")
    for aid, name, fn in selected:
        tb = time.perf_counter()
        slug = name.replace(" ", "_").replace("-", "_")
        stl_p = stl_dir / f"{aid}_{slug}.stl"
        m = fn()
        lu.export_manifold_stl(m, stl_p, keep_largest_island=True, max_tris=460_000)
        qa = lu.audit_axe_stl(stl_p)
        qa_map[aid] = qa
        print(
            f"  [{aid} {name}] {time.perf_counter() - tb:.1f}s | "
            f"{qa['dims_mm'][0]}x{qa['dims_mm'][1]}x{qa['dims_mm'][2]}mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}"
        )

        audit_png = out_dir / f"{aid}_{slug}_Audit3P.png"
        hero_png = out_dir / f"{aid}_{slug}_Hero.png"
        render_jobs.append({
            "stl": str(stl_p), "out": str(audit_png), "preset": "axe_audit",
            "width": 1620, "height": 840, "samples": samples,
        })
        render_jobs.append({
            "stl": str(stl_p), "out": str(hero_png), "preset": "axe_hero",
            "width": 660, "height": 880, "samples": samples,
        })
        meta_rows.append((aid, name, audit_png, hero_png, stl_p))

    tr = time.perf_counter()
    print(f"  [Cycles OPTIX] Batch rendering {len(render_jobs)} views in 1 Blender process...")
    render_weapon_batch(render_jobs, samples=samples)
    print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    # Compose individual labeled Audit Cards + load full 10-axe set for Gallery & Jury Sheets
    all_cards: Dict[str, Path] = {}
    all_heroes: List[Tuple[str, str, Path]] = []
    for aid, name, audit_png, hero_png, stl_p in meta_rows:
        slug = name.replace(" ", "_").replace("-", "_")
        card_p = out_dir / f"{aid}_{slug}_AuditCard.jpg"
        lu.compose_concept_vs_cad_sheet(None, audit_png, f"{aid}: {name} ({version_tag})", qa_map[aid], card_p)
        all_cards[aid] = card_p

    # Always build full 10-axe Gallery & Twin Jury Audit sheets using all existing renders
    for aid, name, _ in AXE_REGISTRY:
        slug = name.replace(" ", "_").replace("-", "_")
        all_heroes.append((aid, name, out_dir / f"{aid}_{slug}_Hero.png"))
        card_p = out_dir / f"{aid}_{slug}_AuditCard.jpg"
        if card_p.is_file():
            all_cards[aid] = card_p

    gal_p = out_dir / f"00_New_Axes_10_Gallery_{version_tag}.jpg"
    lu.build_5x2_gallery_board(
        all_heroes, gal_p,
        title=f"COSPLAYDAD3D AXE FORGE LAB — 10 BRAND-NEW ORIGINAL AXES ({version_tag.upper()})",
        subtitle="100% Zero-Tripo Programmatic CAD | Watertight 2-Manifold | 10 Radically Distinct Weapon Archetypes",
    )
    shutil.copy2(gal_p, flip_dir / f"02_New_Axes_10_Gallery_{version_tag}.jpg")

    jury1_paths = [all_cards[f"A0{i}"] for i in range(1, 6) if f"A0{i}" in all_cards]
    jury2_paths = [all_cards[f"A{i:02d}"] for i in range(6, 11) if f"A{i:02d}" in all_cards]
    j1_out = out_dir / f"Jury_Audit_A01_A05_{version_tag}.jpg"
    j2_out = out_dir / f"Jury_Audit_A06_A10_{version_tag}.jpg"
    if jury1_paths:
        lu.stack_review_strips(jury1_paths, j1_out, f"INDEPENDENT JURY AUDIT — AXES A01–A05 ({version_tag.upper()})")
    if jury2_paths:
        lu.stack_review_strips(jury2_paths, j2_out, f"INDEPENDENT JURY AUDIT — AXES A06–A10 ({version_tag.upper()})")

    # Persist/merge full QA report
    rep_p = out_dir / f"New_Axes_10_report_{version_tag}.json"
    rep = {
        "version": version_tag,
        "elapsed_sec": round(time.perf_counter() - t0, 1),
        "qa": qa_map,
        "gallery": str(gal_p),
        "jury_a01_a05": str(j1_out),
        "jury_a06_a10": str(j2_out),
    }
    rep_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"  [SAVED] {gal_p} ({rep['elapsed_sec']}s total)")
    return rep


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--only", nargs="*", default=None, help="Optional subset of IDs like A02 A07")
    args = ap.parse_args()
    run_forge(version_tag=args.version, samples=args.samples, only=args.only)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
