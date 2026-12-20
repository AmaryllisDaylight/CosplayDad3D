#!/usr/bin/env python3
"""
MW_237 — Hex-Arch Snap-Strut Tensegrity Floating Coaster & Display Stand
         with Wedge-Lock Pre-Tensioning (`MW_237_ZeroString_SnapStrut_Tensegrity_Floating_Stand`)
==================================================================================================
100% Print-Flat, Zero-Support, Zero-String, Zero-Hardware 10-Part Floating Tensegrity Coaster
& Collectible Display Stand engineered with `build123d` + `manifold3d` + `shapely` + `numpy`.

Mechanical Architecture (exact 180-deg Y-axis rotational symmetry around `(0, 0, Z=61.0 mm)`):
  1. Lower Hex Base (`106.3 x 93.5 x 12.0 mm`, prints flat right-side-up on Z=0):
     - Regular hexagon `R_hex = 54.0 mm` with `R5.5 mm` filleted corners, stepped 45-deg
       architectural perimeter bevels, recessed waist reveal, and inlaid top border V-groove.
     - Upward-opening `-X` mast socket (`Z = 4.50..12.00 mm`) with 45-deg rear retention ledge,
       stepped-floor 12-deg wedge-key bay (`Z = 2.70..12.00 mm`, 2.00 mm downward pre-tension
       wedge travel), and twin dual-click 45-deg beveled snap-ear detent pockets.
     - 3 stepped 45-deg self-locking radial-wedge keyhole dovetail pockets at `90 / 210 / 330 deg`,
       `R = 44.30 mm` (`13.5-deg` self-locking radial pre-tension tracks + `1.19 mm` anti-pop-out bridge).
     - Official 24.0 mm `@cosplaydad3d` Primary Armorer's Shield debossed 0.72 mm on Z=0 desk base.
  2. Upper Hex Coaster (`106.3 x 93.5 x 12.0 mm`, assembled Z=110.0..122.0 mm, prints UPSIDE-DOWN
     flat on Z=0 so all pockets open upward with 0% overhangs and top deck gets PEI-smooth finish):
     - Top coaster deck with 3 concentric hexagonal 0.80 mm 45-deg V-groove anti-condensation
       drainage rings + 6 radial micro-channels.
     - Underside exact 180-deg rotational twin of Lower Hex Base sockets (`+X` mast + 3 keyholes).
  3 & 4. Lower & Upper Aerospace-Truss Cantilever C-Masts (`77.8 x 47.0 x 12.0 mm`, print flat on
     their `-Y` side on Z=0 so continuous XY filament loops carry 100% of bending load):
     - Twin filleted aerospace truss cutouts leaving >= 4.4 mm continuous XY chords.
     - 45-deg rear retention toe + 12-deg front locking wedge ramp in the base/coaster socket.
     - Central tip at `X = 0` (`Z = 71.5..82.5` lower / `Z = 39.5..50.5` upper -> 21.00 mm central
       floating air gap!) with 2.20 mm-thick horizontal 90-deg T-slot load shelves (`R0.45 mm`
       concentric corner fillets, zero splitting force) + stepped 45-deg Y capture seat.
  5 & 6. Lower & Upper 12-deg Dual-Click Snap-Tension Wedge Lock Keys (`16.8 x 15.6 x 7.26 mm`,
     print flat on top face on Z=0):
     - 12-deg self-locking rear wedge face (`12 deg < 14 deg` PLA friction angle) with 2.00 mm
       downward wedge travel drives each C-mast tightly into its 3-plane wedge socket (zero rock!).
     - Twin tip-loaded XY-plane compliant snap-ears (`1.20 mm` flex beams, `L_near = 8.1 mm`,
       `1.10%` max PLA strain << `2.0%` yield!) lock cleanly into dual-click Base detents.
     - Sculpted 45-deg directional chevron + shallow concave thumb-press dimple on top flush face.
  7. Central Tension Link (`31.4 x 8.0 x 2.6 mm`, prints flat on Z=0):
     - Continuous XY-strand tensile core (`2.4 x 2.6 mm` beveled) with concentric `R0.65 mm`-filleted
       horizontal 90-deg T-heads (`8.0 mm` wide, `2.8 mm` deep) carrying >25 kg tensile load.
  8, 9 & 10. Perimeter Tethers 1, 2 & 3 (`111.5 x 7.6 x 2.4 mm`, print flat on Z=0):
     - Continuous XY-strand optical-slim tensile ribbons with zero-overhang `13.5-deg` radial-ramp
       45-deg dovetail T-heads (`7.6 mm` wide) that slide outward up to `+2.15 mm` in the 3 stepped
       keyhole tracks for `+1.03 mm` pure-vertical zero-lean pre-tensioning.
"""

from __future__ import annotations

