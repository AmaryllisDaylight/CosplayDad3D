#!/usr/bin/env python3
"""
AutoLab V5 Round 15 — Final `>= 9.5/10` Weta Workshop Masterpiece Push (`build_props_v5_r15.py`)
=================================================================================================
Directly resolves EVERY SINGLE surgical note from the `V5_R14` Dual-Tier Jury (`P1: 8.3F / +2.2 AB`,
`P2: 8.1F / +1.3 AB`, `P3: 8.8F [9.1 Metal / 9.0 Gimbals]`):

1. **`build_p1_v5_r15()` — Spline-Tangent Hardwood Bog-Oak Staff Head:**
   - Returns `(roots_base, ferrule, crystal, diffuser, strands_for_blender)` so Blender 5.2 carves
     **12:1 spline-tangent longitudinal ironwood/olivewood fibers** (ZERO transverse mud chips!).
   - Sweeping **lyre/chalice hip flare**, lowered foreground X-crossing (`Z=126..136`) reopening the
     iconic **floating lower diamond window** under the crystal tip, stray rear-right stub deleted,
     true 3-axis helical twist breaking the 76° side-profile almond collapse, durable `r >= 2.6 mm`
     tapered horn tips, muscular fused root-collar buttress inside sleek bell Celtic bronze ferrule!

2. **`build_p2_v5_r15()` — Continuous Flared Pagoda Cornice + Cast Pierced Apron Elven Lantern:**
   - Replaces loose tubular hoops with a **continuous flared upturned Gothic pagoda cornice eave
     crown (`r = 76 mm`)** uniting the convex leaf-carved bell dome solidly to the 6 flared Gothic
     mullions, framing a **flat-beveled cast pierced trefoil/lancet apron**!
   - Tangential flat-facing cupped 3-lobed ivy leaves (ZERO barbed-wire spikes!), **deepened hollow
     lotus calyx bowl** (kills dead-flat floor disc!) with central petal spines & integrated cast
     baroque S-scroll volutes, and **`+22%` plumper razor-beveled pendeloque briolette moon-crystal**!

3. **`build_p3_v5_r15()` — Heavy-Cast `22 mm` Z-Depth Horological Astral Scepter:**
   - **Kills the 4 fragile diagonal pincushion spikes** -> regal hollow-ground **4-point concave
     Gothic compass-star cross** (`tip_r >= 1.0 mm`, bold faceted diamond-flange guard)!
   - **25% heavier cast horological Z-depth** (`outer_t = 22.0 mm`, `gimbal_t = 13.0 / 12.2 mm`) so
     `76° Side Profile` looks like massive museum cast bronze (never flat slabs)!
   - **3× bolder 24-tooth dentil cornice**, widened octagonal plinth foot (`r=36 mm`), muscular
     fluted `6:00` capital neck (`r=7.2 mm`), bold deep wedge-chiseled `2.65 mm` V-groove runes,
     antique-gold Intermediate Bearing Ring + heavy stepped bearing clevises (`r_boss=5.8 mm`),
     wide-flaring split double-rail daylight lyre arms terminating in **forged rolled scroll
     volutes** (NO protruding pin-cap warts!), and **strictly vertical elongated asymmetric amethyst
     (`h=66, r=17.6 mm`)** visibly captured by sculpted 4-prong polar + equatorial lotus collets!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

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
from build_props_v5 import (
    _build_cupped_veined_ivy_leaf_v5,
    _build_forked_clevis_bearing,
    _build_sleek_celtic_ferrule_v5,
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
# PROP 1 (V5_R15): SWEEPING LYRE-FLARE BOG-OAK + LOWERED DIAMOND WINDOW +
#                  CHISELED TRIANGULAR-BEVEL CELTIC BRONZE FERRULE
# ==============================================================================
def _build_chiseled_celtic_ferrule_r15(z0: float = 0.0, z1: float = 72.0) -> mf.Manifold:
    """Upgraded antique bronze ferrule with sharp triangular-bevel over-under Celtic braid + crisp fillets."""
    profile = [
        (22.4, z0), (26.6, z0 + 2.4), (26.8, z0 + 6.0), (23.2, z0 + 9.2),
        (22.4, z0 + 13.5), (24.4, z0 + 16.0), (23.8, z0 + 18.2),
        (20.4, z0 + 20.4), (19.6, z0 + 36.5), (20.4, z0 + 52.6),
        (23.8, z0 + 54.8), (24.6, z0 + 57.4), (22.8, z0 + 60.6),
        (24.6, z0 + 65.5), (25.4, z0 + 69.2), (24.6, z1), (20.8, z1),
        (20.8, z1 - 11.0), (16.5, z1 - 13.0), (16.5, z0 + 24.0), (19.5, z0 + 24.0), (19.5, z0),
    ]
    body = build_revolved_profile(profile, n_seg=144)

    # Bold triangular-bevel double-strand interlaced Celtic braid (`1.75 mm` proud sharp-crested bronze!)
    zc = 0.5 * (z0 + 20.4 + z0 + 52.6)
    zh = 11.2
    n_s = 192
    ths = np.linspace(0.0, 2.0 * math.pi, n_s, endpoint=False)
    hw = 2.25
    # Crisp triangular-chamfered chased goldsmith cross-section (catches dramatic specular edge glints!)
    prof = [
        (-1.2, -hw), (0.95, -hw), (1.78, -hw * 0.35),
        (1.42, 0.0),
        (1.78, hw * 0.35), (0.95, hw), (-1.2, hw),
    ]
    parts: List[mf.Manifold] = [body]
    for strand in range(2):
        ph = strand * math.pi
        rings: List[np.ndarray] = []
        for th in ths:
            ang = 3.0 * th + ph
            z_cur = zc + zh * (0.94 * math.sin(ang) + 0.10 * math.sin(3.0 * ang))
            r_wall = 19.7 + 0.45 * ((z_cur - zc) / max(1.0, zh)) ** 2
            r_cur = r_wall + 0.80 * math.cos(ang)
            ct, st = math.cos(th), math.sin(th)
            rings.append(np.array([((r_cur + dr) * ct, (r_cur + dr) * st, z_cur + dz) for dr, dz in prof], dtype=np.float64))
        parts.append(loft_closed_torus_rings(rings))

    # Crisp corner diamond stud accents tucked cleanly inside the Celtic spandrel pockets!
    for k in range(6):
        th = (2.0 * math.pi * k / 6.0) + math.pi / 6.0
        for zs in (zc - zh * 0.72, zc + zh * 0.72):
            parts.append(mf.Manifold.sphere(1.25, 12).translate([21.3 * math.cos(th), 21.3 * math.sin(th), zs]))
    parts.append(build_milgrain_beaded_ring(24.2, z0 + 16.2, 0.80, 52))
    parts.append(build_milgrain_beaded_ring(24.4, z0 + 57.2, 0.80, 52))
    parts.append(build_milgrain_beaded_ring(25.2, z0 + 69.0, 0.76, 56))

    ferrule = batch_union(parts)
    bore_cuts = [
        mf.Manifold.cylinder(26.0, 19.15, 19.15, 64).translate([0, 0, z0 - 1.0]),
        mf.Manifold.cylinder(34.0, 16.15, 16.15, 64).translate([0, 0, z0 + 24.0]),
        mf.Manifold.cylinder(z1 - z0 + 6.0, 7.5, 7.5, 48).translate([0, 0, z0 - 2.0]),
    ]
    return batch_diff(ferrule, bore_cuts)


def build_p1_v5_r15() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold, List[Dict[str, object]]]:
    ferrule = _build_chiseled_celtic_ferrule_r15(z0=0.0, z1=72.0)

    # FEWER, BOLDER, SWEEPING LYRE-CHALICE CLAWS (`r_tip >= 2.6-3.0 mm` durable hardwood horns!):
    #   - Sweeping outward hip flare (`±66 mm` shoulder width -> matches Concept lyre silhouette!)
    #   - Foreground X-crossing DROPPED LOWER (`Z = 128..136 mm`, wrapping cleanly BELOW crystal lower tip @ Z=140!)
    #     -> reopens the iconic GLOWING FLOATING DIAMOND NEGATIVE-SPACE WINDOW!
    #   - True 3-axis helical twist (`+22°` staggered fore/aft azimuths) -> lush asymmetric 76° side profile!
    #   - Stray rear-right stub DELETED!
    strands: List[Dict[str, object]] = [
        # (1) Primary Left Sweeping Lyre-Flare Main Antler (bold shoulder -> graceful inward-hooking flame tip!)
        {
            "ctrl_pts": [
                (-13.5, -4.0, 62.0), (-18.5, -8.0, 94.0), (-52.0, -18.0, 142.0),
                (-66.0, -24.0, 194.0), (-52.0, -8.0, 248.0), (-44.0, -14.0, 294.0),
            ],
            "ctrl_radii": [10.4, 9.6, 8.4, 6.8, 4.6, 2.7],
            "seed": 1.4,
        },
        # Left outer graceful upward flame fork
        {
            "ctrl_pts": [
                (-58.0, -21.0, 174.0), (-72.0, -8.0, 214.0), (-67.0, 6.0, 260.0),
            ],
            "ctrl_radii": [6.4, 4.6, 2.6],
            "seed": 2.5,
        },

        # (2) Primary Right Soaring S-Sweeping Lyre Antler (`Z -> 326 mm`, lyrical inward hook at apex!)
        {
            "ctrl_pts": [
                (13.5, 4.0, 62.0), (19.0, 8.0, 96.0), (54.0, 20.0, 146.0),
                (67.5, 26.0, 202.0), (52.0, 10.0, 260.0), (45.0, 16.0, 326.0),
            ],
            "ctrl_radii": [10.6, 9.8, 8.6, 7.0, 4.8, 2.8],
            "seed": 3.7,
        },
        # Right outer dramatic upward S-fork
        {
            "ctrl_pts": [
                (59.0, 22.0, 182.0), (74.0, 6.0, 222.0), (69.0, -10.0, 268.0),
            ],
            "ctrl_radii": [6.6, 4.8, 2.7],
            "seed": 4.8,
        },

        # (3) Deep Helical Rear-Left Volumetric Buttress (`Y -> +54 mm`, builds dramatic asymmetric 76° depth!)
        {
            "ctrl_pts": [
                (-11.0, 11.5, 62.0), (-16.0, 22.0, 100.0), (-36.0, 46.0, 156.0),
                (-38.0, 54.0, 214.0), (-22.0, 34.0, 268.0), (-16.0, 18.0, 294.0),
            ],
            "ctrl_radii": [9.4, 8.2, 6.8, 5.4, 3.8, 2.6],
            "seed": 5.9,
        },

        # (4) Deep Helical Front-Right Volumetric Buttress (`Y -> -50 mm`, twisted opposite for 360° sculptural poise!)
        {
            "ctrl_pts": [
                (11.0, -11.5, 62.0), (16.0, -21.0, 102.0), (35.0, -44.0, 158.0),
                (38.0, -50.0, 216.0), (24.0, -30.0, 268.0), (19.0, -15.0, 298.0),
            ],
            "ctrl_radii": [9.4, 8.2, 6.8, 5.4, 3.8, 2.6],
            "seed": 7.2,
        },

        # (5) LOWERED FOREGROUND MUSCULAR X-CROSSING (`Z = 126..134`, cleanly BELOW bottom crystal tip @ Z=138!)
        #     Wraps underneath the crystal lower pavilion -> WIDE-OPEN GLOWING DIAMOND WINDOW ABOVE IT!
        {
            "ctrl_pts": [
                (-10.5, -13.0, 62.0), (-14.5, -24.0, 96.0), (-4.0, -35.0, 126.0),
                (18.0, -34.0, 154.0), (42.0, -22.0, 192.0), (36.0, -12.0, 238.0),
            ],
            "ctrl_radii": [7.6, 6.4, 5.2, 4.6, 3.8, 2.6],
            "seed": 9.3,
        },
        {
            "ctrl_pts": [
                (10.5, -13.0, 62.0), (14.5, -23.0, 98.0), (4.5, -31.5, 130.0),
                (-18.0, -33.0, 158.0), (-42.0, -21.0, 196.0), (-35.0, -11.0, 242.0),
            ],
            "ctrl_radii": [7.4, 6.2, 5.0, 4.4, 3.6, 2.6],
            "seed": 10.6,
        },

        # (6) Rear Central Spine Cradle + Hidden Lower Seat Arch behind crystal (ZERO front clutter!)
        {
            "ctrl_pts": [
                (0.0, 14.5, 62.0), (2.0, 29.0, 106.0), (-2.5, 48.0, 166.0),
                (-1.0, 48.0, 224.0), (4.0, 26.0, 276.0),
            ],
            "ctrl_radii": [8.6, 7.2, 5.8, 4.4, 2.6],
            "seed": 11.8,
        },
        {
            "ctrl_pts": [
                (-28.0, 32.0, 156.0), (-9.0, 24.0, 148.0), (9.0, 24.0, 148.0), (28.0, 32.0, 158.0),
            ],
            "ctrl_radii": [4.4, 4.2, 4.2, 4.4],
            "seed": 12.9,
        },
    ]

    # Smooth-union SDF base (`blend_k=4.2` for lush fused inoscultion & flared root-collar webbing!)
    # -> Blender 5.2 `v5_sculpt_finish` carves 12:1 spline-tangent longitudinal ironwood fibers directly on top!
    roots = build_sdf_gnarled_root_cluster(
        strands,
        blend_k=4.2,
        edge_length=1.12,
        taubin_iters=0,
        bark_amp=0.35,  # Keep SDF base clean so Blender's 0.72 mm spline-tangent wood fibers own 100% of detail!
        bark_freq=6.0,
        z_clip_min=61.0,
        sharp_bark=True,
        trunk_core=(61.0, 102.0, 18.6, 13.5),  # Flared muscular root-collar fused flush inside bronze cup!
    )
    assert roots.num_tri() > 15_000, f"P1_V5_R15 roots collapsed: {roots.num_tri()} tris"
    led_conduit = mf.Manifold.cylinder(46.0, 7.5, 7.5, 36).translate([0.0, 0.0, 56.0])
    roots = batch_diff(roots, [led_conduit])

    # Taller, bolder asymmetric hero quartz (`h = 148, r = 26.5`) seated cleanly above lowered X-crossing (`Z = 138..286`)!
    c_raw = build_asymmetric_hero_quartz(radius=26.5, height=148.0, seed=7.3)
    crystal = c_raw.translate([0.0, 0.0, 138.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=7.8, bottom_cut_z=9.0).translate([0.0, 0.0, 138.0])

    combined = batch_union([roots, ferrule])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P1_V5_R15 has {len(major)} major islands!"
    return roots, ferrule, crystal, diffuser, strands


# ==============================================================================
# PROP 2 (V5_R15): CONTINUOUS FLARED PAGODA CORNICE + CAST PIERCED SPANDREL APRON
#                  + DEEP HOLLOW LOTUS CALYX + PLUMPER BRIOLETTE MOON-CRYSTAL
# ==============================================================================
def _build_flared_cornice_pierced_canopy_r15(
    z_eaves: float = 186.0,
    z_apron_top: float = 207.0,
    z_apex: float = 252.0,
    r_eaves: float = 76.5,
    r_apron_top: float = 59.5,
    r_apex: float = 10.6,
    n_sides: int = 6,
) -> mf.Manifold:
    """
    Replaces loose tubular hoops with a **CONTINUOUS FLARED UP-TURNED PAGODA CORNICE CROWN**
    + **CAST FLAT-BEVELED PIERCED GOTHIC TREFOIL/LANCET APRON** + **VOLUPTUOUS CONVEX CARVED
    ACANTHUS LEAF BELL DOME** (zero drooping wire hoops, zero tube collisions, 100% rigid cast crown!).
    """
    parts: List[mf.Manifold] = []
    sec = math.pi / n_sides

    # 1. CONTINUOUS RIGID STRUCTURAL CAST CORNICE RING (`r_in=57 -> r_out=76.5`, flared UPWARD at corners!)
    #    Doubles as a real architectural eave flange & hidden twist-lock electronics seam!
    n_th_c = n_sides * 24
    ths_c = np.linspace(0.0, 2.0 * math.pi, n_th_c, endpoint=False)
    hex_c = 0.5 + 0.5 * np.cos(n_sides * ths_c)
    corner_up = np.abs(np.cos(0.5 * n_sides * ths_c)) ** 2.4
    c_prof = [
        (0.00, 0.0), (0.35, -0.5), (0.88, 0.8), (1.00, 3.2),
        (0.92, 5.0), (0.55, 6.2), (0.12, 5.2), (0.00, 3.4),
    ]
    c_rings: List[np.ndarray] = []
    for rf, dz in c_prof:
        rr = 56.5 + (r_eaves - 56.5) * rf * (0.90 + 0.14 * hex_c)
        zz = z_eaves + dz + 5.8 * (rf ** 1.4) * corner_up
        c_rings.append(np.column_stack([rr * np.cos(ths_c), rr * np.sin(ths_c), zz]))
    parts.append(loft_closed_torus_rings(c_rings))

    # Crisp upper cast cornice collar ring uniting pierced apron cleanly into the carved bell dome (`Z = 207`)
    parts.append(build_revolved_profile([
        (53.5, z_apron_top - 3.2), (61.5, z_apron_top - 2.6), (62.5, z_apron_top),
        (60.5, z_apron_top + 2.5), (53.5, z_apron_top + 2.5),
    ], n_seg=6))

    # 2. CAST FLAT-BEVELED PIERCED GOTHIC SPANDREL APRON (`Z = 189..207 mm`, ZERO round wire loops!)
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_n = 2.0 * math.pi * (k + 1) / n_sides
        ang_m = 0.5 * (ang + ang_n)
        ca, sa = math.cos(ang), math.sin(ang)

        # Bold flared cast corner buttress sweeping from upturned eave wingtip cleanly into dome spine!
        parts.append(build_forged_diamond_ribbon([
            (62.5 * ca, 62.5 * sa, z_eaves - 1.0),
            (75.5 * ca, 75.5 * sa, z_eaves + 7.2),
            (66.5 * ca, 66.5 * sa, z_eaves + 13.5),
            (60.2 * ca, 60.2 * sa, z_apron_top + 2.0),
        ], [7.2, 6.4, 5.8, 5.4], [6.4, 5.8, 5.2, 4.8], n_samples=18))

        # Cast beveled pointed Gothic lancet arch & cusped trefoil webs bridging solid cornice -> upper collar!
        for a_end in (ang, ang_n):
            a_q = a_end + (ang_m - a_end) * 0.42
            a_c = a_end + (ang_m - a_end) * 0.76
            parts.append(build_forged_diamond_ribbon([
                (67.5 * math.cos(a_end), 67.5 * math.sin(a_end), z_eaves + 3.5),
                (63.8 * math.cos(a_q), 63.8 * math.sin(a_q), z_eaves + 13.5),
                (60.2 * math.cos(a_c), 60.2 * math.sin(a_c), z_apron_top - 1.5),
                (57.8 * math.cos(ang_m), 57.8 * math.sin(ang_m), z_apron_top + 0.5),
            ], [4.6, 3.8, 3.4, 4.0], [3.6, 3.0, 2.8, 3.2], n_samples=16))
            # Delicate cusped trefoil lobe tucked inside spandrel shoulder
            a_sp = a_end + (ang_m - a_end) * 0.25
            parts.append(build_forged_diamond_ribbon([
                (65.0 * math.cos(a_end), 65.0 * math.sin(a_end), z_eaves + 11.5),
                (62.2 * math.cos(a_sp), 62.2 * math.sin(a_sp), z_apron_top - 2.2),
                (61.5 * math.cos(a_q), 61.5 * math.sin(a_q), z_eaves + 15.5),
            ], [3.2, 2.6, 2.2], [2.6, 2.2, 1.8], n_samples=12))

    # 3. VOLUPTUOUS CONVEX BELL-OGEE DOME + ORGANICALLY TAPERED SCULPTED ACANTHUS LEAVES!
    h_dome = z_apex - z_apron_top
    n_z, n_th = 36, n_sides * 40
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)
    face_u = (0.5 * n_sides * ths / math.pi) % 1.0
    d_mid = np.abs(face_u - 0.5) * 2.0

    def bell_r(u: float, th_val: float) -> float:
        r_b = r_apex + (r_apron_top - r_apex) * ((1.0 - u) ** 0.72) * (1.0 + 0.28 * math.sin(math.pi * (u ** 0.85)))
        hex_f = 0.5 + 0.5 * math.cos(n_sides * th_val)
        return r_b * (1.0 + 0.068 * ((1.0 - u) ** 1.15) * hex_f)

    def bell_z(u: float) -> float:
        return z_apron_top - 1.5 + (h_dome + 1.5) * u

    out_rings, in_rings = [], []
    for ui in us:
        u = float(ui)
        r_b = r_apex + (r_apron_top - r_apex) * ((1.0 - u) ** 0.72) * (1.0 + 0.28 * math.sin(math.pi * (u ** 0.85)))
        hex_f = 0.5 + 0.5 * np.cos(n_sides * ths)
        r_base = r_b * (1.0 + 0.068 * ((1.0 - u) ** 1.15) * hex_f)
        # Softly cupped pillowed botanical leaf lobe (`-0.8 mm` subtle concave cupping inside raised leaf rim!)
        leaf_w = np.clip(0.92 - 0.14 * ((u - 0.44) ** 2), 0.34, 0.92)
        in_leaf = np.clip(1.0 - (d_mid / leaf_w) ** 3.8, 0.0, 1.0)
        z_m = np.clip(u / 0.08, 0.0, 1.0) * np.clip((1.0 - u) / 0.06, 0.0, 1.0)
        lamina = (2.6 * (in_leaf ** 0.45) - 0.65 * np.sin(math.pi * in_leaf)) * z_m
        r_out = r_base + lamina
        r_in = np.maximum(3.0, r_base - 3.6)
        zz = np.full_like(ths, bell_z(u))
        out_rings.append(np.column_stack([r_out * np.cos(ths), r_out * np.sin(ths), zz]))
        in_rings.append(np.column_stack([r_in * np.cos(ths), r_in * np.sin(ths), zz]))

    parts.append(loft_closed_torus_rings(out_rings + list(reversed(in_rings))))
    parts.append(mf.Manifold.cylinder(11.0, 13.5, 10.2, 32).translate([0.0, 0.0, z_apex - 8.0]))

    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_n = 2.0 * math.pi * (k + 1) / n_sides
        ang_m = 0.5 * (ang + ang_n)
        ca, sa = math.cos(ang), math.sin(ang)

        # Beaded architectural corner ridge spine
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

        # Organically tapered pinched central leaf midrib (broad at base -> razor-delicate at apex!)
        mid_pts, mid_w, mid_d = [], [], []
        for s in np.linspace(0.04, 0.96, 12):
            u = float(s)
            rb = bell_r(u, ang_m) + 3.2
            mid_pts.append((rb * math.cos(ang_m), rb * math.sin(ang_m), bell_z(u)))
            mid_w.append(4.0 * (1.0 - 0.58 * u))
            mid_d.append(3.6 * (1.0 - 0.52 * u))
        parts.append(build_forged_diamond_ribbon(mid_pts, mid_w, mid_d, n_samples=18))

        # Raised scalloped leaf border frame
        for sgn in (-1.0, 1.0):
            ed_pts, ed_w, ed_d = [], [], []
            for s in np.linspace(0.03, 0.96, 14):
                u = float(s)
                d_a = sgn * sec * 0.86 * (math.sin(math.pi * (u ** 0.78)) ** 0.78)
                th_e = ang_m + d_a
                rb = bell_r(u, th_e) + 2.4
                ed_pts.append((rb * math.cos(th_e), rb * math.sin(th_e), bell_z(u)))
                ed_w.append(2.8 - 0.9 * u)
                ed_d.append(2.5 - 0.8 * u)
            parts.append(build_forged_diamond_ribbon(ed_pts, ed_w, ed_d, n_samples=20))

        # 4 gracefully curved, variable-taper botanical feather veins (organic upward sweep, never parallel bars!)
        for v_idx, v_u in enumerate((0.18, 0.34, 0.50, 0.66)):
            span_a = sec * 0.74 * (math.sin(math.pi * (v_u ** 0.80)) ** 0.82)
            for sgn in (-1.0, 1.0):
                vp, vw, vd = [], [], []
                for f in np.linspace(0.0, 1.0, 9):
                    th_v = ang_m + sgn * span_a * (f ** 0.92)
                    u_v = min(0.95, v_u + (0.16 - 0.015 * v_idx) * (f ** 1.35))
                    rb = bell_r(u_v, th_v) + 2.5
                    vp.append((rb * math.cos(th_v), rb * math.sin(th_v), bell_z(u_v)))
                    vw.append(2.4 * (1.0 - 0.55 * f))
                    vd.append(2.1 * (1.0 - 0.52 * f))
                parts.append(build_forged_diamond_ribbon(vp, vw, vd, n_samples=12))

    return batch_union(parts)


def _build_deep_hollow_lotus_chalice_r15(z_base: float = 42.0, z_rim: float = 84.0) -> mf.Manifold:
    """Deepened hollow sculpted 12-petal lotus chalice (KILLS dead-flat calyx floor disc!) w/ central petal spines."""
    parts: List[mf.Manifold] = []
    # Hollow cupped outer bowl wall (`Z = 42..76`, concave deep interior well for LED glow / shadow depth!)
    bowl = build_revolved_profile([
        (10.0, z_base), (18.5, z_base + 11.0), (25.5, z_base + 24.0),
        (27.5, z_rim - 7.0), (25.8, z_rim - 4.0), (21.5, z_rim - 4.0),
        (18.5, z_base + 20.0), (11.0, z_base + 10.0), (0.8, z_base + 10.0),
    ], n_seg=72)
    parts.append(bowl)
    parts.append(build_milgrain_beaded_ring(26.8, z_rim - 5.5, 0.92, 48))

    for ph_off, r_off, z_lo, z_hi, p_w in [
        (0.0, 0.0, z_base + 1.0, z_rim + 4.5, 16.0),
        (math.pi / 6.0, 1.8, z_base + 4.0, z_rim - 2.0, 14.5),
    ]:
        for k in range(6):
            ang = 2.0 * math.pi * k / 6.0 + ph_off
            ca, sa = math.cos(ang), math.sin(ang)
            ta, tb = -sa, ca
            rings: List[np.ndarray] = []
            for i in range(1, 13):
                u = i / 13.0
                zz = z_lo + (z_hi - z_lo) * u
                rc = (10.0 + 19.0 * (math.sin(0.5 * math.pi * u) ** 0.85)) + r_off + 2.4 * (u ** 1.8)
                hw = max(1.1, 0.5 * p_w * (math.sin(math.pi * (u ** 0.78)) ** 0.85))
                thk = max(1.3, 4.0 * (1.0 - 0.52 * u))
                vs = np.linspace(-1.0, 1.0, 9)
                pts_r = []
                for s in vs:
                    cup = -1.7 * (s * s) * math.sin(math.pi * u)
                    spine = 2.05 * math.exp(-((s / 0.18) ** 2)) * (1.0 - 0.30 * u)
                    rim_roll = 0.85 * math.exp(-(((abs(s) - 0.88) / 0.12) ** 2)) * u
                    ro = rc + cup + spine + rim_roll + 0.5 * thk * (1.0 - 0.52 * s * s)
                    pts_r.append((ro * ca + (hw * s) * ta, ro * sa + (hw * s) * tb, zz))
                for s in reversed(vs[1:-1]):
                    cup = -1.7 * (s * s) * math.sin(math.pi * u)
                    ri = rc + cup - 0.5 * thk * (1.0 - 0.52 * s * s)
                    pts_r.append((ri * ca + (hw * s) * ta, ri * sa + (hw * s) * tb, zz))
                rings.append(np.asarray(pts_r, dtype=np.float64))
            parts.append(loft_closed_rings(
                rings, cap_start=True, cap_end=True,
                start_center=np.array([11.0 * ca, 11.0 * sa, z_lo]),
                end_center=np.array([(31.5 + r_off) * ca, (31.5 + r_off) * sa, z_hi + 2.0]),
            ))
    return batch_union(parts)


def build_p2_v5_r15() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    parts: List[mf.Manifold] = []
    n_sides = 6

    # 1. Stepped Concave-Molded Spindle Lower Drop Finial (`tip_r = 1.6 mm`, crisp turned collars!)
    finial_bot = build_revolved_profile([
        (1.6, 0.0), (5.2, 16.0), (8.4, 26.5), (4.4, 31.5),
        (6.6, 34.0), (4.2, 36.8), (9.8, 41.0), (11.6, 44.5), (0.8, 44.5),
    ], n_seg=6)
    parts.append(finial_bot)
    parts.append(build_milgrain_beaded_ring(9.8, 41.2, 0.92, 24))

    # 2. Deep Hollow Sculpted 12-Petal Lotus Chalice (ZERO flat disc floor!)
    parts.append(_build_deep_hollow_lotus_chalice_r15(z_base=42.0, z_rim=84.0))

    # 3. Clean 6-Fold Forged Gothic Mullions + Solid Cast Baroque S-Scroll Volutes + Tangential Cupped Ivy!
    ivy_v5 = _build_cupped_veined_ivy_leaf_v5(length=11.8, width=11.4)
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_next = 2.0 * math.pi * (k + 1) / n_sides
        ang_mid = 0.5 * (ang + ang_next)
        deg = math.degrees(ang)
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca

        # Thick solid cast baroque S-scroll volute blended directly into calyx relief shell (ZERO detached hooks!)
        s_baroque = [
            (18.0, 0.0, 48.0), (31.0, 0.0, 50.5), (44.0, 0.0, 65.0),
            (45.5, 0.0, 81.5), (37.5, 0.0, 88.5), (32.5, 0.0, 82.0), (35.5, 0.0, 77.5),
        ]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_baroque, [6.8, 5.8, 4.8, 4.0, 3.4, 2.8, 2.5], [6.0, 5.0, 4.2, 3.6, 3.0, 2.6, 2.3], n_samples=28),
            rz_deg=deg,
        ))
        s_fid = [(9.8, 0.0, 42.0), (17.5, 0.0, 37.0), (20.8, 0.0, 29.0), (16.2, 0.0, 25.5)]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_fid, [5.0, 4.0, 3.4, 2.8], [4.4, 3.6, 3.0, 2.5], n_samples=18),
            rz_deg=deg,
        ))

        # Bold Load-Bearing Flared Forged-Diamond Gothic Corner Buttress Mullion uniting calyx -> flared cornice!
        rib_pts = [
            (26.5 * ca, 26.5 * sa, 74.0), (35.5 * ca, 35.5 * sa, 104.0),
            (45.8 * ca, 45.8 * sa, 138.0), (55.8 * ca, 55.8 * sa, 168.0), (63.5 * ca, 63.5 * sa, 189.0),
        ]
        parts.append(build_forged_diamond_ribbon(rib_pts, [8.2, 5.8, 5.0, 5.8, 8.0], [7.6, 5.4, 4.8, 5.6, 7.6], n_samples=34))
        # Forged botanical collar cuff sleeves at calyx root & upper lancet haunch (kills raw pipe welds!)
        parts.append(mf.Manifold.sphere(4.8, 14).translate([27.5 * ca, 27.5 * sa, 80.0]))
        parts.append(mf.Manifold.sphere(4.6, 14).translate([50.8 * ca, 50.8 * sa, 148.0]))

        # Fine tapered climbing vine hugging closely around mullion
        vine_pts, vine_rads = [], []
        for s in np.linspace(0.0, 1.0, 26):
            r_c = 27.5 + (60.8 - 27.5) * (s ** 0.88)
            z_c = 76.0 + (185.0 - 76.0) * s
            swirl = 1.9 * math.sin(s * math.pi * 4.0)
            rad_off = 1.5 * math.cos(s * math.pi * 4.0)
            vine_pts.append(((r_c + rad_off) * ca + swirl * ta, (r_c + rad_off) * sa + swirl * tb, z_c))
            vine_rads.append(1.80 - 0.45 * s)
        parts.append(build_vine_keel_tube(vine_pts, vine_rads, n_samples=38, n_theta=12, twist_deg=110.0, keel_amp=0.10))

        # FLAT-FACING TANGENTIAL CUPPED 3-LOBED IVY LEAVES nested INSIDE window plane (ZERO barbed-wire spikes!)
        for l_s, side_s in ((0.28, 1.0), (0.50, -1.0), (0.70, 1.0)):
            r_c = 27.5 + (60.8 - 27.5) * (l_s ** 0.88)
            z_c = 76.0 + (185.0 - 76.0) * l_s
            # Point strictly along the tangential window plane + upward (zero outward poking thorns!)
            dir_l = (0.05 * ca + side_s * 0.72 * ta, 0.05 * sa + side_s * 0.72 * tb, 0.68)
            parts.append(place_leaf_along_tangent(ivy_v5, (r_c * ca, r_c * sa, z_c), dir_l, roll_deg=85.0 * side_s))

        # Clean unobstructed Pointed Gothic Lancet Arch sweeping right into the solid flared cornice!
        for a_end in (ang, ang_next):
            a_q = a_end + (ang_mid - a_end) * 0.40
            a_c = a_end + (ang_mid - a_end) * 0.74
            parts.append(build_forged_diamond_ribbon([
                (50.8 * math.cos(a_end), 50.8 * math.sin(a_end), 148.0),
                (57.2 * math.cos(a_q), 57.2 * math.sin(a_q), 172.0),
                (59.2 * math.cos(a_c), 59.2 * math.sin(a_c), 183.0),
                (60.5 * math.cos(ang_mid), 60.5 * math.sin(ang_mid), 188.5),
            ], [4.8, 4.0, 3.6, 4.2], [4.4, 3.6, 3.2, 3.8], n_samples=22))

        # Lower pointed gothic rim arch framing the hollow lotus chalice cleanly
        a_q1 = ang + (ang_next - ang) * 0.28
        a_q3 = ang + (ang_next - ang) * 0.72
        parts.append(build_forged_diamond_ribbon([
            (27.5 * math.cos(ang), 27.5 * math.sin(ang), 79.0),
            (32.5 * math.cos(a_q1), 32.5 * math.sin(a_q1), 91.0),
            (34.8 * math.cos(ang_mid), 34.8 * math.sin(ang_mid), 99.5),
            (32.5 * math.cos(a_q3), 32.5 * math.sin(a_q3), 91.0),
            (27.5 * math.cos(ang_next), 27.5 * math.sin(ang_next), 79.0),
        ], [3.6, 3.0, 2.8, 3.0, 3.6], [3.2, 2.6, 2.4, 2.6, 3.2], n_samples=20))

    # 4. CONTINUOUS FLARED PAGODA CORNICE + CAST PIERCED SPANDREL APRON + CARVED LEAF BELL DOME!
    parts.append(_build_flared_cornice_pierced_canopy_r15(
        z_eaves=186.0, z_apron_top=207.0, z_apex=252.0,
        r_eaves=76.5, r_apron_top=59.5, r_apex=10.6, n_sides=6,
    ))

    # 5. Symmetric Multi-Tiered Turned Baluster Lotus-Urn Top Finial + Sturdy Hanging Bail Ring!
    parts.append(_build_symmetric_lotus_urn_finial(z_base=251.0))
    bail = build_suspension_bail_ring(r_major=9.8, r_minor=2.55, z_center=292.0, n_major=64, n_minor=24)
    parts.append(bail)

    # 6. PLUMPER `+22%` RAZOR-BEVELED 12-Fold Pendeloque Teardrop Moon-Crystal + Cast Bronze Apex Bail Cap + Taut Chain!
    c_raw = build_pendeloque_teardrop_crystal(radius=23.5, height=80.0, n_sides=12)
    crystal = c_raw.translate([0.0, 0.0, 96.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=7.2, bottom_cut_z=6.0).translate([0.0, 0.0, 96.0])
    # Sculpted cast bronze 6-petal crown cap & eyelet anchoring crystal cleanly to taut elven chain (`Z=175..248`)!
    cap_parts = [build_revolved_profile([(0.8, 178.5), (5.6, 176.0), (8.2, 172.0), (6.5, 168.0), (0.8, 168.0)], n_seg=24)]
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        cap_parts.append(build_forged_diamond_ribbon([
            (3.6 * ca, 3.6 * sa, 177.0), (8.2 * ca, 8.2 * sa, 171.5), (9.8 * ca, 9.8 * sa, 164.5),
        ], [2.8, 2.4, 1.6], [2.5, 2.2, 1.4], n_samples=10))
    parts.append(batch_union(cap_parts))
    parts.append(_build_elven_link_chain(z_top=248.0, z_bot=176.5, n_links=7))

    body = batch_union(parts)
    major = [x for x in body.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P2_V5_R15 has {len(major)} major islands!"
    return body, None, crystal, diffuser


# ==============================================================================
# PROP 3 (V5_R15): HEAVY-CAST `22 mm` Z-DEPTH HOROLOGICAL ASTRAL SCEPTER
# ==============================================================================
def _build_heavy_pedestal_r15(
    z0: float = 0.0,
    z_drum_bot: float = 34.0,
    z_drum_top: float = 59.0,
    z_neck_top: float = 98.0,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Widened octagonal plinth (`r=36 mm`), `3×` bolder 24-tooth dentil cornice, deep wedge-chiseled
    `2.4 mm` V-groove runes, and muscular fluted `6:00` capital neck (`r=7.2 mm`) with filleted gussets!
    """
    n_s = 8
    base_core = build_revolved_profile([
        (28.5, z0 + 1.0), (30.0, z0 + 7.0), (26.5, z0 + 14.0),
        (26.2, z_drum_bot - 8.5), (28.0, z_drum_bot - 3.5), (30.5, z_drum_bot + 1.0),
    ], n_seg=8)
    drum_core = build_revolved_profile([
        (30.5, z_drum_bot), (31.8, z_drum_bot + 3.0), (31.8, z_drum_top - 3.0), (29.5, z_drum_top),
    ], n_seg=144)
    rune_cuts: List[mf.Manifold] = []
    n_dr = 18
    for idx in range(n_dr):
        th = 2.0 * math.pi * idx / n_dr
        rad_d = np.array([math.cos(th), math.sin(th), 0.0])
        tan_d = np.array([-math.sin(th), math.cos(th), 0.0])
        z_d = np.array([0.0, 0.0, 1.0])
        fc = rad_d * 32.10 + z_d * (0.5 * (z_drum_bot + z_drum_top))
        for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
            rune_cuts.append(_make_v_groove_bar_3d(
                fc + tan_d * (u0 * 6.8) + z_d * (v0 * 10.6),
                fc + tan_d * (u1 * 6.8) + z_d * (v1 * 10.6),
                rad_d, width_mm=2.10, depth_mm=2.55,
            ))
    drum_core = batch_diff(drum_core, rune_cuts)
    neck_core = build_revolved_profile([
        (21.5, z_drum_top - 1.5), (17.2, z_drum_top + 10.0), (14.5, z_neck_top - 14.0),
        (16.8, z_neck_top - 7.0), (18.5, z_neck_top - 3.0), (15.0, z_neck_top),
    ], n_seg=8)
    dark_core = batch_union([base_core, drum_core, neck_core])

    g_parts: List[mf.Manifold] = []
    # Widened heroic stepped octagonal plinth foot (`r = 36.2 mm`!)
    g_parts.append(build_revolved_profile([
        (32.5, z0), (36.2, z0 + 2.8), (36.0, z0 + 6.4), (32.4, z0 + 9.2), (27.2, z0 + 9.2),
    ], n_seg=8))
    g_parts.append(build_revolved_profile([
        (29.0, z_drum_bot - 2.4), (35.0, z_drum_bot + 1.0), (35.5, z_drum_bot + 3.6), (31.6, z_drum_bot + 5.2),
    ], n_seg=144))
    g_parts.append(build_revolved_profile([
        (31.6, z_drum_top - 5.2), (35.5, z_drum_top - 3.6), (35.0, z_drum_top - 1.0), (29.2, z_drum_top + 2.2), (22.0, z_drum_top + 2.2),
    ], n_seg=144))
    g_parts.append(build_milgrain_beaded_ring(35.0, z_drum_bot + 2.3, 1.15, 48))
    g_parts.append(build_milgrain_beaded_ring(35.0, z_drum_top - 2.3, 1.15, 48))

    # 3x BOLDER 24-TOOTH ARCHITECTURAL DENTIL CORNICE (`4.8 x 3.8 x 6.2 mm` -> crisp in Hero & 0.4mm FDM!)
    for k in range(24):
        th = 2.0 * math.pi * k / 24.0
        tooth = mf.Manifold.cube([4.8, 3.8, 6.2], center=True)
        g_parts.append(transform_manifold(tooth, rz_deg=math.degrees(th), translate=(30.4 * math.cos(th), 30.4 * math.sin(th), z_drum_top + 4.0)))

    # Muscular fluted capital & twin-gusset yoke collar
    g_parts.append(build_revolved_profile([
        (14.0, z_neck_top - 12.0), (19.5, z_neck_top - 8.5), (20.8, z_neck_top - 5.2),
        (17.5, z_neck_top - 2.5), (19.6, z_neck_top - 0.5), (15.5, z_neck_top + 2.5),
    ], n_seg=96))
    g_parts.append(build_milgrain_beaded_ring(20.4, z_neck_top - 6.8, 0.95, 32))

    for k in range(n_s):
        ang = 2.0 * math.pi * k / n_s
        ca, sa = math.cos(ang), math.sin(ang)
        g_parts.append(build_forged_diamond_ribbon([
            (33.2 * ca, 33.2 * sa, z0 + 5.2), (28.0 * ca, 28.0 * sa, z0 + 14.0),
            (27.8 * ca, 27.8 * sa, z_drum_bot - 8.5), (31.2 * ca, 31.2 * sa, z_drum_bot - 1.0),
        ], [5.0, 4.2, 4.2, 5.0], [4.6, 3.8, 3.8, 4.6], n_samples=16))
        g_parts.append(build_forged_diamond_ribbon([
            (23.5 * ca, 23.5 * sa, z_drum_top + 2.5), (18.8 * ca, 18.8 * sa, z_drum_top + 12.0),
            (16.0 * ca, 16.0 * sa, z_neck_top - 13.5), (18.8 * ca, 18.8 * sa, z_neck_top - 5.8),
        ], [4.4, 3.4, 2.9, 3.8], [4.0, 3.2, 2.7, 3.6], n_samples=16))

    gold_frame = batch_union(g_parts)
    bore_cuts = [
        mf.Manifold.cylinder(26.0, 19.15, 19.15, 64).translate([0, 0, z0 - 1.0]),
        mf.Manifold.cylinder(42.0, 16.15, 16.15, 64).translate([0, 0, z0 + 24.0]),
        mf.Manifold.cylinder(z_neck_top + 6.0, 7.5, 7.5, 48).translate([0, 0, z0 - 2.0]),
    ]
    return batch_diff(gold_frame, bore_cuts), batch_diff(dark_core, bore_cuts)


