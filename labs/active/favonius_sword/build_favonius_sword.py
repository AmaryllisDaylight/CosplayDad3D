#!/usr/bin/env python3
"""
AutoLab Hybrid Parametric + Local RTX 3090 3D CAD Engine:
Favonius Sword (Genshin Impact) — 1050 mm Full Adult Cosplay Scale (1/2" Wood Dowel Core)
==========================================================================================

Lab Sprint: `labs/active/favonius_sword/build_favonius_sword.py`

Architecture:
  - Precision parametric `manifold3d` CAD sword chassis:
      * Diamond-beveled knightly blade (44 mm ricasso tapering smoothly to spear-point tip,
        18.8 mm central spine enclosing a Ø13.3 mm / 1/2" hardwood dowel core with >=2.5 mm walls!)
      * Raised + paint-grooved upper ricasso Favonius star, twin C-scrolls, sweeping wind-feather
        filigree, and mid-blade triple-diamond crest
      * Faceted square-pyramidal central gem collar with recessed paint-border moat, twin swept
        spine-side wing ears, and turned spine pin boss
      * Ergonomic Ø27–28.5 mm tapered grip with crisp double-helical diamond X-lacing relief & grooves
      * Lathe-turned multi-stepped bolster collar rings + chalice cup
      * Ergonomic sweeping 3-tip crescent wing-plume fin (bowed cleanly behind the grip in +Y with
        ~20 mm finger wrap room, anchored solidly at both the wing-cup rim AND rear of the bolster!)
  - Dual-Branch Sculpted 3D Falcon Wing Cup Shootout:
      * Branch A (`R01A`): Multi-layer parametric spline-lofted 3D falcon wing (plump shoulder +
        5 overlapping contoured primary feathers + 2 lush covert feathers + paint grooves)
      * Branch B (`R01B`): Local RTX 3090 `Hunyuan3D-2` sculpted 3D Falcon Wing Cup fused onto
        the exact same CAD chassis
  - Hero Eagle Head Pommel:
      * Local RTX 3090 `Hunyuan3D-2` bilaterally Y-symmetrized Favonius Eagle Head Pommel
        (sharp crown tufts, brow ridge, eye beads, hooked beak, scalloped neck collar) cleanly
        Boolean-welded onto the lathe-turned bolster!

Usage:
    python labs/active/favonius_sword/build_favonius_sword.py --mode hilt --round R01A
    python labs/active/favonius_sword/build_favonius_sword.py --mode hilt --round R01B
    python labs/active/favonius_sword/build_favonius_sword.py --mode full --round R01A
"""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.mesh_filters import bilateral_normal_mesh_filter
from cosplaydad.cad.parts.local_3d_sculpt import sharpen_bone_crests_mesh
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

DRIVE = find_drive_root()
LAB_DIR = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Favonius_Sword"
CONCEPT_DIR = LAB_DIR / "concepts"
ORGANIC_DIR = LAB_DIR / "organic_parts"
HILT_SESSION_DIR = LAB_DIR / "hilt_session"
FULL_SWORD_DIR = LAB_DIR / "full_sword"
FULL_SWORD_DIR.mkdir(parents=True, exist_ok=True)


# ==============================================================================
# Configuration
# ==============================================================================
@dataclass
class FavoniusConfig:
    round_id: str = "R01A"
    wing_engine: str = "parametric"   # "parametric" (Branch A) | "hy3d" (Branch B)
    version: int = 1

    # Full adult cosplay scale (mm): Z_full in [0, 1050], Hilt+Ricasso Z_hilt = Z_full - 660
    full_length_mm: float = 1050.0
    hilt_z_offset_mm: float = 660.0   # Hilt blueprint Z=0 corresponds to Z_full=660 mm (390 mm tall hilt+ricasso!)
    hilt_height_mm: float = 390.0

    # 1/2 inch wooden dowel (12.70 mm nominal + 0.60 mm wood-humidity slip clearance = 13.30 mm!)
    dowel_bore_diam_mm: float = 13.30
    dowel_z_bot_full_mm: float = 265.0   # Stops cleanly in Blade Seg 3 before distal tip taper!
    dowel_z_top_full_mm: float = 975.0   # Anchors 35 mm deep inside solid bolster neck!

    # Blade cross-section (thick enough for 13.3 mm dowel bore with >= 2.75 mm solid walls around ALL 360°!)
    ricasso_width_mm: float = 44.8
    ricasso_half_y_mm: float = 10.8      # 21.6 mm spine thickness -> >= 2.85 mm solid wall over 13.3 mm bore at ALL angles!
    edge_half_y_mm: float = 1.20         # 2.4 mm crisp con-safe forged edge
    blade_mid_width_mm: float = 36.5
    blade_dowel_end_half_y_mm: float = 10.2  # 20.4 mm at Z_full=252 -> >= 2.80 mm solid wall around ALL 360° (6.6+ loops!)

    # Grip & Bolster (Z_hilt coords: 0..390)
    grip_r_bot_mm: float = 13.0
    grip_r_top_mm: float = 14.3
    grip_z_bot_mm: float = 114.0
    grip_z_top_mm: float = 276.0

    # Sculpted 3D Falcon Wing & Ergonomic 3-Tip Crescent Fin
    wing_cup_max_y_mm: float = 24.5      # Bold 3D sculptural wing projection in ±Y
    wing_feather_proud_mm: float = 5.5   # Stepped feather overlap depth
    crescent_y_offset_mm: float = 28.0   # Bows behind grip (+Y) leaving real adult finger pocket!
    crescent_half_thick_mm: float = 4.2  # 8.4 mm core tapering to crisp 2.2 mm beveled edges

    # Eagle Head placement in Z_hilt coords
    eagle_z_base_mm: float = 330.0
    eagle_height_mm: float = 61.0
    eagle_x_shift_mm: float = 8.0        # Aligns eagle neck centered at X=0, beak reaching X=+46 mm!
    eagle_y_scale: float = 0.88          # Sleek ~48 mm cheek width mating flush onto Ø45 mm chalice!

    # Hy3D Wing placement (Branch B)
    hy3d_wing_z_base_mm: float = 95.0
    hy3d_wing_height_mm: float = 152.0
    hy3d_wing_x_shift_mm: float = 36.5
    hy3d_wing_y_scale: float = 0.44      # Compresses raw 140 mm Hy3D clamshell to sleek ~61 mm wing guard!

    # Paint-border groove depth
    groove_depth_mm: float = 0.85

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def get_config(round_id: str) -> FavoniusConfig:
    rid = round_id.upper()
    if rid == "R01A":
        return FavoniusConfig(round_id="R01A", wing_engine="parametric", version=1)
    if rid == "R01B":
        return FavoniusConfig(round_id="R01B", wing_engine="hy3d", version=1)
    if rid == "R02":
        # R02 Surgical Upgrade driven by R01 Dual-Tier Blind Judges (Flash + Pro) & CV Diff Maps:
        #   1. True C2-smooth EDT-airfoil primitives (kills stepped circular ring/boss & flat-slab look!)
        #   2. Broad, fluidly overlapping asymmetric-airfoil sculpted falcon feathers + smooth covert dome
        #   3. Exact 0.37mm-measured razor-sharp 3-tip crescent plume (eliminates all 3 blue spike diffs!)
        #   4. Curvature crest-sharpened Eagle Head Pommel + needle-sharp swept crown tufts + beak undercut
        #   5. Deeper grip diamond X-lacing, sharper bolster undercuts, larger razor-faceted gem & ricasso filigree
        return FavoniusConfig(
            round_id="R02",
            wing_engine="parametric",
            version=2,
            grip_r_bot_mm=12.0,
            grip_r_top_mm=13.7,
            wing_cup_max_y_mm=24.8,
            crescent_y_offset_mm=26.5,
            crescent_half_thick_mm=4.6,
            eagle_z_base_mm=331.0,
            eagle_height_mm=60.5,
            eagle_x_shift_mm=7.5,
            eagle_y_scale=0.88,
            groove_depth_mm=1.15,
        )
    if rid == "R03":
        # R03 Collector Masterpiece Upgrade (directly resolving R02 Flash+Pro blind feedback):
        #   1. Exact 0.37mm contour lock on Spike 3 underside, lower-left waist, lower-right wing tuck,
        #      and straight 44.8mm ricasso blade -> wipes out all remaining red/blue diff slivers!
        #   2. Lowered covert dome (20.8 mm) so all 5 primary + 2 lower covert feathers step boldly
        #      proud with deep crisp 3mm overlap shadow ledges on BOTH Front & Rear 3/4!
        #   3. Layered 3D sculpted plumage spine ribs on the sweeping crescent fin (cures flat side read!)
        #   4. Clean eagle crest sharpening (removes protruding upper blue spur!) + crisp eye/brow/beak undercut!
        return FavoniusConfig(
            round_id="R03",
            wing_engine="parametric",
            version=3,
            ricasso_width_mm=44.8,
            grip_r_bot_mm=12.6,
            grip_r_top_mm=13.9,
            wing_cup_max_y_mm=20.8,
            crescent_y_offset_mm=26.0,
            crescent_half_thick_mm=5.2,
            eagle_z_base_mm=330.5,
            eagle_height_mm=60.0,
            eagle_x_shift_mm=7.8,
            eagle_y_scale=0.88,
            groove_depth_mm=1.20,
        )
    if rid == "R04":
        # R04 Final Collector Polish (directly targeting R03 unanimous Flash+Pro top defects):
        #   1. Smooth plump un-grooved lower-left covert shoulder lobe flowing tangentially into
        #      the 5 crisp overlapping primary feathers + 2 lower-right peeling covert tips!
        #   2. Tightens the last blue triangle above Spike 2 + sharpens wider left/right guard
        #      quillon flares (closes last tiny red waist sliver -> ~95%+ Silhouette IoU!)
        #   3. Deep-cut recessed ricasso escutcheon pocket framing crisp Favonius star & C-scrolls
        #   4. Razor-tuned eagle brow/eye/beak/neck crest sharpening inside silhouette
        return FavoniusConfig(
            round_id="R04",
            wing_engine="parametric",
            version=4,
            ricasso_width_mm=44.8,
            grip_r_bot_mm=12.6,
            grip_r_top_mm=13.9,
            wing_cup_max_y_mm=23.2,
            crescent_y_offset_mm=25.5,
            crescent_half_thick_mm=5.4,
            eagle_z_base_mm=330.5,
            eagle_height_mm=60.0,
            eagle_x_shift_mm=7.8,
            eagle_y_scale=0.88,
            groove_depth_mm=1.25,
        )
    if rid == "R05":
        # R05 Mechanical & Zero-Neural-Mesh Production Master:
        #   - Reinforced >= 2.8 mm 360-deg blade bore walls around Ø13.30 mm (1/2" dowel)
        #   - Protected Ø18.6 mm dowel keep-out cylinder on all filigree grooves (zero wall breaches!)
        #   - 100% pure parametric CAD Heraldic Favonius Eagle Head Pommel (eliminates ALL Hunyuan3D-2
        #     single-view neural mush on back nape, chin rectangle, and sideways ear flaps!)
        return FavoniusConfig(
            round_id="R05",
            wing_engine="parametric",
            version=5,
            ricasso_width_mm=44.8,
            ricasso_half_y_mm=10.8,
            blade_dowel_end_half_y_mm=10.2,
            grip_r_bot_mm=12.6,
            grip_r_top_mm=13.9,
            wing_cup_max_y_mm=23.2,
            crescent_y_offset_mm=25.5,
            crescent_half_thick_mm=5.4,
            eagle_z_base_mm=330.5,
            eagle_height_mm=60.0,
            eagle_x_shift_mm=7.8,
            eagle_y_scale=0.88,
            groove_depth_mm=0.60,
        )
    if rid == "R06":
        # R06 Final Production Master (ZERO Tripo, 100% Mechanical + Visual Sign-Off!):
        #   - Reinforced >= 2.64 mm 360-deg blade bore walls around Ø13.30 mm (1/2" hardwood dowel)
        #   - Properly docked 4-faced pyramidal guard gems + crisp 3D layered falcon wing & crescent plume
        #   - Local RTX 3090 4-View Hunyuan3D-2mv (`front+left+back+right`) Museum Eagle Head Pommel
        #     (Side IoU=94.3%, Front IoU=94.6%, silky-smooth 360-deg nape/beak/brow, exact Y=0 symmetry!)
        return FavoniusConfig(
            round_id="R06",
            wing_engine="parametric",
            version=6,
            ricasso_width_mm=44.8,
            ricasso_half_y_mm=10.8,
            blade_dowel_end_half_y_mm=10.2,
            grip_r_bot_mm=12.6,
            grip_r_top_mm=13.9,
            wing_cup_max_y_mm=23.2,
            crescent_y_offset_mm=25.5,
            crescent_half_thick_mm=5.4,
            eagle_z_base_mm=330.0,
            eagle_height_mm=60.5,
            eagle_x_shift_mm=0.0,
            eagle_y_scale=1.0,
            groove_depth_mm=0.60,
        )
    if rid == "R07":
        # R07 Ergonomic Adult-Hand Basket Hilt & Clean 360-deg Overhanging Eagle Feathers:
        #   1. Eagle collar fix: deletes oversized R=24.4 outer collar plug and tucks bolster chalice
        #      lip cleanly to R=19.6 mm inside the eagle's scalloped skirt so EVERY lower feather all
        #      around 360 deg hangs proudly over the bolster ring with ZERO mesh clipping!
        #   2. True Ergonomic Adult Hand Basket: pushes the sculpted 3D falcon wing outward from a
        #      robust guard-collar wing-root arm (below the pinky, Z=84..122 mm) to >= 34 mm clear
        #      knuckle clearance (X_inner >= +48 mm) and bows the rear 3-tip crescent wing out to
        #      Y_inner >= +44 mm (>= 30 mm clear curled-finger wrap room behind Ø27.6 mm grip!),
        #      keeping the entire 150 mm diamond-laced handle 100% open & verified 0.0000 mm^3 clash
        #      against a real 3D adult gloved fist envelope!
        return FavoniusConfig(
            round_id="R07",
            wing_engine="parametric",
            version=7,
            ricasso_width_mm=44.8,
            ricasso_half_y_mm=10.8,
            blade_dowel_end_half_y_mm=10.2,
            grip_r_bot_mm=13.0,
            grip_r_top_mm=14.0,
            wing_cup_max_y_mm=22.0,
            crescent_y_offset_mm=49.5,   # Y_inner >= +44 mm -> >= 30 mm clear curled-finger gap behind grip!
            crescent_half_thick_mm=4.8,
            eagle_z_base_mm=330.0,
            eagle_height_mm=60.5,
            eagle_x_shift_mm=0.0,
            eagle_y_scale=1.0,
            groove_depth_mm=0.60,
        )
    if rid == "R08":
        # R08 UNIFIED CONTINUOUS CURVED WING BASKET & SEAMLESS FEATHER ROOTS:
        #   Fixes ALL 3 user-reported R07 visual issues cleanly in one surgical overhaul:
        #   1. ZERO "holding a stone": deletes the fat 50 mm solid ovoid wing dome + core_web + sausage
        #      root_arm, replacing them with ONE sleek ~10-12 mm curved single-walled avian wing shell
        #      wrapping ~220 deg continuously around the adult hand pocket!
        #   2. ZERO gap / "two different things": the long primary flight feathers (P1, P2, P3 + P0)
        #      originate seamlessly inside the EXACT same front-right/right wing shoulder and wrap
        #      unbroken all the way around the right knuckle & behind the handle to the far left (-X)
        #      side of the basket!
        #   3. ZERO chopped-off flat feather starts: every covert, secondary & long primary feather
        #      starts buried cleanly INSIDE the smooth curved covert shoulder mantle with C2 quintic
        #      radial emergence & tapered root quill, gliding tangentially out like real bird plumage!
        #   4. Preserves 0.0000 mm^3 adult gloved fist clash (R_in >= R_fist + 3.5 mm everywhere in
        #      Z_hilt=126..270 mm!), clean 360-deg overhanging eagle collar feathers, 0.20 mm / 5-loop
        #      Bambu profile, and >= 2.64 mm bore walls around the 1/2" hardwood dowel!
        return FavoniusConfig(
            round_id="R08",
            wing_engine="parametric",
            version=8,
            ricasso_width_mm=44.8,
            ricasso_half_y_mm=10.8,
            blade_dowel_end_half_y_mm=10.2,
            grip_r_bot_mm=13.0,
            grip_r_top_mm=14.0,
            wing_cup_max_y_mm=18.0,
            crescent_y_offset_mm=51.5,
            crescent_half_thick_mm=5.4,
            eagle_z_base_mm=330.0,
            eagle_height_mm=60.5,
            eagle_x_shift_mm=0.0,
            eagle_y_scale=1.0,
            groove_depth_mm=0.60,
        )
    if rid == "R09":
        # R09 REFERENCE-LOCKED SYMMETRICAL FLUTED CROSSGUARD & TWIN RICASSO STUDS:
        #   Matches the exact zoomed Favonius Sword crossguard reference on BOTH Front (0°) & Reverse (180°):
        #   1. Symmetrical inverted-V upper chevron wing-arms (±50.5 mm) with twin parallel sculpted flutes
        #      & graceful upturned tips hugging the top bevels of the central diamond (zero crooked rings!)
        #   2. Symmetrical lower double-fluted curved feather-tabs (±40.5 mm) hugging the lower diamond bevels
        #   3. Crisp uninterrupted stepped square-diamond bezel + recessed paint moat + 4-faced faceted pyramid
        #   4. Top apex small diamond crown stud + graceful upturned left finial curl
        #   5. Upper ricasso twin center studs (heart-teardrop @ Z=56.5 + small diamond @ Z=41.5) inside
        #      stepped raised V-bevel ricasso border rails (zero bore wall compromise!)
        #   6. Continuous R08 curved wing basket docks cleanly ABOVE the right upper chevron (`Z >= 94 mm`)
        #      so ALL 4 symmetrical guard wing-arms remain 100% crisp & visible on front + reverse, while
        #      preserving 0.0000 mm^3 adult gloved fist clash & clean 360° overhanging eagle collar feathers!
        return FavoniusConfig(
            round_id="R09",
            wing_engine="parametric",
            version=9,
            ricasso_width_mm=44.8,
            ricasso_half_y_mm=10.8,
            blade_dowel_end_half_y_mm=10.2,
            grip_r_bot_mm=13.0,
            grip_r_top_mm=14.0,
            wing_cup_max_y_mm=18.0,
            crescent_y_offset_mm=51.5,
            crescent_half_thick_mm=5.4,
            eagle_z_base_mm=330.0,
            eagle_height_mm=60.5,
            eagle_x_shift_mm=0.0,
            eagle_y_scale=1.0,
            groove_depth_mm=0.60,
        )
    if rid == "R10":
        # R10 ZERO-GAP CROSSGUARD-TO-WING ATTACHMENT:
        #   Eliminates the V-shaped gap between the right upper chevron crossguard and the curved
        #   wing basket on BOTH Front (0°) and Reverse (180°):
        #   1. Curved wing basket lower rim & sculpted wing-bed saddle now sit FLUSH directly on top
        #      of the ENTIRE right upper chevron wing-arm (X=+8..+50 mm, Z=89..125.5 mm) — ZERO air
        #      gap, massive structural strength, and cleaner self-supporting printability!
        #   2. Two lush sculpted lower wing covert feathers sweep directly along the top of the right
        #      chevron into the continuous ~220° curved wing basket (matching the zoomed reference!).
        #   3. Keeps the upper chevron flute crease strictly outside the central diamond bezel for
        #      razor-clean mitered bevels right up to the miniature crown diamond.
        #   4. Preserves 0.0000 mm^3 Adult Gloved Fist clash (saddle stays strictly Z <= 125.5 mm,
        #      below the Z=128..264 mm hand envelope!), clean 360° overhanging eagle collar feathers,
        #      0.20 mm / 5-loop Bambu profile, and >= 2.64 mm dowel bore walls!
        return FavoniusConfig(
            round_id="R10",
            wing_engine="parametric",
            version=10,
            ricasso_width_mm=44.8,
            ricasso_half_y_mm=10.8,
            blade_dowel_end_half_y_mm=10.2,
            grip_r_bot_mm=13.0,
            grip_r_top_mm=14.0,
            wing_cup_max_y_mm=18.0,
            crescent_y_offset_mm=51.5,
            crescent_half_thick_mm=5.4,
            eagle_z_base_mm=330.0,
            eagle_height_mm=60.5,
            eagle_x_shift_mm=0.0,
            eagle_y_scale=1.0,
            groove_depth_mm=0.60,
        )
    return FavoniusConfig(round_id=rid, wing_engine="parametric", version=10)


# ==============================================================================
# Low-Level 3D Geometry Primitives (Pure Manifold3D, 0/0/0/1 Watertight)
# ==============================================================================
def _load_manifold(stl_path: Path) -> mf.Manifold:
    tm = trimesh.load(str(stl_path), force="mesh", process=True)
    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.ascontiguousarray(tm.vertices, dtype=np.float32),
            tri_verts=np.ascontiguousarray(tm.faces, dtype=np.uint32),
        )
    )
    if m.status() != mf.Error.NoError or m.is_empty():
        raise RuntimeError(f"Failed loading closed manifold from {stl_path}: {m.status()}")
    return m


def _revolve_profile_rz(rz_pts: Sequence[Tuple[float, float]], segs: int = 72) -> mf.Manifold:
    """Revolve an open (r >= 0, z) outer profile cleanly around Z axis into a watertight solid."""
    # Close along Z axis (r=0) and ensure CCW winding in (r, z) plane!
    poly = [(0.0, float(rz_pts[0][1]))]
    for r, z in rz_pts:
        poly.append((max(0.05, float(r)), float(z)))
    poly.append((0.0, float(rz_pts[-1][1])))
    pts = np.asarray(poly, dtype=np.float64)
    area2 = np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area2 < 0:
        poly = poly[::-1]
    cs = mf.CrossSection([poly])
    return mf.Manifold.revolve(cs, circular_segments=segs)


def _beveled_plate_xz(
    poly_xz: Sequence[Tuple[float, float]],
    half_y_core: float,
    half_y_edge: float,
    bevel_inset_mm: float = 5.0,
    y_center: float = 0.0,
    bow_y_fn=None,
) -> mf.Manifold:
    """
    Build a smooth double-beveled 3D plate/fin from a 2D (X, Z) polygon by lofting
    a crisp 5-ring faceted bevel profile from -Y core -> edge -> +Y core!
    Optionally applies a smooth 3D curvature warp `bow_y_fn(x, z) -> dy` so the
    fin curves gracefully in 3D space (e.g. bowing behind a sword grip!).
    """
    pts = np.asarray(poly_xz, dtype=np.float64)
    area2 = np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area2 < 0:
        pts = pts[::-1]

    # Resample perimeter gently and build an inset core polygon via CrossSection offset!
    cs_outer = mf.CrossSection([pts.tolist()])
    cs_inner = cs_outer.offset(-bevel_inset_mm, mf.JoinType.Round)
    # Build two extrusions + smooth loft? Even cleaner & guaranteed watertight:
    # Build thin edge slab + inset thicker core slab, OR use vertex-offset bevel!
    # Actually, hull-style chamfer via `extrude` + beveled stepped rings or SDF-loft:
    # Let's build a super-clean 3-step beveled solid with manifold3d `extrude` + optional bow warp!
    layers: List[mf.Manifold] = []
    # Smoothly stepped 6-slice bevel from outer edge to proud central core
    n_steps = 5
    for i in range(n_steps):
        t = i / max(1, n_steps - 1)
        inset = bevel_inset_mm * (t ** 1.05)
        hy = half_y_edge + (half_y_core - half_y_edge) * math.sin(t * math.pi * 0.5)
        cs_i = cs_outer if inset < 1e-3 else cs_outer.offset(-inset, mf.JoinType.Round)
        if cs_i.is_empty():
            continue
        # Extrude along Z then rotate so extrusion axis becomes Y!
        # extrude(cs_i, 2*hy) maps (x, z_2d) -> (x, z_2d, t_ext)
        # Rotate +90 around X: (x, y, z) -> (x, -z, y), so z_2d becomes +Z and t_ext becomes -Y!
        slab = mf.Manifold.extrude(cs_i, 2.0 * hy).translate([0.0, 0.0, -hy]).rotate([90.0, 0.0, 0.0])
        # After rotate([90,0,0]): original (x, y_2d, z_ext) -> (x, -z_ext, y_2d). Perfect!
        layers.append(slab)

    solid = batch_union(layers)
    if abs(y_center) > 1e-4:
        solid = solid.translate([0.0, y_center, 0.0])

    if bow_y_fn is not None:
        # Subdivide/warp smoothly in Y as a function of (x, z)
        solid = _warp_manifold_y(solid, bow_y_fn)
    return solid


def _warp_manifold_y(m: mf.Manifold, dy_fn, max_edge_mm: float = 4.5) -> mf.Manifold:
    """Refine long edges slightly (via trimesh subdivide) then apply smooth C1 Y-offset `dy_fn(x, z)`."""
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int32)
    tm = trimesh.Trimesh(vertices=v, faces=f, process=False)
    v_sub, f_sub = trimesh.remesh.subdivide_to_size(tm.vertices, tm.faces, max_edge=max_edge_mm, max_iter=6)
    v_sub = np.array(v_sub, dtype=np.float64, copy=True)
    dy = dy_fn(v_sub[:, 0], v_sub[:, 2])
    v_sub[:, 1] += dy
    out = mf.Manifold(
        mf.Mesh(
            vert_properties=np.ascontiguousarray(v_sub, dtype=np.float32),
            tri_verts=np.ascontiguousarray(f_sub, dtype=np.uint32),
        )
    )
    return out


