#!/usr/bin/env python3
"""
MW_100 Phase 1 — Bespoke Orthographic Sculpted Hero Batch 4 (`C021`–`C026`:
Wanderer/Scaramouche, Mavuika, Citlali, Skirk, Ganyu, and Shenhe).
100% orthographic symmetry (ZERO oblique skew!), high-res C^2 ribbons, concave flutes,
anatomical curved wraps, strict 0/0/0/0 QA, verified .3mf rebuilds & Blender proofs!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from mw99_hero_runner import upgrade_character_heroes
from mw99_hero_sculpt_engine import (
    add_flat_brooch_rig_mm,
    apply_mw99_dome_wrap,
    build_closed_ring_ribbon_mm,
    build_sculpted_ribbon_mm,
    clip_flat_back_mm,
    make_beveled_diamond_bezel_mm,
    make_domed_bead_mm,
    make_faceted_diamond_gem_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    mirror_loop_L_to_R,
    mirror_x,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)


def _circle_ring_pts(r_in: float, r_out: float, n: int = 96, cx: float = 0.0, cy: float = 0.0):
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    return np.column_stack([cx + r_in * ca, cy + r_in * sa]), np.column_stack([cx + r_out * ca, cy + r_out * sa])


def _ccw(poly: list[list[float]]) -> list[list[float]]:
    pts = np.asarray(poly, dtype=np.float64)
    area2 = float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
    return list(reversed(poly)) if area2 < 0.0 else poly


def _rot_pts(pts: np.ndarray, deg: float, cy_off: float = 0.0) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    x = pts[:, 0]
    y = pts[:, 1] - cy_off
    return np.column_stack([c * x - s * y, s * x + c * y + cy_off])


# ===========================================================================
# C021 — WANDERER / SCARAMOUCHE (Swept Metal Feather Pendant + Crescent-Eye Medallion!)
# ===========================================================================
def wanderer_h01_metal_feather_pendant() -> mf.Manifold:
    """Wanderer's Iconic Swept Metal Feather Chest Pendant (`01_wanderer_scaramouche_ref_1.jpg`, `38 x 82 mm`!)."""
    # Graceful curved golden feather vane with 3 crisp side-barb splits & raised central quill!
    fL = np.array([[-1.0, 38.0], [-10.0, 22.0], [-16.5, 4.0], [-18.0, -14.0], [-12.0, -30.0], [-0.8, -42.0]])
    fR = np.array([[1.0, 38.0], [11.0, 22.0], [18.5, 4.0], [17.5, -14.0], [11.0, -30.0], [0.8, -42.0]])
    vane = build_sculpted_ribbon_mm(fL, fR, prof_baroque_keel(1.8, lambda s: 6.4 + 2.4 * math.sin(s * math.pi), 0.48, 0.68, 0.48), n_s=110, n_u=36, z_base=-1.8, min_tip_w_mm=1.0, name="wan_vane")
    # Proud raised tapered center quill spine!
    qL = np.array([[-1.4, 42.0], [-2.2, 14.0], [-1.8, -14.0], [-0.8, -40.0]])
    quill = build_sculpted_ribbon_mm(qL, mirror_x(qL), prof_baroque_keel(3.2, lambda s: 9.8 * (1.0 - 0.35 * s), 0.50, 0.65, 0.40), n_s=80, n_u=22, z_base=1.6, name="wan_quill")
    # Carve 3 crisp angled feather-barb V-notches on left & right vanes!
    notches = []
    for (nx, ny, rot_d) in [(-15.5, 8.0, -32.0), (-15.0, -12.0, -28.0), (16.5, -2.0, 32.0)]:
        n_poly = _ccw([[0.0, 0.0], [12.0, 3.2], [12.0, -1.8]] if nx < 0 else [[0.0, 0.0], [-12.0, 3.2], [-12.0, -1.8]])
        c = mf.Manifold.extrude(mf.CrossSection([n_poly]), 20.0).rotate([0.0, 0.0, rot_d]).translate([nx, ny, -4.0])
        notches.append(c)
    lug = mf.Manifold.cylinder(3.4, 4.2, 4.2, circular_segments=28).translate([0.0, 42.5, 0.0]) - mf.Manifold.cylinder(5.0, 1.9, 1.9, circular_segments=24).translate([0.0, 42.5, -0.5])
    m = clip_flat_back_mm((mf.Manifold.batch_boolean([vane, quill, lug], mf.OpType.Add)) - mf.Manifold.batch_boolean(notches, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -2.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, -2.0, 8.2)])