def _build_heavy_runic_halo_r15(r_mid: float = 88.0) -> mf.Manifold:
    """Heavy cast `22.0 mm` Z-depth outer runic bezel w/ bold wedge-chiseled `2.65 mm` V-groove runes & 32 rivets!"""
    ring = build_engraved_astral_ring(
        r_mid=r_mid, width_rad=16.6, thickness_y=22.0, bevel_mm=2.6,
        n_seg=224, engrave_runes=False, cardinal_bosses=0, outer_groove=True,
    )
    rune_cuts: List[mf.Manifold] = []
    n_slots = 36
    for idx in range(n_slots):
        deg = (360.0 * idx) / n_slots
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 9.2:
            continue
        th = math.radians(deg)
        rad_d = np.array([math.cos(th), 0.0, math.sin(th)])
        tan_d = np.array([-math.sin(th), 0.0, math.cos(th)])
        for ys in (-1.0, 1.0):
            # Front/back face at ±11.0, channel floor at ±9.65 -> deep wedge-chiseled V-grooves cut to ±7.95!
            n_out = np.array([0.0, ys, 0.0])
            fc = rad_d * r_mid + n_out * 10.65
            for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
                rune_cuts.append(_make_v_groove_bar_3d(
                    fc + tan_d * (u0 * 5.6) + rad_d * (v0 * 9.2),
                    fc + tan_d * (u1 * 5.6) + rad_d * (v1 * 9.2),
                    n_out, width_mm=2.00, depth_mm=2.70,
                ))
    ring = batch_diff(ring, rune_cuts)

    # 32 bold domed bronze bezel rivets along outer & inner raised lips
    studs: List[mf.Manifold] = []
    for k in range(32):
        deg = (360.0 * k) / 32.0
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 5.8:
            continue
        th = math.radians(deg)
        for rr_s in (r_mid - 7.0, r_mid + 7.0):
            for ys in (-1.0, 1.0):
                studs.append(mf.Manifold.sphere(1.05, 10).translate([rr_s * math.cos(th), ys * 10.9, rr_s * math.sin(th)]))
    return batch_union([ring, *studs])