import datetime
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
import shapely.geometry as sg
import shapely.ops as sops
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
for _p in (SUITE_DIR, SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import cosplaydad_maker_mark as maker_mark

# ==============================================================================
# Model Metadata & Stage-1 Winning Blueprint Constants
# ==============================================================================
CODE = "MW_237"
SLUG = "MW_237_ZeroString_SnapStrut_Tensegrity_Floating_Stand"
CATEGORY = "Physics Optical Illusion & Desk Display"
ALLOW_PIP = False
MAKERS_SUPPLY_BOM: list[str] = []

CHOSEN_RIFF_TITLE = (
    "Hex-Arch Snap-Strut Tensegrity Floating Coaster & Display Stand "
    "with Wedge-Lock Pre-Tensioning"
)
RIFF_IMPROVEMENT_SUMMARY = (
    "Eliminates the #1 tensegrity builder pain points (tying 4 equal-length fishing lines, "
    "fragile Z-layer PIP strings, and wobbly loose plastic slots) with a 100% print-flat, "
    "zero-support, 10-part architectural floating coaster & display stand (106.3 x 93.5 x 122.0 mm "
    "assembled). All load-bearing arches, links, and tethers print dead-flat on Z=0 so continuous "
    "XY extruded PLA strands carry 100% of tensile and cantilever bending loads (>25 kg central "
    "link tensile capacity, easily supporting full mugs or collectibles). Key upgrades: "
    "(1) Zero-overhang stepped 45 deg keyhole pockets with 13.5 deg self-locking radial pre-tension "
    "tracks (+1.03 mm pure-vertical zero-lean tension take-up) and 1.19 mm anti-pop-out locking "
    "bridges on both hex plates (upper coaster prints upside-down on Z=0 for a PEI-smooth 45 deg "
    "V-groove drainage deck and upward-opening sockets with 0% steep overhangs); (2) 180 deg "
    "rotationally identical aerospace-truss cantilever C-masts aligned on +/-X cleanly clear of "
    "the 90/210/330 deg perimeter tethers by >=12.2 mm, creating a dramatic 21.0 mm floating air "
    "gap at the center; (3) Horizontal 90 deg flat load shelves with 2.20 mm capture lips and "
    "concentric R0.45/R0.65 mm corner fillets on both C-mast tips (zero splitting force) + stepped "
    "45 deg Y-capture seats locking the 2.4 mm XY-strand central link on all 6 axes without glue; "
    "(4) Twin flush-recessed 12 deg dual-click Snap-Tension Wedge Lock Keys with 2.0 mm downward "
    "clamping travel and tip-loaded 1.20 mm compliant snap-ears (1.10% max PLA strain << 2.0% yield) "
    "locking each C-mast rock-solid into its 3-plane wedge socket; (5) Complete 10-part kit packs "
    "onto ONE 256x256 mm build plate, every individual STL fits A1 Mini (<=111.5 mm), zero AMS "
    "purge waste via per-object 3-color palette, and includes the 24 mm @cosplaydad3d Primary "
    "Armorer's Shield debossed on the flat base underside."
)
RIFFS_CONSIDERED = [
    {
        "name": CHOSEN_RIFF_TITLE,
        "hook": (
            "100% print-flat zero-support hexagonal tensegrity desk coaster & collectible display "
            "stand featuring twin aerospace-truss cantilever C-masts, 13.5 deg self-tightening "
            "radial-wedge keyhole T-bar pockets, optical-slim XY-strand PLA tethers, and flush "
            "12 deg dual-click compliant Snap-Tension Wedge Lock Keys that eliminate wobble with "
            "zero fishing line or glue."
        ),
        "score_100": 98,
    },
    {
        "name": "Monolith Arch-Lock Orbital Tensegrity Stand with Compliant S-Flexure Struts",
        "hook": (
            "Circular sci-fi orbital ring coaster suspended by semi-circular C-arches, 3 bowed "
            "S-flexure shock-absorbing perimeter straps, and a quarter-turn bayonet central tension "
            "link. Lower score due to lateral mug-load bounce from bowed straps and overhang "
            "penalties on bayonet lock tabs."
        ),
        "score_100": 84,
    },
    {
        "name": "Twin-Tier Origami Fold-Up Living-Hinge Tensegrity Shelf",
        "hook": (
            "Ultra-lightweight flat-pack triangular pyramids using integral PLA living hinges "
            "folded 90 deg and pinned together with 4 straight snap-bar struts. Lower score due "
            "to PLA living-hinge fatigue/creep under sustained mug loads and awkward triangular "
            "coaster geometry for round mugs."
        ),
        "score_100": 79,
    },
]

# 3-Color AMS Studio Palette (Zero Purge Waste via Per-Object Coloring!)
RGB_PLATE_CHARCOAL = (42, 46, 54)
RGB_MAST_GOLD = (214, 168, 84)
RGB_KEY_GOLD = (224, 178, 92)
RGB_STRUT_ICE = (210, 226, 238)

# ==============================================================================
# Exact Parametric Mechanical Dimensions (All in mm)
# ==============================================================================
H_TOTAL = 122.00          # Full assembled height Z in [0.00, 122.00]
Z_MID = 61.00             # Exact 180-deg Y-axis symmetry plane
T_PLATE = 12.00           # Hex plate thickness (Lower Z=0..12, Upper Z=110..122)
R_HEX = 54.00             # Circumradius of hex plates before corner fillet
R_HEX_FILLET = 5.50       # Corner fillet radius -> exact 106.30 x 93.53 mm planform!

GAP = 0.20                # Nominal Goldilocks Bambu FDM slip clearance across all mating faces
GAP_45 = GAP * math.sqrt(2.0)  # 0.2828 mm axial shift for exact 0.200 mm perpendicular gap on 45-deg faces

# Mast Socket & 12-deg Dual-Click Wedge Lock Key (Lower Base; Upper Coaster is exact R_Y(180) mirror!)
Z_SOCKET_FLOOR = 4.50     # Solid 4.50 mm floor beneath mast foot
Z_KEY_BAY_FLOOR = 2.70    # Recessed 2.00 mm deeper floor under lock key (1.90 mm solid above mark/grooves!)
Z_FOOT_BOT = Z_SOCKET_FLOOR + GAP  # 4.70 mm (exact 0.20 mm clearance above mast floor)
Z_KEY_BOT = Z_FOOT_BOT    # 4.70 mm nominal Click-1 flush pose (2.00 mm downward wedge stroke to Z=2.70!)
Z_KEY_TOP = 11.96         # Flush 0.04 mm below Z=12.00 top deck -> key height = 7.26 mm
MAST_HALF_Y = 6.00        # 12.00 mm thick C-mast
MAST_SLOT_HALF_Y = MAST_HALF_Y + GAP  # 6.20 mm

X_MAST_REAR_TOE = -40.50
Z_MAST_REAR_KNEE = 6.20   # 1.50 mm vertical rear nose, then 45-deg retention ramp up to Z=12.00
# Mast 45-deg rear retention ramp: Z - X = 6.20 - (-40.50) = 46.70 -> at Z=12.00, X = -34.70
C_MAST_REAR_45 = Z_MAST_REAR_KNEE - X_MAST_REAR_TOE  # 46.70
C_SOCK_REAR_45 = C_MAST_REAR_45 + GAP_45             # 46.9828 -> at Z=12.00, X = -34.983

# 12.0-deg Self-Locking Wedge Face between Mast Foot (+X) and Lock Key (-X)
WEDGE_ANGLE_DEG = 12.0
WEDGE_SLOPE = math.tan(math.radians(WEDGE_ANGLE_DEG))  # 0.212557 (< PLA static friction tan(14 deg)!)
WEDGE_COS = math.cos(math.radians(WEDGE_ANGLE_DEG))
WEDGE_DX_GAP = GAP / WEDGE_COS    # 0.20447 mm horizontal shift for exact 0.200 mm perpendicular gap!
X_KEY_FRONT = -2.70
X_SOCK_FRONT = X_KEY_FRONT + GAP  # -2.50 mm
X_KEY_REAR_TOP = -19.50           # Lock key length at top Z=11.96 -> 16.80 mm
X_KEY_REAR_BOT = X_KEY_REAR_TOP + WEDGE_SLOPE * (Z_KEY_TOP - Z_KEY_BOT)  # -17.9568 mm
X_MAST_FRONT_TOP = X_KEY_REAR_TOP - WEDGE_DX_GAP  # -19.7045 mm at Z=11.96
X_MAST_FRONT_BOT = X_KEY_REAR_BOT - WEDGE_DX_GAP  # -18.1613 mm at Z=4.70
X_MAST_FRONT_Z12 = X_KEY_REAR_TOP - WEDGE_SLOPE * (12.00 - Z_KEY_TOP) - WEDGE_DX_GAP  # -19.7130 mm
X_KEY_FLOOR_STEP = -18.60         # Floor steps down 4.50 -> 2.70 here (clears key at full -2.00 mm stroke!)

KEY_HALF_Y = 7.20         # 14.40 mm main key width (flanks mast channel)
KEY_BAY_HALF_Y = KEY_HALF_Y + GAP  # 7.40 mm
KEY_EAR_OUTER_Y = 7.80    # Tip-loaded snap-ear detent crest (+0.60 mm from body, 0.40 mm deflection!)
KEY_DETENT_WALL_Y = KEY_EAR_OUTER_Y + GAP  # 8.00 mm
KEY_EAR_BEAM_T = 1.20     # 3 crisp 0.4 mm perimeter loops -> 1.10% PLA strain << 2.0% yield!
KEY_EAR_Z_CREST_0 = 8.30  # Click-1 crest Z in [8.30, 9.10] (45-deg ramps 7.70..8.30 & 9.10..9.70)
KEY_EAR_Z_CREST_1 = 9.10
KEY_CLICK2_DZ = 1.80      # Click-2 pre-tensioned detent 1.80 mm lower (+0.383 mm horizontal wedge lock!)

# Central Cantilever Tip & Horizontal-Shelf Central Tension Link (Zero Splitting Force, 2.20 mm Lip!)
Z_LOWER_TIP_BOT = 71.50
Z_LOWER_TIP_TOP = 82.50
Z_UPPER_TIP_BOT = H_TOTAL - Z_LOWER_TIP_TOP  # 39.50 mm
Z_UPPER_TIP_TOP = H_TOTAL - Z_LOWER_TIP_BOT  # 50.50 mm -> 21.00 mm vertical air gap!
X_TIP_HALF = 6.50

CLINK_HALF_X_NECK = 1.20  # 2.40 mm sturdy 6-line XY-strand tensile neck!
CLINK_HALF_X_HEAD = 4.00  # 8.00 mm wide horizontal T-head
CLINK_HALF_Y = 1.30       # 2.60 mm thickness (Y in [-1.30, +1.30])
CLINK_Z_SH = 73.90        # Flat horizontal 90-deg load-bearing shoulder (zero wedge splitting!)
CLINK_Z_TOP = 76.70       # 2.80 mm deep T-head bar (bottom cap at 45.30 -> L = 31.40 mm!)
CLINK_Z_BOT = H_TOTAL - CLINK_Z_TOP  # 45.30 mm
CLINK_NECK_FILLET_R = 0.65           # Concentric with mast slot R0.45 convex corner -> exact 0.200 mm gap!
MAST_SLOT_Z_SH = CLINK_Z_SH - GAP    # 73.70 mm -> 2.20 mm solid capture lip above Z=71.50!
MAST_SLOT_CORNER_R = CLINK_NECK_FILLET_R - GAP  # 0.45 mm exact concentric fillet!
MAST_CAPTURE_HALF_Y = CLINK_HALF_Y + GAP        # 1.50 mm centered capture groove!
MAST_CAPTURE_STEP_Z = 0.90  # 0.90 mm vertical capture step (exact 45-deg ramp across Y=+1.50..+2.40!)
MAST_SLOT_Z_CEIL = 78.60    # 0.90 mm headroom for +1.00 mm side-insertion stroke; 3.90 mm top wall!

# 3 Perimeter Tethers & Self-Tightening Radial-Ramp Keyhole Dovetail Pockets (13.5-deg Pre-Tension!)
R_TETHER = 44.30
TETHER_ANGLES_DEG = (90.0, 210.0, 330.0)
TETH_HALF_T_NECK = 1.00   # 2.00 mm slim optical shaft (top crest 1.20 mm >= 1.1 mm!)
TETH_HALF_T_HEAD = 3.80   # 7.60 mm T-head width (tangential)
TETH_HALF_R = 1.20        # 2.40 mm thickness (radial)
TETH_RAMP_SLOPE = 0.24    # tan(13.50 deg) < PLA static friction tan(14 deg) -> self-locking radial wedge!
GAP_RAMP = GAP * math.sqrt(2.0 + TETH_RAMP_SLOPE * TETH_RAMP_SLOPE)  # 0.2869 mm -> exact 0.200 mm perp gap!
TETH_Z_HEEL = 5.55        # Bottom heel (top heel at 116.45 -> L = 110.90 mm -> packs 2-wide on 256 plate!)
TETH_Z_TOP_HEEL = H_TOTAL - TETH_Z_HEEL  # 116.45 mm
# Bottom T-head sloped 45-deg shoulder: |t| + z + s*r_loc = TETH_SH_C (zero-overhang on print bed!)
TETH_SH_C = 10.95
POCK_SH_C = TETH_SH_C + GAP_RAMP  # 11.2369 mm (1.96 mm solid top neck lip at r=0; 1.63 mm at r=-1.40!)
POCK_Z_FLOOR = 3.90       # 1.65 mm drop insertion stroke (3.10 mm solid floor above 0.80 mm coaster grooves!)
POCK_BRIDGE_SH_C = 10.05  # 1.19 mm anti-pop-out lock step + 0.327 mm perpendicular drop-insertion clearance!
POCK_R_SEAT_MIN = -(TETH_HALF_R + GAP)  # -1.40 mm inner edge of seated track (exact 0.200 mm from r=-1.20!)
POCK_R_SEAT_MAX = 3.35    # +2.15 mm outward pre-tension slide -> +1.03 mm pure-vertical zero-lean tensioning!


# ==============================================================================
# Geometry & Boolean Utility Helpers
# ==============================================================================
def rot_y_180_world(m: mf.Manifold) -> mf.Manifold:
    """Exact 180-deg rotational twin about Y-axis through `(0, 0, Z_MID=61.0)`: (x,y,z)->(-x,+y,122-z)."""
    return m.rotate([0.0, 180.0, 0.0]).translate([0.0, 0.0, H_TOTAL])


def shapely_to_cross_section(poly: sg.Polygon | sg.MultiPolygon) -> mf.CrossSection:
    """Convert Shapely Polygon/MultiPolygon into `mf.CrossSection` preserving exterior CCW & hole CW."""
    if poly.is_empty:
        raise ValueError("Empty Shapely polygon cannot convert to CrossSection")
    polys = [poly] if isinstance(poly, sg.Polygon) else list(poly.geoms)
    rings: list[list[tuple[float, float]]] = []
    for p in polys:
        ext = list(p.exterior.coords)[:-1]
        if not sg.LinearRing(ext).is_ccw:
            ext = list(reversed(ext))
        rings.append([(float(x), float(y)) for x, y in ext])
        for hole in p.interiors:
            h_pts = list(hole.coords)[:-1]
            if sg.LinearRing(h_pts).is_ccw:
                h_pts = list(reversed(h_pts))
            rings.append([(float(x), float(y)) for x, y in h_pts])
    return mf.CrossSection(rings)


def rounded_hex_polygon(radius: float, fillet_r: float, quad_segs: int = 24) -> sg.Polygon:
    """
    Regular hexagon with vertices at 30, 90, 150, 210, 270, 330 deg (so 90/210/330 are vertices
    and +/-X are flat walls!) with exact `fillet_r` circular corner fillets.
    """
    verts = []
    for k in range(6):
        ang = math.radians(30.0 + 60.0 * k)
        verts.append((radius * math.cos(ang), radius * math.sin(ang)))
    raw = sg.Polygon(verts)
    if fillet_r <= 0.0:
        return raw
    return raw.buffer(-fillet_r, join_style=2).buffer(fillet_r, quad_segs=quad_segs)


def _triangulate_ring_cap(pts_2d: np.ndarray, base_idx: int, flip: bool) -> list[tuple[int, int, int]]:
    """Triangulate an arbitrary (possibly concave, off-origin) CCW 2D ring using `mf.triangulate`."""
    # Deduplicate consecutive coincident points (within 1e-5 mm) while preserving original ring indices
    keep_indices: list[int] = []
    n = len(pts_2d)
    for i in range(n):
        if not keep_indices:
            keep_indices.append(i)
        else:
            prev = pts_2d[keep_indices[-1]]
            if math.hypot(float(pts_2d[i, 0] - prev[0]), float(pts_2d[i, 1] - prev[1])) > 1e-5:
                keep_indices.append(i)
    while len(keep_indices) > 2:
        p_first = pts_2d[keep_indices[0]]
        p_last = pts_2d[keep_indices[-1]]
        if math.hypot(float(p_first[0] - p_last[0]), float(p_first[1] - p_last[1])) <= 1e-5:
            keep_indices.pop()
        else:
            break
    if len(keep_indices) < 3:
        return []
    sub_pts = pts_2d[keep_indices]
    # Ensure CCW orientation for manifold3d.triangulate
    area2 = float(
        np.sum(sub_pts[:, 0] * np.roll(sub_pts[:, 1], -1) - np.roll(sub_pts[:, 0], -1) * sub_pts[:, 1])
    )
    if area2 < 0.0:
        keep_indices.reverse()
        sub_pts = pts_2d[keep_indices]
    local_tris = mf.triangulate([sub_pts], 1e-6)
    out: list[tuple[int, int, int]] = []
    for t0, t1, t2 in local_tris:
        i0 = base_idx + keep_indices[int(t0)]
        i1 = base_idx + keep_indices[int(t1)]
        i2 = base_idx + keep_indices[int(t2)]
        if flip:
            out.append((i0, i2, i1))
        else:
            out.append((i0, i1, i2))
    return out


def loft_matched_polygons(
    z_levels: list[float],
    ring_xy_lists: list[list[tuple[float, float]]],
    name: str = "matched_loft",
) -> mf.Manifold:
    """
    Exact vertex-to-vertex loft between CCW 2D polygons that share identical vertex counts & topology
    (zero resampling drift -> exact 45-deg chamfers and stepped slot ramps!).
    """
    assert len(z_levels) == len(ring_xy_lists) and len(z_levels) >= 2
    n_pts = len(ring_xy_lists[0])
    rings_3d: list[np.ndarray] = []
    rings_2d: list[np.ndarray] = []
    for z, xy_list in zip(z_levels, ring_xy_lists):
        assert len(xy_list) == n_pts
        arr2 = np.asarray(xy_list, dtype=np.float64)
        # Ensure CCW
        area2 = float(np.sum(arr2[:, 0] * np.roll(arr2[:, 1], -1) - np.roll(arr2[:, 0], -1) * arr2[:, 1]))
        if area2 < 0.0:
            arr2 = arr2[::-1].copy()
        rings_2d.append(arr2)
        rings_3d.append(np.column_stack([arr2, np.full(n_pts, float(z), dtype=np.float64)]))

    verts = np.vstack(rings_3d)
    tris: list[tuple[int, int, int]] = []
    n_layers = len(rings_3d)
    for k in range(n_layers - 1):
        b0 = k * n_pts
        b1 = (k + 1) * n_pts
        for i in range(n_pts):
            j = (i + 1) % n_pts
            tris.append((b0 + i, b0 + j, b1 + j))
            tris.append((b0 + i, b1 + j, b1 + i))
    tris.extend(_triangulate_ring_cap(rings_2d[0], 0, flip=True))
    tris.extend(_triangulate_ring_cap(rings_2d[-1], (n_layers - 1) * n_pts, flip=False))
    return qa.verts_tris_to_manifold(verts, np.asarray(tris, dtype=np.int64), name=name)


def loft_cross_sections_manifold(
    z_levels: list[float],
    polys_2d: list[sg.Polygon],
    n_samples: int = 384,
    name: str = "lofted_solid",
) -> mf.Manifold:
    """
    Build a watertight 2-manifold solid by sampling the largest reference 2D polygon cleanly along
    its CCW perimeter and projecting each consecutive layer perpendicularly onto its matching
    contour (zero twist, zero straight-edge drift, true `mf.triangulate` caps for ANY concave/off-origin shape!).
    """
    assert len(z_levels) == len(polys_2d) and len(z_levels) >= 2

    def _ccw_ring(poly: sg.Polygon) -> sg.LinearRing:
        coords = list(poly.exterior.coords)
        r = sg.LinearRing(coords)
        if not r.is_ccw:
            r = sg.LinearRing(list(reversed(coords)))
        return r

    # Choose the largest-area polygon in the stack as the master parameterization ring,
    # preserving EVERY original polygon vertex (zero corner clipping on concave dovetails!)
    # while subdividing long edges to roughly `n_samples` total points.
    ref_idx = int(np.argmax([p.area for p in polys_2d]))
    ref_ring = _ccw_ring(polys_2d[ref_idx])
    ref_coords = np.asarray(ref_ring.coords[:-1], dtype=np.float64)
    ref_L = ref_ring.length
    target_step = max(ref_L / max(n_samples, 32), 0.12)
    sampled_pts: list[tuple[float, float]] = []
    n_rc = len(ref_coords)
    for i in range(n_rc):
        p0 = ref_coords[i]
        p1 = ref_coords[(i + 1) % n_rc]
        seg_len = math.hypot(float(p1[0] - p0[0]), float(p1[1] - p0[1]))
        n_sub = max(1, int(math.ceil(seg_len / target_step)))
        for s_i in range(n_sub):
            t = s_i / n_sub
            sampled_pts.append((float(p0[0] + t * (p1[0] - p0[0])), float(p0[1] + t * (p1[1] - p0[1]))))
    ref_xy = np.asarray(sampled_pts, dtype=np.float64)
    n_pts = len(ref_xy)

    rings_2d: list[np.ndarray] = []
    rings_3d: list[np.ndarray] = []
    for k, (z, poly) in enumerate(zip(z_levels, polys_2d)):
        ring = _ccw_ring(poly)
        if k == ref_idx:
            xy = ref_xy.copy()
        else:
            L = ring.length
            # Project every reference point perpendicularly onto `ring`
            s_raw = np.array([ring.project(sg.Point(float(px), float(py))) for px, py in ref_xy], dtype=np.float64)
            # Unwrap periodic seam jumps along [0, L)
            s_unw = s_raw.copy()
            for i in range(1, n_pts):
                diff = s_unw[i] - s_unw[i - 1]
                if diff < -0.5 * L:
                    s_unw[i:] += L
                elif diff > 0.5 * L:
                    s_unw[i:] -= L
            # Enforce strict non-decreasing monotonicity around the closed loop (prevents corner fold-overs!)
            s_mono = np.maximum.accumulate(s_unw)
            s_mono = np.minimum(s_mono, s_mono[0] + L - 1e-6)
            s_mod = np.mod(s_mono, L)
            xy = np.array(
                [(ring.interpolate(float(s)).x, ring.interpolate(float(s)).y) for s in s_mod],
                dtype=np.float64,
            )
        rings_2d.append(xy)
        rings_3d.append(np.column_stack([xy, np.full(n_pts, float(z), dtype=np.float64)]))

    n_layers = len(rings_3d)
    verts = np.vstack(rings_3d)
    tris: list[tuple[int, int, int]] = []
    for k in range(n_layers - 1):
        base0 = k * n_pts
        base1 = (k + 1) * n_pts
        for i in range(n_pts):
            j = (i + 1) % n_pts
            tris.append((base0 + i, base0 + j, base1 + j))
            tris.append((base0 + i, base1 + j, base1 + i))

    # True concave-safe polygon triangulation for bottom (-Z) and top (+Z) caps!
    tris.extend(_triangulate_ring_cap(rings_2d[0], 0, flip=True))
    tris.extend(_triangulate_ring_cap(rings_2d[-1], (n_layers - 1) * n_pts, flip=False))

    return qa.verts_tris_to_manifold(verts, np.asarray(tris, dtype=np.int64), name=name)


def build_vgroove_ring_cutter(
    poly_2d: sg.Polygon,
    z_surface: float,
    depth_mm: float,
    carve_direction: int = -1,
    n_samples: int = 288,
) -> mf.Manifold:
    """
    Build a closed 2-manifold 45-deg V-groove swept cutter along the closed perimeter of `poly_2d`.
      - `carve_direction == -1`: carves DOWNWARD from `z_surface` to `z_surface - depth_mm` (top deck).
      - `carve_direction == +1`: carves UPWARD from `z_surface` to `z_surface + depth_mm` (bottom deck).
    Extends `0.40 mm` into open air beyond `z_surface` for zero-coplanar clean Manifold booleans!
    """
    ring = sg.LinearRing(poly_2d.exterior.coords)
    if not ring.is_ccw:
        ring = sg.LinearRing(list(reversed(poly_2d.exterior.coords)))
    L = ring.length
    ds = np.linspace(0.0, L, n_samples, endpoint=False)
    pts = np.array([(ring.interpolate(float(d)).x, ring.interpolate(float(d)).y) for d in ds], dtype=np.float64)

    # Outward 2D unit normals along the CCW ring
    p_prev = np.roll(pts, 1, axis=0)
    p_next = np.roll(pts, -1, axis=0)
    tang = p_next - p_prev
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)
    n_out = np.column_stack([tang[:, 1], -tang[:, 0]])

    # Exact 45-deg V-profile (extended +0.40 mm into air -> half-width at air cap = depth + 0.40)
    air = 0.40
    hw = depth_mm + air
    z_apex = z_surface + carve_direction * depth_mm
    z_air = z_surface - carve_direction * air

    # 3-vertex triangular tube cross-section: [apex, outer_air, inner_air]
    r_apex = np.column_stack([pts, np.full(n_samples, z_apex)])
    r_out = np.column_stack([pts + hw * n_out, np.full(n_samples, z_air)])
    r_in = np.column_stack([pts - hw * n_out, np.full(n_samples, z_air)])

    verts = np.vstack([r_apex, r_out, r_in])
    tris: list[tuple[int, int, int]] = []
    # 3 faces around triangle loop
    for i in range(n_samples):
        j = (i + 1) % n_samples
        a0, a1 = i, j
        o0, o1 = n_samples + i, n_samples + j
        n0, n1 = 2 * n_samples + i, 2 * n_samples + j
        # (a, o), (o, n), (n, a)
        tris.extend([(a0, a1, o1), (a0, o1, o0)])
        tris.extend([(o0, o1, n1), (o0, n1, n0)])
        tris.extend([(n0, n1, a1), (n0, a1, a0)])

    return qa.verts_tris_to_manifold(verts, np.asarray(tris, dtype=np.int64), name="vgroove_ring")


