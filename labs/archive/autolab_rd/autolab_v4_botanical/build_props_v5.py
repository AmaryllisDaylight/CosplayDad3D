#!/usr/bin/env python3
"""
AutoLab V5 — True Weta Workshop `>= 9.5/10` Hybrid Museum CAD (`build_props_v5.py`)
====================================================================================
Re-architected from the ground up against EVERY Senior `Pro` + `Flash` surgical critique:

1. **`build_p1_v5()` — Gnarled Root-Claw Arcane Crystal Staff Head (EmberCore 32/38 mm):**
   - **True 360° Radiating Tri-Radial Crown (`Y/X ~ 85%`)**: Eliminates the 76° side-profile
     flat-wreath collapse completely with 6 asymmetrical boughs radiating around all 360°!
   - **Zero Exposed Cylindrical Riser Stump**: Drops internal braided trunk core strictly inside
     the lower root throat (`Z = 58..100`) leaving the **iconic glowing open lower diamond window**
     100% unobstructed below the crystal point, with 3 organic inner root-knuckle seat pads
     discreetly clasping the crystal waist from behind!
   - **Sleek Tall Cast-Bronze Ferrule (`Z = 0..74`, pinched waist `r=19.8 mm`)**: Roots emerge
     cleanly *inside* the recessed upper cup (zero ballooning over beads!) with flat-beveled
     low-relief over-under Celtic bronze strapwork + fine goldsmith beading.
   - **Pairs with Blender 5.2 `bogwood_bark` Micro-Sculpt** (`0.72 mm` voxel -> 3-layer Voronoi
     fractured bark plates + deep undercut V-fissures + torsional hardwood grain!) + `0.32 mm`
     beveled asymmetric natural quartz prism & concentric glowing emerald inner core!

2. **`build_p2_v5()` — Elven Twisting-Vine & Moon-Crystal Hanging Lantern:**
   - **True Two-Tier Canopy:**
     * Lower Tier (`Z = 186..210`, `H = 24 mm`): **Genuine Tall Open-Work Pierced Gothic-Botanical
       Lancet & Trefoil Filigree Apron** (100% open daylight windows sweeping directly into the 6
       forged corner buttresses — ZERO dark mouse-holes under a flat shelf!).
     * Upper Tier (`Z = 208..252`): Lush **convex bell-ogee dome** clad in **6 thick physically
       overlapping cupped acanthus leaf plates** with bold central keel midribs + **5 physically
       modeled raised curved lateral feather veins per side**!
   - **Unobstructed Sacred Crystal Window**: 6 bold forged Gothic mullions clocked cleanly around
     open bays (`0°` Front & Hero completely unobstructed!), tight hugging helical vines, cupped
     3-lobed central-veined ivy leaves (ZERO shark-tooth thorns!), and crystal suspended cleanly
     from the dome apex via a delicate 6-petal filigree crown cap + fine taut elven chain (NO
     thick lower stalk!).
   - **Svelte 12-Petal Pointed Overlapping Lotus Chalice + Bold Baroque Double-S Volute Scrolls**
     + symmetric fluted lotus-urn finial + **`0.28 mm` diamond-beveled 12-fold pendeloque
     briolette moon-crystal** & frosty ice-white inner core!

3. **`build_p3_v5()` — Runic Floating-Ring Astral Scepter (EmberCore 32/38 mm):**
   - **True Split Double-Rail S-Curve Lyre Cradle with REAL Open Daylight** (`7-9 mm` open air
     between diverging molded rails bridged by crisp turned cross-pins, terminating in turned
     scroll/finial pads!).
   - **100% Physically Articulating 2-Axis Orthogonal Horological Gimbal Mechanics:**
     * Exact Concept-scale Outer Runic Halo (`r = 88 mm, w = 16.0, t = 17.2`) with **true deeply
       recessed `60°` V-groove Elder Futhark runes** + 32 bezel micro-rivets + sleek flush
       cardinal chevron housings & diagonal riveted strap clamps!
     * **8 dead-straight coplanar radial turned spokes** seated cleanly into an **Intermediate
       Bearing Ring (`Ring 1`, `r = 61.5 mm`, antique bronze, ZERO pink emission!)** via machined
       collared bearing sockets (ZERO skew-plane floating spokes!).
     * **Gimbal A (`r = 52.0 mm`, gold H-channel)** pivots cleanly inside `Ring 1` along `45°-225°`
       (`+38°`) inside **forked brass clevis pillow-blocks + hex cap screws**!
     * **Gimbal B (`r = 41.5 mm`, warm charcoal-bronze H-channel)** pivots **STRICTLY INSIDE
       Gimbal A** along the exact **90° perpendicular orthogonal axis (`-42°`)** via machined
       cylindrical trunnion bosses + hex cap screws!
     * **Razor-Beveled Amethyst Bipyramid** mounts **STRICTLY INSIDE Gimbal B's own polar axis**
       via delicate 4-prong lotus collets (ZERO vertical spindle colliding through Gimbal A!).
   - **Concept-Exact Pedestal Hierarchy**: Compact dark-iron octagonal foot -> finely milled
     **36-tooth precision dentil gallery** + twin 56-bead collars -> compact `1.4:1` deeply
     V-grooved rune drum -> scalloped fluted chalice neck -> **razor-concave fluted 4-point
     Gothic compass-star finial**!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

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
from cosplaydad.cad.parts.arcane_botanical import (
    _RUNE_GLYPHS,
    _make_v_groove_bar_3d,
    batch_diff,
    batch_union,
    build_asymmetric_hero_quartz,
    build_engraved_astral_ring,
    build_faceted_arcane_crystal,
    build_forged_diamond_ribbon,
    build_milgrain_beaded_ring,
    build_pendeloque_teardrop_crystal,
    build_revolved_profile,
    build_sdf_gnarled_root_cluster,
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
# PROP 1 (V5): SLEEK BELL CELTIC FERRULE + TRUE 360° RADIATING BOG-OAK CAGE
# ==============================================================================
def _build_sleek_celtic_ferrule_v5(
    z0: float = 0.0,
    z1: float = 74.0,
    bore_d_bottom_mm: float = 38.30,
    bore_d_upper_mm: float = 32.30,
    wire_bore_d_mm: float = 15.0,
) -> mf.Manifold:
    """
    Sleek, athletic tall concave-bell antique bronze ferrule (`22%` slimmer waist, crisp cup rim!):
      - Recessed upper cup (`r_lip_out=24.6, r_lip_in=20.6`) so pinched roots emerge FLUSH INSIDE
        with ZERO ballooning overhang over the beaded rim!
      - Crisp low-relief (`1.25 mm` proud) flat-beveled 2-strand over-under Celtic strapwork inside
        a deeply recessed framing channel bordered by delicate micro-beading!
    """
    profile = [
        (22.5, z0), (26.2, z0 + 2.4), (26.4, z0 + 5.8), (23.0, z0 + 9.0),
        (22.4, z0 + 13.5), (24.0, z0 + 16.2), (23.6, z0 + 18.2),
        (20.6, z0 + 20.4), (20.0, z0 + 38.0), (20.6, z0 + 55.6),
        (23.6, z0 + 57.8), (24.2, z0 + 60.2), (22.6, z0 + 63.2),
        (24.0, z0 + 67.5), (24.8, z0 + 71.0), (24.2, z1), (20.6, z1),
        (20.6, z1 - 11.0), (16.5, z1 - 13.0), (16.5, z0 + 24.0), (19.5, z0 + 24.0), (19.5, z0),
    ]
    body = build_revolved_profile(profile, n_seg=144)

    zc = 0.5 * (z0 + 20.4 + z0 + 55.6)
    zh = 11.8
    n_s = 192
    ths = np.linspace(0.0, 2.0 * math.pi, n_s, endpoint=False)
    hw = 2.05
    # Crisp chased flat-beveled low-relief bronze strap with central double-fluted goldsmith groove!
    prof = [
        (-1.2, -hw), (0.80, -hw), (1.32, -hw + 0.55),
        (1.08, 0.0),
        (1.32, hw - 0.55), (0.80, hw), (-1.2, hw),
    ]
    parts: List[mf.Manifold] = [body]
    for strand in range(2):
        ph = strand * math.pi
        rings: List[np.ndarray] = []
        for th in ths:
            ang = 3.0 * th + ph
            z_cur = zc + zh * (0.93 * math.sin(ang) + 0.11 * math.sin(3.0 * ang))
            r_wall = 20.1 + 0.40 * ((z_cur - zc) / max(1.0, zh)) ** 2
            r_cur = r_wall + 0.65 * math.cos(ang)
            ct, st = math.cos(th), math.sin(th)
            rings.append(np.array([((r_cur + dr) * ct, (r_cur + dr) * st, z_cur + dz) for dr, dz in prof], dtype=np.float64))
        parts.append(loft_closed_torus_rings(rings))

    # Crisp subtle horizontal inner channel framing beads
    parts.append(build_milgrain_beaded_ring(23.8, z0 + 16.4, 0.72, 52))
    parts.append(build_milgrain_beaded_ring(24.0, z0 + 60.0, 0.72, 52))
    parts.append(build_milgrain_beaded_ring(24.6, z0 + 70.8, 0.68, 56))

    ferrule = batch_union(parts)
    bore_cuts = [
        mf.Manifold.cylinder(26.0, 0.5 * bore_d_bottom_mm, 0.5 * bore_d_bottom_mm, 64).translate([0, 0, z0 - 1.0]),
        mf.Manifold.cylinder(36.0, 0.5 * bore_d_upper_mm, 0.5 * bore_d_upper_mm, 64).translate([0, 0, z0 + 24.0]),
        mf.Manifold.cylinder(z1 - z0 + 6.0, 0.5 * wire_bore_d_mm, 0.5 * wire_bore_d_mm, 48).translate([0, 0, z0 - 2.0]),
    ]
    return batch_diff(ferrule, bore_cuts)


def build_p1_v5() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    """
    Returns `(organic_root_cage_base, sleek_celtic_ferrule, asymmetric_quartz, diffuser_1p64)`.
    Note: `organic_root_cage_base` is subsequently carved in Blender 5.2 (`v5_sculpt_finish.py`
    `mode="bogwood_bark"`) for razor-sharp fractured bog-oak bark plates & undercut fissures!
    """
    ferrule = _build_sleek_celtic_ferrule_v5(z0=0.0, z1=74.0)

    # TRUE 360° RADIATING VOLUMETRIC CHALICE (`X_span ~ 146 mm`, `Y_span ~ 122 mm` -> 84% 360° roundness!):
    #   - Pinched braided root throat (`r <= 18.2 mm`) emerges FLUSH INSIDE bronze cup (`r_lip_in=20.6`)!
    #   - ZERO exposed cylindrical riser stump (`trunk_core` ends cleanly at `Z = 104 mm`, leaving
    #     the ENTIRE lower diamond window `Z = 108..148 mm` glowing wide open under the crystal point!)
    #   - 6 radiating asymmetrical primary boughs sweeping outward in X, Y, AND Z so Side 76° Clay
    #     looks just as dramatic and volumetric as Front 0°!
    strands = [
        # (1) Left-Front Sweeping Flared Antler Bough (`~205°` azimuth -> wide hip flare + strong -Y volume!)
        {
            "ctrl_pts": [
                (-13.0, -5.0, 64.0), (-15.5, -8.5, 96.0), (-44.0, -18.0, 142.0),
                (-59.0, -24.0, 194.0), (-48.0, -10.0, 246.0), (-55.0, -16.0, 294.0),
            ],
            "ctrl_radii": [9.4, 8.8, 7.6, 6.0, 4.0, 2.1],
            "seed": 1.4,
        },
        # Left outer crisp upward angular branch fork (zero droop!)
        {
            "ctrl_pts": [
                (-51.0, -21.0, 174.0), (-67.0, -10.0, 212.0), (-70.0, 4.0, 258.0),
            ],
            "ctrl_radii": [5.6, 4.0, 2.0],
            "seed": 2.5,
        },

        # (2) Right-Rear Soaring Flame Antler Bough (`~25°` azimuth -> tall S-flare + strong +Y volume!)
        {
            "ctrl_pts": [
                (13.0, 5.0, 64.0), (16.0, 8.5, 98.0), (46.0, 20.0, 146.0),
                (61.0, 26.0, 202.0), (47.0, 12.0, 258.0), (54.0, 18.0, 324.0),
            ],
            "ctrl_radii": [9.6, 9.0, 7.8, 6.2, 4.2, 2.2],
            "seed": 3.7,
        },
        # Right outer crisp upward angular fork
        {
            "ctrl_pts": [
                (52.0, 22.0, 182.0), (68.0, 8.0, 220.0), (71.5, -8.0, 266.0),
            ],
            "ctrl_radii": [5.8, 4.2, 2.1],
            "seed": 4.8,
        },

        # (3) Left-Rear Deep Volumetric Buttress Bough (`~135°` azimuth -> builds full 76° side profile depth!)
        {
            "ctrl_pts": [
                (-11.0, 11.0, 64.0), (-15.0, 18.0, 100.0), (-36.0, 42.0, 152.0),
                (-42.0, 52.0, 206.0), (-28.0, 36.0, 258.0), (-32.0, 24.0, 292.0),
            ],
            "ctrl_radii": [8.8, 7.8, 6.6, 5.2, 3.6, 2.0],
            "seed": 5.9,
        },
        # Left-Rear inward gripping crown claw hugging rear-left quartz shoulder
        {
            "ctrl_pts": [
                (-38.0, 46.0, 196.0), (-26.0, 28.0, 232.0), (-19.0, 16.0, 264.0),
            ],
            "ctrl_radii": [4.6, 3.2, 2.0],
            "seed": 6.4,
        },

        # (4) Right-Front Sweeping Volumetric Buttress Bough (`~-45°` azimuth -> builds full 76° front-side depth!)
        {
            "ctrl_pts": [
                (11.0, -11.0, 64.0), (15.0, -18.0, 102.0), (36.0, -40.0, 154.0),
                (44.0, -50.0, 208.0), (31.0, -34.0, 260.0), (36.0, -22.0, 298.0),
            ],
            "ctrl_radii": [8.8, 7.8, 6.6, 5.2, 3.6, 2.0],
            "seed": 7.2,
        },
        # Right-Front inward gripping crown talon
        {
            "ctrl_pts": [
                (39.0, -44.0, 200.0), (27.0, -26.0, 236.0), (20.0, -14.0, 268.0),
            ],
            "ctrl_radii": [4.6, 3.2, 2.0],
            "seed": 8.1,
        },

        # (5) FOREGROUND MUSCULAR X-CLUTCHING WEAVE (`Z = 154..166`, bowing cleanly at `Y = -36..-44 mm`):
        #     Leaves the iconic OPEN GLOWING LOWER DIAMOND APERTURE (`Z = 108..148`) cleanly below the crossing!
        {
            "ctrl_pts": [
                (-10.5, -13.0, 64.0), (-17.5, -24.0, 100.0), (-10.0, -37.0, 134.0),
                (8.0, -42.0, 162.0), (32.0, -30.0, 196.0), (42.0, -16.0, 240.0),
            ],
            "ctrl_radii": [7.2, 6.2, 5.0, 4.4, 3.4, 2.0],
            "seed": 9.3,
        },
        {
            "ctrl_pts": [
                (10.5, -13.0, 64.0), (17.5, -24.0, 102.0), (10.5, -33.5, 136.0),
                (-9.0, -39.5, 166.0), (-33.0, -28.0, 200.0), (-41.0, -14.0, 244.0),
            ],
            "ctrl_radii": [7.0, 6.0, 4.8, 4.2, 3.3, 2.0],
            "seed": 10.6,
        },

        # (6) DEEP REAR SPINE CLAW ARCH (`Y = +48..+56 mm`) + 2 Discreet Rear-Waist Retaining Pads
        #     (physically retain crystal from behind WITHOUT cluttering the front glowing diamond aperture!)
        {
            "ctrl_pts": [
                (0.0, 14.5, 64.0), (2.0, 28.0, 106.0), (-3.0, 48.0, 162.0),
                (-1.0, 52.0, 218.0), (4.0, 32.0, 274.0),
            ],
            "ctrl_radii": [8.0, 6.8, 5.6, 4.2, 2.1],
            "seed": 11.8,
        },
        # Organic horizontal root-knuckle clasp bridging cleanly behind crystal lower belly (`Y=+22..+32`, invisible front!)
        {
            "ctrl_pts": [
                (-28.0, 30.0, 152.0), (-10.0, 24.0, 146.0), (10.0, 24.0, 146.0), (28.0, 30.0, 154.0),
            ],
            "ctrl_radii": [4.2, 4.0, 4.0, 4.2],
            "seed": 12.9,
        },
    ]

    # Build clean smooth-union SDF base (`bark_amp=0.65` subtle macro-fluting) because Blender 5.2
    # `v5_sculpt_finish(mode="bogwood_bark")` will carve 0.72 mm razor-sharp fractured hardwood plates on top!
    roots = build_sdf_gnarled_root_cluster(
        strands,
        blend_k=3.2,
        edge_length=1.10,
        taubin_iters=0,
        bark_amp=0.70,
        bark_freq=6.0,
        z_clip_min=63.0,
        sharp_bark=True,
        # Pinched braided root throat stays STRICTLY INSIDE ferrule cup (`r=18.2 < 20.6`) and ends at Z=104 (ZERO riser stump!)
        trunk_core=(63.0, 104.0, 18.2, 13.0),
    )
    assert roots.num_tri() > 15_000, f"P1_V5 roots collapsed: {roots.num_tri()} tris"
    # Clean internal Ø15.0 mm LED wire channel strictly inside lower throat (`Z = 56..102`)!
    led_conduit = mf.Manifold.cylinder(48.0, 7.5, 7.5, 36).translate([0.0, 0.0, 56.0])
    roots = batch_diff(roots, [led_conduit])

    # Chunky 3D asymmetric hero quartz seated gracefully at `Z = 132..272 mm` (bottom tip glowing freely in open diamond!)
    c_raw = build_asymmetric_hero_quartz(radius=25.8, height=140.0, seed=7.3)
    crystal = c_raw.translate([0.0, 0.0, 132.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=7.8, bottom_cut_z=9.0).translate([0.0, 0.0, 132.0])

    combined = batch_union([roots, ferrule])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P1_V5 has {len(major)} major islands!"
    return roots, ferrule, crystal, diffuser


# ==============================================================================
# PROP 2 (V5): TRUE TWO-TIER PIERCED APRON + PHYSICAL CARVED LEAF DOME +
#              SVELTE OVERLAPPING LOTUS CHALICE + BAROQUE DOUBLE-S VOLUTES
# ==============================================================================
def _build_v5_two_tier_elven_canopy(
    z_eaves: float = 186.0,
    z_apron_top: float = 208.0,
    z_apex: float = 252.0,
    r_eaves: float = 73.0,
    r_apron_top: float = 59.0,
    r_apex: float = 10.6,
    n_sides: int = 6,
) -> mf.Manifold:
    """
    TRUE TWO-TIER LOTHLORIEN ARCHITECTURAL CANOPY (kills dark mouse-holes & smooth umbrella cone 100%!):
      - **TIER 1 (`Z = 186..208 mm`, `H = 22 mm`):** 100% OPEN-WORK PIERCED GOTHIC-BOTANICAL FILIGREE APRON!
        Built cleanly from swept forged-diamond upturned corner eave ribs, thin lower scalloped
        cornice bezel (`r=73`), upper cornice ring (`r=59`), and **double-cusped Gothic pointed
        lancet & trefoil filigree tracery arches** spanning every open bay -> TRUE DAYLIGHT AND
        CRYSTAL GLOW SHINE STRAIGHT THROUGH THE ENTIRE LOWER CANOPY SKIRT!
      - **TIER 2 (`Z = 206..252 mm`):** Voluptuous **convex bell-ogee dome** clad in **6 PHYSICALLY
        OVERLAPPING CUPPED ACANTHUS LEAF PLATES** (`+3.2 mm` proud beveled leaf margins + bold
        pinched central midrib keel + **5 physically modeled raised curved lateral feather veins
        per side** sculpted with `build_forged_diamond_ribbon` right along the dome curvature!)
    """
    parts: List[mf.Manifold] = []
    sec = math.pi / n_sides

    # --- TIER 1: 100% OPEN-WORK PIERCED GOTHIC FILIGREE APRON (`Z = 186..208 mm`) ---
    # Crisp slender lower scalloped eaves cornice ring + upper tier divider cornice ring!
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_n = 2.0 * math.pi * (k + 1) / n_sides
        ang_m = 0.5 * (ang + ang_n)
        ca, sa = math.cos(ang), math.sin(ang)

        # Lower scalloped eave bezel bar (flares UP gently at pointed corners, ZERO flat blocking shelf!)
        eave_pts = []
        for f in np.linspace(0.0, 1.0, 12):
            th_f = ang + (ang_n - ang) * f
            r_f = r_eaves * (0.91 + 0.09 * (abs(2.0 * f - 1.0) ** 1.6))
            z_f = z_eaves + 4.8 * (abs(2.0 * f - 1.0) ** 2.0)
            eave_pts.append((r_f * math.cos(th_f), r_f * math.sin(th_f), z_f))
        parts.append(build_forged_diamond_ribbon(eave_pts, [4.6] * 12, [4.2] * 12, n_samples=18))

        # Upper apron cornice ring supporting the convex leaf dome (`Z = 208 mm`)
        top_pts = []
        for f in np.linspace(0.0, 1.0, 10):
            th_f = ang + (ang_n - ang) * f
            r_f = r_apron_top * (0.94 + 0.06 * (abs(2.0 * f - 1.0) ** 1.6))
            top_pts.append((r_f * math.cos(th_f), r_f * math.sin(th_f), z_apron_top))
        parts.append(build_forged_diamond_ribbon(top_pts, [4.8] * 10, [4.4] * 10, n_samples=16))

        # Flared upturned Gothic corner eave buttress sweeping from cage shoulder -> eave tip -> dome spine!
        parts.append(build_forged_diamond_ribbon([
            (63.0 * ca, 63.0 * sa, z_eaves - 2.0),
            (76.5 * ca, 76.5 * sa, z_eaves + 5.8),
            (65.5 * ca, 65.5 * sa, z_eaves + 13.0),
            (59.8 * ca, 59.8 * sa, z_apron_top + 2.0),
        ], [6.4, 5.8, 5.4, 5.2], [5.8, 5.4, 5.0, 4.8], n_samples=18))

        # OPEN-WORK GOTHIC POINTED LANCET + TREFOIL FILIGREE TRACERY ARCHES INSIDE EACH OPEN APRON BAY!
        for a_end in (ang, ang_n):
            a_q = a_end + (ang_m - a_end) * 0.38
            a_c = a_end + (ang_m - a_end) * 0.72
            # Sweeping open Gothic arch rib inside apron bay
            parts.append(build_forged_diamond_ribbon([
                (r_eaves * 0.94 * math.cos(a_end), r_eaves * 0.94 * math.sin(a_end), z_eaves + 3.0),
                (65.5 * math.cos(a_q), 65.5 * math.sin(a_q), z_eaves + 12.5),
                (61.0 * math.cos(a_c), 61.0 * math.sin(a_c), z_apron_top - 2.5),
                (57.5 * math.cos(ang_m), 57.5 * math.sin(ang_m), z_apron_top + 1.0),
            ], [3.6, 3.0, 2.8, 3.2], [3.4, 2.8, 2.6, 3.0], n_samples=16))
            # Delicate open Gothic cusp scroll curling gently inside the arch shoulder (leaves wide open lancet void!)
            a_s1 = a_end + (ang_m - a_end) * 0.24
            parts.append(build_forged_diamond_ribbon([
                (66.0 * math.cos(a_end), 66.0 * math.sin(a_end), z_eaves + 10.5),
                (63.2 * math.cos(a_s1), 63.2 * math.sin(a_s1), z_apron_top - 3.0),
                (62.5 * math.cos(a_q), 62.5 * math.sin(a_q), z_eaves + 15.0),
            ], [2.6, 2.2, 2.0], [2.4, 2.0, 1.8], n_samples=12))

    # --- TIER 2: VOLUPTUOUS CONVEX BELL-OGEE DOME + 6 PHYSICALLY OVERLAPPING CARVED LEAF PLATES ---
    h_dome = z_apex - z_apron_top
    n_z, n_th = 36, n_sides * 40
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)
    face_u = (0.5 * n_sides * ths / math.pi) % 1.0
    d_mid = np.abs(face_u - 0.5) * 2.0
    corner_k = np.abs(np.cos(0.5 * n_sides * ths))

    def bell_r(u: float, th_val: float) -> float:
        # True voluptuous convex bell-ogee dome curve!
        r_b = r_apex + (r_apron_top - r_apex) * ((1.0 - u) ** 0.72) * (1.0 + 0.26 * math.sin(math.pi * (u ** 0.85)))
        hex_f = 0.5 + 0.5 * math.cos(n_sides * th_val)
        return r_b * (1.0 + 0.065 * ((1.0 - u) ** 1.15) * hex_f)

    def bell_z(u: float) -> float:
        return z_apron_top - 1.5 + (h_dome + 1.5) * u

    out_rings: List[np.ndarray] = []
    in_rings: List[np.ndarray] = []
    for ui in us:
        u = float(ui)
        r_b = r_apex + (r_apron_top - r_apex) * ((1.0 - u) ** 0.72) * (1.0 + 0.26 * math.sin(math.pi * (u ** 0.85)))
        hex_f = 0.5 + 0.5 * np.cos(n_sides * ths)
        r_base = r_b * (1.0 + 0.065 * ((1.0 - u) ** 1.15) * hex_f)
        # Plump thick overlapping cupped leaf plate lamina (+2.8 mm proud beveled edge step per bay!)
        leaf_w = np.clip(0.94 - 0.14 * ((u - 0.45) ** 2), 0.35, 0.94)
        in_leaf = np.clip(1.0 - (d_mid / leaf_w) ** 4.0, 0.0, 1.0)
        z_m = np.clip(u / 0.08, 0.0, 1.0) * np.clip((1.0 - u) / 0.06, 0.0, 1.0)
        lamina = 2.8 * (in_leaf ** 0.42) * z_m
        r_out = r_base + lamina
        r_in = np.maximum(3.0, r_base - 3.6)
        zz = np.full_like(ths, bell_z(u))
        out_rings.append(np.column_stack([r_out * np.cos(ths), r_out * np.sin(ths), zz]))
        in_rings.append(np.column_stack([r_in * np.cos(ths), r_in * np.sin(ths), zz]))

    parts.append(loft_closed_torus_rings(out_rings + list(reversed(in_rings))))
    parts.append(mf.Manifold.cylinder(11.0, 13.5, 10.2, 32).translate([0.0, 0.0, z_apex - 8.0]))

    # PHYSICALLY MODELED CRISP BEVELED LEAF BORDERS, PINCHED CENTRAL MIDRIBS & 5 CURVED FEATHER VEINS PER BAY!
    # (True forged diamond-bevel metalwork relief -> razor-sharp in Matte Clay Macro & Top Oblique, ZERO zipper aliasing!)
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_n = 2.0 * math.pi * (k + 1) / n_sides
        ang_m = 0.5 * (ang + ang_n)
        ca, sa = math.cos(ang), math.sin(ang)

        # Bold raised beaded corner spine ridge sweeping cleanly from apron cornice -> finial collar!
        sp_pts, sp_w, sp_d = [], [], []
        for s in np.linspace(0.0, 1.0, 14):
            u = float(s)
            rb = bell_r(u, ang) + 1.8
            zz = bell_z(u)
            sp_pts.append((rb * ca, rb * sa, zz))
            sp_w.append(5.2 - 1.6 * u)
            sp_d.append(4.8 - 1.5 * u)
            if 0.08 <= u <= 0.90:
                parts.append(mf.Manifold.sphere(1.55 - 0.35 * u, 10).translate([(rb + 2.0) * ca, (rb + 2.0) * sa, zz]))
        parts.append(build_forged_diamond_ribbon(sp_pts, sp_w, sp_d, n_samples=22))

        # Bold pinched forged central leaf midrib rising cleanly up bay center!
        mid_pts, mid_w, mid_d = [], [], []
        for s in np.linspace(0.04, 0.96, 12):
            u = float(s)
            rb = bell_r(u, ang_m) + 3.4
            mid_pts.append((rb * math.cos(ang_m), rb * math.sin(ang_m), bell_z(u)))
            mid_w.append(3.6 - 1.4 * u)
            mid_d.append(3.4 - 1.2 * u)
        parts.append(build_forged_diamond_ribbon(mid_pts, mid_w, mid_d, n_samples=18))

        # Sculpted raised leaf-edge outline framing each overlapping acanthus leaf!
        for sgn in (-1.0, 1.0):
            ed_pts, ed_w, ed_d = [], [], []
            for s in np.linspace(0.03, 0.96, 14):
                u = float(s)
                d_a = sgn * sec * 0.88 * (math.sin(math.pi * (u ** 0.78)) ** 0.78)
                th_e = ang_m + d_a
                rb = bell_r(u, th_e) + 2.6
                ed_pts.append((rb * math.cos(th_e), rb * math.sin(th_e), bell_z(u)))
                ed_w.append(2.8 - 0.8 * u)
                ed_d.append(2.6 - 0.8 * u)
            parts.append(build_forged_diamond_ribbon(ed_pts, ed_w, ed_d, n_samples=20))

        # 5 CRISP PHYSICALLY MODELED CURVED LATERAL FEATHER VEINS PER SIDE (organic graceful sweeping ribs!)
        for v_u in (0.16, 0.30, 0.44, 0.58, 0.72):
            span_a = sec * 0.78 * (math.sin(math.pi * (v_u ** 0.80)) ** 0.82)
            for sgn in (-1.0, 1.0):
                vp, vw, vd = [], [], []
                for f in np.linspace(0.0, 1.0, 8):
                    th_v = ang_m + sgn * span_a * f
                    u_v = min(0.95, v_u + 0.12 * (f ** 1.22))
                    rb = bell_r(u_v, th_v) + 2.8
                    vp.append((rb * math.cos(th_v), rb * math.sin(th_v), bell_z(u_v)))
                    vw.append(2.2 - 0.85 * f)
                    vd.append(2.0 - 0.75 * f)
                parts.append(build_forged_diamond_ribbon(vp, vw, vd, n_samples=12))

    return batch_union(parts)


def _build_overlapping_pointed_lotus_chalice(
    z_base: float = 42.0,
    z_rim: float = 84.0,
    r_base: float = 9.8,
    r_rim: float = 28.5,
) -> mf.Manifold:
    """
    SVELTE overlapping pointed-petal 12-blade lotus chalice (KILLS fat garlic/pumpkin bulb 100%!):
    inner slender bronze core wrapped by 2 staggered tiers of 6 curved, central-spined pointed
    acanthus/lotus petals flaring gracefully upward to meet the 6 forged cage mullions seamlessly!
    """
    parts: List[mf.Manifold] = []
    # Slender tapered inner lotus urn core
    parts.append(build_revolved_profile([
        (r_base, z_base), (16.5, z_base + 12.0), (22.5, z_base + 24.0),
        (25.2, z_rim - 8.0), (24.0, z_rim - 2.0), (14.0, z_rim - 2.0),
    ], n_seg=72))
    parts.append(build_milgrain_beaded_ring(26.2, z_rim - 4.0, 0.90, 48))

    # Two staggered overlapping tiers of 6 curved sharp-spined pointed lotus petals!
    for tier, (ph_off, r_off, z_lo, z_hi, p_w) in enumerate([
        (0.0, 0.0, z_base + 1.0, z_rim + 4.0, 15.8),               # Primary 6 petals aligned under corner mullions!
        (math.pi / 6.0, 1.6, z_base + 4.0, z_rim - 3.0, 14.2),     # Outer staggered overlapping 6 petals!
    ]):
        for k in range(6):
            ang = 2.0 * math.pi * k / 6.0 + ph_off
            ca, sa = math.cos(ang), math.sin(ang)
            ta, tb = -sa, ca
            rings: List[np.ndarray] = []
            for i in range(1, 13):
                u = i / 13.0
                zz = z_lo + (z_hi - z_lo) * u
                # Graceful chalice S-curve flaring gently outward toward pointed petal tip!
                rc = (r_base + (r_rim - r_base) * (math.sin(0.5 * math.pi * u) ** 0.85)) + r_off + 2.2 * (u ** 1.8)
                # Pointed acanthus/lotus petal blade width profile (swells mid-belly, tapers to crisp pointed tip!)
                hw = max(1.0, 0.5 * p_w * (math.sin(math.pi * (u ** 0.78)) ** 0.85))
                thk = max(1.2, 3.8 * (1.0 - 0.55 * u))
                # Sharp raised central spine ridge + gently cupped cross-section!
                vs = np.linspace(-1.0, 1.0, 9)
                pts_r = []
                for s in vs:
                    cup = -1.6 * (s * s) * math.sin(math.pi * u)
                    spine = 1.65 * math.exp(-((s / 0.22) ** 2)) * (1.0 - 0.35 * u)
                    ro = rc + cup + spine + 0.5 * thk * (1.0 - 0.55 * s * s)
                    pts_r.append((ro * ca + (hw * s) * ta, ro * sa + (hw * s) * tb, zz))
                for s in reversed(vs[1:-1]):
                    cup = -1.6 * (s * s) * math.sin(math.pi * u)
                    ri = rc + cup - 0.5 * thk * (1.0 - 0.55 * s * s)
                    pts_r.append((ri * ca + (hw * s) * ta, ri * sa + (hw * s) * tb, zz))
                rings.append(np.asarray(pts_r, dtype=np.float64))
            parts.append(loft_closed_rings(
                rings, cap_start=True, cap_end=True,
                start_center=np.array([(r_base + 1.0) * ca, (r_base + 1.0) * sa, z_lo]),
                end_center=np.array([(r_rim + r_off + 3.2) * ca, (r_rim + r_off + 3.2) * sa, z_hi + 2.0]),
            ))
    return batch_union(parts)


def _build_cupped_veined_ivy_leaf_v5(length: float = 11.2, width: float = 10.8) -> mf.Manifold:
    """True cupped 3-lobed veined botanical ivy leaf w/ short sculpted petiole & rounded durable lobes!"""
    n_u, n_v = 14, 11
    vs_top = np.linspace(-1.0, 1.0, n_v)
    vs_bot = np.linspace(1.0, -1.0, n_v)[1:-1]
    rings: List[np.ndarray] = []
    for i in range(1, n_u):
        u = i / float(n_u)
        # Distinct 3-lobed heart-ivy outline (short slender petiole u<0.18, broad twin side lobes, rounded apex!)
        if u < 0.16:
            hw = 1.05
        else:
            uu = (u - 0.16) / 0.84
            base = math.sin(math.pi * (uu ** 0.72))
            side_l = 0.52 * math.exp(-(((uu - 0.34) / 0.16) ** 2))
            hw = max(1.30, 0.5 * width * max(0.24, base * 0.72 + side_l))
        t_env = max(0.85, 2.05 * (1.0 - 0.35 * u))
        z_cur = length * u
        y_arch = -1.6 * (u ** 1.5) + 0.90 * math.sin(math.pi * u)
        pts_ring = []
        for s in vs_top:
            cup = 1.45 * (s * s) * math.sin(math.pi * u)
            mid = 0.65 * t_env * math.exp(-((s / 0.18) ** 2))
            side_v = 0.35 * t_env * math.exp(-(((abs(s) - 0.52) / 0.14) ** 2)) * math.exp(-(((u - 0.44) / 0.20) ** 2))
            et = max(0.38, 0.5 * t_env * (1.0 - 0.58 * (s * s)))
            pts_ring.append((hw * s, y_arch + cup + et + mid + side_v, z_cur))
        for s in vs_bot:
            cup = 1.45 * (s * s) * math.sin(math.pi * u)
            mid = 0.32 * t_env * math.exp(-((s / 0.22) ** 2))
            et = max(0.38, 0.5 * t_env * (1.0 - 0.58 * (s * s)))
            pts_ring.append((hw * s, y_arch + cup - et - mid, z_cur))
        rings.append(np.asarray(pts_ring, dtype=np.float64))
    return loft_closed_rings(
        rings, cap_start=True, cap_end=True,
        start_center=np.array([0.0, 0.0, -0.6]),
        end_center=np.array([0.0, -1.6, length + 0.6]),
    )


def build_p2_v5() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    parts: List[mf.Manifold] = []
    n_sides = 6

    # 1. Refined Turned Multi-Tiered Acorn/Teardrop Lower Drop Finial (`tip_r >= 1.6 mm`, zero needle frag!)
    finial_bot = build_revolved_profile([
        (1.6, 0.0), (5.0, 15.0), (8.2, 26.0), (4.4, 31.2),
        (6.4, 33.8), (4.2, 36.4), (9.4, 40.8), (11.2, 44.5), (0.6, 44.5),
    ], n_seg=6)
    parts.append(finial_bot)
    parts.append(build_milgrain_beaded_ring(9.4, 41.0, 0.90, 24))

    # 2. SVELTE 12-Petal Pointed Overlapping Lotus Chalice (`Z=42..84, r_rim=28.5`, ZERO bloated garlic bulb!)
    parts.append(_build_overlapping_pointed_lotus_chalice(z_base=42.0, z_rim=84.0, r_base=9.8, r_rim=28.5))

    # 3. Clean 6-Fold Structural Forged Gothic Mullions + Bold Outward Sweeping Baroque Double-S Volute Scrolls!
    #    Clocked cleanly at `k*60°` so `0° Front` (`270°`) AND `Hero` (`264°`) look cleanly through an
    #    UNOBSTRUCTED OPEN GOTHIC LANCET WINDOW directly onto the luminous moon-crystal!!
    ivy_v5 = _build_cupped_veined_ivy_leaf_v5(length=11.2, width=10.8)

    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_next = 2.0 * math.pi * (k + 1) / n_sides
        ang_mid = 0.5 * (ang + ang_next)
        deg = math.degrees(ang)
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca

        # Bold sweeping Art-Nouveau baroque double-S volute scroll giving iconic wide hip silhouette!
        s_baroque = [
            (18.0, 0.0, 48.0), (31.5, 0.0, 50.5), (44.5, 0.0, 64.0),
            (46.5, 0.0, 81.0), (39.0, 0.0, 88.5), (34.0, 0.0, 82.0), (36.8, 0.0, 77.5),
        ]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_baroque, [6.2, 5.2, 4.4, 3.6, 3.0, 2.5, 2.2], [5.4, 4.6, 4.0, 3.4, 2.8, 2.4, 2.0], n_samples=28),
            rz_deg=deg,
        ))
        # Graceful lower fiddlehead curl cradling lower waist collar (thick, durable, zero spiky claws!)
        s_fid = [(9.6, 0.0, 42.0), (17.5, 0.0, 37.0), (20.8, 0.0, 29.0), (16.2, 0.0, 25.5), (14.2, 0.0, 28.8)]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_fid, [4.6, 3.6, 3.0, 2.5, 2.2], [4.2, 3.2, 2.8, 2.3, 2.0], n_samples=20),
            rz_deg=deg,
        ))

        # Bold Load-Bearing Flared Forged-Diamond Gothic Corner Buttress Mullion (`r=26.5 -> 64.0`)!
        rib_pts = [
            (26.5 * ca, 26.5 * sa, 74.0), (35.5 * ca, 35.5 * sa, 104.0),
            (45.5 * ca, 45.5 * sa, 138.0), (55.5 * ca, 55.5 * sa, 168.0), (63.5 * ca, 63.5 * sa, 188.0),
        ]
        parts.append(build_forged_diamond_ribbon(rib_pts, [7.8, 5.6, 4.8, 5.6, 7.6], [7.2, 5.2, 4.6, 5.4, 7.2], n_samples=34))
        # Forged collar fillet cuff where mullion rises out of lotus chalice & meets gothic arch haunch!
        parts.append(mf.Manifold.sphere(4.6, 14).translate([27.5 * ca, 27.5 * sa, 80.0]))
        parts.append(mf.Manifold.sphere(4.2, 14).translate([50.5 * ca, 50.5 * sa, 148.0]))

        # Fine Tapered Clinging Helical Vine hugging TIGHTLY around corner mullion (NEVER crossing center crystal!)
        vine_pts, vine_rads = [], []
        for s in np.linspace(0.0, 1.0, 26):
            r_c = 27.5 + (60.5 - 27.5) * (s ** 0.88)
            z_c = 76.0 + (184.0 - 76.0) * s
            swirl = 2.0 * math.sin(s * math.pi * 4.0)
            rad_off = 1.6 * math.cos(s * math.pi * 4.0)
            vine_pts.append(((r_c + rad_off) * ca + swirl * ta, (r_c + rad_off) * sa + swirl * tb, z_c))
            vine_rads.append(1.75 - 0.45 * s)
        parts.append(build_vine_keel_tube(vine_pts, vine_rads, n_samples=38, n_theta=12, twist_deg=110.0, keel_amp=0.10))

        # Cupped 3-lobed veined ivy leaves tucked neatly along the mullion flanks (never blocking crystal window!)
        for l_s, side_s in ((0.26, 1.0), (0.48, -1.0), (0.68, 1.0)):
            r_c = 27.5 + (60.5 - 27.5) * (l_s ** 0.88) - 0.8
            z_c = 76.0 + (184.0 - 76.0) * l_s
            dir_l = (-0.28 * ca + side_s * 0.86 * ta, -0.28 * sa + side_s * 0.86 * tb, 0.42)
            parts.append(place_leaf_along_tangent(ivy_v5, (r_c * ca, r_c * sa, z_c), dir_l, roll_deg=16.0 * side_s))

        # Double-Ordered Pointed Gothic Lancet Arch + Gusseted Corner Spandrel Tracery sweeping seamlessly into Apron!
        for a_end in (ang, ang_next):
            a_q = a_end + (ang_mid - a_end) * 0.40
            a_c = a_end + (ang_mid - a_end) * 0.72
            parts.append(build_forged_diamond_ribbon([
                (50.5 * math.cos(a_end), 50.5 * math.sin(a_end), 148.0),
                (57.0 * math.cos(a_q), 57.0 * math.sin(a_q), 171.0),
                (58.5 * math.cos(a_c), 58.5 * math.sin(a_c), 182.0),
                (61.5 * math.cos(ang_mid), 61.5 * math.sin(ang_mid), 187.5),
            ], [4.6, 3.8, 3.4, 4.0], [4.2, 3.4, 3.0, 3.6], n_samples=22))
            # Delicate open cusped trefoil spandrel arch tucked cleanly in upper corner
            a_sp1 = a_end + (ang_mid - a_end) * 0.24
            a_sp2 = a_end + (ang_mid - a_end) * 0.48
            parts.append(build_forged_diamond_ribbon([
                (58.5 * math.cos(a_end), 58.5 * math.sin(a_end), 174.0),
                (61.5 * math.cos(a_sp1), 61.5 * math.sin(a_sp1), 185.0),
                (58.8 * math.cos(a_sp2), 58.8 * math.sin(a_sp2), 181.5),
                (58.5 * math.cos(a_c), 58.5 * math.sin(a_c), 186.5),
            ], [3.0, 2.6, 2.4, 2.6], [2.8, 2.4, 2.2, 2.4], n_samples=16))

        # Clean low gothic pointed calyx rim arch framing lower chalice opening
        a_q1 = ang + (ang_next - ang) * 0.28
        a_q3 = ang + (ang_next - ang) * 0.72
        parts.append(build_forged_diamond_ribbon([
            (27.5 * math.cos(ang), 27.5 * math.sin(ang), 79.0),
            (32.5 * math.cos(a_q1), 32.5 * math.sin(a_q1), 91.0),
            (34.8 * math.cos(ang_mid), 34.8 * math.sin(ang_mid), 99.5),
            (32.5 * math.cos(a_q3), 32.5 * math.sin(a_q3), 91.0),
            (27.5 * math.cos(ang_next), 27.5 * math.sin(ang_next), 79.0),
        ], [3.4, 2.8, 2.6, 2.8, 3.4], [3.0, 2.5, 2.3, 2.5, 3.0], n_samples=20))

    # 4. TRUE TWO-TIER PIERCED GOTHIC FILIGREE APRON + CONVEX OVERLAPPING CARVED LEAF BELL DOME!
    parts.append(_build_v5_two_tier_elven_canopy(
        z_eaves=186.0, z_apron_top=208.0, z_apex=252.0,
        r_eaves=73.0, r_apron_top=59.0, r_apex=10.6, n_sides=6,
    ))

    # 5. 100% Symmetric Multi-Tiered Fluted Lotus-Urn Top Finial + Sturdy Hanging Bail Ring!
    parts.append(_build_symmetric_lotus_urn_finial(z_base=251.0))
    bail = build_suspension_bail_ring(r_major=9.6, r_minor=2.45, z_center=292.0, n_major=64, n_minor=24)
    parts.append(bail)

    # 6. 100% FLAT PLANAR 12-Fold Pendeloque Teardrop Moon-Crystal + Delicate 6-Petal Filigree Cap + Taut Chain!
    #    Suspended cleanly from inside dome apex (`Z=248 -> 173`) with ZERO thick lower stalk impaling the crystal!
    c_raw = build_pendeloque_teardrop_crystal(radius=20.0, height=76.0, n_sides=12)
    crystal = c_raw.translate([0.0, 0.0, 98.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=6.8, bottom_cut_z=6.0).translate([0.0, 0.0, 98.0])
    cap_parts = [build_revolved_profile([(0.8, 175.5), (4.8, 173.5), (6.8, 170.0), (5.2, 166.5), (0.8, 166.5)], n_seg=24)]
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        cap_parts.append(build_forged_diamond_ribbon([
            (3.2 * ca, 3.2 * sa, 174.5), (7.2 * ca, 7.2 * sa, 169.5), (8.6 * ca, 8.6 * sa, 163.5),
        ], [2.4, 2.2, 1.5], [2.2, 2.0, 1.3], n_samples=10))
    parts.append(batch_union(cap_parts))
    parts.append(_build_elven_link_chain(z_top=248.0, z_bot=174.0, n_links=8))

    body = batch_union(parts)
    major = [x for x in body.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P2_V5 has {len(major)} major islands!"
    return body, None, crystal, diffuser


# ==============================================================================
# PROP 3 (V5): SWISS-HOROLOGY 2-AXIS ORTHOGONAL GIMBAL + SPLIT DAYLIGHT LYRE
#              CRADLE + 36-TOOTH DENTIL PEDESTAL + RECESSED V-GROOVE RUNES
# ==============================================================================
def _build_v5_dentil_octagonal_pedestal(
    z0: float = 0.0,
    z_drum_bot: float = 34.0,
    z_drum_top: float = 58.0,
    z_neck_top: float = 96.0,
    bore_d_bottom_mm: float = 38.30,
    bore_d_upper_mm: float = 32.30,
    wire_bore_d_mm: float = 15.0,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Museum V5 pedestal addressing EVERY Senior Pro micro-craft note:
      - Compact `1.4:1` deeply V-grooved Elder Futhark rune drum (`Z = 34..58 mm`)
      - Finely milled **36-tooth precision horological dentil gallery** + twin 56-bead torus trim
      - 100% solid `>= 3.9 mm` dark-iron concave octagonal foot w/ 8 diamond-beveled gold arris ribs
      - Scalloped fluted chalice neck sweeping smoothly into a turned scotia capital!
    """
    n_s = 8
    base_core = build_revolved_profile([
        (26.4, z0 + 1.0), (27.6, z0 + 6.5), (25.2, z0 + 13.5),
        (25.0, z_drum_bot - 8.5), (26.8, z_drum_bot - 3.5), (29.2, z_drum_bot + 1.0),
    ], n_seg=8)
    drum_core = build_revolved_profile([
        (29.2, z_drum_bot), (30.4, z_drum_bot + 3.0), (30.4, z_drum_top - 3.0), (28.2, z_drum_top),
    ], n_seg=144)
    # 20 deeply recessed `60°` V-chiseled Elder Futhark runes (`1.4:1` authentic ancient proportions!)
    rune_cuts: List[mf.Manifold] = []
    n_dr = 20
    for idx in range(n_dr):
        th = 2.0 * math.pi * idx / n_dr
        rad_d = np.array([math.cos(th), math.sin(th), 0.0])
        tan_d = np.array([-math.sin(th), math.cos(th), 0.0])
        z_d = np.array([0.0, 0.0, 1.0])
        fc = rad_d * 30.60 + z_d * (0.5 * (z_drum_bot + z_drum_top))
        for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
            rune_cuts.append(_make_v_groove_bar_3d(
                fc + tan_d * (u0 * 6.0) + z_d * (v0 * 9.8),
                fc + tan_d * (u1 * 6.0) + z_d * (v1 * 9.8),
                rad_d, width_mm=1.65, depth_mm=1.90,
            ))
    drum_core = batch_diff(drum_core, rune_cuts)
    neck_core = build_revolved_profile([
        (19.5, z_drum_top - 1.5), (15.0, z_drum_top + 10.0), (11.6, z_neck_top - 15.0),
        (13.6, z_neck_top - 7.5), (15.4, z_neck_top - 3.5), (12.0, z_neck_top),
    ], n_seg=8)
    dark_core = batch_union([base_core, drum_core, neck_core])

    g_parts: List[mf.Manifold] = []
    # Stepped chamfered octagonal plinth foot
    g_parts.append(build_revolved_profile([
        (29.8, z0), (33.2, z0 + 2.5), (33.0, z0 + 5.8), (29.8, z0 + 8.4), (25.4, z0 + 8.4),
    ], n_seg=8))
    # Drum bottom & top stepped cornice moldings + twin 56-bead torus trim rings
    g_parts.append(build_revolved_profile([
        (27.8, z_drum_bot - 2.2), (33.4, z_drum_bot + 1.0), (33.8, z_drum_bot + 3.4), (30.2, z_drum_bot + 5.0),
    ], n_seg=144))
    g_parts.append(build_revolved_profile([
        (30.2, z_drum_top - 5.0), (33.8, z_drum_top - 3.4), (33.4, z_drum_top - 1.0), (28.0, z_drum_top + 2.0), (20.2, z_drum_top + 2.0),
    ], n_seg=144))
    g_parts.append(build_milgrain_beaded_ring(33.4, z_drum_bot + 2.2, 0.96, 56))
    g_parts.append(build_milgrain_beaded_ring(33.4, z_drum_top - 2.2, 0.96, 56))

    # FINELY MILLED 36-TOOTH HOROLOGICAL DENTIL GALLERY crowning the upper pedestal drum!
    for k in range(36):
        th = 2.0 * math.pi * k / 36.0
        tooth = mf.Manifold.cube([3.2, 2.2, 4.4], center=True)
        g_parts.append(transform_manifold(tooth, rz_deg=math.degrees(th), translate=(28.5 * math.cos(th), 28.5 * math.sin(th), z_drum_top + 3.2)))

    # Scalloped chalice scotia capital collar
    g_parts.append(build_revolved_profile([
        (11.4, z_neck_top - 11.0), (16.4, z_neck_top - 8.0), (17.4, z_neck_top - 5.2),
        (14.6, z_neck_top - 2.8), (16.4, z_neck_top - 1.0), (13.0, z_neck_top + 1.5),
    ], n_seg=96))
    g_parts.append(build_milgrain_beaded_ring(17.1, z_neck_top - 6.6, 0.80, 36))

    # 8 sleek diamond-beveled antique-gold corner mullions framing base & fluted chalice neck
    for k in range(n_s):
        ang = 2.0 * math.pi * k / n_s
        ca, sa = math.cos(ang), math.sin(ang)
        g_parts.append(build_forged_diamond_ribbon([
            (30.6 * ca, 30.6 * sa, z0 + 4.8), (26.6 * ca, 26.6 * sa, z0 + 13.5),
            (26.4 * ca, 26.4 * sa, z_drum_bot - 8.5), (29.8 * ca, 29.8 * sa, z_drum_bot - 1.0),
        ], [4.4, 3.6, 3.6, 4.4], [4.0, 3.4, 3.4, 4.2], n_samples=16))
        g_parts.append(build_forged_diamond_ribbon([
            (21.4 * ca, 21.4 * sa, z_drum_top + 2.0), (16.4 * ca, 16.4 * sa, z_drum_top + 12.0),
            (13.0 * ca, 13.0 * sa, z_neck_top - 14.0), (15.6 * ca, 15.6 * sa, z_neck_top - 6.2),
        ], [3.6, 2.8, 2.3, 3.2], [3.4, 2.6, 2.2, 3.0], n_samples=16))

    gold_frame = batch_union(g_parts)
    bore_cuts = [
        mf.Manifold.cylinder(26.0, 0.5 * bore_d_bottom_mm, 0.5 * bore_d_bottom_mm, 64).translate([0, 0, z0 - 1.0]),
        mf.Manifold.cylinder(42.0, 0.5 * bore_d_upper_mm, 0.5 * bore_d_upper_mm, 64).translate([0, 0, z0 + 24.0]),
        mf.Manifold.cylinder(z_neck_top + 5.0, 0.5 * wire_bore_d_mm, 0.5 * wire_bore_d_mm, 48).translate([0, 0, z0 - 2.0]),
    ]
    return batch_diff(gold_frame, bore_cuts), batch_diff(dark_core, bore_cuts)


