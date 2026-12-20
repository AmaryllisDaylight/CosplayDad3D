#!/usr/bin/env python3
"""
EmberCore Programmatic Bracer Skunkworks Lab — ROUND 1 (`B01_R1` .. `B07_R1`)
=============================================================================
Builds 7 distinct zero-Tripo programmatic cosplay bracer styles across all 5 EmberCore
Style Families (`FAM-A`..`FAM-E`), all sharing 100% interchangeable Universal `L0` hardware:
  - `B01` (`FAM-E`): Dark-Forge Dragon-Spine & Living-Bronze Mage Vambrace
  - `B02` (`FAM-A`): Imperial Sovereign Double-Cathedral & Flying-Buttress Gauntlet
  - `B03` (`FAM-B`): Chronomancer Print-in-Place Kinetic Spinning Orrery Bracer (`isl=2` PIP!)
  - `B04` (`FAM-C`): Obsidian Faceted Drake-Knight Heavy Furnace Gauntlet
  - `B05` (`FAM-D`): Erdtree OpenVDB Living-Briar & Ossuary Ribcage Bracer (Blender 5.2 OpenVDB!)
  - `B06` (`FAM-A+E`): Anor Londo 3-Tier Belfry & Suspended Crystal-Heart Reliquary Bracer
  - `B07` (`FAM-A+B+C` APEX): Sovereign Chrono-Emperor Apex Gauntlet (`isl=2` PIP!)
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import tempfile
import time

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_embercore_modular_staff_kit as staff_kit
import build_flat_filigree_panel_study as ff
import build_mw42_v5_round3_masterpieces as v5r3
import build_mw42_v6_round2_legendary as v6r2
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import embercore_armor_forge as af
import embercore_bracer_forge as bf
import filigree_primitives_lib as fp
import path_config


# ==============================================================================
# SHARED FLAT->CURVED HELPERS
# ==============================================================================
def clip_flat_to_luminous_bay(flat_m: mf.Manifold, z_hi: float = 28.0) -> mf.Manifold:
    """Clips flat interior filigree cleanly to `luminous_diffuser_domain_poly_uv(inset=-1.5)` so it fuses into L0 rails."""
    lum_poly = bf.luminous_diffuser_domain_poly_uv(inset_mm=-1.8)
    clip_m = af.extrude_closed_2d_polygon(lum_poly, z_bottom=-0.04, z_top=z_hi)
    return flat_m ^ clip_m


def build_dorsal_flying_buttress_3d(
    carrier: bf.SculptedForearmCarrier,
    u_pos: float,
    v0: float,
    v1: float,
    z_peak: float = 15.0,
    web_w: float = 4.2,
    flange_w: float = 6.8,
    pierce_lancet: bool = True,
    n_steps: int = 72,
) -> mf.Manifold:
    """
    Sweeps a proud 3D Cruciform Flying Buttress Rib directly along `u = u_pos` across `v in [v0, v1]`
    on `carrier`, with a true air-gap cloister tunnel underneath (`z_in` lifts off `L1` in mid-span!)
    and an optional 45-deg chamfered Gothic lancet side window!
    """
    vs = np.linspace(v0, v1, n_steps)
    us = np.full_like(vs, u_pos)
    t = (vs - v0) / max(v1 - v0, 1e-4)
    p, tu, tv, n = carrier.eval_frame(us, vs)

    # Smooth cathedral arch outer crest & lifted inner cloister arch (`<= 38 deg` from vertical!)
    arch = np.sin(math.pi * t) ** 0.72
    z_out = 6.2 + (z_peak - 6.2) * arch
    cloister_lift = np.clip((np.sin(math.pi * t) - 0.34) / 0.36, 0.0, 1.0)
    z_in = 1.8 * (1.0 - cloister_lift) + (z_out - 5.4) * cloister_lift

    # Cruciform T-beam cross-section in local `(tu, n)` plane
    hw_web = 0.5 * web_w
    hw_fl = 0.5 * flange_w
    rings: list[np.ndarray] = []
    for i in range(n_steps):
        zi, zo = float(z_in[i]), float(z_out[i])
        zf = max(zi + 1.2, zo - 2.6)
        prof_un = [
            (-hw_web, zi),
            (+hw_web, zi),
            (+hw_web, zf - 0.8),
            (+hw_fl, zf),
            (+hw_fl, zo - 1.1),
            (0.0, zo + 0.9),
            (-hw_fl, zo - 1.1),
            (-hw_fl, zf),
            (-hw_web, zf - 0.8),
        ]
        ring = np.array([p[i] + uu * tu[i] + zz * n[i] for uu, zz in prof_un], dtype=np.float64)
        rings.append(ring)
    beam = cp.build_lofted_solid(rings, cap_ends=True, closed_loop=False, name="dorsal_buttress")

    if pierce_lancet and (v1 - v0) >= 62.0:
        # Pierce a crisp diamond-lancet window sideways (`±tu`) through the buttress web
        vm = 0.5 * (v0 + v1)
        pm, tum, tvm, nm = carrier.eval_frame(np.array([u_pos]), np.array([vm]))
        zm = 0.5 * (6.2 + z_peak) - 1.2
        hl_v = 0.22 * (v1 - v0)
        hz_n = 2.1
        poly_vn = [(-hl_v, 0.0), (0.0, -hz_n), (+hl_v, 0.0), (0.0, +hz_n)]
        r0 = [tuple(map(float, pm[0] - 8.0 * tum[0] + vv * tvm[0] + (zm + zz) * nm[0])) for vv, zz in poly_vn]
        r1 = [tuple(map(float, pm[0] + 8.0 * tum[0] + vv * tvm[0] + (zm + zz) * nm[0])) for vv, zz in poly_vn]
        beam = beam - bf.build_prism_from_rings([r0, r1])
    return beam


# ==============================================================================
# STYLE 01 (`FAM-E`): DARK-FORGE DRAGON-SPINE & LIVING-BRONZE MAGE VAMBRACE (`R1`)
# ==============================================================================
def build_b01_r1(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = bf.build_standard_l0_side_rails_and_wrist_seat_flat(spire_v=245.0, style="gothic", bezel_z_peak=6.8)
    lum_parts: list[mf.Manifold] = []

    # 1. Central 5-Knuckle Forged Dragon Spine (`u = 0`, `v = 20..215`)
    spine_pts = np.column_stack([np.zeros(64), np.linspace(20.0, 214.0, 64)])
    s_t = np.linspace(0.0, 1.0, 64)
    knuckle = 1.6 * (np.sin(5.0 * math.pi * s_t) ** 2)
    lum_parts.append(ff.sweep_forged_openwork_rib(
        spine_pts, half_w=3.2 + 1.1 * knuckle, height_z=6.2 + 1.5 * knuckle,
        skirt_z=2.0, hollow_ground=0.10, z_floor=-0.02, name="b01_spine"
    ))

    # 2. Morph `#03 Dragon Spine & Clothoid S-Scrolls` cleanly into Left & Right Forearm Bays (`u = 0.0..65.0`, `v = 20..158`)!
    q_uv = af.get_dragon_spine_quadrant_uv()
    for sgn in (+1.0, -1.0):
        def mk_bay(s=sgn):
            if s > 0:
                return af.CoonsBay2D(
                    bottom_fn=lambda u: np.column_stack([0.0 + 65.0 * u, 20.0 + 4.0 * u]),
                    top_fn=lambda u: np.column_stack([0.0 + 65.0 * u, 150.0 + 14.0 * u]),
                    left_fn=lambda v: np.column_stack([np.full_like(v, 0.0), 20.0 + 130.0 * v]),
                    right_fn=lambda v: np.column_stack([np.full_like(v, 65.0), 24.0 + 140.0 * v]),
                )
            return af.CoonsBay2D(
                bottom_fn=lambda u: np.column_stack([-(0.0 + 65.0 * u), 20.0 + 4.0 * u]),
                top_fn=lambda u: np.column_stack([-(0.0 + 65.0 * u), 150.0 + 14.0 * u]),
                left_fn=lambda v: np.column_stack([np.full_like(v, 0.0), 20.0 + 130.0 * v]),
                right_fn=lambda v: np.column_stack([np.full_like(v, -65.0), 24.0 + 140.0 * v]),
            )
        lum_parts.extend(af.morph_normalized_filigree_into_bay(
            q_uv, mk_bay(), min_half_w_mm=1.25, skirt_z=1.85, z_floor=-0.02, z_scale=0.90, prefix=f"b01_q_{sgn:+.0f}"
        ))

    # 3. Shingled Gull-Wing Upper Coronet Divider (`v = 150..176`) + Gothic Beak + Upper Teardrop Vine Tracery
    arch_hi, _ = af.build_gullwing_divider_arch(
        half_span_x=64.0, y_center_dip=148.0, y_arch_rise=22.0, y_tip_sweep=8.0,
        band_half_w=4.2, z_base=-0.02, z_peak=8.6, spur_extension_mm=8.0, name="b01_div_hi"
    )
    beak_hi = af.build_projecting_gothic_beak(0.0, 150.0, z_base=2.0, width_mm=12.0, length_down_mm=15.0, length_up_mm=11.0, peak_z_mm=12.4)
    lum_parts.extend([arch_hi, beak_hi])

    # Upper Elbow Coronet C2 S-Scrolls (`v = 166..212`)
    for sgn in (+1.0, -1.0):
        pts_u = ff.build_catmull_rom_chain([
            (sgn * 3.0, 166.0), (sgn * 19.0, 174.0), (sgn * 34.0, 184.0), (sgn * 18.0, 198.0), (sgn * 4.0, 208.0)
        ], seg_samples=12)
        pts_u, su = ff.resample_polyline_arclen(pts_u, 40)
        lum_parts.append(ff.sweep_forged_openwork_rib(
            pts_u, half_w=2.4 - 0.8 * su, height_z=5.6 - 0.9 * su, skirt_z=1.8, z_floor=-0.02, name=f"b01_up_{sgn:+.0f}"
        ))

    # Lower Wrist Baroque Ram-Volute Cuff Trim (`v = 8..28`)
    arch_lo, _ = af.build_gullwing_divider_arch(
        half_span_x=64.0, y_center_dip=22.0, y_arch_rise=10.0, y_tip_sweep=3.0,
        band_half_w=3.8, z_base=-0.02, z_peak=7.8, spur_extension_mm=6.0, name="b01_div_lo"
    )
    lum_parts.append(arch_lo)

    flat_lum = clip_flat_to_luminous_bay(cp.batch_add(lum_parts))
    flat_all = frame + flat_lum
    warped = af.warp_manifold_onto_carrier(flat_all, carrier, max_edge_mm=2.5, name="b01_warped")
    rigged = bf.apply_universal_l0_armor_rig(warped, carrier, m_diff, m_bp)
    return rigged, None, flat_lum


# ==============================================================================
# STYLE 02 (`FAM-A`): IMPERIAL SOVEREIGN DOUBLE-CATHEDRAL & FLYING BUTTRESS (`R1`)
# ==============================================================================
def build_b02_r1(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = bf.build_standard_l0_side_rails_and_wrist_seat_flat(spire_v=245.0, style="cathedral", bezel_z_peak=7.0)
    lum_parts: list[mf.Manifold] = []

    # L1: Twin Upper & Lower Stained-Glass 8-Petal Parallax Star-Roses + Pointed Gothic Lancet Vaults
    for yc_r, r_rad in [(64.0, 21.0), (150.0, 21.0)]:
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, yc_r, outer_r=r_rad, z_outer=3.4, z_spokes=2.8, z_arches=2.4))
    for sgn in (-1.0, +1.0):
        for yc_s in (64.0, 150.0):
            lum_parts.append(v5r3.build_clean_star_parallax_rose(sgn * 39.0, yc_s, outer_r=14.5, z_outer=3.2, z_spokes=2.6, z_arches=2.2))
        # Vertical cathedral mullion colonnettes at `u = ±23.5 mm`
        col_pts = np.column_stack([np.full(32, sgn * 23.5), np.linspace(22.0, 198.0, 32)])
        lum_parts.append(ff.sweep_forged_openwork_rib(col_pts, half_w=2.1, height_z=4.4, skirt_z=1.8, z_floor=-0.02))

    # Pointed Gothic Arch Vaults crowning the upper bay (`v = 160..210`)
    lum_parts.append(fp.build_pointed_openwork_arch(
        -56.0, 56.0, y_spring=154.0, y_apex=212.0, p1_xy=(-52.0, 180.0), p2_xy=(-14.0, 204.0),
        half_w=2.5, height_z=4.8, profile_kind="forged_gothic", z_bot=-0.02, n_half=32, name="b02_top_arch"
    ))
    # Mid-Forearm Royal Sovereign Medallion Band (`v = 100..116`, flat base)
    band_cs = mf.CrossSection([[[-65.0, 101.0], [65.0, 101.0], [65.0, 114.0], [-65.0, 114.0]]])
    lum_parts.append(mf.Manifold.extrude(band_cs, 5.8, 1).translate([0.0, 0.0, -0.02]))
    for u_st in (-44.0, -22.0, 0.0, 22.0, 44.0):
        lum_parts.append(af.build_domed_cabochon_stud(u_st, 107.5, z_floor=5.4, radius_mm=4.2, height_mm=2.6, bezel_ring=True))

    flat_lum = clip_flat_to_luminous_bay(cp.batch_add(lum_parts))
    warped_base = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=2.5, name="b02_base")

    # L2: 3 Sweeping 3D Dorsal Cruciform Flying Buttresses (`u = 0` & `u = ±44 mm`)!
    b_center = build_dorsal_flying_buttress_3d(carrier, u_pos=0.0, v0=18.0, v1=224.0, z_peak=15.5, web_w=4.0, flange_w=6.8)
    b_left = build_dorsal_flying_buttress_3d(carrier, u_pos=-44.0, v0=20.0, v1=186.0, z_peak=12.6, web_w=3.6, flange_w=5.8)
    b_right = build_dorsal_flying_buttress_3d(carrier, u_pos=+44.0, v0=20.0, v1=186.0, z_peak=12.6, web_w=3.6, flange_w=5.8)

    rigged = bf.apply_universal_l0_armor_rig(cp.batch_add([warped_base, b_center, b_left, b_right]), carrier, m_diff, m_bp)
    return rigged, None, flat_lum


# ==============================================================================
# STYLE 03 (`FAM-B`): CHRONOMANCER KINETIC SPINNING ORRERY BRACER (`R1`, `isl=2` PIP!)
# ==============================================================================
def build_b03_r1(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    frame = bf.build_standard_l0_side_rails_and_wrist_seat_flat(spire_v=245.0, style="gothic", bezel_z_peak=6.6)
    lum_parts: list[mf.Manifold] = []

    # Recessed Celestial Compass Sun-Roses & Steep 54-deg Inclined Astrolabe Orbital Rings (`0` supports!)
    for yc_sun in (58.0, 174.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, yc_sun, outer_r=22.0, z_outer=3.3, z_spokes=2.6, z_arches=2.2))
    # Sweeping Diagonal Orbital Gimbal Bands (`±54 deg` inclination!)
    for ang_deg, z_orb in [(+54.0, 5.2), (-54.0, 4.5)]:
        rad = math.radians(ang_deg)
        for v_c in (62.0, 170.0):
            ts = np.linspace(-58.0, 58.0, 44)
            pts = np.column_stack([ts, v_c + 0.58 * ts * math.sin(rad)])
            lum_parts.append(ff.sweep_forged_openwork_rib(pts, half_w=2.6, height_z=z_orb, skirt_z=1.9, hollow_ground=0.04, z_floor=-0.02))

    # Central Meridian Spine + Solid Stator-Anchor Cradle Pads (`v = 99..133`) so stator fuses 100% into L1!
    m_pts = np.column_stack([np.zeros(48), np.linspace(20.0, 214.0, 48)])
    lum_parts.append(ff.sweep_forged_openwork_rib(m_pts, half_w=2.4, height_z=4.2, skirt_z=1.8, z_floor=-0.02))
    for v_pad in (101.0, 131.0):
        p_cs = mf.CrossSection([[[-65.0, v_pad - 2.6], [65.0, v_pad - 2.6], [65.0, v_pad + 2.6], [-65.0, v_pad + 2.6]]])
        lum_parts.append(mf.Manifold.extrude(p_cs, 3.8, 1).translate([0.0, 0.0, -0.02]))

    flat_lum = clip_flat_to_luminous_bay(cp.batch_add(lum_parts))
    warped_base = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=2.5, name="b03_base")

    # L3: Vertical-Axis (`+Z`) Print-in-Place Sliding/Spinning Astrolabe Eclipse Dial (`v_mid = 116 mm`)!
    stator, win_clear, rotor = bf.build_forearm_pip_kinetic_arc_dial(
        carrier, v_mid=116.0, band_h=26.0, style="chronomancer_orrery", slim_r2=False
    )
    body = (warped_base - win_clear) + stator
    rigged = bf.apply_universal_l0_armor_rig(body, carrier, m_diff, m_bp)
    if (rigged ^ rotor).volume() > 0.0:
        rigged = rigged - rotor
    return rigged, rotor, flat_lum


# ==============================================================================
# STYLE 04 (`FAM-C`): OBSIDIAN FACETED DRAKE-KNIGHT FURNACE PLATE (`R1`)
# ==============================================================================
def build_b04_r1(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = bf.build_standard_l0_side_rails_and_wrist_seat_flat(spire_v=245.0, style="gothic", bezel_z_peak=7.2)
    lum_parts: list[mf.Manifold] = []

    # L1 Hidden Under-Spine Lattice holding staggered armored scales (`~24%` molten furnace slit glow!)
    for u_bar in (-42.0, -21.0, 0.0, 21.0, 42.0):
        b_pts = np.column_stack([np.full(36, u_bar), np.linspace(20.0, 206.0, 36)])
        lum_parts.append(ff.sweep_forged_openwork_rib(b_pts, half_w=2.2, height_z=2.6, skirt_z=1.5, z_floor=-0.02))

    # R1: Symmetrical Hexagonal / Coffin Cut-Gem Dragon Scales (`5 rows x 5 cols` — gives Art Directors a clear R1->R2 target!)
    row_vs = [40.0, 74.0, 108.0, 142.0, 176.0]
    for r_i, vc in enumerate(row_vs):
        u_offs = [-42.0, -21.0, 0.0, 21.0, 42.0] if (r_i % 2 == 0) else [-31.5, -10.5, 10.5, 31.5]
        for uc in u_offs:
            hw, hh = 11.2, 16.5
            # Symmetrical 50/50 hexagonal gem-scale
            hex_xy = np.array([
                [uc, vc + hh],
                [uc + hw, vc + 0.45 * hh],
                [uc + hw, vc - 0.45 * hh],
                [uc, vc - hh],
                [uc - hw, vc - 0.45 * hh],
                [uc - hw, vc + 0.45 * hh],
            ], dtype=np.float64)
            cs_s = mf.CrossSection([af.ensure_ccw_2d(hex_xy).tolist()])
            base_s = mf.Manifold.extrude(cs_s, 3.6, 1).translate([0.0, 0.0, 1.8])
            cs_top = cs_s.offset(-3.0, mf.JoinType.Miter, 2.0)
            top_s = mf.Manifold.extrude(cs_top, 2.4, 1).translate([0.0, 0.0, 5.2])
            lum_parts.extend([base_s, top_s])

    flat_lum = clip_flat_to_luminous_bay(cp.batch_add(lum_parts))
    warped = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=2.5, name="b04_warped")
    rigged = bf.apply_universal_l0_armor_rig(warped, carrier, m_diff, m_bp)
    return rigged, None, flat_lum


# ==============================================================================
# STYLE 05 (`FAM-D`): ERDTREE OPENVDB LIVING-BRIAR & OSSUARY RIBCAGE (`R1`)
# ==============================================================================
def build_b05_r1(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = bf.build_standard_l0_side_rails_and_wrist_seat_flat(spire_v=245.0, style="gothic", bezel_z_peak=6.8)
    org_parts: list[mf.Manifold] = []

    # Asymmetric Climbing Elder-Roots & Curved Costal Bone-Ribs across the forearm (`v = 20..212`)
    vine_specs = [
        ([(-46.0, 22.0), (-26.0, 66.0), (8.0, 112.0), (36.0, 158.0), (0.0, 212.0)], 4.4, 7.6),
        ([(48.0, 22.0), (18.0, 74.0), (-24.0, 124.0), (-38.0, 168.0), (0.0, 212.0)], 4.2, 7.2),
        ([(0.0, 22.0), (-14.0, 58.0), (16.0, 98.0), (-12.0, 146.0), (10.0, 186.0), (0.0, 214.0)], 3.8, 6.8),
    ]
    for ctrl, hw0, hz0 in vine_specs:
        pts = ff.build_catmull_rom_chain(ctrl, seg_samples=14)
        pts, s = ff.resample_polyline_arclen(pts, 56)
        org_parts.append(af.sweep_repousse_molding(
            pts, half_w=hw0 * (1.0 - 0.25 * s), height_z=hz0 - 1.2 * s, z_floor=-0.02, n_flutes=1
        ))

    # R1 Round Tubular Rib-Spurs arching from outer rails toward central vines
    for v_rib in (46.0, 82.0, 118.0, 154.0):
        for sgn in (-1.0, +1.0):
            r_pts = ff.build_catmull_rom_chain([
                (sgn * 62.0, v_rib - 8.0), (sgn * 34.0, v_rib + 10.0), (sgn * 4.0, v_rib + 18.0)
            ], seg_samples=10)
            org_parts.append(af.sweep_repousse_molding(r_pts, half_w=2.8, height_z=6.2, z_floor=-0.02, n_flutes=1))

    flat_lum = clip_flat_to_luminous_bay(cp.batch_add(org_parts))
    warped_org = af.warp_manifold_onto_carrier(flat_lum, carrier, max_edge_mm=2.4, name="b05_org")
    warped_frame = af.warp_manifold_onto_carrier(frame, carrier, max_edge_mm=2.5, name="b05_frame")

    # Hybrid Blender 5.2 OpenVDB Voxel-Smooth ONLY on the organic briar/bone cage -> silky ZBrush crotch webs!
    with tempfile.TemporaryDirectory() as td:
        raw_p = Path(td) / "b05_r1_raw.stl"
        vdb_p = Path(td) / "b05_r1_vdb.stl"
        qa.write_binary_stl(warped_org, raw_p, header_text="B05 R1 raw organic")
        v6r2.run_blender_openvdb_silky_sculpt(raw_p, vdb_p, voxel_size=0.45, smooth_iters=8)
        m_vdb = wrap3.load_stl_as_manifold(vdb_p)

    # Fuse silky OpenVDB organic cage back onto razor-crisp `manifold3d` `L0` frame!
    rigged = bf.apply_universal_l0_armor_rig(warped_frame + m_vdb, carrier, m_diff, m_bp)
    return rigged, None, flat_lum


# ==============================================================================
# STYLE 06 (`FAM-A+E`): ANOR LONDO 3-TIER BELFRY & CRYSTAL RELIQUARY (`R1`)
# ==============================================================================
def build_b06_r1(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = bf.build_standard_l0_side_rails_and_wrist_seat_flat(spire_v=245.0, style="cathedral", bezel_z_peak=7.0)
    lum_parts: list[mf.Manifold] = []

    # L1 (`z = 0..3.6 mm`): Recessed Lancet Tracery + Stained-Glass Mullions framing the central Reliquary (`v = 74..156`)
    for sgn in (-1.0, +1.0):
        for vc in (52.0, 114.0, 172.0):
            lum_parts.append(v5r3.build_clean_star_parallax_rose(sgn * 38.0, vc, outer_r=15.0, z_outer=3.2, z_spokes=2.6, z_arches=2.2))
        # Vertical mullion rib at `u = ±26 mm` anchoring all 3 side roses & L2 colonnette bases solidly into L1!
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.full(36, sgn * 26.0), np.linspace(20.0, 202.0, 36)]),
            half_w=2.0, height_z=3.8, skirt_z=1.7, z_floor=-0.02
        ))
    # Lower & Upper central roses + central spine ties
    lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, 48.0, outer_r=17.5, z_outer=3.3, z_spokes=2.7, z_arches=2.3))
    lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, 182.0, outer_r=17.5, z_outer=3.3, z_spokes=2.7, z_arches=2.3))
    for v_a, v_b in [(20.0, 68.0), (162.0, 214.0)]:
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.zeros(18), np.linspace(v_a, v_b, 18)]),
            half_w=2.1, height_z=3.9, skirt_z=1.7, z_floor=-0.02
        ))
    for v_tie in (50.0, 178.0):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.linspace(-64.0, 64.0, 32), np.full(32, v_tie)]),
            half_w=1.8, height_z=3.4, skirt_z=1.6, z_floor=-0.02
        ))

    # L2 (`z = 5.0..9.2 mm`): Mid-Depth Floating Octagonal Colonnette Gallery Pillars (`u = ±26 mm`)
    l2_flat: list[mf.Manifold] = []
    for sgn in (-1.0, +1.0):
        # Support corbels at v=24, 114, 194 bridging L2 pillars down to Z=0 (`<= 42 deg`!)
        for vc_c in (26.0, 114.0, 190.0):
            l2_flat.append(mf.Manifold.cylinder(9.2, 5.2, 3.2, 8).translate([sgn * 26.0, vc_c, 0.0]))
        col = mf.Manifold.cylinder(168.0, 2.3, 2.3, 8).rotate([-90.0, 0.0, 0.0]).translate([sgn * 26.0, 24.0, 6.8])
        l2_flat.append(col)

    # L3 (`z = 7.5..17.5 mm`): Suspended Faceted Bipyramidal Crystal-Heart Shrine at `(0, 114)` held by 4 flying arches!
    shrine_parts: list[mf.Manifold] = []
    # Hollow/pierced crystal cage bezel
    c_top = mf.Manifold.cylinder(24.0, 13.5, 1.2, 6).rotate([-90.0, 0.0, 0.0]).translate([0.0, 114.0, 10.5])
    c_bot = mf.Manifold.cylinder(24.0, 13.5, 1.2, 6).rotate([+90.0, 0.0, 0.0]).translate([0.0, 114.0, 10.5])
    c_cut = mf.Manifold.cube([11.0, 26.0, 18.0], center=True).translate([0.0, 114.0, 10.5])
    shrine_parts.append((c_top + c_bot) - c_cut)
    # 4 Support-Free Diagonal Claw Prongs anchoring the crystal shrine into the `u = ±26` pillars!
    for sgn_u in (-1.0, +1.0):
        for dv_p, v_dst in [(-14.0, 86.0), (+14.0, 142.0)]:
            pr = cp.build_lofted_solid([
                np.array([[sgn_u * 26.0 - 2.0, v_dst, 2.0], [sgn_u * 26.0 + 2.0, v_dst, 2.0], [sgn_u * 26.0 + 2.0, v_dst, 8.5], [sgn_u * 26.0 - 2.0, v_dst, 8.5]]),
                np.array([[sgn_u * 8.0 - 1.8, 114.0 + dv_p, 8.0], [sgn_u * 8.0 + 1.8, 114.0 + dv_p, 8.0], [sgn_u * 8.0 + 1.8, 114.0 + dv_p, 12.5], [sgn_u * 8.0 - 1.8, 114.0 + dv_p, 12.5]]),
            ], cap_ends=True, name="b06_prong")
            shrine_parts.append(pr)

    flat_lum = clip_flat_to_luminous_bay(cp.batch_add(lum_parts))
    flat_3tier = frame + flat_lum + clip_flat_to_luminous_bay(cp.batch_add(l2_flat + shrine_parts), z_hi=24.0)
    warped = af.warp_manifold_onto_carrier(flat_3tier, carrier, max_edge_mm=2.4, name="b06_warped")
    rigged = bf.apply_universal_l0_armor_rig(warped, carrier, m_diff, m_bp)
    return rigged, None, flat_lum


# ==============================================================================
# STYLE 07 (`FAM-A+B+C` APEX): SOVEREIGN CHRONO-EMPEROR GAUNTLET (`R1`, `isl=2` PIP!)
# ==============================================================================
def build_b07_r1(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    frame = bf.build_standard_l0_side_rails_and_wrist_seat_flat(spire_v=245.0, style="cathedral", bezel_z_peak=7.2)
    lum_parts: list[mf.Manifold] = []

    # L1: Unobstructed Upper & Lower Double-Cathedral Parallax Star-Roses (`v = 58` & `v = 172`) + Tie Mullions + Stator Pads
    for vc in (58.0, 172.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, vc, outer_r=20.5, z_outer=3.4, z_spokes=2.7, z_arches=2.3))
        for sgn in (-1.0, +1.0):
            lum_parts.append(v5r3.build_clean_star_parallax_rose(sgn * 38.5, vc, outer_r=14.0, z_outer=3.1, z_spokes=2.5, z_arches=2.1))
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.linspace(-64.0, 64.0, 32), np.full(32, vc)]),
            half_w=1.85, height_z=3.5, skirt_z=1.6, z_floor=-0.02
        ))
    for u_col in (-24.0, 0.0, +24.0):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.full(36, u_col), np.linspace(20.0, 212.0, 36)]),
            half_w=2.0, height_z=3.9, skirt_z=1.7, z_floor=-0.02
        ))
    for v_pad in (101.0, 131.0):
        p_cs = mf.CrossSection([[[-65.0, v_pad - 2.6], [65.0, v_pad - 2.6], [65.0, v_pad + 2.6], [-65.0, v_pad + 2.6]]])
        lum_parts.append(mf.Manifold.extrude(p_cs, 3.8, 1).translate([0.0, 0.0, -0.02]))
    lum_parts.append(fp.build_pointed_openwork_arch(
        -55.0, 55.0, y_spring=166.0, y_apex=214.0, p1_xy=(-50.0, 188.0), p2_xy=(-14.0, 207.0),
        half_w=2.4, height_z=4.8, profile_kind="forged_gothic", z_bot=-0.02, n_half=30, name="b07_arch"
    ))

    flat_lum = clip_flat_to_luminous_bay(cp.batch_add(lum_parts))
    warped_base = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=2.5, name="b07_base")

    # L2: Split Lower (`v = 18..98`) & Upper (`v = 136..226`) Dorsal & Lateral Pierced Flying Buttresses!
    butts: list[mf.Manifold] = []
    for u_b, zp in [(0.0, 15.2), (-42.0, 12.2), (+42.0, 12.2)]:
        butts.append(build_dorsal_flying_buttress_3d(carrier, u_pos=u_b, v0=18.0, v1=97.0, z_peak=zp - 1.2, pierce_lancet=True))
        v_hi_end = 228.0 if abs(u_b) < 1.0 else 190.0
        butts.append(build_dorsal_flying_buttress_3d(carrier, u_pos=u_b, v0=135.0, v1=v_hi_end, z_peak=zp, pierce_lancet=True))

    # L3: Print-in-Place Captive Sliding/Spinning Royal Corona Forearm Diadem (`v_mid = 116 mm`, `isl = 2` PIP!)
    stator, win_clear, rotor = bf.build_forearm_pip_kinetic_arc_dial(
        carrier, v_mid=116.0, band_h=26.0, style="royal_corona", slim_r2=False
    )
    body = ((warped_base + cp.batch_add(butts)) - win_clear) + stator
    rigged = bf.apply_universal_l0_armor_rig(body, carrier, m_diff, m_bp)
    if (rigged ^ rotor).volume() > 0.0:
        rigged = rigged - rotor
    return rigged, rotor, flat_lum


# ==============================================================================
# MASTER ROUND 1 ORCHESTRATOR
# ==============================================================================
SPECS_R1 = [
    (1, "B01", "FAM-E",     "B01_DragonSpine_LivingBronze",      "B01 R1: Dark-Forge Dragon-Spine & Living-Bronze Vambrace",      build_b01_r1),
    (2, "B02", "FAM-A",     "B02_Sovereign_Cathedral_Buttress",  "B02 R1: Imperial Sovereign Double-Cathedral Buttress Gauntlet", build_b02_r1),
    (3, "B03", "FAM-B",     "B03_Chronomancer_Kinetic_Orrery",   "B03 R1: Chronomancer Print-in-Place Kinetic Orrery Bracer",     build_b03_r1),
    (4, "B04", "FAM-C",     "B04_Obsidian_DrakeScale_Plate",     "B04 R1: Obsidian Faceted Drake-Knight Furnace Gauntlet",        build_b04_r1),
    (5, "B05", "FAM-D",     "B05_Erdtree_OpenVDB_BriarBone",     "B05 R1: Erdtree OpenVDB Living-Briar & Ossuary Bracer",         build_b05_r1),
    (6, "B06", "FAM-A+E",   "B06_AnorLondo_Crystal_Reliquary",   "B06 R1: Anor Londo 3-Tier Belfry & Crystal Reliquary Bracer",   build_b06_r1),
    (7, "B07", "FAM-A+B+C", "B07_APEX_ChronoEmperor_Gauntlet",   "B07 R1: APEX Sovereign Chrono-Emperor Kinetic Gauntlet",        build_b07_r1),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Build only specific indices (1..7)")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else None

    t_all = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    lab_dir = (
        drive_root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V1_Programmatic_Bracer_Lab"
    )
    (lab_dir / "Pictures").mkdir(parents=True, exist_ok=True)

    carrier, m_diff, m_bp, m_arm, _ = bf.ensure_universal_l0_hardware(lab_dir)

    qa_path = lab_dir / "bracer_lab_R1_qa.json"
    records = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("\n=== EMBERCORE PROGRAMMATIC BRACER LAB — ROUND 1 (7 STYLES) ===")
    for idx, code, fam, stem, title, builder_fn in SPECS_R1:
        if only_set is not None and idx not in only_set:
            continue
        ts = time.perf_counter()
        slug = f"{stem}_R1.stl"
        out_p = lab_dir / slug
        rigged, rotor, flat_lum = builder_fn(carrier, m_diff, m_bp)
        rec = bf.audit_bracer_prototype(
            slug=slug, title=title, family=fam, round_tag="R1",
            m_armor_rigged=rigged, m_rotor=rotor, flat_luminous_solid=flat_lum,
            m_diff=m_diff, m_bp=m_bp, m_arm=m_arm,
            out_stl=out_p, build_sec=time.perf_counter() - ts,
        )
        rec["idx"] = idx
        rec["code"] = code
        records[idx] = rec

    ordered = [records[i] for i in sorted(records.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only_set is not None or len(ordered) == 7)
    print(f"\nROUND 1 COMPLETE in {time.perf_counter() - t_all:.1f}s | ALL_7_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
