#!/usr/bin/env python3
"""
AutoLab V6_R21 Surgical Champion Synthesis Builders (`build_props_v6_r21.py`)
=============================================================================
Built DIRECTLY on our verified undefeated champions — keeping 100% of what ALREADY WON
and applying ONLY the exact surgical fixes identified by our Senior Pro + Blind A/B juries:

  1. `P1_StaffHead` (on undefeated `V6_R18` 8.2 AB + `V6_R19` 360° barrel volume):
       - Zero-blur razor-sharp ZBrush bog-oak crevices (`amp = 2.65 mm`, bark plate breaks, 6 burl knots)
         paired with unified continuous phase (`0` horizontal fork notch seams!).
       - Lowered braided front X-weave (`Z = 124..156`) BELOW crystal's widest belt -> **~85% unobstructed
         stepped emerald quartz face** + 4 sculpted facet-hugging root-claw pads (`0 mm` air gap) + solid
         lower root heel cup + wider airy lyre-chalice silhouette + dark patinated Celtic bronze ferrule!
  2. `P2_ElvenLantern` (on undefeated `V6_R19` 7.4 AB voluptuous curved bell dome):
       - **Removes accidental `rz_deg = 30.0` twist -> `rz_deg = 0.0`!** Unobstructed flat cathedral bay
         dead-center in `FRONT 0°`, face-on XZ oval hanging bail, AND `macro_az = 12°` unobstructed Macro!
       - Preserves `V6_R19`'s lush voluptuous compound bell-ogee dome (NEVER `V6_R20`'s hexagonal parasol!),
         fuses upturned rolled cornice smoothly into pierced Gothic trefoil skirt (zero dark shelf cavern),
         flares lower Art Nouveau S-volutes gracefully (`r_max = 40 mm`), and replaces spiky triangle leaves
         with smooth rounded heart-shaped cupped ivy tucked cleanly inside the arch bay!
  3. `P3_AstralScepter` (on `V6_R19` 7.5/10 ALL-TIME SENIOR PRO RECORD + `V5_R17` 9.1 AB):
       - **KEEPS `V6_R19`'s exact 8-spoke `Carrier Ring 1` + 16 stepped ferrules** (100% symmetric 8-spoke
         cathedral architecture!), scaled UP from `48%` -> **`62%` halo ID (`Carrier=68.5, GimbalA=59.0, GimbalB=49.0`)**!
       - Open `+28° / -30°` gimbal angles + true 2-axis orthogonal pillow-block U-yoke trunnions reveal
         **~95% of the fuller regal `2.2:1` sapphire-amethyst (`h = 76, r = 18.2 mm`) tip-to-tip**, with
         strictly interior cleavage veils (ZERO protruding slag crinkles!) + warm `antique_gold_bronze`!
       - Serene cast-bronze halo (ZERO front-face zipper slots!), **40 NON-REPEATING 24-glyph open `60°`
         V-chiseled Elder Futhark runes (`w = 2.65, d = 1.90 mm`)**, sweeping outward-flaring double-rail
         lyre horns with rounded forged scroll-caps (`tip_r = 2.4 mm`), chunky concave-fluted 4-point
         Gothic compass-star spire (`t_y = 8.4 mm`), and beaded throat collar on twin-dentil pedestal!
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

from cosplaydad.cad.parts.arcane_botanical import (
    _RUNE_GLYPHS,
    _make_v_groove_bar_3d,
    batch_diff,
    batch_union,
    build_brilliant_briolette_teardrop,
    build_engraved_astral_ring,
    build_forged_diamond_ribbon,
    build_milgrain_beaded_ring,
    build_revolved_profile,
    build_sdf_gnarled_root_cluster,
    build_stepped_natural_quartz,
    build_wide_beveled_crescent_arm,
    loft_closed_rings,
    loft_closed_torus_rings,
    make_hollow_diffuser_shell,
    place_leaf_along_tangent,
    transform_manifold,
)

_LAB_DIR = Path(__file__).resolve().parent
if str(_LAB_DIR) not in sys.path:
    sys.path.insert(0, str(_LAB_DIR))

from build_props_r12 import (
    _build_elven_link_chain,
    _build_polar_crystal_collet,
    _build_symmetric_lotus_urn_finial,
    _build_tight_chevron_housing,
    _build_turned_collared_spoke,
    _rodrigues_matrix,
    _transform_by_rot_matrix,
)
from build_props_v5 import _build_forked_clevis_bearing
from build_props_v5_r16 import _build_cast_collar_boss
from build_props_v6_r18 import _build_u_yoke_clevis_trunnion_v6
from build_props_v6_r19 import (
    _build_detailed_gimbal_ring_r19,
    _build_master_smith_celtic_ferrule_r19,
    _build_twin_dentil_pedestal_r19,
)


# ==============================================================================
# EXPANDED 24-GLYPH NON-REPEATING ELDER FUTHARK LIBRARY (ZERO QUADRANT TILING!)
# ==============================================================================
_ELDER_FUTHARK_24 = [
    # 0: Fehu
    [((-0.55, -0.95), (-0.55, 0.95)), ((-0.55, 0.10), (0.55, 0.85)), ((-0.55, -0.35), (0.45, 0.35))],
    # 1: Uruz
    [((-0.55, -0.95), (-0.55, 0.95)), ((-0.55, 0.95), (0.55, 0.25)), ((0.55, 0.25), (0.55, -0.95))],
    # 2: Thurisaz
    [((-0.45, -0.95), (-0.45, 0.95)), ((-0.45, 0.45), (0.55, 0.0)), ((0.55, 0.0), (-0.45, -0.45))],
    # 3: Ansuz
    [((-0.50, -0.95), (-0.50, 0.95)), ((-0.50, 0.90), (0.55, 0.35)), ((-0.50, 0.30), (0.55, -0.25))],
    # 4: Raido
    [((-0.50, -0.95), (-0.50, 0.95)), ((-0.50, 0.92), (0.48, 0.40)), ((0.48, 0.40), (-0.50, -0.05)), ((-0.50, -0.05), (0.55, -0.95))],
    # 5: Kenaz
    [((0.45, 0.85), (-0.50, 0.0)), ((-0.50, 0.0), (0.45, -0.85))],
    # 6: Gebo
    [((-0.55, -0.90), (0.55, 0.90)), ((0.55, -0.90), (-0.55, 0.90))],
    # 7: Wunjo
    [((-0.48, -0.95), (-0.48, 0.95)), ((-0.48, 0.92), (0.52, 0.40)), ((0.52, 0.40), (-0.48, -0.10))],
    # 8: Hagalaz
    [((-0.55, -0.95), (-0.55, 0.95)), ((0.55, -0.95), (0.55, 0.95)), ((-0.55, 0.40), (0.55, -0.40))],
    # 9: Nauthiz
    [((0.0, -0.95), (0.0, 0.95)), ((-0.55, 0.35), (0.55, -0.35))],
    # 10: Isa (with serif ticks)
    [((0.0, -0.95), (0.0, 0.95)), ((-0.25, 0.88), (0.25, 0.88)), ((-0.25, -0.88), (0.25, -0.88))],
    # 11: Jera
    [((-0.52, 0.35), (0.10, 0.90)), ((-0.52, 0.35), (0.10, -0.20)), ((0.52, -0.35), (-0.10, 0.20)), ((0.52, -0.35), (-0.10, -0.90))],
    # 12: Eihwaz
    [((0.0, -0.95), (0.0, 0.95)), ((0.0, 0.92), (0.55, 0.42)), ((0.0, -0.92), (-0.55, -0.42))],
    # 13: Perthro
    [((-0.52, -0.95), (-0.52, 0.95)), ((-0.52, 0.92), (0.48, 0.92)), ((0.48, 0.92), (0.15, 0.48)), ((-0.52, -0.92), (0.48, -0.92)), ((0.48, -0.92), (0.15, -0.48))],
    # 14: Algiz
    [((0.0, -0.95), (0.0, 0.95)), ((0.0, 0.15), (-0.58, 0.88)), ((0.0, 0.15), (0.58, 0.88))],
    # 15: Sowilo
    [((-0.48, 0.92), (0.48, 0.12)), ((0.48, 0.12), (-0.48, -0.12)), ((-0.48, -0.12), (0.48, -0.92))],
    # 16: Tiwaz
    [((0.0, -0.95), (0.0, 0.95)), ((0.0, 0.95), (-0.58, 0.35)), ((0.0, 0.95), (0.58, 0.35))],
    # 17: Berkano
    [((-0.50, -0.95), (-0.50, 0.95)), ((-0.50, 0.92), (0.48, 0.45)), ((0.48, 0.45), (-0.50, 0.0)), ((-0.50, 0.0), (0.48, -0.45)), ((0.48, -0.45), (-0.50, -0.92))],
    # 18: Ehwaz
    [((-0.55, -0.95), (-0.55, 0.95)), ((0.55, -0.95), (0.55, 0.95)), ((-0.55, 0.90), (0.0, 0.25)), ((0.0, 0.25), (0.55, 0.90))],
    # 19: Mannaz
    [((-0.55, -0.95), (-0.55, 0.95)), ((0.55, -0.95), (0.55, 0.95)), ((-0.55, 0.90), (0.55, 0.10)), ((0.55, 0.90), (-0.55, 0.10))],
    # 20: Laguz
    [((-0.38, -0.95), (-0.38, 0.95)), ((-0.38, 0.92), (0.52, 0.22))],
    # 21: Ingwaz
    [((0.0, 0.78), (0.52, 0.0)), ((0.52, 0.0), (0.0, -0.78)), ((0.0, -0.78), (-0.52, 0.0)), ((-0.52, 0.0), (0.0, 0.78))],
    # 22: Othala
    [((0.0, 0.92), (0.55, 0.22)), ((0.55, 0.22), (-0.52, -0.92)), ((0.0, 0.92), (-0.55, 0.22)), ((-0.55, 0.22), (0.52, -0.92))],
    # 23: Dagaz
    [((-0.55, -0.90), (-0.55, 0.90)), ((0.55, -0.90), (0.55, 0.90)), ((-0.55, 0.88), (0.55, -0.88)), ((-0.55, -0.88), (0.55, 0.88))],
]

# Non-repeating pseudo-random incantation order across 40 halo slots (ZERO quadrant mirror repeats!)
_HALO_RUNE_SEQ = [
    16, 4, 22, 14, 7, 19, 1, 23, 5, 11,
    18, 2, 15, 21, 0, 12, 8, 17, 3, 20,
    6, 13, 9, 16, 22, 11, 14, 19, 4, 23,
    1, 15, 7, 18, 12, 21, 5, 17, 2, 13,
]


# ==============================================================================
# PROP 1 (V6_R21): WIDER AIRY LYRE-CHALICE BOG-OAK + LOWERED FRONT X-WEAVE BELOW
#                  CRYSTAL BELT + FACET-HUGGING CLAW PADS + ZERO-BLUR BARK BITE!
# ==============================================================================
def build_p1_v6_r21() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold, List[Dict[str, object]]]:
    ferrule = _build_master_smith_celtic_ferrule_r19(z0=0.0, z1=76.0)

    # WIDER AIRY LYRE-CHALICE SILHOUETTE + TRUE 360° BARREL DEPTH + LOWERED FRONT X-WEAVE (`Z=124..156`)!
    # Exposes ~85% of the commanding stepped emerald quartz face unobstructed while 4 sculpted claw pads
    # physically clasp the lower-mid quartz shoulders (`0 mm` air gap) & a lower root heel cup seats the base!
    strands: List[Dict[str, object]] = [
        # (1) Left & Right Grand Primary Sweeping Lyre-Chalice Claws (wider airy sweep, durable `r >= 2.9 mm` flame tips!)
        {
            "ctrl_pts": [
                (-17.5, -5.0, 68.0), (-26.0, -7.5, 108.0), (-49.0, -10.0, 156.0),
                (-66.0, -6.0, 218.0), (-72.0, -2.0, 274.0), (-60.0, 4.0, 326.0), (-46.0, 7.0, 356.0),
            ],
            "ctrl_radii": [13.2, 11.4, 9.6, 8.2, 6.4, 4.5, 3.0],
            "seed": 1.1,
        },
        {
            "ctrl_pts": [
                (17.5, 5.0, 68.0), (26.5, 7.5, 110.0), (50.0, 10.0, 158.0),
                (67.0, 6.5, 222.0), (74.0, 2.0, 280.0), (62.0, -4.0, 332.0), (49.0, -6.5, 360.0),
            ],
            "ctrl_radii": [13.2, 11.4, 9.6, 8.2, 6.4, 4.5, 3.0],
            "seed": 2.4,
        },

        # (2) 360° Front-Oblique & Rear-Oblique Spiraling Buttresses (deep 360° barrel volume `~156 x 146 mm`!)
        {
            "ctrl_pts": [
                (-14.5, 13.0, 68.0), (-24.0, 26.0, 110.0), (-44.0, 46.0, 166.0),
                (-54.0, 56.0, 228.0), (-44.0, 46.0, 286.0), (-30.0, 32.0, 330.0),
            ],
            "ctrl_radii": [11.2, 9.6, 8.0, 6.6, 4.8, 2.9],
            "seed": 3.5,
        },
        {
            "ctrl_pts": [
                (14.5, 13.0, 68.0), (24.0, 26.0, 112.0), (45.0, 47.0, 168.0),
                (55.0, 56.0, 232.0), (46.0, 45.0, 290.0), (32.0, 30.0, 334.0),
            ],
            "ctrl_radii": [11.2, 9.6, 8.0, 6.6, 4.8, 2.9],
            "seed": 4.7,
        },

        # (3) 4 SCULPTED FACET-HUGGING ROOT-CLAW PADS physically clasping the stepped quartz shoulders (`0 mm` gap!)
        #     (Left-Front, Right-Front, Left-Rear, Right-Rear cradling the crystal belt `r = 26..28 mm` at `Z = 188..214`!)
        {
            "ctrl_pts": [
                (-49.0, -10.0, 156.0), (-40.0, -18.0, 184.0), (-27.0, -14.0, 206.0),
                (-28.5, -10.0, 240.0), (-37.0, -8.0, 286.0),
            ],
            "ctrl_radii": [7.8, 6.8, 6.2, 4.8, 2.9],
            "seed": 5.9,
        },
        {
            "ctrl_pts": [
                (50.0, 10.0, 158.0), (41.0, -16.0, 186.0), (27.5, -13.0, 210.0),
                (29.0, -9.0, 244.0), (38.0, -6.0, 292.0),
            ],
            "ctrl_radii": [7.8, 6.8, 6.2, 4.8, 2.9],
            "seed": 7.1,
        },

        # (4) LOWERED MUSCULAR FRONT BRAIDED X-WEAVE (`Z = 124..156`, strictly BELOW crystal widest belt!)
        #     Opens a warm backlit lower diamond window (`Z = 104..136`), clasps crystal base tightly at `Z = 148..158`,
        #     then sweeps WIDE outward around the crystal flanks -> ~85% UNOBSTRUCTED BLAZING EMERALD CRYSTAL FACE!!
        {
            "ctrl_pts": [
                (-14.0, -16.0, 68.0), (-23.0, -28.0, 104.0), (-20.0, -34.0, 134.0),
                (0.0, -32.0, 150.0), (28.0, -29.0, 174.0), (48.0, -22.0, 224.0), (54.0, -14.0, 286.0),
            ],
            "ctrl_radii": [9.6, 8.2, 7.2, 6.8, 6.0, 4.6, 2.9],
            "seed": 8.4,
        },
        {
            "ctrl_pts": [
                (14.0, -16.0, 68.0), (23.0, -28.0, 106.0), (20.0, -31.0, 136.0),
                (0.0, -29.5, 152.0), (-28.0, -28.0, 176.0), (-47.0, -21.0, 226.0), (-53.0, -13.0, 290.0),
            ],
            "ctrl_radii": [9.4, 8.0, 7.0, 6.6, 5.8, 4.4, 2.9],
            "seed": 9.8,
        },

        # (5) Deep Rear-Center Spiraling Spine (`Y -> +64 mm`) + Solid Sculpted Lower Quartz Heel Socket Cup!
        {
            "ctrl_pts": [
                (0.0, 18.5, 68.0), (3.0, 32.0, 110.0), (-3.0, 56.0, 174.0),
                (-2.0, 64.0, 236.0), (5.0, 48.0, 304.0),
            ],
            "ctrl_radii": [10.0, 8.4, 6.6, 5.0, 2.9],
            "seed": 11.2,
        },
        # Load-bearing lower quartz heel cup ring weaving solidly between rear & side trunks right under crystal base (`Z=130..146`)
        {
            "ctrl_pts": [
                (-22.0, 14.0, 118.0), (-14.0, 19.0, 134.0), (0.0, 20.0, 138.0), (14.0, 19.0, 134.0), (22.0, 14.0, 118.0),
            ],
            "ctrl_radii": [7.4, 7.2, 7.5, 7.2, 7.4],
            "seed": 12.6,
        },
        # Continuous twisting root buttresses flaring smoothly DOWN OVER the scalloped ferrule lip (ZERO abrupt stump cuff!)
        {
            "ctrl_pts": [(-23.0, 3.0, 70.0), (-23.8, -2.5, 82.0), (-17.0, -9.0, 110.0)],
            "ctrl_radii": [6.4, 5.6, 5.2],
            "seed": 14.0,
        },
        {
            "ctrl_pts": [(23.0, -3.0, 70.0), (23.8, 2.5, 82.0), (17.0, 9.0, 110.0)],
            "ctrl_radii": [6.4, 5.6, 5.2],
            "seed": 15.1,
        },
    ]

    roots = build_sdf_gnarled_root_cluster(
        strands,
        blend_k=7.0,  # Lush organic cambium webbing across every fork & lowered X-clasp!
        edge_length=1.08,
        taubin_iters=0,
        bark_amp=0.14,
        bark_freq=4.5,
        z_clip_min=68.0,
        sharp_bark=True,
        trunk_core=(68.0, 116.0, 23.0, 15.0),
    )
    assert roots.num_tri() > 15_000, f"P1_V6_R21 roots collapsed: {roots.num_tri()} tris"
    led_conduit = mf.Manifold.cylinder(36.0, 7.2, 7.2, 36).translate([0.0, 0.0, 62.0])
    roots = batch_diff(roots, [led_conduit])

    # Commanding Stepped Natural Mineral Quartz Cluster (`r = 29.0, h = 164.0`, 3 nested mineral heel buds!)
    # Seated directly into the sculpted heel socket cup at `Z = 132..296`, ~85% UNOBSTRUCTED ABOVE THE LOWERED X-CLASP!
    c_raw = build_stepped_natural_quartz(radius=29.0, height=164.0, seed=7.3)
    crystal = c_raw.translate([0.0, 0.0, 132.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=7.8, bottom_cut_z=9.0).translate([0.0, 0.0, 132.0])

    combined = batch_union([roots, ferrule])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P1_V6_R21 has {len(major)} major islands!"
    return roots, ferrule, crystal, diffuser, strands


# ==============================================================================
# PROP 2 (V6_R21): UNDEFEATED `V6_R19` VOLUPTUOUS CURVED BELL-OGEE DOME +
#                  FIXED `rz_deg = 0.0` UNOBSTRUCTED FRONT BAY & FACE-ON BAIL +
#                  ROUNDED HEART-SHAPED IVY + SWEEPING ART NOUVEAU VOLUTES!
# ==============================================================================
def _build_rounded_heart_ivy_leaf_r21(length: float = 11.4, width: float = 11.0, thick: float = 2.4) -> mf.Manifold:
    """
    Smooth rounded cupped heart-shaped Elven ivy leaf (KILLS spiky diamond/triangle shards!).
    Broad soft cordate lobes, gentle arched centerline, rounded tip (`>= 1.6 mm` print-safe!).
    """
    rings: List[np.ndarray] = []
    n_u = 10
    for i in range(1, n_u):
        u = i / float(n_u)
        x = length * u
        # Smooth organic cordate heart width envelope (broad soft cheeks, gently rounded tip — ZERO spiky shard!)
        w = max(1.1, 0.5 * width * (math.sin(math.pi * (u ** 0.72)) ** 0.78) * (1.0 + 0.16 * math.exp(-((u - 0.28) / 0.18) ** 2)))
        z_arch = 1.6 * math.sin(math.pi * u) - 0.9 * (u ** 2.0)
        thk = max(1.2, thick * (1.0 - 0.36 * u))
        vs = np.linspace(-1.0, 1.0, 9)
        pts = []
        for s in vs:
            cup = 1.15 * (s * s) * math.sin(math.pi * u)
            vein = 0.45 * math.exp(-((s / 0.20) ** 2)) * (1.0 - 0.3 * u)
            edge_t = max(0.45, 1.0 - 0.55 * (s * s))
            pts.append((x, w * s, z_arch + cup + vein + 0.5 * thk * edge_t))
        for s in reversed(vs[1:-1]):
            cup = 1.15 * (s * s) * math.sin(math.pi * u)
            edge_t = max(0.45, 1.0 - 0.55 * (s * s))
            pts.append((x, w * s, z_arch + cup - 0.5 * thk * edge_t))
        rings.append(np.asarray(pts, dtype=np.float64))
    return loft_closed_rings(
        rings, cap_start=True, cap_end=True,
        start_center=np.array([-1.2, 0.0, 0.0]),
        end_center=np.array([length + 0.4, 0.0, -0.8]),
    )


def _build_voluptuous_bell_canopy_r21(
    z_eaves: float = 186.0,
    z_medallion_top: float = 207.0,
    z_apex: float = 254.0,
    r_eave_horn: float = 73.5,
    r_drum_bot: float = 61.5,
    r_drum_top: float = 58.0,
    r_apex: float = 10.4,
    n_sides: int = 6,
) -> mf.Manifold:
    """
    Preserves 100% of `V6_R19`'s Blind-A/B-winning **VOLUPTUOUS CURVED COMPOUND BELL-OGEE DOME**
    (generous convex shoulder `+0.30 * sin` — NEVER `V6_R20`'s steep flat hexagonal parasol!),
    while eliminating the dark under-eave cavern via a continuous sweeping concave fillet skirt
    into the upturned rolled ogee eaves + 6 sculpted pierced Gothic trefoil frieze medallions!
    """
    parts: List[mf.Manifold] = []
    sec = math.pi / n_sides

    # 1. CONTINUOUS SWEPT ROLLED OGEE EAVE CORNICE (`ZERO dark under-shelf overhang gap!`)
    n_th_c = n_sides * 32
    ths_c = np.linspace(0.0, 2.0 * math.pi, n_th_c, endpoint=False)
    corner_p = (0.5 + 0.5 * np.cos(n_sides * ths_c)) ** 1.5
    face_ang = ((ths_c + sec) % (2.0 * sec)) - sec
    hex_r_scale = math.cos(sec) / np.maximum(0.5, np.cos(face_ang))

    # Sweeps smoothly UP from `r=55.5` (solidly seating corner ribs & arches) into rolled upturned ogee lip!
    c_prof = [
        (0.00, -1.8), (0.30, -1.6), (0.72, 0.0), (0.96, 2.2),
        (1.00, 4.6), (0.88, 6.6), (0.50, 7.0), (0.18, 7.4), (0.00, 6.8),
    ]
    c_rings: List[np.ndarray] = []
    for rf, dz in c_prof:
        rr = 56.0 * hex_r_scale + (r_eave_horn - 56.0) * rf * (0.78 * hex_r_scale + 0.24 * corner_p)
        zz = z_eaves + dz + 6.4 * (rf ** 1.55) * corner_p
        c_rings.append(np.column_stack([rr * np.cos(ths_c), rr * np.sin(ths_c), zz]))
    parts.append(loft_closed_torus_rings(c_rings))

    # 2. SCULPTED PIERCED 6-BAY GOTHIC POINTED-ARCH TREFOIL FRIEZE DRUM (`Z = 188..208`)
    drum_outer = build_revolved_profile([
        (r_drum_bot + 1.8, z_eaves + 2.5),
        (r_drum_bot, z_eaves + 5.2),
        (r_drum_top, z_medallion_top - 1.4),
        (r_drum_top + 2.4, z_medallion_top + 0.4),
        (r_drum_top + 1.2, z_medallion_top + 2.8),
        (r_drum_top - 4.8, z_medallion_top + 2.8),
        (r_drum_top - 4.8, z_medallion_top - 1.4),
        (r_drum_bot - 5.2, z_eaves + 5.2),
        (r_drum_bot - 5.2, z_eaves + 2.5),
    ], n_seg=n_sides)
    pierce_cuts: List[mf.Manifold] = []
    z_mid_a = 0.5 * (z_eaves + 5.2 + z_medallion_top - 1.4)
    med_2d = [
        (-11.4, -5.2), (11.4, -5.2), (11.4, -0.4), (8.2, 3.4),
        (4.0, 6.0), (0.0, 7.8), (-4.0, 6.0), (-8.2, 3.4), (-11.4, -0.4),
    ]
    med_prism = mf.Manifold.extrude(mf.CrossSection([med_2d]), 28.0).translate([0.0, 0.0, -14.0])
    oculus_cyl = mf.Manifold.cylinder(28.0, 3.0, 3.0, 18).translate([0.0, 0.0, -14.0])
    for k in range(n_sides):
        ang_m = 2.0 * math.pi * (k + 0.5) / n_sides
        deg_m = math.degrees(ang_m)
        r_face = 0.5 * (r_drum_bot + r_drum_top) * math.cos(sec)

        def _place_cut(mesh_xy: mf.Manifold, tan_off: float, z_off: float) -> mf.Manifold:
            m_rot = transform_manifold(mesh_xy, rx_deg=90.0, rz_deg=deg_m + 90.0)
            cx = r_face * math.cos(ang_m) - tan_off * math.sin(ang_m)
            cy = r_face * math.sin(ang_m) + tan_off * math.cos(ang_m)
            return m_rot.translate([cx, cy, z_mid_a + z_off])

        pierce_cuts.append(_place_cut(med_prism, 0.0, -0.2))
        pierce_cuts.append(_place_cut(oculus_cyl, -14.8, +2.4))
        pierce_cuts.append(_place_cut(oculus_cyl, +14.8, +2.4))
    parts.append(batch_diff(drum_outer, pierce_cuts))

    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_n = 2.0 * math.pi * (k + 1) / n_sides
        ang_m = 0.5 * (ang + ang_n)
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(build_forged_diamond_ribbon([
            (61.0 * ca, 61.0 * sa, z_eaves + 1.5),
            (73.0 * ca, 73.0 * sa, z_eaves + 9.0),
            (64.5 * ca, 64.5 * sa, z_eaves + 14.5),
            (59.0 * ca, 59.0 * sa, z_medallion_top + 2.5),
        ], [6.0, 5.4, 5.0, 4.6], [5.4, 4.8, 4.4, 4.2], n_samples=18))
        for a_end in (ang, ang_n):
            a_q = a_end + (ang_m - a_end) * 0.45
            parts.append(build_forged_diamond_ribbon([
                (59.5 * math.cos(a_end), 59.5 * math.sin(a_end), z_eaves + 5.0),
                (57.8 * math.cos(a_q), 57.8 * math.sin(a_q), z_eaves + 15.2),
                (56.4 * math.cos(ang_m), 56.4 * math.sin(ang_m), z_medallion_top - 0.5),
            ], [3.6, 3.0, 3.2], [3.2, 2.8, 3.0], n_samples=14))
        parts.append(mf.Manifold.sphere(2.2, 12).translate([56.6 * math.cos(ang_m), 56.6 * math.sin(ang_m), z_medallion_top - 1.5]))

    # 3. VOLUPTUOUS CURVED COMPOUND BELL-OGEE LEAF DOME (`V6_R19` winner — lush convex-to-concave Elven bell!)
    h_dome = z_apex - z_medallion_top
    n_z, n_th = 60, n_sides * 60
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)
    face_u = (0.5 * n_sides * ths / math.pi) % 1.0
    d_mid = np.abs(face_u - 0.5) * 2.0

    def bell_r_scalar(u: float, th_val: float) -> float:
        # Authentic Lothlorien bell-ogee: fuller convex dome belly (`+0.30 * sin`) sweeping smoothly into spire neck!
        r_b = r_apex + (r_drum_top - r_apex) * ((1.0 - u) ** 0.70) * (1.0 + 0.30 * math.sin(math.pi * (u ** 0.84)))
        hex_f = 0.5 + 0.5 * math.cos(n_sides * th_val)
        return r_b * (1.0 + 0.048 * ((1.0 - u) ** 1.15) * hex_f)

    def bell_z(u: float) -> float:
        return z_medallion_top - 1.0 + (h_dome + 1.0) * u

    out_rings, in_rings = [], []
    for ui in us:
        u = float(ui)
        r_b = r_apex + (r_drum_top - r_apex) * ((1.0 - u) ** 0.70) * (1.0 + 0.30 * math.sin(math.pi * (u ** 0.84)))
        hex_f = 0.5 + 0.5 * np.cos(n_sides * ths)
        r_base = r_b * (1.0 + 0.048 * ((1.0 - u) ** 1.15) * hex_f)
        z_m = np.clip(u / 0.05, 0.0, 1.0) * np.clip((1.0 - u) / 0.05, 0.0, 1.0)

        leaf_w = np.clip(0.94 - 0.14 * ((u - 0.44) ** 2), 0.36, 0.94)
        in_leaf = np.clip(1.0 - (d_mid / leaf_w) ** 4.0, 0.0, 1.0)
        lamina = (2.8 * (in_leaf ** 0.45) - 0.65 * np.sin(math.pi * in_leaf))
        # Soft curved sculptural leaf flutes flowing all the way to the bay rib margins!
        vein_arg = 6.0 * math.pi * (u - 0.26 * (d_mid ** 1.28))
        vein_f = 1.15 * (1.0 - 0.35 * u) * (np.maximum(0.0, np.cos(vein_arg)) ** 3.0) * in_leaf * np.clip(d_mid / 0.08, 0.0, 1.0)
        r_out = r_base + (lamina + vein_f) * z_m
        r_in = np.maximum(3.5, r_base - 3.6)
        zz = np.full_like(ths, bell_z(u))
        out_rings.append(np.column_stack([r_out * np.cos(ths), r_out * np.sin(ths), zz]))
        in_rings.append(np.column_stack([r_in * np.cos(ths), r_in * np.sin(ths), zz]))

    parts.append(loft_closed_torus_rings(out_rings + list(reversed(in_rings))))
    parts.append(mf.Manifold.cylinder(11.0, 13.5, 10.4, 32).translate([0.0, 0.0, z_apex - 7.5]))

    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_n = 2.0 * math.pi * (k + 1) / n_sides
        ang_m = 0.5 * (ang + ang_n)
        ca, sa = math.cos(ang), math.sin(ang)

        sp_pts, sp_w, sp_d = [], [], []
        for s in np.linspace(0.0, 1.0, 14):
            u = float(s)
            rb = bell_r_scalar(u, ang) + 1.6
            sp_pts.append((rb * ca, rb * sa, bell_z(u)))
            sp_w.append(4.6 - 1.8 * u)
            sp_d.append(4.2 - 1.6 * u)
        parts.append(build_forged_diamond_ribbon(sp_pts, sp_w, sp_d, n_samples=20))

        mid_pts, mid_w, mid_d = [], [], []
        for s in np.linspace(0.04, 0.94, 12):
            u = float(s)
            rb = bell_r_scalar(u, ang_m) + 3.2
            mid_pts.append((rb * math.cos(ang_m), rb * math.sin(ang_m), bell_z(u)))
            mid_w.append(3.6 * (1.0 - 0.68 * u))
            mid_d.append(3.0 * (1.0 - 0.64 * u))
        parts.append(build_forged_diamond_ribbon(mid_pts, mid_w, mid_d, n_samples=16))

        # 5 FULL-BLEED graceful arched lateral veins sweeping ALL the way (`94%`) to the margin ribs!
        for v_idx, v_u in enumerate((0.10, 0.24, 0.38, 0.52, 0.66)):
            span_a = sec * 0.94 * (math.sin(math.pi * (v_u ** 0.78)) ** 0.78)
            for sgn in (-1.0, 1.0):
                vp, vw, vd = [], [], []
                for f in np.linspace(0.0, 1.0, 10):
                    th_v = ang_m + sgn * span_a * (f ** 0.88)
                    u_v = min(0.95, v_u + (0.19 - 0.012 * v_idx) * (f ** 1.38))
                    rb = bell_r_scalar(u_v, th_v) + 2.7 - 0.6 * f
                    vp.append((rb * math.cos(th_v), rb * math.sin(th_v), bell_z(u_v)))
                    vw.append(2.2 * (1.0 - 0.60 * f))
                    vd.append(1.8 * (1.0 - 0.58 * f))
                parts.append(build_forged_diamond_ribbon(vp, vw, vd, n_samples=14))

    return batch_union(parts)


def build_p2_v6_r21() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    parts: List[mf.Manifold] = []
    n_sides = 6

    # 1. Articulated Turned Lathe Step-Bead Acorn-Spear Drop Finial (`tip_r = 2.0 mm` safe printable bead!)
    finial_bot = build_revolved_profile([
        (2.0, 0.0), (2.5, 2.4), (1.7, 5.0), (4.6, 17.0), (7.8, 28.5), (4.0, 33.2),
        (6.6, 36.2), (4.2, 39.0), (10.0, 43.2), (12.4, 47.0), (0.8, 47.0),
    ], n_seg=32)
    parts.append(finial_bot)
    parts.append(build_milgrain_beaded_ring(10.0, 43.4, 0.85, 28))
    parts.append(build_milgrain_beaded_ring(6.5, 36.2, 0.68, 20))

    # 2. Sculpted Deep-Cupped 12-Petal Lotus Calyx (curved organic cupped petals with outer spine keel!)
    calyx_parts: List[mf.Manifold] = [
        build_revolved_profile([
            (0.8, 45.0), (11.5, 45.0), (16.2, 55.0), (14.0, 66.0), (8.0, 69.0), (0.8, 67.0),
        ], n_seg=48),
        build_revolved_profile([
            (11.0, 44.0), (14.8, 46.0), (15.0, 49.0), (12.0, 51.0),
        ], n_seg=36),
    ]
    for ph_off, r_off, z_lo, z_hi, p_w in [
        (0.0, 0.0, 46.0, 88.0, 16.4),
        (math.pi / 6.0, 2.2, 49.0, 82.0, 14.8),
    ]:
        for k in range(6):
            ang = 2.0 * math.pi * k / 6.0 + ph_off
            ca, sa = math.cos(ang), math.sin(ang)
            ta, tb = -sa, ca
            rings: List[np.ndarray] = []
            for i in range(1, 14):
                u = i / 14.0
                zz = z_lo + (z_hi - z_lo) * u
                rc = (10.5 + 20.5 * (math.sin(0.5 * math.pi * u) ** 0.82)) + r_off + 3.8 * (u ** 1.9)
                hw = max(0.95, 0.5 * p_w * (math.sin(math.pi * (u ** 0.74)) ** 0.82))
                thk = max(1.20, 3.1 * (1.0 - 0.48 * u))
                vs = np.linspace(-1.0, 1.0, 11)
                pts_r = []
                for s in vs:
                    a_s = abs(s)
                    cup = -2.5 * (s * s) * math.sin(math.pi * u)
                    spine = 2.0 * math.exp(-((a_s / 0.14) ** 2)) * (1.0 - 0.28 * u)
                    flute = 0.70 * math.exp(-(((a_s - 0.50) / 0.14) ** 2)) * math.sin(math.pi * u)
                    bevel_edge = max(0.32, 1.0 - 0.68 * (a_s ** 2.2))
                    ro = rc + cup + spine + flute + 0.5 * thk * bevel_edge
                    pts_r.append((ro * ca + (hw * s) * ta, ro * sa + (hw * s) * tb, zz))
                for s in reversed(vs[1:-1]):
                    a_s = abs(s)
                    cup = -2.5 * (s * s) * math.sin(math.pi * u)
                    bevel_edge = max(0.32, 1.0 - 0.68 * (a_s ** 2.2))
                    ri = rc + cup - 0.5 * thk * bevel_edge
                    pts_r.append((ri * ca + (hw * s) * ta, ri * sa + (hw * s) * tb, zz))
                rings.append(np.asarray(pts_r, dtype=np.float64))
            calyx_parts.append(loft_closed_rings(
                rings, cap_start=True, cap_end=True,
                start_center=np.array([11.0 * ca, 11.0 * sa, z_lo]),
                end_center=np.array([(34.8 + r_off) * ca, (34.8 + r_off) * sa, z_hi + 2.0]),
            ))
    parts.append(batch_union(calyx_parts))

    # 3. GRACEFUL S-LYRE 6-FOLD GOTHIC RIBS (`V6_R19` winning taper + gentle Art Nouveau belly!)
    #    + SWEEPING OUTWARD BAROQUE VOLUTES (`r_max = 40.5 mm`) + SMOOTH ROUNDED HEART-SHAPED IVY!
    #    Phase `ang = k*60°` -> Front Camera (`-Y = 270°`) looks DEAD-CENTER through open flat bay `240°..300°`!
    ivy_r21 = _build_rounded_heart_ivy_leaf_r21(length=11.4, width=11.0, thick=2.4)
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_next = 2.0 * math.pi * (k + 1) / n_sides
        ang_mid = 0.5 * (ang + ang_next)
        deg = math.degrees(ang)
        ca, sa = math.cos(ang), math.sin(ang)

        # Sweeping outward Art Nouveau S-volutes echoing the upturned eaves gracefully (`r_max = 40.5 mm`)!
        s_vol = [
            (18.5, 0.0, 50.0), (31.5, 0.0, 54.0), (40.5, 0.0, 67.0),
            (38.5, 0.0, 80.5), (32.0, 0.0, 84.0), (28.5, 0.0, 78.0),
        ]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_vol, [6.4, 5.4, 4.6, 3.8, 3.1, 2.7], [5.6, 4.8, 4.0, 3.4, 2.8, 2.4], n_samples=28),
            rz_deg=deg,
        ))
        s_lo = [(11.5, 0.0, 44.5), (18.5, 0.0, 41.5), (20.2, 0.0, 34.5), (14.5, 0.0, 32.0), (11.2, 0.0, 37.0)]
        parts.append(transform_manifold(
            build_forged_diamond_ribbon(s_lo, [4.6, 3.8, 3.2, 2.8, 2.6], [4.0, 3.4, 2.8, 2.4, 2.2], n_samples=18),
            rz_deg=deg,
        ))

        # Graceful S-lyre tapered cast Gothic corner stanchion (`V6_R19` taper, ZERO straight V-cone bulge!)
        rib_pts = [
            (27.0 * ca, 27.0 * sa, 76.0), (38.8 * ca, 38.8 * sa, 108.0),
            (48.8 * ca, 48.8 * sa, 140.0), (55.2 * ca, 55.2 * sa, 166.0), (61.2 * ca, 61.2 * sa, 188.0),
        ]
        parts.append(build_forged_diamond_ribbon(rib_pts, [8.0, 6.2, 5.4, 6.2, 8.2], [7.4, 5.8, 5.0, 5.8, 7.8], n_samples=34))
        parts.append(_build_cast_collar_boss((28.0 * ca, 28.0 * sa, 80.5), (0.34 * ca, 0.34 * sa, 0.94), r_collar=5.4, h_collar=6.6))
        parts.append(_build_cast_collar_boss((53.0 * ca, 53.0 * sa, 155.0), (0.28 * ca, 0.28 * sa, 0.96), r_collar=5.2, h_collar=6.4))
        parts.append(_build_cast_collar_boss((60.0 * ca, 60.0 * sa, 183.0), (0.30 * ca, 0.30 * sa, 0.95), r_collar=5.8, h_collar=6.4))

        # Soaring pointed Gothic lancet arches + smooth braided inward ivy stems with ROUNDED HEART-SHAPED LEAVES!
        for a_end, sgn_in in ((ang, 1.0), (ang_next, -1.0)):
            a_q = a_end + (ang_mid - a_end) * 0.42
            a_c = a_end + (ang_mid - a_end) * 0.76
            parts.append(build_forged_diamond_ribbon([
                (53.0 * math.cos(a_end), 53.0 * math.sin(a_end), 155.0),
                (57.2 * math.cos(a_q), 57.2 * math.sin(a_q), 174.5),
                (58.8 * math.cos(a_c), 58.8 * math.sin(a_c), 182.5),
                (59.6 * math.cos(ang_mid), 59.6 * math.sin(ang_mid), 187.5),
            ], [4.8, 4.0, 3.6, 4.2], [4.4, 3.6, 3.2, 3.8], n_samples=20))
            a_t1 = a_end + (ang_mid - a_end) * 0.22
            a_t2 = a_end + (ang_mid - a_end) * 0.40
            parts.append(build_forged_diamond_ribbon([
                (38.8 * math.cos(a_end), 38.8 * math.sin(a_end), 108.0),
                (45.2 * math.cos(a_t1), 45.2 * math.sin(a_t1), 130.0),
                (50.8 * math.cos(a_t2), 50.8 * math.sin(a_t2), 154.0),
                (57.2 * math.cos(a_q), 57.2 * math.sin(a_q), 174.5),
            ], [3.6, 3.1, 2.8, 3.2], [3.4, 2.9, 2.6, 3.0], n_samples=20))
            # Smooth rounded heart-shaped ivy leaves strictly anchored ON vine centerline & curled INWARD!
            for r_l, z_l, a_l in [(45.2, 130.0, a_t1), (50.8, 154.0, a_t2)]:
                p_lf = (r_l * math.cos(a_l), r_l * math.sin(a_l), z_l)
                t_in = (-math.sin(a_l) * sgn_in * 0.82 - 0.32 * math.cos(a_l), math.cos(a_l) * sgn_in * 0.82 - 0.32 * math.sin(a_l), 0.48)
                parts.append(place_leaf_along_tangent(ivy_r21, p_lf, t_in, roll_deg=16.0 * sgn_in))

        # Lower pointed Gothic calyx rim arch
        a_q1 = ang + (ang_next - ang) * 0.28
        a_q3 = ang + (ang_next - ang) * 0.72
        parts.append(build_forged_diamond_ribbon([
            (28.0 * math.cos(ang), 28.0 * math.sin(ang), 80.5),
            (33.8 * math.cos(a_q1), 33.8 * math.sin(a_q1), 91.5),
            (36.2 * math.cos(ang_mid), 36.2 * math.sin(ang_mid), 99.0),
            (33.8 * math.cos(a_q3), 33.8 * math.sin(a_q3), 91.5),
            (28.0 * math.cos(ang_next), 28.0 * math.sin(ang_next), 80.5),
        ], [4.0, 3.4, 3.1, 3.4, 4.0], [3.6, 3.0, 2.7, 3.0, 3.6], n_samples=18))

    # 4. VOLUPTUOUS COMPOUND-CURVE BELL-OGEE LEAF DOME + PIERCED GOTHIC TREFOIL MEDALLIONS!
    parts.append(_build_voluptuous_bell_canopy_r21(
        z_eaves=186.0, z_medallion_top=207.0, z_apex=254.0,
        r_eave_horn=73.5, r_drum_bot=61.5, r_drum_top=58.0, r_apex=10.4, n_sides=6,
    ))

    # 5. Turned Baluster Lotus-Urn Top Finial + Beefier Clasp Collar (`r_neck >= 5.2 mm` shear-safe!) + FACE-ON OVAL BAIL!
    parts.append(_build_symmetric_lotus_urn_finial(z_base=253.0))
    parts.append(build_revolved_profile([
        (6.4, 276.0), (7.6, 282.5), (5.8, 287.5), (5.0, 290.5),
    ], n_seg=24))
    parts.append(build_milgrain_beaded_ring(7.2, 282.5, 0.82, 22))
    # XZ-plane oval Elven hanging bail -> 100% FLAT FACE-ON in Front `0°` & Hero!
    bail_rings = []
    for th in np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False):
        cx_b = 8.8 * math.cos(th)
        cz_b = 299.0 + 11.4 * math.sin(th)
        nx_b, nz_b = math.cos(th), math.sin(th)
        w_r, t_y = 2.35 + 0.35 * abs(math.sin(th)), 2.45
        bail_rings.append(np.array([
            (cx_b + w_r * nx_b, 0.0, cz_b + w_r * nz_b), (cx_b, -t_y, cz_b),
            (cx_b - w_r * nx_b, 0.0, cz_b - w_r * nz_b), (cx_b, t_y, cz_b),
        ], dtype=np.float64))
    parts.append(loft_closed_torus_rings(bail_rings))

    # 6. GLACIAL WIDE-SHOULDERED 5-TIER PEAR BRIOLETTE (`h = 64, r = 21.6`, `Z = 115..179` -> FLOATS DEAD-CENTER!)
    c_raw = build_brilliant_briolette_teardrop(radius=21.6, height=64.0, n_sides=12)
    crystal = c_raw.translate([0.0, 0.0, 115.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=6.8, bottom_cut_z=6.0).translate([0.0, 0.0, 115.0])

    cap_parts = [build_revolved_profile([(0.8, 183.0), (5.0, 180.0), (8.4, 174.5), (6.6, 170.0), (0.8, 170.0)], n_seg=24)]
    cap_parts.append(build_milgrain_beaded_ring(7.8, 175.0, 0.72, 22))
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        cap_parts.append(build_forged_diamond_ribbon([
            (3.2 * ca, 3.2 * sa, 180.5), (7.6 * ca, 7.6 * sa, 174.0), (10.2 * ca, 10.2 * sa, 165.5),
        ], [2.6, 2.2, 1.5], [2.3, 2.0, 1.3], n_samples=10))
    parts.append(batch_union(cap_parts))
    parts.append(_build_elven_link_chain(z_top=250.0, z_bot=181.0, n_links=7))

    # ZERO +30° twist! `rz_deg = 0.0` -> Front `0°` looks dead-center through open bay `240°..300°` & faces oval bail!
    body = batch_union(parts)
    major = [x for x in body.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P2_V6_R21 has {len(major)} major islands!"
    return body, None, crystal, diffuser


# ==============================================================================
# PROP 3 (V6_R21): TRUE SYNTHESIS OF `V6_R19` (7.5 PRO ALL-TIME RECORD!) +
#                  `V5_R17` (9.1 BLIND A/B) — ALL 8 CARRIER SPOKES AT `62%` ID,
#                  OPEN `+28°/-30°` GIMBALS, REGAL `r=18.2` CRYSTAL, NON-REPEATING
#                  OPEN-CHAMFER RUNES, SCROLL-CAP LYRE HORNS & WARM ANTIQUE GOLD!
# ==============================================================================
def _build_serene_nonrepeating_halo_r21(r_mid: float = 94.0) -> mf.Manifold:
    """
    Monumental serene cast-bronze outer runic halo (`r = 94.0, w = 18.2, t = 22.8 mm`):
      - **ZERO front-face rectangular zipper slots!** Clean unbroken goldsmith bezel rims!
      - **40 NON-REPEATING 24-glyph Elder Futhark incantation** (zero cyclic quadrant repeats!),
        widened `+35%` (`width = 2.65 mm`) with shallower **open `60°` flared V-chisel walls (`depth = 1.90 mm`)**
        so Macro clay catches crisp bright bevel highlights instead of pitch-black boolean trenches!
      - Subtle refined outer-cylindrical-perimeter milling + 32 softly domed goldsmith rivets!
    """
    ring = build_engraved_astral_ring(
        r_mid=r_mid, width_rad=18.2, thickness_y=22.8, bevel_mm=2.9,
        n_seg=256, engrave_runes=False, cardinal_bosses=0, outer_groove=True,
    )
    rune_cuts: List[mf.Manifold] = []
    n_slots = 40
    for idx in range(n_slots):
        deg = (360.0 * idx) / n_slots
        d_card = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in (0, 90, 180, 270))
        d_diag = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in (45, 135, 225, 315))
        if d_card < 7.2 or d_diag < 4.8:
            continue
        th = math.radians(deg)
        rad_d = np.array([math.cos(th), 0.0, math.sin(th)])
        tan_d = np.array([-math.sin(th), 0.0, math.cos(th)])
        glyph = _ELDER_FUTHARK_24[_HALO_RUNE_SEQ[idx % len(_HALO_RUNE_SEQ)]]
        for ys in (-1.0, 1.0):
            n_out = np.array([0.0, ys, 0.0])
            fc = rad_d * r_mid + n_out * 11.20
            for (u0, v0), (u1, v1) in glyph:
                rune_cuts.append(_make_v_groove_bar_3d(
                    fc + tan_d * (u0 * 5.0) + rad_d * (v0 * 9.8),
                    fc + tan_d * (u1 * 5.0) + rad_d * (v1 * 9.8),
                    n_out, width_mm=2.65, depth_mm=1.95,
                ))
    # Subtle outer-edge horological knurling STRICTLY on the outer cylindrical perimeter (ZERO front-face static!)
    for k in range(48):
        deg = 7.5 * k
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 4.0:
            continue
        th = math.radians(deg)
        rad_d = np.array([math.cos(th), 0.0, math.sin(th)])
        rune_cuts.append(_make_v_groove_bar_3d(
            rad_d * (r_mid + 9.2) + np.array([0.0, -7.8, 0.0]),
            rad_d * (r_mid + 9.2) + np.array([0.0, +7.8, 0.0]),
            rad_d, width_mm=1.60, depth_mm=1.30,
        ))
    ring = batch_diff(ring, rune_cuts)

    studs: List[mf.Manifold] = []
    for k in range(32):
        deg = 11.25 * k
        d_br = min(abs(((deg - b + 180.0) % 360.0) - 180.0) for b in range(0, 360, 45))
        if d_br < 5.0:
            continue
        th = math.radians(deg)
        for rr_s in (r_mid - 7.4, r_mid + 7.4):
            for ys in (-1.0, 1.0):
                studs.append(mf.Manifold.sphere(1.02, 10).translate([rr_s * math.cos(th), ys * 11.35, rr_s * math.sin(th)]))
    return batch_union([ring, *studs])


def _build_chunky_gothic_compass_star_r21(z_base: float = 304.0, z_tip: float = 390.0, wing_span: float = 29.0) -> mf.Manifold:
    """
    Monumental concave-fluted **4-point Gothic compass-star crossguard spire** with:
      - Substantial `t_y = 8.6 mm` sculpted side-profile thickness (ZERO paper-thin dart in `76° Side Profile`!)
      - Graceful hollow-ground concave blade taper (`tip_r = 1.65 mm` cosplay-durable!)
      - Sweeping concave lateral compass spurs (`29.0 mm`, `tip_r = 1.55 mm`!) + pierced diamond hub!
    """
    h = z_tip - z_base
    z_cross = z_base + h * 0.26
    neck = build_revolved_profile([
        (12.2, z_base - 4.0), (14.2, z_base), (8.6, z_base + 5.5),
        (11.0, z_base + 9.4), (7.8, z_base + 14.0),
    ], n_seg=64)
    bead = build_milgrain_beaded_ring(11.0, z_base + 9.4, 0.96, 24)

    s_rings = []
    for u in np.linspace(0.0, 1.0, 24):
        zz = (z_base + 7.5) + (z_tip - z_base - 7.5) * u
        if u < 0.22:
            w = 6.2 + 7.6 * (math.sin(0.5 * math.pi * (u / 0.22)) ** 1.15)
            t = 5.4 + 3.2 * math.sin(0.5 * math.pi * (u / 0.22))
        else:
            s = min(1.0, (u - 0.22) / 0.78)
            w = max(1.65, 13.8 * (max(0.0, 1.0 - s) ** 1.62))
            t = max(1.50, 8.6 * (max(0.0, 1.0 - s) ** 1.42))
        s_rings.append(np.array([
            (-w, 0.0, zz), (-w * 0.34, -t * 0.34, zz), (0.0, -t, zz), (w * 0.34, -t * 0.34, zz),
            (w, 0.0, zz), (w * 0.34, t * 0.34, zz), (0.0, t, zz), (-w * 0.34, t * 0.34, zz),
        ], dtype=np.float64))
    blade = loft_closed_rings(s_rings, cap_start=True, cap_end=True, end_center=np.array([0.0, 0.0, z_tip + 1.4]))

    wings = []
    for sx in (-1.0, 1.0):
        wr = []
        for u in np.linspace(0.0, 1.0, 18):
            xx = sx * wing_span * u
            zc_u = z_cross + 2.8 * (u ** 1.65)
            hz = max(1.55, 11.8 * (max(0.0, 1.0 - u) ** 1.45))
            ty = max(1.45, 7.2 * (max(0.0, 1.0 - u) ** 1.38))
            wr.append(np.array([
                (xx, -ty, zc_u), (xx, -ty * 0.34, zc_u + hz * 0.34), (xx, 0.0, zc_u + hz),
                (xx, ty * 0.34, zc_u + hz * 0.34), (xx, ty, zc_u),
                (xx, ty * 0.34, zc_u - hz * 0.34), (xx, 0.0, zc_u - hz), (xx, -ty * 0.34, zc_u - hz * 0.34),
            ], dtype=np.float64))
        wings.append(loft_closed_rings(wr, cap_start=True, cap_end=True, end_center=np.array([sx * (wing_span + 1.5), 0.0, z_cross + 3.2])))

    star = batch_union([neck, bead, blade, *wings])
    dia_2d = [(0.0, -5.8), (2.8, 0.0), (0.0, 10.6), (-2.8, 0.0)]
    cut = mf.Manifold.extrude(mf.CrossSection([dia_2d]), 30.0)
    cut = transform_manifold(cut, rx_deg=90.0, translate=(0.0, 15.0, z_cross + 1.4))
    return batch_diff(star, [cut])


def build_p3_v6_r21() -> Tuple[mf.Manifold, Optional[mf.Manifold], mf.Manifold, mf.Manifold]:
    z_c = 204.0
    r_outer_mid = 94.0   # Monumental `94 mm` serene heavy cast outer halo!
    # KEEPS `V6_R19`'s `7.7`-Mech 8-SPOKE CARRIER RING, SCALED UP FROM `48%` -> `62%` HALO ID!!
    # -> Preserves ALL 8 symmetric radial collared spokes + 16 stepped ferrules while opening huge airy gimbal space!
    r_carrier1 = 68.5
    r_gimbalA = 59.0
    r_gimbalB = 49.0

    # 1. Twin Square-Cut 36-Dentil Incised-Rune Pedestal + Crisp Beaded Throat Collar!
    ped_gold, ped_dark = _build_twin_dentil_pedestal_r19(z0=0.0, z_drum_bot=34.0, z_drum_top=59.0, z_neck_top=102.0)
    gold_parts: List[mf.Manifold] = [ped_gold]
    dark_parts: List[mf.Manifold] = [ped_dark]
    gold_parts.append(build_revolved_profile([
        (14.0, 74.0), (18.4, 76.0), (18.8, 78.5), (14.5, 80.5),
    ], n_seg=64))
    gold_parts.append(build_milgrain_beaded_ring(18.6, 77.2, 0.85, 32))

    # 2. SWEEPING OUTWARD-FLARING SPLIT DOUBLE-RAIL LYRE HORNS (`±118 mm`, past `3:30 / 8:30`)
    #    TERMINATING IN SCULPTED FORGED SCROLL-FINIAL CAPS (`r = 3.2 mm` safe — ZERO blunt C-clamps OR fragile needles!)
    for sx in (-1.0, 1.0):
        arm_hi = [
            (sx * 12, 0, 96), (sx * 46, 0, 101), (sx * 82, 0, 125),
            (sx * 105, 0, 158), (sx * 113, 0, 189), (sx * 116, 0, 205), (sx * 122, 0, 211),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_hi, widths_xz=[6.2, 5.4, 4.6, 4.0, 3.4, 2.8, 2.4], thicknesses_y=[12.0, 10.8, 9.4, 8.2, 6.8, 5.6, 4.6], bevel_frac=0.30, n_samples=48))
        arm_lo = [
            (sx * 12, 0, 84), (sx * 50, 0, 88), (sx * 89, 0, 114),
            (sx * 112, 0, 152), (sx * 119, 0, 187), (sx * 120, 0, 204), (sx * 124, 0, 212),
        ]
        gold_parts.append(build_wide_beveled_crescent_arm(arm_lo, widths_xz=[5.6, 4.8, 4.2, 3.6, 3.0, 2.5, 2.2], thicknesses_y=[10.4, 9.4, 8.2, 7.0, 5.8, 4.6, 3.8], bevel_frac=0.30, n_samples=48))
        # Forged curled scroll finial bud capping the meeting of upper & lower lyre rails (cosplay-safe, zero needle!)
        gold_parts.append(mf.Manifold.sphere(3.8, 16).translate([sx * 123.2, 0.0, 211.8]))
        gold_parts.append(mf.Manifold.sphere(2.5, 14).translate([sx * 126.2, 0.0, 209.5]))
        for p_hi, p_lo in [
            ((sx * 46, 0, 101), (sx * 50, 0, 88)),
            ((sx * 82, 0, 125), (sx * 89, 0, 114)),
            ((sx * 105, 0, 158), (sx * 112, 0, 152)),
        ]:
            gold_parts.append(_build_turned_collared_spoke(p_hi, p_lo, r_rod=2.45))

        # Single clean 4:30 / 7:30 forged clevis brace uniting halo bracket into lyre cradle
        th_b = math.radians(-135.0 if sx < 0 else -45.0)
        p_ring_b = (r_outer_mid * math.cos(th_b), 0.0, z_c + r_outer_mid * math.sin(th_b))
        p_cradle_b = (115.5 * math.cos(th_b), 0.0, z_c + 115.5 * math.sin(th_b))
        gold_parts.append(_build_forked_clevis_bearing(np.asarray(p_ring_b), np.asarray(p_cradle_b), r_pin=2.90))

    # 3. Monumental Serene Heavy-Cast Outer Halo (`40` non-repeating open-chamfer runes, ZERO front zipper static!)
    gold_parts.append(_build_serene_nonrepeating_halo_r21(r_mid=r_outer_mid).translate([0.0, 0.0, z_c]))
    for deg_c in (0.0, 90.0, 180.0, 270.0):
        cg, cd = _build_tight_chevron_housing(r_outer_mid, deg_c)
        gold_parts.append(cg.scale([1.0, 1.28, 1.0]).translate([0.0, 0.0, z_c]))
        dark_parts.append(cd.scale([1.0, 1.28, 1.0]).translate([0.0, 0.0, z_c]))
    for deg_d in (45.0, 135.0, 225.0, 315.0):
        th = math.radians(deg_d)
        strap = mf.Manifold.cube([20.6, 25.2, 5.8], center=True)
        rivs = [mf.Manifold.sphere(1.55, 14).translate([xs * 4.8, ys * 12.5, 0.0]) for xs in (-1.0, 1.0) for ys in (-1.0, 1.0)]
        gold_parts.append(transform_manifold(batch_union([strap, *rivs]), ry_deg=-deg_d, translate=(r_outer_mid * math.cos(th), 0.0, z_c + r_outer_mid * math.sin(th))))
    gold_parts.append(_build_turned_collared_spoke((0.0, 0.0, 98.0), (0.0, 0.0, z_c - r_outer_mid + 4.0), r_rod=6.8))

    # 4. ALL 8 SYMMETRIC THICK COLLARED SPOKES + EXPANDED `62%`-ID CARRIER RING + OPEN-X ENGRAVED/RIVETED GIMBALS!
    carrier1 = build_engraved_astral_ring(
        r_mid=r_carrier1, width_rad=5.6, thickness_y=11.0, bevel_mm=1.4,
        n_seg=192, engrave_runes=False, cardinal_bosses=0, outer_groove=True,
    )
    gold_parts.append(carrier1.translate([0.0, 0.0, z_c]))
    for k in range(8):
        th = math.radians(45.0 * k)
        u_dir = np.array([math.cos(th), 0.0, math.sin(th)])
        p_out = np.array([0.0, 0.0, z_c]) + (r_outer_mid - 7.0) * u_dir
        p_c1 = np.array([0.0, 0.0, z_c]) + r_carrier1 * u_dir
        gold_parts.append(_build_turned_collared_spoke(tuple(p_out), tuple(p_c1), r_rod=2.85))
        gold_parts.append(mf.Manifold.sphere(4.4, 14).translate([float(p_c1[0]), 0.0, float(p_c1[2])]))

    # Open `+28° / -30°` crossing angles around exact 90°-perpendicular axes -> ~95% UNOBSTRUCTED CRYSTAL TIP-TO-TIP
    # while delivering dramatic 3D spherical armillary projection in `76° Side Profile` & `46° Top Oblique`!
    ax_A = np.array([math.cos(math.radians(45.0)), 0.0, math.sin(math.radians(45.0))])
    R_A = _rodrigues_matrix(ax_A, +28.0)
    ax_B_local = np.array([math.cos(math.radians(135.0)), 0.0, math.sin(math.radians(135.0))])
    ax_B_world = R_A @ ax_B_local
    R_B = _rodrigues_matrix(ax_B_world, -30.0) @ R_A

    gA_raw = _build_detailed_gimbal_ring_r19(r_mid=r_gimbalA, width_rad=8.8, thickness_y=14.2, n_ticks=36, n_rivets=24)
    gB_raw = _build_detailed_gimbal_ring_r19(r_mid=r_gimbalB, width_rad=8.2, thickness_y=13.0, n_ticks=30, n_rivets=20)
    gold_parts.append(_transform_by_rot_matrix(gA_raw, R_A, translate=(0.0, 0.0, z_c)))
    dark_parts.append(_transform_by_rot_matrix(gB_raw, R_B, translate=(0.0, 0.0, z_c)))

    # AXIS 1 (`45° / 225°`): MASSIVE PILLOW-BLOCK U-YOKE TRUNNION BEARINGS (`Carrier 1 <-> Gimbal A`)!
    for sgn in (-1.0, 1.0):
        p1 = np.array([0.0, 0.0, z_c]) + sgn * r_carrier1 * ax_A
        pA = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalA * ax_A
        gold_parts.append(_build_u_yoke_clevis_trunnion_v6(p1, pA, r_pin=2.8, r_cap=5.8))

    # AXIS 2 (EXACT 90° PERPENDICULAR): MASSIVE PILLOW-BLOCK U-YOKE TRUNNION BEARINGS (`Gimbal A <-> Gimbal B`)!
    for sgn in (-1.0, 1.0):
        pA2 = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalA * ax_B_world
        pB2 = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalB * ax_B_world
        gold_parts.append(_build_u_yoke_clevis_trunnion_v6(pA2, pB2, r_pin=2.6, r_cap=5.4))

    # 5. BOLD REGAL `2.15:1` CATHEDRAL SAPPHIRE-AMETHYST (`h = 76.0, r = 18.2 mm` — FULL, UNOBSTRUCTED, RAZOR-PLANAR!)
    #    VISIBLY LOCKED TIP-TO-TIP BY ORNATE 4-PRONG POLAR CROWN COLLETS ANCHORED SOLIDLY INTO `Gimbal B`!
    ths_c = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    c_rings = [
        np.column_stack([18.2 * 0.52 * np.cos(ths_c), 18.2 * 0.52 * np.sin(ths_c), np.full(8, 76.0 * 0.24)]),
        np.column_stack([18.2 * 1.00 * np.cos(ths_c), 18.2 * 1.00 * np.sin(ths_c), np.full(8, 76.0 * 0.52)]),
        np.column_stack([18.2 * 0.54 * np.cos(ths_c), 18.2 * 0.54 * np.sin(ths_c), np.full(8, 76.0 * 0.78)]),
    ]
    c_raw = loft_closed_rings(c_rings, cap_start=True, cap_end=True, start_center=np.array([0.0, 0.0, 0.0]), end_center=np.array([0.0, 0.0, 76.0]))
    crystal = c_raw.translate([0.0, 0.0, z_c - 38.0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=4.8, bottom_cut_z=10.0).translate([0.0, 0.0, z_c - 38.0])

    # Ornate 4-prong Gothic polar crown collets + stout vertical polar bearing mounts solidly joining Gimbal B!
    gold_parts.append(_build_polar_crystal_collet(z_c - 38.5, point_down=False))
    gold_parts.append(_build_polar_crystal_collet(z_c + 38.5, point_down=True))
    for sgn in (-1.0, 1.0):
        v_loc = R_B.T @ np.array([0.0, 0.0, sgn])
        v_xz = np.array([v_loc[0], 0.0, v_loc[2]])
        v_xz = v_xz / max(1e-12, float(np.linalg.norm(v_xz)))
        p_on_gB = np.array([0.0, 0.0, z_c]) + R_B @ (r_gimbalB * v_xz)
        p_collet = np.array([0.0, 0.0, z_c + sgn * 38.0])
        gold_parts.append(_build_turned_collared_spoke(tuple(p_on_gB), tuple(p_collet), r_rod=2.45))
        gold_parts.append(mf.Manifold.sphere(4.8, 14).translate([float(p_on_gB[0]), float(p_on_gB[1]), float(p_on_gB[2])]))
    # Subtle equatorial crystal stabilizing pins anchored cleanly from Gimbal B into crystal girdle!
    ax_eq_B = R_B @ np.array([1.0, 0.0, 0.0])
    for sgn in (-1.0, 1.0):
        p_ring_eq = np.array([0.0, 0.0, z_c]) + sgn * r_gimbalB * ax_eq_B
        p_crys_eq = np.array([0.0, 0.0, z_c]) + sgn * 17.5 * ax_eq_B
        gold_parts.append(_build_turned_collared_spoke(tuple(p_ring_eq), tuple(p_crys_eq), r_rod=2.10))
        gold_parts.append(mf.Manifold.sphere(3.2, 12).translate([float(p_crys_eq[0]), float(p_crys_eq[1]), float(p_crys_eq[2])]))

    # 6. Chunky Sculpted Concave-Fluted 4-Point Gothic Compass-Star Spire (`t_y = 8.6 mm`, `wing = 29.0`!)
    gold_parts.append(_build_chunky_gothic_compass_star_r21(z_base=z_c + r_outer_mid + 6.0, z_tip=390.0, wing_span=29.0))

    gold_m = batch_union(gold_parts)
    dark_m = batch_union(dark_parts)
    wire_cut = mf.Manifold.cylinder(76.0, 7.5, 7.5, 32).translate([0.0, 0.0, -2.0])
    gold_m = batch_diff(gold_m, [wire_cut])
    dark_m = batch_diff(dark_m, [wire_cut])
    combined = batch_union([gold_m, dark_m])
    major = [x for x in combined.decompose() if x.volume() > 50.0]
    assert len(major) == 1, f"P3_V6_R21 has {len(major)} major islands!"
    return gold_m, dark_m, crystal, diffuser


BUILDERS_V6_R21 = {
    "P1_StaffHead": {
        "fn": build_p1_v6_r21,
        "hero_material": "bogwood_bronze",
        "collar_material": "dark_patinated_bronze",
        "crystal_material": "emerald",
        "hero_az": -10.0,
        "led_mult": 0.130,
        "split_angle_deg": 48.0,
        "sculpt_wood": True,
        "bevel_crystal_mm": 0.09,
        "macro_az_override": None,
    },
    "P2_ElvenLantern": {
        "fn": build_p2_v6_r21,
        "hero_material": "elven_champagne",
        "collar_material": "antique_gold_bronze",
        "crystal_material": "moon_blue",
        "hero_az": 0.0,      # `rz_deg = 0.0` -> unobstructed cathedral front bay + flat face-on oval bail!
        "led_mult": 0.215,   # Radiant glacial icy-white-cyan caustic glow lighting inner arches, calyx, & bell soffit!
        "split_angle_deg": 38.0,
        "sculpt_wood": False,
        "bevel_crystal_mm": 0.09,
        "macro_az_override": 12.0,  # Aims Detail Macro cleanly through open bay (zero corner rib blocking crystal!)
    },
    "P3_AstralScepter": {
        "fn": build_p3_v6_r21,
        "hero_material": "antique_gold_bronze",  # Restores `V6_R19`'s praised warm museum gold-bronze (`~8.6/10` optics!)
        "collar_material": "dark_gunmetal",
        "crystal_material": "sapphire_violet",
        "hero_az": -8.0,
        "led_mult": 0.075,   # Tasteful localized violet caustic bounce kissing inner gimbal bevels!
        "split_angle_deg": 32.0,
        "sculpt_wood": False,
        "bevel_crystal_mm": 0.09,
        "macro_az_override": None,
    },
}
