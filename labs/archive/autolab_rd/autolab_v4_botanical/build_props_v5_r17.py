#!/usr/bin/env python3
"""
AutoLab V5 Round 17 — Empirical Champion Synthesis (`build_props_v5_r17.py`)
=============================================================================
Synthesizes EVERY empirically verified Blind A/B + Flash + Senior Pro winning feature from
Rounds 12–16 while surgically eliminating EVERY single regression discovered across 16 rounds:

1. **`build_p1_v5_r17()` — 360° Volumetric Stratified Bog-Oak + Front X-Weave Clasp + Tall Celtic Ferrule:**
   - **DELETES 100% of straight horizontal rear cross-bars!**
   - Restores **deep 360° cylindrical root basket volume (`Y = ±60 mm`, kills flat `76°` clamshell!)**
     with **muscular front-crossing gnarled S-curve X-weave roots** wrapping tightly across the lower
     crystal pavilion (physically locking the crystal AND framing the glowing diamond window below it!).
   - Restores **tall stately antique-bronze ferrule (`Z = 0..76`) with V5_R15's winning flowing over-under
     figure-8 Celtic knotwork** + lean twisted root neck rising organically out of the collar well.
   - Crooked asymmetrical secondary stag-antler forks + seamless stratified bog-oak bark (ZERO horizontal
     slice seams, ZERO lower pinholes!) + Goldilocks deep electric emerald-teal stepped natural quartz!

2. **`build_p2_v5_r17()` — Monolithic Ogee Pagoda Canopy + High-Relief 2-Tier Leaf-Shingle Dome + Inward Ivy:**
   - Combines **V5_R16's winning TRUE Boolean-pierced Gothic lancet & trefoil apron fascia** (ZERO
     colliding round wire loops!) with a **smooth rolled-lip ogee pagoda cornice (`r_eaves = 74 mm` —
     ZERO oversized `84.5 mm` origami wing-tabs!)**.
   - **HIGH-RELIEF (`3.0 mm` castable!) 2-tier overlapping sculpted acanthus leaf-shingle dome** with
     delicate tapered midribs & feather veins (kills BOTH V5_R16's bald dome AND V5_R15's uniform pipes!).
   - Graceful **inward-curling S-curved ivy tendrils & cupped 3-lobed leaves** tucked inside upper window
     shoulders (ZERO spiky outward rose-thorns!), cast collar joinery, tightly coiled baroque ribbon scrolls,
     turned stepped acorn-spear drop finial (`tip_r = 2.0 mm` safe bead), wider-shouldered 5-tier brilliant
     pear-drop briolette moon-crystal with calibrated deep sapphire-ice glow, and **`BodyQA=True (open=0, isl=1)`**!

3. **`build_p3_v5_r17()` — Ultimate Weta Horological Astrolabe (`V5_R15` 9.0F/7.2P + `R13` 8.5 AB + `V5_R16` Precision):**
   - **Massive Concept-scale `r_outer_mid = 92.0 mm`, heavy cast `21.0 mm` Z-depth outer runic halo** with
     **CONTINUOUS 48-slot deep V-chiseled Elder Futhark script (~88% angular fill, ZERO dead blank arcs!)**
     + concentric recessed bevel tracks + 72 watchmaker degree tick-notches + 36 domed rivets!
   - **ALL 8 FULL-LENGTH TURNED HOROLOGICAL RADIAL SPOKES (`0°, 45°, 90°, 135°, 180°, 225°, 270°, 315°`)
     BRIDGING ALL THE WAY ACROSS THE VAST AIRY APERTURE** (ZERO truncated floating pins! ZERO choking Ring 1!)
     WITH **MASSIVE PROUD STEPPED TRUNNION BEARING HOUSINGS & DOMED JEWELED AXLE CAPS** at every ring junction
     (including exact orthogonal `Gimbal A <-> Gimbal B` cross-trunnions along `nA × nB` and sculpted polar
     4-prong amethyst crown collets solidly tied to `12:00 / 6:00` + `Gimbal B`!).
   - **Thick cast-bronze (`11.2 mm` Y-depth!) tight Concept-hugging double-rail lyre horns (`±116 mm`)**
     gusseted cleanly into the `6:00` capital, refined `32`-tooth watchmaker dentil pedestal with deeply
     incised drum runes, bold 4-point concave pierced Gothic compass-star crossguard spire (`wing_span=22.5`,
     stout collar neck!), and deep sapphire-violet faceted amethyst (`core=1.38`)!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from build_props_r12 import (
    _build_elven_link_chain,
    _build_gimbal_bearing_boss,
    _build_polar_crystal_collet,
    _build_symmetric_lotus_urn_finial,
    _build_tight_chevron_housing,
    _build_turned_collared_spoke,
    _rodrigues_matrix,
    _transform_by_rot_matrix,
)
from build_props_v5 import _build_forked_clevis_bearing
from build_props_v5_r15 import _build_deep_hollow_lotus_chalice_r15
from build_props_v5_r16 import (
    _build_cast_collar_boss,
    _build_printable_cupped_ivy_leaf_r16,
    _build_proud_trunnion_housing,
    _build_refined_horological_pedestal_r16,
)
from cosplaydad.cad.parts.arcane_botanical import (
    _RUNE_GLYPHS,
    _make_v_groove_bar_3d,
    batch_diff,
    batch_union,
    build_brilliant_briolette_teardrop,
    build_engraved_astral_ring,
    build_faceted_arcane_crystal,
    build_forged_diamond_ribbon,
    build_milgrain_beaded_ring,
    build_revolved_profile,
    build_sdf_gnarled_root_cluster,
    build_stepped_natural_quartz,
    build_suspension_bail_ring,
    build_vine_keel_tube,
    build_wide_beveled_crescent_arm,
    loft_closed_rings,
    loft_closed_torus_rings,
    make_hollow_diffuser_shell,
    place_leaf_along_tangent,
    transform_manifold,
)


# ==============================================================================
# PROP 1 (V5_R17): 360° VOLUMETRIC BOG-OAK + FRONT X-WEAVE CLASP + TALL CELTIC FERRULE
# ==============================================================================
def _build_tall_celtic_braid_ferrule_r17(z0: float = 0.0, z1: float = 76.0) -> mf.Manifold:
    """
    Tall stately antique-bronze ferrule (`76 mm` tall matching Concept drum proportions!)
    restoring V5_R15's winning flowing over-under figure-8 Celtic interlace (bold beveled bronze
    strands + softly beveled antique-bronze torus rings + EmberCore 38/32 mm internal bore!).
    """
    profile = [
        (22.2, z0), (26.2, z0 + 2.6), (26.4, z0 + 6.8), (23.0, z0 + 10.2),
        (22.0, z0 + 14.2), (24.2, z0 + 16.8), (23.6, z0 + 19.2),
        (20.4, z0 + 21.5), (19.6, z0 + 39.0), (20.4, z0 + 56.5),
        (23.8, z0 + 58.8), (24.6, z0 + 61.4), (22.6, z0 + 64.6),
        (24.6, z0 + 69.5), (25.2, z0 + 73.2), (24.0, z1), (20.2, z1),
        (20.2, z1 - 11.0), (16.5, z1 - 13.0), (16.5, z0 + 24.0), (19.5, z0 + 24.0), (19.5, z0),
    ]
    body = build_revolved_profile(profile, n_seg=144)

    # Flowing 3-loop interlocking over-under chased figure-8 Celtic knotwork (V5_R15 Blind A/B winner!)
    zc = 0.5 * (z0 + 21.5 + z0 + 56.5)
    zh = 12.6
    n_s = 216
    ths = np.linspace(0.0, 2.0 * math.pi, n_s, endpoint=False)
    hw = 2.35
    prof = [
        (-1.2, -hw), (0.95, -hw), (1.82, -hw * 0.32),
        (1.48, 0.0),
        (1.82, hw * 0.32), (0.95, hw), (-1.2, hw),
    ]
    parts: List[mf.Manifold] = [body]
    for strand in range(2):
        ph = strand * math.pi
        rings: List[np.ndarray] = []
        for th in ths:
            ang = 3.0 * th + ph
            z_cur = zc + zh * (0.94 * math.sin(ang) + 0.11 * math.sin(3.0 * ang))
            r_wall = 19.7 + 0.44 * ((z_cur - zc) / max(1.0, zh)) ** 2
            r_cur = r_wall + 0.86 * math.cos(ang)
            ct, st = math.cos(th), math.sin(th)
            rings.append(np.array([((r_cur + dr) * ct, (r_cur + dr) * st, z_cur + dz) for dr, dz in prof], dtype=np.float64))
        parts.append(loft_closed_torus_rings(rings))

    for k in range(6):
        th = (2.0 * math.pi * k / 6.0) + math.pi / 6.0
        for zs in (zc - zh * 0.72, zc + zh * 0.72):
            parts.append(mf.Manifold.sphere(1.30, 12).translate([21.35 * math.cos(th), 21.35 * math.sin(th), zs]))
    parts.append(build_milgrain_beaded_ring(24.0, z0 + 17.0, 0.80, 56))
    parts.append(build_milgrain_beaded_ring(24.4, z0 + 61.2, 0.80, 56))

    ferrule = batch_union(parts)
    bore_cuts = [
        mf.Manifold.cylinder(26.0, 19.15, 19.15, 64).translate([0, 0, z0 - 1.0]),
        mf.Manifold.cylinder(36.0, 16.15, 16.15, 64).translate([0, 0, z0 + 24.0]),
        mf.Manifold.cylinder(z1 - z0 + 6.0, 7.5, 7.5, 48).translate([0, 0, z0 - 2.0]),
    ]
    return batch_diff(ferrule, bore_cuts)


def build_p1_v5_r17() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold, List[Dict[str, object]]]:
    ferrule = _build_tall_celtic_braid_ferrule_r17(z0=0.0, z1=76.0)

    # V5_R17 TRUE 360° CYLINDRICAL BOG-OAK BASKET:
    #   - ZERO straight horizontal rear scaffolding bars!!
    #   - True 360° barrel depth (`Y = ±58 mm`, killing flat 76° clamshell collapse 100%!)
    #   - Lean sinewy S-twisted root waist (`Z = 74..116`) rising organically out of ferrule well
    #   - Signature Concept FRONT-CROSSING GNARLED S-CURVE X-WEAVE (`Z = 148..178`) hugging right
    #     across the lower crystal belly -> LOCKS crystal against pop-out & frames glowing lower diamond (`Z = 114..148`)!
    #   - Crooked asymmetrical secondary stag-antler forks (breaking uniform U-sweeps!)
    strands: List[Dict[str, object]] = [
        # (1) Primary Left Sweeping S-Curved Antler (lean waist -> wide muscular shoulder -> inward-curled apex!)
        {
            "ctrl_pts": [
                (-15.5, -6.0, 68.0), (-14.0, -7.5, 100.0), (-48.0, -18.0, 148.0),
                (-69.0, -24.0, 202.0), (-52.0, -10.0, 256.0), (-37.0, -12.0, 304.0),
            ],
            "ctrl_radii": [10.4, 9.2, 8.2, 6.8, 4.8, 2.9],
            "seed": 1.4,
        },
        # Left crooked stag-antler outer flame fork (angular organic kink!)
        {
            "ctrl_pts": [
                (-60.0, -22.0, 180.0), (-78.0, -10.0, 212.0), (-72.0, 6.0, 246.0), (-82.0, 14.0, 274.0),
            ],
            "ctrl_radii": [6.4, 4.8, 3.8, 2.7],
            "seed": 2.5,
        },
        # Left inner crooked thorn-spur framing upper crystal crown
        {
            "ctrl_pts": [
                (-61.0, -15.0, 232.0), (-45.0, -24.0, 260.0), (-34.0, -18.0, 282.0),
            ],
            "ctrl_radii": [4.4, 3.4, 2.6],
            "seed": 2.9,
        },

        # (2) Primary Right Soaring S-Sweeping Antler (`Z -> 336 mm`, crooked asymmetrical flame reach!)
        {
            "ctrl_pts": [
                (15.5, 6.0, 68.0), (14.5, 8.0, 102.0), (52.0, 20.0, 152.0),
                (72.0, 26.0, 208.0), (53.0, 12.0, 268.0), (39.0, 14.0, 336.0),
            ],
            "ctrl_radii": [10.6, 9.4, 8.4, 7.0, 5.0, 2.9],
            "seed": 3.7,
        },
        # Right crooked stag-antler outer flame fork
        {
            "ctrl_pts": [
                (62.0, 23.0, 188.0), (82.0, 8.0, 222.0), (74.0, -10.0, 258.0), (84.0, -16.0, 286.0),
            ],
            "ctrl_radii": [6.6, 5.0, 3.9, 2.8],
            "seed": 4.8,
        },

        # (3) DEEP 360° REAR-LEFT SPIRALING BUTTRESS (`Y -> +60 mm` -> rich cylindrical 76° side profile!)
        {
            "ctrl_pts": [
                (-12.5, 14.5, 68.0), (-15.0, 22.0, 104.0), (-42.0, 52.0, 162.0),
                (-46.0, 60.0, 220.0), (-26.0, 38.0, 276.0), (-16.0, 20.0, 308.0),
            ],
            "ctrl_radii": [9.6, 8.4, 7.0, 5.6, 4.2, 2.8],
            "seed": 5.9,
        },

        # (4) DEEP 360° FRONT-RIGHT SPIRALING BUTTRESS (`Y -> -56 mm` -> rich cylindrical 76° side profile!)
        {
            "ctrl_pts": [
                (12.5, -14.5, 68.0), (15.0, -21.0, 106.0), (40.0, -50.0, 164.0),
                (44.0, -56.0, 222.0), (26.0, -34.0, 278.0), (18.0, -16.0, 312.0),
            ],
            "ctrl_radii": [9.6, 8.4, 7.0, 5.6, 4.2, 2.8],
            "seed": 7.2,
        },

        # (5) SIGNATURE CONCEPT FRONT-CROSSING GNARLED S-CURVE X-WEAVE CLASP (`Z = 152..176`, hugging front crystal pavilion!)
        #     Crosses ORGANICALLY across lower third of crystal (physically locks crystal against front pop-out!)
        #     AND opens a clean glowing central diamond portal beneath (`Z = 114..152`)!
        {
            "ctrl_pts": [
                (-12.0, -14.0, 68.0), (-16.0, -24.0, 104.0), (-22.0, -34.0, 134.0),
                (0.0, -34.5, 162.0), (28.0, -30.0, 192.0), (46.0, -18.0, 232.0), (35.0, -12.0, 266.0),
            ],
            "ctrl_radii": [8.0, 6.6, 5.4, 4.9, 4.4, 3.6, 2.7],
            "seed": 9.3,
        },
        {
            "ctrl_pts": [
                (12.0, -14.0, 68.0), (16.0, -23.0, 106.0), (22.0, -32.0, 136.0),
                (0.0, -31.0, 165.0), (-28.0, -29.0, 196.0), (-46.0, -17.0, 236.0), (-34.0, -11.0, 270.0),
            ],
            "ctrl_radii": [7.8, 6.4, 5.2, 4.7, 4.2, 3.5, 2.7],
            "seed": 10.6,
        },

        # (6) Deep Rear-Center Spiraling Spine (`Y -> +56 mm`) & Organic Hidden Rear Cradle V-Root (NO straight horizontal bars!)
        {
            "ctrl_pts": [
                (0.0, 16.5, 68.0), (2.5, 26.0, 108.0), (-3.0, 52.0, 172.0),
                (-2.0, 56.0, 230.0), (5.0, 32.0, 288.0),
            ],
            "ctrl_radii": [9.4, 7.8, 6.2, 4.8, 2.8],
            "seed": 11.8,
        },
        # Organic sweeping diagonal rear V-root rising cleanly from twisted waist (`0, 14, 104`) -> cradling crystal base (`0, 22, 148`)!
        {
            "ctrl_pts": [
                (-10.0, 15.0, 96.0), (-4.0, 21.0, 126.0), (0.0, 18.0, 148.0), (14.0, 34.0, 186.0), (28.0, 44.0, 238.0),
            ],
            "ctrl_radii": [6.2, 5.4, 4.8, 4.2, 2.8],
            "seed": 12.9,
        },
        # Subtle muscular collar roots hugging the ferrule top edge cleanly (lean, NOT a squat V-lump!)
        {
            "ctrl_pts": [(-22.0, 2.0, 71.0), (-22.5, -3.0, 82.0), (-15.0, -8.0, 106.0)],
            "ctrl_radii": [5.2, 4.8, 4.6],
            "seed": 14.1,
        },
        {
            "ctrl_pts": [(22.0, -2.0, 71.0), (22.5, 3.0, 82.0), (15.0, 8.0, 106.0)],
            "ctrl_radii": [5.2, 4.8, 4.6],
            "seed": 15.2,
        },
    ]

    roots = build_sdf_gnarled_root_cluster(
        strands,
        blend_k=5.2,
        edge_length=1.10,
        taubin_iters=0,
        bark_amp=0.25,
        bark_freq=5.5,
        z_clip_min=68.0,
        sharp_bark=True,
        trunk_core=(68.0, 114.0, 22.8, 13.8),  # Lean sinewy twisted waist seamlessly rising out of ferrule!
    )
    assert roots.num_tri() > 15_000, f"P1_V5_R17 roots collapsed: {roots.num_tri()} tris"
    # Full optical LED conduit running straight from ferrule base up through twisted waist into crystal seat!
    led_conduit = mf.Manifold.cylinder(76.0, 7.5, 7.5, 36).translate([0.0, 0.0, 62.0])
    roots = batch_diff(roots, [led_conduit])

    # Asymmetric stepped natural quartz seated cleanly INSIDE the front X-weave clasp (`Z = 148..298`)!
    c_raw = build_stepped_natural_quartz(radius=25.5, height=150.0, seed=7.3)
    crystal = c_raw.translate([0.0, 0.0, 148.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=7.8, bottom_cut_z=9.0).translate([0.0, 0.0, 148.0])

    combined = batch_union([roots, ferrule])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P1_V5_R17 has {len(major)} major islands!"
    return roots, ferrule, crystal, diffuser, strands


# ==============================================================================
# PROP 2 (V5_R17): MONOLITHIC OGEE PAGODA CORNICE + TRUE BOOLEAN-PIERCED GOTHIC APRON
#                  + HIGH-RELIEF 2-TIER OVERLAPPING LEAF-SHINGLE DOME + INWARD IVY
# ==============================================================================
def _build_monolithic_leaf_shingle_pagoda_r17(
    z_eaves: float = 186.0,
    z_apron_top: float = 208.0,
    z_apex: float = 252.0,
    r_eaves: float = 74.0,     # Trimmed from 84.5 -> 74.0 mm smooth rolled ogee pagoda (ZERO origami wing-tabs!)
    r_apron_bot: float = 62.5,
    r_apron_top: float = 58.0,
    r_apex: float = 10.2,
    n_sides: int = 6,
) -> mf.Manifold:
    """
    Combines V5_R16's winning TRUE Boolean-pierced Gothic apron fascia with:
      1. Thick rolled-lip smooth swept ogee pagoda cornice (`r_eaves = 74.0 mm`, ZERO origami wing-ears!)
      2. BOLD HIGH-RELIEF (`3.0 mm` castable!) 2-TIER OVERLAPPING ACANTHUS LEAF-SHINGLE BELL DOME
         with crisp sculpted tapered midribs & carved feather veins (ZERO bald dome, ZERO constant-width pipes!)
    """
    parts: List[mf.Manifold] = []
    sec = math.pi / n_sides

    # 1. THICK ROLLED-LIP CONTINUOUS OGEE PAGODA CORNICE (`r = 56 -> 74 mm`, smooth cast thickness — zero sharp paper tabs!)
    n_th_c = n_sides * 32
    ths_c = np.linspace(0.0, 2.0 * math.pi, n_th_c, endpoint=False)
    corner_p = (0.5 + 0.5 * np.cos(n_sides * ths_c)) ** 1.4
    face_ang = ((ths_c + sec) % (2.0 * sec)) - sec
    hex_r_scale = math.cos(sec) / np.maximum(0.5, np.cos(face_ang))

    # Thick rolled cast-bronze pagoda molding (generous `>= 4.0 mm` cast lip!)
    c_prof = [
        (0.00, -1.2), (0.30, -1.5), (0.72, -0.4), (0.96, 1.4),
        (1.00, 3.6), (0.92, 5.6), (0.58, 6.2), (0.20, 6.8), (0.00, 6.4),
    ]
    c_rings: List[np.ndarray] = []
    for rf, dz in c_prof:
        rr = 56.0 * hex_r_scale + (r_eaves - 56.0) * rf * (0.80 * hex_r_scale + 0.22 * corner_p)
        zz = z_eaves + dz + 6.4 * (rf ** 1.5) * corner_p
        c_rings.append(np.column_stack([rr * np.cos(ths_c), rr * np.sin(ths_c), zz]))
    parts.append(loft_closed_torus_rings(c_rings))

    # 2. SOLID BEVELED 6-SIDED CAST-BRONZE APRON WITH TRUE BOOLEAN-PIERCED GOTHIC LANCETS & TREFOILS (`>= 2.6 mm` printable webs!)
    apron_outer = build_revolved_profile([
        (r_apron_bot + 1.5, z_eaves + 2.5),
        (r_apron_bot, z_eaves + 5.2),
        (r_apron_top, z_apron_top - 2.0),
        (r_apron_top + 2.4, z_apron_top),
        (r_apron_top + 1.2, z_apron_top + 2.4),
        (r_apron_top - 4.8, z_apron_top + 2.4),
        (r_apron_top - 4.8, z_apron_top - 2.0),
        (r_apron_bot - 5.2, z_eaves + 5.2),
        (r_apron_bot - 5.2, z_eaves + 2.5),
    ], n_seg=n_sides)
    seam_cut = build_revolved_profile([
        (r_apron_top + 0.7, z_apron_top - 0.5), (r_apron_top + 3.5, z_apron_top - 0.5),
        (r_apron_top + 3.5, z_apron_top + 0.6), (r_apron_top + 0.7, z_apron_top + 0.6),
    ], n_seg=n_sides)
    pierce_cuts: List[mf.Manifold] = [seam_cut]
    z_mid_a = 0.5 * (z_eaves + 5.2 + z_apron_top - 2.0)
    # Bold Gothic pointed lancet + sturdy >= 3.2 mm flanking trefoil webs (zero fragile hairline mullions!)
    lancet_2d = [
        (-9.6, -5.4), (9.6, -5.4), (9.6, -0.4), (7.0, 3.0),
        (3.4, 5.4), (0.0, 7.0), (-3.4, 5.4), (-7.0, 3.0), (-9.6, -0.4),
    ]
    lancet_prism = mf.Manifold.extrude(mf.CrossSection([lancet_2d]), 28.0).translate([0.0, 0.0, -14.0])
    oculus_cyl = mf.Manifold.cylinder(28.0, 2.8, 2.8, 18).translate([0.0, 0.0, -14.0])
    sub_2d = [(-3.4, -5.2), (3.4, -5.2), (3.4, -0.4), (2.0, 2.4), (0.0, 4.0), (-2.0, 2.4), (-3.4, -0.4)]
    sub_prism = mf.Manifold.extrude(mf.CrossSection([sub_2d]), 28.0).translate([0.0, 0.0, -14.0])

    for k in range(n_sides):
        ang_m = 2.0 * math.pi * (k + 0.5) / n_sides
        deg_m = math.degrees(ang_m)
        r_face = 0.5 * (r_apron_bot + r_apron_top) * math.cos(sec)

        def _place_cut(mesh_xy: mf.Manifold, tan_off: float, z_off: float) -> mf.Manifold:
            m_rot = transform_manifold(mesh_xy, rx_deg=90.0, rz_deg=deg_m + 90.0)
            cx = r_face * math.cos(ang_m) - tan_off * math.sin(ang_m)
            cy = r_face * math.sin(ang_m) + tan_off * math.cos(ang_m)
            return m_rot.translate([cx, cy, z_mid_a + z_off])

        pierce_cuts.append(_place_cut(lancet_prism, 0.0, -0.2))
        pierce_cuts.append(_place_cut(sub_prism, -16.2, -0.4))
        pierce_cuts.append(_place_cut(sub_prism, +16.2, -0.4))
        pierce_cuts.append(_place_cut(oculus_cyl, -11.0, +4.2))
        pierce_cuts.append(_place_cut(oculus_cyl, +11.0, +4.2))

    parts.append(batch_diff(apron_outer, pierce_cuts))

    # Sculpted rolled corner buttress keels uniting pagoda corners seamlessly into dome spines!
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(build_forged_diamond_ribbon([
            (61.5 * ca, 61.5 * sa, z_eaves + 1.5),
            (73.2 * ca, 73.2 * sa, z_eaves + 8.8),
            (64.5 * ca, 64.5 * sa, z_eaves + 14.5),
            (58.8 * ca, 58.8 * sa, z_apron_top + 2.5),
        ], [6.2, 5.4, 5.0, 4.6], [5.6, 4.8, 4.4, 4.2], n_samples=18))

    # 3. SLEEK OGEE BELL DOME WITH BOLD HIGH-RELIEF (`3.0 mm`!) 2-TIER OVERLAPPING ACANTHUS LEAF SHINGLES!
    h_dome = z_apex - z_apron_top
    n_z, n_th = 48, n_sides * 48
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)
    face_u = (0.5 * n_sides * ths / math.pi) % 1.0
    d_mid = np.abs(face_u - 0.5) * 2.0

    def bell_r_scalar(u: float, th_val: float) -> float:
        # Sweeping Elven ogee pagoda bell profile (sleeker & less bulbous than umbrella dome!)
        r_b = r_apex + (r_apron_top - r_apex) * ((1.0 - u) ** 0.86) * (1.0 + 0.22 * math.sin(math.pi * (u ** 0.90)))
        hex_f = 0.5 + 0.5 * math.cos(n_sides * th_val)
        return r_b * (1.0 + 0.062 * ((1.0 - u) ** 1.15) * hex_f)

    def bell_z(u: float) -> float:
        return z_apron_top - 1.0 + (h_dome + 1.0) * u

    out_rings, in_rings = [], []
    for ui in us:
        u = float(ui)
        r_b = r_apex + (r_apron_top - r_apex) * ((1.0 - u) ** 0.86) * (1.0 + 0.22 * math.sin(math.pi * (u ** 0.90)))
        hex_f = 0.5 + 0.5 * np.cos(n_sides * ths)
        r_base = r_b * (1.0 + 0.062 * ((1.0 - u) ** 1.15) * hex_f)
        z_m = np.clip(u / 0.06, 0.0, 1.0) * np.clip((1.0 - u) / 0.06, 0.0, 1.0)

        # Tier 1: Bold primary leaf shingle (`3.2 mm` castable overlapping step!)
        leaf_w1 = np.clip(0.88 * (math.sin(math.pi * (max(0.01, u) ** 0.78)) ** 0.62) + 0.14 * (1.0 - u), 0.22, 0.88)
        sh1 = 1.0 / (1.0 + np.exp(18.0 * (d_mid - leaf_w1)))
        pillow1 = 3.1 * sh1 * (0.75 + 0.28 * np.sin(math.pi * np.clip(d_mid / np.maximum(0.15, leaf_w1), 0.0, 1.0)))

        # Tier 2: Crisp staggered lower overlapping acanthus shingle tier (`u = 0.0..0.52`, offset by 30° over corners!)
        face_u2 = (0.5 * n_sides * (ths + sec) / math.pi) % 1.0
        d_mid2 = np.abs(face_u2 - 0.5) * 2.0
        u2 = u / 0.52
        sh2 = (1.0 / (1.0 + np.exp(18.0 * (d_mid2 - 0.64 * max(0.0, 1.0 - 0.85 * u2))))) * np.clip((0.52 - u) / 0.06, 0.0, 1.0)
        pillow2 = 2.0 * sh2

        r_out = r_base + (pillow1 + pillow2) * z_m
        r_in = np.maximum(3.0, r_base - 3.6)
        zz = np.full_like(ths, bell_z(u))
        out_rings.append(np.column_stack([r_out * np.cos(ths), r_out * np.sin(ths), zz]))
        in_rings.append(np.column_stack([r_in * np.cos(ths), r_in * np.sin(ths), zz]))

    parts.append(loft_closed_torus_rings(out_rings + list(reversed(in_rings))))
    parts.append(mf.Manifold.cylinder(11.0, 13.5, 10.2, 32).translate([0.0, 0.0, z_apex - 8.0]))

    # High-relief crisply TAPERED carved leaf midribs, delicate feather veins (dying to 0.7 mm at leaf margin!),
    # & 6 architectural corner spines (restores V5_R15's +0.9 Blind A/B botanical clay crispness WITHOUT pipe-worms!)
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_n = 2.0 * math.pi * (k + 1) / n_sides
        ang_m = 0.5 * (ang + ang_n)
        ca, sa = math.cos(ang), math.sin(ang)

        # Architectural corner keel spine
        sp_pts, sp_w, sp_d = [], [], []
        for s in np.linspace(0.0, 1.0, 14):
            u = float(s)
            rb = bell_r_scalar(u, ang) + 1.6
            sp_pts.append((rb * ca, rb * sa, bell_z(u)))
            sp_w.append(4.4 - 1.7 * u)
            sp_d.append(4.0 - 1.5 * u)
        parts.append(build_forged_diamond_ribbon(sp_pts, sp_w, sp_d, n_samples=20))

        # Organically tapered central leaf midrib (`3.4 mm` at base -> razor-delicate `1.0 mm` at apex!)
        mid_pts, mid_w, mid_d = [], [], []
        for s in np.linspace(0.04, 0.94, 12):
            u = float(s)
            rb = bell_r_scalar(u, ang_m) + 3.4
            mid_pts.append((rb * math.cos(ang_m), rb * math.sin(ang_m), bell_z(u)))
            mid_w.append(3.4 * (1.0 - 0.68 * u))
            mid_d.append(2.8 * (1.0 - 0.65 * u))
        parts.append(build_forged_diamond_ribbon(mid_pts, mid_w, mid_d, n_samples=16))

        # 4 gracefully curved, strongly tapered botanical feather veins (`2.1 mm -> 0.75 mm` vanishing smoothly into leaf!)
        for v_idx, v_u in enumerate((0.16, 0.32, 0.48, 0.64)):
            span_a = sec * 0.68 * (math.sin(math.pi * (v_u ** 0.80)) ** 0.82)
            for sgn in (-1.0, 1.0):
                vp, vw, vd = [], [], []
                for f in np.linspace(0.0, 1.0, 8):
                    th_v = ang_m + sgn * span_a * (f ** 0.92)
                    u_v = min(0.93, v_u + (0.15 - 0.015 * v_idx) * (f ** 1.35))
                    rb = bell_r_scalar(u_v, th_v) + 2.8 - 0.6 * f
                    vp.append((rb * math.cos(th_v), rb * math.sin(th_v), bell_z(u_v)))
                    vw.append(2.1 * (1.0 - 0.64 * f))
                    vd.append(1.7 * (1.0 - 0.62 * f))
                parts.append(build_forged_diamond_ribbon(vp, vw, vd, n_samples=10))

    return batch_union(parts)


def build_p2_v5_r17() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    parts: List[mf.Manifold] = []
    n_sides = 6

    # 1. Turned Multi-Tiered Stepped Acorn-Spear Drop Finial ending in a SAFE `2.0 mm` printable bead tip!
    finial_bot = build_revolved_profile([
        (2.0, 0.0), (2.4, 2.2), (1.8, 4.4), (5.0, 17.0), (8.2, 28.5), (4.2, 33.5),
        (6.8, 36.5), (4.4, 39.4), (10.4, 43.2), (12.4, 47.0), (0.8, 47.0),
    ], n_seg=24)
    parts.append(finial_bot)
    parts.append(build_milgrain_beaded_ring(10.2, 43.4, 0.88, 28))

    # 2. Deep Hollow Sculpted 12-Petal Lotus Chalice + Anchored 6-Claw Crystal Bezel Seat!
    parts.append(_build_deep_hollow_lotus_chalice_r15(z_base=44.0, z_rim=86.0))
    bezel_cup = build_revolved_profile([
        (0.8, 47.0), (6.4, 47.0), (5.2, 58.0), (4.4, 82.0), (8.2, 93.0), (10.2, 97.0), (7.8, 97.0), (5.5, 91.0), (0.8, 86.0),
    ], n_seg=24)
    parts.append(bezel_cup)
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0 + math.pi / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(build_forged_diamond_ribbon([
            (7.5 * ca, 7.5 * sa, 92.0), (12.6 * ca, 12.6 * sa, 102.0), (15.0 * ca, 15.0 * sa, 111.0),
        ], [2.6, 2.2, 1.5], [2.4, 2.0, 1.4], n_samples=10))

    # 3. 6-Fold Forged Gothic Mullions + Cast Collar Joinery + Lush Forged-Ribbon Baroque Scrolls + INWARD-CURLING IVY!
    ivy_r17 = _build_printable_cupped_ivy_leaf_r16(length=12.4, width=11.4, thick=2.4)
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_next = 2.0 * math.pi * (k + 1) / n_sides
        ang_mid = 0.5 * (ang + ang_next)
        deg = math.degrees(ang)
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca

        # Broad cast forged-ribbon baroque double-scroll volutes smoothly gusseted into calyx (NO thin tacked wires!)
        s_baroque = [
            (19.0, 0.0, 50.0), (33.5, 0.0, 54.0), (42.0, 0.0, 67.0),
            (41.0, 0.0, 81.0), (33.8, 0.0, 86.0), (28.5, 0.0, 80.0), (30.5, 0.0, 73.0),
        ]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_baroque, [7.2, 6.2, 5.2, 4.4, 3.8, 3.2, 3.0], [5.8, 5.0, 4.4, 3.8, 3.2, 2.8, 2.6], n_samples=28),
            rz_deg=deg,
        ))
        s_fid = [(10.4, 0.0, 44.5), (18.5, 0.0, 41.0), (20.5, 0.0, 33.5), (14.8, 0.0, 30.5), (11.2, 0.0, 35.5)]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_fid, [5.0, 4.2, 3.6, 3.0, 2.8], [4.2, 3.6, 3.0, 2.6, 2.4], n_samples=18),
            rz_deg=deg,
        ))

        # Bold Load-Bearing Flared Forged-Diamond Gothic Mullion + Sculpted Cast Collar Bosses!
        rib_pts = [
            (27.0 * ca, 27.0 * sa, 76.0), (36.5 * ca, 36.5 * sa, 105.0),
            (46.5 * ca, 46.5 * sa, 138.0), (55.5 * ca, 55.5 * sa, 168.0), (62.2 * ca, 62.2 * sa, 189.0),
        ]
        parts.append(build_forged_diamond_ribbon(rib_pts, [7.8, 5.8, 5.0, 5.8, 8.0], [7.2, 5.4, 4.8, 5.6, 7.6], n_samples=34))
        parts.append(_build_cast_collar_boss((28.0 * ca, 28.0 * sa, 80.5), (0.31 * ca, 0.31 * sa, 0.95), r_collar=5.2, h_collar=6.6))
        parts.append(_build_cast_collar_boss((51.8 * ca, 51.8 * sa, 154.0), (0.31 * ca, 0.31 * sa, 0.95), r_collar=5.0, h_collar=6.4))
        parts.append(_build_cast_collar_boss((60.8 * ca, 60.8 * sa, 183.5), (0.32 * ca, 0.32 * sa, 0.95), r_collar=5.6, h_collar=6.4))

        # INWARD-CURLING ART NOUVEAU IVY FILIGREE SCROLLS tucked inside upper & lower window bay shoulders
        # (ZERO outward-sticking spiky thorn barbs! Every leaf & stem curls cleanly INTO the arched window plane!)
        for a_end, sgn_in in ((ang, 1.0), (ang_next, -1.0)):
            a_q = a_end + (ang_mid - a_end) * 0.42
            a_c = a_end + (ang_mid - a_end) * 0.76
            # Main pointed Gothic lancet arch
            parts.append(build_forged_diamond_ribbon([
                (51.8 * math.cos(a_end), 51.8 * math.sin(a_end), 154.0),
                (56.8 * math.cos(a_q), 56.8 * math.sin(a_q), 174.0),
                (58.5 * math.cos(a_c), 58.5 * math.sin(a_c), 182.5),
                (59.4 * math.cos(ang_mid), 59.4 * math.sin(ang_mid), 187.0),
            ], [4.6, 3.8, 3.4, 4.0], [4.2, 3.4, 3.0, 3.6], n_samples=20))
            # Graceful S-curved inward ivy tendril springing from the mullion into the lancet arch (anchored at BOTH ends!)
            a_t1 = a_end + (ang_mid - a_end) * 0.24
            a_t2 = a_end + (ang_mid - a_end) * 0.42
            parts.append(build_forged_diamond_ribbon([
                (45.5 * math.cos(a_end), 45.5 * math.sin(a_end), 135.0),
                (48.5 * math.cos(a_t1), 48.5 * math.sin(a_t1), 149.0),
                (52.5 * math.cos(a_t2), 52.5 * math.sin(a_t2), 162.0),
                (56.8 * math.cos(a_q), 56.8 * math.sin(a_q), 174.0),
            ], [3.2, 2.8, 2.5, 2.8], [3.0, 2.6, 2.3, 2.6], n_samples=16))
            # Cupped 3-lobed ivy leaf anchored DEAD-CENTER onto tendril node `(48.5, a_t1, 149.0)` (ZERO floating leaves!)
            p_lf = (48.5 * math.cos(a_t1), 48.5 * math.sin(a_t1), 149.0)
            t_in = (-math.sin(a_t1) * sgn_in * 0.78, math.cos(a_t1) * sgn_in * 0.78, 0.62)
            parts.append(place_leaf_along_tangent(ivy_r17, p_lf, t_in, roll_deg=12.0 * sgn_in))

        # Lower pointed calyx arch framing the hollow lotus bowl
        a_q1 = ang + (ang_next - ang) * 0.28
        a_q3 = ang + (ang_next - ang) * 0.72
        parts.append(build_forged_diamond_ribbon([
            (28.0 * math.cos(ang), 28.0 * math.sin(ang), 80.5),
            (32.8 * math.cos(a_q1), 32.8 * math.sin(a_q1), 91.5),
            (35.0 * math.cos(ang_mid), 35.0 * math.sin(ang_mid), 99.5),
            (32.8 * math.cos(a_q3), 32.8 * math.sin(a_q3), 91.5),
            (28.0 * math.cos(ang_next), 28.0 * math.sin(ang_next), 80.5),
        ], [3.8, 3.1, 2.9, 3.1, 3.8], [3.4, 2.7, 2.5, 2.7, 3.4], n_samples=18))

    # 4. MONOLITHIC OGEE PAGODA CORNICE + TRUE BOOLEAN-PIERCED GOTHIC APRON + HIGH-RELIEF 2-TIER LEAF-SHINGLE DOME!
    parts.append(_build_monolithic_leaf_shingle_pagoda_r17(
        z_eaves=186.0, z_apron_top=208.0, z_apex=252.0,
        r_eaves=74.0, r_apron_bot=62.5, r_apron_top=58.0, r_apex=10.2, n_sides=6,
    ))

    # 5. Turned Baluster Lotus-Urn Top Finial + Reinforced Pinned Eyelet Lug + Sturdy Hanging Bail Ring!
    parts.append(_build_symmetric_lotus_urn_finial(z_base=251.0))
    parts.append(build_revolved_profile([
        (4.6, 274.0), (5.8, 280.5), (4.4, 285.0), (3.4, 287.5),
    ], n_seg=24))
    parts.append(build_milgrain_beaded_ring(5.4, 280.5, 0.72, 20))
    bail = build_suspension_bail_ring(r_major=9.2, r_minor=2.35, z_center=293.5, n_major=64, n_minor=24)
    parts.append(bail)

    # 6. WIDER-SHOULDERED 5-TIER BRILLIANT PEAR-DROP BRIOLETTE MOON-CRYSTAL (`h = 82, r = 22.8`)
    #    VISIBLY CAPTURED BY BOTH SCULPTED 6-PETAL CROWN CAP + TAUT CHAIN AND LOWER 6-CLAW LOTUS BEZEL!
    c_raw = build_brilliant_briolette_teardrop(radius=22.8, height=82.0, n_sides=12)
    crystal = c_raw.translate([0.0, 0.0, 96.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=7.0, bottom_cut_z=6.0).translate([0.0, 0.0, 96.0])

    cap_parts = [build_revolved_profile([(0.8, 181.5), (5.0, 179.0), (8.8, 174.0), (7.0, 169.5), (0.8, 169.5)], n_seg=24)]
    cap_parts.append(build_milgrain_beaded_ring(8.2, 174.5, 0.76, 22))
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        cap_parts.append(build_forged_diamond_ribbon([
            (3.6 * ca, 3.6 * sa, 179.5), (8.4 * ca, 8.4 * sa, 173.5), (11.2 * ca, 11.2 * sa, 165.0),
        ], [2.8, 2.4, 1.6], [2.5, 2.2, 1.4], n_samples=10))
    parts.append(batch_union(cap_parts))
    parts.append(_build_elven_link_chain(z_top=248.0, z_bot=179.0, n_links=7))

    body = batch_union(parts)
    major = [x for x in body.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P2_V5_R17 has {len(major)} major islands!"
    return body, None, crystal, diffuser


# ==============================================================================
# PROP 3 (V5_R17): ULTIMATE WETA HOROLOGICAL ASTROLABE — FULL 8-SPOKE AIRY
#                  CROSSHAIR + PROUD STEPPED TRUNNIONS + CONTINUOUS 48-RUNE HALO
# ==============================================================================
def _build_dense_horological_halo_r17(r_mid: float = 92.0) -> mf.Manifold:
    """
    Massive Concept-scale `r = 92.0 mm`, heavy cast `21.2 mm` Z-depth outer runic bezel with:
      - **CONTINUOUS 48-slot deep V-chiseled Elder Futhark script (~88% angular fill, ZERO dead blank arcs!)**
      - **72 fine radial watchmaker degree graduation tick-notches** along outer bevel track
      - **36 softly domed hammered goldsmith rivets** along inner & outer raised lips!
    """
    ring = build_engraved_astral_ring(
        r_mid=r_mid, width_rad=16.6, thickness_y=21.2, bevel_mm=2.6,
        n_seg=240, engrave_runes=False, cardinal_bosses=0, outer_groove=True,
    )
    rune_cuts: List[mf.Manifold] = []
    # Dense 48-slot continuous rune procession (`7.5°` pitch -> tight, museum watchmaker fill right up to every bracket!)
    n_slots = 48
    for idx in range(n_slots):
        deg = (360.0 * idx) / n_slots
        d_card = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in (0, 90, 180, 270))
        d_diag = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in (45, 135, 225, 315))
        if d_card < 6.8 or d_diag < 4.2:
            continue
        th = math.radians(deg)
        rad_d = np.array([math.cos(th), 0.0, math.sin(th)])
        tan_d = np.array([-math.sin(th), 0.0, math.cos(th)])
        for ys in (-1.0, 1.0):
            n_out = np.array([0.0, ys, 0.0])
            fc = rad_d * r_mid + n_out * 10.25
            for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
                rune_cuts.append(_make_v_groove_bar_3d(
                    fc + tan_d * (u0 * 4.7) + rad_d * (v0 * 9.0),
                    fc + tan_d * (u1 * 4.7) + rad_d * (v1 * 9.0),
                    n_out, width_mm=1.75, depth_mm=2.55,
                ))
    # 72 crisp horological degree tick graduations notched around inner & outer bezel rims!
    for k in range(72):
        deg = 5.0 * k
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 3.5:
            continue
        th = math.radians(deg)
        rad_d = np.array([math.cos(th), 0.0, math.sin(th)])
        for ys in (-1.0, 1.0):
            n_out = np.array([0.0, ys, 0.0])
            for r0, r1 in ((r_mid + 5.8, r_mid + 7.6), (r_mid - 7.6, r_mid - 5.8)):
                rune_cuts.append(_make_v_groove_bar_3d(
                    rad_d * r0 + n_out * 10.75,
                    rad_d * r1 + n_out * 10.75,
                    n_out, width_mm=0.90, depth_mm=1.15,
                ))
    ring = batch_diff(ring, rune_cuts)

    studs: List[mf.Manifold] = []
    for k in range(36):
        deg = 10.0 * k
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 4.5:
            continue
        th = math.radians(deg)
        for rr_s in (r_mid - 7.0, r_mid + 7.0):
            for ys in (-1.0, 1.0):
                studs.append(mf.Manifold.sphere(0.96, 10).translate([rr_s * math.cos(th), ys * 10.55, rr_s * math.sin(th)]))
    return batch_union([ring, *studs])


def _build_bold_4pt_compass_spire_r17(z_base: float = 300.0, z_tip: float = 378.0, wing_span: float = 22.8) -> mf.Manifold:
    """
    Stout-necked, tall, hollow-ground **4-point pierced Gothic compass-star crossguard spire**
    (restores the Concept's unmistakable 4-way star silhouette WITH a stout collared neck base
    and durable `1.0 mm` tips — ZERO fragile pinched neck!).
    """
    h = z_tip - z_base
    z_cross = z_base + h * 0.25
    neck = build_revolved_profile([
        (9.6, z_base - 4.0), (11.8, z_base), (7.6, z_base + 4.8),
        (9.4, z_base + 8.6), (7.2, z_base + 12.6),
    ], n_seg=64)
    bead = build_milgrain_beaded_ring(9.4, z_base + 8.6, 0.90, 24)

    s_rings = []
    for u in np.linspace(0.0, 1.0, 20):
        zz = (z_base + 6.5) + (z_tip - z_base - 6.5) * u
        if u < 0.19:
            w = 6.0 + 5.6 * math.sin(0.5 * math.pi * (u / 0.19))
            t = 4.4 + 2.4 * math.sin(0.5 * math.pi * (u / 0.19))
        else:
            s = min(1.0, (u - 0.19) / 0.81)
            w = max(1.00, 11.6 * (max(0.0, 1.0 - s) ** 1.58))
            t = max(0.95, 6.8 * (max(0.0, 1.0 - s) ** 1.46))
        s_rings.append(np.array([
            (-w, 0.0, zz), (-w * 0.40, -t * 0.40, zz), (0.0, -t, zz), (w * 0.40, -t * 0.40, zz),
            (w, 0.0, zz), (w * 0.40, t * 0.40, zz), (0.0, t, zz), (-w * 0.40, t * 0.40, zz),
        ], dtype=np.float64))
    blade = loft_closed_rings(s_rings, cap_start=True, cap_end=True, end_center=np.array([0.0, 0.0, z_tip + 1.0]))

    wings = []
    for sx in (-1.0, 1.0):
        wr = []
        for u in np.linspace(0.0, 1.0, 14):
            xx = sx * wing_span * u
            zc_u = z_cross + 2.2 * (u ** 1.7)
            hz = max(1.00, 9.2 * (max(0.0, 1.0 - u) ** 1.68))
            ty = max(0.95, 5.4 * (max(0.0, 1.0 - u) ** 1.50))
            wr.append(np.array([
                (xx, -ty, zc_u), (xx, -ty * 0.40, zc_u + hz * 0.40), (xx, 0.0, zc_u + hz),
                (xx, ty * 0.40, zc_u + hz * 0.40), (xx, ty, zc_u),
                (xx, ty * 0.40, zc_u - hz * 0.40), (xx, 0.0, zc_u - hz), (xx, -ty * 0.40, zc_u - hz * 0.40),
            ], dtype=np.float64))
        wings.append(loft_closed_rings(wr, cap_start=True, cap_end=True, end_center=np.array([sx * (wing_span + 1.0), 0.0, z_cross + 2.4])))

    star = batch_union([neck, bead, blade, *wings])
    dia_2d = [(0.0, -5.2), (2.4, 0.0), (0.0, 9.0), (-2.4, 0.0)]
    cut = mf.Manifold.extrude(mf.CrossSection([dia_2d]), 28.0)
    cut = transform_manifold(cut, rx_deg=90.0, translate=(0.0, 14.0, z_cross + 1.2))
    return batch_diff(star, [cut])


def build_p3_v5_r17() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    z_c = 202.0
    r_outer_mid = 92.0
    r_gimbalA = 58.5     # Wide 24 mm airy void inside massive r=92 outer halo (ZERO choking Ring 1!)
    r_gimbalB = 47.0     # Crisp crossed inner gimbal with unmistakable proud stepped bearings!

    # 1. Refined Horological Octagonal Pedestal + 32 Watchmaker Dentils + Deeply Incised Drum Runes + Tall Concave Throat!
    ped_gold, ped_dark = _build_refined_horological_pedestal_r16(z0=0.0, z_drum_bot=34.0, z_drum_top=59.0, z_neck_top=102.0)
    gold_parts: List[mf.Manifold] = [ped_gold]
    dark_parts: List[mf.Manifold] = [ped_dark]

    # 2. HEAVY CAST-BRONZE (`11.2 mm` Y-depth!) CONCEPT-HUGGING SPLIT DOUBLE-RAIL LYRE HORNS (`±116 mm`)
    #    Blended smoothly into the `6:00` capital gusset with aligned `4:30/7:30` forged clevis struts!
    for sx in (-1.0, 1.0):
        arm_hi = [
            (sx * 11, 0, 96), (sx * 44, 0, 102), (sx * 79, 0, 127),
            (sx * 101, 0, 161), (sx * 108, 0, 192), (sx * 110, 0, 204), (sx * 116, 0, 208),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_hi, widths_xz=[6.2, 5.4, 4.6, 4.0, 3.4, 2.7, 2.1], thicknesses_y=[11.4, 10.2, 8.8, 7.6, 6.2, 5.0, 3.8], bevel_frac=0.30, n_samples=44))
        arm_lo = [
            (sx * 11, 0, 84), (sx * 48, 0, 90), (sx * 87, 0, 117),
            (sx * 110, 0, 155), (sx * 116, 0, 190), (sx * 115, 0, 203), (sx * 119, 0, 209),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_lo, widths_xz=[5.6, 4.8, 4.2, 3.6, 3.0, 2.4, 1.9], thicknesses_y=[9.8, 8.8, 7.6, 6.4, 5.2, 4.2, 3.2], bevel_frac=0.30, n_samples=44))
        for p_hi, p_lo in [
            ((sx * 44, 0, 102), (sx * 48, 0, 90)),
            ((sx * 79, 0, 127), (sx * 87, 0, 117)),
            ((sx * 101, 0, 161), (sx * 110, 0, 155)),
        ]:
            gold_parts.append(_build_turned_collared_spoke(p_hi, p_lo, r_rod=2.40))

        th_b = math.radians(-135.0 if sx < 0 else -45.0)
        p_ring_b = (r_outer_mid * math.cos(th_b), 0.0, z_c + r_outer_mid * math.sin(th_b))
        p_cradle_b = (114.0 * math.cos(th_b), 0.0, z_c + 114.0 * math.sin(th_b))
        gold_parts.append(_build_forked_clevis_bearing(np.asarray(p_ring_b), np.asarray(p_cradle_b), r_pin=2.80))

    # 3. Massive `r = 92 mm`, `21.2 mm` Heavy-Cast Continuous 48-Rune Outer Halo + Degree Ticks + Chevrons!
    gold_parts.append(_build_dense_horological_halo_r17(r_mid=r_outer_mid).translate([0.0, 0.0, z_c]))
    for deg_c in (0.0, 90.0, 180.0, 270.0):
        cg, cd = _build_tight_chevron_housing(r_outer_mid, deg_c)
        gold_parts.append(cg.scale([1.0, 1.22, 1.0]).translate([0.0, 0.0, z_c]))
        dark_parts.append(cd.scale([1.0, 1.22, 1.0]).translate([0.0, 0.0, z_c]))
    for deg_d in (45.0, 135.0, 225.0, 315.0):
        th = math.radians(deg_d)
        strap = mf.Manifold.cube([18.8, 23.6, 5.4], center=True)
        rivs = [mf.Manifold.sphere(1.45, 14).translate([xs * 4.5, ys * 11.7, 0.0]) for xs in (-1.0, 1.0) for ys in (-1.0, 1.0)]
        gold_parts.append(transform_manifold(batch_union([strap, *rivs]), ry_deg=-deg_d, translate=(r_outer_mid * math.cos(th), 0.0, z_c + r_outer_mid * math.sin(th))))
    # Muscular fluted `6:00` architectural stem uniting pedestal capital cleanly into 6 o'clock chevron!
    gold_parts.append(_build_turned_collared_spoke((0.0, 0.0, 98.0), (0.0, 0.0, z_c - r_outer_mid + 4.0), r_rod=6.2))

    # 4. ALL 8 FULL-LENGTH AIRY HOROLOGICAL SPOKES + PROUD STEPPED 2-AXIS ORTHOGONAL TRUNNION BEARINGS!
    #    ZERO truncated floating pins! ZERO choking Ring 1! Every ring & crystal apex 100% physically anchored!
    axA = np.array([math.cos(math.radians(45.0)), 0.0, math.sin(math.radians(45.0))])
    axB = np.array([math.cos(math.radians(135.0)), 0.0, math.sin(math.radians(135.0))])
    R_A = _rodrigues_matrix(axA, +38.0)
    R_B = _rodrigues_matrix(axB, -40.0)

    gA_raw = build_engraved_astral_ring(
        r_mid=r_gimbalA, width_rad=11.0, thickness_y=13.4, bevel_mm=1.8,
        n_seg=180, engrave_runes=True, n_runes=28, rune_depth=1.50, rune_width=1.55,
        cardinal_bosses=0, outer_groove=True,
    )
    gB_raw = build_engraved_astral_ring(
        r_mid=r_gimbalB, width_rad=10.2, thickness_y=12.4, bevel_mm=1.6,
        n_seg=164, engrave_runes=True, n_runes=24, rune_depth=1.45, rune_width=1.50,
        cardinal_bosses=0, outer_groove=True,
    )
    gold_parts.append(_transform_by_rot_matrix(gA_raw, R_A, translate=(0.0, 0.0, z_c)))
    dark_parts.append(_transform_by_rot_matrix(gB_raw, R_B, translate=(0.0, 0.0, z_c)))

    # (a) Exact 45° & 225° FULL Radial Spokes WITH PROUD STEPPED TRUNNION HOUSINGS -> Gimbal A (`r=58.5`)!
    for deg in (45.0, 225.0):
        th = math.radians(deg)
        u_dir = np.array([math.cos(th), 0.0, math.sin(th)])
        p_out = np.array([0.0, 0.0, z_c]) + (r_outer_mid - 6.0) * u_dir
        p_gA = np.array([0.0, 0.0, z_c]) + r_gimbalA * u_dir
        gold_parts.append(_build_proud_trunnion_housing(p_out, p_gA, r_axle=2.45, r_housing=7.0))

    # (b) Exact 135° & 315° FULL Radial Spokes WITH PROUD STEPPED TRUNNION HOUSINGS -> Gimbal B (`r=47.0`)!
    for deg in (135.0, 315.0):
        th = math.radians(deg)
        u_dir = np.array([math.cos(th), 0.0, math.sin(th)])
        p_out = np.array([0.0, 0.0, z_c]) + (r_outer_mid - 6.0) * u_dir
        p_gB = np.array([0.0, 0.0, z_c]) + r_gimbalB * u_dir
        gold_parts.append(_build_proud_trunnion_housing(p_out, p_gB, r_axle=2.35, r_housing=6.6))

    # (c) Exact 3:00 (0°) & 9:00 (180°) FULL Equatorial Radial Spokes WITH PROUD STEPPED BEARINGS -> Gimbal A!
    for sgn in (-1.0, 1.0):
        p_out_e = np.array([sgn * (r_outer_mid - 6.0), 0.0, z_c])
        v_loc = R_A.T @ np.array([sgn, 0.0, 0.0])
        v_xz = np.array([v_loc[0], 0.0, v_loc[2]])
        v_xz = v_xz / max(1e-12, float(np.linalg.norm(v_xz)))
        p_eqA = np.array([0.0, 0.0, z_c]) + R_A @ (r_gimbalA * v_xz)
        gold_parts.append(_build_proud_trunnion_housing(p_out_e, p_eqA, r_axle=2.40, r_housing=6.8))

    # (d) UNMISTAKABLE ORTHOGONAL CROSS-TRUNNION PIVOT BEARINGS (`Gimbal A <-> Gimbal B` along exact `nA × nB`)!
    nA = R_A @ np.array([0.0, 1.0, 0.0])
    nB = R_B @ np.array([0.0, 1.0, 0.0])
    u_int = np.cross(nA, nB)
    u_int = u_int / max(1e-12, float(np.linalg.norm(u_int)))
    for sgn in (-1.0, 1.0):
        p_onA = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalA * u_int
        p_onB = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalB * u_int
        gold_parts.append(_build_proud_trunnion_housing(p_onA, p_onB, r_axle=2.35, r_housing=6.2))

    # 5. DEEP ROYAL SAPPHIRE-AMETHYST BIPYRAMID (`h = 70.0, r = 17.6 mm`, rich multi-tiered crown/pavilion facets!)
    #    VISIBLY CAPTURED BY FULL 12:00/6:00 POLAR SHAFTS + SCULPTED 4-PRONG CROWN COLLETS + GIMBAL B BRACES!
    ths_c = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    c_rings = [
        np.column_stack([17.6 * 0.54 * np.cos(ths_c), 17.6 * 0.54 * np.sin(ths_c), np.full(8, 70.0 * 0.25)]),
        np.column_stack([17.6 * 1.00 * np.cos(ths_c), 17.6 * 1.00 * np.sin(ths_c), np.full(8, 70.0 * 0.53)]),
        np.column_stack([17.6 * 0.56 * np.cos(ths_c), 17.6 * 0.56 * np.sin(ths_c), np.full(8, 70.0 * 0.78)]),
    ]
    c_raw = loft_closed_rings(c_rings, cap_start=True, cap_end=True, start_center=np.array([0.0, 0.0, 0.0]), end_center=np.array([0.0, 0.0, 70.0]))
    crystal = c_raw.translate([0.0, 0.0, z_c - 35.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=4.6, bottom_cut_z=10.0).translate([0.0, 0.0, z_c - 35.0])

    # Sculpted 4-prong polar crown collets + FULL 12:00 / 6:00 straight horological polar shafts -> Outer Halo!
    gold_parts.append(_build_polar_crystal_collet(z_c - 35.5, point_down=False))
    gold_parts.append(_build_polar_crystal_collet(z_c + 35.5, point_down=True))
    gold_parts.append(_build_turned_collared_spoke((0.0, 0.0, z_c - r_outer_mid + 6.0), (0.0, 0.0, z_c - 32.0), r_rod=2.15))
    gold_parts.append(_build_turned_collared_spoke((0.0, 0.0, z_c + r_outer_mid - 6.0), (0.0, 0.0, z_c + 32.0), r_rod=2.15))
    # Proud stepped bearing collars locking polar shafts solidly into Gimbal B!
    for sgn in (-1.0, 1.0):
        v_loc = R_B.T @ np.array([0.0, 0.0, sgn])
        v_xz = np.array([v_loc[0], 0.0, v_loc[2]])
        v_xz = v_xz / max(1e-12, float(np.linalg.norm(v_xz)))
        p_polB = np.array([0.0, 0.0, z_c]) + R_B @ (r_gimbalB * v_xz)
        p_axis = np.array([0.0, 0.0, z_c + sgn * 46.5])
        gold_parts.append(_build_proud_trunnion_housing(p_polB, p_axis, r_axle=2.05, r_housing=4.8))

    # 6. Bold 4-Point Hollow-Ground Pierced Gothic Compass-Star Crossguard Spire (`Z = 300..378`, stout neck!)
    gold_parts.append(_build_bold_4pt_compass_spire_r17(z_base=z_c + r_outer_mid + 6.0, z_tip=378.0, wing_span=22.8))

    gold_m = batch_union(gold_parts)
    dark_m = batch_union(dark_parts)
    wire_cut = mf.Manifold.cylinder(76.0, 7.5, 7.5, 32).translate([0.0, 0.0, -2.0])
    gold_m = batch_diff(gold_m, [wire_cut])
    dark_m = batch_diff(dark_m, [wire_cut])
    combined = batch_union([gold_m, dark_m])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P3_V5_R17 has {len(major)} major islands!"
    return gold_m, dark_m, crystal, diffuser


BUILDERS_V5_R17 = {
    "P1_StaffHead": {
        "fn": build_p1_v5_r17,
        "hero_material": "bogwood_bronze",
        "collar_material": "antique_gold_bronze",
        "crystal_material": "emerald",
        "hero_az": -10.0,
        "led_mult": 0.105,  # Rich restrained cyan-emerald caustic bounce glazing dark charred bog-oak crevices!
        "split_angle_deg": 48.0,
        "sculpt_wood": True,
        "bevel_crystal_mm": 0.30,
    },
    "P2_ElvenLantern": {
        "fn": build_p2_v5_r17,
        "hero_material": "elven_champagne",
        "collar_material": "antique_gold_bronze",
        "crystal_material": "moon_blue",
        "hero_az": -6.0,
        "led_mult": 0.145,  # Vivid cool sapphire-ice caustic bounce across inner ribs, calyx bowl, & pierced pagoda soffit!
        "split_angle_deg": 38.0,
        "sculpt_wood": False,
        "bevel_crystal_mm": 0.24,
    },
    "P3_AstralScepter": {
        "fn": build_p3_v5_r17,
        "hero_material": "antique_gold_bronze",
        "collar_material": "dark_gunmetal",
        "crystal_material": "sapphire_violet",
        "hero_az": -8.0,
        "led_mult": 0.095,  # Restrained royal-violet caustic kiss on inner gimbal bevels (ZERO pastel wash on outer halo!)
        "split_angle_deg": 32.0,
        "sculpt_wood": False,
        "bevel_crystal_mm": 0.24,
    },
}