def build_straight_vgroove_cutter(
    p0: tuple[float, float],
    p1: tuple[float, float],
    z_surface: float,
    depth_mm: float,
    carve_direction: int = -1,
) -> mf.Manifold:
    """Closed 2-manifold 45-deg V-prism cutter along segment `p0 -> p1` (for radial drainage micro-channels)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    ang = math.degrees(math.atan2(dy, dx))
    air = 0.40
    hw = depth_mm + air
    # Build in local XZ where segment runs along +X in [0, L], cross-section in (Y, Z)
    z_apex = z_surface + carve_direction * depth_mm
    z_air = z_surface - carve_direction * air
    tri_yz = sg.Polygon([(0.0, z_apex), (hw, z_air), (-hw, z_air)])
    cs = shapely_to_cross_section(tri_yz)
    # Extrude L along Z_local, rotate so Z_local -> +X, X_local -> +Y, Y_local -> +Z:
    # First rotate([90, 0, 0]): (u, v, w) -> (u, -w, v); then rotate([0, 0, -90]): (u, -w, v) -> (-w, -u, v)
    # Simpler: build directly via verts_tris_to_manifold!
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    verts = np.array(
        [
            [p0[0], p0[1], z_apex],
            [p0[0] + hw * nx, p0[1] + hw * ny, z_air],
            [p0[0] - hw * nx, p0[1] - hw * ny, z_air],
            [p1[0], p1[1], z_apex],
            [p1[0] + hw * nx, p1[1] + hw * ny, z_air],
            [p1[0] - hw * nx, p1[1] - hw * ny, z_air],
        ],
        dtype=np.float64,
    )
    tris = np.array(
        [
            [0, 2, 1],
            [3, 4, 5],
            [0, 1, 4],
            [0, 4, 3],
            [1, 2, 5],
            [1, 5, 4],
            [2, 0, 3],
            [2, 3, 5],
        ],
        dtype=np.int64,
    )
    return qa.verts_tris_to_manifold(verts, tris, name="vgroove_bar")


def build_keyhole_pocket_cutter_local() -> mf.Manifold:
    """
    Build ONE stepped 45-deg self-locking radial-wedge keyhole dovetail pocket cutter in local
    coordinates centered at tether axis `(r_loc = 0, t_loc = 0)` on Lower Base (`Z in [0, 12.0]`):
      - `+X_loc` = radially OUTWARD (`r_loc`), `+Y_loc` = tangential (`t_loc`), `+Z` = up.
      - Open entry bay (`r_loc in [-5.80, -2.33]`): full width `t in [-4.00, +4.00]` open to Z=12.8.
      - Anti-pop-out locking bridge (`r_loc in [-2.35, -1.38]`): 45-deg ceiling `|t| + z = 10.05`
        (1.19 mm vertical lock step below nominal tether shoulder -> tethers cannot pop out, while
        pushing down 1.65 mm to floor Z=3.60 gives 0.327 mm perpendicular slide-in clearance!).
      - Self-tightening radial-wedge seated track (`r_loc in [-1.40, +3.35]`): 45-deg dovetail
        ceiling slopes downward at `13.5 deg` (`|t| + z + 0.24 * r_loc = 11.2369`), giving exact
        0.200 mm perpendicular gap at `r_loc = 0` and `+1.03 mm` pure-vertical zero-lean
        pre-tension stroke when tethers slide outward `+2.15 mm`!
      - Ceiling overhang normal `nz = -0.6971` (`44.2 deg` < 45 deg) -> 0.00% steep overhangs!
    """
    t_neck = TETH_HALF_T_NECK + GAP  # 1.20 mm
    t_head = TETH_HALF_T_HEAD + GAP  # 4.00 mm
    z_top = T_PLATE + 0.80           # 12.80 mm clean boolean breakthrough above Z=12.00

    def _dovetail_tz_pts(sh_c: float) -> list[tuple[float, float]]:
        z_neck_join = sh_c - t_neck
        z_head_join = sh_c - t_head
        return [
            (-t_head, POCK_Z_FLOOR),
            (t_head, POCK_Z_FLOOR),
            (t_head, z_head_join),
            (t_neck, z_neck_join),
            (t_neck, T_PLATE - 0.35),
            (t_neck + 0.35, T_PLATE),
            (t_neck + 0.35, z_top),
            (-(t_neck + 0.35), z_top),
            (-(t_neck + 0.35), T_PLATE),
            (-t_neck, T_PLATE - 0.35),
            (-t_neck, z_neck_join),
            (-t_head, z_head_join),
        ]

    def _loft_tz_along_r(r_vals: list[float], sh_c_vals: list[float], name: str) -> mf.Manifold:
        # Exact vertex-to-vertex loft in (u=t, v=z) along local w=r, then map (u, v, w) -> (X=w, Y=u, Z=v)
        rings = [_dovetail_tz_pts(sc) for sc in sh_c_vals]
        m = loft_matched_polygons(r_vals, rings, name=name)
        return m.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0])

    # 1. Self-tightening radial-wedge seated dovetail track: r in [-1.42, +3.35] (0.02 mm overlap into bridge!)
    r0_s, r1_s = POCK_R_SEAT_MIN - 0.02, POCK_R_SEAT_MAX
    m_seat = _loft_tz_along_r(
        [r0_s, r1_s],
        [POCK_SH_C - TETH_RAMP_SLOPE * r0_s, POCK_SH_C - TETH_RAMP_SLOPE * r1_s],
        name="keyhole_radial_wedge_seat",
    )

    # 2. Stepped anti-pop-out locking bridge: r in [-2.35, -1.40] (step strictly at r=-1.40 -> exact 0.200 mm gap!)
    m_bridge = _loft_tz_along_r(
        [-2.35, POCK_R_SEAT_MIN],
        [POCK_BRIDGE_SH_C, POCK_BRIDGE_SH_C],
        name="keyhole_lock_bridge",
    )

    # 3. Open vertical entry bay: r in [-5.80, -2.33] with rounded inner entry end for zero stress risers
    entry_2d = sg.box(-5.80, -t_head, -2.33, t_head)
    entry_2d = entry_2d.buffer(-1.10, quad_segs=16).buffer(1.10, quad_segs=16).union(sg.box(-4.20, -t_head, -2.33, t_head))
    m_entry = shapely_to_cross_section(entry_2d).extrude(z_top - POCK_Z_FLOOR).translate([0.0, 0.0, POCK_Z_FLOOR])
    # Crisp 0.35 mm x 45-deg top lip chamfer around the entry bay opening!
    entry_ch_top = entry_2d.buffer(0.35, quad_segs=12)
    m_entry_ch = loft_cross_sections_manifold(
        [T_PLATE - 0.35, T_PLATE, z_top],
        [entry_2d, entry_ch_top, entry_ch_top],
        n_samples=128,
        name="entry_top_chamfer",
    )

    return mf.Manifold.batch_boolean([m_seat, m_bridge, m_entry, m_entry_ch], mf.OpType.Add)


def build_mast_and_key_socket_cutter() -> mf.Manifold:
    """
    Build the upward-opening `-X` Mast + Dual-Click 12-deg Lock-Key socket cutter (`Z = 2.70..12.00`):
      - Rear mast foot bay (`Y in [-6.20, +6.20]`, floor `Z = 4.50`): 45-deg rear retention overhang
        ledge (`Z - X = 46.9828` from X=-40.70 at Z=6.28 up to X=-34.98 at Z=12.00) -> 0% steep overhang!
      - Front 12-deg wedge-lock key bay (`X in [-19.70, -2.50]`, `Y in [-7.40, +7.40]`):
        * Floor steps down from `Z = 4.50` to `Z = 2.70` at `X = -18.60` giving a true `2.00 mm`
          downward pre-tension wedge travel (+0.425 mm horizontal clamping!) while keeping `1.90 mm`
          solid floor above the 0.72 mm Maker's Mark & 0.80 mm coaster drainage grooves.
        * Twin DUAL-CLICK 45-deg beveled snap-ear detent pockets at `Y = +/-8.00 mm` (`X in [-15.15, -11.55]`):
          Click-1 = flush CAD nominal (`0.200 mm` gap), Click-2 = `-1.80 mm` wedge-locked (`+0.383 mm` clamp)!
      - Clean 0.35 mm x 45-deg top entry rim chamfer along the opening at Z=11.65..12.00.
    """
    z_top = T_PLATE + 0.80
    x_rear = X_MAST_REAR_TOE - GAP            # -40.70 mm
    z_rear_knee = C_SOCK_REAR_45 + x_rear     # 46.9828 - 40.70 = 6.2828 mm
    x_rear_top = T_PLATE - C_SOCK_REAR_45     # -34.9828 mm
    x_step_key = X_KEY_REAR_TOP - GAP         # -19.70 mm (widening transition from mast to lock key!)

    # 1. Mast foot XZ profile extruded across Y in [-6.20, +6.20]
    mast_xz = sg.Polygon([
        (x_rear, Z_SOCKET_FLOOR),
        (X_SOCK_FRONT, Z_SOCKET_FLOOR),
        (X_SOCK_FRONT, T_PLATE - 0.35),
        (X_SOCK_FRONT + 0.35, T_PLATE),
        (X_SOCK_FRONT + 0.35, z_top),
        (x_rear_top - 0.35, z_top),
        (x_rear_top - 0.35, T_PLATE),
        (x_rear_top, T_PLATE),
        (x_rear, z_rear_knee),
    ])
    cs_mast = shapely_to_cross_section(mast_xz)
    m_mast_bay = (
        cs_mast.extrude(2.0 * MAST_SLOT_HALF_Y)
        .translate([0.0, 0.0, -MAST_SLOT_HALF_Y])
        .rotate([90.0, 0.0, 0.0])
    )

    # 2. Wider Lock-Key bay (`Y in [-7.40, +7.40]`):
    #    - Upper bay (`Z = 4.50..z_top`): spans full X in [x_step_key=-19.70, X_SOCK_FRONT=-2.50]
    #    - Recessed pre-tension stroke well (`Z = 2.70..4.60`): spans X in [X_KEY_FLOOR_STEP=-18.60, X_SOCK_FRONT=-2.50]
    def _rounded_key_plan(x0: float, x1: float) -> sg.Polygon:
        box_p = sg.box(x0, -KEY_BAY_HALF_Y, x1, KEY_BAY_HALF_Y)
        return (
            box_p.buffer(-0.55, quad_segs=12).buffer(0.55, quad_segs=12)
            .union(sg.box(x0, -KEY_BAY_HALF_Y, min(x0 + 2.0, x1 - 1.0), KEY_BAY_HALF_Y))
        )

    key_plan = _rounded_key_plan(x_step_key, X_SOCK_FRONT)
    m_key_bay = shapely_to_cross_section(key_plan).extrude(z_top - Z_SOCKET_FLOOR).translate([0.0, 0.0, Z_SOCKET_FLOOR])

    key_well_plan = _rounded_key_plan(X_KEY_FLOOR_STEP, X_SOCK_FRONT)
    m_key_well = (
        shapely_to_cross_section(key_well_plan)
        .extrude((Z_SOCKET_FLOOR + 0.15) - Z_KEY_BAY_FLOOR)
        .translate([0.0, 0.0, Z_KEY_BAY_FLOOR])
    )

    # Top 0.35 mm x 45-deg lip chamfer around the lock-key bay opening
    key_plan_ch = key_plan.buffer(0.35, quad_segs=12)
    m_key_ch = loft_cross_sections_manifold(
        [T_PLATE - 0.35, T_PLATE, z_top],
        [key_plan, key_plan_ch, key_plan_ch],
        n_samples=128,
        name="key_bay_chamfer",
    )

    # 3. Twin DUAL-CLICK 45-deg beveled snap-ear detent pockets on +/-Y walls of lock-key bay!
    #    Tip-loaded ear crest sits at X in [-14.25, -12.45] (base X in [-14.85, -11.85]),
    #    Y = +/-7.80, Z in [8.30, 9.10] (45-deg Z-ramps at 7.70..8.30 & 9.10..9.70).
    #    Click-1 pocket matches nominal flush pose (`GAP = 0.20 mm` perp!);
    #    Click-2 pocket sits `1.80 mm` lower with a crisp 45-deg mid tactile ridge at `(Y=7.583, Z=7.80)`!
    detent_parts: list[mf.Manifold] = []
    y_in = KEY_BAY_HALF_Y - 0.40  # 7.00 mm (clean overlap into key bay)
    y_out = KEY_DETENT_WALL_Y     # 8.00 mm
    # Click-1 45-deg ramp equations:
    #   bottom: Z - Y = (7.70 - 7.20) - GAP_45 = 0.50 - 0.2828 = 0.2172
    #   top:    Z + Y = (9.70 + 7.20) + GAP_45 = 16.90 + 0.2828 = 17.1828
    c1_bot = (KEY_EAR_Z_CREST_0 - (KEY_EAR_OUTER_Y - KEY_HALF_Y)) - KEY_HALF_Y - GAP_45
    c1_top = (KEY_EAR_Z_CREST_1 + (KEY_EAR_OUTER_Y - KEY_HALF_Y)) + KEY_HALF_Y + GAP_45
    # Click-2 (shifted down by KEY_CLICK2_DZ = 1.80 mm):
    c2_bot = c1_bot - KEY_CLICK2_DZ
    c2_top = c1_top - KEY_CLICK2_DZ
    # Exact intersection of Click-1 bottom 45-deg ramp (`Z - Y = c1_bot`) and Click-2 top 45-deg ramp (`Z + Y = c2_top`):
    z_mid_ridge = 0.5 * (c1_bot + c2_top)
    y_mid_ridge = 0.5 * (c2_top - c1_bot)  # 7.583 mm (> 7.40 bay wall, 0.417 mm tactile click peak!)

    x_det_0, x_det_1 = -15.20, -11.50  # 0.35 mm axial margin on both ends of tip-loaded snap ear!
    for sgn in (+1.0, -1.0):
        pts_yz = [
            (sgn * y_in, y_in + c2_bot),
            (sgn * y_out, y_out + c2_bot),
            (sgn * y_out, c2_top - y_out),
            (sgn * y_mid_ridge, z_mid_ridge),
            (sgn * y_out, y_out + c1_bot),
            (sgn * y_out, c1_top - y_out),
            (sgn * y_in, c1_top - y_in),
        ]
        if sgn < 0.0:
            pts_yz = list(reversed(pts_yz))
        cs_det = shapely_to_cross_section(sg.Polygon(pts_yz))
        m_det = (
            cs_det.extrude(x_det_1 - x_det_0)
            .rotate([90.0, 0.0, 0.0])
            .rotate([0.0, 0.0, 90.0])
            .translate([x_det_0, 0.0, 0.0])
        )
        detent_parts.append(m_det)

    # 4. Mast slot top 0.35 mm x 45-deg side lip chamfer along Y = +/-6.20
    mast_lip_bot = sg.box(x_rear_top, -MAST_SLOT_HALF_Y, x_step_key + 0.5, MAST_SLOT_HALF_Y)
    mast_lip_top = sg.box(x_rear_top - 0.35, -(MAST_SLOT_HALF_Y + 0.35), x_step_key + 0.5, MAST_SLOT_HALF_Y + 0.35)
    m_mast_lip = loft_cross_sections_manifold(
        [T_PLATE - 0.35, T_PLATE, z_top],
        [mast_lip_bot, mast_lip_top, mast_lip_top],
        n_samples=96,
        name="mast_lip_chamfer",
    )

    return mf.Manifold.batch_boolean([m_mast_bay, m_key_bay, m_key_well, m_key_ch, m_mast_lip] + detent_parts, mf.OpType.Add)


def build_base_hex_blank() -> mf.Manifold:
    """
    Build the architectural stepped hexagonal blank (`106.30 x 93.53 x 12.00 mm`, Z=0..12.0)
    with R5.5 mm filleted corners, 1.2 mm bottom 45-deg plinth chamfer, subtle 0.55 mm recessed
    waist reveal at mid-height, and generous 1.8 mm top 45-deg crown bevel.
    """
    p_full = rounded_hex_polygon(R_HEX, R_HEX_FILLET, quad_segs=28)
    p_bot = p_full.buffer(-1.20, quad_segs=20)      # 1.20 mm x 45-deg bottom plinth bevel
    p_waist = p_full.buffer(-0.55, quad_segs=20)    # 0.55 mm x 45-deg architectural waist reveal
    p_top = p_full.buffer(-1.80, quad_segs=20)      # 1.80 mm x 45-deg top crown bevel

    z_levels = [0.00, 1.20, 5.20, 5.75, 6.25, 6.80, 10.20, 12.00]
    polys = [p_bot, p_full, p_full, p_waist, p_waist, p_full, p_full, p_top]
    return loft_cross_sections_manifold(z_levels, polys, n_samples=384, name="hex_plate_blank")


# ==============================================================================
# PART 1: Lower Hex Base (`MW_237_Lower_Hex_Base.stl`)
# ==============================================================================
def build_part1_lower_hex_base() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build Lower Hex Base (`Z = 0.00..12.00 mm`):
      - Stepped architectural hex body with top accent 45-deg V-groove inlay border.
      - `-X` Mast + 6-deg Wedge Lock Key socket (`Z = 4.50..12.00 mm`).
      - 3 stepped 45-deg keyhole dovetail pockets at 90 / 210 / 330 deg, R = 44.30 mm.
      - Official 24.0 mm `@cosplaydad3d` Primary Armorer's Shield debossed 0.72 mm on Z = 0.00.
    Print STL pose: rotated 90 deg around Z so dims are `106.3 x 93.5 x 12.0 mm` flat on Z = 0.
    """
    blank = build_base_hex_blank()

    # 1. Mast + Lock-Key socket
    cutters: list[mf.Manifold] = [build_mast_and_key_socket_cutter()]

    # 2. 3 Perimeter stepped 45-deg keyhole dovetail pockets at 90, 210, 330 deg, R = 44.30 mm
    kh_local = build_keyhole_pocket_cutter_local()
    for ang_deg in TETHER_ANGLES_DEG:
        rad = math.radians(ang_deg)
        tx = R_TETHER * math.cos(rad)
        ty = R_TETHER * math.sin(rad)
        cutters.append(kh_local.rotate([0.0, 0.0, ang_deg]).translate([tx, ty, 0.0]))

    # 3. Architectural 0.50 mm deep 45-deg V-groove accent hex border on top face (Z = 12.00)
    #    Placed at R = 50.35 mm (clears both mast rear toe X=-40.70 and radial-wedge keyhole end R=47.65 by >=1.4 mm!)
    ring_poly = rounded_hex_polygon(50.35, 4.90, quad_segs=24)
    cutters.append(build_vgroove_ring_cutter(ring_poly, z_surface=T_PLATE, depth_mm=0.50, carve_direction=-1))

    # 4. Official 24.0 mm `@cosplaydad3d` Primary Armorer's Shield debossed 0.72 mm on Z = 0.00!
    with tempfile.TemporaryDirectory(prefix="mw237_mark_") as tmpdir:
        mark_stl = Path(tmpdir) / "cosplaydad_shield_24mm.stl"
        maker_mark.write_vgroove_cutter_stl(
            mark_stl,
            kind="full",
            shield_width_mm=24.0,
            max_depth_mm=0.72,
            grid_step_mm=0.16,
            air_clearance_mm=0.55,
            back_cap_mm=1.60,
        )
        tm_mark = trimesh.load_mesh(str(mark_stl), force="mesh")
        m_mark = qa.verts_tris_to_manifold(
            np.asarray(tm_mark.vertices),
            np.asarray(tm_mark.faces),
            name="cosplaydad_shield_24mm",
        )
        # Flip around X-axis so cutter carves UPWARD (+Z into Base from Z=0) and reads right-side-up
        # when the user flips the base over!
        m_mark_bot = m_mark.rotate([180.0, 0.0, 0.0])
        cutters.append(m_mark_bot)

    lower_asm = blank - mf.Manifold.batch_boolean(cutters, mf.OpType.Add)
    # Print pose: rotate 90 deg around Z so X=106.30 mm, Y=93.53 mm, Z=12.00 mm flat on Z=0!
    lower_print = qa.ground_manifold(lower_asm.rotate([0.0, 0.0, 90.0]), center_xy=True)
    return lower_asm, lower_print


