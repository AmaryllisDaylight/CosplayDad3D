#!/usr/bin/env python3
"""
MW_100-C002 — Varesa (Genshin Impact — Natlan) Complete Accessories Pack
========================================================================
Builds ALL deduplicated solid-print & MW_99-style body-contoured wearable
accessories for Varesa (ZERO Visions, ZERO clear parts, ZERO weapons, ZERO Tripo 3D!).

Includes 3 MW_99-Style Anatomically Body-Contoured Hero Pieces:
  - V01a / V01b: Hip-Contoured Luchadora Mask Belt Buckle (R_hip = 118 mm Parallel-Frame
                 warp + twin 26 mm belt-strap bridges + 3 hidden ribbon-hanger loops + Clean shell!)
  - V02a / V02b: Face-Contoured Fiery Passion Lucha Eye Mask (R_face = 79.5 mm fitted to
                 Adult_Cosplay_Head_Mannequin_mm.stl IPD=64 mm, 44x22 mm eye openings,
                 nasal-bridge scoop, hidden left/right elastic strap bridges + Clean shell!)
  - V03:         Neck-Contoured Sawtooth Choker Collar (R_neck = 60.5 mm ergonomic C-arc
                 with crisp faceted sawtooth teeth + twin rear ribbon tie-eyelets!)

Plus Complete Deduplicated Parametric Accessory Hardware (V04 - V12):
  - V04a / V04b / V04c: Teal Cross Hairpins (Large Bangs 1x + Small Braid 2x) with
                        MW_66/MW_99 10.40 x 2.55 mm rear hair-clip tunnels + Click-In Hair Forks!
  - V05a / V05b: 2-Part Braid-End 4-Point Gold Star Flange (2x) + Donut Sphere Bead (2x)
  - V06:         Gold Cow Bell Ear/Horn Charm (1x, left side)
  - V07:         Hanging Belt Ribbon Tip Finials (3x, open 20 mm ribbon slots!)
  - V08a / V08b: Rear Belt Interlocking X-Connector Link (1x) + Belt Keeper Sleeve (2x)
  - V09:         Belt Beveled V-Chevron Plates (3x, flush Z=0 stitch tunnels!)
  - V10a / V10b: Open-Heart Belt Buckle Frame (1x) + Multi-Use Heart Studs (8x, magnet + stitch)
  - V11:         Chamfered Teal Knuckle Finger Rings (5x, open-back comfort sizing gap!)
  - V12:         Leg-Warmer Drawstring Gold Cord Aglets (4x)

Explicitly Flagged Complex Organic Items (saved with zoomed visual crops for manual sculpt):
  - FLAGGED #1: Organic S-Curved Bull/Cow Horns (2x L/R mirrored)
  - FLAGGED #2: Cartoon Cow-Face Chest Bow Medallion (1x)

Output folder:
  G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_100_Genshin_Accessories\
    C002_Varesa_Accessories\05_Final_STL_Under500k\
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_flins_accessories_pilot import _ccw_symmetric_poly
from build_mw100_c001_flins import _offset_closed_poly_inward
from genshin_hardware_primitives import (
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    build_sculpted_ribbon_mm,
    clip_flat_back,
    export_verified_stl,
    make_beveled_frame_ring,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    mirror_x_union,
    smoothstep,
    union_all,
)
from path_config import find_drive_root


# ---------------------------------------------------------------------------
# Body-Contour Parallel-Frame Warps (`MW_99` / `MW_63` Exact Orthonormal Math!)
# ---------------------------------------------------------------------------
def warp_cylinder_x(m: mf.Manifold, radius_mm: float, max_edge_mm: float = 2.5) -> mf.Manifold:
    """
    Exact orthonormal cylindrical Parallel-Frame wrap around a vertical body axis
    (Hip R=118 mm, Face R=79.5 mm, Neck R=60.5 mm):
      - Automatically refines long edges to <= `max_edge_mm` BEFORE warping so curved
        backs, bars, and arches bend into silky-smooth cylinders with ZERO flat chords!
      - Input flat piece lies in XY with Z >= 0 pointing OUTWARD away from body.
      - X = horizontal arc-length along body circumference (X=0 is front apex).
      - Output maps (x, y, z) -> ((R + z) * sin(theta), y, (R + z) * cos(theta) - R)
        so apex (0, 0, 0) stays at (0, 0, 0) and outer show-face points strictly +Z (Face-UP!).
    """
    R = float(radius_mm)
    m_sub = m.refine_to_length(float(max_edge_mm))

    def _fn(v):
        x, y, z = float(v[0]), float(v[1]), float(v[2])
        theta = x / R
        st, ct = math.sin(theta), math.cos(theta)
        r = R + z
        return (r * st, y, r * ct - R)

    return m_sub.warp(_fn)


def make_diamond_tunnel_box(
    tun_w: float,
    tun_h: float,
    length: float,
    wall: float = 2.4,
    base_embed: float = 2.0,
    axis: str = "x",
) -> mf.Manifold:
    """
    Pre-slotted hidden underside Footman / Strap / Hair-Clip bridge (`MW_63` / `MW_99` rule!):
      - Cuts the 45-degree diamond-roof pass-through tunnel FIRST out of the isolated bridge,
        so unioning onto a curved backplate can NEVER pierce the front show face!
      - Bridge sits in Z = [-depth .. +base_embed] (protruding behind Z=0 backplate).
    """
    roof_h = 0.42 * tun_w if tun_w <= 12.0 else 3.2
    outer_w = tun_w + 2.0 * wall
    outer_depth = tun_h + roof_h + wall
    # Profile in YZ (tunnel runs along X, or rotate 90 deg for Y!)
    # Local coords: u = across width, v = along depth (-Z behind backplate, +Z embedded in shell)
    # Build solid block from z = -outer_depth to z = +base_embed
    block = mf.Manifold.cube([length, outer_w, outer_depth + base_embed], center=False).translate(
        [-0.5 * length, -0.5 * outer_w, -outer_depth]
    )
    # 45-deg diamond-roof tunnel cutter along X (runs -length..+length so open on both ends!)
    hw = 0.5 * tun_w
    z_bot = -(outer_depth - wall)  # solid bottom floor wall thick = `wall`
    z_mid = z_bot + tun_h
    z_top = z_mid + roof_h
    prof = np.array([
        [-hw, z_bot],
        [ hw, z_bot],
        [ hw, z_mid],
        [0.0, z_top],
        [-hw, z_mid],
    ], dtype=np.float64)
    # Extrude along +Z [0 .. length+4], rotate so cross-section is in YZ and extrusion runs along X!
    cutter = (
        mf.Manifold.extrude(mf.CrossSection([prof]), length + 4.0)
        .translate([0.0, 0.0, -0.5 * (length + 4.0)])
        .rotate([90.0, 0.0, 0.0])
        .rotate([0.0, 0.0, 90.0])
    )
    bridge = block - cutter
    if axis.lower() == "y":
        bridge = bridge.rotate([0.0, 0.0, 90.0])
    return bridge


def _extrude_ccw_poly(pts_xy: np.ndarray, height: float, z0: float = 0.0) -> mf.Manifold:
    arr = np.asarray(pts_xy, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    if area2 < 0.0:
        arr = arr[::-1].copy()
    return mf.Manifold.extrude(mf.CrossSection([arr]), height).translate([0.0, 0.0, z0])


# ===========================================================================
# V01 [MW_99 CURVED HERO]: Hip-Contoured Luchadora Mask Belt Buckle (~112 x 66 mm)
# ===========================================================================
def build_v01_hip_mask_buckle() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Varesa's iconic Gold Horned Luchadora Mask Belt Buckle (`3_Uwowo_HipMask_Flat` &
    `V_HipMaskBuckle_And_RibbonTips`) wrapped onto the adult left-hip contour (R_hip = 118 mm)!
    Returns `(V01a_Rigged_HipCurved, V01b_Clean_HipCurved)`:
      - Sculpted multi-tier horned wrestler mask crest:
          * Central diamond forehead shield + soaring flame-horn crown
          * Fierce angled beveled cat-eye mask ridges framing sunken eye panels
          * Swept side cheek flares bridging onto the red waist belt
      - Hidden Rear Cosplay Rig (pre-slotted BEFORE union -> 0 front holes!):
          * Left & Right 27.0 x 4.0 mm belt-strap pass-through bridges (fits 1-inch / 25 mm belt!)
          * 3x Hidden lower ribbon-hanger loops behind bottom rim for teal/pink/white hanging ribbons!
      - Pre-oriented Face-UP (+Z) so 100% of gold sculpted front prints with ZERO support marks!
    """
    # 1. Base Horned Mask Silhouette Slab (X = -56..+56 mm arc, Y = -27..+38 mm)
    mask_outer = _ccw_symmetric_poly([
        ( 0.0,  37.5),  # soaring center flame-horn peak!
        (11.5,  26.0),
        (22.5,  33.0),  # twin curved bull/flame crown horns!
        (33.5,  21.0),
        (46.0,  24.5),  # swept side wing tips flanking belt
        (56.0,  10.0),  # outer belt-wrap wing tips
        (48.0,  -8.0),
        (32.5, -19.5),  # strong wrestler jawline
        (16.0, -21.0),
        ( 0.0, -28.0),  # crisp lower mask chin point
    ])
    mask_ridge = _ccw_symmetric_poly([
        ( 0.0,  32.5),
        (10.0,  22.8),
        (19.5,  28.8),
        (29.5,  18.5),
        (41.5,  20.5),
        (50.5,   9.0),
        (43.0,  -6.5),
        (29.0, -16.2),
        (14.0, -17.5),
        ( 0.0, -23.5),
    ])
    mask_inner = _ccw_symmetric_poly([
        ( 0.0,  26.5),
        ( 8.2,  19.0),
        (15.5,  23.5),
        (24.5,  15.5),
        (35.0,  16.0),
        (42.5,   7.5),
        (36.5,  -4.8),
        (24.5, -12.5),
        (11.5, -13.8),
        ( 0.0, -18.5),
    ])
    base = make_prism_from_rings(
        rings_xy=[mask_outer, mask_outer, mask_ridge, mask_inner],
        rings_z=[-1.0, 2.2, 6.2, 4.4],
        close_bot_pt=[0.0, 2.0, -1.0],
        close_top_pt=[0.0, 2.0, 4.6],
        name="v01_base",
    )

    # 2. Bold Central Forehead Diamond Nose-Bridge Ridge (sweeping from top flame to chin!)
    nose_L = [
        ( 0.0,  34.0),
        (-6.2,  21.0),
        (-9.5,   9.5),
        (-5.2,  -4.5),
        (-7.5, -14.5),
        ( 0.0, -25.0),
    ]
    nose_R = [(-x, y) for (x, y) in nose_L]

    def nose_prof(s, u, w):
        r = 1.0 - np.abs(2.0 * u - 1.0)
        return 4.0 + 4.4 * (r ** 0.8) * (0.8 + 0.2 * np.sin(s * math.pi))

    nose_crest = build_sculpted_ribbon_mm(nose_L, nose_R, nose_prof, n_s=72, n_u=28, z_base=0.0, name="v01_nose")

    # 3. Fierce Swept Brow Flame Ridges curving outward over both eyes
    brow_L = [
        (-0.2,  12.0),
        ( 8.5,  15.5),
        (21.5,  22.5),
        (34.5,  18.5),
        (46.0,  12.5),
    ]
    brow_R = [
        (-0.2,   4.5),
        ( 7.5,   9.0),
        (20.0,  15.0),
        (31.0,  12.0),
        (43.5,   7.5),
    ]

    def brow_prof(s, u, w):
        r = 1.0 - np.abs(2.0 * u - 1.0)
        return 4.0 + 4.2 * (r ** 0.82) * (1.0 - 0.25 * s)

    brows = mirror_x_union(build_sculpted_ribbon_mm(brow_L, brow_R, brow_prof, n_s=64, n_u=24, z_base=0.0, name="v01_brow"))

    # 4. Lower Cheek Wing Trim Ribs sweeping under each eye mask
    chk_L = [(6.5, -7.5), (18.5, -11.5), (32.5, -8.5), (42.5, 2.0)]
    chk_R = [(5.0, -13.0), (19.5, -16.8), (35.0, -13.0), (44.0, -2.0)]
    cheeks = mirror_x_union(build_sculpted_ribbon_mm(chk_L, chk_R, brow_prof, n_s=52, n_u=22, z_base=0.0, name="v01_chk"))

    # 5. Recessed Fierce Almond Wrestler Eye Sockets (sculpted depth shadow, solid back!)
    eye_r_out = np.array([
        [ 9.5,  3.5],
        [20.5,  9.2],
        [33.0,  5.0],
        [28.5, -5.5],
        [14.5, -6.5],
    ], dtype=np.float64)
    eye_r_in = _offset_closed_poly_inward(eye_r_out, 2.2)
    eye_cut_r = make_prism_from_rings(
        rings_xy=[eye_r_in, eye_r_out, eye_r_out],
        rings_z=[2.6, 6.2, 11.0],
        close_bot_pt=[21.0, 1.5, 2.6],
        close_top_pt=[21.0, 1.5, 11.0],
        name="v01_eye_cut",
    )
    eye_cuts = mirror_x_union(eye_cut_r)

    flat_clean = clip_flat_back((base + nose_crest + brows + cheeks) - eye_cuts, z_min=0.0)

    # 6. Pre-Slotted Hidden Rear Belt-Strap Bridges + 3 Lower Ribbon-Hanger Loops (in flat frame BEFORE warp!)
    #    Two vertical 27.0 x 4.0 mm belt bridges at X = ±34.0 mm, Y = +2.0 mm (red 25mm belt passes right through!)
    br_r = make_diamond_tunnel_box(tun_w=27.0, tun_h=4.2, length=10.5, wall=2.4, base_embed=2.2, axis="x").translate([33.5, 2.0, 0.0])
    br_l = br_r.mirror([1.0, 0.0, 0.0])

    #    Three hidden horizontal ribbon-hanger bridges behind the lower jaw (X = -20, 0, +20 mm, Y = -12 mm)
    #    Accepts 18 mm teal/pink/white hanging ribbons cleanly with zero visible front hardware!
    rib_c = make_diamond_tunnel_box(tun_w=16.0, tun_h=3.0, length=7.0, wall=2.0, base_embed=2.0, axis="y").translate([0.0, -13.5, 0.0])
    rib_r = make_diamond_tunnel_box(tun_w=14.0, tun_h=3.0, length=7.0, wall=2.0, base_embed=2.0, axis="y").translate([20.5, -10.0, 0.0])
    rib_l = rib_r.mirror([1.0, 0.0, 0.0])

    flat_rigged = union_all([flat_clean, br_r, br_l, rib_c, rib_r, rib_l])

    # 7. Exact MW_99 Parallel-Frame Hip-Contour Warp (R_hip = 118.0 mm!)
    curved_clean = warp_cylinder_x(flat_clean, radius_mm=118.0)
    curved_rigged = warp_cylinder_x(flat_rigged, radius_mm=118.0)
    return curved_rigged, curved_clean


