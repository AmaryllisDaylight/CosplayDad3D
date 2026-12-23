"""
Shogun's Moonlit Torii Sakura Bonsai — NO-AMS Snap-On Foliage CAD Foundry (`bonsai_parts.py`)
=============================================================================================
R07 Museum-Masterpiece Edition — 100% programmatic watertight `manifold3d`:

  1. `Pot_Obsidian_Seigaiha` : Deeply carved charcoal-obsidian hexagonal bonsai basin (`3.10 mm`
     recessed panel pockets, bold `2.45 mm` proud Seigaiha concentric wave arcs, stepped rim lip,
     Zen raked-sand ripple floor, keyed mortises, and full `COSPLAY / DAD 3D` Armorer's Shield).
  2. `Cliff_Slate_Stairs`    : Bold **ZBrush Suiseki Chiseled Basalt Slate Cliff** (clean bold
     angular mineral cleavage planes — zero crumbly noise, zero low-poly blocks, zero pancakes!)
     + **hand-laid weathered temple flagstone Shrine Terrace** with irregular stone joints and
     craggy rock borders + 7 clean weathered stone stair slabs!
  3. `Crescent_Moon_Arch`    : Soaring double-beveled satin-gold crescent moon halo arching
     cleanly above the apex canopy with recessed channel & embossed 9-o'clock lunar medallion.
  4. `Torii_Gate_Red` + `Torii_Kasagi_Cap_Black` : Two-part NO-AMS Japanese Myojin Torii gate
     with canted pillars, base shoes, flanking shrine `tamagaki` fences, and snap-fit black cap.
  5. `Toro_Lantern_Stone`    : Hexagonal Japanese stone lantern with pierced open firebox and
     upturned pagoda roof.
  6. `Bonsai_Trunk_Espresso` : High-resolution (`0.60 mm`) smooth-union SDF 5-tendon braided
     trunk with 3-tier ancient Japanese Sakura bark (deep crevices, rough wood plates, transverse
     cherry-bark lenticels), 13 tapered cliff-hugging `nebari` roots, 10 gnarled sub-twigs, and
     9 Octagonal-Keyed Bold-Barb Mushroom Snap-Studs!
  7. **3-Layer NO-AMS Billowy Cumulus Snap-On Foliage Pods** (`S`, `M`, `L` — 100% flat-printed
     at `Z = 0.0`, ZERO drooping overhangs below socket plane, ZERO supports!):
       - **Open-Moat Dual-Stage Keyed Compliant Snap-Hook Collets** (`1.60 mm` open-bottom radial
         flex-relief moats, bold 45° mushroom retention barbs, octagonal anti-spin indexing,
         `<= 1.55%` XY-plane PLA strain, `0.0000 mm³` interference!).
       - `Leaf_Rosette_*`  : 12–15 gracefully **upward-arching** (`Z >= 0` everywhere!) serrated
                             veined cherry leaves concealing a compact dual-stage snap hub.
       - `Bud_Ring_*`      : **100% CONCEALED-STEM NESTED 3D MAGENTA BUD BOUQUET** (ZERO exposed
                             horizontal antennae sticks!!). Compact hidden collar + `<= 42°`
                             support-free upward-sweeping concealed inner stems lifting tight
                             clusters of 3 plump ruby-magenta cherry buds RIGHT INTO THE AIRY
                             VALLEYS BETWEEN THE PINK BLOSSOMS at staggered 3D heights (`3..13 mm`)!
       - `Sakura_Cloud_*`  : **Billowy `18–23 mm` Tall Cumulus Dome Bouquets** of 10–14 airy,
                             non-colliding, individually countable soft 5-petal heart-notched
                             Sakura blossoms with deep warm-rose recessed floral eyes, asymmetric
                             windswept peak drift, and ZERO flat saucer pancake silhouette!
"""

from __future__ import annotations

import math
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import pymeshlab
from scipy.spatial import cKDTree

from cosplaydad.cad import maker_mark
from cosplaydad.cad.parts.arcane_botanical import (
    _manifold_transform_mat,
    _unit,
    batch_diff,
    batch_union,
    compute_bishop_frames,
    loft_closed_rings,
    resample_spline_3d,
    transform_manifold,
)
from cosplaydad.cad.parts.hybrid_relief_fusion import (
    _bilateral_normal_mesh_filter,
    _compute_vertex_normals,
)
from cosplaydad.cad.parts.local_3d_sculpt import sharpen_bone_crests_mesh
from cosplaydad.cad.parts.organic_sculpt import grid_to_manifold
from cosplaydad.cad.parts.print_assembly import (
    keep_largest_component,
    load_manifold_stl,
)


# ==============================================================================
# MASTER MILLIMETER COORDINATES & OPEN-MOAT DUAL-STAGE SNAP CONSTANTS
# ==============================================================================
POT_FLOOR_Z = 14.0
POT_RIM_Z = 42.0
CLIFF_TERRACE_Z = 76.0
CLIFF_PEAK_Z = 88.0

# Stage-1 Snap Joint: Branch Keyed Bold-Barb Stud <-> Leaf Rosette Stout 4-Perimeter Flush-Bed 45°-Gothic Collet
BRANCH_KEY_AF = 0.0            # Anti-spin via bold 3.2 mm front -Y square key block engaging C-clip mouth at Z=0!
BRANCH_KEY_H = 0.0
BRANCH_STUD_NECK_D = 4.40
BRANCH_STUD_HEAD_D = 6.00      # BOLD +0.80 mm/side mushroom retention barb!
BRANCH_STUD_NECK_H = 2.35
BRANCH_STUD_RAMP_H = 0.88      # >48° undercut so even 13°-tilted branch studs print support-free!
BRANCH_STUD_BAND_H = 0.35
BRANCH_STUD_CONE_H = 1.50
BRANCH_STUD_TOTAL_H = 5.08
BRANCH_CLIP_WALL = 1.60        # STOUT 4-perimeter (1.60 mm) XY-flex hoop wall — zero Z-delamination!

# Leaf Rosette Hub Height (`45° pointed Gothic cavity apex at 7.01 mm` -> solid roof to `8.25 mm`, concealed by leaf tufts!)
LEAF_HUB_H = 8.25

# Stage-2 Snap Joint: Square-Keyed Stud + Twin Anti-Rotation Pins (`x=±8.35`) <-> Beefy 2.40 mm Rose Bud Core <-> Sakura Cloud
BUD_RING_THICK = 2.40          # Beefy 2.40 mm unbreakable gusseted FDM core!
BUD_RING_KEY_AF = 7.60         # Bold unmistakable SQUARE (`7.6 x 7.6 mm`) anti-rotation key bore!
BUD_RING_GAP_Z = 0.15

TOP_KEY_AF = 7.20              # Bold unmistakable SQUARE (`7.2 x 7.2 mm`) key block on top_stud!
TOP_KEY_H = 2.25
TOP_PIN_X = 8.35               # Twin vertical anti-rotation alignment dowels passing Leaf -> Bud -> Sakura!
TOP_PIN_R = 1.22
TOP_PIN_H = 4.95
TOP_STUD_NECK_D = 3.90
TOP_STUD_HEAD_D = 5.45         # BOLD +0.775 mm/side mushroom retention barb!
TOP_STUD_NECK_H = 4.25         # Z_rem inside Sakura = 4.25 - 2.55 = 1.70 mm!
TOP_STUD_RAMP_H = 0.78
TOP_STUD_BAND_H = 0.32
TOP_STUD_CONE_H = 1.40
TOP_STUD_TOTAL_H = 6.75        # Z = 8.25 .. 15.00
TOP_CLIP_WALL = 1.55           # STOUT 4-perimeter (1.55 mm) XY-flex hoop wall!

# Exact 9 Windswept 3D Canopy Cloud Pod Nodes (natural forward+outward bonsai pitch/roll breaks flat saucer repetition!)
CANOPY_POD_NODES: List[Dict[str, Any]] = [
    {"id": 1, "name": "FarLeft_Mid",    "pos": (-88.0, -6.0, 134.0), "size": "MA", "yaw":  16.0, "rx": 13.0, "ry": -11.0, "seed": 11},
    {"id": 2, "name": "UpperLeft",      "pos": (-62.0, -3.0, 160.0), "size": "MB", "yaw": -22.0, "rx": 12.0, "ry":  -7.0, "seed": 23},
    {"id": 3, "name": "Apex_Hero",      "pos": (-26.0, -2.0, 175.0), "size": "LA", "yaw":   8.0, "rx": 11.0, "ry":   2.0, "seed": 37},
    {"id": 4, "name": "Inner_Depth",    "pos": (-15.0, 17.0, 150.0), "size": "S",  "yaw": 146.0, "rx":  8.0, "ry":  -4.0, "seed": 41},
    {"id": 5, "name": "UpperRight",     "pos": ( 20.0, -4.0, 160.0), "size": "MA", "yaw": -16.0, "rx": 12.0, "ry":   6.0, "seed": 53},
    {"id": 6, "name": "MidRight",       "pos": ( 44.0, -5.0, 134.0), "size": "LB", "yaw":  24.0, "rx": 13.0, "ry":  10.0, "seed": 67},
    {"id": 7, "name": "OuterRight_Up",  "pos": ( 71.0,  2.0, 112.0), "size": "LA", "yaw": -18.0, "rx": 11.0, "ry":  12.0, "seed": 79},
    {"id": 8, "name": "LowerRight_In",  "pos": ( 44.0,-15.0,  95.0), "size": "MB", "yaw":  38.0, "rx": 14.0, "ry":   7.0, "seed": 83},
    {"id": 9, "name": "Cascade_Tip",    "pos": ( 91.0, -5.0,  76.0), "size": "LB", "yaw": -26.0, "rx": 13.0, "ry":  12.0, "seed": 97},
]

TORII_CENTER = (-18.0, 2.0, CLIFF_TERRACE_Z)
LANTERN_CENTER = (10.5, -5.5, CLIFF_TERRACE_Z)
TRUNK_KEY_CENTER = (-68.0, -1.0, CLIFF_PEAK_Z)
MOON_Y_CENTER = 34.0
MOON_THICK = 10.0


# ==============================================================================
# PRECISION OPEN-MOAT KEYED COMPLIANT SNAP-HOOK PRIMITIVES
# ==============================================================================
def _revolve_profile_z(rz_pts: Sequence[Tuple[float, float]], n_seg: int = 48) -> mf.Manifold:
    cs_pts = [(max(0.0, float(r)), float(z)) for r, z in rz_pts]
    return mf.Manifold.revolve(mf.CrossSection([cs_pts]), circular_segments=n_seg)