def _smooth_airfoil_plate_xz(
    poly_xz: Sequence[Tuple[float, float]],
    half_y_core: float,
    half_y_edge: float,
    bevel_mm: float = 14.0,
    dome_power: float = 0.68,
    y_center: float = 0.0,
    bow_y_fn=None,
    sculpt_relief_fn=None,
    grid_step_mm: float = 0.90,
) -> mf.Manifold:
    """
    Build a LIQUID-SMOOTH C2-continuous double-sided 3D airfoil/domed shell directly from
    any 2D (X, Z) polygon using exact Euclidean Distance Transform (EDT) doming + bilateral
    normal fairing — ZERO discrete slab staircase rings, 100% closed 0/0/0/1 watertight!
    """
    import cv2

    pts = np.asarray(poly_xz, dtype=np.float64)
    area2 = np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area2 < 0:
        pts = pts[::-1]

    # Build clean thin edge-extruded base manifold & subdivide densely so vertices sample EDT smoothly!
    cs_outer = mf.CrossSection([pts.tolist()])
    base_slab = mf.Manifold.extrude(cs_outer, 2.0 * half_y_edge).translate([0.0, 0.0, -half_y_edge]).rotate([90.0, 0.0, 0.0])

    mesh = base_slab.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int32)
    v_sub, f_sub = trimesh.remesh.subdivide_to_size(v, f, max_edge=max(1.4, grid_step_mm * 2.2), max_iter=8)
    v_sub = np.array(v_sub, dtype=np.float64, copy=True)

    # Rasterize high-res 2D silhouette mask & compute exact floating-point EDT (mm to silhouette perimeter!)
    pad_mm = 6.0
    x0, x1 = float(pts[:, 0].min()) - pad_mm, float(pts[:, 0].max()) + pad_mm
    z0, z1 = float(pts[:, 1].min()) - pad_mm, float(pts[:, 1].max()) + pad_mm
    nx = max(32, int(math.ceil((x1 - x0) / grid_step_mm)) + 2)
    nz = max(32, int(math.ceil((z1 - z0) / grid_step_mm)) + 2)

    poly_px = np.stack([
        (pts[:, 0] - x0) / grid_step_mm,
        (pts[:, 1] - z0) / grid_step_mm,
    ], axis=-1).round().astype(np.int32)
    mask = np.zeros((nz, nx), dtype=np.uint8)
    cv2.fillPoly(mask, [poly_px], 255)
    edt_mm = cv2.distanceTransform(mask, cv2.DIST_L2, 5) * grid_step_mm
    # Gentle Gaussian smoothing on interior EDT removes medial-axis kinks for liquid C2 organic domes!
    edt_mm = cv2.GaussianBlur(edt_mm, (0, 0), sigmaX=max(1.0, 1.8 / grid_step_mm))

    # Bilinear lookup of EDT distance at every mesh vertex (x, z)
    gx = np.clip((v_sub[:, 0] - x0) / grid_step_mm, 0.0, nx - 1.001)
    gz = np.clip((v_sub[:, 1 * 0 + 2] - z0) / grid_step_mm, 0.0, nz - 1.001)
    ix = np.floor(gx).astype(np.int32)
    iz = np.floor(gz).astype(np.int32)
    fx = gx - ix
    fz = gz - iz
    d_val = (
        edt_mm[iz, ix] * (1.0 - fx) * (1.0 - fz)
        + edt_mm[iz, ix + 1] * fx * (1.0 - fz)
        + edt_mm[iz + 1, ix] * (1.0 - fx) * fz
        + edt_mm[iz + 1, ix + 1] * fx * fz
    )

    u = np.clip(d_val / max(1e-4, bevel_mm), 0.0, 1.0)
    # Smooth C2 airfoil / elliptic dome profile: zero slope break at edge AND crown!
    dome = np.power(np.clip(1.0 - (1.0 - u) ** 2, 0.0, 1.0), dome_power)
    # Smooth feather to 0 strictly on perimeter vertices (d_val < 0.25 mm) so sidewall stays crisp
    edge_w = np.clip((d_val - 0.15) / 0.65, 0.0, 1.0)
    edge_w = edge_w * edge_w * (3.0 - 2.0 * edge_w)

    h_add = (half_y_core - half_y_edge) * dome * edge_w
    if sculpt_relief_fn is not None:
        h_add = np.maximum(0.0, h_add + sculpt_relief_fn(v_sub[:, 0], v_sub[:, 2], d_val) * edge_w)

    # Displace strictly front (-Y) and back (+Y) vertices outward proportionally to their sign in Y
    y_norm = np.clip(v_sub[:, 1] / max(1e-5, half_y_edge), -1.0, 1.0)
    v_sub[:, 1] = y_center + v_sub[:, 1] + y_norm * h_add

    if bow_y_fn is not None:
        v_sub[:, 1] += bow_y_fn(v_sub[:, 0], v_sub[:, 2])

    # Gentle bilateral normal fairing eliminates any subtle triangle faceting while preserving sharp bevel edges!
    w_fair = np.ones(len(v_sub), dtype=np.float32)
    v_sub = bilateral_normal_mesh_filter(v_sub, f_sub, w_fair, normal_iters=2, vertex_iters=4, sigma_s_mm=1.8, sigma_n=0.28)

    out = mf.Manifold(
        mf.Mesh(
            vert_properties=np.ascontiguousarray(v_sub, dtype=np.float32),
            tri_verts=np.ascontiguousarray(f_sub, dtype=np.uint32),
        )
    )
    return out


def _sweep_avian_feather(
    spine_pts_xyz: np.ndarray,
    w_lead_arr: np.ndarray,
    w_trail_arr: np.ndarray,
    thick_arr: np.ndarray,
    camber_arr: np.ndarray,
    normal_hint: np.ndarray = np.array([0.0, -1.0, 0.0]),
    n_profile: int = 24,
) -> mf.Manifold:
    """
    Loft a broad, organic, asymmetric avian falcon feather:
      - Plump rounded leading vane (`w_lead`) + broad swept trailing web (`w_trail`)
      - Graceful convex-to-concave airfoil camber (`camber_arr`) + proud central rachis ridge
      - Razor-crisp tapered spear tip + deep shadow undercut under the trailing edge!
    """
    n_u = len(spine_pts_xyz)
    tangents = np.gradient(spine_pts_xyz, axis=0)
    tangents /= np.maximum(np.linalg.norm(tangents, axis=1, keepdims=True), 1e-6)
    nh = np.asarray(normal_hint, dtype=np.float64)
    nh /= max(1e-6, np.linalg.norm(nh))

    # Asymmetric airfoil cross-section around perimeter theta in [0, 2*pi):
    #   s_w in [-1 (trailing edge), +1 (leading edge)]
    #   Top surface (sin >= 0): lush convex crown peaking slightly toward leading edge + gentle quill crest
    #   Bottom surface (sin < 0): softly concave/flat underside hugging the lower wing cleanly!
    th = np.linspace(0.0, 2.0 * math.pi, n_profile, endpoint=False)
    ct = np.cos(th)
    st = np.sin(th)
    rings: List[np.ndarray] = []
    for i in range(n_u):
        T = tangents[i]
        B = np.cross(T, nh)
        bn = np.linalg.norm(B)
        B = (B / bn) if bn > 1e-5 else np.array([1.0, 0.0, 0.0])
        N = np.cross(B, T)
        N /= max(1e-6, np.linalg.norm(N))

        wl = max(0.3, float(w_lead_arr[i]))
        wt = max(0.3, float(w_trail_arr[i]))
        tk = max(0.25, float(thick_arr[i]))
        cb = float(camber_arr[i])

        # Map cos(th) in [-1, 1] -> asymmetric span [-wt, +wl]
        span = np.where(ct >= 0.0, ct * wl, ct * wt)
        # Proud convex outer feather face (st >= 0) vs tucked inner face (st < 0)
        # Plus subtle sculpted feather rachis crest near span=0!
        quill_bump = 0.24 * np.exp(-((ct - 0.12) / 0.22) ** 2) * np.maximum(0.0, st)
        h_top = (np.power(np.maximum(0.0, st), 0.72) + quill_bump) * tk
        h_bot = -np.power(np.maximum(0.0, -st), 0.85) * (tk * 0.45)
        h_camber = cb * (1.0 - ct * ct)
        normal_disp = np.where(st >= 0.0, h_top, h_bot) + h_camber

        ring = spine_pts_xyz[i][None, :] + span[:, None] * B[None, :] + normal_disp[:, None] * N[None, :]
        rings.append(ring)

    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _sweep_3d_ribbon(
    spine_pts_xyz: np.ndarray,
    half_w_arr: np.ndarray,
    half_h_arr: np.ndarray,
    normal_hint: np.ndarray = np.array([0.0, -1.0, 0.0]),
    n_profile: int = 14,
    bevel_power: float = 0.65,
) -> mf.Manifold:
    """
    Loft a smooth 3D sculpted beveled feather/scroll ribbon along any 3D centerline curve!
    `normal_hint` defines the proud sculptural height axis (e.g. ±Y blade/wing normal);
    the local tangent × normal defines the cross-section width axis.
    """
    n_u = len(spine_pts_xyz)
    # Compute smooth Frenet-free frame using fixed normal_hint
    tangents = np.gradient(spine_pts_xyz, axis=0)
    t_norm = np.linalg.norm(tangents, axis=1, keepdims=True)
    tangents = tangents / np.maximum(t_norm, 1e-6)

    nh = np.asarray(normal_hint, dtype=np.float64)
    nh = nh / max(1e-6, np.linalg.norm(nh))

    # Build diamond/lenticular closed cross-section rings
    ang = np.linspace(0.0, 2.0 * math.pi, n_profile, endpoint=False)
    # Lenticular/feathered cross-section: crisp side edges, proud sculpted center spine!
    cu = np.cos(ang)
    su = np.sin(ang)
    prof_w = np.sign(cu) * (np.abs(cu) ** 0.85)
    prof_h = np.sign(su) * (np.abs(su) ** bevel_power)

    rings: List[np.ndarray] = []
    for i in range(n_u):
        T = tangents[i]
        # Side vector B orthogonal to T and normal_hint
        B = np.cross(T, nh)
        bn = np.linalg.norm(B)
        if bn < 1e-5:
            B = np.array([1.0, 0.0, 0.0])
        else:
            B /= bn
        N = np.cross(B, T)
        N /= max(1e-6, np.linalg.norm(N))
        hw = max(0.25, float(half_w_arr[i]))
        hh = max(0.25, float(half_h_arr[i]))
        ring = spine_pts_xyz[i][None, :] + (prof_w[:, None] * hw) * B[None, :] + (prof_h[:, None] * hh) * N[None, :]
        rings.append(ring)

    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _eval_spline_curve(ctrl_pts: Sequence[Sequence[float]], n_samples: int = 48) -> np.ndarray:
    pts = np.asarray(ctrl_pts, dtype=np.float64)
    diffs = np.diff(pts, axis=0)
    ds = np.linalg.norm(diffs, axis=1)
    s = np.concatenate([[0.0], np.cumsum(ds)])
    s /= max(1e-6, s[-1])
    cs = CubicSpline(s, pts, axis=0, bc_type="natural")
    return cs(np.linspace(0.0, 1.0, n_samples))


# ==============================================================================
# 1. BLADE + STEPPED RICASSO + FAVONIUS FILIGREE (PARAMETRIC CAD)
# ==============================================================================
def build_blade_and_filigree(cfg: FavoniusConfig, full_blade: bool = False) -> mf.Manifold:
    """
    Build the diamond-section knightly blade in Z_hilt coordinates:
      - Hilt evaluation mode (`full_blade=False`): Z_hilt in [0.0, 62.0] mm
      - Full 1050 mm sword mode (`full_blade=True`): Z_hilt in [-660.0, 62.0] mm
        (which corresponds to Z_full in [0.0, 722.0] mm!)
    """
    z_bot = -cfg.hilt_z_offset_mm if full_blade else 0.0
    z_top = 64.0  # Extends slightly into guard collar for zero-gap Boolean weld!
    z_dowel_end = cfg.dowel_z_bot_full_mm - cfg.hilt_z_offset_mm  # -395.0 mm in Z_hilt

    # Construct Z stations with crisp stepped ricasso shoulder + smooth distal taper
    if full_blade:
        zs = np.concatenate([
            np.linspace(z_bot, z_bot + 70.0, 28, endpoint=False),     # Spear-point tip zone
            np.linspace(z_bot + 70.0, z_dowel_end, 26, endpoint=False),  # Distal lower blade
            np.linspace(z_dowel_end, 36.0, 40, endpoint=False),       # Main dowel-cored blade
            np.linspace(36.0, z_top, 14),                             # Stepped ricasso shoulder
        ])
    else:
        zs = np.linspace(z_bot, z_top, 26)

    rings: List[np.ndarray] = []
    # 12-point diamond-hexagonal knightly sword cross-section (crisp central spine + flat bevels + 2.3 mm con-safe edge!)
    for z in zs:
        z_full = z + cfg.hilt_z_offset_mm  # 0 at tip, 724 at collar!
        # Blade width profile along Z_full
        if z_full <= 68.0:
            # Graceful spear-point taper from 0 to 68 mm
            t = max(0.0, z_full / 68.0)
            hw = 1.2 + (14.2 - 1.2) * (t ** 0.72)
            hy_spine = 1.4 + (7.8 - 1.4) * (t ** 0.70)
            hy_edge = 0.75 + (cfg.edge_half_y_mm - 0.75) * t
        elif z_full < cfg.dowel_z_bot_full_mm:
            # Taper cleanly from tip base (z=68, W=28.4, spine=15.6) to dowel end (z=265, W=33.2, spine=17.9)
            t = (z_full - 68.0) / max(1.0, cfg.dowel_z_bot_full_mm - 68.0)
            hw = 14.2 + (16.6 - 14.2) * t
            hy_spine = 7.8 + (cfg.blade_dowel_end_half_y_mm - 7.8) * (t ** 0.85)
            hy_edge = cfg.edge_half_y_mm
        elif z < 44.0:
            # Dowel-cored main blade up to ricasso base (z_full = 265 .. 704)
            if cfg.version >= 3 and z >= -10.0:
                # Keep upper ricasso straight & full-width (44.8 mm) for exact 0-red silhouette match!
                hw = 0.5 * cfg.ricasso_width_mm
                hy_spine = cfg.ricasso_half_y_mm
            else:
                t = (z_full - cfg.dowel_z_bot_full_mm) / max(1.0, (cfg.hilt_z_offset_mm + 44.0) - cfg.dowel_z_bot_full_mm)
                hw = 16.6 + (0.5 * cfg.ricasso_width_mm - 16.6) * t
                hy_spine = cfg.blade_dowel_end_half_y_mm + (cfg.ricasso_half_y_mm - cfg.blade_dowel_end_half_y_mm) * t
            hy_edge = cfg.edge_half_y_mm
        else:
            # Stepped ricasso shoulder flaring smoothly into guard collar (z = 44 .. 64)
            t = min(1.0, (z - 44.0) / 14.0)
            s_t = t * t * (3.0 - 2.0 * t)
            hw = 0.5 * cfg.ricasso_width_mm + 3.8 * s_t
            hy_spine = cfg.ricasso_half_y_mm + 2.2 * s_t
            hy_edge = cfg.edge_half_y_mm + 2.4 * s_t

        # Raised fuller shoulder / beveled diamond-hex profile (CCW in XY looking from +Z)
        # Structurally calibrated so the facet from (0, hy_spine) -> (hw_mid, hy_mid) clears the
        # Ø13.30 mm dowel bore by >= 2.80 mm at EVERY angle 0..360 deg (zero thin diagonal shoulder!)
        if z_full >= cfg.dowel_z_bot_full_mm - 12.0:
            hw_mid = max(hw * 0.44, 7.6)
            hy_mid = max(hy_edge + (hy_spine - hy_edge) * 0.72, 7.55)
        else:
            hw_mid = hw * 0.44
            hy_mid = hy_edge + (hy_spine - hy_edge) * 0.62
        ring = np.array([
            [ hw,      0.0,      z],
            [ hw * 0.94, hy_edge,  z],
            [ hw_mid,  hy_mid,   z],
            [ 0.0,     hy_spine, z],
            [-hw_mid,  hy_mid,   z],
            [-hw * 0.94, hy_edge,  z],
            [-hw,      0.0,      z],
            [-hw * 0.94,-hy_edge,  z],
            [-hw_mid, -hy_mid,   z],
            [ 0.0,    -hy_spine, z],
            [ hw_mid, -hy_mid,   z],
            [ hw * 0.94,-hy_edge,  z],
        ], dtype=np.float64)
        rings.append(ring)

    blade = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    # Helper to compute exact surface |Y| on the blade cheek at (x, z) so filigree hugs tightly!
    def blade_surf_y(x_val: float, z_val: float) -> float:
        z_full = z_val + cfg.hilt_z_offset_mm
        if z_val >= 44.0:
            t = min(1.0, (z_val - 44.0) / 14.0)
            s_t = t * t * (3.0 - 2.0 * t)
            hw = 0.5 * cfg.ricasso_width_mm + 3.8 * s_t
            hy_sp = cfg.ricasso_half_y_mm + 2.2 * s_t
            hy_ed = cfg.edge_half_y_mm + 2.4 * s_t
        else:
            t = np.clip((z_full - cfg.dowel_z_bot_full_mm) / max(1.0, (cfg.hilt_z_offset_mm + 44.0) - cfg.dowel_z_bot_full_mm), 0.0, 1.0)
            hw = 16.6 + (0.5 * cfg.ricasso_width_mm - 16.6) * t
            hy_sp = cfg.blade_dowel_end_half_y_mm + (cfg.ricasso_half_y_mm - cfg.blade_dowel_end_half_y_mm) * t
            hy_ed = cfg.edge_half_y_mm
        u = min(1.0, abs(x_val) / max(1.0, hw * 0.94))
        hw_mid = max(hw * 0.44, 7.6) if z_full >= cfg.dowel_z_bot_full_mm - 12.0 else hw * 0.44
        u_mid = min(0.85, hw_mid / max(1.0, hw * 0.94))
        hy_mid = max(hy_ed + (hy_sp - hy_ed) * 0.72, 7.55) if z_full >= cfg.dowel_z_bot_full_mm - 12.0 else (hy_ed + (hy_sp - hy_ed) * 0.62)
        if u <= u_mid:
            f = u / max(1e-4, u_mid)
            return hy_sp * (1.0 - f) + hy_mid * f
        f = (u - u_mid) / max(1e-4, 1.0 - u_mid)
        return hy_mid * (1.0 - f) + hy_ed * f

    # --- Raised Sculpted Blade Filigree (Both Front -Y and Back +Y!) ---
    filigree_parts: List[mf.Manifold] = []
    groove_cutters: List[mf.Manifold] = []

    def add_blade_ribbon(ctrl_xz: Sequence[Tuple[float, float]], w_start: float, w_mid: float, w_end: float, proud_mm: float = 2.0, n_pts: int = 34, add_groove: bool = True):
        curve_xz = _eval_spline_curve(ctrl_xz, n_samples=n_pts)
        ts = np.linspace(0.0, 1.0, n_pts)
        hw = w_start * (1.0 - ts) ** 2 + 2.0 * w_mid * ts * (1.0 - ts) + w_end * (ts ** 2)
        hh = np.full(n_pts, proud_mm)
        for sign in (-1.0, 1.0):
            pts3 = np.zeros((n_pts, 3), dtype=np.float64)
            pts3[:, 0] = curve_xz[:, 0]
            pts3[:, 2] = curve_xz[:, 1]
            for i in range(n_pts):
                # Center ribbon right ON the blade skin (embed full lower half inside blade!)
                # so it fills 100% of the groove center with ZERO trapped sub-surface air bubbles!
                pts3[i, 1] = sign * (blade_surf_y(pts3[i, 0], pts3[i, 2]) + proud_mm * 0.05)
            rib = _sweep_3d_ribbon(pts3, hw, hh, normal_hint=np.array([0.0, sign, 0.0]), n_profile=10, bevel_power=0.72)
            filigree_parts.append(rib)
            if add_groove:
                # Shallow crisp 0.55 mm paint-border V-groove strictly flanking the raised scroll
                pts_g = pts3.copy()
                for i in range(n_pts):
                    pts_g[i, 1] = sign * (blade_surf_y(pts3[i, 0], pts3[i, 2]) + 0.02)
                grv = _sweep_3d_ribbon(pts_g, hw + 0.75, np.full(n_pts, 0.58), normal_hint=np.array([0.0, sign, 0.0]), n_profile=8, bevel_power=0.8)
                groove_cutters.append(grv)

    # 1. Upper Ricasso Favonius Filigree & Studs (visible inside hilt Z in [0, 62]!)
    #    Directly matches ref close-up — ZERO deep bore-breaching pocket cuts!
    p_boost = 1.38 if cfg.version >= 4 else (1.32 if cfg.version >= 2 else 1.0)
    if cfg.version >= 9:
        # R09 Reference-Locked Upper Ricasso:
        #   - Crisp stepped outward-flaring gold V-border rails framing the dark ricasso valley!
        #   - Upper heart/teardrop center stud (Z=56.5) + lower crisp diamond center stud (Z=41.5)
        #     matching the exact zoomed Genshin crossguard reference on BOTH Front (-Y) and Reverse (+Y)!
        for sx in (-1.0, 1.0):
            # Bold stepped bevel border rail flaring cleanly into the diamond shoulder at Z=46..62!
            add_blade_ribbon(
                [
                    (sx * 16.5,  0.2),
                    (sx * 17.5, 22.0),
                    (sx * 21.8, 39.0),
                    (sx * 24.0, 47.0),
                    (sx * 16.5, 58.0),
                    (sx *  9.5, 64.0),
                ],
                w_start=2.0, w_mid=2.5, w_end=2.2, proud_mm=2.3, n_pts=28, add_groove=True,
            )
            # Graceful lower C-scroll framing the lower ricasso strictly below the twin center studs (Z=0..33)
            add_blade_ribbon(
                [
                    (sx *  5.0, 32.0),
                    (sx * 11.5, 30.5),
                    (sx * 13.8, 22.0),
                    (sx * 14.2, 10.0),
                    (sx * 13.0,  0.2),
                ],
                w_start=1.35, w_mid=2.1, w_end=1.7, proud_mm=1.85, n_pts=24, add_groove=True,
            )

        # Twin vertical raised gold center studs on BOTH Front (-Y) and Reverse (+Y):
        #   1. Upper Heart/Shield Teardrop Stud with crisp breathing room right below bottom diamond tip (Z=54.0)
        #   2. Lower Smaller Diamond Stud centered cleanly below it (Z=39.0)
        upper_stud_poly = [
            ( 0.0, 59.5),
            ( 4.6, 57.5),
            ( 5.4, 54.2),
            ( 3.2, 50.5),
            ( 0.0, 47.8),
            (-3.2, 50.5),
            (-5.4, 54.2),
            (-4.6, 57.5),
        ]
        lower_stud_poly = [
            ( 0.0, 44.5),
            ( 3.9, 39.0),
            ( 0.0, 33.5),
            (-3.9, 39.0),
        ]
        for sign in (-1.0, 1.0):
            sy_u = blade_surf_y(0.0, 54.0)
            filigree_parts.append(
                _smooth_airfoil_plate_xz(
                    upper_stud_poly, half_y_core=3.4, half_y_edge=0.65, bevel_mm=2.6,
                    dome_power=0.72, y_center=sign * (sy_u + 0.35), grid_step_mm=0.45,
                )
            )
            sy_l = blade_surf_y(0.0, 39.0)
            filigree_parts.append(
                _smooth_airfoil_plate_xz(
                    lower_stud_poly, half_y_core=3.0, half_y_edge=0.55, bevel_mm=2.2,
                    dome_power=0.76, y_center=sign * (sy_l + 0.30), grid_step_mm=0.45,
                )
            )

        # Sweeping inner S-curve wave descending cleanly below the twin studs (Z=0..29)
        add_blade_ribbon(
            [
                (-3.5, 28.5),
                (-7.5, 19.0),
                (-1.2,  9.5),
                ( 5.5,  0.5),
            ],
            w_start=1.45, w_mid=2.3, w_end=1.9, proud_mm=1.85, n_pts=22, add_groove=True,
        )
    else:
        for sx in (-1.0, 1.0):
            # Twin C-scroll framing the ricasso star (curls inward at top near Z=42, sweeps down along blade!)
            add_blade_ribbon(
                [
                    (sx * 3.5, 42.5),
                    (sx * 9.8, 44.5),
                    (sx * 13.0, 38.5),
                    (sx * 9.2, 32.0),
                    (sx * 14.8, 23.5),
                    (sx * 16.8, 10.0),
                    (sx * 16.0, 0.2),
                ],
                w_start=1.45 * p_boost, w_mid=2.55 * p_boost, w_end=1.95 * p_boost, proud_mm=1.95 * p_boost, n_pts=34, add_groove=True,
            )
            # Stepped ricasso bevel border rail along blade cheek
            add_blade_ribbon(
                [
                    (sx * 19.2, 52.0),
                    (sx * 18.0, 40.0),
                    (sx * 17.2, 22.0),
                    (sx * 16.8, 0.2),
                ],
                w_start=1.9, w_mid=1.8, w_end=1.55, proud_mm=1.65 * p_boost, n_pts=22, add_groove=False,
            )

        # Center 4-point Favonius Star / Diamond stud right at Z_hilt = 39.5 mm!
        for sign in (-1.0, 1.0):
            sy = blade_surf_y(0.0, 39.5)
            star_r = 6.2 if cfg.version >= 2 else 5.2
            star_in = 2.4 if cfg.version >= 2 else 2.1
            star_poly = []
            for k in range(8):
                ang = k * math.pi / 4.0
                r = star_r if (k % 2 == 0) else star_in
                star_poly.append((r * math.cos(ang), 39.5 + r * 1.18 * math.sin(ang)))
            if cfg.version >= 2:
                star_m = _smooth_airfoil_plate_xz(star_poly, half_y_core=2.7, half_y_edge=0.5, bevel_mm=2.4, dome_power=0.85, y_center=sign * (sy + 0.3), grid_step_mm=0.45)
            else:
                star_m = _beveled_plate_xz(star_poly, half_y_core=2.1, half_y_edge=0.5, bevel_inset_mm=1.4, y_center=sign * (sy + 0.25))
            filigree_parts.append(star_m)

        # Sweeping inner S-curve wave descending across ricasso center (clearly visible at Z=0..34 in ref_02!)
        add_blade_ribbon(
            [
                (-4.5, 33.5),
                (-9.0, 22.0),
                (-1.5, 10.5),
                ( 5.8,  0.5),
            ],
            w_start=1.5 * p_boost, w_mid=2.5 * p_boost, w_end=2.0 * p_boost, proud_mm=1.9 * p_boost, n_pts=26, add_groove=True,
        )

    # 2. Extended Full-Blade Ornate Filigree (only when `full_blade=True`!)
    if full_blade:
        # Continuing upper-blade sweeping S-wave & 3-plume wind/feather filigree (Z_hilt = -160 .. 2 mm, matches ref_01!)
        add_blade_ribbon(
            [
                ( 5.5,   2.0),
                ( 9.5, -24.0),
                ( 1.5, -56.0),
                (-7.0, -94.0),
                (-3.5, -135.0),
                ( 0.0, -168.0),
            ],
            w_start=1.8, w_mid=2.5, w_end=1.1, proud_mm=1.75, n_pts=36, add_groove=True,
        )
        # Stylized triple wind-feather branches fanning out of the S-wave (Z_hilt = -55 .. -128 mm!)
        for idx, (z0_f, z1_f, x_peak) in enumerate([(-48.0, -90.0, 12.2), (-68.0, -112.0, 11.4), (-88.0, -134.0, 10.2)]):
            add_blade_ribbon(
                [
                    ( 0.5, z0_f),
                    ( x_peak * 0.72, 0.55 * z0_f + 0.45 * z1_f),
                    ( x_peak, 0.30 * z0_f + 0.70 * z1_f),
                    ( 2.0, z1_f),
                ],
                w_start=1.3, w_mid=2.2, w_end=0.9, proud_mm=1.65, n_pts=20, add_groove=True,
            )
            add_blade_ribbon(
                [
                    (-0.5, z0_f - 10.0),
                    (-x_peak * 0.68, 0.55 * z0_f + 0.45 * z1_f - 10.0),
                    (-x_peak * 0.92, 0.30 * z0_f + 0.70 * z1_f - 10.0),
                    (-1.5, z1_f - 10.0),
                ],
                w_start=1.2, w_mid=2.0, w_end=0.85, proud_mm=1.55, n_pts=20, add_groove=True,
            )

        # Mid-Blade Triple-Diamond Knightly Crest Motif (Z_hilt = -255 .. -185 mm -> Z_full = 405 .. 475 mm, matches ref_03!)
        for z_dia, rx_d, rz_d in [(-202.0, 6.2, 11.5), (-224.0, 8.6, 15.5), (-246.0, 6.2, 11.5)]:
            dia_poly = [(0.0, z_dia + rz_d), (rx_d, z_dia), (0.0, z_dia - rz_d), (-rx_d, z_dia)]
            for sign in (-1.0, 1.0):
                sy = blade_surf_y(0.0, z_dia)
                d_m = _beveled_plate_xz(dia_poly, half_y_core=2.1, half_y_edge=0.55, bevel_inset_mm=2.2, y_center=sign * (sy - 0.25))
                filigree_parts.append(d_m)
        # Slender diamond spear-tail extensions framing the mid-blade crest
        for z_a, z_b in [(-188.0, -162.0), (-260.0, -288.0)]:
            add_blade_ribbon([(0.0, z_a), (0.0, z_b)], w_start=2.4, w_mid=1.6, w_end=0.7, proud_mm=1.6, n_pts=14, add_groove=False)

    # First carve shallow paint-border grooves STRICTLY OUTSIDE a protected Ø18.5 mm (R=9.25 mm)
    # dowel-bore safety cylinder (guarantees >= 2.60 mm solid wall around Ø13.30 mm dowel everywhere!),
    # THEN union the proud filigree ribs cleanly (with zero internal air pockets)!
    if groove_cutters:
        safe_r = 0.5 * cfg.dowel_bore_diam_mm + 2.65  # 9.30 mm radius -> >= 2.65 mm guaranteed solid wall!
        keepout_cyl = mf.Manifold.cylinder(z_top - z_bot + 40.0, safe_r, safe_r, circular_segments=48).translate([0.0, 0.0, z_bot - 20.0])
        safe_grooves = batch_union(groove_cutters) - keepout_cyl
        blade = blade - safe_grooves
    if filigree_parts:
        # Also plug any tiny sub-surface gaps cleanly by unioning filigree directly onto the grooved blade
        blade = batch_union([blade] + filigree_parts)
        # Remove any microscopic trapped internal cavities by keeping only outer positive shell?
        # Even simpler: because our grooves are shallow (0.58 mm) and never undercut wider ribbons,
        # let's verify zero trapped voids in our cross-section audit!
    return blade