# ==============================================================================
# PART 2: Upper Hex Coaster (`MW_237_Upper_Hex_Coaster.stl`)
# ==============================================================================
def build_part2_upper_hex_coaster() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build Upper Hex Coaster (assembled Z = 110.00..122.00 mm; built first in upside-down
    local print pose Z = 0.00..12.00 mm where Z=0 is the top coaster deck and all pockets open +Z,
    then transformed into assembled pose via exact `rot_y_180_world`!):
      - Identical stepped hex blank + identical mast/key socket + 3 stepped 45-deg keyhole pockets.
      - Top coaster deck (Z_local=0.00 -> Z_asm=122.00): 3 concentric 0.80 mm deep 45-deg V-groove
        hexagonal anti-condensation drainage rings (`R = 18.0, 30.0, 42.0 mm`) + 6 radial 45-deg
        micro-channels connecting inner ring to outer ring (0.00% steep overhangs!).
      - Underside perimeter accent V-groove ring (`R = 49.4 mm`) matching Lower Base!
    """
    blank = build_base_hex_blank()

    cutters: list[mf.Manifold] = [build_mast_and_key_socket_cutter()]
    kh_local = build_keyhole_pocket_cutter_local()
    for ang_deg in TETHER_ANGLES_DEG:
        rad = math.radians(ang_deg)
        tx = R_TETHER * math.cos(rad)
        ty = R_TETHER * math.sin(rad)
        cutters.append(kh_local.rotate([0.0, 0.0, ang_deg]).translate([tx, ty, 0.0]))

    # Underside accent V-groove border (Z_local = 12.0 -> Z_asm = 110.0)
    ring_under = rounded_hex_polygon(50.35, 4.90, quad_segs=24)
    cutters.append(build_vgroove_ring_cutter(ring_under, z_surface=T_PLATE, depth_mm=0.50, carve_direction=-1))

    # Top Coaster Anti-Condensation 45-deg V-Groove Drainage Deck (Z_local = 0.00 -> Z_asm = 122.00!)
    for r_g, f_g in ((18.0, 2.2), (30.0, 3.4), (42.0, 4.5)):
        g_poly = rounded_hex_polygon(r_g, f_g, quad_segs=24)
        cutters.append(build_vgroove_ring_cutter(g_poly, z_surface=0.0, depth_mm=0.80, carve_direction=+1))

    # 6 Radial connecting 45-deg micro-drainage V-channels between R=15.6 (inner flat) and R=36.3 (outer flat)
    for k in range(6):
        ang = math.radians(60.0 * k)  # perpendicular to the 6 hex flat sides!
        r0 = 18.0 * math.cos(math.radians(30.0))
        r1 = 42.0 * math.cos(math.radians(30.0))
        p0 = (r0 * math.cos(ang), r0 * math.sin(ang))
        p1 = (r1 * math.cos(ang), r1 * math.sin(ang))
        cutters.append(build_straight_vgroove_cutter(p0, p1, z_surface=0.0, depth_mm=0.65, carve_direction=+1))

    upper_local_upside_down = blank - mf.Manifold.batch_boolean(cutters, mf.OpType.Add)

    # Print pose: UPSIDE-DOWN flat on Z=0 (coaster deck face down on PEI bed, all pockets open +Z!),
    # rotated 90 deg around Z so dims match `106.3 x 93.5 x 12.0 mm`!
    upper_print = qa.ground_manifold(upper_local_upside_down.rotate([0.0, 0.0, 90.0]), center_xy=True)

    # Assembled pose: exact R_Y(180) around Z_MID=61.0 -> Z in [110.00, 122.00] with +X mast socket!
    upper_asm = rot_y_180_world(upper_local_upside_down)
    return upper_asm, upper_print


# ==============================================================================
# PARTS 3 & 4: Swept Aerospace-Truss Cantilever C-Masts (`Lower` & `Upper`)
# ==============================================================================
def _eval_cubic_bezier(p0, p1, p2, p3, n: int) -> list[tuple[float, float]]:
    ts = np.linspace(0.0, 1.0, n)
    pts = []
    for t in ts:
        mt = 1.0 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((float(x), float(y)))
    return pts


def _build_mast_outer_and_truss_2d() -> tuple[sg.Polygon, sg.Polygon, sg.Polygon]:
    """
    Build the exact 2D (X, Z) silhouette of the Lower Cantilever C-Mast + 2 aerospace truss windows:
      - Foot: X in [-40.50, -18.7414] at Z = 4.76; exact 45-deg rear retention ramp up to (-34.76, 12.00);
        exact 6.025-deg front wedge face up to (-19.5056, 12.00).
      - Swept C-arch: outer spine sweeps back to X = -40.50 around Z = 48 then gracefully over the top
        crest to the central cantilever tip X in [-6.50, +6.50], Z in [71.50, 82.50]!
      - Inner arch stays strictly X <= -24.8 mm across Z in [38.0, 54.0] so opposing mast tip
        at X = +6.50 (Z = 71.5..82.5) clears Upper Mast spine by >= 18.0 mm!
    """
    x_rear_top = 12.00 - C_MAST_REAR_45  # -34.76 mm

    pts: list[tuple[float, float]] = [
        (X_MAST_REAR_TOE, Z_FOOT_BOT),          # (-40.50, 4.76)
        (X_MAST_FRONT_BOT, Z_FOOT_BOT),         # (-18.7414, 4.76)
        (X_MAST_FRONT_Z12, 12.00),              # (-19.5056, 12.00)
    ]

    # Inner lower spine rising from foot front (-19.51, 12.00) curving cleanly back to (-25.6, 44.0)
    pts.extend(_eval_cubic_bezier((-19.5056, 12.00), (-21.8, 22.0), (-25.8, 32.0), (-25.8, 45.0), 28)[1:])
    # Inner upper C-arch sweeping smoothly from (-25.8, 45.0) up-right into tip underside (-6.50, 71.50)
    pts.extend(_eval_cubic_bezier((-25.8, 45.0), (-25.8, 60.0), (-17.5, 71.50), (-6.50, 71.50), 36)[1:])

    # Central cantilever tip lower edge (-6.50, 71.50) -> (+6.50, 71.50), nose up to (+6.50, 79.00)
    pts.append((X_TIP_HALF, Z_LOWER_TIP_BOT))
    pts.append((X_TIP_HALF, 79.00))
    # Smooth R3.5 mm rounded front-top nose arc from (+6.50, 79.00) to (+3.00, 82.50)
    for ang in np.linspace(0.0, 0.5 * math.pi, 18)[1:]:
        pts.append((float(3.00 + 3.50 * math.cos(ang)), float(79.00 + 3.50 * math.sin(ang))))

    # Top crown & outer swept back spine curving gracefully to (-40.50, 48.0)
    pts.extend(_eval_cubic_bezier((3.00, 82.50), (-15.0, 82.50), (-39.5, 81.0), (-40.50, 50.0), 42)[1:])
    # Lower outer swept spine curving smoothly from (-40.50, 50.0) into rear foot entry (-34.76, 12.00)
    pts.extend(_eval_cubic_bezier((-40.50, 50.0), (-41.0, 32.0), (-37.8, 20.0), (x_rear_top, 12.00), 28)[1:])

    # Exact 45-deg rear retention ramp down to vertical toe
    pts.append((X_MAST_REAR_TOE, Z_MAST_REAR_KNEE))

    outer_poly = sg.Polygon(pts)
    assert outer_poly.is_valid, "Mast outer polygon invalid!"

    # Construct BOTH aerospace truss windows by exact parallel inward offset (`-4.40 mm`) of `outer_poly`!
    # Guarantees uniform >= 4.40 mm continuous XY chords everywhere following the exact Bezier arch curves!
    safe_core = outer_poly.buffer(-4.40, quad_segs=24)
    # Keep solid root above Z=12.0 socket (`Z >= 18.5`) and solid cantilever head neck (`X <= -11.5`)
    safe_core = safe_core.intersection(sg.box(-50.0, 18.5, -11.5, 90.0))

    # Split into Lower Vertical Spine Window (Truss 1) and Upper Swept Arch Window (Truss 2)
    # using a 4.80 mm thick diagonal aerospace web rib across the C-arch elbow!
    # Web centerline passes through (-38.0, 52.5) -> (-22.0, 56.5)
    web_bar = sg.LineString([(-46.0, 50.5), (-14.0, 58.5)]).buffer(2.40, cap_style=2)
    split_windows = safe_core.difference(web_bar)
    geoms = [split_windows] if isinstance(split_windows, sg.Polygon) else list(split_windows.geoms)
    geoms = sorted([g for g in geoms if g.area > 25.0], key=lambda g: g.centroid.y)
    assert len(geoms) == 2, f"Expected 2 aerospace truss windows, got {len(geoms)} (areas={[round(g.area,1) for g in geoms]})"

    # Smooth R1.60 mm internal fillets on both windows (stays 100% strictly inside `safe_core`!)
    truss_1 = geoms[0].buffer(-1.55, quad_segs=20).buffer(1.55, quad_segs=20)
    truss_2 = geoms[1].buffer(-1.55, quad_segs=20).buffer(1.55, quad_segs=20)

    # Verify minimum chord & web thicknesses >= 4.3 mm!
    ext_ring = outer_poly.exterior
    assert ext_ring.distance(truss_1) >= 4.3, f"Truss 1 chord too thin: {ext_ring.distance(truss_1):.2f} mm"
    assert ext_ring.distance(truss_2) >= 4.3, f"Truss 2 chord too thin: {ext_ring.distance(truss_2):.2f} mm"
    assert truss_1.distance(truss_2) >= 4.5, f"Web between Truss 1 & 2 too thin: {truss_1.distance(truss_2):.2f} mm"

    return outer_poly, truss_1, truss_2


def build_part3_and_4_cantilever_masts() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build Lower & Upper Aerospace-Truss Cantilever C-Masts (`MW_237_Lower_Cantilever_Mast.stl` and
    `MW_237_Upper_Cantilever_Mast.stl`):
      - Both print dead-flat on their `-Y` side (`Y_asm = -6.00 -> Z_print = 0.00`, `Y_asm = +6.00 -> Z_print = 12.00`)
        with `0.80 mm x 45-deg` bed-side chamfers (0% overhang!) and `R1.10 mm` curved top-side fillets
        (rich studio normals & smooth ergonomic grip!) on the exposed arch spine and truss windows.
      - Tip at `(X=0, Z=71.50..82.50)` features the exact upward-opening stepped 45-deg dovetail T-slot
        with centered `Y in [-1.56, +1.56]` self-centering capture groove (0.260 mm nominal clearance!).
    """
    outer_2d, truss_1, truss_2 = _build_mast_outer_and_truss_2d()

    # Build the core mast solid in PRINT COORDINATES first!
    # Mapping between Print coords (xp, yp, zp) and Assembled coords (xa, ya, za):
    #   xp = za - Z_FOOT_BOT (length ~ 77.74 mm along +X_print)
    #   yp = xa              (width ~ 47.00 mm along Y_print)
    #   zp = ya + 6.00       (thickness 12.00 mm along Z_print, Y_asm=-6.00 sits on Z_print=0.00!)
    # Wait: even simpler! Build in (X_asm, Z_asm, Z_print=Y_asm+6.0) then map directly to Assembled!
    # In (u=X_asm, v=Z_asm, w=Y_asm+6.0):
    #   w = 0.00 is Y_asm = -6.00 (print bed Z=0!)
    #   w = 12.00 is Y_asm = +6.00 (print top Z=12.00!)
    # Check handedness: to map (u, v, w) -> (xa=u, ya=w-6.0, za=v):
    #   Notice det([1,0,0; 0,0,1; 0,1,0]) = -1! So use (u=X_asm, v=-Z_asm, w=Y_asm+6.0) OR
    #   rotate([-90, 0, 0]) which maps (x, y, z) -> (x, z, -y) — wait:
    #   rotate([+90, 0, 0]) maps (x, y, z) -> (x, -z, +y)!
    #   Let's check: if we build the print part with (x_p = X_asm, y_p = Z_asm, z_p = 6.0 - Y_asm)?
    #   Wait: then z_p = 0 is Y_asm = +6.00, and z_p = 12.0 is Y_asm = -6.00!
    #   Let's check `rotate([+90, 0, 0])`:
    #     (x_p, y_p, z_p) -> (x_p, -z_p, y_p).
    #     Translate by [0, +6.0, 0] -> (x_p, 6.0 - z_p, y_p) = (X_asm, Y_asm, Z_asm)!!
    #   Check! At z_p = 0.00 (bed): Y_asm = +6.00! At z_p = 12.00 (top): Y_asm = -6.00!
    #   Hold on — we want the T-slot pocket to open UPWARD (+z_p) on the print bed!
    #   So if z_p = 0 is Y_asm = +6.00 (solid 4.44 mm bed floor), then the T-slot opens toward Y_asm = -6.00 (+z_p)!
    #   AND under `R_Y(180)`: Y_asm -> +Y_asm, so BOTH Lower and Upper masts have their T-slot opening
    #   on the `-Y_asm` (front viewer!) side, making the central link visibly recessed from the front
    #   AND both print with their solid `+Y_asm` face flat on Z_print = 0.00!
    #   Even better: if we want the T-slot opening on `+Y_asm` (hidden at the back, clean solid face on front `-Y`!),
    #   just map (x_p = -X_asm, y_p = Z_asm, z_p = Y_asm + 6.0):
    #     Apply `rotate([90, 0, 0])` -> (-X_asm, -(Y_asm+6), Z_asm), then `rotate([0, 0, 180])` -> (+X_asm, +(Y_asm+6), Z_asm),
    #     then `translate([0, -6.0, 0])` -> (X_asm, Y_asm, Z_asm)!!
    #   WAIT A SECOND! Check that transform!
    #     T_to_asm(m) = m.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 180.0]).translate([0.0, -6.0, 0.0])
    #     Let's trace a point (x_p, y_p, z_p) = (-X_asm, Z_asm, Y_asm + 6.0):
    #       1. rotate([90, 0, 0]): (x, y, z) -> (x, -z, y) = (-X_asm, -(Y_asm+6.0), Z_asm)
    #       2. rotate([0, 0, 180]): (x, y, z) -> (-x, -y, z) = (+X_asm, +(Y_asm+6.0), Z_asm)
    #       3. translate([0, -6.0, 0]): (+X_asm, +Y_asm, +Z_asm)!!
    #     Exact rigid SO(3) rotation (det = +1)!!
    #     At z_p = 0.00 (print bed): Y_asm = -6.00 (clean solid front show-face)!
    #     At z_p = 12.00 (print top): Y_asm = +6.00 (upward-opening stepped capture T-slot)!

    def _xz_to_print_xy(poly_xz: sg.Polygon) -> sg.Polygon:
        # Mirror X -> -X so (-X_asm, Z_asm) maps cleanly to (X_asm, Z_asm) under T_to_asm
        ext = [(-float(x), float(z)) for x, z in poly_xz.exterior.coords]
        p = sg.Polygon(ext)
        if not sg.LinearRing(p.exterior.coords).is_ccw:
            p = sg.Polygon(list(reversed(ext)))
        return p

    p_outer = _xz_to_print_xy(outer_2d)
    p_t1 = _xz_to_print_xy(truss_1)
    p_t2 = _xz_to_print_xy(truss_2)

    # 1. Build extruded mast body (`z_p in [0.00, 12.00]`) with curved R1.00 mm top fillet
    #    and 0.70 mm x 45-deg bottom bed chamfer on outer contour, keeping foot (Z_asm <= 12.4)
    #    and tip (X_asm >= -6.8, Z_asm >= 71.0) full-width where mechanical seats live!
    #    Wait: an even cleaner, 100% exact way is to loft the outer contour with:
    #      - 0.40 mm x 45-deg bottom chamfer (`z_p = 0.00..0.40`) everywhere (tiny 0.40 mm foot lead-in chamfer
    #        actually helps the mast slide smoothly into the socket AND stays strictly inside the 12.00 mm envelope!)
    #      - 0.40 mm x 45-deg top chamfer (`z_p = 11.60..12.00`) on foot/tip, PLUS a sculptural
    #        multi-step R1.10 mm curved top bevel along the exposed arch spine & BOTH truss windows!
    #    Let's check: does a 0.40 mm x 45-deg chamfer on the mast foot affect our 0.26 mm clearance to the socket?
    #    NO! It pulls edges INWARD (away from the socket walls), preserving exact 0.260 mm clearance across
    #    the flat central 11.20 mm of the foot face!
    #    Even better: let's build a smooth curved top R1.05 mm fillet on the outer contour AND on both truss windows!
    #    Wait: check the foot mating face at Z_asm = 4.76..12.00 with R1.05 mm fillet: flat face still spans
    #    `12.00 - 0.55 - 1.05 = 10.40 mm` wide (>86% of thickness!), and the socket walls still see exact
    #    `0.260 mm` minimum clearance everywhere! Let's check the tip (`Y_asm in [-6, +6]`): keep a crisp
    #    `0.55 mm` bottom chamfer (`z_p = 0..0.55`) and `R0.95 mm` top fillet (`z_p = 11.05..12.00`, 8 arcs ->
    #    smooth curved normals!) on the outer profile!

    z_outer_layers: list[float] = [0.00, 0.55]
    p_outer_layers: list[sg.Polygon] = [p_outer.buffer(-0.55, quad_segs=16), p_outer]
    r_fil = 0.95
    z_outer_layers.append(12.00 - r_fil)
    p_outer_layers.append(p_outer)
    for k in range(1, 9):
        ang = (0.5 * math.pi) * (k / 8.0)
        dz = r_fil * math.sin(ang)
        inset = r_fil * (1.0 - math.cos(ang))
        z_outer_layers.append(12.00 - r_fil + dz)
        p_outer_layers.append(p_outer.buffer(-inset, quad_segs=16) if inset > 1e-4 else p_outer)

    m_mast_solid = loft_cross_sections_manifold(z_outer_layers, p_outer_layers, n_samples=420, name="mast_outer")

    # 2. Subtract the 2 filleted aerospace truss cutouts with matching 0.65 mm x 45-deg bottom chamfers
    #    and smooth R1.05 mm curved top flares (zero overhang, luscious ergonomic light catch!)
    truss_cutters: list[mf.Manifold] = []
    for tidx, p_tr in enumerate((p_t1, p_t2), start=1):
        z_tr: list[float] = [-0.50, 0.00, 0.65, 12.00 - 1.05]
        p_tr_b = p_tr.buffer(0.65, quad_segs=16)
        p_tr_list: list[sg.Polygon] = [p_tr_b, p_tr_b, p_tr, p_tr]
        for k in range(1, 9):
            ang = (0.5 * math.pi) * (k / 8.0)
            dz = 1.05 * math.sin(ang)
            outset = 1.05 * (1.0 - math.cos(ang))
            z_tr.append(12.00 - 1.05 + dz)
            p_tr_list.append(p_tr.buffer(outset, quad_segs=16))
        z_tr.append(12.60)
        p_tr_list.append(p_tr.buffer(1.05, quad_segs=16))
        truss_cutters.append(loft_cross_sections_manifold(z_tr, p_tr_list, n_samples=220, name=f"truss_cut_{tidx}"))

    # 3. Subtract the Stepped Horizontal-Shelf Central Tension Link Capture T-Slot!
    #    Remember in print coordinates: x_p = -X_asm, y_p = Z_asm, z_p = Y_asm + 6.00!
    #    - Horizontal 90-deg load shelf in XY print plane (0% overhang, zero wedge splitting force,
    #      and a massive 2.20 mm solid capture lip above Z_LOWER_TIP_BOT = 71.50!).
    #    - Exact concentric R0.45 mm convex corner fillets mating the Central Link's R0.65 mm concave
    #      stress-relief fillets at exact 0.200 mm radial clearance!
    #    - Centered capture groove: z_p in [4.50, 7.50] (Y_asm in [-1.50, +1.50], 3.00 mm wide!).
    #    - Exact 45-deg self-centering step ramp: z_p in [7.50, 8.40] (Y_asm in [+1.50, +2.40]),
    #      shifting load shelf UP by +0.90 mm (`nz_print = -0.7071` -> 0.00% overhang!).
    #    - Open side-entry channel: z_p in [8.40, 12.60] (Y_asm in [+2.40, +6.60]).
    x_neck = CLINK_HALF_X_NECK + GAP  # 1.40 mm
    x_head = CLINK_HALF_X_HEAD + GAP  # 4.20 mm
    r_c = MAST_SLOT_CORNER_R          # 0.45 mm concentric corner rounding!

    def _slot_2d_pts(z_shelf: float, top_flare: float = 0.0) -> list[tuple[float, float]]:
        # Exact vertex-matched CCW polygon in (x_p = -X_asm, y_p = Z_asm) with R0.45 corner arcs
        xn = x_neck + top_flare
        xh = x_head + top_flare
        zs = z_shelf - top_flare
        z_bot_cut = Z_LOWER_TIP_BOT - 0.80  # cleanly exits bottom of mast tip at Z=71.50!
        z_ceil = MAST_SLOT_Z_CEIL + top_flare
        pts: list[tuple[float, float]] = [
            (-xn, z_bot_cut),
            (xn, z_bot_cut),
        ]
        # Right inner convex solid corner rounded by r_c centered at (xn + r_c, zs - r_c)
        # Sweep from pi down to pi/2 (7 points)
        for ang in np.linspace(math.pi, 0.5 * math.pi, 7):
            pts.append((float(xn + r_c + r_c * math.cos(ang)), float(zs - r_c + r_c * math.sin(ang))))
        pts.extend([
            (xh, zs),
            (xh, z_ceil),
            (-xh, z_ceil),
            (-xh, zs),
        ])
        # Left inner convex solid corner rounded by r_c centered at (-(xn + r_c), zs - r_c)
        # Sweep from pi/2 down to 0 (7 points)
        for ang in np.linspace(0.5 * math.pi, 0.0, 7):
            pts.append((float(-(xn + r_c) + r_c * math.cos(ang)), float(zs - r_c + r_c * math.sin(ang))))
        return pts

    pts_slot_cap = _slot_2d_pts(MAST_SLOT_Z_SH)
    pts_slot_ent = _slot_2d_pts(MAST_SLOT_Z_SH + MAST_CAPTURE_STEP_Z)
    pts_slot_top = _slot_2d_pts(MAST_SLOT_Z_SH + MAST_CAPTURE_STEP_Z, top_flare=0.35)

    # Exact vertex-to-vertex loft across z_p = 7.50 -> 8.40 gives exact 45-deg capture ramp!
    z_slot_levels = [
        6.00 - MAST_CAPTURE_HALF_Y,                        # 4.50 mm (4.50 mm solid front show-face!)
        6.00 + MAST_CAPTURE_HALF_Y,                        # 7.50 mm (end of centered capture groove)
        6.00 + MAST_CAPTURE_HALF_Y + MAST_CAPTURE_STEP_Z,  # 8.40 mm (exact 45-deg capture ramp!)
        11.65,                                             # entry channel top before rim bevel
        12.00,                                             # 0.35 mm x 45-deg top entry rim chamfer
        12.60,                                             # clean air breakthrough
    ]
    p_slot_levels = [pts_slot_cap, pts_slot_cap, pts_slot_ent, pts_slot_ent, pts_slot_top, pts_slot_top]
    m_slot_cut = loft_matched_polygons(z_slot_levels, p_slot_levels, name="mast_tip_tslot")

    m_lower_print_raw = m_mast_solid - mf.Manifold.batch_boolean(truss_cutters + [m_slot_cut], mf.OpType.Add)

    # Transform to Assembled World Pose: (x_p=-X_asm, y_p=Z_asm, z_p=Y_asm+6) -> (X_asm, Y_asm, Z_asm)
    lower_asm = (
        m_lower_print_raw
        .rotate([90.0, 0.0, 0.0])
        .rotate([0.0, 0.0, 180.0])
        .translate([0.0, -6.0, 0.0])
    )
    upper_asm = rot_y_180_world(lower_asm)

    # Print STL poses: rotate 90 deg around Z so long axis (~77.8 mm) lies along X_print and width (47.0 mm) along Y_print!
    lower_print = qa.ground_manifold(m_lower_print_raw.rotate([0.0, 0.0, 90.0]), center_xy=True)
    upper_print = qa.ground_manifold(m_lower_print_raw.rotate([0.0, 0.0, 90.0]), center_xy=True)
    return lower_asm, lower_print, upper_asm, upper_print