# ===========================================================================
# V02 [MW_99 CURVED HERO]: Face-Contoured Fiery Passion Lucha Eye Mask
# ===========================================================================
def build_v02_lucha_eye_mask() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Varesa's iconic Fiery Passion Luchadora Domino Eye Mask (`1_EZ_LuchaMask_Zoom`)
    anatomically contoured to `Adult_Cosplay_Head_Mannequin_mm.stl`!
      - Exact Adult IPD = 64.0 mm (Eye centers at X_arc = ±32.0 mm, generous 42 x 21 mm openings!)
      - Graceful anatomical nasal-bridge cutout at bottom-center (Y = -8 mm)
      - Bold sculpted winged flame-bevel eye frames + 3-prong gold forehead flame crest (+34 mm)
      - Exact Parallel-Frame Face-Wrap (`R_face = 79.5 mm`) hugging cheekbones & brow smoothly!
      - Pre-slotted hidden left/right 12 mm elastic strap bridges at temple tips (X_arc = ±64 mm)
      - Returns `(V02a_Rigged_FaceCurved, V02b_Clean_FaceCurved)` oriented Face-UP (+Z)!
    """
    # 1. Winged Domino Mask Outer Shell (X_arc = -74..+74 mm -> sweeps cheekbones cleanly!)
    dom_outer = _ccw_symmetric_poly([
        ( 0.0,  21.5),  # center brow bridge
        (24.0,  20.5),
        (52.0,  24.0),  # flared cat-eye brow wing
        (73.5,  29.5),  # sharp swept outer temple wingtip!
        (69.5,   4.0),
        (56.0, -15.5),  # sweeping cheek flare
        (30.0, -21.0),  # lower orbital rim
        (12.5, -13.5),  # anatomical nasal-bridge cutout corner
        ( 0.0,  -5.5),  # generous nose-bridge clearance arch!
    ])
    dom_ridge = _offset_closed_poly_inward(dom_outer, 3.8)
    dom_inner = _offset_closed_poly_inward(dom_outer, 6.8)
    shell = make_prism_from_rings(
        rings_xy=[dom_outer, dom_outer, dom_ridge, dom_inner],
        rings_z=[-0.8, 2.0, 5.4, 4.0],
        close_bot_pt=[0.0, 4.0, -0.8],
        close_top_pt=[0.0, 4.0, 4.1],
        name="v02_domino_shell",
    )

    # 2. Raised 3-Prong Gold Forehead Flame Crown Crest (Y = +12 .. +44 mm, matching 1_EZ_LuchaMask_Zoom!)
    cr_outer = _ccw_symmetric_poly([
        ( 0.0,  44.0),  # central tall flame spire
        ( 7.2,  29.5),
        (16.5,  36.0),  # flanking flame horns
        (24.5,  22.5),
        (18.0,  11.5),
        ( 0.0,   7.5),
    ])
    cr_ridge = _ccw_symmetric_poly([
        ( 0.0,  38.5),
        ( 5.8,  26.5),
        (13.8,  31.5),
        (20.0,  21.0),
        (14.5,  12.5),
        ( 0.0,   9.8),
    ])
    crest = make_prism_from_rings(
        rings_xy=[cr_outer, cr_outer, cr_ridge],
        rings_z=[-0.8, 2.2, 6.8],
        close_bot_pt=[0.0, 22.0, -0.8],
        close_top_pt=[0.0, 22.0, 6.9],
        name="v02_flame_crest",
    )

    # 3. Sculpted Flame-Wing Accent Ridges around both cat-eyes (giving crisp AMS / paint lines!)
    eye_pts_r = np.array([
        [13.5,   2.0],  # inner canthus (IPD center at X=32 mm!)
        [24.5,  11.2],  # upper orbital arch
        [43.0,  12.5],  # swept outer cat-eye peak
        [54.5,   5.5],  # outer corner wing
        [45.5,  -7.5],  # lower outer rim
        [26.5,  -9.0],  # lower orbital rim
    ], dtype=np.float64)
    # Raised decorative beveled eye-ring bezel framing each eye cutout!
    eye_bez_out = _offset_closed_poly_inward(eye_pts_r, -4.6)
    eye_bez_rid = _offset_closed_poly_inward(eye_pts_r, -2.2)
    eye_bez_r = make_beveled_frame_ring(
        eye_bez_out, eye_bez_rid, eye_pts_r,
        z_base=1.0, z_outer_lip=4.2, z_ridge=6.6, z_inner_lip=4.0,
        name="v02_eye_bezel_r",
    )
    eye_bezels = mirror_x_union(eye_bez_r)

    # Full-through eye opening cutters (exact 41 x 21.5 mm ergonomic almond windows at IPD=64 mm!)
    eye_cut_r = _extrude_ccw_poly(eye_pts_r, height=16.0, z0=-4.0)
    eye_cuts = mirror_x_union(eye_cut_r)

    flat_clean = clip_flat_back((shell + crest + eye_bezels) - eye_cuts, z_min=0.0)

    # 4. Pre-Slotted Hidden Rear Elastic Strap Bridges at Left & Right Temple Wings (X_arc = ±61.5 mm, Y = +9 mm)
    #    14.0 x 3.2 mm vertical tunnel accepts 1/2" (12 mm) black cosplay elastic or ribbon cleanly!
    strap_r = make_diamond_tunnel_box(tun_w=14.0, tun_h=3.2, length=8.5, wall=2.2, base_embed=2.2, axis="x").translate([61.5, 9.5, 0.0])
    strap_l = strap_r.mirror([1.0, 0.0, 0.0])
    flat_rigged = flat_clean + strap_r + strap_l

    # 5. Exact MW_99 / MW_63 Parallel-Frame Face-Wrap (`R_face = 79.5 mm`)!
    curved_clean = warp_cylinder_x(flat_clean, radius_mm=79.5)
    curved_rigged = warp_cylinder_x(flat_rigged, radius_mm=79.5)
    return curved_rigged, curved_clean


# ===========================================================================
# V03 [MW_99 CURVED HERO]: Neck-Contoured Sawtooth Choker Collar
# ===========================================================================
def build_v03_sawtooth_choker() -> mf.Manifold:
    """
    Varesa's iconic Black Sawtooth Zigzag Choker (`5_DokiSR_FullSet_Bot`),
    contoured anatomically onto an adult neck front C-arc (`R_neck = 60.5 mm`, 185 deg sweep)
    with crisp beveled triangular teeth + twin rear tie-eyelets for ribbon/clasp closure!
    Prints upright on flat top collar rim (`Z = 0`), ZERO supports!
    """
    R_neck = 60.5
    arc_half = 96.0  # 192 mm arc (~182 deg front-and-side hug around neck; open back ties cleanly!)
    n_teeth = 13     # odd count -> centered downward spike right at throat centerline X=0!

    # Build continuous sawtooth ribbon in flat XY: top collar band Y = +4..+12 mm, zigzag teeth dipping to Y = -10 mm
    tooth_pitch = (2.0 * arc_half) / n_teeth
    # Subdivide top edge cleanly too so CrossSection has dense vertices along the full 192 mm arc!
    pts = []
    # Bottom edge left -> right forming 13 crisp downward sawtooth spikes
    for i in range(n_teeth):
        x_l = -arc_half + i * tooth_pitch
        x_mid = x_l + 0.5 * tooth_pitch
        x_r = x_l + tooth_pitch
        if i == 0:
            pts.append((x_l, 2.5))
        pts.append((x_mid, -9.5))   # sharp downward sawtooth point!
        pts.append((x_r, 2.5))      # valley between teeth
    # Top edge right -> left in 32 smooth steps
    for xv in np.linspace(arc_half, -arc_half, 33):
        pts.append((float(xv), 12.0))

    outer_xy = np.asarray(pts, dtype=np.float64)
    choker_flat = _extrude_ccw_poly(outer_xy, height=3.6, z0=0.0)
    # Crisp raised horizontal upper collar trim bar along Y = +5.5..+12.0 mm
    top_bar = mf.Manifold.cube([2.0 * arc_half, 6.2, 4.6], center=False).translate([-arc_half, 5.8, 0.0])
    # Twin rear ribbon tie-eyelets at X = ±(arc_half + 3.5 mm), Y = +7.5 mm
    eye_r = make_jump_ring_eyelet(cx=arc_half + 3.5, cy=7.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.2, bevel=0.5)
    eye_l = eye_r.mirror([1.0, 0.0, 0.0])

    flat_all = clip_flat_back(choker_flat + top_bar + eye_r + eye_l, z_min=0.0)
    # Warp around R_neck = 60.5 mm (refine_to_length=2.2 mm guarantees a razor-smooth open C-arc!)
    curved = warp_cylinder_x(flat_all, radius_mm=R_neck, max_edge_mm=2.2)
    # Rotate -90 deg around X so the flat top collar rim rests dead-flat on Z=0 and sawtooth points UP for 0-support print!
    curved_upright = curved.rotate([-90.0, 0.0, 0.0])
    return curved_upright


# ===========================================================================
# V04: Teal Cross Hairpins (`MW_66` Rear Clip Tunnels!) + Click-In Hair Forks
# ===========================================================================
def build_v04_cross_hairpins() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Varesa's unmistakable chunky Teal `+` Cross Hairpins (`4_Uwowo_BraidStars_Clips` &
    `5_DokiSR_FullSet_Bot`):
      - V04a: Large Front Bangs Cross Hairpin (~48 x 48 mm, 1x)
      - V04b: Small Braid / Side Cross Hairpin (~34 x 34 mm, 2x)
      - V04c: Flat Support-Free Companion Click-In Hair Comb Forks (3x on 1 mini plate!)
    Both V04a & V04b feature a hidden rear `10.40 x 2.55 mm` (`MW_66` / `MW_99` spec!)
    pass-through tunnel accepting 40-60 mm metal alligator/duckbill clips, bobby pins, OR V04c!
    """
    def _make_cross(size_mm: float, arm_w: float, z_thick: float, tunnel_w: float, name: str) -> mf.Manifold:
        h = 0.5 * size_mm
        a = 0.5 * arm_w
        # Chunky chamfered 12-vertex Swiss cross polygon (CCW)
        outer = np.array([
            [-a,  h], [-a,  a], [-h,  a], [-h, -a],
            [-a, -a], [-a, -h], [ a, -h], [ a, -a],
            [ h, -a], [ h,  a], [ a,  a], [ a,  h],
        ], dtype=np.float64)
        top_cham = _offset_closed_poly_inward(outer, 1.8)
        cross = make_prism_from_rings(
            rings_xy=[outer, outer, top_cham],
            rings_z=[-0.5, z_thick - 1.4, z_thick],
            close_bot_pt=[0.0, 0.0, -0.5],
            close_top_pt=[0.0, 0.0, z_thick],
            name=name,
        )
        cross = clip_flat_back(cross, z_min=0.0)
        # Recessed flush Z=0 clip tunnel (leaves solid 1.4 mm bar on Z=0, tunnel 1.4..3.95 mm, top wall >= 1.8 mm!)
        # Cut dual-purpose alligator-clip / bobby-pin / click-in fork tunnel cleanly along X!
        cross = apply_recessed_stitch_tunnel(
            cross,
            cx=0.0,
            cy=0.0,
            bar_width=10.0 if size_mm > 40 else 7.5,
            bar_thick=1.35,
            tunnel_w=tunnel_w,
            tunnel_h=2.55,
            pocket_len=6.5 if size_mm > 40 else 4.5,
            axis="x",
        )
        return cross

    v04a = _make_cross(size_mm=48.0, arm_w=17.5, z_thick=6.2, tunnel_w=10.4, name="v04a_large_cross")
    v04b = _make_cross(size_mm=34.0, arm_w=12.8, z_thick=5.8, tunnel_w=7.6, name="v04b_small_cross")

    # Companion flat support-free Click-In Wig/Hair Comb Forks (1 large + 2 compact, Z = 0..2.1 mm!)
    def _hair_fork(tang_w: float, total_len: float) -> mf.Manifold:
        hw = 0.5 * tang_w
        # Smooth twin-prong hair fork with slight wavy grip prongs + micro snap detent!
        L_tang = 13.0
        pts = [
            (0.0, hw),
            (L_tang - 3.5, hw),
            (L_tang - 2.2, hw + 0.25),
            (L_tang - 1.0, hw),
            (L_tang, hw + 1.2),           # collar stop shoulder
            (L_tang + 3.0, hw + 1.2),
            (total_len - 2.0, hw * 0.85), # upper prong outer edge
            (total_len, hw * 0.52),
            (total_len - 1.5, 1.3),
            (L_tang + 4.5, 1.2),          # center prong valley
            (L_tang + 4.5, -1.2),
            (total_len - 1.5, -1.3),
            (total_len, -hw * 0.52),
            (total_len - 2.0, -hw * 0.85),
            (L_tang + 3.0, -(hw + 1.2)),
            (L_tang, -(hw + 1.2)),
            (L_tang - 1.0, -hw),
            (L_tang - 2.2, -(hw + 0.25)),
            (L_tang - 3.5, -hw),
            (0.0, -hw),
        ]
        return _extrude_ccw_poly(np.asarray(pts), height=2.05, z0=0.0)

    fk_lg = _hair_fork(tang_w=9.9, total_len=48.0)
    fk_sm1 = _hair_fork(tang_w=7.1, total_len=36.0).translate([0.0, 17.5, 0.0])
    fk_sm2 = _hair_fork(tang_w=7.1, total_len=36.0).translate([0.0, -17.5, 0.0])
    v04c = fk_lg + fk_sm1 + fk_sm2
    return v04a, v04b, v04c