# ==============================================================================
# 2. FACETED GUARD COLLAR + SQUARE-PYRAMID GEM + WING EARS (PARAMETRIC CAD)
# ==============================================================================
def build_guard_collar(cfg: FavoniusConfig) -> mf.Manifold:
    """
    Build the iconic Favonius Sword guard collar (`Z_hilt = 48 .. 126 mm`):
      - v9 (`R09`): Reference-locked symmetrical double-tier fluted Favonius crossguard on BOTH
        Front (-Y) and Reverse (+Y):
          * Crisp uninterrupted stepped diamond bezel + recessed moat + 4-facet square pyramid gem
          * Top apex small diamond crest stud + graceful upturned left finial curl
          * Symmetrical inverted-V upper swept fluted chevron wing-arms (±50.5 mm) with twin parallel
            gold ribs & upturned tips (NO crooked cylinder bands cutting across the diamond!)
          * Symmetrical lower curved double-fluted feather-tabs (±40.5 mm) hugging the lower diamond!
    """
    if cfg.version >= 9:
        parts: List[mf.Manifold] = []
        cuts: List[mf.Manifold] = []

        # 1. Clean Solid Structural Guard Core Hub (`Z = 52..114 mm`, >= 14.5 mm wall around Ø13.30 dowel bore!)
        #    Tapers crisply to the grip radius by Z=111 mm (zero chunky cone bulge above the top diamond!)
        hub_rz = [
            (19.0, 52.0),
            (22.2, 60.0),
            (23.5, 72.0),
            (23.2, 92.0),
            (19.0, 103.0),
            (13.8, 110.5),
            (13.0, 118.0),
        ]
        hub = _revolve_profile_rz(hub_rz, segs=48).scale([1.02, 0.78, 1.0])
        parts.append(hub)

        # 2. Symmetrical Upper Swept Fluted Chevron Wing-Arms (BOTH -X and +X, `Z = 79..114 mm`, `X = ±50.5 mm`)
        #    Frames the upper two edges of the central diamond cleanly like an inverted-V heraldic roof,
        #    curving gracefully UPWARD at the outer tips with crisp twin parallel sculpted flutes on ±Y!
        for sx in (-1.0, 1.0):
            upper_wing_poly = [
                (sx *  0.0, 114.5),  # Shared center chevron apex under top diamond stud!
                (sx *  9.5, 107.5),
                (sx * 21.0,  97.5),
                (sx * 32.5,  90.5),
                (sx * 43.0,  89.5),
                (sx * 50.5,  93.5),  # Graceful upturned swept outer wingtip!
                (sx * 46.5,  84.5),
                (sx * 37.5,  79.0),
                (sx * 27.0,  79.5),
                (sx * 16.5,  86.0),
                (sx *  6.0,  95.5),
                (sx *  0.0,  98.5),
            ]
            u_wing = _smooth_airfoil_plate_xz(
                upper_wing_poly, half_y_core=15.0, half_y_edge=2.4,
                bevel_mm=9.5, dome_power=0.66, grid_step_mm=0.75,
            )
            parts.append(u_wing)

            # Twin crisp parallel curved sculptural flutes + subtle sculpted crease on BOTH Front (-Y) and Back (+Y)!
            for sign in (-1.0, 1.0):
                rib_top = _eval_spline_curve([
                    (sx *  3.0, 108.5),
                    (sx * 18.0,  97.0),
                    (sx * 33.5,  89.2),
                    (sx * 47.5,  91.8),
                ], n_samples=26)
                ts_r = np.linspace(0.0, 1.0, 26)
                taper_top = np.power(np.clip(1.0 - (ts_r ** 2.6), 0.0, 1.0), 0.72)
                y_r = 15.2 - 7.8 * (ts_r ** 1.45)
                pts3_top = np.stack([rib_top[:, 0], sign * y_r, rib_top[:, 1]], axis=-1)
                parts.append(_sweep_3d_ribbon(
                    pts3_top,
                    half_w_arr=2.8 * (0.14 + 0.86 * taper_top),
                    half_h_arr=2.3 * (0.14 + 0.86 * taper_top),
                    normal_hint=np.array([0.0, sign, 0.0]),
                    n_profile=12, bevel_power=0.62,
                ))

                rib_bot = _eval_spline_curve([
                    (sx * 13.5,  94.0),
                    (sx * 25.0,  86.0),
                    (sx * 36.5,  82.5),
                    (sx * 45.8,  86.0),
                ], n_samples=24)
                ts_b = np.linspace(0.0, 1.0, 24)
                taper_bot = np.power(np.clip(1.0 - (ts_b ** 2.6), 0.0, 1.0), 0.72)
                y_b = 14.4 - 7.4 * (ts_b ** 1.45)
                pts3_bot = np.stack([rib_bot[:, 0], sign * y_b, rib_bot[:, 1]], axis=-1)
                parts.append(_sweep_3d_ribbon(
                    pts3_bot,
                    half_w_arr=2.6 * (0.14 + 0.86 * taper_bot),
                    half_h_arr=2.1 * (0.14 + 0.86 * taper_bot),
                    normal_hint=np.array([0.0, sign, 0.0]),
                    n_profile=12, bevel_power=0.62,
                ))

                flute_c = _eval_spline_curve([
                    (sx * (15.5 if cfg.version >= 10 else 10.5), 95.5 if cfg.version >= 10 else 100.5),
                    (sx * 24.5,  89.8),
                    (sx * 35.5,  85.5),
                    (sx * 45.2,  88.2),
                ], n_samples=22)
                ts_f = np.linspace(0.0, 1.0, 22)
                y_f = 15.6 - 6.0 * (ts_f ** 1.4)
                pts3_f = np.stack([flute_c[:, 0], sign * y_f, flute_c[:, 1]], axis=-1)
                cuts.append(_sweep_3d_ribbon(
                    pts3_f,
                    half_w_arr=1.10 * (1.0 - 0.55 * (ts_f ** 2)),
                    half_h_arr=1.15 * (1.0 - 0.55 * (ts_f ** 2)),
                    normal_hint=np.array([0.0, sign, 0.0]),
                    n_profile=8, bevel_power=0.75,
                ))

        # 3. Symmetrical Lower Swept Double-Fluted Feather-Tabs (BOTH -X and +X, `Z = 51..81 mm`, `X = ±37.5 mm`)
        #    Slopes gracefully DOWN-AND-OUTWARD (~40 deg, parallel to the lower central diamond bevels!)
        #    with twin plush sculpted feather ribs & soft center crease (matching reference zoom exactly!)
        for sx in (-1.0, 1.0):
            lower_tab_poly = [
                (sx *  9.0, 79.5),
                (sx * 18.5, 77.5),
                (sx * 28.5, 70.0),
                (sx * 37.5, 62.5),  # Swept downward outer feather lobe tip!
                (sx * 32.0, 56.8),  # Subtle crisp scalloped feather notch!
                (sx * 28.5, 51.5),  # Swept downward inner feather lobe tip!
                (sx * 21.0, 54.0),
                (sx * 13.5, 61.5),
                (sx *  8.0, 70.0),
            ]
            l_tab = _smooth_airfoil_plate_xz(
                lower_tab_poly, half_y_core=14.0, half_y_edge=2.3,
                bevel_mm=8.5, dome_power=0.66, grid_step_mm=0.72,
            )
            parts.append(l_tab)

            # Twin parallel downward-sweeping sculpted gold feather ribs tapering cleanly flush into the lobe tips!
            for sign in (-1.0, 1.0):
                for ctrl_l, w0, h0 in [
                    ([(sx * 16.5, 75.0), (sx * 26.0, 68.0), (sx * 34.8, 62.2)], 2.6, 2.2),
                    ([(sx * 12.5, 68.5), (sx * 20.5, 60.5), (sx * 27.0, 53.6)], 2.5, 2.1),
                ]:
                    cl = _eval_spline_curve(ctrl_l, n_samples=20)
                    ts_l = np.linspace(0.0, 1.0, 20)
                    # Smooth rounded tear-drop taper to 0.30 mm at tips & tucked flush into curved lobe!
                    taper_end = np.power(np.clip(1.0 - (ts_l ** 2.4), 0.0, 1.0), 0.72)
                    yl = 13.8 - 6.8 * (ts_l ** 1.45)
                    pts3_l = np.stack([cl[:, 0], sign * yl, cl[:, 1]], axis=-1)
                    parts.append(_sweep_3d_ribbon(
                        pts3_l,
                        half_w_arr=w0 * (0.15 + 0.85 * taper_end),
                        half_h_arr=h0 * (0.15 + 0.85 * taper_end),
                        normal_hint=np.array([0.0, sign, 0.0]),
                        n_profile=12, bevel_power=0.62,
                    ))
                # Soft crisp flute crease separating the two parallel downward feathers (smoothly faded at tips!)
                fl_l = _eval_spline_curve([(sx * 15.0, 71.5), (sx * 23.2, 64.2), (sx * 30.8, 58.2)], n_samples=18)
                ts_fl = np.linspace(0.0, 1.0, 18)
                yfl = 14.3 - 5.8 * (ts_fl ** 1.4)
                pts3_fl = np.stack([fl_l[:, 0], sign * yfl, fl_l[:, 1]], axis=-1)
                cuts.append(_sweep_3d_ribbon(
                    pts3_fl,
                    half_w_arr=1.0 * (1.0 - 0.65 * (ts_fl ** 2)),
                    half_h_arr=0.95 * (1.0 - 0.65 * (ts_fl ** 2)),
                    normal_hint=np.array([0.0, sign, 0.0]), n_profile=8, bevel_power=0.75,
                ))

        # 4. Crisp Asymmetric Upturned Left Heraldic Crest Curl (`Z = 108..126.5 mm`)
        #    Stands cleanly proud beside the bare diamond-laced grip base (zero chunky collar bulge behind it!)
        finial_poly = [
            ( -1.5, 111.5),
            ( -4.8, 118.0),
            ( -8.8, 125.0),
            (-14.2, 126.5),  # Crisp upturned gold crest hook!
            (-15.2, 119.5),
            (-12.8, 112.0),
            ( -8.5, 106.5),
        ]
        parts.append(_smooth_airfoil_plate_xz(
            finial_poly, half_y_core=13.5, half_y_edge=2.0, bevel_mm=5.5, dome_power=0.72, grid_step_mm=0.65,
        ))

        # First union base + flutes and cut crisp flute valleys BEFORE adding the proud clean central diamond bezel!
        guard = batch_union(parts)
        if cuts:
            guard = batch_diff(guard, cuts)

        # 5. CRISP UNINTERRUPTED CENTRAL STEPPED DIAMOND BEZEL + 4-FACET PYRAMID GEM + TOP APEX STUD
        #    Added cleanly PROUD on BOTH Front (-Y) and Reverse (+Y) so nothing ever cuts across the diamond!
        gem_parts: List[mf.Manifold] = []
        gem_cuts: List[mf.Manifold] = []
        z_gem = 83.5
        bezel_s = 30.8   # Bold clean stepped outer diamond bezel frame (apothem=15.4, corner=21.78 mm)!
        gem_s = 21.0     # Crisp inner 4-facet Anemo diamond gem (apothem=10.5 <= moat inner 10.6 mm!)

        for sign in (-1.0, 1.0):
            # Stepped beveled outer diamond frame (mitered 4-sided diamond border!)
            bez_outer = mf.Manifold.cube([bezel_s, 9.6, bezel_s], center=True).rotate([0.0, 45.0, 0.0])
            bez_outer = bez_outer.translate([0.0, sign * 16.4, z_gem])
            gem_parts.append(bez_outer)

            # Crisp recessed paint-border moat separating outer gold bezel from inner Anemo diamond gem!
            m_out = 12.8
            m_in = 10.6
            outer_sq = mf.CrossSection([[(m_out, m_out), (-m_out, m_out), (-m_out, -m_out), (m_out, -m_out)]])
            inner_sq = mf.CrossSection([[(m_in, m_in), (-m_in, m_in), (-m_in, -m_in), (m_in, -m_in)]])
            moat = (
                mf.Manifold.extrude(outer_sq - inner_sq, 3.6)
                .translate([0.0, 0.0, -1.8])
                .rotate([90.0, 0.0, 0.0])
                .rotate([0.0, 45.0, 0.0])
                .translate([0.0, sign * 20.6, z_gem])
            )
            gem_cuts.append(moat)

            # Crisp 4-Faced Square-Pyramid Central Gem rising sharply proud (`+` cross facets!)
            hs = 0.5 * gem_s * math.sqrt(2.0)  # Corner-to-center radius of 45°-rotated square!
            y0 = sign * 19.2
            y1 = sign * 26.8
            base_ring = np.array([
                [ hs, y0,  0.0],
                [ 0.0, y0,  hs],
                [-hs, y0,  0.0],
                [ 0.0, y0, -hs],
            ], dtype=np.float64)
            apex_ring = np.array([
                [ 0.35, y1,  0.0],
                [ 0.0,  y1,  0.35],
                [-0.35, y1,  0.0],
                [ 0.0,  y1, -0.35],
            ], dtype=np.float64)
            pyr = loft_rings_manifold([apex_ring, base_ring] if sign < 0 else [base_ring, apex_ring], cap_start=True, cap_end=True)
            gem_parts.append(pyr.translate([0.0, 0.0, z_gem]))

            # Subtle crisp '+' cross-facet hairline groove right along the 4 gem quadrant seams (matches reference!)
            # Actually the 4-faced pyramid edges ALREADY form a razor-crisp '+' vertical & horizontal facet cross
            # because base_ring corners lie at (±hs, 0) and (0, ±hs)!!

            # Top Apex Miniature Crown Diamond Stud perched cleanly at (X=0, Z=109.5) above the chevron peak!
            top_dia = [
                ( 0.0, 114.6),
                ( 5.8, 109.6),
                ( 0.0, 104.6),
                (-5.8, 109.6),
            ]
            gem_parts.append(_smooth_airfoil_plate_xz(
                top_dia, half_y_core=3.6, half_y_edge=0.7, bevel_mm=2.8,
                dome_power=0.80, y_center=sign * 19.6, grid_step_mm=0.45,
            ))

        guard = batch_union([guard] + gem_parts)
        guard = batch_diff(guard, gem_cuts)
        return guard

    parts: List[mf.Manifold] = []

    # Core structural hub bridging ricasso (Z=50) to grip (Z=120)
    hub_rz = [
        (22.0, 50.0),
        (24.5, 58.0),
        (23.5, 66.0),
        (25.0, 74.0),
        (24.5, 96.0),
        (22.0, 108.0),
        (18.5, 118.0),
        (14.5, 126.0),
    ]
    hub = _revolve_profile_rz(hub_rz, segs=48).scale([1.05, 0.84, 1.0])
    parts.append(hub)

    # Molded stepped collar bands wrapping the gem block (tilted +11 deg around Y to match ref_02!)
    for z_band, r_band, h_band in [(64.0, 27.5, 8.5), (105.0, 27.0, 9.0)]:
        band = mf.Manifold.cylinder(h_band, r_band, r_band * 0.94, circular_segments=48, center=True)
        band = band.scale([1.14, 0.80, 1.0]).rotate([0.0, -12.0, 0.0]).translate([2.0, 0.0, z_band])
        parts.append(band)

    # Faceted Square-Pyramid Gem Block & Bezel on BOTH front (-Y) and back (+Y)!
    # Positioned right at (X=0, Z=84.5 mm), rotated 45 deg as a crisp heraldic diamond/square pyramid!
    bezel_w = 30.0 if cfg.version >= 2 else 27.5
    gem_w = 24.8 if cfg.version >= 2 else 22.0
    for sign in (-1.0, 1.0):
        # Stepped outer bezel pad
        bez = mf.Manifold.cube([bezel_w, 8.2, bezel_w], center=True).rotate([0.0, 45.0, 0.0])
        bez = bez.translate([0.0, sign * 15.6, 84.5])
        parts.append(bez)

        # Crisp 4-faced square pyramid rising cleanly proud of the bezel!
        hs = 0.5 * gem_w
        y0 = sign * 18.2
        y1 = sign * (27.6 if cfg.version >= 2 else 25.8)  # Razor-sharp 9.4 mm proud pyramidal apex!
        base_ring = np.array([
            [ hs, y0,  0.0],
            [ 0.0, y0,  hs],
            [-hs, y0,  0.0],
            [ 0.0, y0, -hs],
        ], dtype=np.float64)
        apex_ring = np.array([
            [ 0.35, y1,  0.0],
            [ 0.0,  y1,  0.35],
            [-0.35, y1,  0.0],
            [ 0.0,  y1, -0.35],
        ], dtype=np.float64)
        if sign < 0:
            pyr = loft_rings_manifold([apex_ring, base_ring], cap_start=True, cap_end=True)
        else:
            pyr = loft_rings_manifold([base_ring, apex_ring], cap_start=True, cap_end=True)
        parts.append(pyr.translate([0.0, 0.0, 84.5]))

    def _guard_spur(poly_xz: Sequence[Tuple[float, float]], hc: float, he: float, bev: float) -> mf.Manifold:
        if cfg.version >= 2:
            return _smooth_airfoil_plate_xz(poly_xz, half_y_core=hc, half_y_edge=he, bevel_mm=bev * 1.45, dome_power=0.72, grid_step_mm=0.80)
        return _beveled_plate_xz(poly_xz, half_y_core=hc, half_y_edge=he, bevel_inset_mm=bev)

    # Swept Left-Side (-X) Upper Wing-Ear Spur (exact measured peak: x=-49.7, z=106.5 mm!)
    upper_ear_poly = [
        (-10.0, 125.0),
        (-22.0, 117.5),
        (-36.5, 111.5),
        (-52.0, 107.0),  # Wider, razor-sharp swept quillon horn tip!
        (-42.0,  95.5),
        (-27.0,  90.5),
        (-10.0,  92.0),
    ] if cfg.version >= 4 else [
        (-10.0, 118.0),
        (-25.0, 111.0),
        (-39.0, 108.5),
        (-49.5, 106.5),
        (-41.0,  96.0),
        (-27.0,  91.0),
        (-10.0,  92.0),
    ]
    parts.append(_guard_spur(upper_ear_poly, 14.0, 2.0, 6.4))

    # Swept Left-Side (-X) Lower Wing-Ear Spur (exact measured peak: x=-39.7, z=82 mm!)
    lower_ear_poly = [
        (-12.0,  91.5),
        (-28.5,  86.8),
        (-42.0,  81.5),  # Sharper wider lower swept spur tip!
        (-32.0,  71.5),
        (-18.0,  66.5),
        (-10.0,  71.0),
    ] if cfg.version >= 4 else [
        (-12.0,  91.0),
        (-28.0,  86.5),
        (-39.5,  82.0),
        (-31.5,  72.0),
        (-18.0,  67.0),
        (-10.0,  71.0),
    ]
    parts.append(_guard_spur(lower_ear_poly, 12.4, 1.9, 5.4))

    # Turned Spine-Side Pin Boss / Cap tucked at (-24, z=61 mm) — exact iconic Favonius collar detail!
    pin_cap = _revolve_profile_rz(
        [(6.5, 0.0), (8.4, 2.0), (8.4, 6.0), (6.4, 8.5), (7.6, 14.0), (5.5, 16.0)], segs=32
    ).rotate([0.0, 22.0, 0.0]).translate([-23.5, 0.0, 52.0])
    parts.append(pin_cap)

    # Right-Side (+X) Flared Lower Collar Spurs (exact measured peaks: (+40.8, 71.5) & (+52.7, 93)!)
    right_lower_spur = [
        ( 10.0,  88.0),
        ( 26.0,  82.0),
        ( 40.8,  71.5),
        ( 33.0,  62.0),
        ( 16.0,  56.0),
        (  8.0,  64.0),
    ]
    parts.append(_guard_spur(right_lower_spur, 12.8, 2.2, 5.5))

    right_upper_flare = [
        ( 10.0, 114.0),
        ( 26.0, 108.0),
        ( 38.0,  96.0),
        ( 34.0,  82.0),
        ( 18.0,  78.0),
        (  8.0,  90.0),
    ] if cfg.version >= 8 else ([
        ( 10.0, 118.0),
        ( 36.0, 112.0),
        ( 56.0, 108.0),
        ( 52.5,  93.0),
        ( 44.0,  80.0),
        ( 20.0,  78.0),
        (  8.0,  90.0),
    ] if cfg.version >= 3 else [
        ( 10.0, 114.0),
        ( 32.0, 106.0),
        ( 52.5,  93.0),
        ( 44.0,  80.0),
        ( 20.0,  78.0),
        (  8.0,  90.0),
    ])
    parts.append(_guard_spur(right_upper_flare, 13.5 if cfg.version >= 8 else 15.5, 2.5, 6.2 if cfg.version >= 8 else 6.8))

    collar = batch_union(parts)

    # Cut crisp recessed paint-border moat around the square-pyramid gem bezel on both ±Y faces!
    moats: List[mf.Manifold] = []
    m_out = 13.8 if cfg.version >= 2 else 12.2
    m_in = 11.8 if cfg.version >= 2 else 10.6
    m_dep = 3.2 if cfg.version >= 2 else 2.4
    for sign in (-1.0, 1.0):
        outer_sq = mf.CrossSection([[(m_out, m_out), (-m_out, m_out), (-m_out, -m_out), (m_out, -m_out)]])
        inner_sq = mf.CrossSection([[(m_in, m_in), (-m_in, m_in), (-m_in, -m_in), (m_in, -m_in)]])
        ring_cs = outer_sq - inner_sq
        moat = (
            mf.Manifold.extrude(ring_cs, m_dep)
            .translate([0.0, 0.0, -0.5 * m_dep])
            .rotate([90.0, 0.0, 0.0])
            .rotate([0.0, 45.0, 0.0])
            .translate([0.0, sign * 18.8, 84.5])
        )
        moats.append(moat)
    collar = batch_diff(collar, moats)
    return collar