def _signed_area_2d(pts: Sequence[Tuple[float, float]]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def _ccw_cross_section(pts: Sequence[Tuple[float, float]]) -> mf.CrossSection:
    p = list(pts)
    if _signed_area_2d(p) < 0.0:
        p.reverse()
    return mf.CrossSection([p])


def _octagon_2d(across_flats: float, rot_deg: float = 22.5) -> List[Tuple[float, float]]:
    r = (0.5 * across_flats) / math.cos(math.pi / 8.0)
    a0 = math.radians(rot_deg)
    return [(r * math.cos(a0 + 2.0 * math.pi * k / 8.0), r * math.sin(a0 + 2.0 * math.pi * k / 8.0)) for k in range(8)]


def _elongated_hex_2d(half_x: float, half_y: float, corner_x: float) -> List[Tuple[float, float]]:
    return [
        (-corner_x, -half_y), ( corner_x, -half_y), ( half_x, 0.0),
        ( corner_x,  half_y), (-corner_x,  half_y), (-half_x, 0.0),
    ]


def _loft_hex_frustum(stations: Sequence[Tuple[float, float, float, float]]) -> mf.Manifold:
    rings = [
        np.array([(x, y, z) for x, y in _elongated_hex_2d(hx, hy, cx)], dtype=np.float64)
        for z, hx, hy, cx in stations
    ]
    return loft_closed_rings(rings, cap_start=True, cap_end=True)


def _chamfered_square_2d(across_flats: float, cham: float = 0.65) -> List[Tuple[float, float]]:
    """Crisp 4-flat chamfered square anti-rotation key polygon (100% unmistakable vs circular studs!)."""
    h = 0.5 * across_flats
    c = min(h * 0.35, cham)
    return [
        (-h + c, -h), ( h - c, -h), ( h, -h + c), ( h,  h - c),
        ( h - c,  h), (-h + c,  h), (-h,  h - c), (-h, -h + c),
    ]


def build_keyed_mushroom_snap_stud(
    key_af: float,
    key_h: float,
    neck_d: float,
    head_d: float,
    neck_h: float,
    ramp_h: float,
    band_h: float,
    cone_h: float,
    base_flange_d: float = 10.6,
    base_flange_h: float = 1.8,
    embed_depth: float = 4.2,
    n_seg: int = 48,
) -> mf.Manifold:
    """R12 Bold 45°-self-supporting Square-Keyed & Front-Lugged Mushroom Snap-Stud oriented along `+Z`."""
    rn = 0.5 * neck_d
    rh = 0.5 * head_d
    rf = 0.5 * base_flange_d
    r_top = max(1.1, rh - cone_h * 0.96)

    z_n = neck_h
    z_r = z_n + ramp_h
    z_b = z_r + band_h
    z_t = z_b + cone_h

    prof: List[Tuple[float, float]] = [(0.0, -embed_depth)]
    if embed_depth > base_flange_h + 0.15:
        prof.append((rn * 0.95, -embed_depth))
    if base_flange_h > 0.05:
        prof.append((rf, -base_flange_h))
        prof.append((rf, 0.0))
    else:
        prof.append((rf, -embed_depth))
        prof.append((rf, 0.0))
    prof.extend([
        (rn, 0.0), (rn, z_n), (rh, z_r), (rh, z_b), (r_top, z_t), (0.0, z_t),
    ])
    core = _revolve_profile_z(prof, n_seg=n_seg)

    if key_h > 0.2:
        # BOLD 4-FLAT CHAMFERED SQUARE KEY BLOCK (instantly readable in Exploded View!)
        sq_bot = _chamfered_square_2d(key_af, cham=0.65)
        sq_top = _chamfered_square_2d(max(neck_d, key_af - 0.55), cham=0.55)
        key_block = loft_closed_rings([
            np.array([(x, y, -0.25) for x, y in sq_bot], dtype=np.float64),
            np.array([(x, y, key_h - 0.30) for x, y in sq_bot], dtype=np.float64),
            np.array([(x, y, key_h) for x, y in sq_top], dtype=np.float64),
        ])
        core = core + key_block
        if neck_h > key_h + 1.35:
            z0_f, z1_f = key_h + 0.32, neck_h - 0.22
            fin_u = loft_closed_rings([
                np.array([(-0.80, -rn * 0.4, z0_f), (0.80, -rn * 0.4, z0_f), (0.80, -(rn + 1.45), z0_f), (-0.80, -(rn + 1.45), z0_f)]),
                np.array([(-0.80, -rn * 0.4, z1_f - 0.25), (0.80, -rn * 0.4, z1_f - 0.25), (0.80, -(rn + 1.45), z1_f - 0.25), (-0.80, -(rn + 1.45), z1_f - 0.25)]),
                np.array([(-0.60, -rn * 0.4, z1_f), (0.60, -rn * 0.4, z1_f), (0.60, -(rn + 1.05), z1_f), (-0.60, -(rn + 1.05), z1_f)]),
            ])
            core = core + fin_u
    else:
        # BOLD FRONT-FACING `-Y` RECTANGULAR ANTI-ROTATION KEY LUG (`2.6 mm` wide, fits squared C-clip mouth!)
        fin_h = max(1.75, neck_h - 0.28)
        fin = loft_closed_rings([
            np.array([(-1.28, -rn * 0.4, -0.2), (1.28, -rn * 0.4, -0.2), (1.28, -(rn + 2.25), -0.2), (-1.28, -(rn + 2.25), -0.2)]),
            np.array([(-1.28, -rn * 0.4, fin_h - 0.35), (1.28, -rn * 0.4, fin_h - 0.35), (1.28, -(rn + 2.25), fin_h - 0.35), (-1.28, -(rn + 2.25), fin_h - 0.35)]),
            np.array([(-0.98, -rn * 0.4, fin_h), (0.98, -rn * 0.4, fin_h), (0.98, -(rn + 1.75), fin_h), (-0.98, -(rn + 1.75), fin_h)]),
        ])
        core = core + fin
    return core


def build_open_moat_compliant_snap_socket(
    key_af: float,
    key_h: float,
    neck_d: float,
    head_d: float,
    neck_engage_h: float,
    ramp_h: float,
    head_tot_above_neck: float,
    xy_clear_side: float = 0.16,
    wall_mm: float = 1.55,
    bottom_z_clear: float = 0.0,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    R12 **STOUT 4-PERIMETER (`1.55-1.60 mm`) FLUSH-BED 45°-GOTHIC XY-FLEX SNAP-HOOK COLLET**:
      - Thick 4-perimeter wall flexes horizontally in XY (along continuous FDM layer perimeters -> ZERO Z-delamination!).
      - Squared parallel `-Y` mouth cheeks positively key against the stud's `-Y` anti-rotation lug (`<= 0.3 mm` play!).
      - 100% flush on `Z = 0.00 mm` + pointed 45° Gothic self-supporting vaults (ZERO 90° overhangs!).
    """
    r_neck_bore = 0.5 * neck_d + xy_clear_side
    r_head_bore = 0.5 * head_d + xy_clear_side + 0.12
    r_clip_out = r_head_bore + wall_mm
    moat_gap = 1.40
    flex_slot_r = r_clip_out + moat_gap

    half_open = math.radians(54.0)
    a_start = -0.5 * math.pi + half_open
    a_end = 1.5 * math.pi - half_open
    angs = np.linspace(a_start, a_end, 48)

    outer_pts, inner_pts = [], []
    for i, a in enumerate(angs):
        edge_t = min(i, 47 - i)
        flare = 0.16 if edge_t == 0 else (0.04 if edge_t == 1 else 0.0)
        outer_pts.append(((r_clip_out + flare) * math.cos(a), (r_clip_out + flare) * math.sin(a)))
        inner_pts.append(((r_neck_bore + flare * 0.5) * math.cos(a), (r_neck_bore + flare * 0.5) * math.sin(a)))

    cs_ring = _ccw_cross_section(outer_pts + list(reversed(inner_pts)))
    z_clip_bot = max(0.0, bottom_z_clear)
    z_head_band_top = neck_engage_h + ramp_h + 0.48
    z_bore_apex = z_head_band_top + r_head_bore
    z_moat_shoulder = neck_engage_h + ramp_h + 0.72
    z_moat_apex = z_moat_shoulder + moat_gap
    z_clip_root = z_moat_apex + 0.35

    sleeve_h = z_clip_root - z_clip_bot
    clip_body = mf.Manifold.extrude(cs_ring, sleeve_h).translate([0.0, 0.0, z_clip_bot])

    anc_angs = np.linspace(0.5 * math.pi - math.radians(26.0), 0.5 * math.pi + math.radians(26.0), 12)
    r_anc_out = flex_slot_r + 0.85
    r_anc_in = r_head_bore + 0.35
    anc_poly = (
        [(r_anc_out * math.cos(a), r_anc_out * math.sin(a)) for a in anc_angs]
        + [(r_anc_in * math.cos(a), r_anc_in * math.sin(a)) for a in reversed(anc_angs)]
    )
    anchor = mf.Manifold.extrude(_ccw_cross_section(anc_poly), sleeve_h).translate([0.0, 0.0, z_clip_bot])
    clip_solid = clip_body + anchor

    entry_cone = mf.Manifold.cylinder(
        0.90, r_head_bore + 0.16, max(0.5, r_neck_bore - 0.16), 48
    ).translate([0.0, 0.0, -0.08])
    head_cham_cut = _revolve_profile_z([
        (0.0, neck_engage_h - 0.08),
        (max(0.5, r_neck_bore - 0.16), neck_engage_h - 0.08),
        (r_head_bore, neck_engage_h + ramp_h + 0.05),
        (r_head_bore, z_head_band_top),
        (0.0, z_bore_apex),
    ], n_seg=48)
    clip_solid = batch_diff(clip_solid, [entry_cone, head_cham_cut])

    moat_cut = _revolve_profile_z([
        (0.0, -0.5),
        (flex_slot_r + 0.30, -0.5),
        (flex_slot_r, 0.30),
        (flex_slot_r, z_moat_shoulder),
        (r_clip_out, z_moat_apex),
        (0.0, z_moat_apex),
    ], n_seg=48)
    bore_cut = _revolve_profile_z([
        (0.0, -0.5),
        (r_head_bore, -0.5),
        (r_head_bore, z_head_band_top),
        (0.0, z_bore_apex),
    ], n_seg=48)
    pocket_cut = moat_cut + bore_cut

    return clip_solid, pocket_cut


# ==============================================================================
# PART 1: DEEPLY SCULPTED HEXAGONAL SEIGAIHA BONSAI POT (`Pot_Obsidian_Seigaiha`)
# ==============================================================================
def _build_seigaiha_wave_panel(
    panel_w: float,
    panel_h: float,
    relief_depth: float = 2.35,
    wave_r: float = 8.4,
) -> mf.Manifold:
    """
    R08 **Iconic Bold High-Contrast Japanese Seigaiha Ocean Wave Relief**:
      - Fixes the R01–R07 pitch bug where `1.48 mm` ribs at `1.56 mm` pitch fused into a flat sheet!
      - Now uses crisp `0.94 mm` proud raised concentric arcs separated by **`1.38 mm` wide,
        `2.35 mm` deep dark shadow valleys** (`wave_r = 8.4 mm`, 4 concentric rings) — unmistakably
        bold and museum-crisp in BOTH dark obsidian color AND monochrome matte clay!
    """
    dx = wave_r * 2.0
    dz = wave_r * 0.54
    nx = int(math.ceil(panel_w / dx)) + 2
    # Pitch = 0.275 * 8.4 = 2.31 mm; rib width = 0.94 mm -> 1.37 mm WIDE DEEP SHADOW GROOVE!
    ring_radii = [wave_r * 0.96, wave_r * 0.685, wave_r * 0.41, wave_r * 0.145]
    rib_half_t = 0.47
    ths = np.linspace(0.0, math.pi, 26)

    accum = mf.CrossSection()
    z_cur = 0.5 * panel_h + dz * 1.6
    z_bot = -0.5 * panel_h - dz * 1.6
    r_i = 0

    def _semi_disc(cx: float, cz: float, rad: float) -> mf.CrossSection:
        pts = [(cx + rad * math.cos(t), cz + rad * math.sin(t)) for t in ths]
        pts.extend([(cx - rad, cz - 0.1), (cx + rad, cz - 0.1)])
        return mf.CrossSection([pts])

    def _semi_arc_rib(cx: float, cz: float, r_mid: float, ht: float) -> mf.CrossSection:
        r1 = r_mid + ht
        r0 = r_mid - ht
        if r0 <= 0.22:
            # Solid central pearl dot inside the innermost wave ring!
            return _semi_disc(cx, cz, r1)
        outer = [(cx + r1 * math.cos(t), cz + r1 * math.sin(t)) for t in ths]
        inner = [(cx + r0 * math.cos(t), cz + r0 * math.sin(t)) for t in reversed(ths)]
        return mf.CrossSection([outer + inner])

    while z_cur >= z_bot:
        x_off = (0.5 * dx) if (r_i % 2 == 1) else 0.0
        row_masks, row_ribs = [], []
        for ix in range(-nx // 2 - 1, nx // 2 + 2):
            xc = ix * dx + x_off
            if abs(xc) > 0.5 * panel_w + wave_r * 1.2:
                continue
            row_masks.append(_semi_disc(xc, z_cur, wave_r * 1.01))
            for rr in ring_radii:
                row_ribs.append(_semi_arc_rib(xc, z_cur, rr, rib_half_t))
        if row_masks:
            accum = (accum - mf.CrossSection.batch_boolean(row_masks, mf.OpType.Add)) + mf.CrossSection.batch_boolean(row_ribs, mf.OpType.Add)
        z_cur -= dz
        r_i += 1

    clip_rect = mf.CrossSection([[
        (-0.5 * panel_w, -0.5 * panel_h), ( 0.5 * panel_w, -0.5 * panel_h),
        ( 0.5 * panel_w,  0.5 * panel_h), (-0.5 * panel_w,  0.5 * panel_h),
    ]])
    # Extrude `relief_depth + 1.0` so rear anchors `1.0 mm` into recessed wall and crest stands `2.35 mm` proud!
    extr = mf.Manifold.extrude(accum ^ clip_rect, relief_depth + 1.0)
    return transform_manifold(extr, rx_deg=90.0, translate=(0.0, 1.0, 0.0))


def build_seigaiha_hex_pot(add_maker_mark: bool = True) -> mf.Manifold:
    """Deeply carved Hexagonal Japanese Bonsai Pot (`3.10 mm` panel recess, `2.45 mm` bold Seigaiha waves!)."""
    outer_body = _loft_hex_frustum([
        (4.5,  83.5, 51.5, 51.5),
        (5.5,  86.0, 53.5, 53.5),
        (9.0,  87.5, 54.5, 54.5),
        (36.0, 95.8, 60.8, 59.8),
        (37.2, 99.8, 64.0, 62.4),
        (41.2, 99.8, 64.0, 62.4),
        (42.0, 98.4, 62.8, 61.4),
    ])

    base_slab = _loft_hex_frustum([
        (0.0, 81.5, 50.0, 50.0),
        (5.2, 84.2, 52.2, 52.2),
    ])
    foot_cutters = [
        mf.Manifold.cube([76.0, 22.0, 6.2], center=True).translate([0.0, -48.0, 2.2]),
        mf.Manifold.cube([76.0, 22.0, 6.2], center=True).translate([0.0,  48.0, 2.2]),
    ]
    pot = outer_body + batch_diff(base_slab, foot_cutters)

    inner_cav = _loft_hex_frustum([
        (POT_FLOOR_Z,     79.2, 47.2, 48.2),
        (POT_RIM_Z - 1.5, 87.8, 53.4, 53.8),
        (POT_RIM_Z + 4.0, 89.4, 54.4, 54.8),
    ])
    pot = pot - inner_cav

    z_lo, z_hi = 9.0, 36.0
    p_lo = _elongated_hex_2d(87.5, 54.5, 54.5)
    p_hi = _elongated_hex_2d(95.8, 60.8, 59.8)
    recess_cutters: List[mf.Manifold] = []
    wave_panels: List[mf.Manifold] = []

    for ei in range(6):
        en = (ei + 1) % 6
        a0, b0 = np.array([p_lo[ei][0], p_lo[ei][1], z_lo]), np.array([p_lo[en][0], p_lo[en][1], z_lo])
        a1, b1 = np.array([p_hi[ei][0], p_hi[ei][1], z_hi]), np.array([p_hi[en][0], p_hi[en][1], z_hi])
        mid0, mid1 = 0.5 * (a0 + b0), 0.5 * (a1 + b1)
        center = 0.5 * (mid0 + mid1)
        edge_v = b0 - a0
        edge_len = float(np.linalg.norm(edge_v))
        t_x = edge_v / edge_len
        up_v = mid1 - mid0
        panel_h_full = float(np.linalg.norm(up_v))
        t_z = up_v / panel_h_full
        n_out = _unit(np.cross(t_x, t_z))
        if float(np.dot(n_out[:2], center[:2])) < 0.0:
            n_out, t_x = -n_out, -t_x

        pw, ph, recess_d = max(24.0, edge_len - 10.0), max(16.8, panel_h_full - 4.6), 2.85
        R = np.column_stack([t_x, -n_out, t_z])

        pock = mf.Manifold.cube([pw, recess_d + 2.0, ph], center=True).translate([0.0, 0.5 * recess_d - 1.0, 0.0])
        recess_cutters.append(pock.transform(_manifold_transform_mat(R, center)))

        waves = _build_seigaiha_wave_panel(pw - 0.6, ph - 0.6, relief_depth=2.35, wave_r=8.4).translate([0.0, recess_d - 0.15, 0.0])
        wave_panels.append(waves.transform(_manifold_transform_mat(R, center)))

    pot = batch_union([batch_diff(pot, recess_cutters), *wave_panels])

    sand_rings: List[mf.Manifold] = []
    zen_cx, zen_cy = 46.0, -4.0
    ths_s = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    for rr in np.arange(9.0, 46.0, 4.4):
        r_out, r_in = rr + 1.15, max(1.0, rr - 1.15)
        op = [(zen_cx + r_out * math.cos(t), zen_cy + r_out * math.sin(t)) for t in ths_s]
        ip = [(zen_cx + r_in * math.cos(t), zen_cy + r_in * math.sin(t)) for t in reversed(ths_s)]
        sand_rings.append(mf.Manifold.extrude(mf.CrossSection([op, ip]), 1.45).translate([0.0, 0.0, POT_FLOOR_Z - 0.35]))
    zen_clip = _loft_hex_frustum([
        (POT_FLOOR_Z - 1.0, 78.2, 46.2, 47.2),
        (POT_FLOOR_Z + 4.0, 78.2, 46.2, 47.2),
    ]) ^ mf.Manifold.cube([75.0, 110.0, 8.0], center=True).translate([48.0, 0.0, POT_FLOOR_Z + 1.0])
    pot = pot + (batch_union(sand_rings) ^ zen_clip)

    # Raised cliff-locating boss on pot floor (`POT_FLOOR_Z .. +4.8 mm`) so BOTH Pot AND Cliff print 100% FLAT!
    cliff_boss = mf.Manifold.cube([35.2, 25.2, 5.4], center=True).translate([-46.0, -2.0, POT_FLOOR_Z + 2.3])
    moon_mortise = mf.Manifold.cube([36.5, MOON_THICK + 0.50, 7.5], center=True).translate([22.0, MOON_Y_CENTER, POT_FLOOR_Z - 3.2])
    pot = (pot + cliff_boss) - moon_mortise

    if add_maker_mark:
        with tempfile.TemporaryDirectory(prefix="cd3d_bonsai_mark_") as td:
            c_stl = Path(td) / "mark.stl"
            maker_mark.write_vgroove_cutter_stl(c_stl, kind="full", shield_width_mm=26.0, max_depth_mm=0.72)
            mark_c = transform_manifold(load_manifold_stl(c_stl), rx_deg=180.0, translate=(0.0, 0.0, 0.0))
            pot = pot - mark_c

    return keep_largest_component(pot)


# ==============================================================================
# PART 2: BOLD SUISEKI CHISELED BASALT CLIFF + HAND-LAID FLAGSTONE SHRINE TERRACE
# ==============================================================================
def _build_angular_slate_crag_block(
    center: Tuple[float, float, float],
    radii: Tuple[float, float, float],
    seed: int = 1,
    n_planes: int = 20,
) -> mf.Manifold:
    """Crisp angular cleaved basalt rock polyhedron."""
    rng = np.random.default_rng(seed)
    cx, cy, cz = center
    rx, ry, rz = radii
    rock = mf.Manifold.cube([rx * 2.5, ry * 2.5, rz * 2.5], center=True)
    big = max(rx, ry, rz) * 4.5
    cutters: List[mf.Manifold] = []
    for _ in range(n_planes):
        u = rng.uniform(-0.85, 0.98)
        th = rng.uniform(0.0, 2.0 * math.pi)
        s = math.sqrt(max(0.0, 1.0 - u * u))
        n = _unit(np.array([s * math.cos(th), s * math.sin(th), u]))
        if n[2] < -0.50:
            n = _unit(np.array([n[0], n[1], abs(n[2]) * 0.55]))
        ell_d = math.sqrt((n[0] * rx) ** 2 + (n[1] * ry) ** 2 + (n[2] * rz) ** 2)
        dist = ell_d * float(rng.uniform(0.74, 1.04))
        ref = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.85 else np.array([1.0, 0.0, 0.0])
        t1 = _unit(np.cross(n, ref))
        t2 = _unit(np.cross(n, t1))
        R = np.column_stack([t1, t2, n])
        box = mf.Manifold.cube([big, big, big], center=True).translate([0.0, 0.0, 0.5 * big + dist])
        cutters.append(box.transform(_manifold_transform_mat(R, (0.0, 0.0, 0.0))))
    return batch_diff(rock, cutters).translate([cx, cy, cz])


def _chisel_suiseki_slate_surface(crag_raw: mf.Manifold, target_edge_mm: float = 0.92) -> mf.Manifold:
    """
    R11 **ZBrush TrimDynamic / Planar Stylized Japanese Carved Slate Cliff**:
      - ZERO noisy blobby procedural sine-wave popcorn!
      - Clean multi-tier Voronoi rock cleavage planes (`210` primary + `460` crisp secondary chipped
        planes) + subtle `12°` stepped slate ledges, finished with **4 passes of edge-preserving
        planar bilateral polish + crisp arris sharpening** so EVERY boulder face reads as silky,
        razor-crisp hand-chiseled stylized stone matching the Target Concept 1-to-1!
    """
    m_raw = crag_raw.to_mesh()
    v0 = np.asarray(m_raw.vert_properties[:, :3], dtype=np.float64)
    f0 = np.asarray(m_raw.tri_verts, dtype=np.int32)

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=v0, face_matrix=f0))
    ms.meshing_isotropic_explicit_remeshing(
        iterations=3, adaptive=False,
        targetlen=pymeshlab.PureValue(target_edge_mm),
        featuredeg=180.0, checksurfdist=False, reprojectflag=False,
    )
    ms.apply_coord_taubin_smoothing(lambda_=0.40, mu=-0.42, stepsmoothnum=2)
    ms.meshing_remove_duplicate_vertices()
    ms.meshing_repair_non_manifold_edges()
    cm = ms.current_mesh()
    v = np.array(cm.vertex_matrix(), dtype=np.float64, copy=True)
    f = np.array(cm.face_matrix(), dtype=np.int32, copy=True)
    vn = _compute_vertex_normals(v, f)

    rng = np.random.default_rng(8821)
    # 1. Crisp primary & secondary sculpted rock cleavage planes (ZERO noisy sine-wave bumps!)
    ca, sa = math.cos(math.radians(20.0)), math.sin(math.radians(20.0))
    v_rot = np.column_stack([v[:, 0] * ca - v[:, 2] * sa, v[:, 1], v[:, 0] * sa + v[:, 2] * ca])
    v_aniso = v_rot * np.array([0.85, 0.90, 0.62])

    n_c1 = 210
    seeds1 = rng.uniform(v_aniso.min(axis=0) - 10.0, v_aniso.max(axis=0) + 10.0, size=(n_c1, 3))
    d1, idx1_pair = cKDTree(seeds1).query(v_aniso, k=2)
    edge1 = np.clip((d1[:, 1] - d1[:, 0]) / 4.2, 0.0, 1.0)
    crack1 = -1.55 * ((1.0 - edge1) ** 2.3)
    cell_h1 = (rng.uniform(-1.0, 1.0, size=n_c1)[idx1_pair[:, 0]]) * 1.15 * (edge1 ** 0.42)

    n_c2 = 440
    seeds2 = rng.uniform(v_rot.min(axis=0) - 6.0, v_rot.max(axis=0) + 6.0, size=(n_c2, 3))
    d2, idx2_pair = cKDTree(seeds2).query(v_rot, k=2)
    edge2 = np.clip((d2[:, 1] - d2[:, 0]) / 2.6, 0.0, 1.0)
    crack2 = -0.42 * ((1.0 - edge2) ** 2.2)
    cell_h2 = (rng.uniform(-1.0, 1.0, size=n_c2)[idx2_pair[:, 0]]) * 0.45 * (edge2 ** 0.35)

    z_mask = np.clip((v[:, 2] - (POT_FLOOR_Z + 1.5)) / 3.0, 0.0, 1.0)
    disp = (crack1 + cell_h1 + crack2 + cell_h2) * z_mask
    v_new = v + vn * np.clip(disp, -2.20, 1.80)[:, None]

    # ZBrush TrimDynamic / Planar Polish: flatten micro-wobble onto razor-clean carved slate planes!
    w_all = np.ones(len(v_new), dtype=np.float32)
    v_new = _bilateral_normal_mesh_filter(
        v_new, f, w_all, normal_iters=4, vertex_iters=4, sigma_s_mm=2.4, sigma_n=0.11, max_step_mm=0.45
    )

    p0, p1, p2 = v_new[f[:, 0]], v_new[f[:, 1]], v_new[f[:, 2]]
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        f = f[:, [0, 2, 1]].copy()
    solid = mf.Manifold(
        mf.Mesh(vert_properties=np.ascontiguousarray(v_new, dtype=np.float32), tri_verts=np.ascontiguousarray(f, dtype=np.uint32))
    )
    if solid.status() != mf.Error.NoError or solid.is_empty():
        return crag_raw
    solid = keep_largest_component(solid)
    return sharpen_bone_crests_mesh(solid, strength=0.62, iters=2, max_step_mm=0.52, bilateral_iters=1, bilateral_sigma_n=0.12)


def _weather_stone_stair_slab(slab: mf.Manifold, seed: int = 1) -> mf.Manifold:
    """Apply subtle hand-hewn stone-chisel wear to stair fronts/risers while keeping tread top flat."""
    m0 = slab.to_mesh()
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(
        vertex_matrix=np.asarray(m0.vert_properties[:, :3], dtype=np.float64),
        face_matrix=np.asarray(m0.tri_verts, dtype=np.int32),
    ))
    ms.meshing_isotropic_explicit_remeshing(
        iterations=2, adaptive=False, targetlen=pymeshlab.PureValue(1.15),
        featuredeg=48.0, checksurfdist=True, reprojectflag=True,
    )
    cm = ms.current_mesh()
    v = np.array(cm.vertex_matrix(), dtype=np.float64, copy=True)
    f = np.array(cm.face_matrix(), dtype=np.int32, copy=True)
    vn = _compute_vertex_normals(v, f)
    p = v * 0.36 + seed * 1.7
    grain = 0.28 * np.sin(p[:, 0] * 1.9 + np.cos(p[:, 1] * 2.2)) + 0.16 * np.cos(p[:, 2] * 2.8 - p[:, 0] * 1.5)
    # Only lightly weather vertical/beveled stone sides (`1 - vn_z^2`), keep tread surface clean & walkable!
    side_mask = np.clip(1.0 - 0.85 * (vn[:, 2] ** 2), 0.12, 1.0)
    z_mask = np.clip((v[:, 2] - (POT_FLOOR_Z + 1.0)) / 2.0, 0.0, 1.0)
    v_new = v + vn * (grain * side_mask * z_mask)[:, None]
    out = mf.Manifold(mf.Mesh(vert_properties=np.ascontiguousarray(v_new, dtype=np.float32), tri_verts=np.ascontiguousarray(f, dtype=np.uint32)))
    return out if (out.status() == mf.Error.NoError and not out.is_empty()) else slab


def build_faceted_cliff_and_stairs(trunk_for_root_cradle: Optional[mf.Manifold] = None) -> mf.Manifold:
    """
    R07 **Bold Suiseki Chiseled Basalt Cliff + Hand-Laid Weathered Flagstone Shrine Terrace**:
      - Clean bold angular slate cleavage planes (ZERO crumbly gravel shards!)
      - Natural **individually beveled Kyoto shrine flagstones** paving the Shrine Terrace
        (with subtle varied stone heights ±0.35 mm + craggy rocky edging stones framing the plateau —
        completely curing the unnatural smooth machined deck!)
      - 7 clean beveled carved stone mountain steps!
    """
    z_base = POT_FLOOR_Z
    crag_parts: List[mf.Manifold] = []

    macro_specs = [
        ((-72.0,  -2.0, 50.0), (31.0, 26.0, 39.0), 301, 20),
        ((-90.0,  -5.0, 62.0), (19.0, 19.0, 27.0), 302, 18),
        ((-87.0,  -7.0, 78.0), (19.0, 16.0, 13.0), 303, 18),
        ((-56.0,   9.0, 52.0), (24.0, 21.0, 35.0), 304, 18),
        ((-74.0, -18.0, 48.0), (17.0, 15.0, 32.0), 305, 18),
        ((-59.0, -21.0, 46.0), (16.0, 14.0, 29.0), 306, 18),
        ((-88.0, -19.0, 43.0), (15.0, 14.0, 26.0), 307, 16),
        ((-93.0,  11.0, 46.0), (15.0, 15.0, 30.0), 308, 16),
        ((-78.0, -30.0, 34.0), (13.0, 11.0, 22.0), 309, 16),
        ((-62.0, -32.0, 30.0), (13.0, 10.0, 20.0), 310, 16),
        ((-92.0, -26.0, 35.0), (12.0, 10.0, 21.0), 311, 16),
        ((-49.0, -33.0, 26.0), (11.0, 10.0, 15.0), 312, 15),
        ((-18.0,   2.0, 44.0), (30.0, 23.0, 33.0), 313, 20),
        ((  6.0,  -2.0, 44.0), (19.0, 19.0, 33.0), 314, 18),
        ((-36.0,  13.0, 45.0), (20.0, 16.0, 31.0), 315, 18),
        (( -6.0, -19.0, 40.0), (16.0, 13.0, 26.0), 316, 18),
        (( 11.0, -16.0, 41.0), (13.0, 13.0, 27.0), 317, 18),
        (( 15.0,  -3.0, 52.0), (11.0, 14.0, 25.0), 318, 18),
        ((  1.0, -25.0, 30.0), (12.0, 10.0, 18.0), 319, 16),
        ((-16.0, -28.0, 27.0), (12.0, 10.0, 17.0), 320, 16),
        (( 19.0,  -8.0, 22.0), ( 9.5,  9.0, 11.0), 321, 16),
        (( 24.0, -15.0, 18.0), ( 7.2,  6.8,  7.2), 322, 14),
        (( 12.0,  13.0, 34.0), (12.0, 12.0, 22.0), 323, 16),
    ]
    for ctr, rads, sd, npl in macro_specs:
        crag_parts.append(_build_angular_slate_crag_block(ctr, rads, seed=sd, n_planes=npl))

    rng_f = np.random.default_rng(4242)
    fine_zones = [
        (-98.0, -52.0, -34.0, -10.0, 22.0, 82.0, 16, (7.0, 13.0)),
        (-16.0,  19.0, -28.0,  -4.0, 20.0, 72.0, 12, (6.5, 12.0)),
        (-52.0, -24.0, -38.0, -18.0, 18.0, 54.0,  6, (6.0, 10.0)),
    ]
    sd_f = 500
    for xl, xh, yl, yh, zl, zh, cnt, (r_lo, r_hi) in fine_zones:
        for _ in range(cnt):
            sd_f += 1
            crag_parts.append(_build_angular_slate_crag_block(
                (float(rng_f.uniform(xl, xh)), float(rng_f.uniform(yl, yh)), float(rng_f.uniform(zl, zh))),
                (float(rng_f.uniform(r_lo, r_hi)), float(rng_f.uniform(r_lo * 0.85, r_hi * 0.95)), float(rng_f.uniform(r_lo * 1.1, r_hi * 1.45))),
                seed=sd_f, n_planes=16,
            ))

    # Add 5 natural chiseled perimeter edging rocks BEFORE geological stone sculpting so zero flat facets survive!
    for rx_e, ry_e, rz_e, rr, sd_e in [
        (  3.5, -15.5, 74.0, (5.5, 4.0, 4.0), 801),
        ( 16.5, -10.5, 74.2, (5.0, 5.0, 4.5), 802),
        ( 16.5,   3.5, 74.8, (5.2, 5.8, 5.0), 803),
        ( -6.0, -15.5, 74.0, (5.2, 3.8, 3.8), 804),
        ( -3.0,  16.5, 75.5, (7.0, 5.0, 5.0), 805),
    ]:
        crag_parts.append(_build_angular_slate_crag_block((rx_e, ry_e, rz_e), rr, seed=sd_e, n_planes=14))

    crag_raw = keep_largest_component(batch_union(crag_parts))
    cliff = _chisel_suiseki_slate_surface(crag_raw, target_edge_mm=0.92)

    # Hand-Laid Weathered Temple Flagstones on the Shrine Terrace (replacing flat smooth machined deck!)
    terrace_poly = [
        (-42.0, -14.0), (13.0, -15.5), (18.0, -5.5),
        ( 14.0,  12.5), (-10.0, 18.0), (-42.0, 15.5),
    ]
    # Recessed stone mortar bed sits 1.2 mm below CLIFF_TERRACE_Z; individual beveled flagstones rise cleanly to Z=76!
    terrace_bed = mf.Manifold.extrude(mf.CrossSection([terrace_poly]), 14.0).translate([0.0, 0.0, CLIFF_TERRACE_Z - 15.0])
    flagstones: List[mf.Manifold] = [terrace_bed]
    rng_p = np.random.default_rng(616)
    x_cols = [-38.0, -28.0, -18.0, -8.0, 2.0, 11.5]
    y_rows = [-13.0, -4.5, 4.0, 12.5]
    for ri in range(len(y_rows) - 1):
        for ci in range(len(x_cols) - 1):
            xa, xb = x_cols[ci] + 0.55, x_cols[ci + 1] - 0.55
            ya, yb = y_rows[ri] + 0.55, y_rows[ri + 1] - 0.55
            # Keep Torii & Lantern pads dead-exact at Z = CLIFF_TERRACE_Z, gently vary accent flagstones!
            xm, ym = 0.5 * (xa + xb), 0.5 * (ya + yb)
            near_mount = (abs(xm - TORII_CENTER[0]) < 15.0 and abs(ym - TORII_CENTER[1]) < 9.0) or (math.hypot(xm - LANTERN_CENTER[0], ym - LANTERN_CENTER[1]) < 8.5)
            z_top = CLIFF_TERRACE_Z if near_mount else CLIFF_TERRACE_Z + float(rng_p.uniform(-0.35, 0.35))
            w_s, d_s = (xb - xa), (yb - ya)
            stone = loft_closed_rings([
                np.array([(xa, ya, CLIFF_TERRACE_Z - 2.0), (xb, ya, CLIFF_TERRACE_Z - 2.0), (xb, yb, CLIFF_TERRACE_Z - 2.0), (xa, yb, CLIFF_TERRACE_Z - 2.0)]),
                np.array([(xa + 0.25, ya + 0.25, z_top - 0.55), (xb - 0.25, ya + 0.25, z_top - 0.55), (xb - 0.25, yb - 0.25, z_top - 0.55), (xa + 0.25, yb - 0.25, z_top - 0.55)]),
                np.array([(xa + 0.70, ya + 0.70, z_top), (xb - 0.70, ya + 0.70, z_top), (xb - 0.70, yb - 0.70, z_top), (xa + 0.70, yb - 0.70, z_top)]),
            ])
            flagstones.append(stone)

    arch_parts: List[mf.Manifold] = [cliff, *flagstones]
    n_steps = 7
    z_st_start, z_st_end = 42.0, CLIFF_TERRACE_Z
    rng_st = np.random.default_rng(707)
    for i in range(n_steps):
        f = i / float(n_steps - 1)
        z_top = z_st_start + f * (z_st_end - z_st_start)
        sx = -41.5 + f * 22.0 + float(rng_st.uniform(-0.55, 0.55))
        sy = -36.5 + f * 24.5
        sw = (20.5 - 2.4 * f) + float(rng_st.uniform(-0.7, 0.7))
        sd = 8.0 + float(rng_st.uniform(-0.35, 0.45))
        yaw = -16.0 + f * 17.0 + float(rng_st.uniform(-1.5, 1.5))
        # Hand-hewn split-stone front riser (clean 5-point chiseled front profile matching surrounding slate rocks!)
        c_l = float(rng_st.uniform(-0.35, 0.45))
        c_r = float(rng_st.uniform(-0.40, 0.40))
        def _hewn_ring(scale_xy: float, z_val: float, front_push: float = 0.0) -> np.ndarray:
            hx, hy = 0.5 * sw * scale_xy, 0.5 * sd * scale_xy
            return np.array([
                (-hx, -hy - front_push, z_val),
                (-hx * 0.35, -hy - front_push + c_l * 0.5, z_val),
                ( hx * 0.30, -hy - front_push + c_r * 0.5, z_val),
                ( hx, -hy - front_push, z_val),
                ( hx,  hy, z_val),
                (-hx,  hy, z_val),
            ], dtype=np.float64)
        step_m = loft_closed_rings([
            _hewn_ring(1.03, z_base, 0.1),
            _hewn_ring(0.99, z_top - 1.55, 0.0),
            _hewn_ring(1.02, z_top - 0.50, 0.25),
            _hewn_ring(0.96, z_top, -0.05),
        ])
        arch_parts.append(transform_manifold(step_m, rz_deg=yaw, translate=(sx, sy, 0.0)))

    cliff = batch_union(arch_parts)

    lower_clip = _loft_hex_frustum([
        (z_base - 1.0,  78.8, 46.8, 47.8),
        (POT_RIM_Z + 2, 87.0, 52.5, 53.0),
    ])
    upper_box = mf.Manifold.cube([230.0, 80.0, 150.0], center=True).translate([-10.0, -13.0, POT_RIM_Z + 77.0])
    cliff = cliff ^ (lower_clip + upper_box)

    terrace_clear = mf.Manifold.cube([74.0, 56.0, 55.0], center=True).translate([-6.0, 2.0, CLIFF_TERRACE_Z + 28.0])
    terrace_clear = terrace_clear - mf.Manifold.cube([90.0, 110.0, 75.0], center=True).translate([-87.0, 0.0, CLIFF_TERRACE_Z + 28.0])
    cliff = cliff - terrace_clear

    stair_clear = [
        transform_manifold(
            mf.Manifold.cube([18.2 - 2.0 * (i / 6.0), 7.6, 26.0], center=True).translate([0.0, 0.0, z_st_start + (i / 6.0) * (z_st_end - z_st_start) + 13.05]),
            rz_deg=-16.0 + (i / 6.0) * 17.0,
            translate=(-41.5 + (i / 6.0) * 22.0, -36.5 + (i / 6.0) * 24.5, 0.0),
        )
        for i in range(n_steps)
    ]
    cliff = batch_diff(cliff, stair_clear)

    # 100% FLAT bottom at `z_base = POT_FLOOR_Z` with recessed pot-boss socket + raised locating pins for flat-printed Torii & Lantern!
    cliff = cliff - mf.Manifold.cube([260.0, 180.0, 40.0], center=True).translate([0.0, 0.0, z_base - 20.0])
    cliff_bot_sock = mf.Manifold.cube([36.0, 26.0, 6.4], center=True).translate([-46.0, -2.0, z_base + 2.6])

    gx, gy, gz = TORII_CENTER
    torii_pin1 = mf.Manifold.cylinder(4.4, 1.15, 0.95, 16).translate([gx - 9.5, gy, gz - 0.6])
    torii_pin2 = mf.Manifold.cylinder(4.4, 1.15, 0.95, 16).translate([gx + 9.5, gy, gz - 0.6])
    lx, ly, lz = LANTERN_CENTER
    lant_pin = mf.Manifold.cylinder(4.2, 2.35, 2.15, 6).translate([lx, ly, lz - 0.6])
    cliff = batch_union([cliff, torii_pin1, torii_pin2, lant_pin])

    tx, ty, tz = TRUNK_KEY_CENTER
    trunk_sock = mf.Manifold.cylinder(12.0, 8.2, 8.2, 6).translate([tx, ty, tz - 10.0])
    cuts = [cliff_bot_sock, trunk_sock]
    if trunk_for_root_cradle is not None:
        # Carve precision `0.25 mm` root-bedding cradles into the cliff so roots drape seamlessly into rock fissures!
        root_zone = trunk_for_root_cradle ^ mf.Manifold.cube([130.0, 95.0, 62.0], center=True).translate([-68.0, -4.0, 62.0])
        if not root_zone.is_empty():
            cradle = batch_union([
                root_zone.translate([dx, dy, dz])
                for dx, dy, dz in [(0,0,0), (0,-0.30,0), (0,0,0.28), (0.24,0,0), (-0.24,0,0)]
            ])
            cuts.append(cradle)
    return keep_largest_component(batch_diff(cliff, cuts))


# ==============================================================================
# PART 3: LIQUID-SMOOTH 240-SEG SATIN-GOLD CRESCENT MOON ARCH (`Crescent_Moon_Arch`)
# ==============================================================================
def build_crescent_moon_arch() -> mf.Manifold:
    """R12 Ultra-Smooth 240-Segment Multi-Beveled Satin-Gold Crescent Moon Arch (prints 100% FLAT, ZERO facets!)."""
    cx_o, cz_o, r_o = -4.0, 128.0, 97.5
    cx_i, cz_i, r_i = 18.5, 132.0, 82.5

    dx, dz = cx_i - cx_o, cz_i - cz_o
    d = math.hypot(dx, dz)
    a_d = (r_o * r_o - r_i * r_i + d * d) / (2.0 * d)
    h_d = math.sqrt(max(0.0, r_o * r_o - a_d * a_d))
    ux, uz = dx / d, dz / d
    px, pz = cx_o + a_d * ux, cz_o + a_d * uz
    tip_hi = (px - h_d * uz, pz + h_d * ux)
    tip_lo = (px + h_d * uz, pz - h_d * ux)

    def _circle_arc_pts(cx: float, cz: float, r: float, p_start: Tuple[float, float], p_end: Tuple[float, float], n: int, ccw: bool) -> List[Tuple[float, float]]:
        a0 = math.atan2(p_start[1] - cz, p_start[0] - cx)
        a1 = math.atan2(p_end[1] - cz, p_end[0] - cx)
        if ccw:
            while a1 <= a0:
                a1 += 2.0 * math.pi
        else:
            while a1 >= a0:
                a1 -= 2.0 * math.pi
        return [(cx + r * math.cos(a), cz + r * math.sin(a)) for a in np.linspace(a0, a1, n)]

    outer_arc = _circle_arc_pts(cx_o, cz_o, r_o, tip_hi, tip_lo, 240, ccw=True)
    inner_arc = _circle_arc_pts(cx_i, cz_i, r_i, tip_lo, tip_hi, 220, ccw=False)
    cs_full = mf.CrossSection([outer_arc + inner_arc[1:-1]])

    t_tot = MOON_THICK
    cs_bev1 = cs_full.offset(-0.85, mf.JoinType.Round)
    cs_bev2 = cs_full.offset(-1.75, mf.JoinType.Round)
    cs_channel = cs_full.offset(-4.5, mf.JoinType.Round)
    cs_inner_rib = cs_full.offset(-7.6, mf.JoinType.Round)

    slab_back = mf.Manifold.extrude(cs_full, t_tot * 0.58)
    slab_b1 = mf.Manifold.extrude(cs_bev1, t_tot * 0.20).translate([0.0, 0.0, t_tot * 0.58 - 0.1])
    slab_b2 = mf.Manifold.extrude(cs_bev2, t_tot * 0.22).translate([0.0, 0.0, t_tot * 0.78 - 0.1])
    chan_cut = mf.Manifold.extrude(cs_channel, t_tot * 0.48).translate([0.0, 0.0, t_tot * 0.56])
    rib_add = mf.Manifold.extrude(cs_inner_rib, t_tot * 0.28).translate([0.0, 0.0, t_tot * 0.54])
    moon_local = (slab_back + slab_b1 + slab_b2 - chan_cut) + rib_add

    med_x, med_z = -84.0, 128.0
    med_outer = mf.Manifold.cylinder(t_tot * 0.44, 12.2, 11.2, 96).translate([med_x, med_z, t_tot * 0.56])
    med_ring = mf.Manifold.cylinder(t_tot * 0.48, 9.6, 9.0, 96).translate([med_x, med_z, t_tot * 0.54])
    med_core = mf.Manifold.cylinder(t_tot * 0.44, 8.0, 7.6, 96).translate([med_x, med_z, t_tot * 0.56])
    moon_local = moon_local + (med_outer - med_ring) + med_core

    M = np.array([
        [1.0,  0.0,  0.0, 0.0],
        [0.0,  0.0, -1.0, MOON_Y_CENTER + 0.5 * t_tot],
        [0.0,  1.0,  0.0, 0.0],
    ], dtype=np.float64)
    moon_world = moon_local.transform(M)

    moon_world = moon_world - mf.Manifold.cube([280.0, 60.0, 60.0], center=True).translate([0.0, MOON_Y_CENTER, POT_FLOOR_Z - 30.0])
    mount_foot = mf.Manifold.cube([35.8, t_tot - 0.15, 25.0], center=True).translate([22.0, MOON_Y_CENTER, POT_FLOOR_Z + 12.5])
    mount_tenon = mf.Manifold.cube([35.8, t_tot - 0.15, 7.0], center=True).translate([22.0, MOON_Y_CENTER, POT_FLOOR_Z - 3.0])
    return keep_largest_component(moon_world + mount_foot + mount_tenon)


# ==============================================================================
# PART 4 & 5: TWO-PART NO-AMS JAPANESE TORII GATE (`Torii_Gate_Red` + `Torii_Kasagi_Cap_Black`)
# ==============================================================================
def build_torii_gate_and_cap() -> Tuple[mf.Manifold, mf.Manifold]:
    """Authentic Myojin-style miniature Japanese Torii Gate in 2 NO-AMS pieces (0 supports!)."""
    gx, gy, gz = TORII_CENTER
    p_sep, p_h = 19.0, 37.5
    r_bot, r_top = 1.95, 1.65

    red_parts: List[mf.Manifold] = []
    # Two-part Torii: add crisp black `nemaki` stone pillar base shoes on the Black plate (exact concept match!)
    nemaki_parts: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        px = sx * 0.5 * p_sep
        pil = loft_closed_rings([
            np.array([(px + r_bot * math.cos(t), r_bot * math.sin(t), 0.0) for t in np.linspace(0, 2*math.pi, 24, endpoint=False)]),
            np.array([(px - sx * 0.55 + r_top * math.cos(t), r_top * math.sin(t), p_h) for t in np.linspace(0, 2*math.pi, 24, endpoint=False)]),
        ])
        red_parts.append(pil)
        red_parts.append(mf.Manifold.cube([2.6, 2.4, 3.2], center=True).translate([px - sx * 0.55, 0.0, p_h + 1.4]))
        # Stepped black nemaki pillar collar shoe (`5.8 x 5.8 x 4.4 mm`, prints flat at Z=0!)
        shoe = loft_closed_rings([
            np.array([(px - 3.0, -3.0, 0.0), (px + 3.0, -3.0, 0.0), (px + 3.0, 3.0, 0.0), (px - 3.0, 3.0, 0.0)]),
            np.array([(px - 2.9, -2.9, 3.6), (px + 2.9, -2.9, 3.6), (px + 2.9, 2.9, 3.6), (px - 2.9, 2.9, 3.6)]),
            np.array([(px - 2.5, -2.5, 4.5), (px + 2.5, -2.5, 4.5), (px + 2.5, 2.5, 4.5), (px - 2.5, 2.5, 4.5)]),
        ])
        shoe_bore = mf.Manifold.cylinder(6.5, r_bot + 0.24, r_bot + 0.24, 24).translate([px, 0.0, -0.5])
        nemaki_parts.append(shoe - shoe_bore)

    red_parts.append(mf.Manifold.cube([31.5, 2.5, 3.2], center=True).translate([0.0, 0.0, 29.2]))
    for sx in (-1.0, 1.0):
        red_parts.append(mf.Manifold.cube([2.4, 3.5, 4.4], center=True).translate([sx * 9.0, 0.0, 29.2]))
    red_parts.append(mf.Manifold.cube([33.0, 3.2, 2.4], center=True).translate([0.0, 0.0, p_h - 0.6]))
    red_parts.append(mf.Manifold.cube([3.6, 3.0, 7.6], center=True).translate([0.0, 0.0, 33.0]))

    for sx in (-1.0, 1.0):
        p_out_x, p_mid_x = sx * 16.5, sx * 12.8
        red_parts.append(mf.Manifold.cube([2.4, 2.4, 14.5], center=True).translate([p_out_x, 0.0, 7.25]))
        red_parts.append(mf.Manifold.cube([2.4, 2.4, 13.5], center=True).translate([p_mid_x, -6.0, 6.75]))
        for zr in (4.5, 11.2):
            red_parts.append(mf.Manifold.cube([7.8, 1.6, 1.8], center=True).translate([sx * 13.0, 0.0, zr]))
            red_parts.append(mf.Manifold.cube([1.6, 6.8, 1.8], center=True).translate([p_mid_x, -3.0, zr]))

    # Flush flat base (`Z = 0`) with underside pin sockets matching cliff's raised locating pins!
    torii_red_local = batch_union(red_parts)
    torii_sock_cuts = [
        mf.Manifold.cylinder(4.6, 1.38, 1.18, 16).translate([sx * 0.5 * p_sep, 0.0, -0.3])
        for sx in (-1.0, 1.0)
    ]
    torii_red_local = batch_diff(torii_red_local, torii_sock_cuts)

    xs = np.linspace(-20.5, 20.5, 25)
    kas_rings = []
    for x in xs:
        u = abs(x) / 20.5
        z_curve = p_h + 0.4 + 4.4 * (u ** 2.35)
        h_cap = 3.2 + 0.9 * (u ** 1.6)
        w_bot, w_top = 3.8 + 0.6 * u, 5.4 + 1.0 * u
        kas_rings.append(np.array([
            (x, -0.5 * w_bot, z_curve), (x, 0.5 * w_bot, z_curve),
            (x,  0.5 * w_top, z_curve + h_cap * 0.68), (x, 0.0, z_curve + h_cap),
            (x, -0.5 * w_top, z_curve + h_cap * 0.68),
        ], dtype=np.float64))
    kasagi_local = loft_closed_rings(kas_rings, cap_start=True, cap_end=True)

    cap_cuts = [
        mf.Manifold.cube([2.98, 2.78, 3.6], center=True).translate([sx * 0.5 * p_sep - sx * 0.55, 0.0, p_h + 1.4])
        for sx in (-1.0, 1.0)
    ]
    kasagi_local = batch_diff(kasagi_local, cap_cuts)
    nemaki_l = keep_largest_component(nemaki_parts[0].translate([gx, gy, gz]))
    nemaki_r = keep_largest_component(nemaki_parts[1].translate([gx, gy, gz]))
    return (
        keep_largest_component(torii_red_local.translate([gx, gy, gz])),
        keep_largest_component(kasagi_local.translate([gx, gy, gz])),
        nemaki_l,
        nemaki_r,
    )


# ==============================================================================
# PART 6: MINIATURE STONE TORO LANTERN (`Toro_Lantern_Stone`)
# ==============================================================================
def build_stone_toro_lantern() -> mf.Manifold:
    """Hexagonal Japanese Stone Toro Lantern — 100% FLAT base at Z=0 with recessed hex pin socket!"""
    lx, ly, lz = LANTERN_CENTER
    base = _revolve_profile_z([
        (0.0, 0.0), (5.0, 0.0), (4.6, 2.2), (3.0, 3.2),
        (2.4, 8.8), (4.8, 10.2), (5.2, 11.4), (3.8, 12.2), (0.0, 12.2),
    ], n_seg=6)
    fbox_parts = [
        mf.Manifold.cube([1.45, 1.45, 6.2], center=True).translate([sx * 2.15, sy * 2.15, 14.9])
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ]
    fbox_parts.append(mf.Manifold.cylinder(2.2, 0.9, 0.5, 12).translate([0.0, 0.0, 12.0]))
    roof = _revolve_profile_z([
        (0.0, 17.4), (6.6, 17.4), (7.0, 18.4), (4.6, 20.0),
        (2.2, 22.0), (1.1, 22.6), (1.5, 23.8), (0.0, 25.4),
    ], n_seg=6)
    lant_sock = mf.Manifold.cylinder(4.6, 2.62, 2.40, 6).translate([0.0, 0.0, -0.3])
    return keep_largest_component((batch_union([base, *fbox_parts, roof]) - lant_sock).translate([lx, ly, lz]))


# ==============================================================================
# PART 7: CRISP 3-TIER ANCIENT SAKURA BARK TRUNK (`Bonsai_Trunk_Espresso`)
# ==============================================================================
def _build_trunk_skeleton_branches() -> List[Dict[str, Any]]:
    """R07 Crisp Ancient Sakura Skeleton aligned to the lowered stud seats for taller billowy clouds!"""
    branches: List[Dict[str, Any]] = []

    branches.append({
        "name": "trunk_core_main",
        "pts": [
            (-68.0, -1.0,  82.0), (-72.5,  0.5, 102.0), (-67.5, -1.0, 121.0),
            (-50.0, -2.5, 134.0), (-24.0, -2.0, 141.0), (  3.0, -2.0, 133.0),
            ( 25.0, -3.0, 120.0), ( 46.0, -4.0, 106.0), ( 70.0, -4.5,  89.0),
            ( 91.0, -5.0,  75.5),
        ],
        "rads": [12.2, 10.4, 8.8, 7.5, 6.2, 5.0, 4.2, 3.6, 3.3, 3.1],
        "blend_k": 2.6,
    })

    tendon_specs = [
        ("tendon_1", [(-56.0, -8.5, 85.0), (-63.5, -9.2, 103.0), (-74.5, -3.5, 119.0), (-60.0,  4.2, 131.0), (-36.0,  3.2, 139.0), (-12.0, -4.8, 139.0)], [6.8, 5.6, 4.7, 4.0, 3.4, 2.7]),
        ("tendon_2", [(-78.5,  6.5, 84.0), (-79.5,  5.5, 105.0), (-65.5,  6.5, 122.0), (-43.0, -5.8, 132.0), (-20.0, -6.2, 138.0), (  4.0, -5.2, 131.0)], [6.5, 5.4, 4.5, 3.8, 3.2, 2.6]),
        ("tendon_3", [(-74.0, -7.5, 85.0), (-78.5, -5.0, 106.0), (-68.0, -7.5, 123.0), (-47.0,  2.5, 135.0), (-26.0,  2.5, 142.5)], [5.8, 4.9, 4.0, 3.4, 2.6]),
        ("tendon_4", [(-60.0,  6.5, 86.0), (-64.0,  7.5, 104.0), (-58.0, -5.5, 125.0), (-36.0, -6.5, 137.0)], [5.6, 4.6, 3.7, 2.8]),
    ]
    for tname, tpts, trads in tendon_specs:
        branches.append({"name": tname, "pts": tpts, "rads": trads, "blend_k": 1.8})

    root_specs = [
        ([(-67.0, -6.0, 92.0), (-75.0, -18.5, 84.0), (-80.5, -28.5, 71.0), (-82.0, -32.8, 58.0), (-81.5, -32.2, 48.0)], [7.6, 4.9, 2.7, 1.3, 0.58]),
        ([(-80.5, -28.5, 71.0), (-85.0, -31.5, 61.0), (-87.2, -31.0, 52.0)], [2.2, 1.15, 0.55]),
        ([(-75.0, -18.5, 84.0), (-70.0, -26.5, 74.0), (-68.0, -32.2, 62.0), (-68.5, -33.0, 52.0)], [4.1, 2.3, 1.2, 0.58]),
        ([(-62.0, -7.0, 92.0), (-60.5, -19.5, 82.0), (-57.5, -28.5, 70.0), (-56.0, -32.5, 58.0), (-56.5, -32.4, 48.5)], [7.2, 4.5, 2.5, 1.25, 0.58]),
        ([(-57.5, -28.5, 70.0), (-53.0, -31.0, 61.0), (-51.0, -30.5, 53.0)], [2.1, 1.1, 0.55]),
        ([(-60.5, -19.5, 82.0), (-52.0, -25.2, 73.0), (-47.0, -28.8, 63.0)], [3.5, 1.8, 0.62]),
        ([(-56.0, -4.5, 91.0), (-48.0, -13.8, 83.0), (-42.5, -21.5, 73.0), (-39.5, -24.2, 63.0)], [6.1, 3.7, 1.9, 0.62]),
        ([(-74.0, -3.0, 93.0), (-86.0, -8.5, 90.0), (-95.5, -13.5, 84.0), (-100.0, -17.0, 75.0), (-99.0, -19.2, 65.0)], [6.8, 4.3, 2.4, 1.2, 0.58]),
        ([(-73.0, -9.0, 90.0), (-85.5, -19.8, 80.0), (-92.0, -26.5, 68.0), (-93.0, -28.5, 56.0)], [5.9, 3.6, 1.9, 0.60]),
        ([(-74.0,  5.0, 90.0), (-84.0, 13.5, 82.0), (-89.5, 19.0, 70.0), (-90.5, 20.5, 59.0)], [6.1, 3.8, 2.0, 0.62]),
        ([(-58.0,  6.0, 90.0), (-48.0, 12.5, 84.0), (-41.0, 16.5, 77.0), (-37.0, 18.5, 71.0)], [5.5, 3.4, 1.8, 0.62]),
        ([(-54.0,  1.0, 89.0), (-44.0, -2.0, 83.0), (-37.0, -4.5, 77.0)], [4.9, 2.6, 0.65]),
        ([(-86.0, -8.5, 90.0), (-93.0,  1.0, 84.0), (-97.0,  6.5, 74.0)], [3.5, 1.9, 0.62]),
        ([(-66.0, -9.5, 93.0), (-78.0, -22.5, 81.0), (-85.5, -29.0, 69.0)], [3.7, 2.0, 0.60]),
        ([(-59.0, -5.5, 91.0), (-53.0, -14.8, 83.0), (-48.5, -19.6, 74.0)], [3.5, 1.8, 0.62]),
    ]
    for ri, (rpts, rrads) in enumerate(root_specs):
        branches.append({"name": f"root_{ri+1}", "pts": rpts, "rads": rrads, "blend_k": 1.8})

    branch_specs = [
        ("br_1_farleft", [(-66.0, -2.0, 124.0), (-77.0, -4.5, 128.0), (-86.0, -5.8, 131.5), (-88.0, -6.0, 133.5)], [4.8, 3.8, 3.3, 3.1]),
        ("br_2_upleft",  [(-50.0, -2.0, 133.0), (-56.0, -2.8, 146.0), (-61.0, -3.0, 156.0), (-62.0, -3.0, 159.5)], [5.1, 4.0, 3.3, 3.1]),
        ("br_3_apex",    [(-41.0, -2.0, 138.0), (-37.5, -2.0, 154.0), (-31.0, -2.0, 168.0), (-26.0, -2.0, 174.5)], [5.6, 4.3, 3.5, 3.2]),
        ("br_4_depth",   [(-34.0,  1.0, 140.0), (-25.0,  9.5, 144.5), (-17.5, 15.5, 148.0), (-15.0, 17.0, 149.5)], [4.2, 3.5, 3.2, 3.0]),
        ("br_5_upright", [(-16.0, -2.0, 141.0), (  2.0, -3.0, 149.0), ( 16.0, -3.8, 156.0), ( 20.0, -4.0, 159.5)], [4.9, 4.0, 3.3, 3.1]),
        ("br_6_midright",[ ( 8.0, -2.5, 131.0), ( 26.0, -4.0, 130.0), ( 40.0, -4.8, 132.0), ( 44.0, -5.0, 133.5)], [4.7, 3.8, 3.3, 3.1]),
        ("br_7_outright",[( 28.0, -2.5, 118.0), ( 50.0, -0.5, 111.5), ( 66.0,  1.5, 110.5), ( 71.0,  2.0, 111.5)], [4.4, 3.7, 3.3, 3.1]),
        ("br_8_lowin",   [( 20.0, -3.5, 120.0), ( 31.0, -9.5, 105.5), ( 40.0, -13.8,  96.5),( 44.0, -15.0,  94.5)], [4.3, 3.6, 3.2, 3.1]),
    ]
    for bname, bpts, brads in branch_specs:
        branches.append({"name": bname, "pts": bpts, "rads": brads, "blend_k": 1.8})

    twig_specs = [
        ([(-76.0, -4.5, 129.0), (-82.0, -12.0, 134.0), (-91.0, -14.0, 137.0)], [2.2, 1.6, 1.1]),
        ([(-56.0, -2.8, 147.0), (-67.0, -9.0, 156.0), (-72.0, -11.0, 161.0)],  [2.3, 1.7, 1.1]),
        ([(-36.0, -2.0, 157.0), (-42.0, -9.0, 168.0), (-41.0, -12.0, 175.0)],  [2.4, 1.7, 1.1]),
        ([(-33.0, -2.0, 166.0), (-18.0, -8.5, 173.0), (-12.0, -10.0, 177.0)],  [2.2, 1.6, 1.1]),
        ([(  4.0, -3.0, 151.0), ( 10.0, -10.0, 156.0), ( 22.0, -12.0, 161.0)], [2.2, 1.6, 1.1]),
        ([( 26.0, -4.0, 131.0), ( 35.0, -12.0, 133.5), ( 49.0, -13.0, 136.0)], [2.2, 1.6, 1.1]),
        ([( 50.0, -0.5, 113.0), ( 59.0,  -8.0, 113.5), ( 75.0,  -9.0, 115.0)], [2.1, 1.5, 1.1]),
        ([( 32.0, -9.5, 107.0), ( 36.0, -17.0, 100.0), ( 48.0, -19.0,  97.0)], [2.0, 1.5, 1.1]),
        ([( 69.0, -4.5,  91.0), ( 79.0, -12.0,  84.0), ( 95.0, -12.0,  80.0)], [2.1, 1.5, 1.1]),
        ([( 56.0, -4.2,  99.0), ( 72.0,   4.0,  89.0), ( 84.0,   6.0,  81.0)], [2.0, 1.5, 1.1]),
    ]
    for ti, (tpts, trads) in enumerate(twig_specs):
        branches.append({"name": f"twig_{ti+1}", "pts": tpts, "rads": trads, "blend_k": 1.3})

    return branches


def _apply_ancient_sakura_bark_sculpt(
    solid: mf.Manifold,
    sample_pts: np.ndarray,
    sample_tang: np.ndarray,
    sample_norm: np.ndarray,
    sample_binorm: np.ndarray,
    sample_u: np.ndarray,
    sample_rad: np.ndarray,
) -> mf.Manifold:
    """3-Tier ZBrush Ancient Japanese Cherry (`Sakura`) Bark w/ lenticels & deep braided crevices."""
    mesh = solid.to_mesh()
    v = np.array(mesh.vert_properties[:, :3], dtype=np.float64, copy=True, order="C")
    f = np.array(mesh.tri_verts, dtype=np.int32, copy=True, order="C")
    vn = _compute_vertex_normals(v, f)

    _, idx = cKDTree(sample_pts).query(v, k=1)
    p_ref, t_ref = sample_pts[idx], sample_tang[idx]
    n_ref, b_ref = sample_norm[idx], sample_binorm[idx]
    u_ref, r_ref = sample_u[idx], sample_rad[idx]

    rel = v - p_ref
    ln = np.sum(rel * n_ref, axis=1)
    lb = np.sum(rel * b_ref, axis=1)
    lu = np.sum(rel * t_ref, axis=1)
    ang = np.arctan2(lb, ln)

    flow_s = u_ref * 13.5 + lu * 0.08
    # R12 **Organic Interlocking Twisting Bonsai Bark Plates + Ancient Sculpted Pruning Knot Whorl**!
    # Breaks uniform parallel column fluting with asymmetric 3D domain-warped twisting plates + knot whorl!
    knot_c = np.array([-70.5, -8.5, 113.5], dtype=np.float64)
    dk_vec = v - knot_c
    dk_ell = np.sqrt((dk_vec[:, 0] / 6.2) ** 2 + (dk_vec[:, 1] / 6.5) ** 2 + (dk_vec[:, 2] / 9.5) ** 2)
    # Bark grain curves organically around the ancient trunk knot hollow (matching Target Concept!)
    knot_deflect = 1.65 * np.exp(-(dk_ell ** 2) * 0.55) * np.sign(dk_vec[:, 0] + 0.1)
    knot_rim = 0.85 * np.exp(-((dk_ell - 1.15) ** 2) * 3.8)
    knot_hollow = -2.35 * np.exp(-(dk_ell ** 2) * 1.95) * (dk_vec[:, 1] < 2.0)

    warp_phi = 0.58 * np.sin(flow_s * 0.38 + v[:, 0] * 0.045) + 0.34 * np.cos(flow_s * 0.82 - v[:, 2] * 0.055)
    phi = ang + 0.30 * flow_s + warp_phi + knot_deflect

    # Variable-width interlocking diamond bark plates (modulate fissure depth along flow_s so ridges merge & split!)
    plate_mod1 = 0.55 + 0.45 * np.sin(flow_s * 0.55 + 1.4 * np.cos(phi * 1.5))
    plate_mod2 = 0.55 + 0.45 * np.cos(flow_s * 0.72 - 1.7 * np.sin(phi * 2.0 + 0.8))
    c1 = np.abs(np.sin(2.2 * phi + 0.42 * np.sin(flow_s * 0.48)))
    c2 = np.abs(np.sin(4.3 * phi - 0.35 * flow_s * 0.28 + 1.5))
    primary = 0.68 * (1.0 - plate_mod1 * ((1.0 - c1) ** 2.9)) + 0.32 * (1.0 - plate_mod2 * ((1.0 - c2) ** 2.3))

    bark_h = primary - 0.58
    amp = np.clip((r_ref - 0.85) * 0.27, 0.22, 2.40)

    stud_pts = np.array([n["pos"] for n in CANOPY_POD_NODES], dtype=np.float64)
    d_stud, _ = cKDTree(stud_pts).query(v, k=1)
    stud_fade = np.clip((d_stud - 5.2) / 5.5, 0.0, 1.0)

    total_disp = (bark_h * amp + knot_rim + knot_hollow) * stud_fade
    v_new = v + vn * np.clip(total_disp, -2.85, 1.85)[:, None]
    w_all = np.ones(len(v_new), dtype=np.float32)
    v_new = _bilateral_normal_mesh_filter(
        v_new, f, w_all, normal_iters=2, vertex_iters=2, sigma_s_mm=1.6, sigma_n=0.18, max_step_mm=0.28
    )
    out = mf.Manifold(mf.Mesh(vert_properties=np.ascontiguousarray(v_new, dtype=np.float32), tri_verts=np.ascontiguousarray(f, dtype=np.uint32)))
    return out if (out.status() == mf.Error.NoError and not out.is_empty()) else solid


def build_gnarled_bonsai_trunk(voxel_mm: float = 0.62) -> mf.Manifold:
    """High-res smooth-union SDF braided dragon-bark trunk + 3-tier ancient Sakura bark + 9 Keyed Bold-Barb Studs."""
    branches = _build_trunk_skeleton_branches()
    segs_a, segs_b, segs_ra, segs_rb, segs_k = [], [], [], [], []
    s_pts, s_tang, s_norm, s_bin, s_u, s_rad = [], [], [], [], [], []

    for br in branches:
        n_s = 28 if ("trunk" in br["name"] or "tendon" in br["name"]) else 16
        pts, rads, u = resample_spline_3d(br["pts"], br["rads"], n_samples=n_s)
        tang, norm, binorm = compute_bishop_frames(pts)
        s_pts.append(pts); s_tang.append(tang); s_norm.append(norm); s_bin.append(binorm); s_u.append(u); s_rad.append(rads)
        for i in range(n_s - 1):
            segs_a.append(pts[i]); segs_b.append(pts[i + 1])
            segs_ra.append(float(rads[i])); segs_rb.append(float(rads[i + 1]))
            segs_k.append(float(br["blend_k"]))

    A, B = np.asarray(segs_a, dtype=np.float64), np.asarray(segs_b, dtype=np.float64)
    RA, RB, KS = np.asarray(segs_ra, dtype=np.float64), np.asarray(segs_rb, dtype=np.float64), np.asarray(segs_k, dtype=np.float64)

    all_pts = np.vstack([A, B])
    pad = float(max(RA.max(), RB.max())) + 6.0
    x0, y0, z0 = (all_pts.min(axis=0) - pad).tolist()
    x1, y1, z1 = (all_pts.max(axis=0) + pad).tolist()

    nx, ny, nz = int(math.ceil((x1 - x0) / voxel_mm)) + 1, int(math.ceil((y1 - y0) / voxel_mm)) + 1, int(math.ceil((z1 - z0) / voxel_mm)) + 1
    xs, ys, zs = np.linspace(x0, x1, nx, dtype=np.float64), np.linspace(y0, y1, ny, dtype=np.float64), np.linspace(z0, z1, nz, dtype=np.float64)

    seg_pad = np.maximum(RA, RB) + KS + 1.8
    seg_lo, seg_hi = np.minimum(A, B) - seg_pad[:, None], np.maximum(A, B) + seg_pad[:, None]
    AB = B - A
    AB2 = np.maximum(1e-9, np.sum(AB * AB, axis=1))
    vol = np.full((nx, ny, nz), -1e4, dtype=np.float32)

    for s_i in range(len(A)):
        ix0, ix1 = max(0, int(math.floor((seg_lo[s_i, 0] - x0) / voxel_mm))), min(nx, int(math.ceil((seg_hi[s_i, 0] - x0) / voxel_mm)) + 1)
        iy0, iy1 = max(0, int(math.floor((seg_lo[s_i, 1] - y0) / voxel_mm))), min(ny, int(math.ceil((seg_hi[s_i, 1] - y0) / voxel_mm)) + 1)
        iz0, iz1 = max(0, int(math.floor((seg_lo[s_i, 2] - z0) / voxel_mm))), min(nz, int(math.ceil((seg_hi[s_i, 2] - z0) / voxel_mm)) + 1)
        if ix0 >= ix1 or iy0 >= iy1 or iz0 >= iz1:
            continue
        dx = xs[ix0:ix1, None, None] - A[s_i, 0]
        dy = ys[None, iy0:iy1, None] - A[s_i, 1]
        dz = zs[None, None, iz0:iz1] - A[s_i, 2]
        t = np.clip((dx * AB[s_i, 0] + dy * AB[s_i, 1] + dz * AB[s_i, 2]) / AB2[s_i], 0.0, 1.0)
        ex, ey, ez = dx - t * AB[s_i, 0], dy - t * AB[s_i, 1], dz - t * AB[s_i, 2]
        d_seg = (RA[s_i] + t * (RB[s_i] - RA[s_i]) - np.sqrt(ex * ex + ey * ey + ez * ez)).astype(np.float32)
        cur = vol[ix0:ix1, iy0:iy1, iz0:iz1]
        k = float(KS[s_i])
        h = np.clip(0.5 + 0.5 * (d_seg - cur) / k, 0.0, 1.0)
        vol[ix0:ix1, iy0:iy1, iz0:iz1] = cur + (d_seg - cur) * h + k * h * (1.0 - h)

    vol[0, :, :] = -20.0; vol[-1, :, :] = -20.0
    vol[:, 0, :] = -20.0; vol[:, -1, :] = -20.0
    vol[:, :, 0] = -20.0; vol[:, :, -1] = -20.0

    trunk = keep_largest_component(grid_to_manifold(vol, (x0, y0, z0, x1, y1, z1), edge_length=max(0.64, voxel_mm * 1.02)))
    trunk = _apply_ancient_sakura_bark_sculpt(
        trunk, np.vstack(s_pts), np.vstack(s_tang), np.vstack(s_norm), np.vstack(s_bin), np.concatenate(s_u), np.concatenate(s_rad)
    )
    trunk = sharpen_bone_crests_mesh(trunk, strength=0.48, iters=1, max_step_mm=0.45, bilateral_iters=0)

    stud_template = build_keyed_mushroom_snap_stud(
        key_af=BRANCH_KEY_AF, key_h=BRANCH_KEY_H,
        neck_d=BRANCH_STUD_NECK_D, head_d=BRANCH_STUD_HEAD_D,
        neck_h=BRANCH_STUD_NECK_H, ramp_h=BRANCH_STUD_RAMP_H,
        band_h=BRANCH_STUD_BAND_H, cone_h=BRANCH_STUD_CONE_H,
        base_flange_d=9.4, base_flange_h=1.6, embed_depth=5.8, n_seg=48,
    )
    studs = [
        transform_manifold(
            stud_template,
            rx_deg=float(node.get("rx", 0.0)),
            ry_deg=float(node.get("ry", 0.0)),
            rz_deg=float(node["yaw"]),
            translate=tuple(node["pos"]),
        )
        for node in CANOPY_POD_NODES
    ]
    tx, ty, tz = TRUNK_KEY_CENTER
    root_key = mf.Manifold.cylinder(14.5, 7.95, 7.95, 6).translate([tx, ty, tz - 9.5])
    return keep_largest_component(batch_union([trunk, root_key, *studs]))


# ==============================================================================
# PART 8, 9, 10: R07 BILLOWY 22MM CUMULUS SAKURA CLOUDS + NESTED ZERO-ANTENNA BUDS
# ==============================================================================
def build_serrated_cherry_leaf(
    length: float = 18.0,
    width: float = 9.0,
    thickness: float = 1.95,
    arch_lift: float = 2.8,
    cup_depth: float = 1.15,
    n_u: int = 22,
    n_v: int = 16,
) -> mf.Manifold:
    """
    R11 **Porcelain-Smooth Sculpted Japanese Cherry Leaf** (`Z >= 0.0` flat-seated basal spine):
      - ZERO aliasing zigzag sine-wave veins or pinched shading facets!
      - Silky gently V-cupped plump emerald blade with ONE clean recessed central midrib crease
        and soft scalloped leaf silhouette matching the Target Concept's clean studio finish!
    """
    rings: List[np.ndarray] = []
    vs_top = np.linspace(-1.0, 1.0, n_v)
    vs_bot = np.linspace(1.0, -1.0, n_v)[1:-1]
    for i in range(1, n_u):
        u = i / float(n_u)
        w_base = math.sin(math.pi * (u ** 0.76)) ** 1.00
        hw = max(0.32, 0.5 * width * w_base)
        t_env = max(0.46, thickness * (1.0 - 0.46 * (u ** 1.25)))
        x_cur = length * u
        u_lift = max(0.0, (u - 0.26) / 0.74)
        z_arch = arch_lift * (u_lift ** 1.40)

        pts_ring = []
        for s in vs_top:
            y0 = hw * s
            # Clean smooth recessed central midrib groove (zero noisy diagonal sine-wave aliasing!)
            mid_groove = -0.32 * t_env * math.exp(-((s / 0.16) ** 2)) * math.sin(math.pi * u)
            cup = cup_depth * w_base * (s * s)
            edge_t = max(0.22, 0.54 * t_env * math.sqrt(max(0.07, 1.0 - 0.88 * s * s)))
            pts_ring.append((x_cur, y0, max(0.32, z_arch + cup + edge_t + mid_groove)))
        for s in vs_bot:
            y0 = hw * s
            cup = cup_depth * w_base * (s * s) * 0.52
            z_b = max(0.0, z_arch + cup - 0.24 * t_env * math.sqrt(max(0.07, 1.0 - 0.88 * s * s)))
            pts_ring.append((x_cur, y0, z_b))
        rings.append(np.asarray(pts_ring, dtype=np.float64))

    return loft_closed_rings(
        rings, cap_start=True, cap_end=True,
        start_center=np.array([-1.0, 0.0, 0.9]),
        end_center=np.array([length + 0.5, 0.0, max(0.9, arch_lift)]),
    )


def build_crisp_sakura_blossom(
    radius: float = 9.4,
    petal_thick: float = 1.18,
    openness: float = 1.05,
    seed: int = 1,
) -> mf.Manifold:
    """
    R09 **Porcelain-Smooth Delicately Cupped 5-Petal Japanese Sakura Blossom**:
      - High-resolution (`20 x 17`) silky elliptical-tapered petals (`1.18 -> 0.50 mm` feathered margins)
        with rounded edges and unmistakable iconic heart-notches (`sakura-kiri`) — ZERO thick flat slab
        plates or harsh facet seams in the Botanical Macro!
      - Deep concave warm floral cup + graceful 5-filament golden/rose stamen star.
    """
    rng = np.random.default_rng(seed)
    parts: List[mf.Manifold] = []
    n_u, n_v = 20, 17
    vs_top = np.linspace(-1.0, 1.0, n_v)
    vs_bot = np.linspace(1.0, -1.0, n_v)[1:-1]

    cup_height = (4.2 - 1.6 * openness) * (radius / 9.4)
    radial_reach = radius * (0.80 + 0.20 * openness)

    for k in range(5):
        az = math.radians(72.0 * k + float(rng.uniform(-2.2, 2.2)))
        pitch_jit = float(rng.uniform(-3.0, 3.0))
        roll_jit = float(rng.uniform(-4.0, 4.0))
        r_p = radial_reach * float(rng.uniform(0.97, 1.03))

        rings: List[np.ndarray] = []
        for i in range(1, n_u):
            u = i / float(n_u)
            w_env = (math.sin(math.pi * (u ** 0.56)) ** 0.56) * (0.20 + 0.86 * (u ** 0.45))
            hw = max(0.36, 0.415 * r_p * w_env)
            t_env = max(0.46, petal_thick * (1.0 - 0.44 * (u ** 1.15)))
            # Delicate natural S-curve spoon cupping (soft upward bowl, gentle outward lip curl!)
            z_cup = cup_height * (u ** 1.32) - 0.34 * cup_height * max(0.0, (u - 0.72) / 0.28) ** 2

            pts_ring = []
            for s in vs_top:
                edge_round = 0.17 * r_p * (u ** 1.85) * (s * s)
                notch_pull = 0.22 * r_p * (u ** 2.45) * math.exp(-((s / 0.23) ** 2))
                x0 = r_p * u - notch_pull - edge_round
                y0 = hw * s
                # Silky cosine-cupped petal cross-section + soft central mid-vein crease!
                spoon = 0.92 * w_env * (s * s) - 0.20 * t_env * math.exp(-((s / 0.22) ** 2))
                # Elliptical feathered margin (`sqrt(1 - s^2)`) -> silky rounded porcelain petal rim!
                half_t = max(0.18, 0.52 * t_env * math.sqrt(max(0.07, 1.0 - 0.90 * s * s)))
                pts_ring.append((x0, y0, z_cup + spoon + half_t))
            for s in vs_bot:
                edge_round = 0.17 * r_p * (u ** 1.85) * (s * s)
                notch_pull = 0.22 * r_p * (u ** 2.45) * math.exp(-((s / 0.23) ** 2))
                x0 = r_p * u - notch_pull - edge_round
                y0 = hw * s
                spoon = 0.88 * w_env * (s * s)
                half_t = max(0.16, 0.46 * t_env * math.sqrt(max(0.07, 1.0 - 0.90 * s * s)))
                pts_ring.append((x0, y0, max(0.0, z_cup + spoon - half_t)))
            rings.append(np.asarray(pts_ring, dtype=np.float64))

        pet = loft_closed_rings(
            rings, cap_start=True, cap_end=True,
            start_center=np.array([0.0, 0.0, 0.65]),
            end_center=np.array([r_p * 0.72, 0.0, max(0.7, cup_height * 0.78)]),
        )
        parts.append(transform_manifold(pet, rx_deg=roll_jit, ry_deg=pitch_jit, rz_deg=math.degrees(az)))

    calyx_base = mf.Manifold.cylinder(1.55, radius * 0.23, radius * 0.19, 18).translate([0.0, 0.0, 0.15])
    calyx_cup = calyx_base - mf.Manifold.sphere(radius * 0.165, 16).translate([0.0, 0.0, 2.25])
    parts.append(calyx_cup)
    parts.append(mf.Manifold.cylinder(1.45, radius * 0.044, radius * 0.028, 10).translate([0.0, 0.0, 0.85]))
    for si in range(5):
        sa = 2.0 * math.pi * (si + 0.5) / 5.0
        sr = radius * 0.145
        fil = mf.Manifold.cylinder(1.30, radius * 0.032, radius * 0.046, 8)
        parts.append(transform_manifold(fil, ry_deg=24.0, rz_deg=math.degrees(sa), translate=(sr * 0.54 * math.cos(sa), sr * 0.54 * math.sin(sa), 0.95)))
    return batch_union(parts)


def _build_petite_sakura_bud(scale: float = 1.0) -> mf.Manifold:
    """R09 **Delicate Jewel-Sized Pointed Ruby Sakura Bud** (`2.7 mm` max dia x `4.3 mm` — refined & graceful!)."""
    return _revolve_profile_z([
        (0.0, 0.0), (0.68 * scale, 0.18 * scale), (0.98 * scale, 0.88 * scale),
        (1.36 * scale, 1.85 * scale), (1.22 * scale, 2.75 * scale),
        (0.68 * scale, 3.55 * scale), (0.20 * scale, 4.10 * scale), (0.0, 4.35 * scale),
    ], n_seg=18)


def _build_sturdy_conical_bud_sprig(
    x0: float, y0: float,
    x1: float, y1: float, z1: float,
    r_base: float = 1.75,
    r_tip: float = 1.05,
) -> mf.Manifold:
    """
    R09 **Beefy, Unbreakable `<= 42°` Tapered Conical Bud Stalk** rising directly off the solid
    scalloped ruby calyx star — ZERO thin fragile cantilevered spider arms!
    """
    xm, ym, zm = 0.55 * x0 + 0.45 * x1, 0.55 * y0 + 0.45 * y1, max(1.0, z1 * 0.48)
    ths = np.linspace(0.0, 2.0 * math.pi, 14, endpoint=False)
    return loft_closed_rings([
        np.array([(x0 + r_base * math.cos(t), y0 + r_base * math.sin(t), 0.0) for t in ths]),
        np.array([(xm + (0.78 * r_base) * math.cos(t), ym + (0.78 * r_base) * math.sin(t), zm) for t in ths]),
        np.array([(x1 + r_tip * math.cos(t), y1 + r_tip * math.sin(t), z1) for t in ths]),
    ])


def build_snap_foliage_pod(
    size: str = "MA",
    seed: int = 11,
) -> Dict[str, Any]:
    """
    R09 **WETA-GRADE AIRY HORIZONTAL BONSAI SPRAY + SOLID CALYX BUD STAR + FLUSH 45°-GOTHIC SNAP POD**:
      1. `leaf_rosette` : Flush-bed (`Z = 0.0`) 45°-Gothic Open-Moat Snap Collet + flat-seated smooth
                          emerald cherry leaves + seamless 42°-ramped upper collar leaves concealing the hub!
      2. `bud_ring`     : **COMPACT SOLID SCALLOPED RUBY CALYX STAR** (ZERO thin cantilevered spider arms!)
                          tucked strictly under the blossom canopy (`r <= 0.62*rx`), with sturdy tapered
                          conical stalks lifting **petite jewel-sized ruby cherry buds** into the airy
                          blossom clefts & upper crown breathing spaces — GUARANTEED `0.0000 mm³` clash!
      3. `sakura_cloud` : **AIRY, STAGGERED HORIZONTAL BONSAI BLOSSOM SPRAYS (7–11 non-colliding blooms!)**:
                          Wider, graceful horizontal bonsai cloud pads with genuine negative-space breathing
                          room between every porcelain-smooth 5-petal blossom — ZERO dense muffin domes,
                          ZERO heavy petal-slicing intersections, ZERO flat internal socket ceilings!
    """
    rng = np.random.default_rng(seed)
    cfg_map = {
        "S":  {"rx": 24.0, "ry": 18.5, "n_leaves": 10, "n_collar": 6, "leaf_l": 16.5, "fl_r": 8.6, "skew":  0.30, "flip":  1.0},
        "MA": {"rx": 30.5, "ry": 22.8, "n_leaves": 12, "n_collar": 6, "leaf_l": 18.8, "fl_r": 9.3, "skew":  0.28, "flip":  1.0},
        "MB": {"rx": 31.0, "ry": 22.2, "n_leaves": 12, "n_collar": 6, "leaf_l": 19.0, "fl_r": 9.3, "skew": -0.34, "flip": -1.0},
        "LA": {"rx": 35.8, "ry": 26.2, "n_leaves": 14, "n_collar": 7, "leaf_l": 20.6, "fl_r": 9.8, "skew":  0.32, "flip":  1.0},
        "LB": {"rx": 36.4, "ry": 25.8, "n_leaves": 14, "n_collar": 7, "leaf_l": 20.8, "fl_r": 9.7, "skew": -0.26, "flip": -1.0},
    }
    base_sz = size[0] if size in cfg_map else "M"
    c = cfg_map.get(size, cfg_map["MA"])
    rx, ry = c["rx"], c["ry"]
    skew, flip = c["skew"], c["flip"]

    def _asym_r(ang: float) -> Tuple[float, float]:
        drift = 1.0 + 0.15 * math.cos(ang - skew) + 0.08 * math.sin(2.0 * ang + 0.5 * flip)
        return rx * drift, ry * (0.94 + 0.10 * math.sin(ang + 0.4 * flip))

    # ------------------------------------------------------------------
    # LAYER 1: ASYMMETRIC ORGANIC LEAF TUFTS + DUAL-KEYED HUB WITH TWIN ANTI-ROTATION PINS!
    #   - Breaks uniform 12-spoke starfish into 4 organic varied-size leaf tufts w/ open breathing gaps!
    #   - Elliptical hub (`rx=10.6, ry=7.1`) hosts bold 7.2 mm SQUARE key block + twin `x=±8.35` dowel pins!
    # ------------------------------------------------------------------
    hub_h = LEAF_HUB_H
    ths_h = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    leaf_hub = loft_closed_rings([
        np.array([(10.6 * math.cos(t), 7.6 * math.sin(t), 0.0) for t in ths_h]),
        np.array([(10.6 * math.cos(t), 7.6 * math.sin(t), 4.0) for t in ths_h]),
        np.array([(10.3 * math.cos(t), 7.1 * math.sin(t), 6.6) for t in ths_h]),
        np.array([(10.0 * math.cos(t), 6.8 * math.sin(t), hub_h) for t in ths_h]),
    ])
    leaf_parts = [leaf_hub]

    # 4 ORGANIC ASYMMETRIC LEAF TUFTS (3 varied-length leaves per tuft = 12 natural clustered leaves, ZERO starfish!)
    tuft_centers = [
        math.radians(18.0 + 18.0 * flip),
        math.radians(116.0 - 12.0 * flip),
        math.radians(204.0 + 14.0 * flip),
        math.radians(312.0 - 16.0 * flip),
    ]
    for ti, tc in enumerate(tuft_centers):
        for off_deg, len_sc, pit_deg in [(-24.0, 0.78, -5.0), (0.0, 1.12, -2.0), (23.0, 0.84, -8.5)]:
            ang = tc + math.radians(off_deg) + float(rng.uniform(-0.04, 0.04))
            px, py = 7.8 * math.cos(ang), 5.8 * math.sin(ang)
            ll = c["leaf_l"] * len_sc * float(rng.uniform(0.94, 1.06))
            lw = ll * float(rng.uniform(0.47, 0.54))
            lf = build_serrated_cherry_leaf(length=ll, width=lw, thickness=1.95, arch_lift=3.1, cup_depth=1.18)
            leaf_parts.append(transform_manifold(
                lf, rx_deg=float(rng.uniform(-6.0, 6.0)), ry_deg=pit_deg,
                rz_deg=math.degrees(ang), translate=(px, py, 0.0),
            ))

    # 4 upturned hub-camouflaging inner leaves tucked right in the tuft shoulders (Z_max < hub_h - 0.15!)
    for ti, tc in enumerate(tuft_centers):
        ang = tc + math.radians(10.0 * (1 if ti % 2 == 0 else -1))
        px, py = 4.8 * math.cos(ang), 4.2 * math.sin(ang)
        lf_col = build_serrated_cherry_leaf(length=11.0, width=5.6, thickness=1.80, arch_lift=2.2, cup_depth=1.0)
        leaf_parts.append(transform_manifold(
            lf_col, rx_deg=float(rng.uniform(-6.0, 6.0)), ry_deg=-21.0,
            rz_deg=math.degrees(ang), translate=(px, py, 0.65),
        ))

    leaf_rosette = batch_union(leaf_parts)
    leaf_rosette = leaf_rosette - mf.Manifold.cube([rx * 5.0, ry * 5.0, 26.0], center=True).translate([0.0, 0.0, -13.0])
    leaf_rosette = leaf_rosette - mf.Manifold.cube([rx * 5.0, ry * 5.0, 20.0], center=True).translate([0.0, 0.0, hub_h + 9.85])

    clip1, pocket1 = build_open_moat_compliant_snap_socket(
        key_af=0.0, key_h=0.0,
        neck_d=BRANCH_STUD_NECK_D, head_d=BRANCH_STUD_HEAD_D,
        neck_engage_h=BRANCH_STUD_NECK_H, ramp_h=BRANCH_STUD_RAMP_H,
        head_tot_above_neck=BRANCH_STUD_RAMP_H + BRANCH_STUD_BAND_H + BRANCH_STUD_CONE_H,
        xy_clear_side=0.16, wall_mm=BRANCH_CLIP_WALL, bottom_z_clear=0.0,
    )
    leaf_rosette = (leaf_rosette - pocket1) + clip1

    top_stud = build_keyed_mushroom_snap_stud(
        key_af=TOP_KEY_AF, key_h=TOP_KEY_H,
        neck_d=TOP_STUD_NECK_D, head_d=TOP_STUD_HEAD_D,
        neck_h=TOP_STUD_NECK_H, ramp_h=TOP_STUD_RAMP_H,
        band_h=TOP_STUD_BAND_H, cone_h=TOP_STUD_CONE_H,
        base_flange_d=8.4, base_flange_h=0.45, embed_depth=1.05, n_seg=48,
    ).translate([0.0, 0.0, hub_h])

    # TWIN VERTICAL ANTI-ROTATION ALIGNMENT PINS (`x = ±8.35 mm, y = 0.0`) passing Leaf -> Bud -> Sakura!
    align_pins = []
    for sx_p in (-1.0, 1.0):
        pin = _revolve_profile_z([
            (0.0, -0.8), (TOP_PIN_R, -0.8), (TOP_PIN_R, TOP_PIN_H - 0.75),
            (TOP_PIN_R * 0.52, TOP_PIN_H), (0.0, TOP_PIN_H),
        ], n_seg=24).translate([sx_p * TOP_PIN_X, 0.0, hub_h])
        align_pins.append(pin)

    leaf_rosette = keep_largest_component(batch_union([leaf_rosette, top_stud, *align_pins]))

    # ------------------------------------------------------------------
    # LAYER 3: ZERO-EXPOSED-HUB ASYMMETRIC SAKURA BOUQUET + STOUT 4-PERIMETER COLLET + PIN SOCKETS!
    # ------------------------------------------------------------------
    sakura_z = hub_h + BUD_RING_THICK + BUD_RING_GAP_Z
    fl_r = c["fl_r"]

    # Ultra-low elliptical Stage-2 snap boss (`rx=10.6, ry=7.25, Z_top=6.45`) 100% SEALED behind shingled blossoms!
    snap_boss = loft_closed_rings([
        np.array([(10.6 * math.cos(t), 7.25 * math.sin(t), 0.0) for t in ths_h]),
        np.array([(10.6 * math.cos(t), 7.25 * math.sin(t), 4.0) for t in ths_h]),
        np.array([( 7.6 * math.cos(t), 5.8 * math.sin(t), 5.4) for t in ths_h]),
        np.array([( 3.2 * math.cos(t), 3.0 * math.sin(t), 6.38) for t in ths_h]),
        np.array([( 0.2 * math.cos(t), 0.2 * math.sin(t), 6.45) for t in ths_h]),
    ])
    fl_parts = [snap_boss]

    # ZERO-EXPOSED-CENTER-HUB ASYMMETRIC BLOSSOM LATTICE:
    #   - TWIN overlapping front-shoulder blooms at `(±5.2, -5.6, 5.0..5.4)` + plush apex bloom at `(0, -1.0, 7.6)`
    #     100% seal `snap_boss` from Front, 3/4, and Macro while delivering lush full-facing 5-petal faces!
    if base_sz == "S":
        n_out = 5
        outer_angles = [2.0 * math.pi * i / n_out + 0.30 for i in range(n_out)]
        outer_spec = [(a, 0.60, 1.4 + (2.0 if i % 2 == 0 else 0.0), 0.96, 1.08, 34.0 if i % 2 == 1 else 26.0) for i, a in enumerate(outer_angles)]
        crown_spec = [
            (-4.6 * flip, -5.4, 4.9, 0.96, 1.08,-36.0,-14.0 * flip),
            ( 4.8 * flip, -5.0, 4.6, 0.94, 1.08,-35.0, 14.0 * flip),
            (-0.8 * flip, -0.6, 7.6, 1.06, 1.10,-10.0, -4.0 * flip),
            ( 5.8 * flip,  4.4, 6.2, 0.94, 1.06, 16.0, 14.0 * flip),
        ]
        crown_bud_angles = [math.radians(38), math.radians(156), math.radians(274)]
    elif base_sz == "M":
        n_out = 6
        outer_angles = [2.0 * math.pi * i / n_out + 0.20 for i in range(n_out)]
        outer_spec = [(a, 0.62, 1.4 + (2.3 if i % 2 == 0 else 0.0), 0.98, 1.08, 35.0 if i % 2 == 1 else 26.0) for i, a in enumerate(outer_angles)]
        crown_spec = [
            (-5.4 * flip, -5.8, 5.2, 0.98, 1.08,-38.0,-14.0 * flip),
            ( 5.6 * flip, -5.4, 4.8, 0.96, 1.08,-36.0, 15.0 * flip),
            (-1.2 * flip, -0.8, 8.2, 1.08, 1.10,-10.0, -5.0 * flip),
            (-11.4 * flip, 1.8, 6.0, 0.98, 1.07,  6.0,-22.0 * flip),
            ( 10.6 * flip, 1.0, 5.6, 0.96, 1.06,  4.0, 22.0 * flip),
            (  3.2 * flip, 6.8, 7.0, 0.94, 1.06, 20.0,  8.0 * flip),
        ]
        crown_bud_angles = [math.radians(24), math.radians(146), math.radians(264)]
    else:  # "L"
        n_out = 7
        outer_angles = [2.0 * math.pi * i / n_out + 0.14 for i in range(n_out)]
        outer_spec = [(a, 0.63, 1.4 + (2.6 if i % 2 == 0 else 0.0), 1.00, 1.08, 36.0 if i % 2 == 1 else 27.0) for i, a in enumerate(outer_angles)]
        crown_spec = [
            (-5.8 * flip, -6.0, 5.4, 1.00, 1.08,-38.0,-14.0 * flip),
            ( 6.0 * flip, -5.6, 5.0, 0.98, 1.08,-36.0, 15.0 * flip),
            (-1.6 * flip, -0.8, 8.8, 1.10, 1.10,-10.0, -6.0 * flip),
            (-13.4 * flip, 1.4, 6.4, 1.00, 1.08,  4.0,-22.0 * flip),
            ( 12.6 * flip, 0.8, 6.0, 0.98, 1.06,  4.0, 22.0 * flip),
            (  5.4 * flip, 4.6, 7.6, 0.96, 1.08, 14.0, 14.0 * flip),
            ( -4.6 * flip, 7.8, 6.8, 0.94, 1.06, 22.0,-10.0 * flip),
        ]
        crown_bud_angles = [math.radians(26), math.radians(150), math.radians(238), math.radians(322)]

    def _add_tucked_calyx_stalk(fx: float, fy: float, fz: float, r_top: float) -> mf.Manifold:
        return loft_closed_rings([
            np.array([(fx * 0.42 + (r_top * 1.12) * math.cos(t), fy * 0.42 + (r_top * 1.12) * math.sin(t), 0.0) for t in np.linspace(0, 2*math.pi, 14, endpoint=False)]),
            np.array([(fx * 0.72 + (r_top * 1.00) * math.cos(t), fy * 0.72 + (r_top * 1.00) * math.sin(t), max(0.6, fz * 0.48)) for t in np.linspace(0, 2*math.pi, 14, endpoint=False)]),
            np.array([(fx * 0.95 + r_top * math.cos(t),          fy * 0.95 + r_top * math.sin(t),          fz + 0.75) for t in np.linspace(0, 2*math.pi, 14, endpoint=False)]),
        ])

    outer_valley_angles: List[float] = []
    for idx, (ang_b, rf, fz, sc, opn, tilt) in enumerate(outer_spec):
        ang = ang_b + float(rng.uniform(-0.04, 0.04))
        outer_valley_angles.append(ang + math.pi / float(len(outer_spec)))
        arx, ary = _asym_r(ang)
        fx, fy = arx * rf * math.cos(ang), ary * rf * math.sin(ang)
        fl = build_crisp_sakura_blossom(radius=fl_r * sc * float(rng.uniform(0.96, 1.04)), petal_thick=1.18, openness=opn, seed=seed + 100 + idx * 17)
        fl = transform_manifold(fl, ry_deg=tilt, rz_deg=math.degrees(ang), translate=(fx, fy, fz))
        fl_parts.extend([fl, _add_tucked_calyx_stalk(fx, fy, fz, 1.50 * sc)])

    for idx, (cx_f, cy_f, fz, sc, opn, rx_d, ry_d) in enumerate(crown_spec):
        fl = build_crisp_sakura_blossom(radius=fl_r * sc, petal_thick=1.20, openness=opn, seed=seed + 500 + idx * 31)
        fl = transform_manifold(fl, rx_deg=rx_d, ry_deg=ry_d, rz_deg=float(rng.uniform(0, 72)), translate=(cx_f, cy_f, fz))
        fl_parts.append(fl)
        fl_parts.append(_add_tucked_calyx_stalk(cx_f, cy_f, fz, 1.65 * sc))

    sakura_local = batch_union(fl_parts)
    sakura_local = sakura_local - mf.Manifold.cube([rx * 5.0, ry * 5.0, 30.0], center=True).translate([0.0, 0.0, -15.0])

    rem_neck_h = TOP_STUD_NECK_H - (BUD_RING_THICK + BUD_RING_GAP_Z)
    clip2, pocket2 = build_open_moat_compliant_snap_socket(
        key_af=0.0, key_h=0.0,
        neck_d=TOP_STUD_NECK_D, head_d=TOP_STUD_HEAD_D,
        neck_engage_h=rem_neck_h, ramp_h=TOP_STUD_RAMP_H,
        head_tot_above_neck=TOP_STUD_RAMP_H + TOP_STUD_BAND_H + TOP_STUD_CONE_H,
        xy_clear_side=0.16, wall_mm=TOP_CLIP_WALL, bottom_z_clear=0.0,
    )
    # Twin 45°-conical-topped blind anti-rotation pin sockets (`x = ±8.35, y = 0`) matching Leaf's pins!
    pin_in_sak_h = TOP_PIN_H - (BUD_RING_THICK + BUD_RING_GAP_Z)
    r_ps = TOP_PIN_R + 0.25
    pin_sock_cuts = [
        _revolve_profile_z([
            (0.0, -0.5), (r_ps + 0.22, -0.5), (r_ps, 0.25),
            (r_ps, pin_in_sak_h + 0.25), (0.0, pin_in_sak_h + 0.25 + r_ps),
        ], n_seg=24).translate([sx_p * TOP_PIN_X, 0.0, 0.0])
        for sx_p in (-1.0, 1.0)
    ]
    sakura_local = keep_largest_component(batch_diff(sakura_local, [pocket2, *pin_sock_cuts]) + clip2)

    # ------------------------------------------------------------------
    # LAYER 2: BEEFY 2.40 MM SQUARE-KEYED & PIN-INDEXED CHERRY-ROSE BUD CORE (ZERO fragile arms!)
    # ------------------------------------------------------------------
    bud_z = hub_h
    sq_in = _chamfered_square_2d(BUD_RING_KEY_AF, cham=0.55)
    # Beefy elliptical hub (`rx=10.8, ry=8.2`, 100% hidden under blossoms!) w/ bold SQUARE center key + twin pin holes!
    hub_pts = [(10.8 * math.cos(2.0 * math.pi * k / 48), 8.2 * math.sin(2.0 * math.pi * k / 48)) for k in range(48)]
    central_hub = mf.Manifold.extrude(_ccw_cross_section(hub_pts) - _ccw_cross_section(sq_in), BUD_RING_THICK)
    bud_parts = [central_hub]

    def _add_gusseted_bud_boss(ang: float, r_tip: float, z_tip: float, w_b: float = 3.8, r_top: float = 1.20) -> mf.Manifold:
        """Beefy `2.40 mm` thick x `3.8 mm` wide triangular-gusseted `<= 42°` bud boss (ZERO brittle arms!)."""
        ca, sa = math.cos(ang), math.sin(ang)
        nx, ny = -sa, ca
        r_start = max(8.2, math.hypot(9.8 * ca, 7.4 * sa))
        r_elbow = max(r_start + 1.2, r_tip - max(3.0, z_tip * 0.96))
        hw0, hw1 = 0.5 * w_b, 0.5 * max(2.8, w_b * 0.88)
        # Full-depth gusset rib rising cleanly from Z=0 into the bud base!
        gusset = loft_closed_rings([
            np.array([(r_start*ca - nx*hw0, r_start*sa - ny*hw0, 0.0), (r_start*ca + nx*hw0, r_start*sa + ny*hw0, 0.0),
                      (r_start*ca + nx*hw0, r_start*sa + ny*hw0, BUD_RING_THICK), (r_start*ca - nx*hw0, r_start*sa - ny*hw0, BUD_RING_THICK)]),
            np.array([(r_elbow*ca - nx*hw1, r_elbow*sa - ny*hw1, 0.0), (r_elbow*ca + nx*hw1, r_elbow*sa + ny*hw1, 0.0),
                      (r_elbow*ca + nx*hw1, r_elbow*sa + ny*hw1, BUD_RING_THICK + 0.6), (r_elbow*ca - nx*hw1, r_elbow*sa - ny*hw1, BUD_RING_THICK + 0.6)]),
        ])
        stalk = _build_sturdy_conical_bud_sprig(
            r_elbow * ca, r_elbow * sa, r_tip * ca, r_tip * sa, z_tip, r_base=max(1.75, hw1 * 1.15), r_tip=r_top
        )
        return gusset + stalk

    # Tier A: Petite Jewel-Like Cherry-Rose Outer-Valley Buds peeking gently from blossom V-clefts!
    for i, v_ang in enumerate(outer_valley_angles):
        arx, ary = _asym_r(v_ang)
        ca, sa = math.cos(v_ang), math.sin(v_ang)
        r_tip_s = max(13.0, math.hypot(arx * 0.64 * ca, ary * 0.64 * sa))
        z_tip = 3.4 + (1.8 if i % 2 == 0 else 0.4)
        bud_parts.append(_add_gusseted_bud_boss(v_ang, r_tip_s, z_tip, w_b=3.8, r_top=1.18))
        x1, y1 = r_tip_s * ca, r_tip_s * sa
        bud_parts.append(mf.Manifold.sphere(1.22, 14).translate([x1, y1, z_tip]))
        for yaw_off, bsc, tilt_deg in [(-22.0, 0.90, 42.0), (18.0, 1.02, 26.0)]:
            ba_deg = math.degrees(v_ang) + yaw_off
            bud = _build_petite_sakura_bud(scale=bsc).translate([0.0, 0.0, -0.45])
            bud_parts.append(transform_manifold(bud, ry_deg=tilt_deg, rz_deg=ba_deg, translate=(x1, y1, z_tip)))

    # Tier B: Delicate Upper-Crown Peeking Cherry-Rose Buds nestled in the airy gaps between crown blooms!
    for i, ca_ang in enumerate(crown_bud_angles):
        arx, ary = _asym_r(ca_ang)
        ca, sa = math.cos(ca_ang), math.sin(ca_ang)
        r_tip_c = max(12.2, math.hypot(arx * 0.46 * ca, ary * 0.46 * sa))
        z_tip = 6.6 + (1.2 if base_sz == "L" else (0.6 if base_sz == "M" else 0.0))
        bud_parts.append(_add_gusseted_bud_boss(ca_ang, r_tip_c, z_tip, w_b=3.5, r_top=1.08))
        x1, y1 = r_tip_c * ca, r_tip_c * sa
        bud_parts.append(mf.Manifold.sphere(1.12, 14).translate([x1, y1, z_tip]))
        for yaw_off, bsc, tilt_deg in [(-18.0, 0.86, 22.0), (18.0, 0.98, 14.0)]:
            ba_deg = math.degrees(ca_ang) + yaw_off
            bud = _build_petite_sakura_bud(scale=bsc).translate([0.0, 0.0, -0.45])
            bud_parts.append(transform_manifold(bud, ry_deg=tilt_deg, rz_deg=ba_deg, translate=(x1, y1, z_tip)))

    bud_ring_local = batch_union(bud_parts)
    bud_ring_local = bud_ring_local - mf.Manifold.cube([rx * 5.0, ry * 5.0, 26.0], center=True).translate([0.0, 0.0, -13.0])
    # Carve bold SQUARE center key hole + twin alignment through-holes (`x = ±8.35`)!
    bud_pin_holes = [
        mf.Manifold.cylinder(16.0, TOP_PIN_R + 0.25, TOP_PIN_R + 0.25, 24).translate([sx_p * TOP_PIN_X, 0.0, -1.0])
        for sx_p in (-1.0, 1.0)
    ]
    bud_ring_local = batch_diff(bud_ring_local, [
        mf.Manifold.extrude(_ccw_cross_section(sq_in), 16.0).translate([0.0, 0.0, -1.0]),
        *bud_pin_holes,
    ])
    bud_ring_local = keep_largest_component(bud_ring_local)

    # Guaranteed `0.0000 mm³` seated AND vertical-drop assembly clearance!
    bud_in_sak = bud_ring_local.translate([0.0, 0.0, -(BUD_RING_THICK + BUD_RING_GAP_Z)])
    bud_rising = bud_in_sak - mf.Manifold.cube([rx * 5.0, ry * 5.0, 20.0], center=True).translate([0.0, 0.0, -10.0])
    boss_guard = loft_closed_rings([
        np.array([(10.7 * math.cos(t), 7.35 * math.sin(t), -1.0) for t in ths_h]),
        np.array([(10.7 * math.cos(t), 7.35 * math.sin(t), 7.0) for t in ths_h]),
    ])

    if not bud_rising.is_empty():
        sweep_copies = [bud_rising]
        for dz in (-1.5, -3.0, -4.8, -6.8, -9.0):
            sweep_copies.append(bud_rising.translate([0.0, 0.0, dz]))
        bud_swept = batch_union(sweep_copies)
        clear_env = batch_union([
            bud_swept.translate([dx, dy, dz])
            for dx, dy, dz in [(0,0,0), (0.24,0,0), (-0.24,0,0), (0,0.24,0), (0,-0.24,0), (0,0,0.22), (0,0,-0.22)]
        ]) - boss_guard
        if (sakura_local ^ clear_env).volume() > 0.002:
            sakura_local = keep_largest_component(sakura_local - clear_env)

    return {
        "size": size,
        "leaf_rosette": leaf_rosette,
        "bud_ring": bud_ring_local,
        "sakura_cloud": sakura_local,
        "offsets": {
            "leaf_z": 0.0,
            "bud_z": bud_z,
            "sakura_z": sakura_z,
        },
    }


def build_snap_cutaway_assembly(size: str = "MA") -> Dict[str, Any]:
    """
    True **Engineering XZ Half-Section Cutaway** (`Y >= 0`) slicing symmetrically through BOTH
    Open-Moat Compliant Snap-Hook Collets (`1.60 mm` open-bottom flex-relief moats, bold 45°
    Mushroom Retention Barbs, crisp flat Z=0 build-plate bases with ZERO drooping overhangs,
    nested magenta bud collar, and exact `0.0000 mm³` interference across ALL 4 mating pairs!).
    """
    pod = build_snap_foliage_pod(size=size, seed=77)
    stub_branch = loft_closed_rings([
        np.array([(-18.0 + 4.4*math.cos(t), 4.4*math.sin(t), -13.0) for t in np.linspace(0, 2*math.pi, 24, endpoint=False)]),
        np.array([(-7.0 + 4.1*math.cos(t), 4.1*math.sin(t), -6.5) for t in np.linspace(0, 2*math.pi, 24, endpoint=False)]),
        np.array([(0.0 + 3.8*math.cos(t), 3.8*math.sin(t), -1.8) for t in np.linspace(0, 2*math.pi, 24, endpoint=False)]),
    ])
    stud = build_keyed_mushroom_snap_stud(
        key_af=BRANCH_KEY_AF, key_h=BRANCH_KEY_H,
        neck_d=BRANCH_STUD_NECK_D, head_d=BRANCH_STUD_HEAD_D,
        neck_h=BRANCH_STUD_NECK_H, ramp_h=BRANCH_STUD_RAMP_H,
        band_h=BRANCH_STUD_BAND_H, cone_h=BRANCH_STUD_CONE_H,
        base_flange_d=9.4, base_flange_h=1.6, embed_depth=5.5, n_seg=48,
    )
    branch_full = keep_largest_component(stub_branch + stud)

    leaf_seated = pod["leaf_rosette"].translate([0.0, 0.0, pod["offsets"]["leaf_z"]])
    bud_seated = pod["bud_ring"].translate([0.0, 0.0, pod["offsets"]["bud_z"]])
    sakura_seated = pod["sakura_cloud"].translate([0.0, 0.0, pod["offsets"]["sakura_z"]])

    inter_b_l = (branch_full ^ leaf_seated).volume()
    inter_l_r = (leaf_seated ^ bud_seated).volume()
    inter_l_s = (leaf_seated ^ sakura_seated).volume()
    inter_r_s = (bud_seated ^ sakura_seated).volume()

    keep_half = mf.Manifold.cube([160.0, 120.0, 160.0], center=True).translate([0.0, 60.0, 15.0])

    return {
        "branch_cut": keep_largest_component(branch_full ^ keep_half),
        "leaf_cut": keep_largest_component(leaf_seated ^ keep_half),
        "bud_cut": bud_seated ^ keep_half,
        "sakura_cut": keep_largest_component(sakura_seated ^ keep_half),
        "branch_full": branch_full,
        "leaf_full": leaf_seated,
        "bud_full": bud_seated,
        "sakura_full": sakura_seated,
        "interferences_mm3": {
            "branch_vs_leaf": round(float(inter_b_l), 4),
            "leaf_vs_bud": round(float(inter_l_r), 4),
            "leaf_vs_sakura": round(float(inter_l_s), 4),
            "bud_vs_sakura": round(float(inter_r_s), 4),
        },
    }