# ===========================================================================
# V05: 2-Part Braid-End 4-Point Gold Star Flange (2x) + Teal Sphere Bead (2x)
# ===========================================================================
def build_v05_braid_star_and_bead() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Exact 2-part modular braid ornament (`6_DokiSR_Strip_y2800_4600` & `4_Uwowo_BraidStars_Clips`):
      - V05a: Faceted 4-Point Gold Star Collar Flange (~56 x 56 mm, Ø21 mm central braid bore, 2x)
              Print in Silk Gold PLA, dead-flat Z=0, ZERO supports!
      - V05b: Chunky Rounded Teal Braid Sphere/Donut Bead (Ø30 mm outer, Ø18 mm braid bore, 2x)
              Flat-bottom & flat-top rims so it prints 100% support-free in Teal PLA and nests cleanly!
    """
    # V05a: 4-Point Faceted Star Flange with Ø21 mm circular braid pass-through bore
    star_outer = np.array([
        [  0.0,  28.5],
        [-11.8,  11.8],
        [-28.5,   0.0],
        [-11.8, -11.8],
        [  0.0, -28.5],
        [ 11.8, -11.8],
        [ 28.5,   0.0],
        [ 11.8,  11.8],
    ], dtype=np.float64)
    star_ridge = np.array([
        [  0.0,  24.0],
        [ -9.8,   9.8],
        [-24.0,   0.0],
        [ -9.8,  -9.8],
        [  0.0, -24.0],
        [  9.8,  -9.8],
        [ 24.0,   0.0],
        [  9.8,   9.8],
    ], dtype=np.float64)
    star_solid = make_prism_from_rings(
        rings_xy=[star_outer, star_outer, star_ridge],
        rings_z=[-0.5, 2.0, 7.6],
        close_bot_pt=[0.0, 0.0, -0.5],
        close_top_pt=[0.0, 0.0, 8.2],
        name="v05a_star",
    )
    # Cut Ø21.5 mm central bore + stepped bead seating chamfer!
    bore = mf.Manifold.cylinder(14.0, 10.75, 10.75, circular_segments=48).translate([0.0, 0.0, -2.0])
    seat = mf.Manifold.cylinder(4.5, 10.75, 14.2, circular_segments=48).translate([0.0, 0.0, 4.5])
    v05a = clip_flat_back(star_solid - bore - seat, z_min=0.0)

    # V05b: Chunky Rounded Donut Sphere Braid Bead (revolved cleanly via sphere - bore - flat Z clips!)
    sph = mf.Manifold.sphere(15.2, circular_segments=48).translate([0.0, 0.0, 11.2])
    bead_bore = mf.Manifold.cylinder(30.0, 9.2, 9.2, circular_segments=48).translate([0.0, 0.0, -2.0])
    top_clip = mf.Manifold.cube([60.0, 60.0, 22.4], center=False).translate([-30.0, -30.0, 0.0])
    v05b = (sph - bead_bore) ^ top_clip
    return v05a, v05b


# ===========================================================================
# V06: Gold Cow Bell Ear/Horn Charm (1x, left side)
# ===========================================================================
def build_v06_gold_cow_bell() -> mf.Manifold:
    """
    Hollow flared Gold Cow Bell (`4_Uwowo_BraidStars_Clips` & `6_DokiSR_Strip_y2800_4600`, 1x left ear):
      - Clean lathed bell shell (Ø32 mm flared mouth tapering to Ø16 mm crown, 28 mm tall)
      - Stepped decorative rim lip + shoulder rib + top reinforced hanging bail loop
      - Oriented rim-DOWN on Z=0 for crisp, support-free hollow print!
    """
    # Revolve bell outer wall profile around Z axis (mouth at Z=0, crown at Z=28 mm)
    # Using CrossSection + revolve (guaranteed 2-manifold!)
    prof_bell = np.array([
        [15.8,  0.0],   # flared lip outer edge
        [16.2,  2.2],   # stepped decorative mouth rim
        [14.6,  3.2],
        [12.2, 12.0],
        [ 9.6, 22.5],   # upper bell waist
        [10.2, 24.5],   # crown collar ring
        [ 7.5, 27.2],
        [ 0.0, 27.6],   # solid crown center top
        [ 0.0, 24.4],   # inside ceiling
        [ 6.4, 24.0],
        [ 9.4, 12.0],
        [12.8,  2.5],
        [13.4,  0.0],   # inner mouth edge (2.4 mm strong wall!)
    ], dtype=np.float64)
    # Check CCW in RZ plane for revolve
    x, y = prof_bell[:, 0], prof_bell[:, 1]
    if float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) < 0.0:
        prof_bell = prof_bell[::-1].copy()
    bell_shell = mf.Manifold.revolve(mf.CrossSection([prof_bell]), circular_segments=56)

    # Top hanging bail loop (torus-like ring standing upright in XZ at Z = 27..35 mm!)
    ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    r_out, r_in = 4.8, 2.4
    bail_o = np.column_stack([r_out * np.cos(ang), r_out * np.sin(ang)])
    bail_r = np.column_stack([0.5 * (r_out + r_in) * np.cos(ang), 0.5 * (r_out + r_in) * np.sin(ang)])
    bail_i = np.column_stack([r_in * np.cos(ang), r_in * np.sin(ang)])
    bail = (
        make_beveled_frame_ring(bail_o, bail_r, bail_i, z_base=-1.8, z_outer_lip=0.8, z_ridge=1.8, z_inner_lip=0.8, name="v06_bail")
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, 0.0, 30.8])
    )
    return clip_flat_back(bell_shell + bail, z_min=0.0)


# ===========================================================================
# V07: Hanging Belt Ribbon Metal Tip Finials (3x — teal, pink, white ribbons!)
# ===========================================================================
def build_v07_ribbon_tip_finial() -> mf.Manifold:
    """
    Gold notched spear/chevron ribbon-end cap (`V_HipMaskBuckle_And_RibbonTips`, 3x identical):
      - Open top 20 x 3.5 mm ribbon pass-through bar
      - Bold angled gold V-chevron body with signature center diamond notch cutout
      - Dead-flat Z=0 print, ZERO supports!
    """
    outer = _ccw_symmetric_poly([
        ( 0.0,  16.5),
        (13.2,  16.5),
        (13.2,  -4.0),
        ( 0.0, -20.5),
    ])
    ridge = _offset_closed_poly_inward(outer, 2.8)
    inner = _offset_closed_poly_inward(outer, 5.2)
    slab = make_prism_from_rings(
        rings_xy=[outer, outer, ridge, inner],
        rings_z=[-0.5, 1.8, 4.8, 3.0],
        close_bot_pt=[0.0, 0.0, -0.5],
        close_top_pt=[0.0, 0.0, 3.1],
        name="v07_slab",
    )
    # Cut open 20 x 3.6 mm top ribbon slot + central geometric diamond cutout notch!
    rib_slot = mf.Manifold.cube([20.0, 3.8, 12.0], center=True).translate([0.0, 11.4, 3.0])
    dia_cut = _extrude_ccw_poly(np.array([[0.0, 2.0], [-4.8, -4.5], [0.0, -11.0], [4.8, -4.5]]), height=12.0, z0=-2.0)
    return clip_flat_back(slab - rib_slot - dia_cut, z_min=0.0)


# ===========================================================================
# V08: Rear Belt Interlocking X-Connector Link (1x) + Belt Keeper Loop (2x)
# ===========================================================================
def build_v08_rear_belt_x_link() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Matches `V_BackBelt_XLink_Heart_Chevrons`:
      - V08a: Gold interlocking double-diamond X-connector bridging back of red belt (~68 x 30 mm, 1x)
              with twin vertical open belt-strap bars on left & right ends!
      - V08b: Sleek rectangular gold belt keeper sleeve (~14 x 34 mm, 2x) with 27 x 4.5 mm strap slot!
    """
    # V08a: Two joined open beveled diamond rings side-by-side forming the crisp golden X-infinity link!
    def _dia_ring(cx: float) -> mf.Manifold:
        o = np.array([[cx, 15.0], [cx - 19.5, 0.0], [cx, -15.0], [cx + 19.5, 0.0]], dtype=np.float64)
        r = _offset_closed_poly_inward(o, 2.3)
        i = _offset_closed_poly_inward(o, 4.6)
        return make_beveled_frame_ring(o, r, i, z_base=-0.5, z_outer_lip=2.0, z_ridge=5.0, z_inner_lip=2.0, name="v08a_ring")

    d_left = _dia_ring(-15.5)
    d_right = _dia_ring(+15.5)
    # Add twin outer vertical strap-bar anchor tabs at X = ±34 mm for looping the red leather belt cleanly!
    bar_r = make_beveled_frame_ring(
        np.array([[29.0, 14.5], [29.0, -14.5], [38.5, -14.5], [38.5, 14.5]]),
        np.array([[31.0, 12.6], [31.0, -12.6], [36.5, -12.6], [36.5, 12.6]]),
        np.array([[32.8, 10.6], [32.8, -10.6], [34.8, -10.6], [34.8, 10.6]]),
        z_base=-0.5, z_outer_lip=2.0, z_ridge=4.8, z_inner_lip=2.0, name="v08a_bar_r",
    )
    v08a = clip_flat_back(d_left + d_right + bar_r + bar_r.mirror([1.0, 0.0, 0.0]), z_min=0.0)

    # V08b: Gold Rectangular Belt Keeper Sleeve (stands on Z=0 flat end -> 27.5 x 6.5 mm inner belt pass-through!)
    k_out = np.array([[-16.5, 5.8], [-16.5, -5.8], [16.5, -5.8], [16.5, 5.8]], dtype=np.float64)
    k_in  = np.array([[-13.8, 3.2], [-13.8, -3.2], [13.8, -3.2], [13.8, 3.2]], dtype=np.float64)
    v08b = _extrude_ccw_poly(k_out, height=11.0, z0=0.0) - _extrude_ccw_poly(k_in, height=14.0, z0=-1.5)
    return v08a, v08b