# ==============================================================================
# 3. TAPERED DIAMOND-LACED GRIP + LATHE-TURNED BOLSTER COLLAR (PARAMETRIC CAD)
# ==============================================================================
def build_grip_and_bolster(cfg: FavoniusConfig) -> mf.Manifold:
    """
    Build the ergonomic tapered grip (`Z_hilt = 112 .. 278 mm`) with double-helical
    criss-cross diamond X-lacing bands + crisp paint grooves, topped by the stepped
    lathe-turned bolster collar (`Z_hilt = 272 .. 336 mm`) cradling the Eagle Head!
    """
    # 1. Core tapered grip cylinder
    grip_rz = [
        (cfg.grip_r_bot_mm + 1.0, cfg.grip_z_bot_mm - 6.0),
        (cfg.grip_r_bot_mm,       cfg.grip_z_bot_mm),
        (0.5 * (cfg.grip_r_bot_mm + cfg.grip_r_top_mm), 0.5 * (cfg.grip_z_bot_mm + cfg.grip_z_top_mm)),
        (cfg.grip_r_top_mm,       cfg.grip_z_top_mm),
        (cfg.grip_r_top_mm + 0.8, cfg.grip_z_top_mm + 4.0),
    ]
    grip = _revolve_profile_rz(grip_rz, segs=64)

    # 2. Double-helical raised diamond X-lacing straps + crisp V-grooves wrapping 360° around grip!
    #    In R09 (slim crisp guard top!), extend diamond lacing cleanly down to Z = 112 mm right behind the finial!
    straps: List[mf.Manifold] = []
    grooves: List[mf.Manifold] = []
    z_l0 = 112.0 if cfg.version >= 9 else (126.0 if cfg.version >= 7 else 152.0)
    z_l1 = 268.0
    n_starts = 4          # 4-start helix in each direction -> clean diamond lattice!
    twist_turns = 0.96 if cfg.version >= 9 else (0.88 if cfg.version >= 7 else 0.72)
    n_pts = 44

    for handed in (-1.0, 1.0):
        for k in range(n_starts):
            phi0 = (2.0 * math.pi * k) / n_starts
            ts = np.linspace(0.0, 1.0, n_pts)
            zs = z_l0 + (z_l1 - z_l0) * ts
            rs = cfg.grip_r_bot_mm + (cfg.grip_r_top_mm - cfg.grip_r_bot_mm) * ((zs - cfg.grip_z_bot_mm) / (cfg.grip_z_top_mm - cfg.grip_z_bot_mm))
            phis = phi0 + handed * (2.0 * math.pi * twist_turns) * ts

            # Sweep cylindrical-radial cross-section along helix
            rings_s: List[np.ndarray] = []
            rings_g: List[np.ndarray] = []
            ang_p = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
            for i in range(n_pts):
                cp, sp = math.cos(phis[i]), math.sin(phis[i])
                radial = np.array([cp, sp, 0.0])
                # Tangent along helix
                if i < n_pts - 1:
                    dphi = phis[i + 1] - phis[i]
                    dz = zs[i + 1] - zs[i]
                else:
                    dphi = phis[i] - phis[i - 1]
                    dz = zs[i] - zs[i - 1]
                tang = np.array([-sp * rs[i] * dphi, cp * rs[i] * dphi, dz])
                tang /= max(1e-6, np.linalg.norm(tang))
                binorm = np.cross(tang, radial)
                binorm /= max(1e-6, np.linalg.norm(binorm))

                p_surf = np.array([rs[i] * cp, rs[i] * sp, zs[i]])
                if cfg.version >= 2:
                    # Bold collector-grade raised flat-beveled diamond straps (+1.55 mm proud, 3.0 mm wide)
                    # + deep crisp paint-border V-grooves (-1.05 mm) so grip lacing pops sharply!
                    rs_ring = p_surf[None, :] + (np.cos(ang_p)[:, None] * 1.50) * binorm[None, :] + (np.sin(ang_p)[:, None] * 1.45 + 0.50) * radial[None, :]
                    rg_ring = p_surf[None, :] + (np.cos(ang_p)[:, None] * 2.40) * binorm[None, :] + (np.sin(ang_p)[:, None] * 1.15 - 0.30) * radial[None, :]
                else:
                    rs_ring = p_surf[None, :] + (np.cos(ang_p)[:, None] * 1.25) * binorm[None, :] + (np.sin(ang_p)[:, None] * 1.15 + 0.35) * radial[None, :]
                    rg_ring = p_surf[None, :] + (np.cos(ang_p)[:, None] * 1.95) * binorm[None, :] + (np.sin(ang_p)[:, None] * 0.75 - 0.15) * radial[None, :]
                rings_s.append(rs_ring)
                rings_g.append(rg_ring)

            straps.append(loft_rings_manifold(rings_s, cap_start=True, cap_end=True))
            grooves.append(loft_rings_manifold(rings_g, cap_start=True, cap_end=True))

    grip = batch_diff(grip, grooves)
    grip = batch_union([grip] + straps)

    # 3. Lathe-Turned Multi-Stepped Bolster Collar & Chalice Cup (`Z_hilt = 272 .. 338 mm`)
    if cfg.version >= 7:
        # R07 Clean Chalice Under-Dock: Bolster ring peaks at R=20.4 mm at Z=330.5 (clean step BELOW
        # the eagle's R=22.3..26.2 mm lower scalloped feathers!) then tapers cleanly inward inside the
        # eagle neck (R=18.5 mm at Z=336..342) so EVERY single lower feather all around 360° hangs
        # cleanly OVER the bolster ring with ZERO mesh-through-mesh clipping!
        bolster_rz = [
            (cfg.grip_r_top_mm - 0.5, 270.0),
            (cfg.grip_r_top_mm + 0.3, 274.0),
            (13.2, 275.5),  # Crisp lower shadow groove right below bolster flange
            (21.6, 278.5),  # Bold razor-crisp flared collar flange
            (21.8, 283.5),
            (16.0, 286.5),
            (13.4, 289.0),  # Deep crisp undercut neck waist
            (13.0, 295.0),
            (13.6, 300.0),
            (18.2, 302.0),  # Sharp mid lathe bead ring
            (18.5, 305.5),
            (17.2, 307.8),
            (13.6, 309.8),  # Crisp upper throat undercut
            (14.0, 316.0),
            (16.6, 321.5),
            (19.2, 326.5),
            (20.4, 330.2),  # Crisp turned ring lip RIGHT UNDER the eagle's overhanging scalloped feathers!
            (19.6, 332.0),  # Tucks cleanly inside the feather skirt (NEVER clips through feathers!)
            (18.0, 336.5),
            (16.5, 342.0),  # Solid inner core anchoring 12 mm deep inside the eagle neck!
        ]
    elif cfg.version >= 2:
        bolster_rz = [
            (cfg.grip_r_top_mm - 0.5, 270.0),
            (cfg.grip_r_top_mm + 0.3, 274.0),
            (13.0, 275.5),  # Crisp lower shadow groove right below bolster flange!
            (21.6, 278.5),  # Bold razor-crisp flared collar flange
            (21.8, 283.5),
            (16.0, 286.5),
            (13.2, 289.0),  # Deep crisp undercut neck waist
            (12.8, 295.0),
            (13.4, 300.0),
            (18.2, 302.0),  # Sharp mid lathe bead ring!
            (18.5, 305.5),
            (17.2, 307.8),
            (13.4, 309.8),  # Crisp upper throat undercut!
            (13.8, 316.0),
            (16.6, 321.5),
            (20.0, 327.0),
            (23.0, 333.0),  # Flared chalice lip receiving eagle scalloped neck!
            (23.2, 336.5),
            (20.8, 340.0),
        ]
    else:
        bolster_rz = [
            (cfg.grip_r_top_mm - 0.5, 270.0),
            (cfg.grip_r_top_mm + 0.5, 274.5),
            (18.5, 277.0),
            (21.2, 280.5),
            (21.0, 284.5),
            (17.5, 287.5),
            (14.5, 290.0),
            (13.8, 295.0),
            (14.2, 300.0),
            (17.2, 302.5),
            (17.6, 305.5),
            (16.8, 308.0),
            (14.6, 310.5),
            (14.8, 316.0),
            (16.8, 321.0),
            (19.6, 326.5),
            (22.4, 332.5),
            (22.8, 336.5),
            (21.0, 340.0),
        ]
    bolster = _revolve_profile_rz(bolster_rz, segs=72)
    return batch_union([grip, bolster])


# ==============================================================================
# 4. ERGONOMIC SWEEPING 3-TIP CRESCENT WING-PLUME FIN (PARAMETRIC CAD)
# ==============================================================================
def build_crescent_plume_fin(cfg: FavoniusConfig) -> mf.Manifold:
    """
    Build the iconic Favonius sweeping 3-tip crescent wing-plume fin (`Z_hilt = 120 .. 374 mm`):
      - Silhouette matches the EXACT measured 3 sharp left plume tips from `concept_02`:
          * Tip 1 (lowest):  (-41.2, 262.5)
          * Tip 2 (middle):  (-53.4, 313.0)
          * Tip 3 (tallest): (-49.0, 373.0)
        and the grand sweeping right outer arc (`x = +87.4` at `z=184` -> `+69.3` at `z=260` ->
        `+43.1` at `z=290` -> curving smoothly behind the bolster to Tip 3!).
      - Ergonomic 3D Y-Bow: Curves gracefully BEHIND the grip (`+Y ≈ +26..+32 mm` across the palm
        zone `z=160..275`) so a real adult cosplayer's fingers wrap cleanly around the laced grip!
      - Rock-Solid Dual Structural Anchoring:
          1. Wide lower-right fusion directly into the rear rim of the 3D Falcon Wing Cup (`z=120..235`)
          2. Sculpted upper bridge arm seamlessly welding into the rear (`+Y`) of the bolster (`z=288..336`,
             safely ABOVE the hand grip!).
    """
    if cfg.version >= 7:
        # R07: Ergonomic Wide-Bowed 3-Tip Rear Crescent Wing!
        #   - Connects solidly to pushed-out Falcon Wing outer rim (X=+62..+110, Z=125..240)
        #   - Bows generously BEHIND the adult hand to Y_center=+50.5 mm (Y_inner >= +45.5 mm ->
        #     31.5+ mm clear open finger-wrap gap behind the Ø27.6 mm handle!)
        #   - Bridges solidly into the rear of the lathe bolster ABOVE the hand (Z=288..332 mm)
        outer_poly = [
            # Lower-right wing-cup anchor root (matches pushed-out ergonomic wing!)
            ( 62.0, 126.0),
            ( 84.0, 138.0),
            ( 99.0, 156.0),
            (108.5, 176.0),
            (110.5, 192.0),
            (106.0, 214.0),
            (101.0, 232.0),
            ( 94.0, 248.0),
            ( 85.0, 262.0),
            ( 74.0, 275.0),
            ( 61.0, 287.0),
            ( 46.0, 298.0),
            ( 30.0, 309.0),
            ( 15.0, 320.0),
            (  0.0, 332.0),
            (-16.0, 345.0),
            (-32.0, 359.0),
            (-48.6, 372.5),  # TIP 3 (exact iconic Favonius peak!)
            (-47.0, 362.0),
            (-45.2, 352.0),
            (-42.5, 344.0),
            (-39.2, 335.0),
            (-35.2, 326.0),
            (-30.5, 318.0),
            (-24.5, 308.5),
            (-38.0, 310.2),
            (-52.5, 312.5),  # TIP 2 (bold middle barb!)
            (-46.5, 301.0),
            (-40.5, 291.0),
            (-34.5, 282.0),
            (-28.5, 273.5),
            (-20.8, 260.0),
            (-32.5, 260.8),
            (-40.6, 261.5),  # TIP 1 (lower barb — starts safely at top of hand zone!)
            (-28.0, 252.0),
            (-10.0, 250.0),  # Clean arched underside sweeping UP & OVER the open grip palm zone!
            ( 14.0, 245.0),
            ( 36.0, 232.0),
            ( 52.0, 210.0),
            ( 58.0, 182.0),
            ( 56.0, 150.0),
        ]

        # Wide ergonomic Y-bow:
        #   - Anchors at Y=+14 mm along outer knuckle rim (X >= +78 mm) into the sculpted wing core
        #   - Bows cleanly out to Y=+50.5 mm across the entire open hand/finger zone (X <= +54 mm)
        #     so Y_inner >= +45.5 mm (0.0000 mm^3 clash with adult gloved hand envelope!)
        def bow_y_v7(x: np.ndarray, z: np.ndarray) -> np.ndarray:
            t_hand = np.clip((88.0 - x) / 36.0, 0.0, 1.0)
            s_hand = t_hand * t_hand * (3.0 - 2.0 * t_hand)
            # Gently pull upper-most plume tips above the hand (z > 315) slightly closer (+38 mm) for sleek balance
            t_top = np.clip((z - 315.0) / 60.0, 0.0, 1.0)
            s_top = t_top * t_top * (3.0 - 2.0 * t_top)
            return 14.0 + (cfg.crescent_y_offset_mm - 14.0) * s_hand - 11.0 * s_top

        def feather_flow_v7(x: np.ndarray, z: np.ndarray, d_edge: np.ndarray) -> np.ndarray:
            ang = np.arctan2(z - 165.0, 78.0 - x)
            return 0.85 * np.cos(ang * 14.0) * np.clip(d_edge / 10.0, 0.0, 1.0)

        fin = _smooth_airfoil_plate_xz(
            outer_poly,
            half_y_core=cfg.crescent_half_thick_mm,
            half_y_edge=1.05,
            bevel_mm=16.0,
            dome_power=0.62,
            y_center=0.0,
            bow_y_fn=bow_y_v7,
            sculpt_relief_fn=feather_flow_v7,
            grid_step_mm=1.0,
        )

        # Robust sculpted rear structural bridge connecting rear (+Y) of lathe bolster (`z=288..330`,
        # strictly ABOVE the hand grip!) straight back into the bowed crescent wing (`Y=+48 mm`)!
        bridge_rings = []
        ang = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
        for y_pos, rx, rz in [(4.0, 11.5, 19.0), (24.0, 9.5, 15.5), (49.5, 11.5, 18.0)]:
            ring = np.stack([rx * np.cos(ang), np.full_like(ang, y_pos), 309.0 + rz * np.sin(ang)], axis=-1)
            bridge_rings.append(ring)
        bridge = loft_rings_manifold(bridge_rings, cap_start=True, cap_end=True)

        # Raised feather spine ribs sweeping across both faces of the bowed crescent wing
        rib_parts: List[mf.Manifold] = []
        for ctrl, w0, h0 in [
            ([(86.0, 218.0), (50.0, 276.0), (2.0, 328.0), (-43.5, 368.5)], 3.8, 3.0),
            ([(76.0, 200.0), (32.0, 260.0), (-16.0, 294.0), (-48.5, 311.5)], 3.5, 2.7),
            ([(62.0, 185.0), (16.0, 246.0), (-14.0, 256.0), (-36.5, 260.5)], 3.0, 2.4),
        ]:
            c_xz = _eval_spline_curve(ctrl, n_samples=28)
            ts = np.linspace(0.0, 1.0, 28)
            hw = w0 * (1.0 - 0.65 * ts)
            hh = h0 * (1.0 - 0.55 * ts)
            by = bow_y_v7(c_xz[:, 0], c_xz[:, 1])
            for s_y in (-1.0, 1.0):
                pts3 = np.stack([c_xz[:, 0], by + s_y * (cfg.crescent_half_thick_mm - 0.5), c_xz[:, 1]], axis=-1)
                rib_parts.append(_sweep_3d_ribbon(pts3, hw, hh, normal_hint=np.array([0.0, s_y, 0.0]), n_profile=10, bevel_power=0.55))

        return batch_union([fin, bridge] + rib_parts)

    if cfg.version >= 4:
        # R04: Trims the last remaining tiny blue notch above Spike 2 (z=300..315) & tightens Spike 1 valley!
        outer_poly = [
            ( 40.0, 122.0),
            ( 63.0, 134.0),
            ( 77.0, 154.0),
            ( 86.0, 174.0),
            ( 87.4, 188.0),
            ( 83.8, 210.0),
            ( 83.0, 224.0),
            ( 79.4, 240.0),
            ( 74.8, 252.0),
            ( 69.2, 261.0),
            ( 61.5, 271.0),
            ( 53.5, 281.0),
            ( 42.5, 292.0),
            ( 31.4, 301.0),
            ( 20.8, 308.5),
            ( 13.0, 316.0),
            (  1.0, 327.0),
            (-12.0, 340.0),
            (-26.5, 355.0),
            (-40.5, 367.5),
            (-48.6, 372.5),  # TIP 3 (exact measured peak!)
            (-47.0, 362.0),
            (-45.2, 352.0),
            (-42.5, 344.0),
            (-39.2, 335.0),
            (-35.2, 326.0),
            (-30.5, 318.0),
            (-24.5, 308.5),  # Deeper clean valley below Tip 3 (kills the last blue triangle at ~75%!)
            (-38.0, 310.2),
            (-52.5, 312.5),  # TIP 2 (razor-sleek splayed barb!)
            (-46.5, 301.0),
            (-40.5, 291.0),
            (-34.5, 282.0),
            (-28.5, 273.5),
            (-20.8, 260.0),  # Deeper clean valley below Tip 2!
            (-32.5, 260.8),
            (-40.6, 261.5),  # TIP 1 (razor-sleek lowest barb!)
            (-32.5, 250.5),
            (-24.0, 240.5),
            (-15.5, 232.0),
            (  2.0, 210.0),
            ( 20.0, 182.0),
            ( 26.0, 148.0),
        ]
    elif cfg.version >= 3:
        # R03: Exact 0.37mm-measured contour INCLUDING the full Spike 3 underside belly
        # (-33.1@320 -> -38.6@332 -> -43.4@344 -> -46.4@356 -> -48.6@372.5!) — ZERO red notch, ZERO blue wedge!
        outer_poly = [
            # Lower-right wing-cup anchor root
            ( 40.0, 122.0),
            ( 63.0, 134.0),
            ( 77.0, 154.0),
            ( 86.0, 174.0),
            ( 87.4, 188.0),
            ( 83.8, 210.0),
            ( 83.0, 224.0),
            ( 79.4, 240.0),
            ( 74.8, 252.0),
            ( 69.2, 261.0),
            ( 61.5, 271.0),
            ( 53.5, 281.0),
            ( 42.5, 292.0),
            ( 31.4, 301.0),
            ( 20.8, 308.5),
            ( 13.0, 316.0),
            (  1.0, 327.0),
            (-12.0, 340.0),
            (-26.5, 355.0),
            (-40.5, 367.5),
            (-48.6, 372.5),  # TIP 3 (exact measured peak!)
            (-47.2, 362.0),
            (-45.8, 352.0),
            (-43.4, 344.0),
            (-40.2, 336.0),
            (-36.8, 328.0),
            (-33.1, 320.0),
            (-29.5, 315.5),  # Exact acute valley between Tip 3 and Tip 2!
            (-44.0, 314.0),
            (-52.7, 312.5),  # TIP 2 (exact measured peak!)
            (-47.5, 302.0),
            (-41.5, 291.0),
            (-35.5, 282.0),
            (-29.5, 274.0),
            (-22.4, 264.0),  # Exact acute valley between Tip 2 and Tip 1!
            (-34.0, 262.8),
            (-40.8, 261.5),  # TIP 1 (exact measured peak!)
            (-33.0, 251.0),
            (-24.5, 241.0),
            (-15.5, 232.0),
            (  2.0, 210.0),
            ( 20.0, 182.0),
            ( 26.0, 148.0),
        ]
    elif cfg.version >= 2:
        # EXACT 0.37mm-measured 3-spike crescent silhouette from concept_02 (kills ALL 3 blue excess triangles!)
        outer_poly = [
            # Lower-right wing-cup anchor root
            ( 40.0, 126.0),
            ( 63.0, 138.0),
            ( 77.0, 156.0),
            ( 85.8, 174.0),
            ( 87.2, 188.0),
            ( 83.6, 210.0),
            ( 82.8, 224.0),
            ( 79.2, 240.0),
            ( 74.5, 252.0),
            ( 68.8, 261.0),
            ( 60.5, 272.0),
            ( 52.8, 282.0),
            ( 41.8, 292.0),
            ( 30.8, 301.0),
            ( 20.5, 308.5),
            ( 12.5, 316.0),
            (  1.0, 327.0),
            (-12.0, 340.0),
            (-27.0, 355.0),
            (-40.5, 367.0),
            (-48.6, 372.5),  # TIP 3 (razor-sharp peak!)
            (-36.0, 344.0),
            (-29.5, 315.5),  # SHARP acute notch directly between Tip 3 and Tip 2!
            (-44.0, 314.0),
            (-52.7, 312.5),  # TIP 2 (razor-sharp boldest middle spike!)
            (-39.0, 290.0),
            (-29.0, 274.0),
            (-22.0, 263.5),  # SHARP acute notch directly between Tip 2 and Tip 1!
            (-33.5, 262.8),
            (-41.0, 262.0),  # TIP 1 (razor-sharp lowest spike!)
            (-28.0, 246.0),
            (-15.5, 232.0),
            (  2.0, 210.0),
            ( 20.0, 182.0),
            ( 26.0, 150.0),
        ]
    else:
        outer_poly = [
            # Lower-right wing-cup anchor root
            ( 42.0, 128.0),
            ( 64.0, 140.0),
            ( 78.5, 158.0),
            ( 86.0, 178.0),
            ( 86.8, 196.0),
            ( 83.5, 218.0),
            ( 78.5, 240.0),
            ( 70.0, 260.0),
            ( 58.0, 278.0),
            ( 43.0, 293.0),
            ( 26.0, 307.0),
            ( 12.0, 319.0),
            ( -4.0, 333.0),
            (-22.0, 350.0),
            (-38.0, 365.0),
            (-49.0, 373.5),
            (-42.5, 348.0),
            (-36.0, 328.0),
            (-31.5, 321.0),
            (-44.0, 317.5),
            (-53.4, 313.0),
            (-41.0, 294.0),
            (-30.5, 278.0),
            (-25.0, 271.5),
            (-34.5, 267.5),
            (-41.2, 262.5),
            (-26.0, 244.0),
            (-13.0, 228.0),
            (  6.0, 208.0),
            ( 22.0, 182.0),
            ( 28.0, 152.0),
        ]

    # Smooth 3D Y-bow function:
    def bow_y(x: np.ndarray, z: np.ndarray) -> np.ndarray:
        t_grip = np.clip((52.0 - x) / 48.0, 0.0, 1.0)
        s_grip = t_grip * t_grip * (3.0 - 2.0 * t_grip)
        t_top = np.clip((z - 300.0) / 80.0, 0.0, 1.0)
        s_top = t_top * t_top * (3.0 - 2.0 * t_top)
        return 10.5 + (cfg.crescent_y_offset_mm - 10.5) * s_grip - 8.5 * s_top

    if cfg.version >= 2:
        # Subtle sculpted feather-flow flutes & crowned airfoil spine (kills "flat slab" critique!)
        def feather_flow_relief(x: np.ndarray, z: np.ndarray, d_edge: np.ndarray) -> np.ndarray:
            # Radial feather flow lines sweeping from wing root (+55, 165) toward the 3 upper-left spikes!
            ang = np.arctan2(z - 165.0, 58.0 - x)
            flutes = 0.85 * np.cos(ang * 14.0) * np.clip(d_edge / 10.0, 0.0, 1.0)
            return flutes

        fin = _smooth_airfoil_plate_xz(
            outer_poly,
            half_y_core=cfg.crescent_half_thick_mm,
            half_y_edge=0.95,
            bevel_mm=16.0,
            dome_power=0.62,
            y_center=0.0,
            bow_y_fn=bow_y,
            sculpt_relief_fn=feather_flow_relief,
            grid_step_mm=0.95,
        )
    else:
        fin = _beveled_plate_xz(
            outer_poly,
            half_y_core=cfg.crescent_half_thick_mm,
            half_y_edge=1.15,
            bevel_inset_mm=6.0,
            y_center=0.0,
            bow_y_fn=bow_y,
        )

    # Add sculpted rear structural bridge gusset connecting rear (+Y) of bolster (`z=286..332`)
    # directly into the inner face of the crescent fin — rock-solid strength ABOVE the hand grip!
    bridge_pts = np.array([
        [0.0,  6.0, 308.0],
        [0.0, 16.0, 310.0],
        [0.0, 27.0, 312.0],
    ], dtype=np.float64)
    # Use a tapered elliptical strut cleanly hidden behind the bolster in 0° front view!
    bridge_rings = []
    ang = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    for y_pos, rx, rz in [(4.0, 11.5, 19.0), (14.0, 9.5, 16.0), (26.5, 11.0, 18.0)]:
        ring = np.stack([rx * np.cos(ang), np.full_like(ang, y_pos), 308.0 + rz * np.sin(ang)], axis=-1)
        bridge_rings.append(ring)
    bridge = loft_rings_manifold(bridge_rings, cap_start=True, cap_end=True)

    # Also add sleek decorative raised plume spine ribs along the 3 sweeping tips on BOTH sides of the fin
    # for crisp paint-read shading & layered 3D volume in the 90° side profile!
    rib_parts: List[mf.Manifold] = []
    rib_specs = [
        ([(64.0, 218.0), (34.0, 274.0), (-6.0, 326.0), (-43.5, 368.5)], 3.8, 3.2),
        ([(54.0, 198.0), (16.0, 258.0), (-20.0, 294.0), (-48.5, 311.5)], 3.5, 2.9),
        ([(38.0, 178.0), ( 4.0, 224.0), (-16.0, 247.0), (-36.5, 260.5)], 3.2, 2.6),
    ] if cfg.version >= 3 else [
        ([(62.0, 222.0), (32.0, 275.0), (-8.0, 326.0), (-42.0, 366.0)], 2.6, 1.8),
        ([(52.0, 200.0), (14.0, 260.0), (-22.0, 295.0), (-47.0, 311.5)], 2.6, 1.8),
        ([(36.0, 180.0), ( 4.0, 224.0), (-18.0, 248.0), (-35.5, 261.0)], 2.6, 1.8),
    ]
    for ctrl, w0, h0 in rib_specs:
        c_xz = _eval_spline_curve(ctrl, n_samples=28)
        ts = np.linspace(0.0, 1.0, 28)
        hw = w0 * (1.0 - 0.65 * ts)
        hh = h0 * (1.0 - 0.55 * ts)
        by = bow_y(c_xz[:, 0], c_xz[:, 1])
        for s_y in (-1.0, 1.0):
            pts3 = np.stack([c_xz[:, 0], by + s_y * (cfg.crescent_half_thick_mm - 0.5), c_xz[:, 1]], axis=-1)
            rib_parts.append(_sweep_3d_ribbon(pts3, hw, hh, normal_hint=np.array([0.0, s_y, 0.0]), n_profile=10, bevel_power=0.55))

    return batch_union([fin, bridge] + rib_parts)


# ==============================================================================
# 4B. R08 UNIFIED CONTINUOUS CURVED WING BASKET (ZERO STONE, ZERO GAP, SEAMLESS ROOTS)
# ==============================================================================
def _r_fist_envelope(theta_rad: np.ndarray) -> np.ndarray:
    """Exact outer polar radius of the 95th-percentile Adult Gloved Fist Envelope in XY."""
    ct = np.cos(theta_rad)
    st = np.sin(theta_rad)
    rx = np.where(ct >= 0.0, 44.5, 36.0)
    ry = 41.0
    return 1.0 / np.sqrt((ct / rx) ** 2 + (st / ry) ** 2)