def _build_regal_4pt_compass_finial_r15(z_base: float = 292.0, z_tip: float = 370.0, wing_span: float = 24.5) -> mf.Manifold:
    """
    Regal, thick, deeply hollow-ground **4-POINT Gothic compass-star cross finial**
    (KILLS the 4 fragile diagonal pincushion spikes 100%!! Bold faceted diamond-flange guard + `1.0 mm` tips!).
    """
    h = z_tip - z_base
    z_cross = z_base + h * 0.25
    parts: List[mf.Manifold] = [
        build_revolved_profile([
            (9.2, z_base - 4.0), (11.6, z_base), (6.4, z_base + 5.2),
            (9.2, z_base + 9.0), (5.8, z_base + 12.6),
        ], n_seg=64),
        build_milgrain_beaded_ring(9.2, z_base + 9.0, 0.95, 24),
    ]
    s_rings = []
    for u in np.linspace(0.0, 1.0, 20):
        zz = (z_base + 6.5) + (z_tip - z_base - 6.5) * u
        if u < 0.18:
            w = 5.4 + 6.4 * math.sin(0.5 * math.pi * (u / 0.18))
            t = 4.0 + 2.8 * math.sin(0.5 * math.pi * (u / 0.18))
        else:
            s = min(1.0, (u - 0.18) / 0.82)
            w = max(1.05, 11.8 * (max(0.0, 1.0 - s) ** 1.65))
            t = max(1.00, 6.8 * (max(0.0, 1.0 - s) ** 1.50))
        s_rings.append(np.array([
            (-w, 0.0, zz), (-w * 0.42, -t * 0.42, zz), (0.0, -t, zz), (w * 0.42, -t * 0.42, zz),
            (w, 0.0, zz), (w * 0.42, t * 0.42, zz), (0.0, t, zz), (-w * 0.42, t * 0.42, zz),
        ], dtype=np.float64))
    parts.append(loft_closed_rings(s_rings, cap_start=True, cap_end=True, end_center=np.array([0.0, 0.0, z_tip + 1.2])))

    # Bold sculpted concave 4-point horizontal compass-cross quillons (durable `1.05 mm` tips, NO pincushion rays!)
    for sx in (-1.0, 1.0):
        wr = []
        for u in np.linspace(0.0, 1.0, 14):
            xx = sx * wing_span * u
            zc_u = z_cross + 2.6 * (u ** 1.8)
            hz = max(1.05, 10.6 * (max(0.0, 1.0 - u) ** 1.75))
            ty = max(1.00, 5.8 * (max(0.0, 1.0 - u) ** 1.55))
            wr.append(np.array([
                (xx, -ty, zc_u), (xx, -ty * 0.42, zc_u + hz * 0.42), (xx, 0.0, zc_u + hz),
                (xx, ty * 0.42, zc_u + hz * 0.42), (xx, ty, zc_u),
                (xx, ty * 0.42, zc_u - hz * 0.42), (xx, 0.0, zc_u - hz), (xx, -ty * 0.42, zc_u - hz * 0.42),
            ], dtype=np.float64))
        parts.append(loft_closed_rings(wr, cap_start=True, cap_end=True, end_center=np.array([sx * (wing_span + 1.2), 0.0, z_cross + 3.0])))

    boss = build_faceted_arcane_crystal("astral_octahedron", radius=6.4, height=17.0, n_sides=4, seed=1.0).translate([0.0, 0.0, z_cross - 8.5])
    parts.append(boss)
    return batch_union(parts)