# ===========================================================================
# V09: Belt Beveled Gold V-Chevron Studs (3x)
# ===========================================================================
def build_v09_belt_v_chevron() -> mf.Manifold:
    """
    Crisp beveled gold V-chevron belt plates (`V_EZ_Belt_Chevrons_Closeup`, 3x repeat)
    with hidden flush Z=0 recessed sew-in stitch-bar tunnel!
    """
    outer = _ccw_symmetric_poly([
        ( 0.0,  -3.5),  # inner V-notch
        ( 9.5,  14.5),  # top arm inner corner
        (16.0,  11.0),  # top arm outer wingtip
        ( 0.0, -16.0),  # sharp lower V point
    ])
    ridge = _offset_closed_poly_inward(outer, 2.2)
    chev = make_prism_from_rings(
        rings_xy=[outer, outer, ridge],
        rings_z=[-0.5, 1.8, 4.6],
        close_bot_pt=[0.0, -4.0, -0.5],
        close_top_pt=[0.0, -4.0, 4.7],
        name="v09_chev",
    )
    body = clip_flat_back(chev, z_min=0.0)
    body = apply_recessed_stitch_tunnel(
        body, cx=0.0, cy=-9.2, bar_width=2.8, bar_thick=1.20, tunnel_w=2.2, tunnel_h=1.40, pocket_len=2.0, axis="x"
    )
    return body