def _r_mid_wing_basket(theta_deg: np.ndarray, z: np.ndarray, z_collar_bot: float = 78.0, flush_chevron: bool = False) -> np.ndarray:
    """
    Master C2-smooth cylindrical/helical centerline surface R_mid(theta_deg, z) of the ONE
    continuous Favonius curved wing basket wrapping ~220 deg around the handle:
      - Hand zone (`z in [126, 270]`): R_mid >= R_fist(theta) + 10.2 mm so even with a sleek
        10-12 mm curved shell + inner feather relief, R_inner >= R_fist + 3.8 mm (0.0000 mm^3 clash!).
      - Lower collar merge (`z in [z_collar_bot, 126]`, strictly BELOW the pinky!):
          * In R10 (`flush_chevron=True`): hugs the FULL span of the right upper chevron wing-arm
            (R_collar = 45.5 mm at theta=0° right atop the outer chevron tip X=+50.5 mm, tapering
            smoothly inward around |theta| into the guard hub!) so there is ZERO V-shaped air gap
            between the crossguard and the feathered wing!
      - Upper bolster sweep (`z in [272, 336]`, strictly ABOVE the hand!): gently curves inward
        behind the bolster (`theta ~ 88 deg`) for a clean tucked structural anchor while flaring
        proudly outward along the 3 left primary tips (`theta > 125 deg`)!
    """
    th = np.deg2rad(theta_deg)
    r_fist = _r_fist_envelope(th)

    # Generous hand-zone centerline radius:
    w_knuckle = np.exp(-((theta_deg - 6.0) / 28.0) ** 2)
    t_left = np.clip((theta_deg - 108.0) / 44.0, 0.0, 1.0)
    s_left = t_left * t_left * (3.0 - 2.0 * t_left)
    r_hand = r_fist + 10.5 + 6.5 * w_knuckle + 11.5 * s_left

    # Smooth C2 quintic inward sweep into right guard collar strictly below pinky (z < 126 mm)
    span_bot = max(18.0, 126.0 - z_collar_bot)
    t_bot = np.clip((126.0 - z) / span_bot, 0.0, 1.0)
    s_bot = (t_bot ** 3) * (10.0 - 15.0 * t_bot + 6.0 * (t_bot ** 2))
    if flush_chevron:
        # Rests directly atop the FULL length of the right upper chevron (X up to +50 mm at theta=0!)
        # while curving gracefully into the guard collar around front/back |theta|!
        w_chev = np.exp(-((theta_deg - 0.0) / 36.0) ** 2)
        r_collar = 24.0 + 22.0 * w_chev
    else:
        r_collar = 19.5 + 2.5 * np.sin(np.clip(th, -1.2, 1.2)) ** 2
    r_val = r_hand * (1.0 - s_bot) + r_collar * s_bot

    # Gentle graceful upper-rear tuck toward the bolster strictly ABOVE the hand (z > 272 mm)
    t_top = np.clip((z - 272.0) / 54.0, 0.0, 1.0)
    s_top = t_top * t_top * (3.0 - 2.0 * t_top)
    w_bol = np.exp(-((theta_deg - 86.0) / 30.0) ** 2)
    r_val = r_val - 14.5 * s_top * w_bol

    return r_val


def _smooth_curved_shell_th_z(
    poly_th_z: Sequence[Tuple[float, float]],
    half_t_core: float,
    half_t_edge: float,
    bevel_mm: float = 15.0,
    dome_power: float = 0.62,
    outer_relief_fn=None,
    grid_step_mm: float = 1.0,
    z_collar_bot: float = 78.0,
    flush_chevron: bool = False,
) -> mf.Manifold:
    """
    Build ONE liquid-smooth C2-airfoil curved shell directly in cylindrical `(theta_deg, z_mm)`
    space and diffeomorphically map it onto `R_mid(theta_deg, z) + t_local`:
      - Isotropic real-mm bevels (scales theta_rad by R_ref=52 mm before EDT)
      - Sleek continuous ~10-12 mm curved wall (ZERO 50 mm solid stone!)
      - Guaranteed orientation-preserving closed 0/0/0/1 watertight manifold!
    """
    import cv2

    R_REF = 52.0
    pts_th = np.asarray(poly_th_z, dtype=np.float64)
    # Convert (theta_deg, z) -> (u_mm = theta_rad * R_REF, z_mm)
    pts_uz = np.stack([np.deg2rad(pts_th[:, 0]) * R_REF, pts_th[:, 1]], axis=-1)
    area2 = np.sum(pts_uz[:, 0] * np.roll(pts_uz[:, 1], -1) - np.roll(pts_uz[:, 0], -1) * pts_uz[:, 1])
    if area2 < 0:
        pts_uz = pts_uz[::-1]

    cs_outer = mf.CrossSection([pts_uz.tolist()])
    # Extrude thin slab along +Z_ext in [-half_t_edge, +half_t_edge], where:
    #   x_local = u_mm, y_local = z_mm, z_local = t_local (radial offset!)
    # Note: Verify handedness of mapping (u, z, t) -> ((R+t)*cos(u/R), (R+t)*sin(u/R), z):
    #   dP/du = (-sin, cos, 0), dP/dz = (0, 0, 1), dP/dt = (cos, sin, 0)
    #   det([dP/du, dP/dz, dP/dt]) = (-sin, cos, 0) x (0, 0, 1) . (cos, sin, 0) = (cos, sin, 0).(cos, sin, 0) = +1 > 0!!
    #   STRICTLY ORIENTATION-PRESERVING (+1 Jacobian determinant everywhere)!
    base_slab = mf.Manifold.extrude(cs_outer, 2.0 * half_t_edge).translate([0.0, 0.0, -half_t_edge])
    mesh = base_slab.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int32)
    v_sub, f_sub = trimesh.remesh.subdivide_to_size(v, f, max_edge=max(1.5, grid_step_mm * 2.1), max_iter=8)
    v_sub = np.array(v_sub, dtype=np.float64, copy=True)

    # High-res 2D EDT in real isotropic mm over (u_mm, z_mm)
    pad_mm = 6.0
    u0, u1 = float(pts_uz[:, 0].min()) - pad_mm, float(pts_uz[:, 0].max()) + pad_mm
    z0, z1 = float(pts_uz[:, 1].min()) - pad_mm, float(pts_uz[:, 1].max()) + pad_mm
    nu = max(32, int(math.ceil((u1 - u0) / grid_step_mm)) + 2)
    nz = max(32, int(math.ceil((z1 - z0) / grid_step_mm)) + 2)

    poly_px = np.stack([(pts_uz[:, 0] - u0) / grid_step_mm, (pts_uz[:, 1] - z0) / grid_step_mm], axis=-1).round().astype(np.int32)
    mask = np.zeros((nz, nu), dtype=np.uint8)
    cv2.fillPoly(mask, [poly_px], 255)
    edt_mm = cv2.distanceTransform(mask, cv2.DIST_L2, 5) * grid_step_mm
    edt_mm = cv2.GaussianBlur(edt_mm, (0, 0), sigmaX=max(1.0, 1.8 / grid_step_mm))

    gu = np.clip((v_sub[:, 0] - u0) / grid_step_mm, 0.0, nu - 1.001)
    gz = np.clip((v_sub[:, 1] - z0) / grid_step_mm, 0.0, nz - 1.001)
    iu = np.floor(gu).astype(np.int32)
    iz = np.floor(gz).astype(np.int32)
    fu = gu - iu
    fz = gz - iz
    d_val = (
        edt_mm[iz, iu] * (1.0 - fu) * (1.0 - fz)
        + edt_mm[iz, iu + 1] * fu * (1.0 - fz)
        + edt_mm[iz + 1, iu] * (1.0 - fu) * fz
        + edt_mm[iz + 1, iu + 1] * fu * fz
    )

    u_ed = np.clip(d_val / max(1e-4, bevel_mm), 0.0, 1.0)
    dome = np.power(np.clip(1.0 - (1.0 - u_ed) ** 2, 0.0, 1.0), dome_power)
    edge_w = np.clip((d_val - 0.15) / 0.65, 0.0, 1.0)
    edge_w = edge_w * edge_w * (3.0 - 2.0 * edge_w)

    th_rad = v_sub[:, 0] / R_REF
    th_deg = np.rad2deg(th_rad)
    z_val = v_sub[:, 1]
    t_norm = np.clip(v_sub[:, 2] / max(1e-5, half_t_edge), -1.0, 1.0)

    # Outer convex side (+t) gets smooth sculpted covert-shoulder relief; inner concave side (-t)
    # stays strictly smooth & hand-clear!
    h_base = (half_t_core - half_t_edge) * dome * edge_w
    h_extra_out = np.zeros_like(h_base)
    if outer_relief_fn is not None:
        h_extra_out = np.maximum(0.0, outer_relief_fn(th_deg, z_val, d_val) * edge_w)

    t_rad_disp = v_sub[:, 2] + np.where(t_norm >= 0.0, t_norm * (h_base + h_extra_out), t_norm * h_base)

    # Map cleanly to 3D cylindrical curved wing surface with hard ergonomic inner-radius clamp!
    r_mid = _r_mid_wing_basket(th_deg, z_val, z_collar_bot=z_collar_bot, flush_chevron=flush_chevron)
    r_3d = r_mid + t_rad_disp

    # Hard ergonomic safety floor across hand zone (`z in [127, 266]`): NEVER intrude within R_fist + 3.0 mm!
    in_hand_z = (z_val >= 127.0) & (z_val <= 266.0)
    r_min_safe = _r_fist_envelope(th_rad) + 3.2
    r_3d = np.where(in_hand_z, np.maximum(r_3d, r_min_safe), np.maximum(r_3d, 6.0))

    v_3d = np.stack([r_3d * np.cos(th_rad), r_3d * np.sin(th_rad), z_val], axis=-1)
    w_fair = np.ones(len(v_3d), dtype=np.float32)
    v_3d = bilateral_normal_mesh_filter(v_3d, f_sub, w_fair, normal_iters=2, vertex_iters=4, sigma_s_mm=2.0, sigma_n=0.28)

    # Re-apply hard ergonomic safety floor post-fairing so smoothing can NEVER shave clearance!
    r_post = np.hypot(v_3d[:, 0], v_3d[:, 1])
    ang_post = np.arctan2(v_3d[:, 1], v_3d[:, 0])
    r_floor = _r_fist_envelope(ang_post) + 3.0
    need_push = (v_3d[:, 2] >= 127.0) & (v_3d[:, 2] <= 266.0) & (r_post < r_floor)
    if np.any(need_push):
        scale_r = np.where(need_push, r_floor / np.maximum(r_post, 1e-4), 1.0)
        v_3d[:, 0] *= scale_r
        v_3d[:, 1] *= scale_r

    return mf.Manifold(
        mf.Mesh(
            vert_properties=np.ascontiguousarray(v_3d, dtype=np.float32),
            tri_verts=np.ascontiguousarray(f_sub, dtype=np.uint32),
        )
    )


def _sweep_curved_wing_feather(
    ctrl_th_z_dr: Sequence[Tuple[float, float, float]],
    wl_mid: float,
    wt_mid: float,
    tk_out_mid: float,
    tk_in_mid: float = 3.2,
    camber: float = 2.0,
    root_bury_frac: float = 0.26,
    n_u: int = 52,
    n_profile: int = 24,
    z_collar_bot: float = 78.0,
    flush_chevron: bool = False,
) -> mf.Manifold:
    """
    Loft ONE liquid-smooth curved 3D avian feather directly along our curved wing basket surface
    `R_mid(theta_deg, z)` with:
      - SEAMLESS ROOT EMERGENCE: at `t = 0`, the feather root starts buried `-3.8 mm` INSIDE the
        smooth covert wing shell (`t_root = 0..root_bury_frac`) with C2 quintic radial rise & tucked
        narrow quill -> ZERO blunt chopped-off flat feather starts anywhere!
      - CONTINUOUS CURVED WRAP: follows the curved cylindrical basket surface radially outward
        (`N_rad = [cos th, sin th, 0]`) across ANY arc length — even a full 175 deg continuous wrap
        from the right wing shoulder around the back to the far left (-X) primary tips!
      - RIGHT-HANDED ORTHONORMAL FRAME `(B, N, T)` -> guaranteed outward normals & watertight manifold!
    """
    c_arr = _eval_spline_curve(ctrl_th_z_dr, n_samples=n_u)
    th_deg = c_arr[:, 0]
    zs = c_arr[:, 1]
    dr_target = c_arr[:, 2]
    ts = np.linspace(0.0, 1.0, n_u)

    # C2 quintic root-emergence ramp (zero slope AND zero curvature at t=0 -> glides smoothly out of shoulder!)
    u_r = np.clip(ts / max(0.05, root_bury_frac), 0.0, 1.0)
    s_root = (u_r ** 3) * (10.0 - 15.0 * u_r + 6.0 * (u_r ** 2))

    # Feather starts cleanly buried inside the wing shell (-3.8 mm) and rises tangentially to dr_target!
    dr = -3.8 * (1.0 - s_root) + dr_target * s_root
    th_rad = np.deg2rad(th_deg)
    rs = _r_mid_wing_basket(th_deg, zs, z_collar_bot=z_collar_bot, flush_chevron=flush_chevron) + dr

    spine = np.stack([rs * np.cos(th_rad), rs * np.sin(th_rad), zs], axis=-1)
    tangents = np.gradient(spine, axis=0)
    tangents /= np.maximum(np.linalg.norm(tangents, axis=1, keepdims=True), 1e-6)

    # Smooth root-to-tip width & thickness envelopes (tucked quill inside shoulder -> broad avian vane -> razor tip!)
    env_root_w = 0.24 + 0.76 * s_root
    env_root_t = 0.28 + 0.72 * s_root
    env_tip = np.power(np.clip(1.0 - np.power(ts, 2.7), 0.0, 1.0), 0.72)

    wl_arr = (wl_mid * env_root_w * env_tip) + 0.55 * (1.0 - env_tip)
    wt_arr = (wt_mid * env_root_w * env_tip) + 0.55 * (1.0 - env_tip)
    tk_out_arr = tk_out_mid * env_root_t * (1.0 - 0.76 * (ts ** 1.75)) + 0.55 * (ts ** 1.75)
    tk_in_arr = tk_in_mid * env_root_t * (1.0 - 0.76 * (ts ** 1.75)) + 0.50 * (ts ** 1.75)
    cb_arr = camber * s_root * np.sin(math.pi * ts)

    phi = np.linspace(0.0, 2.0 * math.pi, n_profile, endpoint=False)
    cp = np.cos(phi)
    sp = np.sin(phi)
    rings: List[np.ndarray] = []

    for i in range(n_u):
        T = tangents[i]
        N_rad = np.array([math.cos(th_rad[i]), math.sin(th_rad[i]), 0.0])
        # Right-handed frame (B, N, T): B = normalize(N_rad x T), N = normalize(T x B) -> dot(N, N_rad) > 0!
        B = np.cross(N_rad, T)
        bn = np.linalg.norm(B)
        B = (B / bn) if bn > 1e-5 else np.array([0.0, 0.0, 1.0])
        N = np.cross(T, B)
        N /= max(1e-6, np.linalg.norm(N))

        wl = max(0.35, float(wl_arr[i]))
        wt = max(0.35, float(wt_arr[i]))
        tko = max(0.35, float(tk_out_arr[i]))
        tki = max(0.35, float(tk_in_arr[i]))
        cb = float(cb_arr[i])

        span = np.where(cp >= 0.0, cp * wl, cp * wt)
        # Sculpted central feather rachis crest + lush convex outer face + cleanly tucked inner face
        quill = 0.24 * np.exp(-((cp - 0.10) / 0.22) ** 2) * np.maximum(0.0, sp)
        h_out = (np.power(np.maximum(0.0, sp), 0.74) + quill) * tko
        h_in = -np.power(np.maximum(0.0, -sp), 0.84) * tki
        n_disp = np.where(sp >= 0.0, h_out, h_in) + cb * (1.0 - cp * cp)

        ring = spine[i][None, :] + span[:, None] * B[None, :] + n_disp[:, None] * N[None, :]

        # Hard ergonomic inner-radius safety clamp across hand zone (`z in [127, 266]`)!
        r_ring = np.hypot(ring[:, 0], ring[:, 1])
        a_ring = np.arctan2(ring[:, 1], ring[:, 0])
        r_safe = _r_fist_envelope(a_ring) + 3.0
        push = (ring[:, 2] >= 127.0) & (ring[:, 2] <= 266.0) & (r_ring < r_safe)
        if np.any(push):
            sc_r = np.where(push, r_safe / np.maximum(r_ring, 1e-4), 1.0)
            ring[:, 0] *= sc_r
            ring[:, 1] *= sc_r

        rings.append(ring)

    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def build_unified_curved_wing_basket(cfg: FavoniusConfig) -> mf.Manifold:
    """
    Build the R08 ONE UNIFIED CONTINUOUS CURVED WING BASKET (`Z_hilt = 78 .. 372 mm`):
      - ONE sleek continuous ~11 mm curved avian shell wrapping ~220 deg around the adult hand
        (ZERO 50 mm solid "stone", ZERO horizontal sausage arm, ZERO gap between front & rear!)
      - Smooth curved covert shoulder mantle blooming organically out of the right guard collar
      - ALL 10 curved 3D feathers (2 lower coverts + 4 outer knuckle plumes + 4 long continuous
        wrapping primary flight feathers) emerge seamlessly from INSIDE the smooth shoulder mantle
        with ZERO chopped-off flat roots, and the long primary feathers wrap CONTINUOUSLY all the
        way around the right knuckle and behind the handle to the 3 iconic left tips (-X)!
    """
    parts: List[mf.Manifold] = []
    # In R10 (`version >= 10`), dock the curved wing root FLUSH directly along the ENTIRE upper edge
    # of the right upper chevron (`z = 88..125.5 mm, X = +8..+50 mm`) with ZERO gap on Front & Reverse!
    flush_chev = cfg.version >= 10
    z_cbot = 88.0 if cfg.version >= 10 else (92.0 if cfg.version >= 9 else 78.0)
    dz_root = 6.0 if cfg.version >= 10 else (12.0 if cfg.version >= 9 else 0.0)

    # 1. ONE Unified Continuous Curved Wing Backing Shell (`theta_deg in [-56, +154]`, `z in [z_cbot, 372]`)
    shell_poly_th_z = [
        # Flush wing-to-chevron anchor (strictly below pinky Z<=126, seated directly on right chevron!)
        (-46.0,  94.0) if cfg.version >= 10 else ((-44.0,  98.0) if cfg.version >= 9 else (-42.0,  88.0)),
        (-22.0,  88.0) if cfg.version >= 10 else ((-20.0,  91.0) if cfg.version >= 9 else (-20.0,  78.0)),
        ( 18.0,  88.0) if cfg.version >= 10 else (( 16.0,  91.0) if cfg.version >= 9 else ( 10.0,  78.0)),
        ( 46.0,  94.0) if cfg.version >= 10 else (( 44.0,  97.0) if cfg.version >= 9 else ( 36.0,  86.0)),
        # Continuous helical lower belly sweeping UP & AROUND behind the hand at ~33 deg self-supporting slope!
        ( 58.0, 120.0 if cfg.version >= 10 else (124.0 if cfg.version >= 9 else 118.0)),
        ( 76.0, 154.0 if cfg.version >= 10 else (155.0 if cfg.version >= 9 else 152.0)),
        ( 96.0, 187.0 if cfg.version >= 10 else (188.0 if cfg.version >= 9 else 186.0)),
        (114.0, 219.0 if cfg.version >= 9 else 218.0),
        (128.0, 244.0),
        (140.0, 263.5),  # TIP 1 (lower-left primary tip!)
        (131.0, 262.0),
        (124.0, 271.5),  # Crisp valley between Tip 1 & Tip 2
        (136.0, 294.0),
        (147.0, 314.0),  # TIP 2 (boldest middle-left primary tip!)
        (135.0, 312.5),
        (124.0, 326.0),  # Crisp valley between Tip 2 & Tip 3
        (138.0, 350.0),
        (152.0, 372.5),  # TIP 3 (tallest upper-left primary tip!)
        # Grand sweeping upper crest curving smoothly back around bolster & right basket to front-right lip!
        (138.0, 358.0),
        (120.0, 338.0),
        (100.0, 318.0),
        ( 78.0, 300.0),
        ( 54.0, 278.0),
        ( 30.0, 252.0),
        (  8.0, 228.0),
        (-14.0, 206.0),
        (-30.0, 214.0),  # Front-right upper wing lip framing open handle entry!
        (-45.0, 188.0),
        (-54.0, 156.0),
        (-50.0, 124.0 if cfg.version >= 10 else (128.0 if cfg.version >= 9 else 122.0)),
    ]

    def shell_outer_relief(th_deg: np.ndarray, z_val: np.ndarray, d_edge: np.ndarray) -> np.ndarray:
        r2_sh = ((th_deg + 16.0) / 34.0) ** 2 + ((z_val - (122.0 + dz_root * 0.5)) / 34.0) ** 2
        shoulder_dome = 4.2 * np.exp(-r2_sh)
        helical_phase = (z_val - 1.35 * th_deg) * 0.19
        flutes = 0.70 * np.cos(helical_phase) * np.clip(d_edge / 9.0, 0.0, 1.0)
        return shoulder_dome + flutes

    curved_shell = _smooth_curved_shell_th_z(
        shell_poly_th_z,
        half_t_core=6.2 if cfg.version >= 9 else 5.6,
        half_t_edge=1.15,
        bevel_mm=15.0,
        dome_power=0.62,
        outer_relief_fn=shell_outer_relief,
        grid_step_mm=1.05,
        z_collar_bot=z_cbot,
        flush_chevron=flush_chev,
    )
    parts.append(curved_shell)

    # 1B. R10 ZERO-GAP CROSSGUARD-TO-WING SADDLE FLOOR (`Z = 88 .. 125.5 mm`, strictly BELOW the
    #     Z = 128..264 mm adult gloved fist envelope!)
    #     Seals the ENTIRE saddle directly on top of the right upper chevron (`X = +8..+50 mm`) up
    #     into the lower curved belly of the feathered wing basket with ZERO air gap on BOTH Front
    #     (0°) and Reverse (180°), while keeping the right chevron's sculpted front/back flutes 100% crisp!
    if cfg.version >= 10:
        saddle_poly_xz = [
            ( 6.0, 114.5),   # Kisses right behind the top apex crown diamond (zero inner notch!)
            (13.0, 124.5),   # Ergonomic rounded pinky-floor ceiling (strictly <= 125.5 mm, below hand!)
            (38.0, 125.0),
            (58.0, 124.0),   # Merges seamlessly into curved_shell's lower right knuckle wall!
            (63.5, 112.0),
            (56.5,  97.0),
            (49.5,  91.0),   # Sits FLUSH right on top of the outer upturned tip of the right chevron!
            (36.0,  87.5),   # Tracks the exact upper ridge of the right upper chevron with ZERO gap!
            (21.0,  93.0),
            (10.0, 102.0),
        ]
        # Smooth organic lenticular thickness: tucked cleanly INSIDE the chevron's ±15 mm twin flutes
        # along the bottom seam so the crossguard's sculpted gold flutes remain 100% razor-sharp!
        def saddle_y_flare(x: np.ndarray, z: np.ndarray, d_edge: np.ndarray) -> np.ndarray:
            # Gently swells in ±Y as it rises from the narrow chevron ridge (Z=90) up into the curved wing (Z=124)!
            t_up = np.clip((z - 92.0) / 32.0, 0.0, 1.0)
            s_up = t_up * t_up * (3.0 - 2.0 * t_up)
            t_out = np.clip((x - 18.0) / 36.0, 0.0, 1.0)
            return 9.0 * s_up * t_out

        saddle_floor = _smooth_airfoil_plate_xz(
            saddle_poly_xz,
            half_y_core=13.2,
            half_y_edge=2.4,
            bevel_mm=11.0,
            dome_power=0.60,
            y_center=0.0,
            sculpt_relief_fn=saddle_y_flare,
            grid_step_mm=0.85,
        )
        parts.append(saddle_floor)

        # Two lush sculpted base-wing feathers seated DIRECTLY on top of the right upper chevron
        # (matching the exact bottom-right layered feathers touching the chevron in the reference pic!)
        # Sweep on BOTH Front (-Y) and Reverse (+Y) strictly below Z=126 mm at small R so hand clash stays 0.0000 mm^3!
        for sign in (-1.0, 1.0):
            # Lower chevron-hugging feather resting directly along the upper chevron slope (X=+12 -> +60)!
            c_low = _eval_spline_curve([(11.0, 106.0), (26.0, 99.0), (43.0, 98.5), (58.0, 106.5)], n_samples=30)
            ts_cl = np.linspace(0.0, 1.0, 30)
            s_r0 = np.clip(ts_cl / 0.25, 0.0, 1.0)
            s_r0 = s_r0 ** 2 * (3.0 - 2.0 * s_r0)
            env_t = np.power(np.clip(1.0 - ts_cl ** 2.6, 0.0, 1.0), 0.70)
            y_cl = (9.5 + 11.5 * (ts_cl ** 1.15)) * (0.65 + 0.35 * env_t)
            pts_cl = np.stack([c_low[:, 0], sign * y_cl, c_low[:, 1]], axis=-1)
            parts.append(_sweep_avian_feather(
                pts_cl,
                w_lead_arr=7.8 * (0.28 + 0.72 * s_r0) * env_t + 0.6,
                w_trail_arr=8.8 * (0.28 + 0.72 * s_r0) * env_t + 0.6,
                thick_arr=4.6 * (0.30 + 0.70 * s_r0) * (1.0 - 0.72 * ts_cl ** 1.8) + 0.5,
                camber_arr=1.6 * s_r0 * np.sin(math.pi * ts_cl),
                normal_hint=np.array([0.0, sign, 0.0]),
                n_profile=20,
            ))
            # Second overlapping base covert feather sweeping from right beside the grip base (X=+10, Z=113)
            # cleanly into the curved wing shoulder (X=+64, Z=122)!
            c_mid = _eval_spline_curve([(11.0, 113.5), (28.0, 110.5), (46.0, 112.5), (63.5, 121.0)], n_samples=30)
            y_cm = (10.5 + 15.0 * (ts_cl ** 1.10)) * (0.72 + 0.28 * env_t)
            pts_cm = np.stack([c_mid[:, 0], sign * y_cm, c_mid[:, 1]], axis=-1)
            parts.append(_sweep_avian_feather(
                pts_cm,
                w_lead_arr=8.6 * (0.28 + 0.72 * s_r0) * env_t + 0.6,
                w_trail_arr=9.6 * (0.28 + 0.72 * s_r0) * env_t + 0.6,
                thick_arr=5.0 * (0.30 + 0.70 * s_r0) * (1.0 - 0.72 * ts_cl ** 1.8) + 0.5,
                camber_arr=1.8 * s_r0 * np.sin(math.pi * ts_cl),
                normal_hint=np.array([0.0, sign, 0.0]),
                n_profile=20,
            ))

    # 2. SEAMLESS OVERLAPPING CURVED 3D AVIAN FEATHERS (ALL 10 start buried INSIDE the smooth
    #    covert shoulder mantle — ZERO chopped-off flat ends — and wrap continuously around the basket!)
    parts.append(_sweep_curved_wing_feather(
        [(-22.0, 94.0 + dz_root, 1.2), (-2.0, 108.0 + dz_root * 0.7, 4.4), (18.0, 122.0 + dz_root * 0.5, 4.5), (36.0, 138.0 + dz_root * 0.3, 3.4)],
        wl_mid=9.2, wt_mid=11.0, tk_out_mid=4.2, tk_in_mid=3.6, camber=1.5, root_bury_frac=0.32, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))
    parts.append(_sweep_curved_wing_feather(
        [(-34.0, 112.0 + dz_root * 0.6, 1.4), (-12.0, 126.0 + dz_root * 0.4, 4.6), (10.0, 142.0 + dz_root * 0.3, 4.8), (30.0, 160.0 + dz_root * 0.2, 3.6)],
        wl_mid=9.8, wt_mid=11.6, tk_out_mid=4.4, tk_in_mid=3.8, camber=1.6, root_bury_frac=0.32, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))

    # Tier B: Four (4) Sweeping Outer/Knuckle Falcon Plumes fanning boldly along the right basket curve
    parts.append(_sweep_curved_wing_feather(
        [(-24.0, 102.0 + dz_root * 0.8, 0.8), (-2.0, 122.0 + dz_root * 0.5, 4.0), (16.0, 148.0 + dz_root * 0.3, 5.2), (30.0, 174.0, 4.6)],
        wl_mid=10.5, wt_mid=13.5, tk_out_mid=4.8, tk_in_mid=4.8, camber=1.6, root_bury_frac=0.30, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))
    parts.append(_sweep_curved_wing_feather(
        [(-32.0, 114.0 + dz_root * 0.6, 0.8), (-8.0, 138.0 + dz_root * 0.4, 4.4), (12.0, 170.0, 5.6), (28.0, 206.0, 5.0)],
        wl_mid=11.4, wt_mid=14.6, tk_out_mid=5.2, tk_in_mid=5.0, camber=1.8, root_bury_frac=0.30, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))
    parts.append(_sweep_curved_wing_feather(
        [(-40.0, 128.0 + dz_root * 0.3, 0.8), (-16.0, 158.0, 4.6), (6.0, 196.0, 5.6), (22.0, 236.0, 4.8)],
        wl_mid=11.6, wt_mid=15.0, tk_out_mid=5.4, tk_in_mid=5.0, camber=1.8, root_bury_frac=0.30, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))
    parts.append(_sweep_curved_wing_feather(
        [(-48.0, 132.0 + dz_root * 0.3, 0.8), (-44.0, 162.0, 3.8), (-38.0, 190.0, 4.2), (-30.0, 214.0, 3.2)],
        wl_mid=8.8, wt_mid=11.0, tk_out_mid=4.4, tk_in_mid=4.2, camber=1.5, root_bury_frac=0.32, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))

    # Tier C: FOUR (4) LONG CONTINUOUS WRAPPING PRIMARY FLIGHT FEATHERS (`P0, P1, P2, P3`)!
    parts.append(_sweep_curved_wing_feather(
        [(-12.0, 96.0 + dz_root, 0.6), (22.0, 118.0 + dz_root * 0.6, 3.6), (62.0, 152.0 + dz_root * 0.3, 4.0), (98.0, 200.0, 3.8), (122.0, 238.0, 3.0)],
        wl_mid=10.2, wt_mid=12.4, tk_out_mid=4.6, tk_in_mid=4.6, camber=1.4, root_bury_frac=0.25, n_u=56, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))
    parts.append(_sweep_curved_wing_feather(
        [(-34.0, 136.0, 0.6), (0.0, 166.0, 4.0), (44.0, 198.0, 4.4), (96.0, 234.0, 4.0), (140.0, 263.5, 3.0)],
        wl_mid=11.4, wt_mid=14.2, tk_out_mid=4.8, tk_in_mid=4.8, camber=1.6, root_bury_frac=0.24, n_u=64, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))
    parts.append(_sweep_curved_wing_feather(
        [(-28.0, 128.0 + dz_root * 0.3, 0.6), (6.0, 164.0, 4.4), (50.0, 214.0, 4.6), (100.0, 268.0, 4.4), (147.0, 314.0, 3.6)],
        wl_mid=12.4, wt_mid=15.6, tk_out_mid=5.2, tk_in_mid=5.0, camber=1.7, root_bury_frac=0.24, n_u=68, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))
    parts.append(_sweep_curved_wing_feather(
        [(-20.0, 120.0 + dz_root * 0.5, 0.6), (12.0, 162.0, 4.6), (48.0, 220.0, 4.8), (92.0, 286.0, 4.2), (128.0, 338.0, 4.0), (152.0, 372.5, 2.8)],
        wl_mid=13.0, wt_mid=16.5, tk_out_mid=5.4, tk_in_mid=5.2, camber=1.8, root_bury_frac=0.22, n_u=72, z_collar_bot=z_cbot, flush_chevron=flush_chev,
    ))

    # 3. Sleek Organic Tucked Upper Bolster Cradle-Arch (strictly ABOVE hand `z = 284..316 mm`,
    #    tucked discreetly behind the mid lathe bolster bead `|X| <= 7.5 mm` with smooth arched
    #    top & ~39 deg self-supporting bottom bevel — ZERO blocky corner peeking out from rear 3/4!)
    cradle_poly_yz = [
        ( 6.0, 284.0),
        (16.0, 290.0),
        (36.0, 304.0),   # Smooth ~36 deg self-supporting sloped underside!
        (43.0, 310.0),
        (42.0, 317.0),
        (28.0, 318.0),
        (14.0, 316.0),
        ( 6.0, 310.0),
    ]
    cradle_rings: List[np.ndarray] = []
    yz_arr = np.asarray(cradle_poly_yz, dtype=np.float64)
    a_yz = np.sum(yz_arr[:, 0] * np.roll(yz_arr[:, 1], -1) - np.roll(yz_arr[:, 0], -1) * yz_arr[:, 1])
    if a_yz < 0:
        yz_arr = yz_arr[::-1]
    yz_c = yz_arr.mean(axis=0)
    for x_pos, sc_in in [(-7.5, 0.72), (-5.0, 0.94), (0.0, 1.0), (5.0, 0.94), (7.5, 0.72)]:
        pts_s = yz_c + (yz_arr - yz_c) * sc_in
        ring = np.stack([np.full(len(pts_s), x_pos), pts_s[:, 0], pts_s[:, 1]], axis=-1)
        cradle_rings.append(ring)
    cradle = loft_rings_manifold(cradle_rings, cap_start=True, cap_end=True)
    parts.append(cradle)

    return batch_union(parts)