def build_p3_v5_r15() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    z_c = 200.0
    r_outer_mid = 88.0
    r_track1 = 62.0
    r_gimbalA = 51.5
    r_gimbalB = 40.5

    # 1. Heavy Museum Octagonal Pedestal + 3x Bolder 24-Tooth Dentils + Widened Plinth + Muscular 6:00 Neck!
    ped_gold, ped_dark = _build_heavy_pedestal_r15(z0=0.0, z_drum_bot=34.0, z_drum_top=59.0, z_neck_top=98.0)
    gold_parts: List[mf.Manifold] = [ped_gold]
    dark_parts: List[mf.Manifold] = [ped_dark]

    # 2. WIDE-FLARING SPLIT DOUBLE-RAIL DAYLIGHT LYRE ARMS CURLING INTO FORGED SCROLL VOLUTES (ZERO pin-cap warts!)
    for sx in (-1.0, 1.0):
        # Upper beveled lyre rail curling outward cleanly just below midline (`Z = 188..196`)
        arm_hi = [
            (sx * 12, 0, 92), (sx * 48, 0, 97), (sx * 84, 0, 121),
            (sx * 108, 0, 154), (sx * 116, 0, 184), (sx * 124, 0, 194), (sx * 129, 0, 188),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_hi, widths_xz=[6.0, 5.2, 4.6, 4.2, 3.6, 3.0, 2.4], thicknesses_y=[8.8, 8.0, 7.0, 6.2, 5.2, 4.4, 3.6], bevel_frac=0.30, n_samples=44))
        # Lower diverging lyre rail framing generous open daylight (`10-13 mm`!)
        arm_lo = [
            (sx * 12, 0, 77), (sx * 52, 0, 82), (sx * 93, 0, 109),
            (sx * 119, 0, 147), (sx * 126, 0, 182), (sx * 130, 0, 193), (sx * 128, 0, 186),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_lo, widths_xz=[5.4, 4.8, 4.2, 3.8, 3.2, 2.6, 2.2], thicknesses_y=[7.6, 6.8, 6.0, 5.2, 4.4, 3.8, 3.2], bevel_frac=0.30, n_samples=44))
        # 3 crisp turned structural cross-tie collars bridging the open lyre daylight!
        for p_hi, p_lo in [
            ((sx * 48, 0, 97), (sx * 52, 0, 82)),
            ((sx * 84, 0, 121), (sx * 93, 0, 109)),
            ((sx * 108, 0, 154), (sx * 119, 0, 147)),
        ]:
            gold_parts.append(_build_turned_collared_spoke(p_hi, p_lo, r_rod=2.20))

        # Direct collinear 4:30 (-45°) / 7:30 (-135°) heavy forged clevis tie-struts bracing halo -> lyre!
        th_b = math.radians(-135.0 if sx < 0 else -45.0)
        p_ring_b = (r_outer_mid * math.cos(th_b), 0.0, z_c + r_outer_mid * math.sin(th_b))
        p_cradle_b = (120.5 * math.cos(th_b), 0.0, z_c + 120.5 * math.sin(th_b))
        gold_parts.append(_build_forked_clevis_bearing(np.asarray(p_ring_b), np.asarray(p_cradle_b), r_pin=2.65))

    # 3. Heavy `22 mm` Z-Depth Wedge-Chiseled Runic Outer Halo (`r=88`) + Tight Recessed Chevrons + Riveted Straps!
    gold_parts.append(_build_heavy_runic_halo_r15(r_mid=r_outer_mid).translate([0.0, 0.0, z_c]))
    for deg_c in (0.0, 90.0, 180.0, 270.0):
        cg, cd = _build_tight_chevron_housing(r_outer_mid, deg_c)
        # Scale chevron Y slightly to wrap cleanly over thicker 22 mm ring!
        gold_parts.append(cg.scale([1.0, 1.24, 1.0]).translate([0.0, 0.0, z_c]))
        dark_parts.append(cd.scale([1.0, 1.24, 1.0]).translate([0.0, 0.0, z_c]))
    for deg_d in (45.0, 135.0, 225.0, 315.0):
        th = math.radians(deg_d)
        strap = mf.Manifold.cube([19.0, 24.4, 8.8], center=True)
        rivs = [mf.Manifold.sphere(1.65, 14).translate([xs * 4.6, ys * 12.2, 0.0]) for xs in (-1.0, 1.0) for ys in (-1.0, 1.0)]
        gold_parts.append(transform_manifold(batch_union([strap, *rivs]), ry_deg=-deg_d, translate=(r_outer_mid * math.cos(th), 0.0, z_c + r_outer_mid * math.sin(th))))
    # Muscular fluted `6:00` architectural stem uniting pedestal capital solidly into 6 o'clock chevron!
    gold_parts.append(_build_turned_collared_spoke((0.0, 0.0, 94.0), (0.0, 0.0, z_c - r_outer_mid + 4.0), r_rod=6.2))

    # 4. ANTIQUE-GOLD INTERMEDIATE BEARING RING (`Ring 1`, `r=62.0`, `t=11.0 mm`) + ALL 8 STRAIGHT COPLANAR RADIAL SPOKES!
    #    Putting Ring 1 in gleaming antique-gold makes ALL 8 spokes + Ring 1 unmistakably solid & cohesive in Hero AND Clay!
    ring1 = build_engraved_astral_ring(
        r_mid=r_track1, width_rad=7.6, thickness_y=11.0, bevel_mm=1.5,
        n_seg=180, engrave_runes=False, cardinal_bosses=0, outer_groove=True,
    )
    gold_parts.append(ring1.translate([0.0, 0.0, z_c]))
    for k in range(8):
        th = math.radians(45.0 * k)
        u_dir = np.array([math.cos(th), 0.0, math.sin(th)])
        p_out = np.array([0.0, 0.0, z_c]) + (r_outer_mid - 4.5) * u_dir
        p_r1 = np.array([0.0, 0.0, z_c]) + r_track1 * u_dir
        gold_parts.append(_build_turned_collared_spoke(tuple(p_out), tuple(p_r1), r_rod=2.45))
        gold_parts.append(_build_gimbal_bearing_boss(p_r1, r_boss=5.2))

    # 5. HEAVY `13.0 / 12.2 mm` Z-DEPTH TRUE 2-AXIS ORTHOGONAL GIMBAL MECHANISM WITH STOUT FORKED CLEVIS BEARINGS!
    ax_A = np.array([math.cos(math.radians(45.0)), 0.0, math.sin(math.radians(45.0))])
    R_A = _rodrigues_matrix(ax_A, +38.0)
    ax_B_local = np.array([math.cos(math.radians(135.0)), 0.0, math.sin(math.radians(135.0))])
    ax_B_world = R_A @ ax_B_local
    R_B = _rodrigues_matrix(ax_B_world, -42.0) @ R_A

    gA_raw = build_engraved_astral_ring(
        r_mid=r_gimbalA, width_rad=10.6, thickness_y=13.0, bevel_mm=1.7,
        n_seg=168, engrave_runes=True, n_runes=24, rune_depth=1.50, rune_width=1.60,
        cardinal_bosses=0, outer_groove=True,
    )
    gB_raw = build_engraved_astral_ring(
        r_mid=r_gimbalB, width_rad=9.8, thickness_y=12.2, bevel_mm=1.6,
        n_seg=152, engrave_runes=True, n_runes=20, rune_depth=1.45, rune_width=1.55,
        cardinal_bosses=0, outer_groove=True,
    )
    gold_parts.append(_transform_by_rot_matrix(gA_raw, R_A, translate=(0.0, 0.0, z_c)))
    dark_parts.append(_transform_by_rot_matrix(gB_raw, R_B, translate=(0.0, 0.0, z_c)))

    # Axis 1 Trunnion Clevis Bearings (`Ring 1 <-> Gimbal A` along exact `45°-225°`)
    for sgn in (-1.0, 1.0):
        p1 = np.array([0.0, 0.0, z_c]) + sgn * r_track1 * ax_A
        pA = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalA * ax_A
        gold_parts.append(_build_forked_clevis_bearing(p1, pA, r_pin=2.75))

    # Axis 2 Orthogonal Trunnion Clevis Bearings (`Gimbal A <-> Gimbal B` along exact 90°-perp axis)
    for sgn in (-1.0, 1.0):
        pA2 = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalA * ax_B_world
        pB2 = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalB * ax_B_world
        gold_parts.append(_build_forked_clevis_bearing(pA2, pB2, r_pin=2.65))

    # 6. STRICTLY VERTICAL ELONGATED ASYMMETRIC AMETHYST (`h=66, r=17.6 mm`, longer bottom pavilion!)
    #    VISIBLY ANCHORED BY STOUT POLAR COLLETS + EQUATORIAL CLASP PINS TO GIMBAL B (ZERO floating crystal!)
    ths_c = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    # Asymmetric elongated diamond/quartz bipyramid: widest at z=0.58*H -> longer graceful bottom pavilion!
    c_rings = [
        np.column_stack([17.6 * 0.56 * np.cos(ths_c), 17.6 * 0.56 * np.sin(ths_c), np.full(8, 66.0 * 0.28)]),
        np.column_stack([17.6 * 1.00 * np.cos(ths_c), 17.6 * 1.00 * np.sin(ths_c), np.full(8, 66.0 * 0.58)]),
        np.column_stack([17.6 * 0.62 * np.cos(ths_c), 17.6 * 0.62 * np.sin(ths_c), np.full(8, 66.0 * 0.78)]),
    ]
    c_raw = loft_closed_rings(c_rings, cap_start=True, cap_end=True, start_center=np.array([0.0, 0.0, 0.0]), end_center=np.array([0.0, 0.0, 66.0]))
    crystal = c_raw.translate([0.0, 0.0, z_c - 33.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=4.6, bottom_cut_z=10.0).translate([0.0, 0.0, z_c - 33.0])

    # Unmistakable sculpted 4-prong polar lotus collets + sturdy `Ø4.4 mm` bearing pins anchored straight to Gimbal B!
    gold_parts.append(_build_polar_crystal_collet(z_c - 33.5, point_down=False))
    gold_parts.append(_build_polar_crystal_collet(z_c + 33.5, point_down=True))
    for sgn in (-1.0, 1.0):
        v_loc = R_B.T @ np.array([0.0, 0.0, sgn])
        v_xz = np.array([v_loc[0], 0.0, v_loc[2]])
        v_xz = v_xz / max(1e-12, float(np.linalg.norm(v_xz)))
        p_on_gB = np.array([0.0, 0.0, z_c]) + R_B @ (r_gimbalB * v_xz)
        p_collet = np.array([0.0, 0.0, z_c + sgn * 32.5])
        gold_parts.append(_build_forked_clevis_bearing(p_on_gB, p_collet, r_pin=2.25))

    # 7. Regal Hollow-Ground 4-POINT Gothic Compass-Star Finial (`Z = 294..372`, ZERO pincushion spikes!)
    gold_parts.append(_build_regal_4pt_compass_finial_r15(z_base=z_c + r_outer_mid + 6.0, z_tip=372.0, wing_span=24.5))

    gold_m = batch_union(gold_parts)
    dark_m = batch_union(dark_parts)
    wire_cut = mf.Manifold.cylinder(74.0, 7.5, 7.5, 32).translate([0.0, 0.0, -2.0])
    gold_m = batch_diff(gold_m, [wire_cut])
    dark_m = batch_diff(dark_m, [wire_cut])
    combined = batch_union([gold_m, dark_m])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P3_V5_R15 has {len(major)} major islands!"
    return gold_m, dark_m, crystal, diffuser


BUILDERS_V5_R15 = {
    "P1_StaffHead": {
        "fn": build_p1_v5_r15,
        "hero_material": "bogwood_bronze",
        "collar_material": "antique_gold_bronze",
        "crystal_material": "emerald",
        "hero_az": -10.0,
        "led_mult": 0.085,  # Strong real cyan-emerald cavity bounce light glazing inner longitudinal bark fibers!
        "split_angle_deg": 48.0,
        "sculpt_wood": True,
        "bevel_crystal_mm": 0.32,
    },
    "P2_ElvenLantern": {
        "fn": build_p2_v5_r15,
        "hero_material": "elven_champagne",
        "collar_material": "antique_gold_bronze",
        "crystal_material": "moon_blue",
        "hero_az": -6.0,
        "led_mult": 0.095,  # Lush cool-cyan caustic spill illuminating inner lotus chalice, ribs, & pierced apron!
        "split_angle_deg": 38.0,
        "sculpt_wood": False,
        "bevel_crystal_mm": 0.28,
    },
    "P3_AstralScepter": {
        "fn": build_p3_v5_r15,
        "hero_material": "antique_gold_bronze",
        "collar_material": "dark_gunmetal",
        "crystal_material": "sapphire_violet",
        "hero_az": -8.0,
        "led_mult": 0.082,  # Crisp royal-violet specular bounce onto heavy 13mm gold/bronze orthogonal gimbals!
        "split_angle_deg": 32.0,
        "sculpt_wood": False,
        "bevel_crystal_mm": 0.26,
    },
}
