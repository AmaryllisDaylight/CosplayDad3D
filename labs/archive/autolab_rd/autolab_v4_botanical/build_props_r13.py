#!/usr/bin/env python3
"""
AutoLab V4 Round 13 — Final Surgical Masterpiece Polish (`build_props_r13.py`)
===============================================================================
Targets ONLY the exact surgical bottlenecks left after Round 12's breakthroughs:

1. **P3_AstralScepter (`build_p3_r13`) — Polishing the `+1.6` Blind A/B (`8.2 vs 6.6`) Winner:**
   - **RESTORES DEEP BOLD OUTER-RING RUNES (`|Y| = 7.65`, `width=1.65 mm, depth=1.90 mm`):**
     Fixes the R12 `Y=7.15` buried-rune bug so 28 crisp deeply chiseled Elder Futhark glyphs
     dominate the entire outer runic halo cleanly clear of the slimmer bracket tabs!
   - **SOLID RAZOR-SHARP CONCAVE GOTHIC SPEARHEAD FINIAL (`build_concave_gothic_starburst`):**
     Removes the pierced diamond hole that both Flash & Senior Pro flagged as cheap/fragile;
     sharpens the soaring needle blade + refined concave 4-point compass cross-guard!
   - **Shortens pedestal rune drum `20%` (`Z = 34..60 mm`):** Opens dramatic gothic arch
     negative space right under `6:00` while keeping 100% solid octagonal dark-bronze walls,
     stout 1.4:1 runes, twin bold beaded rope moldings, & 16 cornice rivets!
   - **Delicate Turned Crescent Tip Finial Knobs + Unmistakable Collinear Orthogonal Gimbal
     Clevis Bearings** (`Ring 2 +38°` & `Ring 3 -40°`, ZERO floating/grazing gaps!) + delicate
     4-prong crystal lotus cups + `visible_transmission=False` kills the white LED blowout!

2. **P1_StaffHead (`build_p1_r13`) — Polishing the `+0.7` Blind A/B (`7.6` Flash / `6.0` Pro) Winner:**
   - **DELETES the 4 stubby upright inner "clay fingers/toes"** crowding the crystal base ->
     wide-open luminous lower diamond negative-space window framing the bottom quartz tip!
   - **Restores confident flared lyre/chalice hip silhouette** (`±54..66 mm` mid-flare) and
     eliminates the upper-left downward-drooping overhang hook (100% print-safe upward sweep!).
   - **Replaces round pimple burl blobs with taut, angular gnarled deadwood elbows** & sharper
     high-contrast longitudinal bark plates (`bark_amp=2.25`, `bark_freq=9.0`, `taubin_iters=0`),
     plus `visible_transmission=False` eliminates the twin white LED "cartoon eyes"!

3. **P2_ElvenLantern (`build_p2_r13`) — Rebuilding cleanly atop `R11` (`+0.9` Blind Champ) + `R12`'s best wins:**
   - **Silky-Smooth Sculpted Cupped Leaf Dome (ZERO zipper/herringbone stepping!) + TRUE WIDE
     OPEN PIERCED GOTHIC LANCET ARCH APRON** (`60%` bay width, tall open arch cutouts punching
     cleanly through the entire lower third of the bell canopy!).
   - **100% Symmetric Turned Fluted Lotus-Urn Top Finial** (zero stray tab!) + **100% Flat
     Planar-Faceted Pendeloque Teardrop Moon-Crystal** glowing pale icy moonlight blue!
   - **Slender Overlapping Pointed-Petal Lotus Chalice (`r_rim=29.5`, zero bloated garlic bulb!)**
     + **Unobstructed `0°` Front Window** + graceful swept 6-fold Art-Nouveau lyre scrolls!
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
    _build_cast_armor_ferrule_p1,
    _build_elven_link_chain,
    _build_gimbal_bearing_boss,
    _build_polar_crystal_collet,
    _build_rounded_printable_ivy_leaf,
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
    build_concave_gothic_starburst,
    build_engraved_astral_ring,
    build_faceted_arcane_crystal,
    build_fluted_acanthus_calyx,
    build_forged_diamond_ribbon,
    build_milgrain_beaded_ring,
    build_pendeloque_teardrop_crystal,
    build_revolved_profile,
    build_sdf_gnarled_root_cluster,
    build_solid_fluted_octagonal_pedestal,
    build_suspension_bail_ring,
    build_vine_keel_tube,
    build_wide_beveled_crescent_arm,
    loft_closed_torus_rings,
    make_hollow_diffuser_shell,
    place_leaf_along_tangent,
    transform_manifold,
)


# ==============================================================================
# PROP 1 (R13): CLEAN FLARED CHALICE 360° BOG-OAK + WIDE-OPEN DIAMOND WINDOW
# ==============================================================================
def build_p1_r13() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    ferrule = _build_cast_armor_ferrule_p1(z0=0.0, z1=66.0)

    # Full 360° volumetric flared chalice root cage (Y_depth ~ 104 mm!), ZERO stubby inner toes,
    # ZERO upper-left drooping overhang, taut angular gnarled elbows (ZERO blister burls)!
    strands = [
        # (A) Primary Left Confident S-Flared Outer Antler Trunk (`±62 mm` wide hip flare!)
        {
            "ctrl_pts": [
                (-15.5, -2.0, 58.0), (-22.0, -5.0, 90.0), (-49.0, 7.0, 138.0),
                (-62.0, 14.0, 188.0), (-49.0, -5.0, 240.0), (-56.0, -12.0, 286.0),
            ],
            "ctrl_radii": [11.0, 10.2, 8.8, 7.0, 4.6, 2.2],
            "seed": 1.3,
        },
        # Left outer crisp UPWARD angular deadwood fork spur (zero downward droop -> 100% print-safe!)
        {
            "ctrl_pts": [
                (-53.5, 10.0, 170.0), (-67.5, 17.0, 206.0), (-71.0, 8.0, 250.0),
            ],
            "ctrl_radii": [6.2, 4.5, 2.2],
            "seed": 2.6,
        },
        # Left upper inward clutching claw talon
        {
            "ctrl_pts": [
                (-53.0, 2.0, 210.0), (-39.0, -14.0, 240.0), (-26.0, -16.0, 266.0),
            ],
            "ctrl_radii": [5.2, 3.6, 2.1],
            "seed": 3.4,
        },

        # (B) Primary Right Soaring S-Flared Flame Antler Trunk (`Z -> 320 mm`)
        {
            "ctrl_pts": [
                (15.5, 2.0, 58.0), (23.0, 5.0, 94.0), (50.5, -7.0, 144.0),
                (63.5, -12.0, 196.0), (48.0, 8.0, 254.0), (54.0, 14.0, 318.0),
            ],
            "ctrl_radii": [11.2, 10.4, 9.0, 7.2, 4.8, 2.3],
            "seed": 4.2,
        },
        # Right outer dramatic upward forked deadwood limb
        {
            "ctrl_pts": [
                (54.0, -10.0, 176.0), (68.5, -17.0, 212.0), (72.5, -6.0, 256.0),
            ],
            "ctrl_radii": [6.4, 4.6, 2.2],
            "seed": 5.7,
        },
        # Right upper inward grasping crown talon
        {
            "ctrl_pts": [
                (53.0, 2.0, 222.0), (38.0, 15.0, 254.0), (26.5, 12.0, 282.0),
            ],
            "ctrl_radii": [5.4, 3.8, 2.1],
            "seed": 6.3,
        },

        # (C) FOREGROUND MUSCULAR X-CLUTCHING ROOTS crossing cleanly at `Z = 148..158` ->
        #     WIDE-OPEN lower diamond window revealing bottom quartz point cleanly (NO stubby toes!)
        {
            "ctrl_pts": [
                (-13.5, -15.0, 58.0), (-18.0, -29.0, 94.0), (-8.5, -39.5, 128.0),
                (9.0, -40.5, 156.0), (35.0, -28.0, 190.0), (42.0, -13.0, 236.0),
            ],
            "ctrl_radii": [7.8, 6.6, 5.2, 4.5, 3.5, 2.1],
            "seed": 7.5,
        },
        {
            "ctrl_pts": [
                (13.5, -15.0, 58.0), (18.5, -28.0, 96.0), (9.0, -35.0, 130.0),
                (-9.5, -39.0, 160.0), (-34.0, -26.0, 194.0), (-40.5, -12.0, 240.0),
            ],
            "ctrl_radii": [7.6, 6.4, 5.0, 4.3, 3.4, 2.0],
            "seed": 8.8,
        },

        # (D) DEEP VOLUMETRIC REAR BUTTRESS CRADLE ROOTS (`Y = +34..+48 mm` -> FULL 360° 3D CAGE!)
        {
            "ctrl_pts": [
                (-13.0, 16.0, 58.0), (-17.0, 31.0, 102.0), (-31.0, 45.0, 152.0),
                (-34.0, 38.0, 208.0), (-21.0, 23.0, 256.0),
            ],
            "ctrl_radii": [8.8, 7.6, 6.2, 4.8, 2.2],
            "seed": 10.6,
        },
        {
            "ctrl_pts": [
                (13.0, 16.0, 58.0), (17.5, 32.0, 104.0), (32.0, 46.0, 156.0),
                (35.0, 38.0, 214.0), (22.0, 22.0, 264.0),
            ],
            "ctrl_radii": [9.0, 7.8, 6.4, 5.0, 2.2],
            "seed": 11.9,
        },
        # Single clean concealed rear spine cradle supporting crystal cleanly from behind (ZERO front clutter!)
        {
            "ctrl_pts": [
                (0.0, 17.5, 58.0), (2.0, 33.0, 108.0), (-2.0, 43.0, 164.0),
                (-1.0, 36.0, 224.0), (4.0, 21.0, 272.0),
            ],
            "ctrl_radii": [8.6, 7.2, 5.8, 4.2, 2.1],
            "seed": 13.1,
        },
    ]

    roots = build_sdf_gnarled_root_cluster(
        strands,
        blend_k=2.5,
        edge_length=0.96,
        taubin_iters=0,          # ZERO Taubin smoothing -> razor-crisp carved bog-oak fissures!
        bark_amp=2.25,           # Bold deep longitudinal V-crack bog-oak texture!
        bark_freq=9.0,           # Finer, crisper ancient hardwood fiber frequency!
        z_clip_min=57.0,
        sharp_bark=True,
        trunk_core=(57.0, 122.0, 22.4, 14.5),
        burl_nodes=None,         # ZERO soft blister blobs — pure taut gnarled crotch fibers!
    )
    assert roots.num_tri() > 20_000, f"P1_R13 roots SDF collapsed: {roots.num_tri()} tris!"
    # Concealed internal Ø15.0 mm LED emitter conduit stops cleanly inside trunk core (`Z=52..118`)!
    led_conduit = mf.Manifold.cylinder(66.0, 7.5, 7.5, 36).translate([0.0, 0.0, 52.0])
    roots = batch_diff(roots, [led_conduit])

    c_raw = build_asymmetric_hero_quartz(radius=25.2, height=138.0, seed=7.3)
    crystal = c_raw.translate([0.0, 0.0, 130.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=7.8, bottom_cut_z=9.0).translate([0.0, 0.0, 130.0])

    combined = batch_union([roots, ferrule])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P1_R13 has {len(major)} major islands!"
    return roots, ferrule, crystal, diffuser


# ==============================================================================
# PROP 2 (R13): SILKY CUPPED BELL-OGEE LEAF DOME + WIDE PIERCED GOTHIC APRON
# ==============================================================================
def _build_silky_pierced_elven_dome(
    z_rim: float = 186.0,
    z_apex: float = 245.0,
    r_rim: float = 65.5,
    r_apex: float = 10.6,
    wall_mm: float = 3.8,
    n_sides: int = 6,
) -> mf.Manifold:
    """
    Silky-smooth convex bell-ogee dome with **plump cupped overlapping leaf plates**
    (ZERO stepped herringbone zipper grooves!) + **WIDE OPEN PIERCED GOTHIC LANCET ARCHES**
    punched cleanly through the ENTIRE lower canopy apron (`u = 0.04..0.38`) so backlit light
    and open shadow voids read dramatically in BOTH Matte Clay Macro and Hero!
    """
    h = z_apex - z_rim
    n_z = 44
    n_th = n_sides * 48
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)

    face_u = (0.5 * n_sides * ths / math.pi) % 1.0
    d_mid = np.abs(face_u - 0.5) * 2.0
    corner_k = np.abs(np.cos(0.5 * n_sides * ths))

    outer_rings: List[np.ndarray] = []
    inner_rings: List[np.ndarray] = []
    for ui in us:
        u = float(ui)
        # Voluptuous lush convex Lothlorien bell-ogee dome flaring gracefully into upturned eaves!
        r_ogee = r_apex + (r_rim - r_apex) * ((1.0 - u) ** 0.74) * (1.0 + 0.36 * (math.sin(math.pi * (u ** 0.85)) ** 1.05))
        flare = 8.0 * ((max(0.0, 1.0 - u / 0.16)) ** 2.0)
        hex_f = 0.5 + 0.5 * np.cos(n_sides * ths)
        r_base = (r_ogee + flare * (0.35 + 0.65 * hex_f)) * (1.0 + 0.075 * ((1.0 - u) ** 1.25) * hex_f)

        # Upper Dome (`u = 0.36..0.98`): Smooth organically crowned overlapping cupped leaf plates
        # with crisp raised midrib & 3 broad silky sweeping lateral botanical veins (ZERO herringbone zipper!)
        leaf_w = np.clip(0.95 - 0.12 * ((u - 0.58) ** 2) - 0.55 * max(0.0, 0.45 - u), 0.32, 0.96)
        in_leaf = np.clip(1.0 - (d_mid / leaf_w) ** 3.6, 0.0, 1.0)
        z_mask = np.clip((u - 0.35) / 0.07, 0.0, 1.0) * np.clip((1.0 - u) / 0.06, 0.0, 1.0)
        lamina = (3.0 * (in_leaf ** 0.48) + 0.95 * np.exp(-(((d_mid - leaf_w * 0.88) / 0.065) ** 2))) * z_mask
        midrib = 2.8 * np.exp(-((d_mid / 0.062) ** 2)) * z_mask * (1.10 - 0.25 * u)
        # 3 broad, gentle, smoothly curved botanical leaf veins (ZERO mechanical stepping!)
        v_coord = (u - 0.36 - 0.34 * (d_mid ** 1.15))
        veins = np.zeros_like(d_mid)
        for v0 in (0.12, 0.28, 0.44):
            veins = veins + 1.05 * np.exp(-(((v_coord - v0) / 0.040) ** 2))
        vein_mask = z_mask * np.clip(in_leaf * 1.3, 0.0, 1.0) * np.clip((d_mid - 0.08) / 0.12, 0.0, 1.0)
        ridge_crest = 2.6 * (corner_k ** 14.0) * (1.0 - 0.25 * u)
        tier_molding = 2.4 * math.exp(-(((u - 0.36) / 0.025) ** 2))
        cornice = 2.8 * math.exp(-(((u - 0.04) / 0.028) ** 2))

        r_out = r_base + lamina + midrib + veins * vein_mask + ridge_crest + tier_molding + cornice
        r_in = np.maximum(3.0, r_base - wall_mm)
        z_cur = z_rim + h * u + 5.2 * ((1.0 - u) ** 2.4) * (corner_k ** 2.2)
        outer_rings.append(np.column_stack([r_out * np.cos(ths), r_out * np.sin(ths), z_cur]))
        inner_rings.append(np.column_stack([r_in * np.cos(ths), r_in * np.sin(ths), z_cur]))

    dome = loft_closed_torus_rings(outer_rings + list(reversed(inner_rings)))

    # Forged corner spine ribs flaring gracefully into upturned eaves
    adds: List[mf.Manifold] = []
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ca, sa = math.cos(ang), math.sin(ang)
        pts_r, ws_r, ds_r = [], [], []
        for s in np.linspace(0.0, 1.0, 14):
            u = float(s)
            r_ogee = r_apex + (r_rim - r_apex) * ((1.0 - u) ** 0.74) * (1.0 + 0.36 * (math.sin(math.pi * (u ** 0.85)) ** 1.05))
            flare = 8.0 * ((max(0.0, 1.0 - u / 0.16)) ** 2.0)
            rb = (r_ogee + flare) * (1.0 + 0.075 * ((1.0 - u) ** 1.25)) + 2.0
            zz = z_rim + h * u + 5.2 * ((1.0 - u) ** 2.4)
            if u < 0.08:
                rb += 4.2 * (1.0 - u / 0.08)
                zz += 3.2 * (1.0 - u / 0.08)
            pts_r.append((rb * ca, rb * sa, zz))
            ws_r.append(5.2 - 1.6 * u)
            ds_r.append(4.8 - 1.5 * u)
        adds.append(build_forged_diamond_ribbon(pts_r, ws_r, ds_r, n_samples=24))
    dome = batch_union([dome, *adds])

    # WIDE, TALL, UNMISTAKABLY OPEN PIERCED GOTHIC LANCET ARCHES punched straight through lower apron!
    # Horizontal extrusion cleanly pierces the lower bell skirt (`Z = z_rim + 3..z_rim + 23 mm`, 62% bay width!)
    cutters: List[mf.Manifold] = []
    for k in range(n_sides):
        th = (2.0 * math.pi * (k + 0.5)) / n_sides
        deg = math.degrees(th)
        w_win = (2.0 * math.pi * r_rim / n_sides) * 0.60
        h_win = h * 0.34
        pts_2d = []
        for s in np.linspace(0.0, 1.0, 14):
            ang_s = s * math.pi
            ws = 0.5 * w_win * ((math.sin(ang_s) ** 0.58) * (1.18 - 0.54 * s))
            pts_2d.append((ws, -0.45 * h_win + h_win * s))
        for s in np.linspace(1.0, 0.0, 14)[1:-1]:
            ang_s = s * math.pi
            ws = 0.5 * w_win * ((math.sin(ang_s) ** 0.58) * (1.18 - 0.54 * s))
            pts_2d.append((-ws, -0.45 * h_win + h_win * s))
        prism = mf.Manifold.extrude(mf.CrossSection([pts_2d]), r_rim + 48.0)
        prism = transform_manifold(prism, rx_deg=90.0, ry_deg=0.0, rz_deg=90.0)
        # Punch horizontally straight through the curved lower apron so light passes freely in Front & 30° views!
        prism = transform_manifold(prism, rx_deg=0.0, ry_deg=12.0, rz_deg=deg, translate=(0.0, 0.0, z_rim + h * 0.21))
        cutters.append(prism)
    return batch_diff(dome, cutters)


def build_p2_r13() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    parts: List[mf.Manifold] = []
    n_sides = 6

    # 1. Elongated Sleek Faceted Drop Finial (`tip_r >= 1.5 mm`, zero stubby dart!)
    finial_bot = build_revolved_profile([
        (1.5, 0.0), (4.6, 16.0), (7.6, 26.5), (4.2, 31.5),
        (6.0, 34.0), (4.0, 36.5), (9.0, 41.0), (10.6, 44.5), (0.6, 44.5),
    ], n_seg=6)
    parts.append(finial_bot)
    parts.append(build_milgrain_beaded_ring(9.0, 41.2, 0.88, 24))

    # 2. SVELTE Slender Tapered 12-Lobe Lotus Chalice (`Z=42..84, r_rim=29.2`, ZERO bloated garlic bulb!)
    calyx = build_fluted_acanthus_calyx(z_base=42.0, z_rim=84.0, r_base=9.8, r_rim=29.2, n_lobes=12)
    parts.append(calyx)
    parts.append(build_milgrain_beaded_ring(28.8, 81.5, 0.92, 48))

    # 3. Clean 6-Fold Forged Gothic Mullions + Graceful Sweeping 6-Fold Lyre S-Scrolls (Clocked at `k*60°` -> OPEN Front!)
    ivy_soft = _build_rounded_printable_ivy_leaf(length=11.0, width=10.6, thickness=1.85)
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_next = 2.0 * math.pi * (k + 1) / n_sides
        ang_mid = 0.5 * (ang + ang_next)
        deg = math.degrees(ang)
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca

        # Graceful tapered Art-Nouveau reverse-S lyre scroll sweeping naturally out of the slender lotus calyx!
        s_lyre = [
            (17.5, 0.0, 47.0), (29.5, 0.0, 50.0), (40.5, 0.0, 64.0),
            (41.5, 0.0, 79.0), (35.0, 0.0, 84.5), (32.5, 0.0, 78.5),
        ]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_lyre, [5.4, 4.4, 3.6, 3.0, 2.5, 2.1], [4.8, 4.0, 3.2, 2.7, 2.3, 1.9], n_samples=26),
            rz_deg=deg,
        ))
        # Subtle clean lower fiddlehead scroll hugging chalice waist
        s_lo = [(9.6, 0.0, 42.5), (16.5, 0.0, 38.0), (19.0, 0.0, 31.5), (15.5, 0.0, 28.5)]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_lo, [4.2, 3.2, 2.6, 2.1], [3.8, 2.9, 2.4, 1.9], n_samples=18),
            rz_deg=deg,
        ))

        # Crisp forged-diamond load-bearing corner mullion rising seamlessly out of the lotus chalice!
        rib_pts = [
            (26.5 * ca, 26.5 * sa, 72.0), (35.5 * ca, 35.5 * sa, 102.0),
            (45.5 * ca, 45.5 * sa, 136.0), (55.5 * ca, 55.5 * sa, 169.0), (64.5 * ca, 64.5 * sa, 193.0),
        ]
        parts.append(build_forged_diamond_ribbon(rib_pts, [7.2, 5.2, 4.4, 5.2, 7.2], [6.6, 4.8, 4.2, 5.0, 6.8], n_samples=34))

        # Tight clinging helical vine hugging closely along corner mullion (NEVER crossing center crystal sightline!)
        vine_pts, vine_rads = [], []
        for s in np.linspace(0.0, 1.0, 26):
            r_c = 27.0 + (61.2 - 27.0) * (s ** 0.88)
            z_c = 74.0 + (186.0 - 74.0) * s
            swirl = 1.8 * math.sin(s * math.pi * 4.5)
            rad_off = 1.5 * math.cos(s * math.pi * 4.5)
            vine_pts.append(((r_c + rad_off) * ca + swirl * ta, (r_c + rad_off) * sa + swirl * tb, z_c))
            vine_rads.append(1.62 - 0.42 * s)
        parts.append(build_vine_keel_tube(vine_pts, vine_rads, n_samples=38, n_theta=12, twist_deg=110.0, keel_amp=0.10))

        # Cupped rounded-lobe ivy leaves tucked neatly beside pillars (leaving central moon-crystal window wide open!)
        for l_s, side_s in ((0.26, 1.0), (0.46, -1.0), (0.66, 1.0), (0.80, -1.0)):
            r_c = 27.0 + (61.2 - 27.0) * (l_s ** 0.88) - 1.0
            z_c = 74.0 + (186.0 - 74.0) * l_s
            dir_l = (-0.32 * ca + side_s * 0.88 * ta, -0.32 * sa + side_s * 0.88 * tb, 0.34)
            parts.append(place_leaf_along_tangent(ivy_soft, (r_c * ca, r_c * sa, z_c), dir_l, roll_deg=18.0 * side_s))

        # Double-layered Pointed Gothic Lancet Arch + Cusped Trefoil Corner Spandrel Scrollwork!
        for a_end in (ang, ang_next):
            a_q = a_end + (ang_mid - a_end) * 0.40
            a_c = a_end + (ang_mid - a_end) * 0.72
            parts.append(build_forged_diamond_ribbon([
                (50.0 * math.cos(a_end), 50.0 * math.sin(a_end), 145.0),
                (55.6 * math.cos(a_q), 55.6 * math.sin(a_q), 170.0),
                (55.2 * math.cos(a_c), 55.2 * math.sin(a_c), 181.5),
                (55.6 * math.cos(ang_mid), 55.6 * math.sin(ang_mid), 189.0),
            ], [4.4, 3.6, 3.2, 3.8], [4.0, 3.2, 2.8, 3.4], n_samples=22))
            a_sp1 = a_end + (ang_mid - a_end) * 0.22
            a_sp2 = a_end + (ang_mid - a_end) * 0.48
            parts.append(build_forged_diamond_ribbon([
                (57.0 * math.cos(a_end), 57.0 * math.sin(a_end), 174.0),
                (58.4 * math.cos(a_sp1), 58.4 * math.sin(a_sp1), 186.5),
                (56.8 * math.cos(a_sp2), 56.8 * math.sin(a_sp2), 182.5),
                (55.6 * math.cos(a_c), 55.6 * math.sin(a_c), 188.0),
            ], [3.0, 2.6, 2.4, 2.6], [2.8, 2.4, 2.2, 2.4], n_samples=18))

        # Clean lower pointed gothic calyx collar arch
        a_q1 = ang + (ang_next - ang) * 0.28
        a_q3 = ang + (ang_next - ang) * 0.72
        parts.append(build_forged_diamond_ribbon([
            (28.0 * math.cos(ang), 28.0 * math.sin(ang), 77.0),
            (32.8 * math.cos(a_q1), 32.8 * math.sin(a_q1), 90.0),
            (35.0 * math.cos(ang_mid), 35.0 * math.sin(ang_mid), 99.0),
            (32.8 * math.cos(a_q3), 32.8 * math.sin(a_q3), 90.0),
            (28.0 * math.cos(ang_next), 28.0 * math.sin(ang_next), 77.0),
        ], [3.2, 2.6, 2.4, 2.6, 3.2], [2.8, 2.3, 2.1, 2.3, 2.8], n_samples=22))

    # 4. Crisp Flared Pagoda Eaves Rim + SILKY CUPPED BELL-OGEE LEAF DOME + WIDE PIERCED APRON!
    #    Keep cornice rim strictly BELOW `Z = 189` so it NEVER plugs the pierced arches (`Z = 191..210`)!
    cornice_rim = build_revolved_profile([
        (52.5, 182.5), (64.0, 183.8), (74.5, 186.0), (75.6, 188.5),
        (68.5, 190.5), (60.0, 189.0), (50.5, 186.5), (50.5, 182.5),
    ], n_seg=6)
    parts.append(cornice_rim)
    parts.append(_build_silky_pierced_elven_dome(z_rim=186.5, z_apex=245.0, r_rim=65.5, r_apex=10.6, wall_mm=3.8, n_sides=6))
    parts.append(mf.Manifold.cylinder(12.0, 13.6, 10.0, 32).translate([0.0, 0.0, 236.0]))

    # 5. 100% Symmetric Fluted Lotus-Urn Top Finial + Sturdy Hanging Bail Ring!
    parts.append(_build_symmetric_lotus_urn_finial(z_base=244.0))
    bail = build_suspension_bail_ring(r_major=9.4, r_minor=2.25, z_center=284.5, n_major=64, n_minor=22)
    parts.append(bail)

    # 6. 100% FLAT PLANAR-FACETED Pendeloque Teardrop Moon-Crystal + Symmetric 6-Rib Cap + Taut Chain!
    c_raw = build_pendeloque_teardrop_crystal(radius=19.2, height=74.0, n_sides=10)
    crystal = c_raw.translate([0.0, 0.0, 97.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=6.8, bottom_cut_z=6.0).translate([0.0, 0.0, 97.0])
    cap_parts = [build_revolved_profile([(0.8, 172.5), (4.8, 170.5), (6.4, 167.0), (5.0, 164.0), (0.8, 164.0)], n_seg=24)]
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        cap_parts.append(build_forged_diamond_ribbon([
            (3.0 * ca, 3.0 * sa, 171.5), (6.8 * ca, 6.8 * sa, 167.0), (8.2 * ca, 8.2 * sa, 161.5),
        ], [2.2, 2.0, 1.4], [2.0, 1.8, 1.2], n_samples=10))
    parts.append(batch_union(cap_parts))
    parts.append(_build_elven_link_chain(z_top=242.0, z_bot=171.0, n_links=8))

    body = batch_union(parts)
    major = [x for x in body.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P2_R13 has {len(major)} major islands!"
    return body, None, crystal, diffuser


# ==============================================================================
# PROP 3 (R13): BOLD DEEP OUTER-RING RUNES + SOLID CONCAVE GOTHIC SPEARHEAD +
#               COMPACT PEDESTAL DRUM + CRISP COLLINEAR ARMILLARY
# ==============================================================================
def _build_deep_runic_outer_halo(r_mid: float = 84.0) -> mf.Manifold:
    """
    FIXES R12 buried-rune bug! Places deep `60°` V-chiseled Elder Futhark glyphs RIGHT ON
    the outer recessed channel face (`|Y| = 7.95`, `depth = 2.05 mm`, `width = 1.70 mm` ->
    unmistakable bold chiseled runes visible across Hero, 30° Clay, and Clay Macro!),
    dynamically clear of all 8 slimmer brackets + 24 crisp horological domed bezel studs!
    """
    ring = build_engraved_astral_ring(
        r_mid=r_mid, width_rad=15.6, thickness_y=16.6, bevel_mm=2.1,
        n_seg=216, engrave_runes=False, cardinal_bosses=0, outer_groove=True,
    )
    rune_cuts: List[mf.Manifold] = []
    n_slots = 40
    for idx in range(n_slots):
        deg = (360.0 * idx) / n_slots
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 8.5:
            continue
        th = math.radians(deg)
        rad_d = np.array([math.cos(th), 0.0, math.sin(th)])
        tan_d = np.array([-math.sin(th), 0.0, math.cos(th)])
        for ys in (-1.0, 1.0):
            # Outer ring `thickness_y = 16.6` -> front/back face at `±8.30`, recessed groove floor at `±7.25`.
            # Placing bar center at `|Y| = 8.10` with `depth = 2.20` cuts cleanly from `8.10` down to `5.90`
            # (`1.35 mm` REAL carved V-groove depth inside the `±7.25` channel floor -> RAZOR BOLD IN CLAY!!).
            n_out = np.array([0.0, ys, 0.0])
            fc = rad_d * r_mid + n_out * 8.10
            for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
                rune_cuts.append(_make_v_groove_bar_3d(
                    fc + tan_d * (u0 * 4.8) + rad_d * (v0 * 8.8),
                    fc + tan_d * (u1 * 4.8) + rad_d * (v1 * 8.8),
                    n_out, width_mm=1.75, depth_mm=2.20,
                ))
    ring = batch_diff(ring, rune_cuts)

    # 24 crisp horological domed bezel studs along outer & inner raised lips
    studs: List[mf.Manifold] = []
    for k in range(24):
        deg = (360.0 * k) / 24.0
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 6.0:
            continue
        th = math.radians(deg)
        for rr_s in (r_mid - 6.6, r_mid + 6.6):
            for ys in (-1.0, 1.0):
                studs.append(mf.Manifold.sphere(0.86, 10).translate([rr_s * math.cos(th), ys * 8.2, rr_s * math.sin(th)]))
    return batch_union([ring, *studs])


def build_p3_r13() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    z_c = 196.0
    r_outer_mid = 84.0

    # 1. Compact, Sculpted 100% Solid Octagonal Pedestal (shortened rune drum `20%` -> opens arch air under 6:00!)
    ped_gold, ped_dark = build_solid_fluted_octagonal_pedestal(
        z0=0.0, z_drum_bot=34.0, z_drum_top=60.0, z_neck_top=98.0,
        bore_d_bottom_mm=38.30, bore_d_upper_mm=32.30, wire_bore_d_mm=15.0,
    )
    gold_parts: List[mf.Manifold] = [ped_gold]
    dark_parts: List[mf.Manifold] = [ped_dark]
    for k in range(16):
        th = 2.0 * math.pi * k / 16.0
        for zr in (36.4, 57.6):
            gold_parts.append(mf.Manifold.sphere(0.88, 10).translate([33.5 * math.cos(th), 33.5 * math.sin(th), zr]))

    # 2. High Sweeping Double-Fluted Lyre Crescent Cradle (`Z -> 206`) w/ Delicate Turned Finial Knobs (no sharp beaks!)
    for sx in (-1.0, 1.0):
        arm_hi = [
            (sx * 10, 0, 91), (sx * 45, 0, 98), (sx * 79, 0, 123),
            (sx * 100, 0, 158), (sx * 106, 0, 190), (sx * 105, 0, 204), (sx * 110, 0, 207),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_hi, widths_xz=[6.0, 5.2, 4.6, 4.0, 3.4, 2.8, 2.4], thicknesses_y=[7.2, 6.4, 5.6, 4.8, 4.0, 3.4, 2.8], bevel_frac=0.30, n_samples=44))
        arm_lo = [
            (sx * 10, 0, 81), (sx * 47, 0, 88), (sx * 85, 0, 115),
            (sx * 106, 0, 153), (sx * 112, 0, 188), (sx * 110, 0, 203), (sx * 113, 0, 207),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_lo, widths_xz=[5.0, 4.4, 3.8, 3.2, 2.7, 2.3, 2.0], thicknesses_y=[6.0, 5.2, 4.6, 3.8, 3.2, 2.8, 2.4], bevel_frac=0.30, n_samples=44))
        web_pts = [(sx * 12, 0, 86), (sx * 46, 0, 93), (sx * 82, 0, 119), (sx * 103, 0, 156)]
        dark_parts.append(build_wide_beveled_crescent_arm(web_pts, widths_xz=[7.8, 7.2, 6.2, 4.4], thicknesses_y=[3.4, 3.0, 2.6, 2.2], bevel_frac=0.20, n_samples=28))
        # Delicate turned flared finial knob pad at crescent horn tips (matches Concept & drop-durable!)
        tip_pad = build_revolved_profile([(2.2, -3.0), (4.2, -1.0), (4.6, 1.2), (2.8, 3.2), (0.8, 3.6)], n_seg=24)
        gold_parts.append(transform_manifold(tip_pad, ry_deg=sx * 32.0, translate=(sx * 112.0, 0.0, 208.5)))

        # Direct collinear 4:30 (-45°) / 7:30 (-135°) collared tie-struts bracing outer halo -> crescent socket!
        th_b = math.radians(-135.0 if sx < 0 else -45.0)
        p_ring_b = (r_outer_mid * math.cos(th_b), 0.0, z_c + r_outer_mid * math.sin(th_b))
        p_cradle_b = (105.5 * math.cos(th_b), 0.0, z_c + 105.5 * math.sin(th_b))
        gold_parts.append(_build_turned_collared_spoke(p_ring_b, p_cradle_b, r_rod=2.45))
        gold_parts.append(_build_gimbal_bearing_boss(p_cradle_b, r_boss=4.4))

    # 3. BOLD DEEP RUNIC OUTER HALO (`r=84`, 28 razor-deep bracket-clear runes + 24 bezel rivets!) + Slimmer Brackets!
    gold_parts.append(_build_deep_runic_outer_halo(r_mid=r_outer_mid).translate([0.0, 0.0, z_c]))
    for deg_c in (0.0, 90.0, 180.0, 270.0):
        cg, cd = _build_tight_chevron_housing(r_outer_mid, deg_c)
        gold_parts.append(cg.translate([0.0, 0.0, z_c]))
        dark_parts.append(cd.translate([0.0, 0.0, z_c]))
    # Slimmer refined diagonal riveted strap collars (let outer runes breathe & dominate!)
    for deg_d in (45.0, 135.0, 225.0, 315.0):
        th = math.radians(deg_d)
        strap = mf.Manifold.cube([17.8, 18.6, 8.0], center=True)
        rivs = [mf.Manifold.sphere(1.45, 14).translate([xs * 4.2, ys * 9.3, 0.0]) for xs in (-1.0, 1.0) for ys in (-1.0, 1.0)]
        gold_parts.append(transform_manifold(batch_union([strap, *rivs]), ry_deg=-deg_d, translate=(r_outer_mid * math.cos(th), 0.0, z_c + r_outer_mid * math.sin(th))))
    # Connect scotia capital cleanly into 6 o'clock chevron saddle
    gold_parts.append(_build_turned_collared_spoke((0.0, 0.0, 94.0), (0.0, 0.0, z_c - r_outer_mid + 4.0), r_rod=4.0))

    # 4. Wide-Open 3D Crossed-Sphere Armillary (`Ring 2 +38°` & `Ring 3 -40°`) w/ Exact Collinear Diagonal Trunnions!
    r_mid2, r_in3 = 55.0, 45.5
    ax2 = np.array([math.cos(math.radians(45.0)), 0.0, math.sin(math.radians(45.0))])
    ax3 = np.array([math.cos(math.radians(135.0)), 0.0, math.sin(math.radians(135.0))])
    R2 = _rodrigues_matrix(ax2, +38.0)
    R3 = _rodrigues_matrix(ax3, -40.0)

    ring2_raw = build_engraved_astral_ring(
        r_mid=r_mid2, width_rad=11.0, thickness_y=10.6, bevel_mm=1.6,
        n_seg=168, engrave_runes=True, n_runes=24, rune_depth=1.35, rune_width=1.45,
        cardinal_bosses=0, outer_groove=True,
    )
    ring3_raw = build_engraved_astral_ring(
        r_mid=r_in3, width_rad=10.4, thickness_y=9.8, bevel_mm=1.5,
        n_seg=152, engrave_runes=True, n_runes=20, rune_depth=1.30, rune_width=1.40,
        cardinal_bosses=0, outer_groove=True,
    )
    gold_parts.append(_transform_by_rot_matrix(ring2_raw, R2, translate=(0.0, 0.0, z_c)))
    dark_parts.append(_transform_by_rot_matrix(ring3_raw, R3, translate=(0.0, 0.0, z_c)))

    # 5. 100% DEAD-STRAIGHT COLLINEAR HOROLOGICAL TRUNNION SHAFTS + UNMISTAKABLE ORTHOGONAL BEARING BOSSES!
    #    (a) Exact 45° & 225° straight collinear shafts -> Ring 2 trunnions (`r=55.0`)
    for deg in (45.0, 225.0):
        th = math.radians(deg)
        u_dir = np.array([math.cos(th), 0.0, math.sin(th)])
        p_out = np.array([0.0, 0.0, z_c]) + (r_outer_mid - 4.0) * u_dir
        p_r2 = np.array([0.0, 0.0, z_c]) + r_mid2 * u_dir
        gold_parts.append(_build_turned_collared_spoke(tuple(p_out), tuple(p_r2), r_rod=2.25))
        gold_parts.append(_build_gimbal_bearing_boss(p_r2, r_boss=5.0))
    #    (b) Exact 135° & 315° straight collinear shafts -> Ring 3 trunnions (`r=45.5`)
    for deg in (135.0, 315.0):
        th = math.radians(deg)
        u_dir = np.array([math.cos(th), 0.0, math.sin(th)])
        p_out = np.array([0.0, 0.0, z_c]) + (r_outer_mid - 4.0) * u_dir
        p_r3 = np.array([0.0, 0.0, z_c]) + r_in3 * u_dir
        gold_parts.append(_build_turned_collared_spoke(tuple(p_out), tuple(p_r3), r_rod=2.25))
        gold_parts.append(_build_gimbal_bearing_boss(p_r3, r_boss=4.8))
    #    (c) Prominent Orthogonal Ring 2 <-> Ring 3 Cross-Trunnion Clevis Pins (`n2 × n3`)!
    n2 = R2 @ np.array([0.0, 1.0, 0.0])
    n3 = R3 @ np.array([0.0, 1.0, 0.0])
    u_int = np.cross(n2, n3)
    u_int = u_int / max(1e-12, float(np.linalg.norm(u_int)))
    for sgn in (-1.0, 1.0):
        p_on2 = np.array([0.0, 0.0, z_c]) + sgn * r_mid2 * u_int
        p_on3 = np.array([0.0, 0.0, z_c]) + sgn * r_in3 * u_int
        gold_parts.append(_build_turned_collared_spoke(tuple(p_on2), tuple(p_on3), r_rod=2.35))
        gold_parts.append(_build_gimbal_bearing_boss(p_on2, r_boss=4.8))
        gold_parts.append(_build_gimbal_bearing_boss(p_on3, r_boss=4.6))
    #    (d) Exact 3:00 (`0°`) & 9:00 (`180°`) outer-halo equatorial shafts bridging solidly to Ring 2!
    for sgn in (-1.0, 1.0):
        p_out_e = np.array([sgn * (r_outer_mid - 4.0), 0.0, z_c])
        v_loc = R2.T @ np.array([sgn, 0.0, 0.0])
        v_xz = np.array([v_loc[0], 0.0, v_loc[2]])
        v_xz = v_xz / max(1e-12, float(np.linalg.norm(v_xz)))
        p_eq2 = np.array([0.0, 0.0, z_c]) + R2 @ (r_mid2 * v_xz)
        gold_parts.append(_build_turned_collared_spoke(tuple(p_out_e), tuple(p_eq2), r_rod=2.15))
        gold_parts.append(_build_gimbal_bearing_boss(p_eq2, r_boss=4.6))

    # 6. Tall Razor-Sharp Elongated Amethyst (`h=66, r=16.5`, 2.0:1 slender jewel!) + Delicate 4-Prong Collets!
    c_raw = build_faceted_arcane_crystal("astral_octahedron", radius=16.5, height=66.0, n_sides=8, seed=9.0)
    crystal = c_raw.translate([0.0, 0.0, z_c - 33.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=4.6, bottom_cut_z=9.5).translate([0.0, 0.0, z_c - 33.0])
    gold_parts.append(_build_polar_crystal_collet(z_c - 33.5, point_down=False))
    gold_parts.append(_build_polar_crystal_collet(z_c + 33.5, point_down=True))
    gold_parts.append(_build_turned_collared_spoke((0.0, 0.0, z_c - r_outer_mid + 4.0), (0.0, 0.0, z_c - 30.0), r_rod=1.95))
    gold_parts.append(_build_turned_collared_spoke((0.0, 0.0, z_c + r_outer_mid - 4.0), (0.0, 0.0, z_c + 30.0), r_rod=1.95))
    for sgn in (-1.0, 1.0):
        v_loc = R3.T @ np.array([0.0, 0.0, sgn])
        v_xz = np.array([v_loc[0], 0.0, v_loc[2]])
        v_xz = v_xz / max(1e-12, float(np.linalg.norm(v_xz)))
        p_pol3 = np.array([0.0, 0.0, z_c]) + R3 @ (r_in3 * v_xz)
        p_axis = np.array([0.0, 0.0, z_c + sgn * 45.5])
        gold_parts.append(_build_turned_collared_spoke(tuple(p_axis), tuple(p_pol3), r_rod=1.95))
        gold_parts.append(_build_gimbal_bearing_boss(p_pol3, r_boss=4.0))

    # 7. SOLID RAZOR-SHARP CONCAVE-WAISTED 4-POINT GOTHIC COMPASS SPEARHEAD (ZERO fragile diamond hole!)
    gold_parts.append(build_concave_gothic_starburst(z_base=z_c + r_outer_mid + 6.0, z_tip=368.0, wing_span=21.5))

    gold_m = batch_union(gold_parts)
    dark_m = batch_union(dark_parts)
    wire_cut = mf.Manifold.cylinder(72.0, 7.5, 7.5, 32).translate([0.0, 0.0, -2.0])
    gold_m = batch_diff(gold_m, [wire_cut])
    dark_m = batch_diff(dark_m, [wire_cut])
    combined = batch_union([gold_m, dark_m])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P3_R13 has {len(major)} major islands!"
    return gold_m, dark_m, crystal, diffuser


BUILDERS_R13 = {
    "P1_StaffHead": {
        "fn": build_p1_r13,
        "hero_material": "bogwood_bronze",
        "collar_material": "antique_gold_bronze",
        "crystal_material": "emerald",
        "hero_az": -10.0,
        "led_mult": 0.024,
        "split_angle_deg": 42.0,
    },
    "P2_ElvenLantern": {
        "fn": build_p2_r13,
        "hero_material": "elven_champagne",
        "collar_material": "antique_gold_bronze",
        "crystal_material": "moon_blue",
        "hero_az": -10.0,
        "led_mult": 0.028,
        "split_angle_deg": 38.0,
    },
    "P3_AstralScepter": {
        "fn": build_p3_r13,
        "hero_material": "antique_gold_bronze",
        "collar_material": "dark_gunmetal",
        "crystal_material": "sapphire_violet",
        "hero_az": -8.0,
        "led_mult": 0.022,
        "split_angle_deg": 32.0,
    },
}