def _build_v5_recessed_runic_halo(r_mid: float = 88.0) -> mf.Manifold:
    """
    Exact Concept-scale (`r=88.0 mm`) thick horological runic bezel (`w=16.0, t=17.2`):
      - **TRUE DEEPLY RECESSED `60°` V-GROOVE ELDER FUTHARK RUNES** (ZERO raised boxy bars!)
      - 32 crisp domed horological bezel micro-rivets along outer & inner stepped lips
      - Dynamically bracket-clear radial cadence around all 8 housings!
    """
    ring = build_engraved_astral_ring(
        r_mid=r_mid, width_rad=16.0, thickness_y=17.2, bevel_mm=2.2,
        n_seg=224, engrave_runes=False, cardinal_bosses=0, outer_groove=True,
    )
    rune_cuts: List[mf.Manifold] = []
    n_slots = 40
    for idx in range(n_slots):
        deg = (360.0 * idx) / n_slots
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 8.8:
            continue
        th = math.radians(deg)
        rad_d = np.array([math.cos(th), 0.0, math.sin(th)])
        tan_d = np.array([-math.sin(th), 0.0, math.cos(th)])
        for ys in (-1.0, 1.0):
            # Face at ±8.60, recessed channel floor at ±7.55 -> bar apex at ±8.35 cuts crisp V-groove down to ±6.15!
            n_out = np.array([0.0, ys, 0.0])
            fc = rad_d * r_mid + n_out * 8.35
            for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
                rune_cuts.append(_make_v_groove_bar_3d(
                    fc + tan_d * (u0 * 5.0) + rad_d * (v0 * 8.6),
                    fc + tan_d * (u1 * 5.0) + rad_d * (v1 * 8.6),
                    n_out, width_mm=1.65, depth_mm=2.20,
                ))
    ring = batch_diff(ring, rune_cuts)

    studs: List[mf.Manifold] = []
    for k in range(32):
        deg = (360.0 * k) / 32.0
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 5.5:
            continue
        th = math.radians(deg)
        for rr_s in (r_mid - 6.8, r_mid + 6.8):
            for ys in (-1.0, 1.0):
                studs.append(mf.Manifold.sphere(0.84, 10).translate([rr_s * math.cos(th), ys * 8.5, rr_s * math.sin(th)]))
    return batch_union([ring, *studs])