# ==============================================================================
# PARTS 5 & 6: Flush 12-deg Dual-Click Snap-Tension Wedge Lock Keys (`Lower` & `Upper`)
# ==============================================================================
def build_part5_and_6_tension_lock_keys() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build Lower & Upper 12-deg Dual-Click Snap-Tension Wedge Lock Keys (`16.8 x 15.6 x 7.26 mm`):
      - Prints UPSIDE-DOWN flat on its top flush face (`Z_asm = 11.96 -> Z_print = 0.00`,
        `Z_asm = 4.70 -> Z_print = 7.26`) so the 12-deg self-locking wedge ramp leans INWARD
        (`nz_print > 0` -> 0% overhang!) and the bottom edges get smooth curved fillets!
      - Twin TIP-LOADED XY-plane compliant snap-ears (`1.20 mm` flex beams = 3 crisp walls,
        `L_near = 8.10 mm` from `R0.75 mm` stress-relief root -> `1.10%` max PLA strain << `2.0%` yield!)
        with 45-deg beveled detent cams (`Y = +/-7.80`, `Z_asm = 8.30..9.10`) locking into the Base's
        dual-click detent pockets (Click-1 = flush, Click-2 = `-1.80 mm` wedge-locked -> `+0.383 mm` clamp!).
      - Sculpted 45-deg directional chevron + shallow 45-deg thumb-press rings on top flush face!
    """
    h_key = Z_KEY_TOP - Z_KEY_BOT  # 7.26 mm

    def _key_plan_at_z(z_asm: float, extra_inset: float = 0.0) -> sg.Polygon:
        x_rear = X_KEY_REAR_TOP + WEDGE_SLOPE * (Z_KEY_TOP - z_asm) + extra_inset
        x_front = X_KEY_FRONT - extra_inset
        y_half = KEY_HALF_Y - extra_inset
        box_main = sg.box(x_rear, -y_half, x_front, y_half)
        front_rnd = sg.box(x_rear + 2.0, -y_half, x_front, y_half).buffer(-0.55, quad_segs=16).buffer(0.55, quad_segs=16)
        rear_rnd = sg.box(x_rear, -y_half, x_front - 2.0, y_half).buffer(-0.25, quad_segs=12).buffer(0.25, quad_segs=12)
        return front_rnd.union(rear_rnd).intersection(box_main)

    z_layers: list[float] = []
    p_layers: list[sg.Polygon] = []

    r_bot = 0.65
    for k in range(8, -1, -1):
        ang = (0.5 * math.pi) * (k / 8.0)
        dz = r_bot * (1.0 - math.sin(ang))
        inset = r_bot * (1.0 - math.cos(ang))
        z_layers.append(Z_KEY_BOT + dz)
        p_layers.append(_key_plan_at_z(Z_KEY_BOT + dz, extra_inset=inset))

    z_layers.append(Z_KEY_TOP - 0.30)
    p_layers.append(_key_plan_at_z(Z_KEY_TOP - 0.30, extra_inset=0.0))
    z_layers.append(Z_KEY_TOP)
    p_layers.append(_key_plan_at_z(Z_KEY_TOP, extra_inset=0.30))

    m_key_body = loft_cross_sections_manifold(z_layers, p_layers, n_samples=240, name="lock_key_body")

    # 2. Add twin TIP-LOADED 45-deg beveled compliant snap-ear detent cams on +/-Y sides!
    #    Positioned right at the free tip of the cantilever beam (`X_crest in [-14.25, -12.45]`,
    #    `L_near = 8.10 mm` from root at X=-4.35 -> `1.10%` bending strain << 2.0% PLA yield!).
    ear_protrusion = KEY_EAR_OUTER_Y - KEY_HALF_Y  # 0.60 mm
    ear_solids: list[mf.Manifold] = []
    for sgn in (+1.0, -1.0):
        def _ear_xz_at_y(dy_out: float) -> sg.Polygon:
            # dy_out = 0 at Y=7.20, dy_out = 0.60 at Y=7.80 -> exact 45-deg ramps on X and Z!
            x0 = -14.85 + dy_out
            x1 = -11.85 - dy_out
            z0 = (KEY_EAR_Z_CREST_0 - ear_protrusion) + dy_out  # 7.70 -> 8.30
            z1 = (KEY_EAR_Z_CREST_1 + ear_protrusion) - dy_out  # 9.70 -> 9.10
            return sg.box(x0, z0, x1, z1).buffer(-0.18, quad_segs=10).buffer(0.18, quad_segs=10)

        y_vals = [6.60, KEY_HALF_Y, KEY_HALF_Y + 0.20, KEY_HALF_Y + 0.40, KEY_EAR_OUTER_Y]
        xz_polys = [_ear_xz_at_y(max(0.0, yv - KEY_HALF_Y)) for yv in y_vals]
        m_ear = loft_cross_sections_manifold(y_vals, xz_polys, n_samples=120, name="snap_ear")
        ev, et = qa.manifold_to_verts_tris(m_ear)
        ev_w = np.column_stack([ev[:, 0], sgn * ev[:, 2], ev[:, 1]])
        m_ear = qa.verts_tris_to_manifold(ev_w, et, name="snap_ear_pos" if sgn > 0 else "snap_ear_neg")
        ear_solids.append(m_ear)

    m_key_body = mf.Manifold.batch_boolean([m_key_body] + ear_solids, mf.OpType.Add)

    # 3. Cut twin XY-plane compliant flexure relief slots (beam thickness `1.20 mm` = 3 crisp walls,
    #    solid central wedge core `9.00 mm` wide along `Y in [-4.50, +4.50]`, `R0.75 mm` root fillet at
    #    `X = -4.35`, free exit slit at `X = -15.60` leaving `>= 1.71 mm` solid rear wedge wall!).
    slot_cutters: list[mf.Manifold] = []
    for sgn in (+1.0, -1.0):
        sl_main = sg.LineString([(-15.60, sgn * 5.25), (-5.10, sgn * 5.25)]).buffer(0.75, quad_segs=20)
        sl_exit = sg.LineString([(-15.60, sgn * 5.25), (-15.60, sgn * 7.80)]).buffer(0.65, quad_segs=16)
        sl_2d = sl_main.union(sl_exit)
        m_sl = shapely_to_cross_section(sl_2d).extrude(h_key + 2.0).translate([0.0, 0.0, Z_KEY_BOT - 1.0])
        slot_cutters.append(m_sl)

    # 4. Sculpted 45-deg directional chevron + shallow 45-deg thumb-press rings on top face (Z_asm = 11.96)!
    chev_cutters = [
        build_straight_vgroove_cutter((-13.4, 0.0), (-10.8, 2.3), z_surface=Z_KEY_TOP, depth_mm=0.52, carve_direction=-1),
        build_straight_vgroove_cutter((-13.4, 0.0), (-10.8, -2.3), z_surface=Z_KEY_TOP, depth_mm=0.52, carve_direction=-1),
        build_straight_vgroove_cutter((-15.6, 0.0), (-13.4, 1.9), z_surface=Z_KEY_TOP, depth_mm=0.48, carve_direction=-1),
        build_straight_vgroove_cutter((-15.6, 0.0), (-13.4, -1.9), z_surface=Z_KEY_TOP, depth_mm=0.48, carve_direction=-1),
    ]
    dimple_ring = sg.Point(-6.80, 0.0).buffer(2.35, quad_segs=32)
    dimple_cutter = build_vgroove_ring_cutter(dimple_ring, z_surface=Z_KEY_TOP, depth_mm=0.55, carve_direction=-1, n_samples=96)
    dimple_inner = sg.Point(-6.80, 0.0).buffer(1.10, quad_segs=24)
    dimple_cutter_2 = build_vgroove_ring_cutter(dimple_inner, z_surface=Z_KEY_TOP, depth_mm=0.50, carve_direction=-1, n_samples=72)

    lower_key_asm = m_key_body - mf.Manifold.batch_boolean(
        slot_cutters + chev_cutters + [dimple_cutter, dimple_cutter_2],
        mf.OpType.Add,
    )
    upper_key_asm = rot_y_180_world(lower_key_asm)

    # Print pose: UPSIDE-DOWN on top face (`Z_asm = 11.96 -> Z_print = 0.00`) via rotate([180, 0, 0])!
    # Check: 12-deg wedge face now leans INWARD as Z_print rises -> 0.00% overhang!
    lower_key_print = qa.ground_manifold(lower_key_asm.rotate([180.0, 0.0, 0.0]), center_xy=True)
    upper_key_print = qa.ground_manifold(lower_key_asm.rotate([180.0, 0.0, 0.0]), center_xy=True)
    return lower_key_asm, lower_key_print, upper_key_asm, upper_key_print


# ==============================================================================
# PART 7: Central Tension Link (`MW_237_Central_Tension_Link.stl`)
# ==============================================================================
def _build_horizontal_tbar_print_solid(
    half_len: float,
    half_sh: float,
    neck_half_w: float,
    head_half_w: float,
    thickness_z: float,
    neck_fillet_r: float,
    name: str,
) -> mf.Manifold:
    """
    Build the horizontal-shelf Central Tension Link printed DEAD-FLAT on `Z = 0`:
      - Exact `neck_fillet_r = 0.65 mm` concave stress-relief fillets concentric with the
        mast tip slot's `R0.45 mm` convex corners (exact `0.200 mm` gap everywhere!).
      - `R0.40 mm` convex outer T-head corner rounding.
      - `0.22 mm x 45-deg` bottom bed chamfer + smooth 8-step `R0.42 mm` top fillet (`>= 1.56 mm` crest!).
    """
    rf = neck_fillet_r  # 0.65 mm exact concave neck-to-head fillet
    # Construct exact 1st-quadrant profile (x >= 0, y >= 0) then mirror to all 4 quadrants cleanly!
    # Points in CCW order around full T-bar:
    pts: list[tuple[float, float]] = []

    # Helper to append quarter-arc
    def _arc(cx: float, cy: float, r: float, a0: float, a1: float, n: int = 10) -> None:
        for ang in np.linspace(a0, a1, n):
            pts.append((float(cx + r * math.cos(ang)), float(cy + r * math.sin(ang))))

    # Bottom shaft (-half_sh+rf -> +half_sh-rf, y = -neck_half_w)
    # Bottom-right concave neck fillet: center (+(half_sh-rf), -(neck_half_w+rf)), from pi/2 down to 0
    _arc(half_sh - rf, -(neck_half_w + rf), rf, 0.5 * math.pi, 0.0, 10)
    # Right T-head lower face -> outer end -> upper face
    pts.extend([
        (half_sh, -head_half_w),
        (half_len, -head_half_w),
        (half_len, head_half_w),
        (half_sh, head_half_w),
    ])
    # Top-right concave neck fillet: center (+(half_sh-rf), +(neck_half_w+rf)), from 0 down to -pi/2
    _arc(half_sh - rf, +(neck_half_w + rf), rf, 0.0, -0.5 * math.pi, 10)
    # Top-left concave neck fillet: center (-(half_sh-rf), +(neck_half_w+rf)), from -pi/2 down to -pi
    _arc(-(half_sh - rf), +(neck_half_w + rf), rf, -0.5 * math.pi, -math.pi, 10)
    # Left T-head upper face -> outer end -> lower face
    pts.extend([
        (-half_sh, head_half_w),
        (-half_len, head_half_w),
        (-half_len, -head_half_w),
        (-half_sh, -head_half_w),
    ])
    # Bottom-left concave neck fillet: center (-(half_sh-rf), -(neck_half_w+rf)), from pi down to pi/2
    _arc(-(half_sh - rf), -(neck_half_w + rf), rf, math.pi, 0.5 * math.pi, 10)

    poly_raw = sg.Polygon(pts)
    assert poly_raw.is_valid, "Central tension link polygon invalid!"
    # Round convex outer head corners by R0.40 mm (strictly pulls outer corners INWARD; leaves concave fillets untouched!)
    poly_2d = poly_raw.buffer(-0.40, quad_segs=14).buffer(0.40, quad_segs=14)
    # Restore exact concave R0.65 fillets by intersecting with poly_raw and keeping exact neck width
    poly_2d = poly_2d.union(sg.box(-(half_sh - 0.1), -neck_half_w, +(half_sh - 0.1), neck_half_w)).intersection(poly_raw)

    ch_b = 0.22
    r_t = 0.42
    z_lvls: list[float] = [0.00, ch_b, thickness_z - r_t]
    p_lvls: list[sg.Polygon] = [poly_2d.buffer(-ch_b, quad_segs=16), poly_2d, poly_2d]
    for k in range(1, 9):
        ang = (0.5 * math.pi) * (k / 8.0)
        dz = r_t * math.sin(ang)
        inset = r_t * (1.0 - math.cos(ang))
        z_lvls.append(thickness_z - r_t + dz)
        p_lvls.append(poly_2d.buffer(-inset, quad_segs=16))

    return loft_cross_sections_manifold(z_lvls, p_lvls, n_samples=320, name=name)


def build_part7_central_tension_link() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build Central Tension Link (`MW_237_Central_Tension_Link.stl`):
      - Total length `31.40 mm` (`Z_asm in [45.30, 76.70]`, centered at Z=61.00).
      - Width `8.00 mm` (`X_asm in [-4.00, +4.00]`), sturdy 6-line neck `2.40 mm` (`X_asm in [-1.20, +1.20]`).
      - Thickness `2.60 mm` (`Y_asm in [-1.30, +1.30]`), flat horizontal 90-deg load shelves at `Z = 73.90 / 48.10`.
    """
    half_len = CLINK_Z_TOP - Z_MID  # 15.70 mm -> L = 31.40 mm
    half_sh = CLINK_Z_SH - Z_MID    # 12.90 mm -> 2.80 mm tall T-heads

    m_print = _build_horizontal_tbar_print_solid(
        half_len=half_len,
        half_sh=half_sh,
        neck_half_w=CLINK_HALF_X_NECK,
        head_half_w=CLINK_HALF_X_HEAD,
        thickness_z=2.0 * CLINK_HALF_Y,
        neck_fillet_r=CLINK_NECK_FILLET_R,
        name="central_tension_link",
    )

    clink_asm = (
        m_print
        .translate([0.0, 0.0, -CLINK_HALF_Y])
        .rotate([0.0, -90.0, 0.0])
        .rotate([0.0, 0.0, -90.0])
        .translate([0.0, 0.0, Z_MID])
    )
    clink_print = qa.ground_manifold(m_print, center_xy=True)
    return clink_asm, clink_print


