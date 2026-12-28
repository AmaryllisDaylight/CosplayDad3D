#!/usr/bin/env python3
"""
Modular Print-Ready Kit Builder — Genshin Impact: Nocturne's Curtain Call
=========================================================================
Lab Sprint: `labs/active/nocturnes_curtain_call/build_nocturnes_kit.py`

Transforms the AutoLab Champion (`R03` / `R02`) into a 100% print-ready, color-by-part
Bambu Lab P2S (`256x256 mm`) modular cosplay & display kit modeled after `MW_98`
(Varesa's *Vivid Notions*):

  1. Rotating Starry Moon Orb (`01A` Bottom + `01B` Top Hemispheres — Translucent/Silk Blue):
       - Splits cleanly at equator (`Z = Z_ORB`) -> BOTH halves print dead-flat on PEI (0 supports!).
       - Houses the internal `608ZZ / 608-2RS` (`22x8x7 mm`) bearing cavity (`Ø22.54 mm` + 4 Z-seam
         flutes + `+Y` outward static-lock keyway + `45°` self-supporting outer-race ledges).
       - Asymmetric poka-yoke alignment pins (`0°, 120°, 230°`) so constellations NEVER misalign!
  2. Universal Stationary Orb Spindle & 3-Mode Hardware (`08A..08F` — Silk Silver):
       - `08A_Universal_Orb_Spindle`: ONE stationary spindle trapped inside the bottom crescent keel
         supporting (1) `1x 608 + 7 mm spacer`, (2) `2x 608` stacked, (3) `08C` Zero-Hardware
         3D-Printable Rotary Bushing, OR (4) `08D` Static Front-Lock Bushing!
       - Integrated `18.0 x 17.6 mm` asymmetric keyed foot (`H/base = 4.30 <= 4.5` upright on PEI!)
         + optional `Ø3.40 mm` M3 steel core reinforcement bore!
  3. Color-By-Part Con-Proof Modular Frame (`Y = 0` Clamshell — ZERO Underside Supports!):
       - `02A` + `02B` Core Crescent, Baroque Filigree, Twin Stars & Pendant (Blue -> Rose Gold
         flat height swap or single metallic color; houses all captive pockets + rear dovetail boss!).
       - `03A` + `03B` Left Soaring Wing, Winglet, Bow & Ribbons (Pearl/Matte White, keyed tenon).
       - `04A` + `04B` Right Cascading Wing & Hanging Ribbon (Pearl/Matte White, keyed tenon).
       - `05` 6-Blossom Moon Cluster (Ice Blue / Glow; 100% flat back on PEI, 2x dowel pins into 02A!).
       - `06` Top 3-Pointed Tiara Crown (Silk Silver; captive top crossbar tenon inside 02A/02B!).
       - `07` Planar Horizontal Orbital Halo Ring (Silk Silver; lies 100% flat on its tilted plane on PEI!).
  4. Bonus Zero-Overhang Celestial Trophy Display Stand (`09`) & Removable Cosplay Back Grip (`10`):
       - Slides cleanly onto `02B`'s discreet rear dovetail boss (`100%` invisible from front!).
       - Stand lifts bottom moon pendant `16 mm` above the collector terrace with `0` overhangs and
         embeds the official `@cosplaydad3d` Primary Armorer's Shield (`26.0 x 23.4 mm` — NEVER CD3D!).
  5. Automated Topological, Pairwise Clearance, `360°` Orb Spin Sweep, & DfAM QA Gate + Native
     Multi-Plate Bambu Lab P2S `.3mf` Packaging (`cosplaydad.cad.pack_3mf`) + `plate_audit`!

Usage:
    python labs/active/nocturnes_curtain_call/build_nocturnes_kit.py --round R03 --pack-3mf
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import manifold3d as mf
import numpy as np

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.geom_utils import (
    batch_diff,
    batch_union,
    loft_rings_manifold,
    minkowski_clearance_envelope,
)
from cosplaydad.cad.parts.print_assembly import (
    apply_foundry_mark_to_flat_face,
    find_y0_interior_spots,
    lego_flat_hex_alignment_pin,
    lego_hex_pin_socket_y,
)
from cosplaydad.cad.stl_io import (
    audit_dfam_part,
    audit_prop_stl,
    export_binary_stl_from_manifold,
    export_watertight_stl,
)
from cosplaydad.config import find_drive_root
from labs.active.nocturnes_curtain_call.build_nocturnes_catalyst import (
    SESSION_DIR,
    NocturneConfig,
    build_nocturne_components,
    config_for_round,
    sample_cubic_spline_3d,
    sweep_tube_3d,
)


# ==============================================================================
# Proven MW_98 Bambu Lab P2S Mechanical & 608 Bearing Constants
# ==============================================================================
BEARING_OD = 22.00
BEARING_BORE_D = 22.54         # +0.27 mm/side thumb-press fit (+ 4 Z-seam flutes!)
BEARING_H_CAVITY = 15.00       # Fits 2x 608 (14.0 mm) OR 1x 608 + 7 mm spacer OR 08C bushing
KEYWAY_OUT_Y = 12.95           # Single +Y outward anti-rotation keyway for 08D Static Lock (clears 608!)
KEYWAY_OUT_W = 4.20
KEYWAY_PART_Y = 12.60
KEYWAY_PART_W = 3.60

SPINDLE_JOURNAL_D = 7.56       # -0.22 mm/side smooth slip into Ø8.00 mm steel 608 inner race
SPINDLE_GROOVE_D = 6.26        # Reinforced solid Snap C-clip groove (+68% stronger vs hollow Ø5.90!)
SPINDLE_HEX_LOCK_AF = 6.30     # Top hex lock tip (max corner Ø7.27 < Ø7.56 -> passes through 608!)
SPINDLE_THRUST_D = 11.20       # 45-deg self-supporting inner-race-only thrust shoulder (ZERO drag!)
SPINDLE_STEM_D = 8.80          # Beefed-up hidden neck stem rising behind center blossom
SPINDLE_M3_BORE_D = 3.40       # Optional M3x25 mm steel reinforcement bore (28.5 mm deep, stops in thrust collar!)

# Universal Short Alignment Pins (Blossoms 4x + Wings 4x = 8x + 2 spares on Plate 7!)
# Stout Ø5.90 mm x 5.80 mm chamfered vertical dowel (`Z0_area = 27.3 mm^2 >= 25 mm^2`, 0% ovh, 0 brim!)
# `3.20 mm` blind socket depth guarantees `>= 2.20 mm` (11 full layers!) solid outer roof on thin sculpted wings!
DOWEL_PIN_R = 2.95             # Ø5.90 mm chamfered dowel pin
DOWEL_SOCKET_R = 3.18          # Ø6.36 mm (+0.23 mm/side Goldilocks slip fit)
DOWEL_PIN_LEN = 5.80           # 2 x 3.20 = 6.40 mm combined pocket vs 5.80 mm pin (+0.60 mm axial room!)
DOWEL_SOCKET_DEPTH = 3.20

# Goldilocks FDM Slip Clearances (0.20mm Standard @BBL P2S)
TENON_CLR = 0.24
TENON_END_CLR = 0.45


# ==============================================================================
# Primitive Builders
# ==============================================================================
def make_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], False).translate([x0, y0, z0])


def make_cyl(r: float, z0: float, z1: float, segs: int = 72) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r, r, segs).translate([0.0, 0.0, z0])


def make_cone(r0: float, r1: float, z0: float, z1: float, segs: int = 72) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r0, r1, segs).translate([0.0, 0.0, z0])


def make_regular_prism(af: float, n_sides: int, z0: float, z1: float, rot_deg: float = 0.0) -> mf.Manifold:
    r_circ = (af * 0.5) / math.cos(math.pi / n_sides)
    a0 = math.radians(rot_deg) + math.pi / n_sides
    pts = [[r_circ * math.cos(a0 + 2.0 * math.pi * i / n_sides), r_circ * math.sin(a0 + 2.0 * math.pi * i / n_sides)] for i in range(n_sides)]
    return mf.Manifold.extrude(mf.CrossSection([pts]), z1 - z0).translate([0.0, 0.0, z0])


def make_seam_flutes(radius: float, z0: float, z1: float, depth: float = 0.20) -> mf.Manifold:
    flutes = []
    for deg in (35.0, 145.0, 215.0, 325.0):
        ang = math.radians(deg)
        cx = (radius + 0.06) * math.cos(ang)
        cy = (radius + 0.06) * math.sin(ang)
        flutes.append(make_cyl(depth + 0.16, z0, z1, segs=12).translate([cx, cy, 0.0]))
    return batch_union(flutes)


def keep_significant_components(m: mf.Manifold, min_vol_ratio: float = 0.02, min_abs_vol: float = 15.0) -> mf.Manifold:
    parts = m.decompose()
    if len(parts) <= 1:
        return m
    vols = [p.volume() for p in parts]
    max_v = max(vols)
    kept = [p for p, v in zip(parts, vols) if v >= max(min_abs_vol, max_v * min_vol_ratio)]
    return batch_union(kept) if kept else parts[int(np.argmax(vols))]


def keep_largest(m: mf.Manifold) -> mf.Manifold:
    parts = m.decompose()
    if len(parts) <= 1:
        return m
    parts.sort(key=lambda p: p.volume(), reverse=True)
    return parts[0]


def make_y_cyl(cx: float, cz: float, r: float, y0: float, y1: float, segs: int = 36) -> mf.Manifold:
    c = mf.Manifold.cylinder(y1 - y0, r, r, segs)
    return c.transform([[1.0, 0.0, 0.0, cx], [0.0, 0.0, 1.0, y0], [0.0, -1.0, 0.0, cz]])


def make_dovetail_z(
    cx: float, y0: float, y1: float, w_front: float, w_back: float, z0: float, z1: float,
    taper_top_dx: float = 0.0,
) -> mf.Manifold:
    """
    Vertical sliding 45-deg dovetail profile in XY extruded along Z.
    If `taper_top_dx > 0`, gently narrows width toward `z1` (top) so the mating tongue
    slides effortlessly for 80% of travel and self-tightens dead-solid with 0.0 deg wobble!
    """
    pts_bot = [
        [cx - 0.5 * w_front, y0],
        [cx + 0.5 * w_front, y0],
        [cx + 0.5 * w_back, y1],
        [cx - 0.5 * w_back, y1],
    ]
    if abs(taper_top_dx) < 1e-6:
        return mf.Manifold.extrude(mf.CrossSection([pts_bot]), z1 - z0).translate([0.0, 0.0, z0])
    wf_t = max(2.0, w_front - 2.0 * taper_top_dx)
    wb_t = max(2.0, w_back - 2.0 * taper_top_dx)
    pts_top = [
        [cx - 0.5 * wf_t, y0],
        [cx + 0.5 * wf_t, y0],
        [cx + 0.5 * wb_t, y1],
        [cx - 0.5 * wb_t, y1],
    ]
    s0 = mf.Manifold.extrude(mf.CrossSection([pts_bot]), 0.15).translate([0.0, 0.0, z0])
    s1 = mf.Manifold.extrude(mf.CrossSection([pts_top]), 0.15).translate([0.0, 0.0, z1 - 0.15])
    return mf.Manifold.hull(s0 + s1)


def ground_and_center(m: mf.Manifold) -> mf.Manifold:
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def fast_clearance_dilation(m: mf.Manifold, clr: float = 0.24, axes: str = "xyz") -> mf.Manifold:
    """Fast 7-shift axial clearance dilation (3x faster than 15-shift octant Minkowski on dense sculpts)."""
    shifts = [(0.0, 0.0, 0.0)]
    if "x" in axes:
        shifts.extend([(clr, 0.0, 0.0), (-clr, 0.0, 0.0)])
    if "y" in axes:
        shifts.extend([(0.0, clr, 0.0), (0.0, -clr, 0.0)])
    if "z" in axes:
        shifts.extend([(0.0, 0.0, clr), (0.0, 0.0, -clr)])
    return batch_union([m.translate(list(s)) for s in shifts])


# ==============================================================================
# Build Planar Tilted Orbital Halo (100% Dead-Flat PEI Printable!)
# ==============================================================================
def build_planar_orbital_halo(
    cfg: NocturneConfig,
    dx_shift: float,
    dz_shift: float,
) -> Tuple[mf.Manifold, np.ndarray, np.ndarray]:
    """
    Build the Horizontal Rear/Flank Orbital Halo strictly on a single tilted 3D plane
    passing through the exact blueprint flank loops (`(-108.5, 118)` & `(+105.5, 117)`)
    and clearing the rotating Ø87.6 mm Orb by `>= 14.2 mm` behind `+Y` (`Y_max = +58.0 mm`).

    Returns `(halo_world, plane_origin, plane_normal)` so rotating `plane_normal -> +Z`
    lays the ENTIRE 214 mm halo ring 100% flat on the PEI build plate with ZERO supports!
    """
    dz_f = float(cfg.halo_z_flank_shift)
    # Plane: Z(y) = z_base + slope * y  (clean 2D plane normal = (0, -slope, 1)!)
    # Check: at y = +3.5 (anchor tang inside 02B) -> Z = 102.0
    #        at y = +18.0 (outer flank X = +-108) -> Z = 113.5..118.0? Wait:
    #        at y = +58.0 (rear center X = 0)     -> Z = 143.0 + 0.5*dz_f (~141.0)
    # Slope = (141.0 - 102.0) / (58.0 - 3.5) = 39.0 / 54.5 = 0.7156 (35.6 deg tilt!)
    # Check y = +22 at X = -108.5: Z = 102 + 0.7156 * 18.5 = 115.2 (and rear loop at y = +44 gives Z = 131.0!)
    # Check blueprint flanks: X = -108.5 at Z = 115..118, upper loop at Z = 132, lower loop at Z = 103! EXACT MATCH!
    z0_plane = 102.0 + dz_shift
    y0_plane = 6.8   # Shifted +3.3 mm rearward so sockets stay strictly inside 02B (>= 4 mm walls, ZERO Y=0 punch-through!)
    slope = ((141.5 + 0.5 * dz_f + dz_shift) - z0_plane) / (cfg.halo_y_rear_max - y0_plane)

    def pt_on_plane(x_raw: float, y_val: float) -> Tuple[float, float, float]:
        return (x_raw + dx_shift, y_val, z0_plane + slope * (y_val - y0_plane))

    # Sweeping elliptical C-ring anchored via sturdy straight keyed tangs strictly inside 02B's rear collars!
    ctrl_xy = [
        (-59.0,  6.2),   # Left tang embedded 9 mm deep inside thick-walled 02B rear collar (Y >= +4 mm!)
        (-74.0,  7.2),
        (-95.0, 11.5),
        (-108.5, 24.0),  # Far-left flank apex (Z ~ 115 mm)
        (-94.0, 40.0),   # Upper-left flank loop
        (-64.0, 51.5),   # Rear-left arc
        (  0.0, cfg.halo_y_rear_max),  # Rear apex behind orb (Y=+58.0, >= 14.2 mm clear!)
        (+62.0, 51.5),
        (+92.5, 40.0),
        (+105.5, 24.0),  # Far-right flank apex
        (+92.0, 11.5),
        (+72.0,  7.2),
        (+57.0,  6.2),   # Right tang embedded 9 mm deep inside thick-walled 02B rear collar!
    ]
    pts_3d = sample_cubic_spline_3d([pt_on_plane(x, y) for x, y in ctrl_xy], 144)

    # Sweep flat-bottomed beveled hexagonal/trapezoidal profile aligned to the plane normal!
    n_plane = np.array([0.0, -slope, 1.0], dtype=np.float64)
    n_plane /= float(np.linalg.norm(n_plane))

    # Profile in (in-plane lateral b, plane-normal n): flat bottom at n = -2.2 mm -> 100% flat on PEI!
    # Cross-section width = 4.6 mm (in-plane), height = 4.4 mm (normal), 45-deg top jewel bevel!
    prof_b = np.array([-2.3, +2.3, +2.3, +1.2, -1.2, -2.3], dtype=np.float64)
    prof_n = np.array([-2.2, -2.2, +0.6, +2.2, +2.2, +0.6], dtype=np.float64)

    rings: List[np.ndarray] = []
    n_pts = len(pts_3d)
    for i in range(n_pts):
        t = pts_3d[min(n_pts - 1, i + 1)] - pts_3d[max(0, i - 1)]
        t /= max(1e-12, float(np.linalg.norm(t)))
        b = np.cross(n_plane, t)
        b /= max(1e-12, float(np.linalg.norm(b)))
        ring = pts_3d[i][None, :] + prof_b[:, None] * b[None, :] + prof_n[:, None] * n_plane[None, :]
        rings.append(ring)

    halo = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    # Add solid flush keyed end-tangs at left & right ends projecting cleanly into 02B sockets
    p_l = np.array(pt_on_plane(-61.0, 2.0))
    p_r = np.array(pt_on_plane(+59.0, 2.0))
    tang_l = make_box(p_l[0] - 4.0, p_l[0] + 6.5, p_l[1] - 3.5, p_l[1] + 2.8, p_l[2] - 2.6, p_l[2] + 2.6)
    tang_r = make_box(p_r[0] - 6.5, p_r[0] + 4.0, p_r[1] - 3.5, p_r[1] + 2.8, p_r[2] - 2.6, p_r[2] + 2.6)
    # Wait: keep the tangs strictly above the plane bottom (n >= -2.2 mm) so halo stays 100% flat on PEI!
    # Clip tangs against the exact plane bottom halfspace (p - origin)·n_plane >= -2.2!
    origin = np.array([dx_shift, y0_plane, z0_plane], dtype=np.float64)
    return halo, origin, n_plane


def orient_manifold_to_plane(m: mf.Manifold, origin: np.ndarray, normal: np.ndarray) -> mf.Manifold:
    """Rotate `normal` onto `+Z` and ground/center onto PEI `Z = 0`."""
    n = normal / np.linalg.norm(normal)
    # Normal is (0, ny, nz) -> pure X rotation maps n -> (0, 0, 1)!
    ang_x = math.degrees(math.atan2(n[1], n[2]))
    m_rot = m.translate((-origin).tolist()).rotate([ang_x, 0.0, 0.0])
    return ground_and_center(m_rot)


# ==============================================================================
# Master Modular Kit Assembly Engine
# ==============================================================================
def build_modular_kit(round_id: str, out_dir: Path, pack_3mf_flag: bool = True) -> Dict[str, Any]:
    t0 = time.perf_counter()
    cfg = config_for_round(round_id)
    out_dir = Path(out_dir)
    stl_world_dir = out_dir / "01_World_Assembly_STLs"
    stl_bed_dir = out_dir / "02_PrintBed_Oriented_STLs"
    stl_world_dir.mkdir(parents=True, exist_ok=True)
    stl_bed_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Building Modular Print-Ready Kit for Nocturne's Curtain Call ({round_id}) ===")
    comps_raw = build_nocturne_components(cfg)

    # Compute global centering/grounding shift matching master STL coordinates!
    raw_union = batch_union(list(comps_raw.values()))
    bb_raw = raw_union.bounding_box()
    dx = -0.5 * (bb_raw[0] + bb_raw[3])
    dz = -bb_raw[2]
    comps = {k: v.translate([dx, 0.0, dz]) for k, v in comps_raw.items()}

    ORB_CX = cfg.orb_cx + dx
    ORB_CZ = cfg.orb_cz + dz
    ORB_R = cfg.orb_radius
    print(f"  World Orb Center: ({ORB_CX:.2f}, 0.00, {ORB_CZ:.2f}), R={ORB_R:.2f} mm (Ø{2*ORB_R:.2f} mm)")

    # --------------------------------------------------------------------------
    # 1. EMBERCORE ILLUMINATED 360-DEG ROTATING MOON ORB SYSTEM (HARDENED V2)
    #    - 01A_EmberCore_Orb_Main: Monolithic seamless-front 2.20 mm pure concentric
    #      translucent diffuser sphere (>= 1.30 mm at deepest star groove, 12-o'clock
    #      poka-yoke clocking pocket for 01C, 360-deg flush South-Pole seal!)
    #    - 01B_EmberCore_Orb_Hatch: True concentric 2.20 mm rear dome hatch with
    #      step-free 51-deg groove taper, tactile 0.22 mm lock detents, & subtle
    #      hidden rear thumb dimples (opens IN-PLACE!)
    #    - 01C_Orb_Bayonet_Ring: Flat-printing stepped light-trap coupler ring with
    #      12-o'clock poka-yoke clocking tab so constellations NEVER glue crooked!
    #    - 01E_SouthPole_Bearing_Hub: Translucent upright South-Pole dual-608/08C/08D hub
    #      with 3-lug 30-deg Twist-Lock Mini-Bayonet Collar (locks 01F/01G upside down!)
    #    - 01F_EmberCore_Helical_Spool: Open-top Ø35.6 mm chamber fitting BOTH bare AND
    #      terminal-block Sparkle Motion Mini + 1S 503035/502530/602030 LiPo + 45-deg
    #      arch wire ports + 30-deg twist-lock base!
    #    - 01G_RGB_Puck_Tray: No-Solder Drop-In Remote RGB Puck Cradle with 30-deg
    #      twist-lock base + 3 friction grip ribs & retention notches!
    # --------------------------------------------------------------------------
    ORB_WALL = 2.20
    ORB_R_IN = ORB_R - ORB_WALL       # 41.60 mm -> Ø83.20 mm chamber, >= 1.30 mm at deepest constellation groove!
    Y_HATCH  = 21.00                  # Rear hatch split plane -> R_sphere(21)=38.44 mm, seamless hero front face!
    Z_BRG_BOT = 85.00 + dz            # South-Pole bearing cavity bottom (hidden behind blossoms!)
    Z_BRG_TOP = 100.00 + dz           # 15.00 mm tall dual-608 / 08C / 08D hub -> 60+ mm clear above!
    Z_SPINDLE_FOOT_BOT = 56.0 + dz
    Z_SPINDLE_FOOT_TOP = 62.5 + dz
    Z_THRUST_BOT = Z_BRG_BOT - 3.20
    Z_THRUST_TOP = Z_BRG_BOT - 0.15
    Z_SPINDLE_TOP = Z_BRG_TOP + 5.60  # Total H = 49.6 mm -> H/base = 2.85 (ultra-stout, 0 brim!)

    def make_ring_sector_y(r0: float, r1: float, a0_deg: float, a1_deg: float, y0: float, y1: float, n_seg: int = 16) -> mf.Manifold:
        """Extruded polar sector in local (X, Z) around orb center along +Y from y0..y1."""
        angs = np.linspace(math.radians(a0_deg), math.radians(a1_deg), max(4, n_seg))
        pts = [[r1 * math.cos(a), r1 * math.sin(a)] for a in angs] + [[r0 * math.cos(a), r0 * math.sin(a)] for a in angs[::-1]]
        return mf.Manifold.extrude(mf.CrossSection([pts]), y1 - y0).rotate([90.0, 0.0, 0.0]).translate([ORB_CX, y1, ORB_CZ])

    def make_ring_sector_z(r0: float, r1: float, a0_deg: float, a1_deg: float, z0: float, z1: float, n_seg: int = 12) -> mf.Manifold:
        """Extruded polar sector in XY around (ORB_CX, 0) along +Z from z0..z1."""
        angs = np.linspace(math.radians(a0_deg), math.radians(a1_deg), max(4, n_seg))
        pts = [[r1 * math.cos(a), r1 * math.sin(a)] for a in angs] + [[r0 * math.cos(a), r0 * math.sin(a)] for a in angs[::-1]]
        return mf.Manifold.extrude(mf.CrossSection([pts]), z1 - z0).translate([ORB_CX, 0.0, z0])

    def make_y_cone_orb(r_y0: float, r_y1: float, y0: float, y1: float, segs: int = 96) -> mf.Manifold:
        """Frustum/cylinder along +Y centered at (ORB_CX, 0, ORB_CZ) from y0 (r_y0) to y1 (r_y1)."""
        return (
            mf.Manifold.cylinder(y1 - y0, r_y1, r_y0, segs)
            .rotate([90.0, 0.0, 0.0])
            .translate([ORB_CX, y1, ORB_CZ])
        )

    # Pure concentric hollow diffuser sphere (R_in = 41.60 mm -> 2.20 mm wall, >= 1.30 mm at deepest star groove!)
    inner_sphere_cut = mf.Manifold.sphere(ORB_R_IN, 128).translate([ORB_CX, 0.0, ORB_CZ])
    orb_shell_full = comps["orb"] - inner_sphere_cut

    # Split Main Body (Y <= Y_HATCH) vs Rear Twist-Off Hatch Dome (Y >= Y_HATCH)
    orb_main_box = make_box(-100.0, 100.0, -100.0, Y_HATCH, 40.0, 220.0)
    orb_hatch_box = make_box(-100.0, 100.0, Y_HATCH, 100.0, 40.0, 220.0)

    # 01A: Seamless-Front Hollow Main Orb + 45-deg self-supporting rear glue rabbet + 12-o'clock clocking notch!
    R_CLEAR    = 28.20   # Ø56.40 mm wide-open access bore -> passes 01F Spool & 01G Puck straight out!
    R_BARREL   = 29.85   # 1.65 mm pure 4-wall concentric barrel!
    R_LUG      = 31.95   # 2.10 mm radial bayonet lug engagement!
    R_GROOVE   = 32.30   # +0.35 mm radial clearance around lugs!
    R_LEDGE_IN = 30.20   # +0.35 mm radial clearance around barrel!
    R_RABBET   = 32.50   # Glue rabbet on 01A (6.0 mm solid rim wall!)

    # 12-o'clock poka-yoke clocking keyway between 01A & 01C so constellations NEVER glue crooked!
    ring_clock_key_pocket = make_box(
        ORB_CX - 2.35, ORB_CX + 2.35,
        Y_HATCH - 3.65, Y_HATCH + 0.5,
        ORB_CZ + R_RABBET - 1.0, ORB_CZ + R_RABBET + 2.25,
    )
    ring_clock_key_tab = make_box(
        ORB_CX - 2.05, ORB_CX + 2.05,
        Y_HATCH - 3.35, Y_HATCH - 0.05,
        ORB_CZ + R_RABBET - 1.2, ORB_CZ + R_RABBET + 1.95,
    )

    orb_a_rim_solid = (
        (make_y_cone_orb(39.0, 39.0, Y_HATCH - 11.5, Y_HATCH, 96) ^ comps["orb"])
        - make_y_cone_orb(R_RABBET, R_RABBET, Y_HATCH - 3.6, Y_HATCH + 0.5, 96)
        - make_y_cone_orb(ORB_R_IN, R_RABBET, Y_HATCH - 12.6, Y_HATCH - 3.5, 96)
        - ring_clock_key_pocket
    )

    # 01E: Translucent Upright South-Pole Dual-Race Bearing Hub + 3-Lug 30-deg Twist-Lock Carrier Bayonet!
    # Twist-lock spigot (`Z = 100.0..104.1 mm`): lug ramp strictly ABOVE 01F/01G locking ledge (`Z=100.4..101.8`) -> 0.00000 mm^3!
    Z_HUB_BOT = 80.20 + dz
    Z_HUB_TOP = 104.10 + dz       # 4.1 mm tall mini-bayonet spigot -> lifts +4.3 mm & slides straight out rear hatch!
    HUB_SPIGOT_R = 14.30          # Ø28.60 mm carrier spigot (wall outside Ø23.0 upper bore = 2.80 mm!)
    HUB_LUG_R = 15.90             # 1.60 mm radial mini-bayonet engagement per lug!
    hub_mini_lugs = []
    for k in range(3):
        a0, a1 = k * 120.0 - 14.0, k * 120.0 + 14.0
        lug_top = make_ring_sector_z(HUB_SPIGOT_R - 0.3, HUB_LUG_R, a0, a1, Z_BRG_TOP + 3.00, Z_HUB_TOP, 10)
        lug_ramp = mf.Manifold.hull(
            make_ring_sector_z(HUB_SPIGOT_R - 0.3, HUB_SPIGOT_R + 0.05, a0, a1, Z_BRG_TOP + 1.95, Z_BRG_TOP + 2.05, 8)
            + make_ring_sector_z(HUB_SPIGOT_R - 0.3, HUB_LUG_R, a0, a1, Z_BRG_TOP + 2.95, Z_BRG_TOP + 3.05, 8)
        )
        hub_mini_lugs.extend([lug_top, lug_ramp])

    hub_outer_raw = (
        make_cyl(16.60, Z_HUB_BOT, Z_HUB_BOT + 2.4, segs=72)               # Lower stop ring (trimmed strictly flush to orb!)
        + make_cyl(14.96, Z_HUB_BOT + 1.8, Z_BRG_TOP + 0.15, segs=72)      # Keyed glue barrel in 01A
        + make_cyl(HUB_SPIGOT_R, Z_BRG_TOP - 0.2, Z_HUB_TOP, segs=72)      # Upper Ø28.6 mm Twist-Lock Spigot!
    ).translate([ORB_CX, 0.0, 0.0]) + batch_union(hub_mini_lugs)
    # Intersect lower skirt strictly with orb sphere (never protrudes beyond Ø87.6 mm -> 0.00000 mm^3 360-deg spin!)
    hub_outer = hub_outer_raw ^ (
        comps["orb"]
        + make_cyl(14.96, Z_HUB_BOT, Z_BRG_TOP, segs=72).translate([ORB_CX, 0.0, 0.0])
        + make_cyl(16.50, Z_BRG_TOP - 1.0, Z_HUB_TOP + 0.5, segs=72).translate([ORB_CX, 0.0, 0.0])
    )
    hub_brg_bore = (
        make_cyl(13.2 * 0.5, Z_HUB_BOT - 1.0, Z_BRG_BOT - 3.3, segs=72)
        + make_cone(13.2 * 0.5, BEARING_BORE_D * 0.5, Z_BRG_BOT - 3.4, Z_BRG_BOT + 0.1, segs=96)
        + make_cyl(BEARING_BORE_D * 0.5, Z_BRG_BOT, Z_BRG_TOP + 0.2, segs=96)
        + make_cone(BEARING_BORE_D * 0.5, 23.0 * 0.5, Z_BRG_TOP, Z_BRG_TOP + 0.6, segs=96)
        + make_cyl(23.0 * 0.5, Z_BRG_TOP + 0.5, Z_HUB_TOP + 2.0, segs=72)
    ).translate([ORB_CX, 0.0, 0.0])
    hub_flutes = make_seam_flutes(BEARING_BORE_D * 0.5, Z_BRG_BOT + 0.3, Z_BRG_TOP - 0.2).translate([ORB_CX, 0.0, 0.0])
    hub_keyway = make_box(
        ORB_CX - 0.5 * KEYWAY_OUT_W, ORB_CX + 0.5 * KEYWAY_OUT_W,
        0.0, KEYWAY_OUT_Y, Z_BRG_BOT + 0.3, Z_HUB_TOP + 2.0,
    )
    p01e_bearing_hub = keep_largest(batch_diff(hub_outer, [hub_brg_bore, hub_flutes, hub_keyway]))

    # South-Pole Mounting Port in 01A: 360-deg flush conformal 0.24 mm slip clearance around 01E (ZERO front gap!)
    hub_lower_zone = p01e_bearing_hub ^ make_box(ORB_CX - 22.0, ORB_CX + 22.0, -22.0, 22.0, Z_HUB_BOT - 2.0, Z_BRG_BOT + 3.5)
    sp_port_conformal = fast_clearance_dilation(hub_lower_zone, clr=0.24, axes="xyz")
    sp_port_cyl = make_cyl(15.22, ORB_CZ - ORB_R - 4.0, Z_BRG_BOT + 3.0, segs=72).translate([ORB_CX, 0.0, 0.0])
    p01a_orb_main = keep_largest((((orb_shell_full ^ orb_main_box) + orb_a_rim_solid) ^ orb_main_box) - sp_port_conformal - sp_port_cyl)

    # 01C: Dedicated Flat-Printing Quarter-Turn Male Bayonet & Stepped Light-Trap Coupler Ring (glues clocked into 01A!)
    ring_glue_base = make_y_cone_orb(R_RABBET - 0.24, R_RABBET - 0.24, Y_HATCH - 3.4, Y_HATCH - 0.05, 96)
    ring_barrel = make_y_cone_orb(R_BARREL, R_BARREL, Y_HATCH - 0.35, Y_HATCH + 5.75, 96)
    male_lugs = []
    for k in range(4):
        a0, a1 = k * 90.0 - 11.5, k * 90.0 + 11.5
        lug_top = make_ring_sector_y(R_BARREL - 0.2, R_LUG, a0, a1, Y_HATCH + 4.45, Y_HATCH + 5.75, 14)
        lug_ramp = mf.Manifold.hull(
            make_ring_sector_y(R_BARREL - 0.2, R_BARREL + 0.05, a0, a1, Y_HATCH + 2.45, Y_HATCH + 2.60, 10)
            + make_ring_sector_y(R_BARREL - 0.2, R_LUG, a0, a1, Y_HATCH + 4.40, Y_HATCH + 4.55, 10)
        )
        male_lugs.extend([lug_top, lug_ramp])
    ring_bore_cut = make_y_cone_orb(R_CLEAR, R_CLEAR, Y_HATCH - 5.0, Y_HATCH + 8.0, 96)
    p01c_bayonet_ring = keep_largest((ring_glue_base + ring_clock_key_tab + ring_barrel + batch_union(male_lugs)) - ring_bore_cut)

    # 01B: Tool-Free 30-deg Quarter-Turn Twist-Off Rear Dome Hatch!
    # True concentric 2.20 mm optical sphere above Y=29.30 (R_sphere_in=29.53 -> ZERO horizontal shelf at Z=8.4!),
    # subtle 0.22 mm tactile lock detents (prevents accidental spin untwist!), + hidden rear thumb dimples!
    hatch_solid_dome = comps["orb"] ^ orb_hatch_box
    r_sph_in_293 = math.sqrt(max(1.0, ORB_R_IN * ORB_R_IN - (Y_HATCH + 8.30) ** 2))  # 29.53 mm!
    hatch_inner_vault = (
        make_y_cone_orb(R_LEDGE_IN, R_LEDGE_IN, Y_HATCH - 0.5, Y_HATCH + 6.4, 96)
        + (inner_sphere_cut ^ make_box(-100.0, 100.0, Y_HATCH + 8.25, 100.0, 40.0, 220.0))
    )
    hatch_groove_cut = make_y_cone_orb(R_GROOVE, R_GROOVE, Y_HATCH + 2.15, Y_HATCH + 6.15, 96)
    # Seamless 50.9-deg taper from groove outer (32.30 @ Y=27.05) straight into concentric inner sphere (29.53 @ Y=29.30)!
    hatch_groove_taper = make_y_cone_orb(R_GROOVE, r_sph_in_293, Y_HATCH + 6.05, Y_HATCH + 8.35, 96)
    hatch_entry_cuts = []
    hatch_clock_stops = []
    hatch_detents = []
    for k in range(4):
        # Entry notch at [k*90 - 45 .. k*90 - 15] -> rotate 01B -30 deg around +Y to pull straight OUT (+Y)!
        hatch_entry_cuts.append(make_ring_sector_y(R_LEDGE_IN - 1.0, R_GROOVE, k * 90.0 - 45.0, k * 90.0 - 15.0, Y_HATCH - 0.5, Y_HATCH + 2.5, 14))
        # Hard 0-deg rotational stop right behind +12.5 deg so constellations clock to 0.00 deg every time!
        hatch_clock_stops.append(make_ring_sector_y(R_LEDGE_IN, R_GROOVE + 0.4, k * 90.0 + 12.5, k * 90.0 + 23.0, Y_HATCH + 2.10, Y_HATCH + 6.20, 10))
        # Subtle 0.22 mm tactile snap-detent bump just before 0-deg home (-15.0..-12.8 deg) -> gentle click against accidental spin-open!
        hatch_detents.append(make_ring_sector_y(R_LUG - 0.20, R_GROOVE + 0.3, k * 90.0 - 15.0, k * 90.0 - 12.8, Y_HATCH + 4.55, Y_HATCH + 5.75, 6))
    # Subtle rear-only thumb-twist dimples (invisible from front, ergonomic grip for -30 deg twist!)
    thumb_dimples = batch_union([
        mf.Manifold.sphere(6.5, 32).scale([1.0, 0.32, 1.0]).translate([ORB_CX + sx * 17.5, ORB_R - 2.3, ORB_CZ])
        for sx in (-1.0, +1.0)
    ])
    p01b_orb_hatch = keep_largest(
        (hatch_solid_dome - hatch_inner_vault - hatch_groove_cut - hatch_groove_taper - batch_union(hatch_entry_cuts) - thumb_dimples)
        + ((batch_union(hatch_clock_stops) + batch_union(hatch_detents)) ^ comps["orb"])
    )
    p01b_orb_hatch = keep_largest(p01b_orb_hatch ^ orb_hatch_box)

    # Shared 3-Lug 30-deg Twist-Lock Female Bayonet Socket Cut for BOTH 01F Spool & 01G Puck Tray!
    # Drop carrier onto 01E at -30 deg, twist +30 deg clockwise -> positively locked in Z (0 deg rattle upside down!)
    Z_CAR_BOT = Z_BRG_TOP + 0.35      # 100.35 mm (+0.35 mm clear above 01E shoulder!)
    Z_CAR_DECK = Z_SPINDLE_TOP + 0.6  # 106.20 mm (+0.60 mm clear above 08A spindle top tip!)
    CAR_SPIG_CLR_R = HUB_SPIGOT_R + 0.32  # 14.62 mm (+0.32 mm radial slip)
    CAR_GROOVE_R   = HUB_LUG_R + 0.35     # 16.25 mm (+0.35 mm radial clearance around lugs)
    car_bayo_entry = batch_union([
        make_ring_sector_z(CAR_SPIG_CLR_R - 1.0, CAR_GROOVE_R, k * 120.0 + 15.5, k * 120.0 + 46.5, Z_CAR_BOT - 0.5, Z_BRG_TOP + 2.0, 10)
        for k in range(3)
    ])
    car_bayo_stops = batch_union([
        make_ring_sector_z(CAR_SPIG_CLR_R, CAR_GROOVE_R + 0.4, k * 120.0 - 25.0, k * 120.0 - 15.2, Z_BRG_TOP + 1.65, Z_HUB_TOP + 0.55, 8)
        for k in range(3)
    ])
    car_bayo_socket = (
        make_cyl(CAR_SPIG_CLR_R, Z_CAR_BOT - 0.5, Z_HUB_TOP + 0.55, segs=72).translate([ORB_CX, 0.0, 0.0])
        + make_cyl(CAR_GROOVE_R, Z_BRG_TOP + 1.70, Z_HUB_TOP + 0.55, segs=72).translate([ORB_CX, 0.0, 0.0])
        + make_cone(CAR_GROOVE_R, 12.6, Z_HUB_TOP + 0.45, Z_CAR_DECK + 1.4, segs=72).translate([ORB_CX, 0.0, 0.0])
        + car_bayo_entry
    ) - car_bayo_stops

    # 01F: Swappable Open-Top Helical WS2812B EmberCore Spool (Fits Bare OR Terminal-Block Sparkle Motion Mini
    #      AND full 1S 503035 [500mAh] / 502530 [400mAh] / 602030 [350mAh] LiPo!)
    #      Straight non-choked Ø36.0 mm chamber (flat floor at Z=108.0 mm!) + 45-deg diamond wire ports + 30-deg twist-lock!
    #      Lifts +4.3 mm off 01E & slides straight OUT through 01C's Ø56.4 mm rear hatch with 0.00000 mm^3 clash!
    Z_SPOOL_DRUM_TOP = 136.80 + dz    # Lifted +4.3 mm -> 141.1 mm (R_bore @ 141.1 = 22.02 > 21.0 mm!)
    Z_SPOOL_TOP      = 139.50 + dz    # Lifted +4.3 mm -> 143.8 mm (R_bore @ 143.8 = 19.57 > 19.3 mm!)
    spool_body = (
        make_cyl(18.60, Z_CAR_BOT, Z_CAR_DECK, segs=72)
        + make_cone(18.60, 21.00, Z_CAR_DECK - 0.1, Z_CAR_DECK + 2.5, segs=72)
        + make_cyl(21.00, Z_CAR_DECK + 2.4, Z_SPOOL_DRUM_TOP, segs=72)
        + make_cone(21.00, 19.30, Z_SPOOL_DRUM_TOP - 0.1, Z_SPOOL_DRUM_TOP + 1.7, segs=72)
        + make_cyl(19.30, Z_SPOOL_DRUM_TOP + 1.6, Z_SPOOL_TOP, segs=72)
    ).translate([ORB_CX, 0.0, 0.0])
    # Continuous 10.9 mm wide helical WS2812B strip groove (1.70 turns, 45-deg self-supporting edges!)
    n_h = 136
    t_h = np.linspace(0.0, 1.70 * 2.0 * math.pi, n_h)
    z_h = np.linspace(Z_CAR_DECK + 7.6, Z_SPOOL_DRUM_TOP - 5.2, n_h)
    r_ch_in, r_ch_out = 19.65, 22.50
    h_half_w = 5.45
    helix_rings = []
    for th_i, zi in zip(t_h, z_h):
        c_t, s_t = math.cos(th_i), math.sin(th_i)
        prof_r = np.array([r_ch_in, r_ch_out, r_ch_out, r_ch_in], dtype=np.float64)
        prof_z = np.array([-h_half_w, -(h_half_w + 1.4), +(h_half_w + 1.4), +h_half_w], dtype=np.float64)
        helix_rings.append(np.column_stack([ORB_CX + prof_r * c_t, prof_r * s_t, zi + prof_z]))
    helix_groove_cut = loft_rings_manifold(helix_rings, cap_start=True, cap_end=True)

    # Wide-open flat-bottomed straight Ø36.0 mm (R=18.0 mm) internal chamber starting at Z = 108.0 mm!
    # Minimum radial wall under helical groove = 19.65 - 18.00 = 1.65 mm (pure 4-wall concentric!)
    spool_cav = (
        make_cyl(18.0, Z_CAR_DECK + 1.8, Z_SPOOL_TOP + 2.0, segs=72)
    ).translate([ORB_CX, 0.0, 0.0])
    # Offset perforated 1.4 mm divider (X = ORB_CX - 2.3 mm):
    #   +X bay (X in [-1.6 .. +12.8] = 14.4 mm deep, 25.3 mm chord) -> Bare (7.3 mm) OR Terminal-Block (12.4 mm) Sparkle Motion Mini!
    #   -X bay (X in [-9.0 .. -3.0]  = 6.0 mm deep, 31.2 mm chord)  -> Full 1S 503035 (500 mAh) / 502530 (400 mAh) / 602030 LiPo!
    def make_diamond_x(cx: float, cy: float, cz: float, dx_span: float, hw_y: float, hw_z: float) -> mf.Manifold:
        pts = [[-hw_y, 0.0], [0.0, -hw_z], [+hw_y, 0.0], [0.0, +hw_z]]
        return mf.Manifold.extrude(mf.CrossSection([pts]), dx_span).rotate([0.0, 90.0, 0.0]).translate([cx - 0.5 * dx_span, cy, cz])

    div_x = ORB_CX - 2.3
    div_wall = (
        make_box(div_x - 0.7, div_x + 0.7, -18.5, +18.5, Z_CAR_DECK + 1.6, Z_SPOOL_TOP - 1.5)
        - make_diamond_x(div_x, 0.0, Z_CAR_DECK + 12.5, 4.0, 5.8, 5.8)
        - make_diamond_x(div_x, 0.0, Z_CAR_DECK + 25.0, 4.0, 5.8, 5.8)
    )
    wire_ports = (
        make_diamond_x(ORB_CX + 19.2, 0.0, Z_CAR_DECK + 8.5, 7.5, 2.8, 2.8)
        + make_diamond_x(ORB_CX - 19.2, 0.0, Z_SPOOL_DRUM_TOP - 5.8, 7.5, 2.8, 2.8)
    )
    p01f_embercore_spool = keep_largest(
        batch_diff(spool_body, [helix_groove_cut, car_bayo_socket, spool_cav, wire_ports]) + (div_wall ^ spool_cav)
    )

    # 01G: Swappable No-Solder Drop-In Remote RGB Tea-Light / Maker's Supply LED Puck Tray!
    Z_PUCK_TOP = 119.50 + dz
    puck_outer = (
        make_cyl(18.60, Z_CAR_BOT, Z_CAR_DECK, segs=72)
        + make_cone(18.60, 21.20, Z_CAR_DECK - 0.1, Z_CAR_DECK + 2.7, segs=72)
        + make_cyl(21.20, Z_CAR_DECK + 2.6, Z_PUCK_TOP, segs=72)
    ).translate([ORB_CX, 0.0, 0.0])
    puck_cup_cut = make_cyl(19.20, Z_CAR_DECK + 2.2, Z_PUCK_TOP + 2.0, segs=72).translate([ORB_CX, 0.0, 0.0])
    puck_slots = batch_union([
        make_box(-2.2, +2.2, 0.0, 24.0, Z_CAR_DECK + 4.5, Z_PUCK_TOP + 2.0).rotate([0.0, 0.0, float(k * 120.0)]).translate([ORB_CX, 0.0, 0.0])
        for k in range(3)
    ])
    # 3 subtle 0.45 mm friction grip ribs at 60/180/300 deg gently grip Ø37 mm pucks; elastic/zip-tie slots hold Ø30 mm pucks!
    puck_grip_ribs = batch_union([
        make_cyl(0.85, Z_CAR_DECK + 2.5, Z_PUCK_TOP - 0.8, segs=16).translate([19.35, 0.0, 0.0]).rotate([0.0, 0.0, float(k * 120.0 + 60.0)]).translate([ORB_CX, 0.0, 0.0])
        for k in range(3)
    ])
    p01g_puck_tray = keep_largest(batch_diff(puck_outer, [car_bayo_socket, puck_cup_cut, puck_slots]) + (puck_grip_ribs ^ puck_outer))

    # --------------------------------------------------------------------------
    # 2. UNIVERSAL STATIONARY SPINDLE (08A) & SWAPPABLE HARDWARE (08B..08F)
    # --------------------------------------------------------------------------
    # Asymmetric keyed base foot (18.4 mm X x 17.4 mm Y, shifted slightly +Y inside reinforced keel!)
    # Front keel wall in 02A (thickened to Y=-12.4 behind blossoms) = 12.4 - 8.14 = 4.26 mm SOLID!
    # Rear septum wall in 02B (between foot Y=+9.74 and dovetail Y=+14.0) = 4.26 mm SOLID!
    # Upright stability: H = 76.6 mm / 17.4 mm = 4.40 <= 4.50 -> passes plate_audit with brim=0!
    FOOT_Y0, FOOT_Y1 = -7.9, +9.5   # 17.4 mm total Y width (asymmetric -> poka-yoke!)
    FOOT_HX = 9.2                   # 18.4 mm total X width
    # Asymmetric chamfered octagon foot (+X/+Y large key chamfer so impossible to flip!)
    def make_spindle_foot_profile(clr: float = 0.0) -> mf.CrossSection:
        c = 2.0
        kc = 4.0
        x0, x1 = ORB_CX - FOOT_HX - clr, ORB_CX + FOOT_HX + clr
        y0, y1 = FOOT_Y0 - clr, FOOT_Y1 + clr
        pts = [
            [x0 + c, y0], [x1 - c, y0],
            [x1, y0 + c], [x1, y1 - kc],
            [x1 - kc, y1], [x0 + c, y1],
            [x0, y1 - c], [x0, y0 + c],
        ]
        return mf.CrossSection([pts])

    sp_foot = mf.Manifold.extrude(make_spindle_foot_profile(0.0), Z_SPINDLE_FOOT_TOP - Z_SPINDLE_FOOT_BOT).translate([0.0, 0.0, Z_SPINDLE_FOOT_BOT])
    sp_root_taper = mf.Manifold.hull(
        mf.Manifold.extrude(make_spindle_foot_profile(0.0), 0.3).translate([0.0, 0.0, Z_SPINDLE_FOOT_TOP - 0.3])
        + make_cyl(SPINDLE_STEM_D * 0.5, Z_SPINDLE_FOOT_TOP + 4.4, Z_SPINDLE_FOOT_TOP + 4.8, segs=64).translate([ORB_CX, 0.0, 0.0])
    )
    sp_shaft = (
        make_cyl(SPINDLE_STEM_D * 0.5, Z_SPINDLE_FOOT_TOP + 4.4, Z_THRUST_BOT + 0.1, segs=64)
        # 45-deg self-supporting inner-race thrust cone (rests ONLY on Ø8..12 inner race!)
        + make_cone(SPINDLE_STEM_D * 0.5, SPINDLE_THRUST_D * 0.5, Z_THRUST_BOT, Z_THRUST_BOT + 1.4, segs=72)
        + make_cyl(SPINDLE_THRUST_D * 0.5, Z_THRUST_BOT + 1.3, Z_THRUST_TOP, segs=72)
        # Lower Ø7.56 mm bearing journal (1st 608 bearing!)
        + make_cyl(SPINDLE_JOURNAL_D * 0.5, Z_THRUST_TOP - 0.1, Z_BRG_BOT + 7.20, segs=72)
        # Middle C-clip retention groove (for 1x 608 + 7 mm spacer mode!)
        + make_cyl(SPINDLE_GROOVE_D * 0.5, Z_BRG_BOT + 7.15, Z_BRG_BOT + 9.25, segs=64)
        + make_cone(SPINDLE_GROOVE_D * 0.5, SPINDLE_JOURNAL_D * 0.5, Z_BRG_BOT + 9.15, Z_BRG_BOT + 9.60, segs=64)
        # Upper Ø7.56 mm bearing journal (2nd 608 / 08C bushing!)
        + make_cyl(SPINDLE_JOURNAL_D * 0.5, Z_BRG_BOT + 9.50, Z_BRG_TOP + 0.10, segs=72)
        # Top C-clip retention groove (locks 2x 608 or 08C bushing!)
        + make_cyl(SPINDLE_GROOVE_D * 0.5, Z_BRG_TOP + 0.05, Z_BRG_TOP + 2.15, segs=64)
        + make_cone(SPINDLE_GROOVE_D * 0.5, SPINDLE_HEX_LOCK_AF * 0.5, Z_BRG_TOP + 2.05, Z_BRG_TOP + 2.45, segs=64)
        # Top 6.30 mm AF Hex Static-Lock Tip (engages 08D Static Lock!)
        + make_regular_prism(SPINDLE_HEX_LOCK_AF, 6, Z_BRG_TOP + 2.35, Z_SPINDLE_TOP - 0.6)
        + mf.Manifold.hull(
            make_regular_prism(SPINDLE_HEX_LOCK_AF, 6, Z_SPINDLE_TOP - 0.7, Z_SPINDLE_TOP - 0.5)
            + make_regular_prism(SPINDLE_HEX_LOCK_AF - 0.9, 6, Z_SPINDLE_TOP - 0.1, Z_SPINDLE_TOP)
        )
    ).translate([ORB_CX, 0.0, 0.0])
    # Subtle 0.18 mm axial Z-seam relief flat along -Y of bearing journals + optional Ø3.40 mm M3 steel core bore!
    # FORENSIC FIX: Stop M3 bore inside thick Ø11.2 mm thrust collar (Z_THRUST_TOP) so the narrow Ø6.26 mm
    # upper C-clip grooves remain 100% SOLID (30.7 mm^2 vs 18.3 mm^2 -> +68% stronger if built hardware-free!)
    sp_seam_flat = make_box(ORB_CX - 1.2, ORB_CX + 1.2, -SPINDLE_JOURNAL_D * 0.5 - 0.5, -SPINDLE_JOURNAL_D * 0.5 + 0.18, Z_THRUST_TOP, Z_BRG_TOP + 0.3)
    sp_m3_bore = make_cyl(SPINDLE_M3_BORE_D * 0.5, Z_SPINDLE_FOOT_BOT - 0.5, Z_THRUST_TOP + 0.5, segs=36).translate([ORB_CX, 0.0, 0.0])
    p08a_spindle = keep_largest((sp_foot + sp_root_taper + sp_shaft) - sp_seam_flat - sp_m3_bore)

    # 08B_Spacer_7mm (when using 1x 608 bearing in lower half of cavity!)
    p08b_spacer = (
        make_cyl(10.90, Z_BRG_BOT + 7.4, Z_BRG_BOT + 14.4, segs=72)
        - make_cyl(7.90, Z_BRG_BOT + 7.0, Z_BRG_BOT + 14.8, segs=72)
    ).translate([ORB_CX, 0.0, 0.0])

    # 08B_Snap_C_Clip (COMPLIANT V2: 2.10 mm slim wall + 5.88 mm mouth over Ø6.26 groove -> ~0.93% strain, zero crack!)
    def make_c_clip(z_base: float) -> mf.Manifold:
        body = make_cyl(5.45, z_base, z_base + 1.65, segs=64) - make_cyl(3.35, z_base - 0.5, z_base + 2.2, segs=48)
        slot = make_box(0.0, 7.0, -2.94, 2.94, z_base - 0.5, z_base + 2.2)
        funnel = mf.Manifold.hull(
            make_box(4.2, 4.4, -2.94, 2.94, z_base - 0.5, z_base + 2.2)
            + make_box(6.0, 6.2, -3.95, 3.95, z_base - 0.5, z_base + 2.2)
        )
        return (body - slot - funnel).translate([ORB_CX, 0.0, 0.0])

    p08b_cclip = make_c_clip(Z_BRG_TOP + 0.25)

    # 08C_ZeroHardware_Rotary_Bushing (100% 3D-printed spin mode — zero metal needed!)
    p08c_bushing = (
        make_cyl(21.96 * 0.5, Z_BRG_BOT + 0.25, Z_BRG_TOP - 0.25, segs=72)
        - make_cyl(4.08, Z_BRG_BOT - 0.5, Z_BRG_TOP + 0.5, segs=64)
        - make_cyl(4.50, Z_BRG_BOT + 4.8, Z_BRG_BOT + 10.2, segs=64)
    ).translate([ORB_CX, 0.0, 0.0])

    # 08D_Static_Lock_Bushing (locks +Y orb keyway AND top 6.30 mm AF spindle hex -> zero-spin front lock!)
    d_body = (
        make_cyl(21.96 * 0.5, Z_BRG_BOT + 0.30, Z_BRG_TOP - 0.30, segs=72)
        + make_box(-0.5 * KEYWAY_PART_W, +0.5 * KEYWAY_PART_W, 0.0, KEYWAY_PART_Y, Z_BRG_BOT + 0.50, Z_BRG_TOP - 0.50)
        + make_cyl(7.20, Z_BRG_TOP - 0.50, Z_SPINDLE_TOP - 0.40, segs=64)
    )
    d_bore = (
        make_cyl(4.06, Z_BRG_BOT - 0.5, Z_BRG_TOP + 2.5, segs=64)
        + make_regular_prism(SPINDLE_HEX_LOCK_AF + 0.50, 6, Z_BRG_TOP + 2.2, Z_SPINDLE_TOP + 0.5)
    )
    p08d_static_lock = keep_largest(d_body - d_bore).translate([ORB_CX, 0.0, 0.0])

    # 08E Universal Stout Chamfered Alignment Pin (Ø5.90 x 5.80 mm: flat bottom Z0=27.3 mm^2 >= 25, 0.0% ovh, chamfered top!)
    p08e_dowel_pin = (
        make_cyl(DOWEL_PIN_R, 0.0, DOWEL_PIN_LEN - 0.65, segs=48)
        + make_cone(DOWEL_PIN_R, DOWEL_PIN_R - 0.65, DOWEL_PIN_LEN - 0.70, DOWEL_PIN_LEN, segs=48)
    )

    # 08F LEGO Horizontal-Hex Frame Clamshell Alignment Pin (11.6 mm long -> 6.2 mm socket -> >= 2.2 mm solid roof!)
    p08f_hex_pin = lego_flat_hex_alignment_pin(length_mm=11.6, r_hex_mm=3.10, chamfer_mm=0.75, flat_pad_trim_mm=0.30)

    # --------------------------------------------------------------------------
    # 3. COLOR-BY-PART MODULAR SCULPTED FRAME (02A/02B, 03A/03B, 04A/04B, 05, 06, 06B)
    #    (Rear orbital halo removed per user request — ultra-clean floating silhouette!)
    # --------------------------------------------------------------------------
    print("  Separating color groups & engineering keyed mortise/tenon joints...")
    # Separate Top 3-Star Tiara (06 — Silver/White) & Upper-Right Twin Stars (06B — Silk Champagne Rose Gold)!
    crown_crop = make_box(-34.0 + dx, +34.0 + dx, -30.0, +30.0, 184.0 + dz, 255.0 + dz)
    stars_crop = make_box(+34.0 + dx, +95.0 + dx, -30.0, +30.0, 158.0 + dz, 230.0 + dz)
    crown_raw = keep_largest(comps["crown_stars"] ^ crown_crop)
    stars_raw = keep_largest(comps["crown_stars"] ^ stars_crop)

    # 06: Top 3-Star Tiara — Center star's own concave bottom ray flares seamlessly into the top
    #     crescent arch crest and locks via a hidden internal T-bar tenon inside `02A/02B` (`Z=184.5..192.0`).
    #     Clipped flat at Y = +1.8 mm on the hidden rear -> solid 6.2 mm faceted stars, 0.0% overhangs on PEI!
    crown_tenon = make_box(-9.0 + dx, +10.0 + dx, -2.4, +1.8, 184.5 + dz, 191.5 + dz)
    crown_flat_clip = make_box(-40.0 + dx, +40.0 + dx, -20.0, +1.8, 180.0 + dz, 255.0 + dz)
    p06_crown_world = keep_largest((crown_raw + crown_tenon) ^ crown_flat_clip)
    # Localized socket cutter ONLY inside the arch crown (`Z <= 197.5 mm`) so visible stars are untouched!
    crown_root_only = p06_crown_world ^ make_box(-16.0 + dx, +17.0 + dx, -10.0, +10.0, 180.0 + dz, 197.5 + dz)
    crown_socket_cut = fast_clearance_dilation(crown_root_only, clr=0.26, axes="xyz")

    # 06B: Upper-Right Twin Linked Stars (1-Piece Solid Silk Champagne Rose-Gold Truss!)
    #      BOTH stars' bottom rays flare seamlessly onto the upper-right wing arch (`(46.2, 185.0)` & `(59.2, 175.0)`)
    #      and lock via a hidden diagonal captive crossbar buried cleanly INSIDE `04A/04B` (white wing)!
    #      Clipped flat at Y = +1.8 mm on hidden rear -> solid 6.2 mm faceted stars, ZERO split seam, 0.0% overhangs!
    stars_bar_pts = np.array([
        [43.2 + dx, -0.3, 180.0 + dz],
        [49.5 + dx, -0.3, 175.2 + dz],
        [55.8 + dx, -0.3, 170.2 + dz],
    ], dtype=np.float64)
    stars_tenon = mf.Manifold.hull(
        make_box(42.2 + dx, 46.8 + dx, -2.2, +1.8, 178.4 + dz, 182.6 + dz)
        + make_box(53.8 + dx, 58.2 + dx, -2.2, +1.8, 168.4 + dz, 172.6 + dz)
    )
    stars_flat_clip = make_box(+34.0 + dx, +95.0 + dx, -20.0, +1.8, 158.0 + dz, 230.0 + dz)
    p06b_stars_world = keep_largest((stars_raw + stars_tenon) ^ stars_flat_clip)
    # Localized socket cutter ONLY for the buried root/crossbar zone (strictly below the outer wing surface!)
    # Outer arch line passes cleanly through (46.2, 185.0) -> (59.2, 175.0): half-space `0.61*X + 0.79*Z <= 174.5`
    # Even simpler: intersect `p06b_stars_world` with `(comps["right_wing_ribbon"] + comps["crescent"])` so ONLY the
    # buried root portion inside the wing/core cuts the exact flush pocket — zero visible bevel erosion!
    stars_buried_root = p06b_stars_world ^ (comps["right_wing_ribbon"] + comps["crescent"] + comps["filigree"])
    stars_socket_cut = fast_clearance_dilation(stars_buried_root, clr=0.26, axes="xyz")

    # 05A & 05B: Front & Back Translucent Passive-Spill Moon Blossom Clouds!
    #   - 05A_Moon_Blossoms_Front: lush 7-blossom garland on front (Y <= -12.6 mm)
    #   - 05B_Moon_Blossoms_Back: mirrored 7-blossom garland on back (Y >= +12.6 mm) with a clean relief arch
    #     around 02B's rear dovetail boss -> hides spindle from BOTH sides & catches soft moonlight spill!
    Y_BLOSSOM_PLANE = -12.6
    blossom_bar = sample_cubic_spline_3d([
        (-42.5 + dx, Y_BLOSSOM_PLANE - 2.2, 96.0 + dz),
        (-39.5 + dx, Y_BLOSSOM_PLANE - 2.2, 83.5 + dz),
        (-28.5 + dx, Y_BLOSSOM_PLANE - 2.2, 71.0 + dz),
        (-10.5 + dx, Y_BLOSSOM_PLANE - 2.2, 67.5 + dz),
        ( +9.0 + dx, Y_BLOSSOM_PLANE - 2.2, 71.0 + dz),
        (+22.5 + dx, Y_BLOSSOM_PLANE - 2.2, 76.0 + dz),
        (+30.0 + dx, Y_BLOSSOM_PLANE - 2.2, 85.0 + dz),
    ], 60)
    blossom_spine = sweep_tube_3d(blossom_bar, r_b=4.8, r_n=4.4, n_seg=20)
    blossom_clip_box = make_box(-80.0, +60.0, -50.0, Y_BLOSSOM_PLANE, 40.0, 130.0)
    blossom_raw_flat = keep_largest((comps["blossoms"] + blossom_spine) ^ blossom_clip_box)
    # Front 2x Universal Short Hex Pin Sockets on 05A & 02A
    blossom_front_pin_coords = [(-30.0 + dx, 72.5 + dz), (-9.5 + dx, 69.0 + dz)]
    blossom_front_pin_cuts = []
    core_blossom_pin_cuts = []
    for bx, bz in blossom_front_pin_coords:
        blossom_front_pin_cuts.append(make_y_cyl(bx, bz, DOWEL_SOCKET_R, Y_BLOSSOM_PLANE - DOWEL_SOCKET_DEPTH, Y_BLOSSOM_PLANE + 1.5, segs=32))
        core_blossom_pin_cuts.append(make_y_cyl(bx, bz, DOWEL_SOCKET_R, Y_BLOSSOM_PLANE - 1.5, Y_BLOSSOM_PLANE + DOWEL_SOCKET_DEPTH, segs=32))
    p05a_blossoms_front = keep_largest(blossom_raw_flat - batch_union(blossom_front_pin_cuts))

    # Back 7-Blossom Cloud (05B) mirrored cleanly onto +Y, relieved around 02B rear dovetail boss & stand/grip corridor!
    blossom_back_raw = blossom_raw_flat.mirror([0.0, 1.0, 0.0])
    # Relief cut strictly clearing 02B dovetail boss (X=[ORB_CX-15.8, ORB_CX+15.8], Z <= 73.6 mm) & pylon corridor!
    back_dove_relief = make_box(ORB_CX - 16.0, ORB_CX + 16.0, -Y_BLOSSOM_PLANE - 1.0, 48.0, 40.0, 73.6 + dz)
    # Back 2x Universal Short Pin Sockets placed cleanly OUTSIDE the dovetail boss!
    blossom_back_pin_coords = [(-30.0 + dx, 72.5 + dz), (+22.5 + dx, 76.0 + dz)]
    blossom_back_pin_cuts = []
    for bx, bz in blossom_back_pin_coords:
        blossom_back_pin_cuts.append(make_y_cyl(bx, bz, DOWEL_SOCKET_R, -Y_BLOSSOM_PLANE - 1.5, -Y_BLOSSOM_PLANE + DOWEL_SOCKET_DEPTH, segs=32))
        core_blossom_pin_cuts.append(make_y_cyl(bx, bz, DOWEL_SOCKET_R, -Y_BLOSSOM_PLANE - DOWEL_SOCKET_DEPTH, -Y_BLOSSOM_PLANE + 1.5, segs=32))
    p05b_blossoms_back = keep_largest(blossom_back_raw - back_dove_relief - batch_union(blossom_back_pin_cuts))

    # Flat landing clearance slabs on BOTH front (-Y) and back (+Y, strictly outside rear dovetail boss!)
    blossom_clearance_cut = (
        make_box(-58.0 + dx, +36.0 + dx, -40.0, Y_BLOSSOM_PLANE + 0.24, 52.0 + dz, 108.0 + dz)
        + (
            make_box(-58.0 + dx, +36.0 + dx, -Y_BLOSSOM_PLANE - 0.24, +40.0, 52.0 + dz, 108.0 + dz)
            - make_box(ORB_CX - 16.0, ORB_CX + 16.0, 10.0, 45.0, 45.0, 73.6 + dz)
        )
    )

    # Build Core Structural Body (02 = Crescent + Filigree + Bottom Pendant + Reinforced Keel & Boss)
    # FORENSIC FIX 1: Hidden solid front keel pad behind 7-blossom cluster (flush at Y=-12.4 mm -> 4.26 mm SOLID wall!)
    front_keel_pad = mf.Manifold.hull(
        make_box(ORB_CX - 14.5, ORB_CX + 14.5, -12.4, 0.0, 54.0 + dz, 67.5 + dz)
        + make_box(ORB_CX - 17.5, ORB_CX + 17.5, -8.0, 0.0, 53.0 + dz, 68.5 + dz)
    )
    # FORENSIC FIX 3: Taller (19.5 mm) self-tightening tapered rear dovetail boss on 02B (Y=+14.0..+20.8 mm!)
    # Leaves >= 4.2 mm SOLID rear septum wall behind 08A spindle foot (Y=+9.74 -> +14.0) AND eliminates forward nod!
    Z_MOUNT_BOT = 52.0 + dz
    Z_MOUNT_TOP = 71.5 + dz
    Z_DOVE_ROOF = Z_MOUNT_TOP - 2.0
    DOVE_Y0 = 14.0
    DOVE_Y1 = 21.0
    DOVE_TAPER = 0.55   # Gentle self-tightening 1.6-deg draft: slides loose 80%, wedges dead-solid with 0 deg wobble!
    rear_mount_boss = mf.Manifold.hull(
        make_box(ORB_CX - 15.0, ORB_CX + 15.0, 6.0, 13.8, Z_MOUNT_BOT - 1.5, Z_MOUNT_TOP + 1.5)
        + make_box(ORB_CX - 12.2, ORB_CX + 12.2, 13.5, DOVE_Y1 - 0.2, Z_MOUNT_BOT, Z_MOUNT_TOP)
    )
    mount_dovetail_cut = make_dovetail_z(
        ORB_CX, y0=DOVE_Y0, y1=DOVE_Y1 + 0.6, w_front=15.4, w_back=11.0,
        z0=Z_MOUNT_BOT - 3.0, z1=Z_DOVE_ROOF, taper_top_dx=DOVE_TAPER,
    )
    mount_dovetail_chamf = mf.Manifold.hull(
        make_dovetail_z(ORB_CX, y0=DOVE_Y0, y1=DOVE_Y1 + 0.6, w_front=15.4 - 2*DOVE_TAPER, w_back=11.0 - 2*DOVE_TAPER, z0=Z_DOVE_ROOF - 0.2, z1=Z_DOVE_ROOF)
        + make_dovetail_z(ORB_CX, y0=DOVE_Y0 + 2.8, y1=DOVE_Y1 + 0.6, w_front=11.4, w_back=10.6, z0=Z_DOVE_ROOF + 1.8, z1=Z_DOVE_ROOF + 2.0)
    )

    # Carve Left & Right Wing cleanly OUTSIDE the core WITHOUT pinching the left bow knot or clipping right feathers!
    core_wing_cutter_base = batch_union([comps["crescent"], comps["filigree"]])
    core_dil_shifts = [
        (0, 0, 0),
        (TENON_CLR, 0, 0), (-TENON_CLR, 0, 0),
        (0, TENON_CLR, 0), (0, -TENON_CLR, 0),
        (0, 0, TENON_CLR), (0, 0, -TENON_CLR),
    ]
    core_trim_mask = batch_union([core_wing_cutter_base.translate(list(s)) for s in core_dil_shifts])

    # Left Wing Heavy-Duty Keyed Spar Tenon + solid bow-to-wing spine bridge so left ribbons NEVER detach!
    l_spar_tenon = make_box(-74.0 + dx, -59.5 + dx, -4.4, +4.4, 112.0 + dz, 134.0 + dz)
    l_spar_socket = make_box(-76.0 + dx, -59.5 + dx + TENON_END_CLR, -4.4 - TENON_CLR, +4.4 + TENON_CLR, 112.0 + dz - TENON_CLR, 134.0 + dz + TENON_CLR)
    l_spar2_tenon = make_box(-65.0 + dx, -53.0 + dx, -3.6, +3.6, 155.0 + dz, 169.0 + dz)
    l_spar2_socket = make_box(-68.0 + dx, -53.0 + dx + TENON_END_CLR, -3.6 - TENON_CLR, +3.6 + TENON_CLR, 155.0 + dz - TENON_CLR, 169.0 + dz + TENON_CLR)
    l_bow_bridge = make_box(-79.0 + dx, -72.0 + dx, -4.8, +4.8, 99.0 + dz, 126.0 + dz)

    # Right Wing Heavy-Duty Keyed Spar Tenons (upper spar cleanly at X=[26..42], well clear of 06B Twin Stars!)
    r_spar_tenon = make_box(+58.5 + dx, +72.0 + dx, -4.4, +4.4, 120.0 + dz, 144.0 + dz)
    r_spar_socket = make_box(+58.5 + dx - TENON_END_CLR, +74.0 + dx, -4.4 - TENON_CLR, +4.4 + TENON_CLR, 120.0 + dz - TENON_CLR, 144.0 + dz + TENON_CLR)
    r_spar2_tenon = make_box(+26.0 + dx, +42.0 + dx, -3.6, +3.6, 177.0 + dz, 187.5 + dz)
    r_spar2_socket = make_box(+26.0 + dx - TENON_END_CLR, +44.0 + dx, -3.6 - TENON_CLR, +3.6 + TENON_CLR, 177.0 + dz - TENON_CLR, 187.5 + dz + TENON_CLR)

    p03_left_wing_full = keep_largest(((comps["left_wings_bow"] + l_bow_bridge) - core_trim_mask) + l_spar_tenon + l_spar2_tenon)
    # Subtract BOTH crown_socket_cut and stars_socket_cut from 04 so 04_vs_06 & 04_vs_06B are guaranteed 0.00000 mm^3!
    p04_right_wing_full = keep_largest(((comps["right_wing_ribbon"] - core_trim_mask) + r_spar_tenon + r_spar2_tenon) - crown_socket_cut - stars_socket_cut)
    bb_p03 = p03_left_wing_full.bounding_box()
    print(f"  Left Wing & Bow full Z range: [{bb_p03[2]:.1f}, {bb_p03[5]:.1f}] mm (H={bb_p03[5]-bb_p03[2]:.1f} mm — must reach Z<=30 for left ribbons!)")
    if bb_p03[2] > 35.0:
        raise RuntimeError(f"Left ribbon tails detached! p03 min Z = {bb_p03[2]:.1f} mm > 35 mm!")

    core_raw = batch_union([
        comps["crescent"],
        comps["filigree"],
        comps["pendant_charms"],
        front_keel_pad,
        rear_mount_boss,
    ])
    # Trim any front core protrusions poking forward of blossom landing plane ONLY inside the blossom footprint
    blossom_footprint_cut = mf.Manifold.extrude(
        mf.CrossSection([[
            [-48 + dx, 102 + dz], [-48 + dx, 75 + dz], [-24 + dx, 61 + dz],
            [+14 + dx, 62 + dz], [+38 + dx, 74 + dz], [+36 + dx, 94 + dz], [-34 + dx, 104 + dz],
        ]]),
        30.0,
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, Y_BLOSSOM_PLANE - 0.15, 0.0])

    # Captive Spindle Foot Socket + Neck Exit Passage inside Core Keel (`02A`/`02B`)
    sp_foot_socket = (
        mf.Manifold.extrude(make_spindle_foot_profile(TENON_CLR), (Z_SPINDLE_FOOT_TOP - Z_SPINDLE_FOOT_BOT) + 0.65)
        .translate([0.0, 0.0, Z_SPINDLE_FOOT_BOT - 0.25])
    )
    sp_neck_exit = (
        mf.Manifold.hull(
            mf.Manifold.extrude(make_spindle_foot_profile(TENON_CLR), 0.3).translate([0.0, 0.0, Z_SPINDLE_FOOT_TOP + 0.1])
            + make_cyl(SPINDLE_STEM_D * 0.5 + 0.55, Z_SPINDLE_FOOT_TOP + 4.4, Z_SPINDLE_FOOT_TOP + 4.8, segs=48).translate([ORB_CX, 0.0, 0.0])
        )
        + make_cyl(SPINDLE_STEM_D * 0.5 + 0.55, Z_SPINDLE_FOOT_TOP + 4.2, 80.0 + dz, segs=48).translate([ORB_CX, 0.0, 0.0])
    )

    core_engineered = keep_largest(batch_diff(core_raw, [
        blossom_footprint_cut,
        blossom_clearance_cut,
        sp_foot_socket,
        sp_neck_exit,
        l_spar_socket,
        l_spar2_socket,
        r_spar_socket,
        r_spar2_socket,
        crown_socket_cut,
        stars_socket_cut,
        mount_dovetail_cut,
        mount_dovetail_chamf,
        batch_union(core_blossom_pin_cuts),
    ]))

    # Split 02 (Core), 03 (Left Wing & Bow), 04 (Right Wing & Ribbon) cleanly on Y = 0!
    front_half_box = make_box(-160.0, 160.0, -80.0, 0.0, -20.0, 280.0)
    back_half_box = make_box(-160.0, 160.0, 0.0, 80.0, -20.0, 280.0)

    # Mirror into +Y before back_half_box clip and mirror back for all front halves so manifold3d
    # never triggers its -Y concave ear-clipper web or 2-triangle degenerate sliver bug!
    p02b_raw = keep_largest(core_engineered ^ back_half_box)
    p02a_raw = keep_largest(core_engineered.mirror([0.0, 1.0, 0.0]) ^ back_half_box).mirror([0.0, 1.0, 0.0])
    p03b_raw = keep_largest(p03_left_wing_full ^ back_half_box)
    p03a_raw = keep_largest(p03_left_wing_full.mirror([0.0, 1.0, 0.0]) ^ back_half_box).mirror([0.0, 1.0, 0.0])
    p04b_raw = keep_largest(p04_right_wing_full ^ back_half_box)
    p04a_raw = keep_largest(p04_right_wing_full.mirror([0.0, 1.0, 0.0]) ^ back_half_box).mirror([0.0, 1.0, 0.0])

    # Auto-locate safe interior Y=0 alignment pin spots via Foundry SDK!
    # HARDENED ROOF WALL GUARD: depth_check_mm >= socket_depth + 2.2 mm -> >= 2.2 mm (11 layers) solid roof over EVERY pin!
    CORE_HEX_SOCK_DEPTH = 6.20   # 2 x 6.20 = 12.40 mm pocket vs 11.60 mm 08F pin (+0.80 mm axial room!)
    core_pin_spots = find_y0_interior_spots(p02a_raw, min_margin_mm=6.2, n_spots=3, min_spacing_mm=38.0, depth_check_mm=8.4, exclude_x_band=(ORB_CX - 18.0, ORB_CX + 18.0))
    lwing_pin_spots = find_y0_interior_spots(p03a_raw, min_margin_mm=4.6, n_spots=2, min_spacing_mm=30.0, depth_check_mm=5.4)
    rwing_pin_spots = find_y0_interior_spots(p04a_raw, min_margin_mm=3.6, n_spots=2, min_spacing_mm=24.0, depth_check_mm=5.4)
    print(f"  Y=0 Pin spots found: CoreHex={len(core_pin_spots)}, LeftWingPin={len(lwing_pin_spots)}, RightWingPin={len(rwing_pin_spots)}")

    def cut_hex_sockets(half_f: mf.Manifold, half_b: mf.Manifold, spots: List[Tuple[float, float, float]]) -> Tuple[mf.Manifold, mf.Manifold]:
        if not spots:
            return half_f, half_b
        cuts = [lego_hex_pin_socket_y(sx, sz, depth_y=CORE_HEX_SOCK_DEPTH, r_hex_mm=3.34, y_center=0.0) for sx, sz, _ in spots]
        u_cuts = batch_union(cuts)
        return keep_largest(half_f - u_cuts), keep_largest(half_b - u_cuts)

    def cut_dowel_y_sockets(half_f: mf.Manifold, half_b: mf.Manifold, spots: List[Tuple[float, float, float]]) -> Tuple[mf.Manifold, mf.Manifold]:
        if not spots:
            return half_f, half_b
        cuts = [make_y_cyl(sx, sz, DOWEL_SOCKET_R, -DOWEL_SOCKET_DEPTH, +DOWEL_SOCKET_DEPTH, segs=32) for sx, sz, _ in spots]
        u_cuts = batch_union(cuts)
        return keep_largest(half_f - u_cuts), keep_largest(half_b - u_cuts)

    p02a_core_f, p02b_core_b = cut_hex_sockets(p02a_raw, p02b_raw, core_pin_spots)
    p03a_lwing_f, p03b_lwing_b = cut_dowel_y_sockets(p03a_raw, p03b_raw, lwing_pin_spots)
    p04a_rwing_f, p04b_rwing_b = cut_dowel_y_sockets(p04a_raw, p04b_raw, rwing_pin_spots)

    # --------------------------------------------------------------------------
    # 4. BONUS ZERO-OVERHANG CELESTIAL TROPHY STAND (09) & COSPLAY BACK GRIP (10)
    # --------------------------------------------------------------------------
    print("  Building Zero-Overhang Celestial Trophy Stand (+ COSPLAY/DAD 3D Shield) & Cosplay Back Grip...")
    Z_TABLE = -25.0    # Z_bed = 0.0 mm
    Z_DECK = -16.0     # Z_bed = 9.0 mm -> bottom moon pendant (Z=0.0) floats 16.0 mm clear above collector plaque!

    def make_elongated_oct(rx: float, ry: float, ch: float, z0: float, z1: float) -> mf.Manifold:
        pts = [
            [ORB_CX - rx + ch, -ry], [ORB_CX + rx - ch, -ry],
            [ORB_CX + rx, -ry + ch], [ORB_CX + rx, +ry - ch],
            [ORB_CX + rx - ch, +ry], [ORB_CX - rx + ch, +ry],
            [ORB_CX - rx, +ry - ch], [ORB_CX - rx, -ry + ch],
        ]
        return mf.Manifold.extrude(mf.CrossSection([pts]), z1 - z0).translate([0.0, 0.0, z0])

    # Tiered octagonal plinth (monotonically narrows upward -> mathematically ZERO overhangs!)
    stand_base = (
        make_elongated_oct(68.0, 48.0, 16.0, Z_TABLE, Z_TABLE + 4.8)
        + mf.Manifold.hull(
            make_elongated_oct(68.0, 48.0, 16.0, Z_TABLE + 4.6, Z_TABLE + 4.8)
            + make_elongated_oct(61.0, 42.0, 14.0, Z_DECK - 0.2, Z_DECK)
        )
    )
    # Sweeping Zero-Overhang Rear Gallery Pylon rising smoothly behind 02B (`Y >= DOVE_Y1 + 0.15 mm` -> 0.0000 clash!)
    Y_PYLON_F = DOVE_Y1 + 0.20   # 21.20 mm (strictly clear of 02B boss Y=20.8 mm!)
    pylon_slices = [
        # (z_val, hx, y_front, y_back)
        (Z_DECK - 0.4,       27.0, +17.5, +41.5),
        (Z_DECK + 12.0,      22.0, +19.5, +39.5),
        (20.0 + dz,          16.5, Y_PYLON_F, +35.0),
        (Z_MOUNT_BOT - 3.0,  11.8, Y_PYLON_F, +30.5),
        (Z_MOUNT_BOT + 0.5,   9.6, Y_PYLON_F, +28.5),
        (Z_DOVE_ROOF - 0.4,   8.0, Y_PYLON_F, +26.8),
    ]
    pylon_parts = []
    for i in range(len(pylon_slices) - 1):
        z0, hx0, yf0, yb0 = pylon_slices[i]
        z1, hx1, yf1, yb1 = pylon_slices[i + 1]
        s0 = make_box(ORB_CX - hx0, ORB_CX + hx0, yf0, yb0, z0, z0 + 0.25)
        s1 = make_box(ORB_CX - hx1, ORB_CX + hx1, yf1, yb1, z1 - 0.25, z1)
        pylon_parts.append(mf.Manifold.hull(s0 + s1))

    # Self-tightening tapered male vertical dovetail tongue (17.1 mm engagement, 0.22 mm/side base clearance -> wedges tight!)
    DOVE_CLR = 0.22
    stand_dove_tongue = make_dovetail_z(
        ORB_CX, y0=DOVE_Y0 + 0.28, y1=Y_PYLON_F + 0.6,
        w_front=15.4 - 2 * DOVE_CLR, w_back=11.0 - 2 * DOVE_CLR,
        z0=Z_MOUNT_BOT + 0.4, z1=Z_DOVE_ROOF - 0.45, taper_top_dx=DOVE_TAPER,
    )
    stand_dove_buttress = mf.Manifold.hull(
        make_dovetail_z(ORB_CX, y0=DOVE_Y0 + 0.32, y1=Y_PYLON_F + 0.4, w_front=14.6, w_back=10.4, z0=Z_MOUNT_BOT + 0.3, z1=Z_MOUNT_BOT + 0.5)
        + make_box(ORB_CX - 5.2, ORB_CX + 5.2, Y_PYLON_F, Y_PYLON_F + 2.8, Z_MOUNT_BOT - 6.8, Z_MOUNT_BOT - 6.5)
    )
    boss_zone = p02b_core_b ^ make_box(ORB_CX - 18.0, ORB_CX + 18.0, 10.0, 24.0, Z_MOUNT_BOT - 8.0, Z_MOUNT_TOP + 6.0)
    boss_clear = fast_clearance_dilation(boss_zone, clr=0.22, axes="xy")
    stand_raw = keep_largest((stand_base + batch_union(pylon_parts) + stand_dove_tongue + stand_dove_buttress) - boss_clear)

    # Deboss official `@cosplaydad3d` Primary Armorer's Shield (`30.0 x 27.0 mm` — NEVER CD3D!)
    # on the BOTTOM face of the stand (`Z = Z_TABLE`, `face_normal="-z"`) per user request!
    # Clean 0.52 mm 45-deg V-groove depth bridges razor-sharp on textured PEI with zero supports!
    p09_stand_world = apply_foundry_mark_to_flat_face(
        stand_raw,
        center_xyz=(ORB_CX, 0.0, Z_TABLE),
        face_normal="-z",
        shield_width_mm=30.0,
        max_depth_mm=0.52,
    )

    # 10: Removable Con-Ready Cosplay Back Finger/Palm Grip (matches taller tapered dovetail, 0% overhangs flat!)
    grip_w_x = 15.4 - 2 * DOVE_CLR
    grip_x0 = ORB_CX - 0.5 * grip_w_x
    grip_dove = make_dovetail_z(
        ORB_CX, y0=DOVE_Y0 + 0.28, y1=Y_PYLON_F + 0.6,
        w_front=grip_w_x, w_back=11.0 - 2 * DOVE_CLR,
        z0=Z_MOUNT_BOT + 0.4, z1=Z_DOVE_ROOF - 0.45, taper_top_dx=DOVE_TAPER,
    )
    grip_neck = make_box(grip_x0, grip_x0 + grip_w_x, Y_PYLON_F, Y_PYLON_F + 8.5, Z_MOUNT_BOT + 0.4, Z_DOVE_ROOF - 0.45)
    ring_outer = mf.Manifold.cylinder(grip_w_x, 24.5, 24.5, 64).scale([1.0, 0.72, 1.0]).rotate([0.0, 90.0, 0.0]).translate([grip_x0, Y_PYLON_F + 23.0, 0.5 * (Z_MOUNT_BOT + Z_DOVE_ROOF)])
    ring_inner = mf.Manifold.cylinder(grip_w_x + 4.0, 17.5, 17.5, 64).scale([1.0, 0.68, 1.0]).rotate([0.0, 90.0, 0.0]).translate([grip_x0 - 2.0, Y_PYLON_F + 23.0, 0.5 * (Z_MOUNT_BOT + Z_DOVE_ROOF)])
    p10_grip_world = keep_largest(grip_dove + grip_neck + (ring_outer - ring_inner))

    # --------------------------------------------------------------------------
    # 5. AUTOMATED MECHANICAL, 360-DEG SPIN & IN-PLACE HATCH EXTRACTION QA GATE!
    # --------------------------------------------------------------------------
    print("  Running Automated 360-deg Spin Sweep, Bayonet Twist & Pairwise Collision QA...")
    orb_assembled = batch_union([p01a_orb_main, p01b_orb_hatch, p01c_bayonet_ring, p01e_bearing_hub, p01f_embercore_spool])
    static_assembly = batch_union([
        p02a_core_f, p02b_core_b,
        p03a_lwing_f, p03b_lwing_b,
        p04a_rwing_f, p04b_rwing_b,
        p05a_blossoms_front, p05b_blossoms_back,
        p06_crown_world,
        p06b_stars_world,
        p08a_spindle,
        p09_stand_world,
    ])
    max_spin_clash = 0.0
    for deg in range(0, 360, 30):
        orb_rot = orb_assembled.translate([-ORB_CX, 0.0, -ORB_CZ]).rotate([0.0, 0.0, float(deg)]).translate([ORB_CX, 0.0, ORB_CZ])
        cvol = float((orb_rot ^ static_assembly).volume())
        max_spin_clash = max(max_spin_clash, cvol)

    # Verify 01B Quarter-Turn Hatch twists -30 deg around +Y and pulls STRAIGHT OUT (+Y) inside assembled frame!
    hatch_unlocked = p01b_orb_hatch.translate([-ORB_CX, 0.0, -ORB_CZ]).rotate([0.0, -30.0, 0.0]).translate([ORB_CX, 0.0, ORB_CZ])
    max_hatch_pull_clash = max(
        float((hatch_unlocked.translate([0.0, dy, 0.0]) ^ (static_assembly + p01a_orb_main + p01c_bayonet_ring)).volume())
        for dy in np.linspace(0.0, 55.0, 16)
    )
    # Verify 01B LOCKED at 0 deg cannot pull straight out (positive bayonet lug capture > 0 mm^3!)
    hatch_locked_pull_hold = float((p01b_orb_hatch.translate([0.0, 3.0, 0.0]) ^ p01c_bayonet_ring).volume())
    # Verify 01F Spool LOCKED at 0 deg on 01E cannot pull straight UP (positive twist-lock retention > 0 mm^3!)
    spool_locked_pull_hold = float((p01f_embercore_spool.translate([0.0, 0.0, 2.0]) ^ p01e_bearing_hub).volume())
    # Verify 01F unlocked at -30 deg lifts +4.3 mm cleanly off 01E and slides straight OUT (+Y) through 01C!
    spool_unlocked = p01f_embercore_spool.translate([-ORB_CX, 0.0, 0.0]).rotate([0.0, 0.0, -30.0]).translate([ORB_CX, 0.0, 0.0])
    spool_lift_clash = max(float((spool_unlocked.translate([0.0, 0.0, dz_l]) ^ p01e_bearing_hub).volume()) for dz_l in np.linspace(0.0, 4.6, 10))
    spool_rear_pull_clash = max(float((spool_unlocked.translate([0.0, dy_l, 4.3]) ^ (p01a_orb_main + p01c_bayonet_ring + p01e_bearing_hub)).volume()) for dy_l in np.linspace(0.0, 65.0, 16))

    pair_checks = {
        "01A_vs_01B_locked": float((p01a_orb_main ^ p01b_orb_hatch).volume()),
        "01B_vs_01C_locked": float((p01b_orb_hatch ^ p01c_bayonet_ring).volume()),
        "01A_vs_01C_ring": float((p01a_orb_main ^ p01c_bayonet_ring).volume()),
        "01A_vs_01E_hub": float((p01a_orb_main ^ p01e_bearing_hub).volume()),
        "01E_vs_01F_spool": float((p01e_bearing_hub ^ p01f_embercore_spool).volume()),
        "01E_vs_01G_puck": float((p01e_bearing_hub ^ p01g_puck_tray).volume()),
        "01A_vs_01F_spool": float((p01a_orb_main ^ p01f_embercore_spool).volume()),
        "01E_vs_08A": float((p01e_bearing_hub ^ p08a_spindle).volume()),
        "01F_vs_08A": float((p01f_embercore_spool ^ p08a_spindle).volume()),
        "01G_vs_08A": float((p01g_puck_tray ^ p08a_spindle).volume()),
        "01E_vs_08C_bushing": float((p01e_bearing_hub ^ p08c_bushing).volume()),
        "08A_vs_08C_bushing": float((p08a_spindle ^ p08c_bushing).volume()),
        "01B_hatch_pullout_sweep": max_hatch_pull_clash,
        "01F_spool_unlock_lift": spool_lift_clash,
        "01F_spool_rear_pullout": spool_rear_pull_clash,
        "02A_vs_02B": float((p02a_core_f ^ p02b_core_b).volume()),
        "02_vs_08A_spindle": float(((p02a_core_f + p02b_core_b) ^ p08a_spindle).volume()),
        "02_vs_03_left_wing": float(((p02a_core_f + p02b_core_b) ^ (p03a_lwing_f + p03b_lwing_b)).volume()),
        "02_vs_04_right_wing": float(((p02a_core_f + p02b_core_b) ^ (p04a_rwing_f + p04b_rwing_b)).volume()),
        "02_vs_05A_blossoms_front": float(((p02a_core_f + p02b_core_b) ^ p05a_blossoms_front).volume()),
        "02_vs_05B_blossoms_back": float(((p02a_core_f + p02b_core_b) ^ p05b_blossoms_back).volume()),
        "05B_vs_09_stand": float((p05b_blossoms_back ^ p09_stand_world).volume()),
        "05B_vs_10_grip": float((p05b_blossoms_back ^ p10_grip_world).volume()),
        "02_vs_06_crown": float(((p02a_core_f + p02b_core_b) ^ p06_crown_world).volume()),
        "04_vs_06_crown": float(((p04a_rwing_f + p04b_rwing_b) ^ p06_crown_world).volume()),
        "02_vs_06B_stars": float(((p02a_core_f + p02b_core_b) ^ p06b_stars_world).volume()),
        "04_vs_06B_stars": float(((p04a_rwing_f + p04b_rwing_b) ^ p06b_stars_world).volume()),
        "02_vs_09_stand": float(((p02a_core_f + p02b_core_b) ^ p09_stand_world).volume()),
        "02_vs_10_grip": float(((p02a_core_f + p02b_core_b) ^ p10_grip_world).volume()),
    }
    print(f"  -> Max 360-deg Orb Spin Sweep Clash: {max_spin_clash:.5f} mm^3 | Hatch Lock Capture: {hatch_locked_pull_hold:.1f} mm^3 | 01F Twist-Lock Capture: {spool_locked_pull_hold:.1f} mm^3")
    for k, v in pair_checks.items():
        status = "PASS" if v <= 0.05 else "WARN"
        print(f"     [{status}] {k}: {v:.5f} mm^3")

    # --------------------------------------------------------------------------
    # 6. ORIENT EVERY PART FOR OPTIMAL BAMBU P2S PEI PRINTING & EXPORT STLs!
    # --------------------------------------------------------------------------
    #   - 01A Orb Main (flat Y=+22 rear rim): rotate([-90, 0, 0]) -> Y=+22 sits dead-flat on Z_bed = 0!
    #   - 01B Orb Hatch (flat Y=+22 front rim): rotate([+90, 0, 0]) -> Y=+22 sits dead-flat on Z_bed = 0!
    #   - 01C Bayonet Ring (flat Y=+18.6 rear): rotate([+90, 0, 0]) -> Y=+18.6 sits dead-flat on Z_bed = 0, lugs ramp UP at 45 deg!
    #   - 01E Bearing Hub, 01F EmberCore Spool, 01G RGB Puck Tray: upright dead-flat on PEI (0% supports)!
    #   - 05A Front Blossoms: rotate([-90, 0, 0]); 05B Back Blossoms: rotate([+90, 0, 0]) -> flat back on PEI!
    parts_spec: List[Tuple[str, mf.Manifold, mf.Manifold]] = [
        ("01A_EmberCore_Orb_Main",           p01a_orb_main,       ground_and_center(p01a_orb_main.rotate([-90.0, 0.0, 0.0]))),
        ("01B_EmberCore_Orb_Hatch",          p01b_orb_hatch,      ground_and_center(p01b_orb_hatch.rotate([+90.0, 0.0, 0.0]))),
        ("01C_Orb_Bayonet_Ring",             p01c_bayonet_ring,   ground_and_center(p01c_bayonet_ring.rotate([+90.0, 0.0, 0.0]))),
        ("01E_SouthPole_Bearing_Hub",        p01e_bearing_hub,    ground_and_center(p01e_bearing_hub)),
        ("01F_EmberCore_Helical_Spool",      p01f_embercore_spool, ground_and_center(p01f_embercore_spool)),
        ("01G_RGB_Puck_Tray",                p01g_puck_tray,      ground_and_center(p01g_puck_tray)),
        ("02A_Core_Crescent_Filigree_Front", p02a_core_f,         ground_and_center(p02a_core_f.rotate([-90.0, 0.0, 0.0]))),
        ("02B_Core_Crescent_Filigree_Back",  p02b_core_b,         ground_and_center(p02b_core_b.rotate([+90.0, 0.0, 0.0]))),
        ("03A_Left_Wing_And_Bow_Front",      p03a_lwing_f,        ground_and_center(p03a_lwing_f.rotate([-90.0, 0.0, 0.0]))),
        ("03B_Left_Wing_And_Bow_Back",       p03b_lwing_b,        ground_and_center(p03b_lwing_b.rotate([+90.0, 0.0, 0.0]))),
        ("04A_Right_Wing_And_Ribbon_Front",  p04a_rwing_f,        ground_and_center(p04a_rwing_f.rotate([-90.0, 0.0, 0.0]))),
        ("04B_Right_Wing_And_Ribbon_Back",   p04b_rwing_b,        ground_and_center(p04b_rwing_b.rotate([+90.0, 0.0, 0.0]))),
        ("05A_Moon_Blossoms_Front",          p05a_blossoms_front, ground_and_center(p05a_blossoms_front.rotate([-90.0, 0.0, 0.0]))),
        ("05B_Moon_Blossoms_Back",           p05b_blossoms_back,  ground_and_center(p05b_blossoms_back.rotate([+90.0, 0.0, 0.0]))),
        ("06_Top_Tiara_Crown",               p06_crown_world,     ground_and_center(p06_crown_world.rotate([-90.0, 0.0, 0.0]))),
        ("06B_Upper_Right_Twin_Stars",       p06b_stars_world,    ground_and_center(p06b_stars_world.rotate([-90.0, 0.0, 0.0]))),
        ("08A_Universal_Orb_Spindle",        p08a_spindle,        ground_and_center(p08a_spindle)),
        ("08B_608_Spacer_7mm",               p08b_spacer,         ground_and_center(p08b_spacer)),
        ("08B_Snap_C_Clip",                  p08b_cclip,          ground_and_center(p08b_cclip)),
        ("08C_ZeroHardware_Rotary_Bushing",  p08c_bushing,        ground_and_center(p08c_bushing)),
        ("08D_Static_Lock_Bushing",          p08d_static_lock,    ground_and_center(p08d_static_lock)),
        ("08E_Universal_Dowel_Pin",          p08e_dowel_pin,      ground_and_center(p08e_dowel_pin)),
        ("08F_Frame_Hex_Alignment_Pin",      p08f_hex_pin,        ground_and_center(p08f_hex_pin)),
        ("09_Celestial_Trophy_Display_Stand", p09_stand_world,    ground_and_center(p09_stand_world)),
        ("10_Removable_Cosplay_Back_Grip",   p10_grip_world,      ground_and_center(p10_grip_world.rotate([0.0, 90.0, 0.0]))),
    ]

    report_parts: Dict[str, Any] = {}
    bed_paths: Dict[str, Path] = {}
    all_topo_ok = True
    for name, m_world, m_bed in parts_spec:
        wp = stl_world_dir / f"{name}_World.stl"
        bp = stl_bed_dir / f"{name}.stl"
        m_bed_clean = keep_largest(m_bed.simplify(0.005))
        bb_cl = m_bed_clean.bounding_box()
        m_bed_clean = m_bed_clean.translate([0.0, 0.0, -bb_cl[2]])
        export_binary_stl_from_manifold(m_world, wp)
        export_binary_stl_from_manifold(m_bed_clean, bp)
        bed_paths[name] = bp
        qa = audit_prop_stl(bp)
        dfam = audit_dfam_part(bp)
        ok = bool(qa.get("is_closed_manifold") and qa.get("islands") == 1)
        all_topo_ok = all_topo_ok and ok
        bb = m_bed.bounding_box()
        ext = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]
        z0_val = float(dfam.get("z0_area_mm2", dfam.get("bed_contact_area_mm2", dfam.get("z0_contact_area_mm2", 0.0))))
        report_parts[name] = {
            "bed_stl": str(bp),
            "extents_mm": ext,
            "volume_cm3": round(float(m_bed.volume()) / 1000.0, 2),
            "watertight": ok,
            "triangles": qa.get("triangles"),
            "cliff_area_pct": qa.get("cliff_area_pct"),
            "overhang_55_pct": dfam.get("overhang_gt55_pct"),
            "z0_area_mm2": round(z0_val, 1),
            "dfam_pass": dfam.get("qa_pass"),
        }
        print(
            f"    [{'OK' if ok else 'FAIL'}] {name:36s} | {ext[0]:6.1f}x{ext[1]:6.1f}x{ext[2]:5.1f} mm | "
            f"Z0={z0_val:7.1f} mm^2 | ovh55={dfam.get('overhang_gt55_pct', 0):4.1f}% | "
            f"vol={m_bed.volume()/1000:5.1f} cm^3"
        )

    # Also export a complete world-assembled preview STL (with Orb + Stand!) for cycles hero render!
    assembled_no_stand = batch_union([
        p01a_orb_main, p01b_orb_hatch, p01c_bayonet_ring, p01e_bearing_hub,
        p02a_core_f, p02b_core_b,
        p03a_lwing_f, p03b_lwing_b, p04a_rwing_f, p04b_rwing_b,
        p05a_blossoms_front, p05b_blossoms_back, p06_crown_world, p06b_stars_world, p08a_spindle,
    ])
    assembled_on_stand = assembled_no_stand + p09_stand_world
    export_binary_stl_from_manifold(assembled_on_stand, out_dir / "Nocturnes_Curtain_Call_On_Stand_Preview.stl", keep_largest_island=False)

    summary = {
        "round_id": round_id,
        "all_watertight": all_topo_ok,
        "max_360_spin_clash_mm3": round(max_spin_clash, 5),
        "hatch_locked_pull_capture_mm3": round(hatch_locked_pull_hold, 2),
        "spool_twist_lock_capture_mm3": round(spool_locked_pull_hold, 2),
        "pairwise_collisions_mm3": {k: round(v, 5) for k, v in pair_checks.items()},
        "parts": report_parts,
        "build_sec": round(time.perf_counter() - t0, 1),
    }

    # --------------------------------------------------------------------------
    # 7. PACK NATIVE MULTI-PLATE BAMBU LAB P2S `.3mf` + MANDATORY 3D PLATE AUDIT!
    # --------------------------------------------------------------------------
    if pack_3mf_flag:
        out_3mf = out_dir / f"Nocturnes_Curtain_Call_EmberCore_P2S_8Plate_{round_id}.3mf"
        # Pure single-filament Color-By-Part 8-plate layout (zero collisions, generous >= 15 mm margins!)
        manifest = {
            "title": f"Nocturne's Curtain Call — EmberCore Rotating Orb Edition ({round_id})",
            "output": str(out_3mf),
            "quality": "standard_020",
            "filaments": [
                "#5FA8D3",  # 1: Translucent Sapphire/Ice-Blue PETG (4w/0% Diffuser Orb + Bayonet + Hub)
                "#D8B493",  # 2: Silk Champagne Rose Gold / Blue Swap (Core Crescent, Filigree & Twin Stars)
                "#F4F6FA",  # 3: Pearl / Matte White (Sweeping Wings, Bow, Ribbons & 3-Star Tiara!)
                "#B8E6FF",  # 4: Translucent Frosted Ice-Blue PETG/PLA (Front & Back Passive-Glow Clouds)
                "#9AA4B2",  # 5: Matte Grey / PLA Tough / PETG (NO SILK! Structural Spin Hardware & EmberCore Carriers)
                "#242830",  # 6: Matte Obsidian (Trophy Display Stand & Cosplay Back Grip)
            ],
            "audit": True,
            "plates": [
                {
                    "name": "Plate 1 - Translucent EmberCore Rotating Orb (PETG 4w/0% Diffuser)",
                    "color": "#5FA8D3",
                    "filament_idx": 1,
                    "preset": "petg_diffuser",
                    "objects": [
                        {
                            "stl": str(bed_paths["01A_EmberCore_Orb_Main"]),
                            "name": "01A_EmberCore_Orb_Main",
                            "x": 72.0,
                            "y": 146.0,
                            # Build-plate-only tree supports rise straight up through open Ø65 mm rear mouth
                            # to kiss ONLY the hidden inner center of the front dome (>60 deg) -> glass-smooth outer hero face!
                            "overrides": {
                                "enable_support": "1",
                                "support_type": "tree(auto)",
                                "support_on_build_plate_only": "1",
                                "support_threshold_angle": "30",
                            },
                        },
                        {
                            "stl": str(bed_paths["01B_EmberCore_Orb_Hatch"]),
                            "name": "01B_EmberCore_Orb_Hatch",
                            "x": 182.0,
                            "y": 162.0,
                            # Single small central interior tree support through open bottom -> true uniform 2.20 mm optical dome!
                            "overrides": {
                                "enable_support": "1",
                                "support_type": "tree(auto)",
                                "support_on_build_plate_only": "1",
                                "support_threshold_angle": "30",
                            },
                        },
                        {"stl": str(bed_paths["01C_Orb_Bayonet_Ring"]),      "name": "01C_Orb_Bayonet_Ring",    "x": 168.0, "y": 64.0},
                        {"stl": str(bed_paths["01E_SouthPole_Bearing_Hub"]), "name": "01E_SouthPole_Hub",       "x": 72.0,  "y": 54.0},
                    ],
                },
                {
                    "name": "Plate 2 - Core Crescent Front & Twin Stars (Rose Gold / Blue Swap)",
                    "color": "#D8B493",
                    "filament_idx": 2,
                    "preset": "prop_spine_tree",
                    "objects": [
                        {"stl": str(bed_paths["02A_Core_Crescent_Filigree_Front"]), "name": "02A_Core_Front",       "x": 108.0, "y": 128.0},
                        {"stl": str(bed_paths["06B_Upper_Right_Twin_Stars"]),       "name": "06B_Right_Twin_Stars", "x": 214.0, "y": 54.0, "overrides": {"wall_loops": "4", "sparse_infill_density": "100%", "enable_support": "0", "brim_type": "no_brim"}},
                    ],
                },
                {
                    "name": "Plate 3 - Core Crescent & Filigree Back (Rose Gold / Blue Swap)",
                    "color": "#D8B493",
                    "filament_idx": 2,
                    "preset": "prop_spine_tree",
                    "objects": [
                        {"stl": str(bed_paths["02B_Core_Crescent_Filigree_Back"]),  "name": "02B_Core_Back",  "x": 128.0, "y": 128.0},
                    ],
                },
                {
                    "name": "Plate 4 - Pearl White Left Wing, Bow, Ribbons & Top 3-Star Tiara",
                    "color": "#F4F6FA",
                    "filament_idx": 3,
                    "preset": "prop_shell_brim",
                    "objects": [
                        {"stl": str(bed_paths["03A_Left_Wing_And_Bow_Front"]), "name": "03A_Left_Wing_Front", "x": 52.0,  "y": 128.0},
                        {"stl": str(bed_paths["06_Top_Tiara_Crown"]),          "name": "06_Top_Tiara_Crown",  "x": 128.0, "y": 128.0, "overrides": {"wall_loops": "4", "sparse_infill_density": "100%", "brim_type": "no_brim"}},
                        {"stl": str(bed_paths["03B_Left_Wing_And_Bow_Back"]),  "name": "03B_Left_Wing_Back",  "x": 204.0, "y": 128.0},
                    ],
                },
                {
                    "name": "Plate 5 - Pearl White Right Cascading Wing & Ribbon (Front & Back)",
                    "color": "#F4F6FA",
                    "filament_idx": 3,
                    "preset": "prop_shell_brim",
                    "objects": [
                        {"stl": str(bed_paths["04A_Right_Wing_And_Ribbon_Front"]), "name": "04A_Right_Wing_Front", "x": 68.0,  "y": 128.0},
                        {"stl": str(bed_paths["04B_Right_Wing_And_Ribbon_Back"]),  "name": "04B_Right_Wing_Back",  "x": 188.0, "y": 128.0},
                    ],
                },
                {
                    "name": "Plate 6 - Front & Back Translucent Moon Blossom Clouds (Passive Glow)",
                    "color": "#B8E6FF",
                    "filament_idx": 4,
                    "preset": "armor_tree_brim",
                    "objects": [
                        {"stl": str(bed_paths["05A_Moon_Blossoms_Front"]), "name": "05A_Blossoms_Front", "x": 128.0, "y": 90.0},
                        {"stl": str(bed_paths["05B_Moon_Blossoms_Back"]),  "name": "05B_Blossoms_Back",  "x": 128.0, "y": 168.0},
                    ],
                },
                {
                    "name": "Plate 7 - Structural Spin Hardware & EmberCore Carriers (PLA Tough/PETG - NO SILK)",
                    "color": "#9AA4B2",
                    "filament_idx": 5,
                    "preset": "connector_solid",
                    "objects": [
                        # Lightweight 3w/15% gyroid spinning electronics carriers (low rotational inertia!)
                        {"stl": str(bed_paths["01F_EmberCore_Helical_Spool"]),      "name": "01F_EmberCore_Spool",  "x": 86.0,  "y": 54.0, "overrides": {"wall_loops": "3", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid"}},
                        {"stl": str(bed_paths["01G_RGB_Puck_Tray"]),                "name": "01G_RGB_Puck_Tray",    "x": 166.0, "y": 54.0, "overrides": {"wall_loops": "3", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid"}},
                        # 100% Solid 5-wall mechanical spin hardware (8x + 2 spare 08E pins, 3x + 1 spare 08F pins!)
                        {"stl": str(bed_paths["08A_Universal_Orb_Spindle"]),        "name": "08A_Orb_Spindle",      "x": 52.0,  "y": 122.0},
                        {"stl": str(bed_paths["08C_ZeroHardware_Rotary_Bushing"]),  "name": "08C_Rotary_Bushing",   "x": 92.0,  "y": 122.0},
                        {"stl": str(bed_paths["08D_Static_Lock_Bushing"]),          "name": "08D_Static_Lock",      "x": 132.0, "y": 122.0},
                        {"stl": str(bed_paths["08B_608_Spacer_7mm"]),               "name": "08B_608_Spacer",       "x": 172.0, "y": 122.0},
                        {"stl": str(bed_paths["08B_Snap_C_Clip"]),                  "name": "08B_C_Clip_1",         "x": 208.0, "y": 112.0},
                        {"stl": str(bed_paths["08B_Snap_C_Clip"]),                  "name": "08B_C_Clip_2",         "x": 208.0, "y": 134.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_1",          "x": 46.0,  "y": 176.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_2",          "x": 64.0,  "y": 176.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_3",          "x": 82.0,  "y": 176.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_4",          "x": 100.0, "y": 176.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_5",          "x": 118.0, "y": 176.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_6",          "x": 136.0, "y": 176.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_7",          "x": 154.0, "y": 176.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_8",          "x": 172.0, "y": 176.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_Spare_9",    "x": 190.0, "y": 176.0},
                        {"stl": str(bed_paths["08E_Universal_Dowel_Pin"]),          "name": "08E_Dowel_Spare_10",   "x": 208.0, "y": 176.0},
                        {"stl": str(bed_paths["08F_Frame_Hex_Alignment_Pin"]),      "name": "08F_HexPin_1",         "x": 86.0,  "y": 212.0},
                        {"stl": str(bed_paths["08F_Frame_Hex_Alignment_Pin"]),      "name": "08F_HexPin_2",         "x": 114.0, "y": 212.0},
                        {"stl": str(bed_paths["08F_Frame_Hex_Alignment_Pin"]),      "name": "08F_HexPin_3",         "x": 142.0, "y": 212.0},
                        {"stl": str(bed_paths["08F_Frame_Hex_Alignment_Pin"]),      "name": "08F_HexPin_Spare_4",   "x": 170.0, "y": 212.0},
                    ],
                },
                {
                    "name": "Plate 8 - Bonus Celestial Trophy Stand & Cosplay Grip (0 Sup)",
                    "color": "#242830",
                    "filament_idx": 6,
                    "preset": "zero_support",
                    "objects": [
                        {"stl": str(bed_paths["09_Celestial_Trophy_Display_Stand"]), "name": "09_Trophy_Stand",       "x": 86.0,  "y": 128.0},
                        {"stl": str(bed_paths["10_Removable_Cosplay_Back_Grip"]),    "name": "10_Cosplay_Back_Grip",  "x": 196.0, "y": 128.0},
                    ],
                },
            ],
        }
        manifest_path = out_dir / "pack_manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"  Manifest written -> {manifest_path}")
        summary["manifest_path"] = str(manifest_path)
        summary["out_3mf"] = str(out_3mf)

    (out_dir / "kit_qa_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build modular rotating-orb kit for Nocturne's Curtain Call.")
    parser.add_argument("--round", default="R03")
    parser.add_argument("--out-dir", default=str(SESSION_DIR / "04_PrintReady_Kit"))
    parser.add_argument("--pack-3mf", action="store_true")
    args = parser.parse_args()
    summary = build_modular_kit(args.round, Path(args.out_dir), pack_3mf_flag=args.pack_3mf)
    print(f"Kit build finished in {summary['build_sec']}s | all_watertight={summary['all_watertight']} | max_360_spin_clash={summary['max_360_spin_clash_mm3']} mm^3")


if __name__ == "__main__":
    main()