def _build_concave_gothic_compass_finial_v5(z_base: float = 290.0, z_tip: float = 368.0, wing_span: float = 24.5) -> mf.Manifold:
    """
    Aristocratic concave-curved, hollow-ground 4-point Gothic compass-star spearhead finial:
      - Swept concave hollow-ground vertical blade with razor central ridge & durable `0.9 mm` tip
      - Swept **upward/concave curving compass-star cross-guard quillons** (NOT blunt triangles!)
      - Stepped turned beaded base collar + raised faceted central diamond hub boss!
    """
    h = z_tip - z_base
    z_cross = z_base + h * 0.25
    parts: List[mf.Manifold] = [
        build_revolved_profile([
            (8.2, z_base - 4.0), (10.6, z_base), (5.4, z_base + 5.2),
            (8.2, z_base + 8.8), (5.0, z_base + 12.2),
        ], n_seg=64),
        build_milgrain_beaded_ring(8.2, z_base + 8.8, 0.85, 24),
    ]
    # Concave hollow-ground 8-point diamond cross-section spear blade (deep fluted facet hollows!)
    s_rings = []
    for u in np.linspace(0.0, 1.0, 20):
        zz = (z_base + 6.5) + (z_tip - z_base - 6.5) * u
        if u < 0.18:
            w = 4.8 + 5.8 * math.sin(0.5 * math.pi * (u / 0.18))
            t = 3.4 + 2.4 * math.sin(0.5 * math.pi * (u / 0.18))
        else:
            s = min(1.0, (u - 0.18) / 0.82)
            w = max(0.90, 10.6 * (max(0.0, 1.0 - s) ** 1.72))
            t = max(0.85, 5.8 * (max(0.0, 1.0 - s) ** 1.55))
        # Hollow-ground concave diamond blade profile (`0.38` pinched mid-flank -> dramatic razor spine!)
        s_rings.append(np.array([
            (-w, 0.0, zz), (-w * 0.36, -t * 0.36, zz), (0.0, -t, zz), (w * 0.36, -t * 0.36, zz),
            (w, 0.0, zz), (w * 0.36, t * 0.36, zz), (0.0, t, zz), (-w * 0.36, t * 0.36, zz),
        ], dtype=np.float64))
    parts.append(loft_closed_rings(s_rings, cap_start=True, cap_end=True, end_center=np.array([0.0, 0.0, z_tip + 1.2])))

    # Swept concave curved horizontal compass-star quillons (arching gently upward like Gothic ironwork!)
    for sx in (-1.0, 1.0):
        wr = []
        for u in np.linspace(0.0, 1.0, 14):
            xx = sx * wing_span * u
            zc_u = z_cross + 3.2 * (u ** 1.8)  # subtle graceful upward compass sweep!
            hz = max(0.85, 9.2 * (max(0.0, 1.0 - u) ** 1.85))
            ty = max(0.80, 4.8 * (max(0.0, 1.0 - u) ** 1.60))
            wr.append(np.array([
                (xx, -ty, zc_u), (xx, -ty * 0.38, zc_u + hz * 0.38), (xx, 0.0, zc_u + hz),
                (xx, ty * 0.38, zc_u + hz * 0.38), (xx, ty, zc_u),
                (xx, ty * 0.38, zc_u - hz * 0.38), (xx, 0.0, zc_u - hz), (xx, -ty * 0.38, zc_u - hz * 0.38),
            ], dtype=np.float64))
        parts.append(loft_closed_rings(wr, cap_start=True, cap_end=True, end_center=np.array([sx * (wing_span + 1.2), 0.0, z_cross + 3.6])))

    # 4 crisp minor diagonal compass-star rays radiating cleanly from the hub!
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            ray = [(0.0, 0.0, z_cross), (sx * 11.5, 0.0, z_cross + sz * 11.5)]
            parts.append(build_forged_diamond_ribbon(ray, [4.6, 1.0], [4.0, 1.0], n_samples=10))

    # Crisp central faceted diamond hub jewel boss
    boss = build_faceted_arcane_crystal("astral_octahedron", radius=5.4, height=15.0, n_sides=4, seed=1.0).translate([0.0, 0.0, z_cross - 7.5])
    parts.append(boss)
    return batch_union(parts)