# ===========================================================================
# V10: Open-Heart Belt Buckle Frame (1x) + Multi-Use Heart Studs (8x)
# ===========================================================================
def _heart_poly(scale_x: float, scale_y: float, n_pts: int = 44) -> np.ndarray:
    """Crisp stylized pop-wrestler heart polygon (CCW, slightly geometric apex)."""
    t = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    x = 16.0 * (np.sin(t) ** 3)
    y = 13.0 * np.cos(t) - 5.0 * np.cos(2 * t) - 2.0 * np.cos(3 * t) - np.cos(4 * t)
    # Normalize roughly to [-1..1]
    x = x / 16.0 * scale_x
    y = (y + 2.0) / 15.0 * scale_y
    pts = np.column_stack([x, y])
    area2 = float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
    if area2 < 0.0:
        pts = pts[::-1].copy()
    return pts


def build_v10_heart_hardware() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Matches `V_BackBelt_XLink_Heart_Chevrons` & `V_EZ_Belt_Chevrons_Closeup`:
      - V10a: Chunky Open-Heart Belt Frame Buckle (~44 x 42 mm, 1x on back-right belt)
              with rear hidden belt-strap pass-through bridge!
      - V10b: Multi-Use Faceted Heart Stud (~22 x 21 mm, 8x across belt + leg warmers)
              with Ø6x2 mm magnet pocket + flush Z=0 recessed stitch-bar tunnel!
    """
    # V10a: Chunky open faceted heart frame (bold teal/gold frame on rear belt!)
    h_out = _heart_poly(22.0, 21.0, n_pts=48)
    h_rid = _heart_poly(17.5, 16.5, n_pts=48)
    h_in  = _heart_poly(13.0, 12.0, n_pts=48)
    v10a = clip_flat_back(
        make_beveled_frame_ring(h_out, h_rid, h_in, z_base=-0.5, z_outer_lip=2.2, z_ridge=5.8, z_inner_lip=2.2, name="v10a_heart"),
        z_min=0.0,
    )

    # V10b: Solid Pop-Beveled Heart Stud (belt & leg warmers — print 8x in teal/pink/yellow PLA!)
    s_out = _heart_poly(11.5, 11.0, n_pts=44)
    s_rid = _heart_poly(9.0, 8.6, n_pts=44)
    s_top = _heart_poly(6.8, 6.4, n_pts=44)
    stud = make_prism_from_rings(
        rings_xy=[s_out, s_out, s_rid, s_top],
        rings_z=[-0.5, 2.0, 4.8, 5.2],
        close_bot_pt=[0.0, 0.0, -0.5],
        close_top_pt=[0.0, 0.0, 5.4],
        name="v10b_heart_stud",
    )
    v10b = clip_flat_back(stud, z_min=0.0)
    v10b = apply_magnet_pocket(v10b, cx=0.0, cy=1.5, dia=6.2, depth=2.05)
    v10b = apply_recessed_stitch_tunnel(
        v10b, cx=0.0, cy=-5.5, bar_width=2.6, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.35, pocket_len=1.8, axis="x"
    )
    return v10a, v10b


# ===========================================================================
# V11: Chamfered Teal Knuckle Finger Rings (5x, adjustable open-back gap!)
# ===========================================================================
def build_v11_knuckle_ring() -> mf.Manifold:
    """
    Varesa's chunky teal finger/knuckle bands (`V_Uwowo_SmallHardware_Inset`, 5x repeat):
      - Adult ergonomic Ø18.5 mm inner diameter (US size ~8.5) with a 3.8 mm rear open
        comfort/sizing gap so it flexes gently onto multiple fingers!
      - Smooth chamfered top & bottom edges, 11.5 mm band height, prints upright 0 supports!
    """
    r_in = 9.25
    r_out = 11.45
    h = 11.5
    c = 0.85
    prof = np.array([
        [r_in + c,  0.0],
        [r_out - c, 0.0],
        [r_out,     c],
        [r_out,     h - c],
        [r_out - c, h],
        [r_in + c,  h],
        [r_in,      h - c],
        [r_in,      c],
    ], dtype=np.float64)
    ring = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=56)
    # Cut a clean 3.8 mm rear comfort flex gap along -Y so ring adjusts smoothly to any finger!
    gap = mf.Manifold.cube([3.8, 14.0, h + 4.0], center=False).translate([-1.9, -14.0, -2.0])
    return clip_flat_back(ring - gap, z_min=0.0)


# ===========================================================================
# V12: Leg-Warmer Drawstring Gold Cord Aglets (4x — 2 per leg!)
# ===========================================================================
def build_v12_cord_aglet() -> mf.Manifold:
    """
    Tapered gold cord-tip aglets for Varesa's white pom-pom leg-warmer drawstrings (4x):
      - Ø9.6 mm base tapering to Ø7.2 mm stepped collar tip, 22 mm tall
      - Ø4.6 mm drawstring bore with recessed inner knot chamber (Ø6.4 mm at bottom)
      - Prints upright, 0 supports!
    """
    prof = np.array([
        [3.2,  0.0],   # bottom inner knot pocket radius
        [4.8,  0.0],   # outer lip base
        [5.1,  2.0],   # flared base collar
        [4.5,  3.2],
        [3.8, 18.5],   # sleek tapered barrel
        [4.2, 20.0],   # top accent bead rim
        [3.4, 22.0],
        [2.3, 22.0],   # cord entry hole (Ø4.6 mm!)
        [2.3,  8.5],
        [3.2,  6.5],   # knot retention step!
    ], dtype=np.float64)
    x, y = prof[:, 0], prof[:, 1]
    if float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) < 0.0:
        prof = prof[::-1].copy()
    return clip_flat_back(mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=40), z_min=0.0)


# ===========================================================================
# FLAGGED COMPLEX ORGANIC ITEMS VISUAL CALLOUT BOARD
# ===========================================================================
def save_flagged_organic_board(char_dir: Path, artifact_dir: Path) -> list[dict]:
    from PIL import Image, ImageDraw

    ref_dir = char_dir / "01_Reference_Photos"
    flag_dir = ref_dir / "FLAGGED_FOR_MANUAL_SCULPT"
    flag_dir.mkdir(parents=True, exist_ok=True)

    im_e1 = Image.open(ref_dir / "11_EZCosplay_Head_Mask_Horns_Hairpins.jpg").convert("RGB")
    im_u4 = Image.open(ref_dir / "04_Uwowo_Select_ChestBow_Rings_BraidStar.jpg").convert("RGB")
    im_s8 = Image.open(ref_dir / "08_DokiDoki_SR_FullSet_Strip.jpg").convert("RGB")

    # Crop 1: Organic S-Curved Bull/Cow Horns (from EZCosplay flat-lay + wider DokiDoki-SR worn view showing full horns!)
    c_horns_flat = im_e1.crop((130, 160, 325, 290))
    c_horns_worn = im_s8.crop((130, 1220, 620, 1640))
    # Crop 2: Cartoon Cow-Face Gold Chest Bow Medallion (from Uwowo Select close-up!)
    c_cow_chest = im_u4.crop((470, 0, 745, 220))

    c_horns_flat.save(flag_dir / "FLAGGED_01a_Varesa_Bull_Horns_Flat.jpg", quality=95)
    c_horns_worn.save(flag_dir / "FLAGGED_01b_Varesa_Bull_Horns_Worn.jpg", quality=95)
    c_cow_chest.save(flag_dir / "FLAGGED_02_Varesa_Chest_CowFace_Medallion.jpg", quality=95)

    # Compose clean 3-panel FLAGGED visual callout board
    W, H = 1260, 470
    board = Image.new("RGB", (W, H), (24, 18, 22))
    draw = ImageDraw.Draw(board)
    draw.rectangle([0, 0, W, 56], fill=(120, 32, 42))
    draw.text((18, 10), "MW_100-C002 VARESA - FLAGGED COMPLEX ORGANIC ITEMS (Manual Sculpt Queue / No Tripo 3D)", fill=(255, 240, 200))
    draw.text((18, 32), "Excluded from parametric CAD so quality stays museum-grade. Reference crops saved in 01_Reference_Photos/FLAGGED_FOR_MANUAL_SCULPT/", fill=(245, 210, 210))

    panels = [
        ("FLAGGED #1A: Organic Bull/Cow Horns (2x L/R)", c_horns_flat),
        ("FLAGGED #1B: Horns + Headband Fit Reference", c_horns_worn),
        ("FLAGGED #2: Cartoon Cow-Face Chest Medallion (1x)", c_cow_chest),
    ]
    pw = 420
    for i, (lbl, im) in enumerate(panels):
        x0 = i * pw
        draw.rectangle([x0 + 6, 64, x0 + pw - 6, H - 8], fill=(32, 26, 30), outline=(220, 95, 105), width=2)
        draw.text((x0 + 14, 72), lbl, fill=(255, 210, 120))
        im_c = im.copy()
        scale = min((pw - 32) / im_c.width, (H - 115) / im_c.height)
        im_u = im_c.resize((int(im_c.width * scale), int(im_c.height * scale)), Image.Resampling.LANCZOS)
        board.paste(im_u, (x0 + (pw - im_u.width) // 2, 98 + (H - 115 - im_u.height) // 2))

    board.save(flag_dir / "00_VARESA_FLAGGED_MANUAL_SCULPT_BOARD.png", quality=94)
    board.save(artifact_dir / "mw100_c002_varesa_flagged_organic.png", quality=94)

    return [
        {
            "flag_id": "FLAG-01",
            "name": "Organic S-Curved Bull/Cow Horns (Pair)",
            "print_qty": 2,
            "reason": "Large multi-axis organic tapered S-curve horn sculpt transitioning into headband mounts — best hand-sculpted in Blender Sculpt.",
            "reference_crops": [
                str(flag_dir / "FLAGGED_01a_Varesa_Bull_Horns_Flat.jpg"),
                str(flag_dir / "FLAGGED_01b_Varesa_Bull_Horns_Worn.jpg"),
            ],
        },
        {
            "flag_id": "FLAG-02",
            "name": "Cartoon Cow-Face Chest Bow Medallion",
            "print_qty": 1,
            "reason": "Organic cartoon mascot relief (rounded cheeks, floppy ears, curled mini-horns, stylized facial linework) — best sculpted individually.",
            "reference_crops": [
                str(flag_dir / "FLAGGED_02_Varesa_Chest_CowFace_Medallion.jpg"),
            ],
        },
    ]


# ===========================================================================
# MAIN BUILD -> MW_100_Genshin_Accessories / C002_Varesa_Accessories
# ===========================================================================
def main():
    t0 = time.time()
    drive_root = Path(find_drive_root())
    char_dir = drive_root / "04_MakerWorld_Models" / "MW_100_Genshin_Accessories" / "C002_Varesa_Accessories"
    stl_dir = char_dir / "05_Final_STL_Under500k"
    stl_dir.mkdir(parents=True, exist_ok=True)
    art_dir = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\829a625a-0b5e-4df9-af84-4d5f846dfe30")

    print("=" * 78)
    print("MW_100-C002: Building Complete Deduplicated Varesa Accessories Pack (18 STLs)")
    print("Includes 3 MW_99-Style Body-Contoured Curved Heroes + 0 Visions + 0 Weapons + 0 Tripo!")
    print("Output:", stl_dir)
    print("=" * 78)

    v01a, v01b = build_v01_hip_mask_buckle()
    v02a, v02b = build_v02_lucha_eye_mask()
    v03 = build_v03_sawtooth_choker()
    v04a, v04b, v04c = build_v04_cross_hairpins()
    v05a, v05b = build_v05_braid_star_and_bead()
    v06 = build_v06_gold_cow_bell()
    v07 = build_v07_ribbon_tip_finial()
    v08a, v08b = build_v08_rear_belt_x_link()
    v09 = build_v09_belt_v_chevron()
    v10a, v10b = build_v10_heart_hardware()
    v11 = build_v11_knuckle_ring()
    v12 = build_v12_cord_aglet()

    # (uid, filename, solid, expected_islands, print_qty, curved_mw99, body_zone, mount_desc)
    specs = [
        ("V01a", "MW100_C002_V01a_Hip_Lucha_Mask_Buckle_Curved_Rigged_x1_mm.stl", v01a, 1, 1, True,  "Front-Left Hip Belt",    "MW_99 Hip-Contoured (R=118mm) + twin 27mm belt bridges + 3 hidden ribbon loops (Face-UP)"),
        ("V01b", "MW100_C002_V01b_Hip_Lucha_Mask_Buckle_Curved_Clean_x1_mm.stl",  v01b, 1, 1, True,  "Front-Left Hip (Clean)", "MW_99 Hip-Contoured clean shell (zero rear bridges for custom glue/rig)"),
        ("V02a", "MW100_C002_V02a_Fiery_Passion_Eye_Mask_Curved_Rigged_x1_mm.stl",v02a, 1, 1, True,  "Face / Forehead",        "MW_99 Face-Contoured (R=79.5mm, IPD=64mm) + hidden L/R 12mm elastic bridges (Face-UP)"),
        ("V02b", "MW100_C002_V02b_Fiery_Passion_Eye_Mask_Curved_Clean_x1_mm.stl", v02b, 1, 1, True,  "Face / Forehead (Clean)","MW_99 Face-Contoured clean shell (for headband or foam mounting)"),
        ("V03",  "MW100_C002_V03_Sawtooth_Choker_Collar_Curved_x1_mm.stl",        v03,  1, 1, True,  "Neck Front C-Arc",       "MW_99 Neck-Contoured (R=60.5mm, 182 deg) + twin rear ribbon tie-eyelets (0 supports!)"),
        ("V04a", "MW100_C002_V04a_Teal_Cross_Hairpin_Large_Bangs_x1_mm.stl",      v04a, 1, 1, False, "Front Hair Bangs",       "MW_66 hidden 10.4x2.55mm clip/fork tunnel (accepts alligator clip or V04c fork)"),
        ("V04b", "MW100_C002_V04b_Teal_Cross_Hairpin_Small_Braid_x2_mm.stl",      v04b, 1, 2, False, "Side / Back Braids",     "MW_66 hidden 7.6x2.55mm clip/fork tunnel (accepts mini clip, bobby pin, or V04c)"),
        ("V04c", "MW100_C002_V04c_Hairpin_ClickIn_Forks_SetOf3_x1_mm.stl",        v04c, 3, 1, False, "Hairpin Hardware Plate", "Flat 0-support click-in hair comb forks (1 large + 2 compact, 2.05mm thick)"),
        ("V05a", "MW100_C002_V05a_Braid_End_4Pt_Gold_Star_Flange_x2_mm.stl",      v05a, 1, 2, False, "Twin Braid Tips (Gold)", "Ø21.5mm braid bore + stepped bead seat (print Silk Gold PLA, 0 supports)"),
        ("V05b", "MW100_C002_V05b_Braid_End_Teal_Sphere_Bead_x2_mm.stl",          v05b, 1, 2, False, "Twin Braid Tips (Teal)", "Ø30mm chunky donut bead w/ Ø18.4mm braid bore (nests inside V05a, 0 supports)"),
        ("V06",  "MW100_C002_V06_Gold_Cow_Bell_Ear_Charm_x1_mm.stl",              v06,  1, 1, False, "Left Ear / Horn Charm",  "Hollow flared gold cow bell + top reinforced bail ring (rim-down 0 supports)"),
        ("V07",  "MW100_C002_V07_Belt_Hanging_Ribbon_Tip_Finial_x3_mm.stl",       v07,  1, 3, False, "Hanging Hip Ribbons",    "Open 20x3.8mm top ribbon-loop bar + center diamond notch (0 supports)"),
        ("V08a", "MW100_C002_V08a_Rear_Belt_Interlocking_X_Link_x1_mm.stl",       v08a, 1, 1, False, "Rear Waist Belt Center", "Twin outer vertical belt-strap anchor bars (loops 25mm red belt cleanly)"),
        ("V08b", "MW100_C002_V08b_Belt_Keeper_Loop_Sleeve_x2_mm.stl",             v08b, 1, 2, False, "Waist Belt Keepers",     "27.6x6.4mm pass-through belt keeper sleeve (0 supports)"),
        ("V09",  "MW100_C002_V09_Belt_Beveled_V_Chevron_Stud_x3_mm.stl",          v09,  1, 3, False, "Side / Rear Belt Trim",  "Flush Z=0 recessed sew-in stitch-bar tunnel (0 supports)"),
        ("V10a", "MW100_C002_V10a_Open_Heart_Belt_Buckle_Frame_x1_mm.stl",        v10a, 1, 1, False, "Back-Right Waist Belt",  "Chunky beveled open heart buckle frame (0 supports)"),
        ("V10b", "MW100_C002_V10b_Faceted_Heart_Accent_Stud_x8_mm.stl",           v10b, 1, 8, False, "Belt & Leg Warmers (8x)","Ø6x2mm magnet pocket + flush Z=0 recessed stitch-bar tunnel"),
        ("V11",  "MW100_C002_V11_Teal_Knuckle_Finger_Ring_x5_mm.stl",             v11,  1, 5, False, "Fingers / Knuckles (5x)","Ø18.5mm ergonomic band w/ 3.8mm open rear comfort sizing gap"),
        ("V12",  "MW100_C002_V12_LegWarmer_Cord_Aglet_Gold_x4_mm.stl",            v12,  1, 4, False, "Leg-Warmer Drawstrings", "Ø4.6mm cord bore + internal Ø6.4mm knot retention pocket (0 supports)"),
    ]

    flagged = save_flagged_organic_board(char_dir, art_dir)

    manifest = {
        "project_id": "MW_100-C002",
        "character": "Varesa (Collective of Plenty — Natlan)",
        "game": "Genshin Impact",
        "scope_rules": [
            "Zero Visions excluded",
            "Zero Weapon (Vivid Notions already built in MW_98)",
            "Zero clear / resin parts (100% solid FDM)",
            "Zero Tripo 3D (complex organic items explicitly flagged for manual sculpt)",
            "Includes 3 MW_99-style anatomically body-contoured Curved Hero pieces",
            "Deduplicated unique STLs with exact Print Qty tracking",
        ],
        "curved_hero_parts_mw99_style": ["V01a", "V01b", "V02a", "V02b", "V03"],
        "flagged_complex_for_manual_sculpt": flagged,
        "total_unique_stls": len(specs),
        # Count clean shells as optional (exclude V01b & V02b from required costume print count!)
        "total_printed_pieces": sum(s[4] for s in specs if s[0] not in ("V01b", "V02b")),
        "pieces": [],
    }

    total_pla_g = 0.0
    for uid, fname, solid, exp_isl, qty, curved, zone, mount in specs:
        rep = export_verified_stl(solid, stl_dir / fname, expected_islands=exp_isl)
        rep.update({
            "id": uid,
            "print_qty": qty,
            "curved_mw99_style": curved,
            "body_zone": zone,
            "mount_rig": mount,
        })
        manifest["pieces"].append(rep)
        if uid not in ("V01b", "V02b"):
            total_pla_g += rep["est_pla_g"] * qty
        d = rep["dims_mm"]
        tag = "[CURVED]" if curved else "        "
        print(
            f"  [PASS] {uid:4s} (x{qty:<2d}) {tag} {fname:58s} | {d[0]:5.1f}x{d[1]:5.1f}x{d[2]:4.1f}mm | "
            f"{rep['est_pla_g']:5.2f}g | open={rep['open_edges']} nm={rep['nonmanifold_edges']} deg={rep['degenerate_tris']} isl={rep['islands']}"
        )

    manifest["total_full_costume_pla_g"] = round(total_pla_g, 1)
    manifest_path = char_dir / "ACCESSORY_MANIFEST.json"
    with open(manifest_path, "w", encoding="utf-8") as fp:
        json.dump(manifest, fp, indent=2)

    print("=" * 78)
    print(f"MW_100-C002 COMPLETE: {len(specs)} unique STLs ({manifest['total_printed_pieces']} printed pieces, ~{total_pla_g:.1f} g total PLA!) in {time.time() - t0:.2f}s!")
    print(f"Flagged for manual sculpt: {len(flagged)} items (board saved to 01_Reference_Photos/FLAGGED_FOR_MANUAL_SCULPT/)")
    print("Manifest saved:", manifest_path)

    # Mandatory MW_100 stage: auto-build CLI-verified native Bambu Studio multi-plate .3mf profile!
    from build_mw100_bambu_3mf import build_for_character
    build_for_character(char_dir)


if __name__ == "__main__":
    main()