def wanderer_h02_crescent_eye_medallion() -> mf.Manifold:
    """Wanderer's Iconic Collar Crescent-Eye Circular Medallion (`01_wanderer_scaramouche_ref_1.jpg` inset, `56 mm` dia!)."""
    p_in, p_out = _circle_ring_pts(20.5, 28.0, n=108)
    rim = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 8.2, 8.6, 5.4), n_u=34, z_base=-1.8, name="wan_m_rim")
    # Inner recessed backing disc with bold sculpted upward crescent-eye arch + lower center notch!
    disc = mf.Manifold.cylinder(5.2, 22.5, 22.5, circular_segments=64).translate([0.0, 0.0, -1.4])
    arc_L_in = np.array([[-16.5, -6.0], [-13.5, 6.0], [-6.5, 13.0], [0.0, 15.0]])
    arc_L_out = np.array([[-21.0, -7.0], [-18.5, 9.0], [-9.5, 18.0], [0.0, 20.5]])
    eye_arc = build_sculpted_ribbon_mm(mirror_loop_L_to_R(arc_L_in), mirror_loop_L_to_R(arc_L_out), prof_baroque_keel(3.4, 9.6, 0.50, 0.65, 0.42), n_s=130, n_u=28, z_base=1.6, name="wan_eye_arc")
    pupil = make_domed_bead_mm(0.0, -1.5, 6.8, 6.8, z_base=1.8, z_foot=4.8, z_peak=9.8, name="wan_pupil")
    slit = mf.Manifold.cube([3.8, 12.0, 14.0], center=True).translate([0.0, -14.0, 5.0])
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, disc, eye_arc, pupil], mf.OpType.Add) - slit)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 2.0, 8.2)])


# ===========================================================================
# C022 — MAVUIKA (Curved Pyro Archon Flame Sunglasses + 8-Pt Solar Gear + Biker Flame Studs!)
# ===========================================================================
def mavuika_h01_flame_sunglasses(with_rig: bool = True) -> mf.Manifold:
    """Mavuika's ICONIC Curved Pyro Archon Flame Sunglasses Visor (`IPD = 64 mm`, `R = 80 mm` face dome wrap!)."""
    # Swept dramatic jagged flame-wing cat-eye sunglasses outer silhouette (`164 x 54 mm` flat arc)
    top_L = np.array([[-82.0, 24.0], [-62.0, 28.0], [-42.0, 18.0], [-18.0, 14.0], [0.0, 9.5]])
    bot_L = np.array([[-76.0, 8.0], [-60.0, -14.0], [-36.0, -21.0], [-15.0, -11.0], [0.0, -4.0]])
    frame = build_sculpted_ribbon_mm(
        mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(top_L),
        lambda s, u, w: 3.4 + 3.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.55),
        n_s=160, n_u=38, z_base=-1.8, name="mav_vis_base",
    )
    # Swept sculpted flame brow ridge crowning both lenses!
    br_L_in = np.array([[-78.0, 19.0], [-56.0, 20.0], [-32.0, 12.0], [0.0, 5.5]])
    br_L_out = np.array([[-84.0, 26.0], [-64.0, 30.0], [-36.0, 20.0], [0.0, 11.0]])
    brow = build_sculpted_ribbon_mm(mirror_loop_L_to_R(br_L_in), mirror_loop_L_to_R(br_L_out), prof_acanthus_blade(2.4, 2.4, 9.2, 0.48), n_s=160, n_u=28, z_base=-1.5, name="mav_vis_brow")
    # Crisp angular cat-eye lens window cutouts centered at IPD = 64 mm (X = ±32 mm)!
    lens_r = _ccw([[14.5, 4.0], [28.0, 12.0], [54.0, 14.0], [56.0, -4.0], [42.0, -13.0], [19.0, -8.5]])
    c_r = mf.Manifold.extrude(mf.CrossSection([lens_r]), 24.0).translate([0.0, 0.0, -4.0])
    flat = clip_flat_back_mm((frame + brow) - (c_r + c_r.mirror([1.0, 0.0, 0.0])))
    bridges = [(-62.0, 6.0, 10.4, 2.8, 10.0, "x"), (62.0, 6.0, 10.4, 2.8, 10.0, "x")] if with_rig else None
    return apply_mw99_dome_wrap(flat, r_horiz=80.0, r_vert=None, bridges=bridges, max_edge_mm=1.8)