# ==============================================================================
# 5A. BRANCH A: PARAMETRIC MULTI-LAYER 3D SCULPTED FALCON WING CUP
# ==============================================================================
def build_parametric_falcon_wing(cfg: FavoniusConfig) -> mf.Manifold:
    """
    Build the lush, plump, multi-layered 3D sculpted Falcon Wing Cup (`Z_hilt = 92 .. 252 mm`)
    directly matching `ref_01` & `ref_02`.
    v2 (`R02`): Replaces stepped slab boss & C-ring tube with ONE liquid-smooth C2 EDT-domed
    covert shoulder shell flowing organically into 5 broad asymmetric-airfoil overlapping primary
    falcon feathers + 2 lush broad overlapping lower covert feathers!
    """
    if cfg.version >= 7:
        # R07: TRUE ERGONOMIC PUSHED-OUT OPEN FALCON WING KNUCKLE-GUARD BASKET!
        #   - Roots solidly into the right side of the faceted gem guard collar BELOW the pinky
        #     finger (Z_hilt = 78..122 mm, X = +12..+72 mm, stout 22 x 30 mm curved root arm!)
        #   - Sweeps cleanly OUTWARD past X >= +48.5 mm above Z=124 mm so a REAL adult gloved hand
        #     fits comfortably around the entire 150 mm unobstructed diamond-laced handle with
        #     >= 34 mm clear knuckle room & 0.0000 mm^3 hand-envelope clash!
        wing_parts: List[mf.Manifold] = []
        groove_cutters: List[mf.Manifold] = []

        # 1. Stout Structural Wing-Root Arm (Z_hilt = 78..122 mm, strictly BELOW the pinky finger!)
        #    Sweeps gracefully outward & upward from the right guard collar (+14, 92) -> wing shoulder (+68, 122)!
        root_poly = [
            ( 12.0,  80.0),
            ( 34.0,  76.0),
            ( 58.0,  86.0),
            ( 78.0, 104.0),
            ( 88.0, 124.0),
            ( 52.0, 122.0),  # Crisp ergonomic lower palm shelf boundary (Z <= 122 mm for X < 48!)
            ( 34.0, 118.0),
            ( 14.0, 116.0),
        ]
        root_arm = _smooth_airfoil_plate_xz(
            root_poly,
            half_y_core=18.5,
            half_y_edge=4.0,
            bevel_mm=16.0,
            dome_power=0.60,
            y_center=0.0,
            grid_step_mm=0.95,
        )
        wing_parts.append(root_arm)

        # 2. Pushed-Out Plump Organic Covert Wing Shoulder Lobe (strictly X >= +48.5 mm above Z=122!)
        #    Curves proudly outside the curled knuckles (X = +49..+102 mm, Z = 104..204 mm)!
        dome_poly = [
            ( 48.5, 114.0),
            ( 68.0, 102.0),
            ( 90.0, 118.0),
            (101.5, 144.0),
            ( 99.5, 174.0),
            ( 84.0, 198.0),
            ( 66.0, 204.0),
            ( 52.0, 194.0),
            ( 48.5, 168.0),
            ( 48.5, 138.0),
        ]

        def shoulder_swell_v7(x: np.ndarray, z: np.ndarray, d_edge: np.ndarray) -> np.ndarray:
            r2 = ((x - 72.0) / 26.0) ** 2 + ((z - 150.0) / 36.0) ** 2
            return 3.4 * np.exp(-r2) - 2.2 * np.clip((x - 84.0) / 24.0, 0.0, 1.0)

        dome = _smooth_airfoil_plate_xz(
            dome_poly,
            half_y_core=cfg.wing_cup_max_y_mm,  # 22.0 + swell = lush ~25 mm sculpted covert shoulder!
            half_y_edge=3.8,
            bevel_mm=24.0,
            dome_power=0.58,
            y_center=0.0,
            sculpt_relief_fn=shoulder_swell_v7,
            grid_step_mm=0.90,
        )
        wing_parts.append(dome)

        def add_crisp_feather_v7(
            ctrl_xz: Sequence[Tuple[float, float]],
            wl_b: float, wl_m: float, wl_t: float,
            wt_b: float, wt_m: float, wt_t: float,
            y_b: float, y_m: float, y_t: float,
            tk_b: float, tk_m: float, tk_t: float,
            camber: float = 3.2,
            n_u: int = 44,
            carve_undercut: bool = True,
        ) -> None:
            c_xz = _eval_spline_curve(ctrl_xz, n_samples=n_u)
            ts = np.linspace(0.0, 1.0, n_u)
            env_tip = np.power(1.0 - np.power(ts, 2.7), 0.72)
            wl = (wl_b * (1.0 - ts) ** 2 + 2.0 * wl_m * ts * (1.0 - ts) + wl_t * (ts ** 2)) * env_tip + wl_t * (1.0 - env_tip)
            wt = (wt_b * (1.0 - ts) ** 2 + 2.0 * wt_m * ts * (1.0 - ts) + wt_t * (ts ** 2)) * env_tip + wt_t * (1.0 - env_tip)
            tk = tk_b * (1.0 - ts) ** 1.45 + 2.0 * tk_m * ts * (1.0 - ts) + tk_t * (ts ** 2)
            yo = y_b * (1.0 - ts) ** 2 + 2.0 * y_m * ts * (1.0 - ts) + y_t * (ts ** 2)
            cb = camber * np.sin(math.pi * ts)
            for sign in (-1.0, 1.0):
                pts3 = np.stack([c_xz[:, 0], sign * yo, c_xz[:, 1]], axis=-1)
                wing_parts.append(_sweep_avian_feather(pts3, wl, wt, tk, cb, normal_hint=np.array([0.0, sign, 0.0]), n_profile=26))
                if carve_undercut:
                    tang = np.gradient(pts3, axis=0)
                    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
                    B = np.cross(tang, np.array([0.0, sign, 0.0])[None, :])
                    B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-6)
                    idx0 = int(n_u * 0.28)
                    p_grv = pts3[idx0:] - (wt[idx0:, None] * 0.96) * B[idx0:]
                    p_grv[:, 1] -= sign * (tk[idx0:] * 0.35)
                    grv = _sweep_3d_ribbon(p_grv, np.full(len(p_grv), 1.8), np.full(len(p_grv), 2.2), normal_hint=np.array([0.0, sign, 0.0]), n_profile=8)
                    groove_cutters.append(grv)

        # 3. Five (5) Bold, Deeply Stepped Overlapping Primary Falcon Feathers sweeping UP & RIGHT
        #    around the outside of the knuckles (ALL strictly outside X >= +48 mm above Z=124!)
        # F1: Innermost plume rising gracefully right outside the knuckles
        add_crisp_feather_v7(
            [(56.0, 166.0), (59.5, 188.0), (63.5, 208.0), (67.5, 224.0)],
            8.5, 7.5, 0.6,   11.5, 10.0, 0.6,   17.8, 16.5,  9.2,   6.8, 5.6, 1.5, camber=2.4, carve_undercut=False,
        )
        # F2: Tallest heroic main falcon primary plume!
        add_crisp_feather_v7(
            [(62.0, 150.0), (74.0, 182.0), (86.0, 216.0), (95.5, 246.5)],
            11.5, 10.0, 0.7,  16.0, 14.2, 0.7,   20.2, 18.8, 10.6,   8.0, 6.6, 1.7, camber=3.4, carve_undercut=True,
        )
        # F3: Second broad primary stepped cleanly below F2
        add_crisp_feather_v7(
            [(68.0, 136.0), (83.0, 166.0), (96.0, 197.0), (106.5, 222.5)],
            11.2,  9.8, 0.7,  15.2, 13.4, 0.7,   16.8, 15.4,  8.6,   7.4, 6.2, 1.6, camber=3.0, carve_undercut=True,
        )
        # F4: Outer-mid primary sweeping cleanly around knuckle arc
        add_crisp_feather_v7(
            [(72.0, 122.0), (88.0, 146.0), (101.0, 170.0), (111.5, 190.0)],
            10.8,  9.4, 0.7,  14.5, 12.6, 0.7,   13.4, 12.0,  6.8,   7.0, 5.8, 1.5, camber=2.7, carve_undercut=True,
        )
        # F5: Lower outer primary sweeping from root arm up-right
        add_crisp_feather_v7(
            [(66.0, 108.0), (83.0, 124.0), (96.0, 142.0), (105.0, 158.0)],
            10.2,  8.8, 0.7,  13.2, 11.2, 0.7,   10.2,  9.0,  5.0,   6.4, 5.2, 1.4, camber=2.2, carve_undercut=False,
        )

        # 4. Solid Interior Core Web uniting Front (-Y) & Rear (+Y) primary stack (strictly X >= 54 mm!)
        web_poly = [
            (56.0, 108.0), (82.0, 116.0), (98.0, 144.0), (106.0, 178.0),
            (101.0, 212.0), (91.0, 238.0), (76.0, 210.0), (62.0, 196.0), (54.0, 150.0),
        ]
        core_web = _smooth_airfoil_plate_xz(web_poly, half_y_core=16.5, half_y_edge=3.2, bevel_mm=14.0, dome_power=0.62, grid_step_mm=1.0)
        wing_parts.append(core_web)

        wing_base = batch_union(wing_parts)
        if groove_cutters:
            wing_base = batch_diff(wing_base, groove_cutters)

        # 5. Two (2) Flowing Lower Covert Feathers emerging tangentially from the plump covert shoulder!
        covert_parts: List[mf.Manifold] = []
        for ctrl, wlb, wlm, wtb, wtm, yb, ym, yt, tkb, tkm in [
            ([(58.0, 130.0), (72.0, 144.0), (84.0, 156.0), (94.0, 166.0)], 8.8, 7.8, 10.8, 9.4, 21.2, 23.6, 17.2, 5.2, 4.8),
            ([(62.0, 112.0), (77.0, 123.0), (89.0, 133.0), (99.0, 143.0)], 8.2, 7.2,  9.8, 8.6, 18.4, 20.4, 14.6, 4.8, 4.4),
        ]:
            c_xz = _eval_spline_curve(ctrl, n_samples=38)
            ts = np.linspace(0.0, 1.0, 38)
            env_tip = np.power(1.0 - np.power(ts, 2.6), 0.72)
            wl = (wlb * (1.0 - ts) ** 2 + 2.0 * wlm * ts * (1.0 - ts) + 0.6 * (ts ** 2)) * env_tip + 0.6 * (1.0 - env_tip)
            wt = (wtb * (1.0 - ts) ** 2 + 2.0 * wtm * ts * (1.0 - ts) + 0.6 * (ts ** 2)) * env_tip + 0.6 * (1.0 - env_tip)
            tk = tkb * (1.0 - ts) ** 1.35 + 2.0 * tkm * ts * (1.0 - ts) + 1.3 * (ts ** 2)
            yo = yb * (1.0 - ts) ** 2 + 2.0 * ym * ts * (1.0 - ts) + yt * (ts ** 2)
            cb = 2.4 * np.sin(math.pi * ts)
            for sign in (-1.0, 1.0):
                pts3 = np.stack([c_xz[:, 0], sign * yo, c_xz[:, 1]], axis=-1)
                covert_parts.append(_sweep_avian_feather(pts3, wl, wt, tk, cb, normal_hint=np.array([0.0, sign, 0.0]), n_profile=24))

        return batch_union([wing_base] + covert_parts)

    if cfg.version >= 4:
        # R04: Best of BOTH worlds — Plump, liquid-smooth un-grooved organic covert wing shoulder lobe
        # on the lower-left belly flowing SEAMLESSLY into 5 deeply stepped razor-crisp overlapping
        # primary feathers + 2 gently peeling lower-right covert tips (NO segmented wedge slash across belly!)
        wing_parts: List[mf.Manifold] = []
        groove_cutters: List[mf.Manifold] = []

        # 1. Plump, Liquid-Smooth Sculpted Covert Shoulder Lobe (high smooth swell on lower-left belly,
        #    tapering gently down toward upper-right feather roots so primaries emerge cleanly!)
        dome_poly = [
            ( -6.0, 106.0),
            ( 24.0,  96.0),
            ( 52.0, 106.0),
            ( 67.5, 124.0),
            ( 76.5, 144.0),
            ( 74.0, 172.0),
            ( 56.0, 192.0),
            ( 30.0, 199.0),
            (  5.0, 196.0),
            (-15.0, 182.0),
            (-19.0, 162.0),
            (-18.5, 134.0),
            (-16.5, 118.0),
        ]
        # Asymmetric organic lobe relief: plumpest smooth convex shoulder dome centered around (x=+12, z=148)
        # gently sloping down toward the upper-right feather emergence zone!
        def shoulder_swell(x: np.ndarray, z: np.ndarray, d_edge: np.ndarray) -> np.ndarray:
            r2 = ((x - 10.0) / 34.0) ** 2 + ((z - 148.0) / 38.0) ** 2
            return 3.8 * np.exp(-r2) - 2.6 * np.clip((x - 36.0) / 38.0, 0.0, 1.0)

        dome = _smooth_airfoil_plate_xz(
            dome_poly,
            half_y_core=cfg.wing_cup_max_y_mm,  # 23.2 + 3.8 swell = lush ~26.5 mm smooth shoulder lobe!
            half_y_edge=3.6,
            bevel_mm=32.0,
            dome_power=0.56,
            y_center=0.0,
            sculpt_relief_fn=shoulder_swell,
            grid_step_mm=0.88,
        )
        wing_parts.append(dome)

        def add_crisp_feather_v4(
            ctrl_xz: Sequence[Tuple[float, float]],
            wl_b: float, wl_m: float, wl_t: float,
            wt_b: float, wt_m: float, wt_t: float,
            y_b: float, y_m: float, y_t: float,
            tk_b: float, tk_m: float, tk_t: float,
            camber: float = 3.2,
            n_u: int = 46,
            carve_undercut: bool = True,
        ) -> None:
            c_xz = _eval_spline_curve(ctrl_xz, n_samples=n_u)
            ts = np.linspace(0.0, 1.0, n_u)
            env_tip = np.power(1.0 - np.power(ts, 2.7), 0.72)
            wl = (wl_b * (1.0 - ts) ** 2 + 2.0 * wl_m * ts * (1.0 - ts) + wl_t * (ts ** 2)) * env_tip + wl_t * (1.0 - env_tip)
            wt = (wt_b * (1.0 - ts) ** 2 + 2.0 * wt_m * ts * (1.0 - ts) + wt_t * (ts ** 2)) * env_tip + wt_t * (1.0 - env_tip)
            tk = tk_b * (1.0 - ts) ** 1.45 + 2.0 * tk_m * ts * (1.0 - ts) + tk_t * (ts ** 2)
            yo = y_b * (1.0 - ts) ** 2 + 2.0 * y_m * ts * (1.0 - ts) + y_t * (ts ** 2)
            cb = camber * np.sin(math.pi * ts)
            for sign in (-1.0, 1.0):
                pts3 = np.stack([c_xz[:, 0], sign * yo, c_xz[:, 1]], axis=-1)
                wing_parts.append(_sweep_avian_feather(pts3, wl, wt, tk, cb, normal_hint=np.array([0.0, sign, 0.0]), n_profile=26))
                if carve_undercut:
                    tang = np.gradient(pts3, axis=0)
                    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
                    B = np.cross(tang, np.array([0.0, sign, 0.0])[None, :])
                    B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-6)
                    # Only carve the crisp trailing shadow undercut on the upper/outer 65% of the feather
                    # so the root blends smoothly into the plump covert shoulder lobe!
                    idx0 = int(n_u * 0.28)
                    p_grv = pts3[idx0:] - (wt[idx0:, None] * 0.96) * B[idx0:]
                    p_grv[:, 1] -= sign * (tk[idx0:] * 0.35)
                    grv = _sweep_3d_ribbon(p_grv, np.full(len(p_grv), 1.8), np.full(len(p_grv), 2.2), normal_hint=np.array([0.0, sign, 0.0]), n_profile=8)
                    groove_cutters.append(grv)

        # 2. Five (5) Bold, Deeply Stepped Overlapping Primary Falcon Feathers emerging seamlessly from the lobe!
        add_crisp_feather_v4(
            [(-8.0, 166.0), (1.5, 186.0), (11.5, 205.0), (21.5, 220.0)],
            10.5, 9.0, 0.6,   13.5, 11.5, 0.6,   18.4, 17.0,  9.4,   7.2, 5.9, 1.5, camber=2.6, carve_undercut=False,
        )
        add_crisp_feather_v4(
            [( 8.0, 152.0), (27.0, 182.0), (50.0, 214.0), (68.0, 245.0)],
            12.8, 11.0, 0.7,  17.8, 15.8, 0.7,   20.8, 19.4, 10.8,   8.2, 6.8, 1.7, camber=3.5, carve_undercut=True,
        )
        add_crisp_feather_v4(
            [(22.0, 138.0), (44.0, 166.0), (65.0, 196.0), (81.5, 221.0)],
            12.4, 10.6, 0.7,  16.8, 14.5, 0.7,   17.2, 15.8,  8.8,   7.6, 6.4, 1.6, camber=3.1, carve_undercut=True,
        )
        add_crisp_feather_v4(
            [(28.0, 122.0), (52.0, 146.0), (73.0, 169.0), (87.2, 188.0)],
            12.0, 10.2, 0.7,  15.8, 13.5, 0.7,   13.6, 12.2,  6.8,   7.2, 5.8, 1.5, camber=2.8, carve_undercut=True,
        )
        add_crisp_feather_v4(
            [(25.0, 108.0), (48.0, 123.0), (67.5, 140.0), (79.8, 156.0)],
            11.2, 9.5, 0.7,   14.2, 11.8, 0.7,   10.4,  9.2,  5.0,   6.5, 5.2, 1.4, camber=2.3, carve_undercut=False,
        )

        # 3. Clean Interior Core Web uniting Front & Rear primary stack solidly (eliminates tiny internal air pockets!)
        web_poly = [
            (12.0, 106.0), (52.0, 114.0), (74.0, 144.0), (82.5, 178.0),
            (76.0, 210.0), (63.0, 236.0), (42.0, 206.0), (16.0, 196.0), (4.0, 150.0),
        ]
        core_web = _smooth_airfoil_plate_xz(web_poly, half_y_core=16.8, half_y_edge=3.2, bevel_mm=15.0, dome_power=0.62, grid_step_mm=1.0)
        wing_parts.append(core_web)

        wing_base = batch_union(wing_parts)
        if groove_cutters:
            wing_base = batch_diff(wing_base, groove_cutters)

        # 4. Two (2) Flowing Lower Covert Feathers emerging TANGENTIALLY from the plump shoulder lobe
        #    (ZERO harsh root cut across the smooth shoulder belly; crisp lifted trailing overlap along outer curve!)
        covert_parts: List[mf.Manifold] = []
        for ctrl, wlb, wlm, wtb, wtm, yb, ym, yt, tkb, tkm in [
            ([(18.0, 132.0), (36.0, 144.0), (52.0, 156.0), (65.5, 166.0)], 9.5, 8.6, 11.5, 10.2, 21.8, 24.4, 17.8, 5.4, 5.2),
            ([(24.0, 113.0), (43.0, 123.0), (59.0, 133.0), (73.0, 142.5)], 8.8, 7.8, 10.5,  9.2, 18.8, 21.0, 15.0, 5.0, 4.6),
        ]:
            c_xz = _eval_spline_curve(ctrl, n_samples=40)
            ts = np.linspace(0.0, 1.0, 40)
            env_tip = np.power(1.0 - np.power(ts, 2.6), 0.72)
            wl = (wlb * (1.0 - ts) ** 2 + 2.0 * wlm * ts * (1.0 - ts) + 0.6 * (ts ** 2)) * env_tip + 0.6 * (1.0 - env_tip)
            wt = (wtb * (1.0 - ts) ** 2 + 2.0 * wtm * ts * (1.0 - ts) + 0.6 * (ts ** 2)) * env_tip + 0.6 * (1.0 - env_tip)
            tk = tkb * (1.0 - ts) ** 1.35 + 2.0 * tkm * ts * (1.0 - ts) + 1.3 * (ts ** 2)
            yo = yb * (1.0 - ts) ** 2 + 2.0 * ym * ts * (1.0 - ts) + yt * (ts ** 2)
            cb = 2.6 * np.sin(math.pi * ts)
            for sign in (-1.0, 1.0):
                pts3 = np.stack([c_xz[:, 0], sign * yo, c_xz[:, 1]], axis=-1)
                covert_parts.append(_sweep_avian_feather(pts3, wl, wt, tk, cb, normal_hint=np.array([0.0, sign, 0.0]), n_profile=24))

        return batch_union([wing_base] + covert_parts)

    if cfg.version >= 3:
        # R03: Deeply Stepped, Razor-Edged Sculpted 3D Falcon Wing Cup!
        #   - Lowered sleek covert dome (20.8 mm) covering the lower shoulder & closing lower-left waist
        #     (x = -18.5 mm!) + lower-right wing tuck (x = +60..+76 mm @ z = 115..145!)
        #   - ALL 5 primary + 2 lower covert feathers sit BOLDLY PROUD with crisp 3.0-4.2 mm stepped
        #     sculpted overlap ledges & deep shadow V-undercuts on BOTH Front (-Y) and Rear (+Y)!
        wing_parts: List[mf.Manifold] = []
        groove_cutters: List[mf.Manifold] = []

        # 1. Sleek Organic Covert Wing Shoulder Dome (sits cleanly UNDER the bold overlapping feathers!)
        dome_poly = [
            ( -6.0, 106.0),
            ( 24.0,  96.0),
            ( 52.0, 106.0),
            ( 67.5, 124.0),
            ( 76.5, 144.0),
            ( 75.0, 174.0),
            ( 58.0, 194.0),
            ( 32.0, 199.0),
            (  6.0, 196.0),
            (-14.5, 182.0),
            (-18.5, 162.0),  # Exact lower-left waist silhouette lock!
            (-17.8, 134.0),
            (-15.5, 118.0),
        ]
        dome = _smooth_airfoil_plate_xz(
            dome_poly,
            half_y_core=cfg.wing_cup_max_y_mm,  # 20.8 mm -> lets feathers step boldly proud by +4..7 mm!
            half_y_edge=3.8,
            bevel_mm=30.0,
            dome_power=0.58,
            y_center=0.0,
            grid_step_mm=0.90,
        )
        wing_parts.append(dome)

        def add_crisp_feather(
            ctrl_xz: Sequence[Tuple[float, float]],
            wl_b: float, wl_m: float, wl_t: float,
            wt_b: float, wt_m: float, wt_t: float,
            y_b: float, y_m: float, y_t: float,
            tk_b: float, tk_m: float, tk_t: float,
            camber: float = 3.2,
            n_u: int = 46,
            carve_undercut: bool = True,
        ) -> None:
            c_xz = _eval_spline_curve(ctrl_xz, n_samples=n_u)
            ts = np.linspace(0.0, 1.0, n_u)
            env_tip = np.power(1.0 - np.power(ts, 2.7), 0.72)
            wl = (wl_b * (1.0 - ts) ** 2 + 2.0 * wl_m * ts * (1.0 - ts) + wl_t * (ts ** 2)) * env_tip + wl_t * (1.0 - env_tip)
            wt = (wt_b * (1.0 - ts) ** 2 + 2.0 * wt_m * ts * (1.0 - ts) + wt_t * (ts ** 2)) * env_tip + wt_t * (1.0 - env_tip)
            tk = tk_b * (1.0 - ts) ** 1.45 + 2.0 * tk_m * ts * (1.0 - ts) + tk_t * (ts ** 2)
            yo = y_b * (1.0 - ts) ** 2 + 2.0 * y_m * ts * (1.0 - ts) + y_t * (ts ** 2)
            cb = camber * np.sin(math.pi * ts)
            for sign in (-1.0, 1.0):
                pts3 = np.stack([c_xz[:, 0], sign * yo, c_xz[:, 1]], axis=-1)
                f_m = _sweep_avian_feather(
                    pts3, wl, wt, tk, cb,
                    normal_hint=np.array([0.0, sign, 0.0]),
                    n_profile=26,
                )
                wing_parts.append(f_m)
                if carve_undercut:
                    # Carve a crisp dark shadow furrow directly under the trailing edge of each feather!
                    tang = np.gradient(pts3, axis=0)
                    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
                    B = np.cross(tang, np.array([0.0, sign, 0.0])[None, :])
                    B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-6)
                    p_grv = pts3 - (wt[:, None] * 0.96) * B
                    p_grv[:, 1] -= sign * (tk * 0.35)
                    grv = _sweep_3d_ribbon(p_grv, np.full(n_u, 1.8), np.full(n_u, 2.2), normal_hint=np.array([0.0, sign, 0.0]), n_profile=8)
                    groove_cutters.append(grv)

        # 2. Five (5) Bold, Deeply Stepped Overlapping Primary Falcon Feathers (Front -Y & Rear +Y!)
        add_crisp_feather(
            [(-9.0, 165.0), (1.0, 186.0), (11.5, 205.0), (21.5, 220.0)],
            10.5, 9.0, 0.6,   13.5, 11.5, 0.6,   17.8, 16.5, 9.2,   7.0, 5.8, 1.5, camber=2.6, carve_undercut=False,
        )
        add_crisp_feather(
            [( 4.0, 146.0), (25.0, 178.0), (49.0, 212.0), (68.0, 245.0)],
            12.8, 11.0, 0.7,  17.8, 15.8, 0.7,   20.2, 18.8, 10.6,  8.2, 6.8, 1.7, camber=3.5, carve_undercut=True,
        )
        add_crisp_feather(
            [(18.0, 132.0), (42.0, 164.0), (64.0, 195.0), (81.5, 221.0)],
            12.4, 10.6, 0.7,  16.8, 14.5, 0.7,   16.8, 15.4,  8.6,  7.6, 6.4, 1.6, camber=3.1, carve_undercut=True,
        )
        add_crisp_feather(
            [(24.0, 118.0), (50.0, 144.0), (72.0, 168.0), (87.2, 188.0)],
            12.0, 10.2, 0.7,  15.8, 13.5, 0.7,   13.4, 12.0,  6.8,  7.2, 5.8, 1.5, camber=2.8, carve_undercut=True,
        )
        add_crisp_feather(
            [(22.0, 104.0), (47.0, 120.0), (67.0, 139.0), (79.8, 156.0)],
            11.2, 9.5, 0.7,   14.2, 11.8, 0.7,   10.2,  9.0,  5.0,  6.5, 5.2, 1.4, camber=2.3, carve_undercut=False,
        )

        # 3. Clean Interior Core Web uniting Front (-Y) and Rear (+Y) primary stack cleanly
        web_poly = [
            (18.0, 106.0), (52.0, 116.0), (73.0, 144.0), (82.0, 178.0),
            (76.0, 210.0), (63.0, 236.0), (42.0, 206.0), (20.0, 196.0), (8.0, 150.0),
        ]
        core_web = _smooth_airfoil_plate_xz(web_poly, half_y_core=12.8, half_y_edge=2.6, bevel_mm=15.0, dome_power=0.65, grid_step_mm=1.0)
        wing_parts.append(core_web)

        wing_base = batch_union(wing_parts)
        if groove_cutters:
            wing_base = batch_diff(wing_base, groove_cutters)

        # 4. Two (2) Bold, Razor-Stepped Sculpted Lower Covert Feathers riding proudly (+5.0 mm!) over the dome!
        covert_parts: List[mf.Manifold] = []
        covert_cuts: List[mf.Manifold] = []
        for ctrl, wlb, wlm, wtb, wtm, yb, ym, yt, tkb, tkm in [
            ([( 8.0, 124.0), (29.0, 139.0), (48.0, 154.0), (64.5, 165.0)], 9.5, 8.2, 11.8, 10.2, 22.8, 24.8, 17.5, 6.2, 5.4),
            ([(16.0, 107.0), (38.0, 119.0), (57.0, 131.0), (72.5, 142.0)], 8.8, 7.6, 10.8,  9.2, 19.6, 21.2, 14.8, 5.6, 4.8),
        ]:
            c_xz = _eval_spline_curve(ctrl, n_samples=40)
            ts = np.linspace(0.0, 1.0, 40)
            env_tip = np.power(1.0 - np.power(ts, 2.6), 0.72)
            wl = (wlb * (1.0 - ts) ** 2 + 2.0 * wlm * ts * (1.0 - ts) + 0.6 * (ts ** 2)) * env_tip + 0.6 * (1.0 - env_tip)
            wt = (wtb * (1.0 - ts) ** 2 + 2.0 * wtm * ts * (1.0 - ts) + 0.6 * (ts ** 2)) * env_tip + 0.6 * (1.0 - env_tip)
            tk = tkb * (1.0 - ts) ** 1.4 + 2.0 * tkm * ts * (1.0 - ts) + 1.3 * (ts ** 2)
            yo = yb * (1.0 - ts) ** 2 + 2.0 * ym * ts * (1.0 - ts) + yt * (ts ** 2)
            cb = 2.6 * np.sin(math.pi * ts)
            for sign in (-1.0, 1.0):
                pts3 = np.stack([c_xz[:, 0], sign * yo, c_xz[:, 1]], axis=-1)
                covert_parts.append(_sweep_avian_feather(pts3, wl, wt, tk, cb, normal_hint=np.array([0.0, sign, 0.0]), n_profile=24))
                p_in = pts3.copy()
                p_in[:, 1] -= sign * (tk * 0.45)
                covert_cuts.append(_sweep_3d_ribbon(p_in, wl + 1.6, np.full(40, 2.2), normal_hint=np.array([0.0, sign, 0.0]), n_profile=8))

        wing_base = batch_diff(wing_base, covert_cuts)
        return batch_union([wing_base] + covert_parts)

    if cfg.version >= 2:
        wing_parts: List[mf.Manifold] = []

        # 1. LIQUID-SMOOTH C2 Organic Covert Wing Shoulder Dome (ZERO stepped rings, ZERO C-ring hose!)
        #    Cradles collar & lower grip smoothly and swells organically into the primary feather root!
        dome_poly = [
            ( -2.0, 108.0),
            ( 24.0,  98.0),
            ( 48.0, 106.0),
            ( 68.0, 126.0),
            ( 77.5, 152.0),
            ( 76.0, 178.0),
            ( 60.0, 198.0),
            ( 36.0, 204.0),
            ( 10.0, 200.0),
            (-12.0, 184.0),
            (-16.5, 162.0),
            (-13.5, 134.0),
        ]
        dome = _smooth_airfoil_plate_xz(
            dome_poly,
            half_y_core=cfg.wing_cup_max_y_mm,
            half_y_edge=4.2,
            bevel_mm=34.0,      # Large bevel_mm -> ONE continuous plump almond shoulder dome across whole belly!
            dome_power=0.58,
            y_center=0.0,
            grid_step_mm=0.95,
        )
        wing_parts.append(dome)

        # Helper: build ONE broad, liquid-smooth asymmetric avian feather on BOTH front (-Y) and rear (+Y)
        def add_avian_feather(
            ctrl_xz: Sequence[Tuple[float, float]],
            wl_b: float, wl_m: float, wl_t: float,
            wt_b: float, wt_m: float, wt_t: float,
            y_b: float, y_m: float, y_t: float,
            tk_b: float, tk_m: float, tk_t: float,
            camber: float = 2.6,
            n_u: int = 44,
        ) -> None:
            c_xz = _eval_spline_curve(ctrl_xz, n_samples=n_u)
            ts = np.linspace(0.0, 1.0, n_u)
            # Graceful broad avian feather envelope (full lush mid-belly, sweeping razor-curved point!)
            env_tip = np.power(1.0 - np.power(ts, 2.8), 0.72)
            wl = (wl_b * (1.0 - ts) ** 2 + 2.0 * wl_m * ts * (1.0 - ts) + wl_t * (ts ** 2)) * env_tip + wl_t * (1.0 - env_tip)
            wt = (wt_b * (1.0 - ts) ** 2 + 2.0 * wt_m * ts * (1.0 - ts) + wt_t * (ts ** 2)) * env_tip + wt_t * (1.0 - env_tip)
            tk = tk_b * (1.0 - ts) ** 1.5 + 2.0 * tk_m * ts * (1.0 - ts) + tk_t * (ts ** 2)
            yo = y_b * (1.0 - ts) ** 2 + 2.0 * y_m * ts * (1.0 - ts) + y_t * (ts ** 2)
            cb = camber * np.sin(math.pi * ts)
            for sign in (-1.0, 1.0):
                pts3 = np.stack([c_xz[:, 0], sign * yo, c_xz[:, 1]], axis=-1)
                f_m = _sweep_avian_feather(
                    pts3, wl, wt, tk, cb,
                    normal_hint=np.array([0.0, sign, 0.0]),
                    n_profile=24,
                )
                wing_parts.append(f_m)

        # 2. Five (5) Broad, Fluidly Overlapping Primary Falcon Feathers sweeping up-right!
        #    Notice how broad they are (total width 26-34 mm at belly!) and progressively stepped
        #    in |Y| so each feather casts a crisp sculptural shadow ledge onto the feather beneath it!
        #    Also traces the exact outer right curve of concept_02 (closes lower-right red sliver!)
        # F1: Innermost upper-left plume hugging right beside the grip
        add_avian_feather(
            [(-8.0, 166.0), (1.0, 186.0), (11.5, 204.0), (21.0, 219.0)],
            11.0, 9.5, 0.7,   14.0, 12.0, 0.7,   16.0, 14.8, 8.0,   7.2, 5.8, 1.4, camber=2.2,
        )
        # F2: Tallest heroic main falcon primary plume!
        add_avian_feather(
            [( 6.0, 146.0), (26.0, 178.0), (49.0, 212.0), (67.5, 244.5)],
            13.5, 11.5, 0.8,  18.5, 16.5, 0.8,   17.8, 16.5, 9.2,   8.2, 6.8, 1.6, camber=3.2,
        )
        # F3: Second broad primary sweeping up-right (deep stepped overlap under F2!)
        add_avian_feather(
            [(18.0, 132.0), (42.0, 164.0), (64.0, 195.0), (80.5, 220.5)],
            13.0, 11.0, 0.8,  17.5, 15.0, 0.8,   15.2, 13.8, 7.6,   7.8, 6.4, 1.5, camber=2.8,
        )
        # F4: Broad outer-mid primary reaching exact outer arc (+87.2, z=188 mm!)
        add_avian_feather(
            [(24.0, 118.0), (50.0, 144.0), (72.0, 168.0), (86.8, 188.0)],
            12.5, 10.5, 0.8,  16.5, 14.0, 0.8,   12.6, 11.2, 6.2,   7.4, 6.0, 1.4, camber=2.5,
        )
        # F5: Lower sweeping outer primary filling the exact lower-right curve (+79.5, z=157 mm!)
        add_avian_feather(
            [(22.0, 106.0), (46.0, 122.0), (66.5, 140.0), (79.5, 157.0)],
            11.5, 9.5, 0.8,   14.5, 12.0, 0.8,   10.2,  8.8, 4.8,   6.8, 5.4, 1.3, camber=2.0,
        )

        # 3. Clean Solid Core Web inside the primary feather stack (at Y=0, tucked well inside feather silhouettes!)
        #    Unites front (-Y) and rear (+Y) primary wings seamlessly along the knuckle arc without ANY ugly C-ring bulge!
        web_poly = [
            (18.0, 110.0), (50.0, 118.0), (72.0, 144.0), (81.5, 178.0),
            (76.0, 210.0), (63.5, 236.0), (42.0, 206.0), (20.0, 196.0), (8.0, 152.0),
        ]
        core_web = _smooth_airfoil_plate_xz(web_poly, half_y_core=14.0, half_y_edge=3.0, bevel_mm=16.0, dome_power=0.65, grid_step_mm=1.0)
        wing_parts.append(core_web)

        # 4. Two (2) Lush, Broad Organic Sculpted Secondary Covert Feathers sweeping gracefully
        #    across the lower plump covert dome (matching ref_02's bold sculpted lower feathers!)
        add_avian_feather(
            [(10.0, 124.0), (30.0, 138.0), (48.0, 152.0), (64.0, 163.0)],
            10.5, 9.0, 0.8,   12.5, 11.0, 0.8,   21.2, 22.8, 16.5,  5.6, 5.0, 1.4, camber=2.4,
        )
        add_avian_feather(
            [(18.0, 108.0), (39.0, 120.0), (57.0, 131.0), (72.0, 141.0)],
            9.5,  8.2, 0.7,   11.5,  9.8, 0.7,   18.4, 19.6, 13.8,  5.2, 4.5, 1.3, camber=2.0,
        )

        return batch_union(wing_parts)

    wing_parts: List[mf.Manifold] = []

    # Helper to sculpt one lush 3D curved falcon feather (symmetric front -Y & back +Y cup halves!)
    def build_curved_feather(
        ctrl_xz: Sequence[Tuple[float, float]],
        w_base: float,
        w_mid: float,
        w_tip: float,
        y_base: float,
        y_mid: float,
        y_tip: float,
        thick_base: float,
        thick_mid: float,
        thick_tip: float,
        n_u: int = 36,
    ) -> List[mf.Manifold]:
        c_xz = _eval_spline_curve(ctrl_xz, n_samples=n_u)
        ts = np.linspace(0.0, 1.0, n_u)
        # Smooth sculpted feather width envelope (full belly, sleek curved spear tip!)
        hw = (w_base * (1.0 - ts) ** 2 + 2.0 * w_mid * ts * (1.0 - ts) + w_tip * (ts ** 2)) * (1.0 - 0.12 * ts ** 4)
        hh = thick_base * (1.0 - ts) ** 1.6 + thick_mid * 2.0 * ts * (1.0 - ts) + thick_tip * (ts ** 2)
        y_off = y_base * (1.0 - ts) ** 2 + 2.0 * y_mid * ts * (1.0 - ts) + y_tip * (ts ** 2)

        res = []
        for sign in (-1.0, 1.0):
            pts3 = np.stack([c_xz[:, 0], sign * y_off, c_xz[:, 1]], axis=-1)
            f_solid = _sweep_3d_ribbon(
                pts3, hw, hh,
                normal_hint=np.array([0.0, sign, 0.0]),
                n_profile=16,
                bevel_power=0.58,
            )
            res.append(f_solid)
        return res

    # 1. Plump Curved Wing Shoulder / Covert Bowl (anchors deeply into collar + cups lower grip!)
    shoulder_poly = [
        ( -4.0, 114.0),
        ( 26.0, 100.0),
        ( 52.0, 108.0),
        ( 70.0, 130.0),
        ( 75.0, 160.0),
        ( 60.0, 186.0),
        ( 34.0, 198.0),
        (  6.0, 196.0),
        (-13.0, 178.0),
        (-15.0, 152.0),
        ( -8.0, 128.0),
    ]
    # Thick lush contoured bowl shell bridging front & rear cleanly across the outer knuckle arc (+X)!
    shoulder = _beveled_plate_xz(
        shoulder_poly,
        half_y_core=cfg.wing_cup_max_y_mm,
        half_y_edge=5.5,
        bevel_inset_mm=15.0,
        y_center=0.0,
    )
    wing_parts.append(shoulder)

    # 2. Five (5) Sweeping Primary Sculpted Wing Feathers fanning up-right (exact tips from ref_02!)
    #    Each successive feather steps slightly outward in |Y| so raking light catches razor-crisp
    #    overlapping feather shadow ledges — zero flat pancake look!
    #    (Measured from concept_02:
    #      F1 inner tip: (+22, z=218)
    #      F2 tallest plume: (+68, z=244)
    #      F3 mid-upper: (+79, z=219)
    #      F4 outer-mid: (+85, z=189)
    #      F5 lower outer: (+80, z=160))
    primary_specs = [
        # (ctrl_xz, w_base, w_mid, w_tip, y_base, y_mid, y_tip, th_b, th_m, th_t)
        ([(-8.0, 164.0), (0.0, 184.0), (10.0, 202.0), (20.5, 217.0)],     16.0, 12.5, 1.0,  16.0, 14.5,  8.5,  7.5, 6.2, 1.6),
        ([( 8.0, 142.0), (28.0, 176.0), (50.0, 212.0), (67.5, 243.5)],    20.0, 16.0, 1.1,  17.5, 16.0, 10.0,  8.5, 7.2, 1.8),
        ([(20.0, 130.0), (44.0, 162.0), (64.0, 194.0), (79.0, 219.5)],    19.0, 15.0, 1.1,  15.5, 14.0,  8.5,  8.2, 6.8, 1.7),
        ([(26.0, 118.0), (52.0, 144.0), (72.0, 168.0), (85.5, 188.5)],    17.5, 13.8, 1.1,  13.0, 11.8,  7.0,  7.8, 6.4, 1.6),
        ([(24.0, 108.0), (48.0, 126.0), (68.0, 144.0), (81.0, 160.0)],    15.5, 12.0, 1.0,  10.5,  9.5,  5.5,  7.2, 5.8, 1.5),
    ]
    for spec in primary_specs:
        wing_parts.extend(build_curved_feather(*spec))

    # 3. Solid Outer Knuckle Rim Bridge uniting Front (-Y) and Rear (+Y) primary feathers into a
    #    lush continuous 3D wing volume (while staying open behind the upper grip!)
    rim_pts = _eval_spline_curve(
        [(20.0, 104.0), (50.0, 118.0), (72.0, 148.0), (78.0, 182.0), (68.0, 215.0), (58.0, 232.0)],
        n_samples=30,
    )
    ts_r = np.linspace(0.0, 1.0, 30)
    rim_3d = np.stack([rim_pts[:, 0], np.zeros(30), rim_pts[:, 1]], axis=-1)
    rim_solid = _sweep_3d_ribbon(
        rim_3d,
        half_w_arr=13.0 * (1.0 - 0.55 * ts_r),
        half_h_arr=16.5 * (1.0 - 0.45 * ts_r),
        normal_hint=np.array([0.0, 1.0, 0.0]),
        n_profile=16,
        bevel_power=0.65,
    )
    wing_parts.append(rim_solid)

    # 4. Two (2) Lush Overlapping Secondary Covert Feathers nestled proud on the lower wing belly!
    #    (Clearly visible in ref_02 / Panel 3 at z = 118..165 mm, projecting boldly in ±Y!)
    covert_specs = [
        ([(14.0, 120.0), (34.0, 134.0), (50.0, 148.0), (62.5, 158.0)], 11.5, 9.2, 1.0,  21.5, 22.5, 16.5,  5.5, 4.8, 1.4),
        ([(20.0, 107.0), (42.0, 118.0), (58.0, 129.0), (71.0, 139.0)], 10.5, 8.2, 1.0,  19.0, 19.5, 14.0,  5.0, 4.4, 1.3),
    ]
    for spec in covert_specs:
        wing_parts.extend(build_curved_feather(*spec))

    # 5. Carve a clean cylindrical clearance relief along the upper-left grip pocket (z > 180) so
    #    the sculpted wing shoulder frames the laced grip cleanly without swallowing the diamond lacing!
    wing_m = batch_union(wing_parts)
    return wing_m