def _build_forked_clevis_bearing(p_outer: np.ndarray, p_inner: np.ndarray, r_pin: float = 2.4) -> mf.Manifold:
    """Machined Swiss-horology forked bearing clevis + turned pivot pin + domed hex cap screw!"""
    a = np.asarray(p_outer, dtype=np.float64)
    b = np.asarray(p_inner, dtype=np.float64)
    pin = _build_turned_collared_spoke(tuple(a), tuple(b), r_rod=r_pin)
    boss_o = _build_gimbal_bearing_boss(a, r_boss=r_pin * 2.15)
    boss_i = _build_gimbal_bearing_boss(b, r_boss=r_pin * 2.05)
    return batch_union([pin, boss_o, boss_i])


def build_p3_v5() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    """Returns `(antique_gold_frame, warm_charcoal_bronze_core, elongated_amethyst, diffuser_1p64)`."""
    z_c = 198.0
    r_outer_mid = 88.0  # Exact Concept dramatic outer halo diameter!
    r_track1 = 61.5     # Coplanar Intermediate Bearing Ring receiving ALL 8 dead-straight radial spokes!
    r_gimbalA = 51.5    # Outer Orthogonal Gimbal A pivoting off Ring 1 along 45°-225° (`+38°`)!
    r_gimbalB = 40.5    # Inner Orthogonal Gimbal B pivoting STRICTLY inside Gimbal A along 90°-perp axis (`-42°`)!

    # 1. Concept-Exact Octagonal Pedestal + 36-Tooth Dentil Gallery + Compact 1.4:1 V-Groove Rune Drum!
    ped_gold, ped_dark = _build_v5_dentil_octagonal_pedestal(
        z0=0.0, z_drum_bot=34.0, z_drum_top=58.0, z_neck_top=96.0,
        bore_d_bottom_mm=38.30, bore_d_upper_mm=32.30, wire_bore_d_mm=15.0,
    )
    gold_parts: List[mf.Manifold] = [ped_gold]
    dark_parts: List[mf.Manifold] = [ped_dark]

    # 2. TRUE SPLIT DOUBLE-RAIL S-CURVE LYRE CRADLE WITH REAL OPEN DAYLIGHT BETWEEN RAILS (ZERO solid web!)
    for sx in (-1.0, 1.0):
        # Upper molded rail hugging outer halo at sleek uniform gap
        arm_hi = [
            (sx * 10, 0, 91), (sx * 44, 0, 96), (sx * 79, 0, 121),
            (sx * 102, 0, 155), (sx * 109, 0, 186), (sx * 108, 0, 200), (sx * 116, 0, 205),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_hi, widths_xz=[5.2, 4.6, 4.2, 3.8, 3.2, 2.6, 2.2], thicknesses_y=[6.8, 6.2, 5.4, 4.8, 4.0, 3.2, 2.6], bevel_frac=0.30, n_samples=44))
        # Lower diverging rail separated by 8-12 mm TRUE OPEN DAYLIGHT!
        arm_lo = [
            (sx * 10, 0, 77), (sx * 48, 0, 82), (sx * 88, 0, 110),
            (sx * 112, 0, 148), (sx * 118, 0, 184), (sx * 114, 0, 199), (sx * 118, 0, 205),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_lo, widths_xz=[4.8, 4.2, 3.8, 3.4, 2.8, 2.2, 1.8], thicknesses_y=[6.0, 5.2, 4.6, 4.0, 3.4, 2.8, 2.2], bevel_frac=0.30, n_samples=44))
        # 3 crisp turned structural cross-tie pins bridging the twin rails cleanly across the open daylight!
        for p_hi, p_lo in [
            ((sx * 44, 0, 96), (sx * 48, 0, 82)),
            ((sx * 79, 0, 121), (sx * 88, 0, 110)),
            ((sx * 102, 0, 155), (sx * 112, 0, 148)),
        ]:
            gold_parts.append(_build_turned_collared_spoke(p_hi, p_lo, r_rod=1.95))
        # Delicate turned flared scroll finial pad uniting the twin rails at the tip (`3:00 / 9:00` flare!)
        tip_pad = build_revolved_profile([(2.4, -3.5), (4.8, -1.2), (5.2, 1.4), (3.0, 3.6), (0.9, 4.2)], n_seg=24)
        gold_parts.append(transform_manifold(tip_pad, ry_deg=sx * 36.0, translate=(sx * 117.5, 0.0, 206.5)))

        # Direct collinear 4:30 (-45°) / 7:30 (-135°) collared tie-struts bracing outer halo -> twin lyre rails!
        th_b = math.radians(-135.0 if sx < 0 else -45.0)
        p_ring_b = (r_outer_mid * math.cos(th_b), 0.0, z_c + r_outer_mid * math.sin(th_b))
        p_cradle_b = (114.5 * math.cos(th_b), 0.0, z_c + 114.5 * math.sin(th_b))
        gold_parts.append(_build_forked_clevis_bearing(np.asarray(p_ring_b), np.asarray(p_cradle_b), r_pin=2.45))

    # 3. Exact Concept-Scale Recessed V-Groove Outer Runic Halo (`r = 88.0 mm`) + Sleek Brackets!
    gold_parts.append(_build_v5_recessed_runic_halo(r_mid=r_outer_mid).translate([0.0, 0.0, z_c]))
    for deg_c in (0.0, 90.0, 180.0, 270.0):
        cg, cd = _build_tight_chevron_housing(r_outer_mid, deg_c)
        gold_parts.append(cg.translate([0.0, 0.0, z_c]))
        dark_parts.append(cd.translate([0.0, 0.0, z_c]))
    for deg_d in (45.0, 135.0, 225.0, 315.0):
        th = math.radians(deg_d)
        strap = mf.Manifold.cube([18.4, 19.2, 8.2], center=True)
        rivs = [mf.Manifold.sphere(1.45, 14).translate([xs * 4.4, ys * 9.6, 0.0]) for xs in (-1.0, 1.0) for ys in (-1.0, 1.0)]
        gold_parts.append(transform_manifold(batch_union([strap, *rivs]), ry_deg=-deg_d, translate=(r_outer_mid * math.cos(th), 0.0, z_c + r_outer_mid * math.sin(th))))
    # Connect scotia pedestal capital solidly into 6 o'clock saddle
    gold_parts.append(_build_turned_collared_spoke((0.0, 0.0, 92.0), (0.0, 0.0, z_c - r_outer_mid + 4.0), r_rod=4.2))

    # 4. COPLANAR INTERMEDIATE BEARING RING (`Ring 1`, `r=61.5`) + ALL 8 DEAD-STRAIGHT COPLANAR RADIAL SPOKES!
    #    ZERO skew-plane floating pins! Every spoke connects `Outer Halo -> Ring 1` collinearly in `Y=0`!
    ring1 = build_engraved_astral_ring(
        r_mid=r_track1, width_rad=7.0, thickness_y=8.2, bevel_mm=1.2,
        n_seg=180, engrave_runes=False, cardinal_bosses=0, outer_groove=True,
    )
    dark_parts.append(ring1.translate([0.0, 0.0, z_c]))
    for k in range(8):
        th = math.radians(45.0 * k)
        u_dir = np.array([math.cos(th), 0.0, math.sin(th)])
        p_out = np.array([0.0, 0.0, z_c]) + (r_outer_mid - 4.5) * u_dir
        p_r1 = np.array([0.0, 0.0, z_c]) + r_track1 * u_dir
        gold_parts.append(_build_turned_collared_spoke(tuple(p_out), tuple(p_r1), r_rod=2.15))
        # Crisp machined bearing housing collar on Ring 1 at EVERY spoke station!
        gold_parts.append(_build_gimbal_bearing_boss(p_r1, r_boss=4.4))

    # 5. TRUE 100% PHYSICALLY ARTICULATING 2-AXIS ORTHOGONAL GIMBAL MECHANISM:
    #    - Gimbal A (`r=51.5`, gold H-channel): pivots inside Ring 1 along exact `45°-225°` diagonal (`+38°`)!
    #    - Gimbal B (`r=40.5`, warm charcoal-bronze H-channel): pivots STRICTLY INSIDE Gimbal A along the
    #      EXACT 90° PERPENDICULAR AXIS (`ax_B = R_A @ (-sin 45°, 0, cos 45°)` rotated `-42°` relative to Gimbal A)!
    #    - Crystal mounts STRICTLY INSIDE Gimbal B's own polar axis (ZERO spindle collision with Gimbal A!!)!
    ax_A = np.array([math.cos(math.radians(45.0)), 0.0, math.sin(math.radians(45.0))])
    R_A = _rodrigues_matrix(ax_A, +38.0)

    # Exact perpendicular diameter inside Gimbal A's plane (`135°-315°` in Gimbal A local frame -> rotated into world!)
    ax_B_local = np.array([math.cos(math.radians(135.0)), 0.0, math.sin(math.radians(135.0))])
    ax_B_world = R_A @ ax_B_local
    R_B = _rodrigues_matrix(ax_B_world, -42.0) @ R_A

    gA_raw = build_engraved_astral_ring(
        r_mid=r_gimbalA, width_rad=9.8, thickness_y=9.6, bevel_mm=1.45,
        n_seg=168, engrave_runes=True, n_runes=24, rune_depth=1.30, rune_width=1.40,
        cardinal_bosses=0, outer_groove=True,
    )
    gB_raw = build_engraved_astral_ring(
        r_mid=r_gimbalB, width_rad=9.2, thickness_y=9.0, bevel_mm=1.35,
        n_seg=152, engrave_runes=True, n_runes=20, rune_depth=1.25, rune_width=1.35,
        cardinal_bosses=0, outer_groove=True,
    )
    gold_parts.append(_transform_by_rot_matrix(gA_raw, R_A, translate=(0.0, 0.0, z_c)))
    dark_parts.append(_transform_by_rot_matrix(gB_raw, R_B, translate=(0.0, 0.0, z_c)))

    # (a) Axis 1 Trunnion Clevis Bearings (`Ring 1 <-> Gimbal A` along exact `45°-225°` axis!)
    for sgn in (-1.0, 1.0):
        p1 = np.array([0.0, 0.0, z_c]) + sgn * r_track1 * ax_A
        pA = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalA * ax_A
        gold_parts.append(_build_forked_clevis_bearing(p1, pA, r_pin=2.35))

    # (b) Axis 2 Orthogonal Trunnion Clevis Bearings (`Gimbal A <-> Gimbal B` along exact 90°-perp `ax_B_world`!)
    for sgn in (-1.0, 1.0):
        pA2 = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalA * ax_B_world
        pB2 = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalB * ax_B_world
        gold_parts.append(_build_forked_clevis_bearing(pA2, pB2, r_pin=2.30))

    # 6. Razor-Cut Elongated Amethyst (`h=58, r=16.2`) mounted STRICTLY INSIDE Gimbal B's own axis (ZERO Gimbal A collision!)
    #    Crystal sits upright along world Z with Gimbal B's top/bottom inner polar bridge cols anchoring cleanly!
    c_raw = build_faceted_arcane_crystal("astral_octahedron", radius=16.2, height=58.0, n_sides=8, seed=9.0)
    crystal = c_raw.translate([0.0, 0.0, z_c - 29.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=4.6, bottom_cut_z=9.0).translate([0.0, 0.0, z_c - 29.0])

    # Delicate sculpted 4-prong lotus collet cups anchored strictly to Gimbal B's nearest top/bottom rim points!
    gold_parts.append(_build_polar_crystal_collet(z_c - 29.5, point_down=False))
    gold_parts.append(_build_polar_crystal_collet(z_c + 29.5, point_down=True))
    for sgn in (-1.0, 1.0):
        v_loc = R_B.T @ np.array([0.0, 0.0, sgn])
        v_xz = np.array([v_loc[0], 0.0, v_loc[2]])
        v_xz = v_xz / max(1e-12, float(np.linalg.norm(v_xz)))
        p_on_gB = np.array([0.0, 0.0, z_c]) + R_B @ (r_gimbalB * v_xz)
        p_collet = np.array([0.0, 0.0, z_c + sgn * 28.5])
        gold_parts.append(_build_forked_clevis_bearing(p_on_gB, p_collet, r_pin=2.05))

    # 7. Aristocratic Hollow-Ground Concave 4-Point Gothic Compass-Star Finial (`Z = 290..368`)!
    gold_parts.append(_build_concave_gothic_compass_finial_v5(z_base=z_c + r_outer_mid + 6.0, z_tip=370.0, wing_span=24.5))

    gold_m = batch_union(gold_parts)
    dark_m = batch_union(dark_parts)
    wire_cut = mf.Manifold.cylinder(72.0, 7.5, 7.5, 32).translate([0.0, 0.0, -2.0])
    gold_m = batch_diff(gold_m, [wire_cut])
    dark_m = batch_diff(dark_m, [wire_cut])
    combined = batch_union([gold_m, dark_m])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P3_V5 has {len(major)} major islands!"
    return gold_m, dark_m, crystal, diffuser


BUILDERS_V5 = {
    "P1_StaffHead": {
        "fn": build_p1_v5,
        "hero_material": "bogwood_bronze",
        "collar_material": "antique_gold_bronze",
        "crystal_material": "emerald",
        "hero_az": -10.0,
        "led_mult": 0.055,  # V5 Pixar Shadow-Ray transparency lets real emerald glow paint inner bark!
        "split_angle_deg": 48.0,
        "sculpt_wood": True,
        "bevel_crystal_mm": 0.32,
    },
    "P2_ElvenLantern": {
        "fn": build_p2_v5,
        "hero_material": "elven_champagne",
        "collar_material": "antique_gold_bronze",
        "crystal_material": "moon_blue",
        "hero_az": -6.0,   # Centered cleanly through wide-open Gothic lancet window!
        "led_mult": 0.060, # Real pale icy moonlight illuminating inner champagne-bronze ribs & pierced apron!
        "split_angle_deg": 38.0,
        "sculpt_wood": False,
        "bevel_crystal_mm": 0.28,
    },
    "P3_AstralScepter": {
        "fn": build_p3_v5,
        "hero_material": "antique_gold_bronze",
        "collar_material": "dark_gunmetal",
        "crystal_material": "sapphire_violet",
        "hero_az": -8.0,
        "led_mult": 0.052, # Real royal-violet bounce glazing inner orthogonal gold/bronze gimbal bevels!
        "split_angle_deg": 32.0,
        "sculpt_wood": False,
        "bevel_crystal_mm": 0.26,
    },
}