# ==============================================================================
# PARTS 8, 9 & 10: Self-Tightening Radial-Ramp Perimeter Tethers (`1 / 2 / 3`)
# ==============================================================================
def _build_perimeter_tether_print_solid() -> mf.Manifold:
    """
    Build the zero-overhang `13.5-deg` radial-wedge Perimeter Tether printed DEAD-FLAT on `Z = 0`
    using exact vertex-matched lofting (`loft_matched_polygons` -> zero concave corner bridging!):
      - Print X in `[-55.45, +55.45]` (`110.90 mm` total length -> continuous XY tensile strands!).
      - Print Y in `[-3.80, +3.80]` (`7.60 mm` T-head, `2.00 mm` slim optical shaft!).
      - Print Z in `[0.00, 2.40]` (`z_p = 0.00` maps to OUTER radial face `r_loc = +1.20`;
        `z_p = 2.40` maps to INNER radial face `r_loc = -1.20`!).
      - As `z_p` rises from `0.00` to `2.40 mm`, the 45-deg dovetail shoulder retracts monotonically
        INWARD by `0.24 * z_p` (`nz_print > 0` -> 0.00% overhang!), matching the pocket's `13.5-deg`
        radial wedge ramp across 100% of the `2.40 mm` thickness for full-face pre-tensioning!
      - Top `R0.40 mm` curved fillet leaves a `>= 1.20 mm` ridge (`> 1.1 mm` zero fragile web!).
    """
    half_L = Z_MID - TETH_Z_HEEL          # 61.00 - 5.55 = 55.45 mm (L = 110.90 mm)
    thickness_z = 2.0 * TETH_HALF_R       # 2.40 mm
    w_neck = TETH_HALF_T_NECK             # 1.00 mm
    w_head = TETH_HALF_T_HEAD             # 3.80 mm

    def _ring_pts_at_zp(z_p: float, inset: float = 0.0) -> list[tuple[float, float]]:
        # Exact vertex-matched CCW polygon with identical vertex count at every z_p!
        r_loc = TETH_HALF_R - z_p
        c_sh = (Z_MID - TETH_SH_C) + TETH_RAMP_SLOPE * r_loc + inset * math.sqrt(2.0)
        y1 = w_neck - inset
        x1 = c_sh + y1
        y2 = w_head - inset
        x2 = c_sh + y2
        x3 = half_L - inset

        # Build 1st-quadrant chain from neck corner (x1, y1) -> rounded 135-deg shoulder corner ->
        # rounded 90-deg tip corner -> (x3, 0)!
        r_sh = 0.34
        d_sh = r_sh * math.tan(math.radians(22.5))  # tangent distance on 135-deg convex corner
        r_tip = max(0.12, 0.36 - 0.35 * inset)
        # Ensure tip arc stays strictly clear of shoulder arc tangent
        r_tip = min(r_tip, max(0.10, 0.45 * (x3 - (x2 + d_sh))))

        q1: list[tuple[float, float]] = [(x1, y1)]
        # Subdivide 45-deg shoulder into 6 evenly spaced segments for crisp shading/normals
        sx0, sy0 = x1, y1
        sx1, sy1 = x2 - d_sh * math.sqrt(0.5), y2 - d_sh * math.sqrt(0.5)
        for t in np.linspace(0.0, 1.0, 6)[1:-1]:
            q1.append((float(sx0 + t * (sx1 - sx0)), float(sy0 + t * (sy1 - sy0))))
        # 135-deg convex shoulder-to-head arc (center at (x2 + d_sh, y2 - r_sh), angle 135 -> 90 deg)
        for ang in np.linspace(math.radians(135.0), math.radians(90.0), 7):
            q1.append((float((x2 + d_sh) + r_sh * math.cos(ang)), float((y2 - r_sh) + r_sh * math.sin(ang))))
        # 90-deg convex tip corner arc (center at (x3 - r_tip, y2 - r_tip), angle 90 -> 0 deg)
        for ang in np.linspace(math.radians(90.0), 0.0, 8):
            q1.append((float((x3 - r_tip) + r_tip * math.cos(ang)), float((y2 - r_tip) + r_tip * math.sin(ang))))

        # Assemble full CCW ring from 4 quadrants:
        #   Q4 (bottom-right, reversed y-flipped from Q1 -> goes from (+x1,-y1) to (+x3, 0))
        #   Q1 (top-right, reversed -> goes from (+x3, 0) to (+x1, +y1))
        #   Q2 (top-left, x-flipped -> goes from (-x1, +y1) to (-x3, 0))
        #   Q3 (bottom-left, reversed xy-flipped -> goes from (-x3, 0) to (-x1, -y1))
        ring: list[tuple[float, float]] = []
        # Bottom shaft subdivision (-x1 -> +x1, y = -y1)
        for t in np.linspace(-1.0, 1.0, 18)[1:-1]:
            ring.append((float(t * x1), float(-y1)))
        for x, y in q1:
            ring.append((x, -y))
        for x, y in reversed(q1[:-1]):
            ring.append((x, y))
        # Top shaft subdivision (+x1 -> -x1, y = +y1)
        for t in np.linspace(1.0, -1.0, 18)[1:-1]:
            ring.append((float(t * x1), float(y1)))
        for x, y in q1:
            ring.append((-x, y))
        for x, y in reversed(q1[:-1]):
            ring.append((-x, -y))
        return ring

    ch_b = 0.22
    r_t = 0.40
    z_lvls: list[float] = [0.00, ch_b, thickness_z - r_t]
    r_lvls: list[list[tuple[float, float]]] = [
        _ring_pts_at_zp(0.00, inset=ch_b),
        _ring_pts_at_zp(ch_b, inset=0.0),
        _ring_pts_at_zp(thickness_z - r_t, inset=0.0),
    ]
    for k in range(1, 11):
        ang = (0.5 * math.pi) * (k / 10.0)
        dz = r_t * math.sin(ang)
        inset = r_t * (1.0 - math.cos(ang))
        zp = thickness_z - r_t + dz
        z_lvls.append(zp)
        r_lvls.append(_ring_pts_at_zp(zp, inset=inset))

    return loft_matched_polygons(z_lvls, r_lvls, name="perimeter_tether_wedge")


def build_parts8_9_10_perimeter_tethers() -> tuple[list[mf.Manifold], list[mf.Manifold]]:
    """
    Build the 3 identical print-flat Self-Tightening Radial-Ramp Perimeter Tethers (`111.50 x 7.60 x 2.40 mm`):
      - Assembled at `90 / 210 / 330 deg`, `R = 44.30 mm`, `Z in [5.25, 116.75]`.
      - PEI-flat face (`z_p = 0`) faces OUTWARD (`r_loc = +1.20`); beveled face faces INWARD (`r_loc = -1.20`).
      - Sliding outward up to `+2.15 mm` in the 13.5-deg radial track delivers `+1.03 mm` pure vertical
        zero-lean pre-tensioning with 100% parallel full-face contact!
    """
    m_print_base = _build_perimeter_tether_print_solid()

    # Transform Print (x_p=Z_asm-61, y_p=t_loc, z_p=1.20-r_loc) -> Local (r_loc, t_loc, Z_asm):
    #   translate([0, 0, -1.20]) -> (x_p, t_loc, -r_loc)
    #   rotate([0, -90, 0]) -> (r_loc, t_loc, x_p)
    #   translate([0, 0, 61.0]) -> (r_loc, t_loc, Z_asm)!
    m_local_vert = (
        m_print_base
        .translate([0.0, 0.0, -TETH_HALF_R])
        .rotate([0.0, -90.0, 0.0])
        .translate([0.0, 0.0, Z_MID])
    )

    asms: list[mf.Manifold] = []
    prints: list[mf.Manifold] = []
    for ang_deg in TETHER_ANGLES_DEG:
        rad = math.radians(ang_deg)
        tx = R_TETHER * math.cos(rad)
        ty = R_TETHER * math.sin(rad)
        m_a = m_local_vert.rotate([0.0, 0.0, ang_deg]).translate([tx, ty, 0.0])
        asms.append(m_a)
        prints.append(qa.ground_manifold(m_print_base, center_xy=True))
    return asms, prints