# ==============================================================================
# 5B. BRANCH B: LOCAL RTX 3090 HUNYUAN3D-2 SCULPTED 3D FALCON WING CUP
# ==============================================================================
def build_hy3d_falcon_wing(cfg: FavoniusConfig) -> mf.Manifold:
    """
    Place & scale the locally sculpted RTX 3090 Hunyuan3D-2 bilaterally Y-symmetrized
    Falcon Wing Cup seamlessly onto the guard collar and grip!
    """
    wing_stl = ORGANIC_DIR / "wing_cup_hy3d_clean.stl"
    m = _load_manifold(wing_stl)
    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    z0, z1 = bb[2], bb[5]
    h_cur = max(1e-4, z1 - z0)
    sc = cfg.hy3d_wing_height_mm / h_cur
    m = m.translate([-cx, -cy, -z0]).scale([sc, sc * cfg.hy3d_wing_y_scale, sc])
    m = m.translate([cfg.hy3d_wing_x_shift_mm, 0.0, cfg.hy3d_wing_z_base_mm])
    return m


# ==============================================================================
# 6. HERO EAGLE HEAD POMMEL (LOCAL RTX 3090 HUNYUAN3D-2 Y-SYMMETRIZED SCULPT)
# ==============================================================================
def build_parametric_eagle_pommel(cfg: FavoniusConfig) -> mf.Manifold:
    """
    100% Pure Parametric CAD Sculpted Heraldic Favonius Eagle Head Pommel (`Z_hilt = 330 .. 390 mm`).
    ZERO neural/AI generated mesh — silky-smooth, crisp collector metalwork from ALL 360°
    (Front Profile 0°, Front 3/4, Dead-On Beak 90°, Rear Nape -135°, Dead-Back -90°, Top-Down)!
    """
    parts: List[mf.Manifold] = []
    cuts: List[mf.Manifold] = []

    # 1. Silky-Smooth Contoured Avian Neck & Cranium Dome Loft (Z = 330 .. 388.5 mm)
    #    Each station: (z, cx, rx_front, rx_back, ry_half) -> egg-shaped sleek avian skull & proud neck!
    skull_stations = [
        # z,     cx,   rx_f,  rx_b,   ry
        (329.0,  0.0,  21.5,  21.5,  21.5),  # Embedded cleanly inside Ø45.6 chalice lip
        (333.5,  0.2,  22.6,  22.2,  22.0),  # Full flared collar base
        (341.0,  0.6,  21.8,  21.2,  21.0),  # Lower scalloped neck
        (349.5,  1.2,  20.6,  19.8,  19.6),  # Mid proud neck
        (357.5,  2.2,  20.4,  18.8,  18.6),  # Upper throat / jaw base
        (365.0,  4.0,  21.2,  18.4,  18.2),  # Full cheek volume
        (372.0,  5.5,  21.8,  18.0,  17.4),  # Eye / cheekbone level
        (378.5,  5.0,  19.5,  17.4,  15.2),  # Forehead / brow crown
        (383.5,  3.2,  14.8,  15.2,  11.8),  # Upper skull vault
        (386.8,  1.8,   9.2,  10.8,   7.4),  # Crown ridge
        (388.5,  1.0,   3.2,   4.0,   2.6),  # Smooth closed crown apex
    ]
    # Interpolate smoothly with cubic spline along Z for liquid C2 surfacing (44 vertical rings x 48 radial pts!)
    s_arr = np.asarray(skull_stations, dtype=np.float64)
    z_ctrl = s_arr[:, 0]
    z_dense = np.linspace(z_ctrl[0], z_ctrl[-1], 44)
    cx_d = CubicSpline(z_ctrl, s_arr[:, 1])(z_dense)
    rxf_d = CubicSpline(z_ctrl, s_arr[:, 2])(z_dense)
    rxb_d = CubicSpline(z_ctrl, s_arr[:, 3])(z_dense)
    ry_d = CubicSpline(z_ctrl, s_arr[:, 4])(z_dense)

    th = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ct, st = np.cos(th), np.sin(th)
    skull_rings: List[np.ndarray] = []
    for i in range(len(z_dense)):
        # Asymmetric front (+X) vs back (-X) sleek avian cross-section + slight dorsal skull ridge taper
        rx = np.where(ct >= 0.0, rxf_d[i], rxb_d[i])
        # Subtle avian cheek sleekness (narrows gently toward front brow & sleek oval nape!)
        taper_y = 1.0 - 0.14 * np.maximum(0.0, ct) - 0.06 * np.maximum(0.0, -ct)
        xs = cx_d[i] + rx * ct
        ys = ry_d[i] * taper_y * st
        zs = np.full_like(xs, z_dense[i])
        skull_rings.append(np.stack([xs, ys, zs], axis=-1))
    parts.append(loft_rings_manifold(skull_rings, cap_start=True, cap_end=True))

    # 2. Fierce Sculpted Hooked Raptor Upper Beak (Maxilla) — faceted heraldic falcon profile!
    #    Centerline sweeps from brow/cere (x=15, z=374) -> arched culmen (x=36, z=366.5) -> sharp hooked tip (x=46, z=355.5)
    beak_ctrl = [
        (13.0, 373.0),
        (24.0, 372.5),
        (34.5, 369.0),
        (41.8, 363.2),
        (45.6, 355.8),
    ]
    b_xz = _eval_spline_curve(beak_ctrl, n_samples=32)
    ts_b = np.linspace(0.0, 1.0, 32)
    b_rings: List[np.ndarray] = []
    # 20-pt gothic-arch / triangular-crowned raptor beak cross-section (sharp top dorsal ridge, sleek beveled sides, crisp flat/concave bottom!)
    u_prof = np.linspace(0.0, 2.0 * math.pi, 20, endpoint=False)
    # Build custom raptor cross-section in local (side_y, up_n):
    #   Top half (sin >= 0): pointed gothic culmen arch peaking sharply at sin=1
    #   Bottom half (sin < 0): clean slightly arched tomial underside
    tang_b = np.gradient(b_xz, axis=0)
    tang_b /= np.maximum(np.linalg.norm(tang_b, axis=1, keepdims=True), 1e-6)
    for i in range(len(ts_b)):
        t = ts_b[i]
        # Half-width in Y: broad 11.2 mm at cere -> sleek 0.55 mm razor-hooked tip!
        wy = 11.2 * ((1.0 - t) ** 1.30) + 0.55
        # Upper culmen height & lower tomial depth
        hu = 7.8 * ((1.0 - t) ** 1.15) + 0.50
        hd = 4.6 * ((1.0 - t) ** 1.25) + 0.45
        # Local upward normal in XZ plane orthogonal to beak tangent (tx, tz) -> (-tz, tx)
        tx, tz = tang_b[i, 0], tang_b[i, 1]
        nx, nz = -tz, tx
        if nz < 0:
            nx, nz = -nx, -nz
        cy_p = np.cos(u_prof)
        sn_p = np.sin(u_prof)
        # Sharp raptor culmen peak on top (sn > 0 -> pinch width near crest!)
        pinch = np.where(sn_p > 0.0, 1.0 - 0.42 * (np.maximum(0.0, sn_p) ** 1.4), 1.0)
        ly = wy * cy_p * pinch
        ln = np.where(sn_p >= 0.0, hu * (np.maximum(0.0, sn_p) ** 0.82), -hd * (np.maximum(0.0, -sn_p) ** 0.72))
        px = b_xz[i, 0] + ln * nx
        pz = b_xz[i, 1] + ln * nz
        b_rings.append(np.stack([px, ly, pz], axis=-1))
    parts.append(loft_rings_manifold(b_rings, cap_start=True, cap_end=True))

    # 3. Clean Tucked Lower Mandible / Jaw (smoothly bridges throat under upper beak — ZERO square chin block!)
    jaw_ctrl = [(13.0, 363.5), (24.5, 362.5), (33.5, 360.5), (37.8, 358.8)]
    j_xz = _eval_spline_curve(jaw_ctrl, n_samples=22)
    ts_j = np.linspace(0.0, 1.0, 22)
    tang_j = np.gradient(j_xz, axis=0)
    tang_j /= np.maximum(np.linalg.norm(tang_j, axis=1, keepdims=True), 1e-6)
    j_rings: List[np.ndarray] = []
    for i in range(len(ts_j)):
        t = ts_j[i]
        wy = 9.0 * ((1.0 - t) ** 1.25) + 0.7
        h_j = 4.2 * ((1.0 - t) ** 1.2) + 0.5
        tx, tz = tang_j[i, 0], tang_j[i, 1]
        nx, nz = -tz, tx
        if nz < 0:
            nx, nz = -nx, -nz
        ly = wy * np.cos(u_prof)
        ln = h_j * np.sin(u_prof)
        j_rings.append(np.stack([j_xz[i, 0] + ln * nx, ly, j_xz[i, 1] + ln * nz], axis=-1))
    parts.append(loft_rings_manifold(j_rings, cap_start=True, cap_end=True))

    # Crisp mouth-line / lower beak shadow crease between upper & lower mandible
    for sign in (-1.0, 1.0):
        m_pts = np.array([
            [20.0, sign * 9.5, 365.5],
            [29.0, sign * 7.2, 364.2],
            [37.0, sign * 4.0, 361.5],
        ], dtype=np.float64)
        cuts.append(_sweep_3d_ribbon(m_pts, np.full(3, 1.1), np.full(3, 2.2), normal_hint=np.array([0.0, sign, 0.0]), n_profile=8))

    # 4. Fierce Swept Supraorbital Brow Ridges + Clean Recessed Eye Orbits + Crisp Eye Beads (±Y bilateral!)
    for sign in (-1.0, 1.0):
        # Swept arched avian brow crest framing the eye cleanly from beak cere back to temple
        brow_pts = _eval_spline_curve([
            (27.5, sign *  7.2, 373.5),
            (22.0, sign * 12.6, 376.8),
            (14.5, sign * 15.8, 377.4),
            ( 6.0, sign * 16.4, 375.5),
            (-2.0, sign * 15.0, 373.2),
        ], n_samples=26)
        ts_br = np.linspace(0.0, 1.0, 26)
        hw_br = 2.6 * np.sin(math.pi * ts_br) ** 0.65 + 0.9
        hh_br = 3.2 * np.sin(math.pi * ts_br) ** 0.70 + 0.8
        parts.append(_sweep_3d_ribbon(brow_pts, hw_br, hh_br, normal_hint=np.array([0.0, sign, 0.0]), n_profile=12, bevel_power=0.6))

        # Subtle smooth elliptical eye socket depression right under the brow arch
        orb = mf.Manifold.sphere(4.6, circular_segments=24).scale([1.22, 0.65, 0.95]).translate([17.5, sign * 16.8, 371.6])
        cuts.append(orb)

    # 5. Razor-Sleek Swept-Back Heraldic Crown Feather Plumes (Streamlined along -X, ZERO sideways airplane flaps!)
    #    - Central Upper Crown Crest sweeping cleanly from top of skull to (-22, z=387.5)!
    c_top_xz = _eval_spline_curve([(11.0, 384.0), (0.0, 386.8), (-11.0, 387.6), (-22.0, 387.8)], n_samples=28)
    ts_c = np.linspace(0.0, 1.0, 28)
    c_top_3d = np.stack([c_top_xz[:, 0], np.zeros(28), c_top_xz[:, 1]], axis=-1)
    parts.append(_sweep_3d_ribbon(
        c_top_3d,
        half_w_arr=8.2 * ((1.0 - ts_c) ** 1.15) + 0.65,   # Height in Z
        half_h_arr=9.5 * ((1.0 - ts_c) ** 1.25) + 0.85,   # Sleek narrow width in ±Y!
        normal_hint=np.array([0.0, 1.0, 0.0]),
        n_profile=16,
        bevel_power=0.58,
    ))

    #    - Lower Swept Crown Spike (exact iconic twin-spike eagle silhouette at (-27, z=372),
    #      streamlined tightly in ±Y so dead-back -90° looks sleek & aerodynamic — ZERO sideways wings!)
    c_low_xz = _eval_spline_curve([(6.0, 375.5), (-6.0, 376.5), (-17.5, 375.0), (-27.0, 372.0)], n_samples=28)
    c_low_3d = np.stack([c_low_xz[:, 0], np.zeros(28), c_low_xz[:, 1]], axis=-1)
    parts.append(_sweep_3d_ribbon(
        c_low_3d,
        half_w_arr=6.8 * ((1.0 - ts_c) ** 1.10) + 0.60,
        half_h_arr=11.5 * ((1.0 - ts_c) ** 1.35) + 0.85,
        normal_hint=np.array([0.0, 1.0, 0.0]),
        n_profile=16,
        bevel_power=0.58,
    ))

    #    - Twin Sleek Sculpted Temple-to-Nape Cheek Plumes hugging tightly along the skull contour (±Y)
    for sign in (-1.0, 1.0):
        t_pts = _eval_spline_curve([
            ( 8.0, sign * 15.2, 375.0),
            (-2.0, sign * 14.5, 374.5),
            (-12.5, sign * 11.2, 373.0),
            (-21.5, sign *  5.5, 371.0),
        ], n_samples=24)
        ts_t = np.linspace(0.0, 1.0, 24)
        parts.append(_sweep_3d_ribbon(
            t_pts,
            half_w_arr=4.6 * ((1.0 - ts_t) ** 0.95) + 0.6,
            half_h_arr=3.4 * ((1.0 - ts_t) ** 1.15) + 0.6,
            normal_hint=np.array([0.0, sign, 0.0]),
            n_profile=12,
            bevel_power=0.6,
        ))

    #    - Clean Central Dorsal Nape Feather Crest flowing gracefully down the back of the neck (makes -90° back regal!)
    nape_pts = _eval_spline_curve([
        (-13.0, 0.0, 375.0),
        (-18.5, 0.0, 366.0),
        (-20.2, 0.0, 354.0),
        (-21.5, 0.0, 342.0),
    ], n_samples=24)
    ts_n = np.linspace(0.0, 1.0, 24)
    parts.append(_sweep_3d_ribbon(
        nape_pts,
        half_w_arr=4.5 * np.sin(math.pi * ts_n) ** 0.6 + 1.2,
        half_h_arr=6.5 * np.sin(math.pi * ts_n) ** 0.7 + 1.5,
        normal_hint=np.array([0.0, 1.0, 0.0]),
        n_profile=14,
        bevel_power=0.65,
    ))

    # 6. Iconic Favonius Double-Tiered 360° Scalloped Zig-Zag Neck Feather Collar!
    #    Matches ref_02's two crisp geometric zig-zag feather bands cleanly around the entire 360° neck!
    def add_feather_collar_ring(n_feathers: int, z_top: float, z_bot: float, r_top_x: float, r_top_y: float, r_bot_x: float, r_bot_y: float, cx_off: float, proud_mm: float, phase_rad: float = 0.0):
        for k in range(n_feathers):
            ang = phase_rad + (2.0 * math.pi * k) / n_feathers
            ca, sa = math.cos(ang), math.sin(ang)
            # Each sculpted heraldic feather chevron tapers from broad root at z_top to crisp V-point at z_bot!
            ts_f = np.linspace(0.0, 1.0, 16)
            pts_f = np.zeros((16, 3), dtype=np.float64)
            for j, t in enumerate(ts_f):
                zf = z_top + (z_bot - z_top) * t
                rx = r_top_x * (1.0 - t) + r_bot_x * t
                ry = r_top_y * (1.0 - t) + r_bot_y * t
                # Gently flare outward near bottom V-tip for crisp cast shadow!
                flare = proud_mm * (0.25 + 0.75 * math.sin(math.pi * t * 0.85))
                pts_f[j, 0] = cx_off + (rx + flare * 0.65) * ca
                pts_f[j, 1] = (ry + flare * 0.65) * sa
                pts_f[j, 2] = zf
            # Width tapers crisply to a sharp geometric zig-zag chevron point at z_bot!
            w_base = (math.pi * 0.5 * (r_top_x + r_top_y) / n_feathers) * 1.18
            hw_f = w_base * (1.0 - 0.88 * (ts_f ** 1.25))
            hh_f = np.full(16, proud_mm * 0.85) * (1.0 - 0.55 * (ts_f ** 1.6))
            parts.append(_sweep_3d_ribbon(pts_f, hw_f, hh_f, normal_hint=np.array([ca, sa, 0.0]), n_profile=10, bevel_power=0.55))

    # Upper Tier: Cheek & Upper Neck Plumage Ruff (8 crisp heraldic feathers wrapping cleanly 360°)
    add_feather_collar_ring(n_feathers=8, z_top=364.5, z_bot=351.0, r_top_x=19.8, r_top_y=18.2, r_bot_x=20.6, r_bot_y=19.2, cx_off=2.2, proud_mm=3.0, phase_rad=math.pi / 8.0)
    # Lower Tier: Iconic Base Zig-Zag Scalloped Neck Collar directly above bolster chalice (8 alternating chevrons!)
    add_feather_collar_ring(n_feathers=8, z_top=349.5, z_bot=334.5, r_top_x=20.4, r_top_y=19.4, r_bot_x=22.4, r_bot_y=21.8, cx_off=0.5, proud_mm=3.2, phase_rad=0.0)

    # Assemble base eagle, carve smooth eye sockets & beak crease, THEN union crisp raised eye beads!
    eagle = batch_union(parts)
    if cuts:
        eagle = batch_diff(eagle, cuts)

    # Crisp raised sculpted eagle eye beads nested cleanly inside the smooth eye orbits!
    eyes: List[mf.Manifold] = []
    for sign in (-1.0, 1.0):
        bead = mf.Manifold.sphere(2.65, circular_segments=24).scale([1.15, 0.82, 0.96]).translate([17.4, sign * 14.9, 371.5])
        eyes.append(bead)
    eagle = batch_union([eagle] + eyes)
    return eagle