def mavuika_h02_solar_gear_chest_medallion() -> mf.Manifold:
    """Mavuika's 8-Point Solar Gear-Wheel Chest Zipper Medallion (`01_mavuika_ref_1.jpg` middle-right inset, `68 mm` dia!)."""
    parts = []
    # 1. Cogged inner ring (`R = 12..19 mm`) with hollow center eye (`R = 10 mm`)!
    r_in, r_out = _circle_ring_pts(10.5, 19.5, n=96)
    parts.append(build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(2.0, 8.6, 9.0, 5.6), n_u=34, z_base=-1.8, name="mav_s_ring"))
    # 2. 8 dramatic flame-ray blades radiating symmetrically at 45° intervals!
    ray_L = np.array([[-3.8, 14.0], [-5.2, 23.0], [-2.8, 31.0], [-0.4, 35.5]])
    ray_R = np.array([[3.8, 14.0], [4.4, 23.0], [2.2, 31.0], [0.4, 35.5]])
    for k in range(8):
        ang = k * 45.0
        scale = 1.0 if k % 2 == 0 else 0.80
        parts.append(build_sculpted_ribbon_mm(_rot_pts(ray_L * scale, ang), _rot_pts(ray_R * scale, ang), prof_acanthus_blade(1.8, 1.8, 8.6 if k % 2 == 0 else 7.4, 0.46), n_s=44, n_u=22, z_base=-1.7 - 0.02 * k, min_tip_w_mm=0.9, name=f"mav_ray_{k}"))
        rad = math.radians(ang + 22.5)
        parts.append(make_domed_bead_mm(15.0 * math.cos(rad), 15.0 * math.sin(rad), 2.2, 2.2, z_base=2.0, z_foot=5.8, z_peak=9.8, n_ang=18, n_rad=7, name=f"mav_cog_{k}"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-15.0, 0.0), (15.0, 0.0)])


def mavuika_h03_biker_flame_wing_stud() -> mf.Manifold:
    """Mavuika's Angled Winged Flame Biker Rivet Stud (`01_mavuika_ref_1.jpg` top-right red velvet tray, `28 x 38 mm`)."""
    # Sweeping symmetric flame-chevron rivet with flared side barbs!
    f_L = np.array([[-0.5, 19.0], [-7.5, 8.0], [-14.0, 2.0], [-8.0, -4.0], [-10.0, -12.0], [-0.5, -19.0]])
    body = build_sculpted_ribbon_mm(f_L, mirror_x(f_L), prof_baroque_keel(1.8, 7.2, 0.50, 0.65, 0.50), n_s=64, n_u=26, z_base=-1.6, min_tip_w_mm=0.9, name="mav_stud")
    m = clip_flat_back_mm(body)
    return add_flat_brooch_rig_mm(m, stitches_xy=[(0.0, 0.0)])


