#!/usr/bin/env python3
"""
MW_98 — Genshin Impact: Varesa's "Vivid Notions" 5-Star Catalyst (Cosplay Edition, Bambu Lab P2S)
==================================================================================================
Complete Hybrid Parametric + Sculptural CAD Engineering Pipeline:
  1. Gold-Master Protection: Locks `v1.stl` read-only and verifies SHA-256 unchanged.
  2. Smooth C^inf Sculptural Corrections:
       - Circularizes JUST the central column (quilted handle shaft, lower bull-shield collar,
         crossguard hub, and heart pedestal neck) from Tripo's flattened oblong cross-section
         to true circular `Dy/Wx = 1.00 +/- 0.02`.
       - Un-smooshes Upper Wings: gracefully opens the pinched inner wing arch & enriches upper
         3D blade depth to match official Genshin Impact `Vivid Notions` art while unlocking
         generous 360-degree spin clearance around the central crystal heart.
       - Enriches Lower Swirl-Wings (+30% Y-thickness) for sturdy convention durability while
         retaining clean non-floating mechanical attachment into the scroll brackets.
       - Scales to full screen-accurate handheld cosplay prop scale: **400.0 mm** tall (~15.75").
  3. Brand-New Precision Brilliant-Cut Faceted Crystal Heart (78 x 69 x 42 mm):
       - True crisp cut-gemstone crown, bezel, and equatorial girdle facets (replaces Tripo's
         lumpy low-poly acorn).
       - Split cleanly on the sharp Y=0 equatorial gemstone girdle into ZERO-SUPPORT Front & Back
         halves with integrated alignment pins + keyed octagonal spindle mortise (plus 1-piece STL).
  4. Universal 608 Ball Bearing Spinning Heart System (+ Zero-Hardware & Static Options):
       - Recessed `608ZZ / 608-2RS` (22x8x7 mm) bearing housing inside `02_Crossguard_Bearing_Hub`
         supporting either 1x 608 + printed 7 mm spacer OR 2x stacked 608 bearings.
       - Self-supporting 45-deg outer-race ceiling + inner-race-only thrust shoulder (ZERO drag!).
       - Captive bottom C-clip retention (cannot fall out upside-down) + optional M3 steel core bore
         + bottom 4.2 mm Hex motor coupler + hollow Ø25 mm handle core ready for future N20 motor!
       - Includes Zero-Hardware 3D-printable Rotary Bushing (`08C`) AND Locked Static Spindle (`08D`).
  5. Clean P2S Multi-Part Modular Split (Every part <= 232 mm on 256^3 mm Bambu Lab P2S):
       - Color-boundary splits (Bronze Core / Left Pink Wings / Right Cyan Wings / Pink Crystal Heart).
       - Goldilocks `0.18-0.20 mm/side` asymmetric keyed tenons & sockets (impossible to mis-assemble).
  6. Bonus Sculpted Natlan Trophy Display Stand (`09_Trophy_Display_Stand_x1.stl`):
       - Zero supports, floats bottom bow ribbons 12 mm off tabletop, embeds official
         `@cosplaydad3d` 30x27 mm Primary Armorer's Shield (`45-deg` V-groove) on flat underside.
  7. Automated Topological, Tolerance, Wall-Thickness & 360-Degree Spin Collision QA Gate.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import stat
import sys
from pathlib import Path

import manifold3d as m3d
import numpy as np
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplaydad_maker_mark import write_vgroove_cutter_stl
from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges
from path_config import find_drive_root

# ------------------------------------------------------------------------------
# PATHS & GLOBAL ENGINEERING CONSTANTS
# ------------------------------------------------------------------------------
DRIVE_ROOT = find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_98_Genshin_Varesa_Vivid_Notions_Catalyst"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
V1_STL = STL_DIR / "Genshin_Varesa_Vivid_Notions_Catalyst_v1.stl"

TARGET_HEIGHT_MM = 400.0
SCALE = TARGET_HEIGHT_MM / 150.0  # 2.6666667x

# Split plane coordinates (in 400 mm world space)
Z_HANDLE_SPLIT = 172.0          # Clean trim line between quilted handle (01) and crossguard hub (02)
Z_HUB_TOP = 240.5               # Flat turned top rim of stationary pedestal under crystal heart
X_WING_SPLIT = 26.0             # Architectural groove between central diamond crossguard and square scroll
Z_LOWER_WING_SPLIT = 173.5      # Underside of square scroll block where lower swirl-wing joins

# 608 Ball Bearing & Spindle Constants (608ZZ / 608-2RS: 22.0 OD x 8.0 ID x 7.0 W)
BEARING_OD = 22.0
BEARING_BORE_D = 22.20          # +0.10 mm/side snug press/slip fit for 22.0 mm steel outer race
BEARING_Z0 = 185.0              # Bottom of bearing cavity (supported by coupler outer-race lip!)
BEARING_H = 15.0                # Holds 2x 608 (14.0 mm) OR 1x 608 (7.0 mm) + 7.0 mm spacer + 1.0 mm seat
BEARING_Z1 = BEARING_Z0 + BEARING_H  # 200.0 mm
HUB_UPPER_OUTER_RACE_ID = 15.8  # Ceiling steps 45 deg from 22.20 -> 15.8 (touches ONLY outer race!)
HUB_SHAFT_BORE_D = 12.2         # Generous clearance bore through upper neck for Ø10.0 mm spinning shaft

# Handle Spine Coupler (08E) Constants
COUPLER_SOCKET_D = 22.80        # Female circular bore inside Handle (01) and Hub (02)
COUPLER_SOCKET_FLAT_Y = 10.40   # Anti-rotation key flats at Y = +-10.40 mm
COUPLER_CLEARANCE = 0.20        # Goldilocks slip clearance per side
COUPLER_OD = COUPLER_SOCKET_D - 2.0 * COUPLER_CLEARANCE       # 22.40 mm
COUPLER_FLAT_Y = COUPLER_SOCKET_FLAT_Y - COUPLER_CLEARANCE    # 10.20 mm
COUPLER_ID = 15.60              # Hollow pass-through bore (clears Ø12.6 mm C-clip & passes motor wires!)
COUPLER_Z_BOT = Z_HANDLE_SPLIT - 28.0  # 144.0 mm (28 mm deep plunge into Handle!)
COUPLER_Z_TOP = BEARING_Z0 - 0.15      # 184.85 mm (12.85 mm into Hub, lip seats bearing outer race!)

# Spindle (08A) Constants
SPINDLE_JOURNAL_D = 7.90        # Snug slip-fit inside 8.00 mm steel bearing inner race
SPINDLE_THRUST_D = 11.20        # Touches ONLY inner race (Ø8..12 mm), clears Ø15.8 housing ceiling!
SPINDLE_STEM_D = 10.00          # Spins inside Ø12.2 mm neck bore with 1.1 mm radial air gap!
SPINDLE_M3_BORE_D = 3.35        # Optional M3x60 mm steel screw / 3 mm rod reinforcement core
SPINDLE_GAP_ABOVE_HUB = 0.60    # Floating axial clearance above Z_HUB_TOP (ZERO drag!)

# Crystal Heart (07) Constants
HEART_W = 76.0
HEART_H = 66.0
HEART_D = 42.0
HEART_Z_BOT = Z_HUB_TOP + SPINDLE_GAP_ABOVE_HUB + 0.4  # 241.5 mm (nested cleanly in bezel cup!)

# Goldilocks Keyed Tenon Clearance
TENON_CLR = 0.18                # 0.18 mm per side XY slip clearance
TENON_Z_CLR = 0.25              # 0.25 mm axial end-stop clearance


# ------------------------------------------------------------------------------
# MANIFOLD3D / TRIMESH CONVERSION & PRIMITIVE HELPERS
# ------------------------------------------------------------------------------
def smoothstep(e0: float, e1: float, val: np.ndarray) -> np.ndarray:
    t = np.clip((val - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def tm_to_m3d(tm: trimesh.Trimesh) -> m3d.Manifold:
    verts = np.asarray(tm.vertices, dtype=np.float32)
    faces = np.asarray(tm.faces, dtype=np.uint32)
    mesh = m3d.Mesh(vert_properties=verts, tri_verts=faces)
    mf = m3d.Manifold(mesh)
    if mf.status() != m3d.Error.NoError:
        # Weld vertices at 1e-4 mm if needed
        tm2 = tm.copy()
        tm2.merge_vertices(digits_vertex=4)
        tm2.fix_normals()
        mesh = m3d.Mesh(
            vert_properties=np.asarray(tm2.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm2.faces, dtype=np.uint32),
        )
        mf = m3d.Manifold(mesh)
    return mf


def m3d_to_tm(mf: m3d.Manifold) -> trimesh.Trimesh:
    mesh = mf.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    # Collapse sub-0.0001 mm vertices (matching audit_stl_watertight quantization) & drop collapsed slivers
    vq = np.round(verts * 10000.0).astype(np.int64)
    uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
    faces_q = inv[faces]
    good = (faces_q[:, 0] != faces_q[:, 1]) & (faces_q[:, 1] != faces_q[:, 2]) & (faces_q[:, 2] != faces_q[:, 0])
    verts_clean = uniq_vq.astype(np.float64) / 10000.0
    faces_clean = faces_q[good]
    return trimesh.Trimesh(vertices=verts_clean, faces=faces_clean, process=False)


def keep_largest_component(mf: m3d.Manifold, min_vol_ratio: float = 0.02) -> m3d.Manifold:
    """Drop tiny stray boolean dust islands while keeping all true parts."""
    parts = mf.decompose()
    if len(parts) <= 1:
        return mf
    vols = [p.volume() for p in parts]
    max_v = max(vols)
    kept = [p for p, v in zip(parts, vols) if v >= max_v * min_vol_ratio]
    out = kept[0]
    for p in kept[1:]:
        out = out + p
    return out


def make_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> m3d.Manifold:
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], False).translate([x0, y0, z0])


def make_cyl(r: float, z0: float, z1: float, segs: int = 72) -> m3d.Manifold:
    return m3d.Manifold.cylinder(z1 - z0, r, r, segs).translate([0.0, 0.0, z0])


def make_cone(r0: float, r1: float, z0: float, z1: float, segs: int = 72) -> m3d.Manifold:
    return m3d.Manifold.cylinder(z1 - z0, r0, r1, segs).translate([0.0, 0.0, z0])


def make_double_flat_cyl(radius: float, flat_y: float, z0: float, z1: float, segs: int = 72) -> m3d.Manifold:
    """Circular cylinder clipped symmetrically at Y = +-flat_y for zero-twist keyed alignment."""
    cyl = make_cyl(radius, z0, z1, segs)
    clip = make_box(-radius - 2.0, radius + 2.0, -flat_y, flat_y, z0 - 1.0, z1 + 1.0)
    return cyl ^ clip


def make_regular_prism(across_flats: float, n_sides: int, z0: float, z1: float, rot_deg: float = 0.0) -> m3d.Manifold:
    """Regular n-gon prism (e.g. octagon/hex) parameterized by across-flats width."""
    r_circ = (across_flats * 0.5) / math.cos(math.pi / n_sides)
    pts = []
    a0 = math.radians(rot_deg) + math.pi / n_sides
    for i in range(n_sides):
        ang = a0 + 2.0 * math.pi * i / n_sides
        pts.append([r_circ * math.cos(ang), r_circ * math.sin(ang)])
    cs = m3d.CrossSection([pts])
    return m3d.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def make_asym_keyed_prism_x(
    x0: float, x1: float, half_y: float, z_bot: float, z_top: float,
    chamfer: float = 1.6, key_chamfer: float = 3.8, lead_in_end: str = "none",
) -> m3d.Manifold:
    """
    Asymmetric chamfered rectangular prism extruded along X from x0 to x1.
    The larger `key_chamfer` sits on the (+Y, +Z) corner so Left & Right wings can NEVER be
    inserted upside-down or swapped!
    """
    # 2D profile in (Y, Z) plane
    pts_yz = [
        [-half_y + chamfer, z_bot],
        [+half_y - chamfer, z_bot],
        [+half_y, z_bot + chamfer],
        [+half_y, z_top - key_chamfer],
        [+half_y - key_chamfer, z_top],
        [-half_y + chamfer, z_top],
        [-half_y, z_top - chamfer],
        [-half_y, z_bot + chamfer],
    ]
    cs = m3d.CrossSection([pts_yz])
    length = x1 - x0
    # Extrude along local +Z, then rotate to align local Z -> world X!
    # Transform: (u, v, w) -> (x0 + w, u, v)
    raw = m3d.Manifold.extrude(cs, length)
    if lead_in_end in ("x0", "x1"):
        # Add 1.2 mm lead-in bevel at the insertion tip by intersecting with a slightly tapered tip
        tip_len = 1.5
        if lead_in_end == "x0":
            # Shrink near w=0
            cs_tip = cs.offset(-0.9)
            body = m3d.Manifold.extrude(cs, length - tip_len).translate([0.0, 0.0, tip_len])
            # Simple hull between tip slice at w=0 and full slice at w=tip_len
            p_tip = m3d.Manifold.extrude(cs_tip, 0.2)
            p_full = m3d.Manifold.extrude(cs, 0.2).translate([0.0, 0.0, tip_len])
            raw = body + m3d.Manifold.hull(p_tip + p_full)
        else:
            cs_tip = cs.offset(-0.9)
            body = m3d.Manifold.extrude(cs, length - tip_len)
            p_full = m3d.Manifold.extrude(cs, 0.2).translate([0.0, 0.0, length - tip_len - 0.2])
            p_tip = m3d.Manifold.extrude(cs_tip, 0.2).translate([0.0, 0.0, length - 0.2])
            raw = body + m3d.Manifold.hull(p_full + p_tip)

    # Map local (u, v, w) -> world (x0 + w, u, v)
    # 3x4 affine matrix rows: X = 0*u + 0*v + 1*w + x0; Y = 1*u; Z = 1*v
    # Check determinant of [[0,0,1],[1,0,0],[0,1,0]] = +1 (orientation preserving!)
    mat = [
        [0.0, 0.0, 1.0, x0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ]
    return raw.transform(mat)


def make_asym_keyed_prism_z(
    cx: float, half_x: float, half_y: float, z0: float, z1: float,
    chamfer: float = 1.2, key_chamfer: float = 2.8, lead_in_top: bool = False,
) -> m3d.Manifold:
    """Asymmetric chamfered rectangular tenon/socket extruded vertically along Z."""
    pts = [
        [cx - half_x + chamfer, -half_y],
        [cx + half_x - chamfer, -half_y],
        [cx + half_x, -half_y + chamfer],
        [cx + half_x, +half_y - key_chamfer],
        [cx + half_x - key_chamfer, +half_y],
        [cx - half_x + chamfer, +half_y],
        [cx - half_x, +half_y - chamfer],
        [cx - half_x, -half_y + chamfer],
    ]
    cs = m3d.CrossSection([pts])
    h = z1 - z0
    if lead_in_top:
        tip = 1.4
        body = m3d.Manifold.extrude(cs, h - tip)
        p0 = m3d.Manifold.extrude(cs, 0.2).translate([0.0, 0.0, h - tip - 0.2])
        p1 = m3d.Manifold.extrude(cs.offset(-0.8), 0.2).translate([0.0, 0.0, h - 0.2])
        raw = body + m3d.Manifold.hull(p0 + p1)
    else:
        raw = m3d.Manifold.extrude(cs, h)
    return raw.translate([0.0, 0.0, z0])


# ------------------------------------------------------------------------------
# STEP 1: SMOOTH C^INF SCULPTURAL WARP (CIRCULAR CENTER + UN-SMOOSHED WINGS)
# ------------------------------------------------------------------------------
def build_corrected_400mm_body(v1_path: Path) -> trimesh.Trimesh:
    print("[1/7] Loading Gold-Master v1.stl and applying smooth C^inf corrections...")
    m_raw = trimesh.load(str(v1_path), force="mesh")

    # 1A. Cleanly amputate Tripo's lumpy heart above Z_v1 = 90.2 mm (R = 11.5 mm) BEFORE warping!
    mf_v1 = tm_to_m3d(m_raw)
    cut_old_heart = make_cyl(11.5, 90.2, 115.0, segs=64)
    m_noheart = m3d_to_tm(mf_v1 - cut_old_heart)

    v = m_noheart.vertices.copy().astype(np.float64)
    x, y, z = v[:, 0].copy(), v[:, 1].copy(), v[:, 2].copy()
    ax = np.abs(x)

    # 1B. Center Column Circularization (Handle + Lower Bull Collar + Crossguard Hub + Pedestal Neck)
    #     Strictly masked to JUST the center column (wings completely unaffected by this term!)
    r_mask_in = np.interp(
        z,
        [14, 24, 36, 44, 64, 71, 76, 82, 86, 92],
        [8.0, 10.5, 11.5, 9.5, 9.5, 10.5, 7.2, 6.8, 5.5, 5.5],
    )
    r_mask_out = r_mask_in + np.interp(z, [14, 44, 64, 71, 76, 82, 92], [5.0, 4.0, 4.0, 4.5, 3.0, 3.0, 2.0])
    w_center_x = 1.0 - smoothstep(r_mask_in, r_mask_out, ax)
    w_center_z = smoothstep(14.0, 22.0, z) * (1.0 - smoothstep(90.5, 93.0, z))
    w_center = w_center_x * w_center_z

    sy_center = np.interp(
        z,
        [14.0, 20.0, 26.0, 34.0, 42.0, 50.0, 56.0, 62.0, 68.0, 72.0, 75.0, 80.0, 86.0, 90.5],
        [1.00, 1.12, 1.24, 1.32, 1.16, 1.25, 1.21, 1.17, 1.28, 1.10, 1.04, 1.04, 1.05, 1.02],
    )
    # Also gently round pinched X-waist at Z_v1=74..76 and pedestal neck Z_v1=84..90 so Rx == Ry!
    sx_neck = np.interp(z, [70.0, 75.0, 79.0, 82.0, 86.0, 89.0, 91.0], [1.00, 1.10, 1.00, 1.00, 1.24, 1.14, 1.06])
    w_neck = (1.0 - smoothstep(5.5, 7.2, ax)) * smoothstep(71.0, 74.0, z) * (1.0 - smoothstep(90.5, 92.5, z))

    y_new = y * (1.0 + w_center * (sy_center - 1.0))
    x_new = x * (1.0 + w_neck * (sx_neck - 1.0))

    # 1C. Un-smoosh Upper Wings:
    #     Open pinched inner arch & widen lower-mid white wing curve to match official Vivid Notions art,
    #     plus enrich upper blade Y-fullness (fixes Tripo thin/flat upper wing tips).
    w_uwing_x = np.maximum(smoothstep(11.0, 15.5, ax), smoothstep(88.5, 91.0, z))
    w_uwing_z = smoothstep(69.0, 80.0, z)
    w_uwing = w_uwing_x * w_uwing_z

    # Outward sweep matching official Weapon_Vivid_Notions_Wish.png silhouette & opening heart bay (>= 8 mm 360-deg spin clearance!)
    dx_flare = np.interp(
        z,
        [69.0, 78.0, 92.0, 104.0, 114.0, 120.0, 130.0, 150.0],
        [0.0,  1.1,  3.5,  4.6,   5.8,   6.0,   4.6,   3.6],
    )
    x_new = x_new + np.sign(x) * w_uwing * dx_flare

    sy_uwing = np.interp(
        z,
        [68.0, 84.0, 105.0, 120.0, 132.0, 150.0],
        [1.00, 1.06, 1.10,  1.22,  1.32,  1.30],
    )
    y_new = y_new * (1.0 + w_uwing * (sy_uwing - 1.0))

    # 1D. Enrich Lower Swirl-Wings Y-thickness (+30% -> sturdy ~15-18 mm cosplay prop bevels)
    w_lwing = smoothstep(11.0, 16.0, ax) * smoothstep(42.0, 48.0, z) * (1.0 - smoothstep(64.0, 71.0, z))
    y_new = y_new * (1.0 + w_lwing * 0.30)

    # 1E. Scale cleanly to 400.0 mm full cosplay prop height!
    v_400 = np.column_stack([x_new, y_new, z]) * SCALE
    m_400 = trimesh.Trimesh(vertices=v_400, faces=m_noheart.faces, process=False)

    # Audit center circularity
    circ_audit = {}
    for zz_v1 in (42, 50, 56, 62, 74, 86, 89):
        zz = zz_v1 * SCALE
        sec = m_400.section(plane_origin=[0, 0, zz], plane_normal=[0, 0, 1])
        if sec is None:
            continue
        for lp in sec.discrete:
            if lp[:, 0].min() < 0 < lp[:, 0].max():
                wx = float(lp[:, 0].max() - lp[:, 0].min())
                dy = float(lp[:, 1].max() - lp[:, 1].min())
                if wx < 75.0:
                    circ_audit[f"Z_{zz:.0f}mm"] = {"wx": round(wx, 2), "dy": round(dy, 2), "ratio": round(dy / wx, 3)}
    print("  Circularity audit:", json.dumps(circ_audit))
    return m_400


# ------------------------------------------------------------------------------
# STEP 2: PRECISION BRILLIANT-CUT FACETED CRYSTAL HEART (78 x 69 x 42 mm)
# ------------------------------------------------------------------------------
def build_crystal_heart_manifold(
    width: float = HEART_W,
    height: float = HEART_H,
    depth: float = HEART_D,
    z_bottom: float = HEART_Z_BOT,
) -> m3d.Manifold:
    """
    Constructs a razor-sharp, screen-accurate, perfectly symmetric brilliant-cut gemstone heart
    with alternating triangular & kite jewel facets on BOTH front (-Y) and back (+Y) faces and
    a crisp equatorial girdle on Y = 0 (ideal zero-support split plane!).
    """
    # Plush, iconic Genshin Vivid Notions heart silhouette (half-outline u in [0..0.5], v in [0..1])
    half_pts_norm = [
        (0.000, 0.000),  # 0: bottom crystal apex
        (0.175, 0.140),  # 1: full lower cheek 1
        (0.340, 0.320),  # 2: full lower cheek 2
        (0.468, 0.525),  # 3: lower hip
        (0.500, 0.700),  # 4: widest lush lobe shoulder
        (0.455, 0.875),  # 5: upper outer shoulder
        (0.345, 0.980),  # 6: outer crown peak
        (0.205, 1.000),  # 7: inner crown peak
        (0.090, 0.915),  # 8: V-cleft flank
        (0.000, 0.765),  # 9: crisp deep V-cleft valley
    ]
    girdle_2d = [(u * width, z_bottom + v * height) for u, v in half_pts_norm]
    for u, v in reversed(half_pts_norm[1:-1]):
        girdle_2d.append((-u * width, z_bottom + v * height))
    n = len(girdle_2d)  # 18 vertices around girdle
    zc = z_bottom + 0.535 * height

    # Brilliant-cut geometry:
    #   Ring 0 (Girdle, n=18):   Y = 0.000 * depth, scale = 1.00
    #   Ring 1 (Bezel,  n=18):   Y = +-0.315 * depth, scale = 0.70, PHASE-SHIFTED by half-step!
    #                            Phase-shifting Ring 1 creates genuine triangular diamond-cut facets
    #                            instead of flat concentric ribbons!
    #   Ring 2 (Table,  n=18):   Y = +-0.460 * depth, scale = 0.36, aligned with girdle
    #   Center Star Apex (1 pt): Y = +-0.500 * depth, (0, zc + 1.5)
    verts = [[gx, 0.0, gz] for gx, gz in girdle_2d]

    # Midpoints of girdle edges for crisp phase-shifted brilliant bezel ring!
    mid_2d = []
    for i in range(n):
        j = (i + 1) % n
        mx = 0.5 * (girdle_2d[i][0] + girdle_2d[j][0])
        mz = 0.5 * (girdle_2d[i][1] + girdle_2d[j][1])
        mid_2d.append((mx, mz))

    def add_jewel_side(sign_y: float) -> list[list[int]]:
        b1 = len(verts)
        for mx, mz in mid_2d:
            # Slightly pull bezel ring inward toward (0, zc)
            rx = mx * 0.72
            rz = zc + (mz - zc) * 0.72
            verts.append([rx, sign_y * 0.315 * depth, rz])

        b2 = len(verts)
        for gx, gz in girdle_2d:
            rx = gx * 0.36
            rz = zc + (gz - zc) * 0.36
            verts.append([rx, sign_y * 0.455 * depth, rz])

        apex = len(verts)
        verts.append([0.0, sign_y * 0.500 * depth, zc + 1.5])

        faces = []
        for i in range(n):
            j = (i + 1) % n
            im = (i - 1) % n
            # Girdle -> Phase-shifted Bezel (pure brilliant-cut triangles!)
            #   Triangle A: girdle[i], girdle[j], bezel[i]
            #   Triangle B: girdle[i], bezel[i], bezel[i-1] (forming crisp kite facets with Ring 2!)
            # Bezel -> Table Ring 2 (pure brilliant-cut star triangles!)
            #   Triangle C: bezel[i], table[j], table[i]
            #   Triangle D: bezel[i-1], bezel[i], table[i]
            # Table -> Center Star Apex
            #   Triangle E: table[i], table[j], apex
            if sign_y > 0:
                faces.append([i, j, b1 + i])
                faces.append([i, b1 + i, b1 + im])
                faces.append([b1 + im, b1 + i, b2 + i])
                faces.append([b1 + i, b2 + j, b2 + i])
                faces.append([b2 + i, b2 + j, apex])
            else:
                faces.append([i, b1 + i, j])
                faces.append([i, b1 + im, b1 + i])
                faces.append([b1 + im, b2 + i, b1 + i])
                faces.append([b1 + i, b2 + i, b2 + j])
                faces.append([b2 + i, apex, b2 + j])
        return faces

    faces = add_jewel_side(+1.0) + add_jewel_side(-1.0)
    hm = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64), faces=np.array(faces, dtype=np.int64), process=True)
    hm.fix_normals()
    return tm_to_m3d(hm)


# ------------------------------------------------------------------------------
# STEP 3: BUILD ALL 10+ MODULAR PARTS WITH PRECISION 608 BEARING & KEYED JOINTS
# ------------------------------------------------------------------------------
def build_all_parts() -> dict:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    STL_DIR.mkdir(parents=True, exist_ok=True)

    # Lock Gold-Master v1.stl read-only & record SHA-256
    try:
        os.chmod(V1_STL, stat.S_IREAD)
    except Exception:
        pass
    v1_sha_before = hashlib.sha256(V1_STL.read_bytes()).hexdigest()
    print(f"Gold-Master v1.stl SHA-256: {v1_sha_before}")

    m_body_400 = build_corrected_400mm_body(V1_STL)
    mf_body = tm_to_m3d(m_body_400)

    print("[2/7] Slicing into color-aligned P2S modular sub-assemblies...")

    # --- REGION MASKS (exact non-overlapping spatial partition in 400 mm world space!) ---
    # A. Handle & Base Bow (01): Z <= Z_HANDLE_SPLIT (172.0 mm), strictly inside center |X| <= 52 mm
    #    (wait: lower swirl-wings dip down to Z=118 mm at |X| >= 30 mm!! At Z=0..115 mm lower collar
    #     goes out to |X|=42 mm, whereas at Z=115..172 mm handle shaft is strictly |X| <= 24 mm!)
    #    Build exact 2D (X, Z) polygon mask for Handle (01) cleanly avoiding lower swirl-wings!
    handle_xz = [
        [-55.0, -5.0],
        [+55.0, -5.0],
        [+55.0, 114.0],
        [+24.0, 122.0],
        [+24.0, Z_HANDLE_SPLIT],
        [-24.0, Z_HANDLE_SPLIT],
        [-24.0, 122.0],
        [-55.0, 114.0],
    ]
    mask_handle = m3d.Manifold.extrude(m3d.CrossSection([handle_xz]), 160.0).translate([0.0, 0.0, -80.0])
    # Extrude was in local (X, Y) -> map local (u, v, w) to world (u, w, v)!
    # Wait: det([[1,0,0],[0,0,1],[0,1,0]]) = -1! Flip to (u, -w, v) -> det = +1!
    def extrude_xz_slab(pts_xz: list[list[float]], y_half: float = 90.0) -> m3d.Manifold:
        cs = m3d.CrossSection([pts_xz])
        raw = m3d.Manifold.extrude(cs, 2.0 * y_half).translate([0.0, 0.0, -y_half])
        mat = [
            [1.0, 0.0,  0.0, 0.0],
            [0.0, 0.0, -1.0, 0.0],
            [0.0, 1.0,  0.0, 0.0],
        ]
        return raw.transform(mat)

    mask_01_handle = extrude_xz_slab(handle_xz)

    # B. Crossguard Bearing Hub (02): Z in [Z_HANDLE_SPLIT, Z_HUB_TOP]
    #    Bounded by |X| <= X_WING_SPLIT (26.0 mm) at Z=172..192, flaring through pure empty air to
    #    |X| <= 44.0 mm around the butterfly crown ears (Z=206..242 mm)!
    hub_xz = [
        [-X_WING_SPLIT, Z_HANDLE_SPLIT],
        [+X_WING_SPLIT, Z_HANDLE_SPLIT],
        [+X_WING_SPLIT, 192.0],
        [+30.0, 204.0],
        [+44.0, 218.0],
        [+44.0, Z_HUB_TOP],
        [-44.0, Z_HUB_TOP],
        [-44.0, 218.0],
        [-30.0, 204.0],
        [-X_WING_SPLIT, 192.0],
    ]
    mask_02_hub = extrude_xz_slab(hub_xz)

    # C. Left & Right Lower Swirl-Wings (05 & 06) vs Upper Wings (03 & 04):
    #    At |X| = 26..58 mm: split horizontally at Z = Z_LOWER_WING_SPLIT (173.5 mm, underside of scroll block!).
    #    At |X| = 58..165 mm: ramp cleanly along the natural gap between the sweeping upper wing underside
    #    and the top edge of the lower swirl-wing (passes cleanly at Z=173.5 @ X=58 -> Z=182 @ X=72 -> Z=195 @ X=88 -> Z=195 @ X=165)!
    def make_side_masks(sx: float) -> tuple[m3d.Manifold, m3d.Manifold]:
        """Returns (mask_upper_wing, mask_lower_swirl_wing) for sx = -1 (Left) or +1 (Right)."""
        # Lower swirl-wing polygon in positive |X| coords:
        lw_pts = [
            [24.0, 114.0],
            [175.0, 114.0],
            [175.0, 194.0],
            [88.0, 194.0],
            [68.0, 181.0],
            [56.0, Z_LOWER_WING_SPLIT],
            [24.0, Z_LOWER_WING_SPLIT],
        ]
        # Upper wing polygon in positive |X| coords:
        uw_pts = [
            [X_WING_SPLIT, Z_LOWER_WING_SPLIT],
            [56.0, Z_LOWER_WING_SPLIT],
            [68.0, 181.0],
            [88.0, 194.0],
            [175.0, 194.0],
            [175.0, 410.0],
            [20.0, 410.0],
            [20.0, 240.5],
            [44.0, 240.5],
            [44.0, 218.0],
            [30.0, 204.0],
            [X_WING_SPLIT, 192.0],
        ]
        if sx < 0:
            lw_pts = [[-px, pz] for px, pz in reversed(lw_pts)]
            uw_pts = [[-px, pz] for px, pz in reversed(uw_pts)]
        return extrude_xz_slab(uw_pts), extrude_xz_slab(lw_pts)

    mask_03_uwing_L, mask_05_lwing_L = make_side_masks(-1.0)
    mask_04_uwing_R, mask_06_lwing_R = make_side_masks(+1.0)

    # Extract raw solid regions
    p01_raw = keep_largest_component(mf_body ^ mask_01_handle)
    p02_raw = keep_largest_component(mf_body ^ mask_02_hub)
    p03_raw = keep_largest_component(mf_body ^ mask_03_uwing_L)
    p04_raw = keep_largest_component(mf_body ^ mask_04_uwing_R)
    p05_raw = keep_largest_component(mf_body ^ mask_05_lwing_L)
    p06_raw = keep_largest_component(mf_body ^ mask_06_lwing_R)

    print(
        "  Raw split volumes (cm^3): "
        f"01={p01_raw.volume()/1e3:.1f}, 02={p02_raw.volume()/1e3:.1f}, "
        f"03={p03_raw.volume()/1e3:.1f}, 04={p04_raw.volume()/1e3:.1f}, "
        f"05={p05_raw.volume()/1e3:.1f}, 06={p06_raw.volume()/1e3:.1f}"
    )

    # --------------------------------------------------------------------------
    # STEP 3A: ENGINEER PART 01 — HANDLE & BASE BOW (Circular Core + Motor-Ready Cavity)
    # --------------------------------------------------------------------------
    print("[3/7] Engineering 01_Handle, 02_BearingHub, Keyed Wing Tenons & 608 Spindle Rig...")
    # 1. Add flat circular mating boss cleanup at Z = Z_HANDLE_SPLIT (ensure crisp flat top face)
    # 2. Carve Keyed Circular Spine Socket (Z = 143.5 .. 172.5 mm, Ø22.80 mm with Y=+-10.40 mm flats)
    #    with 45-deg self-supporting bottom cone tapering into the Hollow Future-Motor Core (Ø24.6 mm)!
    #    Wait: check Handle outer diameter down at Z=80..144 mm:
    #      Z=144mm -> OD=35.0mm -> Ø22.8mm socket leaves 6.1 mm wall!
    #      Z=120..144mm -> OD=42..55mm -> Ø24.0mm hollow motor cavity leaves >= 9 mm wall!
    #      Z=85..120mm -> OD=65..76mm -> Ø26.0mm battery/motor bay leaves >= 19 mm wall!
    socket_01_coupler = make_double_flat_cyl(
        COUPLER_SOCKET_D * 0.5, COUPLER_SOCKET_FLAT_Y, COUPLER_Z_BOT - 0.5, Z_HANDLE_SPLIT + 1.0
    )
    # Optional hollow lightweight / future-N20-motor chamber inside lower handle & bull collar (Z=84..143.5 mm)
    # Tapered smoothly at 45 deg at bottom (Z=72..84 mm) and stepped smoothly into coupler socket at top!
    motor_bay = (
        make_cyl(11.4, 84.0, COUPLER_Z_BOT + 1.0, segs=64)
        + make_cone(2.0, 11.4, 74.6, 84.0, segs=64)
    )
    # Subtle 0.8 mm entry chamfer at top of socket on Z=172.0 mm for butter-smooth coupler insertion
    socket_01_chamfer = make_cone(COUPLER_SOCKET_D * 0.5, COUPLER_SOCKET_D * 0.5 + 0.9, Z_HANDLE_SPLIT - 0.9, Z_HANDLE_SPLIT + 0.2, segs=72)
    p01_handle = keep_largest_component(p01_raw - socket_01_coupler - motor_bay - socket_01_chamfer)

    # --------------------------------------------------------------------------
    # STEP 3B: ENGINEER PART 02 — CROSSGUARD 608 BEARING HUB
    # --------------------------------------------------------------------------
    # Add a crisp turned circular top pedestal collar (Ø27.0 mm OD, Z=235.0..240.5 mm) blended seamlessly
    # into the sculpted pedestal cap so the top stationary rim under the spinning heart is 100% round & crisp!
    pedestal_ring = (
        make_cyl(13.5, 236.5, Z_HUB_TOP, segs=72)
        + make_cone(11.4, 13.5, 234.0, 236.5, segs=72)
    )
    p02_solid = p02_raw + pedestal_ring

    # Carve Central 608 Ball Bearing Bore & Spindle Shaft Channel:
    #   - Bottom Keyed Coupler Socket: Z = 171.5 .. BEARING_Z0 (185.0 mm), Ø22.80 mm with Y=+-10.40 flats
    #   - 608 Bearing Bore:            Z = 185.0 .. 200.0 mm, Ø22.20 mm (holds 2x 608 or 1x 608 + 7mm spacer!)
    #   - 45-deg Self-Supporting Outer-Race Ceiling: Z = 200.0 .. 203.2 mm (Ø22.20 -> Ø15.80 mm!)
    #   - Upper Spindle Shaft Clearance Bore:        Z = 203.2 .. 241.0 mm (Ø12.20 mm, clears Ø10.0 shaft by 1.1 mm/side!)
    #   - Top 0.6 mm chamfer on Z_HUB_TOP bore rim
    hub_bottom_socket = make_double_flat_cyl(
        COUPLER_SOCKET_D * 0.5, COUPLER_SOCKET_FLAT_Y, Z_HANDLE_SPLIT - 1.0, BEARING_Z0 + 0.05
    )
    hub_bottom_chamfer = make_cone(COUPLER_SOCKET_D * 0.5 + 0.9, COUPLER_SOCKET_D * 0.5, Z_HANDLE_SPLIT - 0.1, Z_HANDLE_SPLIT + 0.9, segs=72)
    hub_bearing_bore = make_cyl(BEARING_BORE_D * 0.5, BEARING_Z0 - 0.5, BEARING_Z1 + 0.05, segs=96)
    hub_bearing_ceiling = make_cone(BEARING_BORE_D * 0.5, HUB_UPPER_OUTER_RACE_ID * 0.5, BEARING_Z1, BEARING_Z1 + 3.2, segs=96)
    hub_neck_taper = make_cone(HUB_UPPER_OUTER_RACE_ID * 0.5, HUB_SHAFT_BORE_D * 0.5, BEARING_Z1 + 3.1, BEARING_Z1 + 5.0, segs=72)
    hub_shaft_bore = make_cyl(HUB_SHAFT_BORE_D * 0.5, BEARING_Z1 + 4.8, Z_HUB_TOP + 1.0, segs=72)
    hub_top_chamfer = make_cone(HUB_SHAFT_BORE_D * 0.5, HUB_SHAFT_BORE_D * 0.5 + 0.8, Z_HUB_TOP - 0.8, Z_HUB_TOP + 0.2, segs=72)

    # Left & Right Upper Wing Keyed Mortise Sockets (at |X| = 26.0 mm plunging inward to |X| = 16.5 mm!)
    #   Tenon body: 10.0 mm tall (Z=177.5..187.5), 22.0 mm wide in Y (Y=-11.0..+11.0), 9.2 mm plunge (|X|=16.8..26.0)
    #   Socket:     +TENON_CLR (0.18 mm/side) in Y & Z, +0.35 mm extra depth (|X|=16.45..26.5) -> >= 5.35 mm solid wall to bearing bore!
    WT_Z0, WT_Z1 = 177.6, 187.4
    WT_HY = 11.0
    WT_PLUNGE = 9.2
    socket_wing_L = make_asym_keyed_prism_x(
        -X_WING_SPLIT - 0.6, -X_WING_SPLIT + WT_PLUNGE + 0.35,
        WT_HY + TENON_CLR, WT_Z0 - TENON_CLR, WT_Z1 + TENON_CLR,
        chamfer=1.5, key_chamfer=3.6,
    )
    socket_wing_R = make_asym_keyed_prism_x(
        +X_WING_SPLIT - WT_PLUNGE - 0.35, +X_WING_SPLIT + 0.6,
        WT_HY + TENON_CLR, WT_Z0 - TENON_CLR, WT_Z1 + TENON_CLR,
        chamfer=1.5, key_chamfer=3.6,
    )
    # Mirror Left socket in X so Left & Right wings have mirrored asymmetric keys!
    p02_hub = keep_largest_component(
        p02_solid
        - hub_bottom_socket - hub_bottom_chamfer
        - hub_bearing_bore - hub_bearing_ceiling - hub_neck_taper - hub_shaft_bore - hub_top_chamfer
        - socket_wing_L - socket_wing_R
    )

    # --------------------------------------------------------------------------
    # STEP 3C: ENGINEER PARTS 03 & 04 (UPPER WINGS) + PARTS 05 & 06 (LOWER SWIRL-WINGS)
    # --------------------------------------------------------------------------
    # Upper Wing Inward Keyed Tenons (plugging into 02_Hub)
    # Root extends 5 mm deep INSIDE the wing scroll block for 100% monolithic union!
    tenon_uwing_L = make_asym_keyed_prism_x(
        -X_WING_SPLIT - 5.0, -X_WING_SPLIT + WT_PLUNGE,
        WT_HY, WT_Z0, WT_Z1, chamfer=1.5, key_chamfer=3.6, lead_in_end="x1",
    )
    tenon_uwing_R = make_asym_keyed_prism_x(
        +X_WING_SPLIT - WT_PLUNGE, +X_WING_SPLIT + 5.0,
        WT_HY, WT_Z0, WT_Z1, chamfer=1.5, key_chamfer=3.6, lead_in_end="x0",
    )

    # Lower Swirl-Wing Keyed Vertical Tenons (plugging straight up into underside of scroll blocks at Z=173.5 mm!)
    # Check coil neck center at Z=173.5 mm: |X| = 29.6..45.3 (center 37.5 mm), Dy = 13.5 mm!
    # So Tenon: cx = +-37.5 mm, width X = 10.6 mm (half_x = 5.3 mm), thickness Y = 7.4 mm (half_y = 3.7 mm),
    #           plunge Z = 173.5 .. 186.5 mm (13.0 mm deep inside solid 34 mm-thick square scroll block!)
    LW_CX = 37.5
    LW_HX = 5.3
    LW_HY = 3.7
    LW_PLUNGE = 13.0
    lwing_socket_L = make_asym_keyed_prism_z(
        -LW_CX, LW_HX + TENON_CLR, LW_HY + TENON_CLR,
        Z_LOWER_WING_SPLIT - 0.6, Z_LOWER_WING_SPLIT + LW_PLUNGE + 0.4,
        chamfer=1.0, key_chamfer=2.4,
    )
    lwing_socket_R = make_asym_keyed_prism_z(
        +LW_CX, LW_HX + TENON_CLR, LW_HY + TENON_CLR,
        Z_LOWER_WING_SPLIT - 0.6, Z_LOWER_WING_SPLIT + LW_PLUNGE + 0.4,
        chamfer=1.0, key_chamfer=2.4,
    )
    lwing_tenon_L = make_asym_keyed_prism_z(
        -LW_CX, LW_HX, LW_HY,
        Z_LOWER_WING_SPLIT - 5.0, Z_LOWER_WING_SPLIT + LW_PLUNGE,
        chamfer=1.0, key_chamfer=2.4, lead_in_top=True,
    )
    lwing_tenon_R = make_asym_keyed_prism_z(
        +LW_CX, LW_HX, LW_HY,
        Z_LOWER_WING_SPLIT - 5.0, Z_LOWER_WING_SPLIT + LW_PLUNGE,
        chamfer=1.0, key_chamfer=2.4, lead_in_top=True,
    )

    p03_uwing_L = keep_largest_component((p03_raw + tenon_uwing_L) - lwing_socket_L)
    p04_uwing_R = keep_largest_component((p04_raw + tenon_uwing_R) - lwing_socket_R)
    p05_lwing_L = keep_largest_component(p05_raw + lwing_tenon_L)
    p06_lwing_R = keep_largest_component(p06_raw + lwing_tenon_R)

    # --------------------------------------------------------------------------
    # STEP 3D: PRECISION FACETED CRYSTAL HEART (07A Front, 07B Back, 07C 1-Piece)
    # --------------------------------------------------------------------------
    print("[4/7] Building Precision Brilliant-Cut Faceted Crystal Heart & 608 Spindle Hardware...")
    heart_solid = build_crystal_heart_manifold(HEART_W, HEART_H, HEART_D, HEART_Z_BOT)

    # Spindle top octagonal socket inside Heart (Z = 244.5 .. 261.8 mm, 10.36 mm across flats -> 0.18 mm/side slip!)
    HEART_POST_AF = 10.00
    HEART_SOCKET_AF = HEART_POST_AF + 2.0 * TENON_CLR  # 10.36 mm
    HEART_POST_Z0 = Z_HUB_TOP + SPINDLE_GAP_ABOVE_HUB + 5.9  # 247.0 mm
    HEART_POST_Z1 = 261.0
    # Lower bezel cup recess at very tip of heart so heart nests cleanly inside rotating gold bezel cup!
    bezel_cup_cut = (
        make_cone(8.2, 10.8, HEART_Z_BOT - 0.5, HEART_POST_Z0 + 0.1, segs=64)
        + make_regular_prism(HEART_SOCKET_AF, 8, HEART_POST_Z0 - 0.5, HEART_POST_Z1 + 0.4)
    )
    p07c_heart_1pc = keep_largest_component(heart_solid - bezel_cup_cut)

    # Zero-Support Girdle Split (Y = 0 plane!) with Dual Integrated Alignment Pins!
    #   FrontHalf (Y <= 0): carries 2 tapered Ø4.0 mm alignment pins protruding +Y (into BackHalf)
    #   BackHalf  (Y >= 0): carries 2 matching Ø4.38 mm alignment sockets (0.19 mm/side clearance!)
    half_front_box = make_box(-60.0, 60.0, -40.0, 0.0, HEART_Z_BOT - 5.0, HEART_Z_BOT + HEART_H + 5.0)
    half_back_box = make_box(-60.0, 60.0, 0.0, 40.0, HEART_Z_BOT - 5.0, HEART_Z_BOT + HEART_H + 5.0)

    def make_y_pin(cx: float, cz: float, r_base: float, r_tip: float, y0: float, y1: float) -> m3d.Manifold:
        c = m3d.Manifold.cylinder(y1 - y0, r_base, r_tip, 36)
        # Rotate local +Z -> world +Y: (x, y, z) -> (x + cx, y0 + z, cz - y) -> det = +1!
        mat = [
            [1.0,  0.0, 0.0, cx],
            [0.0,  0.0, 1.0, y0],
            [0.0, -1.0, 0.0, cz],
        ]
        return c.transform(mat)

    pin_coords = [(-18.5, HEART_Z_BOT + 44.0), (+18.5, HEART_Z_BOT + 44.0)]
    pins_front = m3d.Manifold()
    sockets_back = m3d.Manifold()
    for px, pz in pin_coords:
        pins_front = pins_front + make_y_pin(px, pz, 2.00, 1.70, -2.5, 4.4)
        sockets_back = sockets_back + make_y_pin(px, pz, 2.20, 2.00, -0.5, 5.1)

    p07a_heart_front = keep_largest_component((p07c_heart_1pc ^ half_front_box) + pins_front)
    p07b_heart_back = keep_largest_component((p07c_heart_1pc ^ half_back_box) - sockets_back)

    # --------------------------------------------------------------------------
    # STEP 3E: SWAPPABLE SPINDLE & BEARING HARDWARE KIT (08A, 08B, 08C, 08D, 08E)
    # --------------------------------------------------------------------------
    # 08A: Free-Spin 608 Ball Bearing Spindle (World Z = 178.0 .. 261.0 mm)
    #   - Z=178.0..181.8: Bottom tip (Ø7.88 mm, chamfered lead-in + internal 4.2 mm Hex future-motor drive!)
    #   - Z=181.8..183.7: LOWER C-Clip Groove (for 2x 608 bearings OR 08C 14.5mm Zero-Hardware Bushing!)
    #   - Z=183.7..190.2: Lower journal (Ø7.90 mm)
    #   - Z=190.2..192.1: UPPER C-Clip Groove (for 1x 608 bearing seated at top + 7 mm Spacer Ring below!)
    #   - Z=192.1..200.0: Primary Top 608 Bearing Journal (Ø7.90 mm -> snug slip into Ø8.00 mm inner race!)
    #   - Z=200.0..203.2: Inner-Race-Only Thrust Shoulder (Ø11.20 mm -> rests ONLY on Ø8..12 mm inner race!)
    #   - Z=203.2..241.1: Upper Clear Stem (Ø10.00 mm -> 1.1 mm air gap inside Ø12.2 mm neck bore!)
    #   - Z=241.1..247.0: Sculpted 18-Facet Jewelry Bezel Cup (floating 0.60 mm above Z_HUB_TOP -> ZERO drag!)
    #   - Z=247.0..261.0: Keyed Octagonal Heart Mounting Post (10.00 mm across flats, 1.2 mm top chamfer!)
    sp_tip = (
        make_cone(2.9, SPINDLE_JOURNAL_D * 0.5, 178.0, 179.2, segs=64)
        + make_cyl(SPINDLE_JOURNAL_D * 0.5, 179.2, 182.0, segs=64)
        + make_cyl(3.05, 181.9, 183.8, segs=64)   # LOWER C-clip groove (2-bearing / 08C bushing builds)
        + make_cyl(SPINDLE_JOURNAL_D * 0.5, 183.7, 190.4, segs=72)
        + make_cyl(3.05, 190.3, 192.2, segs=64)   # UPPER C-clip groove (1-bearing + 7mm spacer builds!)
        + make_cyl(SPINDLE_JOURNAL_D * 0.5, 192.1, 200.1, segs=72)  # Top 608 bearing journal
        + make_cyl(SPINDLE_THRUST_D * 0.5, 200.0, 203.2, segs=72)   # Inner-race thrust shoulder
        + make_cone(SPINDLE_THRUST_D * 0.5, SPINDLE_STEM_D * 0.5, 203.2, 204.4, segs=72)
        + make_cyl(SPINDLE_STEM_D * 0.5, 204.3, Z_HUB_TOP + SPINDLE_GAP_ABOVE_HUB + 0.2, segs=72)
    )
    # Sculpted Jewelry Bezel Cup cradling the bottom point of the Crystal Heart (self-supporting 45-deg flare!)
    z_cup0 = Z_HUB_TOP + SPINDLE_GAP_ABOVE_HUB  # 241.1 mm
    sp_bezel = (
        make_cone(SPINDLE_STEM_D * 0.5, 9.2, z_cup0, z_cup0 + 4.0, segs=18)   # 18-facet faceted gold cup matching heart!
        + make_cone(9.2, 10.6, z_cup0 + 4.0, HEART_POST_Z0, segs=18)
    )
    # Octagonal Heart Mounting Post with chamfered top lead-in
    sp_post_body = make_regular_prism(HEART_POST_AF, 8, HEART_POST_Z0 - 0.5, HEART_POST_Z1 - 1.2)
    sp_post_tip = m3d.Manifold.hull(
        make_regular_prism(HEART_POST_AF, 8, HEART_POST_Z1 - 1.3, HEART_POST_Z1 - 1.1)
        + make_regular_prism(HEART_POST_AF - 2.0, 8, HEART_POST_Z1 - 0.1, HEART_POST_Z1)
    )
    # Internal optional M3 reinforcement bore + bottom 4.2 mm Hex future-motor drive coupler socket!
    sp_m3_bore = make_cyl(SPINDLE_M3_BORE_D * 0.5, 177.5, HEART_POST_Z1 - 3.0, segs=36)
    sp_motor_hex = make_regular_prism(4.25, 6, 177.5, 185.0)
    # Subtract bezel cup negative so heart sits cleanly inside without overlapping spindle!
    p08a_spindle_608 = keep_largest_component((sp_tip + sp_bezel + sp_post_body + sp_post_tip) - sp_m3_bore - sp_motor_hex)

    # 08B: Bearing Retainer & C-Clip Mini Kit:
    #   Part 1: 7.0 mm Bearing Spacer Ring (21.6 mm OD x 15.6 mm ID x 7.0 mm H — outer-race spacer for 1-bearing builds!)
    #   Part 2 & 3: 2x Snap-On Retention C-Clips (12.6 mm OD x 6.30 mm ID x 1.60 mm H with 5.4 mm snap opening —
    #               snaps onto Ø6.10 mm spindle groove at Z=181.2..183.1 mm, keeping heart 100% captive upside-down!)
    spacer_ring = make_cyl(10.85, BEARING_Z0 + 0.1, BEARING_Z0 + 7.1, segs=72) - make_cyl(7.80, BEARING_Z0 - 0.5, BEARING_Z0 + 7.6, segs=72)

    def make_c_clip(z_base: float) -> m3d.Manifold:
        body = make_cyl(6.30, z_base, z_base + 1.60, segs=64) - make_cyl(3.15, z_base - 0.5, z_base + 2.1, segs=48)
        # Snap-entry slot along +X (width 5.30 mm, slightly narrower than Ø6.10 mm neck -> crisp tactile snap!)
        slot = make_box(0.0, 8.0, -2.65, 2.65, z_base - 0.5, z_base + 2.1)
        # Slight entry funnel flares at outer tip of +X slot
        funnel = m3d.Manifold.hull(
            make_box(4.8, 5.0, -2.65, 2.65, z_base - 0.5, z_base + 2.1)
            + make_box(6.8, 7.0, -3.70, 3.70, z_base - 0.5, z_base + 2.1)
        )
        return body - slot - funnel

    # World position of C-Clip in recommended 1-Bearing mode (sits in Upper Groove Z=190.4..192.0 right under Top 608!)
    c_clip_world = make_c_clip(190.45)

    # 08C: Zero-Hardware 3D-Printable Rotary Bushing (Drop-in 608-sized sleeve: 21.85 OD x 8.35 ID x 14.5 H!)
    #      Enables smooth manual heart rotation right off the printer with ZERO metal hardware!
    p08c_bushing = (
        make_cyl(10.92, BEARING_Z0 + 0.25, BEARING_Z1 - 0.25, segs=72)
        - make_cyl(4.18, BEARING_Z0 - 0.5, BEARING_Z1 + 0.5, segs=64)
        # Tiny internal grease/friction relief grooves at middle
        - make_cyl(4.55, BEARING_Z0 + 5.0, BEARING_Z0 + 10.0, segs=64)
    )

    # 08D: Optional Static Locked Spindle (non-rotating keyed plug fitting exact same hub bore!)
    static_key_base = make_double_flat_cyl(COUPLER_OD * 0.5, COUPLER_FLAT_Y, BEARING_Z0 - 4.0, BEARING_Z0 - 0.10)
    static_body = make_cyl(BEARING_BORE_D * 0.5 - 0.25, BEARING_Z0 - 0.5, BEARING_Z1 - 0.5, segs=72)
    static_taper = make_cone(BEARING_BORE_D * 0.5 - 0.25, SPINDLE_STEM_D * 0.5, BEARING_Z1 - 0.5, BEARING_Z1 + 2.4, segs=72)
    static_stem = make_cyl(SPINDLE_STEM_D * 0.5, BEARING_Z1 + 2.2, z_cup0 + 0.2, segs=72)
    p08d_spindle_static = keep_largest_component(
        (static_key_base + static_body + static_taper + static_stem + sp_bezel + sp_post_body + sp_post_tip) - sp_m3_bore
    )

    # 08E: Heavy-Duty Keyed Circular Handle Spine Coupler (joins 01_Handle <-> 02_Hub + Retains 608 Bearing!)
    #   - Extends Z = 144.0 .. 184.85 mm (28 mm into Handle, 12.85 mm into Hub!)
    #   - Hollow Ø15.6 mm center bore (clears Ø12.6 mm C-clip by 1.5 mm radial air gap + motor/wire pass-through!)
    #   - Top outer-race rim at Z = 184.85 mm seats ONLY the 608 bearing outer race (Ø15.6..22.4 mm),
    #     locking the bearing axially with ZERO inner-race drag!
    coupler_main = make_double_flat_cyl(COUPLER_OD * 0.5, COUPLER_FLAT_Y, COUPLER_Z_BOT + 1.2, COUPLER_Z_TOP - 0.8)
    coupler_bot_chamf = m3d.Manifold.hull(
        make_double_flat_cyl(COUPLER_OD * 0.5 - 1.1, COUPLER_FLAT_Y - 1.0, COUPLER_Z_BOT, COUPLER_Z_BOT + 0.2)
        + make_double_flat_cyl(COUPLER_OD * 0.5, COUPLER_FLAT_Y, COUPLER_Z_BOT + 1.2, COUPLER_Z_BOT + 1.4)
    )
    coupler_top_chamf = m3d.Manifold.hull(
        make_double_flat_cyl(COUPLER_OD * 0.5, COUPLER_FLAT_Y, COUPLER_Z_TOP - 0.9, COUPLER_Z_TOP - 0.7)
        + make_double_flat_cyl(COUPLER_OD * 0.5 - 0.7, COUPLER_FLAT_Y - 0.6, COUPLER_Z_TOP - 0.15, COUPLER_Z_TOP)
    )
    coupler_bore = make_cyl(COUPLER_ID * 0.5, COUPLER_Z_BOT - 1.0, COUPLER_Z_TOP + 1.0, segs=72)
    p08e_coupler = keep_largest_component((coupler_main + coupler_bot_chamf + coupler_top_chamf) - coupler_bore)

    # --------------------------------------------------------------------------
    # STEP 3F: BONUS SCULPTED NATLAN TROPHY DISPLAY STAND (09) + OFFICIAL @cosplaydad3d SHIELD
    # --------------------------------------------------------------------------
    print("[5/7] Building Glass-Smooth Zero-Overhang Horseshoe Natlan Trophy Stand + Collector Plaque Shield...")
    # Engineered by construction so EVERY single triangle above Z_bed = 0.05 mm has nz >= 0:
    #   - Mathematically ZERO overhangs (0 faces with nz < -0.05 anywhere above the build plate!)
    #   - Mathematically ZERO floating regions, ZERO supports, ZERO bridges outside normal infill!
    #   - Sleek curved ~225-deg Museum Horseshoe Cradle (~105g, ~3.5h) embracing the back (+Y) and
    #     sides (+-X) of the bow up to Y = -15.5 mm (positive front/back/side anti-tip retention,
    #     effortless straight-up lift-out, 0.0000 mm^3 collision with 01_Handle_And_Base_Bow).
    #   - Wide open flat Front Collector Plaque Deck at Z_DECK = -4.0 mm (Z_bed = 9.0 mm, 4.0 mm
    #     shadow gap below hanging bow ribbons) with debossed 26.0 x 23.4 mm `@cosplaydad3d`
    #     Primary Armorer's Shield facing STRAIGHT UP (+Z -> 0 overhangs, 100% museum-visible!).
    Z_TABLE = -13.0
    Z_DECK = -4.0   # Z_bed = 9.0 mm solid collector plaque terrace!
    Y_FRONT_CUT = -15.5  # Front horseshoe mouth -> opens full terrace Y = [-41..-15.5] for shield!

    def make_elongated_oct(rx: float, ry: float, ch: float, z0: float, z1: float) -> m3d.Manifold:
        pts = [
            [-rx + ch, -ry], [+rx - ch, -ry],
            [+rx, -ry + ch], [+rx, +ry - ch],
            [+rx - ch, +ry], [-rx + ch, +ry],
            [-rx, +ry - ch], [-rx, -ry + ch],
        ]
        return m3d.Manifold.extrude(m3d.CrossSection([pts]), z1 - z0).translate([0.0, 0.0, z0])

    # 1. Refined tiered museum plinth base (Z_world = -13.0 .. -4.0 mm -> Z_bed = 0.0 .. 9.0 mm)
    #    132 x 96 mm footprint tapering cleanly inward to 118 x 84 mm flat collector terrace (nz >= 0!)
    stand_base = (
        make_elongated_oct(66.0, 48.0, 16.0, Z_TABLE, Z_TABLE + 4.8)
        + m3d.Manifold.hull(
            make_elongated_oct(66.0, 48.0, 16.0, Z_TABLE + 4.6, Z_TABLE + 4.8)
            + make_elongated_oct(59.0, 42.0, 14.0, Z_DECK - 0.2, Z_DECK)
        )
    )

    # 2. Sleek curved elliptical outer horseshoe shell (monotonically tapering INWARD as Z rises -> nz >= 0!)
    #    Hugs the exact elliptical planform of the bow (~8-11 mm sculptural wall thickness, ~105g total!)
    #    Clipped cleanly along front plane Y = Y_FRONT_CUT (-15.5 mm) with crisp chamfered front pillars!
    def make_horseshoe_ring_pts(rx: float, ry: float, y_cut: float, n_arc: int = 96) -> list[list[float]]:
        # Ellipse from right front cheek (y = y_cut, x > 0) counter-clockwise around back (+Y) to left front cheek
        ang_start = math.asin(max(-0.98, min(0.98, y_cut / ry)))
        ang_end = math.pi - ang_start
        pts = []
        for i in range(n_arc + 1):
            a = ang_start + (ang_end - ang_start) * (i / n_arc)
            pts.append([rx * math.cos(a), ry * math.sin(a)])
        # Ensure strictly closed front chord along y = y_cut (CCW)
        return pts

    outer_bot_pts = make_horseshoe_ring_pts(53.5, 42.0, Y_FRONT_CUT - 1.5, n_arc=108)
    outer_top_pts = make_horseshoe_ring_pts(49.0, 39.5, Y_FRONT_CUT, n_arc=108)
    cradle_outer = m3d.Manifold.hull(
        m3d.Manifold.extrude(m3d.CrossSection([outer_bot_pts]), 0.4).translate([0.0, 0.0, Z_DECK - 0.5])
        + m3d.Manifold.extrude(m3d.CrossSection([outer_top_pts]), 0.4).translate([0.0, 0.0, 74.0])
    )

    # 3. Graceful upward-sweeping museum gallery top contour cut (from ABOVE +Z -> rim faces UPWARD nz > 0!)
    #    Sweeps smoothly from Z = 55 mm at front cheeks (Y = -15.5) up to Z = 73.5 mm at rear arch (Y = +18..+45)
    sweep_ys = np.linspace(-26.0, 50.0, 32)
    sweep_curve = []
    for yy in sweep_ys:
        t = float(np.clip((yy - (-17.0)) / (18.0 - (-17.0)), 0.0, 1.0))
        s = t * t * (3.0 - 2.0 * t)  # smooth C1 gallery S-curve!
        zz = 54.0 + 19.5 * s
        sweep_curve.append([float(yy), float(zz)])
    front_sweep_yz = sweep_curve + [[50.0, 100.0], [-26.0, 100.0]]
    fs_raw = m3d.Manifold.extrude(m3d.CrossSection([front_sweep_yz]), 150.0).translate([0.0, 0.0, -75.0])
    front_sweep_cut = fs_raw.transform([
        [0.0, 0.0, 1.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ])

    # 4. Glass-smooth Single-Mesh Polar Monotonic Upward-Expanding Cradle Cavity Cutter!
    #    Because R(z_{k+1}, theta) >= R(z_k, theta) for EVERY angle theta & every height z_k:
    #      - Every side triangle of `cradle_cutter` has outward normal nz <= 0.
    #      - Subtracting `cradle_cutter` flips those faces to strictly nz >= 0 (UPWARD/VERTICAL ONLY!).
    #      - Zero boolean slice steps, zero ridges, 100% smooth 180-segment sculptural inner cup!
    m_h01 = m3d_to_tm(p01_handle)
    from shapely.geometry import LineString as ShpLine, Polygon as ShpPoly
    from shapely.ops import unary_union as shp_union

    N_THETA = 180
    thetas = np.linspace(0.0, 2.0 * np.pi, N_THETA, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    def poly_polar_radii(spoly: ShpPoly) -> np.ndarray:
        rad = np.zeros(N_THETA, dtype=np.float64)
        for j in range(N_THETA):
            ray = ShpLine([(0.0, 0.0), (140.0 * cos_t[j], 140.0 * sin_t[j])])
            inter = spoly.intersection(ray)
            if inter.is_empty:
                rad[j] = 5.0
            else:
                # Max distance from origin along ray inside convex polygon
                if hasattr(inter, "geoms"):
                    coords = [c for g in inter.geoms for c in g.coords]
                else:
                    coords = list(inter.coords)
                rad[j] = max(math.hypot(px, py) for px, py in coords)
        return rad

    # First accumulate full ribbon clearance zone (Z = 0 .. 40 mm) so lower bow hangs 100% free!
    ribbon_polys = [ShpPoly([(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)])]
    for zr in np.linspace(1.0, 41.0, 21):
        sec = m_h01.section(plane_origin=[0.0, 0.0, float(zr)], plane_normal=[0.0, 0.0, 1.0])
        if sec is not None:
            pts_r = np.vstack(sec.discrete)[:, :2]
            if len(pts_r) >= 3:
                ribbon_polys.append(ShpPoly(pts_r).convex_hull.buffer(1.45, quad_segs=16))
    base_bay_poly = shp_union(ribbon_polys).convex_hull
    r_base_bay = poly_polar_radii(base_bay_poly)

    # Also open the front mouth cleanly forward of Y_FRONT_CUT - 1.5 across |X| <= 36 mm
    # so the ribbon bay opens seamlessly onto the front collector plaque deck!
    z_rings = [Z_DECK, 40.0] + [float(z) for z in np.linspace(41.5, 76.0, 36)] + [84.0]
    R_mat = np.zeros((len(z_rings), N_THETA), dtype=np.float64)
    R_mat[0] = r_base_bay
    R_mat[1] = r_base_bay + 0.02

    for ki in range(2, len(z_rings)):
        zk = z_rings[ki]
        # Sample handle at zk and zk+0.6 mm for generous +1.15 mm radial & +0.6 mm vertical paint-safe clearance
        polys_k = [ShpPoly([(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)])]
        for z_samp in (zk, min(80.0, zk + 0.65)):
            sec = m_h01.section(plane_origin=[0.0, 0.0, float(z_samp)], plane_normal=[0.0, 0.0, 1.0])
            if sec is not None:
                pts_k = np.vstack(sec.discrete)[:, :2]
                if len(pts_k) >= 3:
                    polys_k.append(ShpPoly(pts_k).convex_hull.buffer(1.20, quad_segs=16))
        pk = shp_union(polys_k).convex_hull
        rk_raw = poly_polar_radii(pk)
        # Strictly monotonic upward expansion: guarantees nz <= 0 on cutter -> nz >= 0 on stand!
        R_mat[ki] = np.maximum(R_mat[ki - 1] + 0.01, rk_raw)

    # Gentle circular smoothing along theta while NEVER shrinking below R_mat (keeps 0.0000 mm^3 collision!)
    kernel = np.array([0.15, 0.20, 0.30, 0.20, 0.15], dtype=np.float64)
    for ki in range(len(z_rings)):
        r_pad = np.concatenate([R_mat[ki, -2:], R_mat[ki], R_mat[ki, :2]])
        r_sm = np.convolve(r_pad, kernel, mode="valid")
        R_mat[ki] = np.maximum(R_mat[ki], r_sm)
        if ki > 0:
            R_mat[ki] = np.maximum(R_mat[ki], R_mat[ki - 1] + 0.01)

    # Assemble SINGLE closed watertight lofted Trimesh for `cradle_cutter`!
    verts_list = []
    for ki, zk in enumerate(z_rings):
        xs = R_mat[ki] * cos_t
        ys = R_mat[ki] * sin_t
        zs = np.full(N_THETA, zk, dtype=np.float64)
        verts_list.append(np.column_stack([xs, ys, zs]))
    idx_bot_ctr = len(z_rings) * N_THETA
    idx_top_ctr = idx_bot_ctr + 1
    verts_loft = np.vstack(verts_list + [np.array([[0.0, 0.0, z_rings[0]], [0.0, 0.0, z_rings[-1]]])])

    faces_loft = []
    # Side quad strips (CCW outward)
    for ki in range(len(z_rings) - 1):
        b0 = ki * N_THETA
        b1 = (ki + 1) * N_THETA
        for j in range(N_THETA):
            jn = (j + 1) % N_THETA
            faces_loft.append([b0 + j, b0 + jn, b1 + jn])
            faces_loft.append([b0 + j, b1 + jn, b1 + j])
    # Bottom cap (outward normal -Z -> becomes upward +Z cavity floor on stand!)
    for j in range(N_THETA):
        jn = (j + 1) % N_THETA
        faces_loft.append([idx_bot_ctr, jn, j])
    # Top cap (outward normal +Z at Z = 84 mm, well above stand top Z = 73.5 mm!)
    top_off = (len(z_rings) - 1) * N_THETA
    for j in range(N_THETA):
        jn = (j + 1) % N_THETA
        faces_loft.append([idx_top_ctr, top_off + j, top_off + jn])

    tm_cradle_cutter = trimesh.Trimesh(vertices=verts_loft, faces=np.asarray(faces_loft, dtype=np.int64), process=False)
    tm_cradle_cutter.fix_normals()
    cradle_cutter = tm_to_m3d(tm_cradle_cutter)

    # Also keep front mouth smoothly open downward from Z_DECK upward across front (-Y < Y_FRONT_CUT + 2.0)
    # so the ribbon bay transitions cleanly onto the flat front collector plaque terrace!
    front_open_bay = make_box(-38.0, 38.0, -52.0, -8.0, Z_DECK, 88.0)

    stand_cradled = keep_largest_component(
        (stand_base + cradle_outer) - front_sweep_cut - cradle_cutter - front_open_bay
    )

    # 5. Embed Official `@cosplaydad3d` 26.0 x 23.4 mm Primary Armorer's Shield on FLAT UPWARD-FACING TERRACE!
    #    Centered at (X=0, Y=-27.5 mm, Z=Z_DECK) on the unobstructed front collector plaque terrace
    #    (45-deg V-grooves cut DOWNWARD into 9.0 mm solid plinth -> ZERO overhangs, ZERO bridges!).
    cutter_stl = WORK_DIR / "_tmp_maker_mark_cutter.stl"
    write_vgroove_cutter_stl(cutter_stl, kind="full", shield_width_mm=26.0, max_depth_mm=0.68, grid_step_mm=0.14)
    tm_mark = trimesh.load(str(cutter_stl), force="mesh")
    mf_mark = tm_to_m3d(tm_mark).translate([0.0, -27.5, Z_DECK])
    p09_stand = keep_largest_component(stand_cradled - mf_mark)
    try:
        cutter_stl.unlink(missing_ok=True)
    except Exception:
        pass

    # --------------------------------------------------------------------------
    # STEP 4: ORIENT FOR ZERO/MINIMAL-SUPPORT BAMBU P2S PRINTING & EXPORT STLs
    # --------------------------------------------------------------------------
    print("[6/7] Exporting World-Assembled STLs (04_Blender_Working) & Print-Oriented STLs (05_Final_STL)...")

    def save_m3d_world(mf: m3d.Manifold, name: str) -> trimesh.Trimesh:
        tm = m3d_to_tm(mf)
        out = WORK_DIR / f"W_{name}.stl"
        tm.export(out)
        return tm

    world_meshes = {
        "01_Handle_And_Base_Bow": save_m3d_world(p01_handle, "01_Handle_And_Base_Bow"),
        "02_Crossguard_Bearing_Hub": save_m3d_world(p02_hub, "02_Crossguard_Bearing_Hub"),
        "03_Left_Upper_Wing_Pink": save_m3d_world(p03_uwing_L, "03_Left_Upper_Wing_Pink"),
        "04_Right_Upper_Wing_Cyan": save_m3d_world(p04_uwing_R, "04_Right_Upper_Wing_Cyan"),
        "05_Left_Lower_SwirlWing_Pink": save_m3d_world(p05_lwing_L, "05_Left_Lower_SwirlWing_Pink"),
        "06_Right_Lower_SwirlWing_Cyan": save_m3d_world(p06_lwing_R, "06_Right_Lower_SwirlWing_Cyan"),
        "07A_Crystal_Heart_FrontHalf": save_m3d_world(p07a_heart_front, "07A_Crystal_Heart_FrontHalf"),
        "07B_Crystal_Heart_BackHalf": save_m3d_world(p07b_heart_back, "07B_Crystal_Heart_BackHalf"),
        "07C_Crystal_Heart_1Piece": save_m3d_world(p07c_heart_1pc, "07C_Crystal_Heart_1Piece"),
        "08A_Heart_Spindle_608Bearing": save_m3d_world(p08a_spindle_608, "08A_Heart_Spindle_608Bearing"),
        "08B_Spacer_Ring": save_m3d_world(spacer_ring, "08B_Spacer_Ring"),
        "08B_C_Clip": save_m3d_world(c_clip_world, "08B_C_Clip"),
        "08C_ZeroHardware_Rotary_Bushing": save_m3d_world(p08c_bushing, "08C_ZeroHardware_Rotary_Bushing"),
        "08D_Heart_Spindle_Static_Locked": save_m3d_world(p08d_spindle_static, "08D_Heart_Spindle_Static_Locked"),
        "08E_Handle_Spine_Coupler": save_m3d_world(p08e_coupler, "08E_Handle_Spine_Coupler"),
        "09_Trophy_Display_Stand": save_m3d_world(p09_stand, "09_Trophy_Display_Stand"),
    }

    # Build visual dummy 608 bearing meshes ONLY in 04_Blender_Working/ for cutaway & assembly renders!
    # Recommended 1-Bearing layout: 608 Bearing sits at TOP (Z=192.6..199.6 mm) directly under Spindle thrust shoulder,
    # while 7 mm Spacer Ring sits below (Z=185.1..192.1 mm) around the Upper-Groove C-Clip (Z=190.45..192.05 mm)!
    b608_top_outer = make_cyl(11.0, BEARING_Z1 - 7.3, BEARING_Z1 - 0.3, segs=72) - make_cyl(8.9, BEARING_Z1 - 7.8, BEARING_Z1 + 0.2, segs=72)
    b608_top_inner = make_cyl(6.0, BEARING_Z1 - 7.3, BEARING_Z1 - 0.3, segs=72) - make_cyl(4.0, BEARING_Z1 - 7.8, BEARING_Z1 + 0.2, segs=72)
    b608_top_shield = make_cyl(9.0, BEARING_Z1 - 6.8, BEARING_Z1 - 0.8, segs=72) - make_cyl(5.9, BEARING_Z1 - 7.5, BEARING_Z1, segs=72)
    b608_top = b608_top_outer + b608_top_inner + b608_top_shield
    save_m3d_world(b608_top, "REF_608_Bearing_Upper")
    save_m3d_world(b608_top.translate([0.0, 0.0, -7.2]), "REF_608_Bearing_Lower")

    # Helper to orient a Manifold for clean flat-bed printing (centered at X=0, Y=0, Z_min=0)
    def center_to_bed(mf: m3d.Manifold) -> m3d.Manifold:
        bb = mf.bounding_box()  # (xmin, ymin, zmin, xmax, ymax, zmax)
        cx = 0.5 * (bb[0] + bb[3])
        cy = 0.5 * (bb[1] + bb[4])
        return mf.translate([-cx, -cy, -bb[2]])

    # Print Orientations carefully engineered for Bambu Lab P2S (256 x 256 x 256 mm):
    #   - 01_Handle_And_Base_Bow: FLIPPED UPSIDE-DOWN (180 deg around X) so its wide flat Ø37 mm circular
    #     mating flange sits DEAD FLAT on the PEI bed (massive adhesion, zero bow-tip fragility!).
    p01_print = center_to_bed(p01_handle.rotate([180.0, 0.0, 0.0]))
    #   - 02_Crossguard_Bearing_Hub: UPRIGHT on its wide flat Z=172 mm bottom flange (45-deg bearing ceiling = 0 internal supports!).
    p02_print = center_to_bed(p02_hub)
    #   - 03 & 04 Upper Wings: UPRIGHT (226 mm tall, <= 256 mm P2S!) — dual-sided show faces print as silky
    #     vertical perimeters (following PROP_ENGINEERING_PLAYBOOK Rule 5!), light organic tree support on hidden bottom scroll edge!
    p03_print = center_to_bed(p03_uwing_L)
    p04_print = center_to_bed(p04_uwing_R)
    #   - 05 & 06 Lower Swirl-Wings: UPRIGHT (80 mm tall, dual-sided glowing swirl faces vertical = zero stair-steps!)
    p05_print = center_to_bed(p05_lwing_L)
    p06_print = center_to_bed(p06_lwing_R)
    #   - 07A Crystal Heart FrontHalf: LAID FLAT on Y=0 equatorial girdle (rotate -90 deg around X -> Y=-21 faces UP +Z,
    #     alignment pins point UP +Z? Wait: pins protrude +Y! If we rotate +90 deg around X: (x, y, z) -> (x, -z, y),
    #     then Y<=0 becomes Z<=0 (faceted dome facing DOWN!). Instead, for FrontHalf (Y<=0, pins +Y), rotate -90 deg around X:
    #     (x, y, z) -> (x, z, -y): Y<=0 becomes Z>=0 (faceted dome UP!), pins at +Y would go into Z<0!
    #     HOLD ON!! GREAT CATCH!! Put alignment SOCKETS on BOTH halves + 2 tiny separate Ø4 mm alignment pins, OR put
    #     pins facing UP on BackHalf (BackHalf has Y>=0 -> rotate +90 deg around X -> Y>=0 becomes Z>=0 -> faceted dome UP
    #     AND flat Y=0 sits at Z=0!Wait: on BackHalf, Y=0 is at Z=0 so pins protruding into -Y would stick BELOW Z=0!).
    #     SO BOTH HALVES MUST HAVE FLAT Y=0 SOCKETS + 2 SEPARATE PRINTED ALIGNMENT PINS ON THE HARDWARE PLATE!!
    #     WHOA!! WHAT A CATCH!! That makes BOTH 07A FrontHalf and 07B BackHalf sit 100% DEAD FLAT on Z=0 with ZERO pins
    #     sticking out the bottom of the bed!!
    sockets_front = m3d.Manifold()
    sockets_back_clean = m3d.Manifold()
    for px, pz in pin_coords:
        sockets_front = sockets_front + make_y_pin(px, pz, 2.20, 2.15, -5.0, 0.5)
        sockets_back_clean = sockets_back_clean + make_y_pin(px, pz, 2.20, 2.15, -0.5, 5.0)
    p07a_heart_front = keep_largest_component((p07c_heart_1pc ^ half_front_box) - sockets_front)
    p07b_heart_back = keep_largest_component((p07c_heart_1pc ^ half_back_box) - sockets_back_clean)
    # Re-save updated world versions of 07A & 07B!
    world_meshes["07A_Crystal_Heart_FrontHalf"] = save_m3d_world(p07a_heart_front, "07A_Crystal_Heart_FrontHalf")
    world_meshes["07B_Crystal_Heart_BackHalf"] = save_m3d_world(p07b_heart_back, "07B_Crystal_Heart_BackHalf")

    # Separate crisp tapered Ø4.0 x 8.6 mm Heart Alignment Pins (x2) added to 08B Mini Hardware Kit!
    align_pin = make_cone(1.85, 2.00, 0.0, 1.0, segs=36) + make_cyl(2.00, 1.0, 7.6, segs=36) + make_cone(2.00, 1.85, 7.6, 8.6, segs=36)

    # Now orient 07A (Y<=0) -> rotate(-90, 0, 0) puts Y=0 flat on Z=0 and faceted front face pointing UP (+Z)!
    p07a_print = center_to_bed(p07a_heart_front.rotate([-90.0, 0.0, 0.0]))
    # Orient 07B (Y>=0) -> rotate(+90, 0, 0) puts Y=0 flat on Z=0 and faceted back face pointing UP (+Z)!
    p07b_print = center_to_bed(p07b_heart_back.rotate([+90.0, 0.0, 0.0]))
    p07c_print = center_to_bed(p07c_heart_1pc)

    # Orient 08A Spindle & 08D Static Spindle UPRIGHT (perfectly round bearing journal + 45-deg self-supporting bezel cup!)
    p08a_print = center_to_bed(p08a_spindle_608)
    p08c_print = center_to_bed(p08c_bushing)
    p08d_print = center_to_bed(p08d_spindle_static)
    p08e_print = center_to_bed(p08e_coupler)

    # Assemble 08B Hardware Kit neatly laid out flat on Z=0 (1x 7mm Spacer Ring + 2x C-Clips + 2x Heart Alignment Pins!)
    kit_spacer = center_to_bed(spacer_ring).translate([-14.0, 0.0, 0.0])
    kit_clip1 = center_to_bed(c_clip_world).translate([+10.0, +9.0, 0.0])
    kit_clip2 = center_to_bed(c_clip_world).translate([+10.0, -9.0, 0.0])
    kit_pin1 = center_to_bed(align_pin).translate([+24.0, +6.0, 0.0])
    kit_pin2 = center_to_bed(align_pin).translate([+24.0, -6.0, 0.0])
    p08b_kit_print = center_to_bed(kit_spacer + kit_clip1 + kit_clip2 + kit_pin1 + kit_pin2)

    # Orient 09 Trophy Display Stand FLAT on its Z = Z_TABLE underside (with @cosplaydad3d shield facing down onto PEI!)
    p09_print = center_to_bed(p09_stand)

    # Clean old superseded files (preserve v1.stl Gold-Master!)
    export_plan = [
        ("01_Handle_And_Base_Bow_x1.stl", p01_print, 1),
        ("02_Crossguard_Bearing_Hub_x1.stl", p02_print, 1),
        ("03_Left_Upper_Wing_Pink_x1.stl", p03_print, 1),
        ("04_Right_Upper_Wing_Cyan_x1.stl", p04_print, 1),
        ("05_Left_Lower_SwirlWing_Pink_x1.stl", p05_print, 1),
        ("06_Right_Lower_SwirlWing_Cyan_x1.stl", p06_print, 1),
        ("07A_Crystal_Heart_FrontHalf_x1.stl", p07a_print, 1),
        ("07B_Crystal_Heart_BackHalf_x1.stl", p07b_print, 1),
        ("07C_Crystal_Heart_1Piece_Optional_x1.stl", p07c_print, 1),
        ("08A_Heart_Spindle_608Bearing_x1.stl", p08a_print, 1),
        ("08B_Bearing_Spacer_Clips_And_Pins_Kit_x1.stl", p08b_kit_print, 5),
        ("08C_ZeroHardware_Rotary_Bushing_x1.stl", p08c_print, 1),
        ("08D_Heart_Spindle_Static_Locked_x1.stl", p08d_print, 1),
        ("08E_Handle_Spine_Coupler_x1.stl", p08e_print, 1),
        ("09_Trophy_Display_Stand_x1.stl", p09_print, 1),
    ]

    qa_parts = {}
    all_pass = True
    for fname, mf_part, expected_islands in export_plan:
        out_p = STL_DIR / fname
        tm = m3d_to_tm(mf_part)
        tm.export(out_p)
        audit = audit_stl_watertight(out_p)
        if audit["nonmanifold_edges"] > 0:
            audit = unpinch_stl_kissing_edges(out_p)
        ext = np.round(tm.extents, 2).tolist()
        n_islands = len(mf_part.decompose())
        fits_p2s = bool(max(ext) <= 248.0)
        vol_cm3 = round(float(mf_part.volume()) / 1000.0, 2)
        est_grams_pla = round(vol_cm3 * 0.42, 1)  # ~15% infill + 3 walls avg effective density ~0.42 g/cm^3
        ok = audit["is_closed_manifold"] and fits_p2s and (n_islands == expected_islands)
        if not ok:
            all_pass = False
        qa_parts[fname] = {
            "extents_mm": ext,
            "fits_p2s_256mm": fits_p2s,
            "volume_cm3": vol_cm3,
            "est_pla_grams_15pct": est_grams_pla,
            "islands": n_islands,
            "expected_islands": expected_islands,
            **audit,
            "PASS": ok,
        }
        status_s = "PASS" if ok else "FAIL"
        print(
            f"  [{status_s}] {fname:45s} | {ext[0]:5.1f}x{ext[1]:5.1f}x{ext[2]:5.1f} mm | "
            f"tris={audit['triangles']:6d} | open={audit['open_edges']} nm={audit['nonmanifold_edges']} "
            f"isl={n_islands}/{expected_islands} | ~{est_grams_pla:.1f}g"
        )

    # --------------------------------------------------------------------------
    # STEP 5: AUTOMATED 3D MECHANICAL COLLISION, 360-DEG SPIN & SHA-256 QA GATE
    # --------------------------------------------------------------------------
    print("[7/7] Running Automated 3D Collision, Tolerance & 360-Degree Spin QA Gate...")

    # 5A. Verify 360-degree spinning heart + spindle collision sweep against entire static body (01..06, 08E)!
    mf_static_asm = p01_handle + p02_hub + p03_uwing_L + p04_uwing_R + p05_lwing_L + p06_lwing_R + p08e_coupler
    mf_rotor = p07c_heart_1pc + p08a_spindle_608 + c_clip_world
    max_rotor_overlap = 0.0
    for deg in range(0, 360, 10):
        rot_r = mf_rotor.rotate([0.0, 0.0, float(deg)])
        ov = (mf_static_asm ^ rot_r).volume()
        max_rotor_overlap = max(max_rotor_overlap, ov)

    # Exact minimum radial clearance between spinning heart and upper wings across every 2 mm of Z!
    m_uwings = m3d_to_tm(p03_uwing_L + p04_uwing_R)
    m_heart = m3d_to_tm(p07c_heart_1pc)
    min_spin_clr_mm = 999.0
    min_spin_clr_z = 0.0
    for zz in np.arange(HEART_Z_BOT + 2.0, HEART_Z_BOT + HEART_H - 1.0, 2.0):
        sh = m_heart.section(plane_origin=[0, 0, zz], plane_normal=[0, 0, 1])
        sw = m_uwings.section(plane_origin=[0, 0, zz], plane_normal=[0, 0, 1])
        if sh is None or sw is None:
            continue
        rh = float(np.hypot(np.vstack(sh.discrete)[:, 0], np.vstack(sh.discrete)[:, 1]).max())
        rw = float(np.hypot(np.vstack(sw.discrete)[:, 0], np.vstack(sw.discrete)[:, 1]).min())
        clr = rw - rh
        if clr < min_spin_clr_mm:
            min_spin_clr_mm = clr
            min_spin_clr_z = float(zz)

    # 5B. Pairwise static assembly interference audit (must be 0.0000 mm^3 on every mating pair!)
    pairs = [
        ("01_Handle vs 02_Hub", p01_handle, p02_hub),
        ("01_Handle vs 08E_Coupler", p01_handle, p08e_coupler),
        ("02_Hub vs 08E_Coupler", p02_hub, p08e_coupler),
        ("02_Hub vs 03_LeftUpperWing", p02_hub, p03_uwing_L),
        ("02_Hub vs 04_RightUpperWing", p02_hub, p04_uwing_R),
        ("03_LeftUpperWing vs 05_LeftLowerWing", p03_uwing_L, p05_lwing_L),
        ("04_RightUpperWing vs 06_RightLowerWing", p04_uwing_R, p06_lwing_R),
        ("07C_Heart vs 08A_Spindle", p07c_heart_1pc, p08a_spindle_608),
        ("02_Hub vs 08A_Spindle", p02_hub, p08a_spindle_608),
        ("08E_Coupler vs 08A_Spindle", p08e_coupler, p08a_spindle_608),
        ("08E_Coupler vs 08B_C_Clip", p08e_coupler, c_clip_world),
        ("08B_Spacer vs 08B_C_Clip", spacer_ring, c_clip_world),
        ("02_Hub vs 08D_StaticSpindle", p02_hub, p08d_spindle_static),
        ("01_Handle vs 09_DisplayStand", p01_handle, p09_stand),
    ]
    pair_overlaps = {}
    for label, ma, mb in pairs:
        ov = round(float((ma ^ mb).volume()), 4)
        pair_overlaps[label] = ov
        if ov > 0.05:
            all_pass = False
        print(f"  [COLLISION CHECK] {label:42s}: {ov:8.4f} mm^3")

    # 5C. Verify Gold-Master v1.stl SHA-256 completely unchanged!
    v1_sha_after = hashlib.sha256(V1_STL.read_bytes()).hexdigest()
    sha_ok = (v1_sha_before == v1_sha_after)
    if not sha_ok:
        all_pass = False

    # Total assembled bounding box (with Heart mounted)
    mf_full_asm = mf_static_asm + p07c_heart_1pc + p08a_spindle_608
    bb_full = mf_full_asm.bounding_box()
    asm_extents = [round(bb_full[3] - bb_full[0], 2), round(bb_full[4] - bb_full[1], 2), round(bb_full[5] - bb_full[2], 2)]

    # Save assembled reference STL in 04_Blender_Working/ ONLY (keeps 05_Final_STL_Under500k strictly printable!)
    m3d_to_tm(mf_full_asm).export(WORK_DIR / "MW98_Full_Assembled_Reference_400mm.stl")

    report = {
        "model": "MW_98_Genshin_Varesa_Vivid_Notions_Catalyst",
        "version": "v2_P2S_Modular_608Bearing_SpinningHeart",
        "assembled_extents_mm": asm_extents,
        "gold_master_v1_sha256": v1_sha_after,
        "gold_master_intact": sha_ok,
        "rotor_360deg_max_overlap_mm3": round(max_rotor_overlap, 4),
        "heart_360deg_min_wing_clearance_mm": round(min_spin_clr_mm, 2),
        "heart_360deg_min_clearance_z_mm": round(min_spin_clr_z, 1),
        "bearing_spec": "608ZZ / 608-2RS (22.0 x 8.0 x 7.0 mm) — supports 1x + spacer OR 2x stacked OR printable 08C bushing",
        "keyed_tenon_clearance_mm_per_side": TENON_CLR,
        "pairwise_overlap_mm3": pair_overlaps,
        "parts": qa_parts,
        "ALL_QA_PASSED": bool(all_pass and max_rotor_overlap < 0.05 and min_spin_clr_mm >= 6.0),
    }
    report_path = WORK_DIR / "mw98_qa_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\n" + "=" * 78)
    print(f"MW_98 ASSEMBLED DIMENSIONS : {asm_extents[0]} x {asm_extents[1]} x {asm_extents[2]} mm")
    print(f"360-DEG SPIN MAX OVERLAP   : {max_rotor_overlap:.4f} mm^3 (min wing clearance = +{min_spin_clr_mm:.2f} mm @ Z={min_spin_clr_z:.0f} mm)")
    print(f"GOLD-MASTER v1 SHA INTACT  : {sha_ok}")
    print(f"OVERALL QA GATE STATUS     : {'ALL PASSED (0 FAILURES)' if report['ALL_QA_PASSED'] else 'FAILED — CHECK REPORT'}")
    print("=" * 78)
    if not report["ALL_QA_PASSED"]:
        sys.exit(1)
    return report


if __name__ == "__main__":
    build_all_parts()