def build_eagle_pommel(cfg: FavoniusConfig) -> mf.Manifold:
    """
    Build the Favonius Eagle Head Pommel (`Z_hilt = 330 .. 390.5 mm`):
      - v6 (`R06` Final Production Master): Local RTX 3090 4-View Hunyuan3D-2mv (`front+left+back+right`)
        Y-symmetrized Eagle Head (Side IoU=94.3%, Front IoU=94.6%, silky-smooth all 360°, $0 / ZERO Tripo!),
        neck-centered precisely onto the Ø45.6 mm lathe-turned bolster chalice!
      - v5 (`R05`): Pure parametric CAD eagle experiment
      - v1..v4 (`R01..R04`): Earlier single-view Hy3D-2 sculpt
    """
    if cfg.version >= 6:
        eagle_4v_stl = ORGANIC_DIR / "eagle_head_4view_mv_clean.stl"
        m = _load_manifold(eagle_4v_stl)
        mv = m.to_mesh()
        pts = np.asarray(mv.vert_properties[:, :3], dtype=np.float64)
        z0, z1 = float(pts[:, 2].min()), float(pts[:, 2].max())
        # Measure exact lower neck cylinder center & Y-width so eagle sits dead-centered on bolster!
        neck_pts = pts[pts[:, 2] <= z0 + 0.22 * (z1 - z0)]
        neck_cx = 0.5 * (float(neck_pts[:, 0].min()) + float(neck_pts[:, 0].max()))
        neck_ry = 0.5 * (float(neck_pts[:, 1].max()) - float(neck_pts[:, 1].min()))
        sc_xz = cfg.eagle_height_mm / max(1e-4, z1 - z0)
        sc_y = float(np.clip(22.8 / max(10.0, neck_ry), sc_xz * 0.90, sc_xz * 1.10))
        m = m.translate([-neck_cx, 0.0, -z0]).scale([sc_xz, sc_y, sc_xz])
        m = m.translate([cfg.eagle_x_shift_mm, 0.0, cfg.eagle_z_base_mm])
        if cfg.version >= 7:
            # R07 FIX: ZERO oversized outer plug ring! Only an internal R=17.2 mm core tenon tucked
            # completely INSIDE the eagle's R=22.3..26.2 mm scalloped feather skirt so EVERY SINGLE
            # lower feather all the way around 360° hangs proudly OVER the R=20.4 mm bolster ring
            # below it with ZERO mesh-through-mesh clipping!
            inner_core = mf.Manifold.cylinder(14.0, 17.2, 17.2, circular_segments=40).translate([0.0, 0.0, 328.5])
            return batch_union([m, inner_core])
        plug = mf.Manifold.cylinder(9.0, 22.8, 24.4, circular_segments=48).scale([1.04, 0.98, 1.0]).translate([0.0, 0.0, 328.5])
        return batch_union([m, plug])

    if cfg.version == 5:
        return build_parametric_eagle_pommel(cfg)

    eagle_stl = ORGANIC_DIR / "eagle_head_hy3d_clean.stl"
    m = _load_manifold(eagle_stl)
    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    z0, z1 = bb[2], bb[5]
    h_cur = max(1e-4, z1 - z0)
    sc = cfg.eagle_height_mm / h_cur
    m = m.translate([-cx, -cy, -z0]).scale([sc, sc * cfg.eagle_y_scale, sc])
    m = m.translate([cfg.eagle_x_shift_mm, 0.0, cfg.eagle_z_base_mm])

    if cfg.version >= 3:
        # Clean silky-smooth ZBrush eagle finish: gentle crest polish + 3-pass bilateral normal fairing
        # (eliminates marching-cubes nape ridges caught on 3D Plate Audit!) + crisp hooked-beak undercut
        # + sculpted eye socket & eye bead on BOTH ±Y faces!
        m = sharpen_bone_crests_mesh(
            m,
            strength=0.55,
            iters=1,
            max_step_mm=0.22,
            bilateral_iters=4,
            bilateral_sigma_n=0.24,
        )
        # Crisp hooked-beak undercut & jaw recess (tightly sculpted under raptor beak at x=35.5, z=353.2!)
        beak_cut = mf.Manifold.cylinder(44.0, 4.4, 4.4, circular_segments=28, center=True).rotate([90.0, 0.0, 0.0])
        beak_cut = beak_cut.translate([35.5, 0.0, 353.2])
        m = m - beak_cut

        # Subtle sculpted eye socket shadow ring + crisp raised eagle eye bead on BOTH ±Y sides (at x=18.5, z=370.5)!
        eye_cuts: List[mf.Manifold] = []
        eye_beads: List[mf.Manifold] = []
        for sign in (-1.0, 1.0):
            ring_out = mf.CrossSection.circle(4.4, circular_segments=28)
            ring_in = mf.CrossSection.circle(2.5, circular_segments=28)
            sock = mf.Manifold.extrude(ring_out - ring_in, 5.5).translate([0.0, 0.0, -2.75]).rotate([90.0, 0.0, 0.0])
            sock = sock.translate([18.5, sign * 15.6, 370.5])
            eye_cuts.append(sock)
            bead = mf.Manifold.sphere(2.45, circular_segments=20).scale([1.15, 0.85, 1.0]).translate([18.5, sign * 14.8, 370.5])
            eye_beads.append(bead)
        m = batch_diff(m, eye_cuts)
        m = batch_union([m] + eye_beads)
        return m

    if cfg.version >= 2:
        # 1. Curvature-gated crest sharpening (pops brow overhang, eye rim, beak edge, cheek & neck scallops!)
        m = sharpen_bone_crests_mesh(
            m,
            strength=1.60,
            iters=3,
            max_step_mm=0.65,
            bilateral_iters=2,
            bilateral_sigma_n=0.18,
        )

        # 2. Razor-sharp twin swept-back crown feather spikes blended cleanly onto eagle crown!
        #    (Gives the iconic needle-sharp swept crown silhouette from ref_02!)
        spikes: List[mf.Manifold] = []
        for ctrl, wb, wm, wt, tk in [
            ([(-4.0, 383.0), (-14.0, 385.0), (-24.0, 386.5)], 5.8, 3.8, 0.45, 4.4),
            ([(-8.0, 374.0), (-18.5, 374.0), (-29.5, 371.5)], 5.4, 3.5, 0.45, 4.0),
        ]:
            c_xz = _eval_spline_curve(ctrl, n_samples=22)
            ts = np.linspace(0.0, 1.0, 22)
            pts3 = np.stack([c_xz[:, 0], np.zeros(22), c_xz[:, 1]], axis=-1)
            hw = wb * (1.0 - ts) ** 2 + 2.0 * wm * ts * (1.0 - ts) + wt * (ts ** 2)
            hh = tk * (1.0 - 0.82 * ts)
            spikes.append(_sweep_3d_ribbon(pts3, hw, hh, normal_hint=np.array([0.0, 1.0, 0.0]), n_profile=12, bevel_power=0.62))

        m = batch_union([m] + spikes)

        # 3. Crisp hooked-beak lower throat undercut (sharpens raptor beak hook silhouette!)
        beak_cut = mf.Manifold.cylinder(40.0, 4.2, 4.2, circular_segments=28, center=True).rotate([90.0, 0.0, 0.0])
        beak_cut = beak_cut.translate([36.0, 0.0, 353.5])
        m = m - beak_cut

    return m


def build_adult_hand_clearance_envelope(z_offset_mm: float = 0.0) -> mf.Manifold:
    """
    Build a canonical 3D 95th-percentile Adult Gloved Fist Clearance Envelope wrapped around
    the Favonius Sword handle (`Z_hilt = 128 .. 264 mm`, 136 mm tall):
      - Inner clearance bore: Ø32.0 mm (R=16.0 mm, clears the Ø27.6 mm diamond-laced grip!)
      - Outer curled-finger/knuckle envelope:
          * +X (knuckles): extends to X = +44.5 mm (+30.5 mm clear radial room outside grip!)
          * ±Y (front/back curled fingers): extends to Y = ±41.0 mm (+27.0 mm clear finger wrap!)
          * -X (palm / thumb wrap): extends to X = -36.0 mm (100% open entry side!)
    Any real hilt that has `0.0000 mm^3` intersection with this envelope guarantees an adult
    cosplayer (even in gloves!) can slide their hand in and grip the handle comfortably!
    """
    # Build smooth super-elliptical rounded fist sleeve in XY, extruded over Z = [128, 264]
    th = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    ct, st = np.cos(th), np.sin(th)
    # Asymmetric X: +44.5 mm knuckles on +X, -36.0 mm palm/thumb on -X; ±41.0 mm curled fingers on ±Y
    rx = np.where(ct >= 0.0, 44.5, 36.0)
    ry = 41.0
    outer_pts = [(float(rx[i] * ct[i]), float(ry * st[i])) for i in range(len(th))]
    inner_pts = [(float(16.0 * ct[i]), float(16.0 * st[i])) for i in range(len(th))][::-1]  # CW hole!
    cs = mf.CrossSection([outer_pts, inner_pts])
    env = mf.Manifold.extrude(cs, 136.0).translate([0.0, 0.0, 128.0 + z_offset_mm])
    return env


# ==============================================================================
# MASTER ASSEMBLY (HILT AUTOLAB MODE OR FULL 1050 mm SWORD MODE)
# ==============================================================================
def assemble_favonius_sword(cfg: FavoniusConfig, full_blade: bool = False, include_dowel_bore: bool = False) -> Tuple[mf.Manifold, Dict[str, Any]]:
    t0 = time.time()
    blade = build_blade_and_filigree(cfg, full_blade=full_blade)
    collar = build_guard_collar(cfg)
    grip_bolster = build_grip_and_bolster(cfg)
    eagle = build_eagle_pommel(cfg)

    if cfg.version >= 8:
        # R08: ONE unified continuous curved wing basket (replaces separate crescent + stone wing!)
        wing_basket = build_unified_curved_wing_basket(cfg)
        solid = batch_union([blade, collar, grip_bolster, wing_basket, eagle])
    else:
        crescent = build_crescent_plume_fin(cfg)
        if cfg.wing_engine == "hy3d":
            wing = build_hy3d_falcon_wing(cfg)
        else:
            wing = build_parametric_falcon_wing(cfg)
        solid = batch_union([blade, collar, grip_bolster, crescent, wing, eagle])

    # Keep only the single monolithic sword body (zero stray slivers!)
    parts = solid.decompose()
    if len(parts) > 1:
        parts.sort(key=lambda p: p.volume(), reverse=True)
        solid = parts[0]

    # In Hilt AutoLab evaluation mode, trim cleanly at exact flat Z_hilt = 0.0 mm
    if not full_blade:
        bb = solid.bounding_box()
        clip_box = mf.Manifold.cube([bb[3] - bb[0] + 40.0, bb[4] - bb[1] + 40.0, bb[5] + 40.0]).translate(
            [bb[0] - 20.0, bb[1] - 20.0, 0.0]
        )
        solid = solid ^ clip_box
        parts = solid.decompose()
        if len(parts) > 1:
            parts.sort(key=lambda p: p.volume(), reverse=True)
            solid = parts[0]

    # Translate full sword so Z_min = 0.0 mm (blade tip at Z=0, eagle crown at Z=1050 mm!)
    if full_blade:
        bb = solid.bounding_box()
        solid = solid.translate([0.0, 0.0, -bb[2]])
        if include_dowel_bore:
            # Cut internal Ø13.30 mm (1/2" wooden dowel) core channel from Z=265 to Z=975 mm!
            bore_h = cfg.dowel_z_top_full_mm - cfg.dowel_z_bot_full_mm
            bore = mf.Manifold.cylinder(bore_h, 0.5 * cfg.dowel_bore_diam_mm, 0.5 * cfg.dowel_bore_diam_mm, circular_segments=48)
            bore = bore.translate([0.0, 0.0, cfg.dowel_z_bot_full_mm])
            solid = solid - bore

    bb = solid.bounding_box()
    meta = {
        "round_id": cfg.round_id,
        "wing_engine": cfg.wing_engine,
        "full_blade": full_blade,
        "include_dowel_bore": include_dowel_bore,
        "bbox_mm": [round(float(x), 2) for x in bb],
        "size_mm": [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)],
        "tris": int(solid.num_tri()),
        "build_s": round(time.time() - t0, 2),
    }
    return solid, meta


def main() -> None:
    ap = argparse.ArgumentParser(description="Favonius Sword (Genshin Impact) AutoLab CAD Builder")
    ap.add_argument("--mode", choices=["hilt", "full"], default="hilt")
    ap.add_argument("--round", default="R01A")
    ap.add_argument("--evaluate", action="store_true", help="Run full AutoLabSession evaluation (QA + renders + CV diffs)")
    ap.add_argument("--samples", type=int, default=32)
    args = ap.parse_args()

    cfg = get_config(args.round)
    full_blade = args.mode == "full"
    solid, meta = assemble_favonius_sword(cfg, full_blade=full_blade, include_dowel_bore=full_blade)

    if not full_blade:
        sess = AutoLabSession(
            session_dir=HILT_SESSION_DIR,
            asset_id="Favonius_Sword_Hilt",
            concept_img=CONCEPT_DIR / "concept_02_hilt_ortho_front.png",
            domain="organic",
            target_height_mm=cfg.hilt_height_mm,
        )
        rdir = sess.round_dir(cfg.round_id)
        out_stl = rdir / f"Favonius_Sword_Hilt_{cfg.round_id}.stl"
        export_binary_stl_from_manifold(solid, out_stl)
        qa = audit_prop_stl(out_stl)
        print(f"[{cfg.round_id}] Exported {out_stl.name}: {meta['size_mm']} mm, tris={qa['triangles']:,}, closed={qa['is_closed_manifold']}, islands={qa['islands']} ({meta['build_s']}s)")
        (rdir / "build_meta.json").write_text(json.dumps({**meta, "config": cfg.to_dict(), "qa": qa}, indent=2), encoding="utf-8")

        if args.evaluate:
            ev = sess.evaluate_round(cfg.round_id, out_stl, render_samples=args.samples)
            print(f"[{cfg.round_id}] EVAL: Sil_IoU={ev['silhouette_iou']} | Interior={ev['composite_interior_score']} | Bottleneck={ev['bottleneck'].get('stage')}")
    else:
        out_stl = FULL_SWORD_DIR / f"Favonius_Sword_Full_1050mm_{cfg.round_id}.stl"
        export_binary_stl_from_manifold(solid, out_stl)
        qa = audit_prop_stl(out_stl)
        print(f"[FULL {cfg.round_id}] Exported {out_stl.name}: {meta['size_mm']} mm, tris={qa['triangles']:,}, closed={qa['is_closed_manifold']}, islands={qa['islands']} ({meta['build_s']}s)")


if __name__ == "__main__":
    main()