# ===========================================================================
# C023 — CITLALI (Stepped Tribal Upper-Arm Gold Cuff + Curved Night-Wind Headband!)
# ===========================================================================
def citlali_h01_tribal_arm_cuff() -> mf.Manifold:
    """Citlali's Stepped Tribal Gold Upper-Arm Cuff (`01_citlali_ref_1.jpg` jewelry box, prints upright 0 supports!)."""
    arc_half = 86.0  # ~264 deg ergonomic open arm cuff on R=38mm!
    base_L = np.array([[-arc_half, -12.0], [0.0, -12.0]])
    base_R = np.array([[-arc_half, 12.0], [0.0, 12.0]])
    cuff = build_sculpted_ribbon_mm(mirror_loop_L_to_R(base_L), mirror_loop_L_to_R(base_R), prof_concave_fluted_band(2.2, 8.0, 8.0, 4.4), n_s=150, n_u=40, z_base=-1.6, uniform_u=True, name="cit_cuff")
    # Tribal diamond relief bosses spaced evenly around the outer center channel!
    parts = [cuff]
    for cx in np.linspace(-68.0, 68.0, 9):
        parts.append(make_faceted_diamond_gem_mm(float(cx), 0.0, 5.4, 6.2, z_base=2.2, z_girdle=5.8, z_apex=9.4, name=f"cit_d_{cx:.0f}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    wrapped = apply_mw99_dome_wrap(flat, r_horiz=38.0, r_vert=None, bridges=None, max_edge_mm=2.0)
    return wrapped.rotate([90.0, 0.0, 0.0])


def citlali_h02_nightwind_headband_crest() -> mf.Manifold:
    """Citlali's Curved Night-Wind Headband Crest with Central Crescent & Feather Wings (`138 mm` arc)."""
    band_L_in = np.array([[-66.0, -4.0], [-40.0, -5.0], [-16.0, -6.0], [0.0, -6.5]])
    band_L_out = np.array([[-66.0, 2.5], [-40.0, 3.0], [-16.0, 4.0], [0.0, 5.0]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(band_L_in), mirror_loop_L_to_R(band_L_out), prof_concave_fluted_band(2.0, 7.0, 7.4, 4.8), n_s=150, n_u=30, z_base=-1.8, name="cit_hb")
    # Sweeping Natlan wing-plumes rising from the brow center!
    wL_in = np.array([[-6.0, 2.0], [-24.0, 10.0], [-44.0, 14.0]])
    wL_out = np.array([[-8.0, 10.0], [-28.0, 20.0], [-48.0, 21.0]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(1.8, 1.8, 8.4, 0.45), n_s=68, n_u=26, z_base=-1.7, name="cit_wL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(1.8, 1.8, 8.4, 0.45), n_s=68, n_u=26, z_base=-1.75, name="cit_wR")
    star = make_orthogonal_4pt_star_mm(0.0, 6.0, 14.0, 20.0, 14.0, 5.2, 5.2, z_base=-1.6, z_skirt=2.6, z_valley=5.6, z_apex=10.6, name="cit_star")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([band, wL, wR, star], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=80.0, r_vert=125.0, bridges=[(-40.0, -1.0, 10.4, 2.6, 10.0, "y"), (0.0, 0.0, 10.4, 2.6, 11.0, "y"), (40.0, -1.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


# ===========================================================================
# C024 — SKIRK (Abyssal Butterfly-Fin Temple Crown + Engraved Forearm Wing-Guard!)
# ===========================================================================
def skirk_h01_abyssal_temple_crown() -> mf.Manifold:
    """Skirk's Curved Abyssal Butterfly-Fin Temple Crown Frame (`02_skirk_ref_2.jpg`, temple-curved!)."""
    # Curved obsidian hairline C-arch framing 3 fanned faceted crystal wing-blades (`88 x 110 mm`!)
    arch_in = np.array([[-24.0, -44.0], [-14.0, -16.0], [-10.0, 12.0], [-18.0, 38.0]])
    arch_out = np.array([[-32.0, -48.0], [-24.0, -16.0], [-20.0, 14.0], [-26.0, 44.0]])
    arch = build_sculpted_ribbon_mm(arch_in, arch_out, prof_concave_fluted_band(2.0, 8.4, 8.8, 5.6), n_s=110, n_u=32, z_base=-1.8, name="sk_arch")
    # 3 dramatic fanned Abyssal fin blades sweeping upward & outward!
    fins = [
        (np.array([[-16.0, 16.0], [10.0, 40.0], [34.0, 62.0]]), np.array([[-14.0, 2.0], [16.0, 26.0], [38.0, 56.0]]), 9.4),
        (np.array([[-14.0, 2.0], [14.0, 16.0], [38.0, 28.0]]), np.array([[-14.0, -10.0], [14.0, 4.0], [34.0, 20.0]]), 8.4),
        (np.array([[-16.0, -12.0], [8.0, -10.0], [26.0, -6.0]]), np.array([[-18.0, -24.0], [4.0, -22.0], [22.0, -14.0]]), 7.4),
    ]
    parts = [arch]
    for i, (fi, fo, zp) in enumerate(fins):
        parts.append(build_sculpted_ribbon_mm(fi, fo, prof_acanthus_blade(1.8, 1.8, lambda s, zp=zp: zp * (1.0 - 0.30 * s), 0.45), n_s=72, n_u=26, z_base=-1.7 - 0.02 * i, name=f"sk_fin_{i}"))
    gem = make_faceted_diamond_gem_mm(-16.0, -4.0, 6.2, 10.2, z_base=2.6, z_girdle=6.4, z_apex=11.4, name="sk_gem")
    parts.append(gem)
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=130.0, bridges=[(-18.0, -24.0, 10.4, 2.6, 11.0, "y"), (-14.0, 12.0, 10.4, 2.6, 11.0, "y")], max_edge_mm=1.8)


def skirk_h02_abyssal_forearm_wing_guard() -> mf.Manifold:
    """Skirk's Engraved Abyssal Forearm Wing-Plate (`01_skirk_ref_1.jpg` middle inset, forearm-curved!)."""
    top_L = np.array([[-42.0, -12.0], [-28.0, 12.0], [-12.0, 26.0], [0.0, 36.0]])
    bot_L = np.array([[-42.0, -26.0], [-22.0, -22.0], [-10.0, -24.0], [0.0, -30.0]])
    base = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(top_L), lambda s, u, w: 3.4 + 2.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.60), n_s=130, n_u=34, z_base=-1.8, name="sk_fg_base")
    # Raised swirling Abyssal rib crest down the forearm center!
    sw_L_in = np.array([[-24.0, -14.0], [-14.0, 2.0], [-4.0, 16.0], [0.0, 26.0]])
    sw_L_out = np.array([[-30.0, -16.0], [-20.0, 5.0], [-8.0, 20.0], [0.0, 32.0]])
    swirl = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sw_L_in), mirror_loop_L_to_R(sw_L_out), prof_baroque_keel(3.2, 9.2, 0.50, 0.65, 0.45), n_s=120, n_u=26, z_base=1.6, name="sk_fg_sw")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 11.2, z_base=2.6, z_girdle=6.4, z_apex=10.8, name="sk_fg_gem")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([base, swirl, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=44.0, r_vert=None, bridges=[(-20.0, -8.0, 12.0, 2.8, 12.0, "y"), (20.0, -8.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=1.8)


# ===========================================================================
# C025 — GANYU (Flared Scalloped Golden Qilin Neck Bell + Double-Diamond Thigh Harness!)
# ===========================================================================
def ganyu_h01_flared_qilin_neck_bell() -> mf.Manifold:
    """Ganyu's Iconic Flared Scalloped Golden Qilin Temple Neck Bell (`01_ganyu_ref_1.jpg`, prints upright 0 supports!)."""
    # Sculpted revolved hollow temple bell with flared skirt + dual raised equatorial molding rings + top ribbon bail!
    prof = np.array([
        [13.5, 0.0], [18.5, 0.0], [19.5, 2.5], [17.2, 7.0], [15.0, 16.0], [15.8, 17.5],
        [14.2, 19.2], [11.5, 28.0], [6.8, 33.5], [0.0, 35.5], [0.0, 31.0],
        [5.5, 29.0], [9.5, 23.0], [11.5, 13.0], [13.5, 3.5],
    ], dtype=np.float64)
    # Ensure CCW
    if np.sum(prof[:, 0] * np.roll(prof[:, 1], -1) - np.roll(prof[:, 0], -1) * prof[:, 1]) < 0:
        prof = prof[::-1]
    bell = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=64)
    # 8 crisp vertical lotus-flute ribs around the bell exterior + twin equatorial bead rings!
    parts = [bell]
    for k in range(8):
        ang = math.radians(k * 45.0)
        rib = mf.Manifold.cylinder(22.0, 1.8, 1.1, circular_segments=14).rotate([0.0, -14.0, 0.0]).translate([15.2, 0.0, 4.5]).rotate([0.0, 0.0, k * 45.0])
        parts.append(rib)
    # Top knotted suspension bail (thickened self-supporting loop!)
    plinth = mf.Manifold.cylinder(3.4, 6.2, 4.6, circular_segments=32).translate([0.0, 0.0, 33.8])
    bail = (mf.Manifold.cylinder(4.8, 6.0, 6.0, circular_segments=32) - mf.Manifold.cylinder(6.4, 2.8, 2.8, circular_segments=24).translate([0.0, 0.0, -0.8])).rotate([90.0, 0.0, 0.0]).translate([0.0, 2.4, 38.8])
    parts.extend([plinth, bail])
    return clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))


def ganyu_h02_curved_thigh_diamond_lattice() -> mf.Manifold:
    """Ganyu's Curved Gold Double-Diamond Thigh-Harness Lattice Band (`02_ganyu_ref_2.jpg`, thigh-curved!)."""
    # Interlocking triple-diamond open lattice band (`108 x 34 mm`) wrapped cleanly around R=58mm upper thigh!
    def _d(cx):
        do = np.array([[cx, 17.0], [cx - 21.0, 0.0], [cx, -17.0], [cx + 21.0, 0.0]])
        di = np.array([[cx, 11.2], [cx - 14.5, 0.0], [cx, -11.2], [cx + 14.5, 0.0]])
        sub = lambda pts: np.asarray([(1 - j / 10) * pts[i] + (j / 10) * pts[(i + 1) % 4] for i in range(4) for j in range(10)], dtype=np.float64)
        return build_closed_ring_ribbon_mm(sub(di), sub(do), prof_baroque_keel(1.8, 6.8, 0.50, 0.65, 0.45), n_u=26, z_base=-1.6, name=f"gan_d_{cx}")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([_d(-32.0), _d(0.0), _d(32.0)], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=58.0, r_vert=None, bridges=[(-32.0, 14.0, 10.4, 2.6, 10.0, "y"), (32.0, 14.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


# ===========================================================================
# C026 — SHENHE (Mandarin Collar 5-Petal Cloud Clasp + Triple-Molding Curved Arm Cuff!)
# ===========================================================================
def shenhe_h01_collar_cloud_flower_clasp() -> mf.Manifold:
    """Shenhe's Mandarin Collar 5-Petal Gold Cloud-Flower Clasp (`02_shenhe_ref_2.jpg`, `46 mm` dia!)."""
    parts = []
    # 5 interlocking scalloped cloud-petal bezels radiating symmetrically at 72°!
    p_L = np.array([[-2.2, 5.0], [-7.5, 11.0], [-7.8, 17.5], [-3.6, 21.8], [0.0, 22.8]])
    p_in = np.array([[-0.8, 6.5], [-3.2, 11.5], [-3.4, 15.6], [-1.4, 17.8], [0.0, 18.2]])
    for k in range(5):
        a = k * 72.0
        parts.append(build_sculpted_ribbon_mm(_rot_pts(mirror_loop_L_to_R(p_in), a), _rot_pts(mirror_loop_L_to_R(p_L), a), prof_baroque_keel(2.0, 8.4, 0.50, 0.65, 0.38), n_s=64, n_u=24, z_base=-1.7 - 0.02 * k, name=f"sh_pet_{k}"))
    # Solid center cup + domed turquoise cabochon gem + 5 gold micro-beads!
    parts.append(mf.Manifold.cylinder(5.8, 11.0, 11.0, circular_segments=44).translate([0.0, 0.0, -1.6]))
    parts.append(make_domed_bead_mm(0.0, 0.0, 6.8, 6.8, z_base=2.2, z_foot=5.4, z_peak=10.6, name="sh_gem"))
    for k in range(5):
        rad = math.radians(k * 72.0 + 36.0)
        parts.append(make_domed_bead_mm(10.5 * math.cos(rad), 10.5 * math.sin(rad), 2.2, 2.2, z_base=2.0, z_foot=5.2, z_peak=8.8, n_ang=18, n_rad=7, name=f"sh_b_{k}"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def shenhe_h02_triple_molding_arm_cuff() -> mf.Manifold:
    """Shenhe's Curved Wide Triple-Molding Gold Upper-Arm Cuff (`02_shenhe_ref_2.jpg` top-left, `104 x 42 mm`!)."""
    bot_L = np.array([[-52.0, -20.0], [0.0, -21.0]])
    top_L = np.array([[-52.0, 20.0], [0.0, 21.0]])
    base = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(top_L), lambda s, u, w: 3.4 + 1.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.5), n_s=130, n_u=34, z_base=-1.8, name="sh_c_base")
    parts = [base]
    # 3 crisp raised horizontal parallel gold moldings running continuously across the curved cuff!
    for idx, my in enumerate((-16.5, 0.0, 16.5)):
        mL_b = np.array([[-52.0, my - 3.2], [0.0, my - 3.6]])
        mL_t = np.array([[-52.0, my + 3.2], [0.0, my + 3.6]])
        parts.append(build_sculpted_ribbon_mm(mirror_loop_L_to_R(mL_b), mirror_loop_L_to_R(mL_t), prof_baroque_keel(3.2, 8.4 if idx == 1 else 7.8, 0.50, 0.65, 0.42), n_s=130, n_u=24, z_base=1.5, name=f"sh_mold_{idx}"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 8.2, 12.0, z_base=2.6, z_girdle=6.8, z_apex=11.4, name="sh_c_gem"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=52.0, r_vert=None, bridges=[(-28.0, 0.0, 12.0, 2.8, 12.0, "y"), (28.0, 0.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


def main():
    only = set(sys.argv[1:])
    jobs = [
        ("C021", "#DCB452", ["P02", "P03"], [
            {"id": "H01", "slug": "Wanderer_Swept_Metal_Feather_Pendant", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Chest / Left Shoulder Cord", "mount": "Dead-flat Z=0 (0 supports): 28mm brooch bay + Ø8mm magnet + top bail",
             "builder": wanderer_h01_metal_feather_pendant},
            {"id": "H02", "slug": "Wanderer_Collar_CrescentEye_Medallion", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Upper Chest Collar Emblem", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet",
             "builder": wanderer_h02_crescent_eye_medallion},
        ]),
        ("C022", "#DCB24A", ["P01a", "P01b", "P03", "P06"], [
            {"id": "H01a", "slug": "Mavuika_PyroArchon_Flame_Sunglasses_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Face / Forehead (IPD 64mm)", "mount": "MW_100 Face-Curved (R=80mm) + twin temple strap bridges + 4 eyelets",
             "builder": lambda: mavuika_h01_flame_sunglasses(True)},
            {"id": "H01b", "slug": "Mavuika_PyroArchon_Flame_Sunglasses_Curved_Clean", "qty": 1, "curved": True, "needs_supports": True, "optional_clean": True,
             "zone": "Flame Sunglasses (Clean Frame)", "mount": "MW_100 Face-Curved clean frame (fits glasses arms)",
             "builder": lambda: mavuika_h01_flame_sunglasses(False)},
            {"id": "H02", "slug": "Mavuika_8Point_SolarGear_Chest_Medallion", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Chest Bodysuit Zipper", "mount": "Dead-flat Z=0 (0 supports): twin flush stitch tunnels",
             "builder": mavuika_h02_solar_gear_chest_medallion},
            {"id": "H03", "slug": "Mavuika_Biker_FlameWing_Rivet_Stud", "qty": 10, "curved": False, "needs_supports": False,
             "zone": "Jacket Lapels, Hips & Boots", "mount": "Dead-flat Z=0: flush stitch tunnel",
             "builder": mavuika_h03_biker_flame_wing_stud},
        ]),
        ("C023", "#DCB858", ["P01a", "P01b", "P02"], [
            {"id": "H01", "slug": "Citlali_Stepped_Tribal_UpperArm_Gold_Cuff", "qty": 1, "curved": True, "needs_supports": False,
             "zone": "Upper Arm (Sculpted Tribal Cuff)", "mount": "Ergonomic Ø76mm open split cuff — prints upright with 0 supports!",
             "builder": citlali_h01_tribal_arm_cuff},
            {"id": "H02", "slug": "Citlali_NightWind_Winged_Headband_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Crown / Forehead Headband", "mount": "MW_100 Head-Curved (R=80/125mm) + 3 diamond-roof bridges + 6 eyelets",
             "builder": citlali_h02_nightwind_headband_crest},
        ]),
        ("C024", "#C8D2E8", ["P01a", "P01b", "P02"], [
            {"id": "H01", "slug": "Skirk_Abyssal_ButterflyFin_Temple_Crown_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Left Temple / Hair Crown", "mount": "MW_100 Head-Curved (R=78/130mm) + twin diamond-roof bridges + 4 eyelets",
             "builder": skirk_h01_abyssal_temple_crown},
            {"id": "H02", "slug": "Skirk_Engraved_Abyssal_Forearm_WingGuard_Curved", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Forearms / Sleeves", "mount": "MW_100 Forearm-Curved (R=44mm) + twin 12mm strap bridges + 4 eyelets",
             "builder": skirk_h02_abyssal_forearm_wing_guard},
        ]),
        ("C025", "#DCB452", ["P01", "P02a", "P02b"], [
            {"id": "H01", "slug": "Ganyu_Flared_Scalloped_Qilin_Neck_Bell", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Throat Collar Ribbon", "mount": "Hollow fluted upright temple bell + top bail (0 supports!)",
             "builder": ganyu_h01_flared_qilin_neck_bell},
            {"id": "H02", "slug": "Ganyu_DoubleDiamond_Thigh_Lattice_Curved", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Upper Thigh Harness Bands", "mount": "MW_100 Thigh-Curved (R=58mm) + twin hidden clip bridges + 4 eyelets",
             "builder": ganyu_h02_curved_thigh_diamond_lattice},
        ]),
        ("C026", "#DCB654", ["P01a", "P01b", "P03"], [
            {"id": "H01", "slug": "Shenhe_MandarinCollar_5Petal_CloudFlower_Clasp", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Throat Mandarin Collar", "mount": "Dead-flat Z=0 (0 supports): 24mm brooch bay + Ø8mm magnet",
             "builder": shenhe_h01_collar_cloud_flower_clasp},
            {"id": "H02", "slug": "Shenhe_TripleMolding_UpperArm_Cuff_Curved", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Upper Arms / Sleeve Tops", "mount": "MW_100 Arm-Curved (R=52mm) + twin 12mm strap bridges + 4 eyelets",
             "builder": shenhe_h02_triple_molding_arm_cuff},
        ]),
    ]

    for code, col, reps, heroes in jobs:
        if only and code not in only:
            continue
        upgrade_character_heroes(code, heroes, replaces_ids=reps, hero_color=col, rebuild_3mf=True, render_proof=True)
    print("\nHERO BATCH 4 (C021-C026) COMPLETE!")


if __name__ == "__main__":
    main()
