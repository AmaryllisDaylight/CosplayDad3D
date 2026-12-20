#!/usr/bin/env python3
"""
EmberCore V2 Flowing V-Sheet & Deep V-Section Bracer Lab — ROUND 3 GRAND FINALE (`V2_01_R3` .. `V2_07_R3`)
==========================================================================================================
Preserves ALL `_R1` and `_R2` STLs & renders 100% untouched and resolves every single center-canyon,
spine-slit, and per-model macro critique from our calibrated Round 2 Dual-Audit:
  - `V2_01_R3`: Direct spine-springing primary `S`-scroll weave (`u = 2 -> 42`, ZERO bald spine slits!),
    non-cloned graduated central lyre-blossom cascade, & wrist-grounded basal leaf curls (`1:1` parity
    with `media_1797566961541_4dbce609.jpg`!).
  - `V2_02_R3`: Full-gorget symmetrical `MW_01` twin-spiral & C-scroll frieze (`0` bare `Y/K` sticks!),
    broader beveled `MW_01` V-armor skirts, & signature recessed `L1` fine diagonal diamond filigree mesh!
  - `V2_03_R3`: Razor-beveled shingled Elven leaf-vein V-ribs + spine-branching Elven `S`-tendril arches
    bridging the entire `u = -28..+28` central canyon across all 3 bays!
  - `V2_04_R3`: Continuous Pointed Gothic Vesica-Piscis Mandorla seating the Cathedral Rose cleanly into
    the `v=108` V-keystone (`0` blunt floating stubs!) + curved S-ogee Flamboyant Mouchette Flame-Tracery!
  - `V2_05_R3` (`9.1 -> 9.5+` polish): Recessed `L1` spine-bridging fire-volutes & pierced dragon-scale
    diamond lattice behind the 3 center voids + wrist-grounded corner curls!
  - `V2_06_R3`: Full-field 5-trunk asymmetric helical acanthus vine & broad `S`-scroll tapestry (`~25%`
    even cutouts, ZERO upper empty egg hole!) beneath a leaf-crested `+5.2 mm` diagonal armor sash!
  - `V2_07_R3`: Distinct Imperial Counter-Lyre & 5-Frond Palmette V-Coronet Frieze (unique from `V2_01`!),
    zero spine slits, zero flank clutter, recessed diamond cabochons, & wrist-grounded baroque weave!
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import manifold3d as mf
import numpy as np
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_embercore_v2_bracer_lab_r2 as r2
import build_flat_filigree_panel_study as ff
import cap_primitives_lib as cp
import embercore_armor_forge as af
from embercore_v3_engine import BLENDER_EXE, tm_to_manifold
import embercore_v2_vsheet_forge as vf
import filigree_primitives_lib as fp
import path_config


# ==============================================================================
# SHARED R3 COMPOSITIONAL BUILDING BLOCKS (SPINE-OUTWARD & WRIST-GROUNDED!)
# ==============================================================================
def build_recessed_mw01_diamond_filigree_lattice_right(
    u_max: float = 64.0,
    v_min: float = 13.5,
    v_max: float = 182.0,
    pitch_u: float = 9.5,
    slope_dv_du: float = 1.25,
    rib_hw: float = 0.88,
    z_top: float = 3.55,
    z_bot: float = -0.05,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """
    `MW_01`'s signature recessed jewel-faceted fine diagonal diamond filigree mesh (`z = 0..3.55 mm`),
    tucked cleanly behind proud `+9..12.5 mm` shingled V-armor plates!
    """
    ms: list[mf.Manifold] = []
    css: list[mf.CrossSection] = []
    for sgn_sl in (+1.0, -1.0):
        for v0 in np.arange(v_min - 85.0, v_max + 85.0, pitch_u * slope_dv_du):
            u_a, u_b = 0.0, u_max
            va = v0
            vb = v0 + sgn_sl * slope_dv_du * u_max
            # Clip line segment `(u_a, va) -> (u_b, vb)` to `v in [v_min, v_max]`
            ts = [0.0, 1.0]
            if abs(vb - va) > 1e-6:
                for vc in (v_min, v_max):
                    tc = (vc - va) / (vb - va)
                    if 0.0 < tc < 1.0:
                        ts.append(tc)
            ts = sorted(ts)
            for t0, t1 in zip(ts[:-1], ts[1:]):
                tm = 0.5 * (t0 + t1)
                vm = va + (vb - va) * tm
                if v_min - 0.1 <= vm <= v_max + 0.1 and (t1 - t0) > 0.06:
                    p0 = [u_a + (u_b - u_a) * t0, va + (vb - va) * t0]
                    p1 = [u_a + (u_b - u_a) * t1, va + (vb - va) * t1]
                    seg = np.array([p0, 0.5 * (np.array(p0) + np.array(p1)), p1])
                    ms.append(vf.sweep_chased_ribbon(seg, half_w=rib_hw, height_z=z_top, kind="knife_armor_plate", z_bot=z_bot))
                    css.append(vf.ribbon_2d_cross_section(seg, rib_hw * 0.85))
    return ms, css


def build_grounded_lower_cheek_acanthus_right(
    z_peak: float = 5.90,
    z_bot: float = 1.05,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """
    Hand-composed Right Lower Waisted Cheek (`u in [8..63], v in [13.0..134]`) that rests its basal
    curls DIRECTLY onto the `v = 13.6 mm` wrist collar (100% closing the `u = ±45..60` corner holes!)
    and flows smoothly up the waisted hourglass flank!
    """
    ms: list[mf.Manifold] = []
    css: list[mf.CrossSection] = []

    # 1. Twin Wrist-Grounded Basal Volutes resting directly on `v = 13.0 mm` across `u = 10..62`!
    b1_m, b1_c = r2.make_royal_acanthus_scroll(
        (9.5, 13.2), (17.5, 14.5), (21.5, 23.5),
        r_outer=8.4, spin_sgn=+1.0, hw_stem=2.9, hw_belly=3.8, hw_eye=1.55, z_peak=z_peak, z_bot=z_bot, n_lobes=2,
    )
    b2_m, b2_c = r2.make_royal_acanthus_scroll(
        (61.5, 13.2), (56.5, 16.0), (47.5, 24.5),
        r_outer=9.2, spin_sgn=-1.0, hw_stem=3.1, hw_belly=4.0, hw_eye=1.60, z_peak=z_peak, z_bot=z_bot, n_lobes=2,
    )
    # Basal leaf bridge kissing the wrist collar between `u = 24..46` at `v = 14.8`
    b_br_m, b_br_c = r2.make_teardrop_acanthus_lobe((22.0, 14.0), (35.0, 19.5), (49.0, 14.0), max_hw=3.4, z_peak=z_peak - 0.2, z_bot=z_bot, curl_sgn=1.0)
    ms.extend(b1_m + b2_m + [b_br_m])
    css.extend(b1_c + b2_c + [b_br_c])

    # 2. Mid-Waist Interlocking Double-S Acanthus Cascade (`v = 34..92`, hugging both Lower V and hourglass border!)
    w1_m, w1_c = r2.make_royal_acanthus_s_blade(
        (33.5, 44.5), 9.4, +1.0,
        (51.5, 62.5), 8.8, -1.0,
        hw_belly=3.9, z_peak=z_peak, z_bot=z_bot, n_lobes=2,
    )
    w2_m, w2_c = r2.make_royal_acanthus_s_blade(
        (53.0, 84.0), 8.2, +1.0,
        (45.5, 68.0), 7.4, -1.0,
        hw_belly=3.6, z_peak=z_peak - 0.1, z_bot=z_bot, n_lobes=1,
    )
    # Upper-cheek taper scroll tucking into `(57, 108)` below the Lower-V junction (`v = 136`)!
    w3_m, w3_c = r2.make_royal_acanthus_scroll(
        (48.5, 92.0), (58.0, 102.0), (57.0, 112.5),
        r_outer=6.8, spin_sgn=-1.0, hw_stem=2.7, hw_belly=3.5, hw_eye=1.45, z_peak=z_peak - 0.15, z_bot=z_bot, n_lobes=1,
    )
    l_tip_m, l_tip_c = r2.make_teardrop_acanthus_lobe((56.0, 116.0), (61.5, 124.0), (62.5, 132.5), max_hw=3.2, z_peak=z_peak - 0.2, z_bot=z_bot)
    ms.extend(w1_m + w2_m + w3_m + [l_tip_m])
    css.extend(w1_c + w2_c + w3_c + [l_tip_c])
    return ms, css


def build_graduated_central_vshield_acanthus_right(
    v_up_apex: float = 98.0,
    z_peak: float = 6.05,
    z_bot: float = 1.05,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """
    Non-Cloned, Graduated Baroque Lyre-Blossom & V-Wing Cascade filling the entire Central V-Shield
    (`v = 17..168`, `u = 0..60`, kissing tangentially across `u = 0` with ZERO vertical divider bar!):
      1. Compact Basal Calyx Pair (`v = 20..38`)
      2. Wide Sweeping Mid-Heart Lyre `S`-Scroll (`u = 0.5 -> 21 -> 7.5`, `v = 40..78`)
      3. Upper Heart Palmette Blossom (`v = 78..97` nestled right under the Upper V-apex!)
      4. Sweeping Diagonal V-Channel Acanthus `S`-Scrolls (`u = 22..56, v = 78..164`)!
    """
    ms: list[mf.Manifold] = []
    css: list[mf.CrossSection] = []

    # 1. Basal V-tip Calyx Curl (`v = 19..38`, kisses `u = 0` at `v = 25`)
    c1_m, c1_c = r2.make_royal_acanthus_scroll(
        (0.4, 19.5), (5.2, 26.0), (6.8, 33.5),
        r_outer=5.6, spin_sgn=+1.0, hw_stem=2.5, hw_belly=3.2, hw_eye=1.45, z_peak=z_peak, z_bot=z_bot, n_lobes=1,
    )
    # 2. Grand Sweeping Mid-Heart Lyre S-Scroll (`v = 40..78`, distinct wide S-arch kissing both u=0 and Lower V!)
    ly_m, ly_c = r2.make_royal_acanthus_s_blade(
        (20.4, 55.5), 9.2, -1.0,
        (7.5,  73.0), 7.2, +1.0,
        waist_shift=(-4.0, 0.0), hw_belly=3.95, z_peak=z_peak + 0.1, z_bot=z_bot, n_lobes=2,
    )
    # Midline kissing tendril at `(0.3, 36.5) -> (16.8, 52.5)` welding basal calyx cleanly into grand lyre!
    t_mid_m, t_mid_c = r2.make_teardrop_acanthus_lobe((0.3, 36.5), (6.8, 46.5), (16.8, 52.5), max_hw=3.3, z_peak=z_peak, z_bot=z_bot, curl_sgn=-1.0)

    # 3. Upper Heart Blossom Volute (`v = 78..99`, welded cleanly into Upper V-apex at top AND grand lyre below!)
    ub_m, ub_c = r2.make_royal_acanthus_scroll(
        (0.4, v_up_apex + 1.0), (8.0, v_up_apex - 6.0), (11.2, v_up_apex - 11.5),
        r_outer=7.4, spin_sgn=-1.0, hw_stem=2.9, hw_belly=3.6, hw_eye=1.50, z_peak=z_peak + 0.1, z_bot=z_bot, n_lobes=2,
    )

    # 4. Diagonal V-Wing Channel Broad Acanthus S-Cascade (`u = 22..56, v = 80..164`)!
    vw1_m, vw1_c = r2.make_royal_acanthus_s_blade(
        (25.5, 92.0),  8.8, +1.0,
        (36.5, 116.0), 9.0, -1.0,
        hw_belly=3.9, z_peak=z_peak, z_bot=z_bot, n_lobes=2,
    )
    vw2_m, vw2_c = r2.make_royal_acanthus_s_blade(
        (46.0, 136.0), 8.4, +1.0,
        (54.5, 156.0), 7.0, -1.0,
        hw_belly=3.6, z_peak=z_peak - 0.1, z_bot=z_bot, n_lobes=1,
    )

    ms.extend(c1_m + ly_m + [t_mid_m] + ub_m + vw1_m + vw2_m)
    css.extend(c1_c + ly_c + [t_mid_c] + ub_c + vw1_c + vw2_c)
    return ms, css


# ==============================================================================
# STYLE 01 (`V2_01_R3`): ROYAL ACANTHUS TWIN-V SHEET (TRUE 1:1 REF PARITY!)
# ==============================================================================
def build_v2_01_r3(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 255.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.2, wrist_rim_h=13.6, border_z_peak=7.3, style="ogive_leaf", cuff_motif="fluted_astragal",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    mv_up, cv_up = r2.sweep_full_v_chevron(98.0, 64.5, 178.0, hw_apex=4.2, hw_edge=3.3, z_apex=9.2, z_edge=7.6, ogee_bow=6.2)
    mv_lo, cv_lo = r2.sweep_full_v_chevron(15.0, 65.0, 136.0, hw_apex=4.1, hw_edge=3.2, z_apex=8.9, z_edge=7.5, ogee_bow=5.8)
    sp_pts = np.column_stack([np.zeros(44), np.linspace(98.0, 253.5, 44)])
    center_3d.extend([mv_up, mv_lo, vf.sweep_chased_ribbon(sp_pts, half_w=3.0, height_z=9.2, kind="triple_flute_vrib", z_bot=-0.05)])
    center_2d.extend([cv_up, cv_lo, vf.ribbon_2d_cross_section(sp_pts, 2.85)])
    fin_m, fin_cs = r2.build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=9.6, with_side_spurs=False)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    # 1. UPPER RIGHT OGEE CROWN: Spine-Springing Primary S-Scrolls (`u = 2 -> 42`, ZERO bald spine slits!)
    #    Matches exact scroll topology of `media_1797566961541_4dbce609.jpg`!
    u1_m, u1_c = r2.make_royal_acanthus_s_blade(
        (16.5, 162.0), 11.4, +1.0,   # Big lush volute hugging central spine (`u = 16.5 - 11.4 = 5.1 -> kisses spine!`)
        (38.5, 178.0), 10.2, -1.0,   # Counter-volute sweeping out to upper-mid cheek!
        waist_shift=(-3.0, 2.0), hw_belly=4.15, z_peak=6.15, z_bot=1.05, n_lobes=2,
    )
    # Direct tangential takeoff stem from central spine `(1.8, 132) -> (14, 152)` + V-crotch volute `(9.2, 124)`!
    u_vc_m, u_vc_c = r2.make_royal_acanthus_scroll(
        (1.8, 108.0), (6.5, 120.0), (9.6, 131.0),
        r_outer=6.8, spin_sgn=+1.0, hw_stem=2.7, hw_belly=3.5, hw_eye=1.50, z_peak=6.05, z_bot=1.05, n_lobes=2,
    )
    # Upper Spine Volute #2 (`(2.0, 174) -> (16.5, 198, R = 9.8)`) + Cheek curl `(34.0, 200, R = 7.8)`!
    u2_m, u2_c = r2.make_royal_acanthus_s_blade(
        (15.0, 197.0), 9.6, -1.0,
        (33.5, 202.0), 7.8, +1.0,
        hw_belly=3.85, z_peak=6.05, z_bot=1.05, n_lobes=2,
    )
    # Spine takeoff link `(1.8, 175) -> (12, 189)`
    st_lk, st_lc = r2.make_teardrop_acanthus_lobe((1.6, 172.0), (6.5, 184.0), (14.5, 188.0), max_hw=3.2, z_peak=6.0, z_bot=1.05)
    # Ogee Tip Volute #3 (`(1.8, 208) -> (9.8, 223, R = 6.4)`) + Ogee Spear Leaf `(1.5, 228) -> (5.5, 243)`!
    u3_m, u3_c = r2.make_royal_acanthus_scroll(
        (1.6, 208.0), (6.5, 217.0), (9.6, 224.0),
        r_outer=6.3, spin_sgn=+1.0, hw_stem=2.5, hw_belly=3.3, hw_eye=1.40, z_peak=5.95, z_bot=1.05, n_lobes=1,
    )
    og_lf, og_lc = r2.make_teardrop_acanthus_lobe((1.4, 228.0), (6.2, 236.0), (3.2, 245.0), max_hw=2.8, z_peak=5.9, z_bot=1.05)
    # Outer Flank Corner Volute (`(52.5, 182, R = 7.4)`) + Mid-Upper V-Flank Bridge S-Blade (`(25.5, 144) -> (43.5, 164)`)!
    uf_m, uf_c = r2.make_royal_acanthus_scroll(
        (44.0, 168.0), (54.0, 175.0), (52.5, 184.5),
        r_outer=7.4, spin_sgn=+1.0, hw_stem=2.7, hw_belly=3.5, hw_eye=1.45, z_peak=5.95, z_bot=1.05, n_lobes=1,
    )
    ubr_m, ubr_c = r2.make_royal_acanthus_s_blade(
        (25.5, 145.0), 8.5, -1.0,
        (42.5, 163.5), 8.0, +1.0,
        hw_belly=3.85, z_peak=6.05, z_bot=1.05, n_lobes=2,
    )
    right_3d.extend(u1_m + u_vc_m + u2_m + [st_lk] + u3_m + [og_lf] + uf_m + ubr_m)
    right_2d.extend(u1_c + u_vc_c + u2_c + [st_lc] + u3_c + [og_lc] + uf_c + ubr_c)

    # 2. CENTRAL V-SHIELD & LOWER WAISTED CHEEK (Graduated non-cloned lyre + wrist-grounded basal curls!)
    mc, cc = build_graduated_central_vshield_acanthus_right(v_up_apex=98.0, z_peak=6.10, z_bot=1.05)
    ml, cl = build_grounded_lower_cheek_acanthus_right(z_peak=5.95, z_bot=1.05)
    right_3d.extend(mc + ml); right_2d.extend(cc + cl)

    m_sym, all_2d = r2.mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.85, z_top=2.55)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 28.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 02 (`V2_02_R3`): MW_01 REBORN TWIN-SPIRAL GORGET & DIAMOND-MESH V-LAMES!
# ==============================================================================
def build_v2_02_r3(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 255.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.4, wrist_rim_h=14.4, border_z_peak=7.6, style="mw01_coronet", cuff_motif="v_crested",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return vf.v2_leaf_half_u(va, top_v=top_v, style="mw01_coronet")

    # 1. RECESSED `L1` SIGNATURE `MW_01` FINE DIAGONAL DIAMOND FILIGREE MESH (`z = 0..3.55 mm`)
    #    spanning behind all lower & mid V-windows (`v = 13.5..182`) -> crisp jewel-like glowing lattice!
    dm_m, dm_c = build_recessed_mw01_diamond_filigree_lattice_right(
        u_max=64.0, v_min=13.5, v_max=180.0, pitch_u=9.2, slope_dv_du=1.22, rib_hw=0.92, z_top=3.55,
    )
    right_3d.extend(dm_m); right_2d.extend(dm_c)

    # 2. THREE BROAD BEVELED SHINGLED `MW_01` LOWER/MID V-ARMOR SKIRTS (`+5 mm` Z-step armor plates!)
    mw_skirts = [
        (102.0, 182.0, 22.0, 4.0, 12.6, 1.08),
        (56.0,  144.0, 20.0, 3.5, 10.6, 0.94),
        (15.5,  104.0, 18.0, 3.1, 9.4,  0.82),
    ]
    for vab, veb, btv, zf, zp, tsc in mw_skirts:
        # Smooth ogee beveled armor V-plate (non-scalloped classic MW_01 smooth ogee bevel!)
        tr = np.linspace(0.0, 1.0, 48)
        ue_b = float(bu(np.array([veb]))[0]) - 0.8
        base_r = r2.eval_right_ogee_v(tr, vab, ue_b, veb, ogee_bow=6.0)
        v_ta = min(top_v, vab + btv)
        v_te = min(top_v, veb + 0.80 * btv)
        top_r = r2.eval_right_ogee_v(tr, v_ta, float(bu(np.array([v_te]))[0]) - 0.8, v_te, ogee_bow=6.0)
        base_l = base_r[::-1].copy(); base_l[:, 0] *= -1.0
        top_l = top_r[::-1].copy(); top_l[:, 0] *= -1.0
        loop = af.ensure_ccw_2d(np.vstack([base_r, top_r[::-1], top_l[::-1][1:], base_l[1:-1]]))
        cs_p = mf.CrossSection([loop.tolist()])
        for ks in range(4):
            center_3d.append(mf.Manifold.extrude(cs_p - cs_p.offset(-(3.4 + ks * 1.3), mf.JoinType.Round), 1.5, 1).translate([0.0, 0.0, 1.2 + ks * 0.7]))
        center_3d.append(mf.Manifold.extrude(cs_p, 2.4, 1).translate([0.0, 0.0, zf]))
        center_3d.append(af.build_clipper_bezel_border(
            loop, bezel_w=min(11.0, 0.45 * btv), z_floor=zf, z_skirt=zf + 1.8, z_peak=zp,
            ridge_d_out=2.2, ridge_land_w=1.0, channel_z=zp - 1.2, inner_bead_z=zp - 0.4, n_bevel_steps=7,
        ))
        center_2d.append(cs_p - cs_p.offset(-5.0, mf.JoinType.Round))
        # Sculpted 3D Beveled `MW_01` V-Keystone Shield
        r0 = np.array([[0.0, vab - 7.0 * tsc, 1.8], [7.2 * tsc, vab + 4.5, 1.8], [0.0, vab + btv + 2.0, 1.8], [-7.2 * tsc, vab + 4.5, 1.8]])
        r1 = np.array([[0.0, vab - 3.2 * tsc, zp + 2.4 * tsc], [2.4 * tsc, vab + 4.5, zp + 1.8 * tsc], [0.0, vab + 0.88 * btv, zp + 0.8], [-2.4 * tsc, vab + 4.5, zp + 1.8 * tsc]])
        center_3d.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="mw01_lame_keel"))

    # 3. UPPER OVERHANGING `MW_01` V-GORGET COLLAR (`v = 118..255`, `z = 4.0..12.6 mm`)
    #    FILLED EDGE-TO-EDGE WITH SYMMETRICAL SPINE-KISSING `MW_01` TWIN SPIRALS & C-SCROLLS (`0` Y/K sticks!)
    tr = np.linspace(0.0, 1.0, 42)
    bot_r = r2.eval_right_ogee_v(tr, 106.0, float(bu(np.array([182.0]))[0]) - 0.8, 182.0, ogee_bow=6.0)
    bot_l = bot_r[::-1].copy(); bot_l[:, 0] *= -1.0
    vs_sr = np.linspace(182.0, top_v, 44)[1:]
    us_sr = bu(vs_sr); us_sr[-1] = 0.0
    hood_loop = af.ensure_ccw_2d(np.vstack([bot_r, np.column_stack([us_sr, vs_sr]), np.column_stack([-us_sr[::-1][1:], vs_sr[::-1][1:]]), bot_l[1:-1]]))
    cs_hood = mf.CrossSection([hood_loop.tolist()])
    center_3d.append(mf.Manifold.extrude(cs_hood - cs_hood.offset(-3.5, mf.JoinType.Round), 5.2, 1).translate([0.0, 0.0, -0.05]))
    center_3d.append(af.build_clipper_bezel_border(
        hood_loop, bezel_w=6.6, z_floor=3.8, z_skirt=6.4, z_peak=12.6,
        ridge_d_out=2.1, ridge_land_w=1.1, channel_z=8.4, inner_bead_z=11.2, n_bevel_steps=8,
    ))
    center_2d.append(cs_hood - cs_hood.offset(-6.2, mf.JoinType.Round))

    sp_pts = np.column_stack([np.zeros(44), np.linspace(102.0, 254.5, 44)])
    center_3d.append(vf.sweep_chased_ribbon(sp_pts, half_w=3.6, height_z=13.5, kind="knife_armor_plate", z_bot=3.4))
    center_2d.append(vf.ribbon_2d_cross_section(sp_pts, 3.4))
    fin_m, fin_cs = r2.build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=13.0, with_side_spurs=True)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    # Full-density spine-springing `MW_01` Baroque Gorget Frieze (`z = 3.8..11.6 mm`, zero bare sticks!)
    g1_m, g1_c = r2.make_royal_acanthus_s_blade((16.5, 162.0), 12.5, +1.0, (41.0, 182.0), 11.2, -1.0, hw_belly=4.4, z_peak=11.6, z_bot=3.8, n_lobes=2)
    g2_m, g2_c = r2.make_royal_acanthus_scroll((2.0, 118.0), (8.5, 130.0), (12.0, 138.0), r_outer=8.4, spin_sgn=-1.0, hw_belly=3.9, z_peak=11.4, z_bot=3.8, n_lobes=2)
    g3_m, g3_c = r2.make_royal_acanthus_s_blade((14.5, 201.0), 9.6, -1.0, (31.5, 205.0), 7.8, +1.0, hw_belly=3.9, z_peak=11.4, z_bot=3.8, n_lobes=2)
    g4_m, g4_c = r2.make_royal_acanthus_scroll((1.8, 212.0), (7.0, 222.0), (9.5, 228.0), r_outer=6.0, spin_sgn=+1.0, hw_belly=3.4, z_peak=11.2, z_bot=3.8, n_lobes=1)
    right_3d.extend(g1_m + g2_m + g3_m + g4_m)
    right_2d.extend(g1_c + g2_c + g3_c + g4_c)

    m_sym, all_2d = r2.mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    # Use crisp `0.55 mm` micro-fillet so the fine diamond lattice apertures stay razor-crisp!
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=0.55, z_top=2.35)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 29.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 03 (`V2_03_R3`): TRIPLE-CHEVRON ELVEN LEAF-BLADES (BRIDGED CENTER CANYON!)
# ==============================================================================
def build_v2_03_r3(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 255.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.1, wrist_rim_h=13.8, border_z_peak=7.2, style="ogive_leaf", cuff_motif="fluted_astragal",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return np.maximum(3.0, vf.v2_leaf_half_u(va, top_v=top_v, style="ogive_leaf") - 4.0)

    # 1. 3 Sleeker, Razor-Beveled Overlapping Elven Leaf-Vein V-Chevrons (`+3.2 mm` Z-shingle steps!)
    chev_tiers = [(138.0, 206.0, 11.4), (76.0, 160.0, 9.8), (15.5, 112.0, 8.4)]
    for va, ve, zp in chev_tiers:
        ue = float(bu(np.array([ve]))[0]) + 0.8
        mv, cv = r2.sweep_full_v_chevron(va, ue, ve, hw_apex=3.8, hw_edge=3.0, z_apex=zp, z_edge=zp - 1.4, ogee_bow=7.2, kind="knife_armor_plate")
        center_3d.append(mv); center_2d.append(cv)
        # Sculpted Marquis-Leaf & Trefoil Central Keystone
        center_3d.append(fp.build_smooth_botanical_leaf((0.0, va - 3.5), (0.0, va + 22.0), max_hw=4.4, height_z=zp + 0.9))
        center_2d.append(vf.ribbon_2d_cross_section(np.array([[0.0, va - 3.0], [0.0, va + 21.0]]), 3.8))
        for s_l in (-1.0, +1.0):
            center_3d.append(fp.build_smooth_botanical_leaf((0.0, va + 2.0), (s_l * 13.0, va + 18.0), max_hw=3.2, height_z=zp + 0.5, curve_bend=s_l * 2.5))
            center_2d.append(vf.ribbon_2d_cross_section(np.array([[0.0, va + 2.0], [s_l * 13.0, va + 18.0]]), 2.9))

    fin_m, fin_cs = r2.build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=10.8, with_side_spurs=False)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    # 2. SPINE-BRANCHING CENTRAL ELVEN `S`-TENDRIL ARCHES (`u = 0 -> 18 -> 38 -> 56`)
    #    100% BRIDGING THE `u = -25..+25` CENTRAL CANYON IN ALL 3 CHEVRON BAYS!
    for va_base, zp_b, is_top in [(138.0, 7.2, True), (76.0, 6.4, False), (15.5, 5.8, False)]:
        # Central Lyre/Heart Elven Vine Arch springing right across `u = 0.5 .. 22`!
        c_arch_m, c_arch_c = r2.make_royal_acanthus_s_blade(
            (11.5, va_base + 27.0), 8.6, +1.0,
            (13.5, va_base + 50.0), 8.8, -1.0,
            waist_shift=(-3.5, 0.0), hw_belly=3.65, z_peak=zp_b, z_bot=1.05, n_lobes=2,
        )
        # Central Marquis Leaf Clasp kissing `u = 0` at `va_base + 38` & `va_base + 56`!
        cl1 = fp.build_smooth_botanical_leaf((0.0, va_base + 26.0), (0.0, va_base + 48.0), max_hw=3.8, height_z=zp_b + 0.4)
        center_3d.append(cl1)
        center_2d.append(vf.ribbon_2d_cross_section(np.array([[0.0, va_base + 27.0], [0.0, va_base + 47.0]]), 3.4))

        # Mid-Wing Elven S-Scroll (`u = 24..46`) + Outer Flank Volute (`u = 46..58`) flowing up the chevron valley!
        w_arch_m, w_arch_c = r2.make_royal_acanthus_s_blade(
            (31.0, va_base + 48.0), 9.2, +1.0,
            (49.5, va_base + 74.0), 8.2, -1.0,
            hw_belly=3.70, z_peak=zp_b - 0.1, z_bot=1.05, n_lobes=2,
        )
        right_3d.extend(c_arch_m + w_arch_m)
        right_2d.extend(c_arch_c + w_arch_c)

        if is_top:
            # Fill upper ogee crown tip (`v = 196..245`) across `u = 0..26`!
            t1_m, t1_c = r2.make_royal_acanthus_s_blade((11.5, 204.0), 8.2, +1.0, (26.5, 208.0), 7.2, -1.0, hw_belly=3.5, z_peak=7.0, z_bot=1.05, n_lobes=1)
            t2_m, t2_c = r2.make_royal_acanthus_scroll((0.5, 212.0), (6.5, 224.0), (8.2, 230.0), r_outer=5.6, spin_sgn=-1.0, hw_belly=3.1, z_peak=6.9, z_bot=1.05, n_lobes=1)
            cl_top = fp.build_smooth_botanical_leaf((0.0, 192.0), (0.0, 222.0), max_hw=3.8, height_z=7.6)
            center_3d.append(cl_top); center_2d.append(vf.ribbon_2d_cross_section(np.array([[0.0, 193.0], [0.0, 221.0]]), 3.3))
            right_3d.extend(t1_m + t2_m); right_2d.extend(t1_c + t2_c)

    # 3. Wrist-Grounded Lower Waisted Cheek (`v = 13.0..110`, ZERO bottom-corner holes!)
    ml, cl = build_grounded_lower_cheek_acanthus_right(z_peak=5.75, z_bot=1.05)
    right_3d.extend(ml); right_2d.extend(cl)

    m_sym, all_2d = r2.mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.80, z_top=2.50)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 28.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 04 (`V2_04_R3`): SEATED VESICA-PISCIS ROSE & FLAMBOYANT FLAME CATHEDRAL!
# ==============================================================================
def build_flamboyant_s_flame_lancet(
    p_bot: tuple[float, float],
    p_top: tuple[float, float],
    sway_x: float = 9.5,
    z_peak: float = 6.3,
    z_bot: float = 1.05,
    hw: float = 2.45,
) -> tuple[list[mf.Manifold], list[mf.CrossSection]]:
    """Curved S-Ogee Flamboyant Gothic Mouchette Flame-Arch + Internal Trefoil Cusp (ZERO straight jailbars!)"""
    b = np.asarray(p_bot, dtype=np.float64)
    t = np.asarray(p_top, dtype=np.float64)
    ax = t - b
    nrm = np.array([-ax[1], ax[0]]) / max(float(np.linalg.norm(ax)), 1e-9)

    c_left = cp.sample_cubic_bezier(b, b + 0.34 * ax + sway_x * nrm, b + 0.68 * ax + 0.25 * sway_x * nrm, t, n=32)
    c_right = cp.sample_cubic_bezier(b, b + 0.34 * ax - 0.35 * sway_x * nrm, b + 0.68 * ax - 1.05 * sway_x * nrm, t, n=32)
    # Internal curved Y-cusp & coiled flame eye
    p_mid = 0.5 * (c_left[15] + c_right[15])
    ms = [
        vf.sweep_chased_ribbon(c_left, half_w=hw, height_z=z_peak, kind="knife_armor_plate", z_bot=z_bot),
        vf.sweep_chased_ribbon(c_right, half_w=hw, height_z=z_peak, kind="knife_armor_plate", z_bot=z_bot),
    ]
    css = [vf.ribbon_2d_cross_section(c_left, hw * 0.92), vf.ribbon_2d_cross_section(c_right, hw * 0.92)]
    # Coiled gothic flame mouchette scroll nestled inside the S-lancet!
    fm, fc = r2.make_royal_acanthus_scroll(
        tuple(b + 0.16 * ax), tuple(p_mid + 0.20 * sway_x * nrm), tuple(b + 0.56 * ax - 0.15 * sway_x * nrm),
        r_outer=max(3.8, 0.52 * abs(sway_x)), spin_sgn=(1.0 if sway_x > 0 else -1.0),
        hw_stem=hw * 0.80, hw_belly=hw * 1.05, hw_eye=1.35, z_peak=z_peak - 0.25, z_bot=z_bot, n_lobes=1,
    )
    ms.extend(fm); css.extend(fc)
    return ms, css


def build_v2_04_r3(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 256.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.3, wrist_rim_h=14.4, border_z_peak=7.5, style="mw01_coronet", cuff_motif="gothic_arcade",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return vf.v2_leaf_half_u(va, top_v=top_v, style="mw01_coronet")

    # 1. Gull-Wing Stepped Cathedral V-Terraces (`v_apex = 106, 52, 15.5`) + 3D Faceted V-Keystones!
    for va, ve, zp_g, bow_g in [(106.0, 184.0, 12.5, -8.8), (52.0, 136.0, 10.5, -7.8), (15.5, 88.0, 9.2, -5.8)]:
        mg, cg = r2.sweep_full_v_chevron(va, float(bu(np.array([ve]))[0]) - 1.2, ve, hw_apex=4.8, hw_edge=3.8, z_apex=zp_g, z_edge=zp_g - 1.5, ogee_bow=bow_g, kind="knife_armor_plate")
        center_3d.append(mg); center_2d.append(cg)
        r0 = np.array([[0.0, va - 7.5, 1.5], [7.2, va + 4.0, 1.5], [0.0, va + 16.0, 1.5], [-7.2, va + 4.0, 1.5]])
        r1 = np.array([[0.0, va - 3.5, zp_g + 2.4], [2.4, va + 4.0, zp_g + 1.8], [0.0, va + 13.0, zp_g + 0.8], [-2.4, va + 4.0, zp_g + 1.8]])
        center_3d.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="cathedral_keystone"))

    # 2. SEATED POINTED GOTHIC VESICA-PISCIS MANDORLA (`(0, 108) -> (±23, 170) -> (0, 244)`)
    #    Seats EVERY rib of the 8-Cusp Cathedral Rose cleanly down into the `v = 106` V-Keystone (`0` floating stubs!)
    mandorla_r = cp.sample_cubic_bezier(np.array([0.0, 108.0]), np.array([25.5, 138.0]), np.array([25.5, 204.0]), np.array([0.0, 244.0]), n=44)
    right_3d.append(vf.sweep_chased_ribbon(mandorla_r, half_w=2.9, height_z=11.8, kind="knife_armor_plate", z_bot=2.4))
    right_2d.append(vf.ribbon_2d_cross_section(mandorla_r, 2.75))

    ths = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    for r_ring, hw_r in [(18.2, 2.5), (10.8, 1.9)]:
        rc = r_ring * (0.92 + 0.08 * np.abs(np.cos(4.0 * ths)))
        rp = np.column_stack([rc * np.cos(ths), 170.0 + rc * np.sin(ths)])
        center_3d.append(vf.sweep_chased_ribbon(rp, half_w=hw_r, height_z=11.6, kind="knife_armor_plate", z_bot=2.4, round_caps=False, closed_loop=True))
        center_2d.append(vf.ribbon_2d_cross_section(np.vstack([rp, rp[0]]), hw_r * 0.92))
    for k_sp in range(8):
        ang = k_sp * (math.pi / 4.0)
        sp = np.array([[3.2 * math.cos(ang), 170.0 + 3.2 * math.sin(ang)], [18.2 * math.cos(ang), 170.0 + 18.2 * math.sin(ang)]])
        center_3d.append(vf.sweep_chased_ribbon(sp, half_w=1.65, height_z=11.0, kind="knife_armor_plate", z_bot=2.4))
        center_2d.append(vf.ribbon_2d_cross_section(sp, 1.6))

    # Seated Lower & Upper Vault Ribs inside Mandorla (`(0, 108) -> (0, 255)`) + Seated Outer Flying Vault Arches!
    sp_full = np.column_stack([np.zeros(44), np.linspace(106.0, 255.0, 44)])
    center_3d.append(vf.sweep_chased_ribbon(sp_full, half_w=3.1, height_z=12.4, kind="knife_armor_plate", z_bot=2.4))
    center_2d.append(vf.ribbon_2d_cross_section(sp_full, 2.9))
    fin_m, fin_cs = r2.build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=12.8, with_side_spurs=True)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    # Flanking Upper Cathedral Vault Flame-Arches (`seated directly onto v=106..184 Gull-Wing Terrace!`)
    for pb, pt, sw, zp_f in [
        ((15.0, 134.0), (14.0, 226.0), -11.5, 10.4),
        ((34.0, 158.0), (34.0, 212.0), -11.0, 10.2),
        ((48.0, 170.0), (54.0, 198.0), -8.5,  10.0),
        # Mid Gull-Wing Terrace Curved Flamboyant S-Flame Arches (`v = 52..180`)
        ((2.0, 56.0),   (16.0, 122.0), +10.5, 6.4),
        ((18.0, 78.0),  (36.0, 150.0), -11.0, 6.4),
        ((38.0, 104.0), (56.0, 172.0), +10.0, 6.3),
        # Lower Gull-Wing Terrace Curved Flamboyant S-Flame Arches (`v = 16..132`)
        ((2.0, 18.0),   (16.0, 74.0),  +10.0, 6.2),
        ((19.0, 40.0),  (38.0, 102.0), -10.5, 6.2),
        ((40.0, 64.0),  (58.0, 126.0), +9.5,  6.1),
        # Wrist-Grounded Lower Cheek Flamboyant Flame-Arches (`v = 13.5..84`, ZERO straight bars!)
        ((14.0, 13.5),  (32.0, 52.0),  +9.5,  6.0),
        ((38.0, 13.5),  (58.0, 76.0),  -10.5, 6.0),
        ((56.0, 13.5),  (62.0, 46.0),  +7.5,  5.9),
    ]:
        mf_l, cf_l = build_flamboyant_s_flame_lancet(pb, pt, sway_x=sw, z_peak=zp_f, z_bot=(2.4 if zp_f > 9.0 else 1.05), hw=2.45)
        right_3d.extend(mf_l); right_2d.extend(cf_l)

    m_sym, all_2d = r2.mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.75, z_top=2.50)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 29.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 05 (`V2_05_R3`): 9.1 -> 9.5+ POLISH OF SCALLOPED DRAGON V-LAMES!
# ==============================================================================
def build_v2_05_r3(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 256.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.3, wrist_rim_h=14.0, border_z_peak=7.6, style="mw01_coronet", cuff_motif="v_crested",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    # 1. Polish #1: Recessed `L1` Spine-Bridging Molten Fire-Volutes + Fine Dragon-Scale Diamond Lattice
    #    filling the 3 center diamond voids (`u = 0..28, v = 35..170`)!
    dm_m, dm_c = build_recessed_mw01_diamond_filigree_lattice_right(
        u_max=34.0, v_min=26.0, v_max=176.0, pitch_u=8.8, slope_dv_du=1.25, rib_hw=0.88, z_top=3.50,
    )
    right_3d.extend(dm_m); right_2d.extend(dm_c)

    for vm_void in (48.0, 96.0, 146.0):
        fv_m, fv_c = r2.make_royal_acanthus_scroll(
            (0.5, vm_void - 10.0), (9.5, vm_void), (12.5, vm_void + 8.0),
            r_outer=7.8, spin_sgn=+1.0, hw_stem=2.6, hw_belly=3.4, hw_eye=1.45, z_peak=5.2, z_bot=1.0, n_lobes=1,
        )
        right_3d.extend(fv_m); right_2d.extend(fv_c)

    # 2. Polish #2: Wrist-Grounded Lower Cheek & Lateral Molten Scrollwork (`0` bottom-corner wrist gaps!)
    (up_b, up_t), (mid_b, mid_t), _ = r2.right_half_twin_v_zone_fns(106.0, 182.0, 15.5, 134.0, top_v=top_v, style="mw01_coronet")
    mu, cu = r2.pack_right_vzone_with_lush_acanthus(up_b, up_t, n_tiers=4, hw_scale=1.06, z_peak=5.45, z_bot=1.05)
    mm, cm = r2.pack_right_vzone_with_lush_acanthus(mid_b, mid_t, n_tiers=4, hw_scale=1.08, z_peak=5.45, z_bot=1.05)
    ml, cl = build_grounded_lower_cheek_acanthus_right(z_peak=5.45, z_bot=1.05)
    right_3d.extend(mu + mm + ml); right_2d.extend(cu + cm + cl)

    # 3. Keep all 4 Winning Razor-Edged Scalloped Dragon Armor Skirts & Graduated Dorsal Talons!
    skirts = [
        (164.0, 214.0, 26.0, 4.2, 12.6, 1.18),
        (114.0, 174.0, 25.0, 3.8, 11.4, 1.02),
        (64.0,  132.0, 24.0, 3.5, 10.3, 0.88),
        (16.5,  88.0,  22.0, 3.2, 9.3,  0.74),
    ]
    for vab, veb, btv, zf, zp, tsc in skirts:
        sm, scs = r2.build_scalloped_dragon_armor_skirt_flat(vab, veb, btv, top_v, zf, zp, talon_scale=tsc)
        center_3d.extend(sm); center_2d.extend(scs)

    sp_up = np.column_stack([np.zeros(28), np.linspace(188.0, 255.0, 28)])
    center_3d.append(vf.sweep_chased_ribbon(sp_up, half_w=3.8, height_z=13.0, kind="knife_armor_plate", z_bot=3.0))
    center_2d.append(vf.ribbon_2d_cross_section(sp_up, 3.5))
    fin_m, fin_cs = r2.build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=13.0, with_side_spurs=True)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    m_sym, all_2d = r2.mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=0.85, z_top=2.40)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 30.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 06 (`V2_06_R3`): FULL-DENSITY HELICAL ACANTHUS & LEAF-CRESTED SASH!
# ==============================================================================
def build_v2_06_r3(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 256.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.2, wrist_rim_h=14.0, border_z_peak=7.2, style="ogive_leaf", cuff_motif="braided_helical",
    )
    vdb_parts: list[mf.Manifold] = []
    crisp_parts: list[mf.Manifold] = [m_frame]
    web_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return np.maximum(3.0, vf.v2_leaf_half_u(va, top_v=top_v, style="ogive_leaf") - 4.0)

    # 1. FULL-FIELD ASYMMETRIC HELICAL VINE TRUNKS (`5` sweeping S-vines spanning the ENTIRE center & upper field!)
    vine_trunks = [
        [(-56.0, 14.0), (-24.0, 54.0), (4.0, 96.0), (22.0, 142.0), (8.0, 192.0), (0.0, 248.0)],
        [(-20.0, 14.0), (12.0, 56.0), (-8.0, 108.0), (-26.0, 162.0), (-8.0, 212.0), (0.0, 250.0)],
        [(22.0, 14.0), (44.0, 58.0), (20.0, 112.0), (-6.0, 168.0), (12.0, 218.0)],
        [(58.0, 14.0), (32.0, 52.0), (50.0, 102.0), (34.0, 158.0), (22.0, 204.0)],
        [(-60.0, 68.0), (-36.0, 118.0), (-48.0, 172.0), (-20.0, 216.0)],
    ]
    for ctrl in vine_trunks:
        pts = ff.build_catmull_rom_chain(ctrl, seg_samples=26)
        ts = np.linspace(0.0, 1.0, len(pts))
        hw = 3.9 * (1.0 - 0.50 * ts) + 0.5 * np.sin(math.pi * ts)
        vdb_parts.append(vf.sweep_chased_ribbon(pts, half_w=hw, height_z=5.0, kind="rolled_cuff", z_bot=-0.05))
        crisp_parts.append(vf.sweep_chased_ribbon(pts, half_w=hw * 0.82, height_z=5.5, kind="broad_bevel_acanthus", z_bot=1.3))
        web_2d.append(vf.ribbon_2d_cross_section(pts, hw * 0.94))

    # 2. SPACE-FILLING ASYMMETRIC ROYAL ACANTHUS S/C-VOLUTE GARDEN (24 interlocking scrolls covering 100% of upper & lower fields!)
    #    ZERO barren upper egg hole, ZERO rigid 45-deg sticks!
    asym_scrolls = [
        # Wrist-grounded basal row (`v = 14..38`)
        ((-58, 14), (-46, 18), (-42, 27), 8.6, +1), ((-24, 14), (-12, 19), (-8, 28), 8.4, -1),
        ((10, 14),  (22, 19),  (26, 28),  8.6, +1), ((56, 14),  (46, 20),  (44, 30), 8.8, -1),
        # Lower-mid waist band (`v = 40..84`)
        ((-54, 42), (-42, 50), (-44, 60), 8.6, -1), ((-26, 44), (-14, 52), (-16, 62), 8.8, +1),
        ((6, 46),   (18, 54),  (16, 64),  8.8, -1), ((36, 48),  (48, 56),  (46, 68),  8.6, +1),
        # Center-heart & mid-forearm field (`v = 84..136`)
        ((-54, 82), (-40, 90), (-42, 102), 8.8, +1), ((-22, 84), (-8, 92),  (-10, 104), 9.2, -1),
        ((12, 86),  (24, 94),  (22, 106),  9.0, +1), ((40, 88),  (52, 98),  (48, 110),  8.4, -1),
        # Upper-center & upper-flank field (`v = 128..184` — fills the R2 empty egg completely!)
        ((-50, 126), (-36, 134), (-38, 146), 8.8, -1), ((-20, 128), (-6, 136),  (-8, 148),  9.4, +1),
        ((12, 130),  (26, 138),  (22, 150),  9.2, -1), ((40, 132),  (52, 142),  (46, 154),  8.4, +1),
        ((-44, 162), (-30, 170), (-32, 180), 8.4, +1), ((-14, 160), (0, 168),   (-2, 180),  9.2, -1),
        ((18, 164),  (32, 172),  (26, 184),  8.6, +1), ((44, 166),  (52, 176),  (46, 186),  7.4, -1),
        # Upper ogee crown field (`v = 188..242`)
        ((-26, 192), (-14, 200), (-16, 208), 7.6, -1), ((2, 192),   (14, 200),  (10, 210),  8.0, +1),
        ((24, 196),  (32, 204),  (26, 212),  6.8, -1), ((-10, 216), (0, 224),   (-2, 232),  6.4, +1),
    ]
    for pr, pc, pe, ro, sg in asym_scrolls:
        ms, css = r2.make_royal_acanthus_scroll(
            pr, pc, pe, r_outer=float(ro), spin_sgn=float(sg), turns=1.08,
            hw_stem=2.65, hw_belly=3.65, hw_eye=1.50, z_peak=5.25, z_bot=0.95, n_lobes=2,
        )
        vdb_parts.append(ms[0]); crisp_parts.extend(ms); web_2d.extend(css)

    m_web = vf.build_chased_spandrel_web(web_2d, cs_frame, cs_full, spandrel_fillet_r=1.85, z_top=2.50)
    raw_vdb = (cp.batch_add(vdb_parts) + m_web) ^ mf.Manifold.extrude(cs_full, 24.0, 1).translate([0.0, 0.0, -0.5])

    with tempfile.TemporaryDirectory() as td:
        in_p, out_p = Path(td) / "in.stl", Path(td) / "out.stl"
        mm = raw_vdb.to_mesh()
        trimesh.Trimesh(vertices=np.asarray(mm.vert_properties)[:, :3], faces=np.asarray(mm.tri_verts), process=False).export(str(in_p))
        b_code = (
            "import bpy\n"
            f"bpy.ops.wm.stl_import(filepath=r'{in_p}')\n"
            "obj = bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active = obj\n"
            "m1 = obj.modifiers.new('V', 'REMESH'); m1.mode = 'VOXEL'; m1.voxel_size = 0.40\n"
            "m2 = obj.modifiers.new('S', 'LAPLACIANSMOOTH'); m2.iterations = 3; m2.lambda_factor = 0.35\n"
            "bpy.ops.object.convert(target='MESH')\n"
            f"bpy.ops.wm.stl_export(filepath=r'{out_p}', export_selected_objects=True, ascii_format=False)\n"
        )
        subprocess.run([BLENDER_EXE, "--background", "--factory-startup", "--python-expr", b_code], check=True, capture_output=True)
        m_melted = tm_to_manifold(trimesh.load(str(out_p), process=True), fix_orient=True)

    # 3. LAYER 2: Bold `+5.2 mm` Stepped Helical Chased Armor Sash (`z = 4.4..11.2 mm`)
    #    CROWNED ALONG ITS MARGINS WITH CARVED ASYMMETRIC OVERLAPPING ACANTHUS LEAF CRESTS!
    sash_ctrl = [(-62.0, 36.0), (-22.0, 82.0), (20.0, 132.0), (50.0, 182.0), (14.0, 232.0), (0.0, 256.0)]
    sash_pts = ff.build_catmull_rom_chain(sash_ctrl, seg_samples=28)
    ts_s = np.linspace(0.0, 1.0, len(sash_pts))
    sash_hw = 8.8 * (1.0 - 0.76 * (ts_s ** 1.6))
    tang_s = np.gradient(sash_pts, axis=0)
    tang_s /= np.maximum(np.linalg.norm(tang_s, axis=1, keepdims=True), 1e-12)
    nrm_s = np.column_stack([-tang_s[:, 1], tang_s[:, 0]])
    sash_poly = af.ensure_ccw_2d(np.vstack([sash_pts + nrm_s * sash_hw[:, None], (sash_pts - nrm_s * sash_hw[:, None])[::-1]]))
    crisp_parts.append(mf.Manifold.extrude(mf.CrossSection([sash_poly.tolist()]), 5.2, 1).translate([0.0, 0.0, 2.2]))
    crisp_parts.append(af.build_clipper_bezel_border(
        sash_poly, bezel_w=4.2, z_floor=4.4, z_skirt=6.6, z_peak=11.0,
        ridge_d_out=1.6, ridge_land_w=0.9, channel_z=8.2, inner_bead_z=10.0, n_bevel_steps=6,
    ))
    crisp_parts.append(vf.sweep_chased_ribbon(sash_pts, half_w=sash_hw * 0.46, height_z=10.8, kind="broad_bevel_acanthus", z_bot=6.8))

    # Carved Asymmetric Acanthus Leaf Crests curling out from BOTH margins of the diagonal sash!
    for k_lf, f_s in enumerate([0.14, 0.28, 0.42, 0.56, 0.70]):
        idx = int(f_s * (len(sash_pts) - 4)) + 2
        ps = sash_pts[idx]
        ts_v = tang_s[idx]
        ns_v = nrm_s[idx]
        for s_side in (+1.0, -1.0):
            p_b = ps + s_side * (sash_hw[idx] * 0.75) * ns_v
            p_t = p_b + 16.0 * ts_v + s_side * 11.5 * ns_v
            crisp_parts.append(fp.build_smooth_botanical_leaf(tuple(p_b), tuple(p_t), max_hw=4.4, height_z=10.2, curve_bend=-s_side * 3.2))

    flat = (m_melted + cp.batch_add(crisp_parts) + m_web) ^ mf.Manifold.extrude(cs_full, 29.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


# ==============================================================================
# STYLE 07 (`V2_07_R3`): APEX EMBER-LORD IMPERIAL LYRE-PALMETTE & DEEP V-CORONET!
# ==============================================================================
def build_v2_07_r3(carrier: vf.SleekVSheetCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    top_v = 256.0
    m_frame, cs_frame, cs_full = vf.build_v2_sleek_border_and_rear_return_flat(
        top_v=top_v, border_w=4.4, wrist_rim_h=14.4, border_z_peak=7.6, style="mw01_coronet", cuff_motif="v_crested",
    )
    center_3d: list[mf.Manifold] = [m_frame]
    center_2d: list[mf.CrossSection] = []
    right_3d: list[mf.Manifold] = []
    right_2d: list[mf.CrossSection] = []

    def bu(va: np.ndarray) -> np.ndarray:
        return vf.v2_leaf_half_u(va, top_v=top_v, style="mw01_coronet")

    mv_lo, cv_lo = r2.sweep_full_v_chevron(15.5, float(bu(np.array([138.0]))[0]) - 2.0, 138.0, hw_apex=4.4, hw_edge=3.4, z_apex=9.4, z_edge=7.8, ogee_bow=6.0)
    center_3d.append(mv_lo); center_2d.append(cv_lo)

    # 1. DISTINCT IMPERIAL OVERHANGING V-CORONET FRIEZE (`z = 3.8..11.6 mm`, UNIQUE FROM `V2_01`!):
    #    - Monumental Imperial Counter-Opposed Lyre Volute springing OUTWARD from the dorsal spine
    #      (`(15.5, 148, R = 12.2)` -> `(41.0, 174, R = 11.4)` — zero bald spine slit, zero 4-bunch rim clutter!)
    #    - Crowned at `v = 186..242` by a Sculpted 5-Frond Imperial Acanthus Fleur-Palmette Fan!
    imp1_m, imp1_c = r2.make_royal_acanthus_s_blade(
        (15.0, 150.0), 12.0, -1.0,
        (41.5, 176.0), 11.2, +1.0,
        waist_shift=(-2.5, 3.0), hw_belly=4.4, z_peak=11.5, z_bot=3.8, n_lobes=2,
    )
    # V-apex spine-hugging royal scroll `(9.2, 122, R = 7.0)`
    imp_vc_m, imp_vc_c = r2.make_royal_acanthus_scroll(
        (2.0, 106.0), (6.5, 117.0), (9.4, 126.0),
        r_outer=7.0, spin_sgn=+1.0, hw_stem=2.9, hw_belly=3.8, hw_eye=1.55, z_peak=11.3, z_bot=3.8, n_lobes=1,
    )
    # 5-Frond Imperial Fleur-Palmette Fan radiating from `(2.0, 176)` up into the 3-spire Gothic Ogee Diadem!
    for p_tip, max_w, bend in [
        ((15.5, 206.0), 4.2, -3.6),
        ((29.5, 200.0), 4.0, -4.5),
        ((9.5,  228.0), 3.7, -2.4),
        ((4.5,  243.0), 3.1, -1.2),
    ]:
        lf_p = fp.build_smooth_botanical_leaf((1.8, 176.0), p_tip, max_hw=max_w, height_z=11.5, curve_bend=bend)
        right_3d.append(lf_p)
        right_2d.append(vf.ribbon_2d_cross_section(np.array([[1.8, 176.0], list(p_tip)]), max_w * 0.88))
    # Coiled Imperial Crown Calyx Volute clasping the base of the Palmette Fan at `(16.5, 184, R = 8.4)`!
    imp_cal_m, imp_cal_c = r2.make_royal_acanthus_scroll(
        (2.0, 174.0), (11.0, 180.0), (18.5, 184.0),
        r_outer=8.2, spin_sgn=+1.0, hw_stem=3.1, hw_belly=3.9, hw_eye=1.55, z_peak=11.6, z_bot=3.8, n_lobes=1,
    )
    right_3d.extend(imp1_m + imp_vc_m + imp_cal_m)
    right_2d.extend(imp1_c + imp_vc_c + imp_cal_c)

    # 2. Central V-Shield & Wrist-Grounded Lower Cheek (`0` bottom-corner holes, lush graduated lyre weave!)
    mc, cc = build_graduated_central_vshield_acanthus_right(v_up_apex=96.0, z_peak=6.05, z_bot=1.05)
    ml, cl = build_grounded_lower_cheek_acanthus_right(z_peak=5.90, z_bot=1.05)
    right_3d.extend(mc + ml); right_2d.extend(cc + cl)

    # 3. Overhanging `+8.2 mm` Scalloped-Diamond Upper V-Coronet Bezel (`z = 3.8..12.6 mm`) + Faceted Diamond Cabochons!
    tr = np.linspace(0.0, 1.0, 44)
    u_eb = float(bu(np.array([180.0]))[0]) - 0.8
    bot_r = r2.eval_right_ogee_v(tr, 96.0, u_eb, 180.0, ogee_bow=6.2)
    bot_l = bot_r[::-1].copy(); bot_l[:, 0] *= -1.0
    vs_sr = np.linspace(180.0, top_v, 44)[1:]
    us_sr = bu(vs_sr); us_sr[-1] = 0.0
    hood_loop = af.ensure_ccw_2d(np.vstack([bot_r, np.column_stack([us_sr, vs_sr]), np.column_stack([-us_sr[::-1][1:], vs_sr[::-1][1:]]), bot_l[1:-1]]))
    cs_hood = mf.CrossSection([hood_loop.tolist()])
    center_3d.append(mf.Manifold.extrude(cs_hood - cs_hood.offset(-3.5, mf.JoinType.Round), 5.2, 1).translate([0.0, 0.0, -0.05]))
    center_3d.append(af.build_clipper_bezel_border(
        hood_loop, bezel_w=6.8, z_floor=3.8, z_skirt=6.4, z_peak=12.6,
        ridge_d_out=2.1, ridge_land_w=1.1, channel_z=8.8, inner_bead_z=11.4, n_bevel_steps=8,
    ))
    center_2d.append(cs_hood - cs_hood.offset(-6.4, mf.JoinType.Round))

    d_ts = np.linspace(0.16, 0.88, 7)
    d_pts = r2.eval_right_ogee_v(d_ts, 99.5, u_eb - 3.2, 179.5, ogee_bow=6.2)
    for di, (dx, dy) in enumerate(d_pts):
        t_nx = r2.eval_right_ogee_v(np.array([min(1.0, d_ts[di] + 0.03)]), 99.5, u_eb - 3.2, 179.5, ogee_bow=6.2)[0]
        ang_d = math.degrees(math.atan2(float(t_nx[1] - dy), float(t_nx[0] - dx)))
        dm = mf.Manifold.cylinder(3.5, 2.8, 0.7, 4).scale([1.45, 0.82, 1.0]).rotate([0.0, 0.0, ang_d]).translate([float(dx), float(dy), 9.6])
        right_3d.append(dm)

    for va, zp_b, sc_b in [(96.0, 13.0, 1.15), (15.5, 9.8, 0.85)]:
        r0 = np.array([[0.0, va - 7.0 * sc_b, 1.8], [6.8 * sc_b, va + 4.5 * sc_b, 1.8], [0.0, va + 16.0 * sc_b, 1.8], [-6.8 * sc_b, va + 4.5 * sc_b, 1.8]])
        r1 = np.array([[0.0, va - 3.2 * sc_b, zp_b + 2.6 * sc_b], [2.2 * sc_b, va + 4.5 * sc_b, zp_b + 2.0 * sc_b], [0.0, va + 13.0 * sc_b, zp_b + 0.8], [-2.2 * sc_b, va + 4.5 * sc_b, zp_b + 2.0 * sc_b]])
        center_3d.append(cp.build_lofted_solid([r0, r1], cap_ends=True, name="apex_beak"))

    sp_pts = np.column_stack([np.zeros(44), np.linspace(96.0, 255.0, 44)])
    center_3d.append(vf.sweep_chased_ribbon(sp_pts, half_w=3.5, height_z=13.3, kind="knife_armor_plate", z_bot=3.4))
    center_2d.append(vf.ribbon_2d_cross_section(sp_pts, 3.2))
    fin_m, fin_cs = r2.build_soaring_ogee_crown_finial_flat(top_v=top_v, z_peak=13.1, with_side_spurs=True)
    center_3d.extend(fin_m); center_2d.extend(fin_cs)

    m_sym, all_2d = r2.mirror_right_to_full(right_3d, right_2d, center_3d, center_2d)
    m_web = vf.build_chased_spandrel_web(all_2d, cs_frame, cs_full, spandrel_fillet_r=1.85, z_top=2.55)
    flat = (m_sym + m_web) ^ mf.Manifold.extrude(cs_full, 30.0, 1).translate([0.0, 0.0, -1.0])
    return vf.warp_v2_sleek_cheek_onto_carrier(flat, carrier), flat


V2_R3_BUILDERS = [
    ("V2_01_RoyalAcanthus_TwinV_Sheet_R3.stl",      "V2_01 R3: Royal Acanthus Spine-Outward Twin-V Sheet",    "Continuous V-Sheet",    "ogive_leaf",   build_v2_01_r3),
    ("V2_02_MW01Reborn_DeepShingled_VGorget_R3.stl","V2_02 R3: MW_01 Reborn Diamond-Mesh Deep V-Gorget",      "Deep Shingled MW_01",   "mw01_coronet", build_v2_02_r3),
    ("V2_03_TripleChevron_ElvenVine_Sheet_R3.stl",  "V2_03 R3: Bridged Triple-Chevron Elven Vine Sheet",      "Shingled Elven V-Leaf", "ogive_leaf",   build_v2_03_r3),
    ("V2_04_GullWing_Cathedral_VTerrace_R3.stl",    "V2_04 R3: Vesica-Rose & Flamboyant Gull-Wing V-Terrace", "Gothic Gull-Wing V",    "mw01_coronet", build_v2_04_r3),
    ("V2_05_Draconic_VChevron_WyrmLames_R3.stl",    "V2_05 R3: Scalloped Dragon V-Skirts & Scale-Mesh",       "Scalloped Dragon V",    "mw01_coronet", build_v2_05_r3),
    ("V2_06_Asymmetric_OpenVDB_LeafWrap_R3.stl",    "V2_06 R3: Full-Field Helical Vine & Leaf-Crested Sash",  "Asymmetric OpenVDB",    "ogive_leaf",   build_v2_06_r3),
    ("V2_07_APEX_EmberLord_DeepV_Baroque_R3.stl",   "V2_07 R3: APEX Imperial Lyre-Palmette Deep V-Coronet",   "APEX Deep-V Synthesis", "mw01_coronet", build_v2_07_r3),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    root = Path(path_config.find_drive_root())
    v2_dir = (
        root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V2_VSheet_And_DeepSection_Lab"
    )
    carrier, m_diff, m_bp, m_arm, _ = vf.ensure_v2_universal_l0_hardware(v2_dir)

    qa_records = []
    for slug, title, paradigm, c_style, fn in V2_R3_BUILDERS:
        if args.only and args.only.lower() not in slug.lower():
            continue
        t0 = time.perf_counter()
        warped_raw, flat_sheet = fn(carrier)
        rigged = vf.apply_v2_tucked_l0_rig(warped_raw, carrier, m_diff, m_bp, z_max_clip=260.0)
        rec = vf.export_and_audit_v2_bracer(
            slug=slug,
            title=title,
            paradigm=paradigm,
            round_tag="R3",
            m_armor_rigged=rigged,
            flat_filigree_sheet=flat_sheet,
            m_diff=m_diff,
            m_bp=m_bp,
            m_arm=m_arm,
            out_stl=v2_dir / slug,
            build_sec=time.perf_counter() - t0,
            style_contour=c_style,
        )
        qa_records.append(rec)

    qa_path = v2_dir / "v2_bracer_lab_R3_qa.json"
    existing = {}
    if args.only and qa_path.exists():
        for old_r in json.loads(qa_path.read_text(encoding="utf-8")):
            existing[old_r["slug"]] = old_r
    for r in qa_records:
        existing[r["slug"]] = r
    final_list = [existing[s] for s, *_ in V2_R3_BUILDERS if s in existing]
    qa_path.write_text(json.dumps(final_list, indent=2), encoding="utf-8")
    print(f"\n[V2 ROUND 3 COMPLETE] {len(final_list)}/7 STLs -> ALL_PASS={all(r['ok'] for r in final_list)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
