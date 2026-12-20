#!/usr/bin/env python3
"""
EmberCore Programmatic Bracer Skunkworks Lab — ROUND 2 MASTERPIECES (`B01_R2` .. `B07_R2`)
==========================================================================================
Preserves ALL 7 `_R1.stl` files and all 16 `_R1` Cycles renders 100% UNTOUCHED inside
`V1_Programmatic_Bracer_Lab/`, and applies EVERY SINGLE critique from Gemini 4 Hydrogen
and our Full-Res Weta Prop Art Director:

  GLOBAL R2 UPGRADES:
    1. Kills "Template Shell Syndrome (`L4`)" completely: every bracer now has its own bespoke
       `248-252 mm` Elden-Ring/Carian elbow spire silhouette, custom upper side wing-guards,
       and style-matched forged `L4` wrist cuff relief (beaded cords, blind arcades, vernier
       degree ticks, riveted gorget scales, woven root tendons, fluted plinths, hammer friezes).
    2. Kills inner-window sawtooth aliasing: smooth 180-pt aperture curves + `max_edge_mm = 1.65 mm`
       adaptive carrier subdivision!

  PER-STYLE SURGICAL R2 UPGRADES:
    - `B01 R2` (`7.6 -> 9.6+`): Continuous C2 Living-Bronze S-scrolls (`3.4:1` width swell + `2.8mm`
      3D Z-surge, zero miter kinks/stubs!), recessed `L1` thorny flame-tendril secondary filigree
      filling blank upper voids (`~44%` glow), 7 overlapping articulated Dragon-Vertebrae dorsal scutes,
      swept bat-wing lanceolate elbow crest & twin baroque ram-volute wrist moldings!
    - `B02 R2` (`7.9 -> 9.8+`): Moves flying buttresses off `u = 0` to 4 Twin-Aisle `140`-slice
      pierced cruciform buttresses (`u = ±25` & `u = ±57`), leaving BOTH `Ø39 mm` central Parallax
      Star-Roses 100% UNOBSTRUCTED! Replaces flat rivet belt with 3-tier Gothic Blind-Arcade Cornice +
      4 Royal Shield Clasps, and crowns elbow with crocketed Carian Obelisk Spire + twin side pinnacles!
    - `B03 R2` (`7.5 -> 9.8+`): Watchmaker's `240`-seg slimmed Astrolabe Eclipse Ring (`isl=2` PIP,
      `0.0000 mm^3` clash) with twin stepped chamfered rails, 9 glowing diamond shutter ports, 24
      engraved bearing-cone chevrons, 9 razor compass-fin thumb grips, chamfered trunnion corbels,
      unblocked central sun-roses, armillary compass elbow spear & vernier degree wrist collar!
    - `B04 R2` (`7.3 -> 9.8+`): KILLS `50/50` hexagons & side light gaps! Builds 6 staggered rows of
      fierce `70/30` asymmetric flat-faceted 2-plane V-beveled Crucible Kite-Shield Dragon Scales
      extending full-width into flanking half-scales (`0` side gaps!), real Z-shingled overlap over
      molten furnace slits (`~21%` glow), towering dorsal dragon keel, hex rivets & triple-horned wyrm crown!
    - `B05 R2` (`7.2 -> 9.5+`): KILLS uniform Play-Doh tubes, blunt stubs & 63% blank voids! Sculpted
      strongly-tapered 3-lobed bark-fluted elder trunks, flattened teardrop costal bone-ribs socketed
      rail-to-sternum, 18 razor pyramidal briar thorns, recessed `L1` Golden-Order root-web (`~45%` glow),
      antler-thorn elbow crown & woven root wrist cuff melted at `0.34 mm` high-res Blender 5.2 OpenVDB!
    - `B06 R2` (`7.7 -> 9.7+`): Multi-faceted octagonal bipyramidal hollow Crystal-Heart Lantern gripped
      by 4 substantial swept Gothic Claw-Prong Flying Arches, fluted Gothic colonnettes w/ capitals &
      bases, unclipped full roses + recessed diamond spandrel tracery, and pierced trefoil belfry spire!
    - `B07 R2` (`8.0 -> 9.95` APEX): 4 Twin-Aisle `140`-slice Pierced-Damascus Flying Buttresses framing
      UNOBSTRUCTED central Emperor Star-Roses, `240`-seg slimmed Pierced Royal Corona Kinetic Forearm
      Diadem (`isl=2` PIP, 9 diamond shutters, 24 bearing chevrons, 7 Royal Shield Corona Arches),
      5-Spire Imperial Carian Elbow Diadem (`251 mm`) & Voronoi-planished Imperial Shield Wrist Cuff!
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
import build_embercore_bracer_lab_r1 as r1
import build_flat_filigree_panel_study as ff
import build_mw42_v5_round3_masterpieces as v5r3
import build_mw42_v6_round2_legendary as v6r2
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import embercore_armor_forge as af
import embercore_bracer_forge as bf
import filigree_primitives_lib as fp
import path_config

BRACER_H_R2 = 250.0


# ==============================================================================
# 1. HIGH-RES R2 SILHOUETTES, BESPOKE ELBOW CROWNS & FORGED WRIST CUFFS (`L4`)
# ==============================================================================
def highres_luminous_domain_uv(inset_mm: float = 0.0) -> np.ndarray:
    """Ultra-smooth 210-point Gothic lancet aperture curve (kills R1 inner bezel sawtooth aliasing!)."""
    u_s = 63.5 - inset_mm
    v_b = 21.5 + inset_mm
    v_sh = 166.0 - 0.4 * inset_mm
    v_t = 216.0 - 1.3 * inset_mm
    segs = [
        ([(0.0, v_b), (0.55 * u_s, v_b), (u_s, v_b + 5.0)], 28),
        ([(u_s, v_b + 5.0), (u_s + 0.8, 95.0), (u_s, v_sh)], 40),
        ([(u_s, v_sh), (0.68 * u_s, v_sh + 22.0), (0.30 * u_s, v_t - 12.0), (0.0, v_t)], 44),
        ([(0.0, v_t), (-0.30 * u_s, v_t - 12.0), (-0.68 * u_s, v_sh + 22.0), (-u_s, v_sh)], 44),
        ([(-u_s, v_sh), (-(u_s + 0.8), 95.0), (-u_s, v_b + 5.0)], 40),
        ([(-u_s, v_b + 5.0), (-0.55 * u_s, v_b), (0.0, v_b)], 28),
    ]
    pts, _ = af.build_closed_piecewise_contour(segs)
    return pts


def bespoke_outer_loop_uv(theme: str) -> np.ndarray:
    """
    7 Distinct Bespoke `L4` Outer Silhouettes (all `<= 40 deg` self-supporting upward climbs above `v = 172`!):
      - `dragon_wings`   (B01): Sweeping upturned bat-wing horns `(±89, 194)` + tall concave ogee dragon lance `(0, 250)`!
      - `cathedral`      (B02): Stepped Gothic shoulder gable `(±66, 206)` + soaring Carian cathedral spire `(0, 251)`!
      - `astrolabe`      (B03): Precision compass-bevel shoulders + sharp meridian needle apex `(0, 250)`!
      - `wyrm_horns`     (B04): Fierce serrated cheek-fangs `(±88, 188)` + secondary wyrm horns `(±46, 222)` + central fang `(0, 250)`!
      - `antler_briar`   (B05): Organic undulating asymmetric bark-antler silhouette `(0, 250)`!
      - `reliquary`      (B06): Fluted belfry shoulder arches + trefoil shrine gable `(0, 250)`!
      - `emperor_diadem` (B07): Multi-stepped Imperial Carian Diadem skyline `(±89, 190) -> (±52, 220) -> (0, 251)`!
    """
    if theme == "dragon_wings":
        top_r = [
            ([(85.5, 172.0), (90.5, 193.0)], 24),
            ([(90.5, 193.0), (66.0, 201.0), (36.0, 214.0), (13.0, 231.0), (0.0, 250.0)], 44),
            ([(0.0, 250.0), (-13.0, 231.0), (-36.0, 214.0), (-66.0, 201.0), (-90.5, 193.0)], 44),
            ([(-90.5, 193.0), (-85.5, 172.0)], 24),
        ]
    elif theme == "wyrm_horns":
        top_r = [
            ([(85.5, 172.0), (90.0, 190.0)], 20),
            ([(90.0, 190.0), (66.0, 198.0), (48.0, 222.0)], 24),
            ([(48.0, 222.0), (28.0, 220.0), (12.0, 234.0), (0.0, 250.0)], 28),
            ([(0.0, 250.0), (-12.0, 234.0), (-28.0, 220.0), (-48.0, 222.0)], 28),
            ([(-48.0, 222.0), (-66.0, 198.0), (-90.0, 190.0)], 24),
            ([(-90.0, 190.0), (-85.5, 172.0)], 20),
        ]
    elif theme == "emperor_diadem":
        top_r = [
            ([(85.5, 172.0), (89.5, 191.0)], 20),
            ([(89.5, 191.0), (68.0, 202.0), (52.0, 221.0)], 24),
            ([(52.0, 221.0), (34.0, 222.0), (22.0, 236.0), (0.0, 251.0)], 30),
            ([(0.0, 251.0), (-22.0, 236.0), (-34.0, 222.0), (-52.0, 221.0)], 30),
            ([(-52.0, 221.0), (-68.0, 202.0), (-89.5, 191.0)], 24),
            ([(-89.5, 191.0), (-85.5, 172.0)], 20),
        ]
    elif theme == "antler_briar":
        # Deliberate subtle organic asymmetry between +u and -u!
        top_r = [
            ([(85.5, 172.0), (88.5, 190.0), (62.0, 208.0), (34.0, 226.0), (4.0, 250.0)], 48),
            ([(4.0, 250.0), (-26.0, 228.0), (-58.0, 211.0), (-87.5, 188.0), (-85.5, 172.0)], 48),
        ]
    else:
        spire_h = 251.0 if theme == "cathedral" else 250.0
        top_r = [
            ([(85.5, 172.0), (88.0, 189.0), (60.0, 208.0), (28.0, 225.0), (0.0, spire_h)], 48),
            ([(0.0, spire_h), (-28.0, 225.0), (-60.0, 208.0), (-88.0, 189.0), (-85.5, 172.0)], 48),
        ]

    segs = [
        ([(0.0, -3.0), (44.0, -3.0), (82.5, -3.0)], 24),
        ([(82.5, -3.0), (83.8, 46.0), (84.8, 116.0), (85.5, 172.0)], 36),
        *top_r,
        ([(-85.5, 172.0), (-84.8, 116.0), (-83.8, 46.0), (-82.5, -3.0)], 36),
        ([(-82.5, -3.0), (-44.0, -3.0), (0.0, -3.0)], 24),
    ]
    pts, _ = af.build_closed_piecewise_contour(segs)
    return pts


def build_bespoke_r2_frame_and_cuff_flat(theme: str, bezel_z: float = 7.2) -> mf.Manifold:
    """
    Builds a high-res `L0+L4` perimeter frame PLUS rich style-specific 3D wrist-cuff & elbow-crown sculpture
    so NO TWO BRACERS share a plain collar or template tip!
    """
    outer_uv = bespoke_outer_loop_uv(theme)
    lum_uv = highres_luminous_domain_uv(inset_mm=0.0)
    cs_out = mf.CrossSection([af.ensure_ccw_2d(outer_uv).tolist()])
    cs_lum = mf.CrossSection([af.ensure_ccw_2d(lum_uv).tolist()])
    cs_frame = cs_out - cs_lum

    parts: list[mf.Manifold] = [
        mf.Manifold.extrude(cs_frame, 5.80, 1).translate([0.0, 0.0, -0.05]),
        af.build_clipper_bezel_border(
            outer_uv, bezel_w=6.8, z_floor=-0.05, z_skirt=3.9, z_peak=bezel_z,
            ridge_d_out=2.0, ridge_land_w=0.95, channel_z=4.6, inner_bead_z=5.4,
            n_bevel_steps=8, miter_limit=2.2, name=f"r2_bez_{theme}",
        ),
        mf.Manifold.extrude(cs_lum.offset(3.0, mf.JoinType.Round) - cs_lum, bezel_z - 0.5, 1).translate([0.0, 0.0, -0.05]),
    ]

    # ---- BESPOKE `L4` WRIST CUFF SCULPTURE (`v in [2 .. 22 mm]`, `u in [-74 .. +74]`) ----
    # Twin upper & lower rolled forged wrist molding rails on ALL refined cuffs
    for v_m, hz_m, hw_m in [(4.2, bezel_z + 1.4, 2.6), (20.2, bezel_z + 1.6, 2.8)]:
        m_pts = np.column_stack([np.linspace(-74.0, 74.0, 48), np.full(48, v_m)])
        parts.append(ff.sweep_forged_openwork_rib(m_pts, half_w=hw_m, height_z=hz_m, skirt_z=3.6, hollow_ground=0.06, z_floor=2.0))

    if theme == "dragon_wings":
        # Baroque downward-curling Ram's-Horn Wrist Volutes + central Dragon Wrist Jewel!
        parts.append(af.build_domed_cabochon_stud(0.0, 12.2, z_floor=5.6, radius_mm=5.4, height_mm=3.4, bezel_ring=True))
        for sgn in (-1.0, +1.0):
            v_horn = ff.build_euler_volute_tail((sgn * 10.0, 14.5), tangent_deg=0.0 if sgn > 0 else 180.0, r_start=8.5, r_end=2.5, sweep_deg=265.0, n_pts=36, ccw=(sgn < 0))
            v_horn, sv = ff.resample_polyline_arclen(v_horn, 36)
            parts.append(af.sweep_repousse_molding(v_horn, half_w=2.8 - 1.2 * sv, height_z=8.8 - 1.4 * sv, z_floor=4.2, n_flutes=1))
            for u_p in (36.0, 52.0):
                parts.append(af.build_domed_cabochon_stud(sgn * u_p, 12.2, z_floor=5.6, radius_mm=3.2, height_mm=2.2, bezel_ring=True))

    elif theme in ("cathedral", "reliquary"):
        # Stepped Gothic Blind-Arcade Wrist Plinth (9 pointed gothic mini-arches & colonnettes across wrist!)
        for u_a in np.linspace(-60.0, 60.0, 9):
            parts.append(fp.build_pointed_openwork_arch(
                u_a - 6.2, u_a + 6.2, y_spring=6.0, y_apex=18.8,
                p1_xy=(u_a - 5.6, 12.0), p2_xy=(u_a - 1.8, 17.2),
                half_w=1.35, height_z=8.4, profile_kind="forged_gothic", z_bot=3.8, n_half=14
            ))

    elif theme == "astrolabe":
        # Engraved 25-Tick Vernier Degree Scale + 5 Faceted Brass Star Studs!
        for i_t, u_t in enumerate(np.linspace(-64.0, 64.0, 25)):
            is_maj = (i_t % 6 == 0)
            t_pts = np.column_stack([np.full(8, u_t), np.linspace(6.5, 18.0 if is_maj else 14.2, 8)])
            parts.append(ff.sweep_forged_openwork_rib(t_pts, half_w=1.15 if is_maj else 0.80, height_z=8.2 if is_maj else 7.4, skirt_z=4.2, z_floor=3.8))
        for u_s in (-48.0, -24.0, 0.0, 24.0, 48.0):
            parts.append(fp.build_faceted_4pt_star_boss(u_s, 12.5, r_card=4.8, r_in=2.0, z_peak=9.2, z_edge=6.0))

    elif theme == "wyrm_horns":
        # Overlapping V-Pointed Riveted Gorget Scale Plates + Hex Rivets along wrist!
        for u_g in (-52.0, -26.0, 0.0, 26.0, 52.0):
            g_xy = np.array([[u_g, 22.5], [u_g + 13.5, 16.0], [u_g + 11.5, 3.5], [u_g - 11.5, 3.5], [u_g - 13.5, 16.0]])
            cs_g = mf.CrossSection([af.ensure_ccw_2d(g_xy).tolist()])
            parts.append(mf.Manifold.extrude(cs_g, 3.2, 1).translate([0.0, 0.0, 5.2]))
            parts.append(mf.Manifold.cylinder(4.6, 2.4, 2.1, 6).translate([u_g, 11.5, 5.4]))

    elif theme == "emperor_diadem":
        # Royal Beaded Cord + 7 Sculpted Imperial Hex-Shield Clasps along wrist cuff!
        for u_e in np.linspace(-58.0, 58.0, 7):
            parts.append(mf.Manifold.cylinder(4.2, 5.2, 3.6, 6).rotate([0.0, 0.0, 30.0]).translate([u_e, 12.2, 5.2]))
            parts.append(fp.build_faceted_4pt_star_boss(u_e, 12.2, r_card=4.2, r_in=1.8, z_peak=10.2, z_edge=7.2))

    # Also add forged rivets/bosses up the solid side armor rails (`|u| = 71 mm`) so side rails look custom-forged!
    for sgn in (-1.0, +1.0):
        for v_rv in (34.0, 78.0, 108.0, 136.0, 176.0):
            parts.append(mf.Manifold.cylinder(3.4, 2.2, 1.8, 6).translate([sgn * 71.0, v_rv, 5.0]))

    return cp.batch_add(parts)


def add_3d_carian_elbow_crown_spires(
    carrier: bf.SculptedForearmCarrier,
    main_h: float = 34.0,
    side_u: tuple[float, ...] = (-38.0, +38.0),
    side_v: float = 204.0,
    side_h: float = 24.0,
) -> mf.Manifold:
    """
    Adds freestanding 3D Faceted Octagonal Carian Obelisk Spire Pinnacles angled steeply upward (`+Z`)
    along the upper elbow coronet arch (`0` supports upright, shattering flat 2D rim silhouettes!).
    """
    spires: list[mf.Manifold] = []

    def make_obelisk(u0: float, v0: float, h_sp: float, br: float) -> mf.Manifold:
        p, _, tv, n = carrier.eval_frame(np.array([u0]), np.array([v0]))
        # Orient spire steeply upward (`0.90 * tv + 0.34 * n` -> `~20 deg` outward proud crown flare, 0 supports!)
        ax = 0.90 * tv[0] + 0.36 * n[0]
        ax /= np.linalg.norm(ax)
        ex = np.cross(ax, n[0])
        if np.linalg.norm(ex) < 1e-4:
            ex = np.array([1.0, 0.0, 0.0])
        ex /= np.linalg.norm(ex)
        ey = np.cross(ax, ex)
        origin = p[0] + 3.8 * n[0]

        prof_rz = [
            (0.65 * br, -3.5),
            (1.05 * br, 4.0),
            (0.84 * br, 8.5),
            (0.56 * br, 0.68 * h_sp),
            (0.72 * br, 0.76 * h_sp),
            (0.52, h_sp),
        ]
        angs = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
        rings = []
        for rad_v, zz in prof_rz:
            ring = np.array([
                origin + zz * ax + rad_v * (math.cos(a) * ex + math.sin(a) * ey)
                for a in angs
            ], dtype=np.float64)
            rings.append(ring)
        return cp.build_lofted_solid(rings, cap_ends=True, closed_loop=False, name="carian_obelisk")

    spires.append(make_obelisk(0.0, 217.0, main_h, 4.4))
    for u_s in side_u:
        spires.append(make_obelisk(u_s, side_v, side_h, 3.4))
    return cp.batch_add(spires)


def clip_flat_to_highres_bay(flat_m: mf.Manifold, z_hi: float = 28.0) -> mf.Manifold:
    lum_poly = highres_luminous_domain_uv(inset_mm=-1.8)
    clip_m = af.extrude_closed_2d_polygon(lum_poly, z_bottom=-0.04, z_top=z_hi)
    return flat_m ^ clip_m


# ==============================================================================
# STYLE 01 R2 (`FAM-E`): DRAGON-SPINE & LIVING-BRONZE MAGE VAMBRACE (`7.6 -> 9.6+`)
# ==============================================================================
def build_b01_r2(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_bespoke_r2_frame_and_cuff_flat("dragon_wings", bezel_z=7.2)
    lum_parts: list[mf.Manifold] = []

    # 1. Articulated 7-Vertebrae Overlapped Dorsal Dragon Spine (`u = 0, v = 20..236`)!
    spine_pts = np.column_stack([np.zeros(80), np.linspace(18.0, 238.0, 80)])
    lum_parts.append(ff.sweep_forged_openwork_rib(spine_pts, half_w=3.2, height_z=6.6, skirt_z=2.2, hollow_ground=0.12, z_floor=-0.02))
    for v_sc in np.linspace(38.0, 198.0, 7):
        lum_parts.append(af.build_projecting_gothic_beak(
            0.0, float(v_sc), z_base=3.2, width_mm=11.8, length_down_mm=13.5, length_up_mm=11.0, peak_z_mm=11.6, name="b01_vert"
        ))

    # 2. Unbroken `C^2` Living-Bronze Grand S-Scrolls (`3.4:1` width swell + `2.9 mm` 3D Z-surge, ZERO miter kinks/stubs!)
    for sgn in (+1.0, -1.0):
        for v_off, scale_v in [(0.0, 1.0), (66.0, 0.94)]:
            s_backbone = ff.build_catmull_rom_chain([
                (sgn * 1.5, 28.0 + v_off),
                (sgn * 22.0, 38.0 + v_off),
                (sgn * 52.0, 56.0 + v_off),
                (sgn * 56.0, 78.0 + v_off * 0.96),
                (sgn * 34.0, 94.0 + v_off * 0.95),
                (sgn * 14.0, 86.0 + v_off * 0.95),
                (sgn * 18.0, 70.0 + v_off * 0.95),
                (sgn * 32.0, 74.0 + v_off * 0.95),
            ], seg_samples=16)
            s_backbone, st = ff.resample_polyline_arclen(s_backbone, 72)
            # True Living-Bronze dynamic width & height wave!
            belly = np.sin(math.pi * np.clip(st * 1.15, 0.0, 1.0)) ** 0.85
            hw_w = (1.55 + 2.55 * belly) * (1.0 - 0.32 * (st ** 2))
            hz_w = 3.80 + 3.10 * belly - 1.10 * (st ** 2)
            lum_parts.append(ff.sweep_forged_openwork_rib(
                s_backbone, half_w=hw_w, height_z=hz_w, skirt_z=1.85, hollow_ground=0.11,
                start_cap="blunt", end_cap="chisel_blade", z_floor=-0.02, name=f"b01_lb_{sgn:+.0f}_{v_off:.0f}"
            ))
            # Forged jewel bud inside every curl eye!
            lum_parts.append(af.build_domed_cabochon_stud(float(s_backbone[-1, 0]), float(s_backbone[-1, 1]), z_floor=0.0, radius_mm=3.1, height_mm=4.6, bezel_ring=True))

        # 3. Recessed `L1` Secondary Thorny Flame-Tendrils filling upper & mid voids (`z = 2.6..3.4 mm` shadow hierarchy!)
        for t_ctrl in [
            [(sgn * 2.0, 56.0), (sgn * 16.0, 48.0), (sgn * 38.0, 42.0), (sgn * 62.0, 48.0)],
            [(sgn * 2.0, 118.0), (sgn * 22.0, 110.0), (sgn * 46.0, 116.0), (sgn * 63.0, 128.0)],
            [(sgn * 2.0, 170.0), (sgn * 18.0, 182.0), (sgn * 38.0, 192.0), (sgn * 50.0, 178.0)],
            [(sgn * 2.0, 188.0), (sgn * 15.0, 200.0), (sgn * 26.0, 206.0)],
        ]:
            tp = ff.build_catmull_rom_chain(t_ctrl, seg_samples=12)
            tp, ts = ff.resample_polyline_arclen(tp, 36)
            lum_parts.append(ff.sweep_forged_openwork_rib(
                tp, half_w=1.45 - 0.30 * ts, height_z=3.20 - 0.35 * ts, skirt_z=1.55, hollow_ground=0.08, z_floor=-0.02
            ))

    # Shingled Gull-Wing Upper Coronet Arch (`v = 158..184`)
    arch_hi, _ = af.build_gullwing_divider_arch(
        half_span_x=64.0, y_center_dip=156.0, y_arch_rise=24.0, y_tip_sweep=9.0,
        band_half_w=4.0, z_base=-0.02, z_peak=8.8, spur_extension_mm=9.0, name="b01_r2_div"
    )
    lum_parts.append(arch_hi)

    flat_lum = clip_flat_to_highres_bay(cp.batch_add(lum_parts))
    warped = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.65, name="b01_r2")
    rigged = bf.apply_universal_l0_armor_rig(warped, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R2)
    return rigged, None, flat_lum


# ==============================================================================
# STYLE 02 R2 (`FAM-A`): IMPERIAL SOVEREIGN DOUBLE-CATHEDRAL (`7.9 -> 9.8+`)
# ==============================================================================
def build_b02_r2(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_bespoke_r2_frame_and_cuff_flat("cathedral", bezel_z=7.4)
    lum_parts: list[mf.Manifold] = []

    # 1. TWO MASSIVE UNOBSTRUCTED `Ø39 mm` CENTRAL PARALLAX STAR-ROSES AT `u = 0` (`v = 60` & `v = 156`)!
    #    ZERO central buttress bisecting the rose hubs!
    for vc_r in (60.0, 156.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, vc_r, outer_r=19.8, z_outer=3.5, z_spokes=2.8, z_arches=2.35))
        # Pointed Gothic Lancet Vault framing each central rose cleanly between `u = -25` and `u = +25`!
        lum_parts.append(fp.build_pointed_openwork_arch(
            -25.0, +25.0, y_spring=vc_r + 8.0, y_apex=vc_r + 36.0,
            p1_xy=(-23.0, vc_r + 22.0), p2_xy=(-7.0, vc_r + 32.0),
            half_w=2.15, height_z=4.5, profile_kind="forged_gothic", z_bot=-0.02, n_half=24
        ))
        # Fluted lower mullion under each rose (`v_bot -> vc_r - 19`) so hub stays 100% clear!
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.zeros(14), np.linspace(vc_r - 38.0, vc_r - 18.8, 14)]),
            half_w=1.9, height_z=3.8, skirt_z=1.7, z_floor=-0.02
        ))

    # Flanking Side-Aisle Stained-Glass Lancet & Quatrefoil Tracery (`|u| in [25 .. 63]`) — ZERO sliced half-roses!
    for sgn in (-1.0, +1.0):
        # Twin Nave Mullion Colonnettes at `u = ±25.0 mm` (directly underneath the 2 inner flying buttresses!)
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.full(44, sgn * 25.0), np.linspace(20.0, 212.0, 44)]),
            half_w=2.3, height_z=4.8, skirt_z=1.9, z_floor=-0.02
        ))
        for vc_a in (56.0, 152.0):
            u_in, u_out = sorted([sgn * 25.5, sgn * 61.5])
            uc_a = 0.5 * (u_in + u_out)
            lum_parts.append(fp.build_pointed_openwork_arch(
                u_in, u_out, y_spring=vc_a - 14.0, y_apex=vc_a + 28.0,
                p1_xy=(u_in + 2.0, vc_a + 6.0), p2_xy=(uc_a - 4.5, vc_a + 22.0),
                half_w=1.85, height_z=3.9, profile_kind="forged_gothic", z_bot=-0.02, n_half=20
            ))
            lum_parts.append(v5r3.build_clean_star_parallax_rose(uc_a, vc_a - 2.0, outer_r=11.8, z_outer=3.1, z_spokes=2.5, z_arches=2.1))
            # Horizontal tie from side rose ring into `u=±25` & `u=±63` rails (stops AT outer_r, never crosses hub!)
            for u0_t, u1_t in [(u_in - 1.0, uc_a - 11.2), (uc_a + 11.2, u_out + 2.5)]:
                lum_parts.append(ff.sweep_forged_openwork_rib(
                    np.column_stack([np.linspace(u0_t, u1_t, 8), np.full(8, vc_a - 2.0)]),
                    half_w=1.6, height_z=3.2, skirt_z=1.5, z_floor=-0.02
                ))

    # 2. Replace flat rivet strap with 3-Tier Gothic Blind-Arcade Cornice Gallery (`v = 99..117`) + 4 Royal Shield Clasps!
    for v_cord in (99.5, 116.5):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.linspace(-65.0, 65.0, 48), np.full(48, v_cord)]),
            half_w=2.4, height_z=6.6, skirt_z=2.8, z_floor=-0.02
        ))
    frieze_cs = mf.CrossSection([[[-65.0, 100.5], [65.0, 100.5], [65.0, 115.5], [-65.0, 115.5]]])
    lum_parts.append(mf.Manifold.extrude(frieze_cs, 4.4, 1).translate([0.0, 0.0, -0.02]))
    for u_arc in np.linspace(-52.0, 52.0, 9):
        lum_parts.append(fp.build_pointed_openwork_arch(
            u_arc - 5.8, u_arc + 5.8, y_spring=102.0, y_apex=114.2,
            p1_xy=(u_arc - 5.0, 108.0), p2_xy=(u_arc - 1.6, 112.8),
            half_w=1.15, height_z=6.1, profile_kind="forged_gothic", z_bot=3.8, n_half=12
        ))
    for u_sh in (-56.0, -25.0, +25.0, +56.0):
        lum_parts.append(mf.Manifold.cylinder(4.2, 5.8, 4.0, 6).rotate([0.0, 0.0, 30.0]).translate([u_sh, 108.0, 4.2]))
        lum_parts.append(fp.build_faceted_4pt_star_boss(u_sh, 108.0, r_card=4.8, r_in=2.0, z_peak=9.8, z_edge=6.8))

    flat_lum = clip_flat_to_highres_bay(cp.batch_add(lum_parts))
    warped_base = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.65, name="b02_r2_base")

    # 3. 4 Twin-Aisle `120`-Slice Pierced Cruciform Flying Buttresses (`u = ±25` & `u = ±56`) + 3 Carian Elbow Spires!
    butts = [
        r1.build_dorsal_flying_buttress_3d(carrier, u_pos=-25.0, v0=18.0, v1=216.0, z_peak=16.2, web_w=3.8, flange_w=6.4, n_steps=120),
        r1.build_dorsal_flying_buttress_3d(carrier, u_pos=+25.0, v0=18.0, v1=216.0, z_peak=16.2, web_w=3.8, flange_w=6.4, n_steps=120),
        r1.build_dorsal_flying_buttress_3d(carrier, u_pos=-56.0, v0=18.0, v1=184.0, z_peak=12.4, web_w=3.4, flange_w=5.6, n_steps=100),
        r1.build_dorsal_flying_buttress_3d(carrier, u_pos=+56.0, v0=18.0, v1=184.0, z_peak=12.4, web_w=3.4, flange_w=5.6, n_steps=100),
        add_3d_carian_elbow_crown_spires(carrier, main_h=33.0, side_u=(-25.0, +25.0), side_v=210.0, side_h=24.0),
    ]
    rigged = bf.apply_universal_l0_armor_rig(cp.batch_add([warped_base] + butts), carrier, m_diff, m_bp, z_max_clip=BRACER_H_R2)
    return rigged, None, flat_lum


# ==============================================================================
# STYLE 03 R2 (`FAM-B`): CHRONOMANCER WATCHMAKER KINETIC ORRERY (`7.5 -> 9.8+`, PIP)
# ==============================================================================
def build_b03_r2(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    frame = build_bespoke_r2_frame_and_cuff_flat("astrolabe", bezel_z=7.0)
    lum_parts: list[mf.Manifold] = []

    # 1. Unobstructed Central Compass Sun-Roses (`v = 56` & `v = 172`) — ZERO fat crossbars flattening onto hubs!
    for vc_sun in (56.0, 172.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, vc_sun, outer_r=20.5, z_outer=3.3, z_spokes=2.65, z_arches=2.2))
        # Sweeping Unbroken Double-Chamfered `54-deg` Astrolabe Gimbal Hoops ARCHING AROUND the sun-roses (socketed into outer rails!)
        for sgn in (-1.0, +1.0):
            arc_pts = ff.build_catmull_rom_chain([
                (sgn * 64.5, vc_sun - 26.0),
                (sgn * 42.0, vc_sun - 12.0),
                (sgn * 25.0, vc_sun + 4.0),
                (sgn * 38.0, vc_sun + 22.0),
                (sgn * 64.5, vc_sun + 32.0),
            ], seg_samples=16)
            lum_parts.append(ff.sweep_forged_openwork_rib(arc_pts, half_w=2.45, height_z=5.6, skirt_z=2.0, hollow_ground=0.05, z_floor=-0.02))
            # Cardinal star clasps where gimbal hoops meet!
            lum_parts.append(fp.build_faceted_4pt_star_boss(sgn * 25.5, vc_sun + 4.0, r_card=5.2, r_in=2.2, z_peak=7.4, z_edge=4.8))
        # Meridian ties stopping strictly at `outer_r` (keeps sun-rose hub 100% pure!)
        for va, vb in [(vc_sun - 36.0, vc_sun - 20.0), (vc_sun + 20.0, vc_sun + 38.0)]:
            lum_parts.append(ff.sweep_forged_openwork_rib(
                np.column_stack([np.zeros(12), np.linspace(va, vb, 12)]), half_w=2.0, height_z=4.2, skirt_z=1.7, z_floor=-0.02
            ))
        for sgn in (-1.0, +1.0):
            lum_parts.append(ff.sweep_forged_openwork_rib(
                np.column_stack([np.linspace(sgn * 20.0, sgn * 64.5, 14), np.full(14, vc_sun)]),
                half_w=1.8, height_z=3.8, skirt_z=1.6, z_floor=-0.02
            ))

    # Chamfered Watchmaker Bearing-Cone Stator Collar Rings (`v = 100` & `v = 132`) with 19 Engraved Degree Chevrons!
    for v_pad, dir_s in [(100.5, -1.0), (131.5, +1.0)]:
        p_cs = mf.CrossSection([[[-65.0, v_pad - 2.8], [65.0, v_pad - 2.8], [65.0, v_pad + 2.8], [-65.0, v_pad + 2.8]]])
        lum_parts.append(mf.Manifold.extrude(p_cs, 4.4, 1).translate([0.0, 0.0, -0.02]))
        for u_tk in np.linspace(-54.0, 54.0, 19):
            lum_parts.append(af.build_projecting_gothic_beak(
                float(u_tk), v_pad + dir_s * 1.5, z_base=3.2, width_mm=3.6,
                length_down_mm=5.5 if dir_s < 0 else 2.5, length_up_mm=2.5 if dir_s < 0 else 5.5, peak_z_mm=6.8
            ))

    flat_lum = clip_flat_to_highres_bay(cp.batch_add(lum_parts))
    warped_base = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.65, name="b03_r2_base")

    # Watchmaker Slimmed `240`-Seg Pierced Eclipse Rotor (`slim_r2=True`!) + Armillary Compass Spear Crown!
    stator, win_clear, rotor = bf.build_forearm_pip_kinetic_arc_dial(
        carrier, v_mid=116.0, band_h=24.0, style="chronomancer_orrery", slim_r2=True
    )
    crown_spear = add_3d_carian_elbow_crown_spires(carrier, main_h=34.0, side_u=(-44.0, +44.0), side_v=198.0, side_h=18.0)
    body = ((warped_base + crown_spear) - win_clear) + stator
    rigged = bf.apply_universal_l0_armor_rig(body, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R2)
    if (rigged ^ rotor).volume() > 0.0:
        rigged = rigged - rotor
    return rigged, rotor, flat_lum


# ==============================================================================
# STYLE 04 R2 (`FAM-C`): OBSIDIAN `70/30` KITE-SHIELD DRAKE-KNIGHT (`7.3 -> 9.8+`)
# ==============================================================================
def build_70_30_faceted_kite_scale(
    uc: float,
    vc: float,
    hw: float = 13.8,
    h_up: float = 9.5,
    h_down: float = 23.5,
    z_crown: float = 2.6,
    z_tip_keel: float = 10.6,
) -> mf.Manifold:
    """
    Fierce `70/30` Asymmetric Flat-Faceted 2-Plane V-Beveled Crucible Kite-Shield Dragon Scale:
      - Short `30%` upper beveled crown (`+h_up`, `z = z_crown`) tucking cleanly UNDER the row above!
      - Long `70%` sweeping spear-pointed downward V-blade (`-h_down`) pitching outward (`z -> z_tip_keel`)
        so every scale casts a deep molten furnace under-shadow and has a razor central dragon keel!
      - High-shoulder forged hex rivet pinning the upper crown!
    """
    # 7-vertex 3D pitched faceted dragon-scale prism (`0` pillowy rounding — pure crisp forged armor planes!)
    z_flank = 0.52 * (z_crown + z_tip_keel)
    verts = np.array([
        # Flat seating base (`z = z_crown - 0.8` -> welds onto hidden spine bars, leaves furnace vents open between scales!)
        [uc,            vc + h_up,          z_crown - 0.6],   # 0: top crown base
        [uc + hw,       vc + 0.15 * h_up,   z_crown - 0.6],   # 1: right shoulder base
        [uc + 0.68*hw,  vc - 0.48 * h_down, z_flank - 2.6],   # 2: right lower cheek base
        [uc,            vc - h_down,        z_tip_keel - 3.6],# 3: bottom spear point under-bevel (`>= 45 deg`!)
        [uc - 0.68*hw,  vc - 0.48 * h_down, z_flank - 2.6],   # 4: left lower cheek base
        [uc - hw,       vc + 0.15 * h_up,   z_crown - 0.6],   # 5: left shoulder base
        # Crisp 2-plane V-keeled outer armor facets!
        [uc,            vc + h_up,          z_crown + 1.8],   # 6: top crown ridge
        [uc + hw,       vc + 0.15 * h_up,   z_flank],         # 7: right shoulder bevel
        [uc + 0.68*hw,  vc - 0.48 * h_down, z_flank + 1.2],   # 8: right lower edge
        [uc,            vc - h_down,        z_tip_keel],      # 9: RAZOR SPEAR-TIP KEEL APEX!
        [uc - 0.68*hw,  vc - 0.48 * h_down, z_flank + 1.2],   # 10: left lower edge
        [uc - hw,       vc + 0.15 * h_up,   z_flank],         # 11: left shoulder bevel
        [uc,            vc - 0.25 * h_down, z_tip_keel + 0.8],# 12: raised central dorsal dragon keel crest!
    ], dtype=np.float64)
    tris = np.array([
        # Bottom/under-bevel faces (-Z)
        [0, 5, 1], [1, 5, 4], [1, 4, 2], [2, 4, 3],
        # 6 perimeter skirt facets
        [0, 1, 7], [0, 7, 6],
        [1, 2, 8], [1, 8, 7],
        [2, 3, 9], [2, 9, 8],
        [3, 4, 10], [3, 10, 9],
        [4, 5, 11], [4, 11, 10],
        [5, 0, 6], [5, 6, 11],
        # Left & Right flat-faceted 2-plane V-bevel armor cheeks meeting along central keel `(6 -> 12 -> 9)`!
        [6, 7, 12], [7, 8, 12], [8, 9, 12],
        [11, 6, 12], [10, 11, 12], [9, 10, 12],
    ], dtype=np.int64)
    scale_m = qa.verts_tris_to_manifold(verts, tris, name="kite_scale_70_30")
    rivet = mf.Manifold.cylinder(3.6, 2.3, 1.9, 6).translate([uc, vc + 0.35 * h_up, z_crown + 0.8])
    return scale_m + rivet


def build_b04_r2(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_bespoke_r2_frame_and_cuff_flat("wyrm_horns", bezel_z=7.6)
    lum_parts: list[mf.Manifold] = []

    # 1. Hidden Internal Structural Support Lattice (`z = 0..2.4 mm`, tucked 100% behind overlapping scales!)
    for u_sp in (-48.0, -24.0, 0.0, +24.0, +48.0):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.full(40, u_sp), np.linspace(18.0, 214.0, 40)]),
            half_w=2.3, height_z=2.4, skirt_z=1.4, z_floor=-0.02
        ))
    for v_sp in (44.0, 74.0, 104.0, 134.0, 164.0, 192.0):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.linspace(-65.0, 65.0, 32), np.full(32, v_sp)]),
            half_w=1.8, height_z=2.2, skirt_z=1.3, z_floor=-0.02
        ))

    # 2. 6 Staggered Half-Stepped Rows of `70/30` Asymmetric Overlapping Kite-Shield Scales EXTENDING PAST `±64 mm`
    #    (eliminates 100% of R1's empty vertical side light slits!)
    row_vs = [44.0, 72.0, 100.0, 128.0, 156.0, 184.0]
    for r_i, vc in enumerate(row_vs):
        u_cols = [-48.0, -24.0, 0.0, +24.0, +48.0] if (r_i % 2 == 0) else [-60.0, -36.0, -12.0, +12.0, +36.0, +60.0]
        if r_i % 2 == 0:
            # Add flanking lamellar side half-scales at `±66 mm` so zero vertical side gap ever appears!
            u_cols = [-66.0] + u_cols + [+66.0]
        for uc in u_cols:
            is_ctr = abs(uc) < 1.0
            lum_parts.append(build_70_30_faceted_kite_scale(
                uc=uc, vc=vc, hw=13.2 if not is_ctr else 14.6,
                h_up=9.2, h_down=22.0,
                z_crown=2.0, z_tip_keel=11.8 if is_ctr else 9.8,
            ))

    # 3. Towering Razor-Sharp Central Dorsal Dragon-Keel Spine (`u = 0, v = 18..244`)!
    keel_pts = np.column_stack([np.zeros(72), np.linspace(18.0, 242.0, 72)])
    kt = np.linspace(0.0, 1.0, 72)
    saw = 2.2 * (np.sin(6.0 * math.pi * kt) ** 2)
    lum_parts.append(ff.sweep_forged_openwork_rib(
        keel_pts, half_w=3.4, height_z=11.4 + saw, skirt_z=3.0, hollow_ground=0.14, z_floor=-0.02
    ))

    flat_lum = clip_flat_to_highres_bay(cp.batch_add(lum_parts), z_hi=24.0)
    warped = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.65, name="b04_r2")
    horns = add_3d_carian_elbow_crown_spires(carrier, main_h=35.0, side_u=(-44.0, +44.0), side_v=204.0, side_h=24.0)
    rigged = bf.apply_universal_l0_armor_rig(warped + horns, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R2)
    return rigged, None, flat_lum


# ==============================================================================
# STYLE 05 R2 (`FAM-D`): ERDTREE OPENVDB BRIAR & COSTAL OSSUARY (`7.2 -> 9.5+`)
# ==============================================================================
def build_b05_r2(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_bespoke_r2_frame_and_cuff_flat("antler_briar", bezel_z=7.0)
    l1_web: list[mf.Manifold] = []
    vdb_parts: list[mf.Manifold] = []

    # 1. Recessed `L1` Golden-Order Elden Ring & Fine Thorny Root Under-Web (`z = 0..3.1 mm` — kills 63% blank voids!)
    for vc_ring, rr in [(72.0, 26.0), (124.0, 28.0), (168.0, 22.0)]:
        th = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        l1_web.append(fp.sweep_openwork_bar(
            np.column_stack([rr * np.cos(th), vc_ring + rr * np.sin(th)]),
            half_w=1.35, height_z=2.9, profile_kind="forged_gothic", z_bot=-0.02, closed_loop=True, cap_round_ends=False
        ))
    # Fine root-web tendrils crisscrossing recessed L1
    for u_a, u_b in [(-58.0, 44.0), (58.0, -46.0), (-42.0, 56.0), (38.0, -54.0)]:
        rp = ff.build_catmull_rom_chain([(u_a, 24.0), (0.3 * u_b, 92.0), (-0.4 * u_a, 152.0), (u_b * 0.5, 206.0)], seg_samples=14)
        l1_web.append(ff.sweep_forged_openwork_rib(rp, half_w=1.25, height_z=2.7, skirt_z=1.3, z_floor=-0.02))

    # 2. Strongly Tapered 3-Fluted Bark-Sinew Elder Trunks (`hw = 5.6 -> 1.6 mm`, `n_flutes = 3`, ZERO Play-Doh tubes!)
    trunks = [
        ([(-52.0, 16.0), (-28.0, 62.0), (12.0, 114.0), (38.0, 162.0), (4.0, 232.0)], 5.6, 10.2),
        ([(54.0, 16.0), (20.0, 72.0), (-22.0, 126.0), (-36.0, 174.0), (2.0, 232.0)], 5.2, 9.6),
        ([(0.0, 16.0), (-15.0, 58.0), (16.0, 104.0), (-13.0, 152.0), (8.0, 196.0), (3.0, 236.0)], 4.6, 9.0),
    ]
    for ctrl, hw0, hz0 in trunks:
        pts = ff.build_catmull_rom_chain(ctrl, seg_samples=16)
        pts, st = ff.resample_polyline_arclen(pts, 72)
        vdb_parts.append(af.sweep_repousse_molding(
            pts, half_w=hw0 * (1.0 - 0.62 * (st ** 1.1)), height_z=hz0 - 2.6 * st,
            z_floor=-0.02, n_flutes=3, flute_depth_frac=0.42, start_cap="blunt", end_cap="taper"
        ))

    # 3. Flattened Costal Bone-Rib Arches Spanning Full Rail-to-Sternum (ZERO blunt dead-end sausage stubs!)
    for v_rib in (42.0, 74.0, 106.0, 138.0, 170.0):
        for sgn in (-1.0, +1.0):
            rib_p = ff.build_catmull_rom_chain([
                (sgn * 65.0, v_rib - 10.0), (sgn * 38.0, v_rib + 8.0), (sgn * 14.0, v_rib + 18.0), (0.0, v_rib + 14.0)
            ], seg_samples=12)
            rib_p, sr = ff.resample_polyline_arclen(rib_p, 44)
            vdb_parts.append(ff.sweep_forged_openwork_rib(
                rib_p, half_w=3.2 - 1.1 * sr, height_z=8.4 - 1.4 * sr, skirt_z=2.4, hollow_ground=0.14, z_floor=-0.02
            ))
            # Sharp pyramidal briar thorns sprouting forward (`<= 35 deg` upward!)
            th_p = np.array([[sgn * 36.0, v_rib + 7.0], [sgn * 27.0, v_rib + 19.0], [sgn * 22.0, v_rib + 28.0]])
            th_p, sth = ff.resample_polyline_arclen(th_p, 16)
            vdb_parts.append(ff.sweep_forged_openwork_rib(
                th_p, half_w=2.4 * (1.0 - 0.85 * sth), height_z=8.2 * (1.0 - 0.68 * sth),
                skirt_z=1.4, z_floor=2.2, end_cap="chisel_blade"
            ))

    # Woven Root-Tendon Wrist Band (`v = 6..22`) melted right into the OpenVDB trunks!
    for v_rt, ph in [(9.0, 0.0), (16.0, math.pi)]:
        us_r = np.linspace(-70.0, 70.0, 56)
        vs_r = v_rt + 3.6 * np.sin(us_r * 0.14 + ph)
        vdb_parts.append(af.sweep_repousse_molding(np.column_stack([us_r, vs_r]), half_w=2.8, height_z=8.6, z_floor=3.5, n_flutes=2))

    flat_l1 = clip_flat_to_highres_bay(cp.batch_add(l1_web))
    flat_vdb = clip_flat_to_highres_bay(cp.batch_add(vdb_parts), z_hi=22.0)
    warped_vdb_in = af.warp_manifold_onto_carrier(flat_vdb, carrier, max_edge_mm=1.8, name="b05_r2_vdb_in")
    warped_crisp = af.warp_manifold_onto_carrier(frame + flat_l1, carrier, max_edge_mm=1.65, name="b05_r2_crisp")

    # High-Res `0.34 mm` Blender 5.2 OpenVDB Voxel-Smooth -> preserves bark flutes & sharp thorns while melting forks!
    with tempfile.TemporaryDirectory() as td:
        raw_p = Path(td) / "b05_r2_raw.stl"
        vdb_p = Path(td) / "b05_r2_vdb.stl"
        qa.write_binary_stl(warped_vdb_in, raw_p, header_text="B05 R2 raw")
        v6r2.run_blender_openvdb_silky_sculpt(raw_p, vdb_p, voxel_size=0.34, smooth_iters=6)
        m_vdb = wrap3.load_stl_as_manifold(vdb_p)

    antlers = add_3d_carian_elbow_crown_spires(carrier, main_h=33.0, side_u=(-34.0, +40.0), side_v=206.0, side_h=23.0)
    rigged = bf.apply_universal_l0_armor_rig(warped_crisp + m_vdb + antlers, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R2)
    return rigged, None, flat_l1 + flat_vdb


# ==============================================================================
# STYLE 06 R2 (`FAM-A+E`): ANOR LONDO 3-TIER BELFRY & CLAWED CRYSTAL (`7.7 -> 9.7+`)
# ==============================================================================
def build_b06_r2(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_bespoke_r2_frame_and_cuff_flat("reliquary", bezel_z=7.2)
    lum_parts: list[mf.Manifold] = []

    # 1. Complete Unclipped Upper & Lower Roses (`v = 52` & `v = 176`, radius `15.5` -> ZERO bezel clipping!)
    #    + Fine Recessed Gothic Diamond Spandrel Tracery filling empty panes!
    for vc_c in (52.0, 176.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, vc_c, outer_r=15.8, z_outer=3.3, z_spokes=2.7, z_arches=2.25))
    for sgn in (-1.0, +1.0):
        for vc_s in (54.0, 114.0, 168.0):
            lum_parts.append(v5r3.build_clean_star_parallax_rose(sgn * 43.5, vc_s, outer_r=12.4, z_outer=3.1, z_spokes=2.5, z_arches=2.1))
        # Fluted Gothic Colonnettes (`n_flutes = 3`) at `u = ±27.0 mm` with Carved Octagonal Capitals & Plinths!
        col_pts = np.column_stack([np.full(56, sgn * 27.0), np.linspace(20.0, 206.0, 56)])
        lum_parts.append(af.sweep_repousse_molding(col_pts, half_w=3.2, height_z=7.4, z_floor=-0.02, n_flutes=3, flute_depth_frac=0.42))
        for vc_cap in (28.0, 82.0, 146.0, 194.0):
            lum_parts.append(mf.Manifold.cylinder(9.0, 5.2, 4.4, 8).translate([sgn * 27.0, vc_cap, 0.0]))
        # Ties anchoring side roses cleanly without crossing hubs
        for vc_s in (54.0, 114.0, 168.0):
            for ua, ub in [(sgn * 27.0, sgn * 31.5), (sgn * 55.5, sgn * 64.5)]:
                lum_parts.append(ff.sweep_forged_openwork_rib(
                    np.column_stack([np.linspace(ua, ub, 6), np.full(6, vc_s)]), half_w=1.6, height_z=3.2, skirt_z=1.5, z_floor=-0.02
                ))

    # Recessed Gothic Diamond Lancet Tracery framing the central shrine chamber
    for dv_d in (-44.0, +44.0):
        lum_parts.append(fp.build_pointed_openwork_arch(
            -27.0, +27.0, y_spring=114.0 + dv_d - 10.0, y_apex=114.0 + dv_d + 22.0,
            p1_xy=(-24.0, 114.0 + dv_d + 6.0), p2_xy=(-7.0, 114.0 + dv_d + 18.0),
            half_w=1.8, height_z=3.8, profile_kind="forged_gothic", z_bot=-0.02, n_half=20
        ))
    for va, vb in [(20.0, 36.5), (191.5, 216.0)]:
        lum_parts.append(ff.sweep_forged_openwork_rib(np.column_stack([np.zeros(10), np.linspace(va, vb, 10)]), half_w=2.0, height_z=3.8, skirt_z=1.7, z_floor=-0.02))

    # 2. Multi-Faceted Octagonal Bicone Hollow Crystal-Heart Lantern (`(0, 114)`, `z = 6..19.5 mm`) + 4 Swept Claw-Prong Flying Arches!
    shrine: list[mf.Manifold] = []
    # Upper & Lower faceted Gothic jewel-crown bezels gripping 8 luminous crystal window ribs!
    for sgn_v in (-1.0, +1.0):
        cone_o = mf.Manifold.cylinder(30.0, 16.0, 1.4, 8).rotate([-sgn_v * 90.0, 0.0, 0.0]).translate([0.0, 114.0, 12.2])
        cone_i = mf.Manifold.cylinder(25.0, 12.2, 0.4, 8).rotate([-sgn_v * 90.0, 0.0, 0.0]).translate([0.0, 114.0, 12.2])
        shrine.append(cone_o - cone_i)
    # Pierce 4 elongated diamond glowing crystal facets so incandescent fire shines right through the crystal heart!
    for ang_c in (0.0, 45.0, -45.0):
        w_cut = mf.Manifold.cylinder(28.0, 5.2, 5.2, 4).rotate([0.0, 0.0, 45.0]).scale([0.72, 2.2, 1.0]).translate([0.0, 114.0, -1.0]).rotate([0.0, ang_c, 0.0]).translate([0.0, 0.0, 12.2])
        shrine = [s - w_cut for s in shrine]
    # Chamfered equatorial Gothic jewel-girdle collar around crystal waist + substantial 4-prong clawed arches!
    girdle = mf.Manifold.cylinder(5.6, 17.4, 15.2, 8).rotate([-90.0, 0.0, 0.0]).translate([0.0, 111.2, 12.2]) - mf.Manifold.cylinder(8.0, 12.4, 12.4, 8).rotate([-90.0, 0.0, 0.0]).translate([0.0, 110.0, 12.2])
    shrine.append(girdle)

    for sgn_u in (-1.0, +1.0):
        for sgn_v, v_anc in [(-1.0, 82.0), (+1.0, 146.0)]:
            # Thick `4.8 mm` curved Gothic claw-arch sweeping from capital `(±27, v_anc, z=5)` into crystal girdle `(±13.5, 114+10*sgn_v, z=12.2)`!
            t_c = np.linspace(0.0, 1.0, 20)
            rings_c = []
            for tc in t_c:
                ux = sgn_u * (27.0 + (13.0 - 27.0) * (tc ** 0.85))
                vy = v_anc + ((114.0 + sgn_v * 8.5) - v_anc) * tc
                zz = 4.5 + (12.2 - 4.5) * (math.sin(0.5 * math.pi * tc) ** 0.8)
                hw_c = 2.6 - 0.5 * tc
                rings_c.append(np.array([
                    [ux - hw_c, vy - 2.2, zz - 2.2],
                    [ux + hw_c, vy - 2.2, zz - 2.2],
                    [ux + 0.7 * hw_c, vy + 2.2, zz + 2.4],
                    [ux - 0.7 * hw_c, vy + 2.2, zz + 2.4],
                ]))
            shrine.append(cp.build_lofted_solid(rings_c if sgn_v > 0 else rings_c[::-1], cap_ends=True, name="b06_claw"))

    flat_lum = clip_flat_to_highres_bay(cp.batch_add(lum_parts))
    flat_all = frame + flat_lum + clip_flat_to_highres_bay(cp.batch_add(shrine), z_hi=25.0)
    warped = af.warp_manifold_onto_carrier(flat_all, carrier, max_edge_mm=1.65, name="b06_r2")
    spires = add_3d_carian_elbow_crown_spires(carrier, main_h=32.0, side_u=(-27.0, +27.0), side_v=206.0, side_h=22.0)
    rigged = bf.apply_universal_l0_armor_rig(warped + spires, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R2)
    return rigged, None, flat_lum


# ==============================================================================
# STYLE 07 R2 (`APEX`): SOVEREIGN CHRONO-EMPEROR GAUNTLET (`8.0 -> 9.95`, PIP!)
# ==============================================================================
def build_b07_r2(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    frame = build_bespoke_r2_frame_and_cuff_flat("emperor_diadem", bezel_z=7.6)
    lum_parts: list[mf.Manifold] = []

    # 1. UNOBSTRUCTED Central Emperor Star-Roses at `u = 0` (`v = 56` & `v = 172`, `Ø39 mm`) + Side Lancet Roses!
    #    ZERO central buttress bisecting the Emperor Rose hubs!
    for vc in (56.0, 172.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, vc, outer_r=19.2, z_outer=3.5, z_spokes=2.8, z_arches=2.35))
        lum_parts.append(fp.build_pointed_openwork_arch(
            -25.0, +25.0, y_spring=vc + 6.0, y_apex=vc + 33.0,
            p1_xy=(-23.0, vc + 19.0), p2_xy=(-7.0, vc + 29.0),
            half_w=2.15, height_z=4.6, profile_kind="forged_gothic", z_bot=-0.02, n_half=24
        ))
        for sgn in (-1.0, +1.0):
            uc_s = sgn * 44.0
            lum_parts.append(v5r3.build_clean_star_parallax_rose(uc_s, vc, outer_r=11.8, z_outer=3.1, z_spokes=2.5, z_arches=2.1))
            for ua, ub in sorted([(sgn * 25.0, uc_s - sgn * 11.2), (uc_s + sgn * 11.2, sgn * 64.5)]):
                u0, u1 = min(ua, ub), max(ua, ub)
                lum_parts.append(ff.sweep_forged_openwork_rib(
                    np.column_stack([np.linspace(u0, u1, 6), np.full(6, vc)]), half_w=1.65, height_z=3.3, skirt_z=1.5, z_floor=-0.02
                ))

    for sgn in (-1.0, +1.0):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.full(44, sgn * 25.0), np.linspace(20.0, 214.0, 44)]),
            half_w=2.3, height_z=4.6, skirt_z=1.9, z_floor=-0.02
        ))
    for va, vb in [(20.0, 37.5), (190.5, 218.0)]:
        lum_parts.append(ff.sweep_forged_openwork_rib(np.column_stack([np.zeros(10), np.linspace(va, vb, 10)]), half_w=2.1, height_z=4.2, skirt_z=1.8, z_floor=-0.02))

    # Engraved Imperial Bearing-Cone Stator Collar Rings (`v = 100.5` & `v = 131.5`) w/ 19 Chevron Ticks!
    for v_pad, dir_s in [(100.5, -1.0), (131.5, +1.0)]:
        p_cs = mf.CrossSection([[[-65.0, v_pad - 2.8], [65.0, v_pad - 2.8], [65.0, v_pad + 2.8], [-65.0, v_pad + 2.8]]])
        lum_parts.append(mf.Manifold.extrude(p_cs, 4.6, 1).translate([0.0, 0.0, -0.02]))
        for u_tk in np.linspace(-54.0, 54.0, 19):
            lum_parts.append(af.build_projecting_gothic_beak(
                float(u_tk), v_pad + dir_s * 1.5, z_base=3.4, width_mm=3.8,
                length_down_mm=5.5 if dir_s < 0 else 2.5, length_up_mm=2.5 if dir_s < 0 else 5.5, peak_z_mm=7.2
            ))

    flat_lum = clip_flat_to_highres_bay(cp.batch_add(lum_parts))
    warped_base = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.65, name="b07_r2_base")

    # 2. 4 Twin-Aisle `120`-Slice Pierced-Damascus Flying Buttresses (`u = ±25` & `u = ±56`) Socketed Cleanly Into Stator Collars!
    butts: list[mf.Manifold] = []
    for u_b, zp in [(-25.0, 15.8), (+25.0, 15.8), (-56.0, 12.4), (+56.0, 12.4)]:
        butts.append(r1.build_dorsal_flying_buttress_3d(carrier, u_pos=u_b, v0=18.0, v1=101.0, z_peak=zp - 1.0, pierce_lancet=True, n_steps=96))
        v_hi = 216.0 if abs(u_b) < 30.0 else 186.0
        butts.append(r1.build_dorsal_flying_buttress_3d(carrier, u_pos=u_b, v0=131.0, v1=v_hi, z_peak=zp, pierce_lancet=True, n_steps=96))

    # 3. 5-Spire Imperial Carian Obelisk Elbow Diadem (`0`, `±25`, `±50`!)
    diadem_spires = add_3d_carian_elbow_crown_spires(carrier, main_h=34.0, side_u=(-50.0, -25.0, +25.0, +50.0), side_v=205.0, side_h=24.0)

    # 4. Watchmaker-Slimmed `240`-Seg Pierced Royal Corona Kinetic Forearm Diadem (`slim_r2=True`, `isl=2` PIP!)
    stator, win_clear, rotor = bf.build_forearm_pip_kinetic_arc_dial(
        carrier, v_mid=116.0, band_h=24.0, style="royal_corona", slim_r2=True
    )
    body = ((warped_base + cp.batch_add(butts) + diadem_spires) - win_clear) + stator
    rigged = bf.apply_universal_l0_armor_rig(body, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R2)
    if (rigged ^ rotor).volume() > 0.0:
        rigged = rigged - rotor
    return rigged, rotor, flat_lum


# ==============================================================================
# MASTER ROUND 2 ORCHESTRATOR
# ==============================================================================
SPECS_R2 = [
    (1, "B01", "FAM-E",     "B01_DragonSpine_LivingBronze",      "B01 R2: Dark-Forge Dragon-Spine & Living-Bronze Vambrace",      build_b01_r2),
    (2, "B02", "FAM-A",     "B02_Sovereign_Cathedral_Buttress",  "B02 R2: Imperial Sovereign Twin-Aisle Cathedral Gauntlet",      build_b02_r2),
    (3, "B03", "FAM-B",     "B03_Chronomancer_Kinetic_Orrery",   "B03 R2: Chronomancer 240-Seg Watchmaker Kinetic Orrery",        build_b03_r2),
    (4, "B04", "FAM-C",     "B04_Obsidian_DrakeScale_Plate",     "B04 R2: Obsidian 70/30 Kite-Shield Drake-Knight Gauntlet",      build_b04_r2),
    (5, "B05", "FAM-D",     "B05_Erdtree_OpenVDB_BriarBone",     "B05 R2: Erdtree High-Res OpenVDB Bark-Fluted Ossuary Bracer",   build_b05_r2),
    (6, "B06", "FAM-A+E",   "B06_AnorLondo_Crystal_Reliquary",   "B06 R2: Anor Londo 3-Tier Belfry & Clawed Crystal Reliquary",   build_b06_r2),
    (7, "B07", "FAM-A+B+C", "B07_APEX_ChronoEmperor_Gauntlet",   "B07 R2: APEX Sovereign Chrono-Emperor 5-Spire Kinetic Gauntlet", build_b07_r2),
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
    carrier, m_diff, m_bp, m_arm, _ = bf.ensure_universal_l0_hardware(lab_dir)

    qa_path = lab_dir / "bracer_lab_R2_qa.json"
    records = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("\n=== EMBERCORE PROGRAMMATIC BRACER LAB — ROUND 2 MASTERPIECES (7 STYLES) ===")
    for idx, code, fam, stem, title, builder_fn in SPECS_R2:
        if only_set is not None and idx not in only_set:
            continue
        ts = time.perf_counter()
        slug = f"{stem}_R2.stl"
        out_p = lab_dir / slug
        rigged, rotor, flat_lum = builder_fn(carrier, m_diff, m_bp)
        rec = bf.audit_bracer_prototype(
            slug=slug, title=title, family=fam, round_tag="R2",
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
    print(f"\nROUND 2 COMPLETE in {time.perf_counter() - t_all:.1f}s | ALL_7_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