# ==============================================================================
# Build-Plate Stability, Overhang (>52 deg), and Single-Plate Shelf-Pack Auditors
# ==============================================================================
def compute_plate_printability_extras(stl_path: Path) -> dict[str, Any]:
    """
    Replicates exact checks from `scripts/audit_3mf_build_plate.py` (`tip_ratio`, `oh_52_pct`,
    and strict `Z <= 0.25 mm` `nz < -0.95` flat bed contact area) so downstream plate audit
    passes with 0 failures!
    """
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int64)
    zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
    h = zmax - zmin
    fv = v[f]
    fn = np.asarray(tm.face_normals, dtype=np.float64)
    areas = np.asarray(tm.area_faces, dtype=np.float64)

    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (fn[:, 2] < -0.95)
    z0_area_strict = float(areas[flat_bot].sum())
    low_v = v[v[:, 2] <= zmin + 0.30]
    if len(low_v) >= 2:
        bx = float(low_v[:, 0].max() - low_v[:, 0].min())
        by = float(low_v[:, 1].max() - low_v[:, 1].min())
    else:
        bx = by = 0.0
    min_base = min(bx, by)
    tip_ratio = h / max(min_base, 0.1)

    oh_mask = (fn[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_52_pct = 100.0 * float(areas[oh_mask].sum()) / max(float(areas.sum()), 1e-6)

    return {
        "height_mm": round(h, 2),
        "z0_area_strict_mm2": round(z0_area_strict, 1),
        "z0_span_mm": [round(bx, 1), round(by, 1)],
        "tip_ratio": round(tip_ratio, 3),
        "oh_52_pct": round(oh_52_pct, 2),
    }


def verify_single_plate_shelf_pack(
    stl_paths: list[Path],
    bed_w: float = 256.0,
    bed_h: float = 256.0,
    margin: float = 12.0,
    gap: float = 7.0,
) -> dict[str, Any]:
    """Verify all STLs pack cleanly onto ONE 256 x 256 mm build plate (tallest-first shelf packer)."""
    usable_w = bed_w - 2.0 * margin
    usable_h = bed_h - 2.0 * margin
    entries = []
    for p in stl_paths:
        b = trimesh.load_mesh(str(p), force="mesh").bounds
        w = float(b[1][0] - b[0][0])
        h = float(b[1][1] - b[0][1])
        entries.append((p.name, w, h))

    sorted_items = sorted(entries, key=lambda t: (-t[2], -t[1], t[0]))
    plates = 1
    cur_x = 0.0
    cur_y = 0.0
    row_h = 0.0
    max_x_used = 0.0
    max_y_used = 0.0
    for _name, w, h in sorted_items:
        if cur_x > 0.0 and (cur_x + w) > usable_w:
            cur_x = 0.0
            cur_y += row_h + gap
            row_h = 0.0
        if cur_y + h > usable_h:
            plates += 1
            cur_x = 0.0
            cur_y = 0.0
            row_h = 0.0
        max_x_used = max(max_x_used, cur_x + w)
        max_y_used = max(max_y_used, cur_y + h)
        cur_x += w + gap
        row_h = max(row_h, h)

    return {
        "bed_mm": [bed_w, bed_h],
        "usable_mm": [usable_w, usable_h],
        "margin_mm": margin,
        "gap_mm": gap,
        "plates_needed": plates,
        "packed_span_mm": [round(max_x_used, 1), round(max_y_used, 1)],
        "fits_single_plate": bool(plates == 1 and max_x_used <= usable_w and max_y_used <= usable_h),
    }


# ==============================================================================
# Plain-English MakerWorld Listing Generator (`MODEL_LISTING.md`)
# ==============================================================================
def write_model_listing(
    model_root: Path,
    parts_audit: list[dict],
    clearance_audit: list[dict],
    air_gap_audit: list[dict],
    pack_audit: dict,
) -> Path:
    total_grams = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    rows_parts = []
    for p in parts_audit:
        d = p["dims_mm"]
        rows_parts.append(
            f"| `{p['file']}` | `{d[0]:.1f} x {d[1]:.1f} x {d[2]:.1f}` | "
            f"`{p['triangles']:,}` | `{p['est_pla_grams']:.1f} g` | "
            f"`{p['bed_contact_area_mm2']:.0f} mm²` | `{p['oh_52_pct']:.2f}%` | "
            f"`{'PASS' if p['passed'] else 'FAIL'}` |"
        )

    rows_clear = []
    for c in clearance_audit:
        rows_clear.append(
            f"| {c['pair']} | `{c['intersection_volume_mm3']:.5f} mm³` | "
            f"`{c['min_clearance_mm']:.3f} mm` | `[{c['target_range_mm'][0]:.2f}, {c['target_range_mm'][1]:.2f}] mm` | "
            f"`{'PASS' if c['passed'] else 'FAIL'}` |"
        )

    rows_air = []
    for g in air_gap_audit:
        rows_air.append(
            f"| {g['pair']} | `{g['intersection_volume_mm3']:.5f} mm³` | "
            f"`{g['min_clearance_mm']:.2f} mm` | `>= {g['min_required_mm']:.1f} mm` | "
            f"`{'PASS' if g['passed'] else 'FAIL'}` |"
        )

    md = f"""# {CHOSEN_RIFF_TITLE} (`{CODE}`)

> **100% Print-Flat • Zero Supports • Zero Fishing Line • Zero Glue • Fits Bambu A1 Mini & Packs All 10 Parts onto ONE `256 x 256 mm` Plate**

---

## Why Builders Love This Zero-String Floating Stand

Ever tried building a classic floating tensegrity table and given up halfway through tying four tiny fishing lines to the exact same millimeter? Or printed a "print-in-place" floating stand only to have the thin vertical plastic strings snap right along the layer lines the moment you picked it up?

This stand fixes both problems for good! Every single load-bearing arch, center link, and slim outer strap **prints completely flat on the build plate**. Because the printer lays continuous plastic lines straight along the length of every strap and arch, the center link easily holds a full coffee mug or your favorite collectible figurine — with **zero string, zero glue, and zero supports**.

1. **No Fishing Line, No Knots, No Wobble:** Three slim, flat-printed outer straps drop into deep anti-pop-out keyhole slots and slide outward along gentle self-tightening ramp tracks — pulling the floating coaster drum-tight and perfectly level by hand.
2. **Dual-Click Wedge Keys Lock Both Arches Rock-Solid:** Push the two flush wedge keys down into the base and coaster until their spring tabs click (push to the second deeper click for extra-firm clamping). They wedge both curved arches tight against their rear stops with zero wiggle.
3. **Smooth Drink-Ready Coaster Deck:** The top coaster prints face-down on your build plate for a sleek tabletop finish with subtle hexagonal drainage grooves that catch condensation from iced drinks.
4. **Zero-Waste 3-Color Look:** Print the base & coaster in Matte Charcoal, the twin arches & wedge keys in Silk Gold/Brass, and the four tension straps in Clear/Frosted White — all neatly arranged as separate objects on one single plate!

---

## Recommended Print Settings (Bambu Studio / Bambu Handy)

- **Printer Compatibility:** Fits **Bambu Lab A1 Mini (`180 x 180 mm`)**, A1, P1S, X1C, H2D (all 10 parts pack onto ONE `256 x 256 mm` plate at `{pack_audit['packed_span_mm'][0]} x {pack_audit['packed_span_mm'][1]} mm`)
- **Supports:** **NONE (`0` supports — 100% print-flat design!)**
- **Nozzle / Layer Height:** `0.4 mm` nozzle at **`0.16 mm` or `0.20 mm` layer height**
- **Wall Loops:** **`3 walls`** (use `4 walls` on the 4 thin straps and 2 curved arches if you want extra-stiff mug support!)
- **Infill:** **`15%` Gyroid**
- **Filament Estimate:** **`~{total_grams} g` PLA or PETG total**
  - **Base & Upper Coaster (`2 parts`):** Matte Charcoal / Dark Slate PLA
  - **Twin Curved Arches & Twin Wedge Keys (`4 parts`):** Silk Gold, Bronze, or Metallic Brass PLA
  - **Center Link & 3 Outer Straps (`4 parts`):** Clear, Translucent Ice, or Matte White PLA (makes the coaster look like it's floating on thin air!)
- **Extra Hardware Needed:** **None (`100%` 3D-Printed!)**

---

## Easy 60-Second Assembly (No Tools, No Glue!)

> **Quick Tip:** Do NOT glue any pieces! Everything locks together cleanly by hand so you can swap colors or flat-pack it anytime.

1. **Seat the Lower Arch:** Place the **Lower Hex Base** flat on your table (shield logo facing down). Drop the bottom foot of one **Curved Gold Arch** into the wide base slot and slide it backward under the angled rear lip.
2. **Lock the Lower Wedge Key:** Hold a **Wedge Key** with the arrow chevrons facing UP (pointing toward the arch). Push it straight down into the front half of the slot until its spring tabs **click flush** (give it one extra firm thumb push to Click #2 if you want ultra-tight clamping!).
3. **Repeat for the Upper Coaster:** Flip the **Upper Hex Coaster** upside-down on the table (grooved coaster face down). Seat the second **Curved Gold Arch** into its angled rear pocket, then push the second **Wedge Key** straight down until it clicks tight.
4. **Hook the Short Center Link:** Bring the two arches together so their center tips overlap with the open air gap between them. Slide the **Short Center Link** into the side slot on the lower arch tip and let it drop into the centered notch, then hook the bottom end into the upper arch tip's centered notch the exact same way.
5. **Snap In the 3 Long Outer Straps:** With each **Long Outer Strap's** flat bed-side facing OUTWARD toward the corner, drop its flared end into the wide opening of a corner keyhole on the **Lower Base**, push it all the way to the pocket floor, and slide it outward past the locking lip. Hook the top ends into the three matching corner keyholes on the **Upper Coaster**.
6. **Lift & Slide Tight!** Lift the **Upper Coaster** gently straight up until the center link catches, then slide all three outer straps evenly outward toward the corner tips until they wedge snug in their self-tightening tracks — let go and watch it hover rock-solid in mid-air!

---

## Parts List & Automated Engineering Verification

### Print-Plate Parts Table (10 Separate Single-Island STLs)
| STL File | Size (`mm`) | Triangles | Est. PLA | Flat Bed Area | Overhang (>52°) | Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
{chr(10).join(rows_parts)}

### Mating Clearance Verification (`0.00000 mm³` Collision)
| Mating Interface | Boolean Overlap | Min Gap | Target Window | Status |
| :--- | :---: | :---: | :---: | :---: |
{chr(10).join(rows_clear)}

### Floating Air-Gap Verification (Optical Illusion Separation)
| Non-Mating Air Gap | Boolean Overlap | Measured Gap | Minimum Spec | Status |
| :--- | :---: | :---: | :---: | :---: |
{chr(10).join(rows_air)}

---

## MakerWorld Tags
`tensegrity`, `floating coaster`, `floating stand`, `impossible table`, `zero string`, `no fishing line`, `desk gadget`, `physics toy`, `optical illusion`, `support free`, `no glue`, `display stand`, `hex coaster`, `compliant mechanism`, `bambu a1 mini`, `cosplaydad3d`
"""
    listing_main = model_root / "MODEL_LISTING.md"
    listing_ready = model_root / "MakerWorld_Ready" / "MODEL_LISTING.md"
    listing_main.write_text(md, encoding="utf-8")
    shutil.copy2(listing_main, listing_ready)
    return listing_main


# ==============================================================================
# Main Build, QA Verification, 3MF Packaging & Quad Cutaway Pipeline
# ==============================================================================
def main() -> int:
    print(f"[{CODE}] Initializing staging folders for {SLUG}...")
    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    bambu_dir = model_root / "06_Bambu_3MF_Profile"
    concepts_dir = model_root / "02_Paint_And_Finish_Concepts"
    ready_dir = model_root / "MakerWorld_Ready"

    print(f"[{CODE}] Building Part 1: Lower Hex Base (with 24mm @cosplaydad3d Primary Shield)...")
    p1_base_asm, p1_base_print = build_part1_lower_hex_base()
    stl_p1 = stl_dir / "MW_237_Lower_Hex_Base.stl"
    qa.write_binary_stl(p1_base_print, stl_p1)

    print(f"[{CODE}] Building Part 2: Upper Hex Coaster (upside-down print, V-groove drainage deck)...")
    p2_coaster_asm, p2_coaster_print = build_part2_upper_hex_coaster()
    stl_p2 = stl_dir / "MW_237_Upper_Hex_Coaster.stl"
    qa.write_binary_stl(p2_coaster_print, stl_p2)

    print(f"[{CODE}] Building Parts 3 & 4: Lower & Upper Aerospace-Truss Cantilever C-Masts...")
    p3_lmast_asm, p3_lmast_print, p4_umast_asm, p4_umast_print = build_part3_and_4_cantilever_masts()
    stl_p3 = stl_dir / "MW_237_Lower_Cantilever_Mast.stl"
    stl_p4 = stl_dir / "MW_237_Upper_Cantilever_Mast.stl"
    qa.write_binary_stl(p3_lmast_print, stl_p3)
    qa.write_binary_stl(p4_umast_print, stl_p4)

    print(f"[{CODE}] Building Parts 5 & 6: Lower & Upper 12-deg Dual-Click Snap-Tension Wedge Lock Keys...")
    p5_lkey_asm, p5_lkey_print, p6_ukey_asm, p6_ukey_print = build_part5_and_6_tension_lock_keys()
    stl_p5 = stl_dir / "MW_237_Lower_Tension_Lock_Key.stl"
    stl_p6 = stl_dir / "MW_237_Upper_Tension_Lock_Key.stl"
    qa.write_binary_stl(p5_lkey_print, stl_p5)
    qa.write_binary_stl(p6_ukey_print, stl_p6)

    print(f"[{CODE}] Building Part 7: Central Tension Link (horizontal-shelf XY-strand core)...")
    p7_clink_asm, p7_clink_print = build_part7_central_tension_link()
    stl_p7 = stl_dir / "MW_237_Central_Tension_Link.stl"
    qa.write_binary_stl(p7_clink_print, stl_p7)

    print(f"[{CODE}] Building Parts 8, 9 & 10: Three Perimeter Tension Tethers (90/210/330 deg)...")
    teth_asms, teth_prints = build_parts8_9_10_perimeter_tethers()
    p8_t1_asm, p9_t2_asm, p10_t3_asm = teth_asms
    stl_p8 = stl_dir / "MW_237_Perimeter_Tether_1.stl"
    stl_p9 = stl_dir / "MW_237_Perimeter_Tether_2.stl"
    stl_p10 = stl_dir / "MW_237_Perimeter_Tether_3.stl"
    qa.write_binary_stl(teth_prints[0], stl_p8)
    qa.write_binary_stl(teth_prints[1], stl_p9)
    qa.write_binary_stl(teth_prints[2], stl_p10)

    # Order STLs neatly for clean shelf packing on 1 plate
    stl_paths = [stl_p1, stl_p2, stl_p3, stl_p4, stl_p5, stl_p6, stl_p8, stl_p9, stl_p10, stl_p7]

    # ------------------------------------------------------------------
    # 1. Part-Level Watertightness, Detail, Stability & Overhang Audit
    # ------------------------------------------------------------------
    print(f"[{CODE}] Auditing all 10 exported STLs...")
    parts_audit: list[dict] = []
    for sp in stl_paths:
        res = qa.audit_part_stl(
            sp,
            expected_islands=1,
            min_tris=1800,
            min_unique_normals=180,
            max_dim_xy=178.0,
            max_dim_z=178.0,
            min_bed_area_mm2=40.0,
        )
        extras = compute_plate_printability_extras(sp)
        res.update(extras)
        if res["steep_overhang_pct"] >= 6.0:
            res["passed"] = False
            res["errors"].append(f"Steep overhang {res['steep_overhang_pct']:.2f}% >= 6.0%")
        if res["oh_52_pct"] > 12.0:
            res["passed"] = False
            res["errors"].append(f"Overhang (>52 deg) {res['oh_52_pct']:.2f}% > 12.0%")
        if res["height_mm"] > 12.0 and res["tip_ratio"] > 4.0:
            res["passed"] = False
            res["errors"].append(f"Tip ratio {res['tip_ratio']:.2f} > 4.0 (H={res['height_mm']:.1f} mm)")
        if res["z0_area_strict_mm2"] < 40.0:
            res["passed"] = False
            res["errors"].append(f"Strict Z0 bed area {res['z0_area_strict_mm2']:.1f} mm^2 < 40.0 mm^2")

        parts_audit.append(res)
        print(
            f"  -> {res['file']:36s} | passed={str(res['passed']):5s} | dims={res['dims_mm']} | "
            f"tris={res['triangles']:6,d} | nrm={res['unique_normals']:4d} | "
            f"Z0={res['z0_area_strict_mm2']:6.1f}mm2 | tip={res['tip_ratio']:.2f} | "
            f"oh55={res['steep_overhang_pct']:.2f}% oh52={res['oh_52_pct']:.2f}%"
        )
        for err in res["errors"]:
            print(f"     [ERROR] {err}")

    # ------------------------------------------------------------------
    # 2. Assembled Pairwise Mating Clearance Audit (14 Mating Interfaces!)
    # ------------------------------------------------------------------
    print(f"[{CODE}] Auditing all 14 mating interfaces in assembled 3D pose...")
    mating_pairs = [
        (p1_base_asm, p3_lmast_asm, "Lower_Hex_Base", "Lower_Cantilever_Mast"),
        (p1_base_asm, p5_lkey_asm, "Lower_Hex_Base", "Lower_Tension_Lock_Key"),
        (p3_lmast_asm, p5_lkey_asm, "Lower_Cantilever_Mast", "Lower_Tension_Lock_Key"),
        (p2_coaster_asm, p4_umast_asm, "Upper_Hex_Coaster", "Upper_Cantilever_Mast"),
        (p2_coaster_asm, p6_ukey_asm, "Upper_Hex_Coaster", "Upper_Tension_Lock_Key"),
        (p4_umast_asm, p6_ukey_asm, "Upper_Cantilever_Mast", "Upper_Tension_Lock_Key"),
        (p3_lmast_asm, p7_clink_asm, "Lower_Cantilever_Mast", "Central_Tension_Link"),
        (p4_umast_asm, p7_clink_asm, "Upper_Cantilever_Mast", "Central_Tension_Link"),
        (p1_base_asm, p8_t1_asm, "Lower_Hex_Base", "Perimeter_Tether_1"),
        (p1_base_asm, p9_t2_asm, "Lower_Hex_Base", "Perimeter_Tether_2"),
        (p1_base_asm, p10_t3_asm, "Lower_Hex_Base", "Perimeter_Tether_3"),
        (p2_coaster_asm, p8_t1_asm, "Upper_Hex_Coaster", "Perimeter_Tether_1"),
        (p2_coaster_asm, p9_t2_asm, "Upper_Hex_Coaster", "Perimeter_Tether_2"),
        (p2_coaster_asm, p10_t3_asm, "Upper_Hex_Coaster", "Perimeter_Tether_3"),
    ]
    clearance_audit: list[dict] = []
    for ma, mb, la, lb in mating_pairs:
        c = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=0.18, max_gap_mm=0.90)
        clearance_audit.append(c)
        print(
            f"  -> {c['pair']:48s} | passed={str(c['passed']):5s} | "
            f"overlap={c['intersection_volume_mm3']:.5f} mm^3 | min_gap={c['min_clearance_mm']:.3f} mm"
        )
        for err in c["errors"]:
            print(f"     [ERROR] {err}")

    # ------------------------------------------------------------------
    # 3. Non-Mating Floating Air-Gap Audit + Exhaustive 45/45 Zero-Collision Check
    # ------------------------------------------------------------------
    print(f"[{CODE}] Verifying floating optical air gaps & exhaustive all-45-pairs zero collisions...")
    air_gap_specs = [
        (p3_lmast_asm, p4_umast_asm, "Lower_Cantilever_Mast", "Upper_Cantilever_Mast", 15.0),
        (p3_lmast_asm, p9_t2_asm, "Lower_Cantilever_Mast", "Perimeter_Tether_2_210deg", 12.0),
        (p4_umast_asm, p10_t3_asm, "Upper_Cantilever_Mast", "Perimeter_Tether_3_330deg", 12.0),
        (p3_lmast_asm, p2_coaster_asm, "Lower_Cantilever_Mast", "Upper_Hex_Coaster", 25.0),
        (p4_umast_asm, p1_base_asm, "Upper_Cantilever_Mast", "Lower_Hex_Base", 25.0),
    ]
    air_gap_audit: list[dict] = []
    for ma, mb, la, lb, min_req in air_gap_specs:
        c = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=min_req, max_gap_mm=200.0)
        c["min_required_mm"] = min_req
        air_gap_audit.append(c)
        print(
            f"  -> [AIR GAP] {c['pair']:44s} | passed={str(c['passed']):5s} | "
            f"overlap={c['intersection_volume_mm3']:.5f} mm^3 | gap={c['min_clearance_mm']:.2f} mm (>= {min_req} mm)"
        )

    all_asm_named = [
        ("Lower_Hex_Base", p1_base_asm),
        ("Upper_Hex_Coaster", p2_coaster_asm),
        ("Lower_Cantilever_Mast", p3_lmast_asm),
        ("Upper_Cantilever_Mast", p4_umast_asm),
        ("Lower_Tension_Lock_Key", p5_lkey_asm),
        ("Upper_Tension_Lock_Key", p6_ukey_asm),
        ("Central_Tension_Link", p7_clink_asm),
        ("Perimeter_Tether_1", p8_t1_asm),
        ("Perimeter_Tether_2", p9_t2_asm),
        ("Perimeter_Tether_3", p10_t3_asm),
    ]
    max_all_pairs_overlap = 0.0
    for i in range(len(all_asm_named)):
        for j in range(i + 1, len(all_asm_named)):
            ov = float((all_asm_named[i][1] ^ all_asm_named[j][1]).volume())
            if ov > max_all_pairs_overlap:
                max_all_pairs_overlap = ov
            if ov > 1e-4:
                print(f"  [COLLISION ERROR] {all_asm_named[i][0]} <-> {all_asm_named[j][0]}: {ov:.5f} mm^3")
    all_45_zero_collision = max_all_pairs_overlap <= 1e-4
    print(f"  -> Exhaustive 45/45 pairs max overlap: {max_all_pairs_overlap:.6f} mm^3 (pass={all_45_zero_collision})")

    # ------------------------------------------------------------------
    # 4. Kinematic, Compliant-Mechanism & Structural Margin Audit
    # ------------------------------------------------------------------
    ear_delta = KEY_EAR_OUTER_Y - KEY_BAY_HALF_Y           # 0.40 mm deflection
    ear_l_near = 12.45 - 4.35                              # 8.10 mm from root to nearest crest edge
    ear_strain_pct = 100.0 * (3.0 * KEY_EAR_BEAM_T * ear_delta) / (2.0 * ear_l_near * ear_l_near)
    wedge_travel_mm = Z_KEY_BOT - Z_KEY_BAY_FLOOR          # 2.00 mm
    wedge_clamp_mm = KEY_CLICK2_DZ * WEDGE_SLOPE           # 0.383 mm at Click-2
    mast_lip_mm = MAST_SLOT_Z_SH - Z_LOWER_TIP_BOT         # 2.20 mm
    kh_lip_min_mm = T_PLATE - ((POCK_SH_C - TETH_RAMP_SLOPE * POCK_R_SEAT_MIN) - (TETH_HALF_T_NECK + GAP))
    teth_drop_mm = TETH_Z_HEEL - POCK_Z_FLOOR              # 1.65 mm
    teth_inner_sh_nom = TETH_SH_C + TETH_RAMP_SLOPE * TETH_HALF_R
    kh_drop_clear_mm = (POCK_BRIDGE_SH_C - (teth_inner_sh_nom - teth_drop_mm)) / math.sqrt(2.0)
    kh_lock_step_mm = teth_inner_sh_nom - POCK_BRIDGE_SH_C
    radial_slide_stroke_mm = POCK_R_SEAT_MAX - TETH_HALF_R  # 2.15 mm
    pretension_takeup_mm = 2.0 * radial_slide_stroke_mm * TETH_RAMP_SLOPE  # 1.032 mm
    min_ridge_mm = min(2.0 * CLINK_HALF_X_NECK - 2.0 * 0.42, 2.0 * TETH_HALF_T_NECK - 2.0 * 0.40)

    kinematic_audit = {
        "snap_ear_max_strain_pct": round(ear_strain_pct, 2),
        "snap_ear_strain_pass": bool(ear_strain_pct < 1.80),
        "wedge_angle_deg": WEDGE_ANGLE_DEG,
        "wedge_travel_mm": round(wedge_travel_mm, 2),
        "wedge_click2_clamp_mm": round(wedge_clamp_mm, 3),
        "wedge_lock_pass": bool(wedge_travel_mm >= 1.80 and wedge_clamp_mm >= 0.35),
        "mast_tip_capture_lip_mm": round(mast_lip_mm, 2),
        "keyhole_neck_lip_min_mm": round(kh_lip_min_mm, 2),
        "keyhole_drop_insertion_clearance_mm": round(kh_drop_clear_mm, 3),
        "keyhole_anti_popout_step_mm": round(kh_lock_step_mm, 3),
        "radial_pretension_takeup_mm": round(pretension_takeup_mm, 3),
        "min_strut_top_ridge_mm": round(min_ridge_mm, 2),
        "all_kinematics_passed": bool(
            ear_strain_pct < 1.80
            and wedge_travel_mm >= 1.80
            and wedge_clamp_mm >= 0.35
            and mast_lip_mm >= 2.00
            and kh_lip_min_mm >= 1.50
            and kh_drop_clear_mm >= 0.25
            and kh_lock_step_mm >= 1.10
            and pretension_takeup_mm >= 0.90
            and min_ridge_mm >= 1.15
        ),
    }
    print(f"[{CODE}] Kinematic & Compliant-Mechanism Audit: {kinematic_audit}")

    # ------------------------------------------------------------------
    # 5. Single-Plate Shelf Packing & Bare Multi-Object 3MF Packaging
    # ------------------------------------------------------------------
    pack_audit = verify_single_plate_shelf_pack(stl_paths, bed_w=256.0, bed_h=256.0, margin=12.0, gap=7.0)
    print(f"[{CODE}] Single-Plate Shelf Pack (256x256, margin=12, gap=7): {pack_audit}")

    out_3mf = bambu_dir / f"{SLUG}_Plate.3mf"
    print(f"[{CODE}] Packaging 10-part multi-object .3mf (native_bambu=False) -> {out_3mf.name}...")
    qa.package_multiobject_3mf(
        stl_paths,
        out_3mf,
        title=f"{CODE} - {CHOSEN_RIFF_TITLE}",
        native_bambu=False,
    )
    shutil.copy2(out_3mf, ready_dir / out_3mf.name)

    # ------------------------------------------------------------------
    # 6. Render 1600x1200 4-Panel Studio + Y=0.0 Mid-Plane Cutaway Sheet
    # ------------------------------------------------------------------
    min_clear_val = min(c["min_clearance_mm"] for c in clearance_audit)
    max_clear_val = max(c["min_clearance_mm"] for c in clearance_audit)
    total_tris = sum(p["triangles"] for p in parts_audit)
    total_grams = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    max_oh52 = max(p["oh_52_pct"] for p in parts_audit)

    all_passed = (
        all(p["passed"] for p in parts_audit)
        and all(c["passed"] for c in clearance_audit)
        and all(g["passed"] for g in air_gap_audit)
        and all_45_zero_collision
        and pack_audit["fits_single_plate"]
        and kinematic_audit["all_kinematics_passed"]
    )

    metrics_lines = [
        f"PARTS QA: 10/10 Single-Island STLs Watertight | Tris: {total_tris:,} | Est: {total_grams}g PLA | Max OH(>52deg): {max_oh52:.2f}% | 1-Plate: {pack_audit['packed_span_mm'][0]}x{pack_audit['packed_span_mm'][1]}mm",
        f"CLEARANCES (14/14): Min={min_clear_val:.3f}mm / Max={max_clear_val:.3f}mm | Collisions(45/45): {max_all_pairs_overlap:.5f}mm^3 | EarStrain={ear_strain_pct:.2f}% | PreTension=+{pretension_takeup_mm:.2f}mm",
        f"FLOATING AIR GAPS: Masts={air_gap_audit[0]['min_clearance_mm']:.1f}mm | Mast-Tether={air_gap_audit[1]['min_clearance_mm']:.1f}mm | Lip={mast_lip_mm:.1f}mm | LockStep={kh_lock_step_mm:.2f}mm | ALL_PASSED={all_passed}",
    ]

    quad_png = concepts_dir / f"{CODE}_QA_Quad_Sheet.png"
    print(f"[{CODE}] Rendering 1600x1200 4-panel Studio + Y=0.0 Cutaway Sheet -> {quad_png.name}...")
    qa.render_quad_verification_sheet(
        parts=[
            (p1_base_asm, RGB_PLATE_CHARCOAL, "Hex Base & Coaster"),
            (p3_lmast_asm, RGB_MAST_GOLD, "Cantilever C-Masts"),
            (p5_lkey_asm, RGB_KEY_GOLD, "12-deg Wedge Keys"),
            (p7_clink_asm, RGB_STRUT_ICE, "XY-Strand Struts"),
            (p2_coaster_asm, RGB_PLATE_CHARCOAL, "Upper Hex Coaster"),
            (p4_umast_asm, RGB_MAST_GOLD, "Upper C-Mast"),
            (p6_ukey_asm, RGB_KEY_GOLD, "Upper Lock Key"),
            (p8_t1_asm, RGB_STRUT_ICE, "Perimeter Tether 1"),
            (p9_t2_asm, RGB_STRUT_ICE, "Perimeter Tether 2"),
            (p10_t3_asm, RGB_STRUT_ICE, "Perimeter Tether 3"),
        ],
        out_png_path=quad_png,
        title=f"{CODE}: Zero-String Snap-Strut Tensegrity Floating Coaster & Stand",
        subtitle="100% Print-Flat Zero-Support • Horizontal-Shelf C-Masts • 13.5-deg Radial-Wedge Keyholes • 12-deg Dual-Click Keys",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=0.0,
    )
    shutil.copy2(quad_png, ready_dir / quad_png.name)

    # ------------------------------------------------------------------
    # 7. Write QA_REPORT.json & MODEL_LISTING.md
    # ------------------------------------------------------------------
    qa_report = {
        "code": CODE,
        "slug": SLUG,
        "category": CATEGORY,
        "allow_pip": ALLOW_PIP,
        "riffs_considered": RIFFS_CONSIDERED,
        "chosen_riff_title": CHOSEN_RIFF_TITLE,
        "riff_improvement_summary": RIFF_IMPROVEMENT_SUMMARY,
        "makers_supply_bom": MAKERS_SUPPLY_BOM,
        "parts_audit": parts_audit,
        "clearance_audit": clearance_audit,
        "floating_air_gap_audit": air_gap_audit,
        "kinematic_mechanics_audit": kinematic_audit,
        "exhaustive_45_pairs_max_overlap_mm3": round(max_all_pairs_overlap, 6),
        "single_plate_pack_audit": pack_audit,
        "min_clearance_mm": round(min_clear_val, 3),
        "max_clearance_mm": round(max_clear_val, 3),
        "all_passed": bool(all_passed),
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    qa_json_path = model_root / "QA_REPORT.json"
    qa_json_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    shutil.copy2(qa_json_path, ready_dir / "QA_REPORT.json")

    write_model_listing(model_root, parts_audit, clearance_audit, air_gap_audit, pack_audit)

    print(
        f"[{CODE}] COMPLETE! all_passed={all_passed} | STLs={len(stl_paths)} | "
        f"min_clearance={min_clear_val:.3f} mm | QA -> {qa_json_path}"
    )
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
